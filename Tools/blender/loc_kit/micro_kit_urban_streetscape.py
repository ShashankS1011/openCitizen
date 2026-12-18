"""SpaceGame Shared Tier-1 Urban Streetscape, Courtyard & Neighborhood Life Micro-Detail Kit
(`micro_kit_urban_streetscape.py` / `mkst_*`).

Expands SpaceGame's shared Tier-1 hyper-detailed Nanite micro-subcomponent library
with 24 grounded sci-fi (*Andor* / *Star Citizen* / *Mass Effect*) urban plaza,
pedestrian boulevard, courtyard, neighborhood alley, and rooftop parts
(`4,000 - 24,000` tris/part):
  - Group 1 — Plaza Life, Seating, Dining & Lighting (8 parts)
  - Group 2 — Street Commerce, Amenities, Botanicals & Walkways (8 parts)
  - Group 3 — Weather Shelters, Drainage, Rooftop & Infrastructure (8 parts)

STRICT GUARDRAILS:
  - 100% grounded sci-fi architectural & civic hardware — ZERO 19th/20th-century
    Earth antiques, ZERO road cars/hovercars, ZERO helicopter 'H'!
  - ZERO `dark_metal` (diamond-plate) PBR bleed anywhere!
  - Solid metallic/slate backing behind EVERY 2K `urban_storefront_signage_atlas.png`
    and `ui_screens_atlas.png` display/sign quad!
  - Exports natively through `loc_kit.geom.export_glb` so every GLB embeds all
    named multi-material slots cleanly (`len(mats) > 0`) with zero texture bloat!

Compatible with Blender 4.2+ and Blender 5.2+ (Cycles OptiX + OIDN / GLB export).
"""

from __future__ import annotations

import json
import math
import os
import sys
from typing import Any, Callable

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

# Kit-native opaque Nanite Tier-3 semantic material palette (ZERO translucent glass!)
_MKST_T3_PALETTE: dict[str, str] = {
    "hull": "mkst_titanium_champagne",
    "gunmetal": "mkst_anodized_bronze",
    "frame": "mkst_titanium_champagne",
    "dark": "mkst_basalt_curb_slate",
    "chrome": "mk_chrome",
    "brass": "mkst_brushed_brass",
    "copper": "mkst_terracotta_enamel",
    "rubber": "mk_upholstery",
    "fabric": "mkst_arden_sage_panel",
    "wood": "mkst_cedar_slat_wood",
    "concrete": "mkst_travertine_stone",
    "grate": "mkst_cast_grate_iron",
    "ceramic": "mkst_civic_ceramic_white",
    "accent": "mkst_brushed_brass",
    "accent_red": "mkst_terracotta_enamel",
    "accent_blue": "mk_accent_blue",
    "hazard": "mk_hazard_yellow",
    "emi_cyan": "mkst_emissive_teal_holo",
    "emi_amber": "mkst_emissive_amber_strobe",
    "emi_warm": "mkst_emissive_warm_led",
    "emi_red": "mk_emissive_red",
    "emi_green": "mkst_emissive_status_green",
    "ui_screen": "mk_ui_screen",
    "signage": "mkst_urban_signage_plate",
}

STREETSCAPE_OUT_DIR = os.path.join(
    PROJECT, "SourceAssets", "generated", "loc_kit", "micro_kit_urban_streetscape"
)
URBAN_SIGNAGE_ATLAS_PATH = os.path.join(
    PROJECT, "SourceAssets", "pbr_library", "ui_decals", "urban_storefront_signage_atlas.png"
)


# ---------------------------------------------------------------------------
# Exact Pixel-Accurate UV Regions for urban_storefront_signage_atlas.png (2048x2048)
# Matches Tools/assets/build_urban_signage_atlas.py pixel-for-pixel!
# ---------------------------------------------------------------------------
def _urban_grid_rect(col: int, row: int) -> tuple[int, int, int, int]:
    x0 = 16 if col == 0 else 1032
    y0 = 12 + row * 206
    return (x0, y0, x0 + 1000, y0 + 190)


URBAN_SIGNAGE_PX_RECTS: dict[str, tuple[int, int, int, int]] = {
    "noodle_ramen":         _urban_grid_rect(0, 0),
    "meridian_cafe":        _urban_grid_rect(1, 0),
    "grand_bazaar":         _urban_grid_rect(0, 1),
    "concord_security":     _urban_grid_rect(1, 1),
    "civic_archive":        _urban_grid_rect(0, 2),
    "maglev_line_02":       _urban_grid_rect(1, 2),
    "tram_concourse":       _urban_grid_rect(0, 3),
    "starport_lounge":      _urban_grid_rect(1, 3),
    "blackmarket_salvage":  _urban_grid_rect(0, 4),
    "emerald_terrace":      _urban_grid_rect(1, 4),
    "harbor_guild":         _urban_grid_rect(0, 5),
    "embassy_pavilion":     _urban_grid_rect(1, 5),
    "apartments_01_24":     _urban_grid_rect(0, 6),
    "med_clinic":           _urban_grid_rect(1, 6),
    "optics_cybernetics":   _urban_grid_rect(0, 7),
    "skybridge_galleria":   _urban_grid_rect(1, 7),
    "blade_ramen_24h":      (16,   1676, 356,  2034),
    "blade_salvage_mods":   (372,  1676, 712,  2034),
    "express_transit_lvl2": (728,  1676, 1372, 2034),
    "cafe_menu_pastry":     (1388, 1676, 2032, 2034),
}


def get_urban_signage_uv(region_key: str) -> tuple[float, float, float, float]:
    """Returns (u0, v0, u1, v1) in Blender UV space (V=0 bottom) for urban_storefront_signage_atlas.png."""
    x0, y0, x1, y1 = URBAN_SIGNAGE_PX_RECTS.get(region_key, URBAN_SIGNAGE_PX_RECTS["emerald_terrace"])
    s = 2048.0
    pad = 2.0
    return ((x0 + pad) / s, 1.0 - (y1 - pad) / s, (x1 - pad) / s, 1.0 - (y0 + pad) / s)


# ---------------------------------------------------------------------------
# Hard-Surface Bevel Buckets & 47 Canonical Material Slots (21 base + 26 urban)
# ---------------------------------------------------------------------------
STREETSCAPE_BUCKETS: dict[str, tuple[float, int, float]] = {
    "heavy":  (0.016,  2, 26.0),
    "plate":  (0.009,  2, 25.0),
    "mech":   (0.0045, 2, 28.0),
    "fine":   (0.0020, 1, 32.0),
    "smooth": (0.0,    0, 58.0),
    "raw":    (0.0,    0, 32.0),
}

EXTRA_STREETSCAPE_SLOTS: list[str] = [
    "mkst_travertine_stone",
    "mkst_architectural_concrete",
    "mkst_basalt_curb_slate",
    "mkst_cedar_slat_wood",
    "mkst_walnut_accent_wood",
    "mkst_titanium_champagne",
    "mkst_anodized_bronze",
    "mkst_brushed_brass",
    "mkst_civic_ceramic_white",
    "mkst_arden_sage_panel",
    "mkst_terracotta_enamel",
    "mkst_solar_pv_glass",
    "mkst_smoked_glass",
    "mkst_clear_glass",
    "mkst_water_stream",
    "mkst_cast_grate_iron",
    "mkst_foliage_maple",
    "mkst_foliage_ornamental",
    "mkst_blossom_accent",
    "mkst_bark_sapling",
    "mkst_garden_soil",
    "mkst_urban_signage_plate",
    "mkst_emissive_warm_led",
    "mkst_emissive_teal_holo",
    "mkst_emissive_amber_strobe",
    "mkst_emissive_status_green",
]

STREETSCAPE_SLOTS: list[str] = list(mk.MICRO_SLOTS) + EXTRA_STREETSCAPE_SLOTS
STREETSCAPE_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(STREETSCAPE_SLOTS)}


# ---------------------------------------------------------------------------
# Custom Shaders (Photovoltaic Solar Grid, Botanical SSS, Water, Atlas Backlit)
# ---------------------------------------------------------------------------
def _set_viewport_pbr(mat: bpy.types.Material, rgb: tuple[float, float, float], metallic: float, roughness: float, alpha: float = 1.0) -> None:
    """Ensures geom.export_glb writes accurate fallback BaseColor/Metallic/Roughness into GLB stubs."""
    mat.diffuse_color = (rgb[0], rgb[1], rgb[2], alpha)
    mat.metallic = float(metallic)
    mat.roughness = float(roughness)


