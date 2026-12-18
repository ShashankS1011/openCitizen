"""AAA High-Poly Nanite-Tier Subterranean Mine, Cave & Cliff-Embedded Outpost Kit (`cliff_mine`).

30 Modular High-Poly Tier-1 Components on SpaceGame's Universal `4.0 m x 3.6 m` Grid,
combining multi-octave displaced sculpted rock faces & cave vaults with crisp heavy bolted
industrial steel engineering, sagging Bezier cable bundles, and real navigable interiors.

Categories (30 parts):
  1. Cliff-Embedded Exterior & Terrain-Blending Collars (8 parts):
     - mn_cliff_portal_collar_8m
     - mn_cliff_retaining_wall_4m
     - mn_cliff_vent_exhaust_4m
     - mn_cantilever_pad_12m
     - mn_cliff_ore_hopper_8m
     - mn_conveyor_trestle_8m
     - mn_cliff_winch_crane
     - mn_rock_outcrop_skirt_8m
  2. Navigable Modular Subterranean Tunnels (7 parts):
     - mn_tunnel_straight_4m
     - mn_tunnel_corner_L_4m
     - mn_tunnel_junction_T_4m
     - mn_tunnel_blast_door_4m
     - mn_tunnel_slope_ramp_8m
     - mn_tunnel_alcove_bay_4m
     - mn_tunnel_deadend_vein_4m
  3. Navigable Cavernous Underground Hall, Hangar & Control Room (9 parts):
     - mn_cavern_rib_arch_8m
     - mn_cavern_wall_rock_4m
     - mn_cavern_floor_grate_4m
     - mn_catwalk_deck_4m
     - mn_catwalk_stair_4m
     - mn_control_bay_window_4m
     - mn_control_console_desk
     - mn_ore_crusher_unit
     - mn_cavern_gantry_crane_8m
  4. Mine Equipment, Clutter & Storytelling Props (6 parts):
     - mn_ore_cart_loaded
     - mn_vent_blower_skid
     - mn_cable_spool_rack
     - mn_locker_gear_bench
     - mn_worklight_tripod
     - mn_explosive_crate_stack

Shared PBR Interface:
  Uses `Tools/blender/loc_kit/pbr_materials.py`:
    - get_layered_material
    - get_emissive_material
    - get_glass_material
    - make_scifi_pad_material
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from typing import Any, Callable

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import GRID_H, GRID_M, PROJECT, clear_scene, export_glb  # noqa: E402

MINE_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "mine_modular")

# Bevel bucket definitions for high-poly Nanite-ready hard surface + sculpted rock/cable buckets
MINE_BUCKETS: dict[str, tuple[float, int, float]] = {
    "rock":   (0.0,    0, 60.0),  # Multi-octave displaced organic rock (smooth shaded)
    "cable":  (0.0,    0, 55.0),  # Smooth Bezier / catenary power cables & hoses
    "chunky": (0.028,  2, 26.0),  # Concrete bulkheads, heavy buttresses, pad deck slabs
    "plate":  (0.014,  2, 24.0),  # Steel I-beams, blast doors, crusher housing, lockers
    "frame":  (0.008,  1, 26.0),  # Gusset plates, rails, catwalks, louvers, tripods
    "fine":   (0.0035, 1, 30.0),  # Hex bolts, gauges, control levers, switches, cages
    "raw":    (0.0,    0, 32.0),  # Glass panes, emissive lenses, crystalline veins, pad stencils
}

# Semantic mine material slots (mapped dynamically through pbr_materials.py per biome)
MINE_SLOTS: list[str] = [
    "mn_cliff_rock",
    "mn_tunnel_rock",
    "mn_concrete_heavy",
    "mn_steel_arch",
    "mn_steel_dark",
    "mn_safety_yellow",
    "mn_hazard_orange",
    "mn_corrugated_rust",
    "mn_lagging_wood",
    "mn_grate_floor",
    "mn_vent_duct",
    "mn_cable_black",
    "mn_cable_orange",
    "mn_ore_rock",
    "mn_pad_surface",
    "mn_glass_control",
    "mn_chrome_rod",
    "mn_olive_case",
    "mn_emissive_amber",
    "mn_emissive_warm",
    "mn_emissive_cyan",
    "mn_emissive_red",
    "mn_emissive_green",
    "mn_emissive_ore_vein",
]
MINE_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(MINE_SLOTS)}

# Biome configurations for our 3 planetary cliff-embedded mines
MINE_BIOMES: dict[str, dict[str, Any]] = {
    "cinder": {
        "display_name": "Cinder Deep-Core Basalt Mine",
        "planet": "Cinder",
        "climate": "volcanic",
        "climate_ext": 0.42,
        "climate_int": 0.16,
        "wealth": 0.30,
        "wear": 0.62,
        "rock_base": "cliff_rock",
        "rock_tint_ext": (0.22, 0.21, 0.24),
        "rock_tint_int": (0.19, 0.18, 0.21),
        "concrete_tint": (0.30, 0.29, 0.29),
        "steel_arch_tint": (0.28, 0.31, 0.35),
        "steel_dark_tint": (0.13, 0.14, 0.16),
        "yellow_tint": (0.96, 0.56, 0.02),
        "orange_tint": (0.94, 0.24, 0.03),
        "rust_tint": (0.48, 0.24, 0.14),
        "wood_tint": (0.42, 0.30, 0.18),
        "duct_tint": (0.48, 0.50, 0.54),
        "ore_vein_color": (1.0, 0.44, 0.05),
        "ore_vein_strength": 13.0,
        "amber_color": (1.0, 0.54, 0.10),
        "warm_color": (1.0, 0.80, 0.48),
        "cyan_color": (0.12, 0.78, 0.94),
    },
    "kharis": {
        "display_name": "Kharis Canyon Cliff-Cut Base",
        "planet": "Kharis",
        "climate": "arid",
        "climate_ext": 0.55,
        "climate_int": 0.22,
        "wealth": 0.25,
        "wear": 0.70,
        "rock_base": "red_cliff_rock",
        "rock_tint_ext": (0.86, 0.48, 0.30),
        "rock_tint_int": (0.62, 0.36, 0.24),
        "concrete_tint": (0.76, 0.65, 0.52),
        "steel_arch_tint": (0.54, 0.50, 0.45),
        "steel_dark_tint": (0.30, 0.26, 0.23),
        "yellow_tint": (0.88, 0.60, 0.14),
        "orange_tint": (0.82, 0.36, 0.14),
        "rust_tint": (0.64, 0.36, 0.22),
        "wood_tint": (0.62, 0.48, 0.32),
        "duct_tint": (0.68, 0.64, 0.58),
        "ore_vein_color": (0.20, 0.92, 0.74),
        "ore_vein_strength": 9.5,
        "amber_color": (1.0, 0.64, 0.20),
        "warm_color": (1.0, 0.88, 0.64),
        "cyan_color": (0.18, 0.86, 0.88),
    },
    "hale": {
        "display_name": "Hale Glacial Ice-Cave Bunker",
        "planet": "Hale",
        "climate": "arctic",
        "climate_ext": 0.72,
        "climate_int": 0.14,
        "wealth": 0.40,
        "wear": 0.48,
        "rock_base": "cliff_rock",
        "rock_tint_ext": (0.44, 0.54, 0.66),
        "rock_tint_int": (0.28, 0.34, 0.42),
        "concrete_tint": (0.66, 0.72, 0.78),
        "steel_arch_tint": (0.42, 0.54, 0.66),
        "steel_dark_tint": (0.20, 0.26, 0.34),
        "yellow_tint": (0.94, 0.56, 0.08),
        "orange_tint": (0.92, 0.34, 0.08),
        "rust_tint": (0.44, 0.48, 0.54),
        "wood_tint": (0.50, 0.42, 0.34),
        "duct_tint": (0.72, 0.78, 0.84),
        "ore_vein_color": (0.24, 0.88, 1.0),
        "ore_vein_strength": 11.5,
        "amber_color": (1.0, 0.62, 0.16),
        "warm_color": (1.0, 0.82, 0.52),
        "cyan_color": (0.20, 0.90, 1.0),
    },
}


def get_mine_material(
    slot: str,
    biome: str = "cinder",
    interior: bool = False,
) -> bpy.types.Material:
    """Returns a cached biome-layered PBR material built via `loc_kit.pbr_materials`."""
    b = MINE_BIOMES[biome]
    scope = "int" if interior else "ext"
    mat_name = f"M_{biome}_{scope}_{slot}"
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    climate = b["climate"]
    clim_amt = b["climate_int"] if interior else b["climate_ext"]
    wealth = b["wealth"]
    wear = b["wear"]

    if slot == "mn_cliff_rock":
        return pbr.get_layered_material(
            mat_name, b["rock_base"],
            tint=b["rock_tint_ext"], climate=climate, climate_amount=clim_amt,
            wealth=wealth, wear=wear, uv_scale=0.32, triplanar=True,
            rough_bias=0.14, bump_strength=1.45,
        )
    if slot == "mn_tunnel_rock":
        return pbr.get_layered_material(
            mat_name, b["rock_base"],
            tint=b["rock_tint_int"], climate=climate, climate_amount=b["climate_int"],
            wealth=wealth, wear=wear + 0.08, uv_scale=0.42, triplanar=True,
            rough_bias=0.10, bump_strength=1.40,
        )
    if slot == "mn_concrete_heavy":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist",
            tint=b["concrete_tint"], climate=climate, climate_amount=clim_amt * 0.85,
            wealth=wealth, wear=wear, uv_scale=0.35, triplanar=True,
            rough_bias=0.12, bump_strength=1.15,
        )
    if slot == "mn_steel_arch":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=b["steel_arch_tint"], climate=climate, climate_amount=clim_amt * 0.70,
            wealth=wealth, wear=wear, uv_scale=0.55, triplanar=True,
            rough_bias=0.06, metallic_override=0.72, bump_strength=0.95,
        )
    if slot == "mn_steel_dark":
        return pbr.get_layered_material(
            mat_name, "dark_metal",
            tint=b["steel_dark_tint"], climate=climate, climate_amount=clim_amt * 0.55,
            wealth=wealth, wear=wear, uv_scale=0.60, triplanar=True,
            rough_bias=0.05, metallic_override=0.84, bump_strength=0.90,
        )
    if slot == "mn_safety_yellow":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=b["yellow_tint"], climate=climate, climate_amount=clim_amt * 0.50,
            wealth=wealth, wear=wear + 0.05, uv_scale=0.60, triplanar=True,
            rough_bias=0.08, metallic_override=0.22, bump_strength=0.85,
        )
    if slot == "mn_hazard_orange":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=b["orange_tint"], climate=climate, climate_amount=clim_amt * 0.50,
            wealth=wealth, wear=wear + 0.05, uv_scale=0.60, triplanar=True,
            rough_bias=0.08, metallic_override=0.24, bump_strength=0.85,
        )
    if slot == "mn_corrugated_rust":
        return pbr.get_layered_material(
            mat_name, "corrugated_rust",
            tint=b["rust_tint"], climate=climate, climate_amount=clim_amt * 0.75,
            wealth=wealth, wear=wear + 0.12, uv_scale=0.50, triplanar=True,
            rough_bias=0.10, bump_strength=1.20,
        )
    if slot == "mn_lagging_wood":
        return pbr.get_layered_material(
            mat_name, "weathered_wood",
            tint=b["wood_tint"], climate=climate, climate_amount=clim_amt * 0.45,
            wealth=wealth, wear=wear + 0.10, uv_scale=0.55, triplanar=True,
            rough_bias=0.14, bump_strength=1.15,
        )
    if slot == "mn_grate_floor":
        return pbr.get_layered_material(
            mat_name, "rusty_grate",
            tint=(0.42, 0.44, 0.46), climate=climate, climate_amount=clim_amt * 0.60,
            wealth=wealth, wear=wear, uv_scale=0.85, triplanar=True,
            rough_bias=0.04, metallic_override=0.78, bump_strength=1.15,
        )
    if slot == "mn_vent_duct":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=b["duct_tint"], climate=climate, climate_amount=clim_amt * 0.40,
            wealth=wealth, wear=wear * 0.85, uv_scale=0.65, triplanar=True,
            rough_bias=0.10, metallic_override=0.82, bump_strength=0.80,
        )
    if slot == "mn_cable_black":
        return pbr.get_layered_material(
            mat_name, "dark_metal",
            tint=(0.09, 0.10, 0.11), climate=climate, climate_amount=clim_amt * 0.25,
            wealth=wealth, wear=wear * 0.6, uv_scale=1.2, triplanar=True,
            rough_bias=0.34, metallic_override=0.05, bump_strength=0.55,
        )
    if slot == "mn_cable_orange":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=(0.88, 0.34, 0.05), climate=climate, climate_amount=clim_amt * 0.25,
            wealth=wealth, wear=wear * 0.5, uv_scale=1.2, triplanar=True,
            rough_bias=0.22, metallic_override=0.06, bump_strength=0.50,
        )
    if slot == "mn_ore_rock":
        return pbr.get_layered_material(
            mat_name, b["rock_base"],
            tint=(0.24, 0.20, 0.18), climate=climate, climate_amount=0.12,
            wealth=wealth, wear=0.7, uv_scale=0.75, triplanar=True,
            rough_bias=0.02, metallic_override=0.35, bump_strength=1.50,
        )
    if slot == "mn_pad_surface":
        return pbr.make_scifi_pad_material(mat_name, climate=climate, wealth=wealth)
    if slot == "mn_glass_control":
        return pbr.get_glass_material(mat_name, tint=(0.70, 0.86, 0.94), roughness=0.06)
    if slot == "mn_chrome_rod":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=(0.88, 0.90, 0.94), climate=climate, climate_amount=0.05,
            wealth=0.85, wear=0.15, uv_scale=1.0, triplanar=True,
            rough_bias=-0.18, metallic_override=0.96, bump_strength=0.25,
        )
    if slot == "mn_olive_case":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=(0.30, 0.36, 0.22), climate=climate, climate_amount=clim_amt * 0.45,
            wealth=wealth, wear=wear, uv_scale=0.75, triplanar=True,
            rough_bias=0.16, metallic_override=0.18, bump_strength=0.80,
        )
    if slot == "mn_emissive_amber":
        return pbr.get_emissive_material(mat_name, b["amber_color"], strength=9.5)
    if slot == "mn_emissive_warm":
        return pbr.get_emissive_material(mat_name, b["warm_color"], strength=8.0)
    if slot == "mn_emissive_cyan":
        return pbr.get_emissive_material(mat_name, b["cyan_color"], strength=3.4)
    if slot == "mn_emissive_red":
        return pbr.get_emissive_material(mat_name, (1.0, 0.14, 0.05), strength=12.0)
    if slot == "mn_emissive_green":
        return pbr.get_emissive_material(mat_name, (0.14, 0.95, 0.28), strength=9.0)
    if slot == "mn_emissive_ore_vein":
        return pbr.get_emissive_material(mat_name, b["ore_vein_color"], strength=b["ore_vein_strength"])
    return pbr.get_layered_material(mat_name, "dark_metal", climate=climate, wealth=wealth)


# ---------------------------------------------------------------------------
# Fast Vectorized Multi-Octave 3D Geological Rock Noise (Stratified + Fractured)
# ---------------------------------------------------------------------------
def _hash3(ix: np.ndarray, iy: np.ndarray, iz: np.ndarray, seed: int) -> np.ndarray:
    n = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return (n.astype(np.float64) / 4294967295.0)


def _value_noise_3d(x: np.ndarray, y: np.ndarray, z: np.ndarray, seed: int) -> np.ndarray:
    ix = np.floor(x).astype(np.int64)
    iy = np.floor(y).astype(np.int64)
    iz = np.floor(z).astype(np.int64)
    fx = x - ix
    fy = y - iy
    fz = z - iz
    # Quintic smoothstep
    ux = fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0)
    uy = fy * fy * fy * (fy * (fy * 6.0 - 15.0) + 10.0)
    uz = fz * fz * fz * (fz * (fz * 6.0 - 15.0) + 10.0)

    c000 = _hash3(ix,     iy,     iz,     seed)
    c100 = _hash3(ix + 1, iy,     iz,     seed)
    c010 = _hash3(ix,     iy + 1, iz,     seed)
    c110 = _hash3(ix + 1, iy + 1, iz,     seed)
    c001 = _hash3(ix,     iy,     iz + 1, seed)
    c101 = _hash3(ix + 1, iy,     iz + 1, seed)
    c011 = _hash3(ix,     iy + 1, iz + 1, seed)
    c111 = _hash3(ix + 1, iy + 1, iz + 1, seed)

    c00 = c000 + (c100 - c000) * ux
    c10 = c010 + (c110 - c010) * ux
    c01 = c001 + (c101 - c001) * ux
    c11 = c011 + (c111 - c011) * ux
    c0 = c00 + (c10 - c00) * uy
    c1 = c01 + (c11 - c01) * uy
    return c0 + (c1 - c0) * uz


def eval_rock_noise(
    pts: np.ndarray,
    seed: int = 17,
    scale: float = 0.65,
    strata_weight: float = 0.35,
    ridge_weight: float = 0.50,
    crag_weight: float = 0.25,
) -> np.ndarray:
    """Evaluates multi-octave stratified + ridged fractured rock height in [-1, 1]."""
    x = pts[:, 0] * scale
    y = pts[:, 1] * scale
    z = pts[:, 2] * scale

    # Domain warp for organic geological folding
    wx = _value_noise_3d(x * 0.55 + 3.1, y * 0.55, z * 0.55, seed + 1) * 1.4 - 0.7
    wy = _value_noise_3d(x * 0.55, y * 0.55 + 5.7, z * 0.55, seed + 2) * 1.4 - 0.7
    wz = _value_noise_3d(x * 0.55, y * 0.55, z * 0.55 + 9.3, seed + 3) * 0.9 - 0.45

    # 1. Stratified rock bedding ledges (terraced sedimentary/basalt layers)
    sz = (z + wz * 0.65) * 2.2 + 0.35 * wx
    strata = np.sin(sz * math.pi)
    strata = np.tanh(strata * 2.2)  # Crisp stepped rock shelves

    # 2. Ridged multifractal fracture planes (angular blasted rock facets)
    n1 = _value_noise_3d(x + wx, y + wy, z + wz, seed + 10)
    r1 = 1.0 - np.abs(n1 * 2.0 - 1.0)
    r1 = (r1 ** 1.7) * 2.0 - 1.0

    n2 = _value_noise_3d(x * 2.15 + 11.2, y * 2.15 + 4.3, z * 2.15, seed + 20)
    r2 = 1.0 - np.abs(n2 * 2.0 - 1.0)
    r2 = (r2 ** 1.8) * 2.0 - 1.0

    # 3. High-frequency fractured crags & stone chips
    n3 = _value_noise_3d(x * 4.5 + 2.7, y * 4.5 + 8.1, z * 4.5 + 1.9, seed + 30) * 2.0 - 1.0
    n4 = _value_noise_3d(x * 9.2 + 6.4, y * 9.2 + 1.2, z * 9.2 + 5.3, seed + 40) * 2.0 - 1.0

    out = (
        strata_weight * strata
        + ridge_weight * (0.68 * r1 + 0.32 * r2)
        + crag_weight * (0.65 * n3 + 0.35 * n4)
    )
    return np.clip(out, -1.25, 1.25)


# 5x7 crisp stencil bitmap font for 3D flush pad markings (e.g. "PAD 01" — NEVER "H"!)
_STENCIL_5X7: dict[str, list[str]] = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


# ---------------------------------------------------------------------------
# High-Poly Nanite-Tier MineBuilder
# ---------------------------------------------------------------------------
class MineBuilder:
    """High-poly hybrid organic rock + bolted industrial hard-surface + Bezier cable builder."""

    def __init__(self, name: str):
        self.name = name
        self.buckets: dict[str, bmesh.types.BMesh] = {}
        self.colliders: list[dict[str, Any]] = []
        self.sockets: list[dict[str, Any]] = []

    def _bm(self, bucket: str) -> bmesh.types.BMesh:
        bm = self.buckets.get(bucket)
        if bm is None:
            bm = bmesh.new()
            self.buckets[bucket] = bm
        return bm

    def add_socket(self, name: str, pos: tuple[float, float, float], direction: tuple[float, float, float], tag: str = "snap") -> None:
        self.sockets.append({
            "name": name,
            "pos": [round(float(v), 4) for v in pos],
            "dir": [round(float(v), 4) for v in direction],
            "tag": tag,
        })

    def add_collider_box(self, center: tuple[float, float, float], size: tuple[float, float, float]) -> None:
        cx, cy, cz = center
        hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        pts = [
            (cx - hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz - hz),
            (cx + hx, cy + hy, cz - hz), (cx - hx, cy + hy, cz - hz),
            (cx - hx, cy - hy, cz + hz), (cx + hx, cy - hy, cz + hz),
            (cx + hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz + hz),
        ]
        faces = [
            (0, 3, 2, 1), (4, 5, 6, 7),
            (0, 1, 5, 4), (2, 3, 7, 6),
            (1, 2, 6, 5), (3, 0, 4, 7),
        ]
        self.colliders.append({"pts": pts, "faces": faces})

    def _tag_faces(self, faces, mat: str) -> None:
        idx = MINE_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    # -- Core Hard-Surface Primitives --
    def add_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: str,
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        bm = self._bm(bucket)
        sx, sy, sz = size
        m = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((sx, sy, sz, 1.0))
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        verts = set(res["verts"])
        faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_prism(
        self,
        pts_xy: list[tuple[float, float]],
        z0: float,
        z1: float,
        mat: str,
        bucket: str = "chunky",
        matrix: Matrix | None = None,
    ) -> None:
        bm = self._bm(bucket)
        n = len(pts_xy)
        bot = [bm.verts.new(Vector((x, y, z0))) for x, y in pts_xy]
        top = [bm.verts.new(Vector((x, y, z1))) for x, y in pts_xy]
        if matrix is not None:
            for v in bot + top:
                v.co = matrix @ v.co
        faces = []
        try:
            faces.append(bm.faces.new(list(reversed(bot))))
        except ValueError:
            pass
        try:
            faces.append(bm.faces.new(top))
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            try:
                faces.append(bm.faces.new([bot[i], bot[j], top[j], top[i]]))
            except ValueError:
                pass
        self._tag_faces(faces, mat)

    def add_cyl(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        r0: float,
        r1: float | None = None,
        mat: str = "mn_steel_dark",
        bucket: str = "frame",
        segs: int = 16,
        cap: bool = True,
    ) -> None:
        v0 = Vector(p0)
        v1 = Vector(p1)
        axis = v1 - v0
        length = axis.length
        if length < 1e-5:
            return
        if r1 is None:
            r1 = r0
        mid = (v0 + v1) * 0.5
        quat = Vector((0.0, 0.0, 1.0)).rotation_difference(axis.normalized())
        m = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
        bm = self._bm(bucket)
        res = bmesh.ops.create_cone(
            bm, cap_ends=cap, cap_tris=False, segments=segs,
            radius1=r0, radius2=r1, depth=length, matrix=m,
        )
        verts = set(res["verts"])
        faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_strut(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        w: float,
        h: float | None = None,
        mat: str = "mn_steel_arch",
        bucket: str = "frame",
    ) -> None:
        v0 = Vector(p0)
        v1 = Vector(p1)
        axis = v1 - v0
        length = axis.length
        if length < 1e-5:
            return
        if h is None:
            h = w
        mid = (v0 + v1) * 0.5
        quat = Vector((0.0, 0.0, 1.0)).rotation_difference(axis.normalized())
        m = Matrix.Translation(mid) @ quat.to_matrix().to_4x4() @ Matrix.Diagonal((w, h, length, 1.0))
        bm = self._bm(bucket)
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        verts = set(res["verts"])
        faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_ibeam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        depth: float = 0.24,
        flange_w: float = 0.16,
        web_t: float = 0.028,
        flange_t: float = 0.032,
        up_hint: tuple[float, float, float] = (0.0, 0.0, 1.0),
        mat: str = "mn_steel_arch",
        bucket: str = "plate",
    ) -> None:
        """Builds a true 3-part structural steel I-beam (two flanges + central web)."""
        v0 = Vector(p0)
        v1 = Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 1e-5:
            return
        z_ax = d.normalized()
        up = Vector(up_hint)
        if abs(z_ax.dot(up.normalized())) > 0.96:
            up = Vector((1.0, 0.0, 0.0)) if abs(z_ax.x) < 0.8 else Vector((0.0, 1.0, 0.0))
        x_ax = up.cross(z_ax).normalized()
        y_ax = z_ax.cross(x_ax).normalized()  # depth direction
        mid = (v0 + v1) * 0.5

        rot_m = Matrix((
            (x_ax.x, y_ax.x, z_ax.x, 0.0),
            (x_ax.y, y_ax.y, z_ax.y, 0.0),
            (x_ax.z, y_ax.z, z_ax.z, 0.0),
            (0.0,    0.0,    0.0,    1.0),
        ))
        bm = self._bm(bucket)
        web_h = max(0.02, depth - 2.0 * flange_t)
        parts = [
            (Vector((0.0, 0.0, 0.0)), (web_t, web_h, L)),
            (Vector((0.0, +(depth - flange_t) * 0.5, 0.0)), (flange_w, flange_t, L)),
            (Vector((0.0, -(depth - flange_t) * 0.5, 0.0)), (flange_w, flange_t, L)),
        ]
        for off, sz in parts:
            m = Matrix.Translation(mid + (rot_m @ off)) @ rot_m @ Matrix.Diagonal((sz[0], sz[1], sz[2], 1.0))
            res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
            verts = set(res["verts"])
            faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
            self._tag_faces(faces, mat)

    def add_bolt_row(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        count: int,
        normal: tuple[float, float, float],
        radius: float = 0.020,
        height: float = 0.018,
        mat: str = "mn_steel_dark",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        n = Vector(normal).normalized()
        for i in range(count):
            t = 0.5 if count == 1 else i / (count - 1)
            c = v0.lerp(v1, t)
            self.add_cyl(tuple(c), tuple(c + n * height), radius, radius, mat=mat, bucket="fine", segs=6)

    def add_hydraulic_ram(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        cyl_r: float = 0.08,
        rod_r: float = 0.045,
        mat_cyl: str = "mn_safety_yellow",
        mat_rod: str = "mn_chrome_rod",
        mat_clevis: str = "mn_steel_dark",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 0.05:
            return
        u = d.normalized()
        mid_cyl = v0 + u * (L * 0.56)
        self.add_cyl(tuple(v0), tuple(v0 + u * 0.08), cyl_r * 1.15, cyl_r * 1.15, mat=mat_clevis, bucket="frame", segs=12)
        self.add_cyl(tuple(v0 + u * 0.06), tuple(mid_cyl), cyl_r, cyl_r, mat=mat_cyl, bucket="plate", segs=16)
        self.add_cyl(tuple(mid_cyl), tuple(mid_cyl + u * 0.06), cyl_r * 1.18, cyl_r * 1.12, mat=mat_clevis, bucket="frame", segs=16)
        self.add_cyl(tuple(mid_cyl + u * 0.04), tuple(v1 - u * 0.06), rod_r, rod_r, mat=mat_rod, bucket="frame", segs=14)
        self.add_cyl(tuple(v1 - u * 0.08), tuple(v1), cyl_r * 1.0, cyl_r * 1.0, mat=mat_clevis, bucket="frame", segs=12)

    def add_tube_path(
        self,
        points: list[Vector],
        radius: float,
        mat: str,
        bucket: str = "cable",
        radial_segs: int = 10,
        corrugate_amp: float = 0.0,
        corrugate_freq: float = 0.0,
        cap_ends: bool = True,
    ) -> None:
        """Sweeps a smooth cylindrical or corrugated tube along a 3D point path."""
        if len(points) < 2:
            return
        bm = self._bm(bucket)
        rings = []
        cum_dist = 0.0
        prev_n = None
        for i, p in enumerate(points):
            if i > 0:
                cum_dist += (p - points[i - 1]).length
            if i == 0:
                t = (points[1] - points[0]).normalized()
            elif i == len(points) - 1:
                t = (points[-1] - points[-2]).normalized()
            else:
                t = (points[i + 1] - points[i - 1]).normalized()
            if prev_n is None:
                ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.9 else Vector((1.0, 0.0, 0.0))
                n = t.cross(ref).normalized()
            else:
                # Parallel transport frame to prevent twisting
                n = prev_n - t * prev_n.dot(t)
                if n.length < 1e-5:
                    ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.9 else Vector((1.0, 0.0, 0.0))
                    n = t.cross(ref).normalized()
                else:
                    n.normalize()
            b = t.cross(n).normalized()
            prev_n = n

            r = radius
            if corrugate_amp > 0.0 and corrugate_freq > 0.0:
                r = radius + corrugate_amp * math.sin(cum_dist * corrugate_freq * 2.0 * math.pi)
            ring = []
            for s in range(radial_segs):
                ang = (2.0 * math.pi * s) / radial_segs
                co = p + (n * math.cos(ang) + b * math.sin(ang)) * r
                ring.append(bm.verts.new(co))
            rings.append(ring)

        faces = []
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for s in range(radial_segs):
                sn = (s + 1) % radial_segs
                try:
                    faces.append(bm.faces.new([r0[s], r0[sn], r1[sn], r1[s]]))
                except ValueError:
                    pass
        if cap_ends:
            try:
                faces.append(bm.faces.new(list(reversed(rings[0]))))
                faces.append(bm.faces.new(rings[-1]))
            except ValueError:
                pass
        self._tag_faces(faces, mat)

    def add_sagging_cable_bundle(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        sag: float = 0.24,
        strands: int = 3,
        radius: float = 0.022,
        mats: tuple[str, ...] = ("mn_cable_black", "mn_cable_orange", "mn_cable_black"),
        segs: int = 16,
        clamp_ends: bool = True,
    ) -> None:
        """Sweeps a multi-strand sagging catenary/Bezier power cable bundle with clamps."""
        v0, v1 = Vector(p0), Vector(p1)
        chord = v1 - v0
        side = chord.cross(Vector((0.0, 0.0, 1.0)))
        if side.length < 1e-4:
            side = Vector((1.0, 0.0, 0.0))
        else:
            side.normalize()

        for k in range(strands):
            frac = (k - (strands - 1) * 0.5)
            off_s = side * (frac * radius * 2.1)
            off_z = Vector((0.0, 0.0, -abs(frac) * radius * 0.9))
            sag_k = sag * (1.0 + 0.14 * (k % 3))
            pts = []
            for i in range(segs + 1):
                t = i / segs
                p = v0.lerp(v1, t) + off_s + off_z
                p.z -= 4.0 * sag_k * t * (1.0 - t)
                pts.append(p)
            self.add_tube_path(pts, radius=radius, mat=mats[k % len(mats)], bucket="cable", radial_segs=8)

        if clamp_ends:
            for pt in (v0, v1):
                self.add_box(tuple(pt), (0.09, 0.09, 0.09), mat="mn_steel_dark", bucket="fine")

    def add_corrugated_duct(
        self,
        control_pts: list[tuple[float, float, float]],
        radius: float = 0.24,
        mat: str = "mn_vent_duct",
        ring_pitch: float = 0.14,
        ring_amp: float = 0.016,
        radial_segs: int = 18,
        add_flanges: bool = True,
    ) -> None:
        """Builds a finely ribbed corrugated metal ventilation duct along a 3D polyline."""
        dense: list[Vector] = []
        vecs = [Vector(p) for p in control_pts]
        step = max(0.035, ring_pitch * 0.35)
        for i in range(len(vecs) - 1):
            a, b = vecs[i], vecs[i + 1]
            L = (b - a).length
            n = max(4, int(math.ceil(L / step)))
            for k in range(n):
                dense.append(a.lerp(b, k / n))
        dense.append(vecs[-1])
        self.add_tube_path(
            dense, radius=radius, mat=mat, bucket="cable",
            radial_segs=radial_segs, corrugate_amp=ring_amp,
            corrugate_freq=1.0 / ring_pitch, cap_ends=False,
        )
        if add_flanges:
            # Flange collars at start, end, and segment joints
            for i, p in enumerate(vecs):
                if i < len(vecs) - 1:
                    d = (vecs[i + 1] - p).normalized()
                else:
                    d = (p - vecs[i - 1]).normalized()
                self.add_cyl(
                    tuple(p - d * 0.03), tuple(p + d * 0.03),
                    radius + 0.042, radius + 0.042, mat="mn_steel_dark", bucket="frame", segs=radial_segs,
                )

    def add_caged_worklight(
        self,
        pos: tuple[float, float, float],
        facing: tuple[float, float, float] = (0.0, 0.0, -1.0),
        mat_emissive: str = "mn_emissive_amber",
        scale: float = 1.0,
    ) -> None:
        """Detailed industrial caged mine work-light with die-cast base, lens & protective wire cage."""
        c = Vector(pos)
        n = Vector(facing).normalized()
        quat = Vector((0.0, 0.0, 1.0)).rotation_difference(n)
        up = n
        rx = quat @ Vector((1.0, 0.0, 0.0))
        ry = quat @ Vector((0.0, 1.0, 0.0))

        # Cast base housing
        self.add_cyl(tuple(c), tuple(c + up * (0.08 * scale)), 0.14 * scale, 0.11 * scale, mat="mn_steel_dark", bucket="frame", segs=12)
        # Yellow safety collar
        self.add_cyl(tuple(c + up * (0.07 * scale)), tuple(c + up * (0.11 * scale)), 0.115 * scale, 0.115 * scale, mat="mn_safety_yellow", bucket="fine", segs=12)
        # Glowing glass bulb dome
        self.add_cyl(tuple(c + up * (0.10 * scale)), tuple(c + up * (0.24 * scale)), 0.085 * scale, 0.070 * scale, mat=mat_emissive, bucket="raw", segs=12)
        # Protective wire cage ring + 4 ribs
        self.add_cyl(tuple(c + up * (0.24 * scale)), tuple(c + up * (0.265 * scale)), 0.105 * scale, 0.095 * scale, mat="mn_steel_dark", bucket="fine", segs=12)
        for k in range(4):
            ang = k * math.pi * 0.5 + math.pi * 0.25
            off = (rx * math.cos(ang) + ry * math.sin(ang)) * (0.102 * scale)
            self.add_cyl(tuple(c + up * (0.08 * scale) + off), tuple(c + up * (0.255 * scale) + off), 0.008 * scale, 0.008 * scale, mat="mn_steel_dark", bucket="fine", segs=6)

    def add_curved_ibeam_arch(
        self,
        y_pos: float,
        half_w: float = 2.04,
        leg_h: float = 2.15,
        arch_r: float = 1.65,
        depth: float = 0.22,
        flange_w: float = 0.16,
        mat: str = "mn_steel_arch",
        segs: int = 16,
        gussets: bool = True,
        anchor_bolts: bool = True,
        z_base: float = 0.0,
        rot_z: float = 0.0,
        origin_xy: tuple[float, float] = (0.0, 0.0),
    ) -> None:
        """Builds a heavy curved horseshoe steel I-beam mine tunnel arch rib with gussets & rock anchors."""
        rot_m = Matrix.Rotation(rot_z, 4, "Z")
        ox, oy = origin_xy

        def xform(x: float, y: float, z: float) -> tuple[float, float, float]:
            v = rot_m @ Vector((x, y, 0.0))
            return (v.x + ox, v.y + oy, z + z_base)

        # Build centerline points from left foot -> left shoulder -> semicircular arch -> right shoulder -> right foot
        pts: list[tuple[float, float]] = [(-half_w, 0.0), (-half_w, leg_h)]
        for i in range(1, segs):
            ang = math.pi - (math.pi * i) / segs  # pi -> 0
            px = half_w * math.cos(ang)
            pz = leg_h + arch_r * math.sin(ang)
            pts.append((px, pz))
        pts.extend([(half_w, leg_h), (half_w, 0.0)])

        # Tangent hint along Y for each segment so web lies in XZ plane and flanges face radially!
        y_hint_v = rot_m @ Vector((0.0, 1.0, 0.0))
        y_hint = (y_hint_v.x, y_hint_v.y, y_hint_v.z)

        for i in range(len(pts) - 1):
            x0, z0 = pts[i]
            x1, z1 = pts[i + 1]
            # Slight overlap at joints for seamless mitered continuity
            dx, dz = x1 - x0, z1 - z0
            L = math.hypot(dx, dz)
            if L < 1e-4:
                continue
            ext = 0.035 / L
            p0 = xform(x0 - dx * ext, y_pos, z0 - dz * ext)
            p1 = xform(x1 + dx * ext, y_pos, z1 + dz * ext)
            self.add_ibeam(p0, p1, depth=depth, flange_w=flange_w, web_t=0.028, flange_t=0.030, up_hint=y_hint, mat=mat, bucket="plate")

        # Steel foot baseplates bolted to tunnel floor
        for sx in (-half_w, half_w):
            fp = xform(sx, y_pos, 0.035)
            self.add_box(fp, (0.34, 0.28, 0.07), mat="mn_steel_dark", bucket="frame", rot=(0.0, 0.0, rot_z))
            self.add_bolt_row(xform(sx - 0.11, y_pos - 0.08, 0.07), xform(sx + 0.11, y_pos - 0.08, 0.07), 2, (0, 0, 1))
            self.add_bolt_row(xform(sx - 0.11, y_pos + 0.08, 0.07), xform(sx + 0.11, y_pos + 0.08, 0.07), 2, (0, 0, 1))

        # Riveted splice gusset plates at crown & 45-deg shoulders
        if gussets:
            for ang in (math.pi * 0.25, math.pi * 0.5, math.pi * 0.75):
                gx = half_w * math.cos(ang)
                gz = leg_h + arch_r * math.sin(ang)
                gp = xform(gx, y_pos, gz)
                self.add_box(gp, (0.28, flange_w + 0.05, 0.28), mat="mn_steel_dark", bucket="frame", rot=(0.0, ang - math.pi * 0.5, rot_z))

        # Rock-anchor bearing plates + threaded rods pinned outward into rock wall
        if anchor_bolts:
            for ang in (0.18, 0.72, 1.57, 2.42, 2.96):
                nx = math.cos(ang)
                nz = math.sin(ang)
                ax = (half_w + 0.14) * nx
                az = leg_h + (arch_r + 0.14) * nz
                p_in = xform(ax - nx * 0.06, y_pos, az - nz * 0.06)
                p_out = xform(ax + nx * 0.26, y_pos, az + nz * 0.26)
                self.add_cyl(p_in, p_out, 0.022, 0.022, mat="mn_steel_dark", bucket="fine", segs=8)
                self.add_box(xform(ax, y_pos, az), (0.18, 0.18, 0.03), mat="mn_steel_dark", bucket="fine", rot=(0.0, ang - math.pi * 0.5, rot_z))

    def add_ore_rails(
        self,
        y0: float,
        y1: float,
        gauge: float = 1.10,
        z_floor: float = 0.0,
        ties: bool = True,
        rot_z: float = 0.0,
        origin_xy: tuple[float, float] = (0.0, 0.0),
    ) -> None:
        """Adds twin steel ore-cart rails and timber/steel crossties flush on the tunnel floor."""
        rot_m = Matrix.Rotation(rot_z, 4, "Z")
        ox, oy = origin_xy

        def xf(x: float, y: float, z: float) -> tuple[float, float, float]:
            v = rot_m @ Vector((x, y, 0.0))
            return (v.x + ox, v.y + oy, z + z_floor)

        length = abs(y1 - y0)
        ymid = (y0 + y1) * 0.5
        if ties:
            n_ties = max(2, int(round(length / 0.52)))
            for i in range(n_ties):
                ty = y0 + (i + 0.5) * (length / n_ties)
                self.add_box(xf(0.0, ty, 0.010), (gauge + 0.44, 0.13, 0.024), mat="mn_lagging_wood", bucket="frame", rot=(0.0, 0.0, rot_z))
                for sx in (-gauge * 0.5, gauge * 0.5):
                    self.add_box(xf(sx, ty, 0.024), (0.11, 0.09, 0.012), mat="mn_steel_dark", bucket="fine", rot=(0.0, 0.0, rot_z))
        # Twin rails (low-profile 4cm tall so player walks smoothly across them)
        for sx in (-gauge * 0.5, gauge * 0.5):
            self.add_box(xf(sx, ymid, 0.032), (0.055, length, 0.044), mat="mn_steel_dark", bucket="frame", rot=(0.0, 0.0, rot_z))
            self.add_box(xf(sx, ymid, 0.054), (0.042, length, 0.016), mat="mn_chrome_rod", bucket="fine", rot=(0.0, 0.0, rot_z))

    def add_grate_deck(
        self,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z_top: float = 0.0,
        thickness: float = 0.32,
        trench_w: float = 1.4,
        mat_slab: str = "mn_concrete_heavy",
        mat_grate: str = "mn_grate_floor",
        rot_z: float = 0.0,
        origin_xy: tuple[float, float] = (0.0, 0.0),
    ) -> None:
        """Builds a solid concrete industrial deck with recessed grated center utility trench."""
        rot_m = Matrix.Rotation(rot_z, 4, "Z")
        ox, oy = origin_xy

        def xf(x: float, y: float, z: float) -> tuple[float, float, float]:
            v = rot_m @ Vector((x, y, 0.0))
            return (v.x + ox, v.y + oy, z)

        W = x1 - x0
        L = y1 - y0
        xc = (x0 + x1) * 0.5
        yc = (y0 + y1) * 0.5
        side_w = max(0.25, (W - trench_w) * 0.5)

        # Solid bottom base plate (prevents any light leaks from below)
        self.add_box(xf(xc, yc, z_top - thickness * 0.72), (W, L, thickness * 0.56), mat=mat_slab, bucket="chunky", rot=(0.0, 0.0, rot_z))
        # Left & right raised concrete shoulders
        for sign in (-1.0, 1.0):
            sx = xc + sign * (trench_w * 0.5 + side_w * 0.5)
            self.add_box(xf(sx, yc, z_top - thickness * 0.22), (side_w, L, thickness * 0.44), mat=mat_slab, bucket="chunky", rot=(0.0, 0.0, rot_z))
            # Steel curb lip edging the trench
            cx = xc + sign * (trench_w * 0.5 + 0.03)
            self.add_box(xf(cx, yc, z_top - 0.025), (0.06, L, 0.05), mat="mn_steel_dark", bucket="frame", rot=(0.0, 0.0, rot_z))

        # Recessed pipe inside trench visible beneath grates
        self.add_cyl(xf(xc - trench_w * 0.22, y0, z_top - 0.14), xf(xc - trench_w * 0.22, y1, z_top - 0.14), 0.055, 0.055, mat="mn_corrugated_rust", bucket="frame", segs=10)
        self.add_cyl(xf(xc + trench_w * 0.20, y0, z_top - 0.15), xf(xc + trench_w * 0.20, y1, z_top - 0.15), 0.040, 0.040, mat="mn_safety_yellow", bucket="frame", segs=10)

        # Grate panel plate + transverse steel bars
        self.add_box(xf(xc, yc, z_top - 0.028), (trench_w - 0.02, L - 0.02, 0.024), mat=mat_grate, bucket="frame", rot=(0.0, 0.0, rot_z))
        n_bars = max(4, int(round(L / 0.22)))
        for i in range(n_bars):
            by = y0 + (i + 0.5) * (L / n_bars)
            self.add_box(xf(xc, by, z_top - 0.010), (trench_w - 0.04, 0.026, 0.022), mat="mn_steel_dark", bucket="fine", rot=(0.0, 0.0, rot_z))

    def add_handrail(
        self,
        pts: list[tuple[float, float, float]],
        height: float = 1.05,
        kickplate: bool = True,
        mat_rail: str = "mn_safety_yellow",
        mat_post: str = "mn_steel_dark",
    ) -> None:
        """Builds industrial tubular steel double handrails with posts & yellow safety toe-kickplate."""
        vecs = [Vector(p) for p in pts]
        for i in range(len(vecs) - 1):
            a, b = vecs[i], vecs[i + 1]
            L = (b - a).length
            if L < 0.05:
                continue
            # Top & mid rails
            self.add_cyl(tuple(a + Vector((0, 0, height))), tuple(b + Vector((0, 0, height))), 0.024, 0.024, mat=mat_rail, bucket="frame", segs=8)
            self.add_cyl(tuple(a + Vector((0, 0, height * 0.52))), tuple(b + Vector((0, 0, height * 0.52))), 0.018, 0.018, mat=mat_rail, bucket="frame", segs=8)
            if kickplate:
                mid = (a + b) * 0.5 + Vector((0, 0, 0.075))
                yaw = math.atan2(b.y - a.y, b.x - a.x)
                self.add_box(tuple(mid), (L, 0.024, 0.14), mat=mat_rail, bucket="frame", rot=(0.0, 0.0, yaw))
            # Stanchion posts every ~1.35 m
            n_posts = max(2, int(math.ceil(L / 1.35)) + 1)
            for k in range(n_posts):
                if i > 0 and k == 0:
                    continue
                p = a.lerp(b, k / (n_posts - 1))
                self.add_cyl(tuple(p), tuple(p + Vector((0, 0, height + 0.02))), 0.024, 0.024, mat=mat_post, bucket="frame", segs=8)
                self.add_box(tuple(p + Vector((0, 0, 0.015))), (0.09, 0.09, 0.03), mat=mat_post, bucket="fine")

    def add_stencil_text(
        self,
        text: str,
        center: tuple[float, float, float],
        pixel_size: float = 0.12,
        thickness: float = 0.012,
        mat: str = "mn_safety_yellow",
        rot_z: float = 0.0,
    ) -> None:
        """Builds crisp flush 3D stencil text (e.g. 'PAD 01') on horizontal surfaces — NEVER 'H'."""
        txt = text.upper()
        total_w = len(txt) * 6 * pixel_size - pixel_size
        total_h = 7 * pixel_size
        cx, cy, cz = center
        rot_m = Matrix.Rotation(rot_z, 4, "Z")
        for ci, ch in enumerate(txt):
            glyph = _STENCIL_5X7.get(ch, _STENCIL_5X7[" "])
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    if bit == "1":
                        lx = -total_w * 0.5 + (ci * 6 + gx + 0.5) * pixel_size
                        ly = +total_h * 0.5 - (gy + 0.5) * pixel_size
                        v = rot_m @ Vector((lx, ly, 0.0))
                        self.add_box(
                            (cx + v.x, cy + v.y, cz + thickness * 0.5),
                            (pixel_size * 0.96, pixel_size * 0.96, thickness),
                            mat=mat, bucket="raw", rot=(0.0, 0.0, rot_z),
                        )

    # -- High-Poly Sculpted Organic Rock Builders --
    def add_rock_boulder(
        self,
        center: tuple[float, float, float],
        radii: tuple[float, float, float],
        seed: int = 101,
        mat: str = "mn_ore_rock",
        subdiv: int = 2,
        amp: float = 0.30,
    ) -> None:
        """Builds a sculpted, faceted, multi-octave displaced high-poly rock boulder."""
        bm = self._bm("rock")
        res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
        verts = res["verts"]
        cx, cy, cz = center
        rx, ry, rz = radii
        pts = np.array([[v.co.x * rx + cx, v.co.y * ry + cy, v.co.z * rz + cz] for v in verts], dtype=np.float64)
        disp = eval_rock_noise(pts, seed=seed, scale=1.4 / max(0.2, min(radii)), strata_weight=0.25, ridge_weight=0.60, crag_weight=0.25)
        for v, d in zip(verts, disp):
            sc = 1.0 + amp * float(d)
            v.co = Vector((v.co.x * rx * sc + cx, v.co.y * ry * sc + cy, v.co.z * rz * sc + cz))
        vset = set(verts)
        faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_ore_crystal_cluster(
        self,
        origin: tuple[float, float, float],
        normal: tuple[float, float, float],
        count: int = 7,
        size: float = 0.32,
        seed: int = 55,
        mat: str = "mn_emissive_ore_vein",
    ) -> None:
        """Builds a faceted crystalline mineral ore vein cluster protruding from a rock fissure."""
        rng = np.random.default_rng(seed)
        c = Vector(origin)
        n = Vector(normal).normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(n.z) < 0.85 else Vector((1.0, 0.0, 0.0))
        tx = n.cross(ref).normalized()
        ty = n.cross(tx).normalized()
        for _ in range(count):
            ox = float(rng.uniform(-size * 0.7, size * 0.7))
            oy = float(rng.uniform(-size * 0.7, size * 0.7))
            tilt_x = float(rng.uniform(-0.45, 0.45))
            tilt_y = float(rng.uniform(-0.45, 0.45))
            dir_v = (n + tx * tilt_x + ty * tilt_y).normalized()
            L = size * float(rng.uniform(0.55, 1.35))
            r = size * float(rng.uniform(0.11, 0.22))
            p0 = c + tx * ox + ty * oy - dir_v * (L * 0.20)
            p1 = p0 + dir_v * L
            self.add_cyl(tuple(p0), tuple(p1), r, r * 0.12, mat=mat, bucket="raw", segs=6, cap=True)

    def add_sculpted_rock_slab(
        self,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z0: float,
        z1: float,
        nx: int = 24,
        ny: int = 6,
        nz: int = 22,
        disp_front: float = 0.48,
        disp_back: float = 0.20,
        disp_side: float = 0.16,
        seed: int = 11,
        scale: float = 0.48,
        mat: str = "mn_cliff_rock",
        feather_edges: bool = True,
        rot_z: float = 0.0,
        origin_xy: tuple[float, float] = (0.0, 0.0),
    ) -> None:
        """Creates a watertight high-poly sculpted cliff/cavern rock wall slab with stratified crags.

        Front sculpted face is at `y = y0` (normal `-Y`); back face is at `y = y1` (`+Y`).
        """
        bm = self._bm("rock")
        # Build dense subdivided box surface cleanly via grid faces
        # Front & Back faces (nx x nz), Top & Bottom (nx x ny), Left & Right (ny x nz)
        xs = np.linspace(x0, x1, nx + 1)
        ys = np.linspace(y0, y1, ny + 1)
        zs = np.linspace(z0, z1, nz + 1)

        # Store unique boundary vertices by integer grid index (ix, iy, iz)
        vmap: dict[tuple[int, int, int], bmesh.types.BMVert] = {}

        def get_v(ix: int, iy: int, iz: int) -> bmesh.types.BMVert:
            key = (ix, iy, iz)
            v = vmap.get(key)
            if v is None:
                v = bm.verts.new(Vector((float(xs[ix]), float(ys[iy]), float(zs[iz]))))
                vmap[key] = v
            return v

        faces = []
        # Front face (iy = 0, facing -Y)
        for ix in range(nx):
            for iz in range(nz):
                faces.append(bm.faces.new([get_v(ix, 0, iz), get_v(ix + 1, 0, iz), get_v(ix + 1, 0, iz + 1), get_v(ix, 0, iz + 1)]))
        # Back face (iy = ny, facing +Y)
        for ix in range(nx):
            for iz in range(nz):
                faces.append(bm.faces.new([get_v(ix + 1, ny, iz), get_v(ix, ny, iz), get_v(ix, ny, iz + 1), get_v(ix + 1, ny, iz + 1)]))
        # Bottom face (iz = 0, facing -Z)
        for ix in range(nx):
            for iy in range(ny):
                faces.append(bm.faces.new([get_v(ix, iy + 1, 0), get_v(ix + 1, iy + 1, 0), get_v(ix + 1, iy, 0), get_v(ix, iy, 0)]))
        # Top face (iz = nz, facing +Z)
        for ix in range(nx):
            for iy in range(ny):
                faces.append(bm.faces.new([get_v(ix, iy, nz), get_v(ix + 1, iy, nz), get_v(ix + 1, iy + 1, nz), get_v(ix, iy + 1, nz)]))
        # Left face (ix = 0, facing -X)
        for iy in range(ny):
            for iz in range(nz):
                faces.append(bm.faces.new([get_v(0, iy + 1, iz), get_v(0, iy, iz), get_v(0, iy, iz + 1), get_v(0, iy + 1, iz + 1)]))
        # Right face (ix = nx, facing +X)
        for iy in range(ny):
            for iz in range(nz):
                faces.append(bm.faces.new([get_v(nx, iy, iz), get_v(nx, iy + 1, iz), get_v(nx, iy + 1, iz + 1), get_v(nx, iy, iz + 1)]))

        keys = list(vmap.keys())
        verts = [vmap[k] for k in keys]
        pts = np.array([[v.co.x, v.co.y, v.co.z] for v in verts], dtype=np.float64)
        n_vals = eval_rock_noise(pts, seed=seed, scale=scale, strata_weight=0.40, ridge_weight=0.48, crag_weight=0.26)
        n_side = eval_rock_noise(pts + 17.3, seed=seed + 7, scale=scale * 1.15, strata_weight=0.25, ridge_weight=0.50, crag_weight=0.30)

        W = max(1e-4, x1 - x0)
        H = max(1e-4, z1 - z0)
        rot_m = Matrix.Rotation(rot_z, 4, "Z")
        ox, oy = origin_xy

        for (ix, iy, iz), v, nv, ns in zip(keys, verts, n_vals, n_side):
            fx = ix / nx
            fz = iz / nz
            env = 1.0
            if feather_edges:
                # Gently keep snap borders close to grid while staying rugged
                ex = min(1.0, min(fx, 1.0 - fx) * 6.0)
                ez = min(1.0, min(fz, 1.0 - fz) * 6.0)
                env = 0.25 + 0.75 * ex * ez
            dy = 0.0
            dx = 0.0
            dz = 0.0
            if iy == 0:
                # Sculpted cliff face protrudes dramatically toward -Y
                dy = -disp_front * (0.45 + 0.55 * float(nv)) * env
                # Natural cliff overhang / talus taper (wider at base, craggy ledges)
                dy -= 0.14 * (1.0 - fz) * env
                dz = 0.10 * float(ns) * env
            elif iy == ny:
                dy = disp_back * float(nv) * env
            if ix == 0:
                dx = -disp_side * max(0.0, float(ns)) * (0.35 if feather_edges else 1.0)
            elif ix == nx:
                dx = disp_side * max(0.0, float(ns)) * (0.35 if feather_edges else 1.0)
            if iz == nz:
                dz += disp_side * 1.2 * float(nv) * env

            p = Vector((v.co.x + dx, v.co.y + dy, v.co.z + dz))
            if rot_z != 0.0 or ox != 0.0 or oy != 0.0:
                p = (rot_m @ p) + Vector((ox, oy, 0.0))
            v.co = p

        self._tag_faces(faces, mat)

    def add_sculpted_tunnel_rock_shell(
        self,
        y0: float,
        y1: float,
        half_w: float = 2.16,
        leg_h: float = 2.18,
        arch_r: float = 1.76,
        wall_thick: float = 0.65,
        nu: int = 34,
        nv: int = 24,
        disp_in: float = 0.15,
        disp_out: float = 0.36,
        seed: int = 31,
        mat: str = "mn_tunnel_rock",
        z_slope: float = 0.0,
        rot_z: float = 0.0,
        origin_xy: tuple[float, float] = (0.0, 0.0),
        open_left: bool = False,
        open_right: bool = False,
        cap_back_y1: bool = False,
        leg_z_start: float = -0.30,
    ) -> None:
        """Builds a thick, watertight, high-poly sculpted rock-cut tunnel vault shell.

        Guarantees zero sky leaks from outside and strict inner walkable clearance (`|x| >= 1.94`, `z >= 3.50`).
        Supports sloped ramps (`z_slope` = total delta-Z from y0 to y1), side openings, and closed heading faces!
        """
        bm = self._bm("rock")
        rot_m = Matrix.Rotation(rot_z, 4, "Z")
        ox, oy = origin_xy

        # Profile curve u in [0..nu]: left leg -> semicircular arch -> right leg
        n_leg = max(2, nu // 5) if (leg_h - leg_z_start) > 0.25 else 0
        n_arch = nu - 2 * n_leg
        prof_inner: list[tuple[float, float, float, float]] = []  # (x, z, nx_out, nz_out)
        for i in range(n_leg):
            t = i / n_leg
            prof_inner.append((-half_w, leg_z_start + t * (leg_h - leg_z_start), -1.0, 0.0))
        for i in range(n_arch + 1):
            ang = math.pi - (math.pi * i) / n_arch
            px = half_w * math.cos(ang)
            pz = leg_h + arch_r * math.sin(ang)
            nx = math.cos(ang)
            nz = math.sin(ang)
            prof_inner.append((px, pz, nx, nz))
        for i in range(1, n_leg + 1):
            t = i / n_leg
            prof_inner.append((half_w, leg_h * (1.0 - t) + leg_z_start * t, 1.0, 0.0))

        nu_pts = len(prof_inner)
        ys = np.linspace(y0, y1, nv + 1)

        # Build inner & outer vertex grids
        in_pts = np.zeros((nu_pts, nv + 1, 3), dtype=np.float64)
        out_pts = np.zeros((nu_pts, nv + 1, 3), dtype=np.float64)
        norms = np.zeros((nu_pts, nv + 1, 3), dtype=np.float64)

        for iu, (px, pz, nx, nz) in enumerate(prof_inner):
            for iv in range(nv + 1):
                fy = iv / nv
                dz_s = z_slope * fy
                in_pts[iu, iv] = (px, float(ys[iv]), pz + dz_s)
                out_pts[iu, iv] = (px + nx * wall_thick, float(ys[iv]), pz + dz_s + nz * wall_thick)
                norms[iu, iv] = (nx, 0.0, nz)

        flat_in = in_pts.reshape(-1, 3)
        flat_out = out_pts.reshape(-1, 3)
        d_in = eval_rock_noise(flat_in, seed=seed, scale=0.88, strata_weight=0.35, ridge_weight=0.52, crag_weight=0.28).reshape(nu_pts, nv + 1)
        d_out = eval_rock_noise(flat_out + 7.1, seed=seed + 5, scale=0.62, strata_weight=0.30, ridge_weight=0.50, crag_weight=0.25).reshape(nu_pts, nv + 1)

        # Displace: push mostly outward, small rugged inward rock pockets clamped cleanly outside walkable clearance
        in_verts: list[list[bmesh.types.BMVert]] = []
        out_verts: list[list[bmesh.types.BMVert]] = []
        for iu in range(nu_pts):
            row_i = []
            row_o = []
            for iv in range(nv + 1):
                fy = iv / nv
                # Keep ends slightly feathered so adjacent tunnel modules overlap tightly
                end_env = 0.45 + 0.55 * min(1.0, min(fy, 1.0 - fy) * 5.0)
                nx, _, nz = norms[iu, iv]
                # Displace inner rock: positive shifts outward into wall, negative juts slightly inward
                shift_i = (0.04 + disp_in * float(d_in[iu, iv])) * end_env
                shift_i = max(-0.14, shift_i)  # Never intrude into steel arch clearance!
                pi = Vector((
                    in_pts[iu, iv, 0] + nx * shift_i,
                    in_pts[iu, iv, 1],
                    in_pts[iu, iv, 2] + nz * shift_i,
                ))
                shift_o = disp_out * (0.35 + 0.65 * float(d_out[iu, iv]))
                po = Vector((
                    out_pts[iu, iv, 0] + nx * shift_o,
                    out_pts[iu, iv, 1],
                    out_pts[iu, iv, 2] + nz * shift_o,
                ))
                if rot_z != 0.0 or ox != 0.0 or oy != 0.0:
                    pi = (rot_m @ pi) + Vector((ox, oy, 0.0))
                    po = (rot_m @ po) + Vector((ox, oy, 0.0))
                row_i.append(bm.verts.new(pi))
                row_o.append(bm.verts.new(po))
            in_verts.append(row_i)
            out_verts.append(row_o)

        faces = []
        for iu in range(nu_pts - 1):
            # Optional side openings (for T-junctions or side alcoves)
            if open_left and iu < n_leg + 2:
                continue
            if open_right and iu >= nu_pts - 1 - (n_leg + 2):
                continue
            for iv in range(nv):
                # Inner face (normals point INWARD into tunnel!)
                faces.append(bm.faces.new([in_verts[iu][iv], in_verts[iu + 1][iv], in_verts[iu + 1][iv + 1], in_verts[iu][iv + 1]]))
                # Outer face (normals point OUTWARD!)
                faces.append(bm.faces.new([out_verts[iu + 1][iv], out_verts[iu][iv], out_verts[iu][iv + 1], out_verts[iu + 1][iv + 1]]))

        # Close end rim collars at y0 and y1 (watertight solid rock walls)
        for iu in range(nu_pts - 1):
            if open_left and iu < n_leg + 2:
                continue
            if open_right and iu >= nu_pts - 1 - (n_leg + 2):
                continue
            faces.append(bm.faces.new([in_verts[iu + 1][0], in_verts[iu][0], out_verts[iu][0], out_verts[iu + 1][0]]))
            faces.append(bm.faces.new([in_verts[iu][nv], in_verts[iu + 1][nv], out_verts[iu + 1][nv], out_verts[iu][nv]]))

        # Close bottom floor skirts
        for iv in range(nv):
            if not open_left:
                faces.append(bm.faces.new([in_verts[0][iv + 1], in_verts[0][iv], out_verts[0][iv], out_verts[0][iv + 1]]))
            if not open_right:
                faces.append(bm.faces.new([in_verts[-1][iv], in_verts[-1][iv + 1], out_verts[-1][iv + 1], out_verts[-1][iv]]))

        self._tag_faces(faces, mat)

        if cap_back_y1:
            # Sculpted solid rock heading wall sealing y1 (e.g. deadend vein face)
            self.add_sculpted_rock_slab(
                -half_w - wall_thick, half_w + wall_thick,
                y1 - 0.55, y1 + 0.55,
                -0.35, leg_h + arch_r + wall_thick,
                nx=26, ny=4, nz=24,
                disp_front=0.45, disp_back=0.15, disp_side=0.10,
                seed=seed + 41, scale=0.72, mat=mat, feather_edges=False,
                rot_z=rot_z, origin_xy=origin_xy,
            )

    # -- Finalize Mesh: Bevels, Weighted Normals, Box UVs, Wear Vertex Colors, Collision --
    def _apply_mod(self, obj, mod_type: str, **kwargs) -> None:
        mod = obj.modifiers.new(name=mod_type, type=mod_type)
        for k, v in kwargs.items():
            setattr(mod, k, v)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)

    def _project_box_uvs(self, mesh: bpy.types.Mesh) -> None:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        uv_layer = bm.loops.layers.uv.verify()
        for f in bm.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for l in f.loops:
                c = l.vert.co
                if az >= ax and az >= ay:
                    l[uv_layer].uv = (c.x, c.y)
                elif ax >= ay:
                    l[uv_layer].uv = (c.y * (1.0 if n.x >= 0 else -1.0), c.z)
                else:
                    l[uv_layer].uv = (c.x * (1.0 if n.y >= 0 else -1.0), c.z)
        bm.to_mesh(mesh)
        bm.free()

    def _bake_wear_fast(self, mesh: bpy.types.Mesh) -> None:
        """Fast vertex color 'Wear' baking (R=convex edge wear, G=crevice/bottom grime, B=0)."""
        n_verts = len(mesh.vertices)
        if n_verts == 0:
            return
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()

        wear_r = np.zeros(n_verts, dtype=np.float32)
        wear_g = np.zeros(n_verts, dtype=np.float32)

        for v in bm.verts:
            convex = 0.0
            concave = 0.0
            for e in v.link_edges:
                if len(e.link_faces) == 2:
                    f0, f1 = e.link_faces[0], e.link_faces[1]
                    dot_n = max(-1.0, min(1.0, f0.normal.dot(f1.normal)))
                    if dot_n < 0.96:
                        ang = math.acos(dot_n)
                        delta = f1.calc_center_median() - f0.calc_center_median()
                        val = min(1.0, (ang - 0.25) / 1.1)
                        if f0.normal.dot(delta) < 0.0:
                            if val > convex:
                                convex = val
                        else:
                            if val > concave:
                                concave = val
            z_grime = max(0.0, 1.0 - abs(v.co.z) / 0.55) * 0.40
            wear_r[v.index] = convex
            wear_g[v.index] = min(1.0, max(concave, z_grime))
        bm.free()

        col_attr = mesh.color_attributes.get("Wear")
        if col_attr is None:
            col_attr = mesh.color_attributes.new("Wear", "BYTE_COLOR", "CORNER")
        n_loops = len(mesh.loops)
        loop_verts = np.empty(n_loops, dtype=np.int32)
        mesh.loops.foreach_get("vertex_index", loop_verts)
        rgba = np.ones((n_loops, 4), dtype=np.float32)
        rgba[:, 0] = wear_r[loop_verts]
        rgba[:, 1] = wear_g[loop_verts]
        rgba[:, 2] = 0.0
        col_attr.data.foreach_set("color", rgba.reshape(-1))

    def finish(self, biome: str = "cinder", interior: bool = False) -> tuple[bpy.types.Object, bpy.types.Object | None]:
        bucket_objs = []
        mats = [get_mine_material(s, biome=biome, interior=interior) for s in MINE_SLOTS]

        for kind, bm in sorted(self.buckets.items()):
            if len(bm.verts) == 0:
                bm.free()
                continue
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            mesh = bpy.data.meshes.new(f"{self.name}_{kind}")
            bm.to_mesh(mesh)
            bm.free()
            for m in mats:
                mesh.materials.append(m)
            obj = bpy.data.objects.new(mesh.name, mesh)
            bpy.context.scene.collection.objects.link(obj)

            width, segs, angle = MINE_BUCKETS[kind]
            if width > 0.0:
                self._apply_mod(
                    obj, "BEVEL",
                    width=width, segments=segs, limit_method="ANGLE",
                    angle_limit=math.radians(angle), use_clamp_overlap=True, harden_normals=False,
                )
            obj.data.shade_smooth()
            if kind in ("rock", "cable"):
                # Pure smooth shading on organic rock & cables (faceted crags come from high-poly geometry!)
                pass
            else:
                obj.data.set_sharp_from_angle(angle=math.radians(angle if width == 0.0 else max(angle, 44.0)))
                self._apply_mod(obj, "WEIGHTED_NORMAL", keep_sharp=True, weight=65, mode="FACE_AREA")
            bucket_objs.append(obj)

        self.buckets.clear()
        if not bucket_objs:
            raise RuntimeError(f"MineBuilder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()
        obj = bpy.context.view_layer.objects.active
        obj.name = self.name
        obj.data.name = self.name
        bpy.ops.object.material_slot_remove_unused()

        self._project_box_uvs(obj.data)
        self._bake_wear_fast(obj.data)
        obj.data.calc_loop_triangles()

        col_obj = None
        if self.colliders:
            cbm = bmesh.new()
            for col in self.colliders:
                cverts = [cbm.verts.new(Vector(p)) for p in col["pts"]]
                for fidx in col["faces"]:
                    try:
                        cbm.faces.new([cverts[i] for i in fidx])
                    except ValueError:
                        pass
            bmesh.ops.recalc_face_normals(cbm, faces=cbm.faces)
            cmesh = bpy.data.meshes.new(f"{self.name}_c")
            cbm.to_mesh(cmesh)
            cbm.free()
            col_obj = bpy.data.objects.new(f"{self.name}_c", cmesh)
            bpy.context.scene.collection.objects.link(col_obj)

        return obj, col_obj


# ===========================================================================
# CATEGORY 1: Cliff-Embedded Exterior & Terrain-Blending Collars (8 parts)
# ===========================================================================

def _build_cliff_portal_collar_8m(b: MineBuilder) -> None:
    """Hero 8m sculpted rock-cut cliff arch fused with bolted concrete/steel blast bulkhead."""
    # 1. Floor apron + recessed drainage trench + ore rails (Y in [-2.0, +2.0], X in [-4.0, +4.0])
    b.add_grate_deck(-4.0, 4.0, -2.0, 2.0, z_top=0.0, thickness=0.45, trench_w=1.55)
    b.add_ore_rails(-2.0, 2.0, gauge=1.10, z_floor=0.0, ties=True)
    # Deep foundation burial skirt down to -3.2m
    b.add_box((0.0, 0.0, -1.80), (8.2, 4.2, 2.80), mat="mn_concrete_heavy", bucket="chunky")
    # Transverse drainage grate right at portal threshold (Y = -1.65)
    b.add_box((0.0, -1.65, -0.02), (4.4, 0.34, 0.04), mat="mn_grate_floor", bucket="frame")

    # 2. Massive battered brutalist concrete bulkhead flanking the 3.9m wide x 3.7m tall opening
    for sign in (-1.0, 1.0):
        # Tapered concrete cheek piers
        pts = [
            (sign * 2.05, -1.85), (sign * 4.00, -1.55),
            (sign * 4.00, +2.00), (sign * 2.05, +2.00),
        ]
        if sign < 0:
            pts = list(reversed(pts))
        b.add_prism(pts, 0.0, 5.4, mat="mn_concrete_heavy", bucket="chunky")
        # Heavy steel buttress I-beam ribs bolted to the concrete cheeks
        b.add_ibeam((sign * 2.20, -1.86, 0.0), (sign * 2.20, -1.65, 5.3), depth=0.34, flange_w=0.26, up_hint=(1, 0, 0), mat="mn_steel_arch")
        b.add_ibeam((sign * 3.55, -1.62, 0.0), (sign * 3.55, -1.42, 5.1), depth=0.28, flange_w=0.22, up_hint=(1, 0, 0), mat="mn_steel_dark")
        # Rock anchor bearing plates + hex bolts on exterior cheeks
        for z_a in (1.1, 2.5, 3.9, 4.8):
            b.add_box((sign * 2.90, -1.72, z_a), (0.48, 0.08, 0.48), mat="mn_steel_dark", bucket="frame")
            b.add_bolt_row((sign * 2.74, -1.77, z_a - 0.14), (sign * 3.06, -1.77, z_a - 0.14), 2, (0, -1, 0), radius=0.028)
            b.add_bolt_row((sign * 2.74, -1.77, z_a + 0.14), (sign * 3.06, -1.77, z_a + 0.14), 2, (0, -1, 0), radius=0.028)
        # Hydraulic blast-door vertical guide tracks + overhead drive cylinder
        b.add_box((sign * 2.04, -1.25, 2.0), (0.22, 0.34, 4.0), mat="mn_steel_dark", bucket="plate")
        b.add_box((sign * 2.08, -1.45, 1.9), (0.12, 0.08, 3.6), mat="mn_safety_yellow", bucket="frame")
        b.add_hydraulic_ram((sign * 3.20, -1.78, 4.45), (sign * 2.05, -1.78, 4.45), cyl_r=0.11, rod_r=0.06, mat_cyl="mn_hazard_orange")
        # Warning beacon & caged portal floodlight
        b.add_caged_worklight((sign * 2.55, -1.80, 3.55), facing=(0.0, -0.92, -0.38), mat_emissive="mn_emissive_amber", scale=1.35)
        b.add_cyl((sign * 3.70, -1.62, 5.35), (sign * 3.70, -1.62, 5.65), 0.11, 0.09, mat="mn_steel_dark", bucket="frame", segs=12)
        b.add_cyl((sign * 3.70, -1.62, 5.65), (sign * 3.70, -1.62, 5.88), 0.09, 0.08, mat="mn_emissive_red", bucket="raw", segs=12)

    # Massive reinforced steel lintel header & protective rock-fall visor canopy
    b.add_box((0.0, -0.35, 4.55), (8.10, 3.60, 1.35), mat="mn_concrete_heavy", bucket="chunky")
    b.add_box((0.0, -1.85, 4.15), (4.60, 0.75, 0.55), mat="mn_steel_dark", bucket="plate")
    b.add_box((0.0, -2.18, 4.15), (4.50, 0.12, 0.16), mat="mn_safety_yellow", bucket="frame")
    # Angled cantilevered rock-fall canopy brow jutting out over portal entrance
    b.add_box((0.0, -2.45, 5.10), (7.60, 1.55, 0.24), mat="mn_steel_arch", bucket="plate", rot=(0.14, 0.0, 0.0))
    for kx in (-3.2, -1.6, 0.0, 1.6, 3.2):
        b.add_ibeam((kx, -1.75, 4.55), (kx, -3.10, 5.02), depth=0.22, flange_w=0.14, up_hint=(1, 0, 0), mat="mn_steel_dark")

    # 3. Sculpted high-poly cliff rock collar framing the concrete portal on left, right, and towering top!
    b.add_sculpted_rock_slab(-5.4, -3.4, -2.0, 2.2, -2.2, 7.6, nx=14, ny=6, nz=24, disp_front=0.65, seed=101, scale=0.45, mat="mn_cliff_rock", feather_edges=False)
    b.add_sculpted_rock_slab(3.4, 5.4, -2.0, 2.2, -2.2, 7.6, nx=14, ny=6, nz=24, disp_front=0.65, seed=107, scale=0.45, mat="mn_cliff_rock", feather_edges=False)
    b.add_sculpted_rock_slab(-5.5, 5.5, -2.1, 2.3, 5.15, 8.2, nx=32, ny=6, nz=14, disp_front=0.72, seed=113, scale=0.42, mat="mn_cliff_rock", feather_edges=False)

    # 4. Inner tunnel arch ribs & overhead vent duct so portal transitions cleanly into tunnel!
    b.add_curved_ibeam_arch(-0.75, half_w=2.02, leg_h=2.15, arch_r=1.65, mat="mn_steel_arch")
    b.add_curved_ibeam_arch(+1.15, half_w=2.02, leg_h=2.15, arch_r=1.65, mat="mn_steel_arch")
    b.add_sculpted_tunnel_rock_shell(-1.2, 2.05, half_w=2.18, leg_h=2.18, arch_r=1.76, wall_thick=0.58, nu=28, nv=16, seed=119, mat="mn_tunnel_rock")
    b.add_corrugated_duct([(0.85, -1.65, 3.38), (0.85, 2.0, 3.38)], radius=0.24)
    b.add_sagging_cable_bundle((-1.82, -1.6, 2.55), (-1.82, 1.9, 2.55), sag=0.18, strands=3)

    b.add_socket("front_apron", (0.0, -2.0, 0.0), (0.0, -1.0, 0.0), "pad_snap")
    b.add_socket("back_tunnel", (0.0, 2.0, 0.0), (0.0, 1.0, 0.0), "tunnel_snap")
    b.add_collider_box((-3.0, 0.0, 3.5), (2.0, 4.0, 7.0))
    b.add_collider_box((3.0, 0.0, 3.5), (2.0, 4.0, 7.0))
    b.add_collider_box((0.0, 0.0, 5.8), (4.0, 4.0, 3.2))


def _build_cliff_retaining_wall_4m(b: MineBuilder) -> None:
    """Battered brutalist concrete & steel I-beam rock-bolted cliff buttress wall (-4m burial skirt)."""
    # Battered concrete main retaining wall (Z from -4.0 burial skirt up to +3.6)
    pts = [(-2.0, -0.95), (2.0, -0.95), (2.0, 0.85), (-2.0, 0.85)]
    b.add_prism(pts, -4.0, 0.0, mat="mn_concrete_heavy", bucket="chunky")
    # Sloped upper battered concrete face
    b.add_box((0.0, 0.05, 1.80), (4.0, 1.45, 3.60), mat="mn_concrete_heavy", bucket="chunky")
    b.add_box((0.0, -0.78, 0.45), (4.0, 0.35, 0.90), mat="mn_concrete_heavy", bucket="chunky")
    # Top parapet coping & steel handrail lip
    b.add_box((0.0, -0.05, 3.56), (4.04, 1.72, 0.18), mat="mn_steel_dark", bucket="plate")

    # 3 Heavy battered diagonal steel I-beam counterfort buttresses
    for x in (-1.55, 0.0, 1.55):
        b.add_ibeam((x, -1.02, -1.2), (x, -0.64, 3.50), depth=0.34, flange_w=0.22, up_hint=(1, 0, 0), mat="mn_steel_arch")
        b.add_box((x, -0.96, 0.10), (0.38, 0.45, 0.20), mat="mn_steel_dark", bucket="frame")
        b.add_bolt_row((x - 0.12, -1.10, 0.22), (x + 0.12, -1.10, 0.22), 2, (0, 0, 1))

    # Rock anchor tie-back plates & weep-hole drainage pipes
    for x in (-0.78, 0.78):
        for z in (1.35, 2.55):
            b.add_box((x, -0.68, z), (0.42, 0.09, 0.42), mat="mn_steel_dark", bucket="frame")
            b.add_cyl((x, -0.82, z), (x, -0.64, z), 0.055, 0.055, mat="mn_steel_arch", bucket="fine", segs=6)
            b.add_bolt_row((x - 0.14, -0.73, z - 0.14), (x + 0.14, -0.73, z - 0.14), 2, (0, -1, 0))
            b.add_bolt_row((x - 0.14, -0.73, z + 0.14), (x + 0.14, -0.73, z + 0.14), 2, (0, -1, 0))
        # Drainage weep-hole steel pipes jutting out near base
        b.add_cyl((x, -1.12, 0.55), (x, -0.55, 0.62), 0.075, 0.075, mat="mn_corrugated_rust", bucket="frame", segs=12)

    # Embedded sculpted rock backing & top talus blend
    b.add_sculpted_rock_slab(-2.1, 2.1, 0.45, 2.1, -3.5, 3.85, nx=20, ny=5, nz=24, disp_front=0.45, seed=203, scale=0.52, mat="mn_cliff_rock", feather_edges=True)

    b.add_socket("left", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_snap")
    b.add_socket("right", (2.0, 0.0, 0.0), (1.0, 0.0, 0.0), "wall_snap")
    b.add_collider_box((0.0, 0.2, 1.8), (4.0, 2.2, 3.6))


def _build_cliff_vent_exhaust_4m(b: MineBuilder) -> None:
    """Huge rock-embedded circular armored mine exhaust fan louver housing with blades & grille."""
    # Sculpted rock collar surrounding the exhaust tunnel
    b.add_sculpted_rock_slab(-2.45, 2.45, -0.15, 2.35, -0.45, 4.15, nx=22, ny=5, nz=20, disp_front=0.52, seed=307, scale=0.55, mat="mn_cliff_rock", feather_edges=False)

    # Heavy concrete square mounting bulkhead
    b.add_box((0.0, -0.45, 1.85), (3.55, 1.15, 3.55), mat="mn_concrete_heavy", bucket="chunky")
    b.add_box((0.0, -1.02, 1.85), (3.40, 0.14, 3.40), mat="mn_steel_dark", bucket="plate")
    # Perimeter hex bolts on steel collar frame
    b.add_bolt_row((-1.55, -1.10, 0.30), (1.55, -1.10, 0.30), 8, (0, -1, 0), radius=0.025)
    b.add_bolt_row((-1.55, -1.10, 3.40), (1.55, -1.10, 3.40), 8, (0, -1, 0), radius=0.025)

    # Armored circular shroud barrel (28-segment ring built from thickened segments)
    cz = 1.85
    r_out = 1.48
    r_in = 1.28
    segs = 28
    for i in range(segs):
        a0 = (2.0 * math.pi * i) / segs
        a1 = (2.0 * math.pi * (i + 1)) / segs
        am = 0.5 * (a0 + a1)
        chord = 2.0 * r_out * math.sin(math.pi / segs) + 0.02
        px = ((r_out + r_in) * 0.5) * math.cos(am)
        pz = cz + ((r_out + r_in) * 0.5) * math.sin(am)
        b.add_box((px, -1.25, pz), (r_out - r_in, 0.95, chord), mat="mn_steel_arch", bucket="plate", rot=(0.0, am, 0.0))
        if i % 4 == 0:
            # Radial reinforcing gusset fins
            gx = (r_out + 0.12) * math.cos(am)
            gz = cz + (r_out + 0.12) * math.sin(am)
            b.add_box((gx, -1.25, gz), (0.26, 0.72, 0.06), mat="mn_steel_dark", bucket="frame", rot=(0.0, am, 0.0))

    # Central dark exhaust plenum & axial fan hub + 8 pitched turbine blades!
    b.add_cyl((0.0, -0.95, cz), (0.0, -0.30, cz), 1.26, 1.26, mat="mn_steel_dark", bucket="plate", segs=24)
    b.add_cyl((0.0, -1.38, cz), (0.0, -0.82, cz), 0.34, 0.38, mat="mn_safety_yellow", bucket="plate", segs=18)
    b.add_cyl((0.0, -1.46, cz), (0.0, -1.36, cz), 0.16, 0.28, mat="mn_steel_dark", bucket="frame", segs=16)
    for k in range(8):
        ang = (2.0 * math.pi * k) / 8.0
        bx = 0.76 * math.cos(ang)
        bz = cz + 0.76 * math.sin(ang)
        b.add_box((bx, -1.12, bz), (0.92, 0.04, 0.28), mat="mn_steel_arch", bucket="frame", rot=(0.42, ang, 0.0))

    # Heavy angled storm louvers + safety wire mesh crossbars at front face
    for z_off in np.linspace(-1.05, 1.05, 9):
        hw = math.sqrt(max(0.05, 1.25 * 1.25 - float(z_off) ** 2))
        b.add_box((0.0, -1.62, cz + float(z_off)), (hw * 1.94, 0.16, 0.035), mat="mn_steel_dark", bucket="frame", rot=(0.45, 0.0, 0.0))
    for x_off in (-0.65, 0.0, 0.65):
        hh = math.sqrt(max(0.05, 1.25 * 1.25 - x_off * x_off))
        b.add_cyl((x_off, -1.70, cz - hh), (x_off, -1.70, cz + hh), 0.022, 0.022, mat="mn_safety_yellow", bucket="fine", segs=8)

    # Top warning beacon + side electrical starter box & armored conduit
    b.add_box((1.55, -1.18, 0.85), (0.42, 0.28, 0.62), mat="mn_hazard_orange", bucket="frame")
    b.add_caged_worklight((0.0, -1.25, 3.62), facing=(0.0, -0.8, 0.6), mat_emissive="mn_emissive_amber", scale=1.15)
    b.add_collider_box((0.0, 0.0, 1.85), (4.0, 3.0, 3.7))


def _build_cantilever_pad_12m(b: MineBuilder) -> None:
    """Dramatic cliff-anchored cantilevered sci-fi starport landing pad (12m x 12m, ZERO 'H'!)."""
    # 1. Chamfered octagonal steel & concrete perimeter deck frame (deck top at Z = 0.0!)
    # Back edge at Y = +6.0 bolts straight into cliff/portal; front cantilevers out to Y = -6.0!
    c = 2.10
    oct_outer = [
        (-6.0 + c, -6.0), (6.0 - c, -6.0), (6.0, -6.0 + c), (6.0, 6.0),
        (-6.0, 6.0), (-6.0, -6.0 + c),
    ]
    b.add_prism(oct_outer, -0.62, -0.06, mat="mn_concrete_heavy", bucket="chunky")

    # Main sci-fi textured landing pad top surface (uses make_scifi_pad_material!)
    oct_deck = [
        (-5.75 + c, -5.75), (5.75 - c, -5.75), (5.75, -5.75 + c), (5.75, 5.85),
        (-5.75, 5.85), (-5.75, -5.75 + c),
    ]
    b.add_prism(oct_deck, -0.06, 0.0, mat="mn_pad_surface", bucket="chunky")

    # 2. Sci-Fi Octagonal Landing Reticle + Recessed Exhaust Grate (ZERO HELICOPTER 'H'!)
    # Flush octagonal safety-yellow & cyan guidance ring at radius ~3.55 m
    for k in range(8):
        a0 = (2.0 * math.pi * k) / 8.0 + math.pi / 8.0
        a1 = (2.0 * math.pi * (k + 1)) / 8.0 + math.pi / 8.0
        p0 = (3.55 * math.cos(a0), 3.55 * math.sin(a0) - 0.2, 0.008)
        p1 = (3.55 * math.cos(a1), 3.55 * math.sin(a1) - 0.2, 0.008)
        b.add_strut(p0, p1, w=0.18, h=0.016, mat="mn_safety_yellow", bucket="raw")
        # Glowing cyan corner alignment chevrons
        m0 = (3.95 * math.cos(a0), 3.95 * math.sin(a0) - 0.2, 0.012)
        m1 = (3.95 * math.cos(a0 + 0.16), 3.95 * math.sin(a0 + 0.16) - 0.2, 0.012)
        b.add_strut(m0, m1, w=0.10, h=0.020, mat="mn_emissive_cyan", bucket="raw")

    # Recessed central starship thruster exhaust grate (circular steel louver pit)
    b.add_cyl((0.0, -0.2, -0.08), (0.0, -0.2, 0.006), 1.75, 1.82, mat="mn_steel_dark", bucket="frame", segs=24)
    b.add_cyl((0.0, -0.2, -0.10), (0.0, -0.2, -0.01), 1.56, 1.56, mat="mn_grate_floor", bucket="frame", segs=24)
    for gx in np.linspace(-1.30, 1.30, 9):
        hl = math.sqrt(max(0.05, 1.52 * 1.52 - float(gx) ** 2))
        b.add_box((float(gx), -0.2, -0.005), (0.05, hl * 1.92, 0.025), mat="mn_steel_dark", bucket="fine")
    # Glowing perimeter edge guidance strips (amber & cyan)
    for x0, y0, x1, y1 in [
        (-3.6, -5.82, 3.6, -5.82), (-5.82, -3.6, -5.82, 4.8), (5.82, -3.6, 5.82, 4.8),
    ]:
        b.add_strut((x0, y0, 0.02), (x1, y1, 0.02), w=0.09, h=0.03, mat="mn_emissive_amber", bucket="raw")

    # Flush 3D stencil pad number "PAD 01" facing the approach (-Y) — ZERO 'H'!
    b.add_stencil_text("PAD 01", (0.0, -4.65, 0.002), pixel_size=0.14, thickness=0.012, mat="mn_safety_yellow", rot_z=0.0)

    # 3. Heavy perimeter steel curb, tie-down bollards, corner beacons & side blast rails
    # (Leave center back edge X in [-2.6, +2.6] at Y = +6.0 100% OPEN so player walks straight into portal!)
    for sx in (-5.75, 5.75):
        b.add_handrail([(sx, -3.7, 0.0), (sx, 5.6, 0.0)], height=0.95, kickplate=True, mat_rail="mn_safety_yellow")
        for by in (-3.2, 0.0, 3.2):
            b.add_cyl((sx * 0.94, by, 0.0), (sx * 0.94, by, 0.34), 0.12, 0.10, mat="mn_steel_dark", bucket="frame", segs=12)
            b.add_cyl((sx * 0.94, by, 0.32), (sx * 0.94, by, 0.38), 0.15, 0.15, mat="mn_safety_yellow", bucket="fine", segs=12)
    # Corner perimeter approach beacons
    for bx, by in [(-3.85, -5.85), (3.85, -5.85), (-5.85, -3.85), (5.85, -3.85)]:
        b.add_cyl((bx, by, 0.0), (bx, by, 0.48), 0.11, 0.09, mat="mn_steel_dark", bucket="frame", segs=12)
        b.add_cyl((bx, by, 0.48), (bx, by, 0.66), 0.09, 0.07, mat="mn_emissive_amber", bucket="raw", segs=12)

    # 4. Dramatic Deep Cantilevered Steel Space-Frame Trusses & Rock-Anchor Struts (Z = -0.6 down to -5.8!)
    # Longitudinal heavy box girders under deck
    for gx in (-4.4, -2.0, 2.0, 4.4):
        b.add_ibeam((gx, -5.4, -0.88), (gx, 6.2, -0.88), depth=0.56, flange_w=0.34, up_hint=(1, 0, 0), mat="mn_steel_arch")
        # Deep diagonal cantilever knee braces transferring load straight back into cliff face at Y = +6.2, Z = -5.6!
        b.add_ibeam((gx, -4.6, -1.05), (gx, 6.1, -5.65), depth=0.44, flange_w=0.30, up_hint=(1, 0, 0), mat="mn_steel_dark")
        # Secondary diagonal & vertical truss web struts
        b.add_ibeam((gx, -0.6, -1.05), (gx, 6.1, -3.75), depth=0.32, flange_w=0.22, up_hint=(1, 0, 0), mat="mn_steel_arch")
        b.add_strut((gx, -1.5, -1.0), (gx, -1.5, -2.35), w=0.22, h=0.22, mat="mn_steel_dark")
        b.add_strut((gx, 2.2, -1.0), (gx, 2.2, -3.95), w=0.24, h=0.24, mat="mn_steel_dark")
        # Heavy concrete/steel cliff anchor shoe at Y = +6.2
        b.add_box((gx, 6.15, -5.65), (0.85, 0.85, 0.95), mat="mn_concrete_heavy", bucket="chunky")
        b.add_box((gx, 6.15, -3.75), (0.75, 0.75, 0.80), mat="mn_concrete_heavy", bucket="chunky")

    # Transverse X-bracing girders tying the 4 cantilever ribs into a rigid space-frame
    for gy, gz in [(-4.4, -1.0), (-1.4, -2.25), (2.2, -3.85), (5.6, -5.45)]:
        b.add_ibeam((-4.4, gy, gz), (4.4, gy, gz), depth=0.32, flange_w=0.22, up_hint=(0, 1, 0), mat="mn_steel_dark")
    # Diagonal sway X-braces between inner ribs
    b.add_strut((-4.4, -1.4, -2.25), (-2.0, 2.2, -3.85), w=0.14, h=0.14, mat="mn_steel_arch")
    b.add_strut((-2.0, -1.4, -2.25), (-4.4, 2.2, -3.85), w=0.14, h=0.14, mat="mn_steel_arch")
    b.add_strut((4.4, -1.4, -2.25), (2.0, 2.2, -3.85), w=0.14, h=0.14, mat="mn_steel_arch")
    b.add_strut((2.0, -1.4, -2.25), (4.4, 2.2, -3.85), w=0.14, h=0.14, mat="mn_steel_arch")

    b.add_socket("cliff_anchor", (0.0, 6.0, 0.0), (0.0, 1.0, 0.0), "pad_snap")
    b.add_collider_box((0.0, 0.0, -0.35), (12.0, 12.0, 0.7))


def _build_cliff_ore_hopper_8m(b: MineBuilder) -> None:
    """Heavy steel ore dump chute & hopper jutting out of a cliff rock face over a loading bay."""
    # Back sculpted rock cliff anchor wall
    b.add_sculpted_rock_slab(-4.2, 4.2, 1.0, 3.0, -2.5, 7.6, nx=26, ny=5, nz=24, disp_front=0.55, seed=409, scale=0.45, mat="mn_cliff_rock", feather_edges=False)

    # Concrete loading bay apron & bumper curbs below hopper
    b.add_box((0.0, -0.8, -0.25), (8.0, 5.2, 0.50), mat="mn_concrete_heavy", bucket="chunky")
    for sx in (-2.9, 2.9):
        b.add_box((sx, -1.0, 0.25), (0.55, 4.2, 0.50), mat="mn_concrete_heavy", bucket="chunky")

    # 4 heavy vertical & braced steel support bent legs holding the hopper up at Z = 3.2..6.8
    for sx in (-2.65, 2.65):
        for sy in (-2.35, 0.65):
            b.add_ibeam((sx, sy, 0.0), (sx, sy, 6.4), depth=0.34, flange_w=0.26, up_hint=(0, 1, 0), mat="mn_steel_arch")
            b.add_box((sx, sy, 0.08), (0.56, 0.56, 0.16), mat="mn_steel_dark", bucket="frame")
        # Side X-bracing
        b.add_strut((sx, -2.35, 0.4), (sx, 0.65, 3.4), w=0.16, h=0.16, mat="mn_steel_dark")
        b.add_strut((sx, 0.65, 0.4), (sx, -2.35, 3.4), w=0.16, h=0.16, mat="mn_steel_dark")
        # Upper girder beam
        b.add_ibeam((sx, -2.6, 4.6), (sx, 1.4, 4.6), depth=0.38, flange_w=0.26, up_hint=(1, 0, 0), mat="mn_steel_dark")

    # Main tapered steel ore hopper bin (wide top Z=6.4, narrow discharge throat Z=3.1)
    # Built as ribbed upper box + tapered 4-wall pyramidal chute
    b.add_box((0.0, -0.85, 5.65), (5.0, 3.1, 1.55), mat="mn_corrugated_rust", bucket="plate")
    for rx in (-2.2, -1.1, 0.0, 1.1, 2.2):
        b.add_box((rx, -2.44, 5.65), (0.14, 0.16, 1.60), mat="mn_steel_dark", bucket="frame")
    b.add_box((0.0, -2.46, 6.38), (5.2, 0.22, 0.18), mat="mn_safety_yellow", bucket="frame")
    # Tapered lower hopper funnel (multi-tier stepped beveled steel frustum)
    for step_i, (w_s, d_s, z_s, h_s) in enumerate([
        (4.6, 2.8, 4.60, 0.60), (3.8, 2.3, 4.05, 0.55), (2.9, 1.8, 3.55, 0.50), (2.1, 1.35, 3.10, 0.45),
    ]):
        b.add_box((0.0, -0.85, z_s), (w_s, d_s, h_s), mat="mn_steel_arch" if step_i % 2 == 0 else "mn_corrugated_rust", bucket="plate")

    # Hydraulic clam-shell discharge gate + twin rams + angled loading chute lip
    b.add_box((0.0, -1.10, 2.62), (1.85, 1.25, 0.55), mat="mn_steel_dark", bucket="plate", rot=(0.28, 0.0, 0.0))
    for sx in (-1.15, 1.15):
        b.add_hydraulic_ram((sx, -1.65, 3.85), (sx, -1.35, 2.55), cyl_r=0.075, rod_r=0.042, mat_cyl="mn_safety_yellow")

    # Heavy rock-bolted cliff inlet chute feeding the top of the hopper from the mountainside
    b.add_box((0.0, 0.95, 6.25), (3.4, 1.8, 1.4), mat="mn_steel_dark", bucket="plate", rot=(-0.22, 0.0, 0.0))

    # Sculpted heap of raw mineral ore boulders piled inside hopper top + spilled talus at base
    rng = np.random.default_rng(419)
    for k in range(18):
        ox = float(rng.uniform(-1.85, 1.85))
        oy = float(rng.uniform(-1.65, 0.10))
        oz = 6.38 + float(rng.uniform(0.05, 0.55)) * (1.0 - abs(ox) / 2.6)
        r = float(rng.uniform(0.24, 0.48))
        b.add_rock_boulder((ox, oy, oz), (r, r * 0.85, r * 0.72), seed=430 + k, mat="mn_ore_rock", subdiv=2)

    # Maintenance catwalk + warning light
    b.add_box((0.0, -2.95, 4.70), (5.6, 0.95, 0.10), mat="mn_grate_floor", bucket="frame")
    b.add_handrail([(-2.75, -3.38, 4.75), (2.75, -3.38, 4.75)], height=1.02)
    b.add_caged_worklight((0.0, -2.55, 3.45), facing=(0.0, -0.4, -0.9), mat_emissive="mn_emissive_amber", scale=1.2)
    b.add_collider_box((0.0, -0.5, 3.6), (7.6, 4.8, 7.2))


def _build_conveyor_trestle_8m(b: MineBuilder) -> None:
    """Covered 8m industrial ore conveyor belt truss with rollers, rock chunks & side catwalk."""
    # Length 8.0m along X in [-4.0, +4.0], deck baseline at Z = 0.0
    # 1. Twin Warren steel lattice side trusses (Y = -0.85 and Y = +0.85, Z = 0.0..1.45)
    for sy in (-0.85, 0.85):
        b.add_ibeam((-4.0, sy, 0.08), (4.0, sy, 0.08), depth=0.18, flange_w=0.14, up_hint=(0, 0, 1), mat="mn_steel_arch")
        b.add_ibeam((-4.0, sy, 1.42), (4.0, sy, 1.42), depth=0.14, flange_w=0.12, up_hint=(0, 0, 1), mat="mn_steel_arch")
        xs = np.linspace(-4.0, 4.0, 9)
        for i in range(len(xs)):
            x = float(xs[i])
            b.add_strut((x, sy, 0.08), (x, sy, 1.42), w=0.09, h=0.09, mat="mn_steel_dark")
            if i < len(xs) - 1:
                xn = float(xs[i + 1])
                if i % 2 == 0:
                    b.add_strut((x, sy, 0.08), (xn, sy, 1.42), w=0.075, h=0.075, mat="mn_steel_dark")
                else:
                    b.add_strut((x, sy, 1.42), (xn, sy, 0.08), w=0.075, h=0.075, mat="mn_steel_dark")
    # Transverse floor cross-beams
    for x in np.linspace(-3.8, 3.8, 9):
        b.add_ibeam((float(x), -1.65, 0.05), (float(x), 0.95, 0.05), depth=0.14, flange_w=0.10, up_hint=(0, 0, 1), mat="mn_steel_dark")

    # 2. Troughed rubber conveyor belt + steel idler rollers + ore rock chunks riding along belt!
    b.add_box((0.0, 0.0, 0.72), (8.0, 1.05, 0.055), mat="mn_cable_black", bucket="plate")
    for sy, tilt in ((-0.52, -0.35), (0.52, 0.35)):
        b.add_box((0.0, sy, 0.80), (8.0, 0.28, 0.05), mat="mn_cable_black", bucket="plate", rot=(tilt, 0.0, 0.0))
    for x in np.linspace(-3.75, 3.75, 16):
        b.add_cyl((float(x), -0.62, 0.64), (float(x), 0.62, 0.64), 0.055, 0.055, mat="mn_safety_yellow", bucket="fine", segs=10)
    # Sculpted ore chunks riding on the belt
    rng = np.random.default_rng(509)
    for k in range(22):
        ox = float(rng.uniform(-3.65, 3.65))
        oy = float(rng.uniform(-0.32, 0.32))
        r = float(rng.uniform(0.11, 0.24))
        b.add_rock_boulder((ox, oy, 0.78 + r * 0.55), (r * 1.15, r, r * 0.75), seed=520 + k, mat="mn_ore_rock", subdiv=2)

    # 3. Corrugated curved steel rain-hood (semi-open on catwalk side so belt & ore are visible!)
    for i in range(11):
        a0 = -0.35 + (math.pi * 0.78) * (i / 11.0)
        a1 = -0.35 + (math.pi * 0.78) * ((i + 1) / 11.0)
        am = 0.5 * (a0 + a1)
        r_h = 0.96
        py = r_h * math.cos(am)
        pz = 1.08 + r_h * math.sin(am)
        b.add_box((0.0, py, pz), (7.96, 0.045, 0.26), mat="mn_corrugated_rust", bucket="plate", rot=(am, 0.0, 0.0))
    # Hood rib hoops
    for x in (-3.8, -1.9, 0.0, 1.9, 3.8):
        for s in range(10):
            a0 = -0.35 + (math.pi * 0.78) * (s / 10.0)
            a1 = -0.35 + (math.pi * 0.78) * ((s + 1) / 10.0)
            b.add_strut(
                (x, 0.99 * math.cos(a0), 1.08 + 0.99 * math.sin(a0)),
                (x, 0.99 * math.cos(a1), 1.08 + 0.99 * math.sin(a1)),
                w=0.06, h=0.06, mat="mn_steel_dark",
            )

    # 4. Grated maintenance side catwalk on -Y side with handrail + underside power cable
    b.add_box((0.0, -1.32, 0.14), (8.0, 0.82, 0.06), mat="mn_grate_floor", bucket="frame")
    b.add_handrail([(-3.95, -1.70, 0.16), (3.95, -1.70, 0.16)], height=1.04)
    b.add_sagging_cable_bundle((-3.9, 0.94, 0.45), (3.9, 0.94, 0.45), sag=0.16, strands=2)

    # Twin steel support pier legs descending to -2.8m for cliff/terrain mounting
    for sx in (-3.2, 3.2):
        for sy in (-0.85, 0.85):
            b.add_ibeam((sx, sy, -2.8), (sx, sy, 0.05), depth=0.22, flange_w=0.16, up_hint=(1, 0, 0), mat="mn_steel_dark")
        b.add_strut((sx, -0.85, -2.4), (sx, 0.85, -0.1), w=0.10, h=0.10, mat="mn_steel_arch")
        b.add_strut((sx, 0.85, -2.4), (sx, -0.85, -0.1), w=0.10, h=0.10, mat="mn_steel_arch")

    b.add_socket("inlet", (-4.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "conveyor_snap")
    b.add_socket("outlet", (4.0, 0.0, 0.0), (1.0, 0.0, 0.0), "conveyor_snap")
    b.add_collider_box((0.0, -0.2, 1.0), (8.0, 3.2, 2.2))


def _build_cliff_winch_crane(b: MineBuilder) -> None:
    """Cliffside heavy hoist crane / jib gantry for hauling ore crates up from chasm."""
    # Heavy bolted concrete & steel plinth base
    b.add_box((0.0, 0.0, -0.40), (3.2, 3.2, 0.80), mat="mn_concrete_heavy", bucket="chunky")
    b.add_box((0.0, 0.0, 0.08), (2.6, 2.6, 0.18), mat="mn_steel_dark", bucket="plate")
    b.add_bolt_row((-1.1, -1.1, 0.18), (1.1, -1.1, 0.18), 5, (0, 0, 1), radius=0.03)
    b.add_bolt_row((-1.1, 1.1, 0.18), (1.1, 1.1, 0.18), 5, (0, 0, 1), radius=0.03)

    # Cylindrical slew turret & armored winch machinery house
    b.add_cyl((0.0, 0.0, 0.16), (0.0, 0.0, 1.25), 0.92, 0.84, mat="mn_steel_arch", bucket="plate", segs=24)
    b.add_cyl((0.0, 0.0, 1.22), (0.0, 0.0, 1.42), 0.98, 0.98, mat="mn_steel_dark", bucket="frame", segs=24)
    # Rotating upper carriage & counterweight housing (+Y back)
    b.add_box((0.0, 0.45, 2.15), (1.95, 2.35, 1.42), mat="mn_safety_yellow", bucket="plate")
    b.add_box((0.0, 1.65, 2.10), (2.05, 0.65, 1.25), mat="mn_steel_dark", bucket="chunky")  # counterweight block
    # Side operator cab with angled glass window
    b.add_box((-1.25, -0.15, 2.25), (0.88, 1.35, 1.48), mat="mn_steel_arch", bucket="plate")
    b.add_box((-1.25, -0.84, 2.35), (0.72, 0.06, 0.88), mat="mn_glass_control", bucket="raw")
    # Ribbed motorized winch drum on top deck
    b.add_cyl((-0.55, 0.35, 3.18), (0.55, 0.35, 3.18), 0.36, 0.36, mat="mn_cable_black", bucket="frame", segs=20)
    for sx in (-0.58, 0.58):
        b.add_cyl((sx, 0.35, 3.18), (sx + (0.06 if sx > 0 else -0.06), 0.35, 3.18), 0.48, 0.48, mat="mn_steel_dark", bucket="frame", segs=20)

    # Angled heavy box-girder & lattice jib boom reaching out toward -Y (over cliff edge!)
    boom_base = Vector((0.0, -0.45, 2.65))
    boom_tip = Vector((0.0, -5.25, 6.15))
    for sx in (-0.34, 0.34):
        b.add_ibeam((sx, boom_base.y, boom_base.z), (sx, boom_tip.y, boom_tip.z), depth=0.38, flange_w=0.20, up_hint=(1, 0, 0), mat="mn_safety_yellow")
    # Cross lacing along jib boom
    for i in range(7):
        t0, t1 = i / 7.0, (i + 1) / 7.0
        p0 = boom_base.lerp(boom_tip, t0)
        p1 = boom_base.lerp(boom_tip, t1)
        b.add_strut((-0.34, p0.y, p0.z), (0.34, p0.y, p0.z), w=0.09, h=0.09, mat="mn_steel_dark")
        b.add_strut((-0.34, p0.y, p0.z), (0.34, p1.y, p1.z), w=0.07, h=0.07, mat="mn_steel_dark")

    # Twin massive hydraulic luffing rams under the boom
    for sx in (-0.42, 0.42):
        b.add_hydraulic_ram((sx, -0.78, 1.55), (sx, -2.45, 3.82), cyl_r=0.11, rod_r=0.062, mat_cyl="mn_hazard_orange")

    # Boom-tip pulley sheave + suspended braided hoist cables + heavy forged crane hook block
    b.add_cyl((-0.24, boom_tip.y, boom_tip.z), (0.24, boom_tip.y, boom_tip.z), 0.30, 0.30, mat="mn_steel_dark", bucket="frame", segs=16)
    b.add_cyl((0.0, 0.35, 3.52), (0.0, boom_tip.y, boom_tip.z + 0.25), 0.024, 0.024, mat="mn_cable_black", bucket="cable", segs=8)
    for sx in (-0.09, 0.09):
        b.add_cyl((sx, boom_tip.y, boom_tip.z), (sx, boom_tip.y, 2.35), 0.022, 0.022, mat="mn_cable_black", bucket="cable", segs=8)
    # Hook block & forged hook
    b.add_box((0.0, boom_tip.y, 2.18), (0.42, 0.26, 0.48), mat="mn_safety_yellow", bucket="plate")
    b.add_cyl((0.0, boom_tip.y, 1.94), (0.0, boom_tip.y, 1.68), 0.055, 0.045, mat="mn_steel_dark", bucket="frame", segs=10)
    b.add_cyl((0.0, boom_tip.y, 1.68), (0.16, boom_tip.y, 1.52), 0.045, 0.038, mat="mn_steel_dark", bucket="frame", segs=10)
    b.add_cyl((0.16, boom_tip.y, 1.52), (0.02, boom_tip.y, 1.38), 0.038, 0.025, mat="mn_steel_dark", bucket="frame", segs=10)

    # Roof strobe beacon + boom tip floodlight
    b.add_cyl((0.65, 1.2, 2.86), (0.65, 1.2, 3.12), 0.09, 0.07, mat="mn_emissive_amber", bucket="raw", segs=12)
    b.add_caged_worklight((0.0, boom_tip.y + 0.35, boom_tip.z - 0.28), facing=(0.0, -0.25, -0.95), mat_emissive="mn_emissive_warm", scale=1.2)
    b.add_collider_box((0.0, 0.2, 1.6), (3.0, 3.2, 3.2))


def _build_rock_outcrop_skirt_8m(b: MineBuilder) -> None:
    """High-poly multi-octave sculpted fractured cliff rock face module (8m W x 5m D x 12m H)."""
    # Main towering fractured cliff rock wall (-4m burial skirt up to +8m crown)
    b.add_sculpted_rock_slab(
        -4.2, 4.2, -1.6, 3.4, -4.0, 8.0,
        nx=36, ny=8, nz=38,
        disp_front=1.18, disp_back=0.45, disp_side=0.52,
        seed=701, scale=0.34, mat="mn_cliff_rock", feather_edges=False,
    )
    # Overhanging secondary basalt/sandstone rock ledge & stepped cliff ribs
    b.add_sculpted_rock_slab(
        -3.4, 3.1, -2.5, 0.2, 2.2, 6.4,
        nx=22, ny=5, nz=16,
        disp_front=0.72, disp_back=0.25, disp_side=0.35,
        seed=733, scale=0.48, mat="mn_cliff_rock", feather_edges=False,
    )
    # Ground-blending talus boulders nestled along the cliff toe
    for idx, (bx, by, bz, rx, ry, rz) in enumerate([
        (-2.8, -2.3, -0.2, 1.25, 0.95, 0.85),
        (0.4,  -2.5, -0.3, 1.55, 1.15, 0.95),
        (3.1,  -2.1, -0.1, 1.10, 0.90, 0.78),
        (-1.4, -2.6, -1.1, 1.35, 1.05, 0.88),
        (2.1,  -2.4, -1.3, 1.45, 1.00, 0.92),
    ]):
        b.add_rock_boulder((bx, by, bz), (rx, ry, rz), seed=760 + idx * 13, mat="mn_cliff_rock", subdiv=3, amp=0.32)

    b.add_socket("left", (-4.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "cliff_snap")
    b.add_socket("right", (4.0, 0.0, 0.0), (1.0, 0.0, 0.0), "cliff_snap")
    b.add_collider_box((0.0, 0.8, 2.0), (8.0, 4.6, 10.0))


# ===========================================================================
# CATEGORY 2: Navigable Modular Subterranean Tunnels (7 parts)
# ===========================================================================

def _add_tunnel_lagging(b: MineBuilder, y0: float, y1: float, half_w: float = 2.13, leg_h: float = 2.15, arch_r: float = 1.72, skip_right: bool = False) -> None:
    """Adds weathered timber/steel shoring lagging planks tucked behind the steel arch ribs."""
    L = abs(y1 - y0)
    ym = (y0 + y1) * 0.5
    # Side wall lagging planks (staggered slightly for authentic mine shoring)
    for sign in (-1.0, 1.0):
        if skip_right and sign > 0:
            continue
        for zi, z in enumerate((0.48, 0.92, 1.38, 1.84)):
            mat = "mn_lagging_wood" if zi != 2 else "mn_corrugated_rust"
            b.add_box((sign * (half_w + 0.02), ym, z), (0.055, L - 0.08, 0.22), mat=mat, bucket="frame")
    # Upper shoulder/vault shoring planks
    for ang_deg in (28, 52, 76, 104, 128, 152):
        if skip_right and ang_deg < 60:
            continue
        ang = math.radians(ang_deg)
        px = (half_w + 0.02) * math.cos(ang)
        pz = leg_h + (arch_r + 0.02) * math.sin(ang)
        b.add_box((px, ym, pz), (0.055, L - 0.12, 0.24), mat="mn_lagging_wood", bucket="frame", rot=(0.0, ang, 0.0))


def _build_tunnel_straight_4m(b: MineBuilder) -> None:
    """Sculpted jagged rock-cut 4m tunnel with curved steel I-beam arches, vent duct, cables & rails."""
    # 1. Grated walkway deck + twin steel ore-cart rails (Y in [-2.0, +2.0], Z_top = 0.0)
    b.add_grate_deck(-2.25, 2.25, -2.0, 2.0, z_top=0.0, thickness=0.35, trench_w=1.45)
    b.add_ore_rails(-2.0, 2.0, gauge=1.10, z_floor=0.0, ties=True)

    # 2. High-poly sculpted rock-cut tunnel vault (thick watertight shell, zero light leaks!)
    b.add_sculpted_tunnel_rock_shell(-2.04, 2.04, half_w=2.16, leg_h=2.18, arch_r=1.76, wall_thick=0.68, nu=36, nv=24, disp_in=0.15, disp_out=0.38, seed=1011, mat="mn_tunnel_rock")

    # 3. Two heavy curved bolted steel I-beam arch ribs + timber/steel shoring lagging
    b.add_curved_ibeam_arch(-1.0, half_w=2.02, leg_h=2.15, arch_r=1.65, mat="mn_steel_arch")
    b.add_curved_ibeam_arch(+1.0, half_w=2.02, leg_h=2.15, arch_r=1.65, mat="mn_steel_arch")
    # Longitudinal steel purlin struts tying the two ribs together
    for ang_deg in (35, 90, 145):
        ang = math.radians(ang_deg)
        px = 1.98 * math.cos(ang)
        pz = 2.15 + 1.61 * math.sin(ang)
        b.add_strut((px, -2.0, pz), (px, 2.0, pz), w=0.075, h=0.075, mat="mn_steel_dark")
    _add_tunnel_lagging(b, -1.96, 1.96)

    # 4. Overhead corrugated metal ventilation duct + hanger straps (tucked upper right: X=+0.86, Z=3.36)
    b.add_corrugated_duct([(0.86, -2.0, 3.36), (0.86, 2.0, 3.36)], radius=0.23)
    for hy in (-1.0, 1.0):
        b.add_cyl((0.86, hy, 3.58), (0.86, hy, 3.76), 0.018, 0.018, mat="mn_steel_dark", bucket="fine", segs=6)

    # 5. Sagging 3-strand Bezier power cable & compressed-air hose bundle along upper left wall
    b.add_sagging_cable_bundle((-1.82, -2.0, 2.48), (-1.82, -1.0, 2.48), sag=0.14, strands=3, radius=0.022)
    b.add_sagging_cable_bundle((-1.82, -1.0, 2.48), (-1.82, +1.0, 2.48), sag=0.22, strands=3, radius=0.022)
    b.add_sagging_cable_bundle((-1.82, +1.0, 2.48), (-1.82, +2.0, 2.48), sag=0.14, strands=3, radius=0.022)
    # High-pressure yellow utility pipe along lower left wall
    b.add_cyl((-1.86, -2.0, 0.42), (-1.86, 2.0, 0.42), 0.055, 0.055, mat="mn_safety_yellow", bucket="frame", segs=12)

    # 6. Caged amber industrial work-light hanging from upper left shoulder + wall safety beacon
    b.add_caged_worklight((-1.25, 0.0, 3.34), facing=(0.45, 0.0, -0.89), mat_emissive="mn_emissive_amber", scale=1.05)

    b.add_socket("south", (0.0, -2.0, 0.0), (0.0, -1.0, 0.0), "tunnel_snap")
    b.add_socket("north", (0.0, 2.0, 0.0), (0.0, 1.0, 0.0), "tunnel_snap")
    b.add_collider_box((0.0, 0.0, -0.18), (4.4, 4.0, 0.36))
    b.add_collider_box((-2.25, 0.0, 1.9), (0.5, 4.0, 3.8))
    b.add_collider_box((2.25, 0.0, 1.9), (0.5, 4.0, 3.8))


def _build_tunnel_corner_L_4m(b: MineBuilder) -> None:
    """Navigable 90-degree rock-cut steel-ribbed tunnel elbow (connects -Y to +X)."""
    # Solid grated concrete floor slab across 4.5m x 4.5m chamber
    b.add_box((0.0, 0.0, -0.18), (4.5, 4.5, 0.36), mat="mn_concrete_heavy", bucket="chunky")
    b.add_box((0.0, 0.0, -0.01), (3.8, 3.8, 0.03), mat="mn_grate_floor", bucket="frame")

    # Curved 90-degree ore-cart rail track sweeping cleanly from (0, -2) to (+2, 0)
    # Center of curvature at (+2.0, -2.0), nominal track radius R = 2.0m
    n_seg = 12
    for i in range(n_seg):
        a0 = math.pi - (math.pi * 0.5) * (i / n_seg)
        a1 = math.pi - (math.pi * 0.5) * ((i + 1) / n_seg)
        am = 0.5 * (a0 + a1)
        # Tie
        tx = 2.0 + 2.0 * math.cos(am)
        ty = -2.0 + 2.0 * math.sin(am)
        b.add_box((tx, ty, 0.012), (1.52, 0.13, 0.024), mat="mn_lagging_wood", bucket="frame", rot=(0.0, 0.0, am))
        for r_off in (-0.55, 0.55):
            R = 2.0 + r_off
            p0 = (2.0 + R * math.cos(a0), -2.0 + R * math.sin(a0), 0.036)
            p1 = (2.0 + R * math.cos(a1), -2.0 + R * math.sin(a1), 0.036)
            b.add_strut(p0, p1, w=0.055, h=0.048, mat="mn_steel_dark")

    # Watertight high-poly sculpted rock walls sealing outer -X wall, outer +Y wall, inner corner pier & ceiling vault!
    b.add_sculpted_rock_slab(-2.85, -2.05, -2.2, 2.85, -0.35, 4.45, nx=8, ny=22, nz=20, disp_front=0.22, disp_back=0.35, seed=1103, scale=0.65, mat="mn_tunnel_rock", feather_edges=False)
    b.add_sculpted_rock_slab(-2.6, 2.4, 2.02, 2.85, -0.35, 4.45, nx=22, ny=8, nz=20, disp_front=0.26, disp_back=0.35, seed=1117, scale=0.65, mat="mn_tunnel_rock", feather_edges=False)
    # Sculpted vaulted cave ceiling cap covering the whole 4.8x4.8 chamber
    b.add_sculpted_rock_slab(-2.6, 2.6, -2.4, 2.6, 3.72, 4.55, nx=20, ny=20, nz=5, disp_front=0.18, disp_back=0.32, seed=1129, scale=0.62, mat="mn_tunnel_rock", feather_edges=False)
    # Sculpted inner corner rock pier at (+2, -2) corner
    b.add_rock_boulder((2.22, -2.22, 1.65), (0.65, 0.65, 2.10), seed=1141, mat="mn_tunnel_rock", subdiv=3, amp=0.22)

    # 3 Mitered curved steel I-beam arch ribs: entrance (-Y), diagonal 45-deg miter, exit (+X)
    b.add_curved_ibeam_arch(-1.65, half_w=2.02, leg_h=2.15, arch_r=1.65, mat="mn_steel_arch")
    b.add_curved_ibeam_arch(0.0, half_w=2.35, leg_h=2.15, arch_r=1.65, mat="mn_steel_arch", rot_z=-math.pi * 0.25)
    b.add_curved_ibeam_arch(0.0, half_w=2.02, leg_h=2.15, arch_r=1.65, mat="mn_steel_arch", rot_z=-math.pi * 0.5, origin_xy=(1.65, 0.0))

    # Curved 90-deg overhead corrugated vent duct elbow
    duct_pts = [
        (0.86, -2.0, 3.36), (0.86, -0.45, 3.36), (1.12, 0.22, 3.36), (1.52, 0.68, 3.36), (2.0, 0.86, 3.36),
    ]
    b.add_corrugated_duct(duct_pts, radius=0.23)

    # Sagging Bezier cable bundle sweeping around the outer corner
    b.add_sagging_cable_bundle((-1.82, -2.0, 2.48), (-1.82, 1.55, 2.48), sag=0.20, strands=3)
    b.add_sagging_cable_bundle((-1.82, 1.55, 2.48), (2.0, 1.82, 2.48), sag=0.20, strands=3)

    # Heavy corner steel electrical junction box + hazard chevron plate + amber turn beacon!
    b.add_box((-1.82, 1.52, 1.55), (0.34, 0.56, 0.86), mat="mn_steel_dark", bucket="plate", rot=(0.0, 0.0, math.pi * 0.25))
    b.add_box((-1.68, 1.38, 1.62), (0.04, 0.36, 0.22), mat="mn_safety_yellow", bucket="frame", rot=(0.0, 0.0, math.pi * 0.25))
    b.add_cyl((-1.78, 1.50, 2.02), (-1.78, 1.50, 2.24), 0.075, 0.065, mat="mn_emissive_amber", bucket="raw", segs=12)
    b.add_caged_worklight((-1.25, 1.25, 3.35), facing=(0.55, -0.55, -0.62), mat_emissive="mn_emissive_amber", scale=1.05)

    b.add_socket("south", (0.0, -2.0, 0.0), (0.0, -1.0, 0.0), "tunnel_snap")
    b.add_socket("east", (2.0, 0.0, 0.0), (1.0, 0.0, 0.0), "tunnel_snap")
    b.add_collider_box((0.0, 0.0, -0.18), (4.4, 4.4, 0.36))
    b.add_collider_box((-2.35, 0.0, 1.9), (0.5, 4.4, 3.8))
    b.add_collider_box((0.0, 2.35, 1.9), (4.4, 0.5, 3.8))


def _build_tunnel_junction_T_4m(b: MineBuilder) -> None:
    """Navigable 3-way T-junction chamber (connects -Y, +Y, and +X) with cross-bracing & signage."""
    # Grated concrete floor deck + main straight rail + branching switch rail into +X
    b.add_grate_deck(-2.25, 2.25, -2.0, 2.0, z_top=0.0, thickness=0.35, trench_w=1.45)
    b.add_ore_rails(-2.0, 2.0, gauge=1.10, z_floor=0.0, ties=True)
    b.add_ore_rails(0.0, 2.0, gauge=1.10, z_floor=0.0, ties=False, rot_z=-math.pi * 0.5)

    # Sculpted rock vault open on the +X side + stub ceiling over +X branch
    b.add_sculpted_tunnel_rock_shell(
        -2.04, 2.04, half_w=2.16, leg_h=2.18, arch_r=1.76, wall_thick=0.68,
        nu=34, nv=22, disp_in=0.14, disp_out=0.36, seed=1207, mat="mn_tunnel_rock",
        open_right=True,
    )
    # Sculpted vaulted ceiling slab sealing top of +X branch opening cleanly
    b.add_sculpted_rock_slab(-0.4, 2.4, -2.2, 2.2, 3.68, 4.48, nx=14, ny=18, nz=5, disp_front=0.16, disp_back=0.30, seed=1219, scale=0.62, mat="mn_tunnel_rock", feather_edges=False)

    # Entry & exit steel arch ribs + reinforced steel portal header spanning the +X branch!
    b.add_curved_ibeam_arch(-1.72, half_w=2.02, leg_h=2.15, arch_r=1.65, mat="mn_steel_arch")
    b.add_curved_ibeam_arch(+1.72, half_w=2.02, leg_h=2.15, arch_r=1.65, mat="mn_steel_arch")
    b.add_curved_ibeam_arch(0.0, half_w=2.02, leg_h=2.15, arch_r=1.65, mat="mn_steel_arch", rot_z=-math.pi * 0.5, origin_xy=(1.78, 0.0))

    # Heavy box-girder steel cross-beam + diagonal knee braces over +X opening
    b.add_ibeam((1.95, -1.90, 3.15), (1.95, 1.90, 3.15), depth=0.32, flange_w=0.22, up_hint=(1, 0, 0), mat="mn_steel_dark")
    b.add_strut((1.95, -1.78, 2.15), (1.95, -1.15, 3.12), w=0.16, h=0.16, mat="mn_steel_arch")
    b.add_strut((1.95, +1.78, 2.15), (1.95, +1.15, 3.12), w=0.16, h=0.16, mat="mn_steel_arch")
    _add_tunnel_lagging(b, -1.65, 1.65, skip_right=True)

    # 3-Way T-manifold overhead corrugated ventilation duct
    b.add_corrugated_duct([(0.86, -2.0, 3.36), (0.86, 2.0, 3.36)], radius=0.23)
    b.add_corrugated_duct([(0.86, 0.0, 3.36), (2.0, 0.0, 3.36)], radius=0.21)
    b.add_box((0.86, 0.0, 3.36), (0.58, 0.62, 0.54), mat="mn_steel_dark", bucket="frame")

    # Sagging overhead cable bundles
    b.add_sagging_cable_bundle((-1.82, -2.0, 2.48), (-1.82, 2.0, 2.48), sag=0.22, strands=3)
    b.add_sagging_cable_bundle((-1.80, -0.35, 3.25), (1.95, -1.45, 2.75), sag=0.18, strands=2)

    # Hanging industrial yellow/dark directional signplate ("BAY 02") + dual caged amber lights
    b.add_box((1.62, 0.0, 3.05), (0.06, 1.38, 0.34), mat="mn_steel_dark", bucket="frame")
    b.add_box((1.58, 0.0, 3.05), (0.03, 1.24, 0.24), mat="mn_safety_yellow", bucket="frame")
    b.add_caged_worklight((-1.25, 0.0, 3.34), facing=(0.45, 0.0, -0.89), mat_emissive="mn_emissive_amber", scale=1.08)
    b.add_caged_worklight((1.65, 0.0, 2.86), facing=(-0.65, 0.0, -0.75), mat_emissive="mn_emissive_warm", scale=0.95)

    b.add_socket("south", (0.0, -2.0, 0.0), (0.0, -1.0, 0.0), "tunnel_snap")
    b.add_socket("north", (0.0, 2.0, 0.0), (0.0, 1.0, 0.0), "tunnel_snap")
    b.add_socket("east", (2.0, 0.0, 0.0), (1.0, 0.0, 0.0), "tunnel_snap")
    b.add_collider_box((0.0, 0.0, -0.18), (4.4, 4.0, 0.36))
    b.add_collider_box((-2.25, 0.0, 1.9), (0.5, 4.0, 3.8))


def _build_tunnel_blast_door_4m(b: MineBuilder) -> None:
    """Heavy recessed steel mine bulkhead with parted blast doors in navigable open position."""
    # Floor + hazard sill + rails
    b.add_grate_deck(-2.25, 2.25, -2.0, 2.0, z_top=0.0, thickness=0.35, trench_w=1.45)
    b.add_ore_rails(-2.0, 2.0, gauge=1.10, z_floor=0.0, ties=True)
    # Recessed hazard sill bar across door threshold
    b.add_box((0.0, 0.0, 0.008), (2.75, 0.42, 0.024), mat="mn_safety_yellow", bucket="frame")

    # Outer sculpted rock tunnel collar sealing both sides of bulkhead
    b.add_sculpted_tunnel_rock_shell(-2.04, 2.04, half_w=2.16, leg_h=2.18, arch_r=1.76, wall_thick=0.72, nu=34, nv=22, disp_in=0.14, disp_out=0.36, seed=1301, mat="mn_tunnel_rock")
    b.add_curved_ibeam_arch(-1.55, half_w=2.02, leg_h=2.15, arch_r=1.65, mat="mn_steel_arch")
    b.add_curved_ibeam_arch(+1.55, half_w=2.02, leg_h=2.15, arch_r=1.65, mat="mn_steel_arch")

    # Massive armored concrete & steel bulkhead frame leaving CLEAR 2.66m W x 2.86m H opening!
    for sign in (-1.0, 1.0):
        # Armored cheek jamb pier (X from 1.33 to 2.25)
        b.add_box((sign * 1.78, 0.0, 1.95), (0.90, 1.12, 3.90), mat="mn_concrete_heavy", bucket="chunky")
        b.add_box((sign * 1.36, 0.0, 1.48), (0.14, 1.18, 2.96), mat="mn_steel_dark", bucket="plate")
        # Thick beveled armored blast door leaf retracted neatly into the side pocket (clear edge at X = ±1.33!)
        b.add_box((sign * 1.56, 0.0, 1.44), (0.48, 0.34, 2.82), mat="mn_steel_arch", bucket="plate")
        b.add_box((sign * 1.33, 0.0, 1.44), (0.06, 0.38, 2.76), mat="mn_hazard_orange", bucket="frame")
        # Hydraulic door actuator rams mounted overhead on both front (-Y) and back (+Y)
        for sy in (-0.52, 0.52):
            b.add_hydraulic_ram((sign * 1.88, sy, 3.16), (sign * 0.45, sy, 3.16), cyl_r=0.075, rod_r=0.042, mat_cyl="mn_safety_yellow")
            # Status indicator light boxes (green = open/clear, amber warning)
            b.add_box((sign * 1.58, sy * 1.18, 2.65), (0.22, 0.14, 0.34), mat="mn_steel_dark", bucket="frame")
            b.add_cyl((sign * 1.58, sy * 1.28, 2.72), (sign * 1.58, sy * 1.32, 2.72), 0.045, 0.045, mat="mn_emissive_green", bucket="raw", segs=10)
            b.add_cyl((sign * 1.58, sy * 1.28, 2.57), (sign * 1.58, sy * 1.32, 2.57), 0.045, 0.045, mat="mn_emissive_red", bucket="raw", segs=10)
        # Perimeter flange bolts on bulkhead faces
        for sy in (-0.58, 0.58):
            b.add_bolt_row((sign * 1.48, sy, 0.35), (sign * 1.48, sy, 2.50), 5, (0, -1 if sy < 0 else 1, 0), radius=0.022)

    # Heavy steel header lintel above Z = 2.88m (leaves 2.86m clear headroom!)
    b.add_box((0.0, 0.0, 3.42), (4.30, 1.14, 1.08), mat="mn_concrete_heavy", bucket="chunky")
    b.add_box((0.0, 0.0, 2.92), (2.86, 1.22, 0.16), mat="mn_steel_dark", bucket="plate")
    b.add_box((0.0, -0.62, 2.94), (2.60, 0.05, 0.10), mat="mn_safety_yellow", bucket="frame")
    b.add_box((0.0, +0.62, 2.94), (2.60, 0.05, 0.10), mat="mn_safety_yellow", bucket="frame")

    # Door keypad & manual override wheel on -X/-Y side pier
    b.add_box((-1.58, -0.66, 1.32), (0.26, 0.18, 0.38), mat="mn_steel_dark", bucket="frame")
    b.add_box((-1.58, -0.76, 1.38), (0.16, 0.03, 0.12), mat="mn_emissive_cyan", bucket="raw")

    # Overhead corrugated vent duct passing through armored bulkhead collar
    b.add_corrugated_duct([(0.86, -2.0, 3.36), (0.86, 2.0, 3.36)], radius=0.22)
    b.add_caged_worklight((0.0, -0.72, 2.98), facing=(0.0, -0.5, -0.86), mat_emissive="mn_emissive_amber", scale=1.0)
    b.add_caged_worklight((0.0, +0.72, 2.98), facing=(0.0, +0.5, -0.86), mat_emissive="mn_emissive_amber", scale=1.0)

    b.add_socket("south", (0.0, -2.0, 0.0), (0.0, -1.0, 0.0), "tunnel_snap")
    b.add_socket("north", (0.0, 2.0, 0.0), (0.0, 1.0, 0.0), "tunnel_snap")
    b.add_collider_box((0.0, 0.0, -0.18), (4.4, 4.0, 0.36))
    b.add_collider_box((-1.80, 0.0, 1.9), (0.95, 1.2, 3.8))
    b.add_collider_box((1.80, 0.0, 1.9), (0.95, 1.2, 3.8))


def _build_tunnel_slope_ramp_8m(b: MineBuilder) -> None:
    """Sloped 8m descending/ascending mine ramp tunnel rising 3.6m over 8.0m with grates & handrails."""
    # Y in [-4.0, +4.0]; Z rises linearly from 0.0 at Y=-4.0 to +3.6 at Y=+4.0 (slope angle ~24.2 deg)
    slope_ang = math.atan2(3.6, 8.0)
    ramp_len = math.hypot(8.0, 3.6)

    # 1. Sloped solid concrete & non-slip grate ramp deck with transverse anti-slip traction cleats
    b.add_box((0.0, 0.0, 1.80 - 0.18), (4.30, ramp_len, 0.36), mat="mn_concrete_heavy", bucket="chunky", rot=(slope_ang, 0.0, 0.0))
    b.add_box((0.0, 0.0, 1.80 - 0.01), (3.40, ramp_len - 0.06, 0.04), mat="mn_grate_floor", bucket="frame", rot=(slope_ang, 0.0, 0.0))
    n_cleats = 24
    for i in range(n_cleats):
        t = (i + 0.5) / n_cleats
        cy = -4.0 + 8.0 * t
        cz = 3.6 * t
        b.add_box((0.0, cy, cz + 0.012), (3.25, 0.05, 0.025), mat="mn_steel_dark", bucket="fine", rot=(slope_ang, 0.0, 0.0))

    # 2. Continuous sculpted sloped rock-cut tunnel vault (watertight!)
    b.add_sculpted_tunnel_rock_shell(
        -4.05, 4.05, half_w=2.16, leg_h=2.25, arch_r=1.78, wall_thick=0.70,
        nu=34, nv=34, disp_in=0.14, disp_out=0.38, seed=1409, mat="mn_tunnel_rock",
        z_slope=3.6,
    )

    # 3. Four vertical-standing curved steel I-beam arch ribs stepped up the ramp
    for ry in (-3.0, -1.0, 1.0, 3.0):
        rz = 3.6 * ((ry + 4.0) / 8.0)
        b.add_curved_ibeam_arch(ry, half_w=2.02, leg_h=2.22, arch_r=1.68, mat="mn_steel_arch", z_base=rz)

    # 4. Industrial yellow tubular pipe handrails along both side walls
    for sx in (-1.78, 1.78):
        b.add_handrail([(sx, -3.9, 0.04), (sx, 3.9, 3.56)], height=1.02, kickplate=True, mat_rail="mn_safety_yellow")

    # 5. Sloped overhead corrugated vent duct + sagging cable bundle + 2 caged amber wall sconces
    b.add_corrugated_duct([(0.86, -4.0, 3.45), (0.86, 4.0, 7.05)], radius=0.22)
    b.add_sagging_cable_bundle((-1.80, -4.0, 2.55), (-1.80, 0.0, 4.35), sag=0.18, strands=3)
    b.add_sagging_cable_bundle((-1.80, 0.0, 4.35), (-1.80, 4.0, 6.15), sag=0.18, strands=3)
    b.add_caged_worklight((-1.25, -2.0, 4.25), facing=(0.45, 0.0, -0.89), mat_emissive="mn_emissive_amber", scale=1.0)
    b.add_caged_worklight((-1.25, +2.0, 6.05), facing=(0.45, 0.0, -0.89), mat_emissive="mn_emissive_amber", scale=1.0)

    b.add_socket("bottom", (0.0, -4.0, 0.0), (0.0, -1.0, 0.0), "tunnel_snap")
    b.add_socket("top", (0.0, 4.0, 3.6), (0.0, 1.0, 0.0), "tunnel_snap")
    b.add_collider_box((0.0, 0.0, 1.62), (4.2, 8.0, 0.4))


def _build_tunnel_alcove_bay_4m(b: MineBuilder) -> None:
    """Recessed rock-cut side refuge bay (open at -X) with switchgear, drill bits & O2 tanks."""
    # Floor slab (X in [0.0, 3.0], Y in [-2.0, +2.0], open toward -X)
    b.add_box((1.50, 0.0, -0.18), (3.10, 4.10, 0.36), mat="mn_concrete_heavy", bucket="chunky")
    b.add_box((1.45, 0.0, 0.01), (2.75, 3.60, 0.03), mat="mn_grate_floor", bucket="frame")

    # Sculpted rock alcove cave pocket (back +X wall, side ±Y walls, vaulted rock ceiling)
    b.add_sculpted_rock_slab(-2.2, 2.2, 2.65, 3.45, -0.35, 3.95, nx=20, ny=5, nz=18, disp_front=0.32, seed=1501, scale=0.72, mat="mn_tunnel_rock", feather_edges=False, rot_z=-math.pi * 0.5)
    b.add_sculpted_rock_slab(0.0, 3.3, 1.85, 2.55, -0.35, 3.95, nx=16, ny=4, nz=18, disp_front=0.22, seed=1513, scale=0.70, mat="mn_tunnel_rock", feather_edges=False)
    b.add_sculpted_rock_slab(0.0, 3.3, -2.55, -1.85, -0.35, 3.95, nx=16, ny=4, nz=18, disp_back=0.22, seed=1523, scale=0.70, mat="mn_tunnel_rock", feather_edges=False)
    b.add_sculpted_rock_slab(-0.1, 3.4, -2.3, 2.3, 3.32, 4.15, nx=16, ny=18, nz=5, disp_front=0.16, seed=1531, scale=0.68, mat="mn_tunnel_rock", feather_edges=False)

    # Steel entry arch lintel frame at X = 0.15
    b.add_curved_ibeam_arch(0.0, half_w=1.88, leg_h=2.05, arch_r=1.32, mat="mn_steel_arch", rot_z=-math.pi * 0.5, origin_xy=(0.15, 0.0))

    # 1. Heavy Industrial Electrical Switchgear Cabinet (back-left: X=2.15, Y=-0.95)
    b.add_box((2.15, -0.95, 1.05), (0.68, 1.25, 2.10), mat="mn_steel_arch", bucket="plate")
    b.add_box((1.79, -0.95, 1.05), (0.06, 1.12, 1.96), mat="mn_steel_dark", bucket="frame")
    # Analog gauge bezels, breaker throw lever, status LEDs & vertical conduit risers
    for gy in (-1.28, -0.95, -0.62):
        b.add_cyl((1.75, gy, 1.65), (1.72, gy, 1.65), 0.075, 0.075, mat="mn_chrome_rod", bucket="fine", segs=12)
        b.add_cyl((1.72, gy, 1.65), (1.71, gy, 1.65), 0.058, 0.058, mat="mn_emissive_cyan", bucket="raw", segs=12)
    b.add_box((1.74, -0.58, 1.12), (0.12, 0.06, 0.28), mat="mn_hazard_orange", bucket="fine")
    for cy in (-1.35, -1.10, -0.82):
        b.add_cyl((2.15, cy, 2.10), (2.15, cy, 3.32), 0.036, 0.036, mat="mn_steel_dark", bucket="frame", segs=10)
    b.add_sagging_cable_bundle((1.95, -0.95, 2.25), (0.20, -1.72, 2.45), sag=0.20, strands=3)

    # 2. Rack of Spare Rock-Drill Steel Rods & Carbide Bits (center-back: X=2.22, Y=+0.30)
    b.add_box((2.22, 0.30, 0.08), (0.48, 0.85, 0.16), mat="mn_steel_dark", bucket="frame")
    b.add_box((2.22, 0.30, 1.28), (0.42, 0.85, 0.08), mat="mn_safety_yellow", bucket="frame")
    for k in range(6):
        ry = -0.02 + k * 0.13
        b.add_cyl((2.22, ry, 0.14), (2.22, ry, 2.15), 0.024, 0.024, mat="mn_chrome_rod", bucket="fine", segs=8)
        b.add_cyl((2.22, ry, 2.15), (2.22, ry, 2.28), 0.042, 0.026, mat="mn_steel_dark", bucket="fine", segs=6)

    # 3. Pressurized Emergency Oxygen / Breathing Air Tanks chained to wall (X=2.12, Y=+1.22)
    for k, ty in enumerate((1.02, 1.38)):
        b.add_cyl((2.12, ty, 0.02), (2.12, ty, 1.48), 0.14, 0.14, mat="mn_olive_case" if k == 0 else "mn_safety_yellow", bucket="plate", segs=16)
        b.add_cyl((2.12, ty, 1.48), (2.12, ty, 1.66), 0.14, 0.05, mat="mn_steel_dark", bucket="frame", segs=14)
        b.add_cyl((2.12, ty, 1.66), (2.12, ty, 1.78), 0.032, 0.032, mat="mn_chrome_rod", bucket="fine", segs=10)
    b.add_box((2.06, 1.20, 0.95), (0.36, 0.78, 0.06), mat="mn_steel_dark", bucket="fine")

    b.add_caged_worklight((1.35, 0.0, 3.22), facing=(0.0, 0.0, -1.0), mat_emissive="mn_emissive_amber", scale=1.05)
    b.add_socket("mouth", (0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "alcove_snap")
    b.add_collider_box((2.6, 0.0, 1.8), (0.8, 4.0, 3.6))


def _build_tunnel_deadend_vein_4m(b: MineBuilder) -> None:
    """Active mining rock face studded with glowing mineral ore veins, tripod rock-drill & floodlight."""
    # Grated floor + rails ending at bumper stop near rock heading
    b.add_grate_deck(-2.25, 2.25, -2.0, 1.9, z_top=0.0, thickness=0.35, trench_w=1.45)
    b.add_ore_rails(-2.0, 0.35, gauge=1.10, z_floor=0.0, ties=True)
    # Rail end-bumper stop
    b.add_box((0.0, 0.38, 0.24), (1.35, 0.16, 0.24), mat="mn_safety_yellow", bucket="frame")

    # Sculpted rock tunnel vault + rugged blasted dead-end heading rock face at Y = +1.55!
    b.add_sculpted_tunnel_rock_shell(
        -2.04, 1.95, half_w=2.16, leg_h=2.18, arch_r=1.76, wall_thick=0.72,
        nu=36, nv=24, disp_in=0.16, disp_out=0.38, seed=1601, mat="mn_tunnel_rock",
        cap_back_y1=True,
    )
    b.add_curved_ibeam_arch(-1.15, half_w=2.02, leg_h=2.15, arch_r=1.65, mat="mn_steel_arch")
    b.add_curved_ibeam_arch(+0.55, half_w=2.02, leg_h=2.15, arch_r=1.65, mat="mn_steel_arch")
    b.add_corrugated_duct([(0.86, -2.0, 3.36), (0.86, 0.85, 3.36)], radius=0.22)
    b.add_sagging_cable_bundle((-1.82, -2.0, 2.48), (-1.82, 0.55, 2.48), sag=0.20, strands=3)

    # Glowing Crystalline Mineral Ore Veins jutting boldly out across the fractured rock heading face!
    vein_spots = [
        (-0.92, 1.06, 2.02, (0.18, -0.94, 0.16), 9, 0.54, 1621),
        (-0.18, 1.08, 1.72, (0.05, -0.98, 0.10), 11, 0.62, 1633),
        (0.66,  1.04, 2.22, (-0.18, -0.94, -0.10), 9, 0.56, 1647),
        (0.96,  1.06, 1.18, (-0.22, -0.94, 0.14), 8, 0.48, 1659),
        (-1.18, 1.02, 1.00, (0.28, -0.92, 0.16), 8, 0.46, 1671),
        (0.14,  1.04, 2.74, (0.0, -0.90, -0.34), 8, 0.50, 1683),
    ]
    for vx, vy, vz, vn, cnt, sz, sd in vein_spots:
        b.add_ore_crystal_cluster((vx, vy, vz), vn, count=cnt, size=sz, seed=sd, mat="mn_emissive_ore_vein")

    # Blasted loose rock rubble boulders piled along the base of the ore face
    rng = np.random.default_rng(1699)
    for k in range(11):
        rx = float(rng.uniform(-1.55, 1.55))
        ry = float(rng.uniform(0.75, 1.35))
        rr = float(rng.uniform(0.16, 0.36))
        b.add_rock_boulder((rx, ry, rr * 0.52), (rr * 1.2, rr, rr * 0.72), seed=1710 + k, mat="mn_ore_rock", subdiv=2)

    # Heavy Pneumatic Rock-Drill Rig on a 3-leg steel tripod biting into the glowing mineral face!
    hub = Vector((-0.18, 0.15, 1.25))
    for lx, ly in [(-0.78, -0.45), (0.45, -0.52), (-0.12, 0.78)]:
        b.add_cyl((lx, ly, 0.0), tuple(hub), 0.036, 0.028, mat="mn_steel_dark", bucket="frame", segs=10)
        b.add_box((lx, ly, 0.03), (0.14, 0.14, 0.06), mat="mn_safety_yellow", bucket="fine")
    # Drill feed slide rail & heavy pneumatic hammer cylinder aimed straight at the vein!
    b.add_ibeam((-0.18, -0.48, 1.32), (-0.18, 1.15, 1.62), depth=0.14, flange_w=0.10, up_hint=(1, 0, 0), mat="mn_safety_yellow")
    b.add_cyl((-0.18, -0.25, 1.46), (-0.18, 0.42, 1.58), 0.11, 0.095, mat="mn_hazard_orange", bucket="plate", segs=14)
    b.add_cyl((-0.18, 0.42, 1.58), (-0.18, 1.55, 1.78), 0.026, 0.022, mat="mn_chrome_rod", bucket="frame", segs=10)
    # Coiled orange compressed-air hose feeding the drill from the tunnel wall
    b.add_sagging_cable_bundle((-1.80, -0.45, 0.45), (-0.28, -0.15, 1.42), sag=0.38, strands=2, radius=0.026, mats=("mn_cable_orange", "mn_cable_black"))

    # Portable worklight shining straight onto the glowing ore vein face
    b.add_cyl((1.15, -0.35, 0.0), (1.15, -0.35, 1.45), 0.026, 0.022, mat="mn_steel_dark", bucket="frame", segs=8)
    for lx, ly in [(0.75, -0.65), (1.52, -0.55), (1.18, 0.05)]:
        b.add_cyl((lx, ly, 0.0), (1.15, -0.35, 0.65), 0.02, 0.018, mat="mn_steel_dark", bucket="fine", segs=6)
    b.add_box((1.15, -0.35, 1.55), (0.34, 0.18, 0.24), mat="mn_safety_yellow", bucket="frame", rot=(0.15, 0.0, 0.55))
    b.add_box((1.06, -0.27, 1.56), (0.28, 0.04, 0.18), mat="mn_emissive_warm", bucket="raw", rot=(0.15, 0.0, 0.55))

    b.add_socket("south", (0.0, -2.0, 0.0), (0.0, -1.0, 0.0), "tunnel_snap")
    b.add_collider_box((0.0, 0.0, -0.18), (4.4, 4.0, 0.36))
    b.add_collider_box((0.0, 1.65, 1.9), (4.4, 0.9, 3.8))


# ===========================================================================
# CATEGORY 3: Navigable Cavernous Underground Hall, Hangar & Control Room (9 parts)
# ===========================================================================

def _build_cavern_rib_arch_8m(b: MineBuilder) -> None:
    """Massive 8m wide x 8.5m tall sculpted cave vault roof with riveted steel trusses & floodlights."""
    # Spans X in [-4.0, +4.0], Y in [-2.0, +2.0]; rock vault springs above crane rails (Z=5.55..8.65)
    # so lower side walls & upper Control Room overlook windows remain 100% unobstructed!
    # 1. Thick watertight sculpted cave rock vault ceiling (Z = 5.55..9.5)
    b.add_sculpted_tunnel_rock_shell(
        -2.06, 2.06, half_w=4.26, leg_h=5.75, arch_r=2.85, wall_thick=1.05,
        nu=40, nv=22, disp_in=0.28, disp_out=0.52, seed=2011, mat="mn_tunnel_rock",
        leg_z_start=5.55,
    )

    # 2. Twin massive riveted steel arch trusses at Y = -1.0 and Y = +1.0 (inner & outer curved chords + web lacing!)
    for ry in (-1.0, 1.0):
        segs = 18
        r_in_x, r_in_z = 3.92, 2.45
        r_out_x, r_out_z = 4.22, 2.78
        for i in range(segs):
            a0 = math.pi - (math.pi * i) / segs
            a1 = math.pi - (math.pi * (i + 1)) / segs
            p_in0 = (r_in_x * math.cos(a0), ry, 5.65 + r_in_z * math.sin(a0))
            p_in1 = (r_in_x * math.cos(a1), ry, 5.65 + r_in_z * math.sin(a1))
            p_out0 = (r_out_x * math.cos(a0), ry, 5.65 + r_out_z * math.sin(a0))
            p_out1 = (r_out_x * math.cos(a1), ry, 5.65 + r_out_z * math.sin(a1))
            b.add_ibeam(p_in0, p_in1, depth=0.22, flange_w=0.18, up_hint=(0, 1, 0), mat="mn_steel_arch")
            b.add_ibeam(p_out0, p_out1, depth=0.18, flange_w=0.16, up_hint=(0, 1, 0), mat="mn_steel_dark")
            # Radial web strut & diagonal Warren lacing between inner and outer arch chords!
            b.add_strut(p_in0, p_out0, w=0.08, h=0.12, mat="mn_steel_dark")
            b.add_strut(p_in0, p_out1, w=0.065, h=0.065, mat="mn_steel_arch")
        # Heavy haunch steel pilasters descending down to Z = 3.55 at X = ±4.06 (clears windows!)
        for sign in (-1.0, 1.0):
            b.add_ibeam((sign * 4.06, ry, 3.55), (sign * 4.06, ry, 5.85), depth=0.28, flange_w=0.22, up_hint=(0, 1, 0), mat="mn_steel_dark")
            b.add_box((sign * 4.04, ry, 5.50), (0.38, 0.40, 0.56), mat="mn_concrete_heavy", bucket="chunky")

    # 3. Longitudinal steel purlins + crane runway girder rails at X = ±3.74, Z = 5.45!
    for ang_deg in (28, 60, 90, 120, 152):
        ang = math.radians(ang_deg)
        px = 3.96 * math.cos(ang)
        pz = 5.65 + 2.50 * math.sin(ang)
        b.add_ibeam((px, -2.0, pz), (px, 2.0, pz), depth=0.16, flange_w=0.12, up_hint=(0, 0, 1), mat="mn_steel_dark")
    for sign in (-1.0, 1.0):
        # Crane runway girder bracket & heavy steel bridge-crane rail at Z = 5.55
        b.add_ibeam((sign * 3.74, -2.0, 5.38), (sign * 3.74, 2.0, 5.38), depth=0.34, flange_w=0.22, up_hint=(1, 0, 0), mat="mn_safety_yellow")
        b.add_box((sign * 3.74, 0.0, 5.58), (0.10, 4.0, 0.08), mat="mn_chrome_rod", bucket="frame")
        for by in (-1.0, 1.0):
            b.add_strut((sign * 4.06, by, 4.75), (sign * 3.74, by, 5.28), w=0.15, h=0.15, mat="mn_steel_dark")

    # 4. Twin large corrugated overhead ventilation trunks + hanging dual floodlight clusters!
    for sx in (-1.75, 1.75):
        b.add_corrugated_duct([(sx, -2.0, 7.25), (sx, 2.0, 7.25)], radius=0.36, ring_pitch=0.18, ring_amp=0.022)
    # Central suspended industrial floodlight gantry bar at Z = 7.20
    b.add_cyl((0.0, 0.0, 8.05), (0.0, 0.0, 7.26), 0.032, 0.032, mat="mn_steel_dark", bucket="frame", segs=8)
    b.add_box((0.0, 0.0, 7.22), (1.95, 0.24, 0.14), mat="mn_steel_dark", bucket="frame")
    for lx in (-0.68, 0.68):
        b.add_box((lx, 0.0, 7.08), (0.58, 0.36, 0.16), mat="mn_safety_yellow", bucket="plate")
        b.add_box((lx, 0.0, 6.99), (0.48, 0.28, 0.04), mat="mn_emissive_warm", bucket="raw")

    b.add_socket("south", (0.0, -2.0, 0.0), (0.0, -1.0, 0.0), "cavern_snap")
    b.add_socket("north", (0.0, 2.0, 0.0), (0.0, 1.0, 0.0), "cavern_snap")
    b.add_collider_box((0.0, 0.0, 8.2), (8.4, 4.0, 1.2))


def _build_cavern_wall_rock_4m(b: MineBuilder) -> None:
    """Sculpted high-poly 4m x 3.6m rock cavern wall with rock-bolted wire mesh & pipe risers."""
    # Front sculpted cave wall faces -Y (at Y ~ 0.0), rock body thickness extends to Y = +1.75
    b.add_sculpted_rock_slab(
        -2.04, 2.04, 0.0, 1.75, -0.35, 3.68,
        nx=26, ny=5, nz=22,
        disp_front=0.42, disp_back=0.18, disp_side=0.12,
        seed=2113, scale=0.58, mat="mn_tunnel_rock", feather_edges=True,
    )
    # Concrete base curb & drainage gutter along floor edge
    b.add_box((0.0, -0.22, 0.14), (4.0, 0.56, 0.28), mat="mn_concrete_heavy", bucket="chunky")

    # Rock-bolted steel retention mesh grid & heavy square bearing plates pinned across the rock wall
    for rx in (-1.35, 0.0, 1.35):
        for rz in (1.15, 2.45):
            b.add_box((rx, -0.28, rz), (0.24, 0.05, 0.24), mat="mn_steel_dark", bucket="frame")
            b.add_cyl((rx, -0.38, rz), (rx, 0.15, rz), 0.024, 0.024, mat="mn_chrome_rod", bucket="fine", segs=6)
    # Retention wire-mesh horizontal & vertical bars
    for mz in (0.85, 1.45, 2.05, 2.65, 3.25):
        b.add_cyl((-1.92, -0.26, mz), (1.92, -0.26, mz), 0.012, 0.012, mat="mn_steel_dark", bucket="fine", segs=6)
    for mx in (-1.80, -1.20, -0.60, 0.0, 0.60, 1.20, 1.80):
        b.add_cyl((mx, -0.26, 0.65), (mx, -0.26, 3.45), 0.012, 0.012, mat="mn_steel_dark", bucket="fine", segs=6)

    # Vertical industrial steel pipe risers + wall flange clamps on right side
    for px, r_p, m_p in [(1.52, 0.075, "mn_corrugated_rust"), (1.74, 0.052, "mn_safety_yellow")]:
        b.add_cyl((px, -0.34, 0.0), (px, -0.34, 3.60), r_p, r_p, mat=m_p, bucket="frame", segs=12)
        for cz in (0.85, 1.85, 2.85):
            b.add_box((px, -0.24, cz), (r_p * 2.8, 0.24, 0.08), mat="mn_steel_dark", bucket="fine")

    b.add_socket("left", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_snap")
    b.add_socket("right", (2.0, 0.0, 0.0), (1.0, 0.0, 0.0), "wall_snap")
    b.add_collider_box((0.0, 0.85, 1.8), (4.0, 1.8, 3.6))


def _build_cavern_floor_grate_4m(b: MineBuilder) -> None:
    """Heavy industrial 4m x 4m concrete + recessed steel trench floor slab."""
    b.add_grate_deck(-2.0, 2.0, -2.0, 2.0, z_top=0.0, thickness=0.38, trench_w=1.45)
    # Recessed industrial floor tie-down anchor pockets at corners
    for sx in (-1.45, 1.45):
        for sy in (-1.45, 1.45):
            b.add_box((sx, sy, -0.008), (0.28, 0.28, 0.025), mat="mn_steel_dark", bucket="fine")
            b.add_box((sx, sy, 0.004), (0.22, 0.04, 0.015), mat="mn_safety_yellow", bucket="fine")
    b.add_socket("center", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "floor_snap")
    b.add_collider_box((0.0, 0.0, -0.19), (4.0, 4.0, 0.38))


def _build_catwalk_deck_4m(b: MineBuilder) -> None:
    """Elevated cantilevered perforated steel catwalk (4m L along Y, 1.8m W) with guardrail & cable tray."""
    # Deck surface at Z = 0.0, X in [-0.90, +0.90], Y in [-2.0, +2.0]
    # Open pit guardrail is on the -X side (X = -0.86); +X side attaches to wall/control room!
    b.add_ibeam((-0.86, -2.0, -0.12), (-0.86, 2.0, -0.12), depth=0.20, flange_w=0.14, up_hint=(1, 0, 0), mat="mn_steel_arch")
    b.add_ibeam((+0.86, -2.0, -0.12), (+0.86, 2.0, -0.12), depth=0.20, flange_w=0.14, up_hint=(1, 0, 0), mat="mn_steel_arch")
    for gy in (-1.9, -0.95, 0.0, 0.95, 1.9):
        b.add_ibeam((-0.88, gy, -0.10), (0.88, gy, -0.10), depth=0.14, flange_w=0.10, up_hint=(0, 1, 0), mat="mn_steel_dark")

    # Perforated steel grating deck panels + transverse anti-slip bars
    b.add_box((0.0, 0.0, -0.02), (1.72, 3.98, 0.045), mat="mn_grate_floor", bucket="frame")
    for gy in np.linspace(-1.85, 1.85, 17):
        b.add_box((0.0, float(gy), 0.005), (1.66, 0.025, 0.018), mat="mn_steel_dark", bucket="fine")

    # Cantilevered diagonal knee brackets under deck anchoring back into +X wall/gallery
    for by in (-1.45, 1.45):
        b.add_ibeam((-0.78, by, -0.18), (0.88, by, -1.25), depth=0.18, flange_w=0.12, up_hint=(0, 1, 0), mat="mn_steel_dark")
        b.add_box((0.90, by, -0.68), (0.12, 0.28, 1.38), mat="mn_steel_dark", bucket="frame")

    # Industrial handrail & yellow safety toe-kickplate along -X pit edge
    b.add_handrail([(-0.86, -1.96, 0.01), (-0.86, 1.96, 0.01)], height=1.06, kickplate=True, mat_rail="mn_safety_yellow")

    # Underside steel cable tray with bundled power cables
    b.add_box((0.25, 0.0, -0.34), (0.48, 4.0, 0.05), mat="mn_steel_dark", bucket="frame")
    b.add_sagging_cable_bundle((0.25, -2.0, -0.28), (0.25, 2.0, -0.28), sag=0.06, strands=3, radius=0.022, clamp_ends=False)

    b.add_socket("south", (0.0, -2.0, 0.0), (0.0, -1.0, 0.0), "catwalk_snap")
    b.add_socket("north", (0.0, 2.0, 0.0), (0.0, 1.0, 0.0), "catwalk_snap")
    b.add_collider_box((0.0, 0.0, -0.10), (1.8, 4.0, 0.20))


def _build_catwalk_stair_4m(b: MineBuilder) -> None:
    """Industrial steel staircase climbing exactly 3.6m over 4.0m run (Y: -2.0 -> +2.0, Z: 0 -> 3.6)."""
    # Width 1.6m (X in [-0.80, +0.80]), 16 real beveled perforated steel stair treads!
    rise_ang = math.atan2(3.6, 4.0)
    stringer_len = math.hypot(4.0, 3.6)

    # Twin heavy channel steel stair stringers
    for sx in (-0.80, 0.80):
        b.add_ibeam((sx, -2.0, 0.05), (sx, 2.0, 3.65), depth=0.28, flange_w=0.14, up_hint=(1, 0, 0), mat="mn_steel_arch")
        # Mid-span steel support columns down to floor Z = 0.0
        b.add_ibeam((sx, 0.45, 0.0), (sx, 0.45, 2.10), depth=0.18, flange_w=0.14, up_hint=(0, 1, 0), mat="mn_steel_dark")
        b.add_box((sx, 0.45, 0.04), (0.30, 0.30, 0.08), mat="mn_steel_dark", bucket="frame")
    # Cross-brace between support columns
    b.add_strut((-0.80, 0.45, 0.25), (0.80, 0.45, 1.95), w=0.08, h=0.08, mat="mn_steel_dark")
    b.add_strut((0.80, 0.45, 0.25), (-0.80, 0.45, 1.95), w=0.08, h=0.08, mat="mn_steel_dark")

    # 16 Individual beveled steel grate treads with yellow safety nosing strips!
    n_steps = 16
    for i in range(n_steps):
        ty = -2.0 + (i + 0.5) * (4.0 / n_steps)
        tz = (i + 1) * (3.6 / n_steps)
        b.add_box((0.0, ty, tz - 0.03), (1.52, 0.29, 0.055), mat="mn_grate_floor", bucket="frame")
        b.add_box((0.0, ty - 0.13, tz - 0.008), (1.50, 0.045, 0.020), mat="mn_safety_yellow", bucket="fine")
        # Side tread mounting brackets
        for sx in (-0.74, 0.74):
            b.add_box((sx, ty, tz - 0.07), (0.04, 0.22, 0.06), mat="mn_steel_dark", bucket="fine")

    # Top & bottom steel landing threshold plates
    b.add_box((0.0, -2.08, 0.02), (1.68, 0.26, 0.04), mat="mn_steel_dark", bucket="frame")
    b.add_box((0.0, +2.08, 3.58), (1.68, 0.26, 0.06), mat="mn_steel_dark", bucket="frame")

    # Double tubular steel handrails on both sides climbing smoothly with the flight!
    for sx in (-0.80, 0.80):
        b.add_handrail([(sx, -1.96, 0.10), (sx, 1.96, 3.65)], height=1.02, kickplate=False, mat_rail="mn_safety_yellow")

    b.add_socket("bottom", (0.0, -2.0, 0.0), (0.0, -1.0, 0.0), "stair_snap")
    b.add_socket("top", (0.0, 2.0, 3.6), (0.0, 1.0, 0.0), "stair_snap")
    # Sloped collision ramp matching treads
    b.add_collider_box((0.0, 0.0, 1.72), (1.7, stringer_len, 0.25))


def _build_control_bay_window_4m(b: MineBuilder) -> None:
    """Armored steel elevated mine control-room overlook bay (4m x 4m x 3.6m) with angled glass."""
    # Front observation window faces -X (looking out over the mining cavern pit!);
    # Open at ±Y so multiple control bays connect seamlessly into a wide operations room,
    # and doorway opening in +X back wall or walk-in from ±Y catwalk!
    # 1. Floor deck & insulated steel ceiling slab (Z = 0.0 and Z = 3.6)
    b.add_box((0.0, 0.0, -0.14), (4.0, 4.0, 0.28), mat="mn_concrete_heavy", bucket="chunky")
    b.add_box((0.0, 0.0, 0.01), (3.80, 3.92, 0.03), mat="mn_grate_floor", bucket="frame")
    b.add_box((0.0, 0.0, 3.46), (4.08, 4.0, 0.28), mat="mn_steel_dark", bucket="chunky")
    # Interior ceiling steel ribs + recessed warm/cyan overhead LED strip panels
    for ry in (-1.35, 0.0, 1.35):
        b.add_ibeam((-1.85, ry, 3.24), (1.85, ry, 3.24), depth=0.18, flange_w=0.14, up_hint=(0, 0, 1), mat="mn_steel_arch")
    for ly in (-0.70, 0.70):
        b.add_box((0.15, ly, 3.30), (2.20, 0.28, 0.06), mat="mn_steel_dark", bucket="frame")
        b.add_box((0.15, ly, 3.26), (2.06, 0.20, 0.03), mat="mn_emissive_warm", bucket="raw")

    # 2. Front (-X) Armored Canted Observation Window Wall (angled outward at top for downward view!)
    # Lower armored steel knee-wall sill (Z = 0.0..1.02)
    b.add_box((-1.84, 0.0, 0.51), (0.34, 4.0, 1.02), mat="mn_steel_arch", bucket="plate")
    b.add_box((-2.02, 0.0, 0.51), (0.08, 3.92, 0.86), mat="mn_safety_yellow", bucket="frame")
    # Sloped interior window sill desk ledge
    b.add_box((-1.62, 0.0, 1.00), (0.34, 3.94, 0.09), mat="mn_steel_dark", bucket="plate")

    # Canted armored window mullions tilting outward 14 deg from Z=1.02 to Z=2.92!
    tilt = -0.24  # top leans out toward -X so operator looks straight down into the pit!
    for my in (-1.92, -0.66, 0.66, 1.92):
        b.add_ibeam((-1.84, my, 1.00), (-2.28, my, 2.94), depth=0.22, flange_w=0.15, up_hint=(0, 1, 0), mat="mn_steel_dark")
    # Top & bottom horizontal window transom beams + exterior armored rock-fall brow visor!
    b.add_box((-2.28, 0.0, 3.06), (0.36, 4.0, 0.34), mat="mn_steel_dark", bucket="plate")
    b.add_box((-2.62, 0.0, 3.32), (0.85, 4.04, 0.18), mat="mn_steel_arch", bucket="plate", rot=(0.0, -0.20, 0.0))
    # Three large canted reinforced observation glass panes
    for gy in (-1.29, 0.0, 1.29):
        b.add_box((-2.05, gy, 1.98), (0.045, 1.18, 1.94), mat="mn_glass_control", bucket="raw", rot=(0.0, tilt, 0.0))

    # 3. Back (+X) Corrugated Industrial Bulkhead Wall with recessed status monitor & vent louver
    b.add_box((1.88, 0.0, 1.80), (0.24, 4.0, 3.60), mat="mn_steel_arch", bucket="plate")
    for ry in (-1.5, -0.5, 0.5, 1.5):
        b.add_ibeam((1.72, ry, 0.0), (1.72, ry, 3.35), depth=0.16, flange_w=0.12, up_hint=(0, 1, 0), mat="mn_steel_dark")
    # Back wall tactical geology display screen
    b.add_box((1.70, 0.0, 1.88), (0.09, 1.65, 0.92), mat="mn_steel_dark", bucket="frame")
    b.add_box((1.65, 0.0, 1.88), (0.03, 1.52, 0.78), mat="mn_emissive_cyan", bucket="raw")

    # Exterior under-sill support brackets & warning beacon
    for by in (-1.4, 1.4):
        b.add_ibeam((-1.95, by, -0.14), (-1.20, by, -1.10), depth=0.22, flange_w=0.16, up_hint=(0, 1, 0), mat="mn_steel_dark")
    b.add_caged_worklight((-2.35, 0.0, 3.16), facing=(-0.75, 0.0, -0.65), mat_emissive="mn_emissive_amber", scale=0.95)

    b.add_socket("south", (0.0, -2.0, 0.0), (0.0, -1.0, 0.0), "room_snap")
    b.add_socket("north", (0.0, 2.0, 0.0), (0.0, 1.0, 0.0), "room_snap")
    b.add_collider_box((0.0, 0.0, -0.14), (4.0, 4.0, 0.28))
    b.add_collider_box((1.88, 0.0, 1.8), (0.28, 4.0, 3.6))


def _build_control_console_desk(b: MineBuilder) -> None:
    """Detailed multi-screen mine operations desk with holo-strata scanner, lever banks & chair."""
    # Faces -X (operator sits on +X side looking toward -X monitors & cavern window!)
    # 1. Heavy angled industrial steel console pedestal (2.5m W along Y, 1.05m D along X)
    b.add_box((0.0, 0.0, 0.42), (0.95, 2.45, 0.84), mat="mn_steel_arch", bucket="plate")
    b.add_box((0.28, 0.0, 0.36), (0.48, 1.55, 0.70), mat="mn_steel_dark", bucket="plate")  # knee-well frame
    # Angled sloped control deck surface (Z ~ 0.88)
    b.add_box((-0.05, 0.0, 0.90), (0.98, 2.52, 0.10), mat="mn_steel_dark", bucket="plate", rot=(0.0, 0.14, 0.0))
    b.add_box((0.42, 0.0, 0.84), (0.10, 2.52, 0.06), mat="mn_safety_yellow", bucket="frame")

    # Physical control lever banks (left & right wings) + backlit indicator buttons!
    for side_y in (-0.88, 0.88):
        b.add_box((0.02, side_y, 0.98), (0.46, 0.56, 0.08), mat="mn_steel_arch", bucket="frame", rot=(0.0, 0.14, 0.0))
        for k in range(4):
            ly = side_y - 0.18 + k * 0.12
            b.add_cyl((0.02, ly, 1.00), (-0.04, ly, 1.18), 0.012, 0.012, mat="mn_chrome_rod", bucket="fine", segs=8)
            b.add_cyl((-0.05, ly, 1.18), (-0.05, ly, 1.22), 0.028, 0.026, mat="mn_hazard_orange" if k == 0 else "mn_steel_dark", bucket="fine", segs=10)
        # Backlit button matrix
        for k in range(5):
            by = side_y - 0.20 + k * 0.10
            m_b = "mn_emissive_green" if k % 2 == 0 else "mn_emissive_amber"
            b.add_box((0.22, by, 0.94), (0.045, 0.055, 0.022), mat=m_b, bucket="raw")

    # 2. Central Holo-Strata Geological Scanner Pedestal + 3D Glowing Rock Strata Hologram!
    b.add_cyl((-0.05, 0.0, 0.94), (-0.05, 0.0, 1.04), 0.30, 0.26, mat="mn_steel_dark", bucket="frame", segs=18)
    b.add_cyl((-0.05, 0.0, 1.04), (-0.05, 0.0, 1.08), 0.22, 0.22, mat="mn_emissive_cyan", bucket="raw", segs=18)
    # Floating wireframe-feel glowing holo rings + mini mineral vein projection
    for hz, hr in [(1.18, 0.24), (1.30, 0.19), (1.42, 0.13)]:
        b.add_cyl((-0.05, 0.0, hz), (-0.05, 0.0, hz + 0.018), hr, hr, mat="mn_emissive_cyan", bucket="raw", segs=16, cap=False)
    b.add_ore_crystal_cluster((-0.05, 0.0, 1.16), (0.0, 0.0, 1.0), count=5, size=0.14, seed=2401, mat="mn_emissive_amber")

    # 3. Three Rugged Articulated Monitors along the front rim (-X edge, angled toward operator)
    for my, yaw in [(-0.82, -0.28), (0.0, 0.0), (0.82, 0.28)]:
        mx = -0.34 if my == 0.0 else -0.24
        # Articulated VESA stalk
        b.add_cyl((mx, my, 0.94), (mx, my, 1.30), 0.026, 0.026, mat="mn_steel_dark", bucket="frame", segs=10)
        # Beveled rugged monitor housing
        b.add_box((mx, my, 1.36), (0.08, 0.64, 0.42), mat="mn_steel_dark", bucket="plate", rot=(0.0, -0.14, yaw))
        # Glowing telemetry display screen facing +X (operator)
        b.add_box((mx + 0.042, my, 1.36), (0.02, 0.56, 0.34), mat="mn_emissive_cyan" if my != 0.0 else "mn_emissive_amber", bucket="raw", rot=(0.0, -0.14, yaw))

    # 4. Rugged Industrial Operator Swivel Chair on +X side (X = +0.88)
    b.add_cyl((0.88, 0.0, 0.08), (0.88, 0.0, 0.46), 0.042, 0.036, mat="mn_chrome_rod", bucket="frame", segs=12)
    for k in range(5):
        ang = (2.0 * math.pi * k) / 5.0
        b.add_strut((0.88, 0.0, 0.12), (0.88 + 0.34 * math.cos(ang), 0.34 * math.sin(ang), 0.05), w=0.045, h=0.045, mat="mn_steel_dark")
        b.add_cyl((0.88 + 0.34 * math.cos(ang), 0.34 * math.sin(ang), 0.0), (0.88 + 0.34 * math.cos(ang), 0.34 * math.sin(ang), 0.06), 0.03, 0.03, mat="mn_cable_black", bucket="fine", segs=8)
    b.add_box((0.88, 0.0, 0.50), (0.50, 0.52, 0.09), mat="mn_cable_black", bucket="plate")
    b.add_box((1.10, 0.0, 0.84), (0.09, 0.48, 0.62), mat="mn_cable_black", bucket="plate", rot=(0.0, -0.12, 0.0))
    for sy in (-0.28, 0.28):
        b.add_box((0.90, sy, 0.68), (0.38, 0.06, 0.05), mat="mn_steel_dark", bucket="frame")

    # Floor power/data cable loom trailing from console base
    b.add_sagging_cable_bundle((-0.48, -0.65, 0.12), (-0.85, -1.05, 0.04), sag=0.04, strands=3, radius=0.020, clamp_ends=False)
    b.add_collider_box((0.2, 0.0, 0.72), (1.8, 2.6, 1.45))


def _build_ore_crusher_unit(b: MineBuilder) -> None:
    """Heavy industrial jaw/rotary ore crusher & vibrating screen with hopper, flywheels & hoses."""
    # Massive skid-mounted industrial machine (~4.2m W x 5.2m L x 3.8m H)
    # 1. Heavy steel H-beam skid frame
    for sx in (-1.65, 1.65):
        b.add_ibeam((sx, -2.55, 0.18), (sx, 2.55, 0.18), depth=0.36, flange_w=0.26, up_hint=(1, 0, 0), mat="mn_steel_dark")
    for sy in (-2.35, -0.80, 0.80, 2.35):
        b.add_ibeam((-1.72, sy, 0.18), (1.72, sy, 0.18), depth=0.30, flange_w=0.22, up_hint=(0, 1, 0), mat="mn_steel_dark")

    # 2. Main Armored Eccentric Jaw Crusher Chassis (centered at Y = -0.35, Z = 0.35..2.35)
    b.add_box((0.0, -0.35, 1.32), (2.45, 2.20, 1.95), mat="mn_steel_arch", bucket="chunky")
    # Heavy vertical reinforcing ribs & bolts around crusher body
    for ry in (-1.20, -0.35, 0.50):
        for sx in (-1.26, 1.26):
            b.add_box((sx, ry, 1.32), (0.16, 0.18, 1.88), mat="mn_steel_dark", bucket="frame")
    b.add_bolt_row((-1.10, -1.48, 0.55), (1.10, -1.48, 0.55), 6, (0, -1, 0), radius=0.03)
    b.add_bolt_row((-1.10, -1.48, 2.10), (1.10, -1.48, 2.10), 6, (0, -1, 0), radius=0.03)

    # 3. Massive Twin Spoked Cast-Steel Flywheels on ±X sides of crusher shaft (Z = 1.65)
    b.add_cyl((-1.78, -0.35, 1.65), (1.78, -0.35, 1.65), 0.16, 0.16, mat="mn_chrome_rod", bucket="frame", segs=16)
    for sx in (-1.58, 1.58):
        # Heavy flywheel outer rim + hub + 6 radial spokes!
        b.add_cyl((sx - 0.11, -0.35, 1.65), (sx + 0.11, -0.35, 1.65), 0.88, 0.88, mat="mn_safety_yellow", bucket="plate", segs=28)
        b.add_cyl((sx - 0.13, -0.35, 1.65), (sx + 0.13, -0.35, 1.65), 0.72, 0.72, mat="mn_steel_dark", bucket="plate", segs=28)
        b.add_cyl((sx - 0.16, -0.35, 1.65), (sx + 0.16, -0.35, 1.65), 0.26, 0.26, mat="mn_steel_arch", bucket="frame", segs=16)
        for k in range(6):
            ang = (2.0 * math.pi * k) / 6.0
            p0 = (sx, -0.35, 1.65)
            p1 = (sx, -0.35 + 0.74 * math.cos(ang), 1.65 + 0.74 * math.sin(ang))
            b.add_strut(p0, p1, w=0.14, h=0.10, mat="mn_safety_yellow")

    # 4. Flared Heavy Steel Feed Hopper on top (Z = 2.25..3.65) brimming with sculpted ore boulders!
    for idx, (hw, hd, hz, hh) in enumerate([(2.55, 2.25, 2.52, 0.42), (2.95, 2.55, 2.95, 0.44), (3.35, 2.85, 3.40, 0.46)]):
        b.add_box((0.0, -0.35, hz), (hw, hd, hh), mat="mn_corrugated_rust" if idx != 1 else "mn_steel_arch", bucket="plate")
    b.add_box((0.0, -0.35, 3.65), (3.48, 2.98, 0.12), mat="mn_safety_yellow", bucket="frame")
    rng = np.random.default_rng(2511)
    for k in range(16):
        ox = float(rng.uniform(-1.25, 1.25))
        oy = float(rng.uniform(-1.35, 0.65))
        r = float(rng.uniform(0.20, 0.38))
        b.add_rock_boulder((ox, oy, 3.45 + r * 0.65), (r * 1.1, r, r * 0.78), seed=2530 + k, mat="mn_ore_rock", subdiv=2)

    # 5. Electric Drive Motor with Cooling Fins + V-Belt Guard (rear +Y side: Y = +1.45)
    b.add_cyl((-0.55, 1.45, 1.05), (0.95, 1.45, 1.05), 0.48, 0.48, mat="mn_hazard_orange", bucket="plate", segs=20)
    for fx in np.linspace(-0.42, 0.82, 8):
        b.add_cyl((float(fx), 1.45, 1.05), (float(fx) + 0.03, 1.45, 1.05), 0.54, 0.54, mat="mn_steel_dark", bucket="fine", segs=20)
    # Drive belt guard housing connecting motor to +X flywheel
    b.add_box((1.58, 0.55, 1.35), (0.34, 2.25, 0.95), mat="mn_safety_yellow", bucket="plate", rot=(0.30, 0.0, 0.0))

    # 6. Inclined Vibrating Grizzly Discharge Screen & Dust Chute (front -Y side: Y = -1.6..-2.8)
    b.add_box((0.0, -2.05, 0.95), (1.92, 1.65, 0.48), mat="mn_steel_dark", bucket="plate", rot=(0.32, 0.0, 0.0))
    for gx in np.linspace(-0.78, 0.78, 9):
        b.add_box((float(gx), -2.05, 1.20), (0.045, 1.55, 0.06), mat="mn_chrome_rod", bucket="fine", rot=(0.32, 0.0, 0.0))
    # Hydraulic jaw-gap adjustment rams & braided hydraulic hoses
    for sx in (-0.95, 0.95):
        b.add_hydraulic_ram((sx, 0.72, 1.75), (sx, 1.55, 1.75), cyl_r=0.07, rod_r=0.04, mat_cyl="mn_safety_yellow")
    b.add_sagging_cable_bundle((-1.15, 0.95, 1.65), (-0.65, 1.45, 1.28), sag=0.22, strands=3, radius=0.024, mats=("mn_cable_black", "mn_cable_orange", "mn_cable_black"))

    # Operator control box & amber status strobe on side frame
    b.add_box((-1.82, 1.75, 1.45), (0.36, 0.56, 0.78), mat="mn_steel_dark", bucket="frame")
    b.add_box((-2.02, 1.75, 1.58), (0.03, 0.36, 0.24), mat="mn_emissive_cyan", bucket="raw")
    b.add_cyl((-1.82, 1.75, 1.85), (-1.82, 1.75, 2.08), 0.075, 0.065, mat="mn_emissive_amber", bucket="raw", segs=12)

    b.add_collider_box((0.0, 0.0, 1.9), (4.0, 5.2, 3.8))


def _build_cavern_gantry_crane_8m(b: MineBuilder) -> None:
    """Overhead 8m yellow/dark steel cavern bridge crane on rails with trolley & chain hoist hook."""
    # Wheels sit cleanly at X = ±3.74, Z = 0.0 (to place on cavern crane rails at Z = 5.58!)
    # 1. End bogie wheel trucks riding on the ±3.74m cavern crane rails
    for sx in (-3.74, 3.74):
        b.add_box((sx, 0.0, 0.28), (0.42, 2.65, 0.36), mat="mn_steel_dark", bucket="plate")
        for wy in (-0.95, 0.95):
            b.add_cyl((sx - 0.14, wy, 0.12), (sx + 0.14, wy, 0.12), 0.16, 0.16, mat="mn_chrome_rod", bucket="frame", segs=16)
            b.add_cyl((sx - 0.17, wy, 0.12), (sx + 0.17, wy, 0.12), 0.19, 0.19, mat="mn_steel_dark", bucket="fine", segs=16)
        # Warning strobe on end truck
        b.add_cyl((sx, -1.25, 0.46), (sx, -1.25, 0.66), 0.07, 0.06, mat="mn_emissive_amber", bucket="raw", segs=10)

    # 2. Twin massive yellow box-girder bridge beams spanning X = -3.74..+3.74
    for sy in (-0.75, 0.75):
        b.add_box((0.0, sy, 0.72), (7.68, 0.36, 0.64), mat="mn_safety_yellow", bucket="plate")
        # Top & bottom steel flange caps + periodic web stiffener ribs
        b.add_box((0.0, sy, 1.06), (7.72, 0.44, 0.07), mat="mn_steel_dark", bucket="frame")
        b.add_box((0.0, sy, 0.38), (7.72, 0.44, 0.07), mat="mn_steel_dark", bucket="frame")
        for rx in np.linspace(-3.0, 3.0, 7):
            b.add_box((float(rx), sy, 0.72), (0.06, 0.42, 0.62), mat="mn_steel_dark", bucket="fine")
    # Service catwalk along +Y bridge girder
    b.add_box((0.0, 1.24, 0.42), (7.10, 0.62, 0.05), mat="mn_grate_floor", bucket="frame")
    b.add_handrail([(-3.45, 1.52, 0.44), (3.45, 1.52, 0.44)], height=0.95, kickplate=True)

    # 3. Motorized Hoist Trolley perched on the twin girders (offset at X = -0.65 for visual dynamism)
    tx = -0.65
    b.add_box((tx, 0.0, 1.24), (1.35, 1.72, 0.32), mat="mn_steel_dark", bucket="plate")
    b.add_cyl((tx - 0.42, 0.0, 1.52), (tx + 0.42, 0.0, 1.52), 0.28, 0.28, mat="mn_cable_black", bucket="frame", segs=20)
    b.add_cyl((tx + 0.45, 0.32, 1.52), (tx + 0.92, 0.32, 1.52), 0.22, 0.22, mat="mn_hazard_orange", bucket="plate", segs=16)

    # 4. Suspended Wire Ropes, Heavy Yellow/Black Pulley Hook Block & Forged Crane Hook (drops 2.6m down!)
    for sx in (-0.14, 0.14):
        for sy in (-0.12, 0.12):
            b.add_cyl((tx + sx, sy, 1.38), (tx + sx, sy, -1.75), 0.018, 0.018, mat="mn_cable_black", bucket="cable", segs=8)
    b.add_box((tx, 0.0, -1.98), (0.48, 0.40, 0.52), mat="mn_safety_yellow", bucket="plate")
    b.add_box((tx, 0.0, -1.98), (0.50, 0.14, 0.54), mat="mn_steel_dark", bucket="frame")
    # Heavy forged hook
    b.add_cyl((tx, 0.0, -2.24), (tx, 0.0, -2.52), 0.065, 0.055, mat="mn_steel_dark", bucket="frame", segs=12)
    b.add_cyl((tx, 0.0, -2.52), (tx + 0.20, 0.0, -2.72), 0.055, 0.045, mat="mn_steel_dark", bucket="frame", segs=10)
    b.add_cyl((tx + 0.20, 0.0, -2.72), (tx + 0.02, 0.0, -2.92), 0.045, 0.028, mat="mn_steel_dark", bucket="frame", segs=10)

    # Festooned sagging power cable looped under the girder + down-facing halogen worklights!
    for x0, x1 in [(-3.4, -2.1), (-2.1, -0.8), (-0.8, 0.6), (0.6, 2.0), (2.0, 3.4)]:
        b.add_sagging_cable_bundle((x0, -0.98, 0.42), (x1, -0.98, 0.42), sag=0.28, strands=2, radius=0.018)
    for lx in (-2.2, 2.2):
        b.add_caged_worklight((lx, 0.0, 0.36), facing=(0.0, 0.0, -1.0), mat_emissive="mn_emissive_warm", scale=1.15)

    b.add_collider_box((0.0, 0.0, 0.72), (7.8, 2.6, 1.2))


# ===========================================================================
# CATEGORY 4: Mine Equipment, Clutter & Storytelling Props (6 parts)
# ===========================================================================

def _build_ore_cart_loaded(b: MineBuilder) -> None:
    """Battered steel rail ore cart (1.10m wheel gauge) heaped with sculpted raw mineral rock chunks."""
    # Heavy welded steel chassis + bumpers + 4 flanged cast-iron rail wheels at X = ±0.55!
    b.add_box((0.0, 0.0, 0.36), (1.16, 1.85, 0.14), mat="mn_steel_dark", bucket="plate")
    for sy in (-0.98, 0.98):
        b.add_box((0.0, sy, 0.36), (0.68, 0.14, 0.18), mat="mn_safety_yellow", bucket="frame")
        b.add_cyl((0.0, sy, 0.36), (0.0, sy + (0.14 if sy > 0 else -0.14), 0.36), 0.045, 0.045, mat="mn_steel_dark", bucket="fine", segs=10)
    # Two steel axles + 4 flanged rail wheels resting at Z = 0.05 (on rail top!)
    for wy in (-0.56, 0.56):
        b.add_cyl((-0.62, wy, 0.22), (0.62, wy, 0.22), 0.048, 0.048, mat="mn_steel_dark", bucket="frame", segs=12)
        for sx in (-0.55, 0.55):
            b.add_cyl((sx - 0.045, wy, 0.22), (sx + 0.045, wy, 0.22), 0.18, 0.18, mat="mn_chrome_rod", bucket="frame", segs=20)
            in_x = sx + (-0.05 if sx > 0 else 0.05)
            b.add_cyl((in_x - 0.015, wy, 0.22), (in_x + 0.015, wy, 0.22), 0.215, 0.215, mat="mn_steel_dark", bucket="fine", segs=20)

    # Riveted flared angled steel hopper tub (V-trough mine car body)
    b.add_box((0.0, 0.0, 0.78), (1.12, 1.62, 0.68), mat="mn_corrugated_rust", bucket="plate")
    # Sloped upper flare sides + top reinforced angle-iron rim lip
    for sx, tilt in ((-0.58, -0.18), (0.58, 0.18)):
        b.add_box((sx, 0.0, 0.88), (0.07, 1.66, 0.68), mat="mn_steel_arch", bucket="plate", rot=(0.0, tilt, 0.0))
    b.add_box((0.0, 0.0, 1.20), (1.32, 1.72, 0.07), mat="mn_steel_dark", bucket="frame")
    # Vertical reinforcing side ribs & hex rivets
    for ry in (-0.65, -0.22, 0.22, 0.65):
        for sx in (-0.62, 0.62):
            b.add_box((sx, ry, 0.84), (0.06, 0.08, 0.68), mat="mn_steel_dark", bucket="frame")
    # Tipping dump latch lever on rear end
    b.add_cyl((0.36, -0.88, 0.42), (0.52, -0.96, 1.08), 0.022, 0.022, mat="mn_safety_yellow", bucket="fine", segs=8)

    # High-poly sculpted heap of raw mineral rock chunks + a couple glowing ore glints!
    rng = np.random.default_rng(3011)
    for k in range(20):
        ox = float(rng.uniform(-0.46, 0.46))
        oy = float(rng.uniform(-0.66, 0.66))
        r = float(rng.uniform(0.14, 0.28))
        dome = 1.0 - (ox * ox) / 0.45 - (oy * oy) / 0.85
        oz = 1.12 + max(0.0, dome) * 0.34 + float(rng.uniform(-0.04, 0.06))
        b.add_rock_boulder((ox, oy, oz), (r * 1.15, r, r * 0.80), seed=3025 + k * 7, mat="mn_ore_rock", subdiv=2)
    b.add_ore_crystal_cluster((0.12, 0.18, 1.38), (0.15, 0.20, 0.96), count=4, size=0.14, seed=3099, mat="mn_emissive_ore_vein")

    b.add_collider_box((0.0, 0.0, 0.72), (1.35, 2.0, 1.44))


def _build_vent_blower_skid(b: MineBuilder) -> None:
    """Portable yellow/steel tunnel air-scrubber turbine with ribbed flexible canvas air-duct hose."""
    # 1. Heavy tubular steel skid frame with forklift pockets
    for sx in (-0.54, 0.54):
        b.add_box((sx, 0.0, 0.07), (0.10, 1.75, 0.14), mat="mn_steel_dark", bucket="frame")
    for sy in (-0.78, 0.0, 0.78):
        b.add_box((0.0, sy, 0.07), (1.18, 0.10, 0.14), mat="mn_steel_dark", bucket="frame")
    # Roll-cage protective tubular frame
    for sx in (-0.52, 0.52):
        b.add_cyl((sx, -0.75, 0.14), (sx, -0.75, 1.32), 0.032, 0.032, mat="mn_safety_yellow", bucket="frame", segs=10)
        b.add_cyl((sx, +0.75, 0.14), (sx, +0.75, 1.32), 0.032, 0.032, mat="mn_safety_yellow", bucket="frame", segs=10)
        b.add_cyl((sx, -0.75, 1.32), (sx, +0.75, 1.32), 0.032, 0.032, mat="mn_safety_yellow", bucket="frame", segs=10)
    b.add_cyl((-0.52, -0.75, 1.32), (0.52, -0.75, 1.32), 0.032, 0.032, mat="mn_safety_yellow", bucket="frame", segs=10)
    b.add_cyl((-0.52, +0.75, 1.32), (0.52, +0.75, 1.32), 0.032, 0.032, mat="mn_safety_yellow", bucket="frame", segs=10)

    # 2. Cylindrical shrouded axial blower turbine drum + intake grille & impeller blades
    b.add_cyl((0.0, -0.68, 0.72), (0.0, 0.68, 0.72), 0.48, 0.48, mat="mn_safety_yellow", bucket="plate", segs=24)
    for fy in (-0.64, 0.0, 0.64):
        b.add_cyl((0.0, fy - 0.03, 0.72), (0.0, fy + 0.03, 0.72), 0.53, 0.53, mat="mn_steel_dark", bucket="frame", segs=24)
    # Impeller hub & 6 angled fan blades visible at -Y intake
    b.add_cyl((0.0, -0.70, 0.72), (0.0, -0.35, 0.72), 0.15, 0.15, mat="mn_steel_dark", bucket="frame", segs=14)
    for k in range(6):
        ang = (2.0 * math.pi * k) / 6.0
        b.add_box((0.28 * math.cos(ang), -0.56, 0.72 + 0.28 * math.sin(ang)), (0.30, 0.03, 0.11), mat="mn_steel_arch", bucket="fine", rot=(0.45, ang, 0.0))
    # Intake safety grille bars
    for gx in (-0.30, -0.15, 0.0, 0.15, 0.30):
        hh = math.sqrt(max(0.04, 0.46 * 0.46 - gx * gx))
        b.add_cyl((gx, -0.71, 0.72 - hh), (gx, -0.71, 0.72 + hh), 0.010, 0.010, mat="mn_steel_dark", bucket="fine", segs=6)

    # Side electric starter switchbox + green run light
    b.add_box((0.56, -0.25, 0.85), (0.22, 0.38, 0.46), mat="mn_steel_dark", bucket="frame")
    b.add_cyl((0.67, -0.25, 0.96), (0.70, -0.25, 0.96), 0.035, 0.035, mat="mn_emissive_green", bucket="raw", segs=10)

    # 3. Ribbed flexible corrugated yellow/orange air-duct hose snaking out the +Y outlet onto the floor!
    hose_pts = [
        (0.0, 0.68, 0.72), (0.02, 1.05, 0.66), (0.14, 1.45, 0.46),
        (0.32, 1.85, 0.34), (0.55, 2.28, 0.34), (0.72, 2.65, 0.34),
    ]
    b.add_corrugated_duct(hose_pts, radius=0.32, mat="mn_hazard_orange", ring_pitch=0.11, ring_amp=0.022, radial_segs=18, add_flanges=False)
    b.add_collider_box((0.0, 0.4, 0.7), (1.3, 2.6, 1.4))


def _build_cable_spool_rack(b: MineBuilder) -> None:
    """Industrial steel A-frame cable reel wound with thick black/orange power cable + junction box."""
    # Heavy welded base frame
    b.add_box((0.0, 0.0, 0.05), (1.55, 1.15, 0.10), mat="mn_steel_dark", bucket="frame")
    # Twin A-frame reel stanchions at X = ±0.56
    for sx in (-0.56, 0.56):
        b.add_strut((sx, -0.48, 0.08), (sx, 0.0, 0.92), w=0.08, h=0.08, mat="mn_steel_arch")
        b.add_strut((sx, +0.48, 0.08), (sx, 0.0, 0.92), w=0.08, h=0.08, mat="mn_steel_arch")
        b.add_cyl((sx - 0.05, 0.0, 0.92), (sx + 0.05, 0.0, 0.92), 0.11, 0.11, mat="mn_steel_dark", bucket="frame", segs=12)

    # Steel axle + hand crank handle + spoked twin cable drum flanges!
    b.add_cyl((-0.72, 0.0, 0.92), (0.76, 0.0, 0.92), 0.048, 0.048, mat="mn_chrome_rod", bucket="frame", segs=14)
    b.add_strut((0.76, 0.0, 0.92), (0.76, 0.0, 1.24), w=0.04, h=0.04, mat="mn_safety_yellow")
    b.add_cyl((0.76, 0.0, 1.24), (0.94, 0.0, 1.24), 0.028, 0.028, mat="mn_cable_black", bucket="fine", segs=10)
    for sx in (-0.42, 0.42):
        b.add_cyl((sx - 0.025, 0.0, 0.92), (sx + 0.025, 0.0, 0.92), 0.62, 0.62, mat="mn_safety_yellow", bucket="plate", segs=28)
        b.add_cyl((sx - 0.032, 0.0, 0.92), (sx + 0.032, 0.0, 0.92), 0.46, 0.46, mat="mn_steel_dark", bucket="frame", segs=24)

    # Multi-turn wound coils of thick armored black & high-vis orange power cable on the reel!
    for i, cx in enumerate(np.linspace(-0.35, 0.35, 13)):
        mat_c = "mn_cable_orange" if i % 3 == 0 else "mn_cable_black"
        b.add_cyl((float(cx) - 0.026, 0.0, 0.92), (float(cx) + 0.026, 0.0, 0.92), 0.50, 0.50, mat=mat_c, bucket="cable", segs=24)

    # Adjacent waterproof steel junction box mounted on frame + coiled jumper lead trailing to floor
    b.add_box((-0.62, -0.35, 0.44), (0.34, 0.38, 0.48), mat="mn_hazard_orange", bucket="plate")
    b.add_cyl((-0.62, -0.55, 0.55), (-0.62, -0.58, 0.55), 0.03, 0.03, mat="mn_emissive_amber", bucket="raw", segs=8)
    b.add_sagging_cable_bundle((0.0, -0.48, 0.58), (-0.52, -0.45, 0.32), sag=0.18, strands=2, radius=0.024, mats=("mn_cable_orange", "mn_cable_black"))
    b.add_collider_box((0.0, 0.0, 0.78), (1.6, 1.25, 1.56))


def _build_locker_gear_bench(b: MineBuilder) -> None:
    """Miners' changing/briefing bay lockers, EVA hard-hats, boot rack, bench & clipboard table."""
    # 1. Bank of 4 industrial vented steel lockers (2.2m W along X, against +Y wall)
    for k in range(4):
        lx = -0.825 + k * 0.55
        b.add_box((lx, 0.32, 1.05), (0.52, 0.56, 2.04), mat="mn_steel_arch", bucket="plate")
        # Door panel (3rd locker slightly ajar for lived-in storytelling!)
        door_rot = (0.0, 0.0, 0.42) if k == 2 else (0.0, 0.0, 0.0)
        dx = lx + (0.08 if k == 2 else 0.0)
        dy = 0.03 - (0.09 if k == 2 else 0.0)
        b.add_box((dx, dy, 1.05), (0.48, 0.04, 1.94), mat="mn_steel_dark" if k != 1 else "mn_olive_case", bucket="plate", rot=door_rot)
        # Vent louver slats + door handle
        for vz in (1.72, 1.78, 1.84, 0.24, 0.30):
            b.add_box((dx, dy - 0.025, vz), (0.32, 0.015, 0.022), mat="mn_steel_arch", bucket="fine", rot=door_rot)
        b.add_box((dx + 0.16, dy - 0.035, 1.08), (0.03, 0.04, 0.14), mat="mn_chrome_rod", bucket="fine", rot=door_rot)

    # 2. Weathered timber-slatted changing bench + steel legs + under-bench boot rack!
    for sx in (-0.85, 0.0, 0.85):
        b.add_box((sx, -0.45, 0.24), (0.07, 0.42, 0.44), mat="mn_steel_dark", bucket="frame")
    for sy in (-0.56, -0.45, -0.34):
        b.add_box((0.0, sy, 0.47), (2.15, 0.095, 0.045), mat="mn_lagging_wood", bucket="frame")
    # Pair of heavy work boots resting neatly on lower boot rack
    for bx in (-0.52, -0.34, 0.36, 0.54):
        b.add_cyl((bx, -0.45, 0.06), (bx, -0.45, 0.28), 0.06, 0.055, mat="mn_cable_black", bucket="frame", segs=10)
        b.add_box((bx, -0.52, 0.05), (0.11, 0.22, 0.08), mat="mn_cable_black", bucket="frame")

    # 3. Hanging EVA Hard-Hats with glowing headlamps perched on top of lockers & bench!
    for hx, hy, hz, hmat in [(-0.78, 0.30, 2.15, "mn_safety_yellow"), (0.28, 0.30, 2.15, "mn_hazard_orange"), (-0.75, -0.44, 0.56, "mn_safety_yellow")]:
        b.add_cyl((hx, hy, hz - 0.04), (hx, hy, hz + 0.10), 0.14, 0.10, mat=hmat, bucket="plate", segs=16)
        b.add_cyl((hx, hy - 0.03, hz - 0.05), (hx, hy - 0.03, hz - 0.02), 0.17, 0.16, mat=hmat, bucket="frame", segs=16)
        b.add_box((hx, hy - 0.13, hz + 0.03), (0.07, 0.04, 0.045), mat="mn_emissive_warm", bucket="raw")

    # 4. Compact side briefing clipboard table (right end: X = +1.38)
    b.add_box((1.38, 0.12, 0.92), (0.62, 0.72, 0.05), mat="mn_steel_arch", bucket="frame")
    for sx in (1.12, 1.64):
        for sy in (-0.18, 0.42):
            b.add_cyl((sx, sy, 0.0), (sx, sy, 0.90), 0.024, 0.024, mat="mn_steel_dark", bucket="frame", segs=8)
    # Illuminated briefing tablet & clipboard sitting on table
    b.add_box((1.36, 0.10, 0.96), (0.34, 0.42, 0.028), mat="mn_steel_dark", bucket="fine", rot=(0.0, 0.0, 0.18))
    b.add_box((1.36, 0.10, 0.976), (0.26, 0.34, 0.010), mat="mn_emissive_cyan", bucket="raw", rot=(0.0, 0.0, 0.18))

    b.add_collider_box((0.2, 0.0, 1.05), (2.9, 1.35, 2.1))


