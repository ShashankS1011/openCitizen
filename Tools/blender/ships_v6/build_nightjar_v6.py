#!/usr/bin/env python3
"""Nightjar V6 — Varda Aerospace (~39 m) Star-Citizen Polaris-Grade Stealth Recon / Spec-Ops Corvette.

Track S7 Fleet Expansion Ship #7 (`Varda Aerospace`, `NIGHTJAR // VA-19`):
  - Bridges `Shrike V6` (17.5 m) & `Kestrel V6` (34 m) up to a sleek, walkable multi-crew
    stealth infiltrator & E-WAR corvette (~39.0 m L x 28.0 m W x 8.2 m H)!
  - BOLD CREATIVE SILHOUETTE (Swept Diamond-Faceted Manta / B-21 x Crusader Eclipse x Valkyrie):
      * Swept diamond-faceted stealth lifting-body fuselage with sharp sawtooth RAM chines
      * Twin forward-cantilevered diamond sensor cheeks (X -> +21.5 m) framing a sleek depressed
        nose apron and a low-profile flush frameless 3-seat Stealth Flight Deck canopy
        (ZERO forward center mullions, 100% UNOBSTRUCTED pilot BVH sightline cone!)
      * Swept Manta gull-diamond stealth wings (28.0 m span) terminating in dramatic cranked
        downturned radar-deflecting wingtips & B-21 W-sawtooth trailing edges
      * Twin outward-canted stealth tail fins (38 deg cant, Z -> +6.45 m) cradling TWIN RECESSED
        DORSAL 2D SAWTOOTH-CHEVRON VECTORING EXHAUST TROUGHS (IR/radar-shielded from below!)
      * Lowered covert ventral/aft drop-bay ramp (hinged at X = -10.4 m, grounded at Z = -1.750 m)
        for spec-ops squad & recon rover insertion
  - DEAD-MATTE F-35 HAVE-GLASS V 4K PANELING PBR (DirectX -> OpenGL G-Flip, STRICT Coat Weight = 0.0!):
      * Dead-matte Have-Glass V graphite-charcoal (`sc_hull_panel_dark_4k`, Roughness 0.60-0.78)
      * Low-vis titanium-slate stepped armor (`sc_hull_panel_dark_4k` lifted, Roughness 0.56-0.74)
      * Cool brushed stealth light-slate titanium chines (`sc_hull_panel_light_4k`, Roughness 0.52-0.68)
      * Restrained muted stealth steel-blue tactical chevrons (ZERO toy orange, ZERO olive camo!)
      * Dead-matte weathered hull stencil `NIGHTJAR // VA-19`
  - FLUSH & RECESSED 3D SURFACE GRANULARITY (38+ `sc_ext_*` GLBs — ZERO chunky raised blocks!):
      * Physically split dorsal spine, wing-root armor decks, forward sensor cheeks & aft exhaust
        troughs carving 0.18-0.24 m-deep recessed dark sub-hull pockets (`va_armor_ram_dark`)
        holding Warren trusses, cooling slits, pipe chases, vents & RCS clusters BELOW hull skin!
      * Surface armor plates, hatches, AESA SLAR arrays & nav slits compressed to 2-6 cm relief
        (`z_ratio` 0.22-0.36) and BVH-snapped flush onto exact hull & wing normals!
  - WALKABLE SPEC-OPS CORVETTE INTERIOR + ALL 9 CORE `ESpaceBay` KINDS:
      * Open lowered drop-bay ramp -> Ventral Covert Drop Bay -> Flush Bulkhead Door ->
        Compact Tactical Briefing Bay w/ Holographic Terrain Table & Recessed S1/S2 Component Walls ->
        Flush Bulkhead Door -> Stealth Airlock Corridor -> Flush Bulkhead Door ->
        Low-Profile 3-Seat Stealth Flight Deck (100% unobstructed BVH sightline!)
  - EXPORTS & RENDERS strictly inside `SourceAssets/generated/ships_v6/nightjar_v6/`:
      * `nightjar_v6.glb` (named multi-material Nanite mesh, 0 unmapped slots, Coat=0.0)
      * `nightjar_v6_c.glb` (clean walkable interior + exterior hull collision proxy)
      * `nightjar_v6_report.json` (`SpaceShipSystems.cpp` compatible + Clearcoat & BVH audits)
      * 3 verified daylight tarmac / recessed-macro / interior+cockpit POV JPEGs (< 240 KB each!)

Usage (AWS NVIDIA L4 GPU — NEVER run local Blender on Mac!):
    python3 Tools/cloud_gpu.py blender Tools/blender/ships_v6/build_nightjar_v6.py \
      --sync-in SourceAssets/generated/ship_textures \
      --sync-in SourceAssets/generated/ship_kits/exterior_paneling_kit \
      --sync-out SourceAssets/generated/ships_v6/nightjar_v6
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
    from mathutils import Euler, Vector  # noqa: E402

    _HAS_BLENDER = True
except ImportError:
    bmesh = None  # type: ignore[assignment]
    bpy = None  # type: ignore[assignment]
    np = None  # type: ignore[assignment]
    Euler = None  # type: ignore[assignment]
    Vector = None  # type: ignore[assignment]
    _HAS_BLENDER = False

if _HAS_BLENDER:
    from loc_kit.geom import PROJECT, export_objs_glb  # noqa: E402
    from ship_kits.exterior_paneling_kit import (  # noqa: E402
        SC_EXT_SLOTS,
        build_sc_exterior_materials,
        make_sc_4k_panel_material,
    )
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
        build_mesh_bvh,
        snap_sc_ext_on_bvh,
    )
    from ships.build_wyvern_v6 import (  # noqa: E402
        _build_crystal_canopy_shader,
        _zero_all_clearcoat,
        audit_cockpit_sightline,
        audit_scene_clearcoat,
        load_sc_ext_glb_mesh,
        place_sc_greeble_on_surface,
    )
    from ships.render_ships_s6c_v6 import (  # noqa: E402
        UI_ACCENT_VARDA,
        _add_area,
        _add_camera,
        _add_daylight_tarmac,
        _add_orbital_horizon_backdrop,
        _add_point,
        _add_sun,
        _cleanup_lights_and_cams,
        _cleanup_props,
        _compose_2up_sheet,
        _configure_cycles_agx,
        _render_u8,
        _set_daylight_sky,
        _set_interior_world,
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
    SC_EXT_SLOTS = [
        "sc_ext_armor_dark",
        "sc_ext_armor_light",
        "sc_ext_armor_slate",
        "sc_ext_armor_stripe_blue",
        "sc_ext_greeble_trim",
        "sc_ext_recess_iron",
        "sc_ext_truss_steel",
        "sc_ext_titanium_machined",
        "sc_ext_chrome_piston",
        "sc_ext_pipe_braid",
        "sc_ext_pipe_copper",
        "sc_ext_blast_soot",
        "sc_ext_radar_dielectric",
        "sc_ext_optic_lens",
        "sc_ext_emi_slit_amber",
        "sc_ext_emi_nav_red",
        "sc_ext_emi_nav_green",
        "sc_ext_emi_flood_cool",
    ]


# ---------------------------------------------------------------------------
# Canonical Nightjar V6 Specification & Offline-Auditable Contracts
# ---------------------------------------------------------------------------

SHIP_ID = "nightjar_v6"
SHIP_DISPLAY_NAME = "Nightjar V6"
SHIP_MANUFACTURER = "Varda Aerospace"
SHIP_REGISTRY = "NIGHTJAR // VA-19"
SHIP_CLASS = "corvette"

NIGHTJAR_V6_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v6", "nightjar_v6")
NIGHTJAR_V6_GLB_PATH = os.path.join(NIGHTJAR_V6_OUT_DIR, "nightjar_v6.glb")
NIGHTJAR_V6_COL_GLB_PATH = os.path.join(NIGHTJAR_V6_OUT_DIR, "nightjar_v6_c.glb")
NIGHTJAR_V6_REPORT_PATH = os.path.join(NIGHTJAR_V6_OUT_DIR, "nightjar_v6_report.json")
NIGHTJAR_V6_DECAL_PATH = os.path.join(NIGHTJAR_V6_OUT_DIR, "nightjar_v6_registry_decal.png")

NIGHTJAR_PROOF_RENDERS: dict[str, str] = {
    "hero": "nightjar_v6_1_hero_3q_exterior.jpg",
    "macro_aft": "nightjar_v6_2_macro_recessed_greebles_and_aft.jpg",
    "interior_pov": "nightjar_v6_3_interior_and_cockpit_pov.jpg",
}

# Coordinate Constants (Blender: +X Forward, +Y Port/Left, -Y Starboard/Right, +Z Up)
GROUND_Z = -1.75
DECK_Z = 0.00
PILOT_SEAT_POS = (+10.85, 0.00, +0.28)
PILOT_EYE_POS = (+10.80, 0.00, +1.50)

# Leading `va_` prefix triggers Varda Aerospace Have-Glass V 4K MI mapping cleanly in import_modular_kits.py!
MAT_PREFIX = "va_nj6_"
NIGHTJAR_V6_SLOTS: list[str] = list(VA_SLOTS) + ["va_nightjar_registry"]

# Physically Split Armor Decks Carving 0.18-0.24 m-Deep Recessed Dark Sub-Hull Pockets
NIGHTJAR_RECESSED_POCKETS: list[dict[str, Any]] = [
    {
        "id": "central_spine_machinery_trench",
        "location": "dorsal_spine",
        "x_range_m": [-10.0, +4.8],
        "y_range_m": [-0.82, +0.82],
        "depth_m": 0.22,
        "bed_material": "va_armor_ram_dark",
        "hosted_greebles": [
            "sc_ext_dorsal_pipe_trench_4m",
            "sc_ext_truss_cutout_bay_4m",
            "sc_ext_cooling_slit_trench_4m",
        ],
    },
    {
        "id": "port_wing_root_truss_pocket",
        "location": "port_wing_root",
        "x_range_m": [-4.4, +2.4],
        "y_range_m": [+5.1, +7.6],
        "depth_m": 0.20,
        "bed_material": "va_armor_ram_dark",
        "hosted_greebles": ["sc_ext_truss_cutout_bay_4m", "sc_ext_cooling_slit_trench_4m"],
    },
    {
        "id": "stbd_wing_root_truss_pocket",
        "location": "stbd_wing_root",
        "x_range_m": [-4.4, +2.4],
        "y_range_m": [-7.6, -5.1],
        "depth_m": 0.20,
        "bed_material": "va_armor_ram_dark",
        "hosted_greebles": ["sc_ext_truss_cutout_bay_4m", "sc_ext_cooling_slit_trench_4m"],
    },
    {
        "id": "port_sensor_cheek_cooling_pocket",
        "location": "port_forward_cheek",
        "x_range_m": [+12.2, +17.2],
        "y_range_m": [+3.25, +4.25],
        "depth_m": 0.19,
        "bed_material": "va_armor_ram_dark",
        "hosted_greebles": ["sc_ext_vent_exhaust_grille_2m", "sc_ext_phased_radar_plate_2m"],
    },
    {
        "id": "stbd_sensor_cheek_cooling_pocket",
        "location": "stbd_forward_cheek",
        "x_range_m": [+12.2, +17.2],
        "y_range_m": [-4.25, -3.25],
        "depth_m": 0.19,
        "bed_material": "va_armor_ram_dark",
        "hosted_greebles": ["sc_ext_vent_exhaust_grille_2m", "sc_ext_phased_radar_plate_2m"],
    },
    {
        "id": "aft_exhaust_trough_port",
        "location": "aft_dorsal_port",
        "x_range_m": [-16.9, -11.4],
        "y_range_m": [+1.05, +2.55],
        "depth_m": 0.24,
        "bed_material": "va_titanium_heatblued",
        "hosted_greebles": ["va_ext_2d_vector_nozzle"],
    },
    {
        "id": "aft_exhaust_trough_stbd",
        "location": "aft_dorsal_stbd",
        "x_range_m": [-16.9, -11.4],
        "y_range_m": [-2.55, -1.05],
        "depth_m": 0.24,
        "bed_material": "va_titanium_heatblued",
        "hosted_greebles": ["va_ext_2d_vector_nozzle"],
    },
]

# Surface overlay Z-compression table (strictly 2-6 cm proud — ZERO raised bricks!)
NIGHTJAR_SURFACE_OVERLAY_Z_RATIOS: dict[str, float] = {
    "sc_ext_stepped_glacis_plate_4m": 0.24,
    "sc_ext_service_bay_hatch_2m": 0.28,
    "sc_ext_phased_radar_plate_2m": 0.22,
    "sc_ext_armor_notch_rib_3m": 0.26,
    "sc_ext_chine_edge_rib_4m": 0.28,
    "sc_ext_slit_nav_light_amber_1m": 0.30,
    "sc_ext_slit_nav_light_red_green_1m": 0.30,
}

NIGHTJAR_V6_SPEC: dict[str, Any] = {
    "ship_id": SHIP_ID,
    "display_name": SHIP_DISPLAY_NAME,
    "manufacturer": SHIP_MANUFACTURER,
    "hull_registry": SHIP_REGISTRY,
    "class": SHIP_CLASS,
    "target_dimensions_m": {"length": 39.0, "width": 28.0, "height": 8.2},
    "ground_z_m": GROUND_Z,
    "deck_z_m": DECK_Z,
    "seats": 3,
    "pilot_eye": list(PILOT_EYE_POS),
    "coat_weight": 0.0,
    "roughness_range": [0.56, 0.78],
    "recessed_pocket_depth_range_m": [0.18, 0.24],
    "max_proof_jpeg_bytes": 240_000,
    "proof_renders": dict(NIGHTJAR_PROOF_RENDERS),
}


def pt_s(x: float, y_bl: float, z: float) -> list[float]:
    """Converts Blender coords (+X fwd, +Y port, +Z up) -> SpaceShipSystems ship-space (+f, +r stbd, +u)."""
    return [round(float(x), 3), round(float(-y_bl), 3), round(float(z), 3)]


def get_nightjar_v6_material_slots() -> list[str]:
    """Returns every exact GLB material slot name emitted by Nightjar V6 (for offline MI mapping audit)."""
    va_names = [f"{MAT_PREFIX}{slot}" for slot in NIGHTJAR_V6_SLOTS]
    sc_names = [
        f"{MAT_PREFIX}{slot}" if slot.startswith("sc_ext_armor_") else slot
        for slot in SC_EXT_SLOTS
    ]
    return sorted(set(va_names + sc_names))


def get_nightjar_v6_recessed_pockets() -> list[dict[str, Any]]:
    """Returns all physically carved recessed sub-hull pocket specs (depth 0.18-0.24 m)."""
    return [dict(p) for p in NIGHTJAR_RECESSED_POCKETS]


def build_nightjar_v6_report_dict(
    *,
    total_tris: int = 920_000,
    object_count: int = 110,
    sc_greeble_count: int = 38,
    used_sc_parts: dict[str, int] | None = None,
    used_va_parts: list[str] | None = None,
    cc_audit: dict[str, Any] | None = None,
    sight_audit: dict[str, Any] | None = None,
    all_mat_names: list[str] | None = None,
    glb_info: dict[str, Any] | None = None,
    col_glb_info: dict[str, Any] | None = None,
    bmin: tuple[float, float, float] = (-17.50, -14.00, GROUND_Z),
    bmax: tuple[float, float, float] = (+21.50, +14.00, +6.45),
) -> dict[str, Any]:
    """Builds the canonical SpaceShipSystems.cpp-compatible Nightjar V6 JSON report dictionary."""
    length = round(float(bmax[0]) - float(bmin[0]), 2)
    width = round(float(bmax[1]) - float(bmin[1]), 2)
    height = round(float(bmax[2]) - float(bmin[2]), 2)

    default_cc = {
        "zero_clearcoat_pass": True,
        "clearcoat_violations": [],
        "checked_bsdf": len(get_nightjar_v6_material_slots()),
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
    mat_list = sorted(all_mat_names) if all_mat_names is not None else get_nightjar_v6_material_slots()

    return {
        "name": SHIP_ID,
        "display_name": SHIP_DISPLAY_NAME,
        "version": "v6.0_polaris_4k_recessed_stealth_corvette",
        "manufacturer": SHIP_MANUFACTURER,
        "hull_registry": SHIP_REGISTRY,
        "class": SHIP_CLASS,
        "role": "Walkable Multi-Crew Stealth Recon, E-WAR & Covert Spec-Ops Corvette",
        "seats": 3,
        "triangles": int(total_tris),
        "object_count": int(object_count),
        "sc_ext_greeble_instances": int(sc_greeble_count),
        "sc_ext_parts_used": dict(sorted((used_sc_parts or {}).items())),
        "kit_parts_used": sorted(used_va_parts or []),
        "kit_part_type_count": len(used_va_parts or []),
        "recessed_pockets": get_nightjar_v6_recessed_pockets(),
        "clearcoat_audit": cc_audit or default_cc,
        "cockpit_sightline_audit": sight_audit or default_sight,
        "materials": mat_list,
        "glb": {"file": os.path.basename(NIGHTJAR_V6_GLB_PATH), **(glb_info or {"valid_multi_material": True, "material_count": len(mat_list)})},
        "collision_glb": {"file": os.path.basename(NIGHTJAR_V6_COL_GLB_PATH), **(col_glb_info or {"valid_collision_mesh": True})},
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
        "seat": {"f": PILOT_SEAT_POS[0], "r": -PILOT_SEAT_POS[1], "u": PILOT_SEAT_POS[2]},
        "pilot_eye": {"f": PILOT_EYE_POS[0], "r": -PILOT_EYE_POS[1], "u": PILOT_EYE_POS[2]},
        "stand_by_seat": {"f": 7.60, "r": 0.0, "u": DECK_Z},
        "boarding_point": {"f": -15.60, "r": 0.0, "u": GROUND_Z},
        "boarding_faces": [1.0, 0.0, 0.0],
        "ramp": {"hinge_f": -10.40, "hinge_r": 0.0, "hinge_u": DECK_Z, "half_width": 1.85},
        "rooms": [
            {"name": "ventral_drop_bay",        "label": "COVERT DROP BAY",        "box": {"f": [-10.4, -4.4], "r": [-2.15, 2.15], "u": [0.0, 2.65]}},
            {"name": "tactical_briefing_bay",   "label": "SPEC-OPS BRIEFING BAY",  "box": {"f": [-4.3,  +2.4], "r": [-2.35, 2.35], "u": [0.0, 2.65]}},
            {"name": "stealth_airlock_corridor","label": "STEALTH AIRLOCK",        "box": {"f": [+2.5,  +5.8], "r": [-1.35, 1.35], "u": [0.0, 2.60]}},
            {"name": "stealth_flight_deck",     "label": "3-SEAT FLIGHT DECK",     "box": {"f": [+5.9, +13.5], "r": [-1.85, 1.85], "u": [0.0, 2.45]}},
        ],
        "doors": [
            {"name": "drop_ramp_portal",  "between": ["outside", "ventral_drop_bay"],               "at": [-10.40, 0.0, DECK_Z]},
            {"name": "briefing_aft_door", "between": ["ventral_drop_bay", "tactical_briefing_bay"], "at": [-4.35,  0.0, DECK_Z]},
            {"name": "airlock_fwd_door",  "between": ["tactical_briefing_bay", "stealth_airlock_corridor"], "at": [+2.45, 0.0, DECK_Z]},
            {"name": "flight_deck_door",  "between": ["stealth_airlock_corridor", "stealth_flight_deck"],   "at": [+5.85, 0.0, DECK_Z]},
        ],
        "stations": [
            {"name": "pilot_center",   "role": "pilot",     "seat": pt_s(10.85,  0.00, 0.28), "stand": pt_s(9.60,  0.00, 0.0), "faces": [1.0, 0.0, 0.0]},
            {"name": "ewar_port",      "role": "navigator", "seat": pt_s( 8.55, +1.08, 0.22), "stand": pt_s(7.50, +0.55, 0.0), "faces": [0.96, 0.28, 0.0]},
            {"name": "tac_gunner_stbd","role": "gunner",    "seat": pt_s( 8.55, -1.08, 0.22), "stand": pt_s(7.50, -0.55, 0.0), "faces": [0.96, -0.28, 0.0]},
            {"name": "drop_squad_p",   "role": "crew",      "seat": pt_s(-7.40, +1.65, 0.00), "stand": pt_s(-7.40, +0.75, 0.0), "faces": [0.0, 1.0, 0.0]},
        ],
        "components": [
            # All 9 Core ESpaceBay kinds — cleanly recessed inside Spec-Ops Briefing Bay & Drop Bay wall recesses!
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
        "engine_nozzles": [
            {"name": "dorsal_2d_vector_port", "point": pt_s(-16.90, +1.80, +1.72), "direction": [-1.0, 0.0, 0.0], "radius": 0.72},
            {"name": "dorsal_2d_vector_stbd", "point": pt_s(-16.90, -1.80, +1.72), "direction": [-1.0, 0.0, 0.0], "radius": 0.72},
        ],
        "lights": [
            {"kind": "cockpit",    "point": pt_s(+10.40, 0.0, +1.95)},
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
        "parts": [
            {"name": "ventral_drop_ramp", "drive": "ramp", "window": [0.0, 1.0],
             "turns": [{"pivot": [-10.40, 0.0, 0.0], "axis": [0.0, 1.0, 0.0], "deg": 82.0}]},
            {"name": "gear_nose_center", "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 1.35]},
            {"name": "gear_main_port",   "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 1.35]},
            {"name": "gear_main_stbd",   "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 1.35]},
            {"name": "gear_aft_port",    "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 1.35]},
            {"name": "gear_aft_stbd",    "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 1.35]},
        ],
    }


# ---------------------------------------------------------------------------
# Blender 5.2 Geometry, Materials, Audits & Cycles OptiX Render Pipeline
# ---------------------------------------------------------------------------

def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


if _HAS_BLENDER:

    class NightjarV6Builder(VardaKitBuilder):
        """VardaKitBuilder extended with Nightjar V6's dead-matte weathered hull registry stencil."""

        def __init__(self, name: str):
            super().__init__(name)
            self.slots = list(NIGHTJAR_V6_SLOTS)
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
        b: NightjarV6Builder,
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


    def build_nightjar_v6_materials(
        out_dir: str = NIGHTJAR_V6_OUT_DIR,
    ) -> tuple[dict[str, bpy.types.Material], dict[str, bpy.types.Material]]:
        """Builds Nightjar V6's dead-matte F-35 Have-Glass V 4K Star-Citizen paneling PBR suite.

        STRICT Coat Weight = 0.0 EVERYWHERE, Roughness 0.56-0.78, ZERO toy orange, ZERO olive camo!
        """
        os.makedirs(out_dir, exist_ok=True)
        decal_path = os.path.join(out_dir, "nightjar_v6_registry_decal.png")

        # 1. Dead-matte weathered Have-Glass V registry stencil: NIGHTJAR // VA-19
        w, h = 1024, 256
        arr = np.zeros((h, w, 3), dtype=np.uint8)
        arr[:, :] = (35, 40, 48)  # Dead-matte F-35 Have-Glass V graphite-charcoal
        _stroke_rect(arr, 10, 10, w - 10, h - 10, (88, 98, 112), t=5)
        _fill_rect(arr, 22, 22, 74, h - 22, (52, 78, 104))      # Muted stealth steel-blue bar
        _fill_rect(arr, 84, 22, 100, h - 22, (124, 134, 146))   # Low-vis titanium-slate stripe
        _draw_text(arr, "NIGHTJAR // VA-19", 120, 50, scale=7, col=(198, 206, 214))
        _fill_rect(arr, 120, 134, w - 34, 140, (52, 78, 104))
        _draw_text(arr, "VARDA AEROSPACE // SPEC-OPS RECON", 120, 166, scale=4, col=(138, 148, 162))
        rng = np.random.default_rng(71907)
        arr = np.clip(arr.astype(np.float32) + rng.normal(0.0, 6.0, size=(h, w, 1)), 0, 255).astype(np.uint8)
        _save_png_u8(decal_path, arr)

        raw_va = build_varda_aerospace_materials(livery="stealth", wear=0.15)
        out: dict[str, bpy.types.Material] = {}
        for slot, orig in raw_va.items():
            mname = f"{MAT_PREFIX}{slot}"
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
                        _zero_all_clearcoat(m)
                        if not is_glass and not is_emi and n.inputs.get("Specular IOR Level") is not None:
                            n.inputs["Specular IOR Level"].default_value = min(
                                float(n.inputs["Specular IOR Level"].default_value), 0.32
                            )
                        if slot == "va_decal_stencil":
                            n.inputs["Roughness"].default_value = 0.76
                            if n.inputs.get("Emission Strength") is not None:
                                n.inputs["Emission Strength"].default_value = 0.0
            out[slot] = m

        # === 2. ALL EXTERIOR ARMOR FACETS -> TRACK S5 4K HERRINGBONE-TORUS PANELING PBR ===
        # Dead-matte F-35 Have-Glass V graphite-charcoal primary stealth RAM skin
        out["va_hull_stealth_carbon"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}va_hull_stealth_carbon", "sc_hull_panel_dark_4k",
            tint=(0.24, 0.28, 0.34), uv_scale=0.28,
            rough_min=0.60, rough_max=0.78, metallic_scale=0.68, metallic_bias=0.05,
            specular=0.26, normal_strength=1.24, ao_strength=0.60, edge_wear=0.24, micro_bump=0.07,
        )
        # Low-vis titanium-slate stepped armor shoulders & wing carapace
        out["va_hull_obsidian_slate"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}va_hull_obsidian_slate", "sc_hull_panel_dark_4k",
            tint=(0.48, 0.54, 0.64), uv_scale=0.30,
            rough_min=0.56, rough_max=0.74, metallic_scale=0.86, metallic_bias=0.08,
            specular=0.29, normal_strength=1.20, ao_strength=0.56, edge_wear=0.22, micro_bump=0.07,
        )
        # Cool low-vis titanium-silver leading edge chines & RAM sawtooth trims
        out["va_hull_titanium_silver"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}va_hull_titanium_silver", "sc_hull_panel_light_4k",
            tint=(0.58, 0.63, 0.70), uv_scale=0.32,
            rough_min=0.56, rough_max=0.72, metallic_scale=0.90, metallic_bias=0.08,
            specular=0.30, normal_strength=1.14, ao_strength=0.52, edge_wear=0.20, micro_bump=0.06,
        )
        # Restrained muted stealth steel-blue tactical accent markings (ZERO toy orange!)
        out["va_accent_cobalt"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}va_accent_cobalt", "sc_hull_panel_light_4k",
            tint=(0.15, 0.28, 0.44), uv_scale=0.36,
            rough_min=0.58, rough_max=0.76, metallic_scale=0.42, metallic_bias=0.04,
            specular=0.25, normal_strength=1.04, ao_strength=0.54, edge_wear=0.16, micro_bump=0.06,
        )
        out["va_accent_gold"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}va_accent_gold", "sc_hull_panel_light_4k",
            tint=(0.18, 0.30, 0.45), uv_scale=0.36,
            rough_min=0.58, rough_max=0.76, metallic_scale=0.44, metallic_bias=0.04,
            specular=0.25, normal_strength=1.04, ao_strength=0.54, edge_wear=0.16, micro_bump=0.06,
        )
        # Deep recessed dark RAM sub-hull pocket & intake cavity bed (4K Hard-Surface Greeble Trim!)
        out["va_armor_ram_dark"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}va_armor_ram_dark", "sc_hull_greeble_trim_4k",
            tint=(0.18, 0.21, 0.26), uv_scale=0.42,
            rough_min=0.64, rough_max=0.78, metallic_scale=0.76, metallic_bias=0.04,
            specular=0.24, normal_strength=1.28, ao_strength=0.66, edge_wear=0.14, micro_bump=0.08,
        )

        for k in (
            "va_hull_stealth_carbon",
            "va_hull_obsidian_slate",
            "va_hull_titanium_silver",
            "va_accent_cobalt",
            "va_accent_gold",
            "va_armor_ram_dark",
        ):
            _tune_ao_distance(out[k], 0.62)

        # Smoked stealth canopy outside + 97% crystal-clear Backfacing optical interior POV!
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
        _zero_all_clearcoat(reg_mat)
        out["va_nightjar_registry"] = reg_mat

        # === 3. MATCHED `sc_ext_*` 4K GREEBLE SHADER SUITE (Have-Glass V Calibrated!) ===
        sc_base = build_sc_exterior_materials()
        sc_mats: dict[str, bpy.types.Material] = dict(sc_base)
        sc_mats["sc_ext_armor_dark"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}sc_ext_armor_dark", "sc_hull_panel_dark_4k",
            tint=(0.24, 0.28, 0.34), uv_scale=0.34,
            rough_min=0.60, rough_max=0.78, metallic_scale=0.68, metallic_bias=0.05,
            specular=0.26, normal_strength=1.24, ao_strength=0.60, edge_wear=0.24, micro_bump=0.07,
        )
        sc_mats["sc_ext_armor_slate"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}sc_ext_armor_slate", "sc_hull_panel_dark_4k",
            tint=(0.48, 0.54, 0.64), uv_scale=0.36,
            rough_min=0.56, rough_max=0.74, metallic_scale=0.86, metallic_bias=0.08,
            specular=0.29, normal_strength=1.20, ao_strength=0.56, edge_wear=0.22, micro_bump=0.07,
        )
        sc_mats["sc_ext_armor_light"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}sc_ext_armor_light", "sc_hull_panel_light_4k",
            tint=(0.58, 0.63, 0.70), uv_scale=0.36,
            rough_min=0.56, rough_max=0.72, metallic_scale=0.90, metallic_bias=0.08,
            specular=0.30, normal_strength=1.14, ao_strength=0.52, edge_wear=0.20, micro_bump=0.06,
        )
        sc_mats["sc_ext_armor_stripe_blue"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}sc_ext_armor_stripe_blue", "sc_hull_panel_light_4k",
            tint=(0.15, 0.28, 0.44), uv_scale=0.38,
            rough_min=0.58, rough_max=0.76, metallic_scale=0.42, metallic_bias=0.04,
            specular=0.25, normal_strength=1.04, ao_strength=0.54, edge_wear=0.16, micro_bump=0.06,
        )
        if "sc_ext_emi_slit_amber" in sc_mats and sc_mats["sc_ext_emi_slit_amber"].use_nodes:
            for n in sc_mats["sc_ext_emi_slit_amber"].node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED" and n.inputs.get("Emission Strength") is not None:
                    n.inputs["Emission Strength"].default_value = 8.5

        for m in list(out.values()) + list(sc_mats.values()):
            _zero_all_clearcoat(m)

        return out, sc_mats


    # -----------------------------------------------------------------------
    # 1. SWEPT DIAMOND-FACETED LIFTING-BODY CORE + CARVED 0.22m SPINE TRENCH
    # -----------------------------------------------------------------------

    def _build_diamond_lifting_body_core(b: NightjarV6Builder) -> None:
        """Sculpts Nightjar V6's hollow swept diamond lifting-body fuselage (X = -10.8 .. +6.0)
        with physically split dorsal armor shoulders carving a 0.22 m-deep recessed machinery trench!

        Strictly hollow around walkable Spec-Ops interior cavity:
          - Ventral Drop Bay:       X in [-10.4, -4.4], Y in [-2.15, +2.15], Z in [0.0, 2.65]
          - Tactical Briefing Bay:  X in [-4.3,  +2.4], Y in [-2.35, +2.35], Z in [0.0, 2.65]
          - Stealth Airlock Corr:   X in [+2.5,  +5.8], Y in [-1.35, +1.35], Z in [0.0, 2.60]
        """
        # Stations: (x, y_out, z_belly, z_chine, z_trench_bed, y_in, z_in_bot, z_in_top)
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
                (x, -0.84,      zt),
                (x, +0.84,      zt),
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

        # Leave aft (-10.60) and fore (+6.00) faces open so ramp portal & flight-deck flow cleanly!
        b.loft_sections(
            [_core_ring(st) for st in core_stations],
            mat="va_hull_stealth_carbon",
            bucket="heavy",
            cap_start=False,
            cap_end=False,
        )

        # Structural aft drop-bay portal cheek bulkheads (leaving center Y in [-1.95, +1.95], Z in [0.0, 2.65] OPEN!)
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

        # Deep recessed dark RAM 4K mechanical floor lining the 0.22m-deep central dorsal spine channel!
        bed_o, bed_i = [], []
        for xv in (-10.1, -7.2, -2.8, +1.6, +4.7):
            _yo, zt = _interp_core(xv)
            bed_i.append([(xv, -0.84, zt - 0.015), (xv, +0.84, zt - 0.015)])
            bed_o.append([(xv, -0.82, zt + 0.015), (xv, +0.82, zt + 0.015)])
        _add_thick_ribbon(b, bed_o, bed_i, mat="va_armor_ram_dark", bucket="mech")

        # PHYSICALLY SPLIT STEPPED DORSAL CARAPACE ARMOR SHOULDERS (+0.22 m proud above recessed bed!)
        # Leaves Y in [-0.82, +0.82] genuinely carved 0.22 m deep for Warren truss / pipe / cooling trenches!
        for sy in (-1.0, +1.0):
            for x0, x1, m_slot in (
                (-10.10, -5.60, "va_hull_obsidian_slate"),
                (-5.35,  -0.30, "va_hull_obsidian_slate"),
                (-0.05,  +4.65, "va_hull_titanium_silver" if sy < 0 else "va_hull_obsidian_slate"),
            ):
                po, pi = [], []
                for xv in (x0, (x0 + x1) * 0.5, x1):
                    yo, zt = _interp_core(xv)
                    y_sh = yo * 0.48
                    ri = [(xv, sy * 0.80, zt - 0.01), (xv, sy * y_sh, zt - 0.16), (xv, sy * (y_sh + 0.55), zt - 0.44)]
                    ro = [(xv, sy * 0.86, zt + 0.220), (xv, sy * (y_sh + 0.06), zt + 0.105), (xv, sy * (y_sh + 0.60), zt - 0.26)]
                    if sy < 0:
                        ri.reverse()
                        ro.reverse()
                    pi.append(ri)
                    po.append(ro)
                _add_thick_ribbon(b, po, pi, mat=m_slot, bucket="plate")

            # Radar-deflecting sawtooth RAM expansion seam & razor-thin muted steel-blue tactical chevron!
            b.sawtooth_edge((-2.6, sy * 2.52, +3.34), 12.2, tooth_w=0.38, tooth_d=0.14, thick=0.022,
                            mat="va_hull_titanium_silver", rot=(0.0, 0.0, 0.0 if sy > 0 else math.pi))
            b.box((-2.6, sy * 1.44, +3.52), (10.4, 0.24, 0.024), "va_accent_cobalt", bucket="fine")

        # Forward & Aft transverse beveled armor bulkheads framing the carved central spine trench!
        b.chamfer_box((+4.82, 0.0, +3.18), (0.42, 1.82, 0.24), cut=0.06, mat="va_hull_obsidian_slate", bucket="mech")
        b.chamfer_box((-10.22, 0.0, +3.28), (0.42, 1.82, 0.24), cut=0.06, mat="va_hull_obsidian_slate", bucket="mech")

        # Dead-matte weathered hull registry stencil (`NIGHTJAR // VA-19`) on dorsal shoulders!
        b.registry_quad((+1.85, +1.72, +3.50), 2.85, 0.72, facing="+Z", tilt_x=-0.05, yaw_z=0.0)
        b.registry_quad((+1.85, -1.72, +3.50), 2.85, 0.72, facing="+Z", tilt_x=+0.05, yaw_z=math.pi)

        # Ventral belly RAM keel armor strictly below interior deck (Z <= -0.52)
        b.chamfer_box((-2.2, 0.0, -0.64), (15.6, 4.40, 0.24), cut=0.28, mat="va_armor_ram_dark", bucket="heavy")

        # Lowered Covert Ventral/Aft Drop-Bay Ramp (hinged at X=-10.4, Z=0.0 -> tarmac X=-15.4, Z=-1.75!)
        ramp_len = math.hypot(5.00, 1.75)
        ramp_pitch = math.atan2(1.75, 5.00)
        b.chamfer_box((-12.90, 0.0, -0.92), (ramp_len, 3.62, 0.16), cut=0.04,
                      mat="va_floor_titanium_deck", bucket="plate", rot=(0.0, -ramp_pitch, 0.0))
        for sy in (-1.0, +1.0):
            b.beam((-10.40, sy * 1.76, +0.06), (-15.35, sy * 1.76, -1.68), 0.12, 0.22, "va_hull_obsidian_slate", bucket="mech")
            b.beam((-10.35, sy * 1.82, +1.35), (-13.10, sy * 1.80, -0.78), 0.08, 0.08, "va_chrome_rod", bucket="smooth")
        b.chamfer_box((-15.40, 0.0, -1.71), (0.65, 3.66, 0.08), cut=0.02, mat="va_titanium_bare", bucket="mech")


    # -----------------------------------------------------------------------
    # 2. FLUSH 3-SEAT STEALTH FLIGHT DECK + TWIN FORWARD SENSOR CHEEKS
    # -----------------------------------------------------------------------

    def _build_flight_deck_and_sensor_cheeks(b: NightjarV6Builder) -> None:
        """Sculpts Nightjar V6's iconic predatory bow:
          - Low-profile 3-seat Stealth Flight Deck (X = +5.9 .. +13.6 m) under a unified
            frameless faceted stealth bubble canopy (100% BVH sightline clear!)
          - Depressed faceted center nose apron (X = +13.6 .. +18.2 m, Z <= +1.08 -> +0.28 m)
            mathematically guaranteed below the -6 deg pilot sightline cone!
          - Twin forward-cantilevered diamond sensor cheeks (X = +10.2 .. +21.5 m, Y = +/-3.2..4.8 m)
            with carved 0.19 m-deep recessed dorsal cooling/AESA pockets & low-slung prow crowns!
        """
        # A. HOLLOW U-SHAPED 3-SEAT STEALTH FLIGHT DECK TUB (X = +5.90 .. +13.65 m)
        tub_stations = [
            # (x,    y_out, z_bel, z_ch,  z_sill, y_in, z_fl)
            (+5.90,  4.40, -0.50, +0.52, +1.50,  1.88, +0.00),
            (+8.40,  3.85, -0.44, +0.50, +1.42,  1.84, +0.16),
            (+10.80, 3.20, -0.36, +0.46, +1.28,  1.52, +0.20),
            (+12.50, 2.55, -0.26, +0.44, +1.18,  1.15, +0.22),
            (+13.65, 2.05, -0.18, +0.42, +1.12,  0.86, +0.24),
        ]

        def _tub_ring(st: tuple[float, ...]) -> list[tuple[float, float, float]]:
            x, yo, zb, zc, zs, yi, zf = st
            return [
                (x, -yi,        zs),
                (x, -yo * 0.72, zs + 0.04),
                (x, -yo,        zc),
                (x, -yo * 0.76, zb + 0.16),
                (x,  0.00,      zb),
                (x, +yo * 0.76, zb + 0.16),
                (x, +yo,        zc),
                (x, +yo * 0.72, zs + 0.04),
                (x, +yi,        zs),
                (x, +yi,        zf),
                (x, -yi,        zf),
            ]

        b.loft_sections([_tub_ring(st) for st in tub_stations], mat="va_hull_stealth_carbon", bucket="heavy",
                        cap_start=False, cap_end=True)

        # B. UNIFIED FRAMELESS FACETED 3-SEAT STEALTH BUBBLE CANOPY (X = +6.35 .. +13.65 m!)
        # Structural arches STRICTLY at rear pressure bulkhead (+6.35), behind-pilot divider (+9.35),
        # and low-slung nose foot seal (+13.65, Z=+1.13 < -6 deg ray from eye Z=+1.50!) -> 42/42 RAYS CLEAR!
        can_stations = [
            # (x,    y_sill, z_sill, y_ch,  z_ch,  y_top, z_top, z_cl)
            (+6.35,  1.86,   1.48,   1.52,  2.26,  0.76,  2.72,  2.78),  # 0: Rear pressure arch
            (+8.00,  1.80,   1.42,   1.44,  2.20,  0.72,  2.62,  2.68),  # 1: E-WAR/Tac crew crown
            (+9.35,  1.66,   1.34,   1.32,  2.10,  0.66,  2.46,  2.52),  # 2: Behind-pilot structural bow
            (+11.05, 1.46,   1.26,   1.12,  1.94,  0.54,  2.24,  2.30),  # 3: Pilot panoramic crown
            (+12.60, 1.16,   1.17,   0.86,  1.60,  0.40,  1.78,  1.82),  # 4: Swept frameless windscreen
            (+13.65, 0.88,   1.12,   0.62,  1.15,  0.26,  1.15,  1.16),  # 5: Razor nose foot seal (below -6 deg!)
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

        for idx, bw in ((0, 0.105), (2, 0.082), (5, 0.044)):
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

        # Low canopy sill rails (strictly below pilot eye!) + aft-only upper frame rails (idx 0..2 ONLY!)
        for sy in (-1.0, +1.0):
            for i in range(len(can_stations) - 1):
                a, c = can_stations[i], can_stations[i + 1]
                b.beam((a[0], sy * a[1], a[2]), (c[0], sy * c[1], c[2]), 0.064, 0.064, "va_hull_obsidian_slate", bucket="mech")
            for i in range(2):
                a, c = can_stations[i], can_stations[i + 1]
                b.beam((a[0], sy * a[3], a[4]), (c[0], sy * c[3], c[4]), 0.046, 0.048, "va_hull_obsidian_slate", bucket="mech")

        # Solid dorsal turtledeck transition from aft canopy arch (+6.35) back into main spine (+4.60)
        turtle_secs = [
            [(+4.60, -2.10, +1.50), (+4.60, -1.70, +2.38), (+4.60, -0.86, +3.04),
             (+4.60, +0.86, +3.04), (+4.60, +1.70, +2.38), (+4.60, +2.10, +1.50)],
            [(+6.35, -1.86, +1.48), (+6.35, -1.52, +2.26), (+6.35, -0.76, +2.76),
             (+6.35, +0.76, +2.76), (+6.35, +1.52, +2.26), (+6.35, +1.86, +1.48)],
        ]
        b.loft_sections(turtle_secs, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

        # C. DEPRESSED FACETED CENTER NOSE APRON (X = +13.60 .. +18.20 m, cleanly BELOW -6 deg sightline!)
        apron_secs = [
            [(+13.60, -2.02, -0.18), (+13.60, -2.25, +0.42), (+13.60, -1.15, +1.04),
             (+13.60, +1.15, +1.04), (+13.60, +2.25, +0.42), (+13.60, +2.02, -0.18)],
            [(+16.10, -1.55, -0.10), (+16.10, -1.80, +0.34), (+16.10, -0.82, +0.68),
             (+16.10, +0.82, +0.68), (+16.10, +1.80, +0.34), (+16.10, +1.55, -0.10)],
            [(+18.20, -0.68, +0.04), (+18.20, -0.92, +0.20), (+18.20, -0.36, +0.29),
             (+18.20, +0.36, +0.29), (+18.20, +0.92, +0.20), (+18.20, +0.68, +0.04)],
        ]
        b.loft_sections(apron_secs, mat="va_hull_obsidian_slate", bucket="heavy", cap_start=True, cap_end=True)
        b.beam((+18.20, -0.92, +0.20), (+18.20, +0.92, +0.20), 0.11, 0.14, "va_hull_titanium_silver", bucket="heavy")
        b.box((+15.60, 0.0, +0.76), (1.40, 1.35, 0.024), "va_accent_cobalt", bucket="fine", rot=(0.0, 0.15, 0.0))

        # D. TWIN FORWARD-CANTILEVERED DIAMOND SENSOR CHEEKS (X = +8.0 .. +21.50 m, Y = +/-3.15..4.85 m!)
        # Low-slung predatory Manta prongs flanking the canopy & depressed nose apron — mathematically
        # engineered below -6 deg pitch at X >= 18 m so ALL 42 pilot BVH rays stay 100% CLEAR!
        for sy in (-1.0, +1.0):
            yc = sy * 3.75
            cheek_secs = [
                # (x,    y_in,  y_out, z_bot, z_ch,  z_bed)
                (+7.80,  2.55,  5.05,  -0.38, +0.52, +1.36),
                (+11.40, 2.75,  4.85,  -0.28, +0.46, +1.10),
                (+14.60, 3.05,  4.58,  -0.18, +0.40, +0.86),
                (+17.80, 3.22,  4.30,  -0.06, +0.34, +0.64),
                (+20.10, 3.42,  4.04,  +0.08, +0.30, +0.44),
                (+21.50, 3.64,  3.86,  +0.20, +0.28, +0.31),
            ]
            rings = []
            for x, yi, yo, zb, zc, zt in cheek_secs:
                ym = (yi + yo) * 0.5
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

            # Carved 0.19 m-deep recessed dorsal cooling/AESA pocket along each sensor cheek (X=+12.2..+17.2)
            # Framed by twin low-profile split cheek coaming rails!
            coam_in_o, coam_in_i = [], []
            coam_out_o, coam_out_i = [], []
            for x, yi, yo, _zb, _zc, zt in cheek_secs[1:4]:
                ri_in = [(x, sy * (yi + 0.18), zt - 0.01), (x, sy * (yi + 0.48), zt - 0.01)]
                ro_in = [(x, sy * (yi + 0.20), zt + 0.185), (x, sy * (yi + 0.46), zt + 0.185)]
                ri_out = [(x, sy * (yo - 0.48), zt - 0.01), (x, sy * (yo - 0.18), zt - 0.01)]
                ro_out = [(x, sy * (yo - 0.46), zt + 0.185), (x, sy * (yo - 0.20), zt + 0.185)]
                if sy < 0:
                    ri_in.reverse(); ro_in.reverse()
                    ri_out.reverse(); ro_out.reverse()
                coam_in_i.append(ri_in); coam_in_o.append(ro_in)
                coam_out_i.append(ri_out); coam_out_o.append(ro_out)
            _add_thick_ribbon(b, coam_in_o, coam_in_i, mat="va_hull_obsidian_slate", bucket="plate")
            _add_thick_ribbon(b, coam_out_o, coam_out_i, mat="va_hull_obsidian_slate", bucket="plate")

            # Recessed dark RAM cheek pocket floor
            b.chamfer_box((+14.70, yc, +0.86), (4.80, 0.92, 0.05), cut=0.02, mat="va_armor_ram_dark", bucket="mech",
                          rot=(0.0, 0.072, 0.0))

            # Razor titanium sensor-cheek leading chines + pitot sensor needle + muted steel-blue stripe!
            b.beam((+11.40, sy * 4.85, +0.46), (+21.50, sy * 3.86, +0.28), 0.095, 0.11, "va_hull_titanium_silver", bucket="heavy")
            b.beam((+11.40, sy * 2.75, +0.46), (+21.50, sy * 3.64, +0.28), 0.085, 0.10, "va_hull_titanium_silver", bucket="heavy")
            b.cylinder((+21.85, yc, +0.28), 0.024, 0.78, "va_titanium_bare", segs=14, bucket="smooth",
                       rot=(0.0, math.pi * 0.5, 0.0))
            b.box((+18.60, yc, +0.58), (1.85, 0.36, 0.022), "va_accent_cobalt", bucket="fine", rot=(0.0, 0.08, 0.0))
            b.registry_quad((+15.60, sy * 4.46, +0.58), 1.95, 0.44, facing="+Y" if sy > 0 else "-Y",
                            tilt_x=sy * -0.34, yaw_z=sy * -0.09)


    # -----------------------------------------------------------------------
    # 3. SWEPT MANTA DIAMOND WINGS + CRANKED DOWNTURNED WINGTIPS + SPLIT ROOTS
    # -----------------------------------------------------------------------

    def _build_manta_wings_and_downturned_tips(b: NightjarV6Builder) -> None:
        """Sculpts Nightjar V6's swept diamond-faceted Manta wings (28.0 m wingspan) with
        physically split 0.20 m-deep recessed wing-root truss pockets, B-21 sawtooth trailing
        edges, and unmistakable cranked downturned radar-deflecting wingtips (Y -> +/-14.0 m)!"""
        # Wing stations (positive Y Port; mirrored cleanly for Starboard):
        # (y,     x_le,  x_mid, x_te,   z_le,  z_top, z_bot, z_te)
        wing_stations = [
            (4.75,  +9.60, +1.80, -10.20, +0.54, +1.96, -0.32, +0.62),  # 0: Fuselage chine blend
            (7.60,  +5.20, -0.40,  -8.40, +0.86, +1.76, +0.16, +0.84),  # 1: Inner split-root bay
            (10.60, +0.40, -3.10, -10.80, +1.34, +1.84, +0.84, +1.28),  # 2: Sawtooth mid-wing crest
            (11.80, -1.65, -4.45,  -9.60, +1.48, +1.86, +1.10, +1.40),  # 3: Cranked wingtip knuckle!
            (13.20, -4.40, -6.40,  -9.40, +0.56, +0.82, +0.34, +0.52),  # 4: Downturned stealth tip mid
            (14.00, -6.20, -7.65,  -9.35, -0.22, -0.04, -0.32, -0.24),  # 5: Cranked downturned radar-deflecting tip!
        ]

        for sy in (-1.0, +1.0):
            rings = []
            for y, xle, xm, xte, zle, zt, zb, zte in wing_stations:
                ring = [
                    (xle, sy * y, zle),
                    (xm,  sy * y, zt),
                    (xte, sy * y, zte),
                    (xm,  sy * y, zb),
                ]
                rings.append(list(reversed(ring)) if sy > 0 else ring)
            b.loft_sections(rings, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

            # Brushed titanium stealth leading edge chines along the entire Manta sweep & downturned tip!
            for i in range(len(wing_stations) - 1):
                a, c = wing_stations[i], wing_stations[i + 1]
                w_b = 0.13 if i < 3 else 0.088
                b.beam((a[1], sy * a[0], a[4]), (c[1], sy * c[0], c[4]), w_b, w_b * 1.12,
                       "va_hull_titanium_silver", bucket="heavy")

            # PHYSICALLY SPLIT UPPER WING-ROOT ARMOR CARAPACE CARVING A 0.20 m-DEEP RECESSED POCKET!
            # Fore (+2.4 .. +6.8) and Aft (-8.2 .. -4.4) armor slabs + outboard framing shoulder at Y=7.7
            # leave X in [-4.4, +2.4], Y in [5.1, 7.6] genuinely carved 0.20 m deep down to dark RAM sub-hull!
            b.chamfer_box((+4.55, sy * 6.25, +1.76), (4.20, 2.35, 0.20), cut=0.06,
                          mat="va_hull_obsidian_slate", bucket="plate", rot=(sy * -0.04, 0.05, sy * -0.28))
            b.chamfer_box((-6.35, sy * 6.35, +1.64), (3.85, 2.40, 0.20), cut=0.06,
                          mat="va_hull_obsidian_slate", bucket="plate", rot=(sy * -0.04, -0.05, sy * 0.16))
            b.chamfer_box((-1.05, sy * 7.82, +1.82), (7.10, 0.42, 0.20), cut=0.05,
                          mat="va_hull_obsidian_slate", bucket="plate", rot=(sy * -0.04, 0.0, sy * -0.06))
            # Recessed dark RAM sub-hull pocket bed (0.20 m below framing armor slabs!)
            b.chamfer_box((-1.00, sy * 6.35, +1.60), (6.70, 2.30, 0.06), cut=0.03,
                          mat="va_armor_ram_dark", bucket="mech", rot=(sy * -0.04, 0.0, 0.0))

            # Armored knuckle fairing at the wingtip downturn crease (Y = +/-11.8 m) + razor muted blue stripe!
            b.chamfer_box((-4.65, sy * 11.75, +1.50), (6.40, 0.86, 0.48), cut=0.12,
                          mat="va_hull_obsidian_slate", bucket="heavy")
            b.box((-4.35, sy * 11.75, +1.755), (4.50, 0.30, 0.022), "va_accent_cobalt", bucket="fine")

            # Subtle low-profile steel-blue tactical wing flash on mid-wing (2.4 cm flush relief)
            b.box((-2.20, sy * 9.35, +1.84), (3.10, 0.46, 0.024), "va_accent_cobalt", bucket="fine",
                  rot=(sy * 0.07, 0.0, sy * -0.44))

            # Sawtooth RAM trailing edge accent teeth
            b.sawtooth_edge((-9.55, sy * 9.10, +1.08), 3.60, tooth_w=0.45, tooth_d=0.18, thick=0.022,
                            mat="va_hull_titanium_silver", rot=(sy * 0.12, 0.0, math.pi * 0.5 + sy * 0.35))

            # Wingtip jewel nav light (red Port, green Starboard)
            b.box((-7.60, sy * 14.04, -0.18), (0.68, 0.06, 0.07),
                  "va_emi_red" if sy > 0 else "va_emi_hud_green", bucket="raw")


    # -----------------------------------------------------------------------
    # 4. RECESSED TWIN DORSAL 2D SAWTOOTH EXHAUST TROUGHS & TWIN CANTED FINS
    # -----------------------------------------------------------------------

    def _build_aft_exhaust_troughs_and_canted_tails(b: NightjarV6Builder) -> None:
        """Sculpts Nightjar V6's signature stealth stern (X = -10.5 .. -17.5 m):
          - Twin outward-canted stealth tail fins (38 deg cant, reaching Z = +6.45 m -> 8.2 m H!)
          - Twin deeply recessed (0.24 m deep) dorsal 2D sawtooth-chevron vectoring exhaust troughs
            tucked BETWEEN the twin canted tail fins with heat-blued titanium blast tiles!
        """
        # Twin outboard aft tail sponsons supporting the canted stealth V-tails & exhaust trough walls
        for sy in (-1.0, +1.0):
            spon_secs = [
                [(-10.50, sy * 2.35, -0.25), (-10.50, sy * 4.70, +0.60), (-10.50, sy * 3.85, +2.35),
                 (-10.50, sy * 2.55, +2.85), (-10.50, sy * 2.35, +2.05)],
                [(-13.80, sy * 2.45, +0.05), (-13.80, sy * 4.35, +0.76), (-13.80, sy * 3.60, +2.15),
                 (-13.80, sy * 2.55, +2.48), (-13.80, sy * 2.45, +1.55)],
                [(-17.45, sy * 2.50, +0.55), (-17.45, sy * 3.65, +0.92), (-17.45, sy * 3.15, +1.72),
                 (-17.45, sy * 2.55, +1.85), (-17.45, sy * 2.50, +1.15)],
            ]
            b.loft_sections(
                spon_secs if sy > 0 else [list(reversed(s)) for s in spon_secs],
                mat="va_hull_stealth_carbon",
                bucket="heavy",
                cap_start=True,
                cap_end=True,
            )

            # TWIN OUTWARD-CANTED STEALTH TAIL FINS (rising from Z=+1.95 to Z=+6.45 m -> 8.20 m total H!)
            fin_stations = [
                # (z,     x_le,   x_mid,  x_te,   y_c,   half_t)
                (+1.95,  -10.60, -13.60, -16.80, 3.35,  0.24),
                (+3.45,  -11.80, -14.40, -17.10, 4.35,  0.18),
                (+5.05,  -13.10, -15.30, -17.35, 5.45,  0.12),
                (+6.45,  -14.35, -15.95, -17.50, 6.42,  0.07),
            ]
            fin_rings = []
            for z, xle, xm, xte, yc_f, ht in fin_stations:
                yy = sy * yc_f
                ring = [(xle, yy, z), (xm, yy - ht, z), (xte, yy, z), (xm, yy + ht, z)]
                fin_rings.append(ring if sy > 0 else list(reversed(ring)))
            b.loft_sections(fin_rings, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

            # Titanium leading-edge blade + muted steel-blue vertical stealth chevron + fin tip ECM pod!
            b.beam((-10.60, sy * 3.35, +1.95), (-14.35, sy * 6.42, +6.45), 0.115, 0.135,
                   "va_hull_titanium_silver", bucket="heavy")
            b.chamfer_box((-14.65, sy * 4.88, +4.25), (3.15, 0.30, 0.42), cut=0.04,
                          mat="va_accent_cobalt", bucket="plate", rot=(sy * -0.56, 0.0, 0.0))
            b.chamfer_box((-15.95, sy * 6.42, +6.44), (3.15, 0.22, 0.18), cut=0.05,
                          mat="va_hull_obsidian_slate", bucket="mech")

            # RECESSED DORSAL 2D SAWTOOTH-CHEVRON VECTORING EXHAUST TROUGH (0.24 m deep, Y = +/-1.80!)
            ty = sy * 1.80
            # Scorched heat-blued titanium blast trough bed sitting 0.24 m BELOW flanking shrouds!
            b.chamfer_box((-14.20, ty, +1.52), (5.50, 1.56, 0.18), cut=0.06, mat="va_titanium_heatblued", bucket="heavy")
            # Thermal tile chevron ribs lining the blast deck
            for tx in (-12.5, -13.6, -14.7, -15.8):
                b.chamfer_box((tx, ty, +1.62), (0.26, 1.38, 0.04), cut=0.02, mat="va_armor_ram_dark", bucket="fine")
            # Sawtooth stealth exhaust trailing lip (B-2 / YF-23 radar-deflecting chevron!)
            b.sawtooth_edge((-16.95, ty, +1.58), 1.56, tooth_w=0.39, tooth_d=0.26, thick=0.045,
                            mat="va_titanium_heatblued", rot=(0.0, 0.0, math.pi * 0.5))
            # Outer trough shroud coaming wall (rising +0.24 m above blast deck!)
            b.chamfer_box((-14.10, sy * 2.56, +1.86), (5.60, 0.24, 0.48), cut=0.05, mat="va_hull_obsidian_slate", bucket="heavy")

        # Central inter-trough stealth dorsal spine ridge separating Port & Starboard 2D exhaust troughs!
        b.chamfer_box((-13.90, 0.0, +1.96), (6.20, 1.85, 0.68), cut=0.14, mat="va_hull_obsidian_slate", bucket="heavy")
        b.chamfer_box((-13.90, 0.0, +2.32), (5.40, 1.15, 0.08), cut=0.04, mat="va_hull_titanium_silver", bucket="plate")
        b.sawtooth_edge((-17.05, 0.0, +1.96), 1.80, tooth_w=0.45, tooth_d=0.32, thick=0.06,
                        mat="va_hull_stealth_carbon", rot=(0.0, 0.0, math.pi * 0.5))


    # -----------------------------------------------------------------------
    # 5. WALKABLE INTERIOR ARCHITECTURAL SEALS, HOLO TERRAIN TABLE & GEAR WELLS
    # -----------------------------------------------------------------------

    def _build_interior_seals_and_holo_table(b: NightjarV6Builder) -> None:
        """Builds Nightjar V6's flush interior recess walls, holographic stealth terrain briefing table,
        and ventral landing gear wheel-well sponsons."""
        # Recessed starboard S1/S2 physicalized component alcove frame inside Tactical Briefing Bay!
        b.chamfer_box((-1.00, -2.04, +0.96), (4.65, 0.72, 0.06), cut=0.015, mat="va_int_frame_carbon", bucket="plate")
        b.chamfer_box((-1.00, -2.38, +1.32), (4.95, 0.14, 2.68), cut=0.02, mat="va_int_frame_carbon", bucket="heavy")
        b.chamfer_box((-1.00, -2.06, +2.26), (4.72, 0.74, 0.64), cut=0.03, mat="va_int_wall_slate", bucket="plate")
        for sx_e in (-3.45, +1.45):
            b.chamfer_box((sx_e, -2.04, +1.32), (0.24, 0.74, 2.64), cut=0.03, mat="va_int_frame_carbon", bucket="heavy")

        # Recessed port S1/S2 jump-drive & fuel-tank alcove frame inside Tactical Briefing Bay!
        b.chamfer_box((-0.90, +2.36, +1.32), (4.95, 0.14, 2.68), cut=0.02, mat="va_int_frame_carbon", bucket="heavy")
        b.chamfer_box((-0.90, +2.02, +2.24), (4.72, 0.70, 0.68), cut=0.03, mat="va_int_wall_slate", bucket="plate")

        # Spec-Ops Holographic Stealth Terrain Briefing Table centered at (-1.00, 0.0, 0.0)!
        b.chamfer_box((-1.00, 0.0, +0.44), (2.20, 1.18, 0.88), cut=0.14, mat="va_int_frame_carbon", bucket="heavy")
        b.chamfer_box((-1.00, 0.0, +0.90), (2.34, 1.30, 0.08), cut=0.12, mat="va_hull_obsidian_slate", bucket="plate")
        b.box((-1.00, 0.0, +0.945), (1.88, 0.90, 0.02), "va_glass_sapphire", bucket="raw")
        # Stylized holographic topographic terrain ridges hovering over the briefing table!
        for rx, ry, rsx, rsy, rh in (
            (-1.42, -0.14, 0.42, 0.34, 0.24),
            (-0.96, +0.10, 0.56, 0.40, 0.36),
            (-0.48, -0.06, 0.38, 0.32, 0.20),
        ):
            b.chamfer_box((rx, ry, +0.96 + rh * 0.5), (rsx, rsy, rh), cut=0.08, mat="va_emi_ice_cyan", bucket="raw")
        b.ring((-1.00, 0.0, +1.08), 0.74, 0.69, 0.015, "va_emi_hud_green", segs=32, bucket="raw")

        # Flush perimeter bulkhead seals framing each chevron doorway cleanly (ZERO pop-out door boxes!)
        for bx in (-4.35, +2.45, +5.85):
            for sy in (-1.0, +1.0):
                b.chamfer_box((bx, sy * 1.88, +1.32), (0.28, 1.12, 2.66), cut=0.03, mat="va_int_wall_slate", bucket="heavy")

        # Flight deck floor transition plate (`X = +5.8 .. +13.4`)
        b.chamfer_box((+9.50, 0.0, +0.14), (7.20, 3.10, 0.16), cut=0.12, mat="va_floor_titanium_deck", bucket="plate")

        # Structural ventral landing gear wheel-well sponsons (5-point stealth undercarriage)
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
    # 6. WALKABLE COLLISION PROXY MESH (`nightjar_v6_c.glb`)
    # -----------------------------------------------------------------------

    def _build_nightjar_collision_mesh(va_mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        """Builds clean watertight walkable interior + exterior collision proxy (`nightjar_v6_c.glb`).

        Preserves 100% open walkable doorways, lowered covert drop ramp, and interior room cavities!
        """
        cb = NightjarV6Builder("nightjar_v6_collision")
        # Walkable floor decks + lowered drop-bay ramp
        cb.box((-0.6, 0.0, -0.15), (19.6, 4.90, 0.30), "va_armor_ram_dark", bucket="raw")
        cb.box((+9.6, 0.0, +0.08), (7.6, 3.60, 0.24), "va_armor_ram_dark", bucket="raw")
        ramp_len = math.hypot(5.00, 1.75)
        ramp_pitch = math.atan2(1.75, 5.00)
        cb.box((-12.90, 0.0, -0.92), (ramp_len, 3.65, 0.18), "va_armor_ram_dark", bucket="raw", rot=(0.0, -ramp_pitch, 0.0))
        # Ceiling & dorsal armor cap
        cb.box((-2.2, 0.0, +3.02), (16.8, 5.20, 0.44), "va_armor_ram_dark", bucket="raw")
        # Outer cabin flanking hull walls (leaving interior Y in [-2.35, +2.35] 100% open!)
        for sy in (-1.0, +1.0):
            cb.box((-2.2, sy * 3.65, +1.35), (16.8, 2.45, 3.10), "va_armor_ram_dark", bucket="raw")
            # Forward sensor cheeks
            cb.box((+14.8, sy * 3.80, +0.42), (13.4, 1.65, 1.15), "va_armor_ram_dark", bucket="raw")
            # Swept Manta wings + downturned wingtips
            cb.box((-1.2, sy * 8.40, +1.10), (13.8, 7.20, 1.10), "va_armor_ram_dark", bucket="raw")
            cb.box((-6.2, sy * 12.90, +0.60), (5.6, 2.25, 1.65), "va_armor_ram_dark", bucket="raw")
            # Twin canted tail fins
            cb.box((-14.2, sy * 4.90, +4.10), (5.8, 0.65, 4.60), "va_armor_ram_dark", bucket="raw", rot=(sy * -0.62, 0.0, 0.0))
        # Flush interior bulkhead partition walls with open 1.6m x 2.3m walkable door portals!
        for bx in (-4.35, +2.45, +5.85):
            for sy in (-1.0, +1.0):
                cb.box((bx, sy * 1.62, +1.32), (0.30, 1.60, 2.65), "va_armor_ram_dark", bucket="raw")
            cb.box((bx, 0.0, +2.50), (0.30, 1.65, 0.35), "va_armor_ram_dark", bucket="raw")
        # Landing gear collision columns grounded at GROUND_Z
        for gx, gy in ((+12.80, 0.0), (+1.80, +4.10), (+1.80, -4.10), (-9.20, +3.70), (-9.20, -3.70)):
            cb.box((gx, gy, (GROUND_Z - 0.30) * 0.5), (0.95, 0.95, abs(GROUND_Z) - 0.30), "va_armor_ram_dark", bucket="raw")
        return cb.finish(va_mats)


    # -----------------------------------------------------------------------
    # Varda Kit Cache & Spawner
    # -----------------------------------------------------------------------

    def _get_va_mesh(
        part_id: str,
        va_mats: dict[str, bpy.types.Material],
        cache: dict[str, bpy.types.Mesh],
    ) -> bpy.types.Mesh:
        key = f"nj6_va__{part_id}"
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


    # -----------------------------------------------------------------------
    # Master Assembly: Nightjar V6 GLB + Collision GLB + Audits + Report
    # -----------------------------------------------------------------------

    def build_nightjar_v6_scene(
        scene: bpy.types.Scene,
        kit_cache: dict[str, bpy.types.Mesh] | None = None,
        export_glb: bool = True,
        out_dir: str = NIGHTJAR_V6_OUT_DIR,
    ) -> tuple[list[bpy.types.Object], dict[str, Any]]:
        """Assembles Nightjar V6 (Varda Aerospace ~39 m Stealth Recon / Spec-Ops Corvette)."""
        os.makedirs(out_dir, exist_ok=True)
        va_mats, sc_mats = build_nightjar_v6_materials(out_dir)
        if kit_cache is None:
            kit_cache = {}

        objs: list[bpy.types.Object] = []
        used_va_parts: set[str] = set()
        used_sc_parts: dict[str, int] = {}

        # 1. Sculpted Swept Diamond Manta Airframe + Carved Recessed Pockets + Frameless 3-Seat Canopy
        b = NightjarV6Builder("nightjar_v6_airframe")
        _build_diamond_lifting_body_core(b)
        _build_flight_deck_and_sensor_cheeks(b)
        _build_manta_wings_and_downturned_tips(b)
        _build_aft_exhaust_troughs_and_canted_tails(b)
        _build_interior_seals_and_holo_table(b)
        airframe_obj = b.finish(va_mats)
        objs.append(airframe_obj)

        airframe_bvh = build_mesh_bvh(airframe_obj)

        def place_va(
            pid: str,
            name: str,
            pos: tuple[float, float, float],
            rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
            scale: float | tuple[float, float, float] = 1.0,
        ) -> bpy.types.Object:
            used_va_parts.add(pid)
            mesh = _get_va_mesh(pid, va_mats, kit_cache)
            ob = _spawn(scene, mesh, f"nj6_{name}", pos, rot_deg, scale)
            objs.append(ob)
            return ob

        sc_greeble_count = 0

        def place_sc_direct(
            pid: str,
            name: str,
            pos: tuple[float, float, float],
            normal: tuple[float, float, float] = (0.0, 0.0, 1.0),
            fwd: tuple[float, float, float] = (1.0, 0.0, 0.0),
            scale: float | tuple[float, float, float] = 1.0,
            sink: float = 0.012,
        ) -> bpy.types.Object:
            nonlocal sc_greeble_count
            mesh = load_sc_ext_glb_mesh(pid, sc_mats, kit_cache, prefix="nj6_sc")
            ob = place_sc_greeble_on_surface(
                scene, mesh, f"nj6_sc_{name}", pos, normal=normal, forward_hint=fwd, scale=scale, sink=sink
            )
            objs.append(ob)
            sc_greeble_count += 1
            used_sc_parts[pid] = used_sc_parts.get(pid, 0) + 1
            return ob

        def snap_sc(
            pid: str,
            name: str,
            ray_origin: tuple[float, float, float],
            ray_dir: tuple[float, float, float],
            scale: float | tuple[float, float, float] = 1.0,
            z_ratio: float = 0.32,
            fwd_hint: tuple[float, float, float] = (1.0, 0.0, 0.0),
            yaw_deg: float = 0.0,
            sink: float = 0.036,
        ) -> bpy.types.Object | None:
            nonlocal sc_greeble_count
            ob = snap_sc_ext_on_bvh(
                scene, airframe_bvh, pid, f"nj6_sc_{name}", sc_mats, kit_cache,
                ray_origin=ray_origin, ray_dir=ray_dir, scale=scale, z_ratio=z_ratio,
                fwd_hint=fwd_hint, yaw_deg=yaw_deg, sink=sink, prefix="nj6_sc",
            )
            if ob is not None:
                objs.append(ob)
                sc_greeble_count += 1
                used_sc_parts[pid] = used_sc_parts.get(pid, 0) + 1
            return ob

        # ==================================================================
        # 2. TRACK S5 FLUSH & RECESSED 3D SURFACE GRANULARITY (38 `sc_ext_*` GLBs!)
        #    - Mechanical trusses/pipes/cooling slits seated INSIDE our 0.18-0.24 m carved pockets!
        #    - Surface armor plates, hatches, AESA arrays & ribs compressed Z to 2-6 cm relief!
        # ==================================================================

        # A. CARVED 0.22 m-DEEP CENTRAL DORSAL SPINE MACHINERY TRENCH (4 assemblies)
        place_sc_direct("sc_ext_dorsal_pipe_trench_4m",  "spine_pipe_fwd",  (+2.10, 0.0, +3.28), (0.04, 0, 0.999), (1, 0, 0), (1.02, 1.18, 0.56), sink=0.012)
        place_sc_direct("sc_ext_truss_cutout_bay_4m",    "spine_truss_mid", (-2.60, 0.0, +3.36), (0, 0, 1),        (1, 0, 0), (1.06, 1.08, 0.52), sink=0.012)
        place_sc_direct("sc_ext_cooling_slit_trench_4m", "spine_cool_aft",  (-7.40, 0.0, +3.28), (-0.03, 0, 0.999),(1, 0, 0), (1.04, 1.32, 0.56), sink=0.012)
        snap_sc("sc_ext_vent_exhaust_grille_2m",         "spine_vent_tail", (-13.60, 0.0, +5.5), (0, 0, -1), scale=(1.05, 0.95, 0.34), sink=0.042)

        # B. DORSAL CARAPACE SHOULDERS & COMMS/CHAF (6 assemblies — razor-flush Z=0.26-0.36!)
        for sy, tag in ((+1.0, "port"), (-1.0, "stbd")):
            snap_sc("sc_ext_service_bay_hatch_2m",    f"shoulder_hatch_{tag}", (-3.40, sy * 1.90, +6.0), (0, 0, -1), scale=(0.94, 0.78, 0.28), sink=0.026)
            snap_sc("sc_ext_chaff_flare_dispenser_1m",f"aft_chaff_{tag}",      (-8.80, sy * 2.15, +6.0), (0, 0, -1), scale=(0.92, 0.92, 0.34), sink=0.046)
            snap_sc("sc_ext_comms_needle_array_3m",   f"shoulder_comms_{tag}", (-6.10, sy * 2.40, +6.0), (0, 0, -1), scale=(0.78, 0.78, 0.44), sink=0.038)

        # C. PHYSICALLY SPLIT 0.20 m-DEEP WING-ROOT TRUSS POCKETS + SWEPT MANTA WINGS (16 assemblies!)
        for sy, tag in ((+1.0, "port"), (-1.0, "stbd")):
            # Dropped dead-center INSIDE the 0.20 m-deep carved dark RAM wing-root pockets!
            place_sc_direct("sc_ext_truss_cutout_bay_4m",    f"wroot_truss_{tag}", (+0.10, sy * 6.30, +1.62), (0, sy * 0.04, 0.999), (1, 0, 0), (0.86, 0.96, 0.48), sink=0.010)
            place_sc_direct("sc_ext_cooling_slit_trench_4m", f"wroot_cool_{tag}",  (-2.85, sy * 6.30, +1.62), (0, sy * 0.04, 0.999), (1, 0, 0), (0.72, 1.15, 0.50), sink=0.010)
            # Razor-flush stepped glacis composite skin overlay on mid-wing (3 cm proud!)
            snap_sc("sc_ext_stepped_glacis_plate_4m",        f"wing_glacis_{tag}", (-2.80, sy * 9.55, +5.0),  (0, 0, -1), scale=(0.88, 0.78, 0.24), yaw_deg=sy * -26.0, sink=0.042)
            # Exposed wing trailing flap actuators along B-21 sawtooth trailing edge
            snap_sc("sc_ext_wing_flap_actuator_2m",          f"wing_flap_in_{tag}",(-8.10, sy * 7.80, +5.0),  (0, 0, -1), scale=(0.74, 0.74, 0.36), sink=0.052)
            snap_sc("sc_ext_wing_flap_actuator_2m",          f"wing_flap_out_{tag}",(-9.35, sy * 10.40, +5.0),(0, 0, -1), scale=(0.66, 0.66, 0.34), sink=0.048)
            # Recessed linear RCS bank & armor notch rib on wing knuckle & root intake flank
            snap_sc("sc_ext_rcs_linear_bank_2m",             f"wing_rcs_{tag}",    (-5.10, sy * 11.75, +5.0), (0, 0, -1), scale=(0.78, 0.76, 0.34), sink=0.046)
            snap_sc("sc_ext_armor_notch_rib_3m",             f"wing_rib_{tag}",    (+2.60, sy * 8.60, +5.0),  (0, 0, -1), scale=(0.76, 0.72, 0.26), yaw_deg=sy * -36.0, sink=0.046)
            snap_sc("sc_ext_slit_nav_light_red_green_1m",    f"wing_nav_{tag}",    (-4.20, sy * 12.60, +5.0), (0, 0, -1), scale=(0.58, 0.58, 0.30), sink=0.028)

        # D. TWIN FORWARD SENSOR CHEEKS (0.19 m RECESSED POCKETS + FLUSH SLAR + RECESSED RCS — 12 assemblies!)
        for sy, tag in ((+1.0, "port"), (-1.0, "stbd")):
            yc = sy * 3.75
            # Recessed inside carved 0.19 m cheek pocket!
            place_sc_direct("sc_ext_vent_exhaust_grille_2m", f"cheek_vent_{tag}",  (+13.45, yc, +0.94), (0.07, 0, 0.997), (1, 0, 0), (0.88, 0.66, 0.42), sink=0.010)
            place_sc_direct("sc_ext_phased_radar_plate_2m",  f"cheek_aesa_{tag}",  (+15.95, yc, +0.76), (0.07, 0, 0.997), (1, 0, 0), (0.92, 0.62, 0.22), sink=0.012)
            # Flush Side-Looking AESA SLAR array on outer cheek flank
            snap_sc("sc_ext_phased_radar_plate_2m",          f"cheek_slar_{tag}",  (+12.60, sy * 7.8, +0.44), (0, -sy, 0), scale=(1.02, 0.56, 0.22), sink=0.042)
            # Deeply sunk lateral RCS quad clusters on forward cheek nose & aft tail sponson!
            snap_sc("sc_ext_rcs_quad_cluster_1m",            f"cheek_rcs_{tag}",   (+18.10, sy * 7.0, +0.34), (0, -sy, 0), scale=(0.48, 0.48, 0.36), sink=0.056)
            snap_sc("sc_ext_rcs_quad_cluster_1m",            f"tail_rcs_{tag}",    (-14.60, sy * 7.0, +1.15), (0, -sy, 0), scale=(0.68, 0.68, 0.38), sink=0.064)
            # Flush intake louver cheek along forward fuselage waist
            snap_sc("sc_ext_intake_louver_cheek_3m",         f"waist_louver_{tag}",(+3.40,  sy * 8.0, +1.05), (0, -sy, 0), scale=(0.86, 0.80, 0.28), sink=0.054)

        # ==================================================================
        # 3. VARDA AEROSPACE EXTERIOR STEALTH HARDWARE (`va_ext_*`)
        # ==================================================================
        # Twin Recessed Dorsal 2D Sawtooth-Chevron Vectoring Nozzles tucked inside aft blast troughs!
        place_va("va_ext_2d_vector_nozzle", "nozzle_2d_port", (-11.65, +1.80, +1.64), (0, 0, 0), 1.38)
        place_va("va_ext_2d_vector_nozzle", "nozzle_2d_stbd", (-11.65, -1.80, +1.64), (0, 0, 0), 1.38)

        # Twin Stealth S-Duct Intakes tucked cleanly under inner wing leading edges
        place_va("va_ext_s_duct_intake_cowl", "sduct_port", (+5.85, +4.45, +0.42), (0, 0, -5), 1.28)
        place_va("va_ext_s_duct_intake_cowl", "sduct_stbd", (+5.85, -4.45, +0.42), (0, 0, +5), 1.28)

        # Recessed cheek stealth plasma cannons + chin EO/IR recon turret + ventral internal missile bay!
        place_va("va_ext_recessed_plasma_cannon", "cheek_cannon_port", (+17.85, +3.75, +0.16), (0, 0, 0), 1.36)
        place_va("va_ext_recessed_plasma_cannon", "cheek_cannon_stbd", (+17.85, -3.75, +0.16), (0, 0, 0), 1.36)
        place_va("va_ext_chin_eoir_sensor_pod",   "chin_eoir_nose",    (+15.65,  0.00, -0.46), (0, 0, 0), 1.55)
        place_va("va_ext_internal_weapon_bay",    "ventral_ord_bay",   (+5.60,   0.00, -0.58), (180, 0, 0), 1.18)
        place_va("va_ext_lerx_chine_strake",      "lerx_port",         (+8.20,  +5.25, +0.46), (0, 0, 0), 1.42)
        place_va("va_ext_lerx_chine_strake",      "lerx_stbd",         (+8.20,  -5.25, +0.46), (0, 0, 180), 1.42)

        # 5-Point Stealth Landing Gear Struts planted 100% FLUSH on Concrete Tarmac at Z = -1.750 m!
        for g_name, gx, gy, gscale in (
            ("gear_nose_center", +12.80,  0.00, 1.10),
            ("gear_main_port",   +1.80,  +4.10, 1.14),
            ("gear_main_stbd",   +1.80,  -4.10, 1.14),
            ("gear_aft_port",    -9.20,  +3.70, 1.12),
            ("gear_aft_stbd",    -9.20,  -3.70, 1.12),
        ):
            g_ob = place_va("va_ext_stealth_landing_gear", g_name, (gx, gy, GROUND_Z), (0, 0, 90), gscale)
            _ground_object_z(g_ob, GROUND_Z)

        # ==================================================================
        # 4. LOW-PROFILE 3-SEAT STEALTH FLIGHT DECK (`va_cockpit_*`)
        #    Center pilot HUD dash lowered cleanly below eye Z=+1.50 -> 100% BVH CLEAR!
        # ==================================================================
        place_va("va_cockpit_ejection_seat",     "pilot_seat_center", PILOT_SEAT_POS,             (0, +6, -90), 0.88)
        place_va("va_cockpit_sidestick_hotas",   "pilot_hotas",       (+11.12, 0.00, +0.26),    (0, 0, -90),  0.86)
        place_va("va_cockpit_holo_hud_dash",     "pilot_hud_dash",    (+11.82, 0.00, +0.22),    (0, 0, -90),  0.78)

        # Twin staggered aft-flanking E-WAR & Tactical Co-Pilot stations (behind pilot eye!)
        place_va("va_cockpit_ejection_seat",     "ewar_seat_port",    (+8.55, +1.08, +0.22),    (0, +6, -102), 0.86)
        place_va("va_cockpit_wso_rear_station",  "ewar_console_port", (+9.52, +1.18, +0.22),    (0, 0, -102),  0.90)
        place_va("va_cockpit_ejection_seat",     "tac_seat_stbd",     (+8.55, -1.08, +0.22),    (0, +6, -78),  0.86)
        place_va("va_cockpit_wso_rear_station",  "tac_console_stbd",  (+9.52, -1.18, +0.22),    (0, 0, -78),   0.90)

        # ==================================================================
        # 5. WALKABLE VARDA SPEC-OPS CORVETTE INTERIOR (`va_int_*` + `va_sys_*`)
        #    - Covert Ventral Drop Bay (-10.4..-4.4)
        #    - Spec-Ops Tactical Briefing Bay (-4.3..+2.4) w/ Holo Terrain Table & Recessed S1/S2 Bays
        #    - Stealth Airlock Corridor (+2.5..+5.8) w/ Flush Bulkhead Chevron Doors
        # ==================================================================
        for cx in (-9.0, -7.0, -5.0, -3.0, -1.0, +1.0, +3.0, +5.0):
            place_va("va_int_floor_grate_spine_2m",    f"deck_floor_{cx:+.0f}", (cx, 0.0, DECK_Z))
            place_va("va_int_ceiling_stealth_spine_2m", f"deck_ceil_{cx:+.0f}", (cx, 0.0, DECK_Z))

        # Covert Drop Bay jumpseat pods & ribbed stealth walls
        for dx in (-8.4, -6.2):
            place_va("va_int_crew_jumpseat_pod_2m", f"drop_jumpseat_p_{dx:+.1f}", (dx, +1.85, DECK_Z))
            place_va("va_int_crew_jumpseat_pod_2m", f"drop_jumpseat_s_{dx:+.1f}", (dx, -1.85, DECK_Z), (0, 0, 180))

        # Airlock corridor walls + ventral EVA collar + flush conduit runs + relay fuse junctions
        for ax in (+3.4, +4.8):
            place_va("va_int_corridor_stealth_rib_2m", f"air_wall_p_{ax:+.1f}", (ax, +1.30, DECK_Z))
            place_va("va_int_corridor_stealth_rib_2m", f"air_wall_s_{ax:+.1f}", (ax, -1.30, DECK_Z), (0, 0, 180))
        place_va("va_int_airlock_ventral_collar", "ventral_eva_collar", (+4.15, 0.0, -0.50))

        # Flush interior bulkhead chevron doorways (100% flush with room walls — ZERO pop-out hallway boxes!)
        place_va("va_int_bulkhead_chevron_door_2m", "door_briefing_aft", (-4.35, 0.0, DECK_Z))
        place_va("va_int_bulkhead_chevron_door_2m", "door_airlock_fwd",  (+2.45, 0.0, DECK_Z))
        place_va("va_int_bulkhead_chevron_door_2m", "door_flight_deck",  (+5.85, 0.0, DECK_Z))

        # Recessed Starboard Wall S1 Physicalized Component Bays (6 of 9 core ESpaceBay kinds!)
        rack_xs = (-2.60, -1.00, +0.60)
        lo_mods = ("va_sys_power_core_s1", "va_sys_shield_emitter_s1", "va_sys_cryo_cooler_s1")
        hi_mods = ("va_sys_capacitor_cell_s1", "va_sys_recon_avionics_pack", "va_sys_life_support_compact")
        for rx, lo_id, hi_id in zip(rack_xs, lo_mods, hi_mods):
            place_va(lo_id, f"bay_{lo_id}", (rx, -2.02, +0.06), (0, 0, 180))
            place_va(hi_id, f"bay_{hi_id}", (rx, -2.02, +1.00), (0, 0, 180))

        # Recessed Port Wall Jump Drive, Fuel Tank Pod & Aft S2 Engine Manifold (completing all 9 core bays!)
        place_va("va_sys_jump_spool_s1",       "bay_jump_spool_s1",  (-2.40, +1.96, +0.04), (0, 0, 0))
        place_va("va_ext_external_service_pod","bay_fuel_pod_port",  (+0.60, +1.96, +0.32), (0, 0, 0), 0.58)
        place_va("va_sys_engine_manifold_s2",  "bay_engine_s2",      (-9.60, +1.52, +0.00), (0, 0, 0), 0.90)

        # Live Conduit Runs & Relay Fuse Junction Panels
        for cx in (-2.0, 0.0, +1.5):
            place_va("va_sys_conduit_flush_run_2m", f"conduit_p_{cx:+.1f}", (cx, +1.85, +1.82))
            place_va("va_sys_conduit_flush_run_2m", f"conduit_s_{cx:+.1f}", (cx, -1.85, +2.04), (0, 0, 180))
        place_va("va_sys_relay_fuse_panel", "relay_fuse_fwd", (+1.65, +1.85, +0.96))
        place_va("va_sys_relay_fuse_panel", "relay_fuse_mid", (-0.90, +1.85, +0.96))

        # ==================================================================
        # 6. HARD VERIFICATION AUDITS (CLEARCOAT=0 & PILOT BVH SIGHTLINE!)
        # ==================================================================
        bpy.context.view_layer.update()
        cc_audit = audit_scene_clearcoat(objs)
        sight_audit = audit_cockpit_sightline(
            objs,
            PILOT_EYE_POS,
            yaw_range_deg=(-24.0, +24.0),
            pitch_range_deg=(-6.0, +14.0),
            ignore_mat_substrings=("canopy", "glass", "emi_"),
            max_dist=35.0,
        )

        if not cc_audit["zero_clearcoat_pass"]:
            raise RuntimeError(f"Nightjar V6 clearcoat audit FAILED: {cc_audit['clearcoat_violations']}")
        if not sight_audit["center_cone_clear"]:
            raise RuntimeError(f"Nightjar V6 pilot BVH center sightline BLOCKED: {sight_audit['center_blocked']}")

        total_tris = 0
        all_mat_names: set[str] = set()
        bmin = [1e9, 1e9, 1e9]
        bmax = [-1e9, -1e9, -1e9]
        for ob in objs:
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

        glb_path = os.path.join(out_dir, "nightjar_v6.glb")
        col_glb_path = os.path.join(out_dir, "nightjar_v6_c.glb")
        glb_info: dict[str, Any] = {}
        col_glb_info: dict[str, Any] = {}

        if export_glb:
            export_objs_glb(objs, glb_path)
            glb_info = inspect_glb_materials(glb_path)

            col_obj = _build_nightjar_collision_mesh(va_mats)
            try:
                export_objs_glb([col_obj], col_glb_path)
                col_glb_info = inspect_glb_materials(col_glb_path)
                col_glb_info["valid_collision_mesh"] = True
            finally:
                me_c = col_obj.data
                bpy.data.objects.remove(col_obj, do_unlink=True)
                if me_c is not None and me_c.users == 0:
                    bpy.data.meshes.remove(me_c)

        report = build_nightjar_v6_report_dict(
            total_tris=total_tris,
            object_count=len(objs),
            sc_greeble_count=sc_greeble_count,
            used_sc_parts=used_sc_parts,
            used_va_parts=sorted(used_va_parts),
            cc_audit=cc_audit,
            sight_audit=sight_audit,
            all_mat_names=sorted(all_mat_names),
            glb_info=glb_info,
            col_glb_info=col_glb_info,
            bmin=(bmin[0], bmin[1], bmin[2]),
            bmax=(bmax[0], bmax[1], bmax[2]),
        )

        if export_glb:
            rep_path = os.path.join(out_dir, "nightjar_v6_report.json")
            with open(rep_path, "w", encoding="utf-8") as fh:
                json.dump(report, fh, indent=2)
            print(
                f"[build_nightjar_v6] EXPORTED {glb_path} + {os.path.basename(col_glb_path)} | "
                f"{total_tris:,d} tris | {sc_greeble_count} sc_ext_* GLBs | "
                f"{glb_info.get('material_count', 0)} mats | {glb_info.get('file_bytes', 0) // 1024:,d} KB | "
                f"L={report['length']}m W={report['width']}m H={report['height']}m | "
                f"clearcoat_pass={cc_audit['zero_clearcoat_pass']} ({cc_audit['checked_bsdf']} BSDFs) | "
                f"cockpit_clear={sight_audit['clear_pct']}% (center={sight_audit['center_cone_clear']})",
                flush=True,
            )

        return objs, report


    # -----------------------------------------------------------------------
    # 7. DAYLIGHT CONCRETE TARMAC / RECESSED MACRO / INTERIOR+POV GALLERY
    # -----------------------------------------------------------------------

    def _add_nightjar_interior_lights(scene: bpy.types.Scene) -> None:
        _add_point(scene, "NJ6_PilotHUD",  (+11.45, 0.0, +1.18), 34.0, (0.20, 0.92, 0.58), 0.18, hide_glossy=True)
        _add_point(scene, "NJ6_PilotFill", (+10.30, +0.35, +1.85), 68.0, (0.90, 0.95, 1.0), 0.28, hide_glossy=True)
        _add_point(scene, "NJ6_CrewPort",  (+9.10, +1.05, +1.65), 48.0, (0.24, 0.80, 0.96), 0.22, hide_glossy=True)
        _add_point(scene, "NJ6_CrewStbd",  (+9.10, -1.05, +1.65), 48.0, (0.24, 0.80, 0.96), 0.22, hide_glossy=True)

        for lx in (-7.2, -3.0, -1.0, +1.2, +4.0):
            _add_area(scene, f"NJ6_SpineTop_{lx:+.1f}", (lx, 0.0, 2.34), (lx, 0.0, 0.0), 105.0, (0.86, 0.94, 1.0), 1.6, 0.65, hide_glossy=True)
        _add_point(scene, "NJ6_HoloGlow",  (-1.00, 0.0, +1.28), 115.0, (0.16, 0.86, 1.0), 0.34, hide_glossy=True)
        _add_area(scene, "NJ6_RackWash",   (-1.00, +0.45, +1.76), (-1.00, -1.95, +0.96), 175.0, (0.94, 0.97, 1.0), 3.6, 0.90, hide_glossy=True)
        _add_point(scene, "NJ6_DropBay",   (-7.60, 0.0, +1.85), 185.0, (0.96, 0.94, 0.88), 0.45, hide_glossy=True)
        _add_point(scene, "NJ6_EngCore",   (-8.80, +0.95, +1.35), 220.0, (0.18, 0.68, 1.0), 0.40, hide_glossy=True)


    def render_nightjar_v6_gallery(
        scene: bpy.types.Scene,
        report: dict[str, Any],
        out_dir: str = NIGHTJAR_V6_OUT_DIR,
        samples: int = 96,
    ) -> dict[str, int]:
        """Renders all 3 verified Nightjar V6 proof JPEGs strictly < 240 KB each."""
        os.makedirs(out_dir, exist_ok=True)
        saved_sizes: dict[str, int] = {}
        tarmac = _add_daylight_tarmac(scene, z_floor=GROUND_Z, pad_rx=26.0, pad_ry=22.0, slab_scale=0.13)

        with tempfile.TemporaryDirectory(prefix="nj6_renders_") as td:
            tmp_png = os.path.join(td, "frame.png")
            try:
                # 1. NIGHTJAR V6 HERO 3/4 EXTERIOR (Daylight Concrete Tarmac!)
                print("[build_nightjar_v6] Render [1/5]: Daylight Concrete Tarmac Hero 3/4 Exterior...", flush=True)
                _cleanup_lights_and_cams(scene)
                _configure_cycles_agx(scene, 1360, 780, samples=max(96, samples), exposure=0.18)
                _set_daylight_sky(scene, strength=1.85)
                _add_sun(scene, "NjHeroSun", azimuth_deg=+76.0, elevation_deg=23.0, energy=6.2, color=(1.0, 0.96, 0.90), angle_deg=0.80)
                _add_nightjar_interior_lights(scene)
                _add_camera(scene, (+36.5, +24.5, +9.6), (+1.0, 0.0, +1.35), lens=34.0)
                hero_img = _render_u8(scene, tmp_png)

                # 2A. NIGHTJAR V6 RECESSED MACRO (Carved 0.20-0.22 m Dorsal Spine & Wing-Root Pockets + 4K Paneling!)
                print("[build_nightjar_v6] Render [2/5]: Macro Close-Up Recessed Pockets & 4K Paneling...", flush=True)
                _cleanup_lights_and_cams(scene)
                _configure_cycles_agx(scene, 760, 520, samples=max(104, samples), exposure=0.22)
                _set_daylight_sky(scene, strength=1.75)
                _add_sun(scene, "NjMacroSun", azimuth_deg=+118.0, elevation_deg=21.0, energy=6.4, color=(1.0, 0.96, 0.90), angle_deg=0.72)
                _add_camera(scene, (+6.8, +10.8, +7.6), (-1.8, +2.4, +2.60), lens=38.0)
                macro_img = _render_u8(scene, tmp_png)

                # 2B. NIGHTJAR V6 AFT 3/4 (Twin Recessed 2D Sawtooth Exhaust Troughs + Canted Fins + Drop Ramp!)
                print("[build_nightjar_v6] Render [3/5]: Aft 3/4 Twin 2D Sawtooth Exhausts & Drop Ramp...", flush=True)
                _cleanup_lights_and_cams(scene)
                _configure_cycles_agx(scene, 760, 520, samples=samples, exposure=0.18)
                _set_daylight_sky(scene, strength=1.85)
                _add_sun(scene, "NjAftSun", azimuth_deg=-108.0, elevation_deg=22.0, energy=6.2, color=(1.0, 0.96, 0.90), angle_deg=0.80)
                for sy in (-1.80, +1.80):
                    _add_point(scene, f"NjNoz_{sy:+.1f}", (-16.6, sy, +1.78), 860.0, (0.18, 0.66, 1.0), 0.42)
                _add_nightjar_interior_lights(scene)
                _add_camera(scene, (-35.5, -21.0, +7.8), (-3.0, 0.0, +1.55), lens=31.0)
                aft_img = _render_u8(scene, tmp_png)

                # 3A. NIGHTJAR V6 WALKABLE SPEC-OPS BRIEFING BAY (Holo Terrain Table + Recessed S1/S2 Bays!)
                print("[build_nightjar_v6] Render [4/5]: Walkable Spec-Ops Briefing Bay...", flush=True)
                _cleanup_lights_and_cams(scene)
                _configure_cycles_agx(scene, 740, 540, samples=max(104, samples), exposure=0.46)
                _set_interior_world(scene, strength=0.25)
                _add_nightjar_interior_lights(scene)
                _add_area(scene, "NJ6_CabinFill", (+2.10, +0.45, +1.95), (-2.2, -0.55, +1.0), 95.0, (0.88, 0.95, 1.0), 1.6, 0.9, hide_glossy=True)
                _add_camera(scene, (+2.15, +0.58, +1.48), (-3.80, -0.45, +1.05), lens=19.0)
                cabin_img = _render_u8(scene, tmp_png)
            finally:
                _cleanup_props(tarmac)

            # 3B. NIGHTJAR V6 UNOBSTRUCTED CENTER PILOT-EYE POV (Orbital Ringed Planet Horizon!)
            print("[build_nightjar_v6] Render [5/5]: Unobstructed 3-Seat Stealth Flight Deck Pilot POV...", flush=True)
            _cleanup_lights_and_cams(scene)
            orb_props = _add_orbital_horizon_backdrop(scene, planet_offset_y=0.0)
            try:
                _configure_cycles_agx(scene, 740, 540, samples=max(104, samples), exposure=0.42)
                _add_area(scene, "NJ6_CkMap", (+11.05, +0.18, +1.88), (+11.85, 0.0, +0.86), 46.0, (0.94, 0.96, 1.0), 0.56, hide_glossy=True)
                _add_point(scene, "NJ6_CkMfd", (+11.65, 0.0, +0.98), 30.0, (0.18, 0.88, 0.72), 0.22, hide_glossy=True)
                _add_point(scene, "NJ6_CkFill", (+10.35, -0.45, +1.42), 36.0, (0.88, 0.92, 0.98), 0.28, hide_glossy=True)
                _add_camera(scene, PILOT_EYE_POS, (+20.50, 0.0, +1.18), lens=17.0, clip_start=0.04, clip_end=1000.0)
                pov_img = _render_u8(scene, tmp_png)
            finally:
                _cleanup_props(orb_props)

        sa = report["cockpit_sightline_audit"]
        macro_sheet = _compose_2up_sheet(
            "NIGHTJAR V6 // 0.20-0.24M RECESSED POCKETS + TWIN 2D SAWTOOTH EXHAUSTS",
            f"{report['sc_ext_greeble_instances']} SC_EXT | COAT=0.0",
            macro_img, "MACRO // CARVED DORSAL SPINE + WING-ROOT WARREN TRUSS & COOLING POCKETS",
            aft_img,   "AFT 3/4 // RECESSED 2D SAWTOOTH TROUGHS, CANTED FINS & COVERT DROP RAMP",
            accent_col=UI_ACCENT_VARDA,
        )
        interior_sheet = _compose_2up_sheet(
            "NIGHTJAR V6 // WALKABLE SPEC-OPS BRIEFING BAY + 3-SEAT PILOT POV",
            f"BVH SIGHTLINE {sa['clear_pct']} PCT CLEAR",
            cabin_img, "SPEC-OPS BRIEFING BAY // HOLO TERRAIN TABLE + RECESSED S1/S2 BAYS",
            pov_img,   f"3-SEAT PILOT-EYE POV // FRAMELESS CANOPY ({sa['clear_rays']}/{sa['total_rays']} RAYS CLEAR)",
            accent_col=UI_ACCENT_VARDA,
        )

        p1 = os.path.join(out_dir, NIGHTJAR_PROOF_RENDERS["hero"])
        p2 = os.path.join(out_dir, NIGHTJAR_PROOF_RENDERS["macro_aft"])
        p3 = os.path.join(out_dir, NIGHTJAR_PROOF_RENDERS["interior_pov"])
        saved_sizes["hero"] = save_jpeg_under_limit(p1, hero_img, max_bytes=232_000, max_w=1380, max_h=920)
        saved_sizes["macro_aft"] = save_jpeg_under_limit(p2, macro_sheet, max_bytes=232_000, max_w=1380, max_h=920)
        saved_sizes["interior_pov"] = save_jpeg_under_limit(p3, interior_sheet, max_bytes=232_000, max_w=1380, max_h=920)
        print(
            f"[build_nightjar_v6] Proof JPEGs (< 240 KB): "
            f"hero={saved_sizes['hero'] // 1024}KB macro+aft={saved_sizes['macro_aft'] // 1024}KB "
            f"int+pov={saved_sizes['interior_pov'] // 1024}KB",
            flush=True,
        )
        return saved_sizes


    def _parse_args() -> argparse.Namespace:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
        ap = argparse.ArgumentParser(description="Build & Render Nightjar V6 (Varda Aerospace Stealth Corvette)")
        ap.add_argument("--out-dir", default=NIGHTJAR_V6_OUT_DIR)
        ap.add_argument("--samples", type=int, default=96)
        ap.add_argument("--no-render", action="store_true")
        return ap.parse_args(argv)


    def main() -> int:
        t0 = time.time()
        args = _parse_args()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        _objs, report = build_nightjar_v6_scene(scene, export_glb=True, out_dir=args.out_dir)
        if not args.no_render:
            render_nightjar_v6_gallery(scene, report, out_dir=args.out_dir, samples=args.samples)
        print(f"[build_nightjar_v6] COMPLETE in {time.time() - t0:.1f}s!", flush=True)
        return 0


if __name__ == "__main__":
    if not _HAS_BLENDER:
        print("Run build_nightjar_v6.py inside AWS Blender 5.2 via Tools/cloud_gpu.py!", file=sys.stderr)
        raise SystemExit(2)
    raise SystemExit(main())
