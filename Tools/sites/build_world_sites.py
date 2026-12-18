#!/usr/bin/env python3
"""Generates the named modular-kit settlements and orbital stations (`world_*.json`) for Helion's
previously-unsettled worlds and the 9 outer star systems, importing `sitegen` cleanly without modifying it.

    python3 Tools/sites/build_world_sites.py [--out DIR] [--blocks DIR] [--only name,name]

Outputs 16 validated site JSONs under SourceAssets/generated/sites/:
  - 4 dedicated Helion world settlements with biome-native palette overlays:
      world_frosthold.json  (Hale — ice moon, mining_camp, wealth 1)
      world_sunreach.json   (Kharis — desert world, starport, wealth 3)
      world_highspire.json  (Vesper — alpine moon, town, wealth 2)
      world_tidewatch.json  (Pelagos — ocean archipelago, refinery, wealth 2)
  - 8 reusable outer-system surface settlements (world_port_00 .. world_port_07)
      spanning outpost, mining_camp, refinery, trade_post, town, starport across wealth 0..3
  - 4 reusable outer-system orbital stations (world_station_00 .. world_station_03)
      kind "station", in_orbit True, wealth 0..3 with distinct orbital hull palettes
"""

import copy
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import sitegen  # noqa: E402

surf = sitegen.surf

# Emissive sign / beacon colours (nits, matching sitegen's physical range)
GLOW_AMBER = (12000.0, 5600.0, 700.0)
GLOW_GOLD = (11200.0, 7400.0, 1800.0)
GLOW_CYAN = (700.0, 9400.0, 10200.0)
GLOW_SEA_CYAN = (600.0, 9600.0, 9400.0)
GLOW_ICE_BLUE = (2400.0, 7800.0, 11500.0)
GLOW_WARM_WHITE = (9200.0, 8200.0, 6200.0)
GLOW_CRISP_WHITE = (7600.0, 8200.0, 9000.0)
GLOW_EMERALD = (900.0, 9600.0, 3200.0)
GLOW_ORANGE = (12500.0, 4200.0, 500.0)

WARM_WINDOW = (3200.0, 2200.0, 1050.0)
COOL_WINDOW = (2100.0, 2600.0, 3200.0)
GOLD_WINDOW = (3400.0, 2500.0, 1200.0)


def _merge_roles(base_palette, overrides):
    """Return a deep copy of base_palette with role-level overrides merged cleanly."""
    merged = copy.deepcopy(base_palette)
    for role, spec in overrides.items():
        merged[role] = copy.deepcopy(spec)
    return merged


def apply_palette_theme(report, theme):
    """Overlay a biome or hull palette theme onto every palette present in `report['palettes']`.

    `theme` is a dict mapping either an exact palette name (e.g. 'plaza_bronze') or a family prefix
    ('hab', 'plaza', 'tower', 'works', 'ground', 'street', 'station_hull', '*') to role overrides.
    Prefix lookup order: exact name -> '*' fallback merged with prefix -> exact name wins.
    """
    if not theme:
        return
    common = theme.get("*", {})
    for pal_name, pal_roles in list(report["palettes"].items()):
        overrides = {}
        if common:
            overrides.update(common)
        prefix = pal_name if pal_name == "station_hull" else pal_name.split("_", 1)[0]
        if prefix in theme:
            overrides.update(theme[prefix])
        if pal_name in theme:
            overrides.update(theme[pal_name])
        if overrides:
            report["palettes"][pal_name] = _merge_roles(pal_roles, overrides)


# ----------------------------------------------------------------------------------------------
# Biome-native & orbital hull palette themes
# ----------------------------------------------------------------------------------------------

# 1. FROSTHOLD (Hale — Brannoch's ice moon): crisp arctic blue-white / slate / amber-beacon
THEME_FROSTHOLD = {
    "*": {
        "k_window": surf((0.36, 0.28, 0.16), 0.0, 0.38, glow=WARM_WINDOW),
        "k_frame": surf((0.06, 0.075, 0.095), 0.72, 0.45),
        "k_trim": surf((0.20, 0.24, 0.29), 0.75, 0.38),
    },
    "hab_grey": {
        "k_wall": surf((0.64, 0.70, 0.76), 0.22, 0.42),
        "k_wall2": surf((0.11, 0.14, 0.19), 0.42, 0.48),
        "k_accent": surf((0.78, 0.35, 0.03), 0.12, 0.42),
        "k_roof": surf((0.46, 0.52, 0.59), 0.30, 0.48),
        "k_sign": surf((0, 0, 0), glow=GLOW_AMBER),
    },
    "hab_teal": {
        "k_wall": surf((0.22, 0.29, 0.37), 0.30, 0.46),
        "k_wall2": surf((0.07, 0.095, 0.13), 0.48, 0.50),
        "k_accent": surf((0.76, 0.38, 0.04), 0.12, 0.44),
        "k_roof": surf((0.34, 0.40, 0.48), 0.32, 0.50),
        "k_sign": surf((0, 0, 0), glow=GLOW_AMBER),
    },
    "hab_olive": {
        "k_wall": surf((0.46, 0.53, 0.60), 0.25, 0.45),
        "k_wall2": surf((0.10, 0.13, 0.17), 0.45, 0.50),
        "k_accent": surf((0.72, 0.30, 0.03), 0.15, 0.44),
        "k_roof": surf((0.36, 0.42, 0.48), 0.32, 0.50),
        "k_sign": surf((0, 0, 0), glow=GLOW_ICE_BLUE),
    },
    "hab_dust": {
        "k_wall": surf((0.32, 0.37, 0.44), 0.32, 0.48),
        "k_wall2": surf((0.08, 0.10, 0.14), 0.48, 0.52),
        "k_accent": surf((0.80, 0.38, 0.03), 0.12, 0.42),
        "k_roof": surf((0.26, 0.31, 0.38), 0.35, 0.52),
        "k_sign": surf((0, 0, 0), glow=GLOW_AMBER),
    },
    "works": {
        "k_wall": surf((0.48, 0.54, 0.61), 0.35, 0.46),
        "k_wall2": surf((0.10, 0.13, 0.17), 0.50, 0.48),
        "k_tank": surf((0.60, 0.66, 0.72), 0.28, 0.42),
        "k_pipe": surf((0.18, 0.22, 0.28), 0.72, 0.42),
        "k_accent": surf((0.82, 0.36, 0.03), 0.12, 0.42),
        "k_sign": surf((0, 0, 0), glow=GLOW_AMBER),
    },
    "ground": {
        "k_base": surf((0.052, 0.062, 0.075), 0.0, 0.80),
        "k_base2": surf((0.020, 0.025, 0.032), 0.0, 0.88),
        "k_sign": surf((0, 0, 0), glow=GLOW_AMBER),
    },
    "street": {
        "k_wall": surf((0.52, 0.58, 0.65), 0.32, 0.45),
        "k_wall2": surf((0.11, 0.14, 0.18), 0.45, 0.48),
        "k_accent": surf((0.80, 0.36, 0.03), 0.12, 0.42),
        "k_sign": surf((0, 0, 0), glow=GLOW_AMBER),
    },
}

