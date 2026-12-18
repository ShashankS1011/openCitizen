#!/usr/bin/env python3
"""SpaceGame City Diversity, Walkable Alleys, Transit Hubs & Interiors Kit — Wave 3
(`city_diversity_interiors_kit_w3.py`).

Builds and exports 12 brand-new, 100% unmistakably grounded sci-fi (Andor / Star Wars /
Star Citizen / Mass Effect / Blade Runner) Nanite urban architecture, walkable alleys,
rail/maglev transit hubs & true enterable multi-floor interior modules into
`SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3/`:

  Group A — 6 Contrasting 100% Sci-Fi Neighborhood, Alley, Walkway & Transit Silhouettes:
    1. `cdi3_hillside_terrace_townhomes_24m.glb`      — 24x18x16m Sci-Fi Arden Hillside Terrace Habitats (cantilevered concrete, thermo-cedar slats, solar fins, external stepped terrace stairs)
    2. `cdi3_underworld_noodle_alley_block_24m.glb`   — 24x20x22m Cyberpunk/Star-Wars 2-level covered Conduit Alley heavily kitbashed with `mku_` noodle stalls, neon blades, festoons & fire-escape bridges
    3. `cdi3_skybridge_arcade_galleria_28m.glb`       — 28x20x20m Multi-level futuristic titanium-and-glass terraced shopping arcade w/ broad escalators/stairs & enclosed Z=+8.5m panoramic skybridge
    4. `cdi3_high_society_embassy_pavilion_32m.glb`   — 32x26x26m Monumental Andor/Coruscant High-Society Concord Pavilion (sweeping travertine & Nero Marquina cantilevers, arched brass-glass vault, astrolabe court — ZERO Greek/Roman columns!)
    5. `cdi3_elevated_tram_maglev_transfer_hub_32m.glb` — 32x20x16m Two-level open-air transit hub: street-level articulated tram pavilion (Z=0) + elevated maglev station deck (Z=+7.5m) w/ escalators, stairs, turbolift & `mktr_` rolling stock (ZERO road cars!)
    6. `cdi3_harbor_maritime_guildhouse_28m.glb`      — 28x20x22m Sci-Fi Hydro-Port & Maritime Operations Guild w/ armored marine-titanium hull, cantilevered hydro-crane, coastal control bridge, seawall steps & open hydro-craft drydock bay

  Group B — 6 Brand-New Enterable Multi-Floor Walkable Sci-Fi Gameplay Interiors:
    7.  `cdi3_interior_concord_security_precinct_20m.glb`    — 20x18x9m 2F Concord Security Precinct w/ intake desk, glowing holo sector map table, armory lockers, 2 amber energy-field holding cells & 2F Chief's briefing deck
    8.  `cdi3_interior_blackmarket_smuggler_den_18m.glb`     — 18x16x8m 2F neon-lit underworld hideout entered via half-raised alley roll-shutter, contraband crates, ship-mod bench, holo-ledger, caged lockers & 2F catwalk lookout
    9.  `cdi3_interior_starport_observation_lounge_24m.glb`  — 24x18x10m 2F starport lounge w/ sweeping canted panoramic observation windows, curved lit bar, tiered lounge booths, PRT-03 departure wall & glass sky-balcony
    10. `cdi3_interior_civic_data_archive_library_22m.glb`   — 22x18x11m Sunlit 2F sci-fi Holographic Data Archive w/ soaring glowing optical-crystal shelving monoliths, holo-study carrels, central archivist desk & 360° cantilevered mezzanine
    11. `cdi3_interior_corner_cafe_bakery_16m.glb`           — 16x14x8m Inviting futuristic Coruscant Corner Cafe & Synth-Patisserie w/ cantilevered champagne-bronze corner canopy, outdoor bistro patio, curved espresso/stasis-pastry bar, booths & 2F reading loft
    12. `cdi3_interior_walkin_apartment_block_18m.glb`       — 18x16x9m Enterable 2F Hab-Suite Residential Block w/ concierge lobby, parcel lockers, olive tree & wide stair to 2F hallway opening cleanly into TWO fully furnished walkable sci-fi apartments w/ exterior sky-balconies!

All Permanent Manmade Design Laws enforced 100%:
  - 100% world-aligned dual-scale CC0 scanned PBR (`SourceAssets/pbr_library/`) + beveled panel seams
  - ZERO `dark_metal` (diamond-plate) bleed anywhere (strictly asserted!)
  - ZERO helicopter 'H' markings, ZERO road cars/hovercars, ZERO 2024 shipping containers, ZERO Greek/Roman temples or 1920s red-brick Earth factories
  - Brand-new 2K `SourceAssets/pbr_library/ui_decals/urban_storefront_signage_atlas.png` on solid metallic backing plates (plus automatic remapping of industrial signs inside kitbashed Tier-1 props!)
  - `WALL_T = 0.34 m >= 0.28 m` opaque shells + `-4.0 m` foundation skirts
  - Real open walkable portals (`>= 2.6 x 3.0 m`) & walkable stairs/escalators (`>= 2.0 m` wide)

Usage (ALWAYS run on live AWS NVIDIA L4 GPU — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/city_diversity_interiors_kit_w3.py \\
      --sync-in SourceAssets/pbr_library/ui_decals \\
      --sync-out SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from typing import Any, Callable

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
_TOOLS_DIR = os.path.dirname(_PARENT_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)
if _TOOLS_DIR not in sys.path:
    sys.path.insert(0, _TOOLS_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import city_diversity_interiors_kit as cdi  # noqa: E402
from loc_kit import city_diversity_interiors_kit_w2 as cdi2  # noqa: E402
from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import micro_kit_hangar_armory as mkh  # noqa: E402
from loc_kit import micro_kit_high_society as mkhs  # noqa: E402
from loc_kit import micro_kit_living_civic as mkl  # noqa: E402
from loc_kit import micro_kit_transit_systems as mktr  # noqa: E402
from loc_kit import micro_kit_underworld_grunge as mku  # noqa: E402
from loc_kit import micro_kit_variants as mkv  # noqa: E402
from loc_kit import micro_kit_variants_wave2 as mkv2  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

CDI3_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "city_diversity_interiors_kit_w3")
CDI3_UE_FOLDER = "/Game/Art/Modular/CityDiversityInteriorsKitW3"
URBAN_ATLAS_PATH = os.path.join(
    PROJECT, "SourceAssets", "pbr_library", "ui_decals", "urban_storefront_signage_atlas.png"
)

WALL_T = 0.34
FOUNDATION_DEPTH = -4.0


# ---------------------------------------------------------------------------
# Exact Pixel-Accurate UV Lookup for 2048x2048 Urban Storefront Signage Atlas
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
# Unified Bevel & SubD Buckets + Superset Distinct Material Slots (All 9 Micro-Kits + W1 + W2 + W3!)
# ---------------------------------------------------------------------------
CDI3_BUCKETS: dict[str, tuple[float, int, float, int]] = {
    **cdi2.CDI2_BUCKETS,
}

CDI3_EXTRA_SLOTS: list[str] = [
    # Dedicated 2K Urban Storefront Signage Atlas
    "cdi3_urban_signage_plate",
    # Sci-Fi Arden Hillside Terrace Habitats
    "cdi3_composite_concrete",   # Warm poured architectural Andor precast concrete (`concrete_brutalist`)
    "cdi3_cedar_slat_trim",      # Warm satin Pacific-NW thermo-cedar architectural louvers (`weathered_wood`)
    "cdi3_solar_cell_blue",      # Satin dark photovoltaic solar-collector array cells (`painted_steel` + coat)
    # Sci-Fi Hydro-Port & Maritime Operations Guild
    "cdi3_marine_titanium",      # Salt-weathered maritime slate-teal hull armor (`painted_steel`)
    "cdi3_hydro_alloy_dark",     # Heavy dark graphite coastal seawall & crane alloy (`painted_steel`)
    "cdi3_hydro_accent_orange",  # High-vis maritime gantry & rescue safety orange (`painted_steel`)
    # High-Society Concord Embassy Pavilion (Andor/Coruscant Brutalist-Luxury)
    "cdi3_travertine_sci_fi",    # Razor-clean pale monolithic travertine-ceramic (`sandstone_block`)
    "cdi3_nero_marquina",        # Deep honed Nero Marquina dark architectural stone (`adobe_plaster` + coat)
    # Underworld Conduit Alley & Blackmarket Smuggler Den
    "cdi3_underworld_alloy",     # Dark grimy industrial megablock cladding (`painted_steel`)
    "cdi3_underworld_concrete",  # Rain-dampened dark cast brutalist alley pavement (`concrete_brutalist`)
    # Concord Security Precinct
    "cdi3_precinct_ceramic",     # Crisp satin cool pearl-blue Concord interior panels (`interior_plaster` + coat)
    "cdi3_precinct_navy",        # Official Concord Security deep navy armored trim (`painted_steel`)
    # Civic Data Archive Library (Holographic Crystal Atrium)
    "cdi3_archive_walnut",       # Sleek futuristic satin acoustic walnut ribs (`weathered_wood` + coat)
    "cdi3_archive_cream_stone",  # Sunlit honed architectural reading hall terrazzo (`sandstone_block` + coat)
    # Futuristic Corner Cantina-Cafe & Hab-Suite Apartments
    "cdi3_cafe_warm_metal",      # Satin champagne-bronze futuristic cantina-cafe shell (`brushed_titanium`)
    "cdi3_hab_pearl_composite",  # Sleek matte pearl composite residential interior (`interior_plaster`)
    "cdi3_hab_slate_floor",      # Warm honed basalt/slate composite apartment floor (`concrete_brutalist`)
    # Specialty Sci-Fi Glazing & Practical Emissives
    "cdi3_glass_tinted_sky",     # Shadow-transparent futuristic sapphire-cyan skybridge & observation glass
    "cdi3_glass_energy_amber",   # Translucent glowing amber containment energy-field shader (holding cells!)
    "cdi3_emi_neon_pink",        # Vivid cyberpunk underworld magenta-pink neon
    "cdi3_emi_neon_red",         # Glowing underworld ramen-bar crimson neon
    "cdi3_emi_cell_amber",       # Bright tactical amber holding-cell energy emitter bar
    "cdi3_emi_holo_crystal",     # Luminous golden-cyan optical data-crystal stack glow
    "cdi3_emi_solar_cyan",       # Crisp aerospace transit & skybridge cyan guide strip
]

_ALL_RAW_W3_SLOTS: list[str] = (
    list(cdi2.CDI2_SLOTS)
    + list(mku.EXTRA_UNDERWORLD_SLOTS)
    + list(mkhs.EXTRA_HIGH_SOCIETY_SLOTS)
    + list(mktr.EXTRA_TRANSIT_SLOTS)
    + CDI3_EXTRA_SLOTS
)
CDI3_SLOTS: list[str] = list(dict.fromkeys(_ALL_RAW_W3_SLOTS))
CDI3_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(CDI3_SLOTS)}


def _make_energy_field_material(name: str, rgb=(1.00, 0.54, 0.08), strength: float = 4.6) -> bpy.types.Material:
    """Translucent glowing sci-fi containment energy-field shader (visible amber bars with clear sightline!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_f = nt.nodes.new("ShaderNodeMixShader")
    lp = nt.nodes.new("ShaderNodeLightPath")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.00, 0.84, 0.52, 1.0)
    emi = nt.nodes.new("ShaderNodeEmission")
    emi.inputs["Color"].default_value = (*rgb, 1.0)
    emi.inputs["Strength"].default_value = strength
    mix_f.inputs["Fac"].default_value = 0.56
    nt.links.new(transp.outputs["BSDF"], mix_f.inputs[1])
    nt.links.new(emi.outputs["Emission"], mix_f.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_f.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    mat.use_fake_user = True
    return mat


def build_cdi3_materials(*, twilight: bool = False) -> dict[str, bpy.types.Material]:
    """Builds all ~190 strictly distinct scanned-PBR materials across Wave 3 + W2 + W1 + ALL 9 micro_kits.
    ZERO `dark_metal` bleed anywhere; every slot has a unique bpy.types.Material datablock."""
    suf = "_Tw" if twilight else "_Day"
    emi_m = 1.65 if twilight else 1.0
    pfx = f"CDI3{suf}"

    mats: dict[str, bpy.types.Material] = {}

    # 1. Distinct clones of Wave 2 + Wave 1 + original 6 micro-kits + 3 brand-new micro-kits!
    src_cdi2 = cdi2.build_cdi2_materials(twilight=twilight)
    src_mku = mku.build_theme_materials("underworld_alley")
    src_mkhs = mkhs.build_theme_materials("concord_capitol")
    src_mktr = mktr.build_theme_materials("concord_transit")

    for k in cdi2.CDI2_SLOTS:
        mats[k] = cdi._clone_distinct_mat(src_cdi2[k], f"{pfx}_w2_{k}")
    for k in mku.EXTRA_UNDERWORLD_SLOTS:
        if k not in mats:
            mats[k] = cdi._clone_distinct_mat(src_mku[k], f"{pfx}_mku_{k}")
    for k in mkhs.EXTRA_HIGH_SOCIETY_SLOTS:
        if k not in mats:
            mats[k] = cdi._clone_distinct_mat(src_mkhs[k], f"{pfx}_mkhs_{k}")
    for k in mktr.EXTRA_TRANSIT_SLOTS:
        if k not in mats:
            mats[k] = cdi._clone_distinct_mat(src_mktr[k], f"{pfx}_mktr_{k}")

    # Crisp luminous 2K UI, Industrial Signage & NEW Urban Storefront Signage Atlases
    mats["mk_ui_screen"] = mk._make_atlas_material(
        f"{pfx}_UIScreen", mk.UI_ATLAS_PATH,
        emission_strength=3.8 * emi_m, roughness=0.14, base_mult=0.22,
    )
    mats["mk_signage_plate"] = mk._make_atlas_material(
        f"{pfx}_SignagePlate", mk.SIGNAGE_ATLAS_PATH,
        emission_strength=2.4 * emi_m, roughness=0.24, base_mult=0.55,
    )
    if not os.path.isfile(URBAN_ATLAS_PATH):
        raise FileNotFoundError(
            f"Missing 2K urban signage atlas: {URBAN_ATLAS_PATH}. "
            "Run Tools/assets/build_urban_signage_atlas.py and pass --sync-in SourceAssets/pbr_library/ui_decals!"
        )
    mats["cdi3_urban_signage_plate"] = mk._make_atlas_material(
        f"{pfx}_UrbanSignagePlate", URBAN_ATLAS_PATH,
        emission_strength=2.8 * emi_m, roughness=0.20, base_mult=0.58,
    )

    # 2. Brand-New Wave 3 Grounded Sci-Fi World-Aligned Dual-Scale CC0 Scanned PBR Materials (ZERO dark_metal!)
    w3_extra: dict[str, bpy.types.Material] = {
        "cdi3_composite_concrete": cdi._make_cdi_world_pbr(
            f"{pfx}_CompositeConcrete", "concrete_brutalist",
            tint=(0.76, 0.74, 0.70), metallic=0.04, rough_lo=0.42, rough_hi=0.72,
            scan_scale=0.44, bump_strength=0.66, panel_scale=0.22, panel_seam_strength=0.52,
            panel_var=0.055, moss_amount=0.06, grime_amount=0.18,
        ),
        "cdi3_cedar_slat_trim": cdi._make_cdi_world_pbr(
            f"{pfx}_CedarSlatTrim", "weathered_wood",
            tint=(0.64, 0.42, 0.24), metallic=0.0, rough_lo=0.38, rough_hi=0.64,
            scan_scale=0.88, bump_strength=0.62, panel_scale=0.52, panel_seam_strength=0.34,
            panel_var=0.060, moss_amount=0.02, grime_amount=0.12, coat_weight=0.18, coat_rough=0.26,
        ),
        "cdi3_solar_cell_blue": cdi._make_cdi_world_pbr(
            f"{pfx}_SolarCellBlue", "painted_steel",
            tint=(0.06, 0.14, 0.28), metallic=0.62, rough_lo=0.12, rough_hi=0.28,
            scan_scale=0.85, bump_strength=0.22, panel_scale=0.64, panel_seam_strength=0.58,
            panel_var=0.032, moss_amount=0.0, grime_amount=0.06, coat_weight=0.55, coat_rough=0.08,
        ),
        "cdi3_marine_titanium": cdi._make_cdi_world_pbr(
            f"{pfx}_MarineTitanium", "painted_steel",
            tint=(0.30, 0.42, 0.48), metallic=0.58, rough_lo=0.34, rough_hi=0.62,
            scan_scale=0.58, bump_strength=0.72, panel_scale=0.24, panel_seam_strength=0.54,
            panel_var=0.068, moss_amount=0.05, grime_amount=0.32,
        ),
        "cdi3_hydro_alloy_dark": cdi._make_cdi_world_pbr(
            f"{pfx}_HydroAlloyDark", "painted_steel",
            tint=(0.18, 0.21, 0.24), metallic=0.68, rough_lo=0.32, rough_hi=0.58,
            scan_scale=0.62, bump_strength=0.68, panel_scale=0.28, panel_seam_strength=0.46,
            panel_var=0.052, moss_amount=0.02, grime_amount=0.34,
        ),
        "cdi3_hydro_accent_orange": cdi._make_cdi_world_pbr(
            f"{pfx}_HydroAccentOrange", "painted_steel",
            tint=(0.90, 0.40, 0.10), metallic=0.34, rough_lo=0.32, rough_hi=0.58,
            scan_scale=0.68, bump_strength=0.56, panel_scale=0.32, panel_seam_strength=0.34,
            panel_var=0.048, moss_amount=0.0, grime_amount=0.22,
        ),
        "cdi3_travertine_sci_fi": cdi._make_cdi_world_pbr(
            f"{pfx}_TravertineSciFi", "sandstone_block",
            tint=(0.94, 0.90, 0.82), metallic=0.03, rough_lo=0.26, rough_hi=0.50,
            scan_scale=0.40, bump_strength=0.44, panel_scale=0.18, panel_seam_strength=0.44,
            panel_var=0.042, moss_amount=0.0, grime_amount=0.09, coat_weight=0.20, coat_rough=0.18,
        ),
        "cdi3_nero_marquina": cdi._make_cdi_world_pbr(
            f"{pfx}_NeroMarquina", "adobe_plaster",
            tint=(0.075, 0.082, 0.095), metallic=0.08, rough_lo=0.12, rough_hi=0.28,
            scan_scale=0.42, bump_strength=0.26, panel_scale=0.24, panel_seam_strength=0.34,
            panel_var=0.035, moss_amount=0.0, grime_amount=0.06, coat_weight=0.58, coat_rough=0.08,
        ),
        "cdi3_underworld_alloy": cdi._make_cdi_world_pbr(
            f"{pfx}_UnderworldAlloy", "painted_steel",
            tint=(0.20, 0.22, 0.24), metallic=0.62, rough_lo=0.38, rough_hi=0.72,
            scan_scale=0.62, bump_strength=0.78, panel_scale=0.26, panel_seam_strength=0.56,
            panel_var=0.068, moss_amount=0.02, grime_amount=0.48,
        ),
        "cdi3_underworld_concrete": cdi._make_cdi_world_pbr(
            f"{pfx}_UnderworldConcrete", "concrete_brutalist",
            tint=(0.24, 0.25, 0.27), metallic=0.06, rough_lo=0.24, rough_hi=0.62,
            scan_scale=0.52, bump_strength=0.80, panel_scale=0.32, panel_seam_strength=0.54,
            panel_var=0.072, moss_amount=0.04, grime_amount=0.46, coat_weight=0.26, coat_rough=0.16,
        ),
        "cdi3_precinct_ceramic": cdi._make_cdi_world_pbr(
            f"{pfx}_PrecinctCeramic", "interior_plaster",
            tint=(0.82, 0.87, 0.92), metallic=0.14, rough_lo=0.18, rough_hi=0.36,
            scan_scale=0.54, bump_strength=0.30, panel_scale=0.26, panel_seam_strength=0.48,
            panel_var=0.032, moss_amount=0.0, grime_amount=0.08, coat_weight=0.34, coat_rough=0.14,
        ),
        "cdi3_precinct_navy": cdi._make_cdi_world_pbr(
            f"{pfx}_PrecinctNavy", "painted_steel",
            tint=(0.10, 0.19, 0.34), metallic=0.56, rough_lo=0.22, rough_hi=0.44,
            scan_scale=0.64, bump_strength=0.42, panel_scale=0.28, panel_seam_strength=0.38,
            panel_var=0.032, moss_amount=0.0, grime_amount=0.12, coat_weight=0.24, coat_rough=0.16,
        ),
        "cdi3_archive_walnut": cdi._make_cdi_world_pbr(
            f"{pfx}_ArchiveWalnut", "weathered_wood",
            tint=(0.46, 0.28, 0.16), metallic=0.02, rough_lo=0.24, rough_hi=0.46,
            scan_scale=0.86, bump_strength=0.44, panel_scale=0.46, panel_seam_strength=0.30,
            panel_var=0.045, moss_amount=0.0, grime_amount=0.08, coat_weight=0.32, coat_rough=0.18,
        ),
        "cdi3_archive_cream_stone": cdi._make_cdi_world_pbr(
            f"{pfx}_ArchiveCreamStone", "sandstone_block",
            tint=(0.90, 0.86, 0.78), metallic=0.04, rough_lo=0.18, rough_hi=0.38,
            scan_scale=0.46, bump_strength=0.36, panel_scale=0.32, panel_seam_strength=0.38,
            panel_var=0.036, moss_amount=0.0, grime_amount=0.08, coat_weight=0.32, coat_rough=0.14,
        ),
        "cdi3_cafe_warm_metal": cdi._make_cdi_world_pbr(
            f"{pfx}_CafeWarmMetal", "brushed_titanium",
            tint=(0.74, 0.58, 0.42), metallic=0.82, rough_lo=0.20, rough_hi=0.40,
            scan_scale=0.74, bump_strength=0.34, panel_scale=0.30, panel_seam_strength=0.32,
            panel_var=0.032, moss_amount=0.0, grime_amount=0.10, coat_weight=0.20, coat_rough=0.18,
        ),
        "cdi3_hab_pearl_composite": cdi._make_cdi_world_pbr(
            f"{pfx}_HabPearlComposite", "interior_plaster",
            tint=(0.90, 0.89, 0.86), metallic=0.06, rough_lo=0.28, rough_hi=0.50,
            scan_scale=0.56, bump_strength=0.28, panel_scale=0.26, panel_seam_strength=0.36,
            panel_var=0.028, moss_amount=0.0, grime_amount=0.06, coat_weight=0.16, coat_rough=0.22,
        ),
        "cdi3_hab_slate_floor": cdi._make_cdi_world_pbr(
            f"{pfx}_HabSlateFloor", "concrete_brutalist",
            tint=(0.30, 0.31, 0.33), metallic=0.04, rough_lo=0.26, rough_hi=0.48,
            scan_scale=0.54, bump_strength=0.42, panel_scale=0.42, panel_seam_strength=0.38,
            panel_var=0.038, moss_amount=0.0, grime_amount=0.12, coat_weight=0.22, coat_rough=0.18,
        ),
        "cdi3_glass_tinted_sky": cdi._make_clear_glass(
            f"{pfx}_GlassTintedSky", tint=(0.82, 0.94, 1.00), fresnel_lo=0.06, fresnel_hi=0.38,
        ),
        "cdi3_glass_energy_amber": _make_energy_field_material(
            f"{pfx}_GlassEnergyAmber", rgb=(1.00, 0.56, 0.08), strength=5.0 * emi_m,
        ),
        "cdi3_emi_neon_pink": pbr.get_emissive_material(f"{pfx}_EmiNeonPink", (1.00, 0.14, 0.62), strength=10.5 * emi_m),
        "cdi3_emi_neon_red": pbr.get_emissive_material(f"{pfx}_EmiNeonRed", (1.00, 0.20, 0.14), strength=10.0 * emi_m),
        "cdi3_emi_cell_amber": pbr.get_emissive_material(f"{pfx}_EmiCellAmber", (1.00, 0.56, 0.06), strength=9.4 * emi_m),
        "cdi3_emi_holo_crystal": pbr.get_emissive_material(f"{pfx}_EmiHoloCrystal", (0.42, 0.92, 1.00), strength=8.4 * emi_m),
        "cdi3_emi_solar_cyan": pbr.get_emissive_material(f"{pfx}_EmiSolarCyan", (0.16, 0.90, 1.00), strength=8.0 * emi_m),
    }
    mats.update(w3_extra)
    return mats


# ---------------------------------------------------------------------------
# `CityDiversityBuilderW3` — Unified CAD Engine Across ALL 9 Tier-1 Micro-Kits!
# ---------------------------------------------------------------------------
class CityDiversityBuilderW3(
    mkl.LivingCivicMicroBuilder,
    mkf.FrontierMicroBuilder,
    mkh.HangarArmoryBuilder,
    mku.UnderworldMicroBuilder,
    mkhs.HighSocietyMicroBuilder,
    mktr.TransitMicroBuilder,
    mkv2.VariantBuilderW2,
):
    """High-craft 100% grounded sci-fi architectural + walkable multi-floor interior CAD builder
    uniting ALL 9 Tier-1 `micro_kit` libraries (`mk`, `mkl`, `mkf`, `mkh`, `mkv`, `mkv2`,
    `mku`, `mkhs`, `mktr`) + dedicated 2K `urban_storefront_signage_atlas.png`!"""

    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._signage_override: dict[str, tuple[str, str]] | None = None

    def _tag(self, faces, mat: str) -> None:
        idx = CDI3_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def corrugated_sheet(self, *args, **kwargs) -> None:
        if (
            "n_waves" in kwargs
            or "length" in kwargs
            or (isinstance(kwargs.get("mat"), str) and kwargs["mat"].startswith("mku_"))
        ):
            mku.UnderworldMicroBuilder.corrugated_sheet(self, *args, **kwargs)
        elif (
            "ridges" in kwargs
            or "warp" in kwargs
            or "bolts" in kwargs
            or "horizontal" in kwargs
            or (args and isinstance(args[0], (tuple, list)))
        ):
            mkv.VariantBuilder.corrugated_sheet(self, *args, **kwargs)
        else:
            mkf.FrontierMicroBuilder.corrugated_sheet(self, *args, **kwargs)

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
        """Emits crisp UV-mapped quad pointing at ui_screens_atlas, scifi_signage_atlas, OR urban_storefront_signage_atlas!"""
        if self._signage_override and atlas == "signage" and region in self._signage_override:
            atlas, region = self._signage_override[region]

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
            mat = "cdi3_urban_signage_plate"
            uv_rect = get_urban_signage_uv(region)
        else:
            mat = "mk_signage_plate"
            uv_rect = mk.get_signage_uv(region)
        self.atlas_quads.append((pts, mat, uv_rect))

    def include_part(
        self,
        builder_fn: Callable[[Any], None],
        *,
        loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
        keep_box: tuple[tuple[float, float, float], tuple[float, float, float]] | None = None,
        strip_boxes: list[tuple[tuple[float, float, float], tuple[float, float, float], set[str] | None]] | None = None,
        dent_boxes: list[tuple[tuple[float, float, float], tuple[float, float, float], float, int]] | None = None,
        mat_remap: dict[str, str] | None = None,
        signage_override: dict[str, tuple[str, str]] | None = None,
        downgrade_buckets: bool | None = None,
    ) -> None:
        """Safe BMVert-keyed cross-kitbashing from ALL 9 Tier-1 micro-kits with automatic urban signage remapping!"""
        tmp = CityDiversityBuilderW3(f"{self.name}_inc")
        # Default urban safety: never let industrial HANGAR BAY 01 or HYDRO-DOME A bleed into city storefronts!
        merged_override: dict[str, tuple[str, str]] = {
            "hangar_bay_01": ("urban", "optics_cybernetics"),
            "hydro_dome_a": ("urban", "noodle_ramen"),
            "deep_core_bore": ("urban", "blackmarket_salvage"),
        }
        if signage_override:
            merged_override.update(signage_override)
        tmp._signage_override = merged_override
        builder_fn(tmp)

        if keep_box is not None:
            kmin, kmax = keep_box
            for _bname, bm in list(tmp.buckets.items()):
                del_faces = [f for f in bm.faces if not mkv._in_box(f.calc_center_median(), kmin, kmax)]
                if del_faces:
                    bmesh.ops.delete(bm, geom=del_faces, context="FACES")
                    orphan_v = [v for v in bm.verts if not v.link_faces]
                    if orphan_v:
                        bmesh.ops.delete(bm, geom=orphan_v, context="VERTS")
            tmp.atlas_quads = [
                q for q in tmp.atlas_quads
                if mkv._in_box(sum((Vector(p) for p in q[0]), Vector((0, 0, 0))) / len(q[0]), kmin, kmax)
            ]

        if strip_boxes:
            for smin, smax, allowed_mats in strip_boxes:
                allowed_idx = {CDI3_SLOT_IDX[m] for m in allowed_mats if m in CDI3_SLOT_IDX} if allowed_mats else None
                for _bname, bm in list(tmp.buckets.items()):
                    del_faces = []
                    for f in bm.faces:
                        if allowed_idx is not None and f.material_index not in allowed_idx:
                            continue
                        if mkv._in_box(f.calc_center_median(), smin, smax):
                            del_faces.append(f)
                    if del_faces:
                        bmesh.ops.delete(bm, geom=del_faces, context="FACES")
                        orphan_v = [v for v in bm.verts if not v.link_faces]
                        if orphan_v:
                            bmesh.ops.delete(bm, geom=orphan_v, context="VERTS")
                if allowed_mats is None or any(
                    m in allowed_mats for m in ("mk_ui_screen", "mk_signage_plate", "cdi3_urban_signage_plate")
                ):
                    tmp.atlas_quads = [
                        q for q in tmp.atlas_quads
                        if not mkv._in_box(sum((Vector(p) for p in q[0]), Vector((0, 0, 0))) / len(q[0]), smin, smax)
                    ]

        if dent_boxes:
            for dmin, dmax, amp, seed in dent_boxes:
                for bm in tmp.buckets.values():
                    for v in bm.verts:
                        if mkv._in_box(v.co, dmin, dmax):
                            p = v.co
                            w = math.sin(p.x * 3.7 + seed) * math.cos(p.z * 4.3 + seed * 1.7)
                            w2 = math.sin((p.x + p.z) * 6.1 + seed * 0.5)
                            v.co.y += (w * 0.7 + w2 * 0.3) * amp
                            v.co.x += math.sin(p.z * 5.2 + seed) * amp * 0.28
                            v.co.z += math.cos(p.x * 4.8 + seed) * amp * 0.25

        idx_remap: dict[int, int] = {}
        if mat_remap:
            for k, v in mat_remap.items():
                if k in CDI3_SLOT_IDX and v in CDI3_SLOT_IDX:
                    idx_remap[CDI3_SLOT_IDX[k]] = CDI3_SLOT_IDX[v]

        m_local = mkv._trs_matrix(loc, rot_deg, scale)
        m_full = self.xform @ m_local
        min_scale = min(scale) if isinstance(scale, tuple) else float(scale)
        do_downgrade = (min_scale < 0.72) if downgrade_buckets is None else downgrade_buckets

        for bname, bm_src in tmp.buckets.items():
            if len(bm_src.verts) == 0:
                bm_src.free()
                continue
            dst_bucket = mkv._BUCKET_DOWNGRADE.get(bname, bname) if do_downgrade else bname
            bm_dst = self._bm(dst_bucket)
            vmap: dict[bmesh.types.BMVert, bmesh.types.BMVert] = {}
            for v in bm_src.verts:
                vmap[v] = bm_dst.verts.new(m_full @ v.co)
            for f in bm_src.faces:
                try:
                    nf = bm_dst.faces.new([vmap[v] for v in f.verts])
                    nf.material_index = idx_remap.get(f.material_index, f.material_index)
                except ValueError:
                    pass
            bm_src.free()
        tmp.buckets.clear()

        for pts, mat, uv_rect in tmp.atlas_quads:
            new_pts = [tuple(m_full @ Vector(p)) for p in pts]
            new_mat = mat_remap.get(mat, mat) if mat_remap else mat
            self.atlas_quads.append((new_pts, new_mat, uv_rect))
        tmp.atlas_quads.clear()

    # Shared architectural CAD primitives from Wave 1 & Wave 2
    add_foundation_skirt = cdi.CityDiversityBuilder.add_foundation_skirt
    add_paneled_facade = cdi.CityDiversityBuilder.add_paneled_facade
    add_wall_with_openings = cdi.CityDiversityBuilder.add_wall_with_openings
    add_walkable_stair_flight = cdi.CityDiversityBuilder.add_walkable_stair_flight
    add_curved_stair_flight = cdi.CityDiversityBuilder.add_curved_stair_flight
    add_escalator_flight = cdi.CityDiversityBuilder.add_escalator_flight
    add_display_case = cdi.CityDiversityBuilder.add_display_case
    add_window_bay = cdi.CityDiversityBuilder.add_window_bay
    add_opaque_tension_balustrade = cdi.CityDiversityBuilder.add_opaque_tension_balustrade
    cone = cdi2.CityDiversityBuilderW2.cone
    add_lounge_seating_row = cdi2.CityDiversityBuilderW2.add_lounge_seating_row

    def sanitize_opaque_nanite_slots(
        self,
        *,
        remap: dict[str, str] | None = None,
        default_opaque: str = "cdi_slate_titanium",
    ) -> int:
        return cdi.CityDiversityBuilder.sanitize_opaque_nanite_slots(
            self, slot_list=CDI3_SLOTS, slot_idx_map=CDI3_SLOT_IDX,
            remap=remap, default_opaque=default_opaque,
        )

    def add_bar_stool(
        self,
        pos: tuple[float, float, float],
        *,
        seat_mat: str = "mk_upholstery",
        frame_mat: str = "cdi_bronze_louver",
        base_mat: str = "cdi_gunmetal_diagrid",
    ) -> None:
        """Sculpted swivel sci-fi bar/counter stool with custom seat & frame materials."""
        x, y, z = pos
        self.cylinder((x, y, z + 0.025), 0.22, 0.05, base_mat, segs=14, bucket="plate")
        self.cylinder((x, y, z + 0.38), 0.042, 0.70, frame_mat, segs=12, bucket="smooth")
        self.ring((x, y, z + 0.24), 0.19, 0.168, 0.024, frame_mat, segs=16, bucket="fine")
        self.cylinder((x, y, z + 0.74), 0.195, 0.075, frame_mat, segs=16, bucket="plate")
        self.cylinder((x, y, z + 0.79), 0.185, 0.065, seat_mat, segs=16, bucket="smooth")

    def add_planter_hedge(
        self,
        center: tuple[float, float, float],
        sx: float,
        sy: float,
        height: float = 0.60,
        *,
        box_mat: str = "cdi3_travertine_sci_fi",
        trim_mat: str = "cdi3_cafe_warm_metal",
        emi_mat: str | None = "cdi_emi_warm",
    ) -> None:
        """Sleek sci-fi architectural planter box with sculpted organic hedge foliage & uplight strip."""
        x, y, z = center
        self.chamfer_box((x, y, z + height * 0.5), (sx, sy, height), cut=0.05, mat=box_mat, bucket="struct")
        self.box((x, y, z + height + 0.01), (sx + 0.06, sy + 0.06, 0.045), trim_mat, bucket="mech")
        self.box((x, y, z + height - 0.04), (max(0.18, sx - 0.26), max(0.18, sy - 0.26), 0.10), "mkl_soil_mulch", bucket="raw")
        self.chamfer_box((x, y, z + height + 0.20), (max(0.14, sx - 0.32), max(0.14, sy - 0.32), 0.40), cut=0.10, mat="cdi_planter_foliage", bucket="subd1")
        if emi_mat:
            self.box((x, y - sy * 0.505, z + height - 0.08), (sx * 0.76, 0.03, 0.04), emi_mat, bucket="raw")

    def add_tapered_box(
        self,
        center: tuple[float, float, float],
        bot_xy: tuple[float, float],
        top_xy: tuple[float, float],
        height: float,
        *,
        mat: str = "cdi3_composite_concrete",
        bucket: str = "struct",
    ) -> None:
        """Lofted rectangular frustum / battered sci-fi tower or hull prism centered at `center`."""
        cx, cy, cz = center
        bw, bd = bot_xy[0] * 0.5, bot_xy[1] * 0.5
        tw, td = top_xy[0] * 0.5, top_xy[1] * 0.5
        z0, z1 = cz - height * 0.5, cz + height * 0.5
        r0 = [(cx - bw, cy - bd, z0), (cx + bw, cy - bd, z0), (cx + bw, cy + bd, z0), (cx - bw, cy + bd, z0)]
        r1 = [(cx - tw, cy - td, z1), (cx + tw, cy - td, z1), (cx + tw, cy + td, z1), (cx - tw, cy + td, z1)]
        self.loft_rings([r0, r1], mat=mat, bucket=bucket, cap_start=True, cap_end=True)

    def add_backed_sign(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        *,
        atlas: str = "urban",
        region: str = "skybridge_galleria",
        facing: str = "-Y",
        double_sided: bool = False,
        frame_mat: str = "cdi_gunmetal_diagrid",
        emi_mat: str | None = "cdi3_emi_solar_cyan",
        depth: float = 0.14,
        tilt_x: float = 0.0,
    ) -> None:
        """Guaranteed solid metallic housing + outward-facing crisp atlas quad (ZERO floating/flipped signs!)."""
        cx, cy, cz = center
        rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
        self.push_xform(Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Rotation(rot_z, 4, "Z"))
        self.chamfer_box((0.0, 0.0, 0.0), (width + 0.22, depth, height + 0.18), cut=0.04, mat=frame_mat, bucket="mech")
        if emi_mat:
            self.box((0.0, 0.0, -height * 0.5 - 0.10), (width + 0.06, depth + 0.03, 0.04), emi_mat, bucket="raw")
            self.box((0.0, 0.0, +height * 0.5 + 0.10), (width + 0.06, depth + 0.03, 0.032), emi_mat, bucket="raw")
        self.atlas_quad((0.0, -depth * 0.5 - 0.025, 0.0), width, height, atlas=atlas, region=region, facing="-Y", tilt_x=tilt_x)
        if double_sided:
            self.atlas_quad((0.0, +depth * 0.5 + 0.025, 0.0), width, height, atlas=atlas, region=region, facing="+Y", tilt_x=tilt_x)
        self.pop_xform()

    def add_scifi_angled_window(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        *,
        depth: float = 0.42,
        facing: str = "-Y",
        frame_mat: str = "cdi_slate_titanium",
        glass_mat: str | None = "cdi_glass_sapphire",
        emi_mat: str | None = "cdi_emi_warm",
        chamfer: float = 0.28,
        n_mullions: int = 2,
    ) -> None:
        """Signature Star-Wars/Andor chamfered beveled sci-fi viewport window w/ projecting brow hood."""
        cx, cy, cz = center
        rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
        self.push_xform(Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Rotation(rot_z, 4, "Z"))
        hw, hh = width * 0.5, height * 0.5
        # Deep chamfered trapezoidal metal shroud frame
        self.chamfer_box((0.0, -depth * 0.25, +hh + 0.12), (width + 0.36, depth + 0.34, 0.18), cut=0.05, mat=frame_mat, bucket="mech")
        self.chamfer_box((0.0, -depth * 0.18, -hh - 0.10), (width + 0.28, depth + 0.18, 0.16), cut=0.04, mat=frame_mat, bucket="mech")
        for sx in (-1.0, 1.0):
            self.chamfer_box((sx * (hw + 0.10), -depth * 0.15, 0.0), (0.20, depth + 0.16, height + 0.16), cut=0.04, mat=frame_mat, bucket="mech")
            # Signature 45-deg chamfered corner gussets (unmistakably sci-fi!)
            for sz in (-1.0, 1.0):
                self.box(
                    (sx * (hw - chamfer * 0.35), -depth * 0.20, sz * (hh - chamfer * 0.35)),
                    (chamfer * 1.15, depth * 0.72, 0.14),
                    frame_mat, bucket="mech", rot=(0.0, sx * sz * math.radians(45.0), 0.0),
                )
        # Recessed architectural viewport backing (100% opaque dark shadow recess + louver slats when glass_mat is None!)
        if glass_mat:
            self.box((0.0, -0.04, 0.0), (width - 0.08, 0.06, height - 0.08), glass_mat, bucket="raw")
        else:
            self.box((0.0, -0.02, 0.0), (width - 0.08, 0.06, height - 0.08), "cdi_dark_recess", bucket="plate")
            if height >= 1.2:
                n_slats = max(3, int(round(height / 0.48)))
                self.louver_slats((0.0, -0.08, 0.0), width=width - 0.18, height=height - 0.24, depth=0.10, count=n_slats, angle_deg=24.0, mat=frame_mat)
        for i in range(1, n_mullions + 1):
            mx = -hw + width * i / (n_mullions + 1)
            self.box((mx, -0.10, 0.0), (0.065, 0.12, height - 0.08), frame_mat, bucket="mech")
        if emi_mat:
            self.box((0.0, -depth * 0.42, +hh + 0.02), (width - 0.32, 0.04, 0.035), emi_mat, bucket="raw")
        self.pop_xform()

    def add_glass_balustrade_run(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        *,
        height: float = 1.05,
        post_mat: str = "cdi_slate_titanium",
        rail_mat: str = "cdi2_champagne_gold",
        glass_mat: str | None = "cdi_glass_clear",
        emi_mat: str | None = None,
    ) -> None:
        """Sleek architectural railing between any two horizontal points.
        When `glass_mat=None` (Wave 5B Nanite-safe mode), emits 3 taut chrome tension cables (ZERO glass!)."""
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 0.2:
            return
        mid = (v0 + v1) * 0.5
        ang = math.atan2(d.y, d.x)
        self.push_xform(Matrix.Translation(mid) @ Matrix.Rotation(ang, 4, "Z"))
        self.box((0.0, 0.0, 0.05), (L, 0.10, 0.10), post_mat, bucket="mech")
        if glass_mat:
            self.box((0.0, 0.0, height * 0.52), (L - 0.08, 0.032, height - 0.18), glass_mat, bucket="raw")
        else:
            for frac in (0.28, 0.52, 0.76):
                self.tube((-L * 0.5, 0.0, height * frac), (+L * 0.5, 0.0, height * frac), 0.010, "mk_chrome", segs=8, bucket="smooth")
        self.tube((-L * 0.5, 0.0, height), (+L * 0.5, 0.0, height), 0.032, rail_mat, segs=10, bucket="smooth")
        n_posts = max(2, int(round(L / 1.8)) + 1)
        for i in range(n_posts):
            px = -L * 0.5 + L * i / max(1, n_posts - 1)
            self.box((px, 0.0, height * 0.5), (0.055, 0.07, height), post_mat, bucket="mech")
        if emi_mat:
            self.box((0.0, 0.0, 0.11), (L - 0.10, 0.05, 0.025), emi_mat, bucket="raw")
        self.pop_xform()

    def add_holo_crystal_stack(
        self,
        center: tuple[float, float, float],
        length: float = 3.8,
        height: float = 3.6,
        *,
        rot_z_deg: float = 0.0,
        frame_mat: str = "cdi3_archive_walnut",
        trim_mat: str = "mkhs_champagne_brass",
        glow_mat: str = "cdi3_emi_holo_crystal",
    ) -> None:
        """Jedi-Archive / Foundation inspired towering optical data-crystal & holo-folio monolith shelf."""
        self.push_xform(Matrix.Translation(Vector(center)) @ Matrix.Rotation(math.radians(rot_z_deg), 4, "Z"))
        # Heavy bevelled plinth base + sculpted top light cornice
        self.chamfer_box((0.0, 0.0, 0.18), (length + 0.18, 0.92, 0.36), cut=0.05, mat="cdi3_nero_marquina", bucket="plate")
        self.chamfer_box((0.0, 0.0, height - 0.14), (length + 0.24, 0.96, 0.28), cut=0.05, mat=frame_mat, bucket="plate")
        self.box((0.0, 0.0, height + 0.02), (length + 0.08, 0.52, 0.045), "cdi2_emi_gold", bucket="raw")
        # Central dark opaque spine + end chamfered monolith piers
        self.box((0.0, 0.0, height * 0.5), (length - 0.28, 0.14, height - 0.56), "cdi3_nero_marquina", bucket="struct")
        for sx in (-1.0, 1.0):
            self.chamfer_box((sx * (length * 0.5), 0.0, height * 0.5), (0.24, 0.88, height - 0.34), cut=0.04, mat=frame_mat, bucket="plate")
            self.box((sx * (length * 0.5 + 0.125), 0.0, height * 0.52), (0.03, 0.26, height - 0.85), trim_mat, bucket="mech")
            self.box((sx * (length * 0.5 + 0.14), 0.0, height * 0.52), (0.02, 0.07, height - 1.10), glow_mat, bucket="raw")
        # 5 tiers of illuminated optical data-crystal cartridges on BOTH faces!
        n_tiers = 5
        n_bays = max(3, int(round(length / 0.85)))
        for bi in range(1, n_bays):
            bx = -length * 0.5 + length * bi / n_bays
            self.box((bx, 0.0, height * 0.5), (0.055, 0.80, height - 0.56), trim_mat, bucket="mech")
        for ti in range(n_tiers):
            sz = 0.46 + ti * ((height - 0.96) / n_tiers)
            self.box((0.0, 0.0, sz), (length - 0.18, 0.82, 0.055), trim_mat, bucket="mech")
            # Clusters of glowing vertical data-crystal bars & dark obsidian folios on +Y and -Y sides
            for sy in (-1.0, 1.0):
                for ci in range(int(length * 4.5)):
                    cx = -length * 0.44 + ci * (length * 0.88 / max(1, int(length * 4.5) - 1))
                    ch = 0.30 + 0.10 * ((ci * 7 + ti * 3) % 3) / 2.0
                    cmat = glow_mat if ((ci + ti) % 3 == 0) else ("cdi2_emi_gold" if ((ci + ti * 2) % 5 == 0) else "cdi_slate_titanium")
                    self.box((cx, sy * 0.24, sz + 0.04 + ch * 0.5), (0.075, 0.24, ch), cmat, bucket="raw" if "emi" in cmat else "fine")
        self.pop_xform()

    def _build_bucket_obj(self, bucket: str, bm: bmesh.types.BMesh, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for slot_name in CDI3_SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg, subd_lvl = CDI3_BUCKETS[bucket]
        if subd_lvl > 0:
            sub = obj.modifiers.new("Subsurf", "SUBSURF")
            sub.levels = subd_lvl
            sub.render_levels = subd_lvl
            sub.uv_smooth = "PRESERVE_CORNERS"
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

        # World-scale box UV projection (1 m = 0.25 UV) for crisp UE5 + glTF parity
        bm_uv = bmesh.new()
        bm_uv.from_mesh(eval_mesh)
        uv_layer = bm_uv.loops.layers.uv.verify()
        for f in bm_uv.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for lp in f.loops:
                co = lp.vert.co
                if az >= ax and az >= ay:
                    lp[uv_layer].uv = (co.x * 0.25, co.y * 0.25)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * 0.25, co.z * 0.25)
                else:
                    lp[uv_layer].uv = (co.x * 0.25, co.z * 0.25)
        bm_uv.to_mesh(eval_mesh)
        bm_uv.free()

        eval_mesh.polygons.foreach_set("use_smooth", [True] * len(eval_mesh.polygons))
        sharp_deg = angle_deg if b_width == 0.0 else max(angle_deg, 42.0)
        if hasattr(eval_mesh, "set_sharp_from_angle"):
            eval_mesh.set_sharp_from_angle(angle=math.radians(sharp_deg))

        out_obj = bpy.data.objects.new(f"{self.name}_{bucket}", eval_mesh)
        bpy.context.scene.collection.objects.link(out_obj)

        if bucket not in ("raw", "smooth", "subd1", "subd2"):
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
                f.material_index = CDI3_SLOT_IDX[mat]
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_atlas")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in CDI3_SLOTS:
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
            raise RuntimeError(f"CityDiversityBuilderW3 '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()

        joined = bpy.context.view_layer.objects.active
        mesh = joined.data

        # Blender 5.2.1-safe material slot compaction (read indices BEFORE materials.clear()!)
        orig_mat_indices = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", orig_mat_indices)
        used_indices = sorted(set(orig_mat_indices))
        remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
        slot_keys = [CDI3_SLOTS[i] for i in used_indices]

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
# GROUP A — 6 CONTRASTING 100% SCI-FI NEIGHBORHOOD, ALLEY, WALKWAY & TRANSIT SILHOUETTES
# ===========================================================================

# ---------------------------------------------------------------------------
# 1. `cdi3_hillside_terrace_townhomes_24m` (24x18x16m — Sci-Fi Arden Hillside Terrace Habitats)
# ---------------------------------------------------------------------------
def build_cdi3_hillside_terrace_townhomes_24m(b: CityDiversityBuilderW3) -> None:
    """Andor/Chandrila meets New Babbage stepped sci-fi hillside residences: cantilevered poured
    composite-concrete slabs, thermo-cedar privacy slat screens, chamfered panoramic windows,
    inclined photovoltaic roof blades, warm LED soffit coves & external terraced public stairs."""
    b.add_foundation_skirt(24.0, 18.0, mat="cdi_brutalist_concrete", batter=0.50)

    # Full-footprint stepped travertine/basalt arrival plinth (walkable at Z=0!)
    b.box((0.0, 0.0, -0.18), (24.0, 18.0, 0.36), "cdi3_hab_slate_floor", bucket="monolith")
    b.box((0.0, -8.85, 0.04), (23.6, 0.22, 0.08), "cdi_emi_warm", bucket="raw")

    # 3 Staggered Cantilevered Hillside Habitat Tiers rising West -> Center -> East:
    #   Unit A (West):   X in [-11.8, -3.6], H = 8.4 m (2 stories + roof terrace)
    #   Unit B (Center): X in [ -3.8, +4.0], H = 12.2 m (3 stories + solar canopy)
    #   Unit C (East):   X in [ +3.8,+11.8], H = 15.8 m (4 stories + sky-pergola & solar array)
    tiers = [
        {"xc": -7.7, "w": 8.0, "y0": -7.2, "y1": +8.6, "floors": 2, "fl_h": 4.0, "cant_y": -1.3},
        {"xc": +0.1, "w": 7.8, "y0": -6.0, "y1": +8.8, "floors": 3, "fl_h": 4.0, "cant_y": -1.6},
        {"xc": +7.8, "w": 8.0, "y0": -7.4, "y1": +8.8, "floors": 4, "fl_h": 3.9, "cant_y": -1.4},
    ]

    for ti, t in enumerate(tiers):
        xc, w, y0, y1, nfl, fl_h = t["xc"], t["w"], t["y0"], t["y1"], t["floors"], t["fl_h"]
        d = y1 - y0
        yc = 0.5 * (y0 + y1)
        tot_h = nfl * fl_h

        # Ground floor recessed open vestibule & lobby bay (ti=0 West & ti=2 East have full open walk-in vestibules!)
        if ti in (0, 2):
            # Recessed open lobby shell (walls West/East/Back, open front doorway 3.2x3.2m!)
            b.add_wall_with_openings(
                (xc, y0 + 0.17, 0.0), w, fl_h, facing="-Y",
                openings=[{"pos": 0.0, "w": 3.2, "z0": 0.0, "z1": 3.2, "kind": "door"}],
                wall_mat="cdi3_composite_concrete", frame_mat="cdi_slate_titanium", glass_mat=None, emi_mat="cdi_emi_warm",
            )
            # Warm lit lobby interior volume behind open portal
            b.box((xc, yc + 1.2, fl_h * 0.5), (w - 0.68, d - 2.4, fl_h - 0.12), "cdi3_hab_pearl_composite", bucket="monolith")
            b.box((xc, y0 + 1.8, fl_h - 0.24), (w - 1.2, 2.8, 0.16), "cdi3_cedar_slat_trim", bucket="plate")
            b.box((xc, y0 + 1.4, fl_h - 0.34), (2.4, 0.16, 0.04), "cdi_emi_warm", bucket="raw")
            # Warm thermo-cedar slatted flank ribs inside vestibule
            for sx in (-1.0, 1.0):
                for si in range(5):
                    b.box((xc + sx * (w * 0.42), y0 + 0.45 + si * 0.32, 1.85), (0.09, 0.14, 3.4), "cdi3_cedar_slat_trim", bucket="mech")
        else:
            # Central tier ground base houses terraced stone-concrete podium & recessed utility/entry loggia
            b.box((xc, yc, fl_h * 0.5), (w, d, fl_h), "cdi3_composite_concrete", bucket="monolith")
            b.add_scifi_angled_window((xc, y0 - 0.02, 2.15), 4.2, 2.5, facing="-Y", glass_mat=None, emi_mat="cdi_emi_warm")

        # Upper staggered cantilevered habitat floors (each floor shifts subtly & projects bold sci-fi concrete brows!)
        for fl in range(1, nfl):
            z_bot = fl * fl_h
            z_top = (fl + 1) * fl_h
            # Alternating futuristic forward cantilever overhang!
            fy0 = y0 + (t["cant_y"] if fl % 2 == 1 else -0.25)
            fd = y1 - fy0
            fyc = 0.5 * (fy0 + y1)
            # Main composite-concrete floor core
            b.box((xc, fyc, z_bot + fl_h * 0.5), (w - 0.18, fd, fl_h - 0.18), "cdi3_composite_concrete", bucket="monolith")
            # Sculpted cantilevered chamfered horizontal floor slab brow + recessed warm LED soffit glow!
            b.chamfer_box((xc, fyc - 0.45, z_bot + 0.16), (w + 0.36, fd + 1.10, 0.34), cut=0.08, mat="cdi3_travertine_sci_fi", bucket="struct")
            b.box((xc, fy0 - 0.72, z_bot - 0.02), (w - 0.40, 0.10, 0.045), "cdi_emi_warm", bucket="raw")
            # Panoramic chamfered sci-fi living-room viewport along South face (100% opaque louver bay, ZERO glass!)
            b.add_scifi_angled_window(
                (xc - 0.55 if ti == 0 else xc + 0.45, fy0 - 0.02, z_bot + fl_h * 0.54),
                w - 2.3, fl_h - 1.35, facing="-Y",
                frame_mat="cdi_gunmetal_diagrid", glass_mat=None, emi_mat="cdi_emi_warm", n_mullions=2,
            )
            # Vertical architectural thermo-cedar louver privacy fins on alternate corner (warm PNW sci-fi craft!)
            fin_x0 = xc + (w * 0.34 if ti == 0 else -w * 0.38)
            for li in range(7):
                b.box((fin_x0 - 0.60 + li * 0.20, fy0 - 0.16, z_bot + fl_h * 0.54), (0.06, 0.24, fl_h - 0.58), "cdi3_cedar_slat_trim", bucket="mech")
            # 100% Opaque tension-cable terrace balcony rail projecting in front of each upper unit (ZERO glass!)
            bal_y = fy0 - 0.88
            b.add_glass_balustrade_run((xc - w * 0.46, bal_y, z_bot + 0.32), (xc + w * 0.46, bal_y, z_bot + 0.32),
                                       height=1.02, post_mat="cdi_gunmetal_diagrid", rail_mat="cdi3_cedar_slat_trim",
                                       glass_mat=None, emi_mat="cdi_emi_warm")
            # Side paneled concrete & brushed-alloy ribs
            if ti in (0, 2):
                side_x = xc - w * 0.5 - 0.06 if ti == 0 else xc + w * 0.5 + 0.06
                b.add_paneled_facade((side_x, fyc, z_bot + fl_h * 0.5), fd - 0.8, fl_h - 0.4, n_cols=3, n_rows=1,
                                     facing="-X" if ti == 0 else "+X", mat="cdi3_composite_concrete")

        # Stepped habitable roof terrace deck + sleek cantilevered photovoltaic solar collector roof blade!
        rz = tot_h
        b.chamfer_box((xc, yc - 0.3, rz + 0.16), (w + 0.40, d + 0.80, 0.32), cut=0.07, mat="cdi3_travertine_sci_fi", bucket="struct")
        b.add_glass_balustrade_run((xc - w * 0.46, y0 - 0.55, rz + 0.32), (xc + w * 0.46, y0 - 0.55, rz + 0.32),
                                   height=1.05, post_mat="cdi_slate_titanium", rail_mat="cdi2_champagne_gold", glass_mat=None)
        # Angled futuristic solar-wing roof pergola (ZERO pitched shingle house roof!)
        b.push_xform(Matrix.Translation(Vector((xc, yc + 1.4, rz + 2.15))) @ Matrix.Rotation(math.radians(-11.0), 4, "X"))
        b.chamfer_box((0.0, 0.0, 0.0), (w - 0.6, 5.4, 0.18), cut=0.04, mat="cdi_gunmetal_diagrid", bucket="plate")
        for sp in range(3):
            b.box((-(w - 1.6) * 0.35 + sp * ((w - 1.6) * 0.35), 0.0, 0.11), ((w - 2.2) / 3.0, 4.7, 0.05), "cdi3_solar_cell_blue", bucket="mech")
        b.box((0.0, -2.65, -0.06), (w - 1.2, 0.08, 0.04), "cdi_emi_warm", bucket="raw")
        b.pop_xform()
        # Twin angular structural support pylons carrying solar roof blade
        for sx in (-1.0, 1.0):
            b.beam((xc + sx * (w * 0.38), yc + 3.6, rz + 0.24), (xc + sx * (w * 0.38), yc + 3.0, rz + 2.45), 0.24, 0.32, "cdi_slate_titanium", bucket="struct")
            b.beam((xc + sx * (w * 0.38), yc - 0.4, rz + 0.24), (xc + sx * (w * 0.38), yc - 0.8, rz + 1.85), 0.20, 0.26, "cdi_slate_titanium", bucket="struct")
        # Built-in rooftop botanical planter bed + sculpted Arden greenery
        b.add_planter_hedge((xc - 1.8, y0 + 0.55, rz + 0.32), 2.8, 0.95, 0.58)
        b.include_part(mkf.build_mkf_sculpted_planter_tree, loc=(xc + 1.9, y0 + 1.2, rz + 0.32), scale=0.72)

    # External Walkable Terraced Hillside Public Stair climbing gracefully along front courtyard (Z=0 -> +4.0m)!
    b.add_walkable_stair_flight(
        (-2.6, -7.8), 0.0, 4.0, 5.2, 2.25, rot_z_deg=-90.0,
        tread_mat="cdi3_travertine_sci_fi", stringer_mat="cdi_slate_titanium",
        rail_mat="cdi3_cedar_slat_trim", glass_rail=False, emi_mat="cdi_emi_warm",
    )
    # Landing terrace platform connecting external stair to Center tier Level 2 terrace (Z = +4.0 m)
    b.chamfer_box((+3.3, -7.8, 3.84), (2.2, 2.5, 0.32), cut=0.05, mat="cdi3_travertine_sci_fi", bucket="struct")

    # Ground-level lush hillside planters & sci-fi residential wayfinding lighting
    b.include_part(mkhs.build_mkhs_sculpted_olive_tree_planter_3m, loc=(-10.8, -8.0, 0.0), scale=0.78)
    b.include_part(mkf.build_mkf_sculpted_planter_tree, loc=(+10.8, -8.1, 0.0), scale=0.82)
    b.include_part(mkl.build_mkl_atrium_planter_bench_4m, loc=(+0.2, -8.0, 0.0), scale=0.72)

    # Crisp Dedicated 2K Urban Storefront Signage on Solid Backing Plates!
    b.add_backed_sign((+0.1, -6.95, 3.65), 4.6, 0.90, atlas="urban", region="emerald_terrace",
                      facing="-Y", frame_mat="cdi_gunmetal_diagrid", emi_mat="cdi_emi_warm")
    b.add_backed_sign((+7.8, -7.65, 3.65), 2.8, 0.56, atlas="urban", region="apartments_01_24",
                      facing="-Y", frame_mat="cdi_gunmetal_diagrid", emi_mat="cdi_emi_warm")

    # Wave 6C Tier-3 Mid-Tier Residential Townhomes Pass (vestibule keypads, solar junction boxes & corner relief!)
    cdi.add_tier3_stratified_building_dress(
        b, W=24.0, D=18.0, H=16.0, wealth_tier="mid_tier",
        palette_overrides={"hull": "cdi3_composite_concrete", "wood": "cdi3_cedar_slat_trim", "emi_warm": "cdi_emi_warm"},
        portals=[(-7.7, -7.03, 0.0, 3.2, 3.2), (+7.8, -7.23, 0.0, 3.2, 3.2)],
        corner_wall_x=11.8, corner_wall_y=8.8, corner_height=7.8,
        mfd_tile="nav_starchart",
    )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_slate_titanium")


# ---------------------------------------------------------------------------
# 2. `cdi3_underworld_noodle_alley_block_24m` (24x20x22m — Cyberpunk/Star-Wars Conduit Alley)
# ---------------------------------------------------------------------------
def build_cdi3_underworld_noodle_alley_block_24m(b: CityDiversityBuilderW3) -> None:
    """Atmospheric 2-level covered Underworld Conduit Alley (full 8.4m wide pass-through down X=0!)
    bisecting a gritty sci-fi tenement megablock, heavily kitbashed with `mku_` noodle bar counter,
    vertical neon blades, cable festoons, roll shutters, pipes, steam vents & fire-escape catwalks!"""
    b.add_foundation_skirt(24.0, 20.0, mat="cdi3_underworld_concrete", batter=0.45)

    # Wet rain-darkened cast brutalist alley pavement deck (walkable smooth at Z=0!)
    b.box((0.0, 0.0, -0.18), (24.0, 20.0, 0.36), "cdi3_underworld_concrete", bucket="monolith")
    # Recessed industrial storm-gutter grating strip down center of alley (flush at Z=0.005 so zero trip hazard!)
    for gy in (-6.0, 0.0, +6.0):
        b.box((0.0, gy, 0.002), (0.86, 5.4, 0.012), "cdi3_underworld_alloy", bucket="mech")
        b.perforated_grate((0.0, gy, 0.008), 0.72, 5.2, thick=0.020, cell_x=0.14, cell_y=0.14, mat="mk_grate", frame_mat="cdi3_underworld_alloy")
        b.box((0.0, gy, -0.015), (0.64, 5.1, 0.02), "mku_asphalt_oil_slick", bucket="raw")
    # Organic glossy rain-puddle sheen pools along alley concrete (circular multi-lobe discs, zero hard rectangles!)
    for px, py, pr in ((-1.1, -2.6, 1.15), (-0.5, -1.6, 0.82), (+1.0, +2.8, 1.25), (+0.6, +4.2, 0.85)):
        b.cylinder((px, py, 0.003), pr, 0.004, "mku_asphalt_oil_slick", segs=22, bucket="raw")

    # TWIN ASYMMETRIC TOWERING MEGABLOCK TENEMENT WINGS flanking the open 8.4m alley (`X in [-4.2, +4.2]`):
    #   West Wing: X in [-12.0, -4.2] (7.8m wide x 20m deep x 22.0m tall!)
    #   East Wing: X in [ +4.2,+12.0] (7.8m wide x 20m deep x 19.6m tall!)
    wings = [
        {"xc": -8.1, "inner_x": -4.2, "sgn": +1.0, "h": 22.0, "tiers": 5},
        {"xc": +8.1, "inner_x": +4.2, "sgn": -1.0, "h": 19.6, "tiers": 4},
    ]
    for wi, w in enumerate(wings):
        xc, ix, sgn, h = w["xc"], w["inner_x"], w["sgn"], w["h"]
        # Heavy chamfered megablock core massing
        b.box((xc, 0.0, h * 0.5), (7.6, 19.6, h), "cdi3_underworld_concrete", bucket="monolith")
        # Layered brutalist-sci-fi upper cantilever armor belt (Z = 6.0..17.5 m)
        b.chamfer_box((xc + sgn * 0.25, 0.0, 11.4), (7.9, 19.8, 0.65), cut=0.12, mat="cdi3_underworld_alloy", bucket="struct")
        b.chamfer_box((xc, 0.0, h - 0.45), (8.0, 20.0, 0.90), cut=0.14, mat="cdi3_underworld_alloy", bucket="struct")
        # Vertical heavy armored structural pilasters framing both alley & street facades
        for py in (-9.6, -4.8, 0.0, +4.8, +9.6):
            b.chamfer_box((ix - sgn * 0.16, py, h * 0.5), (0.48, 0.58, h), cut=0.06, mat="cdi3_underworld_alloy", bucket="struct")
            b.box((ix + sgn * 0.06, py, 3.6), (0.08, 0.14, 4.8), "cdi3_emi_neon_pink" if wi == 0 else "mku_neon_cyan", bucket="raw")
        # Street-facing (-Y) inhabited grimy tenement louvered windows + chamfered armored louver pods (ZERO glass!)
        for fl in range(1, w["tiers"]):
            fz = 2.0 + fl * 3.8
            b.add_scifi_angled_window((xc, -9.84, fz), 4.8, 1.95, facing="-Y",
                                      frame_mat="cdi3_underworld_alloy", glass_mat=None, emi_mat="mku_neon_amber", n_mullions=3)
            # Alley-facing upper hab windows looking down into the neon corridor!
            for wy in (-5.6, +0.4, +6.2):
                b.add_scifi_angled_window((ix + sgn * 0.04, wy, fz), 3.4, 1.65,
                                          facing="+X" if wi == 0 else "-X",
                                          frame_mat="cdi3_underworld_alloy", glass_mat=None,
                                          emi_mat="cdi3_emi_neon_red" if (wi + fl) % 2 == 0 else "mku_neon_cyan", n_mullions=2)
        # Massive exterior atmospheric conduit pipes running vertically up street facade + outer flank armor ribs!
        for px_off in (-2.4, -1.8, +2.2):
            b.tube((xc + px_off, -9.96, 0.2), (xc + px_off, -9.96, h - 0.6), 0.16, "mku_oxidized_copper" if px_off > 0 else "mku_scrap_metal", segs=12)
        outer_x = -12.02 if wi == 0 else +12.02
        b.add_paneled_facade((outer_x, 0.0, h * 0.52), 18.4, h - 2.4, n_cols=4, n_rows=3,
                             facing="-X" if wi == 0 else "+X", mat="cdi3_underworld_alloy", seam_mat="cdi3_underworld_concrete")
        for fz_out in (6.2, 11.4, 16.4):
            b.box((outer_x + (-0.16 if wi == 0 else +0.16), 0.0, fz_out), (0.18, 18.8, 0.26), "mku_scrap_metal", bucket="mech")

    # HEAVY `mku_` KITBASHING ALONG BOTH ALLEY WALLS (clear 4.2m walkable center lane preserved!)
    # West Alley Wall (X = -4.2, props tucked at X = -3.35..-2.6 facing +X into the alley):
    #   1. Hero Steaming Noodle Bar Counter (Y = -3.6, facing +X -> rot_z = +90 deg!)
    b.include_part(
        mku.build_mku_noodle_bar_counter_4m, loc=(-3.10, -3.6, 0.0), rot_deg=(0.0, 0.0, 90.0),
        signage_override={"sector_07_transit": ("urban", "noodle_ramen")},
    )
    #   2. Sculpted 3D Neon Ramen Bowl Marquee mounted SOLIDLY onto the West alley wall with structural steel struts!
    b.include_part(
        mku.build_mku_flicker_noodle_sign_2m, loc=(-3.78, -3.6, 3.30), rot_deg=(0.0, 0.0, 90.0),
        signage_override={"sector_07_transit": ("urban", "noodle_ramen")},
    )
    for sy_b in (-4.38, -2.82):
        b.beam((-4.22, sy_b, 3.25), (-3.76, sy_b, 3.38), 0.10, 0.10, "cdi3_underworld_alloy", bucket="mech")
        b.beam((-4.22, sy_b, 4.95), (-3.76, sy_b, 4.78), 0.10, 0.10, "cdi3_underworld_alloy", bucket="mech")
    #   3. Chained Roll-Shutter Shopfront & Corrugated Rain Awning further down West wall (Y = +2.8)
    b.include_part(
        mku.build_mku_chained_roll_shutter_4m, loc=(-3.78, +2.8, 0.0), rot_deg=(0.0, 0.0, 90.0),
        signage_override={"restricted_access": ("urban", "blackmarket_salvage")},
    )
    b.include_part(mku.build_mku_corrugated_alley_awning_4m, loc=(-3.35, +2.8, 0.95), rot_deg=(0.0, 0.0, 90.0))
    #   4. Cyberpunk Grimy Vending Kiosk + Steam Vent Grate near South West entrance (Y = -8.0 & +7.6)
    b.include_part(
        mku.build_mku_grimy_vending_kiosk_2m, loc=(-3.48, -7.8, 0.0), rot_deg=(0.0, 0.0, 90.0),
        signage_override={"hydro_dome_a": ("urban", "optics_cybernetics")},
    )
    b.include_part(mku.build_mku_steam_vent_grate_2m, loc=(-3.38, +7.6, 0.0), rot_deg=(0.0, 0.0, 90.0))

    # East Alley Wall (X = +4.2, props tucked at X = +3.35..+2.6 facing -X into the alley -> rot_z = -90 deg!):
    #   1. Underworld Blackmarket Salvage Stall Canopy (Y = +1.8)
    b.include_part(
        mku.build_mku_blackmarket_stall_canopy_4m, loc=(+3.02, +1.8, 0.0), rot_deg=(0.0, 0.0, -90.0),
        signage_override={"sector_07_transit": ("urban", "blackmarket_salvage")},
    )
    #   2. Tangled Alley Pipe Manifold & Dripping AC Condenser (Y = -3.8 & -7.4)
    b.include_part(mku.build_mku_tangled_pipe_manifold_4m, loc=(+3.62, -3.8, 0.0), rot_deg=(0.0, 0.0, -90.0))
    b.include_part(mku.build_mku_dripping_condenser_unit_2m, loc=(+3.52, -7.6, 0.0), rot_deg=(0.0, 0.0, -90.0))
    #   3. High-Voltage Breaker Bank, Backlit Holo Menu Board & Milk Crates (Y = +6.6 & -0.8)
    b.include_part(mku.build_mku_exposed_breaker_bank_2m, loc=(+3.72, +6.8, 0.0), rot_deg=(0.0, 0.0, -90.0))
    b.include_part(
        mku.build_mku_worn_holo_menu_board_2m, loc=(+2.85, -1.2, 0.0), rot_deg=(0.0, 0.0, -58.0),
        signage_override={"sector_07_transit": ("urban", "noodle_ramen")},
    )
    b.include_part(mku.build_mku_metal_milk_crate_stack_1m, loc=(-2.85, -0.4, 0.0), rot_deg=(0.0, 0.0, 22.0))
    b.include_part(mku.build_mku_security_camera_turret_1m, loc=(+3.85, -9.2, 3.6), rot_deg=(0.0, 0.0, -45.0))

    # DRAMATIC OVERHANGING VERTICAL NEON BLADE SIGNS jutting out over the alley (4 staggered blades!)
    blade_specs = [
        ((-3.55, -7.2, 3.1), 0.0,   "blade_ramen_24h",    "noodle_ramen"),
        ((+3.55, -5.0, 4.4), 180.0, "blade_salvage_mods", "optics_cybernetics"),
        ((-3.55, +0.4, 5.8), 0.0,   "blade_salvage_mods", "blackmarket_salvage"),
        ((+3.55, +5.4, 3.4), 180.0, "blade_ramen_24h",    "noodle_ramen"),
    ]
    for loc_b, rz, reg_top, reg_bot in blade_specs:
        b.include_part(
            mku.build_mku_vertical_neon_blade_sign_3m, loc=loc_b, rot_deg=(0.0, 0.0, rz),
            signage_override={"sector_07_transit": ("urban", reg_top), "hangar_bay_01": ("urban", reg_bot)},
        )

    # OVERHEAD 2-LEVEL COVERED ALLEY STRUCTURE: Fire-Escape Catwalk Bridges + Hanging Cable Festoons + Canopy Louvers!
    for bridge_y, bridge_z in ((-2.4, 5.2), (+4.8, 5.2), (+1.0, 10.6)):
        # Heavy open-bar steel I-beam pedestrian sky-catwalk spanning cleanly between West & East wings!
        b.ibeam((-4.3, bridge_y - 1.15, bridge_z - 0.18), (+4.3, bridge_y - 1.15, bridge_z - 0.18), 0.34, 0.22, mat="cdi3_underworld_alloy")
        b.ibeam((-4.3, bridge_y + 1.15, bridge_z - 0.18), (+4.3, bridge_y + 1.15, bridge_z - 0.18), 0.34, 0.22, mat="cdi3_underworld_alloy")
        b.perforated_grate((0.0, bridge_y, bridge_z), 8.2, 2.2, thick=0.06, cell_x=0.22, cell_y=0.20, mat="mk_grate", frame_mat="cdi3_underworld_alloy")
        # Industrial caged steel handrail guards along both sides of catwalk bridge
        for sy in (-1.06, +1.06):
            b.tube((-4.1, bridge_y + sy, bridge_z + 1.05), (+4.1, bridge_y + sy, bridge_z + 1.05), 0.028, "mku_scrap_metal", segs=8)
            b.tube((-4.1, bridge_y + sy, bridge_z + 0.56), (+4.1, bridge_y + sy, bridge_z + 0.56), 0.018, "mku_scrap_metal", segs=8)
            for px in (-3.6, -1.8, 0.0, +1.8, +3.6):
                b.box((px, bridge_y + sy, bridge_z + 0.54), (0.05, 0.05, 1.06), "cdi3_underworld_alloy", bucket="mech")
        # Underside hanging industrial cage floodlights & overhead steam conduit pipes!
        b.include_part(mku.build_mku_hanging_cage_floodlight_2m, loc=(0.0, bridge_y, bridge_z - 0.12))
        b.tube((-4.3, bridge_y + 1.38, bridge_z - 0.32), (+4.3, bridge_y + 1.38, bridge_z - 0.32), 0.14, "mku_oxidized_copper", segs=12)

    # Overhead Alley-Crossing Cable & Glowing Bulb Festoons (mku_overhead_cable_festoon_6m scaled cleanly across 8.4m!)
    b.include_part(mku.build_mku_overhead_cable_festoon_6m, loc=(0.0, -6.2, 1.6), scale=(1.32, 1.0, 1.0))
    b.include_part(mku.build_mku_overhead_cable_festoon_6m, loc=(0.0, +1.4, 2.0), scale=(1.32, 1.0, 1.0))

    # Fire-escape landings bolted to upper inner alley walls (Z = +5.2 m & +8.8 m)
    b.include_part(mku.build_mku_rusted_fire_escape_landing_4m, loc=(-3.42, +6.6, 5.2), rot_deg=(0.0, 0.0, 90.0))
    b.include_part(mku.build_mku_rusted_fire_escape_landing_4m, loc=(+3.42, -5.8, 8.2), rot_deg=(0.0, 0.0, -90.0))

    # Weathered corrugated steel & rusted rain-shelter baffle slats spanning high overhead at Z = 13.8 m (ZERO glass!)
    for bi_s, sy in enumerate((-7.2, -3.6, 0.0, +3.6, +7.2)):
        b.ibeam((-4.4, sy, 13.8), (+4.4, sy, 13.8), 0.38, 0.24, mat="cdi3_underworld_alloy")
        b.box((0.0, sy, 14.08), (8.4, 1.45, 0.08), "cdi_corrugated_rust" if bi_s % 2 == 0 else "cdi_corrugated_steel", bucket="plate", rot=(math.radians(16.0), 0.0, 0.0))

    # Heavy Rooftop Industrial Scrubber & Steam Chimneys crowning the megablock silhouette
    b.include_part(mku.build_mku_alley_steam_chimney_4m, loc=(-9.4, -4.2, 22.0), scale=1.18)
    b.include_part(mku.build_mku_industrial_air_scrubber_3m, loc=(-7.2, +4.2, 22.0), scale=1.12)
    b.include_part(mku.build_mku_alley_steam_chimney_4m, loc=(+8.6, +3.6, 19.6), scale=1.10)
    b.include_part(mkl.build_mkl_rooftop_hvac_chiller_4m, loc=(+7.8, -5.0, 19.6), scale=1.05)

    # BOLD HERO OVERHEAD ALLEY ENTRANCE ARCHWAY SIGNAGE (South -Y & North +Y portals!)
    # Solid steel truss gantry spanning the 8.4m alley mouth at Z = +5.8 m carrying crisp `NOODLE & RAMEN` + `OPTICS & CYBERNETICS`!
    for end_y, face in ((-9.85, "-Y"), (+9.85, "+Y")):
        b.ibeam((-4.4, end_y, 5.75), (+4.4, end_y, 5.75), 0.42, 0.26, mat="cdi3_underworld_alloy")
        b.add_backed_sign(
            (0.0, end_y + (-0.18 if face == "-Y" else +0.18), 6.25), 6.2, 1.24,
            atlas="urban", region="noodle_ramen", facing=face,
            frame_mat="cdi3_underworld_alloy", emi_mat="cdi3_emi_neon_red", depth=0.18,
        )
    # Street-facing wing storefront fascia signs
    b.add_backed_sign((-8.1, -9.96, 4.35), 5.2, 1.00, atlas="urban", region="optics_cybernetics",
                      facing="-Y", frame_mat="cdi3_underworld_alloy", emi_mat="cdi3_emi_neon_pink")
    b.add_backed_sign((+8.1, -9.96, 4.35), 5.2, 1.00, atlas="urban", region="blackmarket_salvage",
                      facing="-Y", frame_mat="cdi3_underworld_alloy", emi_mat="mku_neon_cyan")

    # Wave 6C Tier-3 Gritty Underworld Alley Pass (exposed valves, AC condensers, cable looms, strobes & corner relief!)
    cdi.add_tier3_stratified_building_dress(
        b, W=24.0, D=20.0, H=22.0, wealth_tier="working_class",
        palette_overrides={**cdi.CDI_T3_WEALTH_PALETTES["working_class"], "copper": "mku_oxidized_copper", "concrete": "cdi3_underworld_concrete"},
        portals=[(0.0, -9.85, 0.0, 8.4, 5.6)],
        corner_wall_x=11.9, corner_wall_y=9.9, corner_height=12.0,
        rear_service_door=False, mfd_tile="hull_diag",
    )
    ad = cdi.make_cdi_t3_adapter(b, palette_overrides={**cdi.CDI_T3_WEALTH_PALETTES["working_class"], "copper": "mku_oxidized_copper"})
    # Alley-wall steam pipe elbows, rotary valves, dripping AC condenser blocks & braided power looms (strictly on walls X=±4.12!)
    for sx in (-1.0, 1.0):
        rot_in = (0.0, 0.0, math.pi * 0.5 if sx < 0 else -math.pi * 0.5)
        t3.add_cooling_fin_heatsink_block(
            ad, center=(sx * 4.10, -5.8, 3.65), width=0.66, depth=0.10, height=0.40, fin_count=12,
            rot=rot_in, fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
        )
        t3.add_flanged_pipe_elbow_manifold(
            ad, center=(sx * 4.08, +4.4, 3.20), pipe_r=0.052, bend_r=0.14, angle_deg=90.0, bolt_count=6,
            rot=rot_in, pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            ad, center=(sx * 4.08, +4.4, 2.15), radius=0.12, spokes=5, stem_h=0.10,
            rot=(0.0, -sx * math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome", nut_mat="brass",
        )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_tenement_steel")


# ---------------------------------------------------------------------------
# 3. `cdi3_skybridge_arcade_galleria_28m` (28x20x20m — Multi-Level Skybridge Concourse & Galleria)
# ---------------------------------------------------------------------------
def build_cdi3_skybridge_arcade_galleria_28m(b: CityDiversityBuilderW3) -> None:
    """Futuristic multi-level terraced shopping galleria & elevated panoramic skybridge hub:
    sweeping cantilevered titanium-and-travertine structural portal ribs, broad escalators & stairs
    rising Z=0 -> +4.4m -> +8.5m into an enclosed transparent skybridge tube spanning full 28m width!"""
    b.add_foundation_skirt(28.0, 20.0, mat="cdi_brutalist_concrete", batter=0.50)

    # Honed architectural limestone ground promenade deck (100% open & walkable at Z=0!)
    b.box((0.0, 0.0, -0.18), (28.0, 20.0, 0.36), "cdi_terrazzo_light", bucket="monolith")
    b.box((0.0, -6.2, 0.008), (26.4, 2.8, 0.016), "cdi_terrazzo_dark", bucket="raw")
    b.box((0.0, -6.2, 0.018), (25.8, 0.14, 0.014), "cdi3_emi_solar_cyan", bucket="raw")

    # TWIN TERRACED SHOPPING ARCADE PAVILION WINGS (West X in [-13.8, -5.6], East X in [+5.6, +13.8])
    # leaving a soaring 11.2m-wide open sunlit central stair/escalator atrium down X = 0!
    wing_signs = [
        ("optics_cybernetics", "med_clinic"),
        ("grand_bazaar", "meridian_cafe"),
    ]
    for wi, sgn in enumerate((-1.0, 1.0)):
        xc = sgn * 9.7
        # Ground floor storefront bay (Z = 0..4.4m) + Recessed terraced 2F gallery bay (Z = 4.4..8.5m)
        for fl, (z0, z1, y_front) in enumerate(((0.0, 4.4, -7.8), (4.4, 8.5, -5.2))):
            fh = z1 - z0
            d = 9.4 - y_front
            yc = 0.5 * (y_front + 9.4)
            # Back & outer structural walls + warm lit interior storefront chamber
            b.box((xc, yc + 1.8, z0 + fh * 0.5), (7.8, d - 3.6, fh - 0.14), "cdi3_travertine_sci_fi", bucket="monolith")
            # Open storefront showcase wall facing the concourse (-Y, ZERO glass!)
            b.add_wall_with_openings(
                (xc, y_front + 0.17, z0), 8.0, fh, facing="-Y",
                openings=[
                    {"pos": -2.1, "w": 2.4, "z0": 0.45, "z1": fh - 0.65, "kind": "window", "mullions": 1},
                    {"pos": +1.4, "w": 2.8, "z0": 0.0,  "z1": 3.2,       "kind": "door"},
                ],
                wall_mat="cdi3_travertine_sci_fi", frame_mat="cdi_pearl_titanium",
                glass_mat=None, emi_mat="cdi_emi_warm",
            )
            # Crisp urban boutique sign above each recessed storefront!
            b.add_backed_sign(
                (xc, y_front - 0.16, z1 - 0.36), 4.2, 0.78,
                atlas="urban", region=wing_signs[wi][fl], facing="-Y",
                frame_mat="cdi_slate_titanium", emi_mat="cdi3_emi_solar_cyan" if fl == 0 else "cdi2_emi_gold",
            )
        # Level 2 open cantilevered terrace walkway deck in front of 2F shops (Z = +4.4 m, Y in [-8.4, -5.2])
        b.chamfer_box((xc, -6.8, 4.24), (8.4, 3.4, 0.32), cut=0.06, mat="cdi3_travertine_sci_fi", bucket="struct")
        b.box((xc, -8.48, 4.24), (8.2, 0.08, 0.06), "cdi3_emi_solar_cyan", bucket="raw")
        b.add_glass_balustrade_run((xc - 4.0, -8.36, 4.40), (xc + 4.0, -8.36, 4.40),
                                   height=1.05, post_mat="cdi_pearl_titanium", rail_mat="cdi2_champagne_gold", glass_mat=None)

    # Central Mid-Gallery Terrace Bridge connecting West & East 2F galleries at Z = +4.4 m (rear Y in [+1.8, +8.8])
    b.chamfer_box((0.0, +5.4, 4.24), (11.6, 7.2, 0.32), cut=0.06, mat="cdi3_travertine_sci_fi", bucket="struct")
    b.add_glass_balustrade_run((-5.6, +1.92, 4.40), (-2.6, +1.92, 4.40), height=1.05, post_mat="cdi_pearl_titanium", rail_mat="cdi2_champagne_gold", glass_mat=None)
    b.add_glass_balustrade_run((+2.6, +1.92, 4.40), (+5.6, +1.92, 4.40), height=1.05, post_mat="cdi_pearl_titanium", rail_mat="cdi2_champagne_gold", glass_mat=None)

    # BROAD PUBLIC WALKABLE VERTICAL CIRCULATION (Z=0 -> +4.4m -> +8.5m Skybridge — 100% opaque rails!)
    b.add_escalator_flight((-1.35, -4.2), 0.0, 4.4, 6.0, width=2.0, rot_z_deg=0.0, emi_mat="cdi3_emi_solar_cyan", glass_balustrade=False)
    b.add_escalator_flight((+1.35, -4.2), 0.0, 4.4, 6.0, width=2.0, rot_z_deg=0.0, emi_mat="cdi_emi_warm", glass_balustrade=False)
    #   - Sweeping Upper Public Stairs rising symmetrically from 2F Gallery (Z=+4.4m) up into Z=+8.5m Skybridge!
    b.add_walkable_stair_flight(
        (-4.0, +5.4), 4.4, 8.5, 5.4, 2.2, rot_z_deg=180.0,
        tread_mat="cdi3_travertine_sci_fi", stringer_mat="cdi_pearl_titanium",
        rail_mat="cdi2_champagne_gold", glass_rail=False, emi_mat="cdi3_emi_solar_cyan",
    )
    b.add_walkable_stair_flight(
        (+4.0, +5.4), 4.4, 8.5, 5.4, 2.2, rot_z_deg=180.0,
        tread_mat="cdi3_travertine_sci_fi", stringer_mat="cdi_pearl_titanium",
        rail_mat="cdi2_champagne_gold", glass_rail=False, emi_mat="cdi3_emi_solar_cyan",
    )

    # HERO ELEVATED OPEN-LATTICE TITANIUM SKYBRIDGE TUBE SPANNING FULL 28m AT Z = +8.5 m (Y in [-3.4, +2.6], ZERO glass!)
    sky_z = 8.5
    sky_yc = -0.4
    b.chamfer_box((0.0, sky_yc, sky_z - 0.28), (28.0, 6.0, 0.56), cut=0.12, mat="cdi_pearl_titanium", bucket="struct")
    b.box((0.0, sky_yc, sky_z + 0.015), (27.6, 5.2, 0.03), "cdi_terrazzo_light", bucket="raw")
    b.box((0.0, sky_yc, sky_z + 0.032), (27.4, 0.18, 0.016), "cdi3_emi_solar_cyan", bucket="raw")
    b.box((0.0, sky_yc - 3.02, sky_z - 0.26), (27.6, 0.08, 0.08), "cdi3_emi_solar_cyan", bucket="raw")

    # 9 Sweeping Elliptical Titanium Exoskeleton Skybridge Ribs + longitudinal stainless purlins & crown louvers (ZERO glass!)
    for ri in range(9):
        rx = -13.6 + ri * (27.2 / 8.0)
        for ai in range(10):
            a = math.pi * (ai + 0.5) / 10.0
            ry = sky_yc - math.cos(a) * 3.05
            rz = sky_z + 0.35 + math.sin(a) * 4.25
            b.chamfer_box((rx, ry, rz), (0.38, 0.36, 1.15), cut=0.04, mat="cdi_pearl_titanium", bucket="plate",
                          rot=(a, 0.0, 0.0))
        if ri < 8:
            mx = rx + (27.2 / 16.0)
            seg_w = (27.2 / 8.0) - 0.26
            # Lower guard rail + upper aerodynamic sun-louver purlins along skybridge ribs
            for ai in (0, 1, 3, 4, 6, 7):
                a = math.pi * (ai + 0.5) / 8.0
                gy = sky_yc - math.cos(a) * 2.94
                gz = sky_z + 0.35 + math.sin(a) * 4.12
                b.box((mx, gy, gz), (seg_w, 0.08, 0.14), "cdi_slate_titanium" if ai in (0, 7) else "cdi_pearl_titanium", bucket="mech", rot=(a, 0.0, 0.0))
    # Longitudinal crown spine beam + warm overhead skybridge strip light
    b.chamfer_box((0.0, sky_yc, sky_z + 4.66), (28.0, 0.72, 0.36), cut=0.06, mat="cdi_slate_titanium", bucket="struct")
    b.box((0.0, sky_yc, sky_z + 4.44), (27.2, 0.24, 0.06), "cdi_emi_warm", bucket="raw")

    # SOARING SWEEPING CANTILEVERED GALLERIA CANOPY RIBS (rising cleanly to Z = 20.0 m!)
    for px in (-12.8, -5.4, +5.4, +12.8):
        b.beam((px, +9.0, 0.0), (px, +8.2, 16.4), 0.78, 0.96, "cdi_pearl_titanium", bucket="mega")
        b.beam((px, +8.2, 16.4), (px, -1.0, 19.6), 0.68, 0.88, "cdi_pearl_titanium", bucket="mega")
        b.beam((px, -1.0, 19.6), (px, -9.2, 16.8), 0.58, 0.72, "cdi_pearl_titanium", bucket="mega")
        b.beam((px, -7.8, 0.0), (px, -8.8, 16.8), 0.52, 0.68, "cdi_slate_titanium", bucket="struct")
        b.box((px, -8.92, 10.2), (0.14, 0.08, 12.6), "cdi3_emi_solar_cyan", bucket="raw")
    # High vaulted titanium sun-louver canopy slats bridging the mega-ribs (Z = 16.8..19.6 m, ZERO glass!)
    for ly in (-7.2, -4.8, -2.4, +1.4, +4.0, +6.6):
        tilt = math.radians(+18.5 if ly < 0 else -19.0)
        b.box((0.0, ly, 18.2 if ly < 0 else 18.0), (26.4, 0.82, 0.12), "cdi_pearl_titanium", bucket="mech", rot=(tilt, 0.0, 0.0))
    b.chamfer_box((0.0, -1.0, 19.72), (27.2, 1.35, 0.42), cut=0.08, mat="cdi2_champagne_gold", bucket="struct")

    # Street-level plaza amenities & kitbashed wayfinding
    b.include_part(mkhs.build_mkhs_brass_wayfinding_monolith_3m, loc=(-4.4, -8.2, 0.0), scale=0.92)
    b.include_part(mkhs.build_mkhs_sculpted_olive_tree_planter_3m, loc=(+4.4, -8.2, 0.0), scale=0.84)
    b.include_part(mkl.build_mkl_atrium_planter_bench_4m, loc=(-9.6, -8.6, 0.0), scale=0.82)
    b.include_part(mktr.build_mktr_suspended_direction_sign_4m, loc=(0.0, -6.2, 7.6),
                   signage_override={"sector_07_transit": ("urban", "skybridge_galleria")})

    # HERO CENTRAL `SKYBRIDGE GALLERIA` FASCIA mounted prominently across the elevated skybridge brow!
    b.add_backed_sign((0.0, -3.56, 8.35), 7.4, 1.38, atlas="urban", region="skybridge_galleria",
                      facing="-Y", frame_mat="cdi_slate_titanium", emi_mat="cdi3_emi_solar_cyan", depth=0.18)

    # Wave 6C Tier-3 Mid-Tier Commercial Galleria Pass (portal tracks, mega-rib anchor collars & corner relief!)
    cdi.add_tier3_stratified_building_dress(
        b, W=28.0, D=20.0, H=20.0, wealth_tier="mid_tier",
        palette_overrides={"hull": "cdi_pearl_titanium", "accent": "cdi2_champagne_gold"},
        portals=[(-8.3, -7.63, 0.0, 2.8, 3.2), (+11.1, -7.63, 0.0, 2.8, 3.2)],
        column_bases=[(-12.8, -7.8, 0.0), (-5.4, -7.8, 0.0), (+5.4, -7.8, 0.0), (+12.8, -7.8, 0.0)],
        corner_wall_x=13.7, corner_wall_y=9.4, corner_height=8.4,
        mfd_tile="flight_departures",
    )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_pearl_titanium")


# ---------------------------------------------------------------------------
# 4. `cdi3_high_society_embassy_pavilion_32m` (32x26x26m — Monumental Andor/Coruscant Concord Pavilion)
# ---------------------------------------------------------------------------
def build_cdi3_high_society_embassy_pavilion_32m(b: CityDiversityBuilderW3) -> None:
    """100% Futuristic Monumental Andor/Coruscant High-Society Diplomatic Embassy & Opera Pavilion
    (ZERO Greek/Roman columns or neoclassical pediments!): sweeping cantilevered travertine &
    Nero Marquina monolith blades, razor-sharp champagne-brass fins, soaring arched glass vault
    atrium & gilded kinetic astrolabe light-well heavily kitbashed with `mkhs_`!"""
    b.add_foundation_skirt(32.0, 26.0, mat="cdi3_nero_marquina", batter=0.55)

    # Grand monolithic terraced arrival podium (flush smooth ceremonial axis at Z=0!)
    b.box((0.0, 0.0, -0.18), (32.0, 26.0, 0.36), "cdi3_travertine_sci_fi", bucket="monolith")
    # Dark veined Nero Marquina inlaid ceremonial carpet runner leading straight into the astrolabe atrium!
    b.box((0.0, -2.5, 0.010), (7.6, 20.6, 0.020), "cdi3_nero_marquina", bucket="raw")
    for sx in (-3.92, +3.92):
        b.box((sx, -2.5, 0.016), (0.14, 20.6, 0.018), "mkhs_champagne_brass", bucket="fine")
        b.box((sx * 0.94, -2.5, 0.018), (0.05, 20.4, 0.014), "cdi2_emi_gold", bucket="raw")

    # TWIN SWEEPING CANTILEVERED FUTURISTIC ARCHITECTURAL WING BLADES (Andor Senate / Coruscant brutalist-luxury!)
    # Sculpted trapezoidal battered piers stepping dramatically outward as they soar to Z = 19.5 m!
    for sgn in (-1.0, 1.0):
        # Outer sweeping travertine cantilevered monolith wing (lofts cleanly upward and outward!)
        r_bot = [
            (sgn * 5.8, -6.2, 0.0), (sgn * 14.2, -6.2, 0.0),
            (sgn * 14.8, +10.8, 0.0), (sgn * 6.0, +10.8, 0.0),
        ]
        r_mid = [
            (sgn * 5.2, -8.4, 9.6), (sgn * 15.6, -7.8, 9.6),
            (sgn * 15.8, +11.4, 9.6), (sgn * 5.8, +11.4, 9.6),
        ]
        r_top = [
            (sgn * 6.8, -7.0, 18.8), (sgn * 14.8, -6.4, 18.8),
            (sgn * 15.0, +10.8, 18.8), (sgn * 6.8, +10.8, 18.8),
        ]
        if sgn < 0:
            r_bot, r_mid, r_top = list(reversed(r_bot)), list(reversed(r_mid)), list(reversed(r_top))
        b.loft_rings([r_bot, r_mid, r_top], mat="cdi3_travertine_sci_fi", bucket="mega", cap_start=True, cap_end=True)

        # Contrasting inlaid Nero Marquina horizontal architectural reveal bands & razor-sharp brushed-brass fins!
        for bz in (4.8, 9.6, 14.2):
            b.chamfer_box((sgn * 10.6, -7.9, bz), (9.2, 0.68, 0.42), cut=0.06, mat="cdi3_nero_marquina", bucket="struct")
            b.box((sgn * 10.6, -8.28, bz), (8.8, 0.08, 0.065), "cdi2_emi_gold", bucket="raw")
        # Diagonal swept champagne-brass architectural blade ribs slicing crisply across the wing face!
        for fi in range(5):
            fx = sgn * (7.2 + fi * 1.75)
            b.beam((fx, -6.45, 0.2), (fx + sgn * 0.45, -8.62, 9.6), 0.18, 0.56, "mkhs_champagne_brass", bucket="plate")
            b.beam((fx + sgn * 0.45, -8.62, 9.6), (fx + sgn * 0.15, -7.25, 18.6), 0.16, 0.48, "mkhs_champagne_brass", bucket="plate")
        # Deep recessed opaque futuristic vertical louver slit inside each wing (ZERO glass!)
        b.box((sgn * 10.2, -7.45, 9.6), (3.8, 0.18, 14.2), "cdi_dark_recess", bucket="plate")
        # Upper cantilevered wing crown fin
        b.chamfer_box((sgn * 10.8, +1.8, 19.25), (8.8, 18.4, 0.65), cut=0.12, mat="cdi3_nero_marquina", bucket="struct")

    # MONUMENTAL CANTILEVERED FUTURISTIC ATRIUM BROW & SOARING CURVED BRASS CELESTIAL LATTICE VAULT (Z = 0 -> 26.0 m!)
    b.chamfer_box((0.0, -7.8, 8.8), (14.4, 3.6, 2.2), cut=0.22, mat="cdi3_nero_marquina", bucket="mega")
    b.box((0.0, -9.64, 7.82), (13.6, 0.10, 0.10), "cdi2_emi_gold", bucket="raw")
    b.box((0.0, -9.64, 9.78), (13.6, 0.10, 0.08), "cdi2_emi_gold", bucket="raw")
    # Curved vaulted champagne-brass celestial lattice dome atrium spanning cleanly between both wings (ZERO glass!)
    for ri in range(7):
        ry = -6.8 + ri * 2.75
        for ai in range(12):
            a = math.pi * (ai + 0.5) / 12.0
            ax = math.cos(a) * 6.8
            az = 14.8 + math.sin(a) * 9.8
            b.chamfer_box((ax, ry, az), (0.44, 0.42, 2.05), cut=0.05, mat="mkhs_champagne_brass", bucket="plate",
                          rot=(0.0, -a, 0.0))
        if ri < 6:
            my = ry + 1.375
            for ai in (1, 3, 5, 7, 9):
                a = math.pi * (ai + 0.5) / 10.0
                gx = math.cos(a) * 6.55
                gz = 14.8 + math.sin(a) * 9.55
                b.box((gx, my, gz), (0.10, 2.48, 0.24), "mkhs_champagne_brass", bucket="mech", rot=(0.0, -a, 0.0))
    # Sculpted hovering Concord gilded halo ring crowning the apex at Z = 25.4 m!
    b.ring((0.0, +1.2, 25.2), 4.6, 3.8, 0.48, "mkhs_champagne_brass", segs=32, bucket="plate")
    b.ring((0.0, +1.2, 24.92), 4.4, 4.0, 0.12, "cdi2_emi_gold", segs=32, bucket="raw")

    # Back enclosing curved luxury diplomatic hall wall (Y = +10.8 m) with monumental indoor feature wall!
    b.box((0.0, +10.8, 10.0), (14.4, 0.65, 20.0), "cdi3_travertine_sci_fi", bucket="monolith")
    b.box((0.0, +10.42, 13.5), (12.8, 0.14, 11.0), "cdi_dark_recess", bucket="plate")
    for vx in (-4.8, -2.4, 0.0, +2.4, +4.8):
        b.box((vx, +10.30, 13.5), (0.24, 0.36, 11.2), "mkhs_champagne_brass", bucket="plate")
    # Dramatic open champagne-brass sun-screen clerestory lattice filling the arched vault opening ABOVE the brow beam (`Z = 10..23.5 m`, ZERO glass!)
    for fx in (-4.5, -2.25, 0.0, +2.25, +4.5):
        b.box((fx, -6.52, 16.0), (0.18, 0.38, 12.2), "mkhs_champagne_brass", bucket="plate")
    for fz in (12.4, 15.6, 18.8):
        b.box((0.0, -6.52, fz), (12.2, 0.34, 0.22), "mkhs_champagne_brass", bucket="plate")
        b.box((0.0, -6.68, fz), (11.8, 0.06, 0.05), "cdi2_emi_gold", bucket="raw")
    b.include_part(mkhs.build_mkhs_indoor_water_wall_feature_4m, loc=(0.0, +9.9, 0.0), scale=1.35)

    # OPULENT `mkhs_` HIGH-SOCIETY KITBASHING INSIDE THE SUNLIT ATRIUM & STEPPED PLAZA COURT!
    b.include_part(mkhs.build_mkhs_gilded_astrolabe_sculpture_4m, loc=(0.0, +1.8, 0.0), scale=1.18)
    b.include_part(mkhs.build_mkhs_ornate_halo_chandelier_4m, loc=(0.0, +1.8, 16.5), scale=1.25)
    b.include_part(mkhs.build_mkhs_reflecting_pool_jet_basin_4m, loc=(-9.4, -10.2, 0.0), scale=1.08)
    b.include_part(mkhs.build_mkhs_reflecting_pool_jet_basin_4m, loc=(+9.4, -10.2, 0.0), scale=1.08)
    b.include_part(mkhs.build_mkhs_ceremonial_banner_pylon_6m, loc=(-14.2, -11.4, 0.0), scale=1.05)
    b.include_part(mkhs.build_mkhs_ceremonial_banner_pylon_6m, loc=(+14.2, -11.4, 0.0), scale=1.05)
    b.include_part(mkhs.build_mkhs_sculpted_olive_tree_planter_3m, loc=(-5.6, -10.6, 0.0), scale=0.88)
    b.include_part(mkhs.build_mkhs_sculpted_olive_tree_planter_3m, loc=(+5.6, -10.6, 0.0), scale=0.88)
    b.include_part(mkhs.build_mkhs_holo_art_pedestal_2m, loc=(-4.4, +5.4, 0.0), scale=1.0)
    b.include_part(mkhs.build_mkhs_holo_art_pedestal_2m, loc=(+4.4, +5.4, 0.0), scale=1.0)
    b.include_part(mkhs.build_mkhs_velvet_stanchion_barrier_3m, loc=(-4.2, -3.4, 0.0), rot_deg=(0.0, 0.0, 90.0))
    b.include_part(mkhs.build_mkhs_velvet_stanchion_barrier_3m, loc=(+4.2, -3.4, 0.0), rot_deg=(0.0, 0.0, 90.0))

    # Crisp Dedicated 2K `EMBASSY PAVILION` Sign in Nero Marquina & Champagne Brass!
    b.add_backed_sign((0.0, -9.72, 8.80), 6.8, 1.32, atlas="urban", region="embassy_pavilion",
                      facing="-Y", frame_mat="mkhs_champagne_brass", emi_mat="cdi2_emi_gold", depth=0.18)

    # Wave 6C Tier-3 High-Society Diplomatic Pavilion Pass (brass anchor flanges, astrolabe holo collar & corner relief!)
    cdi.add_tier3_stratified_building_dress(
        b, W=32.0, D=26.0, H=26.0, wealth_tier="upscale",
        palette_overrides={"hull": "cdi3_travertine_sci_fi", "frame": "mkhs_champagne_brass", "accent": "mkhs_champagne_brass", "emi_warm": "cdi2_emi_gold"},
        portals=[(0.0, -6.2, 0.0, 10.4, 7.4)],
        column_bases=[(-6.0, -6.2, 0.0), (+6.0, -6.2, 0.0)],
        holo_emitters=[(0.0, +1.8, 0.03, 0.36)],
        corner_wall_x=14.6, corner_wall_y=11.0, corner_height=10.5,
        mfd_tile="nav_starchart",
    )
    b.sanitize_opaque_nanite_slots(default_opaque="mkhs_champagne_brass")


# ---------------------------------------------------------------------------
# 5. `cdi3_elevated_tram_maglev_transfer_hub_32m` (32x20x16m — Twin-Tier Tram & Maglev Hub, ZERO Cars!)
# ---------------------------------------------------------------------------
def build_cdi3_elevated_tram_maglev_transfer_hub_32m(b: CityDiversityBuilderW3) -> None:
    """Two-level open-air futuristic civic rail transit interchange:
      - Street Level (Z = 0.0 m): Articulated Street Tram boarding pavilion + berthed low-floor sci-fi tram (`mktr_`)
      - Elevated Deck (Z = +7.5 m): Sleek Elevated Maglev Express Station + berthed bullet maglev train + glass PSDs (`mktr_`)
      - Vertical Circulation: Illuminated escalators, grand stair & central panoramic glass turbolift!
      STRICTLY ZERO road cars / hovercars!"""
    b.add_foundation_skirt(32.0, 20.0, mat="cdi_brutalist_concrete", batter=0.50)

    # ---- LEVEL 1 (Z = 0.0 m): STREET-LEVEL ARTICULATED TRAM CONCOURSE ----
    b.box((0.0, 0.0, -0.18), (32.0, 20.0, 0.36), "mktr_station_concrete_deck", bucket="monolith")
    # Flush guided electric street-tram track bed running East-West along South front (Y = -7.6 m)
    b.box((0.0, -7.6, 0.008), (32.0, 3.6, 0.016), "cdi_terrazzo_dark", bucket="raw")
    for ry in (-8.35, -6.85):
        b.box((0.0, ry, 0.022), (32.0, 0.10, 0.032), "mk_chrome", bucket="fine")
    b.box((0.0, -7.6, 0.018), (32.0, 0.22, 0.016), "mktr_emissive_mag_cyan", bucket="raw")

    # 1. Berthed Low-Floor Futuristic Articulated Street Tram (`mktr_street_tram_articulated_car_12m`)!
    b.include_part(mktr.build_mktr_street_tram_articulated_car_12m, loc=(-5.8, -7.6, 0.04), rot_deg=(0.0, 0.0, 0.0))
    # 2. Street-Level Tram Boarding Platform & Canopy Shelter (`Y = -3.8 m`, facing South toward tram!)
    b.include_part(
        mktr.build_mktr_tram_boarding_canopy_shelter_10m, loc=(+7.8, -3.5, 0.0), rot_deg=(0.0, 0.0, 0.0),
        signage_override={"sector_07_transit": ("urban", "tram_concourse")},
    )
    for tx in (-10.0, -2.0, +6.0):
        b.include_part(mktr.build_mktr_tactile_platform_edge_strip_8m, loc=(tx, -5.05, 0.0))
    # 3. Contactless Fare Gate Bank, Ticket Kiosks & Route Map Wall on Lower Concourse (`Y = +0.5..+3.5`)
    b.include_part(mktr.build_mktr_contactless_fare_gate_bank_6m, loc=(-9.4, -1.6, 0.0))
    b.include_part(mktr.build_mktr_ticket_holo_kiosk_2m, loc=(-13.8, -2.2, 0.0))
    b.include_part(mktr.build_mktr_ticket_holo_kiosk_2m, loc=(+13.8, -2.2, 0.0))
    b.include_part(
        mktr.build_mktr_transit_route_map_wall_4m, loc=(-11.2, +4.4, 0.0),
        signage_override={"sector_07_transit": ("urban", "tram_concourse")},
    )
    b.include_part(mktr.build_mktr_charging_dock_bollard_2m, loc=(-13.6, -5.4, 0.0))

    # ---- VERTICAL CIRCULATION (Z = 0.0 m <-> +7.5 m): Escalators + Grand Stair + Open Truss Turbolift! ----
    b.add_escalator_flight((+7.2, +0.2), 0.0, 7.5, 11.4, width=2.0, rot_z_deg=90.0, emi_mat="mktr_emissive_mag_cyan", glass_balustrade=False)
    b.add_escalator_flight((+7.2, +2.7), 0.0, 7.5, 11.4, width=2.0, rot_z_deg=90.0, emi_mat="cdi_emi_warm", glass_balustrade=False)
    b.add_walkable_stair_flight(
        (+7.2, +5.2), 0.0, 7.5, 11.4, 2.4, rot_z_deg=90.0,
        tread_mat="mktr_station_concrete_deck", stringer_mat="cdi_pearl_titanium",
        rail_mat="mktr_maglev_livery_teal", glass_rail=False, emi_mat="mktr_emissive_mag_cyan",
    )
    # Central Open Titanium-Truss Turbolift Shaft (`X = +11.4, Y = +1.8, Z = 0..+11.8 m`, ZERO glass!)
    for sx in (-1.85, +1.85):
        for sy in (-1.85, +1.85):
            b.box((+11.4 + sx, +1.8 + sy, 5.9), (0.24, 0.24, 11.8), "cdi_pearl_titanium", bucket="struct")
    for hz in (2.4, 5.2, 8.0, 10.8):
        for sx in (-1.85, +1.85):
            b.box((+11.4 + sx, +1.8, hz), (0.08, 3.6, 0.09), "cdi_slate_titanium", bucket="mech")
    b.include_part(mktr.build_mktr_panoramic_turbolift_car_4m, loc=(+11.4, +1.8, 3.4), scale=0.92)

    # ---- LEVEL 2 (Z = +7.5 m): ELEVATED MAGLEV EXPRESS STATION DECK ----
    deck_z = 7.5
    # Sculptural Y-tapered Maglev Support Pylons (`mktr_magrail_power_collector_pylon_6m`) carrying the elevated viaduct!
    for px in (-13.0, -4.4, +4.4, +13.0):
        b.include_part(mktr.build_mktr_magrail_power_collector_pylon_6m, loc=(px, +7.0, 0.0), scale=(1.0, 1.0, 1.05))
        b.beam((px, -2.6, 0.0), (px, -3.2, deck_z - 0.35), 0.72, 0.84, "cdi_pearl_titanium", bucket="mega")
        b.beam((px, -2.6, 3.2), (px, +0.4, deck_z - 0.35), 0.48, 0.62, "cdi_slate_titanium", bucket="struct")

    # Elevated Station Concourse Deck Slab (cleanly cut around the escalator/stair well X in [-4.4, +7.4], Y in [-1.2, +6.6]!)
    b.chamfer_box((0.0, -2.9, deck_z - 0.28), (32.0, 3.6, 0.56), cut=0.10, mat="cdi_pearl_titanium", bucket="struct")
    b.chamfer_box((-10.2, +2.0, deck_z - 0.28), (11.6, 6.4, 0.56), cut=0.08, mat="mktr_station_concrete_deck", bucket="struct")
    b.chamfer_box((+11.7, +2.0, deck_z - 0.28), (8.6, 6.4, 0.56), cut=0.08, mat="mktr_station_concrete_deck", bucket="struct")
    # Glowing cyan edge strip + 100% opaque tension-cable safety balustrade along South rim of elevated platform!
    b.box((0.0, -4.72, deck_z - 0.28), (31.6, 0.10, 0.08), "mktr_emissive_mag_cyan", bucket="raw")
    b.add_glass_balustrade_run((-15.6, -4.55, deck_z), (+15.6, -4.55, deck_z),
                               height=1.10, post_mat="cdi_pearl_titanium", rail_mat="mktr_maglev_livery_teal",
                               glass_mat=None, emi_mat="mktr_emissive_mag_cyan")
    b.add_glass_balustrade_run((-4.3, -1.15, deck_z), (+7.3, -1.15, deck_z), height=1.05, post_mat="cdi_pearl_titanium", rail_mat="mktr_maglev_livery_teal", glass_mat=None)

    # Elevated Maglev Viaduct Guideway Beams spanning full 32m width at Y = +7.4 m, Z = +5.6..+7.6 m!
    b.include_part(mktr.build_mktr_elevated_magrail_track_beam_16m, loc=(-8.0, +7.4, 5.45))
    b.include_part(mktr.build_mktr_elevated_magrail_track_beam_16m, loc=(+8.0, +7.4, 5.45))
    b.include_part(mktr.build_mktr_maglev_lead_cab_car_14m, loc=(+7.4, +7.4, 7.62), rot_deg=(0.0, 0.0, 0.0))
    b.include_part(mktr.build_mktr_maglev_passenger_coach_14m, loc=(-7.2, +7.4, 7.62), rot_deg=(0.0, 0.0, 0.0))

    # Automated Platform Screen Doors (PSDs) along elevated platform edge (`Y = +5.1 m, Z = +7.5 m`)!
    for px in (-10.2, +11.6):
        b.include_part(
            mktr.build_mktr_platform_screen_door_bay_8m, loc=(px, +5.10, deck_z), rot_deg=(0.0, 0.0, 0.0),
            signage_override={"sector_07_transit": ("urban", "maglev_line_02")},
        )
    # Acoustic noise barriers along rear edge of elevated viaduct (`Y = +9.45 m, Z = +7.5 m`)
    for nx in (-12.0, -4.0, +4.0, +12.0):
        b.include_part(mktr.build_mktr_acoustic_glass_noise_barrier_8m, loc=(nx, +9.45, deck_z), rot_deg=(0.0, 0.0, 180.0))
    b.include_part(
        mktr.build_mktr_overhead_departure_gantry_8m, loc=(-10.2, +1.4, deck_z),
        signage_override={"sector_07_transit": ("urban", "maglev_line_02")},
    )
    b.include_part(mktr.build_mktr_emergency_comm_pillar_2m, loc=(-5.2, -3.4, deck_z))
    b.include_part(
        mktr.build_mktr_platform_bench_and_shelter_6m, loc=(-10.4, -2.6, deck_z), rot_deg=(0.0, 0.0, 180.0),
        signage_override={"sector_07_transit": ("urban", "express_transit_lvl2")},
    )

    # SOARING SWEEPING AEROSPACE WING CANOPY ROOF COVERING THE ELEVATED MAGLEV STATION (Z = +12.8..+16.0 m!)
    for rx in (-13.6, -6.8, 0.0, +6.8, +13.6):
        b.beam((rx, +9.4, deck_z), (rx, +9.6, 13.8), 0.56, 0.74, "cdi_pearl_titanium", bucket="struct")
        b.beam((rx, +9.6, 13.8), (rx, +2.4, 15.8), 0.52, 0.68, "cdi_pearl_titanium", bucket="struct")
        b.beam((rx, +2.4, 15.8), (rx, -5.2, 13.6), 0.44, 0.58, "cdi_pearl_titanium", bucket="struct")
        b.beam((rx, -4.4, deck_z), (rx, -4.8, 13.6), 0.36, 0.48, "cdi_slate_titanium", bucket="mech")
        b.box((rx, +2.4, 15.32), (0.14, 12.6, 0.06), "cdi_emi_warm", bucket="raw")
    # Aerodynamic opaque titanium sun-louver canopy blades (ZERO glass!)
    for ly in (-3.6, -1.6, +0.4, +4.4, +6.4, +8.2):
        tilt = math.radians(+16.0 if ly < 2.4 else -15.5)
        b.box((0.0, ly, 14.85 if ly < 2.4 else 14.95), (31.4, 0.78, 0.12), "cdi_pearl_titanium", bucket="mech", rot=(tilt, 0.0, 0.0))
    b.chamfer_box((0.0, +2.4, 15.92), (31.8, 1.25, 0.38), cut=0.08, mat="mktr_maglev_livery_teal", bucket="struct")

    # CRISP DEDICATED 2K TRANSIT FASCIA SIGNAGE ON SOLID BACKING PLATES!
    b.add_backed_sign((-6.8, -4.86, 7.45), 6.2, 1.18, atlas="urban", region="tram_concourse",
                      facing="-Y", frame_mat="cdi_slate_titanium", emi_mat="cdi_emi_amber", depth=0.16)
    b.add_backed_sign((+6.8, -4.86, 7.45), 6.2, 1.18, atlas="urban", region="maglev_line_02",
                      facing="-Y", frame_mat="cdi_slate_titanium", emi_mat="mktr_emissive_mag_cyan", depth=0.16)
    b.add_backed_sign((0.0, -5.25, 13.45), 6.4, 1.24, atlas="urban", region="maglev_line_02",
                      facing="-Y", frame_mat="mktr_maglev_livery_teal", emi_mat="mktr_emissive_mag_cyan", depth=0.18)

    # Wave 6C Tier-3 Practical Dual-Rail Transit Hub Pass (pier anchor collars, power junction boxes, drain trenches!)
    cdi.add_tier3_stratified_building_dress(
        b, W=32.0, D=20.0, H=16.0, wealth_tier="mid_tier",
        palette_overrides={"hull": "cdi_pearl_titanium", "accent": "mktr_maglev_livery_teal"},
        portals=None,
        column_bases=[(px, -2.6, 0.0) for px in (-13.0, -4.4, +4.4, +13.0)],
        corner_relief=False,  # Open-air viaduct pavilion — attach power-bus & drain hardware directly to piers/deck below!
        mfd_tile="flight_departures",
    )
    ad = cdi.make_cdi_t3_adapter(b, palette_overrides={"accent": "mktr_maglev_livery_teal"})
    for px in (-13.0, +13.0):
        t3.add_cable_gland_junction_box(
            ad, center=(px, -2.98, 1.85), width=0.30, height=0.24, depth=0.09, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, 0.0), box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
        )
        t3.add_industrial_toggle_breaker_panel(
            ad, center=(px, -2.98, 1.25), width=0.36, height=0.26, depth=0.048, cols=4, rows=2,
            rot=(0.0, 0.0, 0.0), panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_cyan",
        )
    t3.add_grated_trench_frame(
        ad, center=(0.0, -5.65, -0.02), length=10.0, width=0.34, depth=0.05, bar_pitch=0.08,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_slate_titanium")


# ---------------------------------------------------------------------------
# 6. `cdi3_harbor_maritime_guildhouse_28m` (28x20x22m — Sci-Fi Hydro-Port & Maritime Operations Guild)
# ---------------------------------------------------------------------------
def build_cdi3_harbor_maritime_guildhouse_28m(b: CityDiversityBuilderW3) -> None:
    """100% Grounded Sci-Fi Hydro-Port & Maritime Operations Guild (ZERO 1920s red-brick warehouse!):
    sloped armored marine-titanium & poured composite-concrete coastal operations hull, cantilevered
    high-vis maritime orange hydro-cargo gantry crane, slanted aerospace harbor control bridge tower,
    seawall stone steps & open East hydro-craft drydock bay containing a sleek coastal hydrofoil skiff!"""
    b.add_foundation_skirt(28.0, 20.0, mat="cdi3_hydro_alloy_dark", batter=0.55)

    # Reinforced coastal concrete/alloy seawall wharf deck (Z = 0.0 m) + stepped stone seawall apron along -Y!
    b.box((0.0, +0.6, -0.18), (28.0, 18.8, 0.36), "cdi3_composite_concrete", bucket="monolith")
    # Stepped seawall dock apron & safety mooring curb along South waterfront (`Y = -8.8..-10.0 m`)
    for si in range(3):
        b.chamfer_box((0.0, -9.0 - si * 0.34, -0.08 - si * 0.16), (28.0, 0.40, 0.20), cut=0.03, mat="cdi3_hydro_alloy_dark", bucket="struct")
    b.include_part(mku.build_mku_battered_concrete_bollard_row_4m, loc=(-10.6, -9.15, 0.0), scale=0.88)
    b.include_part(mku.build_mku_battered_concrete_bollard_row_4m, loc=(+10.6, -9.15, 0.0), scale=0.88)

    # ---- WEST WING (X in [-13.8, -0.4]): ARMORED HYDRO-PORT OPERATIONS HALL & CANTILEVERED CONTROL BRIDGE ----
    # Sloped battered armored marine-titanium hull shell split cleanly by floor (1F: 0..4.8m, 2F: 4.8..11.2m, ZERO glass!)
    b.add_wall_with_openings(
        (-7.1, -7.6 + 0.17, 0.0), 13.4, 4.8, facing="-Y",
        openings=[
            {"pos": -1.4, "w": 5.0, "z0": 0.0, "z1": 4.0, "kind": "door"},
            {"pos": +3.8, "w": 3.4, "z0": 1.1, "z1": 3.6, "kind": "window", "mullions": 2},
        ],
        wall_mat="cdi3_marine_titanium", frame_mat="cdi3_hydro_alloy_dark",
        glass_mat=None, emi_mat="cdi_emi_amber",
    )
    b.add_wall_with_openings(
        (-7.1, -7.6 + 0.17, 4.8), 13.4, 6.4, facing="-Y",
        openings=[
            {"pos": 0.0, "w": 9.8, "z0": 0.8, "z1": 4.4, "kind": "window", "mullions": 4},
        ],
        wall_mat="cdi3_marine_titanium", frame_mat="cdi3_hydro_alloy_dark",
        glass_mat=None, emi_mat="cdi3_emi_solar_cyan",
    )
    # Deep armored flanking & rear walls enclosing the operations hall
    b.box((-13.63, +1.0, 5.6), (0.44, 17.2, 11.2), "cdi3_marine_titanium", bucket="monolith")
    b.box((-0.57, +1.0, 5.6), (0.44, 17.2, 11.2), "cdi3_composite_concrete", bucket="monolith")
    b.box((-7.1, +9.43, 5.6), (13.4, 0.44, 11.2), "cdi3_composite_concrete", bucket="monolith")
    b.box((-7.1, +1.0, 11.2), (13.6, 17.4, 0.56), "cdi3_hydro_alloy_dark", bucket="struct")

    # Subtle coastal thermo-cedar slatted cantilevered wharf soffit canopy projecting over the West entrance
    b.chamfer_box((-7.1, -8.45, 4.35), (12.4, 2.2, 0.34), cut=0.06, mat="cdi3_hydro_alloy_dark", bucket="plate")
    for li in range(18):
        b.box((-12.8 + li * 0.67, -8.40, 4.14), (0.44, 1.9, 0.08), "cdi3_cedar_slat_trim", bucket="mech")
    b.box((-7.1, -9.45, 4.24), (11.6, 0.08, 0.06), "cdi_emi_warm", bucket="raw")
    # Sloped external heavy armored buttress ribs down West hull
    for ry in (-7.2, -2.4, +2.4, +7.2):
        b.beam((-14.1, ry, 0.0), (-13.7, ry, 11.2), 0.52, 0.72, "cdi3_hydro_alloy_dark", bucket="mega")

    # CANTILEVERED AEROSPACE HARBOR CONTROL BRIDGE TOWER crowning the West Wing (`Z = 11.2 -> 19.6 m`, mast to `22.0 m`)!
    b.add_tapered_box((-8.4, +1.2, 13.4), (7.6, 8.8), (6.4, 7.2), 4.4, mat="cdi3_composite_concrete", bucket="mega")
    b.add_tapered_box((-8.4, -0.4, 17.4), (7.8, 7.6), (9.6, 9.6), 3.6, mat="cdi3_marine_titanium", bucket="struct")
    # Wraparound canted opaque recessed dark aerospace control bridge visor + cyan console reveal (ZERO glass!)
    b.box((-8.4, -4.62, 17.55), (8.2, 0.14, 2.15), "cdi_dark_recess", bucket="plate", rot=(math.radians(-16.0), 0.0, 0.0))
    b.box((-8.4, -4.68, 17.05), (7.6, 0.05, 0.12), "cdi3_emi_solar_cyan", bucket="raw", rot=(math.radians(-16.0), 0.0, 0.0))
    for mx in (-11.6, -9.8, -7.0, -5.2):
        b.box((mx, -4.68, 17.55), (0.14, 0.24, 2.25), "cdi3_hydro_alloy_dark", bucket="mech", rot=(math.radians(-16.0), 0.0, 0.0))
    b.chamfer_box((-8.4, -0.4, 19.35), (10.0, 10.0, 0.42), cut=0.10, mat="cdi3_hydro_alloy_dark", bucket="struct")
    b.box((-8.4, -5.36, 19.28), (9.2, 0.10, 0.08), "cdi3_emi_solar_cyan", bucket="raw")
    # Rooftop Coastal Sensor & Beacon Mast (`Z = 19.5..22.0 m`)
    b.cylinder((-10.8, +1.8, 20.6), 0.22, 2.4, "cdi3_hydro_accent_orange", segs=12, bucket="mech", r_top=0.10)
    b.sphere((-10.8, +1.8, 21.85), 0.18, "cdi_emi_amber", u_segs=12, v_segs=8)
    b.include_part(mk.build_mk_comms_dish_assembly, loc=(-6.2, +1.8, 19.55), scale=1.05)

    # ---- EAST WING (X in [-0.4, +13.8]): MASSIVE OPEN HYDRO-CRAFT DRYDOCK BAY & CANTILEVERED HYDRO-CRANE GANTRY ----
    b.add_wall_with_openings(
        (+6.7, -7.6 + 0.17, 0.0), 14.2, 12.8, facing="-Y",
        openings=[{"pos": 0.0, "w": 9.4, "z0": 0.0, "z1": 6.4, "kind": "door"}],
        wall_mat="cdi3_composite_concrete", frame_mat="cdi3_hydro_alloy_dark", glass_mat=None, emi_mat="cdi_emi_amber",
    )
    b.box((+13.63, +1.0, 6.4), (0.44, 17.2, 12.8), "cdi3_marine_titanium", bucket="monolith")
    b.box((+6.7, +9.43, 6.4), (14.2, 0.44, 12.8), "cdi3_composite_concrete", bucket="monolith")
    b.box((+6.7, +1.0, 12.8), (14.4, 17.4, 0.56), "cdi3_hydro_alloy_dark", bucket="struct")
    # High-vis maritime orange hazard framing beams around the open drydock portal
    b.chamfer_box((+6.7, -7.72, 6.62), (10.2, 0.48, 0.46), cut=0.06, mat="cdi3_hydro_accent_orange", bucket="plate")
    # Recessed drydock drainage slipway grating channel inside drydock floor (100% opaque, ZERO translucent water!)
    b.box((+6.7, +1.4, 0.012), (6.4, 13.8, 0.02), "cdi_terrazzo_dark", bucket="plate")
    b.box((+6.7, +1.4, 0.024), (2.2, 13.0, 0.015), "cdi_steel_grate", bucket="raw")
    for sx_g in (-3.15, +3.15):
        b.box((+6.7 + sx_g, +1.4, 0.024), (0.08, 13.4, 0.015), "cdi3_emi_solar_cyan", bucket="raw")
    for cy in (-2.4, +3.2):
        b.chamfer_box((+6.7, cy, 0.42), (4.6, 0.58, 0.82), cut=0.06, mat="cdi3_hydro_alloy_dark", bucket="mech")
        b.box((+6.7, cy, 0.88), (4.2, 0.36, 0.14), "cdi3_hydro_accent_orange", bucket="mech")
    # Sleek futuristic coastal hydrofoil patrol/cargo skiff hull perched inside drydock (`Y = -4.2..+5.4`)!
    b.push_xform(Matrix.Translation(Vector((+6.7, +0.6, 1.85))) @ Matrix.Rotation(math.radians(-90.0), 4, "Z"))
    b.add_tapered_box((0.0, 0.0, 0.0), (9.2, 3.6), (7.6, 2.8), 1.45, mat="cdi_pearl_titanium", bucket="smooth")
    b.add_tapered_box((-1.2, 0.0, 1.15), (4.4, 2.4), (3.0, 1.9), 1.05, mat="cdi3_marine_titanium", bucket="plate")
    b.box((+0.45, 0.0, 1.22), (1.35, 1.95, 0.72), "cdi3_hydro_alloy_dark", bucket="plate", rot=(0.0, math.radians(24.0), 0.0))
    b.box((+0.82, 0.0, 1.38), (0.08, 1.65, 0.10), "cdi3_emi_solar_cyan", bucket="raw", rot=(0.0, math.radians(24.0), 0.0))
    for sy in (-1.55, +1.55):
        b.cylinder((-4.4, sy * 0.62, 0.15), 0.42, 1.4, "cdi3_hydro_alloy_dark", segs=16, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((-5.12, sy * 0.62, 0.15), 0.30, 0.12, "cdi3_emi_solar_cyan", segs=16, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    b.pop_xform()

    # DRAMATIC HIGH-VIS MARITIME ORANGE CANTILEVERED HYDRO-CARGO GANTRY CRANE projecting boldly at Z = +13.5..18.4 m!
    for lx in (+1.8, +11.6):
        b.beam((lx, +2.6, 13.0), (lx, -1.8, 18.2), 0.48, 0.56, "cdi3_hydro_accent_orange", bucket="struct")
        b.beam((lx, -6.2, 13.0), (lx, -1.8, 18.2), 0.48, 0.56, "cdi3_hydro_accent_orange", bucket="struct")
    for gx in (+1.8, +11.6):
        b.ibeam((gx, -12.4, 15.8), (gx, +5.2, 15.8), 0.64, 0.42, mat="cdi3_hydro_accent_orange")
        b.beam((gx, -1.8, 18.2), (gx, -11.6, 16.0), 0.14, 0.14, "cdi3_hydro_alloy_dark", bucket="mech")
        b.beam((gx, -1.8, 18.2), (gx, +4.8, 16.0), 0.14, 0.14, "cdi3_hydro_alloy_dark", bucket="mech")
    b.ibeam((+1.6, -9.2, 15.5), (+11.8, -9.2, 15.5), 0.52, 0.36, mat="cdi3_hydro_alloy_dark")
    b.chamfer_box((+6.7, -9.2, 15.25), (2.4, 1.4, 0.65), cut=0.06, mat="cdi3_hydro_accent_orange", bucket="mech")
    for sx in (-0.72, +0.72):
        b.tube((+6.7 + sx, -9.2, 14.9), (+6.7 + sx, -9.2, 10.6), 0.035, "mk_chrome", segs=8)
    b.chamfer_box((+6.7, -9.2, 10.3), (2.2, 1.2, 0.42), cut=0.06, mat="mk_hazard_yellow", bucket="plate")

    # Wharfside cargo clusters & marine service props
    b.include_part(mkf.build_mkf_strapped_cargo_cluster, loc=(-12.0, -7.8, 0.0), scale=0.82)
    b.include_part(mku.build_mku_oil_drum_spill_cluster_2m, loc=(+12.2, -7.8, 0.0), scale=0.88)

    # Crisp Dedicated 2K `HARBOR GUILD` Fascia Sign on Solid Backing Plate!
    b.add_backed_sign((-7.1, -7.84, 10.2), 6.4, 1.24, atlas="urban", region="harbor_guild",
                      facing="-Y", frame_mat="cdi3_hydro_alloy_dark", emi_mat="cdi_emi_amber", depth=0.18)
    b.add_backed_sign((+6.7, -7.92, 8.2), 5.6, 1.08, atlas="urban", region="harbor_guild",
                      facing="-Y", frame_mat="cdi3_hydro_alloy_dark", emi_mat="cdi3_emi_solar_cyan", depth=0.16)

    # Wave 6C Tier-3 Working-Class Maritime Operations Guild Pass (strobes, tie-down D-rings, hydraulic cradle rams & corner relief!)
    cdi.add_tier3_stratified_building_dress(
        b, W=28.0, D=20.0, H=22.0, wealth_tier="working_class",
        palette_overrides={**cdi.CDI_T3_WEALTH_PALETTES["working_class"], "hull": "cdi3_marine_titanium", "gunmetal": "cdi3_hydro_alloy_dark", "accent": "cdi3_hydro_accent_orange"},
        portals=[(-8.5, -7.43, 0.0, 5.0, 4.0), (+6.7, -7.43, 0.0, 9.4, 6.4)],
        corner_wall_x=13.7, corner_wall_y=9.45, corner_height=11.0,
        mfd_tile="cargo_manifest",
    )
    ad = cdi.make_cdi_t3_adapter(b, palette_overrides={**cdi.CDI_T3_WEALTH_PALETTES["working_class"], "gunmetal": "cdi3_hydro_alloy_dark", "accent": "cdi3_hydro_accent_orange"})
    # Recessed maritime mooring tie-down D-rings along South wharf apron & hydraulic cradle pistons inside drydock
    for tx in (-4.8, -1.2, +1.4, +11.6):
        t3.add_tie_down_d_ring_recess(
            ad, center=(tx, -8.35, 0.01), size=0.28, depth=0.04, ring_r=0.075,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
        )
    for cy in (-2.4, +3.2):
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(+4.4, cy, 0.15), p1=(+4.9, cy, 0.92),
            barrel_r=0.055, extend_frac=0.45, stages=2, barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome",
        )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi3_hydro_alloy_dark")


# ===========================================================================
# GROUP B — 6 BRAND-NEW ENTERABLE MULTI-FLOOR WALKABLE SCI-FI GAMEPLAY INTERIORS
# ===========================================================================

# ---------------------------------------------------------------------------
# 7. `cdi3_interior_concord_security_precinct_20m` (20x18x9m, 2F: Z=0 <-> +4.2m)
# ---------------------------------------------------------------------------
def build_cdi3_interior_concord_security_precinct_20m(
    b: CityDiversityBuilderW3,
    *,
    cutaway_roof: bool = False,
) -> None:
    """2F Concord Security Sector 04 Precinct HQ: open front intake desk, glowing holographic
    sector map table, West tactical armory locker wall, East 2 secure holding cells with
    translucent amber energy-field bars, wide 2.15m stair up to 2F Chief's briefing deck!"""
    W, D, H = 20.0, 18.0, 9.0
    Z2 = 4.2
    hw, hd = W * 0.5, D * 0.5
    b.add_foundation_skirt(W, D, mat="cdi3_precinct_navy", batter=0.42)

    # Polished dark slate ground floor deck + inlaid Concord cyan perimeter guidance strips
    b.box((0.0, 0.0, -0.18), (W, D, 0.36), "cdi_terrazzo_dark", bucket="monolith")
    b.box((0.0, -4.6, 0.008), (4.6, 8.8, 0.016), "cdi3_precinct_ceramic", bucket="raw")
    for sx in (-2.35, +2.35):
        b.box((sx, -4.6, 0.014), (0.08, 8.6, 0.014), "cdi3_emi_solar_cyan", bucket="raw")

    # ---- EXTERIOR & INTERIOR OPAQUE THICK WALLS (WALL_T = 0.34 m, cleanly split by floor!) ----
    H_cut = (Z2 + 3.0) if cutaway_roof else H
    # South street wall (-Y = -8.83): 1F (0..Z2) + 2F (Z2..H_cut) cleanly separated (ZERO glass!)
    b.add_wall_with_openings(
        (0.0, -hd + WALL_T * 0.5, 0.0), W, Z2, facing="-Y",
        openings=[
            {"pos": -6.2, "w": 4.4, "z0": 1.0, "z1": 3.4, "kind": "window", "mullions": 2},
            {"pos": 0.0,  "w": 4.2, "z0": 0.0, "z1": 3.4, "kind": "door"},
            {"pos": +6.2, "w": 4.4, "z0": 1.0, "z1": 3.4, "kind": "window", "mullions": 2},
        ],
        wall_mat="cdi3_precinct_ceramic", frame_mat="cdi3_precinct_navy",
        glass_mat=None, emi_mat="cdi3_emi_solar_cyan",
    )
    b.add_wall_with_openings(
        (0.0, -hd + WALL_T * 0.5, Z2), W, H_cut - Z2, facing="-Y",
        openings=[
            {"pos": -6.0, "w": 4.6, "z0": 0.8, "z1": min(H_cut - Z2 - 0.3, 3.4), "kind": "window", "mullions": 2},
            {"pos": +6.0, "w": 4.6, "z0": 0.8, "z1": min(H_cut - Z2 - 0.3, 3.4), "kind": "window", "mullions": 2},
        ],
        wall_mat="cdi3_precinct_ceramic", frame_mat="cdi3_precinct_navy",
        glass_mat=None, emi_mat=None,
    )
    # West, East & North solid armored walls (with high clerestory louver bays for bright sunlit bullpen!)
    b.add_wall_with_openings(
        (-hw + WALL_T * 0.5, 0.0, 0.0), D - WALL_T * 2, H_cut, facing="-X",
        openings=[{"pos": 0.0, "w": 11.0, "z0": 5.0, "z1": min(H_cut - 0.3, 7.6), "kind": "window", "mullions": 4}],
        wall_mat="cdi3_precinct_ceramic", frame_mat="cdi3_precinct_navy", glass_mat=None, emi_mat=None,
    )
    b.add_wall_with_openings(
        (+hw - WALL_T * 0.5, 0.0, 0.0), D - WALL_T * 2, H_cut, facing="+X",
        openings=[{"pos": 0.0, "w": 11.0, "z0": 5.0, "z1": min(H_cut - 0.3, 7.6), "kind": "window", "mullions": 4}],
        wall_mat="cdi3_precinct_ceramic", frame_mat="cdi3_precinct_navy", glass_mat=None, emi_mat=None,
    )
    b.box((0.0, +hd - WALL_T * 0.5, (Z2 + 2.0 if cutaway_roof else H) * 0.5), (W, WALL_T, Z2 + 2.0 if cutaway_roof else H), "cdi3_precinct_ceramic", bucket="monolith")
    # Official Concord Navy exterior horizontal accent belt & cantilevered entrance canopy
    b.chamfer_box((0.0, -hd - 0.95, 3.85), (7.6, 2.2, 0.34), cut=0.06, mat="cdi3_precinct_navy", bucket="struct")
    b.box((0.0, -hd - 2.04, 3.82), (7.2, 0.08, 0.06), "cdi3_emi_solar_cyan", bucket="raw")
    b.add_backed_sign((0.0, -hd - 0.24, 4.72), 6.2, 1.18, atlas="urban", region="concord_security",
                      facing="-Y", frame_mat="cdi3_precinct_navy", emi_mat="cdi3_emi_solar_cyan", depth=0.16)

    # ---- GROUND FLOOR (Z = 0.0 m): INTAKE DESK, HOLO SECTOR MAP TABLE, ARMORY WALL & 2 ENERGY HOLDING CELLS ----
    # 1. Front Curved Concord Security Intake Desk (West-South: X = -5.6, Y = -5.4, facing +X/-Y)
    b.include_part(
        mkhs.build_mkhs_concierge_reception_desk_4m, loc=(-5.6, -5.6, 0.0), rot_deg=(0.0, 0.0, 28.0), scale=0.86,
        mat_remap={
            "mkhs_marble_pearl_ceramic": "cdi3_precinct_ceramic",
            "mkhs_dark_marble": "cdi3_precinct_navy",
            "mkhs_champagne_brass": "cdi_pearl_titanium",
            "mkhs_walnut_timber": "cdi_slate_titanium",
            "mkhs_emissive_champagne_warm": "cdi3_emi_solar_cyan",
        },
    )
    # 2. East Security Screening Portal (`mktr_luggage_security_scanner_3m`) tucked cleanly at East intake (+6.0, -5.8)
    b.include_part(mktr.build_mktr_luggage_security_scanner_3m, loc=(+6.0, -5.8, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=0.92)
    b.add_backed_sign((-5.6, -8.52, 2.65), 2.4, 0.48, atlas="urban", region="concord_security",
                      facing="+Y", frame_mat="cdi3_precinct_navy", emi_mat="cdi3_emi_solar_cyan", depth=0.08)

    # 3. CENTERPIECE GLOWING HOLOGRAPHIC SECTOR MAP TABLE (X = -0.2, Y = +0.2, Z = 0..1.95 m!)
    hx, hy = -0.2, +0.2
    b.cylinder((hx, hy, 0.14), 2.15, 0.28, "cdi3_precinct_navy", segs=24, bucket="plate")
    b.cylinder((hx, hy, 0.52), 1.45, 0.56, "cdi_slate_titanium", segs=24, bucket="struct")
    b.chamfer_box((hx, hy, 0.88), (3.85, 2.85, 0.18), cut=0.42, mat="cdi3_precinct_navy", bucket="plate")
    b.box((hx, hy, 0.98), (3.15, 2.15, 0.03), "cdi_dark_recess", bucket="raw")
    b.atlas_quad((hx, hy, 1.005), 3.05, 2.05, atlas="ui", region="nav_starchart", facing="+Z")
    # Glowing 3D cyan holographic miniature sector towers & orbital ring projecting ABOVE the map table!
    b.ring((hx, hy, 1.18), 1.42, 1.36, 0.03, "cdi3_emi_solar_cyan", segs=32, bucket="raw")
    b.ring((hx, hy, 1.56), 0.96, 0.92, 0.025, "cdi3_emi_holo_crystal", segs=28, bucket="raw")
    for tx, ty, th in ((-0.75, -0.35, 0.44), (-0.25, +0.30, 0.68), (+0.20, -0.18, 0.84), (+0.72, +0.24, 0.52), (0.0, +0.46, 0.38)):
        b.box((hx + tx, hy + ty, 1.02 + th * 0.5), (0.24, 0.24, th), "cdi3_emi_holo_crystal", bucket="raw")
    # 4 Surrounding Tactical Officer Consoles facing the Holo Map
    for cx, cy, crz in ((-2.45, +0.2, -90.0), (+2.05, +0.2, +90.0)):
        b.chamfer_box((cx, cy, 0.52), (0.58, 1.15, 1.04), cut=0.04, mat="cdi_slate_titanium", bucket="mech", rot=(0.0, 0.0, math.radians(crz)))
        b.atlas_quad((cx + (0.20 if cx < 0 else -0.20), cy, 1.08), 0.78, 0.44, atlas="ui", region="security_cam", facing="+Z", tilt_x=math.radians(-22.0))

    # 4. WEST TACTICAL ARMORY LOCKER WALL (`X = -8.7`, kitbashed `mkh_` pulse-rifle racks & EVA/armor lockers!)
    b.include_part(mkh.build_mkh_rifle_weapon_rack_4m, loc=(-8.75, +2.0, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=0.92)
    b.include_part(mkh.build_mkh_eva_suit_locker_bay, loc=(-8.75, +6.6, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=0.88)
    b.include_part(mkh.build_mkh_ammo_magazine_crate_bank, loc=(-7.8, -1.8, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=0.78)

    # 5. EAST 2 SECURE HOLDING CELLS WITH TRANSLUCENT AMBER ENERGY-FIELD BARS (`X in [+4.6, +9.6], Y in [+0.4, +8.5]`)!
    # Solid reinforced concrete/navy cell divider walls (South end Y=+0.4, Center divider Y=+4.45, North wall Y=+8.6)
    for div_y in (+0.4, +4.45):
        b.box((+7.1, div_y, 1.95), (5.0, 0.28, 3.9), "cdi3_precinct_navy", bucket="monolith")
    # Cell 1 (Y in [+0.6, +4.3]) & Cell 2 (Y in [+4.6, +8.4]): built-in cantilevered alloy benches + glowing amber energy barriers!
    for cell_yc in (+2.45, +6.50):
        # Built-in wall-mounted detainee bench & recessed hygiene alcove
        b.chamfer_box((+8.85, cell_yc, 0.48), (0.82, 2.65, 0.14), cut=0.02, mat="cdi_slate_titanium", bucket="plate")
        b.box((+9.15, cell_yc, 0.24), (0.32, 2.20, 0.42), "cdi3_precinct_navy", bucket="mech")
        # Heavy armored top & bottom energy-field emitter rails along cell front (`X = +4.65`)
        b.chamfer_box((+4.65, cell_yc, 0.14), (0.28, 3.65, 0.28), cut=0.03, mat="cdi3_precinct_navy", bucket="mech")
        b.chamfer_box((+4.65, cell_yc, 3.74), (0.28, 3.65, 0.28), cut=0.03, mat="cdi3_precinct_navy", bucket="mech")
        b.box((+4.65, cell_yc, 0.30), (0.14, 3.45, 0.05), "cdi3_emi_cell_amber", bucket="raw")
        b.box((+4.65, cell_yc, 3.58), (0.14, 3.45, 0.05), "cdi3_emi_cell_amber", bucket="raw")
        # 100% Opaque high-intensity glowing amber plasma containment bars + horizontal field emitter rings (ZERO translucent glass!)
        for bi in range(9):
            by = cell_yc - 1.52 + bi * 0.38
            b.cylinder((+4.65, by, 1.94), 0.032, 3.26, "cdi3_emi_cell_amber", segs=10, bucket="raw")
        for hz in (1.10, 2.78):
            b.box((+4.65, cell_yc, hz), (0.04, 3.38, 0.035), "cdi3_emi_cell_amber", bucket="raw")
    # Cell Security Control Pedestal beside cell block (+3.6, +0.2)
    b.chamfer_box((+3.65, +0.15, 0.56), (0.68, 0.64, 1.12), cut=0.04, mat="cdi3_precinct_navy", bucket="mech")
    b.atlas_quad((+3.30, +0.15, 1.18), 0.52, 0.36, atlas="ui", region="security_cam", facing="-X", tilt_x=math.radians(-24.0))

    # ---- WIDE WALKABLE STAIR (2.15m wide) -> 2F CHIEF'S BRIEFING DECK (Z = +4.2 m) ----
    b.add_walkable_stair_flight(
        (-6.2, -1.8), 0.0, Z2, 5.6, 2.15, rot_z_deg=0.0,
        tread_mat="cdi_terrazzo_light", stringer_mat="cdi3_precinct_navy",
        rail_mat="cdi_pearl_titanium", glass_rail=False, emi_mat="cdi3_emi_solar_cyan",
    )
    # 2F Chief's Mezzanine Briefing Deck spanning North half (`Y in [+3.8, +8.6], full width X in [-9.6, +9.6]`)
    b.chamfer_box((0.0, +6.25, Z2 - 0.17), (W - WALL_T * 2, 4.85, 0.34), cut=0.04, mat="cdi3_precinct_ceramic", bucket="struct")
    b.box((0.0, +3.82, Z2 - 0.16), (W - WALL_T * 2 - 0.2, 0.06, 0.06), "cdi3_emi_solar_cyan", bucket="raw")
    # 100% Opaque tension-cable overlook balustrade along Y = +3.92 (leaving stair arrival X in [-7.4, -5.0] 100% open!)
    b.add_glass_balustrade_run((-9.4, +3.92, Z2), (-7.4, +3.92, Z2), height=1.05, post_mat="cdi3_precinct_navy", rail_mat="cdi_pearl_titanium", glass_mat=None)
    b.add_glass_balustrade_run((-4.9, +3.92, Z2), (+9.4, +3.92, Z2), height=1.05, post_mat="cdi3_precinct_navy", rail_mat="cdi_pearl_titanium", glass_mat=None, emi_mat="cdi3_emi_solar_cyan")
    # Chief's Briefing Conference Table + Tactical Briefing Wall on 2F!
    b.include_part(
        mkhs.build_mkhs_executive_conference_table_5m, loc=(+1.4, +6.3, Z2), scale=0.92,
        mat_remap={
            "mkhs_walnut_timber": "cdi3_precinct_navy",
            "mkhs_champagne_brass": "cdi_pearl_titanium",
            "mkhs_brushed_gold": "cdi_slate_titanium",
            "mkhs_velvet_fabric_burgundy": "mk_upholstery",
            "mkhs_velvet_fabric_emerald": "mk_upholstery",
            "mkhs_emissive_champagne_warm": "cdi3_emi_solar_cyan",
        },
    )
    b.include_part(mkh.build_mkh_tactical_briefing_wall_4m, loc=(+1.4, +8.32, Z2), scale=0.95)
    b.include_part(mkl.build_mkl_personal_workstation_desk, loc=(-3.4, +6.6, Z2), rot_deg=(0.0, 0.0, 180.0), scale=0.90)

    # Roof slab & rooftop skylight beacon (omitted cleanly when cutaway_roof=True!)
    if not cutaway_roof:
        b.box((0.0, 0.0, H - 0.20), (W + 0.32, D + 0.32, 0.40), "cdi3_precinct_navy", bucket="struct")
        b.box((0.0, -1.8, H - 0.42), (10.4, 6.2, 0.06), "cdi3_emi_solar_cyan", bucket="raw")
        b.include_part(mkh.build_mkh_rooftop_sensor_mast_8m, loc=(-6.8, +5.4, H), scale=0.62)
        b.include_part(mkl.build_mkl_rooftop_hvac_chiller_4m, loc=(+6.2, +5.4, H), scale=0.88)

    # Wave 6C Tier-3 Mid-Tier Tactical Security Precinct Pass (walls, ducts, holo map lens, cell keypads & corner relief!)
    cdi.add_tier3_interior_shell_dress(
        b, W=W, D=D, H=H, Z2=Z2, cutaway_roof=cutaway_roof,
        palette_overrides={"hull": "cdi3_precinct_ceramic", "frame": "cdi_slate_titanium", "accent": "cdi_pearl_titanium"},
        baseboard_mat="cdi_slate_titanium", wainscot_mat="cdi_pearl_titanium", duct_mat="cdi_slate_titanium",
        emi_key="emi_cyan", emi_slot="cdi3_emi_solar_cyan",
        front_door=(0.0, 4.2, 3.4),
        holo_emitters=[(-0.2, +0.2, 1.00, 0.26)],
        industrial_beacons=True, mfd_tile="military_radar",
    )
    cdi.add_tier3_stratified_building_dress(
        b, W=W, D=D, H=H_cut, wealth_tier="mid_tier",
        palette_overrides={"hull": "cdi3_precinct_ceramic", "frame": "cdi_slate_titanium"},
        portals=None, corner_wall_x=hw, corner_wall_y=hd, corner_height=min(H_cut - 0.4, 7.6),
        mfd_tile="military_radar",
    )
    ad = cdi.make_cdi_t3_adapter(b, palette_overrides={"hull": "cdi3_precinct_ceramic", "frame": "cdi_slate_titanium"})
    # Cell-block biometric security keypads & bolted armory anchor plates
    for dy_c in (+0.4, +4.45):
        t3.add_keypad_access_terminal(
            ad, center=(+4.48, dy_c, 1.42), width=0.16, height=0.26, depth=0.048, rot=(0.0, 0.0, -math.pi * 0.5),
            housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic", scan_mat="emi_amber", status_mat="emi_red",
        )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_slate_titanium")


# ---------------------------------------------------------------------------
# 8. `cdi3_interior_blackmarket_smuggler_den_18m` (18x16x8m, 2F: Z=0 <-> +3.8m)
# ---------------------------------------------------------------------------
def build_cdi3_interior_blackmarket_smuggler_den_18m(
    b: CityDiversityBuilderW3,
    *,
    cutaway_roof: bool = False,
) -> None:
    """Gritty neon-lit Underworld Smuggler Den: entered straight through a wide half-raised
    alley roll-shutter portal (`mku_` props), contraband crates, illegal ship-mod workbench,
    glowing neon holo-ledger table, wire-caged lockers & rear steel stair to 2F catwalk lookout!"""
    W, D, H = 18.0, 16.0, 8.0
    Z2 = 3.8
    hw, hd = W * 0.5, D * 0.5
    b.add_foundation_skirt(W, D, mat="cdi3_underworld_concrete", batter=0.40)

    # Oil-stained dark cast concrete hideout floor
    b.box((0.0, 0.0, -0.18), (W, D, 0.36), "cdi3_underworld_concrete", bucket="monolith")
    b.box((-1.4, -1.2, 0.008), (3.4, 4.6, 0.012), "mku_asphalt_oil_slick", bucket="raw")

    # ---- EXTERIOR ARMORED UNDERWORLD SHELL (WALL_T = 0.34 m, ZERO glass!) ----
    # South Alley Wall (-Y = -7.83): wide 3.6x3.2m OPEN half-raised roll-shutter doorway + security-barred openings!
    b.add_wall_with_openings(
        (0.0, -hd + WALL_T * 0.5, 0.0), W, H, facing="-Y",
        openings=[
            {"pos": -5.8, "w": 3.0, "z0": 1.3, "z1": 3.2, "kind": "window", "mullions": 3},
            {"pos": -0.6, "w": 3.6, "z0": 0.0, "z1": 3.2, "kind": "door"},
            {"pos": +5.4, "w": 3.2, "z0": 1.3, "z1": 3.2, "kind": "window", "mullions": 3},
        ],
        wall_mat="cdi3_underworld_alloy", frame_mat="mku_scrap_metal",
        glass_mat=None, emi_mat="cdi3_emi_neon_pink",
    )
    # Half-raised corrugated armored roll-shutter box & slats cleanly ABOVE the open 3.2m portal (`Z = 3.15..4.15m`)!
    b.chamfer_box((-0.6, -hd - 0.16, 3.82), (4.15, 0.56, 0.62), cut=0.06, mat="mku_corrugated_rust", bucket="plate")
    for si in range(4):
        b.box((-0.6, -hd - 0.06, 3.22 + si * 0.11), (3.62, 0.08, 0.085), "mku_scrap_metal", bucket="mech")
    # Hanging pull-chain strictly along West jamb (zero doorway blockage!) + alley security camera turret!
    b.chain_span((-2.52, -hd - 0.18, 3.55), (-2.52, -hd - 0.18, 1.35), sag=0.04, n_links=12)
    b.include_part(mku.build_mku_security_camera_turret_1m, loc=(+1.65, -hd - 0.25, 3.65), rot_deg=(0.0, 0.0, -25.0))
    # Rear North Wall (+Y = +7.83) with open 2.6x3.0m back-alley escape door at X = +4.8!
    b.add_wall_with_openings(
        (0.0, +hd - WALL_T * 0.5, 0.0), W, H, facing="+Y",
        openings=[{"pos": +4.8, "w": 2.6, "z0": 0.0, "z1": 3.0, "kind": "door"}],
        wall_mat="cdi3_underworld_concrete", frame_mat="mku_scrap_metal", emi_mat="mku_neon_cyan",
    )
    # West & East solid reinforced walls with interior exposed conduit ribs
    b.box((-hw + WALL_T * 0.5, 0.0, H * 0.5), (WALL_T, D - WALL_T * 2, H), "cdi3_underworld_concrete", bucket="monolith")
    b.box((+hw - WALL_T * 0.5, 0.0, H * 0.5), (WALL_T, D - WALL_T * 2, H), "cdi3_underworld_concrete", bucket="monolith")
    for ry in (-4.8, 0.0, +4.8):
        b.box((-hw + 0.44, ry, H * 0.5), (0.28, 0.42, H), "cdi3_underworld_alloy", bucket="struct")
        b.box((+hw - 0.44, ry, H * 0.5), (0.28, 0.42, H), "cdi3_underworld_alloy", bucket="struct")

    # Vivid Underworld Exterior & Interior Neon Signage on Solid Backing Plates!
    b.add_backed_sign((-0.6, -hd - 0.26, 4.95), 5.6, 1.08, atlas="urban", region="blackmarket_salvage",
                      facing="-Y", frame_mat="cdi3_underworld_alloy", emi_mat="cdi3_emi_neon_pink", depth=0.16)
    b.include_part(
        mku.build_mku_vertical_neon_blade_sign_3m, loc=(-5.8, -hd - 0.45, 3.6), rot_deg=(0.0, 0.0, 0.0),
        signage_override={"sector_07_transit": ("urban", "blade_salvage_mods"), "hangar_bay_01": ("urban", "blackmarket_salvage")},
    )
    b.add_backed_sign((-0.6, +hd - 0.46, 5.4), 4.6, 0.90, atlas="urban", region="blackmarket_salvage",
                      facing="-Y", frame_mat="cdi3_underworld_alloy", emi_mat="mku_neon_cyan", depth=0.12)

    # ---- GROUND FLOOR (Z = 0.0 m): HOLO-LEDGER TABLE, SHIP-MOD BENCH, CONTRABAND CRATES & CAGED LOCKERS ----
    # 1. Centerpiece Glowing Neon Holo-Ledger & Smuggling Deal Table (-0.4, -0.8)
    lx, ly = -0.4, -0.8
    b.chamfer_box((lx, ly, 0.46), (2.85, 1.48, 0.88), cut=0.06, mat="cdi3_underworld_alloy", bucket="plate")
    b.box((lx, ly, 0.92), (2.55, 1.24, 0.06), "mku_scrap_metal", bucket="mech")
    b.atlas_quad((lx - 0.55, ly, 0.96), 1.05, 0.86, atlas="ui", region="cargo_manifest", facing="+Z")
    b.atlas_quad((lx + 0.58, ly, 0.96), 1.05, 0.86, atlas="ui", region="nav_starchart", facing="+Z")
    # Floating magenta & cyan holographic ledger projection bars above the table!
    b.box((lx, ly, 1.32), (1.85, 0.04, 0.52), "cdi3_emi_neon_pink", bucket="raw")
    b.box((lx, ly - 0.06, 1.18), (2.15, 0.03, 0.05), "mku_neon_cyan", bucket="raw")
    b.box((lx, ly + 0.06, 1.48), (1.45, 0.03, 0.05), "mku_neon_amber", bucket="raw")
    for sx in (-0.95, 0.0, +0.95):
        b.add_bar_stool((lx + sx, ly - 1.12, 0.0), seat_mat="mku_tarp_canvas", frame_mat="mku_scrap_metal")

    # 2. West Illegal Ship-Mod Workbench, Disassembled Thruster Core & Contraband Crates!
    b.include_part(mkh.build_mkh_armor_workbench_station, loc=(-7.35, -2.4, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=0.88)
    b.include_part(mkh.build_mkh_thruster_service_cradle, loc=(-5.2, +1.8, 0.0), rot_deg=(0.0, 0.0, -32.0), scale=0.82)
    b.include_part(mkf.build_mkf_strapped_cargo_cluster, loc=(-7.0, -5.8, 0.0), scale=0.84)
    b.include_part(mku.build_mku_oil_drum_spill_cluster_2m, loc=(-7.3, +5.4, 0.0), scale=0.86)
    b.include_part(mku.build_mku_metal_milk_crate_stack_1m, loc=(-4.2, -5.4, 0.0), rot_deg=(0.0, 0.0, 18.0))
    b.include_part(mku.build_mku_tangled_pipe_manifold_4m, loc=(-8.25, +1.8, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=0.90)

    # 3. East Wire-Mesh Caged Contraband Lockers, Breaker Bank & Salvaged Generator Skid!
    for cy in (-3.2, -0.4, +2.4):
        # Heavy steel security cage locker along East wall (`X = +7.55`) packed with glowing contraband cells!
        b.chamfer_box((+7.65, cy, 1.25), (1.45, 2.35, 2.50), cut=0.04, mat="cdi3_underworld_alloy", bucket="mech")
        b.box((+7.18, cy, 1.25), (0.65, 2.10, 2.25), "cdi_dark_recess", bucket="raw")
        # Open steel wire-mesh cage front bars (`X = +6.88`) revealing glowing cyan/amber contraband crates inside!
        for bi in range(6):
            b.box((+6.88, cy - 0.90 + bi * 0.36, 1.25), (0.04, 0.04, 2.28), "mku_scrap_metal", bucket="fine")
        for sz in (0.55, 1.35, 2.05):
            b.box((+7.25, cy, sz), (0.72, 1.98, 0.06), "mku_scrap_metal", bucket="fine")
            b.box((+7.25, cy - 0.42, sz + 0.22), (0.44, 0.56, 0.36), "mku_crate_plastic_orange" if sz < 1.2 else "mku_crate_plastic_blue", bucket="fine")
            b.cylinder((+7.25, cy + 0.44, sz + 0.26), 0.14, 0.44, "mku_neon_cyan" if cy < 0 else "cdi3_emi_neon_pink", segs=10, bucket="raw")
    b.include_part(mku.build_mku_exposed_breaker_bank_2m, loc=(+7.85, -6.2, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.88)
    b.include_part(mku.build_mku_salvaged_generator_skid_3m, loc=(+5.0, -5.8, 0.0), scale=0.78)

    # ---- REAR OPEN-GRATE STEEL STAIR (2.05m wide) -> 2F CATWALK LOOKOUT (Z = +3.8 m) ----
    b.add_walkable_stair_flight(
        (-3.6, +6.0), 0.0, Z2, 4.8, 2.05, rot_z_deg=-90.0,
        tread_mat="mk_grate", stringer_mat="cdi3_underworld_alloy",
        rail_mat="mku_corrugated_rust", glass_rail=False, emi_mat="mku_neon_amber",
    )
    # 2F Perimeter Steel Catwalk Lookout wrapping North-East & West overlook (`Z = +3.8 m`)!
    b.perforated_grate((+4.8, +5.8, Z2 - 0.04), 7.2, 3.0, thick=0.08, cell_x=0.22, cell_y=0.20, mat="mk_grate", frame_mat="cdi3_underworld_alloy")
    b.perforated_grate((-6.4, +1.0, Z2 - 0.04), 3.6, 12.6, thick=0.08, cell_x=0.22, cell_y=0.20, mat="mk_grate", frame_mat="cdi3_underworld_alloy")
    b.perforated_grate((-2.2, +5.8, Z2 - 0.04), 5.6, 2.8, thick=0.08, cell_x=0.22, cell_y=0.20, mat="mk_grate", frame_mat="cdi3_underworld_alloy")
    # Industrial steel pipe catwalk railings around open interior overlook edge
    for p0, p1 in (
        ((-4.6, -5.2, Z2), (-4.6, +4.4, Z2)),
        ((-4.6, +4.4, Z2), (+1.2, +4.4, Z2)),
        ((+1.2, +4.4, Z2), (+8.4, +4.4, Z2)),
    ):
        v0, v1 = Vector(p0), Vector(p1)
        b.tube(tuple(v0 + Vector((0, 0, 1.02))), tuple(v1 + Vector((0, 0, 1.02))), 0.028, "mku_scrap_metal", segs=8)
        b.tube(tuple(v0 + Vector((0, 0, 0.54))), tuple(v1 + Vector((0, 0, 0.54))), 0.018, "mku_scrap_metal", segs=8)
    # 2F Smuggler Lookout Surveillance Console & Contraband Stash on West Catwalk!
    b.include_part(mkl.build_mkl_personal_workstation_desk, loc=(-6.6, -1.6, Z2), rot_deg=(0.0, 0.0, 90.0), scale=0.86)
    b.include_part(mkh.build_mkh_ammo_magazine_crate_bank, loc=(+5.8, +6.0, Z2), scale=0.82)
    b.include_part(mku.build_mku_metal_milk_crate_stack_1m, loc=(-6.4, -4.4, Z2))

    if not cutaway_roof:
        b.box((0.0, 0.0, H - 0.20), (W + 0.30, D + 0.30, 0.40), "cdi3_underworld_alloy", bucket="struct")
        b.include_part(mku.build_mku_hanging_cage_floodlight_2m, loc=(-0.4, -0.8, H - 0.42))
        b.include_part(mku.build_mku_hanging_cage_floodlight_2m, loc=(+4.4, -1.0, H - 0.42))
        b.include_part(mku.build_mku_alley_steam_chimney_4m, loc=(-6.4, +4.8, H), scale=0.76)

    # Wave 5B Tier-3 AAA Smuggler Den Detail Pass (roll-shutter hydraulic rams, deck tie-downs, holo emitter, HVAC)
    cdi.add_tier3_interior_shell_dress(
        b, W=W, D=D, H=H, Z2=Z2, cutaway_roof=cutaway_roof,
        palette_overrides={"hull": "cdi3_underworld_alloy", "frame": "mku_scrap_metal", "accent": "mku_corrugated_rust", "emi_amber": "cdi3_emi_neon_pink"},
        baseboard_mat="cdi3_underworld_alloy", wainscot_mat="mku_scrap_metal", duct_mat="cdi3_underworld_alloy",
        emi_key="emi_amber", emi_slot="cdi3_emi_neon_pink",
        front_door=(-0.6, 3.6, 3.2),
        rear_door=(-4.8, 2.6, 3.0),
        holo_emitters=[(-0.4, -0.8, 0.94, 0.16)],
        industrial_beacons=True,
        mfd_tile="cargo_manifest",
    )
    ad = cdi.make_cdi_t3_adapter(b, palette_overrides={"hull": "cdi3_underworld_alloy", "frame": "mku_scrap_metal", "accent": "mku_corrugated_rust"})
    # Twin hydraulic actuators driving the half-raised alley roll-shutter (strictly outside 3.6m doorway!)
    for sx in (-1.0, 1.0):
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(-0.6 + sx * 2.02, -hd + 0.42, 2.35), p1=(-0.6 + sx * 2.02, -hd + 0.42, 3.72),
            barrel_r=0.036, extend_frac=0.45, stages=2, barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome",
        )
    for tx, ty in ((-2.6, -2.8), (+1.8, -2.8), (-2.6, +1.8), (+1.8, +1.8)):
        t3.add_tie_down_d_ring_recess(
            ad, center=(tx, ty, 0.012), size=0.24, depth=0.036, ring_r=0.068,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
        )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi3_underworld_alloy")


# ---------------------------------------------------------------------------
# 9. `cdi3_interior_starport_observation_lounge_24m` (24x18x10m, 2F: Z=0 <-> +4.6m)
# ---------------------------------------------------------------------------
def build_cdi3_interior_starport_observation_lounge_24m(
    b: CityDiversityBuilderW3,
    *,
    cutaway_roof: bool = False,
) -> None:
    """2F Panoramic Starport Observation Lounge: sweeping canted outward-sloping floor-to-ceiling
    observation windows overlooking landing pads, curved illuminated bar, tiered luxury lounge booths,
    triple `PRT-03` flight status wall & wide stair up to cantilevered glass sky-balcony!"""
    W, D, H = 24.0, 18.0, 10.0
    Z2 = 4.6
    hw, hd = W * 0.5, D * 0.5
    b.add_foundation_skirt(W, D, mat="cdi3_nero_marquina", batter=0.45)

    # Honed dark-sapphire marble & luminous terrazzo starport deck
    b.box((0.0, 0.0, -0.18), (W, D, 0.36), "cdi2_marble_veined", bucket="monolith")
    b.box((0.0, +3.6, 0.008), (21.6, 8.4, 0.016), "cdi3_nero_marquina", bucket="raw")
    b.box((0.0, -0.6, 0.016), (21.4, 0.12, 0.014), "cdi2_emi_gold", bucket="raw")

    # ---- SOUTH, WEST & EAST ENCLOSURE WALLS (WALL_T = 0.34 m, cleanly split by floor, ZERO glass!) ----
    # South Concourse Wall (-Y = -8.83): 1F (0..Z2) + 2F (Z2..H) cleanly separated!
    b.add_wall_with_openings(
        (0.0, -hd + WALL_T * 0.5, 0.0), W, Z2, facing="-Y",
        openings=[
            {"pos": -7.4, "w": 5.2, "z0": 0.6, "z1": 3.8, "kind": "window", "mullions": 2},
            {"pos": 0.0,  "w": 4.8, "z0": 0.0, "z1": 3.8, "kind": "door"},
            {"pos": +7.4, "w": 5.2, "z0": 0.6, "z1": 3.8, "kind": "window", "mullions": 2},
        ],
        wall_mat="cdi3_travertine_sci_fi", frame_mat="cdi_slate_titanium",
        glass_mat=None, emi_mat="cdi2_emi_gold",
    )
    b.add_wall_with_openings(
        (0.0, -hd + WALL_T * 0.5, Z2), W, H - Z2, facing="-Y",
        openings=[
            {"pos": 0.0, "w": 16.4, "z0": 0.8, "z1": 4.0, "kind": "window", "mullions": 5},
        ],
        wall_mat="cdi3_travertine_sci_fi", frame_mat="cdi_slate_titanium",
        glass_mat=None, emi_mat=None,
    )
    b.box((-hw + WALL_T * 0.5, 0.0, H * 0.5), (WALL_T, D - WALL_T * 2, H), "cdi3_nero_marquina", bucket="monolith")
    b.add_wall_with_openings(
        (+hw - WALL_T * 0.5, 0.0, 0.0), D - WALL_T * 2, H, facing="+X",
        openings=[{"pos": +1.4, "w": 9.8, "z0": 0.8, "z1": 8.4, "kind": "window", "mullions": 3}],
        wall_mat="cdi3_travertine_sci_fi", frame_mat="cdi_slate_titanium", glass_mat=None, emi_mat=None,
    )

    # ---- SIGNATURE SWEEPING OUTWARD-CANTED NORTH PANORAMIC OBSERVATION BAY (`+Y = +8.8 m`, ZERO glass!) ----
    # Heavy low sloped window sill wall (`Z = 0..0.75 m`) + sweeping 14-deg forward-canting titanium/brass ribs & top sun-baffles!
    b.chamfer_box((0.0, +hd - 0.22, 0.38), (W, 0.52, 0.76), cut=0.06, mat="cdi3_nero_marquina", bucket="struct")
    for rx in (-11.6, -7.8, -3.9, 0.0, +3.9, +7.8, +11.6):
        b.beam((rx, +hd - 0.16, 0.65), (rx, +hd + 1.85, H - 0.15), 0.28, 0.42, "cdi_slate_titanium", bucket="struct")
        b.beam((rx, +hd - 0.34, 0.65), (rx, +hd + 1.66, H - 0.15), 0.10, 0.12, "mkhs_champagne_brass", bucket="mech")
    # Open panoramic canted bays w/ slim horizontal champagne-brass transoms & tension safety wires (ZERO glass!)
    for tz, ty_off in ((1.65, 0.16), (3.6, 0.48), (6.6, 1.12), (9.4, 1.72)):
        b.box((0.0, +hd + ty_off, tz), (W - 0.4, 0.22, 0.12 if tz > 2.0 else 0.06), "mkhs_champagne_brass", bucket="mech")
    # Upper canted sun-baffle eyebrow louvers framing the top of the observation view
    for bi in range(4):
        bz = 8.45 + bi * 0.24
        by_b = +hd + 1.52 + bi * 0.05
        b.box((0.0, by_b, bz), (W - 0.8, 0.32, 0.036), "cdi_slate_titanium", bucket="fine", rot=(math.radians(18.0), 0.0, 0.0))

    # Exterior Canopy & Dedicated 2K `STARPORT OBSERVATION LOUNGE` Sign!
    b.chamfer_box((0.0, -hd - 1.0, 4.15), (8.4, 2.3, 0.34), cut=0.06, mat="cdi3_nero_marquina", bucket="struct")
    b.box((0.0, -hd - 2.12, 4.12), (8.0, 0.08, 0.06), "cdi2_emi_gold", bucket="raw")
    b.add_backed_sign((0.0, -hd - 0.24, 4.98), 7.2, 1.32, atlas="urban", region="starport_lounge",
                      facing="-Y", frame_mat="mkhs_champagne_brass", emi_mat="cdi2_emi_gold", depth=0.16)

    # ---- GROUND FLOOR (Z = 0.0 m): CURVED BAR, PRT-03 FLIGHT STATUS WALL & TIERED LOUNGE BOOTHS ----
    # 1. Curved Illuminated Observation Bar (West-Center: X = -6.6, Y = -2.0, facing East!)
    b.include_part(mkhs.build_mkhs_upscale_cocktail_bar_4m, loc=(-6.8, -2.0, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=1.06)
    # Curved backlit champagne-brass bar extension wrapping around South-West
    b.add_bar_stool((-4.9, -0.4, 0.0), seat_mat="mkhs_velvet_fabric_emerald", frame_mat="mkhs_champagne_brass")
    b.add_bar_stool((-4.9, -3.6, 0.0), seat_mat="mkhs_velvet_fabric_emerald", frame_mat="mkhs_champagne_brass")

    # 2. Giant `PRT-03` Flight Status & Orbital Departure Wall along West Wall (`X = -11.45, Y = +3.2`)!
    b.chamfer_box((-11.48, +3.2, 2.65), (0.34, 8.6, 3.35), cut=0.06, mat="cdi_slate_titanium", bucket="plate")
    b.box((-11.28, +3.2, 4.34), (0.14, 8.2, 0.08), "cdi3_emi_solar_cyan", bucket="raw")
    b.atlas_quad((-11.26, +3.2, 2.65), 3.6, 2.45, atlas="ui", region="flight_departures", facing="+X")
    b.atlas_quad((-11.26, +6.2, 2.65), 2.1, 2.45, atlas="ui", region="nav_starchart", facing="+X")
    b.atlas_quad((-11.26, +0.2, 2.65), 2.1, 2.45, atlas="ui", region="weather_atmo", facing="+X")

    # 3. Tiered Panoramic Observation Lounge Booths oriented cleanly toward the canted North landing-pad windows!
    b.include_part(mkhs.build_mkhs_curved_velvet_lounge_sofa_4m, loc=(-0.6, +3.4, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=1.02)
    b.include_part(mkhs.build_mkhs_marble_brass_coffee_table_2m, loc=(-0.6, +5.4, 0.0), scale=1.0)
    b.include_part(mkhs.build_mkhs_champagne_vip_booth_4m, loc=(+5.2, +3.8, 0.0), rot_deg=(0.0, 0.0, 165.0), scale=0.98)
    b.include_part(mkhs.build_mkhs_sculpted_olive_tree_planter_3m, loc=(-9.4, -6.4, 0.0), scale=0.78)
    b.include_part(mktr.build_mktr_ticket_holo_kiosk_2m, loc=(-4.4, -6.8, 0.0), scale=0.92)
    b.include_part(mktr.build_mktr_ticket_holo_kiosk_2m, loc=(+4.4, -6.8, 0.0), scale=0.92)

    # ---- WIDE FEATURE STAIR (2.25m wide) -> CANTILEVERED MARBLE SKY-BALCONY MEZZANINE (Z = +4.6 m, ZERO glass!) ----
    b.add_walkable_stair_flight(
        (+9.8, -5.4), 0.0, Z2, 6.2, 2.25, rot_z_deg=0.0,
        tread_mat="cdi2_marble_veined", stringer_mat="cdi_slate_titanium",
        rail_mat="mkhs_champagne_brass", glass_rail=False, emi_mat="cdi2_emi_gold",
    )
    # 2F Cantilevered Sky-Balcony Deck (`Z = +4.6 m`) spanning South gallery + dramatic curved central viewing prow!
    b.chamfer_box((0.0, -6.0, Z2 - 0.18), (W - WALL_T * 2, 5.4, 0.36), cut=0.08, mat="cdi3_travertine_sci_fi", bucket="struct")
    # East stair landing bridge (`X in [+7.6, +11.6], Y in [-3.4, +2.6]`)
    b.chamfer_box((+9.6, -0.4, Z2 - 0.18), (4.0, 6.0, 0.36), cut=0.06, mat="cdi3_travertine_sci_fi", bucket="struct")
    # Cantilevered Panoramic Marble & Champagne-Gold Viewing Prow projecting into double-height observation atrium!
    b.chamfer_box((0.0, -1.25, Z2 - 0.14), (9.6, 4.1, 0.28), cut=0.65, mat="cdi3_nero_marquina", bucket="plate")
    b.box((0.0, -1.25, Z2 + 0.02), (8.4, 3.2, 0.04), "cdi2_marble_veined", bucket="plate")
    b.box((0.0, +0.82, Z2 - 0.14), (8.2, 0.08, 0.06), "cdi2_emi_gold", bucket="raw")

    # 100% Opaque tension-cable & champagne-brass sky-balcony railings around the entire overlook edge!
    for p0, p1 in (
        ((-11.4, -3.35, Z2), (-4.75, -3.35, Z2)),
        ((-4.75, -3.35, Z2), (-4.75, +0.72, Z2)),
        ((-4.75, +0.72, Z2), (+4.75, +0.72, Z2)),
        ((+4.75, +0.72, Z2), (+4.75, -3.35, Z2)),
        ((+4.75, -3.35, Z2), (+7.70, -3.35, Z2)),
        ((+7.70, -3.35, Z2), (+7.70, +2.50, Z2)),
        ((+7.70, +2.50, Z2), (+11.4, +2.50, Z2)),
    ):
        b.add_glass_balustrade_run(p0, p1, height=1.08, post_mat="cdi_slate_titanium", rail_mat="mkhs_champagne_brass", glass_mat=None)

    # 2F Sky-Balcony Observation Armchairs & Cocktail Tables facing straight out the canted starport windows!
    for ax in (-2.8, -0.9, +0.9, +2.8):
        b.include_part(mkhs.build_mkhs_designer_accent_armchair_1m, loc=(ax, -1.4, Z2), rot_deg=(0.0, 0.0, 180.0), scale=0.96)
    b.include_part(mkhs.build_mkhs_marble_brass_coffee_table_2m, loc=(-1.85, -0.35, Z2), scale=0.72)
    b.include_part(mkhs.build_mkhs_marble_brass_coffee_table_2m, loc=(+1.85, -0.35, Z2), scale=0.72)
    b.include_part(mkhs.build_mkhs_curved_velvet_lounge_sofa_4m, loc=(-8.0, -5.8, Z2), rot_deg=(0.0, 0.0, 165.0), scale=0.88)

    if not cutaway_roof:
        b.box((0.0, +0.8, H - 0.22), (W + 0.36, D + 2.0, 0.44), "cdi3_nero_marquina", bucket="struct")
        # Coffered champagne-brass louvered skylight ceiling bay (ZERO glass!)
        for bi in range(8):
            sy_l = +1.4 + bi * 0.62
            b.box((0.0, sy_l, H - 0.46), (14.2, 0.16, 0.24), "mkhs_champagne_brass", bucket="mech", rot=(math.radians(20.0), 0.0, 0.0))
        b.box((0.0, +3.6, H - 0.44), (13.6, 0.14, 0.06), "cdi2_emi_gold", bucket="raw")
        b.include_part(mkhs.build_mkhs_ornate_halo_chandelier_4m, loc=(0.0, +2.6, H - 0.45), scale=1.15)

    # Wave 5B Tier-3 AAA Observation Lounge Detail Pass (canted rib gussets, portal tracks, ceiling HVAC & coves)
    cdi.add_tier3_interior_shell_dress(
        b, W=W, D=D, H=H, Z2=Z2, cutaway_roof=cutaway_roof,
        palette_overrides={"hull": "cdi3_travertine_sci_fi", "brass": "mkhs_champagne_brass", "accent": "mkhs_champagne_brass", "emi_warm": "cdi2_emi_gold"},
        baseboard_mat="cdi3_nero_marquina", wainscot_mat="mkhs_champagne_brass", duct_mat="cdi_slate_titanium",
        emi_key="emi_warm", emi_slot="cdi2_emi_gold",
        front_door=(0.0, 4.8, 3.8),
        mfd_tile="flight_departures",
    )
    ad = cdi.make_cdi_t3_adapter(b, palette_overrides={"hull": "cdi3_travertine_sci_fi", "brass": "mkhs_champagne_brass"})
    for rx in (-7.8, -3.9, 0.0, +3.9, +7.8):
        t3.add_gusset_bracket_rib(
            ad, center=(rx, +hd - 0.42, 0.72), length=0.28, height=0.32, thick=0.028,
            flange_w=0.078, lightening_holes=2, rot=(0.0, 0.0, math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_slate_titanium")


# ---------------------------------------------------------------------------
# 10. `cdi3_interior_civic_data_archive_library_22m` (22x18x11m, 2F: Z=0 <-> +4.8m)
# ---------------------------------------------------------------------------
def build_cdi3_interior_civic_data_archive_library_22m(
    b: CityDiversityBuilderW3,
    *,
    cutaway_roof: bool = False,
) -> None:
    """Sunlit 2F Sci-Fi Holographic Data Archive & Reading Atrium (Jedi Archives / Foundation):
    honed sunlit cream limestone & satin acoustic walnut ribs, soaring glowing optical-crystal
    shelving monoliths, carved holo-study carrels, circular central archivist desk & grand stair
    up to a 360-degree cantilevered mezzanine gallery!"""
    W, D, H = 22.0, 18.0, 11.0
    Z2 = 4.8
    hw, hd = W * 0.5, D * 0.5
    b.add_foundation_skirt(W, D, mat="cdi3_composite_concrete", batter=0.45)

    # Luminous sunlit honed cream limestone floor with inlaid brass compass medallion
    b.box((0.0, 0.0, -0.18), (W, D, 0.36), "cdi3_archive_cream_stone", bucket="monolith")
    b.ring((0.0, -0.6, 0.008), 4.6, 4.35, 0.016, "mkhs_champagne_brass", segs=36, bucket="fine")
    b.ring((0.0, -0.6, 0.010), 4.32, 4.22, 0.012, "cdi3_emi_holo_crystal", segs=36, bucket="raw")

    # ---- SUNLIT ARCHITECTURAL ENCLOSURE WALLS (WALL_T = 0.34 m, cleanly split by floor, ZERO glass!) ----
    b.add_wall_with_openings(
        (0.0, -hd + WALL_T * 0.5, 0.0), W, Z2, facing="-Y",
        openings=[
            {"pos": -6.8, "w": 4.4, "z0": 0.6, "z1": 4.4, "kind": "window", "mullions": 2},
            {"pos": 0.0,  "w": 4.6, "z0": 0.0, "z1": 4.0, "kind": "door"},
            {"pos": +6.8, "w": 4.4, "z0": 0.6, "z1": 4.4, "kind": "window", "mullions": 2},
        ],
        wall_mat="cdi3_travertine_sci_fi", frame_mat="cdi3_archive_walnut",
        glass_mat=None, emi_mat="cdi2_emi_gold",
    )
    b.add_wall_with_openings(
        (0.0, -hd + WALL_T * 0.5, Z2), W, H - Z2, facing="-Y",
        openings=[
            {"pos": -6.8, "w": 4.4, "z0": 0.4, "z1": 4.4, "kind": "window", "mullions": 2},
            {"pos": 0.0,  "w": 5.2, "z0": 0.6, "z1": 4.4, "kind": "window", "mullions": 2},
            {"pos": +6.8, "w": 4.4, "z0": 0.4, "z1": 4.4, "kind": "window", "mullions": 2},
        ],
        wall_mat="cdi3_travertine_sci_fi", frame_mat="cdi3_archive_walnut",
        glass_mat=None, emi_mat=None,
    )
    # West & East Walls with tall sunlit double-height reading gallery louver windows
    for sx, face in ((-1.0, "-X"), (+1.0, "+X")):
        b.add_wall_with_openings(
            (sx * (hw - WALL_T * 0.5), 0.0, 0.0), D - WALL_T * 2, H, facing=face,
            openings=[
                {"pos": -4.6, "w": 4.2, "z0": 0.8, "z1": 9.0, "kind": "window", "mullions": 2, "transom_z": 4.8},
                {"pos": +4.6, "w": 4.2, "z0": 0.8, "z1": 9.0, "kind": "window", "mullions": 2, "transom_z": 4.8},
            ],
            wall_mat="cdi3_travertine_sci_fi", frame_mat="cdi3_archive_walnut",
            glass_mat=None, emi_mat=None,
        )
    # North Wall (+Y = +8.83): monumental acoustic walnut & brass archive backdrop w/ soaring upper louver bay!
    b.add_wall_with_openings(
        (0.0, +hd - WALL_T * 0.5, 0.0), W, H, facing="+Y",
        openings=[{"pos": 0.0, "w": 11.4, "z0": 5.4, "z1": 9.4, "kind": "window", "mullions": 4}],
        wall_mat="cdi3_archive_walnut", frame_mat="mkhs_champagne_brass", glass_mat=None, emi_mat="cdi2_emi_gold",
    )

    # Exterior Cantilevered Bronze-and-Glass Vestibule Canopy + Crisp `CIVIC DATA ARCHIVE` Sign!
    b.chamfer_box((0.0, -hd - 1.05, 4.32), (8.2, 2.4, 0.34), cut=0.06, mat="cdi3_archive_walnut", bucket="struct")
    b.box((0.0, -hd - 2.22, 4.30), (7.8, 0.08, 0.06), "cdi2_emi_gold", bucket="raw")
    b.add_backed_sign((0.0, -hd - 0.24, 5.12), 6.2, 1.18, atlas="urban", region="civic_archive",
                      facing="-Y", frame_mat="mkhs_champagne_brass", emi_mat="cdi2_emi_gold", depth=0.16)

    # ---- GROUND FLOOR (Z = 0.0 m): ARCHIVIST DESK, 4 SOARING HOLO-CRYSTAL STACKS & STUDY CARRELS ----
    # 1. Central Circular Archivist Info & Holo-Index Desk (0.0, -4.4)
    b.ring((0.0, -4.4, 0.52), 1.95, 1.32, 1.04, "cdi3_archive_walnut", segs=28, bucket="plate")
    b.ring((0.0, -4.4, 1.06), 2.02, 1.26, 0.08, "cdi2_marble_veined", segs=28, bucket="plate")
    b.ring((0.0, -4.4, 0.14), 1.98, 1.92, 0.06, "cdi2_emi_gold", segs=28, bucket="raw")
    # Levitating optical index crystal beacon above archivist desk
    b.cone((0.0, -4.4, 1.54), 0.28, 0.02, 0.52, "cdi3_emi_holo_crystal", segs=6, bucket="raw")
    b.cone((0.0, -4.4, 1.02), 0.02, 0.28, 0.52, "cdi3_emi_holo_crystal", segs=6, bucket="raw")
    b.atlas_quad((0.0, -6.22, 1.14), 0.92, 0.42, atlas="ui", region="nav_starchart", facing="-Y", tilt_x=math.radians(-26.0))

    # 2. 4 Soaring Glowing Optical Data-Crystal Archive Monolith Stacks (`3.9m long x 3.8m tall`!)
    for sx in (-6.8, +6.8):
        b.add_holo_crystal_stack((sx, -2.2, 0.0), length=4.2, height=3.8, rot_z_deg=0.0)
        b.add_holo_crystal_stack((sx, +2.6, 0.0), length=4.2, height=3.8, rot_z_deg=0.0)

    # 3. 2 Carved Futuristic Study & Holo-Reading Tables with Arched Brass Reading Lamps (`X = ±2.4, Y = +0.6`)!
    for tx in (-2.5, +2.5):
        b.chamfer_box((tx, +0.6, 0.78), (2.4, 1.35, 0.09), cut=0.03, mat="cdi3_archive_walnut", bucket="plate")
        for lx in (-0.95, +0.95):
            b.chamfer_box((tx + lx, +0.6, 0.38), (0.14, 1.05, 0.74), cut=0.02, mat="mkhs_champagne_brass", bucket="mech")
        # Twin glowing brass reading lamps + recessed holo-reader pads along centerline
        for rx in (-0.55, +0.55):
            b.tube((tx + rx, +0.6, 0.82), (tx + rx, +0.6, 1.34), 0.018, "mkhs_champagne_brass", segs=8)
            b.chamfer_box((tx + rx, +0.6, 1.36), (0.38, 0.16, 0.07), cut=0.02, mat="mkhs_champagne_brass", bucket="mech")
            b.box((tx + rx, +0.6, 1.31), (0.30, 0.10, 0.025), "cdi_emi_warm", bucket="raw")
            b.atlas_quad((tx + rx, +0.22, 0.835), 0.42, 0.30, atlas="ui", region="subspace_comms", facing="+Z")
            b.atlas_quad((tx + rx, +0.98, 0.835), 0.42, 0.30, atlas="ui", region="nav_starchart", facing="+Z")
        # 4 Sculpted reading chairs flanking each table
        for sy in (-0.96, +0.96):
            for cx_o in (-0.58, +0.58):
                b.chamfer_box((tx + cx_o, +0.6 + sy, 0.46), (0.48, 0.46, 0.08), cut=0.02, mat="mkhs_velvet_fabric_emerald", bucket="smooth")
                b.chamfer_box((tx + cx_o, +0.6 + sy * 1.22, 0.78), (0.48, 0.08, 0.50), cut=0.02, mat="cdi3_archive_walnut", bucket="plate")
                b.cylinder((tx + cx_o, +0.6 + sy, 0.22), 0.045, 0.42, "mkhs_champagne_brass", segs=8, bucket="mech")

    # Botanical & Gallery focal accents in front sunlit corners
    b.include_part(mkhs.build_mkhs_sculpted_olive_tree_planter_3m, loc=(-8.6, -6.6, 0.0), scale=0.78)
    b.include_part(mkhs.build_mkhs_holo_art_pedestal_2m, loc=(+8.6, -6.6, 0.0), scale=0.92)

    # ---- GRAND WALKABLE STAIR (2.6m wide) -> 360-DEGREE CANTILEVERED MEZZANINE ARCHIVE GALLERY (Z = +4.8 m)! ----
    b.add_walkable_stair_flight(
        (-3.2, +6.6), 0.0, Z2, 6.4, 2.6, rot_z_deg=-90.0,
        tread_mat="cdi3_archive_cream_stone", stringer_mat="cdi3_archive_walnut",
        rail_mat="mkhs_champagne_brass", glass_rail=False, emi_mat="cdi2_emi_gold",
    )
    # 360-Degree Mezzanine Perimeter Gallery Slabs (`Z = +4.8 m`, leaving soaring 13.8x9.8m central sunlit atrium!)
    b.chamfer_box((-8.95, 0.0, Z2 - 0.18), (3.4, D - WALL_T * 2, 0.36), cut=0.05, mat="cdi3_archive_walnut", bucket="struct")
    b.chamfer_box((+8.95, 0.0, Z2 - 0.18), (3.4, D - WALL_T * 2, 0.36), cut=0.05, mat="cdi3_archive_walnut", bucket="struct")
    b.chamfer_box((0.0, -7.15, Z2 - 0.18), (14.6, 3.0, 0.36), cut=0.05, mat="cdi3_archive_walnut", bucket="struct")
    b.chamfer_box((+5.3, +6.8, Z2 - 0.18), (4.2, 3.6, 0.36), cut=0.05, mat="cdi3_archive_walnut", bucket="struct")
    b.chamfer_box((-5.3, +6.8, Z2 - 0.18), (4.2, 3.6, 0.36), cut=0.05, mat="cdi3_archive_walnut", bucket="struct")
    b.chamfer_box((0.0, +4.4, Z2 - 0.18), (7.2, 1.45, 0.36), cut=0.05, mat="cdi3_archive_walnut", bucket="struct")

    # Continuous Champagne-Brass & Chrome Tension-Cable Mezzanine Balustrades ringing the 360-degree sunlit void (ZERO glass!)
    for p0, p1 in (
        ((-7.25, -5.65, Z2), (+7.25, -5.65, Z2)),
        ((-7.25, -5.65, Z2), (-7.25, +5.05, Z2)),
        ((+7.25, -5.65, Z2), (+7.25, +5.05, Z2)),
        ((-7.25, +5.05, Z2), (+7.25, +5.05, Z2)),
    ):
        b.add_glass_balustrade_run(p0, p1, height=1.08, post_mat="cdi3_archive_walnut", rail_mat="mkhs_champagne_brass", glass_mat=None, emi_mat="cdi2_emi_gold")

    # Upper Mezzanine Glowing Holo-Crystal Stacks & Quiet Study Desks on West, East & South Galleries (`Z = +4.8 m`)!
    for sx in (-9.65, +9.65):
        b.add_holo_crystal_stack((sx, -2.4, Z2), length=4.0, height=3.4, rot_z_deg=90.0)
        b.add_holo_crystal_stack((sx, +2.6, Z2), length=4.0, height=3.4, rot_z_deg=90.0)
    b.include_part(mkl.build_mkl_personal_workstation_desk, loc=(-3.2, -7.2, Z2), rot_deg=(0.0, 0.0, 0.0), scale=0.88)
    b.include_part(mkl.build_mkl_personal_workstation_desk, loc=(+3.2, -7.2, Z2), rot_deg=(0.0, 0.0, 0.0), scale=0.88)

    if not cutaway_roof:
        # Vaulted Geometric Sun-Louver Atrium Roof (`Z = 10.6..11.2 m`, ZERO glass!)
        b.box((0.0, -7.0, H - 0.22), (W + 0.32, 4.4, 0.44), "cdi3_travertine_sci_fi", bucket="struct")
        b.box((0.0, +7.0, H - 0.22), (W + 0.32, 4.4, 0.44), "cdi3_travertine_sci_fi", bucket="struct")
        b.box((-9.0, 0.0, H - 0.22), (4.4, 10.2, 0.44), "cdi3_travertine_sci_fi", bucket="struct")
        b.box((+9.0, 0.0, H - 0.22), (4.4, 10.2, 0.44), "cdi3_travertine_sci_fi", bucket="struct")
        for ly in (-3.6, -1.8, 0.0, +1.8, +3.6):
            b.box((0.0, ly, H - 0.10), (14.2, 0.36, 0.08), "mkhs_champagne_brass", bucket="mech", rot=(math.radians(22.0), 0.0, 0.0))
        for rx in (-4.8, 0.0, +4.8):
            b.chamfer_box((rx, 0.0, H - 0.20), (0.34, 10.2, 0.46), cut=0.05, mat="mkhs_champagne_brass", bucket="plate")
        b.include_part(mkhs.build_mkhs_ornate_halo_chandelier_4m, loc=(0.0, -0.4, H - 0.35), scale=1.18)

    # Wave 6C Tier-3 Upscale Civic Data Archive Pass (walls, brass trim, holo-index lens, archival drawers & corner relief!)
    cdi.add_tier3_interior_shell_dress(
        b, W=W, D=D, H=H, Z2=Z2, cutaway_roof=cutaway_roof,
        palette_overrides={"hull": "cdi3_travertine_sci_fi", "wood": "cdi3_archive_walnut", "brass": "mkhs_champagne_brass", "accent": "mkhs_champagne_brass", "emi_warm": "cdi2_emi_gold"},
        baseboard_mat="cdi3_archive_walnut", wainscot_mat="mkhs_champagne_brass", duct_mat="cdi3_archive_walnut",
        emi_key="emi_warm", emi_slot="cdi2_emi_gold",
        front_door=(0.0, 4.6, 4.0),
        holo_emitters=[(0.0, -4.4, 1.08, 0.24)],
        mfd_tile="nav_starchart",
    )
    cdi.add_tier3_stratified_building_dress(
        b, W=W, D=D, H=H, wealth_tier="upscale",
        palette_overrides={"hull": "cdi3_travertine_sci_fi", "frame": "cdi3_archive_walnut", "accent": "mkhs_champagne_brass", "emi_warm": "cdi2_emi_gold"},
        portals=None, corner_wall_x=hw, corner_wall_y=hd, corner_height=H - 0.6,
        mfd_tile="nav_starchart",
    )
    ad = cdi.make_cdi_t3_adapter(b, palette_overrides={"wood": "cdi3_archive_walnut", "brass": "mkhs_champagne_brass", "accent": "mkhs_champagne_brass"})
    # Recessed brass archival folio drawer fronts cleanly integrated under the two ground study tables
    for tx in (-2.5, +2.5):
        t3.add_recessed_drawer_pull_front(
            ad, center=(tx, -0.08, 0.62), width=0.72, height=0.20, thick=0.022,
            rot=(0.0, 0.0, 0.0), front_mat="wood", recess_mat="dark", pull_mat="brass", trim_mat="accent",
        )
    b.sanitize_opaque_nanite_slots(default_opaque="mkhs_champagne_brass")


# ---------------------------------------------------------------------------
# 11. `cdi3_interior_corner_cafe_bakery_16m` (16x14x8m, 2F: Z=0 <-> +3.9m — Sci-Fi Coruscant Cafe!)
# ---------------------------------------------------------------------------
def build_cdi3_interior_corner_cafe_bakery_16m(
    b: CityDiversityBuilderW3,
    *,
    cutaway_roof: bool = False,
) -> None:
    """Inviting Grounded Sci-Fi Corner Cantina-Cafe & Synth-Patisserie (ZERO 2024 red brick or
    striped cloth awning!): curved brushed champagne-bronze & warm thermo-cedar slatted corner
    canopy, outdoor bistro patio, panoramic clear corner glazing, illuminated espresso & glass
    stasis-pastry counter, `MERIDIAN CAFE // MENU` board, cozy booths & sunlit 2F reading loft!"""
    W, D, H = 16.0, 14.0, 8.0
    Z2 = 3.9
    hw, hd = W * 0.5, D * 0.5
    b.add_foundation_skirt(W, D, mat="cdi3_composite_concrete", batter=0.40)

    # Warm honed luminous cream veined marble floor extending cleanly out onto the South outdoor café bistro terrace!
    b.box((0.0, -1.2, -0.18), (W, D + 2.6, 0.36), "cdi2_marble_veined", bucket="monolith")
    b.box((0.0, -8.1, 0.008), (W - 0.4, 2.2, 0.016), "cdi3_hab_slate_floor", bucket="raw")
    # Sleek inlaid warm bronze floor trim framing the central seating zone
    b.box((0.0, -2.0, 0.008), (7.6, 5.2, 0.014), "cdi3_travertine_sci_fi", bucket="raw")

    # ---- SLEEK FUTURISTIC CORNER SHELL (WALL_T = 0.34 m, ZERO RED BRICK, ZERO glass, cleanly split by floor!) ----
    H_cut = (Z2 + 2.6) if cutaway_roof else H
    # South Street Wall (-Y = -6.83): 1F (0..Z2) + 2F (Z2..H_cut) cleanly separated -> 100% OPEN PANORAMIC BAYS & DOOR!
    b.add_wall_with_openings(
        (0.0, -hd + WALL_T * 0.5, 0.0), W, Z2, facing="-Y",
        openings=[
            {"pos": -4.0, "w": 5.8, "z0": 0.45, "z1": 3.4, "kind": "window", "mullions": 2},
            {"pos": +1.2, "w": 3.2, "z0": 0.0,  "z1": 3.0, "kind": "door"},
            {"pos": +5.4, "w": 3.8, "z0": 0.45, "z1": 3.4, "kind": "window", "mullions": 1},
        ],
        wall_mat="cdi3_composite_concrete", frame_mat="cdi3_cafe_warm_metal",
        glass_mat=None, emi_mat="cdi_emi_warm",
    )
    b.add_wall_with_openings(
        (0.0, -hd + WALL_T * 0.5, Z2), W, H_cut - Z2, facing="-Y",
        openings=[
            {"pos": -3.2, "w": 7.6, "z0": 0.5, "z1": min(H_cut - Z2 - 0.3, 3.2), "kind": "window", "mullions": 3},
            {"pos": +4.4, "w": 5.2, "z0": 0.5, "z1": min(H_cut - Z2 - 0.3, 3.2), "kind": "window", "mullions": 2},
        ],
        wall_mat="cdi3_composite_concrete", frame_mat="cdi3_cafe_warm_metal",
        glass_mat=None, emi_mat=None,
    )
    # West Corner Wall (-X = -7.83): 1F (0..Z2) + 2F (Z2..H_cut) wrap-around open café street windows!
    b.add_wall_with_openings(
        (-hw + WALL_T * 0.5, 0.0, 0.0), D - WALL_T * 2, Z2, facing="-X",
        openings=[
            {"pos": -2.2, "w": 6.4, "z0": 0.45, "z1": 3.4, "kind": "window", "mullions": 2},
        ],
        wall_mat="cdi3_composite_concrete", frame_mat="cdi3_cafe_warm_metal",
        glass_mat=None, emi_mat=None,
    )
    b.add_wall_with_openings(
        (-hw + WALL_T * 0.5, 0.0, Z2), D - WALL_T * 2, H_cut - Z2, facing="-X",
        openings=[
            {"pos": -1.4, "w": 7.8, "z0": 0.5, "z1": min(H_cut - Z2 - 0.3, 3.2), "kind": "window", "mullions": 3},
        ],
        wall_mat="cdi3_composite_concrete", frame_mat="cdi3_cafe_warm_metal",
        glass_mat=None, emi_mat=None,
    )
    # East & North solid warm architectural walls w/ acoustic thermo-cedar slatted wall feature!
    b.box((+hw - WALL_T * 0.5, 0.0, H_cut * 0.5), (WALL_T, D - WALL_T * 2, H_cut), "cdi3_composite_concrete", bucket="monolith")
    b.box((0.0, +hd - WALL_T * 0.5, (Z2 + 1.8 if cutaway_roof else H) * 0.5), (W, WALL_T, Z2 + 1.8 if cutaway_roof else H), "cdi3_composite_concrete", bucket="monolith")
    # Warm acoustic thermo-cedar vertical slat ribs lining the North espresso-bar back wall!
    for si in range(22):
        b.box((-7.2 + si * 0.48, +hd - 0.40, 2.0), (0.14, 0.10, 3.8), "cdi3_cedar_slat_trim", bucket="mech")

    # ---- CANTILEVERED FUTURISTIC CHAMPAGNE-BRONZE & CEDAR-LOUVER CORNER PATIO CANOPY (NO CLOTH AWNING!) ----
    b.chamfer_box((-0.6, -hd - 1.15, 3.68), (15.6, 2.55, 0.28), cut=0.06, mat="cdi3_cafe_warm_metal", bucket="plate")
    for li in range(20):
        b.box((-7.6 + li * 0.74, -hd - 1.10, 3.52), (0.48, 2.15, 0.06), "cdi3_cedar_slat_trim", bucket="mech")
    b.box((-0.6, -hd - 2.40, 3.66), (15.0, 0.08, 0.06), "cdi_emi_warm", bucket="raw")
    # Crisp Dedicated 2K `MERIDIAN CAFE & BAKERY` Fascia Sign on Solid Backing Plate!
    b.add_backed_sign((-0.4, -hd - 2.48, 4.26), 6.0, 1.12, atlas="urban", region="meridian_cafe",
                      facing="-Y", frame_mat="cdi3_cafe_warm_metal", emi_mat="cdi_emi_warm", depth=0.14)

    # Outdoor Sci-Fi Bistro Patio Terrace (`Y = -8.3 m`, leaving doorway lane X in [-0.5, +3.0] 100% open!)
    for tx in (-5.6, -2.4, +5.2):
        b.cylinder((tx, -8.3, 0.37), 0.055, 0.74, "cdi3_cafe_warm_metal", segs=12, bucket="mech")
        b.cylinder((tx, -8.3, 0.04), 0.34, 0.06, "cdi3_nero_marquina", segs=16, bucket="plate")
        b.cylinder((tx, -8.3, 0.75), 0.56, 0.06, "cdi2_marble_veined", segs=20, bucket="plate")
        b.cylinder((tx, -8.3, 0.90), 0.075, 0.22, "cdi_emi_warm", segs=12, bucket="raw")
        for sx in (-0.82, +0.82):
            b.chamfer_box((tx + sx, -8.3, 0.45), (0.44, 0.44, 0.07), cut=0.02, mat="cdi3_cedar_slat_trim", bucket="smooth")
            b.chamfer_box((tx + sx * 1.18, -8.3, 0.72), (0.07, 0.44, 0.46), cut=0.02, mat="cdi3_cafe_warm_metal", bucket="plate")
            b.cylinder((tx + sx, -8.3, 0.22), 0.04, 0.42, "cdi_slate_titanium", segs=8, bucket="mech")
    b.add_planter_hedge((-7.2, -9.2, 0.0), 2.2, 0.65, 0.55)
    b.add_planter_hedge((+6.8, -9.2, 0.0), 2.2, 0.65, 0.55)

    # ---- GROUND FLOOR (Z = 0.0 m): CURVED ESPRESSO & STASIS-PASTRY COUNTER, MENU BOARD & COZY BOOTHS ----
    # 1. Curved Brushed-Alloy & Warm Cedar-Slat Espresso + Illuminated Glass Stasis-Pastry Counter (`X = -3.4, Y = +2.2`)!
    b.chamfer_box((-3.2, +2.4, 0.52), (6.4, 1.18, 1.04), cut=0.06, mat="cdi3_cafe_warm_metal", bucket="plate")
    b.chamfer_box((-3.2, +2.4, 1.08), (6.56, 1.32, 0.09), cut=0.03, mat="cdi2_marble_veined", bucket="plate")
    b.box((-3.2, +1.80, 0.14), (6.1, 0.06, 0.06), "cdi_emi_warm", bucket="raw")
    # Slatted warm timber front ribbing on bar fascia
    for ri in range(16):
        b.box((-6.0 + ri * 0.37, +1.79, 0.56), (0.14, 0.06, 0.72), "cdi3_cedar_slat_trim", bucket="mech")
    # Illuminated Open-Frame Champagne-Bronze Warming/Stasis Pastry Display Canopy (`X = -1.6, Y = +2.2, Z = 1.12..1.78m`, ZERO glass!)
    b.chamfer_box((-1.6, +2.22, 1.16), (2.45, 0.88, 0.08), cut=0.02, mat="cdi3_cafe_warm_metal", bucket="mech")
    for csx in (-1.18, +1.18):
        for csy in (-0.38, +0.38):
            b.cylinder((-1.6 + csx, +2.22 + csy, 1.47), 0.018, 0.60, "mk_chrome", segs=10, bucket="smooth")
    b.tube((-2.78, +1.84, 1.48), (-0.42, +1.84, 1.48), 0.010, "cdi3_cafe_warm_metal", segs=8, bucket="smooth")
    b.box((-1.6, +2.22, 1.78), (2.42, 0.82, 0.06), "cdi3_cafe_warm_metal", bucket="mech")
    b.box((-1.6, +2.22, 1.72), (2.15, 0.14, 0.035), "cdi_emi_warm", bucket="raw")
    # Sculpted golden pastries & patisserie trays gleaming inside glass stasis display!
    for py_tier, pz_tier in ((0.0, 1.24), (+0.08, 1.50)):
        b.box((-1.6, +2.22 + py_tier, pz_tier), (2.18, 0.56, 0.03), "mk_chrome", bucket="fine")
        for pi in range(5):
            px = -2.42 + pi * 0.41
            b.sphere((px, +2.22 + py_tier, pz_tier + 0.08), 0.095, "cdi2_bazaar_saffron" if pi % 2 == 0 else "cdi3_cedar_slat_trim", u_segs=10, v_segs=8)
    # Sleek Chrome Multi-Group Sci-Fi Synth-Espresso Extraction Unit (`X = -4.6, Y = +2.35, Z = 1.12..1.88m`)!
    b.chamfer_box((-4.7, +2.45, 1.44), (1.45, 0.66, 0.64), cut=0.05, mat="mk_chrome", bucket="plate")
    b.box((-4.7, +2.10, 1.66), (1.32, 0.08, 0.12), "cdi3_nero_marquina", bucket="mech")
    for gx in (-5.12, -4.70, -4.28):
        b.cylinder((gx, +2.18, 1.48), 0.08, 0.14, "cdi3_cafe_warm_metal", segs=12, bucket="mech")
        b.cylinder((gx, +2.18, 1.22), 0.055, 0.12, "cdi2_marble_veined", segs=10, bucket="smooth")
    b.box((-4.7, +2.06, 1.72), (0.38, 0.03, 0.04), "cdi3_emi_solar_cyan", bucket="raw")

    # Back Espresso Prep Counter & Crisp Dedicated 2K `MERIDIAN CAFE // MENU` Board on North Wall!
    b.chamfer_box((-3.2, +5.95, 0.50), (6.8, 0.92, 1.00), cut=0.04, mat="cdi3_nero_marquina", bucket="plate")
    b.add_backed_sign((-3.2, +6.38, 2.38), 2.95, 1.62, atlas="urban", region="cafe_menu_pastry",
                      facing="-Y", frame_mat="cdi3_cafe_warm_metal", emi_mat="cdi_emi_warm", depth=0.10)
    # 3 Sleek Bar Stools tucked neatly in front of espresso bar
    for sx in (-4.8, -3.4, -2.0):
        b.add_bar_stool((sx, +1.05, 0.0), seat_mat="cdi2_velvet_emerald", frame_mat="cdi3_cafe_warm_metal")

    # 2. 3 Cozy Chamfered Futuristic Cafe Booth Alcoves along East & South-West panoramic windows!
    for bx, by, brz in ((+5.5, -3.4, -90.0), (+5.5, -0.4, -90.0), (-5.2, -3.4, +90.0)):
        b.include_part(
            mkf.build_mkf_padded_booth_table_4m, loc=(bx, by, 0.0), rot_deg=(0.0, 0.0, brz), scale=0.62,
            mat_remap={
                "mkf_corrugated_rust": "cdi3_cafe_warm_metal",
                "mkf_adobe_plaster": "cdi3_cedar_slat_trim",
                "mk_upholstery": "cdi2_velvet_emerald",
                "mk_emissive_amber": "cdi_emi_warm",
            },
        )
    # 3. 2 Sunlit Central Sci-Fi Cafe Bistro Tables & Chairs (keeping wide 2.2m walkway from +1.2 door to bar!)
    for tx, ty in ((-1.9, -2.8), (-1.9, -0.4)):
        b.cylinder((tx, ty, 0.37), 0.055, 0.74, "cdi3_cafe_warm_metal", segs=12, bucket="mech")
        b.cylinder((tx, ty, 0.04), 0.34, 0.06, "cdi3_nero_marquina", segs=16, bucket="plate")
        b.cylinder((tx, ty, 0.75), 0.56, 0.06, "cdi2_marble_veined", segs=20, bucket="plate")
        b.cylinder((tx, ty, 0.90), 0.068, 0.20, "cdi_emi_warm", segs=12, bucket="raw")
        for sx in (-0.82, +0.82):
            b.chamfer_box((tx + sx, ty, 0.45), (0.46, 0.46, 0.08), cut=0.02, mat="cdi2_velvet_emerald", bucket="smooth")
            b.chamfer_box((tx + sx * 1.18, ty, 0.72), (0.07, 0.46, 0.46), cut=0.02, mat="cdi3_cedar_slat_trim", bucket="plate")
            b.cylinder((tx + sx, ty, 0.22), 0.04, 0.42, "cdi3_cafe_warm_metal", segs=8, bucket="mech")
    # Suspended illuminated double-sided `MERIDIAN CAFE & BAKERY` canopy sign right above the espresso counter!
    b.add_backed_sign((-3.2, +2.05, 3.12), 3.6, 0.68, atlas="urban", region="meridian_cafe",
                      facing="-Y", double_sided=True, frame_mat="cdi3_cafe_warm_metal", emi_mat="cdi_emi_warm", depth=0.10)
    b.tube((-4.7, +2.05, 3.48), (-4.7, +2.05, Z2 - 0.06), 0.022, "cdi3_cafe_warm_metal", segs=8)
    b.tube((-1.7, +2.05, 3.48), (-1.7, +2.05, Z2 - 0.06), 0.022, "cdi3_cafe_warm_metal", segs=8)

    # ---- OPEN ARCHITECTURAL TIMBER-AND-BRONZE STAIR (2.05m wide) -> SUNLIT 2F READING LOFT (Z = +3.9 m, ZERO glass!) ----
    b.add_walkable_stair_flight(
        (+5.8, +0.4), 0.0, Z2, 5.2, 2.05, rot_z_deg=0.0,
        tread_mat="cdi3_cedar_slat_trim", stringer_mat="cdi3_cafe_warm_metal",
        rail_mat="mkhs_champagne_brass", glass_rail=False, emi_mat="cdi_emi_warm",
    )
    # 2F Reading & Espresso Loft Deck (`Z = +3.9 m`) spanning North-West & West window gallery
    # leaving the double-height South-East cafe floor & entry wide open!
    b.chamfer_box((-1.6, +4.4, Z2 - 0.16), (12.0, 4.6, 0.32), cut=0.05, mat="cdi3_cedar_slat_trim", bucket="struct")
    b.chamfer_box((-5.6, -0.8, Z2 - 0.16), (4.0, 6.2, 0.32), cut=0.05, mat="cdi3_cedar_slat_trim", bucket="struct")
    b.chamfer_box((+5.8, +6.0, Z2 - 0.16), (3.4, 1.6, 0.32), cut=0.04, mat="cdi3_cedar_slat_trim", bucket="struct")
    # 100% Opaque tension-cable & bronze loft balustrades overlooking ground cafe!
    for p0, p1 in (
        ((-7.5, -3.8, Z2), (-3.6, -3.8, Z2)),
        ((-3.6, -3.8, Z2), (-3.6, +2.15, Z2)),
        ((-3.6, +2.15, Z2), (+4.4, +2.15, Z2)),
    ):
        b.add_glass_balustrade_run(p0, p1, height=1.02, post_mat="cdi3_cafe_warm_metal", rail_mat="mkhs_champagne_brass", glass_mat=None, emi_mat="cdi_emi_warm")

    # 2F Reading Loft Furniture (cozy lounge chairs, low coffee tables, botanical planters & glowing shelf!)
    b.include_part(mkhs.build_mkhs_curved_velvet_lounge_sofa_4m, loc=(-4.6, +4.6, Z2), rot_deg=(0.0, 0.0, 0.0), scale=0.78)
    b.include_part(mkhs.build_mkhs_marble_brass_coffee_table_2m, loc=(-4.6, +3.2, Z2), scale=0.78)
    b.include_part(mkhs.build_mkhs_designer_accent_armchair_1m, loc=(-5.8, -1.2, Z2), rot_deg=(0.0, 0.0, -50.0), scale=0.92)
    b.include_part(mkhs.build_mkhs_designer_accent_armchair_1m, loc=(+1.2, +4.6, Z2), rot_deg=(0.0, 0.0, 20.0), scale=0.92)
    b.include_part(mkl.build_mkl_potted_palm_planter, loc=(-6.4, -2.8, Z2), scale=0.72)

    if not cutaway_roof:
        b.box((0.0, 0.0, H - 0.18), (W + 0.36, D + 0.36, 0.36), "cdi3_cafe_warm_metal", bucket="struct")
        # Suspended orbital warm pendant lamps hanging dramatically above the café bar & loft!
        b.include_part(mkhs.build_mkhs_sculptural_pendant_lamp_2m, loc=(-2.2, +0.2, H - 0.36), scale=0.95)
        b.include_part(mkhs.build_mkhs_sculptural_pendant_lamp_2m, loc=(+2.8, -2.2, H - 0.36), scale=0.95)
        # Sleek rooftop photovoltaic canopy accent
        b.include_part(mkh.build_mkh_rooftop_solar_bank_4m, loc=(-3.2, +2.4, H), scale=0.90)

    # Wave 5B Tier-3 AAA Corner Cafe Detail Pass (espresso valve manifold, prep drawers, ceiling HVAC & coves)
    cdi.add_tier3_interior_shell_dress(
        b, W=W, D=D, H=H, Z2=Z2, cutaway_roof=cutaway_roof,
        palette_overrides={"hull": "cdi3_cafe_warm_metal", "wood": "cdi3_cedar_slat_trim", "brass": "mkhs_champagne_brass", "accent": "cdi3_cafe_warm_metal"},
        baseboard_mat="cdi3_nero_marquina", wainscot_mat="cdi3_cafe_warm_metal", duct_mat="cdi_slate_titanium",
        emi_key="emi_warm", emi_slot="cdi_emi_warm",
        front_door=(+1.2, 3.2, 3.0),
        mfd_tile="weather_atmo",
    )
    ad = cdi.make_cdi_t3_adapter(b, palette_overrides={"hull": "cdi3_cafe_warm_metal", "wood": "cdi3_cedar_slat_trim", "brass": "mkhs_champagne_brass"})
    for dx_p in (-5.0, -3.2, -1.4):
        t3.add_recessed_drawer_pull_front(
            ad, center=(dx_p, +5.48, 0.56), width=0.92, height=0.28, thick=0.026,
            front_mat="wood", recess_mat="dark", pull_mat="brass", trim_mat="gunmetal",
        )
    t3.add_rotary_handwheel_valve(
        ad, center=(-5.52, +2.45, 1.56), radius=0.09, spokes=4, stem_h=0.10, rot=(0.0, -math.pi * 0.5, 0.0),
        wheel_mat="brass", body_mat="gunmetal", stem_mat="chrome", nut_mat="brass",
    )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi3_cafe_warm_metal")


# ---------------------------------------------------------------------------
# 12. `cdi3_interior_walkin_apartment_block_18m` (18x16x9m, 2F: Lobby -> TWO Furnished Apartments!)
# ---------------------------------------------------------------------------
def build_cdi3_interior_walkin_apartment_block_18m(
    b: CityDiversityBuilderW3,
    *,
    cutaway_roof: bool = False,
) -> None:
    """Enterable 2F Futuristic Hab-Suite Residential Block:
      - Ground Floor (Z = 0.0 m): Sunlit concierge lobby, automated parcel lockers, waiting lounge & olive tree!
      - Wide 2.15m Stair rising cleanly to 2F Central Hallway (`Z = +4.2 m`) opening cleanly into
        TWO COMPLETE WALKABLE FURNISHED SCI-FI APARTMENTS (pod-bed, modular synth-kitchenette,
        panoramic window work-desk, sofa, wall holo-screen, bathroom alcove & open walk-out 2F sky-balcony!)."""
    W, D, H = 18.0, 16.0, 9.0
    Z2 = 4.2
    hw, hd = W * 0.5, D * 0.5
    b.add_foundation_skirt(W, D, mat="cdi3_composite_concrete", batter=0.42)

    # Honed warm slate ground lobby deck + recessed warm arrival carpet inlay
    b.box((0.0, 0.0, -0.18), (W, D, 0.36), "cdi3_hab_slate_floor", bucket="monolith")
    b.box((0.0, -3.2, 0.008), (4.2, 9.0, 0.016), "cdi3_archive_cream_stone", bucket="raw")

    # ---- EXTERIOR SHELL (WALL_T = 0.34 m, cleanly split by floor, ZERO glass!) WITH OPEN 2F WALK-OUT BALCONY DOORS! ----
    # South Street Wall (-Y = -7.83): 1F (0..Z2) + 2F (Z2..H) cleanly separated -> ALL doors & windows 100% open!
    b.add_wall_with_openings(
        (0.0, -hd + WALL_T * 0.5, 0.0), W, Z2, facing="-Y",
        openings=[
            {"pos": -5.4, "w": 4.0, "z0": 0.5, "z1": 3.2, "kind": "window", "mullions": 2},
            {"pos": 0.0,  "w": 3.4, "z0": 0.0, "z1": 3.2, "kind": "door"},
            {"pos": +5.4, "w": 4.0, "z0": 0.5, "z1": 3.2, "kind": "window", "mullions": 2},
        ],
        wall_mat="cdi3_composite_concrete", frame_mat="cdi_slate_titanium",
        glass_mat=None, emi_mat="cdi_emi_warm",
    )
    b.add_wall_with_openings(
        (0.0, -hd + WALL_T * 0.5, Z2), W, H - Z2, facing="-Y",
        openings=[
            {"pos": -5.2, "w": 2.6, "z0": 0.0, "z1": 2.9, "kind": "door"},
            {"pos": 0.0,  "w": 2.2, "z0": 0.6, "z1": 2.9, "kind": "window", "mullions": 1},
            {"pos": +5.2, "w": 2.6, "z0": 0.0, "z1": 2.9, "kind": "door"},
        ],
        wall_mat="cdi3_composite_concrete", frame_mat="cdi_slate_titanium",
        glass_mat=None, emi_mat="cdi_emi_warm",
    )
    # West & East Exterior Walls split cleanly by floor (1F lobby windows + 2F apartment work-desk windows, ZERO glass!)
    for sx, face in ((-1.0, "-X"), (+1.0, "+X")):
        b.add_wall_with_openings(
            (sx * (hw - WALL_T * 0.5), 0.0, 0.0), D - WALL_T * 2, Z2, facing=face,
            openings=[{"pos": -1.8, "w": 4.8, "z0": 1.0, "z1": 3.2, "kind": "window", "mullions": 2}],
            wall_mat="cdi3_composite_concrete", frame_mat="cdi_slate_titanium",
            glass_mat=None, emi_mat=None,
        )
        b.add_wall_with_openings(
            (sx * (hw - WALL_T * 0.5), 0.0, Z2), D - WALL_T * 2, H - Z2, facing=face,
            openings=[{"pos": -1.8, "w": 6.4, "z0": 0.8, "z1": 3.0, "kind": "window", "mullions": 3}],
            wall_mat="cdi3_composite_concrete", frame_mat="cdi_slate_titanium",
            glass_mat=None, emi_mat=None,
        )
    b.box((0.0, +hd - WALL_T * 0.5, H * 0.5), (W, WALL_T, H), "cdi3_composite_concrete", bucket="monolith")

    # Cantilevered Entrance Canopy + Dedicated 2K `APARTMENTS 01-24` Plaque!
    b.chamfer_box((0.0, -hd - 0.95, 3.65), (5.6, 2.0, 0.28), cut=0.05, mat="cdi3_cafe_warm_metal", bucket="plate")
    b.box((0.0, -hd - 1.92, 3.62), (5.2, 0.08, 0.05), "cdi_emi_warm", bucket="raw")
    b.add_backed_sign((0.0, -hd - 1.98, 4.10), 4.2, 0.82, atlas="urban", region="apartments_01_24",
                      facing="-Y", frame_mat="cdi_slate_titanium", emi_mat="cdi_emi_warm", depth=0.14)

    # TWO CANTILEVERED EXTERIOR 2F SKY-BALCONIES projecting cleanly out from Apartment 01 & Apartment 02 (`Y = -8.0..-9.85 m`)!
    for sx in (-1.0, +1.0):
        bx = sx * 5.2
        b.chamfer_box((bx, -hd - 0.95, Z2 - 0.14), (5.2, 1.95, 0.28), cut=0.06, mat="cdi3_travertine_sci_fi", bucket="struct")
        b.box((bx, -hd - 1.92, Z2 - 0.14), (4.8, 0.07, 0.05), "cdi_emi_warm", bucket="raw")
        b.add_glass_balustrade_run((bx - 2.5, -hd - 1.85, Z2), (bx + 2.5, -hd - 1.85, Z2), height=1.04, post_mat="cdi_slate_titanium", rail_mat="cdi3_cedar_slat_trim", glass_mat=None)
        b.add_glass_balustrade_run((bx - 2.5, -hd - 0.06, Z2), (bx - 2.5, -hd - 1.85, Z2), height=1.04, post_mat="cdi_slate_titanium", rail_mat="cdi3_cedar_slat_trim", glass_mat=None)
        b.add_glass_balustrade_run((bx + 2.5, -hd - 0.06, Z2), (bx + 2.5, -hd - 1.85, Z2), height=1.04, post_mat="cdi_slate_titanium", rail_mat="cdi3_cedar_slat_trim", glass_mat=None)
        # Outdoor balcony lounge chair + potted plant!
        b.include_part(mkhs.build_mkhs_designer_accent_armchair_1m, loc=(bx + sx * 1.15, -hd - 0.95, Z2), rot_deg=(0.0, 0.0, sx * 25.0), scale=0.80)
        b.add_planter_hedge((bx - sx * 1.55, -hd - 1.35, Z2), 1.35, 0.45, 0.48)

    # ---- GROUND FLOOR (Z = 0.0 m): RESIDENTIAL CONCIERGE LOBBY, PARCEL LOCKERS & OLIVE TREE ----
    b.include_part(mkhs.build_mkhs_concierge_reception_desk_4m, loc=(-5.4, -2.4, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=0.84)
    b.include_part(mkl.build_mkl_crew_locker_bank_4m, loc=(+7.55, -2.2, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.92)
    b.include_part(mkl.build_mkl_lounge_sofa_curved, loc=(-5.2, +2.6, 0.0), rot_deg=(0.0, 0.0, 35.0), scale=0.88)
    b.include_part(mkl.build_mkl_holo_coffee_table, loc=(-3.6, +1.8, 0.0), scale=0.88)
    b.include_part(mkhs.build_mkhs_sculpted_olive_tree_planter_3m, loc=(+1.6, -2.2, 0.0), scale=0.80)
    b.include_part(mkl.build_mkl_hydro_wall_planter_4m, loc=(+7.55, +3.6, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.92)

    # ---- WIDE RESIDENTIAL STAIR (2.15m wide) -> 2F CENTRAL HALLWAY & TWO WALKABLE APARTMENTS (Z = +4.2 m, ZERO glass!) ----
    b.add_walkable_stair_flight(
        (-3.6, +6.2), 0.0, Z2, 5.4, 2.15, rot_z_deg=-90.0,
        tread_mat="cdi3_archive_cream_stone", stringer_mat="cdi_slate_titanium",
        rail_mat="cdi3_cedar_slat_trim", glass_rail=False, emi_mat="cdi_emi_warm",
    )

    # 2F Floor Slab cleanly cut around the North stairwell (`X in [-3.8, +2.0], Y in [+4.8, +7.6]`)!
    # Main front/mid 2F floor deck (`Y in [-7.66, +4.85]`, full 17.3m width -> supports Hallway + Apt 01 + Apt 02!)
    b.chamfer_box((0.0, -1.40, Z2 - 0.16), (W - WALL_T * 2, 12.52, 0.32), cut=0.04, mat="cdi3_hab_pearl_composite", bucket="struct")
    # Flanking rear 2F bathroom alcove slabs (`X in [-8.66, -3.8]` West & `X in [+2.0, +8.66]` East, `Y in [+4.85, +7.66]`)
    b.chamfer_box((-6.25, +6.25, Z2 - 0.16), (4.85, 2.85, 0.32), cut=0.04, mat="cdi3_hab_slate_floor", bucket="struct")
    b.chamfer_box((+5.35, +6.25, Z2 - 0.16), (6.65, 2.85, 0.32), cut=0.04, mat="cdi3_hab_slate_floor", bucket="struct")
    # Stairwell safety tension-cable rail along Y = +4.92 (`X = -3.6 -> +1.8`, ZERO glass!)
    b.add_glass_balustrade_run((-3.6, +4.92, Z2), (+1.8, +4.92, Z2), height=1.04, post_mat="cdi_slate_titanium", rail_mat="cdi3_cedar_slat_trim", glass_mat=None)

    # ---- 2F CENTRAL HALLWAY (`X in [-1.5, +1.5]`) OPENING CLEANLY INTO APARTMENT 01 (WEST) & APARTMENT 02 (EAST)! ----
    # Hallway carpet inlay + twin interior partition walls each pierced by a WIDE 2.2x2.8m OPEN APARTMENT DOORWAY at Y = +1.4!
    b.box((0.0, -1.2, Z2 + 0.012), (2.5, 11.8, 0.02), "cdi3_hab_slate_floor", bucket="raw")
    b.box((0.0, -1.2, Z2 + 0.022), (0.14, 11.4, 0.014), "cdi_emi_warm", bucket="raw")
    part_h = 3.8 if cutaway_roof else (H - Z2 - 0.35)
    for sx, face in ((-1.0, "-X"), (+1.0, "+X")):
        b.add_wall_with_openings(
            (sx * 1.55, -1.40, Z2), 12.50, part_h, facing=face,
            openings=[{"pos": +2.8, "w": 2.2, "z0": 0.0, "z1": 2.8, "kind": "door"}],
            wall_mat="cdi3_hab_pearl_composite", frame_mat="cdi3_cedar_slat_trim", emi_mat="cdi_emi_warm", thick=0.24,
        )

    # ---- FURNISH BOTH COMPLETE WALKABLE SCI-FI APARTMENTS (APT 01 WEST & APT 02 EAST)! ----
    for apt_i, sgn in enumerate((-1.0, +1.0)):
        # Local coordinates mirrored cleanly for West (sgn=-1) and East (sgn=+1):
        #   Inner hallway wall at X = sgn * 1.67, Outer window wall at X = sgn * 8.66
        #   South balcony wall at Y = -7.66, North rear bathroom partition at Y = +4.80
        # 1. Sleek Built-In Sci-Fi Pod-Bed Frame (`X = sgn * 6.4, Y = +2.4`) w/ glowing headboard cove & layered cushions!
        bx, by = sgn * 6.55, +2.45
        b.chamfer_box((bx, by, Z2 + 0.22), (2.45, 1.95, 0.36), cut=0.05, mat="cdi3_cedar_slat_trim", bucket="plate")
        b.chamfer_box((bx, by, Z2 + 0.50), (2.25, 1.78, 0.24), cut=0.06, mat="cdi3_hab_pearl_composite", bucket="smooth")
        b.chamfer_box((bx - sgn * 0.26, by, Z2 + 0.56), (1.45, 1.82, 0.14), cut=0.04,
                      mat="cdi2_velvet_emerald" if apt_i == 0 else "cdi2_velvet_burgundy", bucket="smooth")
        # Headboard & pillows against outer wall
        b.chamfer_box((sgn * 8.32, by, Z2 + 0.92), (0.28, 2.35, 1.35), cut=0.04, mat="cdi3_cedar_slat_trim", bucket="plate")
        b.box((sgn * 8.16, by, Z2 + 1.48), (0.06, 2.15, 0.05), "cdi_emi_warm", bucket="raw")
        for py_o in (-0.42, +0.42):
            b.chamfer_box((sgn * 7.68, by + py_o, Z2 + 0.70), (0.48, 0.68, 0.16), cut=0.05, mat="cdi2_marble_veined", bucket="smooth")

        # 2. Modular Built-In Synth-Kitchenette flush against hallway partition (`X = sgn * 2.55, Y = -3.8`)!
        b.include_part(
            mkl.build_mkl_hab_galley_kitchenette_4m,
            loc=(sgn * 2.48, -3.8, Z2),
            rot_deg=(0.0, 0.0, 90.0 if sgn < 0 else -90.0),
            scale=0.84,
        )
        # Breakfast island counter stools facing kitchenette
        b.add_bar_stool((sgn * 3.55, -3.2, Z2), seat_mat="cdi3_cedar_slat_trim", frame_mat="cdi_slate_titanium")
        b.add_bar_stool((sgn * 3.55, -4.4, Z2), seat_mat="cdi3_cedar_slat_trim", frame_mat="cdi_slate_titanium")

        # 3. Panoramic Window Work-Desk w/ Holo-Terminal (`X = sgn * 7.55, Y = -1.6`, facing outer window!)
        b.include_part(
            mkl.build_mkl_personal_workstation_desk,
            loc=(sgn * 7.55, -1.6, Z2),
            rot_deg=(0.0, 0.0, -90.0 if sgn < 0 else +90.0),
            scale=0.86,
        )

        # 4. Living Lounge Zone (`X = sgn * 5.6, Y = -5.2`) w/ curved sofa, holo coffee table & Wall Holo-Screen!
        b.include_part(
            mkl.build_mkl_lounge_sofa_curved,
            loc=(sgn * 5.75, -4.6, Z2),
            rot_deg=(0.0, 0.0, 90.0 if sgn > 0 else -90.0),
            scale=0.72,
        )
        b.include_part(mkl.build_mkl_holo_coffee_table, loc=(sgn * 4.55, -5.8, Z2), scale=0.72)
        # Wall-mounted glowing entertainment / communications holo-screen on South corner pier!
        b.chamfer_box((sgn * 7.6, -7.45, Z2 + 1.68), (1.75, 0.14, 1.05), cut=0.02, mat="cdi_slate_titanium", bucket="mech")
        b.atlas_quad((sgn * 7.6, -7.35, Z2 + 1.68), 1.56, 0.88, atlas="ui",
                     region="weather_atmo" if apt_i == 0 else "subspace_comms", facing="+Y")

        # 5. Open-Portal Private Bathroom Alcove (`Y in [+4.8, +7.6], X in [sgn*4.4 .. sgn*8.5]`)!
        b.add_wall_with_openings(
            (sgn * 6.25, +4.80, Z2), 4.6, part_h, facing="-Y",
            openings=[{"pos": -sgn * 1.1, "w": 1.45, "z0": 0.0, "z1": 2.6, "kind": "door"}],
            wall_mat="cdi3_hab_pearl_composite", frame_mat="cdi_slate_titanium", emi_mat=None, thick=0.22,
        )
        # Walk-in architectural cedar-slat shower privacy screen + floating stone vanity & polished chrome mirror (ZERO glass!)
        for sl_i in range(7):
            b.box((sgn * 7.8, +5.45 + sl_i * 0.28, Z2 + 1.25), (0.055, 0.09, 2.38), "cdi3_cedar_slat_trim", bucket="mech")
        b.chamfer_box((sgn * 5.8, +7.18, Z2 + 0.82), (1.55, 0.62, 0.24), cut=0.03, mat="cdi2_marble_veined", bucket="plate")
        b.box((sgn * 5.8, +7.44, Z2 + 1.56), (1.28, 0.04, 0.86), "mk_chrome", bucket="smooth")
        b.box((sgn * 5.8, +7.46, Z2 + 2.02), (1.28, 0.05, 0.04), "cdi_emi_warm", bucket="raw")

    if not cutaway_roof:
        b.box((0.0, 0.0, H - 0.18), (W + 0.36, D + 0.36, 0.36), "cdi3_composite_concrete", bucket="struct")
        b.include_part(mkh.build_mkh_rooftop_solar_bank_4m, loc=(-4.4, +1.2, H), scale=0.95)
        b.include_part(mkh.build_mkh_rooftop_solar_bank_4m, loc=(+4.4, +1.2, H), scale=0.95)
        b.include_part(mkl.build_mkl_rooftop_hvac_chiller_4m, loc=(0.0, +4.8, H), scale=0.82)

    # Wave 5B Tier-3 AAA Residential Hab-Suite Detail Pass (apartment keypads, balcony sliding tracks, vanity drawers, HVAC)
    cdi.add_tier3_interior_shell_dress(
        b, W=W, D=D, H=H, Z2=Z2, cutaway_roof=cutaway_roof,
        palette_overrides={"hull": "cdi3_hab_pearl_composite", "wood": "cdi3_cedar_slat_trim", "accent": "cdi3_cafe_warm_metal"},
        baseboard_mat="cdi3_hab_slate_floor", wainscot_mat="cdi3_cedar_slat_trim", duct_mat="cdi_slate_titanium",
        emi_key="emi_warm", emi_slot="cdi_emi_warm",
        front_door=(0.0, 3.4, 3.2),
        mfd_tile="weather_atmo",
    )
    ad = cdi.make_cdi_t3_adapter(b, palette_overrides={"hull": "cdi3_hab_pearl_composite", "wood": "cdi3_cedar_slat_trim"})
    for sgn in (-1.0, +1.0):
        # 2F Apartment hallway entry keypads & overhead balcony sliding tracks (strictly outside clear door openings!)
        t3.add_keypad_access_terminal(
            ad, center=(sgn * 1.40, +2.78, Z2 + 1.38), width=0.16, height=0.26, depth=0.048,
            rot=(0.0, 0.0, math.pi * 0.5 if sgn < 0 else -math.pi * 0.5),
            housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic", scan_mat="emi_warm", status_mat="emi_green",
        )
        t3.add_sliding_door_track_and_seal(
            ad, center=(sgn * 5.2, -hd + 0.42, Z2 + 2.98), length=3.20, track_w=0.14, track_h=0.082, is_overhead=True,
            track_mat="gunmetal", rail_mat="chrome", seal_mat="rubber", carriage_mat="frame",
        )
        t3.add_recessed_drawer_pull_front(
            ad, center=(sgn * 5.8, +6.85, Z2 + 0.80), width=1.18, height=0.20, thick=0.024,
            front_mat="wood", recess_mat="dark", pull_mat="chrome", trim_mat="gunmetal",
        )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_slate_titanium")


# ===========================================================================
# CANONICAL 12-MODULE WAVE 3 CATALOG (PORTALS, FLOOR LEVELS & STAIR Z-LINKS!)
# ===========================================================================
CDI3_CATALOG: list[dict[str, Any]] = [
    # --- Group A: 6 Contrasting 100% Sci-Fi Neighborhood, Alley, Walkway & Transit Silhouettes ---
    {
        "id": "cdi3_hillside_terrace_townhomes_24m",
        "group": "A_diverse_silhouettes_w3",
        "culture_tier": "arden_hillside_residential",
        "footprint_m": [24.0, 18.0, 16.0],
        "builder": build_cdi3_hillside_terrace_townhomes_24m,
        "supports_cutaway": False,
        "portals": [
            {"id": "terrace_west_entry", "pos": [-7.7, -7.03, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 3.2, "height_m": 3.2},
            {"id": "terrace_east_entry", "pos": [+7.8, -7.23, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 3.2, "height_m": 3.2},
        ],
        "floor_z_levels": [0.0, 4.0, 8.0, 12.0],
        "stair_links": [{"from": [-2.6, -7.8, 0.0], "to": [+2.6, -7.8, 4.0], "width_m": 2.25}],
        "desc": "24x18x16m Sci-Fi Arden stepped hillside terrace habitats w/ cantilevered concrete slabs, thermo-cedar louvers, solar-blade roof pergolas, glass balconies & external stairs",
    },
    {
        "id": "cdi3_underworld_noodle_alley_block_24m",
        "group": "A_diverse_silhouettes_w3",
        "culture_tier": "underworld_cyber_alley",
        "footprint_m": [24.0, 20.0, 22.0],
        "builder": build_cdi3_underworld_noodle_alley_block_24m,
        "supports_cutaway": False,
        "portals": [
            {"id": "alley_south", "pos": [0.0, -9.85, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 8.0, "height_m": 5.2},
            {"id": "alley_north", "pos": [0.0, +9.85, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": 8.0, "height_m": 5.2},
        ],
        "floor_z_levels": [0.0, 5.2, 10.6],
        "desc": "24x20x22m 2-level covered Underworld Conduit Alley bisecting a gritty megablock, heavily kitbashed w/ mku_ noodle bar, neon blades, festoons, roll shutters, pipes & fire-escape bridges",
    },
    {
        "id": "cdi3_skybridge_arcade_galleria_28m",
        "group": "A_diverse_silhouettes_w3",
        "culture_tier": "concord_skybridge_galleria",
        "footprint_m": [28.0, 20.0, 20.0],
        "builder": build_cdi3_skybridge_arcade_galleria_28m,
        "supports_cutaway": False,
        "portals": [
            {"id": "galleria_south",   "pos": [0.0, -9.80, 0.0],   "normal": [0.0, -1.0, 0.0], "width_m": 11.0, "height_m": 4.4},
            {"id": "skybridge_west",   "pos": [-14.0, -0.4, 8.5],  "normal": [-1.0, 0.0, 0.0], "width_m": 5.2,  "height_m": 3.8},
            {"id": "skybridge_east",   "pos": [+14.0, -0.4, 8.5],  "normal": [+1.0, 0.0, 0.0], "width_m": 5.2,  "height_m": 3.8},
        ],
        "floor_z_levels": [0.0, 4.4, 8.5],
        "stair_links": [
            {"from": [-1.35, -4.2, 0.0], "to": [-1.35, +1.8, 4.4], "width_m": 2.0, "kind": "escalator_up"},
            {"from": [+1.35, +1.8, 4.4], "to": [+1.35, -4.2, 0.0], "width_m": 2.0, "kind": "escalator_down"},
            {"from": [-4.0, +5.4, 4.4],  "to": [-4.0, 0.0, 8.5],   "width_m": 2.2, "kind": "upper_stair_w"},
            {"from": [+4.0, +5.4, 4.4],  "to": [+4.0, 0.0, 8.5],   "width_m": 2.2, "kind": "upper_stair_e"},
        ],
        "desc": "28x20x20m Multi-level futuristic terraced titanium-and-glass shopping galleria w/ twin escalators, upper stairs, recessed storefronts & enclosed Z=+8.5m panoramic skybridge tube",
    },
    {
        "id": "cdi3_high_society_embassy_pavilion_32m",
        "group": "A_diverse_silhouettes_w3",
        "culture_tier": "concord_high_society_embassy",
        "footprint_m": [32.0, 26.0, 26.0],
        "builder": build_cdi3_high_society_embassy_pavilion_32m,
        "supports_cutaway": False,
        "portals": [
            {"id": "embassy_atrium_south", "pos": [0.0, -7.80, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 10.4, "height_m": 7.4},
        ],
        "floor_z_levels": [0.0],
        "desc": "32x26x26m Monumental Andor/Coruscant High-Society Concord Embassy Pavilion w/ sweeping cantilevered travertine & Nero Marquina wings, arched brass-glass vault & gilded astrolabe court",
    },
    {
        "id": "cdi3_elevated_tram_maglev_transfer_hub_32m",
        "group": "A_diverse_silhouettes_w3",
        "culture_tier": "concord_dual_rail_transit",
        "footprint_m": [32.0, 20.0, 16.0],
        "builder": build_cdi3_elevated_tram_maglev_transfer_hub_32m,
        "supports_cutaway": False,
        "portals": [
            {"id": "tram_concourse_south", "pos": [0.0, -9.80, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 28.0, "height_m": 4.2},
            {"id": "maglev_deck_west",     "pos": [-16.0, +2.0, 7.5],"normal": [-1.0, 0.0, 0.0], "width_m": 6.4,  "height_m": 4.8},
            {"id": "maglev_deck_east",     "pos": [+16.0, +2.0, 7.5],"normal": [+1.0, 0.0, 0.0], "width_m": 6.4,  "height_m": 4.8},
        ],
        "floor_z_levels": [0.0, 7.5],
        "stair_links": [
            {"from": [+7.2, +0.2, 0.0], "to": [-4.2, +0.2, 7.5], "width_m": 2.0, "kind": "escalator_up"},
            {"from": [-4.2, +2.7, 7.5], "to": [+7.2, +2.7, 0.0], "width_m": 2.0, "kind": "escalator_down"},
            {"from": [+7.2, +5.2, 0.0], "to": [-4.2, +5.2, 7.5], "width_m": 2.4, "kind": "grand_stair"},
        ],
        "desc": "32x20x16m Twin-tier futuristic rail interchange: street-level articulated tram pavilion (Z=0) + elevated maglev station deck (Z=+7.5m) w/ escalators, stairs, turbolift & mktr_ trains (ZERO road cars!)",
    },
    {
        "id": "cdi3_harbor_maritime_guildhouse_28m",
        "group": "A_diverse_silhouettes_w3",
        "culture_tier": "coastal_hydro_port_guild",
        "footprint_m": [28.0, 20.0, 22.0],
        "builder": build_cdi3_harbor_maritime_guildhouse_28m,
        "supports_cutaway": False,
        "portals": [
            {"id": "harbor_hall_west", "pos": [-8.5, -7.43, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 5.0, "height_m": 4.0},
            {"id": "drydock_bay_east", "pos": [+6.7, -7.43, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 9.4, "height_m": 6.4},
        ],
        "floor_z_levels": [0.0],
        "desc": "28x20x22m Sci-Fi Hydro-Port & Maritime Operations Guild w/ armored marine-titanium hull, cantilevered orange hydro-crane gantry, aerospace control bridge, seawall steps & open hydrofoil drydock bay",
    },
    # --- Group B: 6 Brand-New Enterable Multi-Floor Walkable Sci-Fi Gameplay Interiors ---
    {
        "id": "cdi3_interior_concord_security_precinct_20m",
        "group": "B_walkable_interiors_w3",
        "culture_tier": "concord_security_hq",
        "footprint_m": [20.0, 18.0, 9.0],
        "builder": build_cdi3_interior_concord_security_precinct_20m,
        "supports_cutaway": True,
        "portals": [
            {"id": "precinct_entry_south", "pos": [0.0, -8.83, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 4.2, "height_m": 3.4},
        ],
        "floor_z_levels": [0.0, 4.2],
        "stair_links": [{"from": [-6.2, -1.8, 0.0], "to": [-6.2, +3.8, 4.2], "width_m": 2.15}],
        "desc": "20x18x9m 2F Concord Security Precinct HQ w/ curved intake desk, glowing 3D holo sector map table, mkh armory wall, 2 amber energy-field holding cells & 2F Chief's briefing mezzanine",
    },
    {
        "id": "cdi3_interior_blackmarket_smuggler_den_18m",
        "group": "B_walkable_interiors_w3",
        "culture_tier": "underworld_smuggler_hideout",
        "footprint_m": [18.0, 16.0, 8.0],
        "builder": build_cdi3_interior_blackmarket_smuggler_den_18m,
        "supports_cutaway": True,
        "portals": [
            {"id": "alley_shutter_south", "pos": [-0.6, -7.83, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 3.6, "height_m": 3.2},
            {"id": "escape_door_north",   "pos": [+4.8, +7.83, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": 2.6, "height_m": 3.0},
        ],
        "floor_z_levels": [0.0, 3.8],
        "stair_links": [{"from": [-3.6, +6.0, 0.0], "to": [+1.2, +6.0, 3.8], "width_m": 2.05}],
        "desc": "18x16x8m 2F neon-lit Blackmarket Smuggler Den entered via half-raised alley roll-shutter w/ holo-ledger table, ship-mod workbench, contraband crates, caged lockers & 2F steel catwalk lookout",
    },
    {
        "id": "cdi3_interior_starport_observation_lounge_24m",
        "group": "B_walkable_interiors_w3",
        "culture_tier": "concord_starport_hospitality",
        "footprint_m": [24.0, 18.0, 10.0],
        "builder": build_cdi3_interior_starport_observation_lounge_24m,
        "supports_cutaway": True,
        "portals": [
            {"id": "lounge_concourse_south", "pos": [0.0, -8.83, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 4.8, "height_m": 3.8},
        ],
        "floor_z_levels": [0.0, 4.6],
        "stair_links": [{"from": [+9.8, -5.4, 0.0], "to": [+9.8, +0.8, 4.6], "width_m": 2.25}],
        "desc": "24x18x10m 2F Starport Observation Lounge w/ sweeping canted panoramic landing-pad windows, curved cocktail bar, triple PRT-03 departure wall, luxury booths & cantilevered glass sky-balcony",
    },
    {
        "id": "cdi3_interior_civic_data_archive_library_22m",
        "group": "B_walkable_interiors_w3",
        "culture_tier": "concord_civic_archive",
        "footprint_m": [22.0, 18.0, 11.0],
        "builder": build_cdi3_interior_civic_data_archive_library_22m,
        "supports_cutaway": True,
        "portals": [
            {"id": "archive_south", "pos": [0.0, -8.83, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 4.6, "height_m": 4.0},
        ],
        "floor_z_levels": [0.0, 4.8],
        "stair_links": [{"from": [-3.2, +6.6, 0.0], "to": [+3.2, +6.6, 4.8], "width_m": 2.6}],
        "desc": "22x18x11m Sunlit 2F Sci-Fi Holographic Data Archive Atrium w/ soaring optical-crystal shelving monoliths, carved holo-study carrels, circular archivist desk & 360-deg cantilevered mezzanine",
    },
    {
        "id": "cdi3_interior_corner_cafe_bakery_16m",
        "group": "B_walkable_interiors_w3",
        "culture_tier": "urban_scifi_hospitality",
        "footprint_m": [16.0, 14.0, 8.0],
        "builder": build_cdi3_interior_corner_cafe_bakery_16m,
        "supports_cutaway": True,
        "portals": [
            {"id": "cafe_corner_south", "pos": [+1.2, -6.83, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 3.2, "height_m": 3.0},
        ],
        "floor_z_levels": [0.0, 3.9],
        "stair_links": [{"from": [+5.8, +0.4, 0.0], "to": [+5.8, +5.6, 3.9], "width_m": 2.05}],
        "desc": "16x14x8m Grounded Sci-Fi Corner Cafe & Synth-Patisserie w/ cantilevered bronze/cedar corner canopy, outdoor bistro patio, curved espresso & stasis-pastry bar, booths & sunlit 2F reading loft",
    },
    {
        "id": "cdi3_interior_walkin_apartment_block_18m",
        "group": "B_walkable_interiors_w3",
        "culture_tier": "urban_scifi_hab_suites",
        "footprint_m": [18.0, 16.0, 9.0],
        "builder": build_cdi3_interior_walkin_apartment_block_18m,
        "supports_cutaway": True,
        "portals": [
            {"id": "lobby_south",         "pos": [0.0, -7.83, 0.0],  "normal": [0.0, -1.0, 0.0], "width_m": 3.4, "height_m": 3.2},
            {"id": "apt01_entry_inner",   "pos": [-1.55, +1.40, 4.2],"normal": [+1.0, 0.0, 0.0], "width_m": 2.2, "height_m": 2.8},
            {"id": "apt02_entry_inner",   "pos": [+1.55, +1.40, 4.2],"normal": [-1.0, 0.0, 0.0], "width_m": 2.2, "height_m": 2.8},
            {"id": "apt01_balcony_south", "pos": [-5.20, -7.83, 4.2],"normal": [0.0, -1.0, 0.0], "width_m": 2.6, "height_m": 2.9},
            {"id": "apt02_balcony_south", "pos": [+5.20, -7.83, 4.2],"normal": [0.0, -1.0, 0.0], "width_m": 2.6, "height_m": 2.9},
        ],
        "floor_z_levels": [0.0, 4.2],
        "stair_links": [{"from": [-3.6, +6.2, 0.0], "to": [+1.8, +6.2, 4.2], "width_m": 2.15}],
        "desc": "18x16x9m Enterable 2F Hab-Suite Residential Block w/ concierge lobby, parcel lockers, olive tree & wide stair opening cleanly into TWO fully furnished walkable sci-fi apartments w/ exterior balconies",
    },
]
CDI3_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in CDI3_CATALOG}


# ===========================================================================
# In-Memory Cache API & Standalone GLB Exporter (12 Wave 3 Modules + Manifest!)
# ===========================================================================
def build_cdi3_kit_cache(
    mats: dict[str, bpy.types.Material] | None = None,
    *,
    part_ids: list[str] | None = None,
    cutaway_roof: bool = False,
    twilight: bool = False,
    export_dir: str | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, Any]]:
    """Builds, caches, and optionally exports all 12 Wave 3 City Diversity & Interiors modules (+ manifest)."""
    theme_mats = mats if mats is not None else build_cdi3_materials(twilight=twilight)
    targets = CDI3_CATALOG if part_ids is None else [CDI3_BY_ID[pid] for pid in part_ids]
    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    for idx, spec in enumerate(targets, 1):
        pid = spec["id"]
        t0 = time.time()
        mesh_name = f"{pid}__cutaway" if (cutaway_roof and spec.get("supports_cutaway")) else pid
        cb = CityDiversityBuilderW3(mesh_name)
        if spec.get("supports_cutaway"):
            spec["builder"](cb, cutaway_roof=cutaway_roof)
        else:
            spec["builder"](cb)
        mesh = cb.finish(theme_mats)
        cache[mesh_name] = mesh

        tris = mk._mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = mk._mesh_bounds(mesh)
        size = [round(bmax[i] - bmin[i], 3) for i in range(3)]
        slot_keys = json.loads(mesh.get("mk_slot_keys", "[]"))
        # Strict ZERO dark_metal bleed assertion
        assert all("dark_metal" not in s.lower() for s in slot_keys), f"dark_metal bleed detected in {pid}: {slot_keys}"
        total_tris += tris

        size_bytes = 0
        glb_rel = None
        if export_dir:
            tmp_obj = bpy.data.objects.new(pid, mesh)
            bpy.context.scene.collection.objects.link(tmp_obj)
            glb_path = os.path.join(export_dir, f"{pid}.glb")
            export_glb(tmp_obj, glb_path)
            size_bytes = os.path.getsize(glb_path)
            glb_rel = os.path.relpath(glb_path, PROJECT).replace(os.sep, "/")
            bpy.data.objects.remove(tmp_obj, do_unlink=True)

        rec: dict[str, Any] = {
            "index": idx,
            "id": pid,
            "group": spec["group"],
            "culture_tier": spec["culture_tier"],
            "description": spec["desc"],
            "visual_glb": glb_rel,
            "ue_static_mesh": f"{CDI3_UE_FOLDER}/SM_{pid}.SM_{pid}",
            "triangles": tris,
            "vertices": verts,
            "size_bytes": size_bytes,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": size,
            "portals": spec.get("portals", []),
            "floor_z_levels": spec.get("floor_z_levels", [0.0]),
            "stair_links": spec.get("stair_links", []),
            "materials": slot_keys,
            "material_slots": slot_keys,
            "build_s": round(time.time() - t0, 2),
        }
        manifest_parts.append(rec)
        if verbose:
            kb = f"{size_bytes // 1024:5d} KB" if export_dir else "in-mem "
            print(
                f"[city_diversity_interiors_kit_w3] ({idx:02d}/{len(targets):02d}) {pid:48s} | "
                f"{tris:7,d} tris | {size[0]:5.1f}x{size[1]:5.1f}x{size[2]:5.1f}m | {kb} ({rec['build_s']:.2f}s)",
                flush=True,
            )

    manifest: dict[str, Any] = {
        "schema_version": "1.0.0",
        "kit_id": "city_diversity_interiors_kit_w3",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "ue_content_folder": CDI3_UE_FOLDER,
        "module_count": len(manifest_parts),
        "total_unique_tris": total_tris,
        "avg_tris_per_module": round(total_tris / max(1, len(manifest_parts)), 1),
        "parts": manifest_parts,
    }

    if export_dir:
        man_path = os.path.join(export_dir, "city_diversity_interiors_kit_w3_manifest.json")
        with open(man_path, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[city_diversity_interiors_kit_w3] Wrote manifest ({len(manifest_parts)} modules, "
                f"{total_tris:,d} total unique tris): {man_path}",
                flush=True,
            )

    return cache, manifest


def export_all_cdi3_kit(out_dir: str = CDI3_OUT_DIR) -> dict[str, Any]:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    _cache, manifest = build_cdi3_kit_cache(twilight=False, export_dir=out_dir, verbose=True)
    return manifest


if __name__ == "__main__":
    export_all_cdi3_kit()
