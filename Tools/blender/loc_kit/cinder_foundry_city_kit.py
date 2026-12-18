"""Cinder Volcanic Foundry City 16-Part Modular Architectural Kit (`Tools/blender/loc_kit/cinder_foundry_city_kit.py`).

Bespoke city-unique procedural Nanite modular architecture kit built specifically for
**Obsidian Forge** on the volcanic basalt & molten-magma world **Cinder**. Exports 16 watertight,
high-detail, multi-material volcanic-industrial sci-fi GLBs (`cf_*`) +
`cinder_foundry_city_kit_manifest.json` into
`SourceAssets/generated/loc_kit/cinder_foundry_city_kit/`.

Grounded Sci-Fi Volcanic-Foundry Architectural Laws (Permanent Law #7):
  - ZERO 2024 shipping containers, ZERO helicopter `'H'`, ZERO glossy toy plastic
    (ALL Principled BSDF materials enforce `Coat Weight = 0.0`).
  - Matte dark volcanic basalt concrete, forged gunmetal steel armor, weathered heat-blued
    titanium radiator fins, dull oxidized cast-iron foundry cladding, muted hazard-amber
    thermal vents, deep ember-lit furnace grates, and tinted smoked armored heat-shield glass.
  - Every enterable building shell (`10` parts) aligns its primary street-level recessed armored
    blast doorway EXACTLY on its front facade plane (`local_y == bounds_min[1]`, facing `-Y`) so
    `Tools/sites/city_gen/city_interior_matcher.py` locks 1-to-1 flush (`0.0000 m` error).
  - Exact canonical bounding boxes (`CF_PART_SPECS`) are exported as a pure-Python constant
    (importable without `bpy`) so city generation, interior matching, previews, and tests share
    millimeter-exact geometry metadata.

16 Canonical `cf_*` Modules:
  Exterior Building Shells (10 — `tier2_3_flagship_nanite`):
    1.  cf_obsidian_command_spire   (26 x 26 x 58 m) — Flagship Obsidian Command Citadel & vertical heat-radiator spire
    2.  cf_slag_crucible_bastion    (28 x 22 x 28 m) — Monumental slag-smelting bastion & molten crucible refinery
    3.  cf_command_council_citadel  (28 x 20 x 24 m) — Armored executive Command Crown hall w/ blued radiator fins
    4.  cf_geothermal_core_tower    (18 x 18 x 36 m) — 9-story stepped volcanic engineering & foundry spire
    5.  cf_foundry_bazaar_hall      (20 x 14 x 13 m) — Pressurized Ash-Veil Market Arcade storefront hall
    6.  cf_basalt_terrace_hab       (18 x 14 x 17 m) — 4-story stepped dark-basalt engineers' terrace flats
    7.  cf_metallurgy_assay_lab     (22 x 16 x 19 m) — Cantilevered volcanic metallurgy & heat-shield assay lab
    8.  cf_ore_launch_atc_tower     (16 x 16 x 32 m) — Orbital Ore-Launch Starport armored ATC control spire
    9.  cf_smelter_foundry_hall     (24 x 16 x 18 m) — Heavy Slag-Smelter kiln & ore-processing powerhouse
    10. cf_soot_warren_shanty       (10 x  8 x 7.6m) — Gritty ash-encrusted Cinder-Soot workers' salvage shanty

  City-Unique Volcanic Infrastructure Modules (6 — `tier1_micro_kit`):
    11. cf_lava_baffle_bridge       (28 x 10 x  9 m) — Arched heavy steel magma-canal bridge w/ underslung heat baffles
    12. cf_heat_radiator_fin_tower  ( 8 x  8 x 29 m) — Giant vertical heat-blued titanium thermal radiator fin spire
    13. cf_ash_shield_gallery       (14 x 10 x 11.5m) — Armored pitched ash-deflecting foundry market street gallery
    14. cf_heavy_foundry_hoist_tower(10 x 10 x 24 m) — Armored cliffside heavy freight hoist & ore-lift headframe
    15. cf_basalt_heat_wall         (24 x  8 x 18 m) — Sloped obsidian-basalt thermal deflection & lava containment wall
    16. cf_ore_pipeline_conduit     (12 x 3.6 x 3.6m) — Twin insulated molten-ore & slag-slurry industrial pipeline

Usage on AWS NVIDIA L4 GPU (NEVER run local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/cinder_foundry_city_kit.py \\
      --sync-out SourceAssets/generated/loc_kit/cinder_foundry_city_kit
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from typing import Any, Callable

# ===========================================================================
# 0. Pure-Python Canonical 16-Part Bounds & Metadata (Importable WITHOUT bpy!)
# ===========================================================================
CF_UE_CONTENT_FOLDER = "/Game/Art/Modular/CinderFoundryCity"

CF_PART_SPECS: list[dict[str, Any]] = [
    # --- 10 Enterable Exterior Building Shells (tier2_3_flagship_nanite) ---
    {
        "id": "cf_obsidian_command_spire",
        "category": "hero_landmark",
        "is_building": True,
        "tier": "tier2_3_flagship_nanite",
        "bounds_min": [-13.0, -13.0, 0.0],
        "bounds_max": [13.0, 13.0, 58.0],
        "wealth_band": "luxury",
        "desc": "58m flagship Obsidian Forge Command Citadel Spire w/ battered basalt base, 4 monumental heat-blued titanium radiator wing-fins, smoked heat-shield command ring & flush armored blast gate",
    },
    {
        "id": "cf_slag_crucible_bastion",
        "category": "foundry_bastion",
        "is_building": True,
        "tier": "tier2_3_flagship_nanite",
        "bounds_min": [-14.0, -11.0, 0.0],
        "bounds_max": [14.0, 11.0, 28.0],
        "wealth_band": "industrial",
        "desc": "28x22m monumental volcanic Slag Crucible Bastion w/ twin molten furnace pouring bays, battered obsidian shear piers, giant overhead fume hood & armored freight portal",
    },
    {
        "id": "cf_command_council_citadel",
        "category": "civic_hall",
        "is_building": True,
        "tier": "tier2_3_flagship_nanite",
        "bounds_min": [-14.0, -10.0, 0.0],
        "bounds_max": [14.0, 10.0, 24.0],
        "wealth_band": "luxury",
        "desc": "28x20m heat-shielded Obsidian Command Crown council citadel w/ sloped gunmetal armor, heat-blued titanium radiator crest, amber thermal cornice & recessed blast portico",
    },
    {
        "id": "cf_geothermal_core_tower",
        "category": "highrise_tower",
        "is_building": True,
        "tier": "tier2_3_flagship_nanite",
        "bounds_min": [-9.0, -9.0, 0.0],
        "bounds_max": [9.0, 9.0, 36.0],
        "wealth_band": "upscale",
        "desc": "36m 9-story stepped volcanic engineering & foundry administration spire w/ exterior heat-blued cooling fins, bronze pressure risers & ember-lit observation slits",
    },
    {
        "id": "cf_foundry_bazaar_hall",
        "category": "market_hall",
        "is_building": True,
        "tier": "tier2_3_flagship_nanite",
        "bounds_min": [-10.0, -7.0, 0.0],
        "bounds_max": [10.0, 7.0, 13.0],
        "wealth_band": "mid_tier",
        "desc": "20x14m pressurized Ash-Veil Market Arcade hall w/ recessed warm-lit armored shopfronts, ash-shedding pitched steel clerestory roof & flush airlock entry",
    },
    {
        "id": "cf_basalt_terrace_hab",
        "category": "midrise_residential",
        "is_building": True,
        "tier": "tier2_3_flagship_nanite",
        "bounds_min": [-9.0, -7.0, 0.0],
        "bounds_max": [9.0, 7.0, 17.0],
        "wealth_band": "mid_tier",
        "desc": "18x14m 4-story stepped dark-basalt foundry engineers' terrace flats w/ armored ash-baffle balconies, sloped ash-shedding roof & ember-lit windows",
    },
    {
        "id": "cf_metallurgy_assay_lab",
        "category": "research_lab",
        "is_building": True,
        "tier": "tier2_3_flagship_nanite",
        "bounds_min": [-11.0, -8.0, 0.0],
        "bounds_max": [11.0, 8.0, 19.0],
        "wealth_band": "upscale",
        "desc": "22x16m cantilevered volcanic metallurgy & thermal-shielding assay lab w/ blued-titanium radiator louvers, armored glass decks & dual rooftop thermal domes",
    },
    {
        "id": "cf_ore_launch_atc_tower",
        "category": "starport_atc",
        "is_building": True,
        "tier": "tier2_3_flagship_nanite",
        "bounds_min": [-8.0, -8.0, 0.0],
        "bounds_max": [8.0, 8.0, 32.0],
        "wealth_band": "upscale",
        "desc": "32m Orbital Ore-Launch Starport ATC spire w/ armored basalt customs hall, forged gunmetal shaft, 360-deg smoked heat-shield flight deck & amber approach mast",
    },
    {
        "id": "cf_smelter_foundry_hall",
        "category": "industrial_power",
        "is_building": True,
        "tier": "tier2_3_flagship_nanite",
        "bounds_min": [-12.0, -8.0, 0.0],
        "bounds_max": [12.0, 8.0, 18.0],
        "wealth_band": "industrial",
        "desc": "24x16m heavy Slag-Smelter refinery hall w/ glowing molten furnace louver banks, twin kiln heat-exchanger drums, ash exhaust stacks & armored freight blast door",
    },
    {
        "id": "cf_soot_warren_shanty",
        "category": "soot_shanty",
        "is_building": True,
        "tier": "tier2_3_flagship_nanite",
        "bounds_min": [-5.0, -4.0, 0.0],
        "bounds_max": [5.0, 4.0, 7.6],
        "wealth_band": "poor",
        "desc": "10x8m gritty ash-encrusted Cinder-Soot workers' salvage shanty w/ patched oxidized iron siding, steep ash-shedding scrap roof, tapped steam flue & recessed iron blast door",
    },
    # --- 6 City-Unique Volcanic Infrastructure Modules (tier1_micro_kit) ---
    {
        "id": "cf_lava_baffle_bridge",
        "category": "lava_bridge",
        "is_building": False,
        "tier": "tier1_micro_kit",
        "bounds_min": [-14.0, -5.0, -4.5],
        "bounds_max": [14.0, 5.0, 4.5],
        "wealth_band": "civic_infra",
        "desc": "28m arched heavy gunmetal steel magma-canal bridge w/ underslung angled heat-baffle shields, deep basalt lava piers, perforated deck & hazard-amber edge beacons",
    },
    {
        "id": "cf_heat_radiator_fin_tower",
        "category": "thermal_radiator",
        "is_building": False,
        "tier": "tier1_micro_kit",
        "bounds_min": [-4.0, -4.0, -1.0],
        "bounds_max": [4.0, 4.0, 28.0],
        "wealth_band": "civic_infra",
        "desc": "28m vertical geothermal heat-dissipation spire w/ 4 giant radial banks of heat-blued titanium cooling fins, glowing molten heat-exchange core & plume vent crown",
    },
    {
        "id": "cf_ash_shield_gallery",
        "category": "ash_canopy",
        "is_building": False,
        "tier": "tier1_micro_kit",
        "bounds_min": [-7.0, -5.0, 0.0],
        "bounds_max": [7.0, 5.0, 11.5],
        "wealth_band": "civic_infra",
        "desc": "14m wide heavy armored pitched ash-shield foundry market gallery w/ forged-steel blast arches, smoked heat-shield clerestory skylights & warm amber thermal strip bars",
    },
    {
        "id": "cf_heavy_foundry_hoist_tower",
        "category": "foundry_hoist",
        "is_building": False,
        "tier": "tier1_micro_kit",
        "bounds_min": [-5.0, -5.0, -2.0],
        "bounds_max": [5.0, 5.0, 22.0],
        "wealth_band": "civic_infra",
        "desc": "22m armored cliffside heavy freight hoist & ore-elevator headframe pylon w/ bolted steel girders, twin bronze guide rails, armored freight cage & twin overhead winch drums",
    },
    {
        "id": "cf_basalt_heat_wall",
        "category": "heat_wall",
        "is_building": False,
        "tier": "tier1_micro_kit",
        "bounds_min": [-12.0, -4.0, -3.0],
        "bounds_max": [12.0, 4.0, 15.0],
        "wealth_band": "civic_infra",
        "desc": "24m sloped dark-basalt volcanic heat-deflection & ash-surge bastion wall w/ angled forged-steel thermal baffle fins, glowing vent slots & hazard-amber crest strobes",
    },
    {
        "id": "cf_ore_pipeline_conduit",
        "category": "ore_pipeline",
        "is_building": False,
        "tier": "tier1_micro_kit",
        "bounds_min": [-6.0, -1.8, -0.4],
        "bounds_max": [6.0, 1.8, 3.2],
        "wealth_band": "industrial",
        "desc": "12m raised twin insulated molten-ore & slag-slurry high-temperature industrial pipeline on heavy gunmetal A-saddles w/ glowing ember inspection grate & bronze manifold",
    },
]

CF_PART_SPECS_BY_ID: dict[str, dict[str, Any]] = {s["id"]: s for s in CF_PART_SPECS}

# Lazy Blender imports so pure-Python scripts/tests can import CF_PART_SPECS without bpy!
try:
    import bmesh
    import bpy
    from mathutils import Euler, Matrix, Vector

    _HAS_BPY = True
except ImportError:
    bmesh = None  # type: ignore[assignment]
    bpy = None  # type: ignore[assignment]
    Euler = Matrix = Vector = None  # type: ignore[assignment]
    _HAS_BPY = False

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
_PROJECT_ROOT = os.path.dirname(os.path.dirname(_PARENT_DIR))
CF_OUT_DIR = os.path.join(
    _PROJECT_ROOT, "SourceAssets", "generated", "loc_kit", "cinder_foundry_city_kit"
)

if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)
import tier3_detail_lib as t3  # noqa: E402

if _HAS_BPY:
    if _PARENT_DIR not in sys.path:
        sys.path.insert(0, _PARENT_DIR)
    from loc_kit import micro_kit as mk  # noqa: E402
    from loc_kit import pbr_materials as pbr  # noqa: E402
    from loc_kit.geom import export_glb  # noqa: E402


# ===========================================================================
# 1. Grounded Volcanic-Foundry Material System (18 Slots, Coat Weight = 0.0!)
#    100% Opaque Nanite-Safe — ZERO translucent glass emitted on Tier-3 meshes!
# ===========================================================================
CF_SLOTS: list[str] = [
    "cf_obsidian_basalt",     # Matte dark volcanic basalt concrete plinths & battered walls
    "cf_forged_gunmetal",     # Heavy forged gunmetal industrial armor plates & bridge trusses
    "cf_blued_titanium",      # Weathered heat-blued titanium radiator fins & command cladding
    "cf_oxidized_iron",       # Dull oxidized cast-iron smelter plating & refinery drums
    "cf_dark_frame",          # Matte soot-stained structural steel I-beams, ribs & blast mullions
    "cf_slag_shanty",         # Ash-encrusted salvaged corrugated iron (poor soot-warren ONLY!)
    "cf_brass_manifold",      # Heat-tarnished bronze/copper high-temp ore valves & winch drums
    "cf_ash_crust",           # Matte dark volcanic ash drift caps & soot-dusted roof shelves
    "cf_furnace_grate",       # Heavy perforated cast-iron foundry catwalks & ember floor grates
    "cf_armored_glass",       # Legacy index slot (NEVER emitted on Tier-3 Nanite; kept opaque!)
    "cf_glow_magma",          # Intense molten magma / crucible furnace orange-red emissive
    "cf_glow_amber",          # Muted hazard-amber thermal vents & foundry clearance beacons
    "cf_glow_warm_win",       # Deep ember-lit warm habitable interior foundry window glow
    "cf_window_recess",       # Deep soot-darkened recessed mechanical backing
    "cf_shutter_window_dark", # Opaque smoked-bronze armored blast shutter panel (MI_PBR_DarkRecess)
    "cf_hazard_yellow",       # Heavy foundry industrial hazard striping (MI_PBR_HazardYellow)
    "cf_ui_screen",           # 2K diegetic foundry thermal/ore MFD screen (MI_UIScreen_AtlasDirect)
    "cf_signage_plate",       # 2K foundry bay/sector stencil signage plate
]
CF_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(CF_SLOTS)}

# Canonical Wave 6E Opaque Nanite-Safe Tier-3 Material Palettes (ZERO translucent glass!)
CF_T3_PALETTE: dict[str, str] = {
    "hull": "cf_forged_gunmetal",
    "gunmetal": "cf_forged_gunmetal",
    "frame": "cf_dark_frame",
    "dark": "cf_window_recess",
    "chrome": "cf_blued_titanium",
    "brass": "cf_brass_manifold",
    "copper": "cf_brass_manifold",
    "rubber": "cf_window_recess",
    "fabric": "cf_obsidian_basalt",
    "wood": "cf_obsidian_basalt",
    "concrete": "cf_obsidian_basalt",
    "grate": "cf_furnace_grate",
    "ceramic": "cf_blued_titanium",
    "accent": "cf_brass_manifold",
    "accent_red": "cf_oxidized_iron",
    "accent_blue": "cf_blued_titanium",
    "hazard": "cf_hazard_yellow",
    "emi_cyan": "cf_glow_amber",
    "emi_amber": "cf_glow_amber",
    "emi_warm": "cf_glow_warm_win",
    "emi_red": "cf_glow_magma",
    "emi_green": "cf_glow_amber",
    "ui_screen": "cf_ui_screen",
    "signage": "cf_signage_plate",
}

CF_T3_SHANTY_PALETTE: dict[str, str] = {
    **CF_T3_PALETTE,
    "hull": "cf_slag_shanty",
    "gunmetal": "cf_oxidized_iron",
    "chrome": "cf_oxidized_iron",
    "ceramic": "cf_slag_shanty",
}

CF_T3_INDUSTRIAL_PALETTE: dict[str, str] = {
    **CF_T3_PALETTE,
    "hull": "cf_oxidized_iron",
    "chrome": "cf_forged_gunmetal",
    "ceramic": "cf_obsidian_basalt",
}

# Bevel buckets: (bevel_width_m, segments, sharp_angle_deg)
CF_BUCKETS: dict[str, tuple[float, int, float]] = {
    "masonry": (0.048, 2, 28.0),  # Heavy basalt plinths, cliff anchors, lava piers
    "heavy":   (0.044, 2, 28.0),  # Heavy Tier-3 structural footings & pylon baseplates
    "armor":   (0.026, 2, 26.0),  # Forged gunmetal shells, heat walls, crucible armor
    "plate":   (0.015, 2, 25.0),  # Architectural cladding panels, airlocks, bays
    "mech":    (0.011, 1, 28.0),  # Tier-3 valves, manifolds, louvers, gussets, shutters
    "frame":   (0.008, 1, 28.0),  # Structural I-beams, bridge trusses, radiator ribs
    "fine":    (0.003, 1, 32.0),  # Beacon masts, bolts, gauges, rail brackets
    "smooth":  (0.0,   0, 56.0),  # Ore pipes, kiln drums, winch drums, ash drifts, domes
    "raw":     (0.0,   0, 34.0),  # Opaque blast shutters & glowing furnace/amber slots
}


def _force_zero_coat(mat: Any) -> Any:
    """Enforces Permanent Law #7 (`Coat Weight = 0.0`) on every Principled BSDF node."""
    if mat is None or not getattr(mat, "use_nodes", False) or not mat.node_tree:
        return mat
    for node in mat.node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED":
            if "Coat Weight" in node.inputs:
                node.inputs["Coat Weight"].default_value = 0.0
    return mat