def _make_solar_pv_shader(mat_name: str) -> bpy.types.Material:
    """Deep sapphire-indigo silicon photovoltaic glass with crisp silver cell-grid busbars."""
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    _set_viewport_pbr(mat, (0.05, 0.14, 0.34), metallic=0.45, roughness=0.07)

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (420, 0)
    bsdf.inputs["Roughness"].default_value = 0.07
    bsdf.inputs["Metallic"].default_value = 0.45
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.90
    if bsdf.inputs.get("Coat Roughness") is not None:
        bsdf.inputs["Coat Roughness"].default_value = 0.025

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-560, 120)
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.location = (-260, 180)
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 9.5
    brick.inputs["Mortar Size"].default_value = 0.055
    brick.inputs["Mortar Smooth"].default_value = 0.08
    brick.inputs["Brick Width"].default_value = 0.50
    brick.inputs["Row Height"].default_value = 0.50
    brick.inputs["Color1"].default_value = (0.035, 0.115, 0.310, 1.0)
    brick.inputs["Color2"].default_value = (0.058, 0.165, 0.400, 1.0)
    brick.inputs["Mortar"].default_value = (0.68, 0.76, 0.88, 1.0)
    nt.links.new(tc.outputs["UV"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (120, -140)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_water_stream_shader(mat_name: str, tint=(0.64, 0.93, 0.98)) -> bpy.types.Material:
    """Crystal-clear rippling hydration fountain water & misting arc shader."""
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    _set_viewport_pbr(mat, tint, metallic=0.0, roughness=0.03, alpha=0.55)

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (280, 0)
    bsdf.inputs["Base Color"].default_value = (*tint, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.025
    bsdf.inputs["IOR"].default_value = 1.333
    if bsdf.inputs.get("Transmission Weight") is not None:
        bsdf.inputs["Transmission Weight"].default_value = 0.92
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.65

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-440, -120)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-200, -120)
    noise.inputs["Scale"].default_value = 12.0
    noise.inputs["Detail"].default_value = 4.0
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (40, -120)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_botanical_sss_shader(
    mat_name: str,
    base_rgb: tuple[float, float, float],
    tip_rgb: tuple[float, float, float],
    roughness: float = 0.36,
    subsurf_weight: float = 0.28,
) -> bpy.types.Material:
    """Rich organic botanical foliage / blossom shader with world-space color variation & SSS."""
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    mid = tuple((base_rgb[i] + tip_rgb[i]) * 0.5 for i in range(3))
    _set_viewport_pbr(mat, mid, metallic=0.0, roughness=roughness)

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (660, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (320, 0)
    bsdf.inputs["Roughness"].default_value = roughness
    if bsdf.inputs.get("Subsurface Weight") is not None:
        bsdf.inputs["Subsurface Weight"].default_value = subsurf_weight
    if bsdf.inputs.get("Subsurface Scale") is not None:
        bsdf.inputs["Subsurface Scale"].default_value = 0.016

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-500, 100)
    n_col = nt.nodes.new("ShaderNodeTexNoise")
    n_col.location = (-240, 180)
    n_col.inputs["Scale"].default_value = 3.8
    n_col.inputs["Detail"].default_value = 5.0
    nt.links.new(geom.outputs["Position"], n_col.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.location = (40, 180)
    mix.inputs[6].default_value = (*base_rgb, 1.0)
    mix.inputs[7].default_value = (*tip_rgb, 1.0)
    nt.links.new(n_col.outputs["Fac"], mix.inputs[0])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (60, -140)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(n_col.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# Theme Presets & Real Scanned PBR Material Builder (47 Distinct Datablocks)
# ---------------------------------------------------------------------------
STREETSCAPE_THEMES: dict[str, dict[str, Any]] = {
    "arden_civic": {
        "base_theme": "interior_clean",
        "climate": "none", "climate_amount": 0.0, "wealth": 0.90, "wear": 0.16,
        "travertine":      (0.87, 0.81, 0.72),
        "concrete":        (0.57, 0.58, 0.57),
        "basalt":          (0.16, 0.18, 0.21),
        "cedar":           (0.54, 0.31, 0.15),
        "walnut":          (0.30, 0.16, 0.09),
        "ti_champagne":    (0.76, 0.74, 0.70),
        "anodized_bronze": (0.31, 0.24, 0.17),
        "brass":           (0.88, 0.70, 0.34),
        "ceramic_white":   (0.92, 0.93, 0.92),
        "sage":            (0.16, 0.44, 0.39),
        "terracotta":      (0.76, 0.32, 0.15),
        "smoked_glass":    (0.44, 0.52, 0.60),
        "clear_glass":     (0.82, 0.94, 0.97),
        "water":           (0.64, 0.93, 0.98),
        "cast_iron":       (0.19, 0.20, 0.22),
        "maple_base":      (0.11, 0.36, 0.15),
        "maple_tip":       (0.32, 0.54, 0.18),
        "orn_base":        (0.10, 0.34, 0.25),
        "orn_tip":         (0.28, 0.52, 0.34),
        "blossom_base":    (0.88, 0.36, 0.18),
        "blossom_tip":     (0.99, 0.76, 0.28),
        "bark":            (0.34, 0.27, 0.21),
        "soil":            (0.13, 0.10, 0.08),
        "warm_led":        (1.00, 0.85, 0.56),
        "teal_holo":       (0.12, 0.92, 0.88),
        "amber_strobe":    (1.00, 0.50, 0.08),
        "status_green":    (0.14, 0.96, 0.46),
    },
    "studio": {
        "base_theme": "interior_clean",
        "climate": "none", "climate_amount": 0.0, "wealth": 0.90, "wear": 0.15,
        "travertine":      (0.88, 0.82, 0.73),
        "concrete":        (0.58, 0.59, 0.58),
        "basalt":          (0.17, 0.19, 0.22),
        "cedar":           (0.56, 0.33, 0.16),
        "walnut":          (0.32, 0.18, 0.10),
        "ti_champagne":    (0.78, 0.76, 0.72),
        "anodized_bronze": (0.33, 0.25, 0.18),
        "brass":           (0.88, 0.72, 0.36),
        "ceramic_white":   (0.92, 0.93, 0.92),
        "sage":            (0.17, 0.46, 0.40),
        "terracotta":      (0.78, 0.34, 0.16),
        "smoked_glass":    (0.34, 0.39, 0.44),
        "clear_glass":     (0.84, 0.95, 0.98),
        "water":           (0.66, 0.94, 0.98),
        "cast_iron":       (0.20, 0.21, 0.23),
        "maple_base":      (0.12, 0.38, 0.16),
        "maple_tip":       (0.34, 0.56, 0.19),
        "orn_base":        (0.12, 0.36, 0.26),
        "orn_tip":         (0.30, 0.54, 0.36),
        "blossom_base":    (0.90, 0.38, 0.20),
        "blossom_tip":     (0.99, 0.78, 0.30),
        "bark":            (0.35, 0.28, 0.22),
        "soil":            (0.14, 0.10, 0.08),
        "warm_led":        (1.00, 0.86, 0.58),
        "teal_holo":       (0.12, 0.92, 0.88),
        "amber_strobe":    (1.00, 0.50, 0.08),
        "status_green":    (0.14, 0.96, 0.46),
    },
}


def build_theme_materials(
    theme: str = "arden_civic",
    *,
    climate: str | None = None,
    climate_amount: float | None = None,
    wealth: float | None = None,
    wear: float | None = None,
    overrides: dict[str, bpy.types.Material] | None = None,
) -> dict[str, bpy.types.Material]:
    """Builds and caches all 47 unified Tier-1 Urban Streetscape & Courtyard PBR materials.

    ZERO `dark_metal` (diamond-plate) anywhere!
    """
    cfg = dict(STREETSCAPE_THEMES.get(theme, STREETSCAPE_THEMES["arden_civic"]))
    clim = cfg["climate"] if climate is None else climate
    camt = cfg["climate_amount"] if climate_amount is None else float(climate_amount)
    wlth = cfg["wealth"] if wealth is None else float(wealth)
    wr = cfg["wear"] if wear is None else float(wear)

    mats = mk.build_theme_materials(
        cfg["base_theme"],
        climate=clim,
        climate_amount=camt,
        wealth=wlth,
        wear=wr,
    )
    pfx = f"MKST_{theme}_{int(round(wlth * 100))}"

    extra: dict[str, bpy.types.Material] = {
        "mkst_travertine_stone": pbr.get_layered_material(
            f"{pfx}_travertine", "interior_plaster",
            tint=cfg["travertine"], climate="none", climate_amount=0.0,
            wealth=0.94, wear=wr * 0.35, uv_scale=0.58, triplanar=True,
            rough_bias=-0.20, metallic_override=0.0, bump_strength=0.28,
        ),
        "mkst_architectural_concrete": pbr.get_layered_material(
            f"{pfx}_arch_concrete", "concrete_brutalist",
            tint=cfg["concrete"], climate="none", climate_amount=0.0,
            wealth=0.90, wear=wr * 0.50, uv_scale=0.46, triplanar=True,
            rough_bias=-0.12, metallic_override=0.02, bump_strength=0.45,
        ),
        "mkst_basalt_curb_slate": pbr.get_layered_material(
            f"{pfx}_basalt_slate", "concrete_brutalist",
            tint=cfg["basalt"], climate="none", climate_amount=0.0,
            wealth=0.88, wear=wr * 0.45, uv_scale=0.62, triplanar=True,
            rough_bias=-0.20, metallic_override=0.06, bump_strength=0.38,
        ),
        "mkst_cedar_slat_wood": pbr.get_layered_material(
            f"{pfx}_cedar_wood", "weathered_wood",
            tint=cfg["cedar"], climate="none", climate_amount=0.0,
            wealth=0.92, wear=wr * 0.35, uv_scale=0.90, triplanar=True,
            rough_bias=-0.20, metallic_override=0.0, bump_strength=0.48,
        ),
        "mkst_walnut_accent_wood": pbr.get_layered_material(
            f"{pfx}_walnut_wood", "weathered_wood",
            tint=cfg["walnut"], climate="none", climate_amount=0.0,
            wealth=0.94, wear=wr * 0.30, uv_scale=1.05, triplanar=True,
            rough_bias=-0.26, metallic_override=0.0, bump_strength=0.42,
        ),
        "mkst_titanium_champagne": pbr.get_layered_material(
            f"{pfx}_ti_champagne", "brushed_titanium",
            tint=cfg["ti_champagne"], climate="none", climate_amount=0.0,
            wealth=0.94, wear=wr * 0.30, uv_scale=0.85, triplanar=True,
            rough_bias=-0.16, metallic_override=0.88, bump_strength=0.22,
        ),
        "mkst_anodized_bronze": pbr.get_layered_material(
            f"{pfx}_anodized_bronze", "brushed_titanium",
            tint=cfg["anodized_bronze"], climate="none", climate_amount=0.0,
            wealth=0.92, wear=wr * 0.35, uv_scale=0.95, triplanar=True,
            rough_bias=-0.14, metallic_override=0.88, bump_strength=0.24,
        ),
        "mkst_brushed_brass": pbr.get_layered_material(
            f"{pfx}_brushed_brass", "brushed_titanium",
            tint=cfg["brass"], climate="none", climate_amount=0.0,
            wealth=0.96, wear=wr * 0.25, uv_scale=1.10, triplanar=True,
            rough_bias=-0.26, metallic_override=0.96, bump_strength=0.14,
        ),
        "mkst_civic_ceramic_white": pbr.get_layered_material(
            f"{pfx}_ceramic_white", "interior_plaster",
            tint=cfg["ceramic_white"], climate="none", climate_amount=0.0,
            wealth=0.96, wear=wr * 0.22, uv_scale=0.68, triplanar=True,
            rough_bias=-0.42, metallic_override=0.12, bump_strength=0.12,
        ),
        "mkst_arden_sage_panel": pbr.get_layered_material(
            f"{pfx}_arden_sage", "painted_steel",
            tint=cfg["sage"], climate="none", climate_amount=0.0,
            wealth=0.92, wear=wr * 0.32, uv_scale=0.72, triplanar=True,
            rough_bias=-0.22, metallic_override=0.42, bump_strength=0.18,
        ),
        "mkst_terracotta_enamel": pbr.get_layered_material(
            f"{pfx}_terracotta", "painted_steel",
            tint=cfg["terracotta"], climate="none", climate_amount=0.0,
            wealth=0.90, wear=wr * 0.35, uv_scale=0.75, triplanar=True,
            rough_bias=-0.18, metallic_override=0.30, bump_strength=0.22,
        ),
        "mkst_solar_pv_glass": _make_solar_pv_shader(f"{pfx}_solar_pv"),
        "mkst_smoked_glass": pbr.get_glass_material(
            f"{pfx}_smoked_glass", tint=cfg["smoked_glass"], roughness=0.025, ior=1.52,
        ),
        "mkst_clear_glass": pbr.get_glass_material(
            f"{pfx}_clear_glass", tint=cfg["clear_glass"], roughness=0.02, ior=1.50,
        ),
        "mkst_water_stream": _make_water_stream_shader(f"{pfx}_water_stream", tint=cfg["water"]),
        "mkst_cast_grate_iron": pbr.get_layered_material(
            f"{pfx}_cast_grate_iron", "brushed_titanium",
            tint=cfg["cast_iron"], climate="none", climate_amount=0.0,
            wealth=0.80, wear=wr * 0.70, uv_scale=1.15, triplanar=True,
            rough_bias=0.08, metallic_override=0.84, bump_strength=0.46,
        ),
        "mkst_foliage_maple": _make_botanical_sss_shader(
            f"{pfx}_foliage_maple", cfg["maple_base"], cfg["maple_tip"], roughness=0.36, subsurf_weight=0.28,
        ),
        "mkst_foliage_ornamental": _make_botanical_sss_shader(
            f"{pfx}_foliage_orn", cfg["orn_base"], cfg["orn_tip"], roughness=0.35, subsurf_weight=0.26,
        ),
        "mkst_blossom_accent": _make_botanical_sss_shader(
            f"{pfx}_blossom", cfg["blossom_base"], cfg["blossom_tip"], roughness=0.32, subsurf_weight=0.32,
        ),
        "mkst_bark_sapling": pbr.get_layered_material(
            f"{pfx}_bark_sapling", "weathered_wood",
            tint=cfg["bark"], climate="none", climate_amount=0.0,
            wealth=0.62, wear=0.55, uv_scale=1.65, triplanar=True,
            rough_bias=0.15, metallic_override=0.0, bump_strength=1.08,
        ),
        "mkst_garden_soil": pbr.get_layered_material(
            f"{pfx}_garden_soil", "desert_dirt",
            tint=cfg["soil"], climate="none", climate_amount=0.0,
            wealth=0.52, wear=0.65, uv_scale=1.65, triplanar=True,
            rough_bias=0.18, metallic_override=0.0, bump_strength=1.02,
        ),
        "mkst_urban_signage_plate": mk._make_atlas_material(
            f"{pfx}_urban_signage", URBAN_SIGNAGE_ATLAS_PATH,
            emission_strength=2.8, roughness=0.18, base_mult=0.52,
        ),
        "mkst_emissive_warm_led": pbr.get_emissive_material(
            f"{pfx}_emi_warm_led", cfg["warm_led"], strength=9.2,
        ),
        "mkst_emissive_teal_holo": pbr.get_emissive_material(
            f"{pfx}_emi_teal_holo", cfg["teal_holo"], strength=8.8,
        ),
        "mkst_emissive_amber_strobe": pbr.get_emissive_material(
            f"{pfx}_emi_amber_strobe", cfg["amber_strobe"], strength=10.8,
        ),
        "mkst_emissive_status_green": pbr.get_emissive_material(
            f"{pfx}_emi_status_green", cfg["status_green"], strength=8.6,
        ),
    }

    # Ensure accurate viewport PBR fallback properties for GLB material-stub export
    _viewport_hints = {
        "mkst_travertine_stone":       (cfg["travertine"],      0.0,  0.52),
        "mkst_architectural_concrete": (cfg["concrete"],        0.02, 0.72),
        "mkst_basalt_curb_slate":      (cfg["basalt"],          0.06, 0.58),
        "mkst_cedar_slat_wood":        (cfg["cedar"],           0.0,  0.54),
        "mkst_walnut_accent_wood":     (cfg["walnut"],          0.0,  0.44),
        "mkst_titanium_champagne":     (cfg["ti_champagne"],    0.88, 0.30),
        "mkst_anodized_bronze":        (cfg["anodized_bronze"], 0.88, 0.32),
        "mkst_brushed_brass":          (cfg["brass"],           0.96, 0.22),
        "mkst_civic_ceramic_white":    (cfg["ceramic_white"],   0.12, 0.24),
        "mkst_arden_sage_panel":       (cfg["sage"],            0.42, 0.34),
        "mkst_terracotta_enamel":      (cfg["terracotta"],      0.30, 0.38),
        "mkst_smoked_glass":           (cfg["smoked_glass"],    0.05, 0.04),
        "mkst_clear_glass":            (cfg["clear_glass"],     0.05, 0.03),
        "mkst_cast_grate_iron":        (cfg["cast_iron"],       0.84, 0.52),
        "mkst_bark_sapling":           (cfg["bark"],            0.0,  0.84),
        "mkst_garden_soil":            (cfg["soil"],            0.0,  0.90),
        "mkst_urban_signage_plate":    ((0.12, 0.16, 0.22),     0.10, 0.18),
        "mkst_emissive_warm_led":      (cfg["warm_led"],        0.0,  0.15),
        "mkst_emissive_teal_holo":     (cfg["teal_holo"],       0.0,  0.15),
        "mkst_emissive_amber_strobe":  (cfg["amber_strobe"],    0.0,  0.15),
        "mkst_emissive_status_green":  (cfg["status_green"],    0.0,  0.15),
    }
    for k, (rgb, met, rgh) in _viewport_hints.items():
        if k in extra:
            _set_viewport_pbr(extra[k], rgb, met, rgh)

    mats.update(extra)
    if overrides:
        mats.update(overrides)
    return mats


# ---------------------------------------------------------------------------
# Streetscape Architectural & Botanical CAD Builder
# ---------------------------------------------------------------------------
def _rot_mat(rot: tuple[float, float, float]) -> Matrix:
    if rot == (0.0, 0.0, 0.0):
        return Matrix.Identity(4)
    return Euler(rot, "XYZ").to_matrix().to_4x4()


class StreetscapeMicroBuilder(mk.MicroBuilder):
    """Extends `micro_kit.MicroBuilder` with 47 urban streetscape PBR slots,
    `urban_storefront_signage_atlas.png` support, curved architectural arches/shells,
    sculpted Arden trees/foliage, and kinetic sculpture ribbons.
    """

    def _tag(self, faces, mat: str) -> None:
        idx = STREETSCAPE_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def atlas_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        atlas: str = "ui",
        region: str = "nav_starchart",
        facing: str = "-Y",
        tilt_x: float = 0.0,
        yaw_z: float = 0.0,
        roll_y: float = 0.0,
    ) -> None:
        """Emits crisp UV-mapped quad bound to ui_screens_atlas, scifi_signage_atlas, OR urban_storefront_signage_atlas."""
        hw, hh = width * 0.5, height * 0.5
        local_pts = [
            Vector((-hw, 0.0, -hh)),
            Vector((+hw, 0.0, -hh)),
            Vector((+hw, 0.0, +hh)),
            Vector((-hw, 0.0, +hh)),
        ]
        base_yaw = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}.get(facing, 0.0)
        if facing == "+Z":
            rot_m = Euler((-math.pi * 0.5 + tilt_x, roll_y, yaw_z), "XYZ").to_matrix()
        else:
            rot_m = Euler((tilt_x, roll_y, base_yaw + yaw_z), "XYZ").to_matrix()
        c = Vector(center)
        pts = [tuple(self.xform @ (c + (rot_m @ p))) for p in local_pts]

        if atlas == "ui":
            mat = "mk_ui_screen"
            uv_rect = mk.get_ui_tile_uv(region)
        elif atlas == "urban":
            mat = "mkst_urban_signage_plate"
            uv_rect = get_urban_signage_uv(region)
        else:
            mat = "mk_signage_plate"
            uv_rect = mk.get_signage_uv(region)
        self.atlas_quads.append((pts, mat, uv_rect))

    def arc_extrude_profile(
        self,
        profile_rz: list[tuple[float, float]],
        ang_start_deg: float,
        ang_end_deg: float,
        segs_arc: int = 24,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "mkst_titanium_champagne",
        bucket: str = "smooth",
        cap_ends: bool = True,
    ) -> None:
        """Sweeps a closed 2D (radius, z) profile around local Z from ang_start_deg to ang_end_deg."""
        n_p = len(profile_rz)
        if n_p < 3:
            return
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)
        a0 = math.radians(ang_start_deg)
        a1 = math.radians(ang_end_deg)
        rings = []
        for ia in range(segs_arc + 1):
            t = ia / segs_arc
            a = a0 + (a1 - a0) * t
            sx, sy = math.sin(a), -math.cos(a)
            rings.append([bm.verts.new(m @ Vector((sx * r, sy * r, z))) for r, z in profile_rz])
        faces = []
        for ia in range(segs_arc):
            r0, r1 = rings[ia], rings[ia + 1]
            for i in range(n_p):
                j = (i + 1) % n_p
                try:
                    faces.append(bm.faces.new([r0[i], r0[j], r1[j], r1[i]]))
                except ValueError:
                    pass
        if cap_ends:
            try:
                faces.append(bm.faces.new(list(reversed(rings[0]))))
            except ValueError:
                pass
            try:
                faces.append(bm.faces.new(rings[-1]))
            except ValueError:
                pass
        self._tag(faces, mat)

    def tapered_branch_sweep(
        self,
        pts: list[Vector],
        radii: list[float],
        ring_segs: int = 10,
        mat: str = "mkst_bark_sapling",
        gnarl: float = 0.09,
        seed: float = 0.0,
    ) -> None:
        """Organic tapered woody trunk/branch swept cleanly with parallel-transport frames."""
        if len(pts) < 2 or len(pts) != len(radii):
            return
        bm = self._bm("smooth")
        tangents: list[Vector] = []
        for i, p in enumerate(pts):
            if i == 0:
                t = pts[1] - pts[0]
            elif i == len(pts) - 1:
                t = pts[-1] - pts[-2]
            else:
                t = pts[i + 1] - pts[i - 1]
            tangents.append(t.normalized() if t.length > 1e-6 else Vector((0.0, 0.0, 1.0)))

        t0 = tangents[0]
        ref = Vector((0.0, 0.0, 1.0)) if abs(t0.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        u = t0.cross(ref).normalized()
        v = t0.cross(u).normalized()

        rings = []
        for idx, (p, t, r) in enumerate(zip(pts, tangents, radii)):
            if idx > 0:
                prev_t = tangents[idx - 1]
                axis = prev_t.cross(t)
                if axis.length > 1e-6:
                    ang = math.acos(max(-1.0, min(1.0, prev_t.dot(t))))
                    rm = Matrix.Rotation(ang, 3, axis.normalized())
                    u = (rm @ u).normalized()
                    v = t.cross(u).normalized()
            frac = idx / max(1, len(pts) - 1)
            ring_v = []
            for s in range(ring_segs):
                a = 2.0 * math.pi * s / ring_segs
                flute = 1.0 + gnarl * math.sin(a * 3.0 + frac * 9.0 + seed)
                rr = max(0.004, r * flute)
                ring_v.append(bm.verts.new(self.xform @ (p + (u * math.cos(a) + v * math.sin(a)) * rr)))
            rings.append(ring_v)

        faces = []
        for ri in range(len(rings) - 1):
            r0, r1 = rings[ri], rings[ri + 1]
            for s in range(ring_segs):
                sn = (s + 1) % ring_segs
                try:
                    faces.append(bm.faces.new([r0[s], r0[sn], r1[sn], r1[s]]))
                except ValueError:
                    pass
        try:
            faces.append(bm.faces.new(list(reversed(rings[0]))))
            faces.append(bm.faces.new(rings[-1]))
        except ValueError:
            pass
        self._tag(faces, mat)

    def sculpted_leaf(
        self,
        origin: tuple[float, float, float],
        direction: tuple[float, float, float],
        length: float = 0.18,
        width: float = 0.068,
        arch: float = 0.036,
        fold_v: float = 0.011,
        roll_rad: float = 0.0,
        mat: str = "mkst_foliage_maple",
        segs_len: int = 3,
    ) -> None:
        """True 3D arched V-folded botanical leaf blade."""
        d = Vector(direction)
        if d.length < 1e-5:
            d = Vector((0.0, 1.0, 0.3))
        d.normalize()
        up_ref = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        side = d.cross(up_ref).normalized()
        up = side.cross(d).normalized()
        if abs(roll_rad) > 1e-4:
            rm = Matrix.Rotation(roll_rad, 3, d)
            side = (rm @ side).normalized()
            up = (rm @ up).normalized()

        bm = self._bm("smooth")
        o = Vector(origin)
        rl, rc, rr = [], [], []
        for i in range(segs_len + 1):
            t = i / segs_len
            wp = math.sin(math.pi * (t ** 0.78)) * width * 0.5
            if i == 0:
                wp = width * 0.07
            elif i == segs_len:
                wp = width * 0.015
            za = arch * (math.sin(t * math.pi) - 0.42 * (t ** 2.0))
            mp = o + d * (t * length) + up * za
            el = fold_v * math.sin(t * math.pi)
            rl.append(bm.verts.new(self.xform @ (mp - side * wp + up * el)))
            rc.append(bm.verts.new(self.xform @ (mp - up * (el * 0.25))))
            rr.append(bm.verts.new(self.xform @ (mp + side * wp + up * el)))
        faces = []
        for i in range(segs_len):
            try:
                faces.append(bm.faces.new([rl[i], rc[i], rc[i + 1], rl[i + 1]]))
                faces.append(bm.faces.new([rc[i], rr[i], rr[i + 1], rc[i + 1]]))
            except ValueError:
                pass
        self._tag(faces, mat)

    def ornamental_shrub_clump(
        self,
        center: tuple[float, float, float],
        radius: float = 0.32,
        height: float = 0.38,
        n_leaves: int = 24,
        leaf_mat: str = "mkst_foliage_ornamental",
        blossom_mat: str | None = "mkst_blossom_accent",
        seed: float = 0.0,
    ) -> None:
        """Dense radial cluster of 3D arching ornamental shrub blades with optional glowing flower spires."""
        cx, cy, cz = center
        for i in range(n_leaves):
            tier = i % 3
            a = (2.0 * math.pi * i / n_leaves) * 2.39996 + seed
            r_off = radius * (0.14 + 0.42 * (tier / 2.0))
            ox = cx + math.cos(a) * r_off
            oy = cy + math.sin(a) * r_off
            oz = cz + 0.02 + tier * 0.04
            elev = 0.38 + (2 - tier) * 0.32
            ldir = (math.cos(a), math.sin(a), elev)
            llen = height * (0.72 + 0.32 * ((i % 4) / 3.0))
            self.sculpted_leaf(
                (ox, oy, oz), ldir, length=llen, width=llen * 0.28,
                arch=llen * 0.24, fold_v=0.010, roll_rad=((i % 3) - 1) * 0.25,
                mat=leaf_mat, segs_len=3,
            )
        if blossom_mat is not None:
            for bi in range(4):
                ba = seed + bi * 1.57 + 0.4
                br = radius * 0.42
                bx, by = cx + math.cos(ba) * br, cy + math.sin(ba) * br
                stem_top = (bx + math.cos(ba) * 0.06, by + math.sin(ba) * 0.06, cz + height * 0.92)
                self.tube((bx, by, cz + 0.04), stem_top, 0.008, leaf_mat, segs=6)
                for pi in range(5):
                    pa = ba + pi * 1.256
                    self.sculpted_leaf(
                        stem_top, (math.cos(pa) * 0.85, math.sin(pa) * 0.85, 0.42),
                        length=0.095, width=0.052, arch=0.018, fold_v=0.007,
                        mat=blossom_mat, segs_len=2,
                    )

    def bistro_chair(
        self,
        center: tuple[float, float, float],
        yaw: float = 0.0,
        frame_mat: str = "mkst_anodized_bronze",
        wood_mat: str = "mkst_cedar_slat_wood",
        pad_mat: str = "mkst_arden_sage_panel",
    ) -> None:
        """Tier-3 sculpted sci-fi outdoor bistro chair on cantilevered alloy sled frame w/ tufted cushion & brass rivets."""
        self.push_xform(Matrix.Translation(Vector(center)) @ Matrix.Rotation(yaw, 4, "Z"))
        # Cantilevered continuous tubular sled legs (left & right + rear tie bar) + floor-contact rubber leveling glides (Z=0.0)
        for sx in (-0.23, 0.23):
            for gy in (-0.20, 0.19):
                self.cylinder((sx, gy, 0.006), 0.020, 0.012, "mk_upholstery", segs=12, bucket="smooth")
                self.ring((sx, gy, 0.014), 0.022, 0.015, 0.008, "mkst_brushed_brass", segs=12, bucket="fine")
            self.bezier_hose(
                (sx, 0.22, 0.020), (sx, -0.24, 0.020), (sx, -0.26, 0.42), (sx, -0.18, 0.43),
                radius=0.015, segs=14, ring_segs=10, mat=frame_mat, clamp_mat="mkst_brushed_brass", n_clamps=1, add_fittings=False,
            )
            self.tube((sx, -0.18, 0.43), (sx, 0.21, 0.43), 0.015, frame_mat, segs=10)
            self.tube((sx, 0.21, 0.43), (sx, 0.26, 0.84), 0.015, frame_mat, segs=10)
            # Swept armrest loop + chamfered oiled-cedar arm cap + twin brass carriage rivets
            self.bezier_hose(
                (sx, 0.24, 0.64), (sx * 1.08, 0.02, 0.65), (sx * 1.08, -0.16, 0.62), (sx, -0.18, 0.44),
                radius=0.013, segs=12, ring_segs=8, mat=frame_mat, clamp_mat="mkst_brushed_brass", n_clamps=0, add_fittings=False,
            )
            self.chamfer_box((sx * 1.05, 0.03, 0.655), (0.040, 0.29, 0.020), cut=0.005, mat=wood_mat, bucket="fine")
            for ry in (-0.08, 0.12):
                self.sphere((sx * 1.05, ry, 0.666), (0.006, 0.006, 0.003), "mkst_brushed_brass", u_segs=8, v_segs=6)
            # Machined brass elbow collar & corner gusset under seat cantilever joint
            self.ring((sx, -0.18, 0.43), 0.022, 0.015, 0.018, "mkst_brushed_brass", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
            self.ring((sx, 0.21, 0.43), 0.022, 0.015, 0.018, "mkst_brushed_brass", segs=12, bucket="fine")
            self.beam((sx, 0.20, 0.44), (sx, 0.10, 0.42), 0.016, 0.024, "mkst_titanium_champagne", bucket="fine")
        self.tube((-0.23, 0.20, 0.022), (0.23, 0.20, 0.022), 0.014, frame_mat, segs=10)
        self.tube((-0.23, 0.16, 0.42), (0.23, 0.16, 0.42), 0.014, frame_mat, segs=10)
        self.tube((-0.23, -0.16, 0.42), (0.23, -0.16, 0.42), 0.012, "mkst_titanium_champagne", segs=10)
        # Sculpted slatted seat frame + Tier-3 tufted bolster weather-cushion w/ piped welt & buttons!
        self.chamfer_box((0.0, 0.01, 0.44), (0.46, 0.44, 0.028), cut=0.04, mat=wood_mat, bucket="mech")
        t3.add_tufted_bolster_cushion(
            self,
            center=(0.0, -0.01, 0.478),
            width=0.41,
            depth=0.39,
            thick=0.052,
            bolster_h=0.012,
            tufts_x=2,
            tufts_y=2,
            cushion_mat=pad_mat,
            welt_mat="mkst_basalt_curb_slate",
            button_mat="mkst_brushed_brass",
            palette=_MKST_T3_PALETTE,
        )
        # 5 curved horizontal cedar backrest slats w/ recessed bronze spacer sleeves & stainless carriage bolts
        for bi in range(5):
            bz = 0.56 + bi * 0.068
            by = 0.21 + bi * 0.012
            self.chamfer_box((0.0, by, bz), (0.45, 0.024, 0.046), cut=0.008, mat=wood_mat, bucket="fine", rot=(math.radians(-9.0), 0.0, 0.0))
            for sx in (-0.215, 0.215):
                self.hex_bolt((sx, by + 0.016, bz), rot=(-math.pi * 0.5, 0.0, 0.0), radius=0.006, height=0.005, mat="mkst_brushed_brass", washer=False)
        self.pop_xform()

    def _build_bucket_obj(self, bucket: str, bm: bmesh.types.BMesh, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for slot_name in STREETSCAPE_SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg = STREETSCAPE_BUCKETS[bucket]
        if b_width > 0.0 and b_segs > 0:
            bev = obj.modifiers.new("Bevel", "BEVEL")
            bev.width = b_width
            bev.segments = b_segs
            bev.limit_method = "ANGLE"
            bev.angle_limit = math.radians(angle_deg)
            bev.harden_normals = False
            bev.use_clamp_overlap = True

        dg = bpy.context.evaluated_depsgraph_get()
        eval_obj = obj.evaluated_get(dg)
        eval_mesh = bpy.data.meshes.new_from_object(eval_obj)
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh)

        bm_uv = bmesh.new()
        bm_uv.from_mesh(eval_mesh)
        uv_layer = bm_uv.loops.layers.uv.verify()
        for f in bm_uv.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for lp in f.loops:
                co = lp.vert.co
                if az >= ax and az >= ay:
                    lp[uv_layer].uv = (co.x * 0.5, co.y * 0.5)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * 0.5, co.z * 0.5)
                else:
                    lp[uv_layer].uv = (co.x * 0.5, co.z * 0.5)
        bm_uv.to_mesh(eval_mesh)
        bm_uv.free()

        eval_mesh.polygons.foreach_set("use_smooth", [True] * len(eval_mesh.polygons))
        sharp_deg = angle_deg if b_width == 0.0 else max(angle_deg, 42.0)
        if hasattr(eval_mesh, "set_sharp_from_angle"):
            eval_mesh.set_sharp_from_angle(angle=math.radians(sharp_deg))

        out_obj = bpy.data.objects.new(f"{self.name}_{bucket}", eval_mesh)
        bpy.context.scene.collection.objects.link(out_obj)

        if bucket not in ("raw", "smooth"):
            try:
                wn = out_obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
                wn.keep_sharp = True
                wn.weight = 65
                wn.mode = "FACE_AREA"
                bpy.ops.object.select_all(action="DESELECT")
                out_obj.select_set(True)
                bpy.context.view_layer.objects.active = out_obj
                bpy.ops.object.modifier_apply(modifier=wn.name)
            except Exception:
                pass

        return out_obj

    def _build_atlas_obj(self, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Object | None:
        if not self.atlas_quads:
            return None
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.verify()
        for pts, mat, (u0, v0, u1, v1) in self.atlas_quads:
            vs = [bm.verts.new(Vector(p)) for p in pts]
            try:
                f = bm.faces.new(vs)
                f.material_index = STREETSCAPE_SLOT_IDX[mat]
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_atlas")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in STREETSCAPE_SLOTS:
            mesh.materials.append(theme_mats[slot_name])
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def finish(self, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
        bucket_objs: list[bpy.types.Object] = []
        for bucket in sorted(self.buckets.keys()):
            bm = self.buckets[bucket]
            if len(bm.verts) == 0:
                bm.free()
                continue
            bucket_objs.append(self._build_bucket_obj(bucket, bm, theme_mats))
        self.buckets.clear()

        atlas_obj = self._build_atlas_obj(theme_mats)
        if atlas_obj is not None:
            bucket_objs.append(atlas_obj)

        if not bucket_objs:
            raise RuntimeError(f"StreetscapeMicroBuilder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()

        joined = bpy.context.view_layer.objects.active
        mesh = joined.data

        orig_mat_indices = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", orig_mat_indices)
        used_indices = sorted(set(orig_mat_indices))
        remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
        slot_keys = [STREETSCAPE_SLOTS[i] for i in used_indices]

        mesh.materials.clear()
        for sk in slot_keys:
            mesh.materials.append(theme_mats[sk])
        mesh.polygons.foreach_set("material_index", [remap[i] for i in orig_mat_indices])
        mesh["mk_slot_keys"] = json.dumps(slot_keys)

        old_same = bpy.data.meshes.get(self.name)
        if old_same is not None and old_same != mesh:
            old_same.name = f"{self.name}_old"
        mesh.name = self.name
        mesh.use_fake_user = True
        mesh.calc_loop_triangles()

        bpy.data.objects.remove(joined, do_unlink=True)
        return mesh


# ===========================================================================
# GROUP 1 — PLAZA LIFE, SEATING, DINING & LIGHTING (Parts 1 - 8)
# ===========================================================================

def build_mkst_solar_shade_pergola_6m(b: StreetscapeMicroBuilder) -> None:
    """1. Tier-3 AAA Cantilevered 6m architectural timber-slat & photovoltaic solar shade pergola (100% opaque Nanite)."""
    # Twin beveled travertine & basalt anchor plinths along rear spine (Y=+1.15, X=±2.30, Z=0.0..0.34)
    for sx in (-2.30, 2.30):
        b.chamfer_box((sx, 1.15, 0.14), (0.96, 0.92, 0.28), cut=0.08, mat="mkst_travertine_stone", bucket="heavy")
        b.chamfer_box((sx, 1.15, 0.30), (0.64, 0.60, 0.06), cut=0.05, mat="mkst_basalt_curb_slate", bucket="mech")
        # Tier-3 machined deck anchor flange w/ radial gussets & 8-bolt circle seating column base
        t3.add_machined_anchor_flange(
            b, center=(sx, 1.15, 0.32), outer_r=0.28, inner_r=0.15, height=0.075,
            bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="brass",
            palette=_MKST_T3_PALETTE,
        )
        # Front & rear recessed hex-bolt plinth anchor inspection plates
        for sy_p, rot_x in ((-0.462, math.pi * 0.5), (0.462, -math.pi * 0.5)):
            t3.add_recessed_hex_bolt_plate(
                b, center=(sx, 1.15 + sy_p, 0.14), width=0.34, height=0.16, thick=0.016,
                cols=3, rows=2, bolt_r=0.009, rot=(rot_x, 0.0, 0.0),
                plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
            )
        # Sculpted tapered rear titanium-and-bronze cantilever spine column (rising to Z=3.32)
        col_prof = [(-0.20, 0.32), (0.20, 0.32), (0.26, 2.95), (0.34, 3.32), (-0.32, 3.32), (-0.22, 2.80)]
        b.extrude_poly(col_prof, 0.32, axis="X", center=(sx, 1.15, 0.0), mat="mkst_anodized_bronze", bucket="plate")
        b.box((sx, 0.93, 1.65), (0.12, 0.04, 2.35), "mkst_titanium_champagne", bucket="mech")
        b.box((sx, 0.905, 1.65), (0.032, 0.016, 2.18), "mkst_emissive_warm_led", bucket="raw")
        # Aerospace rivet seam strips + bolted structural splice plates along column flanks
        for side_x in (-1.0, 1.0):
            t3.add_rivet_seam_strip(
                b, p0=(sx + side_x * 0.162, 1.15, 0.44), p1=(sx + side_x * 0.162, 1.15, 2.86),
                width=0.064, thick=0.010, pitch=0.16, rivet_r=0.006,
                up=(side_x, 0.0, 0.0), strip_mat="frame", groove_mat="dark", rivet_mat="brass",
                palette=_MKST_T3_PALETTE,
            )
            t3.add_recessed_hex_bolt_plate(
                b, center=(sx + side_x * 0.162, 1.15, 1.68), width=0.22, height=0.28, thick=0.014,
                cols=2, rows=3, bolt_r=0.008, rot=(0.0, side_x * math.pi * 0.5, 0.0),
                plate_mat="frame", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
            )
        # Sweeping cantilevered L-roof structural arm projecting forward from Y=+1.40 to Y=-1.45!
        arm_prof = [
            (1.42, 3.36), (1.42, 2.92), (0.85, 2.86), (-0.45, 3.04),
            (-1.52, 3.22), (-1.58, 3.32), (-1.45, 3.42), (1.35, 3.44),
        ]
        b.extrude_poly(arm_prof, 0.22, axis="X", center=(sx, 0.0, 0.0), mat="mkst_titanium_champagne", bucket="plate")
        # Twin structural gusset brackets reinforcing column base & cantilever arm throat!
        t3.add_gusset_bracket_rib(
            b, center=(sx, 0.96, 2.54), length=0.42, height=0.36, thick=0.028, flange_w=0.088,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="gunmetal", flange_mat="frame", bolt_mat="brass", palette=_MKST_T3_PALETTE,
        )
        t3.add_gusset_bracket_rib(
            b, center=(sx, 0.95, 0.34), length=0.30, height=0.34, thick=0.024, flange_w=0.082,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="gunmetal", flange_mat="frame", bolt_mat="brass", palette=_MKST_T3_PALETTE,
        )
        # Diagonal knee brace clevis strut + Tier-3 tension tie-rod w/ turnbuckle & brass grommet!
        b.beam((sx, 0.98, 2.28), (sx, 0.05, 3.02), 0.11, 0.11, "mkst_anodized_bronze", bucket="mech")
        b.hex_bolt((sx + 0.12, 0.98, 2.30), rot=(0.0, math.pi * 0.5, 0.0), radius=0.022, mat="mkst_brushed_brass")
        b.hex_bolt((sx - 0.12, 0.98, 2.30), rot=(0.0, -math.pi * 0.5, 0.0), radius=0.022, mat="mkst_brushed_brass")
        for off_x in (-0.16, 0.16):
            t3.add_awning_tension_strut_and_grommet(
                b, p_wall=(sx + off_x, 0.96, 2.68), p_edge=(sx + off_x, -1.16, 3.22),
                strut_r=0.015, wire_r=0.005, mat="gunmetal", hardware_mat="chrome",
                grommet_mat="brass", bracket_mat="dark", palette=_MKST_T3_PALETTE,
            )
        # Rear solar inverter NEMA cable-gland junction box, cooling fin heatsink & braided power conduit!
        t3.add_cable_gland_junction_box(
            b, center=(sx, 1.44, 1.42), width=0.28, height=0.26, depth=0.11,
            glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi),
            box_mat="frame", lid_mat="gunmetal", gasket_mat="rubber", gland_mat="chrome",
            led_mat="emi_cyan", palette=_MKST_T3_PALETTE,
        )
        t3.add_cooling_fin_heatsink_block(
            b, center=(sx, 1.42, 1.94), width=0.28, depth=0.10, height=0.34,
            fin_count=10, rot=(0.0, 0.0, math.pi),
            fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
            palette=_MKST_T3_PALETTE,
        )
        t3.add_braided_hose_loom(
            b, p0=(sx, 1.42, 1.56), p1=(sx + (0.08 if sx > 0 else -0.08), 1.48, 2.15),
            p2=(sx + (0.06 if sx > 0 else -0.06), 1.46, 2.75), p3=(sx, 1.38, 3.16),
            radius=0.015, strands=2, segs=18, ring_segs=10, n_clamps=3,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
            palette=_MKST_T3_PALETTE,
        )

    # Rear vertical cedar-slat architectural privacy & wind-baffle screen between columns (X=-2.05..+2.05)
    b.chamfer_box((0.0, 1.18, 0.12), (3.85, 0.44, 0.24), cut=0.04, mat="mkst_travertine_stone", bucket="heavy")
    t3.add_architectural_coping_drip_trim(
        b, center=(0.0, 1.18, 0.26), length=3.88, width=0.46, height=0.075, joints=3,
        coping_mat="concrete", trim_mat="gunmetal", drip_mat="dark", cleat_mat="brass",
        palette=_MKST_T3_PALETTE,
    )
    # Integrated rear sidewalk bullnose cedar bench ledge recessed flush along front of rear plinth (Y=+0.76)
    t3.add_bullnose_slat_bench_deck(
        b, center=(0.0, 0.80, 0.44), length=3.40, depth=0.44, thick=0.056, slat_count=5,
        slat_mat="wood", rail_mat="gunmetal", bolt_mat="brass", spacer_mat="dark",
        palette=_MKST_T3_PALETTE,
    )
    for lx in (-1.36, 0.0, 1.36):
        t3.add_cantilever_desk_leg_frame(
            b, center=(lx, 0.82, 0.0), depth=0.42, height=0.42, width=0.056, foot_len=0.44,
            leg_mat="gunmetal", gusset_mat="frame", pad_mat="rubber", bolt_mat="brass",
            palette=_MKST_T3_PALETTE,
        )
    b.box((0.0, 1.18, 2.88), (4.20, 0.14, 0.12), "mkst_anodized_bronze", bucket="mech")
    b.box((0.0, 1.18, 0.34), (4.20, 0.14, 0.10), "mkst_anodized_bronze", bucket="mech")
    for si in range(17):
        lx = -1.92 + si * 0.24
        if abs(lx) < 0.56:
            continue
        b.box((lx, 1.18, 1.60), (0.065, 0.11, 2.46), "mkst_cedar_slat_wood", bucket="mech", rot=(0.0, 0.0, math.radians(18.0)))
        for pz in (0.42, 2.80):
            b.cylinder((lx, 1.18, pz), 0.016, 0.04, "mkst_brushed_brass", segs=10, bucket="fine")
    # OPAQUE architectural acoustic louver & backlit emblem baffle core (REPLACES mkst_smoked_glass!)
    b.chamfer_box((0.0, 1.18, 1.60), (1.16, 0.11, 2.44), cut=0.025, mat="mkst_anodized_bronze", bucket="plate")
    for sy_f, rot_z in ((-0.048, 0.0), (0.048, math.pi)):
        t3.add_angled_louver_vent_grille(
            b, center=(0.0, 1.18 + sy_f, 1.12), width=0.96, height=0.82, depth=0.055,
            blade_count=9, angle_deg=26.0, rot=(0.0, 0.0, rot_z),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="brass",
            palette=_MKST_T3_PALETTE,
        )
        t3.add_angled_louver_vent_grille(
            b, center=(0.0, 1.18 + sy_f, 2.12), width=0.96, height=0.82, depth=0.055,
            blade_count=9, angle_deg=26.0, rot=(0.0, 0.0, rot_z),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="brass",
            palette=_MKST_T3_PALETTE,
        )
    b.box((0.0, 1.18, 1.62), (1.02, 0.135, 0.12), "mkst_titanium_champagne", bucket="mech")
    for sy_e in (-0.072, 0.072):
        b.box((0.0, 1.18 + sy_e, 1.62), (0.86, 0.012, 0.032), "mkst_emissive_warm_led", bucket="raw")

    # Longitudinal front & rear fascia headers + 2 intermediate titanium purlins + aerospace rivet seam strips!
    b.chamfer_box((0.0, -1.52, 3.30), (6.00, 0.18, 0.18), cut=0.03, mat="mkst_anodized_bronze", bucket="plate")
    b.chamfer_box((0.0,  1.38, 3.30), (6.00, 0.20, 0.24), cut=0.03, mat="mkst_anodized_bronze", bucket="plate")
    t3.add_rivet_seam_strip(
        b, p0=(-2.94, -1.615, 3.30), p1=(2.94, -1.615, 3.30),
        width=0.072, thick=0.010, pitch=0.22, rivet_r=0.006,
        up=(0.0, -1.0, 0.0), strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        palette=_MKST_T3_PALETTE,
    )
    t3.add_rivet_seam_strip(
        b, p0=(-2.94, 1.485, 3.30), p1=(2.94, 1.485, 3.30),
        width=0.072, thick=0.010, pitch=0.22, rivet_r=0.006,
        up=(0.0, 1.0, 0.0), strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        palette=_MKST_T3_PALETTE,
    )
    for py, pz in ((-0.60, 3.22), (0.35, 3.16)):
        b.box((0.0, py, pz), (5.88, 0.10, 0.14), "mkst_titanium_champagne", bucket="mech")
        b.box((0.0, py, pz - 0.075), (5.64, 0.042, 0.018), "mkst_emissive_warm_led", bucket="raw")
    # End fascia caps closing canopy cleanly w/ corner bolt plates
    for sx in (-2.96, 2.96):
        b.box((sx, -0.08, 3.28), (0.10, 2.94, 0.16), "mkst_anodized_bronze", bucket="plate")
        b.box((sx, -0.08, 3.18), (0.04, 2.74, 0.02), "mkst_brushed_brass", bucket="fine")
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx + (0.052 if sx > 0 else -0.052), -0.08, 3.28), width=0.26, height=0.12, thick=0.012,
            cols=2, rows=2, bolt_r=0.007, rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0),
            plate_mat="frame", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
        )

    # 20 angled warm cedar timber sun-shade louvers across the 6.0m span w/ machined brass end pivot pins
    for li in range(20):
        lx = -2.72 + li * (5.44 / 19.0)
        b.chamfer_box((lx, -0.10, 3.18), (0.052, 2.74, 0.125), cut=0.008, mat="mkst_cedar_slat_wood", bucket="mech", rot=(0.0, math.radians(14.0), 0.0))
        for sy_p in (-1.42, 1.24):
            b.cylinder((lx, sy_p, 3.18), 0.012, 0.045, "mkst_brushed_brass", segs=8, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))

    # 4 tilted 100% OPAQUE photovoltaic collector cell bays crowning the upper roof frame (Z=3.34..3.54, ZERO _glass slot!)
    for pi in range(4):
        px = -2.14 + pi * 1.425
        b.push_xform(Matrix.Translation(Vector((px, -0.06, 3.44))) @ Matrix.Rotation(math.radians(6.0), 4, "X"))
        b.chamfer_box((0.0, 0.0, 0.0), (1.32, 2.68, 0.052), cut=0.012, mat="mkst_titanium_champagne", bucket="mech")
        b.box((0.0, 0.0, 0.012), (1.24, 2.58, 0.022), "mkst_basalt_curb_slate", bucket="fine")
        # 2x4 beveled opaque cobalt-silicon solar wafer tiles + crisp brushed-brass busbar traces!
        for cx in (-0.30, 0.30):
            for cy_i in range(4):
                cy = -0.92 + cy_i * 0.613
                b.chamfer_box((cx, cy, 0.024), (0.55, 0.56, 0.014), cut=0.006, mat="mk_accent_blue", bucket="fine")
        for my in (-0.61, 0.0, 0.61):
            b.box((0.0, my, 0.032), (1.24, 0.024, 0.012), "mkst_brushed_brass", bucket="fine")
        b.box((0.0, 0.0, 0.032), (0.026, 2.56, 0.012), "mkst_brushed_brass", bucket="fine")
        # Corner hold-down frame clamp bolts
        for cx_b in (-0.61, 0.61):
            for cy_b in (-1.28, 1.28):
                b.hex_bolt((cx_b, cy_b, 0.028), radius=0.009, height=0.008, mat="mk_chrome", washer=False)
        b.pop_xform()

    # 6 recessed architectural circular downlight pods w/ baffled brass trim rings under canopy
    for dx in (-2.05, 0.0, 2.05):
        for dy in (-0.98, 0.06):
            b.ring((dx, dy, 3.10), 0.102, 0.070, 0.042, "mkst_brushed_brass", segs=20, bucket="fine")
            b.ring((dx, dy, 3.095), 0.068, 0.052, 0.024, "mkst_basalt_curb_slate", segs=16, bucket="fine")
            b.cylinder((dx, dy, 3.098), 0.052, 0.014, "mkst_emissive_warm_led", segs=16, bucket="raw")