# 2. SUNREACH (Kharis — Desert world): sunlit sandstone / ochre / bronze / ivory towering exchange
THEME_SUNREACH = {
    "*": {
        "k_window": surf((0.38, 0.30, 0.17), 0.0, 0.36, glow=GOLD_WINDOW),
    },
    "hab_white": {
        "k_wall": surf((0.70, 0.63, 0.50), 0.06, 0.45),
        "k_wall2": surf((0.20, 0.15, 0.10), 0.35, 0.48),
        "k_frame": surf((0.14, 0.10, 0.07), 0.72, 0.38),
        "k_trim": surf((0.52, 0.36, 0.14), 0.92, 0.28),
        "k_accent": surf((0.64, 0.32, 0.05), 0.15, 0.42),
        "k_roof": surf((0.52, 0.44, 0.32), 0.10, 0.55),
        "k_sign": surf((0, 0, 0), glow=GLOW_GOLD),
    },
    "plaza_sand": {
        "k_wall": surf((0.58, 0.45, 0.28), 0.0, 0.56),
        "k_wall2": surf((0.14, 0.10, 0.07), 0.32, 0.48),
        "k_frame": surf((0.12, 0.09, 0.06), 0.75, 0.36),
        "k_trim": surf((0.54, 0.37, 0.13), 0.95, 0.28),
        "k_accent": surf((0.05, 0.26, 0.24), 0.20, 0.38),
        "k_roof": surf((0.42, 0.33, 0.22), 0.05, 0.65),
        "k_sign": surf((0, 0, 0), glow=GLOW_GOLD),
    },
    "plaza_bronze": {
        "k_wall": surf((0.30, 0.20, 0.11), 0.62, 0.36),
        "k_wall2": surf((0.07, 0.05, 0.038), 0.55, 0.42),
        "k_frame": surf((0.08, 0.06, 0.04), 0.85, 0.32),
        "k_trim": surf((0.62, 0.43, 0.14), 1.0, 0.25),
        "k_accent": surf((0.56, 0.22, 0.05), 0.22, 0.38),
        "k_roof": surf((0.20, 0.14, 0.08), 0.45, 0.46),
        "k_sign": surf((0, 0, 0), glow=GLOW_AMBER),
    },
    "plaza_white": {
        "k_wall": surf((0.72, 0.66, 0.54), 0.06, 0.40),
        "k_wall2": surf((0.22, 0.17, 0.12), 0.35, 0.46),
        "k_frame": surf((0.16, 0.12, 0.08), 0.75, 0.36),
        "k_trim": surf((0.54, 0.38, 0.15), 0.95, 0.28),
        "k_accent": surf((0.66, 0.38, 0.06), 0.18, 0.38),
        "k_roof": surf((0.56, 0.49, 0.38), 0.08, 0.52),
        "k_sign": surf((0, 0, 0), glow=GLOW_WARM_WHITE),
    },
    "tower_ivory": {
        "k_wall": surf((0.70, 0.63, 0.50), 0.14, 0.36),
        "k_wall2": surf((0.18, 0.14, 0.10), 0.45, 0.42),
        "k_frame": surf((0.15, 0.11, 0.07), 0.80, 0.32),
        "k_trim": surf((0.60, 0.43, 0.16), 0.94, 0.26),
        "k_accent": surf((0.68, 0.36, 0.05), 0.25, 0.36),
        "k_roof": surf((0.48, 0.41, 0.31), 0.18, 0.48),
        "k_sign": surf((0, 0, 0), glow=GLOW_GOLD),
    },
    "tower_obsidian": {
        "k_wall": surf((0.20, 0.15, 0.11), 0.58, 0.32),
        "k_wall2": surf((0.06, 0.048, 0.038), 0.60, 0.38),
        "k_frame": surf((0.08, 0.06, 0.042), 0.88, 0.28),
        "k_trim": surf((0.58, 0.40, 0.14), 0.96, 0.24),
        "k_accent": surf((0.66, 0.32, 0.05), 0.28, 0.34),
        "k_roof": surf((0.15, 0.11, 0.08), 0.45, 0.44),
        "k_sign": surf((0, 0, 0), glow=GLOW_AMBER),
    },
    "tower_cobalt": {
        "k_wall": surf((0.52, 0.38, 0.20), 0.32, 0.38),
        "k_wall2": surf((0.14, 0.10, 0.065), 0.50, 0.44),
        "k_frame": surf((0.12, 0.085, 0.055), 0.82, 0.32),
        "k_trim": surf((0.60, 0.44, 0.18), 0.94, 0.26),
        "k_accent": surf((0.05, 0.28, 0.26), 0.24, 0.36),
        "k_roof": surf((0.36, 0.27, 0.16), 0.28, 0.48),
        "k_sign": surf((0, 0, 0), glow=GLOW_WARM_WHITE),
    },
    "works_white": {
        "k_wall": surf((0.62, 0.54, 0.40), 0.20, 0.46),
        "k_tank": surf((0.66, 0.58, 0.44), 0.22, 0.42),
        "k_pipe": surf((0.34, 0.24, 0.12), 0.72, 0.38),
        "k_accent": surf((0.64, 0.30, 0.05), 0.14, 0.44),
        "k_sign": surf((0, 0, 0), glow=GLOW_GOLD),
    },
    "works_grey": {
        "k_wall": surf((0.46, 0.36, 0.22), 0.32, 0.50),
        "k_tank": surf((0.52, 0.38, 0.18), 0.35, 0.46),
        "k_pipe": surf((0.26, 0.18, 0.10), 0.75, 0.40),
        "k_accent": surf((0.58, 0.24, 0.04), 0.15, 0.45),
        "k_sign": surf((0, 0, 0), glow=GLOW_AMBER),
    },
    "ground": {
        "k_base": surf((0.088, 0.072, 0.054), 0.0, 0.66),
        "k_base2": surf((0.032, 0.026, 0.020), 0.0, 0.82),
        "k_sign": surf((0, 0, 0), glow=GLOW_WARM_WHITE),
    },
    "street": {
        "k_wall": surf((0.64, 0.56, 0.42), 0.18, 0.42),
        "k_wall2": surf((0.18, 0.14, 0.10), 0.42, 0.46),
        "k_trim": surf((0.52, 0.36, 0.14), 0.90, 0.30),
        "k_accent": surf((0.64, 0.32, 0.05), 0.15, 0.42),
        "k_sign": surf((0, 0, 0), glow=GLOW_GOLD),
    },
}

