#!/usr/bin/env python3
"""Star Citizen-Level Orbital Station 3D Cycles OPTIX Showcase Renderer (v2 AAA PBR).

Assembles REAL Tier-3 `.glb` meshes from `SourceAssets/generated/loc_kit/...` at EVERY
instance's exact `(x, y, z, yaw, pitch, roll, scale)` transform from
`Content/Data/World/Stations/<station_id>.json`, restores full multi-slot PBR materials
(including in-memory slot injection from `orbital_v3_manifest.json` for zero-mat GLBs and
class-themed aerospace PBR shaders with micro-roughness variation & glowing emissive strips),
frames them against a deep black starfield with a curved orbital planet horizon & Rayleigh
atmospheric limb (zero shadow projection onto planet), and renders 4 crisp 1280x720 views
stitched into a 2x2 hero contact sheet per station.

Usage (on Machine #1 GPU workstation, wrapped in flock):
    flock /tmp/blender_gpu.lock /opt/blender/blender --background --factory-startup \\
      --python-exit-code 1 -P Tools/blender/render_orbital_station_showcase.py -- \\
      --stations arden_highport_trade,kharis_belt_mining,cinder_orbit_refinery,vesper_freight_terminal \\
      --out-dir SourceAssets/generated/orbital_station_showcase/pass2 \\
      --samples 40 --width 1280 --height 720 --pass-label "PASS 2"
"""

from __future__ import annotations

import argparse
import json
import math
import os
import struct
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import bpy
import bmesh
import numpy as np
from mathutils import Euler, Vector

PROJECT_ROOT = Path(__file__).resolve().parents[2]
STATIONS_DIR = PROJECT_ROOT / "Content" / "Data" / "World" / "Stations"
LOC_KIT_DIR = PROJECT_ROOT / "SourceAssets" / "generated" / "loc_kit"
GEN_DIR = PROJECT_ROOT / "SourceAssets" / "generated"
ORBITAL_V3_MANIFEST = LOC_KIT_DIR / "orbital_v3" / "orbital_v3_manifest.json"

DEFAULT_STATIONS = [
    "arden_highport_trade",
    "kharis_belt_mining",
    "cinder_orbit_refinery",
    "vesper_freight_terminal",
]

OUTPUT_FILENAMES: dict[str, str] = {
    "arden_highport_trade": "orbital_trade_showcase.jpg",
    "kharis_belt_mining": "orbital_mining_showcase.jpg",
    "cinder_orbit_refinery": "orbital_refinery_showcase.jpg",
    "vesper_freight_terminal": "orbital_cargo_showcase.jpg",
}

# Planet biome palettes for curved orbital horizon + atmospheric limb + bounce light
PLANET_THEMES: dict[str, dict[str, Any]] = {
    "Arden": {
        "ocean_rgb": (0.012, 0.080, 0.240),
        "land_rgb": (0.048, 0.175, 0.088),
        "highland_rgb": (0.185, 0.215, 0.165),
        "cloud_rgb": (0.90, 0.94, 0.98),
        "cloud_cover": 0.46,
        "atmo_rgb": (0.20, 0.66, 1.00),
        "atmo_strength": 6.5,
        "bounce_rgb": (0.26, 0.65, 1.00),
        "bounce_energy": 0.95,
        "sun_rgb": (1.00, 0.97, 0.92),
        "sun_energy": 6.0,
        "accent_rgb": (0.14, 0.88, 1.00),
        "emissive_boost": 4.2,
        "label_accent": (90, 224, 255),
    },
    "Kharis": {
        "ocean_rgb": (0.20, 0.095, 0.038),
        "land_rgb": (0.46, 0.24, 0.09),
        "highland_rgb": (0.68, 0.44, 0.20),
        "cloud_rgb": (0.82, 0.62, 0.38),
        "cloud_cover": 0.22,
        "atmo_rgb": (0.98, 0.56, 0.18),
        "atmo_strength": 5.4,
        "bounce_rgb": (0.96, 0.58, 0.24),
        "bounce_energy": 0.95,
        "sun_rgb": (1.00, 0.92, 0.80),
        "sun_energy": 6.2,
        "accent_rgb": (1.00, 0.56, 0.12),
        "emissive_boost": 4.5,
        "label_accent": (255, 178, 72),
    },
    "Cinder": {
        "ocean_rgb": (0.032, 0.018, 0.016),
        "land_rgb": (0.085, 0.032, 0.022),
        "highland_rgb": (0.95, 0.26, 0.03),
        "cloud_rgb": (0.24, 0.11, 0.08),
        "cloud_cover": 0.18,
        "lava_mode": True,
        "atmo_rgb": (1.00, 0.34, 0.06),
        "atmo_strength": 7.2,
        "bounce_rgb": (1.00, 0.36, 0.10),
        "bounce_energy": 1.15,
        "sun_rgb": (1.00, 0.88, 0.74),
        "sun_energy": 5.8,
        "accent_rgb": (1.00, 0.32, 0.06),
        "emissive_boost": 5.2,
        "label_accent": (255, 118, 62),
    },
    "Vesper": {
        "ocean_rgb": (0.030, 0.115, 0.255),
        "land_rgb": (0.42, 0.65, 0.85),
        "highland_rgb": (0.86, 0.94, 1.00),
        "cloud_rgb": (0.90, 0.96, 1.00),
        "cloud_cover": 0.34,
        "atmo_rgb": (0.38, 0.78, 1.00),
        "atmo_strength": 6.4,
        "bounce_rgb": (0.46, 0.78, 1.00),
        "bounce_energy": 0.95,
        "sun_rgb": (0.94, 0.98, 1.00),
        "sun_energy": 6.0,
        "accent_rgb": (0.22, 0.84, 0.96),
        "emissive_boost": 4.2,
        "label_accent": (124, 224, 255),
    },
}