def _make_opaque_heat_shutter(name: str, *, twilight: bool = False) -> Any:
    """Opaque smoked-bronze armored volcanic blast shutter (`Transmission=0.0`, `Coat=0.0`)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    bsdf.inputs["Base Color"].default_value = (0.14, 0.11, 0.09, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.56
    bsdf.inputs["Roughness"].default_value = 0.28
    pbr._set_input_if_exists(bsdf, "IOR", 1.52)
    pbr._set_input_if_exists(bsdf, "Transmission Weight", 0.0)
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.42)
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.0)
    pbr._set_input_if_exists(bsdf, "Emission Color", (0.92, 0.42, 0.10, 1.0))
    pbr._set_input_if_exists(bsdf, "Emission Strength", 0.36 if twilight else 0.14)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_armored_heat_glass(name: str, *, twilight: bool = False) -> Any:
    """Legacy slot kept 100% opaque Nanite-safe (ZERO transmission, ZERO Coat Weight)."""
    return _make_opaque_heat_shutter(name, twilight=twilight)


def _make_volcanic_ash_mat(name: str) -> Any:
    """Matte dark volcanic ash & basalt dust drift material (`Coat Weight = 0.0`)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (440, 0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.92
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.22)
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.0)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-520, 80)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-280, 160)
    noise.inputs["Scale"].default_value = 1.9
    noise.inputs["Detail"].default_value = 7.0
    noise.inputs["Roughness"].default_value = 0.68
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

    col_mix = pbr._mix_rgba(
        nt, "MIX", noise.outputs["Fac"], (0.06, 0.06, 0.065), (0.14, 0.135, 0.14), loc=(60, 180)
    )
    nt.links.new(col_mix, bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (160, -140)
    bump.inputs["Strength"].default_value = 0.34
    bump.inputs["Distance"].default_value = 0.04
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_cf_materials(*, twilight: bool = False) -> dict[str, Any]:
    """Builds all 14 grounded sci-fi Cinder Volcanic Foundry PBR materials (`Coat Weight = 0.0`)."""
    if not _HAS_BPY:
        raise RuntimeError("build_cf_materials requires Blender (bpy)")
    pfx = f"CF_{'twi' if twilight else 'day'}"
    em_mult = 2.05 if twilight else 1.0

    recess = bpy.data.materials.get(f"{pfx}_window_recess")
    if recess is None:
        recess = bpy.data.materials.new(f"{pfx}_window_recess")
        recess.use_nodes = True
        bsdf = recess.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (0.04, 0.04, 0.05, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.94
            bsdf.inputs["Metallic"].default_value = 0.06
            pbr._set_input_if_exists(bsdf, "Coat Weight", 0.0)

    mats = {
        "cf_obsidian_basalt": pbr.get_layered_material(
            f"{pfx}_obsidian_basalt", "concrete_brutalist",
            tint=(0.15, 0.155, 0.175), climate="volcanic", climate_amount=0.38,
            wealth=0.44, wear=0.60, uv_scale=0.34, triplanar=True,
            rough_bias=0.08, metallic_override=0.04, bump_strength=1.22,
        ),
        "cf_forged_gunmetal": pbr.get_layered_material(
            f"{pfx}_forged_gunmetal", "painted_steel",
            tint=(0.24, 0.26, 0.30), climate="volcanic", climate_amount=0.32,
            wealth=0.52, wear=0.58, uv_scale=0.44, triplanar=True,
            rough_bias=0.06, metallic_override=0.66, bump_strength=1.02,
        ),
        "cf_blued_titanium": pbr.get_layered_material(
            f"{pfx}_blued_titanium", "brushed_titanium",
            tint=(0.30, 0.37, 0.49), climate="volcanic", climate_amount=0.22,
            wealth=0.78, wear=0.34, uv_scale=0.48, triplanar=True,
            rough_bias=0.04, metallic_override=0.78, bump_strength=0.86,
        ),
        "cf_oxidized_iron": pbr.get_layered_material(
            f"{pfx}_oxidized_iron", "painted_steel",
            tint=(0.36, 0.23, 0.19), climate="volcanic", climate_amount=0.42,
            wealth=0.34, wear=0.72, uv_scale=0.46, triplanar=True,
            rough_bias=0.10, metallic_override=0.48, bump_strength=1.14,
        ),
        "cf_dark_frame": pbr.get_layered_material(
            f"{pfx}_dark_frame", "dark_metal",
            tint=(0.14, 0.15, 0.17), climate="volcanic", climate_amount=0.26,
            wealth=0.55, wear=0.48, uv_scale=0.62, triplanar=True,
            rough_bias=0.05, metallic_override=0.76, bump_strength=0.95,
        ),
        "cf_slag_shanty": pbr.get_layered_material(
            f"{pfx}_slag_shanty", "corrugated_rust",
            tint=(0.34, 0.22, 0.18), climate="volcanic", climate_amount=0.50,
            wealth=0.12, wear=0.88, uv_scale=0.70, triplanar=True,
            rough_bias=0.14, metallic_override=0.32, bump_strength=1.22,
        ),
        "cf_brass_manifold": pbr.get_layered_material(
            f"{pfx}_brass_manifold", "brushed_titanium",
            tint=(0.66, 0.40, 0.20), climate="volcanic", climate_amount=0.16,
            wealth=0.62, wear=0.44, uv_scale=0.58, triplanar=True,
            rough_bias=0.04, metallic_override=0.78, bump_strength=0.84,
        ),
        "cf_ash_crust": _make_volcanic_ash_mat(f"{pfx}_ash_crust"),
        "cf_furnace_grate": pbr.get_layered_material(
            f"{pfx}_furnace_grate", "rusty_grate",
            tint=(0.24, 0.23, 0.22), climate="volcanic", climate_amount=0.24,
            wealth=0.44, wear=0.64, uv_scale=0.85, triplanar=True,
            rough_bias=0.06, metallic_override=0.68, bump_strength=1.15,
        ),
        "cf_armored_glass": _make_armored_heat_glass(f"{pfx}_armored_glass", twilight=twilight),
        "cf_glow_magma": pbr.get_emissive_material(
            f"{pfx}_glow_magma", (1.00, 0.30, 0.04), strength=14.0 * em_mult
        ),
        "cf_glow_amber": pbr.get_emissive_material(
            f"{pfx}_glow_amber", (1.00, 0.56, 0.12), strength=8.5 * em_mult
        ),
        "cf_glow_warm_win": pbr.get_emissive_material(
            f"{pfx}_glow_warm_win", (1.00, 0.70, 0.32), strength=5.8 * em_mult
        ),
        "cf_window_recess": recess,
        "cf_shutter_window_dark": _make_opaque_heat_shutter(f"{pfx}_shutter_window_dark", twilight=twilight),
        "cf_hazard_yellow": pbr.get_layered_material(
            f"{pfx}_hazard_yellow", "painted_steel",
            tint=(0.82, 0.56, 0.10), climate="volcanic", climate_amount=0.34,
            wealth=0.32, wear=0.72, uv_scale=0.65, triplanar=True,
            rough_bias=0.08, metallic_override=0.28, bump_strength=1.08,
        ),
        "cf_ui_screen": mk._make_atlas_material(
            f"{pfx}_ui_screen", mk.UI_ATLAS_PATH, emission_strength=3.2 * em_mult,
            roughness=0.18, base_mult=0.20,
        ),
        "cf_signage_plate": mk._make_atlas_material(
            f"{pfx}_signage_plate", mk.SIGNAGE_ATLAS_PATH, emission_strength=1.8 * em_mult,
            roughness=0.28, base_mult=0.48,
        ),
    }
    for m in mats.values():
        _force_zero_coat(m)
    return mats


# ===========================================================================
# 2. CinderFoundryBuilder — Heavy Volcanic-Industrial CAD Builder
# ===========================================================================
def _cf_adapter(b: Any, wealth_band: str = "industrial") -> t3.Tier3Adapter:
    """Returns a 100% opaque Cinder Foundry Tier3Adapter stratified by wealth/wear."""
    if wealth_band == "poor":
        pal = CF_T3_SHANTY_PALETTE
    elif wealth_band == "industrial":
        pal = CF_T3_INDUSTRIAL_PALETTE
    else:
        pal = CF_T3_PALETTE
    return t3.Tier3Adapter(b, palette=pal)


def _cf_flush_blast_portal(
    b: Any,
    y_face: float,
    *,
    x_center: float = 0.0,
    width: float = 3.8,
    height: float = 3.2,
    frame_mat: str = "cf_dark_frame",
    glow_mat: str = "cf_glow_amber",
    is_shanty: bool = False,
) -> None:
    """Builds a Tier-3 armored volcanic blast doorway FLUSH at `local_y == y_face` (-Y).

    Strict doorway/bounds guarantees:
      - ALL geometry sits strictly at `y >= y_face` (0.000 m flush alignment).
      - Clear doorway opening `[x_center - width*0.5 + jamb_w, x_center + width*0.5 - jamb_w] x [0.10, height]`
        is NEVER blocked by any Tier-3 assembly.
    """
    a = _cf_adapter(b, "poor" if is_shanty else "industrial")
    y_in = y_face + 0.36
    b.box((x_center, y_in + 0.22, height * 0.5), (width - 0.5, 0.16, height - 0.3), "cf_window_recess", bucket="raw")
    b.box((x_center, y_in + 0.12, height * 0.52), (width - 1.1, 0.08, height - 0.9), "cf_glow_warm_win", bucket="raw")
    jamb_w = 0.38 if not is_shanty else 0.24
    for sx in (-1.0, +1.0):
        b.box((x_center + sx * (width * 0.5 - jamb_w * 0.5), y_face + 0.30, height * 0.5), (jamb_w, 0.60, height), frame_mat, bucket="frame")
    b.box((x_center, y_face + 0.32, height + 0.20), (width + 0.6, 0.64, 0.42), "cf_forged_gunmetal" if not is_shanty else frame_mat, bucket="armor")
    # Muted hazard-amber thermal air-curtain bar + hazard striping collar
    b.box((x_center, y_face + 0.06, height - 0.04), (width - 0.6, 0.12, 0.10), glow_mat, bucket="raw")
    b.box((x_center, y_face + 0.08, height + 0.34), (width + 0.2, 0.12, 0.10), "cf_hazard_yellow", bucket="plate")
    # Perforated furnace-grate airlock threshold trench flush at Z = 0.05 (strictly y >= y_face)
    t3.add_grated_trench_frame(
        a,
        center=(x_center, y_face + 0.44, 0.05),
        length=width + 0.24,
        width=0.78,
        depth=0.09,
        bar_pitch=0.14,
        frame_mat="frame",
        grate_mat="grate",
        trough_mat="emi_amber",
    )
    # Tier-3 overhead armored blast-door sliding rail track tucked behind y_face
    t3.add_sliding_door_track_and_seal(
        a,
        center=(x_center, y_face + 0.20, height + 0.02),
        length=width - 0.16,
        track_w=0.15,
        track_h=0.15,
        is_overhead=True,
    )
    # Tier-3 keypad blast-lock terminal flanking +X jamb (strictly outside clear doorway & y >= y_face)
    t3.add_keypad_access_terminal(
        a,
        center=(x_center + width * 0.5 + 0.30, y_face + 0.08, 1.38),
        width=0.26,
        height=0.40,
        depth=0.08,
        status_mat="emi_amber",
    )
    if is_shanty:
        for hz in (0.65, height - 0.65):
            t3.add_hinge_knuckle_pin(
                a,
                center=(x_center - width * 0.5 + 0.10, y_face + 0.08, hz),
                length=0.30,
                leaf_w=0.11,
                leaf_t=0.024,
                knuckle_r=0.028,
            )
        t3.add_compression_latch_handle(
            a,
            center=(x_center + width * 0.5 - 0.14, y_face + 0.06, 1.15),
            width=0.17,
            height=0.24,
            depth=0.05,
        )
    else:
        for sx in (-1.0, +1.0):
            t3.add_recessed_hex_bolt_plate(
                a,
                center=(x_center + sx * (width * 0.5 + 0.24), y_face + 0.06, height - 0.36),
                width=0.34,
                height=0.38,
                thick=0.04,
                cols=2,
                rows=2,
                bolt_r=0.015,
                rot=(math.pi * 0.5, 0.0, 0.0),
            )
            t3.add_fresnel_strobe_beacon(
                a,
                center=(x_center + sx * (width * 0.5 - 0.18), y_face + 0.26, height + 0.41),
                radius=0.12,
                height=0.24,
                emitter_mat="emi_amber",
            )


def _cf_ash_shedding_pitched_roof(
    b: Any,
    width: float,
    depth: float,
    z_eave: float,
    z_ridge: float,
    *,
    mat: str = "cf_forged_gunmetal",
    rib_mat: str = "cf_dark_frame",
    ash_cap: bool = True,
    n_ribs: int = 5,
    wealth_band: str = "industrial",
) -> None:
    """Heavy industrial ash-shedding pitched steel roof with bolted Tier-3 drip coping & gussets."""
    a = _cf_adapter(b, wealth_band)
    hy = depth * 0.5
    pts_yz = [
        (-hy, z_eave),
        (+hy, z_eave),
        (+hy * 0.18, z_ridge),
        (-hy * 0.18, z_ridge),
    ]
    b.extrude_poly(pts_yz, width, axis="X", center=(0.0, 0.0, 0.0), mat=mat, bucket="armor")
    for i in range(n_ribs):
        rx = -width * 0.46 + (width * 0.92) * (i / max(1, n_ribs - 1))
        b.extrude_poly(
            [(-hy - 0.06, z_eave - 0.05), (+hy + 0.06, z_eave - 0.05), (+hy * 0.20, z_ridge + 0.16), (-hy * 0.20, z_ridge + 0.16)],
            0.30, axis="X", center=(rx, 0.0, 0.0), mat=rib_mat, bucket="frame",
        )
    # Ridge heat-vent monitor spine + glowing ember louver strip
    b.box((0.0, 0.0, z_ridge + 0.20), (width * 0.86, max(0.7, depth * 0.18), 0.36), "cf_dark_frame", bucket="frame")
    b.box((0.0, 0.0, z_ridge + 0.14), (width * 0.80, max(0.4, depth * 0.11), 0.12), "cf_glow_amber", bucket="raw")
    for sy in (-1.0, +1.0):
        t3.add_architectural_coping_drip_trim(
            a,
            center=(0.0, sy * (hy - 0.18), z_eave + 0.08),
            length=width * 0.90,
            width=0.30,
            height=0.16,
            joints=max(2, int(width / 4.5)),
            rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi),
        )
        z_g = z_eave + (z_ridge - z_eave) * 0.28
        y_g = sy * (hy * 0.72)
        for gx in (-width * 0.30, 0.0, +width * 0.30):
            t3.add_gusset_bracket_rib(
                a,
                center=(gx, y_g, z_g),
                length=0.46,
                height=0.40,
                thick=0.075,
                flange_w=0.17,
                rot=(0.0, 0.0, -math.pi * 0.5 if sy < 0 else math.pi * 0.5),
            )
    if ash_cap:
        for sy in (-1.0, +1.0):
            mid_y = sy * (hy * 0.58)
            mid_z = 0.5 * (z_eave + z_ridge) + 0.12
            slope_ang = math.atan2(z_ridge - z_eave, hy * 0.82)
            b.box(
                (0.0, mid_y, mid_z),
                (width * 0.90, math.hypot(hy * 0.64, (z_ridge - z_eave) * 0.64), 0.16),
                "cf_ash_crust", bucket="smooth", rot=(-sy * slope_ang, 0.0, 0.0),
            )


def _cf_radiator_fin_bank(
    b: Any,
    x: float,
    y: float,
    z0: float,
    z1: float,
    *,
    n_fins: int = 7,
    fin_depth: float = 1.4,
    fin_width: float = 0.22,
    axis: str = "X",
    mat: str = "cf_blued_titanium",
) -> None:
    """Stacked weathered heat-blued titanium radiator cooling fins + glowing inner manifold."""
    h_span = z1 - z0
    step = h_span / max(1, n_fins)
    if axis == "X":
        b.box((x, y, 0.5 * (z0 + z1)), (fin_depth * 0.42, fin_width * 2.2, h_span * 0.94), "cf_glow_amber", bucket="raw")
    else:
        b.box((x, y, 0.5 * (z0 + z1)), (fin_width * 2.2, fin_depth * 0.42, h_span * 0.94), "cf_glow_amber", bucket="raw")
    for i in range(n_fins):
        fz = z0 + (i + 0.5) * step
        if axis == "X":
            b.box((x, y, fz), (fin_depth, fin_width * 3.0, step * 0.46), mat, bucket="plate")
        else:
            b.box((x, y, fz), (fin_width * 3.0, fin_depth, step * 0.46), mat, bucket="plate")


def _cf_ore_riser_bundle(
    b: Any,
    x: float,
    y: float,
    z0: float,
    z1: float,
    *,
    radius: float = 0.26,
    offset_axis: str = "X",
    wealth_band: str = "industrial",
) -> None:
    """Twin insulated volcanic ore/steam pressure risers + collars + Tier-3 manifold elbow & handwheel valve."""
    a = _cf_adapter(b, wealth_band)
    dx = radius * 2.4 if offset_axis == "X" else 0.0
    dy = radius * 2.4 if offset_axis == "Y" else 0.0
    for sgn in (-0.5, +0.5):
        b.tube((x + sgn * dx, y + sgn * dy, z0), (x + sgn * dx, y + sgn * dy, z1), radius, "cf_brass_manifold", segs=12, bucket="smooth")
    n_clamps = max(2, int((z1 - z0) / 3.8))
    for ci in range(n_clamps):
        cz = z0 + 1.2 + (z1 - z0 - 2.2) * (ci / max(1, n_clamps - 1))
        b.box((x, y, cz), (dx + radius * 3.0 if dx else radius * 2.8, dy + radius * 3.0 if dy else radius * 2.8, 0.26), "cf_dark_frame", bucket="frame")
    t3.add_machined_anchor_flange(
        a,
        center=(x, y, max(0.02, z0)),
        outer_r=max(0.34, radius * 1.9),
        inner_r=max(0.14, radius * 0.75),
        height=0.16,
        bolt_count=8,
        gusset_count=4,
    )
    valve_z = min(z1 - 0.6, max(z0 + 1.0, 1.55))
    rot_v = (0.0, math.pi * 0.5, 0.0) if x >= 0 else (0.0, -math.pi * 0.5, 0.0)
    t3.add_rotary_handwheel_valve(
        a,
        center=(x, y, valve_z),
        radius=max(0.20, radius * 0.98),
        spokes=5,
        stem_h=0.16,
        rot=rot_v,
        wheel_mat="accent_red",
        body_mat="gunmetal",
    )
    if z1 - z0 >= 3.2:
        t3.add_flanged_pipe_elbow_manifold(
            a,
            center=(x, y, z1 - 0.55),
            pipe_r=max(0.15, radius * 0.74),
            bend_r=max(0.26, radius * 1.15),
            angle_deg=90.0,
            bolt_count=6,
            rot=(0.0, 0.0, math.pi if x > 0 else 0.0),
            pipe_mat="brass",
        )


def _cf_armored_window_band(
    b: Any,
    center: tuple[float, float, float],
    length: float,
    height: float,
    *,
    axis: str = "X",
    n_panes: int = 4,
    ember_ratio: float = 0.65,
    seed: int = 1,
) -> None:
    """Recessed armored blast-shutter window strip (100% opaque — ZERO translucent glass!)."""
    cx, cy, cz = center
    pane_l = length / max(1, n_panes)
    # Heavy ash-deflector blast brow hood & angled sill
    if axis == "X":
        b.box((cx, cy, cz + height * 0.5 + 0.13), (length + 0.18, 0.36, 0.16), "cf_dark_frame", bucket="frame")
        b.box((cx, cy, cz - height * 0.5 - 0.11), (length + 0.14, 0.32, 0.13), "cf_forged_gunmetal", bucket="frame")
    else:
        b.box((cx, cy, cz + height * 0.5 + 0.13), (0.36, length + 0.18, 0.16), "cf_dark_frame", bucket="frame")
        b.box((cx, cy, cz - height * 0.5 - 0.11), (0.32, length + 0.14, 0.13), "cf_forged_gunmetal", bucket="frame")
    for i in range(n_panes):
        off = -length * 0.5 + (i + 0.5) * pane_l
        lit = ((i * 7 + seed * 13) % 10) < int(ember_ratio * 10)
        mat = "cf_glow_warm_win" if lit else "cf_shutter_window_dark"
        if axis == "X":
            b.box((cx + off, cy, cz), (pane_l - 0.28, 0.14, height), mat, bucket="raw")
            b.box((cx + off - pane_l * 0.5, cy, cz), (0.22, 0.30, height + 0.20), "cf_dark_frame", bucket="frame")
        else:
            b.box((cx, cy + off, cz), (0.14, pane_l - 0.28, height), mat, bucket="raw")
            b.box((cx, cy + off - pane_l * 0.5, cz), (0.30, 0.22, height + 0.20), "cf_dark_frame", bucket="frame")


def _cf_dress_foundry_shell_tier3(
    b: Any,
    *,
    hx: float,
    hy: float,
    z_plinth: float,
    z_roof: float,
    wealth_band: str = "industrial",
    door_x: float = 0.0,
    door_w: float = 4.0,
    include_mfd: bool = True,
) -> None:
    """Biome-authentic Cinder Volcanic Foundry Tier-3 gritty working-district hardware pass.

    Strictly stays INSIDE `[-hx, +hx] x [-hy, +hy] x [0, z_roof]` and NEVER enters the front
    `-Y` blast doorway clear zone.
    """
    a = _cf_adapter(b, wealth_band)
    y_front = -hy + 0.15
    y_back = +hy - 0.15

    # 1. Flanking heavy exhaust louver banks, knee gussets & riveted blast strips on -Y plinth
    flank_off = min(hx - 1.40, max(door_w * 0.5 + 1.60, hx * 0.56))
    for sx in (-1.0, +1.0):
        fx = sx * flank_off
        if abs(fx - door_x) > door_w * 0.5 + 0.95 and abs(fx) + 0.90 <= hx:
            t3.add_angled_louver_vent_grille(
                a,
                center=(fx, y_front, min(z_plinth - 0.80, 2.35)),
                width=1.55,
                height=0.98,
                depth=0.16,
                blade_count=6,
                angle_deg=34.0,
                plenum_mat="emi_red" if wealth_band == "industrial" else "emi_amber",
            )
            t3.add_gusset_bracket_rib(
                a,
                center=(sx * (hx - 0.38), y_front + 0.14, 0.12),
                length=0.58,
                height=1.02,
                thick=0.10,
                flange_w=0.22,
                rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
            )
            if z_plinth >= 2.6:
                t3.add_rivet_seam_strip(
                    a,
                    p0=(fx - 0.75, y_front - 0.02, z_plinth - 0.18),
                    p1=(fx + 0.75, y_front - 0.02, z_plinth - 0.18),
                    width=0.15,
                    thick=0.03,
                    pitch=0.22,
                    up=(0.0, -1.0, 0.0),
                )

    # 2. Rear (+Y) foundry manifold wall: steam/coolant pipe elbow + handwheel valve + braided hose loom + breaker & junction box
    t3.add_angled_louver_vent_grille(
        a,
        center=(-min(hx * 0.36, 3.3), y_back, min(z_plinth - 0.7, 2.4)),
        width=1.75,
        height=1.10,
        depth=0.16,
        blade_count=6,
        rot=(0.0, 0.0, math.pi),
        plenum_mat="emi_amber",
    )
    t3.add_industrial_toggle_breaker_panel(
        a,
        center=(min(hx * 0.32, 2.9), y_back, 1.58),
        width=0.60,
        height=0.74,
        depth=0.11,
        cols=4,
        rows=2,
        rot=(0.0, 0.0, math.pi),
    )
    t3.add_cable_gland_junction_box(
        a,
        center=(min(hx * 0.32, 2.9) - 0.90, y_back, 1.50),
        width=0.46,
        height=0.54,
        depth=0.12,
        rot=(0.0, 0.0, math.pi),
    )
    t3.add_flanged_pipe_elbow_manifold(
        a,
        center=(0.0, y_back - 0.24, 1.35),
        pipe_r=0.16,
        bend_r=0.30,
        angle_deg=90.0,
        rot=(0.0, 0.0, math.pi),
        pipe_mat="brass",
    )
    t3.add_rotary_handwheel_valve(
        a,
        center=(0.0, y_back - 0.02, 1.65),
        radius=0.24,
        spokes=5,
        rot=(-math.pi * 0.5, 0.0, 0.0),
        wheel_mat="accent_red",
    )
    lx0 = -min(hx * 0.30, 2.7)
    lx1 = +min(hx * 0.28, 2.5)
    t3.add_braided_hose_loom(
        a,
        p0=(lx0, y_back - 0.04, 0.55),
        p1=(lx0 + 0.8, y_back - 0.14, 1.12),
        p2=(lx1 - 0.8, y_back - 0.14, 1.12),
        p3=(lx1, y_back - 0.04, 0.55),
        radius=0.05,
        strands=3,
        n_clamps=4,
        hose_mat="brass",
        braid_mat="frame",
    )

    # 3. East/West flank cooling-fin heatsink blocks, corrugated patch plates & bolted splice plates
    for sx in (-1.0, +1.0):
        ex = sx * (hx - 0.16)
        rot_s = (0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5)
        t3.add_cooling_fin_heatsink_block(
            a,
            center=(ex - sx * 0.18, -min(hy * 0.30, 2.4), min(z_plinth - 0.8, 2.1)),
            width=1.45,
            depth=0.36,
            height=0.96,
            fin_count=9,
            rot=rot_s,
            fin_mat="chrome",
            pipe_mat="brass",
        )
        t3.add_recessed_hex_bolt_plate(
            a,
            center=(ex, +min(hy * 0.28, 2.2), min(z_plinth * 0.6, 1.85)),
            width=0.72,
            height=0.56,
            thick=0.05,
            cols=3,
            rows=2,
            bolt_r=0.019,
            rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0),
        )

    # 4. Wealth-stratified signature hardware: corrugated patches & hydraulic shutter pistons vs ERA blast tiles & MFD
    if wealth_band in ("poor", "industrial"):
        t3.add_corrugated_ribbed_sheet_panel(
            a,
            center=(0.0, y_back, min(z_plinth + 1.3, z_roof - 1.5)),
            width=min(hx * 0.72, 3.8),
            height=min(1.75, max(0.95, z_plinth * 0.55)),
            depth=0.09,
            ribs=8,
            rot=(0.0, 0.0, math.pi),
            sheet_mat="hull",
        )
        t3.add_telescoping_hydraulic_piston(
            a,
            p0=(-hx + 0.45, y_front + 0.30, 0.45),
            p1=(-hx + 0.45, y_front + 0.30, min(z_plinth - 0.2, 3.2)),
            barrel_r=0.12,
        )
    else:
        for sx in (-1.0, +1.0):
            ax = sx * (hx - 1.1)
            if abs(ax - door_x) > door_w * 0.5 + 0.85:
                t3.add_ballistic_reactive_armor_tile(
                    a,
                    center=(ax, y_front, 1.15),
                    width=1.25,
                    height=0.95,
                    thick=0.12,
                    stripe_mat="hazard",
                )
    if include_mfd and wealth_band in ("mid_tier", "upscale", "luxury"):
        mfd_x = door_x - door_w * 0.5 - 0.88
        if abs(mfd_x) + 0.55 <= hx:
            t3.add_recessed_mfd_bezel_screen(
                a,
                center=(mfd_x, y_front, 1.60),
                width=0.72,
                height=0.52,
                depth=0.09,
                tile="reactor_core",
                hood_depth=0.08,
                led_mat="emi_amber",
            )


