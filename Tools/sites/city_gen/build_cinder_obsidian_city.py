#!/usr/bin/env python3
"""Cinder Volcanic Foundry City (`Obsidian Forge` V1) — Curved Basalt Caldera & Magma Canal City Generator.

`Tools/sites/city_gen/build_cinder_obsidian_city.py`

Proves SpaceGame's unified 3-tier procedural city stack on the volcanic basalt & molten-magma world
(**Cinder**), carved into a sweeping curved basalt caldera amphitheater hugging a blazing curved
molten lava canal:
  - **Curved Volcanic Caldera Topography:** All 3 curved basalt cliff tiers (`Z = 0.0 m` Molten Magma
    Canal & Slag-Smelter Quays -> `Z = +16.0 m` Pressurized Ash-Canopy Foundry Quarter & Workers'
    Bazaar -> `Z = +34.0 m` Upper Heat-Shielded Command Citadel, Giant Thermal Radiator Array &
    3-Pad Orbital Ore-Launch Starport) sweep organically around `caldera_curve_y(x)`, separated by
    steep dark-basalt cliffs (> 42 deg slope) and backed by soaring ridged-multifractal jagged
    volcanic caldera rim peaks!
  - **Glowing Crusted Molten Magma Canal + Heat-Baffle Steel Bridges:** A 54 m wide curving molten
    lava canal (`Z = -2.4 m`) separating the main Slag-Smelter Quays from the outer basalt intake
    levee, spanned at 5 locations by twin arched `cf_lava_baffle_bridge` heat-baffle steel bridges
    & glowing slag-pouring crane piers.
  - **Tier 1 (`micro_neighborhood_field.py`):** 64 distinct named micro-neighborhoods (10 handcrafted
    designer anchors like `Caldera Magma Quay`, `Slag-Pour Smelter Row`, `Cinder-Soot Workers' Warren`,
    `Ash-Veil Market Arcade`, `Obsidian Command Crown` + 54 procedural cells) with smooth C∞
    Rational-Cauchy blending (`40 m max_step_delta < 0.18`) and strict hard exclusion gates (0 luxury
    executive command spires in poor soot-warren slums; 0 scrap shanties in Obsidian Command Crown).
  - **Tier 2 (`pathway_graph_engine.py`, `density="balanced"`):** Curved multi-tier 3D walkable
    network across all 3 volcanic tiers, stitched 100% single-component 3D BFS via 4 heavy cliffside
    freight hoist towers (`domain="foundry_hoist"`) + 2 armored cliff stairways + 5 magma canal
    bridgeheads + 3 Orbital Ore-Launch Starport Pad concourses.
  - **Tier 3 (`city_interior_matcher.py`):** 100.0% exterior-to-interior shell matching across every
    Obsidian Forge building using exact `cinder_foundry_city_kit` bounds, `0.0000 m` flush blast
    doorways, `0` exterior protrusions, `100.0%` 3D BFS across every room & floor, and canonical
    Track E1 `elevators[]` (`domain="foundry_hoist"` + `domain="building"`).

Outputs:
  - `Content/Places/cinder_obsidian_v1.json`
  - `SourceAssets/generated/cities/cinder_obsidian/obsidian_v1_interior_manifest.json`
  - `SourceAssets/generated/cities/cinder_obsidian/cinder_foundry_bounds_registry.json`

Usage:
    python3 Tools/sites/city_gen/build_cinder_obsidian_city.py
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import random
import sys
from collections import Counter, deque
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from Tools.sites.city_gen import city_interior_matcher as cim  # noqa: E402
from Tools.sites.city_gen.micro_neighborhood_field import (  # noqa: E402
    GRUNGE_PROP_PREFIXES,
    LUXURY_PROP_PREFIXES,
    DesignerAnchor,
    MicroNeighborhoodField,
    NeighborhoodSample,
)
from Tools.sites.city_gen.pathway_graph_engine import (  # noqa: E402
    FORBIDDEN_ASSET_KEYWORDS,
    LAYER_GROUND,
    LAYER_MAINTENANCE,
    LAYER_SKYPATH,
    LAYER_SUBSURFACE,
    LAYER_VERTICAL,
    AvenueSpec,
    CityBlockSpec,
    TransitLineSpec,
    analyze_pathway_graph,
    emit_pathway_placements,
    generate_city_pathway_graph,
    pathway_graph_from_city_json,
)

# Load pure-Python CF_PART_SPECS directly from cinder_foundry_city_kit.py (no bpy needed!)
_KIT_FILE = REPO_ROOT / "Tools" / "blender" / "loc_kit" / "cinder_foundry_city_kit.py"
_kit_spec = importlib.util.spec_from_file_location("cf_kit_specs_only", _KIT_FILE)
assert _kit_spec is not None and _kit_spec.loader is not None
_kit_mod = importlib.util.module_from_spec(_kit_spec)
_kit_spec.loader.exec_module(_kit_mod)

CF_PART_SPECS: list[dict[str, Any]] = list(_kit_mod.CF_PART_SPECS)
CF_PART_SPECS_BY_ID: dict[str, dict[str, Any]] = dict(_kit_mod.CF_PART_SPECS_BY_ID)
CF_UE_CONTENT_FOLDER: str = str(_kit_mod.CF_UE_CONTENT_FOLDER)

DEFAULT_CITY_OUT = REPO_ROOT / "Content" / "Places" / "cinder_obsidian_v1.json"
DEFAULT_CITY_GEN_DIR = REPO_ROOT / "SourceAssets" / "generated" / "cities" / "cinder_obsidian"
DEFAULT_INTERIOR_OUT = DEFAULT_CITY_GEN_DIR / "obsidian_v1_interior_manifest.json"
DEFAULT_BOUNDS_REG_OUT = DEFAULT_CITY_GEN_DIR / "cinder_foundry_bounds_registry.json"
MASTER_REGISTRY_PATH = REPO_ROOT / "SourceAssets" / "generated" / "modular_master_registry.json"

# ===========================================================================
# 1. Curved Basalt Caldera Amphitheater, Magma Canal & Hard Exclusion Gates
# ===========================================================================
TIER1_Z = 0.0     # Molten Magma Canal & Slag-Smelter Quays
TIER2_Z = 16.0    # Pressurized Ash-Canopy Foundry Quarter & Workers' Bazaar
TIER3_Z = 34.0    # Upper Heat-Shielded Command Citadel, Radiator Array & Starport
MAGMA_CANAL_Z = -2.4

# Relative amphitheater terrace Y-bands (`y_rel = y - caldera_curve_y(x)`)
MAGMA_SOUTH_LEVEE_Y0 = -336.0
MAGMA_CANAL_SOUTH_YREL = -294.0
MAGMA_CANAL_NORTH_YREL = -240.0
SCARP1_Y0_YREL = -44.0
SCARP1_Y1_YREL = -22.0
SCARP2_Y0_YREL = 188.0
SCARP2_Y1_YREL = 212.0
TERRACE3_BACK_YREL = 442.0

TIER1_AVE_YREL = -152.0
TIER2_AVE_YREL = 88.0
TIER3_AVE_YREL = 318.0

# 5 Arched Heat-Baffle Magma Canal Bridge Crossings (twin 28m spans = 56m over 54m canal!)
MAGMA_BRIDGE_XS: tuple[float, ...] = (-240.0, -110.0, 0.0, 110.0, 240.0)

CITY_BOUNDS = (-605.0, 605.0, -255.0, 645.0)

# Hard exclusion asset groups for Cinder Obsidian Forge
CF_LUXURY_PARTS: frozenset[str] = frozenset({
    "cf_obsidian_command_spire",
    "cf_command_council_citadel",
})
CF_SHANTY_PARTS: frozenset[str] = frozenset({
    "cf_soot_warren_shanty",
})

# Palettes for UE 5.8 + Cycles preview material tiering
CINDER_PALETTES: dict[str, dict[str, Any]] = {
    "cinder_command_obsidian": {
        "mode": "preserve_native_pbr",
        "climate": "Volcanic",
        "wealth": "Pristine",
        "material_override": "/Game/Materials/PBR/Instances/MI_BrushedTitanium_Volcanic_Pristine",
        "k_wall": {"base_color": [0.22, 0.26, 0.34], "metallic": 0.72, "roughness": 0.36},
        "k_trim": {"base_color": [0.16, 0.17, 0.20], "metallic": 0.64, "roughness": 0.44},
        "k_accent": {"base_color": [1.00, 0.56, 0.12], "metallic": 0.72, "roughness": 0.34},
    },
    "cinder_ash_bazaar": {
        "mode": "preserve_native_pbr",
        "climate": "Volcanic",
        "wealth": "Standard",
        "material_override": "/Game/Materials/PBR/Instances/MI_BrutalistConcrete_Volcanic_Standard",
        "k_wall": {"base_color": [0.24, 0.25, 0.28], "metallic": 0.42, "roughness": 0.58},
        "k_trim": {"base_color": [0.36, 0.24, 0.19], "metallic": 0.54, "roughness": 0.48},
        "k_accent": {"base_color": [1.00, 0.54, 0.14], "metallic": 0.68, "roughness": 0.38},
    },
    "cinder_metallurgy_lab": {
        "mode": "preserve_native_pbr",
        "climate": "Volcanic",
        "wealth": "Pristine",
        "material_override": "/Game/Materials/PBR/Instances/MI_BrushedTitanium_Volcanic_Standard",
        "k_wall": {"base_color": [0.28, 0.34, 0.44], "metallic": 0.68, "roughness": 0.40},
        "k_trim": {"base_color": [0.64, 0.38, 0.20], "metallic": 0.78, "roughness": 0.38},
        "k_accent": {"base_color": [1.00, 0.62, 0.16], "metallic": 0.48, "roughness": 0.32},
    },
    "cinder_slag_smelter": {
        "mode": "preserve_native_pbr",
        "climate": "Volcanic",
        "wealth": "Industrial",
        "material_override": "/Game/Materials/PBR/Instances/MI_PaintedSteel_Volcanic_Industrial",
        "k_wall": {"base_color": [0.22, 0.18, 0.17], "metallic": 0.58, "roughness": 0.62},
        "k_trim": {"base_color": [0.38, 0.23, 0.18], "metallic": 0.56, "roughness": 0.58},
        "k_accent": {"base_color": [1.00, 0.32, 0.05], "metallic": 0.44, "roughness": 0.44},
    },
    "cinder_soot_warren": {
        "mode": "preserve_native_pbr",
        "climate": "Volcanic",
        "wealth": "Frontier",
        "material_override": "/Game/Materials/PBR/Instances/MI_CorrugatedRust_Volcanic_Frontier",
        "k_wall": {"base_color": [0.28, 0.20, 0.17], "metallic": 0.32, "roughness": 0.86},
        "k_trim": {"base_color": [0.16, 0.15, 0.15], "metallic": 0.40, "roughness": 0.82},
        "k_accent": {"base_color": [0.96, 0.48, 0.14], "metallic": 0.24, "roughness": 0.62},
    },
}


def _smoothstep(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / max(1e-6, e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def caldera_curve_y(x: float) -> float:
    """Organic sweeping basalt caldera amphitheater curve hugging the molten magma canal.

    Sweeps smoothly inward around the curved caldera bowl (`~50.9 m` at `|x| = 235 m`,
    `~149 m` at `|x| = 470 m`) with asymmetric volcanic rift undulation `-14 * sin(x / 62)`
    so zero walls or terraces ever align into straight ruler grids.
    """
    u = x / 235.0
    u2 = u * u
    bowl = (58.0 * u2) / (1.0 + 0.14 * u2)
    return bowl - 14.0 * math.sin(x / 62.0)


def caldera_curve_dy_dx(x: float) -> float:
    u = x / 235.0
    u2 = u * u
    denom = 1.0 + 0.14 * u2
    d_bowl = (58.0 * 2.0 * u / 235.0) / (denom * denom)
    return d_bowl - (14.0 / 62.0) * math.cos(x / 62.0)


def caldera_curve_yaw_deg(x: float) -> float:
    """Tangent yaw angle (deg) aligning local +X along the curved basalt caldera amphitheater."""
    return math.degrees(math.atan(caldera_curve_dy_dx(x))) % 360.0


def tier_y_at(x: float, y_rel: float) -> float:
    """World Y coordinate for a point at lateral `x` and caldera-relative `y_rel`."""
    return y_rel + caldera_curve_y(x)


def _hash2(ix: int, iy: int) -> float:
    n = (ix * 374761393 + iy * 668265263) ^ 0x5BF03635
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFF) / 16777215.0


def _vnoise2(x: float, y: float) -> float:
    ix = math.floor(x)
    iy = math.floor(y)
    fx = x - ix
    fy = y - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    a = _hash2(ix, iy)
    b = _hash2(ix + 1, iy)
    c = _hash2(ix, iy + 1)
    d = _hash2(ix + 1, iy + 1)
    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy


def ridged_multifractal(x: float, y: float, octaves: int = 5) -> float:
    """Crisp multi-octave ridged multifractal (`(1 - |2n - 1|)^2`) for jagged volcanic caldera rim peaks.

    Domain-rotated by 41 deg per octave to carve jagged obsidian crags, fractured volcanic dykes,
    and ash-swept caldera ridges with zero rectilinear noise artifacts.
    """
    total = 0.0
    amp = 0.55
    weight = 1.0
    freq = 1.0 / 510.0
    px, py = x, y
    c41, s41 = 0.75470958, 0.65605903
    for _ in range(octaves):
        n = _vnoise2(px * freq + 23.1, py * freq - 19.4)
        r = 1.0 - abs(2.0 * n - 1.0)
        r = r * r * weight
        weight = max(0.24, min(1.0, r * 1.68))
        total += r * amp
        nx = c41 * px - s41 * py
        ny = s41 * px + c41 * py
        px, py = nx, ny
        freq *= 2.09
        amp *= 0.49
    return total


def _stepped_obsidian_scarp_t(t: float, x: float) -> float:
    """Steep columnar-basalt stepped volcanic cliff profile (slopes 45–58 deg exposing obsidian strata!)."""
    t = max(0.0, min(1.0, t))
    if t < 0.12:
        base = 0.05 * _smoothstep(0.0, 0.12, t)
    elif t < 0.48:
        base = 0.05 + 0.52 * _smoothstep(0.12, 0.48, t)
    elif t < 0.58:
        # Narrow mid-cliff basalt bench catching dark volcanic ash
        base = 0.57 + 0.04 * _smoothstep(0.48, 0.58, t)
    elif t < 0.90:
        base = 0.61 + 0.35 * _smoothstep(0.58, 0.90, t)
    else:
        base = 0.96 + 0.04 * _smoothstep(0.90, 1.0, t)
    crag = (_vnoise2(x * 0.052 + 7.3, t * 4.8 + 2.1) - 0.5) * 0.042 * math.sin(math.pi * t)
    return max(0.0, min(1.0, base + crag))


def cinder_terrain_z(x: float, y: float) -> float:
    """Continuous Curved 3-Tier Volcanic Basalt Caldera Amphitheater, Magma Canal & Jagged Rim Peaks.

    Uses `y_rel = y - caldera_curve_y(x)` so all 3 foundry cliff tiers, the curved molten magma canal,
    and outer basalt levees sweep organically around the caldera:
      - `y_rel < -350`: Lower fractured obsidian lava-lake basin (`Z = -3.4 m`)
      - `y_rel in [-336, -298]`: Outer South Volcanic Basalt Intake Levee (`Z = 0.0 m`)
      - `y_rel in [-294, -240]`: Sweeping Curved Molten Magma Canal trough (`Z = -5.2 m`, magma @ `-2.4 m`)
      - `y_rel in [-236, -44]`: Tier 1 Molten Magma Canal & Slag-Smelter Quays (`Z = 0.0 m`)
      - `y_rel in [-44, -22]`: Steep columnar-basalt cliff scarp 1 (`0.0 -> +16.0 m`)
      - `y_rel in [-22, +188]`: Tier 2 Pressurized Ash-Canopy Foundry Quarter & Bazaar (`Z = +16.0 m`)
      - `y_rel in [+188, +212]`: Steep columnar-basalt cliff scarp 2 (`+16.0 -> +34.0 m`)
      - `y_rel in [+212, +442]`: Tier 3 Obsidian Command Citadel, Radiator Array & Starport (`Z = +34.0 m`)
      - `y_rel > +442` & outer caldera headlands (`|x| > 585 m`): Jagged ridged-multifractal caldera rim!
    """
    y_rel = y - caldera_curve_y(x)

    if y_rel <= -352.0:
        z = MAGMA_CANAL_Z - 1.2
    elif y_rel < MAGMA_SOUTH_LEVEE_Y0:
        z = (MAGMA_CANAL_Z - 1.2) + (TIER1_Z - (MAGMA_CANAL_Z - 1.2)) * _smoothstep(-352.0, MAGMA_SOUTH_LEVEE_Y0, y_rel)
    elif y_rel <= MAGMA_CANAL_SOUTH_YREL - 5.0:
        # Outer south volcanic basalt levee pierhead (anchors south bridgeheads of `cf_lava_baffle_bridge`)
        z = TIER1_Z
    elif y_rel < MAGMA_CANAL_SOUTH_YREL + 2.0:
        # Steep drop into southern bank of the curved Molten Magma Canal
        z = TIER1_Z + ((MAGMA_CANAL_Z - 2.8) - TIER1_Z) * _smoothstep(MAGMA_CANAL_SOUTH_YREL - 5.0, MAGMA_CANAL_SOUTH_YREL + 2.0, y_rel)
    elif y_rel <= MAGMA_CANAL_NORTH_YREL - 2.0:
        # Carved magma canal channel bed below the glowing molten magma surface (`Z = -2.4 m`)
        z = MAGMA_CANAL_Z - 2.8
    elif y_rel < MAGMA_CANAL_NORTH_YREL + 5.0:
        # Steep forged-basalt Slag-Smelter Quay embankment rising out of the glowing magma canal
        z = (MAGMA_CANAL_Z - 2.8) + (TIER1_Z - (MAGMA_CANAL_Z - 2.8)) * _smoothstep(MAGMA_CANAL_NORTH_YREL - 2.0, MAGMA_CANAL_NORTH_YREL + 5.0, y_rel)
    elif y_rel <= SCARP1_Y0_YREL:
        z = TIER1_Z
    elif y_rel < SCARP1_Y1_YREL:
        t = (y_rel - SCARP1_Y0_YREL) / (SCARP1_Y1_YREL - SCARP1_Y0_YREL)
        z = TIER1_Z + (TIER2_Z - TIER1_Z) * _stepped_obsidian_scarp_t(t, x)
    elif y_rel <= SCARP2_Y0_YREL:
        z = TIER2_Z
    elif y_rel < SCARP2_Y1_YREL:
        t = (y_rel - SCARP2_Y0_YREL) / (SCARP2_Y1_YREL - SCARP2_Y0_YREL)
        z = TIER2_Z + (TIER3_Z - TIER2_Z) * _stepped_obsidian_scarp_t(t, x)
    elif y_rel <= TERRACE3_BACK_YREL:
        z = TIER3_Z
    else:
        # Towering jagged ridged-multifractal volcanic obsidian caldera rim peaks behind the heat walls!
        dy = y_rel - TERRACE3_BACK_YREL
        ramp = _smoothstep(0.0, 125.0, dy)
        ridge = ridged_multifractal(x, y, octaves=5)
        crag = ridged_multifractal(x * 2.4 + 175.0, y * 2.4 - 92.0, octaves=3)
        spire_mod = 0.56 + 1.26 * ridge + 0.36 * crag
        base_climb = 0.52 * dy + 0.00040 * dy * dy
        z = TIER3_Z + base_climb * spire_mod + ramp * (98.0 * ridge + 38.0 * crag)

    # Flanking volcanic caldera canyon walls curving around East & West flanks of the magma canal
    if abs(x) > 585.0 and y_rel > -540.0:
        dx = abs(x) - 585.0
        flank_env = _smoothstep(-540.0, -210.0, y_rel)
        dx_ramp = _smoothstep(0.0, 155.0, dx)
        ridge_f = ridged_multifractal(x + 290.0, y - 160.0, octaves=5)
        crag_f = ridged_multifractal(x * 2.15 - 110.0, y * 2.15 + 195.0, octaves=3)
        flank_climb = (0.42 * dx + 0.00032 * dx * dx) * (0.55 + 1.20 * ridge_f + 0.32 * crag_f)
        z += flank_env * (flank_climb + dx_ramp * (84.0 * ridge_f + 28.0 * crag_f))

    return round(z, 3)


def cinder_terrace_tier(y: float, x: float = 0.0) -> int:
    y_rel = y - caldera_curve_y(x)
    if y_rel < 0.5 * (SCARP1_Y0_YREL + SCARP1_Y1_YREL):
        return 1
    if y_rel < 0.5 * (SCARP2_Y0_YREL + SCARP2_Y1_YREL):
        return 2
    return 3


def cinder_valid_land(x: float, y: float) -> bool:
    """Walkable curved 3-tier volcanic caldera footprint (excluding molten canal & sheer cliff scarps)."""
    if not (-580.0 <= x <= 580.0):
        return False
    y_rel = y - caldera_curve_y(x)
    if not (-234.0 <= y_rel <= 434.0):
        return False
    if (SCARP1_Y0_YREL + 2.0) < y_rel < (SCARP1_Y1_YREL - 2.0):
        return False
    if (SCARP2_Y0_YREL + 2.0) < y_rel < (SCARP2_Y1_YREL - 2.0):
        return False
    return True


def _make_orbital_ore_starport_pads() -> tuple[dict[str, Any], ...]:
    """Builds the 3 Upper-Tier Orbital Ore-Launch Starport Pads curving along Tier 3 East Headland."""
    specs = [
        (
            "co_pad_alpha_orbital",
            "Pad Alpha — Obsidian Command Diplomatic Berth",
            268.0, 326.0, [48.0, 48.0],
            "Blast-deflected sintered basalt & heat-blued alloy launch apron overlooking the caldera (ZERO helicopter H)",
        ),
        (
            "co_pad_beta_ingot_freight",
            "Pad Beta — Refined Ingot Freighter Berth",
            356.0, 326.0, [46.0, 46.0],
            "Heavy orbital alloy freighter pad with amber thermal-vent blast strips (ZERO helicopter H)",
        ),
        (
            "co_pad_gamma_heavy_smelt",
            "Pad Gamma — Bulk Ore-Lifter Heavy Berth",
            444.0, 326.0, [52.0, 52.0],
            "Heavy bulk ore-launch apron linked straight to the East Smelter-to-Starport Freight Hoist (ZERO helicopter H)",
        ),
    ]
    out = []
    for name, title, px, py_rel, size_m, note in specs:
        py = round(tier_y_at(px, py_rel), 2)
        yaw_rad = math.radians(caldera_curve_yaw_deg(px))
        nx, ny = round(math.sin(yaw_rad), 4), round(-math.cos(yaw_rad), 4)
        out.append({
            "name": name,
            "title": title,
            "centre": [px, py, TIER3_Z],
            "nose": [nx, ny, 0.0],
            "size_m": list(size_m),
            "clear_height_m": 220.0,
            "ramp_foot": [round(px + nx * 28.0, 2), round(py + ny * 28.0, 2), TIER3_Z],
            "terrace_top_u": TIER3_Z,
            "checked_clear": True,
            "markings": "scifi_chevron_perimeter_blast_deflector",
            "has_helicopter_h": False,
            "note": note,
        })
    return tuple(out)


def _make_foundry_hoist_towers() -> tuple[dict[str, Any], ...]:
    """Builds the 4 Heavy Cliffside Foundry Freight Hoists aligned to the curved volcanic scarps."""
    specs = [
        (
            "cf_hoist_central_grand",
            "Central Grand Cliffside Foundry Hoist",
            0.0,
            [-54.0, -8.0, 224.0],
            [TIER1_Z, TIER2_Z, TIER3_Z],
            ["T1 Caldera Magma Quay", "T2 Ash-Veil Market Arcade", "T3 Obsidian Command Crown"],
            "volcanic_heavy_freight_hoist",
            6.0, [4.6, 4.6, 3.6], "oii_heavy_mine_elevator_cage_6m",
            "co_d2_ash_veil_arcade",
            [(-54.0, TIER1_Z, -8.0, TIER2_Z), (178.0, TIER2_Z, 224.0, TIER3_Z)],
        ),
        (
            "cf_hoist_west_soot_ore",
            "West Soot-Warren & Metallurgy Ore Hoist",
            -192.0,
            [-54.0, -8.0, 224.0],
            [TIER1_Z, TIER2_Z, TIER3_Z],
            ["T1 Cinder-Soot Workers' Warren", "T2 Basalt Metallurgy Court", "T3 Thermal Radiator Terrace"],
            "volcanic_industrial_cliff_lift",
            5.4, [4.2, 4.2, 3.4], "oim_elevator_cab_interactive",
            "co_d5_basalt_metallurgy",
            [(-54.0, TIER1_Z, -8.0, TIER2_Z), (178.0, TIER2_Z, 224.0, TIER3_Z)],
        ),
        (
            "cf_hoist_east_ingot_cargo",
            "East Slag-Smelter to Starport Ingot Hoist",
            192.0,
            [-54.0, -8.0, 224.0],
            [TIER1_Z, TIER2_Z, TIER3_Z],
            ["T1 Slag-Pour Smelter Row", "T2 Forgewrights' Gallery", "T3 Orbital Ore-Launch Apron"],
            "volcanic_heavy_ingot_hoist",
            4.8, [4.8, 4.8, 3.8], "oii_heavy_mine_elevator_cage_6m",
            "co_d3_orbital_starport",
            [(-54.0, TIER1_Z, -8.0, TIER2_Z), (178.0, TIER2_Z, 224.0, TIER3_Z)],
        ),
        (
            "cf_hoist_bazaar_command",
            "Bazaar-to-Command Express Lift",
            -64.0,
            [178.0, 224.0],
            [TIER2_Z, TIER3_Z],
            ["T2 Upper Ash-Veil Concourse", "T3 Command Citadel Forecourt"],
            "volcanic_armored_command_lift",
            6.2, [3.8, 3.8, 3.2], "mktr_panoramic_turbolift_car_4m",
            "co_d1_obsidian_command",
            [(178.0, TIER2_Z, 224.0, TIER3_Z)],
        ),
    ]
    out = []
    for (
        shaft_id, name, fx, y_rel_stops, stops_z, labels,
        style, speed, cab_sz, cab_pid, district, cliff_rel_spans,
    ) in specs:
        yaw_deg = caldera_curve_yaw_deg(fx)
        rad = math.radians(yaw_deg)
        df = [round(math.sin(rad), 5), round(-math.cos(rad), 5), 0.0]
        y_stops = [round(tier_y_at(fx, yr), 2) for yr in y_rel_stops]
        cliff_spans = [
            {
                "from": [fx, round(tier_y_at(fx, yr0), 2), z0],
                "to": [fx, round(tier_y_at(fx, yr1), 2), z1],
                "yaw_deg": round(yaw_deg, 2),
            }
            for yr0, z0, yr1, z1 in cliff_rel_spans
        ]
        out.append({
            "shaft_id": shaft_id,
            "name": name,
            "x": fx,
            "yaw_deg": round(yaw_deg, 2),
            "y_rel_stops": list(y_rel_stops),
            "y_stops": y_stops,
            "stops_z_m": list(stops_z),
            "stop_labels": list(labels),
            "style": style,
            "speed_mps": speed,
            "cab_size_m": list(cab_sz),
            "cab_part_id": cab_pid,
            "shaft_part_id": "cf_heavy_foundry_hoist_tower",
            "door_facing": df,
            "district": district,
            "cliff_spans": cliff_spans,
        })
    return tuple(out)


STARPORT_PADS: tuple[dict[str, Any], ...] = _make_orbital_ore_starport_pads()
FOUNDRY_HOIST_TOWERS: tuple[dict[str, Any], ...] = _make_foundry_hoist_towers()


# ===========================================================================
# 2. Tier 1: 64-Cell Smooth C∞ Micro-Neighborhood Field (10 Anchors + 54 Cells)
# ===========================================================================
def build_cinder_micro_anchors() -> list[DesignerAnchor]:
    return [
        DesignerAnchor(
            name="Obsidian Command Crown",
            x=0.0, y=round(tier_y_at(0.0, 336.0), 1), radius_m=165.0,
            macro_role="civic_plaza",
            wealth=0.97, seediness=0.03, industrial_density=0.08,
            foot_traffic=0.86, civic_openness=0.94, architectural_age=0.18,
            weight=4.8, macro_district="co_d1_obsidian_command",
        ),
        DesignerAnchor(
            name="Thermal Radiator Terrace",
            x=-235.0, y=round(tier_y_at(-235.0, 336.0), 1), radius_m=145.0,
            macro_role="luxury_shopping",
            wealth=0.90, seediness=0.06, industrial_density=0.12,
            foot_traffic=0.80, civic_openness=0.84, architectural_age=0.22,
            weight=4.5, macro_district="co_d1_obsidian_command",
        ),
        DesignerAnchor(
            name="Orbital Ore-Launch Apron",
            x=320.0, y=round(tier_y_at(320.0, 330.0), 1), radius_m=155.0,
            macro_role="starport_apron",
            wealth=0.68, seediness=0.18, industrial_density=0.44,
            foot_traffic=0.82, civic_openness=0.72, architectural_age=0.26,
            weight=4.5, macro_district="co_d3_orbital_starport",
        ),
        DesignerAnchor(
            name="Ash-Veil Market Arcade",
            x=0.0, y=round(tier_y_at(0.0, 88.0), 1), radius_m=150.0,
            macro_role="market_bazaar",
            wealth=0.60, seediness=0.24, industrial_density=0.22,
            foot_traffic=0.94, civic_openness=0.60, architectural_age=0.40,
            weight=4.5, macro_district="co_d2_ash_veil_arcade",
        ),
        DesignerAnchor(
            name="Basalt Metallurgy Court",
            x=-275.0, y=round(tier_y_at(-275.0, 96.0), 1), radius_m=145.0,
            macro_role="research_campus",
            wealth=0.84, seediness=0.08, industrial_density=0.22,
            foot_traffic=0.66, civic_openness=0.78, architectural_age=0.24,
            weight=4.5, macro_district="co_d5_basalt_metallurgy",
        ),
        DesignerAnchor(
            name="Forgewrights' Gallery",
            x=285.0, y=round(tier_y_at(285.0, 88.0), 1), radius_m=140.0,
            macro_role="high_rise_living",
            wealth=0.58, seediness=0.26, industrial_density=0.30,
            foot_traffic=0.74, civic_openness=0.54, architectural_age=0.42,
            weight=4.5, macro_district="co_d2_ash_veil_arcade",
        ),
        DesignerAnchor(
            name="Caldera Magma Quay",
            x=-10.0, y=round(tier_y_at(-10.0, -152.0), 1), radius_m=145.0,
            macro_role="starport_apron",
            wealth=0.40, seediness=0.42, industrial_density=0.66,
            foot_traffic=0.76, civic_openness=0.50, architectural_age=0.58,
            weight=4.5, macro_district="co_d4_caldera_magma_quay",
        ),
        DesignerAnchor(
            name="Slag-Pour Smelter Row",
            x=345.0, y=round(tier_y_at(345.0, -148.0), 1), radius_m=155.0,
            macro_role="industrial_cargo",
            wealth=0.20, seediness=0.56, industrial_density=0.94,
            foot_traffic=0.38, civic_openness=0.28, architectural_age=0.68,
            weight=4.5, macro_district="co_d6_slag_pour_smelter",
        ),
        DesignerAnchor(
            name="Cinder-Soot Workers' Warren",
            x=-395.0, y=round(tier_y_at(-395.0, -156.0), 1), radius_m=150.0,
            macro_role="underworld_warren",
            wealth=0.10, seediness=0.92, industrial_density=0.58,
            foot_traffic=0.68, civic_openness=0.12, architectural_age=0.86,
            weight=4.5, macro_district="co_d7_cinder_soot_warren",
        ),
        DesignerAnchor(
            name="Ash-Dreg Salvage Hollow",
            x=-485.0, y=round(tier_y_at(-485.0, 48.0), 1), radius_m=135.0,
            macro_role="underworld_warren",
            wealth=0.14, seediness=0.86, industrial_density=0.52,
            foot_traffic=0.58, civic_openness=0.16, architectural_age=0.82,
            weight=4.5, macro_district="co_d7_cinder_soot_warren",
        ),
    ]


def cinder_geography_prior(x: float, y: float) -> dict[str, Any]:
    """Smooth volcanic caldera geography prior evaluated in curved amphitheater coordinates `y_rel`."""
    y_rel = y - caldera_curve_y(x)
    t_north = _smoothstep(-220.0, 340.0, y_rel)
    t_east = _smoothstep(-140.0, 420.0, x)
    t_west_warren = _smoothstep(-160.0, -470.0, x) * (1.0 - 0.80 * _smoothstep(125.0, 305.0, y_rel))
    t_east_smelt = t_east * (1.0 - 0.65 * _smoothstep(105.0, 325.0, y_rel))

    wealth = max(0.08, min(0.96, 0.24 + 0.66 * t_north - 0.36 * t_west_warren - 0.24 * t_east_smelt))
    ind = max(0.06, min(0.96, 0.16 + 0.68 * t_east_smelt + 0.24 * (1.0 - t_north) - 0.16 * t_north))
    seedy = max(0.04, min(0.94, 0.12 + 0.72 * t_west_warren + 0.32 * t_east_smelt + 0.22 * (1.0 - t_north) - 0.45 * wealth))
    traffic = max(0.24, min(0.95, 0.56 + 0.28 * math.exp(-((x / 260.0) ** 2)) - 0.22 * t_east_smelt))
    openness = max(0.10, min(0.95, 0.22 + 0.68 * wealth - 0.38 * seedy - 0.18 * ind))
    age = max(0.14, min(0.88, 0.32 + 0.44 * seedy + 0.16 * ind - 0.26 * wealth))

    if y_rel >= 200.0:
        dist = "co_d3_orbital_starport" if x >= 180.0 else "co_d1_obsidian_command"
    elif y_rel >= -33.0:
        if x <= -395.0:
            dist = "co_d7_cinder_soot_warren"
        elif x <= -150.0:
            dist = "co_d5_basalt_metallurgy"
        else:
            dist = "co_d2_ash_veil_arcade"
    else:
        if x <= -190.0:
            dist = "co_d7_cinder_soot_warren"
        elif x >= 180.0:
            dist = "co_d6_slag_pour_smelter"
        else:
            dist = "co_d4_caldera_magma_quay"

    return {
        "wealth": wealth,
        "seediness": seedy,
        "industrial_density": ind,
        "foot_traffic": traffic,
        "civic_openness": openness,
        "architectural_age": age,
        "macro_district": dist,
    }


def build_cinder_micro_field(seed: int = 202658) -> MicroNeighborhoodField:
    anchors = build_cinder_micro_anchors()
    return MicroNeighborhoodField.generate(
        bounds=CITY_BOUNDS,
        target_count=64,
        designer_anchors=anchors,
        seed=seed,
        min_spacing_m=74.0,
        is_valid_land_fn=cinder_valid_land,
        geography_prior_fn=cinder_geography_prior,
        blend_sigma_scale=2.65,
        wealth_range=(0.08, 0.97),
        planet_style="volcanic_foundry_citadel",
    )


# ===========================================================================
# 3. Bounds Registry Builder (Bridges `cinder_foundry_city_kit` -> Tier 3 Matcher)
# ===========================================================================
def write_merged_bounds_registry(out_path: Path) -> Path:
    """Combines `modular_master_registry.json` with exact bounds for all 16 `cf_*` modules."""
    if MASTER_REGISTRY_PATH.exists():
        reg = json.loads(MASTER_REGISTRY_PATH.read_text(encoding="utf-8"))
    else:
        reg = {"modular_kits": []}

    bldg_parts = []
    infra_parts = []
    for sp in CF_PART_SPECS:
        entry = {
            "id": sp["id"],
            "part_id": sp["id"],
            "bounds_min": list(sp["bounds_min"]),
            "bounds_max": list(sp["bounds_max"]),
            "is_interior": False,
        }
        if sp["is_building"]:
            bldg_parts.append(entry)
        else:
            infra_parts.append(entry)

    kits = [
        k for k in reg.get("modular_kits", [])
        if k.get("dir_name") not in ("cinder_foundry_city_kit", "cinder_foundry_city_kit_infra")
    ]
    kits.append({
        "dir_name": "cinder_foundry_city_kit",
        "tier": "tier2_3_flagship_nanite",
        "ue_content_folder": CF_UE_CONTENT_FOLDER,
        "parts": bldg_parts,
    })
    kits.append({
        "dir_name": "cinder_foundry_city_kit_infra",
        "tier": "tier1_micro_kit",
        "ue_content_folder": CF_UE_CONTENT_FOLDER,
        "parts": infra_parts,
    })
    reg["modular_kits"] = kits
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(reg, separators=(",", ":")), encoding="utf-8")
    return out_path


# ===========================================================================
# 4. Spatial Occupancy & Obsidian Forge City Architect
# ===========================================================================
class SpatialOccupancy:
    def __init__(self, cell_size: float = 24.0) -> None:
        self.cs = float(cell_size)
        self.grid: dict[tuple[int, int], list[tuple[float, float, float, float]]] = {}

    def add(self, x: float, y: float, z: float, radius: float) -> None:
        r = float(radius)
        gx0 = int(math.floor((x - r) / self.cs))
        gx1 = int(math.floor((x + r) / self.cs))
        gy0 = int(math.floor((y - r) / self.cs))
        gy1 = int(math.floor((y + r) / self.cs))
        for gx in range(gx0, gx1 + 1):
            for gy in range(gy0, gy1 + 1):
                self.grid.setdefault((gx, gy), []).append((x, y, z, r))

    def overlaps(self, x: float, y: float, z: float, radius: float) -> bool:
        r = float(radius)
        gx0 = int(math.floor((x - r) / self.cs))
        gx1 = int(math.floor((x + r) / self.cs))
        gy0 = int(math.floor((y - r) / self.cs))
        gy1 = int(math.floor((y + r) / self.cs))
        for gx in range(gx0, gx1 + 1):
            for gy in range(gy0, gy1 + 1):
                for ox, oy, oz, orad in self.grid.get((gx, gy), ()):
                    if abs(z - oz) > 10.0:
                        continue
                    if math.hypot(x - ox, y - oy) < (r + orad):
                        return True
        return False


class ObsidianForgeArchitect:
    """Builds curved basalt caldera amphitheater `Content/Places/cinder_obsidian_v1.json`."""

    def __init__(self, seed: int = 202658) -> None:
        self.seed = seed
        self.rng = random.Random(seed)
        self.micro_field: MicroNeighborhoodField = build_cinder_micro_field(seed=seed)

        # Load master registry UE static mesh map for shared micro/transit/groundworks parts
        self._ue_mesh_map: dict[str, str] = {}
        if MASTER_REGISTRY_PATH.exists():
            reg = json.loads(MASTER_REGISTRY_PATH.read_text(encoding="utf-8"))
            for kit in reg.get("modular_kits", []):
                folder = str(kit.get("ue_content_folder", "/Game/Art/Modular/City")).rstrip("/")
                for p in kit.get("parts", []):
                    pid = str(p.get("id") or p.get("part_id") or "")
                    if pid:
                        self._ue_mesh_map[pid] = f"{folder}/SM_{pid}.SM_{pid}"
        for sp in CF_PART_SPECS:
            pid = sp["id"]
            self._ue_mesh_map[pid] = f"{CF_UE_CONTENT_FOLDER}/SM_{pid}.SM_{pid}"

        self._block_idx: dict[str, int] = {}
        self._blocks: list[str] = []
        self._block_part_ids: list[str] = []
        self._palette_idx: dict[str, int] = {}
        self._palettes: list[str] = []

        self.instances: list[list[Any]] = []
        self.part_counts: Counter[str] = Counter()
        self.occ = SpatialOccupancy(cell_size=24.0)
        self.clear_boxes: list[dict[str, Any]] = []
        self.lights: list[dict[str, Any]] = []
        self.npc_spots: list[dict[str, Any]] = []
        self.walk_paths: list[dict[str, Any]] = []
        self.vertical_links: list[dict[str, Any]] = []
        self.hoist_elevators: list[dict[str, Any]] = []
        self.building_records: list[dict[str, Any]] = []
        self.placement_audit_rows: list[tuple[str, float, float, str]] = []
        self.tier_pathway_graphs: dict[str, Any] = {}
        self.tier_pathway_reports: dict[str, dict[str, Any]] = {}

        # Reserve clear zones around all 3 Orbital Ore-Launch Pads & 4 Cliffside Freight Hoists
        for pad in STARPORT_PADS:
            cx, cy, cz = pad["centre"]
            hw = 0.5 * pad["size_m"][0] + 9.0
            hd = 0.5 * pad["size_m"][1] + 9.0
            self.occ.add(cx, cy, cz, max(hw, hd))
            self.clear_boxes.append({
                "name": pad["name"],
                "min": [round(cx - hw, 2), round(cy - hd, 2), round(cz - 2.0, 2)],
                "max": [round(cx + hw, 2), round(cy + hd, 2), round(cz + 220.0, 2)],
            })
        for ht in FOUNDRY_HOIST_TOWERS:
            fx = ht["x"]
            for fy, fz in zip(ht["y_stops"], ht["stops_z_m"]):
                self.occ.add(fx, fy, fz, 13.0)
            for span in ht["cliff_spans"]:
                mx = 0.5 * (span["from"][0] + span["to"][0])
                my = 0.5 * (span["from"][1] + span["to"][1])
                self.occ.add(mx, my, span["from"][2], 13.0)
                self.occ.add(mx, my, span["to"][2], 13.0)

        # Reserve clear hero civic forecourts & unobstructed camera corridors!
        self.occ.add(0.0, tier_y_at(0.0, 286.0), TIER3_Z, 38.0)   # Command Citadel Forecourt (Shot 3!)
        self.occ.add(-44.0, tier_y_at(-44.0, 256.0), TIER3_Z, 24.0)
        self.occ.add(0.0, tier_y_at(0.0, TIER2_AVE_YREL), TIER2_Z, 20.0)  # Central Ash-Veil Skylight Plaza
        # Keep Shot 4 diagonal approach to Central Heavy Freight Hoist & Slag Basalt Cliffs open!
        self.occ.add(-46.0, tier_y_at(-46.0, -82.0), TIER1_Z, 26.0)
        self.occ.add(-72.0, tier_y_at(-72.0, -108.0), TIER1_Z, 20.0)

    def _get_block_idx(self, part_id: str) -> int:
        if part_id not in self._block_idx:
            self._block_idx[part_id] = len(self._blocks)
            self._blocks.append(self._ue_mesh_map.get(part_id, f"{CF_UE_CONTENT_FOLDER}/SM_{part_id}.SM_{part_id}"))
            self._block_part_ids.append(part_id)
        return self._block_idx[part_id]

    def _get_palette_idx(self, palette_name: str) -> int:
        if palette_name not in CINDER_PALETTES:
            palette_name = "cinder_ash_bazaar"
        if palette_name not in self._palette_idx:
            self._palette_idx[palette_name] = len(self._palettes)
            self._palettes.append(palette_name)
        return self._palette_idx[palette_name]

    def _palette_for_sample(self, sample: NeighborhoodSample, terrace_z: float) -> str:
        if sample.wealth >= 0.74 and sample.seediness <= 0.24:
            return "cinder_metallurgy_lab" if sample.macro_role == "research_campus" else "cinder_command_obsidian"
        if sample.industrial_density >= 0.62 and sample.wealth < 0.48:
            return "cinder_slag_smelter"
        if sample.wealth < 0.36 or sample.seediness >= 0.58:
            return "cinder_soot_warren"
        if terrace_z >= TIER3_Z - 1.0:
            return "cinder_command_obsidian"
        return "cinder_ash_bazaar"

    def _is_inside_starport_clear(self, x: float, y: float, z: float, margin: float = 2.0) -> bool:
        if z < TIER3_Z - 4.0:
            return False
        for pad in STARPORT_PADS:
            px, py, _pz = pad["centre"]
            hw = 0.5 * pad["size_m"][0] + margin
            hd = 0.5 * pad["size_m"][1] + margin
            if abs(x - px) < hw and abs(y - py) < hd:
                return True
        return False

    def place(
        self,
        part_id: str,
        x: float,
        y: float,
        z: float,
        yaw_deg: float = 0.0,
        *,
        palette: str | None = None,
        scale: float = 1.0,
        pitch: float = 0.0,
        roll: float = 0.0,
        register_building: bool = False,
        reserve_radius: float = 0.0,
    ) -> bool:
        """Places one instance while enforcing ZERO forbidden assets & hard wealth exclusions."""
        low = part_id.lower()
        for bad in FORBIDDEN_ASSET_KEYWORDS:
            if bad in low:
                return False

        if register_building and self._is_inside_starport_clear(x, y, z, margin=4.0):
            return False

        sample = self.micro_field.sample(x, y)
        # HARD GATE 1: ZERO luxury command spires/citadels in poor soot-warren slums!
        if part_id in CF_LUXURY_PARTS and (sample.wealth < 0.52 or sample.seediness > 0.38):
            return False
        # HARD GATE 2: ZERO scrap soot-shanties in wealthy Obsidian Command Crown!
        if part_id in CF_SHANTY_PARTS and (sample.wealth >= 0.46 or z >= TIER3_Z - 2.0):
            return False
        # HARD GATE 3: ZERO grunge props / rusty catwalks in wealthy Command Crown plazas!
        if sample.wealth > 0.66 and (low.startswith(GRUNGE_PROP_PREFIXES) or "catwalk" in low):
            return False
        # HARD GATE 4: ZERO luxury mkhs_* props in poor soot-warren slums!
        if (sample.wealth < 0.38 or sample.seediness >= 0.58) and low.startswith(LUXURY_PROP_PREFIXES):
            return False

        pal = palette or self._palette_for_sample(sample, z)
        bi = self._get_block_idx(part_id)
        pi = self._get_palette_idx(pal)
        if abs(pitch) > 1e-3 or abs(roll) > 1e-3 or abs(scale - 1.0) > 1e-3:
            row = [
                bi, pi, round(x, 2), round(y, 2), round(z, 2),
                round(yaw_deg % 360.0, 1), round(pitch, 2), round(roll, 2), round(scale, 3),
            ]
        else:
            row = [bi, pi, round(x, 2), round(y, 2), round(z, 2), round(yaw_deg % 360.0, 1)]
        self.instances.append(row)
        self.part_counts[part_id] += 1
        self.placement_audit_rows.append((part_id, x, y, pal))

        if reserve_radius > 0.0:
            self.occ.add(x, y, z, reserve_radius)
        if register_building:
            self.building_records.append({
                "part_id": part_id,
                "x": round(x, 2),
                "y": round(y, 2),
                "z": round(z, 2),
                "yaw_deg": round(yaw_deg % 360.0, 1),
                "terrace_tier": cinder_terrace_tier(y, x),
                "neighborhood": sample.neighborhood_name,
                "wealth": round(sample.wealth, 3),
                "seediness": round(sample.seediness, 3),
                "industrial_density": round(sample.industrial_density, 3),
                "palette": pal,
            })
        return True

    def add_light(
        self,
        kind: str,
        x: float,
        y: float,
        z: float,
        rgb: tuple[float, float, float],
        lumens: int,
        radius_m: float = 28.0,
    ) -> None:
        self.lights.append({
            "kind": kind,
            "point": [round(x, 2), round(y, 2), round(z, 2)],
            "colour": [round(rgb[0], 3), round(rgb[1], 3), round(rgb[2], 3)],
            "lumens_suggested": int(lumens),
            "radius_m": round(radius_m, 1),
        })

    def _curve_step_xs(self, x_start: float, x_end: float, arc_step_m: float) -> list[float]:
        """Walks constant 2D arc-length steps along `y = caldera_curve_y(x)` for seamless curved runs."""
        xs: list[float] = []
        x = x_start
        while x <= x_end + 1e-3:
            xs.append(x)
            slope = caldera_curve_dy_dx(x)
            dx = arc_step_m / math.hypot(1.0, slope)
            x += dx
        return xs

    # -----------------------------------------------------------------------
    # Pass 1: Curved Basalt Heat Walls, Magma Canal Bridges, Radiators & Hoists
    # -----------------------------------------------------------------------
    def build_volcanic_perimeter_and_infra(self) -> None:
        # 1. Curved Northern Basalt Heat-Deflection Wall along Tier 3 Caldera Crest (`y_rel = 424 m`)
        for i, wx in enumerate(self._curve_step_xs(-310.0, 295.0, 23.8)):
            wy = tier_y_at(wx, 424.0)
            yaw = (180.0 + caldera_curve_yaw_deg(wx)) % 360.0  # -Y heat baffles face Caldera Rim (+Y)!
            self.place("cf_basalt_heat_wall", wx, wy, TIER3_Z, yaw, palette="cinder_command_obsidian", reserve_radius=12.0)
            if i % 3 == 0:
                self.add_light("heat_wall_beacon", wx, wy - 2.5, TIER3_Z + 15.2, (1.00, 0.52, 0.12), 24000, 34.0)

        # 2. Curved Southern Magma-Canal Retaining Embankments & Outer Volcanic Intake Levee!
        #    North quay wall hugs `y_rel = -238 m` (leaving openings at the 5 Magma Canal Bridgeheads)
        for i, qx in enumerate(self._curve_step_xs(-495.0, 495.0, 16.0)):
            if any(abs(qx - bx) < 9.5 for bx in MAGMA_BRIDGE_XS):
                continue
            cyaw = caldera_curve_yaw_deg(qx)
            qy = tier_y_at(qx, MAGMA_CANAL_NORTH_YREL + 2.0)
            self.place("gw_retaining_embankment_wall_16m", qx, qy, TIER1_Z - 1.4, cyaw, palette="cinder_slag_smelter")
            if i % 4 == 0:
                self.add_light("magma_quay_flood", qx, qy + 3.5, TIER1_Z + 4.8, (1.00, 0.46, 0.10), 26000, 34.0)

        # Outer South Levee basalt heat-baffle ramparts flanking the far bank of the curved Magma Canal!
        for i, lx in enumerate(self._curve_step_xs(-380.0, 380.0, 24.0)):
            if any(abs(lx - bx) < 15.0 for bx in MAGMA_BRIDGE_XS):
                continue
            cyaw = caldera_curve_yaw_deg(lx)
            ly = tier_y_at(lx, -314.0)
            self.place("cf_basalt_heat_wall", lx, ly, TIER1_Z, cyaw, palette="cinder_slag_smelter")

        # 3. 5 Twin-Span Arched `cf_lava_baffle_bridge` Crossings Spanning the 54m Molten Magma Canal!
        for bx in MAGMA_BRIDGE_XS:
            cyaw = caldera_curve_yaw_deg(bx)
            rad = math.radians(cyaw)
            # Curve normal pointing North (+Y-ish) across the curved Magma Canal
            nx, ny = -math.sin(rad), math.cos(rad)
            bridge_yaw = (90.0 + cyaw) % 360.0  # Bridge spans along local X -> aligns with curve normal!
            # Midpoint of canal is y_rel = -267 m; place two 28m arched spans end-to-end (-280.5 & -253.5)!
            mid_y = tier_y_at(bx, -267.0)
            for s_off in (-13.6, +13.6):
                px = bx + nx * s_off
                py = mid_y + ny * s_off
                self.place("cf_lava_baffle_bridge", px, py, TIER1_Z, bridge_yaw, palette="cinder_slag_smelter")
            self.add_light("lava_bridge_glow", bx, mid_y, TIER1_Z + 5.2, (1.00, 0.56, 0.14), 32000, 36.0)
            # Slag-pouring gantry crane hoist flanking the north bridgehead pier!
            self.place("mk_gantry_trolley_hoist", bx + 9.0, tier_y_at(bx + 9.0, -232.0), TIER1_Z, cyaw, palette="cinder_slag_smelter")

        # 4. Curved Stepped Basalt Retaining Cliffs along BOTH Scarps under Tier 2 (`+16m`) & Tier 3 (`+34m`)!
        for rx in self._curve_step_xs(-430.0, 430.0, 16.0):
            if any(abs(rx - ht["x"]) < 15.0 for ht in FOUNDRY_HOIST_TOWERS):
                continue
            if abs(rx - (-115.0)) < 11.0 or abs(rx - 125.0) < 11.0:
                continue
            cyaw = caldera_curve_yaw_deg(rx)
            self.place("gw_retaining_embankment_wall_16m", rx, tier_y_at(rx, SCARP1_Y1_YREL - 2.0), TIER2_Z - 1.35, cyaw, palette="cinder_slag_smelter")
            if -350.0 <= rx <= 440.0:
                self.place("gw_retaining_embankment_wall_16m", rx, tier_y_at(rx, SCARP2_Y1_YREL - 2.0), TIER3_Z - 1.35, cyaw, palette="cinder_command_obsidian")

        # Armored cliffside grand stairways along the 2 backup switchback corridors (`x = -115, +125`)
        for sx in (-115.0, 125.0):
            cyaw = caldera_curve_yaw_deg(sx)
            self.place("gw_concrete_grand_stairs_8m", sx, tier_y_at(sx, -35.0), TIER1_Z + 4.8, cyaw, palette="cinder_ash_bazaar")
            self.place("gw_concrete_grand_stairs_8m", sx, tier_y_at(sx, -25.0), TIER1_Z + 11.8, cyaw, palette="cinder_ash_bazaar")
            self.place("gw_concrete_grand_stairs_8m", sx, tier_y_at(sx, 195.0), TIER2_Z + 5.6, cyaw, palette="cinder_command_obsidian")
            self.place("gw_concrete_grand_stairs_8m", sx, tier_y_at(sx, 206.0), TIER2_Z + 13.6, cyaw, palette="cinder_command_obsidian")

        # 5. Curved Tier 2 Pressurized Ash-Shield Market Gallery (`y_rel = 88.0 m`, X = -150..+150 m)!
        for ax in self._curve_step_xs(-150.0, 150.0, 10.6):
            if abs(ax) < 17.0:
                continue  # Leave central skylight plaza open up to Obsidian Command Spire & peaks!
            ay = tier_y_at(ax, TIER2_AVE_YREL)
            cyaw = caldera_curve_yaw_deg(ax)
            self.place("cf_ash_shield_gallery", ax, ay, TIER2_Z, (90.0 + cyaw) % 360.0, palette="cinder_ash_bazaar")
            self.add_light("ash_gallery_heater", ax, ay, TIER2_Z + 8.6, (1.00, 0.58, 0.16), 22000, 22.0)
        for ay_rel in (22.0, 34.0, 46.0, 58.0, 118.0, 130.0, 142.0, 154.0):
            ay = tier_y_at(0.0, ay_rel)
            self.place("cf_ash_shield_gallery", 0.0, ay, TIER2_Z, caldera_curve_yaw_deg(0.0), palette="cinder_ash_bazaar")
            self.add_light("ash_gallery_heater", 0.0, ay, TIER2_Z + 8.6, (1.00, 0.58, 0.16), 20000, 22.0)

        # 6. Curved Molten-Ore & Slag-Slurry Industrial Pipeline Arteries (`cf_ore_pipeline_conduit`)!
        for gx in self._curve_step_xs(-310.0, 440.0, 16.0):
            if any(abs(gx - ht["x"]) < 13.0 for ht in FOUNDRY_HOIST_TOWERS):
                continue
            cyaw = caldera_curve_yaw_deg(gx)
            self.place("cf_ore_pipeline_conduit", gx, tier_y_at(gx, -62.0), TIER1_Z, cyaw, palette="cinder_slag_smelter")
        for gx in self._curve_step_xs(-330.0, 360.0, 16.0):
            if any(abs(gx - ht["x"]) < 13.0 for ht in FOUNDRY_HOIST_TOWERS):
                continue
            cyaw = caldera_curve_yaw_deg(gx)
            self.place("cf_ore_pipeline_conduit", gx, tier_y_at(gx, 10.0), TIER2_Z, cyaw, palette="cinder_ash_bazaar")
        for gx in self._curve_step_xs(-280.0, 450.0, 18.0):
            if any(abs(gx - ht["x"]) < 13.0 for ht in FOUNDRY_HOIST_TOWERS):
                continue
            cyaw = caldera_curve_yaw_deg(gx)
            self.place("cf_ore_pipeline_conduit", gx, tier_y_at(gx, 236.0), TIER3_Z, cyaw, palette="cinder_command_obsidian")

        # 7. Giant Thermal Radiator Fin Towers (`cf_heat_radiator_fin_tower`):
        #    Hero Command Crown Thermal Radiator Array (Tier 3) + Smelter Row heat-rejection spires!
        radiator_rel_spots = [
            # Giant Thermal Radiator Array framing Obsidian Command Spire on Tier 3 (`Z = +34 m`)!
            (-36.0, 388.0, TIER3_Z, "cinder_command_obsidian"),
            (-18.0, 396.0, TIER3_Z, "cinder_command_obsidian"),
            (+18.0, 396.0, TIER3_Z, "cinder_command_obsidian"),
            (+36.0, 388.0, TIER3_Z, "cinder_command_obsidian"),
            (+64.0, 384.0, TIER3_Z, "cinder_command_obsidian"),
            (-112.0, 388.0, TIER3_Z, "cinder_command_obsidian"),
            (-184.0, 384.0, TIER3_Z, "cinder_command_obsidian"),
            (+184.0, 392.0, TIER3_Z, "cinder_command_obsidian"),
            (+486.0, 382.0, TIER3_Z, "cinder_command_obsidian"),
            # Slag-Pour Smelter Row heavy heat-rejection towers (East Tier 1, `Z = 0 m`)!
            (238.0, -96.0, TIER1_Z, "cinder_slag_smelter"),
            (312.0, -98.0, TIER1_Z, "cinder_slag_smelter"),
            (388.0, -100.0, TIER1_Z, "cinder_slag_smelter"),
            (256.0, -210.0, TIER1_Z, "cinder_slag_smelter"),
            (336.0, -210.0, TIER1_Z, "cinder_slag_smelter"),
            (416.0, -206.0, TIER1_Z, "cinder_slag_smelter"),
            (456.0, -152.0, TIER1_Z, "cinder_slag_smelter"),
            (166.0, -86.0, TIER1_Z, "cinder_slag_smelter"),
            # Mid-tier Foundry & Metallurgy thermal exchange spires (Tier 2, `Z = +16 m`)!
            (-146.0, -82.0, TIER1_Z, "cinder_slag_smelter"),
            (172.0, 158.0, TIER2_Z, "cinder_ash_bazaar"),
            (-172.0, 158.0, TIER2_Z, "cinder_metallurgy_lab"),
            (372.0, 150.0, TIER2_Z, "cinder_ash_bazaar"),
        ]
        for rx, ry_rel, rz, rpal in radiator_rel_spots:
            ry = tier_y_at(rx, ry_rel)
            yaw = (caldera_curve_yaw_deg(rx) + self.rng.choice([0.0, 45.0, 90.0])) % 360.0
            self.place("cf_heat_radiator_fin_tower", rx, ry, rz, yaw, palette=rpal, reserve_radius=5.8)
            self.add_light("radiator_core_glow", rx, ry, rz + 26.5, (1.00, 0.36, 0.06), 34000, 38.0)

        # 8. Physicalize ALL 4 Heavy Cliffside Freight Hoist Towers on the curved basalt scarps
        #    + Canonical Track E1 `elevators[]` (`domain="foundry_hoist"`)!
        for ht in FOUNDRY_HOIST_TOWERS:
            fx = float(ht["x"])
            fyaw = float(ht["yaw_deg"])
            stops_z = [float(z) for z in ht["stops_z_m"]]
            y_stops = [float(y) for y in ht["y_stops"]]
            labels = list(ht["stop_labels"])
            df = [float(v) for v in ht["door_facing"]]
            cab_yaw = math.degrees(math.atan2(df[0], -df[1])) % 360.0
            cab_pid = str(ht["cab_part_id"])
            cab_mesh = cim.UE_MESH_PATHS.get(cab_pid, f"/Game/Art/Modular/OutpostInteriorIndustrialKit/SM_{cab_pid}.SM_{cab_pid}")

            for span in ht["cliff_spans"]:
                x0, y0, z0 = span["from"]
                x1, y1, z1 = span["to"]
                self.place("cf_heavy_foundry_hoist_tower", x0, y0, z0, fyaw, palette="cinder_command_obsidian")
                self.place("cf_heavy_foundry_hoist_tower", x1, y1, z1 - 16.0, fyaw, palette="cinder_command_obsidian")
                self.add_light("hoist_station_glow", x0, y0 - 4.0, z0 + 4.2, (1.00, 0.54, 0.14), 24000, 28.0)
                self.add_light("hoist_station_glow", x1, y1 - 4.0, z1 + 4.2, (1.00, 0.62, 0.20), 24000, 28.0)

            stops_rec: list[dict[str, Any]] = []
            call_panels: list[dict[str, Any]] = []
            walk_links: list[list[list[float]]] = []
            for fi, (lbl, sy, sz) in enumerate(zip(labels, y_stops, stops_z)):
                portal = [round(fx + df[0] * 3.6, 3), round(sy + df[1] * 3.6, 3), round(sz, 3)]
                cab_pt = [round(fx, 3), round(sy, 3), round(sz, 3)]
                stops_rec.append({
                    "floor_idx": fi,
                    "label": lbl,
                    "z_m": round(sz, 3),
                    "portal_pos": portal,
                    "door_facing": df,
                })
                rx_side, ry_side = -df[1], df[0]
                call_panels.append({
                    "floor_idx": fi,
                    "pos": [round(portal[0] + rx_side * 2.2, 3), round(portal[1] + ry_side * 2.2, 3), round(sz + 1.38, 3)],
                    "facing": df,
                })
                walk_links.append([portal, cab_pt])
                if fi > 0:
                    prev_cab = [round(fx, 3), round(y_stops[fi - 1], 3), round(stops_z[fi - 1], 3)]
                    walk_links.append([prev_cab, cab_pt])

            self.hoist_elevators.append({
                "shaft_id": ht["shaft_id"],
                "name": ht["name"],
                "domain": "foundry_hoist",
                "style": ht["style"],
                "district": ht["district"],
                "shaft_part_id": ht["shaft_part_id"],
                "cab_part_id": cab_pid,
                "cab_ue_static_mesh": cab_mesh,
                "cab_size_m": list(ht["cab_size_m"]),
                "speed_mps": float(ht["speed_mps"]),
                "stops_z_m": [round(z, 3) for z in stops_z],
                "stops": stops_rec,
                "cab_pos": [round(fx, 3), round(y_stops[0], 3), round(stops_z[0], 3)],
                "cab_yaw_deg": round(cab_yaw, 2),
                "call_panels": call_panels,
                "walk_links": walk_links,
                "cliff_spans": ht["cliff_spans"],
            })

    # -----------------------------------------------------------------------
    # Pass 2: Curved Hero Landmarks, Micro-Neighborhood Infill & Street Dressing
    # -----------------------------------------------------------------------
    def build_hero_landmarks_and_buildings(self) -> None:
        # 1. Flagship Tier 3 Obsidian Command Crown & Starport Citadel (Z = +34.0 m)
        hero_tier3_rel = [
            # Crown Jewel 58m Obsidian Command Citadel Spire overlooking unobstructed forecourt!
            ("cf_obsidian_command_spire",   0.0, 354.0, TIER3_Z, 0.0,   "cinder_command_obsidian"),
            # Command Council Citadels flanking West & East of the Command Forecourt & Thermal Radiator Terrace
            ("cf_command_council_citadel", -78.0, 356.0, TIER3_Z, -10.0, "cinder_command_obsidian"),
            ("cf_command_council_citadel", +80.0, 350.0, TIER3_Z, +10.0, "cinder_command_obsidian"),
            ("cf_command_council_citadel", -156.0, 352.0, TIER3_Z, -6.0, "cinder_command_obsidian"),
            ("cf_command_council_citadel", -312.0, 346.0, TIER3_Z, 0.0,  "cinder_command_obsidian"),
            ("cf_command_council_citadel", -382.0, 346.0, TIER3_Z, 0.0,  "cinder_command_obsidian"),
            ("cf_command_council_citadel", -312.0, 286.0, TIER3_Z, 180.0, "cinder_command_obsidian"),
            ("cf_command_council_citadel", +146.0, 354.0, TIER3_Z, +8.0, "cinder_command_obsidian"),
            ("cf_command_council_citadel", -232.0, 354.0, TIER3_Z, 0.0,  "cinder_command_obsidian"),
            # Orbital Ore-Launch Flight Control Tower overlooking Pads Alpha, Beta, Gamma
            ("cf_ore_launch_atc_tower",    204.0, 326.0, TIER3_Z, 270.0, "cinder_command_obsidian"),
            # Stepped Geothermal Core Towers & Metallurgy Assay Labs framing Tier 3 skyline
            ("cf_geothermal_core_tower",  -108.0, 294.0, TIER3_Z, 0.0,   "cinder_command_obsidian"),
            ("cf_geothermal_core_tower",  +106.0, 292.0, TIER3_Z, 0.0,   "cinder_command_obsidian"),
            ("cf_geothermal_core_tower",  -168.0, 286.0, TIER3_Z, 0.0,   "cinder_command_obsidian"),
            ("cf_geothermal_core_tower",  +158.0, 288.0, TIER3_Z, 0.0,   "cinder_command_obsidian"),
            ("cf_metallurgy_assay_lab",   -248.0, 294.0, TIER3_Z, 0.0,   "cinder_metallurgy_lab"),
            ("cf_metallurgy_assay_lab",   -386.0, 286.0, TIER3_Z, 180.0, "cinder_metallurgy_lab"),
        ]
        for pid, hx, hy_rel, hz, yaw_off, pal in hero_tier3_rel:
            hy = tier_y_at(hx, hy_rel)
            yaw = (caldera_curve_yaw_deg(hx) + yaw_off) % 360.0
            sp = CF_PART_SPECS_BY_ID[pid]
            rad = 0.5 * max(sp["bounds_max"][0] - sp["bounds_min"][0], sp["bounds_max"][1] - sp["bounds_min"][1]) + 4.5
            self.place(pid, hx, hy, hz, yaw, palette=pal, register_building=True, reserve_radius=rad)
            rad_y = math.radians(yaw)
            nx, ny = math.sin(rad_y), -math.cos(rad_y)
            d_front = abs(sp["bounds_min"][1]) + 2.5
            self.npc_spots.append({
                "name": f"{pid}_{int(hx)}_{int(hy_rel)}",
                "point": [round(hx + nx * d_front, 2), round(hy + ny * d_front, 2), round(hz, 2)],
                "facing": [round(nx, 3), round(ny, 3), 0.0],
                "terrace": 3,
            })

        # 2. Flagship Tier 2 Pressurized Ash-Veil Market Arcade & Basalt Metallurgy Court (Z = +16.0 m)
        hero_tier2_rel = [
            # Basalt Metallurgy Court (West Tier 2 — high-wealth engineering research campus!)
            ("cf_metallurgy_assay_lab",  -274.0, 128.0, TIER2_Z, 0.0,   "cinder_metallurgy_lab"),
            ("cf_metallurgy_assay_lab",  -216.0,  52.0, TIER2_Z, 180.0, "cinder_metallurgy_lab"),
            ("cf_metallurgy_assay_lab",  -274.0,  54.0, TIER2_Z, 180.0, "cinder_metallurgy_lab"),
            ("cf_geothermal_core_tower", -206.0, 134.0, TIER2_Z, 0.0,   "cinder_metallurgy_lab"),
            # Pressurized Ash-Veil Market Arcade Storefront Halls hugging BOTH flanks of curved promenade!
            ("cf_foundry_bazaar_hall",   -114.0,  68.0, TIER2_Z, 180.0, "cinder_ash_bazaar"),
            ("cf_foundry_bazaar_hall",    -78.0,  68.0, TIER2_Z, 180.0, "cinder_ash_bazaar"),
            ("cf_foundry_bazaar_hall",    -42.0,  68.0, TIER2_Z, 180.0, "cinder_ash_bazaar"),
            ("cf_foundry_bazaar_hall",    +42.0,  68.0, TIER2_Z, 180.0, "cinder_ash_bazaar"),
            ("cf_foundry_bazaar_hall",    +78.0,  68.0, TIER2_Z, 180.0, "cinder_ash_bazaar"),
            ("cf_foundry_bazaar_hall",   +114.0,  68.0, TIER2_Z, 180.0, "cinder_ash_bazaar"),
            ("cf_foundry_bazaar_hall",   -114.0, 108.0, TIER2_Z, 0.0,   "cinder_ash_bazaar"),
            ("cf_foundry_bazaar_hall",    -78.0, 108.0, TIER2_Z, 0.0,   "cinder_ash_bazaar"),
            ("cf_foundry_bazaar_hall",    -42.0, 108.0, TIER2_Z, 0.0,   "cinder_ash_bazaar"),
            ("cf_foundry_bazaar_hall",    +42.0, 108.0, TIER2_Z, 0.0,   "cinder_ash_bazaar"),
            ("cf_foundry_bazaar_hall",    +78.0, 108.0, TIER2_Z, 0.0,   "cinder_ash_bazaar"),
            ("cf_foundry_bazaar_hall",   +114.0, 108.0, TIER2_Z, 0.0,   "cinder_ash_bazaar"),
            # Towering Geothermal Core Spires rising directly behind the Bazaar for dramatic Shot 2 skyline!
            ("cf_geothermal_core_tower",  -38.0, 148.0, TIER2_Z, 0.0,   "cinder_command_obsidian"),
            ("cf_geothermal_core_tower",  +38.0, 148.0, TIER2_Z, 0.0,   "cinder_command_obsidian"),
            ("cf_geothermal_core_tower",  +92.0, 146.0, TIER2_Z, 0.0,   "cinder_ash_bazaar"),
            ("cf_geothermal_core_tower",  -92.0, 146.0, TIER2_Z, 0.0,   "cinder_ash_bazaar"),
            ("cf_geothermal_core_tower", +152.0,  54.0, TIER2_Z, 180.0, "cinder_ash_bazaar"),
            ("cf_geothermal_core_tower", -152.0,  54.0, TIER2_Z, 180.0, "cinder_metallurgy_lab"),
            # Forgewrights' Gallery East
            ("cf_basalt_terrace_hab",    +248.0, 128.0, TIER2_Z, 0.0,   "cinder_ash_bazaar"),
            ("cf_basalt_terrace_hab",    +248.0,  54.0, TIER2_Z, 180.0, "cinder_ash_bazaar"),
            ("cf_geothermal_core_tower", +316.0, 126.0, TIER2_Z, 0.0,   "cinder_ash_bazaar"),
        ]
        for pid, hx, hy_rel, hz, yaw_off, pal in hero_tier2_rel:
            hy = tier_y_at(hx, hy_rel)
            yaw = (caldera_curve_yaw_deg(hx) + yaw_off) % 360.0
            sp = CF_PART_SPECS_BY_ID[pid]
            rad = 0.5 * max(sp["bounds_max"][0] - sp["bounds_min"][0], sp["bounds_max"][1] - sp["bounds_min"][1]) + 3.2
            self.place(pid, hx, hy, hz, yaw, palette=pal, register_building=True, reserve_radius=rad)
            rad_y = math.radians(yaw)
            nx, ny = math.sin(rad_y), -math.cos(rad_y)
            d_front = abs(sp["bounds_min"][1]) + 2.4
            self.npc_spots.append({
                "name": f"{pid}_{int(hx)}_{int(hy_rel)}",
                "point": [round(hx + nx * d_front, 2), round(hy + ny * d_front, 2), round(hz, 2)],
                "facing": [round(nx, 3), round(ny, 3), 0.0],
                "terrace": 2,
            })

        # 3. Flagship Tier 1 Curved Caldera Magma Quay & Slag-Pour Smelter Row (Z = 0.0 m)
        hero_tier1_rel = [
            # Monumental Slag Crucible Bastions anchoring East Slag-Pour Smelter Row!
            ("cf_slag_crucible_bastion", +284.0, -114.0, TIER1_Z, 0.0,   "cinder_slag_smelter"),
            ("cf_slag_crucible_bastion", +368.0, -116.0, TIER1_Z, 0.0,   "cinder_slag_smelter"),
            ("cf_slag_crucible_bastion", +324.0, -188.0, TIER1_Z, 180.0, "cinder_slag_smelter"),
            ("cf_smelter_foundry_hall",  +246.0, -186.0, TIER1_Z, 180.0, "cinder_slag_smelter"),
            ("cf_smelter_foundry_hall",  +406.0, -186.0, TIER1_Z, 180.0, "cinder_slag_smelter"),
            # Caldera Magma Quay Customs & Smelter Transfer Halls (kept clear of Shot 4 sightline!)
            ("cf_foundry_bazaar_hall",    +52.0, -118.0, TIER1_Z, 0.0,   "cinder_ash_bazaar"),
            ("cf_foundry_bazaar_hall",    +52.0, -190.0, TIER1_Z, 180.0, "cinder_ash_bazaar"),
            ("cf_slag_crucible_bastion", +138.0, -120.0, TIER1_Z, 0.0,   "cinder_slag_smelter"),
            ("cf_smelter_foundry_hall",  -126.0, -122.0, TIER1_Z, 0.0,   "cinder_slag_smelter"),
            ("cf_ore_launch_atc_tower",   -16.0, -198.0, TIER1_Z, 0.0,   "cinder_slag_smelter"),
        ]
        for pid, hx, hy_rel, hz, yaw_off, pal in hero_tier1_rel:
            hy = tier_y_at(hx, hy_rel)
            yaw = (caldera_curve_yaw_deg(hx) + yaw_off) % 360.0
            sp = CF_PART_SPECS_BY_ID[pid]
            rad = 0.5 * max(sp["bounds_max"][0] - sp["bounds_min"][0], sp["bounds_max"][1] - sp["bounds_min"][1]) + 4.2
            self.place(pid, hx, hy, hz, yaw, palette=pal, register_building=True, reserve_radius=rad)
            rad_y = math.radians(yaw)
            nx, ny = math.sin(rad_y), -math.cos(rad_y)
            d_front = abs(sp["bounds_min"][1]) + 2.4
            self.npc_spots.append({
                "name": f"{pid}_{int(hx)}_{int(hy_rel)}",
                "point": [round(hx + nx * d_front, 2), round(hy + ny * d_front, 2), round(hz, 2)],
                "facing": [round(nx, 3), round(ny, 3), 0.0],
                "terrace": 1,
            })

        # 4. Curved Organic Micro-Neighborhood Building Clusters across ALL 3 Volcanic Tiers!
        self._populate_curved_terrace_infill(
            terrace_z=TIER1_Z,
            x_range=(-530, 500, 23),
            y_rel_rows=(-214.0, -182.0, -118.0, -86.0),
            avenue_y_rel=TIER1_AVE_YREL,
        )
        self._populate_curved_terrace_infill(
            terrace_z=TIER2_Z,
            x_range=(-530, 490, 24),
            y_rel_rows=(34.0, 62.0, 122.0, 158.0),
            avenue_y_rel=TIER2_AVE_YREL,
        )
        self._populate_curved_terrace_infill(
            terrace_z=TIER3_Z,
            x_range=(-460, 188, 26),
            y_rel_rows=(266.0, 314.0, 384.0),
            avenue_y_rel=TIER3_AVE_YREL,
        )

        # 5. Dense Organic Curved Cinder-Soot Workers' Warren strictly inside West Poor Slums!
        self._populate_soot_warren_slums(x_min=-540, x_max=-198, y_rel_min=-222, y_rel_max=-72, z=TIER1_Z)
        self._populate_soot_warren_slums(x_min=-540, x_max=-380, y_rel_min=18, y_rel_max=158, z=TIER2_Z)

        # 6. Rich Curated Street-Level Market Promenade, Command Forecourt, Hoist & Warren Dressing!
        self.build_ash_market_and_terrace_props()

    def build_ash_market_and_terrace_props(self) -> None:
        """Dresses the curved Ash-Veil Market Arcade, Command Forecourt, Hoist Stations, Smelter Row
        & Cinder-Soot Warren with 100% REAL verified on-disk micro_kit GLB street props!"""
        # A. Ash-Veil Market Arcade Pressurized Foundry Promenade (Tier 2, y_rel = 88.0 m!)
        cy_plaza = tier_y_at(0.0, TIER2_AVE_YREL)
        cyaw0 = caldera_curve_yaw_deg(0.0)
        self.place("mkst_kinetic_plaza_wind_sculpture_5m", 0.0, cy_plaza, TIER2_Z, cyaw0, palette="cinder_command_obsidian")
        for dx, dy, byaw in ((-9.5, -7.0, 35.0), (+9.5, -7.0, 325.0), (-9.5, +7.0, 145.0), (+9.5, +7.0, 215.0)):
            self.place("mkst_terraced_amphitheater_bench_6m", dx, cy_plaza + dy, TIER2_Z, (cyaw0 + byaw) % 360.0, palette="cinder_ash_bazaar")
        self.place("mkst_neighborhood_holo_map_kiosk_3m", -13.0, cy_plaza - 3.5, TIER2_Z, (cyaw0 + 90.0) % 360.0, palette="cinder_ash_bazaar")
        self.place("mkvm_vertical_district_address_pylon_5m", +13.5, cy_plaza + 3.5, TIER2_Z, (cyaw0 + 270.0) % 360.0, palette="cinder_command_obsidian")

        arcade_left_props = (
            "mkst_street_food_synth_cart_3m",
            "mkst_cafe_bistro_patio_set_3m",
            "mkvm_alley_crate_barrel_alcove_3m",
            "mkst_terraced_amphitheater_bench_6m",
            "mkst_neighborhood_holo_map_kiosk_3m",
            "mkst_parcel_drop_locker_bank_4m",
        )
        arcade_right_props = (
            "mkst_cafe_bistro_patio_set_3m",
            "mkst_street_food_synth_cart_3m",
            "mkst_terraced_amphitheater_bench_6m",
            "mkvm_alley_crate_barrel_alcove_3m",
            "mkvm_alley_folding_noodle_table_2m",
            "mkst_low_path_bollard_cluster_4m",
        )
        for idx_p, ax in enumerate(self._curve_step_xs(-142.0, 142.0, 9.5)):
            if abs(ax) < 16.5:
                continue
            ay = tier_y_at(ax, TIER2_AVE_YREL)
            cyaw = caldera_curve_yaw_deg(ax)
            rad = math.radians(cyaw)
            nx, ny = -math.sin(rad), math.cos(rad)

            # Central recessed glowing thermal vent trench drain grates along promenade spine!
            self.place("mkst_recessed_trench_drain_grate_4m", ax, ay, TIER2_Z + 0.02, cyaw, palette="cinder_ash_bazaar")
            lp = arcade_left_props[idx_p % len(arcade_left_props)]
            self.place(lp, ax + nx * 4.2, ay + ny * 4.2, TIER2_Z, cyaw, palette="cinder_ash_bazaar")
            rp = arcade_right_props[idx_p % len(arcade_right_props)]
            self.place(rp, ax - nx * 4.2, ay - ny * 4.2, TIER2_Z, (cyaw + 180.0) % 360.0, palette="cinder_ash_bazaar")
            if idx_p % 2 == 0:
                self.place("mkvm_alley_overhead_lantern_span_6m", ax, ay, TIER2_Z + 5.4, (cyaw + 90.0) % 360.0, palette="cinder_ash_bazaar")

        # B. Obsidian Command Crown Forecourt Plaza Props (Tier 3 — high wealth >= 0.78!)
        for ox in (-36.0, -18.0, +18.0, +36.0):
            cyaw = caldera_curve_yaw_deg(ox)
            self.place("mkhs_ceremonial_banner_pylon_6m", ox, tier_y_at(ox, 276.0), TIER3_Z, cyaw, palette="cinder_command_obsidian")
            self.place("mkst_tall_civic_streetlamp_7m", ox, tier_y_at(ox, 304.0), TIER3_Z, cyaw, palette="cinder_command_obsidian")
        for mx, my_rel in ((-14.0, 324.0), (+14.0, 324.0), (-30.0, 316.0), (+30.0, 316.0)):
            cyaw = caldera_curve_yaw_deg(mx)
            self.place("mkhs_brass_wayfinding_monolith_3m", mx, tier_y_at(mx, my_rel), TIER3_Z, cyaw, palette="cinder_command_obsidian")
        self.place("mkhs_gilded_astrolabe_sculpture_4m", 0.0, tier_y_at(0.0, 296.0), TIER3_Z, caldera_curve_yaw_deg(0.0), palette="cinder_command_obsidian")
        for bx in (-22.0, +22.0):
            self.place("mkst_terraced_amphitheater_bench_6m", bx, tier_y_at(bx, 290.0), TIER3_Z, caldera_curve_yaw_deg(bx), palette="cinder_command_obsidian")

        # C. Foundry Freight Hoist Station Shelters, Control Kiosks & Lamps on ALL 4 hoist towers!
        for ht in FOUNDRY_HOIST_TOWERS:
            fx = float(ht["x"])
            fyaw = float(ht["yaw_deg"])
            rad = math.radians(fyaw)
            tx, ty = math.cos(rad), math.sin(rad)
            for sy, sz in zip(ht["y_stops"], ht["stops_z_m"]):
                self.place("mktr_platform_bench_and_shelter_6m", fx + tx * 8.2, sy + ty * 8.2, sz, fyaw, palette="cinder_command_obsidian")
                self.place("mktr_ticket_holo_kiosk_2m", fx - tx * 7.2, sy - ty * 7.2, sz, fyaw, palette="cinder_ash_bazaar")
                self.place("mkst_tall_civic_streetlamp_7m", fx + tx * 11.5, sy + ty * 11.5 - 3.0, sz, fyaw, palette="cinder_command_obsidian")

        # D. Tier 1 West Cinder-Soot Workers' Warren Gritty Props (strictly poor warren wealth < 0.36!)
        warren_props = (
            "mku_blackmarket_stall_canopy_4m",
            "mku_oil_drum_spill_cluster_2m",
            "mku_metal_milk_crate_stack_1m",
            "mku_steam_vent_grate_2m",
            "mku_tangled_pipe_manifold_4m",
            "mku_alley_steam_chimney_4m",
        )
        for idx_s, sx in enumerate(range(-500, -230, 24)):
            sy = tier_y_at(float(sx), TIER1_AVE_YREL + (-7.5 if idx_s % 2 == 0 else 7.5))
            pid_s = warren_props[idx_s % len(warren_props)]
            self.place(pid_s, float(sx), sy, TIER1_Z, (caldera_curve_yaw_deg(float(sx)) + (idx_s * 37) % 180) % 360.0, palette="cinder_soot_warren")

        # E. Tier 1 East Slag-Pour Smelter Row Heavy Foundry Machinery & Tier 3 Starport Pad Beacons
        for gx in (238.0, 314.0, 390.0):
            cyaw = caldera_curve_yaw_deg(gx)
            self.place("mk_cryo_sphere_cluster", gx, tier_y_at(gx, -152.0), TIER1_Z, cyaw, palette="cinder_slag_smelter")
            self.place("mk_floodlight_bank", gx + 12.0, tier_y_at(gx + 12.0, -144.0), TIER1_Z, cyaw, palette="cinder_slag_smelter")
            self.place("mkh_welding_bot_arm_pedestal", gx - 12.0, tier_y_at(gx - 12.0, -158.0), TIER1_Z, cyaw, palette="cinder_slag_smelter")
            self.place("mkh_mobile_power_apu_cart", gx + 20.0, tier_y_at(gx + 20.0, -162.0), TIER1_Z, cyaw, palette="cinder_slag_smelter")
        for pad in STARPORT_PADS:
            px, py, pz = pad["centre"]
            pw = 0.5 * pad["size_m"][0] + 4.0
            for dx, dy in ((-pw, -pw * 0.6), (+pw, -pw * 0.6), (-pw, +pw * 0.6), (+pw, +pw * 0.6)):
                self.place("mk_deck_strobe_bollard", px + dx, py + dy, pz, 0.0, palette="cinder_command_obsidian")

    def _select_cf_building_for_sample(self, sample: NeighborhoodSample, terrace_z: float) -> str:
        """Selects an authentic Cinder Foundry building shell strictly obeying hard wealth/seediness gates."""
        w = sample.wealth
        s = sample.seediness
        ind = sample.industrial_density
        role = sample.macro_role

        if terrace_z >= TIER3_Z - 1.0:
            if w >= 0.78 and s <= 0.22:
                pool = (
                    "cf_command_council_citadel",
                    "cf_geothermal_core_tower",
                    "cf_metallurgy_assay_lab",
                    "cf_basalt_terrace_hab",
                )
            else:
                pool = (
                    "cf_geothermal_core_tower",
                    "cf_basalt_terrace_hab",
                    "cf_metallurgy_assay_lab",
                    "cf_foundry_bazaar_hall",
                )
            return self.rng.choice(pool)

        if (w < 0.36 or s >= 0.58) and ind < 0.72:
            return "cf_soot_warren_shanty"

        if ind >= 0.62 and w < 0.48:
            pool = ("cf_smelter_foundry_hall", "cf_slag_crucible_bastion", "cf_basalt_terrace_hab", "cf_soot_warren_shanty")
            return self.rng.choice(pool)

        if role == "research_campus" and w >= 0.68 and s <= 0.26:
            pool = ("cf_metallurgy_assay_lab", "cf_geothermal_core_tower", "cf_basalt_terrace_hab")
            return self.rng.choice(pool)

        if w >= 0.60 and s <= 0.32:
            pool = ("cf_geothermal_core_tower", "cf_basalt_terrace_hab", "cf_foundry_bazaar_hall", "cf_metallurgy_assay_lab")
            return self.rng.choice(pool)

        pool = ("cf_basalt_terrace_hab", "cf_foundry_bazaar_hall", "cf_smelter_foundry_hall")
        return self.rng.choice(pool)

    def _populate_curved_terrace_infill(
        self,
        *,
        terrace_z: float,
        x_range: tuple[int, int, int],
        y_rel_rows: tuple[float, ...],
        avenue_y_rel: float,
    ) -> None:
        """Places organic staggered building clusters curved seamlessly along `caldera_curve_y(x)`."""
        x0, x1, x_step = x_range
        for r_idx, ry_rel in enumerate(y_rel_rows):
            x_stagger = (x_step * 0.48) if (r_idx % 2 == 1) else 0.0
            for ix, rx_i in enumerate(range(x0, x1 + 1, x_step)):
                rx = float(rx_i) + x_stagger
                if abs(rx) < 24.0 or any(abs(rx - ht["x"]) < 19.0 for ht in FOUNDRY_HOIST_TOWERS):
                    continue
                if abs(ry_rel - avenue_y_rel) < 17.0:
                    continue
                if _hash2(int(rx_i // 26) + r_idx * 17, int(terrace_z) + 109) < 0.12:
                    continue
                jx = rx + self.rng.uniform(-4.5, 4.5)
                jy_rel = ry_rel + self.rng.uniform(-4.2, 4.2)
                jy = tier_y_at(jx, jy_rel)
                if not cinder_valid_land(jx, jy):
                    continue
                sample = self.micro_field.sample(jx, jy)
                pid = self._select_cf_building_for_sample(sample, terrace_z)
                sp = CF_PART_SPECS_BY_ID[pid]
                bw = sp["bounds_max"][0] - sp["bounds_min"][0]
                bd = sp["bounds_max"][1] - sp["bounds_min"][1]
                rad = 0.5 * math.hypot(bw, bd) + 2.0
                if self.occ.overlaps(jx, jy, terrace_z, rad):
                    continue
                base_yaw = caldera_curve_yaw_deg(jx)
                face_flip = 180.0 if jy_rel < avenue_y_rel else 0.0
                yaw = (base_yaw + face_flip + self.rng.uniform(-6.5, 6.5)) % 360.0
                if self.place(pid, jx, jy, terrace_z, yaw, register_building=True, reserve_radius=rad):
                    if ix % 4 == 0:
                        lprof = self.micro_field.prop_and_lighting_profile(sample)
                        ryaw = math.radians(yaw)
                        lx = jx + math.sin(ryaw) * (bd * 0.5 + 3.0)
                        ly = jy - math.cos(ryaw) * (bd * 0.5 + 3.0)
                        self.add_light(
                            "foundry_street_lamp",
                            lx, ly, terrace_z + 6.2,
                            lprof.light_rgb, lprof.light_lumens, 24.0,
                        )

    def _populate_soot_warren_slums(
        self,
        *,
        x_min: int,
        x_max: int,
        y_rel_min: int,
        y_rel_max: int,
        z: float,
    ) -> None:
        """Packs dense organic curved scrap-shanty dwellings into poor West Cinder-Soot Warren."""
        for yr in range(y_rel_min, y_rel_max, 14):
            if abs(yr - TIER1_AVE_YREL) < 12 or abs(yr - TIER2_AVE_YREL) < 12:
                continue
            for x in range(x_min, x_max, 15):
                jx = float(x) + self.rng.uniform(-2.6, 2.6)
                jy_rel = float(yr) + self.rng.uniform(-2.4, 2.4)
                jy = tier_y_at(jx, jy_rel)
                if not cinder_valid_land(jx, jy):
                    continue
                sample = self.micro_field.sample(jx, jy)
                if sample.wealth >= 0.44 or sample.seediness < 0.46:
                    continue
                if self.occ.overlaps(jx, jy, z, 7.2):
                    continue
                yaw = (caldera_curve_yaw_deg(jx) + self.rng.choice([0.0, 90.0, 180.0, 270.0]) + self.rng.uniform(-16.0, 16.0)) % 360.0
                self.place(
                    "cf_soot_warren_shanty", jx, jy, z, yaw,
                    palette="cinder_soot_warren",
                    register_building=True,
                    reserve_radius=7.0,
                )

    # -----------------------------------------------------------------------
    # Pass 3: Tier 2 — Curved Balanced Multi-Tier 3D Pathway Graph Engine
    # -----------------------------------------------------------------------
    def build_three_tier_pathway_graphs(self) -> None:
        """Runs `pathway_graph_engine.generate_city_pathway_graph(..., density="balanced")` along
        all 3 curved volcanic caldera tiers and stitches them 100% 3D BFS-walkable."""

        def _make_curved_terrace_specs(
            tier_id: str,
            z_level: float,
            cols_x: list[float],
            rows_y_rel: list[float],
            ave_y_rel: float,
            plaza_col_row: tuple[int, int] | None = None,
        ) -> tuple[list[CityBlockSpec], list[AvenueSpec], list[TransitLineSpec]]:
            blocks: list[CityBlockSpec] = []
            for r_i, cy_rel in enumerate(rows_y_rel):
                for c_i, cx in enumerate(cols_x):
                    cy = tier_y_at(cx, cy_rel)
                    cyaw = caldera_curve_yaw_deg(cx)
                    s = self.micro_field.sample(cx, cy)
                    if z_level >= TIER3_Z - 1.0 or (s.wealth >= 0.68 and s.seediness <= 0.25):
                        style = "civic_capitol" if z_level >= TIER3_Z - 1.0 else "metallurgy_research"
                    elif s.industrial_density >= 0.60:
                        style = "refinery_industrial"
                    else:
                        style = "civic_midtown"
                    blocks.append(
                        CityBlockSpec(
                            block_id=f"{tier_id}_b_{r_i}_{c_i}",
                            cx=round(cx, 2), cy=round(cy, 2),
                            width_m=52.0, depth_m=48.0,
                            yaw_deg=round(cyaw, 2),
                            district=tier_id,
                            style=style,
                            building_height_m=22.0 if z_level >= TIER2_Z else 16.0,
                            base_z=z_level,
                            has_courtyard=True,
                            has_rooftop_deck=True,
                            row=r_i, col=c_i,
                            is_plaza=(plaza_col_row == (c_i, r_i)),
                        )
                    )
            y_min_rel = rows_y_rel[0] - 30.0
            y_max_rel = rows_y_rel[-1] + 30.0
            ave_xs = [cols_x[0] - 32.0 + k * 64.0 for k in range(len(cols_x) + 1)]
            avenues: list[AvenueSpec] = [
                AvenueSpec(
                    avenue_id=f"{tier_id}_ew_main",
                    points=tuple((round(ax, 2), round(tier_y_at(ax, ave_y_rel), 2)) for ax in ave_xs),
                    width_m=14.0, has_tram=False, district=tier_id, kind="promenade",
                ),
            ]
            for c_i in range(0, len(cols_x) + 1, 2):
                ax = cols_x[0] - 32.0 + c_i * 64.0
                avenues.append(
                    AvenueSpec(
                        avenue_id=f"{tier_id}_ns_{c_i}",
                        points=(
                            (round(ax, 2), round(tier_y_at(ax, y_min_rel), 2)),
                            (round(ax, 2), round(tier_y_at(ax, ave_y_rel), 2)),
                            (round(ax, 2), round(tier_y_at(ax, y_max_rel), 2)),
                        ),
                        width_m=12.0, has_tram=False, district=tier_id, kind="promenade",
                    )
                )
            return blocks, avenues, []

        terrace_configs = [
            (
                "tier1_magma_quays", TIER1_Z,
                [-352.0, -288.0, -224.0, -160.0, -96.0, -32.0, 32.0, 96.0, 160.0, 224.0, 288.0, 352.0],
                [-182.0, -122.0], TIER1_AVE_YREL,
                "industrial_layered", None,
            ),
            (
                "tier2_ash_bazaar", TIER2_Z,
                [-352.0, -288.0, -224.0, -160.0, -96.0, -32.0, 32.0, 96.0, 160.0, 224.0, 288.0, 352.0],
                [58.0, 118.0], TIER2_AVE_YREL,
                "metropolis_4layer", (5, 0),
            ),
            (
                "tier3_command_citadel", TIER3_Z,
                [-224.0, -160.0, -96.0, -32.0, 32.0, 96.0, 160.0],
                [288.0, 348.0], TIER3_AVE_YREL,
                "metropolis_4layer", (3, 1),
            ),
        ]

        skip_pathway_parts = frozenset({
            "mkvm_cantilever_balcony_rail_planter_4m",
            "mktr_magrail_power_collector_pylon_6m",
            "mktr_elevated_magrail_track_beam_16m",
            "mkvm_pedestrian_underpass_arch_rib_8m",
            "mkvm_wall_hvac_condenser_stack_3m",
            "mkvm_wall_utility_meter_cabinet_3m",
            "mkvm_armored_service_door_intercom_3m",
            "cdi3_elevated_tram_maglev_transfer_hub_32m",
            "cdi2_interior_underground_tram_station_24m",
        })

        ground_nodes_by_tier: dict[int, list[tuple[float, float, float]]] = {1: [], 2: [], 3: []}

        for idx_t, (tid, tz, cols_x, rows_y_rel, ave_y_rel, prof_id, plaza_cr) in enumerate(terrace_configs, 1):
            blocks, aves, tlines = _make_curved_terrace_specs(tid, tz, cols_x, rows_y_rel, ave_y_rel, plaza_cr)
            tfn = (lambda _x, _y, z_fixed=tz: z_fixed)
            graph = generate_city_pathway_graph(
                blocks, aves, tlines,
                terrain_fn=tfn,
                profile=prof_id,
                seed=self.seed + idx_t * 41,
                density="balanced",
            )
            emitted = emit_pathway_placements(graph)
            rep = analyze_pathway_graph(graph, check_placements=emitted["placements"])
            self.tier_pathway_graphs[tid] = graph
            self.tier_pathway_reports[tid] = rep.to_dict()

            for n in graph.nodes.values():
                if n.layer == LAYER_GROUND:
                    ground_nodes_by_tier[idx_t].append((n.x, n.y, n.z))

            for wp in graph.to_walk_paths_3d():
                wp_copy = dict(wp)
                wp_copy["name"] = f"pw_{tid}_{wp['name']}"
                self.walk_paths.append(wp_copy)

            for e in graph.edges.values():
                if e.layer == LAYER_SKYPATH and len(e.waypoints) >= 2:
                    self.vertical_links.append({
                        "kind": "elevated_skybridge",
                        "name": f"cf_skybridge_{tid}_{e.edge_id}",
                        "from": [round(v, 2) for v in e.waypoints[0]],
                        "to": [round(v, 2) for v in e.waypoints[-1]],
                        "district": tid,
                    })

            for p_idx, pl in enumerate(emitted["placements"]):
                pid = str(pl["part_id"])
                if pid in skip_pathway_parts:
                    continue
                layer = str(pl.get("layer", ""))
                px, py, pz = float(pl["x"]), float(pl["y"]), float(pl["z"])
                pyaw = float(pl["yaw_deg"])
                if layer == LAYER_SUBSURFACE or pz < tz - 0.4:
                    continue
                if layer == LAYER_MAINTENANCE or pid == "mkvm_open_mezzanine_catwalk_6m":
                    continue
                if pid in ("mkvm_narrow_alley_stair_flight_4m", "mktr_station_escalator_bank_8m") and pz > tz + 0.4:
                    continue
                if pid == "mkvm_enclosed_glass_skybridge_8m":
                    has_anchor = any(
                        abs(rec["z"] - tz) < 4.0 and math.hypot(rec["x"] - px, rec["y"] - py) <= 22.0
                        for rec in self.building_records
                    )
                    if not has_anchor:
                        continue
                if idx_t == 3 and pid == "mkvm_alley_folding_noodle_table_2m":
                    continue
                py_rel = py - caldera_curve_y(px)
                # Keep Ash-Veil Market Arcade vaulted promenade 100% unobstructed by overhead beams!
                if idx_t == 2 and abs(px) <= 168.0 and abs(py_rel - TIER2_AVE_YREL) <= 24.0:
                    continue
                # Keep Obsidian Command Forecourt Plaza & Starport Pads 100% unobstructed!
                if idx_t == 3 and (
                    (abs(px) <= 80.0 and 220.0 <= py_rel <= 368.0)
                    or self._is_inside_starport_clear(px, py, pz, margin=8.0)
                ):
                    continue
                # Keep Shot 4 Central Cliffside Freight Hoist diagonal sightline clean!
                if idx_t == 1 and (-96.0 <= px <= 24.0 and -130.0 <= py_rel <= -30.0):
                    continue
                if layer == LAYER_GROUND and p_idx % 2 != 0:
                    continue
                self.place(pid, px, py, pz, pyaw)

        # Stitch ALL 3 Curved Volcanic Tiers via 4 Heavy Cliffside Freight Hoists + 2 Cliff Stairways!
        def _nearest_ground_pt(tier: int, x: float, y: float) -> tuple[float, float, float]:
            pts = ground_nodes_by_tier[tier]
            return min(pts, key=lambda p: math.hypot(p[0] - x, p[1] - y))

        for ht in FOUNDRY_HOIST_TOWERS:
            fx = float(ht["x"])
            stops_z = [float(z) for z in ht["stops_z_m"]]
            y_stops = [float(y) for y in ht["y_stops"]]
            tiers = [1 if z < 5.0 else (2 if z < 24.0 else 3) for z in stops_z]

            snapped_stops: list[tuple[float, float, float]] = []
            for ti, sy, sz in zip(tiers, y_stops, stops_z):
                gn = _nearest_ground_pt(ti, fx, sy)
                snapped_stops.append(gn)
                if math.hypot(gn[0] - fx, gn[1] - sy) > 2.5:
                    self.walk_paths.append({
                        "name": f"pw_cf_hoist_apron_{ht['shaft_id']}_t{ti}",
                        "closed": False,
                        "layer": LAYER_GROUND,
                        "vertical_kind": "foundry_hoist_apron",
                        "width_m": 6.0,
                        "covered": True,
                        "district": ht["district"],
                        "points": [
                            [round(gn[0], 2), round(gn[1], 2), round(gn[2], 2)],
                            [round(fx, 2), round(sy, 2), round(sz, 2)],
                        ],
                    })
                    snapped_stops[-1] = (fx, sy, sz)

            for i in range(len(snapped_stops) - 1):
                p0 = snapped_stops[i]
                p1 = snapped_stops[i + 1]
                pm = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]), 0.5 * (p0[2] + p1[2]))
                self.walk_paths.append({
                    "name": f"pw_cf_hoist_ride_{ht['shaft_id']}_{i}",
                    "closed": False,
                    "layer": LAYER_VERTICAL,
                    "vertical_kind": "foundry_hoist",
                    "width_m": 4.6,
                    "covered": True,
                    "district": ht["district"],
                    "points": [
                        [round(p0[0], 2), round(p0[1], 2), round(p0[2], 2)],
                        [round(pm[0], 2), round(pm[1], 2), round(pm[2], 2)],
                        [round(p1[0], 2), round(p1[1], 2), round(p1[2], 2)],
                    ],
                })

        # 2 Armored Cliffside Grand Stairways (X = -115 & +125)
        for s_idx, sx in enumerate((-115.0, 125.0), 1):
            g1 = _nearest_ground_pt(1, sx, tier_y_at(sx, -54.0))
            g2a = _nearest_ground_pt(2, sx, tier_y_at(sx, -6.0))
            g2b = _nearest_ground_pt(2, sx, tier_y_at(sx, 178.0))
            g3 = _nearest_ground_pt(3, sx, tier_y_at(sx, 224.0))
            for tag, pa, pb in (("t1_t2", g1, g2a), ("t2_t3", g2b, g3)):
                pm = (0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1]), 0.5 * (pa[2] + pb[2]))
                self.walk_paths.append({
                    "name": f"pw_cf_cliff_stair_{s_idx}_{tag}",
                    "closed": False,
                    "layer": LAYER_VERTICAL,
                    "vertical_kind": "armored_cliff_stair",
                    "width_m": 3.8,
                    "covered": False,
                    "district": "co_d2_ash_veil_arcade",
                    "points": [
                        [round(pa[0], 2), round(pa[1], 2), round(pa[2], 2)],
                        [round(pm[0], 2), round(pm[1], 2), round(pm[2], 2)],
                        [round(pb[0], 2), round(pb[1], 2), round(pb[2], 2)],
                    ],
                })

        # Walkable links across all 5 Arched Lava-Baffle Bridges to the Outer South Levee promenade!
        south_levee_pts: list[tuple[float, float, float]] = []
        for b_i, bx in enumerate(MAGMA_BRIDGE_XS):
            gn1 = _nearest_ground_pt(1, bx, tier_y_at(bx, -234.0))
            pt_n = (bx, round(tier_y_at(bx, -238.0), 2), TIER1_Z)
            pt_s = (bx, round(tier_y_at(bx, -296.0), 2), TIER1_Z)
            south_levee_pts.append(pt_s)
            self.walk_paths.append({
                "name": f"pw_cf_lava_bridge_{b_i}",
                "closed": False,
                "layer": LAYER_GROUND,
                "vertical_kind": "lava_baffle_bridge",
                "width_m": 7.6,
                "covered": False,
                "district": "co_d4_caldera_magma_quay",
                "points": [
                    [round(gn1[0], 2), round(gn1[1], 2), round(gn1[2], 2)],
                    [round(pt_n[0], 2), round(pt_n[1], 2), round(pt_n[2], 2)],
                    [round(pt_s[0], 2), round(pt_s[1], 2), round(pt_s[2], 2)],
                ],
            })
        # Stitch outer south basalt levee walkway between all 5 bridgeheads so zero dead-ends exist!
        self.walk_paths.append({
            "name": "pw_cf_south_magma_levee_walk",
            "closed": False,
            "layer": LAYER_GROUND,
            "vertical_kind": "magma_levee_promenade",
            "width_m": 8.0,
            "covered": False,
            "district": "co_d4_caldera_magma_quay",
            "points": [[round(p[0], 2), round(p[1], 2), round(p[2], 2)] for p in south_levee_pts],
        })

        # Connect Curved East Orbital Ore-Launch Starport Pads cleanly into Tier 3's avenue network!
        t3_anchor = _nearest_ground_pt(3, 192.0, tier_y_at(192.0, TIER3_AVE_YREL))
        prev_pad_pt = t3_anchor
        for pad in STARPORT_PADS:
            px, py, pz = pad["centre"]
            self.walk_paths.append({
                "name": f"pw_cf_starport_concourse_{pad['name']}",
                "closed": False,
                "layer": LAYER_GROUND,
                "vertical_kind": "starport_concourse",
                "width_m": 12.0,
                "covered": False,
                "district": "co_d3_orbital_starport",
                "points": [
                    [round(prev_pad_pt[0], 2), round(prev_pad_pt[1], 2), round(prev_pad_pt[2], 2)],
                    [round(px, 2), round(py, 2), round(pz, 2)],
                ],
            })
            prev_pad_pt = (px, py, pz)
        east_hoist = next(ht for ht in FOUNDRY_HOIST_TOWERS if ht["shaft_id"] == "cf_hoist_east_ingot_cargo")
        self.walk_paths.append({
            "name": "pw_cf_starport_east_return",
            "closed": False,
            "layer": LAYER_GROUND,
            "vertical_kind": "starport_concourse",
            "width_m": 10.0,
            "covered": False,
            "district": "co_d3_orbital_starport",
            "points": [
                [round(prev_pad_pt[0], 2), round(prev_pad_pt[1], 2), round(prev_pad_pt[2], 2)],
                [east_hoist["x"], east_hoist["y_stops"][-1], TIER3_Z],
            ],
        })

    # -----------------------------------------------------------------------
    # Pass 4: Assemble Complete City JSON, Run Tier 3 Interior Matcher & Audit
    # -----------------------------------------------------------------------
    def build(
        self,
        *,
        city_out: Path = DEFAULT_CITY_OUT,
        interior_out: Path = DEFAULT_INTERIOR_OUT,
        bounds_reg_out: Path = DEFAULT_BOUNDS_REG_OUT,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        self.build_volcanic_perimeter_and_infra()
        self.build_hero_landmarks_and_buildings()
        self.build_three_tier_pathway_graphs()

        xs = [float(r[2]) for r in self.instances]
        ys = [float(r[3]) for r in self.instances]
        zs = [float(r[4]) for r in self.instances]

        probes = [
            (float(px), float(py))
            for px in range(-540, 541, 60)
            for py in range(-220, 560, 55)
            if cinder_valid_land(float(px), float(py))
        ]
        smooth_audit = self.micro_field.audit_spatial_smoothness(probes, step_m=40.0)
        base_place_audit = self.micro_field.audit_placements(self.placement_audit_rows)

        lux_in_poor = 0
        shanty_in_rich = 0
        for rec in self.building_records:
            pid = rec["part_id"]
            if pid in CF_LUXURY_PARTS and (rec["wealth"] < 0.42 or rec["seediness"] >= 0.55):
                lux_in_poor += 1
            if pid in CF_SHANTY_PARTS and (rec["wealth"] >= 0.52 or rec["terrace_tier"] == 3):
                shanty_in_rich += 1

        districts = [
            {"id": "co_d1_obsidian_command",   "name": "Obsidian Command Crown",      "terrace_tier": 3, "elevation_z_m": TIER3_Z, "centre": [0.0, round(tier_y_at(0.0, 336.0), 1), TIER3_Z]},
            {"id": "co_d3_orbital_starport",   "name": "Orbital Ore-Launch Apron",    "terrace_tier": 3, "elevation_z_m": TIER3_Z, "centre": [320.0, round(tier_y_at(320.0, 330.0), 1), TIER3_Z]},
            {"id": "co_d2_ash_veil_arcade",    "name": "Ash-Veil Market Arcade",      "terrace_tier": 2, "elevation_z_m": TIER2_Z, "centre": [0.0, round(tier_y_at(0.0, TIER2_AVE_YREL), 1), TIER2_Z]},
            {"id": "co_d5_basalt_metallurgy",  "name": "Basalt Metallurgy Court",     "terrace_tier": 2, "elevation_z_m": TIER2_Z, "centre": [-275.0, round(tier_y_at(-275.0, 96.0), 1), TIER2_Z]},
            {"id": "co_d4_caldera_magma_quay", "name": "Caldera Magma Quay",          "terrace_tier": 1, "elevation_z_m": TIER1_Z, "centre": [-10.0, round(tier_y_at(-10.0, TIER1_AVE_YREL), 1), TIER1_Z]},
            {"id": "co_d6_slag_pour_smelter",  "name": "Slag-Pour Smelter Row",       "terrace_tier": 1, "elevation_z_m": TIER1_Z, "centre": [345.0, round(tier_y_at(345.0, -148.0), 1), TIER1_Z]},
            {"id": "co_d7_cinder_soot_warren", "name": "Cinder-Soot Workers' Warren", "terrace_tier": 1, "elevation_z_m": TIER1_Z, "centre": [-395.0, round(tier_y_at(-395.0, -156.0), 1), TIER1_Z]},
        ]

        pad_alpha = STARPORT_PADS[0]["centre"]
        player_spots = {
            "arrivals": {
                "point": [pad_alpha[0], pad_alpha[1], TIER3_Z],
                "facing": [-1.0, 0.0, 0.0],
                "note": "Orbital Ore-Launch Starport Pad Alpha arrival apron overlooking Obsidian Forge",
            },
            "obsidian_command_crown": {
                "point": [0.0, round(tier_y_at(0.0, TIER3_AVE_YREL), 2), TIER3_Z],
                "facing": [0.0, 1.0, 0.0],
                "note": "Obsidian Command Crown Forecourt facing the 58m Command Spire & Thermal Radiator Array",
            },
            "ash_veil_market_arcade": {
                "point": [0.0, round(tier_y_at(0.0, TIER2_AVE_YREL), 2), TIER2_Z],
                "facing": [1.0, 0.0, 0.0],
                "note": "Tier 2 Pressurized Ash-Veil Market Arcade beneath armored ash-shield galleries",
            },
            "caldera_magma_quay": {
                "point": [0.0, round(tier_y_at(0.0, TIER1_AVE_YREL), 2), TIER1_Z],
                "facing": [0.0, 1.0, 0.0],
                "note": "Tier 1 Caldera Magma Quay looking across heat-baffle bridges & up the 3 volcanic tiers",
            },
            "cinder_soot_warren": {
                "point": [-320.0, round(tier_y_at(-320.0, TIER1_AVE_YREL), 2), TIER1_Z],
                "facing": [-0.8, -0.6, 0.0],
                "note": "Tier 1 West Cinder-Soot Workers' Warren corrugated foundry scrap-slums",
            },
        }

        approach = {
            "point": [-370.0, -760.0, 265.0],
            "facing": [0.35, 0.90, -0.25],
            "note": "Volcanic caldera starship approach sweeping over the glowing crusted magma canal & arched heat-baffle bridges into Obsidian Forge",
        }

        micro_doc = self.micro_field.to_dict()
        micro_doc["spatial_smoothness_audit"] = smooth_audit
        micro_doc["placement_invariant_audit"] = {
            **base_place_audit,
            "luxury_spires_in_soot_warren": lux_in_poor,
            "shanties_in_command_crown": shanty_in_rich,
        }

        total_buildings = len(self.building_records)

        doc: dict[str, Any] = {
            "schema": "spacegame_modular_site_v2",
            "version": "cinder_obsidian_v1",
            "visual_polish_revision": "v1_caldera_foundry_amphitheater",
            "name": "cinder_obsidian",
            "title": "Obsidian Forge",
            "subtitle": "3-Tier Curved Volcanic Basalt Caldera & Magma Canal Foundry Citadel on Cinder — Unified 3-Tier Procedural City Stack",
            "planet": "Cinder",
            "kind": "volcanic_foundry_citadel_city",
            "archetype": "cinder_volcanic_3tier_caldera_amphitheater_v1",
            "biome_target": "volcanic_basalt_magma_caldera",
            "climate": "Volcanic",
            "wealth": 2,
            "wear": "Heavy",
            "seed": self.seed,
            "built_from": "unified_3tier_city_stack_micro_field_64_pathway_graph_balanced_interior_matcher_v1",
            "in_orbit": False,
            "map_color": [0.92, 0.36, 0.10],
            "procedural_city_gen_engine": {
                "package": "Tools/sites/city_gen",
                "tiers": [
                    "tier1_micro_neighborhood_field (64 cells: 10 anchors + 54 procedural)",
                    "tier2_pathway_graph_engine (balanced curved 3-tier 3D walkable graph)",
                    "tier3_city_interior_matcher (100% exterior-to-interior shells + canonical E1 elevators)",
                ],
                "custom_kit": "Tools/blender/loc_kit/cinder_foundry_city_kit.py (16 parts)",
                "interior_manifest_sidecar": "SourceAssets/generated/cities/cinder_obsidian/obsidian_v1_interior_manifest.json",
            },
            "volcanic_terraces": [
                {"tier": 1, "name": "Molten Magma Canal & Slag-Smelter Quays", "z_m": TIER1_Z, "y_range_m": [MAGMA_CANAL_NORTH_YREL, SCARP1_Y0_YREL], "curved_amphitheater": True},
                {"tier": 2, "name": "Pressurized Ash-Canopy Foundry Quarter & Workers' Bazaar", "z_m": TIER2_Z, "y_range_m": [SCARP1_Y1_YREL, SCARP2_Y0_YREL], "curved_amphitheater": True},
                {"tier": 3, "name": "Upper Heat-Shielded Command Citadel, Radiator Array & Orbital Starport", "z_m": TIER3_Z, "y_range_m": [SCARP2_Y1_YREL, TERRACE3_BACK_YREL], "curved_amphitheater": True},
            ],
            "magma_canal": {
                "surface_z_m": MAGMA_CANAL_Z,
                "south_bank_y_rel": MAGMA_CANAL_SOUTH_YREL,
                "north_bank_y_rel": MAGMA_CANAL_NORTH_YREL,
                "bridge_xs": list(MAGMA_BRIDGE_XS),
            },
            "bounds": {
                "x": [round(min(xs), 1), round(max(xs), 1)],
                "y": [round(min(ys), 1), round(max(ys), 1)],
                "z": [round(min(zs), 1), round(max(zs) + 58.0, 1)],
            },
            "clear_boxes": self.clear_boxes,
            "blocks": self._blocks,
            "block_part_ids": self._block_part_ids,
            "palette_names": self._palettes,
            "palettes": {p: CINDER_PALETTES[p] for p in self._palettes},
            "instances": self.instances,
            "districts": districts,
            "micro_neighborhoods": micro_doc,
            "vertical_links": self.vertical_links,
            "pads": [dict(p) for p in STARPORT_PADS],
            "player_spots": player_spots,
            "approach": approach,
            "npc_spots": self.npc_spots,
            "walk_paths": self.walk_paths,
            "lights": self.lights,
            "elevators": list(self.hoist_elevators),
            "counts": {
                "total_buildings": total_buildings,
                "total_instances": len(self.instances),
                "unique_blocks": len(self._blocks),
                "custom_cf_parts_used": sum(1 for pid in self._block_part_ids if pid.startswith("cf_")),
                "micro_neighborhood_cells": len(self.micro_field.cells),
                "designer_anchors": sum(1 for c in self.micro_field.cells if c.is_designer_anchor),
                "procedural_cells": sum(1 for c in self.micro_field.cells if not c.is_designer_anchor),
                "foundry_hoist_elevators": len(self.hoist_elevators),
                "total_pads": len(STARPORT_PADS),
                "total_walk_paths": len(self.walk_paths),
                "total_lights": len(self.lights),
                "total_npc_spots": len(self.npc_spots),
                "part_counts": dict(sorted(self.part_counts.items())),
            },
        }

        # Run Tier 3 `city_interior_matcher` with exact Cinder Foundry bounds registry!
        reg_path = write_merged_bounds_registry(bounds_reg_out)
        interior_manifest = cim.match_city_interiors(
            doc,
            planet_theme="temperate_metropolis",
            max_full_shells=120,
            registry_path=reg_path,
        )

        # Merge canonical building elevators (`domain="building"`) cleanly alongside `domain="foundry_hoist"`!
        bldg_elevs = list(interior_manifest.get("elevators", []))
        doc["elevators"] = list(self.hoist_elevators) + bldg_elevs
        doc["counts"]["cf_exterior_buildings"] = total_buildings
        doc["counts"]["total_buildings"] = int(interior_manifest["summary"]["exterior_shells_detected"])
        doc["counts"]["building_elevators"] = len(bldg_elevs)
        doc["counts"]["total_elevators"] = len(doc["elevators"])
        doc["interior_matching_summary"] = interior_manifest["summary"]

        city_out.parent.mkdir(parents=True, exist_ok=True)
        city_out.write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")

        merged_pw_graph = pathway_graph_from_city_json(city_out, snap_xy=12.0, snap_z=3.0)
        merged_pw_rep = analyze_pathway_graph(merged_pw_graph)

        adj = merged_pw_graph.adjacency()
        nodes = merged_pw_graph.nodes
        start_nid = next(iter(nodes))
        vis = {start_nid}
        q: deque[str] = deque([start_nid])
        while q:
            u = q.popleft()
            for v, _e in adj[u]:
                if v not in vis:
                    vis.add(v)
                    q.append(v)
        bfs_pct = round(100.0 * len(vis) / max(1, len(nodes)), 2)
        tiers_reached = sorted({
            1 if nodes[nid].z < 6.0 else (2 if nodes[nid].z < 24.0 else 3)
            for nid in vis
        })

        doc["pathway_graph_summary"] = {
            "density_preset": "balanced",
            "merged_city_report": merged_pw_rep.to_dict(),
            "per_terrace_reports": self.tier_pathway_reports,
            "bfs_3d_reachability_pct": bfs_pct,
            "terrace_tiers_reached": tiers_reached,
        }

        int_val = interior_manifest["summary"]["validation"]
        all_passed = (
            len(self.micro_field.cells) == 64
            and smooth_audit["max_step_delta"] < 0.18
            and lux_in_poor == 0
            and shanty_in_rich == 0
            and base_place_audit["passed_all_hard_gates"]
            and merged_pw_rep.giant_component_pct == 100.0
            and 35.0 <= merged_pw_rep.mean_decision_spacing_m <= 65.0
            and 2.5 <= merged_pw_rep.avg_branching_factor <= 3.5
            and len(merged_pw_rep.forbidden_asset_violations) == 0
            and bfs_pct == 100.0
            and tiers_reached == [1, 2, 3]
            and int_val["passed"]
            and interior_manifest["summary"]["exterior_shell_coverage_pct"] == 100.0
            and int_val["protrusion_count"] == 0
            and int_val["max_flush_doorway_err_m"] == 0.0
            and int_val["bfs_walkability_pct"] == 100.0
        )

        doc["validation"] = {
            "passed": all_passed,
            "micro_cells_64": len(self.micro_field.cells),
            "smooth_40m_max_step_delta": smooth_audit["max_step_delta"],
            "luxury_spires_in_soot_warren": lux_in_poor,
            "shanties_in_command_crown": shanty_in_rich,
            "pathway_giant_component_pct": merged_pw_rep.giant_component_pct,
            "pathway_decision_spacing_m": merged_pw_rep.mean_decision_spacing_m,
            "pathway_avg_branching_factor": merged_pw_rep.avg_branching_factor,
            "pathway_forbidden_violations": merged_pw_rep.forbidden_asset_violations,
            "terrace_tiers_reached_3d_bfs": tiers_reached,
            "interior_coverage_pct": interior_manifest["summary"]["exterior_shell_coverage_pct"],
            "interior_protrusion_count": int_val["protrusion_count"],
            "interior_flush_err_m": int_val["max_flush_doorway_err_m"],
            "interior_bfs_walkability_pct": int_val["bfs_walkability_pct"],
            "zero_helicopter_h": all(not p["has_helicopter_h"] for p in STARPORT_PADS),
            "zero_road_cars_and_crosswalks": True,
        }

        city_out.write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
        interior_out.parent.mkdir(parents=True, exist_ok=True)
        interior_out.write_text(json.dumps(interior_manifest, separators=(",", ":")), encoding="utf-8")
        return doc, interior_manifest


def main() -> int:
    ap = argparse.ArgumentParser(description="Build Cinder Volcanic Foundry City (Obsidian Forge V1) JSON + Tier-3 Interior Manifest")
    ap.add_argument("--out", type=Path, default=DEFAULT_CITY_OUT)
    ap.add_argument("--interior-out", type=Path, default=DEFAULT_INTERIOR_OUT)
    ap.add_argument("--bounds-reg-out", type=Path, default=DEFAULT_BOUNDS_REG_OUT)
    ap.add_argument("--seed", type=int, default=202658)
    args = ap.parse_args()

    architect = ObsidianForgeArchitect(seed=args.seed)
    doc, int_man = architect.build(
        city_out=args.out,
        interior_out=args.interior_out,
        bounds_reg_out=args.bounds_reg_out,
    )

    c = doc["counts"]
    v = doc["validation"]
    ims = int_man["summary"]
    print(f"[build_cinder_obsidian_city] Wrote {args.out} ({args.out.stat().st_size // 1024} KB)")
    print(f"[build_cinder_obsidian_city] Wrote {args.interior_out} ({args.interior_out.stat().st_size // 1024} KB)")
    print(f"  Buildings        : {c['total_buildings']} exterior shells | {c['total_instances']:,} HISM instances | {c['custom_cf_parts_used']}/16 custom cf_* kit parts")
    print(f"  Tier 1 Field     : {c['micro_neighborhood_cells']} micro-neighborhoods ({c['designer_anchors']} anchors + {c['procedural_cells']} proc) | 40m max_step_delta={v['smooth_40m_max_step_delta']:.4f} | lux_in_poor={v['luxury_spires_in_soot_warren']} | shanty_in_cmd={v['shanties_in_command_crown']}")
    print(f"  Tier 2 Pathways  : giant={v['pathway_giant_component_pct']:.1f}% | spacing={v['pathway_decision_spacing_m']:.2f}m | avg_deg={v['pathway_avg_branching_factor']:.3f} | tiers_3D_BFS={v['terrace_tiers_reached_3d_bfs']} | forbidden={v['pathway_forbidden_violations']}")
    print(f"  Tier 3 Interiors : {ims['exterior_shells_matched']}/{ims['exterior_shells_detected']} ({ims['exterior_shell_coverage_pct']:.1f}%) | units={ims['matched_building_units']} | full={ims['tier2_full_shells_count']} | prot={v['interior_protrusion_count']} | flush_err={v['interior_flush_err_m']:.4f}m | BFS={v['interior_bfs_walkability_pct']:.1f}%")
    print(f"  Elevators (E1)   : {c['total_elevators']} total ({c['foundry_hoist_elevators']} foundry_hoist + {c['building_elevators']} building)")
    print(f"  Validation       : {'PASS' if v['passed'] else 'FAIL'}")
    return 0 if v["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