# 3. HIGHSPIRE (Vesper — Brannoch's Alpine moon): alpine slate / cobalt / warm-timber-accent town
THEME_HIGHSPIRE = {
    "*": {
        "k_wood": surf((0.44, 0.23, 0.09), 0.0, 0.66),
        "k_window": surf((0.36, 0.27, 0.15), 0.0, 0.38, glow=WARM_WINDOW),
    },
    "plaza_slate": {
        "k_wall": surf((0.16, 0.19, 0.24), 0.28, 0.46),
        "k_wall2": surf((0.05, 0.06, 0.08), 0.48, 0.48),
        "k_frame": surf((0.05, 0.065, 0.09), 0.78, 0.38),
        "k_trim": surf((0.36, 0.40, 0.46), 0.82, 0.34),
        "k_accent": surf((0.46, 0.24, 0.09), 0.0, 0.62),  # warm alpine timber
        "k_roof": surf((0.11, 0.13, 0.17), 0.30, 0.56),
        "k_sign": surf((0, 0, 0), glow=GLOW_WARM_WHITE),
    },
    "plaza_sand": {
        "k_wall": surf((0.46, 0.48, 0.52), 0.06, 0.54),  # pale alpine granite
        "k_wall2": surf((0.12, 0.15, 0.21), 0.36, 0.48),
        "k_trim": surf((0.14, 0.24, 0.42), 0.65, 0.36),  # cobalt trim
        "k_accent": surf((0.48, 0.26, 0.10), 0.0, 0.60),  # warm timber accent
        "k_roof": surf((0.22, 0.25, 0.30), 0.20, 0.60),
        "k_sign": surf((0, 0, 0), glow=GLOW_ICE_BLUE),
    },
    "hab_grey": {
        "k_wall": surf((0.38, 0.41, 0.46), 0.28, 0.48),
        "k_wall2": surf((0.10, 0.12, 0.16), 0.44, 0.50),
        "k_accent": surf((0.46, 0.24, 0.09), 0.0, 0.62),
        "k_roof": surf((0.18, 0.21, 0.26), 0.32, 0.54),
        "k_sign": surf((0, 0, 0), glow=GLOW_AMBER),
    },
    "hab_white": {
        "k_wall": surf((0.60, 0.63, 0.66), 0.15, 0.44),
        "k_wall2": surf((0.12, 0.16, 0.24), 0.40, 0.48),
        "k_accent": surf((0.10, 0.24, 0.48), 0.18, 0.40),
        "k_roof": surf((0.26, 0.30, 0.36), 0.28, 0.52),
        "k_sign": surf((0, 0, 0), glow=GLOW_WARM_WHITE),
    },
    "hab_teal": {
        "k_wall": surf((0.13, 0.21, 0.34), 0.26, 0.46),  # deep alpine cobalt
        "k_wall2": surf((0.06, 0.08, 0.12), 0.45, 0.50),
        "k_accent": surf((0.48, 0.26, 0.10), 0.0, 0.60),  # warm timber
        "k_roof": surf((0.16, 0.20, 0.28), 0.30, 0.52),
        "k_sign": surf((0, 0, 0), glow=GLOW_AMBER),
    },
    "tower_cobalt": {
        "k_wall": surf((0.16, 0.25, 0.42), 0.40, 0.36),
        "k_wall2": surf((0.05, 0.08, 0.14), 0.55, 0.42),
        "k_frame": surf((0.05, 0.065, 0.09), 0.82, 0.34),
        "k_trim": surf((0.46, 0.50, 0.56), 0.90, 0.28),
        "k_accent": surf((0.50, 0.26, 0.10), 0.08, 0.52),
        "k_roof": surf((0.12, 0.17, 0.26), 0.35, 0.48),
        "k_sign": surf((0, 0, 0), glow=GLOW_CRISP_WHITE),
    },
    "tower_obsidian": {
        "k_wall": surf((0.14, 0.17, 0.23), 0.46, 0.36),
        "k_wall2": surf((0.045, 0.055, 0.08), 0.58, 0.40),
        "k_trim": surf((0.36, 0.42, 0.50), 0.88, 0.30),
        "k_accent": surf((0.10, 0.26, 0.54), 0.25, 0.36),
        "k_roof": surf((0.10, 0.12, 0.16), 0.40, 0.48),
        "k_sign": surf((0, 0, 0), glow=GLOW_ICE_BLUE),
    },
    "tower_ivory": {
        "k_wall": surf((0.58, 0.60, 0.64), 0.16, 0.40),
        "k_wall2": surf((0.14, 0.17, 0.22), 0.45, 0.44),
        "k_trim": surf((0.44, 0.48, 0.54), 0.85, 0.32),
        "k_accent": surf((0.48, 0.25, 0.09), 0.05, 0.56),
        "k_roof": surf((0.32, 0.35, 0.40), 0.25, 0.50),
        "k_sign": surf((0, 0, 0), glow=GLOW_WARM_WHITE),
    },
    "works": {
        "k_wall": surf((0.24, 0.29, 0.36), 0.35, 0.48),
        "k_tank": surf((0.44, 0.48, 0.52), 0.36, 0.46),
        "k_pipe": surf((0.16, 0.22, 0.32), 0.68, 0.44),
        "k_accent": surf((0.50, 0.26, 0.09), 0.08, 0.54),
        "k_sign": surf((0, 0, 0), glow=GLOW_WARM_WHITE),
    },
    "ground": {
        "k_base": surf((0.054, 0.060, 0.068), 0.0, 0.80),
        "k_base2": surf((0.022, 0.025, 0.030), 0.0, 0.88),
        "k_sign": surf((0, 0, 0), glow=GLOW_WARM_WHITE),
    },
    "street": {
        "k_wall": surf((0.34, 0.38, 0.44), 0.32, 0.46),
        "k_wall2": surf((0.10, 0.13, 0.18), 0.44, 0.48),
        "k_accent": surf((0.46, 0.24, 0.09), 0.05, 0.58),
        "k_sign": surf((0, 0, 0), glow=GLOW_WARM_WHITE),
    },
}

