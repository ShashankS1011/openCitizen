"""AAA High-Poly Nanite-Tier Ancient / Alien Ruins & Navigable Buried Vaults Kit (`ancient_ruins`).

28 Modular High-Poly Tier-1 Components on SpaceGame's Universal `4.0 m x 3.6 m` Grid,
blending weathered cyclopean stonework (subdivided + multi-octave 3D erosion/chipping
displacement + sedimentary strata) with unsettlingly precise non-human Precursor geometry
(battered trapezoidal portals, stepped obsidian/aged-bronze inlays, floating astrolabe
rings, subtle amber/cyan energy veins) and contrasting modern human archaeological survey gear.

Categories (28 parts):
  1. Monumental Exterior Megaliths & Portals (8 parts):
     - rn_monolith_portal_8m
     - rn_wall_cyclopean_4m
     - rn_wall_breached_4m
     - rn_arch_rib_broken_8m
     - rn_obelisk_spire_tall
     - rn_colonnade_pillar_4m
     - rn_causeway_stair_8m
     - rn_plinth_terrace_8m
  2. Navigable Modular Vault & Temple Interiors (10 parts):
     - rn_int_corridor_wall_4m
     - rn_int_doorway_trap_4m
     - rn_int_vault_ceiling_4m
     - rn_int_vault_breach_4m
     - rn_int_floor_glyph_4m
     - rn_int_sunken_stair_4m
     - rn_int_sanctum_rib_8m
     - rn_int_artifact_dais
     - rn_int_sarcophagus_plinth
     - rn_int_braziers_pylon
  3. Ruined Rubble, Overgrowth & Expedition Storytelling Props (10 parts):
     - rn_fallen_pillar_chunk
     - rn_rubble_mound_4m
     - rn_relic_relay_node
     - rn_carved_stele_slab
     - rn_broken_ring_arch
     - rn_stone_basin_channel
     - rn_expedition_tent_frame
     - rn_expedition_scanner_tripod
     - rn_expedition_floodlight
     - rn_expedition_crate_gear

Shared PBR Interface:
  Uses `Tools/blender/loc_kit/pbr_materials.py`:
    - get_layered_material
    - get_emissive_material
    - get_glass_material
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from typing import Any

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

RUINS_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "ruins_modular")

# Bevel / shading buckets for Nanite-ready sculpted stonework + Precursor precision inlays
RUINS_BUCKETS: dict[str, tuple[float, int, float]] = {
    "sculpt":     (0.0,    0, 62.0),  # Subdivided 3D-eroded cyclopean blocks, boulders, cloth tarps
    "cable":      (0.0,    0, 58.0),  # Coiled cables, guy-ropes, creeping roots
    "stone_cut":  (0.022,  2, 26.0),  # Precision-cut obsidian jambs, stepped lintels, sarcophagus lids
    "metal_trim": (0.011,  2, 24.0),  # Aged bronze inlay channels, astrolabe rings, expedition frames
    "fine":       (0.004,  1, 28.0),  # Clamps, tripod heads, pelican latches, glyph bars
    "raw":        (0.0,    0, 34.0),  # Bioluminescent energy veins, holographic star-core, glass tubes
}

# Semantic ancient ruins + human expedition material slots
RUINS_SLOTS: list[str] = [
    "rn_stone_primary",      # Main cyclopean sandstone / mossy limestone / arctic basalt
    "rn_stone_dark",         # Deep carved plinths, fractured inner rock, shadows, foundation skirts
    "rn_stone_carved",       # Finer relief-carved friezes, flagstones, stair treads
    "rn_obsidian",           # Smooth volcanic dark obsidian precursor slabs & monolithic trim
    "rn_bronze_aged",        # Patinated ancient precursor bronze inlays, rings & structural cores
    "rn_bronze_bright",      # Burnished precursor astrolabe accents & ceremonial fittings
    "rn_rubble_earth",       # Wind-blown sand / mossy soil / snow-packed rubble mounds
    "rn_moss_root",          # Creeping dark roots / lichen / weathered organic overhang
    "rn_glyph_cyan",         # Mysterious precursor bioluminescent cyan-teal energy veins
    "rn_glyph_amber",        # Warm ancient amber-gold sanctuary braziers & solar runes
    "rn_holo_core",          # Bright luminous star-system relic crystal core
    "rn_exp_canvas",         # Modern human archaeological survey canopy tarp (desert tan/olive)
    "rn_exp_steel",          # Modern brushed aluminum / steel tripod masts & folding table frames
    "rn_exp_orange",         # High-vis rugged archaeological survey pelican cases & scanner trim
    "rn_exp_olive",          # Rugged field gear crates, battery boxes & equipment housings
    "rn_exp_cable",          # Black rubber power cables, tripod feet, grips
    "rn_exp_map",            # Rolled topographic paper charts & field notes
    "rn_exp_glass",          # Core-sample tubes & scanner optics (Shadow Ray transparent!)
    "rn_exp_led_white",      # Crisp modern white portable expedition floodlight LEDs
    "rn_exp_laser_red",      # Archaeological LIDAR scanner laser targeting emitter
]
RUINS_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(RUINS_SLOTS)}

# Multi-biome planetary themes (exact same 28 high-poly meshes -> 3 radically different alien worlds!)
RUINS_BIOMES: dict[str, dict[str, Any]] = {
    "kharis": {
        "display_name": "Kharis Sunken Sun-Vault",
        "planet": "Kharis",
        "climate": "arid",
        "climate_ext": 0.52,
        "climate_int": 0.18,
        "wealth": 0.15,
        "wear": 0.78,
        "stone_base": "sandstone_block",
        "stone_dark_base": "red_cliff_rock",
        "stone_carved_base": "sandstone_block",
        "earth_base": "desert_dirt",
        "stone_tint": (0.94, 0.74, 0.50),
        "stone_dark_tint": (0.58, 0.36, 0.24),
        "stone_carved_tint": (0.86, 0.66, 0.44),
        "obsidian_tint": (0.12, 0.13, 0.15),
        "bronze_aged_tint": (0.64, 0.48, 0.28),
        "bronze_bright_tint": (0.88, 0.68, 0.34),
        "earth_tint": (0.88, 0.62, 0.38),
        "root_tint": (0.36, 0.26, 0.18),
        "canvas_tint": (0.84, 0.74, 0.54),
        "cyan_color": (0.14, 0.88, 0.92),
        "amber_color": (1.00, 0.64, 0.18),
        "holo_color": (0.36, 0.96, 1.00),
    },
    "arden": {
        "display_name": "Arden Moss-Bound Forest Sanctuary",
        "planet": "Arden",
        "climate": "temperate",
        "climate_ext": 0.76,
        "climate_int": 0.28,
        "wealth": 0.10,
        "wear": 0.82,
        "stone_base": "cliff_rock",
        "stone_dark_base": "cliff_rock",
        "stone_carved_base": "sandstone_block",
        "earth_base": "cliff_rock",
        "stone_tint": (0.46, 0.50, 0.44),
        "stone_dark_tint": (0.26, 0.30, 0.26),
        "stone_carved_tint": (0.52, 0.54, 0.46),
        "obsidian_tint": (0.10, 0.14, 0.13),
        "bronze_aged_tint": (0.34, 0.54, 0.44),  # Rich verdigris patina!
        "bronze_bright_tint": (0.72, 0.64, 0.36),
        "earth_tint": (0.24, 0.34, 0.20),
        "root_tint": (0.18, 0.32, 0.14),
        "canvas_tint": (0.68, 0.64, 0.48),
        "cyan_color": (0.16, 0.96, 0.68),       # Emerald-teal bioluminescence
        "amber_color": (1.00, 0.72, 0.26),
        "holo_color": (0.28, 1.00, 0.76),
    },
    "vesper": {
        "display_name": "Vesper Glacial Buried Monolith",
        "planet": "Vesper",
        "climate": "arctic",
        "climate_ext": 0.78,
        "climate_int": 0.22,
        "wealth": 0.15,
        "wear": 0.72,
        "stone_base": "cliff_rock",
        "stone_dark_base": "concrete_brutalist",
        "stone_carved_base": "concrete_brutalist",
        "earth_base": "cliff_rock",
        "stone_tint": (0.30, 0.34, 0.42),
        "stone_dark_tint": (0.16, 0.19, 0.26),
        "stone_carved_tint": (0.38, 0.42, 0.50),
        "obsidian_tint": (0.09, 0.11, 0.16),
        "bronze_aged_tint": (0.46, 0.52, 0.58),  # Cold frost-oxidized pale bronze
        "bronze_bright_tint": (0.76, 0.78, 0.84),
        "earth_tint": (0.56, 0.64, 0.76),
        "root_tint": (0.22, 0.26, 0.34),
        "canvas_tint": (0.78, 0.42, 0.18),       # High-vis arctic expedition orange tarp!
        "cyan_color": (0.22, 0.84, 1.00),        # Pale glacial ice-cyan relic glow
        "amber_color": (0.94, 0.68, 0.32),
        "holo_color": (0.42, 0.90, 1.00),
    },
}


def get_ruins_material(
    slot: str,
    biome: str = "kharis",
    interior: bool = False,
) -> bpy.types.Material:
    """Returns a cached biome-layered PBR material via `loc_kit.pbr_materials`."""
    b = RUINS_BIOMES[biome]
    scope = "int" if interior else "ext"
    mat_name = f"RN_{biome}_{scope}_{slot}"
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    climate = b["climate"]
    clim_amt = b["climate_int"] if interior else b["climate_ext"]
    wealth = b["wealth"]
    wear = b["wear"]

    if slot == "rn_stone_primary":
        return pbr.get_layered_material(
            mat_name, b["stone_base"],
            tint=b["stone_tint"], climate=climate, climate_amount=clim_amt * 0.95,
            wealth=wealth, wear=wear, uv_scale=0.34, triplanar=True,
            rough_bias=0.10, bump_strength=1.35,
        )
    if slot == "rn_stone_dark":
        return pbr.get_layered_material(
            mat_name, b["stone_dark_base"],
            tint=b["stone_dark_tint"], climate=climate, climate_amount=clim_amt * 0.85,
            wealth=max(0.05, wealth - 0.05), wear=min(1.0, wear + 0.10), uv_scale=0.38, triplanar=True,
            rough_bias=0.14, bump_strength=1.40,
        )
    if slot == "rn_stone_carved":
        return pbr.get_layered_material(
            mat_name, b["stone_carved_base"],
            tint=b["stone_carved_tint"], climate=climate, climate_amount=clim_amt * 0.72,
            wealth=wealth + 0.08, wear=wear * 0.92, uv_scale=0.46, triplanar=True,
            rough_bias=0.06, bump_strength=1.22,
        )
    if slot == "rn_obsidian":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=b["obsidian_tint"], climate=climate, climate_amount=clim_amt * 0.25,
            wealth=0.86, wear=wear * 0.28, uv_scale=0.65, triplanar=True,
            rough_bias=-0.22, metallic_override=0.38, bump_strength=0.18,
        )
    if slot == "rn_bronze_aged":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=b["bronze_aged_tint"], climate=climate, climate_amount=clim_amt * 0.48,
            wealth=0.42, wear=wear * 0.85, uv_scale=0.65, triplanar=True,
            rough_bias=0.06, metallic_override=0.84, bump_strength=0.85,
        )
    if slot == "rn_bronze_bright":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=b["bronze_bright_tint"], climate=climate, climate_amount=clim_amt * 0.20,
            wealth=0.78, wear=0.32, uv_scale=0.85, triplanar=True,
            rough_bias=-0.12, metallic_override=0.94, bump_strength=0.42,
        )
    if slot == "rn_rubble_earth":
        return pbr.get_layered_material(
            mat_name, b["earth_base"],
            tint=b["earth_tint"], climate=climate, climate_amount=clim_amt * 1.0,
            wealth=0.08, wear=0.90, uv_scale=0.42, triplanar=True,
            rough_bias=0.18, metallic_override=0.0, bump_strength=1.40,
        )
    if slot == "rn_moss_root":
        return pbr.get_layered_material(
            mat_name, "weathered_wood",
            tint=b["root_tint"], climate=climate, climate_amount=clim_amt * 0.85,
            wealth=0.10, wear=0.90, uv_scale=0.95, triplanar=True,
            rough_bias=0.18, metallic_override=0.0, bump_strength=1.28,
        )
    if slot == "rn_glyph_cyan":
        return pbr.get_emissive_material(mat_name, b["cyan_color"], strength=4.2)
    if slot == "rn_glyph_amber":
        return pbr.get_emissive_material(mat_name, b["amber_color"], strength=4.6)
    if slot == "rn_holo_core":
        return pbr.get_emissive_material(mat_name, b["holo_color"], strength=6.8)
    if slot == "rn_exp_canvas":
        return pbr.get_layered_material(
            mat_name, "canvas_tarp",
            tint=b["canvas_tint"], climate=climate, climate_amount=clim_amt * 0.35,
            wealth=0.55, wear=0.35, uv_scale=1.10, triplanar=True,
            rough_bias=0.12, metallic_override=0.0, bump_strength=0.95,
        )
    if slot == "rn_exp_steel":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=(0.74, 0.78, 0.82), climate=climate, climate_amount=clim_amt * 0.18,
            wealth=0.72, wear=0.28, uv_scale=0.90, triplanar=True,
            rough_bias=-0.02, metallic_override=0.86, bump_strength=0.45,
        )
    if slot == "rn_exp_orange":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=(0.92, 0.44, 0.10), climate=climate, climate_amount=clim_amt * 0.22,
            wealth=0.76, wear=0.32, uv_scale=0.75, triplanar=True,
            rough_bias=0.04, metallic_override=0.12, bump_strength=0.52,
        )
    if slot == "rn_exp_olive":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=(0.34, 0.40, 0.30), climate=climate, climate_amount=clim_amt * 0.25,
            wealth=0.65, wear=0.38, uv_scale=0.75, triplanar=True,
            rough_bias=0.08, metallic_override=0.22, bump_strength=0.58,
        )
    if slot == "rn_exp_cable":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist",
            tint=(0.06, 0.06, 0.07), climate=climate, climate_amount=clim_amt * 0.12,
            wealth=0.65, wear=0.30, uv_scale=1.35, triplanar=True,
            rough_bias=0.32, metallic_override=0.05, bump_strength=0.18,
        )
    if slot == "rn_exp_map":
        return pbr.get_layered_material(
            mat_name, "interior_plaster",
            tint=(0.88, 0.84, 0.74), climate=climate, climate_amount=0.05,
            wealth=0.75, wear=0.25, uv_scale=1.20, triplanar=True,
            rough_bias=0.14, metallic_override=0.0, bump_strength=0.20,
        )
    if slot == "rn_exp_glass":
        return pbr.get_glass_material(mat_name, tint=(0.76, 0.90, 0.96), roughness=0.06, ior=1.48)
    if slot == "rn_exp_led_white":
        return pbr.get_emissive_material(mat_name, (0.94, 0.97, 1.00), strength=9.5)
    if slot == "rn_exp_laser_red":
        return pbr.get_emissive_material(mat_name, (1.00, 0.14, 0.06), strength=10.5)
    return pbr.get_layered_material(mat_name, "sandstone_block", climate=climate, wealth=wealth)


# ---------------------------------------------------------------------------
# Fast Vectorized 3D Multi-Octave Noise & Ridged Fracture Erosion
# ---------------------------------------------------------------------------
def _hash3(ix: np.ndarray, iy: np.ndarray, iz: np.ndarray, seed: int) -> np.ndarray:
    n = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return n.astype(np.float64) / 4294967295.0


def eval_noise_3d(x: np.ndarray, y: np.ndarray, z: np.ndarray, seed: int = 31) -> np.ndarray:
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


def eval_fbm_3d(pts: np.ndarray, seed: int = 31, scale: float = 0.8, octaves: int = 3) -> np.ndarray:
    out = np.zeros(len(pts), dtype=np.float64)
    amp = 0.55
    freq = scale
    for o in range(octaves):
        n = eval_noise_3d(pts[:, 0] * freq, pts[:, 1] * freq, pts[:, 2] * freq, seed + o * 23)
        out += (n * 2.0 - 1.0) * amp
        amp *= 0.5
        freq *= 2.12
    return out


def eval_ridged_3d(pts: np.ndarray, seed: int = 73, scale: float = 1.1, octaves: int = 2) -> np.ndarray:
    """Ridged multifractal noise for sharp chiseled stone fissures & chipped edges."""
    out = np.zeros(len(pts), dtype=np.float64)
    amp = 0.60
    freq = scale
    for o in range(octaves):
        n = eval_noise_3d(pts[:, 0] * freq, pts[:, 1] * freq, pts[:, 2] * freq, seed + o * 29)
        r = 1.0 - np.abs(n * 2.0 - 1.0)
        out += (r * r - 0.35) * amp
        amp *= 0.5
        freq *= 2.15
    return out


def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / max(edge1 - edge0, 1e-5), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------------------
# High-Poly Nanite-Tier RuinsBuilder
# ---------------------------------------------------------------------------
class RuinsBuilder:
    """High-poly sculpted cyclopean stonework + precision Precursor inlays + expedition prop builder."""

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
        idx = RUINS_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    # ------------------------------------------------------------------
    # Sculpted High-Poly Eroded Cyclopean Stonework Primitives (NO BOXES!)
    # ------------------------------------------------------------------
    def add_eroded_block(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: str = "rn_stone_primary",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        subdivs: tuple[int, int, int] = (6, 3, 5),
        erode_amp: float = 0.036,
        chip_amp: float = 0.055,
        strata_amp: float = 0.014,
        seed: int = 11,
        batter_x: float = 1.0,
        batter_y: float = 1.0,
        taper_x_ends: bool = False,
        taper_z_ends: bool = False,
        flat_top: bool = False,
        flat_bottom: bool = False,
        fracture_top: float = 0.0,
        fracture_slope_x: float = 0.0,
        bevel_chamfer: float = 0.03,
    ) -> None:
        """Builds a dense subdivided cyclopean stone block with multi-octave 3D erosion,
        edge chipping, sedimentary strata, optional trapezoidal batter & jagged top fracture!
        """
        bm = self._bm("sculpt")
        sx, sy, sz = float(size[0]), float(size[1]), float(size[2])
        nx, ny, nz = max(2, int(subdivs[0])), max(2, int(subdivs[1])), max(2, int(subdivs[2]))

        # Build clean closed subdivided box topology via indexed surface grid
        vert_map: dict[tuple[int, int, int], bmesh.types.BMVert] = {}

        def get_v(ix: int, iy: int, iz: int) -> bmesh.types.BMVert:
            key = (ix, iy, iz)
            v = vert_map.get(key)
            if v is not None:
                return v
            ux = ix / nx - 0.5
            uy = iy / ny - 0.5
            uz = iz / nz - 0.5
            v = bm.verts.new(Vector((ux, uy, uz)))
            vert_map[key] = v
            return v

        faces = []
        # Bottom (-Z) and Top (+Z)
        for ix in range(nx):
            for iy in range(ny):
                faces.append(bm.faces.new([get_v(ix, iy, 0), get_v(ix, iy + 1, 0), get_v(ix + 1, iy + 1, 0), get_v(ix + 1, iy, 0)]))
                faces.append(bm.faces.new([get_v(ix, iy, nz), get_v(ix + 1, iy, nz), get_v(ix + 1, iy + 1, nz), get_v(ix, iy + 1, nz)]))
        # South (-Y) and North (+Y)
        for ix in range(nx):
            for iz in range(nz):
                faces.append(bm.faces.new([get_v(ix, 0, iz), get_v(ix + 1, 0, iz), get_v(ix + 1, 0, iz + 1), get_v(ix, 0, iz + 1)]))
                faces.append(bm.faces.new([get_v(ix, ny, iz), get_v(ix, ny, iz + 1), get_v(ix + 1, ny, iz + 1), get_v(ix + 1, ny, iz)]))
        # West (-X) and East (+X)
        for iy in range(ny):
            for iz in range(nz):
                faces.append(bm.faces.new([get_v(0, iy, iz), get_v(0, iy, iz + 1), get_v(0, iy + 1, iz + 1), get_v(0, iy + 1, iz)]))
                faces.append(bm.faces.new([get_v(nx, iy, iz), get_v(nx, iy + 1, iz), get_v(nx, iy + 1, iz + 1), get_v(nx, iy, iz + 1)]))

        verts = list(vert_map.values())
        uv_arr = np.array([[v.co.x, v.co.y, v.co.z] for v in verts], dtype=np.float64)
        ux, uy, uz = uv_arr[:, 0], uv_arr[:, 1], uv_arr[:, 2]

        # Normalized [0..1] vertical height for trapezoidal batter
        h01 = uz + 0.5
        bx = 1.0 + (batter_x - 1.0) * h01
        by = 1.0 + (batter_y - 1.0) * h01

        px = ux * sx * bx
        py = uy * sy * by
        pz = uz * sz

        # Optional chamfer pull-in on outer edges so stone joints read crisply like carved blocks
        ax = np.abs(ux) * 2.0
        ay = np.abs(uy) * 2.0
        az = np.abs(uz) * 2.0
        edge_xy = _smoothstep(0.75, 1.0, ax) * _smoothstep(0.75, 1.0, ay)
        edge_xz = _smoothstep(0.75, 1.0, ax) * _smoothstep(0.75, 1.0, az)
        edge_yz = _smoothstep(0.75, 1.0, ay) * _smoothstep(0.75, 1.0, az)
        edge_mask = np.clip(edge_xy + edge_xz + edge_yz, 0.0, 1.0)

        # World-scaled coordinates for coherent multi-octave stone erosion
        rot_m = Euler(rot, "XYZ").to_matrix()
        c_vec = Vector(center)
        pts_w = np.column_stack([px + c_vec.x, py + c_vec.y, pz + c_vec.z])

        n_macro = eval_fbm_3d(pts_w, seed=seed, scale=0.85, octaves=3)
        n_chip = eval_ridged_3d(pts_w + 7.3, seed=seed + 19, scale=1.65, octaves=2)
        strata = np.sin(pts_w[:, 2] * 9.5 + n_macro * 2.2) * strata_amp

        # Seam taper so modular wall ends stay watertight
        seam_w = np.ones(len(verts), dtype=np.float64)
        if taper_x_ends:
            seam_w *= _smoothstep(0.0, 0.14, (0.5 - np.abs(ux)) * sx)
        if taper_z_ends:
            seam_w *= _smoothstep(0.0, 0.14, (0.5 - np.abs(uz)) * sz)

        # Outward normal approximation for displacement
        out_x = np.sign(ux) * _smoothstep(0.35, 0.50, np.abs(ux))
        out_y = np.sign(uy) * _smoothstep(0.35, 0.50, np.abs(uy))
        out_z = np.sign(uz) * _smoothstep(0.35, 0.50, np.abs(uz))

        # Apply subtle block-joint chamfer + weathering + corner chipping (pulling inward on chipped edges!)
        chip_pull = -np.maximum(0.0, n_chip + 0.12) * chip_amp * edge_mask - bevel_chamfer * edge_mask * 0.45
        surf_disp = (n_macro * erode_amp + strata + chip_pull) * seam_w

        px += out_x * surf_disp
        py += out_y * surf_disp
        if not flat_top:
            pz += np.where(uz > 0.0, out_z * surf_disp, 0.0)
        if not flat_bottom:
            pz += np.where(uz < 0.0, out_z * surf_disp, 0.0)

        # Optional dramatic jagged fracture along the top face!
        if fracture_top > 0.0:
            top_w = _smoothstep(0.05, 0.50, uz)
            frac_n = eval_fbm_3d(pts_w * 1.15, seed=seed + 41, scale=0.95, octaves=3)
            frac_ridge = eval_ridged_3d(pts_w * 1.4, seed=seed + 59, scale=1.35, octaves=2)
            pz += top_w * (fracture_slope_x * ux * sx + (frac_n * 0.65 + frac_ridge * 0.55 - 0.15) * fracture_top)

        for i, v in enumerate(verts):
            local = Vector((float(px[i]), float(py[i]), float(pz[i])))
            v.co = c_vec + (rot_m @ local)

        self._tag_faces(faces, mat)

    def add_eroded_column(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        r0: float,
        r1: float,
        mat: str = "rn_stone_primary",
        segs: int = 24,
        rings: int = 12,
        flutes: int = 8,
        flute_depth: float = 0.045,
        erode_amp: float = 0.025,
        seed: int = 17,
        broken_top: float = 0.0,
    ) -> None:
        """High-poly sculpted fluted/faceted megalithic column drum with optional jagged broken top."""
        bm = self._bm("sculpt")
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        L = axis.length
        if L < 1e-4:
            return
        u = axis.normalized()
        ref = Vector((1.0, 0.0, 0.0)) if abs(u.z) > 0.9 else Vector((0.0, 0.0, 1.0))
        nx_v = u.cross(ref).normalized()
        ny_v = u.cross(nx_v).normalized()

        ring_verts = []
        raw_pts = []
        for ir in range(rings + 1):
            t = ir / rings
            base_c = v0.lerp(v1, t)
            r_base = r0 + (r1 - r0) * t
            ring = []
            for iseg in range(segs):
                ang = (2.0 * math.pi * iseg) / segs
                flute_mod = -flute_depth * (0.5 + 0.5 * math.cos(ang * flutes)) if flutes > 0 else 0.0
                # Taper flutes neatly near drum ends
                end_fade = math.sin(min(1.0, max(0.0, t)) * math.pi) ** 0.35
                r_eff = max(0.05, r_base + flute_mod * end_fade)
                co = base_c + (nx_v * math.cos(ang) + ny_v * math.sin(ang)) * r_eff
                v = bm.verts.new(co)
                ring.append(v)
                raw_pts.append((co.x, co.y, co.z, t, ang))
            ring_verts.append(ring)

        arr = np.array(raw_pts, dtype=np.float64)
        n_erode = eval_fbm_3d(arr[:, :3], seed=seed, scale=1.35, octaves=3)
        n_chip = eval_ridged_3d(arr[:, :3] + 5.1, seed=seed + 31, scale=2.1, octaves=2)

        idx = 0
        for ir in range(rings + 1):
            t = ir / rings
            for iseg in range(segs):
                ang = (2.0 * math.pi * iseg) / segs
                rad_dir = nx_v * math.cos(ang) + ny_v * math.sin(ang)
                disp = float(n_erode[idx]) * erode_amp - max(0.0, float(n_chip[idx])) * erode_amp * 0.75
                v = ring_verts[ir][iseg]
                v.co += rad_dir * disp
                if broken_top > 0.0 and t > 0.55:
                    top_w = ((t - 0.55) / 0.45) ** 1.4
                    shear = (math.cos(ang + seed) * 0.45 + float(n_erode[idx]) * 0.55) * broken_top * top_w
                    v.co += u * shear
                idx += 1

        faces = []
        for ir in range(rings):
            r_a, r_b = ring_verts[ir], ring_verts[ir + 1]
            for s in range(segs):
                sn = (s + 1) % segs
                faces.append(bm.faces.new([r_a[s], r_a[sn], r_b[sn], r_b[s]]))

        # Subdivided cap centers so broken ends have crisp rock faces
        bot_c = bm.verts.new(v0)
        top_c = bm.verts.new(v1 + u * (broken_top * 0.15 if broken_top > 0 else 0.0))
        for s in range(segs):
            sn = (s + 1) % segs
            faces.append(bm.faces.new([bot_c, ring_verts[0][sn], ring_verts[0][s]]))
            faces.append(bm.faces.new([top_c, ring_verts[-1][s], ring_verts[-1][sn]]))
        self._tag_faces(faces, mat)

    def add_boulder_rock(
        self,
        center: tuple[float, float, float],
        radii: tuple[float, float, float],
        mat: str = "rn_stone_primary",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        subdivs: int = 3,
        seed: int = 41,
        flatten_bottom: bool = True,
    ) -> None:
        """High-poly faceted weathered stone chunk or rubble boulder."""
        bm = self._bm("sculpt")
        res = bmesh.ops.create_icosphere(bm, subdivisions=subdivs, radius=1.0)
        verts = res["verts"]
        vset = set(verts)
        faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
        pts = np.array([[v.co.x, v.co.y, v.co.z] for v in verts], dtype=np.float64)
        n1 = eval_fbm_3d(pts * 1.4 + seed * 1.9, seed=seed, scale=1.2, octaves=3)
        n2 = eval_ridged_3d(pts * 2.1 + seed * 3.1, seed=seed + 17, scale=1.4, octaves=2)
        rx, ry, rz = radii
        rot_m = Euler(rot, "XYZ").to_matrix()
        c = Vector(center)
        for v, a, b in zip(verts, n1, n2):
            scale_r = 1.0 + float(a) * 0.24 + float(b) * 0.14
            x = v.co.x * rx * scale_r
            y = v.co.y * ry * scale_r
            z = v.co.z * rz * scale_r
            if flatten_bottom and z < -rz * 0.35:
                z = -rz * 0.35 + (z + rz * 0.35) * 0.22
            v.co = c + (rot_m @ Vector((x, y, z)))
        self._tag_faces(faces, mat)

    # ------------------------------------------------------------------
    # Precision Precursor Hard-Surface & Expedition Gear Primitives
    # ------------------------------------------------------------------
    def add_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: str,
        bucket: str = "stone_cut",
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
        vset = set(res["verts"])
        faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_prism(
        self,
        pts_xy: list[tuple[float, float]],
        z0: float,
        z1: float,
        mat: str,
        bucket: str = "stone_cut",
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

    def add_frustum_poly(
        self,
        pts_bot: list[tuple[float, float, float]],
        pts_top: list[tuple[float, float, float]],
        mat: str,
        bucket: str = "stone_cut",
        matrix: Matrix | None = None,
    ) -> None:
        """Creates a solid tapered/battered lofted prism between two n-gon rings."""
        bm = self._bm(bucket)
        n = len(pts_bot)
        vb = [bm.verts.new(Vector(p)) for p in pts_bot]
        vt = [bm.verts.new(Vector(p)) for p in pts_top]
        if matrix is not None:
            for v in vb + vt:
                v.co = matrix @ v.co
        faces = []
        try:
            faces.append(bm.faces.new(list(reversed(vb))))
        except ValueError:
            pass
        try:
            faces.append(bm.faces.new(vt))
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            try:
                faces.append(bm.faces.new([vb[i], vb[j], vt[j], vt[i]]))
            except ValueError:
                pass
        self._tag_faces(faces, mat)

    def add_cyl(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        r0: float,
        r1: float,
        mat: str,
        bucket: str = "metal_trim",
        segs: int = 16,
        cap_ends: bool = True,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        L = axis.length
        if L < 1e-5:
            return
        bm = self._bm(bucket)
        mid = (v0 + v1) * 0.5
        quat = Vector((0.0, 0.0, 1.0)).rotation_difference(axis.normalized())
        m = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
        res = bmesh.ops.create_cone(
            bm, cap_ends=cap_ends, cap_tris=False, segments=segs,
            radius1=r0, radius2=r1, depth=L, matrix=m,
        )
        vset = set(res["verts"])
        faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_ring_torus(
        self,
        center: tuple[float, float, float],
        major_r: float,
        minor_w: float,
        minor_h: float,
        mat: str,
        bucket: str = "metal_trim",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        segs: int = 48,
        arc_start_deg: float = 0.0,
        arc_end_deg: float = 360.0,
        chamfer: float = 0.22,
    ) -> None:
        """Sweeps a crisp octagonal-beveled Precursor geometric ring (full or broken arc!)."""
        bm = self._bm(bucket)
        rot_m = Euler(rot, "XYZ").to_matrix()
        c = Vector(center)
        full = abs((arc_end_deg - arc_start_deg) - 360.0) < 0.5
        n_steps = segs if full else segs + 1

        # Octagonal chamfered cross section (radial r_off, axial z_off)
        hw, hh = minor_w * 0.5, minor_h * 0.5
        cw, ch = hw * (1.0 - chamfer), hh * (1.0 - chamfer)
        prof = [
            (-hw, -ch), (-cw, -hh), (+cw, -hh), (+hw, -ch),
            (+hw, +ch), (+cw, +hh), (-cw, +hh), (-hw, +ch),
        ]
        np_len = len(prof)
        rings = []
        for i in range(n_steps):
            t = i / segs
            ang = math.radians(arc_start_deg + (arc_end_deg - arc_start_deg) * t)
            ca, sa = math.cos(ang), math.sin(ang)
            ring = []
            for ro, zo in prof:
                r = major_r + ro
                local = Vector((r * ca, r * sa, zo))
                ring.append(bm.verts.new(c + (rot_m @ local)))
            rings.append(ring)

        faces = []
        count = segs if full else segs
        for i in range(count):
            r0 = rings[i]
            r1 = rings[(i + 1) % len(rings)]
            for k in range(np_len):
                kn = (k + 1) % np_len
                faces.append(bm.faces.new([r0[k], r0[kn], r1[kn], r1[k]]))
        if not full:
            faces.append(bm.faces.new(list(reversed(rings[0]))))
            faces.append(bm.faces.new(rings[-1]))
        self._tag_faces(faces, mat)

    def add_tube_path(
        self,
        points: list[Vector],
        radius: float,
        mat: str,
        bucket: str = "cable",
        radial_segs: int = 8,
        cap_ends: bool = True,
        taper_end: float = 1.0,
    ) -> None:
        if len(points) < 2:
            return
        bm = self._bm(bucket)
        rings = []
        prev_n = None
        for i, p in enumerate(points):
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
            frac = i / max(1, len(points) - 1)
            r = radius * (1.0 + (taper_end - 1.0) * frac)
            ring = []
            for s in range(radial_segs):
                ang = (2.0 * math.pi * s) / radial_segs
                ring.append(bm.verts.new(p + (n * math.cos(ang) + b * math.sin(ang)) * r))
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

    def add_crystal_prism(
        self,
        center: tuple[float, float, float],
        radius: float,
        height: float,
        mat: str = "rn_holo_core",
        sides: int = 6,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Faceted double-terminated Precursor relic crystal."""
        bm = self._bm("raw")
        rot_m = Euler(rot, "XYZ").to_matrix()
        c = Vector(center)
        hh = height * 0.5
        mid_top = hh * 0.34
        mid_bot = -hh * 0.34
        v_top = bm.verts.new(c + (rot_m @ Vector((0, 0, hh))))
        v_bot = bm.verts.new(c + (rot_m @ Vector((0, 0, -hh))))
        rt, rb = [], []
        for i in range(sides):
            a = 2.0 * math.pi * i / sides
            rt.append(bm.verts.new(c + (rot_m @ Vector((radius * math.cos(a), radius * math.sin(a), mid_top)))))
            rb.append(bm.verts.new(c + (rot_m @ Vector((radius * math.cos(a), radius * math.sin(a), mid_bot)))))
        faces = []
        for i in range(sides):
            j = (i + 1) % sides
            faces.append(bm.faces.new([rb[i], rb[j], rt[j], rt[i]]))
            faces.append(bm.faces.new([rt[i], rt[j], v_top]))
            faces.append(bm.faces.new([rb[j], rb[i], v_bot]))
        self._tag_faces(faces, mat)

    def add_glyph_panel(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        facing_y: float = -1.0,
        mat_frame: str = "rn_bronze_aged",
        mat_glow: str = "rn_glyph_cyan",
        rot_z: float = 0.0,
        style: int = 0,
    ) -> None:
        """Precision non-human geometric Precursor chevron & circuit glyph relief inset."""
        rot_m = Matrix.Rotation(rot_z, 4, "Z")
        c = Vector(center)

        def loc(dx: float, dy: float, dz: float) -> tuple[float, float, float]:
            v = rot_m @ Vector((dx, dy * facing_y, dz))
            return tuple(c + v)

        # Outer recessed obsidian backing slab
        self.add_box(loc(0, 0.0, 0), (width, 0.04, height), mat="rn_obsidian", bucket="stone_cut", rot=(0, 0, rot_z))
        # Bronze perimeter channel frame
        bar = 0.045
        self.add_box(loc(0, 0.025, height * 0.5 - bar * 0.5), (width, 0.04, bar), mat=mat_frame, bucket="metal_trim", rot=(0, 0, rot_z))
        self.add_box(loc(0, 0.025, -height * 0.5 + bar * 0.5), (width, 0.04, bar), mat=mat_frame, bucket="metal_trim", rot=(0, 0, rot_z))
        self.add_box(loc(-width * 0.5 + bar * 0.5, 0.025, 0), (bar, 0.04, height), mat=mat_frame, bucket="metal_trim", rot=(0, 0, rot_z))
        self.add_box(loc(+width * 0.5 - bar * 0.5, 0.025, 0), (bar, 0.04, height), mat=mat_frame, bucket="metal_trim", rot=(0, 0, rot_z))
        # Inner glowing geometric spine + stepped chevrons
        self.add_box(loc(0, 0.022, 0), (0.032, 0.025, height * 0.78), mat=mat_glow, bucket="raw", rot=(0, 0, rot_z))
        n_chev = 3 if style % 2 == 0 else 4
        for k in range(n_chev):
            zk = -height * 0.28 + (k / max(1, n_chev - 1)) * height * 0.56
            w_bar = width * (0.58 if k % 2 == 0 else 0.36)
            self.add_box(loc(0, 0.028, zk), (w_bar, 0.032, 0.028), mat=mat_frame, bucket="fine", rot=(0, 0, rot_z))
            self.add_box(loc(0, 0.032, zk + 0.04), (w_bar * 0.72, 0.018, 0.016), mat=mat_glow, bucket="raw", rot=(0, 0, rot_z))

    # ------------------------------------------------------------------
    # Finalize Mesh: Bevels, Weighted Normals, Box UVs, Wear & Collision
    # ------------------------------------------------------------------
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
        for f in bm.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for l in f.loops:
                c = l.vert.co
                if az >= ax and az >= ay:
                    l[uv_layer].uv = (c.x * 0.5, c.y * 0.5)
                elif ax >= ay:
                    l[uv_layer].uv = (c.y * (0.5 if n.x >= 0 else -0.5), c.z * 0.5)
                else:
                    l[uv_layer].uv = (c.x * (0.5 if n.y >= 0 else -0.5), c.z * 0.5)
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
                    if dot_n < 0.95:
                        ang = math.acos(dot_n)
                        delta = f1.calc_center_median() - f0.calc_center_median()
                        val = min(1.0, (ang - 0.22) / 1.1)
                        if f0.normal.dot(delta) < 0.0:
                            if val > convex:
                                convex = val
                        else:
                            if val > concave:
                                concave = val
            z_grime = max(0.0, 1.0 - abs(v.co.z) / 0.65) * 0.45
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
        biome: str = "kharis",
        interior: bool = False,
    ) -> tuple[bpy.types.Object, bpy.types.Object | None]:
        bucket_objs = []
        mats = [get_ruins_material(s, biome=biome, interior=interior) for s in RUINS_SLOTS]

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

            width, segs, angle = RUINS_BUCKETS[kind]
            if width > 0.0:
                self._apply_mod(
                    obj, "BEVEL",
                    width=width, segments=segs, limit_method="ANGLE",
                    angle_limit=math.radians(angle), use_clamp_overlap=True, harden_normals=False,
                )
            obj.data.shade_smooth()
            if kind not in ("sculpt", "cable", "raw"):
                try:
                    obj.data.set_sharp_from_angle(angle=math.radians(max(angle, 42.0)))
                except Exception:
                    pass
                self._apply_mod(obj, "WEIGHTED_NORMAL", keep_sharp=True, weight=65, mode="FACE_AREA")
            bucket_objs.append(obj)

        self.buckets.clear()
        if not bucket_objs:
            raise RuntimeError(f"RuinsBuilder '{self.name}' produced zero geometry")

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
            cmesh = bpy.data.meshes.new(f"{self.name}_col")
            cbm.to_mesh(cmesh)
            cbm.free()
            col_obj = bpy.data.objects.new(f"{self.name}_col", cmesh)
            bpy.context.scene.collection.objects.link(col_obj)

        return obj, col_obj


