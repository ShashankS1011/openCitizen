#!/usr/bin/env python3
"""Cinder Volcanic Foundry City (`Obsidian Forge` V1) — Single-Load 6-Shot Cycles OptiX Proof Renderer + 3x2 Sheet.

`Tools/blender/loc_kit/preview_cinder_obsidian_city.py`

Renders **Obsidian Forge V1** (`Content/Places/cinder_obsidian_v1.json`) on volcanic basalt &
molten-magma world **Cinder** in ONE GPU scene load using Blender 5.2 Cycles OptiX:
  - Builds all 16 bespoke `cf_*` volcanic-foundry PBR meshes live via `cinder_foundry_city_kit`
    AND loads **100% REAL `.glb` meshes** from `SourceAssets/generated/loc_kit/` (via
    `modular_master_registry.json` + priority kit folders + recursive scan) with
    **ZERO grey placeholder cubes (`0` fallback boxes)** and strict `Coat Weight = 0.0`!
  - Sculpts the sweeping **curved volcanic basalt caldera amphitheater** (`Z = 0 -> +16 -> +34 m`)
    with steep stratified obsidian retaining cliffs (faint glowing magma cracks deep in lower
    fissures + dark volcanic ash shelves), soaring **ridged-multifractal jagged caldera rim peaks**,
    a blazing **crusted black-basalt molten lava canal** with floating obsidian slag plates &
    pouring molten slag streams, **multi-sphere soft volumetric billowing volcanic heat-haze /
    smelter plume clouds** (ZERO sharp cones!), curved sintered-basalt promenades, and **real
    cliffside heavy freight hoist trestles, haulage cables, armored hoist cages & inclined
    slag-pouring pipelines**.

Outputs 7 strictly `< 380 KB` (`<= 1360x920`) JPEGs into
`SourceAssets/generated/cities/cinder_obsidian/`:
  1. `co_v1_1_caldera_magma_canal_aerial.jpg`
  2. `co_v1_2_ash_shield_market_eyelevel.jpg`
  3. `co_v1_3_obsidian_command_citadel.jpg`
  4. `co_v1_4_cliffside_hoist_slag_terraces.jpg`
  5. `co_v1_5_micro_gradient_soot_vs_command.jpg`
  6. `co_v1_6_volcanic_twilight_magma_plumes.jpg`
  7. `co_v1_sheet_6up.jpg` (labeled 3x2 master contact sheet, 1360x920, < 380 KB)

Usage on AWS NVIDIA L4 GPU (NEVER run local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_cinder_obsidian_city.py \\
      --sync-in Content/Places/cinder_obsidian_v1.json \\
      --sync-in SourceAssets/generated/modular_master_registry.json \\
      --sync-in SourceAssets/generated/loc_kit/groundworks_kit \\
      --sync-in SourceAssets/generated/loc_kit/micro_kit \\
      --sync-in SourceAssets/generated/loc_kit/micro_kit_urban_streetscape \\
      --sync-in SourceAssets/generated/loc_kit/micro_kit_vertical_and_maritime \\
      --sync-in SourceAssets/generated/loc_kit/micro_kit_transit_systems \\
      --sync-in SourceAssets/generated/loc_kit/micro_kit_high_society \\
      --sync-in SourceAssets/generated/loc_kit/micro_kit_underworld_grunge \\
      --sync-in SourceAssets/generated/loc_kit/micro_kit_hangar_armory \\
      --sync-out SourceAssets/generated/cities/cinder_obsidian -- --samples 48
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
_TOOLS_DIR = os.path.dirname(_PARENT_DIR)
_REPO_ROOT = os.path.dirname(_TOOLS_DIR)
for p in (_REPO_ROOT, _PARENT_DIR, _TOOLS_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import cinder_foundry_city_kit as cfk  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402
from Tools.sites.city_gen.build_cinder_obsidian_city import (  # noqa: E402
    MAGMA_BRIDGE_XS,
    MAGMA_CANAL_NORTH_YREL,
    MAGMA_CANAL_SOUTH_YREL,
    MAGMA_CANAL_Z,
    STARPORT_PADS,
    TIER1_AVE_YREL,
    TIER1_Z,
    TIER2_AVE_YREL,
    TIER2_Z,
    TIER3_AVE_YREL,
    TIER3_Z,
    caldera_curve_y,
    caldera_curve_yaw_deg,
    cinder_terrain_z,
    tier_y_at,
)

SITE_JSON = os.path.join(PROJECT, "Content", "Places", "cinder_obsidian_v1.json")
OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "cities", "cinder_obsidian")
LOC_KIT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit")
MASTER_REGISTRY_JSON = os.path.join(PROJECT, "SourceAssets", "generated", "modular_master_registry.json")

MAX_JPEG_BYTES = 375_000  # Strictly < 380 KB!
SHEET_W = 1360
SHEET_H = 920

# Explicit priority kit directories searched alongside `modular_master_registry.json` & recursive scan
PRIORITY_KIT_DIRS: tuple[str, ...] = (
    "cinder_foundry_city_kit",
    "micro_kit",
    "micro_kit_urban",
    "micro_kit_urban_streetscape",
    "micro_kit_vertical_and_maritime",
    "micro_kit_transit_systems",
    "micro_kit_living_civic",
    "micro_kit_frontier",
    "micro_kit_high_society",
    "micro_kit_underworld_grunge",
    "micro_kit_hangar_armory",
    "urban_street_kit",
    "groundworks_kit",
    "outpost_interior_industrial_kit",
    "outpost_interior_military_kit",
    "city_diversity_interiors_kit",
    "city_diversity_interiors_kit_w2",
    "city_diversity_interiors_kit_w3",
)


# ===========================================================================
# 1. Volcanic Basalt Caldera, Crusted Molten Magma Canal & Plume Shaders
# ===========================================================================
def _zero_coat(mat: bpy.types.Material) -> bpy.types.Material:
    if mat and mat.use_nodes and mat.node_tree:
        for n in mat.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED" and "Coat Weight" in n.inputs:
                n.inputs["Coat Weight"].default_value = 0.0
    return mat


def make_simple_pbr_mat(
    name: str,
    rgb: tuple[float, float, float],
    *,
    metallic: float = 0.0,
    roughness: float = 0.78,
    emission_rgb: tuple[float, float, float] | None = None,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.0)
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.34)
    if emission_rgb is not None and emission_strength > 0.0:
        pbr._set_input_if_exists(bsdf, "Emission Color", (*emission_rgb, 1.0))
        pbr._set_input_if_exists(bsdf, "Emission Strength", float(emission_strength))
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_cinder_environment_materials(*, twilight: bool = False) -> dict[str, bpy.types.Material]:
    pfx = f"CFEnv1_{'twi' if twilight else 'day'}"

    # 1. Stratified Obsidian/Basalt Volcanic Caldera Terrain Shader:
    #    Exposed fractured dark obsidian-basalt cliffs wherever slope > 36 deg (`normal.z < 0.80`),
    #    matte drifted dark volcanic ash shelves on flatter ledges, AND faint glowing molten magma
    #    cracks deep in lower cliff fissures (`Z < 14 m`)!
    basalt_caldera = bpy.data.materials.get(f"{pfx}_basalt_caldera")
    if basalt_caldera is None:
        basalt_caldera = bpy.data.materials.new(f"{pfx}_basalt_caldera")
        basalt_caldera.use_nodes = True
        nt = basalt_caldera.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (1220, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (880, 0)
        bsdf.inputs["Metallic"].default_value = 0.04
        pbr._set_input_if_exists(bsdf, "Coat Weight", 0.0)
        pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.32)

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-960, 140)
        sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
        sep_n.location = (-720, 360)
        nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

        sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
        sep_p.location = (-720, -480)
        nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

        # Stratified dark volcanic basalt cooling strata
        map_strata = nt.nodes.new("ShaderNodeMapping")
        map_strata.location = (-720, 40)
        map_strata.inputs["Scale"].default_value = (0.015, 0.015, 0.072)
        nt.links.new(geom.outputs["Position"], map_strata.inputs["Vector"])

        n_strata = nt.nodes.new("ShaderNodeTexNoise")
        n_strata.location = (-480, 40)
        n_strata.inputs["Scale"].default_value = 1.0
        n_strata.inputs["Detail"].default_value = 9.0
        n_strata.inputs["Roughness"].default_value = 0.70
        nt.links.new(map_strata.outputs["Vector"], n_strata.inputs["Vector"])

        # Macro obsidian rock fracture variation
        n_macro = nt.nodes.new("ShaderNodeTexNoise")
        n_macro.location = (-480, -200)
        n_macro.inputs["Scale"].default_value = 0.024
        n_macro.inputs["Detail"].default_value = 8.0
        n_macro.inputs["Roughness"].default_value = 0.66
        nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

        # Fine volcanic ash wind-ripple & basalt grain
        map_ash = nt.nodes.new("ShaderNodeMapping")
        map_ash.location = (-720, -280)
        map_ash.inputs["Scale"].default_value = (0.16, 0.34, 0.24)
        nt.links.new(geom.outputs["Position"], map_ash.inputs["Vector"])

        n_ash = nt.nodes.new("ShaderNodeTexNoise")
        n_ash.location = (-480, -340)
        n_ash.inputs["Scale"].default_value = 1.0
        n_ash.inputs["Detail"].default_value = 7.0
        n_ash.inputs["Roughness"].default_value = 0.64
        nt.links.new(map_ash.outputs["Vector"], n_ash.inputs["Vector"])

        # Slope mask: dark stratified obsidian cliff vs matte drifted volcanic ash shelf
        strata_j = pbr._map_range(nt, n_strata.outputs["Fac"], 0.0, 1.0, -0.10, 0.10, loc=(-200, 180))
        slope_noisy = pbr._math(nt, "ADD", sep_n.outputs["Z"], strata_j, loc=(-20, 260))
        ash_mask = pbr._map_range(nt, slope_noisy, 0.76, 0.88, 0.0, 1.0, loc=(180, 260), clamp=True)

        # Obsidian dark basalt cliff tones (never crushed pitch-black so raking volcanic light reads!)
        rock_dark = pbr._mix_rgba(nt, "MIX", n_strata.outputs["Fac"], (0.042, 0.042, 0.048), (0.115, 0.112, 0.125), loc=(160, -140))
        rock_col = pbr._mix_rgba(nt, "MIX", n_macro.outputs["Fac"], rock_dark, (0.155, 0.140, 0.145), loc=(360, -140))
        # Matte drifted volcanic cinder-ash shelves on flatter terrain & mountain shoulders
        ash_col = pbr._mix_rgba(nt, "MIX", n_ash.outputs["Fac"], (0.095, 0.090, 0.092), (0.175, 0.165, 0.165), loc=(360, 380))
        final_col = pbr._mix_rgba(nt, "MIX", ash_mask, rock_col, ash_col, loc=(620, 180))
        final_rough = pbr._mix_float(nt, ash_mask, 0.80, 0.93, loc=(620, -60))

        # Faint glowing molten magma cracks deep inside lower cliff fissures (`Z < 14 m`, steep cliffs)!
        n_vein = nt.nodes.new("ShaderNodeTexNoise")
        n_vein.location = (-480, -560)
        n_vein.inputs["Scale"].default_value = 0.065
        n_vein.inputs["Detail"].default_value = 6.0
        n_vein.inputs["Roughness"].default_value = 0.62
        nt.links.new(geom.outputs["Position"], n_vein.inputs["Vector"])
        # Sharp thin crack ridge `1 - |2 * n - 1|` concentrated strictly into narrow hairline magma veins
        vein_centered = pbr._math(nt, "SUBTRACT", pbr._math(nt, "MULTIPLY", n_vein.outputs["Fac"], 2.0, loc=(-240, -560)), 1.0, loc=(-80, -560))
        vein_abs = pbr._math(nt, "ABSOLUTE", vein_centered, loc=(80, -560))
        vein_thin = pbr._map_range(nt, vein_abs, 0.0, 0.048, 1.0, 0.0, loc=(240, -560), clamp=True)
        # Confine cracks to steep low caldera cliff scarps (`Z < 13.5 m` and `normal.z < 0.72`)
        low_z_mask = pbr._map_range(nt, sep_p.outputs["Z"], 2.0, 13.5, 1.0, 0.0, loc=(80, -720), clamp=True)
        steep_mask = pbr._map_range(nt, sep_n.outputs["Z"], 0.64, 0.78, 1.0, 0.0, loc=(240, -720), clamp=True)
        crack_w1 = pbr._math(nt, "MULTIPLY", vein_thin, low_z_mask, loc=(420, -620))
        crack_w2 = pbr._math(nt, "MULTIPLY", crack_w1, steep_mask, loc=(560, -620))
        crack_em = pbr._math(nt, "MULTIPLY", crack_w2, 9.5 if twilight else 5.2, loc=(700, -620))

        # Strong craggy rock bump on obsidian cliffs, finer matte ash drift bump on shelves
        bump_str = pbr._mix_float(nt, ash_mask, 0.96, 0.34, loc=(440, -320))
        bump_h = pbr._mix_float(nt, ash_mask, n_strata.outputs["Fac"], n_ash.outputs["Fac"], loc=(440, -440))
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (660, -340)
        bump.inputs["Distance"].default_value = 0.36
        nt.links.new(bump_str, bump.inputs["Strength"])
        nt.links.new(bump_h, bump.inputs["Height"])

        nt.links.new(final_col, bsdf.inputs["Base Color"])
        nt.links.new(final_rough, bsdf.inputs["Roughness"])
        pbr._set_input_if_exists(bsdf, "Emission Color", (1.00, 0.28, 0.03, 1.0))
        if "Emission Strength" in bsdf.inputs:
            nt.links.new(crack_em, bsdf.inputs["Emission Strength"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # 2. Glowing Crusted Black-Basalt Molten Magma Canal Shader (ZERO Voronoi tiles!)
    #    Domain-warped cooling dark obsidian crust plates split by blazing incandescent orange-amber
    #    molten lava rivers & fissures illuminating the underside of the heat-baffle bridges!
    magma_canal = bpy.data.materials.get(f"{pfx}_magma_canal")
    if magma_canal is None:
        magma_canal = bpy.data.materials.new(f"{pfx}_magma_canal")
        magma_canal.use_nodes = True
        nt = magma_canal.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (1180, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (840, 0)
        bsdf.inputs["Metallic"].default_value = 0.0
        pbr._set_input_if_exists(bsdf, "Coat Weight", 0.0)
        pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.28)

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-960, 120)

        # Stretch slightly along E-W canal current flow + domain-warp for organic ropy pahoehoe lava!
        map_flow = nt.nodes.new("ShaderNodeMapping")
        map_flow.location = (-760, 180)
        map_flow.inputs["Scale"].default_value = (0.018, 0.042, 0.025)
        nt.links.new(geom.outputs["Position"], map_flow.inputs["Vector"])

        n_warp = nt.nodes.new("ShaderNodeTexNoise")
        n_warp.location = (-540, 260)
        n_warp.inputs["Scale"].default_value = 1.0
        n_warp.inputs["Detail"].default_value = 6.0
        n_warp.inputs["Roughness"].default_value = 0.60
        nt.links.new(map_flow.outputs["Vector"], n_warp.inputs["Vector"])

        warp_sc = nt.nodes.new("ShaderNodeVectorMath")
        warp_sc.operation = "SCALE"
        warp_sc.location = (-320, 260)
        warp_sc.inputs["Scale"].default_value = 1.65
        nt.links.new(n_warp.outputs["Color"], warp_sc.inputs[0])

        pos_w = nt.nodes.new("ShaderNodeVectorMath")
        pos_w.operation = "ADD"
        pos_w.location = (-120, 180)
        nt.links.new(map_flow.outputs["Vector"], pos_w.inputs[0])
        nt.links.new(warp_sc.outputs["Vector"], pos_w.inputs[1])

        # Primary lava fissure river mask + secondary fine cracking network
        n_plate = nt.nodes.new("ShaderNodeTexNoise")
        n_plate.location = (60, 220)
        n_plate.inputs["Scale"].default_value = 2.4
        n_plate.inputs["Detail"].default_value = 8.0
        n_plate.inputs["Roughness"].default_value = 0.64
        nt.links.new(pos_w.outputs["Vector"], n_plate.inputs["Vector"])

        n_fine = nt.nodes.new("ShaderNodeTexNoise")
        n_fine.location = (60, -60)
        n_fine.inputs["Scale"].default_value = 7.2
        n_fine.inputs["Detail"].default_value = 6.0
        n_fine.inputs["Roughness"].default_value = 0.66
        nt.links.new(pos_w.outputs["Vector"], n_fine.inputs["Vector"])

        # Ridged molten fissure mask (`1 - |2 * n_plate - 1|`) creates sharp glowing lava seams between dark basalt crust!
        r_cent = pbr._math(nt, "SUBTRACT", pbr._math(nt, "MULTIPLY", n_plate.outputs["Fac"], 2.0, loc=(240, 220)), 1.0, loc=(360, 220))
        r_abs = pbr._math(nt, "ABSOLUTE", r_cent, loc=(480, 220))
        molten_fissure = pbr._map_range(nt, r_abs, 0.0, 0.30, 1.0, 0.0, loc=(600, 220), clamp=True)
        hot_core = pbr._map_range(nt, r_abs, 0.0, 0.11, 1.0, 0.0, loc=(600, 40), clamp=True)

        # Dark cooling basalt crust base color + incandescent red->orange->golden-amber molten core!
        crust_col = pbr._mix_rgba(nt, "MIX", n_fine.outputs["Fac"], (0.022, 0.020, 0.022), (0.068, 0.058, 0.056), loc=(420, -140))
        molten_col = pbr._mix_rgba(nt, "MIX", hot_core, (1.00, 0.24, 0.02), (1.00, 0.68, 0.14), loc=(420, -340))
        final_base = pbr._mix_rgba(nt, "MIX", molten_fissure, crust_col, (0.20, 0.05, 0.01), loc=(640, -140))
        final_rough = pbr._mix_float(nt, molten_fissure, 0.88, 0.35, loc=(640, -280))
        em_str = pbr._math(nt, "MULTIPLY", molten_fissure, 22.0 if twilight else 13.5, loc=(660, -420))

        # Craggy cooled crust bump
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (620, -560)
        bump.inputs["Strength"].default_value = 0.68
        bump.inputs["Distance"].default_value = 0.18
        nt.links.new(n_fine.outputs["Fac"], bump.inputs["Height"])

        nt.links.new(final_base, bsdf.inputs["Base Color"])
        nt.links.new(final_rough, bsdf.inputs["Roughness"])
        if "Emission Color" in bsdf.inputs:
            nt.links.new(molten_col, bsdf.inputs["Emission Color"])
        if "Emission Strength" in bsdf.inputs:
            nt.links.new(em_str, bsdf.inputs["Emission Strength"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # 3. 3D Sculpted Cooled Obsidian Lava-Crust Plate Materials (Matte Black Basalt Top + Ember Rim!)
    crust_top = make_simple_pbr_mat(f"{pfx}_crust_top", (0.042, 0.040, 0.044), metallic=0.04, roughness=0.88)
    crust_ember_rim = make_simple_pbr_mat(
        f"{pfx}_crust_ember_rim",
        (0.14, 0.04, 0.02),
        metallic=0.0,
        roughness=0.65,
        emission_rgb=(1.00, 0.30, 0.04),
        emission_strength=10.5 if twilight else 6.2,
    )
    slag_stream = pbr.get_emissive_material(f"{pfx}_slag_stream", (1.00, 0.38, 0.05), strength=24.0 if twilight else 15.0)

    # 4. Soft Multi-Sphere Volumetric Billowing Volcanic Heat-Haze & Smelter Plume Shader (ZERO cones!)
    #    Uses LayerWeight Facing edge-dissolve + 3D turbulent smoke noise + fiery molten-orange
    #    under-lighting at lower base fading into dark charcoal volcanic smelter plumes aloft!
    plume = bpy.data.materials.get(f"{pfx}_plume")
    if plume is None:
        plume = bpy.data.materials.new(f"{pfx}_plume")
        plume.use_nodes = True
        nt = plume.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (1080, 0)
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.location = (840, 0)
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        transp.location = (520, 220)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (460, -80)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.96
        pbr._set_input_if_exists(bsdf, "Coat Weight", 0.0)
        pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.06)

        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-860, -140)
        sep_obj = nt.nodes.new("ShaderNodeSeparateXYZ")
        sep_obj.location = (-620, -240)
        nt.links.new(tc.outputs["Object"], sep_obj.inputs["Vector"])

        # Soft Facing falloff so icosphere edges dissolve 100% invisibly!
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.location = (-620, 320)
        lw.inputs["Blend"].default_value = 0.45
        edge_inv = pbr._map_range(nt, lw.outputs["Facing"], 0.0, 0.74, 1.0, 0.0, loc=(-360, 320), clamp=True)
        edge_soft = pbr._math(nt, "POWER", edge_inv, 2.35, loc=(-140, 320), use_clamp=True)

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-860, 80)
        n_cloud = nt.nodes.new("ShaderNodeTexNoise")
        n_cloud.location = (-620, 80)
        n_cloud.inputs["Scale"].default_value = 0.34
        n_cloud.inputs["Detail"].default_value = 5.0
        n_cloud.inputs["Roughness"].default_value = 0.68
        nt.links.new(geom.outputs["Position"], n_cloud.inputs["Vector"])
        cloud_w = pbr._map_range(nt, n_cloud.outputs["Fac"], 0.28, 0.76, 0.18, 1.0, loc=(-360, 80), clamp=True)

        h_fade_top = pbr._map_range(nt, sep_obj.outputs["Z"], 10.0, 18.5, 1.0, 0.08, loc=(-360, -180), clamp=True)
        h_ember_base = pbr._map_range(nt, sep_obj.outputs["Z"], 0.0, 8.2, 1.0, 0.0, loc=(-360, -380), clamp=True)

        d1 = pbr._math(nt, "MULTIPLY", edge_soft, cloud_w, loc=(80, 240))
        d2 = pbr._math(nt, "MULTIPLY", d1, h_fade_top, loc=(260, 240))
        density = pbr._math(nt, "MULTIPLY", d2, 0.42 if twilight else 0.36, loc=(440, 240), use_clamp=True)

        # Fiery orange-amber under-lit base dissolving into smoky volcanic charcoal ash clouds aloft!
        plume_col = pbr._mix_rgba(nt, "MIX", h_ember_base, (0.22, 0.21, 0.22), (0.98, 0.46, 0.14), loc=(160, -60))
        em_str = pbr._math(nt, "MULTIPLY", h_ember_base, 4.8 if twilight else 1.85, loc=(160, -280))
        nt.links.new(plume_col, bsdf.inputs["Base Color"])
        pbr._set_input_if_exists(bsdf, "Emission Color", (1.00, 0.38, 0.06, 1.0))
        if "Emission Strength" in bsdf.inputs:
            nt.links.new(em_str, bsdf.inputs["Emission Strength"])

        nt.links.new(density, mix.inputs["Fac"])
        nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
        nt.links.new(bsdf.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    # 5. Curved Sintered-Basalt Foundry Promenades, Gunmetal Curbs & Orbital Ore-Launch Pads
    pavement_basalt = _zero_coat(
        pbr.get_layered_material(
            f"{pfx}_pavement_basalt", "concrete_brutalist",
            tint=(0.14, 0.145, 0.16), climate="volcanic", climate_amount=0.22,
            wealth=0.58, wear=0.44, uv_scale=0.55, triplanar=True,
            rough_bias=0.02, metallic_override=0.14, bump_strength=1.10,
        )
    )
    pavement_curb = _zero_coat(
        pbr.get_layered_material(
            f"{pfx}_pavement_curb", "brushed_titanium",
            tint=(0.28, 0.34, 0.44), climate="volcanic", climate_amount=0.18,
            wealth=0.70, wear=0.36, uv_scale=0.45, triplanar=True,
            rough_bias=0.04, metallic_override=0.68, bump_strength=0.80,
        )
    )
    pad_deck = _zero_coat(
        pbr.get_layered_material(
            f"{pfx}_pad_deck", "asphalt_pad",
            tint=(0.18, 0.19, 0.22), climate="volcanic", climate_amount=0.24,
            wealth=0.66, wear=0.42, uv_scale=0.36, triplanar=True,
            rough_bias=0.04, metallic_override=0.30, bump_strength=0.95,
        )
    )
    pad_amber = pbr.get_emissive_material(f"{pfx}_pad_amber", (1.00, 0.54, 0.12), strength=11.0 if twilight else 6.8)

    return {
        "basalt_caldera": basalt_caldera,
        "magma_canal": magma_canal,
        "crust_top": crust_top,
        "crust_ember_rim": crust_ember_rim,
        "slag_stream": slag_stream,
        "plume": plume,
        "pavement_basalt": pavement_basalt,
        "pavement_curb": pavement_curb,
        "pad_deck": pad_deck,
        "pad_amber": pad_amber,
    }


# ===========================================================================
# 2. Adaptive Curved Caldera Terrain, Molten Magma Canal & Hoist Systems
# ===========================================================================
def _adaptive_axis(v_min: float, v_focus_lo: float, v_focus_hi: float, v_max: float, n_lo: int, n_mid: int, n_hi: int) -> list[float]:
    pts: list[float] = []
    for i in range(n_lo):
        t = i / n_lo
        pts.append(v_min + (v_focus_lo - v_min) * (1.0 - (1.0 - t) ** 1.6))
    for i in range(n_mid):
        t = i / n_mid
        pts.append(v_focus_lo + (v_focus_hi - v_focus_lo) * t)
    for i in range(n_hi + 1):
        t = i / n_hi
        pts.append(v_focus_hi + (v_max - v_focus_hi) * (t ** 1.6))
    return pts


def _add_curved_ribbon(
    bm: bmesh.types.BMesh,
    xs: list[float],
    y_rel: float,
    z_top: float,
    half_width: float,
    thickness: float = 0.16,
    mat_idx: int = 0,
) -> None:
    if len(xs) < 2:
        return
    z_bot = z_top - thickness
    rings: list[tuple[Any, Any, Any, Any]] = []
    for x in xs:
        cy = tier_y_at(x, y_rel)
        rad = math.radians(caldera_curve_yaw_deg(x))
        nx, ny = -math.sin(rad), math.cos(rad)
        v_lb = bm.verts.new((x - nx * half_width, cy - ny * half_width, z_bot))
        v_rb = bm.verts.new((x + nx * half_width, cy + ny * half_width, z_bot))
        v_rt = bm.verts.new((x + nx * half_width, cy + ny * half_width, z_top))
        v_lt = bm.verts.new((x - nx * half_width, cy - ny * half_width, z_top))
        rings.append((v_lb, v_rb, v_rt, v_lt))
    for i in range(len(rings) - 1):
        a0, a1, a2, a3 = rings[i]
        b0, b1, b2, b3 = rings[i + 1]
        for quad in (
            (a3, a2, b2, b3),
            (a1, b1, b2, a2),
            (b0, a0, a3, b3),
        ):
            f = bm.faces.new(quad)
            f.material_index = mat_idx
            f.smooth = False


def build_cinder_volcanic_terrain(col: bpy.types.Collection, env_mats: dict[str, bpy.types.Material]) -> None:
    """Sculpts the high-res curved basalt caldera amphitheater, jagged rim peaks, glowing crusted
    molten magma canal, fractured obsidian crust plates, curved foundry promenades & 3 ore pads."""
    # 1. High-Res Adaptive Curved Basalt Caldera Amphitheater & Jagged Volcanic Rim Peaks
    xs = _adaptive_axis(-1680.0, -640.0, 640.0, 1680.0, n_lo=42, n_mid=180, n_hi=42)
    ys = _adaptive_axis(-1020.0, -350.0, 620.0, 1580.0, n_lo=34, n_mid=174, n_hi=48)
    nx, ny = len(xs) - 1, len(ys) - 1

    bm = bmesh.new()
    verts_grid: list[list[Any]] = []
    for vy in ys:
        row = []
        for vx in xs:
            vz = cinder_terrain_z(vx, vy)
            row.append(bm.verts.new((vx, vy, vz)))
        verts_grid.append(row)
    for iy in range(ny):
        for ix in range(nx):
            f = bm.faces.new((
                verts_grid[iy][ix],
                verts_grid[iy][ix + 1],
                verts_grid[iy + 1][ix + 1],
                verts_grid[iy + 1][ix],
            ))
            f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    t_mesh = bpy.data.meshes.new("Cinder_Volcanic_Caldera_Terrain")
    bm.to_mesh(t_mesh)
    bm.free()
    t_mesh.materials.append(env_mats["basalt_caldera"])
    col.objects.link(bpy.data.objects.new("Cinder_Volcanic_Caldera_Terrain", t_mesh))

    # 2. Blazing Crusted Molten Magma Canal & Outer Lava Basin Plane (`Z = MAGMA_CANAL_Z = -2.4 m`)
    bm_magma = bmesh.new()
    bmesh.ops.create_grid(
        bm_magma, x_segments=80, y_segments=56, size=1.0,
        matrix=Matrix.Translation((0.0, -490.0, MAGMA_CANAL_Z)) @ Matrix.Diagonal((1700.0, 880.0, 1.0, 1.0)),
    )
    m_mesh = bpy.data.meshes.new("Cinder_Molten_Magma_Canal")
    bm_magma.to_mesh(m_mesh)
    bm_magma.free()
    m_mesh.materials.append(env_mats["magma_canal"])
    col.objects.link(bpy.data.objects.new("Cinder_Molten_Magma_Canal", m_mesh))

    # 3. 3D Sculpted Cooled Obsidian Lava-Crust Plates & Basalt Slag Crags Floating in the Magma!
    rng_c = random.Random(202688)
    bm_crust = bmesh.new()

    def _add_crust_plate(cx: float, cy: float, z_bot: float, thickness: float, rx: float, ry: float, n_pts: int, jag: float = 0.30) -> None:
        ang0 = rng_c.uniform(0.0, math.tau)
        pts_2d: list[tuple[float, float]] = []
        for k in range(n_pts):
            a = ang0 + (math.tau * k) / n_pts + rng_c.uniform(-0.18, 0.18)
            r_sc = rng_c.uniform(1.0 - jag, 1.0 + jag)
            pts_2d.append((cx + math.cos(a) * rx * r_sc, cy + math.sin(a) * ry * r_sc))
        z_top = z_bot + thickness
        v_bot = [bm_crust.verts.new((px, py, z_bot)) for px, py in pts_2d]
        v_top = [
            bm_crust.verts.new((cx + (px - cx) * 0.90, cy + (py - cy) * 0.90, z_top))
            for px, py in pts_2d
        ]
        try:
            ft = bm_crust.faces.new(v_top)
            ft.material_index = 0
        except ValueError:
            return
        for k in range(n_pts):
            kn = (k + 1) % n_pts
            try:
                fs = bm_crust.faces.new((v_bot[k], v_bot[kn], v_top[kn], v_top[k]))
                fs.material_index = 1  # Glowing ember rim heating the basalt crust edges!
            except ValueError:
                pass

    # 3a. Crusted obsidian basalt slag plates drifting inside the 54m curved Molten Magma Canal!
    for i in range(64):
        fx = rng_c.uniform(-560.0, 560.0)
        # Leave blazing open molten channels directly under the 5 heat-baffle bridges!
        if any(abs(fx - bx) < 12.0 for bx in MAGMA_BRIDGE_XS):
            continue
        fy_rel = rng_c.uniform(MAGMA_CANAL_SOUTH_YREL + 7.0, MAGMA_CANAL_NORTH_YREL - 7.0)
        fy = tier_y_at(fx, fy_rel)
        rx = rng_c.uniform(4.5, 13.5)
        ry = rx * rng_c.uniform(0.45, 0.85)
        _add_crust_plate(fx, fy, MAGMA_CANAL_Z - 0.16, rng_c.uniform(0.32, 0.72), rx, ry, n_pts=rng_c.randint(6, 9), jag=0.32)

    # 3b. 110 Large irregular cooled basalt plates across the outer southern magma basin!
    for i in range(110):
        fx = rng_c.uniform(-860.0, 860.0)
        y_outer = tier_y_at(fx, -356.0)
        fy = rng_c.uniform(-960.0, min(-260.0, y_outer - 16.0))
        is_large = (i < 40)
        rx = rng_c.uniform(22.0, 50.0) if is_large else rng_c.uniform(7.5, 22.0)
        ry = rx * rng_c.uniform(0.45, 0.85)
        thick = rng_c.uniform(0.55, 1.35) if is_large else rng_c.uniform(0.32, 0.80)
        _add_crust_plate(fx, fy, MAGMA_CANAL_Z - 0.25, thick, rx, ry, n_pts=rng_c.randint(6, 10), jag=0.32)

    # 3c. 16 Jagged Obsidian Volcanic Sea-Stacks rising dramatically from the outer magma basin
    for _ in range(16):
        bx = rng_c.uniform(-760.0, 760.0)
        if abs(bx) < 95.0:
            bx += 155.0 if bx >= 0 else -155.0
        y_outer = tier_y_at(bx, -420.0)
        by = rng_c.uniform(-860.0, min(-380.0, y_outer))
        rad_b = rng_c.uniform(10.0, 22.0)
        h_b = rng_c.uniform(7.5, 19.0)
        n_b = rng_c.randint(6, 9)
        base_pts = []
        top_pts = []
        for k in range(n_b):
            a = (math.tau * k) / n_b + rng_c.uniform(-0.15, 0.15)
            r0 = rad_b * rng_c.uniform(0.75, 1.25)
            r1 = r0 * rng_c.uniform(0.18, 0.50)
            base_pts.append(bm_crust.verts.new((bx + math.cos(a) * r0, by + math.sin(a) * r0, MAGMA_CANAL_Z - 1.0)))
            top_pts.append(bm_crust.verts.new((bx + math.cos(a) * r1, by + math.sin(a) * r1, MAGMA_CANAL_Z + h_b * rng_c.uniform(0.65, 1.15))))
        apex = bm_crust.verts.new((bx + rng_c.uniform(-3.0, 3.0), by + rng_c.uniform(-3.0, 3.0), MAGMA_CANAL_Z + h_b * 1.22))
        for k in range(n_b):
            kn = (k + 1) % n_b
            f1 = bm_crust.faces.new((base_pts[k], base_pts[kn], top_pts[kn], top_pts[k]))
            f1.material_index = 0
            f2 = bm_crust.faces.new((top_pts[k], top_pts[kn], apex))
            f2.material_index = 0

    bmesh.ops.recalc_face_normals(bm_crust, faces=bm_crust.faces)
    crust_mesh = bpy.data.meshes.new("Cinder_Magma_Crust_Plates")
    bm_crust.to_mesh(crust_mesh)
    bm_crust.free()
    crust_mesh.materials.append(env_mats["crust_top"])
    crust_mesh.materials.append(env_mats["crust_ember_rim"])
    col.objects.link(bpy.data.objects.new("Cinder_Magma_Crust_Plates", crust_mesh))

    # 4. Curved Sintered-Basalt Foundry Promenades & Plazas across all 3 volcanic tiers!
    bm_pav = bmesh.new()
    xs_t1 = [float(x) for x in range(-440, 441, 16)]
    xs_t2 = [float(x) for x in range(-420, 421, 14)]
    xs_t3 = [float(x) for x in range(-320, 221, 16)]
    _add_curved_ribbon(bm_pav, xs_t1, TIER1_AVE_YREL, TIER1_Z + 0.08, half_width=7.6, thickness=0.18, mat_idx=0)
    _add_curved_ribbon(bm_pav, xs_t2, TIER2_AVE_YREL, TIER2_Z + 0.08, half_width=8.2, thickness=0.18, mat_idx=0)
    _add_curved_ribbon(bm_pav, xs_t3, TIER3_AVE_YREL, TIER3_Z + 0.08, half_width=8.4, thickness=0.18, mat_idx=0)
    # South outer magma-canal basalt levee promenade
    _add_curved_ribbon(bm_pav, [float(x) for x in range(-360, 361, 16)], -304.0, TIER1_Z + 0.08, half_width=6.2, thickness=0.18, mat_idx=0)
    # Blued-titanium armored curbs flanking Tier 2 Ash-Veil Market Arcade!
    for curb_off in (-6.6, +6.6):
        _add_curved_ribbon(bm_pav, [float(x) for x in range(-165, 166, 10)], TIER2_AVE_YREL + curb_off, TIER2_Z + 0.11, half_width=0.55, thickness=0.14, mat_idx=1)
    # Glowing hazard-amber thermal floor grate runners inside the Ash-Veil Market Arcade!
    for glow_off in (-1.35, +1.35):
        _add_curved_ribbon(bm_pav, [float(x) for x in range(-152, 153, 8)], TIER2_AVE_YREL + glow_off, TIER2_Z + 0.095, half_width=0.14, thickness=0.06, mat_idx=2)

    # Central N-S Tier 2 Arcade Spine + Skylight Plaza + Obsidian Command Citadel Forecourt Plaza
    for cx, cy, cz, sx, sy, m_i in (
        (0.0, tier_y_at(0.0, TIER2_AVE_YREL), TIER2_Z + 0.09, 34.0, 32.0, 0),
        (0.0, tier_y_at(0.0, 88.0), TIER2_Z + 0.085, 13.5, 178.0, 0),
        (0.0, tier_y_at(0.0, 292.0), TIER3_Z + 0.09, 98.0, 90.0, 0),
    ):
        res = bmesh.ops.create_cube(
            bm_pav, size=1.0,
            matrix=Matrix.Translation((cx, cy, cz - 0.08)) @ Matrix.Diagonal((sx, sy, 0.18, 1.0)),
        )
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = m_i

    bmesh.ops.recalc_face_normals(bm_pav, faces=bm_pav.faces)
    pav_mesh = bpy.data.meshes.new("Cinder_Curved_Foundry_Promenades")
    bm_pav.to_mesh(pav_mesh)
    bm_pav.free()
    pav_mesh.materials.append(env_mats["pavement_basalt"])
    pav_mesh.materials.append(env_mats["pavement_curb"])
    pav_mesh.materials.append(env_mats["pad_amber"])
    col.objects.link(bpy.data.objects.new("Cinder_Curved_Foundry_Promenades", pav_mesh))

    # 5. 3 Cleared Upper-Tier Orbital Ore-Launch Starport Landing Pads (ZERO helicopter 'H'!)
    for pad in STARPORT_PADS:
        cx, cy, cz = pad["centre"]
        pw, pd = pad["size_m"]
        bm_p = bmesh.new()
        bmesh.ops.create_cone(
            bm_p, cap_ends=True, cap_tris=False, segments=8,
            radius1=pw * 0.54, radius2=pw * 0.50, depth=0.60,
            matrix=Matrix.Translation((cx, cy, cz + 0.25)) @ Euler((0, 0, math.pi / 8), "XYZ").to_matrix().to_4x4(),
        )
        pm = bpy.data.meshes.new(f"PadDeck_{pad['name']}")
        bm_p.to_mesh(pm)
        bm_p.free()
        pm.materials.append(env_mats["pad_deck"])
        col.objects.link(bpy.data.objects.new(pm.name, pm))

        bm_a = bmesh.new()
        for ang_deg in range(0, 360, 45):
            rad = math.radians(ang_deg)
            rx = cx + math.cos(rad) * (pw * 0.44)
            ry = cy + math.sin(rad) * (pd * 0.44)
            bmesh.ops.create_cube(
                bm_a, size=1.0,
                matrix=Matrix.Translation((rx, ry, cz + 0.58))
                @ Euler((0, 0, rad + math.pi * 0.5), "XYZ").to_matrix().to_4x4()
                @ Matrix.Diagonal((pw * 0.24, 0.55, 0.14, 1.0)),
            )
        am = bpy.data.meshes.new(f"PadGlow_{pad['name']}")
        bm_a.to_mesh(am)
        bm_a.free()
        am.materials.append(env_mats["pad_amber"])
        col.objects.link(bpy.data.objects.new(am.name, am))


def build_cliffside_hoist_and_slag_systems(
    col: bpy.types.Collection,
    site: dict[str, Any],
    cf_mats: dict[str, bpy.types.Material],
    env_mats: dict[str, bpy.types.Material],
) -> int:
    """Builds REAL cliffside heavy freight hoist trestle rails, tensioned haulage cables, armored
    mid-climb ore hoist cages, inclined glowing slag-pouring pipelines AND slag-pouring crane
    spouts trickling molten slag into the curved Magma Canal!"""
    slot_keys = [
        "cf_obsidian_basalt",
        "cf_forged_gunmetal",
        "cf_dark_frame",
        "cf_blued_titanium",
        "cf_oxidized_iron",
        "cf_brass_manifold",
        "cf_armored_glass",
        "cf_glow_warm_win",
        "cf_glow_amber",
        "cf_glow_magma",
    ]
    slot_idx = {k: i for i, k in enumerate(slot_keys)}

    bm = bmesh.new()

    def _add_beam(p0: Vector, p1: Vector, w: float, h: float, mat_key: str) -> None:
        vec = p1 - p0
        length = vec.length
        if length < 1e-3:
            return
        mid = (p0 + p1) * 0.5
        up_axis = "Y" if abs(vec.normalized().z) > 0.96 else "Z"
        rot = vec.to_track_quat("X", up_axis).to_matrix().to_4x4()
        mat_x = Matrix.Translation(mid) @ rot @ Matrix.Diagonal((length, w, h, 1.0))
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat_x)
        mi = slot_idx[mat_key]
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = mi

    def _add_box(center: Vector, size: tuple[float, float, float], yaw_rad: float, mat_key: str) -> None:
        mat_x = (
            Matrix.Translation(center)
            @ Euler((0.0, 0.0, yaw_rad), "XYZ").to_matrix().to_4x4()
            @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
        )
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat_x)
        mi = slot_idx[mat_key]
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = mi

    span_count = 0
    for ev in site.get("elevators", []):
        if ev.get("domain") != "foundry_hoist":
            continue
        for s_idx, span in enumerate(ev.get("cliff_spans", [])):
            p0 = Vector(span["from"])
            p1 = Vector(span["to"])
            yaw_rad = math.radians(float(span.get("yaw_deg", 0.0)))
            right = Vector((math.cos(yaw_rad), math.sin(yaw_rad), 0.0))

            # 1. Twin heavy forged-gunmetal inclined hoist rails climbing the basalt cliff!
            for side in (-1.75, +1.75):
                _add_beam(p0 + right * side + Vector((0, 0, 0.8)), p1 + right * side + Vector((0, 0, 0.8)), 0.48, 0.72, "cf_forged_gunmetal")
                _add_beam(p0 + right * (side * 1.48) + Vector((0, 0, 1.7)), p1 + right * (side * 1.48) + Vector((0, 0, 1.7)), 0.16, 0.20, "cf_dark_frame")

            # 2. Heavy cast-steel cross-ties + X-braced A-frame basalt cliff trestle piers
            n_ties = 14
            for ti in range(n_ties + 1):
                frac = ti / n_ties
                pt = p0.lerp(p1, frac) + Vector((0, 0, 0.55))
                _add_beam(pt - right * 2.5, pt + right * 2.5, 0.38, 0.30, "cf_dark_frame")
                if ti in (3, 6, 9, 11):
                    for side in (-1.75, +1.75):
                        leg_top = pt + right * side
                        leg_bot = leg_top - Vector((0, 0, 11.5)) + right * (side * 0.25)
                        _add_beam(leg_top, leg_bot, 0.64, 0.64, "cf_obsidian_basalt")
                    _add_beam(pt - right * 1.75, pt + right * 1.75 - Vector((0, 0, 5.5)), 0.24, 0.24, "cf_dark_frame")
                    _add_beam(pt + right * 1.75, pt - right * 1.75 - Vector((0, 0, 5.5)), 0.24, 0.24, "cf_dark_frame")

            # 3. 4 Heavy tensioned overhead steel haulage cables with realistic catenary sag!
            c0_hi = p0 + Vector((0, 0, 20.0))
            c1_hi = p1 + Vector((0, 0, 5.4))
            n_cat = 10
            for side in (-1.35, +1.35, -0.36, +0.36):
                is_main = abs(side) > 0.8
                thick = 0.16 if is_main else 0.10
                sag_amp = 1.40 if is_main else 0.90
                for ci in range(n_cat):
                    f0 = ci / n_cat
                    f1 = (ci + 1) / n_cat
                    q0 = c0_hi.lerp(c1_hi, f0) + right * side - Vector((0, 0, sag_amp * 4.0 * f0 * (1.0 - f0)))
                    q1 = c0_hi.lerp(c1_hi, f1) + right * side - Vector((0, 0, sag_amp * 4.0 * f1 * (1.0 - f1)))
                    _add_beam(q0, q1, thick, thick, "cf_dark_frame")

            # 4. Twin inclined molten-slag chutes & insulated ore cliff-riser pipes flanking the hoist!
            for r_off, mk_pipe in ((3.2, "cf_oxidized_iron"), (4.0, "cf_brass_manifold")):
                _add_beam(p0 + right * r_off + Vector((0, 0, 1.3)), p1 + right * r_off + Vector((0, 0, 1.3)), 0.42, 0.42, mk_pipe)
            # Glowing molten slag-trough slit running beside the inclined hoist trestle!
            _add_beam(p0 + right * 3.6 + Vector((0, 0, 1.65)), p1 + right * 3.6 + Vector((0, 0, 1.65)), 0.16, 0.12, "cf_glow_magma")

            # 5. Heavy Armored Freight Hoist Cage climbing cleanly mid-span along the basalt cliff!
            t_cab = 0.46 if s_idx == 0 else 0.56
            cab_track = p0.lerp(p1, t_cab) + Vector((0, 0, 1.30))
            cab_cable = c0_hi.lerp(c1_hi, t_cab) - Vector((0, 0, 1.40 * 4.0 * t_cab * (1.0 - t_cab)))
            bogie_ctr = cab_track + Vector((0, 0, 0.85))
            cab_ctr = cab_track + Vector((0, 0, 2.85))
            _add_box(bogie_ctr, (3.9, 4.6, 0.80), yaw_rad, "cf_dark_frame")
            _add_box(cab_ctr - Vector((0, 0, 1.45)), (4.8, 5.4, 0.48), yaw_rad, "cf_forged_gunmetal")
            _add_box(cab_ctr + Vector((0, 0, 1.55)), (4.9, 5.5, 0.48), yaw_rad, "cf_blued_titanium")
            _add_box(cab_ctr, (4.40, 5.05, 2.55), yaw_rad, "cf_armored_glass")
            _add_box(cab_ctr, (3.65, 4.25, 2.00), yaw_rad, "cf_glow_warm_win")
            for sx in (-2.20, +2.20):
                for sy in (-2.55, +2.55):
                    off_v = right * sx + Vector((-math.sin(yaw_rad), math.cos(yaw_rad), 0.0)) * sy
                    _add_box(cab_ctr + off_v, (0.34, 0.34, 2.80), yaw_rad, "cf_dark_frame")
            _add_box(cab_ctr - Vector((0, 0, 1.10)), (4.88, 5.56, 0.18), yaw_rad, "cf_glow_amber")
            _add_box(cab_ctr + Vector((0, 0, 1.22)), (4.88, 5.56, 0.16), yaw_rad, "cf_glow_amber")

            # Articulated overhead steel hoist yoke linking cage roof to diagonal haulage cables!
            roof_top = cab_ctr + Vector((0, 0, 1.75))
            for side in (-1.35, +1.35):
                _add_beam(roof_top + right * (side * 0.72), cab_cable + right * side, 0.28, 0.28, "cf_forged_gunmetal")
            _add_box(cab_cable, (3.4, 1.9, 0.62), yaw_rad, "cf_brass_manifold")
            span_count += 1

    # 6. Overhanging Slag-Pouring Crane Piers & Molten Slag Cascades along the Curved Magma Canal!
    bm_slag = bmesh.new()
    for sx in (-175.0, -55.0, +55.0, +175.0, +305.0, +385.0):
        cyaw = caldera_curve_yaw_deg(sx)
        rad = math.radians(cyaw)
        nx, ny = -math.sin(rad), math.cos(rad)  # North normal
        base_y = tier_y_at(sx, MAGMA_CANAL_NORTH_YREL + 3.0)
        p_base = Vector((sx, base_y, TIER1_Z + 0.5))
        p_top = p_base + Vector((0.0, 0.0, 9.5))
        p_tip = p_top - Vector((nx * 10.5, ny * 10.5, 1.2))
        _add_beam(p_base, p_top, 1.35, 1.35, "cf_forged_gunmetal")
        _add_beam(p_top, p_tip, 1.10, 1.20, "cf_oxidized_iron")
        _add_beam(p_base + Vector((0, 0, 2.5)), p_tip + Vector((nx * 2.0, ny * 2.0, 0.0)), 0.50, 0.50, "cf_dark_frame")
        # Glowing molten slag cascade pouring straight down into the curved Magma Canal!
        pour_mid = Vector((p_tip.x, p_tip.y, 0.5 * (p_tip.z + MAGMA_CANAL_Z)))
        pour_h = max(1.0, p_tip.z - MAGMA_CANAL_Z)
        bmesh.ops.create_cone(
            bm_slag, cap_ends=True, cap_tris=False, segments=10,
            radius1=0.62, radius2=0.32, depth=pour_h,
            matrix=Matrix.Translation(pour_mid),
        )
        # Splash glow halo where molten slag meets the canal surface
        bmesh.ops.create_cone(
            bm_slag, cap_ends=True, cap_tris=False, segments=12,
            radius1=2.6, radius2=1.2, depth=0.35,
            matrix=Matrix.Translation((p_tip.x, p_tip.y, MAGMA_CANAL_Z + 0.14)),
        )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    h_mesh = bpy.data.meshes.new("Cinder_Cliffside_Hoists_And_Slag_Piers")
    bm.to_mesh(h_mesh)
    bm.free()
    for sk in slot_keys:
        h_mesh.materials.append(cf_mats[sk])
    h_mesh["mk_slot_keys"] = json.dumps(slot_keys)
    col.objects.link(bpy.data.objects.new("Cinder_Cliffside_Hoists_And_Slag_Piers", h_mesh))

    bmesh.ops.recalc_face_normals(bm_slag, faces=bm_slag.faces)
    s_mesh = bpy.data.meshes.new("Cinder_Molten_Slag_Cascades")
    bm_slag.to_mesh(s_mesh)
    bm_slag.free()
    s_mesh.materials.append(env_mats["slag_stream"])
    col.objects.link(bpy.data.objects.new("Cinder_Molten_Slag_Cascades", s_mesh))
    return span_count


# ===========================================================================
# 3. 100% Real Multi-Kit GLB Importer (ZERO Grey Cube Fallbacks!)
# ===========================================================================
def build_glb_path_index() -> dict[str, str]:
    """Builds a complete `part_id -> absolute .glb path` index from `modular_master_registry.json`,
    all priority kit directories, and a recursive scan of `SourceAssets/generated/loc_kit/`."""
    index: dict[str, str] = {}

    if os.path.isfile(MASTER_REGISTRY_JSON):
        try:
            reg = json.loads(Path(MASTER_REGISTRY_JSON).read_text(encoding="utf-8"))
            for kit in reg.get("modular_kits", []):
                dn = str(kit.get("dir_name", "")).strip()
                if not dn:
                    continue
                kdir = os.path.join(LOC_KIT_DIR, dn)
                for p in kit.get("parts", []):
                    pid = str(p.get("id") or p.get("part_id") or "").strip()
                    if not pid:
                        continue
                    cand = os.path.join(kdir, f"{pid}.glb")
                    if os.path.isfile(cand):
                        index[pid] = cand
        except Exception:
            pass

    for dn in PRIORITY_KIT_DIRS:
        kdir = os.path.join(LOC_KIT_DIR, dn)
        if not os.path.isdir(kdir):
            continue
        for fn in os.listdir(kdir):
            if fn.endswith(".glb"):
                pid = fn[:-4]
                index.setdefault(pid, os.path.join(kdir, fn))

    if os.path.isdir(LOC_KIT_DIR):
        for p in Path(LOC_KIT_DIR).rglob("*.glb"):
            index.setdefault(p.stem, str(p))

    return index


def _remap_glb_material_key(mat_name: str, part_id: str, slot_idx: int) -> str:
    """Maps any imported GLB material slot onto our volcanic-foundry `cf_*` PBR material library
    so every imported micro_kit / groundworks / streetscape mesh matches Cinder seamlessly!"""
    ml = mat_name.lower()
    pl = part_id.lower()

    if any(t in ml for t in ("lava", "magma", "furnace", "accent_red")):
        return "cf_glow_magma"
    if any(t in ml for t in ("amber", "strobe", "lantern", "signage", "neon", "emi_amber", "teal", "cyan", "holo", "screen", "nav", "ui_")):
        return "cf_glow_amber"
    if any(t in ml for t in ("warm_led", "emi_warm", "glow", "emissive", "light")):
        return "cf_glow_warm_win"
    if any(t in ml for t in ("glass", "pano", "window", "solar_pv")):
        return "cf_armored_glass"
    if any(t in ml for t in ("brass", "bronze", "copper", "champagne", "gold", "cedar", "walnut", "wood", "terracotta")):
        return "cf_brass_manifold"
    if any(t in ml for t in ("basalt", "retaining", "concrete", "plinth", "travertine", "curb", "stone")):
        return "cf_obsidian_basalt"
    if any(t in ml for t in ("grate", "trench", "drain", "deck")):
        return "cf_furnace_grate"
    if any(t in ml for t in ("slate", "silver", "titanium", "ti_", "chrome", "white", "ceramic")):
        return "cf_blued_titanium"
    if any(t in ml for t in ("rust", "corrugated", "grime")):
        return "cf_slag_shanty"
    if any(t in ml for t in ("dark", "iron", "gunmetal", "seam", "frame", "black")):
        return "cf_dark_frame"

    if pl.startswith("mku_"):
        cycle = ("cf_slag_shanty", "cf_dark_frame", "cf_oxidized_iron", "cf_glow_amber")
        return cycle[slot_idx % len(cycle)]
    if pl.startswith("mkhs_"):
        cycle = ("cf_blued_titanium", "cf_brass_manifold", "cf_armored_glass", "cf_glow_amber")
        return cycle[slot_idx % len(cycle)]
    if pl.startswith("mktr_"):
        cycle = ("cf_forged_gunmetal", "cf_dark_frame", "cf_armored_glass", "cf_glow_amber")
        return cycle[slot_idx % len(cycle)]
    if pl.startswith("gw_"):
        return "cf_obsidian_basalt" if slot_idx % 2 == 0 else "cf_forged_gunmetal"
    if "bollard" in pl or "floodlight" in pl:
        return ("cf_dark_frame", "cf_forged_gunmetal", "cf_glow_amber")[slot_idx % 3]
    cycle_def = ("cf_forged_gunmetal", "cf_dark_frame", "cf_blued_titanium", "cf_brass_manifold")
    return cycle_def[slot_idx % len(cycle_def)]


def import_real_glb_mesh(
    part_id: str,
    glb_path: str,
    cf_mats_day: dict[str, bpy.types.Material],
) -> bpy.types.Mesh | None:
    """Imports a real `.glb` asset cleanly into ONE baked local-origin multi-material `bpy.types.Mesh`
    with `Coat Weight = 0.0` and `mk_slot_keys` tagged for live Day/Twilight material switching."""
    if not os.path.isfile(glb_path):
        return None
    before_objs = set(bpy.data.objects)
    before_meshes = set(bpy.data.meshes)
    before_mats = set(bpy.data.materials)

    try:
        bpy.ops.import_scene.gltf(filepath=glb_path)
    except Exception as exc:
        print(f"[preview_cinder_obsidian] WARN: Failed to import GLB {glb_path}: {exc}", flush=True)
        return None

    bpy.context.view_layer.update()
    new_objs = [o for o in bpy.data.objects if o not in before_objs]
    mesh_objs = [o for o in new_objs if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0]
    if not mesh_objs:
        for o in new_objs:
            bpy.data.objects.remove(o, do_unlink=True)
        return None

    baked_objs: list[bpy.types.Object] = []
    for obj_i, o in enumerate(mesh_objs):
        m_copy = o.data.copy()
        m_copy.transform(o.matrix_world)
        m_copy.update()
        orig_mats = list(m_copy.materials)
        m_copy.materials.clear()
        if not orig_mats:
            sk = _remap_glb_material_key("", part_id, obj_i)
            m_copy.materials.append(cf_mats_day[sk])
        else:
            for si, mat in enumerate(orig_mats):
                mname = mat.name if mat is not None else ""
                sk = _remap_glb_material_key(mname, part_id, si + obj_i)
                m_copy.materials.append(cf_mats_day[sk])
        bo = bpy.data.objects.new(f"__imp_{part_id}_{obj_i}", m_copy)
        bpy.context.scene.collection.objects.link(bo)
        baked_objs.append(bo)

    for o in new_objs:
        if o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)

    bpy.ops.object.select_all(action="DESELECT")
    for bo in baked_objs:
        bo.select_set(True)
    bpy.context.view_layer.objects.active = baked_objs[0]
    if len(baked_objs) > 1:
        bpy.ops.object.join()

    joined_obj = bpy.context.view_layer.objects.active
    final_mesh = joined_obj.data
    final_mesh.name = f"GLB_{part_id}"
    final_mesh.use_fake_user = True

    mat_to_key = {m: k for k, m in cf_mats_day.items()}
    final_slot_keys = [mat_to_key.get(m, "cf_forged_gunmetal") for m in final_mesh.materials]
    final_mesh["mk_slot_keys"] = json.dumps(final_slot_keys)
    for m in final_mesh.materials:
        _zero_coat(m)

    bpy.data.objects.remove(joined_obj, do_unlink=True)

    for m in list(bpy.data.meshes):
        if m not in before_meshes and m != final_mesh and m.users == 0:
            bpy.data.meshes.remove(m)
    for mat in list(bpy.data.materials):
        if mat not in before_mats and mat.users == 0:
            bpy.data.materials.remove(mat)

    return final_mesh


# ===========================================================================
# 4. Multi-Sphere Soft Volumetric Billowing Volcanic Smelter & Heat-Haze Plumes
# ===========================================================================
def build_billowing_plume_variants(env_mats: dict[str, bpy.types.Material]) -> list[bpy.types.Mesh]:
    """Builds 3 distinct organic multi-sphere billowing volcanic smelter plume meshes (ZERO cones!).

    Each plume consists of 6 overlapping organically vertex-displaced icospheres expanding &
    drifting downwind (`+X`, `-Y`) so the Fresnel-faded shader dissolves into authentic smoky
    volcanic plumes under-lit by fiery magma glow!
    """
    variants: list[bpy.types.Mesh] = []
    puff_profiles = [
        [
            (0.9,  1.15, 0.00,  0.00, 1.04),
            (3.0,  1.85, 0.85, -0.35, 0.96),
            (5.8,  2.65, 2.20, -0.90, 0.92),
            (9.2,  3.50, 4.00, -1.55, 0.88),
            (13.0, 4.30, 6.20, -2.25, 0.84),
            (17.0, 5.05, 8.90, -3.10, 0.78),
        ],
        [
            (0.8,  1.05, 0.00,  0.00, 1.06),
            (2.8,  1.72, 0.65, -0.48, 0.95),
            (5.4,  2.55, 1.80, -1.15, 0.90),
            (8.6,  3.40, 3.50, -1.95, 0.86),
            (12.2, 4.15, 5.60, -2.80, 0.82),
            (16.2, 4.85, 8.10, -3.75, 0.76),
        ],
        [
            (1.0,  1.20, 0.00,  0.00, 1.02),
            (3.2,  1.92, 1.00, -0.25, 0.94),
            (6.2,  2.78, 2.55, -0.70, 0.90),
            (9.8,  3.65, 4.55, -1.25, 0.85),
            (13.6, 4.45, 7.00, -1.90, 0.82),
            (17.8, 5.20, 9.80, -2.65, 0.76),
        ],
    ]

    for vi, puffs in enumerate(puff_profiles):
        bm = bmesh.new()
        for pi, (pz, rad, dx, dy, zsq) in enumerate(puffs):
            res = bmesh.ops.create_icosphere(
                bm, subdivisions=3, radius=rad,
                matrix=Matrix.Translation((dx, dy, pz)) @ Matrix.Diagonal((1.08, 0.96, zsq, 1.0)),
            )
            ph = (vi + 1) * 2.3 + pi * 1.41
            for v in res["verts"]:
                co = v.co
                wobble = (
                    0.14 * math.sin(co.x * 0.92 + ph) * math.cos(co.y * 0.86 - ph)
                    + 0.09 * math.sin(co.z * 1.12 + co.x * 0.68)
                )
                d_vec = co - Vector((dx, dy, pz))
                v.co = Vector((dx, dy, pz)) + d_vec * (1.0 + wobble)
        for f in bm.faces:
            f.smooth = True
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        m = bpy.data.meshes.new(f"Cinder_Smelter_Plume_{vi}")
        bm.to_mesh(m)
        bm.free()
        m.materials.append(env_mats["plume"])
        m.use_fake_user = True
        variants.append(m)
    return variants


# ===========================================================================
# 5. Scene Composition, Volcanic Atmosphere Lighting & Cycles OptiX Rendering
# ===========================================================================
def add_light(
    col: bpy.types.Collection,
    name: str,
    ltype: str,
    loc: tuple[float, float, float],
    *,
    energy: float,
    color: tuple[float, float, float],
    target: tuple[float, float, float] | None = None,
    size: float = 2.0,
    angle_deg: float = 1.6,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name=name, type=ltype)
    ldata.energy = float(energy)
    ldata.color = color
    if ltype == "SUN":
        ldata.angle = math.radians(angle_deg)
    elif ltype == "POINT":
        ldata.shadow_soft_size = float(size)
    obj = bpy.data.objects.new(name, ldata)
    col.objects.link(obj)
    obj.location = Vector(loc)
    if target is not None:
        direction = Vector(target) - Vector(loc)
        obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return obj


def setup_cinder_sky_and_lights(scene: bpy.types.Scene, col_lights: bpy.types.Collection, *, twilight: bool) -> None:
    for obj in list(col_lights.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("Cinder_Volcanic_Sky")
        scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    elev = pbr._map_range(nt, sep.outputs["Z"], 0.0, 0.56, 0.0, 1.0, clamp=True)

    if not twilight:
        # Smoky sulfurous amber volcanic haze horizon fading into storm-slate overcast zenith!
        n_sky = nt.nodes.new("ShaderNodeTexNoise")
        n_sky.inputs["Scale"].default_value = 3.2
        n_sky.inputs["Detail"].default_value = 5.0
        nt.links.new(tc.outputs["Generated"], n_sky.inputs["Vector"])
        cloud_w = pbr._map_range(nt, n_sky.outputs["Fac"], 0.36, 0.72, 0.0, 0.34, clamp=True)
        sky_base = pbr._mix_rgba(nt, "MIX", elev, (0.64, 0.36, 0.22), (0.14, 0.17, 0.23))
        sky_col = pbr._mix_rgba(nt, "MIX", cloud_w, sky_base, (0.34, 0.26, 0.24))
        bg.inputs["Strength"].default_value = 0.92
        nt.links.new(sky_col, bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

        # Dramatic raking low-angle fiery amber-gold sun carving silhouettes across dark basalt cliffs & fins!
        add_light(col_lights, "Cinder_Volcanic_Sun", "SUN", (-780.0, -860.0, 340.0), energy=4.6, color=(1.00, 0.76, 0.48), target=(0.0, 140.0, 26.0), angle_deg=1.6)
        # Cool ash-slate sky bounce fill so dark obsidian basalt reads crisp 3D relief (never black silhouettes!)
        add_light(col_lights, "Cinder_Ash_SkyFill", "SUN", (+600.0, -620.0, 380.0), energy=0.78, color=(0.56, 0.66, 0.84), target=(0.0, 140.0, 22.0), angle_deg=18.0)
    else:
        # Dramatic volcanic twilight: glowing crimson-ember caldera horizon -> deep smoky indigo night zenith!
        n_ash = nt.nodes.new("ShaderNodeTexNoise")
        n_ash.inputs["Scale"].default_value = 4.0
        n_ash.inputs["Detail"].default_value = 5.0
        nt.links.new(tc.outputs["Generated"], n_ash.inputs["Vector"])
        ember_band = pbr._map_range(nt, sep.outputs["Z"], 0.0, 0.28, 1.0, 0.0, clamp=True)
        ember_cloud = pbr._math(nt, "MULTIPLY", ember_band, pbr._map_range(nt, n_ash.outputs["Fac"], 0.38, 0.74, 0.2, 0.85, clamp=True), use_clamp=True)
        twi_base = pbr._mix_rgba(nt, "MIX", elev, (0.58, 0.18, 0.08), (0.03, 0.04, 0.08))
        twi_col = pbr._mix_rgba(nt, "MIX", ember_cloud, twi_base, (0.94, 0.34, 0.10))
        bg.inputs["Strength"].default_value = 0.68
        nt.links.new(twi_col, bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

        add_light(col_lights, "Cinder_Twilight_Rim", "SUN", (-920.0, -540.0, 175.0), energy=1.65, color=(1.00, 0.44, 0.16), target=(0.0, 160.0, 30.0), angle_deg=2.4)
        add_light(col_lights, "Cinder_Caldera_MoonFill", "SUN", (0.0, 900.0, 520.0), energy=0.44, color=(0.38, 0.48, 0.68), target=(0.0, 120.0, 20.0), angle_deg=20.0)

    # Practical glowing magma-canal uplights, foundry market heaters, hoist lights & radiator glow!
    mult = 2.4 if twilight else 1.0
    for bx in MAGMA_BRIDGE_XS:
        add_light(col_lights, f"Magma_Canal_Bounce_{int(bx)}", "POINT", (bx, tier_y_at(bx, -267.0), MAGMA_CANAL_Z + 3.5), energy=56000.0 * mult, color=(1.00, 0.34, 0.05), size=8.0)
    for ax in (-120.0, -80.0, -45.0, -18.0, 0.0, 18.0, 45.0, 80.0, 120.0):
        add_light(col_lights, f"AshMarket_Warm_{int(ax)}", "POINT", (ax, tier_y_at(ax, TIER2_AVE_YREL), TIER2_Z + 7.4), energy=28000.0 * mult, color=(1.00, 0.56, 0.16), size=2.4)
    add_light(col_lights, "CommandSpire_Warm", "POINT", (0.0, tier_y_at(0.0, 330.0), TIER3_Z + 11.0), energy=46000.0 * mult, color=(1.00, 0.64, 0.24), size=3.8)
    add_light(col_lights, "Radiator_Array_Glow", "POINT", (0.0, tier_y_at(0.0, 392.0), TIER3_Z + 26.0), energy=52000.0 * mult, color=(1.00, 0.38, 0.08), size=5.0)
    add_light(col_lights, "Hoist_Mid_Glow", "POINT", (0.0, tier_y_at(0.0, -32.0), TIER1_Z + 11.5), energy=36000.0 * mult, color=(1.00, 0.54, 0.16), size=2.8)
    add_light(col_lights, "SmelterRow_Furnace", "POINT", (328.0, tier_y_at(328.0, -150.0), TIER1_Z + 15.0), energy=60000.0 * mult, color=(1.00, 0.36, 0.06), size=5.0)
    for pad in STARPORT_PADS:
        px, py, pz = pad["centre"]
        add_light(col_lights, f"Starport_{pad['name']}", "POINT", (px, py, pz + 13.0), energy=34000.0 * mult, color=(1.00, 0.58, 0.18), size=4.0)


def compose_obsidian_forge_scene(scene: bpy.types.Scene) -> dict[str, Any]:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(scene.collection.children):
        scene.collection.children.unlink(col)

    col_env = bpy.data.collections.new("CF_VolcanicEnvironment")
    col_hoist = bpy.data.collections.new("CF_CliffsideHoists")
    col_city = bpy.data.collections.new("CF_ObsidianForgeCity")
    col_plume = bpy.data.collections.new("CF_VolcanicPlumes")
    col_lights = bpy.data.collections.new("CF_Lights")
    for c in (col_env, col_hoist, col_city, col_plume, col_lights):
        scene.collection.children.link(c)

    site = json.loads(Path(SITE_JSON).read_text(encoding="utf-8"))
    part_ids: list[str] = site["block_part_ids"]

    env_mats_day = build_cinder_environment_materials(twilight=False)
    env_mats_twi = build_cinder_environment_materials(twilight=True)
    build_cinder_volcanic_terrain(col_env, env_mats_day)

    # 1. Build all 16 bespoke `cf_*` volcanic-foundry PBR meshes live in-memory!
    cf_mats_day = cfk.build_cf_materials(twilight=False)
    cf_mats_twi = cfk.build_cf_materials(twilight=True)
    mesh_cache, _kit_man = cfk.build_cinder_foundry_cache(cf_mats_day, verbose=True)

    # 2. Load 100% REAL `.glb` meshes for ALL non-`cf_*` part IDs from `loc_kit/` (ZERO grey cubes!)
    glb_index = build_glb_path_index()
    glb_loaded = 0
    missing_skipped: list[str] = []
    for pid in part_ids:
        if pid in mesh_cache:
            continue
        glb_path = glb_index.get(pid)
        if glb_path:
            imported = import_real_glb_mesh(pid, glb_path, cf_mats_day)
            if imported is not None:
                mesh_cache[pid] = imported
                glb_loaded += 1
                continue
        missing_skipped.append(pid)

    if missing_skipped:
        print(
            f"[preview_cinder_obsidian] WARN: Skipped {len(missing_skipped)} missing non-GLB parts "
            f"(ZERO grey cube fallbacks drawn!): {missing_skipped}",
            flush=True,
        )
    else:
        print(
            f"[preview_cinder_obsidian] 100% REAL MESH RESOLUTION: 16 bespoke cf_* + "
            f"{glb_loaded} real imported GLB kits (0 missing, 0 placeholder cubes!)",
            flush=True,
        )

    # 3. Build real physical cliffside heavy freight hoist trestles, cages, slag chutes & pouring piers!
    hoist_spans = build_cliffside_hoist_and_slag_systems(col_hoist, site, cf_mats_day, env_mats_day)

    # 4. Build 3 multi-sphere soft volumetric billowing volcanic heat-haze / smelter plume variants!
    plume_variants = build_billowing_plume_variants(env_mats_day)

    # 5. Instantiate ALL city HISM rows from `Content/Places/cinder_obsidian_v1.json`
    placed = 0
    plume_count = 0
    for idx, row in enumerate(site["instances"]):
        pid = part_ids[int(row[0])]
        mesh = mesh_cache.get(pid)
        if mesh is None:
            continue  # NEVER draw a placeholder grey cube!

        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        pitch = float(row[6]) if len(row) >= 7 else 0.0
        roll = float(row[7]) if len(row) >= 8 else 0.0
        sc = float(row[8]) if len(row) >= 9 else 1.0

        obj = bpy.data.objects.new(f"CF_{idx}", mesh)
        obj.location = (x, y, z)
        obj.rotation_euler = (math.radians(pitch), math.radians(roll), math.radians(yaw))
        obj.scale = (sc, sc, sc)
        col_city.objects.link(obj)
        placed += 1

        # Add soft billowing multi-sphere smelter plumes & volcanic heat-haze clouds (ZERO sharp cones!)
        if pid == "cf_heat_radiator_fin_tower":
            pm = plume_variants[plume_count % len(plume_variants)]
            st = bpy.data.objects.new(f"CF_Plume_{plume_count}", pm)
            st.location = (x, y, z + 27.2)
            st.rotation_euler = (0.0, 0.0, math.radians(((idx * 19) % 28) - 14.0))
            sc_v = 1.10 + 0.18 * (plume_count % 3)
            st.scale = (sc_v, sc_v, sc_v * 1.15)
            st.visible_shadow = False
            col_plume.objects.link(st)
            plume_count += 1
        elif pid == "cf_slag_crucible_bastion":
            pm = plume_variants[plume_count % len(plume_variants)]
            st = bpy.data.objects.new(f"CF_Plume_{plume_count}", pm)
            st.location = (x, y, z + 27.4)
            st.rotation_euler = (0.0, 0.0, math.radians(((idx * 23) % 32) - 16.0))
            sc_v = 1.45 + 0.15 * (plume_count % 2)
            st.scale = (sc_v, sc_v, sc_v * 1.22)
            st.visible_shadow = False
            col_plume.objects.link(st)
            plume_count += 1
        elif pid == "cf_smelter_foundry_hall" and idx % 2 == 0:
            pm = plume_variants[plume_count % len(plume_variants)]
            st = bpy.data.objects.new(f"CF_Plume_{plume_count}", pm)
            st.location = (x, y, z + 17.5)
            st.rotation_euler = (0.0, 0.0, math.radians(((idx * 17) % 30) - 15.0))
            st.scale = (0.92, 0.92, 1.05)
            st.visible_shadow = False
            col_plume.objects.link(st)
            plume_count += 1
        elif pid == "cf_ore_pipeline_conduit" and idx % 7 == 0:
            pm = plume_variants[plume_count % len(plume_variants)]
            st = bpy.data.objects.new(f"CF_Plume_{plume_count}", pm)
            st.location = (x, y, z + 1.0)
            st.rotation_euler = (0.0, 0.0, math.radians(((idx * 29) % 36) - 18.0))
            st.scale = (0.28, 0.28, 0.25)
            st.visible_shadow = False
            col_plume.objects.link(st)
            plume_count += 1
        elif pid == "mkst_recessed_trench_drain_grate_4m" and abs(z - TIER2_Z) < 1.0 and idx % 4 == 0:
            pm = plume_variants[plume_count % len(plume_variants)]
            st = bpy.data.objects.new(f"CF_Plume_{plume_count}", pm)
            st.location = (x, y, z + 0.14)
            st.rotation_euler = (0.0, 0.0, math.radians((idx * 31) % 360))
            st.scale = (0.16, 0.16, 0.14)
            st.visible_shadow = False
            col_plume.objects.link(st)
            plume_count += 1

    setup_cinder_sky_and_lights(scene, col_lights, twilight=False)
    return {
        "site": site,
        "col_lights": col_lights,
        "cf_mats_day": cf_mats_day,
        "cf_mats_twi": cf_mats_twi,
        "env_mats_day": env_mats_day,
        "env_mats_twi": env_mats_twi,
        "placed": placed,
        "glb_loaded": glb_loaded,
        "missing_skipped": len(missing_skipped),
        "hoist_spans": hoist_spans,
        "plume_count": plume_count,
    }


def switch_materials_twilight(ctx: dict[str, Any], *, twilight: bool) -> None:
    src = ctx["cf_mats_twi"] if twilight else ctx["cf_mats_day"]
    env_src = ctx["env_mats_twi"] if twilight else ctx["env_mats_day"]
    for mesh in bpy.data.meshes:
        if mesh.name == "Cinder_Volcanic_Caldera_Terrain" and len(mesh.materials) >= 1:
            mesh.materials[0] = env_src["basalt_caldera"]
            continue
        if mesh.name == "Cinder_Molten_Magma_Canal" and len(mesh.materials) >= 1:
            mesh.materials[0] = env_src["magma_canal"]
            continue
        if mesh.name == "Cinder_Magma_Crust_Plates" and len(mesh.materials) >= 2:
            mesh.materials[0] = env_src["crust_top"]
            mesh.materials[1] = env_src["crust_ember_rim"]
            continue
        if mesh.name == "Cinder_Molten_Slag_Cascades" and len(mesh.materials) >= 1:
            mesh.materials[0] = env_src["slag_stream"]
            continue
        if mesh.name.startswith("Cinder_Smelter_Plume_") and len(mesh.materials) >= 1:
            mesh.materials[0] = env_src["plume"]
            continue
        if mesh.name.startswith("PadGlow_") and len(mesh.materials) >= 1:
            mesh.materials[0] = env_src["pad_amber"]
            continue
        if mesh.name == "Cinder_Curved_Foundry_Promenades" and len(mesh.materials) >= 3:
            mesh.materials[2] = env_src["pad_amber"]
            continue
        slot_json = mesh.get("mk_slot_keys")
        if not slot_json:
            continue
        try:
            keys = json.loads(slot_json)
        except Exception:
            continue
        for mi, sk in enumerate(keys):
            if mi < len(mesh.materials) and sk in src:
                mesh.materials[mi] = src[sk]


def configure_cycles_render(
    scene: bpy.types.Scene,
    *,
    width: int = 1280,
    height: int = 768,
    samples: int = 48,
    exposure: float = 0.0,
) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.transparent_max_bounces = 16
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 86
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = float(exposure)


def set_camera(
    scene: bpy.types.Scene,
    eye: tuple[float, float, float],
    target: tuple[float, float, float],
    *,
    lens: float = 24.0,
) -> bpy.types.Object:
    cam_obj = scene.camera
    if cam_obj is None:
        cam_data = bpy.data.cameras.new("CF_Camera")
        cam_obj = bpy.data.objects.new("CF_Camera", cam_data)
        scene.collection.objects.link(cam_obj)
        scene.camera = cam_obj
    cam_obj.data.lens = float(lens)
    cam_obj.data.clip_start = 0.5
    cam_obj.data.clip_end = 10000.0
    cam_obj.location = Vector(eye)
    direction = Vector(target) - Vector(eye)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return cam_obj


def enforce_jpeg_under_limit(path: str, max_bytes: int = MAX_JPEG_BYTES) -> int:
    """Re-encodes JPEG cleanly under `max_bytes` (< 380 KB) if initial render exceeded target."""
    if not os.path.isfile(path):
        return 0
    sz = os.path.getsize(path)
    if sz <= max_bytes:
        return sz
    script = (
        "import os, sys\n"
        "from PIL import Image\n"
        "p, lim = sys.argv[1], int(sys.argv[2])\n"
        "im = Image.open(p).convert('RGB')\n"
        "for q in (82, 76, 70, 64, 58, 52):\n"
        "  im.save(p, 'JPEG', quality=q, optimize=True, progressive=True)\n"
        "  if os.path.getsize(p) <= lim: break\n"
    )
    for pybin in ("/usr/bin/python3", "python3", sys.executable):
        proc = subprocess.run([pybin, "-c", script, path, str(max_bytes)], capture_output=True, text=True)
        if proc.returncode == 0 and os.path.getsize(path) <= max_bytes:
            return os.path.getsize(path)
    return os.path.getsize(path)


def build_shot_specs() -> list[dict[str, Any]]:
    s2_ex = -58.0
    s2_tx = 16.0
    return [
        {
            "id": 1,
            "filename": "co_v1_1_caldera_magma_canal_aerial.jpg",
            "title": "1. Curved Caldera Amphitheater & Magma Canal Aerial",
            "twilight": False,
            "eye": (-495.0, -565.0, 260.0),
            "target": (20.0, 130.0, 26.0),
            "lens": 26.0,
            "exposure": 0.05,
            "desc": "High 3/4 volcanic caldera aerial over the glowing crusted molten magma canal & arched heat-baffle bridges framing all 3 curved obsidian tiers, steep basalt cliffs & jagged volcanic rim peaks",
        },
        {
            "id": 2,
            "filename": "co_v1_2_ash_shield_market_eyelevel.jpg",
            "title": "2. Ash-Shield Foundry Market Promenade (Z=+16m)",
            "twilight": False,
            "eye": (s2_ex, round(tier_y_at(s2_ex, TIER2_AVE_YREL) - 1.6, 2), TIER2_Z + 2.25),
            "target": (s2_tx, round(tier_y_at(s2_tx, TIER2_AVE_YREL) - 1.5, 2), TIER2_Z + 7.6),
            "lens": 22.0,
            "exposure": 0.16,
            "desc": "Eye-level walk down the curved pressurized Ash-Veil Market Arcade framed by armored ash-shield canopies, glowing amber floor trench vents, rich micro_kit market kiosks, crates & rising foundry spires",
        },
        {
            "id": 3,
            "filename": "co_v1_3_obsidian_command_citadel.jpg",
            "title": "3. Obsidian Command Citadel & Radiator Spire (Z=+34m)",
            "twilight": False,
            "eye": (-54.0, round(tier_y_at(-54.0, 240.0), 2), TIER3_Z + 12.0),
            "target": (2.0, round(tier_y_at(2.0, 354.0), 2), TIER3_Z + 25.0),
            "lens": 24.0,
            "exposure": 0.08,
            "desc": "Unobstructed forecourt vista showcasing the 58m Obsidian Command Citadel Spire, heat-blued titanium Giant Thermal Radiator Array, Command Council Citadels, Basalt Heat Wall & jagged caldera rim peaks",
        },
        {
            "id": 4,
            "filename": "co_v1_4_cliffside_hoist_slag_terraces.jpg",
            "title": "4. Cliffside Freight Hoist & Slag Basalt Terraces",
            "twilight": False,
            "eye": (-64.0, round(tier_y_at(-64.0, -96.0), 2), TIER1_Z + 14.0),
            "target": (6.0, round(tier_y_at(6.0, 24.0), 2), TIER2_Z + 8.5),
            "lens": 25.0,
            "exposure": 0.12,
            "desc": "Diagonal 3/4 cliffside perch highlighting the heavy armored cliffside freight hoist towers, inclined box-girder rails, haulage cables, glowing mid-climb freight cages & inclined molten slag pipelines",
        },
        {
            "id": 5,
            "filename": "co_v1_5_micro_gradient_soot_vs_command.jpg",
            "title": "5. 64-Cell Gradient: Soot-Warren vs. Command Quarter",
            "twilight": False,
            "eye": (-475.0, -295.0, 98.0),
            "target": (85.0, -25.0, 16.0),
            "lens": 24.0,
            "exposure": 0.08,
            "desc": "Sweeping 64-cell micro-neighborhood contrast from gritty West Cinder-Soot Workers' Warren scrap-shanties across the glowing magma canal toward East Slag-Pour Smelter Bastions & Obsidian Command Crown above",
        },
        {
            "id": 6,
            "filename": "co_v1_6_volcanic_twilight_magma_plumes.jpg",
            "title": "6. Volcanic Twilight — Magma Glow & Billowing Plumes",
            "twilight": True,
            "eye": (485.0, -370.0, 164.0),
            "target": (-20.0, 155.0, 26.0),
            "lens": 25.0,
            "exposure": 0.24,
            "desc": "Volcanic twilight caldera panorama showcasing blazing molten magma canal glow, fiery slag cascades, glowing foundry windows, heat-radiator embers & soft billowing orange-underlit volcanic smelter plumes",
        },
    ]


def compose_labeled_3x2_sheet(sheet_path: str, banner_title: str, tiles: list[tuple[str, str]]) -> int:
    """Composes a crisp 1360x920 (< 380 KB) labeled 3x2 proof contact sheet."""
    script = (
        "import json, os, sys\n"
        "from PIL import Image, ImageDraw, ImageFont\n"
        "sheet_path, banner_title, tiles_json, W, H, lim = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])\n"
        "tiles = json.loads(tiles_json)\n"
        "cols, rows, pad, hdr_h, cap_h = 3, 2, 12, 48, 30\n"
        "tw = (W - pad * (cols + 1)) // cols\n"
        "th = (H - hdr_h - pad * (rows + 1)) // rows - cap_h\n"
        "canvas = Image.new('RGB', (W, H), (16, 14, 15))\n"
        "draw = ImageDraw.Draw(canvas)\n"
        "def _font(sz):\n"
        "  for fp in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf', '/System/Library/Fonts/Helvetica.ttc'):\n"
        "    if os.path.isfile(fp):\n"
        "      try: return ImageFont.truetype(fp, sz)\n"
        "      except Exception: pass\n"
        "  return ImageFont.load_default()\n"
        "f_hdr, f_cap = _font(19), _font(13)\n"
        "draw.rectangle([0, 0, W, hdr_h], fill=(28, 22, 22))\n"
        "draw.rectangle([0, hdr_h - 3, W, hdr_h], fill=(246, 114, 34))\n"
        "draw.text((pad + 4, 13), banner_title, fill=(244, 236, 228), font=f_hdr)\n"
        "for idx, (ipath, cap) in enumerate(tiles[:6]):\n"
        "  r, c = divmod(idx, cols)\n"
        "  x0 = pad + c * (tw + pad)\n"
        "  y0 = hdr_h + pad + r * (th + cap_h + pad)\n"
        "  if os.path.isfile(ipath):\n"
        "    im = Image.open(ipath).convert('RGB').resize((tw, th), Image.Resampling.LANCZOS)\n"
        "    canvas.paste(im, (x0, y0))\n"
        "  draw.rectangle([x0, y0 + th, x0 + tw, y0 + th + cap_h], fill=(28, 22, 22))\n"
        "  draw.rectangle([x0, y0 + th, x0 + 5, y0 + th + cap_h], fill=(246, 134, 42) if idx < 5 else (255, 78, 24))\n"
        "  draw.rectangle([x0, y0, x0 + tw - 1, y0 + th + cap_h - 1], outline=(118, 78, 56), width=1)\n"
        "  draw.text((x0 + 11, y0 + th + 7), cap, fill=(242, 234, 226), font=f_cap)\n"
        "for q in (86, 80, 74, 68, 62, 56):\n"
        "  canvas.save(sheet_path, 'JPEG', quality=q, optimize=True, progressive=True)\n"
        "  if os.path.getsize(sheet_path) <= lim: break\n"
    )
    for pybin in ("/usr/bin/python3", "python3", sys.executable):
        proc = subprocess.run(
            [pybin, "-c", script, sheet_path, banner_title, json.dumps(tiles), str(SHEET_W), str(SHEET_H), str(MAX_JPEG_BYTES)],
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0 and os.path.isfile(sheet_path):
            return os.path.getsize(sheet_path)
    return 0


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Render 6 Obsidian Forge (Cinder) proof shots + 3x2 sheet via Cycles OptiX")
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=768)
    ap.add_argument("--shots", type=str, default="1,2,3,4,5,6")
    ap.add_argument("--sheets-only", action="store_true")
    args = ap.parse_args(argv)

    os.makedirs(OUT_DIR, exist_ok=True)
    all_specs = build_shot_specs()

    if not args.sheets_only:
        want_shots = {int(s.strip()) for s in args.shots.split(",") if s.strip()}
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        t_build = time.time()
        ctx = compose_obsidian_forge_scene(sc)
        build_s = round(time.time() - t_build, 2)
        print(
            f"[preview_cinder_obsidian] Built SINGLE-LOAD V1 scene in {build_s}s "
            f"(instances={ctx['placed']:,}, glb_kits={ctx['glb_loaded']}, "
            f"missing_skipped={ctx['missing_skipped']}, hoist_spans={ctx['hoist_spans']}, "
            f"volcanic_plumes={ctx['plume_count']})",
            flush=True,
        )

        selected = [s for s in all_specs if s["id"] in want_shots]
        selected.sort(key=lambda s: (1 if s["twilight"] else 0, s["id"]))

        summary: dict[str, Any] = {
            "version": "cinder_obsidian_v1",
            "samples": args.samples,
            "resolution": [args.width, args.height],
            "build_s": build_s,
            "glb_loaded": ctx["glb_loaded"],
            "missing_skipped": ctx["missing_skipped"],
            "hoist_spans": ctx["hoist_spans"],
            "shots": {},
        }

        cur_twi = False
        for spec in selected:
            if spec["twilight"] != cur_twi:
                cur_twi = spec["twilight"]
                setup_cinder_sky_and_lights(sc, ctx["col_lights"], twilight=cur_twi)
                switch_materials_twilight(ctx, twilight=cur_twi)

            t0 = time.time()
            configure_cycles_render(sc, width=args.width, height=args.height, samples=args.samples, exposure=spec["exposure"])
            set_camera(sc, spec["eye"], spec["target"], lens=spec["lens"])
            out_path = os.path.join(OUT_DIR, spec["filename"])
            sc.render.filepath = out_path
            bpy.ops.render.render(write_still=True)
            sz_b = enforce_jpeg_under_limit(out_path, max_bytes=MAX_JPEG_BYTES)
            rs = round(time.time() - t0, 2)
            print(f"[preview_cinder_obsidian] [{spec['id']:02d}/06] Saved {spec['filename']} ({sz_b // 1024} KB) in {rs}s", flush=True)
            summary["shots"][spec["filename"]] = {
                "shot_id": spec["id"],
                "render_s": rs,
                "size_kb": round(sz_b / 1024.0, 1),
                "desc": spec["desc"],
            }

        sum_path = os.path.join(OUT_DIR, "cinder_obsidian_v1_render_summary.json")
        with open(sum_path, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2)

    sheet_path = os.path.join(OUT_DIR, "co_v1_sheet_6up.jpg")
    tiles = [(os.path.join(OUT_DIR, s["filename"]), s["title"]) for s in all_specs[:6]]
    if all(os.path.isfile(p) for p, _ in tiles):
        sz_s = compose_labeled_3x2_sheet(
            sheet_path,
            "OBSIDIAN FORGE V1 (CINDER) — CURVED BASALT CALDERA, MAGMA CANAL, REAL GLBS & FREIGHT HOISTS",
            tiles,
        )
        print(f"[preview_cinder_obsidian] Composed co_v1_sheet_6up.jpg ({sz_s // 1024} KB)", flush=True)

    print("[preview_cinder_obsidian] Complete!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
