"""SpaceGame Shared Tier-1 Verticality, Back-Alley & Maritime Micro-Detail Kit
(`micro_kit_vertical_and_maritime.py` / `mkvm_*`).

Expands SpaceGame's shared Tier-1 hyper-detailed Nanite micro-subcomponent library
with 24 grounded sci-fi (*Andor* / *Star Citizen* / *Mass Effect*) multi-level
vertical connector, gritty back-alley, and coastal harbor waterfront parts
(`4,000 - 24,000` tris/part, `6 - 16` named PBR material slots embedded per GLB):
  - Category 1 — Multi-Level Vertical Connectors & Rooftop Life (10 parts)
  - Category 2 — Gritty Back-Alley & Rear-Wall Micro-Detail (8 parts)
  - Category 3 — Maritime & Harbor Waterfront Kit (6 parts)

STRICT GUARDRAILS:
  - 100% unmistakably grounded sci-fi (*Andor* / *Star Citizen* / *Mass Effect*) —
    ZERO historical Earth antiques, ZERO road cars/hovercars, ZERO helicopter 'H'!
  - ZERO `dark_metal` (diamond-plate) PBR bleed anywhere!
  - Solid metallic/concrete backing behind EVERY 2K `urban_storefront_signage_atlas.png`,
    `ui_screens_atlas.png`, and `scifi_signage_atlas.png` display/sign quad!
  - Exports natively through `loc_kit.geom.export_glb` so 24/24 GLBs natively embed
    6-16 named multi-material slots with zero texture bloat!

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
_MKVM_T3_PALETTE: dict[str, str] = {
    "hull": "mkvm_titanium_silver",
    "gunmetal": "mkvm_weathered_cast_iron",
    "frame": "mkvm_anodized_slate",
    "dark": "mkvm_basalt_plinth",
    "chrome": "mk_chrome",
    "brass": "mkvm_brushed_brass",
    "copper": "mkvm_copper_coolant",
    "rubber": "mk_upholstery",
    "fabric": "mkvm_awning_canvas",
    "wood": "mkvm_teak_deck_wood",
    "concrete": "mkvm_arch_concrete",
    "grate": "mkvm_steel_grate_deck",
    "ceramic": "mkvm_hull_composite_white",
    "accent": "mkvm_marine_safety_amber",
    "accent_red": "mkvm_pennant_crimson",
    "accent_blue": "mkvm_marine_steel_teal",
    "hazard": "mkvm_marine_safety_amber",
    "emi_cyan": "mkvm_emissive_cyan_nav",
    "emi_amber": "mkvm_emissive_amber_beacon",
    "emi_warm": "mkvm_emissive_warm_led",
    "emi_red": "mk_emissive_red",
    "emi_green": "mkvm_emissive_status_green",
    "ui_screen": "mk_ui_screen",
    "signage": "mkvm_urban_signage_plate",
}

VERT_MARITIME_OUT_DIR = os.path.join(
    PROJECT, "SourceAssets", "generated", "loc_kit", "micro_kit_vertical_and_maritime"
)
URBAN_SIGNAGE_ATLAS_PATH = os.path.join(
    PROJECT, "SourceAssets", "pbr_library", "ui_decals", "urban_storefront_signage_atlas.png"
)


# ---------------------------------------------------------------------------
# Exact Pixel-Accurate UV Regions for urban_storefront_signage_atlas.png (2048x2048)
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
    x0, y0, x1, y1 = URBAN_SIGNAGE_PX_RECTS.get(region_key, URBAN_SIGNAGE_PX_RECTS["skybridge_galleria"])
    s = 2048.0
    pad = 2.0
    return ((x0 + pad) / s, 1.0 - (y1 - pad) / s, (x1 - pad) / s, 1.0 - (y0 + pad) / s)


# ---------------------------------------------------------------------------
# Hard-Surface Bevel Buckets & 52 Canonical Material Slots (21 base + 31 mkvm)
# ---------------------------------------------------------------------------
MKVM_BUCKETS: dict[str, tuple[float, int, float]] = {
    "heavy":  (0.016,  2, 26.0),
    "plate":  (0.009,  2, 25.0),
    "mech":   (0.0045, 2, 28.0),
    "fine":   (0.0020, 1, 32.0),
    "smooth": (0.0,    0, 58.0),
    "raw":    (0.0,    0, 32.0),
}

EXTRA_MKVM_SLOTS: list[str] = [
    "mkvm_titanium_silver",
    "mkvm_anodized_slate",
    "mkvm_weathered_cast_iron",
    "mkvm_marine_steel_teal",
    "mkvm_marine_safety_amber",
    "mkvm_hull_composite_white",
    "mkvm_copper_coolant",
    "mkvm_brushed_brass",
    "mkvm_arch_concrete",
    "mkvm_weathered_stone",
    "mkvm_basalt_plinth",
    "mkvm_teak_deck_wood",
    "mkvm_weathered_dock_timber",
    "mkvm_polymer_crate_olive",
    "mkvm_polymer_crate_ochre",
    "mkvm_awning_canvas",
    "mkvm_pennant_crimson",
    "mkvm_braided_rope",
    "mkvm_steel_grate_deck",
    "mkvm_panoramic_glass",
    "mkvm_smoked_glass",
    "mkvm_lantern_amber_glow",
    "mkvm_ice_bed_crystal",
    "mkvm_foliage_cascading",
    "mkvm_foliage_blossom",
    "mkvm_garden_soil",
    "mkvm_urban_signage_plate",
    "mkvm_emissive_warm_led",
    "mkvm_emissive_cyan_nav",
    "mkvm_emissive_amber_beacon",
    "mkvm_emissive_status_green",
]

MKVM_SLOTS: list[str] = list(mk.MICRO_SLOTS) + EXTRA_MKVM_SLOTS
MKVM_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(MKVM_SLOTS)}


# ---------------------------------------------------------------------------
# Custom Procedural Shaders (Botanical SSS, Lantern Glow, Shaved Crystal Ice)
# ---------------------------------------------------------------------------
def _set_viewport_pbr(
    mat: bpy.types.Material,
    rgb: tuple[float, float, float],
    metallic: float,
    roughness: float,
    alpha: float = 1.0,
) -> None:
    """Ensures geom.export_glb writes accurate fallback BaseColor/Metallic/Roughness into GLB stubs."""
    mat.diffuse_color = (rgb[0], rgb[1], rgb[2], alpha)
    mat.metallic = float(metallic)
    mat.roughness = float(roughness)


def _make_botanical_sss_shader(
    mat_name: str,
    base_rgb: tuple[float, float, float],
    tip_rgb: tuple[float, float, float],
    roughness: float = 0.36,
    subsurf_weight: float = 0.28,
) -> bpy.types.Material:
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


def _make_ice_bed_shader(mat_name: str, tint=(0.76, 0.93, 0.98)) -> bpy.types.Material:
    """Translucent sparkling shaved ice bed for waterfront hydro-market catch/produce counter."""
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    _set_viewport_pbr(mat, tint, metallic=0.0, roughness=0.14)

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (280, 0)
    bsdf.inputs["Base Color"].default_value = (*tint, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.14
    bsdf.inputs["IOR"].default_value = 1.31
    if bsdf.inputs.get("Subsurface Weight") is not None:
        bsdf.inputs["Subsurface Weight"].default_value = 0.55
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.75
    if bsdf.inputs.get("Coat Roughness") is not None:
        bsdf.inputs["Coat Roughness"].default_value = 0.06

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-460, -100)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-220, -100)
    vor.inputs["Scale"].default_value = 34.0
    nt.links.new(geom.outputs["Position"], vor.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (40, -100)
    bump.inputs["Strength"].default_value = 0.34
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_lantern_glow_shader(mat_name: str, rgb=(1.00, 0.66, 0.24), strength: float = 7.8) -> bpy.types.Material:
    """Warm frosted ribbed-glass/paper alley lantern emissive shader with subtle weave warmth."""
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    _set_viewport_pbr(mat, rgb, metallic=0.0, roughness=0.35)

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (580, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (240, 0)
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.35
    if bsdf.inputs.get("Emission Color") is not None:
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    if bsdf.inputs.get("Emission Strength") is not None:
        bsdf.inputs["Emission Strength"].default_value = strength

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-400, -120)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-160, -120)
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 18.0
    nt.links.new(geom.outputs["Position"], wave.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (50, -120)
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# Theme Presets & Real Scanned PBR Material Builder (52 Distinct Datablocks)
# ---------------------------------------------------------------------------
MKVM_THEMES: dict[str, dict[str, Any]] = {
    "harbor_vertical": {
        "base_theme": "studio",
        "climate": "none", "climate_amount": 0.0, "wealth": 0.80, "wear": 0.28,
        "ti_silver":      (0.75, 0.78, 0.82),
        "slate":          (0.20, 0.23, 0.27),
        "cast_iron":      (0.17, 0.19, 0.21),
        "marine_teal":    (0.11, 0.37, 0.46),
        "safety_amber":   (0.90, 0.49, 0.08),
        "hull_white":     (0.91, 0.93, 0.95),
        "copper":         (0.84, 0.43, 0.22),
        "brass":          (0.87, 0.69, 0.33),
        "concrete":       (0.55, 0.57, 0.58),
        "stone":          (0.62, 0.58, 0.52),
        "basalt":         (0.16, 0.18, 0.21),
        "teak":           (0.54, 0.31, 0.15),
        "dock_timber":    (0.37, 0.29, 0.22),
        "crate_olive":    (0.26, 0.35, 0.27),
        "crate_ochre":    (0.68, 0.33, 0.14),
        "awning":         (0.16, 0.34, 0.44),
        "crimson":        (0.76, 0.18, 0.14),
        "rope":           (0.68, 0.57, 0.39),
        "grate":          (0.38, 0.42, 0.46),
        "pano_glass":     (0.64, 0.84, 0.94),
        "smoked_glass":   (0.32, 0.38, 0.46),
        "lantern_glow":   (1.00, 0.66, 0.24),
        "ice_bed":        (0.76, 0.93, 0.98),
        "foliage_base":   (0.10, 0.36, 0.16),
        "foliage_tip":    (0.29, 0.55, 0.22),
        "blossom_base":   (0.86, 0.36, 0.20),
        "blossom_tip":    (0.99, 0.74, 0.28),
        "soil":           (0.13, 0.10, 0.08),
        "warm_led":       (1.00, 0.84, 0.54),
        "cyan_nav":       (0.12, 0.88, 0.98),
        "amber_beacon":   (1.00, 0.52, 0.06),
        "status_green":   (0.14, 0.94, 0.44),
    },
}


def build_theme_materials(
    theme: str = "harbor_vertical",
    *,
    climate: str | None = None,
    climate_amount: float | None = None,
    wealth: float | None = None,
    wear: float | None = None,
    overrides: dict[str, bpy.types.Material] | None = None,
) -> dict[str, bpy.types.Material]:
    """Builds and caches all 52 unified Tier-1 Verticality, Back-Alley & Maritime PBR materials.

    ZERO `dark_metal` (diamond-plate) anywhere!
    """
    cfg = dict(MKVM_THEMES.get(theme, MKVM_THEMES["harbor_vertical"]))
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
    pfx = f"MKVM_{theme}_{int(round(wlth * 100))}"

    extra: dict[str, bpy.types.Material] = {
        "mkvm_titanium_silver": pbr.get_layered_material(
            f"{pfx}_ti_silver", "brushed_titanium",
            tint=cfg["ti_silver"], climate="none", climate_amount=0.0,
            wealth=0.92, wear=wr * 0.42, uv_scale=0.80, triplanar=True,
            rough_bias=-0.16, metallic_override=0.90, bump_strength=0.24,
        ),
        "mkvm_anodized_slate": pbr.get_layered_material(
            f"{pfx}_anodized_slate", "brushed_titanium",
            tint=cfg["slate"], climate="none", climate_amount=0.0,
            wealth=0.86, wear=wr * 0.55, uv_scale=0.88, triplanar=True,
            rough_bias=-0.08, metallic_override=0.86, bump_strength=0.30,
        ),
        "mkvm_weathered_cast_iron": pbr.get_layered_material(
            f"{pfx}_cast_iron", "brushed_titanium",
            tint=cfg["cast_iron"], climate="none", climate_amount=0.0,
            wealth=0.72, wear=wr * 0.95, uv_scale=1.10, triplanar=True,
            rough_bias=0.10, metallic_override=0.84, bump_strength=0.52,
        ),
        "mkvm_marine_steel_teal": pbr.get_layered_material(
            f"{pfx}_marine_teal", "painted_steel",
            tint=cfg["marine_teal"], climate="none", climate_amount=0.0,
            wealth=0.84, wear=wr * 0.65, uv_scale=0.72, triplanar=True,
            rough_bias=-0.16, metallic_override=0.46, bump_strength=0.30,
        ),
        "mkvm_marine_safety_amber": pbr.get_layered_material(
            f"{pfx}_safety_amber", "painted_steel",
            tint=cfg["safety_amber"], climate="none", climate_amount=0.0,
            wealth=0.86, wear=wr * 0.55, uv_scale=0.78, triplanar=True,
            rough_bias=-0.14, metallic_override=0.28, bump_strength=0.26,
        ),
        "mkvm_hull_composite_white": pbr.get_layered_material(
            f"{pfx}_hull_white", "interior_plaster",
            tint=cfg["hull_white"], climate="none", climate_amount=0.0,
            wealth=0.95, wear=wr * 0.25, uv_scale=0.68, triplanar=True,
            rough_bias=-0.44, metallic_override=0.14, bump_strength=0.12,
        ),
        "mkvm_copper_coolant": pbr.get_layered_material(
            f"{pfx}_copper_coolant", "brushed_titanium",
            tint=cfg["copper"], climate="none", climate_amount=0.0,
            wealth=0.92, wear=wr * 0.40, uv_scale=1.05, triplanar=True,
            rough_bias=-0.22, metallic_override=0.96, bump_strength=0.18,
        ),
        "mkvm_brushed_brass": pbr.get_layered_material(
            f"{pfx}_brushed_brass", "brushed_titanium",
            tint=cfg["brass"], climate="none", climate_amount=0.0,
            wealth=0.95, wear=wr * 0.30, uv_scale=1.10, triplanar=True,
            rough_bias=-0.26, metallic_override=0.96, bump_strength=0.14,
        ),
        "mkvm_arch_concrete": pbr.get_layered_material(
            f"{pfx}_arch_concrete", "concrete_brutalist",
            tint=cfg["concrete"], climate="none", climate_amount=0.0,
            wealth=0.84, wear=wr * 0.72, uv_scale=0.45, triplanar=True,
            rough_bias=-0.08, metallic_override=0.02, bump_strength=0.58,
        ),
        "mkvm_weathered_stone": pbr.get_layered_material(
            f"{pfx}_weathered_stone", "sandstone_block",
            tint=cfg["stone"], climate="none", climate_amount=0.0,
            wealth=0.76, wear=wr * 0.85, uv_scale=0.62, triplanar=True,
            rough_bias=0.04, metallic_override=0.0, bump_strength=0.76,
        ),
        "mkvm_basalt_plinth": pbr.get_layered_material(
            f"{pfx}_basalt_plinth", "concrete_brutalist",
            tint=cfg["basalt"], climate="none", climate_amount=0.0,
            wealth=0.85, wear=wr * 0.55, uv_scale=0.60, triplanar=True,
            rough_bias=-0.18, metallic_override=0.06, bump_strength=0.42,
        ),
        "mkvm_teak_deck_wood": pbr.get_layered_material(
            f"{pfx}_teak_wood", "weathered_wood",
            tint=cfg["teak"], climate="none", climate_amount=0.0,
            wealth=0.90, wear=wr * 0.42, uv_scale=0.92, triplanar=True,
            rough_bias=-0.22, metallic_override=0.0, bump_strength=0.46,
        ),
        "mkvm_weathered_dock_timber": pbr.get_layered_material(
            f"{pfx}_dock_timber", "weathered_wood",
            tint=cfg["dock_timber"], climate="none", climate_amount=0.0,
            wealth=0.66, wear=wr * 1.05, uv_scale=0.85, triplanar=True,
            rough_bias=0.08, metallic_override=0.0, bump_strength=0.78,
        ),
        "mkvm_polymer_crate_olive": pbr.get_layered_material(
            f"{pfx}_crate_olive", "painted_steel",
            tint=cfg["crate_olive"], climate="none", climate_amount=0.0,
            wealth=0.76, wear=wr * 0.72, uv_scale=0.85, triplanar=True,
            rough_bias=0.10, metallic_override=0.12, bump_strength=0.34,
        ),
        "mkvm_polymer_crate_ochre": pbr.get_layered_material(
            f"{pfx}_crate_ochre", "painted_steel",
            tint=cfg["crate_ochre"], climate="none", climate_amount=0.0,
            wealth=0.78, wear=wr * 0.68, uv_scale=0.85, triplanar=True,
            rough_bias=0.08, metallic_override=0.14, bump_strength=0.32,
        ),
        "mkvm_awning_canvas": pbr.get_layered_material(
            f"{pfx}_awning_canvas", "canvas_tarp",
            tint=cfg["awning"], climate="none", climate_amount=0.0,
            wealth=0.78, wear=wr * 0.65, uv_scale=1.35, triplanar=True,
            rough_bias=0.12, metallic_override=0.0, bump_strength=0.58,
        ),
        "mkvm_pennant_crimson": pbr.get_layered_material(
            f"{pfx}_pennant_crimson", "canvas_tarp",
            tint=cfg["crimson"], climate="none", climate_amount=0.0,
            wealth=0.82, wear=wr * 0.50, uv_scale=1.50, triplanar=True,
            rough_bias=0.10, metallic_override=0.0, bump_strength=0.52,
        ),
        "mkvm_braided_rope": pbr.get_layered_material(
            f"{pfx}_braided_rope", "canvas_tarp",
            tint=cfg["rope"], climate="none", climate_amount=0.0,
            wealth=0.68, wear=wr * 0.85, uv_scale=2.40, triplanar=True,
            rough_bias=0.18, metallic_override=0.0, bump_strength=1.12,
        ),
        "mkvm_steel_grate_deck": pbr.get_layered_material(
            f"{pfx}_steel_grate", "rusty_grate",
            tint=cfg["grate"], climate="none", climate_amount=0.0,
            wealth=0.78, wear=wr * 0.85, uv_scale=1.20, triplanar=True,
            rough_bias=0.02, metallic_override=0.84, bump_strength=0.95,
        ),
        "mkvm_panoramic_glass": pbr.get_glass_material(
            f"{pfx}_pano_glass", tint=cfg["pano_glass"], roughness=0.025, ior=1.50,
        ),
        "mkvm_smoked_glass": pbr.get_glass_material(
            f"{pfx}_smoked_glass", tint=cfg["smoked_glass"], roughness=0.03, ior=1.52,
        ),
        "mkvm_lantern_amber_glow": _make_lantern_glow_shader(
            f"{pfx}_lantern_glow", rgb=cfg["lantern_glow"], strength=7.8,
        ),
        "mkvm_ice_bed_crystal": _make_ice_bed_shader(
            f"{pfx}_ice_bed", tint=cfg["ice_bed"],
        ),
        "mkvm_foliage_cascading": _make_botanical_sss_shader(
            f"{pfx}_foliage_cascading", cfg["foliage_base"], cfg["foliage_tip"], roughness=0.35, subsurf_weight=0.28,
        ),
        "mkvm_foliage_blossom": _make_botanical_sss_shader(
            f"{pfx}_foliage_blossom", cfg["blossom_base"], cfg["blossom_tip"], roughness=0.32, subsurf_weight=0.32,
        ),
        "mkvm_garden_soil": pbr.get_layered_material(
            f"{pfx}_garden_soil", "desert_dirt",
            tint=cfg["soil"], climate="none", climate_amount=0.0,
            wealth=0.52, wear=0.65, uv_scale=1.65, triplanar=True,
            rough_bias=0.18, metallic_override=0.0, bump_strength=1.00,
        ),
        "mkvm_urban_signage_plate": mk._make_atlas_material(
            f"{pfx}_urban_signage", URBAN_SIGNAGE_ATLAS_PATH,
            emission_strength=2.8, roughness=0.18, base_mult=0.52,
        ),
        "mkvm_emissive_warm_led": pbr.get_emissive_material(
            f"{pfx}_emi_warm_led", cfg["warm_led"], strength=8.8,
        ),
        "mkvm_emissive_cyan_nav": pbr.get_emissive_material(
            f"{pfx}_emi_cyan_nav", cfg["cyan_nav"], strength=8.5,
        ),
        "mkvm_emissive_amber_beacon": pbr.get_emissive_material(
            f"{pfx}_emi_amber_beacon", cfg["amber_beacon"], strength=11.5,
        ),
        "mkvm_emissive_status_green": pbr.get_emissive_material(
            f"{pfx}_emi_status_green", cfg["status_green"], strength=8.2,
        ),
    }

    _viewport_hints: dict[str, tuple[tuple[float, float, float], float, float]] = {
        "mkvm_titanium_silver":       (cfg["ti_silver"],    0.90, 0.28),
        "mkvm_anodized_slate":        (cfg["slate"],        0.86, 0.34),
        "mkvm_weathered_cast_iron":   (cfg["cast_iron"],    0.84, 0.54),
        "mkvm_marine_steel_teal":     (cfg["marine_teal"],  0.46, 0.34),
        "mkvm_marine_safety_amber":   (cfg["safety_amber"], 0.28, 0.36),
        "mkvm_hull_composite_white":  (cfg["hull_white"],   0.14, 0.22),
        "mkvm_copper_coolant":        (cfg["copper"],       0.96, 0.26),
        "mkvm_brushed_brass":         (cfg["brass"],        0.96, 0.22),
        "mkvm_arch_concrete":         (cfg["concrete"],     0.02, 0.72),
        "mkvm_weathered_stone":       (cfg["stone"],        0.00, 0.80),
        "mkvm_basalt_plinth":         (cfg["basalt"],       0.06, 0.58),
        "mkvm_teak_deck_wood":        (cfg["teak"],         0.00, 0.52),
        "mkvm_weathered_dock_timber": (cfg["dock_timber"],  0.00, 0.78),
        "mkvm_polymer_crate_olive":   (cfg["crate_olive"],  0.12, 0.56),
        "mkvm_polymer_crate_ochre":   (cfg["crate_ochre"],  0.14, 0.54),
        "mkvm_awning_canvas":         (cfg["awning"],       0.00, 0.82),
        "mkvm_pennant_crimson":       (cfg["crimson"],      0.00, 0.80),
        "mkvm_braided_rope":          (cfg["rope"],         0.00, 0.88),
        "mkvm_steel_grate_deck":      (cfg["grate"],        0.84, 0.50),
        "mkvm_panoramic_glass":       (cfg["pano_glass"],   0.05, 0.04),
        "mkvm_smoked_glass":          (cfg["smoked_glass"], 0.05, 0.05),
        "mkvm_lantern_amber_glow":    (cfg["lantern_glow"], 0.00, 0.35),
        "mkvm_ice_bed_crystal":       (cfg["ice_bed"],      0.00, 0.14),
        "mkvm_garden_soil":           (cfg["soil"],         0.00, 0.90),
        "mkvm_urban_signage_plate":   ((0.12, 0.16, 0.22),  0.10, 0.18),
        "mkvm_emissive_warm_led":     (cfg["warm_led"],     0.00, 0.15),
        "mkvm_emissive_cyan_nav":     (cfg["cyan_nav"],     0.00, 0.15),
        "mkvm_emissive_amber_beacon": (cfg["amber_beacon"], 0.00, 0.15),
        "mkvm_emissive_status_green": (cfg["status_green"], 0.00, 0.15),
    }
    for k, (rgb, met, rgh) in _viewport_hints.items():
        if k in extra:
            _set_viewport_pbr(extra[k], rgb, met, rgh)

    mats.update(extra)
    if overrides:
        mats.update(overrides)
    return mats


# ---------------------------------------------------------------------------
# Verticality, Back-Alley & Maritime Hard-Surface + Marine Hull CAD Builder
# ---------------------------------------------------------------------------
def _rot_mat(rot: tuple[float, float, float]) -> Matrix:
    if rot == (0.0, 0.0, 0.0):
        return Matrix.Identity(4)
    return Euler(rot, "XYZ").to_matrix().to_4x4()


class VertMaritimeMicroBuilder(mk.MicroBuilder):
    """Extends `micro_kit.MicroBuilder` with 52 vertical/alley/maritime PBR slots,
    `urban_storefront_signage_atlas.png` support, multi-station marine hull lofting,
    helical rope/cable coil sweeps, axial impeller fans, and cascading botanicals.
    """

    def _tag(self, faces, mat: str) -> None:
        idx = MKVM_SLOT_IDX[mat]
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
            mat = "mkvm_urban_signage_plate"
            uv_rect = get_urban_signage_uv(region)
        else:
            mat = "mk_signage_plate"
            uv_rect = mk.get_signage_uv(region)
        self.atlas_quads.append((pts, mat, uv_rect))

    def loft_sections(
        self,
        sections: list[list[tuple[float, float, float]]],
        mat: str = "mkvm_hull_composite_white",
        bucket: str = "smooth",
        cap_start: bool = True,
        cap_end: bool = True,
        closed_ring: bool = True,
    ) -> None:
        """Lofts smoothly across arbitrary 3D cross-section rings of equal vertex count (ideal for hydrofoil hulls)."""
        if len(sections) < 2:
            return
        n = len(sections[0])
        if n < 3:
            return
        bm = self._bm(bucket)
        rings = [[bm.verts.new(self.xform @ Vector(p)) for p in sec] for sec in sections]
        faces = []
        edge_count = n if closed_ring else n - 1
        for k in range(len(rings) - 1):
            r0, r1 = rings[k], rings[k + 1]
            for i in range(edge_count):
                j = (i + 1) % n
                try:
                    faces.append(bm.faces.new([r0[i], r0[j], r1[j], r1[i]]))
                except ValueError:
                    pass
        if closed_ring and cap_start:
            try:
                faces.append(bm.faces.new(list(reversed(rings[0]))))
            except ValueError:
                pass
        if closed_ring and cap_end:
            try:
                faces.append(bm.faces.new(rings[-1]))
            except ValueError:
                pass
        self._tag(faces, mat)

    def helical_coil(
        self,
        center: tuple[float, float, float],
        r_start: float,
        r_end: float,
        z_start: float,
        z_end: float,
        turns: float = 3.5,
        tube_r: float = 0.036,
        segs_per_turn: int = 20,
        ring_segs: int = 10,
        mat: str = "mkvm_braided_rope",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Sweeps a clean 3D spiral or helical rope/cable coil (mooring hawser pile, cable reel, winch drum)."""
        steps = max(12, int(round(turns * segs_per_turn)))
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        pts: list[Vector] = []
        for i in range(steps + 1):
            t = i / steps
            ang = t * turns * 2.0 * math.pi
            rad = r_start + (r_end - r_start) * t
            zz = z_start + (z_end - z_start) * t
            pts.append(Vector((math.cos(ang) * rad, math.sin(ang) * rad, zz)))
        self.sweep_polyline(pts, radius=tube_r, ring_segs=ring_segs, mat=mat, bucket="smooth", cap_ends=True)
        self.pop_xform()

    def axial_fan_unit(
        self,
        center: tuple[float, float, float],
        radius: float = 0.34,
        depth: float = 0.14,
        n_blades: int = 7,
        rot: tuple[float, float, float] = (math.pi * 0.5, 0.0, 0.0),
        shroud_mat: str = "mkvm_anodized_slate",
        blade_mat: str = "mkvm_titanium_silver",
        guard_mat: str = "mkvm_weathered_cast_iron",
    ) -> None:
        """Detailed recessed industrial axial condenser fan with pitched 3D blades, hub & wire guard cage."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        # Outer shroud ring & central motor hub
        self.ring((0.0, 0.0, 0.0), radius * 1.06, radius * 0.92, depth, shroud_mat, segs=18, bucket="smooth")
        self.cylinder((0.0, 0.0, -depth * 0.10), radius * 0.28, depth * 0.65, shroud_mat, segs=14, bucket="smooth")
        self.cylinder((0.0, 0.0, depth * 0.22), radius * 0.16, 0.022, "mkvm_brushed_brass", segs=12, bucket="smooth")
        # Pitched aerodynamic fan blades (clean smooth-faceted blades without excessive bevel bloat)
        for bi in range(n_blades):
            a = 2.0 * math.pi * bi / n_blades
            self.push_xform(Matrix.Rotation(a, 4, "Z"))
            self.box(
                (radius * 0.56, 0.0, -depth * 0.06),
                (radius * 0.62, radius * 0.24, 0.014),
                blade_mat, bucket="raw", rot=(math.radians(28.0), 0.0, 0.0),
            )
            self.pop_xform()
        # Concentric wire safety guard rings + 4 radial cross-wires on front (+Z)
        for gr in (0.38, 0.64, 0.88):
            self.ring((0.0, 0.0, depth * 0.44), radius * gr + 0.008, radius * gr - 0.008, 0.014, guard_mat, segs=16, bucket="raw")
        for ri in range(4):
            a = ri * math.pi * 0.25
            ca, sa = math.cos(a), math.sin(a)
            self.tube((-ca * radius * 0.96, -sa * radius * 0.96, depth * 0.46),
                      (ca * radius * 0.96, sa * radius * 0.96, depth * 0.46), 0.007, guard_mat, segs=6)
        self.pop_xform()

    def sculpted_leaf(
        self,
        origin: tuple[float, float, float],
        direction: tuple[float, float, float],
        length: float = 0.22,
        width: float = 0.075,
        arch: float = 0.045,
        fold_v: float = 0.012,
        roll_rad: float = 0.0,
        mat: str = "mkvm_foliage_cascading",
        segs_len: int = 3,
    ) -> None:
        """True 3D arched V-folded botanical leaf blade (upright OR cascading downward!)."""
        d = Vector(direction)
        if d.length < 1e-5:
            d = Vector((0.0, -1.0, 0.3))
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
                wp = width * 0.08
            elif i == segs_len:
                wp = width * 0.016
            za = arch * (math.sin(t * math.pi) - 0.48 * (t ** 2.0))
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

    def cascading_greenery_cluster(
        self,
        center: tuple[float, float, float],
        radius: float = 0.32,
        height: float = 0.38,
        cascade_dir: tuple[float, float] = (0.0, -1.0),
        n_upright: int = 18,
        n_drape: int = 10,
        leaf_mat: str = "mkvm_foliage_cascading",
        blossom_mat: str | None = "mkvm_foliage_blossom",
        seed: float = 0.0,
    ) -> None:
        """Dense botanical planter clump with upright fronds, drooping waterfall vines & accent blossoms."""
        cx, cy, cz = center
        for i in range(n_upright):
            tier = i % 3
            a = (2.0 * math.pi * i / max(1, n_upright)) * 2.39996 + seed
            r_off = radius * (0.12 + 0.40 * (tier / 2.0))
            ox = cx + math.cos(a) * r_off
            oy = cy + math.sin(a) * r_off
            oz = cz + 0.02 + tier * 0.035
            elev = 0.42 + (2 - tier) * 0.30
            llen = height * (0.72 + 0.30 * ((i % 4) / 3.0))
            self.sculpted_leaf(
                (ox, oy, oz), (math.cos(a), math.sin(a), elev),
                length=llen, width=llen * 0.28, arch=llen * 0.24, fold_v=0.010,
                roll_rad=((i % 3) - 1) * 0.24, mat=leaf_mat, segs_len=3,
            )
        # Cascading waterfall tendrils draping over planter lip in cascade_dir
        cdx, cdy = cascade_dir
        cd_len = math.hypot(cdx, cdy)
        if cd_len > 1e-4 and n_drape > 0:
            cdx, cdy = cdx / cd_len, cdy / cd_len
            px, py = -cdy, cdx
            for di in range(n_drape):
                frac = (di / max(1, n_drape - 1)) * 2.0 - 1.0
                ox = cx + cdx * (radius * 0.72) + px * (frac * radius * 0.78)
                oy = cy + cdy * (radius * 0.72) + py * (frac * radius * 0.78)
                oz = cz + 0.04
                dlen = height * (0.95 + 0.45 * ((di % 3) / 2.0))
                self.sculpted_leaf(
                    (ox, oy, oz), (cdx * 0.65 + px * frac * 0.22, cdy * 0.65 + py * frac * 0.22, -0.78),
                    length=dlen, width=0.088, arch=0.055, fold_v=0.011,
                    roll_rad=frac * 0.30, mat=leaf_mat, segs_len=3,
                )
        if blossom_mat is not None:
            for bi in range(4):
                ba = seed + bi * 1.57 + 0.35
                br = radius * 0.38
                bx, by = cx + math.cos(ba) * br, cy + math.sin(ba) * br
                top = (bx + math.cos(ba) * 0.05, by + math.sin(ba) * 0.05, cz + height * 0.88)
                self.tube((bx, by, cz + 0.03), top, 0.008, leaf_mat, segs=6)
                for pi in range(4):
                    pa = ba + pi * 1.57
                    self.sculpted_leaf(
                        top, (math.cos(pa) * 0.85, math.sin(pa) * 0.85, 0.42),
                        length=0.095, width=0.052, arch=0.018, fold_v=0.007,
                        mat=blossom_mat, segs_len=2,
                    )

    def _build_bucket_obj(
        self,
        bucket: str,
        bm: bmesh.types.BMesh,
        theme_mats: dict[str, bpy.types.Material],
    ) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for slot_name in MKVM_SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg = MKVM_BUCKETS[bucket]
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
                f.material_index = MKVM_SLOT_IDX[mat]
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_atlas")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in MKVM_SLOTS:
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
            raise RuntimeError(f"VertMaritimeMicroBuilder '{self.name}' produced zero geometry")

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
        slot_keys = [MKVM_SLOTS[i] for i in used_indices]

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
# CATEGORY 1 — MULTI-LEVEL VERTICAL CONNECTORS & ROOFTOP LIFE (Parts 1 - 10)
# ===========================================================================

def build_mkvm_enclosed_glass_skybridge_8m(b: VertMaritimeMicroBuilder) -> None:
    """1. Tier-3 AAA 8m spanning enclosed architectural titanium-and-louver pedestrian skybridge (100% opaque Nanite,
    ZERO glass) w/ structural rib arches, haunch gussets, acoustic sun-baffle bays, deck trench grates & conduit spine."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    # Deep aerodynamic trapezoidal under-deck structural hull spine (Z=0.0..0.46) spanning full 8.0m along X
    belly_yz = [
        (-1.26, 0.00), (1.26, 0.00), (1.88, 0.44), (1.88, 0.56),
        (-1.88, 0.56), (-1.88, 0.44),
    ]
    b.extrude_poly(belly_yz, 7.96, axis="X", center=(0.0, 0.0, 0.0), mat="mkvm_anodized_slate", bucket="heavy")

    # Under-deck parallel utility truss rails, braided conduit looms, junction boxes & belly lighting!
    for sy in (-0.82, 0.82):
        b.box((0.0, sy, 0.03), (7.84, 0.14, 0.08), "mkvm_titanium_silver", bucket="mech")
        t3.add_rivet_seam_strip(a, p0=(-3.75, sy * 1.92, 0.30), p1=(3.75, sy * 1.92, 0.30), width=0.044, thick=0.008, pitch=0.26, up=(0.0, 1.0 if sy > 0 else -1.0, -0.5))
    for sy in (-0.32, 0.32):
        b.tube((-3.92, sy, 0.045), (3.92, sy, 0.045), 0.042, "mkvm_weathered_cast_iron", segs=12)
    b.box((0.0, 0.0, 0.008), (7.60, 0.12, 0.018), "mkvm_emissive_warm_led", bucket="raw")
    for sx_j in (-2.40, 2.40):
        t3.add_cable_gland_junction_box(a, center=(sx_j, -1.36, 0.24), width=0.34, height=0.20, depth=0.085, glands_bottom=3, glands_side=1)
        t3.add_braided_hose_loom(a, p0=(sx_j - 0.85, -1.32, 0.20), p1=(sx_j - 0.30, -1.42, 0.16), p2=(sx_j + 0.30, -1.42, 0.16), p3=(sx_j + 0.85, -1.32, 0.20), radius=0.016, strands=2, segs=14, ring_segs=8, n_clamps=2)

    # Walkable interior architectural concrete & basalt-bordered pedestrian floor deck (Z=0.46..0.56)
    b.box((0.0, 0.0, 0.53), (7.96, 2.74, 0.08), "mkvm_arch_concrete", bucket="plate")
    for sy in (-1.58, 1.58):
        b.box((0.0, sy, 0.54), (7.96, 0.46, 0.09), "mkvm_basalt_plinth", bucket="plate")
    # Recessed twin continuous floor guide light channels + flush floor utility drainage trench grates
    for sy in (-1.28, 1.28):
        b.box((0.0, sy, 0.578), (7.86, 0.055, 0.014), "mkvm_emissive_cyan_nav", bucket="raw")
        b.box((0.0, sy * 1.18, 0.572), (7.86, 0.025, 0.014), "mkvm_brushed_brass", bucket="fine")
    for ex in (-3.0, -1.0, 1.0, 3.0):
        b.box((ex, 0.0, 0.574), (0.055, 2.52, 0.012), "mkvm_titanium_silver", bucket="fine")
    for tx in (-2.0, 2.0):
        t3.add_grated_trench_frame(a, center=(tx, 0.0, 0.568), length=1.60, width=0.28, depth=0.04, bar_pitch=0.07, rot=(0.0, 0.0, math.pi * 0.5))

    # 5 Sculpted faceted-octagonal titanium structural rib arches spanning Y=-1.92..+1.92, Z=0.44..3.64!
    rib_xs = (-3.86, -1.93, 0.0, 1.93, 3.86)
    arch_pts = [
        (-1.90, 0.48), (-2.04, 1.45), (-1.94, 2.66), (-1.22, 3.48),
        ( 0.00, 3.64),
        ( 1.22, 3.48), ( 1.94, 2.66), ( 2.04, 1.45), ( 1.90, 0.48),
    ]
    for rx in rib_xs:
        is_end = abs(rx) > 3.5
        rib_w = 0.24 if is_end else 0.16
        rib_d = 0.22 if is_end else 0.16
        for i in range(len(arch_pts) - 1):
            y0, z0 = arch_pts[i]
            y1, z1 = arch_pts[i + 1]
            b.beam((rx, y0, z0), (rx, y1, z1), rib_w, rib_d, "mkvm_titanium_silver", bucket="plate")
            b.beam((rx, y0 * 0.94, z0 - 0.05), (rx, y1 * 0.94, z1 - 0.05), rib_w * 0.65, 0.07, "mkvm_anodized_slate", bucket="mech")
        for sy in (-1.0, 1.0):
            b.chamfer_box((rx, sy * 1.96, 0.62), (rib_w + 0.06, 0.24, 0.34), cut=0.04, mat="mkvm_anodized_slate", bucket="mech")
            if is_end or rx == 0.0:
                t3.add_gusset_bracket_rib(a, center=(rx, sy * 1.78, 0.58), length=0.22, height=0.28, thick=0.020, flange_w=0.058, lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5 if sy > 0 else math.pi * 0.5))
            b.hex_bolt((rx, sy * 2.09, 0.68), rot=(sy * math.pi * 0.5, 0.0, 0.0), radius=0.022, mat="mkvm_brushed_brass")
            b.hex_bolt((rx, sy * 2.09, 0.54), rot=(sy * math.pi * 0.5, 0.0, 0.0), radius=0.022, mat="mkvm_brushed_brass")
            b.box((rx, sy * 2.07, 1.46), (0.045, 0.022, 0.36), "mkvm_emissive_warm_led", bucket="raw")

    # Longitudinal upper roof spine fairing, coping drip trim, acoustic composite ceiling coffers & light strips!
    roof_yz = [(-1.18, 3.42), (1.18, 3.42), (0.94, 3.68), (-0.94, 3.68)]
    b.extrude_poly(roof_yz, 7.98, axis="X", center=(0.0, 0.0, 0.0), mat="mkvm_titanium_silver", bucket="plate")
    b.box((0.0, 0.0, 3.39), (7.86, 1.92, 0.08), "mkvm_hull_composite_white", bucket="plate")
    for sy in (-0.72, 0.72):
        b.box((0.0, sy, 3.345), (7.74, 0.085, 0.022), "mkvm_emissive_warm_led", bucket="raw")
        t3.add_architectural_coping_drip_trim(a, center=(0.0, sy * 1.28, 3.66), length=7.84, width=0.22, height=0.08, joints=3)
    for sy in (-1.0, 1.0):
        b.box((0.0, sy * 1.88, 0.64), (7.96, 0.14, 0.16), "mkvm_anodized_slate", bucket="mech")
        b.box((0.0, sy * 1.96, 1.46), (7.96, 0.10, 0.09), "mkvm_anodized_slate", bucket="mech")
        b.box((0.0, sy * 1.88, 2.66), (7.96, 0.12, 0.11), "mkvm_anodized_slate", bucket="mech")
        b.box((0.0, sy * 1.94, 0.52), (7.70, 0.020, 0.032), "mkvm_emissive_cyan_nav", bucket="raw")
        hr_y = sy * 1.66
        b.tube((-3.92, hr_y, 1.42), (3.92, hr_y, 1.42), 0.024, "mkvm_titanium_silver", segs=12)
        for rx in rib_xs:
            b.tube((rx, sy * 1.88, 1.42), (rx, hr_y, 1.42), 0.016, "mkvm_brushed_brass", segs=8)

    # 100% OPAQUE Architectural Armored Spandrels, Open-Slat Sun-Baffle Louvers & Composite Skylight Ribs (ZERO glass!)
    for bi in range(4):
        bx = -2.895 + bi * 1.93
        bay_w = 1.78
        for sy in (-1.0, 1.0):
            # Lower sloped armored titanium-and-slate spandrel w/ bolted inspection plate
            b.chamfer_box((bx, sy * 1.92, 1.04), (bay_w, 0.056, 0.78), cut=0.016, mat="mkvm_anodized_slate", bucket="plate", rot=(sy * math.radians(-8.0), 0.0, 0.0))
            if bi in (0, 3):
                t3.add_recessed_hex_bolt_plate(a, center=(bx, sy * 1.96, 1.04), width=0.52, height=0.24, thick=0.016, cols=3, rows=2, rot=(-sy * math.pi * 0.5, 0.0, 0.0))
            # Main tall observation bay: open-slat architectural titanium/brass sun-baffle louvers + twin vertical mullions!
            t3.add_angled_louver_vent_grille(a, center=(bx, sy * 1.94, 2.06), width=bay_w - 0.14, height=1.10, depth=0.068, blade_count=6, angle_deg=18.0, rot=(sy * math.radians(5.0), 0.0, 0.0 if sy < 0 else math.pi))
            for mx in (-0.52, 0.52):
                b.chamfer_box((bx + mx, sy * 1.93, 2.06), (0.065, 0.095, 1.18), cut=0.012, mat="mkvm_titanium_silver", bucket="mech", rot=(sy * math.radians(5.0), 0.0, 0.0))
            # Upper angled composite roof skylight coffer w/ acoustic ribs (REPLACES mkvm_smoked_glass!)
            b.chamfer_box((bx, sy * 1.54, 3.06), (bay_w, 0.052, 0.96), cut=0.016, mat="mkvm_hull_composite_white", bucket="plate", rot=(sy * math.radians(42.0), 0.0, 0.0))
            b.box((bx, sy * 1.57, 3.06), (bay_w - 0.12, 0.024, 0.18), "mkvm_anodized_slate", bucket="mech", rot=(sy * math.radians(42.0), 0.0, 0.0))


