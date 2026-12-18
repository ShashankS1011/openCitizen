#!/usr/bin/env python3
"""Assembles ALL 4 Complete True-360° Zero-G Orbital V5 Stations directly from modular GLB
components (V5 kit + approved reusable true-orbital V4 parts on the hybrid variant, strictly
excluding all 3 flat-bottomed ground-base V4 modules), exports assembled station previews,
and renders dramatic multi-angle Cycles space hero shots (with glowing planetary limb & starfield)!

Stations assembled:
  1. `everus_crescent_highport`       — Reference Image 1 match (270° C-ring + dorsal twin blades + ventral lower ring/8-sphere tank keel + prow hangar + 4 outrigger arms)
  2. `tressler_ring_freightport`      — Reference Image 2 match (360° full ring + 5 rim thruster nacelles + 184m copper/ochre cargo rack boom + twin flanking arms + forked H-dock crown)
  3. `baijini_twin_dock_spire`        — Reference Image 3 match (270° C-ring + ventral twin monolithic blades + twin parallel armored hangar/cargo dock wings + 3 outrigger arms)
  4. `kharis_orbital_refinery_hybrid` — Alternate hybrid combining V5 ring/hub/tank-keel + approved reusable true-orbital V4 parts (`orb4_armored_observatory_dome_48m`, `orb4_foldout_thermal_radiator_wing_120m`, `orb4_ore_capture_tether_claw_64m`, `orb4_docking_collar_airlock_16m`)
"""

from __future__ import annotations

import json
import math
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
import numpy as np
from mathutils import Euler, Vector

HERE = Path(__file__).resolve().parent
LOC_KIT = HERE / "loc_kit"
PROJECT = HERE.parents[1]
for p in (str(HERE), str(LOC_KIT)):
    if p not in sys.path:
        sys.path.insert(0, p)

import orbital_v4_specialty_kit as orb4  # noqa: E402
import orbital_v5_kit as orb5  # noqa: E402
import tier3_qa_gate as qa  # noqa: E402

ORB5_DIR = PROJECT / "SourceAssets" / "generated" / "loc_kit" / "orbital_v5_kit"
ORB4_DIR = PROJECT / "SourceAssets" / "generated" / "loc_kit" / "orbital_v4_specialty_kit"
OUT_STATIONS_DIR = PROJECT / "SourceAssets" / "generated" / "orbital_v5_stations"
OUT_RENDERS_DIR = PROJECT / "SourceAssets" / "generated" / "tier3_sheets"

# STRICTLY EXCLUDED flat-bottomed ground-base V4 modules (NEVER permitted on orbital stations!)
FORBIDDEN_GROUNDBASE_IDS: frozenset[str] = frozenset({
    "orb4_intermodal_container_gantry_60m",
    "orb4_pressurized_galleria_concourse_48m",
    "orb4_capital_hangar_bay_64m",
})


def _polar_xy(radius: float, deg: float, z: float = 0.0) -> tuple[float, float, float]:
    a = math.radians(deg)
    return (round(math.cos(a) * radius, 3), round(math.sin(a) * radius, 3), round(z, 3))