def build_mkst_cafe_bistro_patio_set_3m(b: StreetscapeMicroBuilder) -> None:
    """2. Tier-3 AAA outdoor cafe bistro table, 4 tufted chairs, Fresnel brass lantern & louvered wind-screen (ZERO glass)."""
    # Central sculpted outdoor bistro table (base at Z=0, tabletop Z=0.76)
    b.cylinder((0.0, -0.22, 0.025), 0.44, 0.05, "mkst_basalt_curb_slate", segs=28, bucket="heavy")
    b.ring((0.0, -0.22, 0.055), 0.40, 0.34, 0.022, "mkst_brushed_brass", segs=28, bucket="fine")
    # Tier-3 machined pedestal anchor flange bolted cleanly to the basalt disk
    t3.add_machined_anchor_flange(
        b, center=(0.0, -0.22, 0.050), outer_r=0.31, inner_r=0.14, height=0.064,
        bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="brass",
        palette=_MKST_T3_PALETTE,
    )
    # Flared fluted architectural anodized-bronze central pedestal column + 6 radial titanium ribs
    ped_prof = [(0.26, 0.05), (0.14, 0.16), (0.095, 0.42), (0.13, 0.68), (0.28, 0.73), (0.02, 0.73)]
    b.lathe(ped_prof, center=(0.0, -0.22, 0.0), segs=24, mat="mkst_anodized_bronze", bucket="smooth", closed=False)
    for fi in range(6):
        a = fi * math.pi / 3.0
        b.beam((math.cos(a) * 0.22, -0.22 + math.sin(a) * 0.22, 0.08),
               (math.cos(a) * 0.42, -0.22 + math.sin(a) * 0.42, 0.72), 0.024, 0.030, "mkst_titanium_champagne", bucket="fine")
        # Under-table forged radial gusset knees supporting the octagonal tabletop
        t3.add_gusset_bracket_rib(
            b, center=(math.cos(a) * 0.12, -0.22 + math.sin(a) * 0.12, 0.56),
            length=0.22, height=0.16, thick=0.016, flange_w=0.042, lightening_holes=1,
            rot=(0.0, 0.0, a), mat="gunmetal", flange_mat="frame", bolt_mat="brass",
            palette=_MKST_T3_PALETTE,
        )

    # Chamfered octagonal warm walnut & honed-travertine inlaid bistro tabletop (1.38 x 1.18m)
    b.chamfer_box((0.0, -0.22, 0.755), (1.38, 1.18, 0.052), cut=0.22, mat="mkst_walnut_accent_wood", bucket="plate")
    b.chamfer_box((0.0, -0.22, 0.784), (1.16, 0.96, 0.014), cut=0.18, mat="mkst_travertine_stone", bucket="mech")
    b.chamfer_box((0.0, -0.22, 0.755), (1.41, 1.21, 0.020), cut=0.23, mat="mkst_brushed_brass", bucket="fine")
    # Decorative perimeter rivet studs along the brass table edge band
    for sx in (-0.42, 0.0, 0.42):
        for sy_e in (-0.825, 0.385):
            b.sphere((sx, sy_e, 0.755), 0.008, "mk_chrome", u_segs=8, v_segs=6)
    # Inductive cup-warmer glowing rings inlaid on tabletop w/ recessed dark basalt coaster pads
    for cx, cy in ((-0.36, -0.44), (0.36, -0.44), (-0.36, 0.02), (0.36, 0.02)):
        b.cylinder((cx, cy, 0.791), 0.062, 0.006, "mkst_basalt_curb_slate", segs=18, bucket="fine")
        b.ring((cx, cy, 0.794), 0.072, 0.058, 0.008, "mkst_emissive_warm_led", segs=20, bucket="raw")

    # Tabletop centerpiece: 100% OPAQUE Tier-3 Fresnel architectural brass bistro lantern (ZERO clear_glass!)
    lx, ly, lz = 0.0, -0.22, 0.792
    t3.add_fresnel_strobe_beacon(
        b, center=(lx, ly, lz), radius=0.095, height=0.275, guard_posts=4,
        base_mat="gunmetal", cage_mat="brass", reflector_mat="chrome", emitter_mat="emi_warm",
        palette=_MKST_T3_PALETTE,
    )
    # Ceramic espresso cups w/ saucers, swept handles & brass spoons + OPAQUE hammered champagne-titanium pastry cloche!
    for cx, cy in ((-0.36, -0.44), (0.36, 0.02)):
        b.cylinder((cx, cy, lz + 0.006), 0.066, 0.010, "mkst_civic_ceramic_white", segs=18, bucket="smooth")
        b.ring((cx, cy, lz + 0.012), 0.066, 0.058, 0.005, "mkst_brushed_brass", segs=18, bucket="fine")
        b.cylinder((cx, cy, lz + 0.048), 0.036, 0.082, "mkst_civic_ceramic_white", segs=16, bucket="smooth", r_top=0.044)
        b.cylinder((cx, cy, lz + 0.086), 0.036, 0.008, "mkst_walnut_accent_wood", segs=14, bucket="raw")
        b.ring((cx + 0.042, cy, lz + 0.052), 0.022, 0.014, 0.008, "mkst_civic_ceramic_white", segs=12, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    # Opaque hammered titanium-and-brass pastry cloche dome on stepped brass salver (ZERO clear_glass!)
    b.cylinder((0.32, -0.42, lz + 0.010), 0.125, 0.016, "mkst_brushed_brass", segs=22, bucket="fine")
    cloche_prof = [
        (0.104, lz + 0.018), (0.104, lz + 0.038), (0.096, lz + 0.082),
        (0.072, lz + 0.118), (0.034, lz + 0.138), (0.012, lz + 0.142),
    ]
    b.lathe(cloche_prof, center=(0.32, -0.42, 0.0), segs=22, mat="mkst_titanium_champagne", bucket="smooth", closed=False)
    b.ring((0.32, -0.42, lz + 0.044), 0.107, 0.098, 0.012, "mkst_brushed_brass", segs=22, bucket="fine")
    b.sphere((0.32, -0.42, lz + 0.152), 0.018, "mkst_brushed_brass", u_segs=12, v_segs=8)
    # Compact slanted tabletop digital cafe ordering tablet (-0.34, +0.02)
    t3.add_recessed_mfd_bezel_screen(
        b, center=(-0.34, 0.02, lz + 0.072), width=0.18, height=0.13, depth=0.028,
        tile="weather_atmo", hood_depth=0.012, rot=(math.radians(-32.0), 0.0, math.radians(-24.0)),
        bezel_mat="gunmetal", recess_mat="dark", key_mat="brass", led_mat="emi_warm",
        palette=_MKST_T3_PALETTE,
    )

    # 4 Tier-3 sculpted sci-fi outdoor cafe chairs arranged naturally around the table!
    b.bistro_chair((-0.86, -0.28, 0.0), yaw=math.radians(82.0))
    b.bistro_chair(( 0.86, -0.16, 0.0), yaw=math.radians(-98.0))
    b.bistro_chair((-0.18, -1.04, 0.0), yaw=math.radians(174.0))
    b.bistro_chair(( 0.20,  0.54, 0.0), yaw=math.radians(-8.0))

    # Rear architectural travertine & louvered-bronze patio wind-screen planter divider (Y=+1.16, ZERO smoked_glass!)
    b.chamfer_box((0.0, 1.16, 0.28), (3.12, 0.44, 0.56), cut=0.06, mat="mkst_travertine_stone", bucket="heavy")
    t3.add_architectural_coping_drip_trim(
        b, center=(0.0, 1.16, 0.57), length=3.16, width=0.46, height=0.055, joints=3,
        coping_mat="dark", trim_mat="brass", drip_mat="dark", cleat_mat="chrome",
        palette=_MKST_T3_PALETTE,
    )
    b.box((0.0, 0.935, 0.06), (2.90, 0.02, 0.028), "mkst_emissive_warm_led", bucket="raw")
    # Front plinth bolted brass service hatches + rear hidden electrical junction box feeding LEDs
    for hx in (-1.02, 0.0, 1.02):
        t3.add_recessed_hex_bolt_plate(
            b, center=(hx, 0.938, 0.28), width=0.32, height=0.22, thick=0.014,
            cols=3, rows=2, bolt_r=0.008, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
        )
    t3.add_cable_gland_junction_box(
        b, center=(0.95, 1.385, 0.28), width=0.22, height=0.18, depth=0.075,
        glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi),
        box_mat="frame", lid_mat="gunmetal", gasket_mat="rubber", gland_mat="chrome",
        led_mat="emi_warm", palette=_MKST_T3_PALETTE,
    )
    # 4 brushed-bronze vertical wind-screen mullions w/ corner gussets + OPAQUE louvered acoustic privacy bays!
    for px in (-1.46, -0.50, 0.50, 1.46):
        b.chamfer_box((px, 1.24, 1.06), (0.07, 0.08, 1.02), cut=0.015, mat="mkst_anodized_bronze", bucket="mech")
        b.box((px, 1.24, 0.60), (0.11, 0.12, 0.04), "mkst_brushed_brass", bucket="fine")
        t3.add_gusset_bracket_rib(
            b, center=(px, 1.20, 0.61), length=0.14, height=0.16, thick=0.014, flange_w=0.042,
            lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="gunmetal", flange_mat="brass", bolt_mat="chrome", palette=_MKST_T3_PALETTE,
        )
    # 3 opaque architectural acoustic louver screens (REPLACES mkst_smoked_glass!)
    for gx, gw in ((-0.98, 0.88), (0.0, 0.90), (0.98, 0.88)):
        t3.add_angled_louver_vent_grille(
            b, center=(gx, 1.24, 1.08), width=gw, height=0.86, depth=0.055,
            blade_count=10, angle_deg=24.0, frame_mat="gunmetal", blade_mat="wood",
            plenum_mat="dark", bolt_mat="brass", palette=_MKST_T3_PALETTE,
        )
        # Decorative horizontal brushed-brass mid-rail medallion across each privacy bay
        b.chamfer_box((gx, 1.24, 1.08), (gw * 0.96, 0.068, 0.042), cut=0.006, mat="mkst_brushed_brass", bucket="fine")
    b.chamfer_box((0.0, 1.24, 1.58), (3.08, 0.11, 0.055), cut=0.015, mat="mkst_cedar_slat_wood", bucket="mech")
    b.box((0.0, 1.19, 1.55), (2.92, 0.02, 0.018), "mkst_emissive_warm_led", bucket="raw")
    # Soil & denser ornamental greenery along the front lip of the wind-screen trough
    b.box((0.0, 1.06, 0.52), (2.84, 0.20, 0.08), "mkst_garden_soil", bucket="raw")
    for ox in (-1.10, -0.36, 0.36, 1.10):
        b.ornamental_shrub_clump((ox, 1.06, 0.56), radius=0.22, height=0.31, n_leaves=22, seed=ox * 1.9)


def build_mkst_terraced_amphitheater_bench_6m(b: StreetscapeMicroBuilder) -> None:
    """3. Tier-3 AAA stepped monolithic 6m travertine & cedar plaza amphitheater bench (SmartObject parity 5.98x2.28x1.58m)."""
    # Ground basalt shadow reveal base plinth (Z=0..0.08)
    b.chamfer_box((0.0, 0.0, 0.04), (5.88, 2.08, 0.08), cut=0.14, mat="mkst_basalt_curb_slate", bucket="heavy")

    # Tier 1 front monolithic travertine bench (Z=0.08..0.46, Y=-1.04..-0.24, X=-2.96..+1.82)
    b.chamfer_box((-0.58, -0.64, 0.27), (4.76, 0.80, 0.38), cut=0.10, mat="mkst_travertine_stone", bucket="heavy")
    # Recessed glowing warm LED cove strip tucked cleanly beneath Tier-1 lip!
    b.box((-0.58, -1.03, 0.11), (4.48, 0.024, 0.026), "mkst_emissive_warm_led", bucket="raw")
    # Recessed bolted bronze utility/irrigation inspection plates along front travertine riser (flush within Y >= -1.04)
    for hx in (-2.12, -0.58, 0.96):
        t3.add_recessed_hex_bolt_plate(
            b, center=(hx, -1.028, 0.27), width=0.38, height=0.18, thick=0.012,
            cols=3, rows=2, bolt_r=0.008, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
        )
    # Tier-3 bullnose oiled-cedar slatted seating inlay deck on Tier 1 (exact ergonomic seat pan Z=0.48..0.50!)
    t3.add_bullnose_slat_bench_deck(
        b, center=(-0.58, -0.66, 0.478), length=4.46, depth=0.64, thick=0.044, slat_count=6,
        slat_mat="wood", rail_mat="gunmetal", bolt_mat="brass", spacer_mat="dark",
        palette=_MKST_T3_PALETTE,
    )
    for ax in (-2.65, -0.60, 1.48):
        # Sculpted brushed-bronze armrest loop dividers with wireless charge puck & base flange
        b.bezier_hose(
            (ax, -0.92, 0.48), (ax, -0.94, 0.67), (ax, -0.36, 0.67), (ax, -0.34, 0.48),
            radius=0.018, segs=12, ring_segs=8, mat="mkst_anodized_bronze", clamp_mat="mkst_brushed_brass", n_clamps=0, add_fittings=False,
        )
        for ay in (-0.92, -0.34):
            b.ring((ax, ay, 0.502), 0.032, 0.018, 0.014, "mkst_brushed_brass", segs=12, bucket="fine")
        b.cylinder((ax + 0.16, -0.64, 0.502), 0.048, 0.012, "mkst_brushed_brass", segs=14, bucket="fine")
        b.ring((ax + 0.16, -0.64, 0.509), 0.036, 0.028, 0.006, "mkst_emissive_teal_holo", segs=14, bucket="raw")

    # Tier 2 upper amphitheater bench terrace (Z=0.46..0.90, Y=-0.26..+0.56, X=-2.96..+1.82)
    b.chamfer_box((-0.58, 0.16, 0.68), (4.76, 0.84, 0.44), cut=0.10, mat="mkst_travertine_stone", bucket="heavy")
    b.box((-0.58, -0.255, 0.505), (4.48, 0.024, 0.028), "mkst_emissive_warm_led", bucket="raw")
    t3.add_rivet_seam_strip(
        b, p0=(-2.80, -0.258, 0.68), p1=(1.64, -0.258, 0.68),
        width=0.044, thick=0.008, pitch=0.28, rivet_r=0.005,
        up=(0.0, -1.0, 0.0), strip_mat="gunmetal", groove_mat="dark", rivet_mat="brass",
        palette=_MKST_T3_PALETTE,
    )
    t3.add_bullnose_slat_bench_deck(
        b, center=(-0.58, 0.14, 0.918), length=4.46, depth=0.64, thick=0.044, slat_count=6,
        slat_mat="wood", rail_mat="gunmetal", bolt_mat="brass", spacer_mat="dark",
        palette=_MKST_T3_PALETTE,
    )

    # Tier 3 rear sculpted stone backrest coping wall (Z=0.90..1.34, Y=+0.58..+1.04)
    b.chamfer_box((-0.58, 0.80, 1.12), (4.76, 0.46, 0.44), cut=0.08, mat="mkst_travertine_stone", bucket="heavy")
    b.box((-0.58, 0.57, 0.945), (4.48, 0.024, 0.028), "mkst_emissive_warm_led", bucket="raw")
    # Architectural watershed coping drip trim crowning rear backrest stone wall
    t3.add_architectural_coping_drip_trim(
        b, center=(-0.58, 0.80, 1.352), length=4.68, width=0.44, height=0.042, joints=4,
        coping_mat="concrete", trim_mat="brass", drip_mat="dark", cleat_mat="chrome",
        palette=_MKST_T3_PALETTE,
    )
    # Angled ergonomic cedar backrest slats bolted to rear coping w/ Tier-3 gusset brackets
    for bi in range(4):
        bz = 1.00 + bi * 0.085
        b.box((-0.58, 0.53 + bi * 0.014, bz), (4.40, 0.036, 0.062), "mkst_cedar_slat_wood", bucket="mech", rot=(math.radians(-10.0), 0.0, 0.0))
    for rx in (-2.40, -1.18, 0.04, 1.24):
        b.box((rx, 0.57, 1.13), (0.048, 0.065, 0.36), "mkst_anodized_bronze", bucket="fine")
        t3.add_gusset_bracket_rib(
            b, center=(rx, 0.55, 0.95), length=0.14, height=0.16, thick=0.014, flange_w=0.044,
            lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="gunmetal", flange_mat="frame", bolt_mat="brass", palette=_MKST_T3_PALETTE,
        )

    # Integrated architectural stepped corner planter wing on +X end (X=+1.80..+2.98, Y=-1.04..+1.04)!
    b.chamfer_box((2.38, 0.0, 0.56), (1.18, 2.08, 0.96), cut=0.12, mat="mkst_travertine_stone", bucket="heavy")
    b.chamfer_box((2.38, 0.0, 1.06), (1.22, 2.12, 0.06), cut=0.12, mat="mkst_basalt_curb_slate", bucket="mech")
    t3.add_architectural_coping_drip_trim(
        b, center=(2.38, 0.0, 1.095), length=2.04, width=1.14, height=0.036, joints=2,
        rot=(0.0, 0.0, math.pi * 0.5), coping_mat="dark", trim_mat="brass", drip_mat="dark",
        cleat_mat="chrome", palette=_MKST_T3_PALETTE,
    )
    t3.add_recessed_hex_bolt_plate(
        b, center=(2.38, -1.035, 0.52), width=0.42, height=0.24, thick=0.012,
        cols=3, rows=2, bolt_r=0.008, rot=(math.pi * 0.5, 0.0, 0.0),
        plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
    )
    t3.add_cable_gland_junction_box(
        b, center=(2.38, 0.995, 0.44), width=0.26, height=0.22, depth=0.07,
        glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi),
        box_mat="frame", lid_mat="gunmetal", gasket_mat="rubber", gland_mat="chrome",
        led_mat="emi_warm", palette=_MKST_T3_PALETTE,
    )
    b.box((2.38, -1.04, 0.11), (0.94, 0.024, 0.026), "mkst_emissive_warm_led", bucket="raw")
    b.box((2.97, 0.0, 0.11), (0.024, 1.80, 0.026), "mkst_emissive_warm_led", bucket="raw")
    b.box((2.38, 0.0, 0.96), (0.96, 1.84, 0.16), "mkst_garden_soil", bucket="raw")
    # Lush sculpted ornamental shrubs + terracotta blossoms growing out of the integrated planter!
    b.ornamental_shrub_clump((2.38, -0.52, 1.02), radius=0.34, height=0.46, n_leaves=24, seed=0.4)
    b.ornamental_shrub_clump((2.38,  0.46, 1.02), radius=0.38, height=0.56, n_leaves=28, leaf_mat="mkst_foliage_maple", seed=2.2)


def build_mkst_tall_civic_streetlamp_7m(b: StreetscapeMicroBuilder) -> None:
    """4. Tier-3 AAA 7m chamfered twin-arm brushed-titanium boulevard streetlamp w/ telemetry pod & solar fin (ZERO glass)."""
    # Stepped chamfered basalt & titanium bolted anchor plinth (Z=0..1.18)
    b.chamfer_box((0.0, 0.0, 0.08), (0.72, 0.72, 0.16), cut=0.14, mat="mkst_basalt_curb_slate", bucket="heavy")
    # Heavy machined 12-bolt deck anchor flange w/ 6 radial structural gusset fins
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.0, 0.16), outer_r=0.32, inner_r=0.22, height=0.088,
        bolt_count=12, gusset_count=6, mat="gunmetal", gasket_mat="dark", bolt_mat="brass",
        palette=_MKST_T3_PALETTE,
    )
    # 4 cardinal structural plinth corner gussets buttressing pedestal onto basalt footing
    for gi in range(4):
        ga = gi * math.pi * 0.5 + math.pi * 0.25
        t3.add_gusset_bracket_rib(
            b, center=(math.cos(ga) * 0.20, math.sin(ga) * 0.20, 0.16),
            length=0.14, height=0.26, thick=0.020, flange_w=0.056, lightening_holes=1,
            rot=(0.0, 0.0, ga), mat="gunmetal", flange_mat="frame", bolt_mat="brass",
            palette=_MKST_T3_PALETTE,
        )
    # Tapered octagonal base pedestal housing w/ hinged maintenance door, compression latch & louver vent
    pts_b = [(math.cos(a) * 0.24, math.sin(a) * 0.24) for a in (i * math.pi / 4.0 + math.pi / 8.0 for i in range(8))]
    pts_t = [(math.cos(a) * 0.15, math.sin(a) * 0.15) for a in (i * math.pi / 4.0 + math.pi / 8.0 for i in range(8))]
    b.tapered_prism(pts_b, pts_t, 0.16, 1.18, mat="mkst_anodized_bronze", bucket="plate")
    b.chamfer_box((0.0, -0.19, 0.66), (0.18, 0.036, 0.48), cut=0.012, mat="mkst_titanium_champagne", bucket="mech")
    # Knuckle hinge on left edge + flush compression latch on right edge of service hatch!
    t3.add_hinge_knuckle_pin(
        b, center=(-0.095, -0.196, 0.66), length=0.34, leaf_w=0.036, leaf_t=0.009,
        knuckle_r=0.012, knuckles=5, rot=(0.0, 0.0, 0.0),
        mat="gunmetal", pin_mat="chrome", dark_mat="dark", palette=_MKST_T3_PALETTE,
    )
    t3.add_compression_latch_handle(
        b, center=(0.045, -0.208, 0.66), width=0.075, height=0.11, depth=0.022,
        housing_mat="dark", paddle_mat="brass", pin_mat="chrome", palette=_MKST_T3_PALETTE,
    )
    # Rear transformer cooling louver & side recessed civic serial plates on pedestal
    t3.add_angled_louver_vent_grille(
        b, center=(0.0, 0.195, 0.64), width=0.16, height=0.34, depth=0.032,
        blade_count=7, angle_deg=26.0, rot=(0.0, 0.0, math.pi),
        frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="brass",
        palette=_MKST_T3_PALETTE,
    )
    for side_x in (-1.0, 1.0):
        t3.add_recessed_hex_bolt_plate(
            b, center=(side_x * 0.192, 0.0, 0.64), width=0.15, height=0.28, thick=0.014,
            cols=2, rows=3, bolt_r=0.007, rot=(0.0, side_x * math.pi * 0.5, 0.0),
            plate_mat="frame", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
        )
    b.ring((0.0, 0.0, 1.18), 0.168, 0.148, 0.036, "mkst_emissive_teal_holo", segs=20, bucket="raw")
    # Eye-level municipal diagnostic RFID/keypad terminal at Z=1.48 on -Y face
    t3.add_keypad_access_terminal(
        b, center=(0.0, -0.148, 1.48), width=0.13, height=0.20, depth=0.042,
        housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic",
        scan_mat="emi_cyan", status_mat="emi_green", palette=_MKST_T3_PALETTE,
    )

    # Main tapered chamfered brushed-titanium boulevard mast rising smoothly from Z=1.18 to Z=6.62!
    pts_m0 = [(math.cos(a) * 0.14, math.sin(a) * 0.14) for a in (i * math.pi / 4.0 + math.pi / 8.0 for i in range(8))]
    pts_m1 = [(math.cos(a) * 0.085, math.sin(a) * 0.085) for a in (i * math.pi / 4.0 + math.pi / 8.0 for i in range(8))]
    b.tapered_prism(pts_m0, pts_m1, 1.18, 6.62, mat="mkst_titanium_champagne", bucket="plate")
    # 4 vertical aerospace rivet seam straps + bronze reveal flutes + bolted multi-piece expansion collars!
    for fi in range(4):
        a = fi * math.pi * 0.5
        ca, sa = math.cos(a), math.sin(a)
        b.beam((ca * 0.135, sa * 0.135, 1.24),
               (ca * 0.085, sa * 0.085, 6.48), 0.026, 0.026, "mkst_anodized_bronze", bucket="fine")
        t3.add_rivet_seam_strip(
            b, p0=(ca * 0.136, sa * 0.136, 1.35), p1=(ca * 0.092, sa * 0.092, 6.30),
            width=0.042, thick=0.008, pitch=0.30, rivet_r=0.005,
            up=(ca, sa, 0.0), strip_mat="gunmetal", groove_mat="dark", rivet_mat="brass",
            palette=_MKST_T3_PALETTE,
        )
    for cz, cr in ((2.20, 0.142), (3.15, 0.132), (4.30, 0.120), (5.50, 0.106)):
        b.ring((0.0, 0.0, cz), cr + 0.006, cr - 0.020, 0.068, "mkst_brushed_brass", segs=20, bucket="mech")
        b.ring((0.0, 0.0, cz + 0.038), cr + 0.002, cr - 0.018, 0.012, "mkst_basalt_curb_slate", segs=20, bucket="fine")
        for bi in range(6):
            ba = bi * math.pi / 3.0
            b.hex_bolt((math.cos(ba) * (cr + 0.006), math.sin(ba) * (cr + 0.006), cz),
                       rot=(0.0, math.pi * 0.5, ba), radius=0.008, height=0.007, mat="mk_chrome", washer=False)

    # Mid-height civic environmental/weather sensor & optical telemetry node (Z=3.55..4.20, -Y side, ZERO glass!)
    b.chamfer_box((0.0, -0.20, 3.84), (0.26, 0.24, 0.50), cut=0.045, mat="mkst_civic_ceramic_white", bucket="plate")
    t3.add_angled_louver_vent_grille(
        b, center=(0.0, -0.322, 3.92), width=0.17, height=0.22, depth=0.032,
        blade_count=6, angle_deg=24.0, frame_mat="gunmetal", blade_mat="frame",
        plenum_mat="dark", bolt_mat="brass", palette=_MKST_T3_PALETTE,
    )
    for side_x in (-1.0, 1.0):
        t3.add_angled_louver_vent_grille(
            b, center=(side_x * 0.132, -0.20, 3.88), width=0.14, height=0.20, depth=0.026,
            blade_count=5, angle_deg=26.0, rot=(0.0, 0.0, side_x * math.pi * 0.5),
            frame_mat="gunmetal", blade_mat="brass", plenum_mat="dark", bolt_mat="chrome",
            palette=_MKST_T3_PALETTE,
        )
    # OPAQUE machined optical telemetry turret lens (REPLACES mkst_smoked_glass sphere!)
    t3.add_holo_projector_emitter_lens(
        b, center=(0.0, -0.295, 3.66), radius=0.056, height=0.052,
        rot=(math.pi * 0.5, 0.0, 0.0), housing_mat="gunmetal", baffle_mat="dark",
        ring_mat="chrome", emitter_mat="emi_cyan", palette=_MKST_T3_PALETTE,
    )
    b.ring((0.0, -0.20, 4.10), 0.095, 0.075, 0.024, "mkst_emissive_teal_holo", segs=18, bucket="raw")
    b.cylinder((0.0, -0.20, 4.20), 0.012, 0.18, "mk_chrome", segs=12, bucket="smooth")
    # Weatherproof telemetry junction box on rear +Y side of mast + braided data umbilical looping cleanly to sensor pod
    t3.add_cable_gland_junction_box(
        b, center=(0.0, 0.16, 3.74), width=0.18, height=0.20, depth=0.08,
        glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi),
        box_mat="frame", lid_mat="gunmetal", gasket_mat="rubber", gland_mat="chrome",
        led_mat="emi_cyan", palette=_MKST_T3_PALETTE,
    )
    t3.add_braided_hose_loom(
        b, p0=(0.09, 0.15, 3.74), p1=(0.18, 0.08, 3.64), p2=(0.18, -0.10, 3.62), p3=(0.11, -0.18, 3.74),
        radius=0.012, strands=2, segs=14, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        palette=_MKST_T3_PALETTE,
    )

    # Sweeping asymmetric twin cantilevered luminaire arms (+X boulevard high arm at Z=6.42, -X walkway arm at Z=5.26)!
    for side, z_base, reach, z_head in ((1.0, 5.85, 1.56, 6.42), (-1.0, 4.82, 1.16, 5.26)):
        arm_pts = [
            Vector((0.0, 0.0, z_base)),
            Vector((side * reach * 0.36, 0.0, z_base + 0.36)),
            Vector((side * reach * 0.72, 0.0, z_head + 0.08)),
            Vector((side * reach, 0.0, z_head)),
        ]
        b.tapered_branch_sweep(arm_pts, [0.092, 0.072, 0.056, 0.044], ring_segs=16, mat="mkst_anodized_bronze", gnarl=0.0)
        b.beam((side * 0.08, 0.0, z_base - 0.24), (side * reach * 0.48, 0.0, z_base + 0.32), 0.044, 0.050, "mkst_titanium_champagne", bucket="mech")
        # Forged structural mast-to-arm gusset yoke & twin tension tie-struts w/ turnbuckles!
        t3.add_gusset_bracket_rib(
            b, center=(side * 0.09, 0.0, z_base - 0.26), length=0.34, height=0.28, thick=0.024, flange_w=0.072,
            lightening_holes=2, rot=(0.0, 0.0, 0.0 if side > 0 else math.pi),
            mat="gunmetal", flange_mat="frame", bolt_mat="brass", palette=_MKST_T3_PALETTE,
        )
        t3.add_awning_tension_strut_and_grommet(
            b, p_wall=(side * 0.09, 0.0, z_base + 0.56), p_edge=(side * (reach * 0.88), 0.0, z_head + 0.06),
            strut_r=0.014, wire_r=0.005, mat="frame", hardware_mat="chrome",
            grommet_mat="brass", bracket_mat="gunmetal", palette=_MKST_T3_PALETTE,
        )
        # Slim chamfered aerodynamic luminaire head w/ high-density cooling fin heatsink & OPAQUE brass louver optics!
        hx = side * (reach + 0.24)
        b.chamfer_box((hx, 0.0, z_head), (0.76, 0.34, 0.115), cut=0.06, mat="mkst_titanium_champagne", bucket="plate")
        b.chamfer_box((hx, 0.0, z_head + 0.062), (0.62, 0.24, 0.036), cut=0.04, mat="mkst_anodized_bronze", bucket="mech")
        t3.add_cooling_fin_heatsink_block(
            b, center=(hx, 0.0, z_head + 0.092), width=0.54, depth=0.058, height=0.22,
            fin_count=14, rot=(math.pi * 0.5, 0.0, 0.0),
            fin_mat="brass", base_mat="gunmetal", pipe_mat="copper", clamp_mat="chrome",
            palette=_MKST_T3_PALETTE,
        )
        # Bolted perimeter optical bezel + warm LED emitter + OPAQUE brushed-brass glare baffle ribs (ZERO clear_glass!)
        b.chamfer_box((hx, 0.0, z_head - 0.056), (0.62, 0.26, 0.024), cut=0.03, mat="mkst_anodized_bronze", bucket="fine")
        b.chamfer_box((hx, 0.0, z_head - 0.062), (0.56, 0.21, 0.018), cut=0.03, mat="mkst_emissive_warm_led", bucket="raw")
        for bi in range(8):
            bx = hx - 0.245 + bi * 0.070
            b.box((bx, 0.0, z_head - 0.073), (0.010, 0.20, 0.016), "mkst_brushed_brass", bucket="fine")
        for by in (-0.055, 0.055):
            b.box((hx, by, z_head - 0.073), (0.54, 0.010, 0.014), "mkst_brushed_brass", bucket="fine")
        for sx_b in (-0.28, 0.28):
            for sy_b in (-0.11, 0.11):
                b.hex_bolt((hx + sx_b, sy_b, z_head - 0.068), rot=(math.pi, 0.0, 0.0), radius=0.008, height=0.007, mat="mk_chrome", washer=False)

    # Angled 100% OPAQUE photovoltaic collector fin vane + compact crown Fresnel locator beacon (Z=6.62..7.04m, ZERO _glass!)
    b.cylinder((0.0, 0.0, 6.66), 0.118, 0.12, "mkst_anodized_bronze", segs=20, bucket="mech")
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.0, 6.62), outer_r=0.145, inner_r=0.088, height=0.052,
        bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="brass",
        palette=_MKST_T3_PALETTE,
    )
    b.push_xform(Matrix.Translation(Vector((0.0, 0.0, 6.84))) @ Matrix.Rotation(math.radians(24.0), 4, "X"))
    b.chamfer_box((0.0, 0.0, 0.0), (1.12, 0.62, 0.048), cut=0.04, mat="mkst_titanium_champagne", bucket="mech")
    b.box((0.0, 0.0, 0.012), (1.04, 0.54, 0.020), "mkst_basalt_curb_slate", bucket="fine")
    # 4x2 opaque beveled cobalt-silicon photovoltaic cells + brushed-brass busbar traces (ZERO _glass!)
    for ci in range(4):
        cx = -0.375 + ci * 0.250
        for cy in (-0.125, 0.125):
            b.chamfer_box((cx, cy, 0.022), (0.22, 0.22, 0.012), cut=0.005, mat="mk_accent_blue", bucket="fine")
    b.box((0.0, 0.0, 0.028), (1.02, 0.018, 0.010), "mkst_brushed_brass", bucket="fine")
    for ci in range(3):
        b.box((-0.25 + ci * 0.25, 0.0, 0.028), (0.016, 0.52, 0.010), "mkst_brushed_brass", bucket="fine")
    b.box((0.0, 0.0, -0.030), (0.48, 0.28, 0.038), "mkst_anodized_bronze", bucket="fine")
    b.pop_xform()
    # Low-profile Fresnel aviation/civic strobe beacon seated cleanly on the solar vane rear spine (Z <= 7.04)
    t3.add_fresnel_strobe_beacon(
        b, center=(0.0, 0.22, 6.89), radius=0.058, height=0.14, guard_posts=4,
        base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        palette=_MKST_T3_PALETTE,
    )