# 4. TIDEWATCH (Pelagos — Ocean archipelago world): maritime white / deep-teal / weathered-steel port
THEME_TIDEWATCH = {
    "*": {
        "k_frame": surf((0.12, 0.15, 0.17), 0.72, 0.46),
        "k_trim": surf((0.28, 0.33, 0.36), 0.72, 0.42),
    },
    "hab_white": {
        "k_wall": surf((0.68, 0.70, 0.70), 0.15, 0.42),
        "k_wall2": surf((0.05, 0.16, 0.19), 0.36, 0.46),
        "k_accent": surf((0.04, 0.26, 0.28), 0.18, 0.40),
        "k_roof": surf((0.44, 0.49, 0.51), 0.30, 0.48),
        "k_sign": surf((0, 0, 0), glow=GLOW_SEA_CYAN),
    },
    "hab_teal": {
        "k_wall": surf((0.05, 0.22, 0.25), 0.28, 0.45),
        "k_wall2": surf((0.08, 0.10, 0.12), 0.52, 0.50),
        "k_accent": surf((0.68, 0.26, 0.04), 0.12, 0.44),  # marine buoy orange
        "k_roof": surf((0.24, 0.30, 0.33), 0.40, 0.50),
        "k_sign": surf((0, 0, 0), glow=GLOW_SEA_CYAN),
    },
    "hab_grey": {
        "k_wall": surf((0.34, 0.38, 0.41), 0.52, 0.52),  # weathered marine steel
        "k_wall2": surf((0.06, 0.14, 0.17), 0.44, 0.50),
        "k_accent": surf((0.04, 0.25, 0.28), 0.18, 0.42),
        "k_roof": surf((0.26, 0.30, 0.33), 0.48, 0.52),
        "k_sign": surf((0, 0, 0), glow=GLOW_SEA_CYAN),
    },
    "plaza_sand": {
        "k_wall": surf((0.66, 0.69, 0.69), 0.12, 0.42),  # maritime white concrete
        "k_wall2": surf((0.05, 0.17, 0.20), 0.38, 0.45),
        "k_trim": surf((0.32, 0.36, 0.39), 0.78, 0.38),
        "k_accent": surf((0.04, 0.28, 0.30), 0.20, 0.38),
        "k_roof": surf((0.42, 0.46, 0.48), 0.25, 0.50),
        "k_sign": surf((0, 0, 0), glow=GLOW_SEA_CYAN),
    },
    "plaza_slate": {
        "k_wall": surf((0.07, 0.20, 0.23), 0.36, 0.45),
        "k_wall2": surf((0.07, 0.09, 0.11), 0.55, 0.48),
        "k_trim": surf((0.34, 0.39, 0.42), 0.78, 0.40),
        "k_accent": surf((0.70, 0.28, 0.04), 0.15, 0.42),
        "k_roof": surf((0.18, 0.23, 0.26), 0.42, 0.50),
        "k_sign": surf((0, 0, 0), glow=GLOW_CRISP_WHITE),
    },
    "works_white": {
        "k_wall": surf((0.62, 0.66, 0.67), 0.22, 0.44),
        "k_tank": surf((0.66, 0.70, 0.70), 0.20, 0.40),
        "k_pipe": surf((0.26, 0.31, 0.34), 0.68, 0.46),
        "k_accent": surf((0.04, 0.26, 0.29), 0.18, 0.42),
        "k_sign": surf((0, 0, 0), glow=GLOW_SEA_CYAN),
    },
    "works_grey": {
        "k_wall": surf((0.35, 0.40, 0.43), 0.50, 0.50),
        "k_tank": surf((0.56, 0.60, 0.62), 0.36, 0.46),
        "k_pipe": surf((0.22, 0.27, 0.30), 0.72, 0.46),
        "k_accent": surf((0.70, 0.27, 0.04), 0.14, 0.44),
        "k_sign": surf((0, 0, 0), glow=GLOW_SEA_CYAN),
    },
    "works_green": {
        "k_wall": surf((0.07, 0.23, 0.26), 0.34, 0.46),
        "k_tank": surf((0.10, 0.28, 0.31), 0.30, 0.44),
        "k_pipe": surf((0.36, 0.41, 0.44), 0.68, 0.44),
        "k_accent": surf((0.68, 0.30, 0.04), 0.14, 0.42),
        "k_sign": surf((0, 0, 0), glow=GLOW_SEA_CYAN),
    },
    "ground": {
        "k_base": surf((0.048, 0.056, 0.062), 0.0, 0.78),
        "k_base2": surf((0.018, 0.023, 0.027), 0.0, 0.88),
        "k_sign": surf((0, 0, 0), glow=GLOW_SEA_CYAN),
    },
    "street": {
        "k_wall": surf((0.56, 0.60, 0.62), 0.28, 0.46),
        "k_wall2": surf((0.08, 0.14, 0.17), 0.45, 0.48),
        "k_accent": surf((0.04, 0.26, 0.29), 0.18, 0.42),
        "k_sign": surf((0, 0, 0), glow=GLOW_SEA_CYAN),
    },
}