def _build_worklight_tripod(b: MineBuilder) -> None:
    """Rugged dual-LED caged floodlight on telescoping steel tripod with battery pack & coiled cable."""
    # 3 Splayed telescoping tripod legs + rubber feet + center brace collar
    for k in range(3):
        ang = (2.0 * math.pi * k) / 3.0 + math.pi / 6.0
        fx, fy = 0.56 * math.cos(ang), 0.56 * math.sin(ang)
        b.add_cyl((fx, fy, 0.02), (0.0, 0.0, 0.88), 0.024, 0.022, mat="mn_steel_dark", bucket="frame", segs=10)
        b.add_cyl((fx, fy, 0.0), (fx, fy, 0.05), 0.042, 0.036, mat="mn_cable_black", bucket="fine", segs=10)
        b.add_cyl((fx * 0.55, fy * 0.55, 0.44), (0.0, 0.0, 0.32), 0.015, 0.015, mat="mn_steel_arch", bucket="fine", segs=8)

    # Telescoping center mast (lower steel + upper chrome tube + twist locking collars)
    b.add_cyl((0.0, 0.0, 0.30), (0.0, 0.0, 1.28), 0.036, 0.034, mat="mn_safety_yellow", bucket="frame", segs=12)
    b.add_cyl((0.0, 0.0, 1.26), (0.0, 0.0, 1.92), 0.025, 0.024, mat="mn_chrome_rod", bucket="frame", segs=12)
    b.add_cyl((0.0, 0.0, 1.24), (0.0, 0.0, 1.32), 0.048, 0.048, mat="mn_steel_dark", bucket="fine", segs=12)

    # Cross T-bar yoke + Dual finned aluminum caged LED floodlight heads!
    b.add_box((0.0, 0.0, 1.94), (0.68, 0.06, 0.06), mat="mn_steel_dark", bucket="frame")
    for sx, yaw in ((-0.24, 0.14), (0.24, -0.14)):
        # U-yoke + finned die-cast housing
        b.add_box((sx, 0.0, 2.08), (0.30, 0.14, 0.24), mat="mn_safety_yellow", bucket="plate", rot=(0.12, 0.0, yaw))
        # Cooling fins on rear (+Y)
        for fz in (2.01, 2.06, 2.11, 2.16):
            b.add_box((sx, 0.08, fz), (0.26, 0.04, 0.016), mat="mn_steel_dark", bucket="fine", rot=(0.12, 0.0, yaw))
        # Glowing bright warm-white LED face (-Y) + protective wire cage bars
        b.add_box((sx, -0.075, 2.08), (0.24, 0.025, 0.18), mat="mn_emissive_warm", bucket="raw", rot=(0.12, 0.0, yaw))
        for cz in (2.03, 2.08, 2.13):
            b.add_box((sx, -0.095, cz), (0.28, 0.014, 0.012), mat="mn_steel_dark", bucket="fine", rot=(0.12, 0.0, yaw))

    # Rugged battery power pack resting beneath tripod + coiled orange power cord spiraling up mast!
    b.add_box((0.0, 0.12, 0.16), (0.34, 0.24, 0.28), mat="mn_hazard_orange", bucket="plate")
    b.add_box((0.0, 0.00, 0.24), (0.14, 0.02, 0.06), mat="mn_emissive_green", bucket="raw")
    coil_pts = []
    for i in range(28):
        t = i / 27.0
        ang = t * 5.0 * math.pi
        r_c = 0.065
        coil_pts.append(Vector((r_c * math.cos(ang), r_c * math.sin(ang), 0.30 + t * 1.62)))
    b.add_tube_path(coil_pts, radius=0.012, mat="mn_cable_orange", bucket="cable", radial_segs=8)
    b.add_collider_box((0.0, 0.0, 1.05), (1.0, 1.0, 2.15))


