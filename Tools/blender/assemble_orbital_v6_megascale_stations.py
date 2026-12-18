#!/usr/bin/env python3
"""Assembles ALL 4 Kilometer-Class Grand Megascale Orbital V6 Stations (`530m`-diameter flat
terraced saucer rings, `900m-1,400m+` full station spans!) directly from `orbital_v6_megascale_kit`
(+ approved reusable true-orbital V4 parts on the hybrid variant, strictly excluding the 3
flat-bottomed ground-base V4 modules), exports assembled station GLBs, and renders:
  - 8-panel Full Megascale Hero + Close-Up Rim/Ventral Detail Showcase Sheet (`orbital_v6_megascale_stations_sheet.jpg`)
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

import assemble_orbital_v5_stations as v5_asm  # noqa: E402
import orbital_v4_specialty_kit as orb4  # noqa: E402
import orbital_v5_kit as orb5  # noqa: E402
import tier3_qa_gate as qa  # noqa: E402
from loc_kit.geom import export_objs_glb  # noqa: E402

ORB6_DIR = PROJECT / "SourceAssets" / "generated" / "loc_kit" / "orbital_v6_megascale_kit"
ORB4_DIR = PROJECT / "SourceAssets" / "generated" / "loc_kit" / "orbital_v4_specialty_kit"
OUT_STATIONS_DIR = PROJECT / "SourceAssets" / "generated" / "orbital_v6_megascale_stations"
OUT_RENDERS_DIR = PROJECT / "SourceAssets" / "generated" / "tier3_sheets"

FORBIDDEN_GROUNDBASE_IDS: frozenset[str] = frozenset({
    "orb4_intermodal_container_gantry_60m",
    "orb4_pressurized_galleria_concourse_48m",
    "orb4_capital_hangar_bay_64m",
})


def _polar_xy(radius: float, deg: float, z: float = 0.0) -> list[float]:
    a = math.radians(deg)
    return [round(math.cos(a) * radius, 3), round(math.sin(a) * radius, 3), round(z, 3)]


def get_megascale_stations() -> dict[str, dict[str, Any]]:
    # 1. EVERUS MEGASCALE HIGHPORT (Arden Concord Prestige — 530m crescent ring + carved West Capital Hangar Portal!)
    everus_parts = [
        {"kit": "orb6", "id": "orb6_mega_central_axle_hub", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "scale": 1.0, "tag": "central_hub"},
        {"kit": "orb6", "id": "orb6_mega_ring_arc_90deg",   "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 90.0],  "scale": 1.0, "tag": "c_ring_n"},
        {"kit": "orb6", "id": "orb6_mega_ring_arc_90deg_hangar_cutout", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 180.0], "scale": 1.0, "tag": "c_ring_w_hangar"},
        {"kit": "orb6", "id": "orb6_mega_hangar_rim_collar", "pos": [-248.0, 0.0, -9.0], "rot": [0.0, 0.0, 0.0], "scale": 1.0, "tag": "capital_hangar_collar"},
        {"kit": "orb6", "id": "orb6_mega_ring_arc_90deg",   "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 270.0], "scale": 1.0, "tag": "c_ring_s"},
        {"kit": "orb6", "id": "orb6_mega_ring_endcap_bulkhead", "pos": [0.0, 0.0, 0.0], "rot": [180.0, 0.0, 45.0],  "scale": 1.0, "tag": "cap_n"},
        {"kit": "orb6", "id": "orb6_mega_ring_endcap_bulkhead", "pos": [0.0, 0.0, 0.0], "rot": [0.0,   0.0, 315.0], "scale": 1.0, "tag": "cap_s"},
        {"kit": "orb6", "id": "orb6_mega_spoke_truss_125m", "pos": _polar_xy(35.0, 90.0),  "rot": [0.0, 0.0, 90.0],  "scale": 1.0, "tag": "spoke_n"},
        {"kit": "orb6", "id": "orb6_mega_spoke_truss_125m", "pos": _polar_xy(35.0, 180.0), "rot": [0.0, 0.0, 180.0], "scale": 1.0, "tag": "spoke_w"},
        {"kit": "orb6", "id": "orb6_mega_spoke_truss_125m", "pos": _polar_xy(35.0, 270.0), "rot": [0.0, 0.0, 270.0], "scale": 1.0, "tag": "spoke_s"},
        # Towering 340m Dorsal Twin Monolithic Blade Pylons (+Z)
        {"kit": "orb6", "id": "orb6_mega_twin_blade_spire_340m", "pos": [0.0, 0.0, 45.0], "rot": [0.0, 0.0, 15.0], "scale": 1.0, "tag": "dorsal_blades"},
        # 420m Ventral Keel + Flat Lower Ring + 10 Cryo Spheres + Telemetry Needle (-Z)
        {"kit": "orb6", "id": "orb6_mega_ventral_tank_spire_420m", "pos": [0.0, 0.0, -45.0], "rot": [0.0, 0.0, 0.0], "scale": 1.0, "tag": "ventral_keel"},
        # Sculpted Hangar Prow Wing jutting cleanly out through open crescent mouth (+X)
        {"kit": "orb6", "id": "orb6_mega_spoke_truss_125m", "pos": [35.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "scale": 1.0, "tag": "prow_spine"},
        {"kit": "orb6", "id": "orb6_mega_parallel_hangar_wings_260m", "pos": [154.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "scale": 0.92, "tag": "hangar_prow"},
        # 4 Razor-Thin 240m Radial Outrigger Arms radiating from 265m outer rim!
        {"kit": "orb6", "id": "orb6_mega_outrigger_arm_240m", "pos": _polar_xy(263.0, 62.0),  "rot": [0.0, 0.0, 62.0],  "scale": 1.05, "tag": "arm_ne"},
        {"kit": "orb6", "id": "orb6_mega_outrigger_arm_240m", "pos": _polar_xy(263.0, 142.0), "rot": [0.0, 0.0, 142.0], "scale": 1.15, "tag": "arm_nw"},
        {"kit": "orb6", "id": "orb6_mega_outrigger_arm_240m", "pos": _polar_xy(263.0, 222.0), "rot": [0.0, 0.0, 222.0], "scale": 0.96, "tag": "arm_sw"},
        {"kit": "orb6", "id": "orb6_mega_outrigger_arm_240m", "pos": _polar_xy(263.0, 300.0), "rot": [0.0, 0.0, 300.0], "scale": 1.08, "tag": "arm_se"},
    ]

    # 2. TRESSLER MEGASCALE FREIGHTPORT (Concord Logistics — 530m full 360° flat ring + 5 rim nacelles + 550m cargo boom + distal dock crown!)
    tressler_parts = [
        {"kit": "orb6", "id": "orb6_mega_ring_arc_90deg", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0],   "scale": 1.0, "tag": "ring_e"},
        {"kit": "orb6", "id": "orb6_mega_ring_arc_90deg", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 90.0],  "scale": 1.0, "tag": "ring_n"},
        {"kit": "orb6", "id": "orb6_mega_ring_arc_90deg_hangar_cutout", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 180.0], "scale": 1.0, "tag": "ring_w_hangar"},
        {"kit": "orb6", "id": "orb6_mega_hangar_rim_collar", "pos": [-248.0, 0.0, -9.0], "rot": [0.0, 0.0, 0.0], "scale": 1.0, "tag": "capital_hangar_collar"},
        {"kit": "orb6", "id": "orb6_mega_ring_arc_90deg", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 270.0], "scale": 1.0, "tag": "ring_s"},
        # 4 Protruding Outer-Rim Thruster/Docking Nacelles flanking the West Capital Hangar Mouth!
        {"kit": "orb6", "id": "orb6_mega_rim_nacelle_pod", "pos": _polar_xy(263.0, 146.0), "rot": [0.0, 0.0, 146.0], "scale": 1.0, "tag": "nacelle_1"},
        {"kit": "orb6", "id": "orb6_mega_rim_nacelle_pod", "pos": _polar_xy(263.0, 162.0), "rot": [0.0, 0.0, 162.0], "scale": 1.0, "tag": "nacelle_2"},
        {"kit": "orb6", "id": "orb6_mega_rim_nacelle_pod", "pos": _polar_xy(263.0, 198.0), "rot": [0.0, 0.0, 198.0], "scale": 1.0, "tag": "nacelle_4"},
        {"kit": "orb6", "id": "orb6_mega_rim_nacelle_pod", "pos": _polar_xy(263.0, 214.0), "rot": [0.0, 0.0, 214.0], "scale": 1.0, "tag": "nacelle_5"},
        # Massive 440m Cantilevered Axial Cargo/Solar Rack Boom along +X (scaled 1.25 = 550m boom!)
        {"kit": "orb6", "id": "orb6_mega_axial_cargo_boom_440m", "pos": [262.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "scale": 1.25, "tag": "cargo_boom"},
        # Twin Flanking Shorter Outrigger Stabilizer Arms at boom root
        {"kit": "orb6", "id": "orb6_mega_outrigger_arm_240m", "pos": _polar_xy(262.0, 18.0),  "rot": [0.0, 0.0, 16.0],  "scale": 0.72, "tag": "flank_n"},
        {"kit": "orb6", "id": "orb6_mega_outrigger_arm_240m", "pos": _polar_xy(262.0, 342.0), "rot": [0.0, 0.0, 344.0], "scale": 0.72, "tag": "flank_s"},
        # Distal Forked Capital Hangar Crown at far tip of 550m boom (262 + 440*1.25 = 812m!)
        {"kit": "orb6", "id": "orb6_mega_parallel_hangar_wings_260m", "pos": [808.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "scale": 0.90, "tag": "distal_crown"},
    ]

    # 3. BAIJINI MEGASCALE TWIN-DOCK SPIRE (High-Traffic Hub — 530m C-ring + ventral 340m twin blades + carved West Capital Hangar!)
    baijini_parts = [
        {"kit": "orb6", "id": "orb6_mega_central_axle_hub", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "scale": 1.0, "tag": "central_hub"},
        {"kit": "orb6", "id": "orb6_mega_ring_arc_90deg",   "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 90.0],  "scale": 1.0, "tag": "c_ring_n"},
        {"kit": "orb6", "id": "orb6_mega_ring_arc_90deg_hangar_cutout", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 180.0], "scale": 1.0, "tag": "c_ring_w_hangar"},
        {"kit": "orb6", "id": "orb6_mega_hangar_rim_collar", "pos": [-248.0, 0.0, -9.0], "rot": [0.0, 0.0, 0.0], "scale": 1.0, "tag": "capital_hangar_collar"},
        {"kit": "orb6", "id": "orb6_mega_ring_arc_90deg",   "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 270.0], "scale": 1.0, "tag": "c_ring_s"},
        {"kit": "orb6", "id": "orb6_mega_ring_endcap_bulkhead", "pos": [0.0, 0.0, 0.0], "rot": [180.0, 0.0, 45.0],  "scale": 1.0, "tag": "cap_n"},
        {"kit": "orb6", "id": "orb6_mega_ring_endcap_bulkhead", "pos": [0.0, 0.0, 0.0], "rot": [0.0,   0.0, 315.0], "scale": 1.0, "tag": "cap_s"},
        {"kit": "orb6", "id": "orb6_mega_spoke_truss_125m", "pos": _polar_xy(35.0, 90.0),  "rot": [0.0, 0.0, 90.0],  "scale": 1.0, "tag": "spoke_n"},
        {"kit": "orb6", "id": "orb6_mega_spoke_truss_125m", "pos": _polar_xy(35.0, 180.0), "rot": [0.0, 0.0, 180.0], "scale": 1.0, "tag": "spoke_w"},
        {"kit": "orb6", "id": "orb6_mega_spoke_truss_125m", "pos": _polar_xy(35.0, 270.0), "rot": [0.0, 0.0, 270.0], "scale": 1.0, "tag": "spoke_s"},
        # Iconic Ventral 340m Twin Monolithic Blade Pylons (-Z)
        {"kit": "orb6", "id": "orb6_mega_twin_blade_spire_340m", "pos": [0.0, 0.0, -45.0], "rot": [180.0, 0.0, 0.0], "scale": 1.12, "tag": "ventral_blades"},
        # Dorsal Secondary Spire (+Z)
        {"kit": "orb6", "id": "orb6_mega_ventral_tank_spire_420m", "pos": [0.0, 0.0, 45.0], "rot": [180.0, 0.0, 0.0], "scale": 0.65, "tag": "dorsal_spire"},
        # Long Axial Spine + Massive Twin Parallel Armored Hangar/Cargo Dock Wings (+X)
        {"kit": "orb6", "id": "orb6_mega_spoke_truss_125m", "pos": [35.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "scale": 1.40, "tag": "dock_spine"},
        {"kit": "orb6", "id": "orb6_mega_parallel_hangar_wings_260m", "pos": [205.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "scale": 1.18, "tag": "twin_docks"},
        # 3 Long Razor-Thin 240m Radial Outrigger Arms (clear of West hangar mouth!)
        {"kit": "orb6", "id": "orb6_mega_outrigger_arm_240m", "pos": _polar_xy(263.0, 85.0),  "rot": [0.0, 0.0, 85.0],  "scale": 1.08, "tag": "arm_n"},
        {"kit": "orb6", "id": "orb6_mega_outrigger_arm_240m", "pos": _polar_xy(263.0, 148.0), "rot": [0.0, 0.0, 148.0], "scale": 1.12, "tag": "arm_nw"},
        {"kit": "orb6", "id": "orb6_mega_outrigger_arm_240m", "pos": _polar_xy(263.0, 275.0), "rot": [0.0, 0.0, 275.0], "scale": 1.02, "tag": "arm_s"},
    ]

    # 4. KHARIS MEGASCALE REFINERY HYBRID (Ringers' Guild Heavy Industrial — V6 + Approved V4 Thermal Radiators, Dome & Ore Claw!)
    kharis_parts = [
        {"kit": "orb6", "id": "orb6_mega_central_axle_hub", "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "scale": 1.0, "tag": "central_hub"},
        {"kit": "orb6", "id": "orb6_mega_ring_arc_90deg",   "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 90.0],  "scale": 1.0, "tag": "arc_n"},
        {"kit": "orb6", "id": "orb6_mega_ring_arc_90deg",   "pos": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 270.0], "scale": 1.0, "tag": "arc_s"},
        {"kit": "orb6", "id": "orb6_mega_ring_endcap_bulkhead", "pos": [0.0, 0.0, 0.0], "rot": [180.0, 0.0, 45.0],  "scale": 1.0, "tag": "cap_ne"},
        {"kit": "orb6", "id": "orb6_mega_ring_endcap_bulkhead", "pos": [0.0, 0.0, 0.0], "rot": [0.0,   0.0, 135.0], "scale": 1.0, "tag": "cap_nw"},
        {"kit": "orb6", "id": "orb6_mega_ring_endcap_bulkhead", "pos": [0.0, 0.0, 0.0], "rot": [180.0, 0.0, 225.0], "scale": 1.0, "tag": "cap_sw"},
        {"kit": "orb6", "id": "orb6_mega_ring_endcap_bulkhead", "pos": [0.0, 0.0, 0.0], "rot": [0.0,   0.0, 315.0], "scale": 1.0, "tag": "cap_se"},
        {"kit": "orb6", "id": "orb6_mega_spoke_truss_125m", "pos": _polar_xy(35.0, 90.0),  "rot": [0.0, 0.0, 90.0],  "scale": 1.0, "tag": "spoke_n"},
        {"kit": "orb6", "id": "orb6_mega_spoke_truss_125m", "pos": _polar_xy(35.0, 270.0), "rot": [0.0, 0.0, 270.0], "scale": 1.0, "tag": "spoke_s"},
        {"kit": "orb6", "id": "orb6_mega_ventral_tank_spire_420m", "pos": [0.0, 0.0, -45.0], "rot": [0.0, 0.0, 0.0], "scale": 1.0, "tag": "ventral_keel"},
        {"kit": "orb6", "id": "orb6_mega_axial_cargo_boom_440m",   "pos": [35.0, 0.0, 0.0],  "rot": [0.0, 0.0, 0.0], "scale": 0.95, "tag": "cargo_boom"},
        {"kit": "orb6", "id": "orb6_mega_parallel_hangar_wings_260m", "pos": [-35.0, 0.0, 0.0], "rot": [0.0, 0.0, 180.0], "scale": 0.95, "tag": "hangar_wings"},
        {"kit": "orb6", "id": "orb6_mega_hangar_rim_collar", "pos": [-248.0, 0.0, -9.0], "rot": [0.0, 0.0, 0.0], "scale": 1.0, "tag": "capital_hangar_collar"},
        # Approved reusable true-orbital V4 specialty parts (scaled proportionally to megascale!)
        {"kit": "orb4", "id": "orb4_armored_observatory_dome_48m",       "pos": [0.0, 0.0, 44.5],    "rot": [0.0, 0.0, 0.0],   "scale": 1.15, "tag": "v4_dome_crown"},
        {"kit": "orb4", "id": "orb4_foldout_thermal_radiator_wing_120m", "pos": [0.0, 322.0, -6.5],  "rot": [0.0, 0.0, 90.0],  "scale": 1.35, "tag": "v4_rad_n"},
        {"kit": "orb4", "id": "orb4_foldout_thermal_radiator_wing_120m", "pos": [0.0, -322.0, -6.5], "rot": [0.0, 0.0, 270.0], "scale": 1.35, "tag": "v4_rad_s"},
        {"kit": "orb4", "id": "orb4_ore_capture_tether_claw_64m",        "pos": [454.0, 0.0, -18.0], "rot": [0.0, 0.0, -90.0], "scale": 1.35, "tag": "v4_ore_claw"},
    ]

    stations = {
        "everus_megascale_highport": {
            "title": "Arden Everus Highport (Concord Ivory/Gold | 530m Ring)",
            "station_class": "trade_transit",
            "livery": "everus_concord",
            "planet_top": (0.18, 0.42, 0.64), "planet_horizon": (0.76, 0.88, 1.00),
            "hero_cam": {"az": -38.0, "el": 18.0, "dist_mult": 1.66, "lens": 34.0},
            "detail_cam": {"loc": (-380.0, -105.0, 34.0), "target": (-248.0, 0.0, -4.0), "lens": 34.0},
            "parts": everus_parts,
        },
        "tressler_megascale_freightport": {
            "title": "Vesper Tressler Freightport (Logistics Navy/Copper | 1.3km)",
            "station_class": "orbital_cargo",
            "livery": "tressler_logistics",
            "planet_top": (0.20, 0.38, 0.72), "planet_horizon": (0.64, 0.84, 1.00),
            "hero_cam": {"az": -122.0, "el": 28.0, "dist_mult": 1.60, "lens": 34.0},
            "detail_cam": {"loc": (-370.0, -145.0, 62.0), "target": (-210.0, -20.0, 0.0), "lens": 36.0},
            "parts": tressler_parts,
        },
        "baijini_megascale_twin_spire": {
            "title": "Baijini Twin-Spire Hub (Obsidian/Crimson | Ventral Hero)",
            "station_class": "trade_transit",
            "livery": "baijini_spire",
            "planet_top": (0.46, 0.30, 0.24), "planet_horizon": (0.98, 0.68, 0.44),
            "hero_cam": {"az": -44.0, "el": -24.0, "dist_mult": 1.64, "lens": 34.0},
            "detail_cam": {"loc": (-265.0, -240.0, -78.0), "target": (-140.0, -120.0, -10.0), "lens": 36.0},
            "parts": baijini_parts,
        },
        "kharis_megascale_refinery_hybrid": {
            "title": "Kharis Orbital Refinery Hybrid (Ringers Rust/Ochre | V6+V4)",
            "station_class": "orbital_refinery",
            "livery": "kharis_refinery",
            "planet_top": (0.58, 0.32, 0.16), "planet_horizon": (0.98, 0.60, 0.26),
            "hero_cam": {"az": -36.0, "el": 20.0, "dist_mult": 1.66, "lens": 34.0},
            "detail_cam": {"loc": (310.0, -280.0, -68.0), "target": (90.0, -70.0, -20.0), "lens": 36.0},
            "parts": kharis_parts,
        },
    }
    for sid, sd in stations.items():
        for p in sd["parts"]:
            if p["id"] in FORBIDDEN_GROUNDBASE_IDS:
                raise RuntimeError(f"FORBIDDEN flat-bottomed ground-base part '{p['id']}' in '{sid}'!")
    return stations


def _glb_path(kit: str, mid: str) -> Path:
    return (ORB6_DIR if kit == "orb6" else ORB4_DIR) / f"{mid}.glb"


def build_and_render_megascale(samples: int = 28, cell_w: int = 860, cell_h: int = 520) -> None:
    stations = get_megascale_stations()
    OUT_STATIONS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_RENDERS_DIR.mkdir(parents=True, exist_ok=True)

    n_cols, n_rows = 2, len(stations)
    header_h, panel_hdr_h, pad = 56, 28, 10
    sheet_w = pad + n_cols * (cell_w + pad)
    sheet_h = header_h + pad + n_rows * (panel_hdr_h + cell_h + pad)
    canvas = np.full((sheet_h, sheet_w, 3), (8, 11, 16), dtype=np.uint8)
    canvas[:header_h, :, :] = (14, 20, 30)
    qa._draw_text_np(
        canvas, 18, 18,
        "ORBITAL STATIONS V6 MEGASCALE | 530m FLAT SAUCER RINGS | KILOMETER-CLASS HERO + CLOSE-UP RIM VIEWS",
        color=(234, 242, 250), scale=2,
    )
    summary: dict[str, Any] = {"stations": []}

    with tempfile.TemporaryDirectory() as tmpd:
        for row_idx, (sid, sdata) in enumerate(stations.items()):
            v5_asm.setup_cinematic_orbital_scene(cell_w, cell_h, samples=samples, planet_top=sdata["planet_top"], planet_horizon=sdata["planet_horizon"])
            rich_mats = {}
            rich_mats.update(orb5.build_orb5_materials(livery=sdata.get("livery", "default")))
            if any(p["kit"] == "orb4" for p in sdata["parts"]):
                rich_mats.update(orb4.build_orb4_materials())

            mesh_cache: dict[tuple[str, str], bpy.types.Mesh] = {}
            placed_objs: list[bpy.types.Object] = []
            total_tris = 0

            for pidx, part in enumerate(sdata["parts"]):
                key = (part["kit"], part["id"])
                if key not in mesh_cache:
                    glb = _glb_path(part["kit"], part["id"])
                    before = set(bpy.data.objects)
                    bpy.ops.import_scene.gltf(filepath=str(glb))
                    imp = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
                    md = imp[0].data
                    for mi in range(len(md.materials)):
                        m = md.materials[mi]
                        if m is not None:
                            bname = m.name.split(".")[0]
                            if bname in rich_mats:
                                md.materials[mi] = rich_mats[bname]
                    mesh_cache[key] = md
                    for o in bpy.data.objects:
                        if o not in before:
                            bpy.data.objects.remove(o, do_unlink=True)
                md = mesh_cache[key]
                obj = bpy.data.objects.new(f"{sid}_{pidx:02d}_{part['tag']}", md)
                bpy.context.scene.collection.objects.link(obj)
                obj.location = Vector(part["pos"])
                rx, ry, rz = part["rot"]
                obj.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
                sc_val = float(part["scale"])
                obj.scale = Vector((sc_val, sc_val, sc_val))
                placed_objs.append(obj)
                total_tris += sum(len(poly.vertices) - 2 for poly in md.polygons)

            bpy.context.view_layer.update()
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

            glb_out = OUT_STATIONS_DIR / f"{sid}_assembled.glb"
            export_objs_glb(placed_objs, str(glb_out))

            # Place a live approaching Kestrel V7 fighter outside the West Capital Hangar mouth on detail shots for scale!
            ship_glb = PROJECT / "SourceAssets" / "generated" / "ships_v7" / "kestrel_v7" / "kestrel_v7.glb"
            if ship_glb.exists():
                b_ship = set(bpy.data.objects)
                bpy.ops.import_scene.gltf(filepath=str(ship_glb))
                ship_root = bpy.data.objects.new(f"ApproachShip_{sid}", None)
                bpy.context.scene.collection.objects.link(ship_root)
                for so in bpy.data.objects:
                    if so not in b_ship and so is not ship_root and so.parent is None:
                        so.parent = ship_root
                ship_root.location = Vector((-330.0, 22.0, -1.0))
                ship_root.rotation_euler = Euler((math.radians(5.0), math.radians(-3.0), math.radians(-14.0)), "XYZ")

            v5_asm._add_sun("SolarKey", (-0.62, -0.58, -0.52), 6.2, (1.00, 0.96, 0.90), angle_deg=0.8)
            v5_asm._add_sun("PlanetAlbedo", (0.45, 0.50, 0.74), 2.15, sdata["planet_horizon"], angle_deg=24.0)
            v5_asm._add_sun("SpaceRim", (0.72, -0.45, 0.52), 1.45, (0.55, 0.78, 1.00), angle_deg=14.0)

            planet_obj = v5_asm._create_planet_backdrop(sdata["planet_top"], sdata["planet_horizon"])
            planet_obj.scale = Vector((2.2, 2.2, 2.2))

            cd = bpy.data.cameras.new("MegaCam")
            cd.clip_start = 2.0
            cd.clip_end = 60000.0
            co = bpy.data.objects.new("MegaCam", cd)
            bpy.context.scene.collection.objects.link(co)
            bpy.context.scene.camera = co

            views = [
                ("hero",   "KILOMETER-CLASS FULL SILHOUETTE"),
                ("detail", "CLOSE-UP RIM HANGARS & SCALE DETAIL"),
            ]
            for col_idx, (vkey, vlabel) in enumerate(views):
                if vkey == "hero":
                    cfg = sdata["hero_cam"]
                    az, el = math.radians(cfg["az"]), math.radians(cfg["el"])
                    dist = radius * cfg["dist_mult"]
                    cd.lens = cfg["lens"]
                    cam_loc = center + Vector((math.cos(el) * math.cos(az) * dist, math.cos(el) * math.sin(az) * dist, math.sin(el) * dist))
                    tgt = center
                else:
                    cfg = sdata["detail_cam"]
                    cd.lens = cfg["lens"]
                    cam_loc = Vector(cfg["loc"])
                    tgt = Vector(cfg["target"])

                co.location = cam_loc
                fwd = (tgt - cam_loc).normalized()
                co.rotation_euler = fwd.to_track_quat("-Z", "Y").to_euler()

                right = fwd.cross(Vector((0.0, 0.0, 1.0)))
                if right.length < 1e-4:
                    right = Vector((1.0, 0.0, 0.0))
                right.normalize()
                up = right.cross(fwd).normalized()
                planet_obj.location = tgt + fwd * 12500.0 + right * 3200.0 - up * 5800.0

                out_png = os.path.join(tmpd, f"{sid}_{vkey}.png")
                bpy.context.scene.render.filepath = out_png
                bpy.ops.render.render(write_still=True)

                img = bpy.data.images.load(out_png)
                px = np.asarray(img.pixels[:], dtype=np.float32).reshape((cell_h, cell_w, 4))
                rgb = np.flipud(np.clip(px[:, :, :3] * 255.0, 0, 255).astype(np.uint8))
                bpy.data.images.remove(img)

                x0 = pad + col_idx * (cell_w + pad)
                y0 = header_h + pad + row_idx * (panel_hdr_h + cell_h + pad)
                canvas[y0 : y0 + panel_hdr_h, x0 : x0 + cell_w] = (18, 26, 38)
                lbl = f"{row_idx+1}. {sdata['title']} | {vlabel} | {ext.x:.0f}x{ext.y:.0f}x{ext.z:.0f}m ({total_tris//1000}k tris)"
                qa._draw_text_np(canvas, x0 + 10, y0 + 8, lbl[:94], color=(226, 236, 248), scale=1)
                canvas[y0 + panel_hdr_h : y0 + panel_hdr_h + cell_h, x0 : x0 + cell_w] = rgb

            summary["stations"].append({
                "station_id": sid, "title": sdata["title"], "station_class": sdata["station_class"],
                "part_count": len(sdata["parts"]), "total_instanced_tris": total_tris,
                "span_m": [round(ext.x, 1), round(ext.y, 1), round(ext.z, 1)],
                "bounds_min": [round(mins.x, 2), round(mins.y, 2), round(mins.z, 2)],
                "bounds_max": [round(maxs.x, 2), round(maxs.y, 2), round(maxs.z, 2)],
                "assembled_glb": str(glb_out.relative_to(PROJECT)),
                "parts": sdata["parts"],
            })
            print(f"[orb6_mega_station] {sid:34s} | {len(sdata['parts']):2d} parts | {total_tris:7,d} tris | span={ext.x:.0f}x{ext.y:.0f}x{ext.z:.0f}m")

    sheet_out = OUT_RENDERS_DIR / "orbital_v6_megascale_stations_sheet.jpg"
    sh_h, sh_w, _ = canvas.shape
    sh_img = bpy.data.images.new("Orb6MegaSheet", width=sh_w, height=sh_h, alpha=False)
    rgba = np.ones((sh_h, sh_w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.flipud(canvas).astype(np.float32) / 255.0
    sh_img.pixels.foreach_set(rgba.ravel())
    sc = bpy.context.scene
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 86
    sh_img.save_render(str(sheet_out), scene=sc)
    bpy.data.images.remove(sh_img)
    (OUT_STATIONS_DIR / "orbital_v6_megascale_stations_manifest.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"[orb6_mega_station] Saved 4-station Megascale sheet -> {sheet_out} ({sheet_out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    build_and_render_megascale(samples=28)