# Reusable outer-system orbital station hull themes (wealth 0..3)
THEME_STATION_SCRAPYARD = {
    "*": {
        "k_window": surf((0.36, 0.22, 0.12), 0.0, 0.42, glow=WARM_WINDOW),
    },
    "hab": {
        "k_wall": surf((0.26, 0.15, 0.09), 0.48, 0.64),
        "k_wall2": surf((0.08, 0.065, 0.055), 0.58, 0.62),
        "k_frame": surf((0.055, 0.048, 0.042), 0.78, 0.56),
        "k_trim": surf((0.18, 0.14, 0.10), 0.66, 0.54),
        "k_accent": surf((0.72, 0.34, 0.03), 0.16, 0.52),
        "k_roof": surf((0.16, 0.11, 0.08), 0.52, 0.62),
        "k_sign": surf((0, 0, 0), glow=GLOW_ORANGE),
    },
    "works": {
        "k_wall": surf((0.24, 0.14, 0.08), 0.46, 0.66),
        "k_tank": surf((0.32, 0.20, 0.10), 0.42, 0.62),
        "k_pipe": surf((0.16, 0.12, 0.09), 0.68, 0.58),
        "k_accent": surf((0.76, 0.42, 0.03), 0.14, 0.52),
        "k_sign": surf((0, 0, 0), glow=GLOW_AMBER),
    },
    "ground": {
        "k_base": surf((0.050, 0.044, 0.038), 0.12, 0.82),
        "k_base2": surf((0.020, 0.018, 0.016), 0.15, 0.88),
    },
    "street": {
        "k_wall": surf((0.28, 0.20, 0.14), 0.45, 0.62),
        "k_accent": surf((0.72, 0.34, 0.03), 0.15, 0.52),
        "k_sign": surf((0, 0, 0), glow=GLOW_AMBER),
    },
}

