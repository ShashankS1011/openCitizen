"""Vesper Glacier City 16-Part Modular Architectural Kit (`Tools/blender/loc_kit/vesper_glacier_city_kit.py`).

Bespoke city-unique procedural Nanite modular architecture kit built specifically for
**Frostveil Spire** on the glaciated alpine ice-world **Vesper**. Exports 16 watertight,
high-detail, multi-material arctic-industrial sci-fi GLBs (`vf_*`) +
`vesper_glacier_city_kit_manifest.json` into
`SourceAssets/generated/loc_kit/vesper_glacier_city_kit/`.

Grounded Sci-Fi Arctic-Industrial Architectural Laws (Permanent Law #7):
  - ZERO historical Earth castles, timber chalets, 2024 shipping containers, or glossy toy plastic
    (ALL Principled BSDF materials enforce `Coat Weight = 0.0`).
  - Steep 55°-65° snow-shedding anodized blue-slate titanium & glacial basalt concrete architecture,
    heavy brushed steel ice-breaker prow armor, warm amber geothermal pipe conduits & glowing
    snow-melt sidewalk grates, frosted low-E triple-pane glazing, snow-dusted roof caps, and
    crisp cryo/thermal telemetry beacons.
  - Every enterable building shell (`10` parts) aligns its primary street-level recessed airlock
    doorway EXACTLY on its front facade plane (`local_y == bounds_min[1]`, facing `-Y`) so
    `Tools/sites/city_gen/city_interior_matcher.py` locks 1-to-1 flush (`0.0000 m` error).
  - Exact canonical bounding boxes (`VF_PART_SPECS`) are exported as a pure-Python constant
    (importable without `bpy`) so city generation, interior matching, previews, and tests share
    millimeter-exact geometry metadata.

16 Canonical `vf_*` Modules:
  Exterior Building Shells (10 — `tier2_3_flagship_nanite`):
    1.  vf_aurora_observatory_spire  (24 x 24 x 54 m) — Hero 62° snow-shedding observatory citadel spire
    2.  vf_heated_geodesic_dome      (20 x 20 x 14 m) — Luxury heated low-E glass & titanium biodome
    3.  vf_citadel_council_hall      (28 x 20 x 22 m) — Steep-gabled alpine civic council hall
    4.  vf_thermal_core_tower        (18 x 18 x 34 m) — 8-story vertical thermal-spine hab/research tower
    5.  vf_alpine_terrace_hab        (18 x 14 x 16 m) — 4-story stepped alpine terrace flats
    6.  vf_arcade_market_hall        (20 x 14 x 12 m) — Heated thermal-arcade trade & market hall
    7.  vf_cryo_research_lab         (22 x 16 x 18 m) — Cantilevered glaciology & atmospheric lab
    8.  vf_starport_control_tower    (16 x 16 x 30 m) — Fjord-approach heated-glass ATC spire
    9.  vf_geothermal_turbine_hall   (24 x 16 x 16 m) — Sub-glacial steam turbine & exchanger powerhouse
    10. vf_frost_shanty_crag_hab     (10 x  8 x 7.6m) — Weathered corrugated frost-crag worker shanty

  City-Unique Glacial Infrastructure Modules (6 — `tier1_micro_kit`):
    11. vf_icebreaker_prow_wall      (24 x  8 x 14 m) — Windward katabatic-gale & ice-splitting bastion wall
    12. vf_thermal_canopy_arch       (14 x 10 x 11 m) — Glazed titanium radiant-heated market street canopy
    13. vf_geothermal_conduit        (12 x 3.2 x 2.6m) — Twin insulated copper steam conduit + melt grate
    14. vf_geothermal_vent_stack     ( 6 x  6 x 15 m) — Fluted geothermal pressure-relief steam stack
    15. vf_funicular_lift_tower      (10 x 10 x 24 m) — Armored cliffside cable-funicular & lift pylon
    16. vf_icebreaker_dock_quay      (24 x 12 x 4.8m) — Frozen fjord ice-breaker dock bulkhead & melt apron

Usage on AWS NVIDIA L4 GPU (NEVER run local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/vesper_glacier_city_kit.py \\
      --sync-out SourceAssets/generated/loc_kit/vesper_glacier_city_kit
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
VF_UE_CONTENT_FOLDER = "/Game/Art/Modular/VesperGlacierCity"

VF_PART_SPECS: list[dict[str, Any]] = [
    # --- 10 Enterable Exterior Building Shells (tier2_3_flagship_nanite) ---
    {
        "id": "vf_aurora_observatory_spire",
        "category": "hero_landmark",
        "is_building": True,
        "tier": "tier2_3_flagship_nanite",
        "bounds_min": [-12.0, -12.0, 0.0],
        "bounds_max": [12.0, 12.0, 54.0],
        "wealth_band": "luxury",
        "desc": "54m flagship Vesper Aurora Observatory Citadel Spire w/ 62-deg snow-shedding blue-titanium buttresses, heated observation ring & aurora cupola",
    },
    {
        "id": "vf_heated_geodesic_dome",
        "category": "luxury_dome",
        "is_building": True,
        "tier": "tier2_3_flagship_nanite",
        "bounds_min": [-10.0, -10.0, 0.0],
        "bounds_max": [10.0, 10.0, 14.0],
        "wealth_band": "luxury",
        "desc": "20m geothermal-heated faceted low-E glass & anodized titanium geodesic biodome conservatory w/ warm snow-melt base ring & flush airlock",
    },
    {
        "id": "vf_citadel_council_hall",
        "category": "civic_hall",
        "is_building": True,
        "tier": "tier2_3_flagship_nanite",
        "bounds_min": [-14.0, -10.0, 0.0],
        "bounds_max": [14.0, 10.0, 22.0],
        "wealth_band": "luxury",
        "desc": "28x20m steep-gabled 58-deg snow-shedding slate-titanium Citadel Council Hall w/ thermal portico, shear buttresses & amber mullion glow",
    },
    {
        "id": "vf_thermal_core_tower",
        "category": "highrise_tower",
        "is_building": True,
        "tier": "tier2_3_flagship_nanite",
        "bounds_min": [-9.0, -9.0, 0.0],
        "bounds_max": [9.0, 9.0, 34.0],
        "wealth_band": "upscale",
        "desc": "34m 8-story vertical thermal-core alpine tower w/ exterior insulated copper geothermal risers, 60-deg snow-shedding crown & recessed airlock",
    },
    {
        "id": "vf_alpine_terrace_hab",
        "category": "midrise_residential",
        "is_building": True,
        "tier": "tier2_3_flagship_nanite",
        "bounds_min": [-9.0, -7.0, 0.0],
        "bounds_max": [9.0, 7.0, 16.0],
        "wealth_band": "mid_tier",
        "desc": "18x14m 4-story stepped alpine terrace residence w/ sheltered wind-balconies, 56-deg snow-shedding pitched titanium cap & warm portals",
    },
    {
        "id": "vf_arcade_market_hall",
        "category": "market_hall",
        "is_building": True,
        "tier": "tier2_3_flagship_nanite",
        "bounds_min": [-10.0, -7.0, 0.0],
        "bounds_max": [10.0, 7.0, 12.0],
        "wealth_band": "mid_tier",
        "desc": "20x14m heated Caldera Thermal Arcade market hall w/ recessed glowing low-E storefronts, radiant snow-melt lintels & geothermal manifolds",
    },
    {
        "id": "vf_cryo_research_lab",
        "category": "research_lab",
        "is_building": True,
        "tier": "tier2_3_flagship_nanite",
        "bounds_min": [-11.0, -8.0, 0.0],
        "bounds_max": [11.0, 8.0, 18.0],
        "wealth_band": "upscale",
        "desc": "22x16m cantilevered glaciology & cryo-botanical research lab w/ ice-breaker shear ribs, rooftop telemetry dishes & heated vestibule",
    },
    {
        "id": "vf_starport_control_tower",
        "category": "starport_atc",
        "is_building": True,
        "tier": "tier2_3_flagship_nanite",
        "bounds_min": [-8.0, -8.0, 0.0],
        "bounds_max": [8.0, 8.0, 30.0],
        "wealth_band": "upscale",
        "desc": "30m starport fjord-approach ATC tower w/ cantilevered 360-deg heated-glass flight deck, cryo-deicing beacon mast & customs ground lobby",
    },
    {
        "id": "vf_geothermal_turbine_hall",
        "category": "industrial_power",
        "is_building": True,
        "tier": "tier2_3_flagship_nanite",
        "bounds_min": [-12.0, -8.0, 0.0],
        "bounds_max": [12.0, 8.0, 16.0],
        "wealth_band": "industrial",
        "desc": "24x16m sub-glacial geothermal steam-turbine powerhouse w/ twin insulated copper condenser drums, sawtooth vents & armored blast portal",
    },
    {
        "id": "vf_frost_shanty_crag_hab",
        "category": "frost_shanty",
        "is_building": True,
        "tier": "tier2_3_flagship_nanite",
        "bounds_min": [-5.0, -4.0, 0.0],
        "bounds_max": [5.0, 4.0, 7.6],
        "wealth_band": "poor",
        "desc": "10x8m gritty outer frost-crag salvager shanty w/ 55-deg weathered corrugated snow-shedding roof, tapped heat-pipes & cold-lock door",
    },
    # --- 6 City-Unique Glacial Infrastructure Modules (tier1_micro_kit) ---
    {
        "id": "vf_icebreaker_prow_wall",
        "category": "windbreak_wall",
        "is_building": False,
        "tier": "tier1_micro_kit",
        "bounds_min": [-12.0, -4.0, -3.0],
        "bounds_max": [12.0, 4.0, 14.0],
        "wealth_band": "civic_infra",
        "desc": "24m wedge-prow katabatic windbreak & glacial ice-breaker bastion wall w/ 58-deg steel splitting prows, basalt anchor & storm beacons",
    },
    {
        "id": "vf_thermal_canopy_arch",
        "category": "thermal_canopy",
        "is_building": False,
        "tier": "tier1_micro_kit",
        "bounds_min": [-7.0, -5.0, 0.0],
        "bounds_max": [7.0, 5.0, 11.0],
        "wealth_band": "civic_infra",
        "desc": "14m wide vaulted titanium & low-E glazed thermal market street canopy w/ overhead warm amber radiant snow-melt heater bars",
    },
    {
        "id": "vf_geothermal_conduit",
        "category": "geothermal_infra",
        "is_building": False,
        "tier": "tier1_micro_kit",
        "bounds_min": [-6.0, -1.6, -0.4],
        "bounds_max": [6.0, 1.6, 2.6],
        "wealth_band": "civic_infra",
        "desc": "12m raised twin-bore insulated copper geothermal steam pipeway + glowing amber snow-melt sidewalk grate module",
    },
    {
        "id": "vf_geothermal_vent_stack",
        "category": "geothermal_infra",
        "is_building": False,
        "tier": "tier1_micro_kit",
        "bounds_min": [-3.0, -3.0, -1.0],
        "bounds_max": [3.0, 3.0, 15.0],
        "wealth_band": "industrial",
        "desc": "15m fluted geothermal pressure-relief steam vent stack w/ glowing amber heat-exchanger louvers, baffle rings & telemetry beacon",
    },
    {
        "id": "vf_funicular_lift_tower",
        "category": "terrace_funicular",
        "is_building": False,
        "tier": "tier1_micro_kit",
        "bounds_min": [-5.0, -5.0, -2.0],
        "bounds_max": [5.0, 5.0, 24.0],
        "wealth_band": "civic_infra",
        "desc": "24m armored cliffside cable-funicular & vertical lift pylon tower w/ twin guide rails, panoramic cab bay & bullwheel headframe",
    },
    {
        "id": "vf_icebreaker_dock_quay",
        "category": "fjord_dock",
        "is_building": False,
        "tier": "tier1_micro_kit",
        "bounds_min": [-12.0, -6.0, -3.0],
        "bounds_max": [12.0, 6.0, 1.8],
        "wealth_band": "industrial",
        "desc": "24m frozen-fjord ice-breaker dock bulkhead & snow-melt apron deck w/ angled ice-deflector spurs, heavy bollards & amber edge markers",
    },
]

VF_PART_SPECS_BY_ID: dict[str, dict[str, Any]] = {s["id"]: s for s in VF_PART_SPECS}

# Lazy Blender imports so pure-Python scripts/tests can import VF_PART_SPECS without bpy!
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
VF_OUT_DIR = os.path.join(
    _PROJECT_ROOT, "SourceAssets", "generated", "loc_kit", "vesper_glacier_city_kit"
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
# 1. Grounded Sci-Fi Arctic-Industrial Material System (18 Slots, Coat = 0.0!)
#    100% Opaque Nanite-Safe — ZERO translucent glass emitted on Tier-3 meshes!
# ===========================================================================
VF_SLOTS: list[str] = [
    "vf_glacial_basalt",       # Dark weathered glacial basalt concrete plinths & retaining walls
    "vf_slate_titanium",       # Frosted blue-slate anodized titanium snow-shedding panels & spires
    "vf_icebreaker_armor",     # Brushed cold steel ice-breaker armor plates & prows
    "vf_frost_cladding",       # Pale frost-white insulated alpine composite wall panels
    "vf_dark_frame",           # Charcoal structural steel trusses, mullions, ribs & cables
    "vf_shanty_corrugated",    # Weathered frost-oxidized corrugated metal (poor outer crags ONLY)
    "vf_geothermal_copper",    # Brushed copper/bronze insulated geothermal pipework & exchangers
    "vf_snow_cap",             # Matte compacted alpine snow caps & drifted roof shoulders
    "vf_grate_deck",           # Heated perforated steel snow-melt sidewalk grates & catwalks
    "vf_frosted_glass",        # Legacy index slot (NEVER emitted on Tier-3 Nanite; kept opaque!)
    "vf_glow_amber",           # Warm amber geothermal steam grate & radiant heater glow
    "vf_glow_warm_win",        # Warm 2900 K habitable interior window glow
    "vf_glow_cyan_tel",        # Crisp cryo/thermal telemetry stencil & observatory beacon cyan
    "vf_window_recess",        # Deep shadowed recessed mechanical backing
    "vf_shutter_window_dark",  # Opaque low-E glacier-resistant armored viewport panel (MI_PBR_DarkRecess)
    "vf_hazard_yellow",        # Arctic industrial storm/dock safety hazard striping (MI_PBR_HazardYellow)
    "vf_ui_screen",            # 2K diegetic thermal/cryo MFD screen atlas (MI_UIScreen_AtlasDirect)
    "vf_signage_plate",        # 2K arctic transit/sector signage plate atlas (MI_PBR_SignagePlate)
]
VF_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(VF_SLOTS)}

# Canonical Wave 6E Opaque Nanite-Safe Tier-3 Material Palettes (ZERO translucent glass!)
VF_T3_PALETTE: dict[str, str] = {
    "hull": "vf_slate_titanium",
    "gunmetal": "vf_icebreaker_armor",
    "frame": "vf_dark_frame",
    "dark": "vf_window_recess",
    "chrome": "vf_frost_cladding",
    "brass": "vf_geothermal_copper",
    "copper": "vf_geothermal_copper",
    "rubber": "vf_window_recess",
    "fabric": "vf_frost_cladding",
    "wood": "vf_glacial_basalt",
    "concrete": "vf_glacial_basalt",
    "grate": "vf_grate_deck",
    "ceramic": "vf_frost_cladding",
    "accent": "vf_geothermal_copper",
    "accent_red": "vf_geothermal_copper",
    "accent_blue": "vf_slate_titanium",
    "hazard": "vf_hazard_yellow",
    "emi_cyan": "vf_glow_cyan_tel",
    "emi_amber": "vf_glow_amber",
    "emi_warm": "vf_glow_warm_win",
    "emi_red": "vf_glow_amber",
    "emi_green": "vf_glow_cyan_tel",
    "ui_screen": "vf_ui_screen",
    "signage": "vf_signage_plate",
}

VF_T3_SHANTY_PALETTE: dict[str, str] = {
    **VF_T3_PALETTE,
    "hull": "vf_shanty_corrugated",
    "gunmetal": "vf_shanty_corrugated",
    "chrome": "vf_icebreaker_armor",
    "ceramic": "vf_shanty_corrugated",
}

VF_T3_INDUSTRIAL_PALETTE: dict[str, str] = {
    **VF_T3_PALETTE,
    "hull": "vf_icebreaker_armor",
    "chrome": "vf_slate_titanium",
    "ceramic": "vf_glacial_basalt",
}

# Bevel buckets: (bevel_width_m, segments, sharp_angle_deg)
VF_BUCKETS: dict[str, tuple[float, int, float]] = {
    "masonry": (0.045, 2, 28.0),  # Heavy basalt plinths, cliff anchors, quay bulkheads
    "heavy":   (0.042, 2, 28.0),  # Heavy Tier-3 structural footings & pylon baseplates
    "armor":   (0.024, 2, 26.0),  # Ice-breaker prows, snow-shedding titanium shells, towers
    "plate":   (0.014, 2, 25.0),  # Architectural cladding panels, airlocks, bays
    "mech":    (0.010, 1, 28.0),  # Tier-3 valves, manifolds, louvers, gussets, housings
    "frame":   (0.008, 1, 28.0),  # Structural ribs, canopy arches, mullions, trusses
    "fine":    (0.003, 1, 32.0),  # Telemetry masts, bolts, ladder rungs, brackets
    "smooth":  (0.0,   0, 56.0),  # Pipes, copper drums, snow caps, domes, parabolic dishes
    "raw":     (0.0,   0, 34.0),  # Opaque dark shutters & emissive amber/cyan glow panes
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


def _make_opaque_glacier_shutter(name: str) -> Any:
    """Opaque glacier-resistant armored low-E viewport shutter (`Transmission=0.0`, `Coat=0.0`)."""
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
    bsdf.inputs["Base Color"].default_value = (0.10, 0.16, 0.23, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.42
    bsdf.inputs["Roughness"].default_value = 0.22
    pbr._set_input_if_exists(bsdf, "IOR", 1.48)
    pbr._set_input_if_exists(bsdf, "Transmission Weight", 0.0)
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.50)
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.0)
    pbr._set_input_if_exists(bsdf, "Emission Color", (0.28, 0.56, 0.72, 1.0))
    pbr._set_input_if_exists(bsdf, "Emission Strength", 0.14)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_frosted_arctic_glass(name: str) -> Any:
    """Legacy slot kept 100% opaque Nanite-safe (ZERO transmission, ZERO Coat Weight)."""
    return _make_opaque_glacier_shutter(name)


def _make_arctic_snow_mat(name: str) -> Any:
    """Matte wind-compacted Vesper alpine snow shader with subtle micro-crystalline roughness."""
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
    bsdf.inputs["Roughness"].default_value = 0.84
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.36)
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.0)
    pbr._set_input_if_exists(bsdf, "Subsurface Weight", 0.18)
    pbr._set_input_if_exists(bsdf, "Subsurface Scale", 0.04)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-520, 80)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-280, 160)
    noise.inputs["Scale"].default_value = 1.6
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

    col_mix = pbr._mix_rgba(
        nt, "MIX", noise.outputs["Fac"], (0.82, 0.88, 0.95), (0.94, 0.96, 0.99), loc=(60, 180)
    )
    nt.links.new(col_mix, bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (160, -140)
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.03
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_vf_materials(*, dusk: bool = False) -> dict[str, Any]:
    """Builds all 14 grounded sci-fi Vesper Glacier PBR materials (ALL `Coat Weight = 0.0`)."""
    if not _HAS_BPY:
        raise RuntimeError("build_vf_materials requires Blender (bpy)")
    pfx = f"VF_{'dusk' if dusk else 'day'}"
    em_mult = 2.1 if dusk else 1.0

    recess = bpy.data.materials.get(f"{pfx}_window_recess")
    if recess is None:
        recess = bpy.data.materials.new(f"{pfx}_window_recess")
        recess.use_nodes = True
        bsdf = recess.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (0.06, 0.08, 0.11, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.92
            bsdf.inputs["Metallic"].default_value = 0.05
            pbr._set_input_if_exists(bsdf, "Coat Weight", 0.0)

    mats = {
        "vf_glacial_basalt": pbr.get_layered_material(
            f"{pfx}_glacial_basalt", "concrete_brutalist",
            tint=(0.30, 0.34, 0.40), climate="arctic", climate_amount=0.38,
            wealth=0.48, wear=0.58, uv_scale=0.32, triplanar=True,
            rough_bias=0.06, metallic_override=0.04, bump_strength=1.15,
        ),
        "vf_slate_titanium": pbr.get_layered_material(
            f"{pfx}_slate_titanium", "brushed_titanium",
            tint=(0.46, 0.58, 0.72), climate="arctic", climate_amount=0.32,
            wealth=0.78, wear=0.30, uv_scale=0.45, triplanar=True,
            rough_bias=0.06, metallic_override=0.68, bump_strength=0.85,
        ),
        "vf_icebreaker_armor": pbr.get_layered_material(
            f"{pfx}_icebreaker_armor", "painted_steel",
            tint=(0.34, 0.40, 0.48), climate="arctic", climate_amount=0.36,
            wealth=0.42, wear=0.64, uv_scale=0.42, triplanar=True,
            rough_bias=0.08, metallic_override=0.58, bump_strength=1.05,
        ),
        "vf_frost_cladding": pbr.get_layered_material(
            f"{pfx}_frost_cladding", "concrete_brutalist",
            tint=(0.82, 0.87, 0.92), climate="arctic", climate_amount=0.28,
            wealth=0.76, wear=0.28, uv_scale=0.38, triplanar=True,
            rough_bias=0.02, metallic_override=0.06, bump_strength=0.82,
        ),
        "vf_dark_frame": pbr.get_layered_material(
            f"{pfx}_dark_frame", "dark_metal",
            tint=(0.20, 0.24, 0.30), climate="arctic", climate_amount=0.20,
            wealth=0.60, wear=0.42, uv_scale=0.62, triplanar=True,
            rough_bias=0.04, metallic_override=0.78, bump_strength=0.92,
        ),
        "vf_shanty_corrugated": pbr.get_layered_material(
            f"{pfx}_shanty_corrugated", "corrugated_rust",
            tint=(0.48, 0.38, 0.34), climate="arctic", climate_amount=0.44,
            wealth=0.14, wear=0.86, uv_scale=0.68, triplanar=True,
            rough_bias=0.12, metallic_override=0.34, bump_strength=1.18,
        ),
        "vf_geothermal_copper": pbr.get_layered_material(
            f"{pfx}_geothermal_copper", "brushed_titanium",
            tint=(0.78, 0.46, 0.24), climate="arctic", climate_amount=0.14,
            wealth=0.64, wear=0.42, uv_scale=0.58, triplanar=True,
            rough_bias=0.02, metallic_override=0.78, bump_strength=0.84,
        ),
        "vf_snow_cap": _make_arctic_snow_mat(f"{pfx}_snow_cap"),
        "vf_grate_deck": pbr.get_layered_material(
            f"{pfx}_grate_deck", "rusty_grate",
            tint=(0.30, 0.34, 0.38), climate="arctic", climate_amount=0.12,
            wealth=0.48, wear=0.58, uv_scale=0.85, triplanar=True,
            rough_bias=0.06, metallic_override=0.65, bump_strength=1.10,
        ),
        "vf_frosted_glass": _make_frosted_arctic_glass(f"{pfx}_frosted_glass"),
        "vf_glow_amber": pbr.get_emissive_material(
            f"{pfx}_glow_amber", (1.00, 0.60, 0.18), strength=8.5 * em_mult
        ),
        "vf_glow_warm_win": pbr.get_emissive_material(
            f"{pfx}_glow_warm_win", (1.00, 0.78, 0.46), strength=5.4 * em_mult
        ),
        "vf_glow_cyan_tel": pbr.get_emissive_material(
            f"{pfx}_glow_cyan_tel", (0.24, 0.84, 0.96), strength=7.0 * em_mult
        ),
        "vf_window_recess": recess,
        "vf_shutter_window_dark": _make_opaque_glacier_shutter(f"{pfx}_shutter_window_dark"),
        "vf_hazard_yellow": pbr.get_layered_material(
            f"{pfx}_hazard_yellow", "painted_steel",
            tint=(0.86, 0.64, 0.12), climate="arctic", climate_amount=0.22,
            wealth=0.40, wear=0.62, uv_scale=0.65, triplanar=True,
            rough_bias=0.06, metallic_override=0.25, bump_strength=0.95,
        ),
        "vf_ui_screen": mk._make_atlas_material(
            f"{pfx}_ui_screen", mk.UI_ATLAS_PATH, emission_strength=3.2 * em_mult,
            roughness=0.18, base_mult=0.20,
        ),
        "vf_signage_plate": mk._make_atlas_material(
            f"{pfx}_signage_plate", mk.SIGNAGE_ATLAS_PATH, emission_strength=1.8 * em_mult,
            roughness=0.28, base_mult=0.52,
        ),
    }
    for m in mats.values():
        _force_zero_coat(m)
    return mats


# ===========================================================================
# 2. VesperGlacierBuilder — Hard-Surface Arctic-Industrial CAD Builder
# ===========================================================================
def _vf_adapter(b: Any, wealth_band: str = "mid_tier") -> t3.Tier3Adapter:
    """Returns a 100% opaque Vesper Glacier Tier3Adapter stratified by wealth/wear."""
    if wealth_band == "poor":
        pal = VF_T3_SHANTY_PALETTE
    elif wealth_band == "industrial":
        pal = VF_T3_INDUSTRIAL_PALETTE
    else:
        pal = VF_T3_PALETTE
    return t3.Tier3Adapter(b, palette=pal)


def _vf_flush_airlock_portal(
    b: Any,
    y_face: float,
    *,
    x_center: float = 0.0,
    width: float = 3.8,
    height: float = 3.2,
    frame_mat: str = "vf_dark_frame",
    glow_mat: str = "vf_glow_amber",
    telemetry_mat: str = "vf_glow_cyan_tel",
    is_shanty: bool = False,
) -> None:
    """Builds a Tier-3 recessed cold-lock street doorway FLUSH with `local_y == y_face` (-Y).

    Strict doorway/bounds guarantees:
      - ALL geometry sits strictly at `y >= y_face` (0.000 m flush front alignment).
      - Clear portal opening `[x_center - width*0.5 + jamb_w, x_center + width*0.5 - jamb_w] x [0.10, height]`
        is NEVER blocked by any Tier-3 sub-assembly.
    """
    a = _vf_adapter(b, "poor" if is_shanty else "mid_tier")
    y_in = y_face + 0.36
    # Recessed dark backing inside portal (flush frame sits at y_face)
    b.box((x_center, y_in + 0.22, height * 0.5), (width - 0.5, 0.16, height - 0.3), "vf_window_recess", bucket="raw")
    # Warm welcoming interior glow pane behind insulated door slit
    b.box((x_center, y_in + 0.12, height * 0.52), (width - 1.1, 0.08, height - 0.9), "vf_glow_warm_win", bucket="raw")
    # Heavy thermal door jambs & lintel flush with y_face
    jamb_w = 0.34 if not is_shanty else 0.24
    for sx in (-1.0, +1.0):
        b.box((x_center + sx * (width * 0.5 - jamb_w * 0.5), y_face + 0.28, height * 0.5), (jamb_w, 0.56, height), frame_mat, bucket="frame")
    b.box((x_center, y_face + 0.30, height + 0.18), (width + 0.5, 0.60, 0.38), frame_mat, bucket="armor")
    # Overhead radiant snow-melt heater strip & cryo telemetry plate
    b.box((x_center, y_face + 0.06, height - 0.04), (width - 0.6, 0.12, 0.10), glow_mat, bucket="raw")
    # Heated threshold snow-melt grated trench frame flush at Z = 0.05 (strictly y >= y_face)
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
    # Tier-3 overhead sliding airlock door track tucked cleanly behind y_face on lintel underside
    t3.add_sliding_door_track_and_seal(
        a,
        center=(x_center, y_face + 0.18, height + 0.02),
        length=width - 0.18,
        track_w=0.14,
        track_h=0.14,
        is_overhead=True,
    )
    # Tier-3 weather-hooded keypad access terminal flanking +X jamb (strictly outside doorway & y >= y_face!)
    kp_x = x_center + width * 0.5 + 0.28
    t3.add_keypad_access_terminal(
        a,
        center=(kp_x, y_face + 0.08, 1.38),
        width=0.24,
        height=0.38,
        depth=0.08,
        status_mat="emi_cyan" if telemetry_mat == "vf_glow_cyan_tel" else "emi_amber",
    )
    # Flanking jamb hardware: rugged salvage hinges/latch on shanty vs bolted anchor plates + shelter beacon on civic
    if is_shanty:
        for hz in (0.65, height - 0.65):
            t3.add_hinge_knuckle_pin(
                a,
                center=(x_center - width * 0.5 + 0.10, y_face + 0.08, hz),
                length=0.28,
                leaf_w=0.10,
                leaf_t=0.022,
                knuckle_r=0.026,
            )
        t3.add_compression_latch_handle(
            a,
            center=(x_center + width * 0.5 - 0.14, y_face + 0.06, 1.15),
            width=0.16,
            height=0.22,
            depth=0.05,
        )
    else:
        for sx in (-1.0, +1.0):
            t3.add_recessed_hex_bolt_plate(
                a,
                center=(x_center + sx * (width * 0.5 + 0.22), y_face + 0.06, height - 0.35),
                width=0.32,
                height=0.36,
                thick=0.04,
                cols=2,
                rows=2,
                bolt_r=0.014,
                rot=(math.pi * 0.5, 0.0, 0.0),
            )
            # Warm amber alpine shelter Fresnel beacon mounted atop lintel corners
            t3.add_fresnel_strobe_beacon(
                a,
                center=(x_center + sx * (width * 0.5 - 0.18), y_face + 0.24, height + 0.37),
                radius=0.11,
                height=0.22,
                emitter_mat="emi_amber",
            )


def _vf_snow_shedding_gable_roof(
    b: Any,
    width: float,
    depth: float,
    z_eave: float,
    z_ridge: float,
    *,
    mat: str = "vf_slate_titanium",
    rib_mat: str = "vf_dark_frame",
    snow_cap: bool = True,
    n_ribs: int = 5,
    wealth_band: str = "mid_tier",
) -> None:
    """Steep 55-65 deg snow-shedding faceted titanium gable roof with bolted Tier-3 ice-breaks & drip coping."""
    a = _vf_adapter(b, wealth_band)
    hy = depth * 0.5
    pts_yz = [
        (-hy, z_eave),
        (+hy, z_eave),
        (+hy * 0.14, z_ridge),
        (-hy * 0.14, z_ridge),
    ]
    b.extrude_poly(pts_yz, width, axis="X", center=(0.0, 0.0, 0.0), mat=mat, bucket="armor")
    # Structural snow-breaker standing-seam ribs
    for i in range(n_ribs):
        rx = -width * 0.46 + (width * 0.92) * (i / max(1, n_ribs - 1))
        b.extrude_poly(
            [(-hy - 0.06, z_eave - 0.05), (+hy + 0.06, z_eave - 0.05), (+hy * 0.16, z_ridge + 0.14), (-hy * 0.16, z_ridge + 0.14)],
            0.28, axis="X", center=(rx, 0.0, 0.0), mat=rib_mat, bucket="frame",
        )
    # Ridge snow-melt vent spine + snow-dusted upper shoulders
    b.box((0.0, 0.0, z_ridge + 0.18), (width * 0.88, max(0.6, depth * 0.16), 0.32), "vf_dark_frame", bucket="frame")
    b.box((0.0, 0.0, z_ridge + 0.14), (width * 0.82, max(0.35, depth * 0.10), 0.12), "vf_glow_amber", bucket="raw")
    # Tier-3 bolted snow-shedding eave drip-coping trim + roof ice-break brackets (strictly inside roof footprint)
    for sy in (-1.0, +1.0):
        t3.add_architectural_coping_drip_trim(
            a,
            center=(0.0, sy * (hy - 0.18), z_eave + 0.08),
            length=width * 0.90,
            width=0.28,
            height=0.16,
            joints=max(2, int(width / 4.5)),
            rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi),
        )
        # Bolted alpine snow-guard ice-break ribs along lower roof slope
        z_guard = z_eave + (z_ridge - z_eave) * 0.28
        y_guard = sy * (hy * 0.74)
        for gx in (-width * 0.30, 0.0, +width * 0.30):
            t3.add_gusset_bracket_rib(
                a,
                center=(gx, y_guard, z_guard),
                length=0.45,
                height=0.38,
                thick=0.07,
                flange_w=0.16,
                rot=(0.0, 0.0, -math.pi * 0.5 if sy < 0 else math.pi * 0.5),
            )
    if snow_cap:
        for sy in (-1.0, +1.0):
            mid_y = sy * (hy * 0.56)
            mid_z = 0.5 * (z_eave + z_ridge) + 0.12
            slope_ang = math.atan2(z_ridge - z_eave, hy * 0.86)
            b.box(
                (0.0, mid_y, mid_z),
                (width * 0.90, math.hypot(hy * 0.70, (z_ridge - z_eave) * 0.70), 0.20),
                "vf_snow_cap", bucket="smooth", rot=(-sy * slope_ang, 0.0, 0.0),
            )


def _vf_geothermal_riser_bundle(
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
    """Twin insulated copper geothermal riser pipes + steel clamp collars + Tier-3 flanged elbow & handwheel valve."""
    a = _vf_adapter(b, wealth_band)
    dx = radius * 2.4 if offset_axis == "X" else 0.0
    dy = radius * 2.4 if offset_axis == "Y" else 0.0
    for sgn in (-0.5, +0.5):
        b.tube((x + sgn * dx, y + sgn * dy, z0), (x + sgn * dx, y + sgn * dy, z1), radius, "vf_geothermal_copper", segs=12, bucket="smooth")
    n_clamps = max(2, int((z1 - z0) / 3.8))
    for ci in range(n_clamps):
        cz = z0 + 1.2 + (z1 - z0 - 2.2) * (ci / max(1, n_clamps - 1))
        b.box((x, y, cz), (dx + radius * 3.0 if dx else radius * 2.8, dy + radius * 3.0 if dy else radius * 2.8, 0.24), "vf_dark_frame", bucket="frame")
    # Tier-3 machined deck anchor flange at base + industrial shutoff handwheel valve at human eye-level (Z=1.5m)
    t3.add_machined_anchor_flange(
        a,
        center=(x, y, max(0.02, z0)),
        outer_r=max(0.32, radius * 1.9),
        inner_r=max(0.14, radius * 0.75),
        height=0.14,
        bolt_count=8,
        gusset_count=4,
    )
    valve_z = min(z1 - 0.6, max(z0 + 1.0, 1.55))
    rot_v = (0.0, math.pi * 0.5, 0.0) if x >= 0 else (0.0, -math.pi * 0.5, 0.0)
    t3.add_rotary_handwheel_valve(
        a,
        center=(x, y, valve_z),
        radius=max(0.18, radius * 0.95),
        spokes=5,
        stem_h=0.16,
        rot=rot_v,
        wheel_mat="copper",
        body_mat="gunmetal",
    )
    # Tier-3 flanged pipe elbow manifold near top return header
    if z1 - z0 >= 3.2:
        t3.add_flanged_pipe_elbow_manifold(
            a,
            center=(x, y, z1 - 0.55),
            pipe_r=max(0.14, radius * 0.72),
            bend_r=max(0.24, radius * 1.15),
            angle_deg=90.0,
            bolt_count=6,
            rot=(0.0, 0.0, math.pi if x > 0 else 0.0),
            pipe_mat="copper",
        )


def _vf_window_band(
    b: Any,
    center: tuple[float, float, float],
    length: float,
    height: float,
    *,
    axis: str = "X",
    n_panes: int = 4,
    warm_ratio: float = 0.65,
    seed: int = 1,
) -> None:
    """Recessed glacier-resistant armored viewport strip (100% opaque — ZERO translucent glass!)."""
    cx, cy, cz = center
    pane_l = length / max(1, n_panes)
    # Deep storm-baffle brow hood & frost-drip sill along entire viewport ribbon
    if axis == "X":
        b.box((cx, cy, cz + height * 0.5 + 0.12), (length + 0.16, 0.34, 0.14), "vf_dark_frame", bucket="frame")
        b.box((cx, cy, cz - height * 0.5 - 0.10), (length + 0.12, 0.30, 0.12), "vf_slate_titanium", bucket="frame")
    else:
        b.box((cx, cy, cz + height * 0.5 + 0.12), (0.34, length + 0.16, 0.14), "vf_dark_frame", bucket="frame")
        b.box((cx, cy, cz - height * 0.5 - 0.10), (0.30, length + 0.12, 0.12), "vf_slate_titanium", bucket="frame")
    for i in range(n_panes):
        off = -length * 0.5 + (i + 0.5) * pane_l
        lit = ((i * 7 + seed * 13) % 10) < int(warm_ratio * 10)
        mat = "vf_glow_warm_win" if lit else "vf_shutter_window_dark"
        if axis == "X":
            b.box((cx + off, cy, cz), (pane_l - 0.24, 0.14, height), mat, bucket="raw")
            b.box((cx + off - pane_l * 0.5, cy, cz), (0.18, 0.28, height + 0.18), "vf_dark_frame", bucket="frame")
        else:
            b.box((cx, cy + off, cz), (0.14, pane_l - 0.24, height), mat, bucket="raw")
            b.box((cx, cy + off - pane_l * 0.5, cz), (0.28, 0.18, height + 0.18), "vf_dark_frame", bucket="frame")


def _vf_dress_arctic_shell_tier3(
    b: Any,
    *,
    hx: float,
    hy: float,
    z_plinth: float,
    z_roof: float,
    wealth_band: str = "mid_tier",
    door_x: float = 0.0,
    door_w: float = 4.0,
    include_mfd: bool = True,
    include_corrugated: bool = False,
) -> None:
    """Biome-authentic Vesper Glacier Tier-3 street-level & thermal bulkhead dressing.

    Strictly stays INSIDE `[-hx, +hx] x [-hy, +hy] x [0, z_roof]` and NEVER enters the front
    `-Y` doorway clear zone `[door_x - door_w*0.5 - 0.35, door_x + door_w*0.5 + 0.35]`.
    """
    a = _vf_adapter(b, wealth_band)
    y_front = -hy + 0.14
    y_back = +hy - 0.14

    # 1. Flanking heated vent louver grilles & insulated storm bulkheads on -Y front plinth (clear of doorway!)
    flank_off = min(hx - 1.35, max(door_w * 0.5 + 1.55, hx * 0.56))
    for sx in (-1.0, +1.0):
        fx = sx * flank_off
        if abs(fx - door_x) > door_w * 0.5 + 0.95 and abs(fx) + 0.85 <= hx:
            t3.add_angled_louver_vent_grille(
                a,
                center=(fx, y_front, min(z_plinth - 0.75, 2.25)),
                width=1.45,
                height=0.92,
                depth=0.14,
                blade_count=6,
                angle_deg=32.0,
                plenum_mat="emi_amber" if wealth_band in ("industrial", "mid_tier") else "dark",
            )
            # Bolted structural frost-sheathing gusset ribs anchoring lower plinth corners
            t3.add_gusset_bracket_rib(
                a,
                center=(sx * (hx - 0.36), y_front + 0.14, 0.12),
                length=0.55,
                height=0.95,
                thick=0.09,
                flange_w=0.20,
                rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
            )
            # Riveted storm-bulkhead seam strip along plinth shoulder
            if z_plinth >= 2.6:
                t3.add_rivet_seam_strip(
                    a,
                    p0=(fx - 0.70, y_front - 0.02, z_plinth - 0.18),
                    p1=(fx + 0.70, y_front - 0.02, z_plinth - 0.18),
                    width=0.14,
                    thick=0.028,
                    pitch=0.22,
                    up=(0.0, -1.0, 0.0),
                )

    # 2. Rear (+Y) utility service wall: thermal conduit hose loom, breaker cabinet, junction box & exhaust louver
    t3.add_angled_louver_vent_grille(
        a,
        center=(-min(hx * 0.36, 3.2), y_back, min(z_plinth - 0.7, 2.3)),
        width=1.65,
        height=1.05,
        depth=0.16,
        blade_count=6,
        rot=(0.0, 0.0, math.pi),
        plenum_mat="emi_amber",
    )
    t3.add_industrial_toggle_breaker_panel(
        a,
        center=(min(hx * 0.32, 2.8), y_back, 1.55),
        width=0.58,
        height=0.72,
        depth=0.10,
        cols=4,
        rows=2,
        rot=(0.0, 0.0, math.pi),
    )
    t3.add_cable_gland_junction_box(
        a,
        center=(min(hx * 0.32, 2.8) - 0.88, y_back, 1.48),
        width=0.44,
        height=0.52,
        depth=0.11,
        rot=(0.0, 0.0, math.pi),
    )
    # Heavy braided thermal trace-heating conduit loom along rear (+Y) wall
    lx0 = -min(hx * 0.30, 2.6)
    lx1 = +min(hx * 0.28, 2.4)
    t3.add_braided_hose_loom(
        a,
        p0=(lx0, y_back - 0.04, 0.55),
        p1=(lx0 + 0.8, y_back - 0.12, 1.15),
        p2=(lx1 - 0.8, y_back - 0.12, 1.15),
        p3=(lx1, y_back - 0.04, 0.55),
        radius=0.048,
        strands=3,
        n_clamps=4,
        hose_mat="copper",
        braid_mat="frame",
    )

    # 3. East/West flank thermal heat-exchanger blocks, cooling fins & bolted splice plates
    for sx in (-1.0, +1.0):
        ex = sx * (hx - 0.16)
        rot_s = (0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5)
        t3.add_cooling_fin_heatsink_block(
            a,
            center=(ex - sx * 0.18, -min(hy * 0.30, 2.4), min(z_plinth - 0.8, 2.0)),
            width=1.35,
            depth=0.34,
            height=0.88,
            fin_count=8,
            rot=rot_s,
            pipe_mat="copper",
        )
        t3.add_recessed_hex_bolt_plate(
            a,
            center=(ex, +min(hy * 0.28, 2.2), min(z_plinth * 0.6, 1.8)),
            width=0.68,
            height=0.52,
            thick=0.05,
            cols=3,
            rows=2,
            bolt_r=0.018,
            rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0),
        )

    # 4. Wealth-stratified signature hardware:
    #    - Poor/industrial: corrugated storm patch sheets + tie-down storm anchors + flanged heat manifold
    #    - Mid-tier/upscale/luxury: recessed thermal/cryo MFD telemetry screen + alpine coping & beacon
    if include_corrugated or wealth_band in ("poor", "industrial"):
        t3.add_corrugated_ribbed_sheet_panel(
            a,
            center=(0.0, y_back, min(z_plinth + 1.2, z_roof - 1.5)),
            width=min(hx * 0.72, 3.6),
            height=min(1.65, max(0.95, z_plinth * 0.55)),
            depth=0.08,
            ribs=8,
            rot=(0.0, 0.0, math.pi),
            sheet_mat="hull",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a,
            center=(-hx + 0.52, y_front + 0.35, 0.75),
            pipe_r=0.14,
            bend_r=0.26,
            angle_deg=90.0,
            pipe_mat="copper",
        )
    if include_mfd and wealth_band in ("mid_tier", "upscale", "luxury"):
        mfd_x = door_x - door_w * 0.5 - 0.85
        if abs(mfd_x) + 0.55 <= hx:
            t3.add_recessed_mfd_bezel_screen(
                a,
                center=(mfd_x, y_front, 1.58),
                width=0.72,
                height=0.52,
                depth=0.09,
                tile="nav_starchart" if wealth_band == "luxury" else "hull_diag",
                hood_depth=0.08,
                led_mat="emi_cyan",
            )


if _HAS_BPY:

    class VesperGlacierBuilder(mk.MicroBuilder):
        """High-craft glacial alpine sci-fi architectural CAD builder with exact bounds."""

        def _tag(self, faces, mat: str) -> None:
            idx = VF_SLOT_IDX[mat]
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
                mat = "vf_ui_screen"
                uv_rect = mk.get_ui_tile_uv(region)
            else:
                mat = "vf_signage_plate"
                uv_rect = mk.get_signage_uv(region)
            self.atlas_quads.append((pts, mat, uv_rect))

        def sanitize_opaque_nanite_slots(self) -> int:
            """Remaps any residual glass slot onto 100% opaque `vf_shutter_window_dark`."""
            bad_i = VF_SLOT_IDX["vf_frosted_glass"]
            good_i = VF_SLOT_IDX["vf_shutter_window_dark"]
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
                    f.material_index = VF_SLOT_IDX[mat]
                    for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                        lp[uv_layer].uv = uv
                except ValueError:
                    pass
            mesh = bpy.data.meshes.new(f"{self.name}_atlasquads")
            bm.to_mesh(mesh)
            bm.free()
            for slot_name in VF_SLOTS:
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

            for slot_name in VF_SLOTS:
                mesh.materials.append(theme_mats[slot_name])

            obj = bpy.data.objects.new(mesh.name, mesh)
            bpy.context.scene.collection.objects.link(obj)

            b_width, b_segs, angle_deg = VF_BUCKETS.get(bucket, VF_BUCKETS["plate"])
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
                raise RuntimeError(f"VesperGlacierBuilder '{self.name}' produced zero geometry")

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
            slot_keys = [VF_SLOTS[i] for i in used_indices]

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
        # Bespoke Glacial Alpine Sci-Fi Architectural Sub-Primitives
        # -------------------------------------------------------------------
        def flush_airlock_portal(self, y_face: float, **kw: Any) -> None:
            _vf_flush_airlock_portal(self, y_face, **kw)

        def snow_shedding_gable_roof(self, width: float, depth: float, z_eave: float, z_ridge: float, **kw: Any) -> None:
            _vf_snow_shedding_gable_roof(self, width, depth, z_eave, z_ridge, **kw)

        def geothermal_riser_bundle(self, x: float, y: float, z0: float, z1: float, **kw: Any) -> None:
            _vf_geothermal_riser_bundle(self, x, y, z0, z1, **kw)

        def window_band(self, center: tuple[float, float, float], length: float, height: float, **kw: Any) -> None:
            _vf_window_band(self, center, length, height, **kw)

# ===========================================================================
# 3. ALL 16 BESPOKE VESPER GLACIER MODULE BUILDERS (100% AAA TIER-3 NANITE!)
#    Pure-Python builder-agnostic functions (run live in Blender & offline CI)
# ===========================================================================

# MODULE 01: `vf_aurora_observatory_spire` (24 x 24 x 54 m)
def build_vf_aurora_observatory_spire(b: Any) -> None:
    a = _vf_adapter(b, "luxury")
    # Octagonal battered glacial basalt foundation plinth (Z = 0..7 m)
    oct_bot = [(11.8 * math.cos(ag), 11.8 * math.sin(ag)) for ag in [math.pi / 8 + i * math.pi / 4 for i in range(8)]]
    oct_mid = [(9.6 * math.cos(ag), 9.6 * math.sin(ag)) for ag in [math.pi / 8 + i * math.pi / 4 for i in range(8)]]
    b.tapered_prism(oct_bot, oct_mid, 0.0, 7.0, "vf_glacial_basalt", bucket="masonry")
    # Front entrance apron box touching Y = -12.0 m cleanly for 0.000m flush doorway!
    b.box((0.0, -9.8, 3.2), (9.0, 4.4, 6.4), "vf_glacial_basalt", bucket="masonry")
    b.flush_airlock_portal(-12.0, width=4.4, height=3.8)
    # Main tapered anodized blue-titanium spire shaft (Z = 7..36 m, steep 64-deg flare!)
    oct_top = [(5.2 * math.cos(ag), 5.2 * math.sin(ag)) for ag in [math.pi / 8 + i * math.pi / 4 for i in range(8)]]
    b.tapered_prism(oct_mid, oct_top, 7.0, 36.0, "vf_slate_titanium", bucket="armor")
    # 4 Sweeping 62-degree snow-shedding ice-breaker buttress fins at 45/135/225/315 deg + bolted footing flanges!
    for ang_deg in (45.0, 135.0, 225.0, 315.0):
        rad = math.radians(ang_deg)
        c, s = math.cos(rad), math.sin(rad)
        b.beam((c * 10.6, s * 10.6, 1.0), (c * 5.2, s * 5.2, 34.0), 1.35, 2.20, "vf_icebreaker_armor", bucket="armor")
        b.beam((c * 10.9, s * 10.9, 1.4), (c * 5.6, s * 5.6, 33.4), 0.36, 0.42, "vf_snow_cap", bucket="smooth")
        t3.add_machined_anchor_flange(a, center=(c * 10.4, s * 10.4, 0.04), outer_r=1.05, inner_r=0.45, height=0.28, bolt_count=8, gusset_count=4)
    # Glowing warm observatory floor bands (Z = 11, 17, 23, 29 m)
    for zi, z_band in enumerate((11.0, 17.0, 23.0, 29.0)):
        r_b = 9.0 - zi * 0.95
        b.ring((0.0, 0.0, z_band), r_b + 0.15, r_b - 0.15, 1.85, "vf_glow_warm_win", segs=16, bucket="raw")
        b.ring((0.0, 0.0, z_band + 1.05), r_b + 0.42, r_b - 0.10, 0.32, "vf_dark_frame", segs=16, bucket="frame")
    # Cantilevered Observatory Panoramic Ring Deck (Z = 35..40 m — 100% opaque recessed armored viewports!)
    b.cylinder((0.0, 0.0, 36.2), 7.6, 1.6, "vf_icebreaker_armor", segs=24, bucket="armor", r_top=8.4)
    b.cylinder((0.0, 0.0, 38.4), 8.2, 2.8, "vf_shutter_window_dark", segs=24, bucket="raw", r_top=7.9)
    b.ring((0.0, 0.0, 38.4), 7.5, 6.8, 2.2, "vf_glow_warm_win", segs=20, bucket="raw")
    for mi in range(12):
        ma = 2.0 * math.pi * mi / 12.0
        b.box((math.cos(ma) * 8.15, math.sin(ma) * 8.15, 38.4), (0.34, 0.42, 2.9), "vf_dark_frame", bucket="frame", rot=(0.0, 0.0, ma))
    b.cylinder((0.0, 0.0, 40.3), 8.5, 1.1, "vf_slate_titanium", segs=24, bucket="armor", r_top=7.2)
    b.ring((0.0, 0.0, 40.9), 7.6, 6.2, 0.25, "vf_snow_cap", segs=24, bucket="smooth")
    # Rotating Aurora Optical Telescope Dome + Cryo-Telemetry Needle (Z = 41..54 m)
    prof = [(6.2 * math.cos(t), 41.0 + 5.6 * math.sin(t)) for t in [i * (math.pi * 0.5) / 8 for i in range(9)]]
    b.lathe(prof, segs=24, mat="vf_frost_cladding", bucket="smooth", closed=False)
    b.box((0.0, -3.2, 44.2), (1.8, 3.6, 4.4), "vf_dark_frame", bucket="frame", rot=(0.45, 0.0, 0.0))
    b.box((0.0, -4.6, 44.6), (1.2, 0.4, 2.8), "vf_glow_cyan_tel", bucket="raw", rot=(0.45, 0.0, 0.0))
    t3.add_holo_projector_emitter_lens(a, center=(0.0, -3.9, 46.2), radius=0.65, height=0.42, emitter_mat="emi_cyan")
    b.tube((0.0, 0.0, 46.2), (0.0, 0.0, 54.0), 0.34, "vf_dark_frame", segs=12, bucket="smooth", r1=0.08)
    b.cylinder((0.0, 0.0, 53.5), 0.30, 0.75, "vf_glow_cyan_tel", segs=12, bucket="raw")
    # Exterior geothermal copper riser pipes hugging E/W flanks + Tier-3 arctic street-level dress
    b.geothermal_riser_bundle(+9.2, 0.0, 0.4, 35.0, radius=0.28, offset_axis="Y")
    b.geothermal_riser_bundle(-9.2, 0.0, 0.4, 35.0, radius=0.28, offset_axis="Y")
    _vf_dress_arctic_shell_tier3(b, hx=10.5, hy=10.5, z_plinth=6.4, z_roof=53.0, wealth_band="luxury", door_w=4.4)
    # Recessed aurora telemetry MFD & coping drip trim on front entrance apron (strictly inside Y >= -12.0 m!)
    t3.add_recessed_mfd_bezel_screen(a, center=(-3.25, -11.90, 1.65), width=0.82, height=0.58, depth=0.09, tile="nav_starchart", led_mat="emi_cyan")
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -11.82, 6.42), length=8.8, width=0.34, height=0.18, joints=3)


# MODULE 02: `vf_heated_geodesic_dome` (20 x 20 x 14 m)
def build_vf_heated_geodesic_dome(b: Any) -> None:
    a = _vf_adapter(b, "luxury")
    # Circular basalt base collar + warm amber geothermal snow-melt trench ring
    b.cylinder((0.0, 0.0, 1.3), 9.9, 2.6, "vf_glacial_basalt", segs=24, bucket="masonry", r_top=9.5)
    b.ring((0.0, 0.0, 0.14), 10.0, 9.2, 0.24, "vf_grate_deck", segs=24, bucket="plate")
    b.ring((0.0, 0.0, 0.08), 9.8, 9.4, 0.10, "vf_glow_amber", segs=24, bucket="raw")
    # Flush front entrance vestibule aligned exactly to Y = -10.0 m
    b.box((0.0, -8.6, 2.2), (5.8, 2.8, 4.4), "vf_slate_titanium", bucket="armor")
    b.box((0.0, -8.6, 4.55), (5.6, 2.6, 0.24), "vf_snow_cap", bucket="smooth")
    b.flush_airlock_portal(-10.0, width=3.8, height=3.2)
    # Opaque armored low-E geodesic dome panels + glowing warm thermal conservatory ribs (ZERO glass!)
    dome_prof = [(9.2 * math.cos(t), 2.5 + 10.6 * math.sin(t)) for t in [i * (math.pi * 0.5) / 7 for i in range(8)]]
    b.lathe(dome_prof, segs=16, mat="vf_shutter_window_dark", bucket="raw", closed=False)
    for t_glow in (0.18, 0.44, 0.76):
        r_g = 9.26 * math.cos(t_glow)
        z_g = 2.5 + 10.65 * math.sin(t_glow)
        b.ring((0.0, 0.0, z_g), r_g + 0.08, r_g - 0.08, 0.48, "vf_glow_warm_win", segs=16, bucket="raw")
    # 16 Faceted anodized titanium geodesic structural arches + equatorial rings + bolted base anchor shoes
    for i in range(16):
        ang = 2.0 * math.pi * i / 16
        ca, sa = math.cos(ang), math.sin(ang)
        for k in range(4):
            t0 = (k / 4.0) * math.pi * 0.46
            t1 = ((k + 1) / 4.0) * math.pi * 0.46
            p0 = (ca * 9.35 * math.cos(t0), sa * 9.35 * math.cos(t0), 2.5 + 10.75 * math.sin(t0))
            p1 = (ca * 9.35 * math.cos(t1), sa * 9.35 * math.cos(t1), 2.5 + 10.75 * math.sin(t1))
            b.beam(p0, p1, 0.28, 0.34, "vf_slate_titanium", bucket="frame")
        if i % 4 == 0 and sa > -0.7:
            t3.add_gusset_bracket_rib(a, center=(ca * 9.35, sa * 9.35, 2.45), length=0.65, height=0.85, thick=0.09, flange_w=0.18, rot=(0.0, 0.0, ang + math.pi))
    for t_ring in (0.28, 0.62, 0.98):
        r_r = 9.35 * math.cos(t_ring)
        z_r = 2.5 + 10.75 * math.sin(t_ring)
        b.ring((0.0, 0.0, z_r), r_r + 0.14, r_r - 0.14, 0.26, "vf_dark_frame", segs=16, bucket="frame")
    # Heated crown steam-vent lantern cap at Z = 13.0..13.97 m + Tier-3 cryo emitter beacon
    b.cylinder((0.0, 0.0, 13.2), 2.2, 0.9, "vf_slate_titanium", segs=16, bucket="armor", r_top=1.5)
    b.ring((0.0, 0.0, 13.4), 2.0, 1.5, 0.36, "vf_glow_amber", segs=16, bucket="raw")
    b.cylinder((0.0, 0.0, 13.75), 1.5, 0.35, "vf_snow_cap", segs=16, bucket="smooth", r_top=0.4)
    # Tier-3 perimeter geothermal intake valves, exhaust louvers & conservatory MFD display
    for sx in (-1.0, +1.0):
        t3.add_angled_louver_vent_grille(a, center=(sx * 9.55, 0.0, 1.35), width=1.45, height=0.85, depth=0.14, blade_count=6, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5), plenum_mat="emi_amber")
        t3.add_flanged_pipe_elbow_manifold(a, center=(sx * 6.8, +6.6, 1.15), pipe_r=0.18, bend_r=0.32, angle_deg=90.0, pipe_mat="copper")
        t3.add_rotary_handwheel_valve(a, center=(sx * 6.8, +6.85, 1.55), radius=0.22, rot=(-math.pi * 0.5, 0.0, 0.0), wheel_mat="copper")
    t3.add_recessed_mfd_bezel_screen(a, center=(-2.35, -9.90, 1.62), width=0.68, height=0.48, depth=0.08, tile="hull_diag", led_mat="emi_cyan")
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -9.85, 4.44), length=5.6, width=0.28, height=0.16, joints=2)
    t3.add_cable_gland_junction_box(a, center=(0.0, +9.62, 1.45), width=0.52, height=0.62, depth=0.12, rot=(0.0, 0.0, math.pi))


# MODULE 03: `vf_citadel_council_hall` (28 x 20 x 22 m)
def build_vf_citadel_council_hall(b: Any) -> None:
    a = _vf_adapter(b, "luxury")
    # Stepped glacial basalt podium (Z = 0..3.6 m)
    b.box((0.0, 0.0, 1.8), (27.8, 19.8, 3.6), "vf_glacial_basalt", bucket="masonry")
    # Main recessed frost-cladding civic hall body (Z = 3.6..12.2 m)
    b.box((0.0, 0.0, 7.9), (26.0, 18.2, 8.6), "vf_frost_cladding", bucket="plate")
    # 6 Monumental angled ice-breaker shear buttresses on front & rear facades + bolted anchor plates
    for bx in (-11.6, -6.8, -2.4, +2.4, +6.8, +11.6):
        for sy in (-1.0, +1.0):
            b.beam((bx, sy * 9.35, 0.4), (bx, sy * 8.45, 12.6), 0.90, 1.10, "vf_slate_titanium", bucket="armor")
            t3.add_recessed_hex_bolt_plate(a, center=(bx, sy * 9.65, 1.85), width=0.58, height=0.72, thick=0.05, cols=2, rows=3, bolt_r=0.018, rot=(math.pi * 0.5 if sy < 0 else -math.pi * 0.5, 0.0, 0.0))
    # Grand thermal entrance portico flush at Y = -10.0 m
    b.box((0.0, -9.2, 2.6), (8.4, 1.6, 5.2), "vf_slate_titanium", bucket="armor")
    b.flush_airlock_portal(-10.0, width=4.8, height=3.8)
    # Tall warm glowing recessed civic windows between buttresses (100% opaque!)
    for bx in (-9.2, -4.6, +4.6, +9.2):
        b.window_band((bx, -9.15, 7.8), 3.4, 5.2, axis="X", n_panes=2, warm_ratio=0.9, seed=int(abs(bx)))
        b.window_band((bx, +9.15, 7.8), 3.4, 5.2, axis="X", n_panes=2, warm_ratio=0.7, seed=int(abs(bx)) + 3)
    # Steep 58-degree snow-shedding titanium roof (Z = 12.2..21.4 m)
    b.snow_shedding_gable_roof(27.6, 19.4, 12.2, 21.4, mat="vf_slate_titanium", n_ribs=7, wealth_band="luxury")
    b.box((0.0, -9.5, 12.0), (24.0, 0.24, 0.20), "vf_glow_amber", bucket="raw")
    b.geothermal_riser_bundle(+13.4, 0.0, 0.3, 12.0, radius=0.24, offset_axis="Y")
    _vf_dress_arctic_shell_tier3(b, hx=13.8, hy=9.85, z_plinth=3.6, z_roof=21.2, wealth_band="luxury", door_w=4.8)
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -9.84, 5.24), length=8.2, width=0.30, height=0.16, joints=3)


# MODULE 04: `vf_thermal_core_tower` (18 x 18 x 34 m)
def build_vf_thermal_core_tower(b: Any) -> None:
    a = _vf_adapter(b, "upscale")
    # Heavy battered basalt base (Z = 0..4.4 m)
    b.chamfer_box((0.0, 0.0, 2.2), (17.9, 17.9, 4.4), cut=1.8, mat="vf_glacial_basalt", bucket="masonry")
    b.box((0.0, -8.2, 2.2), (7.6, 1.6, 4.4), "vf_glacial_basalt", bucket="masonry")
    b.flush_airlock_portal(-9.0, width=4.0, height=3.4)
    # 6 Stacked chamfered thermal residential/office tiers (Z = 4.4..27.6 m)
    for fi in range(6):
        z0 = 4.4 + fi * 3.85
        taper = 1.0 - fi * 0.035
        w_f = 16.4 * taper
        b.chamfer_box((0.0, 0.0, z0 + 1.92), (w_f, w_f, 3.65), cut=1.5, mat="vf_frost_cladding" if fi % 2 == 0 else "vf_slate_titanium", bucket="plate")
        b.chamfer_box((0.0, 0.0, z0 + 0.14), (w_f + 0.55, w_f + 0.55, 0.28), cut=1.6, mat="vf_dark_frame", bucket="frame")
        for sy in (-1.0, +1.0):
            b.window_band((0.0, sy * (w_f * 0.5 + 0.04), z0 + 2.0), w_f * 0.66, 1.65, axis="X", n_panes=4, warm_ratio=0.72, seed=fi + int(sy + 2))
        for sx in (-1.0, +1.0):
            b.window_band((sx * (w_f * 0.5 + 0.04), 0.0, z0 + 2.0), w_f * 0.66, 1.65, axis="Y", n_panes=4, warm_ratio=0.65, seed=fi + int(sx + 5))
    # Corner angled ice-breaker ribs rising along all 4 chamfers + bolted splice collars
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            b.beam((sx * 7.8, sy * 7.8, 0.5), (sx * 6.3, sy * 6.3, 28.0), 0.72, 0.72, "vf_icebreaker_armor", bucket="armor")
            t3.add_machined_anchor_flange(a, center=(sx * 7.75, sy * 7.75, 0.04), outer_r=0.72, inner_r=0.30, height=0.22, bolt_count=6, gusset_count=3)
    # Steep 60-deg pyramidal snow-shedding crown + amber geothermal top vent (Z = 27.6..34.0 m)
    b.snow_shedding_gable_roof(13.6, 13.6, 27.6, 33.4, mat="vf_slate_titanium", n_ribs=5, wealth_band="upscale")
    b.cylinder((0.0, 0.0, 33.6), 0.22, 0.8, "vf_glow_cyan_tel", segs=10, bucket="raw")
    # Twin exterior copper geothermal spines + Tier-3 arctic street-level dress
    b.geothermal_riser_bundle(+8.4, 0.0, 0.4, 27.4, radius=0.22, offset_axis="Y")
    b.geothermal_riser_bundle(-8.4, 0.0, 0.4, 27.4, radius=0.22, offset_axis="Y")
    _vf_dress_arctic_shell_tier3(b, hx=8.85, hy=8.85, z_plinth=4.4, z_roof=33.0, wealth_band="upscale", door_w=4.0)


# MODULE 05: `vf_alpine_terrace_hab` (18 x 14 x 16 m)
def build_vf_alpine_terrace_hab(b: Any) -> None:
    a = _vf_adapter(b, "mid_tier")
    # Basalt plinth (Z = 0..3.6 m)
    b.box((0.0, 0.0, 1.8), (17.9, 13.9, 3.6), "vf_glacial_basalt", bucket="masonry")
    b.flush_airlock_portal(-7.0, width=3.6, height=3.1)
    # 3 Stepped residential stories (Z = 3.6..11.4 m) with wind-sheltered opaque storm-rail balconies (ZERO glass!)
    for fi in range(3):
        z0 = 3.6 + fi * 2.6
        d_f = 12.2 - fi * 0.9
        y_off = 0.25 + fi * 0.35
        b.box((0.0, y_off, z0 + 1.3), (17.2, d_f, 2.55), "vf_frost_cladding" if fi != 1 else "vf_slate_titanium", bucket="plate")
        y_balc = y_off - d_f * 0.5 - 0.35
        y_rail = y_off - d_f * 0.5 - 0.62
        b.box((0.0, y_balc, z0 + 0.14), (15.6, 0.70, 0.26), "vf_dark_frame", bucket="frame")
        # Opaque horizontal tension storm-rails + bolted vertical stanchions (replaces vf_frosted_glass!)
        for rz in (z0 + 0.42, z0 + 0.72, z0 + 1.02):
            b.tube((-7.6, y_rail, rz), (+7.6, y_rail, rz), 0.032, "vf_slate_titanium", segs=8, bucket="smooth")
        for px in (-7.5, -5.0, -2.5, 0.0, +2.5, +5.0, +7.5):
            b.box((px, y_rail, z0 + 0.66), (0.09, 0.10, 0.92), "vf_dark_frame", bucket="frame")
        b.window_band((0.0, y_off - d_f * 0.5 - 0.02, z0 + 1.45), 14.2, 1.35, axis="X", n_panes=5, warm_ratio=0.75, seed=fi * 3 + 1)
        b.window_band((0.0, y_off + d_f * 0.5 + 0.02, z0 + 1.45), 13.6, 1.20, axis="X", n_panes=4, warm_ratio=0.55, seed=fi * 3 + 2)
    # Steep 56-deg snow-shedding slate-titanium pitched roof (Z = 11.4..15.5 m)
    b.snow_shedding_gable_roof(17.8, 11.6, 11.4, 15.5, mat="vf_slate_titanium", n_ribs=5, wealth_band="mid_tier")
    b.geothermal_riser_bundle(+8.6, +1.5, 0.3, 11.2, radius=0.20, offset_axis="Y")
    _vf_dress_arctic_shell_tier3(b, hx=8.85, hy=6.88, z_plinth=3.6, z_roof=15.4, wealth_band="mid_tier", door_w=3.6)
    # Ground-floor resident snow-shield awning tension struts flanking the front airlock
    for sx in (-1.0, +1.0):
        t3.add_awning_tension_strut_and_grommet(a, p_wall=(sx * 2.1, -6.78, 3.72), p_edge=(sx * 2.1, -6.96, 3.22), strut_r=0.032)


# MODULE 06: `vf_arcade_market_hall` (20 x 14 x 12 m)
def build_vf_arcade_market_hall(b: Any) -> None:
    a = _vf_adapter(b, "mid_tier")
    # Solid ground deck & rear basalt spine
    b.box((0.0, 0.0, 0.35), (19.9, 13.9, 0.7), "vf_glacial_basalt", bucket="masonry")
    b.box((0.0, +0.4, 4.1), (19.4, 13.0, 7.0), "vf_frost_cladding", bucket="plate")
    # Wide glowing market storefront colonnade on -Y arcade side (flush at Y = -7.0 m!)
    for px in (-9.6, -4.8, 0.0, +4.8, +9.6):
        b.box((px, -6.55, 3.8), (0.72, 0.90, 7.4), "vf_slate_titanium", bucket="armor")
        if px != 0.0:
            t3.add_machined_anchor_flange(a, center=(px, -6.55, 0.70), outer_r=0.52, inner_r=0.22, height=0.16, bolt_count=6, gusset_count=3)
    b.flush_airlock_portal(-7.0, x_center=0.0, width=4.0, height=3.4)
    # Flanking warm illuminated shopfront bays with overhead amber heat bars & tension canopy struts
    for sx in (-7.2, +7.2):
        b.window_band((sx, -6.2, 2.2), 3.9, 2.6, axis="X", n_panes=2, warm_ratio=1.0, seed=int(abs(sx)))
        b.box((sx, -6.7, 3.95), (4.1, 0.45, 0.16), "vf_glow_amber", bucket="raw")
        t3.add_awning_tension_strut_and_grommet(a, p_wall=(sx - 1.6, -6.15, 4.75), p_edge=(sx - 1.6, -6.92, 4.02), strut_r=0.032)
        t3.add_awning_tension_strut_and_grommet(a, p_wall=(sx + 1.6, -6.15, 4.75), p_edge=(sx + 1.6, -6.92, 4.02), strut_r=0.032)
    # Upper mezzanine market gallery windows
    b.window_band((0.0, -6.2, 5.7), 17.6, 1.8, axis="X", n_panes=6, warm_ratio=0.85, seed=11)
    b.window_band((0.0, +6.92, 4.5), 16.4, 1.6, axis="X", n_panes=5, warm_ratio=0.60, seed=17)
    # Steep snow-shedding clerestory titanium roof (Z = 7.6..11.9 m)
    b.snow_shedding_gable_roof(19.8, 13.8, 7.6, 11.9, mat="vf_slate_titanium", n_ribs=6, wealth_band="mid_tier")
    b.geothermal_riser_bundle(-9.7, +2.0, 0.4, 7.4, radius=0.22, offset_axis="Y")
    _vf_dress_arctic_shell_tier3(b, hx=9.85, hy=6.88, z_plinth=3.8, z_roof=11.8, wealth_band="mid_tier", door_w=4.0)


# MODULE 07: `vf_cryo_research_lab` (22 x 16 x 18 m)
def build_vf_cryo_research_lab(b: Any) -> None:
    a = _vf_adapter(b, "upscale")
    # Anchored basalt sub-base (Z = 0..4.2 m)
    b.box((0.0, 0.0, 2.1), (21.6, 15.8, 4.2), "vf_glacial_basalt", bucket="masonry")
    b.flush_airlock_portal(-8.0, width=4.0, height=3.3, telemetry_mat="vf_glow_cyan_tel")
    # Cantilevered upper lab modules (Z = 4.2..13.2 m) with angled cryo-baffle fins
    b.chamfer_box((0.0, 0.0, 8.7), (21.2, 15.0, 9.0), cut=1.6, mat="vf_frost_cladding", bucket="plate")
    for rx in (-9.4, -4.7, 0.0, +4.7, +9.4):
        for sy in (-1.0, +1.0):
            b.beam((rx, sy * 7.50, 0.5), (rx, sy * 7.05, 13.4), 0.60, 0.80, "vf_slate_titanium", bucket="armor")
    # Crisp cyan + warm lab observation ribbons
    for z_w in (6.4, 10.6):
        b.window_band((0.0, -7.52, z_w), 17.2, 1.9, axis="X", n_panes=6, warm_ratio=0.55, seed=int(z_w))
        b.window_band((0.0, +7.52, z_w), 17.2, 1.9, axis="X", n_panes=6, warm_ratio=0.45, seed=int(z_w) + 5)
    b.box((0.0, -7.62, 12.8), (18.4, 0.16, 0.22), "vf_glow_cyan_tel", bucket="raw")
    # Sloped roof + dual cryo-telemetry atmospheric sensor domes (Z = 13.2..18.0 m) + optical emitters
    b.snow_shedding_gable_roof(21.2, 14.8, 13.2, 16.4, mat="vf_slate_titanium", n_ribs=5, wealth_band="upscale")
    for dx in (-5.2, +5.2):
        b.cylinder((dx, 0.0, 16.2), 1.6, 1.2, "vf_dark_frame", segs=16, bucket="frame")
        b.sphere((dx, 0.0, 17.0), (1.45, 1.45, 0.96), "vf_frost_cladding", u_segs=16, v_segs=10, bucket="smooth")
        t3.add_machined_anchor_flange(a, center=(dx, 0.0, 15.62), outer_r=1.78, inner_r=1.35, height=0.22, bolt_count=10, gusset_count=4)
    b.geothermal_riser_bundle(+10.55, 0.0, 0.4, 13.0, radius=0.22, offset_axis="Y")
    _vf_dress_arctic_shell_tier3(b, hx=10.65, hy=7.82, z_plinth=4.2, z_roof=17.8, wealth_band="upscale", door_w=4.0)
    # Cryo-cooling radiator heatsink + hydraulic sample-bay damper on -X flank
    t3.add_telescoping_hydraulic_piston(a, p0=(-10.55, -2.6, 0.6), p1=(-10.55, -2.6, 3.6), barrel_r=0.14)


# MODULE 08: `vf_starport_control_tower` (16 x 16 x 30 m)
def build_vf_starport_control_tower(b: Any) -> None:
    a = _vf_adapter(b, "upscale")
    # Customs & Flight Ops ground hall (Z = 0..5.2 m, flush at Y = -8.0 m!)
    b.chamfer_box((0.0, 0.0, 2.6), (15.9, 15.9, 5.2), cut=1.6, mat="vf_glacial_basalt", bucket="masonry")
    b.box((0.0, -7.2, 2.5), (6.4, 1.6, 5.0), "vf_glacial_basalt", bucket="masonry")
    b.flush_airlock_portal(-8.0, width=3.8, height=3.4, telemetry_mat="vf_glow_cyan_tel")
    # Tapered armored control shaft (Z = 5.2..19.5 m) + vertical service riser & bolted splice plates
    bot = [(-5.4, -5.4), (5.4, -5.4), (5.4, 5.4), (-5.4, 5.4)]
    top = [(-3.8, -3.8), (3.8, -3.8), (3.8, 3.8), (-3.8, 3.8)]
    b.tapered_prism(bot, top, 5.2, 19.5, "vf_icebreaker_armor", bucket="armor")
    for z_slit in (8.6, 12.6, 16.6):
        y_s = -4.6 + (z_slit - 8.6) * 0.14
        b.box((0.0, y_s, z_slit), (3.6, 0.25, 1.2), "vf_glow_warm_win", bucket="raw")
        t3.add_angled_louver_vent_grille(a, center=(0.0, -y_s, z_slit), width=2.4, height=1.1, depth=0.16, blade_count=5, rot=(0.0, 0.0, math.pi))
    # Cantilevered 360-degree opaque armored ATC bridge cab (Z = 19.5..24.8 m — ZERO glass!)
    oct_low = [(5.2 * math.cos(ag), 5.2 * math.sin(ag)) for ag in [math.pi / 8 + i * math.pi / 4 for i in range(8)]]
    oct_mid = [(7.6 * math.cos(ag), 7.6 * math.sin(ag)) for ag in [math.pi / 8 + i * math.pi / 4 for i in range(8)]]
    oct_hi = [(6.8 * math.cos(ag), 6.8 * math.sin(ag)) for ag in [math.pi / 8 + i * math.pi / 4 for i in range(8)]]
    b.tapered_prism(oct_low, oct_mid, 19.5, 21.0, "vf_slate_titanium", bucket="armor")
    b.tapered_prism(oct_mid, oct_hi, 21.0, 23.8, "vf_shutter_window_dark", bucket="raw")
    b.ring((0.0, 0.0, 22.2), 6.4, 5.8, 1.8, "vf_glow_warm_win", segs=16, bucket="raw")
    for mi in range(8):
        ma = math.pi / 8 + mi * math.pi / 4
        b.beam((math.cos(ma) * 7.55, math.sin(ma) * 7.55, 21.0), (math.cos(ma) * 6.75, math.sin(ma) * 6.75, 23.8), 0.34, 0.38, "vf_dark_frame", bucket="frame")
    b.tapered_prism(oct_hi, oct_low, 23.8, 25.4, "vf_slate_titanium", bucket="armor")
    b.cylinder((0.0, 0.0, 25.55), 5.0, 0.28, "vf_snow_cap", segs=16, bucket="smooth", r_top=3.2)
    # De-icing radar array & amber/cyan approach mast (Z = 25.4..30.0 m) + Fresnel strobes
    b.tube((0.0, 0.0, 25.4), (0.0, 0.0, 30.0), 0.30, "vf_dark_frame", segs=10, bucket="smooth", r1=0.10)
    b.box((0.0, 0.0, 27.6), (4.6, 0.35, 0.85), "vf_icebreaker_armor", bucket="frame")
    b.cylinder((0.0, 0.0, 29.6), 0.32, 0.65, "vf_glow_amber", segs=12, bucket="raw")
    for sx in (-3.2, +3.2):
        t3.add_fresnel_strobe_beacon(a, center=(sx, 0.0, 25.42), radius=0.18, height=0.34, emitter_mat="emi_cyan")
    b.geothermal_riser_bundle(+4.8, 0.0, 5.2, 19.2, radius=0.20, offset_axis="Y")
    _vf_dress_arctic_shell_tier3(b, hx=7.85, hy=7.85, z_plinth=5.0, z_roof=29.5, wealth_band="upscale", door_w=3.8)


# MODULE 09: `vf_geothermal_turbine_hall` (24 x 16 x 16 m)
def build_vf_geothermal_turbine_hall(b: Any) -> None:
    a = _vf_adapter(b, "industrial")
    # Heavy glacial basalt turbine pad & armored industrial shell (Z = 0..10.4 m)
    b.box((0.0, 0.0, 1.6), (23.9, 15.9, 3.2), "vf_glacial_basalt", bucket="masonry")
    b.box((0.0, 0.0, 6.8), (22.6, 14.8, 7.2), "vf_icebreaker_armor", bucket="armor")
    b.flush_airlock_portal(-8.0, width=4.6, height=3.8, glow_mat="vf_glow_amber")
    # 5 Heavy exterior industrial buttress frames + bolted gusset knees
    for bx in (-10.8, -5.4, 0.0, +5.4, +10.8):
        for sy in (-1.0, +1.0):
            b.box((bx, sy * 7.50, 5.4), (0.85, 0.85, 10.6), "vf_dark_frame", bucket="frame")
            if abs(bx) > 3.0 or sy > 0:
                t3.add_gusset_bracket_rib(a, center=(bx, sy * 7.55, 3.22), length=0.58, height=0.82, thick=0.09, flange_w=0.18, rot=(0.0, 0.0, -math.pi * 0.5 if sy < 0 else math.pi * 0.5))
    # Glowing amber steam-exhaust louver grilles along both sides (upgraded to Tier-3 louver banks!)
    for bx in (-8.1, -2.7, +2.7, +8.1):
        t3.add_angled_louver_vent_grille(a, center=(bx, -7.42, 7.6), width=3.6, height=2.1, depth=0.24, blade_count=7, plenum_mat="emi_amber")
        t3.add_angled_louver_vent_grille(a, center=(bx, +7.42, 7.6), width=3.6, height=2.1, depth=0.24, blade_count=7, rot=(0.0, 0.0, math.pi), plenum_mat="emi_amber")
    # Steep snow-shedding industrial sawtooth roof + twin copper condenser drums (Z = 10.4..16.0 m)
    b.snow_shedding_gable_roof(23.2, 15.0, 10.4, 14.8, mat="vf_icebreaker_armor", n_ribs=6, wealth_band="industrial")
    for dx in (-6.5, +6.5):
        b.cylinder((dx, +3.4, 12.6), 2.1, 4.8, "vf_geothermal_copper", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((dx, -3.2, 14.6), 0.72, 2.6, "vf_dark_frame", segs=12, bucket="smooth")
        b.ring((dx, -3.2, 15.7), 0.80, 0.52, 0.35, "vf_glow_amber", segs=12, bucket="raw")
        t3.add_rotary_handwheel_valve(a, center=(dx, +5.52, 12.6), radius=0.38, rot=(-math.pi * 0.5, 0.0, 0.0), wheel_mat="copper")
    b.geothermal_riser_bundle(+11.6, 0.0, 0.4, 11.4, radius=0.34, offset_axis="Y", wealth_band="industrial")
    b.geothermal_riser_bundle(-11.6, 0.0, 0.4, 11.4, radius=0.34, offset_axis="Y", wealth_band="industrial")
    _vf_dress_arctic_shell_tier3(b, hx=11.8, hy=7.85, z_plinth=3.2, z_roof=15.6, wealth_band="industrial", door_w=4.6, include_mfd=False, include_corrugated=True)


# MODULE 10: `vf_frost_shanty_crag_hab` (10 x 8 x 7.6 m — Poor outer crags ONLY!)
def build_vf_frost_shanty_crag_hab(b: Any) -> None:
    a = _vf_adapter(b, "poor")
    # Rough frost-stained basalt footing + patched corrugated salvage walls (Z = 0..4.6 m)
    b.box((0.0, 0.0, 0.7), (9.9, 7.9, 1.4), "vf_glacial_basalt", bucket="masonry")
    b.box((0.0, 0.0, 3.0), (9.6, 7.6, 3.4), "vf_shanty_corrugated", bucket="plate")
    # Patched salvaged corrugated & ice-breaker armor plates bolted asymmetrically
    t3.add_corrugated_ribbed_sheet_panel(a, center=(-2.8, -3.86, 2.8), width=3.1, height=2.3, depth=0.10, ribs=7, sheet_mat="gunmetal")
    t3.add_corrugated_ribbed_sheet_panel(a, center=(+3.0, +3.86, 3.1), width=2.8, height=2.0, depth=0.10, ribs=6, rot=(0.0, 0.0, math.pi), sheet_mat="hull")
    b.flush_airlock_portal(-4.0, x_center=+0.8, width=2.4, height=2.6, is_shanty=True)
    # Small warm amber frost-crag porthole windows + storm hood louvers
    b.box((-2.6, -3.88, 2.9), (1.35, 0.12, 0.95), "vf_glow_warm_win", bucket="raw")
    b.box((+2.8, +3.88, 3.1), (1.15, 0.12, 0.85), "vf_glow_warm_win", bucket="raw")
    t3.add_angled_louver_vent_grille(a, center=(-2.6, -3.88, 1.85), width=1.15, height=0.58, depth=0.10, blade_count=4, plenum_mat="dark")
    # Steep 55-deg snow-shedding corrugated pitched roof (Z = 4.6..7.18 m, top ridge <= 7.6 m)
    b.snow_shedding_gable_roof(9.8, 7.8, 4.6, 7.18, mat="vf_shanty_corrugated", n_ribs=4, wealth_band="poor")
    # Tapped unauthorized copper heat-pipe with flanged elbow + shutoff valve + frost chimney
    b.tube((-4.7, -1.2, 0.2), (-4.7, -1.2, 6.2), 0.16, "vf_geothermal_copper", segs=10, bucket="smooth")
    t3.add_flanged_pipe_elbow_manifold(a, center=(-4.7, -1.2, 1.4), pipe_r=0.14, bend_r=0.24, angle_deg=90.0, pipe_mat="copper")
    t3.add_rotary_handwheel_valve(a, center=(-4.7, -1.52, 1.45), radius=0.18, rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="copper")
    b.tube((+3.6, +2.4, 5.2), (+3.6, +2.4, 7.50), 0.22, "vf_dark_frame", segs=10, bucket="smooth")
    # Weathered breaker box, junction box & braided jumper loom on rear/flank (ZERO luxury chrome!)
    t3.add_cable_gland_junction_box(a, center=(+4.82, -1.2, 1.65), width=0.42, height=0.48, depth=0.10, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_industrial_toggle_breaker_panel(a, center=(-1.8, +3.85, 1.65), width=0.52, height=0.64, depth=0.10, cols=3, rows=2, rot=(0.0, 0.0, math.pi))
    t3.add_braided_hose_loom(a, p0=(-4.7, -0.8, 0.6), p1=(-4.75, 0.2, 1.3), p2=(-4.75, 1.6, 1.1), p3=(-4.7, 2.4, 0.6), radius=0.042, strands=2, n_clamps=3, hose_mat="copper")
    t3.add_tie_down_d_ring_recess(a, center=(-4.2, -3.55, 0.05), size=0.38, depth=0.04)


# MODULE 11: `vf_icebreaker_prow_wall` (24 x 8 x 14 m — Katabatic windbreak rampart!)
def build_vf_icebreaker_prow_wall(b: Any) -> None:
    a = _vf_adapter(b, "industrial")
    # Deep cliff-anchorage basalt foundation down to Z = -3.0 m
    b.box((0.0, 0.0, 0.8), (24.0, 7.6, 7.6), "vf_glacial_basalt", bucket="masonry")
    # Swept-back 58-degree snow-deflecting armored curtain wall (Z = 4.6..13.8 m)
    pts_yz = [(-3.9, 0.0), (+3.6, 0.0), (+2.8, 12.2), (-1.2, 13.8), (-3.9, 7.2)]
    b.extrude_poly(pts_yz, 24.0, axis="X", center=(0.0, 0.0, 0.0), mat="vf_icebreaker_armor", bucket="armor")
    # 3 Massive protruding angular ice-breaker prow wedges along the windward -Y crest + reactive armor tiles!
    for px in (-8.0, 0.0, +8.0):
        prow_bot = [(px - 2.6, -1.2), (px + 2.6, -1.2), (px, -4.0)]
        prow_top = [(px - 1.5, +0.2), (px + 1.5, +0.2), (px, -2.0)]
        b.tapered_prism(prow_bot, prow_top, -2.8, 13.6, "vf_slate_titanium", bucket="armor")
        b.beam((px, -3.9, 0.4), (px, -1.9, 13.7), 0.36, 0.48, "vf_dark_frame", bucket="frame")
        t3.add_fresnel_strobe_beacon(a, center=(px, +0.4, 13.55), radius=0.22, height=0.44, emitter_mat="emi_amber")
    # Armored windward blast tiles, bolted splice plates & leeward patrol walkway details
    for wx in (-4.0, +4.0):
        t3.add_ballistic_reactive_armor_tile(a, center=(wx, -3.82, 4.6), width=2.2, height=1.55, thick=0.16, stripe_mat="hazard")
        t3.add_angled_louver_vent_grille(a, center=(wx, +3.45, 5.2), width=2.4, height=1.35, depth=0.18, blade_count=6, rot=(0.0, 0.0, math.pi), plenum_mat="emi_amber")
        t3.add_gusset_bracket_rib(a, center=(wx, +2.85, 7.8), length=0.95, height=1.65, thick=0.12, flange_w=0.22, rot=(0.0, 0.0, math.pi * 0.5))
    # Interior leeward parapet patrol walkway & heated grate trench (+Y city side)
    b.box((0.0, +2.8, 9.6), (23.8, 2.2, 0.36), "vf_grate_deck", bucket="plate")
    b.box((0.0, +3.85, 10.3), (23.8, 0.16, 1.05), "vf_dark_frame", bucket="frame")
    t3.add_grated_trench_frame(a, center=(0.0, +2.8, 9.76), length=21.6, width=1.15, depth=0.08, bar_pitch=0.24, trough_mat="emi_amber")
    t3.add_architectural_coping_drip_trim(a, center=(0.0, +2.45, 12.25), length=22.4, width=0.38, height=0.20, joints=5, rot=(0.0, 0.0, math.pi))
    t3.add_industrial_toggle_breaker_panel(a, center=(0.0, +3.52, 10.65), width=0.62, height=0.74, depth=0.12, rot=(0.0, 0.0, math.pi))
    b.box((0.0, +0.5, 13.5), (22.8, 2.2, 0.32), "vf_snow_cap", bucket="smooth")


# MODULE 12: `vf_thermal_canopy_arch` (14 x 10 x 11 m — Heated arcade street canopy!)
def build_vf_thermal_canopy_arch(b: Any) -> None:
    a = _vf_adapter(b, "mid_tier")
    # 4 Basalt & armored steel side piers leaving a wide 11.4 m clear walkable street underneath!
    for sx in (-6.4, +6.4):
        for sy in (-3.8, +3.8):
            b.box((sx, sy, 1.0), (1.15, 1.25, 2.0), "vf_glacial_basalt", bucket="masonry")
            b.box((sx, sy, 4.4), (0.85, 0.95, 5.2), "vf_slate_titanium", bucket="armor")
            t3.add_machined_anchor_flange(a, center=(sx, sy, 2.0), outer_r=0.68, inner_r=0.30, height=0.18, bolt_count=8, gusset_count=4)
            t3.add_recessed_hex_bolt_plate(a, center=(sx - math.copysign(0.45, sx), sy, 3.8), width=0.52, height=0.68, thick=0.04, cols=2, rows=3, rot=(0.0, -math.pi * 0.5 if sx > 0 else math.pi * 0.5, 0.0))
        # Longitudinal overhead geothermal supply headers along both sides + flanged elbow & handwheel valve
        b.tube((sx * 0.92, -4.9, 6.8), (sx * 0.92, +4.9, 6.8), 0.26, "vf_geothermal_copper", segs=12, bucket="smooth")
        t3.add_flanged_pipe_elbow_manifold(a, center=(sx * 0.92, -4.2, 6.45), pipe_r=0.20, bend_r=0.34, angle_deg=90.0, pipe_mat="copper")
        t3.add_rotary_handwheel_valve(a, center=(sx * 0.96, 0.0, 2.55), radius=0.20, rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0), wheel_mat="copper")
    # 3 Sweeping vaulted titanium arch ribs + opaque snow-shedding louvered thermal roof panels (ZERO glass!)
    n_seg = 10
    for ry in (-4.4, 0.0, +4.4):
        for i in range(n_seg):
            a0 = math.pi * (i / n_seg)
            a1 = math.pi * ((i + 1) / n_seg)
            p0 = (-6.4 * math.cos(a0), ry, 6.8 + 4.0 * math.sin(a0))
            p1 = (-6.4 * math.cos(a1), ry, 6.8 + 4.0 * math.sin(a1))
            b.beam(p0, p1, 0.34, 0.46, "vf_dark_frame", bucket="frame")
    for i in range(n_seg):
        a_mid = math.pi * ((i + 0.5) / n_seg)
        px = -6.3 * math.cos(a_mid)
        pz = 6.8 + 3.92 * math.sin(a_mid)
        tilt = -(a_mid - math.pi * 0.5)
        p_mat = "vf_slate_titanium" if i % 2 == 0 else "vf_shutter_window_dark"
        b.box((px, 0.0, pz), (2.15, 9.8, 0.14), p_mat, bucket="plate", rot=(0.0, tilt, 0.0))
    # Warm amber overhead radiant snow-melt heater bars glowing down onto pedestrians!
    for hx in (-3.2, 0.0, +3.2):
        hz = 6.8 + 3.55 * math.sin(math.acos(max(-0.99, min(0.99, -hx / 6.4))))
        b.box((hx, 0.0, hz - 0.32), (0.34, 9.2, 0.16), "vf_glow_amber", bucket="raw")
    # Tension cable struts & Fresnel beacons at portal corners (keeping Z < 6.5 m clear!)
    for sx in (-1.0, +1.0):
        t3.add_awning_tension_strut_and_grommet(a, p_wall=(sx * 6.0, -3.8, 6.7), p_edge=(sx * 4.4, -3.8, 9.2), strut_r=0.04)
        t3.add_fresnel_strobe_beacon(a, center=(sx * 6.4, -4.2, 7.05), radius=0.14, height=0.28, emitter_mat="emi_amber")
    b.box((0.0, 0.0, 10.85), (2.4, 9.6, 0.22), "vf_snow_cap", bucket="smooth")


# MODULE 13: `vf_geothermal_conduit` (12 x 3.2 x 2.6 m — Steam pipeway + melt grate!)
def build_vf_geothermal_conduit(b: Any) -> None:
    a = _vf_adapter(b, "industrial")
    # Heated recessed snow-melt sidewalk grate deck (Z = -0.4..+0.15 m)
    b.box((0.0, 0.0, -0.14), (12.0, 3.1, 0.52), "vf_glacial_basalt", bucket="masonry")
    t3.add_grated_trench_frame(a, center=(0.0, 0.0, 0.12), length=11.6, width=2.25, depth=0.11, bar_pitch=0.22, trough_mat="emi_amber")
    # Twin insulated copper geothermal mainlines mounted on heavy steel saddles (Z = 0.6..2.5 m)
    for sy, pz in ((-0.78, 1.45), (+0.78, 1.45), (0.0, 2.22)):
        b.tube((-6.0, sy, pz), (+6.0, sy, pz), 0.34 if pz < 2.0 else 0.26, "vf_geothermal_copper", segs=14, bucket="smooth")
    for sx in (-5.2, -1.75, +1.75, +5.2):
        b.box((sx, 0.0, 1.15), (0.42, 2.45, 2.15), "vf_dark_frame", bucket="frame")
        b.ring((sx, -0.78, 1.45), 0.44, 0.34, 0.28, "vf_icebreaker_armor", segs=12, bucket="frame", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((sx, +0.78, 1.45), 0.44, 0.34, 0.28, "vf_icebreaker_armor", segs=12, bucket="frame", rot=(0.0, math.pi * 0.5, 0.0))
        t3.add_gusset_bracket_rib(a, center=(sx, -1.22, 0.15), length=0.32, height=0.52, thick=0.06, flange_w=0.14, rot=(0.0, 0.0, -math.pi * 0.5))
    # Tier-3 industrial shutoff handwheel valves, braided sensor looms, pressure MFD & junction box!
    for vx in (-3.5, +3.5):
        t3.add_rotary_handwheel_valve(a, center=(vx, -1.16, 1.45), radius=0.24, spokes=5, rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="copper")
        t3.add_flanged_pipe_elbow_manifold(a, center=(vx, +0.78, 1.45), pipe_r=0.24, bend_r=0.38, angle_deg=90.0, pipe_mat="copper")
    t3.add_recessed_mfd_bezel_screen(a, center=(0.0, -1.42, 1.48), width=0.68, height=0.52, depth=0.14, tile="reactor_core", led_mat="emi_cyan")
    t3.add_cable_gland_junction_box(a, center=(0.0, +1.36, 1.42), width=0.46, height=0.54, depth=0.12, rot=(0.0, 0.0, math.pi))
    t3.add_braided_hose_loom(a, p0=(-1.6, -1.18, 0.55), p1=(-0.6, -1.32, 0.95), p2=(+0.6, -1.32, 0.95), p3=(+1.6, -1.18, 0.55), radius=0.042, strands=3, n_clamps=3, hose_mat="copper")


# MODULE 14: `vf_geothermal_vent_stack` (6 x 6 x 15 m — Glowing steam pressure stack!)
def build_vf_geothermal_vent_stack(b: Any) -> None:
    a = _vf_adapter(b, "industrial")
    # Anchored octagonal basalt collar (Z = -1.0..2.4 m)
    b.chamfer_box((0.0, 0.0, 0.7), (5.9, 5.9, 3.4), cut=1.2, mat="vf_glacial_basalt", bucket="masonry")
    t3.add_machined_anchor_flange(a, center=(0.0, 0.0, 2.40), outer_r=2.15, inner_r=1.55, height=0.26, bolt_count=12, gusset_count=6)
    # Fluted geothermal heat-exchanger barrel (Z = 2.4..13.8 m)
    b.cylinder((0.0, 0.0, 8.1), 1.65, 11.4, "vf_icebreaker_armor", segs=16, bucket="armor", r_top=1.18)
    # 5 Concentric frost-baffle cooling fins + glowing amber exchanger louver rings
    for fi, zf in enumerate((3.8, 5.8, 7.8, 9.8, 11.8)):
        rf = 2.2 - fi * 0.10
        b.ring((0.0, 0.0, zf), rf, rf - 0.55, 0.34, "vf_dark_frame", segs=16, bucket="frame")
        b.ring((0.0, 0.0, zf + 0.42), rf - 0.42, rf - 0.65, 0.38, "vf_glow_amber", segs=16, bucket="raw")
    # 4 Copper intake manifold elbows + shutoff handwheel valves rising from ground into the stack base
    for a_deg in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(a_deg)
        c, s = math.cos(rad), math.sin(rad)
        b.tube((c * 2.45, s * 2.45, 0.2), (c * 1.5, s * 1.5, 3.4), 0.24, "vf_geothermal_copper", segs=10, bucket="smooth")
        t3.add_flanged_pipe_elbow_manifold(a, center=(c * 2.15, s * 2.15, 2.55), pipe_r=0.20, bend_r=0.34, angle_deg=90.0, rot=(0.0, 0.0, rad), pipe_mat="copper")
        if a_deg in (0.0, 180.0):
            t3.add_rotary_handwheel_valve(a, center=(c * 2.58, s * 2.58, 1.45), radius=0.22, rot=(0.0, math.pi * 0.5 if c > 0 else -math.pi * 0.5, 0.0), wheel_mat="copper")
    # Tier-3 cooling fin blocks, breaker panel & telemetry junction box around octagonal collar
    t3.add_cooling_fin_heatsink_block(a, center=(0.0, -2.72, 1.35), width=1.45, depth=0.28, height=1.15, fin_count=8, pipe_mat="copper")
    t3.add_industrial_toggle_breaker_panel(a, center=(0.0, +2.84, 1.45), width=0.58, height=0.72, depth=0.10, rot=(0.0, 0.0, math.pi))
    # Glowing flared steam-exhaust crown + Fresnel cryo telemetry beacon (Z = 13.8..15.0 m)
    b.ring((0.0, 0.0, 14.1), 1.48, 0.96, 0.90, "vf_slate_titanium", segs=16, bucket="armor")
    b.cylinder((0.0, 0.0, 14.2), 0.92, 0.40, "vf_glow_amber", segs=14, bucket="raw")
    b.tube((+1.3, 0.0, 13.5), (+1.3, 0.0, 14.65), 0.08, "vf_dark_frame", segs=8, bucket="fine")
    t3.add_fresnel_strobe_beacon(a, center=(+1.3, 0.0, 14.65), radius=0.14, height=0.32, emitter_mat="emi_cyan")


# MODULE 15: `vf_funicular_lift_tower` (10 x 10 x 24 m — Cliffside cable-funicular pylon!)
def build_vf_funicular_lift_tower(b: Any) -> None:
    a = _vf_adapter(b, "mid_tier")
    # Deep cliffside basalt anchorage plinth (Z = -2.0..2.2 m)
    b.box((0.0, 0.0, 0.1), (9.9, 9.9, 4.2), "vf_glacial_basalt", bucket="masonry")
    # 4 Heavy armored steel corner guide columns rising Z = 2.0..22.6 m + machined anchor flanges!
    for sx in (-4.1, +4.1):
        for sy in (-4.1, +4.1):
            b.box((sx, sy, 12.2), (1.15, 1.15, 20.6), "vf_icebreaker_armor", bucket="armor")
            t3.add_machined_anchor_flange(a, center=(sx, sy, 2.20), outer_r=0.78, inner_r=0.38, height=0.22, bolt_count=8, gusset_count=4)
    # Cross X-bracing trusses on East/West/North faces (leaving -Y front boarding side 100% OPEN!)
    for z0 in (2.4, 7.6, 12.8, 17.6):
        z1 = z0 + 4.8
        for sx in (-4.1, +4.1):
            b.beam((sx, -3.6, z0), (sx, +3.6, z1), 0.28, 0.28, "vf_dark_frame", bucket="frame")
            b.beam((sx, +3.6, z0), (sx, -3.6, z1), 0.28, 0.28, "vf_dark_frame", bucket="frame")
        b.beam((-3.6, +4.1, z0), (+3.6, +4.1, z1), 0.28, 0.28, "vf_dark_frame", bucket="frame")
        b.beam((+3.6, +4.1, z0), (-3.6, +4.1, z1), 0.28, 0.28, "vf_dark_frame", bucket="frame")
    # Twin vertical steel funicular guide rails & heated landing portals at Z = 0 m & Z = 18 m (100% OPEN boarding!)
    for rx in (-2.4, +2.4):
        b.box((rx, +2.8, 12.0), (0.34, 0.44, 21.0), "vf_geothermal_copper", bucket="frame")
    for zp in (0.15, 18.0):
        t3.add_grated_trench_frame(a, center=(0.0, -3.4, zp + 0.08), length=6.2, width=2.6, depth=0.14, bar_pitch=0.24, trough_mat="emi_amber")
        b.box((0.0, -4.6, zp + 3.4), (6.8, 0.52, 0.40), "vf_slate_titanium", bucket="armor")
        b.box((0.0, -4.72, zp + 3.2), (5.8, 0.14, 0.14), "vf_glow_amber", bucket="raw")
        t3.add_sliding_door_track_and_seal(a, center=(0.0, -4.42, zp + 3.15), length=5.8, track_w=0.14, track_h=0.14, is_overhead=True)
        # Boarding keypad & arrival status MFD mounted strictly on outer corner post (outside clear doorway!)
        t3.add_keypad_access_terminal(a, center=(+3.42, -4.62, zp + 1.38), width=0.26, height=0.40, depth=0.09, status_mat="emi_cyan")
        t3.add_recessed_mfd_bezel_screen(a, center=(-3.42, -4.62, zp + 1.55), width=0.62, height=0.46, depth=0.09, tile="nav_starchart", led_mat="emi_cyan")
    # Armored funicular cab parked cleanly in shaft (Z = 6.2..9.6 m — opaque dark viewports + mullions, ZERO glass!)
    b.box((0.0, 0.0, 6.4), (4.4, 4.4, 0.42), "vf_slate_titanium", bucket="armor")
    b.box((0.0, 0.0, 9.4), (4.4, 4.4, 0.36), "vf_slate_titanium", bucket="armor")
    b.box((0.0, 0.0, 7.9), (4.1, 4.1, 2.65), "vf_shutter_window_dark", bucket="raw")
    b.box((0.0, 0.0, 7.9), (3.4, 3.4, 2.0), "vf_glow_warm_win", bucket="raw")
    for cx_m in (-2.05, +2.05):
        for cy_m in (-2.05, +2.05):
            b.box((cx_m, cy_m, 7.9), (0.22, 0.22, 2.75), "vf_dark_frame", bucket="frame")
    # Overhead cable-winch bullwheel machinery crown (Z = 21.8..24.0 m) + hydraulic dampers & Fresnel beacons
    b.box((0.0, 0.0, 22.8), (9.8, 9.8, 2.0), "vf_slate_titanium", bucket="armor")
    b.cylinder((0.0, 0.0, 22.8), 2.8, 0.85, "vf_geothermal_copper", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    for sx in (-3.6, +3.6):
        t3.add_telescoping_hydraulic_piston(a, p0=(sx, +3.6, 20.0), p1=(sx, +3.6, 22.0), barrel_r=0.14)
        t3.add_fresnel_strobe_beacon(a, center=(sx, -3.6, 23.85), radius=0.16, height=0.34, emitter_mat="emi_amber")
    b.box((0.0, 0.0, 23.9), (9.2, 9.2, 0.24), "vf_snow_cap", bucket="smooth")


# MODULE 16: `vf_icebreaker_dock_quay` (24 x 12 x 4.8 m — Frozen fjord ice-breaker quay!)
def build_vf_icebreaker_dock_quay(b: Any) -> None:
    a = _vf_adapter(b, "industrial")
    # Solid submerged basalt quay caisson (Z = -3.0..+0.0 m)
    b.box((0.0, 0.0, -1.5), (24.0, 11.6, 3.0), "vf_glacial_basalt", bucket="masonry")
    # Heated snow-melt dock apron deck (Z = 0.0..+0.35 m) + Tier-3 grated snow-melt trench
    b.box((0.0, +0.4, 0.16), (23.8, 10.6, 0.32), "vf_icebreaker_armor", bucket="plate")
    t3.add_grated_trench_frame(a, center=(0.0, +0.4, 0.28), length=22.2, width=3.2, depth=0.12, bar_pitch=0.28, trough_mat="emi_amber")
    # 3 Angular steel ice-deflector breaker spurs on the -Y frozen fjord face + bolted armor plates!
    for sx in (-8.2, 0.0, +8.2):
        spur_bot = [(sx - 1.8, -4.6), (sx + 1.8, -4.6), (sx, -6.0)]
        spur_top = [(sx - 1.4, -4.2), (sx + 1.4, -4.2), (sx, -5.2)]
        b.tapered_prism(spur_bot, spur_top, -3.0, 0.65, "vf_slate_titanium", bucket="armor")
        t3.add_tie_down_d_ring_recess(a, center=(sx, -2.2, 0.30), size=0.62, depth=0.06, hazard_mat="hazard")
    # Heavy ice-breaker mooring bollards with machined anchor flanges + Fresnel dock beacons!
    for bx in (-10.0, -4.0, +4.0, +10.0):
        b.cylinder((bx, -4.2, 0.72), 0.38, 0.92, "vf_dark_frame", segs=12, bucket="frame")
        b.cylinder((bx, -4.2, 1.24), 0.48, 0.22, "vf_icebreaker_armor", segs=12, bucket="armor")
        t3.add_machined_anchor_flange(a, center=(bx, -4.2, 0.32), outer_r=0.62, inner_r=0.38, height=0.14, bolt_count=8, gusset_count=4)
    for lx in (-7.0, +7.0):
        b.box((lx, -4.6, 0.88), (0.36, 0.36, 1.32), "vf_dark_frame", bucket="frame")
        t3.add_fresnel_strobe_beacon(a, center=(lx, -4.6, 1.54), radius=0.16, height=0.25, emitter_mat="emi_amber")
    # Shore-power geothermal manifold + handwheel valves + junction cabinet along leeward edge
    for mx in (-5.5, +5.5):
        t3.add_flanged_pipe_elbow_manifold(a, center=(mx, +4.65, 0.75), pipe_r=0.18, bend_r=0.32, angle_deg=90.0, pipe_mat="copper")
        t3.add_rotary_handwheel_valve(a, center=(mx, +4.35, 1.05), radius=0.22, rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="copper")
    t3.add_cable_gland_junction_box(a, center=(0.0, +4.85, 0.95), width=0.58, height=0.66, depth=0.16)
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -4.72, 0.34), length=23.2, width=0.28, height=0.14, joints=6)
    # Snow-drifted leeward curb at +Y edge
    b.box((0.0, +5.6, 0.42), (23.6, 0.75, 0.45), "vf_snow_cap", bucket="smooth")


VF_BUILDERS: dict[str, Callable[[Any], None]] = {
    "vf_aurora_observatory_spire": build_vf_aurora_observatory_spire,
    "vf_heated_geodesic_dome": build_vf_heated_geodesic_dome,
    "vf_citadel_council_hall": build_vf_citadel_council_hall,
    "vf_thermal_core_tower": build_vf_thermal_core_tower,
    "vf_alpine_terrace_hab": build_vf_alpine_terrace_hab,
    "vf_arcade_market_hall": build_vf_arcade_market_hall,
    "vf_cryo_research_lab": build_vf_cryo_research_lab,
    "vf_starport_control_tower": build_vf_starport_control_tower,
    "vf_geothermal_turbine_hall": build_vf_geothermal_turbine_hall,
    "vf_frost_shanty_crag_hab": build_vf_frost_shanty_crag_hab,
    "vf_icebreaker_prow_wall": build_vf_icebreaker_prow_wall,
    "vf_thermal_canopy_arch": build_vf_thermal_canopy_arch,
    "vf_geothermal_conduit": build_vf_geothermal_conduit,
    "vf_geothermal_vent_stack": build_vf_geothermal_vent_stack,
    "vf_funicular_lift_tower": build_vf_funicular_lift_tower,
    "vf_icebreaker_dock_quay": build_vf_icebreaker_dock_quay,
}


def build_vesper_glacier_cache(
    theme_mats: dict[str, Any] | None = None,
    *,
    export_dir: str | None = None,
    part_ids: list[str] | None = None,
    dusk: bool = False,
    verbose: bool = True,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Builds all 16 bespoke Vesper Glacier Nanite meshes, optionally exporting GLBs + manifest."""
    if not _HAS_BPY:
        raise RuntimeError("build_vesper_glacier_cache requires Blender (bpy)")

    mats = theme_mats if theme_mats is not None else build_vf_materials(dusk=dusk)
    cache: dict[str, Any] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    wanted = set(part_ids) if part_ids else None
    t0 = time.time()
    specs = [s for s in VF_PART_SPECS if wanted is None or s["id"] in wanted]
    for idx, spec in enumerate(specs, 1):
        pid = spec["id"]
        fn = VF_BUILDERS[pid]
        vb = VesperGlacierBuilder(pid)
        fn(vb)
        mesh = vb.finish(mats)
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
            "visual_glb": f"SourceAssets/generated/loc_kit/vesper_glacier_city_kit/{pid}.glb",
            "ue_mesh": f"{VF_UE_CONTENT_FOLDER}/SM_{pid}.SM_{pid}",
        })
        if verbose:
            print(
                f"[vesper_glacier_city_kit] ({idx:02d}/{len(specs):02d}) {pid:30s} | "
                f"{tris:7,d} tris | {size[0]:.1f}x{size[1]:.1f}x{size[2]:.1f}m | {len(slot_keys)} mats",
                flush=True,
            )

    manifest = {
        "library": "SpaceGame_Vesper_Glacier_City_Kit",
        "version": "1.0",
        "culture": "vesper_glacier_alpine_scifi",
        "ue_content_folder": VF_UE_CONTENT_FOLDER,
        "module_count": len(manifest_parts),
        "total_unique_tris": total_tris,
        "avg_tris_per_module": round(total_tris / max(1, len(manifest_parts)), 1),
        "build_time_s": round(time.time() - t0, 2),
        "modules": manifest_parts,
    }
    if export_dir:
        mpath = os.path.join(export_dir, "vesper_glacier_city_kit_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[vesper_glacier_city_kit] Exported {len(manifest_parts)}/16 GLBs + manifest: {mpath} "
                f"({total_tris:,d} unique tris in {manifest['build_time_s']}s)",
                flush=True,
            )
    return cache, manifest


def main() -> None:
    if not _HAS_BPY:
        raise SystemExit("Run this script inside Blender 5.2+ via Tools/cloud_gpu.py blender ...")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_vf_materials(dusk=False)
    build_vesper_glacier_cache(mats, export_dir=VF_OUT_DIR, verbose=True)


if __name__ == "__main__":
    main()