def build_mkst_low_path_bollard_cluster_4m(b: StreetscapeMicroBuilder) -> None:
    """5. Tier-3 AAA cluster of 4 angled stone-and-alloy knee-high path bollards w/ machined flanges & downward glow."""
    xs = (-1.62, -0.54, 0.54, 1.62)
    for idx, bx in enumerate(xs):
        b.push_xform(Matrix.Translation(Vector((bx, 0.0, 0.0))))
        # Grounded basalt collar plinth w/ Tier-3 machined deck anchor flange
        b.chamfer_box((0.0, 0.0, 0.04), (0.42, 0.42, 0.08), cut=0.08, mat="mkst_basalt_curb_slate", bucket="heavy")
        t3.add_machined_anchor_flange(
            b, center=(0.0, 0.0, 0.080), outer_r=0.185, inner_r=0.120, height=0.044,
            bolt_count=6, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="brass",
            palette=_MKST_T3_PALETTE,
        )

        # Angled architectural honed-travertine monolith body canted sleekly forward toward -Y!
        h = 0.94 + (idx % 2) * 0.06
        prof_yz = [
            (-0.14, 0.08), (0.14, 0.08),
            (0.16, h * 0.62), (0.11, h),
            (-0.08, h + 0.05), (-0.17, h * 0.72),
        ]
        b.extrude_poly(prof_yz, 0.28, axis="X", center=(0.0, 0.0, 0.0), mat="mkst_travertine_stone", bucket="plate")

        # Wrapping anodized-bronze architectural spine & protective light-hood visor
        hood_yz = [
            (0.08, 0.10), (0.175, 0.10),
            (0.195, h * 0.64), (0.135, h + 0.02),
            (-0.105, h + 0.075), (-0.155, h - 0.02),
            (-0.04, h - 0.01), (0.09, h * 0.60),
        ]
        b.extrude_poly(hood_yz, 0.31, axis="X", center=(0.0, 0.0, 0.0), mat="mkst_anodized_bronze", bucket="mech")

        # Tier-3 recessed downward walkway light louver grille facing -Y + warm LED reflector bar!
        b.box((0.0, -0.145, h * 0.72), (0.21, 0.05, 0.20), "mkst_basalt_curb_slate", bucket="fine")
        b.box((0.0, -0.156, h * 0.79), (0.17, 0.032, 0.038), "mkst_emissive_warm_led", bucket="raw")
        t3.add_angled_louver_vent_grille(
            b, center=(0.0, -0.162, h * 0.70), width=0.20, height=0.16, depth=0.032,
            blade_count=5, angle_deg=30.0, frame_mat="gunmetal", blade_mat="brass",
            plenum_mat="dark", bolt_mat="chrome", palette=_MKST_T3_PALETTE,
        )

        # Side aerospace rivet seam straps + rear recessed bolted maintenance access plate!
        for sx in (-1.0, 1.0):
            t3.add_rivet_seam_strip(
                b, p0=(sx * 0.154, 0.01, 0.18), p1=(sx * 0.154, 0.01, h * 0.80),
                width=0.038, thick=0.008, pitch=0.11, rivet_r=0.0045,
                up=(sx, 0.0, 0.0), strip_mat="frame", groove_mat="dark", rivet_mat="brass",
                palette=_MKST_T3_PALETTE,
            )
        t3.add_recessed_hex_bolt_plate(
            b, center=(0.0, 0.185, h * 0.44), width=0.18, height=0.24, thick=0.012,
            cols=2, rows=3, bolt_r=0.006, rot=(-math.pi * 0.5, 0.0, 0.0),
            plate_mat="frame", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
        )
        b.cylinder((0.0, -0.02, h + 0.04), 0.026, 0.016, "mkst_emissive_teal_holo", segs=12, bucket="raw")
        b.pop_xform()

    # Linking flush basalt walkway curb strip w/ recessed micro-drain grate inserts between bollards
    b.chamfer_box((0.0, 0.0, 0.015), (3.92, 0.46, 0.030), cut=0.05, mat="mkst_architectural_concrete", bucket="plate")
    for gx in (-1.08, 0.0, 1.08):
        t3.add_grated_trench_frame(
            b, center=(gx, 0.0, 0.018), length=0.58, width=0.24, depth=0.028, bar_pitch=0.048,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="brass",
            palette=_MKST_T3_PALETTE,
        )


def build_mkst_wall_alley_sconce_pair_2m(b: StreetscapeMicroBuilder) -> None:
    """6. Tier-3 AAA armored wall-mounted downward alley light sconces w/ Fresnel diffusers & heatsinks (ZERO glass)."""
    # Central Tier-3 NEMA cable-gland junction box & linking armored horizontal conduit raceway (back flush at Y=+0.18)
    t3.add_cable_gland_junction_box(
        b, center=(0.0, 0.11, 0.46), width=0.30, height=0.28, depth=0.14,
        glands_bottom=2, glands_side=2, box_mat="gunmetal", lid_mat="frame",
        gasket_mat="dark", gland_mat="brass", led_mat="emi_cyan",
        palette=_MKST_T3_PALETTE,
    )
    # Horizontal linking conduit pipe + machined wall saddle clamps
    b.tube((-0.72, 0.11, 0.46), (0.72, 0.11, 0.46), 0.024, "mkst_titanium_champagne", segs=12)
    for cx in (-0.36, 0.36):
        b.chamfer_box((cx, 0.125, 0.46), (0.075, 0.09, 0.095), cut=0.012, mat="mkst_anodized_bronze", bucket="fine")
        b.hex_bolt((cx, 0.08, 0.495), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.010, mat="mkst_brushed_brass")
        b.hex_bolt((cx, 0.08, 0.425), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.010, mat="mkst_brushed_brass")

    # Twin heavy armored downward alley sconces at X=-0.72 and X=+0.72 (facing -Y, ZERO clear_glass!)
    for sx in (-0.72, 0.72):
        b.push_xform(Matrix.Translation(Vector((sx, 0.0, 0.0))))
        # Heavy wall mounting escutcheon backplate w/ Tier-3 recessed hex bolt plates
        b.chamfer_box((0.0, 0.145, 0.46), (0.36, 0.07, 0.78), cut=0.045, mat="mkst_basalt_curb_slate", bucket="plate")
        t3.add_recessed_hex_bolt_plate(
            b, center=(0.0, 0.112, 0.18), width=0.28, height=0.14, thick=0.012,
            cols=2, rows=2, bolt_r=0.010, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
        )
        t3.add_recessed_hex_bolt_plate(
            b, center=(0.0, 0.112, 0.74), width=0.28, height=0.14, thick=0.012,
            cols=2, rows=2, bolt_r=0.010, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
        )
        # Cantilevered armored upper bracket & Tier-3 cooling-fin heatsink crown (Z <= 0.84)
        b.chamfer_box((0.0, -0.02, 0.67), (0.32, 0.34, 0.15), cut=0.04, mat="mkst_anodized_bronze", bucket="plate")
        t3.add_cooling_fin_heatsink_block(
            b, center=(0.0, -0.02, 0.785), width=0.28, depth=0.28, height=0.095,
            fin_count=9, fin_mat="frame", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
            palette=_MKST_T3_PALETTE,
        )
        # Sloped armored rain shroud hood angling downward
        hood_yz = [(-0.22, 0.52), (0.10, 0.52), (0.10, 0.72), (-0.18, 0.70), (-0.26, 0.58)]
        b.extrude_poly(hood_yz, 0.36, axis="X", center=(0.0, 0.0, 0.0), mat="mkst_titanium_champagne", bucket="plate")
        # 100% OPAQUE Tier-3 Fresnel caged warm LED optical diffuser (REPLACES mkst_clear_glass!)
        t3.add_fresnel_strobe_beacon(
            b, center=(0.0, -0.05, 0.22), radius=0.112, height=0.35, guard_posts=5,
            base_mat="gunmetal", cage_mat="brass", reflector_mat="chrome", emitter_mat="emi_warm",
            palette=_MKST_T3_PALETTE,
        )
        # Bottom machined armored reflector cap & lower support gusset arm
        b.cylinder((0.0, -0.05, 0.20), 0.128, 0.055, "mkst_anodized_bronze", segs=16, bucket="mech", r_top=0.105)
        b.beam((0.0, 0.11, 0.18), (0.0, -0.05, 0.20), 0.09, 0.045, "mkst_anodized_bronze", bucket="mech")
        t3.add_gusset_bracket_rib(
            b, center=(0.0, 0.08, 0.14), length=0.16, height=0.11, thick=0.016, flange_w=0.048,
            lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="gunmetal", flange_mat="frame", bolt_mat="brass", palette=_MKST_T3_PALETTE,
        )
        b.pop_xform()


def build_mkst_neighborhood_holo_map_kiosk_3m(b: StreetscapeMicroBuilder) -> None:
    """7. Tier-3 AAA Double-sided chamfered brushed-alloy neighborhood holo wayfinding kiosk (SmartObject parity 2.04x0.936x2.88m)."""
    # Stepped octagonal basalt & travertine foundation plinth w/ recessed teal edge glow & bolted anchor plates (Z=0..0.25)
    b.chamfer_box((0.0, 0.0, 0.09), (1.92, 0.86, 0.18), cut=0.14, mat="mkst_basalt_curb_slate", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.21), (1.72, 0.68, 0.08), cut=0.10, mat="mkst_travertine_stone", bucket="plate")
    for sy_p, rot_x in ((-0.432, math.pi * 0.5), (0.432, -math.pi * 0.5)):
        for hx in (-0.54, 0.54):
            t3.add_recessed_hex_bolt_plate(
                b, center=(hx, sy_p, 0.09), width=0.28, height=0.12, thick=0.012,
                cols=3, rows=2, bolt_r=0.007, rot=(rot_x, 0.0, 0.0),
                plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
            )
    for sy in (-0.345, 0.345):
        b.box((0.0, sy, 0.19), (1.44, 0.018, 0.022), "mkst_emissive_teal_holo", bucket="raw")
        t3.add_architectural_coping_drip_trim(
            b, center=(0.0, sy * 1.15, 0.165), length=1.60, width=0.085, height=0.042, joints=2,
            coping_mat="concrete", trim_mat="brass", drip_mat="dark", cleat_mat="chrome",
            palette=_MKST_T3_PALETTE,
        )

    # Twin sculpted side monolith titanium & arden-sage structural pillars (X=±0.78, Z=0.24..2.72)
    for sx in (-0.78, 0.78):
        out_s = 1.0 if sx > 0 else -1.0
        b.chamfer_box((sx, 0.0, 1.48), (0.24, 0.56, 2.48), cut=0.055, mat="mkst_titanium_champagne", bucket="plate")
        b.chamfer_box((sx, 0.0, 1.48), (0.26, 0.24, 2.28), cut=0.03, mat="mkst_arden_sage_panel", bucket="mech")
        # Vertical edge teal LED accent slits + flanking aerospace rivet seam strips (inside X <= ±1.02)
        b.box((sx + out_s * 0.134, 0.0, 1.48), (0.016, 0.042, 2.08), "mkst_emissive_teal_holo", bucket="raw")
        for sy_r in (-0.21, 0.21):
            t3.add_rivet_seam_strip(
                b, p0=(sx + out_s * 0.122, sy_r, 0.38), p1=(sx + out_s * 0.122, sy_r, 2.58),
                width=0.044, thick=0.008, pitch=0.16, rivet_r=0.005,
                up=(out_s, 0.0, 0.0), strip_mat="gunmetal", groove_mat="dark", rivet_mat="brass",
                palette=_MKST_T3_PALETTE,
            )
        # Side thermal intake louver vent + upper cooling-fin heatsink + citizen NFC/keypad call terminal!
        t3.add_angled_louver_vent_grille(
            b, center=(sx + out_s * 0.128, 0.0, 0.74), width=0.20, height=0.26, depth=0.032,
            blade_count=7, angle_deg=26.0, rot=(0.0, 0.0, math.pi * 0.5 if out_s > 0 else -math.pi * 0.5),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="brass",
            palette=_MKST_T3_PALETTE,
        )
        t3.add_keypad_access_terminal(
            b, center=(sx + out_s * 0.132, 0.0, 1.32), width=0.16, height=0.24, depth=0.042,
            rot=(0.0, 0.0, math.pi * 0.5 if out_s > 0 else -math.pi * 0.5),
            housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic",
            scan_mat="emi_cyan", status_mat="emi_green", palette=_MKST_T3_PALETTE,
        )
        t3.add_cooling_fin_heatsink_block(
            b, center=(sx + out_s * 0.128, 0.0, 2.12), width=0.22, depth=0.044, height=0.26,
            fin_count=10, rot=(0.0, 0.0, math.pi * 0.5 if out_s > 0 else -math.pi * 0.5),
            fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
            palette=_MKST_T3_PALETTE,
        )
        # Lower service access hatch w/ flush compression latch on front/back faces of pillars
        t3.add_compression_latch_handle(
            b, center=(sx, 0.282, 0.52), width=0.088, height=0.12, depth=0.022,
            rot=(0.0, 0.0, math.pi), housing_mat="dark", paddle_mat="brass", pin_mat="chrome",
            palette=_MKST_T3_PALETTE,
        )
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx, -0.282, 0.52), width=0.14, height=0.18, thick=0.012,
            cols=2, rows=2, bolt_r=0.006, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
        )
        # Cantilevered rain-visor gusset ribs bracing the top brow (strictly within Y: ±0.45, Z <= 2.68)
        for sy_g, rz_g in ((-0.26, -math.pi * 0.5), (0.26, math.pi * 0.5)):
            t3.add_gusset_bracket_rib(
                b, center=(sx, sy_g, 2.46), length=0.18, height=0.20, thick=0.018, flange_w=0.052,
                lightening_holes=1, rot=(0.0, 0.0, rz_g),
                mat="gunmetal", flange_mat="frame", bolt_mat="brass", palette=_MKST_T3_PALETTE,
            )

    # Solid central armored cabinet core backing EVERY display & sign (ZERO transparent floating quads!)
    b.chamfer_box((0.0, 0.0, 1.48), (1.36, 0.34, 2.42), cut=0.04, mat="mkst_basalt_curb_slate", bucket="plate")
    # Cantilevered architectural rain visor brow & holographic status crown bar (Z=2.66..2.88 exact!)
    b.chamfer_box((0.0, 0.0, 2.74), (2.04, 0.92, 0.14), cut=0.10, mat="mkst_anodized_bronze", bucket="plate")
    b.chamfer_box((0.0, 0.0, 2.84), (1.84, 0.68, 0.08), cut=0.08, mat="mkst_titanium_champagne", bucket="mech")
    for sy in (-0.45, 0.45):
        b.box((0.0, sy, 2.665), (1.76, 0.036, 0.018), "mkst_emissive_warm_led", bucket="raw")
    # Flush crown telemetry emitter array seated strictly <= Z=2.88!
    for cx in (-0.52, 0.52):
        t3.add_recessed_hex_bolt_plate(
            b, center=(cx, 0.0, 2.868), width=0.24, height=0.20, thick=0.010,
            cols=2, rows=2, bolt_r=0.006, plate_mat="gunmetal", bolt_mat="brass",
            recess_mat="dark", palette=_MKST_T3_PALETTE,
        )

    # DOUBLE-SIDED (Front -Y & Back +Y) Recessed Crisp Urban Signage, Machined MFD Map Displays & Holo Emitters!
    for side, facing, header_key, map_atlas, map_key in (
        (-1.0, "-Y", "emerald_terrace",    "urban", "express_transit_lvl2"),
        ( 1.0, "+Y", "skybridge_galleria", "ui",    "nav_starchart"),
    ):
        rot_z = 0.0 if side < 0 else math.pi
        # Overhead downward holographic map-projection lens recessed under the visor brow!
        t3.add_holo_projector_emitter_lens(
            b, center=(0.0, side * 0.34, 2.66), radius=0.068, height=0.056,
            rot=(math.pi, 0.0, 0.0), housing_mat="gunmetal", baffle_mat="dark",
            ring_mat="brass", emitter_mat="emi_cyan", palette=_MKST_T3_PALETTE,
        )
        # Upper neighborhood district header fascia box (solid slate backing + crisp backlit sign + corner hex bolts)
        b.chamfer_box((0.0, side * 0.185, 2.38), (1.28, 0.048, 0.28), cut=0.014, mat="mkst_anodized_bronze", bucket="mech")
        b.atlas_quad((0.0, side * 0.214, 2.38), 1.20, 0.225, atlas="urban", region=header_key, facing=facing)
        for bx in (-0.60, 0.60):
            for bz in (2.28, 2.48):
                b.hex_bolt((bx, side * 0.212, bz), rot=(side * math.pi * 0.5, 0.0, 0.0), radius=0.008, height=0.006, mat="mkst_brushed_brass", washer=False)

        # Main central map display recessed bezel w/ flanking tactile soft-keys, rotary map dials & solid slate backing
        b.chamfer_box((0.0, side * 0.182, 1.54), (1.28, 0.048, 1.26), cut=0.03, mat="mkst_brushed_brass", bucket="mech")
        b.box((0.0, side * 0.194, 1.54), (1.18, 0.024, 1.16), "mkst_basalt_curb_slate", bucket="raw")
        b.atlas_quad((0.0, side * 0.210, 1.54), 1.12, 1.08, atlas=map_atlas, region=map_key, facing=facing)
        # 6 backlit tactile soft-keys along each side of the main map screen bezel!
        for ks in (-1.0, 1.0):
            for ki in range(6):
                kz = 1.14 + ki * 0.16
                b.chamfer_box((ks * 0.605, side * 0.212, kz), (0.032, 0.018, 0.048), cut=0.004, mat="mkst_civic_ceramic_white", bucket="fine")
                b.box((ks * 0.585, side * 0.222, kz), (0.006, 0.004, 0.016), "mkst_emissive_teal_holo" if ki % 2 == 0 else "mkst_emissive_warm_led", bucket="raw")
        # Lower bezel status LEDs & rotary map-zoom encoder dials
        for dx in (-0.42, 0.42):
            b.cylinder((dx, side * 0.218, 0.945), 0.022, 0.022, "mk_chrome", segs=14, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
            b.cylinder((dx, side * 0.228, 0.945), 0.015, 0.010, "mkst_basalt_curb_slate", segs=14, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        # Lower angled tactile neighborhood directory ledge + weather telemetry mini-screen (kept strictly within Y <= ±0.45!)
        b.push_xform(Matrix.Translation(Vector((0.0, side * 0.28, 0.72))) @ Matrix.Rotation(math.radians(side * 28.0), 4, "X"))
        b.chamfer_box((0.0, 0.0, 0.0), (1.24, 0.22, 0.064), cut=0.02, mat="mkst_titanium_champagne", bucket="mech")
        b.box((0.0, side * 0.02, 0.032), (0.44, 0.14, 0.012), "mkst_basalt_curb_slate", bucket="raw")
        b.atlas_quad((-0.30, 0.0, 0.042), 0.38, 0.13, atlas="ui", region="weather_atmo", facing="+Z", yaw_z=(0.0 if side < 0 else math.pi))
        for ti in range(5):
            tx = 0.02 + ti * 0.115
            b.cylinder((tx, 0.0, 0.038), 0.028, 0.014, "mkst_emissive_teal_holo" if ti % 2 == 0 else "mkst_brushed_brass", segs=14, bucket="raw")
            b.ring((tx, 0.0, 0.036), 0.034, 0.028, 0.010, "mkst_anodized_bronze", segs=14, bucket="fine")
        b.pop_xform()
        # Lower front/back service louver grille below the directory ledge
        t3.add_angled_louver_vent_grille(
            b, center=(0.0, side * 0.185, 0.44), width=0.92, height=0.22, depth=0.036,
            blade_count=6, angle_deg=24.0, rot=(0.0, 0.0, rot_z),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="brass",
            palette=_MKST_T3_PALETTE,
        )


def build_mkst_parcel_drop_locker_bank_4m(b: StreetscapeMicroBuilder) -> None:
    """8. Tier-3 AAA automated 4m citizen courier & parcel drop-locker wall unit w/ MFD terminal, latches & hinges."""
    # Grounded basalt kickplate plinth + main armored titanium chassis cabinet (4.0 x 0.78 x 2.24m)
    b.chamfer_box((0.0, 0.0, 0.08), (3.98, 0.80, 0.16), cut=0.06, mat="mkst_basalt_curb_slate", bucket="heavy")
    b.chamfer_box((0.0, 0.04, 1.16), (3.92, 0.72, 2.02), cut=0.05, mat="mkst_titanium_champagne", bucket="plate")
    # Signature Arden-sage architectural side cheek cladding, bolted service plates & rear louver grille
    for sx in (-1.97, 1.97):
        out_s = 1.0 if sx > 0 else -1.0
        b.chamfer_box((sx, 0.04, 1.16), (0.05, 0.64, 1.88), cut=0.02, mat="mkst_arden_sage_panel", bucket="mech")
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx + out_s * 0.022, 0.04, 0.58), width=0.34, height=0.26, thick=0.012,
            cols=2, rows=2, bolt_r=0.007, rot=(0.0, out_s * math.pi * 0.5, 0.0),
            plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
        )
        t3.add_gusset_bracket_rib(
            b, center=(sx - out_s * 0.06, -0.34, 2.06), length=0.20, height=0.18, thick=0.016, flange_w=0.048,
            lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="gunmetal", flange_mat="frame", bolt_mat="brass", palette=_MKST_T3_PALETTE,
        )
    t3.add_angled_louver_vent_grille(
        b, center=(0.0, 0.402, 1.50), width=1.42, height=0.52, depth=0.036,
        blade_count=10, angle_deg=26.0, rot=(0.0, 0.0, math.pi),
        frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="brass",
        palette=_MKST_T3_PALETTE,
    )
    t3.add_cable_gland_junction_box(
        b, center=(-1.12, 0.395, 0.68), width=0.28, height=0.24, depth=0.075,
        glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi),
        box_mat="frame", lid_mat="gunmetal", gasket_mat="rubber", gland_mat="chrome",
        led_mat="emi_cyan", palette=_MKST_T3_PALETTE,
    )

    # Cantilevered sloped anodized-bronze weather canopy roof w/ downward warm LED strip & rivet seam brow!
    canopy_yz = [(-0.56, 2.26), (0.42, 2.26), (0.42, 2.38), (-0.52, 2.36)]
    b.extrude_poly(canopy_yz, 4.04, axis="X", center=(0.0, 0.0, 0.0), mat="mkst_anodized_bronze", bucket="plate")
    b.box((0.0, -0.44, 2.255), (3.84, 0.045, 0.018), "mkst_emissive_warm_led", bucket="raw")
    t3.add_rivet_seam_strip(
        b, p0=(-1.96, -0.545, 2.31), p1=(1.96, -0.545, 2.31),
        width=0.048, thick=0.008, pitch=0.22, rivet_r=0.005,
        up=(0.0, -1.0, 0.0), strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        palette=_MKST_T3_PALETTE,
    )
    # Solid-backed overhead courier sign fascia on canopy front brow
    b.box((0.0, -0.53, 2.31), (1.38, 0.04, 0.24), "mkst_basalt_curb_slate", bucket="mech")
    b.atlas_quad((0.0, -0.556, 2.31), 1.30, 0.21, atlas="urban", region="apartments_01_24", facing="-Y")

    # Left & Right modular parcel locker bays (20 chamfered compartment doors w/ Tier-3 recessed pulls, hinges & LEDs!)
    row_specs = [
        (0.42, 0.44),
        (0.86, 0.36),
        (1.24, 0.32),
        (1.58, 0.28),
        (1.90, 0.28),
    ]
    col_xs = (-1.48, -0.78, 0.78, 1.48)
    led_cycle = ("mkst_emissive_status_green", "mkst_emissive_teal_holo", "mkst_emissive_status_green", "mkst_emissive_amber_strobe")
    for ci, cx in enumerate(col_xs):
        for ri, (rz, rh) in enumerate(row_specs):
            door_mat = "mkst_civic_ceramic_white" if (ri + ci) % 3 != 0 else "mkst_titanium_champagne"
            if ri == 0:
                t3.add_recessed_drawer_pull_front(
                    b, center=(cx, -0.34, rz), width=0.64, height=rh - 0.025, thick=0.042,
                    front_mat=door_mat, recess_mat="dark", pull_mat="gunmetal", trim_mat="brass",
                    palette=_MKST_T3_PALETTE,
                )
                t3.add_hinge_knuckle_pin(
                    b, center=(cx - 0.305, -0.358, rz), length=rh * 0.62, leaf_w=0.028, leaf_t=0.008,
                    knuckle_r=0.009, knuckles=3, mat="gunmetal", pin_mat="brass", dark_mat="dark",
                    palette=_MKST_T3_PALETTE,
                )
            else:
                b.chamfer_box((cx, -0.335, rz), (0.64, 0.045, rh - 0.025), cut=0.016, mat=door_mat, bucket="mech")
                b.box((cx + 0.24, -0.362, rz), (0.036, 0.022, min(0.14, rh * 0.45)), "mkst_anodized_bronze", bucket="fine")
                b.cylinder((cx - 0.30, -0.355, rz + rh * 0.22), 0.010, 0.04, "mkst_brushed_brass", segs=8, bucket="fine")
                b.cylinder((cx - 0.30, -0.355, rz - rh * 0.22), 0.010, 0.04, "mkst_brushed_brass", segs=8, bucket="fine")
            lmat = led_cycle[(ci * 3 + ri) % len(led_cycle)]
            b.box((cx - 0.22, -0.362, rz + rh * 0.30), (0.075, 0.012, 0.016), lmat, bucket="raw")

    # Central automated touchscreen courier terminal bay (X=-0.36..+0.36)!
    b.chamfer_box((0.0, -0.31, 1.18), (0.72, 0.10, 1.92), cut=0.02, mat="mkst_anodized_bronze", bucket="plate")
    t3.add_recessed_mfd_bezel_screen(
        b, center=(0.0, -0.368, 1.46), width=0.58, height=0.56, depth=0.048,
        tile="cargo_manifest", hood_depth=0.04, bezel_mat="gunmetal", recess_mat="dark",
        key_mat="ceramic", led_mat="emi_cyan", palette=_MKST_T3_PALETTE,
    )
    t3.add_keypad_access_terminal(
        b, center=(0.20, -0.382, 1.04), width=0.16, height=0.22, depth=0.042,
        housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic",
        scan_mat="emi_cyan", status_mat="emi_green", palette=_MKST_T3_PALETTE,
    )
    # Slanted biometric/NFC tap console ledge
    b.push_xform(Matrix.Translation(Vector((-0.12, -0.42, 1.04))) @ Matrix.Rotation(math.radians(-26.0), 4, "X"))
    b.chamfer_box((0.0, 0.0, 0.0), (0.36, 0.18, 0.052), cut=0.016, mat="mkst_titanium_champagne", bucket="mech")
    b.ring((0.0, -0.02, 0.032), 0.055, 0.042, 0.010, "mkst_emissive_teal_holo", segs=16, bucket="raw")
    b.pop_xform()
    # Lower parcel-label dispenser & drop chute w/ compression latch
    b.chamfer_box((0.0, -0.355, 0.62), (0.52, 0.06, 0.34), cut=0.02, mat="mkst_basalt_curb_slate", bucket="mech")
    b.box((0.0, -0.388, 0.72), (0.38, 0.018, 0.022), "mkst_emissive_status_green", bucket="raw")
    t3.add_compression_latch_handle(
        b, center=(0.0, -0.392, 0.56), width=0.14, height=0.10, depth=0.024,
        housing_mat="dark", paddle_mat="brass", pin_mat="chrome", palette=_MKST_T3_PALETTE,
    )


# ===========================================================================
# GROUP 2 — STREET COMMERCE, AMENITIES, BOTANICALS & WALKWAYS (Parts 9 - 16)
# ===========================================================================