def _build_explosive_crate_stack(b: MineBuilder) -> None:
    """Armored yellow/olive mining charge cases, core-sample cylinders & heavy industrial pallet."""
    # 1. Heavy timber/steel industrial pallet (1.75m W x 1.35m D x 0.16m H)
    for sx in (-0.75, 0.0, 0.75):
        b.add_box((sx, 0.0, 0.06), (0.14, 1.32, 0.12), mat="mn_lagging_wood", bucket="frame")
    for sy in np.linspace(-0.58, 0.58, 7):
        b.add_box((0.0, float(sy), 0.14), (1.75, 0.14, 0.04), mat="mn_lagging_wood", bucket="frame")

    # 2. Stacked armored ribbed mining charge cases (olive & hazard yellow/orange) with steel latches!
    cases = [
        (-0.36, -0.20, 0.38, 0.88, 0.56, 0.44, "mn_olive_case", 0.04),
        (-0.36, +0.36, 0.34, 0.84, 0.48, 0.36, "mn_safety_yellow", -0.05),
        (-0.34, -0.16, 0.82, 0.82, 0.52, 0.42, "mn_safety_yellow", 0.09),
        (-0.38, -0.18, 1.18, 0.62, 0.42, 0.30, "mn_hazard_orange", -0.14),
    ]
    for cx, cy, cz, cw, cd, ch, mat_c, yaw in cases:
        b.add_box((cx, cy, cz), (cw, cd, ch), mat=mat_c, bucket="plate", rot=(0.0, 0.0, yaw))
        # Lid seam collar + protective corner bumpers + twin front latches
        b.add_box((cx, cy, cz + ch * 0.30), (cw + 0.03, cd + 0.03, 0.045), mat="mn_steel_dark", bucket="frame", rot=(0.0, 0.0, yaw))
        for lx in (-cw * 0.28, cw * 0.28):
            v = Matrix.Rotation(yaw, 4, "Z") @ Vector((lx, -cd * 0.52, ch * 0.25))
            b.add_box((cx + v.x, cy + v.y, cz + v.z), (0.06, 0.04, 0.11), mat="mn_chrome_rod", bucket="fine", rot=(0.0, 0.0, yaw))

    # 3. Steel Core-Sample Cylinder Rack on right half of pallet (6 brushed metal geological sample tubes!)
    b.add_box((0.46, 0.06, 0.30), (0.64, 0.92, 0.28), mat="mn_steel_dark", bucket="frame")
    for ix in range(2):
        for iy in range(3):
            sx = 0.30 + ix * 0.32
            sy = -0.24 + iy * 0.28
            b.add_cyl((sx, sy, 0.18), (sx, sy, 1.06), 0.085, 0.085, mat="mn_chrome_rod", bucket="plate", segs=16)
            b.add_cyl((sx, sy, 1.04), (sx, sy, 1.12), 0.095, 0.095, mat="mn_hazard_orange", bucket="frame", segs=16)
            b.add_cyl((sx, sy, 0.64), (sx, sy, 0.72), 0.090, 0.090, mat="mn_emissive_amber" if (ix + iy) % 2 == 0 else "mn_steel_dark", bucket="raw", segs=16)

    # Cargo lashing straps tying cases to the pallet
    for sx in (-0.58, -0.12):
        b.add_box((sx, -0.18, 0.62), (0.045, 0.62, 0.94), mat="mn_cable_black", bucket="fine")
    b.add_collider_box((0.0, 0.0, 0.66), (1.75, 1.35, 1.32))