if _HAS_BPY:

    class CinderFoundryBuilder(mk.MicroBuilder):
        """High-craft heavy volcanic-industrial sci-fi architectural CAD builder with exact bounds."""

        def _tag(self, faces, mat: str) -> None:
            idx = CF_SLOT_IDX[mat]
            for f in faces:
                f.material_index = idx

        def atlas_quad(
            self,
            center: tuple[float, float, float],
            width: float,
            height: float,
            atlas: str = "ui",
            region: str = "reactor_core",
            facing: str = "-Y",
            tilt_x: float = 0.0,
            yaw_z: float = 0.0,
            roll_y: float = 0.0,
        ) -> None:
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
                mat = "cf_ui_screen"
                uv_rect = mk.get_ui_tile_uv(region)
            else:
                mat = "cf_signage_plate"
                uv_rect = mk.get_signage_uv(region)
            self.atlas_quads.append((pts, mat, uv_rect))

        def sanitize_opaque_nanite_slots(self) -> int:
            """Remaps any residual glass slot onto 100% opaque `cf_shutter_window_dark`."""
            bad_i = CF_SLOT_IDX["cf_armored_glass"]
            good_i = CF_SLOT_IDX["cf_shutter_window_dark"]
            count = 0
            for bm in self.buckets.values():
                for f in bm.faces:
                    if f.material_index == bad_i:
                        f.material_index = good_i
                        count += 1
            return count

        def _build_atlas_quads_obj(self, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Object | None:
            if not self.atlas_quads:
                return None
            bm = bmesh.new()
            uv_layer = bm.loops.layers.uv.verify()
            for pts, mat, (u0, v0, u1, v1) in self.atlas_quads:
                vs = [bm.verts.new(Vector(p)) for p in pts]
                try:
                    f = bm.faces.new(vs)
                    f.material_index = CF_SLOT_IDX[mat]
                    for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                        lp[uv_layer].uv = uv
                except ValueError:
                    pass
            mesh = bpy.data.meshes.new(f"{self.name}_atlasquads")
            bm.to_mesh(mesh)
            bm.free()
            for slot_name in CF_SLOTS:
                mesh.materials.append(theme_mats[slot_name])
            obj = bpy.data.objects.new(mesh.name, mesh)
            bpy.context.scene.collection.objects.link(obj)
            return obj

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

            for slot_name in CF_SLOTS:
                mesh.materials.append(theme_mats[slot_name])

            obj = bpy.data.objects.new(mesh.name, mesh)
            bpy.context.scene.collection.objects.link(obj)

            b_width, b_segs, angle_deg = CF_BUCKETS.get(bucket, CF_BUCKETS["plate"])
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

            # Clean 1m=0.40 box-projected UVs for GLB / UE5 Nanite export
            bm_uv = bmesh.new()
            bm_uv.from_mesh(eval_mesh)
            uv_layer = bm_uv.loops.layers.uv.verify()
            for f in bm_uv.faces:
                n = f.normal
                ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
                for lp in f.loops:
                    co = lp.vert.co
                    if az >= ax and az >= ay:
                        lp[uv_layer].uv = (co.x * 0.40, co.y * 0.40)
                    elif ax >= ay:
                        lp[uv_layer].uv = (co.y * 0.40, co.z * 0.40)
                    else:
                        lp[uv_layer].uv = (co.x * 0.40, co.z * 0.40)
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

        def finish(self, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
            self.sanitize_opaque_nanite_slots()
            bucket_objs: list[bpy.types.Object] = []
            for bucket in sorted(self.buckets.keys()):
                bm = self.buckets[bucket]
                if len(bm.verts) == 0:
                    bm.free()
                    continue
                bucket_objs.append(self._build_bucket_obj(bucket, bm, theme_mats))
            self.buckets.clear()

            aq_obj = self._build_atlas_quads_obj(theme_mats)
            if aq_obj is not None:
                bucket_objs.append(aq_obj)
            self.atlas_quads.clear()

            if not bucket_objs:
                raise RuntimeError(f"CinderFoundryBuilder '{self.name}' produced zero geometry")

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
            slot_keys = [CF_SLOTS[i] for i in used_indices]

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

        # -------------------------------------------------------------------
        # Bespoke Volcanic Foundry Architectural Sub-Primitives
        # -------------------------------------------------------------------
        def flush_blast_portal(self, y_face: float, **kw: Any) -> None:
            _cf_flush_blast_portal(self, y_face, **kw)

        def ash_shedding_pitched_roof(self, width: float, depth: float, z_eave: float, z_ridge: float, **kw: Any) -> None:
            _cf_ash_shedding_pitched_roof(self, width, depth, z_eave, z_ridge, **kw)

        def radiator_fin_bank(self, x: float, y: float, z0: float, z1: float, **kw: Any) -> None:
            _cf_radiator_fin_bank(self, x, y, z0, z1, **kw)

        def ore_riser_bundle(self, x: float, y: float, z0: float, z1: float, **kw: Any) -> None:
            _cf_ore_riser_bundle(self, x, y, z0, z1, **kw)

        def armored_window_band(self, center: tuple[float, float, float], length: float, height: float, **kw: Any) -> None:
            _cf_armored_window_band(self, center, length, height, **kw)

# ===========================================================================
# 3. ALL 16 BESPOKE CINDER VOLCANIC FOUNDRY MODULE BUILDERS (100% TIER-3!)
#    Pure-Python builder-agnostic functions (run live in Blender & offline CI)
# ===========================================================================

# MODULE 01: `cf_obsidian_command_spire` (26 x 26 x 58 m)
def build_cf_obsidian_command_spire(b: Any) -> None:
    a = _cf_adapter(b, "luxury")
    # Battered octagonal volcanic basalt citadel fortress plinth (Z = 0..8 m)
    oct_bot = [(12.8 * math.cos(ag), 12.8 * math.sin(ag)) for ag in [math.pi / 8 + i * math.pi / 4 for i in range(8)]]
    oct_mid = [(10.2 * math.cos(ag), 10.2 * math.sin(ag)) for ag in [math.pi / 8 + i * math.pi / 4 for i in range(8)]]
    b.tapered_prism(oct_bot, oct_mid, 0.0, 8.0, "cf_obsidian_basalt", bucket="masonry")
    # Front armored entrance bastion touching Y = -13.0 m cleanly for 0.000m flush doorway!
    b.box((0.0, -10.6, 3.6), (9.6, 4.8, 7.2), "cf_obsidian_basalt", bucket="masonry")
    b.box((0.0, -10.6, 7.35), (9.2, 4.4, 0.24), "cf_ash_crust", bucket="smooth")
    b.flush_blast_portal(-13.0, width=4.6, height=3.9)
    # Main tapered obsidian-and-gunmetal spire tower shaft (Z = 8..38 m)
    oct_top = [(5.6 * math.cos(ag), 5.6 * math.sin(ag)) for ag in [math.pi / 8 + i * math.pi / 4 for i in range(8)]]
    b.tapered_prism(oct_mid, oct_top, 8.0, 38.0, "cf_forged_gunmetal", bucket="armor")
    # 4 Monumental vertical heat-blued titanium radiator wing-fins at 45/135/225/315 deg + bolted anchor flanges!
    for ang_deg in (45.0, 135.0, 225.0, 315.0):
        rad = math.radians(ang_deg)
        c, s = math.cos(rad), math.sin(rad)
        b.beam((c * 11.4, s * 11.4, 1.2), (c * 5.6, s * 5.6, 36.5), 1.45, 2.50, "cf_blued_titanium", bucket="armor")
        b.beam((c * 10.2, s * 10.2, 3.5), (c * 5.9, s * 5.9, 34.0), 0.30, 0.55, "cf_glow_amber", bucket="raw")
        t3.add_machined_anchor_flange(a, center=(c * 11.2, s * 11.2, 0.04), outer_r=1.10, inner_r=0.48, height=0.30, bolt_count=8, gusset_count=4)
    # Ember-lit command tier bands (Z = 12, 18, 24, 30 m)
    for zi, z_band in enumerate((12.0, 18.0, 24.0, 30.0)):
        r_b = 9.4 - zi * 0.96
        b.ring((0.0, 0.0, z_band), r_b + 0.16, r_b - 0.16, 1.85, "cf_glow_warm_win", segs=16, bucket="raw")
        b.ring((0.0, 0.0, z_band + 1.05), r_b + 0.48, r_b - 0.10, 0.36, "cf_dark_frame", segs=16, bucket="frame")
    # Cantilevered Heat-Shielded Command Crown Deck (Z = 37..43 m — 100% opaque armored shutters + mullions!)
    b.cylinder((0.0, 0.0, 38.2), 7.8, 1.8, "cf_forged_gunmetal", segs=16, bucket="armor", r_top=8.8)
    b.cylinder((0.0, 0.0, 40.6), 8.6, 3.0, "cf_shutter_window_dark", segs=16, bucket="raw", r_top=8.2)
    b.ring((0.0, 0.0, 40.6), 7.7, 7.0, 2.2, "cf_glow_warm_win", segs=16, bucket="raw")
    for mi in range(12):
        ma = 2.0 * math.pi * mi / 12.0
        b.box((math.cos(ma) * 8.50, math.sin(ma) * 8.50, 40.6), (0.36, 0.44, 3.05), "cf_dark_frame", bucket="frame", rot=(0.0, 0.0, ma))
    b.cylinder((0.0, 0.0, 42.6), 8.9, 1.2, "cf_blued_titanium", segs=16, bucket="armor", r_top=7.0)
    # Crown Thermal Radiator Array & Magma-Telemetry Beacon Mast (Z = 43..58 m)
    for a_deg in range(0, 360, 45):
        rad = math.radians(a_deg)
        c, s = math.cos(rad), math.sin(rad)
        b.box((c * 5.2, s * 5.2, 46.8), (0.38, 2.4, 7.2), "cf_blued_titanium", bucket="plate", rot=(0.0, 0.0, rad))
    b.cylinder((0.0, 0.0, 46.5), 3.6, 6.4, "cf_obsidian_basalt", segs=12, bucket="armor", r_top=2.2)
    b.ring((0.0, 0.0, 48.2), 3.1, 2.4, 1.4, "cf_glow_magma", segs=12, bucket="raw")
    b.tube((0.0, 0.0, 49.5), (0.0, 0.0, 58.0), 0.40, "cf_dark_frame", segs=12, bucket="smooth", r1=0.10)
    b.cylinder((0.0, 0.0, 57.3), 0.34, 0.90, "cf_glow_amber", segs=12, bucket="raw")
    b.ore_riser_bundle(+9.8, 0.0, 0.5, 36.5, radius=0.30, offset_axis="Y")
    b.ore_riser_bundle(-9.8, 0.0, 0.5, 36.5, radius=0.30, offset_axis="Y")
    _cf_dress_foundry_shell_tier3(b, hx=11.4, hy=11.4, z_plinth=7.2, z_roof=57.0, wealth_band="luxury", door_w=4.6)
    t3.add_recessed_mfd_bezel_screen(a, center=(-3.55, -12.88, 1.68), width=0.82, height=0.58, depth=0.09, tile="reactor_core", led_mat="emi_amber")
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -12.82, 7.24), length=9.2, width=0.34, height=0.18, joints=3)


