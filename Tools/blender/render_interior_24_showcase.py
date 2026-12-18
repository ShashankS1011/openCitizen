#!/usr/bin/env python3
"""24-Interior Diverse Procedural City Showcase Renderer (Cycles OPTIX on Machine #1 GPU).

`Tools/blender/render_interior_24_showcase.py`

Loads all 24 curated procedural city rooms from:
  - `Content/Places/CityInteriors/interior_showcase_24_manifest.json`
  - `Content/Places/CityInteriors/meridian_v11_interior_manifest_v2.json` (16 Port Meridian rooms)
  - `Content/Places/CityInteriors/mos_karran_v4_interior_manifest_v2.json` (8 Mos Karran rooms)

Renders EVERY room at eye-level (`1.62 m`) inside its full enclosed floor architecture
using REAL Tier-3 GLBs from BOTH `SourceAssets/generated/loc_kit/` AND
`SourceAssets/generated/arch_interior_furniture/`, plus real pierced partition walls,
framed open/ajar doors, mullioned glass / adobe arches, perimeter windows, ceiling
beams/ducts/coves, hanging lanterns, wall dressing, and practical warm/cool room lighting!

Stitches 3 crisp labeled contact sheets under `--out-dir`:
  1. `meridian_interiors_16_sheet.jpg`   (4x4 grid — 16 Port Meridian rooms)
  2. `mos_karran_interiors_8_sheet.jpg`  (4x2 grid — 8 Mos Karran rooms)
  3. `interiors_hero_closeup_sheet.jpg`  (2x2 full-res close-ups of 4 flagship rooms)

Usage (on Machine #1 GPU — ALWAYS wrap with `flock /tmp/blender_gpu.lock`!):
    flock /tmp/blender_gpu.lock /opt/blender/blender --background --python \
      Tools/blender/render_interior_24_showcase.py -- \
      --samples 48 --hero-samples 72 \
      --out-dir SourceAssets/generated/city_interiors_24_showcase
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_TOOLS_DIR = os.path.dirname(_THIS_DIR)
_REPO_ROOT = os.path.dirname(_TOOLS_DIR)
for p in (_REPO_ROOT, _THIS_DIR, _TOOLS_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

if "--dry-run" not in sys.argv:
    try:
        import bpy  # noqa: E402
        import numpy as np  # noqa: E402
        from mathutils import Euler, Vector  # noqa: E402
        from loc_kit import preview_city_interior_matcher as pcim  # noqa: E402
        from loc_kit import preview_outpost_interiors as poi  # noqa: E402
        from loc_kit import render_outpost_integrated_proof as m3  # noqa: E402
    except ImportError:
        bpy = None  # type: ignore
        np = None  # type: ignore
        Euler = Vector = pcim = poi = m3 = None  # type: ignore
else:
    bpy = None  # type: ignore
    np = None  # type: ignore
    Euler = Vector = pcim = poi = m3 = None  # type: ignore

import procedural_weathering as pw  # noqa: E402
import shared_material_spec_loader as smsl  # noqa: E402

try:
    from PIL import Image, ImageDraw, ImageFont  # type: ignore
    HAS_PIL = True
except Exception:
    HAS_PIL = False

REPO_ROOT = Path(_REPO_ROOT)
PLACES_DIR = REPO_ROOT / "Content" / "Places"
INTERIORS_DIR = PLACES_DIR / "CityInteriors"
GEN_DIR = REPO_ROOT / "SourceAssets" / "generated"
LOC_KIT_DIR = GEN_DIR / "loc_kit"
ARCH_FURN_DIR = GEN_DIR / "arch_interior_furniture"
REGISTRY_PATH = GEN_DIR / "modular_master_registry.json"

EDGE_TAG_TO_SIDE: dict[str, str] = {"S": "south", "N": "north", "W": "west", "E": "east"}

HERO_SHOT_IDS = (
    "int_14_meridian_dive_noodle_hall",   # Underworld Noodle Bar
    "int_01_meridian_luxury_lobby",       # Luxury Tower Lobby
    "int_17_kharis_bazaar_cantina",       # Mos Karran Domed Bazaar Cantina
    "int_05_meridian_clinic_reception",   # Medbay Clinic Reception
)

WEATHERING_COMPARISON_KHARIS_IDS = (
    "int_21_kharis_adobe_homestead",      # Poor Kharis Adobe Homestead
    "int_17_kharis_bazaar_cantina",       # Mos Karran Bazaar Cantina
    "int_24_kharis_smuggler_vault",       # Kharis Underworld Warren Vault
)

WEATHERING_COMPARISON_MERIDIAN_IDS = (
    "int_14_meridian_dive_noodle_hall",   # Meridian Underworld Noodle Bar
    "int_15_meridian_chopshop_workshop",  # Meridian Chop-Shop Workshop
    "int_16_meridian_tenement_squat",     # Meridian Working-Poor Tenement
)

WEATHERING_COMPARISON_HERO_IDS = (
    "int_21_kharis_adobe_homestead",
    "int_17_kharis_bazaar_cantina",
    "int_14_meridian_dive_noodle_hall",
    "int_15_meridian_chopshop_workshop",
)


# ===========================================================================
# 1. Theme & Palette Material Resolution
# ===========================================================================
def resolve_pbr_theme(shell: dict[str, Any], shot: dict[str, Any]) -> str:
    slug = shot.get("manifest_slug", "")
    if slug.startswith("mos_karran") or shell.get("planet_theme") == "arid_frontier":
        return "kharis"
    seediness = str(shot.get("seediness_tier", shell.get("seediness_tier", "")))
    wealth = str(shot.get("wealth_tier", shell.get("wealth_tier", "")))
    pal = str(shot.get("material_palette", shell.get("material_palette", "")))
    if seediness == "underworld" or "shanty" in pal or "industrial" in pal or wealth == "working_poor":
        return "underworld"
    if wealth == "luxury" or "limestone" in pal:
        return "luxury"
    return "market"


def build_room_palette_mats(
    pbr_theme: str,
    palette: str,
    is_subterranean: bool,
    *,
    parity_mode: bool = False,
    weathering_profile: dict[str, Any] | None = None,
    ground_z: float = 0.0,
) -> dict[str, Any]:
    """Builds rich, palette-accurate Cycles PBR shaders for walls, ceilings, trim, doors, glass.

    In `--parity-mode`, strictly consumes canonical `Content/Data/material_spec.json` + Poly Haven 2K
    textures via `shared_material_spec_loader.py` (1:1 match with UE 5.8 `SpaceSite.cpp`)!"""
    if parity_mode:
        return smsl.build_room_palette_mats_from_spec(
            pbr_theme,
            palette,
            is_subterranean,
            weathering_profile=weathering_profile,
            ground_z=ground_z,
        )
    if pbr_theme == "kharis":
        if "slum_soot" in palette:
            wall_rgb = (0.48, 0.37, 0.27)
            ceil_rgb = (0.38, 0.29, 0.21)
        elif "rust_salvage" in palette:
            wall_rgb = (0.56, 0.42, 0.30)
            ceil_rgb = (0.44, 0.33, 0.24)
        elif "adobe_poor" in palette:
            wall_rgb = (0.64, 0.50, 0.35)
            ceil_rgb = (0.56, 0.43, 0.29)
        else:
            wall_rgb = (0.72, 0.58, 0.42)
            ceil_rgb = (0.65, 0.51, 0.36)
        if is_subterranean:
            wall_rgb = tuple(c * 0.72 for c in wall_rgb)
            ceil_rgb = tuple(c * 0.68 for c in ceil_rgb)
        return {
            "wall": pcim.make_pbr_mat(f"W_{palette}_{is_subterranean}", wall_rgb, roughness=0.86, tex_kind="adobe", bump_strength=0.22),
            "ceil": pcim.make_pbr_mat(f"C_{palette}_{is_subterranean}", ceil_rgb, roughness=0.88, tex_kind="adobe", bump_strength=0.18),
            "frame": pcim.make_pbr_mat("Fr_KhCedar", (0.32, 0.19, 0.10), roughness=0.72, tex_kind="wood_plank", bump_strength=0.12),
            "door": pcim.make_pbr_mat("Dr_KhCedar", (0.36, 0.22, 0.12), roughness=0.70, tex_kind="wood_plank", bump_strength=0.12),
            "glass": None,
            "glow": pcim.make_pbr_mat("Gl_KhAmber", (1.00, 0.72, 0.28), emission_rgb=(1.00, 0.68, 0.24), emission_strength=7.0),
            "ext_wall": pcim.make_pbr_mat(f"EW_{palette}_{is_subterranean}", tuple(c * 0.92 for c in wall_rgb), roughness=0.88, tex_kind="adobe", bump_strength=0.24),
        }

    if pbr_theme == "luxury":
        return {
            "wall": pcim.make_pbr_mat("W_LuxCream", (0.78, 0.75, 0.69), roughness=0.52, tex_kind="plaster", bump_strength=0.06),
            "ceil": pcim.make_pbr_mat("C_LuxCream", (0.86, 0.84, 0.80), roughness=0.60, tex_kind="plaster", bump_strength=0.04),
            "frame": pcim.make_pbr_mat("Fr_LuxBrass", (0.78, 0.60, 0.28), metallic=0.88, roughness=0.24, tex_kind="metal_brushed"),
            "door": pcim.make_pbr_mat("Dr_LuxWalnut", (0.24, 0.14, 0.08), roughness=0.36, coat=0.16, tex_kind="wood_plank", bump_strength=0.08),
            "glass": pcim.make_glass_mat("Gl_LuxArch", (0.70, 0.90, 0.98), alpha=0.20),
            "glow": pcim.make_pbr_mat("Em_LuxGold", (1.00, 0.86, 0.52), emission_rgb=(1.00, 0.84, 0.48), emission_strength=5.5),
            "ext_wall": pcim.make_pbr_mat("EW_LuxLimestone", (0.74, 0.71, 0.65), roughness=0.54, tex_kind="travertine", bump_strength=0.08),
        }

    if pbr_theme == "underworld":
        if "industrial" in palette:
            wall_rgb = (0.34, 0.35, 0.37)
            ceil_rgb = (0.26, 0.27, 0.29)
            frame_rgb = (0.24, 0.26, 0.29)
        else:
            wall_rgb = (0.32, 0.30, 0.28)
            ceil_rgb = (0.24, 0.24, 0.23)
            frame_rgb = (0.32, 0.21, 0.15)
        if is_subterranean:
            wall_rgb = tuple(c * 0.82 for c in wall_rgb)
        return {
            "wall": pcim.make_pbr_mat(f"W_Und_{palette}_{is_subterranean}", wall_rgb, roughness=0.86, tex_kind="concrete_grime", bump_strength=0.18),
            "ceil": pcim.make_pbr_mat(f"C_Und_{palette}_{is_subterranean}", ceil_rgb, roughness=0.88, tex_kind="concrete_grime", bump_strength=0.16),
            "frame": pcim.make_pbr_mat(f"Fr_Und_{palette}", frame_rgb, metallic=0.72, roughness=0.52, tex_kind="metal_brushed"),
            "door": pcim.make_pbr_mat("Dr_UndSteel", (0.22, 0.24, 0.27), metallic=0.76, roughness=0.50, tex_kind="metal_brushed"),
            "glass": pcim.make_glass_mat("Gl_UndFrosted", (0.58, 0.72, 0.78), alpha=0.35) if not is_subterranean else None,
            "glow": pcim.make_pbr_mat("Em_UndAmber", (1.00, 0.62, 0.24), emission_rgb=(1.00, 0.58, 0.20), emission_strength=6.8),
            "ext_wall": pcim.make_pbr_mat(f"EW_Und_{palette}_{is_subterranean}", tuple(c * 0.90 for c in wall_rgb), roughness=0.88, tex_kind="concrete_grime", bump_strength=0.20),
        }

    # Mid-tier / Market / Civic Clinic
    wall_rgb = (0.74, 0.73, 0.69) if not is_subterranean else (0.50, 0.48, 0.44)
    ceil_rgb = (0.83, 0.82, 0.79) if not is_subterranean else (0.42, 0.40, 0.37)
    return {
        "wall": pcim.make_pbr_mat(f"W_Mkt_{palette}_{is_subterranean}", wall_rgb, roughness=0.64, tex_kind="plaster", bump_strength=0.08),
        "ceil": pcim.make_pbr_mat(f"C_Mkt_{palette}_{is_subterranean}", ceil_rgb, roughness=0.70, tex_kind="plaster", bump_strength=0.05),
        "frame": pcim.make_pbr_mat("Fr_MktSlate", (0.24, 0.28, 0.32), metallic=0.38, roughness=0.38, tex_kind="metal_brushed"),
        "door": pcim.make_pbr_mat("Dr_MktOak", (0.38, 0.24, 0.13), roughness=0.46, tex_kind="wood_plank", bump_strength=0.09),
        "glass": pcim.make_glass_mat("Gl_MktArch", (0.74, 0.88, 0.94), alpha=0.22) if not is_subterranean else None,
        "glow": pcim.make_pbr_mat("Em_MktWarm", (1.00, 0.86, 0.56), emission_rgb=(1.00, 0.84, 0.52), emission_strength=5.5),
        "ext_wall": pcim.make_pbr_mat(f"EW_Mkt_{palette}_{is_subterranean}", tuple(c * 0.94 for c in wall_rgb), roughness=0.68, tex_kind="plaster", bump_strength=0.10),
    }


def make_woven_kilim_mat(name: str, *, dark_variant: bool = False) -> bpy.types.Material:
    """Rich geometric diamond-weave desert kilim carpet (deep madder crimson, warm indigo,
    antique ochre gold & charcoal wool — ZERO horizontal candy-cane stripes!)."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.92
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(45.0))
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    # Rotated 45-deg Voronoi Manhattan creates crisp geometric diamond kilim medallions!
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "F1"
    vor.distance = "MANHATTAN"
    vor.inputs["Scale"].default_value = 1.65
    vor.inputs["Randomness"].default_value = 0.0
    nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"])

    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.interpolation = "CONSTANT"
    scale_c = 0.78 if dark_variant else 1.0
    cr.color_ramp.elements[0].position = 0.0
    cr.color_ramp.elements[0].color = (0.36 * scale_c, 0.10 * scale_c, 0.07 * scale_c, 1.0)  # Deep madder crimson
    e1 = cr.color_ramp.elements.new(0.28)
    e1.color = (0.11 * scale_c, 0.14 * scale_c, 0.22 * scale_c, 1.0)  # Desert indigo
    e2 = cr.color_ramp.elements.new(0.50)
    e2.color = (0.50 * scale_c, 0.34 * scale_c, 0.15 * scale_c, 1.0)  # Antique ochre gold
    e3 = cr.color_ramp.elements.new(0.68)
    e3.color = (0.18 * scale_c, 0.15 * scale_c, 0.13 * scale_c, 1.0)  # Charcoal wool border
    cr.color_ramp.elements[1].position = 0.84
    cr.color_ramp.elements[1].color = (0.44 * scale_c, 0.20 * scale_c, 0.11 * scale_c, 1.0)  # Terracotta rust
    nt.links.new(vor.outputs["Distance"], cr.inputs["Fac"])

    # Fine wool thread weave overlay + bump
    nf = nt.nodes.new("ShaderNodeTexNoise")
    nf.inputs["Scale"].default_value = 65.0
    nf.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], nf.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["Factor"].default_value = 0.22
    nt.links.new(cr.outputs["Color"], mix.inputs["A"])
    mix.inputs["B"].default_value = (0.14, 0.10, 0.08, 1.0)
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.26
    bmp.inputs["Distance"].default_value = 0.012
    nt.links.new(nf.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _extra_struct_mat(
    token: str,
    pbr_theme: str,
    *,
    parity_mode: bool = False,
    kind: str = "",
    weathering_profile: dict[str, Any] | None = None,
    ground_z: float = 0.0,
) -> Any:
    """Extends `_struct_mat_for_token` with extra lived-in material tokens (Pass 1 + Pass 2).

    In `--parity-mode`, resolves every token strictly through `shared_material_spec_loader.py`
    so Cycles uses the exact same `material_spec.json` calibration & textures as UE 5.8!"""
    if parity_mode:
        spec_mi = smsl.resolve_spec_name_for_detail_token(token, pbr_theme=pbr_theme, kind=kind)
        rec = smsl.get_material_recipe(spec_mi)
        apply_w = weathering_profile if rec.kind == "pbr" else None
        return smsl.build_cycles_material(
            spec_mi,
            weathering_profile=apply_w,
            ground_z=ground_z,
        )
    if token == "terracotta_kilim_rug":
        return make_woven_kilim_mat("St_KilimDiamondRug", dark_variant=False)
    if token == "wall_tapestry_kilim":
        return make_woven_kilim_mat("St_KilimTapestry", dark_variant=True)
    extra: dict[str, tuple[str, tuple[float, float, float], float, float, tuple[float, float, float] | None, float, str]] = {
        "fluorescent_5200k_tube":      ("St_Fluor5200", (0.86, 0.95, 1.00), 0.0, 0.20, (0.84, 0.95, 1.00), 7.0, "none"),
        "sodium_highbay_2600k":        ("St_SodHB2600", (1.00, 0.72, 0.34), 0.0, 0.20, (1.00, 0.70, 0.30), 7.5, "none"),
        "hanging_brass_lantern_2400k": ("St_HBLant",    (0.76, 0.54, 0.22), 0.84, 0.30, (1.00, 0.70, 0.26), 7.0, "none"),
        "amber_2600k_task_pool":       ("St_AmbTask",   (1.00, 0.68, 0.28), 0.0, 0.22, (1.00, 0.66, 0.26), 6.5, "none"),
        "walnut_wall_shelf":           ("St_WalShelf",  (0.24, 0.14, 0.08), 0.0, 0.38, None, 0.0, "wood_plank"),
        "oak_wall_shelf":              ("St_OakShelf",  (0.42, 0.27, 0.15), 0.0, 0.48, None, 0.0, "wood_plank"),
        "steel_wall_shelf":            ("St_StlShelf",  (0.26, 0.28, 0.32), 0.74, 0.42, None, 0.0, "metal_brushed"),
        "cedar_wall_shelf":            ("St_CedShelf",  (0.35, 0.21, 0.11), 0.0, 0.68, None, 0.0, "wood_plank"),
        "brass_art_frame":             ("St_ArtBrass",  (0.76, 0.58, 0.26), 0.86, 0.26, None, 0.0, "metal_brushed"),
        "slate_art_frame":             ("St_ArtSlate",  (0.18, 0.20, 0.24), 0.50, 0.38, None, 0.0, "metal_brushed"),
        "art_canvas_teal":             ("St_ArtTeal",   (0.16, 0.34, 0.40), 0.0, 0.72, None, 0.0, "wool_rug"),
        "art_canvas_ochre":            ("St_ArtOchre",  (0.62, 0.38, 0.18), 0.0, 0.76, None, 0.0, "wool_rug"),
        "art_canvas_crimson":          ("St_ArtCrim",   (0.48, 0.16, 0.14), 0.0, 0.76, None, 0.0, "wool_rug"),
        "wall_tapestry_kilim":         ("St_TapKilim",  (0.54, 0.22, 0.12), 0.0, 0.90, None, 0.0, "kilim_rug"),
        "wall_monitor_cyan":           ("St_MonCyan",   (0.20, 0.88, 1.00), 0.0, 0.15, (0.20, 0.88, 1.00), 5.0, "none"),
        "wall_monitor_amber":          ("St_MonAmber",  (1.00, 0.64, 0.20), 0.0, 0.15, (1.00, 0.62, 0.18), 5.5, "none"),
        "wall_neon_sign_magenta":      ("St_NeonMag",   (1.00, 0.22, 0.54), 0.0, 0.15, (1.00, 0.22, 0.54), 7.5, "none"),
        "wall_neon_sign_amber":        ("St_NeonAmb",   (1.00, 0.62, 0.18), 0.0, 0.15, (1.00, 0.62, 0.18), 7.0, "none"),
        "wall_poster_civic":           ("St_PostCiv",   (0.26, 0.40, 0.52), 0.0, 0.62, None, 0.0, "plaster"),
        "wall_poster_grunge":          ("St_PostGrg",   (0.58, 0.32, 0.16), 0.0, 0.78, None, 0.0, "concrete_grime"),
        "wainscot_walnut":             ("St_WainWal",   (0.24, 0.14, 0.08), 0.0, 0.40, None, 0.0, "wood_plank"),
        "wainscot_slate":              ("St_WainSlt",   (0.30, 0.34, 0.38), 0.10, 0.56, None, 0.0, "plaster"),
        "wainscot_steel":              ("St_WainStl",   (0.22, 0.24, 0.27), 0.72, 0.50, None, 0.0, "metal_brushed"),
        "wainscot_adobe_plaster":      ("St_WainAdb",   (0.54, 0.38, 0.24), 0.0, 0.86, None, 0.0, "adobe"),
        "pendant_brass_warm":          ("St_PendBrs",   (1.00, 0.80, 0.42), 0.0, 0.20, (1.00, 0.78, 0.38), 7.2, "none"),
        "pendant_cage_amber":          ("St_PendAmb",   (1.00, 0.64, 0.24), 0.0, 0.20, (1.00, 0.62, 0.22), 7.5, "none"),
        "pendant_clinic_white":        ("St_PendCln",   (0.92, 0.97, 1.00), 0.0, 0.20, (0.90, 0.96, 1.00), 6.2, "none"),
        "conduit_pipe_steel":          ("St_CondPipe",  (0.32, 0.34, 0.37), 0.76, 0.46, None, 0.0, "metal_brushed"),
        "conduit_pipe_copper":         ("St_CondCopp",  (0.58, 0.36, 0.20), 0.82, 0.36, None, 0.0, "metal_brushed"),
        "clutter_ceramic_mug":         ("St_CltMug",    (0.84, 0.80, 0.74), 0.0, 0.24, None, 0.0, "none"),
        "clutter_bottle_amber":        ("St_CltBotA",   (0.56, 0.28, 0.08), 0.08, 0.14, None, 0.0, "none"),
        "clutter_bottle_green":        ("St_CltBotG",   (0.14, 0.38, 0.20), 0.08, 0.14, None, 0.0, "none"),
        "clutter_datapad_screen":      ("St_CltPad",    (0.20, 0.84, 0.96), 0.10, 0.18, (0.20, 0.84, 0.96), 3.6, "none"),
        "clutter_brass_tray":          ("St_CltTray",   (0.74, 0.56, 0.26), 0.86, 0.28, None, 0.0, "metal_brushed"),
        "clutter_spice_bowl":          ("St_CltSpc",    (0.68, 0.30, 0.10), 0.0, 0.78, None, 0.0, "adobe"),
        "clutter_med_kit":             ("St_CltMed",    (0.82, 0.86, 0.88), 0.0, 0.34, None, 0.0, "none"),
        "clutter_toolbox_red":         ("St_CltTool",   (0.58, 0.14, 0.12), 0.42, 0.48, None, 0.0, "metal_brushed"),
    }
    if token in extra:
        nm, rgb, met, rgh, em_rgb, em_str, tk = extra[token]
        return pcim.make_pbr_mat(nm, rgb, metallic=met, roughness=rgh, emission_rgb=em_rgb, emission_strength=em_str, tex_kind=tk)
    return pcim._struct_mat_for_token(token)


# ===========================================================================
# 2. Interval Subtraction for Airtight Perimeter Walls with Real Windows
# ===========================================================================
def _subtract_intervals(
    base: tuple[float, float],
    cuts: list[tuple[float, float]],
    min_len: float = 0.12,
) -> list[tuple[float, float]]:
    segs = [base]
    for c0, c1 in cuts:
        if c1 <= c0:
            continue
        nxt: list[tuple[float, float]] = []
        for s0, s1 in segs:
            if c1 <= s0 + 1e-3 or c0 >= s1 - 1e-3:
                nxt.append((s0, s1))
            else:
                if c0 > s0 + 0.04:
                    nxt.append((s0, c0))
                if c1 < s1 - 0.04:
                    nxt.append((c1, s1))
        segs = nxt
    return [(a, b) for (a, b) in segs if (b - a) >= min_len]


def _add_exterior_wall_segment(
    scene: bpy.types.Scene,
    prefix: str,
    *,
    axis: str,
    fixed_coord: float,
    span_min: float,
    span_max: float,
    z0: float,
    z1: float,
    wall_mat: bpy.types.Material,
    frame_mat: bpy.types.Material,
    glass_mat: bpy.types.Material | None,
    pbr_theme: str,
    allow_windows: bool,
    outward_sign: float,
) -> None:
    """Builds a solid or windowed exterior perimeter wall segment along an outer edge."""
    seg_len = span_max - span_min
    h = z1 - z0
    t = 0.24
    # Offset wall center outward by t/2 so interior floorplan space is 100% preserved!
    fc = fixed_coord + outward_sign * 0.5 * t

    def _put(tag: str, sa: float, sb: float, za: float, zb: float, thick: float, mat: bpy.types.Material) -> None:
        if sb - sa <= 0.03 or zb - za <= 0.03:
            return
        sm, sl = 0.5 * (sa + sb), sb - sa
        zm, zh = 0.5 * (za + zb), zb - za
        if axis == "X":
            pcim.add_box(scene, f"{prefix}_{tag}", (sm, fc, zm), (sl, thick, zh), mat)
        else:
            pcim.add_box(scene, f"{prefix}_{tag}", (fc, sm, zm), (thick, sl, zh), mat)

    if not allow_windows or seg_len < 2.6:
        _put("Solid", span_min, span_max, z0, z1, t, wall_mat)
        # Architectural wainscoting / dado band along solid exterior walls for rich lived-in depth!
        wain_tok = (
            "wainscot_walnut" if pbr_theme == "luxury"
            else ("wainscot_adobe_plaster" if pbr_theme == "kharis"
                  else ("wainscot_steel" if pbr_theme == "underworld" else "wainscot_slate"))
        )
        m_wain = _extra_struct_mat(wain_tok, pbr_theme)
        wain_h = 0.96 if pbr_theme != "kharis" else 0.72
        _put("Wain", span_min + 0.04, span_max - 0.04, z0 + 0.08, z0 + wain_h, t + 0.035, m_wain)
        _put("ChairRail", span_min + 0.04, span_max - 0.04, z0 + wain_h, z0 + wain_h + 0.055, t + 0.06, frame_mat)
        return

    if pbr_theme == "kharis":
        # Thick adobe exterior wall with high recessed desert clerestory slits + cedar lintels (ZERO glass!)
        sill_h = min(1.85, h * 0.54)
        head_h = min(0.55, h * 0.16)
        _put("Sill", span_min, span_max, z0, z0 + sill_h, t, wall_mat)
        _put("Head", span_min, span_max, z1 - head_h, z1, t, wall_mat)
        _put("Lintel", span_min, span_max, z1 - head_h - 0.10, z1 - head_h, t + 0.05, frame_mat)
        n_bays = max(2, int(seg_len // 2.4))
        for bi in range(n_bays + 1):
            px = span_min + (bi / float(n_bays)) * seg_len
            pw = 0.65 if 0 < bi < n_bays else 0.45
            _put(f"Pier_{bi}", max(span_min, px - 0.5 * pw), min(span_max, px + 0.5 * pw), z0 + sill_h, z1 - head_h, t, wall_mat)
            if bi < n_bays:
                # Wooden shutter slats inside the slit opening
                b0 = span_min + (bi / float(n_bays)) * seg_len + 0.34
                b1 = span_min + ((bi + 1) / float(n_bays)) * seg_len - 0.34
                if b1 - b0 > 0.35:
                    for si in range(3):
                        sz = z0 + sill_h + (si + 0.5) * (h - sill_h - head_h) / 3.0
                        _put(f"Slat_{bi}_{si}", b0, b1, sz - 0.03, sz + 0.03, 0.06, frame_mat)
    elif pbr_theme == "underworld":
        # Gritty industrial/tenement high clerestory windows with dark steel mullions
        sill_h = min(1.55, h * 0.42)
        head_h = min(0.45, h * 0.12)
        _put("Sill", span_min, span_max, z0, z0 + sill_h, t, wall_mat)
        _put("Head", span_min, span_max, z1 - head_h, z1, t, wall_mat)
        if glass_mat is not None:
            _put("Glass", span_min, span_max, z0 + sill_h, z1 - head_h, 0.04, glass_mat)
        n_bays = max(2, int(seg_len // 2.2))
        for bi in range(n_bays + 1):
            mx = span_min + (bi / float(n_bays)) * seg_len
            _put(f"Mull_{bi}", max(span_min, mx - 0.08), min(span_max, mx + 0.08), z0 + sill_h, z1 - head_h, t + 0.04, frame_mat)
        _put("SillTrim", span_min, span_max, z0 + sill_h - 0.05, z0 + sill_h + 0.04, t + 0.08, frame_mat)
    else:
        # Luxury / Market architectural windows with tall glazing + mullions + sill trim
        sill_h = 0.72 if pbr_theme == "luxury" else 0.92
        head_h = 0.42
        _put("Sill", span_min, span_max, z0, z0 + sill_h, t, wall_mat)
        _put("Head", span_min, span_max, z1 - head_h, z1, t, wall_mat)
        _put("SillCap", span_min, span_max, z0 + sill_h - 0.04, z0 + sill_h + 0.04, t + 0.07, frame_mat)
        _put("HeadCap", span_min, span_max, z1 - head_h - 0.04, z1 - head_h + 0.04, t + 0.06, frame_mat)
        if glass_mat is not None:
            _put("Glass", span_min, span_max, z0 + sill_h, z1 - head_h, 0.04, glass_mat)
        n_bays = max(2, int(seg_len // 2.0))
        for bi in range(n_bays + 1):
            mx = span_min + (bi / float(n_bays)) * seg_len
            mw = 0.16 if (bi == 0 or bi == n_bays) else 0.10
            _put(f"Mull_{bi}", max(span_min, mx - 0.5 * mw), min(span_max, mx + 0.5 * mw), z0 + sill_h, z1 - head_h, t + 0.04, frame_mat)


def _add_envelope_exterior_wall_segment(
    scene: Any,
    prefix: str,
    *,
    axis: str,
    side: str,
    fixed_coord: float,
    span_min: float,
    span_max: float,
    z0: float,
    z1: float,
    wall_mat: Any,
    frame_mat: Any,
    glass_mat: Any | None,
    wainscot_mat: Any | None,
    pbr_theme: str,
    window_bays: list[dict[str, Any]],
    door_anchors: list[dict[str, Any]],
    outward_sign: float,
) -> int:
    """Builds a `--parity-mode` exterior perimeter wall segment strictly aligned to `shell['envelope']`:
      - Cuts exact openings for `exterior_window_bays[]` (`center_local_m`, `width_m`, `sill_z_m`, `head_z_m`)
        so aligned windows genuinely look out onto the real city street & neighboring buildings!
      - Cuts exact ground-level openings for `street_door_anchors[]`.
      - Zero windows on `party_wall_sides` (solid airtight wall + canonical wainscoting)."""
    t = 0.24
    fc = fixed_coord + outward_sign * 0.5 * t

    def _put(tag: str, sa: float, sb: float, za: float, zb: float, thick: float, mat: Any) -> None:
        if mat is None or sb - sa <= 0.03 or zb - za <= 0.03:
            return
        sm, sl = 0.5 * (sa + sb), sb - sa
        zm, zh = 0.5 * (za + zb), zb - za
        if axis == "X":
            pcim.add_box(scene, f"{prefix}_{tag}", (sm, fc, zm), (sl, thick, zh), mat)
        else:
            pcim.add_box(scene, f"{prefix}_{tag}", (fc, sm, zm), (thick, sl, zh), mat)

    # Collect openings lying within [span_min, span_max] along this wall edge
    openings: list[tuple[float, float, float, float, str]] = []
    for bay in window_bays:
        cl = bay.get("center_local_m") or [0.0, 0.0, 0.0]
        c_along = float(cl[0]) if axis == "X" else float(cl[1])
        hw = 0.5 * float(bay.get("width_m", 1.8))
        o0 = max(span_min + 0.12, c_along - hw)
        o1 = min(span_max - 0.12, c_along + hw)
        sill = max(z0 + 0.15, float(bay.get("sill_z_m", z0 + 1.0)))
        head = min(z1 - 0.15, float(bay.get("head_z_m", z1 - 0.45)))
        if o1 - o0 >= 0.45 and head - sill >= 0.45:
            openings.append((o0, o1, sill, head, "window"))

    for da in door_anchors:
        lp = da.get("local_pos") or [0.0, 0.0, 0.0]
        c_along = float(lp[0]) if axis == "X" else float(lp[1])
        hw = 0.5 * float(da.get("width_m", 2.2))
        o0 = max(span_min + 0.12, c_along - hw)
        o1 = min(span_max - 0.12, c_along + hw)
        dh = min(z1 - 0.18, z0 + float(da.get("height_m", 2.4)))
        if o1 - o0 >= 0.65 and dh - z0 >= 1.8:
            openings.append((o0, o1, z0, dh, "door"))

    if not openings:
        _put("Solid", span_min, span_max, z0, z1, t, wall_mat)
        if wainscot_mat is not None:
            wain_h = 0.96 if pbr_theme != "kharis" else 0.72
            _put("Wain", span_min + 0.04, span_max - 0.04, z0 + 0.08, z0 + wain_h, t + 0.035, wainscot_mat)
            _put("ChairRail", span_min + 0.04, span_max - 0.04, z0 + wain_h, z0 + wain_h + 0.055, t + 0.06, frame_mat)
        return 0

    # Subtract horizontal opening spans to build full-height wall piers between openings
    cuts = [(o0, o1) for (o0, o1, _za, _zb, _k) in openings]
    piers = _subtract_intervals((span_min, span_max), cuts, min_len=0.08)
    for pi, (pa, pb) in enumerate(piers):
        _put(f"Pier_{pi}", pa, pb, z0, z1, t, wall_mat)

    cut_windows = 0
    for oi, (o0, o1, oa_z, ob_z, o_kind) in enumerate(openings):
        if oa_z > z0 + 0.05:
            _put(f"Sill_{oi}", o0, o1, z0, oa_z, t, wall_mat)
            _put(f"SillCap_{oi}", o0, o1, oa_z - 0.04, oa_z + 0.04, t + 0.07, frame_mat)
        if ob_z < z1 - 0.05:
            _put(f"Head_{oi}", o0, o1, ob_z, z1, t, wall_mat)
            _put(f"HeadCap_{oi}", o0, o1, ob_z - 0.04, ob_z + 0.04, t + 0.07, frame_mat)
        # Side jambs framing the real transparent opening onto the exterior city block
        _put(f"JambL_{oi}", o0, o0 + 0.07, oa_z, ob_z, t + 0.05, frame_mat)
        _put(f"JambR_{oi}", o1 - 0.07, o1, oa_z, ob_z, t + 0.05, frame_mat)
        if o_kind == "window":
            cut_windows += 1
            if pbr_theme == "kharis":
                # Open wooden desert shutter slats (ZERO glass, clear sightlines out to Mos Karran!)
                mid_h = ob_z - oa_z
                for si in range(2):
                    sz = oa_z + (si + 0.5) * mid_h / 2.0
                    _put(f"Slat_{oi}_{si}", o0 + 0.08, o1 - 0.08, sz - 0.025, sz + 0.025, 0.05, frame_mat)
            elif glass_mat is not None:
                _put(f"Glass_{oi}", o0 + 0.06, o1 - 0.06, oa_z + 0.04, ob_z - 0.04, 0.03, glass_mat)
        elif o_kind == "door":
            # Place sculpted AAA Tier-3 sliding door GLB cleanly in the street doorway opening (zero flat boxes!)
            place_tier3_sliding_door_glb(
                scene,
                prefix=f"{prefix}_Door_{oi}",
                axis=axis,
                fixed_coord=fc,
                center_along=0.5 * (o0 + o1),
                z0=oa_z,
                width_m=max(0.85, o1 - o0),
                height_m=max(1.90, ob_z - oa_z),
                pbr_theme=pbr_theme,
            )
    return cut_windows


# ===========================================================================
# 2b. Canonical Envelope Parser & Real Exterior City Block Context Loader
# ===========================================================================
def parse_shell_envelope_for_floor(shell: dict[str, Any], floor_idx: int) -> dict[str, Any]:
    """Extracts the canonical `spacegame_building_envelope_v1` contract for `floor_idx`."""
    env = shell.get("envelope") or {}
    open_sides = {str(s).lower() for s in env.get("open_facade_sides", [])}
    party_sides = {str(s).lower() for s in env.get("party_wall_sides", [])}
    slab_t = float(env.get("slab_thickness_m", 0.20))

    win_by_side: dict[str, list[dict[str, Any]]] = {"south": [], "north": [], "west": [], "east": []}
    for bay in env.get("exterior_window_bays", []):
        if int(bay.get("floor_idx", -999)) != floor_idx:
            continue
        side = str(bay.get("wall_side", "")).lower()
        if side in party_sides:
            continue  # Hard invariant: ZERO windows on party walls!
        if side in win_by_side:
            win_by_side[side].append(bay)

    door_by_side: dict[str, list[dict[str, Any]]] = {"south": [], "north": [], "west": [], "east": []}
    if floor_idx == 0:
        for da in env.get("street_door_anchors", []):
            side = str(da.get("wall_side", "")).lower()
            if side in door_by_side:
                door_by_side[side].append(da)

    return {
        "has_envelope": bool(env),
        "schema": str(env.get("schema", "")),
        "slab_thickness_m": slab_t,
        "roof_z_m": float(env.get("roof_z_m", 0.0)),
        "max_interior_ceiling_z_m": float(env.get("max_interior_ceiling_z_m", 0.0)),
        "footprint_xy_m": list(env.get("footprint_xy_m", [])),
        "open_facade_sides": sorted(open_sides),
        "party_wall_sides": sorted(party_sides),
        "window_bays_by_side": win_by_side,
        "window_bay_count": sum(len(v) for v in win_by_side.values()),
        "door_anchors_by_side": door_by_side,
        "door_anchor_count": sum(len(v) for v in door_by_side.values()),
    }


def resolve_companion_city_json(manifest_slug: str) -> Path | None:
    """Resolves the real city site JSON (`meridian_v2.json` / `mos_karran_v2.json`) for an interior manifest."""
    slug = (manifest_slug or "").lower()
    if slug.startswith("meridian"):
        p = PLACES_DIR / "meridian_v2.json"
        return p if p.is_file() else None
    if slug.startswith("mos_karran"):
        p = PLACES_DIR / "mos_karran_v2.json"
        return p if p.is_file() else None
    prefix = slug.split("_v", 1)[0]
    p = PLACES_DIR / f"{prefix}_v2.json"
    return p if p.is_file() else None


def collect_exterior_city_context_instances(
    shell: dict[str, Any],
    site_doc: dict[str, Any],
    *,
    bubble_radius_m: float = 48.0,
) -> list[dict[str, Any]]:
    """Pure-Python transform of surrounding exterior city block instances into `shell`'s local frame.

    Keeps neighboring buildings, streets, sidewalks, lanterns, stalls, and non-blocking exterior
    elements within `bubble_radius_m` while excluding the building's own solid monolithic parent
    box so aligned `exterior_window_bays[]` genuinely look out onto the real city street!"""
    origin = shell.get("origin")
    if not origin or len(origin) < 3:
        return []
    ox, oy, oz = float(origin[0]), float(origin[1]), float(origin[2])
    bldg_yaw = float(shell.get("yaw_deg", 0.0))
    parent_pid = str(shell.get("parent_part_id", ""))
    env = shell.get("envelope") or {}
    fp = env.get("footprint_xy_m")

    rad = math.radians(-bldg_yaw)
    c_neg, s_neg = math.cos(rad), math.sin(rad)
    r2 = float(bubble_radius_m) * float(bubble_radius_m)

    bp = site_doc.get("block_part_ids", [])
    pal_names = site_doc.get("palette_names", [])
    out: list[dict[str, Any]] = []

    for row in site_doc.get("instances", []):
        wx, wy, wz = float(row[2]), float(row[3]), float(row[4])
        dx, dy = wx - ox, wy - oy
        if dx * dx + dy * dy > r2:
            continue
        pid = str(bp[int(row[0])])
        # Transform into building-local space
        lx = dx * c_neg - dy * s_neg
        ly = dx * s_neg + dy * c_neg
        lz = wz - oz

        # Skip ONLY this building's own monolithic opaque exterior shell centered at origin so
        # it does not occlude the interior room's freshly cut window/door apertures!
        if pid == parent_pid and (lx * lx + ly * ly) < 9.0:
            continue
        # Also skip solid exterior wall/roof blocks sitting strictly INSIDE our own building footprint
        if fp and len(fp) == 4 and (fp[0] + 0.5) < lx < (fp[2] - 0.5) and (fp[1] + 0.5) < ly < (fp[3] - 0.5):
            pl = pid.lower()
            if not any(t in pl for t in ("street", "road", "plaza", "sidewalk", "curb", "tile", "awning", "canopy", "lantern", "lamp", "sign", "window")):
                continue

        pidx = int(row[1]) if len(row) >= 2 else -1
        pal_name = str(pal_names[pidx]) if (0 <= pidx < len(pal_names)) else ""
        yaw = float(row[5]) - bldg_yaw
        pitch = float(row[6]) if len(row) >= 7 else 0.0
        roll = float(row[7]) if len(row) >= 8 else 0.0
        scale = float(row[8]) if len(row) >= 9 else 1.0
        out.append({
            "part_id": pid,
            "palette_name": pal_name,
            "local_pos": (lx, ly, lz),
            "local_rot_deg": (roll, pitch, yaw),
            "scale": scale,
        })
    return out


def _build_exterior_glb_index() -> dict[str, Path]:
    idx: dict[str, Path] = {}
    if REGISTRY_PATH.is_file():
        reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        for kit in reg.get("modular_kits", []):
            for p in kit.get("parts", []):
                glb = REPO_ROOT / p["visual_glb"]
                if glb.is_file():
                    idx[p["id"]] = glb
    for g in GEN_DIR.rglob("*.glb"):
        idx.setdefault(g.stem, g)
    return idx


def load_exterior_city_context_for_shell(
    scene: Any,
    shell: dict[str, Any],
    manifest_slug: str,
    *,
    glb_index: dict[str, Path],
    site_cache: dict[str, dict[str, Any]],
    weathering_profile: dict[str, Any],
    pbr_theme: str,
    bubble_radius_m: float = 48.0,
) -> int:
    """Spawns the real exterior city block & surrounding street geometry outside the building's
    windows in Blender Cycles `--parity-mode` using canonical `material_spec.json` materials."""
    if bpy is None:
        return 0
    from mathutils import Matrix

    city_path = resolve_companion_city_json(manifest_slug)
    if city_path is None:
        return 0
    c_key = str(city_path)
    if c_key not in site_cache:
        site_cache[c_key] = json.loads(city_path.read_text(encoding="utf-8"))

    ext_rows = collect_exterior_city_context_instances(
        shell, site_cache[c_key], bubble_radius_m=bubble_radius_m,
    )
    if not ext_rows:
        return 0

    mood = "desert_golden" if pbr_theme == "kharis" else "meridian_dusk"
    raw_parts: dict[str, list[tuple[Any, Any]]] = {}
    for pid in sorted({r["part_id"] for r in ext_rows}):
        glb = glb_index.get(pid)
        if glb is None or not glb.is_file():
            continue
        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=str(glb))
        except Exception:
            continue
        bpy.context.view_layer.update()
        added = [o for o in bpy.data.objects if o not in before]
        parts = [(o.data, o.matrix_world.copy()) for o in added if o.type == "MESH" and o.data is not None]
        for o in added:
            bpy.data.objects.remove(o, do_unlink=True)
        raw_parts[pid] = parts

    # Assign canonical material_spec.json materials to any mats=0 exterior shell meshes
    templates: dict[tuple[str, str], list[tuple[Any, Any]]] = {}
    by_pid_pals: dict[str, list[str]] = {}
    for r in ext_rows:
        by_pid_pals.setdefault(r["part_id"], [])
        if r["palette_name"] not in by_pid_pals[r["part_id"]]:
            by_pid_pals[r["part_id"]].append(r["palette_name"])

    for pid, pals in by_pid_pals.items():
        base_parts = raw_parts.get(pid)
        if not base_parts:
            continue
        for pi_idx, pal_name in enumerate(pals):
            pal_parts = base_parts if pi_idx == 0 else [(md.copy(), lm.copy()) for md, lm in base_parts]
            fallback = None
            for md, _lm in pal_parts:
                if len(md.materials) == 0 or (len(md.materials) == 1 and (md.materials[0] is None or md.materials[0].name.startswith(("Material", "glTF_not_exported")))):
                    if fallback is None:
                        fallback = smsl.build_cycles_material_for_street_part(
                            pid, pal_name, mood, weathering_profile=weathering_profile, ground_z=0.0,
                        )
                    md.materials.clear()
                    md.materials.append(fallback)
            templates[(pid, pal_name)] = pal_parts

    spawned = 0
    for idx, r in enumerate(ext_rows):
        parts = templates.get((r["part_id"], r["palette_name"]))
        if not parts:
            continue
        lx, ly, lz = r["local_pos"]
        rx, ry, rz = r["local_rot_deg"]
        m_w = (
            Matrix.Translation((lx, ly, lz))
            @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix().to_4x4()
            @ Matrix.Scale(float(r["scale"]), 4)
        )
        for pi, (md, lm) in enumerate(parts):
            obj = bpy.data.objects.new(f"ExtCity_{r['part_id']}_{idx}_{pi}", md)
            obj.matrix_world = m_w @ lm
            scene.collection.objects.link(obj)
        spawned += 1
    return spawned


# ===========================================================================
# 3. Sculpted Structural & Lived-In Detail Builders
# ===========================================================================
def add_cylinder_pipe(
    scene: bpy.types.Scene,
    name: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat: bpy.types.Material,
    yaw_deg: float = 0.0,
) -> bpy.types.Object:
    """Adds a smooth cylindrical ceiling conduit/pipe aligned along the longer horizontal axis."""
    sx, sy, sz = float(size[0]), float(size[1]), float(size[2])
    length = max(sx, sy)
    radius = max(0.03, 0.5 * min(min(sx, sy), sz))
    segs = 12
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    hl = 0.5 * length
    along_x = sx >= sy
    for end_s in (-hl, +hl):
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            if along_x:
                verts.append((end_s, radius * math.cos(a), radius * math.sin(a)))
            else:
                verts.append((radius * math.cos(a), end_s, radius * math.sin(a)))
    for i in range(segs):
        ni = (i + 1) % segs
        faces.append((i, ni, segs + ni, segs + i))
    faces.append(tuple(range(segs - 1, -1, -1)))
    faces.append(tuple(range(segs, 2 * segs)))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    obj.data.materials.append(mat)
    scene.collection.objects.link(obj)
    return obj


def add_pendant_lamp(
    scene: Any,
    name: str,
    center: tuple[float, float, float],
    ceil_z: float,
    pbr_theme: str,
    mat_token: str,
    *,
    parity_mode: bool = False,
) -> None:
    """Sculpted hanging pendant lamp.

    In `--parity-mode`, loads the EXACT exported UE Nanite luminaire GLB
    (`arch_hanging_lantern_kharis.glb` or `arch_pendant_dome_industrial.glb`) when present
    so Blender and UE 5.8 render identical sculpted geometry!"""
    bx, by, bz = center
    is_kharis_lantern = pbr_theme == "kharis" or "lantern" in mat_token
    if parity_mode:
        lum_name = "arch_hanging_lantern_kharis.glb" if is_kharis_lantern else "arch_pendant_dome_industrial.glb"
        lum_glb = ARCH_FURN_DIR / lum_name
        if lum_glb.is_file():
            root, _ms = pcim.safe_import_glb(
                scene, str(lum_glb), name, loc=(bx, by, bz), yaw_deg=0.0, scale=1.0,
                ground_to_z=None, pbr_theme=None,
            )
            if root is not None:
                return
    if is_kharis_lantern:
        chain_len = max(0.18, ceil_z - bz - 0.42)
        pcim.add_sculpted_lantern(scene, name, (bx, by, bz), scale=0.95, hanging=True, chain_len=chain_len)
        return
    m_rod = (
        smsl.build_cycles_material("MI_PBR_CopperBrass" if pbr_theme == "luxury" else "MI_PBR_ForgedGunmetal")
        if parity_mode
        else pcim.make_pbr_mat(
            "Pend_BrassRod" if pbr_theme == "luxury" else "Pend_DarkSteel",
            (0.76, 0.58, 0.28) if pbr_theme == "luxury" else (0.20, 0.22, 0.25),
            metallic=0.86, roughness=0.30,
        )
    )
    m_shade = (
        smsl.build_cycles_material("MI_PBR_DarkSlateMetal" if pbr_theme != "luxury" else "MI_PBR_AnodizedBronze")
        if parity_mode
        else pcim.make_pbr_mat(
            f"Pend_Shade_{pbr_theme}",
            (0.16, 0.26, 0.24) if pbr_theme == "luxury" else ((0.22, 0.24, 0.26) if pbr_theme == "underworld" else (0.34, 0.36, 0.38)),
            metallic=0.65, roughness=0.38,
        )
    )
    m_bulb = _extra_struct_mat(mat_token, pbr_theme, parity_mode=parity_mode, kind="hanging_pendant")
    rod_h = max(0.14, ceil_z - bz - 0.24)
    pcim.add_box(scene, f"{name}_Rod", (bx, by, bz + 0.22 + 0.5 * rod_h), (0.024, 0.024, rod_h), m_rod)
    pcim.add_lathe_mesh(
        scene, f"{name}_Shade", (bx, by, bz + 0.04),
        [(0.24, 0.0), (0.21, 0.08), (0.12, 0.18), (0.04, 0.22)],
        m_shade, segs=16,
    )
    pcim.add_lathe_mesh(
        scene, f"{name}_Bulb", (bx, by, bz - 0.02),
        [(0.045, 0.0), (0.075, 0.05), (0.055, 0.11)],
        m_bulb, segs=12,
    )


def add_wall_shelf_with_clutter(
    scene: Any,
    name: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    yaw_deg: float,
    mat_token: str,
    pbr_theme: str,
    *,
    parity_mode: bool = False,
) -> None:
    """Floating wall shelf with brackets + varied books, jars, bottles, or canisters sitting cleanly on top."""
    cx, cy, cz = center
    sx, sy, sz = float(size[0]), float(size[1]), float(size[2])
    m_shelf = _extra_struct_mat(mat_token, pbr_theme, parity_mode=parity_mode, kind="wall_shelf")
    m_brkt = (
        smsl.build_cycles_material("MI_PBR_ForgedGunmetal")
        if parity_mode
        else pcim.make_pbr_mat("ShBrkt_Stl", (0.22, 0.24, 0.27), metallic=0.80, roughness=0.38)
    )
    pcim.add_box(scene, f"{name}_Board", (cx, cy, cz), (sx, sy, max(0.04, sz)), m_shelf, rot_deg=(0.0, 0.0, yaw_deg))

    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    along_x = sx >= sy
    span = max(sx, sy)
    depth = min(sx, sy)

    def _loc(u: float, v: float, dz: float) -> tuple[float, float, float]:
        lx, ly = (u, v) if along_x else (v, u)
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, cz + dz)

    # Twin brackets beneath shelf
    for bi, uo in enumerate((-0.36 * span, +0.36 * span)):
        pcim.add_box(
            scene, f"{name}_Brkt{bi}", _loc(uo, 0.0, -0.09),
            (0.04, depth * 0.85, 0.14) if along_x else (depth * 0.85, 0.04, 0.14),
            m_brkt, rot_deg=(0.0, 0.0, yaw_deg),
        )

    # Small lived-in objects perched on top of shelf (books / canisters / bottles / spice jars)
    palette_mats = [
        _extra_struct_mat("clutter_bottle_amber", pbr_theme, parity_mode=parity_mode),
        _extra_struct_mat("clutter_ceramic_mug", pbr_theme, parity_mode=parity_mode),
        _extra_struct_mat("clutter_bottle_green", pbr_theme, parity_mode=parity_mode),
        _extra_struct_mat("clutter_spice_bowl" if pbr_theme == "kharis" else "clutter_med_kit", pbr_theme, parity_mode=parity_mode),
        _extra_struct_mat("clutter_brass_tray", pbr_theme, parity_mode=parity_mode),
    ]
    n_items = max(3, min(7, int(span / 0.24)))
    h_seed = sum(ord(ch) for ch in name)
    for ii in range(n_items):
        frac = (ii + 0.5) / float(n_items) - 0.5
        u = frac * (span - 0.18)
        v = ((h_seed + ii * 7) % 5 - 2) * 0.015
        ih = 0.14 + ((h_seed + ii * 13) % 4) * 0.045
        iw = 0.08 + ((h_seed + ii * 5) % 3) * 0.035
        im = palette_mats[(h_seed + ii) % len(palette_mats)]
        if (h_seed + ii) % 2 == 0:
            # Cylindrical bottle/jar/mug
            p_pos = _loc(u, v, 0.5 * max(0.04, sz))
            r = 0.45 * iw
            pcim.add_lathe_mesh(
                scene, f"{name}_Jar{ii}", p_pos,
                [(r, 0.0), (r * 1.05, ih * 0.55), (r * 0.52, ih * 0.78), (r * 0.56, ih)],
                im, segs=10,
            )
        else:
            # Tilted book/box/datapad cluster
            pcim.add_box(
                scene, f"{name}_Box{ii}", _loc(u, v, 0.5 * max(0.04, sz) + 0.5 * ih),
                (iw, min(depth * 0.72, 0.16), ih) if along_x else (min(depth * 0.72, 0.16), iw, ih),
                im, rot_deg=(0.0, 0.0, yaw_deg),
            )


def add_framed_wall_art_or_monitor(
    scene: Any,
    name: str,
    kind: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    yaw_deg: float,
    mat_token: str,
    pbr_theme: str,
    *,
    parity_mode: bool = False,
) -> None:
    """Adds a recessed framed painting, tapestry, poster, or backlit wall screen/sign."""
    sx, sy, sz = float(size[0]), float(size[1]), float(size[2])
    m_inner = _extra_struct_mat(mat_token, pbr_theme, parity_mode=parity_mode, kind=kind)
    if kind == "wall_tapestry":
        m_rod = (
            smsl.build_cycles_material("MI_PBR_DesertCedar")
            if parity_mode
            else pcim.make_pbr_mat("Tap_CedarRod", (0.34, 0.20, 0.11), roughness=0.68)
        )
        pcim.add_box(scene, f"{name}_Cloth", center, (sx, sy, sz), m_inner, rot_deg=(0.0, 0.0, yaw_deg))
        pcim.add_box(
            scene, f"{name}_Rod", (center[0], center[1], center[2] + 0.5 * sz + 0.03),
            (sx + 0.14 if sx >= sy else sx + 0.04, sy + 0.14 if sy > sx else sy + 0.04, 0.05),
            m_rod, rot_deg=(0.0, 0.0, yaw_deg),
        )
        return
    m_frame = _extra_struct_mat("brass_art_frame" if pbr_theme == "luxury" else "slate_art_frame", pbr_theme, parity_mode=parity_mode)
    pcim.add_box(scene, f"{name}_Frame", center, (sx, sy, sz), m_frame, rot_deg=(0.0, 0.0, yaw_deg))
    # Inset artwork / glowing screen protruding slightly past frame face
    isx = max(0.08, sx - 0.10) if sx >= sy else sx + 0.018
    isy = max(0.08, sy - 0.10) if sy > sx else sy + 0.018
    isz = max(0.08, sz - 0.10)
    pcim.add_box(scene, f"{name}_Face", center, (isx, isy, isz), m_inner, rot_deg=(0.0, 0.0, yaw_deg))


def add_tabletop_clutter_cluster(
    scene: Any,
    name: str,
    center: tuple[float, float, float],
    pbr_theme: str,
    mat_token: str,
    *,
    parity_mode: bool = False,
) -> None:
    """Small lived-in tabletop ensemble (tray + bottles/mugs + datapad/lamp) placed on counters & desks."""
    cx, cy, cz = center
    m_tray = _extra_struct_mat("clutter_brass_tray" if pbr_theme in ("luxury", "kharis") else "steel_wall_shelf", pbr_theme, parity_mode=parity_mode)
    m_mug = _extra_struct_mat("clutter_ceramic_mug", pbr_theme, parity_mode=parity_mode)
    m_bot = _extra_struct_mat("clutter_bottle_amber" if pbr_theme != "underworld" else "clutter_bottle_green", pbr_theme, parity_mode=parity_mode)
    m_pad = _extra_struct_mat(mat_token if mat_token else "clutter_datapad_screen", pbr_theme, parity_mode=parity_mode)
    # Tray
    pcim.add_box(scene, f"{name}_Tray", (cx, cy, cz + 0.012), (0.36, 0.24, 0.022), m_tray)
    # Mug + Bottle
    pcim.add_lathe_mesh(
        scene, f"{name}_Mug", (cx - 0.09, cy - 0.04, cz + 0.024),
        [(0.038, 0.0), (0.042, 0.085), (0.036, 0.095)],
        m_mug, segs=10,
    )
    pcim.add_lathe_mesh(
        scene, f"{name}_Bot", (cx + 0.08, cy + 0.03, cz + 0.024),
        [(0.038, 0.0), (0.042, 0.13), (0.018, 0.19), (0.020, 0.23)],
        m_bot, segs=10,
    )
    # Datapad or spice bowl
    if pbr_theme == "kharis":
        pcim.add_lathe_mesh(
            scene, f"{name}_Bowl", (cx - 0.02, cy + 0.05, cz + 0.024),
            [(0.045, 0.0), (0.078, 0.055), (0.072, 0.072)],
            _extra_struct_mat("clutter_spice_bowl", pbr_theme, parity_mode=parity_mode), segs=12,
        )
    else:
        pcim.add_box(scene, f"{name}_Pad", (cx - 0.02, cy + 0.06, cz + 0.032), (0.18, 0.12, 0.015), m_pad, rot_deg=(0.0, 0.0, 18.0))


# ===========================================================================
# 4. Real Tier-3 GLB Prop Importer (loc_kit + arch_interior_furniture)
# ===========================================================================
def import_prop_tier3_glb(
    scene: Any,
    prop: dict[str, Any],
    *,
    prefix: str,
    slab_top: float,
    pbr_theme: str,
    parity_mode: bool = False,
) -> bool:
    """Loads the REAL Tier-3 GLB for every prop — both `loc_kit/<glb_rel>` AND
    `arch_interior_furniture/<part_id>.glb`! Falls back to arch builder only if missing."""
    pid = str(prop.get("part_id", ""))
    px, py, _pz = float(prop["local_pos"][0]), float(prop["local_pos"][1]), float(prop["local_pos"][2])
    yaw = float(prop.get("local_yaw_deg", 0.0))
    scale = float(prop.get("scale", 1.0))
    glb_rel = str(prop.get("glb_rel", ""))

    # 1. Try `SourceAssets/generated/loc_kit/<glb_rel>`
    if glb_rel:
        full_loc = LOC_KIT_DIR / glb_rel
        if full_loc.is_file():
            root, _ms = pcim.safe_import_glb(
                scene, glb_rel, f"{prefix}_{prop['prop_id']}",
                loc=(px, py, slab_top), yaw_deg=yaw, scale=scale,
                ground_to_z=slab_top, pbr_theme=(None if parity_mode else pbr_theme),
            )
            if root is not None:
                return True

    # 2. Try REAL Tier-3 `SourceAssets/generated/arch_interior_furniture/<part_id>.glb`!
    arch_glb = ARCH_FURN_DIR / f"{pid}.glb"
    if arch_glb.is_file():
        root, meshes = pcim.safe_import_glb(
            scene, str(arch_glb), f"{prefix}_{prop['prop_id']}",
            loc=(px, py, slab_top), yaw_deg=yaw, scale=scale,
            ground_to_z=slab_top, pbr_theme=None,  # Keep native 10-13 embedded Tier-3 PBR materials!
        )
        if root is not None:
            if parity_mode:
                # Zero Blender-only ad-hoc material slot overrides — strict material_spec.json parity!
                return True
            # Ground overly bright salmon/peach wood slots on Kharis & Underworld + glowing cistern water!
            for o in meshes:
                if o.type != "MESH" or not o.data:
                    continue
                for sl in o.material_slots:
                    if not sl.material:
                        continue
                    mn = sl.material.name.lower()
                    if pid == "arch_kharis_water_basin" and any(k in mn for k in ("water", "blue", "emi", "glass", "cyan")):
                        sl.material = pcim.make_pbr_mat(
                            "Kh_WaterGlow", (0.08, 0.62, 0.72),
                            roughness=0.06, coat=0.60,
                            emission_rgb=(0.12, 0.76, 0.86), emission_strength=2.6,
                        )
                    elif pbr_theme == "kharis" and any(k in mn for k in ("accent_paint", "interior_wall", "wood", "timber", "walnut", "oak")):
                        # Rich dark hand-hewn desert cedar (eliminates bright peach/salmon wardrobe tint!)
                        if pid in ("arch_wardrobe_closet", "arch_bookshelf_tall", "arch_kharis_spice_rack", "arch_bed_double", "arch_nightstand_lamp"):
                            sl.material = pcim.make_pbr_mat(
                                f"Kh_DarkCedar_{pid}", (0.28, 0.16, 0.08),
                                roughness=0.66, tex_kind="wood_plank", bump_strength=0.12,
                            )
                    elif pbr_theme == "luxury" and any(k in mn for k in ("accent_paint",)):
                        if pid in ("arch_bookshelf_tall", "arch_wardrobe_closet", "arch_credenza_low"):
                            sl.material = pcim.make_pbr_mat(
                                f"Lux_RichWalnut_{pid}", (0.22, 0.13, 0.07),
                                roughness=0.38, coat=0.16, tex_kind="wood_plank", bump_strength=0.08,
                            )
            return True

    # 3. Last-resort fallback
    pcim.build_arch_furniture_piece(scene, {**prop, "local_pos": [px, py, slab_top]}, theme=pbr_theme)
    return False


# Standard Tier-3 interior sliding door footprint (`export_tier3_interior_doors.py`)
TIER3_DOOR_REF_WIDTH_M = 1.60
TIER3_DOOR_REF_HEIGHT_M = 2.40
TIER3_DOOR_GLB_BY_CULTURE: dict[str, str] = {
    "meridian": "arch_door_meridian_scifi_sliding.glb",
    "kharis": "arch_door_kharis_cantina_sliding.glb",
}


def resolve_tier3_sliding_door_glb(pbr_theme: str) -> tuple[str, Path]:
    """Selects the sculpted AAA Tier-3 sliding door GLB matching the interior's culture theme."""
    culture_key = "kharis" if str(pbr_theme).strip().lower() == "kharis" else "meridian"
    glb_name = TIER3_DOOR_GLB_BY_CULTURE[culture_key]
    part_id = glb_name[:-4]
    return part_id, ARCH_FURN_DIR / glb_name


def place_tier3_sliding_door_glb(
    scene: Any,
    *,
    prefix: str,
    axis: str,
    fixed_coord: float,
    center_along: float,
    z0: float,
    width_m: float,
    height_m: float,
    pbr_theme: str,
) -> bool:
    """Loads & seats the real sculpted Tier-3 sliding door GLB cleanly inside a doorway opening.

    Door local axes: X = width (1.60 m), Y = wall depth (0.24 m), Z = height (2.40 m, z_min = 0).
    Returns True if the sculpted GLB was found and placed; False if not yet exported on disk.
    """
    _part_id, door_glb = resolve_tier3_sliding_door_glb(pbr_theme)
    if not door_glb.is_file():
        return False

    if axis == "X":
        loc = (float(center_along), float(fixed_coord), float(z0))
        yaw_deg = 0.0
    else:
        loc = (float(fixed_coord), float(center_along), float(z0))
        yaw_deg = 90.0

    root, _meshes = pcim.safe_import_glb(
        scene,
        str(door_glb),
        prefix,
        loc=loc,
        yaw_deg=yaw_deg,
        scale=1.0,
        ground_to_z=float(z0),
        pbr_theme=None,
    )
    if root is None:
        return False

    sx = max(0.55, min(2.20, float(width_m) / TIER3_DOOR_REF_WIDTH_M))
    sz = max(0.70, min(1.50, float(height_m) / TIER3_DOOR_REF_HEIGHT_M))
    root.scale = (sx, 1.0, sz)
    return True


# ===========================================================================
# 5. Smart Unobstructed Eye-Level (`1.62 m`) Camera Picker
# ===========================================================================
def choose_best_eye_level_camera(
    room: dict[str, Any],
    room_props: list[dict[str, Any]],
    floor_idx: int,
    fallback_cam: dict[str, Any],
) -> tuple[tuple[float, float, float], tuple[float, float, float], float]:
    """Evaluates all 4 corners + 4 mid-wall vantage points inside the room at eye-level (`1.62 m`),
    rejects any camera colliding with or blocked within 1.1m by a tall prop, and picks the angle
    framing the RICHEST cluster of furniture across the room!"""
    x0, y0, z0, x1, y1, z1 = [float(v) for v in room["local_aabb"]]
    slab_t = 0.14 if floor_idx > 0 else 0.10
    floor_z = z0 + slab_t
    eye_z = floor_z + min(1.62, max(1.38, (z1 - floor_z) * 0.46))
    look_z = floor_z + min(1.18, (z1 - floor_z) * 0.34)
    w, d = x1 - x0, y1 - y0
    mx = min(0.82, max(0.42, 0.16 * w))
    my = min(0.82, max(0.42, 0.16 * d))

    # Build prop centers, 3D boxes & hero priority weights so camera ALWAYS frames focal centerpieces!
    hero_parts = {
        "arch_bed_double", "mku_noodle_bar_counter_4m", "arch_kharis_water_basin",
        "mkl_medbay_scanner_bed", "arch_exec_desk_walnut", "mkhs_concierge_reception_desk_4m",
        "mkl_lounge_sofa_curved", "mkf_tool_workbench_4m", "arch_retail_shelf_aisle",
        "mkhs_executive_conference_table_5m", "mkh_thruster_service_cradle", "fs_int_bar_counter_4m",
        "mkl_curved_reception_counter_4m", "arch_kharis_low_table_cushions", "arch_dining_table_set",
        "mkf_padded_booth_table_4m", "arch_bunk_metal_tenement", "mkf_crew_bunk_pod_4m",
        "mkhs_curved_velvet_lounge_sofa_4m", "arch_checkout_pos_counter",
    }
    p_boxes: list[tuple[float, float, float, float, float, float]] = []
    p_centers: list[tuple[float, float, float, float]] = []  # (x, y, z, weight)
    for p in room_props:
        pid = str(p.get("part_id", ""))
        wt = 3.2 if pid in hero_parts else 1.0
        pa = p.get("local_aabb")
        if pa and len(pa) == 6:
            bx0, by0, bz0, bx1, by1, bz1 = [float(v) for v in pa]
            p_boxes.append((bx0, by0, bz0 + slab_t, bx1, by1, bz1 + slab_t))
            p_centers.append((0.5 * (bx0 + bx1), 0.5 * (by0 + by1), 0.5 * (bz0 + bz1) + slab_t, wt))
        else:
            lp = p.get("local_pos")
            if lp and len(lp) >= 3:
                px, py, pz = float(lp[0]), float(lp[1]), float(lp[2]) + slab_t
                p_boxes.append((px - 0.35, py - 0.35, pz, px + 0.35, py + 0.35, pz + 1.0))
                p_centers.append((px, py, pz + 0.6, wt))

    if p_centers:
        tot_w = sum(c[3] for c in p_centers)
        fcx = 0.72 * (sum(c[0] * c[3] for c in p_centers) / tot_w) + 0.28 * (0.5 * (x0 + x1))
        fcy = 0.72 * (sum(c[1] * c[3] for c in p_centers) / tot_w) + 0.28 * (0.5 * (y0 + y1))
    else:
        fcx, fcy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)

    # Candidate vantage points: 4 corners + deeper corner offsets + mid-wall & long-room interior stations
    candidates: list[tuple[float, float, float, float]] = [
        (x0 + mx, y0 + my, x1 - mx * 0.7, y1 - my * 0.7),
        (x1 - mx, y0 + my, x0 + mx * 0.7, y1 - my * 0.7),
        (x0 + mx, y1 - my, x1 - mx * 0.7, y0 + my * 0.7),
        (x1 - mx, y1 - my, x0 + mx * 0.7, y0 + my * 0.7),
        (x0 + mx * 1.45, y0 + my * 1.15, x1 - mx * 0.6, y1 - my * 0.6),
        (x1 - mx * 1.45, y0 + my * 1.15, x0 + mx * 0.6, y1 - my * 0.6),
        (x0 + mx * 1.45, y1 - my * 1.15, x1 - mx * 0.6, y0 + my * 0.6),
        (x1 - mx * 1.45, y1 - my * 1.15, x0 + mx * 0.6, y0 + my * 0.6),
        # Step 22% inward on long narrow rooms so focal centerpiece fills midground instead of sitting 12m away!
        (x0 + mx, y0 + 0.22 * d, x1 - mx * 0.6, y1 - 0.18 * d),
        (x1 - mx, y0 + 0.22 * d, x0 + mx * 0.6, y1 - 0.18 * d),
        (x0 + mx, y1 - 0.22 * d, x1 - mx * 0.6, y0 + 0.18 * d),
        (x1 - mx, y1 - 0.22 * d, x0 + mx * 0.6, y0 + 0.18 * d),
        (x0 + 0.22 * w, y0 + my, x1 - 0.18 * w, y1 - my * 0.6),
        (x1 - 0.22 * w, y0 + my, x0 + 0.18 * w, y1 - my * 0.6),
        (x0 + 0.22 * w, y1 - my, x1 - 0.18 * w, y0 + my * 0.6),
        (x1 - 0.22 * w, y1 - my, x0 + 0.18 * w, y0 + my * 0.6),
    ]

    best_score = -1e9
    best_cam: tuple[tuple[float, float, float], tuple[float, float, float]] | None = None

    for cx, cy, raw_tx, raw_ty in candidates:
        cx = max(x0 + 0.40, min(x1 - 0.40, cx))
        cy = max(y0 + 0.40, min(y1 - 0.40, cy))
        tx = 0.52 * raw_tx + 0.48 * fcx
        ty = 0.52 * raw_ty + 0.48 * fcy
        dx, dy = tx - cx, ty - cy
        dist = math.hypot(dx, dy)
        if dist < 1.4:
            continue
        ux, uy = dx / dist, dy / dist

        # Penalize heavily if eye is inside or blocked within 2.1m by ANY tall cabinet/workbench/shelf!
        blocked_penalty = 0.0
        for bx0, by0, bz0, bx1, by1, bz1 in p_boxes:
            if bz1 < floor_z + 0.85:
                continue
            nx = max(bx0, min(cx, bx1))
            ny = max(by0, min(cy, by1))
            d_eye = math.hypot(cx - nx, cy - ny)
            if d_eye < 0.55:
                blocked_penalty += 600.0
            elif d_eye < 0.95:
                blocked_penalty += (0.95 - d_eye) * 180.0

            pcx_b, pcy_b = 0.5 * (bx0 + bx1), 0.5 * (by0 + by1)
            vx, vy = pcx_b - cx, pcy_b - cy
            proj = vx * ux + vy * uy
            if 0.0 < proj < 2.20 and bz1 > eye_z - 0.55:
                perp = abs(vx * (-uy) + vy * ux)
                half_r = 0.5 * math.hypot(bx1 - bx0, by1 - by0) + 0.18
                if perp < half_r:
                    blocked_penalty += 380.0 * (1.0 - 0.3 * (proj / 2.20))

        # Reward visible props (especially hero centerpieces!) in the 1.6m .. 8.5m midground sweet spot!
        vis_score = 0.0
        for pcx_p, pcy_p, _pcz_p, wt in p_centers:
            vx, vy = pcx_p - cx, pcy_p - cy
            pd = math.hypot(vx, vy)
            if pd < 1.1:
                continue
            cos_a = (vx * ux + vy * uy) / pd
            if cos_a > math.cos(math.radians(33.0)):
                w_dist = 1.0 if pd <= 7.5 else max(0.25, 7.5 / pd)
                vis_score += 14.0 * wt * w_dist

        score = vis_score + min(dist, 10.5) * 1.4 - blocked_penalty
        if score > best_score:
            best_score = score
            best_cam = ((cx, cy, eye_z), (tx, ty, look_z))

    if best_cam is None:
        fe = fallback_cam["local_eye_m"]
        fl = fallback_cam["local_look_at_m"]
        return (fe[0], fe[1], fe[2] + slab_t), (fl[0], fl[1], fl[2] + slab_t), 22.0

    # Wide-angle architectural lens (20-23mm equiv on 36mm sensor ~= 70-78 deg HFOV)
    min_dim = min(w, d)
    lens_mm = 19.5 if min_dim < 4.2 else (21.0 if min_dim < 6.5 else 22.5)
    return best_cam[0], best_cam[1], lens_mm


# ===========================================================================
# 6. Full Enclosed Floor Builder + Single-Room Cycles Render
# ===========================================================================
def render_single_room_shot(
    scene: Any,
    shot: dict[str, Any],
    shell: dict[str, Any],
    *,
    width: int,
    height: int,
    samples: int,
    out_jpg: Path,
    weathering_mode: str = "weathered",
    parity_mode: bool = False,
    glb_index: dict[str, Path] | None = None,
    site_cache: dict[str, dict[str, Any]] | None = None,
) -> tuple[Any, dict[str, Any]]:
    t0 = time.time()
    poi.clear_scene_objects(scene)
    # Purge orphan datablocks periodically to keep RAM low across 28 renders
    for block_coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
        for blk in list(block_coll):
            if blk.users == 0:
                block_coll.remove(blk)

    target_room = [r for r in shell["rooms"] if r["room_id"] == shot["room_id"]][0]
    floor_idx = int(target_room["floor_idx"])
    is_sub = floor_idx < 0
    pbr_theme = resolve_pbr_theme(shell, shot)
    palette = str(shot.get("material_palette", shell.get("material_palette", "")))
    w_prof = pw.resolve_interior_weathering(shot, shell, weathering_mode=weathering_mode)
    env_info = parse_shell_envelope_for_floor(shell, floor_idx)

    rz0_ref = float(target_room["local_aabb"][2])
    rz1_ref = float(target_room["local_aabb"][5])
    if parity_mode and env_info["has_envelope"]:
        slab_t = float(env_info["slab_thickness_m"])  # Canonical 0.20 m Lumen slab!
        if env_info["roof_z_m"] > 0.0:
            rz1_ref = min(rz1_ref, env_info["roof_z_m"] - 0.25)
    else:
        slab_t = 0.14 if floor_idx > 0 else 0.10
    floor_surface_z = rz0_ref + slab_t

    mats = build_room_palette_mats(
        pbr_theme,
        palette,
        is_sub,
        parity_mode=parity_mode,
        weathering_profile=w_prof,
        ground_z=floor_surface_z,
    )

    # Grounded cinema exposure & sky matched to planet/seediness (eliminates washed-out white walls!)
    exposure = 0.18 if pbr_theme == "underworld" else (0.12 if pbr_theme == "kharis" else 0.02)
    if is_sub:
        exposure += 0.14
    m3.configure_m3_cycles(scene, width=width, height=height, samples=samples, exposure=exposure)

    if pbr_theme == "kharis":
        m3.tint_world_sky(scene, f"Sky_{shot['shot_id']}", (0.78, 0.58, 0.36), 1.15 if not is_sub else 0.10)
        if not is_sub:
            poi.add_sun(scene, "Sun", elev_deg=26.0, azim_deg=-134.0, energy=4.8, color=(1.00, 0.84, 0.56))
    elif pbr_theme == "underworld":
        m3.tint_world_sky(scene, f"Sky_{shot['shot_id']}", (0.14, 0.22, 0.34), 0.65 if not is_sub else 0.06)
        if not is_sub:
            poi.add_sun(scene, "Sun", elev_deg=22.0, azim_deg=-150.0, energy=1.4, color=(0.64, 0.82, 1.00))
    else:
        m3.tint_world_sky(scene, f"Sky_{shot['shot_id']}", (0.44, 0.64, 0.90), 1.05 if not is_sub else 0.08)
        if not is_sub:
            poi.add_sun(scene, "Sun", elev_deg=24.0, azim_deg=-142.0, energy=3.8, color=(1.00, 0.91, 0.76))

    prefix = f"R{shot['index']:02d}"
    floor_rooms = [r for r in shell["rooms"] if int(r["floor_idx"]) == floor_idx and r["role"] != "elevator_shaft"]
    floor_walls = [w for w in shell.get("interior_walls", []) if int(w["floor_idx"]) == floor_idx]
    floor_details = [d for d in shell.get("structural_details", []) if int(d["floor_idx"]) == floor_idx]
    floor_props = [p for p in shell.get("props", []) if int(p.get("floor_idx", 0)) == floor_idx]

    # 1. Floor slabs & full enclosed ceiling slabs for EVERY room on this floor
    for r in floor_rooms:
        x0, y0, z0, x1, y1, z1 = [float(v) for v in r["local_aabb"]]
        if parity_mode:
            fl_mi = smsl.resolve_spec_name_for_floor_token(r.get("floor_material", "travertine_marble"))
            fl_m = smsl.build_cycles_material(fl_mi, weathering_profile=w_prof, ground_z=z0 + slab_t)
        else:
            fl_m = pcim._floor_mat_for_token(r.get("floor_material", "travertine_marble"))
        pcim.add_box(scene, f"{prefix}_Fl_{r['room_id']}", (0.5 * (x0 + x1), 0.5 * (y0 + y1), z0 + 0.5 * slab_t), (x1 - x0 + 0.06, y1 - y0 + 0.06, slab_t), fl_m)
        pcim.add_box(scene, f"{prefix}_Ceil_{r['room_id']}", (0.5 * (x0 + x1), 0.5 * (y0 + y1), z1 - 0.5 * slab_t), (x1 - x0 + 0.12, y1 - y0 + 0.12, slab_t), mats["ceil"])

    # 2. Real Interior Partition Walls pierced by Framed Doorways & Glass Partitions
    _door_pid, _door_glb_path = resolve_tier3_sliding_door_glb(pbr_theme)
    has_tier3_door_glb = _door_glb_path.is_file()
    for w in floor_walls:
        wz0, wz1 = float(w["z0"]), float(w["z1"])
        wall_z0 = wz0 + slab_t * 0.8
        wall_doors = list(w.get("doorways", []))
        pcim.add_wall_with_openings(
            scene, f"{prefix}_{w['wall_id']}",
            axis=w["axis"],
            fixed_coord=float(w["fixed_coord"]),
            span_min=float(w["span_min"]),
            span_max=float(w["span_max"]),
            z0=wall_z0,
            z1=wz1,
            thickness=float(w["thickness_m"]),
            wall_type=w["wall_type"],
            doorways=wall_doors,
            wall_mat=mats["wall"],
            frame_mat=mats["frame"],
            glass_mat=mats["glass"] if pbr_theme != "kharis" else None,
            door_leaf_mat=(None if has_tier3_door_glb else mats["door"]),
            glow_mat=mats["glow"] if w["wall_type"] == "framed_glass_partition" else None,
        )
        if has_tier3_door_glb:
            wall_h = wz1 - wall_z0
            for di, dw in enumerate(wall_doors):
                place_tier3_sliding_door_glb(
                    scene,
                    prefix=f"{prefix}_{w['wall_id']}_Tier3Door_{di}",
                    axis=w["axis"],
                    fixed_coord=float(w["fixed_coord"]),
                    center_along=float(dw["center"]),
                    z0=wall_z0,
                    width_m=float(dw["width_m"]),
                    height_m=min(wall_h - 0.12, float(dw["height_m"])),
                    pbr_theme=pbr_theme,
                )

    # 3. Airtight Exterior Perimeter Walls (subtracting all shared interior walls & adjacent rooms!)
    # Determine floor outer envelope so windows only appear on true outer facade sides!
    fx0_all = min(float(r["local_aabb"][0]) for r in floor_rooms)
    fy0_all = min(float(r["local_aabb"][1]) for r in floor_rooms)
    fx1_all = max(float(r["local_aabb"][3]) for r in floor_rooms)
    fy1_all = max(float(r["local_aabb"][4]) for r in floor_rooms)

    envelope_windows_cut = 0
    for ri, r in enumerate(floor_rooms):
        rx0, ry0, rz0, rx1, ry1, rz1 = [float(v) for v in r["local_aabb"]]
        edges = [
            ("S", "X", ry0, rx0, rx1, -1.0, abs(ry0 - fy0_all) < 0.35),
            ("N", "X", ry1, rx0, rx1, +1.0, abs(ry1 - fy1_all) < 0.35),
            ("W", "Y", rx0, ry0, ry1, -1.0, abs(rx0 - fx0_all) < 0.35),
            ("E", "Y", rx1, ry0, ry1, +1.0, abs(rx1 - fx1_all) < 0.35),
        ]
        for etag, axis, fixed, s0, s1, out_sgn, is_outer_hull in edges:
            cuts: list[tuple[float, float]] = []
            # Subtract any interior wall lying on this edge
            for w in floor_walls:
                if w["axis"] == axis and abs(float(w["fixed_coord"]) - fixed) < 0.25:
                    cuts.append((float(w["span_min"]), float(w["span_max"])))
            # Subtract any other room on this floor that touches this edge (including elevator shaft!)
            for o in shell["rooms"]:
                if int(o["floor_idx"]) != floor_idx or o["room_id"] == r["room_id"]:
                    continue
                ox0, oy0, _oz0, ox1, oy1, _oz1 = [float(v) for v in o["local_aabb"]]
                if axis == "X":
                    if (out_sgn < 0 and abs(oy1 - fixed) < 0.25) or (out_sgn > 0 and abs(oy0 - fixed) < 0.25):
                        cuts.append((ox0, ox1))
                else:
                    if (out_sgn < 0 and abs(ox1 - fixed) < 0.25) or (out_sgn > 0 and abs(ox0 - fixed) < 0.25):
                        cuts.append((oy0, oy1))
            # Build remaining outer wall spans
            rem = _subtract_intervals((s0, s1), cuts)
            side = EDGE_TAG_TO_SIDE[etag]
            for si, (a, b) in enumerate(rem):
                if parity_mode and env_info["has_envelope"]:
                    side_bays = env_info["window_bays_by_side"].get(side, []) if (not is_sub and is_outer_hull) else []
                    side_doors = env_info["door_anchors_by_side"].get(side, []) if (not is_sub and is_outer_hull) else []
                    envelope_windows_cut += _add_envelope_exterior_wall_segment(
                        scene,
                        f"{prefix}_Ext_{ri}_{etag}_{si}",
                        axis=axis,
                        side=side,
                        fixed_coord=fixed,
                        span_min=a,
                        span_max=b,
                        z0=rz0,
                        z1=rz1,
                        wall_mat=mats["ext_wall"],
                        frame_mat=mats["frame"],
                        glass_mat=mats["glass"],
                        wainscot_mat=mats.get("wainscot"),
                        pbr_theme=pbr_theme,
                        window_bays=side_bays,
                        door_anchors=side_doors,
                        outward_sign=out_sgn,
                    )
                else:
                    # Allow windows on above-ground exterior South/West/East hull walls (never North back wall if underground)
                    allow_win = (not is_sub) and is_outer_hull and etag in ("S", "W", "E")
                    _add_exterior_wall_segment(
                        scene, f"{prefix}_Ext_{ri}_{etag}_{si}",
                        axis=axis, fixed_coord=fixed, span_min=a, span_max=b,
                        z0=rz0, z1=rz1,
                        wall_mat=mats["ext_wall"], frame_mat=mats["frame"], glass_mat=mats["glass"],
                        pbr_theme=pbr_theme, allow_windows=allow_win, outward_sign=out_sgn,
                    )

    # 3b. In --parity-mode, load the REAL exterior city block around the building so aligned windows
    #     genuinely look out onto real streets, neighboring buildings & street lanterns!
    exterior_city_instances = 0
    if parity_mode and not is_sub:
        idx_map = glb_index if glb_index is not None else _build_exterior_glb_index()
        s_cache = site_cache if site_cache is not None else {}
        exterior_city_instances = load_exterior_city_context_for_shell(
            scene,
            shell,
            str(shot.get("manifest_slug", "")),
            glb_index=idx_map,
            site_cache=s_cache,
            weathering_profile=w_prof,
            pbr_theme=pbr_theme,
            bubble_radius_m=48.0,
        )

    # 4. Structural Architecture Details + Lived-In Dressing Details
    light_fixtures_added = 0
    for di, sd in enumerate(floor_details):
        kind = str(sd["kind"])
        c = (float(sd["local_center"][0]), float(sd["local_center"][1]), float(sd["local_center"][2]))
        sz = (float(sd["size_m"][0]), float(sd["size_m"][1]), float(sd["size_m"][2]))
        yaw = float(sd.get("local_yaw_deg", 0.0))
        mat_tok = str(sd.get("material", ""))
        dname = f"{prefix}_SD{di}_{kind}"

        if kind in ("hanging_lantern", "hanging_pendant"):
            add_pendant_lamp(scene, dname, c, rz1_ref - slab_t, pbr_theme, mat_tok, parity_mode=parity_mode)
            if sd.get("room_id") == target_room["room_id"] and light_fixtures_added < 6:
                col = (1.00, 0.72, 0.34) if pbr_theme == "kharis" else (
                    (1.00, 0.68, 0.32) if "amber" in mat_tok else (0.96, 0.94, 0.88)
                )
                poi.add_point_light(scene, f"{dname}_Pt", (c[0], c[1], c[2] - 0.12), energy=220.0, color=col, radius=0.22)
                light_fixtures_added += 1
        elif kind in ("ceiling_pipe_duct", "ceiling_conduit_pipe"):
            add_cylinder_pipe(
                scene, dname, c, sz,
                _extra_struct_mat(mat_tok, pbr_theme, parity_mode=parity_mode, kind=kind, weathering_profile=w_prof, ground_z=floor_surface_z),
                yaw_deg=yaw,
            )
        elif kind == "wall_shelf":
            add_wall_shelf_with_clutter(scene, dname, c, sz, yaw, mat_tok, pbr_theme, parity_mode=parity_mode)
        elif kind in ("framed_artwork", "wall_monitor", "wall_poster", "wall_tapestry", "wall_neon_sign"):
            add_framed_wall_art_or_monitor(scene, dname, kind, c, sz, yaw, mat_tok, pbr_theme, parity_mode=parity_mode)
            if kind in ("wall_monitor", "wall_neon_sign") and sd.get("room_id") == target_room["room_id"] and light_fixtures_added < 8:
                col = (1.00, 0.24, 0.56) if "magenta" in mat_tok else ((1.00, 0.64, 0.22) if "amber" in mat_tok else (0.24, 0.88, 1.00))
                poi.add_point_light(scene, f"{dname}_Glow", (c[0], c[1], c[2]), energy=85.0, color=col, radius=0.25)
                light_fixtures_added += 1
        elif kind == "tabletop_clutter":
            add_tabletop_clutter_cluster(scene, dname, (c[0], c[1], c[2] + slab_t), pbr_theme, mat_tok, parity_mode=parity_mode)
        elif kind == "task_pool_sconce":
            m_br = (
                smsl.build_cycles_material("MI_PBR_ForgedGunmetal")
                if parity_mode
                else pcim.make_pbr_mat("Sconce_Body", (0.24, 0.22, 0.20), metallic=0.80, roughness=0.40)
            )
            pcim.add_box(scene, f"{dname}_Mount", c, (max(0.14, sz[0]), max(0.14, sz[1]), max(0.24, sz[2])), m_br, rot_deg=(0.0, 0.0, yaw))
            pcim.add_box(
                scene, f"{dname}_Glow", (c[0], c[1], c[2] - 0.04),
                (max(0.10, sz[0] * 0.8), max(0.10, sz[1] * 0.8), 0.16),
                _extra_struct_mat(mat_tok, pbr_theme, parity_mode=parity_mode, kind=kind),
                rot_deg=(0.0, 0.0, yaw),
            )
            if sd.get("room_id") == target_room["room_id"] and light_fixtures_added < 8:
                poi.add_point_light(scene, f"{dname}_Pt", (c[0], c[1], c[2] - 0.12), energy=150.0, color=(1.00, 0.72, 0.34), radius=0.22)
                light_fixtures_added += 1
        else:
            z_bump = slab_t if kind in ("floor_rug", "tile_zone_inlay", "baseboard_trim", "wall_wainscot") else 0.0
            pcim.add_box(
                scene, dname, (c[0], c[1], c[2] + z_bump), sz,
                _extra_struct_mat(mat_tok, pbr_theme, parity_mode=parity_mode, kind=kind, weathering_profile=w_prof, ground_z=floor_surface_z),
                rot_deg=(0.0, 0.0, yaw),
            )

    # 5. ALL Real Tier-3 Props on this Floor (`loc_kit` GLBs + `arch_interior_furniture` GLBs!)
    target_room_props: list[dict[str, Any]] = []
    glb_loaded = 0
    for p in floor_props:
        if p.get("room_id") == target_room["room_id"]:
            target_room_props.append(p)
        if import_prop_tier3_glb(
            scene, p, prefix=prefix, slab_top=rz0_ref + slab_t, pbr_theme=pbr_theme, parity_mode=parity_mode,
        ):
            glb_loaded += 1

    # 5b. Apply Generalizable 5-Vector Procedural Weathering (ZERO 3D scatter cheats in --parity-mode!)
    if parity_mode:
        w_mat_stats = smsl.upgrade_scene_materials_from_spec(
            w_prof,
            pbr_theme=pbr_theme,
            mood=("desert_golden" if pbr_theme == "kharis" else "meridian_dusk"),
            shot_id=str(shot["shot_id"]),
            ground_z=floor_surface_z,
        )
        w_scatter_n = 0
    else:
        w_mat_stats = pw.upgrade_untextured_glb_materials_and_weather(
            w_prof,
            mood=("desert_golden" if pbr_theme == "kharis" else "meridian_dusk"),
            shot_id=str(shot["shot_id"]),
            ground_z=floor_surface_z,
        )
        w_scatter_n = 0
        if weathering_mode != "clean":
            w_scatter_n = pw.spawn_interior_weathering_scatter(
                scene,
                target_room,
                w_prof,
                floor_z=floor_surface_z,
                seed=int(shot["index"]) * 31 + 7,
            )

    # 6. Practical Warm/Cool Room Lighting driven by each room's `lighting` profile
    #    (Disable glossy visibility on helper fill lights so ZERO floating white orbs reflect in windows!)
    def _hide_light_glossy(lobj: bpy.types.Object | None) -> None:
        if lobj is not None and hasattr(lobj, "visible_glossy"):
            lobj.visible_glossy = False

    for ri, r in enumerate(floor_rooms):
        a = [float(v) for v in r["local_aabb"]]
        rw, rd, rh = a[3] - a[0], a[4] - a[1], a[5] - a[2]
        rcx, rcy, rcz = 0.5 * (a[0] + a[3]), 0.5 * (a[1] + a[4]), a[5] - 0.26
        lt = r.get("lighting", {})
        col = tuple(float(v) for v in lt.get("color_rgb", (1.0, 0.90, 0.76)))
        acc = tuple(float(v) for v in lt.get("accent_rgb", col))
        task_rgb = tuple(float(v) for v in lt.get("task_rgb", acc))
        lumens = float(lt.get("lumens", 8000.0))

        # Balanced architectural wattage: soft overhead ambient + rich warm pools from pendants/lanterns!
        area_m2 = max(9.0, rw * rd)
        base_energy = max(180.0, min(760.0, (lumens / 8000.0) * area_m2 * 7.6))
        if pbr_theme == "underworld":
            base_energy *= 0.82
        elif pbr_theme == "kharis":
            base_energy *= 0.72  # Let hanging brass lanterns cast moody golden pools across sandstone & rugs!
        if is_sub:
            base_energy *= 1.18

        if max(rw, rd) > 8.5:
            n_pools = 3 if max(rw, rd) > 13.5 else 2
            for pi in range(n_pools):
                frac = (pi + 0.5) / float(n_pools)
                px = a[0] + frac * rw if rw >= rd else rcx
                py = rcy if rw >= rd else a[1] + frac * rd
                p_col = col if (pi % 2 == 0) else (
                    0.50 * col[0] + 0.50 * task_rgb[0],
                    0.50 * col[1] + 0.50 * task_rgb[1],
                    0.50 * col[2] + 0.50 * task_rgb[2],
                )
                lobj = poi.add_area_light(
                    scene, f"{prefix}_Lt_{ri}_{pi}",
                    (px, py, rcz),
                    energy=base_energy / float(n_pools) * 1.12,
                    color=p_col,
                    size_x=min(2.4, rw * 0.42),
                    size_y=min(2.4, rd * 0.42),
                )
                _hide_light_glossy(lobj)
        else:
            lobj = poi.add_area_light(
                scene, f"{prefix}_Lt_{ri}",
                (rcx, rcy, rcz),
                energy=base_energy,
                color=col,
                size_x=min(2.4, rw * 0.45),
                size_y=min(2.4, rd * 0.45),
            )
            _hide_light_glossy(lobj)

        # Warm/accent practical focal key (no glossy orb!)
        if r["room_id"] == target_room["room_id"]:
            f_col = (0.14, 0.86, 0.96) if r["role"] == "kharis_cistern_chamber" else acc
            f_en = 240.0 if r["role"] == "kharis_cistern_chamber" else (160.0 if pbr_theme == "underworld" else 115.0)
            pobj = poi.add_point_light(
                scene, f"{prefix}_FocalAccent",
                (rcx, rcy, a[2] + slab_t + min(2.0, rh * 0.56)),
                energy=f_en,
                color=f_col,
                radius=0.45,
            )
            _hide_light_glossy(pobj)

    # Also disable glossy orb reflection on all practical point lights added by pendants/sconces
    for obj in scene.objects:
        if obj.type == "LIGHT" and hasattr(obj, "visible_glossy"):
            obj.visible_glossy = False

    # 7. Smart Eye-Level Camera (Prop-Avoiding, Furniture-Maximizing!)
    cam_loc, cam_tgt, lens_mm = choose_best_eye_level_camera(
        target_room, target_room_props, floor_idx, shot["camera"],
    )
    poi.add_aimed_camera(scene, f"Cam_{prefix}", loc=cam_loc, target=cam_tgt, lens_mm=lens_mm)

    rgb = poi.render_to_u8(scene)
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    sz_bytes = poi.save_rgb_jpeg_under_kb(str(out_jpg), rgb, max_kb=450)
    elapsed = time.time() - t0
    mean_luma = float(np.mean(rgb))
    print(
        f"[interior24] #{shot['index']:02d} {shot['shot_id']} [{weathering_mode}] "
        f"(props={len(target_room_props)}, glbs={glb_loaded}/{len(floor_props)}, "
        f"scatter={w_scatter_n}, w_mats={w_mat_stats.get('weathered', 0)}, "
        f"luma={mean_luma:.1f}, {elapsed:.1f}s, {sz_bytes//1024}KB) | {pw.format_weathering_badge(w_prof)} -> {out_jpg.name}",
        flush=True,
    )
    meta = {
        "index": shot["index"],
        "shot_id": shot["shot_id"],
        "display_label": shot["display_label"],
        "room_role": shot["room_role"],
        "archetype": shot["archetype"],
        "wealth_tier": shot["wealth_tier"],
        "seediness_tier": shot["seediness_tier"],
        "weathering_mode": weathering_mode,
        "parity_mode": parity_mode,
        "material_source": "Content/Data/material_spec.json" if parity_mode else "pcim_procedural",
        "uses_envelope_contract": bool(parity_mode and env_info["has_envelope"]),
        "slab_thickness_m": slab_t,
        "envelope_windows_cut": envelope_windows_cut,
        "exterior_city_instances": exterior_city_instances,
        "weathering_profile": {k: w_prof[k] for k in pw.WEATHERING_VECTORS},
        "weathering_scatter": w_scatter_n,
        "weathered_mats": w_mat_stats.get("weathered", 0),
        "room_prop_count_exact": len(target_room_props),
        "floor_prop_count": len(floor_props),
        "floor_struct_detail_count": len(floor_details),
        "glb_loaded": glb_loaded,
        "camera_loc": [round(v, 2) for v in cam_loc],
        "camera_tgt": [round(v, 2) for v in cam_tgt],
        "lens_mm": lens_mm,
        "mean_luma": round(mean_luma, 1),
        "elapsed_sec": round(elapsed, 2),
        "jpg_kb": round(sz_bytes / 1024.0, 1),
    }
    return rgb, meta


# ===========================================================================
# 7. Crisp Contact Sheet Stitcher (PIL Anti-Aliased Banners + Fallback)
# ===========================================================================
def _load_pil_font(size: int):
    for fp in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ):
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def stitch_contact_sheet(
    items: list[tuple[dict[str, Any], np.ndarray]],
    *,
    title: str,
    subtitle: str,
    cols: int,
    rows: int,
    tile_w: int,
    tile_h: int,
    out_path: Path,
    accent_bar_rgb: tuple[int, int, int],
    max_kb: int = 1600,
) -> int:
    pad = 12
    hdr_h = 68
    cap_h = 46
    W = cols * tile_w + (cols + 1) * pad
    H = hdr_h + rows * (tile_h + cap_h) + (rows + 1) * pad

    if HAS_PIL:
        canvas = Image.new("RGB", (W, H), (11, 15, 21))
        draw = ImageDraw.Draw(canvas)
        # Header bar
        draw.rectangle([0, 0, W, hdr_h], fill=(17, 23, 33))
        draw.rectangle([0, hdr_h - 3, W, hdr_h], fill=accent_bar_rgb)
        f_title = _load_pil_font(26)
        f_sub = _load_pil_font(15)
        f_cap = _load_pil_font(16)
        f_meta = _load_pil_font(12)
        draw.text((18, 10), title, fill=(242, 246, 252), font=f_title)
        draw.text((18, 42), subtitle, fill=(166, 184, 204), font=f_sub)

        tier_cols = {
            "luxury": (244, 198, 86),
            "upscale": (92, 212, 188),
            "mid_tier": (118, 186, 238),
            "working_poor": (236, 108, 128),
        }

        for idx, (meta, rgb) in enumerate(items[: cols * rows]):
            r, c = divmod(idx, cols)
            x0 = pad + c * (tile_w + pad)
            y0 = hdr_h + pad + r * (tile_h + cap_h + pad)
            im = Image.fromarray(rgb)
            if im.size != (tile_w, tile_h):
                im = im.resize((tile_w, tile_h), Image.Resampling.LANCZOS)
            canvas.paste(im, (x0, y0))
            # Subtle frame border
            draw.rectangle([x0, y0, x0 + tile_w - 1, y0 + tile_h + cap_h - 1], outline=(38, 48, 64), width=1)
            # Caption strip
            draw.rectangle([x0, y0 + tile_h, x0 + tile_w, y0 + tile_h + cap_h], fill=(20, 26, 36))
            bc = tier_cols.get(str(meta.get("wealth_tier", "")), accent_bar_rgb)
            draw.rectangle([x0, y0 + tile_h, x0 + 6, y0 + tile_h + cap_h], fill=bc)
            # Short clean label (strip city prefix since sheet header already names city)
            raw_lbl = str(meta["display_label"])
            short_lbl = raw_lbl.split("—", 1)[-1].strip() if "—" in raw_lbl else raw_lbl
            num_lbl = f"#{meta['index']:02d}  {short_lbl}"
            draw.text((x0 + 13, y0 + tile_h + 5), num_lbl, fill=(240, 245, 250), font=f_cap)
            sub_lbl = (
                f"{meta['room_role']}  |  {meta['wealth_tier']}/{meta['seediness_tier']}  |  "
                f"{meta['room_prop_count_exact']} props"
            )
            draw.text((x0 + 13, y0 + tile_h + 26), sub_lbl, fill=(155, 172, 192), font=f_meta)

        out_path.parent.mkdir(parents=True, exist_ok=True)
        for q in (92, 86, 80, 72):
            canvas.save(str(out_path), format="JPEG", quality=q, optimize=True)
            if out_path.stat().st_size <= max_kb * 1024:
                break
        return out_path.stat().st_size

    # Fallback without PIL — crisp scale=2 bold title banners with colored wealth-tier stripes!
    tier_cols = {
        "luxury": (244, 198, 86),
        "upscale": (92, 212, 188),
        "mid_tier": (118, 186, 238),
        "working_poor": (236, 108, 128),
    }
    cap_h = 54
    H = hdr_h + rows * (tile_h + cap_h) + (rows + 1) * pad
    canvas_np = np.full((H, W, 3), (11, 15, 21), dtype=np.uint8)
    poi.draw_rect(canvas_np, 0, 0, W, hdr_h, (17, 23, 33))
    poi.draw_rect(canvas_np, 0, hdr_h - 3, W, hdr_h, accent_bar_rgb)
    poi.draw_text(canvas_np, title.upper(), 16, 12, scale=3, col=(244, 248, 254))
    poi.draw_text(canvas_np, subtitle.upper()[:140], 16, 44, scale=1, col=(165, 184, 206))
    for idx, (meta, rgb) in enumerate(items[: cols * rows]):
        r, c = divmod(idx, cols)
        x0 = pad + c * (tile_w + pad)
        y0 = hdr_h + pad + r * (tile_h + cap_h + pad)
        resized = rgb if (rgb.shape[1] == tile_w and rgb.shape[0] == tile_h) else poi.resize_rgb_bilinear(rgb, tile_w, tile_h)
        canvas_np[y0 : y0 + tile_h, x0 : x0 + tile_w] = resized
        poi.draw_rect(canvas_np, x0, y0 + tile_h, x0 + tile_w, y0 + tile_h + cap_h, (20, 26, 36))
        bc = tier_cols.get(str(meta.get("wealth_tier", "")), accent_bar_rgb)
        poi.draw_rect(canvas_np, x0, y0 + tile_h, x0 + 8, y0 + tile_h + cap_h, bc)
        short_lbl = str(meta["display_label"]).split("—", 1)[-1].strip()
        lbl_scale = 2 if tile_w >= 580 else 1
        max_chars = (tile_w - 24) // (6 * lbl_scale)
        main_txt = f"{meta['index']:02d} {short_lbl.upper()}"[:max_chars]
        poi.draw_text(canvas_np, main_txt, x0 + 16, y0 + tile_h + 8, scale=lbl_scale, col=(242, 246, 252))
        sub_txt = f"{meta['room_role'].upper()} | {meta['wealth_tier'].upper()}/{meta['seediness_tier'].upper()} | {meta['room_prop_count_exact']} PROPS"
        poi.draw_text(canvas_np, sub_txt[: (tile_w - 24) // 6], x0 + 16, y0 + tile_h + 34, scale=1, col=(160, 178, 198))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    return poi.save_rgb_jpeg_under_kb(str(out_path), canvas_np, max_kb=max_kb)


def stitch_weathering_comparison_sheet(
    pairs: list[tuple[dict[str, Any], Any, dict[str, Any], Any]],
    *,
    title: str,
    subtitle: str,
    tile_w: int,
    tile_h: int,
    out_path: Path,
    accent_bar_rgb: tuple[int, int, int],
    max_kb: int = 1800,
) -> int:
    """Stitches a crisp N-row x 2-col BEFORE (CLEAN BASELINE) vs AFTER (WEALTH-WEATHERED)
    comparison contact sheet for procedural city interiors."""
    rows = len(pairs)
    pad = 12
    hdr_h = 72
    col_h = 34
    cap_h = 48
    W = 2 * tile_w + 3 * pad
    H = hdr_h + col_h + rows * (tile_h + cap_h) + (rows + 2) * pad

    if HAS_PIL:
        canvas = Image.new("RGB", (W, H), (10, 14, 20))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, W, hdr_h], fill=(16, 22, 32))
        draw.rectangle([0, hdr_h - 3, W, hdr_h], fill=accent_bar_rgb)
        f_title = _load_pil_font(23)
        f_sub = _load_pil_font(14)
        f_col = _load_pil_font(15)
        f_cap = _load_pil_font(15)
        f_meta = _load_pil_font(12)
        draw.text((18, 10), title, fill=(244, 248, 254), font=f_title)
        draw.text((18, 42), subtitle, fill=(166, 186, 208), font=f_sub)

        y_col = hdr_h + pad // 2
        draw.rectangle([pad, y_col, pad + tile_w, y_col + col_h], fill=(24, 34, 46))
        draw.text((pad + 14, y_col + 8), "BEFORE — CLEAN BASELINE (Zero Grime / Zero Sandblast / Unscuffed)", fill=(150, 212, 246), font=f_col)
        x_r = 2 * pad + tile_w
        draw.rectangle([x_r, y_col, x_r + tile_w, y_col + col_h], fill=(44, 28, 20))
        draw.text((x_r + 14, y_col + 8), "AFTER — WEALTH & BIOME WEATHERED (Grime, Sandblast, Soot, Rust & Corner Dust)", fill=(252, 188, 92), font=f_col)

        for r, (m_c, rgb_c, m_w, rgb_w) in enumerate(pairs):
            y0 = hdr_h + col_h + pad + r * (tile_h + cap_h + pad)
            for c, (meta, rgb, tag, bar_c) in enumerate((
                (m_c, rgb_c, "CLEAN", (112, 174, 218)),
                (m_w, rgb_w, "WEATHERED", accent_bar_rgb),
            )):
                x0 = pad + c * (tile_w + pad)
                im = Image.fromarray(rgb)
                if im.size != (tile_w, tile_h):
                    im = im.resize((tile_w, tile_h), Image.Resampling.LANCZOS)
                canvas.paste(im, (x0, y0))
                draw.rectangle([x0, y0, x0 + tile_w - 1, y0 + tile_h + cap_h - 1], outline=(42, 54, 72), width=1)
                draw.rectangle([x0, y0 + tile_h, x0 + tile_w, y0 + tile_h + cap_h], fill=(20, 26, 36))
                draw.rectangle([x0, y0 + tile_h, x0 + 6, y0 + tile_h + cap_h], fill=bar_c)
                raw_lbl = str(meta["display_label"])
                short_lbl = raw_lbl.split("—", 1)[-1].strip() if "—" in raw_lbl else raw_lbl
                draw.text((x0 + 13, y0 + tile_h + 5), f"#{meta['index']:02d} {short_lbl} [{tag}]", fill=(242, 246, 252), font=f_cap)
                wp = meta.get("weathering_profile", {})
                badge = pw.format_weathering_badge(wp) if wp else ""
                sub_lbl = f"{meta['wealth_tier']}/{meta['seediness_tier']} | {badge} | scatter:{meta.get('weathering_scatter', 0)}"
                draw.text((x0 + 13, y0 + tile_h + 26), sub_lbl, fill=(160, 180, 202), font=f_meta)

        out_path.parent.mkdir(parents=True, exist_ok=True)
        for q in (92, 86, 80, 72):
            canvas.save(str(out_path), format="JPEG", quality=q, optimize=True)
            if out_path.stat().st_size <= max_kb * 1024:
                break
        return out_path.stat().st_size

    # Fallback without PIL — flatten into 2-col stitch_contact_sheet
    flat_items: list[tuple[dict[str, Any], Any]] = []
    for m_c, rgb_c, m_w, rgb_w in pairs:
        mc_tag = {**m_c, "display_label": f"{m_c['display_label']} [CLEAN]"}
        mw_tag = {**m_w, "display_label": f"{m_w['display_label']} [WEATHERED]"}
        flat_items.append((mc_tag, rgb_c))
        flat_items.append((mw_tag, rgb_w))
    return stitch_contact_sheet(
        flat_items, title=title, subtitle=subtitle,
        cols=2, rows=rows, tile_w=tile_w, tile_h=tile_h,
        out_path=out_path, accent_bar_rgb=accent_bar_rgb, max_kb=max_kb,
    )


def stitch_weathering_4tier_sheet(
    rows_data: list[list[tuple[str, dict[str, Any], Any]]],
    *,
    title: str,
    subtitle: str,
    tile_w: int,
    tile_h: int,
    out_path: Path,
    accent_bar_rgb: tuple[int, int, int],
    max_kb: int = 2400,
) -> int:
    """Stitches a crisp 4-row x 4-col 4-Tier Weathering Ladder progression sheet:
       COL 1: Tier 1 Baseline | COL 2: Tier 2 Worn | COL 3: Tier 3 Heavy | COL 4: Tier 4 Derelict
       ROW 1..4: #21 Kharis Homestead | #17 Bazaar Cantina | #14 Meridian Noodle Counter | #15 Chop-Shop!"""
    rows = len(rows_data)
    cols = 4
    pad = 10
    hdr_h = 74
    col_h = 38
    cap_h = 46
    W = cols * tile_w + (cols + 1) * pad
    H = hdr_h + col_h + rows * (tile_h + cap_h) + (rows + 2) * pad

    tier_cols = (
        ("TIER 1: LIVED-IN BASELINE", (22, 36, 48), (132, 206, 245)),
        ("TIER 2: FRONTIER / WORN", (24, 38, 36), (110, 224, 182)),
        ("TIER 3: HEAVY GRIME / SANDBLAST", (46, 32, 20), (248, 182, 76)),
        ("TIER 4: EXTREME DERELICT / SCORCHED", (52, 20, 22), (248, 108, 96)),
    )

    if HAS_PIL:
        canvas = Image.new("RGB", (W, H), (9, 13, 19))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, W, hdr_h], fill=(16, 22, 32))
        draw.rectangle([0, hdr_h - 3, W, hdr_h], fill=accent_bar_rgb)
        f_title = _load_pil_font(24)
        f_sub = _load_pil_font(14)
        f_col = _load_pil_font(15)
        f_cap = _load_pil_font(14)
        f_meta = _load_pil_font(11)
        draw.text((18, 10), title, fill=(244, 248, 254), font=f_title)
        draw.text((18, 43), subtitle, fill=(168, 188, 210), font=f_sub)

        y_col = hdr_h + pad // 2
        for ci, (ctitle, bg_c, fg_c) in enumerate(tier_cols):
            x0 = pad + ci * (tile_w + pad)
            draw.rectangle([x0, y_col, x0 + tile_w, y_col + col_h], fill=bg_c)
            draw.rectangle([x0, y_col + col_h - 3, x0 + tile_w, y_col + col_h], fill=fg_c)
            draw.text((x0 + 12, y_col + 10), ctitle, fill=fg_c, font=f_col)

        for r, tier_list in enumerate(rows_data):
            y0 = hdr_h + col_h + pad + r * (tile_h + cap_h + pad)
            for c, (_tname, meta, rgb) in enumerate(tier_list[:4]):
                x0 = pad + c * (tile_w + pad)
                bar_c = tier_cols[c][2]
                im = Image.fromarray(rgb)
                if im.size != (tile_w, tile_h):
                    im = im.resize((tile_w, tile_h), Image.Resampling.LANCZOS)
                canvas.paste(im, (x0, y0))
                draw.rectangle([x0, y0, x0 + tile_w - 1, y0 + tile_h + cap_h - 1], outline=(42, 54, 72), width=1)
                draw.rectangle([x0, y0 + tile_h, x0 + tile_w, y0 + tile_h + cap_h], fill=(20, 26, 36))
                draw.rectangle([x0, y0 + tile_h, x0 + 6, y0 + tile_h + cap_h], fill=bar_c)
                raw_lbl = str(meta["display_label"])
                short_lbl = raw_lbl.split("—", 1)[-1].strip() if "—" in raw_lbl else raw_lbl
                draw.text((x0 + 12, y0 + tile_h + 5), f"#{meta['index']:02d} {short_lbl} [T{c + 1}]", fill=(242, 246, 252), font=f_cap)
                wp = meta.get("weathering_profile", {})
                badge = pw.format_weathering_badge(wp) if wp else ""
                sub_lbl = f"{badge} | Clutter:{meta.get('weathering_scatter', 0)}"
                draw.text((x0 + 12, y0 + tile_h + 25), sub_lbl, fill=(160, 180, 202), font=f_meta)

        out_path.parent.mkdir(parents=True, exist_ok=True)
        for q in (90, 84, 78, 72):
            canvas.save(str(out_path), format="JPEG", quality=q, optimize=True)
            if out_path.stat().st_size <= max_kb * 1024:
                break
        return out_path.stat().st_size

    # Fallback without PIL — flatten into 4-col stitch_contact_sheet
    flat_items: list[tuple[dict[str, Any], Any]] = []
    for tier_list in rows_data:
        for ci, (_tname, meta, rgb) in enumerate(tier_list[:4]):
            m_tag = {**meta, "display_label": f"{meta['display_label']} [T{ci + 1}]"}
            flat_items.append((m_tag, rgb))
    return stitch_contact_sheet(
        flat_items, title=title, subtitle=subtitle,
        cols=4, rows=rows, tile_w=tile_w, tile_h=tile_h,
        out_path=out_path, accent_bar_rgb=accent_bar_rgb, max_kb=max_kb,
    )


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    if argv is None:
        raw = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    else:
        raw = list(argv)
    ap = argparse.ArgumentParser(description="Render 24 Procedural City Interiors Showcase Sheets")
    ap.add_argument("--samples", type=int, default=44, help="Cycles samples for the 24 grid tiles")
    ap.add_argument("--hero-samples", type=int, default=72, help="Cycles samples for the 4 hero closeups")
    ap.add_argument("--tile-w", type=int, default=640, help="Tile render width")
    ap.add_argument("--tile-h", type=int, default=400, help="Tile render height")
    ap.add_argument("--hero-w", type=int, default=1120, help="Hero closeup render width")
    ap.add_argument("--hero-h", type=int, default=680, help="Hero closeup render height")
    ap.add_argument("--out-dir", type=str, default=str(REPO_ROOT / "SourceAssets" / "generated" / "city_interiors_24_showcase"))
    ap.add_argument("--pass-label", type=str, default="PASS 2 WEATHERED", help="Banner pass tag")
    ap.add_argument(
        "--weathering-mode",
        choices=("weathered", "clean", *pw.WEATHERING_TIERS),
        default="weathered",
    )
    ap.add_argument("--weathering-comparison", action="store_true", help="Render Clean vs Wealth-Weathered comparison sheets for Kharis & Meridian interiors")
    ap.add_argument("--weathering-4tier", action="store_true", help="Render 4-Tier (T1 Baseline -> T4 Derelict) progression sheet for 4 flagship interiors")
    ap.add_argument(
        "--parity-mode",
        action="store_true",
        help="Strict UE 5.8 parity: consume envelope{} contract + real exterior city block outside windows, ZERO Blender-only debris scatter, 100% material_spec.json PBR",
    )
    ap.add_argument("--dry-run", action="store_true", help="Validate interior profiles & comparison roster without Blender")
    return ap.parse_args(raw)


def run_dry_check(
    *,
    weathering_comparison: bool = False,
    weathering_4tier: bool = False,
    parity_mode: bool = False,
) -> dict[str, Any]:
    sc_manifest = json.loads((INTERIORS_DIR / "interior_showcase_24_manifest.json").read_text(encoding="utf-8"))
    mer_doc = json.loads((INTERIORS_DIR / "meridian_v11_interior_manifest_v2.json").read_text(encoding="utf-8"))
    mk_doc = json.loads((INTERIORS_DIR / "mos_karran_v4_interior_manifest_v2.json").read_text(encoding="utf-8"))
    shells_by_slug = {
        "meridian_v11": {s["unit_id"]: s for s in mer_doc["full_shells"]},
        "mos_karran_v4": {s["unit_id"]: s for s in mk_doc["full_shells"]},
    }
    comp_ids = set(WEATHERING_COMPARISON_KHARIS_IDS) | set(WEATHERING_COMPARISON_MERIDIAN_IDS)
    tier4_ids = set(WEATHERING_COMPARISON_HERO_IDS)
    rooms_out = {}
    for shot in sc_manifest["shots"]:
        if weathering_4tier and shot["shot_id"] not in tier4_ids:
            continue
        if (not weathering_4tier) and weathering_comparison and shot["shot_id"] not in comp_ids:
            continue
        shell = shells_by_slug[shot["manifest_slug"]][shot["unit_id"]]
        target_room = next((r for r in shell["rooms"] if r["room_id"] == shot["room_id"]), shell["rooms"][0])
        floor_idx = int(target_room["floor_idx"])
        env_info = parse_shell_envelope_for_floor(shell, floor_idx)
        if weathering_4tier:
            tiers_d = {}
            biome = "temperate"
            for tname in pw.WEATHERING_TIERS:
                tp = pw.resolve_interior_weathering(shot, shell, weathering_mode=tname)
                biome = tp["biome"]
                tiers_d[tname] = {k: tp[k] for k in pw.WEATHERING_VECTORS}
            entry: dict[str, Any] = {
                "index": shot["index"],
                "wealth_tier": shot["wealth_tier"],
                "seediness_tier": shot["seediness_tier"],
                "biome": biome,
                "tiers": tiers_d,
            }
        else:
            weath = pw.resolve_interior_weathering(shot, shell, weathering_mode="weathered")
            clean = pw.resolve_interior_weathering(shot, shell, weathering_mode="clean")
            entry = {
                "wealth_tier": shot["wealth_tier"],
                "seediness_tier": shot["seediness_tier"],
                "biome": weath["biome"],
                "clean": {k: clean[k] for k in pw.WEATHERING_VECTORS},
                "weathered": {k: weath[k] for k in pw.WEATHERING_VECTORS},
            }
        if parity_mode:
            cpath = resolve_companion_city_json(shot["manifest_slug"])
            entry["envelope_summary"] = {
                "has_envelope": env_info["has_envelope"],
                "slab_thickness_m": env_info["slab_thickness_m"],
                "window_bay_count": env_info["window_bay_count"],
                "door_anchor_count": env_info["door_anchor_count"],
                "open_facade_sides": env_info["open_facade_sides"],
                "party_wall_sides": env_info["party_wall_sides"],
                "companion_city_json_exists": bool(cpath and cpath.is_file()),
            }
        rooms_out[shot["shot_id"]] = entry
    res: dict[str, Any] = {
        "mode": "weathering_4tier" if weathering_4tier else ("weathering_comparison" if weathering_comparison else "all_24"),
        "parity_mode": parity_mode,
        "uses_envelope_contract": parity_mode,
        "zero_blender_only_scatter": parity_mode,
        "material_source": "Content/Data/material_spec.json" if parity_mode else "pcim_procedural",
        "room_count": len(rooms_out),
        "tiers": list(pw.WEATHERING_TIERS),
        "tier4_room_ids": list(WEATHERING_COMPARISON_HERO_IDS),
        "kharis_comparison_ids": list(WEATHERING_COMPARISON_KHARIS_IDS),
        "meridian_comparison_ids": list(WEATHERING_COMPARISON_MERIDIAN_IDS),
        "rooms": rooms_out,
    }
    if parity_mode:
        res["spec_summary"] = smsl.summarize_spec_parity()
    return res


# ===========================================================================
# 8. Main Entrypoint
# ===========================================================================
def main() -> int:
    args = _parse_args()

    if args.dry_run:
        print(
            json.dumps(
                run_dry_check(
                    weathering_comparison=args.weathering_comparison,
                    weathering_4tier=args.weathering_4tier,
                    parity_mode=args.parity_mode,
                ),
                indent=2,
            )
        )
        return 0

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    t_all = time.time()

    sc_manifest = json.loads((INTERIORS_DIR / "interior_showcase_24_manifest.json").read_text(encoding="utf-8"))
    mer_doc = json.loads((INTERIORS_DIR / "meridian_v11_interior_manifest_v2.json").read_text(encoding="utf-8"))
    mk_doc = json.loads((INTERIORS_DIR / "mos_karran_v4_interior_manifest_v2.json").read_text(encoding="utf-8"))
    shells_by_slug = {
        "meridian_v11": {s["unit_id"]: s for s in mer_doc["full_shells"]},
        "mos_karran_v4": {s["unit_id"]: s for s in mk_doc["full_shells"]},
    }
    shots_by_id: dict[str, dict[str, Any]] = {s["shot_id"]: s for s in sc_manifest["shots"]}
    scene = bpy.context.scene
    ext_glb_index = _build_exterior_glb_index() if args.parity_mode else None
    ext_site_cache: dict[str, dict[str, Any]] = {}

    if args.weathering_4tier:
        rows_data: list[list[tuple[str, dict[str, Any], Any]]] = []
        report_rooms: dict[str, dict[str, Any]] = {}
        for sid in WEATHERING_COMPARISON_HERO_IDS:
            shot = shots_by_id[sid]
            shell = shells_by_slug[shot["manifest_slug"]][shot["unit_id"]]
            tier_row: list[tuple[str, dict[str, Any], Any]] = []
            report_rooms[sid] = {}
            for tname in pw.WEATHERING_TIERS:
                rgb_t, meta_t = render_single_room_shot(
                    scene, shot, shell,
                    width=args.tile_w, height=args.tile_h, samples=args.samples,
                    out_jpg=out_dir / f"t4_{sid}_{tname}.jpg",
                    weathering_mode=tname,
                    parity_mode=args.parity_mode,
                    glb_index=ext_glb_index,
                    site_cache=ext_site_cache,
                )
                tier_row.append((tname, meta_t, rgb_t))
                report_rooms[sid][tname] = meta_t
            rows_data.append(tier_row)

        sheet_path = out_dir / "interiors_weathering_4tier_sheet.jpg"
        sheet_sz = stitch_weathering_4tier_sheet(
            rows_data,
            title=f"PROCEDURAL INTERIORS — 4-TIER WEATHERING PROGRESSION ({args.pass_label})",
            subtitle="Row 1: #21 Kharis Homestead | Row 2: #17 Bazaar Cantina | Row 3: #14 Meridian Noodle Counter | Row 4: #15 Chop-Shop (T1 Baseline -> T4 Derelict)",
            tile_w=min(args.tile_w, 640),
            tile_h=min(args.tile_h, 400),
            out_path=sheet_path,
            accent_bar_rgb=(246, 178, 68),
            max_kb=2400,
        )
        t4_report = {
            "pass_label": args.pass_label,
            "mode": "weathering_4tier",
            "elapsed_total_sec": round(time.time() - t_all, 1),
            "tiers": list(pw.WEATHERING_TIERS),
            "sheet": {"path": str(sheet_path), "kb": round(sheet_sz / 1024.0, 1)},
            "rooms": report_rooms,
        }
        (out_dir / "interior_weathering_4tier_report.json").write_text(
            json.dumps(t4_report, indent=2), encoding="utf-8",
        )
        print(
            f"[interior24] 4-TIER PROGRESSION DONE in {t4_report['elapsed_total_sec']}s! "
            f"Sheet={sheet_sz//1024}KB -> {sheet_path.name}",
            flush=True,
        )
        return 0

    if args.weathering_comparison:
        rendered_pairs: dict[str, tuple[dict[str, Any], Any, dict[str, Any], Any]] = {}
        ordered_ids = list(WEATHERING_COMPARISON_KHARIS_IDS) + list(WEATHERING_COMPARISON_MERIDIAN_IDS)
        for sid in ordered_ids:
            shot = shots_by_id[sid]
            shell = shells_by_slug[shot["manifest_slug"]][shot["unit_id"]]
            rgb_c, meta_c = render_single_room_shot(
                scene, shot, shell,
                width=args.hero_w, height=args.hero_h, samples=args.samples,
                out_jpg=out_dir / f"cmp_{sid}_clean.jpg",
                weathering_mode="clean",
                parity_mode=args.parity_mode,
                glb_index=ext_glb_index,
                site_cache=ext_site_cache,
            )
            rgb_w, meta_w = render_single_room_shot(
                scene, shot, shell,
                width=args.hero_w, height=args.hero_h, samples=args.samples,
                out_jpg=out_dir / f"cmp_{sid}_weathered.jpg",
                weathering_mode="weathered",
                parity_mode=args.parity_mode,
                glb_index=ext_glb_index,
                site_cache=ext_site_cache,
            )
            rendered_pairs[sid] = (meta_c, rgb_c, meta_w, rgb_w)

        kh_path = out_dir / "interiors_kharis_weathering_comparison_sheet.jpg"
        kh_sz = stitch_weathering_comparison_sheet(
            [rendered_pairs[sid] for sid in WEATHERING_COMPARISON_KHARIS_IDS],
            title=f"POOR KHARIS INTERIORS — CLEAN vs SANDBLASTED/GRIMY ({args.pass_label})",
            subtitle="Adobe Homestead | Bazaar Cantina | Warren Vault — Sand-Dusted Corners, Cracked Plaster, Lantern Soot & Worn Kilims",
            tile_w=920, tile_h=560, out_path=kh_path, accent_bar_rgb=(242, 166, 72), max_kb=1800,
        )

        mer_path = out_dir / "interiors_meridian_weathering_comparison_sheet.jpg"
        mer_sz = stitch_weathering_comparison_sheet(
            [rendered_pairs[sid] for sid in WEATHERING_COMPARISON_MERIDIAN_IDS],
            title=f"MERIDIAN UNDERWORLD INTERIORS — CLEAN vs GRIMY/SCUFFED ({args.pass_label})",
            subtitle="Underworld Noodle Bar | Chop-Shop Workshop | Working-Poor Tenement — Grease/Soot Walls, Scuffed Concrete & Rust Stains",
            tile_w=920, tile_h=560, out_path=mer_path, accent_bar_rgb=(76, 198, 245), max_kb=1800,
        )

        hero_path = out_dir / "interiors_weathering_comparison_sheet.jpg"
        hero_sz = stitch_weathering_comparison_sheet(
            [rendered_pairs[sid] for sid in WEATHERING_COMPARISON_HERO_IDS],
            title=f"PROCEDURAL INTERIORS WEATHERING COMPARISON ({args.pass_label}) — CLEAN vs WEALTH-WEATHERED",
            subtitle="Poor Kharis (Homestead + Bazaar Cantina) & Meridian Underworld (Noodle Bar + Chop-Shop) | 5 UE 5.8 Weathering Vectors",
            tile_w=920, tile_h=560, out_path=hero_path, accent_bar_rgb=(246, 192, 82), max_kb=2200,
        )

        comp_report = {
            "pass_label": args.pass_label,
            "mode": "weathering_comparison",
            "elapsed_total_sec": round(time.time() - t_all, 1),
            "sheets": {
                "kharis_comparison": {"path": str(kh_path), "kb": round(kh_sz / 1024.0, 1)},
                "meridian_comparison": {"path": str(mer_path), "kb": round(mer_sz / 1024.0, 1)},
                "hero_comparison": {"path": str(hero_path), "kb": round(hero_sz / 1024.0, 1)},
            },
            "pairs": {
                sid: {"clean": rendered_pairs[sid][0], "weathered": rendered_pairs[sid][2]}
                for sid in ordered_ids
            },
        }
        (out_dir / "interior_weathering_comparison_report.json").write_text(
            json.dumps(comp_report, indent=2), encoding="utf-8",
        )
        print(
            f"[interior24] WEATHERING COMPARISON DONE in {comp_report['elapsed_total_sec']}s! "
            f"Kharis={kh_sz//1024}KB | Meridian={mer_sz//1024}KB | Combined={hero_sz//1024}KB",
            flush=True,
        )
        return 0

    mer_items: list[tuple[dict[str, Any], Any]] = []
    mk_items: list[tuple[dict[str, Any], Any]] = []
    all_metas: list[dict[str, Any]] = []

    for shot in sc_manifest["shots"]:
        shell = shells_by_slug[shot["manifest_slug"]][shot["unit_id"]]
        out_jpg = out_dir / f"{shot['index']:02d}_{shot['shot_id']}.jpg"
        rgb, meta = render_single_room_shot(
            scene, shot, shell,
            width=args.tile_w, height=args.tile_h, samples=args.samples, out_jpg=out_jpg,
            weathering_mode=args.weathering_mode,
            parity_mode=args.parity_mode,
            glb_index=ext_glb_index,
            site_cache=ext_site_cache,
        )
        all_metas.append(meta)
        if shot["manifest_slug"] == "meridian_v11":
            mer_items.append((meta, rgb))
        else:
            mk_items.append((meta, rgb))

    # Render 4 full-res hero closeups
    hero_items: list[tuple[dict[str, Any], Any]] = []
    for hid in HERO_SHOT_IDS:
        shot = shots_by_id[hid]
        shell = shells_by_slug[shot["manifest_slug"]][shot["unit_id"]]
        out_jpg = out_dir / f"hero_{hid}.jpg"
        rgb, meta = render_single_room_shot(
            scene, shot, shell,
            width=args.hero_w, height=args.hero_h, samples=args.hero_samples, out_jpg=out_jpg,
            weathering_mode=args.weathering_mode,
            parity_mode=args.parity_mode,
            glb_index=ext_glb_index,
            site_cache=ext_site_cache,
        )
        hero_items.append((meta, rgb))

    # Stitch all 3 contact sheets
    s1_path = out_dir / "meridian_interiors_16_sheet.jpg"
    s1_sz = stitch_contact_sheet(
        mer_items,
        title=f"PORT MERIDIAN — 16 PROCEDURAL CITY INTERIORS ({args.pass_label})",
        subtitle="Real Tier-3 MicroKit + Arch Furniture GLBs | Wealth-Driven Procedural Weathering | 1.62m Eye-Level | Cycles OPTIX",
        cols=4, rows=4, tile_w=600, tile_h=375,
        out_path=s1_path, accent_bar_rgb=(76, 198, 245), max_kb=1800,
    )

    s2_path = out_dir / "mos_karran_interiors_8_sheet.jpg"
    s2_sz = stitch_contact_sheet(
        mk_items,
        title=f"MOS KARRAN — 8 PROCEDURAL DESERT CITY INTERIORS ({args.pass_label})",
        subtitle="Sandblasted Adobe, Corner Sand Drifts, Hanging Brass Lanterns, Cedar Beams & Kilim Rugs | 1.62m Eye-Level | Cycles OPTIX",
        cols=4, rows=2, tile_w=600, tile_h=375,
        out_path=s2_path, accent_bar_rgb=(242, 166, 72), max_kb=1200,
    )

    s3_path = out_dir / "interiors_hero_closeup_sheet.jpg"
    s3_sz = stitch_contact_sheet(
        hero_items,
        title=f"FLAGSHIP PROCEDURAL INTERIORS — 2x2 FULL-RES EYE-LEVEL CLOSEUPS ({args.pass_label})",
        subtitle="Underworld Noodle Counter | Luxury Concord Lobby | Mos Karran Bazaar Cantina | Medbay Clinic Reception",
        cols=2, rows=2, tile_w=1080, tile_h=656,
        out_path=s3_path, accent_bar_rgb=(246, 202, 92), max_kb=1600,
    )

    report = {
        "pass_label": args.pass_label,
        "weathering_mode": args.weathering_mode,
        "elapsed_total_sec": round(time.time() - t_all, 1),
        "sheets": {
            "meridian_16": {"path": str(s1_path), "kb": round(s1_sz / 1024.0, 1)},
            "mos_karran_8": {"path": str(s2_path), "kb": round(s2_sz / 1024.0, 1)},
            "hero_closeup_4": {"path": str(s3_path), "kb": round(s3_sz / 1024.0, 1)},
        },
        "rooms": all_metas,
    }
    (out_dir / "interior_24_showcase_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(
        f"[interior24] DONE in {report['elapsed_total_sec']}s! "
        f"Sheets: Meridian={s1_sz//1024}KB | MosKarran={s2_sz//1024}KB | Hero={s3_sz//1024}KB",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