THEME_STATION_VANGUARD = {
    "*": {
        "k_window": surf((0.26, 0.32, 0.38), 0.0, 0.38, glow=COOL_WINDOW),
    },
    "station_hull": {
        "k_wall": surf((0.26, 0.29, 0.33), 0.62, 0.40),
        "k_wall2": surf((0.07, 0.08, 0.10), 0.68, 0.44),
        "k_frame": surf((0.05, 0.055, 0.065), 0.88, 0.36),
        "k_trim": surf((0.34, 0.37, 0.41), 0.85, 0.32),
        "k_accent": surf((0.74, 0.24, 0.03), 0.18, 0.40),
        "k_roof": surf((0.16, 0.18, 0.21), 0.58, 0.46),
        "k_sign": surf((0, 0, 0), glow=GLOW_AMBER),
    },
    "works": {
        "k_wall": surf((0.28, 0.31, 0.34), 0.55, 0.44),
        "k_tank": surf((0.40, 0.42, 0.44), 0.48, 0.44),
        "k_pipe": surf((0.20, 0.22, 0.25), 0.76, 0.40),
        "k_accent": surf((0.74, 0.26, 0.03), 0.16, 0.42),
        "k_sign": surf((0, 0, 0), glow=GLOW_AMBER),
    },
    "ground": {
        "k_base": surf((0.054, 0.058, 0.064), 0.15, 0.78),
        "k_base2": surf((0.022, 0.024, 0.028), 0.18, 0.86),
    },
}

THEME_STATION_ANCHORAGE = {
    "station_hull": {
        "k_wall": surf((0.30, 0.38, 0.44), 0.52, 0.38),
        "k_wall2": surf((0.06, 0.11, 0.15), 0.58, 0.42),
        "k_frame": surf((0.05, 0.075, 0.10), 0.84, 0.34),
        "k_trim": surf((0.46, 0.52, 0.58), 0.90, 0.28),
        "k_accent": surf((0.04, 0.32, 0.36), 0.24, 0.36),
        "k_roof": surf((0.18, 0.24, 0.29), 0.48, 0.44),
        "k_sign": surf((0, 0, 0), glow=GLOW_CYAN),
    },
    "works": {
        "k_wall": surf((0.26, 0.34, 0.39), 0.48, 0.42),
        "k_tank": surf((0.46, 0.54, 0.58), 0.38, 0.40),
        "k_pipe": surf((0.22, 0.28, 0.33), 0.74, 0.38),
        "k_accent": surf((0.05, 0.34, 0.38), 0.22, 0.38),
        "k_sign": surf((0, 0, 0), glow=GLOW_CYAN),
    },
    "ground": {
        "k_base": surf((0.052, 0.062, 0.070), 0.10, 0.76),
        "k_base2": surf((0.020, 0.025, 0.030), 0.12, 0.84),
    },
}

THEME_STATION_HELIOS = {
    "*": {
        "k_window": surf((0.36, 0.30, 0.20), 0.0, 0.35, glow=GOLD_WINDOW),
    },
    "station_hull": {
        "k_wall": surf((0.66, 0.67, 0.68), 0.26, 0.34),
        "k_wall2": surf((0.10, 0.11, 0.14), 0.58, 0.38),
        "k_frame": surf((0.07, 0.08, 0.10), 0.88, 0.30),
        "k_trim": surf((0.58, 0.42, 0.16), 0.96, 0.24),  # gilded gold trim
        "k_accent": surf((0.06, 0.20, 0.46), 0.26, 0.34),
        "k_roof": surf((0.44, 0.46, 0.48), 0.34, 0.40),
        "k_sign": surf((0, 0, 0), glow=GLOW_GOLD),
    },
    "works": {
        "k_wall": surf((0.56, 0.57, 0.58), 0.32, 0.38),
        "k_tank": surf((0.64, 0.64, 0.62), 0.28, 0.36),
        "k_pipe": surf((0.44, 0.34, 0.16), 0.84, 0.30),
        "k_accent": surf((0.58, 0.40, 0.12), 0.30, 0.36),
        "k_sign": surf((0, 0, 0), glow=GLOW_WARM_WHITE),
    },
    "ground": {
        "k_base": surf((0.072, 0.074, 0.078), 0.08, 0.62),
        "k_base2": surf((0.026, 0.028, 0.032), 0.10, 0.78),
        "k_sign": surf((0, 0, 0), glow=GLOW_WARM_WHITE),
    },
}

# Distinct subtle regional themes for reusable outer-system surface ports so each feels unique
THEME_PORT_COPPER = {
    "plaza": {
        "k_trim": surf((0.46, 0.28, 0.14), 0.90, 0.32),
        "k_accent": surf((0.06, 0.26, 0.24), 0.20, 0.40),
        "k_sign": surf((0, 0, 0), glow=GLOW_AMBER),
    },
    "tower": {
        "k_trim": surf((0.48, 0.30, 0.14), 0.92, 0.30),
        "k_accent": surf((0.60, 0.26, 0.06), 0.25, 0.38),
        "k_sign": surf((0, 0, 0), glow=GLOW_GOLD),
    },
}

THEME_PORT_EMERALD = {
    "works": {
        "k_wall": surf((0.18, 0.28, 0.22), 0.34, 0.48),
        "k_tank": surf((0.14, 0.26, 0.20), 0.32, 0.46),
        "k_accent": surf((0.72, 0.48, 0.04), 0.14, 0.44),
        "k_sign": surf((0, 0, 0), glow=GLOW_EMERALD),
    },
    "street": {
        "k_sign": surf((0, 0, 0), glow=GLOW_EMERALD),
    },
}

THEME_PORT_SOVEREIGN = {
    "tower_ivory": {
        "k_wall": surf((0.66, 0.67, 0.68), 0.20, 0.34),
        "k_trim": surf((0.50, 0.54, 0.60), 0.94, 0.26),
        "k_accent": surf((0.04, 0.28, 0.46), 0.28, 0.34),
        "k_sign": surf((0, 0, 0), glow=GLOW_CYAN),
    },
    "tower_obsidian": {
        "k_wall": surf((0.12, 0.14, 0.19), 0.55, 0.32),
        "k_trim": surf((0.36, 0.42, 0.50), 0.94, 0.26),
        "k_accent": surf((0.04, 0.34, 0.40), 0.30, 0.34),
        "k_sign": surf((0, 0, 0), glow=GLOW_CYAN),
    },
}