def build_mkst_street_food_synth_cart_3m(b: StreetscapeMicroBuilder) -> None:
    """9. Tier-3 AAA NON-CAR 3m street-food & hot-drink synth vendor cart w/ heated brass pass-through (ZERO glass)."""
    # Lower armored pedestrian stabilizer base chassis w/ Tier-3 machined anchor jack pads (ZERO car wheels!)
    b.chamfer_box((0.0, 0.0, 0.22), (2.78, 1.34, 0.18), cut=0.12, mat="mkst_basalt_curb_slate", bucket="heavy")
    for sx in (-1.16, 1.16):
        for sy in (-0.48, 0.48):
            t3.add_machined_anchor_flange(
                b, center=(sx, sy, 0.0), outer_r=0.11, inner_r=0.055, height=0.052,
                bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="brass",
                palette=_MKST_T3_PALETTE,
            )
            b.cylinder((sx, sy, 0.12), 0.052, 0.14, "mk_chrome", segs=12, bucket="smooth")
    b.box((0.0, -0.66, 0.16), (2.36, 0.024, 0.024), "mkst_emissive_warm_led", bucket="raw")
    for cy_x in (-0.52, 0.0, 0.52):
        b.cylinder((cy_x, 0.22, 0.16), 0.085, 0.42, "mkst_brushed_brass", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))

    # Main chamfered street-food vendor body (Z=0.30..1.04) w/ terracotta enamel & slatted cedar front apron!
    b.chamfer_box((0.0, 0.0, 0.67), (2.72, 1.28, 0.74), cut=0.10, mat="mkst_civic_ceramic_white", bucket="plate")
    b.chamfer_box((0.0, -0.64, 0.66), (2.42, 0.06, 0.62), cut=0.03, mat="mkst_terracotta_enamel", bucket="plate")
    for si in range(13):
        lx = -1.08 + si * 0.18
        b.box((lx, -0.68, 0.66), (0.08, 0.032, 0.54), "mkst_cedar_slat_wood", bucket="fine")
    b.chamfer_box((0.0, -0.78, 0.98), (2.46, 0.28, 0.055), cut=0.04, mat="mkst_walnut_accent_wood", bucket="plate")
    for sx in (-0.98, 0.0, 0.98):
        t3.add_gusset_bracket_rib(
            b, center=(sx, -0.67, 0.78), length=0.18, height=0.18, thick=0.018, flange_w=0.048,
            lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="gunmetal", flange_mat="frame", bolt_mat="brass", palette=_MKST_T3_PALETTE,
        )
    # Rear kitchen service access hatch & ventilation louver
    t3.add_angled_louver_vent_grille(
        b, center=(-0.62, 0.642, 0.68), width=0.82, height=0.42, depth=0.036,
        blade_count=8, angle_deg=24.0, rot=(0.0, 0.0, math.pi),
        frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="brass",
        palette=_MKST_T3_PALETTE,
    )
    t3.add_recessed_hex_bolt_plate(
        b, center=(0.68, 0.642, 0.68), width=0.56, height=0.38, thick=0.014,
        cols=3, rows=2, bolt_r=0.008, rot=(-math.pi * 0.5, 0.0, 0.0),
        plate_mat="frame", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
    )

    # Brushed-steel hygienic prep counter deck (Z=1.04..1.09) + pedestrian push-handle bar on -X end
    b.chamfer_box((0.0, 0.0, 1.065), (2.78, 1.34, 0.055), cut=0.08, mat="mkst_titanium_champagne", bucket="plate")
    b.bezier_hose((-1.38, -0.36, 0.96), (-1.62, -0.36, 1.02), (-1.62, 0.36, 1.02), (-1.38, 0.36, 0.96),
                  radius=0.022, segs=16, ring_segs=10, mat="mk_chrome", clamp_mat="mkst_anodized_bronze", n_clamps=0, add_fittings=True)

    # Countertop cooking & hot-drink equipment (100% OPAQUE Nanite — ZERO clear_glass!)
    # 1. Twin brushed-brass & steel synth-espresso / hot-broth thermal urns w/ rotary steam valves & braided line
    for ux in (-0.92, -0.56):
        b.cylinder((ux, 0.16, 1.34), 0.145, 0.48, "mkst_titanium_champagne", segs=18, bucket="smooth")
        b.ring((ux, 0.16, 1.56), 0.152, 0.125, 0.045, "mkst_brushed_brass", segs=18, bucket="fine")
        b.cylinder((ux, 0.16, 1.61), 0.125, 0.045, "mkst_anodized_bronze", segs=16, bucket="mech", r_top=0.05)
        b.cylinder((ux, 0.005, 1.30), 0.020, 0.10, "mkst_brushed_brass", segs=10, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        b.pressure_gauge((ux, 0.002, 1.46), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.042, glow_mat="mkst_emissive_warm_led")
    t3.add_rotary_handwheel_valve(
        b, center=(-0.74, 0.02, 1.24), radius=0.055, spokes=4, stem_h=0.045,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass", palette=_MKST_T3_PALETTE,
    )
    t3.add_braided_hose_loom(
        b, p0=(-0.92, 0.28, 1.22), p1=(-0.82, 0.42, 1.28), p2=(-0.66, 0.42, 1.28), p3=(-0.56, 0.28, 1.22),
        radius=0.012, strands=2, segs=12, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="brass", clamp_mat="chrome", accent_mat="gunmetal",
        palette=_MKST_T3_PALETTE,
    )
    # 2. Central illuminated OPAQUE bronze & brass heated pass-through gantry + ceramic serving bowls (REPLACES clear_glass!)
    b.chamfer_box((0.24, -0.06, 1.13), (0.94, 0.62, 0.08), cut=0.03, mat="mkst_anodized_bronze", bucket="mech")
    b.box((0.24, -0.06, 1.175), (0.86, 0.54, 0.015), "mkst_emissive_warm_led", bucket="raw")
    # Open-view machined brass sneeze-guard canopy hood & infrared warming fin bar (ZERO clear_glass!)
    b.chamfer_box((0.24, -0.02, 1.50), (0.94, 0.56, 0.042), cut=0.016, mat="mkst_anodized_bronze", bucket="mech")
    b.box((0.24, -0.02, 1.472), (0.84, 0.14, 0.016), "mkst_emissive_warm_led", bucket="raw")
    t3.add_cooling_fin_heatsink_block(
        b, center=(0.24, 0.14, 1.545), width=0.76, depth=0.18, height=0.048,
        fin_count=12, fin_mat="brass", base_mat="dark", pipe_mat="chrome", clamp_mat="gunmetal",
        palette=_MKST_T3_PALETTE,
    )
    for vx in (-0.21, 0.69):
        b.tube((vx, -0.30, 1.17), (vx, -0.26, 1.50), 0.016, "mkst_brushed_brass", segs=10)
        b.tube((vx,  0.24, 1.17), (vx,  0.24, 1.50), 0.016, "mkst_brushed_brass", segs=10)
        b.box((vx, -0.02, 1.33), (0.020, 0.50, 0.022), "mkst_titanium_champagne", bucket="fine")
    for bi in range(3):
        bx = -0.04 + bi * 0.28
        b.cylinder((bx, -0.08, 1.23), 0.095, 0.075, "mkst_civic_ceramic_white", segs=16, bucket="smooth", r_top=0.115)
        b.cylinder((bx, -0.08, 1.26), 0.092, 0.012, "mkst_terracotta_enamel", segs=14, bucket="raw")
    # 3. Right-hand steaming hot-griddle hood + Tier-3 recessed MFD POS payment terminal
    b.chamfer_box((1.06, 0.06, 1.13), (0.48, 0.56, 0.09), cut=0.02, mat="mkst_basalt_curb_slate", bucket="mech")
    b.box((1.06, 0.06, 1.18), (0.38, 0.44, 0.014), "mkst_emissive_amber_strobe", bucket="raw")
    t3.add_recessed_mfd_bezel_screen(
        b, center=(1.02, -0.44, 1.24), width=0.28, height=0.24, depth=0.042,
        tile="cargo_manifest", hood_depth=0.018, rot=(math.radians(-30.0), 0.0, 0.0),
        bezel_mat="gunmetal", recess_mat="dark", key_mat="brass", led_mat="emi_warm",
        palette=_MKST_T3_PALETTE,
    )

    # 4 corner brushed-titanium canopy columns + folding cantilevered roof canopy w/ Tier-3 telescoping struts!
    for sx in (-1.28, 1.28):
        b.chamfer_box((sx, 0.56, 1.72), (0.085, 0.085, 1.38), cut=0.018, mat="mkst_anodized_bronze", bucket="mech")
        b.chamfer_box((sx, -0.56, 1.70), (0.075, 0.075, 1.32), cut=0.015, mat="mkst_titanium_champagne", bucket="mech")
        t3.add_telescoping_hydraulic_piston(
            b, p0=(sx, -0.54, 1.82), p1=(sx, -0.94, 2.24), barrel_r=0.022, extend_frac=0.52,
            stages=2, barrel_mat="gunmetal", collar_mat="brass", rod_mat="chrome", seal_mat="dark",
            palette=_MKST_T3_PALETTE,
        )
        t3.add_awning_tension_strut_and_grommet(
            b, p_wall=(sx, 0.50, 2.18), p_edge=(sx, -0.94, 2.28), strut_r=0.012, wire_r=0.004,
            mat="gunmetal", hardware_mat="chrome", grommet_mat="brass", bracket_mat="dark",
            palette=_MKST_T3_PALETTE,
        )
    # Canopy roof deck + cantilevered front awning wing + 3 warm pendant heat-lamps!
    b.chamfer_box((0.0, 0.02, 2.40), (2.94, 1.54, 0.12), cut=0.04, mat="mkst_anodized_bronze", bucket="plate")
    b.chamfer_box((0.0, -0.84, 2.30), (2.92, 0.44, 0.075), cut=0.03, mat="mkst_terracotta_enamel", bucket="plate", rot=(math.radians(16.0), 0.0, 0.0))
    for px in (-0.82, 0.0, 0.82):
        b.tube((px, -0.34, 2.34), (px, -0.34, 2.08), 0.010, "mkst_anodized_bronze", segs=8)
        b.cylinder((px, -0.34, 2.02), 0.11, 0.11, "mkst_brushed_brass", segs=16, bucket="smooth", r_top=0.045)
        b.sphere((px, -0.34, 1.98), 0.052, "mkst_emissive_warm_led", u_segs=12, v_segs=8)

    # Crisp SOLID-BACKED Urban Signage: Front fascia ("meridian_cafe") + Side standing Menu Board ("cafe_menu_pastry")!
    b.chamfer_box((0.0, -0.78, 2.52), (2.34, 0.09, 0.44), cut=0.025, mat="mkst_basalt_curb_slate", bucket="mech")
    b.atlas_quad((0.0, -0.832, 2.52), 2.22, 0.38, atlas="urban", region="meridian_cafe", facing="-Y")
    b.atlas_quad((0.0, -0.728, 2.52), 2.22, 0.38, atlas="urban", region="meridian_cafe", facing="+Y")
    b.push_xform(Matrix.Translation(Vector((1.44, -0.04, 1.66))) @ Matrix.Rotation(math.radians(-10.0), 4, "Z"))
    b.chamfer_box((0.0, 0.0, 0.0), (0.06, 0.78, 0.66), cut=0.015, mat="mkst_anodized_bronze", bucket="mech")
    b.atlas_quad((0.036, 0.0, 0.0), 0.70, 0.58, atlas="urban", region="cafe_menu_pastry", facing="+X")
    b.pop_xform()


def build_mkst_smart_recycling_compactor_2m(b: StreetscapeMicroBuilder) -> None:
    """10. Tier-3 AAA 2m multi-chute civic waste & material-reclaimer kiosk w/ opaque PV array & hydraulic actuators."""
    # Heavy grounded basalt service plinth w/ recessed robotic fork-lift pockets
    b.chamfer_box((0.0, 0.0, 0.08), (2.18, 0.90, 0.16), cut=0.08, mat="mkst_basalt_curb_slate", bucket="heavy")
    for fx in (-0.64, 0.64):
        b.box((fx, -0.44, 0.07), (0.28, 0.05, 0.08), "mkst_cast_grate_iron", bucket="fine")

    # Main sculptural chamfered civic ceramic-white & titanium tri-bay compactor body (2.10 x 0.82 x 1.38m)
    b.chamfer_box((0.0, 0.02, 0.84), (2.10, 0.82, 1.36), cut=0.10, mat="mkst_civic_ceramic_white", bucket="plate")
    for side_x in (-1.0, 1.0):
        t3.add_recessed_hex_bolt_plate(
            b, center=(side_x * 1.052, 0.02, 0.78), width=0.42, height=0.52, thick=0.014,
            cols=2, rows=3, bolt_r=0.007, rot=(0.0, side_x * math.pi * 0.5, 0.0),
            plate_mat="frame", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
        )
    # Sloped upper rain-shedding bronze crown w/ 100% OPAQUE beveled cobalt-silicon solar wafer array (ZERO _glass!)
    roof_yz = [(-0.44, 1.48), (0.44, 1.48), (0.44, 1.64), (-0.42, 1.56)]
    b.extrude_poly(roof_yz, 2.16, axis="X", center=(0.0, 0.0, 0.0), mat="mkst_anodized_bronze", bucket="plate")
    b.push_xform(Matrix.Translation(Vector((0.0, 0.02, 1.585))) @ Matrix.Rotation(math.radians(5.2), 4, "X"))
    b.chamfer_box((0.0, 0.0, 0.0), (1.84, 0.62, 0.024), cut=0.008, mat="mkst_basalt_curb_slate", bucket="mech")
    for ci in range(6):
        cx_p = -0.75 + ci * 0.30
        for cy_p in (-0.145, 0.145):
            b.chamfer_box((cx_p, cy_p, 0.014), (0.27, 0.25, 0.012), cut=0.005, mat="mk_accent_blue", bucket="fine")
    b.box((0.0, 0.0, 0.020), (1.80, 0.020, 0.010), "mkst_brushed_brass", bucket="fine")
    b.pop_xform()

    # Rear Tier-3 telescoping hydraulic compaction actuators, cooling louver bank & NEMA junction box!
    t3.add_angled_louver_vent_grille(
        b, center=(0.0, 0.432, 0.96), width=1.48, height=0.56, depth=0.036,
        blade_count=9, angle_deg=26.0, rot=(0.0, 0.0, math.pi),
        frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="brass",
        palette=_MKST_T3_PALETTE,
    )
    for rx in (-0.64, 0.64):
        t3.add_telescoping_hydraulic_piston(
            b, p0=(rx, 0.435, 0.20), p1=(rx, 0.435, 0.78), barrel_r=0.048, extend_frac=0.45,
            stages=2, barrel_mat="frame", collar_mat="gunmetal", rod_mat="chrome", seal_mat="dark",
            palette=_MKST_T3_PALETTE,
        )
    t3.add_cable_gland_junction_box(
        b, center=(0.0, 0.435, 0.42), width=0.28, height=0.22, depth=0.075,
        glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi),
        box_mat="frame", lid_mat="gunmetal", gasket_mat="rubber", gland_mat="chrome",
        led_mat="emi_green", palette=_MKST_T3_PALETTE,
    )

    # 3 color-coded material-reclaimer intake chutes (Organics / Alloys / E-Composites) facing -Y!
    chutes = [
        (-0.66, "mkst_arden_sage_panel",   "mkst_emissive_status_green", "hydroponic"),
        ( 0.00, "mkst_titanium_champagne", "mkst_emissive_teal_holo",    "cargo_manifest"),
        ( 0.66, "mkst_terracotta_enamel",  "mkst_emissive_amber_strobe", "power_grid"),
    ]
    for cx, col_mat, led_mat, ui_key in chutes:
        b.chamfer_box((cx, -0.39, 0.82), (0.58, 0.08, 1.22), cut=0.035, mat=col_mat, bucket="plate")
        b.chamfer_box((cx, -0.43, 1.06), (0.44, 0.10, 0.30), cut=0.03, mat="mkst_basalt_curb_slate", bucket="mech")
        b.box((cx, -0.46, 1.04), (0.34, 0.025, 0.20), "mkst_titanium_champagne", bucket="mech", rot=(math.radians(16.0), 0.0, 0.0))
        b.box((cx, -0.484, 1.21), (0.40, 0.016, 0.024), led_mat, bucket="raw")
        b.box((cx, -0.484, 0.91), (0.40, 0.016, 0.018), led_mat, bucket="raw")
        b.box((cx, -0.435, 1.33), (0.42, 0.030, 0.15), "mkst_basalt_curb_slate", bucket="fine")
        b.atlas_quad((cx, -0.454, 1.33), 0.36, 0.115, atlas="ui", region=ui_key, facing="-Y")
        # Lower maintenance bin pull-out door w/ Tier-3 compression latch, knuckle hinge & fill-gauge dots
        b.chamfer_box((cx, -0.425, 0.50), (0.48, 0.04, 0.54), cut=0.02, mat="mkst_titanium_champagne", bucket="mech")
        t3.add_compression_latch_handle(
            b, center=(cx, -0.448, 0.66), width=0.12, height=0.08, depth=0.020,
            housing_mat="dark", paddle_mat="brass", pin_mat="chrome", palette=_MKST_T3_PALETTE,
        )
        t3.add_hinge_knuckle_pin(
            b, center=(cx - 0.23, -0.444, 0.50), length=0.38, leaf_w=0.024, leaf_t=0.008,
            knuckle_r=0.008, knuckles=3, mat="gunmetal", pin_mat="chrome", dark_mat="dark",
            palette=_MKST_T3_PALETTE,
        )
        for di in range(4):
            b.box((cx - 0.12 + di * 0.08, -0.450, 0.34), (0.048, 0.012, 0.018), led_mat if di < 3 else "mkst_basalt_curb_slate", bucket="raw")


def build_mkst_public_comm_booth_pod_3m(b: StreetscapeMicroBuilder) -> None:
    """11. Tier-3 AAA 3m curved acoustic louver & titanium holographic public comm booth pod (SmartObject parity, ZERO glass)."""
    # Circular stepped travertine & basalt step-in deck plinth (R=1.04m, Z=0..0.14) w/ glowing teal induction ring
    b.cylinder((0.0, 0.0, 0.05), 1.04, 0.10, "mkst_basalt_curb_slate", segs=28, bucket="heavy")
    b.cylinder((0.0, 0.0, 0.11), 0.94, 0.04, "mkst_travertine_stone", segs=28, bucket="plate")
    b.ring((0.0, 0.0, 0.132), 0.72, 0.67, 0.014, "mkst_emissive_teal_holo", segs=28, bucket="raw")

    # Sweeping 220-deg rear/side OPAQUE architectural acoustic privacy shell (REPLACES mkst_clear_glass!)
    # Lower armored bronze wainscot + upper fluted acoustic bronze/champagne privacy shell (open toward -Y!)
    b.arc_extrude_profile([(0.92, 0.12), (0.98, 0.12), (0.98, 0.54), (0.92, 0.54)],
                          70.0, 290.0, segs_arc=24, mat="mkst_anodized_bronze", bucket="plate")
    b.arc_extrude_profile([(0.935, 0.54), (0.975, 0.54), (0.975, 2.36), (0.935, 2.36)],
                          124.0, 236.0, segs_arc=18, mat="mkst_arden_sage_panel", bucket="plate")
    # Horizontal architectural brass acoustic privacy slats spanning the curved side bays (74..124 & 236..286 deg)
    for si in range(11):
        sz = 0.66 + si * 0.16
        b.arc_extrude_profile([(0.925, sz - 0.028), (0.975, sz - 0.018), (0.975, sz + 0.022), (0.925, sz + 0.012)],
                              74.0, 124.0, segs_arc=10, mat="mkst_titanium_champagne", bucket="fine")
        b.arc_extrude_profile([(0.925, sz - 0.028), (0.975, sz - 0.018), (0.975, sz + 0.022), (0.925, sz + 0.012)],
                              236.0, 286.0, segs_arc=10, mat="mkst_titanium_champagne", bucket="fine")
    b.arc_extrude_profile([(0.91, 2.36), (0.99, 2.36), (0.99, 2.48), (0.91, 2.48)],
                          68.0, 292.0, segs_arc=24, mat="mkst_titanium_champagne", bucket="plate")
    # 5 sculpted vertical brushed-titanium structural shell ribs w/ aerospace rivet seam strips & anchor flanges
    for deg in (70.0, 125.0, 180.0, 235.0, 290.0):
        a = math.radians(deg)
        rx, ry = math.sin(a) * 0.96, -math.cos(a) * 0.96
        b.chamfer_box((rx, ry, 1.30), (0.09, 0.11, 2.36), cut=0.02, mat="mkst_titanium_champagne", bucket="mech", rot=(0.0, 0.0, a))
        b.box((rx * 1.03, ry * 1.03, 1.30), (0.022, 0.022, 2.12), "mkst_brushed_brass", bucket="fine", rot=(0.0, 0.0, a))
        t3.add_rivet_seam_strip(
            b, p0=(rx * 1.04, ry * 1.04, 0.24), p1=(rx * 1.04, ry * 1.04, 2.30),
            width=0.036, thick=0.008, pitch=0.22, rivet_r=0.0045,
            up=(math.sin(a), -math.cos(a), 0.0), strip_mat="gunmetal", groove_mat="dark", rivet_mat="brass",
            palette=_MKST_T3_PALETTE,
        )
    # Rear exterior NEMA fiber telecom junction box & cooling heatsink tucked within radius <= 1.06
    t3.add_cable_gland_junction_box(
        b, center=(0.0, 1.005, 0.62), width=0.26, height=0.24, depth=0.075,
        glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi),
        box_mat="frame", lid_mat="gunmetal", gasket_mat="rubber", gland_mat="chrome",
        led_mat="emi_cyan", palette=_MKST_T3_PALETTE,
    )

    # Rear interior acoustic cedar-slat sound-dampening baffle spine (+Y inside wall)
    for si in range(9):
        deg = 152.0 + si * 7.0
        a = math.radians(deg)
        b.box((math.sin(a) * 0.86, -math.cos(a) * 0.86, 1.32), (0.055, 0.045, 2.02),
              "mkst_cedar_slat_wood", bucket="fine", rot=(0.0, 0.0, a))

    # Cantilevered aerodynamic circular canopy roof dome + underside halo light + compact subspace antenna fin!
    canopy_prof = [
        (0.02, 2.74), (0.48, 2.72), (0.96, 2.64), (1.12, 2.52),
        (1.08, 2.42), (0.86, 2.42), (0.45, 2.48), (0.02, 2.50),
    ]
    b.lathe(canopy_prof, segs=28, mat="mkst_civic_ceramic_white", bucket="smooth", closed=False)
    b.ring((0.0, 0.0, 2.46), 1.11, 1.04, 0.045, "mkst_anodized_bronze", segs=28, bucket="mech")
    b.ring((0.0, 0.0, 2.43), 0.82, 0.74, 0.022, "mkst_emissive_warm_led", segs=28, bucket="raw")
    b.ring((0.0, 0.0, 2.55), 1.08, 1.05, 0.018, "mkst_emissive_teal_holo", segs=28, bucket="raw")
    b.cylinder((0.0, 0.18, 2.78), 0.16, 0.12, "mkst_anodized_bronze", segs=16, bucket="mech", r_top=0.11)
    fin_yz = [(-0.18, 2.82), (0.24, 2.82), (0.34, 3.06), (0.04, 3.06)]
    b.extrude_poly(fin_yz, 0.055, axis="X", center=(0.0, 0.18, 0.0), mat="mkst_titanium_champagne", bucket="plate")

    # Interior floating walnut & alloy holo-comm console + Tier-3 MFD screen, keypad & holo emitter lens!
    b.chamfer_box((0.0, 0.56, 1.02), (0.88, 0.42, 0.065), cut=0.06, mat="mkst_walnut_accent_wood", bucket="plate")
    b.beam((0.0, 0.82, 0.45), (0.0, 0.58, 0.99), 0.16, 0.10, "mkst_anodized_bronze", bucket="mech")
    t3.add_gusset_bracket_rib(
        b, center=(0.0, 0.76, 0.76), length=0.22, height=0.22, thick=0.018, flange_w=0.055,
        lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5),
        mat="gunmetal", flange_mat="frame", bolt_mat="brass", palette=_MKST_T3_PALETTE,
    )
    t3.add_recessed_mfd_bezel_screen(
        b, center=(0.0, 0.66, 1.46), width=0.76, height=0.56, depth=0.065,
        tile="subspace_comms", hood_depth=0.04, rot=(math.radians(-8.0), 0.0, 0.0),
        bezel_mat="gunmetal", recess_mat="dark", key_mat="ceramic", led_mat="emi_cyan",
        palette=_MKST_T3_PALETTE,
    )
    t3.add_keypad_access_terminal(
        b, center=(0.30, 0.64, 1.12), width=0.14, height=0.18, depth=0.036,
        housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic",
        scan_mat="emi_cyan", status_mat="emi_green", palette=_MKST_T3_PALETTE,
    )
    t3.add_holo_projector_emitter_lens(
        b, center=(0.0, 0.48, 1.055), radius=0.135, height=0.042,
        housing_mat="gunmetal", baffle_mat="dark", ring_mat="brass", emitter_mat="emi_cyan",
        palette=_MKST_T3_PALETTE,
    )
    # Floating compact perch seat on -X interior rib w/ Tier-3 tufted bolster cushion
    b.beam((-0.78, 0.04, 0.52), (-0.48, 0.04, 0.62), 0.08, 0.055, "mkst_anodized_bronze", bucket="mech")
    t3.add_tufted_bolster_cushion(
        b, center=(-0.44, 0.04, 0.66), width=0.34, depth=0.28, thick=0.065, bolster_h=0.012,
        tufts_x=2, tufts_y=2, cushion_mat="fabric", welt_mat="dark", button_mat="brass",
        palette=_MKST_T3_PALETTE,
    )


def build_mkst_civic_water_fountain_dispenser_2m(b: StreetscapeMicroBuilder) -> None:
    """12. Tier-3 AAA 2m honed-stone & brushed-brass public hydration & misting column (100% opaque Nanite, ZERO water/glass)."""
    # Stepped octagonal basalt & honed-travertine plaza plinth w/ machined anchor flange & radial drainage grate!
    b.cylinder((0.0, 0.0, 0.05), 0.72, 0.10, "mkst_basalt_curb_slate", segs=24, bucket="heavy")
    b.cylinder((0.0, 0.0, 0.115), 0.62, 0.04, "mkst_travertine_stone", segs=24, bucket="plate")
    b.ring((0.0, 0.0, 0.138), 0.56, 0.34, 0.018, "mkst_cast_grate_iron", segs=24, bucket="fine")
    for gi in range(12):
        a = gi * math.pi / 6.0
        b.beam((math.cos(a) * 0.34, math.sin(a) * 0.34, 0.142),
               (math.cos(a) * 0.55, math.sin(a) * 0.55, 0.142), 0.016, 0.014, "mkst_brushed_brass", bucket="fine")
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.0, 0.135), outer_r=0.33, inner_r=0.24, height=0.058,
        bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="brass",
        palette=_MKST_T3_PALETTE,
    )

    # Main sculpted honed-travertine monolithic hydration column (Z=0.14..1.52) w/ vertical brass flutes
    col_prof = [(0.28, 0.14), (0.26, 0.55), (0.24, 1.10), (0.22, 1.44), (0.18, 1.52), (0.02, 1.52)]
    b.lathe(col_prof, segs=16, mat="mkst_travertine_stone", bucket="smooth", closed=False)
    for fi in range(8):
        a = fi * math.pi * 0.25 + math.pi * 0.125
        b.beam((math.cos(a) * 0.27, math.sin(a) * 0.27, 0.16),
               (math.cos(a) * 0.22, math.sin(a) * 0.22, 1.44), 0.024, 0.020, "mkst_brushed_brass", bucket="fine")
    # Rear recessed bolted plumbing service panel + shutoff handwheel valve
    t3.add_recessed_hex_bolt_plate(
        b, center=(0.0, 0.258, 0.58), width=0.22, height=0.36, thick=0.014,
        cols=2, rows=3, bolt_r=0.007, rot=(-math.pi * 0.5, 0.0, 0.0),
        plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
    )
    t3.add_rotary_handwheel_valve(
        b, center=(-0.255, 0.0, 0.58), radius=0.068, spokes=4, stem_h=0.045,
        rot=(0.0, -math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass", palette=_MKST_T3_PALETTE,
    )

    # Upper adult drinking basin cantilever projecting toward -Y (Z=0.92..1.06, OPAQUE shimmering basin — ZERO water_stream!)
    b.chamfer_box((0.0, -0.28, 0.95), (0.48, 0.44, 0.14), cut=0.08, mat="mkst_travertine_stone", bucket="plate")
    b.ring((0.0, -0.32, 1.03), 0.18, 0.145, 0.036, "mkst_brushed_brass", segs=20, bucket="mech")
    b.cylinder((0.0, -0.32, 1.015), 0.15, 0.02, "mkst_arden_sage_panel", segs=18, bucket="raw")
    b.ring((0.0, -0.32, 1.028), 0.125, 0.088, 0.008, "mkst_emissive_teal_holo", segs=18, bucket="raw")
    b.cylinder((0.0, -0.32, 1.028), 0.032, 0.010, "mk_chrome", segs=14, bucket="fine")
    b.ring((0.0, -0.32, 0.875), 0.19, 0.17, 0.018, "mkst_emissive_warm_led", segs=20, bucket="raw")
    # Curved brushed-brass drinking spout & opaque shimmering chrome/teal aerated stream arc (ZERO glass/water!)
    b.bezier_hose((0.0, -0.18, 1.04), (0.0, -0.19, 1.15), (0.0, -0.23, 1.16), (0.0, -0.25, 1.13),
                  radius=0.014, segs=12, ring_segs=8, mat="mkst_brushed_brass", clamp_mat="mkst_brushed_brass", n_clamps=0, add_fittings=False)
    b.bezier_hose((0.0, -0.25, 1.13), (0.0, -0.29, 1.22), (0.0, -0.35, 1.18), (0.0, -0.36, 1.03),
                  radius=0.008, segs=12, ring_segs=8, mat="mkst_emissive_teal_holo", clamp_mat="mk_chrome", n_clamps=0, add_fittings=False)

    # Recessed hygienic bottle-refill alcove w/ Tier-3 recessed MFD water-purity readout
    b.chamfer_box((0.0, -0.20, 1.24), (0.28, 0.12, 0.30), cut=0.03, mat="mkst_anodized_bronze", bucket="mech")
    b.box((0.0, -0.24, 1.36), (0.18, 0.04, 0.022), "mkst_emissive_teal_holo", bucket="raw")
    b.cylinder((0.0, -0.22, 1.34), 0.018, 0.05, "mk_chrome", segs=10, bucket="smooth")
    t3.add_recessed_mfd_bezel_screen(
        b, center=(0.0, -0.262, 1.24), width=0.18, height=0.14, depth=0.024,
        tile="hydroponic", hood_depth=0.010, bezel_mat="gunmetal", recess_mat="dark",
        key_mat="brass", led_mat="emi_cyan", palette=_MKST_T3_PALETTE,
    )

    # Lower accessible / companion hydration basin projecting toward +X (Z=0.40..0.52)
    b.chamfer_box((0.32, 0.0, 0.44), (0.40, 0.38, 0.12), cut=0.07, mat="mkst_travertine_stone", bucket="plate")
    b.ring((0.36, 0.0, 0.51), 0.145, 0.115, 0.030, "mkst_brushed_brass", segs=18, bucket="mech")
    b.cylinder((0.36, 0.0, 0.502), 0.115, 0.012, "mkst_arden_sage_panel", segs=16, bucket="raw")
    b.ring((0.36, 0.0, 0.509), 0.095, 0.068, 0.006, "mkst_emissive_teal_holo", segs=16, bucket="raw")
    b.bezier_hose((0.24, 0.0, 0.51), (0.25, 0.0, 0.60), (0.31, 0.0, 0.61), (0.34, 0.0, 0.52),
                  radius=0.011, segs=10, ring_segs=8, mat="mkst_brushed_brass", clamp_mat="mkst_brushed_brass", n_clamps=0, add_fittings=False)

    # Crown brushed-brass misting nozzle ring & recessed Tier-3 optical mist emitter (Z <= 1.53)!
    b.ring((0.0, 0.0, 1.48), 0.245, 0.205, 0.045, "mkst_brushed_brass", segs=24, bucket="mech")
    t3.add_holo_projector_emitter_lens(
        b, center=(0.0, 0.0, 1.50), radius=0.165, height=0.028,
        housing_mat="gunmetal", baffle_mat="dark", ring_mat="brass", emitter_mat="emi_warm",
        palette=_MKST_T3_PALETTE,
    )
    for ni in range(6):
        a = ni * math.pi / 3.0
        b.cylinder((math.cos(a) * 0.248, math.sin(a) * 0.248, 1.48), 0.014, 0.04, "mk_chrome",
                   segs=8, bucket="fine", rot=(0.0, math.pi * 0.5, a))


def build_mkst_tree_grate_planter_bed_4m(b: StreetscapeMicroBuilder) -> None:
    """13. Tier-3 AAA Recessed 4m bronze/steel geometric street-tree root grate, bullnose seating curbs & Arden sapling."""
    # Grounded basalt recess base w/ continuous warm LED toe-kick groove (3.96 x 3.96m, Z=0..0.10)
    b.chamfer_box((0.0, 0.0, 0.05), (3.84, 3.84, 0.10), cut=0.26, mat="mkst_basalt_curb_slate", bucket="heavy")
    for sy in (-1.91, 1.91):
        b.box((0.0, sy, 0.08), (3.24, 0.02, 0.024), "mkst_emissive_warm_led", bucket="raw")
    for sx in (-1.91, 1.91):
        b.box((sx, 0.0, 0.08), (0.02, 3.24, 0.024), "mkst_emissive_warm_led", bucket="raw")

    # 4 perimeter beveled honed-travertine seating curb blocks framing the inner 2.40 x 2.40m tree pit!
    for sy in (-1.58, 1.58):
        out_y = 1.0 if sy > 0 else -1.0
        b.chamfer_box((0.0, sy, 0.26), (3.96, 0.78, 0.36), cut=0.06, mat="mkst_travertine_stone", bucket="heavy")
        # Tier-3 bullnose oiled-cedar slatted bench decks w/ recessed steel cross-battens & carriage bolts on North & South curbs!
        t3.add_bullnose_slat_bench_deck(
            b, center=(0.0, sy, 0.456), length=2.76, depth=0.46, thick=0.054, slat_count=5,
            slat_mat="wood", rail_mat="gunmetal", bolt_mat="brass", spacer_mat="dark",
            palette=_MKST_T3_PALETTE,
        )
        # Sculpted bronze bench armrest dividers w/ gusset flanges
        for ax in (-0.92, 0.92):
            b.chamfer_box((ax, sy, 0.565), (0.046, 0.42, 0.165), cut=0.014, mat="mkst_anodized_bronze", bucket="mech")
            b.chamfer_box((ax, sy, 0.652), (0.060, 0.44, 0.022), cut=0.006, mat="mkst_cedar_slat_wood", bucket="fine")
            b.hex_bolt((ax, sy - 0.16, 0.664), radius=0.007, height=0.005, mat="mkst_brushed_brass", washer=False)
            b.hex_bolt((ax, sy + 0.16, 0.664), radius=0.007, height=0.005, mat="mkst_brushed_brass", washer=False)
        # Outer curb recessed bolted bronze drainage inspection hatches (2 per face)
        for hx in (-1.05, 1.05):
            t3.add_recessed_hex_bolt_plate(
                b, center=(hx, sy + out_y * 0.392, 0.26), width=0.34, height=0.18, thick=0.014,
                cols=3, rows=2, bolt_r=0.008, rot=(-out_y * math.pi * 0.5, 0.0, 0.0),
                plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
            )
    for sx in (-1.58, 1.58):
        out_x = 1.0 if sx > 0 else -1.0
        b.chamfer_box((sx, 0.0, 0.26), (0.78, 2.42, 0.36), cut=0.06, mat="mkst_travertine_stone", bucket="heavy")
        # Architectural watershed coping drip trim crowning the East & West travertine curbs
        t3.add_architectural_coping_drip_trim(
            b, center=(sx, 0.0, 0.452), length=2.40, width=0.76, height=0.056, joints=2,
            rot=(0.0, 0.0, math.pi * 0.5), coping_mat="concrete", trim_mat="gunmetal",
            drip_mat="dark", cleat_mat="brass", palette=_MKST_T3_PALETTE,
        )
        # Side drainage louver vent & recessed municipal drip-irrigation controller box on West/East curbs
        t3.add_angled_louver_vent_grille(
            b, center=(sx + out_x * 0.392, -0.58, 0.26), width=0.42, height=0.18, depth=0.032,
            blade_count=5, angle_deg=24.0, rot=(0.0, 0.0, math.pi * 0.5 if out_x > 0 else -math.pi * 0.5),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="brass",
            palette=_MKST_T3_PALETTE,
        )
        t3.add_cable_gland_junction_box(
            b, center=(sx + out_x * 0.395, 0.58, 0.26), width=0.28, height=0.18, depth=0.064,
            glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi * 0.5 if out_x > 0 else -math.pi * 0.5),
            box_mat="frame", lid_mat="gunmetal", gasket_mat="rubber", gland_mat="chrome",
            led_mat="emi_cyan", palette=_MKST_T3_PALETTE,
        )
    # 4 corner flush architectural uplight turrets & bolted brass miter escutcheon plates
    for sx in (-1.56, 1.56):
        for sy in (-1.56, 1.56):
            t3.add_holo_projector_emitter_lens(
                b, center=(sx, sy, 0.440), radius=0.125, height=0.042,
                housing_mat="gunmetal", baffle_mat="dark", ring_mat="brass", emitter_mat="emi_warm",
                palette=_MKST_T3_PALETTE,
            )
            b.bolt_circle((sx, sy, 0.446), 0.145, 4, bolt_r=0.008, bolt_h=0.008, mat="mk_chrome")

    # Sunken dark garden soil mound + river pebbles beneath open-bar root grate
    b.box((0.0, 0.0, 0.18), (2.40, 2.40, 0.20), "mkst_garden_soil", bucket="raw")
    for pi in range(12):
        pa = 2.0 * math.pi * pi / 12.0
        pr = 0.50 + 0.38 * ((pi % 3) / 2.0)
        b.sphere((math.cos(pa) * pr, math.sin(pa) * pr, 0.28), (0.075, 0.055, 0.032), "mkst_travertine_stone", u_segs=8, v_segs=6)

    # True 3D cast-iron & brushed-brass geometric radial + concentric tree root grate (Z=0.36)!
    for sy in (-1.18, 1.18):
        b.chamfer_box((0.0, sy, 0.36), (2.40, 0.080, 0.050), cut=0.008, mat="mkst_cast_grate_iron", bucket="mech")
    for sx in (-1.18, 1.18):
        b.chamfer_box((sx, 0.0, 0.36), (0.080, 2.28, 0.050), cut=0.008, mat="mkst_cast_grate_iron", bucket="mech")
    # 4 bolted quadrant grate splice straps + 4 corner root-irrigation collar ports!
    for sx, sy, rz in ((0.0, -1.18, 0.0), (0.0, 1.18, 0.0), (-1.18, 0.0, math.pi * 0.5), (1.18, 0.0, math.pi * 0.5)):
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx, sy, 0.382), width=0.22, height=0.075, thick=0.012,
            cols=2, rows=1, bolt_r=0.008, rot=(0.0, 0.0, rz),
            plate_mat="brass", bolt_mat="chrome", recess_mat="dark", palette=_MKST_T3_PALETTE,
        )
    for sx in (-0.94, 0.94):
        for sy in (-0.94, 0.94):
            t3.add_machined_anchor_flange(
                b, center=(sx, sy, 0.34), outer_r=0.115, inner_r=0.055, height=0.044,
                bolt_count=4, gusset_count=0, mat="gunmetal", gasket_mat="dark", bolt_mat="brass",
                palette=_MKST_T3_PALETTE,
            )
    # Concentric collar rings around trunk well (R=0.38, 0.58, 0.78, 0.98, 1.14) + 24 geometric radial ribs!
    b.ring((0.0, 0.0, 0.372), 0.41, 0.33, 0.054, "mkst_brushed_brass", segs=24, bucket="mech")
    b.bolt_circle((0.0, 0.0, 0.398), 0.37, 8, bolt_r=0.009, bolt_h=0.008, mat="mk_chrome")
    for gr in (0.56, 0.74, 0.92, 1.09):
        b.ring((0.0, 0.0, 0.362), gr + 0.022, gr - 0.022, 0.042, "mkst_cast_grate_iron", segs=28, bucket="fine")
    for ri in range(24):
        a = ri * math.pi / 12.0
        ca, sa = math.cos(a), math.sin(a)
        max_r = min(1.16 / max(0.22, abs(ca)), 1.16 / max(0.22, abs(sa)))
        b.beam((ca * 0.37, sa * 0.37, 0.362), (ca * max_r, sa * max_r, 0.362), 0.026, 0.036, "mkst_cast_grate_iron", bucket="fine")

    # HERO SCULPTED ARDEN MAPLE/PINE SAPLING (Z=0.24..4.15m) w/ flared root buttresses, 8 limbs & ~540 3D leaves!
    for rbi in range(5):
        ra = rbi * (2.0 * math.pi / 5.0) + 0.3
        b.tapered_branch_sweep(
            [Vector((math.cos(ra) * 0.06, math.sin(ra) * 0.06, 0.44)),
             Vector((math.cos(ra) * 0.22, math.sin(ra) * 0.22, 0.28)),
             Vector((math.cos(ra) * 0.32, math.sin(ra) * 0.32, 0.24))],
            [0.072, 0.048, 0.024], ring_segs=8, mat="mkst_bark_sapling", gnarl=0.05, seed=rbi * 1.1,
        )
    trunk_pts = [
        Vector((0.0, 0.0, 0.24)),
        Vector((0.06, -0.04, 0.85)),
        Vector((-0.05, 0.06, 1.52)),
        Vector((0.04, -0.02, 2.18)),
        Vector((-0.02, 0.03, 2.75)),
    ]
    b.tapered_branch_sweep(trunk_pts, [0.185, 0.138, 0.115, 0.092, 0.058], ring_segs=12, mat="mkst_bark_sapling", gnarl=0.11, seed=0.8)

    limb_specs = [
        (0.05, 1.15, 3.25, 0.062, 1.72),
        (0.84, 1.24, 3.45, 0.058, 1.94),
        (1.68, 1.08, 3.58, 0.056, 2.08),
        (2.50, 1.28, 3.22, 0.060, 1.80),
        (3.32, 1.12, 3.48, 0.055, 2.15),
        (4.15, 1.18, 3.30, 0.058, 1.88),
        (4.98, 1.02, 3.62, 0.054, 2.25),
        (5.76, 0.72, 3.92, 0.050, 2.52),
    ]
    for li, (az, rad, top_z, r0, z_start) in enumerate(limb_specs):
        ca, sa = math.cos(az), math.sin(az)
        start = Vector((ca * 0.04, sa * 0.04, z_start))
        mid = Vector((ca * rad * 0.56, sa * rad * 0.56, (z_start + top_z) * 0.50 + 0.14))
        tip = Vector((ca * rad, sa * rad, top_z))
        b.tapered_branch_sweep([start, mid, tip], [r0, r0 * 0.56, 0.016], ring_segs=8, mat="mkst_bark_sapling", gnarl=0.07, seed=li * 1.4)
        for sub_i, anchor in enumerate((mid.lerp(tip, 0.42), tip)):
            for twig_s in (-1.0, 1.0):
                t_az = az + twig_s * 0.56
                twig_tip = anchor + Vector((math.cos(t_az) * 0.38, math.sin(t_az) * 0.38, 0.24 - sub_i * 0.04))
                b.tapered_branch_sweep([anchor, twig_tip], [0.020, 0.007], ring_segs=6, mat="mkst_bark_sapling", gnarl=0.03)
                for k in range(17):
                    la = t_az + (k - 8.0) * 0.44
                    lp = anchor.lerp(twig_tip, 0.18 + 0.82 * ((k % 5) / 4.0))
                    ldir = (math.cos(la), math.sin(la), 0.20 + 0.48 * math.sin(k * 1.25))
                    lmat = "mkst_foliage_maple" if (k + li) % 4 != 0 else "mkst_foliage_ornamental"
                    b.sculpted_leaf(tuple(lp), ldir, length=0.26, width=0.095, arch=0.044, fold_v=0.012,
                                    roll_rad=((k % 3) - 1) * 0.34, mat=lmat, segs_len=3)


