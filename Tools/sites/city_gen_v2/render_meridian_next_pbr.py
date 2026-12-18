#!/usr/bin/env python3
"""4-Panel 48-Sample Full-PBR Beauty Showcase Renderer for Port Meridian Next (`render_meridian_next_pbr.py`).

Supports BOTH:
  - `--lighting daylight` -> Golden-Afternoon Mediterranean coastal metropolis (`meridian_next_v6_daylight_pbr.jpg`)
  - `--lighting dusk`     -> Twilight Blue-Indigo Neon Metropolis (`meridian_next_v6_dusk_pbr.jpg`)

V6 Upgrades:
  1. Honed architectural warm-slate / travertine TILE-GRID sidewalks & plazas (Brick + Noise micro-bump, ZERO flat stark white!)
  2. Full weathered PBR binding for raw unbaked alley prop slots (`mku_*` gunmetal, brushed steel, rusted iron, brass valves,
     oxidized copper, canvas tarps, reclaimed wood, glowing neon signs — ZERO white-plastic props!)
  3. Twilight Dusk Mode: deep blue-indigo horizon sky, glowing multi-floor skyscraper window grids, glowing cyan magrail
     guideways & station canopies, warm 3000K practical streetlamp & alley neon lights shimmering across Crescent Bay!

ALWAYS run on Machine #2 (NEVER local Mac Blender!):
    /opt/blender/blender --background --python Tools/sites/city_gen_v2/render_meridian_next_pbr.py -- \
      --version-tag v6 --lighting daylight --samples 48 \
      --next-glb-dir /mnt/ue58/meridian_next_iter/kit_out \
      --out-dir /mnt/ue58/meridian_next_iter/renders
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import bpy
from mathutils import Euler, Vector

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

PLACES_DIR = REPO_ROOT / "Content" / "Places"
GEN_DIR = REPO_ROOT / "SourceAssets" / "generated"
NEXT_SITE_PATH = PLACES_DIR / "meridian_next_v2.json"
NEXT_GEOM_PATH = REPO_ROOT / "Content" / "Data" / "World" / "meridian_next_geometry.json"


@dataclass(frozen=True)
class BeautyShot:
    shot_id: str
    title: str
    color_rgb: tuple[int, int, int]
    eye: tuple[float, float, float]
    target: tuple[float, float, float]
    lens_mm: float = 28.0
    bubble_radius_m: float = 420.0
    bubble_center: tuple[float, float] | None = None
    skip_small_props: bool = False
    sun_az: float = 228.0
    sun_el: float = 22.0
    add_practical_lights: bool = False


def _clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _make_proc_pbr_mat(
    name: str,
    col_a: tuple[float, float, float],
    col_b: tuple[float, float, float],
    *,
    scale: float = 0.28,
    detail: float = 6.0,
    rough_lo: float = 0.48,
    rough_hi: float = 0.78,
    metallic: float = 0.0,
    bump_strength: float = 0.18,
    bump_dist: float = 0.03,
    coat_weight: float = 0.0,
    emit_rgb: tuple[float, float, float] | None = None,
    emit_strength: float = 0.0,
) -> Any:
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    if coat_weight > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
        bsdf.inputs["Coat Roughness"].default_value = 0.12
    if emit_rgb is not None and emit_strength > 0.0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs["A"].default_value = (*col_a, 1.0)
    mix_col.inputs["B"].default_value = (*col_b, 1.0)
    nt.links.new(noise.outputs["Fac"], mix_col.inputs["Factor"])
    nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = rough_lo
    mr.inputs["To Max"].default_value = rough_hi
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    if bump_strength > 0.001:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = bump_dist
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_tile_grid_mat(
    name: str,
    tile_a: tuple[float, float, float],
    tile_b: tuple[float, float, float],
    mortar: tuple[float, float, float],
    *,
    tile_scale: float = 0.55,
    mortar_size: float = 0.022,
    rough_lo: float = 0.44,
    rough_hi: float = 0.72,
    bump_strength: float = 0.24,
    coat_weight: float = 0.0,
) -> Any:
    """Architectural honed tile-grid stone paver shader (Brick grid + Noise weathering — zero flat white slabs!)."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    if coat_weight > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
        bsdf.inputs["Coat Roughness"].default_value = 0.14

    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.inputs["Scale"].default_value = tile_scale
    brick.inputs["Mortar Size"].default_value = mortar_size
    brick.inputs["Mortar Smooth"].default_value = 0.15
    brick.inputs["Brick Width"].default_value = 0.55
    brick.inputs["Row Height"].default_value = 0.45
    brick.inputs["Color1"].default_value = (*tile_a, 1.0)
    brick.inputs["Color2"].default_value = (*tile_b, 1.0)
    brick.inputs["Mortar"].default_value = (*mortar, 1.0)
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.22
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    # Subtle macro weathering darkening over tile grid
    darken = nt.nodes.new("ShaderNodeMix")
    darken.data_type = "RGBA"
    darken.blend_type = "MULTIPLY"
    darken.inputs["Factor"].default_value = 0.22
    nt.links.new(brick.outputs["Color"], darken.inputs["A"])
    nt.links.new(noise.outputs["Color"], darken.inputs["B"])
    nt.links.new(darken.outputs["Result"], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = rough_lo
    mr.inputs["To Max"].default_value = rough_hi
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    # Crisp recessed mortar joint bump
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.025
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_dusk_window_mat(name: str, *, warm_bias: bool = True) -> Any:
    """Procedural multi-floor glowing skyscraper curtain-wall window grid for Dusk/Twilight mode!"""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.04, 0.07, 0.12, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.45
    bsdf.inputs["Roughness"].default_value = 0.08

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Brick grid along Object coords gives horizontal floors + vertical window bays!
    # Map (X+Y, Z) so every building face shows crisp lit window bands!
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    add_xy = nt.nodes.new("ShaderNodeMath")
    add_xy.operation = "ADD"
    nt.links.new(sep.outputs["X"], add_xy.inputs[0])
    nt.links.new(sep.outputs["Y"], add_xy.inputs[1])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(add_xy.outputs["Value"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 0.34
    brick.inputs["Mortar Size"].default_value = 0.12
    brick.inputs["Mortar Smooth"].default_value = 0.02
    brick.inputs["Brick Width"].default_value = 0.85
    brick.inputs["Row Height"].default_value = 0.95
    if warm_bias:
        brick.inputs["Color1"].default_value = (1.0, 0.72, 0.34, 1.0)
        brick.inputs["Color2"].default_value = (0.02, 0.04, 0.08, 1.0)
    else:
        brick.inputs["Color1"].default_value = (0.45, 0.88, 1.0, 1.0)
        brick.inputs["Color2"].default_value = (0.02, 0.05, 0.09, 1.0)
    brick.inputs["Mortar"].default_value = (0.01, 0.015, 0.025, 1.0)
    nt.links.new(comb.outputs["Vector"], brick.inputs["Vector"])

    # Modulate lit bays with low-frequency noise so ~55% of floors glow organically instead of uniform stripes!
    n_mask = nt.nodes.new("ShaderNodeTexNoise")
    n_mask.inputs["Scale"].default_value = 0.09
    n_mask.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], n_mask.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = (0.08, 0.08, 0.08, 1.0)
    ramp.color_ramp.elements[1].position = 0.62
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(n_mask.outputs["Fac"], ramp.inputs["Fac"])

    mult = nt.nodes.new("ShaderNodeMix")
    mult.data_type = "RGBA"
    mult.blend_type = "MULTIPLY"
    mult.inputs["Factor"].default_value = 1.0
    nt.links.new(brick.outputs["Color"], mult.inputs["A"])
    nt.links.new(ramp.outputs["Color"], mult.inputs["B"])

    if "Emission Color" in bsdf.inputs:
        nt.links.new(mult.outputs["Result"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 5.5

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_ocean_water_mat(*, dusk: bool = False) -> Any:
    name = "MN_PBR_CrescentBayWater_Dusk" if dusk else "MN_PBR_CrescentBayWater"
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.012, 0.032, 0.068, 1.0) if dusk else (0.025, 0.085, 0.145, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.055 if dusk else 0.075
    bsdf.inputs["IOR"].default_value = 1.333
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.78 if dusk else 0.65

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 0.09
    n1.inputs["Detail"].default_value = 6.0
    n1.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.065 if dusk else 0.09
    bump.inputs["Distance"].default_value = 0.05
    nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_pbr_chunk_palette(*, dusk: bool = False) -> dict[str, Any]:
    # At dusk, give wet-sheen coat to basalt roads, alleys & tile sidewalks so neon/streetlamps reflect richly!
    wet_coat = 0.48 if dusk else 0.08
    return {
        "mn_street_road": _make_proc_pbr_mat(
            "MN_PBR_BasaltRoad", (0.055, 0.062, 0.074), (0.105, 0.112, 0.128),
            scale=0.38, rough_lo=0.34 if dusk else 0.54, rough_hi=0.64 if dusk else 0.80,
            bump_strength=0.18, coat_weight=wet_coat,
        ),
        "mn_street_inter": _make_tile_grid_mat(
            "MN_PBR_InterStone", (0.085, 0.095, 0.110), (0.125, 0.136, 0.152), (0.04, 0.045, 0.052),
            tile_scale=0.45, rough_lo=0.38 if dusk else 0.52, rough_hi=0.66 if dusk else 0.76,
            coat_weight=wet_coat,
        ),
        # V6: Rich Honed Warm-Slate / Travertine Architectural Tile-Grid Sidewalks (ZERO stark flat white!)
        "mn_sidewalk_curb": _make_tile_grid_mat(
            "MN_PBR_SidewalkTileGrid", (0.29, 0.28, 0.26), (0.38, 0.36, 0.32), (0.12, 0.12, 0.13),
            tile_scale=0.65, mortar_size=0.025, rough_lo=0.46 if dusk else 0.58, rough_hi=0.74 if dusk else 0.82,
            bump_strength=0.28, coat_weight=0.28 if dusk else 0.0,
        ),
        "mn_alley_pave": _make_tile_grid_mat(
            "MN_PBR_AlleyCobble", (0.18, 0.14, 0.11), (0.28, 0.21, 0.16), (0.06, 0.05, 0.05),
            tile_scale=1.35, mortar_size=0.032, rough_lo=0.26 if dusk else 0.48, rough_hi=0.58 if dusk else 0.76,
            bump_strength=0.34, coat_weight=0.55 if dusk else 0.12,
        ),
        "mn_alley_courtyard": _make_tile_grid_mat(
            "MN_PBR_CourtyardTravertine", (0.36, 0.32, 0.26), (0.46, 0.41, 0.34), (0.15, 0.14, 0.12),
            tile_scale=0.70, mortar_size=0.024, rough_lo=0.48, rough_hi=0.74, bump_strength=0.22,
        ),
        "mn_plaza_terrace": _make_tile_grid_mat(
            "MN_PBR_PlazaStone", (0.24, 0.25, 0.27), (0.33, 0.33, 0.35), (0.11, 0.12, 0.13),
            tile_scale=0.42, mortar_size=0.020, rough_lo=0.50, rough_hi=0.78, bump_strength=0.22,
        ),
        "mn_retaining_wall": _make_proc_pbr_mat(
            "MN_PBR_BoardConcrete", (0.15, 0.16, 0.17), (0.24, 0.25, 0.27),
            scale=0.32, rough_lo=0.68, rough_hi=0.88, bump_strength=0.24,
        ),
        "mn_park_turf": _make_proc_pbr_mat(
            "MN_PBR_ParkTurf", (0.07, 0.20, 0.06), (0.15, 0.32, 0.10),
            scale=0.85, detail=8.0, rough_lo=0.78, rough_hi=0.95, bump_strength=0.32,
        ),
        "mn_stair_stone": _make_tile_grid_mat(
            "MN_PBR_TravertineStair", (0.42, 0.39, 0.34), (0.52, 0.48, 0.42), (0.18, 0.17, 0.15),
            tile_scale=0.80, mortar_size=0.020, rough_lo=0.52, rough_hi=0.76, bump_strength=0.20,
        ),
        "mn_rail_deck": _make_proc_pbr_mat(
            "MN_PBR_ViaductSteel", (0.14, 0.19, 0.26) if dusk else (0.20, 0.26, 0.33),
            (0.24, 0.31, 0.39) if dusk else (0.34, 0.42, 0.50),
            scale=0.22, rough_lo=0.20 if dusk else 0.26, rough_hi=0.38 if dusk else 0.44,
            metallic=0.78 if dusk else 0.72, bump_strength=0.08, coat_weight=0.40 if dusk else 0.30,
        ),
        "mn_road_marking": _make_proc_pbr_mat(
            "MN_PBR_RoadMarking", (0.64, 0.62, 0.58), (0.76, 0.74, 0.69),
            scale=0.60, rough_lo=0.56, rough_hi=0.76, bump_strength=0.08,
        ),
        "mn_drain_grate": _make_proc_pbr_mat(
            "MN_PBR_DrainGrate", (0.07, 0.08, 0.10), (0.14, 0.16, 0.19),
            scale=1.80, rough_lo=0.26 if dusk else 0.32, rough_hi=0.48, metallic=0.85, bump_strength=0.32,
        ),
        "mn_interchange_link": _make_proc_pbr_mat(
            "MN_PBR_InterchangeCanopy", (0.10, 0.38, 0.46), (0.18, 0.54, 0.62),
            scale=0.30, rough_lo=0.16, rough_hi=0.30, metallic=0.58, bump_strength=0.06, coat_weight=0.60,
            emit_rgb=(0.12, 0.78, 0.92), emit_strength=2.2 if dusk else 0.16,
        ),
        "terrain": _make_proc_pbr_mat(
            "MN_PBR_ArdenCoastLand", (0.10, 0.16, 0.09) if dusk else (0.14, 0.21, 0.11),
            (0.18, 0.24, 0.14) if dusk else (0.24, 0.30, 0.17),
            scale=0.04, rough_lo=0.82, rough_hi=0.96, bump_strength=0.22,
        ),
        "water": _make_ocean_water_mat(dusk=dusk),
    }


def _build_prop_slot_palette(*, dusk: bool = False) -> dict[str, Any]:
    """Calibrated procedural PBR shaders for raw unbaked prop slots (`mku_*`, `mk_*`) — ZERO stark white plastic!"""
    em_mult = 4.2 if dusk else 1.2
    return {
        "gunmetal": _make_proc_pbr_mat(
            "MNP_Gunmetal", (0.075, 0.085, 0.100), (0.145, 0.160, 0.180),
            scale=2.2, rough_lo=0.32, rough_hi=0.54, metallic=0.84, bump_strength=0.18,
        ),
        "steel_frame": _make_proc_pbr_mat(
            "MNP_SteelFrame", (0.18, 0.21, 0.24), (0.28, 0.31, 0.35),
            scale=1.8, rough_lo=0.36, rough_hi=0.58, metallic=0.76, bump_strength=0.16,
        ),
        "chrome": _make_proc_pbr_mat(
            "MNP_Chrome", (0.58, 0.62, 0.66), (0.74, 0.78, 0.82),
            scale=2.5, rough_lo=0.14, rough_hi=0.26, metallic=0.94, bump_strength=0.06,
        ),
        "rust": _make_proc_pbr_mat(
            "MNP_CorrugatedRust", (0.24, 0.10, 0.05), (0.38, 0.17, 0.08),
            scale=2.4, detail=8.0, rough_lo=0.56, rough_hi=0.84, metallic=0.45, bump_strength=0.32,
        ),
        "brass": _make_proc_pbr_mat(
            "MNP_AgedBrass", (0.48, 0.34, 0.13), (0.66, 0.48, 0.19),
            scale=2.0, rough_lo=0.26, rough_hi=0.46, metallic=0.88, bump_strength=0.14,
        ),
        "copper": _make_proc_pbr_mat(
            "MNP_OxidizedCopper", (0.14, 0.32, 0.27), (0.24, 0.44, 0.37),
            scale=2.2, rough_lo=0.46, rough_hi=0.72, metallic=0.58, bump_strength=0.22,
        ),
        "accent_red": _make_proc_pbr_mat(
            "MNP_AccentRed", (0.42, 0.07, 0.05), (0.58, 0.11, 0.07),
            scale=1.6, rough_lo=0.36, rough_hi=0.56, metallic=0.18, bump_strength=0.12,
        ),
        "hazard_yellow": _make_proc_pbr_mat(
            "MNP_HazardYellow", (0.64, 0.42, 0.05), (0.80, 0.56, 0.08),
            scale=1.6, rough_lo=0.38, rough_hi=0.58, metallic=0.12, bump_strength=0.12,
        ),
        "canvas": _make_proc_pbr_mat(
            "MNP_TarpCanvas", (0.38, 0.28, 0.17), (0.52, 0.39, 0.24),
            scale=4.0, rough_lo=0.78, rough_hi=0.94, bump_strength=0.28,
        ),
        "tarp_teal": _make_proc_pbr_mat(
            "MNP_TarpTeal", (0.07, 0.24, 0.28), (0.13, 0.34, 0.39),
            scale=4.0, rough_lo=0.76, rough_hi=0.92, bump_strength=0.26,
        ),
        "wood": _make_proc_pbr_mat(
            "MNP_ReclaimedWood", (0.20, 0.12, 0.06), (0.32, 0.20, 0.11),
            scale=3.2, rough_lo=0.68, rough_hi=0.88, bump_strength=0.26,
        ),
        "rubber": _make_proc_pbr_mat(
            "MNP_RubberOil", (0.025, 0.028, 0.032), (0.055, 0.060, 0.068),
            scale=2.0, rough_lo=0.22, rough_hi=0.45, bump_strength=0.14,
        ),
        "concrete": _make_proc_pbr_mat(
            "MNP_GrimyConcrete", (0.18, 0.18, 0.17), (0.28, 0.28, 0.27),
            scale=1.4, rough_lo=0.72, rough_hi=0.92, bump_strength=0.26,
        ),
        "crate_blue": _make_proc_pbr_mat(
            "MNP_CrateBlue", (0.08, 0.22, 0.44), (0.13, 0.30, 0.56),
            scale=2.0, rough_lo=0.40, rough_hi=0.58, bump_strength=0.10,
        ),
        "crate_orange": _make_proc_pbr_mat(
            "MNP_CrateOrange", (0.64, 0.24, 0.05), (0.78, 0.33, 0.08),
            scale=2.0, rough_lo=0.40, rough_hi=0.58, bump_strength=0.10,
        ),
        "neon_cyan": _make_proc_pbr_mat(
            "MNP_NeonCyan", (0.10, 0.90, 1.0), (0.18, 0.96, 1.0),
            rough_lo=0.15, rough_hi=0.25, emit_rgb=(0.12, 0.92, 1.0), emit_strength=3.6 * em_mult,
        ),
        "neon_amber": _make_proc_pbr_mat(
            "MNP_NeonAmber", (1.0, 0.62, 0.14), (1.0, 0.72, 0.24),
            rough_lo=0.15, rough_hi=0.25, emit_rgb=(1.0, 0.64, 0.16), emit_strength=3.8 * em_mult,
        ),
        "neon_magenta": _make_proc_pbr_mat(
            "MNP_NeonMagenta", (1.0, 0.12, 0.48), (1.0, 0.24, 0.58),
            rough_lo=0.15, rough_hi=0.25, emit_rgb=(1.0, 0.14, 0.48), emit_strength=4.2 * em_mult,
        ),
        "neon_warm": _make_proc_pbr_mat(
            "MNP_Warm3000K", (1.0, 0.78, 0.44), (1.0, 0.84, 0.56),
            rough_lo=0.18, rough_hi=0.28, emit_rgb=(1.0, 0.78, 0.42), emit_strength=4.0 * em_mult,
        ),
        "dusk_window_warm": _make_dusk_window_mat("MNP_DuskWinWarm", warm_bias=True),
        "dusk_window_cool": _make_dusk_window_mat("MNP_DuskWinCool", warm_bias=False),
    }


def _is_unbaked_white_placeholder(mat: Any) -> bool:
    if mat is None or not mat.use_nodes or mat.node_tree is None:
        return True
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return False
    bc = bsdf.inputs.get("Base Color")
    if bc is None or bc.is_linked:
        return False
    r, g, b = float(bc.default_value[0]), float(bc.default_value[1]), float(bc.default_value[2])
    # GLB default white/light-grey placeholder when no PBR texture or color was baked
    return abs(r - g) < 0.04 and abs(g - b) < 0.04 and r >= 0.70


def _make_weathered_industrial_multi_mat(
    name: str,
    col_main: tuple[float, float, float],
    col_rust: tuple[float, float, float],
    col_accent: tuple[float, float, float],
    *,
    metallic: float = 0.78,
    rough_lo: float = 0.28,
    rough_hi: float = 0.62,
    emit_rgb: tuple[float, float, float] | None = None,
    emit_strength: float = 0.0,
) -> Any:
    """V7 High-Frequency Micro-Grain Weathered Metal Shader (tight fine rust speckles + metallic specular
    variation — ZERO wavy camo stripes, ZERO white plastic!)."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.14
        bsdf.inputs["Coat Roughness"].default_value = 0.25

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Fine high-frequency micro-grain metal texture (3.5-4x tighter than V6 — realistic brushed/pitted industrial metal!)
    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 16.0
    n_micro.inputs["Detail"].default_value = 12.0
    n_micro.inputs["Roughness"].default_value = 0.74
    nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

    # Tight rust/patina mask so ~78% stays sleek dark gunmetal/steel and ~22% shows fine crevice/edge weathering
    n_patina = nt.nodes.new("ShaderNodeTexNoise")
    n_patina.inputs["Scale"].default_value = 6.5
    n_patina.inputs["Detail"].default_value = 8.0
    n_patina.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n_patina.inputs["Vector"])

    mr_pat = nt.nodes.new("ShaderNodeMapRange")
    mr_pat.clamp = True
    mr_pat.inputs["From Min"].default_value = 0.56
    mr_pat.inputs["From Max"].default_value = 0.78
    mr_pat.inputs["To Min"].default_value = 0.0
    mr_pat.inputs["To Max"].default_value = 0.45
    nt.links.new(n_patina.outputs["Fac"], mr_pat.inputs["Value"])

    # Subtle micro-grain base variation between col_main and col_accent
    mix_base = nt.nodes.new("ShaderNodeMix")
    mix_base.data_type = "RGBA"
    mix_base.inputs["A"].default_value = (*col_main, 1.0)
    mix_base.inputs["B"].default_value = (*col_accent, 1.0)
    nt.links.new(n_micro.outputs["Fac"], mix_base.inputs["Factor"])

    # Layer fine rust/oil patina over metallic base
    mix_pat = nt.nodes.new("ShaderNodeMix")
    mix_pat.data_type = "RGBA"
    mix_pat.inputs["B"].default_value = (*col_rust, 1.0)
    nt.links.new(mr_pat.outputs["Result"], mix_pat.inputs["Factor"])
    nt.links.new(mix_base.outputs["Result"], mix_pat.inputs["A"])
    nt.links.new(mix_pat.outputs["Result"], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = rough_lo
    mr.inputs["To Max"].default_value = rough_hi
    nt.links.new(n_micro.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(n_micro.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if emit_rgb is not None and emit_strength > 0.0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _upgrade_imported_pbr_materials(obj: Any, pid: str, prop_pal: dict[str, Any], *, dusk: bool = False) -> None:
    """Fixes raw unbaked AND 0-material-slot white-plastic alley/microkit props (`mku_*`) AND boosts dusk emissives!"""
    mesh = obj.data
    if mesh is None:
        return
    pl = pid.lower()
    is_mku = pl.startswith(("mku_", "mk_"))

    # 0. CRITICAL FIX: Some mku_* GLBs exported with 0 material slots -> assign fine micro-grain weathered PBR!
    if len(mesh.materials) == 0:
        if "pipe_manifold" in pl:
            m_new = _make_weathered_industrial_multi_mat(
                "MNP_ZeroSlot_Pipes_V7", (0.075, 0.092, 0.112), (0.24, 0.11, 0.05), (0.12, 0.21, 0.19),
                metallic=0.86, rough_lo=0.22, rough_hi=0.48,
            )
        elif "condenser" in pl or "steam_chimney" in pl:
            m_new = _make_weathered_industrial_multi_mat(
                "MNP_ZeroSlot_Condenser_V7", (0.095, 0.110, 0.130), (0.22, 0.10, 0.05), (0.16, 0.18, 0.20),
                metallic=0.78, rough_lo=0.28, rough_hi=0.56,
            )
        elif "blackmarket_stall" in pl:
            m_new = _make_weathered_industrial_multi_mat(
                "MNP_ZeroSlot_Stall_V7", (0.14, 0.11, 0.09), (0.26, 0.14, 0.07), (0.07, 0.20, 0.24),
                metallic=0.22, rough_lo=0.62, rough_hi=0.86,
            )
        elif "neon_blade" in pl:
            m_new = prop_pal["neon_magenta"] if dusk else prop_pal["neon_cyan"]
        elif "cable_festoon" in pl:
            m_new = _make_weathered_industrial_multi_mat(
                "MNP_ZeroSlot_Festoon_V7", (0.035, 0.04, 0.05), (0.12, 0.09, 0.06), (0.06, 0.07, 0.08),
                metallic=0.52, rough_lo=0.30, rough_hi=0.58,
                emit_rgb=(1.0, 0.68, 0.24) if dusk else None, emit_strength=4.5 if dusk else 0.0,
            )
        elif "bollard" in pl:
            m_new = _make_weathered_industrial_multi_mat(
                "MNP_ZeroSlot_Bollard_V7", (0.16, 0.17, 0.18), (0.12, 0.11, 0.10), (0.24, 0.24, 0.23),
                metallic=0.18, rough_lo=0.64, rough_hi=0.86,
            )
        elif "vent" in pl or "drain" in pl:
            m_new = prop_pal["gunmetal"]
        else:
            m_new = prop_pal["steel_frame"]
        mesh.materials.append(m_new)
        return

    for si, mat in enumerate(list(mesh.materials)):
        if mat is None:
            continue
        mname = mat.name.lower().split(".", 1)[0]

        # 1. Replace raw unbaked white placeholder slots (especially mku_* HVAC, pipes, stalls, neon signs!)
        if is_mku or _is_unbaked_white_placeholder(mat):
            rep = None
            if any(k in mname for k in ("neon_magenta", "neon_red", "emi_red", "brake_red")):
                rep = prop_pal["neon_magenta"]
            elif any(k in mname for k in ("neon_cyan", "emi_cyan", "emissive_cyan", "emi_mag_cyan", "teal_holo", "ui_screen")):
                rep = prop_pal["neon_cyan"]
            elif any(k in mname for k in ("neon_amber", "emi_amber", "emissive_amber", "amber_strobe", "amber_beacon")):
                rep = prop_pal["neon_amber"]
            elif any(k in mname for k in ("emissive_warm", "emi_warm", "lantern_glow", "head_warm", "emi_gold")):
                rep = prop_pal["neon_warm"]
            elif any(k in mname for k in ("corrugated_rust", "rust")):
                rep = prop_pal["rust"]
            elif any(k in mname for k in ("oxidized_copper", "patina")):
                rep = prop_pal["copper"]
            elif any(k in mname for k in ("aged_brass", "brass", "copper", "gold", "champagne")):
                rep = prop_pal["brass"]
            elif any(k in mname for k in ("gunmetal", "steel_dark", "cast_iron", "grate")):
                rep = prop_pal["gunmetal"]
            elif any(k in mname for k in ("chrome", "ti_silver")):
                rep = prop_pal["chrome"]
            elif any(k in mname for k in ("steel_frame", "scrap_metal", "armor_hull")):
                rep = prop_pal["steel_frame"]
            elif any(k in mname for k in ("accent_red", "pennant_crimson")):
                rep = prop_pal["accent_red"]
            elif any(k in mname for k in ("hazard_yellow", "tactile_yellow", "safety_amber")):
                rep = prop_pal["hazard_yellow"]
            elif "tarp_teal" in mname:
                rep = prop_pal["tarp_teal"]
            elif any(k in mname for k in ("tarp_canvas", "awning")):
                rep = prop_pal["canvas"]
            elif any(k in mname for k in ("wood", "timber")):
                rep = prop_pal["wood"]
            elif any(k in mname for k in ("rubber", "oil_slick")):
                rep = prop_pal["rubber"]
            elif "crate_plastic_blue" in mname:
                rep = prop_pal["crate_blue"]
            elif "crate_plastic_orange" in mname:
                rep = prop_pal["crate_orange"]
            elif any(k in mname for k in ("grimy_concrete", "concrete", "signage_plate")):
                rep = prop_pal["concrete"]
            if rep is not None:
                mesh.materials[si] = rep
                continue

        # 2. In Dusk/Twilight mode, light up skyscraper glass curtain walls + boost all baked emissive slots!
        if dusk:
            if any(k in mname for k in ("glass_curtain", "glass_atrium", "glass_shop", "glass_smoked", "glass_tinted", "glass_clear", "pano_glass")):
                # Keep transit station transparent glass subtle cyan, make towers warm/cool glowing window grids!
                if any(k in pl for k in ("transfer_hub", "transit_hub", "underground_tram", "skybridge")):
                    mesh.materials[si] = prop_pal["dusk_window_cool"]
                else:
                    mesh.materials[si] = prop_pal["dusk_window_warm"] if (hash(pid) % 3 != 0) else prop_pal["dusk_window_cool"]
                continue
            if any(k in mname for k in ("emi_", "emissive", "neon", "lantern", "beacon", "ui_screen", "headlight")):
                if mat.use_nodes and mat.node_tree is not None:
                    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                    if bsdf is not None and "Emission Strength" in bsdf.inputs:
                        cur_e = float(bsdf.inputs["Emission Strength"].default_value)
                        bsdf.inputs["Emission Strength"].default_value = max(cur_e * 3.2, 8.5)
                        if "Emission Color" in bsdf.inputs and not bsdf.inputs["Emission Color"].is_linked:
                            ec = bsdf.inputs["Emission Color"].default_value
                            if ec[0] + ec[1] + ec[2] < 0.15:
                                if "cyan" in mname or "teal" in mname or "mag" in mname:
                                    bsdf.inputs["Emission Color"].default_value = (0.12, 0.90, 1.0, 1.0)
                                elif "red" in mname or "magenta" in mname:
                                    bsdf.inputs["Emission Color"].default_value = (1.0, 0.16, 0.45, 1.0)
                                else:
                                    bsdf.inputs["Emission Color"].default_value = (1.0, 0.76, 0.36, 1.0)


def _rebind_chunk_pbr(obj: Any, pal: dict[str, Any]) -> None:
    mesh = obj.data
    if mesh is None:
        return
    for si, mat in enumerate(list(mesh.materials)):
        rname = (mat.name if mat is not None else "").split(".", 1)[0]
        mesh.materials[si] = next((v for k, v in pal.items() if k.startswith("mn_") and k in rname), pal["mn_plaza_terrace"])


def _build_glb_index(extra_dirs: list[Path]) -> dict[str, Path]:
    idx: dict[str, Path] = {}
    for root in [GEN_DIR] + extra_dirs:
        if not root.exists():
            continue
        for g in root.rglob("*.glb"):
            if g.stem.endswith("_c"):
                continue
            idx[g.stem] = g
    return idx


def _setup_pbr_cycles(width: int, height: int, samples: int, *, dusk: bool = False) -> None:
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.025
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 4
    sc.cycles.transparent_max_bounces = 4
    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    vts = [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items]
    sc.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    try:
        sc.view_settings.look = "AgX - High Contrast" if dusk else "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = -0.35 if dusk else -1.55


def _setup_pbr_sky(sun_az: float, sun_el: float, *, dusk: bool = False) -> None:
    sc = bpy.context.scene
    world = bpy.data.worlds.new("MeridianNextPBRWorld")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    if dusk:
        # Rich deep twilight blue-indigo sky gradient with warm magenta-amber low horizon glow!
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        cr = ramp.color_ramp
        cr.elements[0].position = 0.00
        cr.elements[0].color = (0.38, 0.14, 0.18, 1.0)  # Sunset horizon magenta-amber
        e1 = cr.elements.new(0.10)
        e1.color = (0.14, 0.13, 0.28, 1.0)              # Twilight violet transition
        e2 = cr.elements.new(0.32)
        e2.color = (0.035, 0.065, 0.16, 1.0)            # Deep cobalt dusk sky
        cr.elements[-1].position = 0.78
        cr.elements[-1].color = (0.012, 0.022, 0.065, 1.0)  # Night zenith indigo
        nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])

        bg = nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Strength"].default_value = 0.85
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

        # Low grazing golden-amber twilight sun kissing skyscraper crowns & spire ridges!
        sun_d = bpy.data.lights.new("DuskSun", type="SUN")
        sun_d.energy = 0.85
        sun_d.color = (1.0, 0.56, 0.34)
        sun_d.angle = math.radians(2.5)
        sun_o = bpy.data.objects.new("DuskSun", sun_d)
        sc.collection.objects.link(sun_o)
        sun_o.rotation_euler = Euler((math.radians(85.5), 0.0, math.radians(sun_az + 24.0)), "XYZ")
    else:
        sky = nt.nodes.new("ShaderNodeTexSky")
        sky_enums = [i.identifier for i in sky.bl_rna.properties["sky_type"].enum_items]
        sky.sky_type = "MULTIPLE_SCATTERING" if "MULTIPLE_SCATTERING" in sky_enums else ("NISHITA" if "NISHITA" in sky_enums else sky_enums[0])
        for attr, val in (
            ("sun_disc", True),
            ("sun_size", math.radians(0.65)),
            ("sun_intensity", 1.0),
            ("sun_elevation", math.radians(sun_el)),
            ("sun_rotation", math.radians(sun_az)),
            ("altitude", 40.0),
            ("air_density", 1.15),
            ("dust_density", 1.35),
            ("ozone_density", 1.1),
        ):
            if hasattr(sky, attr):
                setattr(sky, attr, val)

        bg = nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Strength"].default_value = 0.42
        nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _add_water_and_terrain_pbr(cx: float, cy: float, radius: float, pal: dict[str, Any], site_doc: dict[str, Any]) -> None:
    bpy.ops.mesh.primitive_plane_add(size=max(7200.0, radius * 3.8), location=(0.0, 0.0, 0.0))
    w_obj = bpy.context.active_object
    w_obj.name = "CrescentBayOcean"
    w_obj.data.materials.append(pal["water"])

    tf = site_doc.get("terrace_field")
    if tf and (tf.get("heights_m") or tf.get("heights_z")):
        import bmesh
        ox = float(tf["origin_x_m"])
        oy = float(tf["origin_y_m"])
        res = float(tf["grid_res_m"])
        gw = int(tf["grid_w"])
        gh = int(tf["grid_h"])
        hz = tf.get("heights_m") or tf["heights_z"]
        ix0 = max(0, int(math.floor((cx - radius * 1.2 - ox) / res)))
        ix1 = min(gw - 1, int(math.ceil((cx + radius * 1.2 - ox) / res)))
        iy0 = max(0, int(math.floor((cy - radius * 1.2 - oy) / res)))
        iy1 = min(gh - 1, int(math.ceil((cy + radius * 1.2 - oy) / res)))
        if ix1 > ix0 + 1 and iy1 > iy0 + 1:
            bm = bmesh.new()
            vgrid: dict[tuple[int, int], Any] = {}
            for iy in range(iy0, iy1 + 1):
                wy = oy + iy * res - cy
                for ix in range(ix0, ix1 + 1):
                    wx = ox + ix * res - cx
                    wz = float(hz[iy * gw + ix])
                    vgrid[(ix, iy)] = bm.verts.new((wx, wy, wz))
            for iy in range(iy0, iy1):
                for ix in range(ix0, ix1):
                    try:
                        f = bm.faces.new((vgrid[(ix, iy)], vgrid[(ix + 1, iy)], vgrid[(ix + 1, iy + 1)], vgrid[(ix, iy + 1)]))
                        f.smooth = True
                    except ValueError:
                        pass
            tmesh = bpy.data.meshes.new("ArdenTerrainLand")
            bm.to_mesh(tmesh)
            bm.free()
            tmesh.materials.append(pal["terrain"])
            tobj = bpy.data.objects.new("ArdenTerrainLand", tmesh)
            bpy.context.scene.collection.objects.link(tobj)


def _render_beauty_shot(
    shot: BeautyShot,
    site_doc: dict[str, Any],
    geom_spec: dict[str, Any],
    glb_index: dict[str, Path],
    chunk_dir: Path,
    out_png: Path,
    width: int,
    height: int,
    samples: int,
    *,
    dusk: bool = False,
) -> Path:
    t0 = time.time()
    _clear_scene()
    _setup_pbr_cycles(width, height, samples, dusk=dusk)
    _setup_pbr_sky(shot.sun_az, shot.sun_el, dusk=dusk)
    pal = _build_pbr_chunk_palette(dusk=dusk)
    prop_pal = _build_prop_slot_palette(dusk=dusk)

    cx, cy = shot.bubble_center if shot.bubble_center is not None else (shot.target[0], shot.target[1])
    r = shot.bubble_radius_m
    r2 = r * r
    _add_water_and_terrain_pbr(cx, cy, r, pal, site_doc)

    # 1. Load intersecting procedural ground chunks w/ rich tile-grid & weathered PBR shaders
    chunks_loaded = 0
    for ch in geom_spec.get("chunks", []):
        bmin, bmax = ch["bounds_world_min"], ch["bounds_world_max"]
        if bmax[0] < cx - r or bmin[0] > cx + r or bmax[1] < cy - r or bmin[1] > cy + r:
            continue
        cid = str(ch["chunk_id"])
        gpath = chunk_dir / f"{cid}.glb"
        if not gpath.is_file():
            continue
        ox, oy, oz = [float(v) for v in ch["origin"]]
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(gpath))
        for o in bpy.data.objects:
            if o not in before and o.type == "MESH":
                o.location = Vector((ox - cx, oy - cy, oz))
                o.name = f"Chunk_{cid}"
                _rebind_chunk_pbr(o, pal)
        chunks_loaded += 1

    # 2. Load ALL real Port Meridian instances inside bubble + upgrade unbaked alley slots & dusk emissives!
    pids = site_doc["block_part_ids"]
    instances = site_doc["instances"]
    col = bpy.context.scene.collection
    proto_cache: dict[str, list[Any]] = {}
    small_prop_keys = ("lamp", "kiosk", "sconce", "drain", "vent", "bollard", "bistro", "cart", "bench", "lantern", "blade_sign", "cable_festoon", "stall", "planter")

    def _get_native_proto(pid: str) -> list[Any]:
        if pid in proto_cache:
            return proto_cache[pid]
        gpath = glb_index.get(pid)
        if gpath is None or not gpath.is_file():
            proto_cache[pid] = []
            return []
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(gpath))
        new_objs = [o for o in bpy.data.objects if o not in before]
        meshes: list[Any] = []
        for o in new_objs:
            if o.type == "MESH" and o.data is not None:
                _upgrade_imported_pbr_materials(o, pid, prop_pal, dusk=dusk)
                meshes.append((o.data, o.matrix_world.copy()))
            bpy.data.objects.remove(o, do_unlink=True)
        proto_cache[pid] = meshes
        return meshes

    placed = 0
    practical_lights = 0
    for row in instances:
        pid = pids[int(row[0])]
        if "meridian_next_chunk_" in pid or "sub_tunnel" in pid or "sub_station_concourse" in pid:
            continue
        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        dx, dy = x - cx, y - cy
        if dx * dx + dy * dy > r2:
            continue
        if shot.skip_small_props and any(k in pid.lower() for k in small_prop_keys):
            continue
        pitch = float(row[6]) if len(row) > 6 else 0.0
        roll = float(row[7]) if len(row) > 7 else 0.0
        scale = float(row[8]) if len(row) > 8 else 1.0
        meshes = _get_native_proto(pid)
        if not meshes:
            continue
        rot_e = Euler((math.radians(roll), math.radians(pitch), math.radians(yaw)), "XYZ")
        rot_m = rot_e.to_matrix().to_4x4()
        loc_v = Vector((dx, dy, z))
        for mi, (m, local_mat) in enumerate(meshes):
            ob = bpy.data.objects.new(f"{pid}_{placed}_{mi}", m)
            col.objects.link(ob)
            inst_m = rot_m.copy()
            if abs(scale - 1.0) > 1e-3:
                for k in range(3):
                    inst_m[k][0] *= scale
                    inst_m[k][1] *= scale
                    inst_m[k][2] *= scale
            inst_m.translation = loc_v
            ob.matrix_world = inst_m @ local_mat
        placed += 1

        # In Dusk mode, spawn practical warm 3000K / neon point lights on close streetlamps, transit hubs & alley signs!
        if dusk and shot.add_practical_lights and practical_lights < 28:
            pl = pid.lower()
            dist_eye = math.hypot(x - shot.eye[0], y - shot.eye[1])
            if dist_eye < 110.0:
                if "streetlamp" in pl:
                    ld = bpy.data.lights.new(f"Lamp_{practical_lights}", type="POINT")
                    ld.energy = 2800.0
                    ld.color = (1.0, 0.76, 0.44)
                    ld.shadow_soft_size = 0.45
                    lo = bpy.data.objects.new(f"Lamp_{practical_lights}", ld)
                    lo.location = Vector((dx, dy, z + 6.4))
                    col.objects.link(lo)
                    practical_lights += 1
                elif any(k in pl for k in ("blade_sign", "lantern_span", "cable_festoon", "blackmarket_stall", "food_synth_cart")):
                    ld = bpy.data.lights.new(f"Neon_{practical_lights}", type="POINT")
                    ld.energy = 1100.0
                    ld.color = (1.0, 0.36, 0.56) if (practical_lights % 3 == 0) else ((0.18, 0.90, 1.0) if (practical_lights % 3 == 1) else (1.0, 0.66, 0.24))
                    ld.shadow_soft_size = 0.50
                    lo = bpy.data.objects.new(f"Neon_{practical_lights}", ld)
                    lo.location = Vector((dx, dy, z + 2.8))
                    col.objects.link(lo)
                    practical_lights += 1
                elif any(k in pl for k in ("transfer_hub", "transit_hub_plaza", "underground_tram")):
                    ld = bpy.data.lights.new(f"HubLight_{practical_lights}", type="POINT")
                    ld.energy = 18000.0
                    ld.color = (0.45, 0.88, 1.0)
                    ld.shadow_soft_size = 2.5
                    lo = bpy.data.objects.new(f"HubLight_{practical_lights}", ld)
                    lo.location = Vector((dx, dy, z + 11.0))
                    col.objects.link(lo)
                    practical_lights += 1

    # V7 Blade Runner Alley Storefront Glow: On eye-level alley shots, add sleek flush anodized storefront window
    # bays & illuminated neon signage plaques along the left flanking alley wall (zero bare beige stucco!)
    if shot.shot_id == "pbr_p3_alley_eye":
        dl_anc = site_doc.get("showcase_anchors", {}).get("dogleg_neon_alley")
        if dl_anc:
            p0, p1 = dl_anc["p0"], dl_anc["p1"]
            az = float(dl_anc["z"])
            adx, ady = float(p1[0]) - float(p0[0]), float(p1[1]) - float(p0[1])
            al_len = max(1.0, math.hypot(adx, ady))
            ux_a, uy_a = adx / al_len, ady / al_len
            nx_a, ny_a = -uy_a, ux_a  # left wall normal
            al_yaw = math.atan2(uy_a, ux_a)
            # Wall sits ~2.55 m left of alley centerline; dress 3 crisp mullioned Blade Runner storefront bays + framed neon!
            wall_off = 2.52
            m_frame = prop_pal["gunmetal"]
            m_awning = prop_pal["canvas"]
            m_win_warm = _make_proc_pbr_mat(
                "MNP_AlleyStoreWinWarm", (0.18, 0.11, 0.05), (0.30, 0.17, 0.07),
                scale=1.8, rough_lo=0.05, rough_hi=0.14, metallic=0.12,
                emit_rgb=(1.0, 0.58, 0.18), emit_strength=2.6 if dusk else 0.45,
            )
            m_win_cyan = _make_proc_pbr_mat(
                "MNP_AlleyStoreWinCyan", (0.04, 0.14, 0.18), (0.08, 0.22, 0.28),
                scale=1.8, rough_lo=0.05, rough_hi=0.14, metallic=0.12,
                emit_rgb=(0.12, 0.82, 0.96), emit_strength=2.8 if dusk else 0.50,
            )
            m_sign_mag = _make_proc_pbr_mat(
                "MNP_NeonTubeMag", (0.25, 0.04, 0.14), (0.35, 0.06, 0.20),
                rough_lo=0.18, rough_hi=0.28, emit_rgb=(1.0, 0.16, 0.58), emit_strength=6.5 if dusk else 2.2,
            )
            m_sign_cyn = _make_proc_pbr_mat(
                "MNP_NeonTubeCyn", (0.03, 0.20, 0.28), (0.05, 0.28, 0.36),
                rough_lo=0.18, rough_hi=0.28, emit_rgb=(0.08, 0.88, 1.0), emit_strength=6.5 if dusk else 2.2,
            )
            m_sign_amb = _make_proc_pbr_mat(
                "MNP_NeonTubeAmb", (0.28, 0.14, 0.03), (0.38, 0.20, 0.05),
                rough_lo=0.18, rough_hi=0.28, emit_rgb=(1.0, 0.58, 0.10), emit_strength=6.5 if dusk else 2.2,
            )

            def _add_box(name: str, loc: tuple[float, float, float], sc: tuple[float, float, float], mat: Any, pitch_rad: float = 0.0) -> None:
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
                ob = bpy.context.active_object
                ob.name = name
                ob.scale = sc
                ob.rotation_euler = Euler((pitch_rad, 0.0, al_yaw), "XYZ")
                ob.data.materials.append(mat)

            for bi, s_along in enumerate((6.8, 12.6, 18.4)):
                if s_along > al_len - 2.5:
                    continue
                wx = float(p0[0]) + ux_a * s_along + nx_a * wall_off - cx
                wy = float(p0[1]) + uy_a * s_along + ny_a * wall_off - cy
                # Dark anodized storefront surround + recessed mullioned 3x2 glass window!
                _add_box(f"AlleyStoreFrame_{bi}", (wx, wy, az + 1.55), (3.25, 0.24, 2.38), m_frame)
                _add_box(
                    f"AlleyStoreGlass_{bi}",
                    (wx - nx_a * 0.08, wy - ny_a * 0.08, az + 1.62),
                    (2.88, 0.10, 1.88),
                    m_win_warm if (bi % 2 == 0) else m_win_cyan,
                )
                # Crisp dark anodized window mullions (2 vertical + 1 horizontal transom!)
                for mi_v, off_v in enumerate((-0.94, 0.0, 0.94)):
                    _add_box(
                        f"AlleyMulV_{bi}_{mi_v}",
                        (wx - nx_a * 0.14 + ux_a * off_v, wy - ny_a * 0.14 + uy_a * off_v, az + 1.62),
                        (0.08, 0.08, 1.92),
                        m_frame,
                    )
                _add_box(f"AlleyMulH_{bi}", (wx - nx_a * 0.14, wy - ny_a * 0.14, az + 1.78), (2.94, 0.08, 0.08), m_frame)
                # Sloped rain canopy / awning above storefront bay
                _add_box(
                    f"AlleyAwning_{bi}",
                    (wx - nx_a * 0.44, wy - ny_a * 0.44, az + 2.74),
                    (3.30, 0.78, 0.08),
                    m_awning,
                    pitch_rad=math.radians(16.0),
                )
                # Framed dark-metal fascia box + dual horizontal glowing neon tubes (ZERO flat solid glow block!)
                fascia_mat = (m_sign_mag, m_sign_cyn, m_sign_amb)[bi % 3]
                _add_box(f"AlleySignBox_{bi}", (wx - nx_a * 0.14, wy - ny_a * 0.14, az + 3.16), (2.75, 0.18, 0.50), m_frame)
                _add_box(f"AlleySignBarA_{bi}", (wx - nx_a * 0.24, wy - ny_a * 0.24, az + 3.24), (2.42, 0.05, 0.09), fascia_mat)
                _add_box(f"AlleySignBarB_{bi}", (wx - nx_a * 0.24, wy - ny_a * 0.24, az + 3.06), (1.85, 0.05, 0.07), fascia_mat)

                # Vertical cantilevered Blade Runner neon sign: dark metal casing + wall brackets + glowing tube rails!
                blade_mat = (m_sign_cyn, m_sign_mag, m_sign_amb)[bi % 3]
                bx_s = wx - nx_a * 0.50 + ux_a * 1.68
                by_s = wy - ny_a * 0.50 + uy_a * 1.68
                _add_box(f"AlleyBladeBox_{bi}", (bx_s, by_s, az + 3.55), (0.16, 0.64, 1.68), m_frame)
                _add_box(f"AlleyBladeBrkT_{bi}", (wx - nx_a * 0.24 + ux_a * 1.68, wy - ny_a * 0.24 + uy_a * 1.68, az + 4.15), (0.08, 0.55, 0.08), m_frame)
                _add_box(f"AlleyBladeBrkB_{bi}", (wx - nx_a * 0.24 + ux_a * 1.68, wy - ny_a * 0.24 + uy_a * 1.68, az + 2.95), (0.08, 0.55, 0.08), m_frame)
                # Glowing neon edge trim & inner bars on both faces of the vertical blade housing
                for side_x in (-0.09, 0.09):
                    _add_box(f"AlleyBladeNeon_{bi}_{side_x:.2f}", (bx_s + ux_a * side_x, by_s + uy_a * side_x, az + 3.55), (0.03, 0.42, 1.38), blade_mat)
                if dusk:
                    ld = bpy.data.lights.new(f"StoreGlow_{bi}", type="POINT")
                    ld.energy = 1100.0
                    ld.color = (1.0, 0.58, 0.20) if (bi % 2 == 0) else (0.16, 0.84, 1.0)
                    ld.shadow_soft_size = 0.65
                    lo = bpy.data.objects.new(f"StoreGlow_{bi}", ld)
                    lo.location = Vector((wx - nx_a * 0.85, wy - ny_a * 0.85, az + 2.3))
                    col.objects.link(lo)
                    practical_lights += 1

    # Camera
    cam_d = bpy.data.cameras.new("BeautyCam")
    cam_d.lens = shot.lens_mm
    cam_d.clip_start = 0.25
    cam_d.clip_end = 9000.0
    cam = bpy.data.objects.new("BeautyCam", cam_d)
    col.objects.link(cam)
    eye_v = Vector((shot.eye[0] - cx, shot.eye[1] - cy, shot.eye[2]))
    tgt_v = Vector((shot.target[0] - cx, shot.target[1] - cy, shot.target[2]))
    cam.location = eye_v
    cam.rotation_euler = (tgt_v - eye_v).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam

    out_png.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.scene.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)
    mode_tag = "dusk" if dusk else "day"
    print(f"[pbr:{mode_tag}:{shot.shot_id}] rendered in {time.time() - t0:.2f}s ({samples} spp) | insts={placed} chunks={chunks_loaded} lights={practical_lights}", flush=True)
    return out_png


def _stitch_pbr_sheet(title: str, subtitle: str, panels: list[tuple[str, str, tuple[int, int, int]]], out_jpg: Path) -> None:
    code = f"""
from PIL import Image, ImageDraw, ImageFont
import os

panels = {panels!r}
out_jpg = {str(out_jpg)!r}
title = {title!r}
subtitle = {subtitle!r}

imgs = [Image.open(p[0]).convert('RGB') for p in panels]
pw, ph = imgs[0].size
header_h, label_h, pad = 72, 30, 12
W = pw * 2 + pad * 3
H = header_h + (ph + label_h) * 2 + pad * 3
canvas = Image.new('RGB', (W, H), (12, 15, 22))
draw = ImageDraw.Draw(canvas)

def _font(sz, bold=False):
    paths = [
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',
    ]
    for fp in paths:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, sz)
    return ImageFont.load_default()

f_title = _font(22, True)
f_sub = _font(13, False)
f_lbl = _font(14, True)

draw.text((pad, 12), title, fill=(246, 240, 224), font=f_title)
draw.text((pad, 42), subtitle, fill=(175, 200, 225), font=f_sub)

positions = [
    (pad, header_h + pad),
    (pad * 2 + pw, header_h + pad),
    (pad, header_h + pad * 2 + ph + label_h),
    (pad * 2 + pw, header_h + pad * 2 + ph + label_h),
]
for idx, (img, (_, lbl, col)) in enumerate(zip(imgs, panels)):
    x, y = positions[idx]
    draw.rectangle([x, y, x + pw, y + label_h], fill=(20, 25, 35))
    draw.text((x + 10, y + 6), lbl, fill=col, font=f_lbl)
    canvas.paste(img, (x, y + label_h))

for q in (88, 82, 76, 70):
    canvas.save(out_jpg, 'JPEG', quality=q, optimize=True)
    sz = os.path.getsize(out_jpg)
    if sz < 860_000:
        print(f"[stitch_pbr] Saved {{out_jpg}} ({{sz//1024}} KB, q={{q}})")
        break
"""
    subprocess.run(["python3", "-c", code], check=True)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--version-tag", default="v6")
    ap.add_argument("--lighting", choices=("daylight", "dusk", "both"), default="both")
    ap.add_argument("--only-panel4", action="store_true", help="Fast re-render Panel 4 only & re-stitch with cached Panels 1-3")
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--width", type=int, default=960)
    ap.add_argument("--height", type=int, default=540)
    ap.add_argument("--next-glb-dir", type=Path, default=Path("/mnt/ue58/meridian_next_iter/kit_out"))
    ap.add_argument("--out-dir", type=Path, default=Path("/mnt/ue58/meridian_next_iter/renders"))
    args = ap.parse_args(argv)

    site_next = json.loads(NEXT_SITE_PATH.read_text(encoding="utf-8"))
    geom_next = json.loads(NEXT_GEOM_PATH.read_text(encoding="utf-8"))
    glb_index = _build_glb_index([args.next_glb_dir, GEN_DIR / "cities"])

    anc = site_next.get("showcase_anchors", {})
    cnt = site_next["counts"]
    r4 = site_next["stage4_ground_plazas_report"]
    r5_trn = site_next["stage5_elevated_train_report"]

    # Panel 1: Downtown Capitol Core, Aspire Loop Arches, Ziggurats & Crescent Bay Waterfront
    s1 = BeautyShot(
        "pbr_p1_downtown",
        "1. DOWNTOWN CAPITOL CORE, ASPIRE LOOP ARCHES & CRESCENT BAY WATERFRONT",
        (255, 224, 155),
        eye=(20.0, -340.0, 175.0),
        target=(85.0, 560.0, 68.0),
        lens_mm=28.0,
        bubble_radius_m=920.0,
        bubble_center=(95.0, 520.0),
        skip_small_props=True,
        sun_az=232.0,
        sun_el=20.0,
        add_practical_lights=False,
    )

    # Panel 2: Smooth Curved Viaduct + Real Grand Central Transit Hub + Visible L1<->L0<->L-1 Interchange!
    sk = anc.get("dense_skybridge_train_corridor", {"xy": [340.0, 360.0], "z": 3.76})
    sx, sy = float(sk["xy"][0]), float(sk["xy"][1])
    sz = float(sk.get("z", 3.8))
    sk_eye = tuple(sk["eye"]) if "eye" in sk else (sx - 95.0, sy - 135.0, sz + 68.0)
    s2 = BeautyShot(
        "pbr_p2_transit_hub",
        "2. SWEPT CURVED VIADUCT, REAL TRANSIT HUB & VISIBLE L1<->L0<->L-1 INTERCHANGE",
        (140, 235, 255),
        eye=sk_eye,
        target=(sx, sy, sz + 12.0),
        lens_mm=28.0,
        bubble_radius_m=320.0,
        bubble_center=(sx, sy),
        sun_az=224.0,
        sun_el=24.0,
        add_practical_lights=True,
    )

    # Panel 3: Eye-Level Dense Lived-In Universal Organic Alley Canyon (Weathered PBR + Neon!)
    dl = anc.get("dogleg_neon_alley")
    if dl:
        p0, p1 = dl["p0"], dl["p1"]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = max(1.0, math.hypot(dx, dy))
        ux, uy = dx / L, dy / L
        az = float(dl["z"])
        eye3 = (p0[0] + ux * 1.4, p0[1] + uy * 1.4, az + 2.05)
        tgt3 = (p1[0] - ux * 1.0, p1[1] - uy * 1.0, az + 3.05)
        pair3 = dl.get("pair", "mixed buildings")
    else:
        eye3, tgt3, pair3 = (-180.0, 620.0, 8.2), (-160.0, 650.0, 9.2), "mixed"
    s3 = BeautyShot(
        "pbr_p3_alley_eye",
        f"3. EYE-LEVEL LIVED-IN UNIVERSAL ALLEY ({pair3})",
        (255, 185, 130),
        eye=eye3,
        target=tgt3,
        lens_mm=24.0,
        bubble_radius_m=150.0,
        bubble_center=(0.5 * (eye3[0] + tgt3[0]), 0.5 * (eye3[1] + tgt3[1])),
        sun_az=210.0,
        sun_el=34.0,
        add_practical_lights=True,
    )

    # Panel 4: Human-Scale Street Corridor w/ Honed Tile Sidewalks, Crosswalks, Trees, Bus Stops & Active Frontage
    sc = anc.get("street_corridor_bus_stop", {"xy": [0.0, 420.0], "z": 6.0, "yaw_deg": 0.0})
    bx, by, bz = float(sc["xy"][0]), float(sc["xy"][1]), float(sc["z"])
    byaw = math.radians(float(sc.get("yaw_deg", 0.0)))
    ux, uy = math.cos(byaw), math.sin(byaw)
    s4 = BeautyShot(
        "pbr_p4_street_eye",
        "4. HUMAN-SCALE AVENUE — TILE SIDEWALKS, TREES, CROSSWALKS, BUS STOPS & FACADES",
        (170, 245, 185),
        eye=(bx - ux * 20.0, by - uy * 20.0, bz + 2.8),
        target=(bx + ux * 38.0, by + uy * 38.0, bz + 5.5),
        lens_mm=26.0,
        bubble_radius_m=220.0,
        bubble_center=(bx + ux * 12.0, by + uy * 12.0),
        sun_az=225.0,
        sun_el=26.0,
        add_practical_lights=True,
    )

    modes = ("daylight", "dusk") if args.lighting == "both" else (args.lighting,)
    vlabel = args.version_tag.upper()

    for mode in modes:
        is_dusk = (mode == "dusk")
        tmp_dir = args.out_dir / f"_tmp_pbr_{mode}"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        rendered_panels: list[tuple[str, str, tuple[int, int, int]]] = []
        for idx_s, sh in enumerate((s1, s2, s3, s4)):
            png_p = tmp_dir / f"{sh.shot_id}.png"
            if not (args.only_panel4 and idx_s < 3 and png_p.is_file()):
                _render_beauty_shot(
                    sh, site_next, geom_next, glb_index, args.next_glb_dir, png_p,
                    args.width, args.height, args.samples, dusk=is_dusk,
                )
            rendered_panels.append((str(png_p), sh.title, sh.color_rgb))

        out_jpg = args.out_dir / f"meridian_next_{args.version_tag}_{mode}_pbr.jpg"
        mode_title = "48-SAMPLE TWILIGHT / NEON DUSK PBR METROPOLIS" if is_dusk else "48-SAMPLE GOLDEN-AFTERNOON FULL-PBR METROPOLIS"
        _stitch_pbr_sheet(
            f"PORT MERIDIAN NEXT ({vlabel}) — {mode_title}",
            f"{cnt['total_buildings']:,} Real Urban Buildings (100% Meridian Parity, 0 Hydropods) | {r4['intersection_crosswalks']:,} Crosswalks | {r5_trn['total_track_length_km']} km Swept Viaducts ({r5_trn['stations']} Hubs, 0 Clipping)",
            rendered_panels,
            out_jpg,
        )


if __name__ == "__main__":
    main()