# Class-specific Star Citizen PBR palettes for orbital_v3 slots & zero-mat fallback slots
# tuple: (base_rgb, metallic, roughness, emissive_rgb_or_None, emissive_strength)
CLASS_ORB3_PALETTES: dict[str, dict[str, tuple[tuple[float, float, float], float, float, tuple[float, float, float] | None, float]]] = {
    "trade_transit": {
        "orb3_pearl_hull":     ((0.68, 0.72, 0.77), 0.22, 0.34, None, 0.0),
        "orb3_ceramic_warm":   ((0.64, 0.60, 0.54), 0.08, 0.42, None, 0.0),
        "orb3_titanium":       ((0.36, 0.41, 0.48), 0.88, 0.30, None, 0.0),
        "orb3_gunmetal":       ((0.075, 0.090, 0.115), 0.88, 0.40, None, 0.0),
        "orb3_slate_deck":     ((0.095, 0.110, 0.135), 0.25, 0.38, None, 0.0),
        "orb3_gold_foil":      ((0.88, 0.62, 0.14), 0.96, 0.24, None, 0.0),
        "orb3_accent_orange":  ((0.90, 0.54, 0.10), 0.32, 0.36, None, 0.0),
        "orb3_accent_blue":    ((0.10, 0.36, 0.68), 0.36, 0.34, None, 0.0),
        "orb3_solar_cell":     ((0.025, 0.068, 0.200), 0.72, 0.16, None, 0.0),
        "orb3_glass_visor":    ((0.015, 0.032, 0.055), 0.92, 0.06, (0.06, 0.20, 0.30), 0.35),
        "orb3_glass_clear":    ((0.025, 0.048, 0.075), 0.85, 0.08, (0.05, 0.16, 0.24), 0.25),
        "orb3_obsidian_glaze": ((0.015, 0.025, 0.042), 0.92, 0.06, None, 0.0),
        "orb3_pad_deck":       ((0.11, 0.125, 0.145), 0.35, 0.62, None, 0.0),
        "orb3_emi_cyan":       ((0.14, 0.90, 1.00), 0.0, 0.20, (0.14, 0.92, 1.00), 7.5),
        "orb3_emi_amber":      ((1.00, 0.64, 0.14), 0.0, 0.20, (1.00, 0.68, 0.16), 7.0),
        "orb3_emi_radiator":   ((0.95, 0.34, 0.06), 0.0, 0.25, (1.00, 0.36, 0.06), 5.5),
        "orb3_emi_warm":       ((1.00, 0.90, 0.72), 0.0, 0.20, (1.00, 0.88, 0.68), 4.5),
        "orb3_emi_red":        ((1.00, 0.12, 0.06), 0.0, 0.20, (1.00, 0.12, 0.06), 9.0),
        "orb3_emi_plasma":     ((0.18, 0.76, 1.00), 0.0, 0.15, (0.20, 0.82, 1.00), 11.0),
        "orb3_ui_screen":      ((0.08, 0.38, 0.56), 0.0, 0.12, (0.14, 0.72, 0.98), 3.2),
        "orb3_signage_plate":  ((0.14, 0.24, 0.36), 0.20, 0.30, (0.20, 0.64, 0.88), 1.8),
    },
    "orbital_mining": {
        "orb3_pearl_hull":     ((0.22, 0.21, 0.20), 0.74, 0.48, None, 0.0),
        "orb3_ceramic_warm":   ((0.34, 0.30, 0.25), 0.30, 0.54, None, 0.0),
        "orb3_titanium":       ((0.30, 0.27, 0.23), 0.86, 0.44, None, 0.0),
        "orb3_gunmetal":       ((0.075, 0.078, 0.085), 0.88, 0.46, None, 0.0),
        "orb3_slate_deck":     ((0.085, 0.082, 0.078), 0.38, 0.58, None, 0.0),
        "orb3_gold_foil":      ((0.80, 0.48, 0.10), 0.94, 0.32, None, 0.0),
        "orb3_accent_orange":  ((0.92, 0.48, 0.05), 0.22, 0.44, None, 0.0),
        "orb3_accent_blue":    ((0.56, 0.32, 0.10), 0.40, 0.48, None, 0.0),
        "orb3_solar_cell":     ((0.14, 0.09, 0.045), 0.78, 0.28, None, 0.0),
        "orb3_glass_visor":    ((0.025, 0.020, 0.015), 0.90, 0.08, (0.28, 0.16, 0.04), 0.45),
        "orb3_glass_clear":    ((0.030, 0.025, 0.020), 0.82, 0.10, (0.24, 0.14, 0.04), 0.35),
        "orb3_obsidian_glaze": ((0.020, 0.018, 0.016), 0.90, 0.08, None, 0.0),
        "orb3_pad_deck":       ((0.10, 0.095, 0.090), 0.42, 0.66, None, 0.0),
        "orb3_emi_cyan":       ((1.00, 0.58, 0.10), 0.0, 0.20, (1.00, 0.58, 0.10), 7.5),
        "orb3_emi_amber":      ((1.00, 0.52, 0.06), 0.0, 0.20, (1.00, 0.54, 0.06), 8.5),
        "orb3_emi_radiator":   ((1.00, 0.34, 0.04), 0.0, 0.22, (1.00, 0.36, 0.04), 6.5),
        "orb3_emi_warm":       ((1.00, 0.76, 0.42), 0.0, 0.20, (1.00, 0.76, 0.42), 4.2),
        "orb3_emi_red":        ((1.00, 0.14, 0.04), 0.0, 0.20, (1.00, 0.14, 0.04), 9.0),
        "orb3_emi_plasma":     ((1.00, 0.48, 0.08), 0.0, 0.15, (1.00, 0.52, 0.08), 10.5),
        "orb3_ui_screen":      ((0.46, 0.26, 0.06), 0.0, 0.14, (0.98, 0.58, 0.12), 3.0),
        "orb3_signage_plate":  ((0.36, 0.20, 0.05), 0.25, 0.38, (0.90, 0.52, 0.08), 1.8),
    },
    "orbital_refinery": {
        "orb3_pearl_hull":     ((0.15, 0.155, 0.175), 0.80, 0.40, None, 0.0),
        "orb3_ceramic_warm":   ((0.28, 0.24, 0.22), 0.36, 0.48, None, 0.0),
        "orb3_titanium":       ((0.32, 0.26, 0.22), 0.88, 0.34, None, 0.0),
        "orb3_gunmetal":       ((0.060, 0.065, 0.075), 0.90, 0.42, None, 0.0),
        "orb3_slate_deck":     ((0.075, 0.072, 0.078), 0.45, 0.52, None, 0.0),
        "orb3_gold_foil":      ((0.88, 0.50, 0.12), 0.96, 0.24, None, 0.0),
        "orb3_accent_orange":  ((0.92, 0.30, 0.05), 0.30, 0.38, None, 0.0),
        "orb3_accent_blue":    ((0.48, 0.18, 0.08), 0.44, 0.42, None, 0.0),
        # Molten-salt glowing orange thermal radiator sails on Cinder Refinery!!
        "orb3_solar_cell":     ((0.36, 0.07, 0.015), 0.55, 0.26, (1.00, 0.26, 0.03), 3.8),
        "orb3_glass_visor":    ((0.025, 0.015, 0.015), 0.92, 0.06, (0.38, 0.12, 0.02), 0.55),
        "orb3_glass_clear":    ((0.028, 0.018, 0.016), 0.85, 0.08, (0.30, 0.10, 0.02), 0.40),
        "orb3_obsidian_glaze": ((0.018, 0.014, 0.014), 0.92, 0.06, None, 0.0),
        "orb3_pad_deck":       ((0.095, 0.090, 0.095), 0.44, 0.62, None, 0.0),
        "orb3_emi_cyan":       ((1.00, 0.38, 0.06), 0.0, 0.20, (1.00, 0.38, 0.06), 8.0),
        "orb3_emi_amber":      ((1.00, 0.44, 0.05), 0.0, 0.20, (1.00, 0.44, 0.05), 8.5),
        "orb3_emi_radiator":   ((1.00, 0.24, 0.02), 0.0, 0.20, (1.00, 0.26, 0.02), 9.5),
        "orb3_emi_warm":       ((1.00, 0.70, 0.36), 0.0, 0.20, (1.00, 0.70, 0.36), 4.2),
        "orb3_emi_red":        ((1.00, 0.12, 0.03), 0.0, 0.20, (1.00, 0.12, 0.03), 10.0),
        "orb3_emi_plasma":     ((1.00, 0.30, 0.04), 0.0, 0.15, (1.00, 0.32, 0.04), 12.0),
        "orb3_ui_screen":      ((0.48, 0.18, 0.05), 0.0, 0.14, (1.00, 0.42, 0.08), 3.2),
        "orb3_signage_plate":  ((0.36, 0.14, 0.05), 0.25, 0.36, (0.95, 0.36, 0.06), 2.0),
    },
    "orbital_cargo": {
        "orb3_pearl_hull":     ((0.34, 0.40, 0.46), 0.66, 0.38, None, 0.0),
        "orb3_ceramic_warm":   ((0.44, 0.48, 0.52), 0.22, 0.44, None, 0.0),
        "orb3_titanium":       ((0.26, 0.32, 0.38), 0.86, 0.34, None, 0.0),
        "orb3_gunmetal":       ((0.080, 0.100, 0.125), 0.88, 0.42, None, 0.0),
        "orb3_slate_deck":     ((0.095, 0.115, 0.140), 0.38, 0.50, None, 0.0),
        "orb3_gold_foil":      ((0.88, 0.58, 0.10), 0.92, 0.28, None, 0.0),
        "orb3_accent_orange":  ((0.94, 0.52, 0.05), 0.22, 0.40, None, 0.0),
        "orb3_accent_blue":    ((0.12, 0.38, 0.62), 0.36, 0.36, None, 0.0),
        "orb3_solar_cell":     ((0.030, 0.085, 0.200), 0.72, 0.18, None, 0.0),
        "orb3_glass_visor":    ((0.016, 0.035, 0.058), 0.92, 0.06, (0.08, 0.26, 0.38), 0.40),
        "orb3_glass_clear":    ((0.022, 0.042, 0.068), 0.85, 0.08, (0.06, 0.20, 0.32), 0.30),
        "orb3_obsidian_glaze": ((0.015, 0.028, 0.045), 0.92, 0.06, None, 0.0),
        "orb3_pad_deck":       ((0.11, 0.13, 0.155), 0.40, 0.58, None, 0.0),
        "orb3_emi_cyan":       ((0.18, 0.88, 1.00), 0.0, 0.20, (0.18, 0.88, 1.00), 7.5),
        "orb3_emi_amber":      ((1.00, 0.62, 0.08), 0.0, 0.20, (1.00, 0.64, 0.08), 7.8),
        "orb3_emi_radiator":   ((0.95, 0.42, 0.06), 0.0, 0.22, (1.00, 0.44, 0.06), 5.5),
        "orb3_emi_warm":       ((0.92, 0.96, 1.00), 0.0, 0.20, (0.92, 0.96, 1.00), 4.2),
        "orb3_emi_red":        ((1.00, 0.16, 0.06), 0.0, 0.20, (1.00, 0.16, 0.06), 9.0),
        "orb3_emi_plasma":     ((0.20, 0.80, 1.00), 0.0, 0.15, (0.22, 0.84, 1.00), 10.5),
        "orb3_ui_screen":      ((0.08, 0.42, 0.56), 0.0, 0.14, (0.16, 0.78, 0.98), 3.2),
        "orb3_signage_plate":  ((0.16, 0.28, 0.40), 0.22, 0.34, (0.24, 0.68, 0.90), 1.8),
    },
}

# Fallback multi-slot sequence for any other zero-mat kit (military_v3, micro_kit*, cdi*)
GENERIC_ZERO_MAT_SLOTS: list[str] = [
    "orb3_titanium",
    "orb3_gunmetal",
    "orb3_pearl_hull",
    "orb3_slate_deck",
    "orb3_accent_orange",
    "orb3_gold_foil",
    "orb3_accent_blue",
    "orb3_glass_visor",
    "orb3_emi_cyan",
    "orb3_emi_amber",
    "orb3_ui_screen",
    "orb3_ceramic_warm",
]