def build_mkst_terraced_flowerbed_divider_6m(b: StreetscapeMicroBuilder) -> None:
    """14. Tier-3 AAA Multi-tier 6m chamfered stone & bullnose-cedar street planter divider w/ coping trim & irrigation."""
    # Grounded continuous basalt plinth runner w/ recessed warm LED perimeter edge strip & drainage scuppers (Z=0..0.11)
    b.chamfer_box((0.0, 0.0, 0.055), (5.92, 1.48, 0.11), cut=0.14, mat="mkst_basalt_curb_slate", bucket="heavy")
    for sy in (-0.735, 0.735):
        out_y = 1.0 if sy > 0 else -1.0
        b.box((0.0, sy, 0.088), (5.56, 0.022, 0.026), "mkst_emissive_warm_led", bucket="raw")
        for sx_a in (-2.42, -1.16, 0.0, 1.16, 2.42):
            t3.add_recessed_hex_bolt_plate(
                b, center=(sx_a, sy + out_y * 0.006, 0.055), width=0.22, height=0.082, thick=0.010,
                cols=2, rows=1, bolt_r=0.006, rot=(-out_y * math.pi * 0.5, 0.0, 0.0),
                plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
            )

    # 3 interlocking stepped chamfered concrete & honed-travertine planter troughs across 6.0m!
    tiers = [
        (-2.06, 0.02, 1.84, 1.24, 0.52, "mkst_architectural_concrete", 0.34),
        ( 0.00, 0.00, 2.28, 1.44, 0.76, "mkst_travertine_stone",       0.42),
        ( 2.06,-0.02, 1.84, 1.24, 0.60, "mkst_architectural_concrete", 0.36),
    ]
    for tier_idx, (tx, ty, tw, td, th, stone_mat, shrub_r) in enumerate(tiers):
        z_top = 0.11 + th
        b.chamfer_box((tx, ty, 0.11 + th * 0.5), (tw, td, th), cut=0.12, mat=stone_mat, bucket="heavy")
        # Horizontal profiled bullnose oiled-cedar architectural slat cladding wrap on front & back faces!
        for face_s in (-1.0, 1.0):
            t3.add_bullnose_slat_bench_deck(
                b, center=(tx, ty + face_s * (td * 0.5 + 0.016), 0.11 + th * 0.48),
                length=tw - 0.30, depth=th * 0.68, thick=0.036, slat_count=4 if th < 0.65 else 5,
                rot=(face_s * math.pi * 0.5, 0.0, 0.0),
                slat_mat="wood", rail_mat="gunmetal", bolt_mat="brass", spacer_mat="dark",
                palette=_MKST_T3_PALETTE,
            )
            # Architectural watershed coping drip trim crowning front & back planter rims!
            t3.add_architectural_coping_drip_trim(
                b, center=(tx, ty + face_s * (td * 0.5 - 0.06), z_top + 0.028),
                length=tw + 0.04, width=0.18, height=0.064, joints=2,
                coping_mat="dark", trim_mat="brass", drip_mat="dark", cleat_mat="chrome",
                palette=_MKST_T3_PALETTE,
            )
        # End coping bars closing the square trough rim cleanly
        for side_x in (-1.0, 1.0):
            t3.add_architectural_coping_drip_trim(
                b, center=(tx + side_x * (tw * 0.5 - 0.06), ty, z_top + 0.028),
                length=td - 0.12, width=0.18, height=0.064, joints=1,
                rot=(0.0, 0.0, math.pi * 0.5),
                coping_mat="dark", trim_mat="brass", drip_mat="dark", cleat_mat="chrome",
                palette=_MKST_T3_PALETTE,
            )
        b.box((tx, ty - td * 0.5 - 0.022, z_top - 0.01), (tw - 0.34, 0.020, 0.022), "mkst_emissive_warm_led", bucket="raw")
        b.box((tx, ty + td * 0.5 + 0.022, z_top - 0.01), (tw - 0.34, 0.020, 0.022), "mkst_emissive_warm_led", bucket="raw")
        # Aerospace riveted bronze corner armor straps & corner gusset feet
        for cx_s in (-1.0, 1.0):
            for cy_s in (-1.0, 1.0):
                b.chamfer_box((tx + cx_s * (tw * 0.5 - 0.05), ty + cy_s * (td * 0.5 - 0.05), 0.11 + th * 0.5),
                              (0.065, 0.065, th - 0.02), cut=0.010, mat="mkst_anodized_bronze", bucket="mech")
                t3.add_rivet_seam_strip(
                    b, p0=(tx + cx_s * (tw * 0.5 - 0.02), ty + cy_s * (td * 0.5 - 0.02), 0.14),
                    p1=(tx + cx_s * (tw * 0.5 - 0.02), ty + cy_s * (td * 0.5 - 0.02), z_top - 0.02),
                    width=0.044, thick=0.008, pitch=0.11, rivet_r=0.005,
                    up=(cx_s, cy_s, 0.0), strip_mat="brass", groove_mat="dark", rivet_mat="chrome",
                    palette=_MKST_T3_PALETTE,
                )
        # Flush dark garden soil bed + 2 brass landscape uplight emitter turrets tucked in each trough!
        b.box((tx, ty, z_top - 0.01), (tw - 0.24, td - 0.24, 0.10), "mkst_garden_soil", bucket="raw")
        for ux in (-tw * 0.32, tw * 0.32):
            t3.add_holo_projector_emitter_lens(
                b, center=(tx + ux, ty - td * 0.28, z_top + 0.018), radius=0.065, height=0.046,
                housing_mat="gunmetal", baffle_mat="dark", ring_mat="brass", emitter_mat="emi_warm",
                palette=_MKST_T3_PALETTE,
            )

        # Tier-3 lush multi-layered botanical foliage & blossom clusters (3 clumps per trough = 9 clumps!)
        b.ornamental_shrub_clump(
            (tx - tw * 0.28, ty - 0.06, z_top + 0.02), radius=shrub_r, height=shrub_r * 1.42,
            n_leaves=28, leaf_mat="mkst_foliage_ornamental", blossom_mat="mkst_blossom_accent", seed=tx * 1.3 + 0.5,
        )
        b.ornamental_shrub_clump(
            (tx, ty + 0.08, z_top + 0.02), radius=shrub_r * 1.04, height=shrub_r * 1.48,
            n_leaves=30, leaf_mat="mkst_foliage_maple", blossom_mat="mkst_blossom_accent", seed=tx * 1.7 + 3.1,
        )
        b.ornamental_shrub_clump(
            (tx + tw * 0.28, ty - 0.04, z_top + 0.02), radius=shrub_r * 0.94, height=shrub_r * 1.30,
            n_leaves=26, leaf_mat="mkst_foliage_ornamental", blossom_mat="mkst_blossom_accent", seed=tx * 2.1 + 1.8,
        )

    # Recessed bronze drip-irrigation service cabinet, shutoff valve & louver vent on outer ends (X=±2.98)
    for end_s in (-1.0, 1.0):
        t3.add_cable_gland_junction_box(
            b, center=(end_s * 2.985, 0.0, 0.36), width=0.28, height=0.22, depth=0.065,
            glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi * 0.5 if end_s > 0 else -math.pi * 0.5),
            box_mat="frame", lid_mat="gunmetal", gasket_mat="rubber", gland_mat="chrome",
            led_mat="emi_cyan", palette=_MKST_T3_PALETTE,
        )
        t3.add_angled_louver_vent_grille(
            b, center=(end_s * 2.985, -0.34, 0.36), width=0.30, height=0.20, depth=0.032,
            blade_count=5, angle_deg=24.0, rot=(0.0, 0.0, math.pi * 0.5 if end_s > 0 else -math.pi * 0.5),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="brass",
            palette=_MKST_T3_PALETTE,
        )
    # Recessed irrigation shutoff handwheel valve on rear center tier flank (flush within Y <= 0.76)
    t3.add_rotary_handwheel_valve(
        b, center=(0.0, 0.675, 0.44), radius=0.082, spokes=5, stem_h=0.055,
        rot=(-math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass", palette=_MKST_T3_PALETTE,
    )


def build_mkst_hillside_stair_railing_flight_4m(b: StreetscapeMicroBuilder) -> None:
    """15. Tier-3 AAA 4m brushed-titanium & architectural louver sloped hillside stair flight (ZERO glass)."""
    n_steps = 10
    step_d = 0.40
    step_h = 0.16
    stair_w = 2.04

    # Twin sloped structural basalt stringer cheeks w/ recessed hex anchor plates & aerospace rivet straps
    cheek_yz = [
        (-2.02, 0.0), (2.02, 0.0), (2.02, 1.62), (1.60, 1.62), (-2.02, 0.18),
    ]
    for sx in (-stair_w * 0.5 - 0.09, stair_w * 0.5 + 0.09):
        out_s = 1.0 if sx > 0 else -1.0
        b.extrude_poly(cheek_yz, 0.18, axis="X", center=(sx, 0.0, 0.0), mat="mkst_basalt_curb_slate", bucket="heavy")
        for py, pz in ((-0.80, 0.36), (0.60, 0.62), (1.50, 0.96)):
            t3.add_recessed_hex_bolt_plate(
                b, center=(sx + out_s * 0.088, py, pz), width=0.34, height=0.22, thick=0.012,
                cols=3, rows=2, bolt_r=0.008, rot=(0.0, out_s * math.pi * 0.5, 0.0),
                plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
            )
        t3.add_rivet_seam_strip(
            b, p0=(sx + out_s * 0.090, -1.86, 0.24), p1=(sx + out_s * 0.090, 1.56, 1.58),
            width=0.055, thick=0.008, pitch=0.24, rivet_r=0.005,
            up=(out_s, 0.0, 0.0), strip_mat="frame", groove_mat="dark", rivet_mat="brass",
            palette=_MKST_T3_PALETTE,
        )
    slab_yz = [(-1.98, 0.02), (1.98, 0.02), (1.98, 1.44), (-1.98, 0.14)]
    b.extrude_poly(slab_yz, stair_w, axis="X", center=(0.0, 0.0, 0.0), mat="mkst_architectural_concrete", bucket="heavy")

    # 10 beveled honed-travertine steps w/ anti-slip grooved bronze nosing & continuous recessed warm LED riser glow!
    for i in range(n_steps):
        y0 = -2.0 + i * step_d
        yc = y0 + step_d * 0.5
        z_top = (i + 1) * step_h
        b.chamfer_box((0.0, yc, z_top - step_h * 0.5), (stair_w, step_d + 0.02, step_h), cut=0.015, mat="mkst_travertine_stone", bucket="plate")
        b.box((0.0, y0 + 0.032, z_top + 0.004), (stair_w - 0.04, 0.055, 0.014), "mkst_anodized_bronze", bucket="fine")
        b.box((0.0, y0 - 0.008, z_top - 0.026), (stair_w - 0.10, 0.016, 0.020), "mkst_emissive_warm_led", bucket="raw")

    # Twin heavy modular brushed-titanium & OPAQUE architectural tension-cable + bronze louver balustrades (ZERO glass!)
    slope_ang = math.atan2(n_steps * step_h, n_steps * step_d)
    slope_len = math.hypot(n_steps * step_d, n_steps * step_h)
    for sx in (-stair_w * 0.5 - 0.09, stair_w * 0.5 + 0.09):
        post_ys = (-1.92, -0.96, 0.0, 0.96, 1.92)
        for py in post_ys:
            t = (py + 2.0) / 4.0
            pz_base = 0.16 + t * 1.44
            t3.add_machined_anchor_flange(
                b, center=(sx, py, pz_base), outer_r=0.088, inner_r=0.044, height=0.036,
                bolt_count=4, gusset_count=2, mat="gunmetal", gasket_mat="dark", bolt_mat="brass",
                palette=_MKST_T3_PALETTE,
            )
            b.chamfer_box((sx, py, pz_base + 0.54), (0.075, 0.095, 1.04), cut=0.016, mat="mkst_titanium_champagne", bucket="plate")
            t3.add_gusset_bracket_rib(
                b, center=(sx, py, pz_base + 0.05), length=0.09, height=0.14, thick=0.014, flange_w=0.036,
                lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5 if py < 0 else -math.pi * 0.5),
                mat="gunmetal", flange_mat="frame", bolt_mat="brass", palette=_MKST_T3_PALETTE,
            )
            for cz in (pz_base + 0.24, pz_base + 0.80):
                b.cylinder((sx, py, cz), 0.024, 0.11, "mk_chrome", segs=12, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

        # 4 sloped OPAQUE horizontal stainless tension cables + perforated bronze mid-rails (REPLACES mkst_smoked_glass!)
        for ci, dz in enumerate((0.22, 0.38, 0.54, 0.70, 0.86)):
            z0 = 0.16 + dz
            z1 = 1.60 + dz
            b.tube((sx, -1.92, z0), (sx, 1.92, z1), 0.011 if ci in (0, 4) else 0.008,
                   "mkst_brushed_brass" if ci == 2 else "mk_chrome", segs=8)
        for pi in range(4):
            y_mid = (post_ys[pi] + post_ys[pi + 1]) * 0.5
            t = (y_mid + 2.0) / 4.0
            z_mid = 0.16 + t * 1.44 + 0.50
            b.chamfer_box((sx, y_mid, z_mid), (0.036, 0.78, 0.22), cut=0.008, mat="mkst_anodized_bronze", bucket="mech", rot=(slope_ang, 0.0, 0.0))
            b.box((sx, y_mid, z_mid), (0.044, 0.66, 0.045), "mkst_titanium_champagne", bucket="fine", rot=(slope_ang, 0.0, 0.0))

        # Continuous sloped brushed-titanium top rail + inlaid warm oiled-cedar grip bar + underside LED strip!
        b.box((sx, 0.0, 0.16 + 0.72 + 1.07), (0.095, slope_len + 0.14, 0.058), "mkst_cedar_slat_wood", bucket="mech", rot=(slope_ang, 0.0, 0.0))
        b.box((sx, 0.0, 0.16 + 0.72 + 1.03), (0.042, slope_len + 0.06, 0.020), "mkst_emissive_warm_led", bucket="raw", rot=(slope_ang, 0.0, 0.0))
        in_x = sx + (0.09 if sx < 0 else -0.09)
        b.tube((in_x, -1.96, 0.16 + 0.82), (in_x, 1.96, 1.60 + 0.82), 0.022, "mkst_titanium_champagne", segs=12)
        for py in post_ys:
            t = (py + 2.0) / 4.0
            pz_r = 0.16 + t * 1.44 + 0.82
            b.tube((sx, py, pz_r), (in_x, py, pz_r), 0.016, "mkst_brushed_brass", segs=8)


def build_mkst_pedestrian_overhead_wayfinding_arch_8m(b: StreetscapeMicroBuilder) -> None:
    """16. Tier-3 AAA 8m spanning pedestrian street/alley entry portal arch w/ hanging illuminated signage & beacons."""
    # Twin sculpted angled architectural travertine & brushed-titanium portal pylons at X=±3.72m!
    for sx in (-3.72, 3.72):
        side = -1.0 if sx < 0 else 1.0
        b.chamfer_box((sx, 0.0, 0.16), (0.98, 1.38, 0.32), cut=0.14, mat="mkst_basalt_curb_slate", bucket="heavy")
        t3.add_machined_anchor_flange(
            b, center=(sx, 0.0, 0.32), outer_r=0.40, inner_r=0.22, height=0.068,
            bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="brass",
            palette=_MKST_T3_PALETTE,
        )
        for sy_p, rx_p in ((-0.685, math.pi * 0.5), (0.685, -math.pi * 0.5)):
            t3.add_recessed_hex_bolt_plate(
                b, center=(sx, sy_p, 0.16), width=0.42, height=0.18, thick=0.014,
                cols=3, rows=2, bolt_r=0.009, rot=(rx_p, 0.0, 0.0),
                plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
            )
        pylon_xz = [
            (-0.36, 0.32), (0.36, 0.32),
            (0.28 - side * 0.12, 4.72), (-0.34 - side * 0.08, 4.72),
        ]
        b.extrude_poly(pylon_xz, 0.96, axis="Y", center=(sx, 0.0, 0.0), mat="mkst_travertine_stone", bucket="heavy")
        b.chamfer_box((sx - side * 0.06, 0.0, 2.52), (0.28, 1.06, 4.38), cut=0.04, mat="mkst_anodized_bronze", bucket="plate")
        b.box((sx - side * 0.34, 0.0, 2.50), (0.04, 0.055, 3.92), "mkst_emissive_warm_led", bucket="raw")
        for sy_r in (-0.532, 0.532):
            t3.add_rivet_seam_strip(
                b, p0=(sx - side * 0.06, sy_r, 0.45), p1=(sx - side * 0.06, sy_r, 4.58),
                width=0.058, thick=0.010, pitch=0.26, rivet_r=0.006,
                up=(0.0, 1.0 if sy_r > 0 else -1.0, 0.0), strip_mat="frame", groove_mat="dark", rivet_mat="brass",
                palette=_MKST_T3_PALETTE,
            )
        # Shoulder gusset bracing pylon into spanning beam + bolted clevis collar
        b.chamfer_box((sx - side * 0.18, 0.0, 4.72), (0.86, 1.12, 0.34), cut=0.08, mat="mkst_titanium_champagne", bucket="plate")
        t3.add_gusset_bracket_rib(
            b, center=(sx - side * 0.42, 0.0, 4.36), length=0.38, height=0.36, thick=0.032, flange_w=0.11,
            lightening_holes=2, rot=(0.0, 0.0, math.pi if side > 0 else 0.0),
            mat="gunmetal", flange_mat="frame", bolt_mat="brass", palette=_MKST_T3_PALETTE,
        )
        t3.add_cable_gland_junction_box(
            b, center=(sx - side * 0.34, 0.0, 1.24), width=0.28, height=0.26, depth=0.085,
            glands_bottom=2, glands_side=1, rot=(0.0, 0.0, -math.pi * 0.5 if side > 0 else math.pi * 0.5),
            box_mat="frame", lid_mat="gunmetal", gasket_mat="rubber", gland_mat="chrome",
            led_mat="emi_cyan", palette=_MKST_T3_PALETTE,
        )
        b.bolt_row((sx - side * 0.42, -0.57, 4.72), (sx + side * 0.08, -0.57, 4.72), 4, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.018, mat="mkst_brushed_brass")

    # Spanning chamfered brushed-titanium architectural overhead bridge truss beam (X=-4.08..+4.08, Z=4.74..5.48)!
    b.chamfer_box((0.0, 0.0, 5.08), (8.16, 1.08, 0.64), cut=0.10, mat="mkst_titanium_champagne", bucket="plate")
    b.chamfer_box((0.0, 0.0, 5.42), (7.86, 0.78, 0.14), cut=0.06, mat="mkst_anodized_bronze", bucket="mech")
    for sy in (-0.545, 0.545):
        b.box((0.0, sy, 5.10), (7.28, 0.022, 0.042), "mkst_emissive_teal_holo", bucket="raw")
        b.box((0.0, sy, 4.86), (7.28, 0.020, 0.022), "mkst_brushed_brass", bucket="fine")
        t3.add_rivet_seam_strip(
            b, p0=(-3.80, sy, 5.28), p1=(3.80, sy, 5.28),
            width=0.056, thick=0.008, pitch=0.30, rivet_r=0.006,
            up=(0.0, 1.0 if sy > 0 else -1.0, 0.0), strip_mat="gunmetal", groove_mat="dark", rivet_mat="brass",
            palette=_MKST_T3_PALETTE,
        )
    # Recessed top civic clearance strobe beacons seated inside crown height (Z <= 5.49)
    for bx in (-3.20, 3.20):
        t3.add_holo_projector_emitter_lens(
            b, center=(bx, 0.0, 5.45), radius=0.088, height=0.036,
            housing_mat="gunmetal", baffle_mat="dark", ring_mat="brass", emitter_mat="emi_amber",
            palette=_MKST_T3_PALETTE,
        )
    # Slatted warm cedar soffit louvers underneath arch bridge + 4 recessed warm architectural downlights!
    for li in range(19):
        lx = -3.15 + li * 0.35
        b.box((lx, 0.0, 4.74), (0.075, 0.92, 0.07), "mkst_cedar_slat_wood", bucket="mech")
    for dx in (-2.40, -0.80, 0.80, 2.40):
        b.ring((dx, 0.0, 4.70), 0.105, 0.075, 0.036, "mkst_brushed_brass", segs=16, bucket="fine")
        b.cylinder((dx, 0.0, 4.695), 0.072, 0.016, "mkst_emissive_warm_led", segs=14, bucket="raw")

    # Hanging DOUBLE-SIDED SOLID-BACKED Illuminated Neighborhood Signboard suspended on chrome drop-rods + braided looms!
    for rx in (-2.25, -0.85, 0.85, 2.25):
        b.tube((rx, 0.0, 4.74), (rx, 0.0, 4.30), 0.022, "mk_chrome", segs=10)
        b.cylinder((rx, 0.0, 4.32), 0.044, 0.048, "mkst_anodized_bronze", segs=12, bucket="fine")
    for hx in (-2.42, 2.42):
        t3.add_braided_hose_loom(
            b, p0=(hx, 0.0, 4.74), p1=(hx + (0.08 if hx > 0 else -0.08), 0.0, 4.54),
            p2=(hx + (0.06 if hx > 0 else -0.06), 0.0, 4.36), p3=(hx, 0.0, 4.26),
            radius=0.014, strands=2, segs=10, ring_segs=8, n_clamps=1,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
            palette=_MKST_T3_PALETTE,
        )
    b.chamfer_box((0.0, 0.0, 3.92), (5.24, 0.24, 0.78), cut=0.05, mat="mkst_anodized_bronze", bucket="plate")
    b.chamfer_box((0.0, 0.0, 3.92), (5.08, 0.27, 0.68), cut=0.03, mat="mkst_basalt_curb_slate", bucket="mech")
    b.atlas_quad((0.0, -0.144, 3.92), 4.86, 0.60, atlas="urban", region="emerald_terrace", facing="-Y")
    b.atlas_quad((0.0,  0.144, 3.92), 4.86, 0.60, atlas="urban", region="skybridge_galleria", facing="+Y")
    for ex in (-2.64, 2.64):
        b.box((ex, 0.0, 3.92), (0.04, 0.16, 0.52), "mkst_emissive_teal_holo", bucket="raw")


# ===========================================================================
# GROUP 3 — WEATHER SHELTERS, DRAINAGE, ROOFTOP & INFRASTRUCTURE (Parts 17 - 24)
# ===========================================================================

def build_mkst_rain_shelter_walkway_canopy_8m(b: StreetscapeMicroBuilder) -> None:
    """17. Tier-3 AAA curved cantilevered 8m acoustic-coffer & titanium pedestrian rain-shelter canopy (ZERO glass)."""
    rib_xs = (-3.20, 0.0, 3.20)
    for rx in rib_xs:
        b.chamfer_box((rx, 1.18, 0.14), (0.76, 0.84, 0.28), cut=0.08, mat="mkst_basalt_curb_slate", bucket="heavy")
        t3.add_machined_anchor_flange(
            b, center=(rx, 1.18, 0.28), outer_r=0.28, inner_r=0.14, height=0.064,
            bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="brass",
            palette=_MKST_T3_PALETTE,
        )
        b.chamfer_box((rx, 1.18, 1.62), (0.24, 0.34, 2.68), cut=0.04, mat="mkst_anodized_bronze", bucket="plate")
        b.tube((rx, 1.38, 0.24), (rx, 1.38, 2.98), 0.044, "mkst_titanium_champagne", segs=12)
        for cz in (0.85, 1.75, 2.60):
            b.ring((rx, 1.38, cz), 0.058, 0.044, 0.035, "mkst_brushed_brass", segs=12, bucket="fine")
        arm_pts = []
        n_arc = 10
        for i in range(n_arc + 1):
            t = i / n_arc
            ay = 1.28 - t * 2.96
            az = 2.84 + math.sin(t * math.pi * 0.82) * 0.68 + t * 0.12
            arm_pts.append(Vector((rx, ay, az)))
        b.tapered_branch_sweep(arm_pts, [0.115 - 0.055 * (i / n_arc) for i in range(n_arc + 1)],
                               ring_segs=10, mat="mkst_titanium_champagne", gnarl=0.0)
        b.beam((rx, 1.06, 2.28), (rx, 0.22, 3.24), 0.085, 0.085, "mkst_anodized_bronze", bucket="mech")
        t3.add_gusset_bracket_rib(
            b, center=(rx, 1.02, 2.52), length=0.34, height=0.32, thick=0.024, flange_w=0.080,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="gunmetal", flange_mat="frame", bolt_mat="brass", palette=_MKST_T3_PALETTE,
        )
        t3.add_awning_tension_strut_and_grommet(
            b, p_wall=(rx, 1.04, 2.62), p_edge=(rx, -1.24, 3.38), strut_r=0.015, wire_r=0.005,
            mat="gunmetal", hardware_mat="chrome", grommet_mat="brass", bracket_mat="dark",
            palette=_MKST_T3_PALETTE,
        )
    # Central spine waterproof electrical NEMA box
    t3.add_cable_gland_junction_box(
        b, center=(0.0, 1.36, 1.24), width=0.28, height=0.24, depth=0.08,
        glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi),
        box_mat="frame", lid_mat="gunmetal", gasket_mat="rubber", gland_mat="chrome",
        led_mat="emi_warm", palette=_MKST_T3_PALETTE,
    )

    # Continuous curved OPAQUE standing-seam titanium & arden-sage insulated canopy roof (REPLACES mkst_smoked_glass!)
    n_seg = 6
    for si in range(n_seg):
        t0 = si / n_seg
        t1 = (si + 1) / n_seg
        y0 = 1.26 - t0 * 2.94
        y1 = 1.26 - t1 * 2.94
        z0 = 2.92 + math.sin(t0 * math.pi * 0.82) * 0.68 + t0 * 0.12
        z1 = 2.92 + math.sin(t1 * math.pi * 0.82) * 0.68 + t1 * 0.12
        ym, zm = (y0 + y1) * 0.5, (z0 + z1) * 0.5
        seg_len = math.hypot(y1 - y0, z1 - z0)
        pitch = math.atan2(z1 - z0, y1 - y0) + math.pi
        seg_mat = "mkst_arden_sage_panel" if si in (1, 4) else "mkst_titanium_champagne"
        b.box((0.0, ym, zm), (7.92, seg_len + 0.02, 0.032), seg_mat, bucket="plate", rot=(pitch, 0.0, 0.0))
        b.box((0.0, y0, z0 - 0.03), (7.96, 0.065, 0.065), "mkst_anodized_bronze", bucket="mech")
    # Front curved rain drip-edge cornice w/ aerospace rivet seam strip + rear stainless rainwater gutter!
    b.chamfer_box((0.0, -1.68, 3.30), (8.02, 0.12, 0.10), cut=0.02, mat="mkst_titanium_champagne", bucket="plate")
    t3.add_rivet_seam_strip(
        b, p0=(-3.94, -1.742, 3.30), p1=(3.94, -1.742, 3.30),
        width=0.054, thick=0.008, pitch=0.28, rivet_r=0.005,
        up=(0.0, -1.0, 0.0), strip_mat="gunmetal", groove_mat="dark", rivet_mat="brass",
        palette=_MKST_T3_PALETTE,
    )
    b.chamfer_box((0.0,  1.32, 2.86), (8.02, 0.22, 0.14), cut=0.02, mat="mkst_anodized_bronze", bucket="mech")
    b.box((0.0, -0.18, 3.44), (7.74, 0.055, 0.024), "mkst_emissive_warm_led", bucket="raw")
    b.box((0.0, -0.18, 3.465), (7.80, 0.095, 0.032), "mkst_brushed_brass", bucket="fine")

    # Rear OPAQUE architectural acoustic louver & ribbed privacy windbreak panels (REPLACES mkst_smoked_glass!)
    for gx in (-1.60, 1.60):
        t3.add_angled_louver_vent_grille(
            b, center=(gx, 1.18, 1.88), width=2.84, height=1.20, depth=0.055,
            blade_count=12, angle_deg=24.0, frame_mat="gunmetal", blade_mat="wood",
            plenum_mat="dark", bolt_mat="brass", palette=_MKST_T3_PALETTE,
        )
        t3.add_corrugated_ribbed_sheet_panel(
            b, center=(gx, 1.18, 0.80), width=2.84, height=0.82, depth=0.048,
            ribs=16, sheet_mat="fabric", frame_mat="gunmetal", rivet_mat="brass",
            palette=_MKST_T3_PALETTE,
        )
        b.box((gx, 1.18, 0.36), (2.96, 0.06, 0.08), "mkst_anodized_bronze", bucket="mech")
        b.box((gx, 1.18, 2.58), (2.96, 0.06, 0.08), "mkst_anodized_bronze", bucket="mech")
    b.chamfer_box((0.0, 0.96, 1.72), (1.38, 0.08, 0.34), cut=0.02, mat="mkst_basalt_curb_slate", bucket="mech")
    b.atlas_quad((0.0, 0.914, 1.72), 1.30, 0.26, atlas="urban", region="tram_concourse", facing="-Y")