# ----------------------------------------------------------------------------------------------
# Roster of the 16 generated world sites
# Each entry: (name, title, kind, wealth, seed, theme, description)
# ----------------------------------------------------------------------------------------------

WORLD_SITES = [
    # --- 4 dedicated Helion world settlements ---
    ("world_frosthold", "Frosthold", "mining_camp", 1, 1401, THEME_FROSTHOLD,
     "Hale (ice moon of Brannoch): arctic blue-white, slate & amber-beacon ice-mining camp"),
    ("world_sunreach", "Sunreach", "starport", 3, 1402, THEME_SUNREACH,
     "Kharis (desert world): sunlit sandstone, ochre, bronze & ivory towering desert starport"),
    ("world_highspire", "Highspire", "town", 2, 1403, THEME_HIGHSPIRE,
     "Vesper (alpine moon of Brannoch): alpine slate, cobalt & warm-timber terraced mountain town"),
    ("world_tidewatch", "Tidewatch", "refinery", 2, 1404, THEME_TIDEWATCH,
     "Pelagos (ocean archipelago world): maritime white, deep-teal & weathered-steel coastal refinery"),

    # --- 8 diverse reusable surface settlements for outer star systems ---
    ("world_port_00", "Cinderstep Post", "outpost", 0, 2101, None,
     "Outer-system frontier outpost (wealth 0): rusted prefab haven / border station"),
    ("world_port_01", "Valken Watch", "outpost", 1, 2102, None,
     "Outer-system garrison outpost (wealth 1): defended frontier watch post"),
    ("world_port_02", "Kestrel Deep", "mining_camp", 1, 2201, None,
     "Outer-system mining colony (wealth 1): active beam-rig shaft & ore processor"),
    ("world_port_03", "Sable Cracker", "refinery", 2, 2301, THEME_PORT_EMERALD,
     "Outer-system chemical refinery (wealth 2): multi-core plant & cryo farm"),
    ("world_port_04", "Orris Exchange", "trade_post", 2, 2401, THEME_PORT_COPPER,
     "Outer-system trade post (wealth 2): twin-pad market with copper-trimmed exchange tower"),
    ("world_port_05", "Brindle Landing", "town", 1, 2501, None,
     "Outer-system colony town (wealth 1): terraced agricultural & frontier town"),
    ("world_port_06", "Aurelia Rise", "town", 3, 2502, THEME_PORT_COPPER,
     "Outer-system prosperous city (wealth 3): monumental boulevard, civic terrace & skyline"),
    ("world_port_07", "Sovereign Gate", "starport", 3, 2601, THEME_PORT_SOVEREIGN,
     "Outer-system regional capital starport (wealth 3): tri-pad hub & 8-9 storey towers"),

    # --- 4 diverse reusable orbital stations for outer star systems ---
    ("world_station_00", "Scrapyard Drift", "station", 0, 3101, THEME_STATION_SCRAPYARD,
     "Outer-system frontier orbital station (wealth 0): weathered iron salvage & gas-skimmer dock"),
    ("world_station_01", "Vanguard Dock", "station", 1, 3102, THEME_STATION_VANGUARD,
     "Outer-system naval/shipyard orbital station (wealth 1): gunmetal & tactical-amber dock"),
    ("world_station_02", "Meridian Anchorage", "station", 2, 3103, THEME_STATION_ANCHORAGE,
     "Outer-system commercial orbital station (wealth 2): titanium-blue & cyan trade anchorage"),
    ("world_station_03", "Helios Ring", "station", 3, 3104, THEME_STATION_HELIOS,
     "Outer-system flagship orbital station (wealth 3): pearl-white, obsidian & gold concourse"),
]