# Compact crisp 5x7 bitmap font (zero external font dependencies)
_FONT_5X7: dict[str, tuple[str, ...]] = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10011", "10101", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "11110", "10001", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    ",": ("00000", "00000", "00000", "00000", "00110", "00100", "01000"),
    "'": ("00100", "00100", "00000", "00000", "00000", "00000", "00000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def draw_text(
    canvas: np.ndarray,
    x0: int,
    y0: int,
    text: str,
    color: tuple[int, int, int] = (232, 238, 244),
    scale: int = 2,
) -> None:
    h, w, _ = canvas.shape
    cx = x0
    for ch in text.upper():
        glyph = _FONT_5X7.get(ch, _FONT_5X7[" "])
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == "1":
                    px0 = cx + rx * scale
                    py0 = y0 + ry * scale
                    px1 = min(w, px0 + scale)
                    py1 = min(h, py0 + scale)
                    if 0 <= px0 < w and 0 <= py0 < h:
                        canvas[py0:py1, px0:px1] = color
        cx += 6 * scale


def save_rgb_jpeg(path_jpg: Path, rgb_u8: np.ndarray, quality: int = 89) -> int:
    path_jpg.parent.mkdir(parents=True, exist_ok=True)
    try:
        from PIL import Image

        im = Image.fromarray(rgb_u8, mode="RGB")
        im.save(str(path_jpg), format="JPEG", quality=quality, optimize=True)
        return path_jpg.stat().st_size
    except ImportError:
        h, w, _ = rgb_u8.shape
        srgb = rgb_u8[::-1, :, :].astype(np.float32) / 255.0
        lin = np.where(srgb <= 0.04045, srgb / 12.92, np.power((srgb + 0.055) / 1.055, 2.4))
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, :3] = lin
        img = bpy.data.images.new("_tmp_orb_sheet", width=w, height=h, alpha=False)
        img.pixels.foreach_set(rgba.reshape(-1))
        sc = bpy.context.scene
        old_vt, old_exp = sc.view_settings.view_transform, sc.view_settings.exposure
        old_fmt, old_q = sc.render.image_settings.file_format, sc.render.image_settings.quality
        try:
            sc.view_settings.view_transform = "Standard"
            sc.view_settings.exposure = 0.0
            sc.render.image_settings.file_format = "JPEG"
            sc.render.image_settings.quality = quality
            img.save_render(str(path_jpg), scene=sc)
        finally:
            sc.view_settings.view_transform = old_vt
            sc.view_settings.exposure = old_exp
            sc.render.image_settings.file_format = old_fmt
            sc.render.image_settings.quality = old_q
            bpy.data.images.remove(img)
        return path_jpg.stat().st_size


def load_png_rgb_u8(path_png: Path) -> np.ndarray:
    try:
        from PIL import Image

        with Image.open(path_png) as im:
            return np.array(im.convert("RGB"), dtype=np.uint8)
    except ImportError:
        img = bpy.data.images.load(str(path_png), check_existing=False)
        w, h = img.size[0], img.size[1]
        arr = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(arr)
        bpy.data.images.remove(img)
        rgb = arr.reshape((h, w, 4))[::-1, :, :3]
        return np.clip(rgb * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)


# ---------------------------------------------------------------------------
# Cycles OPTIX Engine & Deep-Space World Setup
# ---------------------------------------------------------------------------

def setup_cycles_optix(width: int, height: int, samples: int) -> str:
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.022
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 4
    sc.cycles.volume_bounces = 0
    sc.cycles.transparent_max_bounces = 6
    sc.cycles.sample_clamp_direct = 16.0
    sc.cycles.sample_clamp_indirect = 6.0

    used_dev = "CPU"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA", "METAL"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                gpus = [d for d in prefs.devices if d.type == dev_type]
                if gpus:
                    for d in prefs.devices:
                        d.use = (d.type == dev_type)
                    sc.cycles.device = "GPU"
                    try:
                        sc.cycles.denoiser = "OPENIMAGEDENOISE"
                    except Exception:
                        pass
                    used_dev = f"GPU/{dev_type} ({gpus[0].name})"
                    break
            except Exception:
                continue
    except Exception:
        sc.cycles.device = "CPU"

    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"

    try:
        sc.view_settings.view_transform = "AgX"
        try:
            sc.view_settings.look = "AgX - Punchy"
        except Exception:
            try:
                sc.view_settings.look = "AgX - Medium High Contrast"
            except Exception:
                pass
    except Exception:
        sc.view_settings.view_transform = "Filmic"
    sc.view_settings.exposure = 0.0
    return used_dev


def setup_space_world(theme: dict[str, Any]) -> None:
    """Deep black orbital space with crisp multi-scale pinprick stars & faint cosmic dust."""
    world = bpy.data.worlds.new("OrbitalSpaceWorld")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Fine star layer (crisp sharp pinpoints)
    vor1 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor1.inputs["Scale"].default_value = 340.0
    nt.links.new(tc.outputs["Generated"], vor1.inputs["Vector"])

    ramp1 = nt.nodes.new("ShaderNodeValToRGB")
    ramp1.color_ramp.elements[0].position = 0.0
    ramp1.color_ramp.elements[0].color = (1.0, 0.96, 0.90, 1.0)
    ramp1.color_ramp.elements[1].position = 0.062
    ramp1.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(vor1.outputs["Distance"], ramp1.inputs["Fac"])

    # Bright blue-white hero stars
    vor2 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor2.inputs["Scale"].default_value = 110.0
    nt.links.new(tc.outputs["Generated"], vor2.inputs["Vector"])

    ramp2 = nt.nodes.new("ShaderNodeValToRGB")
    ramp2.color_ramp.elements[0].position = 0.0
    ramp2.color_ramp.elements[0].color = (0.78, 0.90, 1.0, 1.0)
    ramp2.color_ramp.elements[1].position = 0.042
    ramp2.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(vor2.outputs["Distance"], ramp2.inputs["Fac"])

    # Faint galactic dust band
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.6
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Generated"], noise.inputs["Vector"])

    neb_ramp = nt.nodes.new("ShaderNodeValToRGB")
    neb_ramp.color_ramp.elements[0].position = 0.48
    neb_ramp.color_ramp.elements[0].color = (0.001, 0.0015, 0.003, 1.0)
    neb_ramp.color_ramp.elements[1].position = 0.82
    ar, ag, ab = theme["atmo_rgb"]
    neb_ramp.color_ramp.elements[1].color = (ar * 0.016, ag * 0.016, ab * 0.022, 1.0)
    nt.links.new(noise.outputs["Fac"], neb_ramp.inputs["Fac"])

    add1 = nt.nodes.new("ShaderNodeMix")
    add1.data_type = "RGBA"
    add1.blend_type = "ADD"
    add1.inputs["Factor"].default_value = 1.0
    nt.links.new(neb_ramp.outputs["Color"], add1.inputs["A"])
    nt.links.new(ramp1.outputs["Color"], add1.inputs["B"])

    add2 = nt.nodes.new("ShaderNodeMix")
    add2.data_type = "RGBA"
    add2.blend_type = "ADD"
    add2.inputs["Factor"].default_value = 1.0
    nt.links.new(add1.outputs["Result"], add2.inputs["A"])
    nt.links.new(ramp2.outputs["Color"], add2.inputs["B"])

    lp = nt.nodes.new("ShaderNodeLightPath")
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Strength"].default_value = 4.2
    nt.links.new(add2.outputs["Result"], bg_cam.inputs["Color"])

    # Very subtle space ambient for metallic specular reflections (keeps shadow contrast razor-sharp!)
    bg_amb = nt.nodes.new("ShaderNodeBackground")
    bg_amb.inputs["Color"].default_value = (0.014 + ar * 0.022, 0.016 + ag * 0.022, 0.022 + ab * 0.026, 1.0)
    bg_amb.inputs["Strength"].default_value = 0.42

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_amb.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    bpy.context.scene.world = world