def build_mkvm_open_mezzanine_catwalk_6m(b: VertMaritimeMicroBuilder) -> None:
    """2. Tier-3 AAA Cantilevered 6m perforated steel-grate upper walkway deck (100% opaque Nanite, exact
    walkable grate Z=0.96 preserved) w/ web gussets, anchor bolt plates, hooded MFD terminal & under-deck manifolds."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    # Rear building-mount horizontal anchor ledger channel at Y=+1.24, Z=0.0..1.04!
    b.box((0.0, 1.22, 0.88), (6.00, 0.14, 0.28), "mkvm_anodized_slate", bucket="heavy")
    b.box((0.0, 1.24, 0.16), (6.00, 0.12, 0.24), "mkvm_weathered_cast_iron", bucket="heavy")

    # 4 heavy triangulated cantilevered under-deck structural brackets supporting deck at Z=0.90!
    b_xs = (-2.55, -0.85, 0.85, 2.55)
    for bx in b_xs:
        b.chamfer_box((bx, 1.24, 0.52), (0.28, 0.08, 1.02), cut=0.03, mat="mkvm_weathered_cast_iron", bucket="plate")
        t3.add_recessed_hex_bolt_plate(a, center=(bx, 1.195, 0.52), width=0.24, height=0.46, thick=0.016, cols=2, rows=3, rot=(math.pi * 0.5, 0.0, 0.0))
        b.ibeam((bx, 1.20, 0.82), (bx, -1.24, 0.82), depth=0.18, flange_w=0.14, mat="mkvm_anodized_slate", bucket="mech")
        b.beam((bx, 1.18, 0.14), (bx, -1.02, 0.78), 0.11, 0.13, "mkvm_titanium_silver", bucket="plate")
        # Tier-3 structural web gusset reinforcing ledger root joint
        t3.add_gusset_bracket_rib(a, center=(bx, 1.15, 0.54), length=0.30, height=0.26, thick=0.022, flange_w=0.064, lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5))
        for cy, cz in ((1.14, 0.16), (-0.96, 0.76)):
            b.chamfer_box((bx, cy, cz), (0.19, 0.16, 0.16), cut=0.025, mat="mkvm_weathered_cast_iron", bucket="plate")
            b.cylinder((bx, cy, cz), 0.032, 0.24, "mk_chrome", segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.beam((bx, 0.08, 0.44), (bx, 0.08, 0.78), 0.06, 0.07, "mkvm_anodized_slate", bucket="mech")

    # Longitudinal front fascia C-channels, rivet seam strip, under-deck utility pipes, flanged manifold & looms!
    b.c_channel((-3.00, -1.24, 0.86), (3.00, -1.24, 0.86), depth=0.22, flange_w=0.11, thick=0.028, mat="mkvm_anodized_slate", bucket="plate")
    b.box((0.0, -1.30, 0.86), (5.86, 0.018, 0.065), "mkvm_marine_safety_amber", bucket="fine")
    t3.add_rivet_seam_strip(a, p0=(-2.88, -1.302, 0.94), p1=(2.88, -1.302, 0.94), width=0.036, thick=0.008, pitch=0.18, up=(0.0, -1.0, 0.0))
    b.box((0.0, -1.12, 0.73), (5.72, 0.048, 0.020), "mkvm_emissive_warm_led", bucket="raw")
    for py in (0.35, 0.62):
        b.tube((-2.98, py, 0.66), (2.98, py, 0.66), 0.036, "mkvm_titanium_silver", segs=12)
    t3.add_flanged_pipe_elbow_manifold(a, center=(-1.70, 0.48, 0.56), pipe_r=0.042, bend_r=0.12, angle_deg=90.0, bolt_count=6, rot=(0.0, math.pi * 0.5, 0.0))
    t3.add_rotary_handwheel_valve(a, center=(-1.70, 0.32, 0.56), radius=0.09, spokes=5, stem_h=0.10, rot=(math.pi * 0.5, 0.0, 0.0))
    for sx_j in (-1.70, 1.70):
        t3.add_cable_gland_junction_box(a, center=(sx_j, -1.04, 0.62), width=0.28, height=0.20, depth=0.085, glands_bottom=3, glands_side=1)
        t3.add_braided_hose_loom(a, p0=(sx_j - 0.65, -0.82, 0.68), p1=(sx_j - 0.25, -0.96, 0.56), p2=(sx_j + 0.25, -0.96, 0.56), p3=(sx_j + 0.65, -0.82, 0.68), radius=0.015, strands=2, segs=14, ring_segs=8, n_clamps=2)

    # 4 Bays of TRUE 3D perforated open-bar steel grating deck (exact walkable Z=0.96!) + safety lanyard D-rings
    for gi in range(4):
        gx = -2.23 + gi * 1.487
        b.perforated_grate(
            (gx, -0.02, 0.96), sx=1.44, sy=2.34, thick=0.046,
            cell_x=0.22, cell_y=0.21, bar_t=0.018,
            mat="mkvm_steel_grate_deck", frame_mat="mkvm_anodized_slate",
        )
    for tx in (-2.00, 0.0, 2.00):
        t3.add_tie_down_d_ring_recess(a, center=(tx, 1.02, 0.980), size=0.15, depth=0.024, ring_r=0.044)

    # Safety toe-kick guard plate + bolted industrial handrails along front edge (Y=-1.24, Z=0.98..2.08)!
    b.box((0.0, -1.22, 1.07), (5.96, 0.032, 0.16), "mkvm_anodized_slate", bucket="plate")
    post_xs = (-2.92, -1.75, -0.58, 0.58, 1.75, 2.92)
    for px in post_xs:
        if abs(px) > 1.5:
            t3.add_machined_anchor_flange(a, center=(px, -1.24, 0.985), outer_r=0.082, inner_r=0.040, height=0.042, bolt_count=6, gusset_count=4)
        else:
            b.chamfer_box((px, -1.24, 1.00), (0.14, 0.14, 0.04), cut=0.02, mat="mkvm_weathered_cast_iron", bucket="mech")
            b.hex_bolt((px - 0.04, -1.24, 1.03), radius=0.012, mat="mkvm_brushed_brass")
            b.hex_bolt((px + 0.04, -1.24, 1.03), radius=0.012, mat="mkvm_brushed_brass")
        b.chamfer_box((px, -1.24, 1.54), (0.068, 0.085, 1.06), cut=0.014, mat="mkvm_anodized_slate", bucket="mech")
        for rz in (1.36, 1.66):
            b.cylinder((px, -1.24, rz), 0.022, 0.11, "mk_chrome", segs=10, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    b.tube((-2.98, -1.24, 2.08), (2.98, -1.24, 2.08), 0.028, "mkvm_titanium_silver", segs=14)
    b.tube((-2.96, -1.24, 1.66), (2.96, -1.24, 1.66), 0.016, "mk_chrome", segs=10)
    b.tube((-2.96, -1.24, 1.36), (2.96, -1.24, 1.36), 0.016, "mk_chrome", segs=10)
    b.box((0.0, -1.20, 2.045), (5.76, 0.018, 0.016), "mkvm_emissive_cyan_nav", bucket="raw")
    # Tier-3 hooded mezzanine status MFD terminal (right stanchion) + access keypad (left stanchion) facing walkway (+Y)!
    t3.add_recessed_mfd_bezel_screen(a, center=(1.75, -1.16, 1.64), width=0.36, height=0.28, depth=0.048, tile="airlock_status", hood_depth=0.032, rot=(0.0, 0.0, math.pi))
    t3.add_keypad_access_terminal(a, center=(-1.75, -1.16, 1.54), width=0.16, height=0.24, depth=0.042, rot=(0.0, 0.0, math.pi))


def build_mkvm_narrow_alley_stair_flight_4m(b: VertMaritimeMicroBuilder) -> None:
    """3. Tier-3 AAA Compact 3.2m-wide weathered stone-and-steel neighborhood back-alley staircase flight (100% opaque
    Nanite, exact 10-step tread & Z=1.80 landing preserved) w/ coping trim, grated catch trenches, louvers & strobes."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    n_steps = 10
    step_d = 0.32
    step_h = 0.18
    clear_w = 2.60
    wall_t = 0.30

    cheek_yz = [
        (-2.28, 0.00), (2.28, 0.00), (2.28, 2.74), (0.94, 2.74),
        (-2.28, 1.06),
    ]
    slope_ang = math.atan2(2.76 - 1.08, 0.96 - (-2.28))
    for sx in (-(clear_w * 0.5 + wall_t * 0.5), +(clear_w * 0.5 + wall_t * 0.5)):
        side = -1.0 if sx < 0 else 1.0
        b.extrude_poly(cheek_yz, wall_t, axis="X", center=(sx, 0.0, 0.0), mat="mkvm_weathered_stone", bucket="heavy")
        # Tier-3 architectural watershed coping drip trim along sloped cheek top & upper landing parapet
        b.beam((sx, -2.28, 1.08), (sx, 0.96, 2.76), wall_t + 0.06, 0.09, "mkvm_basalt_plinth", bucket="plate")
        t3.add_architectural_coping_drip_trim(a, center=(sx, -0.66, 1.94), length=3.48, width=wall_t + 0.04, height=0.075, joints=2, rot=(0.0, -slope_ang, math.pi * 0.5))
        t3.add_architectural_coping_drip_trim(a, center=(sx, 1.62, 2.78), length=1.34, width=wall_t + 0.04, height=0.085, joints=1, rot=(0.0, 0.0, math.pi * 0.5))

        # Recessed dark anodized wall-strip lighting channel + rivet seam strips along inner stair wall!
        in_x = sx - side * (wall_t * 0.5 - 0.01)
        out_x = sx + side * (wall_t * 0.5 + 0.005)
        b.beam((in_x, -2.14, 0.52), (in_x, 0.88, 2.24), 0.045, 0.085, "mkvm_anodized_slate", bucket="mech")
        b.beam((in_x - side * 0.015, -2.08, 0.51), (in_x - side * 0.015, 0.84, 2.23), 0.022, 0.032, "mkvm_emissive_warm_led", bucket="raw")
        t3.add_rivet_seam_strip(a, p0=(in_x - side * 0.012, -2.04, 0.62), p1=(in_x - side * 0.012, 0.82, 2.34), width=0.034, thick=0.007, pitch=0.18, up=(-side, 0.0, 0.0))
        b.box((in_x, 1.60, 2.26), (0.045, 1.18, 0.075), "mkvm_anodized_slate", bucket="mech")
        b.box((in_x - side * 0.016, 1.60, 2.25), (0.020, 1.10, 0.030), "mkvm_emissive_warm_led", bucket="raw")

        # Outer cheek flank sub-vault HVAC louver vents, utility junction boxes & conduit looms
        rot_out = (0.0, 0.0, math.pi * 0.5 if side > 0 else -math.pi * 0.5)
        t3.add_angled_louver_vent_grille(a, center=(out_x, 0.60, 0.72), width=0.72, height=0.44, depth=0.045, blade_count=7, angle_deg=26.0, rot=rot_out)
        t3.add_angled_louver_vent_grille(a, center=(out_x, 1.62, 1.32), width=0.68, height=0.44, depth=0.045, blade_count=7, angle_deg=26.0, rot=rot_out)
        t3.add_cable_gland_junction_box(a, center=(out_x, -0.58, 0.56), width=0.30, height=0.24, depth=0.08, glands_bottom=3, glands_side=1, rot=rot_out)
        t3.add_braided_hose_loom(
            a, p0=(out_x, -0.44, 0.56), p1=(out_x + side * 0.02, 0.05, 0.62), p2=(out_x + side * 0.02, 0.50, 1.18), p3=(out_x, 1.10, 1.32),
            radius=0.014, strands=2, segs=16, ring_segs=8, n_clamps=2,
        )

        # Heavy bolted industrial steel wall-mounted handrail along inner wall + recessed anchor bolt plates!
        rail_x = sx - side * (wall_t * 0.5 + 0.085)
        b.tube((rail_x, -2.18, 0.96), (rail_x, 0.96, 2.66), 0.024, "mkvm_weathered_cast_iron", segs=12)
        b.tube((rail_x, 0.96, 2.66), (rail_x, 2.18, 2.66), 0.024, "mkvm_weathered_cast_iron", segs=12)
        for ti in range(5):
            frac = ti / 4.0
            ry = -2.04 + frac * 2.92
            rz = 0.96 + frac * 1.66
            b.tube((in_x, ry, rz), (rail_x, ry, rz), 0.015, "mkvm_brushed_brass", segs=8)
            t3.add_recessed_hex_bolt_plate(a, center=(in_x, ry, rz), width=0.11, height=0.11, thick=0.012, cols=2, rows=2, bolt_r=0.006, rot=(0.0, -side * math.pi * 0.5, 0.0))
        b.tube((in_x, 1.98, 2.66), (rail_x, 1.98, 2.66), 0.015, "mkvm_brushed_brass", segs=8)

        # Compact armored corner step-marker light bollard w/ Fresnel amber beacon (strictly <= Z=3.12m)
        for by, bz in ((-2.18, 1.14), (2.16, 2.84)):
            b.chamfer_box((sx, by, bz + 0.07), (0.20, 0.20, 0.14), cut=0.03, mat="mkvm_anodized_slate", bucket="mech")
            t3.add_fresnel_strobe_beacon(a, center=(sx, by, bz + 0.135), radius=0.068, height=0.145, guard_posts=4, emitter_mat="emi_amber")

    # Alley security keypad intercom at upper right landing wall
    t3.add_keypad_access_terminal(a, center=(1.29, 1.56, 2.38), width=0.16, height=0.24, depth=0.042, rot=(0.0, 0.0, -math.pi * 0.5))

    # Solid sloped architectural concrete core slab underneath stairs & upper landing
    core_yz = [(-2.22, 0.00), (2.22, 0.00), (2.22, 1.68), (0.95, 1.68), (-2.22, 0.14)]
    b.extrude_poly(core_yz, clear_w + 0.04, axis="X", center=(0.0, 0.0, 0.0), mat="mkvm_arch_concrete", bucket="heavy")

    # 10 Heavy beveled weathered stone treads w/ bolted dark-steel anti-slip tread nosings!
    for i in range(n_steps):
        y0 = -2.25 + i * step_d
        yc = y0 + step_d * 0.5
        z_top = (i + 1) * step_h
        b.chamfer_box((0.0, yc, z_top - step_h * 0.5), (clear_w, step_d + 0.03, step_h), cut=0.015, mat="mkvm_weathered_stone", bucket="plate")
        b.box((0.0, y0 + 0.032, z_top + 0.005), (clear_w - 0.06, 0.056, 0.014), "mkvm_anodized_slate", bucket="fine")
        b.box((0.0, y0 - 0.006, z_top - 0.028), (clear_w - 0.18, 0.014, 0.018), "mkvm_emissive_warm_led", bucket="raw")
        for hx in (-1.05, 0.0, 1.05):
            b.hex_bolt((hx, y0 + 0.032, z_top + 0.012), radius=0.010, height=0.008, mat="mkvm_brushed_brass", washer=False)

    # Upper alley landing stone slab (Y=0.95..2.25, Z=1.80) w/ Tier-3 recessed cast-iron trench drain grate!
    b.chamfer_box((0.0, 1.60, 1.72), (clear_w, 1.32, 0.16), cut=0.02, mat="mkvm_weathered_stone", bucket="plate")
    t3.add_grated_trench_frame(a, center=(0.0, 1.14, 1.795), length=clear_w - 0.12, width=0.28, depth=0.045, bar_pitch=0.065)
    t3.add_grated_trench_frame(a, center=(0.0, 2.02, 1.795), length=clear_w - 0.12, width=0.22, depth=0.045, bar_pitch=0.065)