def build_mkst_recessed_trench_drain_grate_4m(b: StreetscapeMicroBuilder) -> None:
    """18. Tier-3 AAA Flush 4m heavy cast-alloy linear street drainage channel w/ open-bar grates, sumps & curb hardware."""
    # Deep recessed concrete drainage trough channel (Z=0..0.245, exact 4.00 x 0.88 x 0.26m)
    b.box((0.0, 0.0, 0.045), (4.00, 0.88, 0.09), "mkst_architectural_concrete", bucket="heavy")
    # Twin beveled honed-travertine & basalt street border curbs framing the 0.46m central grate trench!
    for sy in (-0.33, 0.33):
        out_y = 1.0 if sy > 0 else -1.0
        b.chamfer_box((0.0, sy, 0.145), (4.00, 0.22, 0.19), cut=0.03, mat="mkst_travertine_stone", bucket="heavy")
        b.box((0.0, sy - out_y * 0.095, 0.225), (4.00, 0.035, 0.035), "mkst_basalt_curb_slate", bucket="mech")
        # Expansion joint armor splice straps at X = -1.0, 0.0, +1.0
        for jx in (-1.0, 0.0, 1.0):
            t3.add_rivet_seam_strip(
                b, p0=(jx, sy - 0.095, 0.242), p1=(jx, sy + 0.095, 0.242),
                width=0.042, thick=0.008, pitch=0.065, rivet_r=0.005,
                up=(0.0, 0.0, 1.0), strip_mat="gunmetal", groove_mat="dark", rivet_mat="chrome",
                palette=_MKST_T3_PALETTE,
            )
        # Flush machined brass drainage-edge marker lights & bolted curb anchor inspection plates
        for rx in (-1.5, -0.5, 0.5, 1.5):
            b.chamfer_box((rx, sy, 0.245), (0.092, 0.048, 0.014), cut=0.008, mat="mkst_brushed_brass", bucket="fine")
            b.box((rx, sy, 0.253), (0.056, 0.020, 0.006), "mkst_emissive_warm_led", bucket="raw")
            for bx_o in (-0.034, 0.034):
                b.hex_bolt((rx + bx_o, sy, 0.252), radius=0.005, height=0.005, mat="mk_chrome", washer=False)
        for hx in (-1.0, 1.0):
            t3.add_recessed_hex_bolt_plate(
                b, center=(hx, sy + out_y * 0.102, 0.145), width=0.22, height=0.11, thick=0.008,
                cols=2, rows=2, bolt_r=0.005, rot=(-out_y * math.pi * 0.5, 0.0, 0.0),
                plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
            )
    # 4 flush recessed grate-lifting tie-down D-ring maintenance pockets at curb corners (X=±1.82, Y=±0.33)
    for sx in (-1.82, 1.82):
        for sy in (-0.33, 0.33):
            t3.add_tie_down_d_ring_recess(
                b, center=(sx, sy, 0.236), size=0.16, depth=0.036, ring_r=0.044,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="brass",
                palette=_MKST_T3_PALETTE,
            )

    # Sunken dark cast-concrete flow invert floor + twin stainless sediment strainer baskets & brass check-valves
    b.box((0.0, 0.0, 0.095), (3.96, 0.44, 0.025), "mkst_basalt_curb_slate", bucket="raw")
    for sx in (-1.0, 1.0):
        t3.add_machined_anchor_flange(
            b, center=(sx, 0.0, 0.106), outer_r=0.165, inner_r=0.105, height=0.042,
            bolt_count=6, gusset_count=0, mat="grate", gasket_mat="dark", bolt_mat="brass",
            palette=_MKST_T3_PALETTE,
        )
        # Internal stainless silt strainer ribs visible beneath grate bars
        for ri in range(6):
            ra = ri * math.pi / 3.0
            b.beam((sx, 0.0, 0.125), (sx + math.cos(ra) * 0.11, math.sin(ra) * 0.11, 0.135), 0.012, 0.012, "mk_chrome", bucket="fine")
    # Longitudinal sub-invert stainless flow-guide rails
    for ry in (-0.12, 0.12):
        b.cylinder((0.0, ry, 0.118), 0.014, 3.88, "mkst_anodized_bronze", segs=10, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))

    # 4 interlocking Tier-3 heavy cast-alloy TRUE 3D grated trench modules spanning X=-2.0..+2.0 (Z=0.17..0.244)!
    for gi in range(4):
        gx = -1.50 + gi * 1.00
        t3.add_grated_trench_frame(
            b, center=(gx, 0.0, 0.206), length=0.992, width=0.44, depth=0.072, bar_pitch=0.048,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
            palette=_MKST_T3_PALETTE,
        )
        # Central bolted cast-brass locking key-bar + recessed hex lock bolts & heel-safe cross ribs
        b.chamfer_box((gx, 0.0, 0.228), (0.95, 0.038, 0.028), cut=0.005, mat="mkst_cast_grate_iron", bucket="mech")
        for bx in (-0.36, 0.0, 0.36):
            b.ring((gx + bx, 0.0, 0.242), 0.024, 0.015, 0.010, "mkst_brushed_brass", segs=12, bucket="fine")
            b.hex_bolt((gx + bx, 0.0, 0.245), radius=0.012, height=0.010, mat="mk_chrome", washer=False)


def build_mkst_rooftop_solar_fin_array_6m(b: StreetscapeMicroBuilder) -> None:
    """19. Tier-3 AAA 6m rooftop photovoltaic collector fin rack w/ opaque wafer tiles, hydraulics & inverter (ZERO glass)."""
    # Twin heavy structural rooftop steel mounting skids on 6 rubberized vibration pads (Z=0..0.18)
    for sy in (-0.98, 0.98):
        b.ibeam((-2.92, sy, 0.14), (2.92, sy, 0.14), depth=0.14, flange_w=0.14, mat="mkst_anodized_bronze", bucket="mech", roll_deg=90.0)
        for px in (-2.55, 0.0, 2.55):
            b.chamfer_box((px, sy, 0.035), (0.36, 0.30, 0.07), cut=0.03, mat="mkst_basalt_curb_slate", bucket="heavy")
            t3.add_recessed_hex_bolt_plate(
                b, center=(px, sy, 0.070), width=0.26, height=0.20, thick=0.010,
                cols=2, rows=2, bolt_r=0.008, plate_mat="gunmetal", bolt_mat="brass",
                recess_mat="dark", palette=_MKST_T3_PALETTE,
            )
    for tx in (-2.55, -0.85, 0.85, 2.55):
        b.box((tx, 0.0, 0.14), (0.10, 1.98, 0.09), "mkst_titanium_champagne", bucket="mech")

    # Angled A-frame structural solar rack supporting 5 photovoltaic collector fin panels (X=-2.75..+1.75)!
    rack_xs = (-2.65, -1.65, -0.65, 0.35, 1.35)
    for rx in rack_xs:
        b.beam((rx, -0.82, 0.18), (rx, -0.82, 0.72), 0.075, 0.075, "mkst_anodized_bronze", bucket="mech")
        b.beam((rx,  0.82, 0.18), (rx,  0.82, 1.72), 0.085, 0.085, "mkst_anodized_bronze", bucket="mech")
        b.beam((rx, -0.82, 0.72), (rx,  0.82, 1.72), 0.075, 0.085, "mkst_titanium_champagne", bucket="mech")
        t3.add_telescoping_hydraulic_piston(
            b, p0=(rx, 0.18, 0.22), p1=(rx, 0.62, 1.54), barrel_r=0.032, extend_frac=0.52,
            stages=2, barrel_mat="gunmetal", collar_mat="brass", rod_mat="chrome", seal_mat="dark",
            palette=_MKST_T3_PALETTE,
        )

    # 5 angled 100% OPAQUE cobalt-silicon photovoltaic fin modules (REPLACES mkst_solar_pv_glass!)
    tilt = math.radians(31.0)
    for pi in range(5):
        px = -2.25 + pi * 0.96
        b.push_xform(Matrix.Translation(Vector((px, 0.0, 1.28))) @ Matrix.Rotation(tilt, 4, "X"))
        b.chamfer_box((0.0, 0.0, 0.0), (0.88, 2.18, 0.06), cut=0.018, mat="mkst_titanium_champagne", bucket="plate")
        b.box((0.0, 0.0, 0.018), (0.80, 2.08, 0.020), "mkst_basalt_curb_slate", bucket="fine")
        for cx_w in (-0.19, 0.19):
            for cy_i in range(4):
                cy_w = -0.74 + cy_i * 0.493
                b.chamfer_box((cx_w, cy_w, 0.030), (0.34, 0.44, 0.012), cut=0.005, mat="mk_accent_blue", bucket="fine")
        for by in (-0.50, 0.0, 0.50):
            b.box((0.0, by, 0.038), (0.82, 0.018, 0.010), "mkst_brushed_brass", bucket="fine")
        b.box((0.0, 0.0, 0.038), (0.022, 2.04, 0.010), "mkst_brushed_brass", bucket="fine")
        for fi in range(5):
            fx = -0.30 + fi * 0.15
            b.box((fx, 0.0, -0.055), (0.016, 1.84, 0.055), "mkst_anodized_bronze", bucket="fine")
        b.pop_xform()

    # Side-mounted armored power inverter & combiner junction box on +X end (X=+2.35)!
    b.chamfer_box((2.35, 0.0, 0.78), (0.86, 1.48, 1.18), cut=0.06, mat="mkst_civic_ceramic_white", bucket="plate")
    b.chamfer_box((2.35, 0.0, 1.40), (0.92, 1.54, 0.09), cut=0.04, mat="mkst_anodized_bronze", bucket="mech")
    t3.add_recessed_mfd_bezel_screen(
        b, center=(2.35, -0.745, 0.96), width=0.52, height=0.44, depth=0.044,
        tile="power_grid", hood_depth=0.032, bezel_mat="gunmetal", recess_mat="dark",
        key_mat="ceramic", led_mat="emi_green", palette=_MKST_T3_PALETTE,
    )
    t3.add_angled_louver_vent_grille(
        b, center=(2.35, -0.745, 0.46), width=0.58, height=0.34, depth=0.036,
        blade_count=7, angle_deg=26.0, frame_mat="gunmetal", blade_mat="frame",
        plenum_mat="dark", bolt_mat="brass", palette=_MKST_T3_PALETTE,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, center=(2.785, -0.22, 0.92), width=0.28, height=0.34, depth=0.042,
        cols=2, rows=3, rot=(0.0, 0.0, math.pi * 0.5),
        panel_mat="dark", frame_mat="gunmetal", lever_mat="accent_red",
        guard_mat="brass", led_mat="emi_amber", palette=_MKST_T3_PALETTE,
    )
    b.box((2.35, -0.75, 1.26), (0.28, 0.018, 0.022), "mkst_emissive_status_green", bucket="raw")
    # Sweeping HV braided conduit looms connecting the solar fin array busbar into the inverter box!
    for hy in (-0.34, 0.34):
        t3.add_braided_hose_loom(
            b, p0=(1.35, hy, 0.92), p1=(1.68, hy, 0.88), p2=(1.76, hy, 0.74), p3=(1.92, hy, 0.74),
            radius=0.024, strands=2, segs=14, ring_segs=10, n_clamps=2,
            hose_mat="dark", braid_mat="gunmetal", clamp_mat="brass", accent_mat="chrome",
            palette=_MKST_T3_PALETTE,
        )


def build_mkst_rooftop_hvac_air_handler_4m(b: StreetscapeMicroBuilder) -> None:
    """20. Tier-3 AAA 4m rooftop atmospheric scrubber & heat-exchanger unit w/ louvers, hatches, MFD & braided looms."""
    b.chamfer_box((0.0, 0.0, 0.18), (3.86, 2.18, 0.14), cut=0.08, mat="mkst_anodized_bronze", bucket="heavy")
    for sx in (-1.68, 0.0, 1.68):
        for sy in (-0.94, 0.94):
            b.cylinder((sx, sy, 0.055), 0.11, 0.11, "mkst_basalt_curb_slate", segs=14, bucket="mech")
            b.cylinder((sx, sy, 0.065), 0.075, 0.08, "mkst_terracotta_enamel", segs=12, bucket="fine")

    b.chamfer_box((-0.42, 0.0, 1.04), (2.68, 2.02, 1.58), cut=0.08, mat="mkst_titanium_champagne", bucket="plate")
    b.chamfer_box((-0.42, 0.0, 1.85), (2.76, 2.10, 0.08), cut=0.05, mat="mkst_anodized_bronze", bucket="plate")
    # Tier-3 recessed intake louver filter banks on front (-Y) & back (+Y)
    for face_s, ry in ((-1.0, 0.0), (1.0, math.pi)):
        t3.add_angled_louver_vent_grille(
            b, center=(-1.10, face_s * 1.015, 1.04), width=1.12, height=1.16, depth=0.055,
            blade_count=14, angle_deg=26.0, rot=(0.0, 0.0, ry),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="brass",
            palette=_MKST_T3_PALETTE,
        )
        t3.add_rivet_seam_strip(
            b, p0=(-1.70, face_s * 1.012, 1.72), p1=(0.86, face_s * 1.012, 1.72),
            width=0.048, thick=0.008, pitch=0.22, rivet_r=0.005,
            up=(0.0, face_s, 0.0), strip_mat="gunmetal", groove_mat="dark", rivet_mat="brass",
            palette=_MKST_T3_PALETTE,
        )

    # Front bolted armored service access hatch w/ knuckle hinges, compression latch & Tier-3 MFD diagnostic panel!
    b.chamfer_box((0.24, -1.02, 0.92), (0.98, 0.065, 1.24), cut=0.03, mat="mkst_civic_ceramic_white", bucket="plate")
    t3.add_hinge_knuckle_pin(
        b, center=(-0.25, -1.048, 0.92), length=0.92, leaf_w=0.034, leaf_t=0.009,
        knuckle_r=0.012, knuckles=5, mat="gunmetal", pin_mat="brass", dark_mat="dark",
        palette=_MKST_T3_PALETTE,
    )
    t3.add_compression_latch_handle(
        b, center=(0.64, -1.055, 0.92), width=0.095, height=0.14, depth=0.024,
        housing_mat="dark", paddle_mat="brass", pin_mat="chrome", palette=_MKST_T3_PALETTE,
    )
    t3.add_recessed_mfd_bezel_screen(
        b, center=(0.24, -1.055, 1.22), width=0.48, height=0.42, depth=0.036,
        tile="weather_atmo", hood_depth=0.026, bezel_mat="gunmetal", recess_mat="dark",
        key_mat="ceramic", led_mat="emi_cyan", palette=_MKST_T3_PALETTE,
    )
    b.box((0.24, -1.06, 1.48), (0.34, 0.018, 0.022), "mkst_emissive_teal_holo", bucket="raw")
    b.pressure_gauge((-0.08, -1.06, 0.72), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.055, glow_mat="mkst_emissive_status_green")
    b.pressure_gauge(( 0.14, -1.06, 0.72), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.055, glow_mat="mkst_emissive_amber_strobe")
    # Side cooling heatsink & NEMA junction box on -X cabinet wall
    t3.add_cable_gland_junction_box(
        b, center=(-1.765, -0.34, 1.04), width=0.32, height=0.28, depth=0.075,
        glands_bottom=3, glands_side=1, rot=(0.0, 0.0, -math.pi * 0.5),
        box_mat="frame", lid_mat="gunmetal", gasket_mat="rubber", gland_mat="chrome",
        led_mat="emi_green", palette=_MKST_T3_PALETTE,
    )

    # Twin top-mounted vertical atmospheric exhaust fan shrouds w/ 7 sculpted turbine blades & guard grilles!
    for fx in (-1.08, 0.24):
        b.ring((fx, 0.0, 2.08), 0.58, 0.49, 0.38, "mkst_anodized_bronze", segs=24, bucket="plate")
        b.ring((fx, 0.0, 2.28), 0.61, 0.48, 0.045, "mkst_titanium_champagne", segs=24, bucket="mech")
        b.bolt_circle((fx, 0.0, 2.305), 0.55, 10, bolt_r=0.014, bolt_h=0.014, mat="mkst_brushed_brass")
        b.cylinder((fx, 0.0, 2.04), 0.13, 0.24, "mkst_basalt_curb_slate", segs=14, bucket="smooth")
        for bi in range(7):
            ba = bi * (2.0 * math.pi / 7.0)
            b.push_xform(Matrix.Translation(Vector((fx, 0.0, 2.04))) @ Matrix.Rotation(ba, 4, "Z"))
            b.box((0.28, 0.0, 0.0), (0.34, 0.11, 0.018), "mkst_titanium_champagne", bucket="mech", rot=(math.radians(28.0), 0.0, 0.0))
            b.pop_xform()
        for gr in (0.20, 0.34, 0.46):
            b.ring((fx, 0.0, 2.28), gr + 0.009, gr - 0.009, 0.016, "mk_chrome", segs=20, bucket="fine")
        for si in range(4):
            sa = si * math.pi * 0.25
            b.tube((fx - math.cos(sa) * 0.49, -math.sin(sa) * 0.49, 2.28),
                   (fx + math.cos(sa) * 0.49,  math.sin(sa) * 0.49, 2.28), 0.010, "mk_chrome", segs=6)

    # Right-side sweeping insulated rectangular HVAC supply/return duct manifold + Tier-3 valve & braided looms!
    b.chamfer_box((1.38, -0.34, 1.32), (0.94, 0.68, 0.66), cut=0.06, mat="mkst_titanium_champagne", bucket="plate")
    b.chamfer_box((1.58, -0.34, 0.72), (0.58, 0.68, 0.88), cut=0.06, mat="mkst_titanium_champagne", bucket="plate")
    b.chamfer_box((1.58, -0.34, 0.30), (0.68, 0.78, 0.08), cut=0.03, mat="mkst_anodized_bronze", bucket="mech")
    b.chamfer_box((1.00, -0.34, 1.32), (0.08, 0.78, 0.76), cut=0.02, mat="mkst_anodized_bronze", bucket="mech")
    b.cylinder((1.32, 0.56, 1.24), 0.26, 0.82, "mkst_arden_sage_panel", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    b.flange_joint((1.12, 0.56, 1.24), (0.0, math.pi * 0.5, 0.0), 0.24, mat="mkst_anodized_bronze", bolt_count=8)
    b.cylinder((1.60, 0.56, 0.76), 0.25, 0.96, "mkst_arden_sage_panel", segs=18, bucket="smooth")
    b.flange_joint((1.60, 0.56, 0.30), (0.0, 0.0, 0.0), 0.25, mat="mkst_anodized_bronze", bolt_count=8)
    for pz in (0.62, 0.84):
        t3.add_braided_hose_loom(
            b, p0=(0.92, 0.14, pz), p1=(1.16, 0.14, pz), p2=(1.18, 0.14, 0.36), p3=(1.18, 0.14, 0.24),
            radius=0.028, strands=2, segs=12, ring_segs=10, n_clamps=2,
            hose_mat="brass", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="dark",
            palette=_MKST_T3_PALETTE,
        )
    t3.add_rotary_handwheel_valve(
        b, center=(1.12, -0.02, 0.84), radius=0.115, spokes=5, stem_h=0.07,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass", palette=_MKST_T3_PALETTE,
    )


def build_mkst_rooftop_access_bulkhead_4m(b: StreetscapeMicroBuilder) -> None:
    """21. Tier-3 AAA 4m concrete-and-steel rooftop stairwell access penthouse w/ armored door, keypad & Fresnel beacon (ZERO glass)."""
    b.chamfer_box((0.0, 0.0, 0.12), (3.64, 3.12, 0.24), cut=0.14, mat="mkst_basalt_curb_slate", bucket="heavy")

    bulk_yz = [(-1.42, 0.24), (1.42, 0.24), (1.42, 2.44), (-1.42, 2.86)]
    b.extrude_poly(bulk_yz, 3.24, axis="X", center=(0.0, 0.0, 0.0), mat="mkst_travertine_stone", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.48), (3.30, 2.90, 0.46), cut=0.06, mat="mkst_architectural_concrete", bucket="plate")
    for sx in (-1.61, 1.61):
        for sy in (-1.41, 1.41):
            zh = 2.82 if sy < 0 else 2.42
            b.chamfer_box((sx, sy, 0.24 + (zh - 0.24) * 0.5), (0.14, 0.14, zh - 0.24), cut=0.03, mat="mkst_anodized_bronze", bucket="plate")
    # Rear rooftop pressure-relief louver vent & side bolted inspection hatch
    t3.add_angled_louver_vent_grille(
        b, center=(0.0, 1.425, 1.48), width=1.24, height=0.68, depth=0.048,
        blade_count=10, angle_deg=26.0, rot=(0.0, 0.0, math.pi),
        frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="brass",
        palette=_MKST_T3_PALETTE,
    )
    t3.add_recessed_hex_bolt_plate(
        b, center=(-1.622, 0.0, 1.32), width=0.52, height=0.44, thick=0.014,
        cols=3, rows=2, bolt_r=0.008, rot=(0.0, -math.pi * 0.5, 0.0),
        plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
    )
    # Sloped weathered brushed-titanium roof flashing overhang + Tier-3 coping drip trim & rain eyebrow!
    roof_yz = [(-1.68, 2.86), (1.58, 2.40), (1.58, 2.54), (-1.68, 3.00)]
    b.extrude_poly(roof_yz, 3.48, axis="X", center=(0.0, 0.0, 0.0), mat="mkst_titanium_champagne", bucket="plate")
    t3.add_rivet_seam_strip(
        b, p0=(-1.68, -1.682, 2.93), p1=(1.68, -1.682, 2.93),
        width=0.056, thick=0.008, pitch=0.22, rivet_r=0.005,
        up=(0.0, -1.0, 0.0), strip_mat="gunmetal", groove_mat="dark", rivet_mat="brass",
        palette=_MKST_T3_PALETTE,
    )
    b.chamfer_box((0.0, -1.66, 2.52), (1.68, 0.54, 0.10), cut=0.03, mat="mkst_anodized_bronze", bucket="plate")
    b.box((0.0, -1.56, 2.462), (1.12, 0.12, 0.026), "mkst_emissive_warm_led", bucket="raw")
    for bx in (-0.74, 0.74):
        t3.add_gusset_bracket_rib(
            b, center=(bx, -1.44, 2.24), length=0.38, height=0.28, thick=0.022, flange_w=0.068,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="gunmetal", flange_mat="frame", bolt_mat="brass", palette=_MKST_T3_PALETTE,
        )

    # Recessed front (-Y) armored stairwell service door w/ OPAQUE security louver slit, knuckle hinges & keypad (ZERO glass!)
    b.chamfer_box((0.0, -1.44, 1.32), (1.36, 0.14, 2.16), cut=0.04, mat="mkst_anodized_bronze", bucket="plate")
    b.chamfer_box((0.0, -1.43, 1.32), (1.16, 0.09, 2.02), cut=0.03, mat="mkst_civic_ceramic_white", bucket="plate")
    b.box((0.0, -1.485, 0.62), (1.02, 0.025, 0.34), "mkst_arden_sage_panel", bucket="mech")
    # Armored vision louver shutter & glowing teal proximity optical slit (REPLACES mkst_smoked_glass!)
    b.box((-0.26, -1.485, 1.56), (0.20, 0.03, 0.68), "mkst_basalt_curb_slate", bucket="mech")
    t3.add_angled_louver_vent_grille(
        b, center=(-0.26, -1.495, 1.56), width=0.14, height=0.58, depth=0.020,
        blade_count=8, angle_deg=32.0, frame_mat="gunmetal", blade_mat="frame",
        plenum_mat="dark", bolt_mat="brass", palette=_MKST_T3_PALETTE,
    )
    b.box((-0.26, -1.502, 1.92), (0.12, 0.008, 0.018), "mkst_emissive_teal_holo", bucket="raw")
    b.tube((-0.34, -1.54, 1.12), (0.36, -1.54, 1.12), 0.024, "mkst_brushed_brass", segs=12)
    for hx in (-0.34, 0.36):
        b.box((hx, -1.505, 1.12), (0.05, 0.075, 0.075), "mkst_anodized_bronze", bucket="fine")
    t3.add_hinge_knuckle_pin(
        b, center=(0.58, -1.488, 1.32), length=1.42, leaf_w=0.036, leaf_t=0.010,
        knuckle_r=0.014, knuckles=6, mat="gunmetal", pin_mat="brass", dark_mat="dark",
        palette=_MKST_T3_PALETTE,
    )
    t3.add_keypad_access_terminal(
        b, center=(0.92, -1.47, 1.38), width=0.28, height=0.38, depth=0.075,
        housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic",
        scan_mat="emi_cyan", status_mat="emi_green", palette=_MKST_T3_PALETTE,
    )

    # Side-mounted (+X) galvanized-titanium rooftop safety ladder w/ flared rails & protective safety cage hoops!
    lx = 1.76
    for ly in (-0.22, 0.22):
        b.tube((lx, ly, 0.24), (lx, ly, 3.24), 0.028, "mkst_titanium_champagne", segs=10)
        for rz in (0.65, 1.65, 2.55):
            b.beam((1.62, ly, rz), (lx, ly, rz), 0.038, 0.038, "mkst_anodized_bronze", bucket="fine")
    for ri in range(10):
        b.tube((lx, -0.22, 0.44 + ri * 0.28), (lx, 0.22, 0.44 + ri * 0.28), 0.018, "mkst_brushed_brass", segs=8)
    for hz in (1.75, 2.38, 3.00):
        b.arc_extrude_profile([(0.33, hz - 0.022), (0.38, hz - 0.022), (0.38, hz + 0.022), (0.33, hz + 0.022)],
                              10.0, 170.0, segs_arc=16, center=(lx, 0.0, 0.0), mat="mkst_titanium_champagne", bucket="fine")
    for vx in (-0.88, -0.18):
        b.cylinder((vx, 0.42, 2.74), 0.16, 0.34, "mkst_anodized_bronze", segs=16, bucket="mech")
        b.cylinder((vx, 0.42, 2.94), 0.26, 0.09, "mkst_titanium_champagne", segs=16, bucket="smooth", r_top=0.14)
    # Tier-3 Fresnel aviation/service strobe beacon crowning front-left roof mast (Z <= 3.91)
    b.cylinder((-1.18, -0.96, 3.26), 0.038, 0.72, "mkst_anodized_bronze", segs=12, bucket="smooth")
    t3.add_fresnel_strobe_beacon(
        b, center=(-1.18, -0.96, 3.62), radius=0.088, height=0.28, guard_posts=4,
        base_mat="gunmetal", cage_mat="brass", reflector_mat="chrome", emitter_mat="emi_amber",
        palette=_MKST_T3_PALETTE,
    )