# MODULE 02: `cf_slag_crucible_bastion` (28 x 22 x 28 m)
def build_cf_slag_crucible_bastion(b: Any) -> None:
    a = _cf_adapter(b, "industrial")
    # Massive dark basalt smelting fortress foundation (Z = 0..5.2 m)
    b.box((0.0, 0.0, 2.6), (27.8, 21.8, 5.2), "cf_obsidian_basalt", bucket="masonry")
    # Heavy battered industrial crucible shell (Z = 5.2..18.5 m)
    bot = [(-13.4, -10.4), (13.4, -10.4), (13.4, 10.4), (-13.4, 10.4)]
    top = [(-11.6, -8.8), (11.6, -8.8), (11.6, 8.8), (-11.6, 8.8)]
    b.tapered_prism(bot, top, 5.2, 18.5, "cf_forged_gunmetal", bucket="armor")
    b.flush_blast_portal(-11.0, width=5.0, height=4.2, glow_mat="cf_glow_amber")
    # 6 Monumental angled dark-basalt & steel blast buttresses + heavy bolted anchor plates
    for bx in (-11.6, -6.8, -2.6, +2.6, +6.8, +11.6):
        for sy in (-1.0, +1.0):
            b.beam((bx, sy * 10.4, 0.6), (bx, sy * 8.6, 19.2), 1.10, 1.35, "cf_dark_frame", bucket="armor")
            t3.add_recessed_hex_bolt_plate(a, center=(bx, sy * 10.65, 2.15), width=0.68, height=0.84, thick=0.05, cols=2, rows=3, rot=(math.pi * 0.5 if sy < 0 else -math.pi * 0.5, 0.0, 0.0))
    # Twin glowing molten-slag crucible pouring chutes on East & West flanks + hydraulic blast-gate pistons!
    for sx in (-1.0, +1.0):
        b.box((sx * 12.8, -1.5, 9.8), (2.2, 5.6, 7.4), "cf_oxidized_iron", bucket="armor")
        b.box((sx * 13.7, -1.5, 8.8), (0.35, 3.8, 4.6), "cf_glow_magma", bucket="raw")
        b.box((sx * 13.5, -1.5, 11.4), (1.0, 4.4, 0.35), "cf_furnace_grate", bucket="frame")
        t3.add_telescoping_hydraulic_piston(a, p0=(sx * 13.3, -4.1, 6.4), p1=(sx * 13.3, -4.1, 11.2), barrel_r=0.16)
        t3.add_rotary_handwheel_valve(a, center=(sx * 13.55, +1.55, 6.8), radius=0.32, rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0), wheel_mat="accent_red")
    # Tier-3 glowing furnace exhaust louver bays on front & rear facades
    for bx in (-9.2, -4.7, +4.7, +9.2):
        t3.add_angled_louver_vent_grille(a, center=(bx, -9.65, 11.2), width=3.4, height=4.2, depth=0.34, blade_count=8, plenum_mat="emi_red")
        t3.add_angled_louver_vent_grille(a, center=(bx, +9.65, 11.2), width=3.4, height=4.2, depth=0.34, blade_count=8, rot=(0.0, 0.0, math.pi), plenum_mat="emi_amber")
    # Upper smelter hood & twin 28m heat-baffled crucible exhaust chimneys!
    b.ash_shedding_pitched_roof(23.6, 17.6, 18.5, 22.8, mat="cf_oxidized_iron", n_ribs=6, wealth_band="industrial")
    for dx in (-6.2, +6.2):
        b.cylinder((dx, 0.0, 24.4), 2.35, 6.8, "cf_forged_gunmetal", segs=16, bucket="armor", r_top=1.80)
        b.ring((dx, 0.0, 25.4), 2.55, 2.0, 0.45, "cf_blued_titanium", segs=16, bucket="frame")
        b.ring((dx, 0.0, 27.6), 2.05, 1.45, 0.65, "cf_dark_frame", segs=16, bucket="armor")
        b.cylinder((dx, 0.0, 27.7), 1.40, 0.35, "cf_glow_magma", segs=14, bucket="raw")
        t3.add_machined_anchor_flange(a, center=(dx, 0.0, 21.1), outer_r=2.65, inner_r=2.15, height=0.28, bolt_count=12, gusset_count=6)
    _cf_dress_foundry_shell_tier3(b, hx=13.7, hy=10.8, z_plinth=5.2, z_roof=27.5, wealth_band="industrial", door_w=5.0, include_mfd=False)