def get_station_assemblies() -> dict[str, dict[str, Any]]:
    """Returns exact modular placement recipes for all 4 complete V5 orbital stations.
    Each part tuple: (kit_key, mesh_id, pos_xyz, rot_deg_xyz, scale, role_tag)
    """
    # 1. EVERUS CRESCENT HIGHPORT (Reference Image 1 Hero Match!)
    everus_parts: list[dict[str, Any]] = [
        {"kit": "orb5", "id": "orb5_central_axle_hub_core", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "scale": 1.0, "tag": "central_hub"},
        # 270° Open-Crescent C-Ring (open mouth centered at +X, -45°..+45°)
        {"kit": "orb5", "id": "orb5_ring_arc_heavy_90deg", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 90.0],  "scale": 1.0, "tag": "c_ring_north"},
        {"kit": "orb5", "id": "orb5_ring_arc_heavy_90deg", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 180.0], "scale": 1.0, "tag": "c_ring_west"},
        {"kit": "orb5", "id": "orb5_ring_arc_heavy_90deg", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 270.0], "scale": 1.0, "tag": "c_ring_south"},
        # C-Ring Endcaps sealing the two open crescent mouths cleanly
        {"kit": "orb5", "id": "orb5_ring_endcap_bulkhead", "pos": [0.0, 0.0, 0.0], "rot": [180.0, 0.0, 45.0],  "scale": 1.0, "tag": "endcap_north"},
        {"kit": "orb5", "id": "orb5_ring_endcap_bulkhead", "pos": [0.0, 0.0, 0.0], "rot": [0.0,   0.0, 315.0], "scale": 1.0, "tag": "endcap_south"},
        # 3 Radial Spokes connecting central hub (R=23m) flush into inner ring wall (R=73m)
        {"kit": "orb5", "id": "orb5_radial_spoke_truss_72m", "pos": list(_polar_xy(23.0, 90.0)),  "rot": [0.0, 0.0, 90.0],  "scale": 1.0, "tag": "spoke_north"},
        {"kit": "orb5", "id": "orb5_radial_spoke_truss_72m", "pos": list(_polar_xy(23.0, 180.0)), "rot": [0.0, 0.0, 180.0], "scale": 1.0, "tag": "spoke_west"},
        {"kit": "orb5", "id": "orb5_radial_spoke_truss_72m", "pos": list(_polar_xy(23.0, 270.0)), "rot": [0.0, 0.0, 270.0], "scale": 1.0, "tag": "spoke_south"},
        # Iconic Dorsal Twin Monolithic Blade Pylons (+Z)
        {"kit": "orb5", "id": "orb5_twin_blade_spire_180m", "pos": [0.0, 0.0, 33.0], "rot": [0.0, 0.0, 15.0], "scale": 1.0, "tag": "dorsal_twin_blades"},
        # Iconic Ventral Keel + Lower Centrifuge Ring + 8 Spherical Cryo Tanks + Needle (-Z)
        {"kit": "orb5", "id": "orb5_ventral_keel_tank_spire_210m", "pos": [0.0, 0.0, -33.0], "rot": [0.0, 0.0, 0.0], "scale": 1.0, "tag": "ventral_tank_keel"},
        # Sculpted Hangar Prow Wing jutting cleanly out through the open C-ring mouth (+X) with crisp clearance
        {"kit": "orb5", "id": "orb5_radial_spoke_truss_72m", "pos": [23.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "scale": 1.0, "tag": "prow_spine_bridge"},
        {"kit": "orb5", "id": "orb5_parallel_hangar_dock_wings_130m", "pos": [71.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "scale": 0.90, "tag": "hangar_prow"},
        # 4 Dramatic Needle-Thin Radial Outrigger Arms radiating from the outer ring rim
        {"kit": "orb5", "id": "orb5_outrigger_dock_arm_120m", "pos": list(_polar_xy(114.5, 62.0)),  "rot": [0.0, 0.0, 62.0],  "scale": 1.05, "tag": "outrigger_ne"},
        {"kit": "orb5", "id": "orb5_outrigger_dock_arm_120m", "pos": list(_polar_xy(114.5, 142.0)), "rot": [0.0, 0.0, 142.0], "scale": 1.15, "tag": "outrigger_nw"},
        {"kit": "orb5", "id": "orb5_outrigger_dock_arm_120m", "pos": list(_polar_xy(114.5, 222.0)), "rot": [0.0, 0.0, 222.0], "scale": 0.95, "tag": "outrigger_sw"},
        {"kit": "orb5", "id": "orb5_outrigger_dock_arm_120m", "pos": list(_polar_xy(114.5, 300.0)), "rot": [0.0, 0.0, 300.0], "scale": 1.08, "tag": "outrigger_se"},
    ]

    # 2. TRESSLER RING FREIGHTPORT (Reference Image 2 Hero Match!)
    tressler_parts: list[dict[str, Any]] = [
        # Complete 360° Wide Armored Orbital Ring with wide open central void!
        {"kit": "orb5", "id": "orb5_ring_arc_heavy_90deg", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0],   "scale": 1.0, "tag": "ring_e"},
        {"kit": "orb5", "id": "orb5_ring_arc_heavy_90deg", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 90.0],  "scale": 1.0, "tag": "ring_n"},
        {"kit": "orb5", "id": "orb5_ring_arc_heavy_90deg", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 180.0], "scale": 1.0, "tag": "ring_w"},
        {"kit": "orb5", "id": "orb5_ring_arc_heavy_90deg", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 270.0], "scale": 1.0, "tag": "ring_s"},
        # 5 Protruding Outer-Rim Thruster/Docking Nacelle Pods arrayed in an arc fan!
        {"kit": "orb5", "id": "orb5_ring_thruster_nacelle_pod", "pos": list(_polar_xy(114.0, 146.0)), "rot": [0.0, 0.0, 146.0], "scale": 1.0, "tag": "nacelle_1"},
        {"kit": "orb5", "id": "orb5_ring_thruster_nacelle_pod", "pos": list(_polar_xy(114.0, 163.0)), "rot": [0.0, 0.0, 163.0], "scale": 1.0, "tag": "nacelle_2"},
        {"kit": "orb5", "id": "orb5_ring_thruster_nacelle_pod", "pos": list(_polar_xy(114.0, 180.0)), "rot": [0.0, 0.0, 180.0], "scale": 1.0, "tag": "nacelle_3"},
        {"kit": "orb5", "id": "orb5_ring_thruster_nacelle_pod", "pos": list(_polar_xy(114.0, 197.0)), "rot": [0.0, 0.0, 197.0], "scale": 1.0, "tag": "nacelle_4"},
        {"kit": "orb5", "id": "orb5_ring_thruster_nacelle_pod", "pos": list(_polar_xy(114.0, 214.0)), "rot": [0.0, 0.0, 214.0], "scale": 1.0, "tag": "nacelle_5"},
        # Long Cantilevered Axial Cargo/Solar Rack Boom projecting far along +X
        {"kit": "orb5", "id": "orb5_axial_cargo_rack_boom_180m", "pos": [114.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "scale": 1.25, "tag": "cargo_rack_boom"},
        # Twin Shorter Flanking Outrigger Stabilizer Arms at boom root
        {"kit": "orb5", "id": "orb5_outrigger_dock_arm_120m", "pos": list(_polar_xy(114.0, 20.0)),  "rot": [0.0, 0.0, 18.0],  "scale": 0.72, "tag": "flank_arm_n"},
        {"kit": "orb5", "id": "orb5_outrigger_dock_arm_120m", "pos": list(_polar_xy(114.0, 340.0)), "rot": [0.0, 0.0, 342.0], "scale": 0.72, "tag": "flank_arm_s"},
        # Distal Forked Capital Hangar/Docking Crown mounted flush at tip of boom (114 + 184*1.25 = 344m)
        {"kit": "orb5", "id": "orb5_parallel_hangar_dock_wings_130m", "pos": [341.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "scale": 0.88, "tag": "distal_dock_crown"},
    ]

    # 3. BAIJINI TWIN-DOCK SPIRE (Reference Image 3 Hero Match!)
    baijini_parts: list[dict[str, Any]] = [
        {"kit": "orb5", "id": "orb5_central_axle_hub_core", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "scale": 1.0, "tag": "central_hub"},
        {"kit": "orb5", "id": "orb5_ring_arc_heavy_90deg", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 90.0],  "scale": 1.0, "tag": "c_ring_north"},
        {"kit": "orb5", "id": "orb5_ring_arc_heavy_90deg", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 180.0], "scale": 1.0, "tag": "c_ring_west"},
        {"kit": "orb5", "id": "orb5_ring_arc_heavy_90deg", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 270.0], "scale": 1.0, "tag": "c_ring_south"},
        {"kit": "orb5", "id": "orb5_ring_endcap_bulkhead", "pos": [0.0, 0.0, 0.0], "rot": [180.0, 0.0, 45.0],  "scale": 1.0, "tag": "endcap_north"},
        {"kit": "orb5", "id": "orb5_ring_endcap_bulkhead", "pos": [0.0, 0.0, 0.0], "rot": [0.0,   0.0, 315.0], "scale": 1.0, "tag": "endcap_south"},
        {"kit": "orb5", "id": "orb5_radial_spoke_truss_72m", "pos": list(_polar_xy(23.0, 90.0)),  "rot": [0.0, 0.0, 90.0],  "scale": 1.0, "tag": "spoke_north"},
        {"kit": "orb5", "id": "orb5_radial_spoke_truss_72m", "pos": list(_polar_xy(23.0, 180.0)), "rot": [0.0, 0.0, 180.0], "scale": 1.0, "tag": "spoke_west"},
        {"kit": "orb5", "id": "orb5_radial_spoke_truss_72m", "pos": list(_polar_xy(23.0, 270.0)), "rot": [0.0, 0.0, 270.0], "scale": 1.0, "tag": "spoke_south"},
        # Twin Monolithic Blade Pylons projecting dramatically VENTRALLY (-Z, exact Image 3 hero silhouette!)
        {"kit": "orb5", "id": "orb5_twin_blade_spire_180m", "pos": [0.0, 0.0, -33.0], "rot": [180.0, 0.0, 0.0], "scale": 1.08, "tag": "ventral_twin_blades"},
        # Secondary Dorsal Telemetry & Lower-Ring Spire (+Z, flipped!)
        {"kit": "orb5", "id": "orb5_ventral_keel_tank_spire_210m", "pos": [0.0, 0.0, 33.0], "rot": [180.0, 0.0, 0.0], "scale": 0.68, "tag": "dorsal_tank_keel"},
        # Long Axial Spine + Twin Massive Parallel Armored Hangar/Cargo Dock Wings off the open crescent axis
        {"kit": "orb5", "id": "orb5_radial_spoke_truss_72m", "pos": [23.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "scale": 1.35, "tag": "dock_spine_bridge"},
        {"kit": "orb5", "id": "orb5_parallel_hangar_dock_wings_130m", "pos": [88.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "scale": 1.15, "tag": "twin_parallel_docks"},
        # 3 Long Radial Outrigger Arms radiating from the C-ring outer rim
        {"kit": "orb5", "id": "orb5_outrigger_dock_arm_120m", "pos": list(_polar_xy(114.5, 85.0)),  "rot": [0.0, 0.0, 85.0],  "scale": 1.05, "tag": "outrigger_n"},
        {"kit": "orb5", "id": "orb5_outrigger_dock_arm_120m", "pos": list(_polar_xy(114.5, 185.0)), "rot": [0.0, 0.0, 185.0], "scale": 1.12, "tag": "outrigger_w"},
        {"kit": "orb5", "id": "orb5_outrigger_dock_arm_120m", "pos": list(_polar_xy(114.5, 275.0)), "rot": [0.0, 0.0, 275.0], "scale": 1.00, "tag": "outrigger_s"},
    ]

    # 4. KHARIS ORBITAL REFINERY HYBRID (Reuses Approved True-Orbital V4 Parts + V5 Core — ZERO Flat-Bottomed Pieces!)
    kharis_parts: list[dict[str, Any]] = [
        {"kit": "orb5", "id": "orb5_central_axle_hub_core", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "scale": 1.0, "tag": "central_hub"},
        # Twin opposing 90° Armored Ring Arcs (Split-Crescent Industrial Wing Layout)
        {"kit": "orb5", "id": "orb5_ring_arc_heavy_90deg", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 90.0],  "scale": 1.0, "tag": "arc_north"},
        {"kit": "orb5", "id": "orb5_ring_arc_heavy_90deg", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 270.0], "scale": 1.0, "tag": "arc_south"},
        {"kit": "orb5", "id": "orb5_ring_endcap_bulkhead", "pos": [0.0, 0.0, 0.0], "rot": [180.0, 0.0, 45.0],  "scale": 1.0, "tag": "cap_ne"},
        {"kit": "orb5", "id": "orb5_ring_endcap_bulkhead", "pos": [0.0, 0.0, 0.0], "rot": [0.0,   0.0, 135.0], "scale": 1.0, "tag": "cap_nw"},
        {"kit": "orb5", "id": "orb5_ring_endcap_bulkhead", "pos": [0.0, 0.0, 0.0], "rot": [180.0, 0.0, 225.0], "scale": 1.0, "tag": "cap_sw"},
        {"kit": "orb5", "id": "orb5_ring_endcap_bulkhead", "pos": [0.0, 0.0, 0.0], "rot": [0.0,   0.0, 315.0], "scale": 1.0, "tag": "cap_se"},
        {"kit": "orb5", "id": "orb5_radial_spoke_truss_72m", "pos": list(_polar_xy(23.0, 90.0)),  "rot": [0.0, 0.0, 90.0],  "scale": 1.0, "tag": "spoke_n"},
        {"kit": "orb5", "id": "orb5_radial_spoke_truss_72m", "pos": list(_polar_xy(23.0, 270.0)), "rot": [0.0, 0.0, 270.0], "scale": 1.0, "tag": "spoke_s"},
        # Ventral Cryo Tank Keel Spire
        {"kit": "orb5", "id": "orb5_ventral_keel_tank_spire_210m", "pos": [0.0, 0.0, -33.0], "rot": [0.0, 0.0, 0.0], "scale": 1.0, "tag": "ventral_tank_keel"},
        # Axial Cargo Rack Boom along +X + Parallel Hangar Dock Wings along -X
        {"kit": "orb5", "id": "orb5_axial_cargo_rack_boom_180m", "pos": [23.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "scale": 1.0, "tag": "refinery_cargo_boom"},
        {"kit": "orb5", "id": "orb5_parallel_hangar_dock_wings_130m", "pos": [-23.0, 0.0, 0.0], "rot": [0.0, 0.0, 180.0], "scale": 0.95, "tag": "refinery_hangar_wings"},
        # APPROVED REUSABLE TRUE-ORBITAL V4 ASSETS (dorsal observatory dome + thermal radiator wings + ore capture claws + docking collars!)
        {"kit": "orb4", "id": "orb4_armored_observatory_dome_48m",       "pos": [0.0, 0.0, 33.0],     "rot": [0.0, 0.0, 0.0],   "scale": 0.78, "tag": "v4_observatory_crown"},
        {"kit": "orb4", "id": "orb4_foldout_thermal_radiator_wing_120m", "pos": [0.0, 152.0, -5.0],   "rot": [0.0, 0.0, 90.0],  "scale": 0.95, "tag": "v4_radiator_north"},
        {"kit": "orb4", "id": "orb4_foldout_thermal_radiator_wing_120m", "pos": [0.0, -152.0, -5.0],  "rot": [0.0, 0.0, 270.0], "scale": 0.95, "tag": "v4_radiator_south"},
        {"kit": "orb4", "id": "orb4_ore_capture_tether_claw_64m",        "pos": [204.0, 0.0, -14.0],  "rot": [0.0, 0.0, -90.0], "scale": 1.0,  "tag": "v4_ore_claw_east"},
        {"kit": "orb4", "id": "orb4_docking_collar_airlock_16m",         "pos": [14.0, 118.0, -7.0],  "rot": [0.0, 0.0, 0.0],   "scale": 1.0,  "tag": "v4_airlock_n"},
        {"kit": "orb4", "id": "orb4_docking_collar_airlock_16m",         "pos": [-14.0, -118.0, -7.0],"rot": [0.0, 0.0, 180.0], "scale": 1.0,  "tag": "v4_airlock_s"},
    ]

    stations = {
        "everus_crescent_highport": {
            "title": "Everus Crescent Highport (Ref 1 Match)",
            "station_class": "trade_transit",
            "planet_color_top": (0.72, 0.50, 0.30),   # Warm Hurston/Arden desert-gold surface
            "planet_color_horizon": (0.98, 0.80, 0.52),
            "hero_cam": {"az": -38.0, "el": 16.0, "dist_mult": 1.72, "lens": 34.0},
            "alt_cam":  {"az": 144.0, "el": -22.0, "dist_mult": 1.76, "lens": 34.0},
            "parts": everus_parts,
        },
        "tressler_ring_freightport": {
            "title": "Tressler Ring Freightport (Ref 2 Match)",
            "station_class": "orbital_cargo",
            "planet_color_top": (0.18, 0.36, 0.68),   # Crisp deep-blue ocean + cloud planet
            "planet_color_horizon": (0.62, 0.82, 1.00),
            "hero_cam": {"az": -122.0, "el": 28.0, "dist_mult": 1.66, "lens": 34.0},
            "alt_cam":  {"az": 48.0,  "el": -24.0, "dist_mult": 1.68, "lens": 34.0},
            "parts": tressler_parts,
        },
        "baijini_twin_dock_spire": {
            "title": "Baijini Twin-Dock Spire (Ref 3 Match)",
            "station_class": "trade_transit",
            "planet_color_top": (0.34, 0.24, 0.28),   # Dramatic twilight dusk clouds
            "planet_color_horizon": (0.98, 0.66, 0.44),
            "hero_cam": {"az": -46.0, "el": -24.0, "dist_mult": 1.68, "lens": 34.0},  # Iconic ventral/underside view!
            "alt_cam":  {"az": 50.0,  "el": 22.0,  "dist_mult": 1.70, "lens": 34.0},
            "parts": baijini_parts,
        },
        "kharis_orbital_refinery_hybrid": {
            "title": "Kharis Orbital Refinery Hybrid (V5 + Approved V4)",
            "station_class": "orbital_refinery",
            "planet_color_top": (0.52, 0.28, 0.14),   # Amber-ochre industrial belt world
            "planet_color_horizon": (0.96, 0.58, 0.26),
            "hero_cam": {"az": -36.0, "el": 20.0, "dist_mult": 1.68, "lens": 34.0},
            "alt_cam":  {"az": 134.0, "el": -20.0, "dist_mult": 1.72, "lens": 34.0},
            "parts": kharis_parts,
        },
    }

    # Hard assertion: ZERO excluded flat-bottomed ground-base modules allowed anywhere!
    for sid, sdata in stations.items():
        for p in sdata["parts"]:
            if p["id"] in FORBIDDEN_GROUNDBASE_IDS:
                raise RuntimeError(f"FORBIDDEN flat-bottomed ground-base part '{p['id']}' found in station '{sid}'!")
    return stations