# ===========================================================================
# Complete 30-Part Registry & Export API
# ===========================================================================
MINE_COMPONENTS: dict[str, dict[str, Any]] = {
    # Category 1: Cliff-Embedded Exterior & Terrain-Blending Collars (8 parts)
    "mn_cliff_portal_collar_8m": {
        "category": "1_exterior_cliff",
        "builder": _build_cliff_portal_collar_8m,
        "interior": False,
        "desc": "8m sculpted rock-cut cliff arch + bolted concrete/steel blast bulkhead",
    },
    "mn_cliff_retaining_wall_4m": {
        "category": "1_exterior_cliff",
        "builder": _build_cliff_retaining_wall_4m,
        "interior": False,
        "desc": "Battered brutalist concrete & I-beam rock-bolted cliff buttress (-4m skirt)",
    },
    "mn_cliff_vent_exhaust_4m": {
        "category": "1_exterior_cliff",
        "builder": _build_cliff_vent_exhaust_4m,
        "interior": False,
        "desc": "Rock-embedded circular armored mine exhaust fan louver & turbine blades",
    },
    "mn_cantilever_pad_12m": {
        "category": "1_exterior_cliff",
        "builder": _build_cantilever_pad_12m,
        "interior": False,
        "desc": "Cliff-anchored cantilevered 12m sci-fi landing pad (ZERO 'H', PAD 01)",
    },
    "mn_cliff_ore_hopper_8m": {
        "category": "1_exterior_cliff",
        "builder": _build_cliff_ore_hopper_8m,
        "interior": False,
        "desc": "Heavy steel ore dump chute & hopper jutting from sculpted cliff face",
    },
    "mn_conveyor_trestle_8m": {
        "category": "1_exterior_cliff",
        "builder": _build_conveyor_trestle_8m,
        "interior": False,
        "desc": "8m covered industrial ore conveyor belt truss with ore chunks & catwalk",
    },
    "mn_cliff_winch_crane": {
        "category": "1_exterior_cliff",
        "builder": _build_cliff_winch_crane,
        "interior": False,
        "desc": "Cliffside heavy hoist crane / jib gantry with hydraulic luffing rams",
    },
    "mn_rock_outcrop_skirt_8m": {
        "category": "1_exterior_cliff",
        "builder": _build_rock_outcrop_skirt_8m,
        "interior": False,
        "desc": "High-poly multi-octave fractured cliff rock face for terrain blending",
    },

    # Category 2: Navigable Modular Subterranean Tunnels (7 parts)
    "mn_tunnel_straight_4m": {
        "category": "2_subterranean_tunnels",
        "builder": _build_tunnel_straight_4m,
        "interior": True,
        "desc": "4m rock-cut steel-ribbed tunnel w/ lagging, vent duct, cables & rails",
    },
    "mn_tunnel_corner_L_4m": {
        "category": "2_subterranean_tunnels",
        "builder": _build_tunnel_corner_L_4m,
        "interior": True,
        "desc": "Navigable 90-deg rock-cut steel-ribbed tunnel elbow w/ junction box",
    },
    "mn_tunnel_junction_T_4m": {
        "category": "2_subterranean_tunnels",
        "builder": _build_tunnel_junction_T_4m,
        "interior": True,
        "desc": "Navigable 3-way T-junction chamber w/ cross-bracing & directional sign",
    },
    "mn_tunnel_blast_door_4m": {
        "category": "2_subterranean_tunnels",
        "builder": _build_tunnel_blast_door_4m,
        "interior": True,
        "desc": "Armored mine bulkhead w/ open parted blast doors (2.66m x 2.86m clear)",
    },
    "mn_tunnel_slope_ramp_8m": {
        "category": "2_subterranean_tunnels",
        "builder": _build_tunnel_slope_ramp_8m,
        "interior": True,
        "desc": "8m sloped descending/ascending mine ramp (3.6m rise) w/ grates & rails",
    },
    "mn_tunnel_alcove_bay_4m": {
        "category": "2_subterranean_tunnels",
        "builder": _build_tunnel_alcove_bay_4m,
        "interior": True,
        "desc": "Recessed rock-cut refuge bay w/ switchgear, drill rods & O2 cylinders",
    },
    "mn_tunnel_deadend_vein_4m": {
        "category": "2_subterranean_tunnels",
        "builder": _build_tunnel_deadend_vein_4m,
        "interior": True,
        "desc": "Active mining rock face w/ glowing crystalline ore veins & tripod drill",
    },

    # Category 3: Navigable Cavernous Underground Hall, Hangar & Control Room (9 parts)
    "mn_cavern_rib_arch_8m": {
        "category": "3_cavern_hall_control",
        "builder": _build_cavern_rib_arch_8m,
        "interior": True,
        "desc": "8m x 7.6m sculpted cave vault roof w/ riveted steel arch trusses & lights",
    },
    "mn_cavern_wall_rock_4m": {
        "category": "3_cavern_hall_control",
        "builder": _build_cavern_wall_rock_4m,
        "interior": True,
        "desc": "High-poly sculpted cavern rock wall w/ rock-bolted mesh & pipe risers",
    },
    "mn_cavern_floor_grate_4m": {
        "category": "3_cavern_hall_control",
        "builder": _build_cavern_floor_grate_4m,
        "interior": True,
        "desc": "4m x 4m industrial concrete + recessed steel trench floor slab",
    },
    "mn_catwalk_deck_4m": {
        "category": "3_cavern_hall_control",
        "builder": _build_catwalk_deck_4m,
        "interior": True,
        "desc": "Cantilevered perforated steel catwalk w/ kickplate, handrail & cable tray",
    },
    "mn_catwalk_stair_4m": {
        "category": "3_cavern_hall_control",
        "builder": _build_catwalk_stair_4m,
        "interior": True,
        "desc": "Industrial steel staircase climbing 3.6m (16 beveled treads + handrails)",
    },
    "mn_control_bay_window_4m": {
        "category": "3_cavern_hall_control",
        "builder": _build_control_bay_window_4m,
        "interior": True,
        "desc": "Armored elevated mine control-room overlook bay w/ canted glass windows",
    },
    "mn_control_console_desk": {
        "category": "3_cavern_hall_control",
        "builder": _build_control_console_desk,
        "interior": True,
        "desc": "Multi-screen mine ops console w/ holo-strata scanner, levers & chair",
    },
    "mn_ore_crusher_unit": {
        "category": "3_cavern_hall_control",
        "builder": _build_ore_crusher_unit,
        "interior": True,
        "desc": "Heavy industrial jaw ore crusher & vibrating screen w/ twin flywheels",
    },
    "mn_cavern_gantry_crane_8m": {
        "category": "3_cavern_hall_control",
        "builder": _build_cavern_gantry_crane_8m,
        "interior": True,
        "desc": "8m overhead cavern bridge crane on rails w/ trolley & forged hook",
    },

    # Category 4: Mine Equipment, Clutter & Storytelling Props (6 parts)
    "mn_ore_cart_loaded": {
        "category": "4_mine_props",
        "builder": _build_ore_cart_loaded,
        "interior": True,
        "desc": "Battered steel rail ore cart heaped w/ sculpted raw mineral rock chunks",
    },
    "mn_vent_blower_skid": {
        "category": "4_mine_props",
        "builder": _build_vent_blower_skid,
        "interior": True,
        "desc": "Portable yellow/steel tunnel air-scrubber turbine w/ flexible duct hose",
    },
    "mn_cable_spool_rack": {
        "category": "4_mine_props",
        "builder": _build_cable_spool_rack,
        "interior": True,
        "desc": "Industrial A-frame cable reel wound w/ armored cable + junction box",
    },
    "mn_locker_gear_bench": {
        "category": "4_mine_props",
        "builder": _build_locker_gear_bench,
        "interior": True,
        "desc": "Miners' changing/briefing bay lockers, EVA hard-hats, boots & bench",
    },
    "mn_worklight_tripod": {
        "category": "4_mine_props",
        "builder": _build_worklight_tripod,
        "interior": True,
        "desc": "Dual-LED caged floodlight on telescoping tripod w/ battery & coiled cord",
    },
    "mn_explosive_crate_stack": {
        "category": "4_mine_props",
        "builder": _build_explosive_crate_stack,
        "interior": True,
        "desc": "Armored yellow/olive charge cases, core-sample cylinders & pallet",
    },
}


