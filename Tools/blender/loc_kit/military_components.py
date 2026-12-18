"""AAA High-Poly Nanite-Tier Military & Fortified Outpost Kit (`military_bunker`).

30 Modular High-Poly Tier-1 Components on SpaceGame's Universal `4.0 m x 3.6 m` Grid,
featuring brutalist poured-concrete sloped armor, recessed firing embrasures with blast
shutters, heavy hydraulic double-leaf blast airlocks, twin-barrel AA autocannon turrets,
phased-array radar towers, hardened sci-fi military starport pads (ZERO helicopter 'H'),
and 100% navigable multi-level modular bunker interiors.

Categories (30 parts):
  1. Brutalist Bunker Exterior & Fortifications (9 parts):
     - mil_bunker_wall_sloped_4m
     - mil_bunker_embrasure_4m
     - mil_bunker_blast_portal_4m
     - mil_bunker_corner_bastion_4m
     - mil_bunker_roof_armored_4m
     - mil_watchtower_head_4m
     - mil_trench_wall_hesco_4m
     - mil_trench_gate_check_8m
     - mil_foundation_revetment_4m
  2. Defense Turrets, Sensors & Starport (6 parts):
     - mil_aa_turret_emplacement
     - mil_radar_array_tower
     - mil_starport_pad_12m
     - mil_pad_blast_deflector_4m
     - mil_drop_pod_barracks_4m
     - mil_fuel_ammo_depot_skid
  3. Navigable Modular Bunker Interiors (9 parts):
     - mil_int_floor_armored_4m
     - mil_int_ribbed_ceiling_4m
     - mil_int_corridor_wall_4m
     - mil_int_bulkhead_door_4m
     - mil_int_stair_shaft_4m
     - mil_int_tactical_holo_table
     - mil_int_comms_console_bank
     - mil_int_armory_rack_4m
     - mil_int_barracks_bunk_4m
  4. Perimeter & Battlefield Storytelling Props (6 parts):
     - mil_sandbag_barricade
     - mil_comms_field_crate_stack
     - mil_spotlight_tripod_tower
     - mil_tank_trap_hedgehog
     - mil_medical_triage_cot
     - mil_perimeter_sensor_pylon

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

MIL_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "military_modular")

# Bevel bucket definitions for Nanite-ready hard-surface + sculpted military fabric/earthworks
MIL_BUCKETS: dict[str, tuple[float, int, float]] = {
    "sculpt": (0.0,    0, 62.0),  # Sandbags, gabion earthfill, blankets, EVA helmets (pure smooth)
    "cable":  (0.0,    0, 58.0),  # Coiled Bezier comms cables, braided hoses, razor-wire spirals
    "chunky": (0.032,  2, 24.0),  # Brutalist poured concrete armor walls, roofs, revetments
    "plate":  (0.015,  2, 24.0),  # Armored steel blast doors, turret housings, drop-pods, consoles
    "frame":  (0.008,  1, 26.0),  # I-beams, radar lattice trusses, handrails, gun barrels, wire cages
    "fine":   (0.0035, 1, 30.0),  # Hex bolts, tie-rod plugs, rifle details, switches, latches
    "raw":    (0.0,    0, 32.0),  # Ballistic glass, emissive lenses/screens, 3D holo contours, pad deck
}

# Semantic military material slots (dynamically layered via pbr_materials.py per planet biome)
MIL_SLOTS: list[str] = [
    "mil_concrete",          # Heavy brutalist poured reinforced concrete
    "mil_concrete_dark",     # Recessed tie-rod dimples, foundations, floor concrete
    "mil_armor_plate",       # Primary painted military armor steel (arctic slate / desert tan / basalt)
    "mil_armor_olive",       # Secondary tactical olive/field steel trim & ordnance crates
    "mil_steel_dark",        # Heavy gunmetal steel (barrels, tracks, bolts, blast door frames)
    "mil_steel_brushed",     # Brushed titanium / alloy panels, radar waveguides, ducts
    "mil_chrome_rod",        # Hydraulic piston chrome rods, weapon bolts, monitor stands
    "mil_grate_floor",       # Anti-slip industrial steel grating & exhaust pits
    "mil_hazard_yellow",     # Caution yellow handrails, floor stripes, hazard borders
    "mil_accent_orange",     # High-vis tactical amber-orange markings & hydraulic sleeves
    "mil_corrugated_rust",   # Weathered blast skirts, fuel skids, battered sheet panels
    "mil_canvas_bag",        # Sculpted sandbags, HESCO gabion burlap liners, cot slings
    "mil_earth_fill",        # Packed earth / gravel / frost fill inside HESCO gabions
    "mil_wood_crate",        # Weathered military ordnance pallet / timber bracing
    "mil_cable_black",       # Armored field comms cables & rubber bumper gaskets
    "mil_interior_wall",     # Painted bunker interior concrete/plaster panels
    "mil_med_white",         # Clean field medical crate / trauma unit white enamel
    "mil_pad_surface",       # Hardened sci-fi military landing pad (make_scifi_pad_material, ZERO 'H'!)
    "mil_glass_ballistic",   # Armored tinted ballistic glass (Shadow Ray transparent bypass!)
    "mil_emissive_amber",    # Tactical bunker amber beacons & perimeter flood strips
    "mil_emissive_warm",     # Interior caged overhead lights & searchlight beams
    "mil_emissive_cyan",     # Tactical holo-table projection & primary radar screens
    "mil_emissive_red",      # Aviation obstruction beacons, battle-alert lamps & armed indicators
    "mil_emissive_green",    # Operational clearance panels, bio-monitors & friend-foe LEDs
]
MIL_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(MIL_SLOTS)}

# Multi-biome planetary themes (exact same 30 high-poly meshes, radically distinct planetary identities!)
MIL_BIOMES: dict[str, dict[str, Any]] = {
    "vesper": {
        "display_name": "Bastion 7 — Vesper Arctic Firebase",
        "planet": "Vesper",
        "climate": "arctic",
        "climate_ext": 0.72,
        "climate_int": 0.06,
        "wealth": 0.55,
        "wear": 0.45,
        "concrete_tint": (0.60, 0.64, 0.70),
        "concrete_dark_tint": (0.36, 0.40, 0.45),
        "armor_tint": (0.34, 0.42, 0.50),
        "olive_tint": (0.34, 0.42, 0.36),
        "steel_dark_tint": (0.20, 0.23, 0.28),
        "brushed_tint": (0.68, 0.74, 0.80),
        "yellow_tint": (0.94, 0.68, 0.12),
        "orange_tint": (0.92, 0.42, 0.10),
        "rust_tint": (0.46, 0.42, 0.40),
        "canvas_tint": (0.62, 0.64, 0.66),
        "earth_base": "cliff_rock",
        "earth_tint": (0.58, 0.65, 0.74),
        "interior_tint": (0.54, 0.58, 0.62),
        "amber_color": (1.00, 0.58, 0.14),
        "warm_color": (1.00, 0.88, 0.68),
        "cyan_color": (0.14, 0.86, 1.00),
        "red_color": (1.00, 0.14, 0.06),
        "green_color": (0.16, 0.96, 0.42),
    },
    "kharis": {
        "display_name": "Outpost Redline — Kharis Desert Forward Base",
        "planet": "Kharis",
        "climate": "arid",
        "climate_ext": 0.64,
        "climate_int": 0.14,
        "wealth": 0.40,
        "wear": 0.62,
        "concrete_tint": (0.82, 0.72, 0.56),
        "concrete_dark_tint": (0.54, 0.46, 0.36),
        "armor_tint": (0.60, 0.52, 0.36),
        "olive_tint": (0.44, 0.44, 0.30),
        "steel_dark_tint": (0.28, 0.25, 0.22),
        "brushed_tint": (0.72, 0.66, 0.56),
        "yellow_tint": (0.90, 0.64, 0.14),
        "orange_tint": (0.86, 0.38, 0.12),
        "rust_tint": (0.64, 0.38, 0.24),
        "canvas_tint": (0.76, 0.64, 0.46),
        "earth_base": "desert_dirt",
        "earth_tint": (0.84, 0.64, 0.42),
        "interior_tint": (0.70, 0.64, 0.54),
        "amber_color": (1.00, 0.62, 0.18),
        "warm_color": (1.00, 0.88, 0.64),
        "cyan_color": (0.18, 0.88, 0.92),
        "red_color": (1.00, 0.16, 0.08),
        "green_color": (0.22, 0.94, 0.38),
    },
    "cinder": {
        "display_name": "Citadel Ash — Cinder Volcanic Garrison",
        "planet": "Cinder",
        "climate": "volcanic",
        "climate_ext": 0.70,
        "climate_int": 0.12,
        "wealth": 0.35,
        "wear": 0.68,
        "concrete_tint": (0.34, 0.33, 0.35),
        "concrete_dark_tint": (0.20, 0.20, 0.22),
        "armor_tint": (0.22, 0.24, 0.28),
        "olive_tint": (0.44, 0.22, 0.16),
        "steel_dark_tint": (0.15, 0.16, 0.18),
        "brushed_tint": (0.46, 0.48, 0.52),
        "yellow_tint": (0.94, 0.58, 0.08),
        "orange_tint": (0.96, 0.32, 0.06),
        "rust_tint": (0.50, 0.26, 0.18),
        "canvas_tint": (0.32, 0.30, 0.28),
        "earth_base": "cliff_rock",
        "earth_tint": (0.20, 0.19, 0.20),
        "interior_tint": (0.38, 0.38, 0.40),
        "amber_color": (1.00, 0.48, 0.08),
        "warm_color": (1.00, 0.76, 0.44),
        "cyan_color": (0.20, 0.82, 0.98),
        "red_color": (1.00, 0.12, 0.04),
        "green_color": (0.18, 0.92, 0.34),
    },
}


def get_mil_material(
    slot: str,
    biome: str = "vesper",
    interior: bool = False,
) -> bpy.types.Material:
    """Returns a cached biome-layered PBR material built via `loc_kit.pbr_materials`."""
    b = MIL_BIOMES[biome]
    scope = "int" if interior else "ext"
    mat_name = f"MIL_{biome}_{scope}_{slot}"
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    climate = b["climate"]
    clim_amt = b["climate_int"] if interior else b["climate_ext"]
    wealth = b["wealth"]
    wear = b["wear"]

    if slot == "mil_concrete":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist",
            tint=b["concrete_tint"], climate=climate, climate_amount=clim_amt * 0.92,
            wealth=wealth, wear=wear, uv_scale=0.38, triplanar=True,
            rough_bias=0.10, bump_strength=1.22,
        )
    if slot == "mil_concrete_dark":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist",
            tint=b["concrete_dark_tint"], climate=climate, climate_amount=clim_amt * 0.70,
            wealth=wealth * 0.85, wear=min(1.0, wear + 0.10), uv_scale=0.48, triplanar=True,
            rough_bias=0.14, bump_strength=1.25,
        )
    if slot == "mil_armor_plate":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=b["armor_tint"], climate=climate, climate_amount=clim_amt * 0.72,
            wealth=min(1.0, wealth + 0.14), wear=wear, uv_scale=0.55, triplanar=True,
            rough_bias=0.05, metallic_override=0.68, bump_strength=0.95,
        )
    if slot == "mil_armor_olive":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=b["olive_tint"], climate=climate, climate_amount=clim_amt * 0.60,
            wealth=min(1.0, wealth + 0.24), wear=wear * 0.85, uv_scale=0.65, triplanar=True,
            rough_bias=0.14, metallic_override=0.22, bump_strength=0.88,
        )
    if slot == "mil_steel_dark":
        return pbr.get_layered_material(
            mat_name, "dark_metal",
            tint=b["steel_dark_tint"], climate=climate, climate_amount=clim_amt * 0.55,
            wealth=wealth, wear=wear, uv_scale=0.65, triplanar=True,
            rough_bias=0.04, metallic_override=0.86, bump_strength=0.90,
        )
    if slot == "mil_steel_brushed":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=b["brushed_tint"], climate=climate, climate_amount=clim_amt * 0.40,
            wealth=min(1.0, wealth + 0.15), wear=wear * 0.75, uv_scale=0.70, triplanar=True,
            rough_bias=0.04, metallic_override=0.84, bump_strength=0.75,
        )
    if slot == "mil_chrome_rod":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=(0.90, 0.92, 0.96), climate=climate, climate_amount=0.04,
            wealth=0.90, wear=0.12, uv_scale=1.0, triplanar=True,
            rough_bias=-0.20, metallic_override=0.96, bump_strength=0.22,
        )
    if slot == "mil_grate_floor":
        return pbr.get_layered_material(
            mat_name, "rusty_grate",
            tint=(0.44, 0.46, 0.48), climate=climate, climate_amount=clim_amt * 0.55,
            wealth=wealth, wear=wear, uv_scale=0.95, triplanar=True,
            rough_bias=0.04, metallic_override=0.80, bump_strength=1.20,
        )
    if slot == "mil_hazard_yellow":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=b["yellow_tint"], climate=climate, climate_amount=clim_amt * 0.35,
            wealth=0.82, wear=wear * 0.75, uv_scale=0.65, triplanar=True,
            rough_bias=0.10, metallic_override=0.14, bump_strength=0.72,
        )
    if slot == "mil_accent_orange":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=b["orange_tint"], climate=climate, climate_amount=clim_amt * 0.35,
            wealth=0.82, wear=wear * 0.75, uv_scale=0.65, triplanar=True,
            rough_bias=0.10, metallic_override=0.16, bump_strength=0.72,
        )
    if slot == "mil_corrugated_rust":
        return pbr.get_layered_material(
            mat_name, "corrugated_rust",
            tint=b["rust_tint"], climate=climate, climate_amount=clim_amt * 0.72,
            wealth=wealth, wear=min(1.0, wear + 0.14), uv_scale=0.55, triplanar=True,
            rough_bias=0.10, bump_strength=1.18,
        )
    if slot == "mil_canvas_bag":
        return pbr.get_layered_material(
            mat_name, "canvas_tarp",
            tint=b["canvas_tint"], climate=climate, climate_amount=clim_amt * 0.75,
            wealth=wealth, wear=min(1.0, wear + 0.10), uv_scale=1.15, triplanar=True,
            rough_bias=0.12, metallic_override=0.0, bump_strength=1.15,
        )
    if slot == "mil_earth_fill":
        return pbr.get_layered_material(
            mat_name, b["earth_base"],
            tint=b["earth_tint"], climate=climate, climate_amount=clim_amt * 0.90,
            wealth=wealth, wear=wear, uv_scale=0.55, triplanar=True,
            rough_bias=0.16, metallic_override=0.0, bump_strength=1.35,
        )
    if slot == "mil_wood_crate":
        return pbr.get_layered_material(
            mat_name, "weathered_wood",
            tint=(0.56, 0.46, 0.34), climate=climate, climate_amount=clim_amt * 0.50,
            wealth=wealth, wear=wear, uv_scale=0.70, triplanar=True,
            rough_bias=0.12, metallic_override=0.0, bump_strength=1.10,
        )
    if slot == "mil_cable_black":
        return pbr.get_layered_material(
            mat_name, "dark_metal",
            tint=(0.08, 0.09, 0.10), climate=climate, climate_amount=clim_amt * 0.25,
            wealth=wealth, wear=wear * 0.5, uv_scale=1.4, triplanar=True,
            rough_bias=0.32, metallic_override=0.06, bump_strength=0.48,
        )
    if slot == "mil_interior_wall":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist",
            tint=b["interior_tint"], climate=climate, climate_amount=b["climate_int"] * 0.5,
            wealth=min(1.0, wealth + 0.12), wear=wear * 0.75, uv_scale=0.50, triplanar=True,
            rough_bias=0.08, bump_strength=0.95,
        )
    if slot == "mil_med_white":
        return pbr.get_layered_material(
            mat_name, "interior_plaster",
            tint=(0.86, 0.88, 0.90), climate=climate, climate_amount=b["climate_int"] * 0.3,
            wealth=0.75, wear=0.25, uv_scale=0.80, triplanar=True,
            rough_bias=-0.06, metallic_override=0.08, bump_strength=0.35,
        )
    if slot == "mil_pad_surface":
        return pbr.make_scifi_pad_material(mat_name, climate=climate, wealth=wealth)
    if slot == "mil_glass_ballistic":
        return pbr.get_glass_material(mat_name, tint=(0.68, 0.82, 0.90), roughness=0.06, ior=1.52)
    if slot == "mil_emissive_amber":
        return pbr.get_emissive_material(mat_name, b["amber_color"], strength=6.5)
    if slot == "mil_emissive_warm":
        return pbr.get_emissive_material(mat_name, b["warm_color"], strength=5.8)
    if slot == "mil_emissive_cyan":
        return pbr.get_emissive_material(mat_name, b["cyan_color"], strength=4.2)
    if slot == "mil_emissive_red":
        return pbr.get_emissive_material(mat_name, b["red_color"], strength=8.5)
    if slot == "mil_emissive_green":
        return pbr.get_emissive_material(mat_name, b["green_color"], strength=4.8)
    return pbr.get_layered_material(mat_name, "dark_metal", climate=climate, wealth=wealth)


# ---------------------------------------------------------------------------
# Fast Vectorized 3D Noise (For Sculpted Sandbags, Gabion Earthworks, Terrain)
# ---------------------------------------------------------------------------
def _hash3(ix: np.ndarray, iy: np.ndarray, iz: np.ndarray, seed: int) -> np.ndarray:
    n = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return n.astype(np.float64) / 4294967295.0


def eval_noise_3d(x: np.ndarray, y: np.ndarray, z: np.ndarray, seed: int = 19) -> np.ndarray:
    ix = np.floor(x).astype(np.int64)
    iy = np.floor(y).astype(np.int64)
    iz = np.floor(z).astype(np.int64)
    fx, fy, fz = x - ix, y - iy, z - iz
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


def eval_fbm_3d(pts: np.ndarray, seed: int = 19, scale: float = 0.5, octaves: int = 3) -> np.ndarray:
    out = np.zeros(len(pts), dtype=np.float64)
    amp = 0.55
    freq = scale
    for o in range(octaves):
        n = eval_noise_3d(pts[:, 0] * freq, pts[:, 1] * freq, pts[:, 2] * freq, seed + o * 17)
        out += (n * 2.0 - 1.0) * amp
        amp *= 0.5
        freq *= 2.08
    return out


# 5x7 crisp stencil bitmap font for 3D flush pad markings (e.g., "PAD 01" — NEVER "H"!)
_STENCIL_5X7: dict[str, list[str]] = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


# ---------------------------------------------------------------------------
# High-Poly Nanite-Tier MilBuilder
# ---------------------------------------------------------------------------
class MilBuilder:
    """High-poly brutalist concrete + armored steel + sculpted sandbag + Bezier cable builder."""

    def __init__(self, name: str, pad_uv_span: float | None = None):
        self.name = name
        self.pad_uv_span = pad_uv_span  # If set (e.g. 12.0), maps mil_pad_surface top UVs into [0..1]
        self.buckets: dict[str, bmesh.types.BMesh] = {}
        self.colliders: list[dict[str, Any]] = []
        self.sockets: list[dict[str, Any]] = []

    def _bm(self, bucket: str) -> bmesh.types.BMesh:
        bm = self.buckets.get(bucket)
        if bm is None:
            bm = bmesh.new()
            self.buckets[bucket] = bm
        return bm

    def add_socket(
        self,
        name: str,
        pos: tuple[float, float, float],
        direction: tuple[float, float, float],
        tag: str = "wall_edge",
    ) -> None:
        self.sockets.append({
            "name": name,
            "pos": [round(float(v), 4) for v in pos],
            "dir": [round(float(v), 4) for v in direction],
            "tag": tag,
        })

    def add_collider_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
    ) -> None:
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
        idx = MIL_SLOT_IDX[mat]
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
        m = (
            Matrix.Translation(Vector(center))
            @ Euler(rot, "XYZ").to_matrix().to_4x4()
            @ Matrix.Diagonal((sx, sy, sz, 1.0))
        )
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

    def add_tapered_prism(
        self,
        pts_bot: list[tuple[float, float]],
        pts_top: list[tuple[float, float]],
        z0: float,
        z1: float,
        mat: str,
        bucket: str = "chunky",
        matrix: Matrix | None = None,
    ) -> None:
        """Builds a battered/sloped brutalist concrete or armor hull solid between bottom & top polygons."""
        bm = self._bm(bucket)
        n = len(pts_bot)
        bot = [bm.verts.new(Vector((x, y, z0))) for x, y in pts_bot]
        top = [bm.verts.new(Vector((x, y, z1))) for x, y in pts_top]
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

    def add_extrude_yz(
        self,
        pts_yz: list[tuple[float, float]],
        x0: float,
        x1: float,
        mat: str,
        bucket: str = "chunky",
    ) -> None:
        """Extrudes a 2D (y, z) brutalist cross-section horizontally from x0 to x1."""
        bm = self._bm(bucket)
        n = len(pts_yz)
        v0 = [bm.verts.new(Vector((x0, y, z))) for y, z in pts_yz]
        v1 = [bm.verts.new(Vector((x1, y, z))) for y, z in pts_yz]
        faces = []
        try:
            faces.append(bm.faces.new(list(reversed(v0))))
        except ValueError:
            pass
        try:
            faces.append(bm.faces.new(v1))
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            try:
                faces.append(bm.faces.new([v0[i], v0[j], v1[j], v1[i]]))
            except ValueError:
                pass
        self._tag_faces(faces, mat)

    def add_cyl(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        r0: float,
        r1: float | None = None,
        mat: str = "mil_steel_dark",
        bucket: str = "frame",
        segs: int = 16,
        cap: bool = True,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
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
        mat: str = "mil_steel_dark",
        bucket: str = "frame",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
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
        mat: str = "mil_steel_dark",
        bucket: str = "plate",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 1e-5:
            return
        z_ax = d.normalized()
        up = Vector(up_hint)
        if abs(z_ax.dot(up.normalized())) > 0.96:
            up = Vector((1.0, 0.0, 0.0)) if abs(z_ax.x) < 0.8 else Vector((0.0, 1.0, 0.0))
        x_ax = up.cross(z_ax).normalized()
        y_ax = z_ax.cross(x_ax).normalized()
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
        mat: str = "mil_steel_dark",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        n = Vector(normal).normalized()
        for i in range(count):
            t = 0.5 if count == 1 else i / (count - 1)
            c = v0.lerp(v1, t)
            self.add_cyl(tuple(c), tuple(c + n * height), radius, radius, mat=mat, bucket="fine", segs=6)

    def add_tie_rod_dimples(
        self,
        positions: list[tuple[float, float, float]],
        normal: tuple[float, float, float],
        radius: float = 0.048,
    ) -> None:
        """Signature brutalist poured-concrete formwork tie-rod dimples + steel plug bosses."""
        n = Vector(normal).normalized()
        for pos in positions:
            c = Vector(pos)
            # Outer bevelled dark recess ring + inner steel tie-rod nut
            self.add_cyl(tuple(c - n * 0.015), tuple(c + n * 0.012), radius, radius * 0.78, mat="mil_concrete_dark", bucket="fine", segs=12)
            self.add_cyl(tuple(c + n * 0.008), tuple(c + n * 0.024), radius * 0.36, radius * 0.36, mat="mil_steel_dark", bucket="fine", segs=6)

    def add_hydraulic_ram(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        cyl_r: float = 0.075,
        rod_r: float = 0.042,
        mat_cyl: str = "mil_accent_orange",
        mat_rod: str = "mil_chrome_rod",
        mat_clevis: str = "mil_steel_dark",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 0.05:
            return
        u = d.normalized()
        mid_cyl = v0 + u * (L * 0.56)
        self.add_cyl(tuple(v0), tuple(v0 + u * 0.08), cyl_r * 1.18, cyl_r * 1.18, mat=mat_clevis, bucket="frame", segs=12)
        self.add_cyl(tuple(v0 + u * 0.06), tuple(mid_cyl), cyl_r, cyl_r, mat=mat_cyl, bucket="plate", segs=16)
        self.add_cyl(tuple(mid_cyl), tuple(mid_cyl + u * 0.06), cyl_r * 1.20, cyl_r * 1.12, mat=mat_clevis, bucket="frame", segs=16)
        self.add_cyl(tuple(mid_cyl + u * 0.04), tuple(v1 - u * 0.06), rod_r, rod_r, mat=mat_rod, bucket="frame", segs=14)
        self.add_cyl(tuple(v1 - u * 0.08), tuple(v1), cyl_r * 1.05, cyl_r * 1.05, mat=mat_clevis, bucket="frame", segs=12)

    def add_tube_path(
        self,
        points: list[Vector],
        radius: float,
        mat: str,
        bucket: str = "cable",
        radial_segs: int = 8,
        corrugate_amp: float = 0.0,
        corrugate_freq: float = 0.0,
        cap_ends: bool = True,
    ) -> None:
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
            if t.length < 1e-6:
                continue
            if prev_n is None:
                ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.9 else Vector((1.0, 0.0, 0.0))
                n = t.cross(ref).normalized()
            else:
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
        if cap_ends and len(rings) >= 2:
            try:
                faces.append(bm.faces.new(list(reversed(rings[0]))))
                faces.append(bm.faces.new(rings[-1]))
            except ValueError:
                pass
        self._tag_faces(faces, mat)

    def add_sagging_cable(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        sag: float = 0.22,
        strands: int = 2,
        radius: float = 0.020,
        mats: tuple[str, ...] = ("mil_cable_black", "mil_accent_orange"),
        segs: int = 14,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        chord = v1 - v0
        side = chord.cross(Vector((0.0, 0.0, 1.0)))
        side = side.normalized() if side.length > 1e-4 else Vector((1.0, 0.0, 0.0))
        for k in range(strands):
            frac = k - (strands - 1) * 0.5
            off = side * (frac * radius * 2.2)
            pts = []
            for i in range(segs + 1):
                t = i / segs
                p = v0.lerp(v1, t) + off
                p.z -= 4.0 * sag * (1.0 + 0.12 * k) * t * (1.0 - t)
                pts.append(p)
            self.add_tube_path(pts, radius=radius, mat=mats[k % len(mats)], bucket="cable", radial_segs=7)

    def add_razor_wire_coil(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        coil_radius: float = 0.28,
        turns: int = 11,
        wire_r: float = 0.011,
        mat: str = "mil_steel_brushed",
    ) -> None:
        """Sweeps a realistic 3D helical concertina razor-wire coil along p0 -> p1."""
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        L = axis.length
        if L < 0.1:
            return
        u = axis.normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(u.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        n = u.cross(ref).normalized()
        b = u.cross(n).normalized()
        steps = turns * 12
        pts = []
        for i in range(steps + 1):
            t = i / steps
            ang = t * turns * 2.0 * math.pi
            # Slight organic ellipse variation so coil looks like real tensioned concertina wire
            r = coil_radius * (0.94 + 0.06 * math.sin(ang * 2.3))
            p = v0.lerp(v1, t) + (n * math.cos(ang) + b * math.sin(ang)) * r
            pts.append(p)
        self.add_tube_path(pts, radius=wire_r, mat=mat, bucket="cable", radial_segs=5, cap_ends=False)
        # Longitudinal tensioning strands along top & bottom of coil
        for ang in (0.0, math.pi * 0.66, math.pi * 1.33):
            off = (n * math.cos(ang) + b * math.sin(ang)) * coil_radius
            self.add_cyl(tuple(v0 + off), tuple(v1 + off), wire_r * 0.85, wire_r * 0.85, mat="mil_steel_dark", bucket="fine", segs=5)

    def add_sculpted_sandbag(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float] = (0.64, 0.34, 0.17),
        rot_z: float = 0.0,
        seed: int = 1,
        mat: str = "mil_canvas_bag",
    ) -> None:
        """Builds a smooth high-poly pillowed military sandbag with pinched corners & organic slump."""
        bm = self._bm("sculpt")
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.5)
        verts = res["verts"]
        vset = set(verts)
        faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
        sx, sy, sz = size
        rot_m = Matrix.Rotation(rot_z, 3, "Z")
        c = Vector(center)
        pts = np.array([[v.co.x, v.co.y, v.co.z] for v in verts], dtype=np.float64)
        n_disp = eval_fbm_3d(pts * 3.5 + seed * 1.7, seed=seed, scale=1.0, octaves=2)
        for v, nv in zip(verts, n_disp):
            x, y, z = v.co.x, v.co.y, v.co.z
            # Flatten bottom slightly and pillow the middle, pinch longitudinal ends
            rx = x * sx
            ry = y * sy * (1.0 + 0.12 * (1.0 - min(1.0, (x * 2.0) ** 2)))
            rz = z * sz
            if z < 0.0:
                rz *= 0.82
            # Subtle organic fabric slump
            rz += float(nv) * 0.018
            ry += float(nv) * 0.014
            v.co = c + (rot_m @ Vector((rx, ry, rz)))
        self._tag_faces(faces, mat)

    def add_caged_lamp(
        self,
        pos: tuple[float, float, float],
        facing: tuple[float, float, float] = (0.0, 0.0, -1.0),
        mat_emissive: str = "mil_emissive_amber",
        scale: float = 1.0,
    ) -> None:
        c = Vector(pos)
        n = Vector(facing).normalized()
        quat = Vector((0.0, 0.0, 1.0)).rotation_difference(n)
        rx = quat @ Vector((1.0, 0.0, 0.0))
        ry = quat @ Vector((0.0, 1.0, 0.0))
        self.add_cyl(tuple(c), tuple(c + n * (0.07 * scale)), 0.13 * scale, 0.10 * scale, mat="mil_steel_dark", bucket="frame", segs=12)
        self.add_cyl(tuple(c + n * (0.06 * scale)), tuple(c + n * (0.10 * scale)), 0.105 * scale, 0.105 * scale, mat="mil_hazard_yellow", bucket="fine", segs=12)
        self.add_cyl(tuple(c + n * (0.09 * scale)), tuple(c + n * (0.21 * scale)), 0.078 * scale, 0.064 * scale, mat=mat_emissive, bucket="raw", segs=12)
        self.add_cyl(tuple(c + n * (0.21 * scale)), tuple(c + n * (0.23 * scale)), 0.096 * scale, 0.088 * scale, mat="mil_steel_dark", bucket="fine", segs=12)
        for k in range(4):
            ang = k * math.pi * 0.5 + math.pi * 0.25
            off = (rx * math.cos(ang) + ry * math.sin(ang)) * (0.094 * scale)
            self.add_cyl(tuple(c + n * (0.07 * scale) + off), tuple(c + n * (0.225 * scale) + off), 0.008 * scale, 0.008 * scale, mat="mil_steel_dark", bucket="fine", segs=5)

    def add_handrail(
        self,
        pts: list[tuple[float, float, float]],
        height: float = 1.04,
        kickplate: bool = True,
        mat_rail: str = "mil_hazard_yellow",
        mat_post: str = "mil_steel_dark",
    ) -> None:
        vecs = [Vector(p) for p in pts]
        for i in range(len(vecs) - 1):
            a, b = vecs[i], vecs[i + 1]
            L = (b - a).length
            if L < 0.05:
                continue
            self.add_cyl(tuple(a + Vector((0, 0, height))), tuple(b + Vector((0, 0, height))), 0.024, 0.024, mat=mat_rail, bucket="frame", segs=8)
            self.add_cyl(tuple(a + Vector((0, 0, height * 0.52))), tuple(b + Vector((0, 0, height * 0.52))), 0.018, 0.018, mat=mat_rail, bucket="frame", segs=8)
            if kickplate:
                mid = (a + b) * 0.5 + Vector((0, 0, 0.075))
                yaw = math.atan2(b.y - a.y, b.x - a.x)
                pitch = -math.atan2(b.z - a.z, math.hypot(b.x - a.x, b.y - a.y))
                self.add_box(tuple(mid), (L, 0.022, 0.13), mat=mat_rail, bucket="frame", rot=(0.0, pitch, yaw))
            n_posts = max(2, int(math.ceil(L / 1.25)) + 1)
            for k in range(n_posts):
                if i > 0 and k == 0:
                    continue
                p = a.lerp(b, k / (n_posts - 1))
                self.add_cyl(tuple(p), tuple(p + Vector((0, 0, height + 0.02))), 0.024, 0.024, mat=mat_post, bucket="frame", segs=8)
                self.add_box(tuple(p + Vector((0, 0, 0.018))), (0.09, 0.09, 0.036), mat=mat_post, bucket="fine")

    def add_stencil_text(
        self,
        text: str,
        origin_xy: tuple[float, float],
        z_top: float,
        pixel_m: float = 0.09,
        mat: str = "mil_hazard_yellow",
    ) -> None:
        """Adds crisp 3D flush stencil lettering on a horizontal surface (e.g. 'PAD 01')."""
        ox, oy = origin_xy
        cx = ox
        for ch in text.upper():
            glyph = _STENCIL_5X7.get(ch, _STENCIL_5X7[" "])
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    if bit == "1":
                        px = cx + gx * pixel_m
                        py = oy - gy * pixel_m
                        self.add_box((px, py, z_top + 0.004), (pixel_m * 0.94, pixel_m * 0.94, 0.008), mat=mat, bucket="raw")
            cx += 6.2 * pixel_m

    def add_pulse_rifle(
        self,
        base_pos: tuple[float, float, float],
        yaw: float = 0.0,
        vertical: bool = True,
    ) -> None:
        """High-poly tactical sci-fi military pulse rifle/carbine (receiver, shrouded barrel, optic, mag)."""
        c = Vector(base_pos)
        rot_m = Matrix.Rotation(yaw, 4, "Z")

        def xform(dx: float, dy: float, dz: float) -> tuple[float, float, float]:
            if vertical:
                v = rot_m @ Vector((dx, dy, dz))
            else:
                # Laid horizontally along X
                v = rot_m @ Vector((dz, dx, dy))
            return tuple(c + v)

        # Buttstock & recoil pad (Z = 0.0..0.28)
        self.add_box(xform(0.0, 0.0, 0.14), (0.045, 0.11, 0.28), mat="mil_armor_olive", bucket="fine", rot=(0, 0, yaw))
        self.add_box(xform(0.0, 0.0, 0.015), (0.048, 0.115, 0.03), mat="mil_cable_black", bucket="fine", rot=(0, 0, yaw))
        # Pistol grip & trigger guard
        self.add_box(xform(0.0, -0.075, 0.34), (0.036, 0.065, 0.13), mat="mil_cable_black", bucket="fine", rot=(0.25, 0, yaw))
        # Upper & lower machined receiver (Z = 0.28..0.68)
        self.add_box(xform(0.0, 0.015, 0.48), (0.056, 0.10, 0.40), mat="mil_steel_dark", bucket="fine", rot=(0, 0, yaw))
        self.add_box(xform(0.0, 0.055, 0.52), (0.046, 0.036, 0.34), mat="mil_armor_plate", bucket="fine", rot=(0, 0, yaw))
        # Curved box magazine protruding toward -Y
        self.add_box(xform(0.0, -0.105, 0.56), (0.034, 0.14, 0.075), mat="mil_steel_dark", bucket="fine", rot=(-0.18, 0, yaw))
        # Ventilated handguard / cooling shroud (Z = 0.68..0.96)
        self.add_box(xform(0.0, 0.025, 0.82), (0.052, 0.088, 0.28), mat="mil_armor_olive", bucket="fine", rot=(0, 0, yaw))
        # Heavy rifled barrel + compensator muzzle brake (Z = 0.90..1.14)
        self.add_cyl(xform(0.0, 0.025, 0.88), xform(0.0, 0.025, 1.12), 0.014, 0.014, mat="mil_steel_dark", bucket="fine", segs=10)
        self.add_cyl(xform(0.0, 0.025, 1.07), xform(0.0, 0.025, 1.15), 0.020, 0.018, mat="mil_chrome_rod", bucket="fine", segs=8)
        # Tactical holo-optic scope mounted on top Picatinny rail (+Y side)
        self.add_box(xform(0.0, 0.085, 0.52), (0.038, 0.048, 0.18), mat="mil_steel_dark", bucket="fine", rot=(0, 0, yaw))
        self.add_cyl(xform(0.0, 0.095, 0.44), xform(0.0, 0.095, 0.60), 0.022, 0.025, mat="mil_steel_dark", bucket="fine", segs=10)
        self.add_cyl(xform(0.0, 0.095, 0.595), xform(0.0, 0.095, 0.605), 0.018, 0.018, mat="mil_emissive_cyan", bucket="raw", segs=8)

    def add_eva_helmet(
        self,
        center: tuple[float, float, float],
        yaw: float = 0.0,
        scale: float = 1.0,
    ) -> None:
        """Sculpted armored military EVA tactical helmet with dark visor & comms ear-pods."""
        bm = self._bm("sculpt")
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.165 * scale)
        verts = res["verts"]
        vset = set(verts)
        faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
        rot_m = Matrix.Rotation(yaw, 3, "Z")
        c = Vector(center)
        for v in verts:
            x, y, z = v.co.x, v.co.y, v.co.z
            # Elongate slightly front-to-back, square jaw slightly
            y *= 1.12
            if z < -0.05 * scale:
                z *= 0.85
            v.co = c + (rot_m @ Vector((x, y, z)))
        self._tag_faces(faces, "mil_armor_olive")
        # Tinted armored visor faceplate facing -Y (in local helmet frame)
        v_off = rot_m @ Vector((0.0, -0.145 * scale, 0.015 * scale))
        self.add_box(tuple(c + v_off), (0.21 * scale, 0.08 * scale, 0.13 * scale), mat="mil_steel_dark", bucket="plate", rot=(0.12, 0.0, yaw))
        vis_glow = rot_m @ Vector((0.0, -0.182 * scale, 0.02 * scale))
        self.add_box(tuple(c + vis_glow), (0.16 * scale, 0.018 * scale, 0.065 * scale), mat="mil_emissive_amber", bucket="raw", rot=(0.12, 0.0, yaw))
        # Tactical headset ear pods & brow rail
        for sx in (-1.0, 1.0):
            eo = rot_m @ Vector((sx * 0.165 * scale, -0.01 * scale, -0.01 * scale))
            self.add_box(tuple(c + eo), (0.04 * scale, 0.09 * scale, 0.10 * scale), mat="mil_steel_dark", bucket="fine", rot=(0, 0, yaw))

    # -- Finalize Mesh: Bevels, Weighted Normals, UVs (preserving pad decal UVs!), Wear, Collision --
    def _apply_mod(self, obj, mod_type: str, **kwargs) -> None:
        mod = obj.modifiers.new(name=mod_type, type=mod_type)
        for k, v in kwargs.items():
            setattr(mod, k, v)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)

    def _project_uvs(self, mesh: bpy.types.Mesh) -> None:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        uv_layer = bm.loops.layers.uv.verify()
        pad_mat_indices = {
            i for i, m in enumerate(mesh.materials)
            if m is not None and m.name.endswith("mil_pad_surface")
        }
        pad_span = self.pad_uv_span or 12.0
        pad_half = pad_span * 0.5

        for f in bm.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            if f.material_index in pad_mat_indices and az >= ax and az >= ay:
                # Exact [0..1] planar UV mapping for make_scifi_pad_material() octagonal decal!
                for l in f.loops:
                    c = l.vert.co
                    u = (c.x + pad_half) / pad_span
                    v = (c.y + pad_half) / pad_span
                    l[uv_layer].uv = (u, v)
            else:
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

    def finish(
        self,
        biome: str = "vesper",
        interior: bool = False,
    ) -> tuple[bpy.types.Object, bpy.types.Object | None]:
        bucket_objs = []
        mats = [get_mil_material(s, biome=biome, interior=interior) for s in MIL_SLOTS]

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

            width, segs, angle = MIL_BUCKETS[kind]
            if width > 0.0:
                self._apply_mod(
                    obj, "BEVEL",
                    width=width, segments=segs, limit_method="ANGLE",
                    angle_limit=math.radians(angle), use_clamp_overlap=True, harden_normals=False,
                )
            obj.data.shade_smooth()
            if kind not in ("sculpt", "cable"):
                try:
                    obj.data.set_sharp_from_angle(angle=math.radians(angle if width == 0.0 else max(angle, 44.0)))
                except Exception:
                    pass
                self._apply_mod(obj, "WEIGHTED_NORMAL", keep_sharp=True, weight=65, mode="FACE_AREA")
            bucket_objs.append(obj)

        self.buckets.clear()
        if not bucket_objs:
            raise RuntimeError(f"MilBuilder '{self.name}' produced zero geometry")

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

        self._project_uvs(obj.data)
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
# CATEGORY 1: Brutalist Bunker Exterior & Fortifications (9 parts)
# ===========================================================================

def _build_bunker_wall_sloped_4m(b: MilBuilder) -> None:
    """Thick faceted brutalist concrete armor wall w/ tie-rod dimples, blast ribs & -4.0m burial skirt."""
    # Deep -4.0m burial skirt (flares outward slightly for rocky hillside anchoring)
    skirt_prof = [(-1.18, -4.0), (+0.22, -4.0), (+0.22, 0.0), (-0.98, 0.0)]
    b.add_extrude_yz(skirt_prof, -2.0, 2.0, mat="mil_concrete_dark", bucket="chunky")

    # Main sloped brutalist concrete monolith (Z = 0.0..3.60, exterior faces -Y, interior flush at +0.20)
    wall_prof = [
        (-0.96, 0.0), (+0.20, 0.0), (+0.20, 3.60),
        (-0.56, 3.60), (-0.64, 3.35), (-0.68, 2.25), (-0.88, 0.85),
    ]
    b.add_extrude_yz(wall_prof, -2.0, 2.0, mat="mil_concrete", bucket="chunky")

    # Faceted chamfered concrete armor relief panels on the battered exterior face
    for x in (-1.02, +1.02):
        b.add_box((x, -0.78, 1.52), (1.42, 0.16, 1.25), mat="mil_concrete", bucket="chunky", rot=(-0.11, 0.0, 0.0))
        b.add_box((x, -0.66, 2.75), (1.42, 0.14, 0.88), mat="mil_concrete", bucket="chunky", rot=(-0.05, 0.0, 0.0))

    # Horizontal concrete pour-seam reveal channels + base kick-plinth
    for z_seam, y_seam in ((0.90, -0.88), (2.20, -0.70), (3.32, -0.64)):
        b.add_box((0.0, y_seam, z_seam), (3.98, 0.09, 0.06), mat="mil_concrete_dark", bucket="frame")
    b.add_box((0.0, -0.96, 0.24), (4.0, 0.22, 0.48), mat="mil_concrete_dark", bucket="chunky")

    # Signature brutalist formwork tie-rod dimples across battered exterior panels
    dimples = []
    for x in (-1.42, -0.62, +0.62, +1.42):
        dimples.append((x, -0.84, 1.25))
        dimples.append((x, -0.79, 1.85))
        dimples.append((x, -0.72, 2.55))
        dimples.append((x, -0.70, 3.05))
    b.add_tie_rod_dimples(dimples, normal=(0.0, -1.0, 0.08), radius=0.044)

    # 3 Heavy bolted steel I-beam blast ribs climbing the battered exterior face!
    for x in (-1.86, 0.0, +1.86):
        b.add_ibeam((x, -1.02, -0.55), (x, -0.70, 3.55), depth=0.30, flange_w=0.22, up_hint=(1, 0, 0), mat="mil_armor_plate")
        # Foot anchor gusset & top blast coping bracket
        b.add_box((x, -1.04, 0.14), (0.34, 0.36, 0.28), mat="mil_steel_dark", bucket="plate")
        b.add_bolt_row((x - 0.11, -1.16, 0.30), (x + 0.11, -1.16, 0.30), 2, (0, 0, 1))
        for zb, yb in ((1.05, -0.94), (2.15, -0.84), (3.20, -0.74)):
            b.add_box((x, yb, zb), (0.30, 0.12, 0.26), mat="mil_steel_dark", bucket="frame")
            b.add_bolt_row((x - 0.09, yb - 0.06, zb), (x + 0.09, yb - 0.06, zb), 2, (0, -1, 0), radius=0.018)

    # Armored steel parapet lip coping & twin recessed drainage scuppers at base
    b.add_box((0.0, -0.22, 3.56), (4.0, 0.92, 0.12), mat="mil_armor_plate", bucket="plate")
    for x in (-1.02, +1.02):
        b.add_box((x, -1.04, 0.34), (0.34, 0.18, 0.18), mat="mil_steel_dark", bucket="frame")
        b.add_cyl((x, -1.16, 0.34), (x, -0.96, 0.38), 0.055, 0.055, mat="mil_corrugated_rust", bucket="frame", segs=10)

    # Finished interior face (+Y side) with vertical steel pilasters, kickboard & sector stripe
    b.add_box((0.0, 0.20, 0.16), (3.96, 0.08, 0.32), mat="mil_steel_dark", bucket="frame")
    b.add_box((0.0, 0.21, 1.32), (3.96, 0.03, 0.12), mat="mil_armor_olive", bucket="fine")
    b.add_box((0.0, 0.21, 1.24), (3.96, 0.03, 0.035), mat="mil_hazard_yellow", bucket="fine")
    for x in (-1.84, 0.0, +1.84):
        b.add_box((x, 0.18, 1.80), (0.20, 0.12, 3.52), mat="mil_armor_plate", bucket="plate")
    b.add_cyl((-1.95, 0.24, 2.85), (1.95, 0.24, 2.85), 0.042, 0.042, mat="mil_steel_dark", bucket="frame", segs=10)
    b.add_cyl((-1.95, 0.24, 2.72), (1.95, 0.24, 2.72), 0.026, 0.026, mat="mil_accent_orange", bucket="frame", segs=8)

    b.add_socket("left", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("right", (2.0, 0.0, 0.0), (1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("top", (0.0, 0.0, 3.6), (0.0, 0.0, 1.0), "tier")
    b.add_collider_box((0.0, -0.40, 1.8), (4.0, 1.25, 3.6))


def _build_bunker_embrasure_4m(b: MilBuilder) -> None:
    """Reinforced pillbox firing-slit wall w/ sloped visor, steel shutter hood & interior gun-mount shelf."""
    # Flush ground/floor sill (-0.12..0.0) so it snaps cleanly on both Storey 0 & elevated Storey 1 Watchtower!
    b.add_box((0.0, -0.38, -0.06), (4.0, 1.18, 0.12), mat="mil_concrete_dark", bucket="chunky")

    # Lower battered breastwork apron (Z = 0.0..1.22)
    low_prof = [(-0.98, 0.0), (+0.20, 0.0), (+0.20, 1.22), (-0.78, 1.22), (-0.90, 0.55)]
    b.add_extrude_yz(low_prof, -2.0, 2.0, mat="mil_concrete", bucket="chunky")
    # Stepped anti-ricochet armored sill apron sloping outward below the firing slit
    b.add_box((0.0, -0.62, 1.18), (2.72, 0.72, 0.12), mat="mil_steel_dark", bucket="plate", rot=(0.14, 0.0, 0.0))

    # Left & right thick chamfered pillbox concrete cheek piers flanking the 2.40m wide x 0.62m tall firing slit
    # Slit opening: X in [-1.20, +1.20], Z in [1.22, 1.84] (true eye-level clear lookout!)
    for sign in (-1.0, 1.0):
        x0, x1 = (sign * 1.22, sign * 2.0) if sign > 0 else (-2.0, -1.22)
        pier_prof = [(-0.84, 1.22), (+0.20, 1.22), (+0.20, 3.60), (-0.64, 3.60), (-0.74, 2.25)]
        b.add_extrude_yz(pier_prof, x0, x1, mat="mil_concrete", bucket="chunky")
        # Stepped angled anti-spall ricochet cheek plates inside embrasure throat!
        for step_i in range(3):
            ys = -0.78 + step_i * 0.28
            xs = sign * (1.30 - step_i * 0.08)
            b.add_box((xs, ys, 1.53), (0.14, 0.24, 0.62), mat="mil_armor_plate", bucket="plate")
        # Flanking steel reinforcement ribs & tie-rod dimples
        b.add_ibeam((sign * 1.84, -0.96, 0.0), (sign * 1.84, -0.72, 3.55), depth=0.28, flange_w=0.20, up_hint=(1, 0, 0), mat="mil_armor_plate")
        b.add_tie_rod_dimples([(sign * 1.56, -0.82, 0.65), (sign * 1.56, -0.74, 2.65)], normal=(0, -1, 0.08), radius=0.042)

    # Massive overhanging sloped concrete blast brow / visor above firing slit (Z = 1.84..3.60)
    brow_prof = [
        (-0.80, 1.84), (+0.20, 1.84), (+0.20, 3.60),
        (-0.56, 3.60), (-1.22, 2.60), (-1.24, 2.12), (-0.98, 1.88),
    ]
    b.add_extrude_yz(brow_prof, -2.0, 2.0, mat="mil_concrete", bucket="chunky")
    b.add_tie_rod_dimples([(-0.85, -1.04, 2.55), (0.0, -1.04, 2.55), (0.85, -1.04, 2.55)], normal=(0, -1, 0.35), radius=0.044)
    # Heavy bolted steel blast visor lip under concrete brow
    b.add_box((0.0, -1.06, 2.02), (3.45, 0.56, 0.14), mat="mil_armor_plate", bucket="plate", rot=(0.24, 0.0, 0.0))
    b.add_bolt_row((-1.45, -1.26, 2.08), (1.45, -1.26, 2.08), 7, (0, -0.96, 0.25), radius=0.022)

    # Heavy retracted armored steel blast shutter hood on vertical hydraulic guide rails!
    b.add_box((0.0, -0.78, 1.94), (2.52, 0.10, 0.34), mat="mil_steel_dark", bucket="plate")
    b.add_box((0.0, -0.84, 1.81), (2.46, 0.04, 0.08), mat="mil_hazard_yellow", bucket="fine")
    for sx in (-1.26, +1.26):
        b.add_box((sx, -0.76, 1.62), (0.10, 0.16, 1.05), mat="mil_steel_dark", bucket="frame")
        b.add_hydraulic_ram((sx, -0.82, 2.48), (sx, -0.82, 1.94), cyl_r=0.045, rod_r=0.026, mat_cyl="mil_accent_orange")

    # Interior firing deck: heavy steel gun-mount shelf, bipod rail, twin pintle socket & ammo tray (+Y side!)
    b.add_box((0.0, 0.36, 1.16), (2.68, 0.44, 0.10), mat="mil_steel_dark", bucket="plate")
    for bx in (-1.05, 0.0, +1.05):
        b.add_strut((bx, 0.20, 0.58), (bx, 0.52, 1.12), w=0.08, h=0.08, mat="mil_steel_dark", bucket="frame")
    # Center weapon pintle ring mount & bipod lock bar
    b.add_cyl((0.0, 0.38, 1.21), (0.0, 0.38, 1.32), 0.09, 0.07, mat="mil_steel_dark", bucket="frame", segs=14)
    b.add_cyl((0.0, 0.38, 1.30), (0.0, 0.38, 1.42), 0.038, 0.038, mat="mil_chrome_rod", bucket="fine", segs=12)
    b.add_cyl((-1.15, 0.50, 1.24), (1.15, 0.50, 1.24), 0.020, 0.020, mat="mil_steel_brushed", bucket="fine", segs=10)
    # Recessed ammo box on interior firing shelf + battle-alert red status lamp above slit
    b.add_box((-0.82, 0.36, 1.32), (0.34, 0.22, 0.22), mat="mil_armor_olive", bucket="frame")
    b.add_box((+0.82, 0.36, 1.32), (0.34, 0.22, 0.22), mat="mil_armor_olive", bucket="frame")
    b.add_caged_lamp((0.0, 0.22, 2.22), facing=(0.0, 1.0, -0.25), mat_emissive="mil_emissive_amber", scale=0.88)
    b.add_box((0.0, 0.21, 2.04), (2.62, 0.08, 0.12), mat="mil_steel_dark", bucket="frame")

    b.add_socket("left", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("right", (2.0, 0.0, 0.0), (1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("top", (0.0, 0.0, 3.6), (0.0, 0.0, 1.0), "tier")
    b.add_collider_box((0.0, -0.35, 0.60), (4.0, 1.15, 1.20))
    b.add_collider_box((0.0, -0.35, 2.75), (4.0, 1.15, 1.70))
    b.add_collider_box((-1.60, -0.35, 1.53), (0.80, 1.15, 0.64))
    b.add_collider_box((+1.60, -0.35, 1.53), (0.80, 1.15, 0.64))


def _build_bunker_blast_portal_4m(b: MilBuilder) -> None:
    """Heavy double-leaf armored blast door in NAVIGABLE OPEN position (2.30m W x 2.75m H clear!)."""
    # Deep foundation threshold burial apron (-2.5m..0.0) + walk-over steel grate deck
    b.add_box((0.0, -0.35, -1.35), (4.0, 1.50, 2.50), mat="mil_concrete_dark", bucket="chunky")
    b.add_box((0.0, -0.35, -0.04), (2.60, 1.48, 0.08), mat="mil_grate_floor", bucket="frame")
    b.add_box((0.0, -1.04, -0.015), (2.60, 0.14, 0.03), mat="mil_hazard_yellow", bucket="frame")
    b.add_box((0.0, +0.34, -0.015), (2.60, 0.14, 0.03), mat="mil_hazard_yellow", bucket="frame")

    # Massive battered concrete portal jamb piers flanking the 2.30m clear opening (X in [-1.15, +1.15])
    for sign in (-1.0, 1.0):
        x0, x1 = (sign * 1.18, sign * 2.0) if sign > 0 else (-2.0, -1.18)
        jamb_prof = [(-1.05, 0.0), (+0.26, 0.0), (+0.26, 3.60), (-0.72, 3.60), (-0.98, 1.20)]
        b.add_extrude_yz(jamb_prof, x0, x1, mat="mil_concrete", bucket="chunky")
        # Heavy chamfered armored steel portal throat liner & bolted frame
        b.add_box((sign * 1.24, -0.38, 1.44), (0.18, 1.28, 2.88), mat="mil_steel_dark", bucket="plate")
        b.add_box((sign * 1.38, -0.96, 1.45), (0.14, 0.14, 2.86), mat="mil_hazard_yellow", bucket="frame")
        b.add_bolt_row((sign * 1.54, -0.96, 0.45), (sign * 1.54, -0.84, 2.65), 6, (0, -1, 0), radius=0.022)

        # PARTED/OPEN thick armored steel blast door leaves recessed into outer tracks (edge at |X| = 1.16!)
        b.add_box((sign * 1.56, -0.58, 1.40), (0.80, 0.24, 2.74), mat="mil_armor_plate", bucket="plate")
        # Bevelled door ribs & heavy steel locking dogs visible along the parted leading edge!
        for zd in (0.45, 1.10, 1.75, 2.35):
            b.add_box((sign * 1.58, -0.71, zd), (0.68, 0.06, 0.14), mat="mil_steel_dark", bucket="frame")
            b.add_cyl((sign * 1.12, -0.58, zd), (sign * 1.24, -0.58, zd), 0.042, 0.042, mat="mil_chrome_rod", bucket="fine", segs=10)
        b.add_box((sign * 1.20, -0.72, 1.40), (0.09, 0.04, 2.64), mat="mil_hazard_yellow", bucket="fine")

        # Massive overhead hydraulic blast-door actuator rams (horizontal over doorway!)
        b.add_hydraulic_ram((sign * 1.88, -0.84, 3.08), (sign * 1.05, -0.84, 3.08), cyl_r=0.085, rod_r=0.048, mat_cyl="mil_accent_orange")
        # Flanking amber/red warning beacons & caged security lights
        b.add_caged_lamp((sign * 1.62, -0.92, 2.55), facing=(0.0, -0.92, -0.38), mat_emissive="mil_emissive_amber", scale=1.05)
        b.add_cyl((sign * 1.78, -0.76, 3.60), (sign * 1.78, -0.76, 3.82), 0.08, 0.07, mat="mil_steel_dark", bucket="frame", segs=10)
        b.add_cyl((sign * 1.78, -0.76, 3.82), (sign * 1.78, -0.76, 3.98), 0.065, 0.06, mat="mil_emissive_red", bucket="raw", segs=10)

    # Heavy reinforced concrete & steel lintel header above clear 2.75m opening (Z = 2.78..3.60)
    lintel_prof = [(-1.02, 2.78), (+0.26, 2.78), (+0.26, 3.60), (-0.72, 3.60), (-1.12, 3.12)]
    b.add_extrude_yz(lintel_prof, -2.0, 2.0, mat="mil_concrete", bucket="chunky")
    b.add_box((0.0, -0.38, 2.82), (2.60, 1.26, 0.16), mat="mil_steel_dark", bucket="plate")
    # Glowing green/amber overhead airlock clearance indicator bar
    b.add_box((0.0, -1.04, 2.88), (1.35, 0.12, 0.18), mat="mil_steel_dark", bucket="frame")
    b.add_box((0.0, -1.11, 2.88), (1.18, 0.03, 0.09), mat="mil_emissive_green", bucket="raw")
    # Armored cantilevered blast rain-hood brow
    b.add_box((0.0, -1.32, 3.44), (3.85, 0.92, 0.18), mat="mil_armor_plate", bucket="plate", rot=(0.14, 0.0, 0.0))
    for kx in (-1.55, 0.0, +1.55):
        b.add_strut((kx, -0.82, 3.04), (kx, -1.68, 3.38), w=0.10, h=0.12, mat="mil_steel_dark", bucket="frame")

    # Biometric access keypad, status LED & coiled intercom cable on right exterior jamb!
    b.add_box((1.55, -0.99, 1.38), (0.28, 0.12, 0.42), mat="mil_steel_dark", bucket="frame")
    b.add_box((1.55, -1.06, 1.46), (0.18, 0.02, 0.14), mat="mil_emissive_cyan", bucket="raw")
    b.add_box((1.55, -1.06, 1.28), (0.16, 0.03, 0.12), mat="mil_steel_brushed", bucket="fine")
    b.add_sagging_cable((1.55, -0.96, 1.60), (1.82, -0.86, 2.35), sag=0.12, strands=2, radius=0.016)

    b.add_socket("left", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("right", (2.0, 0.0, 0.0), (1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("portal_out", (0.0, -1.1, 0.0), (0.0, -1.0, 0.0), "door_portal")
    b.add_socket("portal_in", (0.0, +0.3, 0.0), (0.0, +1.0, 0.0), "door_portal")
    b.add_collider_box((-1.60, -0.38, 1.80), (0.80, 1.35, 3.60))
    b.add_collider_box((+1.60, -0.38, 1.80), (0.80, 1.35, 3.60))
    b.add_collider_box((0.0, -0.38, 3.22), (2.40, 1.35, 0.78))


def _build_bunker_corner_bastion_4m(b: MilBuilder) -> None:
    """Chamfered octagonal brutalist corner bunker pier w/ drainage chases, bumper armor & floodlight."""
    def oct_pts(r: float, ch: float) -> list[tuple[float, float]]:
        return [
            (-r + ch, -r), (r - ch, -r), (r, -r + ch), (r, r - ch),
            (r - ch, r), (-r + ch, r), (-r, r - ch), (-r, -r + ch),
        ]

    # Deep -4.0m burial foundation pier
    b.add_tapered_prism(oct_pts(1.48, 0.44), oct_pts(1.30, 0.40), -4.0, 0.0, mat="mil_concrete_dark", bucket="chunky")
    # Battered brutalist octagonal bastion shaft (Z = 0.0..3.60)
    b.add_tapered_prism(oct_pts(1.26, 0.40), oct_pts(1.06, 0.36), 0.0, 3.58, mat="mil_concrete", bucket="chunky")
    # Heavy overhanging crenellated concrete parapet cap (Z = 3.55..4.18)
    b.add_tapered_prism(oct_pts(1.06, 0.35), oct_pts(1.24, 0.40), 3.52, 3.85, mat="mil_concrete", bucket="chunky")
    b.add_prism(oct_pts(1.24, 0.40), 3.85, 4.18, mat="mil_concrete", bucket="chunky")
    b.add_prism(oct_pts(1.12, 0.35), 4.15, 4.24, mat="mil_armor_plate", bucket="plate")

    # Armored steel vertical corner bumper plates, bolts & drainage chases on the 4 chamfered faces
    for ang_deg in (45.0, 135.0, 225.0, 315.0):
        ang = math.radians(ang_deg)
        nx, ny = math.cos(ang), math.sin(ang)
        # Vertical drainage chase channel + armored bumper ribs
        for zb, r_at in ((0.65, 1.10), (1.75, 1.04), (2.85, 0.98)):
            b.add_box((nx * r_at, ny * r_at, zb), (0.64, 0.10, 0.72), mat="mil_armor_plate", bucket="plate", rot=(0.0, 0.0, ang + math.pi * 0.5))
            b.add_bolt_row(
                (nx * (r_at + 0.05) - ny * 0.22, ny * (r_at + 0.05) + nx * 0.22, zb),
                (nx * (r_at + 0.05) + ny * 0.22, ny * (r_at + 0.05) - nx * 0.22, zb),
                3, (nx, ny, 0.0), radius=0.022,
            )
        # Vertical recessed drainage chase pipe along chamfer seam
        b.add_cyl((nx * 1.15, ny * 1.15, -0.40), (nx * 1.02, ny * 1.02, 3.52), 0.055, 0.055, mat="mil_steel_dark", bucket="frame", segs=10)

    # Exterior inspection ladder rungs on +X face
    for zr in np.linspace(0.45, 3.45, 9):
        b.add_cyl((1.16, -0.22, float(zr)), (1.16, +0.22, float(zr)), 0.016, 0.016, mat="mil_steel_dark", bucket="fine", segs=6)
    for sy in (-0.22, +0.22):
        b.add_cyl((1.14, sy, 0.30), (1.06, sy, 3.65), 0.020, 0.020, mat="mil_steel_dark", bucket="frame", segs=6)

    # Corner articulated twin floodlight mast & glowing aviation beacon on parapet
    b.add_cyl((-0.78, -0.78, 4.18), (-0.78, -0.78, 5.18), 0.055, 0.048, mat="mil_steel_dark", bucket="frame", segs=10)
    b.add_box((-0.78, -0.78, 5.14), (0.62, 0.14, 0.10), mat="mil_steel_dark", bucket="frame", rot=(0, 0, math.radians(-45)))
    for off in (-0.20, +0.20):
        fx = -0.78 + off * 0.707
        fy = -0.78 - off * 0.707
        b.add_box((fx, fy, 5.26), (0.26, 0.20, 0.22), mat="mil_armor_plate", bucket="plate", rot=(0.35, 0.0, math.radians(-45)))
        b.add_box((fx - 0.07, fy - 0.07, 5.24), (0.20, 0.04, 0.16), mat="mil_emissive_warm", bucket="raw", rot=(0.35, 0.0, math.radians(-45)))
    b.add_cyl((+0.72, +0.72, 4.18), (+0.72, +0.72, 4.62), 0.06, 0.05, mat="mil_steel_dark", bucket="frame", segs=10)
    b.add_cyl((+0.72, +0.72, 4.62), (+0.72, +0.72, 4.78), 0.055, 0.05, mat="mil_emissive_red", bucket="raw", segs=10)

    b.add_socket("top", (0.0, 0.0, 3.6), (0.0, 0.0, 1.0), "tier")
    b.add_collider_box((0.0, 0.0, 2.0), (2.4, 2.4, 4.2))


def _build_bunker_roof_armored_4m(b: MilBuilder) -> None:
    """Ribbed concrete blast-proof roof slab w/ recessed armored NBC vent hatches, parapet & tie-downs."""
    # Main reinforced blast concrete slab (4.0m x 4.0m, Z = 0.0..0.46)
    b.add_box((0.0, 0.0, 0.23), (4.0, 4.0, 0.46), mat="mil_concrete", bucket="chunky")
    # Heavy cast-concrete stiffening blast ribs crisscrossing top deck
    for x in (-1.82, 0.0, +1.82):
        b.add_box((x, 0.0, 0.56), (0.36, 4.0, 0.22), mat="mil_concrete", bucket="chunky")
    for y in (-1.82, 0.0, +1.82):
        b.add_box((0.0, y, 0.56), (4.0, 0.36, 0.22), mat="mil_concrete", bucket="chunky")
    # Chamfered perimeter concrete parapet curbs
    for sign in (-1.0, 1.0):
        b.add_box((0.0, sign * 1.84, 0.72), (4.0, 0.32, 0.24), mat="mil_concrete_dark", bucket="chunky")
        b.add_box((sign * 1.84, 0.0, 0.72), (0.32, 3.40, 0.24), mat="mil_concrete_dark", bucket="chunky")

    # Recessed armored circular NBC blast-valve exhaust hatch in NW quadrant (-0.92, +0.92)
    b.add_cyl((-0.92, 0.92, 0.44), (-0.92, 0.92, 0.76), 0.58, 0.54, mat="mil_steel_dark", bucket="plate", segs=18)
    b.add_cyl((-0.92, 0.92, 0.76), (-0.92, 0.92, 0.94), 0.64, 0.44, mat="mil_armor_plate", bucket="plate", segs=18)
    for k in range(8):
        ang = k * math.pi * 0.25
        px, py = -0.92 + 0.48 * math.cos(ang), 0.92 + 0.48 * math.sin(ang)
        b.add_cyl((px, py, 0.74), (px, py, 0.80), 0.022, 0.022, mat="mil_steel_dark", bucket="fine", segs=6)

    # Rectangular armored louvered ventilation hood in SE quadrant (+0.92, -0.92)
    b.add_box((0.92, -0.92, 0.64), (1.16, 1.04, 0.42), mat="mil_armor_plate", bucket="plate")
    b.add_box((0.92, -0.92, 0.88), (1.26, 1.12, 0.10), mat="mil_steel_dark", bucket="plate")
    for k in range(5):
        zl = 0.50 + k * 0.072
        b.add_box((0.92, -1.45, zl), (0.96, 0.07, 0.036), mat="mil_steel_dark", bucket="fine", rot=(0.45, 0, 0))

    # Heavy bolted steel inspection hatch in SW quadrant (-0.92, -0.92) + tie-down rings at 4 corners
    b.add_box((-0.92, -0.92, 0.52), (1.02, 1.02, 0.14), mat="mil_steel_dark", bucket="plate")
    b.add_box((-0.92, -0.92, 0.60), (0.86, 0.86, 0.06), mat="mil_armor_olive", bucket="plate")
    b.add_bolt_row((-1.32, -1.32, 0.60), (-0.52, -1.32, 0.60), 4, (0, 0, 1), radius=0.018)
    b.add_bolt_row((-1.32, -0.52, 0.60), (-0.52, -0.52, 0.60), 4, (0, 0, 1), radius=0.018)
    for sx in (-1.45, +1.45):
        for sy in (-1.45, +1.45):
            b.add_box((sx, sy, 0.50), (0.22, 0.22, 0.08), mat="mil_steel_dark", bucket="frame")
            b.add_cyl((sx - 0.06, sy, 0.57), (sx + 0.06, sy, 0.57), 0.026, 0.026, mat="mil_hazard_yellow", bucket="fine", segs=8)

    # Armored roof conduit run & junction box
    b.add_cyl((-1.95, 0.24, 0.54), (1.95, 0.24, 0.54), 0.045, 0.045, mat="mil_steel_dark", bucket="frame", segs=10)
    b.add_cyl((-1.95, 0.36, 0.54), (1.95, 0.36, 0.54), 0.032, 0.032, mat="mil_accent_orange", bucket="frame", segs=8)

    b.add_socket("bottom", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "tier")
    b.add_socket("top", (0.0, 0.0, 0.85), (0.0, 0.0, 1.0), "roof_mount")
    b.add_collider_box((0.0, 0.0, 0.42), (4.0, 4.0, 0.84))


def _build_watchtower_head_4m(b: MilBuilder) -> None:
    """Cantilevered 360-deg armored command/watchtower cupola w/ angled ballistic glass slits & searchlight.

    Navigable interior! Rear (+Y) wall has an open 2.2m x 2.65m doorway so player walks right inside from
    the 2nd-floor bunker overlook and looks out 270 degrees over the outpost through canted ballistic glass!
    """
    # Base floor deck (4.0m x 4.0m at Z = 0.0, thick canted under-belly tapering down to Z = -0.52)
    b.add_box((0.0, 0.0, -0.14), (4.0, 4.0, 0.28), mat="mil_concrete_dark", bucket="chunky")
    for sx in (-1.65, +1.65):
        for sy in (-1.75, +1.20):
            b.add_ibeam((sx * 0.72, sy * 0.72, -0.82), (sx * 1.15, sy * 1.15, -0.05), depth=0.22, flange_w=0.16, mat="mil_steel_dark")

    # Cantilevered outward-canted armored lower breastwork walls on South (-Y), West (-X), East (+X) (Z = 0.0..1.18)
    # South wall (-Y)
    b.add_tapered_prism(
        [(-2.05, -2.05), (2.05, -2.05), (1.80, -1.70), (-1.80, -1.70)],
        [(-2.36, -2.36), (2.36, -2.36), (1.96, -1.92), (-1.96, -1.92)],
        0.0, 1.20, mat="mil_concrete", bucket="chunky",
    )
    # West wall (-X)
    b.add_tapered_prism(
        [(-2.05, -2.05), (-1.80, -1.70), (-1.80, 1.85), (-2.05, 2.00)],
        [(-2.36, -2.36), (-1.96, -1.92), (-1.96, 1.85), (-2.30, 2.00)],
        0.0, 1.20, mat="mil_concrete", bucket="chunky",
    )
    # East wall (+X)
    b.add_tapered_prism(
        [(1.80, -1.70), (2.05, -2.05), (2.05, 2.00), (1.80, 1.85)],
        [(1.96, -1.92), (2.36, -2.36), (2.30, 2.00), (1.96, 1.85)],
        0.0, 1.20, mat="mil_concrete", bucket="chunky",
    )
    # Rear North (+Y) wall piers flanking a wide 2.30m x 2.75m OPEN entry portal
    for sign in (-1.0, 1.0):
        b.add_box((sign * 1.62, 1.92, 1.78), (0.86, 0.32, 3.56), mat="mil_concrete", bucket="chunky")
    b.add_box((0.0, 1.92, 3.16), (2.40, 0.34, 0.84), mat="mil_concrete", bucket="chunky")

    # Heavy canted armored steel window mullions & wrap-around angled ballistic glass observation slits (Z = 1.20..2.35)!
    # 8 Heavy canted mullions supporting the cantilevered roof hood
    mullion_pts = [
        (-2.22, -2.22), (-0.78, -2.26), (+0.78, -2.26), (+2.22, -2.22),
        (-2.24, -0.45), (-2.20, +1.25), (+2.24, -0.45), (+2.20, +1.25),
    ]
    for mx, my in mullion_pts:
        b.add_strut((mx, my, 1.16), (mx * 1.07, my * 1.07, 2.42), w=0.16, h=0.20, mat="mil_steel_dark", bucket="plate")
        b.add_box((mx * 1.03, my * 1.03, 1.78), (0.12, 0.12, 1.18), mat="mil_armor_plate", bucket="frame")

    # Canted ballistic glass panes (angled outward 12 deg to kill glare & deflect rounds)
    b.add_box((0.0, -2.24, 1.78), (4.20, 0.04, 1.18), mat="mil_glass_ballistic", bucket="raw", rot=(-0.18, 0.0, 0.0))
    b.add_box((-2.22, -0.20, 1.78), (0.04, 3.85, 1.18), mat="mil_glass_ballistic", bucket="raw", rot=(0.0, +0.18, 0.0))
    b.add_box((+2.22, -0.20, 1.78), (0.04, 3.85, 1.18), mat="mil_glass_ballistic", bucket="raw", rot=(0.0, -0.18, 0.0))

    # Massive cantilevered armored roof visor overhang (Z = 2.38..3.52)
    b.add_tapered_prism(
        [(-2.62, -2.62), (2.62, -2.62), (2.52, 2.08), (-2.52, 2.08)],
        [(-2.32, -2.32), (2.32, -2.32), (2.20, 2.02), (-2.20, 2.02)],
        2.38, 3.38, mat="mil_armor_plate", bucket="chunky",
    )
    b.add_box((0.0, -0.20, 3.44), (4.40, 4.10, 0.18), mat="mil_concrete", bucket="chunky")

    # Interior console ledge wrapping under the observation windows + amber tactical interior light
    b.add_box((0.0, -1.78, 1.12), (3.55, 0.44, 0.10), mat="mil_steel_dark", bucket="plate")
    b.add_box((0.0, -1.80, 1.19), (1.35, 0.24, 0.06), mat="mil_emissive_cyan", bucket="raw")
    b.add_caged_lamp((0.0, -0.25, 2.42), facing=(0.0, 0.0, -1.0), mat_emissive="mil_emissive_amber", scale=0.95)

    # Roof-mounted articulated armored searchlight, spinning mini radar radome & twin whip comms antennas!
    # Searchlight pedestal (front-left)
    b.add_cyl((-1.35, -1.45, 3.52), (-1.35, -1.45, 4.05), 0.14, 0.11, mat="mil_steel_dark", bucket="frame", segs=12)
    b.add_cyl((-1.35, -1.65, 4.12), (-1.35, -1.18, 4.22), 0.26, 0.22, mat="mil_armor_plate", bucket="plate", segs=16)
    b.add_cyl((-1.35, -1.67, 4.12), (-1.35, -1.64, 4.12), 0.22, 0.22, mat="mil_emissive_warm", bucket="raw", segs=16)
    # Mini IFF radar scanner & mast (center-right)
    b.add_cyl((0.85, -0.65, 3.52), (0.85, -0.65, 4.45), 0.16, 0.12, mat="mil_steel_dark", bucket="frame", segs=12)
    b.add_box((0.85, -0.65, 4.60), (1.55, 0.22, 0.26), mat="mil_armor_plate", bucket="plate", rot=(0, 0, 0.35))
    b.add_cyl((0.85, -0.65, 4.74), (0.85, -0.65, 4.92), 0.06, 0.05, mat="mil_emissive_red", bucket="raw", segs=10)
    # Twin tall whip comms antennas
    for ax, ay, h_ant in ((-1.75, 1.45, 3.6), (+1.75, 1.45, 2.8)):
        b.add_cyl((ax, ay, 3.52), (ax, ay, 3.52 + h_ant), 0.032, 0.008, mat="mil_steel_brushed", bucket="fine", segs=8)

    b.add_socket("bottom", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "tier")
    b.add_socket("rear_door", (0.0, 2.0, 0.0), (0.0, 1.0, 0.0), "door_portal")
    b.add_collider_box((0.0, -2.10, 1.75), (4.4, 0.65, 3.5))
    b.add_collider_box((-2.10, 0.0, 1.75), (0.65, 4.2, 3.5))
    b.add_collider_box((+2.10, 0.0, 1.75), (0.65, 4.2, 3.5))
    b.add_collider_box((0.0, 0.0, 3.00), (4.6, 4.4, 1.0))


def _build_trench_wall_hesco_4m(b: MilBuilder) -> None:
    """Fortified perimeter blast wall w/ concrete Jersey barriers, HESCO wire-mesh gabions & razor-wire top."""
    # Deep ground anchor footing (-1.5m..0.0)
    b.add_box((0.0, 0.0, -0.75), (4.0, 1.55, 1.50), mat="mil_concrete_dark", bucket="chunky")

    # Front concrete Jersey blast barrier curb (-Y side)
    jersey_prof = [(-0.88, 0.0), (-0.18, 0.0), (-0.28, 1.02), (-0.54, 1.02), (-0.70, 0.42)]
    b.add_extrude_yz(jersey_prof, -2.0, 2.0, mat="mil_concrete", bucket="chunky")
    b.add_box((0.0, -0.72, 0.52), (3.96, 0.04, 0.14), mat="mil_hazard_yellow", bucket="fine")

    # 3 Stacked HESCO earthwork gabion baskets (wire-mesh steel grid + canvas liner + sculpted earth crown!)
    for gx in (-1.32, 0.0, +1.32):
        # Burlap geotextile fabric liner inside basket
        b.add_box((gx, 0.22, 1.12), (1.22, 1.06, 2.18), mat="mil_canvas_bag", bucket="plate")
        # Sculpted heaped earth/gravel/snow fill protruding naturally above basket rim!
        bm = b._bm("sculpt")
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.58)
        verts = res["verts"]
        vset = set(verts)
        faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
        pts = np.array([[v.co.x, v.co.y, v.co.z] for v in verts], dtype=np.float64)
        nv = eval_fbm_3d(pts * 2.8 + gx * 3.1, seed=71 + int(gx * 10), scale=1.0, octaves=2)
        for v, dn in zip(verts, nv):
            v.co = Vector((
                gx + v.co.x * 1.08,
                0.22 + v.co.y * 0.92,
                2.16 + max(-0.18, v.co.z * 0.34) + float(dn) * 0.06,
            ))
        b._tag_faces(faces, "mil_earth_fill")

        # True 3D galvanized welded steel wire-mesh gabion cage bars!
        for z_bar in np.linspace(0.18, 2.18, 7):
            b.add_cyl((gx - 0.63, -0.33, float(z_bar)), (gx + 0.63, -0.33, float(z_bar)), 0.012, 0.012, mat="mil_steel_brushed", bucket="fine", segs=6)
            b.add_cyl((gx - 0.63, +0.77, float(z_bar)), (gx + 0.63, +0.77, float(z_bar)), 0.012, 0.012, mat="mil_steel_brushed", bucket="fine", segs=6)
        for x_bar in np.linspace(gx - 0.60, gx + 0.60, 5):
            b.add_cyl((float(x_bar), -0.33, 0.04), (float(x_bar), -0.33, 2.24), 0.013, 0.013, mat="mil_steel_brushed", bucket="fine", segs=6)
            b.add_cyl((float(x_bar), +0.77, 0.04), (float(x_bar), +0.77, 2.24), 0.013, 0.013, mat="mil_steel_brushed", bucket="fine", segs=6)

    # Rear grated firing step platform (+Y side) so defenders can stand & fire over the HESCO parapet
    b.add_box((0.0, 1.14, 0.66), (3.96, 0.72, 0.12), mat="mil_grate_floor", bucket="frame")
    for px in (-1.75, 0.0, +1.75):
        b.add_box((px, 1.14, 0.32), (0.14, 0.64, 0.64), mat="mil_steel_dark", bucket="frame")

    # Angled overhead security fence Y-outriggers + real 3D coiled helical razor-wire!
    for px in (-1.88, 0.0, +1.88):
        b.add_ibeam((px, 0.05, 0.0), (px, 0.05, 2.65), depth=0.14, flange_w=0.10, mat="mil_steel_dark", bucket="frame")
        b.add_strut((px, 0.05, 2.55), (px, -0.62, 3.10), w=0.055, h=0.055, mat="mil_steel_dark", bucket="frame")
        b.add_strut((px, 0.05, 2.55), (px, +0.42, 3.05), w=0.055, h=0.055, mat="mil_steel_dark", bucket="frame")
    b.add_razor_wire_coil((-2.0, -0.35, 2.88), (+2.0, -0.35, 2.88), coil_radius=0.26, turns=13, wire_r=0.011)

    b.add_socket("left", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("right", (2.0, 0.0, 0.0), (1.0, 0.0, 0.0), "wall_edge")
    b.add_collider_box((0.0, 0.10, 1.50), (4.0, 1.80, 3.00))


def _build_trench_gate_check_8m(b: MilBuilder) -> None:
    """8m Armored vehicle/personnel checkpoint archway w/ retractable bollards, guard booth & warning gantry."""
    # Ground roadway concrete pad (-1.2m..0.0) spanning 8.0m x 3.6m (completely walkable/drivable!)
    b.add_box((0.0, 0.0, -0.60), (8.2, 3.6, 1.20), mat="mil_concrete_dark", bucket="chunky")
    b.add_box((0.0, 0.0, 0.01), (4.60, 3.40, 0.02), mat="mil_concrete", bucket="raw")
    # Roadway yellow clearance lane guide stripes
    for sx in (-2.05, +2.05):
        b.add_box((sx, 0.0, 0.02), (0.14, 3.30, 0.015), mat="mil_hazard_yellow", bucket="raw")

    # Massive flanking battered concrete & steel gatehouse piers (clear roadway X in [-2.35, +2.35], Z in [0, 3.85])
    for sign in (-1.0, 1.0):
        b.add_tapered_prism(
            [(sign * 2.40, -1.45), (sign * 4.00, -1.45), (sign * 4.00, +1.45), (sign * 2.40, +1.45)][::int(sign)],
            [(sign * 2.45, -1.18), (sign * 3.92, -1.18), (sign * 3.92, +1.18), (sign * 2.45, +1.18)][::int(sign)],
            0.0, 4.45, mat="mil_concrete", bucket="chunky",
        )
        b.add_box((sign * 2.42, 0.0, 1.95), (0.18, 2.40, 3.85), mat="mil_steel_dark", bucket="plate")
        b.add_box((sign * 2.40, -1.12, 1.65), (0.20, 0.20, 2.85), mat="mil_hazard_yellow", bucket="frame")
        b.add_ibeam((sign * 3.78, -1.36, 0.0), (sign * 3.78, -1.15, 4.45), depth=0.28, flange_w=0.20, up_hint=(1, 0, 0), mat="mil_armor_plate")

    # Overhead armored steel warning truss gantry spanning X in [-4.0, +4.0], Z in [3.85, 5.15]
    b.add_box((0.0, 0.0, 4.50), (8.25, 1.65, 0.96), mat="mil_armor_plate", bucket="plate")
    b.add_box((0.0, -0.84, 4.10), (7.80, 0.10, 0.14), mat="mil_hazard_yellow", bucket="frame")
    b.add_box((0.0, +0.84, 4.10), (7.80, 0.10, 0.14), mat="mil_hazard_yellow", bucket="frame")
    # Open steel X-truss top frame & surveillance camera pods
    for x in np.linspace(-3.6, 3.6, 7):
        b.add_strut((float(x), -0.78, 4.98), (float(x), -0.78, 5.58), w=0.08, h=0.08, mat="mil_steel_dark")
        b.add_strut((float(x), +0.78, 4.98), (float(x), +0.78, 5.58), w=0.08, h=0.08, mat="mil_steel_dark")
    b.add_box((0.0, -0.78, 5.58), (7.4, 0.10, 0.10), mat="mil_steel_dark", bucket="frame")
    b.add_box((0.0, +0.78, 5.58), (7.4, 0.10, 0.10), mat="mil_steel_dark", bucket="frame")
    # Traffic clearance signal lights (2 amber, 1 green center GO!) + armored floodlights
    for lx, mat_e in ((-1.85, "mil_emissive_amber"), (0.0, "mil_emissive_green"), (+1.85, "mil_emissive_amber")):
        b.add_box((lx, -0.88, 4.55), (0.68, 0.16, 0.34), mat="mil_steel_dark", bucket="frame")
        b.add_box((lx, -0.97, 4.55), (0.52, 0.04, 0.18), mat=mat_e, bucket="raw")
    for lx in (-2.9, +2.9):
        b.add_caged_lamp((lx, -0.92, 4.02), facing=(0.0, -0.75, -0.66), mat_emissive="mil_emissive_warm", scale=1.25)

    # Retractable hydraulic steel anti-vehicle bollards (raised on flanks, recessed flush in middle for smooth passage!)
    for bx, h_bol in ((-2.05, 0.78), (-1.55, 0.78), (0.0, 0.04), (+1.55, 0.78), (+2.05, 0.78)):
        b.add_cyl((bx, -0.85, 0.0), (bx, -0.85, h_bol), 0.11, 0.10, mat="mil_steel_dark", bucket="frame", segs=12)
        if h_bol > 0.2:
            b.add_cyl((bx, -0.85, h_bol - 0.16), (bx, -0.85, h_bol - 0.04), 0.108, 0.108, mat="mil_hazard_yellow", bucket="fine", segs=12)
            b.add_cyl((bx, -0.85, h_bol), (bx, -0.85, h_bol + 0.03), 0.08, 0.07, mat="mil_emissive_amber", bucket="raw", segs=10)

    # Raised armored counterweighted barrier boom arm on West pier (open 72 deg!)
    b.add_box((-2.22, -1.22, 0.55), (0.42, 0.42, 1.10), mat="mil_accent_orange", bucket="plate")
    b.add_strut((-2.22, -1.22, 0.96), (-1.25, -1.22, 3.62), w=0.07, h=0.11, mat="mil_hazard_yellow", bucket="frame")

    # Attached armored Sentry Guard Booth built into East pier (X = +2.45..+4.25, Y = -1.65..+1.15)
    b.add_box((3.32, -0.25, 1.35), (1.72, 2.35, 2.70), mat="mil_armor_plate", bucket="plate")
    b.add_box((3.32, -0.25, 2.82), (1.96, 2.60, 0.28), mat="mil_concrete", bucket="chunky")
    # Canted ballistic glass sentry window facing approaching traffic (-Y & -X)
    b.add_box((3.32, -1.44, 1.72), (1.35, 0.06, 0.88), mat="mil_glass_ballistic", bucket="raw")
    b.add_box((2.44, -0.25, 1.72), (0.06, 1.65, 0.88), mat="mil_glass_ballistic", bucket="raw")
    # Interior warm amber sentry desk lamp visible through booth glass!
    b.add_box((3.32, -0.25, 1.05), (1.20, 1.40, 0.08), mat="mil_steel_dark", bucket="frame")
    b.add_box((3.32, -0.55, 1.28), (0.45, 0.16, 0.28), mat="mil_emissive_cyan", bucket="raw")
    b.add_cyl((3.88, 0.65, 2.95), (3.88, 0.65, 5.85), 0.032, 0.010, mat="mil_steel_brushed", bucket="fine", segs=8)

    b.add_socket("left", (-4.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("right", (4.0, 0.0, 0.0), (1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("road_in", (0.0, -1.8, 0.0), (0.0, -1.0, 0.0), "door_portal")
    b.add_socket("road_out", (0.0, +1.8, 0.0), (0.0, +1.0, 0.0), "door_portal")
    b.add_collider_box((-3.20, 0.0, 2.25), (1.65, 2.90, 4.50))
    b.add_collider_box((+3.30, 0.0, 2.25), (1.90, 2.90, 4.50))
    b.add_collider_box((0.0, 0.0, 4.60), (8.20, 1.70, 1.20))


def _build_foundation_revetment_4m(b: MilBuilder) -> None:
    """Deep stepped -4.0m concrete/steel hillside bunker revetment apron w/ culverts & ribs."""
    # Upper 4.0m x 4.0m deck plinth (Z = -0.35..0.0)
    b.add_box((0.0, 0.0, -0.18), (4.0, 4.0, 0.36), mat="mil_concrete", bucket="chunky")
    # 3 Stepped battered brutalist retaining tiers plunging to Z = -4.0m
    b.add_tapered_prism(
        [(-2.05, -2.28), (2.05, -2.28), (2.05, 2.05), (-2.05, 2.05)],
        [(-2.00, -2.02), (2.00, -2.02), (2.00, 2.00), (-2.00, 2.00)],
        -1.50, -0.32, mat="mil_concrete", bucket="chunky",
    )
    b.add_tapered_prism(
        [(-2.12, -2.68), (2.12, -2.68), (2.12, 2.12), (-2.12, 2.12)],
        [(-2.05, -2.26), (2.05, -2.26), (2.05, 2.05), (-2.05, 2.05)],
        -2.80, -1.48, mat="mil_concrete_dark", bucket="chunky",
    )
    b.add_tapered_prism(
        [(-2.18, -3.05), (2.18, -3.05), (2.18, 2.18), (-2.18, 2.18)],
        [(-2.12, -2.66), (2.12, -2.66), (2.12, 2.12), (-2.12, 2.12)],
        -4.00, -2.78, mat="mil_concrete_dark", bucket="chunky",
    )
    # 4 Battered steel sheet-piling counterfort I-beam ribs bracing the front slope
    for x in (-1.50, -0.50, +0.50, +1.50):
        b.add_ibeam((x, -2.95, -3.85), (x, -2.06, -0.12), depth=0.30, flange_w=0.20, up_hint=(1, 0, 0), mat="mil_steel_dark")
        b.add_box((x, -2.14, -0.22), (0.34, 0.24, 0.28), mat="mil_armor_plate", bucket="plate")
    # Twin recessed armored hillside drainage culvert pipes w/ steel trash-rack bars
    for cx in (-1.0, +1.0):
        b.add_cyl((cx, -2.62, -1.85), (cx, -1.95, -1.78), 0.34, 0.34, mat="mil_steel_dark", bucket="frame", segs=16)
        b.add_cyl((cx, -2.68, -1.85), (cx, -2.58, -1.85), 0.38, 0.36, mat="mil_concrete_dark", bucket="chunky", segs=16)
        for bx in (-0.16, 0.0, +0.16):
            b.add_cyl((cx + bx, -2.60, -2.15), (cx + bx, -2.60, -1.55), 0.018, 0.018, mat="mil_corrugated_rust", bucket="fine", segs=6)
    # Perimeter steel coping lip on top deck
    b.add_box((0.0, -1.96, -0.04), (4.0, 0.18, 0.10), mat="mil_hazard_yellow", bucket="frame")

    b.add_socket("top", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "tier")
    b.add_socket("left", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("right", (2.0, 0.0, 0.0), (1.0, 0.0, 0.0), "wall_edge")
    b.add_collider_box((0.0, -0.20, -2.00), (4.1, 4.4, 4.0))


# ===========================================================================
# CATEGORY 2: Defense Turrets, Sensors & Starport (6 parts)
# ===========================================================================

def _build_aa_turret_emplacement(b: MilBuilder) -> None:
    """Heavy rotating octagonal AA turret mount w/ twin long-barrel autocannons, ammo drums & optics."""
    def oct_pts(r: float, ch: float) -> list[tuple[float, float]]:
        return [
            (-r + ch, -r), (r - ch, -r), (r, -r + ch), (r, r - ch),
            (r - ch, r), (-r + ch, r), (-r, r - ch), (-r, -r + ch),
        ]

    # Heavy octagonal concrete ring barbette w/ -0.48m anchor collar (embeds into terrain & roof slabs cleanly!)
    b.add_tapered_prism(oct_pts(2.08, 0.62), oct_pts(1.96, 0.58), -0.48, 0.0, mat="mil_concrete_dark", bucket="chunky")
    b.add_tapered_prism(oct_pts(1.96, 0.58), oct_pts(1.74, 0.52), 0.0, 0.88, mat="mil_concrete", bucket="chunky")
    # Armored bolted steel turret race ring & toothed traverse gear collar
    b.add_cyl((0.0, 0.0, 0.86), (0.0, 0.0, 1.14), 1.56, 1.50, mat="mil_steel_dark", bucket="plate", segs=24)
    b.add_cyl((0.0, 0.0, 1.12), (0.0, 0.0, 1.24), 1.44, 1.44, mat="mil_hazard_yellow", bucket="fine", segs=24)
    for k in range(16):
        ang = (2.0 * math.pi * k) / 16
        px, py = 1.50 * math.cos(ang), 1.50 * math.sin(ang)
        b.add_cyl((px, py, 0.90), (px, py, 1.06), 0.036, 0.036, mat="mil_steel_brushed", bucket="fine", segs=6)

    # Faceted armored turret hull (rotated slightly yaw = 0, firing toward -Y!)
    b.add_tapered_prism(
        [(-1.18, -1.25), (1.18, -1.25), (1.32, 0.25), (1.02, 1.48), (-1.02, 1.48), (-1.32, 0.25)],
        [(-0.88, -0.92), (0.88, -0.92), (1.06, 0.22), (0.84, 1.28), (-0.84, 1.28), (-1.06, 0.22)],
        1.22, 2.38, mat="mil_armor_plate", bucket="plate",
    )
    # Turret roof hatch, periscope hood & rear bustle stowage rack
    b.add_cyl((0.0, 0.35, 2.38), (0.0, 0.35, 2.54), 0.46, 0.44, mat="mil_steel_dark", bucket="plate", segs=16)
    b.add_box((0.0, 1.44, 1.88), (1.42, 0.44, 0.52), mat="mil_armor_olive", bucket="plate")
    for rx in (-0.56, 0.0, +0.56):
        b.add_box((rx, 1.66, 1.88), (0.12, 0.08, 0.48), mat="mil_steel_dark", bucket="frame")

    # Armored gun mantlet cradle & elevated twin 60mm AA autocannons (elevated 26 deg toward -Y!)
    elev = math.radians(26.0)
    dy_g = -math.cos(elev)
    dz_g = math.sin(elev)
    gun_origin_y, gun_origin_z = -0.82, 1.92
    b.add_box((0.0, gun_origin_y, gun_origin_z), (1.12, 0.72, 0.64), mat="mil_steel_dark", bucket="plate", rot=(elev, 0.0, 0.0))

    for sx in (-0.34, +0.34):
        p_breech = Vector((sx, gun_origin_y, gun_origin_z))
        g_dir = Vector((0.0, dy_g, dz_g))
        # Heavy recoil recuperator & armored thermal sleeve
        b.add_cyl(tuple(p_breech), tuple(p_breech + g_dir * 1.15), 0.145, 0.125, mat="mil_armor_plate", bucket="plate", segs=16)
        b.add_cyl(tuple(p_breech + Vector((0, 0, -0.17))), tuple(p_breech + g_dir * 0.95 + Vector((0, 0, -0.17))), 0.055, 0.050, mat="mil_chrome_rod", bucket="frame", segs=12)
        # Perforated cylindrical cooling shroud with 5 cooling collar rings!
        b.add_cyl(tuple(p_breech + g_dir * 1.05), tuple(p_breech + g_dir * 2.15), 0.105, 0.095, mat="mil_steel_dark", bucket="frame", segs=16)
        for ring_t in (1.20, 1.42, 1.64, 1.86, 2.08):
            pr = p_breech + g_dir * ring_t
            b.add_cyl(tuple(pr - g_dir * 0.03), tuple(pr + g_dir * 0.03), 0.122, 0.122, mat="mil_steel_brushed", bucket="fine", segs=16)
        # Rifled inner long barrel extending to 3.45m + slotted twin-baffle muzzle brake!
        b.add_cyl(tuple(p_breech + g_dir * 2.05), tuple(p_breech + g_dir * 3.28), 0.068, 0.056, mat="mil_steel_dark", bucket="frame", segs=14)
        b.add_cyl(tuple(p_breech + g_dir * 3.24), tuple(p_breech + g_dir * 3.55), 0.092, 0.084, mat="mil_steel_dark", bucket="plate", segs=12)
        b.add_cyl(tuple(p_breech + g_dir * 3.52), tuple(p_breech + g_dir * 3.58), 0.052, 0.052, mat="mil_cable_black", bucket="fine", segs=12)

    # Twin side-mounted ribbed armored ammo drum pods & flexible brass/steel feed chutes!
    for sign in (-1.0, 1.0):
        ax = sign * 1.38
        b.add_cyl((ax - sign * 0.28, -0.08, 1.86), (ax + sign * 0.28, -0.08, 1.86), 0.46, 0.46, mat="mil_armor_olive", bucket="plate", segs=18)
        b.add_cyl((ax - sign * 0.30, -0.08, 1.86), (ax + sign * 0.30, -0.08, 1.86), 0.48, 0.48, mat="mil_steel_dark", bucket="fine", segs=18)
        b.add_box((sign * 0.92, -0.45, 1.88), (0.48, 0.36, 0.24), mat="mil_steel_dark", bucket="frame")
        b.add_box((ax + sign * 0.28, -0.08, 1.86), (0.04, 0.36, 0.12), mat="mil_hazard_yellow", bucket="fine")

    # Armored electro-optical fire-control targeting pod on right roof + twin whip comms antennas!
    b.add_box((0.78, -0.32, 2.66), (0.44, 0.56, 0.48), mat="mil_armor_plate", bucket="plate")
    b.add_cyl((0.78, -0.58, 2.74), (0.78, -0.66, 2.74), 0.12, 0.12, mat="mil_steel_dark", bucket="fine", segs=14)
    b.add_cyl((0.78, -0.64, 2.74), (0.78, -0.68, 2.74), 0.09, 0.09, mat="mil_emissive_cyan", bucket="raw", segs=14)
    b.add_cyl((0.64, -0.62, 2.54), (0.64, -0.67, 2.54), 0.045, 0.045, mat="mil_emissive_red", bucket="raw", segs=10)
    # Mini track-radar plate on left roof
    b.add_box((-0.78, 0.12, 2.86), (0.52, 0.14, 0.44), mat="mil_steel_brushed", bucket="plate", rot=(0.25, 0.0, 0.0))
    b.add_cyl((-0.78, 0.12, 2.38), (-0.78, 0.12, 2.66), 0.08, 0.07, mat="mil_steel_dark", bucket="frame", segs=10)
    for sx in (-0.86, +0.86):
        b.add_cyl((sx, 1.18, 2.38), (sx, 1.38, 4.45), 0.022, 0.007, mat="mil_steel_brushed", bucket="fine", segs=8)

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "roof_mount")
    b.add_collider_box((0.0, 0.0, 1.45), (3.6, 3.6, 2.90))


def _build_radar_array_tower(b: MilBuilder) -> None:
    """Tall braced steel lattice & concrete pedestal tower topped w/ rotating phased-array & dish suite."""
    # Deep concrete pedestal bunker base (-2.5m..2.1m) w/ armored relay cabinet
    b.add_tapered_prism(
        [(-2.05, -2.05), (2.05, -2.05), (2.05, 2.05), (-2.05, 2.05)],
        [(-1.72, -1.72), (1.72, -1.72), (1.72, 1.72), (-1.72, 1.72)],
        -2.50, 2.00, mat="mil_concrete", bucket="chunky",
    )
    b.add_box((0.0, 0.0, 2.08), (3.55, 3.55, 0.18), mat="mil_steel_dark", bucket="plate")
    # Base armored electronics cabinet & glowing status LEDs
    b.add_box((0.0, -1.84, 1.05), (1.65, 0.56, 1.65), mat="mil_armor_plate", bucket="plate")
    b.add_box((0.52, -2.14, 1.45), (0.28, 0.04, 0.16), mat="mil_emissive_green", bucket="raw")
    b.add_box((-0.52, -2.14, 1.45), (0.28, 0.04, 0.16), mat="mil_emissive_amber", bucket="raw")
    b.add_sagging_cable((0.45, -1.65, 1.88), (0.75, -0.82, 3.40), sag=0.18, strands=3, radius=0.022)

    # Tapered 4-leg braced steel lattice mast climbing from Z = 2.1m to Z = 8.8m!
    z_levels = [2.10, 3.44, 4.78, 6.12, 7.46, 8.80]
    radii = [1.38, 1.20, 1.04, 0.90, 0.78, 0.68]
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for lvl in range(len(z_levels) - 1):
        z0, z1 = z_levels[lvl], z_levels[lvl + 1]
        r0, r1 = radii[lvl], radii[lvl + 1]
        for i in range(4):
            cx, cy = corners[i]
            nx, ny = corners[(i + 1) % 4]
            p0 = (cx * r0, cy * r0, z0)
            p1 = (cx * r1, cy * r1, z1)
            q0 = (nx * r0, ny * r0, z0)
            q1 = (nx * r1, ny * r1, z1)
            # Corner leg steel angle beam
            b.add_strut(p0, p1, w=0.14, h=0.14, mat="mil_steel_dark", bucket="frame")
            # Horizontal girt & X-cross bracing diagonals!
            b.add_strut(p1, q1, w=0.075, h=0.075, mat="mil_armor_plate", bucket="frame")
            b.add_strut(p0, q1, w=0.055, h=0.055, mat="mil_armor_plate", bucket="frame")
            b.add_strut(q0, p1, w=0.055, h=0.055, mat="mil_armor_plate", bucket="frame")

    # Central coaxial waveguide column & caged maintenance ladder on +Y side
    b.add_cyl((0.0, 0.0, 2.10), (0.0, 0.0, 9.15), 0.24, 0.20, mat="mil_steel_brushed", bucket="frame", segs=14)
    for zl in np.linspace(2.3, 8.5, 19):
        b.add_cyl((-0.20, 0.85, float(zl)), (0.20, 0.85, float(zl)), 0.015, 0.015, mat="mil_steel_dark", bucket="fine", segs=6)
    for sx in (-0.20, +0.20):
        b.add_cyl((sx, 0.85, 2.10), (sx, 0.85, 8.85), 0.022, 0.022, mat="mil_steel_dark", bucket="frame", segs=6)

    # Mid-tower & upper grated maintenance platforms w/ yellow safety handrails (Z = 6.12 & Z = 8.80)
    for zp, hw in ((6.12, 1.48), (8.80, 1.62)):
        b.add_box((0.0, 0.0, zp - 0.06), (hw * 2.0, hw * 2.0, 0.14), mat="mil_grate_floor", bucket="plate")
        b.add_handrail([
            (-hw + 0.06, -hw + 0.06, zp), (hw - 0.06, -hw + 0.06, zp),
            (hw - 0.06, hw - 0.06, zp), (-hw + 0.06, hw - 0.06, zp),
            (-hw + 0.06, -hw + 0.06, zp),
        ], height=1.02)

    # Heavy azimuth turntable pedestal & rotating phased-array + parabolic military radar suite (Z = 8.9..12.8m!)
    b.add_cyl((0.0, 0.0, 8.86), (0.0, 0.0, 9.85), 0.62, 0.48, mat="mil_armor_plate", bucket="plate", segs=18)
    b.add_box((0.0, 0.0, 10.18), (1.35, 1.65, 0.62), mat="mil_steel_dark", bucket="plate")

    # Primary angled hexagonal phased-array AESA radar panel facing forward-down (-Y, tilted 18 deg back!)
    tilt = math.radians(-18.0)
    b.add_box((0.0, -0.78, 10.95), (3.40, 0.28, 1.85), mat="mil_armor_plate", bucket="plate", rot=(tilt, 0.0, 0.0))
    b.add_box((0.0, -0.94, 10.95), (3.15, 0.08, 1.62), mat="mil_steel_brushed", bucket="frame", rot=(tilt, 0.0, 0.0))
    # Individual phased-array T/R dipole grid ribs + glowing cyan active scan status strip
    for ix in np.linspace(-1.35, 1.35, 9):
        b.add_box((float(ix), -0.97, 10.95), (0.05, 0.06, 1.56), mat="mil_steel_dark", bucket="fine", rot=(tilt, 0.0, 0.0))
    for iz in (-0.52, 0.0, +0.52):
        b.add_box((0.0, -0.97 - iz * math.sin(tilt), 10.95 + iz * math.cos(tilt)), (3.10, 0.05, 0.05), mat="mil_steel_dark", bucket="fine", rot=(tilt, 0.0, 0.0))
    b.add_box((0.0, -0.92, 10.12), (2.80, 0.06, 0.09), mat="mil_hazard_yellow", bucket="fine", rot=(tilt, 0.0, 0.0))
    b.add_box((0.0, -0.95, 11.72), (1.40, 0.04, 0.08), mat="mil_emissive_cyan", bucket="raw", rot=(tilt, 0.0, 0.0))

    # Secondary slatted parabolic IFF dish + rear counterweight boom (+Y side)
    b.add_box((0.0, 1.15, 10.22), (0.48, 1.25, 0.42), mat="mil_armor_olive", bucket="plate")
    b.add_cyl((0.0, 0.15, 10.50), (0.0, 0.15, 12.15), 0.14, 0.10, mat="mil_steel_dark", bucket="frame", segs=12)
    # Curved slatted secondary IFF bar array at Z = 12.15m
    for k in range(7):
        ang = (k - 3) * 0.16
        sx = math.sin(ang) * 1.45
        sy = -0.35 + (1.0 - math.cos(ang)) * 0.65
        b.add_box((sx, sy, 12.22), (0.44, 0.08, 0.46), mat="mil_steel_brushed", bucket="frame", rot=(0.0, 0.0, -ang))
    # Feed horn boom & blazing red aviation obstruction beacon at summit (Z = 12.85m!)
    b.add_strut((0.0, -0.42, 12.22), (0.0, -1.15, 12.22), w=0.05, h=0.05, mat="mil_steel_dark")
    b.add_cyl((0.0, 0.15, 12.45), (0.0, 0.15, 12.92), 0.055, 0.04, mat="mil_steel_dark", bucket="frame", segs=10)
    b.add_cyl((0.0, 0.15, 12.92), (0.0, 0.15, 13.18), 0.11, 0.09, mat="mil_emissive_red", bucket="raw", segs=14)

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, 0.0, 5.5), (3.5, 3.5, 11.0))


def _build_starport_pad_12m(b: MilBuilder) -> None:
    """Hardened 12m armored military sci-fi landing pad (make_scifi_pad_material, ZERO helicopter 'H'!)."""
    # Deep stepped battered concrete foundation plinth (-4.0m..-0.35m)
    b.add_tapered_prism(
        [(-6.6, -6.6), (6.6, -6.6), (6.6, 6.6), (-6.6, 6.6)],
        [(-6.2, -6.2), (6.2, -6.2), (6.2, 6.2), (-6.2, 6.2)],
        -4.0, -0.35, mat="mil_concrete_dark", bucket="chunky",
    )
    # Main armored tarmac deck slab (12.0m x 12.0m, Z = -0.35..0.0) using exact [0..1] planar UV mapping!
    b.add_box((0.0, 0.0, -0.175), (12.0, 12.0, 0.35), mat="mil_pad_surface", bucket="raw")

    # Recessed central octagonal thruster exhaust pit w/ heavy blast grate bars (flush at Z = 0.0)
    b.add_cyl((0.0, 0.0, -0.02), (0.0, 0.0, 0.012), 1.92, 1.88, mat="mil_steel_dark", bucket="frame", segs=8)
    b.add_cyl((0.0, 0.0, -0.01), (0.0, 0.0, 0.016), 1.66, 1.66, mat="mil_grate_floor", bucket="frame", segs=8)
    for gx in np.linspace(-1.35, 1.35, 9):
        half_len = math.sqrt(max(0.05, 1.62 * 1.62 - gx * gx))
        b.add_box((float(gx), 0.0, 0.022), (0.06, half_len * 1.92, 0.022), mat="mil_steel_dark", bucket="fine")

    # Chamfered armored perimeter blast curbs + glowing flush amber/cyan deck guide lights!
    for sign in (-1.0, 1.0):
        b.add_box((0.0, sign * 6.08, 0.06), (11.2, 0.42, 0.24), mat="mil_concrete", bucket="chunky")
        b.add_box((sign * 6.08, 0.0, 0.06), (0.42, 11.2, 0.24), mat="mil_concrete", bucket="chunky")
        # Flush deck landing guide light housings along all 4 perimeter sides
        for pos_t in (-4.4, -2.2, 0.0, +2.2, +4.4):
            mat_l = "mil_emissive_cyan" if abs(pos_t) < 0.1 else "mil_emissive_amber"
            b.add_box((pos_t, sign * 5.76, 0.045), (0.58, 0.22, 0.09), mat="mil_steel_dark", bucket="frame")
            b.add_box((pos_t, sign * 5.76, 0.095), (0.44, 0.10, 0.025), mat=mat_l, bucket="raw")
            b.add_box((sign * 5.76, pos_t, 0.045), (0.22, 0.58, 0.09), mat="mil_steel_dark", bucket="frame")
            b.add_box((sign * 5.76, pos_t, 0.095), (0.10, 0.44, 0.025), mat=mat_l, bucket="raw")

    # 4 Heavy chamfered armored corner bastion bollards, refueling junction boxes & floodlight stanchions
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cx, cy = sx * 5.82, sy * 5.82
            b.add_box((cx, cy, 0.34), (1.18, 1.18, 0.68), mat="mil_armor_plate", bucket="plate", rot=(0, 0, math.radians(45)))
            b.add_cyl((cx, cy, 0.68), (cx, cy, 1.02), 0.18, 0.14, mat="mil_steel_dark", bucket="frame", segs=12)
            b.add_cyl((cx, cy, 1.02), (cx, cy, 1.18), 0.12, 0.11, mat="mil_emissive_amber", bucket="raw", segs=12)
            # Refueling / deck power umbilical pedestal
            b.add_box((sx * 4.85, sy * 5.88, 0.42), (0.56, 0.46, 0.84), mat="mil_armor_olive", bucket="frame")
            b.add_box((sx * 4.85, sy * 5.64, 0.54), (0.34, 0.04, 0.24), mat="mil_emissive_green", bucket="raw")

    b.add_socket("north", (0.0, 6.0, 0.0), (0.0, 1.0, 0.0), "pad_edge")
    b.add_socket("south", (0.0, -6.0, 0.0), (0.0, -1.0, 0.0), "pad_edge")
    b.add_socket("east", (6.0, 0.0, 0.0), (1.0, 0.0, 0.0), "pad_edge")
    b.add_socket("west", (-6.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "pad_edge")
    b.add_collider_box((0.0, 0.0, -2.0), (12.4, 12.4, 4.0))


def _build_pad_blast_deflector_4m(b: MilBuilder) -> None:
    """Heavy riveted armored thruster blast baffle w/ cooling fins, hazard stripes & hydraulic struts."""
    # Ground anchor concrete plinth (-1.2m..0.24m)
    b.add_box((0.0, 0.0, -0.50), (4.0, 2.25, 1.48), mat="mil_concrete_dark", bucket="chunky")
    b.add_box((0.0, -0.92, 0.24), (3.92, 0.36, 0.20), mat="mil_steel_dark", bucket="plate")

    # Massive angled riveted armored blast shield (42 deg tilt, deflecting exhaust up & back!)
    tilt = math.radians(-42.0)
    b.add_box((0.0, -0.05, 1.24), (3.88, 0.22, 2.55), mat="mil_armor_plate", bucket="plate", rot=(tilt, 0.0, 0.0))
    # 7 Heavy vertical steel heat-dissipating blast ribs across face
    for rx in np.linspace(-1.68, 1.68, 7):
        b.add_box((float(rx), -0.14, 1.30), (0.11, 0.26, 2.48), mat="mil_steel_dark", bucket="frame", rot=(tilt, 0.0, 0.0))
    # Lower & upper yellow/orange hazard stripe plates + perimeter bolt rows
    b.add_box((0.0, -0.78, 0.56), (3.84, 0.24, 0.24), mat="mil_hazard_yellow", bucket="frame", rot=(tilt, 0.0, 0.0))
    b.add_box((0.0, +0.76, 2.06), (3.84, 0.24, 0.22), mat="mil_hazard_yellow", bucket="frame", rot=(tilt, 0.0, 0.0))
    b.add_bolt_row((-1.75, -0.92, 0.44), (1.75, -0.92, 0.44), 9, (0, -0.74, 0.67), radius=0.024)
    b.add_bolt_row((-1.75, +0.62, 1.98), (1.75, +0.62, 1.98), 9, (0, -0.74, 0.67), radius=0.024)

    # 3 Heavy rear hydraulic tilt struts + steel A-frame bracing anchored to rear concrete pad!
    for sx in (-1.35, 0.0, +1.35):
        b.add_hydraulic_ram((sx, +0.92, 0.24), (sx, +0.44, 1.72), cyl_r=0.09, rod_r=0.052, mat_cyl="mil_accent_orange")
        b.add_ibeam((sx, +0.88, 0.24), (sx, +0.18, 1.05), depth=0.18, flange_w=0.14, mat="mil_steel_dark")
        b.add_box((sx, +0.92, 0.24), (0.34, 0.34, 0.16), mat="mil_steel_dark", bucket="frame")

    # Top-corner amber warning beacons
    for sx in (-1.82, +1.82):
        b.add_cyl((sx, 0.85, 2.18), (sx, 0.85, 2.46), 0.065, 0.055, mat="mil_steel_dark", bucket="frame", segs=10)
        b.add_cyl((sx, 0.85, 2.46), (sx, 0.85, 2.62), 0.06, 0.055, mat="mil_emissive_amber", bucket="raw", segs=10)

    b.add_socket("left", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("right", (2.0, 0.0, 0.0), (1.0, 0.0, 0.0), "wall_edge")
    b.add_collider_box((0.0, 0.0, 1.15), (4.0, 2.2, 2.3))


def _build_drop_pod_barracks_4m(b: MilBuilder) -> None:
    """Orbital-dropped armored prefab tactical shelter module w/ stabilizer feet, hatch & antenna."""
    def chamfer_sq(hx: float, hy: float, ch: float) -> list[tuple[float, float]]:
        return [
            (-hx + ch, -hy), (hx - ch, -hy), (hx, -hy + ch), (hx, hy - ch),
            (hx - ch, hy), (-hx + ch, hy), (-hx, hy - ch), (-hx, -hy + ch),
        ]

    # Ablative heat-shield underbelly resting on 4 unfolded hydraulic landing stabilizer legs (Z = 0.38..0.64)
    b.add_tapered_prism(chamfer_sq(1.75, 1.75, 0.42), chamfer_sq(1.94, 1.94, 0.48), 0.36, 0.68, mat="mil_corrugated_rust", bucket="chunky")
    # Main faceted armored orbital shelter hull (Z = 0.68..3.12)
    b.add_prism(chamfer_sq(1.96, 1.96, 0.48), 0.68, 2.75, mat="mil_armor_plate", bucket="plate")
    b.add_tapered_prism(chamfer_sq(1.96, 1.96, 0.48), chamfer_sq(1.68, 1.68, 0.38), 2.75, 3.24, mat="mil_armor_olive", bucket="plate")

    # 4 Splayed heavy hydraulic landing stabilizer legs + shock footpads planted firmly at Z = 0.0!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            hip = (sx * 1.62, sy * 1.62, 1.38)
            foot = (sx * 2.28, sy * 2.28, 0.10)
            b.add_ibeam((sx * 1.64, sy * 1.64, 0.56), foot, depth=0.18, flange_w=0.14, mat="mil_steel_dark")
            b.add_hydraulic_ram(hip, (sx * 2.16, sy * 2.16, 0.24), cyl_r=0.068, rod_r=0.038, mat_cyl="mil_accent_orange")
            b.add_cyl((sx * 2.28, sy * 2.28, 0.0), (sx * 2.28, sy * 2.28, 0.14), 0.34, 0.26, mat="mil_steel_dark", bucket="plate", segs=8)

    # Heavy recessed armored entry hatch (-Y face) + fold-down grated boarding steps + canopy light!
    b.add_box((0.0, -1.96, 1.68), (1.32, 0.20, 2.02), mat="mil_steel_dark", bucket="plate")
    b.add_box((0.0, -2.02, 1.68), (1.06, 0.14, 1.82), mat="mil_armor_olive", bucket="plate")
    b.add_box((0.0, -2.10, 2.06), (0.66, 0.04, 0.34), mat="mil_glass_ballistic", bucket="raw")
    b.add_box((0.46, -2.10, 1.56), (0.14, 0.06, 0.24), mat="mil_hazard_yellow", bucket="fine")
    b.add_caged_lamp((0.0, -2.06, 2.76), facing=(0.0, -0.8, -0.6), mat_emissive="mil_emissive_amber", scale=0.88)
    # Fold-down steel grate entry steps
    b.add_box((0.0, -2.35, 0.44), (1.26, 0.56, 0.08), mat="mil_grate_floor", bucket="frame")
    b.add_box((0.0, -2.68, 0.20), (1.26, 0.34, 0.08), mat="mil_grate_floor", bucket="frame")
    for sx in (-0.60, +0.60):
        b.add_strut((sx, -2.02, 0.55), (sx, -2.80, 0.02), w=0.05, h=0.09, mat="mil_steel_dark")

    # Side armored slit windows w/ louvered storm shutters & glowing warm interior light behind glass
    for sign in (-1.0, 1.0):
        b.add_box((sign * 1.98, 0.0, 1.95), (0.12, 1.65, 0.56), mat="mil_steel_dark", bucket="frame")
        b.add_box((sign * 2.02, 0.0, 1.95), (0.04, 1.44, 0.38), mat="mil_emissive_warm", bucket="raw")
        b.add_box((sign * 2.08, 0.0, 2.26), (0.28, 1.68, 0.08), mat="mil_armor_plate", bucket="frame", rot=(0, sign * 0.28, 0))
        b.add_box((sign * 1.98, 0.0, 1.18), (0.08, 2.25, 0.14), mat="mil_hazard_yellow", bucket="fine")

    # Rooftop HVAC atmospheric chiller pack, solar fold-wing, lifting lugs & comms whip!
    b.add_box((-0.55, 0.25, 3.46), (1.35, 1.42, 0.46), mat="mil_steel_dark", bucket="plate")
    b.add_cyl((-0.55, 0.25, 3.68), (-0.55, 0.25, 3.76), 0.44, 0.44, mat="mil_grate_floor", bucket="frame", segs=16)
    b.add_box((0.78, -0.15, 3.42), (0.85, 1.65, 0.14), mat="mil_steel_brushed", bucket="plate", rot=(0, -0.22, 0))
    b.add_cyl((0.95, 0.95, 3.24), (0.95, 0.95, 5.45), 0.032, 0.010, mat="mil_steel_brushed", bucket="fine", segs=8)
    b.add_cyl((0.95, 0.95, 5.45), (0.95, 0.95, 5.60), 0.055, 0.05, mat="mil_emissive_red", bucket="raw", segs=10)

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, 0.0, 1.85), (4.2, 4.2, 3.7))


def _build_fuel_ammo_depot_skid(b: MilBuilder) -> None:
    """Armored caged ordnance & JP-8/fusion fuel depot pallet w/ blast hood, hoses & warning stencils."""
    # Heavy welded steel forklift skid platform (3.6m x 2.4m x 0.22m)
    b.add_box((0.0, 0.0, 0.11), (3.60, 2.40, 0.22), mat="mil_steel_dark", bucket="plate")
    b.add_box((0.0, 0.0, 0.23), (3.52, 2.32, 0.04), mat="mil_grate_floor", bucket="frame")
    b.add_box((0.0, -1.21, 0.11), (3.56, 0.04, 0.14), mat="mil_hazard_yellow", bucket="fine")

    # Twin horizontal armored pressurized JP-8 / fusion fuel tanks (West half: X in [-1.55, +0.25])
    for ty in (-0.52, +0.52):
        b.add_cyl((-1.48, ty, 0.86), (+0.18, ty, 0.86), 0.44, 0.44, mat="mil_armor_olive", bucket="plate", segs=18)
        for rx in (-1.22, -0.65, -0.08):
            b.add_cyl((rx - 0.04, ty, 0.86), (rx + 0.04, ty, 0.86), 0.465, 0.465, mat="mil_steel_dark", bucket="frame", segs=18)
            b.add_box((rx, ty, 0.36), (0.14, 0.78, 0.28), mat="mil_steel_dark", bucket="frame")
        b.add_cyl((-0.65, ty, 1.30), (-0.65, ty, 1.44), 0.14, 0.12, mat="mil_accent_orange", bucket="frame", segs=12)
    # Fuel manifold piping, pressure gauge & braided refueling hose reel
    b.add_cyl((0.18, -0.52, 0.86), (0.18, +0.52, 0.86), 0.06, 0.06, mat="mil_steel_brushed", bucket="frame", segs=10)
    b.add_cyl((0.18, -0.92, 0.82), (0.18, -0.72, 0.82), 0.24, 0.24, mat="mil_accent_orange", bucket="frame", segs=14)
    b.add_sagging_cable((0.18, -0.92, 0.82), (0.55, -1.02, 0.32), sag=0.14, strands=1, radius=0.026, mats=("mil_cable_black",))

    # Stacked heavy stenciled ordnance & artillery ammo crates (East half: X in [+0.45, +1.55])
    crates = [
        (0.95, -0.45, 0.48, (1.05, 0.82, 0.48), 0.0, "mil_armor_olive"),
        (0.98, +0.48, 0.48, (1.02, 0.78, 0.48), 0.04, "mil_wood_crate"),
        (0.92, -0.40, 0.96, (0.96, 0.74, 0.44), -0.06, "mil_armor_olive"),
        (1.00, +0.46, 0.94, (0.92, 0.70, 0.42), 0.08, "mil_armor_olive"),
        (0.95, +0.02, 1.36, (0.88, 0.62, 0.38), 0.02, "mil_accent_orange"),
    ]
    for cx, cy, cz, sz, yaw, cm in crates:
        b.add_box((cx, cy, cz), sz, mat=cm, bucket="plate", rot=(0, 0, yaw))
        b.add_box((cx, cy, cz + sz[2] * 0.46), (sz[0] + 0.04, sz[1] + 0.04, 0.06), mat="mil_steel_dark", bucket="fine", rot=(0, 0, yaw))

    # Protective armored steel blast cage frame + curved overhanging roof blast hood!
    for sx in (-1.72, 0.0, +1.72):
        for sy in (-1.12, +1.12):
            b.add_strut((sx, sy, 0.22), (sx, sy, 2.24), w=0.09, h=0.09, mat="mil_steel_dark", bucket="frame")
    # Wire-mesh side security bars on rear & ends
    for zb in (0.72, 1.22, 1.72):
        b.add_cyl((-1.72, 1.12, zb), (+1.72, 1.12, zb), 0.016, 0.016, mat="mil_steel_brushed", bucket="fine", segs=6)
        b.add_cyl((-1.72, -1.12, zb), (-1.72, +1.12, zb), 0.016, 0.016, mat="mil_steel_brushed", bucket="fine", segs=6)
        b.add_cyl((+1.72, -1.12, zb), (+1.72, +1.12, zb), 0.016, 0.016, mat="mil_steel_brushed", bucket="fine", segs=6)
    # Angled armored blast roof canopy hood + amber hazard strobe
    b.add_box((0.0, 0.0, 2.34), (3.85, 2.68, 0.16), mat="mil_armor_plate", bucket="plate", rot=(0.06, 0.0, 0.0))
    b.add_box((0.0, -1.32, 2.26), (3.80, 0.08, 0.14), mat="mil_hazard_yellow", bucket="frame")
    b.add_cyl((-1.65, -1.12, 2.42), (-1.65, -1.12, 2.66), 0.065, 0.055, mat="mil_emissive_amber", bucket="raw", segs=10)

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, 0.0, 1.25), (3.8, 2.6, 2.5))


# ===========================================================================
# CATEGORY 3: Navigable Modular Bunker Interiors (9 parts)
# ===========================================================================

def _build_int_floor_armored_4m(b: MilBuilder) -> None:
    """4m x 4m poured-concrete & recessed steel cable-trench bunker floor slab w/ yellow safety lines."""
    # Solid lower structural concrete slab (Z = -0.36..-0.14) — zero light leaks from below!
    b.add_box((0.0, 0.0, -0.25), (4.0, 4.0, 0.22), mat="mil_concrete_dark", bucket="chunky")
    # Raised poured-concrete walking deck flanking a recessed 0.90m center utility trench
    for sx in (-1.225, +1.225):
        b.add_box((sx, 0.0, -0.07), (1.55, 4.0, 0.14), mat="mil_concrete", bucket="chunky")
        # Steel trench curb trim & crisp yellow safety walkway border strip!
        b.add_box((sx * 0.39, 0.0, -0.015), (0.07, 4.0, 0.03), mat="mil_steel_dark", bucket="frame")
        b.add_box((sx * 0.56, 0.0, -0.002), (0.09, 3.96, 0.010), mat="mil_hazard_yellow", bucket="raw")

    # Recessed pipes & orange power conduits visible down inside the grated floor trench!
    b.add_cyl((-0.24, -2.0, -0.10), (-0.24, +2.0, -0.10), 0.042, 0.042, mat="mil_steel_brushed", bucket="frame", segs=10)
    b.add_cyl((+0.02, -2.0, -0.10), (+0.02, +2.0, -0.10), 0.032, 0.032, mat="mil_accent_orange", bucket="frame", segs=8)
    b.add_cyl((+0.24, -2.0, -0.10), (+0.24, +2.0, -0.10), 0.036, 0.036, mat="mil_cable_black", bucket="frame", segs=8)

    # Flush grated steel floor trench deck + crisp transverse steel grate bars (top at Z = 0.0!)
    b.add_box((0.0, 0.0, -0.024), (0.86, 3.98, 0.022), mat="mil_grate_floor", bucket="frame")
    for by in np.linspace(-1.88, 1.88, 17):
        b.add_box((0.0, float(by), -0.008), (0.84, 0.026, 0.016), mat="mil_steel_dark", bucket="fine")

    # Recessed bolted steel inspection hatch on West slab + expansion joint grooves
    b.add_box((-1.28, -0.92, -0.006), (0.68, 0.68, 0.022), mat="mil_steel_dark", bucket="frame")
    b.add_bolt_row((-1.54, -1.18, 0.005), (-1.02, -1.18, 0.005), 3, (0, 0, 1), radius=0.014, height=0.008)
    b.add_bolt_row((-1.54, -0.66, 0.005), (-1.02, -0.66, 0.005), 3, (0, 0, 1), radius=0.014, height=0.008)

    b.add_socket("north", (0.0, 2.0, 0.0), (0.0, 1.0, 0.0), "interior_floor")
    b.add_socket("south", (0.0, -2.0, 0.0), (0.0, -1.0, 0.0), "interior_floor")
    b.add_socket("east", (2.0, 0.0, 0.0), (1.0, 0.0, 0.0), "interior_floor")
    b.add_socket("west", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "interior_floor")
    b.add_collider_box((0.0, 0.0, -0.18), (4.0, 4.0, 0.36))


def _build_int_ribbed_ceiling_4m(b: MilBuilder) -> None:
    """Heavy arched concrete & steel-ribbed blast ceiling w/ ducts, conduits & caged light strips (>=3.12m clear!)."""
    # Upper blast-proof concrete ceiling deck (Z = 3.42..3.60)
    b.add_box((0.0, 0.0, 3.51), (4.0, 4.0, 0.18), mat="mil_concrete", bucket="chunky")
    # Massive chamfered transverse concrete & steel blast ribs (bottom at Z = 3.16m -> 3.16m clear headroom!)
    for ry in (-1.82, 0.0, +1.82):
        b.add_box((0.0, ry, 3.32), (4.0, 0.34, 0.28), mat="mil_concrete_dark", bucket="chunky")
        b.add_ibeam((-1.98, ry, 3.22), (+1.98, ry, 3.22), depth=0.16, flange_w=0.22, up_hint=(0, 1, 0), mat="mil_steel_dark")
        # Flush steel beam-end splice gusset plates
        for sx in (-1.82, +1.82):
            b.add_box((sx, ry, 3.24), (0.28, 0.26, 0.22), mat="mil_steel_dark", bucket="plate")
    # Longitudinal perimeter edge beams
    for sx in (-1.88, +1.88):
        b.add_box((sx, 0.0, 3.34), (0.24, 4.0, 0.26), mat="mil_concrete_dark", bucket="chunky")

    # Suspended rectangular galvanized HVAC air duct & corrugated exhaust pipe running along Y
    b.add_box((-0.95, 0.0, 3.28), (0.64, 3.96, 0.24), mat="mil_steel_brushed", bucket="plate")
    for fy in (-1.20, 0.0, +1.20):
        b.add_box((-0.95, fy, 3.28), (0.70, 0.06, 0.28), mat="mil_steel_dark", bucket="frame")
    # Corrugated cylindrical steel pipe + orange & black overhead conduit runs (+X bay)
    b.add_cyl((+1.12, -2.0, 3.30), (+1.12, +2.0, 3.30), 0.11, 0.11, mat="mil_steel_brushed", bucket="frame", segs=14)
    b.add_cyl((+0.84, -2.0, 3.32), (+0.84, +2.0, 3.32), 0.042, 0.042, mat="mil_accent_orange", bucket="frame", segs=10)
    b.add_cyl((+0.70, -2.0, 3.32), (+0.70, +2.0, 3.32), 0.036, 0.036, mat="mil_cable_black", bucket="frame", segs=8)

    # Twin recessed industrial caged fluorescent/warm-amber ceiling strip fixtures (at Y = -0.92 & +0.92)!
    for ly in (-0.92, +0.92):
        b.add_box((0.05, ly, 3.34), (1.72, 0.36, 0.14), mat="mil_steel_dark", bucket="frame")
        b.add_box((0.05, ly, 3.26), (1.56, 0.24, 0.05), mat="mil_emissive_warm", bucket="raw")
        # Protective steel wire guard slats beneath light lens
        for gx in np.linspace(-0.68, 0.78, 7):
            b.add_box((float(gx), ly, 3.23), (0.022, 0.28, 0.024), mat="mil_steel_dark", bucket="fine")

    b.add_socket("top", (0.0, 0.0, 3.6), (0.0, 0.0, 1.0), "tier")
    b.add_collider_box((0.0, 0.0, 3.40), (4.0, 4.0, 0.40))


def _build_int_corridor_wall_4m(b: MilBuilder) -> None:
    """Reinforced interior bunker bulkhead w/ steel blast ribs, recessed cabinet, pipes & sector stripe."""
    # Main solid concrete interior partition core (X in [-2.0, +2.0], Y in [-0.18, +0.18], Z in [0.0, 3.60])
    b.add_box((0.0, 0.0, 1.80), (4.0, 0.36, 3.60), mat="mil_interior_wall", bucket="chunky")

    # Detailed on BOTH faces (+Y and -Y) so interior partitions look AAA from both adjacent rooms!
    for sign in (-1.0, 1.0):
        # Heavy angled steel floor kick-bumper curb
        b.add_box((0.0, sign * 0.21, 0.16), (3.98, 0.10, 0.32), mat="mil_steel_dark", bucket="plate")
        # Painted tactical olive & caution-yellow horizontal sector stripe band at Z = 1.25m
        b.add_box((0.0, sign * 0.19, 1.32), (3.96, 0.03, 0.16), mat="mil_armor_olive", bucket="fine")
        b.add_box((0.0, sign * 0.195, 1.21), (3.96, 0.025, 0.04), mat="mil_hazard_yellow", bucket="fine")
        # 3 Vertical bolted steel I-beam blast ribs
        for rx in (-1.84, 0.0, +1.84):
            b.add_box((rx, sign * 0.22, 1.80), (0.24, 0.14, 3.56), mat="mil_armor_plate", bucket="plate")
            b.add_bolt_row((rx, sign * 0.29, 0.55), (rx, sign * 0.29, 3.15), 5, (0, sign, 0), radius=0.016)
        # Overhead cable tray & twin conduit pipes
        b.add_box((0.0, sign * 0.24, 3.02), (3.96, 0.14, 0.06), mat="mil_steel_dark", bucket="frame")
        b.add_cyl((-1.98, sign * 0.24, 2.86), (+1.98, sign * 0.24, 2.86), 0.036, 0.036, mat="mil_steel_brushed", bucket="frame", segs=10)
        b.add_cyl((-1.98, sign * 0.24, 2.74), (+1.98, sign * 0.24, 2.74), 0.026, 0.026, mat="mil_accent_orange", bucket="frame", segs=8)

    # Recessed armored fire/medical/comms cabinet on -Y front face (X = -0.95)
    b.add_box((-0.95, -0.22, 1.62), (0.86, 0.16, 1.08), mat="mil_steel_dark", bucket="plate")
    b.add_box((-0.95, -0.29, 1.66), (0.72, 0.05, 0.92), mat="mil_armor_plate", bucket="frame")
    b.add_box((-0.95, -0.32, 1.82), (0.54, 0.02, 0.44), mat="mil_glass_ballistic", bucket="raw")
    b.add_box((-0.95, -0.31, 1.38), (0.56, 0.03, 0.10), mat="mil_emissive_amber", bucket="raw")
    b.add_box((-0.65, -0.33, 1.62), (0.04, 0.06, 0.16), mat="mil_chrome_rod", bucket="fine")

    # Vertical industrial pipe risers w/ handwheel shutoff valves on +X bay (-Y face)
    for px, r_p, pm in ((0.76, 0.052, "mil_steel_brushed"), (0.98, 0.038, "mil_accent_orange"), (1.18, 0.044, "mil_steel_dark")):
        b.add_cyl((px, -0.24, 0.05), (px, -0.24, 3.45), r_p, r_p, mat=pm, bucket="frame", segs=10)
        for zc in (0.95, 2.25):
            b.add_box((px, -0.22, zc), (0.14, 0.08, 0.06), mat="mil_steel_dark", bucket="fine")
    # Shutoff valve wheel
    b.add_cyl((0.98, -0.24, 1.52), (0.98, -0.36, 1.52), 0.025, 0.025, mat="mil_steel_dark", bucket="fine", segs=8)
    b.add_cyl((0.98, -0.35, 1.52), (0.98, -0.38, 1.52), 0.12, 0.12, mat="mil_emissive_red", bucket="frame", segs=12)

    b.add_socket("left", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("right", (2.0, 0.0, 0.0), (1.0, 0.0, 0.0), "wall_edge")
    b.add_collider_box((0.0, 0.0, 1.80), (4.0, 0.48, 3.60))


def _build_int_bulkhead_door_4m(b: MilBuilder) -> None:
    """Walkable interior pressure/blast partition w/ parted steel door leaves (2.20m W x 2.70m H clear!)."""
    # Flanking solid concrete/steel bulkhead piers (clear opening X in [-1.10, +1.10], Z in [0.0, 2.70])
    for sign in (-1.0, 1.0):
        b.add_box((sign * 1.55, 0.0, 1.80), (0.90, 0.44, 3.60), mat="mil_interior_wall", bucket="chunky")
        # Heavy bevelled armored steel door jamb liner
        b.add_box((sign * 1.15, 0.0, 1.40), (0.14, 0.54, 2.80), mat="mil_steel_dark", bucket="plate")
        b.add_box((sign * 1.24, -0.26, 1.40), (0.10, 0.06, 2.72), mat="mil_hazard_yellow", bucket="frame")
        b.add_box((sign * 1.24, +0.26, 1.40), (0.10, 0.06, 2.72), mat="mil_hazard_yellow", bucket="frame")
        # Parted open thick blast door leaves retracted cleanly into wall pockets (leading edge at |X| = 1.11!)
        b.add_box((sign * 1.52, 0.0, 1.35), (0.78, 0.18, 2.66), mat="mil_armor_plate", bucket="plate")
        for zl in (0.48, 1.12, 1.76, 2.34):
            b.add_cyl((sign * 1.09, 0.0, zl), (sign * 1.18, 0.0, zl), 0.032, 0.032, mat="mil_chrome_rod", bucket="fine", segs=8)

    # Heavy reinforced concrete & steel lintel header (Z = 2.72..3.60) + chamfered corner gussets
    b.add_box((0.0, 0.0, 3.16), (2.40, 0.46, 0.88), mat="mil_interior_wall", bucket="chunky")
    b.add_box((0.0, 0.0, 2.74), (2.42, 0.54, 0.14), mat="mil_steel_dark", bucket="plate")
    for sign in (-1.0, 1.0):
        b.add_box((sign * 0.96, 0.0, 2.58), (0.36, 0.48, 0.36), mat="mil_steel_dark", bucket="plate", rot=(0, sign * math.radians(45), 0))

    # Illuminated overhead green/cyan clearance status panels & access keypads on BOTH sides!
    for fsign in (-1.0, 1.0):
        b.add_box((0.0, fsign * 0.28, 2.94), (1.16, 0.08, 0.18), mat="mil_steel_dark", bucket="frame")
        b.add_box((0.0, fsign * 0.33, 2.94), (0.98, 0.02, 0.09), mat="mil_emissive_green", bucket="raw")
        # Access terminal & manual handwheel override
        b.add_box((1.52, fsign * 0.25, 1.38), (0.26, 0.08, 0.38), mat="mil_steel_dark", bucket="frame")
        b.add_box((1.52, fsign * 0.30, 1.46), (0.16, 0.02, 0.14), mat="mil_emissive_cyan", bucket="raw")
        b.add_cyl((-1.52, fsign * 0.22, 1.32), (-1.52, fsign * 0.32, 1.32), 0.025, 0.025, mat="mil_steel_dark", bucket="fine", segs=8)
        b.add_cyl((-1.52, fsign * 0.31, 1.32), (-1.52, fsign * 0.34, 1.32), 0.14, 0.14, mat="mil_accent_orange", bucket="frame", segs=12)

    # Flush threshold steel wear plate (Z = 0.0)
    b.add_box((0.0, 0.0, 0.008), (2.24, 0.56, 0.016), mat="mil_grate_floor", bucket="frame")

    b.add_socket("left", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("right", (2.0, 0.0, 0.0), (1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("portal_front", (0.0, -0.35, 0.0), (0.0, -1.0, 0.0), "door_portal")
    b.add_socket("portal_back", (0.0, +0.35, 0.0), (0.0, +1.0, 0.0), "door_portal")
    b.add_collider_box((-1.55, 0.0, 1.80), (0.90, 0.54, 3.60))
    b.add_collider_box((+1.55, 0.0, 1.80), (0.90, 0.54, 3.60))
    b.add_collider_box((0.0, 0.0, 3.16), (2.40, 0.54, 0.88))


def _build_int_stair_shaft_4m(b: MilBuilder) -> None:
    """Armored concrete-and-grate bunker staircase climbing 3.6m (bottom at Y=-2.0, top at Y=+2.0!)."""
    # Base floor concrete sub-deck under stair bay (Z = -0.36..0.0)
    b.add_box((0.0, 0.0, -0.18), (4.0, 4.0, 0.36), mat="mil_concrete_dark", bucket="chunky")

    # Wide 1.92m armored steel-stringer staircase centered in X (X in [-0.96, +0.96])
    # Climbs smoothly from Y = -1.90, Z = 0.0 up to Y = +1.70, Z = 3.60, plus top landing Y = +1.70..+2.05!
    n_steps = 18
    y_start = -1.86
    y_end = +1.64
    run_total = y_end - y_start
    step_run = run_total / n_steps
    step_rise = GRID_H / n_steps

    # Heavy twin diagonal steel I-beam stringers supporting treads
    for sx in (-1.00, +1.00):
        b.add_ibeam((sx, y_start - 0.08, -0.05), (sx, y_end + 0.08, GRID_H - 0.05), depth=0.32, flange_w=0.14, up_hint=(1, 0, 0), mat="mil_steel_dark")

    # Under-stair brutalist concrete structural support pier & cross-bracing
    b.add_box((0.0, +1.25, 1.35), (1.90, 0.85, 2.70), mat="mil_concrete", bucket="chunky")
    for sx in (-0.96, +0.96):
        b.add_ibeam((sx, 0.0, 0.0), (sx, 0.0, 1.72), depth=0.18, flange_w=0.14, mat="mil_steel_dark")

    # 18 Bevelled anti-slip grated steel treads w/ yellow safety nosing + amber low-level step lights!
    for i in range(n_steps):
        ty = y_start + (i + 0.5) * step_run
        tz = (i + 1) * step_rise
        b.add_box((0.0, ty, tz - 0.032), (1.92, step_run + 0.05, 0.055), mat="mil_grate_floor", bucket="frame")
        b.add_box((0.0, ty - step_run * 0.48, tz - 0.012), (1.90, 0.032, 0.024), mat="mil_hazard_yellow", bucket="fine")
        if i in (2, 7, 12, 16):
            b.add_box((-0.94, ty, tz + 0.06), (0.04, 0.14, 0.04), mat="mil_emissive_amber", bucket="raw")
            b.add_box((+0.94, ty, tz + 0.06), (0.04, 0.14, 0.04), mat="mil_emissive_amber", bucket="raw")

    # Top arrival landing deck (Y in [+1.64, +2.04], Z = 3.60) + flanking upper walkway lips
    b.add_box((0.0, +1.84, GRID_H - 0.12), (4.0, 0.44, 0.24), mat="mil_concrete", bucket="chunky")
    b.add_box((0.0, +1.84, GRID_H - 0.01), (2.10, 0.42, 0.02), mat="mil_grate_floor", bucket="frame")

    # Heavy yellow tubular steel pipe handrails climbing BOTH sides of the stairs + upper safety rails!
    for sx in (-1.00, +1.00):
        b.add_handrail([(sx, y_start, 0.0), (sx, y_end, GRID_H), (sx, 1.96, GRID_H)], height=1.05, kickplate=True)
    # Upper floor cutout safety guardrails on the flanking decks (so nobody falls into the stairwell!)
    b.add_handrail([(-1.95, 1.72, GRID_H), (-1.00, 1.72, GRID_H)], height=1.05, kickplate=True)
    b.add_handrail([(+1.00, 1.72, GRID_H), (+1.95, 1.72, GRID_H)], height=1.05, kickplate=True)

    b.add_socket("stair_bottom", (0.0, -2.0, 0.0), (0.0, -1.0, 0.0), "stair_bottom")
    b.add_socket("stair_top", (0.0, +2.0, GRID_H), (0.0, +1.0, 0.0), "stair_top")
    b.add_collider_box((0.0, 0.0, -0.18), (4.0, 4.0, 0.36))


def _build_int_tactical_holo_table(b: MilBuilder) -> None:
    """Hero octagonal military command holo-table w/ glowing 3D terrain/orbital contours & touch panels!"""
    def oct_pts(r: float, ch: float) -> list[tuple[float, float]]:
        return [
            (-r + ch, -r), (r - ch, -r), (r, -r + ch), (r, r - ch),
            (r - ch, r), (-r + ch, r), (-r, r - ch), (-r, -r + ch),
        ]

    # Stepped heavy armored octagonal pedestal base w/ glowing recessed cyan floor trim ring!
    b.add_prism(oct_pts(1.36, 0.40), 0.0, 0.14, mat="mil_steel_dark", bucket="plate")
    b.add_prism(oct_pts(1.24, 0.36), 0.14, 0.21, mat="mil_emissive_cyan", bucket="raw")
    b.add_tapered_prism(oct_pts(1.22, 0.36), oct_pts(1.04, 0.31), 0.20, 0.72, mat="mil_armor_plate", bucket="plate")
    # Heavy cantilevered octagonal console table rim (Z = 0.72..1.00)
    b.add_tapered_prism(oct_pts(1.06, 0.32), oct_pts(1.52, 0.45), 0.72, 0.94, mat="mil_steel_dark", bucket="plate")
    b.add_prism(oct_pts(1.52, 0.45), 0.94, 1.02, mat="mil_armor_plate", bucket="plate")
    # Recessed dark glass holo-emitter projection well at center (Z = 0.96..1.04)
    b.add_cyl((0.0, 0.0, 0.96), (0.0, 0.0, 1.04), 1.04, 1.00, mat="mil_steel_dark", bucket="frame", segs=24)
    b.add_cyl((0.0, 0.0, 1.02), (0.0, 0.0, 1.045), 0.96, 0.96, mat="mil_glass_ballistic", bucket="raw", segs=24)
    b.add_cyl((0.0, 0.0, 1.03), (0.0, 0.0, 1.052), 0.99, 0.97, mat="mil_emissive_cyan", bucket="raw", segs=24)

    # 8 Angled ruggedized operator touch-control console panels around the octagonal rim!
    for k in range(8):
        ang = k * math.pi * 0.25
        nx, ny = math.cos(ang), math.sin(ang)
        px, py = nx * 1.28, ny * 1.28
        b.add_box((px, py, 1.04), (0.64, 0.30, 0.06), mat="mil_steel_dark", bucket="frame", rot=(0.24, 0.0, ang + math.pi * 0.5))
        b.add_box((px, py, 1.075), (0.48, 0.18, 0.02), mat="mil_emissive_cyan" if k % 2 == 0 else "mil_emissive_amber", bucket="raw", rot=(0.24, 0.0, ang + math.pi * 0.5))
        # Physical armored corner grab-rails & status LEDs
        gx, gy = math.cos(ang + math.pi * 0.125) * 1.46, math.sin(ang + math.pi * 0.125) * 1.46
        b.add_box((gx, gy, 0.98), (0.14, 0.14, 0.14), mat="mil_hazard_yellow", bucket="fine", rot=(0, 0, ang))

    # GLOWING 3D HOLOGRAPHIC TOPOGRAPHIC TERRAIN & ORBITAL TACTICAL PROJECTION (Z = 1.08..1.72m!)
    # Sculpted topographic ridge contour rings rising out of the emitter table!
    for lvl, (rx, ry, z_h, mat_h) in enumerate((
        (0.84, 0.78, 1.12, "mil_emissive_cyan"),
        (0.68, 0.60, 1.20, "mil_emissive_cyan"),
        (0.50, 0.44, 1.30, "mil_emissive_cyan"),
        (0.32, 0.28, 1.40, "mil_emissive_cyan"),
        (0.16, 0.14, 1.48, "mil_emissive_amber"),
    )):
        pts_ring = []
        n_seg = 24
        for i in range(n_seg + 1):
            a = (2.0 * math.pi * i) / n_seg
            wob = 1.0 + 0.14 * math.sin(a * 3.0 + lvl * 0.7) + 0.08 * math.cos(a * 5.0)
            pts_ring.append(Vector((math.cos(a) * rx * wob + 0.06 * lvl, math.sin(a) * ry * wob - 0.04 * lvl, z_h)))
        b.add_tube_path(pts_ring, radius=0.011, mat=mat_h, bucket="raw", radial_segs=6, cap_ends=False)

    # Holographic tactical grid crosshair lines across base plane (Z = 1.09m)
    for g in (-0.60, -0.30, 0.0, +0.30, +0.60):
        span = math.sqrt(max(0.05, 0.88 * 0.88 - g * g))
        b.add_cyl((-span, g, 1.08), (+span, g, 1.08), 0.006, 0.006, mat="mil_emissive_cyan", bucket="raw", segs=6)
        b.add_cyl((g, -span, 1.08), (g, +span, 1.08), 0.006, 0.006, mat="mil_emissive_cyan", bucket="raw", segs=6)

    # Floating holographic orbital defense ring & tactical amber/red target pins!
    orb_pts = [Vector((math.cos(a) * 0.76, math.sin(a) * 0.76, 1.56 + 0.12 * math.sin(a))) for a in np.linspace(0, 2.0 * math.pi, 33)]
    b.add_tube_path(orb_pts, radius=0.012, mat="mil_emissive_amber", bucket="raw", radial_segs=6, cap_ends=False)
    for px, py, pz, pm in (
        (-0.42, -0.32, 1.38, "mil_emissive_red"),
        (+0.48, -0.25, 1.34, "mil_emissive_red"),
        (+0.08, +0.18, 1.58, "mil_emissive_green"),
        (-0.26, +0.44, 1.32, "mil_emissive_amber"),
    ):
        b.add_cyl((px, py, 1.08), (px, py, pz), 0.007, 0.007, mat=pm, bucket="raw", segs=6)
        b.add_box((px, py, pz + 0.04), (0.075, 0.075, 0.075), mat=pm, bucket="raw", rot=(0.6, 0.6, 0.4))

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, 0.0, 0.55), (3.0, 3.0, 1.10))


def _build_int_comms_console_bank(b: MilBuilder) -> None:
    """Multi-bay rugged military radio/radar workstation desk w/ 4 glowing screens, racks & 2 swivel chairs."""
    # Main bolted heavy steel C-frame tactical desk (3.20m wide x 1.05m deep, facing -Y!)
    b.add_box((0.0, 0.10, 0.76), (3.20, 0.96, 0.10), mat="mil_steel_dark", bucket="plate")
    for sx in (-1.48, -0.50, +0.50, +1.48):
        b.add_box((sx, 0.16, 0.38), (0.14, 0.84, 0.74), mat="mil_armor_plate", bucket="plate")
    b.add_box((0.0, 0.48, 0.40), (3.10, 0.16, 0.74), mat="mil_steel_dark", bucket="plate")

    # Upper angled military comms & cryptographic transceiver rack cabinet (Z = 0.82..2.08)
    b.add_box((0.0, 0.34, 1.44), (3.16, 0.48, 1.24), mat="mil_armor_plate", bucket="plate")
    b.add_box((0.0, 0.24, 2.08), (3.24, 0.72, 0.12), mat="mil_steel_dark", bucket="plate")
    # Overhead console task light bar casting warm/cyan light on the switches!
    b.add_box((0.0, -0.06, 2.00), (2.75, 0.12, 0.05), mat="mil_emissive_warm", bucket="raw")

    # 4 Angled glowing tactical monitors (radar sweep, sector map, oscilloscope, comms telemetry!)
    screen_specs = [
        (-1.12, 1.48, "mil_emissive_cyan"),
        (-0.38, 1.50, "mil_emissive_amber"),
        (+0.38, 1.50, "mil_emissive_green"),
        (+1.12, 1.48, "mil_emissive_cyan"),
    ]
    for sx, sz, smat in screen_specs:
        b.add_box((sx, 0.06, sz), (0.68, 0.10, 0.50), mat="mil_steel_dark", bucket="frame", rot=(0.14, 0.0, 0.0))
        b.add_box((sx, 0.00, sz), (0.58, 0.03, 0.40), mat=smat, bucket="raw", rot=(0.14, 0.0, 0.0))
        # Upper status bar LEDs & rack-mount grab handles
        for hx in (-0.31, +0.31):
            b.add_cyl((sx + hx, 0.02, sz - 0.14), (sx + hx, 0.02, sz + 0.14), 0.012, 0.012, mat="mil_chrome_rod", bucket="fine", segs=8)
        b.add_box((sx, 0.08, 1.88), (0.62, 0.12, 0.18), mat="mil_steel_dark", bucket="frame")
        for lx in (-0.20, -0.07, +0.07, +0.20):
            b.add_box((sx + lx, 0.01, 1.88), (0.06, 0.02, 0.06), mat="mil_emissive_red" if lx > 0.15 else "mil_emissive_green", bucket="raw")

    # Sloped tactical switch banks, illuminated keyboards, joysticks & coiled radio handset on desktop!
    for kx in (-0.92, +0.92):
        b.add_box((kx, -0.14, 0.85), (0.78, 0.34, 0.08), mat="mil_steel_dark", bucket="frame", rot=(0.20, 0.0, 0.0))
        b.add_box((kx, -0.16, 0.89), (0.58, 0.22, 0.02), mat="mil_emissive_amber", bucket="raw", rot=(0.20, 0.0, 0.0))
    b.add_box((0.0, -0.12, 0.86), (0.66, 0.36, 0.10), mat="mil_armor_olive", bucket="frame", rot=(0.24, 0.0, 0.0))
    # Radar trackball & tactical toggle switches
    b.add_cyl((0.0, -0.14, 0.90), (0.0, -0.14, 1.04), 0.022, 0.016, mat="mil_steel_dark", bucket="fine", segs=8)
    b.add_cyl((0.0, -0.14, 1.03), (0.0, -0.14, 1.08), 0.036, 0.030, mat="mil_accent_orange", bucket="fine", segs=10)
    b.add_sagging_cable((-1.42, 0.06, 1.25), (-1.42, -0.22, 0.84), sag=0.14, strands=1, radius=0.014, mats=("mil_cable_black",))

    # 2 Detailed ergonomic armored swivel operator chairs tucked cleanly in front of desk (Y = -0.78)
    for cx, cyaw in ((-0.88, 0.18), (+0.88, -0.22)):
        # 5-star rolling pedestal base
        b.add_cyl((cx, -0.78, 0.08), (cx, -0.78, 0.46), 0.042, 0.036, mat="mil_chrome_rod", bucket="frame", segs=10)
        for k in range(5):
            ang = k * (2.0 * math.pi / 5.0) + cyaw
            fx, fy = cx + math.cos(ang) * 0.32, -0.78 + math.sin(ang) * 0.32
            b.add_strut((cx, -0.78, 0.10), (fx, fy, 0.05), w=0.04, h=0.04, mat="mil_steel_dark", bucket="frame")
            b.add_cyl((fx, fy, 0.0), (fx, fy, 0.055), 0.032, 0.032, mat="mil_cable_black", bucket="fine", segs=8)
        # Padded armored seat pan, contoured backrest & armrests
        b.add_box((cx, -0.78, 0.48), (0.48, 0.46, 0.09), mat="mil_cable_black", bucket="plate", rot=(0, 0, cyaw))
        b.add_box((cx - math.sin(cyaw) * 0.22, -0.78 - math.cos(cyaw) * 0.22, 0.82), (0.46, 0.09, 0.56), mat="mil_armor_olive", bucket="plate", rot=(-0.12, 0, cyaw))

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, 0.0, 1.05), (3.3, 1.6, 2.1))


def _build_int_armory_rack_4m(b: MilBuilder) -> None:
    """Illuminated 3.6m tactical rifle/carbine clamp rack, ammo crate shelf & armored EVA helmet pegs."""
    # Heavy bolted perforated steel armory cabinet frame (3.60m wide x 0.82m deep x 2.52m tall, facing -Y!)
    b.add_box((0.0, 0.0, 0.10), (3.60, 0.82, 0.20), mat="mil_steel_dark", bucket="plate")
    b.add_box((0.0, 0.36, 1.32), (3.56, 0.10, 2.40), mat="mil_armor_plate", bucket="plate")
    b.add_box((0.0, 0.0, 2.48), (3.64, 0.88, 0.14), mat="mil_steel_dark", bucket="plate")
    for sx in (-1.74, -0.58, +0.58, +1.74):
        b.add_box((sx, 0.0, 1.30), (0.10, 0.78, 2.36), mat="mil_steel_dark", bucket="plate")

    # Overhead warm-amber illuminated armory worklight strip + hazard valance!
    b.add_box((0.0, -0.34, 2.42), (3.44, 0.12, 0.08), mat="mil_hazard_yellow", bucket="frame")
    b.add_box((0.0, -0.26, 2.38), (3.36, 0.10, 0.04), mat="mil_emissive_warm", bucket="raw")

    # Lower locked ammo crate shelf (Z = 0.78m) stacked with olive/yellow tactical ammo cans!
    b.add_box((0.0, 0.0, 0.76), (3.48, 0.74, 0.07), mat="mil_steel_dark", bucket="plate")
    for ax in (-1.42, -0.96, -0.28, +0.22, +0.96, +1.40):
        b.add_box((ax, -0.04, 0.42), (0.38, 0.56, 0.40), mat="mil_armor_olive", bucket="frame")
        b.add_box((ax, -0.33, 0.48), (0.28, 0.03, 0.06), mat="mil_hazard_yellow", bucket="fine")
        b.add_box((ax, -0.33, 0.58), (0.14, 0.04, 0.04), mat="mil_steel_dark", bucket="fine")

    # 8 High-poly military pulse rifles clamped vertically across the center & left weapon bays!
    # Weapon buttstock rail & upper barrel clamp bar
    b.add_box((-0.58, 0.10, 0.82), (2.22, 0.24, 0.05), mat="mil_steel_dark", bucket="frame")
    b.add_box((-0.58, 0.22, 1.72), (2.22, 0.12, 0.08), mat="mil_steel_dark", bucket="frame")
    rifle_xs = [-1.52, -1.26, -1.00, -0.74, -0.36, -0.10, +0.16, +0.42]
    for rx in rifle_xs:
        b.add_pulse_rifle((rx, 0.10, 0.84), yaw=0.0, vertical=True)
        # Locking barrel clamp collar
        b.add_box((rx, 0.16, 1.72), (0.09, 0.14, 0.08), mat="mil_accent_orange", bucket="fine")

    # Right bay (X in [+0.62, +1.70]): EVA Armored Helmet Pegs + 4 Sculpted Military EVA Helmets + Chest Armor!
    b.add_box((1.16, 0.06, 1.56), (1.06, 0.64, 0.06), mat="mil_steel_dark", bucket="frame")
    b.add_box((1.16, 0.06, 2.04), (1.06, 0.64, 0.06), mat="mil_steel_dark", bucket="frame")
    for hx, hz, hyaw in ((0.88, 1.76, 0.15), (1.42, 1.76, -0.18), (0.88, 2.22, 0.08), (1.42, 2.22, -0.10)):
        b.add_cyl((hx, 0.04, hz - 0.16), (hx, 0.04, hz - 0.04), 0.024, 0.024, mat="mil_chrome_rod", bucket="fine", segs=8)
        b.add_eva_helmet((hx, 0.04, hz), yaw=hyaw, scale=0.96)
    # Hanging tactical ceramic chest-rig armor carrier below helmet shelf!
    b.add_box((1.16, 0.12, 1.16), (0.44, 0.16, 0.54), mat="mil_armor_olive", bucket="plate")
    b.add_box((1.16, 0.02, 1.24), (0.34, 0.06, 0.28), mat="mil_steel_dark", bucket="frame")
    for px in (1.02, 1.16, 1.30):
        b.add_box((px, -0.02, 1.00), (0.10, 0.08, 0.16), mat="mil_canvas_bag", bucket="fine")

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, 0.0, 1.26), (3.65, 0.90, 2.52))


def _build_int_barracks_bunk_4m(b: MilBuilder) -> None:
    """Rugged steel military double-bunk & footlocker unit w/ folded gear, reading sconces & gear locker."""
    # Main double-decker bolted tubular steel bunk frame (X in [-1.68, +0.62], Y in [-0.52, +0.52], Z in [0, 2.28])
    for px in (-1.64, +0.58):
        for py in (-0.50, +0.50):
            b.add_cyl((px, py, 0.0), (px, py, 2.26), 0.038, 0.038, mat="mil_steel_dark", bucket="frame", segs=10)
    # Lower & upper bunk bed frames + anti-roll upper safety rail
    for zb in (0.56, 1.56):
        b.add_box((-0.53, 0.0, zb), (2.28, 1.04, 0.09), mat="mil_armor_plate", bucket="plate")
        # Sculpted mattress + folded tactical olive wool blanket + pillow!
        b.add_box((-0.53, 0.0, zb + 0.11), (2.14, 0.92, 0.14), mat="mil_canvas_bag", bucket="plate")
        b.add_sculpted_sandbag((-1.32, 0.0, zb + 0.22), size=(0.38, 0.68, 0.15), seed=41 + int(zb * 10), mat="mil_med_white")
        b.add_sculpted_sandbag((+0.12, 0.0, zb + 0.23), size=(0.62, 0.86, 0.14), seed=55 + int(zb * 10), mat="mil_armor_olive")
        # Recessed individual warm reading sconce at bunk head!
        b.add_box((-1.58, 0.42, zb + 0.46), (0.14, 0.12, 0.22), mat="mil_steel_dark", bucket="frame")
        b.add_box((-1.52, 0.36, zb + 0.46), (0.04, 0.08, 0.14), mat="mil_emissive_amber", bucket="raw")

    # Upper bunk safety guardrail & vertical steel climb ladder (-Y front face)
    b.add_cyl((-1.25, -0.50, 1.98), (+0.15, -0.50, 1.98), 0.022, 0.022, mat="mil_steel_dark", bucket="frame", segs=8)
    for lx in (+0.18, +0.54):
        b.add_cyl((lx, -0.54, 0.02), (lx, -0.54, 1.92), 0.022, 0.022, mat="mil_hazard_yellow", bucket="frame", segs=8)
    for zr in (0.36, 0.68, 1.00, 1.32, 1.64):
        b.add_cyl((0.18, -0.54, zr), (0.54, -0.54, zr), 0.016, 0.016, mat="mil_steel_dark", bucket="fine", segs=8)
    # Rear steel privacy/mounting back panel
    b.add_box((-0.53, +0.52, 1.15), (2.26, 0.06, 2.22), mat="mil_armor_plate", bucket="plate")

    # 2 Heavy bolted military footlockers stowed neatly underneath lower bunk!
    for fx in (-1.08, -0.02):
        b.add_box((fx, -0.04, 0.22), (0.86, 0.68, 0.40), mat="mil_armor_olive", bucket="plate")
        b.add_box((fx, -0.04, 0.41), (0.88, 0.70, 0.06), mat="mil_steel_dark", bucket="frame")
        b.add_box((fx, -0.39, 0.38), (0.14, 0.05, 0.10), mat="mil_hazard_yellow", bucket="fine")

    # Attached tall steel personal gear locker (X in [+0.68, +1.64], Z in [0, 2.28]) w/ louvered vent doors!
    b.add_box((1.16, 0.0, 1.14), (0.96, 1.04, 2.28), mat="mil_armor_plate", bucket="plate")
    for dx in (0.92, 1.40):
        b.add_box((dx, -0.53, 1.14), (0.44, 0.04, 2.14), mat="mil_armor_olive", bucket="frame")
        for zl in (1.72, 1.82, 1.92, 2.02):
            b.add_box((dx, -0.555, zl), (0.30, 0.02, 0.03), mat="mil_steel_dark", bucket="fine")
        b.add_box((dx + 0.14, -0.56, 1.14), (0.04, 0.05, 0.14), mat="mil_chrome_rod", bucket="fine")

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, 0.0, 1.15), (3.4, 1.15, 2.3))


# ===========================================================================
# CATEGORY 4: Perimeter & Battlefield Storytelling Props (6 parts)
# ===========================================================================

def _build_sandbag_barricade(b: MilBuilder) -> None:
    """Sculpted defensive cover arc built from 42+ pillowed stacked sandbags & steel ammo cans."""
    # Curved horseshoe arc (radius ~1.75m, spanning ~105 deg, 6 staggered stretcher-bond courses up to 1.08m!)
    radius = 1.72
    courses = 6
    seed = 200
    for c in range(courses):
        z = 0.085 + c * 0.165
        n_bags = 8 if c % 2 == 0 else 7
        span_deg = 98.0 if c % 2 == 0 else 86.0
        for i in range(n_bags):
            frac = 0.5 if n_bags == 1 else i / (n_bags - 1)
            ang = math.radians(-span_deg * 0.5 + frac * span_deg)
            # Slight alternating depth & organic jitter
            r = radius + (0.02 if c % 2 == 0 else -0.02) + 0.015 * math.sin(seed * 1.3)
            px = r * math.sin(ang)
            py = -r * math.cos(ang) + 1.35
            # Leave slight center rifle-rest notch on top course!
            if c == courses - 1 and abs(frac - 0.5) < 0.14:
                continue
            b.add_sculpted_sandbag((px, py, z), size=(0.56, 0.34, 0.18), rot_z=ang, seed=seed, mat="mil_canvas_bag")
            seed += 1

    # Rear second reinforcing base tier behind center of arc (2 courses)
    for c in range(2):
        z = 0.085 + c * 0.165
        for i in range(4):
            ang = math.radians(-24.0 + i * 16.0)
            px = (radius - 0.34) * math.sin(ang)
            py = -(radius - 0.34) * math.cos(ang) + 1.35
            b.add_sculpted_sandbag((px, py, z), size=(0.54, 0.32, 0.18), rot_z=ang, seed=seed, mat="mil_canvas_bag")
            seed += 1

    # Heavy olive steel .50-cal ammo cans & spare barrel crate tucked cleanly behind the barricade (+Y side!)
    ammo_cans = [
        (-0.55, 0.22, 0.14, 0.22), (-0.18, 0.30, 0.14, -0.14),
        (-0.36, 0.26, 0.40, 0.06), (+0.58, 0.20, 0.14, -0.35),
    ]
    for ax, ay, az, ayaw in ammo_cans:
        b.add_box((ax, ay, az), (0.34, 0.18, 0.26), mat="mil_armor_olive", bucket="frame", rot=(0, 0, ayaw))
        b.add_box((ax, ay, az + 0.135), (0.36, 0.20, 0.03), mat="mil_steel_dark", bucket="fine", rot=(0, 0, ayaw))
    # Armored bipod/weapon rest stake & portable comms handset box
    b.add_box((0.92, 0.35, 0.18), (0.54, 0.38, 0.34), mat="mil_wood_crate", bucket="plate", rot=(0, 0, -0.25))

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, 0.0, 0.55), (3.1, 1.3, 1.1))


def _build_comms_field_crate_stack(b: MilBuilder) -> None:
    """Rugged pelican-style weapon cases, encrypted satellite relay box & coiled Bezier cable reel."""
    # Slotted military composite cargo pallet (1.75m x 1.35m x 0.16m)
    for py in (-0.54, 0.0, +0.54):
        b.add_box((0.0, py, 0.06), (1.72, 0.16, 0.12), mat="mil_wood_crate", bucket="frame")
    for px in np.linspace(-0.78, 0.78, 7):
        b.add_box((float(px), 0.0, 0.14), (0.19, 1.32, 0.04), mat="mil_wood_crate", bucket="frame")

    # Lower twin rugged ribbed Pelican weapon & electronics hardcases
    def add_pelican(pos, sz, yaw, mat_case):
        b.add_box(pos, sz, mat=mat_case, bucket="plate", rot=(0, 0, yaw))
        # Structural lid stiffening ribs & steel corner latches
        rot_m = Matrix.Rotation(yaw, 3, "Z")
        for k in (-0.30, 0.0, +0.30):
            off = rot_m @ Vector((k * sz[0], 0.0, sz[2] * 0.51))
            b.add_box(tuple(Vector(pos) + off), (0.06, sz[1] * 0.92, 0.03), mat="mil_steel_dark", bucket="fine", rot=(0, 0, yaw))
        for lx in (-0.32, +0.32):
            off = rot_m @ Vector((lx * sz[0], -sz[1] * 0.51, 0.04))
            b.add_box(tuple(Vector(pos) + off), (0.08, 0.04, 0.14), mat="mil_hazard_yellow", bucket="fine", rot=(0, 0, yaw))

    add_pelican((-0.34, -0.22, 0.42), (1.06, 0.62, 0.50), 0.05, "mil_armor_olive")
    add_pelican((+0.48, +0.26, 0.38), (0.76, 0.68, 0.42), -0.14, "mil_armor_plate")
    add_pelican((-0.32, +0.34, 0.36), (0.78, 0.48, 0.38), 0.02, "mil_cable_black")

    # Deployed encrypted tactical field relay unit perched on top w/ folding dish & glowing LEDs!
    b.add_box((-0.34, -0.20, 0.86), (0.64, 0.46, 0.36), mat="mil_steel_dark", bucket="plate", rot=(0, 0, 0.08))
    b.add_box((-0.34, -0.44, 0.88), (0.48, 0.03, 0.22), mat="mil_emissive_cyan", bucket="raw", rot=(0, 0, 0.08))
    b.add_cyl((-0.34, -0.14, 1.04), (-0.34, -0.14, 1.48), 0.032, 0.026, mat="mil_steel_brushed", bucket="frame", segs=10)
    b.add_cyl((-0.34, -0.14, 1.56), (-0.34, -0.34, 1.72), 0.36, 0.08, mat="mil_steel_brushed", bucket="plate", segs=16)

    # Heavy steel A-frame field comms cable reel wound w/ coiled Bezier cable + trailing loop!
    rx, ry = 0.54, -0.34
    for sx in (-0.22, +0.22):
        b.add_cyl((rx + sx, ry, 0.50), (rx + sx, ry, 0.50), 0.01, 0.01, mat="mil_steel_dark", bucket="fine", segs=6)
        b.add_cyl((rx + sx - 0.018, ry, 0.50), (rx + sx + 0.018, ry, 0.50), 0.32, 0.32, mat="mil_accent_orange", bucket="frame", segs=16)
    b.add_cyl((rx - 0.22, ry, 0.50), (rx + 0.22, ry, 0.50), 0.24, 0.24, mat="mil_cable_black", bucket="frame", segs=16)
    # Coiled loose Bezier cable lying on the ground beside pallet!
    coil_pts = []
    for i in range(45):
        t = i / 44.0
        ang = t * 3.0 * 2.0 * math.pi
        rad = 0.28 + 0.07 * t
        coil_pts.append(Vector((rx + 0.58 + math.cos(ang) * rad, ry - 0.22 + math.sin(ang) * rad, 0.026 + 0.022 * t)))
    b.add_tube_path(coil_pts, radius=0.020, mat="mil_cable_black", bucket="cable", radial_segs=7)
    b.add_sagging_cable((-0.02, -0.22, 0.82), (rx, ry, 0.50), sag=0.18, strands=1, radius=0.018, mats=("mil_accent_orange",))

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, 0.0, 0.70), (2.2, 1.5, 1.4))


def _build_spotlight_tripod_tower(b: MilBuilder) -> None:
    """Armored perimeter searchlight mast w/ generator box, splayed tripod legs & dual blazing lamps."""
    # Portable armored diesel/cell field generator box anchoring the base (0.95m x 0.68m x 0.66m)
    b.add_box((0.0, 0.14, 0.36), (0.94, 0.66, 0.64), mat="mil_armor_olive", bucket="plate")
    b.add_box((0.0, 0.14, 0.05), (1.02, 0.74, 0.10), mat="mil_steel_dark", bucket="frame")
    b.add_box((0.0, -0.20, 0.44), (0.48, 0.04, 0.24), mat="mil_steel_dark", bucket="frame")
    b.add_box((-0.12, -0.22, 0.48), (0.14, 0.02, 0.08), mat="mil_emissive_green", bucket="raw")
    b.add_box((+0.12, -0.22, 0.48), (0.14, 0.02, 0.08), mat="mil_emissive_amber", bucket="raw")
    # Exhaust muffler stack
    b.add_cyl((0.36, 0.36, 0.68), (0.36, 0.36, 1.05), 0.045, 0.040, mat="mil_corrugated_rust", bucket="frame", segs=10)

    # 3 Heavy splayed telescoping outrigger tripod legs + leveling footpads
    for k in range(3):
        ang = math.radians(30.0 + k * 120.0)
        fx, fy = math.cos(ang) * 1.12, math.sin(ang) * 1.12
        b.add_strut((0.0, 0.0, 1.15), (fx, fy, 0.08), w=0.075, h=0.075, mat="mil_steel_dark", bucket="frame")
        b.add_strut((0.0, 0.0, 0.42), (fx * 0.72, fy * 0.72, 0.36), w=0.048, h=0.048, mat="mil_hazard_yellow", bucket="frame")
        b.add_cyl((fx, fy, 0.0), (fx, fy, 0.09), 0.16, 0.12, mat="mil_steel_dark", bucket="plate", segs=8)

    # Telescoping armored mast climbing to Z = 3.25m + coiled spiral power cable!
    b.add_cyl((0.0, 0.0, 0.65), (0.0, 0.0, 2.05), 0.078, 0.072, mat="mil_steel_dark", bucket="frame", segs=12)
    b.add_cyl((0.0, 0.0, 2.00), (0.0, 0.0, 3.22), 0.052, 0.048, mat="mil_chrome_rod", bucket="frame", segs=12)
    spiral_pts = [Vector((math.cos(t * 22.0) * 0.11, math.sin(t * 22.0) * 0.11, 0.72 + t * 2.42)) for t in np.linspace(0, 1, 48)]
    b.add_tube_path(spiral_pts, radius=0.015, mat="mil_cable_black", bucket="cable", radial_segs=6)

    # Crossbar yoke & twin heavy armored high-intensity perimeter searchlight housings!
    b.add_box((0.0, 0.0, 3.24), (1.06, 0.12, 0.10), mat="mil_hazard_yellow", bucket="frame")
    for sx in (-0.38, +0.38):
        b.add_box((sx, 0.02, 3.44), (0.42, 0.36, 0.36), mat="mil_armor_plate", bucket="plate", rot=(0.24, 0.0, 0.0))
        # Rear heat-sink cooling fins
        for fz in (-0.11, -0.04, +0.04, +0.11):
            b.add_box((sx, 0.22, 3.44 + fz), (0.36, 0.08, 0.025), mat="mil_steel_dark", bucket="fine", rot=(0.24, 0.0, 0.0))
        # Blazing warm-white searchlight lens + protective steel wire cage bars
        b.add_box((sx, -0.17, 3.40), (0.34, 0.04, 0.28), mat="mil_emissive_warm", bucket="raw", rot=(0.24, 0.0, 0.0))
        for gx in (-0.10, 0.0, +0.10):
            b.add_cyl((sx + gx, -0.19, 3.26), (sx + gx, -0.15, 3.55), 0.009, 0.009, mat="mil_steel_dark", bucket="fine", segs=6)

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, 0.0, 1.75), (1.8, 1.8, 3.5))


def _build_tank_trap_hedgehog(b: MilBuilder) -> None:
    """Riveted heavy steel anti-vehicle Czech-hedgehog obstacle built from 3 crossing structural I-beams."""
    # Center raised at Z = 0.86m; 3 mutually orthogonal heavy 2.45m structural steel I-beams tilted so 3 legs rest solidly at Z = 0.0!
    c = Vector((0.0, 0.0, 0.86))
    # Orthonormal basis tilted like a cube resting on one corner (3 legs evenly spaced at 120 deg on ground!)
    dirs = [
        Vector((math.sqrt(2.0 / 3.0), 0.0, -math.sqrt(1.0 / 3.0))).normalized(),
        Vector((-math.sqrt(1.0 / 6.0), +math.sqrt(1.0 / 2.0), -math.sqrt(1.0 / 3.0))).normalized(),
        Vector((-math.sqrt(1.0 / 6.0), -math.sqrt(1.0 / 2.0), -math.sqrt(1.0 / 3.0))).normalized(),
    ]
    half_L = 1.38
    for idx, d in enumerate(dirs):
        p_foot = c + d * half_L
        p_tip = c - d * half_L
        # Offset each beam slightly from center so their webs seat against gusset plates realistically
        off = dirs[(idx + 1) % 3] * 0.06
        b.add_ibeam(tuple(p_foot + off), tuple(p_tip + off), depth=0.24, flange_w=0.18, web_t=0.032, flange_t=0.034, mat="mil_armor_plate")
        # Welded heavy steel anti-skid footplates & spiked tip caps + chipped hazard stripes!
        b.add_box(tuple(p_foot + off), (0.30, 0.30, 0.06), mat="mil_steel_dark", bucket="plate")
        b.add_cyl(tuple(p_tip + off - d * 0.16), tuple(p_tip + off - d * 0.01), 0.12, 0.03, mat="mil_corrugated_rust", bucket="frame", segs=6)
        b.add_cyl(tuple(p_tip + off + d * 0.42), tuple(p_tip + off + d * 0.24), 0.135, 0.135, mat="mil_hazard_yellow", bucket="fine", segs=6)

    # Massive bolted triangular steel center junction gusset box + hex rivets!
    b.add_box(tuple(c), (0.44, 0.44, 0.44), mat="mil_steel_dark", bucket="plate", rot=(0.45, 0.55, 0.30))
    for k in range(6):
        ang = k * math.pi / 3.0
        nx, ny = math.cos(ang), math.sin(ang)
        b.add_cyl(tuple(c + Vector((nx * 0.22, ny * 0.22, 0.04))), tuple(c + Vector((nx * 0.28, ny * 0.28, 0.04))), 0.030, 0.030, mat="mil_chrome_rod", bucket="fine", segs=6)
    # Coiled barbed wire draped around lower legs for battlefield realism!
    b.add_razor_wire_coil((-0.85, -0.55, 0.42), (+0.85, +0.45, 0.56), coil_radius=0.18, turns=6, wire_r=0.010)

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, 0.0, 0.85), (2.2, 2.2, 1.7))


def _build_medical_triage_cot(b: MilBuilder) -> None:
    """Field military triage cot, wheeled IV/trauma biometric monitor stand & open medkit chest."""
    # Folding tubular alloy military field cot (2.06m x 0.84m x 0.54m)
    for sy in (-0.38, +0.38):
        b.add_cyl((-1.02, sy, 0.50), (+1.02, sy, 0.50), 0.022, 0.022, mat="mil_steel_brushed", bucket="frame", segs=10)
    for lx in (-0.84, 0.0, +0.84):
        b.add_strut((lx, -0.36, 0.50), (lx, +0.36, 0.02), w=0.032, h=0.032, mat="mil_steel_brushed", bucket="frame")
        b.add_strut((lx, +0.36, 0.50), (lx, -0.36, 0.02), w=0.032, h=0.032, mat="mil_steel_brushed", bucket="frame")
    # Stretched canvas cot sling, pillow & folded trauma blanket
    b.add_box((0.0, 0.0, 0.52), (1.96, 0.74, 0.055), mat="mil_canvas_bag", bucket="plate")
    b.add_sculpted_sandbag((-0.76, 0.0, 0.60), size=(0.38, 0.56, 0.14), seed=311, mat="mil_med_white")
    b.add_sculpted_sandbag((+0.44, 0.0, 0.61), size=(0.76, 0.68, 0.13), seed=317, mat="mil_armor_olive")

    # Wheeled stainless IV & biometric trauma monitor stand beside head of cot (-0.52, +0.72)
    mx, my = -0.52, 0.72
    b.add_cyl((mx, my, 0.08), (mx, my, 1.88), 0.026, 0.022, mat="mil_chrome_rod", bucket="frame", segs=10)
    for k in range(4):
        ang = k * math.pi * 0.5 + 0.4
        b.add_strut((mx, my, 0.10), (mx + math.cos(ang) * 0.28, my + math.sin(ang) * 0.28, 0.05), w=0.03, h=0.03, mat="mil_steel_dark")
    # Vital-sign biometric monitor housing w/ glowing green ECG screen!
    b.add_box((mx, my - 0.06, 1.24), (0.38, 0.22, 0.30), mat="mil_med_white", bucket="plate")
    b.add_box((mx, my - 0.18, 1.25), (0.30, 0.02, 0.20), mat="mil_emissive_green", bucket="raw")
    # Overhead IV hook & translucent fluid bag + tubing
    b.add_cyl((mx - 0.14, my, 1.86), (mx + 0.14, my, 1.86), 0.012, 0.012, mat="mil_chrome_rod", bucket="fine", segs=8)
    b.add_box((mx + 0.12, my, 1.70), (0.10, 0.06, 0.22), mat="mil_glass_ballistic", bucket="raw")
    b.add_sagging_cable((mx + 0.12, my, 1.58), (-0.42, 0.12, 0.56), sag=0.14, strands=1, radius=0.008, mats=("mil_emissive_cyan",))

    # Open stenciled white/red military trauma supply chest (+0.48, +0.68)
    b.add_box((0.48, 0.68, 0.22), (0.64, 0.44, 0.42), mat="mil_med_white", bucket="plate")
    b.add_box((0.48, 0.88, 0.58), (0.64, 0.06, 0.38), mat="mil_med_white", bucket="plate", rot=(-0.22, 0, 0))
    # Red medical cross emblem on front of trauma chest
    b.add_box((0.48, 0.45, 0.22), (0.18, 0.02, 0.05), mat="mil_emissive_red", bucket="raw")
    b.add_box((0.48, 0.45, 0.22), (0.05, 0.02, 0.18), mat="mil_emissive_red", bucket="raw")

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, 0.20, 0.80), (2.2, 1.4, 1.6))


def _build_perimeter_sensor_pylon(b: MilBuilder) -> None:
    """Sleek armored automated motion/laser perimeter sentry post w/ optics turret & status LED ring."""
    # Heavy chamfered concrete & steel ground anchor plinth (-0.5m..0.28m)
    b.add_tapered_prism(
        [(-0.48, -0.48), (0.48, -0.48), (0.48, 0.48), (-0.48, 0.48)],
        [(-0.36, -0.36), (0.36, -0.36), (0.36, 0.36), (-0.36, 0.36)],
        -0.50, 0.28, mat="mil_concrete_dark", bucket="chunky",
    )
    # Tapered chamfered octagonal armored steel column (Z = 0.28..1.92m)
    def oct_p(r: float, ch: float) -> list[tuple[float, float]]:
        return [(-r + ch, -r), (r - ch, -r), (r, -r + ch), (r, r - ch), (r - ch, r), (-r + ch, r), (-r, r - ch), (-r, -r + ch)]

    b.add_tapered_prism(oct_p(0.26, 0.08), oct_p(0.19, 0.06), 0.28, 1.88, mat="mil_armor_plate", bucket="plate")
    # Bolted armored maintenance hatch & yellow caution collar
    b.add_box((0.0, -0.23, 0.96), (0.24, 0.06, 0.56), mat="mil_steel_dark", bucket="frame")
    b.add_cyl((0.0, 0.0, 1.48), (0.0, 0.0, 1.60), 0.225, 0.22, mat="mil_hazard_yellow", bucket="fine", segs=12)
    # Glowing 360-deg perimeter status beacon ring (amber/red operational glow!)
    b.add_cyl((0.0, 0.0, 1.84), (0.0, 0.0, 1.94), 0.21, 0.21, mat="mil_emissive_amber", bucket="raw", segs=16)

    # Armored dual-lens optical/thermal/LIDAR sentry head w/ overhanging visor brow (Z = 1.94..2.42m)
    b.add_box((0.0, -0.02, 2.16), (0.38, 0.44, 0.38), mat="mil_steel_dark", bucket="plate")
    b.add_box((0.0, -0.08, 2.38), (0.44, 0.54, 0.07), mat="mil_armor_plate", bucket="plate", rot=(0.12, 0.0, 0.0))
    # Primary thermal & laser-rangefinder optics lenses facing -Y
    b.add_cyl((-0.09, -0.22, 2.18), (-0.09, -0.28, 2.18), 0.072, 0.068, mat="mil_steel_brushed", bucket="fine", segs=14)
    b.add_cyl((-0.09, -0.27, 2.18), (-0.09, -0.295, 2.18), 0.052, 0.052, mat="mil_emissive_cyan", bucket="raw", segs=12)
    b.add_cyl((+0.09, -0.22, 2.18), (+0.09, -0.28, 2.18), 0.048, 0.044, mat="mil_steel_dark", bucket="fine", segs=12)
    b.add_cyl((+0.09, -0.27, 2.18), (+0.09, -0.295, 2.18), 0.032, 0.032, mat="mil_emissive_red", bucket="raw", segs=10)

    # Angled rear solar/comms transceiver fin & whip antenna
    b.add_box((0.0, 0.28, 1.72), (0.34, 0.06, 0.58), mat="mil_steel_brushed", bucket="frame", rot=(-0.38, 0.0, 0.0))
    b.add_cyl((0.12, 0.14, 2.38), (0.12, 0.14, 3.12), 0.016, 0.006, mat="mil_steel_brushed", bucket="fine", segs=8)

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, 0.0, 1.25), (0.85, 0.85, 2.5))


# ===========================================================================
# Component Registry (EXACTLY 30 High-Poly Tier-1 Military Components!)
# ===========================================================================
MIL_COMPONENTS: dict[str, dict[str, Any]] = {
    # Category 1: Brutalist Bunker Exterior & Fortifications (9 parts)
    "mil_bunker_wall_sloped_4m": {
        "category": "1_bunker_exterior",
        "builder": _build_bunker_wall_sloped_4m,
        "interior": False,
        "desc": "Thick faceted brutalist concrete armor wall w/ tie-rod dimples, blast ribs & -4m skirt",
    },
    "mil_bunker_embrasure_4m": {
        "category": "1_bunker_exterior",
        "builder": _build_bunker_embrasure_4m,
        "interior": False,
        "desc": "Reinforced pillbox firing-slit wall w/ sloped visor, blast shutter hood & gun shelf",
    },
    "mil_bunker_blast_portal_4m": {
        "category": "1_bunker_exterior",
        "builder": _build_bunker_blast_portal_4m,
        "interior": False,
        "desc": "Heavy double-leaf armored blast airlock (open navigable 2.30m x 2.75m portal)",
        "navigable_portal": {"width": 2.30, "height": 2.75},
    },
    "mil_bunker_corner_bastion_4m": {
        "category": "1_bunker_exterior",
        "builder": _build_bunker_corner_bastion_4m,
        "interior": False,
        "desc": "Chamfered octagonal brutalist corner bunker pier w/ drainage chases & floodlight",
    },
    "mil_bunker_roof_armored_4m": {
        "category": "1_bunker_exterior",
        "builder": _build_bunker_roof_armored_4m,
        "interior": False,
        "desc": "Ribbed concrete blast-proof roof slab w/ recessed armored NBC vent hatches & parapet",
    },
    "mil_watchtower_head_4m": {
        "category": "1_bunker_exterior",
        "builder": _build_watchtower_head_4m,
        "interior": False,
        "desc": "Cantilevered 360-deg armored watchtower cupola w/ canted ballistic glass & searchlight",
        "navigable_portal": {"width": 2.30, "height": 2.75},
    },
    "mil_trench_wall_hesco_4m": {
        "category": "1_bunker_exterior",
        "builder": _build_trench_wall_hesco_4m,
        "interior": False,
        "desc": "Fortified perimeter blast wall w/ HESCO wire-mesh gabions, Jersey barriers & razor wire",
    },
    "mil_trench_gate_check_8m": {
        "category": "1_bunker_exterior",
        "builder": _build_trench_gate_check_8m,
        "interior": False,
        "desc": "8m armored vehicle/personnel checkpoint archway w/ bollards, guard booth & gantry",
        "navigable_portal": {"width": 4.70, "height": 3.85},
    },
    "mil_foundation_revetment_4m": {
        "category": "1_bunker_exterior",
        "builder": _build_foundation_revetment_4m,
        "interior": False,
        "desc": "Deep stepped -4.0m hillside concrete/steel bunker revetment apron w/ drainage culverts",
    },

    # Category 2: Defense Turrets, Sensors & Starport (6 parts)
    "mil_aa_turret_emplacement": {
        "category": "2_turrets_starport",
        "builder": _build_aa_turret_emplacement,
        "interior": False,
        "desc": "Octagonal armored AA turret w/ twin autocannons, cooling shrouds, ammo drums & optics",
    },
    "mil_radar_array_tower": {
        "category": "2_turrets_starport",
        "builder": _build_radar_array_tower,
        "interior": False,
        "desc": "Braced steel lattice & concrete radar tower w/ rotating phased-array & dish suite",
    },
    "mil_starport_pad_12m": {
        "category": "2_turrets_starport",
        "builder": _build_starport_pad_12m,
        "interior": False,
        "pad_uv_span": 12.0,
        "no_helicopter_h_verified": True,
        "desc": "Hardened 12m military sci-fi starport pad (octagonal reticle, PAD 01, ZERO H!)",
    },
    "mil_pad_blast_deflector_4m": {
        "category": "2_turrets_starport",
        "builder": _build_pad_blast_deflector_4m,
        "interior": False,
        "desc": "Riveted armored thruster blast baffle w/ cooling fins, hazard stripes & hydraulic struts",
    },
    "mil_drop_pod_barracks_4m": {
        "category": "2_turrets_starport",
        "builder": _build_drop_pod_barracks_4m,
        "interior": False,
        "desc": "Orbital-dropped armored prefab tactical shelter w/ unfolded stabilizer feet & antenna",
    },
    "mil_fuel_ammo_depot_skid": {
        "category": "2_turrets_starport",
        "builder": _build_fuel_ammo_depot_skid,
        "interior": False,
        "desc": "Armored caged ordnance & JP-8/fusion fuel depot pallet w/ blast hood & hoses",
    },

    # Category 3: Navigable Modular Bunker Interiors (9 parts)
    "mil_int_floor_armored_4m": {
        "category": "3_bunker_interiors",
        "builder": _build_int_floor_armored_4m,
        "interior": True,
        "desc": "Poured-concrete & recessed steel cable-trench bunker floor w/ yellow safety lines",
    },
    "mil_int_ribbed_ceiling_4m": {
        "category": "3_bunker_interiors",
        "builder": _build_int_ribbed_ceiling_4m,
        "interior": True,
        "desc": "Heavy concrete/steel-ribbed blast ceiling w/ HVAC ducting & caged light strips",
    },
    "mil_int_corridor_wall_4m": {
        "category": "3_bunker_interiors",
        "builder": _build_int_corridor_wall_4m,
        "interior": True,
        "desc": "Reinforced interior bunker bulkhead w/ blast ribs, recessed cabinet & pipe risers",
    },
    "mil_int_bulkhead_door_4m": {
        "category": "3_bunker_interiors",
        "builder": _build_int_bulkhead_door_4m,
        "interior": True,
        "desc": "Walkable interior blast partition w/ parted open steel leaves (2.20m x 2.70m clear)",
        "navigable_portal": {"width": 2.20, "height": 2.70},
    },
    "mil_int_stair_shaft_4m": {
        "category": "3_bunker_interiors",
        "builder": _build_int_stair_shaft_4m,
        "interior": True,
        "desc": "Armored concrete-and-grate bunker staircase climbing 3.6m w/ yellow pipe handrails",
    },
    "mil_int_tactical_holo_table": {
        "category": "3_bunker_interiors",
        "builder": _build_int_tactical_holo_table,
        "interior": True,
        "desc": "Hero octagonal command holo-table w/ glowing 3D terrain contours & orbital defense rings",
    },
    "mil_int_comms_console_bank": {
        "category": "3_bunker_interiors",
        "builder": _build_int_comms_console_bank,
        "interior": True,
        "desc": "Multi-bay rugged military radio/radar desk w/ 4 glowing screens, switches & swivel chairs",
    },
    "mil_int_armory_rack_4m": {
        "category": "3_bunker_interiors",
        "builder": _build_int_armory_rack_4m,
        "interior": True,
        "desc": "Illuminated tactical pulse-rifle rack, ammo shelf, EVA helmet pegs & chest-rig armor",
    },
    "mil_int_barracks_bunk_4m": {
        "category": "3_bunker_interiors",
        "builder": _build_int_barracks_bunk_4m,
        "interior": True,
        "desc": "Rugged steel military double-bunk, footlockers, reading sconces & personal gear locker",
    },

    # Category 4: Perimeter & Battlefield Storytelling Props (6 parts)
    "mil_sandbag_barricade": {
        "category": "4_battlefield_props",
        "builder": _build_sandbag_barricade,
        "interior": False,
        "desc": "Sculpted curved barricade of 42+ pillowed stacked sandbags & steel .50-cal ammo cans",
    },
    "mil_comms_field_crate_stack": {
        "category": "4_battlefield_props",
        "builder": _build_comms_field_crate_stack,
        "interior": False,
        "desc": "Pelican weapon hardcases, encrypted sat-relay box & coiled Bezier field cable reel",
    },
    "mil_spotlight_tripod_tower": {
        "category": "4_battlefield_props",
        "builder": _build_spotlight_tripod_tower,
        "interior": False,
        "desc": "Armored perimeter searchlight mast w/ generator box, tripod outriggers & dual lamps",
    },
    "mil_tank_trap_hedgehog": {
        "category": "4_battlefield_props",
        "builder": _build_tank_trap_hedgehog,
        "interior": False,
        "desc": "Riveted heavy steel Czech-hedgehog anti-vehicle I-beam obstacle w/ coiled barbed wire",
    },
    "mil_medical_triage_cot": {
        "category": "4_battlefield_props",
        "builder": _build_medical_triage_cot,
        "interior": True,
        "desc": "Field military triage cot, wheeled biometric IV monitor stand & open medkit chest",
    },
    "mil_perimeter_sensor_pylon": {
        "category": "4_battlefield_props",
        "builder": _build_perimeter_sensor_pylon,
        "interior": False,
        "desc": "Armored automated motion/thermal perimeter sentry post w/ glowing status beacon ring",
    },
}


def build_component(
    name: str,
    biome: str = "vesper",
    interior: bool | None = None,
) -> tuple[bpy.types.Object, bpy.types.Object | None, dict[str, Any]]:
    """Builds a single Tier-1 military component and returns (visual_obj, col_obj, metadata)."""
    spec = MIL_COMPONENTS[name]
    use_int = spec["interior"] if interior is None else interior
    b = MilBuilder(name, pad_uv_span=spec.get("pad_uv_span"))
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
        "navigable_portal": spec.get("navigable_portal"),
        "no_helicopter_h_verified": spec.get("no_helicopter_h_verified", True),
        "glb": f"{name}.glb",
        "collision_glb": f"{name}_c.glb" if col_obj is not None else None,
    }
    return obj, col_obj, meta


def export_all_components(out_dir: str = MIL_OUT_DIR, biome: str = "vesper") -> dict[str, Any]:
    """Builds and exports all 30 visual GLBs, collision GLBs, and `military_components.json`."""
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    manifest: dict[str, Any] = {
        "kit": "military_bunker",
        "grid_m": GRID_M,
        "grid_h": GRID_H,
        "biome_default": biome,
        "count": len(MIL_COMPONENTS),
        "components": {},
    }
    total_tris = 0

    for idx, name in enumerate(MIL_COMPONENTS.keys(), 1):
        clear_scene()
        obj, col_obj, meta = build_component(name, biome=biome)
        export_glb(obj, os.path.join(out_dir, f"{name}.glb"))
        if col_obj is not None:
            export_glb(col_obj, os.path.join(out_dir, f"{name}_c.glb"))
        manifest["components"][name] = meta
        total_tris += meta["tris"]
        print(f"  [{idx:02d}/{len(MIL_COMPONENTS)}] {name:30s} | {meta['tris']:6d} tris | size={meta['size']}", flush=True)

    manifest["total_tris"] = total_tris
    manifest["elapsed_s"] = round(time.time() - t0, 2)
    json_path = os.path.join(out_dir, "military_components.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[military_components] Exported {len(MIL_COMPONENTS)} parts ({total_tris:,} tris) -> {out_dir}", flush=True)
    return manifest


if __name__ == "__main__":
    export_all_components()