# ===========================================================================
# CATEGORY 1: MONUMENTAL EXTERIOR MEGALITHS & PORTALS (8 PARTS)
# ===========================================================================

def _build_monolith_portal_8m(b: RuinsBuilder) -> None:
    """Towering 8m battered trapezoidal cyclopean stone sanctuary gate with recessed stepped
    obsidian & aged-bronze precursor doorway (2.80m x 3.25m clear!), eroded capstone & -4.0m skirt.
    """
    # Deep -4.0m terrain burial foundation skirt beneath flanking pylons (clear under walk center!)
    for sx in (-1.0, 1.0):
        b.add_eroded_block(
            (sx * 2.85, 0.0, -2.0), (2.55, 2.75, 4.05), mat="rn_stone_dark",
            subdivs=(6, 4, 6), erode_amp=0.05, chip_amp=0.06, seed=101 + int(sx * 7),
            batter_x=0.92, batter_y=0.92, flat_top=True,
        )
    # Walkable carved threshold bridge slab (Z = -0.35..0.0)
    b.add_eroded_block(
        (0.0, 0.0, -0.18), (3.40, 2.90, 0.36), mat="rn_stone_carved",
        subdivs=(8, 6, 2), erode_amp=0.015, chip_amp=0.02, seed=105, flat_top=True,
    )
    # Recessed glowing threshold rune strip flush in stone floor
    b.add_box((0.0, 0.0, -0.004), (2.40, 0.16, 0.02), mat="rn_bronze_aged", bucket="metal_trim")
    b.add_box((0.0, 0.0, +0.002), (2.10, 0.055, 0.012), mat="rn_glyph_cyan", bucket="raw")

    # Massive battered cyclopean flanking pylons (4 stacked eroded megalith courses each side!)
    courses = [
        (0.00, 1.45, 2.55, 2.40, 0.96),
        (1.45, 2.95, 2.38, 2.22, 0.95),
        (2.95, 4.45, 2.20, 2.04, 0.95),
        (4.45, 5.75, 2.02, 1.88, 0.94),
    ]
    for sx in (-1.0, 1.0):
        for ci, (z0, z1, bw, bd, bat) in enumerate(courses):
            zh = z1 - z0
            xc = sx * (1.58 + bw * 0.5 - ci * 0.05)
            b.add_eroded_block(
                (xc, 0.0, z0 + zh * 0.5), (bw, bd, zh + 0.02),
                mat="rn_stone_primary" if ci % 2 == 0 else "rn_stone_carved",
                subdivs=(6, 5, 4), erode_amp=0.038, chip_amp=0.065, strata_amp=0.018,
                seed=110 + ci * 13 + int(sx * 5), batter_x=bat, batter_y=0.96,
            )
            # Outer buttress fin ribs
            b.add_eroded_block(
                (sx * (3.68 - ci * 0.06), 0.0, z0 + zh * 0.5), (0.68, bd * 0.68, zh),
                mat="rn_stone_dark", subdivs=(4, 4, 3), erode_amp=0.03, chip_amp=0.05,
                seed=140 + ci * 11 + int(sx * 3), batter_x=0.92,
            )
        # Tall recessed Precursor bronze & obsidian glyph channel on front (-Y) & back (+Y) pylon faces
        for fy in (-1.0, 1.0):
            b.add_glyph_panel(
                (sx * 2.65, fy * 1.12, 2.55), width=0.68, height=3.60,
                facing_y=fy, mat_frame="rn_bronze_aged", mat_glow="rn_glyph_amber", style=1,
            )

    # Stepped Precision Obsidian & Bronze Trapezoidal Inner Portal Frame (Clear opening: 2.80m -> 2.30m W x 3.25m H!)
    # Left and Right battered trapezoidal obsidian jambs (tilted inward cleanly while keeping >=2.3m clear!)
    for sx in (-1.0, 1.0):
        # Inner obsidian jamb prism
        pts_b = [(sx * 1.42, -1.06, 0.0), (sx * 1.88, -1.06, 0.0), (sx * 1.88, +1.06, 0.0), (sx * 1.42, +1.06, 0.0)]
        pts_t = [(sx * 1.16, -0.96, 3.45), (sx * 1.66, -0.96, 3.45), (sx * 1.66, +0.96, 3.45), (sx * 1.16, +0.96, 3.45)]
        if sx < 0:
            pts_b = list(reversed(pts_b))
            pts_t = list(reversed(pts_t))
        b.add_frustum_poly(pts_b, pts_t, mat="rn_obsidian", bucket="stone_cut")
        # Aged bronze inner step-frame & glowing vertical glyph vein facing into portal opening
        for dy in (-0.82, +0.82):
            b.add_cyl(
                (sx * 1.40, dy, 0.05), (sx * 1.14, dy * 0.92, 3.38),
                0.075, 0.065, mat="rn_bronze_aged", bucket="metal_trim", segs=8,
            )
            b.add_cyl(
                (sx * 1.36, dy * 0.96, 0.25), (sx * 1.12, dy * 0.89, 3.22),
                0.022, 0.022, mat="rn_glyph_cyan", bucket="raw", segs=6,
            )

    # Monumental Multi-Stepped Overhanging Lintel & Eroded Capstone Crown (Z = 3.35 .. 7.45!)
    # Precision obsidian soffit beam (bottom clear at Z = 3.28 m!)
    b.add_box((0.0, 0.0, 3.55), (3.90, 2.08, 0.54), mat="rn_obsidian", bucket="stone_cut")
    b.add_box((0.0, -1.06, 3.58), (3.40, 0.08, 0.16), mat="rn_bronze_bright", bucket="metal_trim")
    b.add_box((0.0, -1.10, 3.58), (2.75, 0.03, 0.045), mat="rn_glyph_cyan", bucket="raw")
    b.add_box((0.0, +1.06, 3.58), (3.40, 0.08, 0.16), mat="rn_bronze_aged", bucket="metal_trim")

    # Massive cyclopean carved lintel frieze blocks
    b.add_eroded_block(
        (0.0, 0.0, 4.45), (7.60, 2.38, 1.35), mat="rn_stone_carved",
        subdivs=(10, 5, 4), erode_amp=0.042, chip_amp=0.072, strata_amp=0.02,
        seed=161, batter_x=0.96, batter_y=0.95,
    )
    # Recessed bronze chevron crest in lintel center
    for fy in (-1.0, 1.0):
        b.add_box((0.0, fy * 1.18, 4.50), (2.60, 0.12, 0.72), mat="rn_obsidian", bucket="stone_cut")
        for sx in (-1.0, 1.0):
            b.add_box((sx * 0.58, fy * 1.24, 4.50), (1.05, 0.08, 0.12), mat="rn_bronze_bright", bucket="metal_trim", rot=(0, sx * 0.32, 0))
        b.add_crystal_prism((0.0, fy * 1.26, 4.52), radius=0.14, height=0.52, mat="rn_glyph_amber", sides=6)

    # Towering stepped overhanging cornice & fractured cyclopean crest (Z = 5.15..7.35)
    b.add_eroded_block(
        (0.0, 0.0, 5.65), (8.20, 2.75, 1.05), mat="rn_stone_primary",
        subdivs=(12, 5, 4), erode_amp=0.05, chip_amp=0.085, seed=173,
        batter_x=1.04, batter_y=1.05,
    )
    # Split horned/notched precursor crown monoliths atop portal (iconic alien temple silhouette!)
    for sx in (-1.0, 1.0):
        b.add_eroded_block(
            (sx * 2.25, 0.0, 6.72), (2.55, 1.85, 1.32), mat="rn_stone_primary",
            subdivs=(6, 4, 4), erode_amp=0.055, chip_amp=0.085, seed=185 + int(sx * 9),
            batter_x=0.82, batter_y=0.88, fracture_top=0.35 if sx > 0 else 0.18,
            fracture_slope_x=sx * -0.18,
        )
    # Central suspended bronze sun-disc ring nestled in the notched crown!
    b.add_ring_torus((0.0, 0.0, 6.75), major_r=0.72, minor_w=0.14, minor_h=0.18, mat="rn_bronze_aged", rot=(math.pi * 0.5, 0, 0), segs=32)
    b.add_ring_torus((0.0, 0.0, 6.75), major_r=0.42, minor_w=0.07, minor_h=0.09, mat="rn_bronze_bright", rot=(math.pi * 0.5, 0.25, 0), segs=24)

    # Colliders (leaving clear central walkable portal 2.60m W x 3.25m H!)
    b.add_collider_box((-2.70, 0.0, 1.80), (2.60, 2.40, 3.60))
    b.add_collider_box((+2.70, 0.0, 1.80), (2.60, 2.40, 3.60))
    b.add_collider_box((0.0, 0.0, 5.20), (8.00, 2.50, 3.80))

    b.add_socket("south_causeway", (0.0, -1.45, 0.0), (0.0, -1.0, 0.0), "door_portal")
    b.add_socket("north_vault", (0.0, +1.45, 0.0), (0.0, +1.0, 0.0), "door_portal")
    b.add_socket("west_wall", (-4.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("east_wall", (+4.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "wall_edge")


def _build_wall_cyclopean_4m(b: RuinsBuilder) -> None:
    """4.0m sculpted eroded cyclopean stone block wall with carved geometric frieze band,
    aged bronze inlay channels, hairline fissures & -4.0m foundation burial skirt.
    """
    # Deep -4.0m hillside burial retaining skirt
    b.add_eroded_block(
        (0.0, 0.0, -2.0), (4.0, 0.96, 4.02), mat="rn_stone_dark",
        subdivs=(8, 3, 6), erode_amp=0.04, chip_amp=0.04, seed=201,
        taper_x_ends=True, flat_top=True,
    )
    # 3 staggered courses of interlocking massive cyclopean stone blocks (Z = 0.0..3.6)
    # Course 1 (Z = 0.0..1.18): 2 massive blocks
    b.add_eroded_block((-1.02, 0.0, 0.59), (1.98, 0.88, 1.18), mat="rn_stone_primary", subdivs=(6, 3, 4), erode_amp=0.036, chip_amp=0.055, seed=211, taper_x_ends=True, batter_y=0.95)
    b.add_eroded_block((+1.00, 0.0, 0.59), (2.02, 0.88, 1.18), mat="rn_stone_primary", subdivs=(6, 3, 4), erode_amp=0.036, chip_amp=0.055, seed=217, taper_x_ends=True, batter_y=0.95)

    # Course 2 (Z = 1.16..2.22): 3 staggered blocks
    b.add_eroded_block((-1.42, 0.0, 1.69), (1.18, 0.84, 1.06), mat="rn_stone_carved", subdivs=(5, 3, 4), erode_amp=0.032, chip_amp=0.050, seed=223, taper_x_ends=True)
    b.add_eroded_block((+0.02, 0.0, 1.69), (1.72, 0.85, 1.06), mat="rn_stone_primary", subdivs=(6, 3, 4), erode_amp=0.035, chip_amp=0.055, seed=229)
    b.add_eroded_block((+1.44, 0.0, 1.69), (1.14, 0.84, 1.06), mat="rn_stone_carved", subdivs=(5, 3, 4), erode_amp=0.032, chip_amp=0.050, seed=233, taper_x_ends=True)

    # Carved geometric Precursor frieze band (Z = 2.20..2.74) with obsidian & aged bronze inlays!
    b.add_eroded_block((0.0, 0.0, 2.47), (4.0, 0.78, 0.54), mat="rn_stone_dark", subdivs=(8, 3, 3), erode_amp=0.020, chip_amp=0.030, seed=241, taper_x_ends=True)
    for fy in (-1.0, 1.0):
        # Upper and lower horizontal bronze trim channels
        b.add_box((0.0, fy * 0.40, 2.71), (3.98, 0.07, 0.07), mat="rn_bronze_aged", bucket="metal_trim")
        b.add_box((0.0, fy * 0.40, 2.23), (3.98, 0.07, 0.07), mat="rn_bronze_aged", bucket="metal_trim")
        # Repeating stepped precursor geometric reliefs along frieze
        for kx in (-1.45, -0.48, +0.48, +1.45):
            b.add_box((kx, fy * 0.40, 2.47), (0.64, 0.06, 0.30), mat="rn_obsidian", bucket="stone_cut")
            b.add_box((kx, fy * 0.43, 2.47), (0.44, 0.04, 0.06), mat="rn_bronze_bright", bucket="fine")
            b.add_box((kx, fy * 0.43, 2.47), (0.06, 0.04, 0.24), mat="rn_bronze_bright", bucket="fine")

    # Course 3 & Cornice Capstone (Z = 2.72..3.60)
    b.add_eroded_block((-0.95, 0.0, 3.16), (2.12, 0.90, 0.88), mat="rn_stone_primary", subdivs=(6, 3, 4), erode_amp=0.040, chip_amp=0.065, seed=251, taper_x_ends=True, batter_y=1.06)
    b.add_eroded_block((+1.05, 0.0, 3.16), (1.92, 0.90, 0.88), mat="rn_stone_primary", subdivs=(6, 3, 4), erode_amp=0.040, chip_amp=0.065, seed=257, taper_x_ends=True, batter_y=1.06)

    b.add_collider_box((0.0, 0.0, 1.80), (4.0, 0.92, 3.60))
    b.add_socket("west", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("east", (+2.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("top", (0.0, 0.0, 3.6), (0.0, 0.0, 1.0), "tier")


def _build_wall_breached_4m(b: RuinsBuilder) -> None:
    """Partially collapsed jagged ruined cyclopean wall with tumbled masonry gap & exposed
    internal Precursor bronze/obsidian structural rib core + -4.0m skirt.
    """
    # Deep -4.0m burial skirt
    b.add_eroded_block(
        (0.0, 0.0, -2.0), (4.0, 0.96, 4.02), mat="rn_stone_dark",
        subdivs=(8, 3, 6), erode_amp=0.045, chip_amp=0.05, seed=301,
        taper_x_ends=True, flat_top=True,
    )
    # Intact jagged lower base masonry (Z = 0.0..1.05) with broken dip in middle
    b.add_eroded_block((-1.25, 0.0, 0.56), (1.55, 0.88, 1.12), mat="rn_stone_primary", subdivs=(8, 4, 5), erode_amp=0.042, chip_amp=0.07, seed=311, taper_x_ends=True)
    b.add_eroded_block((+1.22, 0.0, 0.62), (1.60, 0.88, 1.24), mat="rn_stone_primary", subdivs=(8, 4, 5), erode_amp=0.042, chip_amp=0.07, seed=317, taper_x_ends=True)
    b.add_eroded_block((+0.02, 0.0, 0.36), (1.28, 0.84, 0.72), mat="rn_stone_dark", subdivs=(8, 4, 4), erode_amp=0.05, chip_amp=0.08, seed=323, fracture_top=0.28)

    # Jagged standing Left Pier (tall, up to Z = 3.45, shearing down toward center)
    b.add_eroded_block((-1.45, 0.0, 1.80), (1.15, 0.86, 1.48), mat="rn_stone_carved", subdivs=(8, 4, 6), erode_amp=0.045, chip_amp=0.075, seed=331, taper_x_ends=True, fracture_top=0.30, fracture_slope_x=-0.35)
    b.add_eroded_block((-1.62, 0.0, 2.90), (0.80, 0.86, 1.10), mat="rn_stone_primary", subdivs=(6, 4, 5), erode_amp=0.05, chip_amp=0.085, seed=337, taper_x_ends=True, fracture_top=0.45, fracture_slope_x=-0.42)

    # Shorter jagged Right Pier (up to Z = 2.45)
    b.add_eroded_block((+1.45, 0.0, 1.78), (1.12, 0.86, 1.26), mat="rn_stone_primary", subdivs=(8, 4, 6), erode_amp=0.048, chip_amp=0.08, seed=347, taper_x_ends=True, fracture_top=0.42, fracture_slope_x=+0.38)

    # EXPOSED INTERNAL PRECURSOR BRONZE & OBSIDIAN CORE FRAME jutting into the collapsed breach!
    b.add_box((-0.78, 0.0, 1.65), (0.82, 0.34, 0.14), mat="rn_obsidian", bucket="stone_cut", rot=(0, 0.14, 0))
    b.add_box((+0.78, 0.0, 1.38), (0.68, 0.34, 0.14), mat="rn_obsidian", bucket="stone_cut", rot=(0, -0.18, 0))
    # Sheared bronze structural truss struts & exposed conduit rods
    b.add_cyl((-1.15, 0.0, 2.28), (-0.18, 0.04, 2.15), 0.045, 0.036, mat="rn_bronze_aged", bucket="metal_trim", segs=8)
    b.add_cyl((-1.15, 0.0, 1.55), (-0.35, -0.05, 1.72), 0.042, 0.032, mat="rn_bronze_bright", bucket="metal_trim", segs=8)
    b.add_cyl((+1.15, 0.0, 1.88), (+0.42, 0.03, 1.68), 0.045, 0.035, mat="rn_bronze_aged", bucket="metal_trim", segs=8)
    b.add_cyl((-0.88, 0.0, 0.72), (-0.65, 0.0, 2.38), 0.055, 0.048, mat="rn_bronze_aged", bucket="metal_trim", segs=8)
    b.add_cyl((+0.88, 0.0, 0.72), (+0.82, 0.0, 1.98), 0.055, 0.048, mat="rn_bronze_aged", bucket="metal_trim", segs=8)
    # Faintly flickering exposed cyan energy conduit stub inside the breach!
    b.add_cyl((-1.10, 0.0, 2.02), (-0.52, 0.0, 1.98), 0.018, 0.014, mat="rn_glyph_cyan", bucket="raw", segs=6)

    # Tumbled stone debris blocks resting at the foot of the breach
    for idx, (rx, ry, rz, rads, rotz) in enumerate([
        (-0.35, -0.58, 0.24, (0.42, 0.32, 0.24), 0.4),
        (+0.38, -0.45, 0.20, (0.36, 0.28, 0.22), -0.6),
        (-0.08, +0.52, 0.26, (0.48, 0.34, 0.26), 1.1),
        (+0.62, +0.44, 0.18, (0.30, 0.24, 0.18), -1.2),
        (-0.78, -0.42, 0.16, (0.28, 0.22, 0.16), 0.8),
    ]):
        b.add_boulder_rock((rx, ry, rz), rads, mat="rn_stone_primary" if idx % 2 == 0 else "rn_stone_dark", rot=(0.15, -0.1, rotz), subdivs=2, seed=360 + idx * 13)

    b.add_collider_box((-1.45, 0.0, 1.60), (1.10, 0.90, 3.20))
    b.add_collider_box((+1.45, 0.0, 1.15), (1.10, 0.90, 2.30))
    b.add_collider_box((0.0, 0.0, 0.35), (1.80, 0.90, 0.70))
    b.add_socket("west", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("east", (+2.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "wall_edge")


def _build_arch_rib_broken_8m(b: RuinsBuilder) -> None:
    """Dramatic fractured ancient flying arch rib spanning 8.0m over causeway/courtyard,
    broken asymmetrically near the apex with protruding sheared bronze spine ribs!
    """
    # Deep -4.0m pier footings at X = ±3.55
    for sx in (-1.0, 1.0):
        b.add_eroded_block(
            (sx * 3.55, 0.0, -2.0), (1.55, 1.65, 4.02), mat="rn_stone_dark",
            subdivs=(5, 4, 5), erode_amp=0.045, chip_amp=0.05, seed=401 + int(sx * 7),
            flat_top=True,
        )
        # Massive stepped stone base piers (Z = 0.0..2.75)
        b.add_eroded_block(
            (sx * 3.50, 0.0, 0.65), (1.55, 1.60, 1.32), mat="rn_stone_primary",
            subdivs=(6, 5, 4), erode_amp=0.04, chip_amp=0.065, seed=411 + int(sx * 5), batter_x=0.92, batter_y=0.92,
        )
        b.add_eroded_block(
            (sx * 3.35, 0.0, 2.00), (1.35, 1.40, 1.42), mat="rn_stone_carved",
            subdivs=(6, 4, 4), erode_amp=0.038, chip_amp=0.06, seed=421 + int(sx * 5), batter_x=0.92, batter_y=0.94,
        )
        # Bronze collar band at springing height (Z = 2.70)
        b.add_box((sx * 3.25, 0.0, 2.72), (1.42, 1.46, 0.18), mat="rn_bronze_aged", bucket="metal_trim")
        b.add_box((sx * 3.25, 0.0, 2.72), (1.46, 1.50, 0.05), mat="rn_glyph_amber", bucket="raw")

    # Sculpted curved stone voussoir blocks curving up from both piers, broken asymmetrically!
    # Left rib sweeps cleanly past the apex (angle 180° -> 78°), Right rib breaks earlier (0° -> 42°)!
    arch_cx, arch_cz = 0.0, 2.65
    rx_span, rz_span = 3.25, 3.85

    def place_voussoir(ang_deg: float, seg_idx: int, is_tip: bool = False) -> None:
        a = math.radians(ang_deg)
        px = arch_cx + rx_span * math.cos(a)
        pz = arch_cz + rz_span * math.sin(a)
        # Tangent angle along ellipse
        tx = -rx_span * math.sin(a)
        tz = rz_span * math.cos(a)
        pitch = -math.atan2(tz, tx)
        b.add_eroded_block(
            (px, 0.0, pz), (1.05, 1.24, 0.96), mat="rn_stone_primary" if seg_idx % 2 == 0 else "rn_stone_carved",
            rot=(0.0, pitch, 0.0), subdivs=(5, 4, 4), erode_amp=0.042, chip_amp=0.075,
            seed=440 + seg_idx * 17, fracture_top=0.35 if is_tip else 0.0,
        )
        # Obsidian & bronze inner soffit spine rib following the arch curve!
        r_in_x, r_in_z = rx_span - 0.50, rz_span - 0.48
        ix = arch_cx + r_in_x * math.cos(a)
        iz = arch_cz + r_in_z * math.sin(a)
        b.add_box((ix, 0.0, iz), (1.02, 0.58, 0.20), mat="rn_obsidian", bucket="stone_cut", rot=(0.0, pitch, 0.0))
        for sy in (-0.34, +0.34):
            b.add_box((ix, sy, iz), (1.02, 0.09, 0.14), mat="rn_bronze_aged", bucket="metal_trim", rot=(0.0, pitch, 0.0))

    left_angles = [168, 152, 136, 120, 104, 88]
    for i, deg in enumerate(left_angles):
        place_voussoir(deg, i, is_tip=(i == len(left_angles) - 1))

    right_angles = [12, 28, 44]
    for i, deg in enumerate(right_angles):
        place_voussoir(deg, 20 + i, is_tip=(i == len(right_angles) - 1))

    # Sheared jagged protruding Precursor bronze conduit rods jutting out from the broken arch tips!
    a_l = math.radians(82)
    tip_l = Vector((arch_cx + rx_span * math.cos(a_l), 0.0, arch_cz + rz_span * math.sin(a_l)))
    for sy, dz, ext in ((-0.26, -0.22, 0.95), (+0.26, -0.18, 0.72), (0.0, 0.12, 0.65)):
        p_s = tip_l + Vector((-0.35, sy, dz))
        p_e = tip_l + Vector((ext, sy * 0.9, dz - 0.12))
        b.add_cyl(tuple(p_s), tuple(p_e), 0.042, 0.028, mat="rn_bronze_bright", bucket="metal_trim", segs=8)

    a_r = math.radians(48)
    tip_r = Vector((arch_cx + rx_span * math.cos(a_r), 0.0, arch_cz + rz_span * math.sin(a_r)))
    for sy, dz, ext in ((-0.24, -0.15, 0.75), (+0.24, 0.08, 0.55)):
        p_s = tip_r + Vector((0.35, sy, -0.20 + dz))
        p_e = tip_r + Vector((-ext * 0.7, sy, ext * 0.65 + dz))
        b.add_cyl(tuple(p_s), tuple(p_e), 0.042, 0.026, mat="rn_bronze_aged", bucket="metal_trim", segs=8)

    # Clear walkable span underneath is X in [-2.6, +2.6], Z = 0..5.5+!
    b.add_collider_box((-3.50, 0.0, 1.80), (1.50, 1.55, 3.60))
    b.add_collider_box((+3.50, 0.0, 1.80), (1.50, 1.55, 3.60))
    b.add_socket("west_pier", (-4.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("east_pier", (+4.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "wall_edge")


def _build_obelisk_spire_tall(b: RuinsBuilder) -> None:
    """Weathered 14m faceted tapering alien obelisk with inlaid glowing recessed vertical glyph
    channels, stepped obsidian/stone pedestal, split pyramidion crown & -4.0m skirt.
    """
    # Deep -4.0m burial skirt
    b.add_eroded_block(
        (0.0, 0.0, -2.0), (2.90, 2.90, 4.02), mat="rn_stone_dark",
        subdivs=(6, 6, 5), erode_amp=0.05, chip_amp=0.06, seed=501, flat_top=True,
    )
    # 3-tier stepped cyclopean & obsidian pedestal (Z = 0.0..1.75)
    b.add_eroded_block((0.0, 0.0, 0.36), (2.85, 2.85, 0.72), mat="rn_stone_primary", subdivs=(6, 6, 3), erode_amp=0.035, chip_amp=0.055, seed=509, batter_x=0.95, batter_y=0.95)
    b.add_eroded_block((0.0, 0.0, 1.00), (2.30, 2.30, 0.62), mat="rn_stone_carved", subdivs=(6, 6, 3), erode_amp=0.030, chip_amp=0.048, seed=517, batter_x=0.94, batter_y=0.94)
    b.add_box((0.0, 0.0, 1.50), (1.88, 1.88, 0.42), mat="rn_obsidian", bucket="stone_cut")
    b.add_box((0.0, 0.0, 1.72), (1.96, 1.96, 0.09), mat="rn_bronze_aged", bucket="metal_trim")

    # 5 stacked eroded tapering shaft segments rising from Z = 1.75 to Z = 12.10!
    segs = [
        (1.75, 3.95, 1.56, 1.40),
        (3.92, 6.15, 1.40, 1.24),
        (6.12, 8.30, 1.24, 1.08),
        (8.26, 10.35, 1.08, 0.92),
        (10.30, 12.15, 0.92, 0.76),
    ]
    for si, (z0, z1, w0, w1) in enumerate(segs):
        zh = z1 - z0
        bat = w1 / w0
        b.add_eroded_block(
            (0.0, 0.0, z0 + zh * 0.5), (w0, w0, zh + 0.02),
            mat="rn_stone_primary" if si % 2 == 0 else "rn_stone_carved",
            subdivs=(6, 6, 5), erode_amp=0.034, chip_amp=0.062, strata_amp=0.015,
            seed=530 + si * 19, batter_x=bat, batter_y=bat,
        )
        # Bronze clamping collar ring at each segment seam
        if si > 0:
            cw = w0 + 0.06
            b.add_box((0.0, 0.0, z0 + 0.04), (cw, cw, 0.11), mat="rn_bronze_aged", bucket="metal_trim")

    # 4-sided recessed obsidian & glowing vertical Precursor glyph veins tapering along shaft!
    for ang_deg in (0, 90, 180, 270):
        rad = math.radians(ang_deg)
        nx_d, ny_d = math.sin(rad), -math.cos(rad)
        # Slanted vein following obelisk batter from Z=2.1 (r=0.77) to Z=11.9 (r=0.39)
        p_bot = (nx_d * 0.77, ny_d * 0.77, 2.05)
        p_top = (nx_d * 0.39, ny_d * 0.39, 11.95)
        b.add_cyl(p_bot, p_top, 0.095, 0.065, mat="rn_obsidian", bucket="stone_cut", segs=6)
        b.add_cyl(
            (nx_d * 0.80, ny_d * 0.80, 2.25),
            (nx_d * 0.41, ny_d * 0.41, 11.80),
            0.036, 0.024, mat="rn_glyph_cyan", bucket="raw", segs=6,
        )
        # Periodic horizontal bronze glyph ticks
        for kz in (3.2, 5.1, 7.1, 9.2, 11.0):
            frac = (kz - 1.75) / (12.15 - 1.75)
            r_at = 0.78 * (1.0 - frac) + 0.38 * frac
            b.add_box(
                (nx_d * (r_at + 0.03), ny_d * (r_at + 0.03), kz),
                (0.42 * (1.0 - frac * 0.35), 0.07, 0.07),
                mat="rn_bronze_bright", bucket="metal_trim", rot=(0, 0, rad),
            )

    # Split Precursor Obsidian & Bronze Pyramidion Capstone Crown (Z = 12.15 .. 14.05!)
    # 4 corner obsidian blades embracing a glowing floating crystal apex!
    for ang_deg in (45, 135, 225, 315):
        rad = math.radians(ang_deg)
        dx, dy = math.cos(rad), math.sin(rad)
        b.add_cyl(
            (dx * 0.36, dy * 0.36, 12.12),
            (dx * 0.14, dy * 0.14, 13.88),
            0.16, 0.035, mat="rn_obsidian", bucket="stone_cut", segs=4,
        )
        b.add_cyl(
            (dx * 0.40, dy * 0.40, 12.20),
            (dx * 0.18, dy * 0.18, 13.65),
            0.035, 0.018, mat="rn_bronze_bright", bucket="metal_trim", segs=6,
        )
    # Floating luminous crystal & orbiting bronze halo ring at the obelisk apex!
    b.add_crystal_prism((0.0, 0.0, 13.25), radius=0.14, height=0.88, mat="rn_holo_core", sides=6)
    b.add_ring_torus((0.0, 0.0, 13.20), major_r=0.58, minor_w=0.055, minor_h=0.075, mat="rn_bronze_bright", rot=(0.24, -0.18, 0), segs=28)

    b.add_collider_box((0.0, 0.0, 7.0), (2.2, 2.2, 14.0))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")


def _build_colonnade_pillar_4m(b: RuinsBuilder) -> None:
    """Massive fluted/faceted megalithic column with bronze capital ring, eroded stepped base
    plinth & -4.0m foundation skirt.
    """
    # Deep -4.0m foundation skirt
    b.add_eroded_block(
        (0.0, 0.0, -2.0), (1.58, 1.58, 4.02), mat="rn_stone_dark",
        subdivs=(5, 5, 5), erode_amp=0.04, chip_amp=0.045, seed=601, flat_top=True,
    )
    # Eroded 2-step plinth base (Z = 0.0..0.68)
    b.add_eroded_block((0.0, 0.0, 0.22), (1.56, 1.56, 0.44), mat="rn_stone_primary", subdivs=(5, 5, 3), erode_amp=0.032, chip_amp=0.052, seed=607, batter_x=0.94, batter_y=0.94)
    b.add_eroded_block((0.0, 0.0, 0.56), (1.28, 1.28, 0.28), mat="rn_obsidian", subdivs=(5, 5, 2), erode_amp=0.015, chip_amp=0.025, seed=613, batter_x=0.95, batter_y=0.95)
    b.add_ring_torus((0.0, 0.0, 0.72), major_r=0.56, minor_w=0.10, minor_h=0.10, mat="rn_bronze_aged", segs=24)

    # 3 stacked fluted cyclopean column drums (Z = 0.70..3.60)
    b.add_eroded_column((0.0, 0.0, 0.70), (0.0, 0.0, 1.72), 0.54, 0.51, mat="rn_stone_primary", segs=24, rings=7, flutes=8, flute_depth=0.055, erode_amp=0.024, seed=621)
    b.add_eroded_column((0.0, 0.0, 1.70), (0.0, 0.0, 2.74), 0.51, 0.48, mat="rn_stone_carved", segs=24, rings=7, flutes=8, flute_depth=0.055, erode_amp=0.026, seed=631)
    b.add_eroded_column((0.0, 0.0, 2.72), (0.0, 0.0, 3.62), 0.48, 0.46, mat="rn_stone_primary", segs=24, rings=7, flutes=8, flute_depth=0.050, erode_amp=0.028, seed=641)

    # Bronze drum collar rings with subtle glowing amber/cyan notch accents
    for kz, kr in ((1.71, 0.52), (2.73, 0.49), (3.58, 0.50)):
        b.add_ring_torus((0.0, 0.0, kz), major_r=kr, minor_w=0.08, minor_h=0.09, mat="rn_bronze_aged", segs=24)

    # Sculpted flaring Precursor Capital & weathered Architrave Abacus (Z = 3.60..4.55)
    b.add_eroded_block((0.0, 0.0, 3.92), (1.12, 1.12, 0.54), mat="rn_stone_carved", subdivs=(5, 5, 3), erode_amp=0.030, chip_amp=0.050, seed=653, batter_x=1.32, batter_y=1.32)
    b.add_box((0.0, 0.0, 4.24), (1.46, 1.46, 0.14), mat="rn_obsidian", bucket="stone_cut")
    b.add_box((0.0, 0.0, 4.24), (1.50, 1.50, 0.045), mat="rn_bronze_bright", bucket="metal_trim")
    b.add_eroded_block((0.0, 0.0, 4.46), (1.62, 1.62, 0.34), mat="rn_stone_primary", subdivs=(6, 6, 3), erode_amp=0.038, chip_amp=0.068, seed=661)

    b.add_collider_box((0.0, 0.0, 2.30), (1.50, 1.50, 4.60))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_socket("capital", (0.0, 0.0, 4.60), (0.0, 0.0, 1.0), "tier")


def _build_causeway_stair_8m(b: RuinsBuilder) -> None:
    """Monumental 8.0m wide x 8.0m deep weathered ceremonial stone staircase rising cleanly
    from Z = 0.0 (at Y = -4.0) to Z = +1.80m (at Y = +4.0), flanked by stepped battered
    balustrades, inlaid bronze channels, lantern plinths & -4.0m burial skirt.
    """
    # Deep -4.0m foundation skirt beneath entire 8m x 8m footprint
    b.add_eroded_block(
        (0.0, 0.0, -2.0), (8.0, 8.0, 4.02), mat="rn_stone_dark",
        subdivs=(8, 8, 5), erode_amp=0.045, chip_amp=0.05, seed=701, flat_top=True,
    )
    # Solid stepped stone ramp core underneath steps
    n_steps = 10
    rise_total = 1.80
    step_h = rise_total / n_steps
    run_start = -3.80
    run_end = +3.60
    step_d = (run_end - run_start) / n_steps
    stair_w = 5.60

    # Solid backing ramp underneath all steps + flush per-step inlaid bronze runner plates (ZERO gaps!)
    for i in range(n_steps):
        y_front = run_start + i * step_d
        z_top = (i + 1) * step_h
        # Sculpted broad stone tread split into 3 weathered cyclopean slabs for authentic joints!
        slab_spans = [(-2.80, -0.95), (-0.95, +0.95), (+0.95, +2.80)]
        for si, (x0, x1) in enumerate(slab_spans):
            off = 0.22 if (i % 2 == 1 and si == 1) else 0.0
            xa = max(-2.80, x0 + (off if si > 0 else 0.0))
            xb = min(+2.80, x1 + (off if si < 2 else 0.0))
            sw = xb - xa
            b.add_eroded_block(
                ((xa + xb) * 0.5, y_front + step_d * 0.68, z_top - step_h * 0.5),
                (sw - 0.012, step_d * 1.42, step_h + 0.06),
                mat="rn_stone_carved" if (i + si) % 2 == 0 else "rn_stone_primary",
                subdivs=(4, 3, 2), erode_amp=0.016, chip_amp=0.028, seed=710 + i * 11 + si * 3,
                flat_top=True,
            )
        # Solid masonry backing under every step reaching all the way to Z = -0.15
        b.add_box((0.0, y_front + step_d * 0.58, (z_top - 0.04) * 0.5 - 0.05), (stair_w + 0.16, step_d * 1.24, max(0.24, z_top + 0.08)), mat="rn_stone_dark", bucket="stone_cut")
        # Flush inlaid ceremonial bronze runner plate on each step tread (ZERO z-fighting or slivers!)
        b.add_box((0.0, y_front + step_d * 0.52, z_top + 0.005), (0.36, step_d * 0.78, 0.014), mat="rn_bronze_aged", bucket="metal_trim")
        b.add_box((0.0, y_front + step_d * 0.52, z_top + 0.010), (0.08, step_d * 0.55, 0.008), mat="rn_bronze_bright", bucket="fine")

    # Top flush landing slab (Y = +3.50..+4.00, Z = +1.80)
    b.add_eroded_block((0.0, 3.72, 0.90), (5.70, 0.68, 1.80), mat="rn_stone_carved", subdivs=(8, 3, 4), erode_amp=0.018, chip_amp=0.028, seed=788, flat_top=True)

    # Flanking Massive Stepped Battered Balustrades (X = ±3.40) with bronze channels & lantern plinths!
    bal_tiers = [
        (-3.35, -1.65, 1.15),
        (-1.65, +0.20, 1.75),
        (+0.20, +2.05, 2.35),
        (+2.05, +4.00, 2.95),
    ]
    for sx in (-1.0, 1.0):
        for ti, (ya, yb, zh) in enumerate(bal_tiers):
            yc = (ya + yb) * 0.5
            yd = yb - ya
            b.add_eroded_block(
                (sx * 3.40, yc, zh * 0.5), (1.22, yd + 0.02, zh),
                mat="rn_stone_primary" if ti % 2 == 0 else "rn_stone_carved",
                subdivs=(4, 5, 4), erode_amp=0.034, chip_amp=0.055, seed=790 + ti * 13 + int(sx * 5),
                batter_x=0.88,
            )
            # Obsidian cap & bronze trim rail atop each balustrade tier
            b.add_box((sx * 3.40, yc, zh + 0.06), (1.06, yd - 0.04, 0.12), mat="rn_obsidian", bucket="stone_cut")
            b.add_box((sx * 3.40, yc, zh + 0.13), (0.22, yd - 0.12, 0.04), mat="rn_bronze_aged", bucket="metal_trim")
        # Ceremonial brazier lantern pedestal at bottom & top of each balustrade!
        for ly, lz in ((-3.55, 1.25), (+3.45, 3.08)):
            b.add_box((sx * 3.40, ly, lz + 0.18), (0.72, 0.72, 0.36), mat="rn_obsidian", bucket="stone_cut")
            b.add_ring_torus((sx * 3.40, ly, lz + 0.42), major_r=0.28, minor_w=0.07, minor_h=0.09, mat="rn_bronze_aged", segs=18)
            b.add_crystal_prism((sx * 3.40, ly, lz + 0.54), radius=0.11, height=0.26, mat="rn_glyph_amber", sides=6)

    # Smooth ramp collider for player movement + balustrade blockers
    b.add_collider_box((0.0, 0.0, 0.45), (5.60, 8.00, 0.90))
    b.add_collider_box((-3.40, 0.0, 1.30), (1.25, 8.00, 2.60))
    b.add_collider_box((+3.40, 0.0, 1.30), (1.25, 8.00, 2.60))
    b.add_socket("stair_bottom", (0.0, -4.0, 0.0), (0.0, -1.0, 0.0), "stair_bottom")
    b.add_socket("stair_top", (0.0, +4.0, 1.80), (0.0, +1.0, 0.0), "stair_top")


def _build_plinth_terrace_8m(b: RuinsBuilder) -> None:
    """Massive 8.0m x 8.0m stepped cyclopean foundation terrace deck (walkable top at Z = 0.0)
    with carved geometric bronze drainage channels & deep -4.0m hillside burial skirt.
    """
    # Deep battered -4.0m cyclopean retaining plinth
    b.add_eroded_block(
        (0.0, 0.0, -2.18), (8.0, 8.0, 3.68), mat="rn_stone_dark",
        subdivs=(10, 10, 6), erode_amp=0.055, chip_amp=0.065, strata_amp=0.022,
        seed=801, batter_x=0.96, batter_y=0.96, taper_x_ends=True, flat_top=True,
    )
    # Upper perimeter coping course (Z = -0.38..0.0)
    for sx in (-1.0, 1.0):
        b.add_eroded_block((sx * 3.65, 0.0, -0.19), (0.72, 8.0, 0.38), mat="rn_stone_primary", subdivs=(3, 10, 2), erode_amp=0.025, chip_amp=0.042, seed=811 + int(sx * 5), flat_top=True)
        b.add_eroded_block((0.0, sx * 3.65, -0.19), (6.60, 0.72, 0.38), mat="rn_stone_primary", subdivs=(8, 3, 2), erode_amp=0.025, chip_amp=0.042, seed=821 + int(sx * 5), flat_top=True)

    # 4x4 grid of large sculpted cyclopean terrace flagstones (Z = -0.34..0.0, flush walkable!)
    for ix in range(4):
        for iy in range(4):
            cx = -2.475 + ix * 1.65
            cy = -2.475 + iy * 1.65
            b.add_eroded_block(
                (cx, cy, -0.17), (1.60, 1.60, 0.34),
                mat="rn_stone_carved" if (ix + iy) % 2 == 0 else "rn_stone_primary",
                subdivs=(4, 4, 2), erode_amp=0.014, chip_amp=0.025, seed=830 + ix * 7 + iy * 13,
                flat_top=True,
            )

    # Recessed geometric bronze drainage/circuit channels framing the terrace center!
    for sx in (-1.0, 1.0):
        b.add_box((sx * 1.65, 0.0, -0.02), (0.14, 6.40, 0.04), mat="rn_obsidian", bucket="stone_cut")
        b.add_box((0.0, sx * 1.65, -0.02), (6.40, 0.14, 0.04), mat="rn_obsidian", bucket="stone_cut")
        b.add_box((sx * 1.65, 0.0, -0.005), (0.06, 6.32, 0.015), mat="rn_bronze_aged", bucket="metal_trim")
        b.add_box((0.0, sx * 1.65, -0.005), (6.32, 0.06, 0.015), mat="rn_bronze_aged", bucket="metal_trim")
    # Central octagonal bronze inlay medallion flush in deck
    b.add_ring_torus((0.0, 0.0, -0.006), major_r=1.18, minor_w=0.14, minor_h=0.03, mat="rn_bronze_aged", segs=16)
    b.add_ring_torus((0.0, 0.0, -0.002), major_r=0.82, minor_w=0.045, minor_h=0.018, mat="rn_glyph_cyan", bucket="raw", segs=16)

    b.add_collider_box((0.0, 0.0, -2.0), (8.0, 8.0, 4.0))
    for name, pos, d in [
        ("north", (0, +4.0, 0), (0, 1, 0)),
        ("south", (0, -4.0, 0), (0, -1, 0)),
        ("east", (+4.0, 0, 0), (1, 0, 0)),
        ("west", (-4.0, 0, 0), (-1, 0, 0)),
    ]:
        b.add_socket(name, pos, d, "plaza")


# ===========================================================================
# CATEGORY 2: NAVIGABLE MODULAR VAULT & TEMPLE INTERIORS (10 PARTS)
# ===========================================================================

def _build_int_corridor_wall_4m(b: RuinsBuilder) -> None:
    """4.0m x 3.6m double-sided carved subterranean sanctuary wall (thickness 0.36m -> guarantees
    >= 3.64m clear width on a single 4.0m bay!) with recessed trapezoidal glyph niches & aged bronze strips.
    """
    # Core solid watertight stone wall body (Y in [-0.18, +0.18], Z = 0..3.6)
    b.add_eroded_block((0.0, 0.0, 0.45), (4.0, 0.40, 0.90), mat="rn_stone_dark", subdivs=(8, 2, 3), erode_amp=0.018, chip_amp=0.025, seed=901, taper_x_ends=True, flat_bottom=True)
    b.add_eroded_block((0.0, 0.0, 1.95), (4.0, 0.34, 2.15), mat="rn_stone_carved", subdivs=(8, 2, 6), erode_amp=0.022, chip_amp=0.032, strata_amp=0.010, seed=911, taper_x_ends=True)
    b.add_eroded_block((0.0, 0.0, 3.30), (4.0, 0.42, 0.62), mat="rn_stone_primary", subdivs=(8, 2, 3), erode_amp=0.020, chip_amp=0.030, seed=921, taper_x_ends=True, flat_top=True)

    # Flanking vertical battered megalithic pilasters at X = ±1.76 and center X = 0.0
    for px in (-1.78, 0.0, +1.78):
        w = 0.44 if px == 0.0 else 0.44
        b.add_eroded_block((px, 0.0, 1.80), (w, 0.46, 3.58), mat="rn_stone_primary", subdivs=(3, 3, 6), erode_amp=0.018, chip_amp=0.032, seed=930 + int(px * 10), batter_x=0.88)
        for fy in (-1.0, 1.0):
            b.add_box((px, fy * 0.24, 1.80), (0.09, 0.04, 3.20), mat="rn_bronze_aged", bucket="metal_trim")

    # Twin recessed trapezoidal Precursor glyph niches on BOTH sides (X = -0.90, +0.90)
    for sx in (-0.90, +0.90):
        for fy in (-1.0, 1.0):
            # Angled obsidian trapezoidal frame
            b.add_box((sx, fy * 0.18, 1.90), (0.98, 0.06, 1.72), mat="rn_obsidian", bucket="stone_cut")
            b.add_box((sx - 0.44, fy * 0.21, 1.90), (0.10, 0.07, 1.76), mat="rn_bronze_aged", bucket="metal_trim", rot=(0, -0.09, 0))
            b.add_box((sx + 0.44, fy * 0.21, 1.90), (0.10, 0.07, 1.76), mat="rn_bronze_aged", bucket="metal_trim", rot=(0, +0.09, 0))
            b.add_box((sx, fy * 0.21, 2.75), (0.78, 0.08, 0.10), mat="rn_bronze_aged", bucket="metal_trim")
            b.add_box((sx, fy * 0.21, 1.04), (1.02, 0.08, 0.10), mat="rn_bronze_aged", bucket="metal_trim")
            # Geometric relief glyph bars & subtle cyan/amber inner energy vein!
            b.add_box((sx, fy * 0.20, 1.90), (0.035, 0.03, 1.38), mat="rn_glyph_cyan", bucket="raw")
            for kz in (1.42, 1.90, 2.38):
                b.add_box((sx, fy * 0.22, kz), (0.48 if kz == 1.90 else 0.34, 0.04, 0.045), mat="rn_bronze_bright", bucket="fine")
            # Subtle recessed upper cove amber glow strip under cornice
            b.add_box((sx, fy * 0.22, 3.04), (0.86, 0.03, 0.04), mat="rn_glyph_amber", bucket="raw")

    # Continuous horizontal bronze wainscot inlay trim
    for fy in (-1.0, 1.0):
        b.add_box((0.0, fy * 0.21, 0.90), (3.98, 0.05, 0.07), mat="rn_bronze_aged", bucket="metal_trim")
        b.add_box((0.0, fy * 0.22, 3.00), (3.98, 0.06, 0.08), mat="rn_bronze_aged", bucket="metal_trim")

    b.add_collider_box((0.0, 0.0, 1.80), (4.0, 0.44, 3.60))
    b.add_socket("west", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("east", (+2.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "wall_edge")


def _build_int_doorway_trap_4m(b: RuinsBuilder) -> None:
    """Iconic stepped trapezoidal interior stone & obsidian threshold portal (4.0m x 3.6m),
    guaranteed >= 2.40m base width x 3.05m clear walkable height!
    """
    # Flanking sculpted cyclopean piers (X in [-2.0, -1.24] and [+1.24, +2.0])
    for sx in (-1.0, 1.0):
        b.add_eroded_block(
            (sx * 1.62, 0.0, 1.80), (0.78, 0.56, 3.60), mat="rn_stone_primary",
            subdivs=(7, 6, 13), erode_amp=0.024, chip_amp=0.040, seed=1001 + int(sx * 9),
            taper_x_ends=True, flat_top=True, flat_bottom=True,
        )
        # Battered trapezoidal obsidian inner jambs (clear width 2.42m at floor -> 2.12m at Z=3.05m!)
        pts_b = [(sx * 1.21, -0.34, 0.0), (sx * 1.48, -0.34, 0.0), (sx * 1.48, +0.34, 0.0), (sx * 1.21, +0.34, 0.0)]
        pts_t = [(sx * 1.06, -0.32, 3.12), (sx * 1.38, -0.32, 3.12), (sx * 1.38, +0.32, 3.12), (sx * 1.06, +0.32, 3.12)]
        if sx < 0:
            pts_b = list(reversed(pts_b))
            pts_t = list(reversed(pts_t))
        b.add_frustum_poly(pts_b, pts_t, mat="rn_obsidian", bucket="stone_cut")

        # Stepped bronze chevron inlay ribs on front & back faces of jamb
        for fy in (-1.0, 1.0):
            b.add_cyl(
                (sx * 1.24, fy * 0.34, 0.06), (sx * 1.09, fy * 0.32, 3.08),
                0.048, 0.042, mat="rn_bronze_aged", bucket="metal_trim", segs=8,
            )
            b.add_cyl(
                (sx * 1.21, fy * 0.35, 0.25), (sx * 1.07, fy * 0.33, 2.95),
                0.016, 0.016, mat="rn_glyph_cyan", bucket="raw", segs=6,
            )
            # Decorative bronze side rivets/clamps
            for kz in (0.75, 1.55, 2.35):
                b.add_box((sx * 1.56, fy * 0.31, kz), (0.36, 0.06, 0.10), mat="rn_bronze_aged", bucket="fine")

    # Heavy stepped obsidian & carved stone lintel (bottom clear at Z = 3.06m!)
    b.add_box((0.0, 0.0, 3.22), (2.78, 0.66, 0.32), mat="rn_obsidian", bucket="stone_cut")
    b.add_eroded_block((0.0, 0.0, 3.46), (4.0, 0.56, 0.28), mat="rn_stone_carved", subdivs=(8, 3, 2), erode_amp=0.018, chip_amp=0.028, seed=1033, taper_x_ends=True, flat_top=True)
    for fy in (-1.0, 1.0):
        b.add_box((0.0, fy * 0.35, 3.22), (2.42, 0.05, 0.09), mat="rn_bronze_bright", bucket="metal_trim")
        b.add_crystal_prism((0.0, fy * 0.38, 3.22), radius=0.08, height=0.24, mat="rn_glyph_amber", sides=6)

    # Flush bronze threshold bar at floor
    b.add_box((0.0, 0.0, 0.008), (2.44, 0.42, 0.016), mat="rn_bronze_aged", bucket="metal_trim")
    b.add_box((0.0, 0.0, 0.014), (2.10, 0.04, 0.010), mat="rn_glyph_cyan", bucket="raw")

    b.add_collider_box((-1.62, 0.0, 1.80), (0.76, 0.62, 3.60))
    b.add_collider_box((+1.62, 0.0, 1.80), (0.76, 0.62, 3.60))
    b.add_collider_box((0.0, 0.0, 3.33), (2.60, 0.62, 0.54))
    b.add_socket("portal_s", (0.0, -0.35, 0.0), (0.0, -1.0, 0.0), "door_portal")
    b.add_socket("portal_n", (0.0, +0.35, 0.0), (0.0, +1.0, 0.0), "door_portal")


def _build_int_vault_ceiling_4m(b: RuinsBuilder) -> None:
    """4.0m x 4.0m corbelled megalithic stone vaulted ceiling (headroom >= 3.15m) with
    recessed geometric bronze ribs, central octagonal keystone medallion & subtle cove runes.
    """
    # Upper watertight stone cap slab (Z = 3.66..3.96)
    b.add_eroded_block((0.0, 0.0, 3.81), (4.0, 4.0, 0.30), mat="rn_stone_dark", subdivs=(6, 6, 2), erode_amp=0.018, chip_amp=0.025, seed=1101, taper_x_ends=True, flat_top=True)

    # 2-tier corbelled perimeter stone coffer ring (Z = 3.16..3.66)
    for side in (-1.0, 1.0):
        # Lower perimeter corbel beams (X and Y edges)
        b.add_eroded_block((side * 1.72, 0.0, 3.32), (0.58, 4.0, 0.34), mat="rn_stone_primary", subdivs=(4, 10, 3), erode_amp=0.022, chip_amp=0.036, seed=1111 + int(side * 5))
        b.add_eroded_block((0.0, side * 1.72, 3.32), (3.10, 0.58, 0.34), mat="rn_stone_primary", subdivs=(8, 4, 3), erode_amp=0.022, chip_amp=0.036, seed=1121 + int(side * 5))
        # Upper stepped inward corbel shelf
        b.add_eroded_block((side * 1.32, 0.0, 3.56), (0.52, 3.40, 0.24), mat="rn_stone_carved", subdivs=(4, 8, 3), erode_amp=0.018, chip_amp=0.030, seed=1131 + int(side * 5))
        b.add_eroded_block((0.0, side * 1.32, 3.56), (2.40, 0.52, 0.24), mat="rn_stone_carved", subdivs=(6, 4, 3), erode_amp=0.018, chip_amp=0.030, seed=1141 + int(side * 5))

    # Intersecting diagonal obsidian & bronze geometric vault ribs across the coffer
    for ang in (0.0, math.pi * 0.5, math.pi * 0.25, -math.pi * 0.25):
        L = 3.85 if abs(ang) in (0.0, math.pi * 0.5) else 4.60
        b.add_box((0.0, 0.0, 3.58), (L, 0.18, 0.16), mat="rn_obsidian", bucket="stone_cut", rot=(0, 0, ang))
        b.add_box((0.0, 0.0, 3.49), (L * 0.96, 0.08, 0.05), mat="rn_bronze_aged", bucket="metal_trim", rot=(0, 0, ang))

    # Central sculpted octagonal bronze & glowing cove keystone medallion
    b.add_ring_torus((0.0, 0.0, 3.52), major_r=0.78, minor_w=0.14, minor_h=0.12, mat="rn_bronze_aged", segs=16)
    b.add_ring_torus((0.0, 0.0, 3.50), major_r=0.52, minor_w=0.045, minor_h=0.04, mat="rn_glyph_amber", bucket="raw", segs=16)
    b.add_box((0.0, 0.0, 3.56), (0.48, 0.48, 0.12), mat="rn_obsidian", bucket="stone_cut", rot=(0, 0, math.pi * 0.25))

    b.add_collider_box((0.0, 0.0, 3.68), (4.0, 4.0, 0.56))
    b.add_socket("floor_below", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "tier")


def _build_int_vault_breach_4m(b: RuinsBuilder) -> None:
    """Partially collapsed 4.0m x 4.0m vaulted temple ceiling with a dramatic jagged central sky
    aperture (~2.3m x 2.1m clear!) letting golden exterior sunlight slash onto the floor below!
    """
    # Intact jagged outer perimeter stone vault frame leaving a huge sunlit hole in the center!
    # West edge block (X in [-2.0, -1.05])
    b.add_eroded_block((-1.52, 0.0, 3.56), (1.02, 4.0, 0.72), mat="rn_stone_primary", subdivs=(8, 12, 5), erode_amp=0.048, chip_amp=0.085, seed=1201, taper_x_ends=True)
    # East edge block (X in [+1.08, +2.0])
    b.add_eroded_block((+1.54, 0.0, 3.58), (0.98, 4.0, 0.70), mat="rn_stone_primary", subdivs=(8, 12, 5), erode_amp=0.048, chip_amp=0.085, seed=1211, taper_x_ends=True)
    # South & North fractured ledges leaving Y in [-1.02, +1.06] wide open to sky!
    b.add_eroded_block((0.0, -1.54, 3.60), (2.35, 0.96, 0.68), mat="rn_stone_carved", subdivs=(9, 6, 5), erode_amp=0.052, chip_amp=0.090, seed=1221)
    b.add_eroded_block((0.0, +1.56, 3.62), (2.35, 0.94, 0.70), mat="rn_stone_carved", subdivs=(9, 6, 5), erode_amp=0.052, chip_amp=0.090, seed=1231)

    # Jagged overhanging fractured stone teeth jutting partway over the sunlit breach rim
    for idx, (fx, fy, fz, fsize, frot) in enumerate([
        (-0.98, -0.78, 3.68, (0.68, 0.62, 0.42), (0.12, 0.22, 0.3)),
        (+0.96, +0.72, 3.70, (0.62, 0.58, 0.38), (-0.15, -0.18, -0.4)),
        (-0.82, +0.92, 3.74, (0.58, 0.52, 0.36), (0.18, -0.10, 0.5)),
        (+0.88, -0.88, 3.64, (0.54, 0.50, 0.36), (-0.12, 0.14, -0.3)),
    ]):
        b.add_eroded_block((fx, fy, fz), fsize, mat="rn_stone_dark", rot=frot, subdivs=(4, 4, 3), erode_amp=0.055, chip_amp=0.095, seed=1240 + idx * 17)

    # Sheared broken Precursor bronze ceiling ribs protruding dramatically across the sun shaft!
    b.add_cyl((-1.35, -0.20, 3.48), (-0.32, -0.05, 3.30), 0.048, 0.032, mat="rn_bronze_aged", bucket="metal_trim", segs=8)
    b.add_cyl((-1.35, +0.32, 3.55), (-0.48, +0.28, 3.46), 0.040, 0.028, mat="rn_bronze_bright", bucket="metal_trim", segs=8)
    b.add_cyl((+1.35, +0.15, 3.52), (+0.55, +0.02, 3.24), 0.048, 0.032, mat="rn_bronze_aged", bucket="metal_trim", segs=8)
    b.add_cyl((+0.12, -1.35, 3.50), (+0.04, -0.58, 3.36), 0.042, 0.028, mat="rn_bronze_aged", bucket="metal_trim", segs=8)

    # Trailing ancient roots / vines dangling down the sun-lit breach edge!
    root_paths = [
        [Vector((-1.05, -0.55, 3.92)), Vector((-0.92, -0.42, 3.45)), Vector((-0.86, -0.30, 2.85)), Vector((-0.94, -0.22, 2.35))],
        [Vector((-1.10, +0.42, 3.92)), Vector((-0.96, +0.35, 3.38)), Vector((-0.88, +0.28, 2.68))],
        [Vector((+1.04, +0.48, 3.92)), Vector((+0.90, +0.36, 3.42)), Vector((+0.84, +0.26, 2.75)), Vector((+0.78, +0.18, 2.25))],
        [Vector((+0.42, +1.08, 3.92)), Vector((+0.36, +0.92, 3.40)), Vector((+0.28, +0.85, 2.82))],
    ]
    for pts in root_paths:
        b.add_tube_path(pts, radius=0.055, mat="rn_moss_root", bucket="cable", radial_segs=7, taper_end=0.28)

    b.add_collider_box((-1.52, 0.0, 3.58), (0.98, 4.0, 0.72))
    b.add_collider_box((+1.54, 0.0, 3.58), (0.96, 4.0, 0.72))
    b.add_collider_box((0.0, -1.54, 3.60), (2.10, 0.94, 0.70))
    b.add_collider_box((0.0, +1.56, 3.60), (2.10, 0.94, 0.70))
    b.add_socket("floor_below", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "tier")


def _build_int_floor_glyph_4m(b: RuinsBuilder) -> None:
    """4.0m x 4.0m worn carved flagstone walkable floor (top strictly flush at Z = 0.0) inlaid
    with recessed radial/geometric bronze & faint glowing Precursor energy channels.
    """
    # Solid under-slab base (Z = -0.36..-0.06)
    b.add_box((0.0, 0.0, -0.21), (4.0, 4.0, 0.30), mat="rn_stone_dark", bucket="stone_cut")

    # 4x4 sculpted worn stone flagstones (Z = -0.10..0.0, flat_top=True so player walks smoothly!)
    for ix in range(4):
        for iy in range(4):
            cx = -1.485 + ix * 0.99
            cy = -1.485 + iy * 0.99
            b.add_eroded_block(
                (cx, cy, -0.05), (0.955, 0.955, 0.10),
                mat="rn_stone_carved" if (ix + iy) % 2 == 0 else "rn_stone_primary",
                subdivs=(5, 5, 2), erode_amp=0.008, chip_amp=0.018, seed=1300 + ix * 7 + iy * 13,
                flat_top=True,
            )

    # Flush geometric obsidian & bronze circuit inlays along border & central radial compass!
    for s in (-1.0, 1.0):
        b.add_box((s * 1.48, 0.0, -0.006), (0.08, 3.96, 0.016), mat="rn_bronze_aged", bucket="metal_trim")
        b.add_box((0.0, s * 1.48, -0.006), (3.96, 0.08, 0.016), mat="rn_bronze_aged", bucket="metal_trim")
    # Centerline cross channels + central octagonal glowing glyph ring
    b.add_box((0.0, 0.0, -0.008), (3.98, 0.16, 0.018), mat="rn_obsidian", bucket="stone_cut")
    b.add_box((0.0, 0.0, -0.008), (0.16, 3.98, 0.018), mat="rn_obsidian", bucket="stone_cut")
    b.add_box((0.0, 0.0, -0.002), (3.96, 0.036, 0.010), mat="rn_glyph_cyan", bucket="raw")
    b.add_box((0.0, 0.0, -0.002), (0.036, 3.96, 0.010), mat="rn_glyph_cyan", bucket="raw")
    b.add_ring_torus((0.0, 0.0, -0.005), major_r=0.92, minor_w=0.11, minor_h=0.018, mat="rn_bronze_aged", segs=16)
    b.add_ring_torus((0.0, 0.0, -0.002), major_r=0.58, minor_w=0.038, minor_h=0.012, mat="rn_glyph_amber", bucket="raw", segs=16)

    b.add_collider_box((0.0, 0.0, -0.18), (4.0, 4.0, 0.36))
    b.add_socket("center", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "interior_floor")


def _build_int_sunken_stair_4m(b: RuinsBuilder) -> None:
    """Steep carved stone subterranean temple staircase descending 3.6m over 4.0m
    (Upper landing at Y = -2.0, Z = +3.6m -> Lower landing at Y = +2.0, Z = 0.0m),
    2.70m clear walkable stair width flanked by stepped stone parapets & recessed wall-lamp alcoves!
    """
    n_steps = 14
    rise_total = GRID_H  # 3.6 m
    step_h = rise_total / n_steps
    y_top_edge = -1.96
    y_bot_edge = +1.96
    step_d = (y_bot_edge - y_top_edge) / n_steps

    # Solid sloped stone undercarriage beneath steps
    pts_side = [(-1.98, -1.98), (+1.98, -1.98), (+1.98, +1.98), (-1.98, +1.98)]
    b.add_box((0.0, 0.0, -0.18), (4.0, 4.0, 0.36), mat="rn_stone_dark", bucket="stone_cut")

    # 14 individual sculpted worn stone steps descending along +Y
    for i in range(n_steps):
        z_top = rise_total - i * step_h
        y_center = y_top_edge + (i + 0.5) * step_d
        # Stepped backing fill so stairs are completely solid from underneath
        b.add_box((0.0, y_center, (z_top - step_h) * 0.5), (2.78, step_d + 0.04, max(0.18, z_top - step_h)), mat="rn_stone_dark", bucket="stone_cut")
        # Sculpted worn stone tread split into 2 cyclopean stones with slight stagger
        split = 0.18 if i % 2 == 0 else -0.18
        w_l = 1.38 + split
        w_r = 2.76 - w_l
        b.add_eroded_block(
            (-1.38 + w_l * 0.5, y_center, z_top - step_h * 0.5), (w_l - 0.02, step_d + 0.04, step_h),
            mat="rn_stone_carved" if i % 2 == 0 else "rn_stone_primary",
            subdivs=(4, 2, 2), erode_amp=0.014, chip_amp=0.026, seed=1400 + i * 11, flat_top=True,
        )
        b.add_eroded_block(
            (+1.38 - w_r * 0.5, y_center, z_top - step_h * 0.5), (w_r - 0.02, step_d + 0.04, step_h),
            mat="rn_stone_primary" if i % 2 == 0 else "rn_stone_carved",
            subdivs=(4, 2, 2), erode_amp=0.014, chip_amp=0.026, seed=1450 + i * 13, flat_top=True,
        )
        # Subtle aged bronze step-edge nosing bar
        b.add_box((0.0, y_center + step_d * 0.45, z_top - 0.016), (2.56, 0.04, 0.028), mat="rn_bronze_aged", bucket="fine")

    # Flanking stepped battered stone parapet walls (X = ±1.68) with recessed warm amber lamp alcoves!
    slope_ang = math.atan2(rise_total, y_bot_edge - y_top_edge)
    for sx in (-1.0, 1.0):
        for seg_i in range(4):
            ya = -2.0 + seg_i * 1.0
            yc = ya + 0.5
            zh = rise_total - seg_i * 0.85 + 1.05
            b.add_eroded_block(
                (sx * 1.68, yc, zh * 0.5), (0.62, 1.02, zh),
                mat="rn_stone_primary", subdivs=(3, 4, 5), erode_amp=0.024, chip_amp=0.040,
                seed=1480 + seg_i * 7 + int(sx * 3), batter_x=0.90,
            )
            # Obsidian coping cap + recessed glowing amber lamp niche facing inward toward steps!
            b.add_box((sx * 1.68, yc, zh + 0.05), (0.56, 0.96, 0.10), mat="rn_obsidian", bucket="stone_cut")
            if seg_i in (1, 2):
                b.add_box((sx * 1.36, yc, zh - 0.42), (0.06, 0.44, 0.52), mat="rn_obsidian", bucket="stone_cut")
                b.add_box((sx * 1.34, yc, zh - 0.42), (0.04, 0.34, 0.06), mat="rn_bronze_bright", bucket="fine")
                b.add_crystal_prism((sx * 1.33, yc, zh - 0.42), radius=0.065, height=0.22, mat="rn_glyph_amber", sides=6)
        # Continuous angled bronze handrail bar on inner parapet edge
        b.add_cyl(
            (sx * 1.34, -1.85, rise_total + 0.88), (sx * 1.34, +1.85, 0.88),
            0.036, 0.036, mat="rn_bronze_aged", bucket="metal_trim", segs=8,
        )

    b.add_collider_box((0.0, 0.0, 1.40), (2.76, 4.0, 0.60))
    b.add_collider_box((-1.68, 0.0, 1.80), (0.64, 4.0, 3.60))
    b.add_collider_box((+1.68, 0.0, 1.80), (0.64, 4.0, 3.60))
    b.add_socket("stair_top", (0.0, -2.0, GRID_H), (0.0, -1.0, 0.0), "stair_top")
    b.add_socket("stair_bottom", (0.0, +2.0, 0.0), (0.0, +1.0, 0.0), "stair_bottom")


def _build_int_sanctum_rib_8m(b: RuinsBuilder) -> None:
    """Sweeping 8.0m wide x 7.2m tall double-height angled megalithic sanctum arch rib
    for framing the Grand Circular/Octagonal Relic Vault Chamber!
    """
    # Left & Right monumental battered base piers (X = ±3.48, Z = 0..3.6)
    for sx in (-1.0, 1.0):
        # Stepped pedestal base
        b.add_eroded_block((sx * 3.55, 0.0, 0.55), (1.35, 1.45, 1.10), mat="rn_stone_dark", subdivs=(5, 5, 3), erode_amp=0.028, chip_amp=0.045, seed=1501 + int(sx * 7), batter_x=0.92, flat_bottom=True)
        # Lower angled pier shaft (Z = 1.08..3.85, leaning slightly inward!)
        b.add_eroded_block((sx * 3.38, 0.0, 2.48), (1.18, 1.24, 2.80), mat="rn_stone_primary", rot=(0.0, sx * -0.10, 0.0), subdivs=(5, 4, 6), erode_amp=0.032, chip_amp=0.052, seed=1511 + int(sx * 7), batter_x=0.90)
        # Upper dramatic inward-canting haunch rib (Z = 3.70..6.35)
        b.add_eroded_block((sx * 2.55, 0.0, 5.15), (1.12, 1.16, 3.10), mat="rn_stone_carved", rot=(0.0, sx * -0.52, 0.0), subdivs=(5, 4, 6), erode_amp=0.030, chip_amp=0.048, seed=1521 + int(sx * 7), batter_x=0.88)

        # Precision Obsidian & Bronze Precursor Inner Spine Rib tracing the sweeping arch!
        # Lower vertical-angled inner spine
        b.add_box((sx * 2.86, 0.0, 2.25), (0.28, 0.84, 3.45), mat="rn_obsidian", bucket="stone_cut", rot=(0.0, sx * -0.10, 0.0))
        b.add_cyl((sx * 2.70, 0.0, 0.55), (sx * 2.44, 0.0, 3.85), 0.065, 0.058, mat="rn_bronze_aged", bucket="metal_trim", segs=8)
        b.add_cyl((sx * 2.66, 0.0, 0.70), (sx * 2.42, 0.0, 3.78), 0.024, 0.022, mat="rn_glyph_cyan", bucket="raw", segs=6)
        # Upper haunch inner spine
        b.add_box((sx * 2.02, 0.0, 4.98), (0.28, 0.80, 3.15), mat="rn_obsidian", bucket="stone_cut", rot=(0.0, sx * -0.52, 0.0))
        b.add_cyl((sx * 2.44, 0.0, 3.85), (sx * 1.18, 0.0, 6.26), 0.058, 0.052, mat="rn_bronze_bright", bucket="metal_trim", segs=8)
        b.add_cyl((sx * 2.42, 0.0, 3.85), (sx * 1.18, 0.0, 6.22), 0.022, 0.020, mat="rn_glyph_cyan", bucket="raw", segs=6)
        # Decorative protruding bronze collar brackets along haunch
        for k, (bx, bz, bp) in enumerate([(3.25, 1.35, -0.10), (3.08, 3.25, -0.10), (2.42, 4.85, -0.52), (1.72, 5.92, -0.52)]):
            b.add_box((sx * bx, 0.0, bz), (1.26, 1.32, 0.14), mat="rn_bronze_aged", bucket="metal_trim", rot=(0.0, sx * bp, 0.0))

    # Colossal trapezoidal Sanctum Crown Keystone Beam (Z = 6.22..7.20)
    b.add_eroded_block((0.0, 0.0, 6.72), (3.45, 1.24, 0.96), mat="rn_stone_primary", subdivs=(6, 4, 3), erode_amp=0.032, chip_amp=0.052, seed=1555, batter_x=0.88, flat_top=True)
    b.add_box((0.0, 0.0, 6.24), (2.65, 0.86, 0.24), mat="rn_obsidian", bucket="stone_cut")
    b.add_box((0.0, 0.0, 6.12), (2.35, 0.24, 0.09), mat="rn_bronze_bright", bucket="metal_trim")
    b.add_box((0.0, 0.0, 6.08), (1.90, 0.06, 0.03), mat="rn_glyph_amber", bucket="raw")

    b.add_collider_box((-3.45, 0.0, 2.20), (1.30, 1.35, 4.40))
    b.add_collider_box((+3.45, 0.0, 2.20), (1.30, 1.35, 4.40))
    b.add_collider_box((0.0, 0.0, 6.65), (6.50, 1.30, 1.10))
    b.add_socket("west_pier", (-4.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("east_pier", (+4.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "wall_edge")


def _build_int_artifact_dais(b: RuinsBuilder) -> None:
    """HERO CENTRAL RELIC VAULT FOCAL PIECE!
    Stepped circular/octagonal obsidian-and-stone dais supporting 8 angled stabilizer pylons,
    3 concentric floating/gimballed geometric bronze & obsidian astrolabe rings, and a
    levitating glowing holographic star-system crystal core with orbiting planetary nodes!
    """
    # 3-tier stepped octagonal stone & obsidian ritual dais (R = 2.45 -> 1.85 -> 1.22, Z = 0..0.92)
    tiers = [
        (0.00, 0.30, 2.45, "rn_stone_primary", True),
        (0.30, 0.62, 1.88, "rn_stone_carved",  True),
        (0.62, 0.94, 1.28, "rn_obsidian",      False),
    ]
    for ti, (z0, z1, rad, mat, is_stone) in enumerate(tiers):
        if is_stone:
            b.add_eroded_column((0, 0, z0), (0, 0, z1), rad, rad * 0.96, mat=mat, segs=16, rings=3, flutes=0, erode_amp=0.018, seed=1601 + ti * 13)
        else:
            b.add_cyl((0, 0, z0), (0, 0, z1), rad, rad * 0.94, mat=mat, bucket="stone_cut", segs=8)
        # Patinated bronze trim ring & recessed glowing energy ring on each tier step!
        b.add_ring_torus((0, 0, z1 - 0.02), major_r=rad * 0.95, minor_w=0.09, minor_h=0.06, mat="rn_bronze_aged", segs=16)
        b.add_ring_torus((0, 0, z1 + 0.01), major_r=rad * 0.88, minor_w=0.032, minor_h=0.024, mat="rn_glyph_cyan" if ti != 1 else "rn_glyph_amber", bucket="raw", segs=16)

    # Central sunken emitter well & projection lens atop dais (Z = 0.94..1.25)
    b.add_cyl((0, 0, 0.92), (0, 0, 1.18), 0.72, 0.56, mat="rn_bronze_aged", bucket="metal_trim", segs=16)
    b.add_cyl((0, 0, 1.14), (0, 0, 1.24), 0.44, 0.38, mat="rn_holo_core", bucket="raw", segs=16)

    # 8 radial inward-canted obsidian & bronze Precursor stabilizer pylons framing the levitating rings!
    for i in range(8):
        ang = (2.0 * math.pi * i) / 8.0
        ca, sa = math.cos(ang), math.sin(ang)
        p_base = (ca * 2.15, sa * 2.15, 0.32)
        p_mid = (ca * 1.72, sa * 1.72, 1.42)
        p_tip = (ca * 1.48, sa * 1.48, 1.98 if i % 2 == 0 else 1.58)
        b.add_cyl(p_base, p_mid, 0.16, 0.12, mat="rn_obsidian", bucket="stone_cut", segs=6)
        b.add_cyl(p_mid, p_tip, 0.11, 0.045, mat="rn_bronze_aged", bucket="metal_trim", segs=6)
        if i % 2 == 0:
            # Glowing emitter tip pointing toward the floating star core
            b.add_crystal_prism(p_tip, radius=0.055, height=0.18, mat="rn_glyph_cyan", sides=6, rot=(0, 0, ang))

    # 3 CONCENTRIC FLOATING / GIMBALLED GEOMETRIC ASTROLABE RINGS (centered at Z = 2.75!)
    cz = 2.75
    # Outer massive bronze & obsidian gimbal ring (R = 1.56m)
    rot_out = (math.radians(24), math.radians(-16), math.radians(15))
    b.add_ring_torus((0, 0, cz), major_r=1.56, minor_w=0.18, minor_h=0.22, mat="rn_obsidian", bucket="stone_cut", rot=rot_out, segs=48)
    b.add_ring_torus((0, 0, cz), major_r=1.64, minor_w=0.06, minor_h=0.08, mat="rn_bronze_bright", bucket="metal_trim", rot=rot_out, segs=48)
    b.add_ring_torus((0, 0, cz), major_r=1.47, minor_w=0.032, minor_h=0.04, mat="rn_glyph_amber", bucket="raw", rot=rot_out, segs=48)
    # 12 precision astrolabe caliper fins on outer ring
    rm_out = Euler(rot_out, "XYZ").to_matrix()
    for k in range(12):
        a = 2.0 * math.pi * k / 12.0
        pt = Vector((0, 0, cz)) + (rm_out @ Vector((1.72 * math.cos(a), 1.72 * math.sin(a), 0.0)))
        b.add_box(tuple(pt), (0.14, 0.06, 0.24), mat="rn_bronze_bright", bucket="fine", rot=rot_out)

    # Middle counter-tilted bronze astrolabe ring (R = 1.18m)
    rot_mid = (math.radians(-42), math.radians(32), math.radians(-20))
    b.add_ring_torus((0, 0, cz), major_r=1.18, minor_w=0.12, minor_h=0.15, mat="rn_bronze_aged", bucket="metal_trim", rot=rot_mid, segs=40)
    b.add_ring_torus((0, 0, cz), major_r=1.11, minor_w=0.028, minor_h=0.032, mat="rn_glyph_cyan", bucket="raw", rot=rot_mid, segs=40)

    # Inner high-speed gimbal ring (R = 0.80m)
    rot_in = (math.radians(68), math.radians(48), math.radians(10))
    b.add_ring_torus((0, 0, cz), major_r=0.80, minor_w=0.075, minor_h=0.095, mat="rn_bronze_bright", bucket="metal_trim", rot=rot_in, segs=36)
    b.add_ring_torus((0, 0, cz), major_r=0.74, minor_w=0.022, minor_h=0.024, mat="rn_holo_core", bucket="raw", rot=rot_in, segs=36)

    # LEVITATING HOLOGRAPHIC STAR-SYSTEM CRYSTAL CORE + ORBITING PLANETARY NODES!
    b.add_crystal_prism((0.0, 0.0, cz), radius=0.28, height=0.86, mat="rn_holo_core", sides=8)
    # 5 miniature glowing holographic planets + delicate orbital tracks
    orbits = [
        (0.46, 0.14, 0.5,  0.048, "rn_glyph_amber"),
        (0.64, -0.20, 2.2, 0.062, "rn_glyph_cyan"),
        (0.92, 0.28, 3.8,  0.055, "rn_holo_core"),
        (1.04, -0.15, 5.1, 0.045, "rn_glyph_amber"),
        (1.32, 0.10, 1.3,  0.070, "rn_glyph_cyan"),
    ]
    for orad, oz, oang, prad, pmat in orbits:
        b.add_ring_torus((0, 0, cz + oz), major_r=orad, minor_w=0.010, minor_h=0.010, mat="rn_glyph_cyan", bucket="raw", segs=32)
        b.add_crystal_prism((orad * math.cos(oang), orad * math.sin(oang), cz + oz), radius=prad, height=prad * 2.2, mat=pmat, sides=6)

    # Vertical faint holographic projection beam connecting emitter well to floating crystal core
    b.add_cyl((0, 0, 1.22), (0, 0, cz - 0.42), 0.12, 0.04, mat="rn_glyph_cyan", bucket="raw", segs=12)

    b.add_collider_box((0.0, 0.0, 1.60), (4.60, 4.60, 3.20))
    b.add_socket("center", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")


def _build_int_sarcophagus_plinth(b: RuinsBuilder) -> None:
    """Carved stone relic pedestal / sealed Precursor stasis vault box with heavy bronze
    clamping ribs and faint etched glowing energy seals.
    """
    # Stepped carved stone pedestal base (Z = 0..0.56)
    b.add_eroded_block((0.0, 0.0, 0.16), (1.76, 2.94, 0.32), mat="rn_stone_dark", subdivs=(5, 7, 2), erode_amp=0.022, chip_amp=0.036, seed=1701, batter_x=0.95, batter_y=0.96, flat_bottom=True)
    b.add_eroded_block((0.0, 0.0, 0.44), (1.46, 2.62, 0.28), mat="rn_stone_carved", subdivs=(5, 7, 2), erode_amp=0.018, chip_amp=0.030, seed=1711, batter_x=0.94, batter_y=0.95)

    # Trapezoidal chamfered obsidian stasis sarcophagus casket (Z = 0.56..1.28)
    pts_b = [(-0.56, -1.16, 0.56), (+0.56, -1.16, 0.56), (+0.62, 0.0, 0.56), (+0.50, +1.16, 0.56), (-0.50, +1.16, 0.56), (-0.62, 0.0, 0.56)]
    pts_t = [(-0.46, -1.06, 1.18), (+0.46, -1.06, 1.18), (+0.52, 0.0, 1.18), (+0.42, +1.06, 1.18), (-0.42, +1.06, 1.18), (-0.52, 0.0, 1.18)]
    b.add_frustum_poly(pts_b, pts_t, mat="rn_obsidian", bucket="stone_cut")

    # Recessed glowing stasis seal seam around the lid perimeter!
    b.add_box((0.0, 0.0, 1.19), (1.02, 2.14, 0.038), mat="rn_glyph_cyan", bucket="raw")
    # Heavy sculpted overhanging beveled lid
    pts_lb = [(-0.50, -1.10, 1.21), (+0.50, -1.10, 1.21), (+0.56, 0.0, 1.21), (+0.46, +1.10, 1.21), (-0.46, +1.10, 1.21), (-0.56, 0.0, 1.21)]
    pts_lt = [(-0.34, -0.94, 1.44), (+0.34, -0.94, 1.44), (+0.38, 0.0, 1.44), (+0.30, +0.94, 1.44), (-0.30, +0.94, 1.44), (-0.38, 0.0, 1.44)]
    b.add_frustum_poly(pts_lb, pts_lt, mat="rn_stone_carved", bucket="stone_cut")

    # 4 heavy forged bronze clamping bands wrapping across lid & sides
    for ky in (-0.82, -0.28, +0.28, +0.82):
        b.add_box((0.0, ky, 1.38), (0.86, 0.11, 0.16), mat="rn_bronze_aged", bucket="metal_trim")
        for sx in (-1.0, 1.0):
            b.add_box((sx * 0.56, ky, 0.94), (0.10, 0.12, 0.72), mat="rn_bronze_aged", bucket="metal_trim", rot=(0, sx * -0.14, 0))
            b.add_box((sx * 0.60, ky, 0.62), (0.14, 0.16, 0.14), mat="rn_bronze_bright", bucket="fine")

    # Etched glowing central spine glyph along top of lid
    b.add_box((0.0, 0.0, 1.45), (0.08, 1.65, 0.025), mat="rn_bronze_bright", bucket="fine")
    b.add_box((0.0, 0.0, 1.462), (0.03, 1.45, 0.014), mat="rn_glyph_amber", bucket="raw")

    b.add_collider_box((0.0, 0.0, 0.75), (1.76, 2.94, 1.50))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")


def _build_int_braziers_pylon(b: RuinsBuilder) -> None:
    """Sculpted tripod/monolith stone-and-bronze light vessel casting warm amber or cool teal
    bounce light through dark subterranean vaults.
    """
    # Hexagonal stepped stone base plinth (Z = 0..0.38)
    b.add_eroded_column((0, 0, 0.0), (0, 0, 0.36), 0.52, 0.44, mat="rn_stone_dark", segs=12, rings=3, flutes=0, erode_amp=0.016, seed=1801)
    # Central fluted obsidian core shaft
    b.add_cyl((0, 0, 0.34), (0, 0, 1.56), 0.22, 0.16, mat="rn_obsidian", bucket="stone_cut", segs=6)

    # 3 sweeping battered carved stone & bronze tripod fins cradling the vessel
    for i in range(3):
        ang = (2.0 * math.pi * i) / 3.0
        ca, sa = math.cos(ang), math.sin(ang)
        b.add_eroded_block(
            (ca * 0.28, sa * 0.28, 0.98), (0.28, 0.16, 1.32), mat="rn_stone_primary",
            rot=(0.0, 0.0, ang), subdivs=(3, 2, 5), erode_amp=0.016, chip_amp=0.028, seed=1810 + i * 11, batter_x=0.72,
        )
        # Curved bronze outer spine curving up to embrace the brazier chalice
        pts = [
            Vector((ca * 0.44, sa * 0.44, 0.32)),
            Vector((ca * 0.36, sa * 0.36, 1.10)),
            Vector((ca * 0.42, sa * 0.42, 1.65)),
            Vector((ca * 0.32, sa * 0.32, 2.08)),
        ]
        b.add_tube_path(pts, radius=0.042, mat="rn_bronze_aged", bucket="cable", radial_segs=8, taper_end=0.65)

    # Stepped bronze light vessel chalice (Z = 1.52..1.88)
    b.add_cyl((0, 0, 1.52), (0, 0, 1.72), 0.18, 0.38, mat="rn_bronze_aged", bucket="metal_trim", segs=12)
    b.add_ring_torus((0, 0, 1.76), major_r=0.38, minor_w=0.08, minor_h=0.08, mat="rn_bronze_bright", segs=18)
    # Glowing crystal flame/energy emitter core floating gently inside the bronze cage!
    b.add_crystal_prism((0.0, 0.0, 1.94), radius=0.16, height=0.46, mat="rn_glyph_amber", sides=6)
    b.add_ring_torus((0, 0, 1.96), major_r=0.28, minor_w=0.032, minor_h=0.04, mat="rn_bronze_bright", rot=(0.25, -0.15, 0), segs=20)

    b.add_collider_box((0.0, 0.0, 1.08), (0.96, 0.96, 2.16))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")


# ===========================================================================
# CATEGORY 3: RUINED RUBBLE, OVERGROWTH & EXPEDITION PROPS (10 PARTS)
# ===========================================================================

def _build_fallen_pillar_chunk(b: RuinsBuilder) -> None:
    """Fractured toppled fluted megalithic column drum half-buried in sculpted dirt/rubble."""
    # Sculpted half-buried earth/sand drift mound cradling the fallen column
    b.add_boulder_rock((0.0, 0.0, -0.04), (1.75, 1.15, 0.36), mat="rn_rubble_earth", subdivs=3, seed=1901, flatten_bottom=True)

    # Toppled fractured fluted column drum resting at a slight settled angle
    b.add_eroded_column(
        (-1.28, -0.08, 0.36), (+1.18, +0.10, 0.48), 0.54, 0.50,
        mat="rn_stone_primary", segs=24, rings=10, flutes=8, flute_depth=0.055,
        erode_amp=0.034, seed=1911, broken_top=0.42,
    )
    # Cracked bronze drum collar band still clinging to one end!
    b.add_ring_torus(
        (-0.55, -0.02, 0.40), major_r=0.52, minor_w=0.08, minor_h=0.10,
        mat="rn_bronze_aged", rot=(0.0, math.pi * 0.5 - 0.06, 0.08),
        segs=22, arc_start_deg=-35.0, arc_end_deg=235.0,
    )
    # Fractured satellite stone chips scattered beside the broken drum end
    for idx, (rx, ry, rz, rads, rz_rot) in enumerate([
        (+1.32, +0.34, 0.16, (0.34, 0.24, 0.20), 0.5),
        (+1.10, -0.46, 0.14, (0.28, 0.22, 0.16), -0.8),
        (-1.42, +0.38, 0.15, (0.30, 0.24, 0.18), 1.2),
        (-0.18, -0.64, 0.12, (0.26, 0.18, 0.14), 0.2),
    ]):
        b.add_boulder_rock((rx, ry, rz), rads, mat="rn_stone_carved" if idx % 2 == 0 else "rn_stone_dark", rot=(0.1, -0.1, rz_rot), subdivs=2, seed=1930 + idx * 11)

    b.add_collider_box((0.0, 0.0, 0.45), (2.80, 1.35, 0.90))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")


def _build_rubble_mound_4m(b: RuinsBuilder) -> None:
    """Sculpted cluster of tumbled weathered carved stones, fractured frieze slabs,
    earth/sand drift core & protruding broken bronze bars.
    """
    # Compact rocky earth drift core nested underneath (NOT a wide smooth pancake!)
    b.add_boulder_rock((0.0, 0.0, 0.06), (1.58, 1.32, 0.36), mat="rn_rubble_earth", subdivs=3, seed=2001, flatten_bottom=True)

    # 11 overlapping tumbled carved cyclopean masonry blocks & fractured cornice slabs!
    slabs = [
        ((-0.48, -0.18, 0.44), (1.18, 0.78, 0.56), (0.26, -0.18, 0.42), "rn_stone_primary"),
        ((+0.56, +0.24, 0.42), (1.10, 0.72, 0.52), (-0.28, 0.22, -0.55), "rn_stone_carved"),
        ((+0.06, -0.64, 0.32), (1.02, 0.62, 0.46), (0.18, 0.30, 1.05), "rn_stone_dark"),
        ((-1.02, +0.36, 0.32), (0.88, 0.58, 0.42), (-0.15, -0.26, -0.25), "rn_stone_carved"),
        ((+0.10, +0.16, 0.78), (0.94, 0.58, 0.44), (0.35, -0.22, 0.78), "rn_stone_primary"),
        ((+1.16, -0.30, 0.24), (0.76, 0.54, 0.38), (-0.12, 0.18, 0.35), "rn_stone_primary"),
        ((-1.24, -0.46, 0.22), (0.72, 0.50, 0.34), (0.16, -0.14, -0.82), "rn_stone_dark"),
        ((-0.42, +0.76, 0.28), (0.84, 0.52, 0.38), (0.24, 0.16, 0.55), "rn_stone_primary"),
        ((+0.88, +0.78, 0.26), (0.74, 0.48, 0.36), (-0.22, -0.18, 1.25), "rn_stone_carved"),
        ((-0.82, -0.78, 0.20), (0.68, 0.48, 0.32), (0.12, 0.25, -0.40), "rn_stone_carved"),
        ((+0.55, -0.92, 0.20), (0.66, 0.44, 0.30), (-0.18, 0.14, 0.62), "rn_stone_dark"),
    ]
    for i, (pos, sz, rot, mat) in enumerate(slabs):
        b.add_eroded_block(pos, sz, mat=mat, rot=rot, subdivs=(5, 4, 3), erode_amp=0.045, chip_amp=0.080, seed=2020 + i * 17, fracture_top=0.22)

    # Angular fractured stone boulders scattered tightly around the edges
    for i, (rx, ry, rz, rads) in enumerate([
        (-1.62, +0.12, 0.16, (0.36, 0.28, 0.22)),
        (+1.58, +0.44, 0.17, (0.38, 0.26, 0.22)),
        (+0.42, -1.24, 0.15, (0.34, 0.26, 0.18)),
        (-0.58, +1.12, 0.18, (0.40, 0.28, 0.22)),
        (+1.12, +0.92, 0.15, (0.32, 0.24, 0.20)),
        (-1.38, +0.85, 0.14, (0.30, 0.24, 0.18)),
        (+1.42, -0.82, 0.15, (0.32, 0.24, 0.20)),
    ]):
        b.add_boulder_rock((rx, ry, rz), rads, mat="rn_stone_primary" if i % 2 == 0 else "rn_stone_dark", subdivs=2, seed=2060 + i * 13)

    # Broken Precursor obsidian slab & bent bronze structural rods poking out of rubble!
    b.add_box((-0.22, +0.42, 0.74), (0.88, 0.50, 0.12), mat="rn_obsidian", bucket="stone_cut", rot=(0.45, 0.22, -0.35))
    b.add_cyl((-0.30, +0.10, 0.65), (+0.48, -0.25, 1.30), 0.038, 0.024, mat="rn_bronze_aged", bucket="metal_trim", segs=8)
    b.add_cyl((+0.25, +0.28, 0.58), (+0.88, +0.62, 1.08), 0.032, 0.022, mat="rn_bronze_bright", bucket="metal_trim", segs=8)

    b.add_collider_box((0.0, 0.0, 0.55), (3.60, 2.80, 1.10))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")


def _build_relic_relay_node(b: RuinsBuilder) -> None:
    """Waist-high faceted obsidian & bronze precursor interface pedestal with curved containment
    prongs and a levitating geometric crystal prism.
    """
    # Stepped hexagonal carved stone & obsidian base (Z = 0..0.34)
    b.add_eroded_column((0, 0, 0.0), (0, 0, 0.24), 0.62, 0.54, mat="rn_stone_carved", segs=12, rings=2, flutes=0, erode_amp=0.014, seed=2101)
    b.add_cyl((0, 0, 0.22), (0, 0, 0.36), 0.48, 0.42, mat="rn_obsidian", bucket="stone_cut", segs=6)

    # Tapered faceted obsidian pedestal monolith (Z = 0.36..1.18)
    b.add_cyl((0, 0, 0.36), (0, 0, 1.18), 0.34, 0.26, mat="rn_obsidian", bucket="stone_cut", segs=6)
    # Angled Precursor interface glyph face on -Y side
    b.add_box((0.0, -0.25, 0.88), (0.34, 0.14, 0.42), mat="rn_bronze_aged", bucket="metal_trim", rot=(0.38, 0, 0))
    b.add_box((0.0, -0.31, 0.90), (0.24, 0.04, 0.30), mat="rn_obsidian", bucket="stone_cut", rot=(0.38, 0, 0))
    for kz in (-0.08, 0.0, +0.08):
        b.add_box((0.0, -0.33 + kz * 0.35, 0.90 + kz), (0.18, 0.018, 0.022), mat="rn_glyph_cyan", bucket="raw", rot=(0.38, 0, 0))

    # Emitter collar & 3 curved bronze containment prongs embracing a floating crystal prism!
    b.add_ring_torus((0, 0, 1.20), major_r=0.30, minor_w=0.075, minor_h=0.08, mat="rn_bronze_aged", segs=18)
    for i in range(3):
        ang = (2.0 * math.pi * i) / 3.0 + math.pi / 6.0
        ca, sa = math.cos(ang), math.sin(ang)
        pts = [
            Vector((ca * 0.30, sa * 0.30, 1.18)),
            Vector((ca * 0.40, sa * 0.40, 1.44)),
            Vector((ca * 0.26, sa * 0.26, 1.72)),
        ]
        b.add_tube_path(pts, radius=0.032, mat="rn_bronze_bright", bucket="cable", radial_segs=8, taper_end=0.55)

    # Floating glowing crystal prism + delicate halo ring
    b.add_crystal_prism((0.0, 0.0, 1.56), radius=0.14, height=0.44, mat="rn_holo_core", sides=6, rot=(0.14, -0.10, 0.3))
    b.add_ring_torus((0.0, 0.0, 1.56), major_r=0.26, minor_w=0.024, minor_h=0.028, mat="rn_bronze_bright", rot=(-0.38, 0.22, 0), segs=24)

    b.add_collider_box((0.0, 0.0, 0.88), (1.15, 1.15, 1.76))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")


def _build_carved_stele_slab(b: RuinsBuilder) -> None:
    """Tall weathered freestanding inscribed stone tablet (3.55m H) with deep geometric
    Precursor carvings, recessed glowing script channels, forged bronze clamps & -1.2m skirt.
    """
    # Deep buried stone root + weathered stepped plinth base
    b.add_eroded_block((0.0, 0.0, -0.60), (1.76, 0.96, 1.24), mat="rn_stone_dark", subdivs=(5, 3, 4), erode_amp=0.04, chip_amp=0.05, seed=2201, flat_top=True)
    b.add_eroded_block((0.0, 0.0, 0.22), (1.72, 0.92, 0.44), mat="rn_stone_primary", subdivs=(5, 3, 3), erode_amp=0.032, chip_amp=0.050, seed=2209, batter_x=0.92, batter_y=0.90)

    # Tall battered tapering inscribed stone stele monolith (Z = 0.42..3.48)
    b.add_eroded_block(
        (0.0, 0.0, 1.96), (1.42, 0.46, 3.12), mat="rn_stone_carved",
        subdivs=(7, 3, 9), erode_amp=0.032, chip_amp=0.058, strata_amp=0.014,
        seed=2221, batter_x=0.80, batter_y=0.82, fracture_top=0.18, fracture_slope_x=0.12,
    )
    # Recessed Precursor geometric glyph panels on BOTH front (-Y) and back (+Y) faces!
    for fy in (-1.0, 1.0):
        b.add_glyph_panel((0.0, fy * 0.22, 1.98), width=0.82, height=2.25, facing_y=fy, mat_frame="rn_bronze_aged", mat_glow="rn_glyph_cyan", style=0)
        # Flanking carved geometric step notches
        for kz in (1.05, 1.75, 2.45):
            b.add_box((0.0, fy * 0.25, kz), (1.08 - (kz - 1.0) * 0.08, 0.06, 0.09), mat="rn_obsidian", bucket="stone_cut")

    # Heavy forged aged-bronze clamping bands wrapping around the weathered stele
    for kz, kw in ((0.78, 1.40), (2.82, 1.20)):
        b.add_box((0.0, 0.0, kz), (kw, 0.52, 0.13), mat="rn_bronze_aged", bucket="metal_trim")
        for sx in (-1.0, 1.0):
            b.add_box((sx * (kw * 0.5 + 0.02), 0.0, kz), (0.09, 0.56, 0.18), mat="rn_bronze_bright", bucket="fine")

    b.add_collider_box((0.0, 0.0, 1.78), (1.65, 0.72, 3.56))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")


def _build_broken_ring_arch(b: RuinsBuilder) -> None:
    """ICONIC HERO SILHOUETTE PIECE!
    Half-buried giant curved metallic/obsidian-and-stone Precursor ring fragment (~11m span,
    ~8.8m tall, -3.5m buried root) jutting dramatically out of the planetary terrain at an angle!
    """
    # Center of giant ring lies below ground so the sweeping arc erupts dramatically out of the earth!
    # Ring radius R = 7.4m, arc sweeps from -18° (deeply buried at Z=-3.2) to +96° (jagged skyward shattered tip at Z=+8.6m!)
    R = 7.40
    cx, cz = -2.20, 1.20
    tilt_x = math.radians(14.0)
    rot_m = Euler((tilt_x, 0.0, 0.0), "XYZ").to_matrix()

    def ring_pt(rad_r: float, ang_deg: float, y_off: float = 0.0) -> Vector:
        a = math.radians(ang_deg)
        local = Vector((cx + rad_r * math.cos(a), y_off, cz + rad_r * math.sin(a)))
        return rot_m @ local

    # Continuous swept inner obsidian megastructure spine + aged bronze structural rails!
    b.add_ring_torus(
        tuple(rot_m @ Vector((cx, 0.0, cz))), major_r=R, minor_w=1.35, minor_h=1.45,
        mat="rn_obsidian", bucket="stone_cut",
        rot=(math.pi * 0.5 + tilt_x, 0.0, 0.0), segs=44,
        arc_start_deg=-26.0, arc_end_deg=92.0,
    )
    # Recessed glowing Precursor cyan/amber energy channels along inner & outer faces of the giant ring!
    for dr, dy, emat in ((-0.70, 0.0, "rn_glyph_cyan"), (+0.70, 0.0, "rn_glyph_amber")):
        b.add_ring_torus(
            tuple(rot_m @ Vector((cx, dy, cz))), major_r=R + dr, minor_w=0.14, minor_h=0.22,
            mat=emat, bucket="raw",
            rot=(math.pi * 0.5 + tilt_x, 0.0, 0.0), segs=44,
            arc_start_deg=-18.0, arc_end_deg=88.0,
        )
    # Parallel aged bronze twin flange rails along front & back of the ring
    for dy in (-0.74, +0.74):
        b.add_ring_torus(
            tuple(rot_m @ Vector((cx, dy, cz))), major_r=R, minor_w=1.48, minor_h=0.16,
            mat="rn_bronze_aged", bucket="metal_trim",
            rot=(math.pi * 0.5 + tilt_x, 0.0, 0.0), segs=44,
            arc_start_deg=-24.0, arc_end_deg=90.0,
        )

    # Eroded segmented cyclopean stone armor cladding jackets (partially sheared off near top!)
    cladding_angles = [-16, -4, 8, 20, 32, 44, 56, 68, 80]
    for ci, deg in enumerate(cladding_angles):
        p = ring_pt(R + 0.10, deg, 0.0)
        a = math.radians(deg)
        # Tangent orientation along ring
        pitch = -(a - math.pi * 0.5)
        # Leave gaps near the top so the inner obsidian & bronze megastructure shows dramatically!
        if ci in (6, 8):
            # Half-sheared armor slab
            b.add_eroded_block(
                tuple(p), (1.35, 1.78, 1.55), mat="rn_stone_carved",
                rot=(tilt_x, pitch, 0.0), subdivs=(5, 4, 4), erode_amp=0.055, chip_amp=0.095,
                seed=2310 + ci * 19, fracture_top=0.45,
            )
        else:
            b.add_eroded_block(
                tuple(p), (1.52, 1.88, 1.78), mat="rn_stone_primary" if ci % 2 == 0 else "rn_stone_carved",
                rot=(tilt_x, pitch, 0.0), subdivs=(5, 4, 4), erode_amp=0.048, chip_amp=0.080,
                seed=2310 + ci * 19,
            )
        # Heavy bronze structural rib collar between cladding segments
        p_rib = ring_pt(R, deg + 6.0, 0.0)
        b.add_box(tuple(p_rib), (0.28, 2.02, 1.96), mat="rn_bronze_aged", bucket="metal_trim", rot=(tilt_x, pitch, 0.0))

    # Jagged shattered upper tip: protruding broken bronze megastructure girders & glowing conduit!
    for dr, dy, ext in ((-0.42, -0.45, 1.45), (+0.38, +0.42, 1.15), (0.0, -0.10, 1.85), (-0.25, +0.35, 0.95)):
        p0 = ring_pt(R + dr, 88.0, dy)
        p1 = ring_pt(R + dr, 92.0 + ext * 7.5, dy * 0.9)
        b.add_cyl(tuple(p0), tuple(p1), 0.11, 0.055, mat="rn_bronze_bright", bucket="metal_trim", segs=8)

    # Ground-contact sculpted earth/rubble collar where the giant ring erupts from the terrain!
    base_pt = ring_pt(R, -10.0, 0.0)
    b.add_boulder_rock((base_pt.x, base_pt.y, 0.15), (2.65, 2.15, 0.95), mat="rn_rubble_earth", subdivs=3, seed=2391, flatten_bottom=True)
    for k, (ox, oy, rads) in enumerate([(-1.4, -1.2, (0.65, 0.50, 0.42)), (+1.3, +1.1, (0.72, 0.55, 0.45)), (+1.6, -0.9, (0.55, 0.42, 0.34))]):
        b.add_boulder_rock((base_pt.x + ox, base_pt.y + oy, 0.25), rads, mat="rn_stone_dark", subdivs=2, seed=2395 + k * 7)

    b.add_collider_box((base_pt.x, base_pt.y, 2.5), (3.5, 2.6, 5.5))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")


def _build_stone_basin_channel(b: RuinsBuilder) -> None:
    """Recessed carved ritual/coolant basin (2.2m W x 3.6m L) with weathered cyclopean rims,
    sunken aged bronze geometric grate bars & faint bioluminescent energy glow beneath.
    """
    # Solid basin bottom slab + faint glowing submerged Precursor coolant/energy pool!
    b.add_box((0.0, 0.0, 0.12), (2.10, 3.50, 0.24), mat="rn_stone_dark", bucket="stone_cut")
    b.add_box((0.0, 0.0, 0.25), (1.36, 2.76, 0.04), mat="rn_glyph_cyan", bucket="raw")

    # 4 carved eroded stone rim walls framing the sunken trough (Z = 0..0.64)
    for sx in (-1.0, 1.0):
        b.add_eroded_block((sx * 0.88, 0.0, 0.32), (0.44, 3.60, 0.64), mat="rn_stone_primary", subdivs=(3, 8, 3), erode_amp=0.024, chip_amp=0.040, seed=2401 + int(sx * 7), batter_x=0.90, flat_bottom=True)
        b.add_box((sx * 0.72, 0.0, 0.64), (0.14, 3.30, 0.07), mat="rn_obsidian", bucket="stone_cut")
    for sy in (-1.0, 1.0):
        b.add_eroded_block((0.0, sy * 1.58, 0.32), (1.42, 0.44, 0.64), mat="rn_stone_carved", subdivs=(5, 3, 3), erode_amp=0.024, chip_amp=0.040, seed=2421 + int(sy * 7), flat_bottom=True)
        # Carved spout head monoliths at both ends of basin
        b.add_box((0.0, sy * 1.48, 0.56), (0.62, 0.38, 0.44), mat="rn_obsidian", bucket="stone_cut")
        b.add_box((0.0, sy * 1.32, 0.54), (0.34, 0.14, 0.14), mat="rn_bronze_aged", bucket="metal_trim")

    # Sunken aged bronze geometric grate bars spanning over the glowing energy channel (Z = 0.44)
    for ky in np.linspace(-1.18, +1.18, 11):
        b.add_box((0.0, float(ky), 0.44), (1.36, 0.055, 0.055), mat="rn_bronze_aged", bucket="metal_trim")
    for kx in (-0.42, 0.0, +0.42):
        b.add_box((kx, 0.0, 0.42), (0.06, 2.68, 0.045), mat="rn_bronze_bright", bucket="fine")

    b.add_collider_box((0.0, 0.0, 0.34), (2.20, 3.60, 0.68))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")


def _build_expedition_tent_frame(b: RuinsBuilder) -> None:
    """Contrasting modern human archaeological survey canopy/tarp over tubular frame &
    folding field worktable with glowing site-scan tablet, charts & core samples!
    """
    w, d, h_eave, h_peak = 4.0, 3.0, 2.28, 2.74
    hw, hd = w * 0.5, d * 0.5

    # 4 telescopic aluminum corner legs with wide base footplates + diagonal cross-braces
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.add_cyl((sx * hw, sy * hd, 0.0), (sx * hw, sy * hd, h_eave), 0.032, 0.028, mat="rn_exp_steel", bucket="metal_trim", segs=10)
            b.add_box((sx * hw, sy * hd, 0.015), (0.18, 0.18, 0.03), mat="rn_exp_olive", bucket="fine")
            # Guy-rope anchored out to ground stake!
            gx, gy = sx * (hw + 0.72), sy * (hd + 0.62)
            b.add_tube_path([Vector((sx * hw, sy * hd, h_eave - 0.08)), Vector((gx, gy, 0.08))], radius=0.009, mat="rn_exp_cable", bucket="cable", radial_segs=5)
            b.add_cyl((gx, gy, 0.0), (gx + sx * 0.04, gy + sy * 0.04, 0.22), 0.014, 0.010, mat="rn_exp_orange", bucket="fine", segs=6)

    # Perimeter scissor-truss eave beams & peaked ridge poles
    for sy in (-hd, +hd):
        b.add_cyl((-hw, sy, h_eave), (+hw, sy, h_eave), 0.024, 0.024, mat="rn_exp_steel", bucket="metal_trim", segs=8)
        b.add_cyl((-hw, sy, h_eave - 0.26), (+hw, sy, h_eave - 0.26), 0.014, 0.014, mat="rn_exp_steel", bucket="fine", segs=6)
        for ix in range(4):
            xa = -hw + ix * (w / 4.0)
            xb = xa + w / 4.0
            b.add_cyl((xa, sy, h_eave), (xb, sy, h_eave - 0.26), 0.011, 0.011, mat="rn_exp_steel", bucket="fine", segs=6)
            b.add_cyl((xa, sy, h_eave - 0.26), (xb, sy, h_eave), 0.011, 0.011, mat="rn_exp_steel", bucket="fine", segs=6)
    for sx in (-hw, +hw):
        b.add_cyl((sx, -hd, h_eave), (sx, +hd, h_eave), 0.024, 0.024, mat="rn_exp_steel", bucket="metal_trim", segs=8)
        b.add_cyl((sx, -hd, h_eave), (sx, 0.0, h_peak), 0.022, 0.022, mat="rn_exp_steel", bucket="metal_trim", segs=8)
        b.add_cyl((sx, +hd, h_eave), (sx, 0.0, h_peak), 0.022, 0.022, mat="rn_exp_steel", bucket="metal_trim", segs=8)
    b.add_cyl((-hw, 0.0, h_peak), (+hw, 0.0, h_peak), 0.026, 0.026, mat="rn_exp_steel", bucket="metal_trim", segs=8)

    # High-poly sculpted catenary-sagging tensioned expedition canvas tarp roof!
    bm = b._bm("sculpt")
    nx, ny = 22, 18
    xs = np.linspace(-hw - 0.14, hw + 0.14, nx + 1)
    ys = np.linspace(-hd - 0.12, hd + 0.12, ny + 1)
    grid_top = [[None] * (ny + 1) for _ in range(nx + 1)]
    grid_bot = [[None] * (ny + 1) for _ in range(nx + 1)]
    thick = 0.024
    for ix in range(nx + 1):
        for iy in range(ny + 1):
            x, y = float(xs[ix]), float(ys[iy])
            # Peaked A-frame ridge along Y=0 with natural catenary fabric sag & subtle wind ripple!
            ay = abs(y) / (hd + 0.12)
            base_z = h_peak * (1.0 - ay) + h_eave * ay
            sag = -0.10 * math.sin(min(1.0, ay) * math.pi) * (0.45 + 0.55 * math.cos(x / hw * math.pi * 0.5))
            ripple = 0.018 * math.sin(x * 3.8 + y * 2.1) * math.sin(min(1.0, ay) * math.pi)
            # Short valance skirt hanging down at eave edges
            valance = -0.16 * max(0.0, (ay - 0.92) / 0.08)
            z = base_z + sag + ripple + valance
            grid_top[ix][iy] = bm.verts.new(Vector((x, y, z + thick * 0.5)))
            grid_bot[ix][iy] = bm.verts.new(Vector((x, y, z - thick * 0.5)))

    faces = []
    for ix in range(nx):
        for iy in range(ny):
            faces.append(bm.faces.new([grid_top[ix][iy], grid_top[ix + 1][iy], grid_top[ix + 1][iy + 1], grid_top[ix][iy + 1]]))
            faces.append(bm.faces.new([grid_bot[ix][iy], grid_bot[ix][iy + 1], grid_bot[ix + 1][iy + 1], grid_bot[ix + 1][iy]]))
    # Perimeter stitched hem faces
    for ix in range(nx):
        faces.append(bm.faces.new([grid_top[ix][0], grid_bot[ix][0], grid_bot[ix + 1][0], grid_top[ix + 1][0]]))
        faces.append(bm.faces.new([grid_top[ix + 1][ny], grid_bot[ix + 1][ny], grid_bot[ix][ny], grid_top[ix][ny]]))
    for iy in range(ny):
        faces.append(bm.faces.new([grid_top[0][iy + 1], grid_bot[0][iy + 1], grid_bot[0][iy], grid_top[0][iy]]))
        faces.append(bm.faces.new([grid_top[nx][iy], grid_bot[nx][iy], grid_bot[nx][iy + 1], grid_top[nx][iy + 1]]))
    b._tag_faces(faces, "rn_exp_canvas")

    # Hanging LED strip light tube clipped underneath the ridge pole!
    b.add_box((0.0, 0.0, h_peak - 0.10), (1.45, 0.08, 0.06), mat="rn_exp_olive", bucket="fine")
    b.add_box((0.0, 0.0, h_peak - 0.14), (1.32, 0.05, 0.025), mat="rn_exp_led_white", bucket="raw")

    # Modern folding expedition archaeological worktable underneath (centered at Y = +0.25)
    tx, ty, tz = 0.0, 0.25, 0.80
    b.add_box((tx, ty, tz), (2.15, 0.92, 0.045), mat="rn_exp_steel", bucket="metal_trim")
    for sx in (-0.94, +0.94):
        for sy in (-0.36, +0.36):
            b.add_cyl((tx + sx, ty + sy, 0.0), (tx + sx, ty + sy, tz - 0.02), 0.018, 0.018, mat="rn_exp_cable", bucket="fine", segs=8)
    # Rolled site map, open field laptop/holo-scanner display, & artifact core samples on table!
    b.add_box((tx - 0.45, ty + 0.05, tz + 0.028), (0.78, 0.56, 0.008), mat="rn_exp_map", bucket="fine", rot=(0, 0, 0.08))
    b.add_box((tx + 0.48, ty + 0.06, tz + 0.04), (0.44, 0.32, 0.03), mat="rn_exp_olive", bucket="fine", rot=(0, 0, -0.18))
    b.add_box((tx + 0.52, ty + 0.20, tz + 0.19), (0.44, 0.025, 0.30), mat="rn_exp_olive", bucket="fine", rot=(0.24, 0, -0.18))
    b.add_box((tx + 0.51, ty + 0.185, tz + 0.19), (0.39, 0.012, 0.25), mat="rn_exp_cable", bucket="fine", rot=(0.24, 0, -0.18))
    for kz in (-0.06, 0.0, +0.06):
        b.add_box((tx + 0.505, ty + 0.178, tz + 0.19 + kz), (0.30 if kz != 0 else 0.22, 0.008, 0.022), mat="rn_glyph_cyan", bucket="raw", rot=(0.24, 0, -0.18))
    # Rugged orange specimen box under table
    b.add_box((-0.55, 0.25, 0.22), (0.68, 0.46, 0.44), mat="rn_exp_orange", bucket="metal_trim")
    b.add_box((+0.45, 0.20, 0.18), (0.58, 0.42, 0.36), mat="rn_exp_olive", bucket="metal_trim")

    b.add_collider_box((0.0, 0.25, 0.42), (2.20, 0.96, 0.84))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")


def _build_expedition_scanner_tripod(b: RuinsBuilder) -> None:
    """Modern human archaeological laser-LIDAR survey scanner tripod & rugged battery case."""
    hub_z = 1.24
    # 3 telescoping tripod legs with orange clamping collars & black rubber feet
    for i in range(3):
        ang = (2.0 * math.pi * i) / 3.0 + math.pi / 6.0
        ca, sa = math.cos(ang), math.sin(ang)
        p_foot = (ca * 0.54, sa * 0.54, 0.02)
        p_mid = (ca * 0.32, sa * 0.32, 0.62)
        p_top = (ca * 0.10, sa * 0.10, hub_z)
        b.add_cyl(p_foot, p_mid, 0.016, 0.018, mat="rn_exp_steel", bucket="fine", segs=8)
        b.add_cyl(p_mid, p_top, 0.024, 0.024, mat="rn_exp_orange", bucket="metal_trim", segs=8)
        b.add_cyl((ca * 0.54, sa * 0.54, 0.0), p_foot, 0.032, 0.022, mat="rn_exp_cable", bucket="fine", segs=8)
        # Mid-height tripod spreader strut
        b.add_cyl((0.0, 0.0, 0.58), p_mid, 0.010, 0.010, mat="rn_exp_steel", bucket="fine", segs=6)

    # Center leveling column & rotating LIDAR optical yoke
    b.add_cyl((0, 0, 0.54), (0, 0, 1.42), 0.038, 0.036, mat="rn_exp_cable", bucket="metal_trim", segs=12)
    b.add_cyl((0, 0, hub_z - 0.05), (0, 0, hub_z + 0.07), 0.105, 0.095, mat="rn_exp_olive", bucket="metal_trim", segs=12)
    # Yoke arms
    b.add_box((0.0, 0.0, 1.44), (0.28, 0.14, 0.055), mat="rn_exp_olive", bucket="metal_trim")
    for sx in (-0.125, +0.125):
        b.add_box((sx, 0.0, 1.62), (0.045, 0.12, 0.34), mat="rn_exp_orange", bucket="metal_trim")
    # Precision rotating LIDAR turret housing (aimed toward +Y!)
    b.add_box((0.0, 0.0, 1.66), (0.18, 0.24, 0.26), mat="rn_exp_olive", bucket="metal_trim")
    b.add_cyl((0.0, 0.08, 1.68), (0.0, 0.19, 1.68), 0.068, 0.064, mat="rn_exp_cable", bucket="metal_trim", segs=16)
    b.add_cyl((0.0, 0.185, 1.68), (0.0, 0.20, 1.68), 0.052, 0.052, mat="rn_exp_glass", bucket="raw", segs=16)
    # Red LIDAR laser emitter diode + structured telemetry screen with dark grid HUD bars on rear (-Y)
    b.add_cyl((0.0, 0.12, 1.58), (0.0, 0.17, 1.58), 0.022, 0.022, mat="rn_exp_laser_red", bucket="raw", segs=10)
    b.add_box((0.0, -0.124, 1.66), (0.13, 0.014, 0.11), mat="rn_exp_cable", bucket="fine")
    for kz in (-0.03, 0.0, +0.03):
        b.add_box((0.0, -0.132, 1.66 + kz), (0.095 if kz != 0 else 0.065, 0.008, 0.012), mat="rn_glyph_cyan", bucket="raw")
    # Top GPS/RTK survey dome antenna
    b.add_cyl((0.0, 0.0, 1.79), (0.0, 0.0, 1.88), 0.016, 0.016, mat="rn_exp_steel", bucket="fine", segs=8)
    b.add_cyl((0.0, 0.0, 1.88), (0.0, 0.0, 1.94), 0.068, 0.052, mat="rn_exp_orange", bucket="fine", segs=14)

    # Rugged battery pack on ground beside tripod + coiled power cable up to scanner!
    b.add_box((0.28, -0.22, 0.13), (0.38, 0.26, 0.26), mat="rn_exp_orange", bucket="metal_trim", rot=(0, 0, 0.42))
    b.add_box((0.28, -0.22, 0.27), (0.34, 0.22, 0.03), mat="rn_exp_cable", bucket="fine", rot=(0, 0, 0.42))
    cable_pts = [
        Vector((0.22, -0.16, 0.24)), Vector((0.12, -0.14, 0.48)),
        Vector((0.04, -0.08, 0.92)), Vector((0.02, -0.06, 1.44)),
    ]
    b.add_tube_path(cable_pts, radius=0.012, mat="rn_exp_cable", bucket="cable", radial_segs=6)

    b.add_collider_box((0.0, 0.0, 0.96), (1.05, 1.05, 1.92))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")


def _build_expedition_floodlight(b: RuinsBuilder) -> None:
    """Modern portable twin-head LED archaeological work-lamp tripod casting crisp white
    light onto ancient dark stone.
    """
    # Rugged portable field generator/battery base + 3 telescoping stabilizer legs
    b.add_box((0.0, 0.0, 0.16), (0.48, 0.36, 0.32), mat="rn_exp_olive", bucket="metal_trim")
    b.add_box((0.0, 0.0, 0.33), (0.44, 0.32, 0.03), mat="rn_exp_orange", bucket="fine")
    for i in range(3):
        ang = (2.0 * math.pi * i) / 3.0 + math.pi / 3.0
        ca, sa = math.cos(ang), math.sin(ang)
        b.add_cyl((ca * 0.56, sa * 0.56, 0.02), (ca * 0.08, sa * 0.08, 0.72), 0.018, 0.020, mat="rn_exp_steel", bucket="fine", segs=8)
        b.add_box((ca * 0.56, sa * 0.56, 0.015), (0.09, 0.09, 0.03), mat="rn_exp_cable", bucket="fine")

    # Telescoping vertical aluminum mast (Z = 0.32..2.18)
    b.add_cyl((0, 0, 0.32), (0, 0, 1.28), 0.034, 0.034, mat="rn_exp_orange", bucket="metal_trim", segs=12)
    b.add_cyl((0, 0, 1.26), (0, 0, 2.16), 0.024, 0.024, mat="rn_exp_steel", bucket="metal_trim", segs=10)
    # Crossbar T-mount at Z = 2.16
    b.add_cyl((-0.42, 0.0, 2.16), (+0.42, 0.0, 2.16), 0.020, 0.020, mat="rn_exp_cable", bucket="metal_trim", segs=8)

    # Twin swivel high-output LED floodlight housings aimed toward +Y and slightly downward!
    for sx in (-0.30, +0.30):
        b.add_box((sx, 0.04, 2.28), (0.34, 0.14, 0.24), mat="rn_exp_orange", bucket="metal_trim", rot=(-0.18, 0.0, sx * -0.18))
        # Protective black bezel & cooling fins on back
        b.add_box((sx, 0.10, 2.27), (0.30, 0.04, 0.20), mat="rn_exp_cable", bucket="fine", rot=(-0.18, 0.0, sx * -0.18))
        # Bright crisp white LED diffuser panel facing +Y!
        b.add_box((sx, 0.115, 2.268), (0.26, 0.018, 0.16), mat="rn_exp_led_white", bucket="raw", rot=(-0.18, 0.0, sx * -0.18))

    # Helical coiled power cord spiraling cleanly up the mast!
    coil_pts = []
    for k in range(32):
        t = k / 31.0
        a = t * 5.0 * 2.0 * math.pi
        z = 0.34 + t * 1.78
        coil_pts.append(Vector((math.cos(a) * 0.055, math.sin(a) * 0.055, z)))
    b.add_tube_path(coil_pts, radius=0.009, mat="rn_exp_cable", bucket="cable", radial_segs=5)

    b.add_collider_box((0.0, 0.0, 1.20), (1.00, 1.00, 2.40))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")


def _build_expedition_crate_gear(b: RuinsBuilder) -> None:
    """Cluster of modern archaeological survey pelican cases, transparent core-sample tubes
    with rock cores inside, rolled site maps & field scanner tablet.
    """
    # Large bottom olive Pelican case
    b.add_box((-0.24, 0.04, 0.22), (0.96, 0.64, 0.44), mat="rn_exp_olive", bucket="metal_trim", rot=(0, 0, 0.08))
    for rx in (-0.34, 0.0, +0.34):
        b.add_box((-0.24 + rx, 0.04, 0.22), (0.07, 0.67, 0.46), mat="rn_exp_cable", bucket="fine", rot=(0, 0, 0.08))
    # Stacked high-vis orange Pelican hardcase slightly angled atop
    b.add_box((-0.22, 0.06, 0.58), (0.76, 0.50, 0.28), mat="rn_exp_orange", bucket="metal_trim", rot=(0, 0, -0.14))
    for rx in (-0.22, +0.22):
        b.add_box((-0.22 + rx, -0.20, 0.62), (0.06, 0.04, 0.09), mat="rn_exp_cable", bucket="fine", rot=(0, 0, -0.14))
    # Rugged field tablet resting on top of orange Pelican case (dark screen w/ structured scan bars!)
    b.add_box((-0.26, 0.04, 0.74), (0.30, 0.22, 0.025), mat="rn_exp_cable", bucket="fine", rot=(0, 0, 0.32))
    for ky in (-0.045, 0.0, +0.045):
        b.add_box((-0.26, 0.04 + ky, 0.755), (0.19 if ky != 0 else 0.14, 0.016, 0.006), mat="rn_glyph_cyan", bucket="raw", rot=(0, 0, 0.32))

    # Side aluminum rack holding 4 transparent geological core-sample tubes with rock samples inside!
    rx0, ry0 = 0.54, -0.05
    b.add_box((rx0, ry0, 0.04), (0.48, 0.46, 0.08), mat="rn_exp_steel", bucket="metal_trim")
    b.add_box((rx0, ry0, 0.66), (0.48, 0.46, 0.04), mat="rn_exp_steel", bucket="metal_trim")
    for sx in (-0.21, +0.21):
        for sy in (-0.20, +0.20):
            b.add_cyl((rx0 + sx, ry0 + sy, 0.06), (rx0 + sx, ry0 + sy, 0.68), 0.014, 0.014, mat="rn_exp_steel", bucket="fine", segs=8)
    for ix, ox in enumerate((-0.11, +0.11)):
        for iy, oy in enumerate((-0.10, +0.10)):
            tx, ty = rx0 + ox, ry0 + oy
            # Glass tube cylinder + orange caps + internal rock core!
            b.add_cyl((tx, ty, 0.08), (tx, ty, 0.78), 0.046, 0.046, mat="rn_exp_glass", bucket="raw", segs=12)
            b.add_cyl((tx, ty, 0.76), (tx, ty, 0.82), 0.052, 0.052, mat="rn_exp_orange", bucket="fine", segs=12)
            b.add_cyl((tx, ty, 0.10), (tx, ty, 0.58 + ix * 0.08), 0.032, 0.030, mat="rn_stone_carved" if (ix + iy) % 2 == 0 else "rn_obsidian", bucket="stone_cut", segs=10)

    # Rolled topographic maps in waterproof tube leaning beside crates
    b.add_cyl((0.18, -0.44, 0.06), (0.86, -0.48, 0.14), 0.058, 0.058, mat="rn_exp_cable", bucket="fine", segs=12)
    b.add_cyl((0.20, -0.44, 0.065), (0.94, -0.49, 0.15), 0.042, 0.042, mat="rn_exp_map", bucket="fine", segs=12)

    b.add_collider_box((0.12, -0.05, 0.42), (1.75, 1.20, 0.84))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")


# ===========================================================================
# REGISTRY OF ALL 28 HIGH-POLY TIER-1 ANCIENT RUINS COMPONENTS
# ===========================================================================
RUINS_COMPONENTS: dict[str, dict[str, Any]] = {
    # Category 1: Monumental Exterior Megaliths & Portals (8 parts)
    "rn_monolith_portal_8m": {
        "category": "1_monumental_exterior",
        "builder": _build_monolith_portal_8m,
        "interior": False,
        "desc": "Towering 8m battered trapezoidal cyclopean sanctuary gate w/ stepped obsidian/bronze portal (2.6m x 3.25m clear) & -4m skirt",
        "navigable_portal": {"width": 2.60, "height": 3.25},
    },
    "rn_wall_cyclopean_4m": {
        "category": "1_monumental_exterior",
        "builder": _build_wall_cyclopean_4m,
        "interior": False,
        "desc": "Sculpted eroded massive cyclopean stone wall w/ carved bronze/obsidian geometric frieze & -4m skirt",
    },
    "rn_wall_breached_4m": {
        "category": "1_monumental_exterior",
        "builder": _build_wall_breached_4m,
        "interior": False,
        "desc": "Partially collapsed jagged ruined wall w/ tumbled masonry gap & exposed Precursor bronze core frame",
    },
    "rn_arch_rib_broken_8m": {
        "category": "1_monumental_exterior",
        "builder": _build_arch_rib_broken_8m,
        "interior": False,
        "desc": "Dramatic fractured 8m flying arch rib broken asymmetrically at apex w/ sheared bronze conduit rods",
    },
    "rn_obelisk_spire_tall": {
        "category": "1_monumental_exterior",
        "builder": _build_obelisk_spire_tall,
        "interior": False,
        "desc": "Weathered 14m tapering alien obelisk w/ inlaid glowing vertical glyph channels & split crystal crown",
    },
    "rn_colonnade_pillar_4m": {
        "category": "1_monumental_exterior",
        "builder": _build_colonnade_pillar_4m,
        "interior": False,
        "desc": "Massive fluted megalithic column w/ bronze drum collars, flaring obsidian capital & -4m skirt",
    },
    "rn_causeway_stair_8m": {
        "category": "1_monumental_exterior",
        "builder": _build_causeway_stair_8m,
        "interior": False,
        "desc": "Monumental 8m wide weathered ceremonial stone stair w/ stepped balustrades & lantern plinths",
    },
    "rn_plinth_terrace_8m": {
        "category": "1_monumental_exterior",
        "builder": _build_plinth_terrace_8m,
        "interior": False,
        "desc": "Stepped 8m cyclopean foundation terrace w/ inlaid bronze drainage channels & -4m burial skirt",
    },

    # Category 2: Navigable Modular Vault & Temple Interiors (10 parts)
    "rn_int_corridor_wall_4m": {
        "category": "2_vault_interiors",
        "builder": _build_int_corridor_wall_4m,
        "interior": True,
        "desc": "Carved interior sanctuary wall (0.36m thick -> 3.64m clear corridors!) w/ trapezoidal bronze glyph niches",
    },
    "rn_int_doorway_trap_4m": {
        "category": "2_vault_interiors",
        "builder": _build_int_doorway_trap_4m,
        "interior": True,
        "desc": "Iconic stepped trapezoidal interior stone & obsidian threshold portal (2.40m x 3.05m clear)",
        "navigable_portal": {"width": 2.40, "height": 3.05},
    },
    "rn_int_vault_ceiling_4m": {
        "category": "2_vault_interiors",
        "builder": _build_int_vault_ceiling_4m,
        "interior": True,
        "desc": "Corbelled megalithic stone vaulted ceiling w/ geometric bronze ribs & glowing cove keystone",
    },
    "rn_int_vault_breach_4m": {
        "category": "2_vault_interiors",
        "builder": _build_int_vault_breach_4m,
        "interior": True,
        "desc": "Partially collapsed vaulted ceiling w/ jagged sky breach, sheared bronze ribs & dangling roots",
    },
    "rn_int_floor_glyph_4m": {
        "category": "2_vault_interiors",
        "builder": _build_int_floor_glyph_4m,
        "interior": True,
        "desc": "Worn carved flagstone walkable floor inlaid w/ radial bronze & glowing Precursor energy channels",
    },
    "rn_int_sunken_stair_4m": {
        "category": "2_vault_interiors",
        "builder": _build_int_sunken_stair_4m,
        "interior": True,
        "desc": "Steep carved stone subterranean stair descending 3.6m over 4.0m w/ recessed amber lamp alcoves",
    },
    "rn_int_sanctum_rib_8m": {
        "category": "2_vault_interiors",
        "builder": _build_int_sanctum_rib_8m,
        "interior": True,
        "desc": "Sweeping 8m wide x 7.2m tall double-height angled megalithic sanctum arch rib w/ glowing veins",
    },
    "rn_int_artifact_dais": {
        "category": "2_vault_interiors",
        "builder": _build_int_artifact_dais,
        "interior": True,
        "desc": "Hero Relic Vault centerpiece: stepped obsidian dais, 3 concentric floating astrolabe rings & star-core",
    },
    "rn_int_sarcophagus_plinth": {
        "category": "2_vault_interiors",
        "builder": _build_int_sarcophagus_plinth,
        "interior": True,
        "desc": "Carved stone relic pedestal & sealed obsidian stasis vault casket w/ bronze clamps & glowing seals",
    },
    "rn_int_braziers_pylon": {
        "category": "2_vault_interiors",
        "builder": _build_int_braziers_pylon,
        "interior": True,
        "desc": "Sculpted tripod stone-and-bronze sanctuary light pylon w/ levitating luminous crystal emitter",
    },

    # Category 3: Ruined Rubble, Overgrowth & Expedition Storytelling Props (10 parts)
    "rn_fallen_pillar_chunk": {
        "category": "3_rubble_expedition",
        "builder": _build_fallen_pillar_chunk,
        "interior": False,
        "desc": "Fractured toppled fluted megalithic column drum half-buried in sculpted sand/rubble drift",
    },
    "rn_rubble_mound_4m": {
        "category": "3_rubble_expedition",
        "builder": _build_rubble_mound_4m,
        "interior": False,
        "desc": "Sculpted mound of tumbled weathered carved stones, fractured frieze slabs & broken bronze bars",
    },
    "rn_relic_relay_node": {
        "category": "3_rubble_expedition",
        "builder": _build_relic_relay_node,
        "interior": True,
        "desc": "Waist-high faceted obsidian & bronze Precursor interface pedestal w/ levitating crystal prism",
    },
    "rn_carved_stele_slab": {
        "category": "3_rubble_expedition",
        "builder": _build_carved_stele_slab,
        "interior": False,
        "desc": "Tall weathered freestanding inscribed stone tablet w/ geometric reliefs & forged bronze clamps",
    },
    "rn_broken_ring_arch": {
        "category": "3_rubble_expedition",
        "builder": _build_broken_ring_arch,
        "interior": False,
        "desc": "Half-buried giant curved obsidian/bronze/stone Precursor ring fragment erupting from terrain",
    },
    "rn_stone_basin_channel": {
        "category": "3_rubble_expedition",
        "builder": _build_stone_basin_channel,
        "interior": True,
        "desc": "Recessed carved ritual/coolant basin w/ sunken aged bronze geometric grate & glowing trough",
    },
    "rn_expedition_tent_frame": {
        "category": "3_rubble_expedition",
        "builder": _build_expedition_tent_frame,
        "interior": False,
        "desc": "Modern human archaeological survey canopy w/ sculpted sagging tarp, folding table & scan tablet",
    },
    "rn_expedition_scanner_tripod": {
        "category": "3_rubble_expedition",
        "builder": _build_expedition_scanner_tripod,
        "interior": False,
        "desc": "Human archaeological laser-LIDAR survey tripod, optical turret, coiled cable & field battery pack",
    },
    "rn_expedition_floodlight": {
        "category": "3_rubble_expedition",
        "builder": _build_expedition_floodlight,
        "interior": False,
        "desc": "Modern portable twin-head LED archaeological work-lamp tripod & field generator base",
    },
    "rn_expedition_crate_gear": {
        "category": "3_rubble_expedition",
        "builder": _build_expedition_crate_gear,
        "interior": False,
        "desc": "Modern survey pelican hardcases, transparent geological core-sample tube rack & rolled site maps",
    },
}


def build_component(
    name: str,
    biome: str = "kharis",
    interior: bool | None = None,
) -> tuple[bpy.types.Object, bpy.types.Object | None, dict[str, Any]]:
    """Builds a single Tier-1 ancient ruins component and returns (visual_obj, col_obj, metadata)."""
    spec = RUINS_COMPONENTS[name]
    use_int = spec["interior"] if interior is None else interior
    b = RuinsBuilder(name)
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
        "culture": "ancient_ruins",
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
        "glb": f"{name}.glb",
        "collision_glb": f"{name}_c.glb" if col_obj is not None else None,
    }
    return obj, col_obj, meta


def export_all_components(out_dir: str = RUINS_OUT_DIR, biome: str = "kharis") -> dict[str, Any]:
    """Builds and exports all 28 visual GLBs, collision GLBs, and `ruins_components.json`."""
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    manifest: dict[str, Any] = {
        "kit": "ancient_ruins",
        "grid_m": GRID_M,
        "grid_h": GRID_H,
        "biome_default": biome,
        "count": len(RUINS_COMPONENTS),
        "components": {},
    }
    total_tris = 0

    for idx, name in enumerate(RUINS_COMPONENTS.keys(), 1):
        clear_scene()
        obj, col_obj, meta = build_component(name, biome=biome)
        export_glb(obj, os.path.join(out_dir, f"{name}.glb"))
        if col_obj is not None:
            export_glb(col_obj, os.path.join(out_dir, f"{name}_c.glb"))
        manifest["components"][name] = meta
        total_tris += meta["tris"]
        print(f"  [{idx:02d}/{len(RUINS_COMPONENTS)}] {name:30s} | {meta['tris']:6d} tris | size={meta['size']}", flush=True)

    manifest["total_tris"] = total_tris
    manifest["elapsed_s"] = round(time.time() - t0, 2)
    json_path = os.path.join(out_dir, "ruins_components.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[ruins_components] Exported {len(RUINS_COMPONENTS)} parts ({total_tris:,} tris) -> {out_dir}", flush=True)
    return manifest


if __name__ == "__main__":
    export_all_components()