def create_curved_planet(
    orbit_body: str,
    theme: dict[str, Any],
    center: tuple[float, float, float],
    radius: float,
    sun_dir: Vector,
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Creates a sweeping curved orbital planet limb with analytic solar terminator & Rayleigh halo.

    Uses an analytic Emission shader driven by `dot(Normal, sun_dir)` so ZERO station shadows
    can ever project onto the planet AND the planet glows with a razor-sharp curved horizon arc!
    """
    objs: list[bpy.types.Object] = []

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=128, v_segments=64, radius=radius)
    mesh = bpy.data.meshes.new(f"Planet_{orbit_body}")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    mat = bpy.data.materials.new(f"Mat_Planet_{orbit_body}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em_out = nt.nodes.new("ShaderNodeEmission")
    em_out.inputs["Strength"].default_value = 1.0

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # Continents / craters / ice ridges (high-detail orbital scale!)
    n_land = nt.nodes.new("ShaderNodeTexNoise")
    n_land.inputs["Scale"].default_value = 14.0 if not theme.get("lava_mode") else 18.0
    n_land.inputs["Detail"].default_value = 14.0
    n_land.inputs["Roughness"].default_value = 0.66
    n_land.inputs["Distortion"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], n_land.inputs["Vector"])

    r_land = nt.nodes.new("ShaderNodeValToRGB")
    r_land.color_ramp.elements[0].position = 0.44
    r_land.color_ramp.elements[0].color = (*theme["ocean_rgb"], 1.0)
    r_land.color_ramp.elements[1].position = 0.62
    r_land.color_ramp.elements[1].color = (*theme["highland_rgb"], 1.0)
    e_mid = r_land.color_ramp.elements.new(0.51)
    e_mid.color = (*theme["land_rgb"], 1.0)
    nt.links.new(n_land.outputs["Fac"], r_land.inputs["Fac"])

    # Crisp swirling planetary cloud strata
    n_cloud = nt.nodes.new("ShaderNodeTexNoise")
    n_cloud.inputs["Scale"].default_value = 20.0
    n_cloud.inputs["Detail"].default_value = 12.0
    n_cloud.inputs["Roughness"].default_value = 0.58
    n_cloud.inputs["Distortion"].default_value = 2.8
    nt.links.new(tc.outputs["Object"], n_cloud.inputs["Vector"])

    r_cloud = nt.nodes.new("ShaderNodeValToRGB")
    cc = float(theme.get("cloud_cover", 0.35))
    r_cloud.color_ramp.elements[0].position = max(0.38, 0.80 - cc * 0.72)
    r_cloud.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    r_cloud.color_ramp.elements[1].position = min(0.92, 0.96 - cc * 0.45)
    r_cloud.color_ramp.elements[1].color = (0.94, 0.94, 0.94, 1.0)
    nt.links.new(n_cloud.outputs["Fac"], r_cloud.inputs["Fac"])

    mix_surf = nt.nodes.new("ShaderNodeMix")
    mix_surf.data_type = "RGBA"
    mix_surf.inputs["B"].default_value = (*theme["cloud_rgb"], 1.0)
    nt.links.new(r_cloud.outputs["Color"], mix_surf.inputs["Factor"])
    nt.links.new(r_land.outputs["Color"], mix_surf.inputs["A"])

    # Analytic solar terminator: smooth N·L crescent (ZERO shadow rays from station!)
    sdir = sun_dir.normalized()
    dot_n = nt.nodes.new("ShaderNodeVectorMath")
    dot_n.operation = "DOT_PRODUCT"
    dot_n.inputs[1].default_value = (sdir.x, sdir.y, sdir.z)
    nt.links.new(geom.outputs["Normal"], dot_n.inputs[0])

    term_ramp = nt.nodes.new("ShaderNodeValToRGB")
    term_ramp.color_ramp.elements[0].position = 0.0
    term_ramp.color_ramp.elements[0].color = (0.015, 0.018, 0.025, 1.0)
    term_ramp.color_ramp.elements[1].position = 0.55
    term_ramp.color_ramp.elements[1].color = (1.15, 1.12, 1.08, 1.0)
    # Remap [-0.25, 0.85] -> [0, 1]
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.18
    mr.inputs["From Max"].default_value = 0.72
    nt.links.new(dot_n.outputs["Value"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], term_ramp.inputs["Fac"])

    lit_surf = nt.nodes.new("ShaderNodeMix")
    lit_surf.data_type = "RGBA"
    lit_surf.blend_type = "MULTIPLY"
    lit_surf.inputs["Factor"].default_value = 1.0
    nt.links.new(mix_surf.outputs["Result"], lit_surf.inputs["A"])
    nt.links.new(term_ramp.outputs["Color"], lit_surf.inputs["B"])

    # Crisp Rayleigh atmosphere Fresnel rim along the curved horizon!
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36
    rim_pow = nt.nodes.new("ShaderNodeMath")
    rim_pow.operation = "POWER"
    rim_pow.inputs[1].default_value = 3.8
    nt.links.new(lw.outputs["Facing"], rim_pow.inputs[0])

    # Modulate rim slightly by sunlit hemisphere so the limb gleams brightest on the lit arc!
    rim_mul = nt.nodes.new("ShaderNodeMath")
    rim_mul.operation = "MULTIPLY"
    nt.links.new(rim_pow.outputs["Value"], rim_mul.inputs[0])
    rim_day = nt.nodes.new("ShaderNodeMapRange")
    rim_day.inputs["From Min"].default_value = -0.35
    rim_day.inputs["From Max"].default_value = 0.45
    rim_day.inputs["To Min"].default_value = 0.25
    rim_day.inputs["To Max"].default_value = 1.65
    nt.links.new(dot_n.outputs["Value"], rim_day.inputs["Value"])
    nt.links.new(rim_day.outputs["Result"], rim_mul.inputs[1])

    rim_col = nt.nodes.new("ShaderNodeMix")
    rim_col.data_type = "RGBA"
    rim_col.inputs["A"].default_value = (0.0, 0.0, 0.0, 1.0)
    ar, ag, ab = theme["atmo_rgb"]
    rim_col.inputs["B"].default_value = (ar * 2.4, ag * 2.4, ab * 2.4, 1.0)
    nt.links.new(rim_mul.outputs["Value"], rim_col.inputs["Factor"])

    add_rim = nt.nodes.new("ShaderNodeMix")
    add_rim.data_type = "RGBA"
    add_rim.blend_type = "ADD"
    add_rim.inputs["Factor"].default_value = 1.0
    nt.links.new(lit_surf.outputs["Result"], add_rim.inputs["A"])
    nt.links.new(rim_col.outputs["Result"], add_rim.inputs["B"])

    if theme.get("lava_mode"):
        # Glowing molten tectonic magma rivers across Cinder's dark volcanic crust!
        lava_vor = nt.nodes.new("ShaderNodeTexVoronoi")
        lava_vor.feature = "DISTANCE_TO_EDGE"
        lava_vor.inputs["Scale"].default_value = 34.0
        nt.links.new(tc.outputs["Object"], lava_vor.inputs["Vector"])

        lava_ramp = nt.nodes.new("ShaderNodeValToRGB")
        lava_ramp.color_ramp.elements[0].position = 0.0
        lava_ramp.color_ramp.elements[0].color = (3.4, 0.72, 0.08, 1.0)
        lava_ramp.color_ramp.elements[1].position = 0.065
        lava_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
        nt.links.new(lava_vor.outputs["Distance"], lava_ramp.inputs["Fac"])

        add_lava = nt.nodes.new("ShaderNodeMix")
        add_lava.data_type = "RGBA"
        add_lava.blend_type = "ADD"
        add_lava.inputs["Factor"].default_value = 1.0
        nt.links.new(add_rim.outputs["Result"], add_lava.inputs["A"])
        nt.links.new(lava_ramp.outputs["Color"], add_lava.inputs["B"])
        nt.links.new(add_lava.outputs["Result"], em_out.inputs["Color"])
    else:
        nt.links.new(add_rim.outputs["Result"], em_out.inputs["Color"])

    nt.links.new(em_out.outputs["Emission"], out.inputs["Surface"])
    mesh.materials.append(mat)

    obj = bpy.data.objects.new(f"Planet_{orbit_body}", mesh)
    obj.location = center
    obj.visible_shadow = False
    obj.visible_diffuse = False  # Albedo bounce handled cleanly by dedicated PlanetAlbedoBounce sun light
    col.objects.link(obj)
    objs.append(obj)

    # Outer thin glowing atmospheric haze halo (1.018x radius)
    bm2 = bmesh.new()
    bmesh.ops.create_uvsphere(bm2, u_segments=96, v_segments=48, radius=radius * 1.018)
    mesh2 = bpy.data.meshes.new(f"PlanetAtmo_{orbit_body}")
    bm2.to_mesh(mesh2)
    bm2.free()
    for p in mesh2.polygons:
        p.use_smooth = True

    amat = bpy.data.materials.new(f"Mat_Atmo_{orbit_body}")
    amat.use_nodes = True
    ant = amat.node_tree
    ant.nodes.clear()
    aout = ant.nodes.new("ShaderNodeOutputMaterial")
    tr = ant.nodes.new("ShaderNodeBsdfTransparent")
    em = ant.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*theme["atmo_rgb"], 1.0)
    em.inputs["Strength"].default_value = theme["atmo_strength"]
    alw = ant.nodes.new("ShaderNodeLayerWeight")
    alw.inputs["Blend"].default_value = 0.45
    apow = ant.nodes.new("ShaderNodeMath")
    apow.operation = "POWER"
    apow.inputs[1].default_value = 5.2
    ant.links.new(alw.outputs["Facing"], apow.inputs[0])
    amix = ant.nodes.new("ShaderNodeMixShader")
    ant.links.new(apow.outputs["Value"], amix.inputs["Fac"])
    ant.links.new(tr.outputs["BSDF"], amix.inputs[1])
    ant.links.new(em.outputs["Emission"], amix.inputs[2])
    ant.links.new(amix.outputs["Shader"], aout.inputs["Surface"])
    mesh2.materials.append(amat)

    aobj = bpy.data.objects.new(f"PlanetAtmo_{orbit_body}", mesh2)
    aobj.location = center
    aobj.visible_shadow = False
    aobj.visible_diffuse = False
    col.objects.link(aobj)
    objs.append(aobj)

    # For Kharis deep-belt mining station, add sculpted rocky asteroids in orbital backdrop
    if orbit_body == "Kharis":
        rmat = bpy.data.materials.new("Mat_BeltAsteroid")
        rmat.use_nodes = True
        rbsdf = rmat.node_tree.nodes.get("Principled BSDF")
        if rbsdf:
            rbsdf.inputs["Base Color"].default_value = (0.16, 0.11, 0.08, 1.0)
            rbsdf.inputs["Roughness"].default_value = 0.90
        belt_rocks = [
            ((-480.0, 560.0, 150.0), 38.0, (1.25, 0.80, 0.92)),
            ((520.0, 540.0, -70.0), 46.0, (1.45, 0.88, 0.72)),
            ((-640.0, 260.0, -140.0), 32.0, (0.92, 1.32, 0.82)),
            ((460.0, -480.0, 190.0), 28.0, (1.12, 0.84, 1.18)),
            ((-360.0, -680.0, 110.0), 36.0, (1.30, 0.78, 0.96)),
            ((180.0, 760.0, 220.0), 40.0, (1.15, 0.95, 0.80)),
        ]
        for idx, (loc, rad, sc_xyz) in enumerate(belt_rocks):
            rbm = bmesh.new()
            bmesh.ops.create_icosphere(rbm, subdivisions=3, radius=rad)
            for v in rbm.verts:
                n = math.sin(v.co.x * 0.14 + idx) * math.cos(v.co.y * 0.17 - idx) * math.sin(v.co.z * 0.19 + idx * 2)
                v.co *= 1.0 + 0.25 * n
            rmesh = bpy.data.meshes.new(f"BeltRock_{idx}")
            rbm.to_mesh(rmesh)
            rbm.free()
            rmesh.materials.append(rmat)
            robj = bpy.data.objects.new(f"BeltRock_{idx}", rmesh)
            robj.location = loc
            robj.scale = sc_xyz
            col.objects.link(robj)
            objs.append(robj)

    return objs


# ---------------------------------------------------------------------------
# Real Tier-3 GLB Loader + In-Memory Slot Injector + AAA Star Citizen PBR
# ---------------------------------------------------------------------------

_GLB_INDEX_CACHE: dict[str, Path] | None = None
_ORBITAL_V3_MATS: dict[str, list[str]] | None = None


def get_orbital_v3_slot_names(mesh_id: str) -> list[str] | None:
    global _ORBITAL_V3_MATS
    if _ORBITAL_V3_MATS is None:
        _ORBITAL_V3_MATS = {}
        if ORBITAL_V3_MANIFEST.exists():
            data = json.loads(ORBITAL_V3_MANIFEST.read_text(encoding="utf-8"))
            for mod in data.get("modules", []):
                _ORBITAL_V3_MATS[mod["id"]] = list(mod.get("materials", []))
    return _ORBITAL_V3_MATS.get(mesh_id)


def resolve_glb_path(kit: str, mesh_id: str) -> Path:
    global _GLB_INDEX_CACHE
    direct = LOC_KIT_DIR / kit / f"{mesh_id}.glb"
    if direct.exists():
        return direct
    if _GLB_INDEX_CACHE is None:
        _GLB_INDEX_CACHE = {}
        for p in GEN_DIR.rglob("*.glb"):
            _GLB_INDEX_CACHE[p.stem] = p
    if mesh_id in _GLB_INDEX_CACHE:
        return _GLB_INDEX_CACHE[mesh_id]
    raise FileNotFoundError(f"GLB not found for kit={kit} mesh_id={mesh_id}")


def build_pbr_shader_for_slot(
    mat: bpy.types.Material,
    slot_name: str,
    station_class: str,
    emissive_boost: float,
) -> None:
    """Upgrades a material slot into a rich Star Citizen Cycles PBR shader with procedural micro-variation."""
    palette = CLASS_ORB3_PALETTES.get(station_class, CLASS_ORB3_PALETTES["trade_transit"])
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = None
    for n in nt.nodes:
        if n.type == "BSDF_PRINCIPLED":
            bsdf = n
            break

    # Strip Blender .001 suffix for lookup
    base_slot = slot_name.split(".")[0]
    spec = palette.get(base_slot)

    if spec is not None:
        base_rgb, metallic, roughness, em_rgb, em_str = spec
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Specular IOR Level"].default_value = 0.55

        # Subtle procedural panel micro-wear / surface variation so large hulls never look flat plastic!
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 0.45 if "hull" in base_slot or "titanium" in base_slot else 1.8
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.60
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

        # Roughness variation (+/- 0.08)
        r_map = nt.nodes.new("ShaderNodeMapRange")
        r_map.inputs["From Min"].default_value = 0.25
        r_map.inputs["From Max"].default_value = 0.75
        r_map.inputs["To Min"].default_value = max(0.04, roughness - 0.08)
        r_map.inputs["To Max"].default_value = min(0.95, roughness + 0.08)
        nt.links.new(noise.outputs["Fac"], r_map.inputs["Value"])
        nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

        # Subtle Base Color weathering modulation (92%..106%)
        c_mix = nt.nodes.new("ShaderNodeMix")
        c_mix.data_type = "RGBA"
        c_mix.inputs["A"].default_value = (base_rgb[0] * 0.86, base_rgb[1] * 0.86, base_rgb[2] * 0.86, 1.0)
        c_mix.inputs["B"].default_value = (min(1.0, base_rgb[0] * 1.08), min(1.0, base_rgb[1] * 1.08), min(1.0, base_rgb[2] * 1.08), 1.0)
        nt.links.new(noise.outputs["Fac"], c_mix.inputs["Factor"])
        nt.links.new(c_mix.outputs["Result"], bsdf.inputs["Base Color"])

        # Subtle micro-bump for aerospace machined metal / thermal foil
        if "gold_foil" in base_slot or "gunmetal" in base_slot or "hull" in base_slot or "titanium" in base_slot:
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.16 if "gold_foil" in base_slot else 0.045
            bump.inputs["Distance"].default_value = 0.03
            nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        if em_rgb is not None and em_str > 0.0:
            bsdf.inputs["Emission Color"].default_value = (*em_rgb, 1.0)
            bsdf.inputs["Emission Strength"].default_value = em_str

        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return

    # Otherwise, enhance already-embedded PBR materials (mine_v3, refinery_v3, cargo_hub_v1, outpost_interior_*, micro_kit*)
    if bsdf is None:
        return
    name_l = base_slot.lower()
    em_col_in = bsdf.inputs.get("Emission Color")
    em_str_in = bsdf.inputs.get("Emission Strength")
    is_em_name = any(
        tok in name_l
        for tok in ("emi", "glow", "neon", "laser", "plasma", "radiator", "ui_screen", "screen", "holo", "beacon", "strobe", "signage", "light")
    )
    if em_col_in is not None and em_str_in is not None:
        col = em_col_in.default_value
        has_em = (col[0] + col[1] + col[2]) > 0.04 or em_col_in.is_linked
        cur_str = float(em_str_in.default_value)
        if has_em and cur_str > 0.01:
            boost = emissive_boost * (1.45 if "radiator" in name_l or "plasma" in name_l or "laser" in name_l else 1.0)
            em_str_in.default_value = max(cur_str * boost, 3.8)
        elif is_em_name and cur_str <= 0.01:
            base = bsdf.inputs["Base Color"].default_value
            if (base[0] + base[1] + base[2]) > 0.08:
                em_col_in.default_value = (base[0], base[1], base[2], 1.0)
                em_str_in.default_value = 3.5

    # Make raw glass slots look like sleek opaque obsidian aerospace windows (no milky white glare!)
    if "glass" in name_l and not is_em_name:
        bsdf.inputs["Base Color"].default_value = (0.018, 0.032, 0.048, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.88
        bsdf.inputs["Roughness"].default_value = 0.06


def patch_zero_mat_glb_if_needed(glb_path: Path, mesh_id: str, tmp_dir: Path) -> Path:
    """If a GLB was exported with 0 materials, injects exact manifest material indices into a temp copy."""
    raw = glb_path.read_bytes()
    if len(raw) < 20 or raw[:4] != b"glTF":
        return glb_path
    jlen = struct.unpack("<I", raw[12:16])[0]
    gltf = json.loads(raw[20 : 20 + jlen].decode("utf-8"))
    if gltf.get("materials"):
        return glb_path

    # Count primitives across all meshes
    prims = [pr for m in gltf.get("meshes", []) for pr in m.get("primitives", [])]
    if not prims:
        return glb_path

    slot_names = get_orbital_v3_slot_names(mesh_id)
    mat_defs: list[dict[str, Any]] = []
    for idx, pr in enumerate(prims):
        if slot_names and idx < len(slot_names):
            sname = slot_names[idx]
        else:
            sname = GENERIC_ZERO_MAT_SLOTS[idx % len(GENERIC_ZERO_MAT_SLOTS)]
        mat_defs.append({
            "name": sname,
            "pbrMetallicRoughness": {
                "baseColorFactor": [0.5, 0.5, 0.5, 1.0],
                "metallicFactor": 0.5,
                "roughnessFactor": 0.5,
            },
        })
        pr["material"] = idx
    gltf["materials"] = mat_defs

    # Repack valid 4-byte aligned GLB binary
    new_json = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    pad_len = (4 - (len(new_json) % 4)) % 4
    new_json += b" " * pad_len
    bin_rest = raw[20 + jlen :]
    total_len = 12 + 8 + len(new_json) + len(bin_rest)
    out_bytes = (
        struct.pack("<4sII", b"glTF", 2, total_len)
        + struct.pack("<I4s", len(new_json), b"JSON")
        + new_json
        + bin_rest
    )
    patched = tmp_dir / f"patched_{mesh_id}.glb"
    patched.write_bytes(out_bytes)
    return patched


def import_glb_as_single_mesh(
    glb_path: Path,
    mesh_id: str,
    station_class: str,
    emissive_boost: float,
    tmp_dir: Path,
) -> bpy.types.Mesh:
    """Imports a Tier-3 GLB (injecting manifest material slots if stripped) and bakes into one shared Mesh
    preserving 100% of multi-material slot assignments!"""
    load_path = patch_zero_mat_glb_if_needed(glb_path, mesh_id, tmp_dir)

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(load_path))
    created = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()

    mesh_objs = [o for o in created if o.type == "MESH" and o.data is not None and len(o.data.polygons) > 0]
    if not mesh_objs:
        for o in created:
            bpy.data.objects.remove(o, do_unlink=True)
        return bpy.data.meshes.new(f"Empty_{mesh_id}")

    mat_list: list[bpy.types.Material] = []
    mat_index: dict[bpy.types.Material, int] = {}

    combined_bm = bmesh.new()
    uv_layer_dst = combined_bm.loops.layers.uv.new("UVMap")

    for obj in mesh_objs:
        src_mesh = obj.data
        local_mat_map: list[int] = []
        for m in src_mesh.materials:
            if m is None:
                local_mat_map.append(0)
                continue
            if m not in mat_index:
                build_pbr_shader_for_slot(m, m.name, station_class, emissive_boost)
                mat_index[m] = len(mat_list)
                mat_list.append(m)
            local_mat_map.append(mat_index[m])

        tmp_bm = bmesh.new()
        tmp_bm.from_mesh(src_mesh)
        bmesh.ops.transform(tmp_bm, matrix=obj.matrix_world, verts=tmp_bm.verts)

        uv_src = tmp_bm.loops.layers.uv.active
        vert_map = [combined_bm.verts.new(v.co) for v in tmp_bm.verts]

        for f in tmp_bm.faces:
            try:
                nf = combined_bm.faces.new([vert_map[v.index] for v in f.verts])
            except ValueError:
                continue
            nf.smooth = f.smooth
            if local_mat_map and 0 <= f.material_index < len(local_mat_map):
                nf.material_index = local_mat_map[f.material_index]
            if uv_src is not None:
                for l_src, l_dst in zip(f.loops, nf.loops):
                    l_dst[uv_layer_dst].uv = l_src[uv_src].uv

        tmp_bm.free()

    for o in created:
        bpy.data.objects.remove(o, do_unlink=True)

    final_mesh = bpy.data.meshes.new(f"Proto_{mesh_id}")
    # CRITICAL: Append ALL material slots BEFORE `combined_bm.to_mesh(final_mesh)` so Blender
    # preserves every polygon's exact `material_index` instead of clamping to 0!
    for m in mat_list:
        final_mesh.materials.append(m)
    combined_bm.to_mesh(final_mesh)
    combined_bm.free()
    final_mesh.update()
    return final_mesh


# ---------------------------------------------------------------------------
# Practical Station Lights & Tight Emissive Nav Beacons
# ---------------------------------------------------------------------------

def add_sun_light(
    name: str,
    direction_from: Vector,
    color: tuple[float, float, float],
    energy: float,
    angle_deg: float,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.color = color
    ld.energy = energy
    ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    lo.rotation_euler = (-direction_from.normalized()).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(lo)
    return lo


def add_area_light(
    name: str,
    loc: tuple[float, float, float],
    target: tuple[float, float, float],
    color: tuple[float, float, float],
    energy: float,
    size: float,
    col: bpy.types.Collection,
    size_y: float | None = None,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.color = color
    ld.energy = energy
    if size_y is not None:
        ld.shape = "RECTANGLE"
        ld.size = size
        ld.size_y = size_y
    else:
        ld.shape = "DISK"
        ld.size = size
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    d = (Vector(target) - Vector(loc)).normalized()
    lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    col.objects.link(lo)
    return lo


def add_station_practical_lights(
    station: dict[str, Any],
    ext_light_col: bpy.types.Collection,
    int_light_col: bpy.types.Collection,
) -> None:
    """Spawns practical Cycles point lights + tight crisp nav-strobe lenses on spire/ring tips."""
    beacon_mats: dict[tuple[float, float, float], bpy.types.Material] = {}

    def _get_beacon_mat(rgb: tuple[float, float, float]) -> bpy.types.Material:
        key = (round(rgb[0], 2), round(rgb[1], 2), round(rgb[2], 2))
        if key not in beacon_mats:
            m = bpy.data.materials.new(f"Beacon_{key[0]}_{key[1]}_{key[2]}")
            m.use_nodes = True
            nt = m.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            em = nt.nodes.new("ShaderNodeEmission")
            em.inputs["Color"].default_value = (*key, 1.0)
            em.inputs["Strength"].default_value = 45.0
            nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
            beacon_mats[key] = m
        return beacon_mats[key]

    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    beacon_mesh = bpy.data.meshes.new("NavBeaconLens")
    bm.to_mesh(beacon_mesh)
    bm.free()

    for idx, lt in enumerate(station.get("lights", [])):
        kind = str(lt.get("kind", ""))
        pos = (float(lt["x"]), float(lt["y"]), float(lt["z"]))
        col_rgb = tuple(float(c) for c in lt.get("colour", [1.0, 0.95, 0.9]))
        lumens = float(lt.get("lumens_suggested", 80000.0))
        is_int = kind.startswith("interior_")

        ld = bpy.data.lights.new(f"StLight_{idx}_{kind}", type="POINT")
        ld.color = col_rgb
        if is_int:
            # Tasteful architectural Star Citizen concourse lighting pools (sculptural contrast, ZERO blown-out white!)
            ld.energy = max(180.0, min(920.0, lumens * 0.0072))
            ld.shadow_soft_size = 0.85
            lo = bpy.data.objects.new(f"StLight_{idx}_{kind}", ld)
            lo.location = pos
            int_light_col.objects.link(lo)
        else:
            # Exterior megastructure floodlights / hangar bay guides / thermal glow
            ld.energy = max(55000.0, min(1200000.0, lumens * 3.4))
            ld.shadow_soft_size = 3.5 if "flood" in kind or "hangar" in kind else 1.2
            lo = bpy.data.objects.new(f"StLight_{idx}_{kind}", ld)
            lo.location = pos
            ext_light_col.objects.link(lo)

            # Only place crisp beacon lens on dorsal spire / flare tips (NEVER detached floating dots near drydock!)
            if kind == "flare_beacon" or (kind == "nav_strobe" and pos[2] > 60.0):
                bobj = bpy.data.objects.new(f"BeaconLens_{idx}", beacon_mesh.copy())
                bobj.data.materials.append(_get_beacon_mat(col_rgb))
                bobj.location = pos
                rad = 1.35 if kind == "flare_beacon" else 0.70
                bobj.scale = (rad, rad, rad)
                bobj.visible_shadow = False
                ext_light_col.objects.link(bobj)


# ---------------------------------------------------------------------------
# 4-View Camera Framing (Per Station Class + Auto-Bounds Safety)
# ---------------------------------------------------------------------------

def aim_camera(
    cam_obj: bpy.types.Object,
    eye: tuple[float, float, float],
    target: tuple[float, float, float],
    lens_mm: float = 35.0,
    clip_end: float = 120000.0,
    roll_deg: float = 0.0,
) -> None:
    cam_obj.location = eye
    direction = (Vector(target) - Vector(eye)).normalized()
    rot_q = direction.to_track_quat("-Z", "Y")
    if abs(roll_deg) > 1e-4:
        rot_q = rot_q @ Euler((0.0, 0.0, math.radians(roll_deg)), "XYZ").to_quaternion()
    cam_obj.rotation_euler = rot_q.to_euler()
    cam_obj.data.lens = lens_mm
    cam_obj.data.clip_start = 0.25
    cam_obj.data.clip_end = clip_end


def build_station_views(station: dict[str, Any]) -> list[dict[str, Any]]:
    """Computes 4 cinematic Star Citizen views for the given station manifest."""
    sclass = station["station_class"]
    b = station["bounds"]
    cx = 0.5 * (b["x"][0] + b["x"][1])
    cy = 0.5 * (b["y"][0] + b["y"][1])
    cz = 0.5 * (b["z"][0] + b["z"][1])
    span_x = float(b["span_x_m"])
    span_y = float(b["span_y_m"])
    span_z = float(b["span_z_m"])
    diag = math.sqrt(span_x * span_x + span_y * span_y + span_z * span_z)

    nodes_by_id = {n["node_id"]: n for n in station["structural_graph"]["nodes"]}
    rooms_by_id = {r["room_id"]: r for r in station["interior_graph"]["rooms"]}

    def _nctr(nid: str, fallback: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> tuple[float, float, float]:
        n = nodes_by_id.get(nid)
        if not n:
            return fallback
        return (
            0.5 * (n["world_min"][0] + n["world_max"][0]),
            0.5 * (n["world_min"][1] + n["world_max"][1]),
            0.5 * (n["world_min"][2] + n["world_max"][2]),
        )

    # --- VIEW 1: Dramatic 3/4 Establishing Hero Shot (Full Silhouette + Sweeping Curved Planet Limb) ---
    d1 = max(560.0, diag * 0.78)
    if sclass == "trade_transit":
        v1_eye = (cx + d1 * 0.60, cy - d1 * 0.68, cz + d1 * 0.30)
        v1_tgt = (cx - 10.0, cy + 16.0, cz - 4.0)
        v1_lens = 36.0
    elif sclass == "orbital_mining":
        v1_eye = (cx + d1 * 0.56, cy - d1 * 0.70, cz + d1 * 0.28)
        v1_tgt = (cx + 12.0, cy + 12.0, cz + 0.0)
        v1_lens = 38.0
    elif sclass == "orbital_refinery":
        v1_eye = (cx + d1 * 0.62, cy - d1 * 0.66, cz + d1 * 0.20)
        v1_tgt = (cx - 10.0, cy + 10.0, cz + 18.0)
        v1_lens = 35.0
    else:  # orbital_cargo
        v1_eye = (cx + d1 * 0.60, cy - d1 * 0.70, cz + d1 * 0.28)
        v1_tgt = (cx, cy + 12.0, cz + 2.0)
        v1_lens = 38.0

    # --- VIEW 2: Close-Up Docking Approach toward Illuminated Main Drydock / Hangar Bay ---
    if sclass == "trade_transit":
        dock = _nctr("fore_capital_drydock", (0.0, 296.0, 0.0))
        v2_eye = (dock[0] + 66.0, dock[1] + 150.0, dock[2] + 30.0)
        v2_tgt = (dock[0] - 4.0, dock[1] - 32.0, dock[2] + 2.0)
        v2_title = "02 | DOCKING APPROACH: CAPITAL DRYDOCK & LASER GUIDES"
        v2_lens = 34.0
    elif sclass == "orbital_mining":
        dock = _nctr("mining_drydock_cradle", (0.0, 220.0, 0.0))
        v2_eye = (dock[0] + 64.0, dock[1] + 144.0, dock[2] + 30.0)
        v2_tgt = (dock[0] - 6.0, dock[1] - 36.0, dock[2] + 4.0)
        v2_title = "02 | DOCKING APPROACH: FLOODLIT MINING BAY 01"
        v2_lens = 34.0
    elif sclass == "orbital_refinery":
        dock = _nctr("tanker_drydock_cradle", (0.0, 224.0, 0.0))
        v2_eye = (dock[0] + 68.0, dock[1] + 148.0, dock[2] + 32.0)
        v2_tgt = (dock[0] - 4.0, dock[1] - 40.0, dock[2] + 8.0)
        v2_title = "02 | DOCKING APPROACH: TANKER DRYDOCK & THERMAL CORE"
        v2_lens = 34.0
    else:  # orbital_cargo
        dock = _nctr("freight_drydock_cradle", (0.0, 224.0, 0.0))
        v2_eye = (dock[0] + 72.0, dock[1] + 146.0, dock[2] + 34.0)
        v2_tgt = (dock[0] - 6.0, dock[1] - 36.0, dock[2] + 4.0)
        v2_title = "02 | DOCKING APPROACH: FREIGHT DRYDOCK & GANTRY DECKS"
        v2_lens = 34.0

    # --- VIEW 3: Mid-Range Architectural Hero Detail Shot ---
    if sclass == "trade_transit":
        v3_eye = (210.0, -185.0, 96.0)
        v3_tgt = (8.0, 10.0, 14.0)
        v3_title = "03 | HERO DETAIL: AXIAL COMMAND CORE, RING & RADIATORS"
        v3_lens = 36.0
    elif sclass == "orbital_mining":
        crusher = _nctr("ore_crusher_monolith", (128.0, 0.0, 15.0))
        v3_eye = (crusher[0] + 140.0, crusher[1] - 165.0, crusher[2] + 48.0)
        v3_tgt = (crusher[0] + 14.0, crusher[1] + 8.0, crusher[2] - 14.0)
        v3_title = "03 | HERO DETAIL: DOUBLE-CHORD ANCHOR BOOM, CRUSHER & HOIST"
        v3_lens = 36.0
    elif sclass == "orbital_refinery":
        v3_eye = (210.0, -210.0, 132.0)
        v3_tgt = (14.0, 0.0, 62.0)
        v3_title = "03 | HERO DETAIL: 150M DISTILLATION STACK, SMELTER & THERMAL SAILS"
        v3_lens = 34.0
    else:  # orbital_cargo
        vault = _nctr("container_vault_east", (125.0, 0.0, 0.0))
        v3_eye = (vault[0] + 145.0, vault[1] - 155.0, vault[2] + 68.0)
        v3_tgt = (vault[0] - 8.0, vault[1] + 8.0, vault[2] - 2.0)
        v3_title = "03 | HERO DETAIL: CONTAINER VAULT, MIRRORED CRANES & ZERO-G DECK"
        v3_lens = 36.0

    # --- VIEW 4: Eye-Level Walkable Pressurized Interior Concourse (Guaranteed-clear central walkable spine!) ---
    if sclass == "trade_transit":
        # 36m x 22m x 14m Galleria Concourse: Y in [-3.0, +3.0] is 100% prop-free!
        # Frames BOTH left & right rows of 16 promenade MicroKit stations, grand stair & vaulted arches!
        v4_eye = (-12.4, -1.6, 2.35)
        v4_tgt = (10.5, 2.2, 2.90)
        v4_lens = 24.0
        v4_title = "04 | PRESSURIZED INTERIOR: GALLERIA CONCOURSE & PROMENADE"
    elif sclass == "orbital_mining":
        # 28m x 16m x 10m Mining Engineering Bay: Y in [-1.7, +1.7] is 100% prop-free!
        # Frames welding bots, armor workbenches, thruster service cradle, gantry & overhead trusses!
        v4_eye = (-10.2, -0.7, 2.15)
        v4_tgt = (9.5, 1.3, 2.45)
        v4_lens = 24.0
        v4_title = "04 | PRESSURIZED INTERIOR: MINING ENGINEERING CONCOURSE"
    elif sclass == "orbital_refinery":
        # 25m x 40m x 18m Smelter & Refinery Ops Hall: X in [-4.2, +4.2] is 100% prop-free!
        # Sweeps down the vaulted industrial hall & glowing pipe catwalks framing both flanking prop bays!
        v4_eye = (-2.4, -12.5, 2.45)
        v4_tgt = (6.8, 9.5, 3.65)
        v4_lens = 24.0
        v4_title = "04 | PRESSURIZED INTERIOR: SMELTER & REFINERY OPS CONCOURSE"
    else:  # orbital_cargo
        # 26m x 44m x 16m Intermodal Sorting Warehouse: X in [-4.4, +4.4] is 100% prop-free!
        # Frames stacked ISO freight racks, suspended overhead container, boarding gantry & scanner bays!
        v4_eye = (-2.4, -13.5, 2.55)
        v4_tgt = (7.4, 9.5, 3.85)
        v4_lens = 24.0
        v4_title = "04 | PRESSURIZED INTERIOR: CARGO SORTING & DISPATCH CONCOURSE"

    return [
        {
            "id": "v1_hero",
            "title": f"01 | ESTABLISHING HERO 3/4 ({int(span_x)}X{int(span_y)}X{int(span_z)}M)",
            "mode": "exterior",
            "eye": v1_eye,
            "target": v1_tgt,
            "lens": v1_lens,
            "roll": -2.0,
        },
        {
            "id": "v2_docking",
            "title": v2_title,
            "mode": "exterior",
            "eye": v2_eye,
            "target": v2_tgt,
            "lens": v2_lens,
            "roll": 2.0,
        },
        {
            "id": "v3_detail",
            "title": v3_title,
            "mode": "exterior",
            "eye": v3_eye,
            "target": v3_tgt,
            "lens": v3_lens,
            "roll": -1.5,
        },
        {
            "id": "v4_interior",
            "title": v4_title,
            "mode": "interior",
            "eye": v4_eye,
            "target": v4_tgt,
            "lens": v4_lens,
            "roll": 0.0,
        },
    ]


# ---------------------------------------------------------------------------
# Station Assembly & 2x2 Showcase Sheet Rendering
# ---------------------------------------------------------------------------

def render_station_showcase(
    station_id: str,
    out_dir: Path,
    width: int,
    height: int,
    samples: int,
    pass_label: str,
) -> Path:
    t0 = time.time()
    station_path = STATIONS_DIR / f"{station_id}.json"
    station = json.loads(station_path.read_text(encoding="utf-8"))
    sclass = station["station_class"]
    orbit_body = station.get("orbit_body", "Arden")
    theme = PLANET_THEMES.get(orbit_body, PLANET_THEMES["Arden"])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    dev_desc = setup_cycles_optix(width, height, samples)
    setup_space_world(theme)

    sc = bpy.context.scene
    ext_col = bpy.data.collections.new("Exterior")
    int_col = bpy.data.collections.new("Interior")
    env_col = bpy.data.collections.new("SpaceBackdrop")
    ext_light_col = bpy.data.collections.new("ExteriorLights")
    int_light_col = bpy.data.collections.new("InteriorLights")
    for c in (ext_col, int_col, env_col, ext_light_col, int_light_col):
        sc.collection.children.link(c)

    proto_cache: dict[str, bpy.types.Mesh] = {}
    nodes = station["structural_graph"]["nodes"]
    em_boost = float(theme.get("emissive_boost", 4.2))

    with tempfile.TemporaryDirectory(prefix=f"orb_show_{station_id}_") as tmp_dir_s:
        tmp_dir = Path(tmp_dir_s)

        # 1. Load every unique Tier-3 GLB once (with exact multi-material restoration) and instantiate EVERY node!
        for n in nodes:
            mid = n["mesh_id"]
            kit = n["kit"]
            if mid not in proto_cache:
                glb_path = resolve_glb_path(kit, mid)
                proto_cache[mid] = import_glb_as_single_mesh(glb_path, mid, sclass, em_boost, tmp_dir)

            obj = bpy.data.objects.new(n["node_id"], proto_cache[mid])
            pos = n["pos"]
            yaw, pitch, roll = n["rot_deg"]
            sc_val = float(n["scale"])
            obj.location = (float(pos[0]), float(pos[1]), float(pos[2]))
            obj.rotation_mode = "XYZ"
            obj.rotation_euler = Euler((math.radians(roll), math.radians(pitch), math.radians(yaw)), "XYZ")
            obj.scale = (sc_val, sc_val, sc_val)

            if n["layer"] in ("exterior_structural", "pad_equipment"):
                ext_col.objects.link(obj)
            else:
                int_col.objects.link(obj)

        print(
            f"[{station_id}] Loaded {len(proto_cache)} unique Tier-3 GLBs -> {len(nodes)} placed instances "
            f"({time.time() - t0:.1f}s, {dev_desc})",
            flush=True,
        )

        # 2. Star Citizen Orbital Lighting Rig + Sweeping Curved Planet Limb (Upper 60% = deep starry space!)
        sun_dir = Vector((0.76, -0.34, 0.55)).normalized()
        create_curved_planet(
            orbit_body=orbit_body,
            theme=theme,
            # Positioned so the glowing curved Rayleigh horizon arc cuts across the lower-mid ~48% of
            # View 1 while dorsal spires, distillation towers & upper wings silhouette against starry void!
            center=(-16400.0, 16200.0, -16800.0),
            radius=13000.0,
            sun_dir=sun_dir,
            col=env_col,
        )

        # Razor-sharp solar key light
        add_sun_light(
            "SolarKey",
            direction_from=sun_dir,
            color=theme["sun_rgb"],
            energy=theme["sun_energy"],
            angle_deg=0.55,
            col=ext_light_col,
        )
        # Subtle upward planetary albedo bounce from curved horizon below
        add_sun_light(
            "PlanetAlbedoBounce",
            direction_from=Vector((-0.60, 0.54, -0.58)),
            color=theme["bounce_rgb"],
            energy=theme["bounce_energy"],
            angle_deg=28.0,
            col=ext_light_col,
        )
        # Cool subtle rim kicker separating dark gunmetal silhouettes from space void
        add_sun_light(
            "SpaceRimKicker",
            direction_from=Vector((-0.42, -0.82, 0.38)),
            color=(0.74, 0.86, 1.0),
            energy=0.72,
            angle_deg=14.0,
            col=ext_light_col,
        )

        # Practical station JSON lights
        add_station_practical_lights(station, ext_light_col, int_light_col)

        # Moody, sculptural Star Citizen architectural ceiling light pools inside main concourse (View 4!)
        hall = next(r for r in station["interior_graph"]["rooms"] if r["room_id"] == "int_concourse_main")
        hw, hd, hh = hall["walkable_width_m"], hall["walkable_depth_m"], hall["ceiling_height_m"]
        int_rgb = tuple(station["lighting_profile"]["interior_rgb"])
        acc_rgb = tuple(station["lighting_profile"]["exterior_accent_rgb"])
        ceil_z = min(hh - 1.4, 7.6)
        for fx, fy in ((-0.28, -0.22), (0.0, 0.0), (0.28, 0.22), (-0.26, 0.22), (0.26, -0.22)):
            add_area_light(
                f"IntCeil_{fx}_{fy}",
                loc=(hw * fx, hd * fy, ceil_z),
                target=(hw * fx, hd * fy, 0.0),
                color=int_rgb,
                energy=740.0,
                size=4.2,
                size_y=1.8,
                col=int_light_col,
            )
        # Crisp colored architectural grazing uplights along concourse walls & prop alcoves
        for sx in (-1.0, 1.0):
            add_area_light(
                f"IntAccent_{sx}",
                loc=(sx * (hw * 0.34), 0.0, 3.0),
                target=(0.0, 0.0, 2.0),
                color=acc_rgb,
                energy=320.0,
                size=6.0,
                size_y=1.0,
                col=int_light_col,
            )

        # 3. Render all 4 views
        cam_data = bpy.data.cameras.new("ShowcaseCam")
        cam_obj = bpy.data.objects.new("ShowcaseCam", cam_data)
        sc.collection.objects.link(cam_obj)
        sc.camera = cam_obj

        views = build_station_views(station)
        rendered_panels: list[tuple[str, np.ndarray]] = []

        for v in views:
            is_ext = (v["mode"] == "exterior")
            ext_col.hide_render = not is_ext
            ext_light_col.hide_render = not is_ext
            int_col.hide_render = is_ext
            int_light_col.hide_render = is_ext
            env_col.hide_render = not is_ext

            sc.cycles.samples = samples if is_ext else max(samples, 64)
            sc.view_settings.exposure = 0.08 if is_ext else 0.22

            aim_camera(
                cam_obj,
                eye=v["eye"],
                target=v["target"],
                lens_mm=float(v["lens"]),
                roll_deg=float(v.get("roll", 0.0)),
            )

            out_png = tmp_dir / f"{v['id']}.png"
            sc.render.filepath = str(out_png)
            vt0 = time.time()
            bpy.ops.render.render(write_still=True)
            print(f"  [{station_id}] Rendered {v['id']} in {time.time() - vt0:.1f}s", flush=True)
            rendered_panels.append((v["title"], load_png_rgb_u8(out_png)))

    # 4. Stitch crisp 2x2 Hero Contact Sheet
    pad = 10
    hdr_h = 68
    sub_h = 30
    sheet_w = pad + 2 * (width + pad)
    sheet_h = hdr_h + pad + 2 * (sub_h + height + pad)
    canvas = np.full((sheet_h, sheet_w, 3), (10, 13, 18), dtype=np.uint8)
    canvas[:hdr_h, :, :] = (16, 21, 30)
    accent_u8 = theme["label_accent"]
    canvas[hdr_h - 3 : hdr_h, :, :] = accent_u8

    c = station["counts"]
    b = station["bounds"]
    title_line = f"{station['title']}  |  {station['station_class_label']}  |  {pass_label}"
    meta_line = (
        f"ORBIT: {orbit_body} | FACTION: {station['faction']} | "
        f"SPAN: {int(b['span_x_m'])}X{int(b['span_y_m'])}X{int(b['span_z_m'])}M | "
        f"EXT: {c['exterior_structural']} | ROOMS: {c['interior_rooms']} | PROPS: {c['interior_props']} | "
        f"PADS: {c['pads']} | TRIS: {c['total_instanced_tris'] / 1e6:.2f}M"
    )
    draw_text(canvas, 18, 12, title_line, color=accent_u8, scale=3)
    draw_text(canvas, 18, 42, meta_line, color=(208, 218, 230), scale=2)

    for idx, (v_title, img_rgb) in enumerate(rendered_panels):
        row = idx // 2
        col_i = idx % 2
        x0 = pad + col_i * (width + pad)
        y0 = hdr_h + pad + row * (sub_h + height + pad)
        canvas[y0 : y0 + sub_h, x0 : x0 + width] = (20, 26, 36)
        canvas[y0 : y0 + sub_h, x0 : x0 + 5] = accent_u8
        draw_text(canvas, x0 + 14, y0 + 8, v_title, color=(232, 238, 246), scale=2)
        canvas[y0 + sub_h : y0 + sub_h + height, x0 : x0 + width] = img_rgb

    out_name = OUTPUT_FILENAMES.get(station_id, f"{station_id}_showcase.jpg")
    out_jpg = out_dir / out_name
    sz = save_rgb_jpeg(out_jpg, canvas, quality=89)
    print(
        f"[{station_id}] Saved 2x2 showcase {out_jpg} ({sz / 1024:.0f} KB) in {time.time() - t0:.1f}s total",
        flush=True,
    )
    return out_jpg


def _parse_args() -> argparse.Namespace:
    raw = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--stations", default=",".join(DEFAULT_STATIONS))
    p.add_argument("--out-dir", default=str(GEN_DIR / "orbital_station_showcase"))
    p.add_argument("--samples", type=int, default=40)
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--height", type=int, default=720)
    p.add_argument("--pass-label", default="PASS 2")
    return p.parse_args(raw)


def main() -> int:
    args = _parse_args()
    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = PROJECT_ROOT / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    stations = [s.strip() for s in args.stations.split(",") if s.strip()]
    for sid in stations:
        render_station_showcase(
            station_id=sid,
            out_dir=out_dir,
            width=args.width,
            height=args.height,
            samples=args.samples,
            pass_label=args.pass_label,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