# MODULE 03: `cf_command_council_citadel` (28 x 20 x 24 m)
def build_cf_command_council_citadel(b: Any) -> None:
    a = _cf_adapter(b, "luxury")
    # Heavy battered obsidian-basalt executive podium (Z = 0..4.0 m)
    b.box((0.0, 0.0, 2.0), (27.8, 19.8, 4.0), "cf_obsidian_basalt", bucket="masonry")
    # Armored gunmetal & blued-titanium hall body (Z = 4.0..14.0 m)
    b.box((0.0, 0.0, 9.0), (26.2, 18.2, 10.0), "cf_forged_gunmetal", bucket="armor")
    # 6 Monumental heat-blued titanium shear buttresses + bolted splice plates
    for bx in (-11.6, -6.8, -2.4, +2.4, +6.8, +11.6):
        for sy in (-1.0, +1.0):
            b.beam((bx, sy * 9.45, 0.4), (bx, sy * 8.45, 14.5), 0.96, 1.15, "cf_blued_titanium", bucket="armor")
            t3.add_recessed_hex_bolt_plate(a, center=(bx, sy * 9.65, 2.0), width=0.62, height=0.76, thick=0.05, cols=2, rows=3, rot=(math.pi * 0.5 if sy < 0 else -math.pi * 0.5, 0.0, 0.0))
    # Armored Command Crown portico flush at Y = -10.0 m
    b.box((0.0, -9.2, 2.8), (8.6, 1.6, 5.6), "cf_blued_titanium", bucket="armor")
    b.flush_blast_portal(-10.0, width=4.8, height=3.8)
    # Tall recessed armored amber-lit command windows between buttresses (100% opaque!)
    for bx in (-9.2, -4.6, +4.6, +9.2):
        b.armored_window_band((bx, -9.15, 8.8), 3.4, 5.6, axis="X", n_panes=2, ember_ratio=0.9, seed=int(abs(bx)))
        b.armored_window_band((bx, +9.15, 8.8), 3.4, 5.6, axis="X", n_panes=2, ember_ratio=0.7, seed=int(abs(bx)) + 3)
    # Steep ash-shedding roof + giant blued-titanium dorsal heat-radiator fin crest (Z = 14.0..24.0 m)
    b.ash_shedding_pitched_roof(27.6, 19.2, 14.0, 21.2, mat="cf_blued_titanium", n_ribs=7, wealth_band="luxury")
    for rx in (-9.6, -6.4, -3.2, 0.0, +3.2, +6.4, +9.6):
        b.box((rx, 0.0, 22.4), (0.36, 4.4, 3.0), "cf_blued_titanium", bucket="plate")
    b.box((0.0, -9.5, 13.8), (24.0, 0.26, 0.22), "cf_glow_amber", bucket="raw")
    b.ore_riser_bundle(+13.4, 0.0, 0.4, 13.8, radius=0.24, offset_axis="Y")
    _cf_dress_foundry_shell_tier3(b, hx=13.75, hy=9.85, z_plinth=4.0, z_roof=23.6, wealth_band="luxury", door_w=4.8)
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -9.84, 5.62), length=8.4, width=0.30, height=0.16, joints=3)


# MODULE 04: `cf_geothermal_core_tower` (18 x 18 x 36 m)
def build_cf_geothermal_core_tower(b: Any) -> None:
    a = _cf_adapter(b, "upscale")
    # Heavy battered obsidian base (Z = 0..4.6 m)
    b.chamfer_box((0.0, 0.0, 2.3), (17.9, 17.9, 4.6), cut=1.8, mat="cf_obsidian_basalt", bucket="masonry")
    b.box((0.0, -8.2, 2.3), (7.6, 1.6, 4.6), "cf_obsidian_basalt", bucket="masonry")
    b.flush_blast_portal(-9.0, width=4.0, height=3.4)
    # 6 Stacked stepped industrial-executive tiers (Z = 4.6..29.2 m)
    for fi in range(6):
        z0 = 4.6 + fi * 4.1
        taper = 1.0 - fi * 0.036
        w_f = 16.4 * taper
        b.chamfer_box((0.0, 0.0, z0 + 2.0), (w_f, w_f, 3.85), cut=1.5, mat="cf_forged_gunmetal" if fi % 2 == 0 else "cf_blued_titanium", bucket="plate")
        b.chamfer_box((0.0, 0.0, z0 + 0.14), (w_f + 0.58, w_f + 0.58, 0.30), cut=1.6, mat="cf_dark_frame", bucket="frame")
        for sy in (-1.0, +1.0):
            b.armored_window_band((0.0, sy * (w_f * 0.5 + 0.04), z0 + 2.1), w_f * 0.64, 1.65, axis="X", n_panes=4, ember_ratio=0.72, seed=fi + int(sy + 2))
        for sx in (-1.0, +1.0):
            b.armored_window_band((sx * (w_f * 0.5 + 0.04), 0.0, z0 + 2.1), w_f * 0.64, 1.65, axis="Y", n_panes=4, ember_ratio=0.62, seed=fi + int(sx + 5))
    # Corner angled gunmetal blast ribs rising along all 4 chamfers + anchor flanges
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            b.beam((sx * 7.8, sy * 7.8, 0.6), (sx * 6.2, sy * 6.2, 29.8), 0.76, 0.76, "cf_dark_frame", bucket="armor")
            t3.add_machined_anchor_flange(a, center=(sx * 7.75, sy * 7.75, 0.04), outer_r=0.72, inner_r=0.30, height=0.22, bolt_count=6, gusset_count=3)
    # Pitched thermal crown + glowing geothermal vent lantern (Z = 29.2..36.0 m)
    b.ash_shedding_pitched_roof(13.6, 13.6, 29.2, 34.4, mat="cf_blued_titanium", n_ribs=5, wealth_band="upscale")
    b.cylinder((0.0, 0.0, 35.1), 0.30, 1.4, "cf_dark_frame", segs=10, bucket="frame")
    b.cylinder((0.0, 0.0, 35.6), 0.26, 0.70, "cf_glow_amber", segs=10, bucket="raw")
    b.radiator_fin_bank(+8.3, 0.0, 5.2, 27.6, n_fins=8, fin_depth=1.1, axis="X")
    b.radiator_fin_bank(-8.3, 0.0, 5.2, 27.6, n_fins=8, fin_depth=1.1, axis="X")
    _cf_dress_foundry_shell_tier3(b, hx=8.85, hy=8.85, z_plinth=4.6, z_roof=35.2, wealth_band="upscale", door_w=4.0)


# MODULE 05: `cf_foundry_bazaar_hall` (20 x 14 x 13 m)
def build_cf_foundry_bazaar_hall(b: Any) -> None:
    a = _cf_adapter(b, "mid_tier")
    # Solid basalt deck & dark gunmetal arcade hall shell
    b.box((0.0, 0.0, 0.4), (19.9, 13.9, 0.8), "cf_obsidian_basalt", bucket="masonry")
    b.box((0.0, +0.4, 4.4), (19.4, 13.0, 7.6), "cf_forged_gunmetal", bucket="plate")
    # Wide glowing pressurized market storefront colonnade on -Y arcade side (flush at Y = -7.0 m!)
    for px in (-9.6, -4.8, 0.0, +4.8, +9.6):
        b.box((px, -6.55, 4.0), (0.76, 0.90, 7.8), "cf_blued_titanium", bucket="armor")
        if px != 0.0:
            t3.add_machined_anchor_flange(a, center=(px, -6.55, 0.80), outer_r=0.52, inner_r=0.22, height=0.16, bolt_count=6, gusset_count=3)
    b.flush_blast_portal(-7.0, x_center=0.0, width=4.0, height=3.4)
    # Flanking ember-lit market stalls & overhead amber thermal curtain strips + tension awning struts
    for sx in (-7.2, +7.2):
        b.armored_window_band((sx, -6.2, 2.3), 3.9, 2.7, axis="X", n_panes=2, ember_ratio=1.0, seed=int(abs(sx)))
        b.box((sx, -6.7, 4.10), (4.1, 0.45, 0.16), "cf_glow_amber", bucket="raw")
        t3.add_awning_tension_strut_and_grommet(a, p_wall=(sx - 1.5, -6.15, 4.95), p_edge=(sx - 1.5, -6.92, 4.18), strut_r=0.032)
        t3.add_awning_tension_strut_and_grommet(a, p_wall=(sx + 1.5, -6.15, 4.95), p_edge=(sx + 1.5, -6.92, 4.18), strut_r=0.032)
    b.armored_window_band((0.0, -6.2, 6.0), 17.6, 1.85, axis="X", n_panes=6, ember_ratio=0.85, seed=11)
    b.armored_window_band((0.0, +6.92, 4.8), 16.4, 1.65, axis="X", n_panes=5, ember_ratio=0.60, seed=17)
    # Steep ash-shedding industrial clerestory roof (Z = 8.2..12.8 m)
    b.ash_shedding_pitched_roof(19.8, 13.8, 8.2, 12.6, mat="cf_oxidized_iron", n_ribs=6, wealth_band="mid_tier")
    b.ore_riser_bundle(-9.7, +2.0, 0.4, 8.0, radius=0.22, offset_axis="Y")
    _cf_dress_foundry_shell_tier3(b, hx=9.85, hy=6.88, z_plinth=4.0, z_roof=12.6, wealth_band="mid_tier", door_w=4.0)