def build_mkvm_exterior_glass_lift_shaft_12m(b: VertMaritimeMicroBuilder) -> None:
    """4. Tier-3 AAA 12m vertical exterior architectural turbolift shaft (100% opaque Nanite, ZERO glass)
    w/ louvered structural bay frames, guide rails, lift car, sliding door tracks, hooded MFD, keypad & anchor flanges."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    # Grounded chamfered concrete & basalt anchor plinth at Z=0..0.38m (footprint 3.36 x 3.36m)
    b.chamfer_box((0.0, 0.0, 0.19), (3.36, 3.36, 0.38), cut=0.26, mat="mkvm_anodized_slate", bucket="heavy")
    b.box((0.0, 0.0, 0.39), (2.78, 2.78, 0.06), "mkvm_steel_grate_deck", bucket="plate")
    t3.add_grated_trench_frame(a, center=(0.0, -1.24, 0.415), length=2.10, width=0.28, depth=0.042, bar_pitch=0.065)

    # 4 heavy vertical chamfered brushed-titanium corner structural columns rising Z=0.34..12.00m + anchor flanges!
    col_off = 1.48
    for sx in (-col_off, col_off):
        for sy in (-col_off, col_off):
            b.chamfer_box((sx, sy, 6.17), (0.26, 0.26, 11.66), cut=0.05, mat="mkvm_titanium_silver", bucket="plate")
            b.box((sx * 1.07, sy * 1.07, 6.17), (0.07, 0.07, 11.40), "mkvm_anodized_slate", bucket="mech")
            t3.add_machined_anchor_flange(a, center=(sx, sy, 0.38), outer_r=0.20, inner_r=0.11, height=0.065, bolt_count=6, gusset_count=4)
        t3.add_rivet_seam_strip(a, p0=(sx, -col_off - 0.132, 0.65), p1=(sx, -col_off - 0.132, 11.65), width=0.044, thick=0.008, pitch=0.55, up=(0.0, -1.0, 0.0))

    # 5 horizontal structural perimeter collar rings at 3.0m floor levels (Z=0.42, 3.30, 6.20, 9.10, 11.86)!
    ring_zs = (0.42, 3.30, 6.20, 9.10, 11.86)
    for zi, rz in enumerate(ring_zs):
        for sy in (-col_off, col_off):
            b.chamfer_box((0.0, sy, rz), (3.24, 0.26, 0.24), cut=0.04, mat="mkvm_anodized_slate", bucket="plate")
        for sx in (-col_off, col_off):
            b.chamfer_box((sx, 0.0, rz), (0.26, 3.24, 0.24), cut=0.04, mat="mkvm_anodized_slate", bucket="plate")
        b.box((0.0, -col_off - 0.135, rz), (1.88, 0.022, 0.046), "mkvm_emissive_cyan_nav", bucket="raw")
        for sx in (-col_off - 0.135, col_off + 0.135):
            b.box((sx, 0.0, rz), (0.022, 1.44, 0.036), "mkvm_emissive_warm_led", bucket="raw")
        if zi > 0:
            for sx in (-1.05, 1.05):
                b.box((sx, 1.66, rz), (0.22, 0.34, 0.20), "mkvm_titanium_silver", bucket="mech")
                t3.add_gusset_bracket_rib(a, center=(sx, 1.54, rz - 0.22), length=0.24, height=0.22, thick=0.022, flange_w=0.064, lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5))

    # Rear (+Y) heavy steel X-braced spine frame & precision vertical magnetic turbolift guide rails!
    for bi in range(4):
        z0, z1 = ring_zs[bi], ring_zs[bi + 1]
        b.beam((-1.36, 1.44, z0 + 0.12), (1.36, 1.44, z1 - 0.12), 0.08, 0.08, "mkvm_anodized_slate", bucket="mech")
        b.beam((1.36, 1.44, z0 + 0.12), (-1.36, 1.44, z1 - 0.12), 0.08, 0.08, "mkvm_anodized_slate", bucket="mech")
    for gx in (-0.86, 0.86):
        b.box((gx, 1.18, 6.14), (0.09, 0.12, 11.42), "mkvm_anodized_slate", bucket="mech")
        b.cylinder((gx, 1.08, 6.14), 0.042, 11.42, "mk_chrome", segs=14, bucket="smooth")
    b.box((0.0, 1.24, 6.14), (0.34, 0.12, 11.40), "mkvm_anodized_slate", bucket="plate")
    b.box((0.0, 1.175, 6.14), (0.06, 0.02, 11.10), "mkvm_emissive_cyan_nav", bucket="raw")
    b.tube((-0.44, 1.24, 0.44), (-0.44, 1.24, 11.80), 0.032, "mkvm_anodized_slate", segs=10)
    t3.add_cable_gland_junction_box(a, center=(-0.44, 1.42, 1.42), width=0.38, height=0.28, depth=0.10, glands_bottom=4, glands_side=1)

    # 100% OPAQUE architectural slatted-mullion & louvered observation bay frames (REPLACES mkvm_panoramic_glass!)
    for bi in range(4):
        z_mid = (ring_zs[bi] + ring_zs[bi + 1]) * 0.5
        bay_h = (ring_zs[bi + 1] - ring_zs[bi]) - 0.28
        if bi > 0:
            # Open-ribbed front structural mullion lattice letting hero lift car read clearly (ZERO glass!)
            b.box((0.0, -col_off, z_mid), (2.68, 0.055, 0.055), "mkvm_titanium_silver", bucket="mech")
            for mx in (-0.88, 0.0, 0.88):
                b.box((mx, -col_off, z_mid), (0.048, 0.052, bay_h), "mkvm_anodized_slate", bucket="fine")
            t3.add_angled_louver_vent_grille(a, center=(0.0, -col_off, z_mid + bay_h * 0.34), width=2.48, height=0.38, depth=0.048, blade_count=5, angle_deg=24.0)
        for sx in (-col_off, col_off):
            side_x = -1.0 if sx < 0 else 1.0
            rot_x = (0.0, 0.0, -math.pi * 0.5 if side_x < 0 else math.pi * 0.5)
            b.box((sx, 0.0, z_mid), (0.055, 2.68, 0.055), "mkvm_titanium_silver", bucket="mech")
            for my in (-0.84, 0.0, 0.84):
                b.box((sx, my, z_mid), (0.048, 0.048, bay_h), "mkvm_anodized_slate", bucket="fine")
            t3.add_angled_louver_vent_grille(a, center=(sx, 0.0, z_mid - bay_h * 0.32), width=2.44, height=0.46, depth=0.048, blade_count=6, angle_deg=24.0, rot=rot_x)

    # Lower vestibule header signage (`skybridge_galleria`), sliding door track, hooded MFD & call keypad!
    t3.add_sliding_door_track_and_seal(a, center=(0.0, -col_off + 0.06, 3.12), length=2.56, track_w=0.14, track_h=0.075, is_overhead=True)
    b.chamfer_box((0.0, -col_off - 0.08, 3.30), (2.56, 0.14, 0.44), cut=0.03, mat="mkvm_anodized_slate", bucket="plate")
    b.atlas_quad((0.0, -col_off - 0.155, 3.30), 2.32, 0.34, atlas="urban", region="skybridge_galleria", facing="-Y")
    t3.add_recessed_mfd_bezel_screen(a, center=(1.16, -col_off - 0.09, 1.54), width=0.34, height=0.34, depth=0.046, tile="flight_departures", hood_depth=0.032)
    t3.add_keypad_access_terminal(a, center=(1.16, -col_off - 0.09, 1.12), width=0.16, height=0.22, depth=0.036)

    # HERO SLEEK 100% OPAQUE TURBOLIFT CABIN parked mid-shaft (Z=4.70..7.65) w/ warm glowing ceiling & mechanical rig!
    b.chamfer_box((0.0, -0.06, 4.92), (2.26, 2.12, 0.36), cut=0.22, mat="mkvm_anodized_slate", bucket="heavy")
    b.box((0.0, -0.06, 5.11), (2.06, 1.92, 0.04), "mkvm_hull_composite_white", bucket="plate")
    b.chamfer_box((0.0, -0.06, 7.34), (2.26, 2.12, 0.28), cut=0.22, mat="mkvm_titanium_silver", bucket="plate")
    b.box((0.0, -0.06, 7.19), (1.76, 1.62, 0.032), "mkvm_emissive_warm_led", bucket="raw")
    for cx in (-0.98, 0.98):
        for cy in (-0.98, 0.86):
            b.box((cx, cy, 6.14), (0.10, 0.10, 2.12), "mkvm_titanium_silver", bucket="mech")
    b.box((0.0, 0.88, 6.14), (1.96, 0.12, 2.12), "mkvm_hull_composite_white", bucket="plate")
    # Armored opaque dark anodized-slate front lift door panels w/ brass center reveal (REPLACES mkvm_smoked_glass!)
    for s_l in (-1.0, 1.0):
        b.chamfer_box((s_l * 0.48, -1.04, 6.14), (0.88, 0.036, 2.02), cut=0.014, mat="mkvm_anodized_slate", bucket="plate")
        b.box((s_l * 0.03, -1.06, 6.14), (0.022, 0.014, 1.94), "mkvm_brushed_brass", bucket="fine")
    for gx in (-0.86, 0.86):
        b.box((gx, 1.04, 4.92), (0.20, 0.24, 0.28), "mkvm_titanium_silver", bucket="mech")
        b.box((gx, 1.04, 7.36), (0.20, 0.24, 0.28), "mkvm_titanium_silver", bucket="mech")
    b.box((0.0, -0.06, 7.56), (1.42, 0.92, 0.18), "mkvm_anodized_slate", bucket="mech")
    t3.add_cooling_fin_heatsink_block(a, center=(0.0, -0.06, 7.66), width=0.96, depth=0.06, height=0.56, fin_count=12, rot=(-math.pi * 0.5, 0.0, 0.0))
    b.ring((0.0, -0.06, 7.49), 0.72, 0.64, 0.026, "mkvm_emissive_cyan_nav", segs=24, bucket="raw")


def build_mkvm_rooftop_skygarden_pergola_6m(b: VertMaritimeMicroBuilder) -> None:
    """5. Tier-3 AAA 6m rooftop timber-and-titanium viewing pergola (100% opaque Nanite, ZERO glass)
    w/ machined anchor flanges, bullnose bench hardware, drain trenches, gussets, coping trim & planters."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    # Grounded raised rooftop basalt-rimmed timber composite terrace deck (6.00 x 3.96m, Z=0..0.20m)
    b.chamfer_box((0.0, 0.0, 0.08), (5.96, 3.96, 0.16), cut=0.18, mat="mkvm_basalt_plinth", bucket="heavy")
    b.box((0.0, 0.0, 0.175), (5.68, 3.68, 0.04), "mkvm_teak_deck_wood", bucket="plate")
    for sy in (-1.94, 1.94):
        b.box((0.0, sy, 0.12), (5.32, 0.020, 0.024), "mkvm_emissive_warm_led", bucket="raw")
    for dx_t in (-1.40, 1.40):
        t3.add_grated_trench_frame(a, center=(dx_t, -1.68, 0.192), length=1.64, width=0.22, depth=0.036, bar_pitch=0.060)

    # 4 sculpted brushed-titanium corner pergola columns anchored on Tier-3 machined flanges & gusset ribs (Z=0.18..3.12m)
    for sx in (-2.56, 2.56):
        ix = -1.0 if sx > 0 else 1.0
        for sy in (-1.56, 1.56):
            b.chamfer_box((sx, sy, 0.24), (0.34, 0.34, 0.10), cut=0.05, mat="mkvm_anodized_slate", bucket="mech")
            t3.add_machined_anchor_flange(a, center=(sx, sy, 0.195), outer_r=0.21, inner_r=0.10, height=0.065, bolt_count=6, gusset_count=4)
            b.chamfer_box((sx, sy, 1.68), (0.18, 0.18, 2.86), cut=0.035, mat="mkvm_titanium_silver", bucket="plate")
            b.box((sx, sy, 1.68), (0.05, 0.20, 2.52), "mkvm_anodized_slate", bucket="fine")
            b.beam((sx, sy, 2.48), (sx + ix * 0.56, sy, 2.98), 0.08, 0.08, "mkvm_anodized_slate", bucket="mech")
            t3.add_gusset_bracket_rib(a, center=(sx + ix * 0.18, sy, 2.68), length=0.32, height=0.28, thick=0.022, flange_w=0.064, lightening_holes=2, rot=(0.0, 0.0, 0.0 if ix > 0 else math.pi))
        t3.add_rivet_seam_strip(a, p0=(sx, -1.655, 0.42), p1=(sx, -1.655, 2.86), width=0.038, thick=0.008, pitch=0.28, up=(0.0, -1.0, 0.0))

    # Perimeter cantilevered titanium & slate pergola roof frame (Z=2.96..3.25m) + 15 oiled teak shade louvers!
    for sy in (-1.56, 1.56):
        b.chamfer_box((0.0, sy, 3.06), (6.00, 0.22, 0.22), cut=0.04, mat="mkvm_anodized_slate", bucket="plate")
        b.box((0.0, sy, 3.18), (5.92, 0.12, 0.04), "mkvm_titanium_silver", bucket="mech")
    for sx in (-2.56, 2.56):
        b.chamfer_box((sx, 0.0, 3.06), (0.22, 3.96, 0.22), cut=0.04, mat="mkvm_anodized_slate", bucket="plate")
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -1.56, 3.20), length=5.92, width=0.24, height=0.06, joints=3)
    t3.add_architectural_coping_drip_trim(a, center=(0.0, 1.56, 3.20), length=5.92, width=0.24, height=0.06, joints=3)
    # 15 angled oiled-teak timber roof pergola rafters + 100% OPAQUE architectural louver shade bays (REPLACES mkvm_smoked_glass!)
    for li in range(15):
        lx = -2.66 + li * (5.32 / 14.0)
        b.box((lx, 0.0, 3.10), (0.068, 3.68, 0.14), "mkvm_teak_deck_wood", bucket="mech", rot=(0.0, math.radians(12.0), 0.0))
    for gx in (-1.28, 1.28):
        t3.add_angled_louver_vent_grille(a, center=(gx, 0.0, 3.21), width=2.24, height=2.76, depth=0.036, blade_count=9, angle_deg=18.0, rot=(-math.pi * 0.5, 0.0, 0.0))
    for dx in (-1.80, 0.0, 1.80):
        for dy in (-1.56, 1.56):
            b.cylinder((dx, dy, 2.93), 0.078, 0.045, "mkvm_brushed_brass", segs=14, bucket="fine")
            b.cylinder((dx, dy, 2.905), 0.056, 0.012, "mkvm_emissive_warm_led", segs=12, bucket="raw")

    # Built-in U-shaped wrap-around architectural concrete & Tier-3 bullnose teak slat seating bench + warm toe-kick LED!
    b.chamfer_box((0.0, 1.28, 0.36), (3.64, 0.64, 0.34), cut=0.05, mat="mkvm_arch_concrete", bucket="heavy")
    t3.add_bullnose_slat_bench_deck(a, center=(0.0, 1.26, 0.555), length=3.56, depth=0.56, thick=0.042, slat_count=5)
    b.box((0.0, 0.96, 0.23), (3.44, 0.020, 0.024), "mkvm_emissive_warm_led", bucket="raw")
    for bi in range(4):
        b.box((0.0, 1.54, 0.72 + bi * 0.11), (3.54, 0.032, 0.075), "mkvm_teak_deck_wood", bucket="fine", rot=(math.radians(-10.0), 0.0, 0.0))
    for sx in (-2.14, 2.14):
        side = -1.0 if sx < 0 else 1.0
        b.chamfer_box((sx, 0.08, 0.36), (0.64, 1.76, 0.34), cut=0.05, mat="mkvm_arch_concrete", bucket="heavy")
        t3.add_bullnose_slat_bench_deck(a, center=(sx, 0.08, 0.555), length=1.68, depth=0.56, thick=0.042, slat_count=5, rot=(0.0, 0.0, math.pi * 0.5))
        b.box((sx - side * 0.32, 0.08, 0.23), (0.020, 1.56, 0.024), "mkvm_emissive_warm_led", bucket="raw")
    # Central sleek low rooftop viewing table w/ cantilever legs & NEMA terrace lighting junction box
    b.chamfer_box((0.0, -0.18, 0.38), (1.36, 0.76, 0.36), cut=0.08, mat="mkvm_anodized_slate", bucket="mech")
    b.chamfer_box((0.0, -0.18, 0.58), (1.48, 0.86, 0.048), cut=0.08, mat="mkvm_teak_deck_wood", bucket="plate")
    t3.add_cable_gland_junction_box(a, center=(2.38, 1.58, 0.56), width=0.26, height=0.20, depth=0.075, glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi))

    # 2 Integrated corner architectural concrete planters flanking rear corners w/ coping & cascading foliage!
    for px in (-2.26, 2.26):
        b.chamfer_box((px, 1.28, 0.54), (0.94, 0.88, 0.72), cut=0.08, mat="mkvm_arch_concrete", bucket="heavy")
        b.chamfer_box((px, 1.28, 0.91), (0.98, 0.92, 0.045), cut=0.08, mat="mkvm_basalt_plinth", bucket="plate")
        b.box((px, 1.28, 0.87), (0.76, 0.70, 0.10), "mkvm_garden_soil", bucket="raw")
        b.cascading_greenery_cluster(
            (px, 1.28, 0.92), radius=0.34, height=0.52, cascade_dir=(0.0, -1.0),
            n_upright=20, n_drape=10, leaf_mat="mkvm_foliage_cascading", blossom_mat="mkvm_foliage_blossom", seed=px + 1.2,
        )


def build_mkvm_cantilever_balcony_rail_planter_4m(b: VertMaritimeMicroBuilder) -> None:
    """6. Tier-3 AAA 4m architectural upper-floor balcony balustrade w/ integrated planter (100% opaque Nanite, ZERO glass)
    w/ mullioned anodized-slate & brass louver panels, anchor flanges, corbel gussets, coping & deck drain trench."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    # Rear building-wall mounting flange spine (Y=+0.80, Z=0..0.64) & tapered concrete/titanium cantilever slab!
    b.box((0.0, 0.80, 0.32), (4.00, 0.14, 0.64), "mkvm_anodized_slate", bucket="heavy")
    slab_yz = [(-0.76, 0.38), (0.80, 0.14), (0.80, 0.56), (-0.76, 0.56)]
    b.extrude_poly(slab_yz, 3.98, axis="X", center=(0.0, 0.0, 0.0), mat="mkvm_arch_concrete", bucket="heavy")
    # 3 sculpted under-slab brushed-titanium cantilever corbel ribs + Tier-3 gusset brackets!
    rib_yz = [(-0.74, 0.36), (0.76, 0.02), (0.76, 0.38), (-0.74, 0.48)]
    for rx in (-1.52, 0.0, 1.52):
        b.extrude_poly(rib_yz, 0.14, axis="X", center=(rx, 0.0, 0.0), mat="mkvm_titanium_silver", bucket="plate")
        t3.add_gusset_bracket_rib(a, center=(rx, 0.54, 0.06), length=0.44, height=0.28, thick=0.024, flange_w=0.072, lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5))
    b.box((0.0, -0.52, 0.375), (3.76, 0.052, 0.020), "mkvm_emissive_warm_led", bucket="raw")

    # Warm oiled-teak slatted balcony deck floor (Z=0.58) + flush drainage trench along rear threshold
    for si in range(9):
        sy = -0.58 + si * 0.155
        b.box((0.0, sy, 0.585), (3.88, 0.132, 0.032), "mkvm_teak_deck_wood", bucket="mech")
    t3.add_grated_trench_frame(a, center=(0.0, 0.56, 0.592), length=3.40, width=0.18, depth=0.035, bar_pitch=0.055)

    # Sleek anodized-slate balustrade posts w/ machined anchor flanges + 100% OPAQUE louvered slat panels (REPLACES mkvm_panoramic_glass!)
    post_xs = (-1.92, -0.64, 0.64, 1.92)
    for px in post_xs:
        b.chamfer_box((px, -0.68, 0.60), (0.12, 0.14, 0.04), cut=0.02, mat="mkvm_anodized_slate", bucket="mech")
        t3.add_machined_anchor_flange(a, center=(px, -0.68, 0.60), outer_r=0.078, inner_r=0.036, height=0.042, bolt_count=6, gusset_count=3)
        b.chamfer_box((px, -0.68, 1.14), (0.068, 0.095, 1.06), cut=0.015, mat="mkvm_anodized_slate", bucket="plate")
        for cz in (0.82, 1.44):
            b.cylinder((px, -0.68, cz), 0.024, 0.13, "mk_chrome", segs=12, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    for gi in range(3):
        gx = -1.28 + gi * 1.28
        b.chamfer_box((gx, -0.68, 1.14), (1.20, 0.032, 0.94), cut=0.008, mat="mkvm_anodized_slate", bucket="plate")
        t3.add_angled_louver_vent_grille(a, center=(gx, -0.68, 1.14), width=1.08, height=0.78, depth=0.036, blade_count=7, angle_deg=22.0)
        for lz in (0.84, 1.44):
            b.box((gx, -0.70, lz), (1.16, 0.014, 0.020), "mkvm_brushed_brass", bucket="fine")
    # Side return 100% OPAQUE mullioned balustrade wings (REPLACES mkvm_panoramic_glass!)
    for sx in (-1.92, 1.92):
        side = -1.0 if sx < 0 else 1.0
        b.chamfer_box((sx, 0.04, 1.14), (0.032, 1.38, 0.94), cut=0.008, mat="mkvm_anodized_slate", bucket="plate")
        for hz in (0.84, 1.14, 1.44):
            b.box((sx + side * 0.018, 0.04, hz), (0.014, 1.32, 0.024), "mkvm_brushed_brass", bucket="fine")
        b.box((sx, 0.04, 1.66), (0.088, 1.54, 0.052), "mkvm_titanium_silver", bucket="mech")
    # Continuous brushed-titanium & inlaid teak top balcony rail + warm inner LED glow!
    b.chamfer_box((0.0, -0.68, 1.67), (3.96, 0.11, 0.056), cut=0.015, mat="mkvm_titanium_silver", bucket="plate")
    b.box((0.0, -0.68, 1.702), (3.86, 0.062, 0.016), "mkvm_teak_deck_wood", bucket="fine")
    b.box((0.0, -0.625, 1.638), (3.76, 0.018, 0.016), "mkvm_emissive_warm_led", bucket="raw")

    # Integrated full-length cantilevered outer architectural planter trough w/ coping trim, rivet seam & bolt plates!
    b.chamfer_box((0.0, -0.92, 0.66), (3.92, 0.44, 0.46), cut=0.05, mat="mkvm_anodized_slate", bucket="plate")
    b.box((0.0, -1.145, 0.66), (3.74, 0.025, 0.12), "mkvm_titanium_silver", bucket="mech")
    b.box((0.0, -1.148, 0.46), (3.72, 0.020, 0.026), "mkvm_emissive_warm_led", bucket="raw")
    t3.add_rivet_seam_strip(a, p0=(-1.84, -1.144, 0.80), p1=(1.84, -1.144, 0.80), width=0.036, thick=0.008, pitch=0.28, up=(0.0, -1.0, 0.0))
    for bx in (-1.40, 1.40):
        t3.add_recessed_hex_bolt_plate(a, center=(bx, -1.142, 0.62), width=0.34, height=0.20, thick=0.012, cols=3, rows=2, rot=(math.pi * 0.5, 0.0, 0.0))
    b.box((0.0, -0.92, 0.895), (3.96, 0.48, 0.036), "mkvm_brushed_brass", bucket="fine")
    b.box((0.0, -0.92, 0.84), (3.74, 0.34, 0.10), "mkvm_garden_soil", bucket="raw")
    for fi in range(5):
        fx = -1.48 + fi * 0.74
        b.cascading_greenery_cluster(
            (fx, -0.92, 0.88), radius=0.22, height=0.34, cascade_dir=(0.0, -1.0),
            n_upright=12, n_drape=8, leaf_mat="mkvm_foliage_cascading",
            blossom_mat=("mkvm_foliage_blossom" if fi % 2 == 0 else None), seed=fi * 1.7 + 0.4,
        )


def build_mkvm_vertical_district_address_pylon_5m(b: VertMaritimeMicroBuilder) -> None:
    """7. Tier-3 AAA 5m illuminated vertical wayfinding/district monolith (100% opaque Nanite)
    w/ machined anchor flanges, hooded dual interactive MFDs, keypads, louvers, heatsinks & Fresnel crown beacon."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    # Stepped octagonal wet-basalt & concrete anchor plinth (Z=0..0.46m) w/ machined anchor flanges & warm ground cove
    b.chamfer_box((0.0, 0.0, 0.12), (1.38, 0.88, 0.24), cut=0.14, mat="mkvm_basalt_plinth", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.34), (1.16, 0.70, 0.22), cut=0.10, mat="mkvm_arch_concrete", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.46), (1.06, 0.62, 0.04), cut=0.08, mat="mkvm_anodized_slate", bucket="mech")
    for sx in (-0.42, 0.42):
        t3.add_machined_anchor_flange(a, center=(sx, 0.0, 0.46), outer_r=0.15, inner_r=0.075, height=0.055, bolt_count=6, gusset_count=3)
    for sy in (-0.445, 0.445):
        b.box((0.0, sy, 0.16), (1.02, 0.018, 0.024), "mkvm_emissive_warm_led", bucket="raw")

    # Twin sculpted tapered brushed-titanium vertical blade spines flanking central solid anodized-slate core (Z=0.46..5.14m)!
    for sx in (-0.54, 0.54):
        side = -1.0 if sx < 0 else 1.0
        spine_xz = [
            (0.0, 0.46), (side * 0.16, 0.46), (side * 0.14, 4.78),
            (side * 0.04, 5.14), (0.0, 5.14),
        ]
        b.extrude_poly(spine_xz, 0.42, axis="Y", center=(sx, 0.0, 0.0), mat="mkvm_titanium_silver", bucket="plate")
        b.box((sx + side * 0.155, 0.0, 2.74), (0.022, 0.055, 4.18), "mkvm_emissive_cyan_nav", bucket="raw")
        for bz in (1.35, 2.50, 3.65, 4.65):
            b.box((sx + side * 0.06, 0.0, bz), (0.18, 0.46, 0.048), "mkvm_brushed_brass", bucket="fine")
        t3.add_rivet_seam_strip(a, p0=(sx + side * 0.145, -0.14, 0.65), p1=(sx + side * 0.130, -0.14, 4.65), width=0.036, thick=0.008, pitch=0.28, up=(side, 0.0, 0.0))

    # Solid anodized-slate & marine-teal double-sided monolith core backing EVERY signage & UI panel!
    b.chamfer_box((0.0, 0.0, 2.74), (1.04, 0.34, 4.54), cut=0.04, mat="mkvm_anodized_slate", bucket="plate")
    b.box((0.0, 0.0, 4.68), (0.98, 0.38, 0.32), "mkvm_marine_steel_teal", bucket="mech")

    # Crisp double-sided solid-backed backlit urban signage, hooded interactive junction MFD & keypad on BOTH -Y and +Y!
    for sy_s, face in ((-1.0, "-Y"), (1.0, "+Y")):
        sy = sy_s * 0.178
        rot_f = (0.0, 0.0, 0.0 if sy_s < 0 else math.pi)
        b.atlas_quad((0.0, sy, 4.22), 0.94, 0.24, atlas="urban", region="concord_security", facing=face)
        b.atlas_quad((0.0, sy, 3.84), 0.94, 0.24, atlas="urban", region="skybridge_galleria", facing=face)
        b.atlas_quad((0.0, sy, 2.86), 0.92, 0.62, atlas="urban", region="express_transit_lvl2", facing=face)
        b.atlas_quad((0.0, sy, 2.26), 0.94, 0.24, atlas="urban", region="harbor_guild", facing=face)
        t3.add_recessed_mfd_bezel_screen(a, center=(0.0, sy_s * 0.175, 1.44), width=0.78, height=0.74, depth=0.048, tile="nav_starchart", hood_depth=0.036, rot=rot_f)
        t3.add_keypad_access_terminal(a, center=(0.30, sy_s * 0.175, 0.88), width=0.14, height=0.20, depth=0.032, rot=rot_f)
        t3.add_recessed_hex_bolt_plate(a, center=(-0.22, sy_s * 0.174, 0.86), width=0.34, height=0.22, thick=0.014, cols=3, rows=2, rot=(-sy_s * math.pi * 0.5, 0.0, 0.0))

    # Crown aerodynamic visor cap, downward flood strip, coping trim & Tier-3 Fresnel amber beacon (Z <= 5.56m)
    b.chamfer_box((0.0, 0.0, 5.04), (1.38, 0.64, 0.14), cut=0.08, mat="mkvm_anodized_slate", bucket="plate")
    b.box((0.0, 0.0, 4.955), (1.08, 0.44, 0.018), "mkvm_emissive_warm_led", bucket="raw")
    b.chamfer_box((0.0, 0.0, 5.18), (0.58, 0.28, 0.16), cut=0.04, mat="mkvm_titanium_silver", bucket="mech")
    t3.add_fresnel_strobe_beacon(a, center=(0.0, 0.0, 5.26), radius=0.095, height=0.22, guard_posts=4, emitter_mat="emi_amber")
    # Twin side architectural Tier-3 louver vents, heatsinks, junction box & bumper rails!
    for sx in (-0.64, 0.64):
        side = -1.0 if sx < 0 else 1.0
        rot_x = (0.0, 0.0, math.pi * 0.5 if side > 0 else -math.pi * 0.5)
        t3.add_angled_louver_vent_grille(a, center=(sx + side * 0.052, 0.0, 1.42), width=0.32, height=0.68, depth=0.042, blade_count=7, angle_deg=26.0, rot=rot_x)
        t3.add_cooling_fin_heatsink_block(a, center=(sx + side * 0.052, 0.0, 3.12), width=0.30, depth=0.045, height=0.62, fin_count=10, rot=rot_x)
        b.tube((sx + side * 0.06, -0.26, 0.44), (sx + side * 0.06, -0.26, 1.12), 0.018, "mkvm_titanium_silver", segs=10)
        b.tube((sx + side * 0.06,  0.26, 0.44), (sx + side * 0.06,  0.26, 1.12), 0.018, "mkvm_titanium_silver", segs=10)
        b.tube((sx + side * 0.06, -0.26, 1.12), (sx + side * 0.06,  0.26, 1.12), 0.018, "mkvm_brushed_brass", segs=10)
        b.tube((sx * 0.85, 0.0, 5.10), (sx * 0.92, 0.0, 5.56), 0.012, "mkvm_titanium_silver", segs=8, r1=0.005)
    t3.add_cable_gland_junction_box(a, center=(-0.67, 0.0, 0.78), width=0.26, height=0.20, depth=0.068, glands_bottom=3, glands_side=1, rot=(0.0, 0.0, -math.pi * 0.5))
    for sy in (-0.21, 0.21):
        for vz in (4.42, 3.30, 1.88):
            b.chamfer_box((0.0, sy, vz), (1.02, 0.14, 0.036), cut=0.01, mat="mkvm_titanium_silver", bucket="fine")