def build_mkst_exterior_conduit_cable_tray_6m(b: StreetscapeMicroBuilder) -> None:
    """22. Tier-3 AAA wall-mounted 6m multi-pipe power & fiber conduit raceway w/ splice cabinet, breaker & braided looms."""
    for tz in (1.06, 1.32):
        b.box((0.0, 0.06, tz), (5.92, 0.18, 0.036), "mkst_anodized_bronze", bucket="mech")
    b.box((0.0, 0.145, 1.19), (5.92, 0.026, 0.26), "mkst_titanium_champagne", bucket="plate")
    t3.add_rivet_seam_strip(
        b, p0=(-2.90, -0.032, 1.32), p1=(2.90, -0.032, 1.32),
        width=0.032, thick=0.008, pitch=0.26, rivet_r=0.0045,
        up=(0.0, -1.0, 0.0), strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        palette=_MKST_T3_PALETTE,
    )
    for ri in range(21):
        rx = -2.80 + ri * 0.28
        b.box((rx, 0.05, 1.19), (0.026, 0.14, 0.24), "mkst_titanium_champagne", bucket="fine")
    for cy, cz, cmat in ((0.02, 1.12, "mkst_basalt_curb_slate"), (0.02, 1.24, "mkst_terracotta_enamel"), (-0.02, 1.18, "mkst_arden_sage_panel")):
        b.tube((-2.94, cy, cz), (2.94, cy, cz), 0.026, cmat, segs=10)

    pipes = [
        (0.88, 0.048, "mkst_titanium_champagne"),
        (0.68, 0.042, "mkst_brushed_brass"),
        (0.46, 0.055, "mkst_anodized_bronze"),
    ]
    for pz, pr, pmat in pipes:
        b.tube((-2.35, 0.02, pz), (2.94, 0.02, pz), pr, pmat, segs=14)
        for fx in (-1.20, 1.20):
            b.ring((fx, 0.02, pz), pr * 1.45, pr * 0.95, 0.065, "mkst_anodized_bronze", segs=14, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    for rx, pr, pmat in ((-2.78, 0.048, "mkst_titanium_champagne"), (-2.56, 0.042, "mkst_brushed_brass"), (-2.34, 0.055, "mkst_anodized_bronze")):
        b.tube((rx, 0.02, 0.04), (rx, 0.02, 1.82), pr, pmat, segs=14)
        b.cylinder((rx, 0.02, 0.04), pr * 1.45, 0.06, "mkst_basalt_curb_slate", segs=14, bucket="mech")
    b.bezier_hose((-2.78, 0.02, 0.88), (-2.78, 0.02, 0.88), (-2.52, 0.02, 0.88), (-2.32, 0.02, 0.88),
                  radius=0.048, segs=8, ring_segs=10, mat="mkst_titanium_champagne", clamp_mat="mkst_anodized_bronze", n_clamps=1, add_fittings=False)
    b.bezier_hose((-2.56, 0.02, 0.68), (-2.50, 0.02, 0.68), (-2.42, 0.02, 0.68), (-2.32, 0.02, 0.68),
                  radius=0.042, segs=8, ring_segs=10, mat="mkst_brushed_brass", clamp_mat="mkst_anodized_bronze", n_clamps=1, add_fittings=False)
    b.box((-2.56, 0.145, 0.96), (0.64, 0.032, 1.76), "mkst_anodized_bronze", bucket="plate")

    for cx in (-1.85, -0.80, 0.25, 1.30, 2.35):
        b.chamfer_box((cx, 0.19, 0.88), (0.14, 0.07, 1.18), cut=0.015, mat="mkst_basalt_curb_slate", bucket="mech")
        for bz in (0.34, 1.42):
            b.hex_bolt((cx, 0.15, bz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.014, mat="mkst_brushed_brass")
        b.box((cx, 0.04, 0.88), (0.095, 0.28, 1.04), "mkst_anodized_bronze", bucket="fine")
        for pz, pr, _ in pipes:
            b.ring((cx, 0.02, pz), pr + 0.024, pr, 0.055, "mkst_brushed_brass", segs=14, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # Central armored fiber-optic & power distribution splice cabinet w/ Tier-3 MFD, breaker switches & cable glands!
    b.chamfer_box((-0.28, -0.02, 0.72), (0.68, 0.34, 0.72), cut=0.045, mat="mkst_civic_ceramic_white", bucket="plate")
    b.chamfer_box((-0.28, -0.195, 0.72), (0.54, 0.04, 0.54), cut=0.02, mat="mkst_anodized_bronze", bucket="mech")
    t3.add_recessed_mfd_bezel_screen(
        b, center=(-0.28, -0.215, 0.82), width=0.38, height=0.26, depth=0.028,
        tile="power_grid", hood_depth=0.014, bezel_mat="gunmetal", recess_mat="dark",
        key_mat="ceramic", led_mat="emi_cyan", palette=_MKST_T3_PALETTE,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, center=(-0.28, -0.215, 0.56), width=0.34, height=0.18, depth=0.028,
        cols=4, rows=1, panel_mat="dark", frame_mat="gunmetal", lever_mat="brass",
        guard_mat="chrome", led_mat="emi_green", palette=_MKST_T3_PALETTE,
    )
    t3.add_cable_gland_junction_box(
        b, center=(1.82, 0.04, 0.68), width=0.32, height=0.28, depth=0.14,
        glands_bottom=3, glands_side=1, box_mat="frame", lid_mat="gunmetal",
        gasket_mat="rubber", gland_mat="brass", led_mat="emi_cyan",
        palette=_MKST_T3_PALETTE,
    )
    t3.add_braided_hose_loom(
        b, p0=(-0.12, -0.02, 1.08), p1=(-0.12, -0.16, 1.32), p2=(0.08, -0.14, 1.36), p3=(0.18, 0.02, 1.24),
        radius=0.020, strands=2, segs=12, ring_segs=8, n_clamps=2,
        hose_mat="dark", braid_mat="gunmetal", clamp_mat="brass", accent_mat="chrome",
        palette=_MKST_T3_PALETTE,
    )


def build_mkst_fire_suppression_hydrant_pylon_2m(b: StreetscapeMicroBuilder) -> None:
    """23. Tier-3 AAA 2m emergency foam/fire-suppression pylon w/ armored valves, MFD & Fresnel strobe (ZERO glass)."""
    b.chamfer_box((0.0, 0.0, 0.075), (0.96, 0.96, 0.15), cut=0.18, mat="mkst_basalt_curb_slate", bucket="heavy")
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.0, 0.15), outer_r=0.36, inner_r=0.24, height=0.056,
        bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        palette=_MKST_T3_PALETTE,
    )
    for sx in (-0.42, 0.42):
        b.bezier_hose((sx, -0.34, 0.14), (sx, -0.36, 0.74), (sx, 0.36, 0.74), (sx, 0.34, 0.14),
                      radius=0.026, segs=14, ring_segs=10, mat="mkst_titanium_champagne", clamp_mat="mkst_anodized_bronze", n_clamps=0, add_fittings=False)

    pts_b = [(math.cos(a) * 0.27, math.sin(a) * 0.27) for a in (i * math.pi / 4.0 + math.pi / 8.0 for i in range(8))]
    pts_t = [(math.cos(a) * 0.21, math.sin(a) * 0.21) for a in (i * math.pi / 4.0 + math.pi / 8.0 for i in range(8))]
    b.tapered_prism(pts_b, pts_t, 0.15, 1.24, mat="mkst_terracotta_enamel", bucket="plate")
    for fi in range(4):
        a = fi * math.pi * 0.5 + math.pi * 0.25
        b.beam((math.cos(a) * 0.265, math.sin(a) * 0.265, 0.18),
               (math.cos(a) * 0.210, math.sin(a) * 0.210, 1.22), 0.055, 0.045, "mkst_anodized_bronze", bucket="mech")
    b.ring((0.0, 0.0, 0.28), 0.285, 0.255, 0.065, "mk_hazard_yellow", segs=16, bucket="mech")
    b.ring((0.0, 0.0, 1.18), 0.235, 0.205, 0.060, "mkst_titanium_champagne", segs=16, bucket="mech")

    # Twin heavy angled brass/chrome quick-disconnect foam-hose ports + rear emergency shutoff handwheel valve!
    for sx in (-1.0, 1.0):
        b.cylinder((sx * 0.28, -0.02, 0.68), 0.105, 0.16, "mkst_anodized_bronze", segs=16, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((sx * 0.36, -0.02, 0.68), 0.088, 0.09, "mkst_brushed_brass", segs=14, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((sx * 0.41, -0.02, 0.68), 0.052, 0.04, "mk_chrome", segs=6, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        t3.add_braided_hose_loom(
            b, p0=(sx * 0.38, -0.02, 0.62), p1=(sx * 0.34, -0.08, 0.46),
            p2=(sx * 0.28, -0.08, 0.46), p3=(sx * 0.24, -0.04, 0.54),
            radius=0.008, strands=2, segs=10, ring_segs=6, n_clamps=1,
            hose_mat="chrome", braid_mat="gunmetal", clamp_mat="brass", accent_mat="dark",
            palette=_MKST_T3_PALETTE,
        )
    t3.add_rotary_handwheel_valve(
        b, center=(0.0, 0.26, 0.72), radius=0.095, spokes=5, stem_h=0.06,
        rot=(-math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass", palette=_MKST_T3_PALETTE,
    )

    # Front (-Y) recessed pressure readout & emergency activation alcove w/ Tier-3 MFD & compression pull-lever!
    b.chamfer_box((0.0, -0.22, 0.78), (0.30, 0.09, 0.58), cut=0.03, mat="mkst_basalt_curb_slate", bucket="mech")
    t3.add_recessed_mfd_bezel_screen(
        b, center=(0.0, -0.268, 0.90), width=0.24, height=0.20, depth=0.026,
        tile="hull_diag", hood_depth=0.012, bezel_mat="gunmetal", recess_mat="dark",
        key_mat="brass", led_mat="emi_amber", palette=_MKST_T3_PALETTE,
    )
    b.pressure_gauge((-0.06, -0.275, 0.68), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.048, glow_mat="mkst_emissive_amber_strobe")
    t3.add_compression_latch_handle(
        b, center=(0.07, -0.275, 0.66), width=0.065, height=0.14, depth=0.024,
        housing_mat="dark", paddle_mat="brass", pin_mat="chrome", palette=_MKST_T3_PALETTE,
    )
    b.cylinder((0.0, -0.24, 0.38), 0.075, 0.12, "mkst_brushed_brass", segs=14, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))

    # Crown 100% OPAQUE Tier-3 Fresnel caged 360-deg amber emergency suppression strobe beacon (REPLACES mkst_clear_glass!)
    t3.add_fresnel_strobe_beacon(
        b, center=(0.0, 0.0, 1.24), radius=0.135, height=0.32, guard_posts=4,
        base_mat="gunmetal", cage_mat="frame", reflector_mat="chrome", emitter_mat="emi_amber",
        palette=_MKST_T3_PALETTE,
    )


def build_mkst_kinetic_plaza_wind_sculpture_5m(b: StreetscapeMicroBuilder) -> None:
    """24. Tier-3 AAA 5m brushed-brass & titanium kinetic plaza wind sculpture on stepped travertine plinth (ZERO glass)."""
    b.chamfer_box((0.0, 0.0, 0.12), (2.78, 2.78, 0.24), cut=0.58, mat="mkst_basalt_curb_slate", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.36), (2.28, 2.28, 0.26), cut=0.46, mat="mkst_travertine_stone", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.50), (2.32, 2.32, 0.025), cut=0.47, mat="mkst_brushed_brass", bucket="fine")
    b.chamfer_box((0.0, 0.0, 0.72), (1.56, 1.56, 0.44), cut=0.32, mat="mkst_travertine_stone", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.95), (1.60, 1.60, 0.035), cut=0.33, mat="mkst_anodized_bronze", bucket="mech")
    # Recessed bolted bronze civic dedication plaque (front) & electrical service plate (rear)
    t3.add_recessed_hex_bolt_plate(
        b, center=(0.0, -0.785, 0.72), width=0.64, height=0.26, thick=0.018,
        cols=4, rows=2, bolt_r=0.009, rot=(math.pi * 0.5, 0.0, 0.0),
        plate_mat="brass", bolt_mat="chrome", recess_mat="gunmetal", palette=_MKST_T3_PALETTE,
    )
    t3.add_recessed_hex_bolt_plate(
        b, center=(0.0, 0.785, 0.72), width=0.48, height=0.28, thick=0.016,
        cols=3, rows=2, bolt_r=0.008, rot=(-math.pi * 0.5, 0.0, 0.0),
        plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=_MKST_T3_PALETTE,
    )
    # 4 Tier-3 flush architectural optical uplight emitter turrets illuminating the sculpture from below!
    for ui in range(4):
        a = ui * math.pi * 0.5 + math.pi * 0.25
        ux, uy = math.cos(a) * 1.02, math.sin(a) * 1.02
        t3.add_holo_projector_emitter_lens(
            b, center=(ux, uy, 0.505), radius=0.105, height=0.044,
            housing_mat="gunmetal", baffle_mat="dark", ring_mat="brass", emitter_mat="emi_warm",
            palette=_MKST_T3_PALETTE,
        )
    # Machined rotating bearing gimbal base seated on Tier-3 anchor flange + radial structural gussets
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.0, 0.965), outer_r=0.44, inner_r=0.26, height=0.085,
        bolt_count=12, gusset_count=6, mat="gunmetal", gasket_mat="dark", bolt_mat="brass",
        palette=_MKST_T3_PALETTE,
    )
    b.cylinder((0.0, 0.0, 1.08), 0.34, 0.18, "mkst_anodized_bronze", segs=24, bucket="mech", r_top=0.26)
    b.ring((0.0, 0.0, 1.16), 0.30, 0.22, 0.045, "mkst_brushed_brass", segs=24, bucket="fine")
    b.ring((0.0, 0.0, 1.02), 0.42, 0.37, 0.022, "mkst_emissive_warm_led", segs=24, bucket="raw")

    # Sweeping double-helix brushed-titanium vertical sculptural spines rising gracefully from Z=1.10 to Z=5.12!
    n_pts = 28
    for phase, smat in ((0.0, "mkst_titanium_champagne"), (math.pi, "mkst_anodized_bronze")):
        pts = []
        rads = []
        for i in range(n_pts + 1):
            t = i / n_pts
            z = 1.12 + t * 3.96
            env = math.sin(t * math.pi) ** 0.75
            rad = 0.16 + 0.68 * env
            ang = phase + t * math.pi * 2.2
            pts.append(Vector((math.cos(ang) * rad, math.sin(ang) * rad, z)))
            rads.append(0.062 - 0.032 * t)
        b.tapered_branch_sweep(pts, rads, ring_segs=10, mat=smat, gnarl=0.0)

    # 5 spiraling canted elliptical brushed-brass & titanium aerodynamic kinetic wind-vane rings!
    ring_specs = [
        (1.88, 0.88, 0.78, ( 0.42,  0.22, 0.20), "mkst_brushed_brass"),
        (2.58, 1.08, 0.96, (-0.36,  0.34, 0.85), "mkst_titanium_champagne"),
        (3.26, 1.16, 1.04, ( 0.30, -0.42, 1.55), "mkst_brushed_brass"),
        (3.92, 0.96, 0.85, (-0.40, -0.28, 2.30), "mkst_titanium_champagne"),
        (4.52, 0.68, 0.58, ( 0.34,  0.36, 3.05), "mkst_brushed_brass"),
    ]
    for cz, r_out, r_in, rot_e, rmat in ring_specs:
        b.ring((0.0, 0.0, cz), r_out, r_in, 0.065, rmat, segs=32, bucket="smooth", rot=rot_e)
        rm = Euler(rot_e, "XYZ").to_matrix()
        for ti in range(4):
            a = ti * math.pi * 0.5
            p_local = Vector((math.cos(a) * r_out, math.sin(a) * r_out, 0.0))
            p_world = Vector((0.0, 0.0, cz)) + (rm @ p_local)
            b.sphere(tuple(p_world), 0.042 if ti % 2 == 0 else 0.028,
                     "mkst_emissive_warm_led" if ti % 2 == 0 else "mkst_emissive_teal_holo", u_segs=10, v_segs=8)

    # Central levitating harmonic focal sphere + OPAQUE chrome/teal halo ring (REPLACES mkst_clear_glass!)
    b.tube((0.0, 0.0, 1.14), (0.0, 0.0, 5.18), 0.024, "mkst_brushed_brass", segs=12, r1=0.006)
    b.sphere((0.0, 0.0, 3.22), 0.24, "mkst_brushed_brass", u_segs=20, v_segs=14)
    b.ring((0.0, 0.0, 3.22), 0.36, 0.32, 0.028, "mkst_emissive_warm_led", segs=24, bucket="raw", rot=(0.45, -0.30, 0.0))
    b.ring((0.0, 0.0, 3.22), 0.44, 0.40, 0.022, "mk_chrome", segs=24, bucket="smooth", rot=(-0.38, 0.42, 0.0))
    b.sphere((0.0, 0.0, 5.18), 0.055, "mkst_emissive_warm_led", u_segs=12, v_segs=8)


# ===========================================================================
# CANONICAL 24-PART URBAN STREETSCAPE, COURTYARD & NEIGHBORHOOD LIFE CATALOG
# ===========================================================================
STREETSCAPE_CATALOG: list[dict[str, Any]] = [
    # Group 1 — Plaza Life, Seating, Dining & Lighting (8)
    {"id": "mkst_solar_shade_pergola_6m",             "category": "1_plaza_lighting",   "builder": build_mkst_solar_shade_pergola_6m,             "dims": (6.00, 3.16, 3.56), "pivot": "base_center", "desc": "6m cantilevered cedar-slat & photovoltaic glass plaza shade pergola w/ recessed warm LED strips"},
    {"id": "mkst_cafe_bistro_patio_set_3m",           "category": "1_plaza_lighting",   "builder": build_mkst_cafe_bistro_patio_set_3m,           "dims": (3.16, 2.74, 1.62), "pivot": "base_center", "desc": "3m sculpted alloy & walnut outdoor cafe table, 4 chairs, glowing lantern & smoked-glass wind-screen"},
    {"id": "mkst_terraced_amphitheater_bench_6m",     "category": "1_plaza_lighting",   "builder": build_mkst_terraced_amphitheater_bench_6m,     "dims": (6.00, 2.16, 1.62), "pivot": "base_center", "desc": "6m stepped monolithic travertine & cedar plaza amphitheater bench w/ under-step LEDs & planter"},
    {"id": "mkst_tall_civic_streetlamp_7m",           "category": "1_plaza_lighting",   "builder": build_mkst_tall_civic_streetlamp_7m,           "dims": (3.24, 0.88, 7.06), "pivot": "base_center", "desc": "7m sleek chamfered twin-arm brushed-titanium boulevard streetlamp w/ solar fin & sensor node"},
    {"id": "mkst_low_path_bollard_cluster_4m",        "category": "1_plaza_lighting",   "builder": build_mkst_low_path_bollard_cluster_4m,        "dims": (3.92, 0.56, 1.08), "pivot": "base_center", "desc": "4m cluster of 4 angled stone-and-alloy architectural knee-high path bollards w/ downward warm glow"},
    {"id": "mkst_wall_alley_sconce_pair_2m",          "category": "1_plaza_lighting",   "builder": build_mkst_wall_alley_sconce_pair_2m,          "dims": (1.84, 0.44, 0.86), "pivot": "wall_back",   "desc": "2m pair of heavy armored wall-mounted downward alley light sconces w/ protective bronze cage ribs"},
    {"id": "mkst_neighborhood_holo_map_kiosk_3m",     "category": "1_plaza_lighting",   "builder": build_mkst_neighborhood_holo_map_kiosk_3m,     "dims": (2.04, 0.92, 2.88), "pivot": "base_center", "desc": "3m double-sided chamfered alloy neighborhood wayfinding kiosk w/ backlit urban transit & district maps"},
    {"id": "mkst_parcel_drop_locker_bank_4m",         "category": "1_plaza_lighting",   "builder": build_mkst_parcel_drop_locker_bank_4m,         "dims": (4.04, 1.04, 2.44), "pivot": "base_center", "desc": "4m automated citizen courier & parcel drop-locker wall unit w/ 20 doors, status LEDs & touchscreen"},

    # Group 2 — Street Commerce, Amenities, Botanicals & Walkways (8)
    {"id": "mkst_street_food_synth_cart_3m",          "category": "2_street_amenities", "builder": build_mkst_street_food_synth_cart_3m,          "dims": (3.24, 1.88, 2.74), "pivot": "base_center", "desc": "3m non-car pedestrian street-food & hot-drink synth vendor cart w/ folding canopy, lamps & menu"},
    {"id": "mkst_smart_recycling_compactor_2m",       "category": "2_street_amenities", "builder": build_mkst_smart_recycling_compactor_2m,       "dims": (2.18, 0.96, 1.66), "pivot": "base_center", "desc": "2m sleek tri-chute civic waste & material-reclaimer kiosk w/ illuminated sorting icons & solar top"},
    {"id": "mkst_public_comm_booth_pod_3m",           "category": "2_street_amenities", "builder": build_mkst_public_comm_booth_pod_3m,           "dims": (2.24, 2.24, 3.08), "pivot": "base_center", "desc": "3m semi-enclosed curved acoustic glass & titanium holographic public comm booth pod w/ perch seat"},
    {"id": "mkst_civic_water_fountain_dispenser_2m",  "category": "2_street_amenities", "builder": build_mkst_civic_water_fountain_dispenser_2m,  "dims": (1.44, 1.44, 1.58), "pivot": "base_center", "desc": "2m sculpted honed-stone & brushed-brass public hydration & misting column w/ laminar water arc"},
    {"id": "mkst_tree_grate_planter_bed_4m",          "category": "2_street_amenities", "builder": build_mkst_tree_grate_planter_bed_4m,          "dims": (3.96, 3.96, 4.18), "pivot": "base_center", "desc": "4m recessed cast-alloy geometric street-tree root grate, stone seating curb & sculpted Arden sapling"},
    {"id": "mkst_terraced_flowerbed_divider_6m",      "category": "2_street_amenities", "builder": build_mkst_terraced_flowerbed_divider_6m,      "dims": (6.02, 1.52, 1.54), "pivot": "base_center", "desc": "6m multi-tier chamfered concrete-and-cedar street planter divider w/ layered foliage & warm LED edge"},
    {"id": "mkst_hillside_stair_railing_flight_4m",   "category": "2_street_amenities", "builder": build_mkst_hillside_stair_railing_flight_4m,   "dims": (2.40, 4.14, 2.74), "pivot": "base_center", "desc": "4m modular brushed-titanium & smoked-glass sloped hillside stair flight w/ glowing step-riser lights"},
    {"id": "mkst_pedestrian_overhead_wayfinding_arch_8m", "category": "2_street_amenities", "builder": build_mkst_pedestrian_overhead_wayfinding_arch_8m, "dims": (8.42, 1.38, 5.50), "pivot": "base_center", "desc": "8m spanning pedestrian alley/street entry portal arch w/ hanging double-sided neighborhood signage"},

    # Group 3 — Weather Shelters, Drainage, Rooftop & Infrastructure (8)
    {"id": "mkst_rain_shelter_walkway_canopy_8m",     "category": "3_shelter_rooftop",  "builder": build_mkst_rain_shelter_walkway_canopy_8m,     "dims": (8.04, 3.16, 3.68), "pivot": "base_center", "desc": "8m curved cantilevered smoked-glass & titanium pedestrian rain-shelter walkway canopy w/ LED apex"},
    {"id": "mkst_recessed_trench_drain_grate_4m",     "category": "3_shelter_rooftop",  "builder": build_mkst_recessed_trench_drain_grate_4m,     "dims": (4.00, 0.88, 0.26), "pivot": "base_center", "desc": "4m flush heavy cast-alloy linear street drainage channel w/ 3D herringbone grates & stone curbs"},
    {"id": "mkst_rooftop_solar_fin_array_6m",         "category": "3_shelter_rooftop",  "builder": build_mkst_rooftop_solar_fin_array_6m,         "dims": (5.92, 2.48, 2.18), "pivot": "base_center", "desc": "6m angled rooftop photovoltaic collector fin rack w/ inverter junction box, conduits & steel skids"},
    {"id": "mkst_rooftop_hvac_air_handler_4m",        "category": "3_shelter_rooftop",  "builder": build_mkst_rooftop_hvac_air_handler_4m,        "dims": (3.92, 2.18, 2.34), "pivot": "base_center", "desc": "4m sci-fi rooftop atmospheric scrubber & heat-exchanger unit w/ twin turbine fans, ducts & hatch"},
    {"id": "mkst_rooftop_access_bulkhead_4m",         "category": "3_shelter_rooftop",  "builder": build_mkst_rooftop_access_bulkhead_4m,         "dims": (3.92, 3.58, 3.92), "pivot": "base_center", "desc": "4m chamfered concrete-and-steel rooftop stairwell bulkhead w/ armored door, safety ladder & beacon"},
    {"id": "mkst_exterior_conduit_cable_tray_6m",     "category": "3_shelter_rooftop",  "builder": build_mkst_exterior_conduit_cable_tray_6m,     "dims": (5.96, 0.56, 1.84), "pivot": "wall_back",   "desc": "6m wall-mounted vertical/horizontal multi-pipe power & fiber conduit raceway w/ clamps & junction box"},
    {"id": "mkst_fire_suppression_hydrant_pylon_2m",  "category": "3_shelter_rooftop",  "builder": build_mkst_fire_suppression_hydrant_pylon_2m,  "dims": (0.98, 0.98, 1.58), "pivot": "base_center", "desc": "2m grounded sci-fi emergency foam/fire-suppression pylon w/ armored valve caps, hoops & amber strobe"},
    {"id": "mkst_kinetic_plaza_wind_sculpture_5m",    "category": "3_shelter_rooftop",  "builder": build_mkst_kinetic_plaza_wind_sculpture_5m,    "dims": (2.78, 2.78, 5.24), "pivot": "base_center", "desc": "5m iconic brushed-brass & titanium kinetic plaza wind sculpture on stepped travertine plinth w/ uplights"},
]

STREETSCAPE_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in STREETSCAPE_CATALOG}

MicroBuilder = StreetscapeMicroBuilder
MicroAssembler = mk.MicroAssembler
stamp = mk.stamp
stamp_line = mk.stamp_line
stamp_grid = mk.stamp_grid
_mesh_tri_count = mk._mesh_tri_count
_mesh_bounds = mk._mesh_bounds


def build_streetscape_cache(
    theme_mats: dict[str, bpy.types.Material] | None = None,
    *,
    part_ids: list[str] | None = None,
    export_dir: str | None = None,
    verbose: bool = True,
) -> dict[str, bpy.types.Mesh]:
    """Builds, caches, and optionally exports all 24 Urban Streetscape Tier-1 GLBs & manifest."""
    mats = theme_mats if theme_mats is not None else build_theme_materials("arden_civic")
    targets = STREETSCAPE_CATALOG if part_ids is None else [STREETSCAPE_BY_ID[pid] for pid in part_ids]

    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    for idx, spec in enumerate(targets, 1):
        pid = spec["id"]
        builder_fn: Callable[[StreetscapeMicroBuilder], None] = spec["builder"]
        mb = StreetscapeMicroBuilder(pid)
        builder_fn(mb)
        mesh = mb.finish(mats)
        cache[pid] = mesh

        tris = _mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = _mesh_bounds(mesh)
        size = [round(bmax[i] - bmin[i], 4) for i in range(3)]
        slot_keys = json.loads(mesh.get("mk_slot_keys", "[]"))
        total_tris += tris

        if export_dir:
            tmp_obj = bpy.data.objects.new(pid, mesh)
            bpy.context.scene.collection.objects.link(tmp_obj)
            glb_path = os.path.join(export_dir, f"{pid}.glb")
            export_glb(tmp_obj, glb_path)
            bpy.data.objects.remove(tmp_obj, do_unlink=True)

        manifest_parts.append({
            "index": idx,
            "id": pid,
            "category": spec["category"],
            "description": spec["desc"],
            "pivot": spec["pivot"],
            "tris": tris,
            "verts": verts,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": size,
            "materials": slot_keys,
            "glb": f"{pid}.glb" if export_dir else None,
        })
        if verbose:
            print(
                f"[micro_kit_urban_streetscape] ({idx:02d}/{len(targets):02d}) {pid:44s} | "
                f"{tris:6,d} tris | {size[0]:.2f}x{size[1]:.2f}x{size[2]:.2f}m",
                flush=True,
            )

    if export_dir:
        manifest = {
            "library": "SpaceGame_Tier1_MicroKit_UrbanStreetscape",
            "version": "1.0",
            "part_count": len(manifest_parts),
            "total_unique_tris": total_tris,
            "avg_tris_per_part": round(total_tris / max(1, len(manifest_parts)), 1),
            "categories": sorted({p["category"] for p in manifest_parts}),
            "parts": manifest_parts,
        }
        mpath = os.path.join(export_dir, "micro_kit_urban_streetscape_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[micro_kit_urban_streetscape] Manifest written: {mpath} "
                f"({len(manifest_parts)} parts, {total_tris:,d} total unique tris)",
                flush=True,
            )

    return cache


if __name__ == "__main__":
    build_streetscape_cache(build_theme_materials("arden_civic"), export_dir=STREETSCAPE_OUT_DIR)
