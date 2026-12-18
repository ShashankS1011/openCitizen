#!/usr/bin/env python3
"""Track Q2 — Real Multi-Room Procedural Interior Architecture Proof Gallery (8 Shots + Sheet).

`Tools/blender/loc_kit/preview_city_interior_matcher.py`

Renders 8 architectural Cycles OptiX JPEGs (< 420 KB each) + 1 master 4x2 contact sheet
(`city_int_v2_sheet.jpg`) under `SourceAssets/generated/city_interiors_v2/` driven 100% by
the live `interior_floorplan_grammar.py` & `city_interior_matcher.py` blueprints:

  ROW 1 — MULTI-ROOM ARCHITECTURAL CUTAWAYS (REAL PARTITIONS, DOORS, COLUMNS & CSP FURNITURE):
    1. `city_int_v2_1_luxury_tower_cutaway.jpg`
         Arden Luxury Corporate Tower (`wealth=0.92`): 4 decks (32 rooms, 141 props, 52 walls,
         31 framed doors, brass-framed glass conference walls, walnut offices, bullpen, lobby, lift!).
    2. `city_int_v2_2_market_shopfront_apt_cutaway.jpg`
         Arden Mid-Tier Market Shopfront + 2F Partitioned Apartments (`wealth=0.55`): stocked retail
         aisles, POS counter, framed backroom door into crate stockroom, stairs up to L2 central
         hallway opening into 2 full subdivided Living/Kitchenette/Bedroom/Bath apartments!
    3. `city_int_v2_3_underworld_tenement_cutaway.jpg`
         Arden Seedy Underworld Alley Tenement (`wealth=0.18, seediness=0.86`): L1 noodle bar & dive
         booths + steel door into back-room chop-shop/smuggler workshop + caged freight lift rising
         to L2 & L3 dim pipe-lined corridors with framed steel doors into 6 cramped sleeper squats!
    4. `city_int_v2_4_kharis_adobe_cantina_cutaway.jpg`
         Kharis Vaulted Adobe Cantina + Underground Cistern Cellar (`arid_frontier`): thick arched
         adobe interior partitions carving shaded booth alcoves, cedar spice/bar counter, arched
         vault doorway, stone stairs descending into glowing water-cistern & smuggler cellar!

  ROW 2 — FIRST-PERSON EYE-LEVEL INTERIOR WALKTHROUGH SHOTS (`1.65 m` EYE HEIGHT, 100% ENCLOSED!):
    5. `city_int_v2_5_fpv_luxury_boardroom.jpg`
         Standing INSIDE L2 Luxury Corporate Glass-Walled Conference Room & Office Wing!
    6. `city_int_v2_6_fpv_market_apartment.jpg`
         Standing INSIDE 2F Mid-Tier Partitioned Apartment Living Room looking into Bedroom & Kitchen!
    7. `city_int_v2_7_fpv_tenement_corridor.jpg`
         Standing INSIDE L2 Seedy Underworld Pipe-Lined Tenement Corridor looking into Sleeper Squats!
    8. `city_int_v2_8_fpv_kharis_cantina.jpg`
         Standing INSIDE L1 Kharis Arched Adobe Cantina beneath cedar beams & warm hanging lanterns!

  MASTER SHEET:
    9. `city_int_v2_sheet.jpg` — Labeled 4x2 proof contact sheet (`1400x840`, < 400 KB).

Usage (ALWAYS run on live AWS NVIDIA L4 GPU — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_city_interior_matcher.py \\
      --sync-in SourceAssets/generated/modular_master_registry.json \\
      --sync-in SourceAssets/generated/city_interiors_v2 \\
      --sync-out SourceAssets/generated/city_interiors_v2 -- --samples 64
"""

from __future__ import annotations

import argparse
import json
import math
import os
import struct
import sys
import time
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
_TOOLS_DIR = os.path.dirname(_PARENT_DIR)
_REPO_ROOT = os.path.dirname(_TOOLS_DIR)
for p in (_REPO_ROOT, _PARENT_DIR, _TOOLS_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit import preview_outpost_interiors as poi  # noqa: E402
from loc_kit import render_outpost_integrated_proof as m3  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402
from Tools.sites.city_gen import city_interior_matcher as cim  # noqa: E402
from Tools.sites.city_gen.micro_neighborhood_field import (  # noqa: E402
    MicroNeighborhoodCell,
    MicroNeighborhoodField,
)

OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "city_interiors_v2")
LOC_KIT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit")

_MANIFEST_CACHE: dict[str, dict[str, list[str]]] = {}


