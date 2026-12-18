#!/usr/bin/env python3
"""Vesper Glacier City (`Frostveil Spire` V2) — Single-Load 6-Shot Cycles OptiX Proof Renderer + 3x2 Sheet.

`Tools/blender/loc_kit/preview_vesper_frostveil_city.py`

Renders **Frostveil Spire V2** (`Content/Places/vesper_frostveil_v1.json`) on glaciated alpine
ice-world **Vesper** in ONE GPU scene load using Blender 5.2 Cycles OptiX:
  - Builds all 16 bespoke `vf_*` arctic-industrial PBR meshes live via `vesper_glacier_city_kit`
    AND loads **100% REAL `.glb` meshes** from `SourceAssets/generated/loc_kit/` (via
    `modular_master_registry.json` + recursive scan across `vesper_glacier_city_kit`, `micro_kit`,
    `micro_kit_urban_streetscape`, `micro_kit_vertical_and_maritime`, `micro_kit_transit_systems`,
    `micro_kit_high_society`, `micro_kit_underworld_grunge`, `urban_street_kit`, `groundworks_kit`)
    with **ZERO grey placeholder cubes (`0` fallback boxes)** and strict `Coat Weight = 0.0`!
  - Sculpts the sweeping **curved horseshoe glacial amphitheater** (`Z = 0 -> +18 -> +38 m`) with
    steep carved dark-basalt retaining cliffs (`slope > 45°`), towering multi-octave
    **ridged-multifractal jagged basalt-and-glacier alpine peaks**, realistic **dark-navy arctic
    fjord water broken by irregular fractured tabular sea-ice floes, brash ice & icebergs**,
    **multi-sphere soft volumetric billowing steam puffs**, curved heated basalt promenades, and
    **real cliffside diagonal steel cable-funicular trestles, suspension cables & mid-climb
    illuminated panoramic gondola cabs**.

Outputs 7 strictly `< 380 KB` (`<= 1360x920`) JPEGs into
`SourceAssets/generated/cities/vesper_frostveil/`:
  1. `vf_v1_1_glacier_city_aerial.jpg`
  2. `vf_v1_2_thermal_arcade_eyelevel.jpg`
  3. `vf_v1_3_aurora_observatory_citadel.jpg`
  4. `vf_v1_4_cliffside_funicular_terraces.jpg`
  5. `vf_v1_5_micro_gradient_shanty_vs_geothermal.jpg`
  6. `vf_v1_6_arctic_dusk_geothermal_glow.jpg`
  7. `vf_v1_sheet_6up.jpg` (labeled 3x2 master contact sheet, 1360x920, < 380 KB)

Usage on AWS NVIDIA L4 GPU (NEVER run local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_vesper_frostveil_city.py \\
      --sync-in Content/Places/vesper_frostveil_v1.json \\
      --sync-in SourceAssets/generated/modular_master_registry.json \\
      --sync-in SourceAssets/generated/loc_kit/groundworks_kit \\
      --sync-in SourceAssets/generated/loc_kit/micro_kit \\
      --sync-in SourceAssets/generated/loc_kit/micro_kit_urban_streetscape \\
      --sync-in SourceAssets/generated/loc_kit/micro_kit_vertical_and_maritime \\
      --sync-in SourceAssets/generated/loc_kit/micro_kit_transit_systems \\
      --sync-in SourceAssets/generated/loc_kit/micro_kit_high_society \\
      --sync-in SourceAssets/generated/loc_kit/micro_kit_underworld_grunge \\
      --sync-out SourceAssets/generated/cities/vesper_frostveil -- --samples 48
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

from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import vesper_glacier_city_kit as vfk  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402
from Tools.sites.city_gen.build_vesper_frostveil_city import (  # noqa: E402
    FJORD_ICE_Z,
    FJORD_SHORE_YREL,
    STARPORT_PADS,
    TIER1_AVE_YREL,
    TIER1_Z,
    TIER2_AVE_YREL,
    TIER2_Z,
    TIER3_AVE_YREL,
    TIER3_Z,
    fjord_curve_y,
    fjord_curve_yaw_deg,
    tier_y_at,
    vesper_terrain_z,
)

SITE_JSON = os.path.join(PROJECT, "Content", "Places", "vesper_frostveil_v1.json")
OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "cities", "vesper_frostveil")
LOC_KIT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit")
MASTER_REGISTRY_JSON = os.path.join(PROJECT, "SourceAssets", "generated", "modular_master_registry.json")

MAX_JPEG_BYTES = 375_000  # Strictly < 380 KB!
SHEET_W = 1360
SHEET_H = 920

# Explicit priority kit directories searched alongside `modular_master_registry.json` & recursive scan
PRIORITY_KIT_DIRS: tuple[str, ...] = (
    "vesper_glacier_city_kit",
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
    "city_diversity_interiors_kit",
    "city_diversity_interiors_kit_w2",
    "city_diversity_interiors_kit_w3",
)


# ===========================================================================
# 1. Grounded Arctic-Industrial Terrain, Deep Fjord Water, Ice & Steam Shaders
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
    roughness: float = 0.65,
    emission_rgb: tuple[float, float, float] | None = None,
    emission_strength: float = 0.0,
    subsurface: float = 0.0,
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
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.38)
    if subsurface > 0.0:
        pbr._set_input_if_exists(bsdf, "Subsurface Weight", float(subsurface))
        pbr._set_input_if_exists(bsdf, "Subsurface Scale", 0.08)
    if emission_rgb is not None and emission_strength > 0.0:
        pbr._set_input_if_exists(bsdf, "Emission Color", (*emission_rgb, 1.0))
        pbr._set_input_if_exists(bsdf, "Emission Strength", float(emission_strength))
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_vesper_environment_materials(*, dusk: bool = False) -> dict[str, bpy.types.Material]:
    pfx = f"VFEnv2_{'dusk' if dusk else 'day'}"

    # 1. Jagged Basalt-and-Glacier Alpine Terrain Shader:
    #    Exposed dark stratified slate/basalt cliffs wherever slope > 38 deg (`normal.z < 0.788`),
    #    glacier blue-ice streaks in mid-chutes, and windblown sastrugi snowdrifts on shelves!
    snow_rock = bpy.data.materials.get(f"{pfx}_snow_rock")
    if snow_rock is None:
        snow_rock = bpy.data.materials.new(f"{pfx}_snow_rock")
        snow_rock.use_nodes = True
        nt = snow_rock.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (1180, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (860, 0)
        bsdf.inputs["Metallic"].default_value = 0.0
        pbr._set_input_if_exists(bsdf, "Coat Weight", 0.0)
        pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.36)
        pbr._set_input_if_exists(bsdf, "Subsurface Weight", 0.10)
        pbr._set_input_if_exists(bsdf, "Subsurface Scale", 0.05)

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-920, 140)
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        sep.location = (-680, 340)
        nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])

        # Stratified horizontal basalt cliff bands (stretched vertically for realistic rock shelves)
        map_strata = nt.nodes.new("ShaderNodeMapping")
        map_strata.location = (-680, 20)
        map_strata.inputs["Scale"].default_value = (0.014, 0.014, 0.068)
        nt.links.new(geom.outputs["Position"], map_strata.inputs["Vector"])

        n_strata = nt.nodes.new("ShaderNodeTexNoise")
        n_strata.location = (-460, 20)
        n_strata.inputs["Scale"].default_value = 1.0
        n_strata.inputs["Detail"].default_value = 9.0
        n_strata.inputs["Roughness"].default_value = 0.68
        nt.links.new(map_strata.outputs["Vector"], n_strata.inputs["Vector"])

        # Craggy multi-octave macro alpine rock fracture
        n_macro = nt.nodes.new("ShaderNodeTexNoise")
        n_macro.location = (-460, -220)
        n_macro.inputs["Scale"].default_value = 0.022
        n_macro.inputs["Detail"].default_value = 8.0
        n_macro.inputs["Roughness"].default_value = 0.65
        nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

        # Fine windblown sastrugi drift & rock grain bump
        map_drift = nt.nodes.new("ShaderNodeMapping")
        map_drift.location = (-680, -440)
        map_drift.inputs["Scale"].default_value = (0.14, 0.38, 0.28)
        nt.links.new(geom.outputs["Position"], map_drift.inputs["Vector"])

        n_micro = nt.nodes.new("ShaderNodeTexNoise")
        n_micro.location = (-460, -440)
        n_micro.inputs["Scale"].default_value = 1.0
        n_micro.inputs["Detail"].default_value = 7.0
        n_micro.inputs["Roughness"].default_value = 0.62
        nt.links.new(map_drift.outputs["Vector"], n_micro.inputs["Vector"])

        # Crisp slope threshold around 38 deg (`cos(38 deg) = 0.788`), modulated by stratified rock shelves!
        strata_j = pbr._map_range(nt, n_strata.outputs["Fac"], 0.0, 1.0, -0.11, 0.11, loc=(-200, 160))
        slope_noisy = pbr._math(nt, "ADD", sep.outputs["Z"], strata_j, loc=(-20, 260))
        # Pure dark basalt where normal.z < 0.76 (slope > 40 deg), crisp glacier-snow transition 0.76..0.85
        snow_mask = pbr._map_range(nt, slope_noisy, 0.75, 0.85, 0.0, 1.0, loc=(180, 260), clamp=True)
        # Glacial blue-ice band along mid-steepness alpine chutes
        ice_chute = pbr._map_range(nt, slope_noisy, 0.70, 0.79, 0.0, 1.0, loc=(180, 40), clamp=True)
        ice_w = pbr._math(nt, "MULTIPLY", ice_chute, pbr._math(nt, "SUBTRACT", 1.0, snow_mask, loc=(360, 120)), loc=(480, 60))

        # Deep charcoal-blue weathered volcanic basalt cliff color
        rock_dark = pbr._mix_rgba(nt, "MIX", n_strata.outputs["Fac"], (0.07, 0.09, 0.13), (0.18, 0.22, 0.28), loc=(160, -180))
        rock_col = pbr._mix_rgba(nt, "MIX", n_macro.outputs["Fac"], rock_dark, (0.24, 0.27, 0.32), loc=(360, -180))
        # Windblown alpine snow with subtle cool-ice shadowed troughs
        snow_col = pbr._mix_rgba(nt, "MIX", n_micro.outputs["Fac"], (0.78, 0.86, 0.94), (0.95, 0.97, 0.99), loc=(360, 420))
        glacier_ice_col = (0.42, 0.66, 0.84, 1.0)

        rock_and_ice = pbr._mix_rgba(nt, "MIX", ice_w, rock_col, glacier_ice_col, loc=(560, -40))
        final_col = pbr._mix_rgba(nt, "MIX", snow_mask, rock_and_ice, snow_col, loc=(660, 200))
        final_rough = pbr._mix_float(nt, snow_mask, 0.86, 0.78, loc=(640, -120))

        # Strong craggy rock bump on cliff faces, softer sastrugi wind-drift bump on snow!
        bump_str = pbr._mix_float(nt, snow_mask, 0.92, 0.26, loc=(440, -340))
        bump_h = pbr._mix_float(nt, snow_mask, n_strata.outputs["Fac"], n_micro.outputs["Fac"], loc=(440, -460))
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (640, -360)
        bump.inputs["Distance"].default_value = 0.32
        nt.links.new(bump_str, bump.inputs["Strength"])
        nt.links.new(bump_h, bump.inputs["Height"])

        nt.links.new(final_col, bsdf.inputs["Base Color"])
        nt.links.new(final_rough, bsdf.inputs["Roughness"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # 2. Realistic Deep Arctic Dark-Navy Fjord Water Shader (NO uniform Voronoi polygons!)
    #    Dark cold ocean navy with wind-chopped micro-waves & domain-warped wispy frazil-ice trails!
    fjord_water = bpy.data.materials.get(f"{pfx}_fjord_water")
    if fjord_water is None:
        fjord_water = bpy.data.materials.new(f"{pfx}_fjord_water")
        fjord_water.use_nodes = True
        nt = fjord_water.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (980, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (660, 0)
        bsdf.inputs["Metallic"].default_value = 0.0
        pbr._set_input_if_exists(bsdf, "IOR", 1.333)
        pbr._set_input_if_exists(bsdf, "Coat Weight", 0.0)
        pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.56)

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-860, 120)

        # Domain-warped wind-current swirl for organic wispy frazil/brash slush streaks
        n_warp = nt.nodes.new("ShaderNodeTexNoise")
        n_warp.location = (-600, 260)
        n_warp.inputs["Scale"].default_value = 0.0085
        n_warp.inputs["Detail"].default_value = 5.0
        n_warp.inputs["Roughness"].default_value = 0.58
        nt.links.new(geom.outputs["Position"], n_warp.inputs["Vector"])

        warp_vec = nt.nodes.new("ShaderNodeVectorMath")
        warp_vec.operation = "SCALE"
        warp_vec.location = (-380, 260)
        warp_vec.inputs["Scale"].default_value = 65.0
        nt.links.new(n_warp.outputs["Color"], warp_vec.inputs[0])

        pos_warped = nt.nodes.new("ShaderNodeVectorMath")
        pos_warped.operation = "ADD"
        pos_warped.location = (-180, 200)
        nt.links.new(geom.outputs["Position"], pos_warped.inputs[0])
        nt.links.new(warp_vec.outputs["Vector"], pos_warped.inputs[1])

        n_slush = nt.nodes.new("ShaderNodeTexNoise")
        n_slush.location = (20, 220)
        n_slush.inputs["Scale"].default_value = 0.018
        n_slush.inputs["Detail"].default_value = 7.0
        n_slush.inputs["Roughness"].default_value = 0.66
        nt.links.new(pos_warped.outputs["Vector"], n_slush.inputs["Vector"])

        # Only sparse wispy frazil-ice trails (~14% coverage), keeping 86% dramatic dark arctic navy water!
        slush_mask = pbr._map_range(nt, n_slush.outputs["Fac"], 0.64, 0.78, 0.0, 0.72, loc=(220, 220), clamp=True)

        # Deep arctic water color shifting subtly with macro depth swell
        deep_col = pbr._mix_rgba(nt, "MIX", n_warp.outputs["Fac"], (0.008, 0.024, 0.048), (0.018, 0.052, 0.092), loc=(220, -20))
        final_water_col = pbr._mix_rgba(nt, "MIX", slush_mask, deep_col, (0.64, 0.78, 0.88), loc=(440, 140))
        final_water_rough = pbr._mix_float(nt, slush_mask, 0.09, 0.62, loc=(440, -60))

        # Crisp cold ocean wind-chop ripples
        map_wave = nt.nodes.new("ShaderNodeMapping")
        map_wave.location = (-580, -260)
        map_wave.inputs["Scale"].default_value = (0.18, 0.45, 0.18)
        nt.links.new(geom.outputs["Position"], map_wave.inputs["Vector"])

        n_wave = nt.nodes.new("ShaderNodeTexNoise")
        n_wave.location = (-320, -260)
        n_wave.inputs["Scale"].default_value = 1.0
        n_wave.inputs["Detail"].default_value = 8.0
        n_wave.inputs["Roughness"].default_value = 0.58
        nt.links.new(map_wave.outputs["Vector"], n_wave.inputs["Vector"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (400, -260)
        bump.inputs["Strength"].default_value = 0.28
        bump.inputs["Distance"].default_value = 0.09
        nt.links.new(n_wave.outputs["Fac"], bump.inputs["Height"])

        nt.links.new(final_water_col, bsdf.inputs["Base Color"])
        nt.links.new(final_water_rough, bsdf.inputs["Roughness"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # 3. Fractured Tabular Sea-Ice Floe Materials (Snow-Crusted Top + Translucent Glacial-Blue Ice Edge!)
    floe_snow = bpy.data.materials.get(f"{pfx}_floe_snow")
    if floe_snow is None:
        floe_snow = bpy.data.materials.new(f"{pfx}_floe_snow")
        floe_snow.use_nodes = True
        nt = floe_snow.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.76
        pbr._set_input_if_exists(bsdf, "Coat Weight", 0.0)
        pbr._set_input_if_exists(bsdf, "Subsurface Weight", 0.16)
        pbr._set_input_if_exists(bsdf, "Subsurface Scale", 0.06)

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        n_s = nt.nodes.new("ShaderNodeTexNoise")
        n_s.inputs["Scale"].default_value = 0.18
        n_s.inputs["Detail"].default_value = 6.0
        nt.links.new(geom.outputs["Position"], n_s.inputs["Vector"])
        col = pbr._mix_rgba(nt, "MIX", n_s.outputs["Fac"], (0.76, 0.85, 0.93), (0.94, 0.97, 0.99))
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.22
        bump.inputs["Distance"].default_value = 0.04
        nt.links.new(n_s.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(col, bsdf.inputs["Base Color"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    floe_ice_edge = make_simple_pbr_mat(
        f"{pfx}_floe_ice_edge",
        (0.44, 0.72, 0.88),
        metallic=0.0,
        roughness=0.22,
        subsurface=0.32,
    )

    # 4. Soft Multi-Sphere Volumetric Billowing Geothermal Steam Shader!
    #    Uses LayerWeight Facing edge-dissolve (0 sharp sphere silhouettes!) + 3D turbulent cloud
    #    noise + height-graded warm amber under-lighting from the geothermal vent stacks!
    steam = bpy.data.materials.get(f"{pfx}_steam")
    if steam is None:
        steam = bpy.data.materials.new(f"{pfx}_steam")
        steam.use_nodes = True
        nt = steam.node_tree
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
        pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.08)

        # Object coordinates for vertical gradient (warm amber base -> cool white dissolving upper plume)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-860, -140)
        sep_obj = nt.nodes.new("ShaderNodeSeparateXYZ")
        sep_obj.location = (-620, -240)
        nt.links.new(tc.outputs["Object"], sep_obj.inputs["Vector"])

        # Soft Fresnel/Facing radial falloff so sphere boundaries dissolve 100% invisibly!
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.location = (-620, 320)
        lw.inputs["Blend"].default_value = 0.45
        edge_inv = pbr._map_range(nt, lw.outputs["Facing"], 0.0, 0.74, 1.0, 0.0, loc=(-360, 320), clamp=True)
        edge_soft = pbr._math(nt, "POWER", edge_inv, 2.35, loc=(-140, 320), use_clamp=True)

        # 3D billowing cloud turbulence noise
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-860, 80)
        n_cloud = nt.nodes.new("ShaderNodeTexNoise")
        n_cloud.location = (-620, 80)
        n_cloud.inputs["Scale"].default_value = 0.36
        n_cloud.inputs["Detail"].default_value = 5.0
        n_cloud.inputs["Roughness"].default_value = 0.68
        nt.links.new(geom.outputs["Position"], n_cloud.inputs["Vector"])
        cloud_w = pbr._map_range(nt, n_cloud.outputs["Fac"], 0.28, 0.76, 0.18, 1.0, loc=(-360, 80), clamp=True)

        # Vertical fade: dense in lower/mid plume (0.5..10 m), gently dissipates above 10..18 m
        h_fade_top = pbr._map_range(nt, sep_obj.outputs["Z"], 9.5, 18.2, 1.0, 0.08, loc=(-360, -180), clamp=True)
        h_warm_glow = pbr._map_range(nt, sep_obj.outputs["Z"], 0.0, 7.2, 1.0, 0.0, loc=(-360, -380), clamp=True)

        # Final soft cloud density (capped gently so stacked puffs blend organically)
        d1 = pbr._math(nt, "MULTIPLY", edge_soft, cloud_w, loc=(80, 240))
        d2 = pbr._math(nt, "MULTIPLY", d1, h_fade_top, loc=(260, 240))
        density = pbr._math(nt, "MULTIPLY", d2, 0.36 if dusk else 0.32, loc=(440, 240), use_clamp=True)

        # Warm amber under-lighting at lower base fading into sunlit frost-white upper wisp
        plume_col = pbr._mix_rgba(nt, "MIX", h_warm_glow, (0.90, 0.93, 0.97), (1.00, 0.72, 0.42), loc=(160, -60))
        em_str = pbr._math(nt, "MULTIPLY", h_warm_glow, 3.6 if dusk else 1.25, loc=(160, -280))
        nt.links.new(plume_col, bsdf.inputs["Base Color"])
        pbr._set_input_if_exists(bsdf, "Emission Color", (1.00, 0.56, 0.18, 1.0))
        if "Emission Strength" in bsdf.inputs:
            nt.links.new(em_str, bsdf.inputs["Emission Strength"])

        nt.links.new(density, mix.inputs["Fac"])
        nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
        nt.links.new(bsdf.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    # 5. Rich Dark Wet-Heated Basalt Promenade Paving (replaces flat beige V1 floor!)
    pavement_heated = _zero_coat(
        pbr.get_layered_material(
            f"{pfx}_pavement_heated", "concrete_brutalist",
            tint=(0.17, 0.21, 0.26), climate="arctic", climate_amount=0.14,
            wealth=0.62, wear=0.34, uv_scale=0.55, triplanar=True,
            rough_bias=-0.10, metallic_override=0.14, bump_strength=1.05,
        )
    )
    pavement_curb = _zero_coat(
        pbr.get_layered_material(
            f"{pfx}_pavement_curb", "brushed_titanium",
            tint=(0.44, 0.54, 0.66), climate="arctic", climate_amount=0.22,
            wealth=0.72, wear=0.30, uv_scale=0.45, triplanar=True,
            rough_bias=0.04, metallic_override=0.64, bump_strength=0.75,
        )
    )
    pad_deck = _zero_coat(
        pbr.get_layered_material(
            f"{pfx}_pad_deck", "asphalt_pad",
            tint=(0.24, 0.30, 0.38), climate="arctic", climate_amount=0.18,
            wealth=0.68, wear=0.36, uv_scale=0.36, triplanar=True,
            rough_bias=0.02, metallic_override=0.28, bump_strength=0.90,
        )
    )
    pad_amber = pbr.get_emissive_material(f"{pfx}_pad_amber", (1.00, 0.60, 0.16), strength=10.5 if dusk else 6.5)
    pad_cyan = pbr.get_emissive_material(f"{pfx}_pad_cyan", (0.24, 0.86, 0.98), strength=9.0 if dusk else 5.5)

    return {
        "snow_rock": snow_rock,
        "fjord_water": fjord_water,
        "floe_snow": floe_snow,
        "floe_ice_edge": floe_ice_edge,
        "steam": steam,
        "pavement_heated": pavement_heated,
        "pavement_curb": pavement_curb,
        "pad_deck": pad_deck,
        "pad_amber": pad_amber,
        "pad_cyan": pad_cyan,
    }


# ===========================================================================
# 2. Adaptive Curved Amphitheater Terrain, Fjord Ice Floes & Funicular Tracks
# ===========================================================================
def _adaptive_axis(v_min: float, v_focus_lo: float, v_focus_hi: float, v_max: float, n_lo: int, n_mid: int, n_hi: int) -> list[float]:
    """Builds a strictly ascending 1D coordinate list densely sampled across the city & cliffs."""
    pts: list[float] = []
    for i in range(n_lo):
        t = i / n_lo
        # Quadratic easing out to mountain edges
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
    """Extrudes a continuous smoothly curving ribbon deck along `y = tier_y_at(x, y_rel)`."""
    if len(xs) < 2:
        return
    z_bot = z_top - thickness
    rings: list[tuple[Any, Any, Any, Any]] = []
    for x in xs:
        cy = tier_y_at(x, y_rel)
        rad = math.radians(fjord_curve_yaw_deg(x))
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
            (a3, a2, b2, b3),  # top
            (a1, b1, b2, a2),  # north side
            (b0, a0, a3, b3),  # south side
        ):
            f = bm.faces.new(quad)
            f.material_index = mat_idx
            f.smooth = False


def build_vesper_fjord_terrain(col: bpy.types.Collection, env_mats: dict[str, bpy.types.Material]) -> None:
    """Sculpts the high-res curved glacial amphitheater, jagged peaks, dark arctic fjord water,
    fractured irregular tabular sea-ice floes, brash ice, icebergs, curved heated promenades & pads."""
    # 1. High-Res Adaptive Curved Glacial Amphitheater & Ridged-Multifractal Alpine Mountain Mesh
    xs = _adaptive_axis(-1680.0, -640.0, 640.0, 1680.0, n_lo=42, n_mid=180, n_hi=42)
    ys = _adaptive_axis(-1020.0, -310.0, 620.0, 1580.0, n_lo=32, n_mid=168, n_hi=48)
    nx, ny = len(xs) - 1, len(ys) - 1

    bm = bmesh.new()
    verts_grid: list[list[Any]] = []
    for vy in ys:
        row = []
        for vx in xs:
            vz = vesper_terrain_z(vx, vy)
            y_rel = vy - fjord_curve_y(vx)
            # Carve seabed cleanly below the dark fjord water surface south of the curved docks
            if y_rel < -266.0 and abs(vx) <= 585.0:
                vz = FJORD_ICE_Z - 3.5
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
    t_mesh = bpy.data.meshes.new("Vesper_Alpine_Terrain")
    bm.to_mesh(t_mesh)
    bm.free()
    t_mesh.materials.append(env_mats["snow_rock"])
    col.objects.link(bpy.data.objects.new("Vesper_Alpine_Terrain", t_mesh))

    # 2. Deep Dark-Navy Arctic Fjord Water Sheet (Z = FJORD_ICE_Z - 0.14 = -1.94 m)
    bm_water = bmesh.new()
    bmesh.ops.create_grid(
        bm_water, x_segments=64, y_segments=48, size=1.0,
        matrix=Matrix.Translation((0.0, -480.0, FJORD_ICE_Z - 0.14)) @ Matrix.Diagonal((1700.0, 860.0, 1.0, 1.0)),
    )
    w_mesh = bpy.data.meshes.new("Vesper_Arctic_Fjord_Water")
    bm_water.to_mesh(w_mesh)
    bm_water.free()
    w_mesh.materials.append(env_mats["fjord_water"])
    col.objects.link(bpy.data.objects.new("Vesper_Arctic_Fjord_Water", w_mesh))

    # 3. Fractured Irregular Tabular Sea-Ice Floes, Snow-Crusted Harbor Shelves, Brash Ice & Icebergs!
    #    Two materials on one batched mesh: slot 0 = snow-crusted top, slot 1 = pale glacial-blue fractured ice edge!
    rng_f = random.Random(202699)
    bm_floe = bmesh.new()

    def _add_irregular_floe(cx: float, cy: float, z_bot: float, thickness: float, rx: float, ry: float, n_pts: int, jag: float = 0.28) -> None:
        ang0 = rng_f.uniform(0.0, math.tau)
        pts_2d: list[tuple[float, float]] = []
        for k in range(n_pts):
            a = ang0 + (math.tau * k) / n_pts + rng_f.uniform(-0.18, 0.18)
            r_scale = rng_f.uniform(1.0 - jag, 1.0 + jag)
            pts_2d.append((cx + math.cos(a) * rx * r_scale, cy + math.sin(a) * ry * r_scale))
        z_top = z_bot + thickness
        v_bot = [bm_floe.verts.new((px, py, z_bot)) for px, py in pts_2d]
        # Slight inward chamfer on the top snow crust so fractured cyan ice rim catches raking sunlight!
        v_top = [
            bm_floe.verts.new((cx + (px - cx) * 0.94, cy + (py - cy) * 0.94, z_top))
            for px, py in pts_2d
        ]
        # Top snow-crusted cap (slot 0)
        try:
            ft = bm_floe.faces.new(v_top)
            ft.material_index = 0
        except ValueError:
            return
        # Fractured glacial-blue vertical/beveled ice cliff rim (slot 1)
        for k in range(n_pts):
            kn = (k + 1) % n_pts
            try:
                fs = bm_floe.faces.new((v_bot[k], v_bot[kn], v_top[kn], v_top[k]))
                fs.material_index = 1
            except ValueError:
                pass

    # 3a. Snow-crusted harbor fast-ice shelves clinging to West & East outer fjord coves
    #     (leaving a dramatic open dark-navy ice-breaker shipping lane in front of central docks!)
    for side_range in (range(-620, -180, 42), range(220, 640, 42)):
        for sx in side_range:
            fx = float(sx) + rng_f.uniform(-10.0, 10.0)
            fy = tier_y_at(fx, FJORD_SHORE_YREL - rng_f.uniform(22.0, 48.0))
            _add_irregular_floe(fx, fy, FJORD_ICE_Z - 0.35, rng_f.uniform(0.75, 1.35), rng_f.uniform(24.0, 42.0), rng_f.uniform(14.0, 26.0), n_pts=rng_f.randint(7, 10), jag=0.26)

    # 3b. 135 Fractured irregular tabular sea-ice floes drifting across the dark-navy fjord!
    floe_centers: list[tuple[float, float, float]] = []
    for i in range(135):
        fx = rng_f.uniform(-860.0, 860.0)
        y_shore = tier_y_at(fx, FJORD_SHORE_YREL - 22.0)
        fy = rng_f.uniform(-960.0, min(-220.0, y_shore - 18.0))
        # Keep a recognizable open dark-water ice-breaker approach channel down x ~ -60..+110!
        if -75.0 < fx < 120.0 and fy > y_shore - 190.0 and rng_f.random() < 0.72:
            continue
        is_large = (i < 42)
        rx = rng_f.uniform(22.0, 52.0) if is_large else rng_f.uniform(7.5, 22.0)
        ry = rx * rng_f.uniform(0.45, 0.85)
        thick = rng_f.uniform(0.55, 1.45) if is_large else rng_f.uniform(0.32, 0.85)
        _add_irregular_floe(fx, fy, FJORD_ICE_Z - 0.30, thick, rx, ry, n_pts=rng_f.randint(6, 10), jag=0.30)
        floe_centers.append((fx, fy, max(rx, ry)))

    # 3c. 340 Small irregular brash-ice chunks clustering organically along tabular floe margins!
    for _ in range(340):
        if floe_centers and rng_f.random() < 0.78:
            pcx, pcy, prad = rng_f.choice(floe_centers)
            ang = rng_f.uniform(0.0, math.tau)
            dist = prad * rng_f.uniform(0.85, 1.65)
            bx = pcx + math.cos(ang) * dist
            by = pcy + math.sin(ang) * dist
        else:
            bx = rng_f.uniform(-820.0, 820.0)
            by = rng_f.uniform(-940.0, tier_y_at(bx, FJORD_SHORE_YREL - 18.0))
        if by > tier_y_at(bx, FJORD_SHORE_YREL - 14.0):
            continue
        br = rng_f.uniform(1.6, 5.4)
        _add_irregular_floe(bx, by, FJORD_ICE_Z - 0.22, rng_f.uniform(0.22, 0.55), br, br * rng_f.uniform(0.55, 0.95), n_pts=rng_f.randint(5, 7), jag=0.34)

    # 3d. 14 Sculpted Jagged Glacial Icebergs anchoring the fjord foreground & flanks
    for _ in range(14):
        bx = rng_f.uniform(-740.0, 740.0)
        if abs(bx) < 95.0:
            bx += 150.0 if bx >= 0 else -150.0
        y_shore = tier_y_at(bx, FJORD_SHORE_YREL - 110.0)
        by = rng_f.uniform(-840.0, min(-340.0, y_shore))
        rad_b = rng_f.uniform(11.0, 24.0)
        h_b = rng_f.uniform(6.5, 16.5)
        n_b = rng_f.randint(6, 9)
        base_pts = []
        top_pts = []
        for k in range(n_b):
            a = (math.tau * k) / n_b + rng_f.uniform(-0.15, 0.15)
            r0 = rad_b * rng_f.uniform(0.75, 1.25)
            r1 = r0 * rng_f.uniform(0.20, 0.55)
            base_pts.append(bm_floe.verts.new((bx + math.cos(a) * r0, by + math.sin(a) * r0, FJORD_ICE_Z - 1.2)))
            top_pts.append(bm_floe.verts.new((bx + math.cos(a) * r1, by + math.sin(a) * r1, FJORD_ICE_Z + h_b * rng_f.uniform(0.65, 1.15))))
        apex = bm_floe.verts.new((bx + rng_f.uniform(-3.0, 3.0), by + rng_f.uniform(-3.0, 3.0), FJORD_ICE_Z + h_b * 1.18))
        for k in range(n_b):
            kn = (k + 1) % n_b
            f1 = bm_floe.faces.new((base_pts[k], base_pts[kn], top_pts[kn], top_pts[k]))
            f1.material_index = 1  # Fractured glacial-blue ice cliff face
            f2 = bm_floe.faces.new((top_pts[k], top_pts[kn], apex))
            f2.material_index = 0  # Snow-dusted peak facet

    bmesh.ops.recalc_face_normals(bm_floe, faces=bm_floe.faces)
    floe_mesh = bpy.data.meshes.new("Vesper_Tabular_SeaIce_Floes")
    bm_floe.to_mesh(floe_mesh)
    bm_floe.free()
    floe_mesh.materials.append(env_mats["floe_snow"])
    floe_mesh.materials.append(env_mats["floe_ice_edge"])
    col.objects.link(bpy.data.objects.new("Vesper_Tabular_SeaIce_Floes", floe_mesh))

    # 4. Curved Dark Wet-Heated Basalt Promenades & Civic Plazas across all 3 amphitheater tiers!
    bm_pav = bmesh.new()
    # Curved main E-W promenades hugging the horseshoe bay on Tier 1, Tier 2, Tier 3
    xs_t1 = [float(x) for x in range(-440, 441, 16)]
    xs_t2 = [float(x) for x in range(-420, 421, 14)]
    xs_t3 = [float(x) for x in range(-320, 221, 16)]
    _add_curved_ribbon(bm_pav, xs_t1, TIER1_AVE_YREL, TIER1_Z + 0.08, half_width=7.6, thickness=0.18, mat_idx=0)
    _add_curved_ribbon(bm_pav, xs_t2, TIER2_AVE_YREL, TIER2_Z + 0.08, half_width=8.2, thickness=0.18, mat_idx=0)
    _add_curved_ribbon(bm_pav, xs_t3, TIER3_AVE_YREL, TIER3_Z + 0.08, half_width=8.4, thickness=0.18, mat_idx=0)
    # Brushed titanium snow-melt heated curb strips flanking Tier 2 Caldera Thermal Arcade!
    for curb_off in (-6.6, +6.6):
        _add_curved_ribbon(bm_pav, [float(x) for x in range(-165, 166, 10)], TIER2_AVE_YREL + curb_off, TIER2_Z + 0.11, half_width=0.55, thickness=0.14, mat_idx=1)
    # Glowing amber radiant snow-melt runner strips flanking the central trench grates inside the Thermal Arcade!
    for glow_off in (-1.35, +1.35):
        _add_curved_ribbon(bm_pav, [float(x) for x in range(-152, 153, 8)], TIER2_AVE_YREL + glow_off, TIER2_Z + 0.095, half_width=0.14, thickness=0.06, mat_idx=2)

    # Central N-S Tier 2 Arcade Spine + Sunlit Central Skylight Plaza + Observatory Forecourt Plaza
    for cx, cy, cz, sx, sy, m_i in (
        (0.0, tier_y_at(0.0, TIER2_AVE_YREL), TIER2_Z + 0.09, 34.0, 32.0, 0),
        (0.0, tier_y_at(0.0, 88.0), TIER2_Z + 0.085, 13.5, 178.0, 0),
        (0.0, tier_y_at(0.0, 292.0), TIER3_Z + 0.09, 96.0, 88.0, 0),
    ):
        res = bmesh.ops.create_cube(
            bm_pav, size=1.0,
            matrix=Matrix.Translation((cx, cy, cz - 0.08)) @ Matrix.Diagonal((sx, sy, 0.18, 1.0)),
        )
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = m_i

    bmesh.ops.recalc_face_normals(bm_pav, faces=bm_pav.faces)
    pav_mesh = bpy.data.meshes.new("Vesper_Curved_Heated_Promenades")
    bm_pav.to_mesh(pav_mesh)
    bm_pav.free()
    pav_mesh.materials.append(env_mats["pavement_heated"])
    pav_mesh.materials.append(env_mats["pavement_curb"])
    pav_mesh.materials.append(env_mats["pad_amber"])
    col.objects.link(bpy.data.objects.new("Vesper_Curved_Heated_Promenades", pav_mesh))

    # 5. 3 Cleared Heated-Titanium Curved High-Mesa Starport Landing Pads (ZERO helicopter 'H'!)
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


def build_cliffside_funicular_systems(
    col: bpy.types.Collection,
    site: dict[str, Any],
    vf_mats: dict[str, bpy.types.Material],
) -> int:
    """Builds REAL cliffside diagonal steel cable-funicular trestle tracks, twin tensioned
    suspension cables, copper geothermal cliff risers & illuminated mid-climb panoramic gondola cabs
    climbing between the stepped basalt-and-snow terraces!"""
    slot_keys = [
        "vf_glacial_basalt",
        "vf_icebreaker_armor",
        "vf_dark_frame",
        "vf_slate_titanium",
        "vf_geothermal_copper",
        "vf_frosted_glass",
        "vf_glow_warm_win",
        "vf_glow_amber",
        "vf_glow_cyan_tel",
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
        if ev.get("domain") != "terrace_funicular":
            continue
        for s_idx, span in enumerate(ev.get("cliff_spans", [])):
            p0 = Vector(span["from"])
            p1 = Vector(span["to"])
            yaw_rad = math.radians(float(span.get("yaw_deg", 0.0)))
            right = Vector((math.cos(yaw_rad), math.sin(yaw_rad), 0.0))

            # 1. Twin inclined steel box-girder guide rails climbing cleanly up the basalt cliff!
            for side in (-1.65, +1.65):
                _add_beam(p0 + right * side + Vector((0, 0, 0.8)), p1 + right * side + Vector((0, 0, 0.8)), 0.42, 0.65, "vf_icebreaker_armor")
                # Side safety walkway rail
                _add_beam(p0 + right * (side * 1.48) + Vector((0, 0, 1.6)), p1 + right * (side * 1.48) + Vector((0, 0, 1.6)), 0.14, 0.18, "vf_dark_frame")

            # 2. Cross-tie steel sleepers + anchored basalt & steel A-frame cliff trestle piers
            n_ties = 14
            for ti in range(n_ties + 1):
                frac = ti / n_ties
                pt = p0.lerp(p1, frac) + Vector((0, 0, 0.55))
                _add_beam(pt - right * 2.4, pt + right * 2.4, 0.36, 0.28, "vf_dark_frame")
                if ti in (3, 6, 9, 11):
                    # Heavy vertical/battered trestle legs plunging cleanly into the steep cliff face
                    for side in (-1.65, +1.65):
                        leg_top = pt + right * side
                        leg_bot = leg_top - Vector((0, 0, 11.5)) + right * (side * 0.25)
                        _add_beam(leg_top, leg_bot, 0.58, 0.58, "vf_glacial_basalt")
                    # X-bracing between twin trestle piers
                    _add_beam(pt - right * 1.65, pt + right * 1.65 - Vector((0, 0, 5.5)), 0.22, 0.22, "vf_dark_frame")
                    _add_beam(pt + right * 1.65, pt - right * 1.65 - Vector((0, 0, 5.5)), 0.22, 0.22, "vf_dark_frame")

            # 3. Twin tensioned overhead steel suspension & haulage cables between lower & upper bullwheels!
            c0_hi = p0 + Vector((0, 0, 21.6))
            c1_hi = p1 + Vector((0, 0, 5.6))
            n_cat = 10
            for side in (-1.25, +1.25, -0.32, +0.32):
                is_main = abs(side) > 0.8
                thick = 0.14 if is_main else 0.09
                sag_amp = 1.45 if is_main else 0.95
                for ci in range(n_cat):
                    f0 = ci / n_cat
                    f1 = (ci + 1) / n_cat
                    q0 = c0_hi.lerp(c1_hi, f0) + right * side - Vector((0, 0, sag_amp * 4.0 * f0 * (1.0 - f0)))
                    q1 = c0_hi.lerp(c1_hi, f1) + right * side - Vector((0, 0, sag_amp * 4.0 * f1 * (1.0 - f1)))
                    _add_beam(q0, q1, thick, thick, "vf_dark_frame")

            # 4. Twin insulated copper geothermal cliff-riser pipes hugging the cliff flank!
            for r_off in (3.1, 3.8):
                _add_beam(p0 + right * r_off + Vector((0, 0, 1.2)), p1 + right * r_off + Vector((0, 0, 1.2)), 0.34, 0.34, "vf_geothermal_copper")

            # 5. Illuminated Panoramic Funicular Gondola Cab suspended mid-climb along the diagonal span!
            t_cab = 0.46 if s_idx == 0 else 0.56
            # Track deck point & overhead suspension cable point directly above cab
            cab_track = p0.lerp(p1, t_cab) + Vector((0, 0, 1.25))
            cab_cable = c0_hi.lerp(c1_hi, t_cab) - Vector((0, 0, 1.45 * 4.0 * t_cab * (1.0 - t_cab)))
            # Leveled panoramic cabin body (`4.2 x 5.0 x 3.2 m`) resting cleanly on inclined wedge bogie
            bogie_ctr = cab_track + Vector((0, 0, 0.85))
            cab_ctr = cab_track + Vector((0, 0, 2.75))
            _add_box(bogie_ctr, (3.6, 4.4, 0.75), yaw_rad, "vf_dark_frame")
            _add_box(cab_ctr - Vector((0, 0, 1.35)), (4.4, 5.2, 0.42), yaw_rad, "vf_slate_titanium")
            _add_box(cab_ctr + Vector((0, 0, 1.45)), (4.5, 5.3, 0.45), yaw_rad, "vf_slate_titanium")
            # Panoramic frosted glass + glowing 2900K warm habitable interior core!
            _add_box(cab_ctr, (4.15, 4.90, 2.45), yaw_rad, "vf_frosted_glass")
            _add_box(cab_ctr, (3.45, 4.15, 1.95), yaw_rad, "vf_glow_warm_win")
            # Corner titanium structural mullions + glowing amber nose/tail clearance bars + cyan stripe
            for sx in (-2.05, +2.05):
                for sy in (-2.42, +2.42):
                    off_v = right * sx + Vector((-math.sin(yaw_rad), math.cos(yaw_rad), 0.0)) * sy
                    _add_box(cab_ctr + off_v, (0.28, 0.28, 2.65), yaw_rad, "vf_dark_frame")
            _add_box(cab_ctr - Vector((0, 0, 1.05)), (4.48, 5.36, 0.16), yaw_rad, "vf_glow_amber")
            _add_box(cab_ctr + Vector((0, 0, 1.15)), (4.48, 5.36, 0.14), yaw_rad, "vf_glow_cyan_tel")

            # Articulated overhead steel suspension hanger mast linking cab roof to diagonal suspension cables!
            roof_top = cab_ctr + Vector((0, 0, 1.65))
            for side in (-1.25, +1.25):
                _add_beam(roof_top + right * (side * 0.7), cab_cable + right * side, 0.24, 0.24, "vf_icebreaker_armor")
            _add_box(cab_cable, (3.2, 1.8, 0.55), yaw_rad, "vf_geothermal_copper")
            span_count += 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    f_mesh = bpy.data.meshes.new("Vesper_Cliffside_Funicular_Tracks")
    bm.to_mesh(f_mesh)
    bm.free()
    for sk in slot_keys:
        f_mesh.materials.append(vf_mats[sk])
    f_mesh["mk_slot_keys"] = json.dumps(slot_keys)
    col.objects.link(bpy.data.objects.new("Vesper_Cliffside_Funicular_Tracks", f_mesh))
    return span_count


# ===========================================================================
# 3. 100% Real Multi-Kit GLB Importer (ZERO Grey Cube Fallbacks!)
# ===========================================================================
def build_glb_path_index() -> dict[str, str]:
    """Builds a complete `part_id -> absolute .glb path` index from `modular_master_registry.json`,
    all priority kit directories (`vesper_glacier_city_kit`, `micro_kit*`, `urban_street_kit`,
    `groundworks_kit`), and a recursive scan of `SourceAssets/generated/loc_kit/`."""
    index: dict[str, str] = {}

    # 1. Exact paths declared in `modular_master_registry.json`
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

    # 2. Priority kit folders
    for dn in PRIORITY_KIT_DIRS:
        kdir = os.path.join(LOC_KIT_DIR, dn)
        if not os.path.isdir(kdir):
            continue
        for fn in os.listdir(kdir):
            if fn.endswith(".glb"):
                pid = fn[:-4]
                index.setdefault(pid, os.path.join(kdir, fn))

    # 3. Full recursive scan of `SourceAssets/generated/loc_kit/` so zero valid GLBs are ever missed
    if os.path.isdir(LOC_KIT_DIR):
        for p in Path(LOC_KIT_DIR).rglob("*.glb"):
            index.setdefault(p.stem, str(p))

    return index


def _remap_glb_material_key(mat_name: str, part_id: str, slot_idx: int) -> str:
    """Maps any imported GLB material slot onto our rich arctic-industrial `vf_*` PBR material library
    so every imported micro_kit / groundworks / streetscape mesh matches Vesper seamlessly & glows at dusk!"""
    ml = mat_name.lower()
    pl = part_id.lower()

    if any(t in ml for t in ("teal", "cyan", "holo", "screen", "nav", "ui_")):
        return "vf_glow_cyan_tel"
    if any(t in ml for t in ("amber", "strobe", "lantern", "signage", "accent_red", "neon", "emi_amber")):
        return "vf_glow_amber"
    if any(t in ml for t in ("warm_led", "emi_warm", "glow", "emissive", "light")):
        return "vf_glow_warm_win"
    if any(t in ml for t in ("glass", "pano", "window", "solar_pv")):
        return "vf_frosted_glass"
    if any(t in ml for t in ("brass", "bronze", "copper", "champagne", "gold", "cedar", "walnut", "wood", "terracotta")):
        return "vf_geothermal_copper"
    if any(t in ml for t in ("basalt", "retaining", "concrete", "plinth", "travertine", "curb", "stone")):
        return "vf_glacial_basalt"
    if any(t in ml for t in ("grate", "trench", "drain", "deck")):
        return "vf_grate_deck"
    if any(t in ml for t in ("white", "ceramic", "hull_white", "canvas", "awning")):
        return "vf_frost_cladding"
    if any(t in ml for t in ("slate", "silver", "titanium", "ti_", "chrome")):
        return "vf_slate_titanium"
    if any(t in ml for t in ("rust", "corrugated", "grime")):
        return "vf_shanty_corrugated"
    if any(t in ml for t in ("dark", "iron", "gunmetal", "seam", "frame", "black")):
        return "vf_dark_frame"

    # Multi-primitive GLBs exported with empty material names (`mats == 0`) get curated multi-material variety!
    if pl.startswith("mku_"):
        cycle = ("vf_shanty_corrugated", "vf_dark_frame", "vf_icebreaker_armor", "vf_glow_amber")
        return cycle[slot_idx % len(cycle)]
    if pl.startswith("mkhs_"):
        cycle = ("vf_geothermal_copper", "vf_frost_cladding", "vf_frosted_glass", "vf_glow_warm_win")
        return cycle[slot_idx % len(cycle)]
    if pl.startswith("mktr_"):
        cycle = ("vf_slate_titanium", "vf_dark_frame", "vf_frosted_glass", "vf_glow_cyan_tel", "vf_glow_amber")
        return cycle[slot_idx % len(cycle)]
    if pl.startswith("gw_"):
        return "vf_glacial_basalt" if slot_idx % 2 == 0 else "vf_icebreaker_armor"
    if "bollard" in pl or "floodlight" in pl:
        return ("vf_dark_frame", "vf_icebreaker_armor", "vf_glow_amber")[slot_idx % 3]
    cycle_def = ("vf_slate_titanium", "vf_dark_frame", "vf_frost_cladding", "vf_geothermal_copper")
    return cycle_def[slot_idx % len(cycle_def)]


def import_real_glb_mesh(
    part_id: str,
    glb_path: str,
    vf_mats_day: dict[str, bpy.types.Material],
) -> bpy.types.Mesh | None:
    """Imports a real `.glb` asset cleanly into ONE baked local-origin multi-material `bpy.types.Mesh`
    with `Coat Weight = 0.0` and `mk_slot_keys` tagged for live Day/Dusk material switching."""
    if not os.path.isfile(glb_path):
        return None
    before_objs = set(bpy.data.objects)
    before_meshes = set(bpy.data.meshes)
    before_mats = set(bpy.data.materials)

    try:
        bpy.ops.import_scene.gltf(filepath=glb_path)
    except Exception as exc:
        print(f"[preview_vesper_frostveil] WARN: Failed to import GLB {glb_path}: {exc}", flush=True)
        return None

    bpy.context.view_layer.update()
    new_objs = [o for o in bpy.data.objects if o not in before_objs]
    mesh_objs = [o for o in new_objs if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0]
    if not mesh_objs:
        for o in new_objs:
            bpy.data.objects.remove(o, do_unlink=True)
        return None

    # Bake every imported child mesh into local space & assign rich Vesper arctic PBR materials
    baked_objs: list[bpy.types.Object] = []
    slot_keys_by_obj: list[list[str]] = []
    for obj_i, o in enumerate(mesh_objs):
        m_copy = o.data.copy()
        m_copy.transform(o.matrix_world)
        m_copy.update()
        # Remap every material slot cleanly onto our procedural arctic PBR library
        orig_mats = list(m_copy.materials)
        m_copy.materials.clear()
        keys_here: list[str] = []
        if not orig_mats:
            sk = _remap_glb_material_key("", part_id, obj_i)
            m_copy.materials.append(vf_mats_day[sk])
            keys_here.append(sk)
        else:
            for si, mat in enumerate(orig_mats):
                mname = mat.name if mat is not None else ""
                sk = _remap_glb_material_key(mname, part_id, si + obj_i)
                m_copy.materials.append(vf_mats_day[sk])
                keys_here.append(sk)
        slot_keys_by_obj.append(keys_here)
        bo = bpy.data.objects.new(f"__imp_{part_id}_{obj_i}", m_copy)
        bpy.context.scene.collection.objects.link(bo)
        baked_objs.append(bo)

    # Remove original imported glTF hierarchy nodes
    for o in new_objs:
        if o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)

    # Join all child meshes cleanly into ONE single instanced mesh datablock!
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

    # Record exact slot keys matching `final_mesh.materials` for live dusk emission switching!
    mat_to_key = {m: k for k, m in vf_mats_day.items()}
    final_slot_keys = [mat_to_key.get(m, "vf_slate_titanium") for m in final_mesh.materials]
    final_mesh["mk_slot_keys"] = json.dumps(final_slot_keys)
    for m in final_mesh.materials:
        _zero_coat(m)

    bpy.data.objects.remove(joined_obj, do_unlink=True)

    # Clean up unused temporary imported GLB stub meshes/materials to keep memory spotless
    for m in list(bpy.data.meshes):
        if m not in before_meshes and m != final_mesh and m.users == 0:
            bpy.data.meshes.remove(m)
    for mat in list(bpy.data.materials):
        if mat not in before_mats and mat.users == 0:
            bpy.data.materials.remove(mat)

    return final_mesh


# ===========================================================================
# 4. Multi-Sphere Soft Volumetric Billowing Geothermal Steam Plumes
# ===========================================================================
def build_billowing_steam_variants(env_mats: dict[str, bpy.types.Material]) -> list[bpy.types.Mesh]:
    """Builds 3 distinct organic multi-sphere billowing geothermal steam plume meshes (ZERO cones!).

    Each plume consists of 6 overlapping organically displaced icospheres expanding and drifting
    gently downwind (`+X`, `-Y`) so the Fresnel-faded shader dissolves into realistic alpine steam!
    """
    variants: list[bpy.types.Mesh] = []
    # (z_center, radius, downwind_x, downwind_y, z_squash)
    puff_profiles = [
        [
            (0.9,  1.05, 0.00,  0.00, 1.05),
            (2.8,  1.65, 0.75, -0.35, 0.96),
            (5.4,  2.40, 1.95, -0.85, 0.92),
            (8.6,  3.20, 3.60, -1.45, 0.88),
            (12.2, 3.95, 5.70, -2.15, 0.84),
            (16.0, 4.55, 8.20, -2.95, 0.80),
        ],
        [
            (0.8,  0.98, 0.00,  0.00, 1.08),
            (2.6,  1.58, 0.55, -0.42, 0.95),
            (5.1,  2.35, 1.60, -1.10, 0.90),
            (8.2,  3.15, 3.15, -1.85, 0.86),
            (11.6, 3.85, 5.10, -2.65, 0.82),
            (15.4, 4.45, 7.40, -3.55, 0.78),
        ],
        [
            (1.0,  1.10, 0.00,  0.00, 1.02),
            (3.1,  1.75, 0.90, -0.25, 0.94),
            (5.9,  2.55, 2.30, -0.65, 0.90),
            (9.2,  3.35, 4.15, -1.15, 0.85),
            (12.9, 4.10, 6.45, -1.75, 0.82),
            (16.8, 4.75, 9.10, -2.45, 0.76),
        ],
    ]

    for vi, puffs in enumerate(puff_profiles):
        bm = bmesh.new()
        for pi, (pz, rad, dx, dy, zsq) in enumerate(puffs):
            res = bmesh.ops.create_icosphere(
                bm, subdivisions=3, radius=rad,
                matrix=Matrix.Translation((dx, dy, pz)) @ Matrix.Diagonal((1.08, 0.96, zsq, 1.0)),
            )
            # Subtle organic cloud-billow vertex displacement so spheres never look geometric!
            ph = (vi + 1) * 2.1 + pi * 1.37
            for v in res["verts"]:
                co = v.co
                wobble = (
                    0.13 * math.sin(co.x * 0.95 + ph) * math.cos(co.y * 0.85 - ph)
                    + 0.08 * math.sin(co.z * 1.15 + co.x * 0.65)
                )
                d_vec = co - Vector((dx, dy, pz))
                v.co = Vector((dx, dy, pz)) + d_vec * (1.0 + wobble)
        for f in bm.faces:
            f.smooth = True
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        m = bpy.data.meshes.new(f"Vesper_Steam_Plume_{vi}")
        bm.to_mesh(m)
        bm.free()
        m.materials.append(env_mats["steam"])
        m.use_fake_user = True
        variants.append(m)
    return variants


# ===========================================================================
# 5. Scene Composition, Arctic Lighting & Cycles OptiX Rendering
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


def setup_vesper_sky_and_lights(scene: bpy.types.Scene, col_lights: bpy.types.Collection, *, dusk: bool) -> None:
    for obj in list(col_lights.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("Vesper_Arctic_Sky")
        scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    elev = pbr._map_range(nt, sep.outputs["Z"], 0.0, 0.55, 0.0, 1.0, clamp=True)

    if not dusk:
        # Crisp low-angle arctic golden daylight sky (rich cobalt zenith -> warm golden-ice horizon)
        sky_col = pbr._mix_rgba(nt, "MIX", elev, (0.86, 0.88, 0.90), (0.12, 0.34, 0.66))
        bg.inputs["Strength"].default_value = 0.98
        nt.links.new(sky_col, bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

        # Dramatic raking low-angle arctic golden sunlight carving shadows across jagged peaks & cliff terraces!
        add_light(col_lights, "Vesper_Arctic_Sun", "SUN", (-760.0, -880.0, 360.0), energy=4.8, color=(1.00, 0.84, 0.62), target=(0.0, 140.0, 26.0), angle_deg=1.3)
        add_light(col_lights, "Vesper_Sky_IceBounce", "SUN", (+580.0, -640.0, 340.0), energy=0.62, color=(0.52, 0.76, 1.00), target=(0.0, 140.0, 20.0), angle_deg=15.0)
    else:
        # Dramatic arctic alpenglow twilight + luminous emerald-cyan northern aurora ribbons!
        n_aur = nt.nodes.new("ShaderNodeTexNoise")
        n_aur.inputs["Scale"].default_value = 3.8
        n_aur.inputs["Detail"].default_value = 5.0
        nt.links.new(tc.outputs["Generated"], n_aur.inputs["Vector"])
        aur_band = pbr._map_range(nt, sep.outputs["Z"], 0.16, 0.48, 0.0, 1.0, clamp=True)
        aur_w = pbr._math(nt, "MULTIPLY", aur_band, pbr._map_range(nt, n_aur.outputs["Fac"], 0.44, 0.76, 0.0, 0.58, clamp=True), use_clamp=True)
        twi_base = pbr._mix_rgba(nt, "MIX", elev, (0.46, 0.25, 0.22), (0.03, 0.09, 0.18))
        twi_aur = pbr._mix_rgba(nt, "MIX", aur_w, twi_base, (0.16, 0.90, 0.72))
        bg.inputs["Strength"].default_value = 0.74
        nt.links.new(twi_aur, bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

        add_light(col_lights, "Vesper_Alpenglow_Rim", "SUN", (-940.0, -560.0, 180.0), energy=1.75, color=(1.00, 0.52, 0.22), target=(0.0, 160.0, 32.0), angle_deg=2.2)
        add_light(col_lights, "Vesper_Aurora_Fill", "SUN", (0.0, 920.0, 540.0), energy=0.48, color=(0.24, 0.80, 0.74), target=(0.0, 120.0, 20.0), angle_deg=18.0)

    # Warm amber 2700K geothermal street, arcade, funicular & starport practical lights!
    mult = 2.5 if dusk else 1.0
    for ax in (-120.0, -80.0, -45.0, -18.0, 0.0, 18.0, 45.0, 80.0, 120.0):
        add_light(col_lights, f"Arcade_Warm_{int(ax)}", "POINT", (ax, tier_y_at(ax, TIER2_AVE_YREL), TIER2_Z + 7.2), energy=26000.0 * mult, color=(1.00, 0.62, 0.20), size=2.2)
    add_light(col_lights, "Spire_Warm_Base", "POINT", (0.0, tier_y_at(0.0, 332.0), TIER3_Z + 9.0), energy=40000.0 * mult, color=(1.00, 0.74, 0.36), size=3.4)
    add_light(col_lights, "Funicular_Mid_Warm", "POINT", (0.0, tier_y_at(0.0, -32.0), TIER1_Z + 12.0), energy=34000.0 * mult, color=(1.00, 0.64, 0.22), size=2.8)
    add_light(col_lights, "Funicular_Upper_Cyan", "POINT", (0.0, tier_y_at(0.0, -6.0), TIER2_Z + 4.5), energy=22000.0 * mult, color=(0.24, 0.84, 0.98), size=2.4)
    add_light(col_lights, "Geothermal_Works_Glow", "POINT", (325.0, tier_y_at(325.0, -150.0), TIER1_Z + 14.0), energy=48000.0 * mult, color=(1.00, 0.52, 0.14), size=4.2)
    for pad in STARPORT_PADS:
        px, py, pz = pad["centre"]
        add_light(col_lights, f"Starport_{pad['name']}", "POINT", (px, py, pz + 13.0), energy=32000.0 * mult, color=(1.00, 0.66, 0.26), size=4.0)


def compose_frostveil_scene(scene: bpy.types.Scene) -> dict[str, Any]:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(scene.collection.children):
        scene.collection.children.unlink(col)

    col_env = bpy.data.collections.new("VF_GlacialEnvironment")
    col_funic = bpy.data.collections.new("VF_CliffsideFuniculars")
    col_city = bpy.data.collections.new("VF_FrostveilCity")
    col_steam = bpy.data.collections.new("VF_GeothermalSteam")
    col_lights = bpy.data.collections.new("VF_Lights")
    for c in (col_env, col_funic, col_city, col_steam, col_lights):
        scene.collection.children.link(c)

    site = json.loads(Path(SITE_JSON).read_text(encoding="utf-8"))
    part_ids: list[str] = site["block_part_ids"]

    env_mats_day = build_vesper_environment_materials(dusk=False)
    env_mats_dusk = build_vesper_environment_materials(dusk=True)
    build_vesper_fjord_terrain(col_env, env_mats_day)

    # 1. Build all 16 bespoke `vf_*` arctic-industrial PBR meshes live in-memory!
    vf_mats_day = vfk.build_vf_materials(dusk=False)
    vf_mats_dusk = vfk.build_vf_materials(dusk=True)
    mesh_cache, _kit_man = vfk.build_vesper_glacier_cache(vf_mats_day, verbose=True)

    # 2. Load 100% REAL `.glb` meshes for ALL non-`vf_*` part IDs from `loc_kit/` (ZERO placeholder boxes!)
    glb_index = build_glb_path_index()
    glb_loaded = 0
    missing_skipped: list[str] = []
    for pid in part_ids:
        if pid in mesh_cache:
            continue
        glb_path = glb_index.get(pid)
        if glb_path:
            imported = import_real_glb_mesh(pid, glb_path, vf_mats_day)
            if imported is not None:
                mesh_cache[pid] = imported
                glb_loaded += 1
                continue
        missing_skipped.append(pid)

    if missing_skipped:
        print(
            f"[preview_vesper_frostveil] WARN: Skipped {len(missing_skipped)} missing non-GLB parts "
            f"(ZERO grey cube fallbacks drawn!): {missing_skipped}",
            flush=True,
        )
    else:
        print(
            f"[preview_vesper_frostveil] 100% REAL MESH RESOLUTION: 16 bespoke vf_* + "
            f"{glb_loaded} real imported GLB kits (0 missing, 0 placeholder cubes!)",
            flush=True,
        )

    # 3. Build real physical cliffside diagonal steel cable-funicular trestles, cables & gondolas!
    funic_spans = build_cliffside_funicular_systems(col_funic, site, vf_mats_day)

    # 4. Build 3 multi-sphere soft volumetric billowing geothermal steam plume variants!
    steam_variants = build_billowing_steam_variants(env_mats_day)

    # 5. Instantiate ALL city HISM rows from `Content/Places/vesper_frostveil_v1.json`
    placed = 0
    steam_count = 0
    for idx, row in enumerate(site["instances"]):
        pid = part_ids[int(row[0])]
        mesh = mesh_cache.get(pid)
        if mesh is None:
            continue  # NEVER draw a grey placeholder cube!

        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        pitch = float(row[6]) if len(row) >= 7 else 0.0
        roll = float(row[7]) if len(row) >= 8 else 0.0
        sc = float(row[8]) if len(row) >= 9 else 1.0

        obj = bpy.data.objects.new(f"VF_{idx}", mesh)
        obj.location = (x, y, z)
        obj.rotation_euler = (math.radians(pitch), math.radians(roll), math.radians(yaw))
        obj.scale = (sc, sc, sc)
        col_city.objects.link(obj)
        placed += 1

        # Add soft multi-sphere billowing geothermal steam puffs drifting downwind from vent stacks & grates!
        if pid == "vf_geothermal_vent_stack":
            sm = steam_variants[steam_count % len(steam_variants)]
            st = bpy.data.objects.new(f"VF_Steam_{steam_count}", sm)
            st.location = (x, y, z + 14.3)
            st.rotation_euler = (0.0, 0.0, math.radians(((idx * 19) % 28) - 14.0))
            sc_v = 1.05 + 0.16 * (steam_count % 3)
            st.scale = (sc_v, sc_v, sc_v * 1.12)
            st.visible_shadow = False
            col_steam.objects.link(st)
            steam_count += 1
        elif pid == "vf_geothermal_conduit" and idx % 7 == 0:
            sm = steam_variants[steam_count % len(steam_variants)]
            st = bpy.data.objects.new(f"VF_Steam_{steam_count}", sm)
            st.location = (x, y, z + 0.8)
            st.rotation_euler = (0.0, 0.0, math.radians(((idx * 23) % 36) - 18.0))
            st.scale = (0.28, 0.28, 0.26)
            st.visible_shadow = False
            col_steam.objects.link(st)
            steam_count += 1
        elif pid == "mkst_recessed_trench_drain_grate_4m" and abs(z - TIER2_Z) < 1.0 and idx % 4 == 0:
            # Subtle low warm steam wisps rising out of heated snow-melt grates inside the Thermal Arcade!
            sm = steam_variants[steam_count % len(steam_variants)]
            st = bpy.data.objects.new(f"VF_Steam_{steam_count}", sm)
            st.location = (x, y, z + 0.12)
            st.rotation_euler = (0.0, 0.0, math.radians((idx * 31) % 360))
            st.scale = (0.16, 0.16, 0.14)
            st.visible_shadow = False
            col_steam.objects.link(st)
            steam_count += 1

    setup_vesper_sky_and_lights(scene, col_lights, dusk=False)
    return {
        "site": site,
        "col_lights": col_lights,
        "vf_mats_day": vf_mats_day,
        "vf_mats_dusk": vf_mats_dusk,
        "env_mats_day": env_mats_day,
        "env_mats_dusk": env_mats_dusk,
        "placed": placed,
        "glb_loaded": glb_loaded,
        "missing_skipped": len(missing_skipped),
        "funic_spans": funic_spans,
        "steam_count": steam_count,
    }


def switch_materials_dusk(ctx: dict[str, Any], *, dusk: bool) -> None:
    src = ctx["vf_mats_dusk"] if dusk else ctx["vf_mats_day"]
    env_src = ctx["env_mats_dusk"] if dusk else ctx["env_mats_day"]
    for mesh in bpy.data.meshes:
        if mesh.name.startswith("Vesper_Steam_Plume_") and len(mesh.materials) >= 1:
            mesh.materials[0] = env_src["steam"]
            continue
        if mesh.name.startswith("PadGlow_") and len(mesh.materials) >= 1:
            mesh.materials[0] = env_src["pad_amber"]
            continue
        if mesh.name == "Vesper_Curved_Heated_Promenades" and len(mesh.materials) >= 3:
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
    # Ensure sufficient transparent bounces for stacked multi-sphere volumetric steam puffs!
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
        cam_data = bpy.data.cameras.new("VF_Camera")
        cam_obj = bpy.data.objects.new("VF_Camera", cam_data)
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
            "filename": "vf_v1_1_glacier_city_aerial.jpg",
            "title": "1. Curved Glacial Amphitheater & Fjord Ice Aerial",
            "dusk": False,
            "eye": (-490.0, -560.0, 265.0),
            "target": (20.0, 145.0, 28.0),
            "lens": 26.0,
            "exposure": -0.08,
            "desc": "High 3/4 alpine fjord aerial over dark arctic navy water & fractured irregular sea-ice floes framing the curved horseshoe 3-terrace amphitheater, dark basalt retaining cliffs & jagged ridged-multifractal peaks",
        },
        {
            "id": 2,
            "filename": "vf_v1_2_thermal_arcade_eyelevel.jpg",
            "title": "2. Caldera Thermal Arcade Market Eye-Level (Z=+18m)",
            "dusk": False,
            "eye": (s2_ex, round(tier_y_at(s2_ex, TIER2_AVE_YREL) - 1.6, 2), TIER2_Z + 2.25),
            "target": (s2_tx, round(tier_y_at(s2_tx, TIER2_AVE_YREL) - 1.5, 2), TIER2_Z + 7.6),
            "lens": 22.0,
            "exposure": 0.06,
            "desc": "Eye-level walk down the lively curved Caldera Thermal Arcade framed by glowing amber vaulted canopies, heated basalt paving, snow-melt grates, illuminated market kiosks, bistro seating, crates, benches & towering glacial spires ahead",
        },
        {
            "id": 3,
            "filename": "vf_v1_3_aurora_observatory_citadel.jpg",
            "title": "3. Aurora Observatory Spire & Biodomes (Z=+38m)",
            "dusk": False,
            "eye": (-52.0, round(tier_y_at(-52.0, 242.0), 2), TIER3_Z + 11.5),
            "target": (2.0, round(tier_y_at(2.0, 354.0), 2), TIER3_Z + 24.0),
            "lens": 24.0,
            "exposure": -0.05,
            "desc": "Unobstructed sunlit hero vista across the Observatory Forecourt showcasing the 54m 62-deg snow-shedding Aurora Observatory Spire, heated geodesic biodomes, Citadel Council Hall, curved Windbreak Wall & jagged alpine peaks",
        },
        {
            "id": 4,
            "filename": "vf_v1_4_cliffside_funicular_terraces.jpg",
            "title": "4. Cliffside Cable-Funicular & Basalt Terraces",
            "dusk": False,
            "eye": (-64.0, round(tier_y_at(-64.0, -96.0), 2), TIER1_Z + 14.5),
            "target": (6.0, round(tier_y_at(6.0, 26.0), 2), TIER2_Z + 9.0),
            "lens": 25.0,
            "exposure": -0.02,
            "desc": "Sweeping diagonal 3/4 cliffside perch showcasing the armored cable-funicular lift towers, inclined steel trestle rails, tensioned suspension cables & glowing mid-climb panoramic gondola cab ascending the stepped dark-basalt cliffs",
        },
        {
            "id": 5,
            "filename": "vf_v1_5_micro_gradient_shanty_vs_geothermal.jpg",
            "title": "5. 64-Cell Gradient: Shanty Crag vs. Geothermal",
            "dusk": False,
            "eye": (-475.0, -285.0, 96.0),
            "target": (85.0, -35.0, 14.0),
            "lens": 24.0,
            "exposure": -0.06,
            "desc": "Sweeping curved micro-neighborhood contrast from gritty corrugated West Rime-Silt Shanty Crag across the curving Fjord Ice-Harbor toward steaming East Deep-Bore Geothermal Works & upscale biodomes above",
        },
        {
            "id": 6,
            "filename": "vf_v1_6_arctic_dusk_geothermal_glow.jpg",
            "title": "6. Arctic Alpenglow Dusk & Billowing Steam",
            "dusk": True,
            "eye": (485.0, -355.0, 162.0),
            "target": (-20.0, 170.0, 28.0),
            "lens": 25.0,
            "exposure": 0.18,
            "desc": "Arctic twilight vista across the curved Frostveil amphitheater & dark-navy ice-floe fjord featuring blazing amber geothermal conduits, soft billowing amber-underlit steam puffs, glowing domes & High-Mesa pads under northern aurora",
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
        "canvas = Image.new('RGB', (W, H), (14, 20, 28))\n"
        "draw = ImageDraw.Draw(canvas)\n"
        "def _font(sz):\n"
        "  for fp in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf', '/System/Library/Fonts/Helvetica.ttc'):\n"
        "    if os.path.isfile(fp):\n"
        "      try: return ImageFont.truetype(fp, sz)\n"
        "      except Exception: pass\n"
        "  return ImageFont.load_default()\n"
        "f_hdr, f_cap = _font(19), _font(13)\n"
        "draw.rectangle([0, 0, W, hdr_h], fill=(20, 30, 44))\n"
        "draw.rectangle([0, hdr_h - 3, W, hdr_h], fill=(240, 152, 54))\n"
        "draw.text((pad + 4, 13), banner_title, fill=(236, 244, 252), font=f_hdr)\n"
        "for idx, (ipath, cap) in enumerate(tiles[:6]):\n"
        "  r, c = divmod(idx, cols)\n"
        "  x0 = pad + c * (tw + pad)\n"
        "  y0 = hdr_h + pad + r * (th + cap_h + pad)\n"
        "  if os.path.isfile(ipath):\n"
        "    im = Image.open(ipath).convert('RGB').resize((tw, th), Image.Resampling.LANCZOS)\n"
        "    canvas.paste(im, (x0, y0))\n"
        "  draw.rectangle([x0, y0 + th, x0 + tw, y0 + th + cap_h], fill=(22, 32, 46))\n"
        "  draw.rectangle([x0, y0 + th, x0 + 5, y0 + th + cap_h], fill=(82, 198, 242) if idx < 5 else (246, 156, 56))\n"
        "  draw.rectangle([x0, y0, x0 + tw - 1, y0 + th + cap_h - 1], outline=(76, 118, 154), width=1)\n"
        "  draw.text((x0 + 11, y0 + th + 7), cap, fill=(234, 242, 250), font=f_cap)\n"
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
    ap = argparse.ArgumentParser(description="Render 6 Frostveil Spire V2 proof shots + 3x2 sheet via Cycles OptiX")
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
        ctx = compose_frostveil_scene(sc)
        build_s = round(time.time() - t_build, 2)
        print(
            f"[preview_vesper_frostveil] Built SINGLE-LOAD V2 scene in {build_s}s "
            f"(instances={ctx['placed']:,}, glb_kits={ctx['glb_loaded']}, "
            f"missing_skipped={ctx['missing_skipped']}, funicular_spans={ctx['funic_spans']}, "
            f"steam_plumes={ctx['steam_count']})",
            flush=True,
        )

        selected = [s for s in all_specs if s["id"] in want_shots]
        selected.sort(key=lambda s: (1 if s["dusk"] else 0, s["id"]))

        summary: dict[str, Any] = {
            "version": "vesper_frostveil_v2",
            "samples": args.samples,
            "resolution": [args.width, args.height],
            "build_s": build_s,
            "glb_loaded": ctx["glb_loaded"],
            "missing_skipped": ctx["missing_skipped"],
            "funicular_spans": ctx["funic_spans"],
            "shots": {},
        }

        cur_dusk = False
        for spec in selected:
            if spec["dusk"] != cur_dusk:
                cur_dusk = spec["dusk"]
                setup_vesper_sky_and_lights(sc, ctx["col_lights"], dusk=cur_dusk)
                switch_materials_dusk(ctx, dusk=cur_dusk)

            t0 = time.time()
            configure_cycles_render(sc, width=args.width, height=args.height, samples=args.samples, exposure=spec["exposure"])
            set_camera(sc, spec["eye"], spec["target"], lens=spec["lens"])
            out_path = os.path.join(OUT_DIR, spec["filename"])
            sc.render.filepath = out_path
            bpy.ops.render.render(write_still=True)
            sz_b = enforce_jpeg_under_limit(out_path, max_bytes=MAX_JPEG_BYTES)
            rs = round(time.time() - t0, 2)
            print(f"[preview_vesper_frostveil] [{spec['id']:02d}/06] Saved {spec['filename']} ({sz_b // 1024} KB) in {rs}s", flush=True)
            summary["shots"][spec["filename"]] = {
                "shot_id": spec["id"],
                "render_s": rs,
                "size_kb": round(sz_b / 1024.0, 1),
                "desc": spec["desc"],
            }

        sum_path = os.path.join(OUT_DIR, "vesper_frostveil_v1_render_summary.json")
        with open(sum_path, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2)

    sheet_path = os.path.join(OUT_DIR, "vf_v1_sheet_6up.jpg")
    tiles = [(os.path.join(OUT_DIR, s["filename"]), s["title"]) for s in all_specs[:6]]
    if all(os.path.isfile(p) for p, _ in tiles):
        sz_s = compose_labeled_3x2_sheet(
            sheet_path,
            "FROSTVEIL SPIRE V2 (VESPER) — CURVED GLACIAL AMPHITHEATER, REAL GLBS, RIDGED PEAKS & CABLE FUNICULARS",
            tiles,
        )
        print(f"[preview_vesper_frostveil] Composed vf_v1_sheet_6up.jpg ({sz_s // 1024} KB)", flush=True)

    print("[preview_vesper_frostveil] Complete!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
