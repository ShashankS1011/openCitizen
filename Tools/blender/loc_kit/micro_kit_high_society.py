"""SpaceGame Shared Tier-1 High-Society & Luxury Concord Civic Micro-Detail Kit
(`micro_kit_high_society.py`).

Expands SpaceGame's shared Tier-1 hyper-detailed Nanite micro-subcomponent library
with 24 opulent Concord Civic plaza, Capitol atrium, luxury hospitality lounge,
and prestigious gallery/terrace parts (~5,000 - 25,000 tris/part, 2m snap grid):
  - Group 1 — Monumental Plaza & Atrium Centerpieces (8 parts)
  - Group 2 — Luxury Lounge & Hospitality Furniture (8 parts)
  - Group 3 — Civic Prestige & Gallery Accents (8 parts)

Features real CC0 scanned PBR materials combined with custom procedural veined
Carrara & Nero Marquina marble, crystal rippling fountain water, brushed champagne
brass, lacquered walnut timber, plush velvet fabrics, and botanical SSS olive
foliage with true 3D curved leaves and gnarled branches.

ZERO `dark_metal` (diamond-plate) anywhere! Solid metallic/stone backing behind
every 2K `ui_screens_atlas.png` / `scifi_signage_atlas.png` UV inlay.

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

# Kit-native luxury opaque Nanite Tier-3 semantic material palette (ZERO translucent glass!)
_MKHS_T3_PALETTE: dict[str, str] = {
    "hull": "mkhs_marble_pearl_ceramic",
    "gunmetal": "mkhs_champagne_brass",
    "frame": "mkhs_champagne_brass",
    "dark": "mkhs_dark_marble",
    "chrome": "mkhs_brushed_gold",
    "brass": "mkhs_champagne_brass",
    "copper": "mkhs_brushed_gold",
    "rubber": "mk_upholstery",
    "fabric": "mkhs_velvet_fabric_emerald",
    "wood": "mkhs_walnut_timber",
    "concrete": "mkhs_travertine_sandstone",
    "grate": "mkhs_champagne_brass",
    "ceramic": "mkhs_marble_pearl_ceramic",
    "accent": "mkhs_brushed_gold",
    "accent_red": "mkhs_velvet_fabric_burgundy",
    "accent_blue": "mkhs_banner_fabric_navy",
    "hazard": "mkhs_brushed_gold",
    "emi_cyan": "mkhs_emissive_holo_gold",
    "emi_amber": "mkhs_emissive_holo_gold",
    "emi_warm": "mkhs_emissive_champagne_warm",
    "emi_red": "mk_emissive_red",
    "emi_green": "mkhs_emissive_champagne_warm",
    "ui_screen": "mk_ui_screen",
    "signage": "mk_signage_plate",
}

HIGH_SOCIETY_OUT_DIR = os.path.join(
    PROJECT, "SourceAssets", "generated", "loc_kit", "micro_kit_high_society"
)

# ---------------------------------------------------------------------------
# Bevel Buckets & 40 Canonical Material Slots (21 base + 19 luxury civic)
# ---------------------------------------------------------------------------
HIGH_SOCIETY_BUCKETS: dict[str, tuple[float, int, float]] = {
    "heavy":  (0.016,  2, 26.0),
    "plate":  (0.009,  2, 25.0),
    "mech":   (0.0045, 2, 28.0),
    "fine":   (0.0020, 1, 32.0),
    "smooth": (0.0,    0, 58.0),
    "raw":    (0.0,    0, 32.0),
}

EXTRA_HIGH_SOCIETY_SLOTS: list[str] = [
    "mkhs_marble_pearl_ceramic",
    "mkhs_travertine_sandstone",
    "mkhs_dark_marble",
    "mkhs_champagne_brass",
    "mkhs_brushed_gold",
    "mkhs_walnut_timber",
    "mkhs_velvet_fabric_emerald",
    "mkhs_velvet_fabric_burgundy",
    "mkhs_velvet_fabric_cream",
    "mkhs_banner_fabric_navy",
    "mkhs_clear_glass",
    "mkhs_smoked_glass",
    "mkhs_fountain_water",
    "mkhs_foliage_olive",
    "mkhs_foliage_fern",
    "mkhs_olive_bark",
    "mkhs_soil_mulch",
    "mkhs_emissive_champagne_warm",
    "mkhs_emissive_holo_gold",
]

HIGH_SOCIETY_SLOTS: list[str] = list(mk.MICRO_SLOTS) + EXTRA_HIGH_SOCIETY_SLOTS
HIGH_SOCIETY_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(HIGH_SOCIETY_SLOTS)}


# ---------------------------------------------------------------------------
# Custom Luxury Shaders (Veined Marble, Rippling Water, Botanical SSS Foliage)
# ---------------------------------------------------------------------------
def _make_veined_marble_shader(
    mat_name: str,
    base_rgb: tuple[float, float, float],
    vein_rgb: tuple[float, float, float],
    roughness: float = 0.14,
    coat_weight: float = 0.42,
    vein_scale: float = 1.6,
    vein_start: float = 0.84,
) -> bpy.types.Material:
    """Builds a Cycles polished veined architectural marble shader (Carrara white or Nero Marquina)."""
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (460, 0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.56
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
    if bsdf.inputs.get("Coat Roughness") is not None:
        bsdf.inputs["Coat Roughness"].default_value = 0.06

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-740, 120)

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-460, 220)
    wave.wave_type = "BANDS"
    wave.bands_direction = "DIAGONAL"
    wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = vein_scale
    wave.inputs["Distortion"].default_value = 11.5
    wave.inputs["Detail"].default_value = 6.0
    wave.inputs["Detail Scale"].default_value = 2.0
    wave.inputs["Detail Roughness"].default_value = 0.58
    nt.links.new(geom.outputs["Position"], wave.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-180, 220)
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*base_rgb, 1.0)
    e1 = ramp.color_ramp.elements.new(vein_start)
    e1.color = (*base_rgb, 1.0)
    ramp.color_ramp.elements[1].position = min(0.985, vein_start + 0.12)
    ramp.color_ramp.elements[1].color = (*vein_rgb, 1.0)
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-180, 440)
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.40

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.location = (180, 260)
    mix_ao.inputs[0].default_value = 0.28
    nt.links.new(ramp.outputs["Color"], mix_ao.inputs[6])
    nt.links.new(ao.outputs["Color"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (160, 20)
    mr.inputs["From Min"].default_value = 0.4
    mr.inputs["From Max"].default_value = 0.95
    mr.inputs["To Min"].default_value = roughness
    mr.inputs["To Max"].default_value = min(0.45, roughness + 0.14)
    nt.links.new(wave.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.location = (-460, -160)
    n_micro.inputs["Scale"].default_value = 28.0
    n_micro.inputs["Detail"].default_value = 4.0
    nt.links.new(geom.outputs["Position"], n_micro.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (180, -160)
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.003
    nt.links.new(n_micro.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_fountain_water_shader(mat_name: str, tint=(0.68, 0.93, 0.96)) -> bpy.types.Material:
    """Crystal-clear rippling architectural fountain/pool water shader."""
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (280, 0)
    bsdf.inputs["Base Color"].default_value = (*tint, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.02
    bsdf.inputs["IOR"].default_value = 1.333
    if bsdf.inputs.get("Transmission Weight") is not None:
        bsdf.inputs["Transmission Weight"].default_value = 0.92
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.65

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-460, -120)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-220, -120)
    noise.inputs["Scale"].default_value = 9.5
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.45
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (40, -120)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.012
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_botanical_shader(
    mat_name: str,
    base_rgb: tuple[float, float, float],
    tip_rgb: tuple[float, float, float],
    roughness: float = 0.36,
    subsurf_weight: float = 0.25,
) -> bpy.types.Material:
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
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
        bsdf.inputs["Subsurface Scale"].default_value = 0.015

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-500, 100)
    n_col = nt.nodes.new("ShaderNodeTexNoise")
    n_col.location = (-240, 180)
    n_col.inputs["Scale"].default_value = 4.2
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


HIGH_SOCIETY_THEMES: dict[str, dict[str, Any]] = {
    "concord_capitol": {
        "base_theme": "interior_clean",
        "climate": "none", "climate_amount": 0.0, "wealth": 0.96, "wear": 0.08,
        "carrara_base":   (0.95, 0.94, 0.91),
        "carrara_vein":   (0.68, 0.65, 0.60),
        "travertine":     (0.88, 0.82, 0.72),
        "dark_base":      (0.065, 0.072, 0.082),
        "dark_vein":      (0.76, 0.62, 0.34),
        "champagne":      (0.90, 0.76, 0.44),
        "gold":           (0.96, 0.78, 0.28),
        "walnut":         (0.32, 0.18, 0.10),
        "emerald":        (0.05, 0.26, 0.20),
        "burgundy":       (0.44, 0.07, 0.11),
        "cream":          (0.93, 0.90, 0.83),
        "navy":           (0.07, 0.13, 0.28),
        "clear_glass":    (0.88, 0.96, 0.98),
        "smoked_glass":   (0.44, 0.38, 0.30),
        "water":          (0.64, 0.92, 0.96),
        "olive_base":     (0.18, 0.32, 0.17),
        "olive_tip":      (0.36, 0.46, 0.30),
        "fern_base":      (0.07, 0.36, 0.14),
        "fern_tip":       (0.18, 0.52, 0.20),
        "olive_bark":     (0.44, 0.39, 0.34),
        "soil":           (0.14, 0.10, 0.07),
        "warm_glow":      (1.00, 0.88, 0.64),
        "holo_gold":      (1.00, 0.80, 0.30),
    },
    "studio": {
        "base_theme": "interior_clean",
        "climate": "none", "climate_amount": 0.0, "wealth": 0.95, "wear": 0.08,
        "carrara_base":   (0.95, 0.94, 0.92),
        "carrara_vein":   (0.66, 0.64, 0.60),
        "travertine":     (0.88, 0.82, 0.72),
        "dark_base":      (0.07, 0.078, 0.09),
        "dark_vein":      (0.78, 0.64, 0.36),
        "champagne":      (0.90, 0.76, 0.44),
        "gold":           (0.96, 0.78, 0.28),
        "walnut":         (0.34, 0.20, 0.11),
        "emerald":        (0.06, 0.28, 0.22),
        "burgundy":       (0.46, 0.08, 0.12),
        "cream":          (0.93, 0.90, 0.84),
        "navy":           (0.08, 0.15, 0.32),
        "clear_glass":    (0.88, 0.96, 0.98),
        "smoked_glass":   (0.46, 0.40, 0.32),
        "water":          (0.66, 0.93, 0.97),
        "olive_base":     (0.18, 0.33, 0.18),
        "olive_tip":      (0.38, 0.48, 0.32),
        "fern_base":      (0.08, 0.38, 0.15),
        "fern_tip":       (0.20, 0.54, 0.22),
        "olive_bark":     (0.44, 0.39, 0.34),
        "soil":           (0.14, 0.10, 0.07),
        "warm_glow":      (1.00, 0.89, 0.66),
        "holo_gold":      (1.00, 0.82, 0.32),
    },
}


def build_theme_materials(
    theme: str = "concord_capitol",
    *,
    climate: str | None = None,
    climate_amount: float | None = None,
    wealth: float | None = None,
    wear: float | None = None,
    overrides: dict[str, bpy.types.Material] | None = None,
) -> dict[str, bpy.types.Material]:
    """Builds and caches all 40 unified Tier-1 High-Society Luxury PBR materials."""
    cfg = dict(HIGH_SOCIETY_THEMES.get(theme, HIGH_SOCIETY_THEMES["concord_capitol"]))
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
    pfx = f"MKHS_{theme}_{int(round(wlth * 100))}"

    extra: dict[str, bpy.types.Material] = {
        "mkhs_marble_pearl_ceramic": _make_veined_marble_shader(
            f"{pfx}_carrara_marble", cfg["carrara_base"], cfg["carrara_vein"],
            roughness=0.14, coat_weight=0.48, vein_scale=1.5, vein_start=0.80,
        ),
        "mkhs_travertine_sandstone": pbr.get_layered_material(
            f"{pfx}_travertine", "interior_plaster",
            tint=(0.91, 0.86, 0.77), climate="none", climate_amount=0.0,
            wealth=0.96, wear=wr * 0.35, uv_scale=0.62, triplanar=True,
            rough_bias=-0.26, metallic_override=0.0, bump_strength=0.22,
        ),
        "mkhs_dark_marble": _make_veined_marble_shader(
            f"{pfx}_dark_marble", (0.036, 0.040, 0.048), (0.48, 0.40, 0.24),
            roughness=0.09, coat_weight=0.64, vein_scale=1.15, vein_start=0.90,
        ),
        "mkhs_champagne_brass": pbr.get_layered_material(
            f"{pfx}_champagne_brass", "brushed_titanium",
            tint=cfg["champagne"], climate="none", climate_amount=0.0,
            wealth=0.96, wear=wr * 0.35, uv_scale=1.10, triplanar=True,
            rough_bias=-0.26, metallic_override=0.96, bump_strength=0.14,
        ),
        "mkhs_brushed_gold": pbr.get_layered_material(
            f"{pfx}_brushed_gold", "brushed_titanium",
            tint=cfg["gold"], climate="none", climate_amount=0.0,
            wealth=0.98, wear=wr * 0.20, uv_scale=1.20, triplanar=True,
            rough_bias=-0.38, metallic_override=0.98, bump_strength=0.08,
        ),
        "mkhs_walnut_timber": pbr.get_layered_material(
            f"{pfx}_walnut_timber", "weathered_wood",
            tint=cfg["walnut"], climate="none", climate_amount=0.0,
            wealth=0.94, wear=wr * 0.35, uv_scale=0.95, triplanar=True,
            rough_bias=-0.22, metallic_override=0.0, bump_strength=0.45,
        ),
        "mkhs_velvet_fabric_emerald": pbr.get_layered_material(
            f"{pfx}_velvet_emerald", "canvas_tarp",
            tint=cfg["emerald"], climate="none", climate_amount=0.0,
            wealth=0.94, wear=wr * 0.25, uv_scale=2.10, triplanar=True,
            rough_bias=0.12, metallic_override=0.0, bump_strength=0.36,
        ),
        "mkhs_velvet_fabric_burgundy": pbr.get_layered_material(
            f"{pfx}_velvet_burgundy", "canvas_tarp",
            tint=cfg["burgundy"], climate="none", climate_amount=0.0,
            wealth=0.94, wear=wr * 0.25, uv_scale=2.10, triplanar=True,
            rough_bias=0.12, metallic_override=0.0, bump_strength=0.36,
        ),
        "mkhs_velvet_fabric_cream": pbr.get_layered_material(
            f"{pfx}_velvet_cream", "canvas_tarp",
            tint=cfg["cream"], climate="none", climate_amount=0.0,
            wealth=0.95, wear=wr * 0.20, uv_scale=2.00, triplanar=True,
            rough_bias=0.14, metallic_override=0.0, bump_strength=0.34,
        ),
        "mkhs_banner_fabric_navy": pbr.get_layered_material(
            f"{pfx}_banner_navy", "canvas_tarp",
            tint=cfg["navy"], climate="none", climate_amount=0.0,
            wealth=0.95, wear=wr * 0.20, uv_scale=1.90, triplanar=True,
            rough_bias=0.10, metallic_override=0.0, bump_strength=0.38,
        ),
        "mkhs_clear_glass": pbr.get_glass_material(
            f"{pfx}_clear_glass", tint=cfg["clear_glass"], roughness=0.02, ior=1.50,
        ),
        "mkhs_smoked_glass": pbr.get_glass_material(
            f"{pfx}_smoked_glass", tint=cfg["smoked_glass"], roughness=0.03, ior=1.52,
        ),
        "mkhs_fountain_water": _make_fountain_water_shader(f"{pfx}_fountain_water", tint=cfg["water"]),
        "mkhs_foliage_olive": _make_botanical_shader(
            f"{pfx}_foliage_olive", cfg["olive_base"], cfg["olive_tip"], roughness=0.38, subsurf_weight=0.22,
        ),
        "mkhs_foliage_fern": _make_botanical_shader(
            f"{pfx}_foliage_fern", cfg["fern_base"], cfg["fern_tip"], roughness=0.36, subsurf_weight=0.26,
        ),
        "mkhs_olive_bark": pbr.get_layered_material(
            f"{pfx}_olive_bark", "weathered_wood",
            tint=cfg["olive_bark"], climate="none", climate_amount=0.0,
            wealth=0.62, wear=0.55, uv_scale=1.60, triplanar=True,
            rough_bias=0.16, metallic_override=0.0, bump_strength=1.12,
        ),
        "mkhs_soil_mulch": pbr.get_layered_material(
            f"{pfx}_soil_mulch", "desert_dirt",
            tint=cfg["soil"], climate="none", climate_amount=0.0,
            wealth=0.50, wear=0.65, uv_scale=1.65, triplanar=True,
            rough_bias=0.18, metallic_override=0.0, bump_strength=1.05,
        ),
        "mkhs_emissive_champagne_warm": pbr.get_emissive_material(
            f"{pfx}_emi_warm", cfg["warm_glow"], strength=9.2,
        ),
        "mkhs_emissive_holo_gold": pbr.get_emissive_material(
            f"{pfx}_emi_holo_gold", cfg["holo_gold"], strength=7.8,
        ),
    }
    mats.update(extra)
    if overrides:
        mats.update(overrides)
    return mats


# ---------------------------------------------------------------------------
# Luxury Architectural & Sculptural CAD Builder
# ---------------------------------------------------------------------------
def _rot_mat(rot: tuple[float, float, float]) -> Matrix:
    if rot == (0.0, 0.0, 0.0):
        return Matrix.Identity(4)
    return Euler(rot, "XYZ").to_matrix().to_4x4()


class HighSocietyMicroBuilder(mk.MicroBuilder):
    """Extends `micro_kit.MicroBuilder` with 40 luxury PBR slots + curved arcs,
    fluted columns, arched portals, sculpted olive/fern botanicals, wine/champagne
    glassware, and undulating ceremonial banners.
    """

    def _tag(self, faces, mat: str) -> None:
        idx = HIGH_SOCIETY_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def arc_extrude_profile(
        self,
        profile_rz: list[tuple[float, float]],
        ang_start_deg: float,
        ang_end_deg: float,
        segs_arc: int = 28,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "mkhs_marble_pearl_ceramic",
        bucket: str = "smooth",
        cap_ends: bool = True,
    ) -> None:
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

    def fluted_cylinder(
        self,
        center: tuple[float, float, float],
        r_bot: float,
        r_top: float,
        height: float,
        n_flutes: int = 16,
        flute_depth: float = 0.022,
        z_segs: int = 6,
        mat: str = "mkhs_travertine_sandstone",
    ) -> None:
        """True sculpted classical fluted column shaft (concave carved flutes around circumference!)."""
        m = self._xf(Matrix.Translation(Vector(center)))
        bm = self._bm("smooth")
        n_ang = n_flutes * 4
        rings = []
        for iz in range(z_segs + 1):
            tz = iz / z_segs
            z = (tz - 0.5) * height
            # Subtle classical entasis taper curve
            entasis = math.sin(tz * math.pi) * 0.015 * r_bot
            r_base = r_bot + (r_top - r_bot) * tz + entasis
            flute_env = math.sin(tz * math.pi) ** 0.25
            ring_v = []
            for ia in range(n_ang):
                a = 2.0 * math.pi * ia / n_ang
                phase = (ia % 4) / 4.0
                flute = math.sin(phase * math.pi) * flute_depth * flute_env
                rr = max(0.02, r_base - flute)
                ring_v.append(bm.verts.new(m @ Vector((math.cos(a) * rr, math.sin(a) * rr, z))))
            rings.append(ring_v)
        faces = []
        for iz in range(z_segs):
            r0, r1 = rings[iz], rings[iz + 1]
            for ia in range(n_ang):
                jn = (ia + 1) % n_ang
                try:
                    faces.append(bm.faces.new([r0[ia], r0[jn], r1[jn], r1[ia]]))
                except ValueError:
                    pass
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
        mat: str = "mkhs_olive_bark",
        gnarl: float = 0.10,
        seed: float = 0.0,
    ) -> None:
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
                flute = 1.0 + gnarl * math.sin(a * 3.0 + frac * 10.0 + seed)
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
        length: float = 0.16,
        width: float = 0.055,
        arch: float = 0.032,
        fold_v: float = 0.010,
        roll_rad: float = 0.0,
        mat: str = "mkhs_foliage_olive",
        segs_len: int = 3,
    ) -> None:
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
                wp = width * 0.06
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

    def champagne_flute(self, base_pos: tuple[float, float, float], height: float = 0.22, mat: str = "mkhs_champagne_brass") -> None:
        """Opaque gilded Concord luxury champagne chalice (ZERO translucent glass!)."""
        prof = [
            (0.032, 0.0), (0.032, 0.008), (0.006, 0.014), (0.005, height * 0.44),
            (0.024, height * 0.56), (0.028, height * 0.96), (0.025, height), (0.022, height * 0.58),
        ]
        self.lathe(prof, center=base_pos, segs=12, mat=mat, bucket="smooth", closed=False)
        self.ring((base_pos[0], base_pos[1], base_pos[2] + height * 0.94), 0.0285, 0.0245, 0.010, "mkhs_emissive_champagne_warm", segs=12, bucket="raw")

    def crystal_decanter(self, base_pos: tuple[float, float, float], height: float = 0.28, body_mat: str = "mkhs_dark_marble") -> None:
        """Opaque sculpted obsidian-marble & brushed-gold luxury spirit decanter (ZERO translucent glass!)."""
        safe_mat = "mkhs_dark_marble" if "glass" in body_mat.lower() else body_mat
        prof = [
            (0.048, 0.0), (0.056, 0.02), (0.056, height * 0.54),
            (0.036, height * 0.68), (0.018, height * 0.78), (0.018, height * 0.94), (0.024, height),
        ]
        self.lathe(prof, center=base_pos, segs=14, mat=safe_mat, bucket="smooth", closed=False)
        self.ring((base_pos[0], base_pos[1], base_pos[2] + height * 0.48), 0.0575, 0.053, 0.014, "mkhs_champagne_brass", segs=14, bucket="fine")
        self.sphere((base_pos[0], base_pos[1], base_pos[2] + height + 0.018), 0.022, "mkhs_brushed_gold", u_segs=10, v_segs=8)

    def luxury_chair(
        self,
        center: tuple[float, float, float],
        yaw: float = 0.0,
        seat_mat: str = "mkhs_velvet_fabric_cream",
        shell_mat: str = "mkhs_walnut_timber",
        scale: float = 1.0,
    ) -> None:
        """Tier-3 sculpted executive/lounge high-back chair on 4-blade brushed-brass swivel pedestal w/ tufted bolster cushions."""
        self.push_xform(Matrix.Translation(Vector(center)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(scale, 4))
        for i in range(4):
            a = math.pi * 0.25 + i * math.pi * 0.5
            self.beam((0.0, 0.0, 0.06), (math.cos(a) * 0.30, math.sin(a) * 0.30, 0.025), 0.032, 0.028, "mkhs_champagne_brass", bucket="mech")
        self.cylinder((0.0, 0.0, 0.23), 0.028, 0.36, "mkhs_champagne_brass", segs=14, bucket="smooth")
        self.chamfer_box((0.0, 0.0, 0.42), (0.56, 0.52, 0.045), cut=0.06, mat=shell_mat, bucket="plate")
        t3.add_tufted_bolster_cushion(
            self, center=(0.0, -0.02, 0.475), width=0.50, depth=0.46, thick=0.085, bolster_h=0.016,
            tufts_x=2, tufts_y=2, cushion_mat=seat_mat, welt_mat="brass", button_mat="chrome",
            palette=_MKHS_T3_PALETTE,
        )
        self.chamfer_box((0.0, 0.24, 0.78), (0.54, 0.045, 0.64), cut=0.06, mat=shell_mat, bucket="plate", rot=(math.radians(-10.0), 0.0, 0.0))
        t3.add_tufted_bolster_cushion(
            self, center=(0.0, 0.20, 0.78), width=0.48, depth=0.54, thick=0.075, bolster_h=0.016,
            tufts_x=2, tufts_y=2, rot=(math.radians(80.0), 0.0, 0.0), cushion_mat=seat_mat,
            welt_mat="brass", button_mat="chrome", palette=_MKHS_T3_PALETTE,
        )
        for sx in (-0.28, 0.28):
            self.bezier_hose((sx, 0.16, 0.46), (sx * 1.06, 0.14, 0.65), (sx * 1.06, -0.14, 0.65), (sx, -0.16, 0.45),
                             radius=0.018, segs=14, ring_segs=8, mat="mkhs_champagne_brass", clamp_mat="mkhs_brushed_gold", n_clamps=0, add_fittings=False)
        self.pop_xform()

    def _build_bucket_obj(self, bucket: str, bm: bmesh.types.BMesh, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for slot_name in HIGH_SOCIETY_SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg = HIGH_SOCIETY_BUCKETS[bucket]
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
                f.material_index = HIGH_SOCIETY_SLOT_IDX[mat]
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_atlas")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in HIGH_SOCIETY_SLOTS:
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
            raise RuntimeError(f"HighSocietyMicroBuilder '{self.name}' produced zero geometry")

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
        slot_keys = [HIGH_SOCIETY_SLOTS[i] for i in used_indices]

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
# GROUP 1 — MONUMENTAL PLAZA & ATRIUM CENTERPIECES (Parts 1 - 8)
# ===========================================================================

def build_mkhs_tiered_marble_fountain_6m(b: HighSocietyMicroBuilder) -> None:
    """1. Tier-3 AAA 6m 3-tier Carrara marble & gilded-brass plaza fountain w/ luminous laminar arcs (ZERO water/glass)."""
    b.cylinder((0.0, 0.0, 0.08), 2.98, 0.16, "mkhs_travertine_sandstone", segs=36, bucket="heavy")
    b.ring((0.0, 0.0, 0.17), 2.76, 2.70, 0.025, "mkhs_emissive_champagne_warm", segs=36, bucket="raw")
    # 8 perimeter recessed brass plumbing service escutcheons around outer plinth skirt
    for ei in range(8):
        ea = ei * math.pi * 0.25
        t3.add_recessed_hex_bolt_plate(
            b, center=(math.cos(ea) * 2.96, math.sin(ea) * 2.96, 0.08), width=0.28, height=0.10, thick=0.012,
            cols=2, rows=1, bolt_r=0.006, rot=(math.pi * 0.5, 0.0, ea + math.pi * 0.5),
            plate_mat="brass", bolt_mat="chrome", recess_mat="dark", palette=_MKHS_T3_PALETTE,
        )
    # Sculpted Carrara marble outer basin rim & seating coping (Z=0.16..0.73)
    b.ring((0.0, 0.0, 0.42), 2.74, 2.34, 0.52, "mkhs_marble_pearl_ceramic", segs=36, bucket="smooth")
    b.ring((0.0, 0.0, 0.68), 2.82, 2.28, 0.09, "mkhs_marble_pearl_ceramic", segs=36, bucket="mech")
    b.ring((0.0, 0.0, 0.728), 2.78, 2.72, 0.022, "mkhs_champagne_brass", segs=36, bucket="fine")
    # Dark Nero Marquina mirror pool surface + luminous concentric architectural ripple rings (REPLACES mkhs_fountain_water!)
    b.cylinder((0.0, 0.0, 0.38), 2.35, 0.36, "mkhs_dark_marble", segs=36, bucket="smooth")
    for rr in (1.15, 1.75, 2.22):
        b.ring((0.0, 0.0, 0.568), rr, rr - 0.032, 0.014, "mk_emissive_cyan", segs=36, bucket="raw")

    # Central fluted Carrara marble pedestal seated on machined brass flange + 6 gilded console gussets under bowl!
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.0, 0.565), outer_r=0.72, inner_r=0.52, height=0.11,
        bolt_count=12, gusset_count=6, mat="brass", gasket_mat="dark", bolt_mat="chrome",
        palette=_MKHS_T3_PALETTE,
    )
    b.fluted_cylinder((0.0, 0.0, 0.88), 0.56, 0.42, 1.15, n_flutes=14, flute_depth=0.020, mat="mkhs_marble_pearl_ceramic")
    for gi in range(6):
        ga = gi * math.pi / 3.0
        t3.add_gusset_bracket_rib(
            b, center=(math.cos(ga) * 0.46, math.sin(ga) * 0.46, 1.18), length=0.38, height=0.28, thick=0.024, flange_w=0.068,
            lightening_holes=1, rot=(0.0, 0.0, ga), mat="brass", flange_mat="chrome", bolt_mat="dark",
            palette=_MKHS_T3_PALETTE,
        )
    bowl1 = [(0.38, 1.32), (0.86, 1.42), (1.36, 1.60), (1.44, 1.72), (1.32, 1.72), (1.18, 1.56), (0.44, 1.46)]
    b.lathe(bowl1, segs=32, mat="mkhs_marble_pearl_ceramic", bucket="smooth", closed=False)
    b.ring((0.0, 0.0, 1.725), 1.45, 1.37, 0.032, "mkhs_champagne_brass", segs=32, bucket="fine")
    b.cylinder((0.0, 0.0, 1.655), 1.30, 0.028, "mkhs_dark_marble", segs=28, bucket="smooth")
    b.ring((0.0, 0.0, 1.672), 1.16, 1.08, 0.012, "mk_emissive_cyan", segs=28, bucket="raw")

    # Upper fluted stem + Tier-2 upper overflow bowl (Z=2.36..2.66, R=0.82m) + gilded lotus finial!
    b.fluted_cylinder((0.0, 0.0, 2.02), 0.34, 0.24, 0.76, n_flutes=12, flute_depth=0.014, mat="mkhs_marble_pearl_ceramic")
    bowl2 = [(0.22, 2.34), (0.52, 2.42), (0.80, 2.56), (0.84, 2.66), (0.76, 2.66), (0.64, 2.52), (0.26, 2.44)]
    b.lathe(bowl2, segs=28, mat="mkhs_marble_pearl_ceramic", bucket="smooth", closed=False)
    b.ring((0.0, 0.0, 2.665), 0.85, 0.79, 0.026, "mkhs_brushed_gold", segs=28, bucket="fine")
    b.cylinder((0.0, 0.0, 2.595), 0.74, 0.026, "mkhs_dark_marble", segs=24, bucket="smooth")
    b.ring((0.0, 0.0, 2.612), 0.64, 0.58, 0.010, "mk_emissive_cyan", segs=24, bucket="raw")
    finial = [(0.16, 2.60), (0.20, 2.74), (0.10, 2.98), (0.14, 3.16), (0.04, 3.48), (0.01, 3.60)]
    b.lathe(finial, segs=20, mat="mkhs_brushed_gold", bucket="smooth", closed=False)

    # 12 graceful luminous laminar jet arcs springing from brass rim nozzles + 6 Tier-3 uplight emitter turrets!
    for ji in range(12):
        a = 2.0 * math.pi * ji / 12
        ca, sa = math.cos(a), math.sin(a)
        b.cylinder((ca * 2.16, sa * 2.16, 0.62), 0.036, 0.14, "mkhs_champagne_brass", segs=10, bucket="fine")
        b.bezier_hose(
            (ca * 2.16, sa * 2.16, 0.68), (ca * 1.82, sa * 1.82, 1.48),
            (ca * 1.18, sa * 1.18, 1.54), (ca * 0.92, sa * 0.92, 0.58),
            radius=0.018, segs=14, ring_segs=8, mat="mk_emissive_cyan", clamp_mat="mkhs_brushed_gold", n_clamps=0, add_fittings=False,
        )
        if ji % 2 == 0:
            t3.add_holo_projector_emitter_lens(
                b, center=(ca * 1.58, sa * 1.58, 0.565), radius=0.088, height=0.052,
                housing_mat="brass", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_warm",
                palette=_MKHS_T3_PALETTE,
            )
    for ci in range(6):
        a = 2.0 * math.pi * ci / 6 + 0.25
        ca, sa = math.cos(a), math.sin(a)
        b.bezier_hose(
            (ca * 0.78, sa * 0.78, 2.64), (ca * 0.96, sa * 0.96, 2.48),
            (ca * 1.06, sa * 1.06, 2.04), (ca * 1.02, sa * 1.02, 1.66),
            radius=0.015, segs=12, ring_segs=8, mat="mk_emissive_cyan", clamp_mat="mkhs_brushed_gold", n_clamps=0, add_fittings=False,
        )


def build_mkhs_gilded_astrolabe_sculpture_4m(b: HighSocietyMicroBuilder) -> None:
    """2. Tier-3 AAA 4m kinetic gilded-brass Concord civic astrolabe w/ armillary rings, anchor flanges & uplights (ZERO glass)."""
    b.cylinder((0.0, 0.0, 0.08), 1.98, 0.16, "mkhs_travertine_sandstone", segs=24, bucket="heavy")
    b.cylinder((0.0, 0.0, 0.28), 1.62, 0.24, "mkhs_dark_marble", segs=24, bucket="smooth")
    b.ring((0.0, 0.0, 0.405), 1.64, 1.56, 0.025, "mkhs_emissive_champagne_warm", segs=28, bucket="raw")
    b.cylinder((0.0, 0.0, 0.56), 1.24, 0.32, "mkhs_marble_pearl_ceramic", segs=24, bucket="smooth")
    b.ring((0.0, 0.0, 0.73), 1.28, 1.18, 0.036, "mkhs_brushed_gold", segs=28, bucket="fine")
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.0, 0.73), outer_r=0.58, inner_r=0.34, height=0.068,
        bolt_count=12, gusset_count=6, mat="brass", gasket_mat="dark", bolt_mat="chrome",
        palette=_MKHS_T3_PALETTE,
    )
    for ui in range(4):
        ua = ui * math.pi * 0.5
        t3.add_holo_projector_emitter_lens(
            b, center=(math.cos(ua) * 1.44, math.sin(ua) * 1.44, 0.405), radius=0.095, height=0.048,
            housing_mat="brass", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_warm",
            palette=_MKHS_T3_PALETTE,
        )
        t3.add_recessed_hex_bolt_plate(
            b, center=(math.cos(ua) * 1.245, math.sin(ua) * 1.245, 0.56), width=0.36, height=0.18, thick=0.014,
            cols=3, rows=2, bolt_r=0.007, rot=(math.pi * 0.5, 0.0, ua + math.pi * 0.5),
            plate_mat="brass", bolt_mat="chrome", recess_mat="dark", palette=_MKHS_T3_PALETTE,
        )

    cz = 2.56
    for i in range(4):
        a = math.pi * 0.25 + i * math.pi * 0.5
        ca, sa = math.cos(a), math.sin(a)
        t3.add_gusset_bracket_rib(
            b, center=(ca * 1.02, sa * 1.02, 0.74), length=0.26, height=0.32, thick=0.024, flange_w=0.072,
            lightening_holes=2, rot=(0.0, 0.0, a), mat="brass", flange_mat="chrome", bolt_mat="dark",
            palette=_MKHS_T3_PALETTE,
        )
        b.bezier_hose(
            (ca * 1.06, sa * 1.06, 0.72), (ca * 1.38, sa * 1.38, 1.28),
            (ca * 1.48, sa * 1.48, 1.94), (ca * 1.54, sa * 1.54, cz),
            radius=0.068, segs=16, ring_segs=10, mat="mkhs_champagne_brass", clamp_mat="mkhs_brushed_gold", n_clamps=2,
        )
        b.sphere((ca * 1.54, sa * 1.54, cz), 0.10, "mkhs_brushed_gold", u_segs=14, v_segs=10)

    ring_specs = [
        (1.56, 1.44, 0.10, (math.pi * 0.5, 0.0, 0.0), "mkhs_champagne_brass"),
        (1.40, 1.29, 0.085, (math.radians(66.0), math.radians(24.0), math.radians(38.0)), "mkhs_brushed_gold"),
        (1.18, 1.08, 0.075, (math.radians(-52.0), math.radians(40.0), math.radians(-22.0)), "mkhs_champagne_brass"),
        (0.92, 0.84, 0.060, (math.radians(28.0), math.radians(-58.0), math.radians(64.0)), "mkhs_brushed_gold"),
    ]
    for ro, ri, rh, r_rot, rmat in ring_specs:
        b.ring((0.0, 0.0, cz), ro, ri, rh, rmat, segs=36, bucket="mech", rot=r_rot)
        rm = _rot_mat(r_rot)
        for ti in range(12):
            ang = 2.0 * math.pi * ti / 12
            p = Vector((0.0, 0.0, cz)) + (rm @ Vector((math.cos(ang) * ro, math.sin(ang) * ro, 0.0)))
            if ti % 3 == 0:
                b.sphere(tuple(p), 0.055, "mkhs_emissive_holo_gold", u_segs=12, v_segs=8)
            else:
                b.sphere(tuple(p), 0.028, "mkhs_brushed_gold", u_segs=8, v_segs=6)

    # Diagonal celestial polar axis spire + levitating glowing gold core orb + OPAQUE brushed-gold halo (REPLACES clear_glass!)
    axis_dir = Vector((0.42, 0.24, 0.88)).normalized()
    b.tube(tuple(Vector((0.0, 0.0, cz)) - axis_dir * 1.72), tuple(Vector((0.0, 0.0, cz)) + axis_dir * 1.92), 0.026, "mkhs_brushed_gold", segs=12)
    b.sphere((0.0, 0.0, cz), 0.28, "mkhs_emissive_holo_gold", u_segs=20, v_segs=14)
    b.ring((0.0, 0.0, cz), 0.48, 0.43, 0.032, "mkhs_brushed_gold", segs=28, bucket="fine", rot=(0.4, 0.3, 0.0))


def build_mkhs_reflecting_pool_jet_basin_4m(b: HighSocietyMicroBuilder) -> None:
    """3. Tier-3 AAA 4m square dark-marble & travertine reflecting pool w/ coping trims, uplights & laminar arcs (ZERO water/glass)."""
    b.chamfer_box((0.0, 0.0, 0.14), (4.00, 4.00, 0.28), cut=0.06, mat="mkhs_travertine_sandstone", bucket="heavy")
    b.box((0.0, 0.0, 0.24), (3.16, 3.16, 0.28), "mkhs_dark_marble", bucket="smooth")
    for sy in (-1.78, 1.78):
        out_y = 1.0 if sy > 0 else -1.0
        b.chamfer_box((0.0, sy, 0.36), (4.00, 0.44, 0.20), cut=0.025, mat="mkhs_marble_pearl_ceramic", bucket="plate")
        b.box((0.0, sy - out_y * 0.22, 0.34), (3.12, 0.024, 0.028), "mkhs_emissive_champagne_warm", bucket="raw")
        t3.add_architectural_coping_drip_trim(
            b, center=(0.0, sy, 0.465), length=3.40, width=0.44, height=0.032, joints=3,
            coping_mat="hull", trim_mat="brass", drip_mat="dark", cleat_mat="chrome",
            palette=_MKHS_T3_PALETTE,
        )
        t3.add_recessed_hex_bolt_plate(
            b, center=(0.0, sy + out_y * 0.222, 0.22), width=0.46, height=0.18, thick=0.012,
            cols=3, rows=2, bolt_r=0.007, rot=(-out_y * math.pi * 0.5, 0.0, 0.0),
            plate_mat="brass", bolt_mat="chrome", recess_mat="dark", palette=_MKHS_T3_PALETTE,
        )
    for sx in (-1.78, 1.78):
        out_x = 1.0 if sx > 0 else -1.0
        b.chamfer_box((sx, 0.0, 0.36), (0.44, 3.16, 0.20), cut=0.025, mat="mkhs_marble_pearl_ceramic", bucket="plate")
        b.box((sx - out_x * 0.22, 0.0, 0.34), (0.024, 3.12, 0.028), "mkhs_emissive_champagne_warm", bucket="raw")
        t3.add_architectural_coping_drip_trim(
            b, center=(sx, 0.0, 0.465), length=3.12, width=0.44, height=0.032, joints=3,
            rot=(0.0, 0.0, math.pi * 0.5), coping_mat="hull", trim_mat="brass", drip_mat="dark",
            cleat_mat="chrome", palette=_MKHS_T3_PALETTE,
        )
    for sx in (-1.78, 1.78):
        for sy in (-1.78, 1.78):
            b.chamfer_box((sx, sy, 0.466), (0.32, 0.32, 0.016), cut=0.02, mat="mkhs_champagne_brass", bucket="fine")

    # Opaque mirror-dark slate pool plane w/ recessed shimmering cyan overflow slot grates (REPLACES mkhs_fountain_water!)
    b.box((0.0, 0.0, 0.382), (3.12, 3.12, 0.020), "mkhs_dark_marble", bucket="smooth")
    for gy in (-1.44, 1.44):
        t3.add_grated_trench_frame(
            b, center=(0.0, gy, 0.388), length=2.86, width=0.18, depth=0.026, bar_pitch=0.06,
            frame_mat="brass", grate_mat="brass", trough_mat="dark", bolt_mat="chrome",
            palette=_MKHS_T3_PALETTE,
        )
    b.chamfer_box((0.0, 0.0, 0.34), (1.18, 1.18, 0.16), cut=0.14, mat="mkhs_travertine_sandstone", bucket="plate")
    b.chamfer_box((0.0, 0.0, 0.425), (1.06, 1.06, 0.018), cut=0.12, mat="mkhs_champagne_brass", bucket="fine")

    # 5 aligned Tier-3 brass laminar fountain jet emitters shooting glowing cyan-gold arcs (ZERO glass/water!)
    for ji in range(5):
        jx = -1.12 + ji * 0.56
        t3.add_holo_projector_emitter_lens(
            b, center=(jx, -1.32, 0.405), radius=0.075, height=0.056,
            housing_mat="brass", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_warm",
            palette=_MKHS_T3_PALETTE,
        )
        b.bezier_hose(
            (jx, -1.32, 0.46), (jx * 0.75, -0.82, 1.02), (jx * 0.42, -0.18, 1.02), (jx * 0.30, 0.42, 0.40),
            radius=0.017, segs=14, ring_segs=8, mat="mk_emissive_cyan", clamp_mat="mkhs_brushed_gold", n_clamps=0, add_fittings=False,
        )


def build_mkhs_sculpted_olive_tree_planter_3m(b: HighSocietyMicroBuilder) -> None:
    """4. Tier-3 AAA Monumental 3m fluted travertine & gilded-brass plaza planter w/ gnarled Mediterranean olive tree."""
    # Stepped Nero Marquina recessed plinth w/ warm cove under-glow, radial brass anchor escutcheons & leveling shoes (Z=0..0.14)
    b.cylinder((0.0, 0.0, 0.06), 1.38, 0.12, "mkhs_dark_marble", segs=32, bucket="heavy")
    b.ring((0.0, 0.0, 0.13), 1.32, 1.24, 0.025, "mkhs_emissive_champagne_warm", segs=32, bucket="raw")
    for mi in range(16):
        ma = 2.0 * math.pi * mi / 16.0
        b.box((math.cos(ma) * 1.32, math.sin(ma) * 1.32, 0.13), (0.026, 0.016, 0.028), "mkhs_brushed_gold", bucket="fine", rot=(0.0, 0.0, ma))
    # 8 radial chamfered brass foundation escutcheon plates + Art-Deco vertical gilded pilaster gussets!
    for ai in range(8):
        aa = 2.0 * math.pi * ai / 8.0
        ca, sa = math.cos(aa), math.sin(aa)
        t3.add_recessed_hex_bolt_plate(
            b, center=(ca * 1.385, sa * 1.385, 0.06), width=0.22, height=0.088, thick=0.012,
            cols=2, rows=1, bolt_r=0.006, rot=(math.pi * 0.5, 0.0, aa + math.pi * 0.5),
            plate_mat="brass", bolt_mat="chrome", recess_mat="dark", palette=_MKHS_T3_PALETTE,
        )
        t3.add_gusset_bracket_rib(
            b, center=(ca * 1.18, sa * 1.18, 0.16), length=0.20, height=0.72, thick=0.024, flange_w=0.066,
            lightening_holes=2, rot=(0.0, 0.0, aa), mat="brass", flange_mat="chrome", bolt_mat="dark",
            palette=_MKHS_T3_PALETTE,
        )
    # Grand 24-flute travertine planter vessel w/ double-stepped Carrara coping collar & brass expansion clasps!
    b.fluted_cylinder((0.0, 0.0, 0.56), 1.18, 1.38, 0.86, n_flutes=24, flute_depth=0.028, mat="mkhs_travertine_sandstone")
    b.ring((0.0, 0.0, 1.00), 1.44, 1.16, 0.095, "mkhs_marble_pearl_ceramic", segs=36, bucket="mech")
    b.ring((0.0, 0.0, 1.055), 1.40, 1.22, 0.026, "mkhs_champagne_brass", segs=36, bucket="fine")
    b.ring((0.0, 0.0, 0.94), 1.41, 1.35, 0.036, "mkhs_champagne_brass", segs=36, bucket="fine")
    b.ring((0.0, 0.0, 0.22), 1.24, 1.17, 0.040, "mkhs_champagne_brass", segs=36, bucket="fine")
    # 8 brass coping seam clasps + recessed bronze root-aeration louvers on alternating faces
    for ci in range(8):
        ca = 2.0 * math.pi * ci / 8.0 + math.pi / 8.0
        b.chamfer_box((math.cos(ca) * 1.31, math.sin(ca) * 1.31, 1.005), (0.28, 0.065, 0.105), cut=0.008, mat="mkhs_brushed_gold", bucket="fine", rot=(0.0, 0.0, ca))
        b.hex_bolt((math.cos(ca) * 1.448, math.sin(ca) * 1.448, 1.005), rot=(0.0, math.pi * 0.5, ca), radius=0.009, height=0.007, mat="mk_chrome", washer=False)
        if ci % 2 == 0:
            t3.add_angled_louver_vent_grille(
                b, center=(math.cos(ca) * 1.29, math.sin(ca) * 1.29, 0.56), width=0.28, height=0.22, depth=0.036,
                blade_count=6, angle_deg=24.0, rot=(0.0, 0.0, ca + math.pi * 0.5),
                frame_mat="brass", blade_mat="chrome", plenum_mat="dark", bolt_mat="chrome",
                palette=_MKHS_T3_PALETTE,
            )
    # 6 flush gilded landscape canopy-uplight emitter turrets tucked around the planter soil rim!
    for ui in range(6):
        ua = 2.0 * math.pi * ui / 6.0 + 0.26
        t3.add_holo_projector_emitter_lens(
            b, center=(math.cos(ua) * 0.98, math.sin(ua) * 0.98, 0.96), radius=0.068, height=0.058,
            housing_mat="brass", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_warm",
            palette=_MKHS_T3_PALETTE,
        )
    # Dark garden mulch mound + 22 smooth decorative Carrara & travertine river pebbles
    b.sphere((0.0, 0.0, 0.90), (1.16, 1.16, 0.14), "mkhs_soil_mulch", u_segs=24, v_segs=12)
    for pi in range(22):
        a = 2.0 * math.pi * pi / 22.0 + (pi % 3) * 0.12
        r = 0.38 + 0.54 * ((pi % 4) / 3.0)
        pmat = "mkhs_marble_pearl_ceramic" if pi % 3 != 0 else "mkhs_travertine_sandstone"
        b.sphere((math.cos(a) * r, math.sin(a) * r, 0.99 + 0.02 * (1.0 - r / 1.1)), (0.082, 0.064, 0.040), pmat, u_segs=10, v_segs=6)

    # Organic gnarly multi-trunk Mediterranean olive tree w/ flared surface roots sweeping from Z=0.92 up to Z=3.45!
    for rbi in range(6):
        ra = 2.0 * math.pi * rbi / 6.0 + 0.25
        b.tapered_branch_sweep(
            [Vector((math.cos(ra) * 0.08, math.sin(ra) * 0.08, 1.18)),
             Vector((math.cos(ra) * 0.26, math.sin(ra) * 0.26, 1.00)),
             Vector((math.cos(ra) * 0.44, math.sin(ra) * 0.44, 0.95))],
            [0.082, 0.056, 0.022], ring_segs=8, mat="mkhs_olive_bark", gnarl=0.08, seed=rbi * 1.3,
        )
    trunk_pts = [
        Vector((0.0, 0.0, 0.90)), Vector((0.08, -0.05, 1.32)), Vector((-0.06, 0.06, 1.72)),
        Vector((0.04, 0.02, 2.08)), Vector((0.0, 0.0, 2.34)),
    ]
    b.tapered_branch_sweep(trunk_pts, [0.22, 0.16, 0.14, 0.11, 0.08], ring_segs=14, mat="mkhs_olive_bark", gnarl=0.14, seed=1.1)

    # 8 primary gnarled limbs spreading into a sculptural dome crown, clothed in ~670 3D silvery-sage olive leaves!
    limb_specs = [
        (0.0,   0.92, 2.86, 0.075),
        (0.78,  1.04, 2.74, 0.070),
        (1.57,  0.88, 2.98, 0.068),
        (2.36,  1.06, 2.68, 0.072),
        (3.14,  0.96, 2.92, 0.066),
        (3.92,  0.86, 2.82, 0.068),
        (4.71,  0.98, 2.94, 0.066),
        (5.52,  0.66, 3.24, 0.060),
    ]
    for li, (az, rad, top_z, r0) in enumerate(limb_specs):
        ca, sa = math.cos(az), math.sin(az)
        start = Vector((ca * 0.05, sa * 0.05, 1.88 + (li % 3) * 0.16))
        mid = Vector((ca * rad * 0.56, sa * rad * 0.56, (start.z + top_z) * 0.52 + 0.12))
        tip = Vector((ca * rad, sa * rad, top_z))
        b.tapered_branch_sweep([start, mid, tip], [r0, r0 * 0.58, 0.018], ring_segs=8, mat="mkhs_olive_bark", gnarl=0.08, seed=li * 1.7)
        for sub_i, anchor in enumerate((mid.lerp(tip, 0.45), tip)):
            for twig_s in (-1.0, 1.0):
                t_az = az + twig_s * 0.58
                twig_tip = anchor + Vector((math.cos(t_az) * 0.34, math.sin(t_az) * 0.34, 0.22 - sub_i * 0.05))
                b.tapered_branch_sweep([anchor, twig_tip], [0.022, 0.008], ring_segs=6, mat="mkhs_olive_bark", gnarl=0.04)
                for k in range(21):
                    la = t_az + (k - 10.0) * 0.40
                    lp = anchor.lerp(twig_tip, 0.18 + 0.82 * ((k % 6) / 5.0))
                    ldir = (math.cos(la), math.sin(la), 0.20 + 0.46 * math.sin(k * 1.1))
                    b.sculpted_leaf(tuple(lp), ldir, length=0.23, width=0.080, arch=0.040, fold_v=0.011, roll_rad=(k % 3 - 1) * 0.35, mat="mkhs_foliage_olive")


def build_mkhs_curved_brass_glass_balustrade_4m(b: HighSocietyMicroBuilder) -> None:
    """5. Tier-3 AAA Sweeping 4m curved Concord luxury balustrade w/ marble curb, fluted brass spindles & Art-Deco fretwork (100% opaque Nanite, ZERO glass!)."""
    # Circular arc centered at (0, +4.40, 0) with radius 4.55m sweeping -25.2 deg .. +25.2 deg (~4.06m chord along X!)
    arc_c = (0.0, 4.40, 0.0)
    r_mid = 4.55
    ang0, ang1 = -25.2, 25.2
    # Curved stepped travertine & Nero Marquina floor curb w/ recessed warm-gold cove & brass drip channel (Z=0..0.21)
    curb_prof = [
        (r_mid - 0.22, 0.0), (r_mid + 0.22, 0.0),
        (r_mid + 0.22, 0.06), (r_mid + 0.18, 0.09),
        (r_mid + 0.18, 0.16), (r_mid - 0.18, 0.16),
        (r_mid - 0.18, 0.09), (r_mid - 0.22, 0.06),
    ]
    b.arc_extrude_profile(curb_prof, ang0, ang1, segs_arc=36, center=arc_c, mat="mkhs_travertine_sandstone", bucket="smooth")
    toe_led = [(r_mid - 0.205, 0.065), (r_mid - 0.185, 0.065), (r_mid - 0.185, 0.085), (r_mid - 0.205, 0.085)]
    b.arc_extrude_profile(toe_led, ang0 + 0.8, ang1 - 0.8, segs_arc=36, center=arc_c, mat="mkhs_emissive_champagne_warm", bucket="raw")
    inlay_prof = [(r_mid - 0.095, 0.155), (r_mid + 0.095, 0.155), (r_mid + 0.085, 0.215), (r_mid - 0.085, 0.215)]
    b.arc_extrude_profile(inlay_prof, ang0, ang1, segs_arc=36, center=arc_c, mat="mkhs_champagne_brass", bucket="smooth")
    # Lower sculpted Nero Marquina marble wainscot dado rail + upper/lower champagne-brass transoms (REPLACES mkhs_clear_glass!)
    dado_prof = [(r_mid - 0.056, 0.21), (r_mid + 0.056, 0.21), (r_mid + 0.046, 0.36), (r_mid - 0.046, 0.36)]
    b.arc_extrude_profile(dado_prof, ang0 + 0.6, ang1 - 0.6, segs_arc=36, center=arc_c, mat="mkhs_dark_marble", bucket="smooth")
    for tz in (0.375, 0.995):
        t_prof = [(r_mid - 0.040, tz - 0.018), (r_mid + 0.040, tz - 0.018), (r_mid + 0.040, tz + 0.018), (r_mid - 0.040, tz + 0.018)]
        b.arc_extrude_profile(t_prof, ang0 + 0.6, ang1 - 0.6, segs_arc=36, center=arc_c, mat="mkhs_champagne_brass", bucket="smooth")
    # Continuous curved walnut-and-brass architectural handrail + warm LED underside ribbon (Z=1.08..1.175)!
    rail_prof = [(r_mid - 0.055, 1.09), (r_mid + 0.055, 1.09), (r_mid + 0.068, 1.14), (r_mid, 1.175), (r_mid - 0.068, 1.14)]
    b.arc_extrude_profile(rail_prof, ang0, ang1, segs_arc=36, center=arc_c, mat="mkhs_walnut_timber", bucket="smooth")
    led_prof = [(r_mid - 0.020, 1.068), (r_mid + 0.020, 1.068), (r_mid + 0.020, 1.090), (r_mid - 0.020, 1.090)]
    b.arc_extrude_profile(led_prof, ang0 + 0.5, ang1 - 0.5, segs_arc=36, center=arc_c, mat="mkhs_emissive_champagne_warm", bucket="raw")

    # 28 OPAQUE sculpted vertical tapered champagne-brass balusters w/ lathe-turned gold waist collars + 4 Art-Deco fretwork rings!
    for bay in range(4):
        ba0 = ang0 + (ang1 - ang0) * (bay / 4.0)
        ba1 = ang0 + (ang1 - ang0) * ((bay + 1) / 4.0)
        ba_mid = math.radians(0.5 * (ba0 + ba1))
        mx, my = math.sin(ba_mid) * r_mid, 4.40 - math.cos(ba_mid) * r_mid
        # Centered Concord Art-Deco interlocking brushed-gold medallion fretwork ring per curved bay
        b.push_xform(Matrix.Translation(Vector((mx, my, 0.685))) @ Matrix.Rotation(ba_mid, 4, "Z"))
        b.ring((0.0, 0.0, 0.0), 0.255, 0.215, 0.036, "mkhs_brushed_gold", segs=28, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((0.0, 0.0, 0.0), 0.145, 0.115, 0.028, "mkhs_champagne_brass", segs=24, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        b.cylinder((0.0, 0.0, 0.0), 0.048, 0.046, "mkhs_dark_marble", segs=16, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((0.0, 0.0, 0.0), 0.056, 0.036, 0.052, "mkhs_emissive_holo_gold", segs=16, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
        for rx_s in (-0.23, 0.23):
            b.box((rx_s, 0.0, 0.0), (0.06, 0.032, 0.024), "mkhs_champagne_brass", bucket="fine")
        b.pop_xform()
        # 6 sculpted balusters flanking the bay medallion
        for si in range(1, 7):
            sa = math.radians(ba0 + (ba1 - ba0) * (si / 7.0))
            sx, sy = math.sin(sa) * r_mid, 4.40 - math.cos(sa) * r_mid
            bal_prof = [
                (0.018, 0.37), (0.018, 0.41), (0.011, 0.46), (0.011, 0.64),
                (0.022, 0.685), (0.011, 0.73), (0.011, 0.91), (0.018, 0.96), (0.018, 1.00),
            ]
            b.lathe(bal_prof, center=(sx, sy, 0.0), segs=12, mat="mkhs_champagne_brass", bucket="smooth", closed=False)
            b.ring((sx, sy, 0.685), 0.025, 0.018, 0.016, "mkhs_brushed_gold", segs=12, bucket="fine")

    # 5 sculpted tapered champagne-brass balustrade stanchion posts w/ machined anchor flanges, gussets & gold hardware!
    for pi in range(5):
        a = math.radians(ang0 + (ang1 - ang0) * (pi / 4.0))
        px = math.sin(a) * r_mid
        py = 4.40 - math.cos(a) * r_mid
        b.push_xform(Matrix.Translation(Vector((px, py, 0.16))) @ Matrix.Rotation(a, 4, "Z"))
        b.chamfer_box((0.0, 0.0, 0.03), (0.16, 0.16, 0.06), cut=0.02, mat="mkhs_dark_marble", bucket="mech")
        t3.add_machined_anchor_flange(
            b, center=(0.0, 0.0, 0.058), outer_r=0.072, inner_r=0.038, height=0.036,
            bolt_count=6, gusset_count=0, mat="brass", gasket_mat="dark", bolt_mat="chrome",
            palette=_MKHS_T3_PALETTE,
        )
        b.chamfer_box((0.0, 0.0, 0.49), (0.056, 0.092, 0.88), cut=0.012, mat="mkhs_champagne_brass", bucket="plate")
        b.chamfer_box((0.0, 0.0, 0.92), (0.078, 0.125, 0.036), cut=0.008, mat="mkhs_brushed_gold", bucket="fine")
        # Front & rear Art-Deco base fin gussets on each stanchion
        for sy_g, rz_g in ((-0.044, -math.pi * 0.5), (0.044, math.pi * 0.5)):
            t3.add_gusset_bracket_rib(
                b, center=(0.0, sy_g, 0.065), length=0.095, height=0.18, thick=0.016, flange_w=0.040,
                lightening_holes=1, rot=(0.0, 0.0, rz_g), mat="brass", flange_mat="chrome", bolt_mat="dark",
                palette=_MKHS_T3_PALETTE,
            )
        for cz in (0.24, 0.52, 0.82):
            b.cylinder((0.0, 0.0, cz), 0.026, 0.13, "mkhs_brushed_gold", segs=14, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
            for sx_b in (-0.066, 0.066):
                b.hex_bolt((sx_b, 0.0, cz), rot=(0.0, math.pi * 0.5 if sx_b > 0 else -math.pi * 0.5, 0.0), radius=0.008, height=0.006, mat="mk_chrome", washer=False)
        b.pop_xform()
    # End-cap recessed brass splice anchor plates on curb ends (width along Z=0.11 so z_min stays exact 0.000!)
    for end_ang in (ang0, ang1):
        ea = math.radians(end_ang)
        ex, ey = math.sin(ea) * r_mid, 4.40 - math.cos(ea) * r_mid
        side_s = 1.0 if end_ang > 0 else -1.0
        t3.add_recessed_hex_bolt_plate(
            b, center=(ex, ey, 0.082), width=0.11, height=0.26, thick=0.010,
            cols=2, rows=2, bolt_r=0.0055, rot=(0.0, side_s * math.pi * 0.5, ea),
            plate_mat="brass", bolt_mat="chrome", recess_mat="dark", palette=_MKHS_T3_PALETTE,
        )


def build_mkhs_floating_glass_stair_flight_4m(b: HighSocietyMicroBuilder) -> None:
    """6. Tier-3 AAA 4m floating luxury stair flight w/ twin brass stringers, backlit Carrara treads & brass spindles (ZERO glass)."""
    b.chamfer_box((-1.86, 0.0, 0.06), (0.48, 2.16, 0.12), cut=0.025, mat="mkhs_dark_marble", bucket="heavy")
    b.chamfer_box((1.88, 0.0, 3.04), (0.46, 2.16, 0.24), cut=0.025, mat="mkhs_dark_marble", bucket="heavy")

    # Twin sweeping structural champagne-brass & dark-marble central spine stringers w/ bolted gussets & rivet seams!
    for sy in (-0.54, 0.54):
        b.beam((-1.80, sy, 0.10), (1.84, sy, 2.98), 0.12, 0.24, "mkhs_dark_marble", bucket="heavy")
        b.beam((-1.80, sy, 0.02), (1.84, sy, 2.90), 0.135, 0.045, "mkhs_champagne_brass", bucket="mech")
        t3.add_gusset_bracket_rib(
            b, center=(-1.64, sy, 0.12), length=0.26, height=0.22, thick=0.022, flange_w=0.064,
            lightening_holes=1, mat="brass", flange_mat="chrome", bolt_mat="dark", palette=_MKHS_T3_PALETTE,
        )
        t3.add_rivet_seam_strip(
            b, p0=(-1.72, sy + (0.064 if sy > 0 else -0.064), 0.14),
            p1=(1.76, sy + (0.064 if sy > 0 else -0.064), 2.92),
            width=0.042, thick=0.008, pitch=0.26, rivet_r=0.005,
            up=(0.0, 1.0 if sy > 0 else -1.0, 0.0), strip_mat="brass", groove_mat="dark", rivet_mat="chrome",
            palette=_MKHS_T3_PALETTE,
        )

    # 14 cantilevered floating honed Carrara marble treads w/ inlaid dark-marble runners & brass nosings (REPLACES clear_glass!)
    n_steps = 14
    for si in range(n_steps):
        t = (si + 0.5) / n_steps
        sx = -1.78 + t * 3.56
        sz = 0.14 + t * 2.94
        b.chamfer_box((sx, 0.0, sz), (0.32, 2.02, 0.068), cut=0.012, mat="mkhs_marble_pearl_ceramic", bucket="plate")
        b.chamfer_box((sx, 0.0, sz + 0.039), (0.26, 1.90, 0.012), cut=0.006, mat="mkhs_travertine_sandstone", bucket="fine")
        b.box((sx - 0.155, 0.0, sz + 0.032), (0.018, 1.98, 0.024), "mkhs_brushed_gold", bucket="fine")
        b.box((sx - 0.12, 0.0, sz - 0.040), (0.04, 1.88, 0.016), "mkhs_emissive_champagne_warm", bucket="raw")

    # Twin flanking OPAQUE Concord Art-Deco fluted champagne-brass balustrade ribbons & walnut handrails (REPLACES clear_glass!)
    for sy in (-1.04, 1.04):
        b.beam((-1.84, sy, 1.14), (1.88, sy, 4.04), 0.082, 0.056, "mkhs_walnut_timber", bucket="plate")
        b.beam((-1.84, sy, 1.10), (1.88, sy, 4.00), 0.034, 0.022, "mkhs_champagne_brass", bucket="fine")
        # 3 continuous sloped tension-brass balustrade rails + 13 vertical fluted brass balusters!
        for dz in (0.28, 0.54, 0.80):
            b.tube((-1.82, sy, 0.18 + dz), (1.86, sy, 3.08 + dz), 0.012 if dz == 0.54 else 0.009, "mkhs_brushed_gold", segs=10)
        for bi in range(13):
            bt = bi / 12.0
            bx = -1.76 + bt * 3.52
            bz = 0.20 + bt * 2.88
            b.cylinder((bx, sy, bz + 0.44), 0.011, 0.88, "mkhs_champagne_brass", segs=10, bucket="smooth")
            b.ring((bx, sy, bz + 0.46), 0.019, 0.011, 0.018, "mkhs_brushed_gold", segs=10, bucket="fine")
        for pi in range(5):
            pt = pi / 4.0
            px = -1.72 + pt * 3.44
            pz = 0.22 + pt * 2.86
            t3.add_machined_anchor_flange(
                b, center=(px, sy, pz - 0.06), outer_r=0.056, inner_r=0.026, height=0.032,
                bolt_count=4, gusset_count=0, mat="brass", gasket_mat="dark", bolt_mat="chrome",
                palette=_MKHS_T3_PALETTE,
            )
            b.tube((px, sy, pz - 0.06), (px, sy, pz + 0.96), 0.024, "mkhs_champagne_brass", segs=12)
            b.cylinder((px, sy, pz + 0.30), 0.032, 0.06, "mkhs_brushed_gold", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))


def build_mkhs_ornate_halo_chandelier_4m(b: HighSocietyMicroBuilder) -> None:
    """7. Tier-3 AAA 4m multi-tier Concord ballroom halo chandelier w/ glowing alabaster prisms & gilded rings (ZERO glass)."""
    b.cylinder((0.0, 0.0, 2.13), 0.72, 0.10, "mkhs_marble_pearl_ceramic", segs=28, bucket="smooth")
    b.ring((0.0, 0.0, 2.07), 0.75, 0.64, 0.04, "mkhs_brushed_gold", segs=28, bucket="mech")
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.0, 2.06), outer_r=0.38, inner_r=0.18, height=0.052,
        bolt_count=8, gusset_count=4, rot=(math.pi, 0.0, 0.0), mat="brass", gasket_mat="dark", bolt_mat="chrome",
        palette=_MKHS_T3_PALETTE,
    )
    for li in range(4):
        la = li * math.pi * 0.5
        t3.add_holo_projector_emitter_lens(
            b, center=(math.cos(la) * 0.48, math.sin(la) * 0.48, 2.07), radius=0.068, height=0.036,
            rot=(math.pi, 0.0, 0.0), housing_mat="brass", baffle_mat="dark", ring_mat="chrome",
            emitter_mat="emi_warm", palette=_MKHS_T3_PALETTE,
        )

    tiers = [
        (1.94, 1.28, 24, 0.24, 0.0),
        (1.32, 0.76, 16, 0.28, 0.20),
        (0.74, 0.34, 10, 0.32, 0.0),
    ]
    for rad, rz, n_crystals, cry_h, yaw_off in tiers:
        b.ring((0.0, 0.0, rz), rad + 0.055, rad - 0.035, 0.095, "mkhs_champagne_brass", segs=40, bucket="mech")
        b.ring((0.0, 0.0, rz - 0.048), rad + 0.028, rad - 0.022, 0.026, "mkhs_emissive_champagne_warm", segs=40, bucket="raw")
        for wi in range(4):
            wa = yaw_off + wi * math.pi * 0.5 + 0.39
            b.tube((math.cos(wa) * 0.54, math.sin(wa) * 0.54, 2.08), (math.cos(wa) * rad, math.sin(wa) * rad, rz + 0.04), 0.008, "mkhs_brushed_gold", segs=6)
        # Faceted OPAQUE glowing alabaster & gilded brass prism drop-rods (REPLACES mkhs_clear_glass!)
        for ci in range(n_crystals):
            ca = yaw_off + 2.0 * math.pi * ci / n_crystals
            cx, cy = math.cos(ca) * rad, math.sin(ca) * rad
            rod_mat = "mkhs_marble_pearl_ceramic" if ci % 2 == 0 else "mkhs_emissive_champagne_warm"
            b.cylinder((cx, cy, rz - cry_h * 0.55), 0.024, cry_h, rod_mat, segs=6, bucket="fine", r_top=0.018)
            b.cylinder((cx, cy, rz - 0.04), 0.028, 0.032, "mkhs_brushed_gold", segs=8, bucket="fine")
            b.sphere((cx, cy, rz - cry_h * 1.06), 0.018, "mkhs_emissive_champagne_warm", u_segs=8, v_segs=6)

    b.tube((0.0, 0.0, 2.08), (0.0, 0.0, 0.24), 0.018, "mkhs_brushed_gold", segs=10)
    for si, sz in enumerate((1.54, 1.04, 0.56, 0.18)):
        sr = 0.16 - si * 0.032
        b.sphere((0.0, 0.0, sz), (sr, sr, sr * 1.45), "mkhs_brushed_gold" if si % 2 == 0 else "mkhs_emissive_champagne_warm", u_segs=14, v_segs=10)
        b.ring((0.0, 0.0, sz), sr * 1.18, sr * 1.02, 0.018, "mkhs_champagne_brass", segs=18, bucket="fine")


def build_mkhs_fluted_travertine_column_6m(b: HighSocietyMicroBuilder) -> None:
    """8. Tier-3 AAA 6m Neo-Classical Concord fluted travertine column w/ brass volutes, anchor plates & coping."""
    b.chamfer_box((0.0, 0.0, 0.14), (1.42, 1.42, 0.28), cut=0.28, mat="mkhs_dark_marble", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.44), (1.18, 1.18, 0.32), cut=0.22, mat="mkhs_marble_pearl_ceramic", bucket="plate")
    for ai in range(4):
        aa = ai * math.pi * 0.5
        t3.add_recessed_hex_bolt_plate(
            b, center=(math.cos(aa) * 0.708, math.sin(aa) * 0.708, 0.14), width=0.46, height=0.16, thick=0.012,
            cols=3, rows=2, bolt_r=0.007, rot=(math.pi * 0.5, 0.0, aa + math.pi * 0.5),
            plate_mat="brass", bolt_mat="chrome", recess_mat="dark", palette=_MKHS_T3_PALETTE,
        )
    b.lathe([(0.56, 0.60), (0.60, 0.68), (0.50, 0.78), (0.54, 0.86), (0.46, 0.94)], segs=28, mat="mkhs_champagne_brass", bucket="smooth", closed=False)
    b.ring((0.0, 0.0, 0.605), 0.58, 0.52, 0.025, "mkhs_emissive_champagne_warm", segs=28, bucket="raw")
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.0, 0.92), outer_r=0.52, inner_r=0.42, height=0.056,
        bolt_count=12, gusset_count=0, mat="brass", gasket_mat="dark", bolt_mat="chrome",
        palette=_MKHS_T3_PALETTE,
    )

    b.fluted_cylinder((0.0, 0.0, 2.98), 0.45, 0.39, 4.12, n_flutes=16, flute_depth=0.024, z_segs=8, mat="mkhs_travertine_sandstone")
    for ri in range(4):
        a = ri * math.pi * 0.5
        ca, sa = math.cos(a), math.sin(a)
        b.tube((ca * 0.44, sa * 0.44, 0.96), (ca * 0.39, sa * 0.39, 5.00), 0.018, "mkhs_brushed_gold", segs=8)
        t3.add_rivet_seam_strip(
            b, p0=(ca * 0.445, sa * 0.445, 1.04), p1=(ca * 0.395, sa * 0.395, 4.92),
            width=0.044, thick=0.008, pitch=0.28, rivet_r=0.005,
            up=(ca, sa, 0.0), strip_mat="brass", groove_mat="dark", rivet_mat="chrome",
            palette=_MKHS_T3_PALETTE,
        )
    for bz, br in ((2.18, 0.435), (3.82, 0.41)):
        b.ring((0.0, 0.0, bz), br + 0.04, br - 0.01, 0.065, "mkhs_champagne_brass", segs=28, bucket="mech")
        b.ring((0.0, 0.0, bz + 0.042), br + 0.02, br - 0.01, 0.022, "mkhs_emissive_champagne_warm", segs=28, bucket="raw")

    cap_prof = [(0.39, 5.02), (0.44, 5.14), (0.48, 5.32), (0.58, 5.56), (0.64, 5.68)]
    b.lathe(cap_prof, segs=28, mat="mkhs_champagne_brass", bucket="smooth", closed=False)
    for pi in range(8):
        a = 2.0 * math.pi * pi / 8
        t3.add_gusset_bracket_rib(
            b, center=(math.cos(a) * 0.44, math.sin(a) * 0.44, 5.14), length=0.22, height=0.52, thick=0.022, flange_w=0.058,
            lightening_holes=2, rot=(0.0, 0.0, a), mat="brass", flange_mat="chrome", bolt_mat="dark",
            palette=_MKHS_T3_PALETTE,
        )
    b.chamfer_box((0.0, 0.0, 5.84), (1.44, 1.44, 0.32), cut=0.22, mat="mkhs_marble_pearl_ceramic", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 5.69), (1.36, 1.36, 0.04), cut=0.20, mat="mkhs_emissive_champagne_warm", bucket="raw")


# ===========================================================================
# GROUP 2 — LUXURY LOUNGE & HOSPITALITY FURNITURE (Parts 9 - 16)
# ===========================================================================

def build_mkhs_curved_velvet_lounge_sofa_4m(b: HighSocietyMicroBuilder) -> None:
    """9. Tier-3 AAA 4m curved emerald-velvet sky-lounge sofa w/ tufted pillows & brass end-ledges (SmartObject parity, ZERO glass)."""
    r_mid = 2.55
    ang0, ang1 = -47.0, 47.0
    rot_open = (0.0, 0.0, math.pi)
    arc_c2 = (0.0, -2.15, 0.0)
    plinth_p = [(r_mid - 0.42, 0.0), (r_mid + 0.42, 0.0), (r_mid + 0.44, 0.14), (r_mid - 0.44, 0.14)]
    b.arc_extrude_profile(plinth_p, ang0, ang1, segs_arc=26, center=arc_c2, rot=rot_open, mat="mkhs_champagne_brass", bucket="smooth")
    glow_p = [(r_mid - 0.45, 0.01), (r_mid - 0.41, 0.01), (r_mid - 0.41, 0.045), (r_mid - 0.45, 0.045)]
    b.arc_extrude_profile(glow_p, ang0 + 2.0, ang1 - 2.0, segs_arc=24, center=arc_c2, rot=rot_open, mat="mkhs_emissive_champagne_warm", bucket="raw")
    shell_p = [(r_mid + 0.34, 0.14), (r_mid + 0.48, 0.14), (r_mid + 0.50, 0.88), (r_mid + 0.36, 0.88)]
    b.arc_extrude_profile(shell_p, ang0, ang1, segs_arc=26, center=arc_c2, rot=rot_open, mat="mkhs_walnut_timber", bucket="smooth")
    seat_p = [(r_mid - 0.46, 0.14), (r_mid + 0.36, 0.14), (r_mid + 0.36, 0.46), (r_mid - 0.42, 0.46), (r_mid - 0.48, 0.32)]
    b.arc_extrude_profile(seat_p, ang0 + 4.0, ang1 - 4.0, segs_arc=26, center=arc_c2, rot=rot_open, mat="mkhs_velvet_fabric_emerald", bucket="smooth")
    back_p = [(r_mid + 0.14, 0.44), (r_mid + 0.37, 0.44), (r_mid + 0.37, 0.90), (r_mid + 0.24, 0.94), (r_mid + 0.12, 0.80)]
    b.arc_extrude_profile(back_p, ang0 + 4.0, ang1 - 4.0, segs_arc=26, center=arc_c2, rot=rot_open, mat="mkhs_velvet_fabric_emerald", bucket="smooth")

    # 5 Tier-3 tufted contrast cream & burgundy velvet throw pillows arranged along the inner curve!
    for pi in range(5):
        a = math.radians(-34.0 + pi * 17.0)
        px = -math.sin(a) * (r_mid + 0.04)
        py = math.cos(a) * (r_mid + 0.04) - 2.15
        pmat = "mkhs_velvet_fabric_cream" if pi % 2 == 0 else "mkhs_velvet_fabric_burgundy"
        t3.add_tufted_bolster_cushion(
            b, center=(px, py, 0.64), width=0.44, depth=0.34, thick=0.12, bolster_h=0.012,
            tufts_x=2, tufts_y=1, rot=(math.radians(72.0), 0.0, a), cushion_mat=pmat,
            welt_mat="brass", button_mat="chrome", palette=_MKHS_T3_PALETTE,
        )
    # Integrated Carrara marble & brass cocktail side-table end-caps w/ recessed brass nameplate medallions + gilded chalices!
    for end_a in (math.radians(-46.0), math.radians(46.0)):
        ex = -math.sin(end_a) * r_mid
        ey = math.cos(end_a) * r_mid - 2.15
        b.chamfer_box((ex, ey, 0.34), (0.48, 0.72, 0.42), cut=0.05, mat="mkhs_marble_pearl_ceramic", bucket="plate", rot=(0.0, 0.0, end_a))
        b.chamfer_box((ex, ey, 0.56), (0.50, 0.74, 0.025), cut=0.05, mat="mkhs_champagne_brass", bucket="fine", rot=(0.0, 0.0, end_a))
        t3.add_recessed_hex_bolt_plate(
            b, center=(ex, ey, 0.34), width=0.22, height=0.16, thick=0.010,
            cols=2, rows=2, bolt_r=0.005, rot=(math.pi * 0.5, 0.0, end_a),
            plate_mat="brass", bolt_mat="chrome", recess_mat="dark", palette=_MKHS_T3_PALETTE,
        )
        b.champagne_flute((ex, ey, 0.575), height=0.20)
    for ri in range(13):
        a = math.radians(-42.0 + ri * 7.0)
        rx = -math.sin(a) * (r_mid + 0.51)
        ry = math.cos(a) * (r_mid + 0.51) - 2.15
        b.cylinder((rx, ry, 0.52), 0.018, 0.72, "mkhs_champagne_brass", segs=10, bucket="smooth")


def build_mkhs_marble_brass_coffee_table_2m(b: HighSocietyMicroBuilder) -> None:
    """10. Tier-3 AAA 2m oval Carrara marble & fluted-brass luxury coffee table w/ Fresnel lantern & valet tray (ZERO glass)."""
    for sx in (-0.54, 0.54):
        b.cylinder((sx, 0.0, 0.025), 0.32, 0.05, "mkhs_dark_marble", segs=24, bucket="heavy")
        t3.add_machined_anchor_flange(
            b, center=(sx, 0.0, 0.050), outer_r=0.26, inner_r=0.18, height=0.036,
            bolt_count=8, gusset_count=0, mat="brass", gasket_mat="dark", bolt_mat="chrome",
            palette=_MKHS_T3_PALETTE,
        )
        b.fluted_cylinder((sx, 0.0, 0.24), 0.24, 0.22, 0.40, n_flutes=14, flute_depth=0.016, mat="mkhs_champagne_brass")
        b.ring((sx, 0.0, 0.44), 0.26, 0.20, 0.025, "mkhs_brushed_gold", segs=24, bucket="fine")
        for sy_g, rz_g in ((-0.20, -math.pi * 0.5), (0.20, math.pi * 0.5)):
            t3.add_gusset_bracket_rib(
                b, center=(sx, sy_g, 0.30), length=0.14, height=0.14, thick=0.014, flange_w=0.042,
                lightening_holes=1, rot=(0.0, 0.0, rz_g), mat="brass", flange_mat="chrome", bolt_mat="dark",
                palette=_MKHS_T3_PALETTE,
            )
    b.chamfer_box((0.0, 0.0, 0.14), (1.16, 0.42, 0.045), cut=0.06, mat="mkhs_walnut_timber", bucket="plate")
    t3.add_recessed_drawer_pull_front(
        b, center=(0.0, -0.212, 0.14), width=0.54, height=0.042, thick=0.014,
        front_mat="wood", recess_mat="dark", pull_mat="brass", trim_mat="chrome",
        palette=_MKHS_T3_PALETTE,
    )

    pts_oval = [(math.cos(2.0 * math.pi * i / 36) * 1.00, math.sin(2.0 * math.pi * i / 36) * 0.56) for i in range(36)]
    b.extrude_poly(pts_oval, 0.068, axis="Z", center=(0.0, 0.0, 0.484), mat="mkhs_marble_pearl_ceramic", bucket="plate")
    pts_rim = [(math.cos(2.0 * math.pi * i / 36) * 1.01, math.sin(2.0 * math.pi * i / 36) * 0.57) for i in range(36)]
    b.extrude_poly(pts_rim, 0.018, axis="Z", center=(0.0, 0.0, 0.456), mat="mkhs_champagne_brass", bucket="fine")

    # Luxury tabletop styling: brushed-brass serving tray, obsidian-marble decanter, 2 gilded chalices, monographs & Fresnel lantern!
    b.chamfer_box((-0.34, 0.04, 0.532), (0.52, 0.36, 0.022), cut=0.04, mat="mkhs_champagne_brass", bucket="fine")
    b.crystal_decanter((-0.44, 0.06, 0.544), height=0.26, body_mat="mkhs_dark_marble")
    b.champagne_flute((-0.24, -0.02, 0.544), height=0.20)
    b.champagne_flute((-0.18, 0.10, 0.544), height=0.20)
    b.chamfer_box((0.36, -0.08, 0.545), (0.34, 0.26, 0.045), cut=0.008, mat="mkhs_banner_fabric_navy", bucket="fine", rot=(0.0, 0.0, 0.14))
    b.chamfer_box((0.35, -0.07, 0.585), (0.28, 0.22, 0.036), cut=0.008, mat="mkhs_velvet_fabric_cream", bucket="fine", rot=(0.0, 0.0, -0.18))
    t3.add_fresnel_strobe_beacon(
        b, center=(0.58, 0.18, 0.52), radius=0.072, height=0.26, guard_posts=4,
        base_mat="brass", cage_mat="chrome", reflector_mat="brass", emitter_mat="emi_warm",
        palette=_MKHS_T3_PALETTE,
    )


def build_mkhs_concierge_reception_desk_4m(b: HighSocietyMicroBuilder) -> None:
    """11. Tier-3 AAA 4m Capitol/penthouse concierge desk w/ fluted brass slats, MFD terminals & marble urn (ZERO glass)."""
    b.chamfer_box((0.0, 0.04, 0.06), (3.86, 1.18, 0.12), cut=0.18, mat="mkhs_dark_marble", bucket="heavy")
    b.chamfer_box((0.0, 0.02, 0.125), (3.82, 1.14, 0.024), cut=0.16, mat="mkhs_emissive_champagne_warm", bucket="raw")
    for hx in (-1.35, 1.35):
        t3.add_recessed_hex_bolt_plate(
            b, center=(hx, -0.545, 0.06), width=0.38, height=0.088, thick=0.010,
            cols=3, rows=1, bolt_r=0.006, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="brass", bolt_mat="chrome", recess_mat="dark", palette=_MKHS_T3_PALETTE,
        )
    b.chamfer_box((0.0, 0.06, 0.62), (3.96, 1.16, 0.96), cut=0.22, mat="mkhs_marble_pearl_ceramic", bucket="plate")
    for fi in range(25):
        fx = -1.68 + fi * 0.14
        b.cylinder((fx, -0.525, 0.62), 0.024, 0.84, "mkhs_champagne_brass", segs=10, bucket="smooth")
    b.chamfer_box((0.0, -0.06, 1.14), (4.06, 0.68, 0.075), cut=0.14, mat="mkhs_walnut_timber", bucket="plate")
    b.chamfer_box((0.0, 0.42, 0.88), (3.62, 0.76, 0.065), cut=0.06, mat="mkhs_dark_marble", bucket="plate")
    # Rear concierge drawer banks w/ Tier-3 recessed brass pulls
    for dx in (-1.18, 1.18):
        for dz in (0.34, 0.64):
            t3.add_recessed_drawer_pull_front(
                b, center=(dx, 0.642, dz), width=0.68, height=0.24, thick=0.028,
                rot=(0.0, 0.0, math.pi), front_mat="wood", recess_mat="dark", pull_mat="brass",
                trim_mat="chrome", palette=_MKHS_T3_PALETTE,
            )
    b.chamfer_box((0.0, -0.555, 0.72), (1.06, 0.036, 0.28), cut=0.015, mat="mkhs_dark_marble", bucket="mech")
    b.atlas_quad((0.0, -0.578, 0.72), 0.96, 0.22, atlas="signage", region="sector_07_transit", facing="-Y")

    # Twin Tier-3 brushed-brass & dark-marble receptionist holographic MFD terminals!
    for tx, reg in ((-0.88, "flight_departures"), (0.88, "nav_starchart")):
        b.cylinder((tx, 0.16, 0.98), 0.036, 0.18, "mkhs_champagne_brass", segs=12, bucket="fine")
        t3.add_recessed_mfd_bezel_screen(
            b, center=(tx, 0.16, 1.14), width=0.62, height=0.36, depth=0.048,
            tile=reg, hood_depth=0.024, rot=(math.radians(-16.0), 0.0, math.pi),
            bezel_mat="dark", recess_mat="dark", key_mat="brass", led_mat="emi_warm",
            palette=_MKHS_T3_PALETTE,
        )

    # Designer brass concierge desk lamp + sculpted Carrara marble floral urn (REPLACES mkhs_clear_glass!)
    t3.add_machined_anchor_flange(
        b, center=(-1.54, -0.10, 1.18), outer_r=0.095, inner_r=0.045, height=0.032,
        bolt_count=6, gusset_count=0, mat="brass", gasket_mat="dark", bolt_mat="chrome",
        palette=_MKHS_T3_PALETTE,
    )
    b.tube((-1.54, -0.10, 1.20), (-1.54, -0.10, 1.54), 0.016, "mkhs_brushed_gold", segs=10)
    b.cylinder((-1.54, -0.10, 1.56), 0.16, 0.11, "mkhs_champagne_brass", segs=18, bucket="mech", r_top=0.09)
    b.sphere((-1.54, -0.10, 1.51), 0.055, "mkhs_emissive_champagne_warm", u_segs=10, v_segs=8)
    b.lathe([(0.06, 1.18), (0.11, 1.28), (0.09, 1.44), (0.07, 1.52)], center=(1.52, -0.06, 0.0), segs=16, mat="mkhs_marble_pearl_ceramic", bucket="smooth", closed=False)
    b.ring((1.52, -0.06, 1.51), 0.075, 0.062, 0.020, "mkhs_brushed_gold", segs=16, bucket="fine")
    for li in range(9):
        a = 2.0 * math.pi * li / 9
        b.sculpted_leaf((1.52, -0.06, 1.50), (math.cos(a) * 0.72, math.sin(a) * 0.72, 0.68), length=0.28, width=0.08, arch=0.05, mat="mkhs_foliage_fern")
    for px in (-1.78, -0.92, 0.0, 0.92, 1.78):
        b.cylinder((px, -0.34, 1.22), 0.014, 0.09, "mkhs_brushed_gold", segs=10, bucket="fine")
    b.tube((-1.78, -0.34, 1.265), (1.78, -0.34, 1.265), 0.012, "mkhs_brushed_gold", segs=10)
    b.luxury_chair((0.0, 0.94, 0.0), yaw=0.0, seat_mat="mkhs_velvet_fabric_cream", scale=0.88)


def build_mkhs_upscale_cocktail_bar_4m(b: HighSocietyMicroBuilder) -> None:
    """12. Tier-3 AAA 4m sky-lounge cocktail bar w/ tufted stools & marble-shelf 24-decanter gantry (SmartObject parity, ZERO glass)."""
    b.chamfer_box((0.0, -0.42, 0.52), (3.88, 0.76, 1.04), cut=0.06, mat="mkhs_dark_marble", bucket="plate")
    b.chamfer_box((0.0, -0.44, 1.08), (4.00, 0.92, 0.08), cut=0.03, mat="mkhs_marble_pearl_ceramic", bucket="plate")
    for fi in range(21):
        b.box((-1.70 + fi * 0.17, -0.81, 0.52), (0.042, 0.032, 0.92), "mkhs_walnut_timber", bucket="fine")
    b.box((0.0, -0.80, 0.04), (3.76, 0.025, 0.032), "mkhs_emissive_champagne_warm", bucket="raw")
    b.tube((-1.86, -0.94, 0.24), (1.86, -0.94, 0.24), 0.022, "mkhs_champagne_brass", segs=12)
    for bx in (-1.40, 0.0, 1.40):
        b.tube((bx, -0.94, 0.24), (bx, -0.78, 0.24), 0.018, "mkhs_champagne_brass", segs=10)

    # 3 plush emerald-velvet & brushed-brass Tier-3 tufted cocktail bar stools (exact ergonomic seat pan Z=0.76..0.79!)
    for sx in (-1.18, 0.0, 1.18):
        t3.add_machined_anchor_flange(
            b, center=(sx, -1.16, 0.0), outer_r=0.22, inner_r=0.10, height=0.046,
            bolt_count=6, gusset_count=0, mat="brass", gasket_mat="dark", bolt_mat="chrome",
            palette=_MKHS_T3_PALETTE,
        )
        b.cylinder((sx, -1.16, 0.40), 0.028, 0.72, "mkhs_brushed_gold", segs=12, bucket="smooth")
        b.ring((sx, -1.16, 0.28), 0.18, 0.16, 0.018, "mkhs_champagne_brass", segs=16, bucket="fine")
        t3.add_tufted_bolster_cushion(
            b, center=(sx, -1.16, 0.79), width=0.42, depth=0.40, thick=0.088, bolster_h=0.015,
            tufts_x=2, tufts_y=2, cushion_mat="fabric", welt_mat="brass", button_mat="chrome",
            palette=_MKHS_T3_PALETTE,
        )
        t3.add_tufted_bolster_cushion(
            b, center=(sx, -1.34, 0.96), width=0.40, depth=0.26, thick=0.072, bolster_h=0.012,
            tufts_x=2, tufts_y=1, rot=(math.radians(82.0), 0.0, 0.0), cushion_mat="fabric",
            welt_mat="brass", button_mat="chrome", palette=_MKHS_T3_PALETTE,
        )

    # Back-bar credenza w/ Tier-3 recessed drawer fronts + gilded-brass gantry & honed marble spirit shelves (ZERO glass!)
    b.chamfer_box((0.0, 0.74, 0.46), (3.84, 0.62, 0.92), cut=0.04, mat="mkhs_walnut_timber", bucket="plate")
    b.chamfer_box((0.0, 0.74, 0.95), (3.92, 0.68, 0.06), cut=0.02, mat="mkhs_marble_pearl_ceramic", bucket="plate")
    for dx in (-1.28, 0.0, 1.28):
        t3.add_recessed_drawer_pull_front(
            b, center=(dx, 0.428, 0.56), width=1.10, height=0.58, thick=0.028,
            front_mat="wood", recess_mat="dark", pull_mat="brass", trim_mat="chrome",
            palette=_MKHS_T3_PALETTE,
        )
    for px in (-1.86, -0.62, 0.62, 1.86):
        t3.add_machined_anchor_flange(
            b, center=(px, 0.74, 0.98), outer_r=0.088, inner_r=0.042, height=0.036,
            bolt_count=4, gusset_count=0, mat="brass", gasket_mat="dark", bolt_mat="chrome",
            palette=_MKHS_T3_PALETTE,
        )
        b.tube((px, 0.74, 0.96), (px, 0.74, 2.52), 0.032, "mkhs_champagne_brass", segs=12)
    b.chamfer_box((0.0, 0.74, 2.54), (3.96, 0.70, 0.09), cut=0.025, mat="mkhs_dark_marble", bucket="plate")
    b.box((0.0, 0.72, 2.48), (3.72, 0.12, 0.025), "mkhs_emissive_champagne_warm", bucket="raw")
    for lx in (-1.24, 0.0, 1.24):
        t3.add_holo_projector_emitter_lens(
            b, center=(lx, 0.70, 2.49), radius=0.068, height=0.036, rot=(math.pi, 0.0, 0.0),
            housing_mat="brass", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_warm",
            palette=_MKHS_T3_PALETTE,
        )
    # 3 backlit honed Carrara marble & brass spirit shelves w/ 24 opaque luxury decanters (REPLACES clear_glass/smoked_glass!)
    vessel_mats = ("mkhs_dark_marble", "mkhs_brushed_gold", "mkhs_emissive_holo_gold", "mkhs_velvet_fabric_emerald")
    for si, sz in enumerate((1.34, 1.76, 2.16)):
        b.chamfer_box((0.0, 0.74, sz), (3.72, 0.42, 0.026), cut=0.008, mat="mkhs_marble_pearl_ceramic", bucket="mech")
        b.box((0.0, 0.535, sz), (3.72, 0.016, 0.028), "mkhs_champagne_brass", bucket="fine")
        b.box((0.0, 0.94, sz + 0.025), (3.64, 0.018, 0.022), "mkhs_emissive_champagne_warm", bucket="raw")
        for bi in range(8):
            bx = -1.54 + bi * 0.44
            b.crystal_decanter((bx, 0.74, sz + 0.014), height=0.25 + 0.04 * ((si + bi) % 2), body_mat=vessel_mats[(si + bi) % 4])
    for gx in (-0.82, -0.68, 0.74, 0.88):
        b.champagne_flute((gx, -0.44, 1.12), height=0.21)
    b.cylinder((0.0, -0.36, 1.24), 0.045, 0.24, "mkhs_brushed_gold", segs=14, bucket="smooth", r_top=0.028)


def build_mkhs_designer_accent_armchair_1m(b: HighSocietyMicroBuilder) -> None:
    """13. Tier-3 AAA lounge armchair w/ walnut shell, brass swivel flange & tufted velvet cushions (SmartObject parity)."""
    for i in range(4):
        a = math.pi * 0.25 + i * math.pi * 0.5
        b.beam((0.0, 0.0, 0.07), (math.cos(a) * 0.42, math.sin(a) * 0.42, 0.024), 0.044, 0.032, "mkhs_champagne_brass", bucket="mech")
        b.cylinder((math.cos(a) * 0.42, math.sin(a) * 0.42, 0.014), 0.032, 0.022, "mkhs_dark_marble", segs=12, bucket="fine")
    b.cylinder((0.0, 0.0, 0.21), 0.048, 0.30, "mkhs_brushed_gold", segs=16, bucket="smooth")
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.0, 0.34), outer_r=0.16, inner_r=0.06, height=0.038,
        bolt_count=6, gusset_count=0, mat="brass", gasket_mat="dark", bolt_mat="chrome",
        palette=_MKHS_T3_PALETTE,
    )

    shell_p = [(0.46, 0.36), (0.54, 0.36), (0.56, 0.90), (0.48, 0.92)]
    b.arc_extrude_profile(shell_p, -108.0, 108.0, segs_arc=26, center=(0.0, 0.02, 0.0), rot=(0.0, 0.0, math.pi), mat="mkhs_walnut_timber", bucket="smooth")
    b.cylinder((0.0, 0.02, 0.38), 0.49, 0.06, "mkhs_walnut_timber", segs=24, bucket="smooth")
    # Tier-3 tufted burgundy velvet seat cushion + sweeping winged backrest + tufted cream lumbar pillow!
    t3.add_tufted_bolster_cushion(
        b, center=(0.0, -0.04, 0.48), width=0.76, depth=0.70, thick=0.15, bolster_h=0.022,
        tufts_x=3, tufts_y=2, cushion_mat="accent_red", welt_mat="brass", button_mat="chrome",
        palette=_MKHS_T3_PALETTE,
    )
    back_p = [(0.34, 0.48), (0.47, 0.48), (0.47, 0.94), (0.37, 0.96), (0.31, 0.82)]
    b.arc_extrude_profile(back_p, -96.0, 96.0, segs_arc=24, center=(0.0, 0.02, 0.0), rot=(0.0, 0.0, math.pi), mat="mkhs_velvet_fabric_burgundy", bucket="smooth")
    t3.add_tufted_bolster_cushion(
        b, center=(0.0, 0.18, 0.66), width=0.50, depth=0.28, thick=0.11, bolster_h=0.012,
        tufts_x=2, tufts_y=1, rot=(math.radians(74.0), 0.0, 0.0), cushion_mat="mkhs_velvet_fabric_cream",
        welt_mat="brass", button_mat="chrome", palette=_MKHS_T3_PALETTE,
    )
    rim_p = [(0.48, 0.90), (0.56, 0.90), (0.56, 0.935), (0.48, 0.935)]
    b.arc_extrude_profile(rim_p, -108.0, 108.0, segs_arc=26, center=(0.0, 0.02, 0.0), rot=(0.0, 0.0, math.pi), mat="mkhs_brushed_gold", bucket="smooth")
    for fi in range(11):
        a = math.radians(-100.0 + fi * 20.0)
        b.cylinder((-math.sin(a) * 0.555, math.cos(a) * 0.555 + 0.02, 0.64), 0.014, 0.52, "mkhs_champagne_brass", segs=10, bucket="smooth")
    # Matching sculpted velvet & brass footrest ottoman w/ Tier-3 anchor flange & tufted cushion!
    t3.add_machined_anchor_flange(
        b, center=(0.0, -0.68, 0.0), outer_r=0.24, inner_r=0.10, height=0.042,
        bolt_count=6, gusset_count=0, mat="brass", gasket_mat="dark", bolt_mat="chrome",
        palette=_MKHS_T3_PALETTE,
    )
    b.cylinder((0.0, -0.68, 0.16), 0.032, 0.24, "mkhs_brushed_gold", segs=14, bucket="smooth")
    b.cylinder((0.0, -0.68, 0.29), 0.27, 0.04, "mkhs_walnut_timber", segs=20, bucket="plate")
    t3.add_tufted_bolster_cushion(
        b, center=(0.0, -0.68, 0.36), width=0.48, depth=0.42, thick=0.11, bolster_h=0.012,
        tufts_x=2, tufts_y=2, cushion_mat="accent_red", welt_mat="brass", button_mat="chrome",
        palette=_MKHS_T3_PALETTE,
    )


def build_mkhs_champagne_vip_booth_4m(b: HighSocietyMicroBuilder) -> None:
    """14. Tier-3 AAA 4m VIP champagne sky-lounge booth w/ tufted bolsters, arched walnut ribs & gilded service (ZERO glass)."""
    dais_p = [(0.05, 0.0), (1.98, 0.0), (1.94, 0.14), (0.05, 0.14)]
    b.arc_extrude_profile(dais_p, -92.0, 92.0, segs_arc=28, center=(0.0, -0.52, 0.0), rot=(0.0, 0.0, math.pi), mat="mkhs_dark_marble", bucket="smooth")
    b.box((0.0, -0.54, 0.07), (3.88, 0.10, 0.14), "mkhs_champagne_brass", bucket="mech")
    for hx in (-1.20, 0.0, 1.20):
        t3.add_recessed_hex_bolt_plate(
            b, center=(hx, -0.592, 0.07), width=0.34, height=0.09, thick=0.010,
            cols=3, rows=1, bolt_r=0.005, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="brass", bolt_mat="chrome", recess_mat="dark", palette=_MKHS_T3_PALETTE,
        )

    seat_p = [(1.28, 0.14), (1.84, 0.14), (1.84, 0.52), (1.26, 0.52)]
    b.arc_extrude_profile(seat_p, -86.0, 86.0, segs_arc=26, center=(0.0, -0.52, 0.0), rot=(0.0, 0.0, math.pi), mat="mkhs_velvet_fabric_cream", bucket="smooth")
    back_p = [(1.66, 0.50), (1.88, 0.50), (1.88, 1.18), (1.68, 1.22), (1.62, 1.06)]
    b.arc_extrude_profile(back_p, -86.0, 86.0, segs_arc=26, center=(0.0, -0.52, 0.0), rot=(0.0, 0.0, math.pi), mat="mkhs_velvet_fabric_emerald", bucket="smooth")
    # 5 plush Tier-3 tufted bolster cushions nestled around the semicircular banquette!
    for bi in range(5):
        a = math.radians(-62.0 + bi * 31.0)
        bx = -math.sin(a) * 1.56
        by = math.cos(a) * 1.56 - 0.52
        t3.add_tufted_bolster_cushion(
            b, center=(bx, by, 0.78), width=0.46, depth=0.36, thick=0.11, bolster_h=0.012,
            tufts_x=2, tufts_y=1, rot=(math.radians(78.0), 0.0, a),
            cushion_mat="mkhs_velvet_fabric_cream" if bi % 2 == 0 else "accent_red",
            welt_mat="brass", button_mat="chrome", palette=_MKHS_T3_PALETTE,
        )

    for ri in range(9):
        a = math.radians(-82.0 + ri * 20.5)
        ca, sa = -math.sin(a), math.cos(a)
        p0 = Vector((ca * 1.90, sa * 1.90 - 0.52, 0.14))
        p1 = Vector((ca * 1.98, sa * 1.98 - 0.52, 1.48))
        p2 = Vector((ca * 1.38, sa * 1.38 - 0.52, 2.30))
        p3 = Vector((ca * 0.42, sa * 0.42 - 0.52, 2.34))
        b.bezier_hose(tuple(p0), tuple(p1), tuple(p2), tuple(p3), radius=0.042, segs=16, ring_segs=8, mat="mkhs_walnut_timber", clamp_mat="mkhs_champagne_brass", n_clamps=2, add_fittings=False)
    b.ring((0.0, 0.12, 2.32), 0.62, 0.48, 0.06, "mkhs_champagne_brass", segs=24, bucket="mech")
    b.ring((0.0, 0.12, 2.28), 0.56, 0.50, 0.024, "mkhs_emissive_champagne_warm", segs=24, bucket="raw")
    t3.add_holo_projector_emitter_lens(
        b, center=(0.0, 0.12, 2.30), radius=0.16, height=0.044, rot=(math.pi, 0.0, 0.0),
        housing_mat="brass", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_warm",
        palette=_MKHS_T3_PALETTE,
    )

    tc = (0.0, 0.16)
    t3.add_machined_anchor_flange(
        b, center=(tc[0], tc[1], 0.14), outer_r=0.28, inner_r=0.12, height=0.048,
        bolt_count=8, gusset_count=4, mat="brass", gasket_mat="dark", bolt_mat="chrome",
        palette=_MKHS_T3_PALETTE,
    )
    b.cylinder((tc[0], tc[1], 0.48), 0.12, 0.68, "mkhs_champagne_brass", segs=18, bucket="smooth")
    b.cylinder((tc[0], tc[1], 0.84), 0.72, 0.06, "mkhs_marble_pearl_ceramic", segs=28, bucket="plate")
    b.ring((tc[0], tc[1], 0.81), 0.73, 0.69, 0.022, "mkhs_brushed_gold", segs=28, bucket="fine")
    b.lathe([(0.08, 0.87), (0.12, 1.12), (0.105, 1.12), (0.075, 0.90)], center=(tc[0], tc[1], 0.0), segs=16, mat="mkhs_brushed_gold", bucket="smooth", closed=False)
    b.cylinder((tc[0] + 0.02, tc[1], 1.14), 0.042, 0.30, "mkhs_foliage_olive", segs=12, bucket="smooth", rot=(0.24, 0.18, 0.0))
    for fi in range(4):
        fa = math.pi * 0.25 + fi * math.pi * 0.5
        b.champagne_flute((tc[0] + math.cos(fa) * 0.42, tc[1] + math.sin(fa) * 0.42, 0.87), height=0.22)


def build_mkhs_sculptural_pendant_lamp_2m(b: HighSocietyMicroBuilder) -> None:
    """15. Tier-3 AAA 2m suspended gilded-brass orbital crescent & warm alabaster globe pendant cluster (ZERO glass)."""
    b.cylinder((0.0, 0.0, 2.21), 0.38, 0.10, "mkhs_marble_pearl_ceramic", segs=24, bucket="smooth")
    b.ring((0.0, 0.0, 2.16), 0.40, 0.34, 0.032, "mkhs_brushed_gold", segs=24, bucket="fine")
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.0, 2.16), outer_r=0.22, inner_r=0.09, height=0.044,
        bolt_count=6, gusset_count=0, rot=(math.pi, 0.0, 0.0), mat="brass", gasket_mat="dark",
        bolt_mat="chrome", palette=_MKHS_T3_PALETTE,
    )
    t3.add_holo_projector_emitter_lens(
        b, center=(0.0, 0.0, 2.15), radius=0.088, height=0.036, rot=(math.pi, 0.0, 0.0),
        housing_mat="brass", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_warm",
        palette=_MKHS_T3_PALETTE,
    )
    b.tube((0.0, 0.0, 2.16), (0.0, 0.0, 0.52), 0.022, "mkhs_champagne_brass", segs=12)
    for cz, rad, rot in (
        (1.36, 0.58, (math.radians(72.0), 0.0, math.radians(15.0))),
        (1.06, 0.66, (math.radians(-68.0), math.radians(24.0), math.radians(115.0))),
        (0.78, 0.48, (math.radians(56.0), math.radians(-30.0), math.radians(220.0))),
    ):
        b.ring((0.0, 0.0, cz), rad + 0.026, rad - 0.022, 0.036, "mkhs_brushed_gold", segs=32, bucket="mech", rot=rot)
    # 5 staggered OPAQUE luminous champagne alabaster globes w/ brushed-gold equatorial meridian rings (REPLACES clear_glass!)
    globe_specs = [
        (0.0, 0.0, 0.42, 0.22),
        (0.46, 0.18, 1.44, 0.17),
        (-0.44, 0.26, 1.18, 0.18),
        (0.28, -0.44, 0.94, 0.16),
        (-0.34, -0.32, 0.72, 0.15),
    ]
    for gx, gy, gz, gr in globe_specs:
        b.tube((gx * 0.45, gy * 0.45, 2.16), (gx, gy, gz + gr + 0.04), 0.008, "mkhs_champagne_brass", segs=6)
        b.cylinder((gx, gy, gz + gr + 0.02), gr * 0.38, 0.06, "mkhs_brushed_gold", segs=14, bucket="fine")
        b.sphere((gx, gy, gz), gr * 0.96, "mkhs_emissive_champagne_warm", u_segs=18, v_segs=14)
        b.ring((gx, gy, gz), gr * 1.04, gr * 0.94, 0.022, "mkhs_brushed_gold", segs=22, bucket="fine")
        b.cylinder((gx, gy, gz - gr * 0.96), gr * 0.26, 0.032, "mkhs_champagne_brass", segs=12, bucket="fine")


def build_mkhs_indoor_water_wall_feature_4m(b: HighSocietyMicroBuilder) -> None:
    """16. Tier-3 AAA 4m luxury lobby cascading luminous water-wall feature w/ marble basin & fluted weir (ZERO water/glass)."""
    b.chamfer_box((0.0, -0.02, 0.18), (4.00, 0.94, 0.36), cut=0.04, mat="mkhs_dark_marble", bucket="heavy")
    # Opaque mirror-dark slate catch basin + luminous recessed cyan ripple channels (REPLACES mkhs_fountain_water!)
    b.box((0.0, -0.14, 0.365), (3.64, 0.56, 0.024), "mkhs_dark_marble", bucket="smooth")
    t3.add_grated_trench_frame(
        b, center=(0.0, -0.34, 0.372), length=3.54, width=0.14, depth=0.024, bar_pitch=0.055,
        frame_mat="brass", grate_mat="brass", trough_mat="dark", bolt_mat="chrome",
        palette=_MKHS_T3_PALETTE,
    )
    for ux in (-1.35, -0.45, 0.45, 1.35):
        t3.add_holo_projector_emitter_lens(
            b, center=(ux, -0.22, 0.372), radius=0.072, height=0.046,
            housing_mat="brass", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_warm",
            palette=_MKHS_T3_PALETTE,
        )

    for sx in (-1.82, 1.82):
        out_x = 1.0 if sx > 0 else -1.0
        b.chamfer_box((sx, 0.16, 1.88), (0.36, 0.56, 3.08), cut=0.035, mat="mkhs_marble_pearl_ceramic", bucket="plate")
        b.box((sx - out_x * 0.185, -0.04, 1.88), (0.024, 0.04, 2.94), "mkhs_emissive_champagne_warm", bucket="raw")
        t3.add_angled_louver_vent_grille(
            b, center=(sx + out_x * 0.182, 0.16, 0.72), width=0.38, height=0.34, depth=0.032,
            blade_count=7, angle_deg=26.0, rot=(0.0, 0.0, math.pi * 0.5 if out_x > 0 else -math.pi * 0.5),
            frame_mat="brass", blade_mat="chrome", plenum_mat="dark", bolt_mat="chrome",
            palette=_MKHS_T3_PALETTE,
        )
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx + out_x * 0.182, 0.16, 1.84), width=0.34, height=0.36, thick=0.014,
            cols=2, rows=3, bolt_r=0.007, rot=(0.0, out_x * math.pi * 0.5, 0.0),
            plate_mat="brass", bolt_mat="chrome", recess_mat="dark", palette=_MKHS_T3_PALETTE,
        )
    b.chamfer_box((0.0, 0.12, 3.38), (4.04, 0.68, 0.24), cut=0.035, mat="mkhs_dark_marble", bucket="heavy")
    b.chamfer_box((0.0, -0.16, 3.24), (3.44, 0.14, 0.065), cut=0.014, mat="mkhs_champagne_brass", bucket="mech")
    t3.add_architectural_coping_drip_trim(
        b, center=(0.0, -0.18, 3.48), length=3.96, width=0.14, height=0.040, joints=4,
        coping_mat="dark", trim_mat="brass", drip_mat="dark", cleat_mat="chrome",
        palette=_MKHS_T3_PALETTE,
    )

    # Back fluted Roman travertine cascade monolith + OPAQUE shimmering chrome & backlit cyan cascade flutes (ZERO water/glass!)
    b.chamfer_box((0.0, 0.26, 1.84), (3.32, 0.22, 2.94), cut=0.025, mat="mkhs_travertine_sandstone", bucket="plate")
    for wi in range(21):
        wx = -1.50 + wi * 0.15
        b.box((wx, 0.11, 1.80), (0.055, 0.06, 2.86), "mkhs_travertine_sandstone", bucket="mech")
        cascade_mat = "mk_emissive_cyan" if wi % 2 == 0 else "mk_chrome"
        b.cylinder((wx + 0.075, 0.04, 1.80), 0.018, 2.86, cascade_mat, segs=8, bucket="smooth")
    # Foreground low sculpted champagne-brass & Carrara marble splash weir balustrade rail (REPLACES mkhs_clear_glass!)
    b.chamfer_box((0.0, -0.44, 0.50), (3.68, 0.048, 0.26), cut=0.012, mat="mkhs_marble_pearl_ceramic", bucket="plate")
    b.box((0.0, -0.44, 0.64), (3.72, 0.062, 0.028), "mkhs_champagne_brass", bucket="fine")
    for sx_p in (-1.78, -0.60, 0.60, 1.78):
        b.cylinder((sx_p, -0.44, 0.50), 0.024, 0.30, "mkhs_brushed_gold", segs=10, bucket="fine")


# ===========================================================================
# GROUP 3 — CIVIC PRESTIGE & GALLERY ACCENTS (Parts 17 - 24)
# ===========================================================================

def build_mkhs_holo_art_pedestal_2m(b: HighSocietyMicroBuilder) -> None:
    """17. Tier-3 AAA 2m gallery holographic art pedestal w/ dual emitter lenses & open gilded filigree frame (ZERO glass)."""
    b.chamfer_box((0.0, 0.0, 0.07), (1.38, 1.38, 0.14), cut=0.16, mat="mkhs_dark_marble", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.56), (1.02, 1.02, 0.86), cut=0.12, mat="mkhs_marble_pearl_ceramic", bucket="plate")
    b.chamfer_box((0.0, 0.0, 1.01), (1.10, 1.10, 0.06), cut=0.12, mat="mkhs_champagne_brass", bucket="mech")
    t3.add_recessed_hex_bolt_plate(
        b, center=(0.0, -0.515, 0.78), width=0.44, height=0.22, thick=0.016,
        cols=3, rows=2, bolt_r=0.007, rot=(math.pi * 0.5, 0.0, 0.0),
        plate_mat="brass", bolt_mat="chrome", recess_mat="dark", palette=_MKHS_T3_PALETTE,
    )
    t3.add_recessed_hex_bolt_plate(
        b, center=(0.0, 0.515, 0.52), width=0.38, height=0.32, thick=0.014,
        cols=2, rows=2, bolt_r=0.007, rot=(-math.pi * 0.5, 0.0, 0.0),
        plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark", palette=_MKHS_T3_PALETTE,
    )

    # Lower & Upper Tier-3 holographic emitter lens rings projecting levitating golden sculpture (ZERO clear_glass!)
    t3.add_holo_projector_emitter_lens(
        b, center=(0.0, 0.0, 1.045), radius=0.34, height=0.068,
        housing_mat="brass", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_amber",
        palette=_MKHS_T3_PALETTE,
    )
    t3.add_holo_projector_emitter_lens(
        b, center=(0.0, 0.0, 2.185), radius=0.26, height=0.056, rot=(math.pi, 0.0, 0.0),
        housing_mat="brass", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_amber",
        palette=_MKHS_T3_PALETTE,
    )
    hc = 1.62
    for rot in ((0.6, 0.3, 0.0), (-0.5, 0.8, 0.7), (1.1, -0.4, 1.2)):
        b.ring((0.0, 0.0, hc), 0.32, 0.28, 0.028, "mkhs_emissive_holo_gold", segs=28, bucket="raw", rot=rot)
    b.sphere((0.0, 0.0, hc), 0.14, "mkhs_emissive_holo_gold", u_segs=14, v_segs=10)
    b.ring((0.0, 0.0, hc), 0.22, 0.19, 0.018, "mkhs_brushed_gold", segs=24, bucket="fine", rot=(0.4, -0.6, 0.0))

    # Open-view gilded-brass Art-Deco filigree gallery frame w/ corner gussets & perimeter tension rails (REPLACES clear_glass!)
    for sx in (-0.48, 0.48):
        for sy in (-0.48, 0.48):
            b.tube((sx, sy, 1.04), (sx, sy, 2.20), 0.020, "mkhs_champagne_brass", segs=12)
            b.sphere((sx, sy, 2.25), 0.032, "mkhs_brushed_gold", u_segs=10, v_segs=8)
            b.ring((sx, sy, 1.07), 0.038, 0.020, 0.032, "mkhs_brushed_gold", segs=12, bucket="fine")
            b.ring((sx, sy, 2.16), 0.038, 0.020, 0.032, "mkhs_brushed_gold", segs=12, bucket="fine")
    for rz in (1.18, 2.08):
        for sy in (-0.48, 0.48):
            b.tube((-0.48, sy, rz), (0.48, sy, rz), 0.010, "mkhs_brushed_gold", segs=8)
        for sx in (-0.48, 0.48):
            b.tube((sx, -0.48, rz), (sx, 0.48, rz), 0.010, "mkhs_brushed_gold", segs=8)
    for fi in range(7):
        off = -0.36 + fi * 0.12
        for sy_s in (-1.0, 1.0):
            b.cylinder((off, sy_s * 0.515, 0.56), 0.014, 0.78, "mkhs_champagne_brass", segs=8, bucket="smooth")
        for sx_s in (-1.0, 1.0):
            b.cylinder((sx_s * 0.515, off, 0.56), 0.014, 0.78, "mkhs_champagne_brass", segs=8, bucket="smooth")
    b.chamfer_box((0.0, 0.0, 2.21), (1.02, 1.02, 0.045), cut=0.06, mat="mkhs_champagne_brass", bucket="mech")


def build_mkhs_velvet_stanchion_barrier_3m(b: HighSocietyMicroBuilder) -> None:
    """18. Tier-3 AAA VIP gala 3m brass & dark-marble stanchion barrier w/ anchor flanges & braided velvet ropes."""
    xs = (-1.36, 0.0, 1.36)
    for sx in xs:
        b.cylinder((sx, 0.0, 0.025), 0.20, 0.05, "mkhs_dark_marble", segs=22, bucket="heavy")
        t3.add_machined_anchor_flange(
            b, center=(sx, 0.0, 0.050), outer_r=0.175, inner_r=0.065, height=0.042,
            bolt_count=6, gusset_count=3, mat="brass", gasket_mat="dark", bolt_mat="chrome",
            palette=_MKHS_T3_PALETTE,
        )
        b.lathe([(0.18, 0.05), (0.14, 0.095), (0.06, 0.13), (0.036, 0.16)], center=(sx, 0.0, 0.0), segs=20, mat="mkhs_champagne_brass", bucket="smooth", closed=False)
        b.cylinder((sx, 0.0, 0.54), 0.028, 0.78, "mkhs_champagne_brass", segs=16, bucket="smooth")
        b.ring((sx, 0.0, 0.88), 0.058, 0.032, 0.036, "mkhs_brushed_gold", segs=18, bucket="fine")
        b.sphere((sx, 0.0, 0.98), 0.052, "mkhs_brushed_gold", u_segs=16, v_segs=12)
        b.ring((sx, 0.0, 0.98), 0.056, 0.046, 0.012, "mkhs_emissive_champagne_warm", segs=16, bucket="raw")
    # 2 luxuriously sagging Tier-3 braided burgundy-velvet & gold-cord gala ropes w/ brass snap-clasp ferrules!
    for i in range(2):
        x0, x1 = xs[i] + 0.055, xs[i + 1] - 0.055
        t3.add_braided_hose_loom(
            b, p0=(x0, 0.0, 0.88), p1=(x0 + (x1 - x0) * 0.28, 0.0, 0.44),
            p2=(x0 + (x1 - x0) * 0.72, 0.0, 0.44), p3=(x1, 0.0, 0.88),
            radius=0.022, strands=2, segs=20, ring_segs=12, n_clamps=2,
            hose_mat="accent_red", braid_mat="brass", clamp_mat="chrome", accent_mat="brass",
            palette=_MKHS_T3_PALETTE,
        )


def build_mkhs_brass_wayfinding_monolith_3m(b: HighSocietyMicroBuilder) -> None:
    """19. Tier-3 AAA 3m luxury Concord civic plaza wayfinding monolith w/ marble obelisk, brass spines & dual MFD displays."""
    # Stepped Nero Marquina dark-marble base plinth w/ recessed warm perimeter light & gilded coping trim (Z=0..0.22)
    b.chamfer_box((0.0, 0.0, 0.09), (1.16, 0.58, 0.18), cut=0.08, mat="mkhs_dark_marble", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.19), (1.10, 0.52, 0.024), cut=0.07, mat="mkhs_emissive_champagne_warm", bucket="raw")
    for sy_p, rot_x in ((-0.284, math.pi * 0.5), (0.284, -math.pi * 0.5)):
        for hx in (-0.34, 0.34):
            t3.add_recessed_hex_bolt_plate(
                b, center=(hx, sy_p, 0.09), width=0.22, height=0.10, thick=0.008,
                cols=2, rows=2, bolt_r=0.005, rot=(rot_x, 0.0, 0.0),
                plate_mat="brass", bolt_mat="chrome", recess_mat="dark", palette=_MKHS_T3_PALETTE,
            )
    for sy_c in (-0.252, 0.252):
        t3.add_architectural_coping_drip_trim(
            b, center=(0.0, sy_c, 0.175), length=1.08, width=0.064, height=0.036, joints=2,
            coping_mat="dark", trim_mat="brass", drip_mat="dark", cleat_mat="chrome",
            palette=_MKHS_T3_PALETTE,
        )

    # Tapered Carrara marble monolith body flanked by sculpted vertical champagne-brass blade fins & rivet seams!
    bot_p = [(-0.48, -0.18), (0.48, -0.18), (0.48, 0.18), (-0.48, 0.18)]
    top_p = [(-0.38, -0.13), (0.38, -0.13), (0.38, 0.13), (-0.38, 0.13)]
    b.tapered_prism(bot_p, top_p, 0.20, 2.86, mat="mkhs_marble_pearl_ceramic", bucket="plate")
    for sx in (-1.0, 1.0):
        b.beam((sx * 0.50, 0.0, 0.20), (sx * 0.41, 0.0, 2.94), 0.055, 0.30, "mkhs_champagne_brass", bucket="mech")
        b.beam((sx * 0.53, 0.0, 0.24), (sx * 0.44, 0.0, 2.90), 0.018, 0.036, "mkhs_emissive_champagne_warm", bucket="raw")
        # Side brass architectural louver vents + upper thermal cooling fin block + gilded rivet seam straps!
        t3.add_angled_louver_vent_grille(
            b, center=(sx * 0.49, 0.0, 0.72), width=0.18, height=0.28, depth=0.028,
            blade_count=7, angle_deg=26.0, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            frame_mat="brass", blade_mat="chrome", plenum_mat="dark", bolt_mat="chrome",
            palette=_MKHS_T3_PALETTE,
        )
        t3.add_cooling_fin_heatsink_block(
            b, center=(sx * 0.455, 0.0, 2.18), width=0.16, depth=0.036, height=0.26,
            fin_count=9, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            fin_mat="brass", base_mat="dark", pipe_mat="chrome", clamp_mat="chrome",
            palette=_MKHS_T3_PALETTE,
        )
        for sy_r in (-0.11, 0.11):
            t3.add_rivet_seam_strip(
                b, p0=(sx * 0.48, sy_r, 0.28), p1=(sx * 0.39, sy_r, 2.82),
                width=0.036, thick=0.008, pitch=0.16, rivet_r=0.0045,
                up=(sx, 0.0, 0.0), strip_mat="brass", groove_mat="dark", rivet_mat="chrome",
                palette=_MKHS_T3_PALETTE,
            )
    # Recessed concierge credential/NFC keypad embedded on right front bevel (+X flank at hand height Z=1.24)
    t3.add_keypad_access_terminal(
        b, center=(0.485, 0.0, 1.24), width=0.14, height=0.22, depth=0.038,
        rot=(0.0, 0.0, math.pi * 0.5), housing_mat="brass", recess_mat="dark",
        key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_warm", palette=_MKHS_T3_PALETTE,
    )

    # Dual-sided solid-backed illuminated civic directory displays w/ machined bezels, soft-keys & sector headers (-Y & +Y!)
    for sy_s, face, ui_reg in ((-1.0, "-Y", "flight_departures"), (1.0, "+Y", "nav_starchart")):
        rot_z = 0.0 if sy_s < 0 else math.pi
        b.chamfer_box((0.0, sy_s * 0.165, 2.48), (0.68, 0.036, 0.28), cut=0.012, mat="mkhs_dark_marble", bucket="mech")
        b.chamfer_box((0.0, sy_s * 0.172, 2.48), (0.72, 0.016, 0.31), cut=0.010, mat="mkhs_brushed_gold", bucket="fine")
        b.atlas_quad((0.0, sy_s * 0.188, 2.48), 0.60, 0.22, atlas="signage", region="sector_07_transit", facing=face)
        # Main recessed directory frame w/ 6 side tactile brass soft-keys & rotary map selector dials
        b.chamfer_box((0.0, sy_s * 0.175, 1.48), (0.72, 0.038, 1.26), cut=0.014, mat="mkhs_dark_marble", bucket="mech")
        b.chamfer_box((0.0, sy_s * 0.182, 1.48), (0.66, 0.022, 1.20), cut=0.010, mat="mkhs_champagne_brass", bucket="fine")
        b.atlas_quad((0.0, sy_s * 0.200, 1.48), 0.60, 1.12, atlas="ui", region=ui_reg, facing=face)
        for ks in (-1.0, 1.0):
            for ki in range(6):
                kz = 1.08 + ki * 0.16
                b.chamfer_box((ks * 0.34, sy_s * 0.202, kz), (0.026, 0.016, 0.044), cut=0.004, mat="mkhs_brushed_gold", bucket="fine")
                b.box((ks * 0.322, sy_s * 0.212, kz), (0.005, 0.004, 0.014), "mkhs_emissive_holo_gold", bucket="raw")
        # Lower decorative louver audio speaker grille below screen
        t3.add_angled_louver_vent_grille(
            b, center=(0.0, sy_s * 0.178, 0.48), width=0.58, height=0.22, depth=0.028,
            blade_count=6, angle_deg=24.0, rot=(0.0, 0.0, rot_z),
            frame_mat="brass", blade_mat="chrome", plenum_mat="dark", bolt_mat="chrome",
            palette=_MKHS_T3_PALETTE,
        )
    # Crown gilded Concord astrolabe crest finial w/ lathe pedestal, interlocking rings & opaque holo emitter core!
    b.chamfer_box((0.0, 0.0, 2.90), (0.86, 0.32, 0.08), cut=0.025, mat="mkhs_champagne_brass", bucket="mech")
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.0, 2.935), outer_r=0.145, inner_r=0.085, height=0.042,
        bolt_count=6, gusset_count=0, mat="brass", gasket_mat="dark", bolt_mat="chrome",
        palette=_MKHS_T3_PALETTE,
    )
    b.ring((0.0, 0.0, 3.07), 0.18, 0.14, 0.036, "mkhs_brushed_gold", segs=28, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    b.ring((0.0, 0.0, 3.07), 0.14, 0.105, 0.028, "mkhs_champagne_brass", segs=28, bucket="fine", rot=(0.45, 0.65, 0.0))
    b.ring((0.0, 0.0, 3.07), 0.11, 0.082, 0.024, "mkhs_brushed_gold", segs=24, bucket="fine", rot=(-0.55, 0.40, 0.0))
    b.sphere((0.0, 0.0, 3.07), 0.056, "mkhs_emissive_holo_gold", u_segs=16, v_segs=12)
    for sx in (-0.44, -0.40, 0.40, 0.44):
        for sy in (-0.17, 0.17):
            b.cylinder((sx, sy, 1.54), 0.014, 2.52, "mkhs_champagne_brass", segs=12, bucket="smooth")
    # Tactile cantilevered brass directory console ledge (-Y) w/ sculpted underside gusset ribs & backlit gold buttons!
    b.chamfer_box((0.0, -0.24, 0.78), (0.82, 0.16, 0.055), cut=0.02, mat="mkhs_champagne_brass", bucket="mech")
    for gx in (-0.30, 0.30):
        t3.add_gusset_bracket_rib(
            b, center=(gx, -0.17, 0.61), length=0.13, height=0.15, thick=0.016, flange_w=0.042,
            lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5), mat="brass", flange_mat="chrome", bolt_mat="dark",
            palette=_MKHS_T3_PALETTE,
        )
    for bi in range(6):
        bx = -0.25 + bi * 0.10
        b.ring((bx, -0.26, 0.812), 0.024, 0.017, 0.010, "mkhs_dark_marble", segs=14, bucket="fine")
        b.cylinder((bx, -0.26, 0.816), 0.017, 0.014, "mkhs_brushed_gold", segs=14, bucket="fine")
        b.cylinder((bx, -0.26, 0.824), 0.008, 0.004, "mkhs_emissive_holo_gold", segs=10, bucket="raw")


def build_mkhs_botanical_glass_terrarium_3m(b: HighSocietyMicroBuilder) -> None:
    """20. Tier-3 AAA 3m gilded-brass arched indoor conservatory terrarium w/ louvers & filigree ribs (ZERO glass)."""
    b.chamfer_box((0.0, 0.0, 0.06), (2.56, 1.54, 0.12), cut=0.14, mat="mkhs_dark_marble", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.44), (2.46, 1.44, 0.64), cut=0.12, mat="mkhs_walnut_timber", bucket="plate")
    b.chamfer_box((0.0, 0.0, 0.78), (2.54, 1.52, 0.06), cut=0.12, mat="mkhs_marble_pearl_ceramic", bucket="plate")
    for sx in (-0.72, 0.0, 0.72):
        t3.add_angled_louver_vent_grille(
            b, center=(sx, -0.725, 0.44), width=0.52, height=0.34, depth=0.032,
            blade_count=7, angle_deg=24.0, frame_mat="brass", blade_mat="chrome",
            plenum_mat="dark", bolt_mat="chrome", palette=_MKHS_T3_PALETTE,
        )
        t3.add_recessed_drawer_pull_front(
            b, center=(sx, 0.725, 0.44), width=0.58, height=0.42, thick=0.024,
            rot=(0.0, 0.0, math.pi), front_mat="wood", recess_mat="dark", pull_mat="brass",
            trim_mat="chrome", palette=_MKHS_T3_PALETTE,
        )

    # Arched Victorian-futurist gilded-brass open filigree pavilion enclosure (REPLACES mkhs_clear_glass!)
    for sx in (-1.18, -0.40, 0.40, 1.18):
        for sy in (-0.68, 0.68):
            t3.add_machined_anchor_flange(
                b, center=(sx, sy, 0.80), outer_r=0.062, inner_r=0.026, height=0.028,
                bolt_count=4, gusset_count=0, mat="brass", gasket_mat="dark", bolt_mat="chrome",
                palette=_MKHS_T3_PALETTE,
            )
            b.tube((sx, sy, 0.80), (sx, sy, 2.06), 0.022, "mkhs_champagne_brass", segs=10)
        arch_pts = [Vector((sx, -math.cos(a) * 0.68, 2.06 + math.sin(a) * 0.64))
                    for a in [math.pi * (i / 14.0) for i in range(15)]]
        b.sweep_polyline(arch_pts, radius=0.024, ring_segs=8, mat="mkhs_champagne_brass", bucket="smooth")
    b.tube((-1.18, 0.0, 2.70), (1.18, 0.0, 2.70), 0.028, "mkhs_brushed_gold", segs=12)
    # Fine horizontal gilded-brass conservatory lattice purlins & transom bars (ZERO translucent glass!)
    for hz in (1.16, 1.62, 2.04):
        for sy in (-0.68, 0.68):
            b.tube((-1.18, sy, hz), (1.18, sy, hz), 0.011, "mkhs_brushed_gold", segs=8)
        for sx in (-1.18, 1.18):
            b.tube((sx, -0.68, hz), (sx, 0.68, hz), 0.011, "mkhs_brushed_gold", segs=8)
    for mx in (-0.79, 0.0, 0.79):
        for sy in (-0.68, 0.68):
            b.tube((mx, sy, 0.82), (mx, sy, 2.04), 0.009, "mkhs_champagne_brass", segs=8)
    # Overhead warm botanical grow-light halo w/ Tier-3 optical emitters suspended beneath arch ridge
    b.box((0.0, 0.0, 2.54), (1.96, 0.16, 0.032), "mkhs_champagne_brass", bucket="fine")
    b.box((0.0, 0.0, 2.515), (1.88, 0.10, 0.018), "mkhs_emissive_champagne_warm", bucket="raw")
    for lx in (-0.64, 0.0, 0.64):
        t3.add_holo_projector_emitter_lens(
            b, center=(lx, 0.0, 2.52), radius=0.068, height=0.036, rot=(math.pi, 0.0, 0.0),
            housing_mat="brass", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_warm",
            palette=_MKHS_T3_PALETTE,
        )

    b.sphere((0.0, 0.0, 0.84), (1.06, 0.56, 0.18), "mkhs_soil_mulch", u_segs=18, v_segs=10)
    for rx, ry, rr in ((-0.58, 0.18, 0.16), (0.54, -0.14, 0.14), (0.04, 0.24, 0.15)):
        b.sphere((rx, ry, 0.94), (rr, rr * 0.8, rr * 0.6), "mkhs_travertine_sandstone", u_segs=10, v_segs=8)
    b.tapered_branch_sweep([Vector((0.0, 0.0, 0.92)), Vector((0.08, -0.04, 1.42)), Vector((-0.05, 0.05, 1.88))],
                           [0.10, 0.065, 0.032], ring_segs=8, mat="mkhs_olive_bark", gnarl=0.12)
    for cx, cy, cz, n_leaves, l_len, mat in (
        (0.0, 0.0, 1.82, 26, 0.34, "mkhs_foliage_olive"),
        (-0.66, -0.06, 1.02, 18, 0.44, "mkhs_foliage_fern"),
        (0.66, 0.04, 1.02, 18, 0.44, "mkhs_foliage_fern"),
        (0.0, -0.22, 1.00, 14, 0.38, "mkhs_foliage_fern"),
    ):
        for li in range(n_leaves):
            a = 2.0 * math.pi * li / n_leaves + (li % 3) * 0.22
            elev = 0.22 + 0.55 * ((li % 4) / 3.0)
            b.sculpted_leaf((cx, cy, cz), (math.cos(a), math.sin(a), elev), length=l_len, width=l_len * 0.28, arch=0.08, fold_v=0.014, mat=mat)


def build_mkhs_executive_conference_table_5m(b: HighSocietyMicroBuilder) -> None:
    """21. Tier-3 AAA 5m Concord Council boardroom table w/ walnut top, holo emitter & 8 tufted chairs (SmartObject parity)."""
    for sx in (-1.38, 1.38):
        b.chamfer_box((sx, 0.0, 0.04), (0.88, 0.72, 0.08), cut=0.14, mat="mkhs_dark_marble", bucket="heavy")
        t3.add_machined_anchor_flange(
            b, center=(sx, 0.0, 0.080), outer_r=0.38, inner_r=0.28, height=0.044,
            bolt_count=8, gusset_count=4, mat="brass", gasket_mat="dark", bolt_mat="chrome",
            palette=_MKHS_T3_PALETTE,
        )
        b.fluted_cylinder((sx, 0.0, 0.40), 0.34, 0.30, 0.66, n_flutes=16, flute_depth=0.018, mat="mkhs_champagne_brass")
        for sy_g, rz_g in ((-0.26, -math.pi * 0.5), (0.26, math.pi * 0.5)):
            t3.add_gusset_bracket_rib(
                b, center=(sx, sy_g, 0.52), length=0.22, height=0.20, thick=0.018, flange_w=0.056,
                lightening_holes=1, rot=(0.0, 0.0, rz_g), mat="brass", flange_mat="chrome", bolt_mat="dark",
                palette=_MKHS_T3_PALETTE,
            )
    b.box((0.0, 0.0, 0.22), (2.72, 0.24, 0.09), "mkhs_dark_marble", bucket="mech")
    t3.add_cable_gland_junction_box(
        b, center=(0.0, 0.0, 0.32), width=0.36, height=0.18, depth=0.18,
        glands_bottom=2, glands_side=2, box_mat="dark", lid_mat="brass", gasket_mat="dark",
        gland_mat="chrome", led_mat="emi_warm", palette=_MKHS_T3_PALETTE,
    )

    boat_pts = []
    for i in range(36):
        a = 2.0 * math.pi * i / 36
        bx = math.cos(a) * 2.48
        by = math.sin(a) * (0.78 - 0.14 * (math.cos(a) ** 2))
        boat_pts.append((bx, by))
    b.extrude_poly(boat_pts, 0.075, axis="Z", center=(0.0, 0.0, 0.76), mat="mkhs_walnut_timber", bucket="plate")
    b.chamfer_box((0.0, 0.0, 0.802), (3.42, 0.52, 0.018), cut=0.06, mat="mkhs_dark_marble", bucket="fine")
    b.chamfer_box((0.0, 0.0, 0.812), (3.32, 0.44, 0.012), cut=0.05, mat="mkhs_champagne_brass", bucket="fine")
    b.atlas_quad((-0.78, 0.0, 0.822), 1.32, 0.36, atlas="ui", region="nav_starchart", facing="+Z")
    b.atlas_quad((0.78, 0.0, 0.822), 1.32, 0.36, atlas="ui", region="military_radar", facing="+Z")
    t3.add_holo_projector_emitter_lens(
        b, center=(0.0, 0.0, 0.815), radius=0.11, height=0.028,
        housing_mat="brass", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_amber",
        palette=_MKHS_T3_PALETTE,
    )

    for ix, cx in enumerate((-1.42, -0.48, 0.48, 1.42)):
        b.luxury_chair((cx, -1.04, 0.0), yaw=math.pi + (0.06 if ix % 2 == 0 else -0.05), seat_mat="mkhs_velvet_fabric_cream", scale=0.96)
        b.luxury_chair((cx, 1.04, 0.0), yaw=(0.05 if ix % 2 == 0 else -0.06), seat_mat="mkhs_velvet_fabric_cream", scale=0.96)


def build_mkhs_illuminated_arch_portal_4m(b: HighSocietyMicroBuilder) -> None:
    """22. Tier-3 AAA Monumental 4m Concord gallery semicircular arch portal w/ coffered voussoirs, brass pilasters & astrolabe keystone."""
    # Twin stepped Nero Marquina plinth bases + fluted travertine piers (X=-1.82 & +1.82, Z=0..2.34)
    for sx in (-1.82, 1.82):
        out_x = 1.0 if sx > 0 else -1.0
        b.chamfer_box((sx, 0.0, 0.16), (0.78, 1.12, 0.32), cut=0.06, mat="mkhs_dark_marble", bucket="heavy")
        b.chamfer_box((sx, 0.0, 1.32), (0.64, 0.96, 2.00), cut=0.045, mat="mkhs_travertine_sandstone", bucket="plate")
        b.chamfer_box((sx, 0.0, 2.34), (0.74, 1.06, 0.14), cut=0.035, mat="mkhs_champagne_brass", bucket="mech")
        # Architectural coping cornice caps crowning both the base plinth (Z=0.33) & springline capital (Z=2.42)
        for sy_c in (-0.505, 0.505):
            t3.add_architectural_coping_drip_trim(
                b, center=(sx, sy_c, 0.335), length=0.76, width=0.13, height=0.058, joints=1,
                coping_mat="dark", trim_mat="brass", drip_mat="dark", cleat_mat="chrome",
                palette=_MKHS_T3_PALETTE,
            )
            t3.add_architectural_coping_drip_trim(
                b, center=(sx, sy_c * 0.96, 2.415), length=0.76, width=0.14, height=0.062, joints=1,
                coping_mat="brass", trim_mat="chrome", drip_mat="dark", cleat_mat="chrome",
                palette=_MKHS_T3_PALETTE,
            )
            # Bolted gilded bronze foundation anchor escutcheon plates on plinth front & rear faces
            t3.add_recessed_hex_bolt_plate(
                b, center=(sx, sy_c * 1.11, 0.16), width=0.38, height=0.18, thick=0.012,
                cols=3, rows=2, bolt_r=0.007, rot=((-math.pi * 0.5 if sy_c > 0 else math.pi * 0.5), 0.0, 0.0),
                plate_mat="brass", bolt_mat="chrome", recess_mat="dark", palette=_MKHS_T3_PALETTE,
            )
        # Vertical fluted brass accent pilasters w/ lathe-turned bases & capitals + aerospace gilded seam inlays!
        b.box((sx - out_x * 0.325, 0.0, 1.32), (0.025, 0.06, 1.94), "mkhs_emissive_champagne_warm", bucket="raw")
        for sy in (-0.49, 0.49):
            out_y = 1.0 if sy > 0 else -1.0
            for px_o in (-0.18, 0.18):
                b.fluted_cylinder((sx + px_o, sy, 1.32), 0.044, 0.040, 1.88, n_flutes=10, flute_depth=0.005, mat="mkhs_champagne_brass")
                b.ring((sx + px_o, sy, 0.38), 0.062, 0.042, 0.056, "mkhs_brushed_gold", segs=16, bucket="fine")
                b.ring((sx + px_o, sy, 2.26), 0.062, 0.040, 0.056, "mkhs_brushed_gold", segs=16, bucket="fine")
            # Vertical gilded seam inlay along pier center face
            t3.add_rivet_seam_strip(
                b, p0=(sx, sy + out_y * 0.002, 0.40), p1=(sx, sy + out_y * 0.002, 2.24),
                width=0.048, thick=0.008, pitch=0.18, rivet_r=0.005,
                up=(0.0, out_y, 0.0), strip_mat="brass", groove_mat="dark", rivet_mat="chrome",
                palette=_MKHS_T3_PALETTE,
            )
            # Decorative brass spandrel volute gussets anchoring the arch springline at Z=2.34!
            t3.add_gusset_bracket_rib(
                b, center=(sx - out_x * 0.30, sy * 0.72, 2.04), length=0.22, height=0.26, thick=0.020, flange_w=0.055,
                lightening_holes=1, rot=(0.0, 0.0, math.pi if out_x > 0 else 0.0),
                mat="brass", flange_mat="chrome", bolt_mat="dark", palette=_MKHS_T3_PALETTE,
            )
        # Outer pier flanks: recessed bronze climate louver vents + ceremonial credential keypad on +X pier!
        t3.add_angled_louver_vent_grille(
            b, center=(sx + out_x * 0.324, 0.0, 0.84), width=0.46, height=0.32, depth=0.034,
            blade_count=7, angle_deg=26.0, rot=(0.0, 0.0, math.pi * 0.5 if out_x > 0 else -math.pi * 0.5),
            frame_mat="brass", blade_mat="chrome", plenum_mat="dark", bolt_mat="chrome",
            palette=_MKHS_T3_PALETTE,
        )
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx + out_x * 0.324, 0.0, 1.72), width=0.40, height=0.34, thick=0.014,
            cols=3, rows=2, bolt_r=0.008, rot=(0.0, out_x * math.pi * 0.5, 0.0),
            plate_mat="brass", bolt_mat="chrome", recess_mat="dark", palette=_MKHS_T3_PALETTE,
        )
        if out_x > 0:
            t3.add_keypad_access_terminal(
                b, center=(sx - 0.324, -0.32, 1.24), width=0.15, height=0.24, depth=0.042,
                rot=(0.0, 0.0, -math.pi * 0.5), housing_mat="brass", recess_mat="dark",
                key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_warm", palette=_MKHS_T3_PALETTE,
            )

    # Grand semicircular coffered travertine & Carrara archivolt spanning clear 3.0m opening (center Z=2.34, R=1.50..2.12)!
    n_arch = 28
    r_in, r_out = 1.50, 2.12
    for i in range(n_arch):
        a0 = math.pi * (i / n_arch)
        a1 = math.pi * ((i + 1) / n_arch)
        am = 0.5 * (a0 + a1)
        ca, sa = math.cos(am), math.sin(am)
        seg_len = r_out * (a1 - a0) * 1.04
        # Outer alternating Carrara & travertine beveled voussoir arch block
        b.chamfer_box((ca * 1.81, 0.0, 2.34 + sa * 1.81), (0.62, 0.94, seg_len), cut=0.025,
                      mat="mkhs_marble_pearl_ceramic" if i % 2 == 0 else "mkhs_travertine_sandstone",
                      bucket="plate", rot=(0.0, -am, 0.0))
        # Stepped outer extrados champagne-brass archivolt molding rim
        b.chamfer_box((ca * 2.13, 0.0, 2.34 + sa * 2.13), (0.055, 1.00, seg_len * 1.03), cut=0.010,
                      mat="mkhs_champagne_brass", bucket="mech", rot=(0.0, -am, 0.0))
        # Inner continuous champagne-brass soffit rib, recessed warm glowing arch cove & coffered gold rosette bosses!
        b.box((ca * 1.51, 0.0, 2.34 + sa * 1.51), (0.035, 0.075, seg_len * 0.92), "mkhs_emissive_champagne_warm", bucket="raw", rot=(0.0, -am, 0.0))
        for sy in (-0.46, 0.46):
            b.box((ca * 1.54, sy, 2.34 + sa * 1.54), (0.06, 0.05, seg_len * 1.02), "mkhs_champagne_brass", bucket="fine", rot=(0.0, -am, 0.0))
        if i % 2 == 1:
            for sy_c in (-0.24, 0.24):
                b.chamfer_box((ca * 1.525, sy_c, 2.34 + sa * 1.525), (0.042, 0.24, seg_len * 0.72), cut=0.008,
                              mat="mkhs_dark_marble", bucket="fine", rot=(0.0, -am, 0.0))
                b.cylinder((ca * 1.508, sy_c, 2.34 + sa * 1.508), 0.045, 0.024, "mkhs_brushed_gold", segs=12,
                           bucket="fine", rot=(0.0, math.pi * 0.5 - am, 0.0))

    # Ornate projecting gilded-brass Concord Astrolabe keystone medallion crowning top of arch (Z=4.14, Y strictly <= ±0.60)!
    b.chamfer_box((0.0, 0.0, 4.14), (0.48, 1.12, 0.56), cut=0.06, mat="mkhs_brushed_gold", bucket="mech")
    for sy_k in (-0.545, 0.545):
        out_k = 1.0 if sy_k > 0 else -1.0
        t3.add_holo_projector_emitter_lens(
            b, center=(0.0, sy_k, 4.14), radius=0.170, height=0.052,
            rot=(-out_k * math.pi * 0.5, 0.0, 0.0), housing_mat="brass", baffle_mat="dark",
            ring_mat="chrome", emitter_mat="emi_cyan", palette=_MKHS_T3_PALETTE,
        )
        for bx in (-0.17, 0.17):
            for bz in (3.94, 4.34):
                b.hex_bolt((bx, sy_k + out_k * 0.018, bz), rot=(-out_k * math.pi * 0.5, 0.0, 0.0), radius=0.010, height=0.008, mat="mk_chrome", washer=False)


def build_mkhs_luxury_terrace_pergola_6m(b: HighSocietyMicroBuilder) -> None:
    """23. Tier-3 AAA 6m penthouse/sky-garden shade pergola w/ fluted columns, brass capital brackets & Fresnel lanterns."""
    for sx in (-2.76, 2.76):
        out_x = 1.0 if sx > 0 else -1.0
        for sy in (-1.56, 1.56):
            out_y = 1.0 if sy > 0 else -1.0
            b.chamfer_box((sx, sy, 0.28), (0.96, 0.96, 0.56), cut=0.06, mat="mkhs_marble_pearl_ceramic", bucket="heavy")
            b.chamfer_box((sx, sy, 0.57), (0.98, 0.98, 0.035), cut=0.06, mat="mkhs_champagne_brass", bucket="fine")
            b.box((sx, sy, 0.53), (0.82, 0.82, 0.04), "mkhs_soil_mulch", bucket="raw")
            t3.add_recessed_hex_bolt_plate(
                b, center=(sx, sy + out_y * 0.482, 0.28), width=0.38, height=0.20, thick=0.012,
                cols=3, rows=2, bolt_r=0.007, rot=(-out_y * math.pi * 0.5, 0.0, 0.0),
                plate_mat="brass", bolt_mat="chrome", recess_mat="dark", palette=_MKHS_T3_PALETTE,
            )
            t3.add_machined_anchor_flange(
                b, center=(sx, sy, 0.55), outer_r=0.25, inner_r=0.17, height=0.046,
                bolt_count=8, gusset_count=4, mat="brass", gasket_mat="dark", bolt_mat="chrome",
                palette=_MKHS_T3_PALETTE,
            )
            for fi in range(8):
                fa = 2.0 * math.pi * fi / 8
                b.sculpted_leaf((sx + math.cos(fa) * 0.24, sy + math.sin(fa) * 0.24, 0.56),
                                (math.cos(fa), math.sin(fa), 0.45), length=0.36, width=0.11, arch=0.06, mat="mkhs_foliage_fern")
            b.fluted_cylinder((sx, sy, 1.76), 0.19, 0.165, 2.46, n_flutes=12, flute_depth=0.012, mat="mkhs_travertine_sandstone")
            b.ring((sx, sy, 2.98), 0.22, 0.16, 0.08, "mkhs_champagne_brass", segs=18, bucket="mech")
            t3.add_gusset_bracket_rib(
                b, center=(sx - out_x * 0.16, sy, 2.74), length=0.28, height=0.26, thick=0.022, flange_w=0.064,
                lightening_holes=1, rot=(0.0, 0.0, math.pi if out_x > 0 else 0.0),
                mat="brass", flange_mat="chrome", bolt_mat="dark", palette=_MKHS_T3_PALETTE,
            )

    for sy in (-1.56, 1.56):
        out_y = 1.0 if sy > 0 else -1.0
        b.chamfer_box((0.0, sy, 3.16), (6.04, 0.26, 0.28), cut=0.025, mat="mkhs_dark_marble", bucket="heavy")
        b.box((0.0, sy, 3.01), (5.88, 0.28, 0.032), "mkhs_champagne_brass", bucket="fine")
        t3.add_rivet_seam_strip(
            b, p0=(-2.92, sy + out_y * 0.132, 3.16), p1=(2.92, sy + out_y * 0.132, 3.16),
            width=0.056, thick=0.008, pitch=0.28, rivet_r=0.005,
            up=(0.0, out_y, 0.0), strip_mat="brass", groove_mat="dark", rivet_mat="chrome",
            palette=_MKHS_T3_PALETTE,
        )
    for sx in (-2.76, 2.76):
        b.chamfer_box((sx, 0.0, 3.16), (0.26, 3.58, 0.28), cut=0.025, mat="mkhs_dark_marble", bucket="heavy")
        b.box((sx, 0.0, 3.01), (0.28, 3.42, 0.032), "mkhs_champagne_brass", bucket="fine")

    for li in range(14):
        lx = -2.34 + li * 0.36
        b.chamfer_box((lx, 0.0, 3.18), (0.065, 3.16, 0.20), cut=0.012, mat="mkhs_walnut_timber", bucket="mech", rot=(0.0, math.radians(24.0), 0.0))
    for gx in (-1.50, 0.0, 1.50):
        b.tube((gx, 0.0, 3.12), (gx, 0.0, 2.74), 0.014, "mkhs_brushed_gold", segs=10)
        t3.add_fresnel_strobe_beacon(
            b, center=(gx, 0.0, 2.40), radius=0.145, height=0.34, guard_posts=4,
            base_mat="brass", cage_mat="chrome", reflector_mat="brass", emitter_mat="emi_warm",
            palette=_MKHS_T3_PALETTE,
        )


def build_mkhs_ceremonial_banner_pylon_6m(b: HighSocietyMicroBuilder) -> None:
    """24. Tier-3 AAA 6m Concord Capitol avenue ceremonial standard w/ twin masts, anchor flanges, uplights & navy banners."""
    b.chamfer_box((0.0, 0.0, 0.14), (1.36, 1.04, 0.28), cut=0.22, mat="mkhs_dark_marble", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.52), (1.06, 0.78, 0.48), cut=0.16, mat="mkhs_travertine_sandstone", bucket="plate")
    b.chamfer_box((0.0, 0.0, 0.78), (1.12, 0.84, 0.05), cut=0.16, mat="mkhs_champagne_brass", bucket="mech")
    for sy_p, rx_p in ((-0.392, math.pi * 0.5), (0.392, -math.pi * 0.5)):
        t3.add_recessed_hex_bolt_plate(
            b, center=(0.0, sy_p, 0.52), width=0.52, height=0.24, thick=0.014,
            cols=3, rows=2, bolt_r=0.007, rot=(rx_p, 0.0, 0.0),
            plate_mat="brass", bolt_mat="chrome", recess_mat="dark", palette=_MKHS_T3_PALETTE,
        )
    for ux in (-0.42, 0.42):
        for uy in (-0.28, 0.28):
            t3.add_holo_projector_emitter_lens(
                b, center=(ux, uy, 0.805), radius=0.068, height=0.042,
                housing_mat="brass", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_warm",
                palette=_MKHS_T3_PALETTE,
            )

    for sx in (-0.22, 0.22):
        t3.add_machined_anchor_flange(
            b, center=(sx, 0.0, 0.805), outer_r=0.125, inner_r=0.068, height=0.052,
            bolt_count=6, gusset_count=0, mat="brass", gasket_mat="dark", bolt_mat="chrome",
            palette=_MKHS_T3_PALETTE,
        )
        b.cylinder((sx, 0.0, 3.16), 0.068, 4.74, "mkhs_champagne_brass", segs=16, bucket="smooth", r_top=0.048)
    b.box((0.0, 0.0, 3.16), (0.14, 0.045, 4.56), "mkhs_emissive_champagne_warm", bucket="raw")
    for rz in (1.64, 2.94, 4.24, 5.24):
        b.chamfer_box((0.0, 0.0, rz), (0.60, 0.18, 0.08), cut=0.02, mat="mkhs_brushed_gold", bucket="mech")
    for side_x in (-1.0, 1.0):
        t3.add_gusset_bracket_rib(
            b, center=(side_x * 0.24, 0.0, 4.86), length=0.22, height=0.24, thick=0.018, flange_w=0.052,
            lightening_holes=1, rot=(0.0, 0.0, 0.0 if side_x > 0 else math.pi),
            mat="brass", flange_mat="chrome", bolt_mat="dark", palette=_MKHS_T3_PALETTE,
        )

    b.ring((0.0, 0.0, 5.76), 0.28, 0.22, 0.044, "mkhs_brushed_gold", segs=28, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    b.ring((0.0, 0.0, 5.76), 0.20, 0.16, 0.032, "mkhs_champagne_brass", segs=24, bucket="fine", rot=(0.55, 0.45, 0.0))
    b.sphere((0.0, 0.0, 5.76), 0.095, "mkhs_emissive_holo_gold", u_segs=16, v_segs=12)
    b.cylinder((0.0, 0.0, 5.96), 0.025, 0.24, "mkhs_brushed_gold", segs=12, bucket="smooth", r_top=0.004)
    for si in range(8):
        sa = 2.0 * math.pi * si / 8
        b.tube((0.0, 0.0, 5.76), (math.cos(sa) * 0.36, 0.0, 5.76 + math.sin(sa) * 0.36), 0.012, "mkhs_brushed_gold", segs=8)

    b.tube((-0.92, 0.0, 5.12), (0.92, 0.0, 5.12), 0.026, "mkhs_brushed_gold", segs=12)
    for sx in (-0.94, 0.94):
        b.sphere((sx, 0.0, 5.12), 0.055, "mkhs_brushed_gold", u_segs=12, v_segs=8)

    for side in (-1.0, 1.0):
        bx_c = side * 0.64
        bm_s = b._bm("smooth")
        nx, nz = 6, 16
        grid = []
        for iz in range(nz + 1):
            tz = iz / nz
            z = 5.08 - tz * 3.12
            wy = math.sin(tz * 2.2 * math.pi + (0.0 if side > 0 else 1.2)) * 0.08 * (0.15 + 0.85 * tz)
            row = []
            for ix in range(nx + 1):
                tx = ix / nx
                x = bx_c + (tx - 0.5) * 0.52
                z_notch = z + (0.28 * (1.0 - abs(tx * 2.0 - 1.0)) if iz == nz else 0.0)
                row.append(bm_s.verts.new(b.xform @ Vector((x, wy, z_notch))))
            grid.append(row)
        faces = []
        for iz in range(nz):
            for ix in range(nx):
                try:
                    faces.append(bm_s.faces.new([grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix]]))
                except ValueError:
                    pass
        b._tag(faces, "mkhs_banner_fabric_navy")
        b.box((bx_c, 0.04, 3.65), (0.12, 0.015, 2.25), "mkhs_brushed_gold", bucket="fine")
        b.sphere((bx_c - 0.24, 0.0, 1.92), 0.036, "mkhs_brushed_gold", u_segs=10, v_segs=8)
        b.sphere((bx_c + 0.24, 0.0, 1.92), 0.036, "mkhs_brushed_gold", u_segs=10, v_segs=8)


# ===========================================================================
# CANONICAL 24-PART HIGH-SOCIETY & LUXURY CONCORD CIVIC CATALOG
# ===========================================================================
HIGH_SOCIETY_CATALOG: list[dict[str, Any]] = [
    # Group 1 — Monumental Plaza & Atrium Centerpieces (8)
    {"id": "mkhs_tiered_marble_fountain_6m",     "category": "1_plaza_atrium",    "builder": build_mkhs_tiered_marble_fountain_6m,     "dims": (6.00, 6.00, 3.62), "pivot": "base_center", "desc": "6m 3-tier Carrara marble & gilded-brass plaza fountain w/ rippling water & 12 laminar jet arcs"},
    {"id": "mkhs_gilded_astrolabe_sculpture_4m", "category": "1_plaza_atrium",    "builder": build_mkhs_gilded_astrolabe_sculpture_4m, "dims": (4.00, 4.00, 4.44), "pivot": "base_center", "desc": "4m kinetic Concord civic gilded-brass armillary astrolabe w/ nested rings & glowing gold core"},
    {"id": "mkhs_reflecting_pool_jet_basin_4m",  "category": "1_plaza_atrium",    "builder": build_mkhs_reflecting_pool_jet_basin_4m,  "dims": (4.00, 4.00, 1.18), "pivot": "base_center", "desc": "4m dark-marble & travertine reflecting pool module w/ warm cove glow & 5 brass jet water arcs"},
    {"id": "mkhs_sculpted_olive_tree_planter_3m","category": "1_plaza_atrium",    "builder": build_mkhs_sculpted_olive_tree_planter_3m,"dims": (2.88, 2.88, 3.44), "pivot": "base_center", "desc": "3m fluted travertine & brass planter w/ gnarled multi-limb olive tree & ~280 3D sage leaves"},
    {"id": "mkhs_curved_brass_glass_balustrade_4m","category":"1_plaza_atrium",   "builder": build_mkhs_curved_brass_glass_balustrade_4m,"dims":(4.02, 0.96, 1.18),"pivot": "base_center", "desc": "4m sweeping curved marble-curb, low-iron clear glass & champagne-brass atrium balustrade"},
    {"id": "mkhs_floating_glass_stair_flight_4m","category": "1_plaza_atrium",    "builder": build_mkhs_floating_glass_stair_flight_4m,"dims": (4.24, 2.18, 4.08), "pivot": "base_center", "desc": "4m floating luxury stair flight w/ twin brass stringers, 14 backlit marble/glass treads & rail"},
    {"id": "mkhs_ornate_halo_chandelier_4m",     "category": "1_plaza_atrium",    "builder": build_mkhs_ornate_halo_chandelier_4m,     "dims": (4.00, 4.00, 2.20), "pivot": "ceiling_top", "desc": "4m 3-tier Concord ballroom chandelier w/ gilded brass rings, 50 crystal prisms & glowing spire"},
    {"id": "mkhs_fluted_travertine_column_6m",   "category": "1_plaza_atrium",    "builder": build_mkhs_fluted_travertine_column_6m,   "dims": (1.44, 1.44, 6.00), "pivot": "base_center", "desc": "6m Neo-Classical fluted Roman travertine civic column w/ gilded capital & warm light bands"},

    # Group 2 — Luxury Lounge & Hospitality Furniture (8)
    {"id": "mkhs_curved_velvet_lounge_sofa_4m",  "category": "2_luxury_lounge",   "builder": build_mkhs_curved_velvet_lounge_sofa_4m,  "dims": (4.12, 1.92, 0.96), "pivot": "base_center", "desc": "4m sweeping curved emerald-velvet sky-lounge sofa w/ brass cove plinth, pillows & marble wings"},
    {"id": "mkhs_marble_brass_coffee_table_2m",  "category": "2_luxury_lounge",   "builder": build_mkhs_marble_brass_coffee_table_2m,  "dims": (2.02, 1.14, 0.80), "pivot": "base_center", "desc": "2m oval Carrara marble & fluted-brass coffee table styled w/ decanter, flutes, books & lantern"},
    {"id": "mkhs_concierge_reception_desk_4m",   "category": "2_luxury_lounge",   "builder": build_mkhs_concierge_reception_desk_4m,   "dims": (4.06, 1.54, 1.68), "pivot": "base_center", "desc": "4m five-star Capitol lobby concierge monolith w/ fluted brass slats, walnut top & twin consoles"},
    {"id": "mkhs_upscale_cocktail_bar_4m",       "category": "2_luxury_lounge",   "builder": build_mkhs_upscale_cocktail_bar_4m,       "dims": (4.00, 2.48, 2.60), "pivot": "base_center", "desc": "4m luxury dark-marble cocktail bar w/ 3 emerald-velvet stools & backlit 24-decanter brass gantry"},
    {"id": "mkhs_designer_accent_armchair_1m",   "category": "2_luxury_lounge",   "builder": build_mkhs_designer_accent_armchair_1m,   "dims": (1.12, 1.08, 0.96), "pivot": "base_center", "desc": "1m sculptural curved walnut-shell lounge armchair w/ brushed-brass swivel base & velvet cushions"},
    {"id": "mkhs_champagne_vip_booth_4m",        "category": "2_luxury_lounge",   "builder": build_mkhs_champagne_vip_booth_4m,        "dims": (4.00, 2.52, 2.38), "pivot": "base_center", "desc": "4m semicircular VIP champagne booth w/ arched walnut/brass privacy ribs, banquette & ice bucket"},
    {"id": "mkhs_sculptural_pendant_lamp_2m",    "category": "2_luxury_lounge",   "builder": build_mkhs_sculptural_pendant_lamp_2m,    "dims": (1.36, 1.36, 2.26), "pivot": "ceiling_top", "desc": "2m suspended gilded-brass orbital crescent pendant lamp cluster w/ 5 blown-glass warm globes"},
    {"id": "mkhs_indoor_water_wall_feature_4m",  "category": "2_luxury_lounge",   "builder": build_mkhs_indoor_water_wall_feature_4m,  "dims": (4.04, 0.96, 3.50), "pivot": "base_center", "desc": "4m luxury lobby cascading waterfall wall w/ stepped dark-marble catch basin & brass overflow weir"},

    # Group 3 — Civic Prestige & Gallery Accents (8)
    {"id": "mkhs_holo_art_pedestal_2m",          "category": "3_civic_gallery",   "builder": build_mkhs_holo_art_pedestal_2m,          "dims": (1.38, 1.38, 2.24), "pivot": "base_center", "desc": "2m museum Carrara marble & brass vitrine pedestal projecting a levitating golden holo sculpture"},
    {"id": "mkhs_velvet_stanchion_barrier_3m",   "category": "3_civic_gallery",   "builder": build_mkhs_velvet_stanchion_barrier_3m,   "dims": (3.12, 0.42, 1.04), "pivot": "base_center", "desc": "3m VIP gala brass & dark-marble stanchion set (3 dome-base posts + 2 sagging velvet ropes)"},
    {"id": "mkhs_brass_wayfinding_monolith_3m",  "category": "3_civic_gallery",   "builder": build_mkhs_brass_wayfinding_monolith_3m,  "dims": (1.16, 0.58, 3.22), "pivot": "base_center", "desc": "3m luxury Concord plaza marble & brass wayfinding obelisk w/ dual backlit screens & crest finial"},
    {"id": "mkhs_botanical_glass_terrarium_3m",  "category": "3_civic_gallery",   "builder": build_mkhs_botanical_glass_terrarium_3m,  "dims": (2.56, 1.54, 2.74), "pivot": "base_center", "desc": "3m arched gilded-brass & clear-glass indoor conservatory terrarium w/ dwarf olive & lush ferns"},
    {"id": "mkhs_executive_conference_table_5m", "category": "3_civic_gallery",   "builder": build_mkhs_executive_conference_table_5m, "dims": (4.98, 2.66, 1.12), "pivot": "base_center", "desc": "5m Concord Council boat-shaped walnut boardroom table w/ recessed holo screens & 8 chairs"},
    {"id": "mkhs_illuminated_arch_portal_4m",    "category": "3_civic_gallery",   "builder": build_mkhs_illuminated_arch_portal_4m,    "dims": (4.44, 1.14, 4.44), "pivot": "base_center", "desc": "4m monumental coffered travertine & marble gallery arch portal w/ gold keystone & warm LED cove"},
    {"id": "mkhs_luxury_terrace_pergola_6m",     "category": "3_civic_gallery",   "builder": build_mkhs_luxury_terrace_pergola_6m,     "dims": (6.48, 4.08, 3.34), "pivot": "base_center", "desc": "6m penthouse terrace shade pergola w/ 4 fluted columns, corner planters, 14 walnut louvers & lamps"},
    {"id": "mkhs_ceremonial_banner_pylon_6m",    "category": "3_civic_gallery",   "builder": build_mkhs_ceremonial_banner_pylon_6m,    "dims": (1.98, 1.04, 6.08), "pivot": "base_center", "desc": "6m Concord Capitol ceremonial avenue standard w/ twin brass masts, sunburst crest & navy banners"},
]

HIGH_SOCIETY_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in HIGH_SOCIETY_CATALOG}

MicroBuilder = HighSocietyMicroBuilder
MicroAssembler = mk.MicroAssembler
stamp = mk.stamp
stamp_line = mk.stamp_line
stamp_grid = mk.stamp_grid
_mesh_tri_count = mk._mesh_tri_count
_mesh_bounds = mk._mesh_bounds


def build_high_society_cache(
    theme_mats: dict[str, bpy.types.Material] | None = None,
    *,
    part_ids: list[str] | None = None,
    export_dir: str | None = None,
    verbose: bool = True,
) -> dict[str, bpy.types.Mesh]:
    """Builds, caches, and optionally exports all 24 High-Society Luxury Tier-1 GLBs & manifest."""
    mats = theme_mats if theme_mats is not None else build_theme_materials("concord_capitol")
    targets = HIGH_SOCIETY_CATALOG if part_ids is None else [HIGH_SOCIETY_BY_ID[pid] for pid in part_ids]

    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    for idx, spec in enumerate(targets, 1):
        pid = spec["id"]
        builder_fn: Callable[[HighSocietyMicroBuilder], None] = spec["builder"]
        mb = HighSocietyMicroBuilder(pid)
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
                f"[micro_kit_high_society] ({idx:02d}/{len(targets):02d}) {pid:38s} | "
                f"{tris:6,d} tris | {size[0]:.2f}x{size[1]:.2f}x{size[2]:.2f}m",
                flush=True,
            )

    if export_dir:
        manifest = {
            "library": "SpaceGame_Tier1_MicroKit_HighSociety",
            "version": "1.0",
            "part_count": len(manifest_parts),
            "total_unique_tris": total_tris,
            "avg_tris_per_part": round(total_tris / max(1, len(manifest_parts)), 1),
            "categories": sorted({p["category"] for p in manifest_parts}),
            "parts": manifest_parts,
        }
        mpath = os.path.join(export_dir, "micro_kit_high_society_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[micro_kit_high_society] Manifest written: {mpath} "
                f"({len(manifest_parts)} parts, {total_tris:,d} total unique tris)",
                flush=True,
            )

    return cache


if __name__ == "__main__":
    build_high_society_cache(build_theme_materials("concord_capitol"), export_dir=HIGH_SOCIETY_OUT_DIR)