def build_mkvm_tram_overhead_catenary_arch_10m(b: VertMaritimeMicroBuilder) -> None:
    """8. Tier-3 AAA 10m spanning brushed-titanium overhead tram power-catenary gantry arch (100% opaque Nanite)
    w/ machined anchor flanges, gussets, HV breaker boxes, flanged copper elbows, braided looms & Fresnel strobes."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    # Twin heavy chamfered concrete & basalt crash plinths + inward-canted titanium portal legs at X=±4.85m!
    for sx in (-4.85, 4.85):
        side = -1.0 if sx < 0 else 1.0
        rot_out = (0.0, 0.0, math.pi * 0.5 if side > 0 else -math.pi * 0.5)
        b.chamfer_box((sx, 0.0, 0.22), (0.94, 1.28, 0.44), cut=0.14, mat="mkvm_basalt_plinth", bucket="heavy")
        b.chamfer_box((sx, 0.0, 0.56), (0.76, 1.06, 0.26), cut=0.10, mat="mkvm_arch_concrete", bucket="heavy")
        t3.add_machined_anchor_flange(a, center=(sx, 0.0, 0.69), outer_r=0.34, inner_r=0.18, height=0.07, bolt_count=8, gusset_count=4)
        leg_xz = [
            (-0.24, 0.68), (0.24, 0.68),
            (0.20 - side * 0.18, 5.36), (-0.20 - side * 0.18, 5.36),
        ]
        b.extrude_poly(leg_xz, 0.64, axis="Y", center=(sx, 0.0, 0.0), mat="mkvm_titanium_silver", bucket="plate")
        b.box((sx - side * 0.08, 0.0, 3.02), (0.14, 0.72, 4.46), "mkvm_anodized_slate", bucket="mech")
        b.chamfer_box((sx + side * 0.28, 0.0, 1.65), (0.24, 0.48, 0.62), cut=0.04, mat="mkvm_anodized_slate", bucket="mech")
        t3.add_industrial_toggle_breaker_panel(a, center=(sx + side * 0.398, 0.0, 1.72), width=0.32, height=0.26, depth=0.036, cols=4, rows=2, rot=rot_out)
        t3.add_cable_gland_junction_box(a, center=(sx + side * 0.36, 0.0, 1.12), width=0.32, height=0.24, depth=0.085, glands_bottom=3, glands_side=1, rot=rot_out)
        t3.add_flanged_pipe_elbow_manifold(a, center=(sx + side * 0.28, 0.14, 5.26), pipe_r=0.036, bend_r=0.10, angle_deg=90.0, bolt_count=6, rot=(0.0, 0.0, math.pi if side > 0 else 0.0))
        b.tube((sx + side * 0.28, 0.14, 1.96), (sx + side * 0.10, 0.14, 5.42), 0.032, "mkvm_copper_coolant", segs=10)
        b.box((sx - side * 0.26, 0.0, 2.30), (0.024, 0.12, 0.88), "mkvm_emissive_amber_beacon", bucket="raw")
        t3.add_gusset_bracket_rib(a, center=(sx - side * 0.34, 0.0, 4.86), length=0.44, height=0.42, thick=0.026, flange_w=0.078, lightening_holes=2, rot=(0.0, 0.0, math.pi if side > 0 else 0.0))
        t3.add_rivet_seam_strip(a, p0=(sx, -0.324, 0.92), p1=(sx - side * 0.16, -0.324, 5.16), width=0.044, thick=0.008, pitch=0.38, up=(0.0, -1.0, 0.0))
        t3.add_recessed_hex_bolt_plate(a, center=(sx, -0.324, 2.96), width=0.36, height=0.28, thick=0.016, cols=3, rows=2, rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_fresnel_strobe_beacon(a, center=(sx - side * 0.12, 0.0, 5.66), radius=0.072, height=0.14, guard_posts=4, emitter_mat="emi_amber")

    # Swept multi-segment arched brushed-titanium overhead catenary gantry truss spanning X=-4.90..+4.90 (Z=5.36..6.26m)!
    n_arc = 10
    arc_xs = [-4.90 + i * (9.80 / n_arc) for i in range(n_arc + 1)]
    for i in range(n_arc):
        x0, x1 = arc_xs[i], arc_xs[i + 1]
        z0 = 5.38 + 0.62 * math.sin((i / n_arc) * math.pi)
        z1 = 5.38 + 0.62 * math.sin(((i + 1) / n_arc) * math.pi)
        b.beam((x0, 0.0, z0 + 0.26), (x1, 0.0, z1 + 0.26), 0.44, 0.16, "mkvm_titanium_silver", bucket="plate")
        b.beam((x0, 0.0, z0 - 0.14), (x1, 0.0, z1 - 0.14), 0.36, 0.12, "mkvm_anodized_slate", bucket="mech")
        b.beam((x0, 0.0, z0 - 0.12), (x1, 0.0, z1 + 0.24), 0.14, 0.08, "mkvm_anodized_slate", bucket="mech")
        b.beam((x0, -0.19, z0 - 0.14), (x1, -0.19, z1 - 0.14), 0.022, 0.032, "mkvm_emissive_cyan_nav", bucket="raw")
        b.beam((x0, +0.19, z0 - 0.14), (x1, +0.19, z1 - 0.14), 0.022, 0.032, "mkvm_emissive_cyan_nav", bucket="raw")

    # Overhead HV pantograph ceramic-white insulator stacks & twin parallel copper catenary power wire arms (X=±1.85m)!
    for cx in (-1.85, 1.85):
        arch_z = 5.38 + 0.62 * math.sin(((cx + 4.90) / 9.80) * math.pi)
        b.beam((cx, 0.0, arch_z - 0.14), (cx, 0.0, 4.96), 0.10, 0.10, "mkvm_anodized_slate", bucket="mech")
        for iz in range(4):
            b.cylinder((cx, 0.0, 5.18 - iz * 0.055), 0.078, 0.026, "mkvm_hull_composite_white", segs=14, bucket="fine")
        b.box((cx, 0.0, 4.92), (0.34, 0.12, 0.07), "mkvm_copper_coolant", bucket="mech")
        b.tube((cx, -0.68, 4.86), (cx, 0.68, 4.86), 0.018, "mkvm_copper_coolant", segs=10)
        b.tube((cx, -0.68, 5.06), (cx, 0.68, 5.06), 0.014, "mkvm_copper_coolant", segs=8)

    # Twin double-sided hanging LED tram route indicator sign boxes (X=±2.45m, Z=4.66m) — solid backed!
    for sx, reg in ((-2.45, "tram_concourse"), (2.45, "maglev_line_02")):
        arch_z = 5.38 + 0.62 * math.sin(((sx + 4.90) / 9.80) * math.pi)
        for ox in (-0.84, 0.84):
            b.tube((sx + ox, 0.0, arch_z - 0.14), (sx + ox, 0.0, 4.96), 0.022, "mk_chrome", segs=10)
        b.chamfer_box((sx, 0.0, 4.66), (2.28, 0.24, 0.56), cut=0.04, mat="mkvm_anodized_slate", bucket="plate")
        b.atlas_quad((sx, -0.126, 4.66), 2.12, 0.42, atlas="urban", region=reg, facing="-Y")
        b.atlas_quad((sx, +0.126, 4.66), 2.12, 0.42, atlas="urban", region=reg, facing="+Y")
        b.box((sx, 0.0, 4.375), (1.92, 0.075, 0.018), "mkvm_emissive_warm_led", bucket="raw")


def build_mkvm_terraced_retaining_planter_wall_6m(b: VertMaritimeMicroBuilder) -> None:
    """9. Tier-3 AAA 6m monolithic chamfered concrete retaining wall (100% opaque Nanite)
    w/ architectural coping drip trim, bullnose teak bench deck, cantilever gussets, drain trenches & bolt plates."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    # Grounded dark wet-basalt architectural toe-plinth (5.98 x 2.12m, Z=0..0.16m)
    b.chamfer_box((0.0, 0.0, 0.08), (5.98, 2.12, 0.16), cut=0.10, mat="mkvm_basalt_plinth", bucket="heavy")
    for dx_g in (-1.65, 1.65):
        t3.add_grated_trench_frame(a, center=(dx_g, -0.96, 0.158), length=1.80, width=0.18, depth=0.036, bar_pitch=0.060)

    # Lower battered monolithic poured-concrete retaining wall tier (Y=-0.88..+1.04, Z=0.16..1.28m)
    lower_yz = [(-0.88, 0.16), (1.04, 0.16), (1.04, 1.28), (-0.74, 1.28)]
    b.extrude_poly(lower_yz, 5.96, axis="X", center=(0.0, 0.0, 0.0), mat="mkvm_arch_concrete", bucket="heavy")
    # Upper stepped retaining wall tier (Y=+0.02..+1.04, Z=1.28..2.48m) creating rich 2-level planter terraces!
    upper_yz = [(0.02, 1.28), (1.04, 1.28), (1.04, 2.48), (0.14, 2.48)]
    b.extrude_poly(upper_yz, 5.96, axis="X", center=(0.0, 0.0, 0.0), mat="mkvm_arch_concrete", bucket="heavy")

    # Architectural vertical concrete buttress pilasters, recessed hex-bolt expansion plates & weep-hole scuppers!
    for rx in (-2.90, -0.98, 0.98, 2.90):
        b.chamfer_box((rx, -0.84, 0.72), (0.20, 0.18, 1.12), cut=0.03, mat="mkvm_weathered_stone", bucket="plate")
        b.chamfer_box((rx, 0.04, 1.88), (0.20, 0.18, 1.20), cut=0.03, mat="mkvm_weathered_stone", bucket="plate")
        b.box((rx, -0.92, 0.72), (0.032, 0.024, 1.02), "mkvm_brushed_brass", bucket="fine")
        b.ring((rx, -0.91, 0.24), 0.048, 0.030, 0.05, "mkvm_anodized_slate", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_recessed_hex_bolt_plate(a, center=(rx, -0.055, 1.88), width=0.18, height=0.34, thick=0.014, cols=2, rows=3, rot=(math.pi * 0.5, 0.0, 0.0))
    for lx in (-1.94, 0.0, 1.94):
        t3.add_angled_louver_vent_grille(a, center=(lx, 0.055, 1.88), width=0.86, height=0.42, depth=0.046, blade_count=6, angle_deg=24.0)
    t3.add_cable_gland_junction_box(a, center=(-2.42, -0.82, 0.88), width=0.28, height=0.22, depth=0.075, glands_bottom=3, glands_side=1)

    # Built-in cantilevered Tier-3 bullnose oiled-teak ledge bench + structural gussets & under-seat warm LED!
    for bx in (-2.25, -0.75, 0.75, 2.25):
        b.beam((bx, -0.84, 0.24), (bx, -1.24, 0.44), 0.08, 0.10, "mkvm_anodized_slate", bucket="mech")
        t3.add_gusset_bracket_rib(a, center=(bx, -0.92, 0.22), length=0.28, height=0.22, thick=0.020, flange_w=0.058, lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5))
    b.chamfer_box((0.0, -1.06, 0.46), (5.16, 0.52, 0.065), cut=0.03, mat="mkvm_anodized_slate", bucket="plate")
    t3.add_bullnose_slat_bench_deck(a, center=(0.0, -1.06, 0.505), length=5.04, depth=0.46, thick=0.036, slat_count=5)
    b.box((0.0, -1.16, 0.422), (4.86, 0.028, 0.020), "mkvm_emissive_warm_led", bucket="raw")

    # Mid & upper planter coping drip trims (Tier-3) + recessed soil beds + lush cascading greenery!
    b.chamfer_box((0.0, -0.70, 1.32), (5.98, 0.16, 0.10), cut=0.02, mat="mkvm_basalt_plinth", bucket="plate")
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -0.70, 1.36), length=5.94, width=0.18, height=0.055, joints=4)
    b.box((0.0, -0.76, 1.26), (5.72, 0.020, 0.022), "mkvm_emissive_warm_led", bucket="raw")
    b.box((0.0, -0.34, 1.24), (5.76, 0.62, 0.12), "mkvm_garden_soil", bucket="raw")
    b.chamfer_box((0.0, 0.16, 2.52), (5.98, 0.16, 0.10), cut=0.02, mat="mkvm_basalt_plinth", bucket="plate")
    t3.add_architectural_coping_drip_trim(a, center=(0.0, 0.16, 2.56), length=5.94, width=0.18, height=0.055, joints=4)
    b.chamfer_box((0.0, 1.00, 2.52), (5.98, 0.14, 0.10), cut=0.02, mat="mkvm_basalt_plinth", bucket="plate")
    b.box((0.0, 0.10, 2.46), (5.72, 0.020, 0.022), "mkvm_emissive_warm_led", bucket="raw")
    b.box((0.0, 0.58, 2.44), (5.76, 0.72, 0.12), "mkvm_garden_soil", bucket="raw")

    for fi in range(6):
        fx = -2.35 + fi * 0.94
        b.cascading_greenery_cluster(
            (fx, -0.44, 1.30), radius=0.30, height=0.44, cascade_dir=(0.0, -1.0),
            n_upright=14, n_drape=9, leaf_mat="mkvm_foliage_cascading",
            blossom_mat=("mkvm_foliage_blossom" if fi % 2 == 0 else None), seed=fi * 1.4,
        )
        b.cascading_greenery_cluster(
            (fx + 0.12, 0.44, 2.50), radius=0.32, height=0.48, cascade_dir=(0.0, -1.0),
            n_upright=14, n_drape=9, leaf_mat="mkvm_foliage_cascading",
            blossom_mat=("mkvm_foliage_blossom" if fi % 2 == 1 else None), seed=fi * 2.1 + 0.8,
        )