def build_component(
    name: str,
    biome: str = "cinder",
    interior: bool | None = None,
) -> tuple[bpy.types.Object, bpy.types.Object | None, dict[str, Any]]:
    """Builds a single Tier-1 mine component and returns (visual_obj, col_obj, metadata)."""
    spec = MINE_COMPONENTS[name]
    use_int = spec["interior"] if interior is None else interior
    b = MineBuilder(name)
    spec["builder"](b)
    obj, col_obj = b.finish(biome=biome, interior=use_int)

    mesh = obj.data
    tris = len(mesh.loop_triangles)
    verts = len(mesh.vertices)
    coords = np.empty(verts * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", coords)
    coords = coords.reshape(-1, 3)
    bmin = coords.min(axis=0).tolist() if verts else [0.0, 0.0, 0.0]
    bmax = coords.max(axis=0).tolist() if verts else [0.0, 0.0, 0.0]
    size = [round(bmax[i] - bmin[i], 3) for i in range(3)]
    meta = {
        "name": name,
        "category": spec["category"],
        "interior_default": spec["interior"],
        "description": spec["desc"],
        "tris": int(tris),
        "verts": int(verts),
        "bounds_min": [round(float(x), 3) for x in bmin],
        "bounds_max": [round(float(x), 3) for x in bmax],
        "size": size,
        "materials": [m.name for m in mesh.materials if m is not None],
        "sockets": b.sockets,
        "glb": f"{name}.glb",
        "collision_glb": f"{name}_c.glb" if col_obj is not None else None,
    }
    return obj, col_obj, meta


def export_all_components(out_dir: str = MINE_OUT_DIR, biome: str = "cinder") -> dict[str, Any]:
    """Builds and exports all 30 visual GLBs, collision GLBs, and `mine_components.json`."""
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    manifest: dict[str, Any] = {
        "kit": "cliff_mine",
        "grid_m": GRID_M,
        "grid_h": GRID_H,
        "biome_default": biome,
        "count": len(MINE_COMPONENTS),
        "components": {},
    }
    total_tris = 0

    for idx, name in enumerate(MINE_COMPONENTS.keys(), 1):
        clear_scene()
        obj, col_obj, meta = build_component(name, biome=biome)
        export_glb(obj, os.path.join(out_dir, f"{name}.glb"))
        if col_obj is not None:
            export_glb(col_obj, os.path.join(out_dir, f"{name}_c.glb"))
        manifest["components"][name] = meta
        total_tris += meta["tris"]
        print(f"  [{idx:02d}/{len(MINE_COMPONENTS)}] {name:28s} | {meta['tris']:6d} tris | size={meta['size']}")

    manifest["total_tris"] = total_tris
    manifest["elapsed_s"] = round(time.time() - t0, 2)
    json_path = os.path.join(out_dir, "mine_components.json")
    with open(json_path, "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"[mine_components] Exported {len(MINE_COMPONENTS)} parts ({total_tris:,} tris) -> {out_dir}")
    return manifest


if __name__ == "__main__":
    export_all_components()
