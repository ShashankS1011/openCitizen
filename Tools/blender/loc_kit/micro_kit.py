"""SpaceGame Shared Tier-1 Hyper-Detailed Micro-Subcomponent Library (`micro_kit.py`).

The hierarchical foundation of SpaceGame's modular architecture:
  - 50 engineered, aerospace-grade Tier-1 micro-subcomponents (`0.5 m - 4.0 m`,
    `3k - 16k` tris each, `300k - 500k` total unique micro-part tris) across 5 families:
      1. Structural Skeleton & Heavy Trusses (10)
      2. Armored Envelope & Facade Hardware (10)
      3. Sci-Fi Mechanical, Piping & Power (10)
      4. Lighting, Sensors & Communications (10)
      5. Navigable Interior & Tactical Hardware (10)
  - Real CC0 scanned PBR materials (`loc_kit.pbr_materials`) + crisp 2K atlas decals
    (`SourceAssets/pbr_library/decals/ui_screens_atlas.png` & `scifi_signage_atlas.png`).
  - Clean `MicroAssembler` & `stamp()` / `stamp_line()` / `stamp_grid()` API with
    true mesh-datablock instancing and per-instance material overrides for planet
    Climate x Wealth x Faction theming across ALL architectural cultures.

Compatible with Blender 4.2+ and Blender 5.x (Cycles / GLB export).
"""

from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path
from typing import Any, Callable

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

MICRO_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "micro_kit")
DECALS_DIR = os.path.join(PROJECT, "SourceAssets", "pbr_library", "decals")
UI_ATLAS_PATH = os.path.join(DECALS_DIR, "ui_screens_atlas.png")
SIGNAGE_ATLAS_PATH = os.path.join(DECALS_DIR, "scifi_signage_atlas.png")

# ---------------------------------------------------------------------------
# Exact Pixel-Accurate UV Regions for 2048x2048 UI & Signage Atlases
# ---------------------------------------------------------------------------
# 4x4 grid of 512x512 aerospace screens in ui_screens_atlas.png (Blender V=0 bottom)
UI_SCREEN_TILES: dict[str, tuple[int, int]] = {
    "nav_starchart":      (0, 0),  # NAV-01
    "hull_diag":          (1, 0),  # ENG-02
    "flight_departures":  (2, 0),  # PRT-03
    "deep_core_bore":     (3, 0),  # MIN-04
    "hydroponic":         (0, 1),  # BIO-05
    "military_radar":     (1, 1),  # TAC-06
    "reactor_core":       (2, 1),  # PWR-07
    "airlock_status":     (3, 1),  # LCK-08
    "cargo_manifest":     (0, 2),  # LOG-09
    "weather_atmo":       (1, 2),  # MET-10
    "subspace_comms":     (2, 2),  # COM-11
    "security_cam":       (3, 2),  # SEC-12
    "power_grid":         (0, 3),  # GRD-13
    "medbay_bio":         (1, 3),  # MED-14
    "ore_refinery":       (2, 3),  # REF-15
    "flight_hud":         (3, 3),  # FLT-16
}

# Exact px_rect [x0, y0, x1, y1] (top-down in 2048x2048) from generate_scifi_ui_decals.py
_SIGNAGE_PX_RECTS: dict[str, tuple[int, int, int, int]] = {
    "hangar_bay_01":       (24,   20,  1008,  388),
    "airlock_pressurized": (1040, 20,  2024,  388),
    "danger_high_voltage": (24,   412, 1008,  780),
    "mag_lock_deck":       (1040, 412, 2024,  780),
    "restricted_access":   (24,   804, 1008, 1172),
    "sector_07_transit":   (1040, 804, 2024, 1172),
    "hydro_dome_a":        (24,   1196, 1008, 1564),
    "deep_core_bore":      (1040, 1196, 2024, 1564),
    "chevron_band":        (0,    1604, 2048, 1796),
    "hazard_trim":         (0,    1832, 2048, 2024),
}


def get_ui_tile_uv(tile_key: str) -> tuple[float, float, float, float]:
    """Returns (u0, v0, u1, v1) in Blender UV space for a 4x4 tile in ui_screens_atlas.png."""
    tx, ty = UI_SCREEN_TILES.get(tile_key, (0, 0))
    pad = 0.004
    u0 = tx * 0.25 + pad
    u1 = (tx + 1) * 0.25 - pad
    v0 = 1.0 - (ty + 1) * 0.25 + pad
    v1 = 1.0 - ty * 0.25 - pad
    return (u0, v0, u1, v1)


def get_signage_uv(region_key: str) -> tuple[float, float, float, float]:
    """Returns (u0, v0, u1, v1) in Blender UV space for a plate in scifi_signage_atlas.png."""
    x0, y0, x1, y1 = _SIGNAGE_PX_RECTS.get(region_key, _SIGNAGE_PX_RECTS["hangar_bay_01"])
    s = 2048.0
    return (x0 / s, 1.0 - y1 / s, x1 / s, 1.0 - y0 / s)


# ---------------------------------------------------------------------------
# Hard-Surface Bevel Buckets & Canonical Material Slots
# ---------------------------------------------------------------------------
# (bevel_width_m, bevel_segments, sharp_angle_deg)
MICRO_BUCKETS: dict[str, tuple[float, int, float]] = {
    "heavy":  (0.020, 2, 26.0),  # Structural shoes, heavy armor surrounds, parapet caps
    "plate":  (0.011, 2, 25.0),  # Layered armor panels, cabinet housings, door frames
    "mech":   (0.0055, 2, 28.0), # Trusses, louvers, brackets, clevis yokes, flanges, consoles
    "fine":   (0.0022, 1, 32.0), # Fasteners, bolts, latches, wire cages, gauges, cable clamps
    "smooth": (0.0,   0, 56.0),  # Cylindrical pipes, chrome pistons, spheres, Bezier hoses, dishes, cushions
    "raw":    (0.0,   0, 32.0),  # Flat emissive lenses, glass panes, laser filaments
}

MICRO_SLOTS: list[str] = [
    "mk_armor_hull",
    "mk_gunmetal",
    "mk_steel_frame",
    "mk_steel_dark",
    "mk_chrome",
    "mk_ceramic_tile",
    "mk_interior_wall",
    "mk_concrete",
    "mk_accent_paint",
    "mk_accent_red",
    "mk_accent_blue",
    "mk_hazard_yellow",
    "mk_upholstery",
    "mk_grate",
    "mk_glass",
    "mk_emissive_cyan",
    "mk_emissive_amber",
    "mk_emissive_warm",
    "mk_emissive_red",
    "mk_ui_screen",
    "mk_signage_plate",
]
MICRO_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(MICRO_SLOTS)}


# ---------------------------------------------------------------------------
# Theme Presets & Real Scanned PBR Material Builder
# ---------------------------------------------------------------------------
MICRO_THEMES: dict[str, dict[str, Any]] = {
    "studio": {
        "climate": "none", "climate_amount": 0.0, "wealth": 0.78, "wear": 0.28,
        "armor_hull":    (0.58, 0.62, 0.68),
        "gunmetal":      (0.24, 0.27, 0.32),
        "steel_frame":   (0.35, 0.39, 0.45),
        "steel_dark":    (0.11, 0.13, 0.16),
        "interior_wall": (0.80, 0.83, 0.86),
        "concrete":      (0.46, 0.48, 0.51),
        "accent_paint":  (0.78, 0.38, 0.12),
        "accent_red":    (0.74, 0.13, 0.10),
        "accent_blue":   (0.14, 0.42, 0.64),
        "hazard_yellow": (0.94, 0.66, 0.10),
        "upholstery":    (0.17, 0.19, 0.23),
        "grate":         (0.40, 0.43, 0.47),
        "glass":         (0.60, 0.80, 0.90),
        "cyan":          (0.14, 0.88, 1.00),
        "amber":         (1.00, 0.58, 0.14),
        "warm":          (1.00, 0.92, 0.78),
        "red":           (1.00, 0.12, 0.08),
    },
    "military_sherman": {
        "climate": "arid", "climate_amount": 0.24, "wealth": 0.66, "wear": 0.46,
        "armor_hull":    (0.38, 0.41, 0.44),
        "gunmetal":      (0.22, 0.25, 0.29),
        "steel_frame":   (0.30, 0.33, 0.37),
        "steel_dark":    (0.10, 0.11, 0.14),
        "interior_wall": (0.64, 0.67, 0.70),
        "concrete":      (0.42, 0.43, 0.42),
        "accent_paint":  (0.62, 0.42, 0.18),
        "accent_red":    (0.72, 0.14, 0.10),
        "accent_blue":   (0.20, 0.36, 0.46),
        "hazard_yellow": (0.92, 0.62, 0.10),
        "upholstery":    (0.16, 0.18, 0.20),
        "grate":         (0.36, 0.38, 0.40),
        "glass":         (0.48, 0.66, 0.76),
        "cyan":          (0.16, 0.86, 0.98),
        "amber":         (1.00, 0.54, 0.10),
        "warm":          (1.00, 0.88, 0.68),
        "red":           (1.00, 0.12, 0.08),
    },
    "megacity_vesper": {
        "climate": "arctic", "climate_amount": 0.26, "wealth": 0.88, "wear": 0.18,
        "armor_hull":    (0.82, 0.86, 0.92),
        "gunmetal":      (0.24, 0.27, 0.32),
        "steel_frame":   (0.48, 0.54, 0.62),
        "steel_dark":    (0.12, 0.14, 0.18),
        "interior_wall": (0.86, 0.89, 0.93),
        "concrete":      (0.54, 0.58, 0.64),
        "accent_paint":  (0.16, 0.38, 0.58),
        "accent_red":    (0.78, 0.16, 0.14),
        "accent_blue":   (0.14, 0.48, 0.72),
        "hazard_yellow": (0.96, 0.68, 0.12),
        "upholstery":    (0.18, 0.22, 0.28),
        "grate":         (0.44, 0.48, 0.54),
        "glass":         (0.56, 0.78, 0.92),
        "cyan":          (0.12, 0.90, 1.00),
        "amber":         (1.00, 0.62, 0.16),
        "warm":          (1.00, 0.94, 0.82),
        "red":           (1.00, 0.14, 0.10),
    },
    "refinery_industrial": {
        "climate": "volcanic", "climate_amount": 0.28, "wealth": 0.48, "wear": 0.60,
        "armor_hull":    (0.44, 0.42, 0.39),
        "gunmetal":      (0.22, 0.23, 0.26),
        "steel_frame":   (0.36, 0.34, 0.32),
        "steel_dark":    (0.10, 0.10, 0.12),
        "interior_wall": (0.62, 0.60, 0.56),
        "concrete":      (0.36, 0.35, 0.34),
        "accent_paint":  (0.84, 0.36, 0.10),
        "accent_red":    (0.76, 0.14, 0.08),
        "accent_blue":   (0.16, 0.44, 0.56),
        "hazard_yellow": (0.96, 0.64, 0.08),
        "upholstery":    (0.18, 0.16, 0.15),
        "grate":         (0.42, 0.36, 0.32),
        "glass":         (0.58, 0.72, 0.76),
        "cyan":          (0.18, 0.84, 0.92),
        "amber":         (1.00, 0.48, 0.08),
        "warm":          (1.00, 0.84, 0.58),
        "red":           (1.00, 0.12, 0.06),
    },
    "interior_clean": {
        "climate": "none", "climate_amount": 0.0, "wealth": 0.86, "wear": 0.16,
        "armor_hull":    (0.72, 0.75, 0.80),
        "gunmetal":      (0.24, 0.27, 0.32),
        "steel_frame":   (0.38, 0.42, 0.48),
        "steel_dark":    (0.11, 0.13, 0.16),
        "interior_wall": (0.86, 0.88, 0.90),
        "concrete":      (0.44, 0.47, 0.50),
        "accent_paint":  (0.18, 0.44, 0.62),
        "accent_red":    (0.78, 0.14, 0.12),
        "accent_blue":   (0.16, 0.48, 0.72),
        "hazard_yellow": (0.94, 0.68, 0.12),
        "upholstery":    (0.18, 0.21, 0.26),
        "grate":         (0.36, 0.40, 0.44),
        "glass":         (0.64, 0.84, 0.94),
        "cyan":          (0.14, 0.90, 1.00),
        "amber":         (1.00, 0.60, 0.16),
        "warm":          (1.00, 0.93, 0.80),
        "red":           (1.00, 0.14, 0.10),
    },
}


def _make_atlas_material(
    mat_name: str,
    atlas_path: str,
    emission_strength: float = 3.2,
    roughness: float = 0.18,
    base_mult: float = 0.35,
) -> bpy.types.Material:
    """Creates an emissive UV-mapped material bound directly to a 2K decal/UI atlas."""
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
    bsdf.location = (300, 0)
    bsdf.inputs["Roughness"].default_value = roughness
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.55
    if bsdf.inputs.get("Emission Strength") is not None:
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-460, 0)

    if os.path.exists(atlas_path):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.location = (-180, 0)
        tex.extension = "CLIP"
        img_key = f"mk_atlas_{os.path.basename(atlas_path)}"
        img = bpy.data.images.get(img_key)
        if img is None:
            img = bpy.data.images.load(atlas_path, check_existing=True)
            img.name = img_key
        try:
            img.colorspace_settings.name = "sRGB"
        except Exception:
            pass
        tex.image = img
        nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])

        mix_dark = nt.nodes.new("ShaderNodeMix")
        mix_dark.data_type = "RGBA"
        mix_dark.blend_type = "MULTIPLY"
        mix_dark.location = (90, 120)
        mix_dark.inputs[0].default_value = 1.0
        mix_dark.inputs[7].default_value = (base_mult, base_mult, base_mult, 1.0)
        nt.links.new(tex.outputs["Color"], mix_dark.inputs[6])
        nt.links.new(mix_dark.outputs[2], bsdf.inputs["Base Color"])
        if bsdf.inputs.get("Emission Color") is not None:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.06, 0.14, 0.22, 1.0)
        if bsdf.inputs.get("Emission Color") is not None:
            bsdf.inputs["Emission Color"].default_value = (0.14, 0.85, 1.0, 1.0)

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_theme_materials(
    theme: str = "studio",
    *,
    climate: str | None = None,
    climate_amount: float | None = None,
    wealth: float | None = None,
    wear: float | None = None,
    overrides: dict[str, bpy.types.Material] | None = None,
) -> dict[str, bpy.types.Material]:
    """Builds and caches a full dictionary of all 21 Micro-Kit PBR materials for a theme.

    Uses Agent 2's real CC0 scanned PBR maps (`loc_kit.pbr_materials`) with:
      - Smooth gunmetal (`brushed_titanium` tinted (0.24, 0.27, 0.32))
      - Weathered `painted_steel`, `concrete_brutalist`, `interior_plaster`
      - Matte `canvas_tarp` upholstery/hoses (ZERO diamond-plate on smooth armor/trim/seats!)
      - `rusty_grate` strictly reserved for `mk_grate` floor/walkway grating
      - Real `ui_screens_atlas.png` & `scifi_signage_atlas.png` for displays & signs
    """
    cfg = dict(MICRO_THEMES.get(theme, MICRO_THEMES["studio"]))
    clim = cfg["climate"] if climate is None else climate
    camt = cfg["climate_amount"] if climate_amount is None else float(climate_amount)
    wlth = cfg["wealth"] if wealth is None else float(wealth)
    wr = cfg["wear"] if wear is None else float(wear)
    pfx = f"MK_{theme}_{clim}_{int(round(wlth * 100))}"

    mats: dict[str, bpy.types.Material] = {
        "mk_armor_hull": pbr.get_layered_material(
            f"{pfx}_armor_hull", "brushed_titanium",
            tint=cfg["armor_hull"], climate=clim, climate_amount=camt * 0.45,
            wealth=wlth, wear=wr * 0.85, uv_scale=0.65, triplanar=True,
            rough_bias=-0.04, metallic_override=0.72, bump_strength=0.42,
        ),
        "mk_gunmetal": pbr.get_layered_material(
            f"{pfx}_gunmetal", "brushed_titanium",
            tint=cfg["gunmetal"], climate=clim, climate_amount=camt * 0.38,
            wealth=wlth, wear=wr, uv_scale=0.75, triplanar=True,
            rough_bias=0.00, metallic_override=0.86, bump_strength=0.45,
        ),
        "mk_steel_frame": pbr.get_layered_material(
            f"{pfx}_steel_frame", "painted_steel",
            tint=cfg["steel_frame"], climate=clim, climate_amount=camt * 0.50,
            wealth=wlth * 0.92, wear=wr * 1.05, uv_scale=0.60, triplanar=True,
            rough_bias=0.04, metallic_override=0.76, bump_strength=0.58,
        ),
        "mk_steel_dark": pbr.get_layered_material(
            f"{pfx}_steel_dark", "brushed_titanium",
            tint=cfg["steel_dark"], climate=clim, climate_amount=camt * 0.30,
            wealth=wlth * 0.85, wear=wr * 0.90, uv_scale=0.75, triplanar=True,
            rough_bias=0.10, metallic_override=0.80, bump_strength=0.48,
        ),
        "mk_chrome": pbr.get_layered_material(
            f"{pfx}_chrome", "brushed_titanium",
            tint=(0.88, 0.91, 0.95), climate="none", climate_amount=0.0,
            wealth=0.95, wear=0.08, uv_scale=1.0, triplanar=True,
            rough_bias=-0.32, metallic_override=0.98, bump_strength=0.08,
        ),
        "mk_ceramic_tile": pbr.get_layered_material(
            f"{pfx}_ceramic_tile", "concrete_brutalist",
            tint=(0.17, 0.19, 0.22), climate=clim, climate_amount=camt * 0.35,
            wealth=wlth, wear=wr * 0.85, uv_scale=0.85, triplanar=True,
            rough_bias=-0.16, metallic_override=0.14, bump_strength=0.42,
        ),
        "mk_interior_wall": pbr.get_layered_material(
            f"{pfx}_interior_wall", "interior_plaster",
            tint=cfg["interior_wall"], climate="none", climate_amount=0.0,
            wealth=max(0.72, wlth), wear=wr * 0.45, uv_scale=0.65, triplanar=True,
            rough_bias=-0.16, metallic_override=0.06, bump_strength=0.26,
        ),
        "mk_concrete": pbr.get_layered_material(
            f"{pfx}_concrete", "concrete_brutalist",
            tint=cfg["concrete"], climate=clim, climate_amount=camt * 0.70,
            wealth=wlth * 0.85, wear=wr * 1.15, uv_scale=0.40, triplanar=True,
            rough_bias=0.04, metallic_override=0.0, bump_strength=0.95,
        ),
        "mk_accent_paint": pbr.get_layered_material(
            f"{pfx}_accent_paint", "painted_steel",
            tint=cfg["accent_paint"], climate=clim, climate_amount=camt * 0.32,
            wealth=wlth, wear=wr * 0.95, uv_scale=0.65, triplanar=True,
            rough_bias=-0.04, metallic_override=0.34, bump_strength=0.45,
        ),
        "mk_accent_red": pbr.get_layered_material(
            f"{pfx}_accent_red", "painted_steel",
            tint=cfg["accent_red"], climate=clim, climate_amount=camt * 0.25,
            wealth=wlth, wear=wr * 0.85, uv_scale=0.75, triplanar=True,
            rough_bias=-0.08, metallic_override=0.38, bump_strength=0.40,
        ),
        "mk_accent_blue": pbr.get_layered_material(
            f"{pfx}_accent_blue", "painted_steel",
            tint=cfg["accent_blue"], climate=clim, climate_amount=camt * 0.28,
            wealth=wlth, wear=wr * 0.85, uv_scale=0.75, triplanar=True,
            rough_bias=-0.06, metallic_override=0.42, bump_strength=0.42,
        ),
        "mk_hazard_yellow": pbr.get_layered_material(
            f"{pfx}_hazard_yellow", "painted_steel",
            tint=cfg["hazard_yellow"], climate=clim, climate_amount=camt * 0.25,
            wealth=wlth, wear=wr * 0.90, uv_scale=0.80, triplanar=True,
            rough_bias=-0.04, metallic_override=0.18, bump_strength=0.40,
        ),
        "mk_upholstery": pbr.get_layered_material(
            f"{pfx}_upholstery", "canvas_tarp",
            tint=cfg["upholstery"], climate="none", climate_amount=0.0,
            wealth=max(0.75, wlth), wear=wr * 0.45, uv_scale=1.6, triplanar=True,
            rough_bias=0.16, metallic_override=0.0, bump_strength=0.52,
        ),
        "mk_grate": pbr.get_layered_material(
            f"{pfx}_grate", "rusty_grate",
            tint=cfg["grate"], climate=clim, climate_amount=camt * 0.35,
            wealth=wlth * 0.85, wear=wr * 1.10, uv_scale=1.1, triplanar=True,
            rough_bias=0.02, metallic_override=0.80, bump_strength=1.05,
        ),
        "mk_glass": pbr.get_glass_material(
            f"{pfx}_glass", tint=cfg["glass"], roughness=0.05, ior=1.48,
        ),
        "mk_emissive_cyan": pbr.get_emissive_material(f"{pfx}_emi_cyan", cfg["cyan"], strength=7.5),
        "mk_emissive_amber": pbr.get_emissive_material(f"{pfx}_emi_amber", cfg["amber"], strength=8.2),
        "mk_emissive_warm": pbr.get_emissive_material(f"{pfx}_emi_warm", cfg["warm"], strength=9.2),
        "mk_emissive_red": pbr.get_emissive_material(f"{pfx}_emi_red", cfg["red"], strength=11.0),
        "mk_ui_screen": _make_atlas_material(
            f"{pfx}_ui_screen", UI_ATLAS_PATH, emission_strength=3.6, roughness=0.12, base_mult=0.22,
        ),
        "mk_signage_plate": _make_atlas_material(
            f"{pfx}_signage_plate", SIGNAGE_ATLAS_PATH, emission_strength=2.2, roughness=0.26, base_mult=0.65,
        ),
    }

    if overrides:
        mats.update(overrides)
    return mats


# ---------------------------------------------------------------------------
# High-Craft Hard-Surface Mechanical CAD Builder (`MicroBuilder`)
# ---------------------------------------------------------------------------
def _rot_mat(rot: tuple[float, float, float]) -> Matrix:
    if rot == (0.0, 0.0, 0.0):
        return Matrix.Identity(4)
    return Euler(rot, "XYZ").to_matrix().to_4x4()


def _cubic_bezier(p0: Vector, p1: Vector, p2: Vector, p3: Vector, t: float) -> Vector:
    u = 1.0 - t
    return (u * u * u) * p0 + (3.0 * u * u * t) * p1 + (3.0 * u * t * t) * p2 + (t * t * t) * p3


class MicroBuilder:
    """Engineered hard-surface CAD builder for Tier-1 hyper-detailed micro-subcomponents.

    Produces clean multi-bucket meshes with angle-limited BEVEL + smooth shading +
    set_sharp_from_angle + WEIGHTED_NORMAL, real fasteners, swept Bezier hoses,
    lathe surfaces, perforated 3D grating, and exact UV-mapped UI/signage decals.
    """

    def __init__(self, name: str):
        self.name = name
        self.buckets: dict[str, bmesh.types.BMesh] = {}
        self.atlas_quads: list[tuple[list[tuple[float, float, float]], str, tuple[float, float, float, float]]] = []
        self._xform_stack: list[Matrix] = [Matrix.Identity(4)]

    @property
    def xform(self) -> Matrix:
        return self._xform_stack[-1]

    def push_xform(self, mat4: Matrix) -> None:
        self._xform_stack.append(self._xform_stack[-1] @ mat4)

    def pop_xform(self) -> None:
        if len(self._xform_stack) > 1:
            self._xform_stack.pop()

    def _bm(self, bucket: str) -> bmesh.types.BMesh:
        bm = self.buckets.get(bucket)
        if bm is None:
            bm = bmesh.new()
            self.buckets[bucket] = bm
        return bm

    def _tag(self, faces, mat: str) -> None:
        idx = MICRO_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def _xf(self, m: Matrix) -> Matrix:
        return self.xform @ m

    # -- Core Solid Primitives --

    def box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: str = "mk_armor_hull",
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        bm = self._bm(bucket)
        sx, sy, sz = size
        if sx <= 1e-5 or sy <= 1e-5 or sz <= 1e-5:
            return
        m = self._xf(
            Matrix.Translation(Vector(center))
            @ _rot_mat(rot)
            @ Matrix.Diagonal((sx, sy, sz, 1.0))
        )
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def chamfer_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        cut: float = 0.05,
        mat: str = "mk_armor_hull",
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        axis: str = "Z",
    ) -> None:
        """Octagonal/45-degree chamfered architectural solid along the chosen extrusion axis."""
        sx, sy, sz = size
        if axis == "Z":
            hx, hy, c = sx * 0.5, sy * 0.5, min(cut, sx * 0.42, sy * 0.42)
            pts = [
                (-hx + c, -hy), (hx - c, -hy), (hx, -hy + c), (hx, hy - c),
                (hx - c, hy), (-hx + c, hy), (-hx, hy - c), (-hx, -hy + c),
            ]
            self.extrude_poly(pts, sz, axis="Z", center=center, mat=mat, bucket=bucket, rot=rot)
        elif axis == "Y":
            hx, hz, c = sx * 0.5, sz * 0.5, min(cut, sx * 0.42, sz * 0.42)
            pts = [
                (-hx + c, -hz), (hx - c, -hz), (hx, -hz + c), (hx, hz - c),
                (hx - c, hz), (-hx + c, hz), (-hx, hz - c), (-hx, -hz + c),
            ]
            self.extrude_poly(pts, sy, axis="Y", center=center, mat=mat, bucket=bucket, rot=rot)
        else:
            hy, hz, c = sy * 0.5, sz * 0.5, min(cut, sy * 0.42, sz * 0.42)
            pts = [
                (-hy + c, -hz), (hy - c, -hz), (hy, -hz + c), (hy, hz - c),
                (hy - c, hz), (-hy + c, hz), (-hy, hz - c), (-hy, -hz + c),
            ]
            self.extrude_poly(pts, sx, axis="X", center=center, mat=mat, bucket=bucket, rot=rot)

    def extrude_poly(
        self,
        pts_2d: list[tuple[float, float]],
        depth: float,
        axis: str = "Y",
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "mk_armor_hull",
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Extrudes a 2D polygon centered along axis ('X', 'Y', or 'Z') with outward normals."""
        if len(pts_2d) < 3 or depth <= 1e-5:
            return
        # Ensure CCW winding in 2D
        area = 0.0
        n = len(pts_2d)
        for i in range(n):
            x0, y0 = pts_2d[i]
            x1, y1 = pts_2d[(i + 1) % n]
            area += x0 * y1 - x1 * y0
        pts = list(pts_2d) if area >= 0.0 else list(reversed(pts_2d))

        hd = depth * 0.5
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)

        def _p3(a: float, b: float, d: float) -> Vector:
            if axis == "Z":
                return m @ Vector((a, b, d))
            elif axis == "Y":
                return m @ Vector((a, d, b))
            else:
                return m @ Vector((d, a, b))

        v0 = [bm.verts.new(_p3(a, b, -hd)) for a, b in pts]
        v1 = [bm.verts.new(_p3(a, b, +hd)) for a, b in pts]
        faces = []
        try:
            faces.append(bm.faces.new(list(reversed(v0)) if axis != "Y" else v0))
        except ValueError:
            pass
        try:
            faces.append(bm.faces.new(v1 if axis != "Y" else list(reversed(v1))))
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            try:
                if axis != "Y":
                    faces.append(bm.faces.new([v0[i], v0[j], v1[j], v1[i]]))
                else:
                    faces.append(bm.faces.new([v0[i], v1[i], v1[j], v0[j]]))
            except ValueError:
                pass
        self._tag(faces, mat)

    def tapered_prism(
        self,
        pts_bot: list[tuple[float, float]],
        pts_top: list[tuple[float, float]],
        z0: float,
        z1: float,
        mat: str = "mk_armor_hull",
        bucket: str = "plate",
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Creates a tapered lofted prism between two same-length XY polygons at z0 and z1."""
        n = len(pts_bot)
        if n < 3 or len(pts_top) != n:
            return
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)
        vb = [bm.verts.new(m @ Vector((x, y, z0))) for x, y in pts_bot]
        vt = [bm.verts.new(m @ Vector((x, y, z1))) for x, y in pts_top]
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
        self._tag(faces, mat)

    def cylinder(
        self,
        center: tuple[float, float, float],
        radius: float,
        height: float,
        mat: str = "mk_gunmetal",
        segs: int = 20,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        r_top: float | None = None,
        cap_ends: bool = True,
    ) -> None:
        if radius <= 1e-5 or height <= 1e-5:
            return
        bm = self._bm(bucket)
        rt = radius if r_top is None else max(1e-5, r_top)
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        res = bmesh.ops.create_cone(
            bm,
            cap_ends=cap_ends,
            cap_tris=False,
            segments=segs,
            radius1=radius,
            radius2=rt,
            depth=height,
            matrix=m,
        )
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def sphere(
        self,
        center: tuple[float, float, float],
        radius: float | tuple[float, float, float],
        mat: str = "mk_armor_hull",
        u_segs: int = 28,
        v_segs: int = 18,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        bm = self._bm(bucket)
        if isinstance(radius, (int, float)):
            rx = ry = rz = float(radius)
        else:
            rx, ry, rz = float(radius[0]), float(radius[1]), float(radius[2])
        m = self._xf(
            Matrix.Translation(Vector(center))
            @ _rot_mat(rot)
            @ Matrix.Diagonal((rx, ry, rz, 1.0))
        )
        res = bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=1.0, matrix=m)
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def beam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float,
        depth: float,
        mat: str = "mk_steel_frame",
        bucket: str = "mech",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-4:
            return
        mid = (v0 + v1) * 0.5
        q = d.normalized().to_track_quat("Z", "Y")
        m = self._xf(Matrix.Translation(mid) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((width, depth, length, 1.0)))
        bm = self._bm(bucket)
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def tube(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float,
        mat: str = "mk_gunmetal",
        segs: int = 16,
        bucket: str = "smooth",
        r1: float | None = None,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-4:
            return
        mid = (v0 + v1) * 0.5
        q = d.normalized().to_track_quat("Z", "Y")
        m = self._xf(Matrix.Translation(mid) @ q.to_matrix().to_4x4())
        bm = self._bm(bucket)
        res = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segs,
            radius1=radius, radius2=(radius if r1 is None else r1),
            depth=length, matrix=m,
        )
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def ring(
        self,
        center: tuple[float, float, float],
        r_out: float,
        r_in: float,
        height: float,
        mat: str = "mk_gunmetal",
        segs: int = 24,
        bucket: str = "mech",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Hollow machined annular ring / flange collar / shroud barrel along local Z."""
        if r_out <= r_in + 1e-4 or height <= 1e-5:
            return
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)
        hz = height * 0.5
        ob, ot, ib, it = [], [], [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            ob.append(bm.verts.new(m @ Vector((ca * r_out, sa * r_out, -hz))))
            ot.append(bm.verts.new(m @ Vector((ca * r_out, sa * r_out, +hz))))
            ib.append(bm.verts.new(m @ Vector((ca * r_in, sa * r_in, -hz))))
            it.append(bm.verts.new(m @ Vector((ca * r_in, sa * r_in, +hz))))
        faces = []
        for i in range(segs):
            j = (i + 1) % segs
            for quad in (
                (ob[i], ob[j], ot[j], ot[i]),  # outer wall
                (ib[j], ib[i], it[i], it[j]),  # inner wall
                (ot[i], ot[j], it[j], it[i]),  # top annular cap
                (ib[i], ib[j], ob[j], ob[i]),  # bottom annular cap
            ):
                try:
                    faces.append(bm.faces.new(quad))
                except ValueError:
                    pass
        self._tag(faces, mat)

    def lathe(
        self,
        profile_rz: list[tuple[float, float]],
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        segs: int = 28,
        mat: str = "mk_armor_hull",
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        closed: bool = True,
    ) -> None:
        """Revolves an (r, z) profile around local Z to create parabolic dishes, cones, domes, valves."""
        if len(profile_rz) < 2:
            return
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)
        rings = []
        for r, z in profile_rz:
            rr = max(0.001, float(r))
            ring_v = []
            for i in range(segs):
                a = 2.0 * math.pi * i / segs
                ring_v.append(bm.verts.new(m @ Vector((math.cos(a) * rr, math.sin(a) * rr, z))))
            rings.append(ring_v)
        faces = []
        n_rings = len(rings)
        stop = n_rings if closed else n_rings - 1
        for ri in range(stop):
            r0 = rings[ri]
            r1 = rings[(ri + 1) % n_rings]
            for i in range(segs):
                j = (i + 1) % segs
                try:
                    faces.append(bm.faces.new([r0[i], r0[j], r1[j], r1[i]]))
                except ValueError:
                    pass
        if not closed:
            try:
                faces.append(bm.faces.new(list(reversed(rings[0]))))
            except ValueError:
                pass
            try:
                faces.append(bm.faces.new(rings[-1]))
            except ValueError:
                pass
        self._tag(faces, mat)

    def sweep_polyline(
        self,
        pts: list[Vector],
        radius: float,
        ring_segs: int = 12,
        mat: str = "mk_upholstery",
        bucket: str = "smooth",
        cap_ends: bool = True,
    ) -> None:
        """Sweeps a smooth circular tube along an arbitrary 3D polyline using parallel transport frames."""
        if len(pts) < 2:
            return
        bm = self._bm(bucket)
        tangents: list[Vector] = []
        for i, p in enumerate(pts):
            if i == 0:
                t = pts[1] - pts[0]
            elif i == len(pts) - 1:
                t = pts[-1] - pts[-2]
            else:
                t = pts[i + 1] - pts[i - 1]
            tangents.append(t.normalized() if t.length > 1e-6 else Vector((0.0, 0.0, 1.0)))

        # Initial orthonormal frame
        t0 = tangents[0]
        ref = Vector((0.0, 0.0, 1.0)) if abs(t0.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        u = t0.cross(ref).normalized()
        v = t0.cross(u).normalized()

        rings = []
        for idx, (p, t) in enumerate(zip(pts, tangents)):
            if idx > 0:
                # Parallel transport frame update
                prev_t = tangents[idx - 1]
                axis = prev_t.cross(t)
                if axis.length > 1e-6:
                    ang = math.acos(max(-1.0, min(1.0, prev_t.dot(t))))
                    rm = Matrix.Rotation(ang, 3, axis.normalized())
                    u = (rm @ u).normalized()
                    v = t.cross(u).normalized()
            ring_v = []
            for s in range(ring_segs):
                a = 2.0 * math.pi * s / ring_segs
                co = p + (u * math.cos(a) + v * math.sin(a)) * radius
                ring_v.append(bm.verts.new(self.xform @ co))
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

    def bezier_hose(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        p2: tuple[float, float, float],
        p3: tuple[float, float, float],
        radius: float = 0.028,
        segs: int = 20,
        ring_segs: int = 12,
        mat: str = "mk_upholstery",
        clamp_mat: str = "mk_gunmetal",
        n_clamps: int = 2,
        add_fittings: bool = True,
    ) -> None:
        """Swept cubic Bezier hydraulic hose / braided cable with metallic retention clamps & end-fittings."""
        v0, v1, v2, v3 = Vector(p0), Vector(p1), Vector(p2), Vector(p3)
        pts = [_cubic_bezier(v0, v1, v2, v3, i / segs) for i in range(segs + 1)]
        self.sweep_polyline(pts, radius=radius, ring_segs=ring_segs, mat=mat, bucket="smooth")

        def _collar_at(idx: int, r_mult: float, length: float, m_name: str, seg_n: int = 12) -> None:
            p = pts[idx]
            i0 = max(0, idx - 1)
            i1 = min(len(pts) - 1, idx + 1)
            t = (pts[i1] - pts[i0]).normalized()
            q = t.to_track_quat("Z", "Y").to_euler()
            self.cylinder(tuple(p), radius * r_mult, length, m_name, segs=seg_n, bucket="fine", rot=tuple(q))

        if add_fittings:
            _collar_at(0, 1.48, radius * 2.4, clamp_mat, seg_n=8)
            _collar_at(len(pts) - 1, 1.48, radius * 2.4, clamp_mat, seg_n=8)
        for ci in range(n_clamps):
            idx = int(round((ci + 1) * segs / (n_clamps + 1)))
            _collar_at(idx, 1.36, radius * 1.4, clamp_mat, seg_n=10)

    # -- Engineered Aerospace Mechanical Assemblies --

    def ibeam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        depth: float,
        flange_w: float,
        web_t: float = 0.04,
        flange_t: float = 0.045,
        mat: str = "mk_steel_frame",
        bucket: str = "mech",
        roll_deg: float = 0.0,
    ) -> None:
        """True 3-piece structural H/I-beam with twin wide flanges and recessed central web."""
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-4:
            return
        mid = (v0 + v1) * 0.5
        q = d.normalized().to_track_quat("Z", "Y")
        m_local = Matrix.Translation(mid) @ q.to_matrix().to_4x4() @ Matrix.Rotation(math.radians(roll_deg), 4, "Z")
        self.push_xform(m_local)
        self.box((0.0, 0.0, 0.0), (web_t, max(0.01, depth - flange_t * 1.6), length), mat, bucket=bucket)
        for sy in (-1.0, 1.0):
            self.box((0.0, sy * (depth - flange_t) * 0.5, 0.0), (flange_w, flange_t, length), mat, bucket=bucket)
        self.pop_xform()

    def c_channel(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        depth: float,
        flange_w: float,
        thick: float = 0.032,
        mat: str = "mk_steel_frame",
        bucket: str = "mech",
        roll_deg: float = 0.0,
    ) -> None:
        """True structural steel C-channel stringer."""
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-4:
            return
        mid = (v0 + v1) * 0.5
        q = d.normalized().to_track_quat("Z", "Y")
        m_local = Matrix.Translation(mid) @ q.to_matrix().to_4x4() @ Matrix.Rotation(math.radians(roll_deg), 4, "Z")
        self.push_xform(m_local)
        self.box((-flange_w * 0.5 + thick * 0.5, 0.0, 0.0), (thick, depth, length), mat, bucket=bucket)
        for sy in (-1.0, 1.0):
            self.box((0.0, sy * (depth - thick) * 0.5, 0.0), (flange_w, thick, length), mat, bucket=bucket)
        self.pop_xform()

    def hex_bolt(
        self,
        center: tuple[float, float, float],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        radius: float = 0.022,
        height: float = 0.016,
        mat: str = "mk_gunmetal",
        washer: bool = True,
    ) -> None:
        """Real 6-sided machined hex fastener bolt head with optional washer collar."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        if washer:
            self.cylinder((0.0, 0.0, height * 0.16), radius * 1.38, height * 0.32, "mk_steel_dark", segs=12, bucket="fine")
        self.cylinder((0.0, 0.0, height * 0.58), radius, height * 0.85, mat, segs=6, bucket="fine")
        self.pop_xform()

    def bolt_row(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        count: int,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        radius: float = 0.020,
        height: float = 0.014,
        mat: str = "mk_gunmetal",
        washer: bool = True,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        for i in range(max(1, count)):
            t = 0.5 if count == 1 else i / (count - 1)
            p = v0.lerp(v1, t)
            self.hex_bolt(tuple(p), rot=rot, radius=radius, height=height, mat=mat, washer=washer)

    def bolt_circle(
        self,
        center: tuple[float, float, float],
        ring_r: float,
        count: int,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        bolt_r: float = 0.018,
        bolt_h: float = 0.016,
        mat: str = "mk_gunmetal",
    ) -> None:
        """Circular flange bolt ring oriented in the XY plane of local `rot` (bolts point +Z)."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        for i in range(count):
            a = 2.0 * math.pi * i / count
            self.hex_bolt((math.cos(a) * ring_r, math.sin(a) * ring_r, 0.0), radius=bolt_r, height=bolt_h, mat=mat, washer=False)
        self.pop_xform()

    def flange_joint(
        self,
        center: tuple[float, float, float],
        rot: tuple[float, float, float],
        pipe_r: float,
        mat: str = "mk_gunmetal",
        bolt_count: int = 8,
    ) -> None:
        """Twin bolted circular pipe flange discs with central gasket ring and hex bolts."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        fr = pipe_r * 1.48
        ft = max(0.022, pipe_r * 0.24)
        self.cylinder((0.0, 0.0, -ft * 0.62), fr, ft, mat, segs=20, bucket="mech")
        self.cylinder((0.0, 0.0, +ft * 0.62), fr, ft, mat, segs=20, bucket="mech")
        self.cylinder((0.0, 0.0, 0.0), fr * 0.94, ft * 0.34, "mk_steel_dark", segs=20, bucket="fine")
        br = max(0.010, pipe_r * 0.13)
        ring_r = pipe_r * 1.26
        for i in range(bolt_count):
            a = 2.0 * math.pi * i / bolt_count
            bx, by = math.cos(a) * ring_r, math.sin(a) * ring_r
            self.cylinder((bx, by, 0.0), br, ft * 2.55, "mk_chrome", segs=6, bucket="fine")
        self.pop_xform()

    def handwheel_valve(
        self,
        center: tuple[float, float, float],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        radius: float = 0.14,
        mat: str = "mk_accent_red",
    ) -> None:
        """Spoked industrial shutoff handwheel valve with stem, packing nut, hub & rim."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        # Valve body bonnet + packing nut + stem along +Z
        self.cylinder((0.0, 0.0, 0.02), radius * 0.36, 0.06, "mk_gunmetal", segs=12, bucket="mech")
        self.cylinder((0.0, 0.0, 0.07), radius * 0.24, 0.05, "mk_chrome", segs=6, bucket="fine")
        self.cylinder((0.0, 0.0, 0.13), radius * 0.12, 0.12, "mk_chrome", segs=12, bucket="smooth")
        # Wheel hub + 5 spokes + torus-like rim
        wz = 0.18
        self.cylinder((0.0, 0.0, wz), radius * 0.22, 0.036, mat, segs=12, bucket="fine")
        n_rim = 20
        pts = [Vector((math.cos(2.0 * math.pi * i / n_rim) * radius,
                       math.sin(2.0 * math.pi * i / n_rim) * radius, wz)) for i in range(n_rim + 1)]
        self.sweep_polyline(pts, radius=max(0.012, radius * 0.11), ring_segs=10, mat=mat, bucket="smooth", cap_ends=False)
        for i in range(5):
            a = 2.0 * math.pi * i / 5
            self.tube((0.0, 0.0, wz), (math.cos(a) * radius, math.sin(a) * radius, wz),
                      max(0.009, radius * 0.075), mat, segs=8, bucket="smooth")
        self.pop_xform()

    def pressure_gauge(
        self,
        center: tuple[float, float, float],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        radius: float = 0.065,
        glow_mat: str = "mk_emissive_cyan",
    ) -> None:
        """Machined cylindrical industrial pressure gauge with stem, bezel, dial & glowing indicator."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        # Stem downwards (-Y), face pointing -Y? Local Z points out of dial face
        self.cylinder((0.0, 0.0, 0.0), radius, radius * 0.65, "mk_gunmetal", segs=18, bucket="mech")
        self.ring((0.0, 0.0, radius * 0.34), radius * 1.06, radius * 0.86, radius * 0.18, "mk_chrome", segs=18, bucket="fine")
        self.cylinder((0.0, 0.0, radius * 0.28), radius * 0.85, 0.008, "mk_steel_dark", segs=16, bucket="raw")
        self.box((0.0, radius * 0.22, radius * 0.34), (radius * 0.10, radius * 0.58, 0.008), glow_mat, bucket="raw", rot=(0.0, 0.0, 0.55))
        self.cylinder((0.0, 0.0, radius * 0.35), radius * 0.14, 0.012, "mk_accent_red", segs=8, bucket="fine")
        self.cylinder((0.0, -radius * 1.25, 0.0), radius * 0.22, radius * 0.70, "mk_chrome", segs=8, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        self.pop_xform()

    def clevis_yoke(
        self,
        center: tuple[float, float, float],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        width: float = 0.28,
        depth: float = 0.26,
        pin_r: float = 0.048,
        mat: str = "mk_steel_frame",
    ) -> None:
        """Heavy forged U-clevis bracket with twin ears, boss rings & machined cross-pin (extends +Z)."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        ear_t = max(0.038, width * 0.22)
        self.box((0.0, 0.0, 0.0), (width, depth * 0.72, ear_t * 1.3), mat, bucket="mech")
        for sx in (-1.0, 1.0):
            ex = sx * (width * 0.5 - ear_t * 0.5)
            self.box((ex, 0.0, depth * 0.45), (ear_t, depth * 0.70, depth * 0.82), mat, bucket="mech")
            self.cylinder((ex, 0.0, depth * 0.78), depth * 0.35, ear_t * 1.08, mat, segs=16, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        # Machined steel cross-pin + retaining snap collars
        self.cylinder((0.0, 0.0, depth * 0.78), pin_r, width * 1.28, "mk_chrome", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        for sx in (-1.0, 1.0):
            self.cylinder((sx * width * 0.60, 0.0, depth * 0.78), pin_r * 1.28, 0.024, "mk_gunmetal", segs=12, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        self.pop_xform()

    def perforated_grate(
        self,
        center: tuple[float, float, float],
        sx: float,
        sy: float,
        thick: float = 0.045,
        cell_x: float = 0.18,
        cell_y: float = 0.14,
        bar_t: float = 0.018,
        mat: str = "mk_grate",
        frame_mat: str = "mk_gunmetal",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """True 3D open-bar industrial floor grating so sub-floor pipes/structure show right through!"""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        # Perimeter frame bars
        ft = max(0.032, bar_t * 1.9)
        for sy_s in (-1.0, 1.0):
            self.box((0.0, sy_s * (sy - ft) * 0.5, 0.0), (sx, ft, thick * 1.15), frame_mat, bucket="fine")
        for sx_s in (-1.0, 1.0):
            self.box((sx_s * (sx - ft) * 0.5, 0.0, 0.0), (ft, sy - ft * 1.8, thick * 1.15), frame_mat, bucket="fine")
        # Bearing bars along X
        ny = max(2, int((sy - ft * 2.0) / cell_y))
        for i in range(1, ny):
            ly = -sy * 0.5 + ft + (sy - ft * 2.0) * (i / ny)
            self.box((0.0, ly, 0.0), (sx - ft * 1.8, bar_t, thick), mat, bucket="fine")
        # Cross twist-bars along Y
        nx = max(2, int((sx - ft * 2.0) / cell_x))
        for i in range(1, nx):
            lx = -sx * 0.5 + ft + (sx - ft * 2.0) * (i / nx)
            self.box((lx, 0.0, thick * 0.18), (bar_t * 0.78, sy - ft * 1.8, thick * 0.55), mat, bucket="fine")
        self.pop_xform()

    def louver_slats(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        depth: float,
        count: int,
        angle_deg: float = 28.0,
        mat: str = "mk_gunmetal",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Multi-blade angled aerodynamic HVAC louver slat bank facing -Y."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        step = height / max(1, count)
        blade_t = max(0.016, min(0.032, step * 0.22))
        for i in range(count):
            lz = -height * 0.5 + (i + 0.5) * step
            self.box((0.0, 0.0, lz), (width, depth, blade_t), mat, bucket="mech", rot=(math.radians(angle_deg), 0.0, 0.0))
        self.pop_xform()

    def contoured_cushion(
        self,
        center: tuple[float, float, float],
        width: float,
        depth: float,
        thick: float,
        bolster_h: float = 0.025,
        curve_y: float = 0.02,
        nx: int = 8,
        ny: int = 8,
        mat: str = "mk_upholstery",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Smoothly contoured, bolstered ergonomic seat/backrest cushion (zero blocky rectangles!)."""
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm("smooth")
        top_grid = []
        bot_grid = []
        for iy in range(ny + 1):
            ty = iy / ny
            u_y = ty * 2.0 - 1.0  # -1..+1
            row_t = []
            row_b = []
            for ix in range(nx + 1):
                tx = ix / nx
                u_x = tx * 2.0 - 1.0  # -1..+1
                # Rounded corner silhouette
                r2 = max(0.0, 1.0 - 0.14 * (u_x ** 4 + u_y ** 4))
                x = u_x * width * 0.5 * (0.92 + 0.08 * r2)
                y = u_y * depth * 0.5 * (0.92 + 0.08 * r2)
                # Edge pillow roll-off + side ergonomic bolsters
                edge = max(0.0, 1.0 - (u_x ** 4) * 0.65 - (u_y ** 4) * 0.65)
                bolster = bolster_h * (u_x * u_x) * (1.0 - 0.5 * u_y * u_y)
                arch = curve_y * (1.0 - u_y * u_y)
                zt = thick * 0.5 * (0.35 + 0.65 * edge) + bolster + arch
                zb = -thick * 0.5 * (0.45 + 0.55 * edge) + arch * 0.5
                row_t.append(bm.verts.new(m @ Vector((x, y, zt))))
                row_b.append(bm.verts.new(m @ Vector((x, y, zb))))
            top_grid.append(row_t)
            bot_grid.append(row_b)

        faces = []
        for iy in range(ny):
            for ix in range(nx):
                try:
                    faces.append(bm.faces.new([top_grid[iy][ix], top_grid[iy][ix + 1], top_grid[iy + 1][ix + 1], top_grid[iy + 1][ix]]))
                    faces.append(bm.faces.new([bot_grid[iy][ix], bot_grid[iy + 1][ix], bot_grid[iy + 1][ix + 1], bot_grid[iy][ix + 1]]))
                except ValueError:
                    pass
        # Stitch perimeter rim smoothly
        for ix in range(nx):
            for row_i, flip in ((0, False), (ny, True)):
                a, b, c, d = bot_grid[row_i][ix], bot_grid[row_i][ix + 1], top_grid[row_i][ix + 1], top_grid[row_i][ix]
                try:
                    faces.append(bm.faces.new([a, b, c, d] if not flip else [b, a, d, c]))
                except ValueError:
                    pass
        for iy in range(ny):
            for col_i, flip in ((0, True), (nx, False)):
                a, b, c, d = bot_grid[iy][col_i], bot_grid[iy + 1][col_i], top_grid[iy + 1][col_i], top_grid[iy][col_i]
                try:
                    faces.append(bm.faces.new([a, b, c, d] if not flip else [b, a, d, c]))
                except ValueError:
                    pass
        self._tag(faces, mat)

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
        """Emits a crisp UV-mapped quad pointing at an exact sub-rect of ui_screens_atlas or scifi_signage_atlas."""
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
            uv_rect = get_ui_tile_uv(region)
        else:
            mat = "mk_signage_plate"
            uv_rect = get_signage_uv(region)
        self.atlas_quads.append((pts, mat, uv_rect))

    # -- Finalization: Bevel + Smooth + set_sharp_from_angle + WEIGHTED_NORMAL --

    def _build_bucket_obj(self, bucket: str, bm: bmesh.types.BMesh, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for slot_name in MICRO_SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg = MICRO_BUCKETS[bucket]
        if b_width > 0.0 and b_segs > 0:
            bev = obj.modifiers.new("Bevel", "BEVEL")
            bev.width = b_width
            bev.segments = b_segs
            bev.limit_method = "ANGLE"
            bev.angle_limit = math.radians(angle_deg)
            bev.harden_normals = False
            bev.use_clamp_overlap = True

        # Bake bevel modifier via depsgraph, then apply crisp sharp-angle + weighted normals
        dg = bpy.context.evaluated_depsgraph_get()
        eval_obj = obj.evaluated_get(dg)
        eval_mesh = bpy.data.meshes.new_from_object(eval_obj)
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh)

        # Clean 1m=0.5 box-projected UVs for GLB/UE5 export (Cycles also uses triplanar)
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
                f.material_index = MICRO_SLOT_IDX[mat]
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_atlas")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in MICRO_SLOTS:
            mesh.materials.append(theme_mats[slot_name])
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def finish(self, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
        """Joins all bevel buckets & atlas quads into one clean cached Mesh datablock.

        Preserves weighted custom split normals, exact atlas UVs, and stores
        `mesh['mk_slot_keys']` so `stamp(..., mat_overrides=...)` can swap any
        material slot cleanly per instance.
        """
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
            raise RuntimeError(f"MicroBuilder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()

        joined = bpy.context.view_layer.objects.active
        mesh = joined.data

        # Compact unused material slots while recording exact canonical slot keys
        # IMPORTANT: save original polygon material_index BEFORE mesh.materials.clear(),
        # because Blender's mesh.materials.clear() resets all polygon material indices to 0!
        orig_mat_indices = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", orig_mat_indices)
        used_indices = sorted(set(orig_mat_indices))
        remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
        slot_keys = [MICRO_SLOTS[i] for i in used_indices]

        mesh.materials.clear()
        for sk in slot_keys:
            mesh.materials.append(theme_mats[sk])
        mesh.polygons.foreach_set("material_index", [remap[i] for i in orig_mat_indices])
        mesh["mk_slot_keys"] = json.dumps(slot_keys)

        # Rename mesh cleanly (replace existing if rebuilding)
        old_same = bpy.data.meshes.get(self.name)
        if old_same is not None and old_same != mesh:
            old_same.name = f"{self.name}_old"
        mesh.name = self.name
        mesh.use_fake_user = True
        mesh.calc_loop_triangles()

        # Unlink temporary assembly object, keep cached Mesh datablock
        bpy.data.objects.remove(joined, do_unlink=True)
        return mesh


# ===========================================================================
# CATEGORY 1: STRUCTURAL SKELETON & HEAVY TRUSSES (1 - 10)
# ===========================================================================

def build_mk_ibeam_column_4m(b: MicroBuilder) -> None:
    """Flanged H/I-beam structural column (0.6x0.6x4.0m, base Z=0) w/ web stiffeners, bolted base shoe & top splice flange."""
    h = 4.0
    # Primary heavy H-beam core
    b.ibeam((0.0, 0.0, 0.08), (0.0, 0.0, h - 0.08), depth=0.46, flange_w=0.44, web_t=0.052, flange_t=0.056, mat="mk_steel_frame", bucket="mech")
    # Secondary orthogonal stiffening ribs along web faces
    for iz in range(5):
        z = 0.45 + iz * 0.78
        for sx in (-1.0, 1.0):
            b.box((sx * 0.11, 0.0, z), (0.17, 0.34, 0.036), "mk_gunmetal", bucket="mech")
            b.bolt_row((sx * 0.14, -0.10, z + 0.022), (sx * 0.14, 0.10, z + 0.022), 2, rot=(0.0, 0.0, 0.0), radius=0.015)
        # Flange splice strap bands at mid-height
        if iz in (1, 3):
            for sy in (-1.0, 1.0):
                b.box((0.0, sy * 0.245, z), (0.48, 0.032, 0.22), "mk_gunmetal", bucket="mech")
                b.bolt_row((-0.18, sy * 0.264, z - 0.06), (0.18, sy * 0.264, z - 0.06), 4,
                           rot=(math.pi * 0.5 * (-sy), 0.0, 0.0), radius=0.016)
                b.bolt_row((-0.18, sy * 0.264, z + 0.06), (0.18, sy * 0.264, z + 0.06), 4,
                           rot=(math.pi * 0.5 * (-sy), 0.0, 0.0), radius=0.016)
    # Heavy bolted base shoe plate + 4 triangular gusset knees + 8 anchor bolts
    b.chamfer_box((0.0, 0.0, 0.045), (0.76, 0.76, 0.09), cut=0.09, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.11), (0.62, 0.62, 0.05), cut=0.07, mat="mk_steel_dark", bucket="mech")
    tri_gus = [(0.0, 0.0), (0.20, 0.0), (0.0, 0.34)]
    for sy in (-1.0, 1.0):
        for sx in (-0.15, 0.15):
            b.extrude_poly(tri_gus, 0.034, axis="X", center=(sx, sy * 0.22, 0.11),
                           mat="mk_steel_frame", bucket="mech", rot=(0.0, 0.0, 0.0 if sy > 0 else math.pi))
        for bx in (-0.28, -0.10, 0.10, 0.28):
            b.hex_bolt((bx, sy * 0.30, 0.095), radius=0.026, height=0.032, mat="mk_chrome")
    for sx in (-1.0, 1.0):
        b.extrude_poly(tri_gus, 0.034, axis="Y", center=(sx * 0.14, 0.0, 0.11),
                       mat="mk_steel_frame", bucket="mech", rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi))
    # Top splice flange plate + bolt grid + alignment dowel
    b.chamfer_box((0.0, 0.0, h - 0.045), (0.68, 0.68, 0.09), cut=0.08, mat="mk_gunmetal", bucket="heavy")
    for sx in (-0.25, 0.25):
        for sy in (-0.25, 0.25):
            b.hex_bolt((sx, sy, h + 0.002), radius=0.024, height=0.024, mat="mk_chrome")
    # Vertical clipped conduit pipe running inside one web channel
    b.tube((0.12, 0.0, 0.14), (0.12, 0.0, h - 0.14), 0.032, "mk_accent_paint", segs=12, bucket="smooth")
    for cz in (0.65, 1.65, 2.65, 3.45):
        b.box((0.12, 0.0, cz), (0.10, 0.12, 0.045), "mk_steel_dark", bucket="fine")
    # Recessed hazard marker collar near base
    b.atlas_quad((0.0, -0.255, 0.62), 0.42, 0.12, atlas="signage", region="hazard_trim", facing="-Y")
    # Wave 6G Tier-3 structural gussets, splice plates, flange rivet seams & utility junction box
    for sy in (-1.0, 1.0):
        t3.add_recessed_hex_bolt_plate(
            b, center=(0.0, sy * 0.252, 2.00), width=0.38, height=0.28, thick=0.016, cols=2, rows=2,
            rot=(sy * -math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_rivet_seam_strip(
            b, (0.0, sy * 0.242, 0.24), (0.0, sy * 0.242, h - 0.24), width=0.044, thick=0.008,
            pitch=0.18, up=(0.0, sy, 0.0), strip_mat="frame",
        )
    for sx in (-1.0, 1.0):
        t3.add_gusset_bracket_rib(
            b, center=(sx * 0.13, 0.0, 0.12), length=0.20, height=0.28, thick=0.020, flange_w=0.056,
            lightening_holes=1, rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi), mat="frame", flange_mat="gunmetal",
        )
    t3.add_cable_gland_junction_box(
        b, center=(-0.14, 0.0, 1.42), width=0.22, height=0.18, depth=0.075, glands_bottom=2, glands_side=0,
        rot=(0.0, 0.0, -math.pi * 0.5),
    )
    t3.add_braided_hose_loom(
        b, p0=(0.12, -0.04, 1.05), p1=(0.18, -0.14, 1.40), p2=(0.18, -0.14, 1.85), p3=(0.12, -0.04, 2.20),
        radius=0.014, strands=2, segs=16, ring_segs=8, n_clamps=2,
    )


def build_mk_warren_truss_4m(b: MicroBuilder) -> None:
    """High-detail 3D triangulated box/Warren steel truss (4.0x0.86x1.12m, X=-2..+2) w/ gusset plates & bolt rows."""
    L = 4.0
    hy = 0.38
    hz = 0.50
    # 4 heavy corner longitudinal chords (double angle / I-section look)
    for sy in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            b.box((0.0, sy * hy, sz * hz), (L - 0.06, 0.11, 0.11), "mk_steel_frame", bucket="mech")
            # Outer lip rib on each chord
            b.box((0.0, sy * (hy + 0.045), sz * (hz + 0.042)), (L - 0.08, 0.032, 0.042), "mk_gunmetal", bucket="fine")

    # 4 bays of triangulated Warren diagonals on front (-Y) and back (+Y) faces
    n_bays = 4
    xs = [-L * 0.5 + 0.08 + (L - 0.16) * i / n_bays for i in range(n_bays + 1)]
    for i in range(n_bays):
        x0, x1 = xs[i], xs[i + 1]
        xm = (x0 + x1) * 0.5
        for sy in (-1.0, 1.0):
            # V-Warren diagonals on front and back trusses
            b.ibeam((x0, sy * hy, -hz), (xm, sy * hy, +hz), depth=0.095, flange_w=0.08, web_t=0.022, flange_t=0.020, mat="mk_steel_frame", bucket="mech")
            b.ibeam((xm, sy * hy, +hz), (x1, sy * hy, -hz), depth=0.095, flange_w=0.08, web_t=0.022, flange_t=0.020, mat="mk_steel_frame", bucket="mech")
            # Top & bottom riveted triangular gusset plates at every node!
            b.chamfer_box((xm, sy * (hy + 0.056), +hz - 0.05), (0.36, 0.034, 0.24), cut=0.06, mat="mk_gunmetal", bucket="mech", axis="Y")
            b.bolt_row((xm - 0.12, sy * (hy + 0.075), +hz - 0.02), (xm + 0.12, sy * (hy + 0.075), +hz - 0.02), 3,
                       rot=(math.pi * 0.5 * (-sy), 0.0, 0.0), radius=0.015, mat="mk_chrome")
            b.bolt_row((xm - 0.08, sy * (hy + 0.075), +hz - 0.11), (xm + 0.08, sy * (hy + 0.075), +hz - 0.11), 2,
                       rot=(math.pi * 0.5 * (-sy), 0.0, 0.0), radius=0.014, mat="mk_chrome")
        # Top and bottom X-bracing diagonals in XY planes
        for sz in (-1.0, 1.0):
            b.beam((x0, -hy, sz * hz), (x1, +hy, sz * hz), 0.055, 0.055, "mk_gunmetal", bucket="mech")
            b.beam((x0, +hy, sz * hz), (x1, -hy, sz * hz), 0.055, 0.055, "mk_gunmetal", bucket="mech")

    # Vertical posts, internal transverse cross-diaphragms & bottom gusset nodes
    for idx, x in enumerate(xs):
        for sy in (-1.0, 1.0):
            b.box((x, sy * hy, 0.0), (0.095, 0.095, hz * 2.0), "mk_gunmetal", bucket="mech")
            b.chamfer_box((x, sy * (hy + 0.056), -hz + 0.06), (0.34, 0.034, 0.24), cut=0.06, mat="mk_gunmetal", bucket="mech", axis="Y")
            b.bolt_row((x - 0.10, sy * (hy + 0.075), -hz + 0.04), (x + 0.10, sy * (hy + 0.075), -hz + 0.04), 3,
                       rot=(math.pi * 0.5 * (-sy), 0.0, 0.0), radius=0.015, mat="mk_chrome")
        # Transverse X-frame struts
        for sz in (-1.0, 1.0):
            b.box((x, 0.0, sz * hz), (0.085, hy * 2.0, 0.085), "mk_gunmetal", bucket="mech")
        if idx in (0, n_bays):
            # Heavy end splice flange frames with 8 perimeter bolts
            ex = -L * 0.5 + 0.025 if idx == 0 else L * 0.5 - 0.025
            b.box((ex, 0.0, +hz), (0.05, hy * 2.25, 0.18), "mk_steel_dark", bucket="heavy")
            b.box((ex, 0.0, -hz), (0.05, hy * 2.25, 0.18), "mk_steel_dark", bucket="heavy")
            for sy in (-1.0, 1.0):
                b.box((ex, sy * hy, 0.0), (0.05, 0.18, hz * 2.15), "mk_steel_dark", bucket="heavy")
                b.bolt_row((ex + (0.03 if idx > 0 else -0.03), sy * hy, -hz + 0.15),
                           (ex + (0.03 if idx > 0 else -0.03), sy * hy, +hz - 0.15),
                           4, rot=(0.0, math.pi * 0.5 * (1 if idx > 0 else -1), 0.0), radius=0.018, mat="mk_chrome")
        else:
            b.beam((x, -hy, -hz), (x, +hy, +hz), 0.05, 0.05, "mk_steel_dark", bucket="fine")
            b.beam((x, +hy, -hz), (x, -hy, +hz), 0.05, 0.05, "mk_steel_dark", bucket="fine")

    # Central suspended utility conduit pipe running through the truss core
    b.tube((-L * 0.49, 0.0, 0.0), (L * 0.49, 0.0, 0.0), 0.055, "mk_accent_paint", segs=14, bucket="smooth")
    for fx in (-1.3, 0.0, 1.3):
        b.flange_joint((fx, 0.0, 0.0), (0.0, math.pi * 0.5, 0.0), 0.055, mat="mk_gunmetal", bolt_count=6)
    # Wave 6G Tier-3 chord splice straps, bolted node plates, shutoff valve & telemetry junction box
    for sy in (-1.0, 1.0):
        t3.add_rivet_seam_strip(
            b, (-1.82, sy * (hy + 0.048), hz), (1.82, sy * (hy + 0.048), hz), width=0.044, thick=0.008,
            pitch=0.22, up=(0.0, sy, 0.0), strip_mat="gunmetal",
        )
        t3.add_rivet_seam_strip(
            b, (-1.82, sy * (hy + 0.048), -hz), (1.82, sy * (hy + 0.048), -hz), width=0.044, thick=0.008,
            pitch=0.22, up=(0.0, sy, 0.0), strip_mat="gunmetal",
        )
        for nx in (-0.96, 0.0, 0.96):
            t3.add_recessed_hex_bolt_plate(
                b, center=(nx, sy * (hy + 0.048), 0.0), width=0.22, height=0.24, thick=0.014, cols=2, rows=2,
                rot=(sy * -math.pi * 0.5, 0.0, 0.0), plate_mat="hull", bolt_mat="chrome",
            )
    t3.add_rotary_handwheel_valve(
        b, center=(0.0, -0.06, 0.0), radius=0.11, spokes=5, stem_h=0.12,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red",
    )
    t3.add_cable_gland_junction_box(
        b, center=(-0.62, -0.14, -0.24), width=0.24, height=0.18, depth=0.085, glands_bottom=2, glands_side=1,
    )


def build_mk_diag_blast_brace_4m(b: MicroBuilder) -> None:
    """Heavy sloped cantilevered blast-support strut (base Z=0, spans Y=0..2.9m, Z=0..3.1m) w/ lightening holes & clevis anchor."""
    # Rock / deck anchor base shoe with massive forged clevis yoke
    b.chamfer_box((0.0, 0.0, 0.08), (0.92, 0.96, 0.16), cut=0.11, mat="mk_gunmetal", bucket="heavy")
    for sx in (-0.34, 0.34):
        for sy in (-0.36, 0.0, 0.36):
            b.hex_bolt((sx, sy, 0.165), radius=0.030, height=0.034, mat="mk_chrome")
    b.clevis_yoke((0.0, 0.0, 0.18), rot=(0.0, 0.0, 0.0), width=0.52, depth=0.46, pin_r=0.072, mat="mk_steel_frame")

    # Diagonal main heavy structural box/I-beam strut from (0,0,0.52) to (0, 2.72, 3.02)
    p0 = Vector((0.0, 0.0, 0.52))
    p1 = Vector((0.0, 2.72, 3.02))
    d = p1 - p0
    length = d.length
    mid = (p0 + p1) * 0.5
    q = d.normalized().to_track_quat("Z", "Y")
    b.push_xform(Matrix.Translation(mid) @ q.to_matrix().to_4x4())
    # Deep twin side flanges & central webbed spine
    for sy in (-0.24, 0.24):
        b.box((0.0, sy, 0.0), (0.36, 0.075, length), "mk_steel_frame", bucket="plate")
    b.box((0.0, 0.0, 0.0), (0.075, 0.44, length - 0.12), "mk_gunmetal", bucket="mech")
    # Ribbed transverse web stiffeners + 5 framed circular lightening hole bosses!
    n_holes = 5
    for i in range(n_holes):
        lz = -length * 0.38 + (length * 0.76) * (i / (n_holes - 1))
        # Circular recessed lightening port rings on both sides of web
        for sx in (-1.0, 1.0):
            b.ring((sx * 0.055, 0.0, lz), 0.14, 0.095, 0.045, "mk_armor_hull", segs=20, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((sx * 0.042, 0.0, lz), 0.092, 0.012, "mk_steel_dark", segs=18, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
        if i < n_holes - 1:
            z_rib = lz + (length * 0.76) / (2 * (n_holes - 1))
            b.box((0.0, 0.0, z_rib), (0.33, 0.44, 0.042), "mk_gunmetal", bucket="mech")
    # Bolted armor collar sleeves near ends
    for ez in (-length * 0.44, length * 0.44):
        b.chamfer_box((0.0, 0.0, ez), (0.44, 0.58, 0.28), cut=0.05, mat="mk_armor_hull", bucket="plate")
        for sx in (-1.0, 1.0):
            b.bolt_row((sx * 0.225, -0.18, ez), (sx * 0.225, 0.18, ez), 3,
                       rot=(0.0, math.pi * 0.5 * sx, 0.0), radius=0.018, mat="mk_chrome")
    # Twin parallel auxiliary hydraulic dampener rods flanking the main strut
    for sx in (-0.26, 0.26):
        b.tube((sx, -0.06, -length * 0.40), (sx, -0.06, length * 0.10), 0.048, "mk_gunmetal", segs=14, bucket="smooth")
        b.tube((sx, -0.06, length * 0.08), (sx, -0.06, length * 0.42), 0.028, "mk_chrome", segs=14, bucket="smooth")
    b.pop_xform()

    # Upper deck attachment shoe + clevis
    b.clevis_yoke((0.0, 2.72, 3.02), rot=(math.pi, 0.0, 0.0), width=0.50, depth=0.40, pin_r=0.065, mat="mk_steel_frame")
    b.chamfer_box((0.0, 2.86, 3.24), (0.86, 0.86, 0.16), cut=0.10, mat="mk_gunmetal", bucket="heavy")
    for sx in (-0.30, 0.30):
        for sy in (2.56, 3.16):
            b.hex_bolt((sx, sy, 3.33), radius=0.026, height=0.026, mat="mk_chrome")
    # Wave 6G Tier-3 twin telescoping hydraulic dampeners, gusset ribs & bolted splice plates
    for sx in (-0.28, 0.28):
        t3.add_telescoping_hydraulic_piston(
            b, p0=(sx, 0.22, 0.62), p1=(sx, 2.52, 2.78), barrel_r=0.044, extend_frac=0.42, stages=2,
            barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome", seal_mat="rubber",
        )
    for sx in (-0.28, 0.28):
        t3.add_gusset_bracket_rib(
            b, center=(sx, 0.18, 0.16), length=0.22, height=0.26, thick=0.020, flange_w=0.056,
            lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5), mat="frame", flange_mat="gunmetal",
        )
    t3.add_recessed_hex_bolt_plate(
        b, center=(0.0, -0.34, 0.16), width=0.34, height=0.20, thick=0.016, cols=2, rows=2,
        plate_mat="hull", bolt_mat="chrome",
    )
    t3.add_braided_hose_loom(
        b, p0=(-0.24, 0.30, 0.72), p1=(-0.34, 0.58, 1.18), p2=(-0.34, 1.24, 1.72), p3=(-0.24, 1.56, 1.98),
        radius=0.016, strands=2, segs=18, ring_segs=8, n_clamps=2,
    )


def build_mk_gusset_node_cluster(b: MicroBuilder) -> None:
    """Complex multi-axis riveted steel structural node joint (1.25x1.25x1.25m, centered) connecting 4 beams + lifting lugs."""
    # Central chamfered octagonal heavy core hub
    b.chamfer_box((0.0, 0.0, 0.0), (0.68, 0.68, 0.68), cut=0.14, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.0), (0.76, 0.42, 0.76), cut=0.10, mat="mk_steel_frame", bucket="plate", axis="Y")
    b.chamfer_box((0.0, 0.0, 0.0), (0.42, 0.76, 0.76), cut=0.10, mat="mk_steel_frame", bucket="plate", axis="X")

    # 6 orthogonal flanged beam sockets (+/-X, +/-Y, +/-Z) with bolt rings
    for axis_i, sign in ((0, -1), (0, 1), (1, -1), (1, 1), (2, -1), (2, 1)):
        if axis_i == 0:
            rot = (0.0, math.pi * 0.5 * sign, 0.0)
        elif axis_i == 1:
            rot = (-math.pi * 0.5 * sign, 0.0, 0.0)
        else:
            rot = (0.0 if sign > 0 else math.pi, 0.0, 0.0)
        b.push_xform(_rot_mat(rot))
        # I-beam stub socket + heavy square splice flange
        b.ibeam((0.0, 0.0, 0.32), (0.0, 0.0, 0.58), depth=0.34, flange_w=0.32, web_t=0.042, flange_t=0.042, mat="mk_steel_frame", bucket="mech")
        b.chamfer_box((0.0, 0.0, 0.58), (0.46, 0.46, 0.065), cut=0.06, mat="mk_gunmetal", bucket="mech")
        for bx in (-0.17, 0.0, 0.17):
            for by in (-0.17, 0.17):
                b.hex_bolt((bx, by, 0.62), radius=0.018, height=0.022, mat="mk_chrome")
        b.pop_xform()

    # 4 diagonal corner gusset webs with rivets
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            ang = math.atan2(sy, sx)
            b.push_xform(Matrix.Rotation(ang, 4, "Z"))
            b.chamfer_box((0.40, 0.0, 0.0), (0.28, 0.055, 0.46), cut=0.06, mat="mk_armor_hull", bucket="mech", axis="Y")
            for sz in (-0.14, 0.0, 0.14):
                b.hex_bolt((0.42, 0.032, sz), rot=(-math.pi * 0.5, 0.0, 0.0), radius=0.016, mat="mk_chrome")
                b.hex_bolt((0.42, -0.032, sz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.016, mat="mk_chrome")
            b.pop_xform()

    # Twin forged heavy lifting lugs with yellow shackle pins on top diagonals
    for sx in (-0.28, 0.28):
        b.ring((sx, 0.28, 0.42), 0.11, 0.055, 0.045, "mk_hazard_yellow", segs=18, bucket="mech", rot=(math.pi * 0.5, 0.0, math.pi * 0.25 * (1 if sx > 0 else -1)))
    # Central machined axial torque pin boss
    b.cylinder((0.0, -0.39, 0.0), 0.13, 0.08, "mk_accent_paint", segs=16, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
    b.bolt_circle((0.0, -0.43, 0.0), 0.09, 6, rot=(math.pi * 0.5, 0.0, 0.0), bolt_r=0.014, mat="mk_chrome")
    # Wave 6G Tier-3 recessed tie-down rigging pans, machined flange & bolted core splice plates
    t3.add_machined_anchor_flange(
        b, center=(0.0, -0.35, 0.0), outer_r=0.17, inner_r=0.09, height=0.055, bolt_count=6, gusset_count=4,
        rot=(math.pi * 0.5, 0.0, 0.0), mat="gunmetal", bolt_mat="chrome",
    )
    for sx in (-1.0, 1.0):
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx * 0.35, 0.0, 0.0), width=0.28, height=0.28, thick=0.016, cols=2, rows=2,
            rot=(0.0, sx * math.pi * 0.5, 0.0), plate_mat="hull", bolt_mat="chrome",
        )
    for sx in (-0.24, 0.24):
        t3.add_tie_down_d_ring_recess(
            b, center=(sx, -0.22, 0.34), size=0.16, depth=0.032, ring_r=0.044,
        )


def build_mk_column_collar_band(b: MicroBuilder) -> None:
    """Heavy chamfered octagonal armored structural collar sleeve (0.98x0.98x0.74m, centered) w/ clamping bolts & marker strip."""
    # Inner steel sleeve barrel
    b.ring((0.0, 0.0, 0.0), 0.42, 0.31, 0.72, "mk_steel_dark", segs=8, bucket="mech")
    # Upper and lower chamfered octagonal armored split clamping rings
    for sz in (-0.21, 0.21):
        b.chamfer_box((0.0, 0.0, sz), (0.92, 0.92, 0.22), cut=0.22, mat="mk_armor_hull", bucket="plate")
    # Recessed mid waist channel with glowing marker segments on 4 faces
    b.chamfer_box((0.0, 0.0, 0.0), (0.84, 0.84, 0.20), cut=0.20, mat="mk_gunmetal", bucket="mech")
    for rot_z in (0.0, math.pi * 0.5, math.pi, -math.pi * 0.5):
        b.push_xform(Matrix.Rotation(rot_z, 4, "Z"))
        b.box((0.0, -0.435, 0.0), (0.38, 0.025, 0.055), "mk_emissive_cyan", bucket="raw")
        # Vertical armor guard bumpers flanking the light strip
        for sx in (-0.24, 0.24):
            b.chamfer_box((sx, -0.44, 0.0), (0.09, 0.09, 0.68), cut=0.02, mat="mk_gunmetal", bucket="mech")
            for bz in (-0.26, 0.26):
                b.hex_bolt((sx, -0.49, bz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.018, mat="mk_chrome")
        b.pop_xform()
    # Twin split-collar heavy clamping flange ears on +/-X with long tension bolts!
    for sx in (-1.0, 1.0):
        for sy in (-0.055, 0.055):
            b.box((sx * 0.50, sy, 0.0), (0.14, 0.048, 0.60), "mk_steel_frame", bucket="mech")
        for bz in (-0.20, 0.0, 0.20):
            b.cylinder((sx * 0.51, 0.0, bz), 0.024, 0.20, "mk_chrome", segs=12, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
            b.hex_bolt((sx * 0.51, -0.09, bz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.032, height=0.026, mat="mk_gunmetal")
            b.hex_bolt((sx * 0.51, +0.09, bz), rot=(-math.pi * 0.5, 0.0, 0.0), radius=0.032, height=0.026, mat="mk_gunmetal")
    b.atlas_quad((0.0, -0.468, 0.21), 0.36, 0.11, atlas="signage", region="hazard_trim", facing="-Y")
    # Wave 6G Tier-3 split-collar knuckle hinges, bolted armor plates & clamping seam strips
    for sy in (-1.0, 1.0):
        t3.add_recessed_hex_bolt_plate(
            b, center=(0.0, sy * 0.455, -0.21), width=0.34, height=0.16, thick=0.014, cols=3, rows=2,
            rot=(sy * -math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_rivet_seam_strip(
            b, (-0.34, sy * 0.455, 0.14), (0.34, sy * 0.455, 0.14), width=0.038, thick=0.008,
            pitch=0.10, up=(0.0, sy, 0.0), strip_mat="frame",
        )
    for sx in (-1.0, 1.0):
        t3.add_hinge_knuckle_pin(
            b, center=(sx * 0.48, 0.0, 0.0), length=0.42, leaf_w=0.070, leaf_t=0.012, knuckle_r=0.020,
            knuckles=5, rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
        )
    t3.add_cable_gland_junction_box(
        b, center=(0.0, 0.455, 0.20), width=0.22, height=0.16, depth=0.065, glands_bottom=2, glands_side=0,
        rot=(0.0, 0.0, math.pi),
    )


def build_mk_arch_rib_knee_4m(b: MicroBuilder) -> None:
    """Curved/chamfered heavy vaulted hangar/corridor arch haunch (X=0..2.2m, Y=-0.34..0.34m, Z=0..3.8m)."""
    # Heavy bolted base anchor foot at X=0, Z=0
    b.chamfer_box((0.0, 0.0, 0.07), (0.94, 0.84, 0.14), cut=0.10, mat="mk_gunmetal", bucket="heavy")
    for sx in (-0.36, 0.36):
        for sy in (-0.30, 0.0, 0.30):
            b.hex_bolt((sx, sy, 0.145), radius=0.026, height=0.028, mat="mk_chrome")

    # Sculpted curved arch spline: vertical column lower half -> smooth quarter-arch vaulting toward +X
    spine_pts: list[tuple[float, float]] = [
        (0.0, 0.14), (0.0, 1.05), (0.06, 1.85), (0.24, 2.52),
        (0.58, 3.06), (1.06, 3.44), (1.62, 3.66), (2.20, 3.74),
    ]
    half_depth = 0.34  # rib section depth in XZ plane
    flange_w = 0.58    # width along Y

    for i in range(len(spine_pts) - 1):
        x0, z0 = spine_pts[i]
        x1, z1 = spine_pts[i + 1]
        p0 = Vector((x0, 0.0, z0))
        p1 = Vector((x1, 0.0, z1))
        d = p1 - p0
        seg_len = d.length
        # Local normal in XZ plane (pointing inward toward +X/-Z arch underside)
        t = d.normalized()
        n = Vector((t.z, 0.0, -t.x))
        # Outer & inner wide curved I-flanges
        for side in (-1.0, 1.0):
            a = p0 + n * (side * half_depth)
            c = p1 + n * (side * half_depth)
            b.beam(tuple(a), tuple(c), flange_w, 0.072, "mk_armor_hull" if side < 0 else "mk_steel_frame", bucket="plate")
            # Edge trim lips
            for sy in (-flange_w * 0.45, flange_w * 0.45):
                b.beam((a.x, sy, a.z), (c.x, sy, c.z), 0.042, 0.105, "mk_gunmetal", bucket="mech")
        # Central web plate + circular conduit pass-through port ring
        b.beam(tuple(p0), tuple(p1), 0.075, half_depth * 1.92, "mk_gunmetal", bucket="mech")
        mid = (p0 + p1) * 0.5
        if i >= 1:
            b.ring(tuple(mid), 0.16, 0.11, 0.14, "mk_steel_frame", segs=18, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
            b.cylinder(tuple(mid), 0.108, 0.03, "mk_steel_dark", segs=16, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
            # Conduit pipe threading through the arch web holes!
            b.tube((mid.x, -0.22, mid.z), (mid.x, 0.22, mid.z), 0.045, "mk_accent_paint", segs=12, bucket="smooth")
        # Transverse radial stiffener plate + bolts at each joint
        ja = p1 - n * half_depth
        jb = p1 + n * half_depth
        b.beam(tuple(ja), tuple(jb), flange_w * 0.94, 0.046, "mk_steel_dark", bucket="mech")
        for sy in (-0.22, 0.22):
            b.hex_bolt((p1.x + n.x * 0.18, sy, p1.z + n.z * 0.18), rot=(math.pi * 0.5 * (-1 if sy > 0 else 1), 0.0, 0.0), radius=0.018, mat="mk_chrome")

    # Upper crown splice flange at X=2.20, Z=3.74
    b.chamfer_box((2.22, 0.0, 3.74), (0.09, 0.72, 0.82), cut=0.08, mat="mk_gunmetal", bucket="heavy", axis="X")
    for sy in (-0.26, 0.26):
        for dz in (-0.28, 0.0, 0.28):
            b.hex_bolt((2.27, sy, 3.74 + dz), rot=(0.0, math.pi * 0.5, 0.0), radius=0.020, mat="mk_chrome")
    # Recessed indirect warm light cove along the inner arch knee
    for i in range(2, 6):
        a = Vector((spine_pts[i][0], 0.0, spine_pts[i][1]))
        c = Vector((spine_pts[i + 1][0], 0.0, spine_pts[i + 1][1]))
        t = (c - a).normalized()
        n = Vector((t.z, 0.0, -t.x))
        b.beam(tuple(a + n * (half_depth + 0.042)), tuple(c + n * (half_depth + 0.042)), 0.10, 0.025, "mk_emissive_warm", bucket="raw")
    # Wave 6G Tier-3 base haunch gussets, splice plates, vertical rivet seam & conduit whip
    for sy in (-0.24, 0.24):
        t3.add_gusset_bracket_rib(
            b, center=(0.34, sy, 0.14), length=0.24, height=0.34, thick=0.022, flange_w=0.060,
            lightening_holes=1, rot=(0.0, 0.0, 0.0), mat="frame", flange_mat="gunmetal",
        )
    t3.add_recessed_hex_bolt_plate(
        b, center=(-0.35, 0.0, 0.72), width=0.40, height=0.32, thick=0.016, cols=2, rows=2,
        rot=(0.0, -math.pi * 0.5, 0.0), plate_mat="gunmetal", bolt_mat="chrome",
    )
    t3.add_rivet_seam_strip(
        b, (-0.34, 0.0, 0.26), (-0.34, 0.0, 1.80), width=0.048, thick=0.008,
        pitch=0.16, up=(-1.0, 0.0, 0.0), strip_mat="frame",
    )
    t3.add_cable_gland_junction_box(
        b, center=(0.0, -0.29, 1.12), width=0.24, height=0.20, depth=0.080, glands_bottom=2, glands_side=1,
    )
    t3.add_braided_hose_loom(
        b, p0=(0.0, -0.24, 1.24), p1=(0.08, -0.34, 1.78), p2=(0.30, -0.34, 2.38), p3=(0.56, -0.24, 2.76),
        radius=0.016, strands=2, segs=18, ring_segs=8, n_clamps=2,
    )


def build_mk_deck_curb_edge_4m(b: MicroBuilder) -> None:
    """Armored flight-deck edge bumper curb (4.0x0.72x0.44m, X=-2..+2, base Z=0) w/ hazard chamfer, cleats & light pockets."""
    L = 4.0
    # Sloped heavy armor profile extruded along X (front -Y sloped at 42 deg!)
    prof_yz = [
        (-0.36, 0.0), (0.34, 0.0), (0.34, 0.42), (0.06, 0.42), (-0.18, 0.28), (-0.36, 0.08),
    ]
    b.extrude_poly(prof_yz, L - 0.04, axis="X", center=(0.0, 0.0, 0.0), mat="mk_armor_hull", bucket="heavy")
    # Heavy bolted top armor cap strip with expansion joints
    for ix in range(4):
        cx = -1.5 + ix * 1.0
        b.chamfer_box((cx, 0.18, 0.435), (0.94, 0.30, 0.055), cut=0.03, mat="mk_gunmetal", bucket="plate")
        b.bolt_row((cx - 0.36, 0.18, 0.465), (cx + 0.36, 0.18, 0.465), 3, radius=0.018, mat="mk_chrome")
    # Recessed crisp hazard-trim plate along the sloped front face
    b.atlas_quad((-1.0, -0.075, 0.36), 1.85, 0.14, atlas="signage", region="hazard_trim", facing="-Y", tilt_x=math.radians(30))
    b.atlas_quad((+1.0, -0.075, 0.36), 1.85, 0.14, atlas="signage", region="hazard_trim", facing="-Y", tilt_x=math.radians(30))
    # 3 heavy recessed tie-down cleats with forged D-rings
    for cx in (-1.35, 0.0, 1.35):
        b.box((cx, -0.22, 0.16), (0.34, 0.14, 0.16), "mk_steel_dark", bucket="mech")
        b.clevis_yoke((cx, -0.24, 0.16), rot=(math.radians(65), 0.0, 0.0), width=0.22, depth=0.14, pin_r=0.026, mat="mk_steel_frame")
        b.ring((cx, -0.32, 0.14), 0.085, 0.055, 0.028, "mk_hazard_yellow", segs=16, bucket="fine", rot=(math.radians(25), 0.0, 0.0))
    # 2 flush perimeter amber/cyan light pockets with protective steel guard bars
    for lx in (-0.68, 0.68):
        b.chamfer_box((lx, -0.26, 0.17), (0.56, 0.12, 0.14), cut=0.02, mat="mk_gunmetal", bucket="mech")
        b.box((lx, -0.30, 0.17), (0.44, 0.04, 0.065), "mk_emissive_amber", bucket="raw")
        for gx in (-0.16, 0.0, 0.16):
            b.box((lx + gx, -0.325, 0.17), (0.022, 0.028, 0.12), "mk_steel_frame", bucket="fine")
    # Rear deck mounting flange + anchor bolts
    b.box((0.0, 0.40, 0.03), (L - 0.06, 0.16, 0.06), "mk_steel_dark", bucket="mech")
    b.bolt_row((-1.75, 0.42, 0.062), (1.75, 0.42, 0.062), 8, radius=0.020, mat="mk_chrome")
    # Wave 6G Tier-3 recessed D-ring pans, top armor splice plates & rivet seam strip
    for cx in (-1.35, 0.0, 1.35):
        t3.add_tie_down_d_ring_recess(
            b, center=(cx, 0.18, 0.44), size=0.18, depth=0.032, ring_r=0.048,
        )
    for rx in (-0.68, 0.68):
        t3.add_recessed_hex_bolt_plate(
            b, center=(rx, 0.18, 0.448), width=0.38, height=0.22, thick=0.014, cols=3, rows=2,
            plate_mat="gunmetal", bolt_mat="chrome",
        )
    t3.add_rivet_seam_strip(
        b, (-1.86, 0.34, 0.24), (1.86, 0.34, 0.24), width=0.042, thick=0.008,
        pitch=0.20, up=(0.0, 1.0, 0.0), strip_mat="frame",
    )


def build_mk_catwalk_grate_4m(b: MicroBuilder) -> None:
    """Perforated industrial steel walkway bay (4.0x1.38x0.42m, X=-2..+2, walkable top Z=0) w/ kickplates & brackets."""
    L = 4.0
    W = 1.32
    # Real 3D perforated grating in 2 removable deck panels so you see right through!
    for sx in (-0.98, 0.98):
        b.perforated_grate((sx, 0.0, -0.025), 1.92, W - 0.14, thick=0.045, cell_x=0.22, cell_y=0.14, bar_t=0.018, mat="mk_grate", frame_mat="mk_gunmetal")
    # Heavy side C-channel stringers
    for sy in (-1.0, 1.0):
        b.c_channel((-L * 0.5, sy * (W * 0.5), -0.09), (L * 0.5, sy * (W * 0.5), -0.09),
                    depth=0.20, flange_w=0.10, thick=0.026, mat="mk_steel_frame", bucket="mech",
                    roll_deg=(0.0 if sy < 0 else 180.0))
        # Yellow safety kickplate along both edges
        b.box((0.0, sy * (W * 0.5 + 0.02), 0.07), (L - 0.04, 0.028, 0.14), "mk_hazard_yellow", bucket="mech")
        b.bolt_row((-1.80, sy * (W * 0.5 + 0.036), 0.03), (1.80, sy * (W * 0.5 + 0.036), 0.03), 8,
                   rot=(math.pi * 0.5 * (-sy), 0.0, 0.0), radius=0.013, mat="mk_gunmetal")
    # 4 sculpted cantilevered underside truss support brackets with lightening holes & wall plates
    for bx in (-1.75, -0.58, 0.58, 1.75):
        b.box((bx, 0.0, -0.14), (0.09, W + 0.04, 0.11), "mk_gunmetal", bucket="mech")
        # Diagonal knee brace from rear (+Y) down to front (-Y)
        b.beam((bx, +W * 0.48, -0.78), (bx, -W * 0.44, -0.16), 0.08, 0.10, "mk_steel_frame", bucket="mech")
        # Gusset plate + circular lightening collar inside knee triangle
        b.extrude_poly([(0.0, -0.16), (W * 0.55, -0.16), (W * 0.55, -0.74)], 0.030, axis="X",
                       center=(bx, -0.04, 0.0), mat="mk_gunmetal", bucket="mech")
        b.ring((bx, 0.24, -0.34), 0.12, 0.085, 0.045, "mk_armor_hull", segs=16, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        # Rear wall mounting plate with 4 bolts
        b.box((bx, +W * 0.50 + 0.03, -0.42), (0.22, 0.05, 0.78), "mk_steel_dark", bucket="mech")
        b.bolt_row((bx, +W * 0.50 + 0.06, -0.72), (bx, +W * 0.50 + 0.06, -0.14), 3,
                   rot=(-math.pi * 0.5, 0.0, 0.0), radius=0.016, mat="mk_chrome")
    # Slung underside cable tray & conduit pipe
    b.tube((-L * 0.49, -0.22, -0.22), (L * 0.49, -0.22, -0.22), 0.038, "mk_accent_blue", segs=12, bucket="smooth")
    b.tube((-L * 0.49, +0.18, -0.22), (L * 0.49, +0.18, -0.22), 0.032, "mk_accent_paint", segs=12, bucket="smooth")
    # Wave 6G Tier-3 flush grated walkway deck reinforcement, underside gussets, C-channel rivet seams & hose loom
    t3.add_grated_trench_frame(
        b, center=(0.0, 0.0, -0.002), length=3.76, width=0.46, depth=0.060, bar_pitch=0.070,
    )
    for bx in (-1.16, 1.16):
        t3.add_gusset_bracket_rib(
            b, center=(bx, 0.48, -0.44), length=0.36, height=0.28, thick=0.020, flange_w=0.058,
            lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5), mat="frame", flange_mat="gunmetal",
        )
    for sy in (-1.0, 1.0):
        t3.add_rivet_seam_strip(
            b, (-1.90, sy * (W * 0.5 + 0.004), -0.09), (1.90, sy * (W * 0.5 + 0.004), -0.09),
            width=0.044, thick=0.008, pitch=0.20, up=(0.0, sy, 0.0), strip_mat="frame",
        )
    t3.add_braided_hose_loom(
        b, p0=(-1.60, 0.0, -0.22), p1=(-0.55, -0.06, -0.34), p2=(0.55, -0.06, -0.34), p3=(1.60, 0.0, -0.22),
        radius=0.016, strands=2, segs=18, ring_segs=8, n_clamps=3,
    )


def build_mk_stair_flight_4m(b: MicroBuilder) -> None:
    """Engineered open-riser industrial/aerospace staircase (W=1.36m, Y=0..3.6m, Z=0..3.6m) w/ ribbed treads & handrails."""
    W = 1.32
    run = 3.6
    rise = 3.6
    n_steps = 14
    dy = run / n_steps
    dz = rise / n_steps

    # Twin heavy inclined C-channel steel stringers
    for sx in (-1.0, 1.0):
        x = sx * (W * 0.5)
        b.c_channel((x, 0.0, 0.08), (x, run, rise + 0.04), depth=0.28, flange_w=0.10, thick=0.030,
                    mat="mk_steel_frame", bucket="mech", roll_deg=(90.0 if sx < 0 else -90.0))
        # Bottom & top bolted anchor shoes
        b.chamfer_box((x, 0.06, 0.03), (0.24, 0.34, 0.06), cut=0.03, mat="mk_gunmetal", bucket="mech")
        b.bolt_row((x - 0.06, -0.04, 0.065), (x + 0.06, -0.04, 0.065), 2, radius=0.016, mat="mk_chrome")
        b.chamfer_box((x, run + 0.04, rise - 0.08), (0.24, 0.22, 0.26), cut=0.03, mat="mk_gunmetal", bucket="mech")

    # 14 engineered anti-slip ribbed treads with yellow nosing strips & side mounting cleats
    for i in range(n_steps):
        ty = (i + 0.5) * dy
        tz = (i + 1) * dz
        # Main tread tray + 4 raised anti-slip grip ribs + high-vis yellow nosing bar
        b.box((0.0, ty, tz - 0.022), (W - 0.08, dy * 1.06, 0.044), "mk_grate", bucket="mech")
        b.box((0.0, ty - dy * 0.48, tz - 0.012), (W - 0.08, 0.042, 0.052), "mk_hazard_yellow", bucket="fine")
        for r_off in (-0.06, 0.0, 0.06):
            b.box((0.0, ty + r_off, tz + 0.005), (W - 0.14, 0.016, 0.012), "mk_gunmetal", bucket="fine")
        # Under-tread stiffener rib + end bolts into stringers
        b.box((0.0, ty, tz - 0.058), (W - 0.10, 0.032, 0.036), "mk_steel_dark", bucket="fine")
        for sx in (-1.0, 1.0):
            b.hex_bolt((sx * (W * 0.5 + 0.055), ty, tz - 0.02), rot=(0.0, math.pi * 0.5 * sx, 0.0), radius=0.014, mat="mk_chrome")

    # Twin tubular double safety handrails + gusseted stanchion posts with ball-joint elbows
    rail_h = 1.06
    mid_h = 0.56
    for sx in (-1.0, 1.0):
        rx = sx * (W * 0.5 + 0.04)
        # Main sloped top handrail + mid-rail
        b.tube((rx, 0.0, rail_h), (rx, run, rise + rail_h), 0.026, "mk_armor_hull", segs=14, bucket="smooth")
        b.tube((rx, 0.0, mid_h), (rx, run, rise + mid_h), 0.018, "mk_gunmetal", segs=12, bucket="smooth")
        # End return bends + spheres
        for py, pz in ((0.0, 0.0), (run, rise)):
            b.sphere((rx, py, pz + rail_h), 0.034, "mk_gunmetal", u_segs=14, v_segs=10)
            b.sphere((rx, py, pz + mid_h), 0.026, "mk_gunmetal", u_segs=12, v_segs=8)
        # 5 vertical stanchion posts bolted to stringer outer web
        for pi in range(5):
            t = pi / 4.0
            py = t * run
            pz = t * rise
            b.tube((rx, py, pz + 0.04), (rx, py, pz + rail_h), 0.022, "mk_steel_frame", segs=12, bucket="smooth")
            b.box((sx * (W * 0.5 + 0.015), py, pz + 0.06), (0.07, 0.10, 0.16), "mk_gunmetal", bucket="fine")
            b.hex_bolt((sx * (W * 0.5 + 0.055), py, pz + 0.09), rot=(0.0, math.pi * 0.5 * sx, 0.0), radius=0.014, mat="mk_chrome")
    # Wave 6G Tier-3 stringer rivet seams, stanchion anchor collars & bolted end splice plates
    for sx in (-1.0, 1.0):
        x_out = sx * (W * 0.5 + 0.052)
        t3.add_rivet_seam_strip(
            b, (x_out, 0.18, 0.24), (x_out, run - 0.18, rise - 0.14), width=0.044, thick=0.008,
            pitch=0.22, up=(sx, 0.0, 0.0), strip_mat="gunmetal",
        )
        t3.add_recessed_hex_bolt_plate(
            b, center=(x_out, 0.72, 0.76), width=0.24, height=0.18, thick=0.014, cols=2, rows=2,
            rot=(0.0, sx * math.pi * 0.5, 0.0), plate_mat="hull", bolt_mat="chrome",
        )
        t3.add_recessed_hex_bolt_plate(
            b, center=(x_out, 2.88, 2.92), width=0.24, height=0.18, thick=0.014, cols=2, rows=2,
            rot=(0.0, sx * math.pi * 0.5, 0.0), plate_mat="hull", bolt_mat="chrome",
        )
        t3.add_gusset_bracket_rib(
            b, center=(sx * (W * 0.5 - 0.04), 0.22, 0.06), length=0.22, height=0.22, thick=0.018, flange_w=0.052,
            lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5), mat="frame", flange_mat="gunmetal",
        )


def build_mk_safety_rail_4m(b: MicroBuilder) -> None:
    """Heavy chamfered stanchion railing (4.0x0.24x1.16m, X=-2..+2, base Z=0) w/ bolted flanges & recessed guide-light cap."""
    L = 4.0
    H = 1.12
    # Lower bolted industrial kickplate with hazard accent stripe
    b.box((0.0, 0.0, 0.095), (L - 0.04, 0.036, 0.15), "mk_gunmetal", bucket="mech")
    b.box((0.0, -0.022, 0.095), (L - 0.12, 0.012, 0.055), "mk_hazard_yellow", bucket="fine")
    # 4 heavy tapered chamfered stanchion posts on 4-bolt base plates
    post_xs = (-1.88, -0.62, 0.62, 1.88)
    for px in post_xs:
        b.chamfer_box((px, 0.0, 0.022), (0.20, 0.22, 0.044), cut=0.03, mat="mk_steel_dark", bucket="mech")
        for bx in (-0.068, 0.068):
            for by in (-0.075, 0.075):
                b.hex_bolt((px + bx, by, 0.046), radius=0.014, height=0.016, mat="mk_chrome")
        # Tapered extruded stanchion post with front gusset fin
        b.tapered_prism(
            [(-0.045, -0.055), (0.045, -0.055), (0.045, 0.055), (-0.045, 0.055)],
            [(-0.032, -0.036), (0.032, -0.036), (0.032, 0.036), (-0.032, 0.036)],
            0.04, H - 0.05, mat="mk_steel_frame", bucket="mech", center=(px, 0.0, 0.0),
        )
        # Mounting collar clamps for mid-bars
        for mz in (0.44, 0.76):
            b.chamfer_box((px, 0.0, mz), (0.105, 0.105, 0.07), cut=0.015, mat="mk_gunmetal", bucket="fine")
    # Twin horizontal mid-bars + sculpted chamfered top rail with recessed cyan guide-light cap
    for mz in (0.44, 0.76):
        b.tube((-L * 0.49, 0.0, mz), (L * 0.49, 0.0, mz), 0.022, "mk_armor_hull", segs=14, bucket="smooth")
    b.chamfer_box((0.0, 0.0, H), (L, 0.105, 0.078), cut=0.022, mat="mk_armor_hull", bucket="mech", axis="X")
    # Integrated recessed cyan guide-light strip along underside/front of top rail
    for sx in (-1.25, 0.0, 1.25):
        b.box((sx, -0.048, H - 0.008), (0.92, 0.018, 0.026), "mk_emissive_cyan", bucket="raw")
    # Armored end-cap bumpers
    for ex in (-L * 0.5, L * 0.5):
        b.chamfer_box((ex, 0.0, H), (0.06, 0.12, 0.095), cut=0.02, mat="mk_gunmetal", bucket="fine")
    # Wave 6G Tier-3 stanchion anchor flanges, kickplate rivet seam & splice plates (exact Z=0.0 base)
    for px in post_xs:
        t3.add_machined_anchor_flange(
            b, center=(px, 0.0, 0.0), outer_r=0.102, inner_r=0.052, height=0.048, bolt_count=4, gusset_count=2,
            mat="gunmetal", bolt_mat="chrome",
        )
    t3.add_rivet_seam_strip(
        b, (-1.82, -0.022, 0.135), (1.82, -0.022, 0.135), width=0.032, thick=0.007,
        pitch=0.18, up=(0.0, -1.0, 0.0), strip_mat="frame",
    )
    for px in (-0.62, 0.62):
        t3.add_recessed_hex_bolt_plate(
            b, center=(px, -0.052, 0.60), width=0.10, height=0.22, thick=0.012, cols=2, rows=2,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome",
        )


# ===========================================================================
# CATEGORY 2: ARMORED ENVELOPE & FACADE HARDWARE (11 - 20)
# ===========================================================================

def build_mk_armor_panel_4m(b: MicroBuilder) -> None:
    """Deeply layered recessed aerospace armor cladding bay (4.0x0.38x3.6m, X=-2..+2, Z=0..3.6, front -Y)."""
    W, H = 4.0, 3.6
    # Dark recessed structural bulkhead backing chassis (creates crisp deep shadow-gap seams!)
    b.box((0.0, 0.08, H * 0.5), (W - 0.04, 0.16, H - 0.04), "mk_steel_dark", bucket="plate")
    # Interlocking top & bottom tongue-and-groove flange rails
    for sz in (0.09, H - 0.09):
        b.chamfer_box((0.0, -0.02, sz), (W, 0.30, 0.18), cut=0.03, mat="mk_gunmetal", bucket="plate", axis="X")
        b.bolt_row((-1.80, -0.172, sz), (1.80, -0.172, sz), 8, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.017, mat="mk_chrome")

    # Twin left & right heavy vertical armor frame jambs
    for sx in (-1.88, 1.88):
        b.chamfer_box((sx, -0.02, H * 0.5), (0.22, 0.28, H - 0.34), cut=0.03, mat="mk_gunmetal", bucket="plate", axis="Z")
        b.bolt_row((sx, -0.162, 0.45), (sx, -0.162, H - 0.45), 6, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.016, mat="mk_chrome")

    # 6 deeply layered bevelled outer aerospace armor sub-plates with diagonal corner chamfers & shadow gaps!
    row_specs = [
        (0.72, 0.96, "mk_armor_hull"),   # lower heavy armor skirt
        (1.80, 1.06, "mk_armor_hull"),   # mid main hull cladding
        (2.88, 0.96, "mk_armor_hull"),   # upper sloped/chamfered armor
    ]
    for r_idx, (cz, ph, mat_p) in enumerate(row_specs):
        for c_idx, cx in enumerate((-0.86, 0.86)):
            pw = 1.64
            # Outer chamfered plate with 45-deg clipped corners
            b.chamfer_box((cx, -0.08, cz), (pw, 0.14, ph), cut=0.10, mat=mat_p, bucket="plate", axis="Y")
            # Raised stepped sub-armor bevelled boss on center panel
            if r_idx == 1:
                b.chamfer_box((cx, -0.145, cz), (pw * 0.72, 0.06, ph * 0.62), cut=0.08,
                              mat=("mk_accent_paint" if c_idx == 0 else "mk_armor_hull"), bucket="mech", axis="Y")
            # Countersunk perimeter hex fastener rows on every sub-plate
            for bz in (cz - ph * 0.38, cz + ph * 0.38):
                b.bolt_row((cx - pw * 0.36, -0.152, bz), (cx + pw * 0.36, -0.152, bz), 4,
                           rot=(math.pi * 0.5, 0.0, 0.0), radius=0.014, mat="mk_gunmetal")

    # Central vertical seam spine with recessed service latch & inspection hatch
    b.box((0.0, -0.03, H * 0.5), (0.09, 0.16, H - 0.36), "mk_steel_dark", bucket="mech")
    # Recessed mid-height service latch handle + hydraulic release cam
    b.chamfer_box((0.0, -0.13, 1.48), (0.34, 0.08, 0.42), cut=0.04, mat="mk_gunmetal", bucket="mech", axis="Y")
    b.box((0.0, -0.175, 1.48), (0.18, 0.035, 0.06), "mk_hazard_yellow", bucket="fine")
    b.box((0.0, -0.172, 1.62), (0.20, 0.018, 0.028), "mk_emissive_cyan", bucket="raw")
    # Upper recessed vent slots on top row
    for cx in (-0.86, 0.86):
        b.box((cx, -0.142, 2.88), (0.96, 0.04, 0.22), "mk_steel_dark", bucket="mech")
        b.louver_slats((cx, -0.148, 2.88), 0.88, 0.18, 0.06, 4, angle_deg=32.0, mat="mk_gunmetal")
    # Rear structural stiffening ribs for clean interior/backside look
    for rx in (-1.1, 0.0, 1.1):
        b.box((rx, 0.17, H * 0.5), (0.10, 0.08, H - 0.20), "mk_steel_frame", bucket="mech")
    # Wave 6G Tier-3 reactive armor sub-tiles, flush compression latch, angled louver vents & panel rivet seams
    for cx in (-0.86, 0.86):
        t3.add_ballistic_reactive_armor_tile(
            b, center=(cx, -0.145, 1.80), width=0.88, height=0.56, thick=0.048,
            tile_mat="accent" if cx < 0 else "hull", frame_mat="gunmetal", stripe_mat="hazard",
        )
        t3.add_angled_louver_vent_grille(
            b, center=(cx, -0.155, 2.88), width=0.88, height=0.22, depth=0.045, blade_count=5, angle_deg=30.0,
        )
        t3.add_recessed_hex_bolt_plate(
            b, center=(cx, -0.155, 0.72), width=0.52, height=0.26, thick=0.016, cols=3, rows=2,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome",
        )
    t3.add_compression_latch_handle(
        b, center=(0.0, -0.170, 1.48), width=0.16, height=0.22, depth=0.036, paddle_mat="hazard",
    )
    t3.add_rivet_seam_strip(
        b, (-1.82, -0.155, 1.24), (1.82, -0.155, 1.24), width=0.042, thick=0.008,
        pitch=0.18, up=(0.0, -1.0, 0.0), strip_mat="frame",
    )
    t3.add_rivet_seam_strip(
        b, (-1.82, -0.155, 2.34), (1.82, -0.155, 2.34), width=0.042, thick=0.008,
        pitch=0.18, up=(0.0, -1.0, 0.0), strip_mat="frame",
    )


def build_mk_hvac_louver_bay_4m(b: MicroBuilder) -> None:
    """Recessed multi-vane angled industrial ventilation intake unit (4.0x0.58x2.4m, Z=0..2.4, front -Y) w/ grill, actuators & fan."""
    W, H, D = 4.0, 2.4, 0.54
    cz = H * 0.5
    # Heavy chamfered outer intake shroud casing (4-sided hollow box frame)
    ft = 0.18
    for sz in (ft * 0.5, H - ft * 0.5):
        b.chamfer_box((0.0, 0.0, sz), (W, D, ft), cut=0.04, mat="mk_armor_hull", bucket="heavy", axis="X")
    for sx in (-W * 0.5 + ft * 0.5, 0.0, W * 0.5 - ft * 0.5):
        b.chamfer_box((sx, 0.0, cz), (ft, D, H - ft * 1.6), cut=0.03, mat="mk_gunmetal", bucket="plate", axis="Z")
    # Perimeter mounting bolt ring on front bezel
    b.bolt_row((-1.85, -D * 0.5 - 0.005, 0.09), (1.85, -D * 0.5 - 0.005, 0.09), 10, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.017, mat="mk_chrome")
    b.bolt_row((-1.85, -D * 0.5 - 0.005, H - 0.09), (1.85, -D * 0.5 - 0.005, H - 0.09), 10, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.017, mat="mk_chrome")

    # Deep dark plenum chamber backing + twin visible spinning multi-blade exhaust fan silhouettes behind louvers!
    b.box((0.0, D * 0.42, cz), (W - ft, 0.08, H - ft), "mk_steel_dark", bucket="raw")
    for fx in (-0.98, 0.98):
        # Circular fan shroud ring + central motor hub + 8 pitched fan blades
        b.ring((fx, 0.14, cz), 0.78, 0.68, 0.16, "mk_gunmetal", segs=24, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
        b.cylinder((fx, 0.18, cz), 0.20, 0.18, "mk_steel_frame", segs=16, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        for bi in range(8):
            ang = bi * math.pi / 4.0
            bx = fx + math.cos(ang) * 0.42
            bz = cz + math.sin(ang) * 0.42
            b.box((bx, 0.17, bz), (0.44, 0.035, 0.14), "mk_steel_frame", bucket="mech", rot=(0.45, ang, 0.0))

    # Twin banks of 11 angled storm louver slats + protective outer tubular grill bars
    for bx in (-0.98, 0.98):
        b.louver_slats((bx, -0.06, cz), 1.66, H - ft * 2.2, 0.22, 11, angle_deg=30.0, mat="mk_steel_frame")
        # Vertical outer protective debris-guard bars
        for gx in (-0.56, 0.0, 0.56):
            b.tube((bx + gx, -D * 0.40, ft), (bx + gx, -D * 0.40, H - ft), 0.016, "mk_gunmetal", segs=10, bucket="smooth")
        # Exposed damper actuator linkage rod on the side of each louver bank
        b.tube((bx + 0.80, -0.18, ft + 0.10), (bx + 0.80, -0.18, H - ft - 0.10), 0.018, "mk_chrome", segs=10, bucket="smooth")
        b.box((bx + 0.80, -0.18, H - ft - 0.28), (0.14, 0.14, 0.24), "mk_accent_paint", bucket="mech")

    # Central intake status gauge & warning stencil
    b.pressure_gauge((0.0, -D * 0.52, cz + 0.35), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.065, glow_mat="mk_emissive_amber")
    b.box((0.0, -D * 0.51, cz - 0.22), (0.10, 0.025, 0.26), "mk_emissive_amber", bucket="raw")
    # Wave 6G Tier-3 recessed aerodynamic louver banks, hydraulic damper pistons, junction box & bezel rivet seams
    for bx in (-0.98, 0.98):
        t3.add_angled_louver_vent_grille(
            b, center=(bx, -0.16, cz), width=1.56, height=1.84, depth=0.075, blade_count=10, angle_deg=28.0,
        )
        t3.add_telescoping_hydraulic_piston(
            b, p0=(bx + 0.78, -0.18, 0.34), p1=(bx + 0.78, -0.18, H - 0.42), barrel_r=0.024, extend_frac=0.45,
            stages=2, barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome",
        )
    t3.add_cable_gland_junction_box(
        b, center=(0.0, -D * 0.5 + 0.02, 0.54), width=0.16, height=0.22, depth=0.065, glands_bottom=2, glands_side=0,
    )
    t3.add_rivet_seam_strip(
        b, (-1.86, -D * 0.5, H - 0.09), (1.86, -D * 0.5, H - 0.09), width=0.044, thick=0.008,
        pitch=0.20, up=(0.0, -1.0, 0.0), strip_mat="frame",
    )


def build_mk_blast_shutter_4m(b: MicroBuilder) -> None:
    """Heavy segmented armored window/hangar storm-shutter assembly (4.0x0.52x3.2m, Z=0..3.2, front -Y)."""
    W, H = 4.0, 3.2
    # Heavy vertical U-channel guide tracks on left & right with wear strips and anchor bolts
    for sx in (-1.0, 1.0):
        tx = sx * (W * 0.5 - 0.14)
        b.c_channel((tx, -0.04, 0.0), (tx, -0.04, H - 0.42), depth=0.34, flange_w=0.26, thick=0.045,
                    mat="mk_gunmetal", bucket="plate", roll_deg=(0.0 if sx < 0 else 180.0))
        b.box((tx - sx * 0.09, -0.14, (H - 0.42) * 0.5), (0.04, 0.06, H - 0.54), "mk_hazard_yellow", bucket="fine")
        b.bolt_row((tx + sx * 0.08, -0.22, 0.25), (tx + sx * 0.08, -0.22, H - 0.65), 7,
                   rot=(math.pi * 0.5, 0.0, 0.0), radius=0.018, mat="mk_chrome")

    # Massive top motorized armored roller drum housing (Z = 2.66..3.20)
    b.chamfer_box((0.0, -0.06, H - 0.27), (W + 0.08, 0.56, 0.54), cut=0.07, mat="mk_armor_hull", bucket="heavy", axis="X")
    # Bolted front inspection hatches on the roller housing
    for hx in (-1.05, 0.0, 1.05):
        b.chamfer_box((hx, -0.34, H - 0.27), (0.86, 0.05, 0.34), cut=0.04, mat="mk_gunmetal", bucket="mech", axis="Y")
        b.bolt_row((hx - 0.34, -0.37, H - 0.16), (hx + 0.34, -0.37, H - 0.16), 3, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.013, mat="mk_chrome")
        b.bolt_row((hx - 0.34, -0.37, H - 0.38), (hx + 0.34, -0.37, H - 0.38), 3, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.013, mat="mk_chrome")
    # Side electric drive motor housing + manual override gear on +X end
    b.cylinder((W * 0.5 + 0.18, -0.06, H - 0.27), 0.18, 0.32, "mk_steel_frame", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    b.handwheel_valve((W * 0.5 + 0.32, -0.06, H - 0.27), rot=(0.0, math.pi * 0.5, 0.0), radius=0.16, mat="mk_accent_red")

    # 8 interlocking armored horizontal blast-shutter slats (lowered 75%, Z = 0.72..2.64)
    n_slats = 8
    slat_h = 0.23
    for i in range(n_slats):
        sz = 0.84 + i * (slat_h + 0.012)
        b.chamfer_box((0.0, -0.04, sz), (W - 0.42, 0.15, slat_h), cut=0.025, mat="mk_armor_hull", bucket="plate", axis="X")
        # Interlocking hinge knuckle ridge between slats
        b.box((0.0, -0.115, sz - slat_h * 0.45), (W - 0.46, 0.04, 0.038), "mk_gunmetal", bucket="fine")
        # Vertical stiffening gussets along slats
        for rx in (-1.15, 0.0, 1.15):
            b.box((rx, -0.125, sz), (0.08, 0.036, slat_h * 0.78), "mk_steel_frame", bucket="fine")

    # Heavy bottom leading-edge blast-seal beam with rubber bumper & hazard trim
    b.chamfer_box((0.0, -0.04, 0.64), (W - 0.38, 0.22, 0.18), cut=0.03, mat="mk_gunmetal", bucket="plate", axis="X")
    b.box((0.0, -0.04, 0.52), (W - 0.42, 0.14, 0.065), "mk_upholstery", bucket="mech")
    b.atlas_quad((-0.85, -0.155, 0.64), 1.65, 0.12, atlas="signage", region="hazard_trim", facing="-Y")
    b.atlas_quad((+0.85, -0.155, 0.64), 1.65, 0.12, atlas="signage", region="hazard_trim", facing="-Y")
    # Recessed lower sill threshold & warning status beacon
    b.box((0.0, -0.04, 0.05), (W - 0.26, 0.32, 0.10), "mk_steel_dark", bucket="mech")
    b.cylinder((-W * 0.5 + 0.14, -0.24, H - 0.27), 0.06, 0.12, "mk_emissive_amber", segs=14, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    # Wave 6G Tier-3 overhead roller track, manual override handwheel, bolted hatches & Fresnel status beacon
    t3.add_sliding_door_track_and_seal(
        b, center=(0.0, -0.08, 2.66), length=W - 0.28, track_w=0.16, track_h=0.075, is_overhead=True,
    )
    for hx in (-1.05, 0.0, 1.05):
        t3.add_recessed_hex_bolt_plate(
            b, center=(hx, -0.355, H - 0.27), width=0.76, height=0.28, thick=0.016, cols=3, rows=2,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome",
        )
    t3.add_rotary_handwheel_valve(
        b, center=(W * 0.5 + 0.26, -0.06, H - 0.27), radius=0.15, spokes=5, stem_h=0.12,
        rot=(0.0, math.pi * 0.5, 0.0), wheel_mat="accent_red",
    )
    t3.add_fresnel_strobe_beacon(
        b, center=(-W * 0.5 + 0.14, -0.24, H - 0.27), radius=0.068, height=0.14, guard_posts=4,
        rot=(math.pi * 0.5, 0.0, 0.0), emitter_mat="emi_amber",
    )
    t3.add_rivet_seam_strip(
        b, (-1.72, -0.125, 1.62), (1.72, -0.125, 1.62), width=0.042, thick=0.008,
        pitch=0.18, up=(0.0, -1.0, 0.0), strip_mat="frame",
    )


def build_mk_aero_shroud_fin_4m(b: MicroBuilder) -> None:
    """Sculpted swept compound-angled titanium aerodynamic facade/tower fin (0.64x1.40x4.0m, Z=0..4.0, protrudes -Y)."""
    H = 4.0
    # Heavy bolted root mounting flange at +Y back face
    b.chamfer_box((0.0, 0.10, H * 0.5), (0.66, 0.16, H - 0.06), cut=0.04, mat="mk_gunmetal", bucket="plate", axis="Y")
    for sx in (-0.24, 0.24):
        b.bolt_row((sx, 0.185, 0.25), (sx, 0.185, H - 0.25), 8, rot=(-math.pi * 0.5, 0.0, 0.0), radius=0.018, mat="mk_chrome")

    # Swept tapered aerodynamic airfoil fin lofted in 4 segmented panel tiers (creating crisp horizontal panel lines!)
    tier_zs = [0.04, 1.02, 2.02, 3.02, 3.96]
    for i in range(4):
        z0, z1 = tier_zs[i] + 0.02, tier_zs[i + 1] - 0.02
        t0, t1 = z0 / H, z1 / H
        # Aerodynamic sweep curve: flares out smoothly in -Y then sweeps sharply back at upper tip
        lead0 = -0.78 - 0.52 * math.sin(t0 * math.pi * 0.82)
        lead1 = -0.78 - 0.52 * math.sin(t1 * math.pi * 0.82)
        w0 = 0.26 * (1.0 - 0.24 * t0)
        w1 = 0.26 * (1.0 - 0.24 * t1)
        pts0 = [(-w0, 0.04), (w0, 0.04), (w0 * 0.62, lead0 * 0.62), (0.04, lead0), (-0.04, lead0), (-w0 * 0.62, lead0 * 0.62)]
        pts1 = [(-w1, 0.04), (w1, 0.04), (w1 * 0.62, lead1 * 0.62), (0.04, lead1), (-0.04, lead1), (-w1 * 0.62, lead1 * 0.62)]
        b.tapered_prism(pts0, pts1, z0, z1, mat="mk_armor_hull", bucket="plate")
        # Dark recessed shadow-gap collar between segmented fin skins
        if i < 3:
            b.box((0.0, lead1 * 0.45, z1 + 0.02), (w1 * 1.4, abs(lead1) * 0.82, 0.036), "mk_steel_dark", bucket="fine")
        # Fastener rows along side root flank
        zm = (z0 + z1) * 0.5
        wm = (w0 + w1) * 0.5
        for sx in (-1.0, 1.0):
            b.bolt_row((sx * (wm * 0.84), -0.14, z0 + 0.16), (sx * (wm * 0.84), -0.14, z1 - 0.16), 3,
                       rot=(0.0, math.pi * 0.5 * sx, 0.0), radius=0.014, mat="mk_gunmetal")

    # Recessed vertical indirect light channel embedded into both sides of the spine + leading edge trim
    for sx in (-1.0, 1.0):
        b.beam((sx * 0.19, -0.52, 0.25), (sx * 0.14, -0.78, 3.65), 0.032, 0.055, "mk_steel_dark", bucket="mech")
        b.beam((sx * 0.18, -0.54, 0.30), (sx * 0.13, -0.80, 3.60), 0.018, 0.026, "mk_emissive_cyan", bucket="raw")
    # Sculpted upper cooling intake scoop hood & tip navigation beacon
    b.chamfer_box((0.0, -0.64, 3.45), (0.34, 0.48, 0.44), cut=0.05, mat="mk_gunmetal", bucket="mech", axis="X")
    t3.add_angled_louver_vent_grille(
        b, center=(0.0, -0.87, 3.45), width=0.26, height=0.30, depth=0.065, blade_count=6, angle_deg=26.0,
    )
    t3.add_fresnel_strobe_beacon(
        b, center=(0.0, -0.96, 3.82), radius=0.052, height=0.16, guard_posts=4, emitter_mat="emi_warm",
    )
    for sx in (-1.0, 1.0):
        t3.add_rivet_seam_strip(
            b, (sx * 0.21, -0.12, 0.36), (sx * 0.17, -0.12, 3.64), width=0.036, thick=0.007,
            pitch=0.20, up=(sx, 0.0, 0.0), strip_mat="gunmetal",
        )
    for rz in (0.65, 2.00, 3.35):
        t3.add_recessed_hex_bolt_plate(
            b, center=(0.0, 0.175, rz), width=0.46, height=0.28, thick=0.014, cols=2, rows=2,
            rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome",
        )


def build_mk_ballistic_window_4m(b: MicroBuilder) -> None:
    """Deep-recessed canted multi-pane reinforced viewport unit (4.0x0.62x2.6m, Z=0..2.6, front -Y) w/ mullions & sill vents."""
    W, H, D = 4.0, 2.6, 0.58
    cz = H * 0.5
    # Heavy chamfered outer ballistic armor surround hood (cantilevered brow overhang at top!)
    b.chamfer_box((0.0, -0.08, H - 0.14), (W, D + 0.16, 0.28), cut=0.05, mat="mk_armor_hull", bucket="heavy", axis="X")
    b.chamfer_box((0.0, 0.0, 0.18), (W, D, 0.36), cut=0.05, mat="mk_armor_hull", bucket="heavy", axis="X")
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * (W * 0.5 - 0.14), -0.02, cz), (0.28, D + 0.04, H - 0.40), cut=0.04, mat="mk_armor_hull", bucket="plate")
        b.bolt_row((sx * (W * 0.5 - 0.14), -D * 0.5 - 0.02, 0.48), (sx * (W * 0.5 - 0.14), -D * 0.5 - 0.02, H - 0.42),
                   5, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.017, mat="mk_chrome")

    # Inner dark anodized pressure gasket frame
    b.box((0.0, 0.06, H - 0.30), (W - 0.50, 0.32, 0.09), "mk_steel_dark", bucket="mech")
    b.box((0.0, 0.06, 0.40), (W - 0.50, 0.32, 0.09), "mk_steel_dark", bucket="mech")

    # 3 canted (8 deg outward) heavy chamfered structural vertical mullions with bolt bosses
    cant = math.radians(-8.0)
    for mx in (-1.18, 0.0, 1.18):
        b.chamfer_box((mx, 0.04, cz + 0.04), (0.14, 0.30, H - 0.58), cut=0.025, mat="mk_gunmetal", bucket="mech", rot=(cant, 0.0, 0.0))
        b.box((mx, -0.10, cz + 0.04), (0.045, 0.045, H - 0.64), "mk_armor_hull", bucket="fine", rot=(cant, 0.0, 0.0))
        for bz in (0.65, 1.35, 2.05):
            b.hex_bolt((mx, -0.13, bz), rot=(math.pi * 0.5 + cant, 0.0, 0.0), radius=0.015, mat="mk_chrome")

    # 4 canted opaque armored viewport bays w/ recessed carbon-slate backing, pressure gaskets & blast slats (ZERO glass!)
    pane_xs = (-1.52, -0.59, 0.59, 1.52)
    pane_ws = (0.56, 1.04, 1.04, 0.56)
    for px, pw in zip(pane_xs, pane_ws):
        b.box((px, 0.12, cz + 0.05), (pw, 0.032, H - 0.64), "mk_steel_dark", bucket="mech", rot=(cant, 0.0, 0.0))
        # Recessed inner chrome optical bezel perimeter frame + angled armored blast-slat bars
        for ez in (0.58, 1.24, 1.92):
            b.box((px, 0.03, ez), (pw + 0.02, 0.06, 0.042), "mk_gunmetal", bucket="fine", rot=(cant, 0.0, 0.0))
        b.box((px, 0.095, 2.14), (pw - 0.08, 0.016, 0.024), "mk_emissive_cyan", bucket="raw", rot=(cant, 0.0, 0.0))
        # Subtle horizontal transom safety bar across upper third
        b.box((px, -0.02, 1.92), (pw + 0.04, 0.08, 0.065), "mk_gunmetal", bucket="fine")

    # Lower sill Tier-3 HVAC defroster vent louver slots, coping brow & exterior rainwater drip lip
    for vx in (-1.15, 0.0, 1.15):
        t3.add_angled_louver_vent_grille(
            b, center=(vx, -D * 0.48, 0.18), width=0.92, height=0.18, depth=0.065, blade_count=4, angle_deg=26.0,
        )
    t3.add_architectural_coping_drip_trim(
        b, center=(0.0, -0.08, H - 0.06), length=W - 0.08, width=D + 0.12, height=0.095, joints=3,
        coping_mat="hull", trim_mat="gunmetal",
    )
    for sx in (-1.0, 1.0):
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx * (W * 0.5 - 0.14), -D * 0.5 - 0.015, cz), width=0.22, height=0.42, thick=0.014,
            cols=2, rows=3, rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome",
        )
    # Recessed under-brow warm/cyan architectural accent strip
    b.box((0.0, -D * 0.42, H - 0.285), (W - 0.60, 0.045, 0.024), "mk_emissive_cyan", bucket="raw")


def build_mk_maint_balcony_4m(b: MicroBuilder) -> None:
    """Cantilevered exterior facade maintenance platform (4.0x1.70x2.6m, deck Z=0, protrudes -Y) w/ grate, hatch & cage ladder."""
    W = 4.0
    D = 1.55
    # Grated deck (left main bay + right access hatch bay!)
    b.perforated_grate((-0.55, -D * 0.5, -0.025), 2.75, D - 0.16, thick=0.045, cell_x=0.22, cell_y=0.16, bar_t=0.018, mat="mk_grate", frame_mat="mk_gunmetal")
    # Framed hinged floor access hatch on the right side (X=+1.35)
    b.chamfer_box((1.35, -D * 0.5, -0.02), (1.04, D - 0.22, 0.07), cut=0.03, mat="mk_gunmetal", bucket="mech")
    b.chamfer_box((1.35, -D * 0.5, 0.025), (0.86, 0.86, 0.045), cut=0.04, mat="mk_armor_hull", bucket="plate")
    b.box((1.35, -D * 0.5 - 0.34, 0.062), (0.28, 0.035, 0.035), "mk_hazard_yellow", bucket="fine")  # grab handle
    # Perimeter structural C-channel deck fascia & yellow kickplate
    b.c_channel((-W * 0.5, -D, -0.09), (W * 0.5, -D, -0.09), depth=0.20, flange_w=0.10, thick=0.026, mat="mk_steel_frame", bucket="mech")
    for sx in (-1.0, 1.0):
        b.c_channel((sx * W * 0.5, 0.0, -0.09), (sx * W * 0.5, -D, -0.09), depth=0.20, flange_w=0.10, thick=0.026, mat="mk_steel_frame", bucket="mech")
    b.box((0.0, -D - 0.02, 0.07), (W, 0.028, 0.14), "mk_hazard_yellow", bucket="fine")
    # 3 heavy triangular cantilevered underside gusset brackets anchored to Y=0 facade wall
    for bx in (-1.70, 0.0, 1.70):
        b.beam((bx, 0.0, -1.15), (bx, -D + 0.08, -0.14), 0.09, 0.12, "mk_steel_frame", bucket="mech")
        b.extrude_poly([(0.0, -0.14), (-D + 0.12, -0.14), (0.0, -1.10)], 0.036, axis="X", center=(bx, 0.0, 0.0), mat="mk_gunmetal", bucket="mech")
        b.ring((bx, -0.42, -0.42), 0.14, 0.10, 0.052, "mk_armor_hull", segs=16, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        b.box((bx, 0.03, -0.58), (0.28, 0.06, 1.24), "mk_steel_dark", bucket="mech")
        b.bolt_row((bx, 0.065, -1.08), (bx, 0.065, -0.08), 4, rot=(-math.pi * 0.5, 0.0, 0.0), radius=0.018, mat="mk_chrome")

    # Wrap-around tubular safety handrails (front + both sides, height 1.12m)
    rh = 1.12
    for hz in (0.56, rh):
        b.tube((-W * 0.5, -D, hz), (W * 0.5, -D, hz), 0.024 if hz > 1.0 else 0.018, "mk_armor_hull", segs=12, bucket="smooth")
        for sx in (-1.0, 1.0):
            b.tube((sx * W * 0.5, 0.0, hz), (sx * W * 0.5, -D, hz), 0.024 if hz > 1.0 else 0.018, "mk_armor_hull", segs=12, bucket="smooth")
    for px in (-W * 0.5, -0.70, 0.70, W * 0.5):
        b.tube((px, -D, 0.0), (px, -D, rh), 0.024, "mk_gunmetal", segs=12, bucket="smooth")
    for sx in (-1.0, 1.0):
        b.tube((sx * W * 0.5, -0.08, 0.0), (sx * W * 0.5, -0.08, rh), 0.024, "mk_gunmetal", segs=12, bucket="smooth")

    # Vertical industrial safety-cage ladder rising on right side (X=+1.35, Y=-0.18, Z=0..2.55m)!
    lx = 1.35
    ly = -0.22
    for sx in (-0.22, 0.22):
        b.tube((lx + sx, ly, 0.0), (lx + sx, ly, 2.55), 0.022, "mk_steel_frame", segs=10, bucket="smooth")
    for ri in range(8):
        rz = 0.28 + ri * 0.30
        b.tube((lx - 0.22, ly, rz), (lx + 0.22, ly, rz), 0.015, "mk_hazard_yellow", segs=8, bucket="smooth")
    # Curved safety hoop cage around upper ladder (Z=1.15..2.50)
    for hz in (1.20, 1.85, 2.48):
        hoop_pts = []
        for si in range(13):
            a = -math.pi * 0.15 + math.pi * 1.30 * (si / 12.0)
            hoop_pts.append(Vector((lx + math.cos(a) * 0.38, ly - 0.34 - math.sin(a) * 0.36, hz)))
        b.sweep_polyline(hoop_pts, radius=0.014, ring_segs=8, mat="mk_gunmetal", bucket="smooth")
    for ang_deg in (30, 90, 150):
        a = math.radians(ang_deg)
        cx = lx + math.cos(a) * 0.38
        cy = ly - 0.34 - math.sin(a) * 0.36
        b.tube((cx, cy, 1.20), (cx, cy, 2.48), 0.012, "mk_gunmetal", segs=8, bucket="smooth")
    # Wave 6G Tier-3 deck trench grating, hinged floor hatch hardware, underside gussets & fascia seam
    t3.add_grated_trench_frame(
        b, center=(-0.55, -D * 0.5, -0.004), length=2.60, width=0.52, depth=0.055, bar_pitch=0.072,
    )
    for hx in (1.06, 1.64):
        t3.add_hinge_knuckle_pin(
            b, center=(hx, -D * 0.5 + 0.42, 0.042), length=0.16, leaf_w=0.052, leaf_t=0.010, knuckle_r=0.014,
            knuckles=5, rot=(0.0, math.pi * 0.5, 0.0),
        )
    t3.add_compression_latch_handle(
        b, center=(1.35, -D * 0.5 - 0.30, 0.048), width=0.14, height=0.16, depth=0.026,
        rot=(-math.pi * 0.5, 0.0, 0.0), paddle_mat="hazard",
    )
    for bx in (-1.70, 0.0, 1.70):
        t3.add_gusset_bracket_rib(
            b, center=(bx, -0.06, -0.54), length=0.38, height=0.36, thick=0.022, flange_w=0.064,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5), mat="frame", flange_mat="gunmetal",
        )
    t3.add_rivet_seam_strip(
        b, (-1.92, -D - 0.008, -0.09), (1.92, -D - 0.008, -0.09), width=0.044, thick=0.008,
        pitch=0.20, up=(0.0, -1.0, 0.0), strip_mat="frame",
    )


def build_mk_ribbed_bulkhead_4m(b: MicroBuilder) -> None:
    """Heavy vertical ribbed structural steel industrial wall plate (4.0x0.36x3.6m, Z=0..3.6, front -Y) w/ patch seams & tie-bar."""
    W, H = 4.0, 3.6
    # Base steel bulkhead backing sheet
    b.box((0.0, 0.06, H * 0.5), (W - 0.02, 0.14, H - 0.04), "mk_steel_frame", bucket="plate")
    # Heavy top & bottom structural C-header channels
    for sz in (0.11, H - 0.11):
        b.chamfer_box((0.0, -0.04, sz), (W, 0.32, 0.22), cut=0.03, mat="mk_gunmetal", bucket="heavy", axis="X")
        b.bolt_row((-1.80, -0.205, sz), (1.80, -0.205, sz), 9, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.017, mat="mk_chrome")

    # 8 pressed trapezoidal vertical stiffening ribs across the 4m bay
    n_ribs = 8
    step = (W - 0.30) / n_ribs
    rib_prof = [(-0.14, 0.0), (0.14, 0.0), (0.085, -0.14), (-0.085, -0.14)]
    for i in range(n_ribs):
        rx = -W * 0.5 + 0.15 + (i + 0.5) * step
        b.extrude_poly(rib_prof, H - 0.44, axis="Z", center=(rx, -0.01, H * 0.5), mat="mk_armor_hull", bucket="mech")

    # Heavy bolted horizontal mid-height structural tie-bar with clamp cleats
    b.chamfer_box((0.0, -0.16, 1.82), (W - 0.06, 0.09, 0.24), cut=0.025, mat="mk_gunmetal", bucket="plate", axis="X")
    b.bolt_row((-1.82, -0.208, 1.88), (1.82, -0.208, 1.88), 10, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.015, mat="mk_chrome")
    b.bolt_row((-1.82, -0.208, 1.76), (1.82, -0.208, 1.76), 10, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.015, mat="mk_chrome")

    # Overlapping riveted industrial field-repair armor patch plate on lower-left quadrant
    b.chamfer_box((-0.92, -0.175, 0.96), (1.18, 0.055, 0.84), cut=0.06, mat="mk_accent_paint", bucket="mech", axis="Y")
    b.bolt_row((-1.42, -0.205, 1.30), (-0.42, -0.205, 1.30), 5, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.014, mat="mk_chrome")
    b.bolt_row((-1.42, -0.205, 0.62), (-0.42, -0.205, 0.62), 5, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.014, mat="mk_chrome")
    # Crisp industrial stenciled bulkhead warning plate on upper-right
    b.box((0.96, -0.165, 2.72), (1.10, 0.04, 0.44), "mk_steel_dark", bucket="fine")
    b.atlas_quad((0.96, -0.188, 2.72), 1.02, 0.38, atlas="signage", region="restricted_access", facing="-Y")
    # Wave 6G Tier-3 corrugated industrial cladding bays, horizontal tie-bar seam & junction box
    t3.add_corrugated_ribbed_sheet_panel(
        b, center=(0.94, -0.135, 0.96), width=1.68, height=1.24, depth=0.045, ribs=9,
        sheet_mat="hull", frame_mat="gunmetal",
    )
    t3.add_corrugated_ribbed_sheet_panel(
        b, center=(-0.94, -0.135, 2.68), width=1.68, height=1.24, depth=0.045, ribs=9,
        sheet_mat="hull", frame_mat="gunmetal",
    )
    t3.add_recessed_hex_bolt_plate(
        b, center=(-0.92, -0.195, 0.96), width=0.68, height=0.44, thick=0.014, cols=3, rows=2,
        rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="accent", bolt_mat="chrome",
    )
    t3.add_rivet_seam_strip(
        b, (-1.86, -0.200, 1.82), (1.86, -0.200, 1.82), width=0.046, thick=0.008,
        pitch=0.18, up=(0.0, -1.0, 0.0), strip_mat="frame",
    )
    t3.add_cable_gland_junction_box(
        b, center=(0.0, -0.16, 2.72), width=0.26, height=0.22, depth=0.075, glands_bottom=2, glands_side=1,
    )


def build_mk_thermal_tile_array(b: MicroBuilder) -> None:
    """Hexagonal/chamfered dark ablative ceramic heat-shield panel cluster (2.4x0.26x2.4m, centered X/Z, front -Y)."""
    # Heavy titanium thermal backing sub-frame with bolted perimeter lugs
    b.chamfer_box((0.0, 0.06, 0.0), (2.40, 0.12, 2.40), cut=0.14, mat="mk_gunmetal", bucket="plate", axis="Y")
    # Thermal expansion shadow-gap base blanket
    b.box((0.0, -0.01, 0.0), (2.22, 0.04, 2.22), "mk_steel_dark", bucket="raw")
    # 4 corner titanium mounting bracket ears + thermal thermocouple pins
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            b.chamfer_box((sx * 1.12, -0.02, sz * 1.12), (0.28, 0.16, 0.28), cut=0.04, mat="mk_armor_hull", bucket="mech", axis="Y")
            b.hex_bolt((sx * 1.12, -0.105, sz * 1.12), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.022, height=0.024, mat="mk_chrome")

    # 19 interlocking bevelled hexagonal ablative ceramic tiles in honeycomb cluster!
    tile_r = 0.275
    dx = tile_r * 1.58
    dz = tile_r * math.sqrt(3.0) * 1.04
    hex_pts = [(math.cos(math.pi / 3.0 * i) * tile_r, math.sin(math.pi / 3.0 * i) * tile_r) for i in range(6)]
    hex_top = [(math.cos(math.pi / 3.0 * i) * tile_r * 0.86, math.sin(math.pi / 3.0 * i) * tile_r * 0.86) for i in range(6)]
    coords = []
    for col in range(-2, 3):
        for row in range(-2, 3):
            cx = col * dx
            cz = row * dz + (dz * 0.5 if col % 2 != 0 else 0.0)
            if abs(cx) <= 0.94 and abs(cz) <= 0.94:
                coords.append((cx, cz))

    for idx, (cx, cz) in enumerate(coords):
        # Tapered faceted ablative ceramic tile (base -> bevelled face toward -Y)
        b.push_xform(Matrix.Translation(Vector((cx, -0.03, cz))) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
        mat_t = "mk_ceramic_tile" if (idx % 5 != 0) else "mk_steel_dark"
        b.tapered_prism(hex_pts, hex_top, 0.0, 0.088, mat=mat_t, bucket="mech")
        # Recessed titanium ceramic-retention pin cap at center of each hex tile
        b.cylinder((0.0, 0.0, 0.092), 0.026, 0.016, "mk_gunmetal", segs=6, bucket="fine")
        b.pop_xform()

    # Perimeter thermal sensor manifold rail along bottom edge
    b.tube((-0.95, -0.08, -1.16), (0.95, -0.08, -1.16), 0.022, "mk_accent_paint", segs=10, bucket="smooth")
    b.box((0.0, -0.10, -1.16), (0.28, 0.06, 0.09), "mk_gunmetal", bucket="fine")
    b.box((0.0, -0.132, -1.16), (0.12, 0.015, 0.025), "mk_emissive_amber", bucket="raw")
    # Wave 6G Tier-3 corner mounting anchor plates, ballistic edge guard tiles, thermocouple box & top seam
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            t3.add_recessed_hex_bolt_plate(
                b, center=(sx * 1.12, -0.092, sz * 1.12), width=0.22, height=0.22, thick=0.014, cols=2, rows=2,
                rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="hull", bolt_mat="chrome",
            )
    for sx in (-0.82, 0.82):
        t3.add_ballistic_reactive_armor_tile(
            b, center=(sx, -0.075, 1.04), width=0.38, height=0.22, thick=0.042,
            tile_mat="ceramic", frame_mat="gunmetal", stripe_mat="hazard",
        )
    t3.add_cable_gland_junction_box(
        b, center=(0.0, -0.08, -1.12), width=0.24, height=0.16, depth=0.065, glands_bottom=2, glands_side=0,
    )
    t3.add_rivet_seam_strip(
        b, (-0.98, -0.065, 1.16), (0.98, -0.065, 1.16), width=0.040, thick=0.008,
        pitch=0.14, up=(0.0, -1.0, 0.0), strip_mat="frame",
    )


def build_mk_parapet_cap_4m(b: MicroBuilder) -> None:
    """Sloped armored roof parapet wall cap (4.0x0.76x0.98m, X=-2..+2, base Z=0) w/ scuppers, D-rings & beacon socket."""
    L = 4.0
    # Lower concrete/armor parapet wall core with sloped outer weathering coping
    prof_yz = [
        (-0.36, 0.0), (0.36, 0.0), (0.36, 0.72), (0.28, 0.92), (-0.18, 0.96), (-0.38, 0.80), (-0.38, 0.14),
    ]
    b.extrude_poly(prof_yz, L - 0.04, axis="X", center=(0.0, 0.0, 0.0), mat="mk_concrete", bucket="heavy")
    # Segmented bolted titanium coping armor plates along the sloped top crest
    for ix in range(4):
        cx = -1.5 + ix * 1.0
        b.chamfer_box((cx, -0.02, 0.93), (0.95, 0.56, 0.09), cut=0.025, mat="mk_armor_hull", bucket="plate", rot=(math.radians(-6), 0.0, 0.0))
        b.bolt_row((cx - 0.36, -0.22, 0.965), (cx + 0.36, -0.22, 0.965), 3, radius=0.016, mat="mk_chrome")

    # 2 recessed rainwater drainage scupper slots with vertical grate bars near base
    for sx in (-1.15, 1.15):
        b.box((sx, -0.36, 0.22), (0.58, 0.14, 0.22), "mk_steel_dark", bucket="mech")
        b.chamfer_box((sx, -0.38, 0.22), (0.64, 0.06, 0.28), cut=0.03, mat="mk_gunmetal", bucket="mech", axis="Y")
        for gx in (-0.20, -0.10, 0.0, 0.10, 0.20):
            b.box((sx + gx, -0.39, 0.22), (0.018, 0.04, 0.18), "mk_steel_frame", bucket="fine")
        # Drainage spout lip projecting outward
        b.box((sx, -0.44, 0.10), (0.56, 0.16, 0.032), "mk_gunmetal", bucket="fine", rot=(math.radians(14), 0.0, 0.0))

    # 3 forged safety-harness anchor D-rings mounted on the inner roof face (+Y)
    for dx in (-1.45, 0.0, 1.45):
        b.chamfer_box((dx, 0.38, 0.52), (0.22, 0.06, 0.22), cut=0.03, mat="mk_gunmetal", bucket="mech", axis="Y")
        b.ring((dx, 0.45, 0.52), 0.078, 0.050, 0.028, "mk_hazard_yellow", segs=16, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        for bx in (-0.07, 0.07):
            b.hex_bolt((dx + bx, 0.415, 0.59), rot=(-math.pi * 0.5, 0.0, 0.0), radius=0.014, mat="mk_chrome")

    # Corner warning beacon pedestal socket at +X end + rear maintenance toe-rail
    b.cylinder((1.72, -0.05, 1.02), 0.12, 0.12, "mk_gunmetal", segs=16, bucket="mech")
    b.cylinder((1.72, -0.05, 1.14), 0.065, 0.14, "mk_emissive_red", segs=14, bucket="raw")
    b.ring((1.72, -0.05, 1.13), 0.09, 0.075, 0.03, "mk_steel_dark", segs=14, bucket="fine")
    b.tube((-L * 0.48, 0.34, 1.14), (1.45, 0.34, 1.14), 0.022, "mk_steel_frame", segs=10, bucket="smooth")
    for px in (-1.75, -0.60, 0.55, 1.42):
        b.tube((px, 0.34, 0.88), (px, 0.34, 1.14), 0.020, "mk_gunmetal", segs=10, bucket="smooth")
    # Wave 6G Tier-3 watershed coping drip trim, recessed D-rings, scupper grilles & Fresnel beacon
    t3.add_architectural_coping_drip_trim(
        b, center=(0.0, -0.02, 0.94), length=3.86, width=0.52, height=0.088, joints=3,
        coping_mat="hull", trim_mat="gunmetal",
    )
    for dx in (-1.45, 0.0, 1.45):
        t3.add_tie_down_d_ring_recess(
            b, center=(dx, 0.37, 0.52), size=0.18, depth=0.034, ring_r=0.050,
            rot=(-math.pi * 0.5, 0.0, 0.0),
        )
    for sx in (-1.15, 1.15):
        t3.add_angled_louver_vent_grille(
            b, center=(sx, -0.38, 0.22), width=0.56, height=0.22, depth=0.055, blade_count=4, angle_deg=24.0,
        )
    t3.add_fresnel_strobe_beacon(
        b, center=(1.72, -0.05, 0.98), radius=0.085, height=0.22, guard_posts=4, emitter_mat="emi_red",
    )


def build_mk_corner_bumper_4m(b: MicroBuilder) -> None:
    """Heavy chamfered armored corner bumper pier (0.95x0.95x4.0m, Z=0..4.0) w/ shock pads & diagonal scuff-plate ribs."""
    H = 4.0
    # Heavy 45-deg chamfered structural pier core
    b.chamfer_box((0.0, 0.0, H * 0.5), (0.86, 0.86, H - 0.16), cut=0.24, mat="mk_armor_hull", bucket="heavy")
    # Heavy bolted top & bottom steel anchor collars
    for cz in (0.10, H - 0.10):
        b.chamfer_box((0.0, 0.0, cz), (0.98, 0.98, 0.20), cut=0.26, mat="mk_gunmetal", bucket="heavy")
        for ang_deg in (45, 135, 225, 315):
            a = math.radians(ang_deg)
            b.hex_bolt((math.cos(a) * 0.44, math.sin(a) * 0.44, cz + (0.105 if cz > 1.0 else -0.105)),
                       rot=(0.0 if cz > 1.0 else math.pi, 0.0, 0.0), radius=0.022, mat="mk_chrome")

    # 3 stacked heavy rubberized shock-absorber bumper blocks on the outer -X/-Y chamfered corner!
    b.push_xform(Matrix.Rotation(math.radians(-45.0), 4, "Z"))
    for sz in (0.78, 1.98, 3.18):
        # Armored steel retaining frame + thick ribbed elastomer shock pad
        b.chamfer_box((0.0, -0.40, sz), (0.44, 0.18, 0.88), cut=0.04, mat="mk_gunmetal", bucket="plate", axis="Y")
        b.chamfer_box((0.0, -0.49, sz), (0.34, 0.14, 0.72), cut=0.04, mat="mk_upholstery", bucket="mech", axis="Y")
        # 4 diagonal steel scuff-plate protector ribs bolted across each shock block
        for dz in (-0.24, -0.08, 0.08, 0.24):
            b.box((0.0, -0.56, sz + dz), (0.32, 0.035, 0.055), "mk_steel_frame", bucket="fine", rot=(0.0, math.radians(14), 0.0))
        for bx in (-0.18, 0.18):
            b.bolt_row((bx, -0.495, sz - 0.36), (bx, -0.495, sz + 0.36), 3, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.015, mat="mk_chrome")
    # Recessed hazard-trim plate & amber corner clearance marker lights between bumper tiers
    for mz in (1.38, 2.58):
        b.atlas_quad((0.0, -0.415, mz), 0.36, 0.16, atlas="signage", region="hazard_trim", facing="-Y")
    b.box((0.0, -0.42, 3.74), (0.24, 0.04, 0.06), "mk_emissive_amber", bucket="raw")
    # Wave 6G Tier-3 reactive armor shock tiles, corner seam rivets & anchor splice plates
    for sz in (0.78, 1.98, 3.18):
        t3.add_ballistic_reactive_armor_tile(
            b, center=(0.0, -0.47, sz), width=0.38, height=0.72, thick=0.052,
            tile_mat="rubber", frame_mat="gunmetal", stripe_mat="hazard",
        )
    for sx in (-0.24, 0.24):
        t3.add_rivet_seam_strip(
            b, (sx, -0.39, 0.28), (sx, -0.39, 3.72), width=0.036, thick=0.008,
            pitch=0.18, up=(0.0, -1.0, 0.0), strip_mat="frame",
        )
    t3.add_recessed_hex_bolt_plate(
        b, center=(0.0, -0.415, 0.12), width=0.32, height=0.14, thick=0.014, cols=3, rows=2,
        rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome",
    )
    b.pop_xform()


# ===========================================================================
# CATEGORY 3: SCI-FI MECHANICAL, PIPING & POWER (21 - 30)
# ===========================================================================

def build_mk_pipe_bundle_4m(b: MicroBuilder) -> None:
    """Tri-pipe pressurized coolant/fuel manifold (4.0x0.74x1.08m, X=-2..+2) w/ flanges, U-bolts, gauges & red handwheel valve."""
    L = 4.0
    # 3 parallel pressurized pipes at different elevations & diameters
    pipes = [
        (0.0,  0.26, 0.145, "mk_armor_hull"),   # main heavy titanium pressure pipe
        (-0.04, -0.06, 0.105, "mk_accent_blue"), # medium pressurized coolant line
        (-0.08, -0.34, 0.072, "mk_accent_paint"),# lower hydraulic/fuel feed pipe
    ]
    for py, pz, r, mat in pipes:
        b.tube((-L * 0.5, py, pz), (L * 0.5, py, pz), r, mat, segs=22, bucket="smooth")
        # Bolted end flanges + mid-span splice flange
        for fx in (-L * 0.5 + 0.05, -0.65, 0.72, L * 0.5 - 0.05):
            b.flange_joint((fx, py, pz), (0.0, math.pi * 0.5, 0.0), r, mat="mk_gunmetal", bolt_count=8 if r > 0.10 else 6)

    # 3 heavy structural U-bolt wall-saddle support frames clamping all 3 pipes
    for sx in (-1.42, 0.0, 1.42):
        b.chamfer_box((sx, 0.24, -0.04), (0.16, 0.10, 1.06), cut=0.025, mat="mk_steel_dark", bucket="mech", axis="Y")
        b.bolt_row((sx, 0.295, -0.44), (sx, 0.295, 0.36), 4, rot=(-math.pi * 0.5, 0.0, 0.0), radius=0.016, mat="mk_chrome")
        for py, pz, r, _ in pipes:
            # Saddle bracket arm + heavy circular U-clamp strap + clamping ear bolts
            b.box((sx, (py + 0.24) * 0.5, pz), (0.10, 0.24 - py, r * 1.4), "mk_steel_frame", bucket="mech")
            b.ring((sx, py, pz), r + 0.028, r + 0.004, 0.075, "mk_gunmetal", segs=20, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
            b.box((sx, py - r - 0.02, pz), (0.075, 0.05, 0.08), "mk_gunmetal", bucket="fine")
            b.hex_bolt((sx, py - r - 0.05, pz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.014, mat="mk_chrome")

    # Central valve-body gate tee on top main pipe + crisp RED spoked shutoff handwheel!
    b.chamfer_box((0.0, -0.02, 0.26), (0.34, 0.34, 0.36), cut=0.05, mat="mk_gunmetal", bucket="mech")
    b.handwheel_valve((0.0, -0.20, 0.26), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.17, mat="mk_accent_red")
    # Secondary small shutoff valve on coolant line
    b.handwheel_valve((-0.95, -0.15, -0.06), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.11, mat="mk_accent_red")

    # Twin industrial pressure gauges + cross-over braided bypass hose!
    b.pressure_gauge((0.46, -0.18, 0.44), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.068, glow_mat="mk_emissive_cyan")
    b.pressure_gauge((-0.42, -0.16, 0.08), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.056, glow_mat="mk_emissive_amber")
    b.bezier_hose(
        (0.32, -0.04, 0.22), (0.48, -0.24, 0.14), (0.48, -0.24, -0.26), (0.32, -0.08, -0.34),
        radius=0.022, segs=18, ring_segs=10, mat="mk_upholstery", clamp_mat="mk_chrome", n_clamps=1,
    )
    # Wave 6G Tier-3 rotary shutoff valves, braided bypass loom, saddle anchor plates & telemetry box
    t3.add_rotary_handwheel_valve(
        b, center=(0.0, -0.18, 0.26), radius=0.15, spokes=5, stem_h=0.14,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red",
    )
    t3.add_rotary_handwheel_valve(
        b, center=(-0.95, -0.14, -0.06), radius=0.10, spokes=5, stem_h=0.10,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red",
    )
    t3.add_braided_hose_loom(
        b, p0=(-0.40, -0.04, 0.20), p1=(-0.56, -0.24, 0.10), p2=(-0.56, -0.24, -0.22), p3=(-0.40, -0.08, -0.32),
        radius=0.016, strands=2, segs=18, ring_segs=8, n_clamps=2,
    )
    for sx in (-1.42, 1.42):
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx, 0.285, -0.04), width=0.14, height=0.38, thick=0.014, cols=2, rows=3,
            rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome",
        )
    t3.add_cable_gland_junction_box(
        b, center=(0.95, -0.08, -0.06), width=0.20, height=0.16, depth=0.075, glands_bottom=2, glands_side=0,
    )


def build_mk_pipe_elbow_manifold(b: MicroBuilder) -> None:
    """Sculpted 90-deg multi-pipe industrial corner manifold (1.6x1.6x1.2m) w/ expansion bellows & bleed valve."""
    # Open-frame corner steel mounting saddle & diagonal brace (keeps all 3 curved elbows 100% visible!)
    b.chamfer_box((-0.26, -0.26, -0.54), (0.86, 0.86, 0.08), cut=0.16, mat="mk_steel_dark", bucket="mech")
    b.tube((-0.52, -0.52, -0.54), (-0.52, -0.52, 0.44), 0.045, "mk_gunmetal", segs=12, bucket="smooth")
    for pz in (-0.36, -0.06, 0.28):
        b.beam((-0.52, -0.52, pz), (0.20, 0.20, pz), 0.06, 0.06, "mk_steel_frame", bucket="mech")
    for sx, sy in ((-0.54, -0.14), (-0.14, -0.54)):
        b.hex_bolt((sx, sy, -0.495), radius=0.020, height=0.020, mat="mk_chrome")

    # 3 smooth 90-degree curved pipe elbows sweeping from +X entry to +Y exit!
    elbow_specs = [
        (0.72,  0.28, 0.145, "mk_armor_hull"),
        (0.56, -0.06, 0.105, "mk_accent_blue"),
        (0.42, -0.36, 0.072, "mk_accent_paint"),
    ]
    n_arc = 14
    for bend_r, pz, pr, mat in elbow_specs:
        # Center of arc at (+0.78, +0.78) so curve sweeps cleanly from (0.78 - bend_r, 0.78) to (0.78, 0.78 - bend_r)
        cx, cy = 0.72, 0.72
        arc_pts = []
        for i in range(n_arc + 1):
            a = math.pi + (math.pi * 0.5) * (i / n_arc)  # 180 deg -> 270 deg
            arc_pts.append(Vector((cx + math.cos(a) * bend_r, cy + math.sin(a) * bend_r, pz)))
        # Extend short straight stubs on both ends for clean flange mating
        p_start = arc_pts[0] + Vector((0.0, 0.14, 0.0))
        p_end = arc_pts[-1] + Vector((0.14, 0.0, 0.0))
        full_pts = [p_start] + arc_pts + [p_end]
        b.sweep_polyline(full_pts, radius=pr, ring_segs=20, mat=mat, bucket="smooth")

        # Bolted end flanges on both manifold ports
        b.flange_joint(tuple(p_start), (math.pi * 0.5, 0.0, 0.0), pr, mat="mk_gunmetal", bolt_count=8 if pr > 0.10 else 6)
        b.flange_joint(tuple(p_end), (0.0, math.pi * 0.5, 0.0), pr, mat="mk_gunmetal", bolt_count=8 if pr > 0.10 else 6)

        # Pleated metallic expansion bellows rings right around the midpoint of each 90-deg sweep!
        for bi in (5, 6, 7, 8, 9):
            pt = arc_pts[bi]
            tang = (arc_pts[min(n_arc, bi + 1)] - arc_pts[max(0, bi - 1)]).normalized()
            q = tang.to_track_quat("Z", "Y").to_euler()
            b.cylinder(tuple(pt), pr * 1.24, 0.028, "mk_chrome" if bi % 2 == 0 else "mk_gunmetal", segs=18, bucket="fine", rot=tuple(q))

    # Top vertical pressure-relief bleed valve + pressure gauge at the elbow crest
    mid_top = Vector((0.72 - 0.72 * 0.707, 0.72 - 0.72 * 0.707, 0.44))
    b.cylinder(tuple(mid_top), 0.065, 0.16, "mk_gunmetal", segs=14, bucket="mech")
    b.handwheel_valve((mid_top.x, mid_top.y, mid_top.z + 0.08), radius=0.11, mat="mk_accent_red")
    b.pressure_gauge((mid_top.x - 0.14, mid_top.y - 0.14, mid_top.z + 0.06), rot=(math.pi * 0.5, 0.0, -math.pi * 0.25), radius=0.062)
    # Wave 6G Tier-3 auxiliary flanged bypass elbow, top rotary bleed valve, braided tap hose & saddle anchor plate
    t3.add_flanged_pipe_elbow_manifold(
        b, center=(0.14, 0.14, -0.18), pipe_r=0.042, bend_r=0.14, angle_deg=90.0, bolt_count=6,
        pipe_mat="accent_blue", flange_mat="gunmetal",
    )
    t3.add_rotary_handwheel_valve(
        b, center=(mid_top.x, mid_top.y, mid_top.z + 0.06), radius=0.10, spokes=5, stem_h=0.12,
        wheel_mat="accent_red",
    )
    t3.add_braided_hose_loom(
        b, p0=(0.18, 0.18, 0.28), p1=(0.04, -0.02, 0.12), p2=(0.04, -0.02, -0.18), p3=(0.24, 0.24, -0.34),
        radius=0.015, strands=2, segs=16, ring_segs=8, n_clamps=2,
    )
    t3.add_recessed_hex_bolt_plate(
        b, center=(-0.26, -0.26, -0.50), width=0.42, height=0.42, thick=0.016, cols=2, rows=2,
        plate_mat="gunmetal", bolt_mat="chrome",
    )


def build_mk_hydraulic_actuator(b: MicroBuilder) -> None:
    """Detailed heavy hydraulic tilt/door cylinder (2.85x0.58x0.58m, X=-1.4..+1.4) w/ chrome piston, clevis yokes & braided hoses."""
    # Rear forged clevis anchor yoke at X=-1.36 pointing -X
    b.clevis_yoke((-1.10, 0.0, 0.0), rot=(0.0, -math.pi * 0.5, 0.0), width=0.34, depth=0.32, pin_r=0.056, mat="mk_steel_frame")
    # Heavy machined hydraulic cylinder barrel (X=-1.04..+0.26)
    b.cylinder((-0.39, 0.0, 0.0), 0.165, 1.30, "mk_armor_hull", segs=28, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    # Rear & front heavy bolted machined cylinder end-caps + 4 external tie-rods!
    for ex in (-1.02, 0.24):
        b.chamfer_box((ex, 0.0, 0.0), (0.14, 0.44, 0.44), cut=0.07, mat="mk_gunmetal", bucket="plate", axis="X")
        b.bolt_circle((ex + (0.075 if ex > 0 else -0.075), 0.0, 0.0), 0.175, 8,
                      rot=(0.0, math.pi * 0.5 * (1 if ex > 0 else -1), 0.0), bolt_r=0.018, mat="mk_chrome")
    # 4 external high-tensile tie-rods connecting front & rear end-caps with hex locknuts
    for sy in (-0.16, 0.16):
        for sz in (-0.16, 0.16):
            b.tube((-1.12, sy, sz), (0.34, sy, sz), 0.018, "mk_steel_frame", segs=10, bucket="smooth")
            b.hex_bolt((-1.12, sy, sz), rot=(0.0, -math.pi * 0.5, 0.0), radius=0.028, height=0.026, mat="mk_chrome", washer=False)
            b.hex_bolt((0.34, sy, sz), rot=(0.0, math.pi * 0.5, 0.0), radius=0.028, height=0.026, mat="mk_chrome", washer=False)
    # Center barrel reinforcement collar + yellow safety band + piston wiper gland
    b.ring((-0.39, 0.0, 0.0), 0.188, 0.162, 0.16, "mk_hazard_yellow", segs=24, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((0.36, 0.0, 0.0), 0.115, 0.14, "mk_gunmetal", segs=22, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((0.44, 0.0, 0.0), 0.095, 0.04, "mk_accent_red", segs=20, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # Glossy machined CHROME hydraulic piston rod extending from X=0.42 to X=1.18!
    b.cylinder((0.78, 0.0, 0.0), 0.072, 0.78, "mk_chrome", segs=26, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    # Front forged rod-eye clevis head with machined spherical bearing & cross-pin at X=+1.22
    b.chamfer_box((1.22, 0.0, 0.0), (0.28, 0.24, 0.28), cut=0.05, mat="mk_steel_frame", bucket="mech", axis="Y")
    b.cylinder((1.26, 0.0, 0.0), 0.125, 0.20, "mk_gunmetal", segs=20, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder((1.26, 0.0, 0.0), 0.056, 0.34, "mk_chrome", segs=18, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))

    # Hydraulic control manifold block mounted on top of barrel + 2 swept Bezier braided feed hoses!
    b.chamfer_box((-0.39, 0.0, 0.24), (0.34, 0.20, 0.14), cut=0.025, mat="mk_gunmetal", bucket="mech")
    b.pressure_gauge((-0.39, -0.11, 0.25), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.048, glow_mat="mk_emissive_amber")
    # Two curved high-pressure braided hydraulic hoses looping from manifold to front & rear ports
    b.bezier_hose(
        (-0.52, -0.05, 0.26), (-0.72, -0.26, 0.34), (-0.94, -0.24, 0.24), (-0.96, -0.08, 0.16),
        radius=0.022, segs=18, ring_segs=10, mat="mk_upholstery", clamp_mat="mk_chrome", n_clamps=1,
    )
    b.bezier_hose(
        (-0.26, -0.05, 0.26), (-0.06, -0.28, 0.36), (0.18, -0.26, 0.24), (0.22, -0.08, 0.16),
        radius=0.022, segs=18, ring_segs=10, mat="mk_upholstery", clamp_mat="mk_chrome", n_clamps=1,
    )
    # Wave 6G Tier-3 auxiliary locking damper piston, braided feed looms, bolted end-cap faces & manifold sensor box
    t3.add_telescoping_hydraulic_piston(
        b, p0=(-0.92, 0.18, 0.0), p1=(0.18, 0.18, 0.0), barrel_r=0.028, extend_frac=0.44, stages=2,
        barrel_mat="gunmetal", collar_mat="hazard", rod_mat="chrome",
    )
    t3.add_braided_hose_loom(
        b, p0=(-0.50, -0.06, 0.24), p1=(-0.70, -0.22, 0.30), p2=(-0.90, -0.22, 0.20), p3=(-0.94, -0.08, 0.14),
        radius=0.015, strands=2, segs=16, ring_segs=8, n_clamps=2,
    )
    for ex in (-1.02, 0.24):
        t3.add_recessed_hex_bolt_plate(
            b, center=(ex, -0.22, 0.0), width=0.12, height=0.28, thick=0.012, cols=2, rows=2,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome",
        )
    t3.add_cable_gland_junction_box(
        b, center=(-0.39, 0.10, 0.22), width=0.22, height=0.14, depth=0.065, glands_bottom=2, glands_side=0,
        rot=(0.0, 0.0, math.pi),
    )


def build_mk_switchgear_box(b: MicroBuilder) -> None:
    """Armored wall-mounted electrical distribution cabinet (1.38x0.54x1.98m, Z=0..1.98, front -Y) w/ breakers, stencil & cable whips."""
    W, D, H = 1.32, 0.48, 1.88
    # Main chamfered armored NEMA enclosure cabinet with rain-hood top lip
    b.chamfer_box((0.0, 0.0, H * 0.5 + 0.06), (W, D, H), cut=0.05, mat="mk_armor_hull", bucket="plate")
    b.chamfer_box((0.0, -0.04, H + 0.08), (W + 0.08, D + 0.10, 0.09), cut=0.03, mat="mk_gunmetal", bucket="plate", axis="X")
    # 4 corner heavy wall-mounting ear tabs with anchor bolts
    for sx in (-1.0, 1.0):
        for sz in (0.20, H - 0.10):
            b.box((sx * (W * 0.5 + 0.055), D * 0.42, sz), (0.12, 0.05, 0.18), "mk_steel_dark", bucket="mech")
            b.hex_bolt((sx * (W * 0.5 + 0.06), D * 0.39, sz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.018, mat="mk_chrome")

    # Twin recessed armored double doors with perimeter gasket shadow seam + 3 barrel hinges each
    for sx in (-1.0, 1.0):
        dx = sx * 0.31
        b.chamfer_box((dx, -D * 0.5 - 0.02, H * 0.5 + 0.06), (0.58, 0.055, H - 0.18), cut=0.03, mat="mk_steel_frame", bucket="plate", axis="Y")
        for hz in (0.42, 1.00, 1.58):
            b.cylinder((sx * (W * 0.5 - 0.02), -D * 0.5 - 0.03, hz), 0.020, 0.09, "mk_gunmetal", segs=10, bucket="fine")

    # Heavy rotary main disconnect throw-lever handle + 3 industrial breaker toggle switches on left door
    b.box((-0.18, -D * 0.5 - 0.06, 1.05), (0.14, 0.05, 0.34), "mk_steel_dark", bucket="mech")
    b.box((-0.18, -D * 0.5 - 0.11, 1.12), (0.042, 0.09, 0.22), "mk_accent_red", bucket="fine", rot=(math.radians(-22), 0.0, 0.0))
    for i, kz in enumerate((0.55, 0.68, 0.81)):
        b.box((-0.34, -D * 0.5 - 0.058, kz), (0.20, 0.03, 0.08), "mk_gunmetal", bucket="fine")
        b.box((-0.38, -D * 0.5 - 0.085, kz), (0.05, 0.05, 0.035), "mk_hazard_yellow" if i == 0 else "mk_steel_dark", bucket="fine")

    # Right door: recessed diagnostic voltmeter gauge, status LED cluster & crisp DANGER HIGH VOLTAGE stencil!
    b.pressure_gauge((0.32, -D * 0.5 - 0.06, 1.56), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.075, glow_mat="mk_emissive_cyan")
    for idx, (lx, em) in enumerate(((0.14, "mk_emissive_cyan"), (0.26, "mk_emissive_cyan"), (0.38, "mk_emissive_amber"), (0.50, "mk_emissive_red"))):
        b.cylinder((lx, -D * 0.5 - 0.06, 1.34), 0.022, 0.028, em, segs=12, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((lx, -D * 0.5 - 0.055, 1.34), 0.032, 0.022, 0.02, "mk_gunmetal", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    # Crisp DANGER HIGH VOLTAGE plate from scifi_signage_atlas.png!
    b.box((0.31, -D * 0.5 - 0.054, 0.96), (0.52, 0.018, 0.24), "mk_steel_dark", bucket="fine")
    b.atlas_quad((0.31, -D * 0.5 - 0.066, 0.96), 0.48, 0.20, atlas="signage", region="danger_high_voltage", facing="-Y")
    # Recessed lower louvered cooling vents on both side walls
    for sx in (-1.0, 1.0):
        b.louver_slats((sx * (W * 0.5 + 0.01), 0.0, 0.52), 0.30, 0.44, 0.05, 6, angle_deg=26.0, mat="mk_gunmetal",
                       rot=(0.0, 0.0, math.pi * 0.5 * sx))

    # 3 curved Bezier armored power cable whips exiting machined bottom cable glands!
    for cx, tx, mat_c in ((-0.38, -0.58, "mk_upholstery"), (0.0, 0.04, "mk_accent_paint"), (0.38, 0.58, "mk_upholstery")):
        b.cylinder((cx, -0.02, 0.04), 0.048, 0.09, "mk_chrome", segs=12, bucket="fine")
        b.bezier_hose(
            (cx, -0.02, 0.04), (cx, -0.06, -0.32), (tx, 0.16, -0.34), (tx, 0.26, 0.02),
            radius=0.028, segs=18, ring_segs=10, mat=mat_c, clamp_mat="mk_gunmetal", n_clamps=1,
        )
    # Wave 6G Tier-3 toggle breaker panel, knuckle door hinges, flush compression latches, side louvers & NEMA junction
    t3.add_industrial_toggle_breaker_panel(
        b, center=(-0.32, -D * 0.5 - 0.050, 1.48), width=0.36, height=0.26, depth=0.040, cols=5, rows=2,
        panel_mat="ceramic", guard_mat="accent_red", led_mat="emi_cyan",
    )
    for sx in (-1.0, 1.0):
        for hz in (0.50, 1.50):
            t3.add_hinge_knuckle_pin(
                b, center=(sx * (W * 0.5 - 0.02), -D * 0.5 - 0.032, hz), length=0.18, leaf_w=0.048,
                leaf_t=0.010, knuckle_r=0.014, knuckles=5,
            )
        t3.add_angled_louver_vent_grille(
            b, center=(sx * (W * 0.5 + 0.005), 0.0, 0.52), width=0.28, height=0.42, depth=0.045,
            blade_count=6, angle_deg=26.0, rot=(0.0, 0.0, math.pi * 0.5 * sx),
        )
    t3.add_compression_latch_handle(
        b, center=(0.06, -D * 0.5 - 0.052, 1.05), width=0.12, height=0.18, depth=0.032, paddle_mat="accent_red",
    )
    t3.add_cable_gland_junction_box(
        b, center=(0.31, -D * 0.5 - 0.050, 0.42), width=0.28, height=0.20, depth=0.065, glands_bottom=3, glands_side=0,
    )


def build_mk_radiator_fin_bank(b: MicroBuilder) -> None:
    """Dense layered thermal heat-rejection louver/radiator core (3.2x0.78x2.25m, Z=0..2.25) w/ glowing heat pipes & guard frame."""
    W, D, H = 3.2, 0.72, 2.20
    # Heavy armored base skid & top collector header manifold
    b.chamfer_box((0.0, 0.0, 0.12), (W, D, 0.24), cut=0.04, mat="mk_gunmetal", bucket="heavy", axis="X")
    b.chamfer_box((0.0, 0.0, H - 0.12), (W, D, 0.24), cut=0.04, mat="mk_gunmetal", bucket="heavy", axis="X")
    # Heavy protective side bumper frames with corner gussets & anchor bolts
    for sx in (-1.0, 1.0):
        ex = sx * (W * 0.5 - 0.11)
        b.chamfer_box((ex, 0.0, H * 0.5), (0.22, D + 0.04, H - 0.20), cut=0.04, mat="mk_armor_hull", bucket="plate")
        b.bolt_row((ex, -D * 0.5 - 0.025, 0.35), (ex, -D * 0.5 - 0.025, H - 0.35), 5,
                   rot=(math.pi * 0.5, 0.0, 0.0), radius=0.017, mat="mk_chrome")
        # End-cap pressure manifold domes on +X/-X
        b.cylinder((sx * (W * 0.5 + 0.08), 0.0, H - 0.12), 0.16, 0.16, "mk_steel_frame", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))

    # 28 dense parallel vertical thermal heat-rejection aluminum/titanium cooling fins!
    n_fins = 28
    span = W - 0.52
    for i in range(n_fins):
        fx = -span * 0.5 + span * (i / (n_fins - 1))
        b.box((fx, 0.0, H * 0.5), (0.022, D - 0.14, H - 0.48), "mk_armor_hull" if i % 2 == 0 else "mk_steel_frame", bucket="fine")

    # 5 horizontal glowing amber/orange thermal heat-exchange manifold tubes piercing right through the fin bank!
    for iz in range(5):
        tz = 0.44 + iz * 0.33
        for sy in (-0.16, 0.16):
            b.tube((-W * 0.5 + 0.12, sy, tz), (W * 0.5 - 0.12, sy, tz), 0.044,
                   "mk_emissive_amber" if (iz in (1, 2, 3)) else "mk_accent_paint", segs=14, bucket="smooth")
        # Glowing thermal return U-bends visible on the right end
        b.tube((W * 0.5 - 0.02, -0.16, tz), (W * 0.5 - 0.02, 0.16, tz), 0.042, "mk_gunmetal", segs=12, bucket="smooth")

    # Protective front & rear diagonal steel impact guard bars + vertical tie struts
    for sy in (-1.0, 1.0):
        gy = sy * (D * 0.5 + 0.04)
        for gx in (-0.85, 0.0, 0.85):
            b.tube((gx, gy, 0.18), (gx, gy, H - 0.18), 0.022, "mk_gunmetal", segs=10, bucket="smooth")
        b.beam((-W * 0.44, gy, 0.24), (W * 0.44, gy, H - 0.24), 0.042, 0.042, "mk_hazard_yellow", bucket="fine")
        b.beam((-W * 0.44, gy, H - 0.24), (W * 0.44, gy, 0.24), 0.042, 0.042, "mk_gunmetal", bucket="fine")
    # Wave 6G Tier-3 precision heatsink packs, header bleed valve, side bolted anchor plates & skid seam strips
    for sx in (-0.95, 0.95):
        t3.add_cooling_fin_heatsink_block(
            b, center=(sx, -D * 0.5 + 0.06, 1.10), width=0.58, depth=0.14, height=0.42, fin_count=14,
            fin_mat="gunmetal", pipe_mat="accent",
        )
    for sx in (-1.0, 1.0):
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx * (W * 0.5 - 0.11), -D * 0.5 - 0.015, 1.10), width=0.16, height=0.48, thick=0.014,
            cols=2, rows=3, rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome",
        )
    t3.add_rotary_handwheel_valve(
        b, center=(W * 0.5 + 0.06, -0.10, H - 0.12), radius=0.11, spokes=5, stem_h=0.10,
        rot=(0.0, math.pi * 0.5, 0.0), wheel_mat="accent_red",
    )
    t3.add_rivet_seam_strip(
        b, (-1.42, -D * 0.5 - 0.002, 0.12), (1.42, -D * 0.5 - 0.002, 0.12), width=0.044, thick=0.008,
        pitch=0.18, up=(0.0, -1.0, 0.0), strip_mat="frame",
    )


def build_mk_turbine_exhaust_unit(b: MicroBuilder) -> None:
    """Heavy recessed circular atmospheric exhaust shroud (2.25x0.92x2.25m, centered, front -Y) w/ 12-blade impeller & louvers."""
    # Heavy chamfered octagonal armored mounting bulkhead plate
    b.chamfer_box((0.0, 0.26, 0.0), (2.24, 0.22, 2.24), cut=0.38, mat="mk_armor_hull", bucket="heavy", axis="Y")
    # Heavy circular recessed intake/exhaust cowling shroud (28-seg lathe ring!)
    shroud_prof = [
        (0.98, -0.44), (1.06, -0.34), (1.08, 0.16), (0.94, 0.34),
        (0.84, 0.34), (0.86, -0.32), (0.90, -0.44),
    ]
    b.lathe(shroud_prof, center=(0.0, 0.0, 0.0), segs=28, mat="mk_gunmetal", bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    # 16-bolt perimeter flange collar around the cowling rim
    b.bolt_circle((0.0, -0.36, 0.0), 0.99, 16, rot=(math.pi * 0.5, 0.0, 0.0), bolt_r=0.022, bolt_h=0.024, mat="mk_chrome")
    # Deep dark plenum backplate + glowing amber internal thermal stator ring
    b.cylinder((0.0, 0.32, 0.0), 0.88, 0.08, "mk_steel_dark", segs=24, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    b.ring((0.0, 0.20, 0.0), 0.85, 0.78, 0.06, "mk_emissive_amber", segs=28, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))

    # Sculpted central aerodynamic turbine nose cone (lathe!) + 12 pitched impeller blades
    cone_prof = [(0.01, -0.34), (0.10, -0.26), (0.20, -0.10), (0.25, 0.12), (0.24, 0.28)]
    b.lathe(cone_prof, center=(0.0, 0.0, 0.0), segs=24, mat="mk_steel_frame", bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder((0.0, -0.33, 0.0), 0.045, 0.04, "mk_chrome", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    for i in range(12):
        ang = 2.0 * math.pi * i / 12
        b.push_xform(Matrix.Rotation(ang, 4, "Y"))
        b.box((0.52, 0.04, 0.0), (0.58, 0.032, 0.19), "mk_armor_hull", bucket="mech", rot=(math.radians(34), 0.0, 0.0))
        b.pop_xform()

    # 4 radial stator support struts + protective front horizontal armored exhaust louver guard bars
    for ang_deg in (45, 135, 225, 315):
        a = math.radians(ang_deg)
        b.beam((math.cos(a) * 0.22, -0.22, math.sin(a) * 0.22), (math.cos(a) * 0.88, -0.22, math.sin(a) * 0.88),
               0.055, 0.09, "mk_gunmetal", bucket="mech")
    for lz in (-0.54, -0.18, 0.18, 0.54):
        hw = math.sqrt(max(0.04, 0.88 * 0.88 - lz * lz)) * 1.92
        b.box((0.0, -0.38, lz), (hw, 0.08, 0.032), "mk_steel_frame", bucket="mech", rot=(math.radians(18), 0.0, 0.0))
    # 4 corner mounting anchor bosses
    for sx in (-0.88, 0.88):
        for sz in (-0.88, 0.88):
            b.hex_bolt((sx, 0.14, sz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.032, height=0.035, mat="mk_chrome")
            t3.add_recessed_hex_bolt_plate(
                b, center=(sx * 0.94, 0.14, sz * 0.94), width=0.28, height=0.28, thick=0.016, cols=2, rows=2,
                rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome",
            )
    # Wave 6G Tier-3 bulkhead rivet seams, stator junction box & secondary cooling louver ports
    for sz in (-0.98, 0.98):
        t3.add_rivet_seam_strip(
            b, (-0.72, 0.145, sz), (0.72, 0.145, sz), width=0.044, thick=0.008,
            pitch=0.16, up=(0.0, -1.0, 0.0), strip_mat="frame",
        )
    t3.add_cable_gland_junction_box(
        b, center=(0.86, 0.14, 0.0), width=0.22, height=0.24, depth=0.075, glands_bottom=2, glands_side=0,
    )
    t3.add_angled_louver_vent_grille(
        b, center=(-0.86, 0.14, 0.0), width=0.24, height=0.38, depth=0.055, blade_count=6, angle_deg=26.0,
    )


def build_mk_cryo_sphere_cluster(b: MicroBuilder) -> None:
    """Twin pressurized spherical cryo/fuel vessels (3.2x1.65x2.45m, Z=0..2.45) in bolted tubular cage w/ valve tree & gauges."""
    W, D, H = 3.16, 1.56, 2.28
    # Heavy welded structural steel skid base with forklift pockets & anchor lugs
    b.chamfer_box((0.0, 0.0, 0.09), (W, D, 0.18), cut=0.06, mat="mk_gunmetal", bucket="heavy")
    for sx in (-1.0, 1.0):
        b.box((sx * 0.78, 0.0, 0.09), (0.36, D + 0.04, 0.10), "mk_steel_dark", bucket="mech")
    # Bolted tubular protective roll-cage frame around both spheres!
    hx, hy = W * 0.5 - 0.08, D * 0.5 - 0.08
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.tube((sx * hx, sy * hy, 0.16), (sx * hx, sy * hy, H), 0.046, "mk_steel_frame", segs=14, bucket="smooth")
            b.chamfer_box((sx * hx, sy * hy, H), (0.14, 0.14, 0.14), cut=0.025, mat="mk_gunmetal", bucket="mech")
    # Top & mid perimeter rails + central dividing frame + diagonal bracing
    for rz in (1.15, H):
        for sy in (-1.0, 1.0):
            b.tube((-hx, sy * hy, rz), (hx, sy * hy, rz), 0.038, "mk_steel_frame", segs=12, bucket="smooth")
        for sx in (-hx, 0.0, hx):
            b.tube((sx, -hy, rz), (sx, hy, rz), 0.038, "mk_steel_frame", segs=12, bucket="smooth")
    for sy in (-1.0, 1.0):
        b.tube((0.0, sy * hy, 0.16), (0.0, sy * hy, H), 0.042, "mk_steel_frame", segs=12, bucket="smooth")
        b.tube((-hx, sy * hy, 0.18), (0.0, sy * hy, H - 0.04), 0.026, "mk_hazard_yellow", segs=10, bucket="smooth")
        b.tube((+hx, sy * hy, 0.18), (0.0, sy * hy, H - 0.04), 0.026, "mk_hazard_yellow", segs=10, bucket="smooth")

    # Twin pressurized cryo spheres (radius 0.66m) with equatorial weld flanges, polar boss caps & cradles!
    for sx in (-0.76, 0.76):
        cz = 1.08
        b.sphere((sx, 0.0, cz), 0.65, "mk_armor_hull", u_segs=28, v_segs=18, bucket="smooth")
        # Equatorial bolted pressure-seam flange ring + accent stripe band
        b.ring((sx, 0.0, cz), 0.685, 0.635, 0.068, "mk_gunmetal", segs=28, bucket="mech")
        b.ring((sx, 0.0, cz + 0.18), 0.642, 0.60, 0.055, "mk_accent_blue", segs=28, bucket="smooth")
        # 4 diagonal support cradle legs from skid to sphere equator
        for ang_deg in (45, 135, 225, 315):
            a = math.radians(ang_deg)
            b.tube((sx + math.cos(a) * 0.56, math.sin(a) * 0.56, 0.16),
                   (sx + math.cos(a) * 0.52, math.sin(a) * 0.52, cz - 0.34), 0.048, "mk_gunmetal", segs=12, bucket="smooth")
        # Top polar valve boss dome + flange bolts
        b.cylinder((sx, 0.0, cz + 0.66), 0.18, 0.14, "mk_gunmetal", segs=18, bucket="mech")
        b.bolt_circle((sx, 0.0, cz + 0.73), 0.14, 8, bolt_r=0.015, mat="mk_chrome")
        # Vertical riser pipe up to top crossover manifold
        b.tube((sx, 0.0, cz + 0.70), (sx, 0.0, 2.08), 0.068, "mk_accent_blue", segs=16, bucket="smooth")
        b.flange_joint((sx, 0.0, 1.92), (0.0, 0.0, 0.0), 0.068, mat="mk_gunmetal", bolt_count=6)
        b.handwheel_valve((sx, -0.09, 2.08), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.13, mat="mk_accent_red")

    # Top crossover manifold pipe connecting both cryo spheres + central pressure gauge & relief stack
    b.tube((-0.82, 0.0, 2.08), (0.82, 0.0, 2.08), 0.065, "mk_armor_hull", segs=16, bucket="smooth")
    b.pressure_gauge((0.0, -0.10, 2.16), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.072, glow_mat="mk_emissive_cyan")
    b.cylinder((0.0, 0.0, 2.24), 0.055, 0.30, "mk_chrome", segs=14, bucket="smooth")
    # Front cryogenic signage plaque on center post
    b.atlas_quad((0.0, -hy - 0.045, 0.78), 0.62, 0.24, atlas="signage", region="danger_high_voltage", facing="-Y")
    # Wave 6G Tier-3 polar anchor collars, rotary cryo valves, breaker panel, braided whip & skid D-rings
    for sx in (-0.76, 0.76):
        t3.add_machined_anchor_flange(
            b, center=(sx, 0.0, 1.72), outer_r=0.20, inner_r=0.10, height=0.065, bolt_count=8, gusset_count=4,
            mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            b, center=(sx, -0.09, 2.08), radius=0.12, spokes=5, stem_h=0.12,
            rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red",
        )
    for sx in (-1.28, 1.28):
        t3.add_tie_down_d_ring_recess(
            b, center=(sx, -hy + 0.08, 0.18), size=0.18, depth=0.032, ring_r=0.048,
        )
    t3.add_industrial_toggle_breaker_panel(
        b, center=(0.0, -hy - 0.025, 1.48), width=0.36, height=0.24, depth=0.042, cols=4, rows=2,
        panel_mat="ceramic", guard_mat="accent_red", led_mat="emi_cyan",
    )
    t3.add_braided_hose_loom(
        b, p0=(-0.52, -0.18, 1.82), p1=(-0.24, -0.44, 1.62), p2=(0.24, -0.44, 1.62), p3=(0.52, -0.18, 1.82),
        radius=0.018, strands=2, segs=18, ring_segs=8, n_clamps=2,
    )


def build_mk_gantry_trolley_hoist(b: MicroBuilder) -> None:
    """Detailed overhead bridge-crane wheeled trolley carriage (2.2x1.45x1.95m, rail Z=0, hangs to -1.95m) w/ winch & hook."""
    # Main twin steel bogie chassis side plates & cross beams (Z=-0.38..-0.02)
    for sy in (-0.54, 0.54):
        b.chamfer_box((0.0, sy, -0.22), (2.10, 0.12, 0.34), cut=0.05, mat="mk_hazard_yellow", bucket="plate", axis="Y")
        b.bolt_row((-0.85, sy + (0.065 if sy > 0 else -0.065), -0.22), (0.85, sy + (0.065 if sy > 0 else -0.065), -0.22),
                   6, rot=(math.pi * 0.5 * (-1 if sy > 0 else 1), 0.0, 0.0), radius=0.018, mat="mk_chrome")
        # Rubber end-stop shock bumpers at +/-X ends
        for sx in (-1.0, 1.0):
            b.cylinder((sx * 1.10, sy, -0.22), 0.065, 0.12, "mk_upholstery", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    # 4 double-flanged heavy steel crane bogie wheels with axle journals!
    for sx in (-0.74, 0.74):
        b.cylinder((sx, 0.0, -0.14), 0.048, 1.24, "mk_chrome", segs=14, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        for sy in (-0.42, 0.42):
            b.cylinder((sx, sy, -0.14), 0.15, 0.09, "mk_steel_dark", segs=22, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
            for fy in (-0.05, 0.05):
                b.cylinder((sx, sy + fy, -0.14), 0.185, 0.022, "mk_gunmetal", segs=22, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))

    # Central heavy winch gearbox frame + grooved hoist cable drum + finned electric drive motor!
    b.chamfer_box((0.0, 0.0, -0.44), (1.36, 0.96, 0.32), cut=0.05, mat="mk_gunmetal", bucket="plate")
    # Grooved winch drum with wrapped steel cable ribs
    b.cylinder((-0.14, 0.0, -0.68), 0.24, 0.62, "mk_steel_dark", segs=24, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    for i in range(11):
        wx = -0.40 + i * 0.052
        b.ring((wx, 0.0, -0.68), 0.258, 0.232, 0.022, "mk_steel_frame", segs=22, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    # Finned electric drive motor & planetary gearbox on +X end of winch
    b.cylinder((0.52, 0.0, -0.68), 0.22, 0.44, "mk_accent_blue", segs=22, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    for i in range(10):
        a = 2.0 * math.pi * i / 10
        b.box((0.52, math.cos(a) * 0.23, -0.68 + math.sin(a) * 0.23), (0.38, 0.024, 0.024), "mk_gunmetal", bucket="fine", rot=(a, 0.0, 0.0))
    # Amber warning strobe beacon on underside of carriage
    b.cylinder((-0.82, -0.54, -0.44), 0.06, 0.12, "mk_emissive_amber", segs=14, bucket="raw")

    # Twin descending braided hoist cables -> heavy pulley sheave block -> forged articulated lifting hook!
    for cx in (-0.28, 0.02):
        for cy in (-0.12, 0.12):
            b.tube((cx, cy, -0.72), (-0.13 + (cx + 0.13) * 0.45, cy * 0.55, -1.42), 0.015, "mk_steel_frame", segs=10, bucket="smooth")
    # Pulley sheave block (yellow armored cheeks with hazard trim + internal grooved pulleys)
    b.chamfer_box((-0.13, 0.0, -1.44), (0.38, 0.28, 0.36), cut=0.06, mat="mk_hazard_yellow", bucket="plate", axis="Y")
    b.cylinder((-0.13, 0.0, -1.44), 0.13, 0.18, "mk_gunmetal", segs=20, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder((-0.13, 0.0, -1.44), 0.042, 0.34, "mk_chrome", segs=14, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    b.atlas_quad((-0.13, -0.145, -1.44), 0.30, 0.10, atlas="signage", region="hazard_trim", facing="-Y")
    # Swivel shank + sculpted curved forged C-hook with spring safety latch!
    b.cylinder((-0.13, 0.0, -1.66), 0.044, 0.12, "mk_chrome", segs=14, bucket="smooth")
    hook_pts = [
        Vector((-0.13, 0.0, -1.70)), Vector((-0.13, 0.0, -1.80)), Vector((-0.24, 0.0, -1.90)),
        Vector((-0.18, 0.0, -2.02)), Vector((-0.02, 0.0, -2.02)), Vector((0.06, 0.0, -1.92)),
        Vector((0.02, 0.0, -1.82)),
    ]
    b.sweep_polyline(hook_pts, radius=0.036, ring_segs=14, mat="mk_gunmetal", bucket="smooth")
    b.beam((-0.11, 0.0, -1.74), (0.01, 0.0, -1.84), 0.018, 0.028, "mk_accent_red", bucket="fine")
    # Wave 6G Tier-3 drive motor heatsink, hoist control junction box, Fresnel strobe & bogie cheek plates
    t3.add_cooling_fin_heatsink_block(
        b, center=(0.52, -0.22, -0.68), width=0.38, depth=0.10, height=0.22, fin_count=12,
        fin_mat="gunmetal", pipe_mat="accent",
    )
    t3.add_cable_gland_junction_box(
        b, center=(-0.48, -0.46, -0.44), width=0.28, height=0.20, depth=0.085, glands_bottom=3, glands_side=1,
    )
    t3.add_fresnel_strobe_beacon(
        b, center=(-0.82, -0.54, -0.38), radius=0.068, height=0.16, guard_posts=4,
        rot=(math.pi, 0.0, 0.0), emitter_mat="emi_amber",
    )
    for sy in (-0.54, 0.54):
        t3.add_recessed_hex_bolt_plate(
            b, center=(0.0, sy + (0.062 if sy > 0 else -0.062), -0.22), width=0.58, height=0.24, thick=0.014,
            cols=3, rows=2, rot=(math.pi * 0.5 * (-1 if sy > 0 else 1), 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_rivet_seam_strip(
            b, (-0.96, sy + (0.060 if sy > 0 else -0.060), -0.10), (0.96, sy + (0.060 if sy > 0 else -0.060), -0.10),
            width=0.036, thick=0.008, pitch=0.18, up=(0.0, 1.0 if sy > 0 else -1.0, 0.0), strip_mat="frame",
        )


def build_mk_maglock_deck_pit(b: MicroBuilder) -> None:
    """Recessed octagonal starship landing-gear mag-lock anchor pit (2.65x2.65x0.58m, deck flush Z=0, recessed down)."""
    # Outer heavy bevelled octagonal deck collar ring (flush with Z=0 flight deck!)
    b.ring((0.0, 0.0, -0.05), 1.32, 0.98, 0.10, "mk_armor_hull", segs=8, bucket="heavy", rot=(0.0, 0.0, math.pi / 8.0))
    b.ring((0.0, 0.0, -0.26), 1.06, 0.94, 0.44, "mk_gunmetal", segs=8, bucket="plate", rot=(0.0, 0.0, math.pi / 8.0))
    # Recessed pit floor plate at Z=-0.48
    b.cylinder((0.0, 0.0, -0.50), 1.02, 0.08, "mk_steel_dark", segs=8, bucket="mech", rot=(0.0, 0.0, math.pi / 8.0))
    # 16 countersunk perimeter anchor bolts on the octagonal deck rim
    b.bolt_circle((0.0, 0.0, 0.002), 1.18, 16, bolt_r=0.024, bolt_h=0.018, mat="mk_chrome")

    # Central heavy electromagnetic mag-lock core coil + concentric copper/amber induction rings
    b.cylinder((0.0, 0.0, -0.34), 0.46, 0.26, "mk_gunmetal", segs=24, bucket="mech")
    b.cylinder((0.0, 0.0, -0.20), 0.34, 0.06, "mk_steel_frame", segs=24, bucket="mech")
    b.ring((0.0, 0.0, -0.18), 0.42, 0.36, 0.04, "mk_emissive_cyan", segs=28, bucket="raw")
    b.ring((0.0, 0.0, -0.04), 0.96, 0.91, 0.025, "mk_emissive_amber", segs=28, bucket="raw")

    # 4 articulated hydraulic landing-gear locking clamp jaws around the pit perimeter!
    for i in range(4):
        ang = i * math.pi * 0.5 + math.pi * 0.25
        b.push_xform(Matrix.Rotation(ang, 4, "Z"))
        # Sloped armored clamp jaw extending inward toward the mag-lock core
        b.chamfer_box((0.76, 0.0, -0.14), (0.36, 0.28, 0.18), cut=0.04, mat="mk_hazard_yellow", bucket="mech", rot=(0.0, math.radians(-18), 0.0))
        b.box((0.56, 0.0, -0.10), (0.14, 0.24, 0.14), "mk_gunmetal", bucket="mech")
        # Twin hydraulic micro-rams driving each locking jaw
        for sy in (-0.11, 0.11):
            b.tube((0.94, sy, -0.28), (0.68, sy, -0.18), 0.026, "mk_chrome", segs=10, bucket="smooth")
        # Recessed exhaust blast louver grating wedge between clamp jaws (rotated 45 deg)
        b.pop_xform()

    for i in range(4):
        ang = i * math.pi * 0.5
        b.push_xform(Matrix.Rotation(ang, 4, "Z"))
        for ri in range(4):
            rx = 0.56 + ri * 0.095
            b.box((rx, 0.0, -0.24), (0.045, 0.46, 0.10), "mk_grate", bucket="fine", rot=(0.0, math.radians(22), 0.0))
        # Crisp MAG-LOCK DECK warning plate on front rim
        if i == 3:
            b.atlas_quad((1.14, 0.0, 0.008), 0.62, 0.22, atlas="signage", region="mag_lock_deck", facing="+Z", yaw_z=math.pi * 0.5)
        b.pop_xform()
    # Wave 6G Tier-3 hydraulic jaw actuators, recessed blast trench grates & perimeter deck tie-down D-rings
    for i in range(4):
        a = i * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(a), math.sin(a)
        t3.add_telescoping_hydraulic_piston(
            b, p0=(ca * 0.92, sa * 0.92, -0.32), p1=(ca * 0.62, sa * 0.62, -0.16),
            barrel_r=0.032, extend_frac=0.45, stages=2, barrel_mat="gunmetal", collar_mat="hazard", rod_mat="chrome",
        )
        t3.add_tie_down_d_ring_recess(
            b, center=(ca * 1.08, sa * 1.08, -0.004), size=0.18, depth=0.032, ring_r=0.048,
        )
    for i in range(4):
        a = i * math.pi * 0.5
        t3.add_grated_trench_frame(
            b, center=(math.cos(a) * 0.72, math.sin(a) * 0.72, -0.22), length=0.46, width=0.28, depth=0.048,
            bar_pitch=0.062, rot=(0.0, 0.0, a + math.pi * 0.5),
        )


def build_mk_conduit_riser_4m(b: MicroBuilder) -> None:
    """Vertical armored power/data conduit spine (0.98x0.50x4.0m, Z=0..4.0, front -Y) w/ 4 pipes & sagging Bezier cable loops."""
    H = 4.0
    # Open-front structural steel ladder-tray channel spine
    b.box((0.0, 0.14, H * 0.5), (0.86, 0.07, H - 0.04), "mk_steel_dark", bucket="plate")
    for sx in (-0.43, 0.43):
        b.c_channel((sx, 0.0, 0.0), (sx, 0.0, H), depth=0.34, flange_w=0.10, thick=0.028,
                    mat="mk_gunmetal", bucket="mech", roll_deg=(0.0 if sx < 0 else 180.0))
    # Horizontal ladder-tray rungs & bolted pipe clamp bars every 0.72m
    for iz in range(6):
        rz = 0.24 + iz * 0.70
        b.box((0.0, 0.04, rz), (0.84, 0.08, 0.055), "mk_steel_frame", bucket="mech")
        b.box((0.0, -0.14, rz), (0.88, 0.04, 0.055), "mk_gunmetal", bucket="fine")
        for sx in (-0.38, 0.38):
            b.hex_bolt((sx, -0.165, rz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.015, mat="mk_chrome")

    # 4 vertical color-coded pressurized power/coolant conduits with flanged joints!
    pipe_specs = [
        (-0.28, 0.058, "mk_armor_hull"),
        (-0.09, 0.048, "mk_accent_paint"),
        (+0.10, 0.044, "mk_accent_blue"),
        (+0.27, 0.036, "mk_accent_red"),
    ]
    for px, pr, pmat in pipe_specs:
        b.tube((px, -0.04, 0.0), (px, -0.04, H), pr, pmat, segs=16, bucket="smooth")
        for fz in (0.60, 2.00, 3.40):
            b.flange_joint((px, -0.04, fz), (0.0, 0.0, 0.0), pr, mat="mk_gunmetal", bolt_count=6)

    # Mid-height armored telemetry junction box with status LEDs & voltage stencil
    b.chamfer_box((0.0, -0.16, 2.02), (0.52, 0.16, 0.44), cut=0.035, mat="mk_armor_hull", bucket="mech", axis="Y")
    for lx, em in ((-0.14, "mk_emissive_cyan"), (-0.04, "mk_emissive_cyan"), (0.06, "mk_emissive_amber")):
        b.cylinder((lx, -0.245, 2.14), 0.016, 0.02, em, segs=10, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    b.atlas_quad((0.0, -0.246, 1.94), 0.42, 0.16, atlas="signage", region="danger_high_voltage", facing="-Y")

    # 2 heavy sagging Bezier braided data/power cable loops draping naturally down the front flank!
    b.bezier_hose(
        (-0.22, -0.18, 2.24), (-0.42, -0.34, 2.68), (-0.44, -0.34, 3.30), (-0.28, -0.14, 3.62),
        radius=0.024, segs=20, ring_segs=10, mat="mk_upholstery", clamp_mat="mk_hazard_yellow", n_clamps=2,
    )
    b.bezier_hose(
        (0.20, -0.18, 1.80), (0.44, -0.36, 1.40), (0.42, -0.34, 0.78), (0.24, -0.14, 0.46),
        radius=0.024, segs=20, ring_segs=10, mat="mk_upholstery", clamp_mat="mk_hazard_yellow", n_clamps=2,
    )
    # Wave 6G Tier-3 NEMA telemetry junction box, service cutoff breakers, braided cable looms & C-channel rivet seams
    t3.add_cable_gland_junction_box(
        b, center=(0.0, -0.18, 2.02), width=0.42, height=0.34, depth=0.090, glands_bottom=4, glands_side=1,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, center=(0.0, -0.14, 1.18), width=0.38, height=0.24, depth=0.044, cols=4, rows=2,
        panel_mat="ceramic", guard_mat="accent_red", led_mat="emi_cyan",
    )
    t3.add_braided_hose_loom(
        b, p0=(-0.18, -0.14, 2.24), p1=(-0.34, -0.28, 2.68), p2=(-0.34, -0.28, 3.24), p3=(-0.22, -0.12, 3.56),
        radius=0.016, strands=2, segs=18, ring_segs=8, n_clamps=2,
    )
    for sx in (-0.43, 0.43):
        t3.add_rivet_seam_strip(
            b, (sx, -0.16, 0.24), (sx, -0.16, H - 0.24), width=0.038, thick=0.008,
            pitch=0.20, up=(0.0, -1.0, 0.0), strip_mat="frame",
        )


# ===========================================================================
# CATEGORY 4: LIGHTING, SENSORS & COMMUNICATIONS (31 - 40)
# ===========================================================================

def build_mk_floodlight_bank(b: MicroBuilder) -> None:
    """Heavy pivoted quad-LED industrial/flight-deck floodlight array (1.68x0.68x1.18m, base Z=0) w/ cages, heat-sinks & cable."""
    # Bolted octagonal swivel pedestal base + vertical stanchion turret
    b.chamfer_box((0.0, 0.0, 0.045), (0.64, 0.56, 0.09), cut=0.08, mat="mk_gunmetal", bucket="heavy")
    for sx in (-0.24, 0.24):
        for sy in (-0.20, 0.20):
            b.hex_bolt((sx, sy, 0.095), radius=0.020, height=0.022, mat="mk_chrome")
    b.cylinder((0.0, 0.0, 0.24), 0.14, 0.30, "mk_steel_frame", segs=18, bucket="mech")
    # Heavy pivoted U-yoke crossbar supporting the 4 floodlight housings
    b.chamfer_box((0.0, 0.0, 0.44), (1.56, 0.14, 0.12), cut=0.025, mat="mk_gunmetal", bucket="mech")
    for sx in (-0.74, 0.74):
        b.box((sx, 0.0, 0.68), (0.10, 0.12, 0.56), "mk_gunmetal", bucket="mech")
        b.cylinder((sx, 0.0, 0.82), 0.042, 0.18, "mk_chrome", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))

    # Pivoted quad-LED floodlight bar tilted 16 deg downward toward -Y!
    b.push_xform(Matrix.Translation(Vector((0.0, 0.0, 0.82))) @ Matrix.Rotation(math.radians(-16.0), 4, "X"))
    b.box((0.0, 0.08, 0.0), (1.46, 0.09, 0.44), "mk_steel_dark", bucket="mech")
    # 4 individual armored reflector lamp pods (2x2 or 4-across; 4-across high-output stadium/apron array!)
    pod_xs = (-0.54, -0.18, 0.18, 0.54)
    for px in pod_xs:
        # Chamfered aluminum lamp housing + recessed reflector shroud
        b.chamfer_box((px, -0.04, 0.0), (0.31, 0.22, 0.42), cut=0.03, mat="mk_armor_hull", bucket="mech", axis="Y")
        b.chamfer_box((px, -0.140, 0.0), (0.27, 0.032, 0.38), cut=0.02, mat="mk_steel_dark", bucket="fine", axis="Y")
        # High-output warm-white LED emitter plate + opaque chrome reflector bezel collar (ZERO translucent glass!)
        b.box((px, -0.160, 0.0), (0.23, 0.018, 0.33), "mk_emissive_warm", bucket="raw")
        b.chamfer_box((px, -0.172, 0.0), (0.25, 0.012, 0.022), cut=0.004, mat="mk_chrome", bucket="fine")
        b.chamfer_box((px, -0.172, 0.165), (0.25, 0.014, 0.018), cut=0.004, mat="mk_chrome", bucket="fine")
        b.chamfer_box((px, -0.172, -0.165), (0.25, 0.014, 0.018), cut=0.004, mat="mk_chrome", bucket="fine")
        # Sculpted protective steel wire lens cage around each floodlight face!
        for gz in (-0.14, -0.05, 0.05, 0.14):
            b.tube((px - 0.14, -0.195, gz), (px + 0.14, -0.195, gz), 0.007, "mk_gunmetal", segs=8, bucket="smooth")
        for gx in (-0.11, 0.0, 0.11):
            b.tube((px + gx, -0.195, -0.17), (px + gx, -0.195, 0.17), 0.007, "mk_gunmetal", segs=8, bucket="smooth")
            for gz in (-0.17, 0.17):
                b.tube((px + gx, -0.15, gz), (px + gx, -0.195, gz), 0.007, "mk_gunmetal", segs=8, bucket="smooth")
        # Dense rear extruded aluminum heat-sink cooling fins (7 fins per pod!)
        for fi in range(7):
            fx = px - 0.12 + fi * 0.04
            b.box((fx, 0.14, 0.0), (0.012, 0.12, 0.36), "mk_gunmetal", bucket="fine")
    # Wave 6G Tier-3 rear cooling-fin heatsink blocks on the floodlight array
    for hx in (-0.36, 0.36):
        t3.add_cooling_fin_heatsink_block(
            b, center=(hx, 0.13, 0.0), width=0.56, depth=0.10, height=0.34, fin_count=12,
            rot=(0.0, 0.0, math.pi), fin_mat="gunmetal", pipe_mat="accent",
        )
    # Glare visor hood spanning top of all 4 floodlights
    b.box((0.0, -0.16, 0.24), (1.50, 0.24, 0.028), "mk_gunmetal", bucket="mech", rot=(math.radians(14), 0.0, 0.0))
    b.pop_xform()

    # Coiled armored Bezier power cable + Tier-3 anchor flange, ballast junction box & braided loom (Z=0.0!)
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.0, 0.0), outer_r=0.22, inner_r=0.12, height=0.072, bolt_count=8, gusset_count=4,
        mat="gunmetal", bolt_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        b, center=(-0.38, 0.06, 0.44), width=0.22, height=0.18, depth=0.080, glands_bottom=2, glands_side=1,
        rot=(0.0, 0.0, math.pi),
    )
    t3.add_braided_hose_loom(
        b, p0=(0.24, 0.14, 0.66), p1=(0.44, 0.26, 0.48), p2=(0.40, 0.26, 0.18), p3=(0.14, 0.10, 0.12),
        radius=0.016, strands=2, segs=18, ring_segs=8, n_clamps=2,
    )


def build_mk_light_cove_4m(b: MicroBuilder) -> None:
    """Chamfered indirect architectural recessed ceiling/wall light cove cassette (4.0x0.54x0.36m, X=-2..+2)."""
    L = 4.0
    # Outer chamfered extruded aluminum architectural cove housing (trough open toward -Z/-Y)
    b.chamfer_box((0.0, 0.0, 0.11), (L, 0.52, 0.12), cut=0.025, mat="mk_armor_hull", bucket="plate", axis="X")
    for sy in (-0.23, 0.23):
        b.chamfer_box((0.0, sy, -0.02), (L, 0.065, 0.22), cut=0.018, mat="mk_gunmetal", bucket="mech", axis="X")
    # Recessed continuous warm-white glowing LED diffuser lens bar + twin cyan accent filaments
    b.box((0.0, 0.0, 0.02), (L - 0.12, 0.34, 0.04), "mk_emissive_warm", bucket="raw")
    for sy in (-0.21, 0.21):
        b.box((0.0, sy, -0.135), (L - 0.16, 0.018, 0.018), "mk_emissive_cyan", bucket="raw")
    # 12 transverse anti-glare parabolic louver baffles spaced cleanly across the 4m cove!
    for i in range(12):
        bx = -1.78 + i * (3.56 / 11.0)
        b.chamfer_box((bx, 0.0, -0.045), (0.026, 0.38, 0.12), cut=0.012, mat="mk_armor_hull", bucket="fine", axis="X")
    # Heavy bolted end-caps + 4 top mounting suspension clips with bolts
    for ex in (-L * 0.5 + 0.03, L * 0.5 - 0.03):
        b.chamfer_box((ex, 0.0, 0.0), (0.06, 0.56, 0.30), cut=0.03, mat="mk_gunmetal", bucket="mech", axis="X")
        b.hex_bolt((ex + (0.035 if ex > 0 else -0.035), 0.0, 0.0), rot=(0.0, math.pi * 0.5 * (1 if ex > 0 else -1), 0.0), radius=0.018, mat="mk_chrome")
    for mx in (-1.50, -0.50, 0.50, 1.50):
        b.box((mx, 0.0, 0.19), (0.14, 0.62, 0.045), "mk_steel_frame", bucket="fine")
        for sy in (-0.26, 0.26):
            b.hex_bolt((mx, sy, 0.215), radius=0.015, mat="mk_chrome")
    # Short clipped Bezier power whip on +X end
    b.bezier_hose(
        (L * 0.5, 0.0, 0.06), (L * 0.5 + 0.22, 0.08, 0.10), (L * 0.5 + 0.24, 0.14, 0.24), (L * 0.5 + 0.06, 0.14, 0.26),
        radius=0.016, segs=14, ring_segs=8, mat="mk_upholstery", clamp_mat="mk_gunmetal", n_clamps=0,
    )
    # Wave 6G Tier-3 housing rivet seams, end ballast box, mounting bolt plates & braided whip
    for sy in (-0.265, 0.265):
        t3.add_rivet_seam_strip(
            b, (-1.86, sy, 0.04), (1.86, sy, 0.04), width=0.036, thick=0.007,
            pitch=0.20, up=(0.0, 1.0 if sy > 0 else -1.0, 0.0), strip_mat="frame",
        )
    for mx in (-1.50, 1.50):
        t3.add_recessed_hex_bolt_plate(
            b, center=(mx, 0.0, 0.195), width=0.14, height=0.44, thick=0.014, cols=2, rows=3,
            plate_mat="gunmetal", bolt_mat="chrome",
        )
    t3.add_cable_gland_junction_box(
        b, center=(1.36, 0.0, 0.18), width=0.26, height=0.22, depth=0.065, glands_bottom=2, glands_side=1,
        rot=(math.pi * 0.5, 0.0, 0.0),
    )
    t3.add_braided_hose_loom(
        b, p0=(1.50, 0.04, 0.18), p1=(1.76, 0.12, 0.22), p2=(1.94, 0.12, 0.22), p3=(1.98, 0.04, 0.12),
        radius=0.012, strands=2, segs=14, ring_segs=8, n_clamps=1,
    )


def build_mk_laser_beacon_arm(b: MicroBuilder) -> None:
    """Sleek cantilevered runway/docking approach emitter arm (0.44x1.68x0.70m, wall Y=0, extends -Y) w/ razor-thin laser filament."""
    # Bolted armored wall-mounting flange plate at Y=0
    b.chamfer_box((0.0, -0.04, 0.0), (0.44, 0.08, 0.68), cut=0.06, mat="mk_gunmetal", bucket="plate", axis="Y")
    for sx in (-0.15, 0.15):
        for sz in (-0.24, 0.0, 0.24):
            b.hex_bolt((sx, -0.085, sz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.016, mat="mk_chrome")

    # Sleek tapered cantilevered aerodynamic truss boom extending toward -Y
    b.tapered_prism(
        [(-0.11, -0.22), (0.11, -0.22), (0.09, 0.22), (-0.09, 0.22)],
        [(-0.06, -0.09), (0.06, -0.09), (0.05, 0.09), (-0.05, 0.09)],
        0.06, 1.24, mat="mk_armor_hull", bucket="plate", rot=(math.pi * 0.5, 0.0, 0.0),
    )
    # Side lightening recesses + upper diagonal stabilizer tie-rod
    b.tube((0.0, -0.08, 0.26), (0.0, -1.06, 0.11), 0.018, "mk_steel_frame", segs=10, bucket="smooth")
    b.tube((0.0, -0.08, -0.24), (0.0, -0.88, -0.10), 0.022, "mk_gunmetal", segs=10, bucket="smooth")
    for ly in (-0.36, -0.68, -0.98):
        b.box((0.0, ly, 0.0), (0.20, 0.04, 0.20), "mk_gunmetal", bucket="fine")
        b.box((0.0, ly, 0.095), (0.14, 0.025, 0.018), "mk_emissive_amber", bucket="raw")

    # Gimballed dual-axis optical laser emitter turret at Y=-1.34!
    b.clevis_yoke((0.0, -1.16, 0.0), rot=(math.pi * 0.5, 0.0, 0.0), width=0.22, depth=0.22, pin_r=0.032, mat="mk_gunmetal")
    b.cylinder((0.0, -1.42, 0.0), 0.095, 0.34, "mk_armor_hull", segs=22, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    b.ring((0.0, -1.58, 0.0), 0.102, 0.072, 0.06, "mk_gunmetal", segs=22, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
    # Collimating sapphire emitter lens + protective focus collar
    b.cylinder((0.0, -1.56, 0.0), 0.068, 0.02, "mk_emissive_cyan", segs=20, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder((0.0, -1.38, 0.11), 0.028, 0.055, "mk_emissive_red", segs=12, bucket="raw")  # top aviation sync strobe

    # RAZOR-THIN (r=0.008m!) glowing cyan laser approach guide filament projecting cleanly forward (NEVER thick clunky hoops!)
    b.tube((0.0, -1.58, 0.0), (0.0, -3.20, 0.0), 0.008, "mk_emissive_cyan", segs=10, bucket="raw")
    # Small braided power/fiber whip tucked neatly along underside of boom
    b.bezier_hose(
        (0.06, -0.08, -0.14), (0.14, -0.45, -0.26), (0.12, -0.95, -0.22), (0.06, -1.28, -0.06),
        radius=0.015, segs=16, ring_segs=8, mat="mk_upholstery", clamp_mat="mk_gunmetal", n_clamps=1,
    )
    # Wave 6G Tier-3 collimating emitter optics, Fresnel sync strobe, wall anchor plate, gusset & braided fiber loom
    t3.add_holo_projector_emitter_lens(
        b, center=(0.0, -1.52, 0.0), radius=0.085, height=0.070, rot=(math.pi * 0.5, 0.0, 0.0),
        housing_mat="gunmetal", ring_mat="chrome", emitter_mat="emi_cyan",
    )
    t3.add_fresnel_strobe_beacon(
        b, center=(0.0, -1.38, 0.085), radius=0.042, height=0.095, guard_posts=4, emitter_mat="emi_red",
    )
    t3.add_recessed_hex_bolt_plate(
        b, center=(0.0, -0.082, 0.0), width=0.36, height=0.56, thick=0.016, cols=2, rows=3,
        rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome",
    )
    t3.add_gusset_bracket_rib(
        b, center=(0.0, -0.08, -0.22), length=0.28, height=0.18, thick=0.018, flange_w=0.048,
        lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5), mat="frame", flange_mat="gunmetal",
    )
    t3.add_braided_hose_loom(
        b, p0=(-0.06, -0.08, -0.14), p1=(-0.14, -0.45, -0.24), p2=(-0.12, -0.92, -0.20), p3=(-0.06, -1.24, -0.06),
        radius=0.012, strands=2, segs=16, ring_segs=8, n_clamps=2,
    )


def build_mk_phased_radar_panel(b: MicroBuilder) -> None:
    """Angled armored faceted military/port phased-array radar tile (2.25x1.0x2.05m, base Z=0) w/ waveguide matrix & gimbal."""
    # Heavy armored bolted turret pedestal base + dual-axis azimuth ring
    b.chamfer_box((0.0, 0.0, 0.08), (1.18, 1.18, 0.16), cut=0.18, mat="mk_gunmetal", bucket="heavy")
    b.bolt_circle((0.0, 0.0, 0.165), 0.48, 10, bolt_r=0.022, mat="mk_chrome")
    b.cylinder((0.0, 0.0, 0.34), 0.36, 0.36, "mk_steel_frame", segs=24, bucket="mech")
    # Twin heavy elevation gimbal stanchions + rear hydraulic elevation tilt rams!
    for sx in (-0.42, 0.42):
        b.chamfer_box((sx, 0.05, 0.66), (0.14, 0.34, 0.68), cut=0.04, mat="mk_gunmetal", bucket="mech")
        b.tube((sx, 0.32, 0.24), (sx, 0.38, 0.88), 0.042, "mk_gunmetal", segs=12, bucket="smooth")
        b.tube((sx, 0.38, 0.84), (sx, 0.42, 1.18), 0.024, "mk_chrome", segs=12, bucket="smooth")
    b.cylinder((0.0, 0.05, 0.92), 0.065, 1.04, "mk_chrome", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))

    # Angled (24 deg upward tilt!) faceted octagonal phased-array radar tile assembly
    b.push_xform(Matrix.Translation(Vector((0.0, -0.06, 1.24))) @ Matrix.Rotation(math.radians(24.0), 4, "X"))
    # Outer bevelled octagonal armor housing
    b.chamfer_box((0.0, 0.0, 0.0), (2.18, 0.34, 1.48), cut=0.26, mat="mk_armor_hull", bucket="plate", axis="Y")
    b.chamfer_box((0.0, -0.15, 0.0), (1.96, 0.08, 1.26), cut=0.22, mat="mk_steel_dark", bucket="mech", axis="Y")
    # 6x4 matrix of recessed AESA phased-array waveguide emitter sub-modules!
    for ix in range(6):
        for iz in range(4):
            wx = -0.74 + ix * 0.296
            wz = -0.42 + iz * 0.28
            b.chamfer_box((wx, -0.185, wz), (0.245, 0.048, 0.23), cut=0.022, mat="mk_ceramic_tile", bucket="fine", axis="Y")
            # Fine metallic waveguide emitter rib across each cell
            b.box((wx, -0.212, wz), (0.16, 0.014, 0.024), "mk_gunmetal", bucket="fine")
            b.box((wx, -0.212, wz + 0.055), (0.16, 0.014, 0.016), "mk_gunmetal", bucket="fine")
            b.box((wx, -0.212, wz - 0.055), (0.16, 0.014, 0.016), "mk_gunmetal", bucket="fine")
    # Top IFF transponder strip + twin glowing amber active-scan status LEDs
    b.box((0.0, -0.18, 0.68), (0.72, 0.06, 0.07), "mk_gunmetal", bucket="fine")
    for lx in (-0.28, 0.28):
        b.box((lx, -0.215, 0.68), (0.10, 0.016, 0.024), "mk_emissive_amber", bucket="raw")
    # Rear finned liquid-cooling heat-exchanger pack (10 vertical fins!)
    b.chamfer_box((0.0, 0.24, 0.0), (1.42, 0.22, 0.96), cut=0.08, mat="mk_gunmetal", bucket="mech", axis="Y")
    for fi in range(10):
        fx = -0.58 + fi * (1.16 / 9.0)
        b.box((fx, 0.36, 0.0), (0.024, 0.12, 0.82), "mk_steel_frame", bucket="fine")
    b.pop_xform()

    # Armored data/power umbilical hose looping from base up into rear cooling pack
    b.bezier_hose(
        (0.26, 0.22, 0.16), (0.58, 0.56, 0.42), (0.48, 0.62, 0.92), (0.18, 0.38, 1.08),
        radius=0.030, segs=18, ring_segs=10, mat="mk_upholstery", clamp_mat="mk_chrome", n_clamps=2,
    )
    # Wave 6G Tier-3 pedestal anchor collar, elevation hydraulic rams, rear heatsink pack, junction box & braided loom
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.0, 0.16), outer_r=0.42, inner_r=0.28, height=0.080, bolt_count=10, gusset_count=4,
        mat="gunmetal", bolt_mat="chrome",
    )
    for sx in (-0.42, 0.42):
        t3.add_telescoping_hydraulic_piston(
            b, p0=(sx, 0.32, 0.24), p1=(sx, 0.42, 1.16), barrel_r=0.042, extend_frac=0.42, stages=2,
            barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome",
        )
    t3.add_cooling_fin_heatsink_block(
        b, center=(0.0, 0.34, 1.18), width=1.18, depth=0.14, height=0.68, fin_count=14,
        rot=(math.radians(24.0), 0.0, math.pi), fin_mat="gunmetal", pipe_mat="accent",
    )
    t3.add_cable_gland_junction_box(
        b, center=(-0.32, -0.34, 0.34), width=0.26, height=0.22, depth=0.080, glands_bottom=3, glands_side=1,
    )
    t3.add_braided_hose_loom(
        b, p0=(-0.26, 0.22, 0.16), p1=(-0.50, 0.48, 0.44), p2=(-0.44, 0.52, 0.88), p3=(-0.18, 0.36, 1.06),
        radius=0.018, strands=2, segs=18, ring_segs=8, n_clamps=2,
    )


def build_mk_comms_dish_assembly(b: MicroBuilder) -> None:
    """Sculpted parabolic high-gain relay dish (2.15x1.95x2.65m, base Z=0) w/ tripod feed-horn, servo mount & coiled coax."""
    # Heavy bolted octagonal azimuth turret pedestal
    b.chamfer_box((0.0, 0.0, 0.08), (1.05, 1.05, 0.16), cut=0.16, mat="mk_gunmetal", bucket="heavy")
    b.bolt_circle((0.0, 0.0, 0.165), 0.42, 8, bolt_r=0.022, mat="mk_chrome")
    b.cylinder((0.0, 0.0, 0.52), 0.28, 0.72, "mk_steel_frame", segs=24, bucket="smooth", r_top=0.22)
    b.ring((0.0, 0.0, 0.88), 0.30, 0.20, 0.10, "mk_gunmetal", segs=24, bucket="mech")
    # Elevation servo housing yoke + rear counterweight block
    b.chamfer_box((0.0, 0.04, 1.18), (0.58, 0.46, 0.48), cut=0.06, mat="mk_armor_hull", bucket="plate")
    b.cylinder((0.0, 0.04, 1.24), 0.07, 0.74, "mk_chrome", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    b.chamfer_box((0.0, 0.56, 1.02), (0.44, 0.36, 0.30), cut=0.05, mat="mk_gunmetal", bucket="mech")  # counterweight

    # True smooth parabolic high-gain reflector dish tilted 34 deg skyward toward -Y!
    b.push_xform(Matrix.Translation(Vector((0.0, -0.18, 1.56))) @ Matrix.Rotation(math.radians(56.0), 4, "X"))
    # Parabolic lathe shell: z = 0.36 * r^2 (radius 1.02m, smooth front & thick armored lip!)
    dish_r = 1.02
    prof = []
    n_p = 10
    for i in range(n_p + 1):
        r = 0.06 + (dish_r - 0.06) * (i / n_p)
        z = 0.38 * (r * r)
        prof.append((r, z))
    # Outer curled rim & back surface for solid closed manifold
    prof.append((dish_r + 0.03, 0.38 * dish_r * dish_r + 0.02))
    prof.append((dish_r + 0.02, 0.38 * dish_r * dish_r - 0.06))
    for i in range(n_p, -1, -1):
        r = 0.06 + (dish_r - 0.06) * (i / n_p)
        z = 0.38 * (r * r) - 0.055
        prof.append((r, z))
    b.lathe(prof, center=(0.0, 0.0, 0.0), segs=32, mat="mk_armor_hull", bucket="smooth")
    # 8 rear radial structural stiffening ribs (2-segment curved to stay cleanly behind parabola!) + rear backing ring
    b.ring((0.0, 0.0, -0.06), 0.48, 0.38, 0.12, "mk_gunmetal", segs=24, bucket="mech")
    for i in range(8):
        a = 2.0 * math.pi * i / 8
        ca, sa = math.cos(a), math.sin(a)
        r0, r1, r2 = 0.20, 0.56, 0.92
        b.beam((ca * r0, sa * r0, 0.38 * r0 * r0 - 0.11),
               (ca * r1, sa * r1, 0.38 * r1 * r1 - 0.11),
               0.036, 0.075, "mk_gunmetal", bucket="mech")
        b.beam((ca * r1, sa * r1, 0.38 * r1 * r1 - 0.11),
               (ca * r2, sa * r2, 0.38 * r2 * r2 - 0.10),
               0.036, 0.075, "mk_gunmetal", bucket="mech")
    # Central secondary sub-reflector waveguide boss
    b.cylinder((0.0, 0.0, 0.08), 0.15, 0.18, "mk_gunmetal", segs=18, bucket="mech", r_top=0.11)
    # Tripod feed-horn struts converging cleanly onto the focal LNB transceiver pod!
    focal_z = 0.86
    for i in range(3):
        a = 2.0 * math.pi * i / 3 + math.pi / 6.0
        b.tube((math.cos(a) * 0.84, math.sin(a) * 0.84, 0.38 * 0.84 * 0.84),
               (math.cos(a) * 0.09, math.sin(a) * 0.09, focal_z),
               0.022, "mk_steel_frame", segs=10, bucket="smooth")
    b.cylinder((0.0, 0.0, focal_z), 0.12, 0.28, "mk_gunmetal", segs=18, bucket="mech", r_top=0.085)
    b.cylinder((0.0, 0.0, focal_z - 0.16), 0.08, 0.08, "mk_chrome", segs=16, bucket="smooth")
    b.ring((0.0, 0.0, focal_z + 0.04), 0.135, 0.115, 0.03, "mk_emissive_cyan", segs=18, bucket="raw")
    b.pop_xform()

    # Coiled Bezier coax RF feedline looping from pedestal up into dish rear hub
    b.bezier_hose(
        (0.24, 0.12, 0.26), (0.54, 0.38, 0.62), (0.50, 0.44, 1.15), (0.16, 0.18, 1.32),
        radius=0.022, segs=20, ring_segs=10, mat="mk_upholstery", clamp_mat="mk_accent_paint", n_clamps=2,
    )
    # Wave 6G Tier-3 pedestal anchor flange, servo cooling heatsink, RF junction box, focal optics & braided coax loom
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.0, 0.16), outer_r=0.36, inner_r=0.22, height=0.075, bolt_count=8, gusset_count=4,
        mat="gunmetal", bolt_mat="chrome",
    )
    t3.add_cooling_fin_heatsink_block(
        b, center=(0.0, 0.64, 1.02), width=0.38, depth=0.12, height=0.24, fin_count=10,
        rot=(0.0, 0.0, math.pi), fin_mat="gunmetal", pipe_mat="accent",
    )
    t3.add_cable_gland_junction_box(
        b, center=(0.0, -0.26, 0.48), width=0.24, height=0.20, depth=0.075, glands_bottom=2, glands_side=1,
    )
    t3.add_braided_hose_loom(
        b, p0=(-0.22, 0.12, 0.26), p1=(-0.48, 0.36, 0.60), p2=(-0.46, 0.40, 1.10), p3=(-0.16, 0.18, 1.28),
        radius=0.016, strands=2, segs=18, ring_segs=8, n_clamps=2,
    )
    t3.add_holo_projector_emitter_lens(
        b, center=(0.0, -0.18, 1.56), radius=0.12, height=0.08, rot=(math.radians(56.0), 0.0, 0.0),
        housing_mat="gunmetal", ring_mat="chrome", emitter_mat="emi_cyan",
    )


def build_mk_sensor_mast_tall(b: MicroBuilder) -> None:
    """Tapered aerospace telemetry/weather antenna spire (1.15x1.15x4.0m, Z=0..4.0) w/ dipoles, anemometer & aviation strobe."""
    # Bolted octagonal base telemetry cabinet (Z=0..0.72)
    b.chamfer_box((0.0, 0.0, 0.05), (0.86, 0.86, 0.10), cut=0.14, mat="mk_gunmetal", bucket="heavy")
    b.bolt_circle((0.0, 0.0, 0.105), 0.36, 8, bolt_r=0.018, mat="mk_chrome")
    b.chamfer_box((0.0, 0.0, 0.42), (0.64, 0.64, 0.64), cut=0.10, mat="mk_armor_hull", bucket="plate")
    b.box((0.0, -0.33, 0.48), (0.28, 0.02, 0.14), "mk_steel_dark", bucket="fine")
    b.box((-0.08, -0.345, 0.50), (0.04, 0.012, 0.02), "mk_emissive_cyan", bucket="raw")
    b.box((+0.02, -0.345, 0.50), (0.04, 0.012, 0.02), "mk_emissive_amber", bucket="raw")

    # 3-legged tapered triangular lattice mast lower section (Z=0.72..2.20) -> tapered tubular spire (Z=2.20..3.88)
    for i in range(3):
        a = 2.0 * math.pi * i / 3.0
        a_n = 2.0 * math.pi * ((i + 1) % 3) / 3.0
        p0 = Vector((math.cos(a) * 0.24, math.sin(a) * 0.24, 0.72))
        p1 = Vector((math.cos(a) * 0.11, math.sin(a) * 0.11, 2.24))
        b.tube(tuple(p0), tuple(p1), 0.024, "mk_steel_frame", segs=10, bucket="smooth")
        # Lattice cross-braces across 4 tiers
        for ti in range(4):
            t0, t1 = ti / 4.0, (ti + 1) / 4.0
            r0 = 0.24 + (0.11 - 0.24) * t0
            r1 = 0.24 + (0.11 - 0.24) * t1
            z0 = 0.72 + (2.24 - 0.72) * t0
            z1 = 0.72 + (2.24 - 0.72) * t1
            b.tube((math.cos(a) * r0, math.sin(a) * r0, z0), (math.cos(a_n) * r0, math.sin(a_n) * r0, z0), 0.013, "mk_gunmetal", segs=8, bucket="smooth")
            b.tube((math.cos(a) * r0, math.sin(a) * r0, z0), (math.cos(a_n) * r1, math.sin(a_n) * r1, z1), 0.011, "mk_gunmetal", segs=8, bucket="smooth")

    # Upper tapered titanium antenna spire + flanged collars
    b.cylinder((0.0, 0.0, 3.04), 0.085, 1.68, "mk_armor_hull", segs=16, bucket="smooth", r_top=0.032)
    for cz, cr in ((2.24, 0.14), (2.78, 0.10), (3.32, 0.075)):
        b.cylinder((0.0, 0.0, cz), cr, 0.08, "mk_gunmetal", segs=16, bucket="mech")

    # 3 tiers of cross-bar dipole arrays, directional Yagi elements & atmospheric 3-cup anemometer!
    # Tier 1 (Z=2.32): Heavy orthogonal dipole cross-bars + vertical whip elements
    for ang in (0.0, math.pi * 0.5):
        b.push_xform(Matrix.Translation(Vector((0.0, 0.0, 2.32))) @ Matrix.Rotation(ang, 4, "Z"))
        b.tube((-0.54, 0.0, 0.0), (0.54, 0.0, 0.0), 0.016, "mk_gunmetal", segs=10, bucket="smooth")
        for sx in (-0.50, -0.28, 0.28, 0.50):
            b.tube((sx, 0.0, -0.24), (sx, 0.0, 0.24), 0.010, "mk_chrome", segs=8, bucket="smooth")
        b.pop_xform()
    # Tier 2 (Z=2.84): Directional Yagi boom + 3-cup spinning weather anemometer on opposite arm
    b.tube((-0.46, 0.0, 2.84), (0.56, 0.0, 2.84), 0.015, "mk_gunmetal", segs=10, bucket="smooth")
    for idx, yx in enumerate((0.18, 0.30, 0.42, 0.52)):
        elen = 0.26 - idx * 0.035
        b.tube((yx, -elen, 2.84), (yx, elen, 2.84), 0.008, "mk_chrome", segs=8, bucket="smooth")
    # 3-cup anemometer spinner at X=-0.46, Z=2.96
    b.tube((-0.46, 0.0, 2.84), (-0.46, 0.0, 3.00), 0.014, "mk_gunmetal", segs=10, bucket="smooth")
    for ci in range(3):
        ca = 2.0 * math.pi * ci / 3.0
        b.tube((-0.46, 0.0, 2.98), (-0.46 + math.cos(ca) * 0.13, math.sin(ca) * 0.13, 2.98), 0.007, "mk_chrome", segs=6, bucket="smooth")
        b.sphere((-0.46 + math.cos(ca) * 0.14, math.sin(ca) * 0.14, 2.98), 0.032, "mk_accent_paint", u_segs=12, v_segs=8)
    # Tier 3 (Z=3.36): 4 angled lightning-arrester radial spikes + Tier-3 Fresnel aviation strobe at tip (Z<=3.99)!
    for i in range(4):
        a = i * math.pi * 0.5 + math.pi * 0.25
        b.tube((0.0, 0.0, 3.36), (math.cos(a) * 0.28, math.sin(a) * 0.28, 3.56), 0.009, "mk_chrome", segs=8, bucket="smooth")
    t3.add_fresnel_strobe_beacon(
        b, center=(0.0, 0.0, 3.76), radius=0.072, height=0.22, guard_posts=4, emitter_mat="emi_red",
    )
    # Wave 6G Tier-3 base telemetry cabinet anchor flange, breaker panel, louver vents & NEMA junction box
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.0, 0.095), outer_r=0.38, inner_r=0.24, height=0.065, bolt_count=8, gusset_count=4,
        mat="gunmetal", bolt_mat="chrome",
    )
    t3.add_industrial_toggle_breaker_panel(
        b, center=(0.0, -0.325, 0.44), width=0.32, height=0.22, depth=0.040, cols=4, rows=2,
        panel_mat="ceramic", guard_mat="accent_red", led_mat="emi_cyan",
    )
    for sx in (-1.0, 1.0):
        t3.add_angled_louver_vent_grille(
            b, center=(sx * 0.325, 0.0, 0.42), width=0.36, height=0.32, depth=0.048,
            blade_count=6, angle_deg=26.0, rot=(0.0, 0.0, math.pi * 0.5 * sx),
        )
    t3.add_cable_gland_junction_box(
        b, center=(0.0, 0.325, 0.42), width=0.26, height=0.22, depth=0.070, glands_bottom=3, glands_side=0,
        rot=(0.0, 0.0, math.pi),
    )


def build_mk_holo_sign_housing(b: MicroBuilder) -> None:
    """Armored cantilevered signage frame (2.45x0.46x1.08m, centered X/Z, wall Y=0) mapped to scifi_signage_atlas.png."""
    W, H = 2.36, 0.94
    # Rear bolted wall mounting bracket bar at Y=+0.22 + twin cantilevered structural arms!
    for sx in (-0.86, 0.86):
        b.chamfer_box((sx, 0.22, 0.0), (0.20, 0.06, 0.82), cut=0.03, mat="mk_gunmetal", bucket="mech", axis="Y")
        for sz in (-0.30, 0.30):
            b.hex_bolt((sx, 0.185, sz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.016, mat="mk_chrome")
            b.tube((sx, 0.20, sz), (sx, -0.02, sz), 0.028, "mk_steel_frame", segs=12, bucket="smooth")
        b.tube((sx, 0.20, 0.34), (sx, -0.06, 0.44), 0.018, "mk_gunmetal", segs=10, bucket="smooth")

    # Heavy chamfered perimeter armored visor shroud housing (front -Y & double-sided back +Y!)
    b.chamfer_box((0.0, -0.04, 0.0), (W, 0.16, H), cut=0.08, mat="mk_gunmetal", bucket="plate", axis="Y")
    # Projecting top & bottom weather/glare visor hoods
    for sz in (-H * 0.5 + 0.03, H * 0.5 - 0.03):
        b.chamfer_box((0.0, -0.14, sz), (W + 0.06, 0.20, 0.065), cut=0.02, mat="mk_armor_hull", bucket="mech", axis="X")
    # Left & right armored bumper end-cheeks with edge accent LEDs
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * (W * 0.5 - 0.02), -0.08, 0.0), (0.11, 0.24, H + 0.04), cut=0.03, mat="mk_armor_hull", bucket="mech")
        b.box((sx * (W * 0.5 + 0.04), -0.08, 0.0), (0.022, 0.06, H * 0.65), "mk_emissive_cyan", bucket="raw")

    # Crisp double-sided illuminated signage plates mapped directly to scifi_signage_atlas.png (100% OPAQUE — ZERO glass!)
    b.atlas_quad((0.0, -0.125, 0.0), W - 0.24, H - 0.18, atlas="signage", region="hangar_bay_01", facing="-Y")
    b.atlas_quad((0.0, +0.045, 0.0), W - 0.24, H - 0.18, atlas="signage", region="sector_07_transit", facing="+Y")
    # Wave 6G Tier-3 recessed bezel rivet seams, wall anchor plates, ballast junction box & braided cable whip
    for sz in (-H * 0.5 + 0.03, H * 0.5 - 0.03):
        t3.add_rivet_seam_strip(
            b, (-W * 0.45, -0.235, sz), (W * 0.45, -0.235, sz), width=0.034, thick=0.007,
            pitch=0.18, up=(0.0, -1.0, 0.0), strip_mat="frame",
        )
    for sx in (-0.86, 0.86):
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx, 0.20, 0.0), width=0.18, height=0.68, thick=0.014, cols=2, rows=3,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome",
        )
    t3.add_cable_gland_junction_box(
        b, center=(-0.42, 0.14, 0.24), width=0.24, height=0.18, depth=0.075, glands_bottom=2, glands_side=1,
        rot=(0.0, 0.0, math.pi),
    )
    t3.add_braided_hose_loom(
        b, p0=(0.42, -0.02, H * 0.46), p1=(0.42, 0.06, H * 0.5 + 0.14), p2=(0.42, 0.18, H * 0.5 + 0.12), p3=(0.42, 0.22, 0.34),
        radius=0.015, strands=2, segs=16, ring_segs=8, n_clamps=2,
    )


def build_mk_deck_strobe_bollard(b: MicroBuilder) -> None:
    """Machined 24-seg aerospace landing-apron guidance bollard (0.42x0.42x1.03m, Z=0..1.03) w/ Fresnel lens & louver crown."""
    # 1. Ground-contact dark neoprene gasket + heavy 8-bolt lathe-machined deck anchor flange (Z=0..0.072)
    b.cylinder((0.0, 0.0, 0.006), 0.212, 0.012, "mk_steel_dark", segs=24, bucket="smooth")
    flange_prof = [
        (0.206, 0.010),
        (0.206, 0.044),
        (0.194, 0.056),
        (0.162, 0.060),
        (0.152, 0.074),
    ]
    b.lathe(flange_prof, segs=24, mat="mk_gunmetal", bucket="smooth", closed=False)
    b.bolt_circle((0.0, 0.0, 0.058), 0.176, 8, bolt_r=0.014, bolt_h=0.016, mat="mk_chrome")

    # 4 radial chamfered gusset buttresses bridging anchor flange into the lower barrel
    for i in range(4):
        a = i * math.pi * 0.5 + math.pi * 0.25
        b.push_xform(Matrix.Rotation(a, 4, "Z"))
        pts_gus = [(0.132, 0.056), (0.184, 0.056), (0.184, 0.088), (0.144, 0.168), (0.132, 0.168)]
        b.extrude_poly(pts_gus, 0.026, axis="Y", center=(0.0, 0.0, 0.0), mat="mk_gunmetal", bucket="mech")
        b.pop_xform()

    # 2. Smooth 24-segment chamfered aerospace barrel housing w/ stepped waist profile & dark reveal grooves (Z=0.068..0.68)
    barrel_prof = [
        (0.148, 0.068),
        (0.144, 0.165),
        (0.136, 0.175),
        (0.136, 0.190),
        (0.142, 0.200),
        (0.134, 0.425),
        (0.126, 0.435),
        (0.126, 0.455),
        (0.128, 0.585),
        (0.133, 0.595),
        (0.129, 0.655),
        (0.118, 0.678),
    ]
    b.lathe(barrel_prof, segs=24, mat="mk_armor_hull", bucket="smooth", closed=False)
    # Recessed dark anodized horizontal panel reveal rings
    for rz, r_o, r_i, rh in (
        (0.182, 0.140, 0.132, 0.018),
        (0.442, 0.132, 0.124, 0.018),
        (0.662, 0.126, 0.116, 0.016),
    ):
        b.ring((0.0, 0.0, rz), r_o, r_i, rh, "mk_steel_dark", segs=24, bucket="smooth")

    # 3. Machined 24-seg high-visibility hazard collar ring framed by dark titanium bezels + chrome bolt bosses (Z=0.46..0.58)
    b.ring((0.0, 0.0, 0.464), 0.139, 0.125, 0.014, "mk_steel_dark", segs=24, bucket="smooth")
    b.ring((0.0, 0.0, 0.520), 0.138, 0.125, 0.098, "mk_hazard_yellow", segs=24, bucket="smooth")
    b.ring((0.0, 0.0, 0.576), 0.139, 0.125, 0.014, "mk_steel_dark", segs=24, bucket="smooth")
    for i in range(4):
        a = i * math.pi * 0.5 + math.pi * 0.25
        b.hex_bolt(
            (math.cos(a) * 0.138, math.sin(a) * 0.138, 0.520),
            rot=(0.0, math.pi * 0.5, a),
            radius=0.010,
            height=0.008,
            mat="mk_chrome",
            washer=True,
        )

    # 4. 4 recessed longitudinal fluted bumper ribs w/ inner titanium wear-strips & chrome retainers (0/90/180/270 deg)
    for i in range(4):
        a = i * math.pi * 0.5
        b.push_xform(Matrix.Rotation(a, 4, "Z"))
        b.chamfer_box((0.144, 0.0, 0.370), (0.044, 0.056, 0.550), cut=0.011, mat="mk_gunmetal", bucket="mech")
        b.chamfer_box((0.165, 0.0, 0.370), (0.010, 0.022, 0.490), cut=0.003, mat="mk_steel_frame", bucket="fine")
        for bz in (0.145, 0.595):
            b.hex_bolt((0.169, 0.0, bz), rot=(0.0, math.pi * 0.5, 0.0), radius=0.009, height=0.007, mat="mk_chrome", washer=False)
        b.pop_xform()

    # 5. Multi-ring Fresnel optical emitter head w/ internal reflector vanes (Z=0.678..0.916)
    b.cylinder((0.0, 0.0, 0.692), 0.124, 0.028, "mk_steel_dark", segs=24, bucket="smooth", r_top=0.118)
    b.cylinder((0.0, 0.0, 0.902), 0.118, 0.028, "mk_steel_dark", segs=24, bucket="smooth", r_top=0.122)
    # Recessed 360-degree amber strobe core + 6 chrome vertical parabolic reflector ribs
    b.cylinder((0.0, 0.0, 0.797), 0.068, 0.184, "mk_emissive_amber", segs=24, bucket="raw")
    for i in range(6):
        a = i * (2.0 * math.pi / 6.0)
        b.box(
            (math.cos(a) * 0.075, math.sin(a) * 0.075, 0.797),
            (0.014, 0.006, 0.178),
            "mk_chrome",
            bucket="fine",
            rot=(0.0, 0.0, a),
        )
    # 100% OPAQUE Nanite-native Fresnel prism rings (machined chrome spacers + amber emissive lenses — ZERO glass!)
    for fi in range(5):
        fz = 0.733 + fi * 0.032
        b.ring((0.0, 0.0, fz), 0.106, 0.088, 0.014, "mk_emissive_amber" if fi % 2 == 0 else "mk_chrome", segs=24, bucket="smooth")
    # Wave 6G Tier-3 anchor collar, flange gussets, recessed service plate & Fresnel beacon optics
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.0, 0.008), outer_r=0.205, inner_r=0.145, height=0.056, bolt_count=8, gusset_count=4,
        mat="gunmetal", bolt_mat="chrome",
    )
    t3.add_recessed_hex_bolt_plate(
        b, center=(0.0, -0.136, 0.31), width=0.12, height=0.18, thick=0.012, cols=2, rows=2,
        rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome",
    )
    t3.add_fresnel_strobe_beacon(
        b, center=(0.0, 0.0, 0.70), radius=0.095, height=0.21, guard_posts=4, emitter_mat="emi_amber",
    )

    # 6. Crisp 4-post angled armor guard cage + machined lower/mid/upper guard rings (Z=0.67..0.93)
    b.ring((0.0, 0.0, 0.688), 0.144, 0.120, 0.024, "mk_gunmetal", segs=24, bucket="smooth")
    b.ring((0.0, 0.0, 0.797), 0.136, 0.122, 0.016, "mk_steel_dark", segs=24, bucket="smooth")
    b.ring((0.0, 0.0, 0.908), 0.138, 0.116, 0.022, "mk_gunmetal", segs=24, bucket="smooth")
    for i in range(4):
        a = i * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(a), math.sin(a)
        b.beam((ca * 0.136, sa * 0.136, 0.680), (ca * 0.128, sa * 0.128, 0.922), 0.024, 0.028, "mk_gunmetal", bucket="mech")
        b.hex_bolt((ca * 0.135, sa * 0.135, 0.797), rot=(0.0, math.pi * 0.5, a), radius=0.008, height=0.007, mat="mk_chrome", washer=False)

    # 7. Radial heat-sink cooling-louver collar + lathe-turned domed armored crown cap + recessed hex bolt (Z=0.916..1.03)
    b.cylinder((0.0, 0.0, 0.932), 0.106, 0.034, "mk_steel_dark", segs=24, bucket="smooth")
    for i in range(16):
        a = i * (2.0 * math.pi / 16.0)
        b.box(
            (math.cos(a) * 0.114, math.sin(a) * 0.114, 0.932),
            (0.020, 0.007, 0.030),
            "mk_steel_dark",
            bucket="fine",
            rot=(0.0, 0.0, a),
        )
    crown_prof = [
        (0.130, 0.946),
        (0.130, 0.964),
        (0.116, 0.986),
        (0.088, 1.006),
        (0.050, 1.016),
        (0.028, 1.016),
    ]
    b.lathe(crown_prof, segs=24, mat="mk_gunmetal", bucket="smooth", closed=False)
    b.ring((0.0, 0.0, 1.014), 0.044, 0.028, 0.010, "mk_steel_dark", segs=20, bucket="smooth")
    b.hex_bolt((0.0, 0.0, 1.019), radius=0.018, height=0.012, mat="mk_chrome", washer=True)


def build_mk_taxiway_guide_strip(b: MicroBuilder) -> None:
    """Flush recessed low-profile flight-deck runway alignment light bar (2.0x0.58x0.14m, X=-1..+1, base Z=0)."""
    L = 2.0
    # Sloped drive-over armored steel ramp housing (cross-section in YZ extruded along X!)
    prof_yz = [
        (-0.29, 0.0), (0.29, 0.0), (0.19, 0.11), (0.11, 0.125),
        (-0.11, 0.125), (-0.19, 0.11),
    ]
    b.extrude_poly(prof_yz, L, axis="X", center=(0.0, 0.0, 0.0), mat="mk_gunmetal", bucket="plate")
    # Sloped end-ramps on +/-X so rolling landing gear never snags
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * (L * 0.5 + 0.05), 0.0, 0.045), (0.14, 0.48, 0.09), cut=0.025, mat="mk_steel_frame", bucket="mech")
    # Recessed dark optical trough + twin high-intensity cyan/amber LED guide strips
    b.box((0.0, 0.0, 0.128), (L - 0.16, 0.20, 0.022), "mk_steel_dark", bucket="mech")
    b.box((0.0, -0.046, 0.140), (L - 0.22, 0.048, 0.018), "mk_emissive_cyan", bucket="raw")
    b.box((0.0, +0.046, 0.140), (L - 0.22, 0.048, 0.018), "mk_emissive_amber", bucket="raw")
    # Heavy protective drive-over steel bridge ribs spanning across the lens trough
    for rx in (-0.68, -0.22, 0.22, 0.68):
        b.chamfer_box((rx, 0.0, 0.144), (0.085, 0.26, 0.032), cut=0.010, mat="mk_armor_hull", bucket="fine")
    # 10 countersunk deck-anchor hex bolts along both sloped aprons
    for sy in (-0.23, 0.23):
        b.bolt_row((-0.82, sy, 0.042), (0.82, sy, 0.042), 5, rot=(math.radians(24 * sy / 0.23), 0.0, 0.0), radius=0.015, mat="mk_chrome")
    # Wave 6G Tier-3 recessed end-ramp anchor plates, apron rivet seams & flush tie-down pockets (Z=0..0.16!)
    for sx in (-1.0, 1.0):
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx * 1.04, 0.0, 0.092), width=0.11, height=0.38, thick=0.012, cols=2, rows=3,
            plate_mat="gunmetal", bolt_mat="chrome",
        )
    for sy in (-0.22, 0.22):
        t3.add_rivet_seam_strip(
            b, (-0.92, sy, 0.068), (0.92, sy, 0.068), width=0.034, thick=0.007,
            pitch=0.16, up=(0.0, 0.42 if sy > 0 else -0.42, 0.90), strip_mat="frame",
        )
    for rx in (-0.45, 0.45):
        t3.add_recessed_hex_bolt_plate(
            b, center=(rx, 0.0, 0.132), width=0.16, height=0.18, thick=0.010, cols=2, rows=2,
            plate_mat="hull", bolt_mat="chrome",
        )


def build_mk_pendant_cage_lamp(b: MicroBuilder) -> None:
    """Suspended industrial/frontier protective wire-cage ceiling pendant fixture (0.58x0.58x1.36m, mount Z=0, hangs to -1.36m)."""
    # Bolted ceiling junction canopy plate + strain-relief collar at Z=0
    b.cylinder((0.0, 0.0, -0.035), 0.15, 0.07, "mk_gunmetal", segs=20, bucket="mech")
    b.bolt_circle((0.0, 0.0, -0.072), 0.115, 4, rot=(math.pi, 0.0, 0.0), bolt_r=0.012, mat="mk_chrome")
    # Braided suspension cord + heavy steel suspension chain links (Z=-0.06..-0.76)
    b.tube((0.0, 0.0, -0.06), (0.0, 0.0, -0.78), 0.014, "mk_upholstery", segs=10, bucket="smooth")
    for ci in range(7):
        cz = -0.14 - ci * 0.095
        b.ring((0.0, 0.0, cz), 0.032, 0.018, 0.055, "mk_steel_frame", segs=12, bucket="fine",
               rot=(0.0, math.pi * 0.5, (0.0 if ci % 2 == 0 else math.pi * 0.5)))

    # Cast-metal upper ballast & heat-sink neck (Z=-0.76..-0.96)
    b.cylinder((0.0, 0.0, -0.84), 0.088, 0.18, "mk_gunmetal", segs=18, bucket="mech", r_top=0.064)
    for fi in range(6):
        a = fi * math.pi / 3.0
        b.box((math.cos(a) * 0.085, math.sin(a) * 0.085, -0.84), (0.032, 0.012, 0.14), "mk_steel_dark", bucket="fine", rot=(0.0, 0.0, a))

    # Spun-metal conical enamel industrial reflector shade (lathe! Z=-0.92..-1.12, outer r=0.29m)
    shade_prof = [
        (0.08, -0.92), (0.14, -0.95), (0.28, -1.10), (0.295, -1.12),
        (0.285, -1.135), (0.265, -1.11), (0.13, -0.97), (0.075, -0.94),
    ]
    b.lathe(shade_prof, center=(0.0, 0.0, 0.0), segs=28, mat="mk_armor_hull", bucket="smooth")

    # Glowing warm glass bulb diffuser dome (Z=-1.00..-1.26)
    b.sphere((0.0, 0.0, -1.14), (0.095, 0.095, 0.135), "mk_emissive_warm", u_segs=20, v_segs=14, bucket="smooth")

    # Sculpted 8-rib protective industrial wire safety cage surrounding the glowing bulb!
    cage_r_top = 0.145
    cage_r_mid = 0.165
    cage_r_bot = 0.095
    for hz, hr in ((-1.08, cage_r_top), (-1.21, cage_r_mid), (-1.33, cage_r_bot)):
        b.ring((0.0, 0.0, hz), hr + 0.009, hr - 0.005, 0.014, "mk_gunmetal", segs=24, bucket="fine")
    for i in range(8):
        a = 2.0 * math.pi * i / 8
        ca, sa = math.cos(a), math.sin(a)
        rib_pts = [
            Vector((ca * cage_r_top, sa * cage_r_top, -1.04)),
            Vector((ca * cage_r_mid, sa * cage_r_mid, -1.21)),
            Vector((ca * cage_r_bot, sa * cage_r_bot, -1.33)),
            Vector((ca * 0.025, sa * 0.025, -1.36)),
        ]
        b.sweep_polyline(rib_pts, radius=0.007, ring_segs=8, mat="mk_gunmetal", bucket="smooth")
    # Wave 6G Tier-3 ceiling canopy anchor flange, ballast heatsink, driver junction box & inverted Fresnel core
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.0, -0.002), outer_r=0.155, inner_r=0.078, height=0.055, bolt_count=6, gusset_count=3,
        rot=(math.pi, 0.0, 0.0), mat="gunmetal", bolt_mat="chrome",
    )
    t3.add_cooling_fin_heatsink_block(
        b, center=(0.0, 0.0, -0.84), width=0.16, depth=0.16, height=0.14, fin_count=8,
        fin_mat="gunmetal", pipe_mat="accent",
    )
    t3.add_fresnel_strobe_beacon(
        b, center=(0.0, 0.0, -1.02), radius=0.095, height=0.26, guard_posts=4,
        rot=(math.pi, 0.0, 0.0), emitter_mat="emi_warm",
    )
    t3.add_cable_gland_junction_box(
        b, center=(0.14, 0.0, -0.055), width=0.12, height=0.10, depth=0.048, glands_bottom=2, glands_side=0,
        rot=(math.pi * 0.5, 0.0, 0.0),
    )


# ===========================================================================
# CATEGORY 5: NAVIGABLE INTERIOR & TACTICAL HARDWARE (41 - 50)
# ===========================================================================

def build_mk_int_seam_rib_pillar(b: MicroBuilder) -> None:
    """Epic-guide chamfered 3.6m structural interior joint-covering rib pillar (0.54x0.44x3.6m, Z=0..3.6, front -Y)."""
    H = 3.6
    # Heavy bolted floor footplate plinth (Z=0..0.34)
    b.chamfer_box((0.0, 0.0, 0.05), (0.54, 0.44, 0.10), cut=0.05, mat="mk_gunmetal", bucket="heavy")
    for sx in (-0.20, 0.20):
        b.hex_bolt((sx, -0.17, 0.104), radius=0.016, height=0.018, mat="mk_chrome")
    b.tapered_prism(
        [(-0.24, 0.18), (0.24, 0.18), (0.20, -0.20), (-0.20, -0.20)],
        [(-0.22, 0.18), (0.22, 0.18), (0.17, -0.15), (-0.17, -0.15)],
        0.10, 0.56, mat="mk_gunmetal", bucket="plate",
    )

    # Main stepped chamfered interior structural column body (covers wall panel seams cleanly!)
    for sz, seg_h in ((1.22, 1.24), (2.48, 1.18)):
        b.chamfer_box((0.0, 0.02, sz), (0.44, 0.30, seg_h), cut=0.055, mat="mk_interior_wall", bucket="plate")
    # Dark architectural reveal shadow band at mid-height (Z=1.86) with status marker strip
    b.chamfer_box((0.0, 0.02, 1.86), (0.46, 0.32, 0.10), cut=0.04, mat="mk_gunmetal", bucket="mech")
    b.box((0.0, -0.145, 1.86), (0.20, 0.018, 0.024), "mk_emissive_amber", bucket="raw")

    # Recessed full-height vertical indirect light channel down the front spine (-Y) with diffuser baffles!
    b.box((0.0, -0.13, 1.82), (0.11, 0.06, 2.52), "mk_steel_dark", bucket="mech")
    b.box((0.0, -0.138, 1.82), (0.042, 0.02, 2.42), "mk_emissive_cyan", bucket="raw")
    for iz in range(11):
        rz = 0.72 + iz * 0.22
        if abs(rz - 1.86) < 0.12:
            continue
        b.box((0.0, -0.158, rz), (0.10, 0.024, 0.018), "mk_gunmetal", bucket="fine")
    # Twin bevelled side armor cheek strips flanking the vertical light channel
    for sx in (-0.125, 0.125):
        b.chamfer_box((sx, -0.11, 1.22), (0.11, 0.08, 1.18), cut=0.02, mat="mk_armor_hull", bucket="mech")
        b.chamfer_box((sx, -0.11, 2.48), (0.11, 0.08, 1.12), cut=0.02, mat="mk_armor_hull", bucket="mech")

    # Sculpted upper angled ceiling corbel haunch (Z=3.08..3.60) flaring smoothly into ceiling cassettes!
    b.tapered_prism(
        [(-0.22, 0.18), (0.22, 0.18), (0.18, -0.16), (-0.18, -0.16)],
        [(-0.27, 0.18), (0.27, 0.18), (0.24, -0.34), (-0.24, -0.34)],
        3.08, 3.52, mat="mk_gunmetal", bucket="plate",
    )
    b.chamfer_box((0.0, -0.08, 3.56), (0.56, 0.54, 0.08), cut=0.05, mat="mk_armor_hull", bucket="heavy")
    b.bolt_row((-0.18, -0.355, 3.56), (0.18, -0.355, 3.56), 3, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.015, mat="mk_chrome")
    # Wave 6G Tier-3 vertical cheek rivet seams, floor plinth plate, lower vent grille & service junction box
    for sx in (-0.175, 0.175):
        t3.add_rivet_seam_strip(
            b, (sx, -0.145, 0.64), (sx, -0.145, 3.00), width=0.036, thick=0.007,
            pitch=0.18, up=(0.0, -1.0, 0.0), strip_mat="frame",
        )
    t3.add_angled_louver_vent_grille(
        b, center=(0.0, -0.180, 0.34), width=0.28, height=0.26, depth=0.045, blade_count=5, angle_deg=26.0,
    )
    t3.add_recessed_hex_bolt_plate(
        b, center=(0.0, -0.220, 3.30), width=0.34, height=0.20, thick=0.014, cols=3, rows=2,
        rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        b, center=(0.22, 0.02, 1.32), width=0.20, height=0.22, depth=0.060, glands_bottom=2, glands_side=0,
        rot=(0.0, 0.0, math.pi * 0.5),
    )


def build_mk_int_access_hatch(b: MicroBuilder) -> None:
    """Flush recessed interior bulkhead maintenance hatch (1.16x0.26x1.56m, Z=0..1.56, front -Y) w/ hinges, latch & keypad."""
    W, H = 1.14, 1.54
    cz = H * 0.5
    # Chamfered outer wall collar bezel frame
    b.chamfer_box((0.0, 0.04, cz), (W, 0.16, H), cut=0.08, mat="mk_gunmetal", bucket="plate", axis="Y")
    b.chamfer_box((0.0, -0.02, cz), (W - 0.16, 0.08, H - 0.16), cut=0.06, mat="mk_steel_dark", bucket="mech", axis="Y")
    # Recessed beveled maintenance hatch door leaf
    b.chamfer_box((0.0, -0.045, cz), (W - 0.22, 0.08, H - 0.22), cut=0.055, mat="mk_interior_wall", bucket="plate", axis="Y")
    b.chamfer_box((0.0, -0.075, cz + 0.06), (W - 0.36, 0.04, H - 0.44), cut=0.045, mat="mk_armor_hull", bucket="mech", axis="Y")

    # 3 machined barrel hinge knuckles mounted cleanly along the left edge (-X)!
    for hz in (0.36, cz, H - 0.36):
        b.box((-W * 0.5 + 0.12, -0.085, hz), (0.12, 0.05, 0.10), "mk_gunmetal", bucket="fine")
        b.cylinder((-W * 0.5 + 0.08, -0.095, hz), 0.024, 0.14, "mk_chrome", segs=12, bucket="smooth")

    # Recessed D-handle finger-pull pocket & rotary locking cam on right edge (+X)!
    b.box((0.28, -0.082, cz), (0.14, 0.04, 0.26), "mk_steel_dark", bucket="mech")
    b.tube((0.30, -0.12, cz - 0.08), (0.30, -0.12, cz + 0.08), 0.015, "mk_hazard_yellow", segs=10, bucket="smooth")
    b.tube((0.30, -0.08, cz - 0.08), (0.30, -0.12, cz - 0.08), 0.014, "mk_gunmetal", segs=8, bucket="smooth")
    b.tube((0.30, -0.08, cz + 0.08), (0.30, -0.12, cz + 0.08), 0.014, "mk_gunmetal", segs=8, bucket="smooth")

    # 10 countersunk perimeter hex fasteners around collar flange
    b.bolt_row((-0.44, -0.045, 0.07), (0.44, -0.045, 0.07), 4, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.013, mat="mk_chrome")
    b.bolt_row((-0.44, -0.045, H - 0.07), (0.44, -0.045, H - 0.07), 4, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.013, mat="mk_chrome")
    for sz in (0.46, 1.08):
        b.hex_bolt((0.50, -0.045, sz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.013, mat="mk_chrome")

    # Glowing biometric keypad module + crisp LCK-08 mini-status display from ui_screens_atlas.png!
    b.chamfer_box((0.26, -0.098, cz + 0.34), (0.24, 0.045, 0.30), cut=0.02, mat="mk_gunmetal", bucket="fine", axis="Y")
    b.atlas_quad((0.26, -0.124, cz + 0.40), 0.19, 0.13, atlas="ui", region="airlock_status", facing="-Y")
    # Backlit micro keypad dots below screen
    for r in range(3):
        for c in range(3):
            b.box((0.20 + c * 0.055, -0.124, cz + 0.23 + r * 0.036), (0.032, 0.012, 0.022),
                  "mk_emissive_cyan" if (r == 2 and c == 2) else "mk_steel_frame", bucket="raw")
    # Crisp lower caution stencil plate
    b.atlas_quad((-0.06, -0.10, 0.28), 0.58, 0.16, atlas="signage", region="danger_high_voltage", facing="-Y")
    # Wave 6G Tier-3 barrel knuckle hinges, flush compression latch, keypad terminal, recessed MFD & seam rivets
    for hz in (0.36, cz, H - 0.36):
        t3.add_hinge_knuckle_pin(
            b, center=(-W * 0.5 + 0.08, -0.095, hz), length=0.14, leaf_w=0.048, leaf_t=0.010, knuckle_r=0.014,
            knuckles=5,
        )
    t3.add_compression_latch_handle(
        b, center=(0.28, -0.092, cz), width=0.14, height=0.22, depth=0.032, paddle_mat="hazard",
    )
    t3.add_keypad_access_terminal(
        b, center=(0.26, -0.098, cz + 0.30), width=0.18, height=0.26, depth=0.040,
    )
    t3.add_recessed_mfd_bezel_screen(
        b, center=(-0.14, -0.092, cz + 0.28), width=0.34, height=0.24, depth=0.040,
        tile="airlock_status", hood_depth=0.025,
    )
    t3.add_rivet_seam_strip(
        b, (-0.44, -0.088, 0.14), (0.44, -0.088, 0.14), width=0.036, thick=0.007,
        pitch=0.14, up=(0.0, -1.0, 0.0), strip_mat="frame",
    )


def build_mk_int_ceiling_cassette(b: MicroBuilder) -> None:
    """Detailed acoustic-ribbed modular interior ceiling bay (4.0x4.0x0.44m, ceiling Z=0 up to +0.44m) w/ coves & cable tray."""
    W = 4.0
    # Upper plenum deck slab + perimeter structural coffer grid beams (2x2 coffer bays!)
    b.box((0.0, 0.0, 0.38), (W - 0.04, W - 0.04, 0.08), "mk_steel_dark", bucket="plate")
    for s in (-1.88, 0.0, 1.88):
        b.chamfer_box((s, 0.0, 0.12), (0.24, W, 0.24), cut=0.04, mat="mk_gunmetal", bucket="plate", axis="Y")
        b.chamfer_box((0.0, s, 0.12), (W, 0.24, 0.24), cut=0.04, mat="mk_gunmetal", bucket="plate", axis="X")
    # Central intersection node hub with circular HVAC diffuser vent!
    b.chamfer_box((0.0, 0.0, 0.10), (0.62, 0.62, 0.22), cut=0.10, mat="mk_armor_hull", bucket="plate")
    for rr in (0.22, 0.15, 0.08):
        b.ring((0.0, 0.0, -0.015), rr, rr - 0.022, 0.032, "mk_gunmetal", segs=20, bucket="fine")

    # 4 coffered acoustic-ribbed interior baffle panels + twin recessed linear warm/cyan cove lights!
    for sx in (-0.94, 0.94):
        for sy in (-0.94, 0.94):
            b.chamfer_box((sx, sy, 0.24), (1.62, 1.62, 0.10), cut=0.08, mat="mk_interior_wall", bucket="plate")
            # 6 transverse acoustic-dampening baffle ribs per coffer!
            for ri in range(6):
                rx = sx - 0.62 + ri * (1.24 / 5.0)
                b.box((rx, sy, 0.16), (0.045, 1.38, 0.085), "mk_armor_hull", bucket="mech")
            # Recessed linear warm-white cove light bar framing each coffer bay
            b.box((sx, sy - 0.72, 0.14), (1.36, 0.075, 0.04), "mk_emissive_warm", bucket="raw")
            b.box((sx, sy + 0.72, 0.14), (1.36, 0.075, 0.04), "mk_emissive_warm", bucket="raw")
            # Machined chrome fire-suppression sprinkler nozzle in each bay corner
            b.cylinder((sx + 0.56 * (1 if sx > 0 else -1), sy + 0.56 * (1 if sy > 0 else -1), 0.14),
                       0.032, 0.09, "mk_chrome", segs=12, bucket="fine")
            b.ring((sx + 0.56 * (1 if sx > 0 else -1), sy + 0.56 * (1 if sy > 0 else -1), 0.09),
                   0.055, 0.032, 0.015, "mk_gunmetal", segs=12, bucket="fine")

    # Overhead armored cable tray & twin coolant pipes visible above the coffer ribs (Z=0.31)!
    for py, mat_p in ((-0.42, "mk_accent_blue"), (+0.42, "mk_accent_paint")):
        b.tube((-W * 0.49, py, 0.30), (W * 0.49, py, 0.30), 0.048, mat_p, segs=12, bucket="smooth")
    b.box((0.0, 0.0, 0.32), (W - 0.10, 0.42, 0.04), "mk_steel_frame", bucket="fine")
    # Subtle cyan perimeter accent filaments along central main spine
    for sx in (-0.94, 0.94):
        b.box((sx, 0.0, -0.005), (1.24, 0.032, 0.016), "mk_emissive_cyan", bucket="raw")
    # Wave 6G Tier-3 coffer beam rivet seams, central hub anchor plate, HVAC diffuser grilles & plenum junction box
    for sx in (-1.88, 1.88):
        t3.add_rivet_seam_strip(
            b, (sx, -1.82, 0.005), (sx, 1.82, 0.005), width=0.044, thick=0.008,
            pitch=0.22, up=(0.0, 0.0, -1.0), strip_mat="frame",
        )
    t3.add_recessed_hex_bolt_plate(
        b, center=(0.0, 0.0, -0.008), width=0.52, height=0.52, thick=0.014, cols=2, rows=2,
        rot=(math.pi, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome",
    )
    for sx in (-0.94, 0.94):
        t3.add_angled_louver_vent_grille(
            b, center=(sx, 0.0, 0.18), width=0.54, height=0.28, depth=0.048, blade_count=6, angle_deg=26.0,
            rot=(math.pi * 0.5, 0.0, 0.0),
        )
    t3.add_cable_gland_junction_box(
        b, center=(0.68, 0.0, 0.28), width=0.26, height=0.20, depth=0.075, glands_bottom=3, glands_side=1,
        rot=(math.pi * 0.5, 0.0, 0.0),
    )


def build_mk_int_grate_trench_4m(b: MicroBuilder) -> None:
    """Recessed walkable steel floor trench (4.0x1.20x0.38m, walkable top Z=0) w/ 3D grate revealing glowing sub-floor pipes."""
    L = 4.0
    W = 1.18
    # Recessed armored floor trough shell (Z=-0.36..0.0)
    b.box((0.0, 0.0, -0.34), (L, W - 0.12, 0.06), "mk_steel_dark", bucket="plate")
    for sy in (-W * 0.5 + 0.08, W * 0.5 - 0.08):
        b.chamfer_box((0.0, sy, -0.17), (L, 0.16, 0.34), cut=0.025, mat="mk_gunmetal", bucket="plate", axis="X")
        # Countersunk flush deck curb fasteners along both side lips
        b.bolt_row((-1.82, sy, 0.004), (1.82, sy, 0.004), 8, radius=0.014, height=0.010, mat="mk_chrome")
        # Thin caution trim recess along inner edge
        b.box((0.0, sy - (0.085 if sy > 0 else -0.085), -0.015), (L - 0.08, 0.025, 0.025), "mk_hazard_yellow", bucket="fine")

    # 3 sub-floor cross-support ribs inside the recessed trench
    for rx in (-1.30, 0.0, 1.30):
        b.box((rx, 0.0, -0.26), (0.09, W - 0.24, 0.14), "mk_steel_frame", bucket="mech")

    # Sub-floor pressurized coolant pipes & glowing cyan diagnostic conduit clearly visible right through the 3D grating!
    b.tube((-L * 0.49, -0.22, -0.19), (L * 0.49, -0.22, -0.19), 0.068, "mk_accent_blue", segs=16, bucket="smooth")
    b.tube((-L * 0.49, +0.20, -0.20), (L * 0.49, +0.20, -0.20), 0.056, "mk_accent_paint", segs=16, bucket="smooth")
    for fx in (-1.10, 0.0, 1.10):
        b.flange_joint((fx, -0.22, -0.19), (0.0, math.pi * 0.5, 0.0), 0.068, mat="mk_gunmetal", bolt_count=6)
        b.flange_joint((fx, +0.20, -0.20), (0.0, math.pi * 0.5, 0.0), 0.056, mat="mk_gunmetal", bolt_count=6)
    # Glowing cyan plasma/diagnostic conduit rail centered beneath the grating!
    b.tube((-L * 0.49, 0.0, -0.23), (L * 0.49, 0.0, -0.23), 0.032, "mk_emissive_cyan", segs=12, bucket="raw")
    for cx in (-1.6, -0.8, 0.0, 0.8, 1.6):
        b.ring((cx, 0.0, -0.23), 0.048, 0.032, 0.04, "mk_gunmetal", segs=12, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # 4 removable walkable 3D open-bar steel grating panels flush at Z=0!
    for ix in range(4):
        gx = -1.485 + ix * 0.99
        b.perforated_grate((gx, 0.0, -0.022), 0.96, W - 0.34, thick=0.042, cell_x=0.16, cell_y=0.12, bar_t=0.016,
                           mat="mk_grate", frame_mat="mk_gunmetal")
    # Wave 6G Tier-3 flush trench frame reinforcement, curb seam rivets, sub-floor shutoff valve & braided loom
    t3.add_grated_trench_frame(
        b, center=(0.0, 0.0, -0.016), length=3.84, width=0.82, depth=0.052, bar_pitch=0.072,
    )
    for sy in (-W * 0.5 + 0.08, W * 0.5 - 0.08):
        t3.add_rivet_seam_strip(
            b, (-1.90, sy, 0.002), (1.90, sy, 0.002), width=0.040, thick=0.006,
            pitch=0.20, up=(0.0, 0.0, 1.0), strip_mat="frame",
        )
    t3.add_rotary_handwheel_valve(
        b, center=(0.0, -0.22, -0.17), radius=0.095, spokes=5, stem_h=0.085, wheel_mat="accent_red",
    )
    t3.add_braided_hose_loom(
        b, p0=(-1.45, -0.10, -0.24), p1=(-0.48, 0.08, -0.26), p2=(0.48, 0.08, -0.26), p3=(1.45, -0.10, -0.24),
        radius=0.014, strands=2, segs=18, ring_segs=8, n_clamps=3,
    )


def build_mk_int_tactical_console(b: MicroBuilder) -> None:
    """Tier-3 AAA multi-screen angled tactical workstation console (2.22x1.03x1.49m, Z=0..1.49, operator at -Y) w/ 3 recessed MFDs, toggle panels & server bay."""
    # 1. Twin Tier-3 cantilevered C-frame desk leg assemblies + armored cheek plates & footwell cyan glow (Z=0.0!)
    leg_prof = [
        (-0.34, 0.0), (0.44, 0.0), (0.44, 0.78), (0.18, 0.80),
        (0.18, 0.24), (-0.16, 0.14), (-0.34, 0.08),
    ]
    for sx in (-0.96, 0.96):
        sgn = 1.0 if sx > 0 else -1.0
        b.extrude_poly(leg_prof, 0.16, axis="X", center=(sx, 0.0, 0.0), mat="mk_gunmetal", bucket="plate")
        t3.add_cantilever_desk_leg_frame(
            b, center=(sx - sgn * 0.06, 0.04, 0.0), depth=0.72, height=0.75, width=0.062, foot_len=0.68,
            leg_mat="frame", gusset_mat="gunmetal", pad_mat="rubber", bolt_mat="chrome",
        )
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx + sgn * 0.088, 0.10, 0.44), width=0.48, height=0.52, thick=0.018, cols=2, rows=3,
            rot=(0.0, sgn * math.pi * 0.5, 0.0), plate_mat="hull", bolt_mat="chrome",
        )
        b.box((sx - sgn * 0.095, -0.08, 0.12), (0.018, 0.36, 0.026), "mk_emissive_cyan", bucket="raw")

    # 2. Recessed rear server blade rack modesty cabinet w/ louver vent, twin cooling-fin heatsinks & power junction box!
    b.chamfer_box((0.0, 0.32, 0.42), (1.76, 0.24, 0.72), cut=0.04, mat="mk_steel_dark", bucket="plate")
    t3.add_angled_louver_vent_grille(
        b, center=(0.0, 0.44, 0.44), width=0.82, height=0.48, depth=0.045, blade_count=8, angle_deg=24.0,
        rot=(0.0, 0.0, math.pi),
    )
    for hx in (-0.64, 0.64):
        t3.add_cooling_fin_heatsink_block(
            b, center=(hx, 0.43, 0.46), width=0.34, depth=0.080, height=0.40, fin_count=10,
            rot=(0.0, 0.0, math.pi),
        )
    t3.add_cable_gland_junction_box(
        b, center=(0.0, 0.20, 0.28), width=0.30, height=0.20, depth=0.085, glands_bottom=3, glands_side=1,
    )

    # 3. Sculpted contoured workstation desktop (Z=0.76..0.84) w/ padded wrist-rest, toggle breaker banks & holo emitter!
    b.chamfer_box((0.0, 0.02, 0.79), (2.22, 0.92, 0.09), cut=0.10, mat="mk_armor_hull", bucket="plate")
    b.chamfer_box((0.0, -0.42, 0.815), (1.76, 0.12, 0.045), cut=0.02, mat="mk_upholstery", bucket="mech", axis="X")
    b.chamfer_box((0.0, -0.14, 0.86), (1.68, 0.38, 0.055), cut=0.04, mat="mk_gunmetal", bucket="mech", rot=(math.radians(10.0), 0.0, 0.0))
    # Flanking Tier-3 guarded aerospace toggle/breaker switch banks on left & right of keyboard deck!
    for tx in (-0.56, 0.56):
        t3.add_industrial_toggle_breaker_panel(
            b, center=(tx, -0.14, 0.892), width=0.42, height=0.22, depth=0.036, cols=5, rows=2,
            rot=(math.radians(-80.0), 0.0, 0.0), panel_mat="ceramic", guard_mat="accent_red", led_mat="emi_cyan",
        )
    # Center backlit tactical keypad cluster + miniature recessed tactical holo-emitter turret!
    b.box((0.0, -0.16, 0.892), (0.44, 0.20, 0.014), "mk_steel_dark", bucket="fine", rot=(math.radians(10.0), 0.0, 0.0))
    for r in range(3):
        for c in range(5):
            b.box((-0.16 + c * 0.08, -0.22 + r * 0.058, 0.898 + r * 0.010), (0.052, 0.036, 0.012),
                  "mk_emissive_cyan" if (r == 2 and c in (0, 4)) else ("mk_emissive_amber" if (r == 0 and c == 2) else "mk_armor_hull"),
                  bucket="raw", rot=(math.radians(10.0), 0.0, 0.0))
    t3.add_holo_projector_emitter_lens(
        b, center=(0.0, 0.04, 0.855), radius=0.068, height=0.045,
        housing_mat="gunmetal", ring_mat="chrome", emitter_mat="emi_cyan",
    )
    # Precision tactical trackball & flight/tactical joystick pod on outer flanks
    b.cylinder((0.90, -0.18, 0.855), 0.075, 0.04, "mk_gunmetal", segs=18, bucket="mech")
    b.sphere((0.90, -0.18, 0.885), 0.042, "mk_accent_red", u_segs=16, v_segs=12)
    b.cylinder((-0.90, -0.18, 0.855), 0.070, 0.035, "mk_gunmetal", segs=18, bucket="mech")
    b.tube((-0.90, -0.18, 0.87), (-0.90, -0.20, 0.99), 0.020, "mk_upholstery", segs=14, bucket="smooth")

    # 4. Sculpted curved rear monitor bridge holding 3 Tier-3 hooded recessed MFD displays (Z <= 1.494)!
    b.chamfer_box((0.0, 0.28, 1.00), (1.92, 0.14, 0.34), cut=0.04, mat="mk_gunmetal", bucket="plate")
    t3.add_rivet_seam_strip(
        b, (-0.90, 0.355, 1.00), (0.90, 0.355, 1.00), width=0.046, thick=0.010, pitch=0.14,
        up=(0.0, 1.0, 0.0), strip_mat="frame",
    )
    screen_specs = [
        (-0.68, 0.16, 1.18, 0.62, 0.44, math.radians(-18.0), "nav_starchart"),
        ( 0.00, 0.22, 1.20, 0.70, 0.48, 0.0,                 "military_radar"),
        (+0.68, 0.16, 1.18, 0.62, 0.44, math.radians(+18.0), "hull_diag"),
    ]
    for sx, sy, sz, sw, sh, yaw, tile in screen_specs:
        b.push_xform(Matrix.Translation(Vector((sx, sy, sz))) @ Matrix.Rotation(yaw, 4, "Z"))
        t3.add_recessed_mfd_bezel_screen(
            b, center=(0.0, 0.0, 0.0), width=sw + 0.06, height=sh + 0.06, depth=0.080,
            tile=tile, hood_depth=0.055, rot=(math.radians(-10.0), 0.0, 0.0),
            bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_cyan",
        )
        b.tube((0.0, 0.08, -0.04), (0.0, 0.18, -0.18), 0.032, "mk_steel_frame", segs=12, bucket="smooth")
        b.pop_xform()

    # 5. Twin Tier-3 braided data umbilical cable looms sweeping cleanly down rear spine (Y <= 0.551)
    for ux in (-0.18, 0.18):
        t3.add_braided_hose_loom(
            b, p0=(ux, 0.36, 0.96), p1=(ux, 0.51, 0.72), p2=(ux, 0.51, 0.30), p3=(ux, 0.40, 0.08),
            radius=0.018, strands=2, segs=18, ring_segs=10, n_clamps=2, hose_mat="rubber", braid_mat="gunmetal",
        )


def build_mk_int_ergo_chair(b: MicroBuilder) -> None:
    """Tier-3 AAA sculpted ergonomic aerospace swivel chair (0.73x0.67x1.24m, Z=0..1.24) w/ tufted cushions, gas-lift piston & ribbed casters."""
    # 1. 5-star sculpted ribbed cast-aluminum spider base w/ gusset webs & precision twin-wheel casters (Z=0.0!)
    hub_z = 0.14
    b.cylinder((0.0, 0.0, hub_z), 0.068, 0.11, "mk_gunmetal", segs=24, bucket="smooth")
    b.ring((0.0, 0.0, hub_z + 0.056), 0.072, 0.042, 0.016, "mk_chrome", segs=24, bucket="fine")
    for i in range(5):
        a = 2.0 * math.pi * i / 5.0 + math.pi * 0.1
        ca, sa = math.cos(a), math.sin(a)
        leg_pts = [
            Vector((ca * 0.05, sa * 0.05, hub_z + 0.02)),
            Vector((ca * 0.18, sa * 0.18, hub_z - 0.01)),
            Vector((ca * 0.33, sa * 0.33, 0.075)),
        ]
        b.sweep_polyline(leg_pts, radius=0.022, ring_segs=14, mat="mk_armor_hull", bucket="smooth")
        # Upper machined reinforcement rib & end-cap collar on each spider leg
        b.beam((ca * 0.065, sa * 0.065, hub_z + 0.034), (ca * 0.31, sa * 0.31, 0.088), 0.014, 0.016, "mk_gunmetal", bucket="fine")
        cx, cy = ca * 0.33, sa * 0.33
        b.cylinder((cx, cy, 0.062), 0.022, 0.026, "mk_gunmetal", segs=14, bucket="fine")
        b.cylinder((cx, cy, 0.046), 0.014, 0.032, "mk_chrome", segs=12, bucket="smooth")
        # Molded caster hood shroud + twin-wheel rubber tires & chrome hubcaps resting cleanly at Z=0.0!
        b.chamfer_box((cx, cy, 0.044), (0.048, 0.056, 0.028), cut=0.008, mat="mk_gunmetal", bucket="fine", rot=(0.0, 0.0, a))
        for off in (-0.016, 0.016):
            wx = cx - sa * off
            wy = cy + ca * off
            b.cylinder((wx, wy, 0.030), 0.030, 0.015, "mk_steel_dark", segs=18, bucket="smooth", rot=(math.pi * 0.5, 0.0, a))
            b.ring((wx, wy, 0.030), 0.024, 0.014, 0.016, "mk_gunmetal", segs=16, bucket="fine", rot=(math.pi * 0.5, 0.0, a))
            b.cylinder((wx, wy, 0.030), 0.011, 0.020, "mk_chrome", segs=14, bucket="fine", rot=(math.pi * 0.5, 0.0, a))

    # 2. Tier-3 telescoping chrome pneumatic gas-lift column + synchro-tilt under-seat mechanism & tension knob!
    t3.add_telescoping_hydraulic_piston(
        b, p0=(0.0, 0.0, 0.11), p1=(0.0, 0.0, 0.44), barrel_r=0.036, extend_frac=0.45, stages=2,
        barrel_mat="dark", collar_mat="gunmetal", rod_mat="chrome", seal_mat="rubber",
    )
    b.chamfer_box((0.0, 0.02, 0.45), (0.24, 0.28, 0.085), cut=0.025, mat="mk_gunmetal", bucket="mech")
    # Forward tilt-tension knurled adjustment dial knob + twin side ergonomic control paddles!
    b.cylinder((0.0, -0.14, 0.42), 0.028, 0.055, "mk_steel_dark", segs=16, bucket="fine", rot=(math.radians(65.0), 0.0, 0.0))
    b.ring((0.0, -0.16, 0.41), 0.030, 0.020, 0.014, "mk_chrome", segs=16, bucket="fine", rot=(math.radians(65.0), 0.0, 0.0))
    for sx_p in (-1.0, 1.0):
        b.tube((sx_p * 0.10, 0.0, 0.45), (sx_p * 0.24, -0.02, 0.44), 0.008, "mk_chrome", segs=10, bucket="smooth")
        b.chamfer_box((sx_p * 0.26, -0.02, 0.44), (0.075, 0.044, 0.016), cut=0.006, mat="mk_steel_dark", bucket="fine")

    # 3. Tier-3 tufted bolstered seat cushion (EXACT center Z=0.525 -> matches hip_z=0.482!) + sculpted composite pan!
    b.contoured_cushion((0.0, -0.02, 0.495), 0.52, 0.49, 0.045, bolster_h=0.012, curve_y=-0.012, nx=10, ny=10, mat="mk_gunmetal")
    t3.add_tufted_bolster_cushion(
        b, center=(0.0, -0.03, 0.525), width=0.50, depth=0.48, thick=0.068, bolster_h=0.032,
        tufts_x=3, tufts_y=2, cushion_mat="fabric", welt_mat="dark", button_mat="gunmetal",
    )

    # 4. Swept twin-gusset aluminum exo-spine + rear bolted chassis plate + Tier-3 tufted lumbar backrest & headrest!
    spine_pts = [
        Vector((0.0, 0.04, 0.45)),
        Vector((0.0, 0.25, 0.47)),
        Vector((0.0, 0.31, 0.62)),
        Vector((0.0, 0.27, 0.86)),
        Vector((0.0, 0.30, 1.08)),
    ]
    b.sweep_polyline(spine_pts, radius=0.030, ring_segs=16, mat="mk_armor_hull", bucket="smooth")
    for sx_g in (-0.08, 0.08):
        t3.add_gusset_bracket_rib(
            b, center=(sx_g, 0.22, 0.48), length=0.14, height=0.16, thick=0.014, flange_w=0.036,
            lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5), mat="hull", flange_mat="gunmetal",
        )
    # Contoured outer backrest armor shell + rear recessed hex bolt chassis plate + tufted lumbar cushion!
    b.contoured_cushion((0.0, 0.255, 0.82), 0.46, 0.50, 0.040, bolster_h=0.024, curve_y=0.025, nx=10, ny=12,
                        mat="mk_gunmetal", rot=(math.radians(78.0), 0.0, 0.0))
    t3.add_recessed_hex_bolt_plate(
        b, center=(0.0, 0.285, 0.80), width=0.26, height=0.22, thick=0.016, cols=2, rows=2,
        rot=(math.radians(-102.0), 0.0, 0.0), plate_mat="hull", bolt_mat="chrome",
    )
    t3.add_tufted_bolster_cushion(
        b, center=(0.0, 0.222, 0.82), width=0.44, depth=0.48, thick=0.062, bolster_h=0.038,
        tufts_x=3, tufts_y=3, rot=(math.radians(78.0), 0.0, 0.0),
        cushion_mat="fabric", welt_mat="dark", button_mat="gunmetal",
    )
    # Contoured tufted aerospace headrest cushion + chrome twin neck posts w/ machined collars!
    for sx in (-0.065, 0.065):
        b.tube((sx, 0.28, 1.04), (sx, 0.25, 1.12), 0.010, "mk_chrome", segs=12, bucket="smooth")
        b.ring((sx, 0.272, 1.06), 0.018, 0.010, 0.014, "mk_gunmetal", segs=12, bucket="fine")
    t3.add_tufted_bolster_cushion(
        b, center=(0.0, 0.235, 1.155), width=0.28, depth=0.16, thick=0.056, bolster_h=0.018,
        tufts_x=2, tufts_y=1, rot=(math.radians(82.0), 0.0, 0.0),
        cushion_mat="fabric", welt_mat="dark", button_mat="gunmetal",
    )

    # 5. Sculpted swept 4D T-armrests w/ machined height sleeves, adjustment triggers & contoured soft pads!
    for sx in (-1.0, 1.0):
        arm_pts = [
            Vector((sx * 0.14, 0.02, 0.46)),
            Vector((sx * 0.30, 0.02, 0.48)),
            Vector((sx * 0.32, 0.02, 0.68)),
        ]
        b.sweep_polyline(arm_pts, radius=0.018, ring_segs=14, mat="mk_gunmetal", bucket="smooth")
        b.cylinder((sx * 0.315, 0.02, 0.59), 0.024, 0.075, "mk_armor_hull", segs=14, bucket="fine")
        b.chamfer_box((sx * 0.338, 0.02, 0.655), (0.016, 0.048, 0.024), cut=0.004, mat="mk_chrome", bucket="fine")
        b.contoured_cushion((sx * 0.32, -0.02, 0.70), 0.088, 0.28, 0.034, bolster_h=0.004, curve_y=0.008, nx=8, ny=10, mat="mk_upholstery")


def build_mk_int_bulkhead_frame(b: MicroBuilder) -> None:
    """Heavy chamfered octagonal 2.4m x 2.8m interior sliding pressure-door frame (4.0x0.64x3.6m, Z=0..3.6) in OPEN position."""
    W, D, H = 4.0, 0.62, 3.6
    open_w = 2.40  # navigable clear opening width!
    open_h = 2.82  # navigable clear opening height!
    chamf = 0.36

    # Left & right heavy armored door-pocket jamb piers (X = -2.0..-1.20 and +1.20..+2.0)
    for sx in (-1.0, 1.0):
        jx = sx * (open_w * 0.5 + (W - open_w) * 0.25)
        jw = (W - open_w) * 0.5  # 0.80m
        # Outer front & back wall cheeks creating a real deep recessed door pocket between them!
        for sy in (-1.0, 1.0):
            b.chamfer_box((jx, sy * 0.18, H * 0.5), (jw, 0.24, H), cut=0.04, mat="mk_armor_hull", bucket="plate")
        b.box((sx * (W * 0.5 - 0.06), 0.0, H * 0.5), (0.12, D - 0.04, H), "mk_gunmetal", bucket="plate")
        # Inner octagonal jamb armor lining + diagonal corner chamfer haunch blocks!
        b.box((sx * (open_w * 0.5 + 0.04), 0.0, (open_h - chamf) * 0.5), (0.09, D + 0.02, open_h - chamf), "mk_gunmetal", bucket="mech")
        # Upper 45-deg octagonal corner haunch beam
        b.beam((sx * (open_w * 0.5 + 0.02), 0.0, open_h - chamf),
               (sx * (open_w * 0.5 - chamf), 0.0, open_h + 0.02),
               D + 0.04, 0.16, "mk_gunmetal", bucket="plate")
        # Retracted thick blast-door leaf edge visibly tucked inside the pocket (showing open sliding mechanism!)
        b.chamfer_box((sx * (open_w * 0.5 + 0.24), 0.0, open_h * 0.5), (0.48, 0.11, open_h - 0.12), cut=0.03, mat="mk_steel_frame", bucket="mech")
        # Door leading edge rubber pressure gasket & vertical amber caution strip
        b.box((sx * (open_w * 0.5 + 0.02), 0.0, open_h * 0.5), (0.04, 0.13, open_h - 0.22), "mk_hazard_yellow", bucket="fine")
        # Fastener columns on front & back surround cheeks
        for sy in (-1.0, 1.0):
            b.bolt_row((jx, sy * 0.305, 0.32), (jx, sy * 0.305, H - 0.32), 6,
                       rot=(math.pi * 0.5 * (-sy), 0.0, 0.0), radius=0.016, mat="mk_chrome")

    # Massive overhead linear rail header & hydraulic sliding-door drive housing (Z = 2.82..3.60)
    b.chamfer_box((0.0, 0.0, (open_h + H) * 0.5), (W, D + 0.04, H - open_h), cut=0.05, mat="mk_armor_hull", bucket="heavy", axis="X")
    # Recessed overhead linear guide track bar + status light bar across top of doorway
    b.box((0.0, 0.0, open_h + 0.06), (open_w + 0.20, 0.16, 0.10), "mk_steel_dark", bucket="mech")
    for sy in (-1.0, 1.0):
        b.box((0.0, sy * 0.335, open_h + 0.18), (1.60, 0.024, 0.042), "mk_emissive_cyan", bucket="raw")
        b.atlas_quad((0.0, sy * 0.338, open_h + 0.46), 1.38, 0.36, atlas="signage", region="airlock_pressurized",
                     facing=("-Y" if sy < 0 else "+Y"))

    # Flush bevelled industrial floor threshold tread plate with recessed sliding-door guide groove!
    b.chamfer_box((0.0, 0.0, 0.018), (open_w + 0.16, D + 0.14, 0.036), cut=0.015, mat="mk_gunmetal", bucket="mech", axis="X")
    b.box((0.0, 0.0, 0.032), (open_w + 0.08, 0.075, 0.018), "mk_steel_dark", bucket="fine")

    # Wall-mounted biometric access pad on right jamb (-Y face) mapped to LCK-08 in ui_screens_atlas.png!
    b.chamfer_box((1.56, -0.32, 1.36), (0.30, 0.075, 0.42), cut=0.025, mat="mk_gunmetal", bucket="mech", axis="Y")
    b.atlas_quad((1.56, -0.362, 1.44), 0.24, 0.17, atlas="ui", region="airlock_status", facing="-Y")
    b.box((1.56, -0.362, 1.24), (0.14, 0.014, 0.08), "mk_emissive_cyan", bucket="raw")
    # Wave 6G Tier-3 overhead sliding door track, jamb keypad terminal (Z=1.12m!), recessed MFD & cheek rivet seams
    t3.add_sliding_door_track_and_seal(
        b, center=(0.0, 0.0, open_h + 0.06), length=open_w + 0.36, track_w=0.18, track_h=0.085, is_overhead=True,
    )
    t3.add_keypad_access_terminal(
        b, center=(1.56, -0.31, 1.12), width=0.18, height=0.26, depth=0.045,
    )
    t3.add_recessed_mfd_bezel_screen(
        b, center=(-1.56, -0.30, 1.44), width=0.34, height=0.26, depth=0.052,
        tile="airlock_status", hood_depth=0.032,
    )
    for sx in (-1.0, 1.0):
        t3.add_rivet_seam_strip(
            b, (sx * 1.60, -0.302, 0.36), (sx * 1.60, -0.302, H - 0.36), width=0.044, thick=0.008,
            pitch=0.20, up=(0.0, -1.0, 0.0), strip_mat="frame",
        )
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx * 1.56, -0.302, 3.22), width=0.36, height=0.30, thick=0.014, cols=2, rows=2,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome",
        )


def build_mk_int_wall_cabinet(b: MicroBuilder) -> None:
    """Tier-3 AAA modular equipment/tool/medkit locker bay (1.70x0.66x2.31m, Z=0..2.31, front -Y) w/ HVAC louvers, knuckle hinges, flush latches & recessed drawers."""
    W, D, H = 1.66, 0.56, 2.26
    # 1. Heavy chamfered outer cabinet chassis + recessed toe-kick plinth + side rivet seams & anchor plates (Z=0.0!)
    b.chamfer_box((0.0, 0.02, 0.07), (W - 0.08, D - 0.08, 0.14), cut=0.03, mat="mk_steel_dark", bucket="mech")
    b.chamfer_box((0.0, 0.0, H * 0.5 + 0.06), (W, D, H - 0.12), cut=0.05, mat="mk_gunmetal", bucket="plate")
    b.chamfer_box((0.0, -0.02, H + 0.01), (W + 0.04, D + 0.06, 0.09), cut=0.025, mat="mk_armor_hull", bucket="plate", axis="X")
    for sx in (-1.0, 1.0):
        t3.add_rivet_seam_strip(
            b, (sx * (W * 0.5 + 0.002), -0.14, 0.20), (sx * (W * 0.5 + 0.002), -0.14, H - 0.12),
            width=0.048, thick=0.010, pitch=0.14, up=(sx, 0.0, 0.0), strip_mat="frame",
        )
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx * (W * 0.5 + 0.002), 0.08, 0.48), width=0.28, height=0.34, thick=0.016,
            cols=2, rows=2, rot=(0.0, sx * math.pi * 0.5, 0.0), plate_mat="hull", bolt_mat="chrome",
        )
    t3.add_cable_gland_junction_box(
        b, center=(W * 0.5 - 0.02, 0.06, 1.72), width=0.24, height=0.22, depth=0.065, glands_bottom=2, glands_side=0,
        rot=(0.0, 0.0, math.pi * 0.5),
    )

    # 2. Twin tall upper Tier-3 louvered equipment locker doors (Z=0.86..2.12) w/ barrel hinges, compression latches & keypad!
    for sx in (-1.0, 1.0):
        dx = sx * 0.39
        b.chamfer_box((dx, -D * 0.5 - 0.015, 1.49), (0.74, 0.055, 1.24), cut=0.03, mat="mk_interior_wall", bucket="plate", axis="Y")
        # Upper and lower Tier-3 recessed aerodynamic ventilation louver grilles in each locker door
        t3.add_angled_louver_vent_grille(
            b, center=(dx, -D * 0.5 - 0.030, 1.90), width=0.56, height=0.24, depth=0.044, blade_count=6, angle_deg=26.0,
        )
        t3.add_angled_louver_vent_grille(
            b, center=(dx, -D * 0.5 - 0.030, 1.08), width=0.56, height=0.24, depth=0.044, blade_count=6, angle_deg=26.0,
        )
        # Heavy knuckle barrel hinges along outer door edges
        for hz in (1.12, 1.88):
            t3.add_hinge_knuckle_pin(
                b, center=(sx * 0.77, -D * 0.5 - 0.030, hz), length=0.18, leaf_w=0.052, leaf_t=0.012, knuckle_r=0.015,
                knuckles=5,
            )
        # Flush aerospace compression paddle latch + machined chrome pull bar
        hx = dx - sx * 0.24
        t3.add_compression_latch_handle(
            b, center=(hx, -D * 0.5 - 0.042, 1.49), width=0.12, height=0.20, depth=0.034,
            paddle_mat="accent_red" if sx < 0 else "accent_blue",
        )
        b.tube((hx - sx * 0.09, -D * 0.5 - 0.075, 1.36), (hx - sx * 0.09, -D * 0.5 - 0.075, 1.62), 0.012, "mk_chrome", segs=12, bucket="smooth")
        for hz in (1.36, 1.62):
            b.tube((hx - sx * 0.09, -D * 0.5 - 0.035, hz), (hx - sx * 0.09, -D * 0.5 - 0.075, hz), 0.010, "mk_gunmetal", segs=10, bucket="smooth")
        # Accent medkit/equipment color band + status LED indicator pill
        b.box((dx + sx * 0.06, -D * 0.5 - 0.044, 1.49), (0.32, 0.014, 0.075),
              "mk_accent_red" if sx < 0 else "mk_accent_blue", bucket="fine")
        b.box((dx - sx * 0.24, -D * 0.5 - 0.045, 2.05), (0.08, 0.014, 0.022), "mk_emissive_cyan", bucket="raw")
    # Biometric keypad security lock terminal mounted on right locker door center-upper bay
    t3.add_keypad_access_terminal(
        b, center=(0.48, -D * 0.5 - 0.042, 1.50), width=0.14, height=0.22, depth=0.038,
    )

    # 3. 3 wide lower Tier-3 pull-out heavy industrial tool drawers (Z=0.18..0.82) w/ shadow reveals & bar pulls!
    for iz in range(3):
        dz = 0.28 + iz * 0.21
        t3.add_recessed_drawer_pull_front(
            b, center=(0.0, -D * 0.5 - 0.022, dz), width=W - 0.14, height=0.185, thick=0.034,
            front_mat="hull", recess_mat="dark", pull_mat="chrome", trim_mat="gunmetal",
        )

    # 4. Top recessed status strip & crisp stenciled compartment identification plate
    b.box((0.0, -D * 0.5 - 0.04, H + 0.01), (0.86, 0.018, 0.026), "mk_emissive_warm", bucket="raw")
    b.atlas_quad((-0.39, -D * 0.5 - 0.048, 1.66), 0.44, 0.14, atlas="signage", region="hydro_dome_a", facing="-Y")


def build_mk_int_pipe_chase_bay(b: MicroBuilder) -> None:
    """Recessed wall-mounted industrial plumbing/life-support chase bay (2.05x0.54x3.05m, Z=0..3.05, front -Y) w/ guard bars."""
    W, D, H = 2.02, 0.52, 3.02
    cz = H * 0.5
    # Chamfered recessed alcove surround frame (4 walls + dark mechanical backplate)
    b.box((0.0, D * 0.40, cz), (W - 0.16, 0.08, H - 0.16), "mk_steel_dark", bucket="plate")
    for sz in (0.09, H - 0.09):
        b.chamfer_box((0.0, 0.0, sz), (W, D, 0.18), cut=0.035, mat="mk_armor_hull", bucket="plate", axis="X")
    for sx in (-W * 0.5 + 0.09, W * 0.5 - 0.09):
        b.chamfer_box((sx, 0.0, cz), (0.18, D, H - 0.30), cut=0.035, mat="mk_gunmetal", bucket="plate")
        b.bolt_row((sx, -D * 0.5 - 0.005, 0.36), (sx, -D * 0.5 - 0.005, H - 0.36), 6,
                   rot=(math.pi * 0.5, 0.0, 0.0), radius=0.015, mat="mk_chrome")

    # 4 vertical color-coded flanged life-support & coolant pipes inside the alcove!
    chase_pipes = [
        (-0.62, 0.078, "mk_armor_hull"),
        (-0.22, 0.068, "mk_accent_blue"),
        (+0.20, 0.058, "mk_accent_paint"),
        (+0.58, 0.048, "mk_accent_red"),
    ]
    for px, pr, pmat in chase_pipes:
        b.tube((px, 0.08, 0.16), (px, 0.08, H - 0.16), pr, pmat, segs=18, bucket="smooth")
        for fz in (0.68, 1.54, 2.38):
            b.flange_joint((px, 0.08, fz), (0.0, 0.0, 0.0), pr, mat="mk_gunmetal", bolt_count=6)
    # Horizontal cross-over balance manifold at Z=1.54 + twin red shutoff handwheels!
    b.tube((-0.66, 0.02, 1.54), (0.62, 0.02, 1.54), 0.048, "mk_gunmetal", segs=14, bucket="smooth")
    b.handwheel_valve((-0.42, -0.05, 1.54), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.125, mat="mk_accent_red")
    b.handwheel_valve((+0.40, -0.05, 1.54), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.115, mat="mk_accent_red")

    # 3 glowing diagnostic pressure gauges + curved Bezier sensor hoses!
    b.pressure_gauge((-0.62, -0.04, 1.98), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.064, glow_mat="mk_emissive_cyan")
    b.pressure_gauge((-0.22, -0.04, 1.98), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.064, glow_mat="mk_emissive_cyan")
    b.pressure_gauge((+0.20, -0.04, 1.98), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.060, glow_mat="mk_emissive_amber")
    b.bezier_hose(
        (-0.22, 0.04, 1.24), (-0.04, -0.10, 1.04), (0.06, -0.10, 0.84), (0.20, 0.04, 0.72),
        radius=0.018, segs=16, ring_segs=8, mat="mk_upholstery", clamp_mat="mk_chrome", n_clamps=1,
    )
    # Recessed overhead inspection down-light inside alcove top
    b.box((0.0, -0.02, H - 0.19), (1.42, 0.08, 0.025), "mk_emissive_warm", bucket="raw")

    # 5 protective horizontal chrome/steel safety guard bars + clear ballistic inspection rail across the front!
    for iz in range(5):
        gz = 0.44 + iz * 0.54
        b.tube((-W * 0.5 + 0.14, -D * 0.44, gz), (W * 0.5 - 0.14, -D * 0.44, gz), 0.016, "mk_chrome", segs=12, bucket="smooth")
        for sx in (-W * 0.5 + 0.16, W * 0.5 - 0.16):
            b.cylinder((sx, -D * 0.44, gz), 0.028, 0.036, "mk_gunmetal", segs=10, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    # Wave 6G Tier-3 shutoff handwheel valves, braided sensor looms, flow breaker panel, junction box & frame seams
    t3.add_rotary_handwheel_valve(
        b, center=(-0.42, -0.04, 1.54), radius=0.115, spokes=5, stem_h=0.11,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red",
    )
    t3.add_rotary_handwheel_valve(
        b, center=(0.40, -0.04, 1.54), radius=0.110, spokes=5, stem_h=0.11,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red",
    )
    t3.add_braided_hose_loom(
        b, p0=(-0.20, 0.04, 1.24), p1=(-0.02, -0.09, 1.04), p2=(0.06, -0.09, 0.84), p3=(0.20, 0.04, 0.72),
        radius=0.015, strands=2, segs=16, ring_segs=8, n_clamps=2,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, center=(0.56, 0.08, 2.38), width=0.30, height=0.22, depth=0.042, cols=4, rows=2,
        panel_mat="ceramic", guard_mat="accent_red", led_mat="emi_cyan",
    )
    t3.add_cable_gland_junction_box(
        b, center=(-0.56, 0.12, 0.68), width=0.24, height=0.20, depth=0.075, glands_bottom=2, glands_side=1,
    )
    for sx in (-W * 0.5 + 0.09, W * 0.5 - 0.09):
        t3.add_rivet_seam_strip(
            b, (sx, -D * 0.5 - 0.002, 0.30), (sx, -D * 0.5 - 0.002, H - 0.30), width=0.040, thick=0.008,
            pitch=0.18, up=(0.0, -1.0, 0.0), strip_mat="frame",
        )


def build_mk_int_holo_pedestal(b: MicroBuilder) -> None:
    """Sculpted chamfered octagonal holographic tabletop projector plinth (1.88x1.88x1.12m, Z=0..1.12) w/ touchpads & emitter."""
    # Flared heavy octagonal armored base skirt with recessed cyan toe-kick glow strip (Z=0..0.38)
    oct_base = [(math.cos(math.pi / 4 * i + math.pi / 8) * 0.84, math.sin(math.pi / 4 * i + math.pi / 8) * 0.84) for i in range(8)]
    oct_mid = [(math.cos(math.pi / 4 * i + math.pi / 8) * 0.62, math.sin(math.pi / 4 * i + math.pi / 8) * 0.62) for i in range(8)]
    oct_top = [(math.cos(math.pi / 4 * i + math.pi / 8) * 0.94, math.sin(math.pi / 4 * i + math.pi / 8) * 0.94) for i in range(8)]
    b.tapered_prism(oct_base, [(x * 0.96, y * 0.96) for x, y in oct_base], 0.0, 0.09, mat="mk_steel_dark", bucket="heavy")
    b.ring((0.0, 0.0, 0.095), 0.81, 0.77, 0.022, "mk_emissive_cyan", segs=8, bucket="raw", rot=(0.0, 0.0, math.pi / 8.0))
    b.tapered_prism(oct_base, oct_mid, 0.11, 0.46, mat="mk_gunmetal", bucket="plate")
    b.tapered_prism(oct_mid, oct_top, 0.46, 0.88, mat="mk_armor_hull", bucket="plate")
    # Heavy chamfered octagonal tactical tabletop rim (Z=0.88..0.98)
    b.ring((0.0, 0.0, 0.93), 0.96, 0.62, 0.11, "mk_gunmetal", segs=8, bucket="plate", rot=(0.0, 0.0, math.pi / 8.0))

    # 8 radial armored structural buttress ribs & cooling vents around the plinth waist
    for i in range(8):
        a = i * math.pi * 0.25
        b.push_xform(Matrix.Rotation(a, 4, "Z"))
        b.beam((0.76, 0.0, 0.14), (0.86, 0.0, 0.88), 0.085, 0.12, "mk_steel_frame", bucket="mech")
        b.hex_bolt((0.83, 0.0, 0.985), radius=0.018, height=0.016, mat="mk_chrome")
        b.pop_xform()

    # 4 angled Tier-3 hooded MFD operator touchscreens around the cardinal sides mapped cleanly to ui_screens_atlas.png!
    pod_tiles = ("nav_starchart", "military_radar", "flight_departures", "reactor_core")
    for i, tile in enumerate(pod_tiles):
        a = i * math.pi * 0.5
        b.push_xform(Matrix.Rotation(a, 4, "Z"))
        t3.add_recessed_mfd_bezel_screen(
            b, center=(0.0, -0.82, 0.96), width=0.56, height=0.30, depth=0.068,
            tile=tile, hood_depth=0.038, rot=(math.radians(-66.0), 0.0, 0.0),
            bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_cyan",
        )
        t3.add_angled_louver_vent_grille(
            b, center=(0.0, -0.71, 0.34), width=0.38, height=0.22, depth=0.045, blade_count=5, angle_deg=26.0,
        )
        b.pop_xform()

    # Deep recessed central holographic optical projector well (Z=0.72..0.98) — 100% OPAQUE Nanite optics (ZERO glass!)
    b.cylinder((0.0, 0.0, 0.78), 0.64, 0.08, "mk_steel_dark", segs=24, bucket="mech")
    # Concentric machined optical emitter rings + glowing cyan laser projection ring!
    b.ring((0.0, 0.0, 0.85), 0.58, 0.50, 0.07, "mk_gunmetal", segs=28, bucket="mech")
    b.ring((0.0, 0.0, 0.87), 0.46, 0.40, 0.05, "mk_emissive_cyan", segs=28, bucket="raw")
    b.ring((0.0, 0.0, 0.86), 0.28, 0.20, 0.08, "mk_chrome", segs=24, bucket="mech")
    t3.add_holo_projector_emitter_lens(
        b, center=(0.0, 0.0, 0.84), radius=0.22, height=0.11,
        housing_mat="gunmetal", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_cyan",
    )
    # 4 angled optical micro-projector lens turrets aimed inward at the holo focal center!
    for i in range(4):
        a = i * math.pi * 0.5 + math.pi * 0.25
        b.push_xform(Matrix.Rotation(a, 4, "Z"))
        b.cylinder((0.46, 0.0, 0.93), 0.055, 0.14, "mk_gunmetal", segs=16, bucket="mech", rot=(0.0, math.radians(-52), 0.0))
        b.cylinder((0.40, 0.0, 0.97), 0.036, 0.02, "mk_emissive_cyan", segs=14, bucket="raw", rot=(0.0, math.radians(-52), 0.0))
        t3.add_cooling_fin_heatsink_block(
            b, center=(0.74, 0.0, 0.54), width=0.24, depth=0.075, height=0.28, fin_count=8,
            rot=(0.0, 0.0, math.pi * 0.5), fin_mat="gunmetal", pipe_mat="accent",
        )
        b.pop_xform()
    # Opaque chamfered projector aperture baffle ring + subtle floating holographic projection rings above table!
    b.ring((0.0, 0.0, 0.945), 0.60, 0.54, 0.018, "mk_chrome", segs=28, bucket="fine")
    b.ring((0.0, 0.0, 1.08), 0.42, 0.40, 0.014, "mk_emissive_cyan", segs=32, bucket="raw")
    b.ring((0.0, 0.0, 1.14), 0.26, 0.245, 0.012, "mk_emissive_amber", segs=28, bucket="raw")


# ===========================================================================
# CANONICAL 50-PART CATALOG REGISTRY
# ===========================================================================
MICRO_CATALOG: list[dict[str, Any]] = [
    # 1. Structural Skeleton & Heavy Trusses (10)
    {"id": "mk_ibeam_column_4m",     "category": "1_structural",       "builder": build_mk_ibeam_column_4m,     "dims": (0.76, 0.76, 4.00), "pivot": "base_center", "desc": "Flanged H-beam structural column w/ stiffeners & bolted base shoe"},
    {"id": "mk_warren_truss_4m",     "category": "1_structural",       "builder": build_mk_warren_truss_4m,     "dims": (4.00, 0.96, 1.16), "pivot": "center",      "desc": "3D triangulated box/Warren steel truss w/ riveted gussets & bolts"},
    {"id": "mk_diag_blast_brace_4m", "category": "1_structural",       "builder": build_mk_diag_blast_brace_4m, "dims": (0.92, 3.30, 3.35), "pivot": "base_clevis", "desc": "Sloped cantilevered blast-support strut w/ lightening holes & clevis"},
    {"id": "mk_gusset_node_cluster", "category": "1_structural",       "builder": build_mk_gusset_node_cluster, "dims": (1.28, 1.28, 1.28), "pivot": "center",      "desc": "Multi-axis riveted steel structural node hub w/ 6 flanged sockets"},
    {"id": "mk_column_collar_band",  "category": "1_structural",       "builder": build_mk_column_collar_band,  "dims": (1.14, 0.98, 0.74), "pivot": "center",      "desc": "Octagonal armored structural clamping collar w/ tension bolts"},
    {"id": "mk_arch_rib_knee_4m",    "category": "1_structural",       "builder": build_mk_arch_rib_knee_4m,    "dims": (2.30, 0.84, 4.10), "pivot": "base_left",   "desc": "Vaulted hangar/corridor arch haunch w/ dual flanges & conduit ports"},
    {"id": "mk_deck_curb_edge_4m",   "category": "1_structural",       "builder": build_mk_deck_curb_edge_4m,   "dims": (4.00, 0.86, 0.48), "pivot": "base_center", "desc": "Armored flight-deck edge bumper curb w/ tie-down cleats & lights"},
    {"id": "mk_catwalk_grate_4m",    "category": "1_structural",       "builder": build_mk_catwalk_grate_4m,    "dims": (4.00, 1.40, 0.96), "pivot": "deck_top",    "desc": "3D perforated industrial steel walkway w/ kickplates & knee braces"},
    {"id": "mk_stair_flight_4m",     "category": "1_structural",       "builder": build_mk_stair_flight_4m,     "dims": (1.44, 3.70, 4.70), "pivot": "base_front",  "desc": "Open-riser aerospace staircase w/ anti-slip treads & twin handrails"},
    {"id": "mk_safety_rail_4m",      "category": "1_structural",       "builder": build_mk_safety_rail_4m,      "dims": (4.06, 0.24, 1.18), "pivot": "base_center", "desc": "Chamfered stanchion railing w/ bolted flanges & guide-light cap"},

    # 2. Armored Envelope & Facade Hardware (10)
    {"id": "mk_armor_panel_4m",      "category": "2_envelope",         "builder": build_mk_armor_panel_4m,      "dims": (4.00, 0.40, 3.60), "pivot": "base_center", "desc": "Layered recessed aerospace armor cladding bay w/ fasteners & latch"},
    {"id": "mk_hvac_louver_bay_4m",  "category": "2_envelope",         "builder": build_mk_hvac_louver_bay_4m,  "dims": (4.00, 0.60, 2.40), "pivot": "base_center", "desc": "Multi-vane angled HVAC intake louver bay w/ actuators & fan core"},
    {"id": "mk_blast_shutter_4m",    "category": "2_envelope",         "builder": build_mk_blast_shutter_4m,    "dims": (4.40, 0.60, 3.20), "pivot": "base_center", "desc": "Segmented armored storm-shutter w/ guide tracks & roller housing"},
    {"id": "mk_aero_shroud_fin_4m",  "category": "2_envelope",         "builder": build_mk_aero_shroud_fin_4m,  "dims": (0.68, 1.48, 4.00), "pivot": "base_root",   "desc": "Swept compound-angled titanium aerodynamic facade fin w/ light spine"},
    {"id": "mk_ballistic_window_4m", "category": "2_envelope",         "builder": build_mk_ballistic_window_4m, "dims": (4.00, 0.74, 2.60), "pivot": "base_center", "desc": "Deep-recessed canted multi-pane reinforced viewport w/ sill louvers"},
    {"id": "mk_maint_balcony_4m",    "category": "2_envelope",         "builder": build_mk_maint_balcony_4m,    "dims": (4.06, 1.68, 3.70), "pivot": "deck_wall",   "desc": "Cantilevered facade maintenance platform w/ hatch & safety-cage ladder"},
    {"id": "mk_ribbed_bulkhead_4m",  "category": "2_envelope",         "builder": build_mk_ribbed_bulkhead_4m,  "dims": (4.00, 0.38, 3.60), "pivot": "base_center", "desc": "Vertical ribbed structural industrial bulkhead w/ riveted patch & tie-bar"},
    {"id": "mk_thermal_tile_array",  "category": "2_envelope",         "builder": build_mk_thermal_tile_array,  "dims": (2.52, 0.28, 2.52), "pivot": "center",      "desc": "Hexagonal ablative ceramic heat-shield tile cluster w/ expansion seams"},
    {"id": "mk_parapet_cap_4m",      "category": "2_envelope",         "builder": build_mk_parapet_cap_4m,      "dims": (4.00, 0.90, 1.22), "pivot": "base_center", "desc": "Sloped armored roof parapet cap w/ scuppers, D-rings & beacon"},
    {"id": "mk_corner_bumper_4m",    "category": "2_envelope",         "builder": build_mk_corner_bumper_4m,    "dims": (1.06, 1.06, 4.00), "pivot": "base_center", "desc": "Heavy chamfered armored corner bumper pier w/ elastomer shock pads"},

    # 3. Sci-Fi Mechanical, Piping & Power (10)
    {"id": "mk_pipe_bundle_4m",      "category": "3_mechanical",       "builder": build_mk_pipe_bundle_4m,      "dims": (4.00, 0.74, 1.08), "pivot": "center",      "desc": "Tri-pipe coolant/fuel manifold w/ flanges, gauges & red handwheel"},
    {"id": "mk_pipe_elbow_manifold", "category": "3_mechanical",       "builder": build_mk_pipe_elbow_manifold, "dims": (1.60, 1.60, 1.22), "pivot": "center",      "desc": "Sculpted 90-deg tri-pipe corner manifold w/ expansion bellows"},
    {"id": "mk_hydraulic_actuator",  "category": "3_mechanical",       "builder": build_mk_hydraulic_actuator,  "dims": (2.86, 0.60, 0.62), "pivot": "center",      "desc": "Heavy hydraulic cylinder w/ glossy chrome rod, clevis yokes & hoses"},
    {"id": "mk_switchgear_box",      "category": "3_mechanical",       "builder": build_mk_switchgear_box,      "dims": (1.46, 0.62, 2.34), "pivot": "base_center", "desc": "Armored electrical switchgear cabinet w/ breakers, stencil & whips"},
    {"id": "mk_radiator_fin_bank",   "category": "3_mechanical",       "builder": build_mk_radiator_fin_bank,   "dims": (3.44, 0.84, 2.24), "pivot": "base_center", "desc": "28-fin thermal heat-rejection radiator w/ glowing heat pipes"},
    {"id": "mk_turbine_exhaust_unit","category": "3_mechanical",       "builder": build_mk_turbine_exhaust_unit,"dims": (2.26, 0.92, 2.26), "pivot": "center",      "desc": "Circular armored exhaust shroud w/ 12-blade turbine impeller & louvers"},
    {"id": "mk_cryo_sphere_cluster", "category": "3_mechanical",       "builder": build_mk_cryo_sphere_cluster, "dims": (3.20, 1.60, 2.42), "pivot": "base_center", "desc": "Twin pressurized cryo spheres in bolted roll-cage w/ valve tree"},
    {"id": "mk_gantry_trolley_hoist","category": "3_mechanical",       "builder": build_mk_gantry_trolley_hoist,"dims": (2.32, 1.32, 2.04), "pivot": "rail_top",    "desc": "Overhead bridge-crane bogie trolley w/ winch drum & forged hook"},
    {"id": "mk_maglock_deck_pit",    "category": "3_mechanical",       "builder": build_mk_maglock_deck_pit,    "dims": (2.64, 2.64, 0.56), "pivot": "deck_flush",  "desc": "Recessed octagonal starship mag-lock pit w/ locking clamp jaws"},
    {"id": "mk_conduit_riser_4m",    "category": "3_mechanical",       "builder": build_mk_conduit_riser_4m,    "dims": (0.98, 0.56, 4.00), "pivot": "base_center", "desc": "Vertical 4-pipe armored conduit spine w/ sagging Bezier cable loops"},

    # 4. Lighting, Sensors & Communications (10)
    {"id": "mk_floodlight_bank",     "category": "4_lighting_sensors", "builder": build_mk_floodlight_bank,     "dims": (1.66, 0.72, 1.18), "pivot": "base_center", "desc": "Pivoted quad-LED flight-deck floodlight array w/ wire cages & fins"},
    {"id": "mk_light_cove_4m",       "category": "4_lighting_sensors", "builder": build_mk_light_cove_4m,       "dims": (4.24, 0.62, 0.40), "pivot": "center",      "desc": "Chamfered architectural recessed light cove w/ 12 louver baffles"},
    {"id": "mk_laser_beacon_arm",    "category": "4_lighting_sensors", "builder": build_mk_laser_beacon_arm,    "dims": (0.46, 3.24, 0.70), "pivot": "wall_mount",  "desc": "Cantilevered docking emitter arm w/ razor-thin laser guide filament"},
    {"id": "mk_phased_radar_panel",  "category": "4_lighting_sensors", "builder": build_mk_phased_radar_panel,  "dims": (2.22, 1.06, 2.04), "pivot": "base_center", "desc": "Angled faceted AESA radar tile w/ 6x4 waveguide matrix & gimbal"},
    {"id": "mk_comms_dish_assembly", "category": "4_lighting_sensors", "builder": build_mk_comms_dish_assembly, "dims": (2.14, 1.98, 2.66), "pivot": "base_center", "desc": "True parabolic high-gain relay dish w/ tripod feed-horn & servo"},
    {"id": "mk_sensor_mast_tall",    "category": "4_lighting_sensors", "builder": build_mk_sensor_mast_tall,    "dims": (1.16, 1.16, 4.02), "pivot": "base_center", "desc": "Tapered aerospace telemetry mast w/ dipoles, anemometer & strobe"},
    {"id": "mk_holo_sign_housing",   "category": "4_lighting_sensors", "builder": build_mk_holo_sign_housing,   "dims": (2.52, 0.50, 1.18), "pivot": "center",      "desc": "Cantilevered armored signage housing wired to scifi_signage_atlas"},
    {"id": "mk_deck_strobe_bollard", "category": "4_lighting_sensors", "builder": build_mk_deck_strobe_bollard, "dims": (0.52, 0.52, 1.08), "pivot": "base_center", "desc": "Heavy chamfered apron guidance bollard w/ 360-deg caged strobe"},
    {"id": "mk_taxiway_guide_strip", "category": "4_lighting_sensors", "builder": build_mk_taxiway_guide_strip, "dims": (2.22, 0.58, 0.15), "pivot": "base_center", "desc": "Flush drive-over runway alignment light bar w/ armored side ramps"},
    {"id": "mk_pendant_cage_lamp",   "category": "4_lighting_sensors", "builder": build_mk_pendant_cage_lamp,   "dims": (0.60, 0.60, 1.38), "pivot": "ceiling_top", "desc": "Suspended industrial ceiling pendant w/ reflector & 8-rib wire cage"},

    # 5. Navigable Interior & Tactical Hardware (10)
    {"id": "mk_int_seam_rib_pillar", "category": "5_interior",         "builder": build_mk_int_seam_rib_pillar, "dims": (0.56, 0.54, 3.60), "pivot": "base_center", "desc": "Epic-guide 3.6m joint-covering interior rib pillar w/ light channel"},
    {"id": "mk_int_access_hatch",    "category": "5_interior",         "builder": build_mk_int_access_hatch,    "dims": (1.16, 0.28, 1.56), "pivot": "base_center", "desc": "Recessed bulkhead maintenance hatch w/ barrel hinges & keypad"},
    {"id": "mk_int_ceiling_cassette","category": "5_interior",         "builder": build_mk_int_ceiling_cassette,"dims": (4.00, 4.00, 0.44), "pivot": "ceiling_bot", "desc": "2x2 acoustic-ribbed coffered ceiling bay w/ coves & cable tray"},
    {"id": "mk_int_grate_trench_4m", "category": "5_interior",         "builder": build_mk_int_grate_trench_4m, "dims": (4.00, 1.20, 0.38), "pivot": "deck_top",    "desc": "Walkable 3D steel-grate floor trench revealing glowing sub-pipes"},
    {"id": "mk_int_tactical_console","category": "5_interior",         "builder": build_mk_int_tactical_console,"dims": (2.26, 1.12, 1.48), "pivot": "base_center", "desc": "Sculpted tri-screen workstation desk wired to ui_screens_atlas"},
    {"id": "mk_int_ergo_chair",      "category": "5_interior",         "builder": build_mk_int_ergo_chair,      "dims": (0.74, 0.74, 1.22), "pivot": "base_center", "desc": "Sculpted ergonomic matte-upholstery swivel chair w/ 5-star casters"},
    {"id": "mk_int_bulkhead_frame",  "category": "5_interior",         "builder": build_mk_int_bulkhead_frame,  "dims": (4.00, 0.76, 3.60), "pivot": "base_center", "desc": "Open octagonal 2.4x2.8m sliding pressure-door frame w/ biometric pad"},
    {"id": "mk_int_wall_cabinet",    "category": "5_interior",         "builder": build_mk_int_wall_cabinet,    "dims": (1.70, 0.64, 2.30), "pivot": "base_center", "desc": "Recessed louvered equipment/medkit locker bay w/ tool drawers"},
    {"id": "mk_int_pipe_chase_bay",  "category": "5_interior",         "builder": build_mk_int_pipe_chase_bay,  "dims": (2.04, 0.54, 3.04), "pivot": "base_center", "desc": "Recessed life-support plumbing chase bay w/ valves, gauges & guards"},
    {"id": "mk_int_holo_pedestal",   "category": "5_interior",         "builder": build_mk_int_holo_pedestal,   "dims": (1.94, 1.94, 1.16), "pivot": "base_center", "desc": "Octagonal holographic tabletop projector plinth w/ 4 UI touchpads"},
]

MICRO_CATALOG_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in MICRO_CATALOG}


# ===========================================================================
# REUSABLE `MicroAssembler` API (Mesh Cache, Stamping, Overrides & GLB Export)
# ===========================================================================

def _mesh_tri_count(mesh: bpy.types.Mesh) -> int:
    mesh.calc_loop_triangles()
    return len(mesh.loop_triangles)


def _mesh_bounds(mesh: bpy.types.Mesh) -> tuple[list[float], list[float]]:
    if not mesh.vertices:
        return ([0.0, 0.0, 0.0], [0.0, 0.0, 0.0])
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    return (
        [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)],
        [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)],
    )


def build_micro_kit_cache(
    theme_mats: dict[str, bpy.types.Material] | None = None,
    *,
    part_ids: list[str] | None = None,
    export_dir: str | None = None,
    verbose: bool = True,
) -> dict[str, bpy.types.Mesh]:
    """Builds and caches all 50 (or selected) Tier-1 micro-subcomponent Mesh datablocks once per Blender run.

    If `export_dir` is provided, exports every micro-part as `<export_dir>/<part_id>.glb`
    and writes `<export_dir>/micro_kit_manifest.json` with exact tri counts, bounds, and slots.
    """
    mats = theme_mats if theme_mats is not None else build_theme_materials("studio")
    targets = MICRO_CATALOG if part_ids is None else [MICRO_CATALOG_BY_ID[pid] for pid in part_ids]

    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    for idx, spec in enumerate(targets, 1):
        pid = spec["id"]
        builder_fn: Callable[[MicroBuilder], None] = spec["builder"]
        mb = MicroBuilder(pid)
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
            print(f"[micro_kit] ({idx:02d}/{len(targets):02d}) {pid:26s} | {tris:6,d} tris | {size[0]:.2f}x{size[1]:.2f}x{size[2]:.2f}m", flush=True)

    if export_dir:
        manifest = {
            "library": "SpaceGame_Tier1_MicroKit",
            "version": "1.0",
            "part_count": len(manifest_parts),
            "total_unique_tris": total_tris,
            "avg_tris_per_part": round(total_tris / max(1, len(manifest_parts)), 1),
            "categories": sorted({p["category"] for p in manifest_parts}),
            "parts": manifest_parts,
        }
        mpath = os.path.join(export_dir, "micro_kit_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(f"[micro_kit] Manifest written: {mpath} ({len(manifest_parts)} parts, {total_tris:,d} total unique tris)", flush=True)

    return cache


def stamp(
    cache: dict[str, bpy.types.Mesh],
    part_id: str,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
    collection: bpy.types.Collection | None = None,
    mat_overrides: dict[str, bpy.types.Material] | None = None,
    *,
    name: str | None = None,
    rot_deg: tuple[float, float, float] | None = None,
) -> bpy.types.Object:
    """Stamps an instanced Mesh Object from `cache` with optional per-object material overrides.

    Uses true mesh-datablock instancing (`Object.data = cache[part_id]`), so stamping 80
    hyper-detailed micro-subcomponents into a 16m Tier-2 module uses near-zero extra RAM
    while supporting planet Climate x Wealth x Faction material theming via `mat_overrides`!
    """
    mesh = cache[part_id]
    obj = bpy.data.objects.new(name or part_id, mesh)
    obj.location = Vector(loc)
    if rot_deg is not None:
        obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    else:
        obj.rotation_euler = Euler(rot, "XYZ")
    if isinstance(scale, (int, float)):
        obj.scale = Vector((float(scale), float(scale), float(scale)))
    else:
        obj.scale = Vector(scale)

    target_col = collection if collection is not None else bpy.context.scene.collection
    target_col.objects.link(obj)

    if mat_overrides:
        slot_keys = json.loads(mesh.get("mk_slot_keys", "[]"))
        for idx, sk in enumerate(slot_keys):
            if sk in mat_overrides and idx < len(obj.material_slots):
                obj.material_slots[idx].link = "OBJECT"
                obj.material_slots[idx].material = mat_overrides[sk]

    return obj


def stamp_line(
    cache: dict[str, bpy.types.Mesh],
    part_id: str,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    *,
    count: int | None = None,
    step: float | None = None,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_deg: tuple[float, float, float] | None = None,
    scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
    collection: bpy.types.Collection | None = None,
    mat_overrides: dict[str, bpy.types.Material] | None = None,
    include_ends: bool = True,
) -> list[bpy.types.Object]:
    """Stamps a linear array of micro-parts along the 3D segment from `p0` to `p1`."""
    v0, v1 = Vector(p0), Vector(p1)
    dist = (v1 - v0).length
    if count is None:
        if step is not None and step > 1e-4:
            count = max(1, int(round(dist / step)) + (1 if include_ends else 0))
        else:
            count = 2
    objs: list[bpy.types.Object] = []
    for i in range(max(1, count)):
        if count == 1:
            t = 0.5
        elif include_ends:
            t = i / (count - 1)
        else:
            t = (i + 0.5) / count
        pos = v0.lerp(v1, t)
        objs.append(
            stamp(
                cache, part_id, loc=tuple(pos), rot=rot, rot_deg=rot_deg,
                scale=scale, collection=collection, mat_overrides=mat_overrides,
            )
        )
    return objs


def stamp_grid(
    cache: dict[str, bpy.types.Mesh],
    part_id: str,
    origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    *,
    nx: int = 1,
    ny: int = 1,
    nz: int = 1,
    dx: float = 4.0,
    dy: float = 4.0,
    dz: float = 3.6,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_deg: tuple[float, float, float] | None = None,
    scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
    collection: bpy.types.Collection | None = None,
    mat_overrides: dict[str, bpy.types.Material] | None = None,
    centered: bool = False,
) -> list[bpy.types.Object]:
    """Stamps a 1D/2D/3D modular grid of micro-parts at regular spacing `(dx, dy, dz)`."""
    ox, oy, oz = origin
    if centered:
        ox -= (nx - 1) * dx * 0.5
        oy -= (ny - 1) * dy * 0.5
        oz -= (nz - 1) * dz * 0.5
    objs: list[bpy.types.Object] = []
    for iz in range(nz):
        for iy in range(ny):
            for ix in range(nx):
                loc = (ox + ix * dx, oy + iy * dy, oz + iz * dz)
                objs.append(
                    stamp(
                        cache, part_id, loc=loc, rot=rot, rot_deg=rot_deg,
                        scale=scale, collection=collection, mat_overrides=mat_overrides,
                    )
                )
    return objs


class MicroAssembler:
    """Ergonomic Tier-2 assembly helper wrapping `cache`, `collection`, and `mat_overrides`.

    Tracks every stamped instance and reports exact instance count & total rendered triangles
    so Tier-2 culture builders can assemble 50k-150k tri modules in ~25 lines of clean Python!
    """

    def __init__(
        self,
        cache: dict[str, bpy.types.Mesh],
        collection: bpy.types.Collection | None = None,
        mat_overrides: dict[str, bpy.types.Material] | None = None,
        origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ):
        self.cache = cache
        self.collection = collection if collection is not None else bpy.context.scene.collection
        self.mat_overrides = mat_overrides
        self.origin = Vector(origin)
        self.objects: list[bpy.types.Object] = []

    def _merge_ov(self, ov: dict[str, bpy.types.Material] | None) -> dict[str, bpy.types.Material] | None:
        if not self.mat_overrides and not ov:
            return None
        merged = dict(self.mat_overrides or {})
        if ov:
            merged.update(ov)
        return merged

    def stamp(
        self,
        part_id: str,
        loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
        *,
        rot_deg: tuple[float, float, float] | None = None,
        mat_overrides: dict[str, bpy.types.Material] | None = None,
        name: str | None = None,
    ) -> bpy.types.Object:
        p = self.origin + Vector(loc)
        obj = stamp(
            self.cache, part_id, loc=tuple(p), rot=rot, rot_deg=rot_deg, scale=scale,
            collection=self.collection, mat_overrides=self._merge_ov(mat_overrides), name=name,
        )
        self.objects.append(obj)
        return obj

    def line(
        self,
        part_id: str,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        **kwargs,
    ) -> list[bpy.types.Object]:
        a = tuple(self.origin + Vector(p0))
        b_pt = tuple(self.origin + Vector(p1))
        ov = self._merge_ov(kwargs.pop("mat_overrides", None))
        objs = stamp_line(self.cache, part_id, a, b_pt, collection=self.collection, mat_overrides=ov, **kwargs)
        self.objects.extend(objs)
        return objs

    def grid(
        self,
        part_id: str,
        origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
        **kwargs,
    ) -> list[bpy.types.Object]:
        o = tuple(self.origin + Vector(origin))
        ov = self._merge_ov(kwargs.pop("mat_overrides", None))
        objs = stamp_grid(self.cache, part_id, o, collection=self.collection, mat_overrides=ov, **kwargs)
        self.objects.extend(objs)
        return objs

    def stats(self) -> dict[str, Any]:
        total_tris = 0
        unique_parts: set[str] = set()
        for o in self.objects:
            if o.data:
                total_tris += _mesh_tri_count(o.data)
                unique_parts.add(o.data.name)
        return {
            "instances": len(self.objects),
            "unique_parts": len(unique_parts),
            "total_tris": total_tris,
        }