# MODULE 06: `cf_basalt_terrace_hab` (18 x 14 x 17 m)
def build_cf_basalt_terrace_hab(b: Any) -> None:
    a = _cf_adapter(b, "mid_tier")
    # Battered basalt plinth (Z = 0..3.8 m)
    b.box((0.0, 0.0, 1.9), (17.9, 13.9, 3.8), "cf_obsidian_basalt", bucket="masonry")
    b.flush_blast_portal(-7.0, width=3.6, height=3.1)
    # 3 Stepped dark basalt & oxidized-iron terraced residential stories (Z = 3.8..12.2 m)
    for fi in range(3):
        z0 = 3.8 + fi * 2.8
        d_f = 12.2 - fi * 0.9
        y_off = 0.25 + fi * 0.35
        b.box((0.0, y_off, z0 + 1.4), (17.2, d_f, 2.72), "cf_obsidian_basalt" if fi != 1 else "cf_forged_gunmetal", bucket="plate")
        b.box((0.0, y_off - d_f * 0.5 - 0.35, z0 + 0.14), (15.6, 0.70, 0.28), "cf_dark_frame", bucket="frame")
        b.box((0.0, y_off - d_f * 0.5 - 0.62, z0 + 0.72), (15.4, 0.14, 0.92), "cf_furnace_grate", bucket="frame")
        b.armored_window_band((0.0, y_off - d_f * 0.5 - 0.02, z0 + 1.55), 14.2, 1.35, axis="X", n_panes=5, ember_ratio=0.75, seed=fi * 3 + 1)
        b.armored_window_band((0.0, y_off + d_f * 0.5 + 0.02, z0 + 1.55), 13.6, 1.20, axis="X", n_panes=4, ember_ratio=0.55, seed=fi * 3 + 2)
    # Ash-shedding sloped industrial cap (Z = 12.2..16.6 m)
    b.ash_shedding_pitched_roof(17.8, 11.6, 12.2, 16.5, mat="cf_oxidized_iron", n_ribs=5, wealth_band="mid_tier")
    b.ore_riser_bundle(+8.6, +1.5, 0.4, 12.0, radius=0.20, offset_axis="Y")
    _cf_dress_foundry_shell_tier3(b, hx=8.85, hy=6.88, z_plinth=3.8, z_roof=16.4, wealth_band="mid_tier", door_w=3.6)
    for sx in (-1.0, +1.0):
        t3.add_awning_tension_strut_and_grommet(a, p_wall=(sx * 2.1, -6.78, 3.85), p_edge=(sx * 2.1, -6.96, 3.30), strut_r=0.032)


# MODULE 07: `cf_metallurgy_assay_lab` (22 x 16 x 19 m)
def build_cf_metallurgy_assay_lab(b: Any) -> None:
    a = _cf_adapter(b, "upscale")
    # Anchored volcanic basalt sub-base (Z = 0..4.4 m)
    b.box((0.0, 0.0, 2.2), (21.6, 15.8, 4.4), "cf_obsidian_basalt", bucket="masonry")
    b.flush_blast_portal(-8.0, width=4.0, height=3.3)
    # Cantilevered upper lab shell (Z = 4.4..13.8 m) with heat-blued shear louvers
    b.chamfer_box((0.0, 0.0, 9.1), (21.2, 15.0, 9.4), cut=1.6, mat="cf_forged_gunmetal", bucket="plate")
    for rx in (-9.4, -4.7, 0.0, +4.7, +9.4):
        for sy in (-1.0, +1.0):
            b.beam((rx, sy * 7.52, 0.6), (rx, sy * 7.05, 14.0), 0.64, 0.84, "cf_blued_titanium", bucket="armor")
    for z_w in (6.7, 11.0):
        b.armored_window_band((0.0, -7.52, z_w), 17.2, 1.9, axis="X", n_panes=6, ember_ratio=0.60, seed=int(z_w))
        b.armored_window_band((0.0, +7.52, z_w), 17.2, 1.9, axis="X", n_panes=6, ember_ratio=0.50, seed=int(z_w) + 5)
    b.box((0.0, -7.64, 13.4), (18.4, 0.18, 0.24), "cf_glow_amber", bucket="raw")
    # Sloped roof + twin thermal-spectrometry containment domes (Z = 13.8..19.0 m)
    b.ash_shedding_pitched_roof(21.2, 14.8, 13.8, 17.2, mat="cf_blued_titanium", n_ribs=5, wealth_band="upscale")
    for dx in (-5.2, +5.2):
        b.cylinder((dx, 0.0, 17.0), 1.7, 1.2, "cf_dark_frame", segs=16, bucket="frame")
        b.sphere((dx, 0.0, 17.9), (1.50, 1.50, 1.02), "cf_blued_titanium", u_segs=16, v_segs=10, bucket="smooth")
        b.ring((dx, 0.0, 17.5), 1.65, 1.40, 0.20, "cf_glow_amber", segs=16, bucket="raw")
        t3.add_machined_anchor_flange(a, center=(dx, 0.0, 16.42), outer_r=1.88, inner_r=1.42, height=0.22, bolt_count=10, gusset_count=4)
    b.ore_riser_bundle(+10.55, 0.0, 0.4, 13.6, radius=0.22, offset_axis="Y")
    _cf_dress_foundry_shell_tier3(b, hx=10.65, hy=7.82, z_plinth=4.4, z_roof=18.8, wealth_band="upscale", door_w=4.0)
    t3.add_telescoping_hydraulic_piston(a, p0=(-10.55, -2.5, 0.6), p1=(-10.55, -2.5, 3.8), barrel_r=0.14)


# MODULE 08: `cf_ore_launch_atc_tower` (16 x 16 x 32 m)
def build_cf_ore_launch_atc_tower(b: Any) -> None:
    a = _cf_adapter(b, "upscale")
    # Armored Orbital Launch Customs ground hall (Z = 0..5.4 m, flush at Y = -8.0 m!)
    b.chamfer_box((0.0, 0.0, 2.7), (15.9, 15.9, 5.4), cut=1.6, mat="cf_obsidian_basalt", bucket="masonry")
    b.box((0.0, -7.2, 2.6), (6.4, 1.6, 5.2), "cf_obsidian_basalt", bucket="masonry")
    b.flush_blast_portal(-8.0, width=3.8, height=3.4)
    # Tapered gunmetal flight-ops tower shaft (Z = 5.4..21.0 m)
    bot = [(-5.4, -5.4), (5.4, -5.4), (5.4, 5.4), (-5.4, 5.4)]
    top = [(-3.9, -3.9), (3.9, -3.9), (3.9, 3.9), (-3.9, 3.9)]
    b.tapered_prism(bot, top, 5.4, 21.0, "cf_forged_gunmetal", bucket="armor")
    for z_slit in (9.0, 13.2, 17.4):
        y_s = -4.65 + (z_slit - 9.0) * 0.12
        b.box((0.0, y_s, z_slit), (3.6, 0.26, 1.2), "cf_glow_warm_win", bucket="raw")
        t3.add_angled_louver_vent_grille(a, center=(0.0, -y_s, z_slit), width=2.4, height=1.15, depth=0.16, blade_count=5, rot=(0.0, 0.0, math.pi), plenum_mat="emi_amber")
    # Cantilevered 360-deg opaque smoked blast-shutter ATC command deck (Z = 21.0..27.0 m — ZERO glass!)
    oct_low = [(5.4 * math.cos(ag), 5.4 * math.sin(ag)) for ag in [math.pi / 8 + i * math.pi / 4 for i in range(8)]]
    oct_mid = [(7.7 * math.cos(ag), 7.7 * math.sin(ag)) for ag in [math.pi / 8 + i * math.pi / 4 for i in range(8)]]
    oct_hi = [(6.9 * math.cos(ag), 6.9 * math.sin(ag)) for ag in [math.pi / 8 + i * math.pi / 4 for i in range(8)]]
    b.tapered_prism(oct_low, oct_mid, 21.0, 22.6, "cf_blued_titanium", bucket="armor")
    b.tapered_prism(oct_mid, oct_hi, 22.6, 25.4, "cf_shutter_window_dark", bucket="raw")
    b.ring((0.0, 0.0, 23.8), 6.4, 5.8, 1.8, "cf_glow_warm_win", segs=16, bucket="raw")
    for mi in range(8):
        ma = math.pi / 8 + mi * math.pi / 4
        b.beam((math.cos(ma) * 7.65, math.sin(ma) * 7.65, 22.6), (math.cos(ma) * 6.85, math.sin(ma) * 6.85, 25.4), 0.36, 0.40, "cf_dark_frame", bucket="frame")
    b.tapered_prism(oct_hi, oct_low, 25.4, 27.0, "cf_blued_titanium", bucket="armor")
    b.cylinder((0.0, 0.0, 27.15), 5.0, 0.25, "cf_ash_crust", segs=16, bucket="smooth", r_top=3.2)
    # Orbital launch telemetry radar & amber approach beacon mast (Z = 27.0..32.0 m) + Fresnel strobes
    b.tube((0.0, 0.0, 27.0), (0.0, 0.0, 32.0), 0.32, "cf_dark_frame", segs=10, bucket="smooth", r1=0.10)
    b.box((0.0, 0.0, 29.4), (4.8, 0.38, 0.90), "cf_forged_gunmetal", bucket="frame")
    b.cylinder((0.0, 0.0, 31.6), 0.34, 0.72, "cf_glow_amber", segs=12, bucket="raw")
    for sx in (-3.2, +3.2):
        t3.add_fresnel_strobe_beacon(a, center=(sx, 0.0, 27.02), radius=0.18, height=0.36, emitter_mat="emi_amber")
    b.ore_riser_bundle(+4.8, 0.0, 5.4, 20.6, radius=0.20, offset_axis="Y")
    _cf_dress_foundry_shell_tier3(b, hx=7.85, hy=7.85, z_plinth=5.2, z_roof=31.5, wealth_band="upscale", door_w=3.8)