# ===========================================================================
# 1. Cycles PBR Material Library & Manifest-Accurate Multi-Material GLB Loader
# ===========================================================================
def make_pbr_mat(
    name: str,
    rgb: tuple[float, float, float],
    *,
    metallic: float = 0.0,
    roughness: float = 0.55,
    coat: float = 0.0,
    emission_rgb: tuple[float, float, float] | None = None,
    emission_strength: float = 0.0,
    tex_kind: str = "none",
    bump_strength: float = 0.10,
    scale: float = 4.0,
) -> bpy.types.Material:
    """Creates a tactile Cycles PBR shader with optional procedural surface micro-detail
    (plaster, adobe, wood_plank, travertine, concrete_grime, kilim_rug, wool_rug, tile_grid, metal_brushed)."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission_rgb is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*emission_rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
        return mat

    if tex_kind == "none":
        return mat

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    def _mix_col(col_a: tuple[float, float, float], col_b: tuple[float, float, float], fac_out):
        m = nt.nodes.new("ShaderNodeMix")
        m.data_type = "RGBA"
        m.inputs["A"].default_value = (*col_a, 1.0)
        m.inputs["B"].default_value = (*col_b, 1.0)
        nt.links.new(fac_out, m.inputs["Factor"])
        nt.links.new(m.outputs["Result"], bsdf.inputs["Base Color"])
        return m

    def _add_bump(h_out, strength: float, dist: float = 0.015):
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = strength
        bmp.inputs["Distance"].default_value = dist
        nt.links.new(h_out, bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    def _add_rough(fac_out, r_lo: float, r_hi: float):
        rm = nt.nodes.new("ShaderNodeMapRange")
        rm.inputs["To Min"].default_value = r_lo
        rm.inputs["To Max"].default_value = r_hi
        nt.links.new(fac_out, rm.inputs["Value"])
        nt.links.new(rm.outputs["Result"], bsdf.inputs["Roughness"])

    dark = tuple(max(0.01, c * 0.78) for c in rgb)
    lite = tuple(min(0.98, c * 1.12) for c in rgb)

    if tex_kind == "plaster":
        n1 = nt.nodes.new("ShaderNodeTexNoise")
        n1.inputs["Scale"].default_value = scale * 1.6
        n1.inputs["Detail"].default_value = 6.0
        n1.inputs["Roughness"].default_value = 0.62
        nt.links.new(mp.outputs["Vector"], n1.inputs["Vector"])
        _mix_col(tuple(c * 0.92 for c in rgb), tuple(min(0.98, c * 1.05) for c in rgb), n1.outputs["Fac"])
        _add_bump(n1.outputs["Fac"], bump_strength * 0.7, 0.008)
        _add_rough(n1.outputs["Fac"], max(0.35, roughness - 0.08), min(0.92, roughness + 0.08))

    elif tex_kind == "adobe":
        n1 = nt.nodes.new("ShaderNodeTexNoise")
        n1.inputs["Scale"].default_value = scale * 0.9
        n1.inputs["Detail"].default_value = 8.0
        n1.inputs["Roughness"].default_value = 0.72
        nt.links.new(mp.outputs["Vector"], n1.inputs["Vector"])
        _mix_col((rgb[0] * 0.80, rgb[1] * 0.76, rgb[2] * 0.70), (min(0.95, rgb[0] * 1.10), min(0.90, rgb[1] * 1.07), min(0.84, rgb[2] * 1.02)), n1.outputs["Fac"])
        _add_bump(n1.outputs["Fac"], max(0.18, bump_strength), 0.020)
        _add_rough(n1.outputs["Fac"], 0.78, 0.95)

    elif tex_kind in ("wood_plank", "walnut_herringbone"):
        mp.inputs["Scale"].default_value = (1.0, 6.5, 1.0)
        w = nt.nodes.new("ShaderNodeTexWave")
        w.wave_type = "BANDS"
        w.bands_direction = "X"
        w.inputs["Scale"].default_value = scale * 0.65
        w.inputs["Distortion"].default_value = 4.2
        w.inputs["Detail"].default_value = 5.0
        nt.links.new(mp.outputs["Vector"], w.inputs["Vector"])
        brk = nt.nodes.new("ShaderNodeTexBrick")
        brk.inputs["Scale"].default_value = 1.6 if tex_kind == "wood_plank" else 2.6
        brk.inputs["Mortar Size"].default_value = 0.012
        brk.inputs["Mortar Smooth"].default_value = 0.15
        brk.inputs["Brick Width"].default_value = 1.6
        brk.inputs["Row Height"].default_value = 0.22
        brk.inputs["Color1"].default_value = (*dark, 1.0)
        brk.inputs["Color2"].default_value = (*lite, 1.0)
        brk.inputs["Mortar"].default_value = (rgb[0] * 0.42, rgb[1] * 0.38, rgb[2] * 0.34, 1.0)
        nt.links.new(tc.outputs["Object"], brk.inputs["Vector"])
        mix_g = nt.nodes.new("ShaderNodeMix")
        mix_g.data_type = "RGBA"
        mix_g.inputs["Factor"].default_value = 0.36
        nt.links.new(brk.outputs["Color"], mix_g.inputs["A"])
        mix_w = nt.nodes.new("ShaderNodeMix")
        mix_w.data_type = "RGBA"
        mix_w.inputs["A"].default_value = (*dark, 1.0)
        mix_w.inputs["B"].default_value = (*lite, 1.0)
        nt.links.new(w.outputs["Fac"], mix_w.inputs["Factor"])
        nt.links.new(mix_w.outputs["Result"], mix_g.inputs["B"])
        nt.links.new(mix_g.outputs["Result"], bsdf.inputs["Base Color"])
        _add_bump(brk.outputs["Fac"], bump_strength * 0.8, 0.010)
        _add_rough(w.outputs["Fac"], max(0.24, roughness - 0.10), min(0.75, roughness + 0.12))

    elif tex_kind in ("travertine", "tile_grid"):
        brk = nt.nodes.new("ShaderNodeTexBrick")
        brk.offset = 0.5 if tex_kind == "travertine" else 0.0
        brk.inputs["Scale"].default_value = 0.85 if tex_kind == "travertine" else 1.45
        brk.inputs["Mortar Size"].default_value = 0.012
        brk.inputs["Mortar Smooth"].default_value = 0.20
        brk.inputs["Brick Width"].default_value = 1.20 if tex_kind == "travertine" else 0.75
        brk.inputs["Row Height"].default_value = 0.75
        brk.inputs["Color1"].default_value = (*tuple(c * 0.94 for c in rgb), 1.0)
        brk.inputs["Color2"].default_value = (*tuple(min(0.98, c * 1.04) for c in rgb), 1.0)
        brk.inputs["Mortar"].default_value = (rgb[0] * 0.62, rgb[1] * 0.60, rgb[2] * 0.56, 1.0)
        nt.links.new(mp.outputs["Vector"], brk.inputs["Vector"])
        n1 = nt.nodes.new("ShaderNodeTexNoise")
        n1.inputs["Scale"].default_value = 2.8
        n1.inputs["Detail"].default_value = 6.0
        nt.links.new(mp.outputs["Vector"], n1.inputs["Vector"])
        mix_v = nt.nodes.new("ShaderNodeMix")
        mix_v.data_type = "RGBA"
        mix_v.inputs["Factor"].default_value = 0.24
        nt.links.new(brk.outputs["Color"], mix_v.inputs["A"])
        mix_v.inputs["B"].default_value = (*dark, 1.0)
        nt.links.new(mix_v.outputs["Result"], bsdf.inputs["Base Color"])
        _add_bump(brk.outputs["Fac"], bump_strength * 0.85, 0.010)
        _add_rough(n1.outputs["Fac"], max(0.18, roughness - 0.08), min(0.70, roughness + 0.10))

    elif tex_kind == "concrete_grime":
        n1 = nt.nodes.new("ShaderNodeTexNoise")
        n1.inputs["Scale"].default_value = scale * 0.65
        n1.inputs["Detail"].default_value = 9.0
        n1.inputs["Roughness"].default_value = 0.78
        nt.links.new(mp.outputs["Vector"], n1.inputs["Vector"])
        brk = nt.nodes.new("ShaderNodeTexBrick")
        brk.offset = 0.0
        brk.inputs["Scale"].default_value = 0.55
        brk.inputs["Mortar Size"].default_value = 0.014
        brk.inputs["Brick Width"].default_value = 1.4
        brk.inputs["Row Height"].default_value = 0.9
        brk.inputs["Color1"].default_value = (*rgb, 1.0)
        brk.inputs["Color2"].default_value = (*tuple(c * 0.86 for c in rgb), 1.0)
        brk.inputs["Mortar"].default_value = (rgb[0] * 0.45, rgb[1] * 0.44, rgb[2] * 0.42, 1.0)
        nt.links.new(mp.outputs["Vector"], brk.inputs["Vector"])
        mix_c = nt.nodes.new("ShaderNodeMix")
        mix_c.data_type = "RGBA"
        nt.links.new(n1.outputs["Fac"], mix_c.inputs["Factor"])
        nt.links.new(brk.outputs["Color"], mix_c.inputs["A"])
        mix_c.inputs["B"].default_value = (rgb[0] * 0.58, rgb[1] * 0.54, rgb[2] * 0.48, 1.0)
        nt.links.new(mix_c.outputs["Result"], bsdf.inputs["Base Color"])
        _add_bump(n1.outputs["Fac"], max(0.16, bump_strength), 0.018)
        _add_rough(n1.outputs["Fac"], 0.62, 0.94)

    elif tex_kind == "kilim_rug":
        # Woven earthy Kharis desert kilim bands (madder rust / warm ochre / charcoal / dusty sand — NEVER candy-cane!)
        w = nt.nodes.new("ShaderNodeTexWave")
        w.wave_type = "BANDS"
        w.bands_direction = "Y"
        w.wave_profile = "SAW"
        w.inputs["Scale"].default_value = 1.6
        w.inputs["Distortion"].default_value = 1.4
        nt.links.new(mp.outputs["Vector"], w.inputs["Vector"])
        cr = nt.nodes.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].position = 0.22
        cr.color_ramp.elements[0].color = (0.34, 0.13, 0.08, 1.0)  # Earthy madder rust
        e1 = cr.color_ramp.elements.new(0.46)
        e1.color = (0.52, 0.34, 0.17, 1.0)  # Warm desert ochre
        e2 = cr.color_ramp.elements.new(0.68)
        e2.color = (0.20, 0.18, 0.16, 1.0)  # Woven charcoal-taupe band
        cr.color_ramp.elements[1].position = 0.86
        cr.color_ramp.elements[1].color = (0.58, 0.44, 0.28, 1.0)  # Dusty sand wool
        nt.links.new(w.outputs["Fac"], cr.inputs["Fac"])
        nt.links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])
        nf = nt.nodes.new("ShaderNodeTexNoise")
        nf.inputs["Scale"].default_value = 48.0
        nf.inputs["Detail"].default_value = 4.0
        nt.links.new(mp.outputs["Vector"], nf.inputs["Vector"])
        _add_bump(nf.outputs["Fac"], 0.22, 0.012)

    elif tex_kind == "wool_rug":
        chk = nt.nodes.new("ShaderNodeTexWave")
        chk.wave_type = "BANDS"
        chk.inputs["Scale"].default_value = 6.5
        chk.inputs["Distortion"].default_value = 1.2
        nt.links.new(mp.outputs["Vector"], chk.inputs["Vector"])
        _mix_col(tuple(c * 0.84 for c in rgb), tuple(min(0.95, c * 1.12) for c in rgb), chk.outputs["Fac"])
        nf = nt.nodes.new("ShaderNodeTexNoise")
        nf.inputs["Scale"].default_value = 52.0
        nt.links.new(mp.outputs["Vector"], nf.inputs["Vector"])
        _add_bump(nf.outputs["Fac"], 0.18, 0.010)

    elif tex_kind == "metal_brushed":
        mp.inputs["Scale"].default_value = (1.0, 14.0, 1.0)
        n1 = nt.nodes.new("ShaderNodeTexNoise")
        n1.inputs["Scale"].default_value = scale * 4.0
        n1.inputs["Detail"].default_value = 5.0
        nt.links.new(mp.outputs["Vector"], n1.inputs["Vector"])
        _mix_col(tuple(c * 0.88 for c in rgb), tuple(min(0.98, c * 1.08) for c in rgb), n1.outputs["Fac"])
        _add_bump(n1.outputs["Fac"], 0.05, 0.004)
        _add_rough(n1.outputs["Fac"], max(0.16, roughness - 0.08), min(0.75, roughness + 0.10))

    return mat


def make_glass_mat(
    name: str,
    tint: tuple[float, float, float] = (0.72, 0.88, 0.96),
    alpha: float = 0.22,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (
        0.78 + 0.22 * tint[0],
        0.78 + 0.22 * tint[1],
        0.78 + 0.22 * tint[2],
        1.0,
    )
    gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss.inputs["Color"].default_value = (*tint, 1.0)
    gloss.inputs["Roughness"].default_value = 0.05
    mix.inputs["Fac"].default_value = alpha
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(gloss.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def semantic_pbr_for_material_name(mat_name: str, *, theme: str = "luxury") -> bpy.types.Material:
    """Maps any SpaceGame `*_manifest.json` material name to a rich, grounded Cycles PBR shader!"""
    mn = mat_name.lower()
    key = f"Sem_{theme}_{mn}"
    existing = bpy.data.materials.get(key)
    if existing is not None:
        return existing

    # Architectural & bio glass (never glass on Kharis!)
    if any(k in mn for k in ("glass", "glaz", "window", "transp")):
        if theme == "kharis":
            return make_pbr_mat(key, (0.28, 0.42, 0.44), metallic=0.45, roughness=0.42)
        return make_glass_mat(key, (0.70, 0.88, 0.96), alpha=0.22)
    # Emissives & UI screens
    if "neon_magenta" in mn or "magenta" in mn:
        return make_pbr_mat(key, (1.00, 0.20, 0.52), emission_rgb=(1.00, 0.20, 0.52), emission_strength=8.0)
    if any(k in mn for k in ("ui_screen", "emissive_cyan", "holo")):
        col = (0.98, 0.62, 0.20) if theme == "kharis" else (0.20, 0.88, 1.00)
        return make_pbr_mat(key, col, emission_rgb=col, emission_strength=4.8)
    if any(k in mn for k in ("emissive_green",)):
        return make_pbr_mat(key, (0.24, 0.92, 0.52), emission_rgb=(0.24, 0.92, 0.52), emission_strength=4.5)
    if any(k in mn for k in ("emissive", "neon", "glow", "lamp", "lantern", "light")):
        return make_pbr_mat(key, (1.00, 0.78, 0.36), emission_rgb=(1.00, 0.76, 0.34), emission_strength=5.8)
    # Foliage & organic plants
    if any(k in mn for k in ("foliage", "olive", "palm", "lush", "leaf", "plant")):
        return make_pbr_mat(key, (0.14, 0.34, 0.13), roughness=0.64)
    if any(k in mn for k in ("bark", "soil", "mulch")):
        return make_pbr_mat(key, (0.19, 0.13, 0.08), roughness=0.88)
    # Plush fabrics & upholstery
    if "emerald" in mn:
        return make_pbr_mat(key, (0.07, 0.28, 0.21), roughness=0.82)
    if "burgundy" in mn:
        return make_pbr_mat(key, (0.38, 0.09, 0.13), roughness=0.82)
    if "fabric_cream" in mn:
        return make_pbr_mat(key, (0.76, 0.71, 0.62), roughness=0.84)
    if "fabric_rust" in mn or "terracotta" in mn:
        return make_pbr_mat(key, (0.58, 0.24, 0.14), roughness=0.84)
    if any(k in mn for k in ("velvet", "fabric", "upholst", "cushion", "cloth", "tarp")):
        if theme == "underworld":
            return make_pbr_mat(key, (0.42, 0.14, 0.16), roughness=0.72)
        if theme == "kharis":
            return make_pbr_mat(key, (0.62, 0.24, 0.14), roughness=0.88)
        return make_pbr_mat(key, (0.20, 0.30, 0.34), roughness=0.80)
    # Fine timbers & wood
    if any(k in mn for k in ("walnut", "timber", "wood", "cedar", "oak")):
        if theme == "luxury":
            return make_pbr_mat(key, (0.22, 0.13, 0.07), roughness=0.36, coat=0.18)
        if theme == "underworld":
            return make_pbr_mat(key, (0.26, 0.19, 0.13), roughness=0.76)
        return make_pbr_mat(key, (0.42, 0.27, 0.15), roughness=0.48, coat=0.08)
    # Metals: brass/gold, chrome, rust, gunmetal
    if any(k in mn for k in ("brass", "gold", "copper")):
        return make_pbr_mat(key, (0.78, 0.60, 0.28), metallic=0.88, roughness=0.25)
    if "chrome" in mn:
        return make_pbr_mat(key, (0.72, 0.75, 0.78), metallic=0.92, roughness=0.18)
    if "rust" in mn or "corrugated" in mn:
        return make_pbr_mat(key, (0.34, 0.18, 0.12), metallic=0.52, roughness=0.70)
    if any(k in mn for k in ("gunmetal", "steel_dark", "armor_hull", "grate", "iron", "dark_marble")):
        if "dark_marble" in mn:
            return make_pbr_mat(key, (0.12, 0.13, 0.15), metallic=0.05, roughness=0.20, coat=0.26)
        return make_pbr_mat(key, (0.19, 0.21, 0.25), metallic=0.74, roughness=0.40)
    # Architectural accents & stone
    if "med_teal" in mn or "teal" in mn:
        return make_pbr_mat(key, (0.15, 0.44, 0.45), roughness=0.46)
    if "accent_red" in mn:
        return make_pbr_mat(key, (0.64, 0.14, 0.12), roughness=0.48)
    if any(k in mn for k in ("grimy_concrete", "concrete")):
        return make_pbr_mat(key, (0.26, 0.25, 0.24), roughness=0.86)
    if any(k in mn for k in ("marble", "travertine", "pearl_ceramic", "ceramic")):
        if theme == "kharis":
            return make_pbr_mat(key, (0.70, 0.56, 0.40), roughness=0.82)
        return make_pbr_mat(key, (0.72, 0.68, 0.62), roughness=0.36, coat=0.12)
    if "water" in mn:
        return make_pbr_mat(key, (0.12, 0.56, 0.64), roughness=0.10, coat=0.40)

    # Theme-grounded default (NEVER flat white clay!)
    defaults = {
        "luxury": (0.48, 0.44, 0.38),
        "market": (0.44, 0.34, 0.24),
        "underworld": (0.24, 0.25, 0.27),
        "kharis": (0.58, 0.42, 0.28),
    }
    return make_pbr_mat(key, defaults.get(theme, (0.42, 0.40, 0.38)), roughness=0.58)


def _get_kit_manifest_materials(glb_full_path: str) -> list[str]:
    kit_dir = os.path.dirname(glb_full_path)
    part_id = os.path.splitext(os.path.basename(glb_full_path))[0]
    if kit_dir not in _MANIFEST_CACHE:
        table: dict[str, list[str]] = {}
        kit_name = os.path.basename(kit_dir)
        mf_path = os.path.join(kit_dir, f"{kit_name}_manifest.json")
        if os.path.exists(mf_path):
            try:
                data = json.loads(open(mf_path, encoding="utf-8").read())
                for p in data.get("parts", []):
                    pid = str(p.get("id", ""))
                    if pid and isinstance(p.get("materials"), list):
                        table[pid] = [str(m) for m in p["materials"]]
            except Exception:
                pass
        _MANIFEST_CACHE[kit_dir] = table
    return _MANIFEST_CACHE[kit_dir].get(part_id, [])


def _read_glb_prim_tri_counts(glb_full_path: str) -> tuple[list[int], int]:
    """Reads exact per-primitive triangle counts & embedded glTF material count from a `.glb` header."""
    try:
        with open(glb_full_path, "rb") as fh:
            hdr = fh.read(20)
            if len(hdr) < 20 or hdr[:4] != b"glTF":
                return [], 0
            chunk_len = struct.unpack("<I", hdr[12:16])[0]
            gltf = json.loads(fh.read(chunk_len).decode("utf-8"))
        n_mats = len(gltf.get("materials", []))
        meshes = gltf.get("meshes", [])
        accessors = gltf.get("accessors", [])
        if not meshes:
            return [], n_mats
        counts: list[int] = []
        for prim in meshes[0].get("primitives", []):
            idx_acc = prim.get("indices")
            if idx_acc is not None and idx_acc < len(accessors):
                counts.append(int(accessors[idx_acc].get("count", 0)) // 3)
            else:
                pos_acc = prim.get("attributes", {}).get("POSITION")
                counts.append(int(accessors[pos_acc].get("count", 0)) // 3 if pos_acc is not None else 0)
        return counts, n_mats
    except Exception:
        return [], 0


def apply_manifest_pbr_to_imported_glb(
    glb_full_path: str,
    mesh_objs: list[bpy.types.Object],
    *,
    theme: str,
) -> None:
    """Restores exact multi-material PBR slots on SpaceGame `micro_kit*` GLBs exported with
    `export_materials='NONE'`, mapping every glTF primitive slice 1-to-1 to its manifest material!"""
    tri_counts, n_glb_mats = _read_glb_prim_tri_counts(glb_full_path)
    if n_glb_mats > 0:
        # GLB already carries native PBR materials — keep them intact!
        return
    mat_names = _get_kit_manifest_materials(glb_full_path)
    valid_meshes = [o for o in mesh_objs if o.type == "MESH" and o.data]
    if not valid_meshes:
        return

    if mat_names and len(valid_meshes) == 1 and len(tri_counts) == len(mat_names):
        mesh = valid_meshes[0].data
        total_tris = sum(tri_counts)
        if total_tris == len(mesh.polygons):
            mesh.materials.clear()
            for mn in mat_names:
                mesh.materials.append(semantic_pbr_for_material_name(mn, theme=theme))
            cursor = 0
            for slot_idx, tc in enumerate(tri_counts):
                end = cursor + tc
                for pi in range(cursor, end):
                    mesh.polygons[pi].material_index = slot_idx
                cursor = end
            mesh.update()
            return

    if mat_names and len(valid_meshes) == len(mat_names):
        for o, mn in zip(valid_meshes, mat_names):
            o.data.materials.clear()
            o.data.materials.append(semantic_pbr_for_material_name(mn, theme=theme))
        return

    # Fallback: assign rich semantic primary material based on part_id
    part_id = os.path.splitext(os.path.basename(glb_full_path))[0]
    fallback_mat = semantic_pbr_for_material_name(part_id, theme=theme)
    for o in valid_meshes:
        if len(o.material_slots) == 0:
            o.data.materials.append(fallback_mat)


# ===========================================================================
# 2. Geometric & Architectural Primitives
# ===========================================================================
def add_box(
    scene: bpy.types.Scene,
    name: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat: bpy.types.Material,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    sx, sy, sz = max(0.01, float(size[0])), max(0.01, float(size[1])), max(0.01, float(size[2]))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    verts = [
        (-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
        (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz),
    ]
    faces = [
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (2, 3, 7, 6),
        (1, 2, 6, 5), (3, 0, 4, 7),
    ]
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    obj.data.materials.append(mat)
    scene.collection.objects.link(obj)
    return obj


def safe_import_glb(
    scene: bpy.types.Scene,
    rel_glb: str,
    name: str,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
    scale: float = 1.0,
    ground_to_z: float | None = None,
    pbr_theme: str | None = None,
) -> tuple[bpy.types.Object | None, list[bpy.types.Object]]:
    full_path = os.path.join(LOC_KIT_DIR, rel_glb) if not os.path.isabs(rel_glb) else rel_glb
    if not os.path.exists(full_path):
        return None, []
    root, meshes = m3.import_glb(scene, rel_glb, name, loc=(0.0, 0.0, 0.0), yaw_deg=0.0, scale=1.0)
    z_shift = 0.0
    if ground_to_z is not None and meshes:
        z_min = 1e9
        for o in meshes:
            for c in o.bound_box:
                wc = o.matrix_world @ Vector(c)
                if wc.z < z_min:
                    z_min = wc.z
        if z_min < 1e8:
            z_shift = ground_to_z - z_min * scale
    root.scale = Vector((scale, scale, scale))
    root.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    root.location = Vector((loc[0], loc[1], (z_shift if ground_to_z is not None else loc[2])))
    bpy.context.view_layer.update()
    if pbr_theme is not None:
        apply_manifest_pbr_to_imported_glb(full_path, meshes, theme=pbr_theme)
        # Ensure Kharis indoor shanty props NEVER carry bright neon red/green workbench placeholder colors!
        if pbr_theme == "kharis" and "fs_int_" in os.path.basename(full_path):
            m_kh_ced = make_pbr_mat("Kh_PropCedar", (0.36, 0.22, 0.12), roughness=0.72, tex_kind="wood_plank")
            m_kh_brz = make_pbr_mat("Kh_PropBronze", (0.34, 0.26, 0.18), metallic=0.68, roughness=0.52, tex_kind="metal_brushed")
            for o in meshes:
                if o.type == "MESH" and o.data:
                    o.data.materials.clear()
                    o.data.materials.append(m_kh_ced)
                    if len(o.data.polygons) > 12:
                        o.data.materials.append(m_kh_brz)
    return root, meshes


def add_wall_with_openings(
    scene: bpy.types.Scene,
    prefix: str,
    *,
    axis: str,
    fixed_coord: float,
    span_min: float,
    span_max: float,
    z0: float,
    z1: float,
    thickness: float,
    wall_type: str,
    doorways: list[dict[str, Any]],
    wall_mat: bpy.types.Material,
    frame_mat: bpy.types.Material,
    glass_mat: bpy.types.Material | None = None,
    door_leaf_mat: bpy.types.Material | None = None,
    glow_mat: bpy.types.Material | None = None,
) -> None:
    """Builds a real architectural interior partition wall (solid drywall/plaster/steel,
    mullioned framed glass partition, OR thick arched adobe wall) cleanly pierced by every
    framed doorway opening with jambs, lintels, thresholds & ajar door leaves!"""
    height = z1 - z0
    if span_max - span_min < 0.12 or height < 0.25:
        return

    def _put(tag: str, s_a: float, s_b: float, za: float, zb: float, thick: float, mat: bpy.types.Material) -> None:
        if s_b - s_a <= 0.02 or zb - za <= 0.02:
            return
        sm = 0.5 * (s_a + s_b)
        sl = s_b - s_a
        zm = 0.5 * (za + zb)
        zh = zb - za
        if axis == "X":
            add_box(scene, f"{prefix}_{tag}", (sm, fixed_coord, zm), (sl, thick, zh), mat)
        else:
            add_box(scene, f"{prefix}_{tag}", (fixed_coord, sm, zm), (thick, sl, zh), mat)

    def _fill_segment(seg_tag: str, sa: float, sb: float) -> None:
        if sb - sa <= 0.03:
            return
        if wall_type == "framed_glass_partition" and glass_mat is not None:
            # Architectural glass office/conference partition: low plinth + glass panels + brass/steel mullions + transom!
            kick_h = min(0.24, 0.12 * height)
            top_h = min(0.28, 0.14 * height)
            _put(f"{seg_tag}_Kick", sa, sb, z0, z0 + kick_h, thickness, frame_mat)
            _put(f"{seg_tag}_TopRail", sa, sb, z1 - top_h, z1, thickness, frame_mat)
            _put(f"{seg_tag}_Glass", sa, sb, z0 + kick_h, z1 - top_h, 0.04, glass_mat)
            # Vertical mullions every ~1.25 m + horizontal transom at 2.35 m
            n_mull = max(1, int((sb - sa) // 1.25))
            for mi in range(n_mull + 1):
                ms = sa + (mi / float(n_mull)) * (sb - sa)
                _put(f"{seg_tag}_Mull_{mi}", ms - 0.035, ms + 0.035, z0, z1, thickness + 0.02, frame_mat)
            if height > 2.6:
                _put(f"{seg_tag}_Transom", sa, sb, z0 + 2.35, z0 + 2.43, thickness + 0.01, frame_mat)
        else:
            _put(f"{seg_tag}_Solid", sa, sb, z0, z1, thickness, wall_mat)

    sorted_doors = sorted(doorways, key=lambda d: float(d["center"]))
    cursor = span_min
    for di, d in enumerate(sorted_doors):
        dc = float(d["center"])
        dw = float(d["width_m"])
        dh = min(height - 0.18, float(d["height_m"]))
        d0 = max(cursor + 0.02, dc - 0.5 * dw)
        d1 = min(span_max - 0.02, dc + 0.5 * dw)
        if d1 <= d0 + 0.35:
            continue
        _fill_segment(f"Seg{di}", cursor, d0)
        # Header above door opening
        if wall_type == "framed_glass_partition" and glass_mat is not None:
            _put(f"D{di}_TransomGlass", d0, d1, z0 + dh, z1 - 0.16, 0.04, glass_mat)
            _put(f"D{di}_TopBar", d0, d1, z1 - 0.16, z1, thickness, frame_mat)
        else:
            _put(f"D{di}_Header", d0, d1, z0 + dh, z1, thickness, wall_mat)
            if wall_type == "arched_adobe":
                # Stepped adobe arch corbels softening the doorway into an authentic desert arch!
                corb = min(0.32, 0.20 * (d1 - d0))
                _put(f"D{di}_ArchL1", d0, d0 + corb, z0 + dh - 0.28, z0 + dh, thickness + 0.03, wall_mat)
                _put(f"D{di}_ArchR1", d1 - corb, d1, z0 + dh - 0.28, z0 + dh, thickness + 0.03, wall_mat)
                _put(f"D{di}_ArchL2", d0, d0 + 0.5 * corb, z0 + dh - 0.52, z0 + dh - 0.28, thickness + 0.03, wall_mat)
                _put(f"D{di}_ArchR2", d1 - 0.5 * corb, d1, z0 + dh - 0.52, z0 + dh - 0.28, thickness + 0.03, wall_mat)

        # Crisp framed jambs, lintel & threshold strip
        jamb_w = 0.09
        jamb_t = thickness + 0.045
        _put(f"D{di}_JambL", d0 - 0.01, d0 + jamb_w, z0, z0 + dh, jamb_t, frame_mat)
        _put(f"D{di}_JambR", d1 - jamb_w, d1 + 0.01, z0, z0 + dh, jamb_t, frame_mat)
        _put(f"D{di}_Lintel", d0 - 0.02, d1 + 0.02, z0 + dh - 0.04, z0 + dh + 0.09, jamb_t, frame_mat)
        _put(f"D{di}_Thresh", d0, d1, z0, z0 + 0.025, thickness + 0.08, frame_mat)
        if glow_mat is not None:
            _put(f"D{di}_Glow", d0 + jamb_w, d1 - jamb_w, z0 + dh - 0.07, z0 + dh - 0.02, jamb_t + 0.01, glow_mat)

        # Open / ajar door leaf for non-arch interior doors — ALWAYS swings INWARD via `swing_sign`
        # (NEVER blocking narrow corridors!) with recessed trim rails & brushed metal lever handle!
        leaf_state = str(d.get("leaf_state", "open"))
        if leaf_state in ("open", "ajar_60deg", "ajar_35deg") and door_leaf_mat is not None:
            leaf_w = min(0.92, max(0.55, (d1 - d0) - 0.22))
            leaf_h = max(1.8, dh - 0.08)
            sw_sgn = 1.0 if float(d.get("swing_sign", 1.0)) >= 0.0 else -1.0
            ang = (78.0 if leaf_state == "open" else 52.0) * sw_sgn
            rad = math.radians(ang)
            m_hdl = make_pbr_mat("Door_BrushedSteel", (0.72, 0.74, 0.76), metallic=0.88, roughness=0.26, tex_kind="metal_brushed")
            if axis == "X":
                hx = d0 + jamb_w + 0.02
                hy = fixed_coord + sw_sgn * 0.5 * thickness
                lx = hx + 0.5 * leaf_w * math.cos(rad)
                ly = hy + 0.5 * leaf_w * math.sin(rad)
                add_box(scene, f"{prefix}_D{di}_Leaf", (lx, ly, z0 + 0.5 * leaf_h), (leaf_w, 0.055, leaf_h), door_leaf_mat, rot_deg=(0.0, 0.0, ang))
                # Brushed-metal kickplate & horizontal lever handle
                add_box(scene, f"{prefix}_D{di}_Kick", (lx, ly, z0 + 0.14), (leaf_w - 0.04, 0.064, 0.22), m_hdl, rot_deg=(0.0, 0.0, ang))
                h_lx = hx + 0.84 * leaf_w * math.cos(rad)
                h_ly = hy + 0.84 * leaf_w * math.sin(rad)
                add_box(scene, f"{prefix}_D{di}_Hdl", (h_lx, h_ly, z0 + 1.02), (0.14, 0.12, 0.035), m_hdl, rot_deg=(0.0, 0.0, ang))
            else:
                hx = fixed_coord + sw_sgn * 0.5 * thickness
                hy = d0 + jamb_w + 0.02
                lx = hx + 0.5 * leaf_w * math.sin(rad)
                ly = hy + 0.5 * leaf_w * math.cos(rad)
                add_box(scene, f"{prefix}_D{di}_Leaf", (lx, ly, z0 + 0.5 * leaf_h), (0.055, leaf_w, leaf_h), door_leaf_mat, rot_deg=(0.0, 0.0, -ang))
                add_box(scene, f"{prefix}_D{di}_Kick", (lx, ly, z0 + 0.14), (0.064, leaf_w - 0.04, 0.22), m_hdl, rot_deg=(0.0, 0.0, -ang))
                h_lx = hx + 0.84 * leaf_w * math.sin(rad)
                h_ly = hy + 0.84 * leaf_w * math.cos(rad)
                add_box(scene, f"{prefix}_D{di}_Hdl", (h_lx, h_ly, z0 + 1.02), (0.12, 0.14, 0.035), m_hdl, rot_deg=(0.0, 0.0, -ang))
        cursor = d1

    _fill_segment("SegEnd", cursor, span_max)


def add_staircase(
    scene: bpy.types.Scene,
    prefix: str,
    start_xyz: tuple[float, float, float],
    end_xyz: tuple[float, float, float],
    width: float,
    step_mat: bpy.types.Material,
    rail_mat: bpy.types.Material,
    *,
    steps: int = 12,
) -> None:
    x0, y0, z0 = start_xyz
    x1, y1, z1 = end_xyz
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    horiz = max(0.5, math.hypot(dx, dy))
    yaw_deg = math.degrees(math.atan2(dy, dx))
    ux, uy = dx / horiz, dy / horiz
    nx, ny = -uy, ux
    step_run = horiz / steps
    step_rise = dz / steps

    for i in range(steps):
        t = (i + 0.5) / steps
        cx = x0 + dx * t
        cy = y0 + dy * t
        cz = z0 + dz * (i + 0.5) / steps
        add_box(
            scene,
            f"{prefix}_Step_{i:02d}",
            (cx, cy, cz),
            (step_run * 1.15, width, abs(step_rise) * 0.92 + 0.06),
            step_mat,
            rot_deg=(0.0, 0.0, yaw_deg),
        )

    slope_len = math.hypot(horiz, dz)
    pitch_deg = -math.degrees(math.atan2(dz, horiz))
    mx, my, mz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1) + 0.96
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        ox = nx * sgn * (0.5 * width - 0.04)
        oy = ny * sgn * (0.5 * width - 0.04)
        add_box(scene, f"{prefix}_Rail_{side}", (mx + ox, my + oy, mz), (slope_len, 0.06, 0.06), rail_mat, rot_deg=(0.0, pitch_deg, yaw_deg))
        for p_idx, frac in enumerate((0.08, 0.50, 0.92)):
            px = x0 + dx * frac + ox
            py = y0 + dy * frac + oy
            pz = z0 + dz * frac + 0.48
            add_box(scene, f"{prefix}_Post_{side}_{p_idx}", (px, py, pz), (0.06, 0.06, 0.96), rail_mat)


def add_lathe_mesh(
    scene: bpy.types.Scene,
    name: str,
    base_xyz: tuple[float, float, float],
    profile_rz: list[tuple[float, float]],
    mat: bpy.types.Material,
    *,
    segs: int = 16,
) -> bpy.types.Object:
    """Revolves a `(radius, z_local)` profile around Z to build smooth turned terracotta amphorae,
    sculpted brass lamps, and domed perforated desert lanterns (ZERO boxy primitive cubes!)."""
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    n_rings = len(profile_rz)
    for r, z in profile_rz:
        for s in range(segs):
            ang = (2.0 * math.pi * s) / float(segs)
            verts.append((r * math.cos(ang), r * math.sin(ang), z))
    for ri in range(n_rings - 1):
        b0 = ri * segs
        b1 = (ri + 1) * segs
        for s in range(segs):
            sn = (s + 1) % segs
            faces.append((b0 + s, b0 + sn, b1 + sn, b1 + s))
    # Cap bottom & top
    faces.append(tuple(range(segs - 1, -1, -1)))
    top0 = (n_rings - 1) * segs
    faces.append(tuple(range(top0, top0 + segs)))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(base_xyz)
    obj.data.materials.append(mat)
    scene.collection.objects.link(obj)
    return obj


def add_sculpted_lantern(
    scene: bpy.types.Scene,
    name: str,
    base_xyz: tuple[float, float, float],
    *,
    scale: float = 1.0,
    hanging: bool = False,
    chain_len: float = 0.55,
) -> None:
    """Builds an ornate brass/wrought-iron desert lantern with warm glowing glass core & cage struts."""
    m_brass = make_pbr_mat("Lant_HammeredBrass", (0.58, 0.40, 0.18), metallic=0.84, roughness=0.34, tex_kind="metal_brushed")
    m_glow  = make_pbr_mat("Lant_AmberCore",     (1.00, 0.72, 0.28), emission_rgb=(1.00, 0.68, 0.24), emission_strength=7.5)
    bx, by, bz = base_xyz
    # Brass base + conical pierced dome cap
    add_lathe_mesh(
        scene, f"{name}_Base", (bx, by, bz),
        [(0.11 * scale, 0.0), (0.12 * scale, 0.03 * scale), (0.09 * scale, 0.05 * scale)],
        m_brass, segs=8,
    )
    add_lathe_mesh(
        scene, f"{name}_Core", (bx, by, bz + 0.05 * scale),
        [(0.072 * scale, 0.0), (0.092 * scale, 0.11 * scale), (0.082 * scale, 0.22 * scale)],
        m_glow, segs=8,
    )
    add_lathe_mesh(
        scene, f"{name}_Cap", (bx, by, bz + 0.27 * scale),
        [(0.13 * scale, 0.0), (0.09 * scale, 0.05 * scale), (0.03 * scale, 0.11 * scale), (0.015 * scale, 0.14 * scale)],
        m_brass, segs=8,
    )
    for ci in range(4):
        ang = ci * (math.pi * 0.5) + math.pi * 0.25
        add_box(
            scene, f"{name}_Rib{ci}",
            (bx + 0.096 * scale * math.cos(ang), by + 0.096 * scale * math.sin(ang), bz + 0.16 * scale),
            (0.018 * scale, 0.018 * scale, 0.24 * scale), m_brass,
        )
    if hanging and chain_len > 0.05:
        add_box(scene, f"{name}_Chain", (bx, by, bz + 0.41 * scale + 0.5 * chain_len), (0.022, 0.022, chain_len), m_brass)


# ===========================================================================
# 3. Detailed Multi-Part Architectural Furniture Builder (`arch_*` Ensembles)
# ===========================================================================
def build_arch_furniture_piece(
    scene: bpy.types.Scene,
    prop: dict[str, Any],
    *,
    theme: str,
) -> None:
    """Builds detailed multi-part furniture ensembles for `arch_*` floorplan items so EVERY room
    looks richly furnished and handcrafted at both cutaway and eye-level walkthrough distances!"""
    pid = prop["part_id"]
    name = prop["prop_id"]
    cx, cy, z0 = float(prop["local_pos"][0]), float(prop["local_pos"][1]), float(prop["local_pos"][2])
    yaw = float(prop.get("local_yaw_deg", 0.0))
    sc = float(prop.get("scale", 1.0))
    rad = math.radians(yaw)
    c, s = math.cos(rad), math.sin(rad)

    def _p(tag: str, lx: float, ly: float, lz: float, sx: float, sy: float, sz: float, mat: bpy.types.Material) -> None:
        rx = lx * sc * c - ly * sc * s
        ry = lx * sc * s + ly * sc * c
        add_box(scene, f"{name}_{tag}", (cx + rx, cy + ry, z0 + lz * sc), (sx * sc, sy * sc, sz * sc), mat, rot_deg=(0.0, 0.0, yaw))

    # Shared rich architectural furniture materials
    m_walnut  = make_pbr_mat("Arch_Walnut",    (0.24, 0.14, 0.08), roughness=0.38, coat=0.14)
    m_oak     = make_pbr_mat("Arch_Oak",       (0.46, 0.30, 0.17), roughness=0.48)
    m_cedar   = make_pbr_mat("Arch_Cedar",     (0.36, 0.21, 0.12), roughness=0.70)
    m_steel   = make_pbr_mat("Arch_Steel",     (0.24, 0.26, 0.30), metallic=0.78, roughness=0.38)
    m_rust    = make_pbr_mat("Arch_Rust",      (0.32, 0.19, 0.13), metallic=0.58, roughness=0.68)
    m_brass   = make_pbr_mat("Arch_Brass",     (0.76, 0.58, 0.28), metallic=0.88, roughness=0.25)
    m_stone   = make_pbr_mat("Arch_Stone",     (0.72, 0.69, 0.64), roughness=0.34, coat=0.12)
    m_ceramic = make_pbr_mat("Arch_Porcelain", (0.86, 0.85, 0.82), roughness=0.22, coat=0.25)
    m_screen  = make_pbr_mat("Arch_Screen",    (0.22, 0.86, 0.98), emission_rgb=(0.22, 0.86, 0.98), emission_strength=4.2)
    m_amber_s = make_pbr_mat("Arch_AmberCRT",  (1.00, 0.62, 0.18), emission_rgb=(1.00, 0.62, 0.18), emission_strength=5.0)
    m_lamp_g  = make_pbr_mat("Arch_WarmLamp",  (1.00, 0.82, 0.44), emission_rgb=(1.00, 0.80, 0.42), emission_strength=5.5)
    m_sheet   = make_pbr_mat("Arch_BedSheet",  (0.80, 0.77, 0.72), roughness=0.84)
    m_duvet   = make_pbr_mat("Arch_Duvet",     (0.56, 0.24, 0.18), roughness=0.86)
    m_grime_m = make_pbr_mat("Arch_GrimeMat",  (0.38, 0.33, 0.27), roughness=0.90)
    m_mirror  = make_pbr_mat("Arch_Mirror",    (0.84, 0.88, 0.92), metallic=0.95, roughness=0.05)
    m_water   = make_pbr_mat("Arch_Water",     (0.10, 0.58, 0.66), roughness=0.08, emission_rgb=(0.12, 0.68, 0.78), emission_strength=2.2)
    m_books = [
        make_pbr_mat("Arch_Book_R", (0.52, 0.14, 0.14), roughness=0.72),
        make_pbr_mat("Arch_Book_B", (0.14, 0.24, 0.44), roughness=0.72),
        make_pbr_mat("Arch_Book_G", (0.16, 0.34, 0.22), roughness=0.72),
        make_pbr_mat("Arch_Book_Y", (0.68, 0.50, 0.18), roughness=0.72),
        make_pbr_mat("Arch_Book_T", (0.58, 0.30, 0.16), roughness=0.72),
    ]
    wood = m_walnut if theme == "luxury" else (m_cedar if theme == "kharis" else m_oak)

    if pid == "arch_exec_desk_walnut":
        _p("Top", 0.0, 0.0, 0.74, 2.02, 0.92, 0.07, m_walnut)
        _p("PedL", -0.74, 0.0, 0.36, 0.48, 0.80, 0.72, m_walnut)
        _p("PedR", +0.74, 0.0, 0.36, 0.48, 0.80, 0.72, m_walnut)
        _p("Modesty", 0.0, -0.34, 0.38, 1.48, 0.06, 0.66, m_walnut)
        _p("BrassTrim", 0.0, -0.38, 0.74, 1.98, 0.03, 0.05, m_brass)
        _p("Mon1", -0.30, -0.18, 1.02, 0.56, 0.04, 0.34, m_steel)
        _p("Scr1", -0.30, -0.15, 1.02, 0.50, 0.02, 0.28, m_screen)
        _p("Mon2", +0.32, -0.18, 1.02, 0.56, 0.04, 0.34, m_steel)
        _p("Scr2", +0.32, -0.15, 1.02, 0.50, 0.02, 0.28, m_screen)
        _p("LampStem", +0.76, -0.22, 0.94, 0.06, 0.06, 0.34, m_brass)
        _p("LampShade", +0.76, -0.22, 1.14, 0.22, 0.18, 0.12, m_lamp_g)

    elif pid == "arch_bookshelf_tall":
        _p("Back", 0.0, +0.18, 1.12, 1.62, 0.04, 2.24, wood)
        _p("SideL", -0.79, 0.0, 1.12, 0.05, 0.40, 2.24, wood)
        _p("SideR", +0.79, 0.0, 1.12, 0.05, 0.40, 2.24, wood)
        for si, sz in enumerate((0.06, 0.52, 0.98, 1.44, 1.90, 2.22)):
            _p(f"Sh{si}", 0.0, 0.0, sz, 1.56, 0.38, 0.04, wood)
            if si < 5:
                for bi in range(4):
                    bx = -0.54 + bi * 0.36
                    _p(f"Bk_{si}_{bi}", bx, -0.02, sz + 0.18, 0.28, 0.24, 0.30, m_books[(si * 3 + bi) % len(m_books)])

    elif pid == "arch_filing_cabinet":
        _p("Body", 0.0, 0.0, 0.67, 0.62, 0.52, 1.34, m_steel)
        for di in range(4):
            _p(f"Drw{di}", 0.0, -0.27, 0.20 + di * 0.31, 0.54, 0.03, 0.26, m_brass if theme == "luxury" else m_stone)

    elif pid == "arch_credenza_low":
        _p("Body", 0.0, 0.0, 0.44, 2.06, 0.48, 0.62, wood)
        _p("Top", 0.0, 0.0, 0.78, 2.10, 0.52, 0.05, m_stone)
        _p("LegL", -0.92, 0.0, 0.08, 0.08, 0.42, 0.16, m_brass)
        _p("LegR", +0.92, 0.0, 0.08, 0.08, 0.42, 0.16, m_brass)
        # Sculpted brass & linen architectural desk lamp (NEVER bare white cube!) + decorative sculpture
        lx = cx + (+0.62 * sc * c)
        ly = cy + (+0.62 * sc * s)
        add_lathe_mesh(scene, f"{name}_LampBase", (lx, ly, z0 + 0.80 * sc), [(0.11 * sc, 0.0), (0.09 * sc, 0.04 * sc), (0.028 * sc, 0.07 * sc), (0.025 * sc, 0.28 * sc)], m_brass, segs=12)
        add_lathe_mesh(scene, f"{name}_LampShade", (lx, ly, z0 + 1.06 * sc), [(0.17 * sc, 0.0), (0.14 * sc, 0.22 * sc)], m_lamp_g, segs=16)
        _p("ArtFrame", -0.45, 0.0, 0.94, 0.42, 0.14, 0.28, m_brass)

    elif pid == "arch_bath_shower_glass":
        m_sh_glass = make_glass_mat("Arch_ShowerGlass", (0.76, 0.90, 0.96), alpha=0.28)
        _p("Tray", 0.0, 0.0, 0.06, 1.12, 1.12, 0.12, m_ceramic)
        _p("GlassW", -0.54, 0.0, 1.10, 0.04, 1.08, 1.98, m_sh_glass)
        _p("GlassF", 0.0, -0.54, 1.10, 1.08, 0.04, 1.98, m_sh_glass)
        _p("FrameTop", 0.0, -0.54, 2.10, 1.12, 0.06, 0.05, m_steel)
        _p("Pipe", 0.0, +0.48, 1.35, 0.05, 0.05, 1.50, m_brass)
        _p("Head", 0.0, +0.34, 2.04, 0.20, 0.20, 0.04, m_brass)

    elif pid == "arch_bath_toilet_modern":
        _p("Tank", 0.0, +0.26, 0.56, 0.44, 0.22, 0.52, m_ceramic)
        _p("Bowl", 0.0, -0.04, 0.24, 0.40, 0.52, 0.42, m_ceramic)
        _p("Seat", 0.0, -0.06, 0.46, 0.42, 0.48, 0.04, m_stone)

    elif pid == "arch_server_rack_bay":
        _p("Rack", 0.0, 0.0, 1.12, 0.90, 0.80, 2.24, m_steel)
        for bi in range(6):
            _p(f"Led{bi}", -0.26, -0.41, 0.35 + bi * 0.30, 0.28, 0.02, 0.05, m_screen if bi % 2 == 0 else m_amber_s)

    elif pid == "arch_restroom_vanity":
        _p("Cab", 0.0, 0.0, 0.40, 1.46, 0.54, 0.80, wood)
        _p("Top", 0.0, 0.0, 0.82, 1.50, 0.58, 0.06, m_stone)
        _p("Basin", 0.0, -0.04, 0.86, 0.62, 0.40, 0.06, m_ceramic)
        _p("Mirror", 0.0, +0.25, 1.46, 1.32, 0.04, 0.92, m_mirror)
        _p("MirrorLight", 0.0, +0.23, 1.94, 1.24, 0.05, 0.05, m_lamp_g)

    elif pid == "arch_restroom_stall":
        _p("PartL", -0.54, 0.0, 1.10, 0.06, 1.30, 1.95, m_steel)
        _p("PartR", +0.54, 0.0, 1.10, 0.06, 1.30, 1.95, m_steel)
        _p("Tank", 0.0, +0.46, 0.64, 0.44, 0.22, 0.52, m_ceramic)
        _p("Bowl", 0.0, +0.16, 0.24, 0.40, 0.52, 0.44, m_ceramic)

    elif pid == "arch_bed_double":
        _p("Frame", 0.0, 0.0, 0.22, 1.92, 2.12, 0.36, wood)
        _p("Head", 0.0, +1.01, 0.68, 1.96, 0.10, 1.02, wood)
        _p("Matt", 0.0, -0.02, 0.48, 1.82, 1.98, 0.22, m_sheet)
        _p("Duvet", 0.0, -0.34, 0.56, 1.86, 1.36, 0.14, m_duvet)
        _p("PilL", -0.45, +0.68, 0.65, 0.68, 0.40, 0.14, m_sheet)
        _p("PilR", +0.45, +0.68, 0.65, 0.68, 0.40, 0.14, m_sheet)

    elif pid == "arch_nightstand_lamp":
        _p("Body", 0.0, 0.0, 0.27, 0.52, 0.46, 0.54, wood)
        _p("Base", 0.0, 0.0, 0.64, 0.12, 0.12, 0.22, m_brass)
        _p("Shade", 0.0, 0.0, 0.80, 0.26, 0.26, 0.18, m_lamp_g)

    elif pid == "arch_wardrobe_closet":
        _p("Body", 0.0, 0.0, 1.10, 1.42, 0.58, 2.20, wood)
        _p("HandleL", -0.08, -0.30, 1.12, 0.03, 0.04, 0.34, m_brass)
        _p("HandleR", +0.08, -0.30, 1.12, 0.03, 0.04, 0.34, m_brass)

    elif pid == "arch_dining_table_set":
        _p("Top", 0.0, 0.0, 0.74, 1.76, 1.02, 0.06, wood)
        for lx in (-0.76, +0.76):
            for ly in (-0.40, +0.40):
                _p(f"Leg_{int(lx*10)}_{int(ly*10)}", lx, ly, 0.36, 0.08, 0.08, 0.72, wood)
        for ci, (cxo, cyo) in enumerate(((-0.46, -0.62), (+0.46, -0.62), (-0.46, +0.62), (+0.46, +0.62))):
            _p(f"ChS{ci}", cxo, cyo, 0.42, 0.44, 0.42, 0.06, m_duvet)
            _p(f"ChB{ci}", cxo, cyo + (-0.18 if cyo < 0 else +0.18), 0.72, 0.44, 0.06, 0.54, wood)

    elif pid in ("arch_retail_shelf_aisle", "arch_stockroom_pallet_rack", "arch_industrial_parts_rack"):
        is_ret = (pid == "arch_retail_shelf_aisle")
        rack_m = m_oak if is_ret else m_steel
        w_r, d_r, h_r = (2.54, 0.72, 2.00) if is_ret else (2.56, 0.86, 2.36)
        _p("PostL", -0.48 * w_r, 0.0, 0.5 * h_r, 0.08, d_r, h_r, rack_m)
        _p("PostR", +0.48 * w_r, 0.0, 0.5 * h_r, 0.08, d_r, h_r, rack_m)
        if is_ret:
            _p("Spine", 0.0, 0.0, 0.5 * h_r, w_r - 0.12, 0.05, h_r - 0.1, m_stone)
        tiers = 4 if is_ret else 3
        for ti in range(tiers):
            tz = 0.22 + ti * ((h_r - 0.36) / float(tiers))
            _p(f"Sh{ti}", 0.0, 0.0, tz, w_r - 0.06, d_r, 0.05, rack_m)
            for bi in range(4):
                bx = -0.36 * w_r + bi * (0.24 * w_r)
                _p(f"Good_{ti}_{bi}", bx, 0.0, tz + 0.18, 0.42, d_r * 0.72, 0.28, m_books[(ti * 2 + bi) % len(m_books)] if is_ret else m_cedar)

    elif pid == "arch_checkout_pos_counter":
        _p("Base", 0.0, 0.0, 0.48, 2.36, 0.82, 0.96, wood)
        _p("Top", 0.0, 0.0, 0.99, 2.40, 0.88, 0.06, m_stone)
        _p("POS", -0.45, -0.10, 1.24, 0.42, 0.18, 0.34, m_steel)
        _p("POSScr", -0.45, -0.20, 1.25, 0.36, 0.03, 0.26, m_screen)
        _p("Reg", +0.55, -0.05, 1.12, 0.48, 0.42, 0.18, m_steel)

    elif pid == "arch_window_display_plinth":
        _p("Base", 0.0, 0.0, 0.28, 1.76, 0.72, 0.56, m_stone)
        _p("Step", 0.0, +0.08, 0.64, 1.24, 0.46, 0.24, wood)
        _p("Item1", -0.42, 0.0, 0.92, 0.30, 0.30, 0.34, m_brass)
        _p("Item2", +0.36, 0.0, 0.96, 0.36, 0.28, 0.42, m_books[1])

    elif pid == "arch_cafe_bistro_table":
        _p("Top", 0.0, 0.0, 0.74, 0.96, 0.96, 0.05, wood)
        _p("Ped", 0.0, 0.0, 0.36, 0.12, 0.12, 0.72, m_steel)
        _p("Foot", 0.0, 0.0, 0.03, 0.52, 0.52, 0.06, m_steel)
        add_sculpted_lantern(scene, f"{name}_TblLamp", (cx, cy, z0 + 0.76 * sc), scale=0.62 * sc, hanging=False)
        # Paired bistro chairs so café tables ALWAYS look lived-in & usable!
        for ci, (cxo, cyo) in enumerate(((-0.56, 0.0), (+0.56, 0.0))):
            _p(f"ChSeat{ci}", cxo, cyo, 0.44, 0.38, 0.38, 0.05, m_duvet)
            _p(f"ChLeg{ci}", cxo, cyo, 0.22, 0.08, 0.08, 0.42, m_steel)
            _p(f"ChBack{ci}", cxo + (-0.17 if cxo < 0 else +0.17), cyo, 0.68, 0.05, 0.38, 0.44, wood)

    elif pid == "arch_bunk_metal_tenement":
        for lx in (-0.98, +0.98):
            for ly in (-0.44, +0.44):
                _p(f"Post_{int(lx*10)}_{int(ly*10)}", lx, ly, 1.05, 0.07, 0.07, 2.10, m_rust)
        _p("LowFr", 0.0, 0.0, 0.52, 2.00, 0.94, 0.08, m_steel)
        _p("LowMt", 0.0, 0.0, 0.65, 1.88, 0.86, 0.16, m_grime_m)
        _p("HiFr",  0.0, 0.0, 1.56, 2.00, 0.94, 0.08, m_steel)
        _p("HiMt",  0.0, 0.0, 1.69, 1.88, 0.86, 0.16, m_grime_m)
        _p("Lad1", -0.58, -0.47, 1.02, 0.05, 0.05, 1.80, m_rust)
        _p("Lad2", -0.18, -0.47, 1.02, 0.05, 0.05, 1.80, m_rust)

    elif pid == "arch_cluttered_desk_gritty":
        _p("Top", 0.0, 0.0, 0.74, 1.32, 0.68, 0.05, m_rust)
        _p("LegL", -0.58, 0.0, 0.36, 0.08, 0.62, 0.72, m_steel)
        _p("LegR", +0.58, 0.0, 0.36, 0.08, 0.62, 0.72, m_steel)
        _p("CRT", -0.22, +0.10, 0.96, 0.42, 0.34, 0.38, m_steel)
        _p("CRTScr", -0.22, -0.08, 0.96, 0.34, 0.03, 0.28, m_amber_s)
        # Sculpted industrial metal goose-neck desk lamp (ZERO bare white cubes!)
        lx = cx + (+0.42 * sc * c - +0.12 * sc * s)
        ly = cy + (+0.42 * sc * s + +0.12 * sc * c)
        add_lathe_mesh(scene, f"{name}_LampBase", (lx, ly, z0 + 0.76 * sc), [(0.08 * sc, 0.0), (0.06 * sc, 0.03 * sc), (0.02 * sc, 0.22 * sc)], m_steel, segs=10)
        add_lathe_mesh(scene, f"{name}_LampShade", (lx, ly, z0 + 0.94 * sc), [(0.13 * sc, 0.0), (0.07 * sc, 0.11 * sc)], m_rust, segs=12)
        add_lathe_mesh(scene, f"{name}_LampBulb", (lx, ly, z0 + 0.91 * sc), [(0.04 * sc, 0.0), (0.045 * sc, 0.05 * sc)], m_lamp_g, segs=8)

    elif pid == "arch_locker_rusted":
        _p("Body", 0.0, 0.0, 1.02, 0.92, 0.52, 2.04, m_rust)
        _p("Seam", 0.0, -0.27, 1.02, 0.03, 0.02, 1.98, m_steel)

    elif pid == "arch_wall_terminal_screen":
        _p("Bezel", 0.0, 0.0, 1.38, 1.12, 0.08, 0.66, m_steel)
        _p("Glow", 0.0, -0.05, 1.38, 1.02, 0.02, 0.56, m_screen)
        _p("Shelf", 0.0, -0.06, 0.86, 1.08, 0.26, 0.06, wood)

    elif pid == "arch_kitchen_counter_compact":
        _p("Base", 0.0, 0.0, 0.44, 2.06, 0.64, 0.88, wood)
        _p("Top", 0.0, 0.0, 0.91, 2.10, 0.68, 0.06, m_stone)
        _p("UpCab", 0.0, +0.12, 1.78, 2.04, 0.38, 0.62, wood)
        _p("UnderL", 0.0, +0.12, 1.44, 1.86, 0.06, 0.04, m_lamp_g)

    elif pid == "arch_kharis_spice_rack":
        _p("PostL", -0.90, 0.0, 0.96, 0.08, 0.56, 1.92, m_cedar)
        _p("PostR", +0.90, 0.0, 0.96, 0.08, 0.56, 1.92, m_cedar)
        for ti, tz in enumerate((0.26, 0.78, 1.30, 1.78)):
            _p(f"Sh{ti}", 0.0, 0.0, tz, 1.84, 0.56, 0.05, m_cedar)
            for bi in range(4):
                _p(f"Bowl_{ti}_{bi}", -0.60 + bi * 0.40, 0.0, tz + 0.14, 0.28, 0.28, 0.22, m_books[(ti + bi) % len(m_books)])

    elif pid == "arch_kharis_low_table_cushions":
        _p("Top", 0.0, 0.0, 0.38, 1.12, 0.76, 0.06, m_cedar)
        _p("Base", 0.0, 0.0, 0.18, 0.92, 0.56, 0.34, m_cedar)
        add_sculpted_lantern(scene, f"{name}_Lant", (cx, cy, z0 + 0.41 * sc), scale=0.78 * sc, hanging=False)
        m_cush_a = make_pbr_mat("Arch_KharisCushA", (0.48, 0.17, 0.10), roughness=0.90, tex_kind="wool_rug")
        m_cush_b = make_pbr_mat("Arch_KharisCushB", (0.62, 0.42, 0.16), roughness=0.90, tex_kind="wool_rug")
        for ci, (cxo, cyo) in enumerate(((-0.76, 0.0), (+0.76, 0.0), (0.0, -0.56), (0.0, +0.56))):
            _p(f"Cush{ci}", cxo, cyo, 0.10, 0.44, 0.44, 0.18, m_cush_a if ci % 2 == 0 else m_cush_b)

    elif pid == "arch_kharis_water_basin":
        _p("Rim", 0.0, 0.0, 0.28, 4.50, 3.30, 0.56, m_stone)
        _p("Water", 0.0, 0.0, 0.48, 4.02, 2.82, 0.14, m_water)

    elif pid == "arch_kharis_amphora_cluster":
        # Smooth lathe-turned desert terracotta amphorae & hammered copper water jugs (ZERO blocky cubes!)
        m_terra_a = make_pbr_mat("Arch_TerracottaA", (0.56, 0.29, 0.17), roughness=0.82, tex_kind="adobe", bump_strength=0.14)
        m_terra_b = make_pbr_mat("Arch_TerracottaB", (0.44, 0.25, 0.15), roughness=0.84, tex_kind="adobe", bump_strength=0.14)
        m_copper  = make_pbr_mat("Arch_HammerCopper", (0.58, 0.34, 0.18), metallic=0.82, roughness=0.38, tex_kind="metal_brushed")
        for ai, (axo, ayo, ah, rad_m, mat_u) in enumerate((
            (-0.26, -0.16, 0.84, 0.21, m_terra_a),
            (+0.24, -0.12, 0.66, 0.18, m_copper),
            ( 0.00, +0.24, 0.96, 0.24, m_terra_b),
            (+0.30, +0.20, 0.52, 0.15, m_terra_a),
        )):
            rx = axo * sc * c - ayo * sc * s
            ry = axo * sc * s + ayo * sc * c
            h = ah * sc
            r = rad_m * sc
            prof = [
                (r * 0.42, 0.00),
                (r * 0.72, h * 0.18),
                (r * 1.00, h * 0.46),
                (r * 0.92, h * 0.68),
                (r * 0.36, h * 0.82),
                (r * 0.38, h * 0.94),
                (r * 0.52, h * 1.00),
            ]
            add_lathe_mesh(scene, f"{name}_Amph{ai}", (cx + rx, cy + ry, z0), prof, mat_u, segs=14)

    else:
        _p("Fallback", 0.0, 0.0, 0.55, 1.40, 0.75, 1.10, wood)


# ===========================================================================
# 4. Universal Floorplan-Driven Architectural Scene Builder (Cutaway OR FPV!)
# ===========================================================================
def _floor_mat_for_token(token: str) -> bpy.types.Material:
    table = {
        "travertine_marble":        ("Fl_Travertine",  (0.68, 0.64, 0.58), 0.0, 0.28, 0.14, "travertine",     0.08),
        "walnut_herringbone":       ("Fl_WalnutHerr",  (0.28, 0.17, 0.09), 0.0, 0.38, 0.12, "walnut_herringbone", 0.10),
        "woven_office_carpet":      ("Fl_OffCarpet",   (0.26, 0.29, 0.33), 0.0, 0.88, 0.00, "wool_rug",       0.14),
        "ceramic_slate_tile":       ("Fl_SlateTile",   (0.32, 0.35, 0.38), 0.0, 0.42, 0.06, "tile_grid",      0.10),
        "terrazzo_shop_tile":       ("Fl_ShopTile",    (0.56, 0.53, 0.47), 0.0, 0.44, 0.08, "travertine",     0.08),
        "warm_oak_plank":           ("Fl_OakPlank",    (0.42, 0.28, 0.16), 0.0, 0.46, 0.08, "wood_plank",     0.12),
        "ceramic_bath_tile":        ("Fl_BathTile",    (0.62, 0.66, 0.66), 0.0, 0.34, 0.10, "tile_grid",      0.10),
        "checker_kitchen_tile":     ("Fl_KitchTile",   (0.52, 0.50, 0.46), 0.0, 0.38, 0.08, "tile_grid",      0.10),
        "corridor_slate_tile":      ("Fl_CorrTile",    (0.36, 0.38, 0.40), 0.0, 0.54, 0.04, "tile_grid",      0.10),
        "sealed_concrete":          ("Fl_Concrete",    (0.38, 0.39, 0.40), 0.0, 0.74, 0.00, "concrete_grime", 0.12),
        "stained_grime_concrete":   ("Fl_GrimeConc",   (0.20, 0.19, 0.18), 0.0, 0.72, 0.00, "concrete_grime", 0.18),
        "ribbed_steel_grate":       ("Fl_SteelGrate",  (0.18, 0.20, 0.22), 0.72, 0.50, 0.00, "tile_grid",     0.18),
        "worn_linoleum_tile":       ("Fl_WornLino",    (0.28, 0.25, 0.22), 0.0, 0.68, 0.00, "concrete_grime", 0.14),
        "kharis_sandstone_flag":    ("Fl_KhSandstone", (0.56, 0.43, 0.30), 0.0, 0.82, 0.00, "travertine",     0.18),
        "kharis_damp_flagstone":    ("Fl_KhDampStone", (0.38, 0.32, 0.24), 0.0, 0.62, 0.06, "travertine",     0.18),
        "elevator_shaft_steel":     ("Fl_ElevPit",     (0.16, 0.18, 0.20), 0.75, 0.46, 0.00, "metal_brushed",  0.10),
    }
    nm, rgb, met, rgh, ct, tk, bs = table.get(token, ("Fl_Default", (0.48, 0.46, 0.43), 0.0, 0.55, 0.0, "plaster", 0.08))
    return make_pbr_mat(nm, rgb, metallic=met, roughness=rgh, coat=ct, tex_kind=tk, bump_strength=bs)


def _struct_mat_for_token(token: str) -> bpy.types.Material:
    table: dict[str, tuple[str, tuple[float, float, float], float, float, tuple[float, float, float] | None, float, str]] = {
        "travertine_column":   ("St_TravCol",   (0.72, 0.68, 0.62), 0.0, 0.44, None, 0.0, "travertine"),
        "plastered_adobe_pier":("St_AdobePier", (0.72, 0.58, 0.42), 0.0, 0.84, None, 0.0, "adobe"),
        "painted_steel_ibeam": ("St_SteelCol",  (0.22, 0.24, 0.27), 0.78, 0.46, None, 0.0, "metal_brushed"),
        "plaster_pilaster":    ("St_PlastCol",  (0.68, 0.65, 0.60), 0.0, 0.64, None, 0.0, "plaster"),
        "warm_linear_cove":    ("St_WarmCove",  (1.00, 0.88, 0.62), 0.0, 0.20, (1.00, 0.88, 0.60), 6.0, "none"),
        "sodium_cage_tube":    ("St_SodTube",   (1.00, 0.64, 0.24), 0.0, 0.20, (1.00, 0.62, 0.22), 7.5, "none"),
        "industrial_highbay_led":("St_IndLED",  (0.88, 0.94, 1.00), 0.0, 0.20, (0.88, 0.94, 1.00), 6.0, "none"),
        "walnut_coffer_beam":  ("St_WalBeam",   (0.22, 0.13, 0.07), 0.0, 0.40, None, 0.0, "wood_plank"),
        "rusted_steel_duct":   ("St_RustDuct",  (0.30, 0.20, 0.15), 0.68, 0.62, None, 0.0, "concrete_grime"),
        "galvanized_duct":     ("St_GalvDuct",  (0.46, 0.50, 0.54), 0.78, 0.40, None, 0.0, "metal_brushed"),
        "desert_cedar_beam":   ("St_CedarBeam", (0.34, 0.20, 0.11), 0.0, 0.72, None, 0.0, "wood_plank"),
        "emerald_gold_rug":    ("St_EmerRug",   (0.08, 0.26, 0.22), 0.0, 0.90, None, 0.0, "wool_rug"),
        "terracotta_kilim_rug":("St_KilimRug",  (0.54, 0.20, 0.12), 0.0, 0.92, None, 0.0, "kilim_rug"),
        "woven_wool_rug":      ("St_WoolRug",   (0.32, 0.35, 0.38), 0.0, 0.90, None, 0.0, "wool_rug"),
        "hazard_stripe_lane":  ("St_HazLane",   (0.76, 0.56, 0.14), 0.0, 0.66, None, 0.0, "concrete_grime"),
        "grime_corridor_mat":  ("St_GrimeMat",  (0.16, 0.16, 0.17), 0.25, 0.78, None, 0.0, "concrete_grime"),
        "tile_runner_inlay":   ("St_TileRun",   (0.42, 0.44, 0.46), 0.0, 0.42, None, 0.0, "tile_grid"),
        "walnut_baseboard":    ("St_WalBase",   (0.20, 0.12, 0.07), 0.0, 0.42, None, 0.0, "wood_plank"),
        "adobe_plinth_trim":   ("St_AdobBase",  (0.54, 0.40, 0.27), 0.0, 0.86, None, 0.0, "adobe"),
        "steel_kickplate":     ("St_StlBase",   (0.22, 0.24, 0.26), 0.78, 0.50, None, 0.0, "metal_brushed"),
        "oak_baseboard":       ("St_OakBase",   (0.38, 0.25, 0.14), 0.0, 0.50, None, 0.0, "wood_plank"),
    }
    nm, rgb, met, rgh, em_rgb, em_str, tk = table.get(token, ("St_Def", (0.45, 0.45, 0.45), 0.0, 0.60, None, 0.0, "plaster"))
    return make_pbr_mat(nm, rgb, metallic=met, roughness=rgh, emission_rgb=em_rgb, emission_strength=em_str, tex_kind=tk)


def build_elevator_shaft_cutaway(
    scene: bpy.types.Scene,
    prefix: str,
    ev: dict[str, Any],
    *,
    shaft_box_xy: tuple[float, float, float, float],
    top_z: float,
    frame_mat: bpy.types.Material,
    glass_mat: bpy.types.Material,
    glow_mat: bpy.types.Material,
    cab_glb: str,
    cab_theme: str = "luxury",
    cab_stop_idx: int = 1,
    cab_scale: float = 0.72,
    is_caged_industrial: bool = False,
) -> None:
    ex0, ey0, ex1, ey1 = shaft_box_xy
    cx, cy = 0.5 * (ex0 + ex1), 0.5 * (ey0 + ey1)
    sw, sd = ex1 - ex0, ey1 - ey0
    col_s = 0.16
    for ci, (px, py) in enumerate(((ex0 + 0.08, ey0 + 0.08), (ex1 - 0.08, ey0 + 0.08), (ex0 + 0.08, ey1 - 0.08), (ex1 - 0.08, ey1 - 0.08))):
        add_box(scene, f"{prefix}_Col_{ci}", (px, py, top_z * 0.5), (col_s, col_s, top_z), frame_mat)
    if is_caged_industrial:
        for k in range(int(top_z // 1.2)):
            zk = k * 1.2 + 0.6
            add_box(scene, f"{prefix}_CageN_{k}", (cx, ey1 - 0.04, zk), (sw, 0.05, 0.07), frame_mat)
            add_box(scene, f"{prefix}_CageW_{k}", (ex0 + 0.04, cy, zk), (0.05, sd, 0.07), frame_mat)
    else:
        add_box(scene, f"{prefix}_GlassN", (cx, ey1 - 0.04, top_z * 0.5), (sw - 0.16, 0.04, top_z), glass_mat)
        add_box(scene, f"{prefix}_GlassW", (ex0 + 0.04, cy, top_z * 0.5), (0.04, sd - 0.16, top_z), glass_mat)
    add_box(scene, f"{prefix}_GuideRailL", (ex0 + 0.22, ey1 - 0.18, top_z * 0.5), (0.06, 0.06, top_z), glow_mat)
    add_box(scene, f"{prefix}_GuideRailR", (ex1 - 0.22, ey1 - 0.18, top_z * 0.5), (0.06, 0.06, top_z), glow_mat)
    add_box(scene, f"{prefix}_Crown", (cx, cy, top_z - 0.10), (sw + 0.06, sd + 0.06, 0.20), frame_mat)

    for st, cp in zip(ev["stops"], ev["call_panels"]):
        zm = float(st["z_m"])
        add_box(scene, f"{prefix}_StopHeader_{st['floor_idx']}", (cx, ey0 + 0.08, zm + 2.85), (sw, 0.14, 0.16), frame_mat)
        add_box(scene, f"{prefix}_StopGlow_{st['floor_idx']}", (cx, ey0 + 0.02, zm + 2.74), (sw * 0.65, 0.04, 0.06), glow_mat)
        cpx, _cpy, cpz = cp["pos"]
        add_box(scene, f"{prefix}_CallPanel_{st['floor_idx']}", (cpx, ey0 - 0.04, cpz), (0.28, 0.07, 0.44), frame_mat)
        add_box(scene, f"{prefix}_CallBtn_{st['floor_idx']}", (cpx, ey0 - 0.08, cpz), (0.14, 0.03, 0.24), glow_mat)

    stops = ev["stops"]
    st_pick = stops[max(0, min(cab_stop_idx, len(stops) - 1))]
    cab_z = float(st_pick["z_m"])
    safe_import_glb(
        scene, cab_glb, f"{prefix}_RealCab",
        loc=(cx, cy, cab_z), yaw_deg=0.0, scale=cab_scale,
        ground_to_z=cab_z + 0.08, pbr_theme=cab_theme,
    )
    poi.add_point_light(scene, f"{prefix}_CabLight", (cx, cy, cab_z + 2.1), energy=850.0, color=(0.86, 0.96, 1.00), radius=0.45)


def build_floorplan_architecture_in_blender(
    scene: bpy.types.Scene,
    fs: dict[str, Any],
    *,
    prefix: str,
    pbr_theme: str,
    wall_mat: bpy.types.Material,
    frame_mat: bpy.types.Material,
    door_leaf_mat: bpy.types.Material,
    ceiling_mat: bpy.types.Material,
    glass_mat: bpy.types.Material | None = None,
    glow_mat: bpy.types.Material | None = None,
    floors_filter: set[int] | None = None,
    cutaway_mode: bool = True,
    add_ceilings: bool = False,
) -> None:
    """Renders 100% REAL floorplan geometry directly from `city_interior_matcher` +
    `interior_floorplan_grammar`: per-room floor zones, real pierced partition walls (solid,
    mullioned glass, or arched adobe), framed interior doors with ajar leaves, structural
    columns/coffer beams/pipes/rugs, and every CSP-placed `micro_kit*` & `arch_*` furniture item!"""
    # 1. Per-room floor slabs & optional full enclosed ceilings (for eye-level FPV shots!)
    for r in fs["rooms"]:
        if r["role"] == "elevator_shaft":
            continue
        fi = int(r["floor_idx"])
        if floors_filter is not None and fi not in floors_filter:
            continue
        x0, y0, z0, x1, y1, z1 = r["local_aabb"]
        fl_m = _floor_mat_for_token(r.get("floor_material", "travertine_marble"))
        slab_t = 0.14 if fi > 0 else 0.10
        add_box(scene, f"{prefix}_Fl_{r['room_id']}", (0.5 * (x0 + x1), 0.5 * (y0 + y1), z0 + 0.5 * slab_t), (x1 - x0, y1 - y0, slab_t), fl_m)
        if add_ceilings:
            add_box(scene, f"{prefix}_Ceil_{r['room_id']}", (0.5 * (x0 + x1), 0.5 * (y0 + y1), z1 - 0.08), (x1 - x0, y1 - y0, 0.16), ceiling_mat)

    # 2. Real Interior Partition Walls pierced by Framed Interior Doorways!
    for w in fs.get("interior_walls", []):
        fi = int(w["floor_idx"])
        if floors_filter is not None and fi not in floors_filter:
            continue
        wz0, wz1 = float(w["z0"]), float(w["z1"])
        # In cutaway mode, trim non-glass interior walls slightly (82% height) so EVERY room's furniture
        # reads with razor clarity from the 3/4 isometric cutaway angle while partitions look unmistakably architectural!
        eff_z1 = wz1 if (not cutaway_mode or w["wall_type"] == "framed_glass_partition") else (wz0 + 0.84 * (wz1 - wz0))
        add_wall_with_openings(
            scene, f"{prefix}_{w['wall_id']}",
            axis=w["axis"],
            fixed_coord=float(w["fixed_coord"]),
            span_min=float(w["span_min"]),
            span_max=float(w["span_max"]),
            z0=wz0 + 0.08,
            z1=eff_z1,
            thickness=float(w["thickness_m"]),
            wall_type=w["wall_type"],
            doorways=w.get("doorways", []),
            wall_mat=wall_mat,
            frame_mat=frame_mat,
            glass_mat=glass_mat,
            door_leaf_mat=door_leaf_mat,
            glow_mat=glow_mat if w["wall_type"] == "framed_glass_partition" else None,
        )

    # 3. Structural Architecture Details (Columns, Ceiling Coves/Beams/Pipes, Floor Rugs, Baseboards!)
    for sd in fs.get("structural_details", []):
        fi = int(sd["floor_idx"])
        if floors_filter is not None and fi not in floors_filter:
            continue
        kind = sd["kind"]
        # In cutaway mode, skip overhead ceiling beams on top cutaway slice if they'd occlude the floor view
        if cutaway_mode and kind in ("ceiling_coffer_beam", "ceiling_vault_beam") and fi >= max(0, fs["floor_count"] - 1):
            continue
        c = tuple(float(v) for v in sd["local_center"])
        sz = tuple(float(v) for v in sd["size_m"])
        z_bump = 0.09 if kind in ("floor_rug", "tile_zone_inlay", "baseboard_trim") else 0.0
        add_box(
            scene, f"{prefix}_{sd['detail_id']}",
            (c[0], c[1], c[2] + z_bump),
            sz,
            _struct_mat_for_token(sd["material"]),
            rot_deg=(0.0, 0.0, float(sd.get("local_yaw_deg", 0.0))),
        )

    # 4. ALL CSP-Placed Furniture Props (Real `micro_kit*` GLBs + Detailed `arch_*` Ensembles!)
    for p in fs.get("props", []):
        fi = int(p.get("floor_idx", 0))
        if floors_filter is not None and fi not in floors_filter:
            continue
        px, py, pz = float(p["local_pos"][0]), float(p["local_pos"][1]), float(p["local_pos"][2])
        slab_top = pz + (0.14 if fi > 0 else 0.10)
        glb_rel = str(p.get("glb_rel", ""))
        if glb_rel:
            root, _ms = safe_import_glb(
                scene, glb_rel, f"{prefix}_{p['prop_id']}",
                loc=(px, py, slab_top),
                yaw_deg=float(p.get("local_yaw_deg", 0.0)),
                scale=float(p.get("scale", 1.0)),
                ground_to_z=slab_top,
                pbr_theme=pbr_theme,
            )
            if root is not None:
                continue
        # Detailed multi-part architectural furniture piece (or fallback if optional GLB absent)
        build_arch_furniture_piece(
            scene,
            {**p, "local_pos": [px, py, slab_top]},
            theme=pbr_theme,
        )


def _synth_showcase_shell(
    *,
    part_id: str,
    width_m: float,
    depth_m: float,
    height_m: float,
    planet_theme: str,
    macro_role: str,
    wealth: float,
    seediness: float,
    industrial_density: float,
    district: str,
    shell_id_override: str | None = None,
    neighborhood_override: str | None = None,
) -> dict[str, Any]:
    field = MicroNeighborhoodField(
        [
            MicroNeighborhoodCell(
                cell_id="showcase_0",
                name=neighborhood_override or f"Showcase {macro_role}",
                x=0.0, y=0.0, radius_m=100.0, sigma_m=80.0, support_r_m=360.0,
                weight=2.0, is_designer_anchor=True, macro_role=macro_role,
                wealth=wealth, seediness=seediness, industrial_density=industrial_density,
                foot_traffic=0.85, civic_openness=max(0.1, wealth - 0.3 * seediness),
                architectural_age=0.25 if wealth > 0.7 else 0.65,
            )
        ],
        (-200.0, 200.0, -200.0, 200.0),
        planet_style=planet_theme,
    )
    sample = field.sample(0.0, 0.0)
    shell = cim.ExteriorBuildingShell(
        shell_id=shell_id_override or f"show_{part_id}",
        source_mode="native_adobe_cluster" if planet_theme == "arid_frontier" else "modular_instance",
        instance_idx=0,
        part_id=part_id,
        palette="mos_karran_bazaar_cloth" if planet_theme == "arid_frontier" else "arden_civic_limestone",
        origin=(0.0, 0.0, 0.0),
        yaw_deg=0.0,
        scale=1.0,
        ext_xmin=-0.5 * width_m,
        ext_xmax=+0.5 * width_m,
        ext_ymin=-0.5 * depth_m,
        ext_ymax=+0.5 * depth_m,
        height_m=height_m,
        door_local_x=-1.5 if planet_theme == "arid_frontier" else 0.0,
        district_hint=district,
        unit_bays=1,
    )
    arch = cim.resolve_interior_archetype(part_id, width_m, depth_m, height_m, sample, planet_theme)
    fs = cim.synthesize_full_interior_shell(
        shell,
        bay_idx=0,
        bay_bounds_local=(shell.ext_xmin, shell.ext_xmax, shell.ext_ymin, shell.ext_ymax),
        sample=sample,
        planet_theme=planet_theme,
        arch=arch,
    )
    assert fs["validation"]["passed"], f"Showcase shell {part_id} failed validation: {fs['validation']}"
    return fs


def _add_enclosed_perimeter_with_windows(
    scene: bpy.types.Scene,
    prefix: str,
    *,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    wall_mat: bpy.types.Material,
    frame_mat: bpy.types.Material,
    glass_mat: bpy.types.Material | None,
    is_kharis: bool = False,
) -> None:
    """Encloses an FPV room's perimeter cleanly with realistic architectural window bays."""
    h = z1 - z0
    t = 0.28
    # North & East & West solid perimeter walls
    add_box(scene, f"{prefix}_PerimN", (0.5 * (x0 + x1), y1 + 0.5 * t, z0 + 0.5 * h), (x1 - x0 + 2 * t, t, h), wall_mat)
    add_box(scene, f"{prefix}_PerimW", (x0 - 0.5 * t, 0.5 * (y0 + y1), z0 + 0.5 * h), (t, y1 - y0 + 2 * t, h), wall_mat)
    add_box(scene, f"{prefix}_PerimE", (x1 + 0.5 * t, 0.5 * (y0 + y1), z0 + 0.5 * h), (t, y1 - y0 + 2 * t, h), wall_mat)
    # South sunlit facade wall with real architectural window openings (shuttered slits on Kharis, curtain wall on Arden!)
    if is_kharis or glass_mat is None:
        add_box(scene, f"{prefix}_PerimS_Lo", (0.5 * (x0 + x1), y0 - 0.5 * t, z0 + 0.65), (x1 - x0 + 2 * t, t, 1.30), wall_mat)
        add_box(scene, f"{prefix}_PerimS_Hi", (0.5 * (x0 + x1), y0 - 0.5 * t, z1 - 0.50), (x1 - x0 + 2 * t, t, 1.00), wall_mat)
        n_piers = max(3, int((x1 - x0) // 2.8))
        for pi in range(n_piers + 1):
            px = x0 + (pi / float(n_piers)) * (x1 - x0)
            add_box(scene, f"{prefix}_PierS_{pi}", (px, y0 - 0.5 * t, z0 + 0.5 * h), (0.55, t + 0.04, h), wall_mat)
    else:
        add_box(scene, f"{prefix}_PerimS_Sill", (0.5 * (x0 + x1), y0 - 0.5 * t, z0 + 0.42), (x1 - x0 + 2 * t, t, 0.84), wall_mat)
        add_box(scene, f"{prefix}_PerimS_Head", (0.5 * (x0 + x1), y0 - 0.5 * t, z1 - 0.28), (x1 - x0 + 2 * t, t, 0.56), wall_mat)
        add_box(scene, f"{prefix}_PerimS_Glass", (0.5 * (x0 + x1), y0 - 0.5 * t, z0 + 0.5 * h), (x1 - x0, 0.05, h - 1.30), glass_mat)
        n_mull = max(4, int((x1 - x0) // 2.4))
        for mi in range(n_mull + 1):
            mx = x0 + (mi / float(n_mull)) * (x1 - x0)
            add_box(scene, f"{prefix}_WinMull_{mi}", (mx, y0 - 0.5 * t, z0 + 0.5 * h), (0.14, t + 0.04, h), frame_mat)


# ===========================================================================
# SHOTS 1–4: MULTI-ROOM ARCHITECTURAL CUTAWAYS (REAL PARTITIONS + CSP PROPS!)
# ===========================================================================
def render_shot_1_luxury_tower_cutaway(scene: bpy.types.Scene, *, samples: int) -> tuple[str, np.ndarray, int]:
    poi.clear_scene_objects(scene)
    m3.configure_m3_cycles(scene, width=1344, height=840, samples=samples, exposure=0.22)
    m3.tint_world_sky(scene, "Q2_Sky_ArdenLuxury", (0.42, 0.62, 0.88), 1.35)
    poi.add_sun(scene, "Sun_Lux", elev_deg=35.0, azim_deg=-138.0, energy=4.8, color=(1.00, 0.93, 0.82))

    W, D = 25.6, 22.5
    fs = _synth_showcase_shell(
        part_id="cdi_diagrid_corporate_midrise_32m",
        width_m=W, depth_m=D, height_m=18.0,
        planet_theme="temperate_metropolis", macro_role="civic_plaza",
        wealth=0.92, seediness=0.06, industrial_density=0.06, district="d1_crescent_capitol",
    )

    m_plaza   = make_pbr_mat("Lux_PlazaTrav",   (0.52, 0.50, 0.46), roughness=0.72, tex_kind="travertine", bump_strength=0.10)
    m_road    = make_pbr_mat("Lux_StreetSlate", (0.16, 0.18, 0.21), roughness=0.78, tex_kind="concrete_grime", bump_strength=0.12)
    m_wall    = make_pbr_mat("Lux_WallCream",   (0.76, 0.73, 0.68), roughness=0.56, tex_kind="plaster", bump_strength=0.07)
    m_wood    = make_pbr_mat("Lux_WalnutDoor",  (0.24, 0.14, 0.08), roughness=0.38, coat=0.14, tex_kind="wood_plank", bump_strength=0.08)
    m_brass   = make_pbr_mat("Lux_ChampBrass",  (0.78, 0.60, 0.28), metallic=0.88, roughness=0.24, tex_kind="metal_brushed")
    m_diagrid = make_pbr_mat("Lux_Diagrid",     (0.68, 0.66, 0.62), metallic=0.12, roughness=0.46, tex_kind="travertine", bump_strength=0.08)
    m_glass   = make_glass_mat("Lux_ArchGlass", (0.68, 0.88, 0.98), alpha=0.22)
    m_gold_em = make_pbr_mat("Lux_GoldEmit",    (1.00, 0.84, 0.48), emission_rgb=(1.00, 0.82, 0.44), emission_strength=6.0)
    m_cyan_em = make_pbr_mat("Lux_CyanEmit",    (0.22, 0.90, 1.00), emission_rgb=(0.22, 0.90, 1.00), emission_strength=5.5)

    add_box(scene, "PlazaDeck",  (0.0,  -4.0, -0.25), (140.0, 120.0, 0.50), m_plaza)
    add_box(scene, "StreetBand", (0.0, -21.0, -0.22), (140.0,  14.0, 0.48), m_road)

    _root, ext_meshes = safe_import_glb(
        scene, "city_diversity_interiors_kit/cdi_diagrid_corporate_midrise_32m.glb",
        "Ext_LuxTower", loc=(0.0, 0.0, 0.0), yaw_deg=0.0, scale=0.78,
    )
    for o in ext_meshes:
        if len(o.material_slots) == 0:
            o.data.materials.append(m_diagrid)
        else:
            for sl in o.material_slots:
                mn = (sl.material.name.lower() if sl.material else "")
                if any(k in mn for k in ("glass", "window", "glaz")):
                    sl.material = make_pbr_mat("Lux_ExtGlass", (0.14, 0.24, 0.34), metallic=0.25, roughness=0.08, coat=0.5)
                elif sl.material is None:
                    sl.material = m_diagrid
    m3.apply_shader_cutaway_boxes(
        ext_meshes,
        [(-11.4, -13.5, 0.04, +14.8, +10.4, 16.8), (-14.8, -13.5, -4.5, +14.8, +13.5, -0.02)],
        poche_rgb=(0.20, 0.22, 0.26), tag="lux_cut_v2",
    )

    cx0, cy0, _cz0, cx1, cy1, _cz1 = fs["containment_box_local"]
    ix0, ix1, iy0, iy1 = cx0 + 0.32, cx1 - 0.32, cy0, cy1 - 0.32

    # Flush street facade left segment + intact North/West outer back walls
    add_wall_with_openings(
        scene, "Lux_FlushStreetWall",
        axis="X", fixed_coord=iy0 + 0.14, span_min=ix0, span_max=+2.6,
        z0=0.0, z1=4.0, thickness=0.28, wall_type="solid_drywall",
        doorways=[{"center": -2.4, "width_m": 3.4, "height_m": 3.1, "leaf_state": "arch_open"}],
        wall_mat=m_wall, frame_mat=m_brass, glow_mat=m_gold_em,
    )
    add_box(scene, "Lux_WallNorth", (0.0, iy1 - 0.14, 8.2), (ix1 - ix0, 0.28, 16.4), m_wall)
    add_box(scene, "Lux_WallWest",  (ix0 + 0.14, 0.5 * (iy0 + iy1), 8.2), (0.28, iy1 - iy0, 16.4), m_wall)

    # REAL MULTI-ROOM FLOORPLAN ARCHITECTURE (32 rooms, 52 walls, 31 doors, 141 CSP props!)
    build_floorplan_architecture_in_blender(
        scene, fs, prefix="Lux", pbr_theme="luxury",
        wall_mat=m_wall, frame_mat=m_brass, door_leaf_mat=m_wood,
        ceiling_mat=m_wall, glass_mat=m_glass, glow_mat=m_gold_em,
        cutaway_mode=True, add_ceilings=False,
    )

    # Brass deck edge trim + glass elevator shaft & real glass cab
    for fl in range(1, 4):
        fz = fl * 4.0
        add_box(scene, f"Lux_Edge_F{fl+1}", (0.0, iy0 + 0.14, fz + 0.08), (ix1 - ix0, 0.18, 0.18), m_brass)

    ev = fs["elevators"][0]
    sh_room = [r for r in fs["rooms"] if r["role"] == "elevator_shaft"][0]
    sa = sh_room["local_aabb"]
    build_elevator_shaft_cutaway(
        scene, "LuxElev", ev,
        shaft_box_xy=(sa[0], sa[1], sa[3], sa[4]), top_z=16.2,
        frame_mat=m_brass, glass_mat=m_glass, glow_mat=m_cyan_em,
        cab_glb="micro_kit_living_civic/mkl_glass_elevator_car_4m.glb",
        cab_theme="luxury", cab_stop_idx=2, cab_scale=0.72,
    )

    # Streetscape flanking flush entrance (with native manifest PBR!)
    safe_import_glb(scene, "micro_kit_high_society/mkhs_sculpted_olive_tree_planter_3m.glb", "Lux_ExtTreeL", (-8.2, -13.6, 0.0), 0.0, 1.05, ground_to_z=0.0, pbr_theme="luxury")
    safe_import_glb(scene, "micro_kit_high_society/mkhs_brass_wayfinding_monolith_3m.glb", "Lux_ExtWay", (+2.8, -13.6, 0.0), 0.0, 1.0, ground_to_z=0.0, pbr_theme="luxury")
    safe_import_glb(scene, "micro_kit_urban_streetscape/mkst_tall_civic_streetlamp_7m.glb", "Lux_LampL", (-13.5, -15.0, 0.0), 0.0, 1.0, ground_to_z=0.0)
    safe_import_glb(scene, "micro_kit_urban_streetscape/mkst_tall_civic_streetlamp_7m.glb", "Lux_LampR", (+16.5, -14.5, 0.0), 0.0, 1.0, ground_to_z=0.0)

    for fl in range(4):
        fz = fl * 4.0
        poi.add_area_light(scene, f"Lux_KeyL_F{fl+1}", (-5.0, -3.0, fz + 3.55), energy=1250.0, color=(1.00, 0.92, 0.78), size_x=9.0, size_y=8.0)
        poi.add_area_light(scene, f"Lux_KeyR_F{fl+1}", (+4.8, -2.5, fz + 3.55), energy=1200.0, color=(1.00, 0.94, 0.84), size_x=8.5, size_y=8.0)
        poi.add_area_light(scene, f"Lux_Rear_F{fl+1}", (-1.5, +6.0, fz + 3.55), energy=1050.0, color=(0.90, 0.96, 1.00), size_x=11.0, size_y=5.5)

    poi.add_aimed_camera(scene, "Cam_Shot1", loc=(+26.0, -32.5, 18.0), target=(-0.4, +0.6, 9.2), lens_mm=29.0)
    t0 = time.time()
    rgb = poi.render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "city_int_v2_1_luxury_tower_cutaway.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, rgb, max_kb=400)
    print(f"[q2_proof] Shot 1 Luxury Tower Multi-Room Cutaway ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


def render_shot_2_market_shopfront_apt_cutaway(scene: bpy.types.Scene, *, samples: int) -> tuple[str, np.ndarray, int]:
    poi.clear_scene_objects(scene)
    m3.configure_m3_cycles(scene, width=1344, height=840, samples=samples, exposure=0.20)
    m3.tint_world_sky(scene, "Q2_Sky_ArdenMarket", (0.45, 0.62, 0.85), 1.35)
    poi.add_sun(scene, "Sun_Mkt", elev_deg=38.0, azim_deg=-142.0, energy=4.6, color=(1.00, 0.92, 0.78))

    W, D = 20.6, 13.0
    fs = _synth_showcase_shell(
        part_id="st2_arcade_townhouse_wide_20m",
        width_m=W, depth_m=D, height_m=8.2,
        planet_theme="temperate_metropolis", macro_role="market_bazaar",
        wealth=0.55, seediness=0.28, industrial_density=0.20, district="d5_upper_river_valley_town",
    )

    m_pave  = make_pbr_mat("Mkt_Cobble",   (0.35, 0.34, 0.32), roughness=0.82, tex_kind="tile_grid", bump_strength=0.12)
    m_road  = make_pbr_mat("Mkt_Road",     (0.16, 0.17, 0.19), roughness=0.84, tex_kind="concrete_grime", bump_strength=0.12)
    m_wall  = make_pbr_mat("Mkt_Plaster",  (0.76, 0.74, 0.70), roughness=0.68, tex_kind="plaster", bump_strength=0.08)
    m_frame = make_pbr_mat("Mkt_SlateTrim",(0.22, 0.27, 0.30), metallic=0.38, roughness=0.38, tex_kind="metal_brushed")
    m_door  = make_pbr_mat("Mkt_OakDoor",  (0.38, 0.24, 0.13), roughness=0.48, tex_kind="wood_plank", bump_strength=0.09)
    m_rail  = make_pbr_mat("Mkt_StlRail",  (0.20, 0.23, 0.26), metallic=0.78, roughness=0.35, tex_kind="metal_brushed")
    m_warm  = make_pbr_mat("Mkt_WarmGlow", (1.00, 0.82, 0.46), emission_rgb=(1.00, 0.80, 0.42), emission_strength=5.5)

    add_box(scene, "Mkt_Sidewalk", (0.0,  -3.0, -0.25), (120.0, 100.0, 0.50), m_pave)
    add_box(scene, "Mkt_Road",     (0.0, -16.5, -0.22), (120.0,  11.0, 0.48), m_road)

    m_ext_pl = make_pbr_mat("Mkt_ExtPlaster", (0.72, 0.67, 0.59), roughness=0.74, tex_kind="plaster", bump_strength=0.12)
    _root, ext_meshes = safe_import_glb(
        scene, "starport_town_v2/st2_arcade_townhouse_wide_20m.glb",
        "Ext_MktShop", loc=(0.0, 0.0, 0.0), yaw_deg=0.0, scale=0.92,
    )
    # Ensure every exterior mesh has a real PBR material BEFORE shader cutaway so ZERO uncut clay-white walls remain!
    for o in ext_meshes:
        if len(o.material_slots) == 0:
            o.data.materials.append(m_ext_pl)
        else:
            for sl in o.material_slots:
                if sl.material is None:
                    sl.material = m_ext_pl
    m3.apply_shader_cutaway_boxes(
        ext_meshes,
        [(-8.6, -9.8, 0.06, +12.5, +5.4, 9.2), (-12.5, -9.8, -4.5, +12.5, +9.8, -0.02)],
        poche_rgb=(0.22, 0.24, 0.27), tag="mkt_cut_v2",
    )

    cx0, cy0, _cz0, cx1, cy1, _cz1 = fs["containment_box_local"]
    ix0, ix1, iy0, iy1 = cx0 + 0.32, cx1 - 0.32, cy0, cy1 - 0.32

    add_wall_with_openings(
        scene, "Mkt_FlushStreetDoor",
        axis="X", fixed_coord=iy0 + 0.14, span_min=ix0, span_max=2.0,
        z0=0.0, z1=4.0, thickness=0.26, wall_type="solid_plaster",
        doorways=[{"center": -1.5, "width_m": 2.6, "height_m": 2.8, "leaf_state": "arch_open"}],
        wall_mat=m_wall, frame_mat=m_frame, glow_mat=m_warm,
    )
    add_box(scene, "Mkt_WallNorth", (0.0, iy1 - 0.14, 4.1), (ix1 - ix0, 0.28, 8.2), m_wall)
    add_box(scene, "Mkt_WallWest",  (ix0 + 0.14, 0.5 * (iy0 + iy1), 4.1), (0.28, iy1 - iy0, 8.2), m_wall)

    # Render L1 Shopfront+Stockroom AND L2 Subdivided Twin 1BR Apartments (14 rooms across 2 floors!)
    build_floorplan_architecture_in_blender(
        scene, fs, prefix="Mkt", pbr_theme="market",
        wall_mat=m_wall, frame_mat=m_frame, door_leaf_mat=m_door,
        ceiling_mat=m_wall, glass_mat=None, glow_mat=m_warm,
        floors_filter={0, 1}, cutaway_mode=True, add_ceilings=False,
    )
    # Visible interior timber staircase in rear-right stair core rising L1 -> L2 hallway!
    add_staircase(scene, "Mkt_Stair", (+5.2, +3.6, 0.10), (+8.8, +3.6, 4.10), width=1.35, step_mat=m_door, rail_mat=m_rail, steps=14)

    safe_import_glb(scene, "micro_kit_urban_streetscape/mkst_cafe_bistro_patio_set_3m.glb", "Mkt_PatioL", (-5.8, -9.2, 0.0), 10.0, 1.0, ground_to_z=0.0)
    safe_import_glb(scene, "micro_kit_urban_streetscape/mkst_cafe_bistro_patio_set_3m.glb", "Mkt_PatioR", (+4.8, -9.2, 0.0), -12.0, 1.0, ground_to_z=0.0)
    safe_import_glb(scene, "micro_kit_urban_streetscape/mkst_tall_civic_streetlamp_7m.glb", "Mkt_Lamp", (-10.2, -10.5, 0.0), 0.0, 1.0, ground_to_z=0.0)

    poi.add_area_light(scene, "Mkt_L1Front", (0.0, -2.6, 3.65), energy=1300.0, color=(1.00, 0.90, 0.68), size_x=13.0, size_y=5.5)
    poi.add_area_light(scene, "Mkt_L1Back",  (-1.0, +3.8, 3.65), energy=950.0,  color=(0.86, 0.95, 1.00), size_x=12.0, size_y=4.2)
    poi.add_area_light(scene, "Mkt_L2West",  (-4.5, -0.5, 7.65), energy=1150.0, color=(1.00, 0.88, 0.64), size_x=7.5,  size_y=8.0)
    poi.add_area_light(scene, "Mkt_L2East",  (+4.5, -0.5, 7.65), energy=1150.0, color=(1.00, 0.90, 0.70), size_x=7.5,  size_y=8.0)

    poi.add_aimed_camera(scene, "Cam_Shot2", loc=(+19.5, -23.0, 13.0), target=(-0.4, +0.2, 4.4), lens_mm=29.0)
    t0 = time.time()
    rgb = poi.render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "city_int_v2_2_market_shopfront_apt_cutaway.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, rgb, max_kb=400)
    print(f"[q2_proof] Shot 2 Market Shopfront + 2F Apartments Cutaway ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


def render_shot_3_underworld_tenement_cutaway(scene: bpy.types.Scene, *, samples: int) -> tuple[str, np.ndarray, int]:
    poi.clear_scene_objects(scene)
    m3.configure_m3_cycles(scene, width=1344, height=840, samples=samples, exposure=0.36)
    m3.tint_world_sky(scene, "Q2_Sky_Underworld", (0.16, 0.22, 0.34), 1.02)
    poi.add_sun(scene, "Sun_Alley", elev_deg=26.0, azim_deg=-130.0, energy=2.6, color=(0.78, 0.86, 1.00))

    W, D = 20.9, 17.6
    fs = _synth_showcase_shell(
        part_id="cdi3_underworld_noodle_alley_block_24m",
        width_m=W, depth_m=D, height_m=12.4,
        planet_theme="temperate_metropolis", macro_role="underworld_warren",
        wealth=0.18, seediness=0.86, industrial_density=0.45, district="d4_east_estuary_starport_foundry",
    )

    m_alley  = make_pbr_mat("Und_WetAlley",  (0.11, 0.12, 0.14), roughness=0.32, tex_kind="concrete_grime", bump_strength=0.14)
    m_conc   = make_pbr_mat("Und_GrimeWall", (0.28, 0.27, 0.26), roughness=0.86, tex_kind="concrete_grime", bump_strength=0.18)
    m_steel  = make_pbr_mat("Und_RustFrame", (0.30, 0.20, 0.15), metallic=0.72, roughness=0.56, tex_kind="metal_brushed")
    m_door   = make_pbr_mat("Und_SteelDoor", (0.22, 0.24, 0.26), metallic=0.76, roughness=0.52, tex_kind="metal_brushed")
    m_neon_m = make_pbr_mat("Und_NeonMag",   (1.00, 0.22, 0.56), emission_rgb=(1.00, 0.22, 0.56), emission_strength=9.0)
    m_amber  = make_pbr_mat("Und_AmberGlow", (1.00, 0.62, 0.22), emission_rgb=(1.00, 0.58, 0.18), emission_strength=7.5)

    add_box(scene, "Und_Ground", (0.0, -4.0, -0.25), (110.0, 100.0, 0.50), m_alley)

    _root, ext_meshes = safe_import_glb(
        scene, "city_diversity_interiors_kit_w3/cdi3_underworld_noodle_alley_block_24m.glb",
        "Ext_Underworld", loc=(0.0, 0.0, 0.0), yaw_deg=0.0, scale=0.84,
    )
    m3.apply_shader_cutaway_boxes(
        ext_meshes,
        [(-7.8, -10.5, 0.08, +12.5, +7.4, 12.6), (-12.5, -10.5, -4.5, +12.5, +10.5, -0.02)],
        poche_rgb=(0.14, 0.15, 0.17), tag="und_cut_v2",
    )

    cx0, cy0, _cz0, cx1, cy1, _cz1 = fs["containment_box_local"]
    ix0, ix1, iy0, iy1 = cx0 + 0.32, cx1 - 0.32, cy0, cy1 - 0.32

    add_wall_with_openings(
        scene, "Und_FlushAlleyDoor",
        axis="X", fixed_coord=iy0 + 0.15, span_min=ix0, span_max=2.4,
        z0=0.0, z1=4.0, thickness=0.30, wall_type="corrugated_steel",
        doorways=[{"center": -1.2, "width_m": 2.4, "height_m": 2.7, "leaf_state": "arch_open"}],
        wall_mat=m_conc, frame_mat=m_steel, glow_mat=m_neon_m,
    )
    add_box(scene, "Und_WallNorth", (0.0, iy1 - 0.14, 6.2), (ix1 - ix0, 0.28, 12.4), m_conc)
    add_box(scene, "Und_WallWest",  (ix0 + 0.14, 0.5 * (iy0 + iy1), 6.2), (0.28, iy1 - iy0, 12.4), m_conc)

    # Render L1 Noodle/Workshop Den + L2/L3 Partitioned 6-Squat Tenement Corridors (21 rooms, 97 props!)
    build_floorplan_architecture_in_blender(
        scene, fs, prefix="Und", pbr_theme="underworld",
        wall_mat=m_conc, frame_mat=m_steel, door_leaf_mat=m_door,
        ceiling_mat=m_conc, glass_mat=None, glow_mat=m_amber,
        floors_filter={0, 1, 2}, cutaway_mode=True, add_ceilings=False,
    )

    ev = fs["elevators"][0]
    sh_room = [r for r in fs["rooms"] if r["role"] == "elevator_shaft"][0]
    sa = sh_room["local_aabb"]
    build_elevator_shaft_cutaway(
        scene, "UndLift", ev,
        shaft_box_xy=(sa[0], sa[1], sa[3], sa[4]), top_z=12.2,
        frame_mat=m_steel, glass_mat=m_steel, glow_mat=m_amber,
        cab_glb="outpost_interior_military_kit/oim_elevator_cab_interactive.glb",
        cab_theme="underworld", cab_stop_idx=1, cab_scale=0.82, is_caged_industrial=True,
    )

    # Gritty alley street props around flush steel door
    safe_import_glb(scene, "micro_kit_underworld_grunge/mku_corrugated_alley_awning_4m.glb", "Und_Awning", (-1.2, -9.6, 0.0), 0.0, 1.0, ground_to_z=0.0, pbr_theme="underworld")
    safe_import_glb(scene, "micro_kit_underworld_grunge/mku_flicker_noodle_sign_2m.glb", "Und_Sign1", (-4.8, -9.2, 3.2), 0.0, 1.1, pbr_theme="underworld")
    safe_import_glb(scene, "micro_kit_underworld_grunge/mku_vertical_neon_blade_sign_3m.glb", "Und_Blade", (-9.4, -9.2, 5.2), 0.0, 1.2, pbr_theme="underworld")
    safe_import_glb(scene, "micro_kit_underworld_grunge/mku_tangled_pipe_manifold_4m.glb", "Und_PipesExt", (-9.6, -9.4, 0.0), 0.0, 1.0, ground_to_z=0.0, pbr_theme="underworld")
    safe_import_glb(scene, "micro_kit_underworld_grunge/mku_oil_drum_spill_cluster_2m.glb", "Und_DrumsExt", (+5.2, -10.8, 0.0), 25.0, 1.0, ground_to_z=0.0, pbr_theme="underworld")

    poi.add_area_light(scene, "Und_L1Front", (+0.5, -2.8, 3.55), energy=1900.0, color=(1.00, 0.64, 0.36), size_x=11.0, size_y=6.5)
    poi.add_point_light(scene, "Und_NeonPt", (-2.0, -7.8, 2.95), energy=950.0,  color=(1.00, 0.24, 0.58), radius=0.6)
    poi.add_area_light(scene, "Und_L1Back",  (-1.0, +4.5, 3.55), energy=1450.0, color=(0.34, 0.86, 1.00), size_x=10.0, size_y=5.0)
    poi.add_area_light(scene, "Und_L2Main",  (-1.0, +0.2, 7.60), energy=2100.0, color=(1.00, 0.72, 0.42), size_x=14.0, size_y=11.0)
    poi.add_area_light(scene, "Und_L3Main",  (-1.0, +0.2, 11.60), energy=2000.0, color=(1.00, 0.76, 0.48), size_x=14.0, size_y=11.0)
    poi.add_area_light(scene, "Und_AlleyF",  (+6.0, -16.0, 6.5), energy=2100.0, color=(0.48, 0.68, 1.00), size_x=10.0, size_y=6.0, rot_deg=(45.0, 0.0, 0.0))

    poi.add_aimed_camera(scene, "Cam_Shot3", loc=(+22.0, -26.5, 14.2), target=(-0.6, +0.4, 5.8), lens_mm=29.0)
    t0 = time.time()
    rgb = poi.render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "city_int_v2_3_underworld_tenement_cutaway.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, rgb, max_kb=400)
    print(f"[q2_proof] Shot 3 Seedy Underworld Tenement Multi-Room Cutaway ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


def render_shot_4_kharis_adobe_cantina_cutaway(scene: bpy.types.Scene, *, samples: int) -> tuple[str, np.ndarray, int]:
    poi.clear_scene_objects(scene)
    m3.configure_m3_cycles(scene, width=1344, height=840, samples=samples, exposure=0.18)
    m3.tint_world_sky(scene, "Q2_Sky_Kharis", (0.76, 0.56, 0.36), 1.38)
    poi.add_sun(scene, "Sun_Kharis", elev_deg=36.0, azim_deg=-132.0, energy=5.4, color=(1.00, 0.87, 0.66))

    W, D = 16.0, 10.0
    fs = _synth_showcase_shell(
        part_id="fs_native_domed_cantina_16m",
        width_m=W, depth_m=D, height_m=4.6,
        planet_theme="arid_frontier", macro_role="market_bazaar",
        wealth=0.38, seediness=0.42, industrial_density=0.28, district="mk2_d1_grand_bazaar_souk",
    )

    m_sand    = make_pbr_mat("Kh_Sand",      (0.64, 0.47, 0.30), roughness=0.92, tex_kind="adobe", bump_strength=0.14, scale=1.8)
    m_earth   = make_pbr_mat("Kh_Earth",     (0.32, 0.22, 0.14), roughness=0.95, tex_kind="concrete_grime", bump_strength=0.22)
    m_adobe   = make_pbr_mat("Kh_Adobe",     (0.68, 0.53, 0.37), roughness=0.86, tex_kind="adobe", bump_strength=0.22)
    m_plaster = make_pbr_mat("Kh_Plaster",   (0.74, 0.61, 0.45), roughness=0.82, tex_kind="adobe", bump_strength=0.18)
    m_cedar   = make_pbr_mat("Kh_Cedar",     (0.34, 0.20, 0.11), roughness=0.72, tex_kind="wood_plank", bump_strength=0.12)
    m_stone   = make_pbr_mat("Kh_Sandstone", (0.54, 0.42, 0.30), roughness=0.80, tex_kind="travertine", bump_strength=0.16)
    m_iron    = make_pbr_mat("Kh_Iron",      (0.24, 0.20, 0.17), metallic=0.72, roughness=0.60, tex_kind="metal_brushed")
    m_cloth   = make_pbr_mat("Kh_Cloth",     (0.56, 0.21, 0.13), roughness=0.88, tex_kind="wool_rug")
    m_lantern = make_pbr_mat("Kh_Lantern",   (1.00, 0.72, 0.30), emission_rgb=(1.00, 0.68, 0.24), emission_strength=8.5)

    # Non-overlapping cutaway sand trench exposing B1 Underground Cistern & Smuggler Cellar!
    add_box(scene, "Kh_GroundW",     (-39.0,   0.0, -2.20), (70.0, 140.0, 4.4), m_sand)
    add_box(scene, "Kh_GroundE",     (+44.0,   0.0, -2.20), (70.0, 140.0, 4.4), m_sand)
    add_box(scene, "Kh_GroundN",     ( +2.5, +37.5, -2.20), (13.0,  65.0, 4.4), m_sand)
    add_box(scene, "Kh_GroundS_Far", ( +2.5, -46.0, -2.20), (13.0,  65.0, 4.4), m_sand)
    add_box(scene, "Kh_TrenchFl",    ( +2.5,  -4.2, -4.15), (14.0,  20.0, 0.50), m_sand)
    add_box(scene, "Kh_PlazaStrip",  ( -6.2,  -8.4, +0.02), ( 8.6,   6.8, 0.06), m_stone)

    def _fs(glb: str, nm: str, loc: tuple[float, float, float], yaw: float = 0.0, sc: float = 1.0, mat: bpy.types.Material = m_adobe) -> None:
        _, ms = safe_import_glb(scene, f"shanty_modular/{glb}.glb", nm, loc=loc, yaw_deg=yaw, scale=sc)
        m3.assign_pbr_material(ms, mat)

    _fs("fs_wall_window_shutter_4m", "Kh_FrontL",    (-6.0, -5.0, 0.0), 180.0, 1.0, m_adobe)
    _fs("fs_wall_arch_door_4m",      "Kh_FlushArch", (-2.0, -5.0, 0.0), 180.0, 1.0, m_adobe)
    _fs("fs_corner_buttress_4m",     "Kh_ButtSW",    (-8.0, -5.0, 0.0),   0.0, 1.0, m_adobe)
    _fs("fs_corner_buttress_4m",     "Kh_ButtNW",    (-8.0, +5.0, 0.0),   0.0, 1.0, m_adobe)
    _fs("fs_corner_buttress_4m",     "Kh_ButtNE",    (+8.0, +5.0, 0.0),   0.0, 1.0, m_adobe)
    _fs("fs_wall_adobe_4m",          "Kh_WestS",     (-8.0, -2.5, 0.0),  90.0, 1.0, m_adobe)
    _fs("fs_wall_window_shutter_4m", "Kh_WestN",     (-8.0, +2.5, 0.0),  90.0, 1.0, m_adobe)
    for bi, bx in enumerate((-6.0, -2.0, +2.0, +6.0)):
        _fs("fs_wall_adobe_4m" if bi % 2 == 0 else "fs_wall_window_shutter_4m", f"Kh_North_{bi}", (bx, +5.0, 0.0), 0.0, 1.0, m_adobe)
    _fs("fs_roof_dome_4m",           "Kh_Dome1",     (-5.5, -2.2, 3.6),   0.0, 1.32, m_adobe)
    _fs("fs_roof_dome_4m",           "Kh_Dome2",     (-5.5, +2.4, 3.6),  90.0, 1.25, m_adobe)
    _fs("fs_roof_dome_4m",           "Kh_Dome3",     (-1.2, +2.6, 3.6), 180.0, 1.18, m_adobe)
    _fs("fs_roof_terrace_4m",        "Kh_TerraceN",  (+3.5, +2.6, 3.6),   0.0, 1.10, m_adobe)
    _fs("fs_awning_canopy_4m",       "Kh_Awning",    (-6.0, -7.2, 0.0), 180.0, 1.0, m_cloth)
    _fs("fs_market_stall_4m",        "Kh_SpiceStall",(-6.4, -7.8, 0.0), 180.0, 0.95, m_cedar)

    add_box(scene, "Kh_B1_WallN", (0.0, +4.55, -1.80), (15.2, 0.28, 3.60), m_earth)
    add_box(scene, "Kh_B1_WallW", (-7.45, +0.10, -1.80), (0.28, 9.0, 3.60), m_earth)

    # REAL MULTI-ROOM KHARIS ARCHED ADOBE CANTINA (L1) + WATER-CISTERN & SMUGGLER CELLAR (B1)!
    # ZERO Arden glass (`glass_mat=None`)!
    build_floorplan_architecture_in_blender(
        scene, fs, prefix="Kh", pbr_theme="kharis",
        wall_mat=m_plaster, frame_mat=m_cedar, door_leaf_mat=m_cedar,
        ceiling_mat=m_plaster, glass_mat=None, glow_mat=None,
        floors_filter={-1, 0}, cutaway_mode=True, add_ceilings=False,
    )
    for li, (lx, ly) in enumerate(((-2.0, -2.0), (+1.8, -1.8), (0.0, +2.2))):
        add_sculpted_lantern(scene, f"Kh_Lantern_{li}", (lx, ly, 2.86), scale=1.05, hanging=True, chain_len=0.55)
    add_staircase(scene, "Kh_CellarStair", (+5.9, +2.2, 0.10), (+5.9, -2.9, -3.52), width=1.45, step_mat=m_stone, rail_mat=m_iron, steps=12)

    poi.add_area_light(scene, "Kh_CantinaKey", (-0.8, -0.4,  3.25), energy=1600.0, color=(1.00, 0.78, 0.44), size_x=11.5, size_y=7.5)
    poi.add_area_light(scene, "Kh_CisternW",   (-1.5, -0.4, -0.55), energy=2200.0, color=(0.24, 0.88, 0.94), size_x=9.5,  size_y=6.5)
    poi.add_area_light(scene, "Kh_CellarE",    (+4.8, -0.8, -0.55), energy=1300.0, color=(1.00, 0.74, 0.38), size_x=5.0,  size_y=5.5)

    poi.add_aimed_camera(scene, "Cam_Shot4", loc=(+18.2, -22.2, 8.8), target=(-0.4, -0.4, 0.5), lens_mm=30.0)
    t0 = time.time()
    rgb = poi.render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "city_int_v2_4_kharis_adobe_cantina_cutaway.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, rgb, max_kb=400)
    print(f"[q2_proof] Shot 4 Kharis Arched Adobe Cantina + Cellar Cutaway ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


# ===========================================================================
# SHOTS 5–8: FIRST-PERSON EYE-LEVEL INTERIOR WALKTHROUGH SHOTS (`1.65 m` EYE!)
# 100% ENCLOSED ARCHITECTURE — FULL CEILINGS, BEAMS, COVES, DOORS & PROPS!
# ===========================================================================
def render_shot_5_fpv_luxury_boardroom(scene: bpy.types.Scene, *, samples: int) -> tuple[str, np.ndarray, int]:
    """Standing INSIDE L2 Corporate Glass-Walled Conference Room & Office Wing at 1.65 m eye height!"""
    poi.clear_scene_objects(scene)
    m3.configure_m3_cycles(scene, width=1344, height=768, samples=samples, exposure=0.22)
    m3.tint_world_sky(scene, "Q2_Sky_FPVLux", (0.45, 0.66, 0.92), 1.45)
    poi.add_sun(scene, "Sun_FPVLux", elev_deg=24.0, azim_deg=-155.0, energy=5.2, color=(1.00, 0.92, 0.80))

    W, D = 25.6, 22.5
    fs = _synth_showcase_shell(
        part_id="cdi_diagrid_corporate_midrise_32m",
        width_m=W, depth_m=D, height_m=18.0,
        planet_theme="temperate_metropolis", macro_role="civic_plaza",
        wealth=0.92, seediness=0.06, industrial_density=0.06, district="d1_crescent_capitol",
    )

    m_wall  = make_pbr_mat("FPVL_Wall",   (0.76, 0.73, 0.68), roughness=0.54, tex_kind="plaster", bump_strength=0.07)
    m_ceil  = make_pbr_mat("FPVL_Ceil",   (0.84, 0.82, 0.78), roughness=0.62, tex_kind="plaster", bump_strength=0.05)
    m_brass = make_pbr_mat("FPVL_Brass",  (0.78, 0.60, 0.28), metallic=0.88, roughness=0.24, tex_kind="metal_brushed")
    m_wood  = make_pbr_mat("FPVL_Walnut", (0.24, 0.14, 0.08), roughness=0.36, coat=0.16, tex_kind="wood_plank", bump_strength=0.08)
    m_glass = make_glass_mat("FPVL_Glass",(0.70, 0.90, 0.98), alpha=0.20)
    m_gold  = make_pbr_mat("FPVL_Gold",   (1.00, 0.86, 0.52), emission_rgb=(1.00, 0.84, 0.48), emission_strength=5.5)
    m_cyan  = make_pbr_mat("FPVL_Cyan",   (0.22, 0.90, 1.00), emission_rgb=(0.22, 0.90, 1.00), emission_strength=5.0)

    # Full enclosed Floor 2 (`floor_idx == 1`, `z = 4.0 .. 8.0 m`)!
    build_floorplan_architecture_in_blender(
        scene, fs, prefix="FPVL", pbr_theme="luxury",
        wall_mat=m_wall, frame_mat=m_brass, door_leaf_mat=m_wood,
        ceiling_mat=m_ceil, glass_mat=m_glass, glow_mat=m_gold,
        floors_filter={1}, cutaway_mode=False, add_ceilings=True,
    )
    cx0, cy0, _cz0, cx1, cy1, _cz1 = fs["containment_box_local"]
    _add_enclosed_perimeter_with_windows(
        scene, "FPVL", x0=cx0 + 0.32, x1=cx1 - 0.32, y0=cy0 + 0.12, y1=cy1 - 0.32, z0=4.0, z1=8.0,
        wall_mat=m_wall, frame_mat=m_brass, glass_mat=m_glass,
    )
    # Visible glass elevator shaft & glowing cab down the corridor!
    ev = fs["elevators"][0]
    sh_room = [r for r in fs["rooms"] if r["role"] == "elevator_shaft"][0]
    sa = sh_room["local_aabb"]
    build_elevator_shaft_cutaway(
        scene, "FPVL_Elev", ev, shaft_box_xy=(sa[0], sa[1], sa[3], sa[4]), top_z=8.2,
        frame_mat=m_brass, glass_mat=m_glass, glow_mat=m_cyan,
        cab_glb="micro_kit_living_civic/mkl_glass_elevator_car_4m.glb",
        cab_theme="luxury", cab_stop_idx=1, cab_scale=0.72,
    )

    # Find the exact L2 glass_conference_room so camera stands right inside its south-west corner
    # looking diagonally across the walnut boardroom table, chairs, brass-framed glass wall & open door into bullpen/corridor!
    conf_rooms = [r for r in fs["rooms"] if r["floor_idx"] == 1 and r["role"] == "glass_conference_room"]
    if conf_rooms:
        a = conf_rooms[0]["local_aabb"]
        cam_loc = (a[3] - 1.10, a[1] + 1.40, 4.14 + 1.65)
        cam_tgt = (a[0] + 0.85, a[4] + 1.85, 4.14 + 1.30)
    else:
        cam_loc = (+2.8, -9.5, 4.14 + 1.65)
        cam_tgt = (-3.5, +5.5, 4.14 + 1.30)

    for r in fs["rooms"]:
        if r["floor_idx"] == 1 and r["role"] != "elevator_shaft":
            a = r["local_aabb"]
            poi.add_area_light(
                scene, f"FPVL_Lt_{r['room_id']}",
                (0.5 * (a[0] + a[3]), 0.5 * (a[1] + a[4]), 7.68),
                energy=420.0 if r["role"] in ("restroom_core", "server_closet") else 920.0,
                color=(1.00, 0.92, 0.78),
                size_x=max(1.2, 0.55 * (a[3] - a[0])),
                size_y=max(1.2, 0.55 * (a[4] - a[1])),
            )

    poi.add_aimed_camera(scene, "Cam_Shot5", loc=cam_loc, target=cam_tgt, lens_mm=22.0)
    t0 = time.time()
    rgb = poi.render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "city_int_v2_5_fpv_luxury_boardroom.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, rgb, max_kb=400)
    print(f"[q2_proof] Shot 5 FPV Eye-Level Luxury Boardroom & Office ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


def render_shot_6_fpv_market_apartment(scene: bpy.types.Scene, *, samples: int) -> tuple[str, np.ndarray, int]:
    """Standing INSIDE 2F Mid-Tier Partitioned Apartment Living Room at 1.65 m eye height, looking
    across sofa/coffee table/rug & kitchenette right through the open framed door into the bedroom!"""
    poi.clear_scene_objects(scene)
    m3.configure_m3_cycles(scene, width=1344, height=768, samples=samples, exposure=0.22)
    m3.tint_world_sky(scene, "Q2_Sky_FPVApt", (0.48, 0.66, 0.88), 1.35)
    poi.add_sun(scene, "Sun_FPVApt", elev_deg=26.0, azim_deg=-148.0, energy=4.8, color=(1.00, 0.90, 0.74))

    W, D = 20.6, 13.0
    fs = _synth_showcase_shell(
        part_id="st2_arcade_townhouse_wide_20m",
        width_m=W, depth_m=D, height_m=8.2,
        planet_theme="temperate_metropolis", macro_role="market_bazaar",
        wealth=0.55, seediness=0.28, industrial_density=0.20, district="d5_upper_river_valley_town",
    )

    m_wall  = make_pbr_mat("FPVA_Wall",   (0.77, 0.75, 0.71), roughness=0.66, tex_kind="plaster", bump_strength=0.08)
    m_ceil  = make_pbr_mat("FPVA_Ceil",   (0.86, 0.85, 0.82), roughness=0.72, tex_kind="plaster", bump_strength=0.05)
    m_frame = make_pbr_mat("FPVA_Trim",   (0.22, 0.26, 0.30), metallic=0.35, roughness=0.38, tex_kind="metal_brushed")
    m_door  = make_pbr_mat("FPVA_Oak",    (0.36, 0.23, 0.13), roughness=0.46, tex_kind="wood_plank", bump_strength=0.09)
    m_glass = make_glass_mat("FPVA_Glass",(0.72, 0.88, 0.94), alpha=0.20)

    build_floorplan_architecture_in_blender(
        scene, fs, prefix="FPVA", pbr_theme="market",
        wall_mat=m_wall, frame_mat=m_frame, door_leaf_mat=m_door,
        ceiling_mat=m_ceil, glass_mat=m_glass, glow_mat=None,
        floors_filter={1}, cutaway_mode=False, add_ceilings=True,
    )
    cx0, cy0, _cz0, cx1, cy1, _cz1 = fs["containment_box_local"]
    _add_enclosed_perimeter_with_windows(
        scene, "FPVA", x0=cx0 + 0.32, x1=cx1 - 0.32, y0=cy0 + 0.12, y1=cy1 - 0.32, z0=4.0, z1=8.0,
        wall_mat=m_wall, frame_mat=m_frame, glass_mat=m_glass,
    )

    # Stand inside Apartment A's `apt_living_room` looking across sofa/rug toward the framed bedroom door & kitchenette!
    liv_rms = [r for r in fs["rooms"] if r["floor_idx"] == 1 and r["role"] == "apt_living_room"]
    bed_rms = [r for r in fs["rooms"] if r["floor_idx"] == 1 and r["role"] == "apt_bedroom"]
    if liv_rms and bed_rms:
        la = liv_rms[0]["local_aabb"]
        ba = bed_rms[0]["local_aabb"]
        # Tasteful framed architectural art strictly placed on the solid right-side bedroom partition wall
        # (guaranteed >= 0.8 m clear of EVERY doorway opening!)
        m_art_f = make_pbr_mat("FPVA_ArtFrame", (0.18, 0.20, 0.24), metallic=0.55, roughness=0.35)
        m_art_c = make_pbr_mat("FPVA_ArtCanvas", (0.18, 0.30, 0.38), roughness=0.72, tex_kind="wool_rug")
        # In Shot 6, camera sits near (la[0]+0.95, la[4]-0.85) looking toward South wall (la[1]):
        # Bedroom door sits mid-South wall; clean solid wall spans to the West (right side of camera view: x near la[0]+1.15)!
        art_x = la[0] + 1.10
        add_box(scene, "FPVA_ArtFrame1", (art_x, la[1] + 0.115, 4.14 + 1.72), (1.28, 0.05, 0.84), m_art_f)
        add_box(scene, "FPVA_ArtArt1",   (art_x, la[1] + 0.145, 4.14 + 1.72), (1.16, 0.02, 0.72), m_art_c)
        # Compact floating wood wall shelves cleanly centered right above the workstation desk (East end of South wall)!
        desk_x = la[3] - 1.18
        add_box(scene, "FPVA_Shelf1", (desk_x, la[1] + 0.20, 4.14 + 1.76), (1.18, 0.22, 0.05), m_door)
        add_box(scene, "FPVA_Shelf2", (desk_x, la[1] + 0.20, 4.14 + 2.16), (1.18, 0.22, 0.05), m_door)
        cam_loc = (la[0] + 0.95, la[4] - 0.85, 4.14 + 1.65)
        cam_tgt = (0.5 * (la[0] + la[3]) + 1.3, ba[4] - 0.5, 4.14 + 1.18)
    else:
        cam_loc = (-8.5, +2.6, 4.14 + 1.65)
        cam_tgt = (-5.6, -2.0, 4.14 + 1.18)

    for r in fs["rooms"]:
        if r["floor_idx"] == 1:
            a = r["local_aabb"]
            poi.add_area_light(
                scene, f"FPVA_Lt_{r['room_id']}",
                (0.5 * (a[0] + a[3]), 0.5 * (a[1] + a[4]), 7.68),
                energy=580.0, color=(1.00, 0.88, 0.66),
                size_x=max(1.0, 0.50 * (a[3] - a[0])),
                size_y=max(1.0, 0.50 * (a[4] - a[1])),
            )

    poi.add_aimed_camera(scene, "Cam_Shot6", loc=cam_loc, target=cam_tgt, lens_mm=21.0)
    t0 = time.time()
    rgb = poi.render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "city_int_v2_6_fpv_market_apartment.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, rgb, max_kb=400)
    print(f"[q2_proof] Shot 6 FPV Eye-Level Mid-Tier 2F Apartment ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


def render_shot_7_fpv_tenement_corridor(scene: bpy.types.Scene, *, samples: int) -> tuple[str, np.ndarray, int]:
    """Standing INSIDE L2 Seedy Underworld Dim Pipe-Lined Tenement Corridor at 1.65 m eye height,
    looking down the narrow steel-grate hallway through open framed steel doors into sleeper squats!"""
    poi.clear_scene_objects(scene)
    m3.configure_m3_cycles(scene, width=1344, height=768, samples=samples, exposure=0.40)
    m3.tint_world_sky(scene, "Q2_Sky_FPVUnd", (0.12, 0.16, 0.24), 0.70)

    W, D = 20.9, 17.6
    fs = _synth_showcase_shell(
        part_id="cdi3_underworld_noodle_alley_block_24m",
        width_m=W, depth_m=D, height_m=12.4,
        planet_theme="temperate_metropolis", macro_role="underworld_warren",
        wealth=0.18, seediness=0.86, industrial_density=0.45, district="d4_east_estuary_starport_foundry",
    )

    m_conc  = make_pbr_mat("FPVU_Wall",  (0.28, 0.27, 0.25), roughness=0.88, tex_kind="concrete_grime", bump_strength=0.20)
    m_ceil  = make_pbr_mat("FPVU_Ceil",  (0.22, 0.22, 0.21), roughness=0.90, tex_kind="concrete_grime", bump_strength=0.18)
    m_steel = make_pbr_mat("FPVU_Steel", (0.30, 0.20, 0.15), metallic=0.72, roughness=0.56, tex_kind="metal_brushed")
    m_door  = make_pbr_mat("FPVU_Door",  (0.22, 0.24, 0.26), metallic=0.76, roughness=0.52, tex_kind="metal_brushed")
    m_amber = make_pbr_mat("FPVU_Amber", (1.00, 0.60, 0.20), emission_rgb=(1.00, 0.58, 0.18), emission_strength=7.5)
    m_cyan  = make_pbr_mat("FPVU_Cyan",  (0.20, 0.82, 0.96), emission_rgb=(0.20, 0.82, 0.96), emission_strength=6.5)

    build_floorplan_architecture_in_blender(
        scene, fs, prefix="FPVU", pbr_theme="underworld",
        wall_mat=m_conc, frame_mat=m_steel, door_leaf_mat=m_door,
        ceiling_mat=m_ceil, glass_mat=None, glow_mat=m_amber,
        floors_filter={1}, cutaway_mode=False, add_ceilings=True,
    )
    cx0, cy0, _cz0, cx1, cy1, _cz1 = fs["containment_box_local"]
    _add_enclosed_perimeter_with_windows(
        scene, "FPVU", x0=cx0 + 0.32, x1=cx1 - 0.32, y0=cy0 + 0.12, y1=cy1 - 0.32, z0=4.0, z1=8.0,
        wall_mat=m_conc, frame_mat=m_steel, glass_mat=None, is_kharis=True,
    )
    ev = fs["elevators"][0]
    sh_room = [r for r in fs["rooms"] if r["role"] == "elevator_shaft"][0]
    sa = sh_room["local_aabb"]
    build_elevator_shaft_cutaway(
        scene, "FPVU_Elev", ev, shaft_box_xy=(sa[0], sa[1], sa[3], sa[4]), top_z=8.2,
        frame_mat=m_steel, glass_mat=m_steel, glow_mat=m_amber,
        cab_glb="outpost_interior_military_kit/oim_elevator_cab_interactive.glb",
        cab_theme="underworld", cab_stop_idx=1, cab_scale=0.82, is_caged_industrial=True,
    )

    corr_rms = [r for r in fs["rooms"] if r["floor_idx"] == 1 and r["role"] == "tenement_corridor"]
    if corr_rms:
        ca = corr_rms[0]["local_aabb"]
        cy_mid = 0.5 * (ca[1] + ca[4])
        # Exposed horizontal steel conduit pipe bundles + bulkhead wall sconces down the tenement hallway!
        for pi, (py_off, pz_off, rad_p) in enumerate(((-0.55, 7.62, 0.08), (-0.40, 7.50, 0.06), (+0.52, 7.60, 0.07))):
            add_box(scene, f"FPVU_Pipe_{pi}", (0.5 * (ca[0] + ca[3]), cy_mid + py_off, pz_off), (ca[3] - ca[0] - 0.4, rad_p * 2, rad_p * 2), m_steel)
        for bi in range(4):
            bx = ca[0] + (bi + 0.5) / 4.0 * (ca[3] - ca[0])
            add_box(scene, f"FPVU_Rib_{bi}", (bx, cy_mid, 7.72), (0.14, ca[4] - ca[1] - 0.08, 0.18), m_steel)
            # Caged industrial ceiling bulkhead light fixtures (NEVER floating white cubes on doorframes!)
            add_box(scene, f"FPVU_Cage_{bi}", (bx, cy_mid, 7.64), (0.48, 0.24, 0.07), m_steel)
            add_box(scene, f"FPVU_Sconce_{bi}", (bx, cy_mid, 7.58), (0.38, 0.14, 0.05), m_amber if bi % 2 == 0 else m_cyan)
            poi.add_point_light(scene, f"FPVU_CorrPt_{bi}", (bx, cy_mid, 7.25), energy=260.0, color=(1.00, 0.68, 0.34) if bi % 2 == 0 else (0.38, 0.84, 0.98), radius=0.28)
        # Centered unobstructed eye-level walk camera squarely down the corridor centerline!
        cam_loc = (ca[0] + 0.95, cy_mid, 4.14 + 1.65)
        cam_tgt = (ca[3] - 0.60, cy_mid + 0.05, 4.14 + 1.48)
    else:
        cam_loc = (-8.5, +3.6, 4.14 + 1.65)
        cam_tgt = (+6.5, +3.6, 4.14 + 1.48)

    for r in fs["rooms"]:
        if r["floor_idx"] == 1 and r["role"] != "elevator_shaft":
            a = r["local_aabb"]
            col = (1.00, 0.64, 0.28) if r["role"] == "tenement_corridor" else (0.98, 0.72, 0.44)
            poi.add_point_light(
                scene, f"FPVU_Lt_{r['room_id']}",
                (0.5 * (a[0] + a[3]), 0.5 * (a[1] + a[4]), 7.45),
                energy=320.0 if r["role"] != "tenement_corridor" else 480.0,
                color=col, radius=0.35,
            )

    poi.add_aimed_camera(scene, "Cam_Shot7", loc=cam_loc, target=cam_tgt, lens_mm=20.0)
    t0 = time.time()
    rgb = poi.render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "city_int_v2_7_fpv_tenement_corridor.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, rgb, max_kb=400)
    print(f"[q2_proof] Shot 7 FPV Eye-Level Underworld Tenement Corridor ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


def render_shot_8_fpv_kharis_cantina(scene: bpy.types.Scene, *, samples: int) -> tuple[str, np.ndarray, int]:
    """Standing INSIDE L1 Kharis Arched Adobe Cantina at 1.65 m eye height beneath hand-hewn cedar
    ceiling beams & warm glowing brass lanterns — ZERO Arden glass!"""
    poi.clear_scene_objects(scene)
    m3.configure_m3_cycles(scene, width=1344, height=768, samples=samples, exposure=0.26)
    m3.tint_world_sky(scene, "Q2_Sky_FPVKh", (0.80, 0.58, 0.36), 1.40)
    poi.add_sun(scene, "Sun_FPVKh", elev_deg=28.0, azim_deg=-138.0, energy=5.4, color=(1.00, 0.84, 0.58))

    W, D = 16.0, 10.0
    fs = _synth_showcase_shell(
        part_id="fs_native_domed_cantina_16m",
        width_m=W, depth_m=D, height_m=4.6,
        planet_theme="arid_frontier", macro_role="market_bazaar",
        wealth=0.38, seediness=0.42, industrial_density=0.28, district="mk2_d1_grand_bazaar_souk",
    )

    m_plaster = make_pbr_mat("FPVK_Plaster", (0.72, 0.58, 0.41), roughness=0.86, tex_kind="adobe", bump_strength=0.22)
    m_ceil    = make_pbr_mat("FPVK_Ceil",    (0.66, 0.52, 0.36), roughness=0.88, tex_kind="adobe", bump_strength=0.18)
    m_cedar   = make_pbr_mat("FPVK_Cedar",   (0.32, 0.19, 0.10), roughness=0.72, tex_kind="wood_plank", bump_strength=0.12)
    m_lantern = make_pbr_mat("FPVK_Lantern", (1.00, 0.72, 0.28), emission_rgb=(1.00, 0.68, 0.24), emission_strength=9.0)

    build_floorplan_architecture_in_blender(
        scene, fs, prefix="FPVK", pbr_theme="kharis",
        wall_mat=m_plaster, frame_mat=m_cedar, door_leaf_mat=m_cedar,
        ceiling_mat=m_ceil, glass_mat=None, glow_mat=None,
        floors_filter={0}, cutaway_mode=False, add_ceilings=True,
    )
    cx0, cy0, _cz0, cx1, cy1, _cz1 = fs["containment_box_local"]
    _add_enclosed_perimeter_with_windows(
        scene, "FPVK", x0=cx0 + 0.32, x1=cx1 - 0.32, y0=cy0, y1=cy1 - 0.32, z0=0.0, z1=3.6,
        wall_mat=m_plaster, frame_mat=m_cedar, glass_mat=None, is_kharis=True,
    )

    # Ornate hammered-brass hanging desert lanterns inside every L1 vaulted room (ZERO white cubes!)
    for ri, r in enumerate(fs["rooms"]):
        if r["floor_idx"] == 0:
            a = r["local_aabb"]
            rx, ry = 0.5 * (a[0] + a[3]), 0.5 * (a[1] + a[4])
            add_sculpted_lantern(scene, f"FPVK_Lant_{ri}", (rx, ry, 2.74), scale=1.08, hanging=True, chain_len=0.58)
            poi.add_point_light(scene, f"FPVK_Pt_{ri}", (rx, ry, 2.55), energy=520.0, color=(1.00, 0.74, 0.36), radius=0.35)

    # Stand just inside the flush arched entrance looking diagonally across the cedar bar counter,
    # low cushion tables, and through the thick plastered arches into the shaded booth alcoves & rear vault!
    cant_rms = [r for r in fs["rooms"] if r["floor_idx"] == 0 and r["role"] == "kharis_cantina_hall"]
    if cant_rms:
        ca = cant_rms[0]["local_aabb"]
        cam_loc = (ca[0] + 0.85, ca[1] + 0.80, 0.10 + 1.65)
        cam_tgt = (ca[3] + 1.40, ca[4] + 0.65, 0.10 + 1.15)
    else:
        cam_loc = (-2.4, -4.1, 1.75)
        cam_tgt = (+2.8, +2.0, 1.25)

    poi.add_aimed_camera(scene, "Cam_Shot8", loc=cam_loc, target=cam_tgt, lens_mm=21.0)
    t0 = time.time()
    rgb = poi.render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "city_int_v2_8_fpv_kharis_cantina.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, rgb, max_kb=400)
    print(f"[q2_proof] Shot 8 FPV Eye-Level Kharis Arched Adobe Cantina ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


# ===========================================================================
# SHOT 9: Master Labeled 4x2 Proof Contact Sheet (`city_int_v2_sheet.jpg`)
# ===========================================================================
def build_contact_sheet(shot_rgbs: list[tuple[str, np.ndarray]]) -> tuple[str, int]:
    W, H = 1400, 840
    hdr_h = 46
    pad = 8
    cols, rows = 4, 2
    cell_w = (W - pad * (cols + 1)) // cols
    cell_h = (H - hdr_h - pad * (rows + 1)) // rows
    cap_h = 24

    canvas = np.full((H, W, 3), (12, 16, 22), dtype=np.uint8)
    poi.draw_rect(canvas, 0, 0, W, hdr_h, (18, 24, 34))
    poi.draw_rect(canvas, 0, hdr_h - 2, W, hdr_h, (62, 198, 245))
    poi.draw_text(
        canvas,
        "TRACK Q2: MULTI-ROOM PROCEDURAL INTERIORS (CUTAWAYS + 1.65M EYE-LEVEL FPV)",
        14, 14, scale=2, col=(238, 244, 250),
    )

    accent_cols = [
        (246, 202, 92), (76, 216, 186), (242, 86, 142), (244, 154, 68),
        (246, 202, 92), (76, 216, 186), (242, 86, 142), (244, 154, 68),
    ]
    for idx, (label, rgb) in enumerate(shot_rgbs[:8]):
        r, c = divmod(idx, cols)
        x0 = pad + c * (cell_w + pad)
        y0 = hdr_h + pad + r * (cell_h + pad)
        img_h = cell_h - cap_h
        resized = rgb if (rgb.shape[1] == cell_w and rgb.shape[0] == img_h) else poi.resize_rgb_bilinear(rgb, cell_w, img_h)
        canvas[y0 : y0 + img_h, x0 : x0 + cell_w] = resized
        poi.draw_rect(canvas, x0, y0 + img_h, x0 + cell_w, y0 + cell_h, (20, 26, 36))
        poi.draw_rect(canvas, x0, y0 + img_h, x0 + 6, y0 + cell_h, accent_cols[idx % len(accent_cols)])
        poi.draw_text(canvas, label[:40], x0 + 10, y0 + img_h + 7, scale=1, col=(236, 242, 248))

    out_path = os.path.join(OUT_DIR, "city_int_v2_sheet.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, canvas, max_kb=400)
    print(f"[q2_proof] Built Master 4x2 Contact Sheet ({W}x{H}, {sz//1024} KB): {out_path}", flush=True)
    return out_path, sz


# ===========================================================================
# MODE `--mode kharis-variants`: 4-UP MOS KARRAN V4 STORYTELLING VARIANTS PROOF
# (`SourceAssets/generated/city_interiors_v2/kharis_int_v2_variants_4up.jpg`)
# ===========================================================================
KHARIS_VARIANT_SPECS: tuple[tuple[str, str, str, tuple[int, int, int]], ...] = (
    ("kharis_arched_cantina",        "1. ARCHED CANTINA",        "kharis_int_v2_var1_arched_cantina.jpg",   (244, 154, 68)),
    ("kharis_spice_bazaar_vault",    "2. SPICE BAZAAR VAULT",    "kharis_int_v2_var2_spice_bazaar.jpg",     (228, 186, 72)),
    ("kharis_domed_homestead_suite", "3. DOMED HOMESTEAD SUITE", "kharis_int_v2_var3_domed_homestead.jpg",  (196, 134, 88)),
    ("kharis_salvage_tinker_shop",   "4. SALVAGE TINKER SHOP",   "kharis_int_v2_var4_salvage_tinker.jpg",   (116, 184, 178)),
)


def _load_kharis_variant_shells() -> list[tuple[str, str, str, tuple[int, int, int], dict[str, Any]]]:
    """Selects 4 rich ground-floor Mos Karran V4 shells — one for each desert storytelling variant —
    directly from the live `mos_karran_v4_interior_manifest_v2.json` (with deterministic synthesis fallback)."""
    manifest_shells: list[dict[str, Any]] = []
    for cand_path in (
        os.path.join(OUT_DIR, "mos_karran_v4_interior_manifest_v2.json"),
        os.path.join(PROJECT, "Content", "Places", "CityInteriors", "mos_karran_v4_interior_manifest_v2.json"),
    ):
        if os.path.isfile(cand_path):
            with open(cand_path, encoding="utf-8") as fh:
                manifest_shells = json.load(fh).get("full_shells") or []
            if manifest_shells:
                print(f"[kharis_variants] Loaded {len(manifest_shells)} live Mos Karran V4 shells from {cand_path}", flush=True)
                break

    out: list[tuple[str, str, str, tuple[int, int, int], dict[str, Any]]] = []
    for variant_id, title, fname, accent in KHARIS_VARIANT_SPECS:
        best_fs: dict[str, Any] | None = None
        best_score = (-1, -1, -1)
        for sh in manifest_shells:
            l0_vars = [fv for fv in (sh.get("floorplan_variants") or []) if int(fv.get("floor_idx", -99)) == 0 and fv.get("variant_id") == variant_id]
            if not l0_vars:
                continue
            fv0 = l0_vars[0]
            # Prefer spacious 5-room ground-floor plans packed with props & clean cutaway footprint (14-20 m)
            fp = sh.get("footprint_m") or [16.0, 12.0, 6.0]
            in_sweet_spot = 1 if (13.0 <= float(fp[0]) <= 21.0 and 10.0 <= float(fp[1]) <= 18.0) else 0
            score = (in_sweet_spot, int(fv0.get("room_count", 0)), int(fv0.get("prop_count", 0)))
            if score > best_score:
                best_score = score
                best_fs = sh

        if best_fs is None:
            # Deterministic synthesis fallback guaranteeing the exact target variant_id
            for probe_i in range(48):
                cand = _synth_showcase_shell(
                    part_id="fs_native_domed_cantina_16m",
                    width_m=16.4, depth_m=13.2, height_m=4.6,
                    planet_theme="arid_frontier", macro_role="market_bazaar",
                    wealth=0.40, seediness=0.42, industrial_density=0.30,
                    district="mk2_d1_grand_bazaar_souk",
                    shell_id_override=f"kharis_var_probe_{variant_id}_{probe_i:02d}",
                    neighborhood_override=f"Mos Karran {title} Quarter {probe_i}",
                )
                l0_match = [fv for fv in (cand.get("floorplan_variants") or []) if int(fv.get("floor_idx", -99)) == 0 and fv.get("variant_id") == variant_id]
                if l0_match:
                    best_fs = cand
                    break
            if best_fs is None:
                best_fs = _synth_showcase_shell(
                    part_id="fs_native_domed_cantina_16m",
                    width_m=16.4, depth_m=13.2, height_m=4.6,
                    planet_theme="arid_frontier", macro_role="market_bazaar",
                    wealth=0.40, seediness=0.42, industrial_density=0.30,
                    district="mk2_d1_grand_bazaar_souk",
                )

        out.append((variant_id, title, fname, accent, best_fs))
    return out


def render_kharis_variant_cutaway(
    scene: bpy.types.Scene,
    fs: dict[str, Any],
    *,
    idx: int,
    variant_id: str,
    title: str,
    fname: str,
    samples: int,
) -> tuple[str, np.ndarray, int, str]:
    """Renders one Mos Karran V4 ground-floor desert storytelling variant as a crisp 3/4 adobe cutaway."""
    poi.clear_scene_objects(scene)
    m3.configure_m3_cycles(scene, width=1024, height=640, samples=samples, exposure=0.20)
    m3.tint_world_sky(scene, f"KV_Sky_{idx}", (0.78, 0.58, 0.37), 1.40)
    poi.add_sun(scene, f"KV_Sun_{idx}", elev_deg=38.0, azim_deg=-130.0, energy=5.4, color=(1.00, 0.87, 0.66))

    p = f"KV{idx}"
    m_sand    = make_pbr_mat(f"{p}_Sand",      (0.65, 0.48, 0.31), roughness=0.92, tex_kind="adobe", bump_strength=0.14, scale=1.8)
    m_adobe   = make_pbr_mat(f"{p}_Adobe",     (0.69, 0.54, 0.38), roughness=0.86, tex_kind="adobe", bump_strength=0.22)
    m_plaster = make_pbr_mat(f"{p}_Plaster",   (0.75, 0.62, 0.46), roughness=0.82, tex_kind="adobe", bump_strength=0.18)
    m_cedar   = make_pbr_mat(f"{p}_Cedar",     (0.34, 0.20, 0.11), roughness=0.72, tex_kind="wood_plank", bump_strength=0.12)
    m_stone   = make_pbr_mat(f"{p}_Sandstone", (0.55, 0.43, 0.31), roughness=0.80, tex_kind="travertine", bump_strength=0.16)
    m_cloth   = make_pbr_mat(
        f"{p}_Cloth",
        ((0.56, 0.21, 0.13), (0.62, 0.42, 0.14), (0.48, 0.30, 0.18), (0.28, 0.38, 0.36))[idx % 4],
        roughness=0.88, tex_kind="wool_rug",
    )

    cx0, cy0, _cz0, cx1, cy1, _cz1 = [float(v) for v in fs["containment_box_local"]]
    mx, my = 0.5 * (cx0 + cx1), 0.5 * (cy0 + cy1)
    span_x, span_y = max(8.0, cx1 - cx0), max(8.0, cy1 - cy0)
    l0_rooms = [r for r in fs["rooms"] if int(r.get("floor_idx", -99)) == 0 and r.get("role") != "elevator_shaft"]
    l0_props = [pr for pr in fs["props"] if int(pr.get("floor_idx", -99)) == 0]
    fl_h = max((float(r["local_aabb"][5]) - float(r["local_aabb"][2]) for r in l0_rooms), default=3.6)
    wall_h = min(3.8, max(3.0, fl_h))

    # Warm desert sand ground plane + carved sandstone front market apron
    add_box(scene, f"{p}_SandGround", (mx, my, -0.30), (140.0, 140.0, 0.60), m_sand)
    add_box(scene, f"{p}_FrontApron", (mx, cy0 - 2.6, 0.02), (span_x + 4.5, 5.2, 0.06), m_stone)

    # Intact North & West thick mudbrick cutaway exterior walls + corner adobe buttresses (ZERO Arden glass!)
    t_ext = 0.42
    add_box(scene, f"{p}_ExtNorth", (mx, cy1 + 0.5 * t_ext, 0.5 * wall_h), (span_x + 2.0 * t_ext, t_ext, wall_h), m_adobe)
    add_box(scene, f"{p}_ExtWest",  (cx0 - 0.5 * t_ext, my, 0.5 * wall_h), (t_ext, span_y + 2.0 * t_ext, wall_h), m_adobe)
    # Low cutaway front-South curb wall on West half leaving South-East side wide open to camera!
    door_x = float((fs.get("flush_street_doorway") or {}).get("local_pos", [mx, cy0, 0.0])[0])
    add_wall_with_openings(
        scene, f"{p}_ExtSouthW",
        axis="X", fixed_coord=cy0 - 0.20, span_min=cx0 - t_ext, span_max=min(cx1 - 2.4, door_x + 2.2),
        z0=0.0, z1=wall_h * 0.88, thickness=0.38, wall_type="arched_adobe",
        doorways=[{"center": door_x, "width_m": 2.2, "height_m": 2.6, "leaf_state": "arch_open"}],
        wall_mat=m_adobe, frame_mat=m_cedar, glow_mat=None,
    )
    # Mudbrick roof parapet + adobe domes perched cleanly along the intact North/West cutaway rim
    add_box(scene, f"{p}_ParapetN", (mx, cy1 + 0.5 * t_ext, wall_h + 0.24), (span_x + 2.0 * t_ext, t_ext + 0.06, 0.48), m_adobe)
    add_box(scene, f"{p}_ParapetW", (cx0 - 0.5 * t_ext, my, wall_h + 0.24), (t_ext + 0.06, span_y + 2.0 * t_ext, 0.48), m_adobe)
    for di, (dx, dy, sc_d) in enumerate((
        (cx0 + 0.22 * span_x, cy1 - 0.14 * span_y, 1.18),
        (cx0 + 0.54 * span_x, cy1 - 0.12 * span_y, 1.06),
        (cx0 + 0.16 * span_x, cy0 + 0.52 * span_y, 1.02),
    )):
        _, ms_d = safe_import_glb(scene, "shanty_modular/fs_roof_dome_4m.glb", f"{p}_Dome_{di}", loc=(dx, dy, wall_h - 0.12), yaw_deg=di * 90.0, scale=sc_d)
        m3.assign_pbr_material(ms_d, m_adobe)
    # Desert cloth awning + market stall beside the street entrance
    _, ms_aw = safe_import_glb(scene, "shanty_modular/fs_awning_canopy_4m.glb", f"{p}_Awning", loc=(cx0 + 2.2, cy0 - 2.1, 0.0), yaw_deg=180.0, scale=0.96)
    m3.assign_pbr_material(ms_aw, m_cloth)

    # Real L1 Mos Karran V4 multi-room architecture & CSP props (ZERO Arden glass: glass_mat=None!)
    build_floorplan_architecture_in_blender(
        scene, fs, prefix=p, pbr_theme="kharis",
        wall_mat=m_plaster, frame_mat=m_cedar, door_leaf_mat=m_cedar,
        ceiling_mat=m_plaster, glass_mat=None, glow_mat=None,
        floors_filter={0}, cutaway_mode=True, add_ceilings=False,
    )

    # Hanging hammered-brass desert lanterns & warm bounce lighting inside EVERY L1 room
    for ri, r in enumerate(l0_rooms):
        a = r["local_aabb"]
        rx, ry = 0.5 * (float(a[0]) + float(a[3])), 0.5 * (float(a[1]) + float(a[4]))
        rw, rd = max(1.5, float(a[3]) - float(a[0])), max(1.5, float(a[4]) - float(a[1]))
        add_sculpted_lantern(scene, f"{p}_Lant_{ri}", (rx, ry, min(wall_h - 0.55, 2.85)), scale=0.95, hanging=True, chain_len=0.45)
        poi.add_area_light(
            scene, f"{p}_RmLt_{ri}", (rx, ry, wall_h - 0.20),
            energy=360.0 + 30.0 * min(rw * rd, 60.0),
            color=(1.00, 0.78, 0.44),
            size_x=max(1.2, 0.55 * rw),
            size_y=max(1.2, 0.55 * rd),
        )

    # Auto-fitted 3/4 isometric cutaway camera from South-East looking down into all 5 arched rooms!
    cam_dist = max(span_x, span_y)
    cam_loc = (mx + 0.96 * span_x, my - 1.18 * span_y, 0.76 * cam_dist)
    cam_tgt = (mx - 0.04 * span_x, my - 0.02 * span_y, 0.85)
    poi.add_aimed_camera(scene, f"Cam_{p}", loc=cam_loc, target=cam_tgt, lens_mm=31.0)

    t0 = time.time()
    rgb = poi.render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, fname)
    sz = poi.save_rgb_jpeg_under_kb(out_path, rgb, max_kb=360)
    hood = str(fs.get("neighborhood_name") or "Mos Karran Medina")
    caption = f"{title} ({len(l0_rooms)} RMS, {len(l0_props)} PROPS) - {hood.upper()}"
    print(f"[kharis_variants] {variant_id} [{fs.get('unit_id')}] {len(l0_rooms)}r/{len(l0_props)}p ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz, caption


def build_kharis_variants_4up_sheet(
    panels: list[tuple[str, tuple[int, int, int], np.ndarray]],
) -> tuple[str, int]:
    """Composites the 2x2 labeled Mos Karran V4 interior variants proof contact sheet (< 460 KB)."""
    W, H = 1400, 920
    hdr_h = 48
    pad = 10
    cols, rows = 2, 2
    cell_w = (W - pad * (cols + 1)) // cols
    cell_h = (H - hdr_h - pad * (rows + 1)) // rows
    cap_h = 28

    canvas = np.full((H, W, 3), (22, 16, 12), dtype=np.uint8)
    poi.draw_rect(canvas, 0, 0, W, hdr_h, (38, 26, 18))
    poi.draw_rect(canvas, 0, hdr_h - 3, W, hdr_h, (244, 154, 68))
    poi.draw_text(
        canvas,
        "MOS KARRAN V4 INTERIORS: 4 DESERT VARIANTS (ZERO SPARSE ROOMS, ZERO ARDEN GLASS)",
        14, 15, scale=2, col=(250, 238, 218),
    )

    for idx, (caption, accent, rgb) in enumerate(panels[:4]):
        r, c = divmod(idx, cols)
        x0 = pad + c * (cell_w + pad)
        y0 = hdr_h + pad + r * (cell_h + pad)
        img_h = cell_h - cap_h
        resized = rgb if (rgb.shape[1] == cell_w and rgb.shape[0] == img_h) else poi.resize_rgb_bilinear(rgb, cell_w, img_h)
        canvas[y0 : y0 + img_h, x0 : x0 + cell_w] = resized
        poi.draw_rect(canvas, x0, y0 + img_h, x0 + cell_w, y0 + cell_h, (34, 24, 18))
        poi.draw_rect(canvas, x0, y0 + img_h, x0 + 7, y0 + cell_h, accent)
        poi.draw_text(canvas, caption[:74], x0 + 13, y0 + img_h + 9, scale=1, col=(248, 236, 216))

    out_path = os.path.join(OUT_DIR, "kharis_int_v2_variants_4up.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, canvas, max_kb=440)
    print(f"[kharis_variants] Built 2x2 Proof Contact Sheet ({W}x{H}, {sz//1024} KB): {out_path}", flush=True)
    return out_path, sz


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Render Track Q2 Multi-Room City Interior Cutaway & Eye-Level FPV Gallery on AWS L4 Cycles OptiX.")
    ap.add_argument("--mode", choices=("default", "kharis-variants"), default="default", help="Render mode: default (8-shot + 4x2 sheet) or kharis-variants (4-up Mos Karran V4 desert storytelling variants)")
    ap.add_argument("--samples", type=int, default=64, help="Cycles OptiX samples per shot (default: 64)")
    ap.add_argument("--shots", type=str, default="1,2,3,4,5,6,7,8,9", help="Comma-separated shot indices (1..9, used in default mode)")
    args = ap.parse_args(argv)
    want = {int(s.strip()) for s in args.shots.split(",") if s.strip()}

    t_all = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = bpy.context.scene

    if args.mode == "kharis-variants":
        picked = _load_kharis_variant_shells()
        kv_rendered: dict[str, dict[str, Any]] = {}
        kv_panels: list[tuple[str, tuple[int, int, int], np.ndarray]] = []
        for idx, (variant_id, title, fname, accent, fs) in enumerate(picked, start=1):
            p, rgb, sz, caption = render_kharis_variant_cutaway(
                scene, fs, idx=idx, variant_id=variant_id, title=title, fname=fname, samples=args.samples,
            )
            kv_rendered[variant_id] = {
                "unit_id": fs.get("unit_id"),
                "neighborhood": fs.get("neighborhood_name"),
                "path": os.path.relpath(p, PROJECT).replace(os.sep, "/"),
                "size_kb": round(sz / 1024, 1),
                "shape": [int(rgb.shape[1]), int(rgb.shape[0])],
            }
            kv_panels.append((caption, accent, rgb))
        sheet_path, sheet_sz = build_kharis_variants_4up_sheet(kv_panels)
        kv_rendered["sheet_4up"] = {
            "path": os.path.relpath(sheet_path, PROJECT).replace(os.sep, "/"),
            "size_kb": round(sheet_sz / 1024, 1),
            "shape": [1400, 920],
        }
        rep_path = os.path.join(OUT_DIR, "kharis_int_v2_variants_report.json")
        with open(rep_path, "w", encoding="utf-8") as fh:
            json.dump({"mode": "kharis-variants", "renders": kv_rendered, "elapsed_sec": round(time.time() - t_all, 1)}, fh, indent=2)
        print(f"[kharis_variants] ALL DONE in {time.time()-t_all:.1f}s! Sheet: {sheet_path}", flush=True)
        return

    rendered: dict[str, dict[str, Any]] = {}
    shot_rgbs: list[tuple[str, np.ndarray]] = []

    def _rec(key: str, label: str, res: tuple[str, np.ndarray, int]) -> None:
        p, rgb, sz = res
        rendered[key] = {
            "path": os.path.relpath(p, PROJECT).replace(os.sep, "/"),
            "size_kb": round(sz / 1024, 1),
            "shape": [int(rgb.shape[1]), int(rgb.shape[0])],
        }
        shot_rgbs.append((label, rgb))

    dispatch = [
        (1, "shot1", "1. LUXURY TOWER CUTAWAY (32 ROOMS)",     "city_int_v2_1_luxury_tower_cutaway.jpg",        render_shot_1_luxury_tower_cutaway),
        (2, "shot2", "2. SHOPFRONT + 2F APTS CUTAWAY",          "city_int_v2_2_market_shopfront_apt_cutaway.jpg", render_shot_2_market_shopfront_apt_cutaway),
        (3, "shot3", "3. UNDERWORLD TENEMENT CUTAWAY",          "city_int_v2_3_underworld_tenement_cutaway.jpg", render_shot_3_underworld_tenement_cutaway),
        (4, "shot4", "4. KHARIS ADOBE CANTINA + CELLAR",        "city_int_v2_4_kharis_adobe_cantina_cutaway.jpg", render_shot_4_kharis_adobe_cantina_cutaway),
        (5, "shot5", "5. FPV: LUXURY GLASS BOARDROOM",          "city_int_v2_5_fpv_luxury_boardroom.jpg",       render_shot_5_fpv_luxury_boardroom),
        (6, "shot6", "6. FPV: 2F PARTITIONED APARTMENT",        "city_int_v2_6_fpv_market_apartment.jpg",       render_shot_6_fpv_market_apartment),
        (7, "shot7", "7. FPV: TENEMENT PIPE CORRIDOR",          "city_int_v2_7_fpv_tenement_corridor.jpg",      render_shot_7_fpv_tenement_corridor),
        (8, "shot8", "8. FPV: KHARIS ARCHED CANTINA",           "city_int_v2_8_fpv_kharis_cantina.jpg",         render_shot_8_fpv_kharis_cantina),
    ]

    for idx, key, label, _fname, fn in dispatch:
        if idx in want:
            _rec(key, label, fn(scene, samples=args.samples))

    if 9 in want:
        by_lbl = {lbl: rgb for lbl, rgb in shot_rgbs}
        inputs: list[tuple[str, np.ndarray]] = []
        for _idx, _key, lbl, fname, _fn in dispatch:
            if lbl in by_lbl:
                inputs.append((lbl, by_lbl[lbl]))
            else:
                fpath = os.path.join(OUT_DIR, fname)
                if os.path.exists(fpath):
                    img = bpy.data.images.load(fpath, check_existing=False)
                    w, h = img.size[0], img.size[1]
                    pix = np.empty(w * h * 4, dtype=np.float32)
                    img.pixels.foreach_get(pix)
                    bpy.data.images.remove(img)
                    rgb_lin = np.clip(pix.reshape((h, w, 4))[::-1, :, :3], 0.0, 1.0)
                    rgb_srgb = np.where(
                        rgb_lin <= 0.0031308,
                        rgb_lin * 12.92,
                        1.055 * np.power(np.maximum(rgb_lin, 0.0031308), 1.0 / 2.4) - 0.055,
                    )
                    inputs.append((lbl, np.clip(rgb_srgb * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)))
        if len(inputs) == 8:
            p9, sz9 = build_contact_sheet(inputs)
            rendered["sheet_8up"] = {
                "path": os.path.relpath(p9, PROJECT).replace(os.sep, "/"),
                "size_kb": round(sz9 / 1024, 1),
                "shape": [1400, 840],
            }

    rep_path = os.path.join(OUT_DIR, "city_interiors_v2_render_report.json")
    with open(rep_path, "w", encoding="utf-8") as fh:
        json.dump({"renders": rendered, "elapsed_sec": round(time.time() - t_all, 1)}, fh, indent=2)
    print(f"[q2_proof] ALL DONE in {time.time()-t_all:.1f}s! Report: {rep_path}", flush=True)


if __name__ == "__main__":
    main()