def _glb_path_for(kit: str, mesh_id: str) -> Path:
    if kit == "orb5":
        return ORB5_DIR / f"{mesh_id}.glb"
    if kit == "orb4":
        return ORB4_DIR / f"{mesh_id}.glb"
    raise ValueError(f"Unknown kit '{kit}'")


def setup_cinematic_orbital_scene(
    res_w: int,
    res_h: int,
    samples: int,
    planet_top: tuple[float, float, float],
    planet_horizon: tuple[float, float, float],
) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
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

    sc.render.resolution_x = res_w
    sc.render.resolution_y = res_h
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    try:
        sc.view_settings.view_transform = "AgX"
    except Exception:
        sc.view_settings.view_transform = "Filmic"
    sc.view_settings.exposure = 0.25

    # Deep-Space Pitch Black World + Crisp Dual-Layer Pinpoint Starfield!
    world = bpy.data.worlds.new("Orb5SpaceWorld")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.0

    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor1 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor1.inputs["Scale"].default_value = 260.0
    nt.links.new(tc.outputs["Generated"], vor1.inputs["Vector"])
    sr1 = nt.nodes.new("ShaderNodeValToRGB")
    sr1.color_ramp.elements[0].position = 0.0
    sr1.color_ramp.elements[0].color = (1.0, 0.98, 0.94, 1.0)
    sr1.color_ramp.elements[1].position = 0.036
    sr1.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(vor1.outputs["Distance"], sr1.inputs["Fac"])

    vor2 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor2.inputs["Scale"].default_value = 540.0
    nt.links.new(tc.outputs["Generated"], vor2.inputs["Vector"])
    sr2 = nt.nodes.new("ShaderNodeValToRGB")
    sr2.color_ramp.elements[0].position = 0.0
    sr2.color_ramp.elements[0].color = (0.52, 0.66, 0.88, 1.0)
    sr2.color_ramp.elements[1].position = 0.044
    sr2.color_ramp.elements[1].color = (0.002, 0.003, 0.007, 1.0)
    nt.links.new(vor2.outputs["Distance"], sr2.inputs["Fac"])

    add_stars = nt.nodes.new("ShaderNodeMix")
    add_stars.data_type = "RGBA"
    add_stars.blend_type = "ADD"
    add_stars.inputs["Factor"].default_value = 1.0
    nt.links.new(sr1.outputs["Color"], add_stars.inputs["A"])
    nt.links.new(sr2.outputs["Color"], add_stars.inputs["B"])

    nt.links.new(add_stars.outputs["Result"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    sc.world = world


def _create_planet_backdrop(
    planet_top: tuple[float, float, float],
    planet_horizon: tuple[float, float, float],
) -> bpy.types.Object:
    """Creates a realistic giant 3D curved planetary sphere with detailed continents/deserts,
    swirling high-altitude cloud bands, subtle cloud relief, and a crisp Rayleigh atmospheric limb."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=64, radius=3200.0, location=(0.0, 0.0, -4000.0))
    planet = bpy.context.active_object
    planet.name = "OrbitalPlanetBackdrop"
    for p in planet.data.polygons:
        p.use_smooth = True

    mat = bpy.data.materials.new("OrbitalPlanetShader")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.90
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.12

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # 1. Domain-warped planetary terrain / ocean / desert basins (use Generated [0..1] coords for 3200m sphere!)
    warp = nt.nodes.new("ShaderNodeTexNoise")
    warp.inputs["Scale"].default_value = 3.6
    warp.inputs["Detail"].default_value = 6.0
    warp.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Generated"], warp.inputs["Vector"])

    mix_w = nt.nodes.new("ShaderNodeMix")
    mix_w.data_type = "VECTOR"
    mix_w.inputs["Factor"].default_value = 0.18
    nt.links.new(tc.outputs["Generated"], mix_w.inputs["A"])
    nt.links.new(warp.outputs["Color"], mix_w.inputs["B"])

    terrain_n = nt.nodes.new("ShaderNodeTexNoise")
    terrain_n.inputs["Scale"].default_value = 5.2
    terrain_n.inputs["Detail"].default_value = 11.0
    terrain_n.inputs["Roughness"].default_value = 0.64
    nt.links.new(mix_w.outputs["Result"], terrain_n.inputs["Vector"])

    surf_ramp = nt.nodes.new("ShaderNodeValToRGB")
    surf_ramp.color_ramp.elements[0].position = 0.30
    surf_ramp.color_ramp.elements[0].color = (planet_top[0] * 0.28, planet_top[1] * 0.30, planet_top[2] * 0.34, 1.0)
    emid = surf_ramp.color_ramp.elements.new(0.54)
    emid.color = (planet_top[0] * 0.85, planet_top[1] * 0.85, planet_top[2] * 0.85, 1.0)
    surf_ramp.color_ramp.elements[1].position = 0.78
    surf_ramp.color_ramp.elements[1].color = (
        min(1.0, planet_horizon[0] * 0.82),
        min(1.0, planet_horizon[1] * 0.78),
        min(1.0, planet_horizon[2] * 0.74),
        1.0,
    )
    nt.links.new(terrain_n.outputs["Fac"], surf_ramp.inputs["Fac"])

    # 2. Swirling atmospheric cloud bands layered over the terrain!
    cloud_map = nt.nodes.new("ShaderNodeMapping")
    cloud_map.inputs["Scale"].default_value = (1.6, 1.6, 4.8)
    nt.links.new(mix_w.outputs["Result"], cloud_map.inputs["Vector"])

    cloud_n = nt.nodes.new("ShaderNodeTexNoise")
    cloud_n.inputs["Scale"].default_value = 5.4
    cloud_n.inputs["Detail"].default_value = 10.0
    cloud_n.inputs["Roughness"].default_value = 0.58
    nt.links.new(cloud_map.outputs["Vector"], cloud_n.inputs["Vector"])

    cloud_mask = nt.nodes.new("ShaderNodeValToRGB")
    cloud_mask.color_ramp.elements[0].position = 0.48
    cloud_mask.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    cloud_mask.color_ramp.elements[1].position = 0.74
    cloud_mask.color_ramp.elements[1].color = (0.86, 0.86, 0.86, 1.0)
    nt.links.new(cloud_n.outputs["Fac"], cloud_mask.inputs["Fac"])

    cloud_mix = nt.nodes.new("ShaderNodeMix")
    cloud_mix.data_type = "RGBA"
    nt.links.new(cloud_mask.outputs["Color"], cloud_mix.inputs["Factor"])
    nt.links.new(surf_ramp.outputs["Color"], cloud_mix.inputs["A"])
    cloud_mix.inputs["B"].default_value = (
        min(1.0, 0.78 + planet_horizon[0] * 0.22),
        min(1.0, 0.78 + planet_horizon[1] * 0.20),
        min(1.0, 0.80 + planet_horizon[2] * 0.18),
        1.0,
    )

    # 3. Crisp glowing Rayleigh Fresnel atmospheric limb halo!
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    atmo_ramp = nt.nodes.new("ShaderNodeValToRGB")
    atmo_ramp.color_ramp.elements[0].position = 0.42
    atmo_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    em_atmo = atmo_ramp.color_ramp.elements.new(0.76)
    em_atmo.color = (planet_horizon[0] * 0.55, planet_horizon[1] * 0.58, planet_horizon[2] * 0.62, 1.0)
    atmo_ramp.color_ramp.elements[1].position = 0.95
    atmo_ramp.color_ramp.elements[1].color = (planet_horizon[0], planet_horizon[1], planet_horizon[2], 1.0)
    nt.links.new(lw.outputs["Facing"], atmo_ramp.inputs["Fac"])

    nt.links.new(cloud_mix.outputs["Result"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs and "Emission Strength" in bsdf.inputs:
        nt.links.new(atmo_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 1.85

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    planet.data.materials.append(mat)
    return planet


def _add_sun(name: str, direction: tuple[float, float, float], energy: float, color: tuple[float, float, float], angle_deg: float = 1.2) -> None:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(lo)
    lo.rotation_euler = Vector(direction).normalized().to_track_quat("-Z", "Y").to_euler()


def build_and_render_all_stations(samples: int = 28, cell_w: int = 860, cell_h: int = 520) -> None:
    stations = get_station_assemblies()
    OUT_STATIONS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_RENDERS_DIR.mkdir(parents=True, exist_ok=True)

    # Render an 8-panel (2 cols x 4 rows: Hero Space View + Reverse/Ventral 360° View per station!)
    n_cols, n_rows = 2, len(stations)
    header_h = 56
    panel_hdr_h = 28
    pad = 10
    sheet_w = pad + n_cols * (cell_w + pad)
    sheet_h = header_h + pad + n_rows * (panel_hdr_h + cell_h + pad)
    canvas = np.full((sheet_h, sheet_w, 3), (8, 11, 16), dtype=np.uint8)
    canvas[:header_h, :, :] = (14, 20, 30)
    qa._draw_text_np(
        canvas, 18, 18,
        "ORBITAL STATIONS V5 | 4 COMPLETE TRUE-360 ASSEMBLED STATIONS | HERO + VENTRAL/ALT SPACE VIEWS",
        color=(234, 242, 250), scale=2,
    )

    summary: dict[str, Any] = {"stations": []}

    with tempfile.TemporaryDirectory() as tmpd:
        for row_idx, (sid, sdata) in enumerate(stations.items()):
            setup_cinematic_orbital_scene(
                cell_w, cell_h, samples=samples,
                planet_top=sdata["planet_color_top"],
                planet_horizon=sdata["planet_color_horizon"],
            )

            # Build full high-craft PBR libraries for Cycles space hero rendering!
            rich_mats = {}
            rich_mats.update(orb5.build_orb5_materials())
            if any(p["kit"] == "orb4" for p in sdata["parts"]):
                rich_mats.update(orb4.build_orb4_materials())

            # Cache imported meshes by (kit, id) to instance cleanly & fast!
            mesh_cache: dict[tuple[str, str], bpy.types.Mesh] = {}
            placed_objs: list[bpy.types.Object] = []
            total_tris = 0

            for pidx, part in enumerate(sdata["parts"]):
                key = (part["kit"], part["id"])
                if key not in mesh_cache:
                    glb = _glb_path_for(part["kit"], part["id"])
                    if not glb.exists():
                        raise FileNotFoundError(f"Missing modular GLB: {glb}")
                    before = set(bpy.data.objects)
                    bpy.ops.import_scene.gltf(filepath=str(glb))
                    imported = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
                    if not imported:
                        raise RuntimeError(f"No mesh imported from {glb}")
                    mesh_data = imported[0].data
                    for mi in range(len(mesh_data.materials)):
                        m = mesh_data.materials[mi]
                        if m is not None:
                            bname = m.name.split(".")[0]
                            if bname in rich_mats:
                                mesh_data.materials[mi] = rich_mats[bname]
                    mesh_cache[key] = mesh_data
                    for o in bpy.data.objects:
                        if o not in before:
                            bpy.data.objects.remove(o, do_unlink=True)

                mesh_data = mesh_cache[key]
                obj = bpy.data.objects.new(f"{sid}_{pidx:02d}_{part['tag']}", mesh_data)
                bpy.context.scene.collection.objects.link(obj)
                obj.location = Vector(part["pos"])
                rx, ry, rz = part["rot"]
                obj.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
                sc_val = float(part["scale"])
                obj.scale = Vector((sc_val, sc_val, sc_val))
                placed_objs.append(obj)
                total_tris += sum(len(poly.vertices) - 2 for poly in mesh_data.polygons)

            bpy.context.view_layer.update()

            # Compute exact assembled station bounds
            mins = Vector((1e9, 1e9, 1e9))
            maxs = Vector((-1e9, -1e9, -1e9))
            for o in placed_objs:
                for corner in o.bound_box:
                    wc = o.matrix_world @ Vector(corner)
                    mins.x, mins.y, mins.z = min(mins.x, wc.x), min(mins.y, wc.y), min(mins.z, wc.z)
                    maxs.x, maxs.y, maxs.z = max(maxs.x, wc.x), max(maxs.y, wc.y), max(maxs.z, wc.z)
            center = (mins + maxs) * 0.5
            ext = maxs - mins
            radius = max(ext.length * 0.5, 10.0)

            # Export assembled station GLB cleanly BEFORE rebinding procedural Cycles-only CC0 shader graphs
            glb_out = OUT_STATIONS_DIR / f"{sid}_assembled.glb"
            from loc_kit.geom import export_objs_glb
            export_objs_glb(placed_objs, str(glb_out))

            # Dramatic Orbital Sun Key + Planetary Limb Albedo Bounce + Cool Deep Space Rim
            _add_sun("SolarKey", (-0.62, -0.58, -0.52), 5.8, (1.00, 0.95, 0.88), angle_deg=0.9)
            _add_sun("PlanetAlbedoBounce", (0.45, 0.50, 0.74), 1.95, sdata["planet_color_horizon"], angle_deg=24.0)
            _add_sun("SpaceRim", (0.72, -0.45, 0.52), 1.25, (0.55, 0.76, 1.00), angle_deg=14.0)

            planet_obj = _create_planet_backdrop(sdata["planet_color_top"], sdata["planet_color_horizon"])

            cd = bpy.data.cameras.new("StationCam")
            cd.clip_start = 1.0
            cd.clip_end = 30000.0
            co = bpy.data.objects.new("StationCam", cd)
            bpy.context.scene.collection.objects.link(co)
            bpy.context.scene.camera = co

            for col_idx, (cam_key, view_label) in enumerate((("hero_cam", "HERO SPACE VIEW"), ("alt_cam", "ALT / 360 VENTRAL VIEW"))):
                cam_cfg = sdata[cam_key]
                az = math.radians(cam_cfg["az"])
                el = math.radians(cam_cfg["el"])
                dist = radius * cam_cfg["dist_mult"]
                cd.lens = cam_cfg["lens"]
                cam_loc = center + Vector((
                    math.cos(el) * math.cos(az) * dist,
                    math.cos(el) * math.sin(az) * dist,
                    math.sin(el) * dist,
                ))
                co.location = cam_loc
                fwd = (center - cam_loc).normalized()
                co.rotation_euler = fwd.to_track_quat("-Z", "Y").to_euler()

                # Position the curved 3D planet cleanly behind & slightly below-right of the station so its glowing limb sweeps dramatically across the frame!
                right = fwd.cross(Vector((0.0, 0.0, 1.0)))
                if right.length < 1e-4:
                    right = Vector((1.0, 0.0, 0.0))
                right.normalize()
                up = right.cross(fwd).normalized()
                planet_obj.location = center + fwd * 5400.0 + right * 1450.0 - up * 2650.0

                out_png = os.path.join(tmpd, f"{sid}_{cam_key}.png")
                bpy.context.scene.render.filepath = out_png
                bpy.ops.render.render(write_still=True)

                img = bpy.data.images.load(out_png)
                px = np.asarray(img.pixels[:], dtype=np.float32).reshape((cell_h, cell_w, 4))
                rgb = np.flipud(np.clip(px[:, :, :3] * 255.0, 0, 255).astype(np.uint8))

                # Also save individual standalone high-res hero image for the hero view!
                if cam_key == "hero_cam":
                    hero_jpg = OUT_RENDERS_DIR / f"orbital_v5_{sid}_hero.jpg"
                    sc_ref = bpy.context.scene
                    prev_fmt = sc_ref.render.image_settings.file_format
                    sc_ref.render.image_settings.file_format = "JPEG"
                    sc_ref.render.image_settings.quality = 92
                    img.save_render(str(hero_jpg), scene=sc_ref)
                    sc_ref.render.image_settings.file_format = prev_fmt
                bpy.data.images.remove(img)

                x0 = pad + col_idx * (cell_w + pad)
                y0 = header_h + pad + row_idx * (panel_hdr_h + cell_h + pad)
                canvas[y0 : y0 + panel_hdr_h, x0 : x0 + cell_w] = (18, 26, 38)
                lbl = f"{row_idx+1}. {sdata['title']} | {view_label} | {ext.x:.0f}x{ext.y:.0f}x{ext.z:.0f}m ({total_tris//1000}k tris)"
                qa._draw_text_np(canvas, x0 + 10, y0 + 8, lbl[:92], color=(226, 236, 248), scale=1)
                canvas[y0 + panel_hdr_h : y0 + panel_hdr_h + cell_h, x0 : x0 + cell_w] = rgb

            summary["stations"].append({
                "station_id": sid,
                "title": sdata["title"],
                "station_class": sdata["station_class"],
                "part_count": len(sdata["parts"]),
                "total_instanced_tris": total_tris,
                "span_m": [round(ext.x, 1), round(ext.y, 1), round(ext.z, 1)],
                "bounds_min": [round(mins.x, 2), round(mins.y, 2), round(mins.z, 2)],
                "bounds_max": [round(maxs.x, 2), round(maxs.y, 2), round(maxs.z, 2)],
                "assembled_glb": str(glb_out.relative_to(PROJECT)),
                "parts": sdata["parts"],
            })
            print(
                f"[orb5_station] {sid:32s} | {len(sdata['parts']):2d} parts | "
                f"{total_tris:7,d} tris | span={ext.x:.0f}x{ext.y:.0f}x{ext.z:.0f}m"
            )

    sheet_out = OUT_RENDERS_DIR / "orbital_v5_assembled_stations_sheet.jpg"
    sh_h, sh_w, _ = canvas.shape
    sh_img = bpy.data.images.new("Orb5StationsSheet", width=sh_w, height=sh_h, alpha=False)
    rgba = np.ones((sh_h, sh_w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.flipud(canvas).astype(np.float32) / 255.0
    sh_img.pixels.foreach_set(rgba.ravel())
    sc_ref = bpy.context.scene
    sc_ref.render.image_settings.file_format = "JPEG"
    sc_ref.render.image_settings.quality = 90
    sh_img.save_render(str(sheet_out), scene=sc_ref)
    bpy.data.images.remove(sh_img)
    (OUT_STATIONS_DIR / "orbital_v5_assembled_stations_manifest.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(f"[orb5_station] Saved 4-station hero sheet -> {sheet_out} ({sheet_out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    build_and_render_all_stations(samples=28)