def _check_finite(obj, path="root"):
    if isinstance(obj, float):
        if not math.isfinite(obj):
            raise ValueError(f"Non-finite float at {path}: {obj}")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _check_finite(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for idx, v in enumerate(obj):
            _check_finite(v, f"{path}[{idx}]")


def validate_site(filepath, expected_kind, catalogue):
    """Strictly validate a generated world_*.json file from disk. Raises AssertionError/ValueError on failure."""
    with open(filepath, "r", encoding="utf-8") as handle:
        data = json.load(handle)

    _check_finite(data)

    required = ("name", "title", "kind", "wealth", "seed", "built_from", "in_orbit",
                "bounds", "blocks", "palette_names", "palettes", "instances", "counts",
                "pads", "approach", "lights", "npc_spots", "walk_paths", "player_spots", "enterable")
    for key in required:
        assert key in data, f"{filepath}: missing required key '{key}'"

    assert data["built_from"] == "blocks", f"{filepath}: unexpected built_from={data['built_from']}"
    assert data["kind"] == expected_kind, f"{filepath}: kind={data['kind']} != {expected_kind}"
    assert data["in_orbit"] is (expected_kind == "station"), (
        f"{filepath}: in_orbit={data['in_orbit']} does not match kind={expected_kind}"
    )

    cat_blocks = catalogue["blocks"]
    cat_roles = set(catalogue["roles"].keys())
    blocks = data["blocks"]
    palette_names = data["palette_names"]
    palettes = data["palettes"]
    instances = data["instances"]

    assert len(blocks) > 0, f"{filepath}: empty blocks list"
    for b in blocks:
        assert b in cat_blocks, f"{filepath}: unknown block '{b}' not in blocks.json"

    assert len(palette_names) > 0, f"{filepath}: empty palette_names"
    for pname in palette_names:
        assert pname in palettes, f"{filepath}: palette '{pname}' missing from palettes dict"
        for role, spec in palettes[pname].items():
            assert role in cat_roles, f"{filepath}: unknown role '{role}' in palette '{pname}'"
            assert "base_color" in spec and len(spec["base_color"]) == 3, (
                f"{filepath}: bad base_color in {pname}.{role}"
            )
            if "glow_nits" in spec and spec["glow_nits"] is not None:
                assert len(spec["glow_nits"]) == 3, f"{filepath}: bad glow_nits in {pname}.{role}"

    assert len(instances) >= 50, f"{filepath}: too few instances ({len(instances)})"
    assert len(instances) == data["counts"]["instances"], f"{filepath}: instance count mismatch"

    tri_sum = 0
    for idx, row in enumerate(instances):
        assert len(row) == 6, f"{filepath}: instance {idx} does not have 6 entries"
        b_idx, p_idx = row[0], row[1]
        assert 0 <= b_idx < len(blocks), f"{filepath}: instance {idx} bad block index {b_idx}"
        assert 0 <= p_idx < len(palette_names), f"{filepath}: instance {idx} bad palette index {p_idx}"
        tri_sum += cat_blocks[blocks[b_idx]]["triangles"]

    assert tri_sum == data["counts"]["triangles_if_all_drawn"], (
        f"{filepath}: triangle sum {tri_sum} != reported {data['counts']['triangles_if_all_drawn']}"
    )
    assert 50_000 <= tri_sum <= 10_000_000, f"{filepath}: triangle count {tri_sum} outside reasonable bounds"

    assert len(data["pads"]) > 0, f"{filepath}: pads must be non-empty"
    assert len(data["walk_paths"]) > 0, f"{filepath}: walk_paths must be non-empty"
    assert len(data["npc_spots"]) > 0, f"{filepath}: npc_spots must be non-empty"
    assert len(data["enterable"]) > 0, f"{filepath}: enterable must be non-empty"
    assert 0 < len(data["lights"]) <= 96, f"{filepath}: lights={len(data['lights'])} must be in 1..96"
    assert data["approach"] is not None, f"{filepath}: approach is missing"
    assert "arrivals" in data["player_spots"], f"{filepath}: missing arrivals player_spot"

    return data


def main():
    arguments = sys.argv[1:]
    out = arguments[arguments.index("--out") + 1] if "--out" in arguments else os.path.join(PROJECT, "SourceAssets", "generated", "sites")
    blocks_dir = arguments[arguments.index("--blocks") + 1] if "--blocks" in arguments else os.path.join(PROJECT, "SourceAssets", "generated", "blocks")
    only = set(arguments[arguments.index("--only") + 1].split(",")) if "--only" in arguments else None

    with open(os.path.join(blocks_dir, "blocks.json"), "r", encoding="utf-8") as handle:
        catalogue = json.load(handle)

    os.makedirs(out, exist_ok=True)

    rows = []
    for name, title, kind, wealth, seed, theme, desc in WORLD_SITES:
        if only and name not in only:
            continue
        report = sitegen.generate(name, title, kind, wealth, seed, catalogue)
        apply_palette_theme(report, theme)
        report["notes"].append(desc)

        out_path = os.path.join(out, f"{name}.json")
        with open(out_path, "w", encoding="utf-8") as handle:
            json.dump(report, handle)

        validated = validate_site(out_path, kind, catalogue)
        counts = validated["counts"]
        bf = validated["bounds"]["f"]
        br = validated["bounds"]["r"]
        rows.append({
            "file": f"{name}.json",
            "title": title,
            "kind": kind,
            "wealth": wealth,
            "orbit": "yes" if validated["in_orbit"] else "no",
            "blocks": counts["instances"],
            "kinds": counts["kinds_of_block"],
            "tris": counts["triangles_if_all_drawn"],
            "pads": len(validated["pads"]),
            "spots": len(validated["npc_spots"]),
            "rooms": len(validated["enterable"]),
            "lights": len(validated["lights"]),
            "span": f"{bf[1]-bf[0]:.0f}x{br[1]-br[0]:.0f}m",
        })

    header = (
        f"{'File':<22} {'Title':<19} {'Kind':<11} {'W':>1} {'Orb':>3} "
        f"{'Blocks':>6} {'Kinds':>5} {'Tris':>9} {'Pads':>4} {'Spots':>5} {'Rooms':>5} {'Lts':>3} {'Span':>10}"
    )
    print(header)
    print("-" * len(header))
    for r in rows:
        print(
            f"{r['file']:<22} {r['title']:<19} {r['kind']:<11} {r['wealth']:>1} {r['orbit']:>3} "
            f"{r['blocks']:>6} {r['kinds']:>5} {r['tris']:>9,} {r['pads']:>4} {r['spots']:>5} "
            f"{r['rooms']:>5} {r['lights']:>3} {r['span']:>10}"
        )
    print("-" * len(header))
    print(f"Generated and validated {len(rows)} world site JSON files in {out}")


if __name__ == "__main__":
    main()
