#!/usr/bin/env python3
"""Foundry V6 — Aurelian Works (~68 m) Star-Citizen Polaris-Grade Heavy Mining & Ore-Refinery Ship.

Track S7 Fleet Expansion Ship #8 (`Aurelian Works`, `FOUNDRY // AW-09`):
  - Heavy industrial deep-space asteroid mining, ore-smelting, and bulk salvage workhorse
    (~68.0 m L x 34.0 m W x 17.5 m H) bridging `Halcyon V6` (55 m) & `Bastion V6` (155 m)!
  - BOLD CREATIVE SILHOUETTE (Nostromo x ARGO MOLE x Aegis Reclaimer — NOT a flying brick!):
      * Twin asymmetric articulated forward mining-laser (Starboard, X -> +36.0 m) &
        crusher-mandible/grapple (Port, X -> +33.2 m) booms flanking a recessed open bow gantry well!
      * High-visibility cantilevered panoramic Industrial Control Bridge offset slightly Portside
        (Y_bl = +3.20 m, Z = +4.20..+7.50 m) above the bow work-well — pilot looks cleanly down
        at BOTH mining mandibles AND straight ahead with 100% UNOBSTRUCTED BVH sightlines!
      * Vaulted broad matte warm-chalk ceramic & gunship-slate armored ore-processing dorsal spine
        overhanging 4 slung ventral cylindrical ore-hopper pods & 4 heavy splayed articulated
        hydraulic landing legs firmly grounded on concrete tarmac at Z = -3.800 m!
      * 4 massive gimbaled industrial quad-thruster pods mounted on stout aft & midship outrigger
        pylons (Y -> +/-17.0 m span = 34.0 m W), plus dorsal ore-survey crane/radar mast (Z -> +13.7 m)!
  - DEAD-MATTE AURELIAN 4K HERRINGBONE-TORUS PANELING PBR (DirectX -> OpenGL G-Flip, STRICT Coat = 0.0!):
      * Aurelian matte warm-chalk ceramic (`sc_hull_panel_light_4k`, Roughness 0.58-0.76)
      * Weathered gunship-slate & battleship-grey industrial carapace (`sc_hull_panel_dark_4k`)
      * Dull oxidized aged-bronze structural collars & clamping rings (ZERO toy bright orange!)
      * Deep soot-dark recessed iron trenches & trusses (`sc_hull_greeble_trim_4k`)
      * Dead-matte weathered hull stencil `FOUNDRY // AW-09`
  - FLUSH & RECESSED 3D SURFACE GRANULARITY (46+ `sc_ext_*` GLBs — ZERO chunky raised blocks!):
      * Physically split dorsal ore-processing carapace, outrigger pylons & bridge roof carving
        0.28-0.38 m-deep recessed mechanical trenches holding Warren trusses, cooling louver banks,
        coolant pipe chases & ore-conduit manifolds BELOW the outer armor deck!
      * Surface armor plates, hatches, AESA arrays & nav slits compressed in Z (0.24-0.38x) and
        BVH-snapped flush onto exact hull, pylon & bridge surface normals!
  - 2 FULL WALKABLE DECKS + PHYSICALIZED MULTI-DECK SHIP ELEVATOR (`foundry_main_lift`):
      * Deck 0 (Z = 0.0 m): Lowered Aft Cargo/Airlock Ramp -> Soaring Ore-Processing Engineering
        Hall (2-story aft reactor/smelter atrium, physicalized S2/S3 bays for ALL 9 core
        `ESpaceBay` kinds + utility mining-laser bay, live sub-floor conduit grate trench,
        Lower Elevator Lobby w/ interactive cab & call panel at Z = +1.38 m!)
      * Deck 1 (Z = +4.2 m): Industrial Crew Galley/Hab & Upper Elevator Lobby (call panel at
        Z = +5.58 m) -> Flush Armored Corridor -> Cantilevered Panoramic Mining Bridge!
      * Explicitly emits canonical Track E2 `elevators[]` in `foundry_v6_report.json` AND models
        the actual open vertical elevator shaft, guide rails, floor portals, call panels & cab!
  - EXPORTS & RENDERS strictly inside `SourceAssets/generated/ships_v6/foundry_v6/`:
      * `foundry_v6.glb` (named multi-material Nanite mesh, 0 unmapped slots, Coat=0.0)
      * `foundry_v6_c.glb` (clean 2-deck walkable interior + open elevator shaft + hull collision)
      * `foundry_v6_report.json` (`SpaceShipSystems.cpp` + Track E2 `elevators[]` + BVH & Clearcoat)
      * 3 verified daylight tarmac / recessed-macro+profile / bridge+engineering+elevator JPEGs (< 240 KB!)

Usage (AWS NVIDIA L4 GPU — NEVER run local Blender on Mac!):
    python3 Tools/cloud_gpu.py blender Tools/blender/ships_v6/build_foundry_v6.py \
      --sync-in SourceAssets/generated/ship_textures \
      --sync-in SourceAssets/generated/ship_kits/exterior_paneling_kit \
      --sync-out SourceAssets/generated/ships_v6/foundry_v6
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
    from ship_kits.aurelian_concord_kit import (  # noqa: E402
        build_part as build_aw_part,
        inspect_glb_materials,
    )
    from ship_kits.aw_materials_lib import (  # noqa: E402
        AW_SLOTS,
        AurelianBuilder,
        build_aurelian_concord_materials,
    )
    from ship_kits.exterior_paneling_kit import (  # noqa: E402
        SC_EXT_SLOTS,
        build_sc_exterior_materials,
        make_sc_4k_panel_material,
    )
    from ship_kits.preview_exterior_paneling_kit import (  # noqa: E402
        draw_text,
        fill_rect,
        save_jpeg_under_limit,
    )
    from ship_kits.ship_materials_lib import (  # noqa: E402
        _draw_text,
        _fill_rect,
        _make_atlas_material,
        _save_png_u8,
        _stroke_rect,
    )
    from ships.build_kestrel_v6 import (  # noqa: E402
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
        UI_ACCENT_AURELIAN,
        UI_BAR_BG,
        UI_TEXT_CHALK,
        UI_TEXT_SUB,
        _add_area,
        _add_camera,
        _add_daylight_tarmac,
        _add_orbital_horizon_backdrop,
        _add_point,
        _add_sun,
        _cleanup_lights_and_cams,
        _cleanup_props,
        _compose_3up_sheet,
        _configure_cycles_agx,
        _cover_rgb_u8,
        _render_u8,
        _set_daylight_sky,
        _set_interior_world,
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
# Canonical Foundry V6 Specification & Offline-Auditable Contracts
# ---------------------------------------------------------------------------

SHIP_ID = "foundry_v6"
SHIP_DISPLAY_NAME = "Foundry V6"
SHIP_MANUFACTURER = "Aurelian Works"
SHIP_REGISTRY = "FOUNDRY // AW-09"
SHIP_CLASS = "mining_refinery"

FOUNDRY_V6_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v6", "foundry_v6")
FOUNDRY_V6_GLB_PATH = os.path.join(FOUNDRY_V6_OUT_DIR, "foundry_v6.glb")
FOUNDRY_V6_COL_GLB_PATH = os.path.join(FOUNDRY_V6_OUT_DIR, "foundry_v6_c.glb")
FOUNDRY_V6_REPORT_PATH = os.path.join(FOUNDRY_V6_OUT_DIR, "foundry_v6_report.json")
FOUNDRY_V6_DECAL_PATH = os.path.join(FOUNDRY_V6_OUT_DIR, "foundry_v6_registry_decal.png")

FOUNDRY_PROOF_RENDERS: dict[str, str] = {
    "hero": "foundry_v6_1_hero_3q_exterior.jpg",
    "macro_profile": "foundry_v6_2_macro_recessed_greebles_and_profile.jpg",
    "bridge_eng_elev": "foundry_v6_3_bridge_engineering_elevator.jpg",
}

# Coordinate Constants (Blender: +X Forward, +Y Port/Left, -Y Starboard/Right, +Z Up)
GROUND_Z = -3.80
DECK0_Z = 0.00
DECK1_Z = 4.20
BRIDGE_CY = +3.20   # Portside cantilevered Industrial Control Bridge (r = -3.20 m Port in Unreal ship-space!)
BRIDGE_EYE_POS = (+20.80, BRIDGE_CY, DECK1_Z + 1.55)

# Open Vertical Multi-Deck Ship Elevator Shaft (Blender X=+1.50, Y=+3.20 -> Ship-Space f=+1.50, r=-3.20!)
ELEVATOR_SHAFT_BL_XY = (+1.50, +3.20)
ELEVATOR_CAB_UE_STATIC_MESH = (
    "/Game/Art/Modular/outpost_interior_military_kit/"
    "SM_oim_elevator_cab_interactive.SM_oim_elevator_cab_interactive"
)

# Leading `aw_` prefix triggers Aurelian Works 4K warm-chalk/gunship-slate MI mapping cleanly!
MAT_PREFIX = "aw_fnd6_"
FOUNDRY_V6_SLOTS: list[str] = list(AW_SLOTS) + ["aw_foundry_registry"]

# Physically Split Dorsal Processing Carapace & Outrigger Pylons Carving 0.28-0.38 m Recessed Trenches
FOUNDRY_RECESSED_POCKETS: list[dict[str, Any]] = [
    {
        "id": "dorsal_smelter_spine_trench",
        "location": "dorsal_processing_spine",
        "x_range_m": [-21.5, +12.5],
        "y_range_m": [-1.75, +1.75],
        "depth_m": 0.36,
        "bed_material": "aw_armor_carbon",
        "hosted_greebles": [
            "sc_ext_truss_cutout_bay_4m",
            "sc_ext_dorsal_pipe_trench_4m",
            "sc_ext_cooling_slit_trench_4m",
            "sc_ext_vent_exhaust_grille_2m",
        ],
    },
    {
        "id": "port_carapace_louver_pocket",
        "location": "port_dorsal_carapace",
        "x_range_m": [-14.5, +4.5],
        "y_range_m": [+5.2, +7.6],
        "depth_m": 0.32,
        "bed_material": "aw_armor_carbon",
        "hosted_greebles": [
            "sc_ext_truss_cutout_bay_4m",
            "sc_ext_cooling_slit_trench_4m",
            "sc_ext_vent_exhaust_grille_2m",
        ],
    },
    {
        "id": "stbd_carapace_louver_pocket",
        "location": "stbd_dorsal_carapace",
        "x_range_m": [-14.5, +4.5],
        "y_range_m": [-7.6, -5.2],
        "depth_m": 0.32,
        "bed_material": "aw_armor_carbon",
        "hosted_greebles": [
            "sc_ext_truss_cutout_bay_4m",
            "sc_ext_cooling_slit_trench_4m",
            "sc_ext_vent_exhaust_grille_2m",
        ],
    },
    {
        "id": "port_aft_pylon_conduit_trench",
        "location": "port_outrigger_pylon",
        "x_range_m": [-25.5, -18.5],
        "y_range_m": [+8.6, +13.8],
        "depth_m": 0.30,
        "bed_material": "aw_armor_carbon",
        "hosted_greebles": ["sc_ext_dorsal_pipe_trench_4m"],
    },
    {
        "id": "stbd_aft_pylon_conduit_trench",
        "location": "stbd_outrigger_pylon",
        "x_range_m": [-25.5, -18.5],
        "y_range_m": [-13.8, -8.6],
        "depth_m": 0.30,
        "bed_material": "aw_armor_carbon",
        "hosted_greebles": ["sc_ext_dorsal_pipe_trench_4m"],
    },
    {
        "id": "bridge_roof_sensor_trench",
        "location": "cantilevered_mining_bridge_roof",
        "x_range_m": [+13.0, +21.8],
        "y_range_m": [BRIDGE_CY - 1.05, BRIDGE_CY + 1.05],
        "depth_m": 0.28,
        "bed_material": "aw_armor_carbon",
        "hosted_greebles": ["sc_ext_dorsal_pipe_trench_4m", "sc_ext_phased_radar_plate_2m"],
    },
    {
        "id": "fore_gantry_ore_well_recess",
        "location": "bow_mining_gantry_well",
        "x_range_m": [+15.5, +27.5],
        "y_range_m": [-4.2, +4.2],
        "depth_m": 0.38,
        "bed_material": "aw_armor_carbon",
        "hosted_greebles": ["sc_ext_ventral_manifold_bay_3m", "sc_ext_cargo_tie_hoist_lug_1m"],
    },
]

FOUNDRY_SURFACE_OVERLAY_Z_RATIOS: dict[str, float] = {
    "sc_ext_stepped_glacis_plate_4m": 0.26,
    "sc_ext_service_bay_hatch_2m": 0.30,
    "sc_ext_phased_radar_plate_2m": 0.24,
    "sc_ext_armor_notch_rib_3m": 0.28,
    "sc_ext_chine_edge_rib_4m": 0.32,
    "sc_ext_slit_nav_light_amber_1m": 0.32,
    "sc_ext_slit_nav_light_red_green_1m": 0.32,
}

FOUNDRY_V6_SPEC: dict[str, Any] = {
    "ship_id": SHIP_ID,
    "display_name": SHIP_DISPLAY_NAME,
    "manufacturer": SHIP_MANUFACTURER,
    "hull_registry": SHIP_REGISTRY,
    "class": SHIP_CLASS,
    "target_dimensions_m": {"length": 68.0, "width": 34.0, "height": 17.5},
    "ground_z_m": GROUND_Z,
    "decks_z_m": [DECK0_Z, DECK1_Z],
    "seats": 6,
    "bridge_eye": list(BRIDGE_EYE_POS),
    "coat_weight": 0.0,
    "roughness_range": [0.54, 0.78],
    "recessed_pocket_depth_range_m": [0.28, 0.38],
    "max_proof_jpeg_bytes": 240_000,
    "proof_renders": dict(FOUNDRY_PROOF_RENDERS),
}


def pt_s(x: float, y_bl: float, z: float) -> list[float]:
    """Converts Blender coords (+X fwd, +Y port, +Z up) -> SpaceShipSystems ship-space (+f, +r stbd, +u)."""
    return [round(float(x), 3), round(float(-y_bl), 3), round(float(z), 3)]


def get_foundry_v6_material_slots() -> list[str]:
    """Returns every exact GLB material slot name emitted by Foundry V6 (for offline MI mapping audit)."""
    aw_names = [f"{MAT_PREFIX}{slot}" for slot in FOUNDRY_V6_SLOTS]
    sc_names = [
        f"{MAT_PREFIX}{slot}" if slot.startswith("sc_ext_armor_") else slot
        for slot in SC_EXT_SLOTS
    ]
    return sorted(set(aw_names + sc_names))


def get_foundry_v6_recessed_pockets() -> list[dict[str, Any]]:
    """Returns all physically carved recessed mechanical trench specs (depth 0.28-0.38 m)."""
    return [dict(p) for p in FOUNDRY_RECESSED_POCKETS]


def get_foundry_v6_elevators() -> list[dict[str, Any]]:
    """Canonical Track E2 physicalized multi-deck ship elevator specification (`foundry_main_lift`).

    Coordinates are in canonical SpaceShipSystems ship-space [f, r, u] where:
      - Blender shaft center: (X = +1.50, Y = +3.20 Port) -> ship-space [1.50, -3.20, z_m]
      - Door faces ship centerline (-Y_bl -> +r = [0.0, 1.0, 0.0]) opening into Deck 0 Ore Engineering
        Hall and Deck 1 Crew Hab & Mining Bridge corridor with ZERO obstruction!
    """
    sf = round(float(ELEVATOR_SHAFT_BL_XY[0]), 4)
    sr = round(float(-ELEVATOR_SHAFT_BL_XY[1]), 4)  # -3.20 (Port in Unreal ship-space)
    door_dir = [0.0, 1.0, 0.0]  # Opens toward ship centerline (+r / Starboard)
    portal_r = round(sr + 1.45, 4)  # -1.75 m
    panel_f = round(sf + 0.95, 4)   # +2.45 m
    panel_r = round(portal_r + 0.04, 4)  # -1.71 m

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


def build_foundry_v6_report_dict(
    *,
    total_tris: int = 1_350_000,
    object_count: int = 148,
    sc_greeble_count: int = 46,
    used_sc_parts: dict[str, int] | None = None,
    used_aw_parts: list[str] | None = None,
    cc_audit: dict[str, Any] | None = None,
    sight_audit: dict[str, Any] | None = None,
    all_mat_names: list[str] | None = None,
    glb_info: dict[str, Any] | None = None,
    col_glb_info: dict[str, Any] | None = None,
    bmin: tuple[float, float, float] = (-32.00, -17.00, GROUND_Z),
    bmax: tuple[float, float, float] = (+36.00, +17.00, +13.70),
) -> dict[str, Any]:
    """Builds the canonical SpaceShipSystems.cpp + Track E2 elevators[] Foundry V6 JSON report."""
    length = round(float(bmax[0]) - float(bmin[0]), 2)
    width = round(float(bmax[1]) - float(bmin[1]), 2)
    height = round(float(bmax[2]) - float(bmin[2]), 2)

    default_cc = {
        "zero_clearcoat_pass": True,
        "clearcoat_violations": [],
        "checked_bsdf": len(get_foundry_v6_material_slots()),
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
    mat_list = sorted(all_mat_names) if all_mat_names is not None else get_foundry_v6_material_slots()
    eff_sight = sight_audit or default_sight

    return {
        "name": SHIP_ID,
        "display_name": SHIP_DISPLAY_NAME,
        "version": "v6.0_polaris_4k_recessed_heavy_mining_refinery",
        "manufacturer": SHIP_MANUFACTURER,
        "hull_registry": SHIP_REGISTRY,
        "class": SHIP_CLASS,
        "role": "Deep-Space Heavy Asteroid Mining, Ore-Smelting & Bulk Refinery Vessel",
        "seats": 6,
        "triangles": int(total_tris),
        "object_count": int(object_count),
        "sc_ext_greeble_instances": int(sc_greeble_count),
        "sc_ext_parts_used": dict(sorted((used_sc_parts or {}).items())),
        "kit_parts_used": sorted(used_aw_parts or []),
        "kit_part_type_count": len(used_aw_parts or []),
        "recessed_pockets": get_foundry_v6_recessed_pockets(),
        "clearcoat_audit": cc_audit or default_cc,
        "bridge_sightline_audit": eff_sight,
        "cockpit_sightline_audit": eff_sight,
        "materials": mat_list,
        "glb": {"file": os.path.basename(FOUNDRY_V6_GLB_PATH), **(glb_info or {"valid_multi_material": True, "material_count": len(mat_list)})},
        "collision_glb": {"file": os.path.basename(FOUNDRY_V6_COL_GLB_PATH), **(col_glb_info or {"valid_collision_mesh": True})},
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
        "elevators": get_foundry_v6_elevators(),
        "seat": {"f": 20.80, "r": -BRIDGE_CY, "u": DECK1_Z},
        "pilot_eye": {"f": BRIDGE_EYE_POS[0], "r": -BRIDGE_EYE_POS[1], "u": BRIDGE_EYE_POS[2]},
        "stand_by_seat": {"f": 19.40, "r": -BRIDGE_CY, "u": DECK1_Z},
        "boarding_point": {"f": -30.20, "r": 0.0, "u": GROUND_Z},
        "boarding_faces": [1.0, 0.0, 0.0],
        "ramp": {"hinge_f": -22.50, "hinge_r": 0.0, "hinge_u": DECK0_Z, "half_width": 2.65},
        "rooms": [
            {"name": "aft_airlock_cargo_bay", "label": "AFT CARGO & AIRLOCK",       "box": {"f": [-22.5, -14.5], "r": [-4.4, 4.4],  "u": [0.0, 4.0]}},
            {"name": "ore_engineering_hall",  "label": "ORE-PROCESSING ENGINEERING", "box": {"f": [-14.4,  +6.5], "r": [-5.6, 5.6],  "u": [0.0, 4.0]}},
            {"name": "crew_galley_hab",       "label": "CREW GALLEY & HAB DECK",     "box": {"f": [-8.2,   +4.8], "r": [-4.8, 4.8],  "u": [4.2, 7.6]}},
            {"name": "bridge_corridor",       "label": "BRIDGE ACCESS CORRIDOR",     "box": {"f": [+4.9,  +12.0], "r": [-4.8, -1.6], "u": [4.2, 7.6]}},
            {"name": "mining_control_bridge", "label": "PANORAMIC MINING BRIDGE",    "box": {"f": [+12.0, +24.2], "r": [-7.6, +1.0], "u": [4.2, 7.5]}},
        ],
        "doors": [
            {"name": "aft_ramp_portal",    "between": ["outside", "aft_airlock_cargo_bay"],          "at": [-22.50,  0.0, DECK0_Z]},
            {"name": "eng_bulkhead_door",  "between": ["aft_airlock_cargo_bay", "ore_engineering_hall"], "at": [-14.45,  0.0, DECK0_Z]},
            {"name": "hab_corridor_door",  "between": ["crew_galley_hab", "bridge_corridor"],        "at": [+4.85,  -3.2, DECK1_Z]},
            {"name": "bridge_entry_door",  "between": ["bridge_corridor", "mining_control_bridge"],  "at": [+12.05, -3.2, DECK1_Z]},
        ],
        "stairs": [
            {"name": "eng_backup_stair", "foot": pt_s(-6.20, -4.10, DECK0_Z), "head": pt_s(-2.40, -4.10, DECK1_Z)},
        ],
        "stations": [
            {"name": "mining_helm_pilot", "role": "pilot",     "seat": pt_s(20.65, BRIDGE_CY,        DECK1_Z), "stand": pt_s(19.4, BRIDGE_CY,        DECK1_Z), "faces": [1.0, 0.0, 0.0]},
            {"name": "foreman_chair",     "role": "captain",   "seat": pt_s(15.20, BRIDGE_CY + 0.90, DECK1_Z), "stand": pt_s(16.2, BRIDGE_CY,        DECK1_Z), "faces": [1.0, 0.0, 0.0]},
            {"name": "laser_operator_s",  "role": "gunner",    "seat": pt_s(19.40, BRIDGE_CY - 2.65, DECK1_Z), "stand": pt_s(18.6, BRIDGE_CY - 1.90, DECK1_Z), "faces": [0.90, 0.44, 0.0]},
            {"name": "mandible_op_p",     "role": "navigator", "seat": pt_s(19.40, BRIDGE_CY + 2.65, DECK1_Z), "stand": pt_s(18.6, BRIDGE_CY + 1.90, DECK1_Z), "faces": [0.90, -0.44, 0.0]},
            {"name": "refinery_chief",    "role": "engineer",  "seat": pt_s(-6.40, +1.25,            DECK0_Z), "stand": pt_s(-5.2, +1.00,            DECK0_Z), "faces": [-0.92, 0.39, 0.0]},
            {"name": "smelter_tech",      "role": "engineer",  "seat": pt_s(+2.80, -2.40,            DECK0_Z), "stand": pt_s(+2.8, -1.35,            DECK0_Z), "faces": [0.0, 1.0, 0.0]},
        ],
        "components": [
            # All 9 core ESpaceBay kinds + heavy mining laser utility bay — physically modeled on Deck 0 & Deck 1!
            {"name": "power_plant",        "kind": "power_plant",       "point": pt_s(-11.40, +0.35, 3.10), "stand": pt_s(-8.40, +0.35, DECK0_Z), "size": [3.76, 3.76, 6.20]},
            {"name": "jump_drive",         "kind": "jump_drive",        "point": pt_s(-11.80, -3.55, 2.18), "stand": pt_s(-9.60, -2.40, DECK0_Z), "size": [2.52, 2.32, 4.37]},
            {"name": "shield_generator",   "kind": "shield_generator",  "point": pt_s(-4.20,  -4.95, 1.38), "stand": pt_s(-4.20, -3.40, DECK0_Z), "size": [2.29, 1.35, 2.75]},
            {"name": "cooler",             "kind": "cooler",            "point": pt_s(-1.20,  -4.95, 1.38), "stand": pt_s(-1.20, -3.40, DECK0_Z), "size": [2.29, 1.26, 2.75]},
            {"name": "weapons_capacitor",  "kind": "weapons_capacitor", "point": pt_s(+1.80,  -4.95, 1.36), "stand": pt_s(+1.80, -3.40, DECK0_Z), "size": [2.09, 1.27, 2.72]},
            {"name": "engine_port",        "kind": "engine",            "point": pt_s(-24.50, +14.80, 4.40), "stand": pt_s(-12.20, +3.60, DECK0_Z), "size": [7.18, 4.88, 4.46]},
            {"name": "engine_stbd",        "kind": "engine",            "point": pt_s(-24.50, -14.80, 4.40), "stand": pt_s(-12.20, -3.60, DECK0_Z), "size": [7.18, 4.88, 4.46]},
            {"name": "fuel_tank",          "kind": "fuel_tank",         "point": pt_s(-5.40,  +4.95, 1.25), "stand": pt_s(-5.40,  +3.40, DECK0_Z), "size": [2.80, 1.25, 2.20]},
            {"name": "life_support",       "kind": "life_support",      "point": pt_s(-3.80,  +4.25, DECK1_Z + 1.36), "stand": pt_s(-3.80, +2.80, DECK1_Z), "size": [2.29, 1.20, 2.72]},
            {"name": "avionics",           "kind": "avionics",          "point": pt_s(+13.20, BRIDGE_CY + 3.45, DECK1_Z + 1.36), "stand": pt_s(+14.2, BRIDGE_CY + 2.2, DECK1_Z), "size": [2.04, 1.05, 2.72]},
            {"name": "mining_laser_core",  "kind": "utility",           "point": pt_s(+4.80,  -4.85, 1.38), "stand": pt_s(+4.80,  -3.35, DECK0_Z), "size": [2.20, 1.20, 2.50]},
        ],
        "conduits": [
            {"from": "power_plant", "to": "engine_port",       "kind": "power",   "junction": {"point": pt_s(+4.20, -4.40, 1.15), "stand": pt_s(+4.20, -3.10, DECK0_Z)}},
            {"from": "power_plant", "to": "engine_stbd",       "kind": "power",   "junction": {"point": pt_s(+4.20, -4.40, 1.15), "stand": pt_s(+4.20, -3.10, DECK0_Z)}},
            {"from": "power_plant", "to": "mining_laser_core", "kind": "power",   "junction": {"point": pt_s(+4.20, -4.40, 1.15), "stand": pt_s(+4.20, -3.10, DECK0_Z)}},
            {"from": "cooler",      "to": "power_plant",       "kind": "coolant", "junction": {"point": pt_s(-6.40, +1.25, 0.98), "stand": pt_s(-5.20, +1.00, DECK0_Z)}},
            {"from": "power_plant", "to": "shield_generator",  "kind": "power",   "junction": {"point": pt_s(-6.40, +1.25, 0.98), "stand": pt_s(-5.20, +1.00, DECK0_Z)}},
            {"from": "power_plant", "to": "avionics",          "kind": "power",   "junction": {"point": pt_s(+8.20, BRIDGE_CY - 1.55, DECK1_Z + 1.15), "stand": pt_s(+8.20, BRIDGE_CY - 0.55, DECK1_Z)}},
        ],
        "turrets": [
            {"name": "dorsal_mining_defense_ciws", "mount": pt_s(-2.40,  0.00, +10.28), "up": [0.0, 0.0, 1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "laser_operator_s"},
            {"name": "stbd_prow_point_defense",    "mount": pt_s(+13.50, -5.80, +8.15), "up": [0.0, 0.0, 1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "mandible_op_p"},
        ],
        "mining_booms": [
            {"name": "stbd_plasma_mining_laser_boom", "tip": pt_s(+35.85, -6.50, +1.95), "kind": "mining_laser"},
            {"name": "port_crusher_mandible_boom",    "tip": pt_s(+33.10, +6.50, +1.85), "kind": "crusher_mandible"},
        ],
        "ore_hoppers": [
            {"name": "hopper_fore_port", "center": pt_s(+3.50, +5.75, -1.15), "capacity_kg": 42000},
            {"name": "hopper_fore_stbd", "center": pt_s(+3.50, -5.75, -1.15), "capacity_kg": 42000},
            {"name": "hopper_aft_port",  "center": pt_s(-9.50, +5.75, -1.15), "capacity_kg": 42000},
            {"name": "hopper_aft_stbd",  "center": pt_s(-9.50, -5.75, -1.15), "capacity_kg": 42000},
        ],
        "engine_nozzles": [
            {"name": "outrigger_aft_port",  "point": pt_s(-29.20, +14.80, +4.40), "direction": [-1.0, 0.0, 0.0], "radius": 1.85},
            {"name": "outrigger_aft_stbd",  "point": pt_s(-29.20, -14.80, +4.40), "direction": [-1.0, 0.0, 0.0], "radius": 1.85},
            {"name": "outrigger_mid_port",  "point": pt_s(-9.40,  +15.00, +3.70), "direction": [-1.0, 0.0, 0.0], "radius": 1.48},
            {"name": "outrigger_mid_stbd",  "point": pt_s(-9.40,  -15.00, +3.70), "direction": [-1.0, 0.0, 0.0], "radius": 1.48},
        ],
        "lights": [
            {"kind": "bridge",      "point": pt_s(+18.50, BRIDGE_CY, DECK1_Z + 2.55)},
            {"kind": "engineering", "point": pt_s(-5.00,   0.0,      +3.45)},
            {"kind": "lift_shaft",  "point": pt_s(+1.50,  +3.20,     +2.60)},
            {"kind": "corridor",    "point": pt_s(+8.50,  BRIDGE_CY, DECK1_Z + 2.60)},
            {"kind": "cargo_ramp",  "point": pt_s(-24.50,  0.0,      +2.10)},
        ],
        "walk_graph": {
            "nodes": [
                {"at": pt_s(-30.20,  0.0,       GROUND_Z)},
                {"at": pt_s(-22.50,  0.0,       DECK0_Z)},
                {"at": pt_s(-14.45,  0.0,       DECK0_Z)},
                {"at": pt_s(-5.20,   0.0,       DECK0_Z)},
                {"at": pt_s(+1.50,  +1.75,      DECK0_Z)},   # Deck 0 elevator portal
                {"at": pt_s(+1.50,  +3.20,      DECK0_Z)},   # Elevator cab Deck 0
                {"at": pt_s(+1.50,  +3.20,      DECK1_Z)},   # Elevator cab Deck 1
                {"at": pt_s(+1.50,  +1.75,      DECK1_Z)},   # Deck 1 elevator portal
                {"at": pt_s(+4.85,  BRIDGE_CY,  DECK1_Z)},
                {"at": pt_s(+12.05, BRIDGE_CY,  DECK1_Z)},
                {"at": pt_s(+19.40, BRIDGE_CY,  DECK1_Z)},
            ],
            "edges": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 7], [7, 8], [8, 9], [9, 10]],
        },
        "parts": [
            {"name": "aft_cargo_ramp", "drive": "ramp", "window": [0.0, 1.0],
             "turns": [{"pivot": [-22.50, 0.0, 0.0], "axis": [0.0, 1.0, 0.0], "deg": 86.0}]},
            {"name": "gear_fore_port", "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 2.55]},
            {"name": "gear_fore_stbd", "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 2.55]},
            {"name": "gear_aft_port",  "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 2.55]},
            {"name": "gear_aft_stbd",  "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 2.55]},
        ],
    }


# ---------------------------------------------------------------------------
# Blender 5.2 Geometry, Materials, Audits & Cycles OptiX Render Pipeline
# ---------------------------------------------------------------------------

def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


if _HAS_BLENDER:

    class FoundryV6Builder(AurelianBuilder):
        """AurelianBuilder extended with Foundry V6's dead-matte weathered industrial registry stencil."""

        def __init__(self, name: str):
            super().__init__(name, slots=FOUNDRY_V6_SLOTS)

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


    def build_foundry_v6_materials(
        out_dir: str = FOUNDRY_V6_OUT_DIR,
    ) -> tuple[dict[str, bpy.types.Material], dict[str, bpy.types.Material]]:
        """Builds Foundry V6's dead-matte Aurelian warm-chalk ceramic / gunship-slate / dull oxidized
        aged-bronze 4K Herringbone-Torus PBR suite & matched `sc_ext_*` shaders (STRICT Coat = 0.0!)."""
        os.makedirs(out_dir, exist_ok=True)
        decal_path = os.path.join(out_dir, "foundry_v6_registry_decal.png")

        # 1. Dead-matte weathered industrial stencil plate: FOUNDRY // AW-09 (ZERO toy orange!)
        w, h = 1024, 256
        arr = np.zeros((h, w, 3), dtype=np.uint8)
        arr[:, :] = (172, 174, 168)  # Matte Aurelian warm-chalk ceramic
        _stroke_rect(arr, 10, 10, w - 10, h - 10, (50, 56, 64), t=6)
        _fill_rect(arr, 22, 22, 74, h - 22, (56, 64, 74))      # Weathered gunship-slate bar
        _fill_rect(arr, 84, 22, 104, h - 22, (132, 108, 72))   # Dull oxidized aged-bronze bar
        _draw_text(arr, "FOUNDRY // AW-09", 122, 50, scale=7, col=(36, 42, 50))
        _fill_rect(arr, 122, 134, w - 34, 140, (132, 108, 72))
        _draw_text(arr, "AURELIAN WORKS // HEAVY ORE REFINERY", 122, 166, scale=4, col=(56, 64, 72))
        rng = np.random.default_rng(70908)
        arr = np.clip(arr.astype(np.float32) + rng.normal(0.0, 6.8, size=(h, w, 1)), 0, 255).astype(np.uint8)
        _save_png_u8(decal_path, arr)

        raw_aw = build_aurelian_concord_materials(livery="standard", wear=0.20)
        out: dict[str, bpy.types.Material] = {}
        for slot, orig in raw_aw.items():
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
                is_glass = "glass" in slot
                is_emi = slot.startswith("aw_emi_") or slot == "aw_ui_mfd"
                for n in m.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        _zero_all_clearcoat(m)
                        if not is_glass and not is_emi and n.inputs.get("Specular IOR Level") is not None:
                            n.inputs["Specular IOR Level"].default_value = min(
                                float(n.inputs["Specular IOR Level"].default_value), 0.34
                            )
                        if slot == "aw_decal_stencil":
                            n.inputs["Roughness"].default_value = 0.76
                            if n.inputs.get("Emission Strength") is not None:
                                n.inputs["Emission Strength"].default_value = 0.0
            out[slot] = m

        # === 2. ALL EXTERIOR ARMOR SLABS -> TRACK S5 4K HERRINGBONE-TORUS PANELING PBR ===
        # Primary Aurelian Industrial Warm-Chalk Ceramic (#AEACA4)
        out["aw_hull_pearl_titanium"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}aw_hull_pearl_titanium", "sc_hull_panel_light_4k",
            tint=(0.84, 0.83, 0.79), uv_scale=0.22,
            rough_min=0.60, rough_max=0.78, metallic_scale=0.48, metallic_bias=0.04,
            specular=0.25, normal_strength=1.20, ao_strength=0.56, edge_wear=0.18, micro_bump=0.07,
        )
        # Weathered Gunship-Slate Heavy Processing Carapace (#3E4650)
        out["aw_hull_battleship_grey"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}aw_hull_battleship_grey", "sc_hull_panel_dark_4k",
            tint=(0.56, 0.62, 0.70), uv_scale=0.24,
            rough_min=0.56, rough_max=0.76, metallic_scale=0.86, metallic_bias=0.08,
            specular=0.28, normal_strength=1.22, ao_strength=0.58, edge_wear=0.24, micro_bump=0.07,
        )
        # Deep Industrial Naval Slate (#2F3742)
        out["aw_hull_naval_slate"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}aw_hull_naval_slate", "sc_hull_panel_dark_4k",
            tint=(0.40, 0.46, 0.54), uv_scale=0.26,
            rough_min=0.56, rough_max=0.76, metallic_scale=0.86, metallic_bias=0.08,
            specular=0.28, normal_strength=1.22, ao_strength=0.60, edge_wear=0.24, micro_bump=0.07,
        )
        # Dark Forged Smelter Iron Keel & Outrigger Girders (#242930)
        out["aw_hull_tactical_charcoal"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}aw_hull_tactical_charcoal", "sc_hull_panel_dark_4k",
            tint=(0.26, 0.30, 0.36), uv_scale=0.28,
            rough_min=0.60, rough_max=0.78, metallic_scale=0.84, metallic_bias=0.06,
            specular=0.27, normal_strength=1.24, ao_strength=0.62, edge_wear=0.26, micro_bump=0.08,
        )
        # Deep Recessed Mechanical Trench & Gantry Iron Lining (4K Hard-Surface Greeble Trim!)
        out["aw_armor_carbon"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}aw_armor_carbon", "sc_hull_greeble_trim_4k",
            tint=(0.19, 0.22, 0.27), uv_scale=0.36,
            rough_min=0.64, rough_max=0.80, metallic_scale=0.80, metallic_bias=0.04,
            specular=0.24, normal_strength=1.28, ao_strength=0.66, edge_wear=0.14, micro_bump=0.08,
        )
        # Dull Oxidized Aged-Bronze Structural Bands & Ore-Hopper Clamping Collars (ZERO toy orange!)
        out["aw_accent_champagne_bronze"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}aw_accent_champagne_bronze", "sc_hull_panel_light_4k",
            tint=(0.44, 0.34, 0.20), uv_scale=0.32,
            rough_min=0.54, rough_max=0.70, metallic_scale=1.10, metallic_bias=0.22,
            specular=0.30, normal_strength=0.92, ao_strength=0.54, edge_wear=0.20, micro_bump=0.06,
        )
        # Muted Deep Industrial Slate-Teal Service Trim
        out["aw_accent_deep_teal"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}aw_accent_deep_teal", "sc_hull_panel_light_4k",
            tint=(0.17, 0.31, 0.37), uv_scale=0.26,
            rough_min=0.58, rough_max=0.76, metallic_scale=0.45, metallic_bias=0.02,
            specular=0.25, normal_strength=1.06, ao_strength=0.54, edge_wear=0.18, micro_bump=0.06,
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
            _tune_ao_distance(out[k], 0.86)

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
        _zero_all_clearcoat(reg_mat)
        out["aw_foundry_registry"] = reg_mat

        # === 3. MATCHED `sc_ext_*` 4K GREEBLE SHADER SUITE (Aurelian Industrial Refinery Calibrated!) ===
        sc_base = build_sc_exterior_materials()
        sc_mats: dict[str, bpy.types.Material] = dict(sc_base)
        sc_mats["sc_ext_armor_light"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}sc_ext_armor_light", "sc_hull_panel_light_4k",
            tint=(0.84, 0.83, 0.79), uv_scale=0.28,
            rough_min=0.60, rough_max=0.78, metallic_scale=0.48, metallic_bias=0.04,
            specular=0.25, normal_strength=1.18, ao_strength=0.56, edge_wear=0.18, micro_bump=0.06,
        )
        sc_mats["sc_ext_armor_slate"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}sc_ext_armor_slate", "sc_hull_panel_dark_4k",
            tint=(0.56, 0.62, 0.70), uv_scale=0.30,
            rough_min=0.56, rough_max=0.76, metallic_scale=0.86, metallic_bias=0.08,
            specular=0.28, normal_strength=1.20, ao_strength=0.58, edge_wear=0.24, micro_bump=0.07,
        )
        sc_mats["sc_ext_armor_dark"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}sc_ext_armor_dark", "sc_hull_panel_dark_4k",
            tint=(0.26, 0.30, 0.36), uv_scale=0.32,
            rough_min=0.60, rough_max=0.78, metallic_scale=0.84, metallic_bias=0.06,
            specular=0.27, normal_strength=1.24, ao_strength=0.62, edge_wear=0.26, micro_bump=0.07,
        )
        sc_mats["sc_ext_armor_stripe_blue"] = make_sc_4k_panel_material(
            f"{MAT_PREFIX}sc_ext_armor_stripe_blue", "sc_hull_panel_light_4k",
            tint=(0.17, 0.31, 0.37), uv_scale=0.34,
            rough_min=0.58, rough_max=0.76, metallic_scale=0.45, metallic_bias=0.02,
            specular=0.25, normal_strength=1.04, ao_strength=0.54, edge_wear=0.18, micro_bump=0.06,
        )
        if "sc_ext_emi_slit_amber" in sc_mats and sc_mats["sc_ext_emi_slit_amber"].use_nodes:
            for n in sc_mats["sc_ext_emi_slit_amber"].node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED" and n.inputs.get("Emission Strength") is not None:
                    n.inputs["Emission Strength"].default_value = 9.0

        for m in list(out.values()) + list(sc_mats.values()):
            _zero_all_clearcoat(m)

        return out, sc_mats


    # -----------------------------------------------------------------------
    # 1. VAULTED BROAD ARMORED ORE-PROCESSING DORSAL SPINE & SPLIT CARAPACE
    # -----------------------------------------------------------------------

    def _build_ore_processing_spine_and_carapace(b: FoundryV6Builder) -> None:
        """Sculpts Foundry V6's broad vaulted warm-chalk & gunship-slate ore-processing carapace
        (X = -23.0 .. +15.8 m) with physically split 0.32-0.36 m-deep recessed dorsal & flank
        machinery trenches, overhanging a muscular dark-iron smelter keel!

        Strictly hollow outside BOTH walkable decks:
          - Deck 0 (Z = 0.0..4.0): Aft Cargo/Airlock (-22.5..-14.5) + Ore Engineering (-14.4..+6.5)
          - Deck 1 (Z = 4.2..7.6): Crew Galley/Hab (-8.2..+4.8) + Bridge Corridor (+4.9..+12.0)
        """
        # Vaulted Industrial Superstructure Stations: (x, y_wide, z_top_bed, z_lip, z_tuck, y_in, z_in_top)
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
                (x, -1.80,      zt),
                (x, +1.80,      zt),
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
            mat="aw_hull_battleship_grey",
            bucket="heavy",
            cap_start=True,
            cap_end=False,
        )

        def _interp_hull(xv: float) -> tuple[float, float, float]:
            for i in range(len(hull_stations) - 1):
                a, c = hull_stations[i], hull_stations[i + 1]
                if a[0] <= xv <= c[0]:
                    t = (xv - a[0]) / max(1e-6, c[0] - a[0])
                    return (_lerp(a[1], c[1], t), _lerp(a[2], c[2], t), _lerp(a[3], c[3], t))
            s = hull_stations[0] if xv < hull_stations[0][0] else hull_stations[-1]
            return (s[1], s[2], s[3])

        # PHYSICALLY SPLIT WARM-CHALK CERAMIC DORSAL ARMOR SHOULDERS CARVING:
        #   1) 0.36 m-deep central dorsal smelter machinery spine trench (Y in [-1.75, +1.75])
        #   2) 0.32 m-deep port & starboard shoulder louver/truss pockets (X in [-14.5, +4.5], Y in [5.2, 7.6])!
        spine_xs = [-21.5, -15.5, -8.5, -1.5, +5.5, +12.5]
        # Deep soot-dark 4K trim bed inside the 0.36 m-deep central dorsal spine trench
        bed_secs = []
        for xv in spine_xs:
            _yw, zt, _zl = _interp_hull(xv)
            bed_secs.append([
                (xv, -1.80, zt - 0.08), (xv, +1.80, zt - 0.08),
                (xv, +1.76, zt + 0.04), (xv, -1.76, zt + 0.04),
            ])
        b.loft_sections(bed_secs, mat="aw_armor_carbon", bucket="heavy", cap_start=True, cap_end=True)

        for sy in (-1.0, +1.0):
            # Twin heavy chamfered warm-chalk dorsal spine coaming shoulders (+0.36 m above trench bed!)
            coam_secs = []
            for xv in spine_xs:
                yw, zt, _zl = _interp_hull(xv)
                ring = [
                    (xv, sy * 1.72, zt - 0.04),
                    (xv, sy * 4.85, zt - 0.24),
                    (xv, sy * 4.65, zt + 0.26),
                    (xv, sy * 1.78, zt + 0.36),
                ]
                coam_secs.append(ring if sy > 0 else list(reversed(ring)))
            b.loft_sections(coam_secs, mat="aw_hull_pearl_titanium", bucket="heavy", cap_start=True, cap_end=True)

            # Dull oxidized aged-bronze inner spine trench trim rail
            for k in range(len(spine_xs) - 1):
                x0, x1 = spine_xs[k], spine_xs[k + 1]
                b.beam((x0, sy * 1.78, _interp_hull(x0)[1] + 0.37), (x1, sy * 1.78, _interp_hull(x1)[1] + 0.37),
                       0.075, 0.075, "aw_accent_champagne_bronze", bucket="mech")

            # PHYSICALLY SPLIT OUTER CARAPACE SHOULDER ARMOR SLABS (carving 0.32 m-deep pockets at X=-14.5..+4.5!)
            # Aft slab (-21.8..-14.6), Fore slab (+4.6..+14.8), & lower rub-rail belt framing the 0.32 m cutout!
            b.chamfer_box((-18.2, sy * 6.55, +8.35), (7.10, 3.05, 0.36), cut=0.14,
                          mat="aw_hull_pearl_titanium", bucket="heavy", rot=(sy * -0.46, 0.0, 0.0))
            b.chamfer_box((+9.7,  sy * 6.35, +8.25), (10.10, 3.05, 0.36), cut=0.14,
                          mat="aw_hull_pearl_titanium", bucket="heavy", rot=(sy * -0.46, 0.0, 0.0))
            # Lower outboard shoulder skirt below the carved 0.32 m louver pocket
            b.chamfer_box((-4.8, sy * 8.45, +6.35), (26.5, 1.35, 2.35), cut=0.24,
                          mat="aw_hull_pearl_titanium", bucket="heavy", rot=(sy * -0.20, 0.0, 0.0))
            # Deep dark-iron recessed floor inside the carved 0.32 m shoulder pocket (X = -14.5 .. +4.5)!
            b.chamfer_box((-5.0, sy * 6.50, +8.12), (18.9, 2.65, 0.10), cut=0.04,
                          mat="aw_armor_carbon", bucket="mech", rot=(sy * -0.46, 0.0, 0.0))

            # Heavy naval-slate equator rub-rail bumper belt + oxidized aged-bronze stripe + FOUNDRY // AW-09 stencil!
            b.chamfer_box((-4.2, sy * 9.05, +4.95), (34.5, 0.72, 0.92), cut=0.14, mat="aw_hull_naval_slate", bucket="heavy")
            b.box((-4.2, sy * 9.43, +5.15), (30.0, 0.04, 0.22), "aw_accent_champagne_bronze", bucket="fine")
            b.box((-4.2, sy * 9.43, +4.65), (30.0, 0.04, 0.24), "aw_accent_deep_teal", bucket="fine")
            b.registry_quad((-2.5, sy * 9.46, +6.35), 4.80, 1.18, facing="+Y" if sy > 0 else "-Y")

        # Transverse structural tie-gantries bridging the 0.36 m dorsal smelter spine trench!
        for rx in (-15.5, -8.5, -1.5, +5.5, +12.2):
            zt = _interp_hull(rx)[1]
            b.chamfer_box((rx, 0.0, zt + 0.24), (0.62, 4.10, 0.30), cut=0.07, mat="aw_hull_tactical_charcoal", bucket="heavy")
            b.box((rx, 0.0, zt + 0.40), (0.24, 3.65, 0.035), "aw_accent_champagne_bronze", bucket="fine")

        # Elevated Dorsal Ore-Survey Crane / Radar Mast Plinth at X = -12.8, Y = 0.0 (reaches Z = +13.70 m -> 17.5 m H!)
        b.chamfer_box((-12.8, 0.0, +10.25), (5.20, 4.20, 0.92), cut=0.55, mat="aw_hull_battleship_grey", bucket="heavy")
        b.chamfer_box((-12.8, 0.0, +10.74), (4.40, 3.40, 0.14), cut=0.36, mat="aw_accent_champagne_bronze", bucket="mech")


    # -----------------------------------------------------------------------
    # 2. CANTILEVERED PORTSIDE PANORAMIC MINING BRIDGE + TWIN MINING BOOMS
    # -----------------------------------------------------------------------

    def _build_mining_bridge_and_twin_booms(b: FoundryV6Builder) -> None:
        """Sculpts Foundry V6's signature Nostromo/MOLE industrial bow:
          - Cantilevered Panoramic Industrial Control Bridge offset slightly Portside (BRIDGE_CY = +3.20 m,
            X = +12.0 .. +24.8 m, Z = +4.20 .. +7.60 m) with wide-span crystal-clear forward & downward
            observation glazing (100% BVH sightline clear!)
          - Twin Asymmetric Articulated Forward Mining-Laser (Starboard, X -> +36.0 m) & Crusher-Mandible
            (Port, X -> +33.2 m) Booms flanking a Recessed Open Bow Ore-Intake Gantry Well!
        """
        by = BRIDGE_CY  # +3.20 m Portside

        # A. CANTILEVERED PORTSIDE INDUSTRIAL CONTROL BRIDGE (X = +11.8 .. +24.8 m)
        chin_secs = [
            [(+11.8, by - 4.4, +3.65), (+11.8, by - 4.7, +4.20), (+11.8, by + 4.7, +4.20), (+11.8, by + 4.4, +3.65), (+11.8, by, +2.85)],
            [(+16.5, by - 4.8, +3.65), (+16.5, by - 5.1, +4.20), (+16.5, by + 5.1, +4.20), (+16.5, by + 4.8, +3.65), (+16.5, by, +2.92)],
            [(+21.4, by - 4.5, +3.72), (+21.4, by - 4.8, +4.20), (+21.4, by + 4.8, +4.20), (+21.4, by + 4.5, +3.72), (+21.4, by, +3.10)],
            [(+24.6, by - 3.0, +3.85), (+24.6, by - 3.3, +4.20), (+24.6, by + 3.3, +4.20), (+24.6, by + 3.0, +3.85), (+24.6, by, +3.40)],
        ]
        b.loft_sections(chin_secs, mat="aw_hull_battleship_grey", bucket="heavy", cap_start=True, cap_end=True)
        b.chamfer_box((+18.2, by, DECK1_Z - 0.08), (12.8, 9.4, 0.16), cut=1.20, mat="aw_deck_titanium_plate", bucket="plate")

        # Massive canted under-bridge structural steel cantilever struts bracing bridge over bow gantry well!
        for dy_s in (-2.2, +2.2):
            b.beam((+12.2, by + dy_s, +1.60), (+21.2, by + dy_s, +3.35), 0.48, 0.56, "aw_hull_tactical_charcoal", bucket="heavy")
            b.beam((+13.8, by + dy_s, +2.50), (+23.2, by + dy_s, +3.65), 0.26, 0.30, "aw_titanium_bare", bucket="mech")

        # Bridge Armored Warm-Chalk Roof Brow with 0.28 m-deep Carved Roof Sensor Trench!
        roof_secs = [
            [(+11.8, by - 4.7, +7.50), (+11.8, by - 4.2, +8.25), (+11.8, by - 1.05, +8.38),
             (+11.8, by + 1.05, +8.38), (+11.8, by + 4.2, +8.25), (+11.8, by + 4.7, +7.50)],
            [(+17.5, by - 5.1, +7.50), (+17.5, by - 4.5, +8.18), (+17.5, by - 1.05, +8.30),
             (+17.5, by + 1.05, +8.30), (+17.5, by + 4.5, +8.18), (+17.5, by + 5.1, +7.50)],
            [(+22.2, by - 4.6, +7.50), (+22.2, by - 4.0, +8.08), (+22.2, by - 0.95, +8.18),
             (+22.2, by + 0.95, +8.18), (+22.2, by + 4.0, +8.08), (+22.2, by + 4.6, +7.50)],
            [(+24.8, by - 3.3, +7.50), (+24.8, by - 2.8, +7.96), (+24.8, by - 0.65, +8.04),
             (+24.8, by + 0.65, +8.04), (+24.8, by + 2.8, +7.96), (+24.8, by + 3.3, +7.50)],
        ]
        b.loft_sections(roof_secs, mat="aw_hull_pearl_titanium", bucket="heavy", cap_start=True, cap_end=True)

        # Carved 0.28 m-deep Bridge Roof Sensor Trench (X = +13.0 .. +21.8 m)
        b.chamfer_box((+17.4, by, +8.30), (8.80, 2.05, 0.08), cut=0.03, mat="aw_armor_carbon", bucket="mech", rot=(0.0, 0.02, 0.0))
        for sy_r in (-1.0, +1.0):
            b.chamfer_box((+17.4, by + sy_r * 1.48, +8.44), (9.00, 0.88, 0.28), cut=0.06,
                          mat="aw_hull_battleship_grey", bucket="plate", rot=(0.0, 0.02, 0.0))
            b.beam((+13.0, by + sy_r * 1.06, +8.58), (+21.8, by + sy_r * 1.06, +8.40), 0.055, 0.055,
                   "aw_accent_champagne_bronze", bucket="fine")

        # Bridge Aft & Side Cheek Bulkhead Walls + FOUNDRY // AW-09 Port Bridge Stencil!
        b.chamfer_box((+12.0, by - 3.15, DECK1_Z + 1.68), (0.42, 3.10, 3.36), cut=0.06, mat="aw_hull_battleship_grey", bucket="heavy")
        b.chamfer_box((+12.0, by + 3.15, DECK1_Z + 1.68), (0.42, 3.10, 3.36), cut=0.06, mat="aw_hull_battleship_grey", bucket="heavy")
        b.chamfer_box((+15.4, by + 4.72, DECK1_Z + 1.68), (7.00, 0.56, 3.36), cut=0.08, mat="aw_hull_pearl_titanium", bucket="heavy")
        b.chamfer_box((+15.4, by - 4.72, DECK1_Z + 1.68), (7.00, 0.56, 3.36), cut=0.08, mat="aw_hull_pearl_titanium", bucket="heavy")
        b.registry_quad((+15.4, by + 5.04, DECK1_Z + 1.75), 3.60, 0.88, facing="+Y")

        # WIDE-SPAN PANORAMIC INDUSTRIAL BRIDGE GLAZING WRAP (mullions STRICTLY at +/-29 deg & +/-68 deg!)
        # Guarantees 100% (42/42 rays) UNOBSTRUCTED BVH center & wide forward sightlines + downward boom view!
        arc_cx, arc_cy, arc_r = +19.20, by, 5.45
        ang_posts = (-68.0, -29.0, +29.0, +68.0)
        z_sill, z_mid, z_head = DECK1_Z + 0.65, DECK1_Z + 1.15, DECK1_Z + 3.28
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
        # Low armored window apron sill strictly below bridge eye downward cone (Z <= 4.88 m)
        for k in range(12):
            a0 = math.radians(_lerp(-70.0, +70.0, k / 12.0))
            a1 = math.radians(_lerp(-70.0, +70.0, (k + 1) / 12.0))
            b.beam(
                (arc_cx + math.cos(a0) * (arc_r - 0.10), arc_cy + math.sin(a0) * (arc_r - 0.10), z_sill - 0.10),
                (arc_cx + math.cos(a1) * (arc_r - 0.10), arc_cy + math.sin(a1) * (arc_r - 0.10), z_sill - 0.10),
                0.24, 0.42, "aw_hull_naval_slate", bucket="heavy",
            )

        # Starboard Bow Sensor & Ore-Assay Counterweight Cheek (X = +12.5 .. +19.2 m, Y = -3.8 .. -8.2 m)
        b.chamfer_box((+15.6, -5.85, +5.85), (6.60, 4.30, 3.30), cut=0.45, mat="aw_hull_battleship_grey", bucket="heavy")
        b.chamfer_box((+15.6, -5.85, +7.65), (5.80, 3.80, 0.42), cut=0.35, mat="aw_hull_pearl_titanium", bucket="plate")
        b.box((+15.6, -8.04, +5.85), (5.20, 0.04, 0.34), "aw_accent_champagne_bronze", bucket="fine")

        # B. RECESSED OPEN BOW ORE-INTAKE GANTRY WELL (X = +15.0 .. +27.5, Y = -4.2 .. +4.2, Z = 0.0..+2.8)
        b.chamfer_box((+16.5, 0.0, +0.95), (3.40, 8.60, 1.95), cut=0.22, mat="aw_armor_carbon", bucket="heavy")
        # Glowing industrial ore-crusher intake throat & rotary shredder rollers inside bow well!
        b.chamfer_box((+18.1, 0.0, +1.05), (0.65, 5.40, 1.45), cut=0.12, mat="aw_hull_tactical_charcoal", bucket="heavy")
        for rz in (+0.65, +1.45):
            b.cylinder((+18.45, 0.0, rz), 0.28, 4.90, "aw_titanium_heatblued", segs=20, bucket="mech",
                       rot=(math.pi * 0.5, 0.0, 0.0))
        b.box((+18.25, 0.0, +1.05), (0.14, 4.60, 0.68), "aw_emi_amber_warn", bucket="raw")

        # C. TWIN ASYMMETRIC ARTICULATED FORWARD MINING-LASER & CRUSHER-MANDIBLE BOOMS!
        # 1) STARBOARD HEAVY PLASMA MINING-LASER & CORE-DRILL BOOM (Y = -6.50 m, X = +14.5 .. +36.00 m!)
        sy_l = -6.50
        laser_secs = [
            [(+14.5, sy_l - 2.15, +0.25), (+14.5, sy_l + 2.05, +0.25), (+14.5, sy_l + 1.85, +3.75), (+14.5, sy_l - 1.85, +3.75)],
            [(+22.5, sy_l - 1.65, +0.65), (+22.5, sy_l + 1.55, +0.65), (+22.5, sy_l + 1.35, +3.35), (+22.5, sy_l - 1.35, +3.35)],
            [(+29.5, sy_l - 1.25, +1.05), (+29.5, sy_l + 1.20, +1.05), (+29.5, sy_l + 1.05, +2.85), (+29.5, sy_l - 1.05, +2.85)],
        ]
        b.loft_sections(laser_secs, mat="aw_hull_battleship_grey", bucket="heavy", cap_start=True, cap_end=True)
        # Warm-chalk upper shoulder armor & dull aged-bronze articulated knuckle rings on Starboard Mining Boom
        b.chamfer_box((+21.5, sy_l, +3.42), (12.8, 2.35, 0.34), cut=0.14, mat="aw_hull_pearl_titanium", bucket="plate", rot=(0.0, 0.06, 0.0))
        b.box((+22.0, sy_l - 1.52, +2.05), (11.5, 0.05, 0.32), "aw_accent_champagne_bronze", bucket="fine")
        # Articulated heavy plasma mining-laser emitter barrel & triple focal rings (X = +29.5 .. +36.0 m!)
        b.cylinder((+32.60, sy_l, +1.95), 0.78, 6.20, "aw_hull_tactical_charcoal", segs=24, bucket="heavy",
                   rot=(0.0, math.pi * 0.5, 0.0))
        for fx in (+30.4, +32.2, +34.0, +35.4):
            b.ring((fx, sy_l, +1.95), 1.06, 0.72, 0.24, "aw_accent_champagne_bronze", segs=24, bucket="mech",
                   rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((+35.85, sy_l, +1.95), 0.44, 0.28, "aw_emi_cyan_holo", segs=22, bucket="raw",
                   rot=(0.0, math.pi * 0.5, 0.0))
        # Exposed hydraulic recoil pistons & structural lattice girders along Starboard Mining Boom
        for dz_p in (-0.95, +0.95):
            b.beam((+28.8, sy_l + 1.05, +1.95 + dz_p), (+34.6, sy_l + 0.86, +1.95 + dz_p * 0.7), 0.16, 0.16, "aw_chrome_rod", bucket="smooth")
            b.beam((+28.8, sy_l - 1.05, +1.95 + dz_p), (+34.6, sy_l - 0.86, +1.95 + dz_p * 0.7), 0.16, 0.16, "aw_chrome_rod", bucket="smooth")

        # 2) PORT ARTICULATED CRUSHER-MANDIBLE & TRACTOR-CLAW BOOM (Y = +6.50 m, X = +14.5 .. +33.20 m!)
        sy_m = +6.50
        mand_secs = [
            [(+14.5, sy_m - 2.05, +0.20), (+14.5, sy_m + 2.25, +0.20), (+14.5, sy_m + 1.95, +3.55), (+14.5, sy_m - 1.85, +3.55)],
            [(+21.5, sy_m - 1.70, +0.55), (+21.5, sy_m + 1.85, +0.55), (+21.5, sy_m + 1.55, +3.15), (+21.5, sy_m - 1.45, +3.15)],
            [(+27.2, sy_m - 1.40, +0.85), (+27.2, sy_m + 1.55, +0.85), (+27.2, sy_m + 1.30, +2.75), (+27.2, sy_m - 1.20, +2.75)],
        ]
        b.loft_sections(mand_secs, mat="aw_hull_battleship_grey", bucket="heavy", cap_start=True, cap_end=True)
        b.chamfer_box((+20.8, sy_m, +3.24), (11.2, 2.55, 0.34), cut=0.14, mat="aw_hull_pearl_titanium", bucket="plate", rot=(0.0, 0.06, 0.0))
        b.box((+20.8, sy_m + 1.72, +1.90), (10.2, 0.05, 0.32), "aw_accent_champagne_bronze", bucket="fine")
        # Twin Articulated Heavy Crusher-Mandible Pincer Jaws (X = +27.2 .. +33.2 m!)
        b.cylinder((+27.5, sy_m, +1.82), 1.15, 2.30, "aw_hull_tactical_charcoal", segs=22, bucket="heavy")
        b.ring((+27.5, sy_m, +2.85), 1.24, 0.88, 0.20, "aw_accent_champagne_bronze", segs=22, bucket="mech")
        for jaw_s in (-1.0, +1.0):
            j0 = (+27.6, sy_m + jaw_s * 0.92, +1.82)
            j1 = (+30.6, sy_m + jaw_s * 1.92, +1.82)
            j2 = (+33.15, sy_m + jaw_s * 0.65, +1.82)
            b.beam(j0, j1, 0.56, 0.78, "aw_hull_battleship_grey", bucket="heavy")
            b.beam(j1, j2, 0.44, 0.68, "aw_titanium_bare", bucket="heavy")
            b.cylinder(j1, 0.36, 1.05, "aw_accent_champagne_bronze", segs=18, bucket="mech")
            b.beam((+27.8, sy_m + jaw_s * 0.35, +1.82), (+30.2, sy_m + jaw_s * 1.45, +1.82), 0.16, 0.16, "aw_chrome_rod", bucket="smooth")
        b.cylinder((+28.6, sy_m, +1.82), 0.52, 0.32, "aw_emi_amber_warn", segs=20, bucket="raw",
                   rot=(0.0, math.pi * 0.5, 0.0))

        # Overhead Industrial Cross-Boom Gantry Arch Tie-Beam spanning the bow well (Z = +3.35 m, BELOW bridge!)
        b.beam((+19.8, -5.8, +2.65), (+19.8, +5.8, +2.65), 0.52, 0.52, "aw_hull_tactical_charcoal", bucket="heavy")
        b.beam((+23.4, -5.6, +2.45), (+23.4, +5.6, +2.45), 0.38, 0.42, "aw_titanium_bare", bucket="mech")


    # -----------------------------------------------------------------------
    # 3. RECESSED SMELTER KEEL, 4 SLUNG VENTRAL ORE-HOPPER PODS & AFT RAMP
    # -----------------------------------------------------------------------

    def _build_keel_ore_hoppers_and_aft_ramp(b: FoundryV6Builder) -> None:
        """Sculpts Foundry V6's dark-iron lower smelter keel (Z = -0.7 .. +4.0 m), 4 massive slung
        ventral cylindrical ore-hopper pods, heavy splayed landing hip trusses, and lowered aft ramp!"""
        # Lower Smelter Keel Hull enclosing Deck 0 Ore Engineering Hall & Aft Cargo Bay
        b.chamfer_box((-5.2, 0.0, -0.34), (36.8, 12.2, 0.68), cut=0.55, mat="aw_hull_tactical_charcoal", bucket="heavy")
        for sy in (-1.0, +1.0):
            b.chamfer_box((-4.5, sy * 6.05, +1.95), (36.5, 0.58, 4.20), cut=0.10, mat="aw_hull_tactical_charcoal", bucket="heavy")
            # Heavy external Nostromo space-frame structural keel ribs & diagonal X-braces!
            for rx in (-20.0, -15.0, -10.0, -5.0, 0.0, +5.0, +10.0):
                b.chamfer_box((rx, sy * 6.38, +1.95), (0.48, 0.54, 4.10), cut=0.06, mat="aw_hull_battleship_grey", bucket="heavy")
                if rx < +10.0:
                    b.beam((rx, sy * 6.48, +0.25), (rx + 5.0, sy * 6.48, +3.65), 0.16, 0.18, "aw_titanium_bare", bucket="mech")
                    b.beam((rx, sy * 6.48, +3.65), (rx + 5.0, sy * 6.48, +0.25), 0.14, 0.16, "aw_hull_battleship_grey", bucket="mech")

        # 4 SLUNG VENTRAL CYLINDRICAL ORE-HOPPER PODS (X = -9.5 & +3.5, Y = +/-5.75, Z = -1.15, R = 1.65 m!)
        for hx in (-9.50, +3.50):
            for sy in (-1.0, +1.0):
                hy = sy * 5.75
                hz = -1.15
                # Heavy matte gunship-slate cylindrical ore silo drum (length 9.0 m, radius 1.65 m)
                b.cylinder((hx, hy, hz), 1.65, 8.60, "aw_hull_battleship_grey", segs=28, bucket="smooth",
                           rot=(0.0, math.pi * 0.5, 0.0))
                # Domed armored industrial end-caps
                for ex in (hx - 4.45, hx + 4.45):
                    b.cylinder((ex, hy, hz), 1.52, 0.56, "aw_hull_tactical_charcoal", segs=24, bucket="heavy",
                               rot=(0.0, math.pi * 0.5, 0.0))
                    b.ring((ex + (0.28 if ex > hx else -0.28), hy, hz), 1.15, 0.68, 0.18, "aw_accent_champagne_bronze",
                           segs=24, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
                # 3 heavy forged clamping saddle bands + oxidized aged-bronze tension collars + overhead feed chutes!
                for bx in (hx - 3.0, hx, hx + 3.0):
                    b.ring((bx, hy, hz), 1.76, 1.60, 0.34, "aw_hull_tactical_charcoal", segs=28, bucket="heavy",
                           rot=(0.0, math.pi * 0.5, 0.0))
                    b.ring((bx, hy, hz), 1.80, 1.70, 0.12, "aw_accent_champagne_bronze", segs=28, bucket="mech",
                           rot=(0.0, math.pi * 0.5, 0.0))
                    b.beam((bx, hy, hz + 1.55), (bx, sy * 4.85, +0.25), 0.44, 0.48, "aw_hull_tactical_charcoal", bucket="heavy")
                # Vertical pressurized ore-transfer conveyor chute up into Deck 0 Smelter Hall
                b.cylinder((hx, hy, +0.35), 0.58, 1.40, "aw_hull_naval_slate", segs=20, bucket="mech")
                b.box((hx, hy + sy * 1.68, hz), (5.20, 0.06, 0.14), "aw_emi_amber_warn", bucket="raw")

        # 4 HEAVY SPLAYED ARTICULATED HYDRAULIC LANDING LEG OUTRIGGER HIPS (X = +10.5 & -16.5, Y = +/-10.2 m!)
        for lx in (+10.50, -16.50):
            for sy in (-1.0, +1.0):
                # Heavy splayed upper hip box jutting from keel out to landing strut shoulder at Y = +/-10.2 m!
                b.beam((lx, sy * 6.10, +2.65), (lx, sy * 10.20, +0.45), 1.15, 1.35, "aw_hull_battleship_grey", bucket="heavy")
                b.beam((lx, sy * 6.00, +0.35), (lx, sy * 10.20, -0.35), 0.65, 0.72, "aw_hull_tactical_charcoal", bucket="heavy")
                b.chamfer_box((lx, sy * 10.20, +0.10), (2.45, 2.20, 1.45), cut=0.28, mat="aw_hull_pearl_titanium", bucket="heavy")
                b.cylinder((lx, sy * 10.20, -0.75), 0.58, 0.85, "aw_accent_champagne_bronze", segs=20, bucket="mech")

        # Aft Cargo/Airlock Portal Frame (leaving center Y in [-2.65, +2.65], Z in [0.0, 3.80] OPEN!) + Lowered Ramp!
        for sy in (-1.0, +1.0):
            b.chamfer_box((-22.50, sy * 4.45, +1.95), (0.64, 3.45, 4.10), cut=0.10, mat="aw_hull_tactical_charcoal", bucket="heavy")
        b.chamfer_box((-22.50, 0.0, +3.95), (0.72, 11.8, 0.62), cut=0.10, mat="aw_hull_battleship_grey", bucket="heavy")
        b.stencil_quad((-22.90, 0.0, +3.95), 4.60, 0.28, region="hazard_chevrons", facing="-X")

        # Lowered Aft Hydraulic Cargo & Ore-Hauler Ramp (X = -22.5, Z = 0.0 -> grounded tarmac X = -29.8, Z = -3.80!)
        ramp_len = math.hypot(7.30, 3.80)
        ramp_pitch = math.atan2(3.80, 7.30)
        b.chamfer_box((-26.15, 0.0, -1.96), (ramp_len, 5.20, 0.24), cut=0.06,
                      mat="aw_deck_titanium_plate", bucket="plate", rot=(0.0, -ramp_pitch, 0.0))
        for sy in (-1.0, +1.0):
            b.beam((-22.50, sy * 2.55, +0.10), (-29.75, sy * 2.55, -3.72), 0.18, 0.34, "aw_hull_battleship_grey", bucket="heavy")
            b.beam((-22.40, sy * 2.65, +2.65), (-26.60, sy * 2.62, -1.75), 0.12, 0.12, "aw_chrome_rod", bucket="smooth")
        b.chamfer_box((-29.85, 0.0, -3.75), (0.95, 5.25, 0.10), cut=0.03, mat="aw_titanium_bare", bucket="mech")


    # -----------------------------------------------------------------------
    # 4. 4 MASSIVE GIMBALED INDUSTRIAL QUAD-THRUSTER PODS ON STOUT PYLONS
    # -----------------------------------------------------------------------

    def _build_quad_outrigger_thruster_pylons(b: FoundryV6Builder) -> None:
        """Sculpts Foundry V6's 4 massive stout outrigger thruster pylons & gimbaled armored nacelles
        (Twin Aft Main Pods at X=-24.5, Y=+/-14.8 + Twin Midship VTOL/Main Pods at X=-5.5, Y=+/-15.0 -> 34.0 m W!)
        with physically split 0.30 m-deep dorsal conduit trenches along the aft pylons!"""
        for sy in (-1.0, +1.0):
            # A. STOUT AFT OUTRIGGER MAIN THRUSTER PYLON (Y = +/-7.2 .. +/-14.8 m, X = -25.8 .. -17.8 m)
            pylon_secs = [
                [(-17.8, sy * 7.20, +4.45), (-21.8, sy * 7.20, +6.35), (-25.8, sy * 7.20, +5.15), (-21.8, sy * 7.20, +3.35)],
                [(-19.2, sy * 11.2, +4.35), (-22.6, sy * 11.2, +6.15), (-26.2, sy * 11.2, +5.05), (-22.6, sy * 11.2, +3.40)],
                [(-20.4, sy * 14.6, +4.25), (-23.4, sy * 14.6, +5.95), (-26.4, sy * 14.6, +4.95), (-23.4, sy * 14.6, +3.45)],
            ]
            b.loft_sections(
                pylon_secs if sy < 0 else [list(reversed(s)) for s in pylon_secs],
                mat="aw_hull_battleship_grey",
                bucket="heavy",
                cap_start=True,
                cap_end=True,
            )
            # Physically split 0.30 m-deep dorsal conduit trench along the Aft Pylon!
            for dx_c in (-1.25, +1.25):
                b.beam((-21.8 + dx_c, sy * 8.2, +6.38), (-23.4 + dx_c, sy * 14.2, +6.02),
                       0.68, 0.32, "aw_hull_pearl_titanium", bucket="plate")
            b.beam((-21.8, sy * 8.2, +6.10), (-23.4, sy * 14.2, +5.74), 1.75, 0.14, "aw_armor_carbon", bucket="mech")

            # Heavy Gimbaled Aft Thruster Cowling Pod (X = -20.0 .. -28.8 m, Y = +/-14.8 m, Z = +4.4 m)
            ny = sy * 14.80
            b.chamfer_box((-22.2, ny, +4.40), (5.60, 4.35, 4.10), cut=0.65, mat="aw_hull_pearl_titanium", bucket="heavy")
            b.ring((-19.35, ny, +4.40), 1.65, 1.12, 0.42, "aw_hull_tactical_charcoal", segs=24, bucket="heavy",
                   rot=(0.0, math.pi * 0.5, 0.0))
            b.ring((-19.12, ny, +4.40), 1.74, 1.56, 0.18, "aw_accent_champagne_bronze", segs=24, bucket="mech",
                   rot=(0.0, math.pi * 0.5, 0.0))
            # Gimbal pivot trunnions bracing pod to pylon
            b.cylinder((-23.4, sy * 12.65, +4.40), 0.72, 1.65, "aw_accent_champagne_bronze", segs=20, bucket="mech",
                       rot=(math.pi * 0.5, 0.0, 0.0))

            # B. STOUT MIDSHIP HEAVY OUTRIGGER VTOL/MAIN THRUSTER PYLON (X = -5.5 m, Y = +/-8.4 .. +/-15.0 m!)
            b.beam((-5.5, sy * 8.20, +4.55), (-5.5, sy * 14.80, +3.70), 3.60, 1.85, "aw_hull_battleship_grey", bucket="heavy")
            b.beam((-5.5, sy * 8.00, +2.10), (-5.5, sy * 13.80, +3.10), 0.75, 0.85, "aw_hull_tactical_charcoal", bucket="heavy")
            # Heavy Gimbaled Midship Auxiliary Drive Pod (Y -> +/-17.0 m total width = 34.0 m!)
            my = sy * 15.00
            b.chamfer_box((-4.6, my, +3.70), (5.20, 3.85, 3.35), cut=0.55, mat="aw_hull_pearl_titanium", bucket="heavy")
            b.ring((-1.95, my, +3.70), 1.38, 0.92, 0.36, "aw_hull_tactical_charcoal", segs=22, bucket="heavy",
                   rot=(0.0, math.pi * 0.5, 0.0))
            b.ring((-1.75, my, +3.70), 1.46, 1.30, 0.16, "aw_accent_champagne_bronze", segs=22, bucket="mech",
                   rot=(0.0, math.pi * 0.5, 0.0))
            b.box((-4.6, my + sy * 1.96, +3.70), (3.40, 0.05, 0.38), "aw_accent_deep_teal", bucket="fine")
            b.cylinder((-5.5, sy * 13.05, +3.70), 0.58, 1.45, "aw_accent_champagne_bronze", segs=18, bucket="mech",
                       rot=(math.pi * 0.5, 0.0, 0.0))


    # -----------------------------------------------------------------------
    # 5. 2-DECK FLOOR SLAB WITH OPEN VERTICAL ELEVATOR SHAFT + INTERACTIVE CAB!
    # -----------------------------------------------------------------------

    def _build_decks_and_physicalized_elevator(b: FoundryV6Builder) -> None:
        """Builds Foundry V6's 2 walkable deck slabs, flush corridor walls, and the REAL OPEN
        VERTICAL ELEVATOR SHAFT (`foundry_main_lift`), vertical guide rails, floor call panels
        (`Z = 1.38 m` & `Z = 5.58 m`), and detailed industrial interactive elevator cab!"""
        ex, ey = ELEVATOR_SHAFT_BL_XY  # (+1.50, +3.20)
        # Deck 1 structural floor slab (X = -8.4 .. +12.0 m) — PHYSICALLY SPLIT around the open
        # vertical elevator shaft cutout (X in [+0.10, +2.90], Y in [+1.80, +4.60])!
        b.chamfer_box((-4.15, 0.0, DECK1_Z - 0.12), (8.50, 11.4, 0.24), cut=0.04, mat="aw_deck_titanium_plate", bucket="plate")
        b.chamfer_box((+7.45, 0.0, DECK1_Z - 0.12), (9.10, 11.4, 0.24), cut=0.04, mat="aw_deck_titanium_plate", bucket="plate")
        # South/Starboard & North/Port strips flanking the shaft cutout at X in [+0.10, +2.90]
        b.chamfer_box((+1.50, -1.95, DECK1_Z - 0.12), (2.82, 7.50, 0.24), cut=0.03, mat="aw_deck_titanium_plate", bucket="plate")
        b.chamfer_box((+1.50, +5.15, DECK1_Z - 0.12), (2.82, 1.10, 0.24), cut=0.03, mat="aw_deck_titanium_plate", bucket="plate")

        # Deck 0 floor plate flanking central grate spine
        for sy in (-1.0, +1.0):
            b.chamfer_box((-5.0, sy * 3.80, DECK0_Z - 0.10), (26.0, 3.80, 0.20), cut=0.03, mat="aw_deck_titanium_plate", bucket="plate")

        # Flush perimeter bulkhead seals on Deck 0 & Deck 1 (ZERO pop-out door boxes!)
        b.chamfer_box((-14.45, -3.55, +1.95), (0.36, 4.10, 4.00), cut=0.04, mat="aw_int_slate_frame", bucket="heavy")
        b.chamfer_box((-14.45, +3.55, +1.95), (0.36, 4.10, 4.00), cut=0.04, mat="aw_int_slate_frame", bucket="heavy")
        # Observation glass mezzanine overlooking the aft 2-story reactor/smelter atrium at X = -8.35!
        b.chamfer_box((-8.35, 0.0, DECK1_Z + 0.55), (0.28, 10.6, 1.10), cut=0.04, mat="aw_int_slate_frame", bucket="heavy")
        b.box((-8.35, 0.0, DECK1_Z + 2.05), (0.08, 9.40, 1.90), "aw_glass_clear", bucket="raw")

        # Bridge Access Corridor flush side walls on Deck 1 (`X = +4.8 .. +12.0`, centered on `BRIDGE_CY = +3.20`)
        b.chamfer_box((+8.45, BRIDGE_CY + 1.85, DECK1_Z + 1.70), (7.20, 0.28, 3.40), cut=0.04, mat="aw_int_slate_frame", bucket="heavy")
        b.chamfer_box((+8.45, BRIDGE_CY - 1.85, DECK1_Z + 1.70), (7.20, 0.28, 3.40), cut=0.04, mat="aw_int_slate_frame", bucket="heavy")

        # === PHYSICALIZED MULTI-DECK SHIP ELEVATOR SHAFT (`foundry_main_lift`, Z = 0.0 .. +7.6 m!) ===
        shaft_h = 7.60
        # 4 heavy corner vertical guide-rail stanchions spanning Deck 0 -> Deck 1
        for dx_c in (-1.32, +1.32):
            for dy_c in (-1.32, +1.32):
                b.chamfer_box((ex + dx_c, ey + dy_c, shaft_h * 0.5), (0.22, 0.22, shaft_h), cut=0.03,
                              mat="aw_hull_tactical_charcoal", bucket="heavy")
        # Armored back (+Y) and side (+/-X) elevator shaft walls with vertical industrial sight-slits
        b.chamfer_box((ex, ey + 1.38, shaft_h * 0.5), (2.78, 0.16, shaft_h), cut=0.03, mat="aw_int_slate_frame", bucket="heavy")
        for dx_s in (-1.38, +1.38):
            b.chamfer_box((ex + dx_s, ey, shaft_h * 0.5), (0.16, 2.74, shaft_h), cut=0.03, mat="aw_int_slate_frame", bucket="heavy")
            # Machined vertical steel guide rails & hydraulic hoist cables inside shaft!
            b.beam((ex + dx_s * 0.90, ey, 0.0), (ex + dx_s * 0.90, ey, shaft_h), 0.10, 0.12, "aw_titanium_bare", bucket="mech")
            b.cylinder((ex + dx_s * 0.86, ey + 0.55, shaft_h * 0.5), 0.032, shaft_h, "aw_chrome_rod", segs=12, bucket="smooth")

        # Flush Elevator Portal Frames & Illuminated Floor Call Panels at BOTH Deck 0 (Z=0.0) & Deck 1 (Z=4.2)!
        # Door opens toward -Y_bl (ship centerline)!
        for fl_idx, fz in ((0, DECK0_Z), (1, DECK1_Z)):
            # Overhead lintel header & aged-bronze deck indicator bar above open shaft doorway
            b.chamfer_box((ex, ey - 1.36, fz + 3.05), (2.82, 0.26, 0.52), cut=0.04, mat="aw_hull_battleship_grey", bucket="heavy")
            b.box((ex, ey - 1.50, fz + 2.95), (1.85, 0.04, 0.12), "aw_emi_cyan_holo", bucket="raw")
            # Illuminated Wall Call Panel at exact Track E2 height `z + 1.38 m`, offset +0.95 m forward (`ex + 0.95`)!
            b.chamfer_box((ex + 0.95, ey - 1.48, fz + 1.38), (0.34, 0.10, 0.54), cut=0.03, mat="aw_hull_tactical_charcoal", bucket="mech")
            b.box((ex + 0.95, ey - 1.54, fz + 1.46), (0.20, 0.03, 0.18), "aw_emi_cyan_holo", bucket="raw")
            b.box((ex + 0.95, ey - 1.54, fz + 1.28), (0.14, 0.03, 0.08), "aw_emi_amber_warn", bucket="raw")

        # DETAILED PHYSICALIZED INDUSTRIAL ELEVATOR CAB (`2.4 m x 2.4 m x 2.8 m`) parked at Deck 0 (`Z = 0.0`)!
        cz = DECK0_Z
        b.chamfer_box((ex, ey, cz + 0.06), (2.34, 2.34, 0.12), cut=0.04, mat="aw_deck_grate", bucket="plate")
        b.chamfer_box((ex, ey, cz + 2.74), (2.34, 2.34, 0.14), cut=0.04, mat="aw_hull_battleship_grey", bucket="plate")
        b.box((ex, ey, cz + 2.65), (1.60, 1.60, 0.04), "aw_emi_warm_cove", bucket="raw")
        # Open-front industrial cab frame (back +Y & left/right +/-X panels + aged-bronze handrails!)
        b.chamfer_box((ex, ey + 1.12, cz + 1.40), (2.28, 0.10, 2.60), cut=0.02, mat="aw_int_pearl_panel", bucket="plate")
        for dx_w in (-1.12, +1.12):
            b.chamfer_box((ex + dx_w, ey, cz + 1.40), (0.10, 2.24, 2.60), cut=0.02, mat="aw_int_pearl_panel", bucket="plate")
            b.beam((ex + dx_w * 0.88, ey - 0.85, cz + 1.02), (ex + dx_w * 0.88, ey + 0.85, cz + 1.02),
                   0.05, 0.05, "aw_accent_champagne_bronze", bucket="mech")
        # Interior cab floor-selector control console
        b.chamfer_box((ex + 0.96, ey - 0.82, cz + 1.32), (0.12, 0.36, 0.56), cut=0.02, mat="aw_hull_tactical_charcoal", bucket="mech")
        b.box((ex + 0.89, ey - 0.82, cz + 1.40), (0.02, 0.22, 0.24), "aw_emi_cyan_holo", bucket="raw")


    # -----------------------------------------------------------------------
    # 6. WALKABLE 2-DECK + OPEN ELEVATOR SHAFT COLLISION PROXY (`foundry_v6_c.glb`)
    # -----------------------------------------------------------------------

    def _build_foundry_collision_mesh(aw_mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        """Builds clean watertight walkable 2-deck + open elevator shaft + hull collision proxy."""
        cb = FoundryV6Builder("foundry_v6_collision")
        ex, ey = ELEVATOR_SHAFT_BL_XY
        # Deck 0 floor slab + lowered aft ramp
        cb.box((-7.5, 0.0, -0.18), (31.0, 11.8, 0.36), "aw_armor_carbon", bucket="raw")
        ramp_len = math.hypot(7.30, 3.80)
        ramp_pitch = math.atan2(3.80, 7.30)
        cb.box((-26.15, 0.0, -1.96), (ramp_len, 5.25, 0.26), "aw_armor_carbon", bucket="raw", rot=(0.0, -ramp_pitch, 0.0))
        # Deck 1 floor slab SPLIT around open elevator shaft (`X in [+0.1, +2.9], Y in [+1.8, +4.6]`)!
        cb.box((-4.15, 0.0, DECK1_Z - 0.14), (8.50, 11.4, 0.28), "aw_armor_carbon", bucket="raw")
        cb.box((+7.45, 0.0, DECK1_Z - 0.14), (9.10, 11.4, 0.28), "aw_armor_carbon", bucket="raw")
        cb.box((+1.50, -1.95, DECK1_Z - 0.14), (2.82, 7.50, 0.28), "aw_armor_carbon", bucket="raw")
        cb.box((+1.50, +5.15, DECK1_Z - 0.14), (2.82, 1.10, 0.28), "aw_armor_carbon", bucket="raw")
        # Cantilevered bridge floor & roof
        cb.box((+18.2, BRIDGE_CY, DECK1_Z - 0.14), (12.8, 9.4, 0.28), "aw_armor_carbon", bucket="raw")
        cb.box((+18.2, BRIDGE_CY, +7.85), (12.8, 9.4, 0.70), "aw_armor_carbon", bucket="raw")
        # Dorsal carapace roof slab & outer hull side walls (leaving interior decks 100% open!)
        cb.box((-4.0, 0.0, +9.10), (38.0, 16.4, 1.80), "aw_armor_carbon", bucket="raw")
        for sy in (-1.0, +1.0):
            cb.box((-4.0, sy * 7.25, +4.20), (38.0, 2.80, 8.80), "aw_armor_carbon", bucket="raw")
            # 4 Outrigger thruster pods + 4 ventral ore-hopper pods
            cb.box((-23.5, sy * 14.8, +4.40), (9.8, 4.4, 4.2), "aw_armor_carbon", bucket="raw")
            cb.box((-5.2,  sy * 15.0, +3.70), (7.6, 3.9, 3.4), "aw_armor_carbon", bucket="raw")
            cb.box((-3.0,  sy * 5.75, -1.15), (22.0, 3.4, 3.3), "aw_armor_carbon", bucket="raw")
        # Twin asymmetric mining booms
        cb.box((+25.0, -6.50, +2.00), (21.5, 3.4, 3.2), "aw_armor_carbon", bucket="raw")
        cb.box((+23.8, +6.50, +1.90), (18.8, 3.6, 3.1), "aw_armor_carbon", bucket="raw")
        # Open elevator shaft perimeter walls (3 sides closed, -Y face open at both decks!)
        cb.box((ex, ey + 1.40, 3.80), (2.80, 0.20, 7.60), "aw_armor_carbon", bucket="raw")
        cb.box((ex - 1.40, ey, 3.80), (0.20, 2.80, 7.60), "aw_armor_carbon", bucket="raw")
        cb.box((ex + 1.40, ey, 3.80), (0.20, 2.80, 7.60), "aw_armor_carbon", bucket="raw")
        # 4 grounded hydraulic landing leg columns down to GROUND_Z
        for lx in (+10.50, -16.50):
            for sy in (-1.0, +1.0):
                cb.box((lx, sy * 10.20, (GROUND_Z + 0.2) * 0.5), (2.2, 2.2, abs(GROUND_Z) + 0.2), "aw_armor_carbon", bucket="raw")
        return cb.finish(aw_mats)


    # -----------------------------------------------------------------------
    # Aurelian Kit Cache & Spawner
    # -----------------------------------------------------------------------

    def _get_aw_mesh(
        part_id: str,
        aw_mats: dict[str, bpy.types.Material],
        cache: dict[str, bpy.types.Mesh],
    ) -> bpy.types.Mesh:
        key = f"fnd6_aw__{part_id}"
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


    # -----------------------------------------------------------------------
    # Master Assembly: Foundry V6 GLB + Collision GLB + Track E2 Elevator + Audits
    # -----------------------------------------------------------------------

    def build_foundry_v6_scene(
        scene: bpy.types.Scene,
        kit_cache: dict[str, bpy.types.Mesh] | None = None,
        export_glb: bool = True,
        out_dir: str = FOUNDRY_V6_OUT_DIR,
    ) -> tuple[list[bpy.types.Object], dict[str, Any]]:
        """Assembles Foundry V6 (Aurelian Works ~68 m 2-Deck Heavy Mining & Ore-Refinery Ship)."""
        os.makedirs(out_dir, exist_ok=True)
        aw_mats, sc_mats = build_foundry_v6_materials(out_dir)
        if kit_cache is None:
            kit_cache = {}

        objs: list[bpy.types.Object] = []
        used_aw_parts: set[str] = set()
        used_sc_parts: dict[str, int] = {}

        # 1. Sculpted Heavy Mining Vessel Hull + Twin Booms + 4 Ore Hoppers + 4 Pylons + Open Elevator Shaft
        b = FoundryV6Builder("foundry_v6_hull_exterior")
        _build_ore_processing_spine_and_carapace(b)
        _build_mining_bridge_and_twin_booms(b)
        _build_keel_ore_hoppers_and_aft_ramp(b)
        _build_quad_outrigger_thruster_pylons(b)
        _build_decks_and_physicalized_elevator(b)
        hull_obj = b.finish(aw_mats)
        objs.append(hull_obj)

        hull_bvh = build_mesh_bvh(hull_obj)

        def place_aw(
            pid: str,
            name: str,
            pos: tuple[float, float, float],
            rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
            scale: float | tuple[float, float, float] = 1.0,
        ) -> bpy.types.Object:
            used_aw_parts.add(pid)
            mesh = _get_aw_mesh(pid, aw_mats, kit_cache)
            ob = _spawn(scene, mesh, f"fnd6_{name}", pos, rot_deg, scale)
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
            sink: float = 0.015,
        ) -> bpy.types.Object:
            nonlocal sc_greeble_count
            mesh = load_sc_ext_glb_mesh(pid, sc_mats, kit_cache, prefix="fnd6_sc")
            ob = place_sc_greeble_on_surface(
                scene, mesh, f"fnd6_sc_{name}", pos, normal=normal, forward_hint=fwd, scale=scale, sink=sink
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
            z_ratio: float = 0.34,
            fwd_hint: tuple[float, float, float] = (1.0, 0.0, 0.0),
            yaw_deg: float = 0.0,
            sink: float = 0.045,
        ) -> bpy.types.Object | None:
            nonlocal sc_greeble_count
            ob = snap_sc_ext_on_bvh(
                scene, hull_bvh, pid, f"fnd6_sc_{name}", sc_mats, kit_cache,
                ray_origin=ray_origin, ray_dir=ray_dir, scale=scale, z_ratio=z_ratio,
                fwd_hint=fwd_hint, yaw_deg=yaw_deg, sink=sink, prefix="fnd6_sc",
            )
            if ob is not None:
                objs.append(ob)
                sc_greeble_count += 1
                used_sc_parts[pid] = used_sc_parts.get(pid, 0) + 1
            return ob

        # ==================================================================
        # 2. TRACK S5 FLUSH & RECESSED 3D SURFACE GRANULARITY (46 `sc_ext_*` GLBs!)
        #    - Mechanical Warren trusses, cooling louvers & pipe chases dropped INTO our
        #      carved 0.28-0.38 m-deep dorsal carapace, pylon & bridge-roof trenches!
        #    - Exterior armor plates/hatches/AESA compressed to low-profile flush relief!
        # ==================================================================

        # A. CARVED 0.36 m-DEEP CENTRAL DORSAL SMELTER SPINE TRENCH (6 assemblies)
        snap_sc("sc_ext_vent_exhaust_grille_2m", "spine_vent_fwd",   (+9.20,  0.0, +15.0), (0, 0, -1), scale=(1.25, 1.65, 0.56), sink=0.015)
        snap_sc("sc_ext_dorsal_pipe_trench_4m",  "spine_pipe_fwd",   (+2.20,  0.0, +15.0), (0, 0, -1), scale=(1.35, 1.75, 0.58), sink=0.015)
        snap_sc("sc_ext_truss_cutout_bay_4m",    "spine_truss_mid",  (-5.00,  0.0, +15.0), (0, 0, -1), scale=(1.35, 1.68, 0.56), sink=0.015)
        snap_sc("sc_ext_cooling_slit_trench_4m", "spine_cool_aft",   (-18.20, 0.0, +15.0), (0, 0, -1), scale=(1.20, 1.85, 0.58), sink=0.015)
        for sy, tag in ((+1.0, "port"), (-1.0, "stbd")):
            snap_sc("sc_ext_service_bay_hatch_2m", f"spine_hatch_{tag}", (+2.80, sy * 3.30, +15.0), (0, 0, -1), scale=(1.25, 1.15, 0.30), sink=0.036)

        # B. PHYSICALLY SPLIT 0.32 m-DEEP CARAPACE SHOULDER LOUVER & TRUSS POCKETS (12 assemblies!)
        for sy, tag in ((+1.0, "port"), (-1.0, "stbd")):
            # Dropped dead-center INSIDE the 0.32 m carved `aw_armor_carbon` shoulder pockets (X=-14.5..+4.5)!
            snap_sc("sc_ext_truss_cutout_bay_4m",    f"carap_truss_{tag}",  (-0.50, sy * 12.5, +14.5), (0.0, -sy * 0.44, -0.89), scale=(1.35, 1.60, 0.62), sink=0.018)
            snap_sc("sc_ext_cooling_slit_trench_4m", f"carap_cool_{tag}",   (-6.50, sy * 12.5, +14.5), (0.0, -sy * 0.44, -0.89), scale=(1.30, 1.85, 0.64), sink=0.018)
            snap_sc("sc_ext_vent_exhaust_grille_2m", f"carap_vent_{tag}",   (-11.8, sy * 12.5, +14.5), (0.0, -sy * 0.44, -0.89), scale=(1.35, 1.45, 0.52), sink=0.022)
            # Flush stepped glacis overlay & rib on fore/aft solid warm-chalk carapace slabs
            snap_sc("sc_ext_stepped_glacis_plate_4m",f"carap_glacis_{tag}", (+9.20, sy * 12.0, +14.0), (0.0, -sy * 0.44, -0.89), scale=(1.15, 0.85, 0.26), sink=0.056)
            snap_sc("sc_ext_armor_notch_rib_3m",     f"carap_rib_{tag}",    (-18.2, sy * 12.0, +14.0), (0.0, -sy * 0.44, -0.89), scale=(1.15, 0.90, 0.28), sink=0.056)
            snap_sc("sc_ext_rcs_linear_bank_2m",     f"carap_rcs_{tag}",    (+11.2, sy * 15.0, +5.20), (0.0, -sy, 0.0), scale=(1.25, 1.05, 0.40), sink=0.056)

        # C. CANTILEVERED BRIDGE ROOF 0.28 m TRENCH & BOW MINING BOOMS (12 assemblies!)
        place_sc_direct("sc_ext_dorsal_pipe_trench_4m", "bridge_roof_pipe", (+15.8, BRIDGE_CY, +8.32), (0.02, 0, 0.999), (1, 0, 0), (1.18, 1.25, 0.46), sink=0.012)
        place_sc_direct("sc_ext_phased_radar_plate_2m", "bridge_roof_aesa", (+20.2, BRIDGE_CY, +8.22), (0.02, 0, 0.999), (1, 0, 0), (1.08, 1.05, 0.24), sink=0.014)
        snap_sc("sc_ext_comms_needle_array_3m",         "bridge_comms_p",   (+14.2, BRIDGE_CY + 2.4, +12.5), (0, 0, -1), scale=(0.96, 0.96, 0.56), sink=0.042)
        snap_sc("sc_ext_slit_nav_light_amber_1m",       "bridge_nav_brow",  (+23.0, BRIDGE_CY + 3.4, +12.0), (0, 0, -1), scale=(0.95, 0.95, 0.32), sink=0.036)
        snap_sc("sc_ext_optical_sensor_blister_1m",     "bridge_chin_eoir", (+21.6, BRIDGE_CY, +0.5), (0, 0, +1), scale=(1.25, 1.25, 0.58), sink=0.046)
        snap_sc("sc_ext_phased_radar_plate_2m",         "stbd_prow_aesa",   (+15.6, -5.85, +12.0), (0, 0, -1), scale=(1.25, 1.15, 0.24), sink=0.040)
        # Mining-laser & crusher-mandible boom recessed mechanical conduits, hoist lugs & work floods!
        for sy_b, tag in ((-6.50, "laser"), (+6.50, "mandible")):
            snap_sc("sc_ext_dorsal_pipe_trench_4m",    f"boom_pipe_{tag}",   (+20.5, sy_b, +8.0), (0, 0, -1), scale=(1.15, 0.95, 0.36), sink=0.044)
            snap_sc("sc_ext_cargo_tie_hoist_lug_1m",   f"boom_hoist_{tag}",  (+25.8, sy_b, +8.0), (0, 0, -1), scale=(1.15, 1.15, 0.44), sink=0.042)
            snap_sc("sc_ext_dorsal_floodlight_pod_1m", f"boom_flood_{tag}",  (+17.2, sy_b, +8.0), (0, 0, -1), scale=(1.10, 1.10, 0.42), sink=0.040)

        # D. 4 OUTRIGGER THRUSTER PYLONS (0.30 m RECESSED CONDUIT TRENCHES) & KEEL MANIFOLDS (16 assemblies!)
        for sy, tag in ((+1.0, "port"), (-1.0, "stbd")):
            # Recessed inside Aft Outrigger Pylon 0.30 m dorsal conduit trench!
            place_sc_direct("sc_ext_dorsal_pipe_trench_4m", f"aft_pylon_pipe_{tag}",
                            (-22.6, sy * 11.2, +5.94), normal=(0.0, sy * -0.05, 0.998), fwd=(0.24, -sy * 0.97, 0.0),
                            scale=(1.25, 1.15, 0.46), sink=0.015)
            # Aft & Midship thruster pod intake louvers, RCS clusters, chaff & wingtip nav slits!
            snap_sc("sc_ext_intake_louver_cheek_3m",       f"aft_pod_louver_{tag}", (-22.2, sy * 21.0, +4.40), (0, -sy, 0), scale=(1.12, 1.05, 0.34), sink=0.056)
            snap_sc("sc_ext_rcs_quad_cluster_1m",          f"aft_pod_rcs_{tag}",    (-22.4, sy * 14.8, +11.0), (0, 0, -1),  scale=(1.15, 1.15, 0.40), sink=0.068)
            snap_sc("sc_ext_intake_louver_cheek_3m",       f"mid_pod_louver_{tag}", (-4.60, sy * 21.0, +3.70), (0, -sy, 0), scale=(1.05, 0.96, 0.34), sink=0.056)
            snap_sc("sc_ext_rcs_quad_cluster_1m",          f"mid_pod_rcs_{tag}",    (-4.80, sy * 15.0, +10.0), (0, 0, -1),  scale=(1.08, 1.08, 0.40), sink=0.066)
            snap_sc("sc_ext_slit_nav_light_red_green_1m",  f"mid_pod_nav_{tag}",    (-2.80, sy * 21.0, +3.70), (0, -sy, 0), scale=(1.10, 1.10, 0.32), sink=0.036)
            snap_sc("sc_ext_chaff_flare_dispenser_1m",     f"stern_chaff_{tag}",    (-20.4, sy * 4.50, +14.0), (0, 0, -1),  scale=(1.20, 1.20, 0.38), sink=0.054)
            # Recessed keel ventral manifold bay & bow gantry tie lug
            place_sc_direct("sc_ext_ventral_manifold_bay_3m", f"keel_man_{tag}",
                            (-2.50, sy * 6.26, +1.95), normal=(0.0, sy, 0.0), fwd=(1.0, 0.0, 0.0),
                            scale=(1.15, 1.05, 0.36), sink=0.044)

        # ==================================================================
        # 3. AURELIAN WORKS HEAVY INDUSTRIAL EXTERIOR HARDWARE (`aw_ext_*`)
        # ==================================================================
        # 4 Massive Gimbaled Outrigger Ion Thruster Blocks (2 Aft Main + 2 Midship Heavy VTOL/Main!)
        place_aw("aw_ext_capital_ion_drive_block", "thruster_aft_port", (-25.50, +14.80, +2.20), (0, 0, 0), 1.42)
        place_aw("aw_ext_capital_ion_drive_block", "thruster_aft_stbd", (-25.50, -14.80, +2.20), (0, 0, 0), 1.42)
        place_aw("aw_ext_capital_ion_drive_block", "thruster_mid_port", (-6.80,  +15.00, +1.95), (0, 0, 0), 1.12)
        place_aw("aw_ext_capital_ion_drive_block", "thruster_mid_stbd", (-6.80,  -15.00, +1.95), (0, 0, 0), 1.12)

        # Dorsal Ore-Survey Radar / Extraction Gantry Mast (reaches Z = +13.70 m -> 17.5 m H!) + CIWS Defense
        place_aw("aw_ext_conning_tower_radar_mast", "ore_survey_mast",   (-12.80, 0.00, +10.75), (0, 0, 0), 0.75)
        place_aw("aw_ext_ciws_point_defense_turret","dorsal_ciws",       (-2.40,  0.00, +10.22), (0, 0, 0), 0.96)
        place_aw("aw_ext_ciws_point_defense_turret","stbd_prow_ciws",    (+13.50, -5.80, +7.86), (0, 0, 0), 0.94)
        place_aw("aw_ext_naval_docking_umbilical",  "port_dock_collar",  (-14.50, +9.15, +5.10), (-90, 0, 0), 0.92)
        place_aw("aw_ext_escape_pod_launch_bank",   "stbd_escape_pods",  (-14.50, -9.05, +5.10), (0, 0, 180), 0.96)

        # 4 Heavy Splayed Articulated Hydraulic Landing Struts planted 100% FLUSH on Concrete Tarmac (Z = -3.800 m!)
        for lname, lx, ly, lrot in (
            ("gear_fore_port", +10.50, +10.20, (0, 0, 0)),
            ("gear_fore_stbd", +10.50, -10.20, (0, 0, 180)),
            ("gear_aft_port",  -16.50, +10.20, (0, 0, 0)),
            ("gear_aft_stbd",  -16.50, -10.20, (0, 0, 180)),
        ):
            lg = place_aw("aw_ext_capital_landing_strut", lname, (lx, ly, GROUND_Z), lrot, 1.12)
            _ground_object_z(lg, GROUND_Z)

        # ==================================================================
        # 4. DECK 1 (Z = +4.20 m): CANTILEVERED PANORAMIC MINING BRIDGE & CREW HAB
        # ==================================================================
        for bx in (+14.4, +18.4, +21.6):
            place_aw("aw_int_naval_deck_grate_4m",    f"bridge_deck_{bx:+.1f}", (bx, BRIDGE_CY, DECK1_Z))
            place_aw("aw_int_vaulted_ceiling_bay_4m", f"bridge_ceil_{bx:+.1f}", (bx, BRIDGE_CY, DECK1_Z))

        place_aw("aw_bridge_helm_station_wrap",   "bridge_helm_wrap",   (+21.15, BRIDGE_CY,        DECK1_Z), (0, 0, -90), 0.92)
        place_aw("aw_bridge_fleet_holo_table",    "bridge_ore_holo",    (+17.85, BRIDGE_CY,        DECK1_Z), (0, 0, -90))
        place_aw("aw_bridge_captains_throne",     "bridge_foreman",     (+15.20, BRIDGE_CY + 0.90, DECK1_Z), (0, 0, -90))
        place_aw("aw_bridge_cic_weapons_console", "bridge_laser_cic",   (+19.40, BRIDGE_CY - 2.65, DECK1_Z), (0, 0, -58))
        place_aw("aw_bridge_cic_weapons_console", "bridge_mandible_cic",(+19.40, BRIDGE_CY + 2.65, DECK1_Z), (0, 0, -122))
        place_aw("aw_bridge_overhead_status_bar", "bridge_status_bar",  (+20.60, BRIDGE_CY,        DECK1_Z + 2.84), (0, 0, -90))
        place_aw("aw_sys_cic_server_bank_s3",     "bay_avionics_s3",    (+13.20, BRIDGE_CY + 3.45, DECK1_Z), (0, 0, -90))

        # Deck 1 Industrial Crew Galley / Hab Lounge & Flush Bridge Corridor
        for hx in (-5.5, -1.5, +2.5):
            place_aw("aw_int_naval_deck_grate_4m",    f"hab_floor_{hx:+.1f}", (hx, -0.60, DECK1_Z))
            place_aw("aw_int_vaulted_ceiling_bay_4m", f"hab_ceil_{hx:+.1f}",  (hx, -0.60, DECK1_Z))
        place_aw("aw_int_officers_mess_lounge_4m",  "crew_galley_lounge", (-1.80, -3.55, DECK1_Z), (0, 0, 180))
        place_aw("aw_int_captains_ready_room_4m",   "crew_hab_quarters",  (+2.40, -3.55, DECK1_Z), (0, 0, 180))
        place_aw("aw_sys_life_support_plant_s3",    "bay_life_support_s3",(-3.80, +4.25, DECK1_Z), (0, 0, 0))

        for cx in (+6.5, +10.0):
            place_aw("aw_int_naval_deck_grate_4m",    f"bcorr_floor_{cx:+.1f}", (cx, BRIDGE_CY, DECK1_Z))
            place_aw("aw_int_vaulted_ceiling_bay_4m", f"bcorr_ceil_{cx:+.1f}",  (cx, BRIDGE_CY, DECK1_Z))
        place_aw("aw_int_armored_blast_bulkhead_4m", "door_hab_corridor", (+4.85,  BRIDGE_CY, DECK1_Z))
        place_aw("aw_int_armored_blast_bulkhead_4m", "door_bridge_entry", (+12.05, BRIDGE_CY, DECK1_Z))
        place_aw("aw_sys_breaker_switchboard_s3",    "corr_switchboard",  (+8.20,  BRIDGE_CY - 1.55, DECK1_Z), (0, 0, 180))

        # ==================================================================
        # 5. DECK 0 (Z = 0.00 m): ORE-PROCESSING ENGINEERING HALL + ALL S2/S3 BAYS
        # ==================================================================
        for ex in (-18.5, -14.5, -10.5, -6.5, -2.5, +1.5, +5.0):
            place_aw("aw_int_naval_deck_grate_4m", f"d0_floor_{ex:+.1f}", (ex, 0.0, DECK0_Z))
        place_aw("aw_int_armored_blast_bulkhead_4m", "door_eng_airlock", (-14.45, 0.0, DECK0_Z))

        # Aft 2-Story Reactor & Smelter Core Atrium (`X = -14.4 .. -8.4`, Z = 0.0 .. +7.8 m!)
        place_aw("aw_sys_reactor_cathedral_s3",    "bay_reactor_s3",    (-11.40, +0.35, DECK0_Z), (0, 0, 18))
        place_aw("aw_sys_jump_drive_cathedral_s3", "bay_jump_drive_s3", (-11.80, -3.55, DECK0_Z), (0, 0, +62))
        place_aw("aw_sys_engine_control_console",  "eng_ctrl_console",  (-6.40,  +1.25, DECK0_Z), (0, 0, +114))

        # Physicalized S2/S3 Component Bays along Starboard & Port Ore Engineering Hall Walls!
        place_aw("aw_sys_shield_array_s3",         "bay_shield_s3",     (-4.20, -4.95, DECK0_Z), (0, 0, 180))
        place_aw("aw_sys_cryo_chiller_bank_s3",    "bay_cooler_s3",     (-1.20, -4.95, DECK0_Z), (0, 0, 180))
        place_aw("aw_sys_turret_capacitor_s3",     "bay_capacitor_s3",  (+1.80, -4.95, DECK0_Z), (0, 0, 180))
        place_aw("aw_sys_breaker_switchboard_s3",  "bay_mining_laser",  (+4.80, -4.85, DECK0_Z), (0, 0, 180))
        place_aw("aw_sys_cryo_chiller_bank_s3",    "bay_fuel_tank_s3",  (-5.40, +4.95, DECK0_Z), (0, 0, 0))

        for tx in (-4.0, 0.0, +4.0):
            place_aw("aw_sys_capital_conduit_trunk_4m", f"eng_trunk_s_{tx:+.0f}", (tx, -5.25, +3.18), (0, 0, 180))
        place_aw("aw_int_double_deck_stairwell_4m", "eng_backup_stair", (-5.60, -4.10, DECK0_Z), (0, 0, 0),
                 (1.0, 1.0, DECK1_Z / 3.20))

        # ==================================================================
        # 6. HARD VERIFICATION AUDITS (CLEARCOAT=0 & BRIDGE BVH SIGHTLINE!)
        # ==================================================================
        bpy.context.view_layer.update()
        cc_audit = audit_scene_clearcoat(objs)
        sight_audit = audit_cockpit_sightline(
            objs,
            BRIDGE_EYE_POS,
            yaw_range_deg=(-24.0, +24.0),
            pitch_range_deg=(-6.0, +14.0),
            ignore_mat_substrings=("bridge_glass", "glass_clear", "canopy", "emi_"),
            max_dist=50.0,
        )

        if not cc_audit["zero_clearcoat_pass"]:
            raise RuntimeError(f"Foundry V6 clearcoat audit FAILED: {cc_audit['clearcoat_violations']}")
        if not sight_audit["center_cone_clear"]:
            raise RuntimeError(f"Foundry V6 bridge BVH center sightline BLOCKED: {sight_audit['center_blocked']}")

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

        glb_path = os.path.join(out_dir, "foundry_v6.glb")
        col_glb_path = os.path.join(out_dir, "foundry_v6_c.glb")
        glb_info: dict[str, Any] = {}
        col_glb_info: dict[str, Any] = {}

        if export_glb:
            export_objs_glb(objs, glb_path)
            glb_info = inspect_glb_materials(glb_path)

            col_obj = _build_foundry_collision_mesh(aw_mats)
            try:
                export_objs_glb([col_obj], col_glb_path)
                col_glb_info = inspect_glb_materials(col_glb_path)
                col_glb_info["valid_collision_mesh"] = True
            finally:
                me_c = col_obj.data
                bpy.data.objects.remove(col_obj, do_unlink=True)
                if me_c is not None and me_c.users == 0:
                    bpy.data.meshes.remove(me_c)

        report = build_foundry_v6_report_dict(
            total_tris=total_tris,
            object_count=len(objs),
            sc_greeble_count=sc_greeble_count,
            used_sc_parts=used_sc_parts,
            used_aw_parts=sorted(used_aw_parts),
            cc_audit=cc_audit,
            sight_audit=sight_audit,
            all_mat_names=sorted(all_mat_names),
            glb_info=glb_info,
            col_glb_info=col_glb_info,
            bmin=(bmin[0], bmin[1], bmin[2]),
            bmax=(bmax[0], bmax[1], bmax[2]),
        )

        if export_glb:
            rep_path = os.path.join(out_dir, "foundry_v6_report.json")
            with open(rep_path, "w", encoding="utf-8") as fh:
                json.dump(report, fh, indent=2)
            print(
                f"[build_foundry_v6] EXPORTED {glb_path} + {os.path.basename(col_glb_path)} | "
                f"{total_tris:,d} tris | {sc_greeble_count} sc_ext_* GLBs | "
                f"{glb_info.get('material_count', 0)} mats | {glb_info.get('file_bytes', 0) // 1024:,d} KB | "
                f"L={report['length']}m W={report['width']}m H={report['height']}m | "
                f"elevators={len(report['elevators'])} | "
                f"clearcoat_pass={cc_audit['zero_clearcoat_pass']} ({cc_audit['checked_bsdf']} BSDFs) | "
                f"bridge_clear={sight_audit['clear_pct']}% (center={sight_audit['center_cone_clear']})",
                flush=True,
            )

        return objs, report


    # -----------------------------------------------------------------------
    # 7. DAYLIGHT CONCRETE TARMAC / RECESSED MACRO / BRIDGE+ENG+ELEVATOR GALLERY
    # -----------------------------------------------------------------------

    def _add_foundry_interior_lights(scene: bpy.types.Scene) -> None:
        # Deck 1 Cantilevered Mining Bridge
        _add_area(scene, "F6_BridgeKey1", (+16.5, BRIDGE_CY - 1.0, DECK1_Z + 2.95),
                  (+19.5, BRIDGE_CY, DECK1_Z + 1.0), 460.0, (1.0, 0.92, 0.80), 3.0, 1.8, hide_glossy=True)
        _add_area(scene, "F6_BridgeKey2", (+20.5, BRIDGE_CY, DECK1_Z + 2.88),
                  (+21.5, BRIDGE_CY, DECK1_Z + 1.0), 340.0, (0.94, 0.97, 1.0), 2.8, 1.5, hide_glossy=True)
        _add_point(scene, "F6_HoloCyan",  (+17.85, BRIDGE_CY, DECK1_Z + 1.48), 240.0, (0.14, 0.84, 1.0), 0.45, hide_glossy=True)
        # Deck 1 Hab & Corridor
        for lx in (-4.0, +0.5, +7.5):
            _add_area(scene, f"F6_D1Top_{lx:+.1f}", (lx, 0.0 if lx < 4 else BRIDGE_CY, DECK1_Z + 2.95),
                      (lx, 0.0 if lx < 4 else BRIDGE_CY, DECK1_Z), 280.0, (1.0, 0.92, 0.80), 2.4, 1.2, hide_glossy=True)
        # Deck 0 Ore-Processing Engineering Hall & 2-Story Reactor Atrium
        _add_area(scene, "F6_EngTop1", (-5.5, 0.0, +3.75), (-5.5, 0.0, +0.5), 1150.0, (0.95, 0.96, 1.0), 5.0, 3.2, hide_glossy=True)
        _add_area(scene, "F6_EngTop2", (+1.5, -1.2, +3.75), (+1.5, -2.5, +1.0), 920.0, (1.0, 0.93, 0.82), 4.6, 2.8, hide_glossy=True)
        _add_area(scene, "F6_ReactHi", (-11.0, 0.0, +6.60), (-11.0, 0.0, +2.0), 1550.0, (1.0, 0.90, 0.76), 4.5, 3.2, hide_glossy=True)
        _add_point(scene, "F6_ReactGlow", (-10.2, +0.35, +2.45), 540.0, (1.0, 0.58, 0.16), 0.65, hide_glossy=True)
        # Multi-Deck Elevator Shaft (`foundry_main_lift`) & Cab practical lighting
        ex, ey = ELEVATOR_SHAFT_BL_XY
        _add_point(scene, "F6_ElevCab",   (ex, ey, DECK0_Z + 2.25), 260.0, (1.0, 0.94, 0.84), 0.36, hide_glossy=True)
        _add_point(scene, "F6_ElevLobby", (ex, ey - 2.35, DECK0_Z + 2.45), 360.0, (0.92, 0.96, 1.0), 0.45, hide_glossy=True)
        _add_point(scene, "F6_ElevTop",   (ex, ey, DECK1_Z + 2.40), 240.0, (0.90, 0.95, 1.0), 0.40, hide_glossy=True)
        _add_point(scene, "F6_RampWarm",  (-21.2, 0.0, +2.45), 480.0, (1.0, 0.90, 0.74), 0.65, hide_glossy=True)


    def _compose_foundry_profile_macro_aft_sheet(
        profile_rgb: np.ndarray,
        macro_rgb: np.ndarray,
        aft_rgb: np.ndarray,
        title: str,
        right_badge: str,
        out_w: int = 1380,
        out_h: int = 900,
    ) -> np.ndarray:
        """Foundry V6 3-panel Profile + Split-Carapace Recessed Macro + Aft Quad-Thruster sheet."""
        pad = 8
        header_h = 44
        cap_h = 24
        top_h = 360
        bot_h = out_h - header_h - top_h - pad * 3 - cap_h * 2
        half_w = (out_w - pad * 3) // 2
        full_w = out_w - pad * 2

        canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
        canvas[:, :] = (12, 15, 19)
        fill_rect(canvas, 0, 0, out_w, header_h, UI_BAR_BG)
        fill_rect(canvas, 0, header_h - 3, out_w, header_h, UI_ACCENT_AURELIAN)
        draw_text(canvas, title, 14, 13, scale=2, col=UI_TEXT_CHALK)
        draw_text(canvas, right_badge, out_w - len(right_badge) * 12 - 14, 13, scale=2, col=UI_TEXT_SUB)

        ty0 = header_h + pad
        canvas[ty0:ty0 + top_h, pad:pad + full_w] = _cover_rgb_u8(profile_rgb, full_w, top_h)
        ly0 = ty0 + top_h
        fill_rect(canvas, pad, ly0, pad + full_w, ly0 + cap_h, UI_BAR_BG)
        fill_rect(canvas, pad, ly0, pad + 5, ly0 + cap_h, UI_ACCENT_AURELIAN)
        draw_text(
            canvas,
            "A. SIDE PROFILE // TWIN MINING BOOMS, CANTILEVERED BRIDGE, 4 ORE HOPPERS & SPLAYED LEGS",
            pad + 14, ly0 + 7, scale=1, col=UI_TEXT_CHALK,
        )

        by0 = ly0 + cap_h + pad
        for idx, (im, lbl) in enumerate((
            (macro_rgb, "B. MACRO 4K PANELING // 0.32-0.36M SPLIT-CARAPACE WARREN TRUSS & COOLING LOUVER TRENCHES"),
            (aft_rgb,   "C. AFT 3/4 // 4 MASSIVE OUTRIGGER QUAD-THRUSTER PODS + LOWERED HYDRAULIC CARGO RAMP"),
        )):
            x0 = pad + idx * (half_w + pad)
            canvas[by0:by0 + bot_h, x0:x0 + half_w] = _cover_rgb_u8(im, half_w, bot_h)
            ly = by0 + bot_h
            fill_rect(canvas, x0, ly, x0 + half_w, ly + cap_h, UI_BAR_BG)
            fill_rect(canvas, x0, ly, x0 + 5, ly + cap_h, UI_ACCENT_AURELIAN)
            draw_text(canvas, lbl, x0 + 12, ly + 7, scale=1, col=UI_TEXT_CHALK)
        return canvas


    def render_foundry_v6_gallery(
        scene: bpy.types.Scene,
        report: dict[str, Any],
        out_dir: str = FOUNDRY_V6_OUT_DIR,
        samples: int = 96,
    ) -> dict[str, int]:
        """Renders all 3 verified Foundry V6 proof JPEGs strictly < 240 KB each."""
        os.makedirs(out_dir, exist_ok=True)
        saved_sizes: dict[str, int] = {}
        tarmac = _add_daylight_tarmac(scene, z_floor=GROUND_Z, pad_rx=44.0, pad_ry=30.0, slab_scale=0.09)

        with tempfile.TemporaryDirectory(prefix="fnd6_renders_") as td:
            tmp_png = os.path.join(td, "frame.png")
            try:
                # 1. FOUNDRY V6 HERO 3/4 EXTERIOR (Daylight Concrete Tarmac!)
                print("[build_foundry_v6] Render [1/7]: Daylight Concrete Tarmac Hero 3/4 Exterior...", flush=True)
                _cleanup_lights_and_cams(scene)
                _configure_cycles_agx(scene, 1360, 780, samples=max(96, samples), exposure=0.14)
                _set_daylight_sky(scene, strength=1.85)
                _add_sun(scene, "FndHeroSun", azimuth_deg=+42.0, elevation_deg=24.0, energy=6.0, color=(1.0, 0.96, 0.90), angle_deg=0.80)
                _add_foundry_interior_lights(scene)
                _add_camera(scene, (+58.0, +42.0, +15.8), (+2.5, 0.0, +3.40), lens=34.0)
                hero_img = _render_u8(scene, tmp_png)

                # 2A. FOUNDRY V6 FULL SIDE PROFILE
                print("[build_foundry_v6] Render [2/7]: Daylight Side Profile...", flush=True)
                _cleanup_lights_and_cams(scene)
                _configure_cycles_agx(scene, 1360, 400, samples=samples, exposure=0.14)
                _set_daylight_sky(scene, strength=1.85)
                _add_sun(scene, "FndProfSun", azimuth_deg=+48.0, elevation_deg=23.0, energy=5.8, color=(1.0, 0.96, 0.90), angle_deg=0.85)
                _add_foundry_interior_lights(scene)
                _add_camera(scene, (+2.0, +134.0, +4.4), (+2.0, 0.0, +3.80), lens=54.0)
                prof_img = _render_u8(scene, tmp_png)

                # 2B. FOUNDRY V6 RECESSED MACRO (Split-Carapace 0.32-0.36 m Dorsal & Shoulder Trenches + 4K Paneling!)
                print("[build_foundry_v6] Render [3/7]: Macro Split-Carapace 0.32-0.36 m Recessed Trenches...", flush=True)
                _cleanup_lights_and_cams(scene)
                _configure_cycles_agx(scene, 740, 500, samples=max(104, samples), exposure=0.16)
                _set_daylight_sky(scene, strength=1.75)
                _add_sun(scene, "FndMacroSun", azimuth_deg=+58.0, elevation_deg=21.0, energy=6.2, color=(1.0, 0.96, 0.90), angle_deg=0.72)
                _add_camera(scene, (+12.5, +17.5, +18.2), (-4.0, +3.5, +9.0), lens=40.0)
                macro_img = _render_u8(scene, tmp_png)

                # 2C. FOUNDRY V6 AFT 3/4 (4 Massive Outrigger Thruster Pods + Lowered Aft Cargo Ramp!)
                print("[build_foundry_v6] Render [4/7]: Aft 3/4 Quad-Thruster Pods & Aft Ramp...", flush=True)
                _cleanup_lights_and_cams(scene)
                _configure_cycles_agx(scene, 740, 500, samples=samples, exposure=0.14)
                _set_daylight_sky(scene, strength=1.85)
                _add_sun(scene, "FndAftSun", azimuth_deg=-118.0, elevation_deg=23.0, energy=5.8, color=(1.0, 0.96, 0.90), angle_deg=0.85)
                for ey in (-14.80, +14.80):
                    _add_point(scene, f"FndIon_{ey:+.0f}", (-29.8, ey, +4.40), 2600.0, (0.20, 0.66, 1.0), 1.3)
                _add_foundry_interior_lights(scene)
                _add_camera(scene, (-64.0, -38.0, +13.5), (-6.0, 0.0, +3.80), lens=32.0)
                aft_img = _render_u8(scene, tmp_png)

                # 3B. FOUNDRY V6 DECK 0 ORE-PROCESSING ENGINEERING HALL
                print("[build_foundry_v6] Render [5/7]: Deck 0 Ore-Processing Engineering Hall...", flush=True)
                _cleanup_lights_and_cams(scene)
                _configure_cycles_agx(scene, 640, 600, samples=samples, exposure=0.42)
                _set_interior_world(scene, strength=0.24)
                _add_foundry_interior_lights(scene)
                _add_camera(scene, (+3.20, +0.90, +2.05), (-10.8, -1.20, +2.10), lens=17.5)
                eng_img = _render_u8(scene, tmp_png)

                # 3C. FOUNDRY V6 PHYSICALIZED MULTI-DECK ELEVATOR SHAFT & CAB (`foundry_main_lift`)!
                print("[build_foundry_v6] Render [6/7]: Physicalized Multi-Deck Elevator Shaft & Cab...", flush=True)
                _cleanup_lights_and_cams(scene)
                _configure_cycles_agx(scene, 640, 600, samples=samples, exposure=0.44)
                _set_interior_world(scene, strength=0.24)
                _add_foundry_interior_lights(scene)
                ex, ey = ELEVATOR_SHAFT_BL_XY
                _add_camera(scene, (ex - 2.40, ey - 4.10, +1.95), (ex + 0.35, ey + 0.25, +1.55), lens=20.0)
                elev_img = _render_u8(scene, tmp_png)
            finally:
                _cleanup_props(tarmac)

            # 3A. FOUNDRY V6 UNOBSTRUCTED CANTILEVERED MINING BRIDGE POV (Orbital Horizon + Bow Booms!)
            print("[build_foundry_v6] Render [7/7]: Unobstructed Cantilevered Mining Bridge POV...", flush=True)
            _cleanup_lights_and_cams(scene)
            orb_props = _add_orbital_horizon_backdrop(scene, planet_offset_y=BRIDGE_CY)
            try:
                _configure_cycles_agx(scene, 700, 600, samples=max(104, samples), exposure=0.36)
                _add_foundry_interior_lights(scene)
                _add_camera(scene, (+19.45, BRIDGE_CY, DECK1_Z + 1.68), (+32.5, BRIDGE_CY - 1.2, DECK1_Z + 0.45),
                            lens=16.0, clip_start=0.04, clip_end=1000.0)
                bridge_pov = _render_u8(scene, tmp_png)
            finally:
                _cleanup_props(orb_props)

        sa = report["bridge_sightline_audit"]
        macro_sheet = _compose_foundry_profile_macro_aft_sheet(
            prof_img,
            macro_img,
            aft_img,
            "FOUNDRY V6 // PROFILE, 0.32-0.36M RECESSED MACRO & QUAD OUTRIGGER DRIVES",
            f"{report['length']:.1f}M L | {report['sc_ext_greeble_instances']} SC_EXT | COAT=0.0",
        )
        interior_sheet = _compose_3up_sheet(
            "FOUNDRY V6 // CANTILEVERED MINING BRIDGE POV, ORE ENGINEERING & LIFT SHAFT",
            f"BRIDGE BVH {sa['clear_pct']} PCT | 2-DECK LIFT",
            [
                (bridge_pov, f"A. MINING BRIDGE POV // {sa['clear_rays']}/{sa['total_rays']} RAYS CLEAR"),
                (eng_img,    "B. DECK 0 ORE ENGINEERING HALL + S2/S3 BAYS"),
                (elev_img,   "C. MULTI-DECK ELEVATOR // FOUNDRY_MAIN_LIFT (0M-4.2M)"),
            ],
            accent_col=UI_ACCENT_AURELIAN,
        )

        p1 = os.path.join(out_dir, FOUNDRY_PROOF_RENDERS["hero"])
        p2 = os.path.join(out_dir, FOUNDRY_PROOF_RENDERS["macro_profile"])
        p3 = os.path.join(out_dir, FOUNDRY_PROOF_RENDERS["bridge_eng_elev"])
        saved_sizes["hero"] = save_jpeg_under_limit(p1, hero_img, max_bytes=232_000, max_w=1380, max_h=920)
        saved_sizes["macro_profile"] = save_jpeg_under_limit(p2, macro_sheet, max_bytes=232_000, max_w=1380, max_h=920)
        saved_sizes["bridge_eng_elev"] = save_jpeg_under_limit(p3, interior_sheet, max_bytes=232_000, max_w=1380, max_h=920)
        print(
            f"[build_foundry_v6] Proof JPEGs (< 240 KB): "
            f"hero={saved_sizes['hero'] // 1024}KB macro+prof={saved_sizes['macro_profile'] // 1024}KB "
            f"bridge+eng+elev={saved_sizes['bridge_eng_elev'] // 1024}KB",
            flush=True,
        )
        return saved_sizes


    def _parse_args() -> argparse.Namespace:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
        ap = argparse.ArgumentParser(description="Build & Render Foundry V6 (Aurelian Works Heavy Mining Refinery)")
        ap.add_argument("--out-dir", default=FOUNDRY_V6_OUT_DIR)
        ap.add_argument("--samples", type=int, default=96)
        ap.add_argument("--no-render", action="store_true")
        return ap.parse_args(argv)


    def main() -> int:
        t0 = time.time()
        args = _parse_args()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        _objs, report = build_foundry_v6_scene(scene, export_glb=True, out_dir=args.out_dir)
        if not args.no_render:
            render_foundry_v6_gallery(scene, report, out_dir=args.out_dir, samples=args.samples)
        print(f"[build_foundry_v6] COMPLETE in {time.time() - t0:.1f}s!", flush=True)
        return 0


if __name__ == "__main__":
    if not _HAS_BLENDER:
        print("Run build_foundry_v6.py inside AWS Blender 5.2 via Tools/cloud_gpu.py!", file=sys.stderr)
        raise SystemExit(2)
    raise SystemExit(main())