# MODULE 09: `cf_smelter_foundry_hall` (24 x 16 x 18 m)
def build_cf_smelter_foundry_hall(b: Any) -> None:
    a = _cf_adapter(b, "industrial")
    # Heavy basalt furnace foundation & oxidized-iron industrial hall (Z = 0..11.2 m)
    b.box((0.0, 0.0, 1.8), (23.9, 15.9, 3.6), "cf_obsidian_basalt", bucket="masonry")
    b.box((0.0, 0.0, 7.4), (22.6, 14.8, 7.6), "cf_oxidized_iron", bucket="armor")
    b.flush_blast_portal(-8.0, width=4.6, height=3.8, glow_mat="cf_glow_amber")
    # 5 Heavy exterior dark-steel structural frame bents + bolted knee gussets
    for bx in (-10.8, -5.4, 0.0, +5.4, +10.8):
        for sy in (-1.0, +1.0):
            b.box((bx, sy * 7.52, 5.8), (0.90, 0.90, 11.4), "cf_dark_frame", bucket="frame")
            if abs(bx) > 3.0 or sy > 0:
                t3.add_gusset_bracket_rib(a, center=(bx, sy * 7.55, 3.62), length=0.60, height=0.86, thick=0.10, flange_w=0.20, rot=(0.0, 0.0, -math.pi * 0.5 if sy < 0 else math.pi * 0.5))
    # Deep ember-lit molten kiln Tier-3 louver banks along both flanks
    for bx in (-8.1, -2.7, +2.7, +8.1):
        t3.add_angled_louver_vent_grille(a, center=(bx, -7.42, 8.0), width=3.6, height=2.3, depth=0.26, blade_count=7, plenum_mat="emi_red")
        t3.add_angled_louver_vent_grille(a, center=(bx, +7.42, 8.0), width=3.6, height=2.3, depth=0.26, blade_count=7, rot=(0.0, 0.0, math.pi), plenum_mat="emi_amber")
    # Steep ash-shedding smelter roof + twin horizontal bronze pressure kilns + twin exhaust flues (Z = 11.2..18.0 m)
    b.ash_shedding_pitched_roof(23.2, 15.0, 11.2, 15.6, mat="cf_forged_gunmetal", n_ribs=6, wealth_band="industrial")
    for dx in (-6.5, +6.5):
        b.cylinder((dx, +3.4, 13.4), 2.15, 5.0, "cf_brass_manifold", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((dx, -3.2, 15.8), 0.85, 3.8, "cf_dark_frame", segs=12, bucket="smooth")
        b.ring((dx, -3.2, 17.5), 0.96, 0.62, 0.45, "cf_glow_magma", segs=12, bucket="raw")
        t3.add_rotary_handwheel_valve(a, center=(dx, +5.55, 13.4), radius=0.40, rot=(-math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red")
    b.ore_riser_bundle(+11.6, 0.0, 0.4, 12.2, radius=0.34, offset_axis="Y", wealth_band="industrial")
    b.ore_riser_bundle(-11.6, 0.0, 0.4, 12.2, radius=0.34, offset_axis="Y", wealth_band="industrial")
    _cf_dress_foundry_shell_tier3(b, hx=11.8, hy=7.85, z_plinth=3.6, z_roof=17.6, wealth_band="industrial", door_w=4.6, include_mfd=False)


# MODULE 10: `cf_soot_warren_shanty` (10 x 8 x 7.6 m — Cinder-Soot Workers' Warren ONLY!)
def build_cf_soot_warren_shanty(b: Any) -> None:
    a = _cf_adapter(b, "poor")
    # Rough soot-stained volcanic basalt rubble base + corrugated iron salvage walls (Z = 0..4.6 m)
    b.box((0.0, 0.0, 0.7), (9.9, 7.9, 1.4), "cf_obsidian_basalt", bucket="masonry")
    b.box((0.0, 0.0, 3.0), (9.6, 7.6, 3.4), "cf_slag_shanty", bucket="plate")
    # Patched salvaged corrugated furnace plates bolted asymmetrically
    t3.add_corrugated_ribbed_sheet_panel(a, center=(-2.8, -3.86, 2.8), width=3.1, height=2.3, depth=0.10, ribs=7, sheet_mat="gunmetal")
    t3.add_corrugated_ribbed_sheet_panel(a, center=(+3.0, +3.86, 3.1), width=2.8, height=2.0, depth=0.10, ribs=6, rot=(0.0, 0.0, math.pi), sheet_mat="hull")
    b.flush_blast_portal(-4.0, x_center=+0.8, width=2.4, height=2.6, is_shanty=True)
    # Small glowing amber soot-warren porthole slits + exhaust vent louver
    b.box((-2.6, -3.88, 2.9), (1.35, 0.12, 0.95), "cf_glow_warm_win", bucket="raw")
    b.box((+2.8, +3.88, 3.1), (1.15, 0.12, 0.85), "cf_glow_warm_win", bucket="raw")
    t3.add_angled_louver_vent_grille(a, center=(-2.6, -3.88, 1.85), width=1.15, height=0.58, depth=0.10, blade_count=4, plenum_mat="dark")
    # Steep ash-shedding corrugated pitched roof (Z = 4.6..7.18 m, top <= 7.6 m)
    b.ash_shedding_pitched_roof(9.8, 7.8, 4.6, 7.18, mat="cf_slag_shanty", n_ribs=4, wealth_band="poor")
    # Tapped illicit heat pipe w/ flanged elbow + shutoff valve & crooked iron chimney flue
    b.tube((-4.7, -1.2, 0.2), (-4.7, -1.2, 6.2), 0.16, "cf_brass_manifold", segs=10, bucket="smooth")
    t3.add_flanged_pipe_elbow_manifold(a, center=(-4.7, -1.2, 1.4), pipe_r=0.14, bend_r=0.24, angle_deg=90.0, pipe_mat="brass")
    t3.add_rotary_handwheel_valve(a, center=(-4.7, -1.52, 1.45), radius=0.19, rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red")
    b.tube((+3.6, +2.4, 5.2), (+3.6, +2.4, 7.52), 0.24, "cf_dark_frame", segs=10, bucket="smooth")
    # Soot-caked breaker panel, junction box, braided jumper hose & anchor D-ring
    t3.add_cable_gland_junction_box(a, center=(+4.82, -1.2, 1.65), width=0.42, height=0.48, depth=0.10, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_industrial_toggle_breaker_panel(a, center=(-1.8, +3.85, 1.65), width=0.52, height=0.64, depth=0.10, cols=3, rows=2, rot=(0.0, 0.0, math.pi))
    t3.add_braided_hose_loom(a, p0=(-4.7, -0.8, 0.6), p1=(-4.75, 0.2, 1.3), p2=(-4.75, 1.6, 1.1), p3=(-4.7, 2.4, 0.6), radius=0.042, strands=2, n_clamps=3, hose_mat="brass")
    t3.add_tie_down_d_ring_recess(a, center=(-4.2, -3.55, 0.05), size=0.38, depth=0.04)


# MODULE 11: `cf_lava_baffle_bridge` (28 x 10 x 9 m — Arched steel magma-canal bridge!)
def build_cf_lava_baffle_bridge(b: Any) -> None:
    a = _cf_adapter(b, "industrial")
    # Deep volcanic basalt end abutments plunging below magma surface (`Z = -4.5..0.15 m`)
    for sx in (-12.4, +12.4):
        b.box((sx, 0.0, -2.15), (3.2, 9.6, 4.7), "cf_obsidian_basalt", bucket="masonry")
        for sy in (-1.0, +1.0):
            prow_bot = [(sx - 1.4, sy * 4.2), (sx + 1.4, sy * 4.2), (sx, sy * 5.0)]
            prow_top = [(sx - 1.0, sy * 4.0), (sx + 1.0, sy * 4.0), (sx, sy * 4.7)]
            b.tapered_prism(prow_bot, prow_top, -4.5, 0.25, "cf_forged_gunmetal", bucket="armor")
    # Solid armored bridge deck (`Z = -0.35..+0.20 m`) + Tier-3 perforated furnace-grate trench (walkable!)
    b.box((0.0, 0.0, -0.08), (28.0, 8.8, 0.56), "cf_forged_gunmetal", bucket="armor")
    t3.add_grated_trench_frame(a, center=(0.0, 0.0, 0.18), length=26.0, width=5.0, depth=0.10, bar_pitch=0.32, trough_mat="emi_amber")
    # Underslung angled steel radiant heat-baffle shields deflecting molten magma updrafts!
    for bx in (-9.0, -5.4, -1.8, +1.8, +5.4, +9.0):
        for sy in (-1.0, +1.0):
            b.box((bx, sy * 4.15, -1.15), (3.2, 0.26, 2.25), "cf_blued_titanium", bucket="armor", rot=(sy * 0.42, 0.0, 0.0))
    # Underslung arched gunmetal box-girder ribs spanning -11.5..+11.5 m
    n_arch = 8
    for sy in (-3.6, +3.6):
        for i in range(n_arch):
            t0 = i / n_arch
            t1 = (i + 1) / n_arch
            x0 = -11.4 + 22.8 * t0
            x1 = -11.4 + 22.8 * t1
            z0 = -3.4 + 3.0 * math.sin(math.pi * t0)
            z1 = -3.4 + 3.0 * math.sin(math.pi * t1)
            b.beam((x0, sy, z0), (x1, sy, z1), 0.55, 0.72, "cf_dark_frame", bucket="armor")
    # Heavy side truss parapets + overhead portal gantry frames + Tier-3 gussets, coping & Fresnel strobes!
    for sy in (-4.2, +4.2):
        b.box((0.0, sy, 0.95), (27.6, 0.44, 1.50), "cf_forged_gunmetal", bucket="armor")
        b.box((0.0, sy * 0.94, 0.36), (26.6, 0.16, 0.14), "cf_glow_amber", bucket="raw")
        t3.add_architectural_coping_drip_trim(a, center=(0.0, sy, 1.72), length=26.8, width=0.46, height=0.14, joints=6)
        for px in (-10.0, -5.0, 0.0, +5.0, +10.0):
            b.box((px, sy, 2.35), (0.58, 0.62, 4.1), "cf_dark_frame", bucket="frame")
            t3.add_gusset_bracket_rib(a, center=(px, sy - math.copysign(0.32, sy), 3.35), length=0.52, height=0.72, thick=0.08, flange_w=0.16, rot=(0.0, 0.0, math.pi * 0.5 if sy < 0 else -math.pi * 0.5))
        b.box((0.0, sy, 4.25), (20.8, 0.44, 0.44), "cf_dark_frame", bucket="frame")
    # Overhead braced heat-shield portal tie beams at X = -10, 0, +10 m (clear height > 3.8 m!)
    for px in (-10.0, 0.0, +10.0):
        b.box((px, 0.0, 4.25), (0.62, 8.8, 0.46), "cf_blued_titanium", bucket="armor")
        b.box((px, 0.0, 3.96), (0.28, 6.4, 0.14), "cf_glow_amber", bucket="raw")
        for sy in (-4.2, +4.2):
            t3.add_fresnel_strobe_beacon(a, center=(px, sy, 4.48), radius=0.14, height=0.22, emitter_mat="emi_amber")


# MODULE 12: `cf_heat_radiator_fin_tower` (8 x 8 x 29 m — Giant thermal radiator fin spire!)
def build_cf_heat_radiator_fin_tower(b: Any) -> None:
    a = _cf_adapter(b, "industrial")
    # Anchored octagonal basalt pedestal (Z = -1.0..3.0 m)
    b.chamfer_box((0.0, 0.0, 1.0), (7.8, 7.8, 4.0), cut=1.6, mat="cf_obsidian_basalt", bucket="masonry")
    t3.add_machined_anchor_flange(a, center=(0.0, 0.0, 3.00), outer_r=2.15, inner_r=1.42, height=0.28, bolt_count=12, gusset_count=6)
    # Heavy dark-steel central thermal core conduit (Z = 3.0..26.5 m)
    b.cylinder((0.0, 0.0, 14.8), 1.45, 23.6, "cf_forged_gunmetal", segs=16, bucket="armor", r_top=1.10)
    for z_core in (5.0, 9.0, 13.0, 17.0, 21.0, 24.5):
        b.ring((0.0, 0.0, z_core), 1.62, 1.15, 0.55, "cf_glow_magma", segs=16, bucket="raw")
    # 4 Giant radial wings of stacked weathered heat-blued titanium cooling fins (`Z = 3.6..25.6 m`)!
    for a_deg in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(a_deg)
        c, s = math.cos(rad), math.sin(rad)
        b.box((c * 3.55, s * 3.55, 14.6), (0.34, 0.34, 22.0), "cf_dark_frame", bucket="frame")
        for fi in range(14):
            fz = 4.0 + fi * 1.58
            fin_len = 2.45 - fi * 0.04
            cx = c * (1.30 + fin_len * 0.5)
            cy = s * (1.30 + fin_len * 0.5)
            sx_f = fin_len if abs(c) > 0.5 else 0.24
            sy_f = fin_len if abs(s) > 0.5 else 0.24
            b.box((cx, cy, fz), (sx_f, sy_f, 0.62), "cf_blued_titanium", bucket="plate")
    # 4 Bronze intake manifold elbows + handwheel shutoff valves feeding the radiator core at base
    for a_deg in (45.0, 135.0, 225.0, 315.0):
        rad = math.radians(a_deg)
        c, s = math.cos(rad), math.sin(rad)
        b.tube((c * 3.2, s * 3.2, 0.3), (c * 1.6, s * 1.6, 3.8), 0.28, "cf_brass_manifold", segs=10, bucket="smooth")
        t3.add_flanged_pipe_elbow_manifold(a, center=(c * 2.45, s * 2.45, 3.15), pipe_r=0.22, bend_r=0.38, angle_deg=90.0, rot=(0.0, 0.0, rad), pipe_mat="brass")
    for sx in (-1.0, +1.0):
        t3.add_rotary_handwheel_valve(a, center=(sx * 3.65, 0.0, 1.85), radius=0.26, rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0), wheel_mat="accent_red")
    t3.add_cooling_fin_heatsink_block(a, center=(0.0, -3.55, 1.55), width=1.65, depth=0.32, height=1.25, fin_count=9, fin_mat="chrome", pipe_mat="brass")
    t3.add_industrial_toggle_breaker_panel(a, center=(0.0, +3.78, 1.65), width=0.62, height=0.76, depth=0.12, rot=(0.0, 0.0, math.pi))
    # Flared exhaust vent crown + Fresnel amber thermal beacon (Z = 26.2..28.0 m)
    b.ring((0.0, 0.0, 26.8), 1.75, 1.05, 1.10, "cf_dark_frame", segs=16, bucket="armor")
    b.cylinder((0.0, 0.0, 27.0), 1.00, 0.45, "cf_glow_magma", segs=14, bucket="raw")
    b.tube((+1.5, 0.0, 26.0), (+1.5, 0.0, 27.62), 0.09, "cf_dark_frame", segs=8, bucket="fine")
    t3.add_fresnel_strobe_beacon(a, center=(+1.5, 0.0, 27.62), radius=0.16, height=0.36, emitter_mat="emi_amber")


# MODULE 13: `cf_ash_shield_gallery` (14 x 10 x 11.5 m — Pressurized ash-shield market canopy!)
def build_cf_ash_shield_gallery(b: Any) -> None:
    a = _cf_adapter(b, "industrial")
    # 4 Heavy basalt & gunmetal side piers leaving a wide 11.4 m clear walkable street underneath!
    for sx in (-6.4, +6.4):
        for sy in (-3.8, +3.8):
            b.box((sx, sy, 1.1), (1.18, 1.28, 2.2), "cf_obsidian_basalt", bucket="masonry")
            b.box((sx, sy, 4.6), (0.88, 0.98, 5.2), "cf_forged_gunmetal", bucket="armor")
            t3.add_machined_anchor_flange(a, center=(sx, sy, 2.20), outer_r=0.70, inner_r=0.32, height=0.18, bolt_count=8, gusset_count=4)
            t3.add_recessed_hex_bolt_plate(a, center=(sx - math.copysign(0.46, sx), sy, 3.85), width=0.54, height=0.72, thick=0.04, cols=2, rows=3, rot=(0.0, -math.pi * 0.5 if sx > 0 else math.pi * 0.5, 0.0))
        b.tube((sx * 0.92, -4.9, 7.0), (sx * 0.92, +4.9, 7.0), 0.28, "cf_brass_manifold", segs=12, bucket="smooth")
        t3.add_flanged_pipe_elbow_manifold(a, center=(sx * 0.92, -4.2, 6.65), pipe_r=0.20, bend_r=0.34, angle_deg=90.0, pipe_mat="brass")
        t3.add_rotary_handwheel_valve(a, center=(sx * 0.96, 0.0, 2.65), radius=0.22, rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0), wheel_mat="accent_red")
    # 3 Angular heavy pitched steel blast-arch trusses (Z = 7.0..11.3 m)
    arch_pts = [
        (-6.5, 7.0), (-5.2, 9.4), (-2.2, 11.0), (0.0, 11.3),
        (+2.2, 11.0), (+5.2, 9.4), (+6.5, 7.0),
    ]
    for ry in (-4.4, 0.0, +4.4):
        for i in range(len(arch_pts) - 1):
            x0, z0 = arch_pts[i]
            x1, z1 = arch_pts[i + 1]
            b.beam((x0, ry, z0), (x1, ry, z1), 0.38, 0.52, "cf_dark_frame", bucket="frame")
    # Steep armored ash-deflecting steel side roof plates + central opaque louvered heat-shield spine (ZERO glass!)
    for side in (-1.0, +1.0):
        b.box((side * 4.5, 0.0, 9.65), (3.9, 9.8, 0.22), "cf_blued_titanium", bucket="armor", rot=(0.0, -side * 0.62, 0.0))
        b.box((side * 4.5, 0.0, 9.82), (3.4, 9.4, 0.14), "cf_ash_crust", bucket="smooth", rot=(0.0, -side * 0.62, 0.0))
        t3.add_awning_tension_strut_and_grommet(a, p_wall=(side * 6.0, -3.8, 6.9), p_edge=(side * 4.4, -3.8, 9.4), strut_r=0.04)
        t3.add_fresnel_strobe_beacon(a, center=(side * 6.4, -4.2, 7.22), radius=0.14, height=0.28, emitter_mat="emi_amber")
    b.box((0.0, 0.0, 11.15), (4.6, 9.8, 0.16), "cf_shutter_window_dark", bucket="plate")
    for hx in (-3.2, 0.0, +3.2):
        hz = 10.45 if hx == 0.0 else 9.45
        b.box((hx, 0.0, hz), (0.34, 9.2, 0.16), "cf_glow_amber", bucket="raw")


# MODULE 14: `cf_heavy_foundry_hoist_tower` (10 x 10 x 22 m — Cliffside heavy freight hoist!)
def build_cf_heavy_foundry_hoist_tower(b: Any) -> None:
    a = _cf_adapter(b, "industrial")
    # Deep cliffside basalt anchorage caisson (Z = -2.0..2.2 m)
    b.box((0.0, 0.0, 0.1), (9.9, 9.9, 4.2), "cf_obsidian_basalt", bucket="masonry")
    # 4 Heavy bolted gunmetal corner hoist columns rising Z = 2.0..20.6 m + anchor flanges
    for sx in (-4.1, +4.1):
        for sy in (-4.1, +4.1):
            b.box((sx, sy, 11.3), (1.20, 1.20, 18.6), "cf_forged_gunmetal", bucket="armor")
            t3.add_machined_anchor_flange(a, center=(sx, sy, 2.20), outer_r=0.80, inner_r=0.38, height=0.22, bolt_count=8, gusset_count=4)
    # Heavy industrial X-bracing trusses on East/West/North faces (leaving -Y front boarding 100% OPEN!)
    for z0 in (2.4, 7.0, 11.6, 16.0):
        z1 = z0 + 4.4
        for sx in (-4.1, +4.1):
            b.beam((sx, -3.6, z0), (sx, +3.6, z1), 0.30, 0.30, "cf_dark_frame", bucket="frame")
            b.beam((sx, +3.6, z0), (sx, -3.6, z1), 0.30, 0.30, "cf_dark_frame", bucket="frame")
        b.beam((-3.6, +4.1, z0), (+3.6, +4.1, z1), 0.30, 0.30, "cf_dark_frame", bucket="frame")
        b.beam((+3.6, +4.1, z0), (-3.6, +4.1, z1), 0.30, 0.30, "cf_dark_frame", bucket="frame")
    # Twin bronze hydraulic guide rails & boarding decks at Z = 0 m & Z = 16 m (100% OPEN boarding!)
    for rx in (-2.4, +2.4):
        b.box((rx, +2.8, 11.0), (0.36, 0.46, 19.2), "cf_brass_manifold", bucket="frame")
    for zp in (0.15, 16.0):
        t3.add_grated_trench_frame(a, center=(0.0, -3.4, zp + 0.08), length=6.2, width=2.6, depth=0.14, bar_pitch=0.24, trough_mat="emi_amber")
        b.box((0.0, -4.6, zp + 3.4), (6.8, 0.56, 0.42), "cf_oxidized_iron", bucket="armor")
        b.box((0.0, -4.74, zp + 3.2), (5.8, 0.14, 0.14), "cf_glow_amber", bucket="raw")
        t3.add_sliding_door_track_and_seal(a, center=(0.0, -4.42, zp + 3.15), length=5.8, track_w=0.15, track_h=0.15, is_overhead=True)
        t3.add_keypad_access_terminal(a, center=(+3.42, -4.62, zp + 1.38), width=0.26, height=0.40, depth=0.09, status_mat="emi_amber")
        t3.add_industrial_toggle_breaker_panel(a, center=(-3.42, -4.62, zp + 1.52), width=0.52, height=0.64, depth=0.10, cols=3, rows=2)
    # Heavy armored freight hoist cage parked cleanly in shaft (Z = 6.0..9.6 m — opaque dark blast shutters, ZERO glass!)
    b.box((0.0, 0.0, 6.2), (4.6, 4.6, 0.46), "cf_forged_gunmetal", bucket="armor")
    b.box((0.0, 0.0, 9.4), (4.6, 4.6, 0.40), "cf_forged_gunmetal", bucket="armor")
    b.box((0.0, 0.0, 7.8), (4.2, 4.2, 2.75), "cf_shutter_window_dark", bucket="raw")
    b.box((0.0, 0.0, 7.8), (3.5, 3.5, 2.05), "cf_glow_warm_win", bucket="raw")
    for cx_m in (-2.10, +2.10):
        for cy_m in (-2.10, +2.10):
            b.box((cx_m, cy_m, 7.8), (0.24, 0.24, 2.82), "cf_dark_frame", bucket="frame")
    # Overhead twin cable-winch bullwheel machinery crown (Z = 19.8..22.0 m) + hydraulic dampers & Fresnel beacons
    b.box((0.0, 0.0, 20.8), (9.8, 9.8, 2.0), "cf_blued_titanium", bucket="armor")
    for wx in (-2.0, +2.0):
        b.cylinder((wx, 0.0, 20.8), 2.4, 0.90, "cf_brass_manifold", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    for sx in (-3.6, +3.6):
        t3.add_telescoping_hydraulic_piston(a, p0=(sx, +3.6, 18.0), p1=(sx, +3.6, 20.0), barrel_r=0.15)
        t3.add_fresnel_strobe_beacon(a, center=(sx, -3.6, 21.82), radius=0.16, height=0.22, emitter_mat="emi_amber")
    b.box((0.0, 0.0, 21.88), (9.2, 9.2, 0.22), "cf_ash_crust", bucket="smooth")


# MODULE 15: `cf_basalt_heat_wall` (24 x 8 x 15 m — Volcanic heat-deflection bastion wall!)
def build_cf_basalt_heat_wall(b: Any) -> None:
    a = _cf_adapter(b, "industrial")
    # Deep basalt cliff-anchorage caisson down to Z = -3.0 m
    b.box((0.0, 0.0, 0.8), (24.0, 7.6, 7.6), "cf_obsidian_basalt", bucket="masonry")
    # Swept-back sloped heat-deflecting armored basalt-and-gunmetal curtain wall (Z = 0..14.6 m)
    pts_yz = [(-3.9, 0.0), (+3.6, 0.0), (+2.8, 13.0), (-1.1, 14.6), (-3.9, 7.4)]
    b.extrude_poly(pts_yz, 24.0, axis="X", center=(0.0, 0.0, 0.0), mat="cf_forged_gunmetal", bucket="armor")
    # 3 Monumental angled heat-baffle blast wedges along the -Y thermal exposure face!
    for px in (-8.0, 0.0, +8.0):
        wedge_bot = [(px - 2.6, -1.2), (px + 2.6, -1.2), (px, -4.0)]
        wedge_top = [(px - 1.5, +0.2), (px + 1.5, +0.2), (px, -2.0)]
        b.tapered_prism(wedge_bot, wedge_top, -2.8, 14.4, "cf_blued_titanium", bucket="armor")
        b.beam((px, -3.9, 0.4), (px, -1.9, 14.5), 0.40, 0.52, "cf_dark_frame", bucket="frame")
        t3.add_fresnel_strobe_beacon(a, center=(px, +0.4, 14.55), radius=0.22, height=0.42, emitter_mat="emi_amber")
    # Tier-3 ballistic blast tiles, glowing exhaust louver banks & leeward gussets
    for vx in (-4.0, +4.0):
        t3.add_ballistic_reactive_armor_tile(a, center=(vx, -3.82, 4.8), width=2.4, height=1.6, thick=0.16, stripe_mat="hazard")
        t3.add_angled_louver_vent_grille(a, center=(vx, -2.42, 11.2), width=2.8, height=1.2, depth=0.22, blade_count=6, plenum_mat="emi_amber")
        t3.add_gusset_bracket_rib(a, center=(vx, +2.85, 8.2), length=0.95, height=1.75, thick=0.12, flange_w=0.22, rot=(0.0, 0.0, math.pi * 0.5))
    # Interior leeward parapet patrol catwalk + grated trench + breaker cabinet
    b.box((0.0, +2.8, 10.2), (23.8, 2.2, 0.36), "cf_furnace_grate", bucket="plate")
    b.box((0.0, +3.85, 10.9), (23.8, 0.16, 1.05), "cf_dark_frame", bucket="frame")
    t3.add_grated_trench_frame(a, center=(0.0, +2.8, 10.36), length=21.6, width=1.15, depth=0.08, bar_pitch=0.24, trough_mat="emi_amber")
    t3.add_architectural_coping_drip_trim(a, center=(0.0, +2.45, 13.05), length=22.4, width=0.38, height=0.20, joints=5, rot=(0.0, 0.0, math.pi))
    t3.add_industrial_toggle_breaker_panel(a, center=(0.0, +3.52, 11.25), width=0.64, height=0.76, depth=0.12, rot=(0.0, 0.0, math.pi))
    b.box((0.0, +0.5, 14.35), (22.8, 2.2, 0.26), "cf_ash_crust", bucket="smooth")


# MODULE 16: `cf_ore_pipeline_conduit` (12 x 3.6 x 3.6 m — Molten-ore & slag-slurry pipeline!)
def build_cf_ore_pipeline_conduit(b: Any) -> None:
    a = _cf_adapter(b, "industrial")
    # Sintered basalt trench curb & Tier-3 glowing ember inspection grate (Z = -0.4..+0.18 m)
    b.box((0.0, 0.0, -0.14), (12.0, 3.5, 0.52), "cf_obsidian_basalt", bucket="masonry")
    t3.add_grated_trench_frame(a, center=(0.0, 0.0, 0.14), length=11.6, width=2.45, depth=0.12, bar_pitch=0.22, trough_mat="emi_red")
    # Twin large insulated slag/ore mainlines + overhead return pressure line (Z = 0.8..3.1 m)
    for sy, pz, rad, mat_p in (
        (-0.88, 1.60, 0.42, "cf_oxidized_iron"),
        (+0.88, 1.60, 0.42, "cf_oxidized_iron"),
        (0.0, 2.68, 0.30, "cf_brass_manifold"),
    ):
        b.tube((-6.0, sy, pz), (+6.0, sy, pz), rad, mat_p, segs=14, bucket="smooth")
    # Heavy steel A-saddle stanchions & clamp rings + bolted gussets
    for sx in (-5.2, -1.75, +1.75, +5.2):
        b.box((sx, 0.0, 1.45), (0.46, 2.85, 2.75), "cf_dark_frame", bucket="frame")
        b.ring((sx, -0.88, 1.60), 0.54, 0.42, 0.30, "cf_forged_gunmetal", segs=12, bucket="frame", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((sx, +0.88, 1.60), 0.54, 0.42, 0.30, "cf_forged_gunmetal", segs=12, bucket="frame", rot=(0.0, math.pi * 0.5, 0.0))
        t3.add_gusset_bracket_rib(a, center=(sx, -1.42, 0.16), length=0.36, height=0.58, thick=0.07, flange_w=0.15, rot=(0.0, 0.0, -math.pi * 0.5))
    # Tier-3 industrial shutoff handwheel valves, flanged manifolds, braided hose loom & pressure MFD!
    for vx in (-3.5, +3.5):
        t3.add_rotary_handwheel_valve(a, center=(vx, -1.35, 1.60), radius=0.28, spokes=5, rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red")
        t3.add_flanged_pipe_elbow_manifold(a, center=(vx, +0.88, 1.60), pipe_r=0.28, bend_r=0.44, angle_deg=90.0, pipe_mat="brass")
    t3.add_recessed_mfd_bezel_screen(a, center=(0.0, -1.56, 1.62), width=0.72, height=0.56, depth=0.14, tile="reactor_core", led_mat="emi_amber")
    t3.add_cable_gland_junction_box(a, center=(0.0, +1.52, 1.56), width=0.48, height=0.58, depth=0.12, rot=(0.0, 0.0, math.pi))
    t3.add_braided_hose_loom(a, p0=(-1.6, -1.32, 0.58), p1=(-0.6, -1.48, 1.05), p2=(+0.6, -1.48, 1.05), p3=(+1.6, -1.32, 0.58), radius=0.048, strands=3, n_clamps=3, hose_mat="brass")


CF_BUILDERS: dict[str, Callable[[Any], None]] = {
    "cf_obsidian_command_spire": build_cf_obsidian_command_spire,
    "cf_slag_crucible_bastion": build_cf_slag_crucible_bastion,
    "cf_command_council_citadel": build_cf_command_council_citadel,
    "cf_geothermal_core_tower": build_cf_geothermal_core_tower,
    "cf_foundry_bazaar_hall": build_cf_foundry_bazaar_hall,
    "cf_basalt_terrace_hab": build_cf_basalt_terrace_hab,
    "cf_metallurgy_assay_lab": build_cf_metallurgy_assay_lab,
    "cf_ore_launch_atc_tower": build_cf_ore_launch_atc_tower,
    "cf_smelter_foundry_hall": build_cf_smelter_foundry_hall,
    "cf_soot_warren_shanty": build_cf_soot_warren_shanty,
    "cf_lava_baffle_bridge": build_cf_lava_baffle_bridge,
    "cf_heat_radiator_fin_tower": build_cf_heat_radiator_fin_tower,
    "cf_ash_shield_gallery": build_cf_ash_shield_gallery,
    "cf_heavy_foundry_hoist_tower": build_cf_heavy_foundry_hoist_tower,
    "cf_basalt_heat_wall": build_cf_basalt_heat_wall,
    "cf_ore_pipeline_conduit": build_cf_ore_pipeline_conduit,
}


def build_cinder_foundry_cache(
    theme_mats: dict[str, Any] | None = None,
    *,
    export_dir: str | None = None,
    part_ids: list[str] | None = None,
    twilight: bool = False,
    verbose: bool = True,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Builds all 16 bespoke Cinder Volcanic Foundry Nanite meshes, optionally exporting GLBs + manifest."""
    if not _HAS_BPY:
        raise RuntimeError("build_cinder_foundry_cache requires Blender (bpy)")

    mats = theme_mats if theme_mats is not None else build_cf_materials(twilight=twilight)
    cache: dict[str, Any] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    wanted = set(part_ids) if part_ids else None
    t0 = time.time()
    specs = [s for s in CF_PART_SPECS if wanted is None or s["id"] in wanted]
    for idx, spec in enumerate(specs, 1):
        pid = spec["id"]
        fn = CF_BUILDERS[pid]
        cb = CinderFoundryBuilder(pid)
        fn(cb)
        mesh = cb.finish(mats)
        cache[pid] = mesh

        tris = mk._mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = mk._mesh_bounds(mesh)
        size = [round(bmax[i] - bmin[i], 3) for i in range(3)]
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
            "is_building": spec["is_building"],
            "tier": spec["tier"],
            "wealth_band": spec["wealth_band"],
            "description": spec["desc"],
            "triangles": tris,
            "verts": verts,
            "declared_bounds_min": spec["bounds_min"],
            "declared_bounds_max": spec["bounds_max"],
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": size,
            "materials": slot_keys,
            "glb": f"{pid}.glb",
            "visual_glb": f"SourceAssets/generated/loc_kit/cinder_foundry_city_kit/{pid}.glb",
            "ue_mesh": f"{CF_UE_CONTENT_FOLDER}/SM_{pid}.SM_{pid}",
        })
        if verbose:
            print(
                f"[cinder_foundry_city_kit] ({idx:02d}/{len(specs):02d}) {pid:30s} | "
                f"{tris:7,d} tris | {size[0]:.1f}x{size[1]:.1f}x{size[2]:.1f}m | {len(slot_keys)} mats",
                flush=True,
            )

    manifest = {
        "library": "SpaceGame_Cinder_Foundry_City_Kit",
        "version": "1.0",
        "culture": "cinder_volcanic_foundry_scifi",
        "ue_content_folder": CF_UE_CONTENT_FOLDER,
        "module_count": len(manifest_parts),
        "total_unique_tris": total_tris,
        "avg_tris_per_module": round(total_tris / max(1, len(manifest_parts)), 1),
        "build_time_s": round(time.time() - t0, 2),
        "modules": manifest_parts,
    }
    if export_dir:
        mpath = os.path.join(export_dir, "cinder_foundry_city_kit_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[cinder_foundry_city_kit] Exported {len(manifest_parts)}/16 GLBs + manifest: {mpath} "
                f"({total_tris:,d} unique tris in {manifest['build_time_s']}s)",
                flush=True,
            )
    return cache, manifest


def main() -> None:
    if not _HAS_BPY:
        raise SystemExit("Run this script inside Blender 5.2+ via Tools/cloud_gpu.py blender ...")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_cf_materials(twilight=False)
    build_cinder_foundry_cache(mats, export_dir=CF_OUT_DIR, verbose=True)


if __name__ == "__main__":
    main()
