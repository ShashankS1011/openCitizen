#!/usr/bin/env python3
"""SpaceGame City Architectural Diversity & Walkable Multi-Floor Interior Kit — Wave 2
(`city_diversity_interiors_kit_w2.py`).

Builds and exports 12 brand-new, Nanite-tier, dual-scale scanned-PBR urban architecture
& true enterable walkable multi-floor interior modules (zero overlap with Wave 1!) into
`SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w2/`:

  Group A — 6 Brand-New Contrasting Urban Building Silhouettes (Zero Overlap with Wave 1!):
    1. `cdi2_civic_courthouse_hall_36m.glb`      — 36×30×36m Monumental Andor/Coruscant Concord Tribunal Hall w/ battered travertine & charcoal-titanium mega-buttresses, trapezoidal bronze-glass portal & open marble rotunda
    2. `cdi2_botanical_greenhouse_tower_32m.glb` — 32×28×52m Stepped curved glass-and-titanium conservatory w/ visible lush sky-gardens
    3. `cdi2_modular_container_flats_32m.glb`    — 32×22×32m Modular chamfered sci-fi alloy hab-pod stack in diagonal exo-truss w/ suspended walkways, holo-blades & open courtyard arcade
    4. `cdi2_cantilever_research_lab_32m.glb`    — 32×28×44m Asymmetric 10m-overhanging aerospace lab w/ rooftop dish arrays & open atrium
    5. `cdi2_artdeco_residential_crescent_32m.glb` — 32×24×40m Sweeping curved crescent limestone tower w/ champagne-gold Juliet balconies
    6. `cdi2_weathered_foundry_brewery_32m.glb`  — 32×26×28m Grounded hard-sci-fi thermal-foundry & synth-taproom loft w/ brutalist bulkheads, cryo-fermentation spheres & angled armored exhaust stacks

  Group B — 6 MORE True Enterable Walkable Multi-Floor Interiors (Open, Furnished & Navigable!):
    7.  `cdi2_interior_starport_customs_lounge_24m.glb`    — 24×18×9m 2F customs/departure hall w/ scanner arches, PRT-03 boards & mezzanine
    8.  `cdi2_interior_bounty_armory_guild_16m.glb`        — 16×16×8m 2F tactical armory guild w/ weapon racks, EVA lockers, NAV-01 holo table & balcony
    9.  `cdi2_interior_covered_market_bazaar_24m.glb`      — 24×20×11m 2F skylight indoor bazaar w/ 6 ground stalls, fountain & wrap-around upper stalls
    10. `cdi2_interior_ship_parts_garage_20m.glb`          — 20×16×8m Walk-in mechanic bay w/ 6m roll-up door, hoist crane, thrusters & welding bot
    11. `cdi2_interior_luxury_hotel_lobby_20m.glb`         — 20×18×10m 2F boutique hotel lobby w/ marble concierge, floating curved stair & champagne lounge
    12. `cdi2_interior_underground_tram_station_24m.glb`   — 24×18×12m Street pavilion descending cleanly underground (Z=0 -> -6m) to maglev platform!

All 6 Permanent Manmade Design Laws (`Docs/MODULAR_GRAMMAR.md`) enforced 100%:
  - 100% world-aligned dual-scale CC0 scanned PBR (`SourceAssets/pbr_library/`) + beveled panel seams
  - ZERO `dark_metal` (diamond-plate tread) bleed anywhere (strictly asserted!)
  - Preserved exact 2K `scifi_signage_atlas.png` & `ui_screens_atlas.png` UVs on solid metallic backing plates
  - `WALL_T = 0.34 m >= 0.28 m` opaque shells (zero Lumen light leaks) + `-4.0 m` (or `-7.2 m`) foundation skirts
  - Real open walkable doorways (`>= 2.4 × 2.8 m`) & walkable stairs/escalators (`>= 2.0 m` wide)
  - Heavy cross-kitbashing across ALL 5 Tier-1 `micro_kit*` libraries (including `micro_kit_hangar_armory`!)

Usage (ALWAYS run on live AWS NVIDIA L4 GPU — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/city_diversity_interiors_kit_w2.py \\
      --sync-out SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w2
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from typing import Any, Callable

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import city_diversity_interiors_kit as cdi  # noqa: E402
from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import micro_kit_hangar_armory as mkh  # noqa: E402
from loc_kit import micro_kit_living_civic as mkl  # noqa: E402
from loc_kit import micro_kit_variants as mkv  # noqa: E402
from loc_kit import micro_kit_variants_wave2 as mkv2  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

CDI2_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "city_diversity_interiors_kit_w2")
CDI2_UE_FOLDER = "/Game/Art/Modular/CityDiversityInteriorsKitW2"

WALL_T = 0.34
FOUNDATION_DEPTH = -4.0

# ---------------------------------------------------------------------------
# Unified Bevel & SubD Buckets + Superset Distinct Material Slots (All 5 Micro-Kits + W1 + W2!)
# ---------------------------------------------------------------------------
CDI2_BUCKETS: dict[str, tuple[float, int, float, int]] = {
    **cdi.CDI_BUCKETS,
}

CDI2_EXTRA_SLOTS: list[str] = [
    # Civic Monumental & Luxury Hospitality
    "cdi2_travertine_fluted",    # Warm creamy fluted civic travertine (`sandstone_block`)
    "cdi2_marble_veined",        # Honed luminous veined cream civic/hotel marble (`adobe_plaster` + coat)
    "cdi2_champagne_gold",       # Satin brushed champagne-gold Art Deco & luxury metalwork (`brushed_titanium`)
    "cdi2_velvet_burgundy",      # Plush burgundy-merlot boutique hotel upholstery (`canvas_tarp`)
    "cdi2_velvet_emerald",       # Deep botanical emerald lounge seating (`canvas_tarp`)
    # Modular Working-Class Container Hues (distinct weathered industrial painted corrugated steel!)
    "cdi2_container_teal",       # Weathered harbor-teal corrugated shipping container (`corrugated_rust`)
    "cdi2_container_rust_red",   # Weathered oxide-crimson corrugated container (`corrugated_rust`)
    "cdi2_container_ochre",      # Sun-faded mustard-ochre industrial container (`corrugated_rust`)
    "cdi2_container_navy",       # Deep maritime navy-slate corrugated container (`corrugated_rust`)
    # Industrial Heritage Foundry / Brewery
    "cdi2_foundry_brick",        # Weathered reddish-umber industrial factory masonry (`sandstone_block`)
    "cdi2_copper_vat",           # Warm burnished brewery copper kettles & piping (`brushed_titanium`)
    # High-Tech Aerospace Research Lab
    "cdi2_lab_ceramic_white",    # Ultra-clean bright satin ceramic-titanium aerospace shell (`interior_plaster` + coat)
    "cdi2_lab_cobalt_accent",    # Crisp aerospace cobalt-blue structural fascia (`painted_steel`)
    # Bounty Armory & Tactical Guild
    "cdi2_armory_gunmetal",      # Moody forged obsidian-slate tactical armor walls (`painted_steel`)
    # Covered Market Bazaar Fabrics & Canopies
    "cdi2_bazaar_terracotta",    # Rich terracotta woven market canopy (`canvas_tarp`)
    "cdi2_bazaar_saffron",       # Warm golden-saffron spice stall awning (`canvas_tarp`)
    "cdi2_bazaar_indigo",        # Deep indigo woven textile canopy (`canvas_tarp`)
    "cdi2_bazaar_sage",          # Botanical sage produce stall awning (`canvas_tarp`)
    # Mechanic Garage & Underground Maglev Station
    "cdi2_garage_oil_concrete",  # Gritty oil-weathered mechanic bay floor (`concrete_brutalist`)
    "cdi2_tram_ceramic_wall",    # Glossy pale-titanium subterranean maglev station panels (`interior_plaster` + coat)
    "cdi2_tram_platform_stone",  # Honed granite subterranean boarding platform (`concrete_brutalist`)
    # Specialty Glass & Practical Emissives
    "cdi2_glass_conservatory",   # Ultra-clear shadow-transparent botanical atrium glass (lets sky-gardens shine!)
    "cdi2_water_pool",           # Shimmering translucent turquoise bazaar fountain water
    "cdi2_emi_gold",             # Rich warm 2700K champagne-gold Art Deco & hotel cove glow
    "cdi2_emi_crimson",          # Tactical bounty-guild crimson accent beacon
    "cdi2_emi_welding",          # Electric ice-blue welding arc & diagnostic holo accent
    # Sci-Fi Replacement Pass Materials (Tribunal Hall, Thermal-Foundry, Alloy Hab-Pod Stack — additive only!)
    "cdi2_tribunal_travertine",  # Honed monolithic Concord travertine-limestone (`adobe_plaster` + crisp seams)
    "cdi2_charcoal_titanium",    # Deep satin charcoal-titanium structural mega-buttress alloy (`brushed_titanium`)
    "cdi2_foundry_concrete",     # Brutalist cast gunmetal concrete bulkhead base (`concrete_brutalist`)
    "cdi2_foundry_hull_steel",   # Sloped weathered industrial bulkhead steel cladding (`painted_steel`)
    "cdi2_foundry_forge_glow",   # Warm molten-amber industrial forge & synth-taproom glow
    "cdi2_cryo_tank_white",      # Pressurized off-white/ice-grey cryo-fermentation vessel alloy (`brushed_titanium`)
    "cdi2_hab_shell_teal",       # Smooth brushed composite hab-pod shell in dusty teal (`brushed_titanium`)
    "cdi2_hab_shell_ochre",      # Smooth brushed composite hab-pod shell in warm aerospace ochre (`brushed_titanium`)
    "cdi2_hab_shell_slate",      # Smooth brushed composite hab-pod shell in cool slate titanium (`brushed_titanium`)
    "cdi2_hab_shell_rust_ceramic",  # Smooth weathered rust-ceramic composite hab-pod shell (`brushed_titanium`)
]

_ALL_RAW_W2_SLOTS: list[str] = (
    list(cdi.CDI_SLOTS)
    + list(mkh.EXTRA_HANGAR_SLOTS)
    + CDI2_EXTRA_SLOTS
)
CDI2_SLOTS: list[str] = list(dict.fromkeys(_ALL_RAW_W2_SLOTS))
CDI2_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(CDI2_SLOTS)}


def build_cdi2_materials(*, twilight: bool = False) -> dict[str, bpy.types.Material]:
    """Builds all ~128 strictly distinct scanned-PBR materials across Wave 2 + Wave 1 + all 5 micro_kits.
    ZERO `dark_metal` bleed anywhere; every slot has a unique bpy.types.Material datablock."""
    suf = "_Tw" if twilight else "_Day"
    emi_m = 1.65 if twilight else 1.0
    pfx = f"CDI2{suf}"

    mats: dict[str, bpy.types.Material] = {}

    # 1. Distinct clones of Wave 1 + all 4 micro_kit slots, PLUS `micro_kit_hangar_armory`!
    src_cdi = cdi.build_cdi_materials(twilight=twilight)
    src_mkh = mkh.build_theme_materials("studio")

    for k in cdi.CDI_SLOTS:
        mats[k] = cdi._clone_distinct_mat(src_cdi[k], f"{pfx}_w1_{k}")
    for k in mkh.EXTRA_HANGAR_SLOTS:
        if k not in mats:
            mats[k] = cdi._clone_distinct_mat(src_mkh[k], f"{pfx}_mkh_{k}")

    # Crisp luminous UI & Signage atlases with high readability in both daylight and moody interiors
    mats["mk_ui_screen"] = mk._make_atlas_material(
        f"{pfx}_UIScreen", mk.UI_ATLAS_PATH,
        emission_strength=3.8 * emi_m, roughness=0.14, base_mult=0.22,
    )
    mats["mk_signage_plate"] = mk._make_atlas_material(
        f"{pfx}_SignagePlate", mk.SIGNAGE_ATLAS_PATH,
        emission_strength=2.4 * emi_m, roughness=0.24, base_mult=0.55,
    )

    # 2. Brand-New Wave 2 World-Aligned Dual-Scale CC0 Scanned PBR Materials (ZERO dark_metal!)
    w2_extra: dict[str, bpy.types.Material] = {
        "cdi2_travertine_fluted": cdi._make_cdi_world_pbr(
            f"{pfx}_TravertineFluted", "sandstone_block",
            tint=(0.94, 0.88, 0.77), metallic=0.02, rough_lo=0.38, rough_hi=0.66,
            scan_scale=0.45, bump_strength=0.68, panel_scale=0.20, panel_seam_strength=0.48,
            panel_var=0.052, moss_amount=0.04, grime_amount=0.14,
        ),
        "cdi2_marble_veined": cdi._make_cdi_world_pbr(
            f"{pfx}_MarbleVeined", "adobe_plaster",
            tint=(0.96, 0.94, 0.90), metallic=0.05, rough_lo=0.14, rough_hi=0.32,
            scan_scale=0.38, bump_strength=0.32, panel_scale=0.36, panel_seam_strength=0.34,
            panel_var=0.036, moss_amount=0.0, grime_amount=0.06, coat_weight=0.45, coat_rough=0.10,
        ),
        "cdi2_champagne_gold": cdi._make_cdi_world_pbr(
            f"{pfx}_ChampagneGold", "brushed_titanium",
            tint=(0.92, 0.76, 0.44), metallic=0.90, rough_lo=0.16, rough_hi=0.34,
            scan_scale=0.72, bump_strength=0.36, panel_scale=0.28, panel_seam_strength=0.22,
            panel_var=0.028, moss_amount=0.0, grime_amount=0.10, coat_weight=0.22, coat_rough=0.16,
        ),
        "cdi2_velvet_burgundy": cdi._make_cdi_world_pbr(
            f"{pfx}_VelvetBurgundy", "canvas_tarp",
            tint=(0.44, 0.08, 0.13), metallic=0.0, rough_lo=0.72, rough_hi=0.92,
            scan_scale=2.40, bump_strength=0.58, panel_scale=0.0, panel_seam_strength=0.0,
            moss_amount=0.0, grime_amount=0.14,
        ),
        "cdi2_velvet_emerald": cdi._make_cdi_world_pbr(
            f"{pfx}_VelvetEmerald", "canvas_tarp",
            tint=(0.07, 0.30, 0.22), metallic=0.0, rough_lo=0.72, rough_hi=0.92,
            scan_scale=2.40, bump_strength=0.58, panel_scale=0.0, panel_seam_strength=0.0,
            moss_amount=0.0, grime_amount=0.14,
        ),
        "cdi2_container_teal": cdi._make_cdi_world_pbr(
            f"{pfx}_ContainerTeal", "painted_steel",
            tint=(0.18, 0.66, 0.68), metallic=0.32, rough_lo=0.40, rough_hi=0.70,
            scan_scale=0.62, bump_strength=0.78, panel_scale=0.28, panel_seam_strength=0.34,
            panel_var=0.075, moss_amount=0.02, grime_amount=0.20,
        ),
        "cdi2_container_rust_red": cdi._make_cdi_world_pbr(
            f"{pfx}_ContainerRustRed", "painted_steel",
            tint=(0.82, 0.26, 0.18), metallic=0.28, rough_lo=0.44, rough_hi=0.74,
            scan_scale=0.62, bump_strength=0.82, panel_scale=0.28, panel_seam_strength=0.34,
            panel_var=0.080, moss_amount=0.02, grime_amount=0.22,
        ),
        "cdi2_container_ochre": cdi._make_cdi_world_pbr(
            f"{pfx}_ContainerOchre", "painted_steel",
            tint=(0.94, 0.68, 0.20), metallic=0.26, rough_lo=0.42, rough_hi=0.72,
            scan_scale=0.62, bump_strength=0.80, panel_scale=0.28, panel_seam_strength=0.34,
            panel_var=0.075, moss_amount=0.02, grime_amount=0.20,
        ),
        "cdi2_container_navy": cdi._make_cdi_world_pbr(
            f"{pfx}_ContainerNavy", "painted_steel",
            tint=(0.24, 0.42, 0.72), metallic=0.36, rough_lo=0.40, rough_hi=0.70,
            scan_scale=0.62, bump_strength=0.78, panel_scale=0.28, panel_seam_strength=0.34,
            panel_var=0.070, moss_amount=0.02, grime_amount=0.22,
        ),
        "cdi2_foundry_brick": cdi._make_cdi_world_pbr(
            f"{pfx}_FoundryBrick", "sandstone_block",
            tint=(0.56, 0.24, 0.16), metallic=0.0, rough_lo=0.64, rough_hi=0.90,
            scan_scale=0.78, bump_strength=0.94, panel_scale=0.72, panel_seam_strength=0.66,
            panel_var=0.095, moss_amount=0.08, grime_amount=0.40,
        ),
        "cdi2_copper_vat": cdi._make_cdi_world_pbr(
            f"{pfx}_CopperVat", "brushed_titanium",
            tint=(0.88, 0.46, 0.22), metallic=0.92, rough_lo=0.16, rough_hi=0.36,
            scan_scale=0.76, bump_strength=0.36, panel_scale=0.30, panel_seam_strength=0.24,
            panel_var=0.032, moss_amount=0.0, grime_amount=0.16, coat_weight=0.20, coat_rough=0.18,
        ),
        "cdi2_lab_ceramic_white": cdi._make_cdi_world_pbr(
            f"{pfx}_LabCeramicWhite", "interior_plaster",
            tint=(0.94, 0.96, 0.98), metallic=0.12, rough_lo=0.18, rough_hi=0.36,
            scan_scale=0.54, bump_strength=0.34, panel_scale=0.22, panel_seam_strength=0.46,
            panel_var=0.032, moss_amount=0.0, grime_amount=0.08, coat_weight=0.32, coat_rough=0.14,
        ),
        "cdi2_lab_cobalt_accent": cdi._make_cdi_world_pbr(
            f"{pfx}_LabCobaltAccent", "painted_steel",
            tint=(0.14, 0.36, 0.72), metallic=0.58, rough_lo=0.22, rough_hi=0.42,
            scan_scale=0.62, bump_strength=0.40, panel_scale=0.26, panel_seam_strength=0.34,
            panel_var=0.030, moss_amount=0.0, grime_amount=0.12, coat_weight=0.25, coat_rough=0.16,
        ),
        "cdi2_armory_gunmetal": cdi._make_cdi_world_pbr(
            f"{pfx}_ArmoryGunmetal", "painted_steel",
            tint=(0.25, 0.28, 0.33), metallic=0.66, rough_lo=0.30, rough_hi=0.54,
            scan_scale=0.66, bump_strength=0.58, panel_scale=0.28, panel_seam_strength=0.48,
            panel_var=0.045, moss_amount=0.0, grime_amount=0.20,
        ),
        "cdi2_bazaar_terracotta": cdi._make_cdi_world_pbr(
            f"{pfx}_BazaarTerracotta", "canvas_tarp",
            tint=(0.76, 0.28, 0.14), metallic=0.0, rough_lo=0.72, rough_hi=0.92,
            scan_scale=1.90, bump_strength=0.76, panel_scale=0.0, panel_seam_strength=0.0,
            moss_amount=0.0, grime_amount=0.18,
        ),
        "cdi2_bazaar_saffron": cdi._make_cdi_world_pbr(
            f"{pfx}_BazaarSaffron", "canvas_tarp",
            tint=(0.90, 0.62, 0.14), metallic=0.0, rough_lo=0.70, rough_hi=0.90,
            scan_scale=1.90, bump_strength=0.74, panel_scale=0.0, panel_seam_strength=0.0,
            moss_amount=0.0, grime_amount=0.16,
        ),
        "cdi2_bazaar_indigo": cdi._make_cdi_world_pbr(
            f"{pfx}_BazaarIndigo", "canvas_tarp",
            tint=(0.14, 0.24, 0.56), metallic=0.0, rough_lo=0.72, rough_hi=0.92,
            scan_scale=1.90, bump_strength=0.74, panel_scale=0.0, panel_seam_strength=0.0,
            moss_amount=0.0, grime_amount=0.18,
        ),
        "cdi2_bazaar_sage": cdi._make_cdi_world_pbr(
            f"{pfx}_BazaarSage", "canvas_tarp",
            tint=(0.24, 0.48, 0.30), metallic=0.0, rough_lo=0.72, rough_hi=0.92,
            scan_scale=1.90, bump_strength=0.74, panel_scale=0.0, panel_seam_strength=0.0,
            moss_amount=0.0, grime_amount=0.16,
        ),
        "cdi2_garage_oil_concrete": cdi._make_cdi_world_pbr(
            f"{pfx}_GarageOilConcrete", "concrete_brutalist",
            tint=(0.26, 0.26, 0.25), metallic=0.06, rough_lo=0.38, rough_hi=0.82,
            scan_scale=0.50, bump_strength=0.82, panel_scale=0.38, panel_seam_strength=0.52,
            panel_var=0.075, moss_amount=0.0, grime_amount=0.52, coat_weight=0.12, coat_rough=0.22,
        ),
        "cdi2_tram_ceramic_wall": cdi._make_cdi_world_pbr(
            f"{pfx}_TramCeramicWall", "interior_plaster",
            tint=(0.86, 0.90, 0.93), metallic=0.14, rough_lo=0.18, rough_hi=0.36,
            scan_scale=0.56, bump_strength=0.30, panel_scale=0.30, panel_seam_strength=0.44,
            panel_var=0.028, moss_amount=0.0, grime_amount=0.08, coat_weight=0.34, coat_rough=0.14,
        ),
        "cdi2_tram_platform_stone": cdi._make_cdi_world_pbr(
            f"{pfx}_TramPlatformStone", "concrete_brutalist",
            tint=(0.46, 0.49, 0.52), metallic=0.05, rough_lo=0.28, rough_hi=0.50,
            scan_scale=0.54, bump_strength=0.46, panel_scale=0.44, panel_seam_strength=0.46,
            panel_var=0.042, moss_amount=0.0, grime_amount=0.18, coat_weight=0.16, coat_rough=0.22,
        ),
        "cdi2_glass_conservatory": cdi._make_clear_glass(
            f"{pfx}_GlassConservatory", tint=(0.90, 0.98, 0.96), fresnel_lo=0.05, fresnel_hi=0.34,
        ),
        "cdi2_water_pool": cdi._make_clear_glass(
            f"{pfx}_WaterPool", tint=(0.30, 0.86, 0.88), fresnel_lo=0.12, fresnel_hi=0.55,
        ),
        "cdi2_emi_gold": pbr.get_emissive_material(f"{pfx}_EmiGold", (1.00, 0.78, 0.36), strength=7.8 * emi_m),
        "cdi2_emi_crimson": pbr.get_emissive_material(f"{pfx}_EmiCrimson", (1.00, 0.16, 0.18), strength=8.4 * emi_m),
        "cdi2_emi_welding": pbr.get_emissive_material(f"{pfx}_EmiWelding", (0.48, 0.88, 1.00), strength=11.0 * emi_m),
        # Dedicated Sci-Fi Architectural Replacement Pass Materials (ZERO dark_metal!)
        "cdi2_tribunal_travertine": cdi._make_cdi_world_pbr(
            f"{pfx}_TribunalTravertine", "interior_plaster",
            tint=(0.94, 0.88, 0.77), metallic=0.04, rough_lo=0.28, rough_hi=0.50,
            scan_scale=0.42, bump_strength=0.44, panel_scale=0.18, panel_seam_strength=0.48,
            panel_var=0.045, moss_amount=0.0, grime_amount=0.08, coat_weight=0.14, coat_rough=0.24,
        ),
        "cdi2_charcoal_titanium": cdi._make_cdi_world_pbr(
            f"{pfx}_CharcoalTitanium", "brushed_titanium",
            tint=(0.18, 0.21, 0.26), metallic=0.86, rough_lo=0.22, rough_hi=0.42,
            scan_scale=0.66, bump_strength=0.40, panel_scale=0.22, panel_seam_strength=0.46,
            panel_var=0.036, moss_amount=0.0, grime_amount=0.12, coat_weight=0.18, coat_rough=0.18,
        ),
        "cdi2_foundry_concrete": cdi._make_cdi_world_pbr(
            f"{pfx}_FoundryConcrete", "concrete_brutalist",
            tint=(0.44, 0.46, 0.50), metallic=0.08, rough_lo=0.46, rough_hi=0.74,
            scan_scale=0.46, bump_strength=0.66, panel_scale=0.20, panel_seam_strength=0.54,
            panel_var=0.055, moss_amount=0.0, grime_amount=0.26,
        ),
        "cdi2_foundry_hull_steel": cdi._make_cdi_world_pbr(
            f"{pfx}_FoundryHullSteel", "painted_steel",
            tint=(0.50, 0.55, 0.61), metallic=0.68, rough_lo=0.28, rough_hi=0.52,
            scan_scale=0.58, bump_strength=0.52, panel_scale=0.24, panel_seam_strength=0.50,
            panel_var=0.050, moss_amount=0.0, grime_amount=0.20,
        ),
        "cdi2_foundry_forge_glow": pbr.get_emissive_material(
            f"{pfx}_FoundryForgeGlow", (1.00, 0.34, 0.05), strength=6.8 * emi_m,
        ),
        "cdi2_cryo_tank_white": cdi._make_cdi_world_pbr(
            f"{pfx}_CryoTankWhite", "interior_plaster",
            tint=(0.86, 0.90, 0.94), metallic=0.24, rough_lo=0.20, rough_hi=0.38,
            scan_scale=0.62, bump_strength=0.28, panel_scale=0.26, panel_seam_strength=0.36,
            panel_var=0.028, moss_amount=0.0, grime_amount=0.10, coat_weight=0.30, coat_rough=0.14,
        ),
        "cdi2_hab_shell_teal": cdi._make_cdi_world_pbr(
            f"{pfx}_HabShellTeal", "interior_plaster",
            tint=(0.24, 0.62, 0.66), metallic=0.18, rough_lo=0.26, rough_hi=0.44,
            scan_scale=0.60, bump_strength=0.32, panel_scale=0.24, panel_seam_strength=0.42,
            panel_var=0.036, moss_amount=0.0, grime_amount=0.12, coat_weight=0.28, coat_rough=0.16,
        ),
        "cdi2_hab_shell_ochre": cdi._make_cdi_world_pbr(
            f"{pfx}_HabShellOchre", "interior_plaster",
            tint=(0.90, 0.64, 0.20), metallic=0.16, rough_lo=0.28, rough_hi=0.46,
            scan_scale=0.60, bump_strength=0.32, panel_scale=0.24, panel_seam_strength=0.42,
            panel_var=0.038, moss_amount=0.0, grime_amount=0.12, coat_weight=0.26, coat_rough=0.16,
        ),
        "cdi2_hab_shell_slate": cdi._make_cdi_world_pbr(
            f"{pfx}_HabShellSlate", "brushed_titanium",
            tint=(0.48, 0.56, 0.65), metallic=0.58, rough_lo=0.24, rough_hi=0.44,
            scan_scale=0.62, bump_strength=0.34, panel_scale=0.24, panel_seam_strength=0.42,
            panel_var=0.034, moss_amount=0.0, grime_amount=0.12, coat_weight=0.22, coat_rough=0.16,
        ),
        "cdi2_hab_shell_rust_ceramic": cdi._make_cdi_world_pbr(
            f"{pfx}_HabShellRustCeramic", "interior_plaster",
            tint=(0.78, 0.34, 0.20), metallic=0.16, rough_lo=0.30, rough_hi=0.50,
            scan_scale=0.60, bump_strength=0.36, panel_scale=0.24, panel_seam_strength=0.42,
            panel_var=0.042, moss_amount=0.0, grime_amount=0.14, coat_weight=0.22, coat_rough=0.18,
        ),
    }
    mats.update(w2_extra)
    return mats


# ---------------------------------------------------------------------------
# `CityDiversityBuilderW2` — Unified CAD Engine Across ALL 5 Tier-1 Micro-Kit Libraries
# ---------------------------------------------------------------------------
class CityDiversityBuilderW2(
    mkl.LivingCivicMicroBuilder,
    mkf.FrontierMicroBuilder,
    mkh.HangarArmoryBuilder,
    mkv2.VariantBuilderW2,
):
    """High-craft architectural + walkable multi-floor interior CAD builder uniting ALL 5 Tier-1
    `micro_kit` libraries (`mk`, `mkl`, `mkf`, `mkh`, `mkv/mkv2`) + Wave 1 & Wave 2 primitives."""

    def _tag(self, faces, mat: str) -> None:
        idx = CDI2_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def corrugated_sheet(self, *args, **kwargs) -> None:
        if args and isinstance(args[0], (tuple, list)):
            mkv.VariantBuilder.corrugated_sheet(self, *args, **kwargs)
        elif "amp" in kwargs or "ridges" in kwargs or "warp" in kwargs:
            mkv.VariantBuilder.corrugated_sheet(self, *args, **kwargs)
        else:
            mkf.FrontierMicroBuilder.corrugated_sheet(self, *args, **kwargs)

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
        downgrade_buckets: bool | None = None,
    ) -> None:
        """Safe BMVert-keyed cross-kitbashing from mkl, mkf, mkh, mkv2, mkv, and mk."""
        tmp = CityDiversityBuilderW2(f"{self.name}_inc")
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
                allowed_idx = {CDI2_SLOT_IDX[m] for m in allowed_mats if m in CDI2_SLOT_IDX} if allowed_mats else None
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
                if allowed_mats is None or ("mk_ui_screen" in allowed_mats or "mk_signage_plate" in allowed_mats):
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
                if k in CDI2_SLOT_IDX and v in CDI2_SLOT_IDX:
                    idx_remap[CDI2_SLOT_IDX[k]] = CDI2_SLOT_IDX[v]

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

    # -----------------------------------------------------------------------
    # Shared & Wave-2-Specific Architectural CAD Primitives
    # -----------------------------------------------------------------------
    add_foundation_skirt = cdi.CityDiversityBuilder.add_foundation_skirt
    add_paneled_facade = cdi.CityDiversityBuilder.add_paneled_facade
    add_wall_with_openings = cdi.CityDiversityBuilder.add_wall_with_openings
    add_walkable_stair_flight = cdi.CityDiversityBuilder.add_walkable_stair_flight
    add_curved_stair_flight = cdi.CityDiversityBuilder.add_curved_stair_flight
    add_escalator_flight = cdi.CityDiversityBuilder.add_escalator_flight
    add_bar_stool = cdi.CityDiversityBuilder.add_bar_stool
    add_display_case = cdi.CityDiversityBuilder.add_display_case
    add_planter_hedge = cdi.CityDiversityBuilder.add_planter_hedge
    add_window_bay = cdi.CityDiversityBuilder.add_window_bay
    add_opaque_tension_balustrade = cdi.CityDiversityBuilder.add_opaque_tension_balustrade

    def sanitize_opaque_nanite_slots(
        self,
        *,
        remap: dict[str, str] | None = None,
        default_opaque: str = "cdi_slate_titanium",
    ) -> int:
        return cdi.CityDiversityBuilder.sanitize_opaque_nanite_slots(
            self, slot_list=CDI2_SLOTS, slot_idx_map=CDI2_SLOT_IDX,
            remap=remap, default_opaque=default_opaque,
        )

    def cone(
        self,
        center: tuple[float, float, float],
        r_bottom: float,
        r_top: float,
        height: float,
        mat: str = "mk_gunmetal",
        segs: int = 20,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Tapered frustum / conical cylinder wrapper around `MicroBuilder.cylinder(..., r_top=...)`."""
        self.cylinder(center, r_bottom, height, mat=mat, segs=segs, bucket=bucket, rot=rot, r_top=r_top)

    def add_backed_sign(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        *,
        atlas: str = "signage",
        region: str = "sector_07_transit",
        facing: str = "-Y",
        double_sided: bool = False,
        frame_mat: str = "cdi_gunmetal_diagrid",
        emi_mat: str | None = "cdi_emi_cyan",
        depth: float = 0.14,
        tilt_x: float = 0.0,
    ) -> None:
        """Guaranteed solid metallic housing + outward-facing crisp atlas quad (ZERO floating/flipped signs!)."""
        cx, cy, cz = center
        rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
        self.push_xform(Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Rotation(rot_z, 4, "Z"))
        self.chamfer_box((0.0, 0.0, 0.0), (width + 0.22, depth, height + 0.20), cut=0.04, mat=frame_mat, bucket="mech")
        if emi_mat:
            self.box((0.0, 0.0, -height * 0.5 - 0.11), (width + 0.06, depth + 0.03, 0.045), emi_mat, bucket="raw")
            self.box((0.0, 0.0, +height * 0.5 + 0.11), (width + 0.06, depth + 0.03, 0.035), emi_mat, bucket="raw")
        self.atlas_quad((0.0, -depth * 0.5 - 0.025, 0.0), width, height, atlas=atlas, region=region, facing="-Y", tilt_x=tilt_x)
        if double_sided:
            self.atlas_quad((0.0, +depth * 0.5 + 0.025, 0.0), width, height, atlas=atlas, region=region, facing="+Y", tilt_x=tilt_x)
        self.pop_xform()

    def add_fluted_column(
        self,
        base_xy: tuple[float, float],
        z0: float,
        height: float,
        radius: float = 0.85,
        *,
        n_flutes: int = 12,
        shaft_mat: str = "cdi2_travertine_fluted",
        trim_mat: str = "cdi_bronze_louver",
        base_mat: str = "cdi_ivory_trim",
    ) -> None:
        """Monumental neo-futuristic fluted column with stepped plinth, ribbed shaft & bronze collar capital."""
        x, y = base_xy
        # Stepped plinth base
        self.chamfer_box((x, y, z0 + 0.30), (radius * 2.55, radius * 2.55, 0.60), cut=0.08, mat=base_mat, bucket="struct")
        self.chamfer_box((x, y, z0 + 0.78), (radius * 2.20, radius * 2.20, 0.36), cut=0.06, mat=trim_mat, bucket="mech")
        # Tapered inner drum + rhythmic vertical flutes
        shaft_h = max(1.0, height - 1.90)
        shaft_zc = z0 + 0.96 + shaft_h * 0.5
        self.cylinder((x, y, shaft_zc), radius * 0.88, shaft_h, shaft_mat, segs=20, bucket="smooth")
        for fi in range(n_flutes):
            ang = 2.0 * math.pi * fi / n_flutes
            fx = x + math.cos(ang) * (radius * 0.86)
            fy = y + math.sin(ang) * (radius * 0.86)
            self.box(
                (fx, fy, shaft_zc),
                (radius * 0.22, radius * 0.26, shaft_h - 0.12),
                shaft_mat, bucket="struct", rot=(0.0, 0.0, ang),
            )
        # Bronze necking rings & sculptural stepped capital abacus
        cap_z = z0 + height - 0.94
        self.ring((x, y, cap_z - 0.06), radius * 1.06, radius * 0.86, 0.14, trim_mat, segs=20, bucket="mech")
        self.ring((x, y, cap_z + 0.16), radius * 1.14, radius * 0.88, 0.16, trim_mat, segs=20, bucket="mech")
        self.chamfer_box((x, y, cap_z + 0.56), (radius * 2.48, radius * 2.48, 0.62), cut=0.10, mat=base_mat, bucket="struct")

    def add_semicircular_arch(
        self,
        center: tuple[float, float, float],
        span_w: float,
        spring_z: float,
        depth: float,
        *,
        ring_thick: float = 0.65,
        n_segs: int = 14,
        facing: str = "-Y",
        arch_mat: str = "cdi2_travertine_fluted",
        trim_mat: str = "cdi_bronze_louver",
        emi_mat: str | None = "cdi2_emi_gold",
    ) -> None:
        """True 3D faceted architectural semicircular arch ring with beveled voussoirs & inner bronze trim."""
        cx, cy, cz = center
        rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
        self.push_xform(Matrix.Translation(Vector((cx, cy, cz + spring_z))) @ Matrix.Rotation(rot_z, 4, "Z"))
        r_in = span_w * 0.5
        r_mid = r_in + ring_thick * 0.5
        seg_len = math.pi * r_mid / n_segs + 0.14
        for i in range(n_segs):
            a = math.pi * (i + 0.5) / n_segs
            ax = math.cos(a) * r_mid
            az = math.sin(a) * r_mid
            self.chamfer_box(
                (ax, 0.0, az),
                (ring_thick, depth, seg_len),
                cut=0.05, mat=arch_mat, bucket="struct",
                rot=(0.0, -a, 0.0),
            )
            # Inner recessed bronze intrados rib
            bx = math.cos(a) * (r_in + 0.06)
            bz = math.sin(a) * (r_in + 0.06)
            self.box(
                (bx, -depth * 0.36, bz),
                (0.14, 0.16, seg_len * 0.92),
                trim_mat, bucket="mech", rot=(0.0, -a, 0.0),
            )
            if emi_mat and i % 2 == 0:
                ex = math.cos(a) * (r_in + 0.02)
                ez = math.sin(a) * (r_in + 0.02)
                self.box((ex, +depth * 0.18, ez), (0.05, 0.06, seg_len * 0.72), emi_mat, bucket="raw", rot=(0.0, -a, 0.0))
        self.pop_xform()

    def add_arched_factory_window(
        self,
        center: tuple[float, float, float],
        width: float,
        rect_h: float,
        *,
        depth: float = 0.44,
        facing: str = "-Y",
        n_cols: int = 3,
        n_rows: int = 4,
        frame_mat: str = "cdi_tenement_steel",
        brick_mat: str = "cdi2_foundry_brick",
        glass_mat: str = "cdi_glass_tenement",
    ) -> None:
        """Industrial heritage arched multi-pane factory window with brick arch voussoirs & iron grids."""
        cx, cy, cz = center
        rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
        self.push_xform(Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Rotation(rot_z, 4, "Z"))
        hw = width * 0.5
        r_arch = hw
        # Rectangular lower window body (proud of brick face with warm illuminated interior glass!)
        self.box((0.0, -0.08, rect_h * 0.5), (width - 0.08, 0.06, rect_h), glass_mat, bucket="raw")
        self.box((0.0, -0.10, rect_h - 0.22), (width - 0.36, 0.04, 0.08), "cdi_emi_amber", bucket="raw")
        self.box((0.0, -0.16, -0.10), (width + 0.38, depth + 0.24, 0.24), "cdi_brutalist_concrete", bucket="struct")
        for sx in (-1.0, 1.0):
            self.box((sx * (hw + 0.08), -0.10, rect_h * 0.5), (0.18, depth, rect_h + 0.12), frame_mat, bucket="mech")
        for ic in range(1, n_cols):
            mx = -hw + width * ic / n_cols
            self.box((mx, -0.14, rect_h * 0.5), (0.065, 0.12, rect_h), frame_mat, bucket="mech")
        for ir in range(1, n_rows + 1):
            mz = rect_h * ir / n_rows
            self.box((0.0, -0.14, mz), (width - 0.06, 0.12, 0.065), frame_mat, bucket="mech")
        # Semicircular upper glazed fanlight + radial iron muntins + brick arch crown!
        n_arc = 10
        for i in range(n_arc):
            a0 = math.pi * i / n_arc
            a1 = math.pi * (i + 1) / n_arc
            am = 0.5 * (a0 + a1)
            # Fanlight glass slice proudly recessed inside brick arch
            gx = math.cos(am) * (r_arch * 0.48)
            gz = rect_h + math.sin(am) * (r_arch * 0.48)
            self.box((gx, -0.08, gz), (r_arch * 0.96, 0.055, (math.pi * r_arch / n_arc) + 0.12), glass_mat, bucket="raw", rot=(0.0, -am, 0.0))
            # Outer brick arch voussoir
            vx = math.cos(am) * (r_arch + 0.20)
            vz = rect_h + math.sin(am) * (r_arch + 0.20)
            self.chamfer_box((vx, -0.14, vz), (0.44, depth + 0.10, (math.pi * (r_arch + 0.2) / n_arc) + 0.08),
                             cut=0.03, mat=brick_mat, bucket="struct", rot=(0.0, -am, 0.0))
            if i in (2, 5, 8):
                rx = math.cos(am) * (r_arch * 0.5)
                rz = rect_h + math.sin(am) * (r_arch * 0.5)
                self.box((rx, -0.14, rz), (r_arch, 0.10, 0.06), frame_mat, bucket="mech", rot=(0.0, -am, 0.0))
        self.pop_xform()

    def add_shipping_container(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        *,
        hull_mat: str = "cdi2_container_teal",
        frame_mat: str = "cdi_tenement_steel",
        rot_z_deg: float = 0.0,
        window_face: str = "-Y",
        n_windows: int = 2,
        add_ac: bool = True,
    ) -> None:
        """Corrugated working-class modular ISO shipping container housing unit with corner castings,
        vertical corrugation ribs, recessed glowing windows & weathered AC box."""
        L, W, H = size
        self.push_xform(Matrix.Translation(Vector(center)) @ Matrix.Rotation(math.radians(rot_z_deg), 4, "Z"))
        # Solid inner corrugated box body
        self.box((0.0, 0.0, 0.0), (L - 0.14, W - 0.14, H - 0.12), hull_mat, bucket="struct")
        # Heavy ISO corner posts, longitudinal top/bottom rails & corner twist-lock castings
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                self.box((sx * (L * 0.5 - 0.10), sy * (W * 0.5 - 0.10), 0.0), (0.20, 0.20, H), frame_mat, bucket="mech")
                for sz in (-1.0, 1.0):
                    self.chamfer_box((sx * (L * 0.5 - 0.12), sy * (W * 0.5 - 0.12), sz * (H * 0.5 - 0.12)),
                                     (0.28, 0.28, 0.26), cut=0.03, mat="cdi_gunmetal_diagrid", bucket="mech")
        for sz in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                self.box((0.0, sy * (W * 0.5 - 0.08), sz * (H * 0.5 - 0.09)), (L, 0.18, 0.18), frame_mat, bucket="mech")
            for sx in (-1.0, 1.0):
                self.box((sx * (L * 0.5 - 0.08), 0.0, sz * (H * 0.5 - 0.09)), (0.18, W, 0.18), frame_mat, bucket="mech")
        # 3D rhythmic vertical corrugation ribs along front & back walls
        n_ribs = max(6, int(L / 0.55))
        for ri in range(n_ribs):
            rx = -L * 0.44 + ri * (L * 0.88 / max(1, n_ribs - 1))
            for sy in (-1.0, 1.0):
                self.box((rx, sy * (W * 0.5 - 0.04), 0.0), (0.14, 0.10, H - 0.36), hull_mat, bucket="mech")
        # Recessed inhabited apartment windows + mini rain-visor + AC unit
        if n_windows > 0:
            wy = -W * 0.5 - 0.04 if window_face == "-Y" else (+W * 0.5 + 0.04)
            sgn = -1.0 if window_face == "-Y" else +1.0
            for wi in range(n_windows):
                wx = -L * 0.28 + wi * (L * 0.56 / max(1, n_windows - 1)) if n_windows > 1 else 0.0
                self.box((wx, wy, 0.12), (1.35, 0.16, 1.18), frame_mat, bucket="mech")
                self.box((wx, wy + sgn * 0.05, 0.12), (1.16, 0.05, 0.98), "cdi_glass_tenement", bucket="raw")
                # Warm inhabited interior glow bar inside window header
                self.box((wx, wy + sgn * 0.06, 0.52), (0.96, 0.04, 0.07), "cdi_emi_amber" if wi % 2 == 0 else "cdi_emi_warm", bucket="raw")
                self.box((wx, wy + sgn * 0.18, 0.74), (1.46, 0.34, 0.08), frame_mat, bucket="plate")
            if add_ac:
                ax = L * 0.36
                self.chamfer_box((ax, wy + sgn * 0.24, -0.45), (0.76, 0.48, 0.52), cut=0.04, mat="cdi_corrugated_steel", bucket="mech")
                self.box((ax, wy + sgn * 0.49, -0.45), (0.52, 0.04, 0.36), "cdi_dark_recess", bucket="raw")
        self.pop_xform()

    def add_battered_mega_buttress(
        self,
        base_xy: tuple[float, float],
        z0: float,
        z1: float,
        *,
        facing: str = "-Y",
        w_bot: float = 2.6,
        w_top: float = 1.9,
        depth_bot: float = 4.2,
        depth_top: float = 1.8,
        outer_mat: str = "cdi2_tribunal_travertine",
        core_mat: str = "cdi2_charcoal_titanium",
        trim_mat: str = "cdi_bronze_louver",
        reveal_emi_a: str = "cdi_emi_cyan",
        reveal_emi_b: str = "cdi2_emi_gold",
    ) -> None:
        """Monumental Andor/Coruscant inward-leaning chamfered travertine & charcoal-titanium
        mega-buttress with recessed vertical cyan/amber architectural light reveals & bronze tie-ribs."""
        bx, by = base_xy
        rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
        self.push_xform(Matrix.Translation(Vector((bx, by, 0.0))) @ Matrix.Rotation(rot_z, 4, "Z"))
        h = max(1.0, z1 - z0)

        def _oct_rect_pts(hw: float, d_front: float, y_back: float, c: float) -> list[tuple[float, float]]:
            # CCW polygon in XY with chamfered front nose at y = -d_front, back at y = y_back
            cc = min(c, hw * 0.45, (d_front + y_back) * 0.35)
            return [
                (-hw + cc, -d_front),
                (+hw - cc, -d_front),
                (+hw, -d_front + cc),
                (+hw, y_back),
                (-hw, y_back),
                (-hw, -d_front + cc),
            ]

        # 1. Battered armored charcoal-titanium plinth shoe anchoring the buttress at z0..z0+2.0
        shoe_h = min(2.2, h * 0.12)
        t_shoe = shoe_h / h
        d_shoe = depth_bot + (depth_top - depth_bot) * t_shoe
        w_shoe = w_bot + (w_top - w_bot) * t_shoe
        self.tapered_prism(
            _oct_rect_pts(w_bot * 0.54, depth_bot + 0.24, 0.35, 0.42),
            _oct_rect_pts(w_shoe * 0.52, d_shoe + 0.14, 0.35, 0.36),
            z0, z0 + shoe_h, mat=core_mat, bucket="monolith",
        )

        # 2. Recessed central charcoal-titanium structural spine core (runs full battered height!)
        self.tapered_prism(
            _oct_rect_pts(w_bot * 0.46, depth_bot - 0.18, 0.40, 0.28),
            _oct_rect_pts(w_top * 0.46, depth_top - 0.18, 0.40, 0.22),
            z0 + shoe_h * 0.8, z1, mat=core_mat, bucket="monolith",
        )

        # 3. Twin battered chamfered travertine monolithic cheek fins bracketing the dark central channel!
        for sx in (-1.0, 1.0):
            # Each cheek sits on x in [slot_in .. hw] (mirrored for -1)
            def _cheek_pts(hw: float, df: float, yb: float) -> list[tuple[float, float]]:
                xi = hw * 0.22
                xo = hw
                c = min(0.28, (xo - xi) * 0.38)
                pts = [
                    (xi, -df + 0.08),
                    (xo - c, -df),
                    (xo, -df + c),
                    (xo, yb),
                    (xi, yb),
                ]
                if sx < 0.0:
                    pts = [(-px, py) for px, py in reversed(pts)]
                return pts

            self.tapered_prism(
                _cheek_pts(w_bot * 0.50, depth_bot, 0.28),
                _cheek_pts(w_top * 0.50, depth_top, 0.28),
                z0 + shoe_h * 0.85, z1, mat=outer_mat, bucket="mega",
            )

        # 4. Crisp recessed vertical cyan & warm-gold architectural light reveals tucked inside the battered channel!
        z_rev0 = z0 + shoe_h + 0.40
        z_rev1 = z1 - 0.55
        t0 = (z_rev0 - z0) / h
        t1 = (z_rev1 - z0) / h
        y_r0 = -(depth_bot + (depth_top - depth_bot) * t0) + 0.16
        y_r1 = -(depth_bot + (depth_top - depth_bot) * t1) + 0.16
        x_r0 = (w_bot + (w_top - w_bot) * t0) * 0.10
        x_r1 = (w_bot + (w_top - w_bot) * t1) * 0.10
        # Dual crisp light reveal ribbons running cleanly up the battered dark titanium keel!
        self.beam((-x_r0, y_r0, z_rev0), (-x_r1, y_r1, z_rev1), 0.065, 0.065, reveal_emi_a, bucket="raw")
        self.beam((+x_r0, y_r0, z_rev0), (+x_r1, y_r1, z_rev1), 0.065, 0.065, reveal_emi_b, bucket="raw")

        # 5. Rhythmic brushed-bronze structural collar tie-ribs & outer bevel accents along the battered spine!
        n_ties = max(3, int(h / 5.4))
        for ti in range(1, n_ties):
            tf = ti / n_ties
            tz = z0 + h * tf
            td = depth_bot + (depth_top - depth_bot) * tf
            tw = w_bot + (w_top - w_bot) * tf
            self.chamfer_box(
                (0.0, -td * 0.50, tz),
                (tw + 0.16, td + 0.18, 0.28),
                cut=0.14, mat=trim_mat, bucket="struct",
            )
            # Small bronze keel node bar inside the front slot
            self.box((0.0, -td + 0.06, tz), (tw * 0.28, 0.22, 0.36), core_mat, bucket="mech")

        self.pop_xform()

    def add_beveled_foundry_window(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        *,
        depth: float = 0.62,
        facing: str = "-Y",
        n_cols: int = 3,
        frame_mat: str = "cdi_gunmetal_diagrid",
        hood_mat: str = "cdi2_foundry_hull_steel",
        glass_mat: str | None = "cdi_glass_tenement",
        glow_mat: str = "cdi2_foundry_forge_glow",
    ) -> None:
        """Grounded hard-sci-fi recessed beveled octagonal armored industrial clerestory bay
        with cantilevered blast-hood eyebrow visor, heavy steel blast-bars & warm molten-orange forge glow."""
        cx, cy, cz = center
        rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
        self.push_xform(Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Rotation(rot_z, 4, "Z"))
        hw, hh = width * 0.5, height * 0.5
        cut = min(0.78, width * 0.20, height * 0.16)

        # 1. Heavy chamfered octagonal armored surround frame (protruding proud of bulkhead face!)
        # Build 4 thick beveled perimeter legs so the recessed glazed opening stays genuinely deep!
        fr = 0.30
        self.box((0.0, -depth * 0.5, -hh - fr * 0.35), (width - cut * 1.4, depth, fr), frame_mat, bucket="struct")
        self.box((0.0, -depth * 0.5, +hh + fr * 0.35), (width - cut * 1.4, depth, fr), frame_mat, bucket="struct")
        for sx in (-1.0, 1.0):
            self.box((sx * (hw + fr * 0.35), -depth * 0.5, 0.0), (fr, depth, height - cut * 1.4), frame_mat, bucket="struct")
            # 45-degree armored corner chamfer gussets (top & bottom!)
            for sz in (-1.0, 1.0):
                p0 = (sx * (hw - cut + 0.06), -depth * 0.5, sz * (hh + fr * 0.20))
                p1 = (sx * (hw + fr * 0.20), -depth * 0.5, sz * (hh - cut + 0.06))
                self.beam(p0, p1, fr * 1.05, depth, frame_mat, bucket="struct")

        # 2. Sloped cantilevered armored top blast-hood brow visor overhanging outward toward -Y!
        hood_pts = [
            (0.05, hh + 0.44),
            (-depth - 0.58, hh + 0.16),
            (-depth - 0.58, hh - 0.14),
            (-depth - 0.10, hh + 0.02),
            (0.05, hh + 0.12),
        ]
        self.extrude_poly(hood_pts, width + 0.72, axis="X", center=(0.0, 0.0, 0.0), mat=hood_mat, bucket="struct")
        # Heavy steel knee-gusset brackets under the blast-hood brow
        for sx in (-hw + 0.25, +hw - 0.25):
            self.beam((sx, -0.05, hh - 0.65), (sx, -depth - 0.42, hh + 0.02), 0.14, 0.16, frame_mat, bucket="mech")

        # 3. Warm molten-orange interior forge/taproom backlit plenum + silhouetted internal copper vats behind clear glass!
        self.chamfer_box((0.0, -0.06, 0.0), (width - 0.14, 0.08, height - 0.14), cut=cut * 0.85, mat=glow_mat, bucket="raw", axis="Y")
        # Silhouetted internal industrial distillation/reactor pipes glowing against the warm forge core!
        for vx in (-hw * 0.50, +hw * 0.46):
            self.cylinder((vx, -0.20, 0.0), 0.24, height - 0.72, "cdi2_copper_vat", segs=12, bucket="smooth")
        self.box((0.0, -0.24, -hh * 0.20), (width - 0.35, 0.08, 0.26), "cdi_gunmetal_diagrid", bucket="raw")
        # Optional armored industrial glazing sheet (omitted when glass_mat is None for 0% glass Nanite safety!)
        if glass_mat:
            self.chamfer_box((0.0, -0.36, 0.0), (width - 0.08, 0.04, height - 0.08), cut=cut * 0.88, mat=glass_mat, bucket="raw", axis="Y")
        self.box((0.0, -0.42, +hh - 0.28), (width - cut * 1.9, 0.05, 0.10), "cdi_emi_amber", bucket="raw")

        # 4. Heavy armored horizontal blast-mullion bars & vertical stiffener ribs
        for rz in (-hh * 0.42, 0.0, +hh * 0.42):
            self.box((0.0, -0.46, rz), (width - 0.12, 0.16, 0.13), frame_mat, bucket="mech")
        for ic in range(1, n_cols):
            mx = -hw + width * ic / n_cols
            self.box((mx, -0.44, 0.0), (0.12, 0.14, height - 0.16), frame_mat, bucket="mech")

        # 5. Lower recessed armored cooling louver plinth sill below the window bay!
        self.chamfer_box((0.0, -depth * 0.52, -hh - 0.62), (width + 0.42, depth + 0.18, 0.72), cut=0.08, mat=hood_mat, bucket="struct")
        self.louver_slats((0.0, -depth - 0.04, -hh - 0.62), width=width - 0.48, height=0.46, depth=0.12, count=5, angle_deg=30.0, mat=frame_mat)
        self.pop_xform()

    def add_armored_exhaust_stack(
        self,
        base_xyz: tuple[float, float, float],
        top_xyz: tuple[float, float, float],
        *,
        r_bot: float = 1.85,
        r_top: float = 1.28,
        shell_mat: str = "cdi2_foundry_hull_steel",
        trim_mat: str = "cdi_gunmetal_diagrid",
        fin_mat: str = "cdi_slate_titanium",
        glow_mat: str = "cdi2_foundry_forge_glow",
    ) -> None:
        """Angled/raked chamfered hexagonal armored heat-exchanger exhaust stack with stacked
        thermal-rejection cooling louver fins & mitered armored deflector cowl."""
        x0, y0, z0 = base_xyz
        x1, y1, z1 = top_xyz
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0

        def _hex_pts(cx: float, cy: float, r: float) -> list[tuple[float, float]]:
            # Chamfered octagonal/hex armored stack profile (CCW)
            return [
                (cx + math.cos(math.radians(a)) * r, cy + math.sin(math.radians(a)) * r)
                for a in (22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5)
            ]

        # 1. Heavy armored battered base plinth + 4 sloped triangular steel gusset buttress fins!
        z_plinth = z0 + 2.4
        tp = 2.4 / max(1.0, dz)
        xp, yp = x0 + dx * tp, y0 + dy * tp
        self.tapered_prism(_hex_pts(x0, y0, r_bot * 1.38), _hex_pts(xp, yp, r_bot * 1.04), z0, z_plinth, mat="cdi2_foundry_concrete", bucket="monolith")
        for ang_deg in (0, 90, 180, 270):
            a = math.radians(ang_deg)
            p_out = (x0 + math.cos(a) * (r_bot * 1.55), y0 + math.sin(a) * (r_bot * 1.55), z0 + 0.15)
            p_in = (xp + math.cos(a) * (r_bot * 0.92), yp + math.sin(a) * (r_bot * 0.92), z_plinth + 1.2)
            self.beam(p_out, p_in, 0.28, 0.56, trim_mat, bucket="struct")

        # 2. Primary raked tapered chamfered octagonal armored exhaust duct core (z_plinth -> z1 - 1.4)!
        z_cowl = z1 - 1.6
        tc = (z_cowl - z0) / max(1.0, dz)
        xc, yc = x0 + dx * tc, y0 + dy * tc
        r_cowl = r_bot + (r_top - r_bot) * tc
        self.tapered_prism(_hex_pts(xp, yp, r_bot * 0.98), _hex_pts(xc, yc, r_cowl), z_plinth - 0.1, z_cowl, mat=shell_mat, bucket="monolith")

        # 3. Stacked horizontal heat-rejection radiator louver fin collars & vertical cooling blades along the raked shaft!
        n_fins = 10
        for fi in range(n_fins):
            tf = 0.24 + 0.60 * (fi / max(1, n_fins - 1))
            fx, fy, fz = x0 + dx * tf, y0 + dy * tf, z0 + dz * tf
            fr = r_bot + (r_top - r_bot) * tf
            self.extrude_poly(
                _hex_pts(0.0, 0.0, fr + 0.34),
                0.14, axis="Z", center=(fx, fy, fz),
                mat=fin_mat if fi % 2 == 0 else trim_mat, bucket="mech",
            )
        # 4 vertical heavy armored radiator spine ribs + copper thermal manifold tubes hugging the angled stack!
        for ang_deg in (45, 135, 225, 315):
            a = math.radians(ang_deg)
            p_lo = (xp + math.cos(a) * (r_bot * 1.05), yp + math.sin(a) * (r_bot * 1.05), z_plinth + 0.2)
            p_hi = (xc + math.cos(a) * (r_cowl * 1.06), yc + math.sin(a) * (r_cowl * 1.06), z_cowl - 0.1)
            self.beam(p_lo, p_hi, 0.22, 0.42, trim_mat, bucket="struct")
            if ang_deg in (225, 315):
                p_cu0 = (xp + math.cos(a) * (r_bot * 1.24), yp + math.sin(a) * (r_bot * 1.24), z_plinth + 0.4)
                p_cu1 = (xc + math.cos(a) * (r_cowl * 1.24), yc + math.sin(a) * (r_cowl * 1.24), z_cowl - 0.3)
                self.tube(p_cu0, p_cu1, 0.11, "cdi2_copper_vat", segs=12, bucket="smooth")

        # 4. Angled Armored Exhaust Deflector Hood Cowl at apex w/ glowing molten-amber thermal louver core!
        self.tapered_prism(_hex_pts(xc, yc, r_cowl * 0.84), _hex_pts(x1, y1, r_top * 0.84), z_cowl - 0.1, z1 - 0.35, mat=glow_mat, bucket="raw")
        # 3 heavy stepped louvered armor exhaust hood rings shielding the glowing thermal core!
        for ri, f_ring in enumerate((0.18, 0.55, 0.90)):
            rx = xc + (x1 - xc) * f_ring
            ry = yc + (y1 - yc) * f_ring
            rz = z_cowl + (z1 - z_cowl) * f_ring
            rr = r_cowl + (r_top - r_cowl) * f_ring + 0.26 - ri * 0.04
            self.extrude_poly(_hex_pts(0.0, 0.0, rr), 0.28, axis="Z", center=(rx, ry, rz), mat=trim_mat, bucket="struct")
        # Sloped cantilevered mitered deflector cap plate on top of stack
        self.chamfer_box((x1 + 0.12, y1, z1 + 0.16), (r_top * 2.55, r_top * 2.45, 0.30), cut=0.45,
                         mat=trim_mat, bucket="struct", rot=(0.0, math.radians(-12.0), 0.0))

    def add_scifi_hab_pod(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        *,
        shell_mat: str = "cdi2_hab_shell_teal",
        trim_mat: str = "cdi_gunmetal_diagrid",
        emi_mat: str = "cdi_emi_cyan",
        cabin_emi: str = "cdi_emi_amber",
        endcap_side: float = +1.0,
        sign_region: str = "airlock_pressurized",
        glass_mat: str | None = "cdi_glass_sapphire",
    ) -> None:
        """Prefabricated chamfered octagonal/hex-beveled sci-fi alloy orbital hab-pod capsule
        (ZERO shipping-container corrugations!) with smooth composite hull, circumferential
        pressure-collar ribs, deep chamfered panoramic viewport, armored thermal-louver end-cap,
        magnetic docking latches & glowing cyan/amber hab-number status strips."""
        L, D, H = size
        self.push_xform(Matrix.Translation(Vector(center)))
        hl, hd, hh = L * 0.5, D * 0.5, H * 0.5
        cut = min(0.84, H * 0.255, L * 0.12)

        # 1. Smooth brushed aerospace composite chamfered octagonal main capsule hull (extruded along Y!)
        self.chamfer_box((0.0, 0.0, 0.0), (L - 0.16, D - 0.24, H - 0.14), cut=cut, mat=shell_mat, bucket="monolith", axis="Y")
        # Recessed composite nose & tail pressure-bezel collars giving crisp stepped orbital-capsule silhouette!
        for sy in (-1.0, 1.0):
            self.chamfer_box((0.0, sy * (hd - 0.14), 0.0), (L - 0.52, 0.24, H - 0.42), cut=cut * 0.85, mat=trim_mat, bucket="struct", axis="Y")
        # 3 circumferential octagonal structural docking/pressure-bulkhead rib collars wrapping the capsule!
        for ry in (-hd * 0.66, 0.0, +hd * 0.66):
            self.chamfer_box((0.0, ry, 0.0), (L + 0.08, 0.34, H + 0.06), cut=cut + 0.04, mat=trim_mat, bucket="struct", axis="Y")
        # Smooth top & bottom chamfered titanium skid-chines + armored side wing-trim rails
        for sz in (-1.0, 1.0):
            self.box((0.0, 0.0, sz * (hh - 0.04)), (L - cut * 2.0, D - 0.40, 0.10), "cdi_slate_titanium", bucket="plate")
        for sx in (-1.0, 1.0):
            self.box((sx * (hl - 0.04), 0.0, 0.0), (0.12, D - 0.50, H - cut * 2.15), "cdi_slate_titanium", bucket="plate")

        # 2. Deep Chamfered Panoramic Viewport Frame on front (-Y) face (offset subtly opposite end-cap!)
        vp_w = min(L * 0.56, 5.8)
        vp_h = H * 0.54
        vp_x = -endcap_side * (L * 0.12)
        vp_cut = min(0.42, vp_h * 0.26)
        # Protruding chamfered octagonal armored viewport bezel housing
        self.chamfer_box((vp_x, -hd - 0.14, 0.06), (vp_w + 0.42, 0.38, vp_h + 0.36), cut=vp_cut + 0.06, mat=trim_mat, bucket="struct", axis="Y")
        # Deep recessed viewport backing (100% opaque dark recess + louver strip when glass_mat is None!)
        vp_back_mat = glass_mat if glass_mat else "cdi_dark_recess"
        self.chamfer_box((vp_x, -hd - 0.28, 0.06), (vp_w - 0.06, 0.08, vp_h - 0.06), cut=vp_cut * 0.85, mat=vp_back_mat, bucket="plate" if not glass_mat else "raw", axis="Y")
        self.box((vp_x, -hd - 0.33, 0.06 + vp_h * 0.34), (vp_w - vp_cut * 2.0, 0.04, 0.10), cabin_emi, bucket="raw")
        self.box((vp_x, -hd - 0.33, 0.06 - vp_h * 0.34), (vp_w - vp_cut * 2.2, 0.04, 0.05), emi_mat, bucket="raw")
        # Sleek angled aerospace viewport mullion dividers + cantilevered composite aero-brow sunshield!
        for mx in (-vp_w * 0.18, +vp_w * 0.18):
            self.box((vp_x + mx, -hd - 0.32, 0.06), (0.09, 0.12, vp_h - 0.04), "cdi_slate_titanium", bucket="mech")
        brow_pts = [
            (0.06, 0.06 + vp_h * 0.5 + 0.24),
            (-0.56, 0.06 + vp_h * 0.5 + 0.10),
            (-0.56, 0.06 + vp_h * 0.5 - 0.02),
            (0.06, 0.06 + vp_h * 0.5 + 0.08),
        ]
        self.extrude_poly(brow_pts, vp_w + 0.20, axis="X", center=(vp_x, -hd - 0.14, 0.0), mat=shell_mat, bucket="plate")

        # 3. Armored Thermal-Louver End-Cap & Environmental Life-Support Pack on opposite front shoulder!
        ec_x = endcap_side * (hl - 1.38)
        ec_w = min(2.10, L * 0.23)
        self.chamfer_box((ec_x, -hd - 0.16, -0.02), (ec_w, 0.44, H - cut * 1.45), cut=0.26, mat=trim_mat, bucket="struct", axis="Y")
        self.louver_slats((ec_x, -hd - 0.36, +0.26), width=ec_w - 0.42, height=0.88, depth=0.10, count=6, angle_deg=32.0, mat="cdi_slate_titanium")
        # Twin micro pressurized life-support / O2 recycler cylinders tucked into lower end-cap bay
        for cx_o in (-0.28, +0.28):
            self.cylinder((ec_x + cx_o, -hd - 0.34, -0.58), 0.15, 0.68, "cdi2_cryo_tank_white", segs=12, bucket="smooth")
            self.ring((ec_x + cx_o, -hd - 0.34, -0.58), 0.17, 0.14, 0.07, "cdi2_copper_vat", segs=12, bucket="fine")

        # 4. Glowing Cyan / Amber Hab-Number Status Strips inlaid along upper bevel & side chamfer!
        self.box((vp_x, -hd - 0.16, +hh - 0.24), (vp_w * 0.72, 0.08, 0.09), emi_mat, bucket="raw")
        self.box((ec_x, -hd - 0.39, +hh - 0.56), (ec_w * 0.68, 0.05, 0.09), cabin_emi, bucket="raw")
        # Side-flank armored thermal louver bay on exposed ±X capsule cheeks (reads crisply from oblique angles!)
        for sx in (-1.0, 1.0):
            self.chamfer_box((sx * (hl + 0.04), -hd * 0.28, 0.0), (0.24, 2.40, H - cut * 2.2), cut=0.14, mat=trim_mat, bucket="mech", axis="X")
            self.box((sx * (hl + 0.16), -hd * 0.28, +0.44), (0.04, 1.85, 0.08), emi_mat, bucket="raw")

        # 5. Heavy Forged Magnetic Docking Latches locking the chamfered pod cleanly to the exo-truss!
        for sx in (-1.0, 1.0):
            lx = sx * (hl - cut - 0.32)
            for sz in (-1.0, 1.0):
                lz = sz * (hh + 0.06)
                for sy in (-hd * 0.64, +hd * 0.64):
                    self.chamfer_box((lx, sy, lz), (0.68, 0.62, 0.34), cut=0.06, mat=trim_mat, bucket="mech")
                    self.box((lx, sy - 0.32 if sy < 0 else sy + 0.32, lz), (0.44, 0.06, 0.12), "mk_hazard_yellow", bucket="fine")
                    if sy < 0:
                        self.box((lx, sy - 0.34, lz - sz * 0.10), (0.36, 0.04, 0.055), "cdi_emi_cyan", bucket="raw")

        self.pop_xform()

    def add_bazaar_stall(
        self,
        center: tuple[float, float, float],
        *,
        rot_z_deg: float = 0.0,
        canopy_mat: str = "cdi2_bazaar_terracotta",
        emi_mat: str = "cdi_emi_amber",
        goods_kind: str = "spices",
        sign_region: str = "hydro_dome_a",
    ) -> None:
        """Bustling covered-bazaar merchant stall (4.2 × 2.4 × 3.2 m) with counter, woven fabric awning,
        stacked glowing produce/spice bowls, bottles, crates & hanging lantern."""
        self.push_xform(Matrix.Translation(Vector(center)) @ Matrix.Rotation(math.radians(rot_z_deg), 4, "Z"))
        # Timber & dark-steel market booth counter
        self.chamfer_box((0.0, -0.42, 0.50), (3.90, 0.92, 1.00), cut=0.04, mat="cdi_cedar_soffit", bucket="struct")
        self.chamfer_box((0.0, -0.42, 1.02), (4.06, 1.06, 0.09), cut=0.02, mat="cdi2_travertine_fluted", bucket="plate")
        self.box((0.0, -0.90, 0.88), (3.60, 0.04, 0.05), emi_mat, bucket="raw")
        # Rear shelving unit with glowing jars/wares
        self.box((0.0, +0.92, 1.35), (3.85, 0.42, 2.70), "cdi_cedar_soffit", bucket="struct")
        for sz in (0.95, 1.55, 2.15):
            self.box((0.0, +0.76, sz), (3.68, 0.44, 0.06), "cdi_tenement_steel", bucket="plate")
            for gx in (-1.4, -0.8, -0.2, +0.4, +1.0, +1.45):
                col = "cdi2_copper_vat" if int(abs(gx * 10 + sz * 5)) % 2 == 0 else "cdi2_bazaar_saffron"
                self.cylinder((gx, +0.76, sz + 0.18), 0.11, 0.28, col, segs=10, bucket="smooth")
        # 4 corner steel canopy posts + tilted vibrant woven bazaar fabric canopy
        for sx in (-1.92, +1.92):
            for sy in (-0.86, +0.96):
                self.box((sx, sy, 1.52), (0.10, 0.10, 3.04), "cdi_tenement_steel", bucket="mech")
        # Pitched overhanging canopy awning facing -Y
        self.chamfer_box((0.0, -0.15, 2.94), (4.24, 2.65, 0.14), cut=0.04, mat=canopy_mat, bucket="subd1",
                         rot=(math.radians(14.0), 0.0, 0.0))
        # Scalloped front valance trim + warm hanging bazaar lanterns
        self.box((0.0, -1.42, 2.58), (4.20, 0.06, 0.26), canopy_mat, bucket="plate")
        for lx in (-1.2, 0.0, +1.2):
            self.tube((lx, -1.08, 2.76), (lx, -1.08, 2.34), 0.014, "cdi_tenement_steel", segs=6, bucket="smooth")
            self.sphere((lx, -1.08, 2.24), 0.12, emi_mat, u_segs=10, v_segs=8, bucket="smooth")
        # Countertop produce / spice cones / folded textile bolts / gleaming brass urns!
        basket_cols = {
            "spices": ["cdi2_bazaar_saffron", "cdi2_bazaar_terracotta", "cdi2_velvet_burgundy", "cdi2_copper_vat"],
            "produce": ["cdi_planter_foliage", "cdi2_bazaar_saffron", "cdi2_bazaar_terracotta", "cdi2_bazaar_sage"],
            "textiles": ["cdi2_bazaar_indigo", "cdi2_velvet_burgundy", "cdi2_bazaar_saffron", "cdi2_velvet_emerald"],
        }.get(goods_kind, ["cdi2_bazaar_saffron", "cdi2_bazaar_terracotta", "cdi_planter_foliage", "cdi2_bazaar_indigo"])
        for bi, bx in enumerate((-1.32, -0.44, +0.44, +1.32)):
            cmat = basket_cols[bi % len(basket_cols)]
            self.chamfer_box((bx, -0.44, 1.15), (0.74, 0.64, 0.18), cut=0.03, mat="cdi_cedar_soffit", bucket="mech",
                             rot=(math.radians(8.0), 0.0, 0.0))
            if goods_kind == "textiles":
                # Stacked folded woven fabric bolts
                for ti in range(3):
                    self.chamfer_box((bx, -0.44, 1.26 + ti * 0.10), (0.58 - ti * 0.04, 0.46, 0.085), cut=0.02, mat=cmat, bucket="plate")
            elif goods_kind == "spices" and bi % 2 == 1:
                # Tall burnished copper spice amphora + brass bowl
                self.cone((bx - 0.12, -0.44, 1.38), 0.15, 0.08, 0.34, "cdi2_copper_vat", segs=12, bucket="smooth")
                self.cone((bx + 0.14, -0.44, 1.32), 0.18, 0.04, 0.22, cmat, segs=12, bucket="smooth")
            else:
                # Clustered conical spice mounds / stacked produce crates
                self.cone((bx, -0.44, 1.33), 0.24, 0.05, 0.24, cmat, segs=12, bucket="smooth")
                self.sphere((bx - 0.14, -0.52, 1.26), 0.10, basket_cols[(bi + 1) % len(basket_cols)], u_segs=8, v_segs=6, bucket="smooth")
                self.sphere((bx + 0.14, -0.38, 1.26), 0.10, basket_cols[(bi + 2) % len(basket_cols)], u_segs=8, v_segs=6, bucket="smooth")
        # Backed crisp signage header
        self.add_backed_sign((0.0, -1.24, 3.16), 2.10, 0.44, atlas="signage", region=sign_region,
                             facing="-Y", frame_mat="cdi_tenement_steel", emi_mat=emi_mat, depth=0.10)
        self.pop_xform()

    def add_lounge_seating_row(
        self,
        center: tuple[float, float, float],
        n_seats: int = 4,
        *,
        rot_z_deg: float = 0.0,
        seat_mat: str = "mk_upholstery",
        frame_mat: str = "cdi_pearl_titanium",
    ) -> None:
        """Sleek starport / transit beam-seating bench row with contoured cushions, armrests & side table."""
        self.push_xform(Matrix.Translation(Vector(center)) @ Matrix.Rotation(math.radians(rot_z_deg), 4, "Z"))
        pitch = 0.72
        total_w = n_seats * pitch + 0.55
        # Structural horizontal steel beam & sculpted Y-legs
        self.box((0.0, 0.0, 0.34), (total_w, 0.14, 0.10), frame_mat, bucket="mech")
        for lx in (-total_w * 0.42, +total_w * 0.42):
            self.beam((lx, -0.26, 0.02), (lx, 0.0, 0.34), 0.07, 0.08, frame_mat, bucket="mech")
            self.beam((lx, +0.28, 0.02), (lx, 0.0, 0.34), 0.07, 0.08, frame_mat, bucket="mech")
            self.box((lx, 0.0, 0.02), (0.12, 0.62, 0.04), "cdi_gunmetal_diagrid", bucket="fine")
        start_x = -total_w * 0.5 + 0.40
        for i in range(n_seats):
            sx = start_x + i * pitch
            # Contoured seat cushion + angled backrest
            self.chamfer_box((sx, -0.02, 0.45), (0.58, 0.54, 0.10), cut=0.03, mat=seat_mat, bucket="smooth")
            self.chamfer_box((sx, +0.24, 0.76), (0.58, 0.10, 0.52), cut=0.03, mat=seat_mat, bucket="smooth",
                             rot=(math.radians(-12.0), 0.0, 0.0))
            # Brushed armrest between seats
            self.chamfer_box((sx - pitch * 0.5, +0.02, 0.62), (0.06, 0.46, 0.05), cut=0.015, mat=frame_mat, bucket="fine")
        # End charging table with glowing cyan power pad
        tx = start_x + n_seats * pitch - 0.08
        self.chamfer_box((tx, 0.0, 0.44), (0.48, 0.54, 0.06), cut=0.02, mat="cdi_terrazzo_dark", bucket="plate")
        self.box((tx, 0.0, 0.475), (0.16, 0.16, 0.015), "cdi_emi_cyan", bucket="raw")
        self.pop_xform()

    def add_ticket_turnstile_row(
        self,
        center: tuple[float, float, float],
        n_lanes: int = 4,
        *,
        lane_w: float = 1.65,
        rot_z_deg: float = 0.0,
        opaque_wings: bool = False,
    ) -> None:
        """Futuristic automated transit ticket turnstile pods with wide unobstructed lanes."""
        self.push_xform(Matrix.Translation(Vector(center)) @ Matrix.Rotation(math.radians(rot_z_deg), 4, "Z"))
        n_pods = n_lanes + 1
        span = n_lanes * lane_w
        wing_mat = "cdi_pearl_titanium" if opaque_wings else "cdi_glass_clear"
        for pi in range(n_pods):
            px = -span * 0.5 + pi * lane_w
            self.chamfer_box((px, 0.0, 0.52), (0.30, 1.56, 1.04), cut=0.05, mat="cdi_pearl_titanium", bucket="plate")
            self.box((px, 0.0, 1.05), (0.24, 1.38, 0.04), "cdi_terrazzo_dark", bucket="fine")
            self.box((px, -0.79, 0.72), (0.18, 0.04, 0.24), "cdi_emi_emerald", bucket="raw")
            self.box((px, +0.79, 0.72), (0.18, 0.04, 0.24), "cdi_emi_cyan", bucket="raw")
            self.box((px, 0.0, 0.14), (0.32, 1.50, 0.04), "cdi_emi_cyan", bucket="raw")
            # Retracted barrier wing tips (leaving wide center lane 100% open & walkable!)
            if pi < n_lanes:
                self.box((px + 0.26, 0.0, 0.66), (0.22, 0.03, 0.62), wing_mat, bucket="plate" if opaque_wings else "raw")
                if opaque_wings:
                    self.box((px + 0.37, 0.0, 0.66), (0.025, 0.035, 0.54), "cdi_emi_cyan", bucket="raw")
            if pi > 0:
                self.box((px - 0.26, 0.0, 0.66), (0.22, 0.03, 0.62), wing_mat, bucket="plate" if opaque_wings else "raw")
                if opaque_wings:
                    self.box((px - 0.37, 0.0, 0.66), (0.025, 0.035, 0.54), "cdi_emi_cyan", bucket="raw")
        self.pop_xform()

    def _build_bucket_obj(self, bucket: str, bm: bmesh.types.BMesh, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for slot_name in CDI2_SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg, subd_lvl = CDI2_BUCKETS[bucket]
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
                f.material_index = CDI2_SLOT_IDX[mat]
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_atlas")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in CDI2_SLOTS:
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
            raise RuntimeError(f"CityDiversityBuilderW2 '{self.name}' produced zero geometry")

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
        slot_keys = [CDI2_SLOTS[i] for i in used_indices]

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
# GROUP A — 6 BRAND-NEW CONTRASTING URBAN BUILDING SILHOUETTES (ZERO OVERLAP!)
# ===========================================================================

# ---------------------------------------------------------------------------
# 1. `cdi2_civic_courthouse_hall_36m` (36×30×36m, Monumental Andor/Coruscant Concord Tribunal Hall)
# ---------------------------------------------------------------------------
def build_cdi2_civic_courthouse_hall_36m(b: CityDiversityBuilderW2) -> None:
    """Monumental Andor/Coruscant Concord Tribunal Hall (36×30×36 m): bold inward-battered
    chamfered travertine & charcoal-titanium mega-buttresses, soaring recessed trapezoidal
    bronze-and-glass illuminated entry portal (`6.4 × 5.8 m`), deep recessed cyan & warm-amber
    architectural light reveals along structural ribs, cantilevered geometric stepped prow crown
    with subtle sensor/holo-emblem plinth (ZERO classical columns or cupola dome!), and an open
    walkable honed marble rotunda foyer (`Z = 0..7.6 m`)."""
    b.add_foundation_skirt(36.0, 30.0, mat="cdi2_charcoal_titanium", batter=0.55)

    # Full-footprint honed veined-marble civic deck (flush walkable entry at Z=0 along central axis!)
    b.box((0.0, 0.0, -0.18), (36.0, 30.0, 0.36), "cdi2_marble_veined", bucket="monolith")

    # Flanking battered monolithic travertine & charcoal-titanium side plinth terraces (X = ±11.6 m)
    for sx in (-1.0, 1.0):
        for si in range(4):
            sh = (si + 1) * 0.38
            b.chamfer_box(
                (sx * 11.6, -14.7 + si * 0.56, sh * 0.5),
                (12.6, 0.60, sh), cut=0.04, mat="cdi2_tribunal_travertine", bucket="struct",
            )
        b.chamfer_box((sx * 11.6, +0.9, 0.76), (12.6, 27.6, 1.52), cut=0.14, mat="cdi2_tribunal_travertine", bucket="monolith")
        b.box((sx * 11.6, -12.92, 1.50), (12.2, 0.20, 0.10), "cdi2_charcoal_titanium", bucket="mech")
        b.box((sx * 11.6, -13.02, 1.42), (11.6, 0.06, 0.055), "cdi_emi_cyan", bucket="raw")
        # Low geometric monolith planters flanking the ceremonial approach
        b.add_planter_hedge(
            (sx * 5.9, -13.9, 0.0), 1.9, 2.2,
            box_mat="cdi2_charcoal_titanium", trim_mat="cdi_bronze_louver", emi_mat="cdi2_emi_gold",
        )

    # Central flush inlaid ceremonial processional axis & open rotunda floor (Z = 0.0 m)
    b.box((0.0, -4.0, 0.014), (10.6, 21.8, 0.028), "cdi2_marble_veined", bucket="raw")
    for sx in (-1.0, 1.0):
        b.box((sx * 3.85, -12.6, 0.022), (0.12, 4.4, 0.02), "cdi_emi_cyan", bucket="raw")
        b.box((sx * 4.20, -12.6, 0.022), (0.24, 4.4, 0.02), "cdi_bronze_louver", bucket="fine")
    b.ring((0.0, -3.2, 0.024), 4.8, 4.35, 0.02, "cdi_bronze_louver", segs=24, bucket="fine")
    b.ring((0.0, -3.2, 0.024), 2.6, 2.35, 0.02, "cdi2_charcoal_titanium", segs=16, bucket="fine")
    b.ring((0.0, -3.2, 0.026), 2.25, 2.15, 0.02, "cdi_emi_cyan", segs=16, bucket="raw")

    # Main Monumental Recessed Tribunal Hall Core (`Z = 0 .. 26.2 m`)
    # Rear solid tribunal chamber block (Y in [+3.4 .. +14.4], full width 34.0 m)
    b.box((0.0, +8.9, 13.1), (34.0, 11.0, 26.2), "cdi2_tribunal_travertine", bucket="mega")
    # Flanking East & West monumental wing masses (leaving wide central 13.8 m × 14.0 m open marble rotunda!)
    for sx in (-1.0, 1.0):
        b.box((sx * 12.1, -2.0, 13.85), (10.2, 17.6, 24.7), "cdi2_tribunal_travertine", bucket="mega")
        # Tall recessed dark charcoal vertical tribunal louver slots between battered buttresses (ZERO glass!)
        for wx in (sx * 8.0, sx * 13.5):
            b.box((wx, -10.86, 14.0), (2.75, 0.28, 21.8), "cdi2_charcoal_titanium", bucket="struct")
            b.box((wx, -10.94, 14.0), (2.25, 0.08, 21.0), "cdi_dark_recess", bucket="plate")
            # Horizontal brushed-bronze sun-breaker blades & recessed subtle cyan architectural reveal bars!
            for bz in (6.4, 10.2, 14.0, 17.8, 21.6):
                b.chamfer_box((wx, -11.18, bz), (2.68, 0.56, 0.22), cut=0.04, mat="cdi_bronze_louver", bucket="mech")
            b.box((wx - 1.18, -10.98, 14.0), (0.06, 0.06, 20.4), "cdi2_emi_gold", bucket="raw")
            b.box((wx + 1.18, -10.98, 14.0), (0.06, 0.06, 20.4), "cdi_emi_cyan", bucket="raw")
        # Side flank vertical recessed shadow louver bays between side battered buttresses
        for wy in (-6.8, -1.2, +4.4, +10.0):
            b.box((sx * 17.16, wy, 14.0), (0.28, 2.95, 21.4), "cdi2_charcoal_titanium", bucket="struct")
            b.box((sx * 17.24, wy, 14.0), (0.08, 2.45, 20.6), "cdi_dark_recess", bucket="plate")
            for bz in (6.8, 11.4, 16.0, 20.6):
                b.box((sx * 17.42, wy, bz), (0.42, 2.85, 0.20), "cdi_bronze_louver", bucket="mech")

    # 6 BOLD INWARD-BATTERED CHAMFERED TRAVERTINE & CHARCOAL-TITANIUM MEGA-BUTTRESSES (Front Facade!)
    # Outer corner mega-pylons (`X = ±16.2 m`, sweeping up to `Z = 26.4 m`)
    for sx in (-1.0, 1.0):
        b.add_battered_mega_buttress(
            (sx * 16.2, -10.4), 0.0, 26.4, facing="-Y",
            w_bot=3.1, w_top=2.3, depth_bot=4.4, depth_top=1.9,
            outer_mat="cdi2_tribunal_travertine", core_mat="cdi2_charcoal_titanium",
            trim_mat="cdi_bronze_louver", reveal_emi_a="cdi_emi_cyan", reveal_emi_b="cdi2_emi_gold",
        )
        # Mid monumental flanking buttresses (`X = ±10.7 m`)
        b.add_battered_mega_buttress(
            (sx * 10.7, -10.4), 1.50, 26.4, facing="-Y",
            w_bot=2.45, w_top=1.80, depth_bot=4.0, depth_top=1.7,
            outer_mat="cdi2_tribunal_travertine", core_mat="cdi2_charcoal_titanium",
            trim_mat="cdi_bronze_louver", reveal_emi_a="cdi2_emi_gold", reveal_emi_b="cdi_emi_cyan",
        )
        # Inner portal-framing monumental canyon buttresses (`X = ±5.35 m`, framing the 8.2m central canyon!)
        b.add_battered_mega_buttress(
            (sx * 5.35, -10.4), 0.0, 26.4, facing="-Y",
            w_bot=2.55, w_top=1.90, depth_bot=4.3, depth_top=1.85,
            outer_mat="cdi2_tribunal_travertine", core_mat="cdi2_charcoal_titanium",
            trim_mat="cdi_bronze_louver", reveal_emi_a="cdi_emi_cyan", reveal_emi_b="cdi2_emi_gold",
        )
        # Matching inward-battered flank buttresses along East (+X) and West (-X) elevations!
        flank_face = "+X" if sx > 0 else "-X"
        for by in (-9.6, -4.0, +1.6, +7.2, +12.6):
            b.add_battered_mega_buttress(
                (sx * 16.9, by), 1.50, 26.4, facing=flank_face,
                w_bot=2.1, w_top=1.55, depth_bot=2.1, depth_top=0.95,
                outer_mat="cdi2_tribunal_travertine", core_mat="cdi2_charcoal_titanium",
                trim_mat="cdi_bronze_louver", reveal_emi_a="cdi_emi_cyan", reveal_emi_b="cdi2_emi_gold",
            )

    # TOWERING RECESSED TRAPEZOIDAL / CHAMFERED BRONZE-AND-GLASS ILLUMINATED ENTRY PORTAL (`6.4 × 5.8 m`!)
    # Recessed cleanly inside the central canyon (`Y = -10.4 m`) between the inner mega-buttresses!
    # 1. Sloped trapezoidal bronze-and-charcoal portal jambs (clear interior opening `7.4m -> 6.4m` wide × `5.8m` high!)
    for sx in (-1.0, 1.0):
        # Tapered chamfered jamb cheek leaning subtly inward toward top so portal reads unmistakably trapezoidal!
        jamb_bot = [
            (sx * 3.75, -11.45), (sx * 4.75, -11.45), (sx * 4.75, -9.15), (sx * 3.75, -9.15),
        ]
        jamb_top = [
            (sx * 3.22, -11.35), (sx * 4.55, -11.35), (sx * 4.55, -9.15), (sx * 3.22, -9.15),
        ]
        if sx < 0.0:
            jamb_bot = list(reversed(jamb_bot))
            jamb_top = list(reversed(jamb_top))
        b.tapered_prism(jamb_bot, jamb_top, 0.0, 6.25, mat="cdi2_charcoal_titanium", bucket="monolith")
        # Inner brushed-bronze sloped portal liner & warm illuminated edge reveal strip!
        b.beam((sx * 3.70, -10.90, 0.15), (sx * 3.20, -10.85, 6.10), 0.18, 1.70, "cdi_bronze_louver", bucket="struct")
        b.beam((sx * 3.60, -11.42, 0.25), (sx * 3.12, -11.32, 6.00), 0.08, 0.08, "cdi2_emi_gold", bucket="raw")
        b.beam((sx * 3.72, -11.46, 0.25), (sx * 3.24, -11.36, 6.00), 0.055, 0.055, "cdi_emi_cyan", bucket="raw")

    # 2. Cantilevered Trapezoidal Chamfered Bronze-and-Charcoal Portal Threshold Hood (`Z = 5.9 .. 7.1 m`)
    hood_prof = [
        (-9.15, 7.10), (-12.95, 6.62), (-12.95, 6.18), (-11.75, 5.88), (-9.15, 5.88),
    ]
    b.extrude_poly(hood_prof, 8.6, axis="X", center=(0.0, 0.0, 0.0), mat="cdi2_charcoal_titanium", bucket="monolith")
    b.chamfer_box((0.0, -12.10, 6.45), (8.9, 1.95, 0.34), cut=0.18, mat="cdi_bronze_louver", bucket="struct")
    b.box((0.0, -12.98, 6.40), (7.8, 0.08, 0.10), "cdi_emi_cyan", bucket="raw")
    b.box((0.0, -11.45, 5.85), (6.5, 0.24, 0.07), "cdi2_emi_gold", bucket="raw")

    # 3. Soaring Recessed Trapezoidal Bronze & Charcoal Tribunal Atrium Wall (`Z = 7.1 .. 26.0 m`, ZERO glass!)
    b.box((0.0, -9.95, 16.6), (9.4, 0.90, 19.0), "cdi2_charcoal_titanium", bucket="monolith")
    b.box((0.0, -10.42, 16.6), (7.6, 0.12, 17.8), "cdi_dark_recess", bucket="plate")
    # Tall chamfered diagonal-and-vertical bronze structural mullions subdividing the soaring tribunal window!
    for mx in (-2.5, 0.0, +2.5):
        b.chamfer_box((mx, -10.58, 16.6), (0.28, 0.42, 18.0), cut=0.05, mat="cdi_bronze_louver", bucket="struct")
    # Recessed horizontal charcoal-titanium & bronze cantilevered transom blades + glowing cove reveals!
    for tz in (11.4, 15.8, 20.4, 24.6):
        b.chamfer_box((0.0, -10.85, tz), (8.6, 1.05, 0.56), cut=0.10, mat="cdi2_charcoal_titanium", bucket="struct")
        b.box((0.0, -11.36, tz), (8.0, 0.10, 0.12), "cdi_bronze_louver", bucket="mech")
        b.box((0.0, -11.10, tz - 0.30), (7.4, 0.08, 0.07), "cdi2_emi_gold" if tz < 18.0 else "cdi_emi_cyan", bucket="raw")
    # Angled trapezoidal chamfer corner infill spandrels framing the top of the recessed glass canyon
    for sx in (-1.0, 1.0):
        b.beam((sx * 4.1, -10.55, 22.8), (sx * 2.2, -10.55, 25.8), 0.72, 0.65, "cdi2_charcoal_titanium", bucket="struct")
        b.beam((sx * 3.85, -10.65, 22.8), (sx * 2.0, -10.65, 25.6), 0.14, 0.14, "cdi2_emi_gold", bucket="raw")
    # Crisp backed Concord civic signage header integrated cleanly on the Z = 15.8 m transom lintel!
    b.add_backed_sign((0.0, -11.46, 15.85), 5.2, 0.92, atlas="signage", region="sector_07_transit",
                      facing="-Y", frame_mat="cdi2_charcoal_titanium", emi_mat="cdi2_emi_gold")

    # OPEN WALKABLE MARBLE ROTUNDA FOYER (`Z = 0..7.6 m`, cleanly enterable directly off the street!)
    for ang_deg in range(0, 360, 30):
        if 225 <= ang_deg <= 315:
            continue  # Leave South portal entry 100% open & unobstructed!
        ang = math.radians(ang_deg)
        px = math.cos(ang) * 6.3
        py = -3.2 + math.sin(ang) * 6.3
        b.chamfer_box((px, py, 3.8), (0.48, 0.42, 7.6), cut=0.06, mat="cdi2_marble_veined", bucket="struct", rot=(0.0, 0.0, ang))
        b.box((px * 0.94, -3.2 + (py + 3.2) * 0.94, 3.8), (0.10, 0.12, 7.1), "cdi_bronze_louver", bucket="fine", rot=(0.0, 0.0, ang))
        b.box((px * 0.92, -3.2 + (py + 3.2) * 0.92, 3.8), (0.04, 0.05, 6.6), "cdi2_emi_gold", bucket="raw", rot=(0.0, 0.0, ang))
    # Geometric coffered rotunda ceiling ring (`Z = 7.6 m`) + luminous warm gold & cyan oculus rings!
    b.ring((0.0, -3.2, 7.65), 6.9, 3.6, 0.48, "cdi2_charcoal_titanium", segs=16, bucket="monolith")
    b.ring((0.0, -3.2, 7.40), 4.1, 3.8, 0.12, "cdi2_emi_gold", segs=16, bucket="raw")
    b.ring((0.0, -3.2, 7.44), 5.9, 5.75, 0.08, "cdi_emi_cyan", segs=16, bucket="raw")
    # Furnished real walkable interior inside the marble rotunda!
    b.include_part(mkl.build_mkl_curved_reception_counter_4m, loc=(0.0, +0.9, 0.0), scale=1.02)
    b.include_part(mkl.build_mkl_holo_directory_kiosk, loc=(-4.1, -4.6, 0.0), rot_deg=(0.0, 0.0, -35.0), scale=0.95)
    b.include_part(mkl.build_mkl_holo_directory_kiosk, loc=(+4.1, -4.6, 0.0), rot_deg=(0.0, 0.0, +35.0), scale=0.95)
    b.include_part(mkl.build_mkl_atrium_planter_bench_4m, loc=(-4.5, -0.4, 0.0), rot_deg=(0.0, 0.0, -68.0), scale=0.88)
    b.include_part(mkl.build_mkl_atrium_planter_bench_4m, loc=(+4.5, -0.4, 0.0), rot_deg=(0.0, 0.0, +68.0), scale=0.88)
    b.include_part(mkl.build_mkl_ring_chandelier_4m, loc=(0.0, -3.2, 7.35), scale=1.05)

    # CANTILEVERED GEOMETRIC STEPPED CROWN (`Z = 26.2 .. 36.0 m` — ZERO CLASSICAL CUPOLA DOME!)
    def _chamf_rect_xy(w: float, d: float, cy_off: float, cut: float) -> list[tuple[float, float]]:
        hx, hy = w * 0.5, d * 0.5
        c = min(cut, hx * 0.4, hy * 0.4)
        return [
            (-hx + c, cy_off - hy), (+hx - c, cy_off - hy),
            (+hx, cy_off - hy + c), (+hx, cy_off + hy - c),
            (+hx - c, cy_off + hy), (-hx + c, cy_off + hy),
            (-hx, cy_off + hy - c), (-hx, cy_off - hy + c),
        ]

    # Tier 1: Dramatic Outward-Flaring Cantilevered Monolithic Wing-Lintel (`Z = 26.2 .. 29.4 m`)
    b.tapered_prism(
        _chamf_rect_xy(35.2, 27.6, +0.2, 1.4),
        _chamf_rect_xy(38.6, 30.8, -0.2, 1.8),
        26.2, 28.3, mat="cdi2_charcoal_titanium", bucket="mega",
    )
    b.tapered_prism(
        _chamf_rect_xy(38.6, 30.8, -0.2, 1.8),
        _chamf_rect_xy(36.8, 29.0, +0.0, 1.6),
        28.3, 29.4, mat="cdi2_tribunal_travertine", bucket="mega",
    )
    # Continuous recessed cyan & warm-gold horizon light reveals tucked cleanly along the cantilevered prow!
    b.box((0.0, -15.56, 28.25), (34.8, 0.14, 0.16), "cdi_emi_cyan", bucket="raw")
    b.box((0.0, -14.70, 26.45), (32.4, 0.14, 0.14), "cdi2_emi_gold", bucket="raw")
    # Crisp geometric slanted brushed-bronze louver fins across the cantilevered prow fascia (NOT classical dentils!)
    for fx in (-15.0, -11.2, -7.4, -3.6, +3.6, +7.4, +11.2, +15.0):
        b.chamfer_box((fx, -15.32, 27.35), (0.34, 0.72, 1.75), cut=0.05, mat="cdi_bronze_louver", bucket="mech",
                      rot=(math.radians(-16.0), 0.0, 0.0))

    # Tier 2: Stepped Geometric Battered Monolith Attic (`Z = 29.4 .. 32.8 m`)
    b.tapered_prism(
        _chamf_rect_xy(28.6, 21.6, +0.8, 1.5),
        _chamf_rect_xy(24.4, 18.4, +1.0, 1.3),
        29.4, 32.8, mat="cdi2_tribunal_travertine", bucket="mega",
    )
    # Flanking chamfered charcoal-titanium armor wing-shoulders capping the stepped silhouette
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 14.6, +0.8, 30.65), (4.4, 18.8, 2.35), cut=0.45, mat="cdi2_charcoal_titanium", bucket="monolith")
        b.box((sx * 14.6, -8.65, 30.65), (3.4, 0.10, 0.14), "cdi2_emi_gold", bucket="raw")
    # Recessed bronze acoustic louver gallery across the center of the stepped attic
    b.box((0.0, -9.28, 31.1), (11.6, 0.62, 2.35), "cdi2_charcoal_titanium", bucket="struct")
    b.louver_slats((0.0, -9.55, 31.1), width=10.4, height=1.85, depth=0.20, count=7, angle_deg=26.0, mat="cdi_bronze_louver")
    b.box((0.0, -9.66, 32.35), (11.2, 0.12, 0.10), "cdi_emi_cyan", bucket="raw")

    # Tier 3: Sculptural Concord Sensor / Holo-Emblem Plinth (`Z = 32.8 .. 36.0 m` — Pure Grounded Sci-Fi!)
    # Central stepped dark-titanium pedestal base
    b.chamfer_box((0.0, +1.0, 33.25), (14.4, 11.4, 0.90), cut=0.55, mat="cdi2_charcoal_titanium", bucket="monolith")
    # Twin canted monolithic travertine & charcoal-titanium sentinel fin pylons flanking the central holo-emblem!
    for sx in (-1.0, 1.0):
        p_bot = [
            (sx * 4.2, -5.2), (sx * 6.4, -5.2), (sx * 6.4, +4.4), (sx * 4.2, +4.4),
        ]
        p_top = [
            (sx * 3.6, -3.8), (sx * 5.2, -3.8), (sx * 5.2, +3.4), (sx * 3.6, +3.4),
        ]
        if sx < 0.0:
            p_bot = list(reversed(p_bot))
            p_top = list(reversed(p_top))
        b.tapered_prism(p_bot, p_top, 32.8, 35.85, mat="cdi2_tribunal_travertine", bucket="monolith")
        b.beam((sx * 4.25, -5.1, 33.0), (sx * 3.68, -3.8, 35.7), 0.16, 0.24, "cdi_bronze_louver", bucket="mech")
        b.beam((sx * 4.10, -5.15, 33.1), (sx * 3.55, -3.85, 35.6), 0.06, 0.06, "cdi_emi_cyan", bucket="raw")
    # Sculptural Geometric Concord Octagonal Bronze & Charcoal-Titanium Holo-Emblem Crest facing `-Y`!
    b.ring((0.0, -3.6, 34.65), 2.05, 1.50, 0.38, "cdi_bronze_louver", segs=8, bucket="struct", rot=(math.pi * 0.5, 0.0, 0.0))
    b.ring((0.0, -3.6, 34.65), 1.44, 1.32, 0.14, "cdi_emi_cyan", segs=8, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    # Sculpted charcoal-titanium & brushed-bronze diamond core with subtle warm amber core slit (reads crisp against sky!)
    b.chamfer_box((0.0, -3.6, 34.65), (1.15, 0.34, 1.15), cut=0.20, mat="cdi2_charcoal_titanium", bucket="struct", rot=(0.0, math.radians(45.0), 0.0))
    b.chamfer_box((0.0, -3.76, 34.65), (0.64, 0.10, 0.64), cut=0.12, mat="cdi2_emi_gold", bucket="raw", rot=(0.0, math.radians(45.0), 0.0))
    b.box((0.0, -3.6, 34.65), (4.10, 0.20, 0.18), "cdi2_charcoal_titanium", bucket="mech")
    # Subtle rear civic sensor/comms phased-array fins tucked cleanly behind the emblem (`Z <= 36.0 m`)
    b.include_part(mk.build_mk_phased_radar_panel, loc=(-2.2, +3.6, 33.70), rot_deg=(0.0, 0.0, 0.0), scale=0.72)
    b.include_part(mk.build_mk_phased_radar_panel, loc=(+2.2, +3.6, 33.70), rot_deg=(0.0, 0.0, 0.0), scale=0.72)

    # Wave 6C Tier-3 Monumental Upscale Civic Tribunal Pass (rotunda anchor collars, holo lens, portal & rear corner relief!)
    cdi.add_tier3_stratified_building_dress(
        b, W=36.0, D=30.0, H=36.0, wealth_tier="upscale",
        palette_overrides={"hull": "cdi2_tribunal_travertine", "gunmetal": "cdi2_charcoal_titanium", "accent": "cdi_bronze_louver", "emi_warm": "cdi2_emi_gold"},
        portals=[(0.0, -11.4, 0.0, 6.4, 5.8)],
        column_bases=[(-5.35, -10.4, 0.0), (+5.35, -10.4, 0.0), (-16.2, -10.4, 0.0), (+16.2, -10.4, 0.0)],
        holo_emitters=[(0.0, -3.2, 0.03, 0.36)],
        corner_wall_x=17.0, corner_wall_y=14.4, corner_height=10.0,
        mfd_tile="nav_starchart",
    )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi2_charcoal_titanium")


# ---------------------------------------------------------------------------
# 2. `cdi2_botanical_greenhouse_tower_32m` (32×28×52m, Eco-Luxury Concord)
# ---------------------------------------------------------------------------
def build_cdi2_botanical_greenhouse_tower_32m(b: CityDiversityBuilderW2) -> None:
    """Stepped architectural conservatory tower with sweeping curved glass-and-titanium atrium vaults,
    stacked multi-storey sky-garden terraces (lush foliage decks visibly glowing inside curved glass!),
    and an open botanical lobby."""
    b.add_foundation_skirt(32.0, 28.0, mat="cdi_terrazzo_dark", batter=0.45)

    # Honed pale terrazzo ground plaza + tranquil curved reflection border
    b.box((0.0, 0.0, -0.16), (32.0, 28.0, 0.32), "cdi_terrazzo_light", bucket="monolith")
    b.box((0.0, -10.5, 0.015), (14.0, 6.6, 0.02), "cdi2_marble_veined", bucket="raw")

    # Rear vertical ecological utility & lift core (North half Y in [+4.5 .. +13.4], Z = 0..48m)
    b.chamfer_box((0.0, +9.0, 24.0), (19.6, 8.8, 48.0), cut=0.55, mat="cdi_pearl_limestone", bucket="mega")
    for lz in range(4, 46, 4):
        b.box((0.0, +4.52, lz), (18.4, 0.18, 0.32), "cdi_pearl_titanium", bucket="struct")
    # Vertical hydroponic living-green spine running up the rear core visible right through the glass vaults!
    for gz in (1.0, 12.2, 24.2, 36.2):
        for gx in (-5.6, 0.0, +5.6):
            b.include_part(mkl.build_mkl_hydro_wall_planter_4m, loc=(gx, +4.25, gz), scale=(1.15, 1.0, 1.35))

    def _add_curved_conservatory_vault(
        cx: float, cy: float, width: float, depth: float, z0: float, z1: float,
        n_ribs: int = 7, open_front_lobby: bool = False,
    ) -> None:
        """Sweeping curved barrel-ogive titanium conservatory lattice vault with interior lush sky-garden!"""
        h = z1 - z0
        # Structural sculpted ivory-and-titanium sky-garden terrace deck slab
        b.chamfer_box((cx, cy, z0 + 0.24), (width + 0.8, depth + 0.8, 0.56), cut=0.55, mat="cdi_ivory_trim", bucket="monolith")
        b.box((cx, cy, z0 - 0.06), (width - 0.4, depth - 0.4, 0.08), "cdi_cedar_soffit", bucket="raw")
        b.box((cx, cy - depth * 0.5 - 0.38, z0 + 0.26), (width - 1.8, 0.08, 0.09), "cdi_emi_warm", bucket="raw")

        # Curved sweeping titanium structural arch ribs + crystal-clear `cdi2_glass_conservatory` shell!
        n_seg = 10
        for ri in range(n_ribs):
            rx = cx - width * 0.48 + ri * (width * 0.96 / max(1, n_ribs - 1))
            pts_rib = []
            for si in range(n_seg + 1):
                t = si / n_seg
                # Graceful outward-bellied botanical conservatory curve sweeping from front deck up to rear core!
                ang = t * math.pi * 0.5
                py = (cy - depth * 0.5) + (1.0 - math.cos(ang)) * (depth * 0.52)
                pz = z0 + 0.45 + math.sin(ang) * (h - 0.45)
                pts_rib.append((rx, py, pz))
            for si in range(n_seg):
                p0, p1 = pts_rib[si], pts_rib[si + 1]
                # Skip central entrance ribs on ground floor below Z = 4.6m so the lobby portal is 100% open!
                if open_front_lobby and abs(rx - cx) < 3.4 and p0[2] < z0 + 4.8:
                    continue
                b.beam(p0, p1, 0.24, 0.38, "cdi_pearl_titanium", bucket="struct")

        # Horizontal curved purlin rings + ultra-transparent glass facets along the sweeping arch
        for si in range(n_seg):
            t0 = si / n_seg
            t1 = (si + 1) / n_seg
            tm = 0.5 * (t0 + t1)
            a0, a1, am = t0 * math.pi * 0.5, t1 * math.pi * 0.5, tm * math.pi * 0.5
            y0 = (cy - depth * 0.5) + (1.0 - math.cos(a0)) * (depth * 0.52)
            z_a = z0 + 0.45 + math.sin(a0) * (h - 0.45)
            y1 = (cy - depth * 0.5) + (1.0 - math.cos(a1)) * (depth * 0.52)
            z_b = z0 + 0.45 + math.sin(a1) * (h - 0.45)
            ym, zm = 0.5 * (y0 + y1), 0.5 * (z_a + z_b)
            seg_len = math.hypot(y1 - y0, z_b - z_a)
            pitch = math.atan2(y1 - y0, z_b - z_a)
            if open_front_lobby and z_a < z0 + 4.4:
                # Split open architectural titanium purlin lattice left & right of open 5.6m lobby portal (ZERO glass!)
                side_w = (width - 6.0) * 0.5
                for sx in (-1.0, 1.0):
                    b.box((cx + sx * (3.0 + side_w * 0.5), y1, z_b), (side_w, 0.14, 0.12), "cdi_slate_titanium", bucket="mech")
                    b.box((cx + sx * (3.0 + side_w * 0.5), ym, zm), (side_w - 0.12, 0.05, 0.06), "cdi_bronze_louver", bucket="fine", rot=(pitch, 0.0, 0.0))
            else:
                b.box((cx, y1, z_b), (width - 0.10, 0.14, 0.12), "cdi_slate_titanium", bucket="mech")
                if si >= n_seg - 3:
                    # Upper conservatory sun-shading micro-louver blades (100% opaque Nanite-safe, gardens stay 100% visible!)
                    b.box((cx, ym, zm), (width - 0.24, 0.14, 0.06), "cdi_pearl_titanium", bucket="fine", rot=(pitch + math.radians(18.0), 0.0, 0.0))
            # Open side end-wall titanium conservatory mullion struts (ZERO glass!)
            for sx in (-1.0, 1.0):
                side_d = (cy + depth * 0.5) - ym
                if side_d > 0.6 and si % 2 == 0:
                    b.box((cx + sx * (width * 0.48), ym + side_d * 0.5, z_b), (0.08, side_d, 0.10), "cdi_slate_titanium", bucket="mech")

        # LUSH MULTI-STOREY SKY-GARDEN TERRACE DECK INSIDE THE GLASS VAULT!
        garden_z = z0 + 0.52
        # Exterior cantilevered planted terrace hedge wrapping the front edge
        if not open_front_lobby:
            b.add_planter_hedge((cx, cy - depth * 0.5 + 1.25, garden_z), width * 0.84, 2.0,
                                box_mat="cdi_ivory_trim", trim_mat="cdi_bronze_louver", emi_mat="cdi_emi_warm")
            # Lush interior terraced planters + sculpted conservatory trees & palms visible right through curved glass!
            b.chamfer_box((cx, cy + 0.8, garden_z + 0.45), (width * 0.72, depth * 0.46, 0.90), cut=0.22, mat="cdi_planter_foliage", bucket="subd1")
            b.include_part(mkf.build_mkf_sculpted_planter_tree, loc=(cx - width * 0.26, cy - 0.6, garden_z), scale=1.35)
            b.include_part(mkf.build_mkf_sculpted_planter_tree, loc=(cx + width * 0.26, cy - 0.6, garden_z), rot_deg=(0.0, 0.0, 110.0), scale=1.28)
            b.include_part(mkl.build_mkl_potted_palm_planter, loc=(cx, cy + 0.4, garden_z), scale=1.40)
            b.include_part(mkf.build_mkf_aeroponic_foliage_cluster, loc=(cx - width * 0.12, cy - depth * 0.24, garden_z + 0.65), scale=1.30)
            b.include_part(mkf.build_mkf_aeroponic_foliage_cluster, loc=(cx + width * 0.12, cy - depth * 0.24, garden_z + 0.65), scale=1.30)
            # Warm sunlit botanical grow-ring suspended inside the top of each glass vault
            b.ring((cx, cy, z1 - 1.4), min(width, depth) * 0.26, min(width, depth) * 0.22, 0.14, "cdi_emi_warm", segs=20, bucket="raw")

    # 4 Stepped Asymmetric Sweeping Conservatory Tiers climbing from Z = 0.0 to Z = 52.0 m!
    # Tier 1: Wide Ground Botanical Lobby Atrium (31 × 21 m, Z = 0..12.0 m, OPEN portal!)
    _add_curved_conservatory_vault(0.0, -2.8, 30.8, 20.6, 0.0, 12.0, n_ribs=9, open_front_lobby=True)
    # Open botanical lobby portal surround (`5.6 × 4.4 m` crystal-clear entry!) + furnished indoor garden lobby!
    b.chamfer_box((0.0, -13.1, 4.55), (6.8, 1.4, 0.40), cut=0.06, mat="cdi_pearl_titanium", bucket="struct")
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 3.1, -13.1, 2.25), (0.48, 1.10, 4.50), cut=0.06, mat="cdi_pearl_titanium", bucket="struct")
        b.add_planter_hedge((sx * 8.6, -11.4, 0.0), 7.6, 2.4, box_mat="cdi_ivory_trim", trim_mat="cdi_bronze_louver")
        b.include_part(mkl.build_mkl_potted_palm_planter, loc=(sx * 6.4, -7.8, 0.0), scale=1.25)
    b.add_backed_sign((0.0, -13.85, 4.90), 4.2, 0.72, atlas="signage", region="hydro_dome_a",
                      facing="-Y", frame_mat="cdi_slate_titanium", emi_mat="cdi_emi_emerald")
    # Furnished open botanical lobby interior (central water/planter island, reception, benches, chandelier)
    b.include_part(mkl.build_mkl_curved_reception_counter_4m, loc=(0.0, -3.2, 0.0), scale=0.95)
    b.include_part(mkl.build_mkl_atrium_planter_bench_4m, loc=(-5.2, -3.5, 0.0), rot_deg=(0.0, 0.0, 28.0), scale=1.0)
    b.include_part(mkl.build_mkl_atrium_planter_bench_4m, loc=(+5.2, -3.5, 0.0), rot_deg=(0.0, 0.0, -28.0), scale=1.0)
    b.include_part(mkf.build_mkf_sculpted_planter_tree, loc=(-8.6, -1.5, 0.0), scale=1.35)
    b.include_part(mkf.build_mkf_sculpted_planter_tree, loc=(+8.6, -1.5, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=1.35)
    b.include_part(mkl.build_mkl_ring_chandelier_4m, loc=(0.0, -6.5, 8.2), scale=1.10)

    # Tier 2: Sweeping Lower Sky-Garden Conservatory (shifted slightly West, Z = 12.0..24.5 m)
    _add_curved_conservatory_vault(-2.2, -1.2, 26.2, 18.2, 12.0, 24.5, n_ribs=8)
    # Tier 3: Mid-Tower Botanical Biosphere (shifted East for dynamic stepped silhouette!, Z = 24.5..37.5 m)
    _add_curved_conservatory_vault(+2.4, +0.4, 21.8, 16.0, 24.5, 37.5, n_ribs=7)
    # Tier 4: Crown Sky-Conservatory Crest (Z = 37.5..52.0 m — dramatic sweeping curved glass spire peak!)
    _add_curved_conservatory_vault(0.0, +2.0, 16.8, 13.6, 37.5, 52.0, n_ribs=6)

    # Vertical aerodynamic pearl-titanium lateral structural spine ribs unifying the 52m conservatory tower
    for sx in (-1.0, 1.0):
        b.beam((sx * 14.8, -3.2, 0.0), (sx * 8.4, +2.2, 51.4), 0.72, 1.15, "cdi_pearl_titanium", bucket="monolith")
        b.beam((sx * 14.8, +6.2, 0.0), (sx * 8.4, +8.4, 48.0), 0.72, 0.95, "cdi_ivory_trim", bucket="monolith")
    # Crown eco-spire beacon ring & solar collector louver halo at Z = 51.5 m
    b.ring((0.0, +5.8, 51.6), 4.8, 4.3, 0.24, "cdi_emi_emerald", segs=24, bucket="raw")
    b.include_part(mkh.build_mkh_rooftop_solar_bank_4m, loc=(0.0, +9.2, 48.0), scale=1.15)

    # Wave 6C Tier-3 Upscale Eco-Luxury Conservatory Pass (portal hardware, irrigation manifolds, anchor collars & corner relief!)
    cdi.add_tier3_stratified_building_dress(
        b, W=32.0, D=28.0, H=52.0, wealth_tier="upscale",
        palette_overrides={"hull": "cdi_pearl_titanium", "frame": "cdi_ivory_trim", "accent": "cdi_bronze_louver", "emi_warm": "cdi_emi_emerald"},
        portals=[(0.0, -13.1, 0.0, 5.6, 4.4)],
        column_bases=[(-14.8, -3.2, 0.0), (+14.8, -3.2, 0.0), (-3.1, -13.1, 0.0), (+3.1, -13.1, 0.0)],
        corner_wall_x=9.8, corner_wall_y=13.4, corner_height=12.0,
        mfd_tile="hydroponic",
    )
    ad = cdi.make_cdi_t3_adapter(b, palette_overrides={"copper": "cdi2_copper_vat", "accent": "cdi_bronze_louver"})
    # Precision copper hydroponic irrigation manifold & shutoff valves along rear botanical core face
    for ix in (-4.4, +4.4):
        t3.add_flanged_pipe_elbow_manifold(
            ad, center=(ix, +4.35, 2.2), pipe_r=0.055, bend_r=0.15, angle_deg=90.0, bolt_count=6,
            rot=(0.0, 0.0, math.pi), pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            ad, center=(ix, +4.35, 1.35), radius=0.12, spokes=5, stem_h=0.11,
            rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent", body_mat="gunmetal", stem_mat="chrome", nut_mat="brass",
        )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_pearl_titanium")


# ---------------------------------------------------------------------------
# 3. `cdi2_modular_container_flats_32m` (32×22×32m, Modular Chamfered Sci-Fi Alloy Hab-Pod Stack)
# ---------------------------------------------------------------------------
def build_cdi2_modular_container_flats_32m(b: CityDiversityBuilderW2) -> None:
    """Modular Chamfered Sci-Fi Alloy Hab-Pod Stack (32×22×32 m — ZERO 2024 shipping containers!):
    staggered, cantilevered chamfered octagonal/hex-beveled prefabricated orbital living capsules
    in smooth brushed dusty teal, warm ochre, slate titanium & weathered rust-ceramic with deep
    chamfered panoramic viewports, armored thermal-louver end-caps, magnetic docking latches &
    glowing cyan/amber hab-number status strips, locked inside a heavy diagonal sci-fi exo-truss
    frame with suspended mesh walkways, utility conduits, vertical holo-blades & open courtyard arcade."""
    b.add_foundation_skirt(32.0, 22.0, mat="cdi_brutalist_concrete", batter=0.45)

    # Industrial poured-concrete courtyard deck + central grate trench & cyan arcade guidance strips (Z = 0.0 m)
    b.box((0.0, 0.0, -0.16), (32.0, 22.0, 0.32), "cdi_worn_concrete_floor", bucket="monolith")
    b.box((0.0, -1.8, 0.012), (26.0, 0.90, 0.02), "cdi_steel_grate", bucket="raw")
    for px in (-7.4, 0.0, +7.4):
        b.box((px, -5.8, 0.018), (0.16, 6.2, 0.016), "cdi_emi_cyan", bucket="raw")

    # HEAVY DIAGONAL SCI-FI EXO-TRUSS FRAME (`Z = 0.0 .. 29.8 m`) — 5 twin-chord truss towers + diagonal K/X-bracing!
    col_xs = (-14.8, -7.4, 0.0, +7.4, +14.8)
    col_ys = (-8.4, +8.4)
    deck_zs = (4.55, 8.50, 12.45, 16.40, 20.35, 24.30, 28.25)

    for cx in col_xs:
        for cy in col_ys:
            # Twin-chord heavy chamfered exo-truss column with battered concrete-and-gunmetal blast shoe!
            b.chamfer_box((cx, cy, 0.55), (1.32, 1.32, 1.10), cut=0.18, mat="cdi2_foundry_concrete", bucket="monolith")
            b.chamfer_box((cx, cy, 1.25), (1.06, 1.06, 0.36), cut=0.12, mat="cdi_gunmetal_diagrid", bucket="struct")
            for ox in (-0.28, +0.28):
                b.box((cx + ox, cy, 15.0), (0.24, 0.56, 29.0), "cdi_gunmetal_diagrid", bucket="struct")
            # Horizontal chord batten plates tying twin chords into unmistakable sci-fi truss masts!
            for bz in range(3, 29, 2):
                b.box((cx, cy, float(bz)), (0.76, 0.62, 0.14), "cdi_slate_titanium", bucket="mech")

    # Horizontal heavy exo-truss transfer decks at every hab-pod level
    for dz in deck_zs:
        for cy in col_ys:
            b.chamfer_box((0.0, cy, dz), (31.4, 0.66, 0.48), cut=0.08, mat="cdi_gunmetal_diagrid", bucket="struct")
            if cy < 0:
                b.box((0.0, cy - 0.35, dz), (29.6, 0.06, 0.07), "cdi_emi_cyan", bucket="raw")
        for cx in col_xs:
            b.box((cx, 0.0, dz), (0.52, 17.6, 0.42), "cdi_slate_titanium", bucket="struct")

    # Bold Diagonal Sci-Fi Exo-Truss X-Bracing on East & West flanks + Front Corner Cantilever Mega-Braces!
    for sx in (-14.8, +14.8):
        for bi in range(0, len(deck_zs) - 1, 2):
            z_lo = deck_zs[bi]
            z_hi = deck_zs[min(bi + 2, len(deck_zs) - 1)]
            b.beam((sx, -8.4, z_lo), (sx, +8.4, z_hi), 0.32, 0.34, "cdi_gunmetal_diagrid", bucket="struct")
            b.beam((sx, +8.4, z_lo), (sx, -8.4, z_hi), 0.32, 0.34, "cdi_gunmetal_diagrid", bucket="struct")
    # Diagonal K-brace structural struts tying front outer bays & ground transfer arcade cleanly!
    for sx in (-1.0, 1.0):
        # Diagonal arcade corner knee braces framing the outer portals (keeping all 3 portals 6.4×4.2m 100% open!)
        b.beam((sx * 14.8, -8.4, 1.6), (sx * 11.4, -8.4, 4.55), 0.34, 0.42, "cdi_slate_titanium", bucket="struct")
        # Bold exterior diagonal truss chords sweeping up the front corner towers
        for bi in (0, 2, 4):
            z_lo, z_hi = deck_zs[bi], deck_zs[bi + 2]
            b.beam((sx * 14.8, -8.6, z_lo), (sx * 11.8, -9.8, 0.5 * (z_lo + z_hi)), 0.24, 0.28, "cdi_slate_titanium", bucket="struct")
            b.beam((sx * 11.8, -9.8, 0.5 * (z_lo + z_hi)), (sx * 14.8, -8.6, z_hi), 0.24, 0.28, "cdi_slate_titanium", bucket="struct")

    # OPEN GROUND-FLOOR COURTYARD ARCADE (`Z = 0.0 .. 4.55 m`, ALL 3 portals `6.4 × 4.2 m` 100% open!)
    b.box((0.0, +8.8, 2.28), (30.2, 0.52, 4.55), "cdi2_foundry_concrete", bucket="monolith")
    b.box((0.0, +8.50, 3.85), (28.0, 0.08, 0.12), "cdi_emi_cyan", bucket="raw")
    b.include_part(mkf.build_mkf_street_kiosk_counter_4m, loc=(-10.8, +3.6, 0.0), scale=0.96)
    b.include_part(mkf.build_mkf_street_kiosk_counter_4m, loc=(+10.8, +3.6, 0.0), scale=0.96)
    b.include_part(mkl.build_mkl_vending_dispenser_unit, loc=(-3.6, +7.6, 0.0), scale=1.0)
    b.include_part(mkl.build_mkl_vending_dispenser_unit, loc=(+3.6, +7.6, 0.0), scale=1.0)
    b.include_part(mkf.build_mkf_strapped_cargo_cluster, loc=(-11.6, -3.2, 0.0), rot_deg=(0.0, 0.0, 18.0), scale=0.95)
    b.include_part(mkf.build_mkf_strapped_cargo_cluster, loc=(+11.4, -3.0, 0.0), rot_deg=(0.0, 0.0, -24.0), scale=0.92)
    b.include_part(mkl.build_mkl_transformer_substation_4m, loc=(0.0, +6.6, 0.0), scale=0.90)
    for lx in (-10.8, -3.6, +3.6, +10.8):
        b.include_part(mk.build_mk_pendant_cage_lamp, loc=(lx, -1.8, 4.25), scale=1.05)

    # 16 STAGGERED, CANTILEVERED CHAMFERED OCTAGONAL SCI-FI ALLOY HAB-PODS (6 levels!)
    # Smooth brushed composite shells in dusty teal, warm ochre, slate titanium & weathered rust-ceramic!
    # (cx, cy, z_base, L, D, H, shell_mat, emi_mat, cabin_emi, endcap_side)
    hab_pods = [
        # Level 1 (`Z = 4.82 m`)
        (-10.6, -1.2, 4.82, 10.2, 13.8, 3.30, "cdi2_hab_shell_teal",         "cdi_emi_cyan",  "cdi_emi_amber", -1.0),
        ( +0.4, -2.6, 4.82,  9.6, 15.2, 3.30, "cdi2_hab_shell_rust_ceramic", "cdi_emi_amber", "cdi_emi_warm",  +1.0),
        (+11.0, +0.4, 4.82,  9.8, 12.6, 3.30, "cdi2_hab_shell_ochre",        "cdi_emi_cyan",  "cdi_emi_amber", +1.0),
        # Level 2 (`Z = 8.77 m` — dramatic forward & lateral cantilevers!)
        (-11.8, -2.8, 8.77, 10.8, 15.2, 3.30, "cdi2_hab_shell_ochre",        "cdi_emi_amber", "cdi_emi_warm",  -1.0),
        ( -0.4, +0.6, 8.77,  9.4, 12.2, 3.30, "cdi2_hab_shell_slate",        "cdi_emi_cyan",  "cdi_emi_cyan",  +1.0),
        (+11.6, -2.0, 8.77, 10.6, 14.6, 3.30, "cdi2_hab_shell_teal",         "cdi_emi_cyan",  "cdi_emi_amber", +1.0),
        # Level 3 (`Z = 12.72 m` — deep negative-space shadow pocket on West + dramatic center cantilever!)
        (-10.2, +0.6, 12.72,  9.8, 12.6, 3.30, "cdi2_hab_shell_rust_ceramic", "cdi_emi_amber", "cdi_emi_amber", -1.0),
        ( +0.8, -3.0, 12.72, 10.8, 15.8, 3.30, "cdi2_hab_shell_slate",        "cdi_emi_cyan",  "cdi_emi_warm",  +1.0),
        (+12.0, -0.4, 12.72,  9.6, 13.4, 3.30, "cdi2_hab_shell_ochre",        "cdi_emi_amber", "cdi_emi_amber", +1.0),
        # Level 4 (`Z = 16.67 m` — bold staggered composite rhythm!)
        (-11.6, -2.2, 16.67, 11.0, 14.8, 3.30, "cdi2_hab_shell_slate",        "cdi_emi_cyan",  "cdi_emi_warm",  -1.0),
        ( -0.2, -0.4, 16.67,  9.4, 13.6, 3.30, "cdi2_hab_shell_teal",         "cdi_emi_cyan",  "cdi_emi_amber", -1.0),
        (+10.4, -2.6, 16.67, 10.2, 15.2, 3.30, "cdi2_hab_shell_rust_ceramic", "cdi_emi_amber", "cdi_emi_warm",  +1.0),
        # Level 5 (`Z = 20.62 m` — stepped asymmetric upper stack exposing diagonal exo-truss!)
        ( -9.6, -0.8, 20.62, 10.2, 13.4, 3.30, "cdi2_hab_shell_teal",         "cdi_emi_cyan",  "cdi_emi_amber", -1.0),
        ( +2.4, -2.4, 20.62, 10.8, 14.8, 3.30, "cdi2_hab_shell_ochre",        "cdi_emi_amber", "cdi_emi_warm",  +1.0),
        # Level 6 Penthouse Orbital Pods (`Z = 24.57 m` — asymmetric dramatic terraced crown!)
        ( -8.4, -1.8, 24.57, 10.8, 14.2, 3.30, "cdi2_hab_shell_rust_ceramic", "cdi_emi_amber", "cdi_emi_warm",  -1.0),
        ( +4.6, +0.4, 24.57, 10.2, 13.0, 3.30, "cdi2_hab_shell_slate",        "cdi_emi_cyan",  "cdi_emi_cyan",  +1.0),
    ]
    for cx, cy, zb, L, D, H, smat, emi, cemi, ec_side in hab_pods:
        b.add_scifi_hab_pod(
            (cx, cy, zb + H * 0.5), (L, D, H),
            shell_mat=smat, trim_mat="cdi_gunmetal_diagrid",
            emi_mat=emi, cabin_emi=cemi, endcap_side=ec_side, glass_mat=None,
        )

    # SUSPENDED OPEN-MESH WALKWAYS (HUNG ON DIAGONAL TIE-RODS!) + EXTERIOR ACCESS STAIRS!
    for li, dz in enumerate(deck_zs[:-1]):
        cy_walk = -10.35
        # Open industrial mesh grate sky-walkway deck + armored side kick-plate & cyan guidance edge!
        b.box((0.0, cy_walk, dz + 0.08), (30.6, 1.75, 0.14), "cdi_steel_grate", bucket="plate")
        b.box((0.0, cy_walk - 0.88, dz + 0.14), (30.6, 0.09, 0.22), "cdi_gunmetal_diagrid", bucket="mech")
        b.box((0.0, cy_walk - 0.93, dz + 0.16), (29.8, 0.04, 0.055), "cdi_emi_cyan" if li % 2 == 0 else "cdi_emi_amber", bucket="raw")
        # Sleek angled sci-fi safety railing
        b.box((0.0, cy_walk - 0.88, dz + 1.08), (30.6, 0.07, 0.07), "cdi_slate_titanium", bucket="mech")
        b.box((0.0, cy_walk - 0.88, dz + 0.62), (30.6, 0.05, 0.05), "cdi_gunmetal_diagrid", bucket="fine")
        for px in (-14.8, -7.4, 0.0, +7.4, +14.8):
            b.box((px, cy_walk - 0.88, dz + 0.56), (0.09, 0.09, 1.08), "cdi_gunmetal_diagrid", bucket="mech")
            # Diagonal steel suspension hanger rods suspending the mesh walkway cleanly from the truss above!
            if li < len(deck_zs) - 1:
                b.tube((px, -8.4, deck_zs[li + 1] - 0.15), (px, cy_walk - 0.85, dz + 0.12), 0.045, "cdi_slate_titanium", segs=8, bucket="smooth")
        # Exterior connecting open-mesh sci-fi stair flights zig-zagging cleanly up the East flank!
        if li < len(deck_zs) - 2:
            dir_sgn = 1.0 if li % 2 == 0 else -1.0
            sx_base = +15.85
            b.beam((sx_base, -7.2 * dir_sgn, dz + 0.10), (sx_base, +4.2 * dir_sgn, deck_zs[li + 1] + 0.10),
                   1.30, 0.24, "cdi_steel_grate", bucket="struct")
            b.beam((sx_base + 0.65, -7.2 * dir_sgn, dz + 1.12), (sx_base + 0.65, +4.2 * dir_sgn, deck_zs[li + 1] + 1.12),
                   0.06, 0.06, "cdi_emi_cyan", bucket="raw")

    # VERTICAL ARMORED UTILITY CONDUIT RISERS & TALL GLOWING VERTICAL HOLO-BLADES!
    for cx in (-14.3, +14.3):
        for cz in (4.6, 10.6, 16.6, 22.6):
            b.include_part(mk.build_mk_conduit_riser_4m, loc=(cx, -8.9, cz), scale=1.18)
    for cx in (-7.4, +7.4):
        for cz in (4.8, 12.6, 20.4):
            b.include_part(mk.build_mk_pipe_bundle_4m, loc=(cx, -8.85, cz), rot_deg=(0.0, 90.0, 0.0), scale=0.88)

    # Signature Cantilevered Vertical Sci-Fi Holo-Blades on Truss Outriggers (West & East flanks!)
    b.include_part(mkf.build_mkf_neon_blade_sign_unit, loc=(-15.0, -10.8, 6.0), scale=1.22)
    b.include_part(mkf.build_mkf_neon_blade_sign_unit, loc=(+15.0, -10.8, 14.5), scale=1.22)
    # Additional tall custom double-sided glowing vertical holo-blade pylons projecting proudly from the exo-truss!
    for sx, hz, h_emi in ((-1.0, 18.2, "cdi_emi_cyan"), (+1.0, 9.6, "cdi_emi_amber")):
        bx = sx * 16.35
        # Outrigger truss mounting arms
        for oz in (-3.2, 0.0, +3.2):
            b.beam((sx * 14.8, -8.6, hz + oz), (bx, -9.8, hz + oz), 0.16, 0.16, "cdi_gunmetal_diagrid", bucket="mech")
        # Sleek chamfered titanium blade spine + glowing holographic vertical energy edge & opaque louver fin (ZERO glass!)
        b.chamfer_box((bx, -9.8, hz), (0.28, 1.85, 8.2), cut=0.06, mat="cdi_gunmetal_diagrid", bucket="struct")
        b.box((bx, -10.78, hz), (0.14, 0.12, 7.6), h_emi, bucket="raw")
        b.box((bx + sx * 0.16, -9.8, hz), (0.04, 1.45, 7.2), "cdi_slate_titanium", bucket="plate")
        b.box((bx - sx * 0.16, -9.8, hz), (0.04, 1.45, 7.2), "cdi_slate_titanium", bucket="plate")
        for sz in (-2.4, 0.0, +2.4):
            b.box((bx, -9.8, hz + sz), (0.34, 1.92, 0.09), h_emi, bucket="raw")

    # Backed crisp ground arcade transit/docking header sign
    b.add_backed_sign((0.0, -10.62, 4.95), 4.8, 0.84, atlas="signage", region="mag_lock_deck",
                      facing="-Y", frame_mat="cdi_gunmetal_diagrid", emi_mat="cdi_emi_cyan")

    # OVERHEAD MAGNETIC HAB-POD LIFT GANTRY CRANE BRIDGE & ROOFTOP SCI-FI UTILITY CROWN (`Z = 28.2 .. 32.0 m`!)
    # Twin cantilevered overhead crane rail girders crowning the entire exo-truss frame!
    for cy in (-8.4, +8.4):
        b.chamfer_box((0.0, cy, 29.65), (33.0, 0.72, 0.85), cut=0.10, mat="cdi_slate_titanium", bucket="monolith")
        b.box((0.0, cy - 0.38 if cy < 0 else cy + 0.38, 29.65), (31.6, 0.06, 0.14), "mk_hazard_yellow", bucket="plate")
    # Docked traversing overhead hab-pod crane trolley bridge spanning across X = +7.4 m!
    b.chamfer_box((+7.4, 0.0, 30.35), (2.2, 18.2, 0.68), cut=0.12, mat="cdi_gunmetal_diagrid", bucket="struct")
    b.box((+7.4, -4.2, 30.85), (1.8, 3.6, 0.52), "cdi2_hab_shell_ochre", bucket="mech")
    b.box((+7.4, -6.05, 30.85), (1.4, 0.08, 0.12), "cdi_emi_amber", bucket="raw")
    # Rooftop atmospheric chillers, cryo-sphere utility bank, solar collector array & telemetry dish (`Z <= 32.0 m`!)
    b.include_part(mk.build_mk_cryo_sphere_cluster, loc=(-9.4, -1.6, 27.95), scale=1.08)
    b.include_part(mkh.build_mkh_rooftop_solar_bank_4m, loc=(-3.4, +1.8, 28.15), scale=1.12)
    b.include_part(mkl.build_mkl_rooftop_hvac_chiller_4m, loc=(+4.4, +1.2, 27.95), scale=1.02)
    b.include_part(mk.build_mk_comms_dish_assembly, loc=(-12.6, +3.4, 28.35), rot_deg=(0.0, 0.0, -32.0), scale=1.18)

    # Wave 6C Tier-3 Gritty Working-Class Hab-Pod Stack Pass (truss anchor collars, conduits, drains, valves & corner relief!)
    cdi.add_tier3_stratified_building_dress(
        b, W=32.0, D=22.0, H=32.0, wealth_tier="working_class",
        portals=[
            (-11.1, -8.4, 0.0, 6.4, 4.2),
            (-3.7,  -8.4, 0.0, 6.4, 4.2),
            (+3.7,  -8.4, 0.0, 6.4, 4.2),
        ],
        column_bases=[(cx, cy, 0.0) for cx in (-14.8, -7.4, 0.0, +7.4, +14.8) for cy in (-8.4, +8.4)],
        corner_wall_x=15.0, corner_wall_y=8.9, corner_height=4.4,
        mfd_tile="hull_diag",
    )
    ad = cdi.make_cdi_t3_adapter(b, palette_overrides=cdi.CDI_T3_WEALTH_PALETTES["working_class"])
    # Flush industrial drainage trenches inside courtyard arcade (zero portal obstruction!)
    for tx in (-7.4, +7.4):
        t3.add_grated_trench_frame(
            ad, center=(tx, -1.8, -0.02), length=5.2, width=0.58, depth=0.06, bar_pitch=0.08,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_gunmetal_diagrid")


# ---------------------------------------------------------------------------
# 4. `cdi2_cantilever_research_lab_32m` (32×28×44m, High-Tech Science/Aerospace)
# ---------------------------------------------------------------------------
def build_cdi2_cantilever_research_lab_32m(b: CityDiversityBuilderW2) -> None:
    """Dramatic bold asymmetric cantilevered upper laboratory volume overhanging a recessed glazed
    ground plaza by 10 m, accented with rooftop dish arrays, clean ceramic-titanium panels & open
    research atrium."""
    b.add_foundation_skirt(32.0, 28.0, mat="cdi_slate_titanium", batter=0.45)

    # Expansive sunlit recessed ground research plaza (full 32 × 28 m, Z = 0.0 m)
    b.box((0.0, 0.0, -0.16), (32.0, 28.0, 0.32), "cdi_terrazzo_light", bucket="monolith")
    # Recessed West cantilevered shadow-plaza accent floor with glowing cobalt/cyan geometric strips!
    b.box((-7.5, -1.0, 0.014), (14.4, 21.6, 0.025), "cdi_terrazzo_dark", bucket="raw")
    for py in (-9.5, -3.5, +2.5, +8.5):
        b.box((-7.5, py, 0.022), (13.6, 0.14, 0.02), "cdi_emi_cyan", bucket="raw")
    # Sculpted plaza landscaping under the dramatic 10 m cantilever!
    b.add_planter_hedge((-13.4, -9.8, 0.0), 3.6, 2.2, box_mat="cdi2_lab_ceramic_white", trim_mat="cdi2_lab_cobalt_accent", emi_mat="cdi_emi_cyan")
    b.include_part(mkl.build_mkl_atrium_planter_bench_4m, loc=(-8.2, -7.8, 0.0), scale=1.02)
    b.include_part(mkl.build_mkl_holo_directory_kiosk, loc=(-4.2, -9.2, 0.0), scale=1.0)

    # EAST STRUCTURAL TOWER CORE (`X in [+0.5 .. +15.8]`, `Y in [-11.4 .. +13.4]`, `Z = 0..44.0 m`)
    # Lower Ground Research Atrium (`Z = 0..7.2 m`) with OPEN `5.2 × 4.2 m` South portal!
    b.box((+8.2, +6.2, 3.6), (15.0, 14.0, 7.2), "cdi2_lab_ceramic_white", bucket="mega")
    b.box((+15.3, -4.6, 3.6), (0.8, 13.6, 7.2), "cdi2_lab_ceramic_white", bucket="monolith")
    b.box((+0.9, -4.6, 3.6), (0.8, 13.6, 7.2), "cdi2_lab_ceramic_white", bucket="monolith")
    # Open front atrium wall at Y = -11.0 m (`X = +0.9 .. +15.5`, width = 14.6 m, ZERO glass!)
    b.add_wall_with_openings(
        (+8.2, -11.0, 0.0), 14.6, 7.2, thick=WALL_T, facing="-Y",
        openings=[
            {"pos": -4.6, "w": 3.4, "z0": 0.40, "z1": 6.2, "kind": "window", "mullions": 1, "transom_z": 4.2},
            {"pos":  0.0, "w": 5.0, "z0": 0.0,  "z1": 4.2, "kind": "door"},
            {"pos": +4.6, "w": 3.4, "z0": 0.40, "z1": 6.2, "kind": "window", "mullions": 1, "transom_z": 4.2},
        ],
        wall_mat="cdi2_lab_ceramic_white", frame_mat="cdi_slate_titanium", glass_mat=None, emi_mat="cdi_emi_cyan",
    )
    # Open research atrium interior furnished cleanly behind the open portal!
    b.box((+8.2, -4.5, 7.12), (14.4, 13.2, 0.24), "cdi2_lab_ceramic_white", bucket="struct")
    b.include_part(mkl.build_mkl_bio_specimen_cylinder, loc=(+4.4, -5.2, 0.0), scale=1.18)
    b.include_part(mkl.build_mkl_bio_specimen_cylinder, loc=(+12.0, -5.2, 0.0), scale=1.18)
    b.include_part(mk.build_mk_int_holo_pedestal, loc=(+8.2, -5.6, 0.0), scale=1.12)
    b.include_part(mkl.build_mkl_curved_reception_counter_4m, loc=(+8.2, -1.6, 0.0), scale=0.95)
    b.include_part(mkl.build_mkl_ring_chandelier_4m, loc=(+8.2, -5.6, 6.95), scale=0.95)
    b.add_backed_sign((+8.2, -11.55, 5.25), 4.6, 0.78, atlas="signage", region="airlock_pressurized",
                      facing="-Y", frame_mat="cdi2_lab_cobalt_accent", emi_mat="cdi_emi_cyan")

    # Mid-Core Shaft (Z = 7.2 .. 16.8 m, recessed slightly to accentuate the dramatic cantilever above!)
    b.chamfer_box((+8.2, +1.0, 12.0), (14.8, 22.8, 9.6), cut=0.40, mat="cdi2_lab_ceramic_white", bucket="mega")
    b.box((+8.2, -10.46, 12.0), (12.8, 0.14, 7.6), "cdi_dark_recess", bucket="plate")
    for fz in (9.6, 12.0, 14.4):
        b.box((+8.2, -10.65, fz), (15.2, 0.45, 0.26), "cdi2_lab_cobalt_accent", bucket="struct")

    # BOLD DRAMATIC 10.0m CANTILEVERED UPPER LABORATORY VOLUME (`X in [-15.8 .. +15.8]`, `Z = 16.8 .. 36.4 m`!)
    # Overhangs West beyond the East shaft (X = +0.8) by >16 m total width (10+ m clear open plaza beneath!)
    b.chamfer_box((0.0, -0.2, 26.6), (31.6, 22.4, 19.6), cut=0.65, mat="cdi2_lab_ceramic_white", bucket="mega")
    # Crisp cobalt-blue structural fascia frame outlining the cantilevered science block!
    b.chamfer_box((0.0, -0.2, 17.05), (32.2, 23.0, 0.90), cut=0.32, mat="cdi2_lab_cobalt_accent", bucket="monolith")
    b.chamfer_box((0.0, -0.2, 36.15), (32.2, 23.0, 0.90), cut=0.32, mat="cdi2_lab_cobalt_accent", bucket="monolith")
    # Illuminated coffered underside belly soffit of the cantilevered volume (looks AMAZING looking up from plaza!)
    for bx in (-12.5, -8.5, -4.5, -0.5):
        b.box((bx, -0.2, 16.52), (3.2, 20.6, 0.14), "cdi_slate_titanium", bucket="plate")
        b.box((bx, -0.2, 16.42), (0.14, 19.4, 0.08), "cdi_emi_cyan", bucket="raw")
    # Twin dramatic diagonal V-shaped white titanium structural mega-struts bracing the 10 m cantilever!
    for sy in (-7.6, +7.6):
        b.beam((+1.2, sy, 4.2), (-10.8, sy, 16.8), 1.05, 1.25, "cdi2_lab_ceramic_white", bucket="monolith")
        b.beam((+1.2, sy, 4.2), (-4.2, sy, 16.8), 0.78, 0.92, "cdi_slate_titanium", bucket="struct")
        b.box((-10.8, sy, 16.6), (1.8, 1.8, 0.72), "cdi2_lab_cobalt_accent", bucket="struct")

    # Crisp opaque panoramic horizontal science-lab louver ribbons & aerodynamic ceramic-titanium panel bays (ZERO glass!)
    for fz in (19.6, 24.4, 29.2, 33.6):
        b.box((0.0, -11.42, fz), (29.2, 0.18, 2.55), "cdi_dark_recess", bucket="plate")
        b.box((0.0, +11.02, fz), (29.2, 0.18, 2.55), "cdi_dark_recess", bucket="plate")
        b.box((-15.82, -0.2, fz), (0.18, 19.6, 2.55), "cdi_dark_recess", bucket="plate")
        b.box((+15.82, -0.2, fz), (0.18, 19.6, 2.55), "cdi_dark_recess", bucket="plate")
        # Deep aerodynamic cantilevered sun-shelf louvre ribbons
        b.chamfer_box((0.0, -11.75, fz + 1.48), (31.8, 0.85, 0.24), cut=0.06, mat="cdi_pearl_titanium", bucket="struct")
        b.box((0.0, -11.55, fz - 1.38), (28.8, 0.08, 0.06), "cdi_emi_cyan", bucket="raw")
    # Vertical aerodynamic ceramic aero-fins & external laboratory cooling banks!
    for fx in (-14.2, -6.2, +1.8, +9.8):
        b.include_part(mkf.build_mkf_ceramic_aero_fin_4m, loc=(fx, -11.6, 18.0), scale=(1.2, 1.2, 4.2))
    b.include_part(mkh.build_mkh_facade_cooling_fin_bank_4m, loc=(-16.1, -4.5, 22.0), rot_deg=(0.0, 0.0, -90.0), scale=1.45)
    b.include_part(mkh.build_mkh_facade_cooling_fin_bank_4m, loc=(-16.1, +4.5, 22.0), rot_deg=(0.0, 0.0, -90.0), scale=1.45)

    # Upper East Observatory & Instrumentation Penthouse (`Z = 36.4 .. 42.2 m`)
    b.chamfer_box((+7.6, +1.2, 39.3), (14.4, 17.6, 5.8), cut=0.45, mat="cdi2_lab_ceramic_white", bucket="mega")
    b.box((+7.6, -7.65, 39.4), (11.6, 0.14, 3.2), "cdi_dark_recess", bucket="plate")
    b.chamfer_box((+7.6, +1.2, 42.35), (15.6, 18.8, 0.56), cut=0.18, mat="cdi2_lab_cobalt_accent", bucket="monolith")
    # Rooftop telemetry dish arrays, 8 m aerospace sensor mast & solar banks (pushing total height to ~44–49m!)
    b.include_part(mk.build_mk_comms_dish_assembly, loc=(-10.8, -4.2, 36.55), rot_deg=(0.0, 0.0, -28.0), scale=1.65)
    b.include_part(mk.build_mk_comms_dish_assembly, loc=(-4.4,  +3.8, 36.55), rot_deg=(0.0, 0.0, +24.0), scale=1.45)
    b.include_part(mk.build_mk_comms_dish_assembly, loc=(+11.2, +5.2, 42.60), rot_deg=(0.0, 0.0, -14.0), scale=1.35)
    b.include_part(mkh.build_mkh_rooftop_sensor_mast_8m, loc=(+4.4, -2.2, 42.55), scale=1.0)
    b.include_part(mkh.build_mkh_rooftop_solar_bank_4m, loc=(-10.6, +5.6, 36.55), scale=1.35)
    b.include_part(mkh.build_mkh_rooftop_solar_bank_4m, loc=(-3.2,  -5.6, 36.55), scale=1.35)

    # Wave 6C Tier-3 High-Tech Aerospace Lab Pass (portal hardware, holo lens, cooling fin manifolds & East core corner relief!)
    cdi.add_tier3_stratified_building_dress(
        b, W=32.0, D=28.0, H=44.0, wealth_tier="mid_tier",
        palette_overrides={"hull": "cdi2_lab_ceramic_white", "frame": "cdi_slate_titanium", "accent": "cdi2_lab_cobalt_accent"},
        portals=[(+8.2, -11.0, 0.0, 5.0, 4.2)],
        holo_emitters=[(+8.2, -5.6, 0.03, 0.28)],
        corner_relief=False,  # Asymmetric East shaft — apply clean relief directly on East/North core walls below!
        mfd_tile="reactor_core",
    )
    ad = cdi.make_cdi_t3_adapter(b, palette_overrides={"hull": "cdi2_lab_ceramic_white", "accent": "cdi2_lab_cobalt_accent"})
    for ly in (-4.5, +4.5):
        t3.add_cooling_fin_heatsink_block(
            ad, center=(+15.74, ly, 3.2), width=0.82, depth=0.11, height=0.44, fin_count=12,
            rot=(0.0, 0.0, math.pi * 0.5), fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
        )
    t3.add_angled_louver_vent_grille(
        ad, center=(+8.2, +13.24, 3.4), width=1.15, height=0.48, depth=0.068, blade_count=7, angle_deg=26.0,
        rot=(0.0, 0.0, math.pi), frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="chrome",
    )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_slate_titanium")


# ---------------------------------------------------------------------------
# 5. `cdi2_artdeco_residential_crescent_32m` (32×24×40m, Mid/Upscale Residential)
# ---------------------------------------------------------------------------
def build_cdi2_artdeco_residential_crescent_32m(b: CityDiversityBuilderW2) -> None:
    """Sweeping curved crescent-arc apartment building with vertical warm limestone fins, recessed
    champagne-gold Juliet balconies, setback penthouse crown & open curved portico lobby."""
    b.add_foundation_skirt(32.0, 24.0, mat="cdi_terrazzo_dark", batter=0.45)
    b.box((0.0, 0.0, -0.16), (32.0, 24.0, 0.32), "cdi_terrazzo_light", bucket="monolith")

    # Crescent Geometry: Sweeping convex/concave graceful crescent arc centered at (0, +13.5), R_outer = 23.0 m!
    # Arc sweeps theta from -128 deg to -52 deg (spanning X ~ -15.6..+15.6 m, front belly around Y = -9.5 m!)
    arc_cy = +13.5
    r_front = 23.2
    r_back = 12.2

    def _add_crescent_tier(
        z0: float, z1: float, ang_span_deg: float, r_out: float, r_in: float, n_bays: int,
        *, open_ground_portico: bool = False,
    ) -> None:
        h = z1 - z0
        zc = 0.5 * (z0 + z1)
        a_start = math.radians(-90.0 - ang_span_deg * 0.5)
        a_end = math.radians(-90.0 + ang_span_deg * 0.5)
        da = (a_end - a_start) / n_bays
        n_fl = max(1, int(round(h / 4.0)))
        fl_h = h / n_fl

        for bi in range(n_bays):
            a0 = a_start + bi * da
            a1 = a0 + da
            am = 0.5 * (a0 + a1)
            bay_w_out = abs(da) * r_out + 0.16
            bay_d = r_out - r_in
            r_mid = 0.5 * (r_out + r_in)
            cx = math.cos(am) * r_mid
            cy = arc_cy + math.sin(am) * r_mid
            rot_z = am + math.pi * 0.5

            # Leave central 2 bays open on ground floor for the sweeping curved portico lobby!
            is_center_bay = open_ground_portico and (abs(bi - (n_bays - 1) * 0.5) < 1.1)
            if is_center_bay:
                # Only rear core behind lobby (Y > -2.0), leaving grand curved lobby completely open!
                r_rear_mid = r_in + bay_d * 0.24
                b.box((math.cos(am) * r_rear_mid, arc_cy + math.sin(am) * r_rear_mid, zc),
                      (bay_w_out * 0.84, bay_d * 0.48, h), "cdi2_travertine_fluted", bucket="monolith", rot=(0.0, 0.0, rot_z))
            else:
                # Curved solid travertine/limestone residential bay mass
                b.box((cx, cy, zc), (bay_w_out * 0.94, bay_d, h), "cdi_pearl_limestone", bucket="mega", rot=(0.0, 0.0, rot_z))
                # Recessed 100% opaque dark shadow window pockets & ornate champagne-gold Juliet balconies per floor (ZERO glass!)
                for fi in range(n_fl):
                    fz = z0 + fi * fl_h
                    r_gl = r_out + 0.04
                    gx = math.cos(am) * r_gl
                    gy = arc_cy + math.sin(am) * r_gl
                    b.box((gx, gy, fz + fl_h * 0.52), (bay_w_out * 0.64, 0.14, fl_h - 0.95),
                          "cdi_dark_recess", bucket="plate", rot=(0.0, 0.0, rot_z))
                    # Recessed champagne-gold Art Deco Juliet balcony deck + chevron filigree railing!
                    r_bal = r_out + 0.42
                    bx = math.cos(am) * r_bal
                    by = arc_cy + math.sin(am) * r_bal
                    b.chamfer_box((bx, by, fz + 0.14), (bay_w_out * 0.72, 0.88, 0.24),
                                  cut=0.04, mat="cdi_ivory_trim", bucket="struct", rot=(0.0, 0.0, rot_z))
                    b.box((bx, by, fz + 1.18), (bay_w_out * 0.68, 0.09, 0.07),
                          "cdi2_champagne_gold", bucket="mech", rot=(0.0, 0.0, rot_z))
                    # Art Deco vertical & chevron sunburst champagne-gold balustrade bars
                    for jx in (-0.24, 0.0, +0.24):
                        ox = bx + math.cos(rot_z) * (jx * bay_w_out)
                        oy = by + math.sin(rot_z) * (jx * bay_w_out)
                        b.box((ox, oy, fz + 0.68), (0.06, 0.06, 0.96), "cdi2_champagne_gold", bucket="fine", rot=(0.0, 0.0, rot_z))
                    b.box((bx, by, fz + 0.68), (bay_w_out * 0.54, 0.05, 0.07), "cdi2_champagne_gold", bucket="fine", rot=(0.0, 0.0, rot_z))
                    b.box((bx, by, fz + fl_h - 0.18), (bay_w_out * 0.58, 0.06, 0.05), "cdi2_emi_gold", bucket="raw", rot=(0.0, 0.0, rot_z))

        # Towering vertical sculpted warm limestone Art Deco fins dividing every crescent bay!
        for fi in range(n_bays + 1):
            af = a_start + fi * da
            rot_f = af + math.pi * 0.5
            fx = math.cos(af) * (r_out + 0.52)
            fy = arc_cy + math.sin(af) * (r_out + 0.52)
            b.chamfer_box((fx, fy, zc + 0.45), (0.56, 1.38, h + 1.1), cut=0.09, mat="cdi2_travertine_fluted", bucket="monolith", rot=(0.0, 0.0, rot_f))
            # Champagne-gold flute rib inlaid down the outer nose of every vertical limestone fin!
            nx = math.cos(af) * (r_out + 1.16)
            ny = arc_cy + math.sin(af) * (r_out + 1.16)
            b.box((nx, ny, zc + 0.55), (0.14, 0.18, h + 0.95), "cdi2_champagne_gold", bucket="mech", rot=(0.0, 0.0, rot_f))
            # Glowing gold vertical Art Deco finial cap atop each fin!
            b.chamfer_box((nx, ny, z1 + 0.95), (0.34, 0.44, 0.92), cut=0.06, mat="cdi2_champagne_gold", bucket="struct", rot=(0.0, 0.0, rot_f))
            b.box((nx, ny, z1 + 0.62), (0.12, 0.12, 0.65), "cdi2_emi_gold", bucket="raw", rot=(0.0, 0.0, rot_f))

        # Sweeping curved limestone cornice stringcourse capping the tier
        for bi in range(n_bays):
            am = a_start + (bi + 0.5) * da
            bay_w_out = abs(da) * (r_out + 0.55) + 0.25
            b.chamfer_box((math.cos(am) * (r_out + 0.25), arc_cy + math.sin(am) * (r_out + 0.25), z1 + 0.18),
                          (bay_w_out, 1.85, 0.52), cut=0.08, mat="cdi_ivory_trim", bucket="monolith", rot=(0.0, 0.0, am + math.pi * 0.5))

    # Tier 1: Ground Portico & Lower Crescent Body (`Z = 0.0 .. 24.0 m`, 10 sweeping arc bays!)
    _add_crescent_tier(0.0, 5.6, 82.0, r_front, r_back, 10, open_ground_portico=True)
    _add_crescent_tier(5.6, 25.6, 82.0, r_front, r_back, 10, open_ground_portico=False)
    # Tier 2: First Classic Art Deco Setback (`Z = 25.6 .. 33.6 m`, 6 central crescent bays!)
    _add_crescent_tier(25.6, 33.6, 52.0, r_front - 1.8, r_back + 0.6, 6, open_ground_portico=False)
    # Tier 3: Iconic Crown Penthouse & Sunburst Finials (`Z = 33.6 .. 39.6 m`, 4 crescent bays!)
    _add_crescent_tier(33.6, 39.6, 32.0, r_front - 3.6, r_back + 1.4, 4, open_ground_portico=False)
    # Art Deco sculpted stepped gold lantern spire crown at apex (`Z = 39.6 .. 41.2 m`)
    b.chamfer_box((0.0, -3.2, 40.2), (6.4, 4.2, 1.4), cut=0.18, mat="cdi2_champagne_gold", bucket="struct")
    b.box((0.0, -5.35, 40.3), (5.2, 0.14, 0.85), "cdi2_emi_gold", bucket="raw")

    # OPEN CURVED PORTICO LOBBY (`Z = 0.0 .. 5.6 m`) — Sweeping champagne-gold cantilevered marquee & marble foyer!
    for mi in range(5):
        am = math.radians(-104.0 + mi * 7.0)
        mx = math.cos(am) * (r_front + 1.8)
        my = arc_cy + math.sin(am) * (r_front + 1.8)
        b.chamfer_box((mx, my, 5.15), (3.1, 3.6, 0.56), cut=0.08, mat="cdi2_champagne_gold", bucket="struct", rot=(0.0, 0.0, am + math.pi * 0.5))
        b.box((mx, my, 4.86), (2.9, 3.2, 0.06), "cdi_cedar_soffit", bucket="raw", rot=(0.0, 0.0, am + math.pi * 0.5))
    b.add_backed_sign((0.0, -11.95, 5.45), 4.4, 0.72, atlas="signage", region="hydro_dome_a",
                      facing="-Y", frame_mat="cdi2_champagne_gold", emi_mat="cdi2_emi_gold")
    # Furnished luxury curved portico marble foyer visible directly from street!
    b.box((0.0, -6.2, 0.016), (9.2, 8.2, 0.03), "cdi2_marble_veined", bucket="raw")
    b.include_part(mkl.build_mkl_curved_reception_counter_4m, loc=(0.0, -4.4, 0.0), scale=0.95)
    b.include_part(mkl.build_mkl_lounge_sofa_curved, loc=(-3.4, -7.2, 0.0), rot_deg=(0.0, 0.0, 32.0), scale=0.86,
                   mat_remap={"mkl_fabric_cream": "cdi2_velvet_burgundy", "mkl_fabric_slate": "cdi2_velvet_burgundy"})
    b.include_part(mkl.build_mkl_potted_palm_planter, loc=(+3.8, -7.4, 0.0), scale=0.98)
    b.include_part(mkl.build_mkl_ring_chandelier_4m, loc=(0.0, -7.0, 5.10), scale=0.85)

    # Wave 6C Tier-3 Upscale Art-Deco Crescent Pass (champagne-gold portico hardware, medallions & rear relief!)
    cdi.add_tier3_stratified_building_dress(
        b, W=32.0, D=24.0, H=40.0, wealth_tier="upscale",
        palette_overrides={"hull": "cdi_ivory_trim", "frame": "cdi2_champagne_gold", "accent": "cdi2_champagne_gold", "emi_warm": "cdi2_emi_gold"},
        portals=[(0.0, -9.2, 0.0, 5.2, 4.4)],
        column_bases=[(-3.8, -9.6, 0.0), (+3.8, -9.6, 0.0)],
        corner_relief=False,  # Curved crescent footprint — attach discreet rear & flank architectural relief below!
        mfd_tile="nav_starchart",
    )
    ad = cdi.make_cdi_t3_adapter(b, palette_overrides={"accent": "cdi2_champagne_gold", "emi_warm": "cdi2_emi_gold"})
    for rx in (-6.0, +6.0):
        t3.add_angled_louver_vent_grille(
            ad, center=(rx, +1.8, 3.2), width=0.96, height=0.40, depth=0.064, blade_count=7, angle_deg=24.0,
            rot=(0.0, 0.0, math.pi), frame_mat="accent", blade_mat="gunmetal", plenum_mat="dark", bolt_mat="chrome",
        )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi2_champagne_gold")


# ---------------------------------------------------------------------------
# 6. `cdi2_weathered_foundry_brewery_32m` (32×26×28m, Hard-Sci-Fi Thermal-Foundry & Synth-Taproom)
# ---------------------------------------------------------------------------
def build_cdi2_weathered_foundry_brewery_32m(b: CityDiversityBuilderW2) -> None:
    """Grounded Hard-Sci-Fi Industrial Thermal-Foundry & Synth-Taproom Loft (32×26×28 m —
    ZERO red brick, ZERO wooden water tower, ZERO Victorian arched windows!): cast brutalist
    gunmetal concrete & sloped weathered steel bulkhead exo-ribs, recessed beveled octagonal
    armored industrial clerestory glazing with molten-orange forge/taproom glow inside, pressurized
    spherical & cylindrical cryo-fermentation / thermal-coolant tanks on heavy welded steel cradle
    frames, twin angled armored exhaust heat-exchanger stacks with cooling louver fins, heavy
    blast-hooded loading bay (`5.4 × 4.0 m`) & warm illuminated synth-taproom entry (`4.8 × 3.8 m`)."""
    b.add_foundation_skirt(32.0, 26.0, mat="cdi2_foundry_concrete", batter=0.50)

    # Worn industrial poured concrete ground floor (Z = 0.0 m)
    b.box((0.0, 0.0, -0.16), (32.0, 26.0, 0.32), "cdi_worn_concrete_floor", bucket="monolith")

    # CAST BRUTALIST GUNMETAL CONCRETE & SLOPED WEATHERED STEEL BULKHEAD SHELL (`32 × 26 × 16.0 m`)
    # Rear solid thermal-foundry chamber core (Y in [+3.8 .. +12.6], full width 31.2 m)
    b.box((0.0, +8.2, 8.0), (31.2, 8.8, 16.0), "cdi2_foundry_concrete", bucket="mega")
    b.box((0.0, +2.0, 8.0), (31.2, 4.2, 16.0), "cdi2_foundry_hull_steel", bucket="mega")
    # Front upper armored steel bulkhead wall above open taproom & loading bays (`Z = 4.8 .. 16.0 m`)
    b.box((0.0, -12.25, 10.4), (31.2, 1.15, 11.2), "cdi2_foundry_hull_steel", bucket="mega")
    # Flanking East & West cast brutalist concrete & armored bulkhead walls (`X = ±15.2 m`)
    for sx in (-1.0, 1.0):
        b.box((sx * 15.25, -4.4, 8.0), (0.95, 17.2, 16.0), "cdi2_foundry_concrete", bucket="monolith")
        # Battered armored corner blast-skirts anchoring the 4 industrial corners
        b.chamfer_box((sx * 15.55, -12.65, 2.2), (1.75, 1.85, 4.4), cut=0.35, mat="cdi2_foundry_concrete", bucket="monolith")
        b.chamfer_box((sx * 15.55, +12.55, 2.2), (1.75, 1.85, 4.4), cut=0.35, mat="cdi2_foundry_concrete", bucket="monolith")
    # Central brutalist concrete blast-divider pier between West Synth-Taproom & East Loading Bay (`X = 0.0 m`)
    b.box((0.0, -8.4, 2.4), (1.30, 9.2, 4.8), "cdi2_foundry_concrete", bucket="monolith")

    # 6 MASSIVE SLOPED WEATHERED STEEL BULKHEAD EXO-RIBS marching rhythmically across front & flanks!
    rib_prof_y = [
        (-12.20, 0.0), (-13.68, 0.0), (-13.68, 2.4), (-13.10, 5.2),
        (-13.42, 11.8), (-12.55, 16.25), (-11.30, 16.25), (-12.20, 15.2),
    ]
    for rx in (-15.3, -10.1, -3.3, +3.3, +10.1, +15.3):
        b.extrude_poly(rib_prof_y, 0.88, axis="X", center=(rx, 0.0, 0.0), mat="cdi2_foundry_hull_steel", bucket="monolith")
        b.extrude_poly(rib_prof_y, 0.34, axis="X", center=(rx, -0.14, 0.0), mat="cdi_gunmetal_diagrid", bucket="struct")
        # Bolted concrete anchor shoe & burnished copper thermal riser running up each bulkhead rib!
        b.chamfer_box((rx, -13.45, 0.70), (1.28, 1.15, 1.40), cut=0.14, mat="cdi2_foundry_concrete", bucket="struct")
        if abs(rx) > 4.0:
            b.tube((rx + (0.52 if rx < 0 else -0.52), -13.02, 5.4),
                   (rx + (0.52 if rx < 0 else -0.52), -12.75, 15.4), 0.12, "cdi2_copper_vat", segs=12, bucket="smooth")
    # Matching sloped armored flank bulkhead ribs along East & West walls
    for sx in (-1.0, 1.0):
        flank_prof = [
            (sx * 15.20, 0.0), (sx * 16.38, 0.0), (sx * 16.38, 2.4), (sx * 15.95, 5.2),
            (sx * 16.18, 11.8), (sx * 15.45, 16.25), (sx * 14.55, 16.25), (sx * 15.20, 15.2),
        ]
        if sx < 0.0:
            flank_prof = list(reversed(flank_prof))
        for ry in (-11.4, -5.2, +1.2, +7.6, +12.0):
            # Extrude along Y -> pts are (x, z)
            b.extrude_poly(flank_prof, 0.82, axis="Y", center=(0.0, ry, 0.0), mat="cdi2_foundry_hull_steel", bucket="monolith")

    # Heavy cast-concrete mid transfer fascia (`Z = 4.85 m`) & beveled armored roof deck fascia (`Z = 15.85 m`)
    b.chamfer_box((0.0, -12.85, 4.90), (32.4, 1.25, 0.68), cut=0.10, mat="cdi2_foundry_concrete", bucket="monolith")
    b.chamfer_box((0.0, 0.0, 15.90), (32.8, 26.8, 0.96), cut=0.18, mat="cdi_gunmetal_diagrid", bucket="mega")
    b.box((0.0, -13.45, 15.88), (30.8, 0.12, 0.14), "mk_hazard_yellow", bucket="plate")

    # 5 RECESSED BEVELED OCTAGONAL ARMORED INDUSTRIAL CLERESTORY BAYS WITH WARM ORANGE FORGE GLOW (ZERO glass!)
    for wx in (-12.7, -6.7, 0.0, +6.7, +12.7):
        b.add_beveled_foundry_window(
            (wx, -12.86, 10.25), width=4.3, height=6.4, depth=0.74, facing="-Y", n_cols=3,
            frame_mat="cdi_gunmetal_diagrid", hood_mat="cdi2_foundry_hull_steel",
            glass_mat=None, glow_mat="cdi2_foundry_forge_glow",
        )
    for sx, face in ((-1.0, "-X"), (+1.0, "+X")):
        for wy in (-8.3, -2.0, +4.4, +9.8):
            b.add_beveled_foundry_window(
                (sx * 15.76, wy, 10.25), width=4.1, height=6.2, depth=0.68, facing=face, n_cols=3,
                frame_mat="cdi_gunmetal_diagrid", hood_mat="cdi2_foundry_hull_steel",
                glass_mat=None, glow_mat="cdi2_foundry_forge_glow",
            )

    # OPEN STREET-LEVEL SYNTH-TAPROOM ENTRY (WEST: `-6.8`, `4.8 × 3.8 m`) & BLAST-HOODED LOADING BAY (EAST: `+7.2`, `5.4 × 4.0 m`)!
    b.add_wall_with_openings(
        (-7.6, -12.68, 0.0), 14.4, 4.75, thick=0.44, facing="-Y",
        openings=[
            {"pos": -4.6, "w": 3.0, "z0": 0.90, "z1": 3.85, "kind": "window", "mullions": 2},
            {"pos": +0.8, "w": 4.8, "z0": 0.0,  "z1": 3.80, "kind": "door"},
        ],
        wall_mat="cdi2_foundry_concrete", frame_mat="cdi_gunmetal_diagrid", glass_mat=None, emi_mat="cdi2_foundry_forge_glow",
    )
    b.add_wall_with_openings(
        (+7.6, -12.68, 0.0), 14.4, 4.75, thick=0.44, facing="-Y",
        openings=[
            {"pos": -0.4, "w": 5.4, "z0": 0.0,  "z1": 4.00, "kind": "door"},
            {"pos": +4.8, "w": 2.6, "z0": 0.95, "z1": 3.85, "kind": "window", "mullions": 1},
        ],
        wall_mat="cdi2_foundry_concrete", frame_mat="cdi_gunmetal_diagrid", glass_mat=None, emi_mat="cdi_emi_amber",
    )

    # West Warm Illuminated Synth-Taproom Cantilevered Armor Canopy (`X = -6.8`)
    tap_hood = [(-12.60, 4.80), (-14.55, 4.35), (-14.55, 3.92), (-12.60, 3.92)]
    b.extrude_poly(tap_hood, 6.2, axis="X", center=(-6.8, 0.0, 0.0), mat="cdi2_foundry_hull_steel", bucket="struct")
    b.box((-6.8, -14.58, 4.12), (5.8, 0.08, 0.14), "cdi2_foundry_forge_glow", bucket="raw")
    b.box((-6.8, -13.65, 3.88), (5.2, 0.20, 0.08), "cdi_emi_amber", bucket="raw")
    b.add_backed_sign((-6.8, -14.66, 4.82), 4.4, 0.76, atlas="signage", region="deep_core_bore",
                      facing="-Y", frame_mat="cdi_gunmetal_diagrid", emi_mat="cdi2_foundry_forge_glow")

    # East Heavy Sloped Blast-Hooded Loading Bay Canopy (`X = +7.2`, `5.4 × 4.0 m` open bay!)
    bay_hood = [(-12.55, 5.25), (-15.05, 4.65), (-15.05, 4.05), (-13.65, 4.05), (-12.55, 4.25)]
    b.extrude_poly(bay_hood, 7.2, axis="X", center=(+7.2, 0.0, 0.0), mat="cdi_gunmetal_diagrid", bucket="monolith")
    for sx in (-3.3, +3.3):
        b.beam((+7.2 + sx, -12.70, 2.35), (+7.2 + sx, -14.65, 4.15), 0.24, 0.28, "cdi_slate_titanium", bucket="struct")
    b.box((+7.2, -15.08, 4.32), (6.8, 0.08, 0.18), "mk_hazard_yellow", bucket="plate")
    b.box((+7.2, -13.90, 4.02), (5.6, 0.18, 0.08), "cdi_emi_amber", bucket="raw")
    b.cylinder((+7.2, -13.10, 4.26), 0.34, 5.8, "cdi_slate_titanium", segs=14, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.add_backed_sign((+7.2, -15.16, 4.92), 4.4, 0.76, atlas="signage", region="hangar_bay_01",
                      facing="-Y", frame_mat="cdi_gunmetal_diagrid", emi_mat="cdi_emi_amber")
    # Exterior heat-exchanger fin bank & heavy triple-pipe conduit elbow on ground flanks
    b.include_part(mkh.build_mkh_facade_cooling_fin_bank_4m, loc=(-16.1, -6.2, 1.2), rot_deg=(0.0, 0.0, -90.0), scale=1.05)
    b.include_part(mkh.build_mkh_facade_cooling_fin_bank_4m, loc=(+16.1, -6.2, 1.2), rot_deg=(0.0, 0.0, +90.0), scale=1.05)

    # FURNISHED SYNTH-TAPROOM INTERIOR (West: pressurized copper & cryo-alloy fermentation kettles, bar & booths!)
    for kx in (-12.4, -9.8):
        b.cylinder((kx, -5.6, 1.85), 1.05, 3.1, "cdi2_copper_vat", segs=18, bucket="smooth")
        b.sphere((kx, -5.6, 3.40), 1.05, "cdi2_copper_vat", u_segs=18, v_segs=10, bucket="smooth")
        b.ring((kx, -5.6, 1.85), 1.14, 1.00, 0.22, "cdi_gunmetal_diagrid", segs=18, bucket="mech")
        b.tube((kx, -5.6, 4.35), (kx, -5.6, 4.95), 0.18, "cdi2_cryo_tank_white", segs=12, bucket="smooth")
        b.ring((kx, -5.6, 0.40), 1.12, 0.96, 0.16, "cdi_gunmetal_diagrid", segs=18, bucket="mech")
    b.include_part(mkf.build_mkf_cantina_bar_module_4m, loc=(-5.8, -6.4, 0.0), scale=1.0)
    b.include_part(mkf.build_mkf_padded_booth_table_4m, loc=(-11.6, -9.8, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=0.92)
    b.include_part(mk.build_mk_pendant_cage_lamp, loc=(-6.8, -8.8, 4.55), scale=1.05)

    # FURNISHED BLAST-HOODED LOADING BAY INTERIOR (East: cargo clusters, pallet, synth-kegs & gantry!)
    b.include_part(mkf.build_mkf_strapped_cargo_cluster, loc=(+11.2, -6.2, 0.0), scale=1.05)
    b.include_part(mkh.build_mkh_ordnance_loader_pallet, loc=(+4.4, -6.4, 0.0), scale=0.95)
    b.include_part(mk.build_mk_gantry_trolley_hoist, loc=(+7.2, -8.4, 4.45), scale=0.85)
    for bx in (+9.2, +10.2, +11.2):
        b.cylinder((bx, -9.8, 0.56), 0.34, 1.12, "cdi2_copper_vat", segs=12, bucket="smooth")
        b.ring((bx, -9.8, 0.84), 0.36, 0.32, 0.12, "cdi2_cryo_tank_white", segs=12, bucket="fine")

    # STEPPED ARMORED THERMAL-CLERESTORY ROOF DECK MONITOR (`Z = 16.2 .. 18.6 m` — NO gabled brick roof!)
    b.box((0.0, 0.0, 16.32), (31.6, 25.6, 0.38), "cdi2_foundry_concrete", bucket="monolith")
    # Sloped beveled armored thermal monitor ridge running down center-rear roof
    mon_pts = [(-3.8, 16.4), (-2.6, 18.5), (+2.6, 18.5), (+3.8, 16.4)]
    b.extrude_poly(mon_pts, 18.0, axis="X", center=(+1.5, -1.5, 0.0), mat="cdi2_foundry_hull_steel", bucket="monolith")
    b.box((+1.5, -4.65, 17.45), (15.6, 0.12, 0.75), "cdi2_foundry_forge_glow", bucket="raw", rot=(math.radians(-28.0), 0.0, 0.0))
    for rx in (-6.0, -2.2, +1.5, +5.2, +9.0):
        b.extrude_poly([(-4.0, 16.35), (-2.75, 18.68), (+2.75, 18.68), (+4.0, 16.35)], 0.36, axis="X",
                       center=(rx, -1.5, 0.0), mat="cdi_gunmetal_diagrid", bucket="struct")

    # ROOFTOP HERO #1: PRESSURIZED SPHERICAL & CYLINDRICAL CRYO-FERMENTATION / THERMAL-COOLANT TANKS
    # ON HEAVY WELDED STEEL CRADLE FRAMES (West & Center-West Roof, `Z = 16.4 .. 24.8 m` — ZERO WOODEN WATER TOWER!)
    sphere_xs = (-11.4, -4.8)
    sphere_y = -4.6
    sphere_z = 21.45
    sphere_r = 2.65
    # Heavy welded structural steel cradle frame supporting BOTH twin cryo-spheres!
    b.chamfer_box((-8.1, sphere_y, 16.65), (13.4, 6.4, 0.56), cut=0.14, mat="cdi2_foundry_concrete", bucket="monolith")
    for sx_t in sphere_xs:
        # 4 heavy angled welded steel cradle leg struts rising from plinth to equatorial support collar!
        for ang_deg in (45, 135, 225, 315):
            a = math.radians(ang_deg)
            p_lo = (sx_t + math.cos(a) * 2.85, sphere_y + math.sin(a) * 2.85, 16.85)
            p_hi = (sx_t + math.cos(a) * 2.60, sphere_y + math.sin(a) * 2.60, sphere_z - 0.15)
            b.beam(p_lo, p_hi, 0.34, 0.38, "cdi_gunmetal_diagrid", bucket="struct")
        # Diagonal welded cradle X-braces along front & rear of each sphere frame
        for sy_b in (-2.05, +2.05):
            b.beam((sx_t - 2.0, sphere_y + sy_b, 17.0), (sx_t + 2.0, sphere_y + sy_b, 20.4), 0.18, 0.18, "cdi_slate_titanium", bucket="mech")
            b.beam((sx_t + 2.0, sphere_y + sy_b, 17.0), (sx_t - 2.0, sphere_y + sy_b, 20.4), 0.18, 0.18, "cdi_slate_titanium", bucket="mech")
        # Pressurized smooth off-white cryo-alloy spherical vessel + heavy equatorial bolted flange & copper band!
        b.sphere((sx_t, sphere_y, sphere_z), sphere_r, "cdi2_cryo_tank_white", u_segs=28, v_segs=18, bucket="smooth")
        b.ring((sx_t, sphere_y, sphere_z), sphere_r + 0.24, sphere_r - 0.04, 0.32, "cdi_gunmetal_diagrid", segs=28, bucket="struct")
        b.ring((sx_t, sphere_y, sphere_z + 0.82), sphere_r - 0.08, sphere_r - 0.24, 0.26, "cdi2_copper_vat", segs=28, bucket="mech")
        b.ring((sx_t, sphere_y, sphere_z - 0.82), sphere_r - 0.08, sphere_r - 0.24, 0.16, "cdi_emi_cyan" if sx_t < -8.0 else "cdi_emi_amber", segs=28, bucket="raw")
        # Top pressure relief manifold dome & vertical insulated downcomer coolant pipe into foundry roof!
        b.cylinder((sx_t, sphere_y, sphere_z + sphere_r + 0.22), 0.56, 0.52, "cdi_gunmetal_diagrid", segs=16, bucket="struct")
        b.cylinder((sx_t, sphere_y, 18.4), 0.48, 3.6, "cdi2_copper_vat", segs=16, bucket="smooth")
    # Overhead welded inspection catwalk & thick pressurized crossover manifold tying the twin cryo-spheres!
    b.box((-8.1, sphere_y - 2.65, 20.15), (12.8, 1.15, 0.14), "cdi_steel_grate", bucket="plate")
    b.box((-8.1, sphere_y - 3.20, 21.15), (12.8, 0.08, 0.08), "mk_hazard_yellow", bucket="mech")
    b.tube((-11.4, sphere_y, sphere_z + sphere_r + 0.45), (-4.8, sphere_y, sphere_z + sphere_r + 0.45), 0.24, "cdi2_copper_vat", segs=14, bucket="smooth")
    b.tube((-4.8, sphere_y, sphere_z + sphere_r + 0.45), (+2.2, sphere_y, 18.6), 0.22, "cdi_slate_titanium", segs=14, bucket="smooth")

    # Massive Horizontal Pressurized Cylindrical Cryo-Fermentation Tank on Welded Steel Cradles (North-West Roof!)
    cyl_cx, cyl_cy, cyl_cz = -8.0, +5.4, 20.2
    b.cylinder((cyl_cx, cyl_cy, cyl_cz), 2.10, 10.6, "cdi2_cryo_tank_white", segs=24, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    for ex in (-5.3, +5.3):
        b.sphere((cyl_cx + ex, cyl_cy, cyl_cz), 2.10, "cdi2_cryo_tank_white", u_segs=22, v_segs=14, bucket="smooth")
    for sx_cr in (-3.6, 0.0, +3.6):
        b.chamfer_box((cyl_cx + sx_cr, cyl_cy, 17.55), (0.68, 4.45, 2.45), cut=0.14, mat="cdi_gunmetal_diagrid", bucket="struct")
        b.ring((cyl_cx + sx_cr, cyl_cy, cyl_cz), 2.24, 2.06, 0.26, "cdi2_copper_vat", segs=24, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    # Cross-kitbashed rooftop cryo-sphere cluster & thermal radiator fin bank on center deck
    b.include_part(mk.build_mk_cryo_sphere_cluster, loc=(+1.6, +6.2, 16.50), scale=1.18)
    b.include_part(mk.build_mk_radiator_fin_bank, loc=(+1.2, -8.8, 16.50), scale=1.22)

    # ROOFTOP HERO #2: ANGLED TWIN ARMORED EXHAUST HEAT-EXCHANGER STACKS WITH LOUVER FINS (East Roof -> Z = 28.0 m!)
    b.add_armored_exhaust_stack(
        (+9.4, -4.4, 16.4), (+11.0, -3.8, 28.0),
        r_bot=2.05, r_top=1.35,
        shell_mat="cdi2_foundry_hull_steel", trim_mat="cdi_gunmetal_diagrid",
        fin_mat="cdi_slate_titanium", glow_mat="cdi2_foundry_forge_glow",
    )
    b.add_armored_exhaust_stack(
        (+12.2, +3.6, 16.4), (+13.6, +4.2, 25.8),
        r_bot=1.85, r_top=1.22,
        shell_mat="cdi2_foundry_hull_steel", trim_mat="cdi_gunmetal_diagrid",
        fin_mat="cdi_slate_titanium", glow_mat="cdi2_foundry_forge_glow",
    )
    # Heavy welded cross-bridge exhaust manifold & catwalk tying the twin angled heat-exchanger stacks together!
    b.tube((+10.2, -4.1, 21.8), (+12.8, +3.9, 21.4), 0.55, "cdi_gunmetal_diagrid", segs=14, bucket="smooth")
    b.beam((+10.2, -4.1, 20.6), (+12.8, +3.9, 20.6), 1.15, 0.16, "cdi_steel_grate", bucket="plate")
    b.include_part(mkh.build_mkh_exterior_exhaust_hood_4m, loc=(+5.2, -9.2, 16.5), scale=1.08)
    b.include_part(mkh.build_mkh_heavy_conduit_elbow_4m, loc=(+6.6, +0.2, 16.4), scale=1.12)

    # Wave 6C Tier-3 Gritty Industrial Foundry Pass (strobes, copper steam valves, hydraulic actuators, drains & corner relief!)
    cdi.add_tier3_stratified_building_dress(
        b, W=32.0, D=26.0, H=28.0, wealth_tier="working_class",
        palette_overrides={"hull": "cdi2_foundry_hull_steel", "copper": "cdi2_copper_vat", "concrete": "cdi2_foundry_concrete"},
        portals=[(-6.8, -12.68, 0.0, 4.8, 3.8), (+7.2, -12.68, 0.0, 5.4, 4.0)],
        corner_wall_x=15.6, corner_wall_y=12.6, corner_height=15.0,
        mfd_tile="reactor_core",
    )
    ad = cdi.make_cdi_t3_adapter(b, palette_overrides={**cdi.CDI_T3_WEALTH_PALETTES["working_class"], "copper": "cdi2_copper_vat"})
    # Loading bay flush floor drain trench + hydraulic blast-hood actuator struts
    t3.add_grated_trench_frame(
        ad, center=(+7.2, -10.8, -0.02), length=4.8, width=0.46, depth=0.06, bar_pitch=0.075,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    for sx in (-2.9, +2.9):
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(+7.2 + sx, -12.85, 3.10), p1=(+7.2 + sx, -14.15, 4.05),
            barrel_r=0.055, extend_frac=0.45, stages=2, barrel_mat="gunmetal", collar_mat="frame", rod_mat="chrome",
        )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_gunmetal_diagrid")


# ===========================================================================
# GROUP B — 6 MORE TRUE ENTERABLE WALKABLE MULTI-FLOOR INTERIORS (OPEN & FURNISHED!)
# ===========================================================================

# ---------------------------------------------------------------------------
# 7. `cdi2_interior_starport_customs_lounge_24m` (24×18×9.0m, 2F Customs & Departures)
# ---------------------------------------------------------------------------
def build_cdi2_interior_starport_customs_lounge_24m(
    b: CityDiversityBuilderW2, *, cutaway_roof: bool = False,
) -> None:
    """Open 5.0m double portals -> spacious starport departure & customs concourse with
    immigration/security scanner arches, ticket counter, rows of lounge seating, giant
    PRT-03 departure boards, luggage racks & Z=+4.4m mezzanine overlook deck!"""
    W, D, H = 24.0, 18.0, 9.0
    hw, hd = W * 0.5, D * 0.5
    b.add_foundation_skirt(W, D, mat="cdi_terrazzo_dark")

    # 1. Ground Concourse Terrazzo Floor Slab (Z = 0.0 m) + Directional Cyan Arrival Lanes
    b.box((0.0, 0.0, -0.16), (W, D, 0.32), "cdi_terrazzo_light", bucket="monolith")
    b.box((0.0, 0.0, 0.012), (8.6, D - 0.8, 0.02), "cdi_terrazzo_dark", bucket="raw")
    for lx in (-2.6, +2.2):
        b.box((lx, -2.2, 0.020), (0.12, 11.4, 0.018), "cdi_emi_cyan", bucket="raw")

    # 2. Thick Opaque Architectural Shell (`WALL_T = 0.34 m`, ZERO glass!) w/ Open 5.0m South & 4.6m North Portals!
    b.add_wall_with_openings(
        (0.0, -hd + WALL_T * 0.5, 0.0), W, H, thick=WALL_T, facing="-Y",
        openings=[
            {"pos": -7.6, "w": 6.4, "z0": 0.55, "z1": 7.6, "kind": "window", "mullions": 2, "transom_z": 4.4},
            {"pos":  0.0, "w": 5.0, "z0": 0.0,  "z1": 3.8, "kind": "door"},
            {"pos": +7.6, "w": 6.4, "z0": 0.55, "z1": 7.6, "kind": "window", "mullions": 2, "transom_z": 4.4},
        ],
        wall_mat="cdi_pearl_titanium", frame_mat="cdi_slate_titanium", glass_mat=None, emi_mat="cdi_emi_cyan",
    )
    # Upper louvered architectural transom directly above South double portal (Z = 4.5..7.6 m, ZERO glass!)
    for tx in (-1.6, 0.0, +1.6):
        b.box((tx, -hd + WALL_T * 0.5, 6.05), (0.09, 0.20, 2.85), "cdi_slate_titanium", bucket="mech")
    for tz in (5.05, 6.05, 7.05):
        b.box((0.0, -hd + WALL_T * 0.5, tz), (4.7, 0.16, 0.08), "cdi_pearl_titanium", bucket="mech")

    # North Airside Gate Wall (+Y) with open 4.6×3.6m departure gate portal!
    b.add_wall_with_openings(
        (0.0, +hd - WALL_T * 0.5, 0.0), W, H, thick=WALL_T, facing="+Y",
        openings=[
            {"pos": -7.6, "w": 5.4, "z0": 4.8, "z1": 7.8, "kind": "window", "mullions": 2},
            {"pos":  0.0, "w": 4.6, "z0": 0.0, "z1": 3.6, "kind": "door"},
            {"pos": +7.6, "w": 5.4, "z0": 4.8, "z1": 7.8, "kind": "window", "mullions": 2},
        ],
        wall_mat="cdi_pearl_titanium", frame_mat="cdi_slate_titanium", glass_mat=None, emi_mat="cdi_emi_cyan",
    )
    # East & West Side Walls with upper mezzanine open louvered architectural bays (ZERO glass!)
    for sx, face in ((-1.0, "-X"), (+1.0, "+X")):
        b.add_wall_with_openings(
            (sx * (hw - WALL_T * 0.5), 0.0, 0.0), D - WALL_T * 2, H, thick=WALL_T, facing=face,
            openings=[
                {"pos": -3.2, "w": 5.2, "z0": 4.8, "z1": 7.8, "kind": "window", "mullions": 2},
                {"pos": +3.2, "w": 5.2, "z0": 4.8, "z1": 7.8, "kind": "window", "mullions": 2},
            ],
            wall_mat="cdi_pearl_limestone", frame_mat="cdi_slate_titanium", glass_mat=None, emi_mat="cdi_emi_warm",
        )
    # Exterior cantilevered glass-and-titanium arrival canopy & backed `SECTOR 07 TRANSIT` marquee!
    b.chamfer_box((0.0, -hd - 1.35, 4.18), (9.6, 2.7, 0.36), cut=0.08, mat="cdi_pearl_titanium", bucket="monolith")
    b.box((0.0, -hd - 1.35, 3.98), (8.8, 2.2, 0.06), "cdi_cedar_soffit", bucket="raw")
    b.add_backed_sign((0.0, -hd - 2.74, 4.46), 4.6, 0.74, atlas="signage", region="sector_07_transit",
                      facing="-Y", frame_mat="cdi_slate_titanium", emi_mat="cdi_emi_cyan")

    # 3. Ground Floor Customs & Departure Furnishings (`Z = 0.0 m`)
    # Twin Immigration / Security Scanner Arches aligned on wide clear concourse lanes!
    b.include_part(mkl.build_mkl_security_scanner_arch, loc=(-2.6, -3.4, 0.0), scale=1.02)
    b.include_part(mkl.build_mkl_security_scanner_arch, loc=(+2.2, -3.4, 0.0), scale=1.02)
    for bx in (-4.8, -0.2, +4.4):
        b.include_part(mkl.build_mkl_parking_stanchion_bollard, loc=(bx, -5.6, 0.0), scale=0.88)
    # Curved Customs & Ticketing Desk on West side + backed `LCK-08` & `SEC-12` status screens!
    b.include_part(mkl.build_mkl_curved_reception_counter_4m, loc=(-8.2, +0.4, 0.0), rot_deg=(0.0, 0.0, +90.0), scale=1.04)
    b.add_backed_sign((-11.42, -1.2, 2.55), 2.8, 1.35, atlas="ui", region="airlock_status", facing="+X", emi_mat="cdi_emi_cyan")
    b.add_backed_sign((-11.42, +2.0, 2.55), 2.8, 1.35, atlas="ui", region="security_cam", facing="+X", emi_mat="cdi_emi_cyan")
    # Tiered Brushed-Titanium Luggage Racks & Strapped Travel Cargo Carts!
    for lx, ly, rz in ((-9.2, -5.8, 0.0), (+9.2, -6.4, 180.0)):
        b.chamfer_box((lx, ly, 0.95), (3.4, 0.95, 1.90), cut=0.04, mat="cdi_slate_titanium", bucket="struct", rot=(0.0, 0.0, math.radians(rz)))
        for sz in (0.35, 1.05, 1.72):
            b.box((lx, ly, sz), (3.25, 0.88, 0.06), "cdi_pearl_titanium", bucket="plate")
        for cx in (-1.0, 0.0, +1.0):
            b.chamfer_box((lx + cx, ly, 0.62), (0.64, 0.44, 0.48), cut=0.05, mat="cdi2_lab_cobalt_accent" if cx == 0 else "cdi2_container_ochre", bucket="mech")
            b.chamfer_box((lx + cx, ly, 1.32), (0.58, 0.42, 0.44), cut=0.05, mat="cdi2_velvet_burgundy" if cx < 0 else "cdi_slate_titanium", bucket="mech")
    b.include_part(mkf.build_mkf_strapped_cargo_cluster, loc=(-9.4, +5.8, 0.0), scale=0.92)
    b.include_part(mkl.build_mkl_holo_directory_kiosk, loc=(-5.2, -6.6, 0.0), scale=0.95)
    # Rows of Sleek Starport Lounge Seating in East Waiting Zone!
    b.add_lounge_seating_row((+6.6, -4.6, 0.0), n_seats=4, rot_z_deg=0.0, seat_mat="cdi2_velvet_emerald")
    b.add_lounge_seating_row((+6.6, -2.0, 0.0), n_seats=4, rot_z_deg=180.0, seat_mat="cdi2_velvet_emerald")
    b.add_lounge_seating_row((+6.6, +1.0, 0.0), n_seats=4, rot_z_deg=0.0, seat_mat="cdi2_velvet_emerald")
    b.include_part(mkl.build_mkl_potted_palm_planter, loc=(+10.2, -7.2, 0.0), scale=0.96)
    b.include_part(mkl.build_mkl_potted_palm_planter, loc=(-10.2, -7.2, 0.0), scale=0.96)

    # 4. GIANT `PRT-03` FLIGHT DEPARTURES BOARD + Flanking `NAV-01` & `MET-10` Displays!
    b.add_backed_sign((0.0, +0.2, 6.45), 5.6, 2.05, atlas="ui", region="flight_departures",
                      facing="-Y", double_sided=True, frame_mat="cdi_gunmetal_diagrid", emi_mat="cdi_emi_cyan", depth=0.26)
    b.add_backed_sign((-6.8, +0.2, 6.45), 3.6, 1.55, atlas="ui", region="nav_starchart",
                      facing="-Y", double_sided=True, frame_mat="cdi_gunmetal_diagrid", emi_mat="cdi_emi_cyan", depth=0.22)
    b.add_backed_sign((+6.8, +0.2, 6.45), 3.6, 1.55, atlas="ui", region="weather_atmo",
                      facing="-Y", double_sided=True, frame_mat="cdi_gunmetal_diagrid", emi_mat="cdi_emi_cyan", depth=0.22)
    if not cutaway_roof:
        for hx in (-7.8, -5.8, -2.2, +2.2, +5.8, +7.8):
            b.tube((hx, +0.2, 7.55), (hx, +0.2, 8.75), 0.04, "cdi_slate_titanium", segs=8, bucket="smooth")

    # 5. Walkable 2.2m Tension-Cable Staircase -> Z = +4.4 m Mezzanine Overlook Deck (ZERO glass!)
    b.add_walkable_stair_flight(
        (+9.8, -2.0), 0.0, 4.4, 5.6, 2.2, rot_z_deg=0.0,
        tread_mat="cdi_terrazzo_light", stringer_mat="cdi_slate_titanium",
        rail_mat="cdi_pearl_titanium", glass_rail=False, emi_mat="cdi_emi_cyan",
    )
    # North Mezzanine Deck (`Y in [+3.6 .. +8.65]`, notched cleanly on East over stair landing!)
    b.chamfer_box((-1.5, +6.15, 4.24), (20.2, 5.1, 0.34), cut=0.06, mat="cdi_terrazzo_light", bucket="monolith")
    b.box((-1.5, +6.15, 4.04), (19.6, 4.7, 0.06), "cdi_cedar_soffit", bucket="raw")
    # East Mezzanine Landing Deck (`X in [+8.6 .. +11.65], Y in [+3.6 .. +8.65]`)
    b.chamfer_box((+10.1, +6.15, 4.24), (3.1, 5.1, 0.34), cut=0.06, mat="cdi_terrazzo_light", bucket="monolith")
    # West Mezzanine Wing (`X in [-11.65 .. -6.6], Y in [-4.8 .. +3.6]`)
    b.chamfer_box((-9.1, -0.6, 4.24), (5.0, 8.4, 0.34), cut=0.06, mat="cdi_terrazzo_light", bucket="monolith")
    b.box((-9.1, -0.6, 4.04), (4.6, 8.0, 0.06), "cdi_cedar_soffit", bucket="raw")
    # Support columns + 100% opaque tension-cable overlook railings + glowing cyan deck rim!
    for cx, cy in ((-6.8, -4.4), (-6.8, +3.8), (-1.4, +3.8), (+4.2, +3.8), (+8.4, +3.8)):
        b.cylinder((cx, cy, 2.08), 0.24, 4.16, "cdi_slate_titanium", segs=16, bucket="smooth")
    b.add_opaque_tension_balustrade((-6.50, +3.66, 4.42), (+8.30, +3.66, 4.42), height=1.06, post_mat="cdi_slate_titanium", rail_mat="cdi_pearl_titanium", emi_mat="cdi_emi_cyan")
    b.box((+0.9, +3.62, 4.28), (14.8, 0.06, 0.06), "cdi_emi_cyan", bucket="raw")
    b.add_opaque_tension_balustrade((-6.66, -4.80, 4.42), (-6.66, +3.66, 4.42), height=1.06, post_mat="cdi_slate_titanium", rail_mat="cdi_pearl_titanium", emi_mat="cdi_emi_cyan")
    # Mezzanine Overlook VIP Furnishings (`Z = +4.42 m`)!
    b.include_part(mkl.build_mkl_lounge_sofa_curved, loc=(-4.2, +6.6, 4.42), rot_deg=(0.0, 0.0, 0.0), scale=0.92,
                   mat_remap={"mkl_fabric_cream": "cdi2_velvet_emerald", "mkl_fabric_slate": "cdi2_velvet_emerald"})
    b.include_part(mkl.build_mkl_holo_coffee_table, loc=(-4.2, +5.2, 4.42), scale=0.90)
    b.include_part(mkl.build_mkl_lounge_sofa_curved, loc=(+3.4, +6.6, 4.42), rot_deg=(0.0, 0.0, 0.0), scale=0.92,
                   mat_remap={"mkl_fabric_cream": "cdi2_velvet_emerald", "mkl_fabric_slate": "cdi2_velvet_emerald"})
    b.include_part(mkl.build_mkl_vending_dispenser_unit, loc=(-9.4, +7.6, 4.42), scale=0.96)
    b.include_part(mkl.build_mkl_atrium_planter_bench_4m, loc=(-9.1, -0.8, 4.42), rot_deg=(0.0, 0.0, 90.0), scale=0.88)
    b.include_part(mkl.build_mkl_potted_palm_planter, loc=(-9.2, -3.8, 4.42), scale=0.88)

    # 6. Vaulted Coffered Louver Skylight Roof (ZERO glass — acoustic sun-baffles + cove lights!)
    if not cutaway_roof:
        for rx in (-10.8, -5.4, 0.0, +5.4, +10.8):
            b.beam((rx, -hd + 0.3, 8.4), (rx, 0.0, 9.15), 0.34, 0.44, "cdi_slate_titanium", bucket="struct")
            b.beam((rx, 0.0, 9.15), (rx, +hd - 0.3, 8.4), 0.34, 0.44, "cdi_slate_titanium", bucket="struct")
        b.box((0.0, -5.4, 8.82), (W + 0.2, 7.6, 0.34), "cdi_pearl_titanium", bucket="monolith", rot=(math.radians(6.0), 0.0, 0.0))
        b.box((0.0, +5.4, 8.82), (W + 0.2, 7.6, 0.34), "cdi_pearl_titanium", bucket="monolith", rot=(math.radians(-6.0), 0.0, 0.0))
        for si in range(9):
            sy_l = -1.8 + si * 0.45
            b.box((0.0, sy_l, 9.08), (W - 1.4, 0.14, 0.24), "cdi_pearl_titanium", bucket="mech", rot=(math.radians(22.0), 0.0, 0.0))
        b.box((0.0, -3.4, 8.46), (W - 2.4, 0.14, 0.08), "cdi_emi_warm", bucket="raw")
        b.box((0.0, +3.4, 8.46), (W - 2.4, 0.14, 0.08), "cdi_emi_warm", bucket="raw")
    else:
        for sy in (-hd + WALL_T * 0.5, +hd - WALL_T * 0.5):
            b.box((0.0, sy, H + 0.04), (W, WALL_T + 0.04, 0.06), "cdi_emi_cyan", bucket="raw")

    # 7. Wave 5B Tier-3 AAA Architectural Detail Pass (concourse baseboards, portal tracks, column flanges, HVAC)
    cdi.add_tier3_interior_shell_dress(
        b, W=W, D=D, H=H, Z2=4.4, cutaway_roof=cutaway_roof,
        palette_overrides={"hull": "cdi_pearl_titanium", "accent": "cdi2_lab_cobalt_accent"},
        baseboard_mat="cdi_slate_titanium", wainscot_mat="cdi_pearl_titanium", duct_mat="cdi_slate_titanium",
        emi_key="emi_cyan", emi_slot="cdi_emi_cyan",
        front_door=(0.0, 5.0, 3.8),
        rear_door=(0.0, 4.6, 3.6),
        column_bases=[(-6.8, -4.4, 0.0), (-6.8, +3.8, 0.0), (-1.4, +3.8, 0.0), (+4.2, +3.8, 0.0), (+8.4, +3.8, 0.0)],
        mfd_tile="flight_departures",
    )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_slate_titanium")


# ---------------------------------------------------------------------------
# 8. `cdi2_interior_bounty_armory_guild_16m` (16×16×8.0m, 2F Tactical Armory & Guild)
# ---------------------------------------------------------------------------
def build_cdi2_interior_bounty_armory_guild_16m(
    b: CityDiversityBuilderW2, *, cutaway_roof: bool = False,
) -> None:
    """Open heavy-framed armored doorway -> moody tactical Bounty Hunters / Mercenary Guild Hall
    & Armory furnished with `micro_kit_hangar_armory` weapon racks, armored display lockers, central
    glowing holographic tactical briefing table (`NAV-01`), contract terminal wall & staircase up
    to a `Z = +4.0 m` guildmaster balcony!"""
    W, D, H = 16.0, 16.0, 8.0
    hw, hd = W * 0.5, D * 0.5
    b.add_foundation_skirt(W, D, mat="cdi_gunmetal_diagrid")

    # 1. Moody Honed Basalt Tactical Floor + Recessed Industrial Grate Trenches!
    b.box((0.0, 0.0, -0.16), (W, D, 0.32), "cdi_terrazzo_dark", bucket="monolith")
    b.include_part(mk.build_mk_int_grate_trench_4m, loc=(-3.6, -1.0, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=(1.4, 0.9, 1.0))
    b.include_part(mk.build_mk_int_grate_trench_4m, loc=(+3.6, -1.0, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=(1.4, 0.9, 1.0))
    b.ring((0.0, -0.8, 0.016), 2.65, 2.45, 0.018, "cdi_emi_amber", segs=24, bucket="raw")

    # 2. Heavy Armored Gunmetal Enclosure (`WALL_T = 0.38 m`, ZERO glass!) w/ Open Armored South Portal (`3.4 × 3.2 m`)!
    b.add_wall_with_openings(
        (0.0, -hd + WALL_T * 0.5, 0.0), W, H, thick=0.38, facing="-Y",
        openings=[
            {"pos": -5.0, "w": 3.4, "z0": 0.95, "z1": 3.2, "kind": "window", "mullions": 1},
            {"pos":  0.0, "w": 3.4, "z0": 0.0,  "z1": 3.2, "kind": "door"},
            {"pos": +5.0, "w": 3.4, "z0": 0.95, "z1": 3.2, "kind": "window", "mullions": 1},
        ],
        wall_mat="cdi2_armory_gunmetal", frame_mat="cdi_gunmetal_diagrid", glass_mat=None, emi_mat="cdi_emi_amber",
    )
    # Heavy angled armored blast-frame surrounds & crimson guild strobes framing the open South doorway!
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 2.15, -hd - 0.14, 1.85), (0.68, 0.72, 3.70), cut=0.14, mat="cdi_gunmetal_diagrid", bucket="struct")
        b.box((sx * 2.15, -hd - 0.52, 3.20), (0.28, 0.10, 0.14), "cdi2_emi_crimson", bucket="raw")
    b.chamfer_box((0.0, -hd - 0.30, 3.80), (6.2, 1.15, 0.56), cut=0.12, mat="cdi_gunmetal_diagrid", bucket="monolith")
    b.add_backed_sign((0.0, -hd - 0.90, 4.18), 4.0, 0.68, atlas="signage", region="restricted_access",
                      facing="-Y", frame_mat="cdi_gunmetal_diagrid", emi_mat="cdi_emi_amber")
    # Upper exterior ribbed armor panels on South facade (zero bare slabs!)
    b.add_paneled_facade((0.0, -hd - 0.05, 6.2), 14.8, 3.0, facing="-Y", n_cols=6, n_rows=1, mat="cdi_slate_titanium")
    b.include_part(mkf.build_mkf_neon_blade_sign_unit, loc=(-7.85, -hd - 0.4, 4.2), scale=1.05)

    # Solid East, West & North armored interior walls with vertical ribbed seam pilasters & amber wall sconces
    b.box((0.0, +hd - 0.19, H * 0.5), (W, 0.38, H), "cdi2_armory_gunmetal", bucket="monolith")
    for sx in (-1.0, 1.0):
        b.box((sx * (hw - 0.19), 0.0, H * 0.5), (0.38, D - 0.76, H), "cdi2_armory_gunmetal", bucket="monolith")
        for py in (-4.8, 0.0, +4.8):
            b.box((sx * (hw - 0.44), py, H * 0.5), (0.26, 0.46, H - 0.2), "cdi_gunmetal_diagrid", bucket="struct")
            b.box((sx * (hw - 0.58), py, 2.6), (0.06, 0.08, 1.45), "cdi_emi_amber", bucket="raw")

    # 3. TIER-1 `micro_kit_hangar_armory` ARMORY FURNISHINGS (`Z = 0.0 m`)!
    # West Wall: Twin Loaded Pulse-Rifle Weapon Racks (`mkh_rifle_weapon_rack_4m`) + Ammo Bank!
    b.include_part(mkh.build_mkh_rifle_weapon_rack_4m, loc=(-6.95, -2.8, 0.0), rot_deg=(0.0, 0.0, +90.0), scale=0.96)
    b.include_part(mkh.build_mkh_rifle_weapon_rack_4m, loc=(-6.95, +2.0, 0.0), rot_deg=(0.0, 0.0, +90.0), scale=0.96)
    b.include_part(mkh.build_mkh_ammo_magazine_crate_bank, loc=(-5.2, -6.2, 0.0), rot_deg=(0.0, 0.0, 12.0), scale=0.94)
    # East Wall: Twin Armored EVA/Bounty Suit Display Lockers (`mkh_eva_suit_locker_bay`) + Comms Case!
    b.include_part(mkh.build_mkh_eva_suit_locker_bay, loc=(+6.95, -4.6, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.98)
    b.include_part(mkh.build_mkh_eva_suit_locker_bay, loc=(+6.95, -1.4, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.98)
    b.include_part(mkh.build_mkh_field_comms_uplink_case, loc=(+4.4, -6.2, 0.0), rot_deg=(0.0, 0.0, -18.0), scale=0.95)
    # North Contract Terminal Wall: Tactical Briefing Wall (`mkh_tactical_briefing_wall_4m`) + Consoles + Armor Bench!
    b.include_part(mkh.build_mkh_tactical_briefing_wall_4m, loc=(0.0, +7.05, 0.0), scale=1.02)
    b.include_part(mkh.build_mkh_armor_workbench_station, loc=(-4.6, +6.90, 0.0), scale=0.96)
    b.include_part(mkf.build_mkf_holo_bounty_jukebox, loc=(-6.6, +6.65, 0.0), rot_deg=(0.0, 0.0, -32.0), scale=0.95)

    # 4. CENTERPIECE GLOWING HOLOGRAPHIC TACTICAL BRIEFING TABLE (`NAV-01`!)
    hx, hy = 0.0, -0.8
    # Heavy octagonal gunmetal tactical table plinth & angled control rim
    b.cylinder((hx, hy, 0.44), 1.48, 0.88, "cdi_gunmetal_diagrid", segs=8, bucket="struct")
    b.cylinder((hx, hy, 0.94), 1.72, 0.14, "cdi_slate_titanium", segs=8, bucket="plate")
    b.ring((hx, hy, 1.01), 1.66, 1.46, 0.05, "cdi_emi_cyan", segs=8, bucket="raw")
    # Crisp upward-facing `NAV-01` (`nav_starchart`) holographic tactical star-map table surface!
    b.atlas_quad((hx, hy, 1.03), 2.15, 2.15, atlas="ui", region="nav_starchart", facing="+Z")
    # Floating holographic projection rings & tactical reticle floating cleanly above table!
    b.ring((hx, hy, 1.42), 1.05, 0.98, 0.035, "cdi_emi_cyan", segs=24, bucket="raw")
    b.ring((hx, hy, 1.76), 0.68, 0.62, 0.030, "cdi_emi_amber", segs=20, bucket="raw")
    b.sphere((hx, hy, 1.56), 0.18, "cdi_emi_cyan", u_segs=14, v_segs=10, bucket="smooth")
    # 4 Tactical Ergo Chairs & Stools stationed neatly around the briefing table (plenty of walking clearance!)
    for cx, cy, rz in ((-2.4, -0.8, 90.0), (+2.4, -0.8, -90.0), (0.0, -3.1, 0.0), (0.0, +1.5, 180.0)):
        b.include_part(mk.build_mk_int_ergo_chair, loc=(cx, cy, 0.0), rot_deg=(0.0, 0.0, rz), scale=0.94)

    # 5. WALKABLE 2.15m TACTICAL STAIRCASE -> Z = +4.0 m GUILDMASTER BALCONY (ZERO glass!)
    b.add_walkable_stair_flight(
        (+5.8, +0.8), 0.0, 4.0, 5.2, 2.15, rot_z_deg=0.0,
        tread_mat="cdi_steel_grate", stringer_mat="cdi_gunmetal_diagrid",
        rail_mat="cdi_bronze_louver", glass_rail=False, emi_mat="cdi_emi_amber",
    )
    # Guildmaster Balcony Deck (`Z = +4.0 m`, North & West L-shape overlooking the armory floor!)
    b.chamfer_box((-1.6, +5.4, 3.84), (12.0, 4.4, 0.34), cut=0.05, mat="cdi_terrazzo_dark", bucket="monolith")
    b.chamfer_box((+5.9, +6.8, 3.84), (3.4, 2.0, 0.34), cut=0.05, mat="cdi_terrazzo_dark", bucket="monolith")
    b.chamfer_box((-5.6, -0.8, 3.84), (4.0, 8.0, 0.34), cut=0.05, mat="cdi_terrazzo_dark", bucket="monolith")
    # Support steel columns + 100% opaque bronze tactical tension-cable railing + amber cove strip
    for cx, cy in ((-3.8, -4.4), (-3.8, +3.4), (+0.6, +3.4), (+4.2, +3.4)):
        b.box((cx, cy, 1.90), (0.34, 0.34, 3.80), "cdi_gunmetal_diagrid", bucket="struct")
    b.add_opaque_tension_balustrade((-3.64, +3.24, 4.02), (+4.60, +3.24, 4.02), height=1.06, post_mat="cdi_gunmetal_diagrid", rail_mat="cdi_bronze_louver", emi_mat="cdi_emi_amber")
    b.box((+0.4, +3.20, 3.88), (8.4, 0.06, 0.06), "cdi_emi_amber", bucket="raw")
    b.add_opaque_tension_balustrade((-3.64, -4.80, 4.02), (-3.64, +3.24, 4.02), height=1.06, post_mat="cdi_gunmetal_diagrid", rail_mat="cdi_bronze_louver", emi_mat="cdi_emi_amber")
    # Guildmaster Command Furnishings on `Z = +4.02 m` Balcony!
    b.include_part(mkl.build_mkl_personal_workstation_desk, loc=(-0.6, +6.0, 4.02), rot_deg=(0.0, 0.0, 180.0), scale=1.02)
    b.include_part(mk.build_mk_int_ergo_chair, loc=(-0.6, +6.9, 4.02), rot_deg=(0.0, 0.0, 180.0), scale=0.96)
    b.include_part(mkh.build_mkh_rifle_weapon_rack_4m, loc=(-6.95, -0.6, 4.02), rot_deg=(0.0, 0.0, +90.0), scale=0.94)
    b.include_part(mk.build_mk_int_tactical_console, loc=(+2.8, +6.4, 4.02), rot_deg=(0.0, 0.0, 180.0), scale=0.92)
    b.add_backed_sign((-0.6, +7.38, 6.25), 3.6, 1.55, atlas="ui", region="military_radar", facing="-Y", emi_mat="cdi_emi_amber")

    # 6. Coffered Armored Ceiling w/ Pendant Cage Lamps (omitted cleanly in cutaway_roof=True!)
    if not cutaway_roof:
        b.box((0.0, 0.0, H - 0.17), (W + 0.2, D + 0.2, 0.34), "cdi2_armory_gunmetal", bucket="monolith")
        for gx in (-4.8, 0.0, +4.8):
            b.box((gx, 0.0, H - 0.45), (0.36, D - 0.8, 0.42), "cdi_gunmetal_diagrid", bucket="struct")
        for lx, ly in ((-2.4, -3.2), (+2.4, -3.2), (0.0, -0.8), (+2.4, +1.8)):
            b.include_part(mk.build_mk_pendant_cage_lamp, loc=(lx, ly, H - 0.36), scale=1.08)
    else:
        for sy in (-hd + 0.19, +hd - 0.19):
            b.box((0.0, sy, H + 0.04), (W, 0.42, 0.06), "cdi_emi_amber", bucket="raw")

    # 7. Wave 5B Tier-3 AAA Tactical Armory Detail Pass (blast armor tiles, holo emitter, portal hardware, HVAC)
    cdi.add_tier3_interior_shell_dress(
        b, W=W, D=D, H=H, Z2=4.0, cutaway_roof=cutaway_roof,
        palette_overrides={"hull": "cdi2_armory_gunmetal", "accent": "cdi_bronze_louver", "emi_red": "cdi2_emi_crimson"},
        baseboard_mat="cdi_gunmetal_diagrid", wainscot_mat="cdi_bronze_louver", duct_mat="cdi_gunmetal_diagrid",
        emi_key="emi_amber", emi_slot="cdi_emi_amber",
        front_door=(0.0, 3.4, 3.2),
        column_bases=[(-3.8, -4.4, 0.0), (-3.8, +3.4, 0.0), (+0.6, +3.4, 0.0), (+4.2, +3.4, 0.0)],
        holo_emitters=[(0.0, -0.8, 1.02, 0.22)],
        industrial_beacons=True,
        mfd_tile="military_radar",
    )
    ad = cdi.make_cdi_t3_adapter(b, palette_overrides={"hull": "cdi2_armory_gunmetal", "accent": "cdi_bronze_louver"})
    # Reactive ballistic armor wall plates flanking armored entry piers (flush on exterior/interior piers!)
    for sx in (-1.0, 1.0):
        for az in (1.15, 2.05):
            t3.add_ballistic_reactive_armor_tile(
                ad, center=(sx * 2.15, -hd - 0.51, az), width=0.52, height=0.38, thick=0.06,
                tile_mat="hull", frame_mat="gunmetal", backing_mat="dark", bolt_mat="chrome", stripe_mat="hazard",
            )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_gunmetal_diagrid")


# ---------------------------------------------------------------------------
# 9. `cdi2_interior_covered_market_bazaar_24m` (24×20×11.0m, 2F Skylight Market Arcade)
# ---------------------------------------------------------------------------
def build_cdi2_interior_covered_market_bazaar_24m(
    b: CityDiversityBuilderW2, *, cutaway_roof: bool = False,
) -> None:
    """Dual open street portals -> bustling 2-level covered indoor atrium market arcade with
    skylight roof, 6 ground-floor merchant/produce/spice stalls with canopies & glowing wares,
    central fountain/kiosk, and open stairs ascending to a Z=+4.0m wrap-around balcony ring of
    upper stalls!"""
    W, D, H = 24.0, 20.0, 11.0
    hw, hd = W * 0.5, D * 0.5
    b.add_foundation_skirt(W, D, mat="cdi_brutalist_concrete")

    # 1. Warm Patterned Travertine & Terracotta Bazaar Floor (Z = 0.0 m)
    b.box((0.0, 0.0, -0.16), (W, D, 0.32), "cdi2_travertine_fluted", bucket="monolith")
    b.box((0.0, 0.0, 0.012), (5.2, D - 0.6, 0.02), "cdi_terrazzo_light", bucket="raw")
    b.ring((0.0, 0.0, 0.018), 4.2, 3.85, 0.02, "cdi_bronze_louver", segs=24, bucket="fine")

    # 2. Thick Masonry & Warm Plaster Perimeter Shell (`WALL_T = 0.34 m`) w/ DUAL OPEN 5.4×4.0m Street Portals
    #    PLUS Real Framed Second-Floor Gallery Clerestory Louver Bays (ZERO bare walls, ZERO glass!)
    for sy_sgn, face in ((-1.0, "-Y"), (+1.0, "+Y")):
        # Ground-floor portal band (Z = 0.0 .. 4.2 m)
        b.add_wall_with_openings(
            (0.0, sy_sgn * (hd - WALL_T * 0.5), 0.0), W, 4.2, thick=WALL_T, facing=face,
            openings=[
                {"pos": -7.4, "w": 4.8, "z0": 0.90, "z1": 3.6, "kind": "window", "mullions": 2},
                {"pos":  0.0, "w": 5.4, "z0": 0.0,  "z1": 4.0, "kind": "door"},
                {"pos": +7.4, "w": 4.8, "z0": 0.90, "z1": 3.6, "kind": "window", "mullions": 2},
            ],
            wall_mat="cdi_pearl_limestone", frame_mat="cdi_bronze_louver", glass_mat=None, emi_mat="cdi_emi_warm",
        )
        # Upper gallery clerestory window band (Z = 4.2 .. 8.6 m) — 3 wide sunlit open louver bays!
        b.add_wall_with_openings(
            (0.0, sy_sgn * (hd - WALL_T * 0.5), 4.2), W, 4.4, thick=WALL_T, facing=face,
            openings=[
                {"pos": -7.4, "w": 4.8, "z0": 0.65, "z1": 3.6, "kind": "window", "mullions": 2},
                {"pos":  0.0, "w": 6.4, "z0": 0.65, "z1": 3.6, "kind": "window", "mullions": 3},
                {"pos": +7.4, "w": 4.8, "z0": 0.65, "z1": 3.6, "kind": "window", "mullions": 2},
            ],
            wall_mat="cdi_pearl_limestone", frame_mat="cdi_bronze_louver", glass_mat=None, emi_mat="cdi_emi_warm",
        )
        b.add_semicircular_arch((0.0, sy_sgn * (hd - 0.18), 0.0), span_w=5.8, spring_z=3.8, depth=0.75,
                                ring_thick=0.45, n_segs=12, facing=face, arch_mat="cdi2_travertine_fluted",
                                trim_mat="cdi_bronze_louver", emi_mat="cdi_emi_amber")
    # Colorful hanging woven bazaar pennants & timber arch trim dressing the interior South & North gallery walls!
    for py_wall in (-hd + 0.52, +hd - 0.52):
        for bi, (bx, bmat) in enumerate(((-4.2, "cdi2_bazaar_terracotta"), (-1.4, "cdi2_bazaar_saffron"), (+1.4, "cdi2_bazaar_indigo"), (+4.2, "cdi2_bazaar_sage"))):
            b.box((bx, py_wall, 6.4), (0.85, 0.05, 1.85), bmat, bucket="plate")
            b.box((bx, py_wall, 7.36), (1.02, 0.09, 0.08), "cdi_bronze_louver", bucket="mech")
    # Backed bazaar entrance sign on South portal marquee
    b.add_backed_sign((0.0, -hd - 0.45, 7.95), 4.8, 0.78, atlas="signage", region="hydro_dome_a",
                      facing="-Y", frame_mat="cdi_bronze_louver", emi_mat="cdi_emi_amber")

    # East & West Side Walls with upper clerestory gallery louver windows
    for sx_sgn, face in ((-1.0, "-X"), (+1.0, "+X")):
        b.add_wall_with_openings(
            (sx_sgn * (hw - WALL_T * 0.5), 0.0, 0.0), D - WALL_T * 2, 8.6, thick=WALL_T, facing=face,
            openings=[
                {"pos": -5.0, "w": 4.2, "z0": 4.8, "z1": 7.6, "kind": "window", "mullions": 1},
                {"pos":  0.0, "w": 4.2, "z0": 4.8, "z1": 7.6, "kind": "window", "mullions": 1},
                {"pos": +5.0, "w": 4.2, "z0": 4.8, "z1": 7.6, "kind": "window", "mullions": 1},
            ],
            wall_mat="cdi_cantina_plaster", frame_mat="cdi_bronze_louver", glass_mat=None, emi_mat="cdi_emi_warm",
        )

    # 3. 6 VIBRANT GROUND-FLOOR MERCHANT / PRODUCE / SPICE STALLS (`Z = 0.0 m`)!
    # 3 West Stalls (`X = -9.1 m`, facing +X into atrium!)
    b.add_bazaar_stall((-9.1, -5.2, 0.0), rot_z_deg=+90.0, canopy_mat="cdi2_bazaar_terracotta", emi_mat="cdi_emi_amber",
                       goods_kind="spices", sign_region="deep_core_bore")
    b.add_bazaar_stall((-9.1,  0.0, 0.0), rot_z_deg=+90.0, canopy_mat="cdi2_bazaar_sage", emi_mat="cdi_emi_warm",
                       goods_kind="produce", sign_region="hydro_dome_a")
    b.add_bazaar_stall((-9.1, +5.2, 0.0), rot_z_deg=+90.0, canopy_mat="cdi2_bazaar_saffron", emi_mat="cdi_emi_amber",
                       goods_kind="spices", sign_region="sector_07_transit")
    # 3 East Stalls (`X = +9.1 m`, facing -X into atrium!)
    b.add_bazaar_stall((+9.1, -5.2, 0.0), rot_z_deg=-90.0, canopy_mat="cdi2_bazaar_indigo", emi_mat="cdi_emi_warm",
                       goods_kind="textiles", sign_region="mag_lock_deck")
    b.add_bazaar_stall((+9.1,  0.0, 0.0), rot_z_deg=-90.0, canopy_mat="cdi2_bazaar_terracotta", emi_mat="cdi_emi_amber",
                       goods_kind="spices", sign_region="hangar_bay_01")
    b.add_bazaar_stall((+9.1, +5.2, 0.0), rot_z_deg=-90.0, canopy_mat="cdi2_bazaar_sage", emi_mat="cdi_emi_warm",
                       goods_kind="produce", sign_region="hydro_dome_a")
    # Extra living bazaar produce props & crates tucked cleanly beside stall ends
    b.include_part(mkf.build_mkf_aeroponic_foliage_cluster, loc=(-6.8, -2.6, 0.0), scale=0.82)
    b.include_part(mkf.build_mkf_aeroponic_foliage_cluster, loc=(+6.8, +2.6, 0.0), scale=0.82)

    # 4. CENTRAL ILLUMINATED ATRIUM FOUNTAIN / SPICE KIOSK (`(0.0, 0.0, 0.0)` — 100% Opaque Ceramic/Bronze Basin, ZERO translucent water!)
    # Octagonal stepped travertine & bronze basin (R = 2.4 m, plenty of walkable room all around!)
    b.cylinder((0.0, 0.0, 0.28), 2.50, 0.56, "cdi2_travertine_fluted", segs=8, bucket="struct")
    b.ring((0.0, 0.0, 0.60), 2.55, 2.08, 0.14, "cdi_ivory_trim", segs=8, bucket="plate")
    b.cylinder((0.0, 0.0, 0.48), 2.12, 0.18, "cdi_clinic_teal", segs=8, bucket="plate")
    b.ring((0.0, 0.0, 0.58), 1.62, 1.50, 0.03, "cdi_emi_cyan", segs=16, bucket="raw")
    b.ring((0.0, 0.0, 0.52), 2.04, 1.94, 0.05, "cdi_emi_cyan", segs=16, bucket="raw")
    # Tiered sculpted fluted bronze centerpiece spire + 4 machined chrome/cyan spout arcs!
    b.cylinder((0.0, 0.0, 1.18), 0.48, 1.42, "cdi_bronze_louver", segs=16, bucket="smooth")
    b.ring((0.0, 0.0, 0.72), 0.56, 0.44, 0.12, "cdi2_champagne_gold", segs=16, bucket="mech")
    b.cylinder((0.0, 0.0, 1.92), 1.12, 0.16, "cdi2_travertine_fluted", segs=16, bucket="plate")
    b.ring((0.0, 0.0, 2.02), 1.16, 0.96, 0.10, "cdi_bronze_louver", segs=16, bucket="mech")
    b.cylinder((0.0, 0.0, 1.98), 0.98, 0.08, "cdi_clinic_teal", segs=16, bucket="plate")
    b.cone((0.0, 0.0, 2.48), 0.28, 0.14, 0.88, "cdi_bronze_louver", segs=14, bucket="smooth")
    b.sphere((0.0, 0.0, 3.02), 0.16, "cdi2_emi_gold", u_segs=14, v_segs=10, bucket="smooth")
    for wi in range(4):
        wa = wi * math.pi * 0.5 + math.pi * 0.25
        b.tube((math.cos(wa) * 0.96, math.sin(wa) * 0.96, 1.94),
               (math.cos(wa) * 1.48, math.sin(wa) * 1.48, 0.52),
               0.042, "cdi_emi_cyan", segs=8, bucket="smooth")

    # 5. TWIN OPEN WALKABLE STAIRS + Z = +4.0 m 360° WRAP-AROUND BALCONY RING OF UPPER STALLS!
    # Twin 2.05m wide stairs tucked cleanly along North wall flanks (leaving central portal & all 6 ground stalls 100% clear!)
    # North-West Stair: rises from (-3.2, +8.35, 0.0) heading -X (rot_z_deg=+90°) for 5.0m to (-8.2, +8.35, +4.0)!
    b.add_walkable_stair_flight(
        (-3.2, +8.35), 0.0, 4.0, 5.0, 2.05, rot_z_deg=+90.0,
        tread_mat="cdi_cedar_soffit", stringer_mat="cdi_bronze_louver",
        rail_mat="cdi_bronze_louver", glass_rail=False, emi_mat="cdi_emi_warm",
    )
    # North-East Stair: rises from (+3.2, +8.35, 0.0) heading +X (rot_z_deg=-90°) for 5.0m to (+8.2, +8.35, +4.0)!
    b.add_walkable_stair_flight(
        (+3.2, +8.35), 0.0, 4.0, 5.0, 2.05, rot_z_deg=-90.0,
        tread_mat="cdi_cedar_soffit", stringer_mat="cdi_bronze_louver",
        rail_mat="cdi_bronze_louver", glass_rail=False, emi_mat="cdi_emi_warm",
    )
    # 360° Wrap-Around `Z = +4.0 m` Balcony Ring framing the open `11.2 × 9.6 m` central sunlit atrium void!
    # West & East Full-Length Upper Galleries (`X in [-11.65..-5.6]` and `[+5.6..+11.65]`, `Y in [-9.65..+9.65]`)
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 8.62, 0.0, 3.84), (6.05, D - 0.72, 0.34), cut=0.05, mat="cdi_terrazzo_light", bucket="monolith")
        b.box((sx * 8.62, 0.0, 3.64), (5.75, D - 1.10, 0.06), "cdi_cedar_soffit", bucket="raw")
    # South Bridge Gallery (`X in [-5.6..+5.6], Y in [-9.65..-4.8]`)
    b.chamfer_box((0.0, -7.22, 3.84), (11.2, 4.85, 0.34), cut=0.05, mat="cdi_terrazzo_light", bucket="monolith")
    b.box((0.0, -7.22, 3.64), (10.8, 4.50, 0.06), "cdi_cedar_soffit", bucket="raw")
    # North Bridge Gallery (`X in [-5.6..+5.6], Y in [+4.8..+7.1]`, notched cleanly behind for the twin stairs!)
    b.chamfer_box((0.0, +5.95, 3.84), (11.2, 2.30, 0.34), cut=0.05, mat="cdi_terrazzo_light", bucket="monolith")
    b.box((0.0, +5.95, 3.64), (10.8, 2.00, 0.06), "cdi_cedar_soffit", bucket="raw")
    # Sculpted arcade columns supporting the wrap-around balcony + 100% opaque tension-cable atrium rails (ZERO glass!)
    for cx in (-5.8, +5.8):
        for cy in (-4.9, 0.0, +4.9):
            b.cylinder((cx, cy, 1.90), 0.26, 3.80, "cdi2_travertine_fluted", segs=14, bucket="smooth")
            b.ring((cx, cy, 3.62), 0.34, 0.24, 0.14, "cdi_bronze_louver", segs=14, bucket="mech")
    for sx in (-1.0, 1.0):
        b.add_opaque_tension_balustrade((sx * 5.64, -4.8, 4.02), (sx * 5.64, +4.8, 4.02), height=1.06, post_mat="cdi_tenement_steel", rail_mat="cdi_bronze_louver", emi_mat="cdi_emi_warm")
    for sy in (-1.0, 1.0):
        b.add_opaque_tension_balustrade((-5.6, sy * 4.84, 4.02), (+5.6, sy * 4.84, 4.02), height=1.06, post_mat="cdi_tenement_steel", rail_mat="cdi_bronze_louver", emi_mat="cdi_emi_warm")

    # 4 UPPER-LEVEL BALCONY RING BOUTIQUE STALLS (`Z = +4.02 m`) + Hanging Festival Lantern Strings!
    b.add_bazaar_stall((-9.4, -3.4, 4.02), rot_z_deg=+90.0, canopy_mat="cdi2_bazaar_saffron", emi_mat="cdi_emi_warm", goods_kind="textiles", sign_region="hydro_dome_a")
    b.add_bazaar_stall((-9.4, +2.4, 4.02), rot_z_deg=+90.0, canopy_mat="cdi2_bazaar_indigo", emi_mat="cdi_emi_amber", goods_kind="spices", sign_region="sector_07_transit")
    b.add_bazaar_stall((+9.4, -3.4, 4.02), rot_z_deg=-90.0, canopy_mat="cdi2_bazaar_terracotta", emi_mat="cdi_emi_amber", goods_kind="spices", sign_region="deep_core_bore")
    b.add_bazaar_stall((+9.4, +2.4, 4.02), rot_z_deg=-90.0, canopy_mat="cdi2_bazaar_sage", emi_mat="cdi_emi_warm", goods_kind="produce", sign_region="hydro_dome_a")
    b.include_part(mkl.build_mkl_atrium_planter_bench_4m, loc=(0.0, -7.2, 4.02), scale=0.92)
    b.include_part(mkl.build_mkl_potted_palm_planter, loc=(-6.8, -7.2, 4.02), scale=0.86)
    b.include_part(mkl.build_mkl_potted_palm_planter, loc=(+6.8, -7.2, 4.02), scale=0.86)

    # Festive glowing warm lantern garlands strung gracefully across the double-height bazaar atrium!
    if not cutaway_roof:
        for ly in (-3.2, 0.0, +3.2):
            for li in range(7):
                t = li / 6.0
                lx = -5.2 + t * 10.4
                sag = 0.65 * (1.0 - (2.0 * t - 1.0) ** 2)
                lz = 7.6 - sag
                b.sphere((lx, ly, lz), 0.16, "cdi_emi_amber" if li % 2 == 0 else "cdi_emi_warm", u_segs=10, v_segs=8, bucket="smooth")
        # 6. Dramatic Vaulted Arched Corrugated-Steel & Sun-Louver Clerestory Roof (`Z = 8.6 .. 11.0 m`, ZERO glass!)
        for ay in (-9.2, -5.5, -1.8, +1.8, +5.5, +9.2):
            b.beam((-hw + 0.3, ay, 8.6), (-5.6, ay, 10.65), 0.30, 0.42, "cdi_tenement_steel", bucket="struct")
            b.beam((-5.6, ay, 10.65), (+5.6, ay, 10.65), 0.30, 0.42, "cdi_tenement_steel", bucket="struct")
            b.beam((+5.6, ay, 10.65), (+hw - 0.3, ay, 8.6), 0.30, 0.42, "cdi_tenement_steel", bucket="struct")
        b.box((-8.8, 0.0, 9.65), (6.8, D + 0.2, 0.28), "cdi_corrugated_steel", bucket="monolith", rot=(0.0, math.radians(-18.0), 0.0))
        b.box((+8.8, 0.0, 9.65), (6.8, D + 0.2, 0.28), "cdi_corrugated_steel", bucket="monolith", rot=(0.0, math.radians(+18.0), 0.0))
        # Open industrial sun-baffle clerestory louver ribs flooding the 2-level bazaar with dramatic daylight shafts!
        for lx in (-4.4, -2.2, 0.0, +2.2, +4.4):
            b.box((lx, 0.0, 10.72), (0.42, D - 0.8, 0.08), "cdi_corrugated_rust", bucket="mech", rot=(0.0, math.radians(22.0), 0.0))
    else:
        for sy in (-hd + WALL_T * 0.5, +hd - WALL_T * 0.5):
            b.box((0.0, sy, 8.64), (W, WALL_T + 0.04, 0.06), "cdi_emi_amber", bucket="raw")

    # 7. Wave 6C Tier-3 Working-Class / Bustling Urban Bazaar Pass (walls, dual portals, drains & corner relief!)
    cdi.add_tier3_interior_shell_dress(
        b, W=W, D=D, H=8.6, Z2=4.0, cutaway_roof=cutaway_roof,
        palette_overrides={**cdi.CDI_T3_WEALTH_PALETTES["working_class"], "brass": "cdi_bronze_louver", "accent": "cdi_corrugated_rust"},
        baseboard_mat="cdi_tenement_steel", wainscot_mat="cdi_bronze_louver", duct_mat="cdi_tenement_steel",
        emi_key="emi_amber", emi_slot="cdi_emi_amber",
        front_door=(0.0, 5.4, 4.0), rear_door=(0.0, 5.4, 4.0),
        column_bases=[(cx, cy, 0.0) for cx in (-5.8, +5.8) for cy in (-4.9, 0.0, +4.9)],
        mfd_tile="cargo_manifest",
    )
    cdi.add_tier3_stratified_building_dress(
        b, W=W, D=D, H=8.6, wealth_tier="working_class",
        portals=None, corner_wall_x=hw, corner_wall_y=hd, corner_height=8.2,
        rear_service_door=False, mfd_tile="cargo_manifest",
    )
    ad = cdi.make_cdi_t3_adapter(b, palette_overrides=cdi.CDI_T3_WEALTH_PALETTES["working_class"])
    # Flush grated market stall drainage trenches flanking center aisle
    for dx in (-6.6, +6.6):
        t3.add_grated_trench_frame(
            ad, center=(dx, 0.0, -0.02), length=4.8, width=0.34, depth=0.05, bar_pitch=0.075,
            rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_bronze_louver")


# ---------------------------------------------------------------------------
# 10. `cdi2_interior_ship_parts_garage_20m` (20×16×8.0m, Walk-In Mechanic Repair Garage)
# ---------------------------------------------------------------------------
def build_cdi2_interior_ship_parts_garage_20m(
    b: CityDiversityBuilderW2, *, cutaway_roof: bool = False,
) -> None:
    """Wide open 6.0×4.4m roll-up industrial bay door + rear side door -> authentic walk-in
    ship-parts & mechanic repair garage packed with hydraulic diagnostic bench, overhead I-beam
    hoist crane, spare thruster/engine cores on dollies, tool cabinets, parts shelving & welding
    sparks/lights!"""
    W, D, H = 20.0, 16.0, 8.0
    hw, hd = W * 0.5, D * 0.5
    b.add_foundation_skirt(W, D, mat="cdi_brutalist_concrete")

    # 1. Oil-Stained Mechanic Shop Concrete Floor + Drainage Trench + Yellow Safety Bay Stripes!
    b.box((0.0, 0.0, -0.16), (W, D, 0.32), "cdi2_garage_oil_concrete", bucket="monolith")
    b.include_part(mk.build_mk_int_grate_trench_4m, loc=(-1.2, -0.6, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=(1.5, 1.0, 1.0))
    # Yellow floor service bay boundary lines around the central thruster repair zone
    for sx in (-4.4, +2.0):
        b.box((sx, -0.8, 0.014), (0.16, 8.4, 0.018), "mk_hazard_yellow", bucket="raw")
    b.box((-1.2, +3.4, 0.014), (6.5, 0.16, 0.018), "mk_hazard_yellow", bucket="raw")

    # 2. Rugged Industrial Garage Shell (`WALL_T = 0.34 m`, ZERO glass!) w/ Wide Open `6.0 × 4.4 m` Roll-Up Bay Door & Rear Door!
    b.add_wall_with_openings(
        (0.0, -hd + WALL_T * 0.5, 0.0), W, H, thick=WALL_T, facing="-Y",
        openings=[
            {"pos": -6.8, "w": 3.4, "z0": 1.10, "z1": 3.8, "kind": "window", "mullions": 2},
            {"pos": -1.2, "w": 6.0, "z0": 0.0,  "z1": 4.4, "kind": "door"},
            {"pos": +5.8, "w": 5.0, "z0": 1.10, "z1": 4.0, "kind": "window", "mullions": 2},
        ],
        wall_mat="cdi_corrugated_steel", frame_mat="cdi_tenement_steel", glass_mat=None, emi_mat="cdi_emi_amber",
    )
    # Rolled-up heavy ribbed shutter drum & hazard corner bumpers framing the 6.0×4.4m open garage bay!
    b.cylinder((-1.2, -hd - 0.25, 4.68), 0.38, 6.4, "cdi_corrugated_rust", segs=16, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.box((-1.2, -hd - 0.12, 4.42), (6.1, 0.34, 0.18), "mk_hazard_yellow", bucket="plate")
    b.include_part(mkh.build_mkh_building_corner_bumper_4m, loc=(-4.45, -hd - 0.15, 0.0), scale=0.85)
    b.include_part(mkh.build_mkh_building_corner_bumper_4m, loc=(+2.05, -hd - 0.15, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.85)
    b.add_backed_sign((-1.2, -hd - 0.45, 6.15), 5.2, 0.86, atlas="signage", region="hangar_bay_01",
                      facing="-Y", frame_mat="cdi_tenement_steel", emi_mat="cdi_emi_amber")

    # North Rear Wall with open `2.6 × 3.0 m` walkable rear service door!
    b.add_wall_with_openings(
        (0.0, +hd - WALL_T * 0.5, 0.0), W, H, thick=WALL_T, facing="+Y",
        openings=[
            {"pos": -3.2, "w": 6.4, "z0": 4.6, "z1": 6.8, "kind": "window", "mullions": 3},
            {"pos": +5.6, "w": 2.6, "z0": 0.0, "z1": 3.0, "kind": "door"},
        ],
        wall_mat="cdi_brutalist_concrete", frame_mat="cdi_tenement_steel", glass_mat=None, emi_mat="cdi_emi_amber",
    )
    # East & West Side Walls with upper factory clerestory louvered bays + structural I-beam wall columns!
    for sx, face in ((-1.0, "-X"), (+1.0, "+X")):
        b.add_wall_with_openings(
            (sx * (hw - WALL_T * 0.5), 0.0, 0.0), D - WALL_T * 2, H, thick=WALL_T, facing=face,
            openings=[
                {"pos": -3.4, "w": 4.8, "z0": 4.6, "z1": 6.8, "kind": "window", "mullions": 2},
                {"pos": +3.4, "w": 4.8, "z0": 4.6, "z1": 6.8, "kind": "window", "mullions": 2},
            ],
            wall_mat="cdi_brutalist_concrete", frame_mat="cdi_tenement_steel", glass_mat=None, emi_mat="cdi_emi_amber",
        )
        for cy in (-5.6, 0.0, +5.6):
            b.include_part(mk.build_mk_ibeam_column_4m, loc=(sx * (hw - 0.65), cy, 0.0), scale=(0.9, 0.9, 1.55))

    # 3. OVERHEAD YELLOW/STEEL I-BEAM GANTRY HOIST CRANE (`Z = 5.8 m`)!
    for sx in (-1.0, 1.0):
        b.box((sx * (hw - 0.85), 0.0, 5.55), (0.34, D - 1.2, 0.42), "cdi_tenement_steel", bucket="struct")
    # Spanning yellow bridge girder directly over the thruster bay (`Y = -0.6 m`)
    b.chamfer_box((0.0, -0.6, 6.05), (W - 1.4, 0.56, 0.62), cut=0.06, mat="mk_hazard_yellow", bucket="struct")
    b.box((0.0, -0.6, 5.70), (W - 1.4, 0.72, 0.12), "cdi_tenement_steel", bucket="plate")
    b.include_part(mk.build_mk_gantry_trolley_hoist, loc=(-1.2, -0.6, 5.65), scale=1.08)
    # Taut steel cable descending from hoist trolley down toward the thruster core on dolly!
    b.tube((-1.2, -0.6, 3.65), (-1.2, -0.6, 2.05), 0.032, "cdi_tenement_steel", segs=8, bucket="smooth")

    # 4. SPARE THRUSTER / ENGINE CORES ON ROLLING DOLLIES + WELDING BOT & SPARKS!
    b.include_part(mkh.build_mkh_thruster_service_cradle, loc=(-1.6, -0.6, 0.0), rot_deg=(0.0, 0.0, 16.0), scale=1.18)
    b.include_part(mkh.build_mkh_hydraulic_jack_stand_pair, loc=(-1.6, +2.0, 0.0), scale=1.05)
    # Second gleaming spare plasma engine core on rolling steel mechanic dolly!
    dx, dy = -6.0, +1.8
    b.chamfer_box((dx, dy, 0.34), (2.4, 1.4, 0.14), cut=0.03, mat="mk_hazard_yellow", bucket="plate")
    for wx in (-0.95, +0.95):
        for wy in (-0.52, +0.52):
            b.cylinder((dx + wx, dy + wy, 0.14), 0.14, 0.10, "mkh_rubber_tire", segs=12, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder((dx - 0.15, dy, 0.96), 0.56, 1.65, "cdi_pearl_titanium", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    b.cone((dx + 0.95, dy, 0.96), 0.42, 0.68, 0.72, "cdi2_copper_vat", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((dx + 1.28, dy, 0.96), 0.64, 0.48, 0.12, "cdi_emi_cyan", segs=18, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    # Articulated Welding Robot Arm Pedestal w/ glowing blue-white arc & welding spark flare!
    b.include_part(mkh.build_mkh_welding_bot_arm_pedestal, loc=(+1.6, -1.0, 0.0), rot_deg=(0.0, 0.0, -108.0), scale=1.08)
    b.sphere((+0.15, -0.78, 1.45), 0.12, "cdi2_emi_welding", u_segs=10, v_segs=8, bucket="smooth")
    for sp in ((+0.32, -0.58, 1.25), (-0.06, -0.96, 1.32), (+0.26, -0.92, 1.62)):
        b.sphere(sp, 0.045, "cdi_emi_amber", u_segs=8, v_segs=6, bucket="smooth")
    b.include_part(mkh.build_mkh_mobile_power_apu_cart, loc=(-6.6, -4.4, 0.0), rot_deg=(0.0, 0.0, 32.0), scale=0.98)

    # 5. HYDRAULIC DIAGNOSTIC BENCH, RED TOOL CABINETS & HEAVY PARTS SHELVING!
    b.include_part(mkf.build_mkf_tool_workbench_4m, loc=(+8.45, -2.6, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=1.02)
    b.include_part(mkh.build_mkh_armor_workbench_station, loc=(+8.45, +2.0, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=1.02)
    b.include_part(mk.build_mk_int_tactical_console, loc=(+5.6, -5.6, 0.0), rot_deg=(0.0, 0.0, 155.0), scale=1.02)
    b.add_backed_sign((+9.45, -2.6, 3.15), 2.8, 1.35, atlas="ui", region="hull_diag", facing="-X", emi_mat="cdi_emi_cyan")
    b.add_backed_sign((+9.45, +2.0, 3.15), 2.8, 1.35, atlas="ui", region="reactor_core", facing="-X", emi_mat="cdi_emi_amber")
    b.include_part(mkf.build_mkf_cable_reel_and_hoses, loc=(+4.4, +1.8, 0.0), scale=1.0)
    # Red rolling mechanic tool chests tucked along East & South-East wall
    for tx, ty in ((+8.6, -5.8), (+7.2, +5.8)):
        b.chamfer_box((tx, ty, 0.56), (1.35, 0.74, 1.12), cut=0.04, mat="cdi2_container_rust_red", bucket="plate")
        for dz in (0.24, 0.48, 0.72, 0.94):
            b.box((tx - 0.69, ty, dz), (0.04, 0.58, 0.04), "mk_chrome", bucket="fine")
    # Heavy 3-Tier Industrial Parts Shelving Racks on North & West walls stocked with spare ship parts!
    for rx, ry, rlen, rot_z in ((-5.4, +6.9, 6.2, 0.0), (-8.8, +1.6, 6.2, 90.0)):
        b.push_xform(Matrix.Translation(Vector((rx, ry, 0.0))) @ Matrix.Rotation(math.radians(rot_z), 4, "Z"))
        for px in (-rlen * 0.48, 0.0, +rlen * 0.48):
            for py in (-0.42, +0.42):
                b.box((px, py, 1.65), (0.10, 0.10, 3.30), "cdi_tenement_steel", bucket="mech")
        for sz in (0.45, 1.45, 2.45, 3.25):
            b.box((0.0, 0.0, sz), (rlen, 0.92, 0.07), "cdi_slate_titanium", bucket="plate")
            if sz < 3.0:
                for ix in (-2.2, -0.8, +0.8, +2.2):
                    mat_p = "cdi2_copper_vat" if ix < 0 else "cdi_pearl_titanium"
                    b.cylinder((ix, 0.0, sz + 0.34), 0.24, 0.56, mat_p, segs=12, bucket="smooth")
        b.pop_xform()
    b.include_part(mkh.build_mkh_ordnance_loader_pallet, loc=(+0.6, +6.2, 0.0), scale=0.98)

    # 6. Industrial Truss Roof w/ Pendant Cage Lamps (omitted cleanly in cutaway_roof=True!)
    if not cutaway_roof:
        for ry in (-6.0, -2.0, +2.0, +6.0):
            b.beam((-hw + 0.3, ry, 7.3), (0.0, ry, 8.05), 0.28, 0.38, "cdi_tenement_steel", bucket="struct")
            b.beam((0.0, ry, 8.05), (+hw - 0.3, ry, 7.3), 0.28, 0.38, "cdi_tenement_steel", bucket="struct")
        b.box((-5.0, 0.0, 7.72), (10.4, D + 0.2, 0.32), "cdi_corrugated_steel", bucket="monolith", rot=(0.0, math.radians(-8.0), 0.0))
        b.box((+5.0, 0.0, 7.72), (10.4, D + 0.2, 0.32), "cdi_corrugated_steel", bucket="monolith", rot=(0.0, math.radians(+8.0), 0.0))
        for lx in (-5.6, -1.2, +4.4):
            for ly in (-3.6, +2.6):
                b.include_part(mk.build_mk_pendant_cage_lamp, loc=(lx, ly, 7.35), scale=1.15)
    else:
        for sy in (-hd + WALL_T * 0.5, +hd - WALL_T * 0.5):
            b.box((0.0, sy, H - 0.65), (W, WALL_T + 0.04, 0.06), "cdi_emi_amber", bucket="raw")

    # 7. Wave 5B Tier-3 AAA Garage Detail Pass (deck tie-downs, gantry hydraulic rams, compressed-air lines, HVAC)
    cdi.add_tier3_interior_shell_dress(
        b, W=W, D=D, H=H, Z2=None, cutaway_roof=cutaway_roof,
        palette_overrides={"hull": "cdi_corrugated_steel", "frame": "cdi_tenement_steel", "copper": "cdi2_copper_vat", "accent": "mk_hazard_yellow"},
        baseboard_mat="cdi_tenement_steel", wainscot_mat="cdi_corrugated_steel", duct_mat="cdi_tenement_steel",
        emi_key="emi_amber", emi_slot="cdi_emi_amber",
        front_door=(-1.2, 6.0, 4.4),
        rear_door=(-5.6, 2.6, 3.0),
        industrial_beacons=True,
        mfd_tile="hull_diag",
    )
    ad = cdi.make_cdi_t3_adapter(b, palette_overrides={"hull": "cdi_corrugated_steel", "frame": "cdi_tenement_steel", "copper": "cdi2_copper_vat"})
    # 4 Flush deck tie-down D-rings anchoring the central thruster repair bay (Z=0.000, zero trip hazard!)
    for tx, ty in ((-4.2, -3.6), (+1.8, -3.6), (-4.2, +2.8), (+1.8, +2.8)):
        t3.add_tie_down_d_ring_recess(
            ad, center=(tx, ty, 0.012), size=0.26, depth=0.036, ring_r=0.072,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
        )
    # Twin heavy telescoping hydraulic lift actuators bracing the crane girder runway columns
    for sx in (-1.0, 1.0):
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(sx * (hw - 0.72), -5.6, 3.95), p1=(sx * (hw - 0.85), -5.6, 5.45),
            barrel_r=0.048, extend_frac=0.42, stages=2, barrel_mat="gunmetal", collar_mat="hazard", rod_mat="chrome",
        )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_tenement_steel")


# ---------------------------------------------------------------------------
# 11. `cdi2_interior_luxury_hotel_lobby_20m` (20×18×10.0m, 2F Boutique Hotel Lobby)
# ---------------------------------------------------------------------------
def build_cdi2_interior_luxury_hotel_lobby_20m(
    b: CityDiversityBuilderW2, *, cutaway_roof: bool = False,
) -> None:
    """Grand cantilevered glass vestibule -> upscale Port Meridian boutique hotel lobby with
    curved marble concierge desk, floating curved feature staircase climbing to a Z=+4.5m
    champagne lounge terrace, halo ring chandeliers, velvet seating clusters & indoor garden planter!"""
    W, D, H = 20.0, 18.0, 10.0
    hw, hd = W * 0.5, D * 0.5
    b.add_foundation_skirt(W, D, mat="cdi_terrazzo_dark")

    # 1. Honed Veined Marble Floor w/ Inlaid Champagne-Gold & Basalt Medallions (Z = 0.0 m)
    b.box((0.0, 0.0, -0.16), (W, D, 0.32), "cdi2_marble_veined", bucket="monolith")
    b.ring((0.0, -1.6, 0.015), 3.6, 3.25, 0.02, "cdi2_champagne_gold", segs=32, bucket="fine")
    b.box((0.0, -5.8, 0.014), (5.0, 5.8, 0.02), "cdi_terrazzo_dark", bucket="raw")
    b.box((-2.52, -5.8, 0.018), (0.09, 5.8, 0.02), "cdi2_champagne_gold", bucket="fine")
    b.box((+2.52, -5.8, 0.018), (0.09, 5.8, 0.02), "cdi2_champagne_gold", bucket="fine")

    # 2. Upscale Limestone & Champagne-Gold Architectural Shell (`WALL_T = 0.34 m`, ZERO glass!)
    b.add_wall_with_openings(
        (0.0, -hd + WALL_T * 0.5, 0.0), W, H, thick=WALL_T, facing="-Y",
        openings=[
            {"pos": -6.2, "w": 5.4, "z0": 0.40, "z1": 8.4, "kind": "window", "mullions": 2, "transom_z": 4.5},
            {"pos":  0.0, "w": 4.8, "z0": 0.0,  "z1": 4.0, "kind": "door"},
            {"pos": +6.2, "w": 5.4, "z0": 0.40, "z1": 8.4, "kind": "window", "mullions": 2, "transom_z": 4.5},
        ],
        wall_mat="cdi2_travertine_fluted", frame_mat="cdi2_champagne_gold", glass_mat=None, emi_mat="cdi2_emi_gold",
    )
    # Upper architectural champagne-gold fluted fin screen over the cantilevered vestibule (ZERO glass!)
    for fx in (-1.8, -0.9, 0.0, +0.9, +1.8):
        b.chamfer_box((fx, -hd + WALL_T * 0.5, 6.4), (0.09, 0.22, 3.72), cut=0.015, mat="cdi2_champagne_gold", bucket="mech")
    # GRAND CANTILEVERED CHAMPAGNE-GOLD & CEDAR VESTIBULE PORTICO projecting over street entrance (ZERO glass!)
    b.chamfer_box((0.0, -hd - 1.65, 4.35), (8.4, 3.3, 0.42), cut=0.08, mat="cdi2_champagne_gold", bucket="monolith")
    b.box((0.0, -hd - 1.65, 4.12), (7.6, 2.8, 0.06), "cdi_cedar_soffit", bucket="raw")
    b.box((0.0, -hd - 3.30, 4.32), (7.6, 0.06, 0.07), "cdi2_emi_gold", bucket="raw")
    for sx in (-1.0, 1.0):
        b.box((sx * 3.2, -hd - 2.80, 2.05), (0.16, 0.16, 4.15), "cdi2_champagne_gold", bucket="mech")
        b.add_opaque_tension_balustrade((sx * 3.2, -hd - 0.10, 0.0), (sx * 3.2, -hd - 2.80, 0.0), height=1.10, post_mat="cdi2_champagne_gold", rail_mat="cdi2_champagne_gold", emi_mat="cdi2_emi_gold")
    b.add_backed_sign((0.0, -hd - 3.36, 4.65), 4.2, 0.68, atlas="signage", region="hydro_dome_a",
                      facing="-Y", frame_mat="cdi2_champagne_gold", emi_mat="cdi2_emi_gold")

    # East, West & North Limestone Walls dressed with vertical champagne-gold sconces & fluted pilasters
    b.box((0.0, +hd - WALL_T * 0.5, H * 0.5), (W, WALL_T, H), "cdi2_travertine_fluted", bucket="monolith")
    for sx, face in ((-1.0, "-X"), (+1.0, "+X")):
        b.add_wall_with_openings(
            (sx * (hw - WALL_T * 0.5), 0.0, 0.0), D - WALL_T * 2, H, thick=WALL_T, facing=face,
            openings=[
                {"pos": -2.4, "w": 4.4, "z0": 4.8, "z1": 8.4, "kind": "window", "mullions": 1},
                {"pos": +3.2, "w": 4.4, "z0": 4.8, "z1": 8.4, "kind": "window", "mullions": 1},
            ],
            wall_mat="cdi2_travertine_fluted", frame_mat="cdi2_champagne_gold", glass_mat=None, emi_mat="cdi2_emi_gold",
        )
    # Backlit fluted marble feature wall behind West concierge desk
    for fy in (-2.4, -1.2, 0.0, +1.2, +2.4):
        b.box((-hw + 0.44, fy, 2.2), (0.18, 0.64, 4.2), "cdi2_marble_veined", bucket="struct")
        b.box((-hw + 0.54, fy + 0.42, 2.2), (0.04, 0.05, 3.6), "cdi2_emi_gold", bucket="raw")

    # 3. GROUND LOBBY BOUTIQUE FURNISHINGS (`Z = 0.0 m`)!
    # Curved Marble Concierge Desk (West)
    b.include_part(
        mkl.build_mkl_curved_reception_counter_4m, loc=(-6.6, +0.2, 0.0), rot_deg=(0.0, 0.0, +90.0), scale=1.05,
        mat_remap={"mkl_pearl_ceramic": "cdi2_marble_veined", "mk_ceramic_tile": "cdi2_marble_veined", "mkl_warm_timber": "cdi2_champagne_gold"},
    )
    # Central Sculptural Circular Marble Indoor Garden Planter w/ Thriving Indoor Tree & Palms!
    b.cylinder((0.0, -1.6, 0.34), 2.15, 0.68, "cdi2_marble_veined", segs=24, bucket="struct")
    b.ring((0.0, -1.6, 0.70), 2.22, 1.88, 0.09, "cdi2_champagne_gold", segs=24, bucket="plate")
    b.cylinder((0.0, -1.6, 0.58), 1.90, 0.14, "mkl_soil_mulch", segs=20, bucket="raw")
    b.ring((0.0, -1.6, 0.20), 2.20, 2.16, 0.05, "cdi2_emi_gold", segs=24, bucket="raw")
    b.include_part(mkf.build_mkf_sculpted_planter_tree, loc=(0.0, -1.6, 0.58), scale=1.22)
    # Plush Velvet Seating Clusters (Burgundy on West-South, Emerald on East-South!)
    b.include_part(mkl.build_mkl_lounge_sofa_curved, loc=(-5.8, -5.6, 0.0), rot_deg=(0.0, 0.0, +36.0), scale=0.96,
                   mat_remap={"mkl_fabric_cream": "cdi2_velvet_burgundy", "mkl_fabric_slate": "cdi2_velvet_burgundy"})
    b.include_part(mkl.build_mkl_holo_coffee_table, loc=(-4.8, -4.4, 0.0), rot_deg=(0.0, 0.0, +36.0), scale=0.92)
    b.include_part(mkl.build_mkl_lounge_sofa_curved, loc=(+6.0, -5.6, 0.0), rot_deg=(0.0, 0.0, -36.0), scale=0.96,
                   mat_remap={"mkl_fabric_cream": "cdi2_velvet_emerald", "mkl_fabric_slate": "cdi2_velvet_emerald"})
    b.include_part(mkl.build_mkl_holo_coffee_table, loc=(+5.0, -4.4, 0.0), rot_deg=(0.0, 0.0, -36.0), scale=0.92)
    b.include_part(mkl.build_mkl_potted_palm_planter, loc=(-8.4, -7.4, 0.0), scale=0.98)
    b.include_part(mkl.build_mkl_potted_palm_planter, loc=(+8.4, -7.4, 0.0), scale=0.98)

    # 4. SHOWSTOPPING FLOATING CURVED FEATURE STAIRCASE (`Z = 0.0 -> +4.5 m`) -> CHAMPAGNE LOUNGE TERRACE!
    # Sweeping 2.25m wide curved floating staircase centered at (+3.2, +1.8), sweeping -75 deg -> +88 deg cleanly!
    b.add_curved_stair_flight(
        (+3.2, +1.8), r_inner=2.35, r_outer=4.60, ang_start_deg=-75.0, ang_end_deg=+88.0,
        z0=0.0, z1=4.5, n_steps=22,
        tread_mat="cdi2_marble_veined", stringer_mat="cdi2_champagne_gold",
        rail_mat="cdi2_champagne_gold", emi_mat="cdi2_emi_gold",
    )
    # Champagne Lounge Mezzanine Terrace Deck (`Z = +4.5 m`, North & West sweeping terrace!)
    b.chamfer_box((-1.6, +6.6, 4.34), (16.0, 4.2, 0.34), cut=0.08, mat="cdi2_marble_veined", bucket="monolith")
    b.box((-1.6, +6.6, 4.14), (15.4, 3.8, 0.06), "cdi_cedar_soffit", bucket="raw")
    b.chamfer_box((-7.0, +0.4, 4.34), (5.2, 8.6, 0.34), cut=0.08, mat="cdi2_marble_veined", bucket="monolith")
    b.box((-7.0, +0.4, 4.14), (4.8, 8.2, 0.06), "cdi_cedar_soffit", bucket="raw")
    # Support fluted marble columns + 100% opaque champagne-gold tension-cable balcony rail!
    for cx, cy in ((-4.6, -3.4), (-4.6, +4.7), (+0.6, +4.7)):
        b.cylinder((cx, cy, 2.15), 0.26, 4.30, "cdi2_marble_veined", segs=16, bucket="smooth")
        b.ring((cx, cy, 4.05), 0.34, 0.25, 0.14, "cdi2_champagne_gold", segs=16, bucket="mech")
    b.add_opaque_tension_balustrade((-4.44, +4.54, 4.52), (+2.30, +4.54, 4.52), height=1.06, post_mat="cdi2_champagne_gold", rail_mat="cdi2_champagne_gold", emi_mat="cdi2_emi_gold")
    b.box((-1.2, +4.50, 4.38), (7.0, 0.06, 0.06), "cdi2_emi_gold", bucket="raw")
    b.add_opaque_tension_balustrade((-4.44, -3.80, 4.52), (-4.44, +4.54, 4.52), height=1.06, post_mat="cdi2_champagne_gold", rail_mat="cdi2_champagne_gold", emi_mat="cdi2_emi_gold")
    # Champagne Lounge Terrace Furnishings (`Z = +4.52 m`)!
    b.include_part(
        mkf.build_mkf_cantina_bar_module_4m, loc=(-7.4, +6.8, 4.52), scale=0.98,
        mat_remap={"mkf_weathered_wood": "cdi2_marble_veined", "mkf_brass_copper": "cdi2_champagne_gold"},
    )
    b.include_part(mkl.build_mkl_lounge_sofa_curved, loc=(-1.2, +6.9, 4.52), scale=0.92,
                   mat_remap={"mkl_fabric_cream": "cdi2_velvet_burgundy", "mkl_fabric_slate": "cdi2_velvet_burgundy"})
    b.include_part(mkl.build_mkl_holo_coffee_table, loc=(-1.2, +5.6, 4.52), scale=0.88)
    b.include_part(mkl.build_mkl_lounge_sofa_curved, loc=(-7.2, -1.2, 4.52), rot_deg=(0.0, 0.0, +90.0), scale=0.88,
                   mat_remap={"mkl_fabric_cream": "cdi2_velvet_emerald", "mkl_fabric_slate": "cdi2_velvet_emerald"})
    b.include_part(mkl.build_mkl_potted_palm_planter, loc=(-7.6, +3.6, 4.52), scale=0.88)

    # 5. Coffered Grand Hotel Atrium Ceiling w/ Twin Halo Ring Chandeliers (omitted when cutaway_roof=True!)
    if not cutaway_roof:
        b.box((0.0, 0.0, H - 0.17), (W + 0.2, D + 0.2, 0.34), "cdi2_travertine_fluted", bucket="monolith")
        b.box((0.0, -1.6, H - 0.38), (12.4, 10.6, 0.14), "cdi_cedar_soffit", bucket="struct")
        b.include_part(mkl.build_mkl_ring_chandelier_4m, loc=(-2.8, -2.2, H - 0.42), scale=1.08)
        b.include_part(mkl.build_mkl_ring_chandelier_4m, loc=(+2.8, -2.2, H - 0.42), scale=1.08)
    else:
        for sy in (-hd + WALL_T * 0.5, +hd - WALL_T * 0.5):
            b.box((0.0, sy, H + 0.04), (W, WALL_T + 0.04, 0.06), "cdi2_emi_gold", bucket="raw")

    # 6. Wave 5B Tier-3 AAA Luxury Hotel Detail Pass (marble column flanges, gold portals, ceiling coffers, HVAC)
    cdi.add_tier3_interior_shell_dress(
        b, W=W, D=D, H=H, Z2=4.5, cutaway_roof=cutaway_roof,
        palette_overrides={"hull": "cdi2_marble_veined", "brass": "cdi2_champagne_gold", "accent": "cdi2_champagne_gold", "emi_warm": "cdi2_emi_gold"},
        baseboard_mat="cdi_terrazzo_dark", wainscot_mat="cdi2_champagne_gold", duct_mat="cdi_slate_titanium",
        emi_key="emi_warm", emi_slot="cdi2_emi_gold",
        front_door=(0.0, 4.8, 4.0),
        column_bases=[(-4.6, -3.4, 0.0), (-4.6, +4.7, 0.0), (+0.6, +4.7, 0.0)],
        mfd_tile="weather_atmo",
    )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi2_champagne_gold")


# ---------------------------------------------------------------------------
# 12. `cdi2_interior_underground_tram_station_24m` (24×18×12.0m, Z = 0 -> -6.0m Subterranean!)
# ---------------------------------------------------------------------------
def build_cdi2_interior_underground_tram_station_24m(
    b: CityDiversityBuilderW2, *, cutaway_roof: bool = False,
) -> None:
    """Open street-level glass-and-titanium entrance pavilion with wide escalators + stairs
    DESCENDING CLEANLY UNDERGROUND TO Z = -6.0 m, opening onto a sleek illuminated subterranean
    sci-fi tram/maglev boarding platform with ticket turnstiles, automated glass platform screen
    doors, benches, arrival screens & maglev tram car (ZERO road cars!)."""
    W, D = 24.0, 18.0
    hw, hd = W * 0.5, D * 0.5
    Z_PLAT = -6.0
    Z_TOP = +5.8

    # 1. Deep Hollow Subterranean Retaining Pit & Base Plinth (`Z = -7.2 .. -6.2 m`, OPEN TOP at Z = 0.0 m!)
    #    CRITICAL: NEVER cap at Z = 0.0 m so the entire 24×18m subterranean escalator shaft & -6.0m platform stay 100% OPEN!
    b.chamfer_box((0.0, 0.0, -6.78), (W + 0.70, D + 0.70, 1.15), cut=0.28, mat="cdi_brutalist_concrete", bucket="mega")
    # Outer battered concrete retaining jacket around subterranean walls (strictly perimeter shells, zero top cap!)
    b.box((0.0, -hd - 0.18, Z_PLAT * 0.5), (W + 0.72, 0.36, abs(Z_PLAT)), "cdi_brutalist_concrete", bucket="monolith")
    b.box((0.0, +hd + 0.18, Z_PLAT * 0.5), (W + 0.72, 0.36, abs(Z_PLAT)), "cdi_brutalist_concrete", bucket="monolith")
    for sx in (-1.0, 1.0):
        b.box((sx * (hw + 0.18), 0.0, Z_PLAT * 0.5), (0.36, D, abs(Z_PLAT)), "cdi_brutalist_concrete", bucket="monolith")
    # Subterranean Retaining Pit Floor at exact `Z = -6.0 m` (honed granite boarding platform!)
    b.box((0.0, -0.6, Z_PLAT - 0.18), (W - 0.4, D - 1.6, 0.36), "cdi2_tram_platform_stone", bucket="monolith")
    # High-visibility yellow tactile safety platform edge strip along `Y = +7.05 m`
    b.box((0.0, +7.05, Z_PLAT + 0.015), (W - 1.2, 0.34, 0.025), "mk_hazard_yellow", bucket="raw")
    b.box((0.0, +6.82, Z_PLAT + 0.018), (W - 1.2, 0.06, 0.02), "cdi_emi_cyan", bucket="raw")

    # Subterranean Chamber Retaining Walls (`Z = -6.0 .. 0.0 m`) — glossy ceramic-titanium panels + structural tunnel ribs!
    b.box((0.0, -hd + 0.22, Z_PLAT * 0.5), (W, 0.44, abs(Z_PLAT)), "cdi2_tram_ceramic_wall", bucket="monolith")
    b.box((0.0, +hd - 0.22, Z_PLAT * 0.5), (W, 0.44, abs(Z_PLAT)), "cdi_gunmetal_diagrid", bucket="monolith")
    for sx in (-1.0, 1.0):
        b.box((sx * (hw - 0.22), 0.0, Z_PLAT * 0.5), (0.44, D, abs(Z_PLAT)), "cdi2_tram_ceramic_wall", bucket="monolith")
        # Illuminated sleek architectural tunnel ribs descending along subterranean side walls!
        for ry in (-6.8, -3.4, 0.0, +3.4, +6.6):
            b.chamfer_box((sx * (hw - 0.56), ry, Z_PLAT * 0.5), (0.42, 0.48, abs(Z_PLAT)), cut=0.05, mat="cdi_slate_titanium", bucket="struct")
            b.box((sx * (hw - 0.78), ry, Z_PLAT + 3.2), (0.05, 0.08, 4.4), "cdi_emi_cyan", bucket="raw")
        # Horizontal glowing warm & cyan guide bands along subterranean walls
        b.box((sx * (hw - 0.48), 0.0, Z_PLAT + 1.15), (0.06, D - 1.2, 0.07), "cdi_emi_warm", bucket="raw")
        b.box((sx * (hw - 0.48), 0.0, -0.35), (0.06, D - 1.2, 0.08), "cdi_emi_cyan", bucket="raw")

    # 2. STREET-LEVEL CONCOURSE DECK (`Z = 0.0 m`, South half `Y in [-9.0 .. -2.2]` + narrow perimeter side galleries!)
    b.chamfer_box((0.0, -5.6, -0.18), (W - 0.2, 6.8, 0.36), cut=0.06, mat="cdi_terrazzo_light", bucket="monolith")
    b.box((0.0, -5.6, -0.38), (W - 1.0, 6.2, 0.06), "cdi_cedar_soffit", bucket="raw")
    # Glowing cyan floor edge ribbon overlooking the dramatic subterranean escalator shaft!
    b.box((0.0, -2.22, -0.02), (W - 1.0, 0.08, 0.08), "cdi_emi_cyan", bucket="raw")
    # 100% Opaque tension-cable safety guardrails along the `Y = -2.2 m` overhang edge (cleanly split around escalators & stair!)
    for gx, gw in ((-8.6, 5.8), (+7.8, 6.6)):
        b.add_opaque_tension_balustrade(
            (gx - gw * 0.5, -2.24, 0.02), (gx + gw * 0.5, -2.24, 0.02),
            height=1.08, post_mat="cdi_slate_titanium", rail_mat="cdi_pearl_titanium", emi_mat="cdi_emi_cyan",
        )

    # 3. OPEN STREET-LEVEL TITANIUM ENTRANCE PAVILION (`Z = 0.0 .. +5.8 m`, ZERO glass!)
    b.add_wall_with_openings(
        (0.0, -hd + WALL_T * 0.5, 0.0), W, 5.2, thick=WALL_T, facing="-Y",
        openings=[
            {"pos": -7.6, "w": 6.4, "z0": 0.35, "z1": 4.4, "kind": "window", "mullions": 2},
            {"pos":  0.0, "w": 7.2, "z0": 0.0,  "z1": 4.2, "kind": "door"},
            {"pos": +7.6, "w": 6.4, "z0": 0.35, "z1": 4.4, "kind": "window", "mullions": 2},
        ],
        wall_mat="cdi_pearl_titanium", frame_mat="cdi_slate_titanium", glass_mat=None, emi_mat="cdi_emi_cyan",
    )
    # Open Nanite-safe louvered East, West & North pavilion walls so street plaza stays cleanly visible!
    for sx, face in ((-1.0, "-X"), (+1.0, "+X")):
        b.add_wall_with_openings(
            (sx * (hw - WALL_T * 0.5), 0.0, 0.0), D - WALL_T * 2, 5.2, thick=WALL_T, facing=face,
            openings=[
                {"pos": -4.2, "w": 7.4, "z0": 0.35, "z1": 4.4, "kind": "window", "mullions": 2},
                {"pos": +4.2, "w": 7.4, "z0": 0.35, "z1": 4.4, "kind": "window", "mullions": 2},
            ],
            wall_mat="cdi_pearl_titanium", frame_mat="cdi_slate_titanium", glass_mat=None, emi_mat="cdi_emi_cyan",
        )
    b.add_wall_with_openings(
        (0.0, +hd - WALL_T * 0.5, 0.0), W, 5.2, thick=WALL_T, facing="+Y",
        openings=[
            {"pos": -6.0, "w": 8.6, "z0": 0.40, "z1": 4.4, "kind": "window", "mullions": 3},
            {"pos": +6.0, "w": 8.6, "z0": 0.40, "z1": 4.4, "kind": "window", "mullions": 3},
        ],
        wall_mat="cdi_pearl_titanium", frame_mat="cdi_slate_titanium", glass_mat=None, emi_mat="cdi_emi_cyan",
    )
    # Dramatic cantilevered street-level transit entrance canopy + glowing `SECTOR 07 TRANSIT` marquee!
    b.chamfer_box((0.0, -hd - 1.50, 4.55), (11.6, 3.0, 0.40), cut=0.08, mat="cdi_pearl_titanium", bucket="monolith")
    b.box((0.0, -hd - 1.50, 4.33), (10.6, 2.4, 0.06), "cdi_emi_cyan", bucket="raw")
    b.add_backed_sign((0.0, -hd - 3.04, 4.86), 5.2, 0.82, atlas="signage", region="sector_07_transit",
                      facing="-Y", frame_mat="cdi_slate_titanium", emi_mat="cdi_emi_cyan")

    # Street-Level Ticket Turnstiles & Automated Fare Kiosks (`Z = 0.0 m`)!
    b.add_ticket_turnstile_row((-0.4, -5.6, 0.0), n_lanes=4, lane_w=1.80, rot_z_deg=0.0, opaque_wings=True)
    b.include_part(mkl.build_mkl_holo_directory_kiosk, loc=(-8.4, -6.2, 0.0), scale=1.0)
    b.include_part(mkl.build_mkl_holo_directory_kiosk, loc=(+8.4, -6.2, 0.0), scale=1.0)
    b.include_part(mkl.build_mkl_potted_palm_planter, loc=(-10.2, -7.4, 0.0), scale=0.92)
    b.include_part(mkl.build_mkl_potted_palm_planter, loc=(+10.2, -7.4, 0.0), scale=0.92)

    # 4. WIDE ILLUMINATED ESCALATORS + GRAND STAIR DESCENDING CLEANLY `Z = 0.0 -> -6.0 m` (100% opaque rails!)
    b.add_escalator_flight((-4.2, +4.8), Z_PLAT, 0.0, 7.0, 2.0, rot_z_deg=180.0, emi_mat="cdi_emi_cyan", glass_balustrade=False)
    b.add_escalator_flight((-1.2, +4.8), Z_PLAT, 0.0, 7.0, 2.0, rot_z_deg=180.0, emi_mat="cdi_emi_emerald", glass_balustrade=False)
    b.add_walkable_stair_flight(
        (+2.6, +4.8), Z_PLAT, 0.0, 7.0, 2.6, rot_z_deg=180.0,
        tread_mat="cdi_terrazzo_light", stringer_mat="cdi_slate_titanium",
        rail_mat="cdi_pearl_titanium", glass_rail=False, emi_mat="cdi_emi_cyan",
    )

    # 5. SUBTERRANEAN BOARDING PLATFORM (`Z = -6.0 m`): AUTOMATED TITANIUM PLATFORM SCREEN DOORS + MAGLEV TRAM!
    b.box((0.0, +7.35, Z_PLAT + 3.55), (W - 0.8, 0.42, 0.46), "cdi_pearl_titanium", bucket="struct")
    b.box((0.0, +7.12, Z_PLAT + 3.36), (W - 1.6, 0.06, 0.08), "cdi_emi_cyan", bucket="raw")
    pier_xs = (-10.8, -8.8, -4.8, -2.0, +2.0, +4.8, +8.8, +10.8)
    for px in pier_xs:
        b.chamfer_box((px, +7.35, Z_PLAT + 1.75), (0.36, 0.34, 3.50), cut=0.04, mat="cdi_slate_titanium", bucket="struct")
    # Parted opaque titanium boarding doors with illuminated emerald/cyan safety edges (ZERO glass!)
    for gx in (-6.8, 0.0, +6.8):
        for dsx in (-1.25, +1.25):
            b.chamfer_box((gx + dsx, +7.35, Z_PLAT + 0.62), (1.35, 0.06, 1.18), cut=0.015, mat="cdi_pearl_titanium", bucket="plate")
            b.box((gx + dsx, +7.35, Z_PLAT + 3.04), (1.35, 0.06, 0.16), "cdi_slate_titanium", bucket="mech")
        b.box((gx, +7.12, Z_PLAT + 3.22), (3.4, 0.06, 0.14), "cdi_emi_emerald", bucket="raw")
        b.box((gx, +7.35, Z_PLAT + 1.15), (3.6, 0.08, 0.06), "cdi_emi_cyan", bucket="raw")
    # Fixed open titanium-and-chrome safety screen rails between boarding bays
    for fx in (-9.8, -3.4, +3.4, +9.8):
        b.chamfer_box((fx, +7.35, Z_PLAT + 0.62), (2.4, 0.08, 1.18), cut=0.015, mat="cdi_slate_titanium", bucket="plate")
        for hc in (1.65, 2.25, 2.85):
            b.tube((fx - 1.15, +7.35, Z_PLAT + hc), (fx + 1.15, +7.35, Z_PLAT + hc), 0.014, "mk_chrome", segs=8, bucket="smooth")

    # SLEEK FUTURISTIC SCI-FI MAGLEV TRAM CAR & GUIDEWAY cleanly visible behind PSDs (`Y = +8.15 m`)!
    b.box((0.0, +8.15, Z_PLAT - 0.45), (W - 0.8, 1.45, 0.24), "cdi_gunmetal_diagrid", bucket="struct")
    b.box((0.0, +7.85, Z_PLAT - 0.30), (W - 1.0, 0.14, 0.08), "cdi_emi_cyan", bucket="raw")
    b.chamfer_box((0.0, +8.20, Z_PLAT + 1.55), (21.6, 1.18, 2.85), cut=0.22, mat="cdi_pearl_titanium", bucket="monolith")
    b.box((0.0, +7.60, Z_PLAT + 1.75), (20.4, 0.08, 1.12), "cdi_dark_recess", bucket="plate")
    b.box((0.0, +7.58, Z_PLAT + 0.92), (20.6, 0.08, 0.14), "cdi2_lab_cobalt_accent", bucket="plate")
    b.box((0.0, +7.58, Z_PLAT + 2.48), (20.6, 0.08, 0.08), "cdi_emi_cyan", bucket="raw")

    # Subterranean Platform Benches, Arrival Departure Boards & Info Kiosks (`Z = -6.0 m`)!
    b.add_lounge_seating_row((-8.6, +4.4, Z_PLAT), n_seats=4, rot_z_deg=0.0, seat_mat="cdi2_lab_cobalt_accent")
    b.add_lounge_seating_row((+8.6, +4.4, Z_PLAT), n_seats=4, rot_z_deg=0.0, seat_mat="cdi2_lab_cobalt_accent")
    b.include_part(mkl.build_mkl_holo_directory_kiosk, loc=(-8.8, +0.8, Z_PLAT), rot_deg=(0.0, 0.0, +90.0), scale=0.96)
    b.include_part(mkl.build_mkl_holo_directory_kiosk, loc=(+8.8, +0.8, Z_PLAT), rot_deg=(0.0, 0.0, -90.0), scale=0.96)
    # 3 Suspended Double-Sided Backlit Subterranean Maglev Arrival Screens facing straight up the escalators!
    b.add_backed_sign((0.0, +4.6, Z_PLAT + 4.35), 4.8, 1.68, atlas="ui", region="flight_departures",
                      facing="-Y", double_sided=True, frame_mat="cdi_gunmetal_diagrid", emi_mat="cdi_emi_cyan", depth=0.22)
    b.add_backed_sign((-7.0, +4.6, Z_PLAT + 4.35), 3.4, 1.45, atlas="ui", region="nav_starchart",
                      facing="-Y", double_sided=True, frame_mat="cdi_gunmetal_diagrid", emi_mat="cdi_emi_cyan", depth=0.18)
    b.add_backed_sign((+7.0, +4.6, Z_PLAT + 4.35), 3.4, 1.45, atlas="ui", region="weather_atmo",
                      facing="-Y", double_sided=True, frame_mat="cdi_gunmetal_diagrid", emi_mat="cdi_emi_cyan", depth=0.18)

    # 6. Sweeping Titanium Sun-Louver Street Pavilion Roof (omitted cleanly in cutaway_roof=True — ZERO glass!)
    if not cutaway_roof:
        for rx in (-10.8, -5.4, 0.0, +5.4, +10.8):
            b.beam((rx, -hd + 0.3, 5.1), (rx, 0.0, Z_TOP), 0.30, 0.42, "cdi_pearl_titanium", bucket="struct")
            b.beam((rx, 0.0, Z_TOP), (rx, +hd - 0.3, 5.1), 0.30, 0.42, "cdi_pearl_titanium", bucket="struct")
        for ly in (-6.8, -4.4, -2.0, +2.0, +4.4, +6.8):
            tilt = math.radians(16.0 if ly < 0 else -16.0)
            b.box((0.0, ly, 5.45), (W + 0.1, 0.65, 0.09), "cdi_pearl_titanium", bucket="mech", rot=(tilt, 0.0, 0.0))
        b.chamfer_box((0.0, 0.0, Z_TOP + 0.06), (W + 0.2, 1.15, 0.26), cut=0.05, mat="cdi_slate_titanium", bucket="struct")
        # Crisp bright linear LED light coves under roof ribs illuminating both street deck & -6m platform!
        b.box((0.0, -3.6, 5.15), (W - 2.0, 0.18, 0.09), "cdi_emi_warm", bucket="raw")
        b.box((0.0, +3.6, 5.15), (W - 2.0, 0.18, 0.09), "cdi_emi_cyan", bucket="raw")
        # Hanging vertical support rods for subterranean arrival boards
        for hx in (-7.8, -6.2, -1.8, +1.8, +6.2, +7.8):
            b.tube((hx, +4.6, Z_PLAT + 5.25), (hx, +4.6, 5.10), 0.04, "cdi_slate_titanium", segs=8, bucket="smooth")
    else:
        for sy in (-hd + WALL_T * 0.5, +hd - WALL_T * 0.5):
            b.box((0.0, sy, 5.24), (W, WALL_T + 0.04, 0.06), "cdi_emi_cyan", bucket="raw")

    # 7. Wave 6C Tier-3 Practical Underground Transit Pass (portal hardware, subterranean vents, valves, drains & corner relief!)
    cdi.add_tier3_stratified_building_dress(
        b, W=W, D=D, H=Z_TOP, wealth_tier="mid_tier",
        palette_overrides={"hull": "cdi2_tram_ceramic_wall", "frame": "cdi_slate_titanium", "accent": "cdi2_lab_cobalt_accent"},
        portals=[(0.0, -hd + WALL_T * 0.5, 0.0, 7.2, 4.2)],
        corner_wall_x=hw, corner_wall_y=hd, corner_height=5.0,
        rear_service_door=False, mfd_tile="flight_departures",
    )
    ad = cdi.make_cdi_t3_adapter(b, palette_overrides={"hull": "cdi2_tram_ceramic_wall", "accent": "cdi2_lab_cobalt_accent"})
    # Subterranean platform tunnel ventilation grilles, emergency standpipe valves, MFD diagnostic bezel & platform drain trench
    for sx in (-1.0, 1.0):
        rot_w = (0.0, 0.0, math.pi * 0.5 if sx < 0 else -math.pi * 0.5)
        for ly in (-3.4, +3.4):
            t3.add_angled_louver_vent_grille(
                ad, center=(sx * (hw - 0.50), ly, Z_PLAT + 3.45),
                width=1.05, height=0.44, depth=0.068, blade_count=7, angle_deg=26.0,
                rot=rot_w, frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="chrome",
            )
        t3.add_cable_gland_junction_box(
            ad, center=(sx * (hw - 0.48), +5.6, Z_PLAT + 1.85),
            width=0.28, height=0.22, depth=0.09, glands_bottom=3, glands_side=1,
            rot=rot_w, box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
        )
    t3.add_rotary_handwheel_valve(
        ad, center=(-hw + 0.52, -5.2, Z_PLAT + 1.45), radius=0.13, spokes=5, stem_h=0.12,
        rot=(0.0, math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome", nut_mat="brass",
    )
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(+hw - 0.50, -5.2, Z_PLAT + 1.55), width=0.48, height=0.32, depth=0.065,
        tile="flight_departures", hood_depth=0.045, rot=(0.0, 0.0, -math.pi * 0.5),
        bezel_mat="gunmetal", recess_mat="dark", key_mat="ceramic", led_mat="emi_cyan",
    )
    t3.add_grated_trench_frame(
        ad, center=(0.0, +6.35, Z_PLAT - 0.02), length=8.4, width=0.34, depth=0.05, bar_pitch=0.08,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_slate_titanium")


# ===========================================================================
# CANONICAL 12-MODULE WAVE 2 CATALOG (WITH PORTALS & WALK-NET METADATA!)
# ===========================================================================
CDI2_CATALOG: list[dict[str, Any]] = [
    # --- Group A: 6 Brand-New Contrasting Urban Building Silhouettes (Zero Overlap with Wave 1!) ---
    {
        "id": "cdi2_civic_courthouse_hall_36m",
        "group": "A_diverse_silhouettes_w2",
        "culture_tier": "concord_civic_monumental",
        "footprint_m": [36.0, 30.0, 36.0],
        "builder": build_cdi2_civic_courthouse_hall_36m,
        "supports_cutaway": False,
        "portals": [
            {"id": "rotunda_arch_south", "pos": [0.0, -10.4, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 6.4, "height_m": 5.8},
        ],
        "floor_z_levels": [0.0],
        "desc": "36×30×36m Monumental Andor/Coruscant Concord Tribunal Hall w/ inward-battered travertine & charcoal-titanium chamfered mega-buttresses, recessed trapezoidal bronze-and-glass illuminated entry portal, cyan/amber light reveals, cantilevered stepped prow crown w/ holo-emblem plinth & open marble rotunda foyer",
    },
    {
        "id": "cdi2_botanical_greenhouse_tower_32m",
        "group": "A_diverse_silhouettes_w2",
        "culture_tier": "eco_luxury_concord",
        "footprint_m": [32.0, 28.0, 52.0],
        "builder": build_cdi2_botanical_greenhouse_tower_32m,
        "supports_cutaway": False,
        "portals": [
            {"id": "botanical_lobby_south", "pos": [0.0, -13.1, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 5.6, "height_m": 4.4},
        ],
        "floor_z_levels": [0.0],
        "desc": "32×28×52m Stepped eco-luxury conservatory tower w/ sweeping curved glass-and-titanium atrium vaults, visible multi-storey sky-garden terraces & open botanical lobby",
    },
    {
        "id": "cdi2_modular_container_flats_32m",
        "group": "A_diverse_silhouettes_w2",
        "culture_tier": "working_class_docks",
        "footprint_m": [32.0, 22.0, 32.0],
        "builder": build_cdi2_modular_container_flats_32m,
        "supports_cutaway": False,
        "portals": [
            {"id": "arcade_west",   "pos": [-7.4, -8.2, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 6.4, "height_m": 4.2},
            {"id": "arcade_center", "pos": [0.0,  -8.2, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 6.4, "height_m": 4.2},
            {"id": "arcade_east",   "pos": [+7.4, -8.2, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 6.4, "height_m": 4.2},
        ],
        "floor_z_levels": [0.0],
        "desc": "32×22×32m Modular chamfered sci-fi alloy hab-pod stack w/ staggered cantilevered octagonal brushed-composite orbital living capsules (teal, ochre, slate, rust-ceramic), panoramic viewports, thermal-louver end-caps, magnetic docking latches, diagonal exo-truss w/ gantry crane, suspended mesh walkways, vertical holo-blades & open courtyard arcade",
    },
    {
        "id": "cdi2_cantilever_research_lab_32m",
        "group": "A_diverse_silhouettes_w2",
        "culture_tier": "high_tech_aerospace",
        "footprint_m": [32.0, 28.0, 44.0],
        "builder": build_cdi2_cantilever_research_lab_32m,
        "supports_cutaway": False,
        "portals": [
            {"id": "research_atrium_south", "pos": [+8.2, -11.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 5.0, "height_m": 4.2},
        ],
        "floor_z_levels": [0.0],
        "desc": "32×28×44m Dramatic asymmetric cantilevered aerospace lab overhanging a glazed ground plaza by 10m w/ white ceramic-titanium cladding, rooftop dish arrays & open atrium",
    },
    {
        "id": "cdi2_artdeco_residential_crescent_32m",
        "group": "A_diverse_silhouettes_w2",
        "culture_tier": "upscale_residential_artdeco",
        "footprint_m": [32.0, 24.0, 40.0],
        "builder": build_cdi2_artdeco_residential_crescent_32m,
        "supports_cutaway": False,
        "portals": [
            {"id": "curved_portico_south", "pos": [0.0, -9.2, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 5.2, "height_m": 4.4},
        ],
        "floor_z_levels": [0.0],
        "desc": "32×24×40m Sweeping curved crescent-arc Art Deco apartment palace w/ vertical warm limestone fins, recessed champagne-gold Juliet balconies, stepped crown & open portico lobby",
    },
    {
        "id": "cdi2_weathered_foundry_brewery_32m",
        "group": "A_diverse_silhouettes_w2",
        "culture_tier": "industrial_heritage",
        "footprint_m": [32.0, 26.0, 28.0],
        "builder": build_cdi2_weathered_foundry_brewery_32m,
        "supports_cutaway": False,
        "portals": [
            {"id": "taproom_west",  "pos": [-6.8, -12.68, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 4.8, "height_m": 3.8},
            {"id": "loading_east",  "pos": [+7.2, -12.68, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 5.4, "height_m": 4.0},
        ],
        "floor_z_levels": [0.0],
        "desc": "32×26×28m Grounded hard-sci-fi industrial thermal-foundry & synth-taproom loft w/ cast brutalist gunmetal concrete & sloped weathered steel bulkhead ribs, recessed beveled armored clerestory glazing w/ warm orange forge glow, pressurized spherical & cylindrical cryo-fermentation tanks on welded steel cradles, angled twin armored exhaust heat-exchanger stacks w/ louver fins, blast-hooded loading bay & illuminated synth-taproom entry",
    },
    # --- Group B: 6 MORE True Enterable Walkable Multi-Floor Interiors ---
    {
        "id": "cdi2_interior_starport_customs_lounge_24m",
        "group": "B_walkable_interiors_w2",
        "culture_tier": "concord_starport_transit",
        "footprint_m": [24.0, 18.0, 9.0],
        "builder": build_cdi2_interior_starport_customs_lounge_24m,
        "supports_cutaway": True,
        "portals": [
            {"id": "concourse_south", "pos": [0.0, -8.83, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 5.0, "height_m": 3.8},
            {"id": "gate_north",      "pos": [0.0, +8.83, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": 4.6, "height_m": 3.6},
        ],
        "floor_z_levels": [0.0, 4.4],
        "stair_links": [{"from": [9.8, -2.0, 0.0], "to": [9.8, +3.6, 4.4], "width_m": 2.2}],
        "desc": "24×18×9m 2F walkable starport customs & departure lounge w/ 5m double portals, twin scanner arches, ticket counter, lounge seating, giant PRT-03 boards & Z=+4.4m mezzanine",
    },
    {
        "id": "cdi2_interior_bounty_armory_guild_16m",
        "group": "B_walkable_interiors_w2",
        "culture_tier": "tactical_mercenary_guild",
        "footprint_m": [16.0, 16.0, 8.0],
        "builder": build_cdi2_interior_bounty_armory_guild_16m,
        "supports_cutaway": True,
        "portals": [
            {"id": "guild_entry_south", "pos": [0.0, -7.83, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 3.4, "height_m": 3.2},
        ],
        "floor_z_levels": [0.0, 4.0],
        "stair_links": [{"from": [5.8, +0.8, 0.0], "to": [5.8, +6.0, 4.0], "width_m": 2.15}],
        "desc": "16×16×8m 2F moody tactical Bounty Armory Guild Hall w/ armored doorway, mkh weapon racks, EVA lockers, glowing NAV-01 holo briefing table, contract wall & Z=+4m balcony",
    },
    {
        "id": "cdi2_interior_covered_market_bazaar_24m",
        "group": "B_walkable_interiors_w2",
        "culture_tier": "mixed_civic_bazaar",
        "footprint_m": [24.0, 20.0, 11.0],
        "builder": build_cdi2_interior_covered_market_bazaar_24m,
        "supports_cutaway": True,
        "portals": [
            {"id": "bazaar_south", "pos": [0.0, -9.83, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 5.4, "height_m": 4.0},
            {"id": "bazaar_north", "pos": [0.0, +9.83, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": 5.4, "height_m": 4.0},
        ],
        "floor_z_levels": [0.0, 4.0],
        "stair_links": [
            {"from": [-3.2, +8.35, 0.0], "to": [-8.2, +8.35, 4.0], "width_m": 2.05},
            {"from": [+3.2, +8.35, 0.0], "to": [+8.2, +8.35, 4.0], "width_m": 2.05},
        ],
        "desc": "24×20×11m 2F covered skylight indoor market bazaar w/ dual 5.4m portals, 6 ground merchant/spice stalls, central illuminated fountain & Z=+4m wrap-around upper balcony stalls",
    },
    {
        "id": "cdi2_interior_ship_parts_garage_20m",
        "group": "B_walkable_interiors_w2",
        "culture_tier": "industrial_mechanic",
        "footprint_m": [20.0, 16.0, 8.0],
        "builder": build_cdi2_interior_ship_parts_garage_20m,
        "supports_cutaway": True,
        "portals": [
            {"id": "bay_door_south",     "pos": [-1.2, -7.83, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 6.0, "height_m": 4.4},
            {"id": "rear_service_north", "pos": [+5.6, +7.83, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": 2.6, "height_m": 3.0},
        ],
        "floor_z_levels": [0.0],
        "desc": "20×16×8m Walk-in ship-parts & mechanic repair garage w/ 6×4.4m roll-up bay door, rear side door, overhead I-beam hoist crane, thrusters on dollies, welding bot & diagnostic benches",
    },
    {
        "id": "cdi2_interior_luxury_hotel_lobby_20m",
        "group": "B_walkable_interiors_w2",
        "culture_tier": "concord_luxury_hospitality",
        "footprint_m": [20.0, 18.0, 10.0],
        "builder": build_cdi2_interior_luxury_hotel_lobby_20m,
        "supports_cutaway": True,
        "portals": [
            {"id": "hotel_vestibule_south", "pos": [0.0, -8.83, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 4.8, "height_m": 4.0},
        ],
        "floor_z_levels": [0.0, 4.5],
        "stair_links": [{"from": [+4.1, -1.6, 0.0], "to": [+3.3, +5.3, 4.5], "width_m": 2.25, "kind": "curved_feature_stair"}],
        "desc": "20×18×10m 2F boutique luxury hotel lobby w/ cantilevered glass vestibule, curved marble concierge, floating curved stair to Z=+4.5m champagne lounge, halo chandeliers & velvet seating",
    },
    {
        "id": "cdi2_interior_underground_tram_station_24m",
        "group": "B_walkable_interiors_w2",
        "culture_tier": "concord_underground_rail",
        "footprint_m": [24.0, 18.0, 12.0],
        "builder": build_cdi2_interior_underground_tram_station_24m,
        "supports_cutaway": True,
        "portals": [
            {"id": "street_pavilion_south", "pos": [0.0, -8.83, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 7.2, "height_m": 4.2},
        ],
        "floor_z_levels": [0.0, -6.0],
        "stair_links": [
            {"from": [-4.2, -2.2, 0.0], "to": [-4.2, +4.8, -6.0], "width_m": 2.0, "kind": "escalator_down"},
            {"from": [-1.2, +4.8, -6.0], "to": [-1.2, -2.2, 0.0], "width_m": 2.0, "kind": "escalator_up"},
            {"from": [+2.6, -2.2, 0.0], "to": [+2.6, +4.8, -6.0], "width_m": 2.6, "kind": "grand_stair_descent"},
        ],
        "desc": "24×18×12m Glass-and-titanium street pavilion descending underground (Z=0 -> -6m) via twin escalators & grand stair to illuminated maglev platform w/ turnstiles, PSDs & arrival screens",
    },
]
CDI2_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in CDI2_CATALOG}


# ===========================================================================
# In-Memory Cache API & Standalone GLB Exporter (12 Wave 2 Modules + Manifest!)
# ===========================================================================
def build_cdi2_kit_cache(
    mats: dict[str, bpy.types.Material] | None = None,
    *,
    part_ids: list[str] | None = None,
    cutaway_roof: bool = False,
    twilight: bool = False,
    export_dir: str | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, Any]]:
    """Builds, caches, and optionally exports all 12 Wave 2 City Diversity & Interiors modules (+ manifest)."""
    theme_mats = mats if mats is not None else build_cdi2_materials(twilight=twilight)
    targets = CDI2_CATALOG if part_ids is None else [CDI2_BY_ID[pid] for pid in part_ids]
    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    for idx, spec in enumerate(targets, 1):
        pid = spec["id"]
        t0 = time.time()
        mesh_name = f"{pid}__cutaway" if (cutaway_roof and spec.get("supports_cutaway")) else pid
        cb = CityDiversityBuilderW2(mesh_name)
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
            "ue_static_mesh": f"{CDI2_UE_FOLDER}/SM_{pid}.SM_{pid}",
            "triangles": tris,
            "vertices": verts,
            "size_bytes": size_bytes,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": size,
            "portals": spec.get("portals", []),
            "floor_z_levels": spec.get("floor_z_levels", [0.0]),
            "stair_links": spec.get("stair_links", []),
            "material_slots": slot_keys,
            "build_s": round(time.time() - t0, 2),
        }
        manifest_parts.append(rec)
        if verbose:
            kb = f"{size_bytes // 1024:5d} KB" if export_dir else "in-mem "
            print(
                f"[city_diversity_interiors_kit_w2] ({idx:02d}/{len(targets):02d}) {pid:46s} | "
                f"{tris:7,d} tris | {size[0]:5.1f}x{size[1]:5.1f}x{size[2]:5.1f}m | {kb} ({rec['build_s']:.2f}s)",
                flush=True,
            )

    manifest: dict[str, Any] = {
        "schema_version": "1.0.0",
        "kit_id": "city_diversity_interiors_kit_w2",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "ue_content_folder": CDI2_UE_FOLDER,
        "module_count": len(manifest_parts),
        "total_unique_tris": total_tris,
        "avg_tris_per_module": round(total_tris / max(1, len(manifest_parts)), 1),
        "parts": manifest_parts,
    }

    if export_dir:
        man_path = os.path.join(export_dir, "city_diversity_interiors_kit_w2_manifest.json")
        # If exporting a subset (`--only`), preserve untouched modules in the existing manifest cleanly!
        if part_ids is not None and os.path.isfile(man_path):
            try:
                with open(man_path, "r", encoding="utf-8") as fh:
                    prev_man = json.load(fh)
                updated_by_id = {r["id"]: r for r in manifest_parts}
                prev_by_id = {r["id"]: r for r in prev_man.get("parts", [])}
                merged_parts: list[dict[str, Any]] = []
                for cat_idx, spec in enumerate(CDI2_CATALOG, 1):
                    sid = spec["id"]
                    rec = updated_by_id.get(sid) or prev_by_id.get(sid)
                    if rec is not None:
                        rec = dict(rec)
                        rec["index"] = cat_idx
                        merged_parts.append(rec)
                if merged_parts:
                    merged_tris = sum(int(r.get("triangles", 0)) for r in merged_parts)
                    manifest["parts"] = merged_parts
                    manifest["module_count"] = len(merged_parts)
                    manifest["total_unique_tris"] = merged_tris
                    manifest["avg_tris_per_module"] = round(merged_tris / max(1, len(merged_parts)), 1)
            except Exception as exc:
                print(f"[city_diversity_interiors_kit_w2] Warning: could not merge existing manifest ({exc})", flush=True)
        with open(man_path, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[city_diversity_interiors_kit_w2] Wrote manifest ({manifest['module_count']} modules, "
                f"{manifest['total_unique_tris']:,d} total unique tris): {man_path}",
                flush=True,
            )

    return cache, manifest


def export_all_cdi2_kit(
    out_dir: str = CDI2_OUT_DIR,
    part_ids: list[str] | None = None,
) -> dict[str, Any]:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    _cache, manifest = build_cdi2_kit_cache(
        twilight=False, part_ids=part_ids, export_dir=out_dir, verbose=True,
    )
    return manifest


def _cli_main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Build & export Wave 2 city_diversity_interiors_kit_w2 GLBs.")
    ap.add_argument(
        "--only",
        type=str,
        default="",
        help="Optional comma-separated module IDs to rebuild (preserves all other GLBs & merges manifest).",
    )
    args = ap.parse_args(argv)
    part_ids = [s.strip() for s in args.only.split(",") if s.strip()] or None
    export_all_cdi2_kit(part_ids=part_ids)


if __name__ == "__main__":
    _cli_main()