def build_mkvm_pedestrian_underpass_arch_rib_8m(b: VertMaritimeMicroBuilder) -> None:
    """10. Tier-3 AAA 8m illuminated concrete-and-steel pedestrian underpass tunnel arch lining (100% opaque Nanite, ZERO glass)
    w/ louvered acoustic baffles, grated edge trenches, rib gussets, service doors, keypads & junction boxes."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    bay_d = 4.40

    # Twin stepped concrete & basalt side walkway curbs + Tier-3 open-bar flush edge drainage trenches + guide LED strips
    for sx in (-3.62, 3.62):
        side = -1.0 if sx < 0 else 1.0
        b.chamfer_box((sx, 0.0, 0.14), (0.76, bay_d, 0.28), cut=0.04, mat="mkvm_basalt_plinth", bucket="heavy")
        b.box((sx - side * 0.36, 0.0, 0.26), (0.04, bay_d - 0.10, 0.025), "mkvm_emissive_cyan_nav", bucket="raw")
        t3.add_grated_trench_frame(a, center=(sx - side * 0.56, 0.0, 0.022), length=bay_d - 0.16, width=0.28, depth=0.036, bar_pitch=0.085, rot=(0.0, 0.0, math.pi * 0.5))

    # Outer sculpted octagonal-barrel architectural concrete underpass vault shell (7-segment arch profile!)
    outer_arch_xz = [
        (-4.04, 0.00), (-4.04, 2.08), (-3.54, 3.38), (-2.12, 4.18),
        ( 0.00, 4.38),
        ( 2.12, 4.18), ( 3.54, 3.38), ( 4.04, 2.08), ( 4.04, 0.00),
    ]
    inner_arch_xz = [
        (-3.58, 0.24), (-3.56, 1.98), (-3.12, 3.12), (-1.88, 3.84),
        ( 0.00, 4.02),
        ( 1.88, 3.84), ( 3.12, 3.12), ( 3.56, 1.98), ( 3.58, 0.24),
    ]
    for i in range(len(outer_arch_xz) - 1):
        seg_poly = [outer_arch_xz[i], outer_arch_xz[i + 1], inner_arch_xz[i + 1], inner_arch_xz[i]]
        b.extrude_poly(seg_poly, bay_d, axis="Y", center=(0.0, 0.0, 0.0), mat="mkvm_arch_concrete", bucket="heavy")

    # 3 Heavy sculpted brushed-titanium & anodized-slate structural tunnel ribs + base anchor flanges & gussets!
    for ry in (-2.14, 0.0, 2.14):
        for i in range(len(inner_arch_xz) - 1):
            x0, z0 = inner_arch_xz[i]
            x1, z1 = inner_arch_xz[i + 1]
            b.beam((x0, ry, z0), (x1, ry, z1), 0.24, 0.26, "mkvm_titanium_silver", bucket="plate")
            b.beam((x0 * 0.96, ry, z0 - 0.04), (x1 * 0.96, ry, z1 - 0.04), 0.11, 0.09, "mkvm_anodized_slate", bucket="mech")
        if abs(ry) > 1.5:
            for i in range(len(outer_arch_xz) - 1):
                ox0, oz0 = outer_arch_xz[i]
                ox1, oz1 = outer_arch_xz[i + 1]
                b.beam((ox0, ry, oz0), (ox1, ry, oz1), 0.16, 0.18, "mkvm_anodized_slate", bucket="plate")
        for sx in (-3.50, 3.50):
            side = -1.0 if sx < 0 else 1.0
            b.chamfer_box((sx, ry, 0.44), (0.28, 0.34, 0.36), cut=0.04, mat="mkvm_anodized_slate", bucket="mech")
            t3.add_recessed_hex_bolt_plate(a, center=(sx - side * 0.142, ry, 0.44), width=0.28, height=0.26, thick=0.014, cols=2, rows=2, rot=(0.0, -side * math.pi * 0.5, 0.0))

    # 12 Longitudinal 100% OPAQUE angled acoustic baffle panels (hull-white + anodized-slate ribs — REPLACES mkvm_smoked_glass!)
    baffle_angles = (-54.0, -38.0, -22.0, 22.0, 38.0, 54.0)
    for bi, ang_deg in enumerate(baffle_angles):
        ang = math.radians(ang_deg)
        bx = math.sin(ang) * 3.44
        bz = 1.68 + math.cos(ang) * 2.18
        for by in (-1.02, 1.02):
            b.box((bx, by, bz), (0.42, 1.72, 0.06), "mkvm_hull_composite_white", bucket="plate", rot=(0.0, ang, 0.0))
            b.box((bx * 0.985, by, bz - 0.035), (0.34, 1.64, 0.020), "mkvm_anodized_slate", bucket="mech", rot=(0.0, ang, 0.0))

    # Twin continuous overhead architectural warm LED light strips + central cyan tunnel wayfinding light spine!
    for lx in (-1.18, 1.18):
        b.box((lx, 0.0, 3.84), (0.16, bay_d - 0.14, 0.07), "mkvm_anodized_slate", bucket="mech")
        b.box((lx, 0.0, 3.795), (0.095, bay_d - 0.18, 0.022), "mkvm_emissive_warm_led", bucket="raw")
    b.box((0.0, 0.0, 3.94), (0.22, bay_d - 0.14, 0.06), "mkvm_anodized_slate", bucket="mech")
    b.box((0.0, 0.0, 3.90), (0.055, bay_d - 0.18, 0.018), "mkvm_emissive_cyan_nav", bucket="raw")

    # Lower interior wall service access doors w/ knuckle hinges, compression latches, louver vents, keypad & junction box!
    for sx in (-3.50, 3.50):
        side = -1.0 if sx < 0 else 1.0
        rot_in = (0.0, 0.0, -math.pi * 0.5 if side > 0 else math.pi * 0.5)
        b.tube((sx - side * 0.12, -2.14, 1.16), (sx - side * 0.12, 2.14, 1.16), 0.026, "mkvm_titanium_silver", segs=12)
        b.chamfer_box((sx - side * 0.04, 0.0, 1.48), (0.08, 1.24, 1.26), cut=0.03, mat="mkvm_anodized_slate", bucket="mech")
        b.box((sx - side * 0.085, 0.0, 1.98), (0.018, 1.04, 0.030), "mkvm_emissive_warm_led", bucket="raw")
        t3.add_hinge_knuckle_pin(a, center=(sx - side * 0.082, -0.58, 1.48), length=0.86, leaf_w=0.06, leaf_t=0.012, knuckle_r=0.016, knuckles=5, rot=rot_in)
        t3.add_compression_latch_handle(a, center=(sx - side * 0.084, 0.46, 1.48), width=0.11, height=0.16, depth=0.028, rot=rot_in)
        t3.add_angled_louver_vent_grille(a, center=(sx - side * 0.082, 0.0, 1.56), width=0.72, height=0.46, depth=0.042, blade_count=7, angle_deg=24.0, rot=rot_in)
        t3.add_keypad_access_terminal(a, center=(sx - side * 0.084, -0.82, 1.24), width=0.14, height=0.20, depth=0.032, rot=rot_in)
        t3.add_cable_gland_junction_box(a, center=(sx - side * 0.084, 0.88, 0.82), width=0.28, height=0.22, depth=0.075, glands_bottom=3, glands_side=1, rot=rot_in)
        t3.add_rivet_seam_strip(a, p0=(sx - side * 0.082, -1.96, 1.88), p1=(sx - side * 0.082, 1.96, 1.88), width=0.040, thick=0.008, pitch=0.32, up=(-side, 0.0, 0.0))


# ===========================================================================
# CATEGORY 2 — GRITTY BACK-ALLEY & REAR-WALL MICRO-DETAIL (Parts 11 - 18)
# ===========================================================================

def build_mkvm_wall_hvac_condenser_stack_3m(b: VertMaritimeMicroBuilder) -> None:
    """11. Tier-3 AAA 3m wall-mounted industrial AC/heat-exchanger stack (100% opaque Nanite)
    w/ axial fans, flanged copper coolant manifolds, rotary valve, cooling heatsinks, breaker box & braided hoses."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    # Twin heavy vertical wall-mounting Unistrut C-channel rails along rear wall face (Y=+0.40, Z=0.04..2.98m)
    for sx in (-0.82, 0.82):
        b.c_channel((sx, 0.40, 0.04), (sx, 0.40, 2.98), depth=0.09, flange_w=0.11, thick=0.022, mat="mkvm_weathered_cast_iron", bucket="mech")
        for bz in (0.18, 1.05, 1.98, 2.86):
            t3.add_recessed_hex_bolt_plate(a, center=(sx, 0.43, bz), width=0.18, height=0.14, thick=0.018, cols=2, rows=1, rot=(math.pi * 0.5, 0.0, 0.0))

    # 3 Stacked industrial wall-mounted condenser fan units at Z = 0.46, 1.44, 2.42m!
    unit_specs = [
        (0.46, 1.46, 0.66, 0.72, "mkvm_hull_composite_white", "mkvm_emissive_status_green", 2),
        (1.44, 1.38, 0.62, 0.68, "mkvm_titanium_silver",      "mkvm_emissive_status_green", 2),
        (2.42, 1.24, 0.58, 0.64, "mkvm_marine_steel_teal",    "mkvm_emissive_amber_beacon", 1),
    ]
    for ui, (uz, uw, ud, uh, body_mat, led_mat, n_fans) in enumerate(unit_specs):
        b_z = uz - uh * 0.5 - 0.03
        for sx in (-uw * 0.40, uw * 0.40):
            b.box((sx, 0.08, b_z), (0.075, ud + 0.08, 0.06), "mkvm_weathered_cast_iron", bucket="mech")
            b.beam((sx, 0.38, b_z - 0.34), (sx, -ud * 0.44, b_z - 0.02), 0.058, 0.058, "mkvm_weathered_cast_iron", bucket="mech")
            t3.add_gusset_bracket_rib(a, center=(sx, 0.24, b_z - 0.16), length=0.22, height=0.18, thick=0.016, flange_w=0.048, lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5))
            for py in (-ud * 0.34, ud * 0.30):
                b.cylinder((sx, py, b_z + 0.035), 0.038, 0.035, "mk_upholstery", segs=10, bucket="fine")
        cy = 0.38 - ud * 0.5 - 0.04
        b.chamfer_box((0.0, cy, uz), (uw, ud, uh), cut=0.04, mat=body_mat, bucket="plate")
        b.chamfer_box((0.0, cy, uz + uh * 0.5 + 0.022), (uw + 0.04, ud + 0.05, 0.045), cut=0.02, mat="mkvm_anodized_slate", bucket="mech")
        # Tier-3 side intake louver vent grille on -X end
        t3.add_angled_louver_vent_grille(a, center=(-uw * 0.5 - 0.01, cy, uz), width=ud * 0.72, height=uh * 0.68, depth=0.048, blade_count=7, angle_deg=26.0, rot=(0.0, 0.0, -math.pi * 0.5))
        front_y = cy - ud * 0.5
        if n_fans == 2:
            for fx in (-uw * 0.24, uw * 0.22):
                b.axial_fan_unit(
                    (fx, front_y - 0.015, uz), radius=uh * 0.36, depth=0.11, n_blades=7,
                    rot=(math.pi * 0.5, 0.0, 0.0), shroud_mat="mkvm_anodized_slate",
                    blade_mat="mkvm_titanium_silver", guard_mat="mkvm_weathered_cast_iron",
                )
        else:
            b.axial_fan_unit(
                (-uw * 0.14, front_y - 0.015, uz), radius=uh * 0.39, depth=0.12, n_blades=7,
                rot=(math.pi * 0.5, 0.0, 0.0), shroud_mat="mkvm_anodized_slate",
                blade_mat="mkvm_titanium_silver", guard_mat="mkvm_weathered_cast_iron",
            )
            t3.add_industrial_toggle_breaker_panel(a, center=(uw * 0.32, front_y - 0.018, uz - 0.12), width=0.22, height=0.18, depth=0.032, cols=3, rows=2)
            b.pressure_gauge((uw * 0.32, front_y - 0.04, uz + 0.10), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.048, glow_mat="mkvm_emissive_cyan_nav")
        b.box((uw * 0.44, front_y - 0.016, uz + uh * 0.36), (0.075, 0.018, 0.024), led_mat, bucket="raw")
        for oz in (-0.11, 0.08):
            b.cylinder((uw * 0.5 + 0.05, cy + 0.06, uz + oz), 0.024, 0.12, "mkvm_brushed_brass", segs=8, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # Sweeping multi-bend bare COPPER coolant manifold pipes + Tier-3 flanged elbows, rotary valve, junction box & braided drain!
    for pi, (px, pr) in enumerate(((0.94, 0.026), (1.03, 0.019))):
        b.tube((px, 0.28, 0.08), (px, 0.28, 2.74), pr, "mkvm_copper_coolant", segs=12)
        for uz, uw, _, _, _, _, _ in unit_specs:
            oz = -0.11 if pi == 0 else 0.08
            b.bezier_hose(
                (uw * 0.5 + 0.08, 0.10, uz + oz), (px, 0.10, uz + oz),
                (px, 0.22, uz + oz), (px, 0.28, uz + oz),
                radius=pr * 0.92, segs=10, ring_segs=8, mat="mkvm_copper_coolant", clamp_mat="mkvm_brushed_brass", n_clamps=1, add_fittings=True,
            )
        if pi == 0:
            t3.add_flanged_pipe_elbow_manifold(a, center=(px, 0.24, 2.50), pipe_r=0.028, bend_r=0.08, angle_deg=90.0, bolt_count=6, rot=(0.0, 0.0, math.pi))
        for fz in (0.95, 1.92):
            b.cylinder((px, 0.28, fz), pr * 1.55, 0.048, "mkvm_brushed_brass", segs=14, bucket="smooth")
            b.cylinder((px, 0.28, fz), pr * 1.38, 0.072, "mkvm_anodized_slate", segs=12, bucket="smooth")
    t3.add_rotary_handwheel_valve(a, center=(0.94, 0.18, 1.12), radius=0.09, spokes=5, stem_h=0.09, rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_cable_gland_junction_box(a, center=(0.82, 0.24, 0.56), width=0.22, height=0.18, depth=0.075, glands_bottom=3, glands_side=1)
    t3.add_braided_hose_loom(
        a, p0=(-0.86, 0.22, 2.12), p1=(-0.95, 0.20, 1.42), p2=(-0.92, 0.26, 0.68), p3=(-0.94, 0.28, 0.04),
        radius=0.018, strands=2, segs=16, ring_segs=8, n_clamps=3,
    )


def build_mkvm_alley_folding_noodle_table_2m(b: VertMaritimeMicroBuilder) -> None:
    """12. Tier-3 AAA 2m sci-fi street-alley folding vendor table (100% opaque Nanite, ZERO glass)
    w/ 4 stools, scissor-leg gussets, folding hinge locks, brass-louvered lantern cage, bowls & menu plaque."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    # Folding brushed-titanium & anodized-slate cross-braced scissor legs (Z=0.0..0.74m, table 1.26 x 0.80m)
    for sx in (-0.50, 0.50):
        side = -1.0 if sx < 0 else 1.0
        b.tube((sx, -0.32, 0.02), (sx, 0.30, 0.72), 0.018, "mkvm_anodized_slate", segs=10)
        b.tube((sx, 0.32, 0.02), (sx, -0.30, 0.72), 0.018, "mkvm_anodized_slate", segs=10)
        b.cylinder((sx, 0.0, 0.37), 0.032, 0.068, "mkvm_brushed_brass", segs=12, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        b.tube((sx, -0.31, 0.025), (sx, 0.31, 0.025), 0.016, "mkvm_titanium_silver", segs=10)
        t3.add_gusset_bracket_rib(a, center=(sx, 0.0, 0.58), length=0.18, height=0.14, thick=0.014, flange_w=0.038, lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5))
        t3.add_hinge_knuckle_pin(a, center=(sx, 0.0, 0.715), length=0.16, leaf_w=0.036, leaf_t=0.008, knuckle_r=0.011, knuckles=4, rot=(0.0, 0.0, math.pi * 0.5 if side > 0 else -math.pi * 0.5))
        for fy in (-0.32, 0.32):
            b.cylinder((sx, fy, 0.015), 0.024, 0.030, "mkvm_anodized_slate", segs=10, bucket="fine")
    b.tube((-0.50, 0.0, 0.37), (0.50, 0.0, 0.37), 0.016, "mkvm_titanium_silver", segs=10)
    b.tube((-0.48, 0.0, 0.70), (0.48, 0.0, 0.70), 0.018, "mkvm_anodized_slate", segs=10)
    t3.add_cable_gland_junction_box(a, center=(0.0, 0.24, 0.65), width=0.20, height=0.12, depth=0.06, glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi))

    # Chamfered folding tabletop (teak-inlaid brushed-titanium frame w/ brass lip, rivet strips & 2 induction warmers!)
    b.chamfer_box((0.0, 0.0, 0.75), (1.26, 0.80, 0.044), cut=0.06, mat="mkvm_titanium_silver", bucket="plate")
    b.chamfer_box((0.0, 0.0, 0.768), (1.14, 0.68, 0.024), cut=0.04, mat="mkvm_teak_deck_wood", bucket="mech")
    for sy in (-0.39, 0.39):
        b.box((0.0, sy, 0.778), (1.16, 0.022, 0.022), "mkvm_brushed_brass", bucket="fine")
        t3.add_rivet_seam_strip(a, p0=(-0.54, sy * 1.01, 0.75), p1=(0.54, sy * 1.01, 0.75), width=0.024, thick=0.005, pitch=0.14, up=(0.0, 1.0 if sy > 0 else -1.0, 0.0))
    for sx in (-0.62, 0.62):
        b.box((sx, 0.0, 0.778), (0.022, 0.68, 0.022), "mkvm_brushed_brass", bucket="fine")
    for bx in (-0.34, 0.32):
        b.ring((bx, -0.16, 0.783), 0.11, 0.092, 0.008, "mkvm_emissive_warm_led", segs=18, bucket="raw")
    t3.add_compression_latch_handle(a, center=(0.0, -0.395, 0.745), width=0.08, height=0.042, depth=0.022)

    # 4 Compact sculpted sci-fi nesting alley stools positioned organically around table (Z=0.0..0.48m)!
    stool_specs = [
        (-0.34, -0.64,  0.14, "mkvm_marine_steel_teal"),
        ( 0.34, -0.62, -0.18, "mkvm_polymer_crate_ochre"),
        (-0.36,  0.64, -0.12, "mkvm_polymer_crate_ochre"),
        ( 0.36,  0.66,  0.22, "mkvm_marine_steel_teal"),
    ]
    for sx, sy, syaw, seat_mat in stool_specs:
        b.push_xform(Matrix.Translation(Vector((sx, sy, 0.0))) @ Matrix.Rotation(syaw, 4, "Z"))
        for li in range(4):
            ang = li * math.pi * 0.5 + math.pi * 0.25
            b.tube((math.cos(ang) * 0.21, math.sin(ang) * 0.21, 0.01),
                   (math.cos(ang) * 0.14, math.sin(ang) * 0.14, 0.44), 0.013, "mkvm_anodized_slate", segs=8)
        b.ring((0.0, 0.0, 0.16), 0.195, 0.175, 0.018, "mkvm_titanium_silver", segs=16, bucket="fine")
        b.chamfer_box((0.0, 0.0, 0.455), (0.34, 0.34, 0.044), cut=0.08, mat=seat_mat, bucket="mech")
        b.box((0.0, 0.0, 0.478), (0.10, 0.028, 0.012), "mkvm_anodized_slate", bucket="fine")
        b.pop_xform()

    # HERO TABLETOP DRESSING: 2 Ramen/Broth Bowls + Tumblers + Condiment Caddy + 100% OPAQUE Brass-Louvered Lantern!
    for bx, by, b_mat in ((-0.34, -0.16, "mkvm_pennant_crimson"), (0.32, -0.16, "mkvm_hull_composite_white")):
        bowl_prof = [(0.052, 0.0), (0.072, 0.022), (0.102, 0.068), (0.108, 0.095), (0.096, 0.095), (0.082, 0.036), (0.042, 0.016)]
        b.lathe(bowl_prof, center=(bx, by, 0.782), segs=18, mat=b_mat, bucket="smooth", closed=False)
        b.cylinder((bx, by, 0.855), 0.092, 0.010, "mkvm_polymer_crate_ochre", segs=16, bucket="raw")
        b.tube((bx - 0.12, by + 0.05, 0.882), (bx + 0.12, by + 0.07, 0.882), 0.004, "mkvm_teak_deck_wood", segs=6)
        b.tube((bx - 0.12, by + 0.03, 0.882), (bx + 0.12, by + 0.04, 0.882), 0.004, "mkvm_teak_deck_wood", segs=6)
    for tx, ty in ((-0.16, -0.22), (0.14, 0.18)):
        b.cylinder((tx, ty, 0.835), 0.034, 0.105, "mkvm_titanium_silver", segs=14, bucket="smooth", r_top=0.038)
        b.ring((tx, ty, 0.888), 0.039, 0.031, 0.012, "mkvm_brushed_brass", segs=14, bucket="fine")
    b.chamfer_box((0.34, 0.16, 0.822), (0.24, 0.18, 0.075), cut=0.02, mat="mkvm_anodized_slate", bucket="mech")
    b.tube((0.24, 0.16, 0.86), (0.44, 0.16, 0.86), 0.008, "mkvm_brushed_brass", segs=8)
    b.cylinder((0.29, 0.14, 0.895), 0.026, 0.12, "mkvm_pennant_crimson", segs=12, bucket="smooth", r_top=0.014)
    b.cylinder((0.36, 0.13, 0.880), 0.022, 0.09, "mkvm_hull_composite_white", segs=12, bucket="smooth")
    b.cylinder((0.39, 0.20, 0.885), 0.020, 0.10, "mkvm_polymer_crate_ochre", segs=12, bucket="smooth")
    # Centerpiece rechargeable Sci-Fi Tabletop Brass Fresnel Lantern (100% OPAQUE — REPLACES mkvm_panoramic_glass!)
    t3.add_fresnel_strobe_beacon(a, center=(-0.02, 0.10, 0.78), radius=0.088, height=0.29, guard_posts=4, emitter_mat="emi_warm")
    b.chamfer_box((-0.40, 0.20, 0.885), (0.19, 0.032, 0.20), cut=0.01, mat="mkvm_anodized_slate", bucket="fine", rot=(math.radians(10.0), 0.0, 0.20))
    b.atlas_quad((-0.40, 0.180, 0.885), 0.16, 0.16, atlas="urban", region="blade_ramen_24h", facing="-Y", tilt_x=math.radians(10.0), yaw_z=0.20)


def build_mkvm_wall_utility_meter_cabinet_3m(b: VertMaritimeMicroBuilder) -> None:
    """13. Tier-3 AAA 3m wall-mounted civic power-junction, fiber patch & pressure gauge cabinet (100% opaque Nanite, ZERO glass)
    w/ hooded MFD, breaker bank, flanged pipe manifold, rotary valve, knuckle hinges, latches & braided looms."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    # Bolted rear galvanized Unistrut mounting rack frame (Y=+0.26, X=-1.26..+1.26, Z=0.02..2.42m)
    for sx in (-1.18, -0.38, 0.42, 1.18):
        b.c_channel((sx, 0.26, 0.02), (sx, 0.26, 2.38), depth=0.065, flange_w=0.075, thick=0.018, mat="mkvm_weathered_cast_iron", bucket="mech")
    for hz in (0.36, 1.18, 2.04):
        b.box((0.0, 0.25, hz), (2.52, 0.055, 0.07), "mkvm_anodized_slate", bucket="mech")

    # LEFT CABINET (-0.82, Z=0.72..1.98): Heavy civic HV power-junction box w/ hooded MFD, breaker bank, hinges & latch!
    b.chamfer_box((-0.82, 0.04, 1.35), (0.82, 0.38, 1.24), cut=0.04, mat="mkvm_anodized_slate", bucket="plate")
    b.chamfer_box((-0.82, 0.01, 2.00), (0.88, 0.48, 0.09), cut=0.03, mat="mkvm_titanium_silver", bucket="plate", rot=(math.radians(10.0), 0.0, 0.0))
    b.chamfer_box((-0.82, -0.155, 1.35), (0.72, 0.04, 1.12), cut=0.025, mat="mkvm_titanium_silver", bucket="mech")
    b.box((-0.82, -0.178, 0.90), (0.64, 0.018, 0.10), "mkvm_marine_safety_amber", bucket="fine")
    t3.add_recessed_mfd_bezel_screen(a, center=(-0.82, -0.178, 1.56), width=0.54, height=0.42, depth=0.038, tile="power_grid", hood_depth=0.028)
    t3.add_industrial_toggle_breaker_panel(a, center=(-0.92, -0.180, 1.14), width=0.34, height=0.24, depth=0.032, cols=4, rows=2)
    t3.add_hinge_knuckle_pin(a, center=(-1.18, -0.165, 1.35), length=0.82, leaf_w=0.055, leaf_t=0.010, knuckle_r=0.014, knuckles=5)
    t3.add_compression_latch_handle(a, center=(-0.54, -0.180, 1.16), width=0.09, height=0.16, depth=0.028)

    # CENTER CABINET (+0.04, Z=0.84..1.96): Fiber-optic civic data patch cabinet w/ 100% OPAQUE louvered bay (REPLACES mkvm_smoked_glass!)
    b.chamfer_box((0.04, 0.06, 1.40), (0.74, 0.34, 1.12), cut=0.035, mat="mkvm_marine_steel_teal", bucket="plate")
    b.chamfer_box((0.04, -0.115, 1.40), (0.62, 0.04, 0.98), cut=0.025, mat="mkvm_anodized_slate", bucket="mech")
    for bi in range(5):
        bz = 1.06 + bi * 0.165
        b.box((0.04, -0.05, bz), (0.48, 0.14, 0.11), "mkvm_weathered_cast_iron", bucket="fine")
        b.box((-0.10, -0.122, bz), (0.12, 0.012, 0.020), "mkvm_emissive_cyan_nav", bucket="raw")
        b.box((0.12, -0.122, bz), (0.06, 0.012, 0.020), "mkvm_emissive_status_green", bucket="raw")
    b.bezier_hose((-0.14, -0.10, 1.56), (-0.02, -0.14, 1.40), (0.14, -0.14, 1.24), (0.16, -0.10, 1.08),
                  radius=0.011, segs=12, ring_segs=6, mat="mkvm_marine_safety_amber", clamp_mat="mkvm_brushed_brass", n_clamps=0, add_fittings=False)
    # Protective brass-and-slate recessed security louver frame (ZERO glass!) + hinge & latch
    t3.add_angled_louver_vent_grille(a, center=(0.04, -0.135, 1.72), width=0.50, height=0.22, depth=0.030, blade_count=5, angle_deg=24.0)
    t3.add_hinge_knuckle_pin(a, center=(-0.27, -0.125, 1.40), length=0.72, leaf_w=0.048, leaf_t=0.010, knuckle_r=0.013, knuckles=5)
    t3.add_compression_latch_handle(a, center=(0.31, -0.135, 1.38), width=0.08, height=0.14, depth=0.024)

    # RIGHT CLUSTER (+0.86, Z=0.78..1.92): Pressure gauge manifold, flanged copper elbow & Tier-3 rotary shutoff valve!
    b.chamfer_box((0.86, 0.14, 1.38), (0.68, 0.14, 1.08), cut=0.03, mat="mkvm_anodized_slate", bucket="plate")
    b.tube((0.56, 0.00, 1.26), (1.16, 0.00, 1.26), 0.034, "mkvm_copper_coolant", segs=14)
    b.tube((0.56, 0.00, 1.56), (1.16, 0.00, 1.56), 0.026, "mkvm_titanium_silver", segs=12)
    t3.add_flanged_pipe_elbow_manifold(a, center=(0.64, 0.02, 1.26), pipe_r=0.034, bend_r=0.09, angle_deg=90.0, bolt_count=6)
    for gx, g_glow in ((0.66, "mkvm_emissive_cyan_nav"), (0.86, "mkvm_emissive_status_green"), (1.06, "mkvm_emissive_cyan_nav")):
        b.pressure_gauge((gx, -0.02, 1.72), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.068, glow_mat=g_glow)
        b.cylinder((gx, 0.00, 1.62), 0.018, 0.12, "mkvm_brushed_brass", segs=8, bucket="fine")
    b.cylinder((0.74, -0.01, 1.06), 0.075, 0.24, "mkvm_titanium_silver", segs=16, bucket="smooth")
    t3.add_rotary_handwheel_valve(a, center=(1.02, -0.04, 1.06), radius=0.11, spokes=5, stem_h=0.09, rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_cable_gland_junction_box(a, center=(0.86, 0.08, 0.56), width=0.34, height=0.24, depth=0.085, glands_bottom=4, glands_side=2)

    # Top & Bottom vertical rigid conduit stubs + braided interconnect hose loom!
    for cx, r_c, c_mat in (
        (-1.04, 0.030, "mkvm_weathered_cast_iron"), (-0.86, 0.024, "mkvm_titanium_silver"),
        (-0.66, 0.024, "mkvm_titanium_silver"),     (-0.12, 0.022, "mkvm_marine_steel_teal"),
        ( 0.06, 0.026, "mkvm_weathered_cast_iron"), ( 0.22, 0.020, "mkvm_copper_coolant"),
        ( 0.72, 0.028, "mkvm_copper_coolant"),      ( 0.98, 0.024, "mkvm_titanium_silver"),
    ):
        b.tube((cx, 0.14, 0.02), (cx, 0.14, 0.86), r_c, c_mat, segs=10)
        b.tube((cx, 0.14, 1.94), (cx, 0.14, 2.42), r_c, c_mat, segs=10)
        for cz in (0.36, 2.18):
            b.cylinder((cx, 0.14, cz), r_c * 1.42, 0.045, "mkvm_brushed_brass", segs=10, bucket="fine")
    t3.add_braided_hose_loom(
        a, p0=(-0.44, 0.04, 0.74), p1=(-0.42, -0.08, 0.46), p2=(-0.08, -0.08, 0.46), p3=(-0.06, 0.04, 0.84),
        radius=0.020, strands=2, segs=14, ring_segs=8, n_clamps=2,
    )


def build_mkvm_alley_overhead_lantern_span_6m(b: VertMaritimeMicroBuilder) -> None:
    """14. Tier-3 AAA 6m wall-to-wall catenary alley lantern & pennant span (100% opaque Nanite, ZERO glass)
    w/ bolted wall-anchor plates, tension struts, NEMA power junction boxes, brass-caged warm lanterns & blade signs."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    # Twin heavy bolted wall-anchor bracket plates w/ Tier-3 hex-bolt plates, gussets, junction box & turnbuckles!
    for sx in (-2.96, 2.96):
        side = -1.0 if sx < 0 else 1.0
        rot_in = (0.0, 0.0, -math.pi * 0.5 if side > 0 else math.pi * 0.5)
        b.chamfer_box((sx, 0.0, 1.56), (0.08, 0.42, 0.56), cut=0.03, mat="mkvm_weathered_cast_iron", bucket="plate")
        t3.add_recessed_hex_bolt_plate(a, center=(sx - side * 0.042, 0.0, 1.56), width=0.44, height=0.34, thick=0.014, cols=3, rows=2, rot=(0.0, -side * math.pi * 0.5, 0.0))
        t3.add_gusset_bracket_rib(a, center=(sx - side * 0.12, 0.0, 1.32), length=0.18, height=0.18, thick=0.018, flange_w=0.048, lightening_holes=1, rot=(0.0, 0.0, math.pi if side > 0 else 0.0))
        t3.add_cable_gland_junction_box(a, center=(sx - side * 0.08, 0.0, 1.12), width=0.22, height=0.16, depth=0.070, glands_bottom=2, glands_side=1, rot=rot_in)
        t3.add_awning_tension_strut_and_grommet(a, p_wall=(sx - side * 0.05, 0.0, 1.72), p_edge=(sx - side * 0.42, -0.10, 1.58), strut_r=0.014, wire_r=0.005)
        for ty, tz in ((-0.10, 1.66), (0.10, 1.52)):
            b.cylinder((sx - side * 0.18, ty, tz), 0.022, 0.24, "mkvm_brushed_brass", segs=10, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # Twin gracefully sagging multi-strand steel catenary cables spanning X=-2.80..+2.80
    def _cat_z(x: float, base_z: float, sag: float) -> float:
        u = x / 2.80
        return base_z - sag * (1.0 - u * u)

    n_seg = 24
    for cy, bz, sag, rad, cmat in (
        (-0.10, 1.66, 0.54, 0.012, "mkvm_anodized_slate"),
        ( 0.10, 1.52, 0.68, 0.010, "mkvm_titanium_silver"),
    ):
        pts = [Vector((-2.80 + 5.60 * (i / n_seg), cy, _cat_z(-2.80 + 5.60 * (i / n_seg), bz, sag))) for i in range(n_seg + 1)]
        b.sweep_polyline(pts, radius=rad, ring_segs=8, mat=cmat, bucket="smooth")

    # 7 Glowing warm sci-fi ribbed alley lanterns w/ 100% OPAQUE brass-ringed cages (REPLACES mkvm_panoramic_glass!)
    lantern_xs = (-2.26, -1.52, -0.76, 0.0, 0.76, 1.52, 2.26)
    for li, lx in enumerate(lantern_xs):
        top_z = _cat_z(lx, 1.66, 0.54)
        drop = 0.22 + (li % 2) * 0.14
        lz = top_z - drop
        b.tube((lx, -0.10, top_z), (lx, -0.10, lz + 0.18), 0.008, "mkvm_anodized_slate", segs=6)
        b.cylinder((lx, -0.10, lz + 0.175), 0.105, 0.045, "mkvm_anodized_slate", segs=16, bucket="mech", r_top=0.068)
        b.ring((lx, -0.10, lz + 0.145), 0.112, 0.095, 0.018, "mkvm_brushed_brass", segs=16, bucket="fine")
        l_prof = [(0.065, -0.15), (0.125, -0.09), (0.142, 0.0), (0.125, 0.09), (0.065, 0.15)]
        b.lathe(l_prof, center=(lx, -0.10, lz), segs=18, mat="mkvm_lantern_amber_glow", bucket="smooth", closed=False)
        # Equatorial brass guard rings + 4 curved bronze cage ribs (ZERO translucent glass!)
        for hz, hr in ((-0.075, 0.132), (0.0, 0.138), (0.075, 0.132)):
            b.ring((lx, -0.10, lz + hz), hr, hr - 0.011, 0.012, "mkvm_brushed_brass", segs=18, bucket="fine")
        for ri in range(4):
            ang = ri * math.pi * 0.5 + math.pi * 0.25
            b.bezier_hose(
                (lx + math.cos(ang) * 0.088, -0.10 + math.sin(ang) * 0.088, lz + 0.15),
                (lx + math.cos(ang) * 0.145, -0.10 + math.sin(ang) * 0.145, lz + 0.06),
                (lx + math.cos(ang) * 0.145, -0.10 + math.sin(ang) * 0.145, lz - 0.06),
                (lx + math.cos(ang) * 0.088, -0.10 + math.sin(ang) * 0.088, lz - 0.15),
                radius=0.006, segs=8, ring_segs=6, mat="mkvm_anodized_slate", clamp_mat="mkvm_brushed_brass", n_clamps=0, add_fittings=False,
            )
        b.cylinder((lx, -0.10, lz - 0.165), 0.072, 0.036, "mkvm_brushed_brass", segs=14, bucket="fine", r_top=0.096)
        b.cylinder((lx, -0.10, lz - 0.215), 0.018, 0.075, "mkvm_pennant_crimson", segs=10, bucket="smooth", r_top=0.008)

    # 6 Alternating woven pennant banners + 2 solid-backed double-sided neon alley blade signlets!
    pennant_xs = (-1.90, -1.14, -0.38, 0.38, 1.14, 1.90)
    for pi, px in enumerate(pennant_xs):
        pz = _cat_z(px, 1.52, 0.68)
        pmat = "mkvm_pennant_crimson" if pi % 2 == 0 else "mkvm_awning_canvas"
        b.box((px, 0.10, pz - 0.02), (0.28, 0.022, 0.022), "mkvm_brushed_brass", bucket="fine")
        flag_xz = [(-0.13, 0.0), (0.13, 0.0), (0.12, -0.44), (0.0, -0.34), (-0.12, -0.44)]
        b.extrude_poly(flag_xz, 0.014, axis="Y", center=(px, 0.10, pz - 0.03), mat=pmat, bucket="raw", rot=(math.radians(8.0 * (1 if pi % 2 == 0 else -1)), 0.0, 0.0))

    for sx, reg in ((-1.14, "blade_ramen_24h"), (1.14, "blade_salvage_mods")):
        sz = _cat_z(sx, 1.66, 0.54) - 0.52
        b.tube((sx, -0.10, sz + 0.22), (sx, -0.10, _cat_z(sx, 1.66, 0.54)), 0.010, "mkvm_anodized_slate", segs=6)
        b.chamfer_box((sx, -0.10, sz), (0.42, 0.065, 0.44), cut=0.02, mat="mkvm_anodized_slate", bucket="mech")
        b.atlas_quad((sx, -0.136, sz), 0.36, 0.38, atlas="urban", region=reg, facing="-Y")
        b.atlas_quad((sx, -0.064, sz), 0.36, 0.38, atlas="urban", region=reg, facing="+Y")


def build_mkvm_armored_service_door_intercom_3m(b: VertMaritimeMicroBuilder) -> None:
    """15. Tier-3 AAA Recessed 3m heavy industrial back-alley steel service bulkhead door (100% opaque Nanite, ZERO
    glass, SmartObject intercom button faces & outer bounds preserved) w/ knuckle hinges, keypad, MFD & armor plates."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    # Heavy chamfered concrete-and-basalt structural wall bulkhead surround (2.60w x 0.68d x 2.94h, rear at Y=+0.34)
    b.chamfer_box((0.0, 0.12, 0.05), (2.60, 0.56, 0.10), cut=0.04, mat="mkvm_basalt_plinth", bucket="heavy")
    b.chamfer_box((-1.04, 0.12, 1.48), (0.52, 0.48, 2.86), cut=0.05, mat="mkvm_arch_concrete", bucket="heavy")
    b.chamfer_box(( 0.94, 0.12, 1.48), (0.72, 0.48, 2.86), cut=0.05, mat="mkvm_arch_concrete", bucket="heavy")
    b.chamfer_box(( 0.00, 0.12, 2.66), (2.60, 0.52, 0.54), cut=0.05, mat="mkvm_arch_concrete", bucket="heavy")
    # Sloped cantilevered armored rain-drip lintel hood + Tier-3 watershed coping & knee gussets (Z=2.76..2.94)
    b.chamfer_box((0.0, -0.04, 2.84), (2.66, 0.72, 0.12), cut=0.04, mat="mkvm_anodized_slate", bucket="plate", rot=(math.radians(8.0), 0.0, 0.0))
    t3.add_architectural_coping_drip_trim(a, center=(0.0, 0.16, 2.88), length=2.56, width=0.26, height=0.07, joints=2)
    for gx in (-1.12, 1.12):
        t3.add_gusset_bracket_rib(a, center=(gx, -0.10, 2.54), length=0.24, height=0.24, thick=0.020, flange_w=0.056, lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5))
    # Jamb pier bolted anchor plates, left utility vent & rear intercom service panel
    for jz in (0.42, 2.18):
        t3.add_recessed_hex_bolt_plate(a, center=(-1.04, -0.125, jz), width=0.34, height=0.24, thick=0.016, cols=3, rows=2, rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_angled_louver_vent_grille(a, center=(-1.04, -0.125, 1.32), width=0.34, height=0.68, depth=0.045, blade_count=8, angle_deg=26.0)
    t3.add_keypad_access_terminal(a, center=(-0.98, 0.365, 1.12), width=0.18, height=0.28, depth=0.044, rot=(0.0, 0.0, math.pi))

    # Inner welded armored steel bulkhead doorframe lining + overhead pressure-seal track (X=-0.78..+0.58, Z=0.08..2.40)
    b.box((-0.76, 0.06, 1.24), (0.10, 0.36, 2.32), "mkvm_weathered_cast_iron", bucket="plate")
    b.box(( 0.56, 0.06, 1.24), (0.10, 0.36, 2.32), "mkvm_weathered_cast_iron", bucket="plate")
    b.box((-0.10, 0.06, 2.38), (1.42, 0.36, 0.10), "mkvm_weathered_cast_iron", bucket="plate")
    t3.add_sliding_door_track_and_seal(a, center=(-0.10, -0.02, 2.36), length=1.34, track_w=0.12, track_h=0.075, is_overhead=True)
    b.box((-0.10, 0.04, 0.095), (1.38, 0.34, 0.05), "mkvm_titanium_silver", bucket="mech")

    # HEAVY ARMORED BACK-ALLEY STEEL SERVICE DOOR LEAF (recessed cleanly at Y=+0.12, X=-0.70..+0.50, Z=0.12..2.32)!
    b.chamfer_box((-0.10, 0.13, 1.22), (1.20, 0.14, 2.20), cut=0.04, mat="mkvm_anodized_slate", bucket="plate")
    # Tier-3 bolted ballistic armor plates + aerospace seam rivets on upper/lower door leaf
    t3.add_ballistic_reactive_armor_tile(a, center=(-0.10, 0.048, 0.44), width=0.96, height=0.52, thick=0.052)
    t3.add_ballistic_reactive_armor_tile(a, center=(-0.10, 0.048, 2.02), width=0.96, height=0.44, thick=0.052)
    t3.add_rivet_seam_strip(a, p0=(-0.62, 0.056, 0.82), p1=(0.42, 0.056, 0.82), width=0.038, thick=0.008, pitch=0.10, up=(0.0, -1.0, 0.0))
    t3.add_rivet_seam_strip(a, p0=(-0.62, 0.056, 1.38), p1=(0.42, 0.056, 1.38), width=0.038, thick=0.008, pitch=0.10, up=(0.0, -1.0, 0.0))
    b.box((-0.10, 0.045, 0.78), (1.04, 0.025, 0.065), "mkvm_marine_safety_amber", bucket="fine")

    # OPAQUE Armored Blast-Shutter Peep Viewport w/ Louvers, Warm Slit & 3 Chrome Guard Bars (REPLACES mkvm_smoked_glass!)
    b.chamfer_box((-0.10, 0.04, 1.62), (0.58, 0.06, 0.28), cut=0.025, mat="mkvm_weathered_cast_iron", bucket="mech")
    t3.add_angled_louver_vent_grille(a, center=(-0.10, 0.038, 1.62), width=0.48, height=0.20, depth=0.042, blade_count=4, angle_deg=32.0)
    b.box((-0.10, 0.048, 1.62), (0.40, 0.012, 0.024), "mkvm_emissive_warm_led", bucket="raw")
    for gz in (1.56, 1.62, 1.68):
        b.tube((-0.34, 0.010, gz), (0.14, 0.010, gz), 0.009, "mk_chrome", segs=8)

    # 3 Heavy Tier-3 Forged Knuckle Hinges along left door edge (X=-0.70)
    for hz in (0.42, 1.22, 2.02):
        t3.add_hinge_knuckle_pin(a, center=(-0.68, 0.04, hz), length=0.24, leaf_w=0.085, leaf_t=0.014, knuckle_r=0.022, knuckles=5)
    # Heavy Tier-3 Compression Deadbolt Handle + recessed pull bar on right edge (X=+0.36)
    t3.add_compression_latch_handle(a, center=(0.34, 0.048, 1.12), width=0.16, height=0.26, depth=0.044)
    b.tube((0.34, -0.022, 0.96), (0.34, -0.022, 1.28), 0.016, "mk_chrome", segs=12)

    # RIGHT JAMB SECURITY ACCESS STATION (X=+0.92, Y=-0.12, canonical keypad button center Z=1.12 m!):
    b.chamfer_box((0.92, -0.12, 1.36), (0.42, 0.10, 0.94), cut=0.03, mat="mkvm_anodized_slate", bucket="plate")
    # Hooded OPAQUE wide-angle intercom camera lens turret (REPLACES mkvm_smoked_glass!)
    b.chamfer_box((0.92, -0.18, 1.74), (0.28, 0.09, 0.16), cut=0.02, mat="mkvm_titanium_silver", bucket="mech")
    t3.add_holo_projector_emitter_lens(a, center=(0.84, -0.215, 1.74), radius=0.038, height=0.042, rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder((0.96, -0.232, 1.74), 0.012, 0.014, "mkvm_emissive_status_green", segs=10, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    # Tier-3 Hooded Intercom Status MFD Screen (`airlock_status`) + Weather-Hooded 12-Key Numeric Access Keypad (Z=1.12 m)!
    t3.add_recessed_mfd_bezel_screen(a, center=(0.92, -0.175, 1.48), width=0.34, height=0.26, depth=0.046, tile="airlock_status", hood_depth=0.032)
    t3.add_keypad_access_terminal(a, center=(0.92, -0.182, 1.12), width=0.22, height=0.30, depth=0.048)
    # Lower right jamb armored conduit junction box + braided cable drop
    t3.add_cable_gland_junction_box(a, center=(0.92, -0.135, 0.58), width=0.26, height=0.22, depth=0.085, glands_bottom=3, glands_side=1)
    t3.add_braided_hose_loom(a, p0=(0.92, -0.16, 0.70), p1=(1.04, -0.18, 0.78), p2=(1.04, -0.18, 0.86), p3=(0.92, -0.16, 0.92), radius=0.014, strands=2, segs=12, ring_segs=8, n_clamps=2)

    # Overhead caged industrial bulkhead doorway lamp + armored Fresnel amber beacon above lintel (Z=2.62)!
    b.chamfer_box((-0.10, -0.15, 2.62), (0.52, 0.14, 0.18), cut=0.03, mat="mkvm_anodized_slate", bucket="mech")
    b.box((-0.10, -0.21, 2.62), (0.36, 0.04, 0.08), "mkvm_emissive_warm_led", bucket="raw")
    for gx in (-0.24, -0.10, 0.04):
        b.box((gx, -0.232, 2.62), (0.018, 0.024, 0.12), "mkvm_weathered_cast_iron", bucket="fine")
    t3.add_fresnel_strobe_beacon(a, center=(0.92, -0.14, 2.62), radius=0.068, height=0.14, guard_posts=4, rot=(math.pi * 0.5, 0.0, 0.0), emitter_mat="emi_amber")


def build_mkvm_alley_crate_barrel_alcove_3m(b: VertMaritimeMicroBuilder) -> None:
    """16. Tier-3 AAA Asymmetric 3m stacked sci-fi polymer shipping cases, sealed alloy fluid drums & cargo dolly
    (100% opaque Nanite, SmartObject bounds & front crate handle preserved) w/ compression latches, valves & looms."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    # Weathered heavy timber-and-steel logistics pallet skid anchoring the main crate stack (Z=0.0..0.14m)
    b.box((-0.42, 0.10, 0.04), (1.68, 1.18, 0.08), "mkvm_weathered_dock_timber", bucket="heavy")
    for sx in (-1.12, -0.42, 0.28):
        b.box((sx, 0.10, 0.095), (0.14, 1.16, 0.05), "mkvm_anodized_slate", bucket="mech")
    for sy in (-0.44, -0.16, 0.12, 0.40, 0.62):
        b.box((-0.42, sy, 0.132), (1.68, 0.18, 0.032), "mkvm_weathered_dock_timber", bucket="plate")
    for sx_t in (-1.14, 0.30):
        for sy_t in (-0.40, 0.56):
            t3.add_tie_down_d_ring_recess(a, center=(sx_t, sy_t, 0.146), size=0.14, depth=0.022, ring_r=0.040)
    t3.add_recessed_hex_bolt_plate(a, center=(-0.42, -0.492, 0.06), width=0.42, height=0.09, thick=0.012, cols=3, rows=1, bolt_r=0.007, rot=(math.pi * 0.5, 0.0, 0.0))

    # Helper to build a Tier-3 molded sci-fi polymer shipping case w/ compression latches, knuckle hinges & seam rivets!
    def _polymer_case(pos, size, yaw, body_mat, lid_mat, tag_reg=None):
        b.push_xform(Matrix.Translation(Vector(pos)) @ Matrix.Rotation(yaw, 4, "Z"))
        sx, sy, sz = size
        b.chamfer_box((0.0, 0.0, sz * 0.46), (sx, sy, sz * 0.88), cut=0.04, mat=body_mat, bucket="plate")
        b.chamfer_box((0.0, 0.0, sz * 0.92), (sx + 0.03, sy + 0.03, sz * 0.16), cut=0.035, mat=lid_mat, bucket="plate")
        for rx in (-sx * 0.30, 0.0, sx * 0.30):
            b.box((rx, -sy * 0.505, sz * 0.48), (0.045, 0.025, sz * 0.66), lid_mat, bucket="mech")
            b.box((rx, +sy * 0.505, sz * 0.48), (0.045, 0.025, sz * 0.66), lid_mat, bucket="mech")
        for cx_s in (-1.0, 1.0):
            for cy_s in (-1.0, 1.0):
                b.box((cx_s * (sx * 0.5 - 0.03), cy_s * (sy * 0.5 - 0.03), sz * 0.50), (0.09, 0.09, sz * 0.92), "mk_upholstery", bucket="fine")
        # Tier-3 recessed compression paddle latches on front (-Y) + rear knuckle hinge + front seam rivets
        for lx in (-sx * 0.28, sx * 0.28):
            t3.add_compression_latch_handle(a, center=(lx, -sy * 0.502, sz * 0.80), width=0.088, height=0.120, depth=0.024)
        t3.add_hinge_knuckle_pin(a, center=(0.0, sy * 0.502, sz * 0.86), length=0.13, leaf_w=0.044, leaf_t=0.010, knuckle_r=0.012, knuckles=5, rot=(0.0, math.pi * 0.5, math.pi))
        t3.add_rivet_seam_strip(a, p0=(-sx * 0.38, -sy * 0.504, sz * 0.16), p1=(sx * 0.38, -sy * 0.504, sz * 0.16), width=0.028, thick=0.006, pitch=0.14, rivet_r=0.0045, up=(0.0, -1.0, 0.0))
        for ex in (-sx * 0.51, sx * 0.51):
            b.tube((ex, -0.10, sz * 0.60), (ex, 0.10, sz * 0.60), 0.014, "mkvm_titanium_silver", segs=8)
        if tag_reg is not None:
            b.atlas_quad((0.0, -sy * 0.520, sz * 0.48), min(0.42, sx * 0.52), min(0.20, sz * 0.36), atlas="signage", region=tag_reg, facing="-Y")
        b.pop_xform()

    # 3 Asymmetrically stacked sci-fi polymer shipping cases on pallet!
    _polymer_case((-0.76,  0.14, 0.15), (0.94, 0.72, 0.66),  0.04, "mkvm_polymer_crate_olive", "mkvm_anodized_slate", "mag_lock_deck")
    _polymer_case(( 0.08,  0.16, 0.15), (0.64, 0.62, 0.56), -0.08, "mkvm_polymer_crate_ochre", "mkvm_anodized_slate", "restricted_access")
    _polymer_case((-0.56,  0.12, 0.81), (0.82, 0.58, 0.54),  0.18, "mkvm_polymer_crate_olive", "mkvm_marine_safety_amber", "hangar_bay_01")

    # 3 Sealed Alloy Fluid Drums w/ flanged transfer manifold, shutoff handwheel valves & braided transfer hose!
    def _alloy_drum(pos, rot_e, body_mat, band_mat, with_valve: bool = False):
        b.push_xform(Matrix.Translation(Vector(pos)) @ _rot_mat(rot_e))
        b.cylinder((0.0, 0.0, 0.46), 0.285, 0.92, body_mat, segs=22, bucket="smooth")
        for rz in (0.04, 0.32, 0.60, 0.88):
            b.ring((0.0, 0.0, rz), 0.302, 0.280, 0.036, band_mat, segs=22, bucket="mech")
        b.cylinder((0.0, 0.0, 0.915), 0.268, 0.02, "mkvm_anodized_slate", segs=20, bucket="fine")
        b.cylinder((-0.11, 0.06, 0.942), 0.034, 0.042, "mkvm_brushed_brass", segs=8, bucket="fine")
        b.cylinder(( 0.10, -0.05, 0.940), 0.024, 0.036, "mkvm_titanium_silver", segs=8, bucket="fine")
        if with_valve:
            t3.add_rotary_handwheel_valve(a, center=(-0.09, 0.05, 0.93), radius=0.082, spokes=5, stem_h=0.10)
            t3.add_flanged_pipe_elbow_manifold(a, center=(0.03, -0.03, 0.93), pipe_r=0.024, bend_r=0.060, angle_deg=90.0, bolt_count=6, rot=(0.0, 0.0, math.pi))
        b.pop_xform()

    _alloy_drum(( 0.84,  0.22, 0.00), (0.0, 0.0, 0.0), "mkvm_marine_steel_teal", "mkvm_anodized_slate", with_valve=True)
    _alloy_drum(( 1.06, -0.34, 0.00), (0.0, 0.0, 0.4), "mkvm_anodized_slate",    "mkvm_marine_safety_amber", with_valve=True)
    t3.add_braided_hose_loom(
        a, p0=(0.88, 0.18, 0.99), p1=(0.94, 0.04, 1.12), p2=(1.00, -0.14, 1.10), p3=(1.04, -0.30, 0.99),
        radius=0.015, strands=2, segs=14, ring_segs=8, n_clamps=2,
    )
    # Welded cradle w/ structural gussets + resting drum at front-left
    b.box((-0.96, -0.58, 0.08), (0.58, 0.42, 0.16), "mkvm_weathered_cast_iron", bucket="mech")
    for gx_c in (-1.20, -0.72):
        t3.add_gusset_bracket_rib(a, center=(gx_c, -0.58, 0.04), length=0.16, height=0.14, thick=0.016, flange_w=0.042, lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5))
    _alloy_drum((-1.02, -0.58, 0.40), (0.0, math.pi * 0.5, 0.28), "mkvm_marine_steel_teal", "mkvm_titanium_silver", with_valve=False)
    # Compact utility flow-meter junction box tucked on right pallet flank (within bounds)
    t3.add_cable_gland_junction_box(a, center=(0.42, 0.18, 0.42), width=0.22, height=0.20, depth=0.075, glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi * 0.5))

    # Sleek Sci-Fi Industrial Hand-Truck Cargo Dolly leaning naturally against the right crate stack (X=+0.48, Y=-0.56)!
    b.push_xform(Matrix.Translation(Vector((0.46, -0.54, 0.0))) @ Matrix.Rotation(math.radians(-22.0), 4, "Z"))
    tilt = math.radians(-14.0)
    b.push_xform(Matrix.Translation(Vector((0.0, 0.0, 0.14))) @ Matrix.Rotation(tilt, 4, "X"))
    for lx in (-0.22, 0.22):
        b.tube((lx, 0.0, 0.0), (lx, 0.0, 1.24), 0.018, "mkvm_titanium_silver", segs=10)
        b.tube((lx, 0.0, 1.24), (lx, 0.16, 1.34), 0.018, "mk_upholstery", segs=10)
    for rz in (0.28, 0.56, 0.84, 1.12):
        b.box((0.0, 0.0, rz), (0.44, 0.028, 0.042), "mkvm_anodized_slate", bucket="mech")
    b.chamfer_box((0.0, -0.18, 0.02), (0.48, 0.34, 0.024), cut=0.03, mat="mkvm_weathered_cast_iron", bucket="plate")
    b.pop_xform()
    b.cylinder((0.0, 0.10, 0.13), 0.016, 0.58, "mkvm_weathered_cast_iron", segs=10, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    for wx in (-0.26, 0.26):
        b.cylinder((wx, 0.10, 0.13), 0.125, 0.055, "mk_upholstery", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((wx, 0.10, 0.13), 0.068, 0.064, "mkvm_marine_safety_amber", segs=14, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.pop_xform()


def build_mkvm_holo_alley_directory_wall_3m(b: VertMaritimeMicroBuilder) -> None:
    """17. Tier-3 AAA 3m wall-mounted brushed-steel holographic alley directory board (100% opaque Nanite, ZERO glass)
    w/ hooded map MFD, keypad terminal, coping rain hood, anchor flanges, gussets, cooling heatsink & junction box."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    # Wall-hugging twin brushed-steel mounting stanchions & anchor flanges (Z=0.0..2.22m, rear Y=+0.30)
    for sx in (-1.04, 1.04):
        b.chamfer_box((sx, 0.22, 0.06), (0.24, 0.22, 0.12), cut=0.03, mat="mkvm_weathered_cast_iron", bucket="heavy")
        t3.add_machined_anchor_flange(a, center=(sx, 0.22, 0.12), outer_r=0.11, inner_r=0.055, height=0.045, bolt_count=6, gusset_count=3)
        b.chamfer_box((sx, 0.22, 1.12), (0.14, 0.16, 2.16), cut=0.025, mat="mkvm_anodized_slate", bucket="plate")
        for bz in (0.36, 1.12, 1.88):
            b.box((sx, 0.30, bz), (0.22, 0.06, 0.12), "mkvm_weathered_cast_iron", bucket="mech")
            b.hex_bolt((sx, 0.26, bz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.015, mat="mkvm_brushed_brass")

    # Main heavy weathered brushed-steel & anodized-slate directory chassis (2.36w x 0.22d x 1.62h, Z=0.58..2.20m)
    b.chamfer_box((0.0, 0.12, 1.38), (2.36, 0.22, 1.62), cut=0.05, mat="mkvm_anodized_slate", bucket="plate")
    b.chamfer_box((0.0, 0.02, 1.38), (2.22, 0.08, 1.48), cut=0.04, mat="mkvm_titanium_silver", bucket="plate")
    b.box((0.0, 0.01, 1.36), (2.06, 0.05, 1.32), "mkvm_anodized_slate", bucket="mech")

    # Multi-panel solid-backed backlit Alley Map (hooded Tier-3 MFD) & Local Vendor Directory Grid!
    b.atlas_quad((0.0, -0.022, 1.86), 1.98, 0.28, atlas="urban", region="grand_bazaar", facing="-Y")
    t3.add_recessed_mfd_bezel_screen(a, center=(-0.46, -0.024, 1.22), width=1.04, height=0.90, depth=0.042, tile="nav_starchart", hood_depth=0.032)
    b.box((0.12, -0.018, 1.22), (0.045, 0.05, 0.94), "mkvm_brushed_brass", bucket="fine")
    vendor_regs = ("noodle_ramen", "blackmarket_salvage", "harbor_guild", "optics_cybernetics")
    for vi, vreg in enumerate(vendor_regs):
        vz = 1.56 - vi * 0.23
        b.atlas_quad((0.58, -0.022, vz), 0.84, 0.19, atlas="urban", region=vreg, facing="-Y")
    # 100% OPAQUE perimeter brushed-titanium & brass security bezel rails (REPLACES mkvm_panoramic_glass!)
    for gz in (0.72, 2.00):
        b.chamfer_box((0.0, -0.040, gz), (2.06, 0.028, 0.042), cut=0.008, mat="mkvm_titanium_silver", bucket="mech")
    for gx in (-1.01, 1.01):
        b.chamfer_box((gx, -0.040, 1.36), (0.042, 0.028, 1.30), cut=0.008, mat="mkvm_titanium_silver", bucket="mech")
        t3.add_rivet_seam_strip(a, p0=(gx * 1.09, -0.025, 0.72), p1=(gx * 1.09, -0.025, 2.00), width=0.032, thick=0.007, pitch=0.18, up=(0.0, -1.0, 0.0))

    # Cantilevered sloped 100% OPAQUE anodized-steel & titanium RAIN HOOD + coping drip trim (REPLACES mkvm_smoked_glass!)
    hood_yz = [(0.24, 2.24), (-0.42, 2.12), (-0.44, 2.18), (0.24, 2.34)]
    b.extrude_poly(hood_yz, 2.44, axis="X", center=(0.0, 0.0, 0.0), mat="mkvm_anodized_slate", bucket="plate")
    b.chamfer_box((0.0, -0.24, 2.16), (2.28, 0.30, 0.028), cut=0.008, mat="mkvm_titanium_silver", bucket="mech", rot=(math.radians(10.0), 0.0, 0.0))
    t3.add_architectural_coping_drip_trim(a, center=(0.0, 0.08, 2.28), length=2.36, width=0.34, height=0.06, joints=2)
    for lx in (-0.56, 0.56):
        b.box((lx, -0.22, 2.12), (0.72, 0.055, 0.024), "mkvm_emissive_warm_led", bucket="raw")
        t3.add_gusset_bracket_rib(a, center=(lx * 1.72, -0.06, 2.00), length=0.22, height=0.18, thick=0.018, flange_w=0.048, lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5))

    # Bottom sloped brushed-steel tactile map-control shelf w/ keypad, under-board junction box, heatsink & conduits!
    b.chamfer_box((0.0, -0.14, 0.62), (2.18, 0.28, 0.09), cut=0.03, mat="mkvm_marine_steel_teal", bucket="plate")
    b.box((-0.46, -0.18, 0.668), (0.36, 0.14, 0.018), "mkvm_emissive_cyan_nav", bucket="raw")
    t3.add_keypad_access_terminal(a, center=(0.46, -0.18, 0.668), width=0.16, height=0.18, depth=0.026, rot=(-math.pi * 0.5, 0.0, 0.0))
    t3.add_cable_gland_junction_box(a, center=(0.0, 0.14, 0.38), width=0.32, height=0.22, depth=0.085, glands_bottom=4, glands_side=1)
    t3.add_cooling_fin_heatsink_block(a, center=(0.0, 0.24, 1.38), width=0.68, depth=0.065, height=0.44, fin_count=12, rot=(0.0, 0.0, math.pi))
    for cx in (-0.64, -0.52, 0.58):
        b.tube((cx, 0.18, 0.02), (cx, 0.18, 0.60), 0.024, "mkvm_weathered_cast_iron", segs=10)


def build_mkvm_exterior_rain_downspout_pipe_6m(b: VertMaritimeMicroBuilder) -> None:
    """18. Tier-3 AAA 6m architectural vertical rainwater drainage pipe stack (100% opaque Nanite)
    w/ grated splash basin trench, flanged cleanout elbow, rotary valve, recessed wall-anchor plates & junction box."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    # Grounded chamfered concrete & basalt rainwater SPLASH BASIN (1.36w x 0.86d x 0.24h, Z=0.0..0.24m)!
    b.chamfer_box((0.0, 0.0, 0.10), (1.36, 0.86, 0.20), cut=0.08, mat="mkvm_arch_concrete", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.215), (1.30, 0.80, 0.045), cut=0.06, mat="mkvm_basalt_plinth", bucket="plate")
    b.box((0.0, -0.04, 0.15), (1.06, 0.58, 0.08), "mkvm_basalt_plinth", bucket="raw")
    t3.add_grated_trench_frame(a, center=(0.0, -0.04, 0.222), length=1.06, width=0.58, depth=0.042, bar_pitch=0.075)
    t3.add_cable_gland_junction_box(a, center=(0.48, -0.34, 0.26), width=0.20, height=0.14, depth=0.065, glands_bottom=2, glands_side=1)

    # Primary heavy cast-alloy vertical rainwater downspout pipe (r=0.132m, Y=+0.18, Z=0.48..5.16m) + swan-neck S-bend!
    b.cylinder((0.0, 0.18, 2.82), 0.132, 4.68, "mkvm_titanium_silver", segs=22, bucket="smooth")
    b.bezier_hose(
        (0.0, 0.18, 5.12), (0.0, 0.18, 5.36), (0.0, 0.02, 5.34), (0.0, 0.02, 5.56),
        radius=0.132, segs=12, ring_segs=18, mat="mkvm_titanium_silver", clamp_mat="mkvm_anodized_slate", n_clamps=1, add_fittings=False,
    )
    b.bezier_hose(
        (0.0, 0.18, 0.56), (0.0, 0.18, 0.36), (0.0, -0.04, 0.34), (0.0, -0.18, 0.29),
        radius=0.134, segs=10, ring_segs=18, mat="mkvm_weathered_cast_iron", clamp_mat="mkvm_brushed_brass", n_clamps=0, add_fittings=False,
    )
    b.ring((0.0, -0.19, 0.29), 0.155, 0.125, 0.055, "mkvm_brushed_brass", segs=18, bucket="fine", rot=(math.radians(78.0), 0.0, 0.0))

    # Secondary parallel greywater copper pipe + flanged cleanout elbow manifold & shutoff handwheel valve!
    b.cylinder((0.30, 0.22, 2.92), 0.058, 5.36, "mkvm_copper_coolant", segs=14, bucket="smooth")
    t3.add_flanged_pipe_elbow_manifold(a, center=(0.30, 0.16, 1.56), pipe_r=0.056, bend_r=0.11, angle_deg=90.0, bolt_count=6)
    t3.add_rotary_handwheel_valve(a, center=(0.30, 0.02, 1.56), radius=0.095, spokes=5, stem_h=0.08, rot=(math.pi * 0.5, 0.0, 0.0))
    b.tube((0.0, 0.18, 1.08), (-0.24, 0.04, 1.34), 0.095, "mkvm_anodized_slate", segs=16)
    b.cylinder((-0.25, 0.03, 1.35), 0.108, 0.052, "mkvm_brushed_brass", segs=8, bucket="fine", rot=(math.radians(32.0), math.radians(-38.0), 0.0))
    t3.add_braided_hose_loom(
        a, p0=(0.48, -0.32, 0.34), p1=(0.56, 0.02, 0.68), p2=(0.48, 0.18, 1.12), p3=(0.32, 0.22, 1.44),
        radius=0.014, strands=2, segs=14, ring_segs=8, n_clamps=2,
    )

    # 5 Heavy architectural bolted wall-clamp bracket collars + Tier-3 recessed hex-bolt wall anchor plates!
    for cz in (0.90, 1.95, 3.00, 4.05, 5.05):
        b.ring((0.0, 0.18, cz), 0.175, 0.128, 0.13, "mkvm_anodized_slate", segs=20, bucket="mech")
        b.ring((0.0, 0.18, cz + 0.07), 0.162, 0.130, 0.030, "mkvm_brushed_brass", segs=20, bucket="fine")
        b.ring((0.30, 0.22, cz), 0.082, 0.056, 0.085, "mkvm_anodized_slate", segs=14, bucket="fine")
        b.box((0.14, 0.34, cz), (0.76, 0.12, 0.105), "mkvm_titanium_silver", bucket="mech")
        t3.add_recessed_hex_bolt_plate(a, center=(0.14, 0.41, cz), width=0.84, height=0.18, thick=0.018, cols=4, rows=2, rot=(math.pi * 0.5, 0.0, 0.0))

    # Sculpted chamfered octagonal ROOF-GUTTER COLLECTOR HOPPER BOX crowning Z=5.46..6.01m + coping trim & gussets!
    b.tapered_prism(
        [(-0.24, -0.20), (0.24, -0.20), (0.28, 0.20), (-0.28, 0.20)],
        [(-0.44, -0.30), (0.44, -0.30), (0.46, 0.30), (-0.46, 0.30)],
        5.46, 5.96, mat="mkvm_titanium_silver", bucket="plate", center=(0.0, 0.04, 0.0),
    )
    b.chamfer_box((0.0, 0.04, 5.98), (0.96, 0.66, 0.065), cut=0.05, mat="mkvm_anodized_slate", bucket="mech")
    for sx_g in (-0.34, 0.34):
        t3.add_gusset_bracket_rib(a, center=(sx_g, 0.28, 5.34), length=0.22, height=0.22, thick=0.018, flange_w=0.048, lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5))
    for li in range(7):
        lx = -0.30 + li * 0.10
        b.box((lx, 0.04, 5.99), (0.016, 0.46, 0.022), "mkvm_brushed_brass", bucket="fine")
    b.cylinder((0.0, -0.24, 5.76), 0.044, 0.16, "mkvm_brushed_brass", segs=14, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))


# ===========================================================================
# CATEGORY 3 — MARITIME & HARBOR WATERFRONT KIT (Parts 19 - 24)
# ===========================================================================

def build_mkvm_quay_mooring_bollard_ropes_2m(b: VertMaritimeMicroBuilder) -> None:
    """19. Tier-3 AAA 2m weathered cast-steel harbor mooring cleat bollard (100% opaque Nanite)
    w/ coiled braided hawsers, heavy machined anchor flange, tie-down D-rings, quay drain trench & fender splice plates."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    # Grounded wet-basalt & concrete quay edge coping plinth (1.94 x 1.48 x 0.16m) w/ weathered timber fender edge
    b.chamfer_box((0.0, 0.0, 0.08), (1.94, 1.48, 0.16), cut=0.12, mat="mkvm_arch_concrete", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.175), (1.84, 1.38, 0.045), cut=0.10, mat="mkvm_basalt_plinth", bucket="plate")
    t3.add_grated_trench_frame(a, center=(0.0, 0.56, 0.195), length=1.42, width=0.20, depth=0.036, bar_pitch=0.060)
    for tx_d in (-0.72, 0.72):
        t3.add_tie_down_d_ring_recess(a, center=(tx_d, -0.46, 0.195), size=0.18, depth=0.025, ring_r=0.055)
    # Heavy bolted harbor dock-timber rub-bumper beam along waterfront edge (Y=-0.74) + splice plates & amber LED
    b.chamfer_box((0.0, -0.74, 0.11), (1.76, 0.16, 0.18), cut=0.03, mat="mkvm_weathered_dock_timber", bucket="heavy")
    b.box((0.0, -0.825, 0.11), (0.64, 0.018, 0.026), "mkvm_emissive_amber_beacon", bucket="raw")
    for fx in (-0.68, 0.68):
        t3.add_recessed_hex_bolt_plate(a, center=(fx, -0.822, 0.11), width=0.28, height=0.14, thick=0.014, cols=2, rows=2, rot=(math.pi * 0.5, 0.0, 0.0))

    # HERO HEAVY CAST-STEEL T-HEAD / STAGHORN HARBOR MOORING BOLLARD at X=-0.34, Y=+0.06 (Z=0.19..1.15m)!
    bx, by = -0.34, 0.06
    b.chamfer_box((bx, by, 0.24), (0.78, 0.72, 0.11), cut=0.12, mat="mkvm_weathered_cast_iron", bucket="heavy")
    t3.add_machined_anchor_flange(a, center=(bx, by, 0.28), outer_r=0.34, inner_r=0.23, height=0.065, bolt_count=8, gusset_count=4)
    bollard_prof = [
        (0.245, 0.00), (0.215, 0.10), (0.182, 0.24), (0.178, 0.54),
        (0.235, 0.68), (0.285, 0.78), (0.265, 0.85), (0.155, 0.89), (0.04, 0.90),
    ]
    b.lathe(bollard_prof, center=(bx, by, 0.25), segs=24, mat="mkvm_weathered_cast_iron", bucket="smooth", closed=False)
    b.ring((bx, by, 0.98), 0.288, 0.252, 0.065, "mkvm_marine_safety_amber", segs=24, bucket="mech")
    b.cylinder((bx, by, 0.86), 0.088, 0.72, "mkvm_weathered_cast_iron", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    for sx in (-0.36, 0.36):
        b.sphere((bx + sx, by, 0.86), 0.092, "mkvm_weathered_cast_iron", u_segs=14, v_segs=10)

    # Secondary cast-iron twin-horn deck cleat + waterfront tide-sensor junction box!
    b.chamfer_box((0.58, -0.42, 0.22), (0.34, 0.18, 0.05), cut=0.03, mat="mkvm_anodized_slate", bucket="mech")
    for ox in (-0.09, 0.09):
        b.cylinder((0.58 + ox, -0.42, 0.28), 0.032, 0.12, "mkvm_weathered_cast_iron", segs=12, bucket="mech")
    b.tube((0.36, -0.42, 0.34), (0.80, -0.42, 0.34), 0.030, "mkvm_weathered_cast_iron", segs=12)
    t3.add_cable_gland_junction_box(a, center=(-0.78, 0.42, 0.30), width=0.22, height=0.16, depth=0.075, glands_bottom=2, glands_side=1)

    # THICK 3D BRAIDED DOCKING HAWSER ROPES!
    b.helical_coil(
        (bx, by, 0.0), r_start=0.222, r_end=0.214, z_start=0.36, z_end=0.69,
        turns=3.6, tube_r=0.042, segs_per_turn=22, ring_segs=10, mat="mkvm_braided_rope",
    )
    b.bezier_hose(
        (bx + 0.18, by - 0.12, 0.42), (bx + 0.36, by - 0.24, 0.24),
        (0.18, -0.10, 0.24), (0.42, 0.18, 0.245),
        radius=0.040, segs=16, ring_segs=10, mat="mkvm_braided_rope", clamp_mat="mkvm_brushed_brass", n_clamps=1, add_fittings=False,
    )
    b.helical_coil(
        (0.42, 0.18, 0.24), r_start=0.12, r_end=0.40, z_start=0.0, z_end=0.015,
        turns=3.8, tube_r=0.038, segs_per_turn=22, ring_segs=10, mat="mkvm_braided_rope",
    )
    b.helical_coil(
        (0.42, 0.18, 0.31), r_start=0.16, r_end=0.34, z_start=0.0, z_end=0.012,
        turns=2.4, tube_r=0.036, segs_per_turn=20, ring_segs=10, mat="mkvm_braided_rope",
    )
    b.cylinder((0.76, 0.18, 0.255), 0.045, 0.075, "mkvm_brushed_brass", segs=12, bucket="fine", rot=(0.0, math.pi * 0.5, 0.35))


def build_mkvm_dock_shore_power_pedestal_2m(b: VertMaritimeMicroBuilder) -> None:
    """20. Tier-3 AAA Waterproof 2m stainless-and-amber maritime dockside shore-power, water & telemetry hookup column
    (100% opaque Nanite, ZERO glass) w/ hooded MFD, breaker bank, flanged water manifold, cable reel & braided loom."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    # Bolted wet-basalt harbor plinth + machined marine anchor flanges & gusset ribs (Z=0.0..0.22m)
    b.chamfer_box((0.0, 0.0, 0.08), (1.28, 0.98, 0.16), cut=0.14, mat="mkvm_basalt_plinth", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.19), (0.86, 0.68, 0.06), cut=0.08, mat="mkvm_anodized_slate", bucket="mech")
    for sx in (-0.42, 0.42):
        for sy in (-0.30, 0.30):
            t3.add_machined_anchor_flange(a, center=(sx, sy, 0.16), outer_r=0.11, inner_r=0.05, height=0.05, bolt_count=6, gusset_count=4)
    for gi in range(4):
        ga = gi * math.pi * 0.5 + math.pi * 0.25
        t3.add_gusset_bracket_rib(a, center=(math.cos(ga) * 0.28, math.sin(ga) * 0.24, 0.22), length=0.16, height=0.22, thick=0.018, flange_w=0.048, lightening_holes=1, rot=(0.0, 0.0, ga))

    # Main brushed-stainless/titanium waterproof column chassis (Z=0.22..1.58m) w/ heavy amber side bumper guards!
    b.chamfer_box((0.0, 0.0, 0.88), (0.58, 0.48, 1.32), cut=0.07, mat="mkvm_titanium_silver", bucket="plate")
    for sx in (-0.32, 0.32):
        side = -1.0 if sx < 0 else 1.0
        b.chamfer_box((sx, 0.0, 0.86), (0.09, 0.52, 1.24), cut=0.03, mat="mkvm_marine_safety_amber", bucket="plate")
        b.tube((sx * 1.18, -0.24, 0.28), (sx * 1.18, -0.24, 1.44), 0.020, "mk_chrome", segs=10)
        t3.add_rivet_seam_strip(a, p0=(sx + side * 0.046, 0.12, 0.34), p1=(sx + side * 0.046, 0.12, 1.40), width=0.034, thick=0.007, pitch=0.14, up=(side, 0.0, 0.0))
    b.box((0.0, 0.0, 0.34), (0.62, 0.50, 0.14), "mkvm_marine_steel_teal", bucket="mech")

    # Front (-Y) recessed weatherproof electrical & telemetry service alcove (100% OPAQUE — REPLACES mkvm_panoramic_glass!)
    b.chamfer_box((0.0, -0.23, 0.96), (0.48, 0.08, 0.86), cut=0.03, mat="mkvm_anodized_slate", bucket="mech")
    t3.add_recessed_mfd_bezel_screen(a, center=(0.0, -0.272, 1.22), width=0.40, height=0.30, depth=0.048, tile="power_grid", hood_depth=0.040)
    t3.add_industrial_toggle_breaker_panel(a, center=(-0.10, -0.272, 0.94), width=0.20, height=0.18, depth=0.032, cols=3, rows=2)
    t3.add_keypad_access_terminal(a, center=(0.13, -0.272, 0.94), width=0.14, height=0.20, depth=0.032)
    # Twin heavy waterproof 3-phase twist-lock shore-power socket housings w/ green active LEDs!
    for sx in (-0.12, 0.12):
        b.cylinder((sx, -0.275, 0.68), 0.064, 0.08, "mkvm_marine_safety_amber", segs=16, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
        b.cylinder((sx, -0.315, 0.68), 0.046, 0.025, "mkvm_anodized_slate", segs=14, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        b.cylinder((sx, -0.275, 0.78), 0.014, 0.018, "mkvm_emissive_status_green", segs=10, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    # Rear (+Y) armored maintenance hatch w/ louver vent, heatsink, junction box, hinge knuckles & latch!
    t3.add_angled_louver_vent_grille(a, center=(0.0, 0.245, 1.26), width=0.42, height=0.32, depth=0.042, blade_count=7, angle_deg=26.0, rot=(0.0, 0.0, math.pi))
    t3.add_cooling_fin_heatsink_block(a, center=(0.0, 0.250, 0.90), width=0.38, depth=0.075, height=0.28, fin_count=10, rot=(0.0, 0.0, math.pi))
    t3.add_cable_gland_junction_box(a, center=(0.0, 0.255, 0.54), width=0.30, height=0.22, depth=0.085, glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi))
    t3.add_hinge_knuckle_pin(a, center=(-0.24, 0.245, 0.88), length=0.38, leaf_w=0.05, leaf_t=0.010, knuckle_r=0.014, knuckles=5, rot=(0.0, 0.0, math.pi))
    t3.add_compression_latch_handle(a, center=(0.20, 0.248, 0.88), width=0.09, height=0.14, depth=0.026, rot=(0.0, 0.0, math.pi))

    # Left (-X) fresh-water potable hose flanged pipe manifold + pressure gauge + Tier-3 shutoff handwheel valve
    b.pressure_gauge((-0.38, -0.06, 1.06), rot=(0.0, -math.pi * 0.5, 0.0), radius=0.052, glow_mat="mkvm_emissive_status_green")
    t3.add_flanged_pipe_elbow_manifold(a, center=(-0.38, 0.08, 0.72), pipe_r=0.036, bend_r=0.10, angle_deg=90.0, bolt_count=6, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_rotary_handwheel_valve(a, center=(-0.48, 0.08, 0.82), radius=0.092, spokes=5, stem_h=0.11)

    # Crown sloped waterproof rain cap w/ 100% OPAQUE slatted armored courtesy lantern cage (REPLACES mkvm_panoramic_glass!)
    b.chamfer_box((0.0, 0.0, 1.56), (0.68, 0.58, 0.07), cut=0.07, mat="mkvm_anodized_slate", bucket="plate")
    b.chamfer_box((0.0, 0.0, 1.65), (0.50, 0.40, 0.12), cut=0.06, mat="mkvm_emissive_warm_led", bucket="raw")
    # 10 opaque vertical brushed-titanium & brass Fresnel louver guard fins around warm emitter collar (ZERO glass!)
    for fi in range(10):
        fa = 2.0 * math.pi * fi / 10
        b.box((math.cos(fa) * 0.265, math.sin(fa) * 0.215, 1.65), (0.022, 0.038, 0.135), "mkvm_titanium_silver", bucket="fine", rot=(0.0, 0.0, fa))
    b.chamfer_box((0.0, 0.0, 1.65), (0.56, 0.46, 0.022), cut=0.06, mat="mkvm_brushed_brass", bucket="mech")
    b.chamfer_box((0.0, -0.02, 1.75), (0.72, 0.64, 0.08), cut=0.08, mat="mkvm_marine_safety_amber", bucket="plate", rot=(math.radians(6.0), 0.0, 0.0))

    # Side-mounted stainless rotating SHORE-POWER CABLE REEL DRUM on +X side (X=+0.48, Z=0.88m) + braided umbilical!
    b.box((0.38, 0.0, 0.88), (0.14, 0.12, 0.34), "mkvm_anodized_slate", bucket="mech")
    for rx in (0.43, 0.62):
        b.ring((rx, 0.0, 0.88), 0.27, 0.06, 0.024, "mkvm_titanium_silver", segs=22, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((0.525, 0.0, 0.88), 0.11, 0.19, "mkvm_anodized_slate", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    b.helical_coil(
        (0.455, 0.0, 0.88), r_start=0.145, r_end=0.225, z_start=0.0, z_end=0.14,
        turns=4.8, tube_r=0.022, segs_per_turn=20, ring_segs=8, mat="mk_upholstery", rot=(0.0, math.pi * 0.5, 0.0),
    )
    t3.add_braided_hose_loom(
        a, p0=(0.56, -0.18, 0.72), p1=(0.56, -0.32, 0.46), p2=(0.36, -0.34, 0.44), p3=(0.24, -0.30, 0.58),
        radius=0.018, strands=2, segs=16, ring_segs=10, n_clamps=2,
    )
    b.cylinder((0.24, -0.31, 0.60), 0.042, 0.14, "mkvm_marine_safety_amber", segs=14, bucket="mech")


def build_mkvm_harbor_hydro_market_stall_4m(b: VertMaritimeMicroBuilder) -> None:
    """21. Tier-3 AAA 4m weathered timber-and-steel waterfront market stall (100% opaque Nanite)
    w/ awning tension struts, anchor flanges, hooded market scale MFD, chiller manifold, hinges & latches."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    # Grounded weathered dock-timber deck skid & dark steel perimeter runner (4.00w x 2.50d x 0.12h)
    b.chamfer_box((0.0, 0.0, 0.05), (3.98, 2.50, 0.10), cut=0.08, mat="mkvm_anodized_slate", bucket="heavy")
    for pi in range(9):
        py = -1.10 + pi * 0.275
        b.box((0.0, py, 0.112), (3.88, 0.24, 0.032), "mkvm_weathered_dock_timber", bucket="plate")

    # 4 Bolted marine-teal structural corner stanchions + machined anchor flanges & awning tension struts!
    for sx in (-1.86, 1.86):
        for sy, h_top in ((-1.08, 2.48), (1.06, 2.86)):
            b.chamfer_box((sx, sy, 0.15), (0.18, 0.18, 0.06), cut=0.03, mat="mkvm_anodized_slate", bucket="mech")
            t3.add_machined_anchor_flange(a, center=(sx, sy, 0.125), outer_r=0.11, inner_r=0.055, height=0.042, bolt_count=6, gusset_count=3)
            b.chamfer_box((sx, sy, 0.15 + h_top * 0.5), (0.10, 0.10, h_top), cut=0.02, mat="mkvm_marine_steel_teal", bucket="plate")
        t3.add_awning_tension_strut_and_grommet(a, p_wall=(sx, 1.04, 2.52), p_edge=(sx, -1.36, 2.40), strut_r=0.016, wire_r=0.006)
        t3.add_gusset_bracket_rib(a, center=(sx, -1.00, 2.18), length=0.22, height=0.20, thick=0.018, flange_w=0.048, lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5))
    for sx in (-1.86, -0.62, 0.62, 1.86):
        b.beam((sx, 1.18, 2.94), (sx, -1.38, 2.38), 0.07, 0.09, "mkvm_anodized_slate", bucket="mech")
    for si in range(9):
        b.box((0.0, 1.06, 0.34 + si * 0.21), (3.62, 0.045, 0.17), "mkvm_weathered_dock_timber", bucket="plate")

    # Pitched waterproof woven maritime CANVAS AWNING roof (Y=-1.46..+1.24, Z=2.36..3.04m) w/ scalloped front valance!
    awning_yz = [(-1.46, 2.38), (1.24, 2.98), (1.24, 3.04), (-1.46, 2.44)]
    b.extrude_poly(awning_yz, 4.16, axis="X", center=(0.0, 0.0, 0.0), mat="mkvm_awning_canvas", bucket="plate")
    b.box((0.0, -1.44, 2.26), (4.14, 0.032, 0.24), "mkvm_awning_canvas", bucket="mech")
    b.tube((-2.04, -1.42, 2.38), (2.04, -1.42, 2.38), 0.018, "mkvm_brushed_brass", segs=10)

    # Solid-backed backlit HARBOR GUILD illuminated marquee crowning front eaves (Z=2.52..2.94)!
    b.chamfer_box((0.0, -1.24, 2.74), (3.08, 0.14, 0.44), cut=0.03, mat="mkvm_anodized_slate", bucket="plate")
    b.atlas_quad((0.0, -1.318, 2.74), 2.92, 0.36, atlas="urban", region="harbor_guild", facing="-Y")
    for lx in (-1.24, 0.0, 1.24):
        b.tube((lx, -0.78, 2.54), (lx, -0.78, 2.24), 0.008, "mkvm_anodized_slate", segs=6)
        b.cylinder((lx, -0.78, 2.22), 0.11, 0.05, "mkvm_marine_steel_teal", segs=16, bucket="mech", r_top=0.04)
        b.sphere((lx, -0.78, 2.16), 0.056, "mkvm_lantern_amber_glow", u_segs=14, v_segs=10)

    # MAIN MARKET COUNTER & TILTED REFRIGERATED SHAVED-ICE DISPLAY TRAY w/ Tier-3 chiller louvers, hinges & valve!
    b.chamfer_box((0.0, -0.46, 0.54), (3.58, 0.94, 0.82), cut=0.04, mat="mkvm_weathered_dock_timber", bucket="heavy")
    b.box((0.0, -0.94, 0.54), (3.44, 0.04, 0.72), "mkvm_marine_steel_teal", bucket="plate")
    for vx in (-1.56, -0.52, 0.52, 1.56):
        b.box((vx, -0.96, 0.54), (0.06, 0.05, 0.78), "mkvm_teak_deck_wood", bucket="mech")
    t3.add_angled_louver_vent_grille(a, center=(-1.04, -0.955, 0.48), width=0.78, height=0.44, depth=0.038, blade_count=6, angle_deg=24.0)
    t3.add_hinge_knuckle_pin(a, center=(0.56, -0.958, 0.54), length=0.46, leaf_w=0.045, leaf_t=0.010, knuckle_r=0.012, knuckles=5)
    t3.add_compression_latch_handle(a, center=(1.44, -0.958, 0.54), width=0.09, height=0.14, depth=0.024)
    t3.add_flanged_pipe_elbow_manifold(a, center=(-1.80, -0.42, 0.54), pipe_r=0.032, bend_r=0.085, angle_deg=90.0, bolt_count=6, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_rotary_handwheel_valve(a, center=(-1.82, -0.58, 0.54), radius=0.085, spokes=5, stem_h=0.08, rot=(0.0, -math.pi * 0.5, 0.0))
    t3.add_cable_gland_junction_box(a, center=(1.80, -0.46, 0.56), width=0.24, height=0.18, depth=0.075, glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi * 0.5))

    b.chamfer_box((0.0, -0.46, 0.965), (3.68, 1.04, 0.06), cut=0.03, mat="mkvm_titanium_silver", bucket="plate")
    b.push_xform(Matrix.Translation(Vector((-0.46, -0.50, 1.08))) @ Matrix.Rotation(math.radians(11.0), 4, "X"))
    b.chamfer_box((0.0, 0.0, 0.0), (2.36, 0.82, 0.14), cut=0.03, mat="mkvm_titanium_silver", bucket="plate")
    b.box((0.0, 0.0, 0.045), (2.22, 0.70, 0.09), "mkvm_ice_bed_crystal", bucket="smooth")
    for dx in (-0.72, 0.0, 0.72):
        b.box((dx, 0.0, 0.085), (0.025, 0.70, 0.07), "mkvm_anodized_slate", bucket="fine")
    for fi in range(5):
        fx = -1.00 + fi * 0.11
        b.sphere((fx, -0.06 + (fi % 2) * 0.12, 0.105), (0.036, 0.145, 0.028), "mkvm_titanium_silver", u_segs=12, v_segs=8)
    for hi in range(3):
        b.cascading_greenery_cluster(
            (-0.48 + hi * 0.24, 0.0, 0.08), radius=0.12, height=0.18, cascade_dir=(0.0, -1.0),
            n_upright=9, n_drape=0, leaf_mat="mkvm_foliage_cascading", blossom_mat=None, seed=hi * 1.9,
        )
    for bi in range(6):
        bx = 0.16 + (bi % 3) * 0.18
        by = -0.14 + (bi // 3) * 0.24
        b.sphere((bx, by, 0.12), (0.068, 0.062, 0.056), "mkvm_foliage_blossom", u_segs=10, v_segs=8)
    for ci in range(4):
        b.sphere((0.84 + (ci % 2) * 0.16, -0.12 + (ci // 2) * 0.22, 0.12), (0.060, 0.085, 0.046), "mkvm_polymer_crate_ochre", u_segs=10, v_segs=8)
    b.pop_xform()

    # Right counter prep zone (X=+1.28): Hooded Digital Market Scale & POS Terminal + crate stack!
    b.chamfer_box((1.28, -0.46, 1.04), (0.38, 0.34, 0.10), cut=0.03, mat="mkvm_anodized_slate", bucket="mech")
    b.tube((1.28, -0.34, 1.09), (1.28, -0.34, 1.56), 0.022, "mkvm_brushed_brass", segs=12)
    t3.add_recessed_mfd_bezel_screen(a, center=(1.28, -0.35, 1.62), width=0.28, height=0.18, depth=0.036, tile="cargo_manifest", hood_depth=0.024)
    b.tube((1.28, -0.34, 1.52), (1.28, -0.52, 1.52), 0.014, "mkvm_brushed_brass", segs=8)
    b.cylinder((1.28, -0.52, 1.24), 0.16, 0.032, "mkvm_titanium_silver", segs=18, bucket="mech", r_top=0.18)
    for si in range(3):
        ang = si * 2.0 * math.pi / 3.0
        b.tube((1.28, -0.52, 1.52), (1.28 + math.cos(ang) * 0.15, -0.52 + math.sin(ang) * 0.15, 1.25), 0.006, "mkvm_brushed_brass", segs=6)

    for cx, cy, cz, cmat in (
        (-1.42, 0.56, 0.13, "mkvm_polymer_crate_ochre"),
        (-1.42, 0.56, 0.45, "mkvm_weathered_dock_timber"),
        ( 1.32, 0.58, 0.13, "mkvm_polymer_crate_ochre"),
    ):
        b.chamfer_box((cx, cy, cz + 0.15), (0.68, 0.46, 0.30), cut=0.03, mat=cmat, bucket="plate")


def build_mkvm_coastal_hydrofoil_commuter_boat_12m(b: VertMaritimeMicroBuilder) -> None:
    """22. Tier-3 AAA 12m sci-fi coastal hydrofoil commuter craft (100% opaque Nanite, ZERO glass)
    w/ wave-piercing V-hull, swept hydrofoils, dark-slate armored cabin glazing, deck D-rings, louvers & Fresnel strobe."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    hull_stations = [
        (-5.78, 1.38, 1.62, 0.72, 0.96, 1.42),
        (-4.40, 1.58, 1.84, 0.62, 0.90, 1.46),
        (-2.40, 1.72, 1.92, 0.56, 0.86, 1.50),
        ( 0.00, 1.76, 1.94, 0.54, 0.86, 1.54),
        ( 2.20, 1.56, 1.78, 0.56, 0.90, 1.58),
        ( 3.80, 1.12, 1.36, 0.62, 0.98, 1.64),
        ( 5.00, 0.52, 0.74, 0.74, 1.12, 1.70),
        ( 5.82, 0.10, 0.18, 0.98, 1.32, 1.76),
        ( 6.02, 0.02, 0.03, 1.24, 1.48, 1.78),
    ]

    def _make_hull_ring(x, hc, hs, zk, zc, zs):
        return [
            (x,  0.00, zk),
            (x,  hc * 0.58, (zk + zc) * 0.48),
            (x,  hc,   zc),
            (x,  hs,   zs),
            (x,  hs * 0.86, zs + 0.03),
            (x,  0.00, zs + 0.05),
            (x, -hs * 0.86, zs + 0.03),
            (x, -hs,   zs),
            (x, -hc,   zc),
            (x, -hc * 0.58, (zk + zc) * 0.48),
        ]

    sections = [_make_hull_ring(*st) for st in hull_stations]
    b.loft_sections(sections, mat="mkvm_hull_composite_white", bucket="smooth", cap_start=True, cap_end=True)

    for side in (-1.0, 1.0):
        rub_pts = [Vector((x, side * (hs + 0.035), zs - 0.04)) for x, _, hs, _, _, zs in hull_stations[:-1]]
        b.sweep_polyline(rub_pts, radius=0.052, ring_segs=10, mat="mkvm_anodized_slate", bucket="smooth")
        stripe_pts = [Vector((x, side * (hc + 0.025), zc + 0.16)) for x, hc, _, _, zc, _ in hull_stations[:-1]]
        b.sweep_polyline(stripe_pts, radius=0.042, ring_segs=8, mat="mkvm_marine_steel_teal", bucket="smooth")
        # Engine-bay cooling louver vents & rivet seam strips along hull flanks
        rot_side = (0.0, 0.0, 0.0 if side < 0 else math.pi)
        t3.add_angled_louver_vent_grille(a, center=(-3.65, side * 1.78, 1.26), width=0.92, height=0.24, depth=0.042, blade_count=6, angle_deg=24.0, rot=rot_side)
        t3.add_recessed_hex_bolt_plate(a, center=(-2.10, side * 1.84, 1.26), width=0.48, height=0.24, thick=0.016, cols=3, rows=2, rot=(-side * math.pi * 0.5, 0.0, 0.0))

    # 2. SWEPT AERODYNAMIC TITANIUM HYDROFOIL WINGS, STRUTS & TWIN DUCTED STERN HYDRO-JET PODS (Z=0.0..0.88m)!
    b.chamfer_box((1.85, 0.0, 0.045), (0.48, 3.88, 0.075), cut=0.025, mat="mkvm_titanium_silver", bucket="plate")
    for sy in (-1.92, 1.92):
        b.chamfer_box((1.72, sy, 0.18), (0.36, 0.06, 0.28), cut=0.02, mat="mkvm_marine_safety_amber", bucket="mech")
    for sy in (-0.98, 0.98):
        b.beam((1.85, sy, 0.06), (1.85, sy * 1.15, 0.88), 0.34, 0.075, "mkvm_anodized_slate", bucket="plate")
    b.chamfer_box((-4.65, 0.0, 0.045), (0.38, 3.10, 0.068), cut=0.022, mat="mkvm_titanium_silver", bucket="plate")
    for sy in (-0.84, 0.84):
        b.beam((-4.65, sy, 0.06), (-4.65, sy, 0.84), 0.28, 0.072, "mkvm_anodized_slate", bucket="plate")
        b.cylinder((-4.72, sy, 0.26), 0.19, 0.78, "mkvm_anodized_slate", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((-5.10, sy, 0.26), 0.21, 0.15, 0.16, "mkvm_titanium_silver", segs=18, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((-5.12, sy, 0.26), 0.08, 0.14, "mkvm_emissive_cyan_nav", segs=14, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))

    # 3. OILED MARINE TEAK FOREDECK, AFT BOARDING SWIM PLATFORM, PULPIT RAILS & TIER-3 DECK HARDWARE!
    b.chamfer_box((-4.55, 0.0, 1.48), (2.78, 2.86, 0.06), cut=0.14, mat="mkvm_teak_deck_wood", bucket="plate")
    b.chamfer_box((-5.92, 0.0, 1.12), (0.56, 2.82, 0.10), cut=0.08, mat="mkvm_teak_deck_wood", bucket="plate")
    t3.add_grated_trench_frame(a, center=(-4.55, 0.0, 1.512), length=1.80, width=0.28, depth=0.036, bar_pitch=0.065)
    for dy_t in (-0.98, 0.98):
        t3.add_tie_down_d_ring_recess(a, center=(-5.10, dy_t, 1.512), size=0.18, depth=0.025, ring_r=0.055)
    b.tapered_prism(
        [(2.80, -1.16), (5.25, -0.28), (5.25, 0.28), (2.80, 1.16)],
        [(2.80, -1.16), (5.25, -0.28), (5.25, 0.28), (2.80, 1.16)],
        1.60, 1.72, mat="mkvm_teak_deck_wood", bucket="plate",
    )
    t3.add_recessed_hex_bolt_plate(a, center=(3.95, 0.0, 1.722), width=0.52, height=0.46, thick=0.014, cols=3, rows=2)
    for side in (-1.0, 1.0):
        rail_pts = [
            Vector((2.70, side * 1.46, 2.16)),
            Vector((4.05, side * 1.12, 2.24)),
            Vector((5.42, side * 0.34, 2.34)),
            Vector((5.82, side * 0.08, 2.34)),
        ]
        b.sweep_polyline(rail_pts, radius=0.020, ring_segs=10, mat="mk_chrome", bucket="smooth")
        for rx, ry, rz in ((2.75, side * 1.46, 1.62), (4.05, side * 1.12, 1.68), (5.40, side * 0.34, 1.74)):
            b.tube((rx, ry, rz), (rx, ry, rz + 0.56), 0.016, "mk_chrome", segs=8)
        b.tube((-5.56, side * 1.54, 1.46), (-5.56, side * 1.54, 2.18), 0.020, "mk_chrome", segs=10)
        b.tube((-5.56, side * 1.54, 2.18), (-3.32, side * 1.64, 2.18), 0.020, "mk_chrome", segs=10)
        for cx, cy, cz in ((4.85, side * 0.44, 1.76), (-5.20, side * 1.42, 1.52)):
            b.tube((cx - 0.14, cy, cz + 0.04), (cx + 0.14, cy, cz + 0.04), 0.018, "mk_chrome", segs=8)
            b.cylinder((cx, cy, cz + 0.02), 0.022, 0.05, "mk_chrome", segs=8, bucket="fine")
    b.chamfer_box((5.72, 0.0, 1.78), (0.56, 0.20, 0.08), cut=0.02, mat="mk_chrome", bucket="mech")
    b.ring((-3.46, 0.92, 2.02), 0.28, 0.16, 0.09, "mkvm_pennant_crimson", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    t3.add_keypad_access_terminal(a, center=(-3.42, -0.78, 2.04), width=0.14, height=0.20, depth=0.032, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_compression_latch_handle(a, center=(-3.42, -0.44, 2.04), width=0.10, height=0.16, depth=0.028, rot=(0.0, 0.0, -math.pi * 0.5))

    # 4. FORWARD-RAKED AERODYNAMIC 100% OPAQUE COMMUTER & HELM CABIN (REPLACES mkvm_panoramic_glass & mkvm_smoked_glass!)
    cabin_base_xy = [
        (-3.40, -1.48), (2.45, -1.36), (3.15, -0.78), (3.15, 0.78),
        (2.45, 1.36), (-3.40, 1.48),
    ]
    cabin_roof_xy = [
        (-3.26, -1.24), (1.72, -1.12), (2.28, -0.62), (2.28, 0.62),
        (1.72, 1.12), (-3.26, 1.24),
    ]
    b.tapered_prism(cabin_base_xy, cabin_base_xy, 1.50, 1.94, mat="mkvm_hull_composite_white", bucket="plate")
    b.tapered_prism(cabin_roof_xy, cabin_roof_xy, 2.78, 2.94, mat="mkvm_hull_composite_white", bucket="plate")
    # 100% OPAQUE anodized dark-slate marine glazing prism + recessed brushed-titanium mullions & warm interior slits!
    b.tapered_prism(cabin_base_xy, cabin_roof_xy, 1.94, 2.79, mat="mkvm_anodized_slate", bucket="mech")
    for mx in (-3.28, -1.85, -0.45, 0.95, 2.10):
        for side in (-1.0, 1.0):
            y_bot = side * (1.46 if mx < 1.8 else 1.24)
            y_top = side * (1.22 if mx < 1.8 else 1.04)
            b.beam((mx, y_bot, 1.92), (mx - 0.12, y_top, 2.82), 0.10, 0.12, "mkvm_titanium_silver", bucket="mech")
    for side in (-1.0, 1.0):
        b.box((-0.65, side * 1.32, 2.66), (4.60, 0.025, 0.042), "mkvm_emissive_warm_led", bucket="raw")
        b.box((-0.65, side * 1.38, 2.02), (4.60, 0.025, 0.032), "mk_chrome", bucket="fine")
    b.beam((3.10, 0.0, 1.92), (2.26, 0.0, 2.84), 0.10, 0.10, "mkvm_titanium_silver", bucket="mech")
    b.box((2.76, 0.0, 2.34), (0.14, 1.18, 0.065), "mkvm_emissive_cyan_nav", bucket="raw")
    # Rooftop 100% OPAQUE composite cooling heatsink & acoustic louver deck (REPLACES mkvm_smoked_glass!)
    b.chamfer_box((-0.60, 0.0, 2.97), (5.20, 1.88, 0.08), cut=0.14, mat="mkvm_anodized_slate", bucket="plate")
    t3.add_cooling_fin_heatsink_block(a, center=(-1.80, 0.0, 3.015), width=1.42, depth=0.055, height=0.88, fin_count=14, rot=(-math.pi * 0.5, 0.0, 0.0))
    t3.add_angled_louver_vent_grille(a, center=(-0.20, 0.0, 3.015), width=1.28, height=0.88, depth=0.042, blade_count=7, angle_deg=22.0, rot=(-math.pi * 0.5, 0.0, 0.0))

    # 5. SLEEK SWEPT MARINE RADAR MAST, NAVIGATION LIGHTS & FRESNEL STROBE BEACON!
    mast_xz = [(-0.20, 2.96), (0.28, 2.96), (-0.42, 3.52), (-0.74, 3.52)]
    b.extrude_poly(mast_xz, 0.22, axis="Y", center=(0.45, 0.0, 0.0), mat="mkvm_titanium_silver", bucket="plate")
    b.chamfer_box((-0.02, 0.0, 3.58), (0.24, 0.98, 0.12), cut=0.04, mat="mkvm_hull_composite_white", bucket="mech")
    t3.add_fresnel_strobe_beacon(a, center=(-0.08, 0.0, 3.63), radius=0.052, height=0.11, guard_posts=4, emitter_mat="emi_amber")
    b.cylinder(( 0.10, 0.0, 3.68), 0.040, 0.08, "mkvm_emissive_warm_led", segs=12, bucket="raw")
    b.box((1.98, -1.32, 2.80), (0.18, 0.08, 0.07), "mkvm_pennant_crimson", bucket="fine")
    b.box((1.98, +1.32, 2.80), (0.18, 0.08, 0.07), "mkvm_emissive_status_green", bucket="raw")
    for sy in (-0.36, 0.36):
        b.box((3.12, sy, 1.84), (0.06, 0.18, 0.07), "mkvm_emissive_warm_led", bucket="raw")


def build_mkvm_dockside_davit_cargo_hoist_4m(b: VertMaritimeMicroBuilder) -> None:
    """23. Tier-3 AAA 4m marine-painted steel waterfront davit cargo crane boom (100% opaque Nanite)
    w/ machined slew anchor flange, twin telescoping hydraulic luffing pistons, braided looms, hooded MFD & Fresnel strobe."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    # Heavy bolted wet-basalt quay crane anchor pad & rotating slew-ring bearing pedestal (Z=0.0..1.18m)
    b.chamfer_box((0.0, -0.20, 0.10), (1.56, 1.56, 0.20), cut=0.22, mat="mkvm_basalt_plinth", bucket="heavy")
    b.cylinder((0.0, -0.20, 0.26), 0.56, 0.12, "mkvm_weathered_cast_iron", segs=24, bucket="heavy")
    t3.add_machined_anchor_flange(a, center=(0.0, -0.20, 0.31), outer_r=0.54, inner_r=0.38, height=0.075, bolt_count=12, gusset_count=6)
    b.cylinder((0.0, -0.20, 0.72), 0.38, 0.80, "mkvm_marine_steel_teal", segs=24, bucket="smooth", r_top=0.35)
    b.ring((0.0, -0.20, 1.12), 0.44, 0.32, 0.12, "mkvm_weathered_cast_iron", segs=24, bucket="mech")
    b.ring((0.0, -0.20, 1.18), 0.40, 0.34, 0.04, "mkvm_marine_safety_amber", segs=24, bucket="fine")
    t3.add_cable_gland_junction_box(a, center=(0.38, -0.20, 0.62), width=0.28, height=0.22, depth=0.085, glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_flanged_pipe_elbow_manifold(a, center=(0.24, 0.16, 0.84), pipe_r=0.036, bend_r=0.10, angle_deg=90.0, bolt_count=6, rot=(0.0, 0.0, math.pi * 0.5))

    # Rotating Upper Turret Yoke & Curved Box-Girder DAVIT CRANE BOOM reaching out toward +X (X=0..+2.85m, Z=1.20..4.18m)!
    b.chamfer_box((0.0, -0.20, 1.48), (0.76, 0.78, 0.52), cut=0.08, mat="mkvm_anodized_slate", bucket="plate")
    boom_xz = [
        (-0.22, 1.44), (0.28, 1.44), (0.76, 3.24), (2.82, 3.92),
        (2.82, 4.18), (0.32, 3.74), (-0.28, 2.20),
    ]
    b.extrude_poly(boom_xz, 0.36, axis="Y", center=(0.0, -0.20, 0.0), mat="mkvm_marine_steel_teal", bucket="plate")
    for sy in (-0.40, 0.00):
        side_y = -1.0 if sy < -0.2 else 1.0
        b.beam((0.02, sy, 1.62), (0.56, sy, 3.46), 0.10, 0.05, "mkvm_anodized_slate", bucket="mech")
        b.beam((0.56, sy, 3.46), (2.68, sy, 4.04), 0.10, 0.05, "mkvm_anodized_slate", bucket="mech")
        t3.add_rivet_seam_strip(a, p0=(0.14, sy + side_y * 0.024, 1.78), p1=(0.64, sy + side_y * 0.024, 3.38), width=0.038, thick=0.008, pitch=0.22, up=(0.0, side_y, 0.0))
        t3.add_recessed_hex_bolt_plate(a, center=(1.56, sy + side_y * 0.024, 3.78), width=0.44, height=0.20, thick=0.014, cols=3, rows=2, rot=(-side_y * math.pi * 0.5, 0.0, 0.0))
    b.chamfer_box((2.58, -0.20, 4.00), (0.54, 0.40, 0.30), cut=0.04, mat="mkvm_marine_safety_amber", bucket="plate", rot=(0.0, math.radians(-14.0), 0.0))

    # Twin Tier-3 heavy telescoping hydraulic luffing actuator pistons + braided hydraulic pressure looms!
    for sy in (-0.36, -0.04):
        t3.add_telescoping_hydraulic_piston(a, p0=(0.36, sy, 1.56), p1=(1.58, sy, 3.36), barrel_r=0.072, extend_frac=0.48, stages=2)
        b.clevis_yoke((0.34, sy, 1.52), rot=(0.0, math.radians(34.0), 0.0), width=0.14, depth=0.16, pin_r=0.022, mat="mkvm_weathered_cast_iron")
    t3.add_braided_hose_loom(
        a, p0=(0.24, 0.06, 1.38), p1=(0.56, 0.12, 1.92), p2=(0.86, 0.08, 2.52), p3=(0.72, -0.04, 3.16),
        radius=0.018, strands=2, segs=18, ring_segs=8, n_clamps=3,
    )

    # Side-mounted Motorized MARINE WINCH DRUM housing + cooling heatsink & breaker panel!
    b.chamfer_box((-0.56, -0.20, 1.62), (0.64, 0.72, 0.56), cut=0.06, mat="mkvm_weathered_cast_iron", bucket="plate")
    t3.add_cooling_fin_heatsink_block(a, center=(-0.86, -0.20, 1.62), width=0.44, depth=0.065, height=0.36, fin_count=10, rot=(0.0, 0.0, -math.pi * 0.5))
    b.cylinder((-0.56, 0.24, 1.62), 0.22, 0.22, "mkvm_anodized_slate", segs=18, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
    for rx in (-0.42, -0.02):
        b.ring((-0.56, rx, 1.62), 0.26, 0.06, 0.028, "mkvm_titanium_silver", segs=20, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
    b.helical_coil(
        (-0.56, -0.38, 1.62), r_start=0.15, r_end=0.20, z_start=0.0, z_end=0.32,
        turns=7.5, tube_r=0.015, segs_per_turn=18, ring_segs=6, mat="mkvm_titanium_silver", rot=(-math.pi * 0.5, 0.0, 0.0),
    )
    # Operator swing-out crane telemetry control console w/ Tier-3 hooded MFD & breaker panel!
    b.chamfer_box((-0.44, -0.68, 1.24), (0.38, 0.14, 0.44), cut=0.03, mat="mkvm_anodized_slate", bucket="mech", rot=(0.0, 0.0, math.radians(-24.0)))
    t3.add_recessed_mfd_bezel_screen(a, center=(-0.47, -0.745, 1.32), width=0.28, height=0.22, depth=0.034, tile="cargo_manifest", hood_depth=0.022, rot=(0.0, 0.0, math.radians(-24.0)))
    t3.add_industrial_toggle_breaker_panel(a, center=(-0.42, -0.745, 1.08), width=0.22, height=0.14, depth=0.028, cols=3, rows=1, rot=(0.0, 0.0, math.radians(-24.0)))

    # Top sheave pulley wheel assembly + hoist wire running down to hanging PULLEY BLOCK, HOOK & SLING!
    b.cylinder((2.76, -0.20, 3.88), 0.20, 0.14, "mkvm_weathered_cast_iron", segs=20, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder((2.76, -0.20, 3.88), 0.055, 0.44, "mk_chrome", segs=12, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    b.tube((-0.42, -0.20, 1.82), (0.48, -0.20, 3.74), 0.016, "mkvm_titanium_silver", segs=8)
    b.tube((0.48, -0.20, 3.74), (2.76, -0.20, 4.04), 0.016, "mkvm_titanium_silver", segs=8)
    b.tube((2.82, -0.20, 3.86), (2.82, -0.20, 1.94), 0.016, "mkvm_titanium_silver", segs=8)
    b.tube((2.72, -0.20, 3.86), (2.72, -0.20, 1.94), 0.016, "mkvm_titanium_silver", segs=8)

    hx, hy = 2.77, -0.20
    b.chamfer_box((hx, hy, 1.78), (0.28, 0.22, 0.36), cut=0.05, mat="mkvm_marine_safety_amber", bucket="plate")
    b.cylinder((hx, hy, 1.80), 0.12, 0.26, "mkvm_weathered_cast_iron", segs=16, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
    hook_pts = [
        Vector((hx, hy, 1.60)), Vector((hx, hy, 1.46)), Vector((hx + 0.11, hy, 1.38)),
        Vector((hx + 0.14, hy, 1.24)), Vector((hx + 0.02, hy, 1.15)), Vector((hx - 0.11, hy, 1.22)),
        Vector((hx - 0.13, hy, 1.34)),
    ]
    b.sweep_polyline(hook_pts, radius=0.032, ring_segs=10, mat="mkvm_weathered_cast_iron", bucket="smooth")
    for sx_s, sy_s in ((-0.28, -0.22), (0.28, -0.22), (-0.28, 0.22), (0.28, 0.22)):
        b.tube((hx, hy, 1.17), (hx + sx_s, hy + sy_s, 0.52), 0.016, "mkvm_braided_rope", segs=8)
    b.chamfer_box((hx, hy, 0.48), (0.64, 0.52, 0.06), cut=0.04, mat="mkvm_anodized_slate", bucket="mech")

    b.chamfer_box((2.18, -0.20, 3.68), (0.24, 0.28, 0.10), cut=0.02, mat="mkvm_anodized_slate", bucket="fine")
    b.box((2.18, -0.20, 3.625), (0.18, 0.22, 0.020), "mkvm_emissive_warm_led", bucket="raw")
    t3.add_fresnel_strobe_beacon(a, center=(0.50, -0.20, 3.82), radius=0.075, height=0.18, guard_posts=4, emitter_mat="emi_amber")


def build_mkvm_harbor_nav_beacon_piling_5m(b: VertMaritimeMicroBuilder) -> None:
    """24. Tier-3 AAA 5m banded marine channel piling & rotating amber navigation beacon (100% opaque Nanite, ZERO glass)
    w/ machined anchor collar, grated platform deck, gussets, brass-louvered Fresnel beacon, junction box & tide gauge."""
    a = t3.Tier3Adapter(b, palette=_MKVM_T3_PALETTE)
    # Flared submerged concrete & fender collar foundation base (Z=0.0..1.52m, octagonal width 1.64m)
    b.chamfer_box((0.0, 0.0, 0.16), (1.64, 1.64, 0.32), cut=0.42, mat="mkvm_arch_concrete", bucket="heavy")
    b.cylinder((0.0, 0.0, 0.90), 0.64, 1.24, "mkvm_arch_concrete", segs=16, bucket="heavy", r_top=0.52)

    for fi in range(12):
        ang = 2.0 * math.pi * fi / 12.0
        fx, fy = math.cos(ang) * 0.62, math.sin(ang) * 0.62
        b.box((fx, fy, 0.90), (0.14, 0.16, 1.36), "mkvm_weathered_dock_timber", bucket="heavy", rot=(0.0, 0.0, ang))
    for hz in (0.46, 0.92, 1.38):
        b.ring((0.0, 0.0, hz), 0.72, 0.66, 0.075, "mkvm_weathered_cast_iron", segs=24, bucket="mech")

    # Main banded concrete-and-steel marine channel piling column rising Z=1.50..3.76m + machined collar flange!
    b.cylinder((0.0, 0.0, 2.64), 0.46, 2.28, "mkvm_arch_concrete", segs=16, bucket="plate", r_top=0.40)
    t3.add_machined_anchor_flange(a, center=(0.0, 0.0, 1.54), outer_r=0.54, inner_r=0.44, height=0.075, bolt_count=10, gusset_count=5)
    b.ring((0.0, 0.0, 1.92), 0.465, 0.435, 0.36, "mkvm_marine_steel_teal", segs=20, bucket="plate")
    b.ring((0.0, 0.0, 2.38), 0.455, 0.425, 0.34, "mkvm_marine_safety_amber", segs=20, bucket="plate")
    b.ring((0.0, 0.0, 2.84), 0.445, 0.415, 0.34, "mkvm_hull_composite_white", segs=20, bucket="plate")
    b.ring((0.0, 0.0, 3.30), 0.435, 0.405, 0.34, "mkvm_marine_safety_amber", segs=20, bucket="plate")
    t3.add_cable_gland_junction_box(a, center=(-0.44, 0.0, 2.58), width=0.26, height=0.20, depth=0.085, glands_bottom=3, glands_side=1, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_braided_hose_loom(
        a, p0=(-0.48, 0.0, 2.68), p1=(-0.54, -0.14, 3.12), p2=(-0.48, -0.10, 3.48), p3=(-0.32, 0.0, 3.74),
        radius=0.016, strands=2, segs=14, ring_segs=8, n_clamps=2,
    )

    # Vertical Graduated Marine TIDE GAUGE BOARD mounted prominently on front (-Y) face (Z=0.46..3.36m)!
    b.box((0.0, -0.68, 1.92), (0.28, 0.06, 2.88), "mkvm_anodized_slate", bucket="mech")
    b.box((0.0, -0.715, 1.92), (0.22, 0.020, 2.76), "mkvm_hull_composite_white", bucket="plate")
    for ti in range(13):
        tz = 0.62 + ti * 0.215
        is_major = (ti % 2 == 0)
        b.box((0.0, -0.730, tz), (0.18 if is_major else 0.10, 0.014, 0.042 if is_major else 0.024),
              "mkvm_anodized_slate" if ti < 9 else "mkvm_marine_safety_amber", bucket="fine")
    for sz in (1.72, 2.48, 3.24):
        b.box((0.0, -0.56, sz), (0.14, 0.26, 0.06), "mkvm_weathered_cast_iron", bucket="mech")

    # Galvanized steel service climbing ladder running up +X flank (Z=0.42..3.74m)!
    for ly in (-0.18, 0.18):
        b.tube((0.68, ly, 0.42), (0.58, ly, 3.74), 0.018, "mkvm_weathered_cast_iron", segs=8)
    for ri in range(11):
        frac = ri / 10.0
        rz = 0.56 + frac * 3.04
        rx = 0.68 - frac * 0.10
        b.tube((rx, -0.18, rz), (rx, 0.18, rz), 0.014, "mkvm_brushed_brass", segs=8)

    # Cantilevered octagonal open steel-grate maintenance platform at Z=3.74m w/ Tier-3 gussets & drain grate!
    for bi in range(4):
        ang = bi * math.pi * 0.5 + math.pi * 0.25
        b.beam((math.cos(ang) * 0.36, math.sin(ang) * 0.36, 3.26),
               (math.cos(ang) * 0.84, math.sin(ang) * 0.84, 3.72), 0.075, 0.075, "mkvm_anodized_slate", bucket="mech")
        t3.add_gusset_bracket_rib(a, center=(math.cos(ang) * 0.44, math.sin(ang) * 0.44, 3.36), length=0.28, height=0.28, thick=0.022, flange_w=0.062, lightening_holes=2, rot=(0.0, 0.0, ang))
    b.chamfer_box((0.0, 0.0, 3.74), (1.74, 1.74, 0.10), cut=0.48, mat="mkvm_anodized_slate", bucket="plate")
    t3.add_grated_trench_frame(a, center=(0.0, 0.0, 3.795), length=1.24, width=1.24, depth=0.042, bar_pitch=0.11)
    rail_r = 0.82
    oct_pts = [Vector((math.cos(2.0 * math.pi * i / 8.0 + math.pi / 8.0) * rail_r,
                       math.sin(2.0 * math.pi * i / 8.0 + math.pi / 8.0) * rail_r, 0.0)) for i in range(9)]
    for i in range(8):
        p = oct_pts[i]
        b.tube((p.x, p.y, 3.78), (p.x, p.y, 4.64), 0.018, "mkvm_marine_safety_amber", segs=8)
    for rz in (4.22, 4.62):
        b.sweep_polyline([Vector((p.x, p.y, rz)) for p in oct_pts], radius=0.020, ring_segs=8, mat="mkvm_marine_safety_amber", bucket="smooth", cap_ends=False)

    # HERO CROWN 100% OPAQUE ROTATING AMBER MARITIME FRESNEL NAVIGATION BEACON LANTERN (REPLACES mkvm_panoramic_glass!)
    b.cylinder((0.0, 0.0, 4.08), 0.34, 0.56, "mkvm_anodized_slate", segs=18, bucket="plate", r_top=0.28)
    t3.add_angled_louver_vent_grille(a, center=(0.0, -0.305, 4.08), width=0.28, height=0.30, depth=0.036, blade_count=5, angle_deg=24.0)
    t3.add_recessed_hex_bolt_plate(a, center=(0.0, 0.305, 4.08), width=0.28, height=0.28, thick=0.014, cols=2, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0))
    b.ring((0.0, 0.0, 4.38), 0.34, 0.22, 0.075, "mkvm_brushed_brass", segs=20, bucket="mech")
    # Faceted glowing high-intensity amber Fresnel beacon core inside 12 opaque vertical bronze Fresnel louver ribs (ZERO glass!)
    b.cylinder((0.0, 0.0, 4.66), 0.19, 0.44, "mkvm_emissive_amber_beacon", segs=20, bucket="raw")
    for fz in (4.50, 4.66, 4.82):
        b.ring((0.0, 0.0, fz), 0.225, 0.190, 0.026, "mkvm_brushed_brass", segs=20, bucket="fine")
    for fi in range(12):
        ang = 2.0 * math.pi * fi / 12.0
        b.box((math.cos(ang) * 0.245, math.sin(ang) * 0.245, 4.66), (0.018, 0.034, 0.46), "mkvm_titanium_silver", bucket="fine", rot=(0.0, 0.0, ang))
    for ri in range(6):
        ang = ri * math.pi / 3.0
        b.tube((math.cos(ang) * 0.275, math.sin(ang) * 0.275, 4.38),
               (math.cos(ang) * 0.275, math.sin(ang) * 0.275, 4.92), 0.014, "mkvm_brushed_brass", segs=8)
    b.cylinder((0.0, 0.0, 4.98), 0.32, 0.14, "mkvm_marine_safety_amber", segs=20, bucket="mech", r_top=0.09)
    b.tube((0.0, 0.0, 5.04), (0.0, 0.0, 5.28), 0.018, "mkvm_brushed_brass", segs=10, r1=0.006)
    b.box((0.0, 0.0, 5.18), (0.28, 0.022, 0.16), "mkvm_brushed_brass", bucket="fine")
    b.box((0.0, 0.0, 5.18), (0.022, 0.28, 0.16), "mkvm_brushed_brass", bucket="fine")


# ===========================================================================
# CANONICAL 24-PART VERTICALITY, BACK-ALLEY & MARITIME CATALOG
# ===========================================================================
VERT_MARITIME_CATALOG: list[dict[str, Any]] = [
    # Category 1 — Multi-Level Vertical Connectors & Rooftop Life (10)
    {"id": "mkvm_enclosed_glass_skybridge_8m",        "category": "1_vertical_connectors", "builder": build_mkvm_enclosed_glass_skybridge_8m,        "dims": (8.00, 4.16, 3.68), "pivot": "base_center", "desc": "Sleek 8m spanning enclosed panoramic glass-and-titanium pedestrian skybridge segment w/ rib arches & recessed floor guide lights"},
    {"id": "mkvm_open_mezzanine_catwalk_6m",          "category": "1_vertical_connectors", "builder": build_mkvm_open_mezzanine_catwalk_6m,          "dims": (6.00, 2.60, 2.12), "pivot": "base_center", "desc": "Cantilevered 6m perforated steel-grate upper walkway deck w/ side handrails & under-deck structural brackets"},
    {"id": "mkvm_narrow_alley_stair_flight_4m",       "category": "1_vertical_connectors", "builder": build_mkvm_narrow_alley_stair_flight_4m,       "dims": (3.20, 4.56, 3.12), "pivot": "base_center", "desc": "Compact 3.2m-wide weathered stone-and-steel neighborhood back-alley staircase flight w/ landing & warm wall-strip lighting"},
    {"id": "mkvm_exterior_glass_lift_shaft_12m",      "category": "1_vertical_connectors", "builder": build_mkvm_exterior_glass_lift_shaft_12m,      "dims": (3.38, 3.54, 12.00),"pivot": "base_center", "desc": "Modular 12m vertical exterior panoramic glass-and-titanium turbolift shaft section w/ guide rails, cabin & illuminated floor indicators"},
    {"id": "mkvm_rooftop_skygarden_pergola_6m",       "category": "1_vertical_connectors", "builder": build_mkvm_rooftop_skygarden_pergola_6m,       "dims": (6.00, 3.96, 3.28), "pivot": "base_center", "desc": "Elevated 6m rooftop timber-and-titanium viewing pergola w/ built-in wrap-around seating, planters & warm downlights"},
    {"id": "mkvm_cantilever_balcony_rail_planter_4m", "category": "1_vertical_connectors", "builder": build_mkvm_cantilever_balcony_rail_planter_4m, "dims": (4.00, 2.02, 1.72), "pivot": "base_center", "desc": "Modular 4m architectural glass-and-alloy upper-floor balcony balustrade w/ integrated illuminated planter trough"},
    {"id": "mkvm_vertical_district_address_pylon_5m", "category": "1_vertical_connectors", "builder": build_mkvm_vertical_district_address_pylon_5m, "dims": (1.42, 0.88, 5.42), "pivot": "base_center", "desc": "Tall slim 5m illuminated vertical wayfinding/district monolith (SECTOR 04, SKYBRIDGE GALLERIA) for multi-level junctions"},
    {"id": "mkvm_tram_overhead_catenary_arch_10m",    "category": "1_vertical_connectors", "builder": build_mkvm_tram_overhead_catenary_arch_10m,    "dims": (10.64, 1.38, 6.28),"pivot": "base_center", "desc": "Sleek 10m spanning brushed-titanium overhead tram power-catenary gantry arch w/ twin hanging LED route indicators"},
    {"id": "mkvm_terraced_retaining_planter_wall_6m", "category": "1_vertical_connectors", "builder": build_mkvm_terraced_retaining_planter_wall_6m, "dims": (5.98, 2.38, 2.98), "pivot": "base_center", "desc": "Stepped 6m monolithic chamfered concrete retaining wall w/ built-in glowing ledge bench & cascading greenery"},
    {"id": "mkvm_pedestrian_underpass_arch_rib_8m",   "category": "1_vertical_connectors", "builder": build_mkvm_pedestrian_underpass_arch_rib_8m,   "dims": (8.08, 4.40, 4.38), "pivot": "base_center", "desc": "Sculpted 8m illuminated concrete-and-steel pedestrian underpass tunnel arch lining w/ acoustic baffles & ceiling strip lights"},

    # Category 2 — Gritty Back-Alley & Rear-Wall Micro-Detail (8)
    {"id": "mkvm_wall_hvac_condenser_stack_3m",       "category": "2_back_alley_detail",   "builder": build_mkvm_wall_hvac_condenser_stack_3m,       "dims": (2.16, 0.96, 3.00), "pivot": "wall_back",   "desc": "Stacked 3m wall-mounted exterior multi-unit industrial AC/heat-exchanger fans on steel brackets w/ copper coolant pipes"},
    {"id": "mkvm_alley_folding_noodle_table_2m",      "category": "2_back_alley_detail",   "builder": build_mkvm_alley_folding_noodle_table_2m,      "dims": (1.68, 1.66, 1.12), "pivot": "base_center", "desc": "Compact 2m sci-fi street-alley folding alloy vendor table w/ 4 nested stools, condiment caddy & warm tabletop lantern"},
    {"id": "mkvm_wall_utility_meter_cabinet_3m",      "category": "2_back_alley_detail",   "builder": build_mkvm_wall_utility_meter_cabinet_3m,      "dims": (2.52, 0.58, 2.42), "pivot": "wall_back",   "desc": "Wall-mounted 3m civic power-junction, fiber optic patch cabinet & digital pressure gauge cluster w/ conduit stubs"},
    {"id": "mkvm_alley_overhead_lantern_span_6m",     "category": "2_back_alley_detail",   "builder": build_mkvm_alley_overhead_lantern_span_6m,     "dims": (6.00, 0.56, 1.84), "pivot": "base_center", "desc": "Wall-to-wall 6m catenary support cables draped w/ glowing warm sci-fi paper/glass alley lanterns & small pennant banners"},
    {"id": "mkvm_armored_service_door_intercom_3m",   "category": "2_back_alley_detail",   "builder": build_mkvm_armored_service_door_intercom_3m,   "dims": (2.66, 0.74, 2.94), "pivot": "wall_back",   "desc": "Recessed 3m heavy industrial back-alley steel service bulkhead door w/ numeric keypad, intercom camera & status LED"},
    {"id": "mkvm_alley_crate_barrel_alcove_3m",       "category": "2_back_alley_detail",   "builder": build_mkvm_alley_crate_barrel_alcove_3m,       "dims": (2.68, 1.66, 1.54), "pivot": "base_center", "desc": "Asymmetric 3m stacked sci-fi polymer shipping cases, sealed alloy fluid drums & cargo dolly for alley corners"},
    {"id": "mkvm_holo_alley_directory_wall_3m",       "category": "2_back_alley_detail",   "builder": build_mkvm_holo_alley_directory_wall_3m,       "dims": (2.44, 0.76, 2.34), "pivot": "wall_back",   "desc": "Wall-mounted 3m weathered brushed-steel holographic alley map & local vendor directory board w/ protective rain hood"},
    {"id": "mkvm_exterior_rain_downspout_pipe_6m",    "category": "2_back_alley_detail",   "builder": build_mkvm_exterior_rain_downspout_pipe_6m,    "dims": (1.36, 0.88, 6.02), "pivot": "wall_back",   "desc": "Architectural 6m heavy cast-alloy vertical rainwater drainage pipe stack w/ wall-clamp collars & splash basin grate"},

    # Category 3 — Maritime & Harbor Waterfront Kit (6)
    {"id": "mkvm_quay_mooring_bollard_ropes_2m",      "category": "3_maritime_harbor",     "builder": build_mkvm_quay_mooring_bollard_ropes_2m,      "dims": (1.94, 1.66, 1.16), "pivot": "base_center", "desc": "Heavy 2m weathered cast-steel harbor mooring cleat bollard w/ neatly coiled thick braided docking hawser lines"},
    {"id": "mkvm_dock_shore_power_pedestal_2m",       "category": "3_maritime_harbor",     "builder": build_mkvm_dock_shore_power_pedestal_2m,       "dims": (1.36, 0.98, 1.82), "pivot": "base_center", "desc": "Waterproof 2m stainless-and-amber maritime dockside shore-power, water & telemetry hookup column w/ coiled cable reel"},
    {"id": "mkvm_harbor_hydro_market_stall_4m",       "category": "3_maritime_harbor",     "builder": build_mkvm_harbor_hydro_market_stall_4m,       "dims": (4.16, 2.72, 3.04), "pivot": "base_center", "desc": "Weathered 4m timber-and-steel waterfront catch/hydroponic produce market stall w/ ice-tray counter, scale & awning"},
    {"id": "mkvm_coastal_hydrofoil_commuter_boat_12m","category": "3_maritime_harbor",     "builder": build_mkvm_coastal_hydrofoil_commuter_boat_12m,"dims": (12.22, 3.98, 3.76),"pivot": "base_center", "desc": "Sleek 12m grounded sci-fi coastal hydrofoil water-taxi / harbor commuter craft moored at piers (pure watercraft)"},
    {"id": "mkvm_dockside_davit_cargo_hoist_4m",      "category": "3_maritime_harbor",     "builder": build_mkvm_dockside_davit_cargo_hoist_4m,      "dims": (4.06, 1.56, 4.20), "pivot": "base_center", "desc": "Pivoting 4m marine-painted steel waterfront davit cargo crane boom w/ winch drum, pulley block & cargo sling hook"},
    {"id": "mkvm_harbor_nav_beacon_piling_5m",        "category": "3_maritime_harbor",     "builder": build_mkvm_harbor_nav_beacon_piling_5m,        "dims": (1.76, 1.76, 5.28), "pivot": "base_center", "desc": "Heavy 5m banded concrete-and-steel marine channel piling topped w/ rotating amber maritime navigation beacon & tide gauge"},
]

VERT_MARITIME_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in VERT_MARITIME_CATALOG}

MicroBuilder = VertMaritimeMicroBuilder
MicroAssembler = mk.MicroAssembler
stamp = mk.stamp
stamp_line = mk.stamp_line
stamp_grid = mk.stamp_grid
_mesh_tri_count = mk._mesh_tri_count
_mesh_bounds = mk._mesh_bounds


def build_vert_maritime_cache(
    theme_mats: dict[str, bpy.types.Material] | None = None,
    *,
    part_ids: list[str] | None = None,
    export_dir: str | None = None,
    verbose: bool = True,
) -> dict[str, bpy.types.Mesh]:
    """Builds, caches, and optionally exports all 24 Verticality, Back-Alley & Maritime Tier-1 GLBs & manifest."""
    mats = theme_mats if theme_mats is not None else build_theme_materials("harbor_vertical")
    targets = VERT_MARITIME_CATALOG if part_ids is None else [VERT_MARITIME_BY_ID[pid] for pid in part_ids]

    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    for idx, spec in enumerate(targets, 1):
        pid = spec["id"]
        builder_fn: Callable[[VertMaritimeMicroBuilder], None] = spec["builder"]
        mb = VertMaritimeMicroBuilder(pid)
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
                f"[micro_kit_vertical_and_maritime] ({idx:02d}/{len(targets):02d}) {pid:44s} | "
                f"{tris:6,d} tris | {len(slot_keys):2d} mats | {size[0]:.2f}x{size[1]:.2f}x{size[2]:.2f}m",
                flush=True,
            )

    if export_dir:
        manifest = {
            "library": "SpaceGame_Tier1_MicroKit_VerticalAndMaritime",
            "version": "1.0",
            "part_count": len(manifest_parts),
            "total_unique_tris": total_tris,
            "avg_tris_per_part": round(total_tris / max(1, len(manifest_parts)), 1),
            "categories": sorted({p["category"] for p in manifest_parts}),
            "parts": manifest_parts,
        }
        mpath = os.path.join(export_dir, "micro_kit_vertical_and_maritime_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[micro_kit_vertical_and_maritime] Manifest written: {mpath} "
                f"({len(manifest_parts)} parts, {total_tris:,d} total unique tris)",
                flush=True,
            )

    return cache


if __name__ == "__main__":
    build_vert_maritime_cache(build_theme_materials("harbor_vertical"), export_dir=VERT_MARITIME_OUT_DIR)
