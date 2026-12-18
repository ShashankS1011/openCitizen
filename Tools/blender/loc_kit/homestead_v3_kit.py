"""High-Concept Sci-Fi Homesteads & Coastal Hydro-Village v3 Kit (`homestead_v3_kit.py`).

Builds and exports 14 unified-carapace sculptural sci-fi Frontier Homestead &
Pelagos Coastal Hydro-Village modules (GLB + `homestead_v3_manifest.json`) into
`SourceAssets/generated/loc_kit/homestead_v3/`.

Design Ethos (Star Wars Ferrix/Batuu x Star Citizen MicroTech/Pyro x Dune):
  - ZERO modern Earth wood cottages, ZERO pitched shingled roofs, ZERO suburban houses!
  - Every structure features a clean, humble, wind-sculpted monolithic composite/ceramic/adobe
    outer shell with smooth chamfered bevels, curved pressure-hull ribs, and hydraulic
    terrain-leveling stilts or streamlined titanium tide-pylons.
  - Distinctly accented by unmistakable high-concept sci-fi frontier & hydro tech:
    pressurized airlock vestibules, recessed panoramic visors, fluted atmospheric moisture
    spires, articulating solar-sail wings, glowing geodesic agri-domes, cantilevered
    ocean wave-pods, half-submerged glowing tidal-turbine rings, and a navigable curved-ribbed
    Homestead Living & Agri-Lab Interior.

14 Modules (target 350k-550k unique tris):
  1.  hs3_drop_hab_monolith_12m       - Unified curved composite drop-hab on 4 hydraulic legs
  2.  hs3_geodesic_agri_dome_14m      - 14m glass-and-titanium bio-dome w/ glowing 3D crops
  3.  hs3_solar_sail_wing_tower_16m   - 16m aerodynamic blade mast w/ twin articulating solar sails
  4.  hs3_atmo_moisture_spire_18m     - 18m fluted atmospheric moisture-condenser spire & cistern
  5.  hs3_pressurized_link_tunnel_8m  - Smooth ribbed glass/composite connector w/ bellows rings
  6.  hs3_frontier_pad_apron_22m      - 22m octagonal sci-fi pad w/ blast vanes & fuel boom (ZERO 'H'!)
  7.  hs3_wind_sculpted_granary_10m   - Curved battered adobe-composite silo w/ level-gauge bar
  8.  hs3_hydro_pier_pod_14m          - Pelagos cantilevered pearl-composite ocean wave-pod on pylons
  9.  hs3_tidal_turbine_ring_12m      - Half-submerged 12m titanium tidal-generator ring w/ cyan blades
  10. hs3_coastal_wavebreak_walkway_12m - Sweeping covered curved sea-walkway w/ glass railing & lanterns
  11. hs3_aquaculture_dock_16m        - Hexagonal kelp/fish-farm quay w/ illuminated sea-pens & davit
  12. hs3_coastal_lighthouse_beacon_26m - 26m tapered curved titanium sea-spire & orbital beacon crown
  13. hs3_homestead_courtyard_pergola_10m - Curved titanium arches, catenary shade sails & herb trough
  14. hs3_homestead_interior_shell_12m - Navigable curved-ribbed Living & Agri-Lab interior shell

ALWAYS run on live NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/homestead_v3_kit.py \\
      --sync-out SourceAssets/generated/loc_kit/homestead_v3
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
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import greeble_detail_lib as gdl  # noqa: E402
from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

HS3_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "homestead_v3")

# ---------------------------------------------------------------------------
# Extended Canonical Material Slots (38 unified micro_kit+frontier + 14 hs3)
# ---------------------------------------------------------------------------
HS3_EXTRA_SLOTS: list[str] = [
    "hs3_shell_pearl",          # Warm off-white / pearlescent composite outer carapace
    "hs3_shell_slate",          # Deep blue-slate / graphite composite lower hull & shroud
    "hs3_shell_adobe_comp",     # Wind-sculpted terracotta-sand composite adobe
    "hs3_titanium_satin",       # Clean satin brushed architectural titanium
    "hs3_gunmetal_forged",      # Forged dark titanium-gunmetal (ZERO diamond-plate tread!)
    "hs3_accent_livery",        # Frontier burnt-orange or Coastal marine-teal painted trim
    "hs3_accent_teal",          # Marine teal-cerulean accent strip
    "hs3_warm_timber_trim",     # Warm architectural cedar deck/floor trim (NEVER cottage walls!)
    "hs3_pad_surface",          # make_scifi_pad_material() octagonal reticle (ZERO 'H'!)
    "hs3_glass_visor",          # Sleek dark-cyan smoked panoramic visor glass
    "hs3_glass_clear",          # Ultra-clear shadow-transparent architectural glass
    "hs3_window_glow_warm",     # Warm non-uniform hearth-lit interior window backing
    "hs3_window_glow_hydro",    # Soft emerald-warm hydroponic grow-bed glow
    "hs3_emissive_hydro_cyan",  # Rich cyan-turquoise marine/tidal/lighthouse emissive
]

HS3_SLOTS: list[str] = list(mkf.FRONTIER_SLOTS) + HS3_EXTRA_SLOTS
HS3_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(HS3_SLOTS)}

# Wave 6D Working-Class Frontier Homestead Tier-3 Semantic Palette (100% Opaque, Valid UE 5.8 MIs — ZERO glass!)
HS3_TIER3_PALETTE: dict[str, str] = {
    "hull": "mkf_corrugated_rust",
    "gunmetal": "hs3_gunmetal_forged",
    "frame": "hs3_titanium_satin",
    "dark": "mk_steel_dark",
    "chrome": "mk_chrome",
    "brass": "mkf_brass_copper",
    "copper": "mkf_brass_copper",
    "rubber": "mk_steel_dark",
    "fabric": "mk_upholstery",
    "wood": "hs3_warm_timber_trim",
    "concrete": "hs3_shell_adobe_comp",
    "grate": "mk_grate",
    "ceramic": "hs3_shell_pearl",
    "accent": "hs3_accent_livery",
    "accent_red": "hs3_accent_livery",
    "accent_blue": "hs3_accent_teal",
    "hazard": "mk_hazard_yellow",
    "emi_cyan": "hs3_emissive_hydro_cyan",
    "emi_amber": "mk_emissive_amber",
    "emi_warm": "mk_emissive_warm",
    "emi_red": "mk_emissive_red",
    "emi_green": "mkf_emissive_green",
    "ui_screen": "mk_ui_screen",
    "signage": "mk_signage_plate",
}

HS3_BUCKETS: dict[str, tuple[float, int, float, int]] = {
    **mkf.FRONTIER_BUCKETS,
    "macro_hull":  (0.036, 2, 28.0, 0),  # Smooth architectural composite shells & plinths
    "macro_rib":   (0.020, 2, 26.0, 0),  # Structural titanium arches, pylons & window surrounds
    "hull_subd":   (0.0,   0, 64.0, 1),  # Silky Catmull-Clark level-1 sculpted aerodynamic shells
    "hull_subd2":  (0.0,   0, 66.0, 2),  # Cinema-grade Catmull-Clark level-2 primary outer carapaces
}


# ---------------------------------------------------------------------------
# Photoreal Cycles PBR Material Factory (Frontier Arid / Coastal Pelagos / Interior)
# ---------------------------------------------------------------------------
def _make_clear_panoramic_glass(
    name: str,
    tint: tuple[float, float, float] = (0.90, 0.96, 0.98),
    reflect_blend: float = 0.08,
) -> bpy.types.Material:
    """Ultra-clear shadow-transparent architectural glass (zero dark caustics or shadows!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (*tint, 1.0)
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (0.96, 0.98, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = 0.035
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(reflect_blend)
    mix_cam = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mix_cam.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_cam.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_cam.inputs[2])
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_cam.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_smoked_visor_glass(
    name: str,
    tint: tuple[float, float, float] = (0.14, 0.24, 0.30),
    reflect_blend: float = 0.24,
) -> bpy.types.Material:
    """Sleek dark aerospace panoramic visor glass — reflects sky yet reveals warm lit interiors."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (
        min(1.0, tint[0] * 2.4 + 0.26),
        min(1.0, tint[1] * 2.2 + 0.28),
        min(1.0, tint[2] * 2.0 + 0.30),
        1.0,
    )
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (0.82, 0.92, 0.98, 1.0)
    glossy.inputs["Roughness"].default_value = 0.04

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(reflect_blend)
    mix_cam = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mix_cam.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_cam.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_cam.inputs[2])

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_cam.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_inhabited_window_mat(
    name: str,
    col_a: tuple[float, float, float],
    col_b: tuple[float, float, float],
    strength: float = 4.2,
) -> bpy.types.Material:
    """Non-uniform inhabited window emission (warm depth & louver breakup, NEVER flat white!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.22
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.35
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.58
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.inputs[6].default_value = (*col_a, 1.0)
    mix_c.inputs[7].default_value = (*col_b, 1.0)
    nt.links.new(noise.outputs["Fac"], mix_c.inputs[0])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.18
    mr.inputs["From Max"].default_value = 0.82
    mr.inputs["To Min"].default_value = strength * 0.38
    mr.inputs["To Max"].default_value = strength * 1.28
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])

    nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])
    if bsdf.inputs.get("Emission Color") is not None:
        nt.links.new(mix_c.outputs[2], bsdf.inputs["Emission Color"])
    if bsdf.inputs.get("Emission Strength") is not None:
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Emission Strength"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_hs3_materials(
    theme: str = "frontier",
    *,
    twilight: bool = False,
) -> dict[str, bpy.types.Material]:
    """Builds all 52 unified PBR materials for homestead_v3 + micro_kit + micro_kit_frontier.

    Themes:
      - 'frontier' : Warm off-white & wind-sculpted adobe composite, burnt-orange accents, arid dust
      - 'coastal'  : Crisp pearlescent marine composite, deep blue-slate hulls, sea-teal accents
      - 'interior' : Clean bright satin off-white composite hull ribs, warm cedar trim, matte canvas

    Strict rules enforced:
      - ZERO `dark_metal` (diamond-plate) on composite shells, trim, door frames, or seats.
      - `interior_plaster` for smooth composite/ceramic shells.
      - `brushed_titanium` for titanium & forged gunmetal.
      - `canvas_tarp` for matte furniture upholstery & sun-shade sails.
      - `make_scifi_pad_material()` octagonal reticle pad (ZERO helicopter 'H'!).
    """
    is_coastal = theme == "coastal"
    is_interior = theme == "interior"

    base_mkf_theme = (
        "biodome_colony" if (is_coastal or is_interior)
        else "frontier_arid"
    )
    clim = "none" if (is_coastal or is_interior) else "arid"
    camt = 0.0 if (is_coastal or is_interior) else 0.24
    wlth = 0.86 if (is_coastal or is_interior) else 0.62
    wr = 0.20 if (is_coastal or is_interior) else 0.42

    mats = mkf.build_theme_materials(
        base_mkf_theme, climate=clim, climate_amount=camt, wealth=wlth, wear=wr,
    )
    pfx = f"HS3_{theme}_{'twi' if twilight else 'day'}"

    # Unified sleek architectural composite overrides for shared micro_kit slots (ZERO dark_metal!)
    shell_pearl = pbr.get_layered_material(
        f"{pfx}_shell_pearl", "interior_plaster",
        tint=(0.93, 0.95, 0.97) if is_coastal else ((0.92, 0.91, 0.88) if is_interior else (0.91, 0.87, 0.80)),
        climate=clim, climate_amount=camt * 0.45,
        wealth=0.84 if (is_coastal or is_interior) else 0.68,
        wear=0.24 if (is_coastal or is_interior) else 0.38,
        uv_scale=0.68, triplanar=True,
        rough_bias=-0.16, metallic_override=0.06, bump_strength=0.42,
    )
    shell_slate = pbr.get_layered_material(
        f"{pfx}_shell_slate", "brushed_titanium",
        tint=(0.18, 0.24, 0.31) if is_coastal else (0.23, 0.25, 0.28),
        climate=clim, climate_amount=camt * 0.36,
        wealth=0.78 if is_coastal else 0.62,
        wear=0.30 if is_coastal else 0.44,
        uv_scale=0.68, triplanar=True,
        rough_bias=0.0, metallic_override=0.72, bump_strength=0.45,
    )
    shell_adobe_comp = pbr.get_layered_material(
        f"{pfx}_adobe_comp", "adobe_plaster",
        tint=(0.82, 0.78, 0.72) if is_coastal else (0.85, 0.71, 0.56),
        climate=clim, climate_amount=camt * 0.55,
        wealth=0.70 if is_coastal else 0.54,
        wear=0.30 if is_coastal else 0.46,
        uv_scale=0.36, triplanar=True,
        rough_bias=0.02, metallic_override=0.0, bump_strength=0.72,
    )
    titanium_satin = pbr.get_layered_material(
        f"{pfx}_titanium_satin", "brushed_titanium",
        tint=(0.76, 0.81, 0.86) if is_coastal else (0.72, 0.74, 0.76),
        climate=clim, climate_amount=camt * 0.20,
        wealth=0.88 if (is_coastal or is_interior) else 0.72,
        wear=0.18 if is_coastal else 0.32,
        uv_scale=0.60, triplanar=True,
        rough_bias=-0.16, metallic_override=0.88, bump_strength=0.22,
    )
    gunmetal_forged = pbr.get_layered_material(
        f"{pfx}_gunmetal_forged", "brushed_titanium",
        tint=(0.16, 0.19, 0.23),
        climate=clim, climate_amount=camt * 0.18,
        wealth=0.78 if is_coastal else 0.62,
        wear=0.28 if is_coastal else 0.42,
        uv_scale=0.65, triplanar=True,
        rough_bias=0.02, metallic_override=0.86, bump_strength=0.30,
    )
    accent_livery = pbr.get_layered_material(
        f"{pfx}_accent_livery", "painted_steel",
        tint=(0.09, 0.50, 0.60) if is_coastal else (0.84, 0.37, 0.13),
        climate=clim, climate_amount=camt * 0.25,
        wealth=0.82 if is_coastal else 0.66,
        wear=0.22 if is_coastal else 0.40,
        uv_scale=0.55, triplanar=True,
        rough_bias=-0.08, metallic_override=0.28, bump_strength=0.30,
    )
    accent_teal = pbr.get_layered_material(
        f"{pfx}_accent_teal", "painted_steel",
        tint=(0.08, 0.48, 0.58),
        climate=clim, climate_amount=camt * 0.20,
        wealth=0.84, wear=0.22,
        uv_scale=0.55, triplanar=True,
        rough_bias=-0.08, metallic_override=0.30, bump_strength=0.28,
    )
    warm_timber_trim = pbr.get_layered_material(
        f"{pfx}_warm_timber", "weathered_wood",
        tint=(0.64, 0.44, 0.26) if not is_coastal else (0.68, 0.50, 0.32),
        climate="none", climate_amount=0.0,
        wealth=0.84, wear=0.22,
        uv_scale=0.75, triplanar=True,
        rough_bias=-0.06, metallic_override=0.0, bump_strength=0.55,
    )

    # Override core micro_kit slots with DISTINCT material datablocks (NEVER alias pointers across slots,
    # because Blender's `bpy.ops.object.join()` deduplicates identical material pointers and shifts indices!)
    mats["mk_armor_hull"] = pbr.get_layered_material(
        f"{pfx}_mk_armor_hull", "interior_plaster",
        tint=(0.94, 0.96, 0.98) if is_coastal else ((0.92, 0.91, 0.88) if is_interior else (0.91, 0.87, 0.81)),
        climate=clim, climate_amount=camt * 0.42,
        wealth=0.90 if (is_coastal or is_interior) else 0.72,
        wear=0.14 if (is_coastal or is_interior) else 0.30,
        uv_scale=0.38, triplanar=True,
        rough_bias=-0.26, metallic_override=0.05, bump_strength=0.14,
    )
    mats["mk_steel_frame"] = pbr.get_layered_material(
        f"{pfx}_mk_steel_frame", "brushed_titanium",
        tint=(0.76, 0.81, 0.86) if is_coastal else (0.72, 0.74, 0.76),
        climate=clim, climate_amount=camt * 0.20,
        wealth=0.88 if (is_coastal or is_interior) else 0.72,
        wear=0.18 if is_coastal else 0.32,
        uv_scale=0.60, triplanar=True,
        rough_bias=-0.16, metallic_override=0.88, bump_strength=0.22,
    )
    mats["mk_gunmetal"] = pbr.get_layered_material(
        f"{pfx}_mk_gunmetal", "brushed_titanium",
        tint=(0.16, 0.19, 0.23),
        climate=clim, climate_amount=camt * 0.18,
        wealth=0.78 if is_coastal else 0.62,
        wear=0.28 if is_coastal else 0.42,
        uv_scale=0.65, triplanar=True,
        rough_bias=0.02, metallic_override=0.86, bump_strength=0.30,
    )
    mats["mk_steel_dark"] = pbr.get_layered_material(
        f"{pfx}_steel_dark", "brushed_titanium",
        tint=(0.10, 0.12, 0.15), climate="none", climate_amount=0.0,
        wealth=0.78, wear=0.26, uv_scale=0.70, triplanar=True,
        rough_bias=0.06, metallic_override=0.82, bump_strength=0.24,
    )
    mats["mk_upholstery"] = pbr.get_layered_material(
        f"{pfx}_upholstery", "canvas_tarp",
        tint=(0.30, 0.36, 0.40) if is_coastal else (0.58, 0.34, 0.20),
        climate="none", climate_amount=0.0,
        wealth=0.80, wear=0.22, uv_scale=1.65, triplanar=True,
        rough_bias=0.16, metallic_override=0.0, bump_strength=0.56,
    )
    mats["mkf_canvas_tarp"] = pbr.get_layered_material(
        f"{pfx}_canvas_tarp", "canvas_tarp",
        tint=(0.86, 0.88, 0.89) if is_coastal else (0.78, 0.40, 0.19),
        climate=clim, climate_amount=camt * 0.15,
        wealth=0.76, wear=0.30, uv_scale=0.95, triplanar=True,
        rough_bias=0.14, metallic_override=0.0, bump_strength=0.58,
    )
    mats["mkf_canvas_cream"] = pbr.get_layered_material(
        f"{pfx}_canvas_cream", "canvas_tarp",
        tint=(0.94, 0.94, 0.92) if is_coastal else (0.90, 0.83, 0.70),
        climate="none", climate_amount=0.0,
        wealth=0.84, wear=0.22, uv_scale=1.05, triplanar=True,
        rough_bias=0.14, metallic_override=0.0, bump_strength=0.50,
    )
    mats["mkf_solar_cell"] = pbr.get_layered_material(
        f"{pfx}_solar_cell", "brushed_titanium",
        tint=(0.03, 0.11, 0.34), climate="none", climate_amount=0.0,
        wealth=0.95, wear=0.10, uv_scale=1.35, triplanar=True,
        rough_bias=-0.30, metallic_override=0.52, bump_strength=0.12,
    )

    em_mult = 2.15 if twilight else 1.0
    mats["mk_emissive_amber"] = pbr.get_emissive_material(f"{pfx}_amber", (1.00, 0.58, 0.16), strength=7.5 * em_mult)
    mats["mk_emissive_warm"] = pbr.get_emissive_material(f"{pfx}_warm", (1.00, 0.82, 0.52), strength=6.8 * em_mult)
    mats["mk_emissive_cyan"] = pbr.get_emissive_material(f"{pfx}_cyan", (0.12, 0.92, 1.00), strength=8.2 * em_mult)
    mats["mk_emissive_red"] = pbr.get_emissive_material(f"{pfx}_red", (1.00, 0.16, 0.08), strength=9.0 * em_mult)
    mats["mkf_emissive_green"] = pbr.get_emissive_material(f"{pfx}_green", (0.28, 0.98, 0.52), strength=6.5 * em_mult)

    # Crisp 2K UI & Signage atlas decals (ZERO blank white emissive rectangles!)
    mats["mk_ui_screen"] = mk._make_atlas_material(
        f"{pfx}_ui_atlas", mk.UI_ATLAS_PATH,
        emission_strength=3.8 if not twilight else 5.8, roughness=0.12, base_mult=0.24,
    )
    mats["mk_signage_plate"] = mk._make_atlas_material(
        f"{pfx}_sign_atlas", mk.SIGNAGE_ATLAS_PATH,
        emission_strength=2.2 if not twilight else 4.8, roughness=0.24, base_mult=0.52,
    )

    # 14 Homestead v3 Extra Slots
    mats["hs3_shell_pearl"] = shell_pearl
    mats["hs3_shell_slate"] = shell_slate
    mats["hs3_shell_adobe_comp"] = shell_adobe_comp
    mats["hs3_titanium_satin"] = titanium_satin
    mats["hs3_gunmetal_forged"] = gunmetal_forged
    mats["hs3_accent_livery"] = accent_livery
    mats["hs3_accent_teal"] = accent_teal
    mats["hs3_warm_timber_trim"] = warm_timber_trim
    mats["hs3_pad_surface"] = pbr.make_scifi_pad_material(
        f"{pfx}_pad_deck", climate=clim, wealth=0.78 if is_coastal else 0.56,
    )
    # Wave 6D: legacy glass keys kept 100% opaque for dict safety — never emitted by Wave 6D builders!
    mats["hs3_glass_visor"] = pbr.get_layered_material(
        f"{pfx}_glass_visor_opaque", "brushed_titanium",
        tint=(0.08, 0.12, 0.16), climate="none", climate_amount=0.0,
        wealth=0.72, wear=0.30, uv_scale=0.65, triplanar=True,
        rough_bias=-0.12, metallic_override=0.65, bump_strength=0.18,
    )
    mats["hs3_glass_clear"] = pbr.get_layered_material(
        f"{pfx}_glass_clear_opaque", "brushed_titanium",
        tint=(0.14, 0.18, 0.22), climate="none", climate_amount=0.0,
        wealth=0.72, wear=0.30, uv_scale=0.65, triplanar=True,
        rough_bias=-0.10, metallic_override=0.62, bump_strength=0.18,
    )
    mats["hs3_window_glow_warm"] = _make_inhabited_window_mat(
        f"{pfx}_win_warm",
        (1.00, 0.44, 0.08) if twilight else (0.95, 0.52, 0.14),
        (1.00, 0.76, 0.30) if twilight else (1.00, 0.84, 0.46),
        strength=2.6 if not twilight else 11.5,
    )
    mats["hs3_window_glow_hydro"] = _make_inhabited_window_mat(
        f"{pfx}_win_hydro",
        (0.36, 0.94, 0.48), (0.86, 1.00, 0.72),
        strength=3.4 if not twilight else 6.8,
    )
    mats["hs3_emissive_hydro_cyan"] = pbr.get_emissive_material(
        f"{pfx}_hydro_cyan", (0.08, 0.92, 1.00), strength=9.5 if not twilight else 16.5,
    )
    return mats


# ---------------------------------------------------------------------------
# HomesteadV3Builder (52 Unified Slots + Lofted Shells + Geodesic + Pad UVs)
# ---------------------------------------------------------------------------
def _superellipse_ring(
    rx: float,
    ry: float,
    z: float,
    segs: int = 32,
    power: float = 2.6,
    y_offset: float = 0.0,
    x_offset: float = 0.0,
) -> list[Vector]:
    """Generates a smooth chamfered/superelliptical horizontal cross-section ring."""
    pts: list[Vector] = []
    exp = 2.0 / max(1.0, power)
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        x = math.copysign(abs(ca) ** exp, ca) * rx + x_offset
        y = math.copysign(abs(sa) ** exp, sa) * ry + y_offset
        pts.append(Vector((x, y, z)))
    return pts


def _arch_section_ring(
    x: float,
    half_w: float,
    z_floor: float,
    z_crown: float,
    segs: int = 24,
    shoulder_pow: float = 2.8,
    bottom_taper: float = 0.92,
) -> list[Vector]:
    """Generates a unified closed rounded-carapace cross-section in YZ at station X."""
    pts: list[Vector] = []
    mid_z = 0.5 * (z_floor + z_crown)
    half_h = 0.5 * (z_crown - z_floor)
    exp = 2.0 / max(1.2, shoulder_pow)
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        # Taper slightly inward below mid-height for a grounded aerospace hull silhouette
        taper = 1.0 if sa >= 0.0 else (bottom_taper + (1.0 - bottom_taper) * (1.0 + sa))
        y = math.copysign(abs(ca) ** exp, ca) * half_w * taper
        z = mid_z + math.copysign(abs(sa) ** exp, sa) * half_h
        pts.append(Vector((x, y, z)))
    return pts


class HomesteadV3Builder(mkf.FrontierMicroBuilder):
    """High-craft sculptural sci-fi architectural builder with 52 material slots,
    custom bevel/SubD buckets, exact UV atlas decals, geodesic domes, and 0..1 pad decks.
    """

    def __init__(self, name: str):
        super().__init__(name)
        self.uv_polys: list[tuple[list[tuple[float, float, float]], str, list[tuple[float, float]]]] = []

    def _tag(self, faces, mat: str) -> None:
        idx = HS3_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def pad_octagon_deck(
        self,
        center: tuple[float, float, float],
        radius: float,
        mat: str = "hs3_pad_surface",
        uv_span: float | None = None,
    ) -> None:
        """Emits an octagonal landing pad top deck with exact 0..1 planar UVs for scifi_pad_markings.png."""
        cx, cy, cz = center
        span = (radius * 2.0) if uv_span is None else float(uv_span)
        pts: list[tuple[float, float, float]] = []
        uvs: list[tuple[float, float]] = []
        for i in range(8):
            a = math.radians(22.5 + i * 45.0)
            lx = math.cos(a) * radius
            ly = math.sin(a) * radius
            p_world = self.xform @ Vector((cx + lx, cy + ly, cz))
            pts.append(tuple(p_world))
            uvs.append((0.5 + lx / span, 0.5 + ly / span))
        self.uv_polys.append((pts, mat, uvs))

    def airfoil_pylon(
        self,
        p_top: tuple[float, float, float],
        p_bot: tuple[float, float, float],
        chord_top: float = 1.6,
        thick_top: float = 0.65,
        chord_bot: float = 2.2,
        thick_bot: float = 0.90,
        segs: int = 20,
        stations: int = 8,
        yaw_rad: float = 0.0,
        mat: str = "hs3_titanium_satin",
    ) -> None:
        """Lofts a streamlined tapered airfoil-section titanium tide-pylon or strut between p_top and p_bot."""
        vt, vb = Vector(p_top), Vector(p_bot)
        rings: list[list[Vector]] = []
        cy, sy = math.cos(yaw_rad), math.sin(yaw_rad)
        for s in range(stations + 1):
            t = s / stations
            c = vb.lerp(vt, t)
            # Slight graceful hydro-flare near waterline / base
            flare = 1.0 + 0.14 * ((1.0 - t) ** 2.2)
            ch = (chord_bot + (chord_top - chord_bot) * t) * flare * 0.5
            th = (thick_bot + (thick_top - thick_bot) * t) * flare * 0.5
            ring: list[Vector] = []
            for i in range(segs):
                a = 2.0 * math.pi * i / segs
                # Teardrop/lens airfoil section (chord along local Y, thickness along local X)
                ly = math.cos(a) * ch
                lx = math.sin(a) * th * (0.85 + 0.15 * math.cos(a))
                wx = lx * cy - ly * sy
                wy = lx * sy + ly * cy
                ring.append(Vector((c.x + wx, c.y + wy, c.z)))
            rings.append(ring)
        self.loft_rings(rings, mat=mat, bucket="hull_subd", cap_start=True, cap_end=True)

    def hydraulic_stilt_leg(
        self,
        hip: tuple[float, float, float],
        foot: tuple[float, float, float],
        sink_depth: float = 1.6,
        leg_mat: str = "hs3_titanium_satin",
        joint_mat: str = "hs3_gunmetal_forged",
    ) -> None:
        """Articulated heavy frontier hydraulic terrain-leveling stilt leg w/ piston, knee clevis & deep anchor skirt."""
        vh = Vector(hip)
        vf = Vector(foot)
        knee = vh.lerp(vf, 0.44) + Vector(((vf.x - vh.x) * 0.18, (vf.y - vh.y) * 0.18, 0.12))

        # Heavy upper hip housing & bolted shoulder fairing
        self.chamfer_box(tuple(vh), (0.82, 0.82, 0.54), cut=0.14, mat=joint_mat, bucket="macro_rib")
        # Upper twin structural leg spars
        side = Vector((-(vf.y - vh.y), vf.x - vh.x, 0.0))
        if side.length < 1e-4:
            side = Vector((1.0, 0.0, 0.0))
        side.normalize()
        for sg in (-0.18, 0.18):
            off = side * sg
            self.beam(tuple(vh + off), tuple(knee + off), 0.18, 0.20, leg_mat, bucket="mech")
        # Hydraulic main cylinder barrel + bright chrome piston rod parallel to leg
        p_cyl_top = vh + Vector((0.0, 0.0, -0.15))
        p_cyl_mid = p_cyl_top.lerp(vf, 0.55)
        self.tube(tuple(p_cyl_top), tuple(p_cyl_mid), 0.13, joint_mat, segs=16, bucket="smooth")
        self.tube(tuple(p_cyl_mid), tuple(vf + Vector((0.0, 0.0, 0.25))), 0.075, "mk_chrome", segs=16, bucket="smooth")
        # Knee clevis drum & hydraulic fluid hose
        self.cylinder(tuple(knee), 0.22, 0.52, joint_mat, segs=16, bucket="mech",
                      rot=(0.0, math.pi * 0.5, math.atan2(side.y, side.x)))
        self.beam(tuple(knee), tuple(vf + Vector((0.0, 0.0, 0.22))), 0.28, 0.28, leg_mat, bucket="macro_rib")
        self.bezier_hose(
            tuple(vh + side * 0.28),
            tuple(vh + side * 0.42 + Vector((0.0, 0.0, -0.45))),
            tuple(knee + side * 0.36 + Vector((0.0, 0.0, -0.35))),
            tuple(vf + side * 0.16 + Vector((0.0, 0.0, 0.35))),
            radius=0.028, segs=14, ring_segs=8, mat="mk_steel_dark", clamp_mat="mk_chrome", n_clamps=2,
        )
        # Wide octagonal terrain footpad at Z = vf.z + deep telescoping rock-anchor sleeve to vf.z - sink_depth!
        self.cylinder((vf.x, vf.y, vf.z + 0.12), 0.72, 0.24, joint_mat, segs=8, bucket="macro_rib", r_top=0.52)
        self.cylinder((vf.x, vf.y, vf.z + 0.28), 0.44, 0.16, leg_mat, segs=8, bucket="mech", r_top=0.34)
        for bi in range(4):
            ba = bi * math.pi * 0.5 + math.pi * 0.25
            self.box((vf.x + math.cos(ba) * 0.48, vf.y + math.sin(ba) * 0.48, vf.z + 0.22),
                     (0.14, 0.14, 0.14), "hs3_accent_livery", bucket="fine", rot=(0.0, 0.0, ba))
        if sink_depth > 0.05:
            # Ground-anchoring telescopic caisson skirt so sloped terrain NEVER causes floating pads!
            self.cylinder(
                (vf.x, vf.y, vf.z - sink_depth * 0.5), 0.56, sink_depth,
                "hs3_shell_slate", segs=8, bucket="mech", r_top=0.66,
            )

    def geodesic_hemisphere(
        self,
        center: tuple[float, float, float],
        radius: float,
        z_cut_frac: float = 0.0,
        subdivisions: int = 2,
        strut_r: float = 0.068,
        strut_mat: str = "hs3_titanium_satin",
        hub_mat: str = "hs3_gunmetal_forged",
        glass_mat: str | None = None,
    ) -> None:
        """True icosahedral geodesic dome with beveled titanium struts & vertex hub medallions (ZERO glass by default!)."""
        bm_ico = bmesh.new()
        bmesh.ops.create_icosphere(bm_ico, subdivisions=subdivisions, radius=radius)
        cx, cy, cz = center
        z_min = -radius * z_cut_frac - 0.05

        kept_faces = [f for f in bm_ico.faces if f.calc_center_median().z >= z_min]
        # Project boundary verts slightly below z_cut onto z_cut plane cleanly
        for v in bm_ico.verts:
            if v.co.z < -radius * z_cut_frac:
                # Pull rim verts cleanly onto base ring
                xy = Vector((v.co.x, v.co.y))
                r_xy = xy.length
                r_ring = radius * math.sqrt(max(0.05, 1.0 - z_cut_frac * z_cut_frac))
                if r_xy > 1e-4:
                    xy = xy * (r_ring / r_xy)
                v.co = Vector((xy.x, xy.y, -radius * z_cut_frac))

        # 1. Collect unique geodesic edges & vertices (emit glass facets ONLY if explicitly non-None)
        v_used = set()
        e_used = set()
        g_faces = []
        bm_g = self._bm("raw") if glass_mat else None
        for f in kept_faces:
            pts = []
            for v in f.verts:
                v_used.add(v)
                if bm_g is not None:
                    p = v.co * 0.992 + Vector((cx, cy, cz))
                    pts.append(bm_g.verts.new(self.xform @ p))
            for e in f.edges:
                e_used.add(e)
            if bm_g is not None:
                try:
                    g_faces.append(bm_g.faces.new(pts))
                except ValueError:
                    pass
        if glass_mat and g_faces:
            self._tag(g_faces, glass_mat)

        # 2. Emit structural geodesic titanium struts along every unique edge
        for e in e_used:
            p0 = e.verts[0].co + Vector((cx, cy, cz))
            p1 = e.verts[1].co + Vector((cx, cy, cz))
            if (p1 - p0).length > 0.08:
                self.tube(tuple(p0), tuple(p1), strut_r, strut_mat, segs=12, bucket="smooth")

        # 3. Emit machined hub-node medallions & clamp rings at every geodesic vertex
        for v in v_used:
            p = v.co + Vector((cx, cy, cz))
            self.sphere(tuple(p), strut_r * 1.62, hub_mat, u_segs=14, v_segs=10, bucket="smooth")

        bm_ico.free()

    def foliage_cluster(
        self,
        center: tuple[float, float, float],
        radius: float = 0.55,
        n_leaves: int = 16,
        seed: int = 1,
        leaf_len: float = 0.34,
        leaf_w: float = 0.14,
    ) -> None:
        """Lush rosette of true 3D curved botanical leaves (ZERO green spheres or blobs!)."""
        cx, cy, cz = center
        for i in range(n_leaves):
            a = (i / n_leaves) * 2.0 * math.pi + seed * 1.37 + math.sin(i * 2.1 + seed) * 0.22
            ring = 0.18 + 0.52 * ((i % 3) / 2.0)
            elev = 0.25 + 0.55 * (1.0 - (i % 3) / 2.6)
            ox = cx + math.cos(a) * radius * ring * 0.45
            oy = cy + math.sin(a) * radius * ring * 0.45
            oz = cz + 0.04 * (i % 3)
            dx = math.cos(a)
            dy = math.sin(a)
            dz = elev
            mat = "mkf_foliage_lush" if (i % 3 != 0) else "mkf_foliage_accent"
            self.sculpted_leaf(
                (ox, oy, oz), (dx, dy, dz),
                length=leaf_len * (0.78 + 0.36 * ((i * 7 + seed) % 5) / 4.0),
                width=leaf_w * (0.82 + 0.30 * ((i * 5 + seed) % 4) / 3.0),
                arch=0.075, fold_v=0.022, roll_rad=math.sin(i * 1.7 + seed) * 0.32,
                mat=mat, segs_len=4,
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

        for slot_name in HS3_SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg, subd_lvl = HS3_BUCKETS[bucket]
        if subd_lvl > 0:
            sub = obj.modifiers.new("Subsurf", "SUBSURF")
            sub.levels = subd_lvl
            sub.render_levels = subd_lvl
            sub.subdivision_type = "CATMULL_CLARK"
        elif b_width > 0.0 and b_segs > 0:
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

        if bucket not in ("raw", "smooth", "subd1", "subd2", "hull_subd", "hull_subd2"):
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
        if not self.atlas_quads and not self.uv_polys:
            return None
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.verify()
        for pts, mat, (u0, v0, u1, v1) in self.atlas_quads:
            vs = [bm.verts.new(Vector(p)) for p in pts]
            try:
                f = bm.faces.new(vs)
                f.material_index = HS3_SLOT_IDX[mat]
                for lp, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        for pts, mat, uvs in self.uv_polys:
            vs = [bm.verts.new(Vector(p)) for p in pts]
            try:
                f = bm.faces.new(vs)
                f.material_index = HS3_SLOT_IDX[mat]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_uvexact")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in HS3_SLOTS:
            mesh.materials.append(theme_mats[slot_name])
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def finish(self, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
        """Joins all bevel/SubD buckets & exact-UV quads/pads into one cached Mesh datablock."""
        bucket_objs: list[bpy.types.Object] = []
        for bucket in sorted(self.buckets.keys()):
            bm = self.buckets[bucket]
            if len(bm.verts) == 0:
                bm.free()
                continue
            bucket_objs.append(self._build_bucket_obj(bucket, bm, theme_mats))
        self.buckets.clear()

        uv_obj = self._build_atlas_obj(theme_mats)
        if uv_obj is not None:
            bucket_objs.append(uv_obj)

        if not bucket_objs:
            raise RuntimeError(f"HomesteadV3Builder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()

        joined = bpy.context.view_layer.objects.active
        mesh = joined.data

        # Resolve each surviving mesh.materials entry back to its canonical HS3 slot key by pointer/name
        # (immune to Blender `join()` material-slot deduplication!)
        mat_to_slot: dict[int, str] = {}
        for sk in HS3_SLOTS:
            m = theme_mats[sk]
            if m.as_pointer() not in mat_to_slot:
                mat_to_slot[m.as_pointer()] = sk

        orig_mats = list(mesh.materials)
        orig_mat_indices = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", orig_mat_indices)
        used_indices = sorted(set(orig_mat_indices))
        remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
        slot_keys = [
            mat_to_slot.get(orig_mats[i].as_pointer(), HS3_SLOTS[i]) if (i < len(orig_mats) and orig_mats[i] is not None)
            else HS3_SLOTS[min(i, len(HS3_SLOTS) - 1)]
            for i in used_indices
        ]

        # Blender 5.2.1 rule: ALWAYS save & remap polygon material_index before materials.clear()!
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
# MODULE 1: `hs3_drop_hab_monolith_12m`
# Sweeping curved chamfered off-white composite planetary drop-hab on 4 hydraulic stilts
# ===========================================================================
def build_hs3_drop_hab_monolith_12m(b: HomesteadV3Builder) -> None:
    """12m x 8m x 5.2m unified monolithic curved planetary drop-habitat shell on 4 hydraulic legs."""
    # 1. Unified double-curved chamfered outer carapace (lofted smoothly along X = -6.0..+6.0m)
    x_stations = [
        (-6.05, 0.72, 1.85, 4.42),
        (-5.55, 0.90, 1.52, 4.92),
        (-4.40, 0.98, 1.38, 5.18),
        (-2.20, 1.00, 1.35, 5.25),
        ( 0.00, 1.00, 1.35, 5.26),
        ( 2.20, 1.00, 1.35, 5.25),
        ( 4.40, 0.98, 1.38, 5.18),
        ( 5.55, 0.90, 1.52, 4.92),
        ( 6.05, 0.72, 1.85, 4.42),
    ]
    hull_rings = [
        _arch_section_ring(xs, 4.05 * wsc, zf, zc, segs=36, shoulder_pow=2.9, bottom_taper=0.88)
        for xs, wsc, zf, zc in x_stations
    ]
    b.loft_rings(hull_rings, mat="hs3_shell_pearl", bucket="hull_subd2", cap_start=True, cap_end=True)

    # 2. Sleek recessed dark-slate aerodynamic belly chassis & under-hull utility bay
    belly_rings = [
        _arch_section_ring(xs, 3.68 * wsc, zf - 0.14, zf + 0.58, segs=28, shoulder_pow=2.6, bottom_taper=0.82)
        for xs, wsc, zf, _ in x_stations[1:-1]
    ]
    b.loft_rings(belly_rings, mat="hs3_shell_slate", bucket="hull_subd", cap_start=True, cap_end=True)

    # 3. Three flush sculptural titanium external pressure-hull exo-ribs wrapping the carapace
    for rx in (-3.65, 0.0, 3.65):
        rib_r = [
            _arch_section_ring(rx - 0.18, 4.16, 1.34, 5.36, segs=36, shoulder_pow=2.9, bottom_taper=0.89),
            _arch_section_ring(rx + 0.18, 4.16, 1.34, 5.36, segs=36, shoulder_pow=2.9, bottom_taper=0.89),
        ]
        b.loft_rings(rib_r, mat="hs3_titanium_satin", bucket="hull_subd", cap_start=False, cap_end=False)
        # Subtle painted frontier/coastal livery stripe inlaid beside the ribs
        for sx in (-0.23, 0.23):
            b.box((rx + sx, -3.96, 4.55), (0.08, 0.12, 0.24), "hs3_accent_livery", bucket="fine")
            b.box((rx + sx, +3.96, 4.55), (0.08, 0.12, 0.24), "hs3_accent_livery", bucket="fine")

    # Continuous horizontal painted composite livery band wrapping sides
    for sy in (-1.0, 1.0):
        b.chamfer_box((0.0, sy * 4.02, 2.02), (9.4, 0.12, 0.24), cut=0.04, mat="hs3_accent_livery", bucket="plate")

    # 4. Recessed dark curved panoramic observation visor pod along front (-Y) facade
    # Deep chamfered visor shroud frame + warm sunlit louver brow
    b.chamfer_box((0.0, -3.95, 3.38), (6.40, 0.72, 1.72), cut=0.28, mat="hs3_gunmetal_forged", bucket="macro_rib", axis="Y")
    b.chamfer_box((0.0, -4.18, 4.22), (6.65, 0.88, 0.22), cut=0.08, mat="hs3_shell_pearl", bucket="macro_hull",
                  rot=(math.radians(8.0), 0.0, 0.0))
    # Recessed shuttered frontier viewport bay along front (-Y) facade (ZERO glass — warm hearth glow + storm louvers!)
    n_vp = 12
    for i in range(n_vp):
        t0, t1 = i / n_vp, (i + 1) / n_vp
        a0 = math.radians(-26.0 + 52.0 * t0)
        a1 = math.radians(-26.0 + 52.0 * t1)
        am = 0.5 * (a0 + a1)
        rad = 6.2
        y_off = -3.82 + rad
        xm = math.sin(am) * rad
        ym = y_off - math.cos(am) * rad
        seg_w = rad * (a1 - a0) * 1.04
        # Recessed inhabited warm glowing interior backing (0.34m behind frame -> real window depth, ZERO translucent glass!)
        b.box((xm, ym + 0.16, 3.36), (seg_w * 0.96, 0.04, 1.24), "hs3_window_glow_warm", bucket="raw", rot=(0.0, 0.0, am))
        # Upper sun-baffle shutter lip along curved visor brow
        b.box((xm, ym - 0.14, 3.92), (seg_w * 0.98, 0.14, 0.08), "hs3_titanium_satin", bucket="mech", rot=(0.0, 0.0, am))
    # Clean slim structural titanium mullions dividing the panoramic visor into 3 wide bays
    for mx in (-1.92, 1.92):
        b.chamfer_box((mx, -4.08, 3.36), (0.14, 0.32, 1.44), cut=0.03, mat="hs3_titanium_satin", bucket="mech")

    # Rear (+Y) smaller horizontal recessed shuttered viewport strip (ZERO glass!)
    b.chamfer_box((0.0, 3.96, 3.45), (4.60, 0.52, 1.10), cut=0.18, mat="hs3_gunmetal_forged", bucket="macro_rib", axis="Y")
    b.box((0.0, 3.88, 3.45), (4.10, 0.04, 0.76), "hs3_window_glow_warm", bucket="raw")
    t3.add_angled_louver_vent_grille(b, center=(0.0, 4.10, 3.74), width=4.15, height=0.28, depth=0.08, blade_count=4, rot=(0.0, 0.0, math.pi), palette=HS3_TIER3_PALETTE)

    # 5. Bolted pressurized curved airlock vestibule on +X end (dockable w/ link tunnels or exterior steps!)
    vest_rings = [
        _arch_section_ring(5.75, 1.75, 1.42, 4.22, segs=24, shoulder_pow=2.4, bottom_taper=0.94),
        _arch_section_ring(6.85, 1.62, 1.44, 4.08, segs=24, shoulder_pow=2.4, bottom_taper=0.94),
        _arch_section_ring(7.15, 1.54, 1.48, 3.98, segs=24, shoulder_pow=2.4, bottom_taper=0.94),
    ]
    b.loft_rings(vest_rings, mat="hs3_titanium_satin", bucket="smooth", cap_start=True, cap_end=True)
    # Recessed heavy pressure hatch bulkhead & rotary locking wheel
    b.chamfer_box((7.12, 0.0, 2.72), (0.28, 2.15, 2.28), cut=0.22, mat="hs3_gunmetal_forged", bucket="macro_rib", axis="X")
    b.chamfer_box((7.22, 0.0, 2.72), (0.14, 1.62, 1.98), cut=0.18, mat="hs3_shell_pearl", bucket="plate", axis="X")
    b.ring((7.32, 0.0, 2.78), 0.34, 0.24, 0.08, "hs3_accent_livery", segs=18, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((7.32, 0.0, 2.78), 0.11, 0.14, "mk_chrome", segs=14, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    for sa in range(4):
        ang = sa * math.pi * 0.5 + math.pi * 0.25
        b.box((7.32, math.cos(ang) * 0.18, 2.78 + math.sin(ang) * 0.18), (0.04, 0.24, 0.045),
              "hs3_gunmetal_forged", bucket="fine", rot=(ang, 0.0, 0.0))
    # Pressurized signage plate & airlock status UI keypad on the vestibule
    b.atlas_quad((7.20, 0.0, 3.92), 1.38, 0.36, atlas="signage", region="airlock_pressurized", facing="+X")
    b.chamfer_box((7.20, -1.26, 2.66), (0.14, 0.42, 0.56), cut=0.03, mat="hs3_gunmetal_forged", bucket="mech")
    b.atlas_quad((7.28, -1.26, 2.70), 0.32, 0.40, atlas="ui", region="airlock_status", facing="+X")
    # Small canopy porch light above airlock hatch
    b.box((7.32, 0.0, 3.68), (0.18, 0.92, 0.06), "mk_emissive_warm", bucket="raw")
    # Exterior entry landing platform & stepped titanium boarding stairs down to Z=0.0!
    b.chamfer_box((7.92, 0.0, 1.38), (1.42, 2.24, 0.16), cut=0.10, mat="hs3_titanium_satin", bucket="plate")
    for st in range(6):
        sz = 1.24 - st * 0.22
        sx = 8.70 + st * 0.34
        b.box((sx, 0.0, sz), (0.32, 1.80, 0.08), "hs3_titanium_satin", bucket="mech")
    # Stair side stringers & sleek handrails
    for sy in (-0.94, 0.94):
        b.beam((8.45, sy, 1.32), (10.55, sy, 0.05), 0.09, 0.16, "hs3_gunmetal_forged", bucket="mech")
        b.beam((8.45, sy, 2.26), (10.55, sy, 0.98), 0.045, 0.045, "hs3_titanium_satin", bucket="smooth")
        b.tube((8.45, sy, 1.38), (8.45, sy, 2.28), 0.032, "hs3_gunmetal_forged", segs=10)
        b.tube((10.55, sy, 0.05), (10.55, sy, 0.98), 0.032, "hs3_gunmetal_forged", segs=10)
        b.cylinder((10.55, sy, -0.55), 0.12, 1.20, "hs3_shell_slate", segs=8, bucket="mech")

    # Matching closed docking collar on -X end for clean modular chaining
    b.cylinder((-6.02, 0.0, 2.86), 1.32, 0.48, "hs3_titanium_satin", segs=16, bucket="macro_rib",
               rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((-6.24, 0.0, 2.86), 1.06, 0.14, "hs3_gunmetal_forged", segs=16, bucket="plate",
               rot=(0.0, math.pi * 0.5, 0.0))

    # 6. Rooftop low-profile cooling-fin bank, atmospheric scrubber & sleek comms radome
    b.chamfer_box((0.0, 0.40, 5.40), (6.60, 2.85, 0.34), cut=0.22, mat="hs3_shell_slate", bucket="macro_hull")
    for fi in range(14):
        fx = -2.65 + fi * 0.34
        b.box((fx, 0.40, 5.72), (0.055, 2.20, 0.36), "hs3_titanium_satin", bucket="fine")
    # Pressurized coolant header pipes running from fins into hull roof
    for py in (-0.82, 1.62):
        b.tube((-2.85, py, 5.56), (2.45, py, 5.56), 0.08, "mkf_brass_copper", segs=12)
    # Sleek aerodynamic teardrop comms radome at +X roof shoulder
    rad_rings = [
        _superellipse_ring(0.95, 0.72, 5.26, segs=20, power=2.2, x_offset=3.15, y_offset=0.55),
        _superellipse_ring(0.86, 0.64, 5.62, segs=20, power=2.2, x_offset=3.15, y_offset=0.55),
        _superellipse_ring(0.56, 0.42, 5.95, segs=20, power=2.2, x_offset=3.15, y_offset=0.55),
        _superellipse_ring(0.18, 0.14, 6.08, segs=20, power=2.2, x_offset=3.15, y_offset=0.55),
    ]
    b.loft_rings(rad_rings, mat="hs3_shell_pearl", bucket="smooth", cap_start=True, cap_end=True)
    # Rooftop corner amber navigation marker beacons
    for bx in (-4.85, 4.85):
        for by in (-2.45, 2.45):
            b.cylinder((bx, by, 5.18), 0.08, 0.14, "hs3_gunmetal_forged", segs=10, bucket="fine")
            b.sphere((bx, by, 5.28), 0.055, "mk_emissive_amber", u_segs=10, v_segs=8, bucket="raw")

    # 7. Four splayed heavy articulated hydraulic terrain-leveling stilts (Z = 1.55 -> 0.0 + deep anchor to -1.6m)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.hydraulic_stilt_leg(
                (sx * 4.15, sy * 2.95, 1.62),
                (sx * 5.05, sy * 3.85, 0.0),
                sink_depth=1.8,
            )
            t3.add_machined_anchor_flange(b, center=(sx * 5.05, sy * 3.85, 0.28), outer_r=0.42, inner_r=0.22, height=0.09, palette=HS3_TIER3_PALETTE)

    # Wave 6D Tier-3 Lived-In Frontier Homestead Patched Cladding, Moisture Plumbing, Porch Awning & Airlock Detailing
    t3.add_corrugated_ribbed_sheet_panel(b, center=(-2.25, -3.96, 2.52), width=2.20, height=0.88, depth=0.05, ribs=9, palette=HS3_TIER3_PALETTE)
    t3.add_corrugated_ribbed_sheet_panel(b, center=(+2.25, +3.96, 2.52), width=2.20, height=0.88, depth=0.05, ribs=9, rot=(0.0, 0.0, math.pi), palette=HS3_TIER3_PALETTE)
    t3.add_corrugated_ribbed_sheet_panel(b, center=(-1.85, -0.65, 5.38), width=2.40, height=1.20, depth=0.05, ribs=9, rot=(math.pi * 0.5, 0.0, 0.0), palette=HS3_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(-5.35, -2.55, 2.25), pipe_r=0.068, bend_r=0.20, palette=HS3_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(-5.35, -2.55, 1.65), radius=0.16, stem_h=0.14, rot=(0.0, math.pi * 0.5, 0.0), palette=HS3_TIER3_PALETTE)
    t3.add_braided_hose_loom(b, p0=(-5.35, -2.55, 2.05), p1=(-5.15, -2.85, 1.45), p2=(-4.65, -2.95, 1.15), p3=(-4.15, -2.95, 1.48), radius=0.024, strands=2, palette=HS3_TIER3_PALETTE)
    t3.add_compression_latch_handle(b, center=(7.29, +0.46, 2.68), width=0.18, height=0.24, depth=0.042, rot=(0.0, 0.0, math.pi * 0.5), palette=HS3_TIER3_PALETTE)
    t3.add_keypad_access_terminal(b, center=(7.24, -1.26, 2.15), width=0.20, height=0.28, depth=0.05, rot=(0.0, 0.0, math.pi * 0.5), palette=HS3_TIER3_PALETTE)
    for sy in (-0.92, +0.92):
        t3.add_awning_tension_strut_and_grommet(b, p_wall=(7.15, sy, 3.85), p_edge=(8.45, sy, 3.45), strut_r=0.022, palette=HS3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(-3.85, +3.96, 2.65), width=0.34, height=0.26, depth=0.10, rot=(0.0, 0.0, math.pi), palette=HS3_TIER3_PALETTE)


# ===========================================================================
# MODULE 2: `hs3_geodesic_agri_dome_14m`
# 14m glass-and-titanium pressurized hydroponic bio-dome w/ internal 3D glowing crops
# ===========================================================================
def build_hs3_geodesic_agri_dome_14m(b: HomesteadV3Builder) -> None:
    """14m-diameter sleek faceted glass-and-titanium bio-dome on battered composite plinth w/ 3D crops."""
    R = 7.0
    plinth_h = 1.75

    # 1. Battered monolithic 12-sided composite/adobe foundation plinth (extends to Z=-1.8m for sloped mesas!)
    plinth_rings = [
        _superellipse_ring(R + 1.15, R + 1.15, -1.80, segs=32, power=2.0),
        _superellipse_ring(R + 0.88, R + 0.88,  0.00, segs=32, power=2.0),
        _superellipse_ring(R + 0.42, R + 0.42,  1.45, segs=32, power=2.0),
        _superellipse_ring(R + 0.24, R + 0.24,  plinth_h, segs=32, power=2.0),
    ]
    b.loft_rings(plinth_rings, mat="hs3_shell_adobe_comp", bucket="hull_subd2", cap_start=True, cap_end=True)

    # Heavy chamfered titanium collar ring crowning the plinth
    b.ring((0.0, 0.0, plinth_h + 0.14), R + 0.34, R - 0.18, 0.30, "hs3_titanium_satin", segs=36, bucket="macro_rib")
    b.ring((0.0, 0.0, plinth_h + 0.32), R + 0.14, R - 0.08, 0.12, "hs3_accent_livery", segs=36, bucket="mech")

    # 8 Radial structural buttress ribs & external nutrient/water tanks around plinth perimeter
    for i in range(8):
        a = i * math.pi * 0.25 + math.pi * 0.125
        ca, sa = math.cos(a), math.sin(a)
        b.box((ca * (R + 0.56), sa * (R + 0.56), 0.90), (0.42, 0.72, 1.72),
              "hs3_titanium_satin", bucket="macro_rib", rot=(0.0, 0.0, a + math.pi * 0.5))
        if i in (1, 3, 5):
            # External pressurized liquid-nutrient & CO2 feed drums
            tx, ty = ca * (R + 0.96), sa * (R + 0.96)
            b.cylinder((tx, ty, 0.85), 0.46, 1.50, "hs3_shell_pearl", segs=16, bucket="smooth")
            b.sphere((tx, ty, 1.60), 0.46, "hs3_shell_pearl", u_segs=14, v_segs=8, bucket="smooth")
            b.ring((tx, ty, 0.65), 0.49, 0.45, 0.08, "hs3_accent_teal", segs=16, bucket="fine")
            b.tube((tx, ty, 1.55), (ca * (R + 0.15), sa * (R + 0.15), 1.55), 0.065, "mkf_brass_copper", segs=10)

    # 2. Open-ribbed faceted geodesic titanium bio-dome canopy (R=6.95m, Z=1.75..8.4m — ZERO glass!)
    b.geodesic_hemisphere(
        center=(0.0, 0.0, plinth_h + 0.10),
        radius=R - 0.05,
        z_cut_frac=0.02,
        subdivisions=2,
        strut_r=0.072,
        strut_mat="hs3_titanium_satin",
        hub_mat="hs3_gunmetal_forged",
        glass_mat=None,
    )

    # Crown atmospheric thermal-vent turret at apex of dome
    apex_z = plinth_h + R + 0.02
    b.cylinder((0.0, 0.0, apex_z), 1.38, 0.42, "hs3_shell_slate", segs=16, bucket="macro_rib", r_top=1.12)
    b.ring((0.0, 0.0, apex_z + 0.24), 1.18, 0.84, 0.14, "hs3_titanium_satin", segs=16, bucket="mech")
    b.cylinder((0.0, 0.0, apex_z + 0.36), 0.82, 0.14, "hs3_window_glow_hydro", segs=16, bucket="raw")
    b.cylinder((0.0, 0.0, apex_z + 0.56), 1.24, 0.14, "hs3_shell_pearl", segs=16, bucket="plate", r_top=0.92)

    # 3. Glowing Cultivated Hydroponic Interior (visible right through clear dome glass!)
    # Clean central walkway deck floor inside dome
    b.cylinder((0.0, 0.0, plinth_h - 0.06), R - 0.16, 0.20, "hs3_shell_slate", segs=32, bucket="plate")

    # 3 Concentric terraced circular hydro-planter rings + dark soil + lush 3D curved botanical leaves!
    tiers = [
        (5.10, plinth_h + 0.34, 1.10, 18),
        (3.25, plinth_h + 0.72, 0.96, 13),
        (1.45, plinth_h + 1.12, 0.88, 8),
    ]
    for tidx, (rad, tz, width, n_clusters) in enumerate(tiers):
        # Ceramic planter trough ring + glowing rim accent
        b.ring((0.0, 0.0, tz), rad + width * 0.5, rad - width * 0.5, 0.52, "hs3_shell_pearl", segs=36, bucket="plate")
        b.ring((0.0, 0.0, tz + 0.24), rad + width * 0.44, rad - width * 0.44, 0.08, "mkf_soil_mulch", segs=36, bucket="raw")
        b.ring((0.0, 0.0, tz + 0.29), rad + width * 0.52, rad + width * 0.47, 0.05, "hs3_window_glow_hydro", segs=36, bucket="raw")
        for ci in range(n_clusters):
            ca = (ci / n_clusters) * 2.0 * math.pi + tidx * 0.45
            # Leave front walkway clear around -Y (-90 deg)
            if abs(((ca + math.pi * 0.5 + math.pi) % (2.0 * math.pi)) - math.pi) < 0.34:
                continue
            px = math.cos(ca) * rad
            py = math.sin(ca) * rad
            b.foliage_cluster((px, py, tz + 0.30), radius=0.68, n_leaves=18, seed=tidx * 31 + ci, leaf_len=0.52, leaf_w=0.20)

    # Central glowing aeroponic vertical crop column + overhead misting arch ribs w/ LED grow halos
    b.cylinder((0.0, 0.0, plinth_h + 2.45), 0.56, 4.80, "hs3_shell_pearl", segs=16, bucket="smooth")
    for hz in (2.6, 3.5, 4.4, 5.3, 6.2):
        b.ring((0.0, 0.0, hz), 0.76, 0.56, 0.10, "hs3_window_glow_hydro", segs=16, bucket="raw")
        b.foliage_cluster((0.0, 0.0, hz + 0.08), radius=0.88, n_leaves=10, seed=int(hz * 10), leaf_len=0.44, leaf_w=0.16)
    # Suspended circular full-spectrum grow-light halos inside the dome
    for gr_r, gr_z in ((4.8, 5.15), (2.9, 6.35)):
        b.ring((0.0, 0.0, gr_z), gr_r + 0.08, gr_r - 0.08, 0.08, "hs3_titanium_satin", segs=32, bucket="mech")
        b.ring((0.0, 0.0, gr_z - 0.06), gr_r + 0.05, gr_r - 0.05, 0.05, "hs3_window_glow_hydro", segs=32, bucket="raw")

    # 4. Pressurized collar tunnel vestibule protruding on -Y (for courtyard entry or tunnel docking!)
    b.push_xform(Matrix.Rotation(math.radians(-90.0), 4, "Z"))
    vest = [
        _arch_section_ring(R - 0.35, 1.85, 0.0, 3.72, segs=24, shoulder_pow=2.5, bottom_taper=0.95),
        _arch_section_ring(R + 1.35, 1.72, 0.0, 3.58, segs=24, shoulder_pow=2.5, bottom_taper=0.95),
        _arch_section_ring(R + 1.75, 1.64, 0.0, 3.48, segs=24, shoulder_pow=2.5, bottom_taper=0.95),
    ]
    b.loft_rings(vest, mat="hs3_shell_pearl", bucket="smooth", cap_start=True, cap_end=True)
    b.chamfer_box((R + 1.74, 0.0, 1.80), (0.28, 2.28, 2.58), cut=0.22, mat="hs3_titanium_satin", bucket="macro_rib", axis="X")
    # Opaque corrugated sliding airlock door panel replacing translucent hs3_glass_clear!
    b.chamfer_box((R + 1.80, 0.0, 1.78), (0.10, 1.72, 2.18), cut=0.06, mat="hs3_shell_slate", bucket="plate", axis="X")
    t3.add_sliding_door_track_and_seal(b, center=(R + 1.84, 0.0, 2.94), length=2.10, track_w=0.14, track_h=0.075, is_overhead=True, rot=(0.0, 0.0, math.pi * 0.5), palette=HS3_TIER3_PALETTE)
    t3.add_compression_latch_handle(b, center=(R + 1.86, -0.58, 1.48), width=0.18, height=0.24, depth=0.042, rot=(0.0, 0.0, math.pi * 0.5), palette=HS3_TIER3_PALETTE)
    t3.add_keypad_access_terminal(b, center=(R + 1.84, +1.34, 1.02), width=0.20, height=0.28, depth=0.05, rot=(0.0, 0.0, math.pi * 0.5), palette=HS3_TIER3_PALETTE)
    b.atlas_quad((R + 1.84, 0.0, 3.24), 1.56, 0.40, atlas="signage", region="hydro_dome_a", facing="+X")
    b.chamfer_box((R + 1.80, 1.34, 1.48), (0.16, 0.44, 0.58), cut=0.03, mat="hs3_gunmetal_forged", bucket="mech")
    b.atlas_quad((R + 1.89, 1.34, 1.52), 0.34, 0.42, atlas="ui", region="hydroponic", facing="+X")
    b.pop_xform()

    # Wave 6D Tier-3 Frontier Hydro-Agri Dome Irrigation, Valve & Utility Detailing (zero glass!)
    for i_m in (1, 3, 5):
        a = i_m * math.pi * 0.25 + math.pi * 0.125
        ca, sa = math.cos(a), math.sin(a)
        t3.add_flanged_pipe_elbow_manifold(b, center=(ca * (R + 0.72), sa * (R + 0.72), 1.35), pipe_r=0.068, bend_r=0.18, rot=(0.0, 0.0, a), palette=HS3_TIER3_PALETTE)
        t3.add_rotary_handwheel_valve(b, center=(ca * (R + 1.05), sa * (R + 1.05), 0.92), radius=0.16, stem_h=0.14, rot=(0.0, math.pi * 0.5, a), palette=HS3_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-2.45, -R - 0.52, 1.12), width=0.46, height=0.32, palette=HS3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+2.45, -R - 0.52, 1.12), width=0.34, height=0.26, depth=0.10, palette=HS3_TIER3_PALETTE)
    t3.add_corrugated_ribbed_sheet_panel(b, center=(0.0, R + 0.62, 0.92), width=2.60, height=1.25, depth=0.055, ribs=10, rot=(0.0, 0.0, math.pi), palette=HS3_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(b, center=(R + 0.62, 0.0, 0.95), width=1.40, height=0.52, depth=0.08, rot=(0.0, 0.0, math.pi * 0.5), palette=HS3_TIER3_PALETTE)


# ===========================================================================
# MODULE 3: `hs3_solar_sail_wing_tower_16m`
# 16m sculptural tapered wind-blade mast supporting twin articulated solar-sail wings
# ===========================================================================
def build_hs3_solar_sail_wing_tower_16m(b: HomesteadV3Builder) -> None:
    """16m aerodynamic blade mast w/ dual-axis tracking gimbal & twin articulated solar-sail wings."""
    # 1. Grounded chamfered composite foundation skirt (Z = -1.6..+1.4m)
    base_rings = [
        _superellipse_ring(2.15, 2.15, -1.60, segs=16, power=2.2),
        _superellipse_ring(1.85, 1.85,  0.00, segs=16, power=2.2),
        _superellipse_ring(1.42, 1.42,  1.25, segs=16, power=2.2),
    ]
    b.loft_rings(base_rings, mat="hs3_shell_slate", bucket="smooth", cap_start=True, cap_end=True)
    b.chamfer_box((0.0, -1.55, 0.85), (1.15, 0.52, 1.10), cut=0.08, mat="hs3_titanium_satin", bucket="plate")
    b.atlas_quad((0.0, -1.82, 0.94), 0.62, 0.50, atlas="ui", region="power_grid", facing="-Y")

    # 2. Sculptural 16m tapered aerodynamic wind-blade mast (lens/teardrop loft)
    mast_rings: list[list[Vector]] = []
    n_st = 14
    for i in range(n_st + 1):
        t = i / n_st
        z = 1.10 + t * 15.10
        # Graceful swept-back wind-blade bend in +Y
        y_sweep = 0.72 * math.sin(t * math.pi * 0.78)
        chord = 1.38 * (1.0 - 0.66 * (t ** 0.85))
        thick = 0.62 * (1.0 - 0.62 * (t ** 0.85))
        ring: list[Vector] = []
        for s in range(24):
            a = 2.0 * math.pi * s / 24
            ly = math.cos(a) * chord + y_sweep
            lx = math.sin(a) * thick * (0.86 + 0.14 * math.cos(a))
            ring.append(Vector((lx, ly, z)))
        mast_rings.append(ring)
    b.loft_rings(mast_rings, mat="hs3_shell_pearl", bucket="hull_subd2", cap_start=True, cap_end=True)

    # Dorsal titanium spine rib & livery accent collars up the mast
    for cz in (4.2, 7.6, 11.2, 14.4):
        sc = 1.0 - (cz / 18.5) * 0.55
        b.ring((0.0, 0.45 * math.sin((cz / 16.2) * math.pi * 0.78), cz),
               0.92 * sc, 0.45 * sc, 0.22, "hs3_titanium_satin", segs=16, bucket="mech")
    # Masthead orbital-hazard status beacon
    b.cylinder((0.0, 0.48, 16.36), 0.16, 0.34, "hs3_gunmetal_forged", segs=12, bucket="mech")
    b.sphere((0.0, 0.48, 16.64), 0.16, "mk_emissive_amber", u_segs=12, v_segs=8, bucket="raw")

    # 3. Articulated Dual-Axis Hydraulic Tracking Gimbal Yoke at Z = 11.2m
    gz = 11.20
    gy = 0.62
    b.cylinder((0.0, gy, gz), 0.78, 0.72, "hs3_gunmetal_forged", segs=20, bucket="macro_rib")
    b.cylinder((0.0, gy, gz + 0.04), 0.42, 3.20, "hs3_titanium_satin", segs=18, bucket="mech",
               rot=(0.0, math.pi * 0.5, 0.0))
    # Hydraulic pitch actuators + chrome pistons + flexible DC power cables
    for sx in (-1.15, 1.15):
        b.tube((sx, gy + 0.12, gz - 1.55), (sx, gy - 0.52, gz - 0.45), 0.095, "hs3_gunmetal_forged", segs=12)
        b.tube((sx, gy - 0.52, gz - 0.45), (sx, gy - 0.95, gz + 0.35), 0.055, "mk_chrome", segs=12)
        b.bezier_hose(
            (sx * 0.65, gy + 0.25, gz - 0.40),
            (sx * 1.15, gy + 0.65, gz - 0.95),
            (sx * 1.45, gy + 0.45, gz - 0.15),
            (sx * 1.65, gy + 0.05, gz + 0.12),
            radius=0.032, segs=14, ring_segs=8, mat="mk_steel_dark", clamp_mat="hs3_accent_livery",
        )

    # 4. Twin Sweeping Articulated Angled Dark-Blue Photovoltaic Collector Sails (7.6m each wing!)
    tilt_x = math.radians(28.0)  # Tilted cleanly toward low golden sun!
    for sx in (-1.0, 1.0):
        b.push_xform(
            Matrix.Translation(Vector((sx * 1.55, gy, gz + 0.06)))
            @ Euler((tilt_x, sx * math.radians(9.0), 0.0), "XYZ").to_matrix().to_4x4()
        )
        # Main tapered composite-and-titanium wing spine boom
        b.beam((0.0, 0.0, 0.0), (sx * 7.65, 0.0, 0.0), 0.24, 0.28, "hs3_titanium_satin", bucket="macro_rib")
        # 5 Transverse solar-sail stiffening ribs + 4 dark-blue photovoltaic cell bays
        for bi in range(4):
            x0 = sx * (0.45 + bi * 1.78)
            x1 = sx * (0.45 + (bi + 1) * 1.78)
            xm = 0.5 * (x0 + x1)
            # Swept trapezoidal taper from 3.4m root chord to 2.25m wingtip chord
            chord = 3.45 - bi * 0.34
            # Perimeter titanium panel frame
            b.chamfer_box((xm, 0.0, 0.04), (1.70, chord, 0.11), cut=0.06, mat="hs3_titanium_satin", bucket="plate")
            # Recessed glossy dark-blue photovoltaic cell sheet on sunward face
            b.box((xm, 0.0, 0.095), (1.56, chord - 0.18, 0.04), "mkf_solar_cell", bucket="raw")
            # Fine copper/gold collector busbar ribs across the photovoltaic array
            for ci in range(-2, 3):
                by = ci * (chord * 0.17)
                b.box((xm, by, 0.12), (1.54, 0.024, 0.02), "mkf_brass_copper", bucket="fine")
            # Support strut brace underneath wing
            b.beam((xm, -chord * 0.44, -0.06), (xm, chord * 0.44, -0.06), 0.08, 0.10, "hs3_gunmetal_forged", bucket="mech")
        # Swept aerodynamic wingtip fairing + cyan wingtip strobe beacon
        b.chamfer_box((sx * 7.72, 0.0, 0.05), (0.38, 2.05, 0.16), cut=0.08, mat="hs3_shell_pearl", bucket="plate")
        b.box((sx * 7.82, 0.0, 0.05), (0.14, 1.45, 0.08), "hs3_accent_livery", bucket="fine")
        b.sphere((sx * 7.96, 0.0, 0.06), 0.095, "mk_emissive_cyan", u_segs=10, v_segs=8, bucket="raw")
        b.pop_xform()

    # Wave 6D Tier-3 Solar Sail Wing Tower Actuator, Inverter & Anchoring Detailing
    t3.add_machined_anchor_flange(b, center=(0.0, 0.0, 0.0), outer_r=1.65, inner_r=1.18, height=0.18, bolt_count=12, gusset_count=6, palette=HS3_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-0.95, -1.68, 0.85), width=0.44, height=0.30, palette=HS3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+0.95, -1.68, 0.85), width=0.36, height=0.28, depth=0.11, palette=HS3_TIER3_PALETTE)
    t3.add_cooling_fin_heatsink_block(b, center=(0.0, +1.62, 0.88), width=0.92, depth=0.16, height=0.58, fin_count=16, rot=(0.0, 0.0, math.pi), palette=HS3_TIER3_PALETTE)
    for sx in (-1.0, 1.0):
        t3.add_telescoping_hydraulic_piston(b, p0=(sx * 0.88, gy + 0.15, gz - 1.65), p1=(sx * 1.15, gy - 0.88, gz + 0.25), barrel_r=0.075, extend_frac=0.45, palette=HS3_TIER3_PALETTE)
        t3.add_recessed_hex_bolt_plate(b, center=(sx * 0.65, gy, gz - 2.40), width=0.38, height=0.28, rot=(math.pi * 0.5, 0.0, sx * math.pi * 0.5), palette=HS3_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(b, center=(0.0, 0.48, 16.45), radius=0.15, height=0.34, emitter_mat="emi_amber", palette=HS3_TIER3_PALETTE)


# ===========================================================================
# MODULE 4: `hs3_atmo_moisture_spire_18m`
# Iconic 18m slender fluted atmospheric moisture-condenser tower w/ cooling fins & cistern
# ===========================================================================
def build_hs3_atmo_moisture_spire_18m(b: HomesteadV3Builder) -> None:
    """18m Star-Wars-meets-Star-Citizen fluted atmospheric moisture-condenser spire & base cistern."""
    # 1. Grounded foundation collar & insulated base cistern drum (Z = -1.6..3.4m)
    b.cylinder((0.0, 0.0, -0.80), 2.85, 1.60, "hs3_shell_slate", segs=16, bucket="macro_hull", r_top=2.60)
    b.cylinder((0.0, 0.0, 0.20), 2.56, 0.40, "hs3_titanium_satin", segs=24, bucket="macro_rib", r_top=2.36)
    # Main insulated composite water-storage drum
    cistern_prof = [
        (2.15, 0.35), (2.22, 0.65), (2.22, 2.85), (2.06, 3.25), (1.58, 3.65), (1.12, 3.85),
    ]
    b.lathe(cistern_prof, segs=28, mat="hs3_shell_pearl", bucket="smooth")
    for bz in (1.05, 2.35):
        b.ring((0.0, 0.0, bz), 2.28, 2.18, 0.16, "hs3_titanium_satin", segs=28, bucket="mech")
    b.ring((0.0, 0.0, 1.70), 2.26, 2.20, 0.24, "hs3_accent_livery", segs=28, bucket="mech")

    # 4 Sweeping aerodynamic stabilizer buttress fins bracing the cistern & lower spire
    for i in range(4):
        a = i * math.pi * 0.5 + math.pi * 0.25
        b.push_xform(Matrix.Rotation(a, 4, "Z"))
        pts_fin = [(2.65, 0.0), (2.52, 0.55), (2.36, 2.60), (1.42, 5.45), (0.85, 5.45), (1.72, 0.0)]
        b.extrude_poly(pts_fin, 0.32, axis="Y", center=(0.0, 0.0, 0.0), mat="hs3_titanium_satin", bucket="macro_rib")
        b.box((2.58, 0.0, 0.12), (0.54, 0.52, 0.24), "hs3_gunmetal_forged", bucket="mech")
        b.pop_xform()

    # Copper/steel feed manifold, caged water-level gauge, pressure valves & weather telemetry console (-Y, ZERO glass!)
    b.chamfer_box((0.0, -2.35, 1.48), (1.12, 0.46, 1.15), cut=0.06, mat="hs3_gunmetal_forged", bucket="plate")
    b.atlas_quad((0.0, -2.59, 1.62), 0.72, 0.58, atlas="ui", region="weather_atmo", facing="-Y")
    # Caged glowing cyan water-level gauge column (protective bronze/gunmetal rings replacing hs3_glass_clear!)
    b.cylinder((0.86, -2.18, 1.42), 0.048, 1.35, "hs3_emissive_hydro_cyan", segs=10, bucket="raw")
    for gz_r in (0.78, 1.12, 1.46, 1.80, 2.14):
        b.ring((0.86, -2.18, gz_r), 0.082, 0.056, 0.036, "hs3_gunmetal_forged", segs=14, bucket="fine")
    for py in (-0.42, 0.42):
        b.bezier_hose(
            (py, -2.15, 0.62), (py, -2.65, 0.62), (py, -2.65, 3.40), (py * 0.6, -1.25, 4.10),
            radius=0.065, segs=18, ring_segs=10, mat="mkf_brass_copper", clamp_mat="hs3_gunmetal_forged", n_clamps=3,
        )

    # Wave 6D Tier-3 Frontier Moisture Evaporator Condenser Plumbing, Valves & Controls (zero glass!)
    t3.add_flanged_pipe_elbow_manifold(b, center=(-0.92, -2.28, 2.35), pipe_r=0.072, bend_r=0.20, palette=HS3_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(-0.92, -2.28, 1.55), radius=0.17, stem_h=0.14, rot=(math.pi * 0.5, 0.0, 0.0), palette=HS3_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(+0.92, -2.28, 0.72), radius=0.15, stem_h=0.14, rot=(math.pi * 0.5, 0.0, 0.0), palette=HS3_TIER3_PALETTE)
    t3.add_braided_hose_loom(b, p0=(-1.25, -1.95, 0.85), p1=(-1.55, -2.15, 1.45), p2=(-1.45, -1.85, 2.25), p3=(-1.15, -1.55, 2.85), radius=0.026, strands=2, palette=HS3_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-1.58, -1.58, 1.48), width=0.44, height=0.30, rot=(0.0, 0.0, math.radians(-45.0)), palette=HS3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+1.58, -1.58, 1.48), width=0.34, height=0.26, depth=0.10, rot=(0.0, 0.0, math.radians(45.0)), palette=HS3_TIER3_PALETTE)
    t3.add_cooling_fin_heatsink_block(b, center=(0.0, +2.24, 1.72), width=0.92, depth=0.16, height=0.72, fin_count=16, rot=(0.0, 0.0, math.pi), palette=HS3_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(b, center=(0.0, 0.0, 18.08), radius=0.14, height=0.32, emitter_mat="emi_amber", palette=HS3_TIER3_PALETTE)

    # 2. Slender 18m Fluted Atmospheric Moisture-Condenser Spire Shaft (Z = 3.6..17.8m)
    spire_rings: list[list[Vector]] = []
    for i in range(18):
        t = i / 17.0
        z = 3.65 + t * 14.0
        r_base = 1.05 * (1.0 - 0.68 * (t ** 0.78))
        ring: list[Vector] = []
        for s in range(24):
            a = 2.0 * math.pi * s / 24
            # 8 crisp aerodynamic longitudinal flutes
            flute = 1.0 + 0.11 * math.cos(a * 8.0)
            ring.append(Vector((math.cos(a) * r_base * flute, math.sin(a) * r_base * flute, z)))
        spire_rings.append(ring)
    b.loft_rings(spire_rings, mat="hs3_shell_pearl", bucket="hull_subd2", cap_start=True, cap_end=True)

    # 18 Stacked radial atmospheric cooling-fin discs along the spire mid-to-upper section
    for fi in range(18):
        ft = fi / 17.0
        fz = 5.60 + ft * 9.80
        r_shaft = 1.05 * (1.0 - 0.68 * (((fz - 3.65) / 14.0) ** 0.78))
        # Sculptural sinusoidal aerodynamic envelope for fin radii (broadest in mid-tower!)
        fin_r = r_shaft + 0.42 + 0.48 * math.sin(ft * math.pi)
        b.ring((0.0, 0.0, fz), fin_r, r_shaft * 0.92, 0.075, "hs3_titanium_satin", segs=24, bucket="fine")

    # 4 Sweeping vertical intake condenser vane blades framing the cooling fin stack
    for vi in range(4):
        va = vi * math.pi * 0.5
        b.push_xform(Matrix.Rotation(va, 4, "Z"))
        pts_v = [
            (1.12, 5.20), (1.58, 7.60), (1.68, 10.60), (1.42, 13.80), (0.86, 15.80),
            (0.66, 15.80), (1.16, 13.60), (1.36, 10.60), (1.26, 7.60), (0.88, 5.20),
        ]
        b.extrude_poly(pts_v, 0.12, axis="Y", center=(0.0, 0.0, 0.0), mat="hs3_shell_slate", bucket="mech")
        # Thin cyan ion-condenser collector filament on blade outer edge
        b.box((1.56, 0.0, 10.60), (0.04, 0.05, 5.40), "hs3_emissive_hydro_cyan", bucket="raw")
        b.pop_xform()

    # 3. Electrostatic Dehumidifier Crown Rings & Top Navigation Strobe (Z = 15.8..18.3m)
    for cz, cr in ((16.25, 0.92), (16.85, 0.72), (17.35, 0.52)):
        b.ring((0.0, 0.0, cz), cr, cr - 0.10, 0.10, "hs3_titanium_satin", segs=20, bucket="mech")
    b.cylinder((0.0, 0.0, 17.85), 0.18, 0.78, "hs3_gunmetal_forged", segs=12, bucket="mech", r_top=0.06)
    b.sphere((0.0, 0.0, 18.28), 0.14, "mk_emissive_amber", u_segs=12, v_segs=8, bucket="raw")


# ===========================================================================
# MODULE 5: `hs3_pressurized_link_tunnel_8m`
# Smooth ribbed composite-and-glass pressurized connector tube w/ flexible bellows rings
# ===========================================================================
def build_hs3_pressurized_link_tunnel_8m(b: HomesteadV3Builder) -> None:
    """8m smooth ribbed composite-and-glass pressurized link tunnel along X w/ bellows & terrain stilts."""
    L = 8.0
    z_floor = 1.45

    # 1. Smooth composite lower hull trough along X = -3.4..+3.4m
    b.curved_shell(
        radius_out=1.66, radius_in=1.42, length=6.80,
        ang_start_deg=118.0, ang_end_deg=242.0, segs_arc=24, segs_len=10,
        center=(0.0, 0.0, z_floor + 1.18), mat="hs3_shell_pearl", bucket="hull_subd",
    )
    # Interior composite deck floor & warm cedar trim strips + glowing cyan guide rails
    b.chamfer_box((0.0, 0.0, z_floor), (7.60, 2.38, 0.22), cut=0.08, mat="hs3_shell_slate", bucket="plate")
    for sy in (-0.98, 0.98):
        b.box((0.0, sy, z_floor + 0.12), (7.40, 0.18, 0.04), "hs3_warm_timber_trim", bucket="fine")
        b.box((0.0, sy * 0.84, z_floor + 0.12), (7.20, 0.04, 0.03), "mk_emissive_cyan", bucket="raw")
        # Interior tubular titanium handrails
        b.tube((-3.55, sy * 0.96, z_floor + 1.02), (3.55, sy * 0.96, z_floor + 1.02), 0.026, "hs3_titanium_satin", segs=10)

    # 2. Ribbed opaque corrugated storm-shroud upper roof canopy & shuttered side louver bays (ZERO glass!)
    b.curved_shell(
        radius_out=1.58, radius_in=1.50, length=6.60,
        ang_start_deg=-64.0, ang_end_deg=64.0, segs_arc=20, segs_len=6,
        center=(0.0, 0.0, z_floor + 1.18), mat="hs3_shell_pearl", bucket="plate",
    )
    # Side weathered corrugated storm shutters & open louvered ventilation strips replacing hs3_glass_clear!
    for sy in (-1.0, 1.0):
        b.chamfer_box((0.0, sy * 1.48, z_floor + 0.72), (6.40, 0.06, 0.42), cut=0.02, mat="hs3_shell_adobe_comp", bucket="plate")
        b.chamfer_box((0.0, sy * 1.48, z_floor + 1.68), (6.40, 0.06, 0.24), cut=0.02, mat="hs3_titanium_satin", bucket="mech")
        t3.add_angled_louver_vent_grille(b, center=(-1.50, sy * 1.52, z_floor + 1.18), width=1.25, height=0.46, depth=0.07, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi), palette=HS3_TIER3_PALETTE)
        t3.add_angled_louver_vent_grille(b, center=(+1.50, sy * 1.52, z_floor + 1.18), width=1.25, height=0.46, depth=0.07, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi), palette=HS3_TIER3_PALETTE)
        t3.add_corrugated_ribbed_sheet_panel(b, center=(0.0, sy * 1.52, z_floor + 1.18), width=1.35, height=0.52, depth=0.045, ribs=6, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi), palette=HS3_TIER3_PALETTE)
        t3.add_rivet_seam_strip(b, p0=(-3.10, sy * 1.54, z_floor + 0.56), p1=(+3.10, sy * 1.54, z_floor + 0.56), width=0.055, pitch=0.16, up=(0.0, sy, 0.0), palette=HS3_TIER3_PALETTE)

    # 3. Five external chamfered titanium pressure-hull arch ribs + dorsal cable spine
    for rx in (-3.0, -1.5, 0.0, 1.5, 3.0):
        b.curved_shell(
            radius_out=1.74, radius_in=1.48, length=0.26,
            ang_start_deg=-180.0, ang_end_deg=180.0, segs_arc=32, segs_len=2,
            center=(rx, 0.0, z_floor + 1.18), mat="hs3_titanium_satin", bucket="hull_subd",
        )
        # Warm interior ceiling rib LED downlight bar
        b.box((rx, 0.0, z_floor + 2.60), (0.12, 0.92, 0.04), "mk_emissive_warm", bucket="raw")
    # Dorsal spine utility conduit
    b.chamfer_box((0.0, 0.0, z_floor + 2.86), (6.90, 0.56, 0.22), cut=0.06, mat="hs3_shell_pearl", bucket="plate")
    b.box((0.0, 0.0, z_floor + 2.98), (6.40, 0.14, 0.04), "hs3_accent_livery", bucket="fine")

    # 4. Flexible accordion-pleated bellows expansion rings & bolted docking collars at both ends (X = +-3.65m)
    for sx in (-1.0, 1.0):
        for bi in range(4):
            bx = sx * (3.32 + bi * 0.13)
            ro = 1.72 if (bi % 2 == 0) else 1.56
            b.curved_shell(
                radius_out=ro, radius_in=1.40, length=0.11,
                ang_start_deg=-180.0, ang_end_deg=180.0, segs_arc=32, segs_len=1,
                center=(bx, 0.0, z_floor + 1.18), mat="hs3_gunmetal_forged", bucket="hull_subd",
            )
        # Heavy bolted titanium end flange at X = +-3.92m
        b.curved_shell(
            radius_out=1.82, radius_in=1.36, length=0.22,
            ang_start_deg=-180.0, ang_end_deg=180.0, segs_arc=24, segs_len=1,
            center=(sx * 3.90, 0.0, z_floor + 1.18), mat="hs3_titanium_satin", bucket="macro_rib",
        )

    # 5. Twin adjustable terrain-leveling A-frame support legs (extending down to Z=-1.8m for uneven terrain!)
    for lx in (-2.05, 2.05):
        b.chamfer_box((lx, 0.0, z_floor - 0.34), (0.48, 2.45, 0.32), cut=0.06, mat="hs3_gunmetal_forged", bucket="mech")
        for sy in (-1.0, 1.0):
            b.beam((lx, sy * 0.95, z_floor - 0.38), (lx, sy * 1.48, 0.0), 0.18, 0.18, "hs3_titanium_satin", bucket="mech")
            b.cylinder((lx, sy * 1.48, 0.06), 0.36, 0.14, "hs3_gunmetal_forged", segs=8, bucket="mech")
            b.cylinder((lx, sy * 1.48, -0.90), 0.28, 1.80, "hs3_shell_slate", segs=8, bucket="mech")
            t3.add_machined_anchor_flange(b, center=(lx, sy * 1.48, 0.12), outer_r=0.32, inner_r=0.16, height=0.07, palette=HS3_TIER3_PALETTE)
    t3.add_braided_hose_loom(b, p0=(-2.05, -1.25, z_floor - 0.30), p1=(-0.85, -1.35, z_floor - 0.55), p2=(+0.85, -1.35, z_floor - 0.55), p3=(+2.05, -1.25, z_floor - 0.30), radius=0.028, strands=2, palette=HS3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(0.0, -1.22, z_floor - 0.26), width=0.36, height=0.26, depth=0.10, palette=HS3_TIER3_PALETTE)


# ===========================================================================
# MODULE 6: `hs3_frontier_pad_apron_22m`
# 22m octagonal rugged composite-and-steel frontier landing pad (ZERO helicopter 'H'!)
# ===========================================================================
def build_hs3_frontier_pad_apron_22m(b: HomesteadV3Builder) -> None:
    """22m octagonal composite-and-steel frontier landing pad w/ blast vanes, fuel boom & sci-fi reticle."""
    R = 11.0
    deck_z = 0.85

    # 1. Heavy battered octagonal foundation apron extending down to Z = -2.8m (never floats on mesas!)
    apron_rings = [
        _superellipse_ring(R + 1.85, R + 1.85, -2.80, segs=8, power=2.0),
        _superellipse_ring(R + 1.25, R + 1.25,  0.00, segs=8, power=2.0),
        _superellipse_ring(R + 0.65, R + 0.65,  deck_z - 0.05, segs=8, power=2.0),
    ]
    # Rotate rings by 22.5 deg so flats align orthogonally with cardinal axes
    rot22 = Matrix.Rotation(math.radians(22.5), 4, "Z")
    apron_rings = [[rot22 @ p for p in ring] for ring in apron_rings]
    b.loft_rings(apron_rings, mat="hs3_shell_slate", bucket="smooth", cap_start=True, cap_end=True)

    # Outer beveled composite rim ring & safety striping curb
    b.ring((0.0, 0.0, deck_z - 0.06), R + 0.76, R - 0.42, 0.24, "hs3_titanium_satin", segs=8, bucket="macro_rib",
           rot=(0.0, 0.0, math.radians(22.5)))

    # 2. Exact 0..1 Planar UV Octagonal Pad Surface (`make_scifi_pad_material()` — ZERO 'H'!)
    b.pad_octagon_deck((0.0, 0.0, deck_z + 0.015), R - 0.35, mat="hs3_pad_surface", uv_span=(R - 0.35) * 1.92)

    # 3. Six Angled Perimeter Blast-Deflector Vanes + 8 Recessed Approach Beacon Pylons
    for i in range(8):
        a = math.radians(i * 45.0)
        ca, sa = math.cos(a), math.sin(a)
        # Leave -Y (i=6, 270 deg) open for access ramp/walkway!
        if i != 6:
            # Blast deflector vane centered on octagonal edge (distance = R * cos(22.5))
            d_edge = (R + 0.15) * math.cos(math.radians(22.5))
            b.push_xform(
                Matrix.Translation(Vector((ca * d_edge, sa * d_edge, deck_z + 0.15)))
                @ Matrix.Rotation(a + math.pi * 0.5, 4, "Z")
            )
            # Tilted louvered blast-deflector shield facing inward toward center of pad
            b.chamfer_box((0.0, 0.24, 0.68), (5.20, 0.24, 1.38), cut=0.08, mat="hs3_shell_pearl", bucket="macro_rib",
                          rot=(math.radians(-26.0), 0.0, 0.0))
            b.louver_slats((0.0, 0.12, 0.68), width=4.40, height=0.92, depth=0.14, count=6, angle_deg=24.0,
                           mat="hs3_gunmetal_forged")
            # Rear hydraulic support struts for blast shield
            for sx in (-1.95, 0.0, 1.95):
                b.beam((sx, 0.38, 0.95), (sx, 0.96, -0.05), 0.12, 0.12, "hs3_titanium_satin", bucket="mech")
                b.box((sx, 0.05, 1.32), (0.38, 0.08, 0.08), "hs3_accent_livery", bucket="fine")
            b.pop_xform()

        # Corner ground approach beacon pylon at each octagonal vertex
        va = math.radians(22.5 + i * 45.0)
        vx, vy = math.cos(va) * (R + 0.22), math.sin(va) * (R + 0.22)
        b.chamfer_box((vx, vy, deck_z + 0.52), (0.58, 0.58, 1.05), cut=0.10, mat="hs3_gunmetal_forged", bucket="mech",
                      rot=(0.0, 0.0, va))
        b.box((vx, vy, deck_z + 0.88), (0.42, 0.42, 0.14), "hs3_accent_livery", bucket="fine", rot=(0.0, 0.0, va))
        glow_m = "mk_emissive_amber" if (i % 2 == 0) else "mk_emissive_cyan"
        b.cylinder((vx, vy, deck_z + 1.12), 0.16, 0.24, glow_m, segs=12, bucket="raw")
        b.cylinder((vx, vy, deck_z + 1.28), 0.22, 0.07, "hs3_titanium_satin", segs=12, bucket="fine")
        # Track M1: Dress all 7 non-ramp octagonal battered concrete skirt facets (Z=-2.6..+0.72m)
        # with battered titanium counterfort ribs, recessed thruster vent louvers & perimeter cryo-utility pipe!
        if i != 6:
            c22 = math.cos(math.radians(22.5))
            d_bot = (R + 1.85) * c22
            d_top = (R + 0.65) * c22
            # Local frame centered on facet midpoint pointing outward along (ca, sa)
            b.push_xform(Matrix.Rotation(a + math.pi * 0.5, 4, "Z"))
            M_sk, w_sk, h_sk = gdl.wall_frame_from_quad(
                (-3.8, -d_bot, -2.55), (+3.8, -d_bot, -2.55),
                (+3.4, -d_top, +0.68), (-3.4, -d_top, +0.68),
                outward_hint=(0.0, -1.0, 0.0),
            )
            b.push_xform(M_sk)
            for rx_s in (-3.2, 0.0, +3.2):
                b.chamfer_box((rx_s, -0.22, 0.0), (0.42, 0.48, h_sk * 0.94), cut=0.06, mat="hs3_titanium_satin", bucket="mech")
            gdl.add_recessed_louver_bay(b, 2.3, 1.35, center=(-1.6, -0.18, 0.25), depth=0.38, slats=4, pal=gdl.HOMESTEAD_V3_PAL)
            gdl.add_recessed_louver_bay(b, 2.3, 1.35, center=(+1.6, -0.18, 0.25), depth=0.38, slats=4, pal=gdl.HOMESTEAD_V3_PAL)
            gdl.add_pipe_manifold_run(b, length=w_sk * 0.96, vertical=False, center=(0.0, -0.32, +0.95),
                                      n_pipes=2, pipe_r=0.10, spacing=0.28, add_valves=(i % 3 == 0), pal=gdl.HOMESTEAD_V3_PAL)
            b.pop_xform()
            b.pop_xform()

    # 4. Access Ramp on -Y side (Z = deck_z -> 0.0) w/ recessed approach lights & signage
    b.chamfer_box((0.0, -R - 0.85, deck_z * 0.48), (5.20, 2.85, deck_z), cut=0.12, mat="hs3_shell_slate", bucket="macro_rib",
                  rot=(math.radians(16.0), 0.0, 0.0))
    for sx in (-2.55, 2.55):
        b.beam((sx, -R + 0.35, deck_z + 0.85), (sx, -R - 2.15, 0.95), 0.06, 0.06, "hs3_titanium_satin", bucket="smooth")
        b.box((sx, -R - 0.85, deck_z * 0.55), (0.28, 2.65, 0.24), "hs3_titanium_satin", bucket="mech",
              rot=(math.radians(16.0), 0.0, 0.0))

    # 5. Articulated Cryo-Fueling Boom Arm & Ground Flight Telemetry Pedestal (NW corner)
    fx, fy = -7.6, 7.6
    b.chamfer_box((fx, fy, deck_z + 1.15), (1.75, 1.75, 2.30), cut=0.20, mat="hs3_shell_pearl", bucket="macro_rib")
    b.cylinder((fx, fy, deck_z + 2.55), 0.58, 0.65, "hs3_gunmetal_forged", segs=16, bucket="mech")
    # Articulated twin-segment fueling boom swinging slightly over the pad edge
    p0 = (fx, fy, deck_z + 2.75)
    p1 = (fx + 1.8, fy - 1.8, deck_z + 5.10)
    p2 = (fx + 4.4, fy - 4.4, deck_z + 4.65)
    b.beam(p0, p1, 0.28, 0.32, "hs3_titanium_satin", bucket="macro_rib")
    b.beam(p1, p2, 0.20, 0.24, "hs3_accent_livery", bucket="mech")
    b.sphere(p1, 0.32, "hs3_gunmetal_forged", u_segs=14, v_segs=10)
    # Draped cryo-fueling hose hanging from boom tip
    b.bezier_hose(
        p2, (p2[0] + 0.4, p2[1] - 0.4, p2[2] - 1.5),
        (p2[0] - 0.3, p2[1] + 0.2, deck_z + 1.4), (fx + 1.2, fy - 1.2, deck_z + 1.45),
        radius=0.062, segs=18, ring_segs=10, mat="mk_steel_dark", clamp_mat="mk_hazard_yellow", n_clamps=3,
    )
    # Ground flight-control telemetry pedestal w/ real UI atlas screen (`flight_hud`)
    b.chamfer_box((fx + 2.1, fy - 0.4, deck_z + 0.72), (0.92, 0.62, 1.42), cut=0.06, mat="hs3_gunmetal_forged", bucket="plate")
    b.atlas_quad((fx + 2.1, fy - 0.72, deck_z + 1.05), 0.72, 0.52, atlas="ui", region="flight_hud", facing="-Y")
    b.atlas_quad((fx, fy - 0.89, deck_z + 1.78), 1.38, 0.36, atlas="signage", region="mag_lock_deck", facing="-Y")

    # Wave 6D Tier-3 Frontier Landing Pad Tie-Downs, Fueling Valve Manifold, Actuators & Approach Beacons
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            t3.add_tie_down_d_ring_recess(b, center=(sx * 6.2, sy * 6.2, deck_z + 0.02), size=0.34, depth=0.048, palette=HS3_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(fx + 0.95, fy + 0.45, deck_z + 1.15), pipe_r=0.085, bend_r=0.24, palette=HS3_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(fx + 0.95, fy - 0.45, deck_z + 1.12), radius=0.18, stem_h=0.16, rot=(math.pi * 0.5, 0.0, 0.0), palette=HS3_TIER3_PALETTE)
    t3.add_braided_hose_loom(b, p0=(fx + 0.95, fy + 0.35, deck_z + 0.85), p1=(fx + 1.55, fy + 0.15, deck_z + 0.45), p2=(fx + 1.95, fy - 0.15, deck_z + 0.35), p3=(fx + 2.1, fy - 0.35, deck_z + 0.55), radius=0.032, strands=2, palette=HS3_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(fx + 2.1, fy - 0.72, deck_z + 0.45), width=0.46, height=0.30, palette=HS3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(fx, fy + 0.90, deck_z + 1.25), width=0.38, height=0.28, depth=0.12, rot=(0.0, 0.0, math.pi), palette=HS3_TIER3_PALETTE)
    t3.add_telescoping_hydraulic_piston(b, p0=(fx - 0.15, fy + 0.15, deck_z + 2.25), p1=(fx + 1.15, fy - 1.15, deck_z + 4.15), barrel_r=0.09, extend_frac=0.42, palette=HS3_TIER3_PALETTE)
    for sx in (-2.55, 2.55):
        t3.add_fresnel_strobe_beacon(b, center=(sx, -R + 0.35, deck_z + 0.88), radius=0.11, height=0.26, emitter_mat="emi_amber", palette=HS3_TIER3_PALETTE)


# ===========================================================================
# MODULE 7: `hs3_wind_sculpted_granary_10m`
# Humble futuristic curved battered adobe-composite grain/water silo shell
# ===========================================================================
def build_hs3_wind_sculpted_granary_10m(b: HomesteadV3Builder) -> None:
    """10m wind-sculpted battered adobe-composite grain/water silo w/ aero shroud & level gauge."""
    # 1. Smooth wind-sculpted double-curved silo body (Z = -1.5..9.6m, humble futuristic silhouette!)
    prof = [
        (3.75, -1.50), (3.58, 0.00), (3.44, 0.65), (3.24, 2.10), (3.00, 4.10),
        (2.74, 6.20), (2.42, 7.85), (1.96, 8.95), (1.34, 9.52), (0.62, 9.76),
    ]
    b.lathe(prof, segs=40, mat="hs3_shell_adobe_comp", bucket="hull_subd2")

    # 2. Structural brushed-titanium compression hoops & recessed shadow bands
    for bz, br in ((0.45, 3.52), (3.15, 3.16), (6.05, 2.80), (8.25, 2.28)):
        b.ring((0.0, 0.0, bz), br + 0.08, br - 0.06, 0.22, "hs3_titanium_satin", segs=32, bucket="mech")
    b.ring((0.0, 0.0, 5.65), 2.88, 2.82, 0.28, "hs3_accent_livery", segs=32, bucket="mech")

    # 3. Smooth aerodynamic rooftop pressure-relief shroud cowl (Z = 9.4..10.55m)
    cowl_rings = [
        _superellipse_ring(1.85, 1.55, 9.42, segs=24, power=2.2, y_offset=0.12),
        _superellipse_ring(1.62, 1.38, 10.05, segs=24, power=2.2, y_offset=0.22),
        _superellipse_ring(1.12, 0.94, 10.48, segs=24, power=2.2, y_offset=0.28),
    ]
    b.loft_rings(cowl_rings, mat="hs3_shell_pearl", bucket="smooth", cap_start=True, cap_end=True)
    b.cylinder((0.0, -1.05, 9.88), 0.42, 0.65, "hs3_gunmetal_forged", segs=16, bucket="mech",
               rot=(math.pi * 0.5, 0.0, 0.0))

    # 4. Recessed circular bolted pressure utility hatch (-Y face) + brass lock wheel
    b.chamfer_box((0.0, -3.22, 1.62), (2.25, 0.92, 2.42), cut=0.24, mat="hs3_titanium_satin", bucket="macro_rib", axis="Y")
    b.cylinder((0.0, -3.66, 1.62), 0.88, 0.18, "hs3_shell_pearl", segs=24, bucket="plate", rot=(math.pi * 0.5, 0.0, 0.0))
    b.ring((0.0, -3.76, 1.62), 0.34, 0.25, 0.06, "mkf_brass_copper", segs=16, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    b.atlas_quad((0.0, -3.70, 2.66), 1.24, 0.32, atlas="signage", region="cargo_manifest" if False else "airlock_pressurized", facing="-Y")

    # 5. Vertical segmented glowing cyan level-gauge light bar (+X/-Y 45 deg flank)
    b.push_xform(Matrix.Rotation(math.radians(-45.0), 4, "Z"))
    b.chamfer_box((0.0, -3.14, 4.55), (0.48, 0.26, 6.20), cut=0.05, mat="hs3_gunmetal_forged", bucket="mech",
                  rot=(math.radians(7.2), 0.0, 0.0))
    for gi in range(10):
        gz = 1.85 + gi * 0.58
        gy = -3.44 + (gz - 1.85) * math.tan(math.radians(7.2))
        mat_g = "hs3_emissive_hydro_cyan" if gi < 7 else "hs3_shell_slate"
        b.box((0.0, gy, gz), (0.24, 0.06, 0.38), mat_g, bucket="raw", rot=(math.radians(7.2), 0.0, 0.0))
    b.pop_xform()

    # 6. Exterior curved titanium service ladder & protective safety cage (+X flank)
    b.push_xform(Matrix.Rotation(math.radians(75.0), 4, "Z"))
    for lx in (-0.22, 0.22):
        b.beam((lx, -3.46, 0.20), (lx, -2.56, 8.35), 0.04, 0.04, "hs3_titanium_satin", bucket="smooth")
    for ri in range(22):
        t = ri / 21.0
        rz = 0.45 + t * 7.80
        ry = -3.46 + t * 0.90
        b.tube((-0.22, ry, rz), (0.22, ry, rz), 0.022, "mk_chrome", segs=8)
        if ri >= 6 and ri % 3 == 0:
            b.curved_shell(
                radius_out=0.44, radius_in=0.40, length=0.06,
                ang_start_deg=-105.0, ang_end_deg=105.0, segs_arc=12, segs_len=1,
                center=(0.0, ry - 0.24, rz), rot=(0.0, math.pi * 0.5, math.pi * 0.5),
                mat="hs3_gunmetal_forged", bucket="fine",
            )
    b.pop_xform()

    # Wave 6D Tier-3 Frontier Wind-Sculpted Granary Hatch Valve, Patched Cladding & Auger Piping
    t3.add_rotary_handwheel_valve(b, center=(0.0, -3.72, 1.62), radius=0.22, stem_h=0.16, rot=(math.pi * 0.5, 0.0, 0.0), palette=HS3_TIER3_PALETTE)
    t3.add_compression_latch_handle(b, center=(+0.78, -3.68, 1.55), width=0.18, height=0.24, depth=0.042, palette=HS3_TIER3_PALETTE)
    t3.add_hinge_knuckle_pin(b, center=(-0.92, -3.66, 1.62), length=0.42, leaf_w=0.10, palette=HS3_TIER3_PALETTE)
    t3.add_corrugated_ribbed_sheet_panel(b, center=(0.0, +3.18, 3.85), width=2.20, height=1.50, depth=0.055, ribs=9, rot=(0.0, 0.0, math.pi), palette=HS3_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(-2.95, -1.85, 1.85), pipe_r=0.082, bend_r=0.22, rot=(0.0, 0.0, math.radians(-30.0)), palette=HS3_TIER3_PALETTE)
    t3.add_braided_hose_loom(b, p0=(-2.85, -1.95, 1.65), p1=(-3.25, -2.15, 1.25), p2=(-3.25, -2.15, 0.75), p3=(-2.95, -1.85, 0.45), radius=0.026, strands=2, palette=HS3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+1.35, -3.38, 1.48), width=0.34, height=0.26, depth=0.10, palette=HS3_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(b, center=(0.0, -1.58, 9.88), width=0.92, height=0.42, depth=0.07, palette=HS3_TIER3_PALETTE)


# ===========================================================================
# MODULE 8: `hs3_hydro_pier_pod_14m` (PELAGOS COASTAL HERO MODULE!)
# Sweeping curved pearlescent composite ocean-village wave-pod cantilevered on tide-pylons
# ===========================================================================
def build_hs3_hydro_pier_pod_14m(b: HomesteadV3Builder) -> None:
    """14m x 9m sweeping curved pearlescent composite wave-pod cantilevered over water on tide-pylons.

    Single-vision marine-aerospace architecture (ZERO Earth cottages, ZERO pitched roofs!):
      - Sweeping monolithic double-curved pearlescent hull shell overhanging a shaded sea veranda
      - Twin angled streamlined titanium tide-pylons plunging deeply to Z = -12.0 m underwater
      - Wrap-around curved panoramic sea-view glass bow revealing warm inhabited interior
      - Frameless glass balustrade & warm composite-cedar deck slats on cantilevered veranda
    """
    # 1. Twin Angled Streamlined Titanium Tide-Pylons plunging to Z = -12.0 m underwater!
    # Rear pylon anchored near +Y = +2.4m, twin forward-swept angled ocean pylons supporting keel
    for sx in (-3.65, 3.65):
        # Main sweeping seaward-angled hydrodynamic tide-pylon
        b.airfoil_pylon(
            p_top=(sx, 0.85, 0.35), p_bot=(sx * 1.14, 2.10, -12.0),
            chord_top=2.35, thick_top=0.82, chord_bot=3.10, thick_bot=1.18,
            segs=24, stations=10, yaw_rad=0.0, mat="hs3_titanium_satin",
        )
        # Forward diagonal cantilever strut curving up to support the overhanging bow veranda
        b.airfoil_pylon(
            p_top=(sx * 0.92, -2.55, 0.25), p_bot=(sx * 1.06, 0.85, -4.60),
            chord_top=1.18, thick_top=0.46, chord_bot=1.55, thick_bot=0.62,
            segs=20, stations=8, yaw_rad=0.0, mat="hs3_shell_slate",
        )
        # Anti-barnacle dark marine splash-zone collar rings around waterline (Z = -4.2..-2.4m)
        for cz in (-3.8, -2.2, -0.45):
            b.ring((sx * 1.05, 1.25 - cz * 0.08, cz), 1.52, 0.55, 0.26, "hs3_shell_slate", segs=20, bucket="mech")
    # Underwater transverse tie-beam & hydro-intake manifold connecting the twin tide-pylons
    b.beam((-3.95, 1.35, -3.40), (3.95, 1.35, -3.40), 0.58, 0.68, "hs3_shell_slate", bucket="macro_rib")
    b.cylinder((0.0, 1.35, -3.40), 0.72, 1.85, "hs3_titanium_satin", segs=18, bucket="smooth")
    b.ring((0.0, 1.35, -4.15), 0.82, 0.52, 0.24, "hs3_emissive_hydro_cyan", segs=18, bucket="raw")

    # 2. Cantilevered Sweeping Curved Sea-Platform Base & Shaded Bow Veranda Deck (Z = 0.0..0.55m)
    deck_rings: list[list[Vector]] = []
    # Smooth sculpted catamaran-hull bow curvature in XY from keel (-0.65m) to deck (+0.45m)
    for dz, r_x, r_y, y_sh in (
        (-0.68, 5.20, 3.10,  0.40),
        (-0.22, 6.45, 4.15, -0.15),
        ( 0.28, 7.05, 4.68, -0.45),
        ( 0.48, 7.12, 4.74, -0.48),
    ):
        deck_rings.append(_superellipse_ring(r_x, r_y, dz, segs=36, power=2.4, y_offset=y_sh))
    b.loft_rings(deck_rings, mat="hs3_shell_slate", bucket="hull_subd", cap_start=True, cap_end=True)

    # Flush outer pearlescent rub-rail skirt wrapping the cantilevered platform edge
    rub_r = [
        _superellipse_ring(7.16, 4.78, 0.14, segs=36, power=2.4, y_offset=-0.48),
        _superellipse_ring(7.18, 4.80, 0.50, segs=36, power=2.4, y_offset=-0.48),
    ]
    b.loft_rings(rub_r, mat="hs3_shell_pearl", bucket="hull_subd", cap_start=False, cap_end=False)
    # Warm composite-cedar deck inlay surface on the cantilevered ocean veranda
    b.cylinder((0.0, -0.48, 0.50), 4.45, 0.06, "hs3_warm_timber_trim", segs=32, bucket="raw")
    b.chamfer_box((0.0, -1.65, 0.50), (11.2, 4.65, 0.06), cut=1.25, mat="hs3_warm_timber_trim", bucket="raw")

    # 3. Seamless Sweeping Monolithic Pearlescent Composite Wave-Pod Shell (Z = 0.50..5.65m)
    # Sculpted as ONE continuous aerodynamic wave-crest carapace overhanging the bow veranda!
    shell_stations = [
        # (x, y_back, y_front_bot, y_front_roof, z_roof)
        (-6.45,  3.45, -1.55, -2.55, 3.65),
        (-5.65,  3.75, -2.25, -3.55, 4.58),
        (-3.80,  3.95, -2.65, -4.35, 5.28),
        (-1.60,  4.02, -2.80, -4.68, 5.56),
        ( 0.00,  4.05, -2.85, -4.78, 5.64),
        ( 1.60,  4.02, -2.80, -4.68, 5.56),
        ( 3.80,  3.95, -2.65, -4.35, 5.28),
        ( 5.65,  3.75, -2.25, -3.55, 4.58),
        ( 6.45,  3.45, -1.55, -2.55, 3.65),
    ]
    # Build seamless closed outer shell + overhanging roof brow by lofting curved C-arch profiles
    pod_rings: list[list[Vector]] = []
    for xs, yb, yfb, yfr, zr in shell_stations:
        # 20-point continuous smooth sculptural cross-section in YZ:
        # starts at front floor edge -> curves back along rear wall -> sweeps forward over overhanging brow!
        z_bot = 0.52
        z_mid = 0.5 * (z_bot + zr)
        pts_yz = [
            (yfb + 0.15, z_bot),
            (yb * 0.45,  z_bot),
            (yb * 0.94,  z_bot + 0.18),
            (yb,         z_bot + 0.85),
            (yb * 0.96,  z_mid + 0.35),
            (yb * 0.78,  zr - 0.52),
            (yb * 0.35,  zr - 0.12),
            (-0.45,      zr),
            (yfr * 0.48, zr - 0.06),
            (yfr * 0.86, zr - 0.24),
            (yfr,        zr - 0.52),
            (yfr * 0.92, zr - 0.72),
            (yfr * 0.56, zr - 0.64),
            (yfb + 0.15, zr - 0.58),
            (yfb + 0.35, z_mid),
        ]
        pod_rings.append([Vector((xs, py, pz)) for py, pz in pts_yz])
    b.loft_rings(pod_rings, mat="hs3_shell_pearl", bucket="hull_subd2", cap_start=True, cap_end=True)

    # Subtle sleek marine-teal livery accent line & 3 flush brushed-titanium dorsal ribs over the wave shell
    for rx in (-3.6, 0.0, 3.6):
        pts_rib = [
            Vector((rx,  3.98, 0.75)),
            Vector((rx,  4.06, 2.85)),
            Vector((rx,  2.95, 4.95)),
            Vector((rx,  0.40, 5.66)),
            Vector((rx, -2.35, 5.56)),
            Vector((rx, -4.42, 5.04)),
        ]
        b.sweep_polyline(pts_rib, radius=0.14, ring_segs=14, mat="hs3_titanium_satin", bucket="hull_subd")
    b.chamfer_box((0.0, 4.02, 1.42), (9.8, 0.14, 0.24), cut=0.04, mat="hs3_accent_teal", bucket="plate")

    # 4. Sweeping Curved Shuttered Sea-View Bow (-Y) + Warm Glowing Interior Hearth (ZERO glass!)
    n_arc = 16
    for i in range(n_arc):
        t0, t1 = i / n_arc, (i + 1) / n_arc
        a0 = math.radians(-58.0 + 116.0 * t0)
        a1 = math.radians(-58.0 + 116.0 * t1)
        am = 0.5 * (a0 + a1)
        rx_g, ry_g = 5.45, 2.75
        x0, y0 = math.sin(a0) * rx_g, -0.15 - math.cos(a0) * ry_g
        x1, y1 = math.sin(a1) * rx_g, -0.15 - math.cos(a1) * ry_g
        xm, ym = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        seg_l = math.hypot(x1 - x0, y1 - y0) * 1.03
        yaw = math.atan2(y1 - y0, x1 - x0)
        # Window height gently follows the wave-pod roof curve
        h_win = 3.25 + 0.55 * math.cos(am)
        z_c = 0.72 + h_win * 0.5
        # Recessed warm glowing interior backing (0.48m behind frame -> rich depth & golden twilight glow, ZERO glass!)
        ix, iy = math.sin(am) * (rx_g - 0.48), -0.15 - math.cos(am) * (ry_g - 0.48)
        b.box((ix, iy, z_c), (seg_l * 0.94, 0.06, h_win - 0.18), "hs3_window_glow_warm", bucket="raw", rot=(0.0, 0.0, yaw))
        # Upper sun-baffle shutter lip along curved transom
        b.box((xm, ym, 0.72 + h_win - 0.14), (seg_l * 0.98, 0.16, 0.08), "hs3_titanium_satin", bucket="mech", rot=(0.0, 0.0, yaw))
        # Slim structural titanium window mullions at intervals
        if i % 3 == 0:
            b.chamfer_box((x0, y0, z_c), (0.11, 0.24, h_win + 0.10), cut=0.025, mat="hs3_titanium_satin", bucket="mech",
                          rot=(0.0, 0.0, yaw))
    # Warm soffit ceiling downlight strips under the overhanging composite wave-brow!
    for lx in (-3.6, -1.8, 0.0, 1.8, 3.6):
        ly = -3.72 + 0.04 * (lx * lx)
        b.cylinder((lx, ly, 4.78 - 0.03 * (lx * lx)), 0.14, 0.04, "mk_emissive_warm", segs=12, bucket="raw")

    # 5. Open Tensioned-Cable & Titanium Veranda Balustrade along the Curved Ocean Bow (-Y, ZERO glass!)
    n_bal = 16
    for i in range(n_bal):
        t0, t1 = i / n_bal, (i + 1) / n_bal
        a0 = math.radians(-78.0 + 156.0 * t0)
        a1 = math.radians(-78.0 + 156.0 * t1)
        x0, y0 = math.sin(a0) * 6.82, -0.52 - math.cos(a0) * 4.46
        x1, y1 = math.sin(a1) * 6.82, -0.52 - math.cos(a1) * 4.46
        xm, ym = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        seg_l = math.hypot(x1 - x0, y1 - y0)
        yaw = math.atan2(y1 - y0, x1 - x0)
        # Base titanium clamping curb + twin stainless mid-cables + sleek top handrail (ZERO glass!)
        b.box((xm, ym, 0.58), (seg_l, 0.12, 0.14), "hs3_titanium_satin", bucket="mech", rot=(0.0, 0.0, yaw))
        for rz_c in (0.94, 1.28):
            b.tube((x0, y0, rz_c), (x1, y1, rz_c), 0.016, "mk_chrome", segs=8)
        b.tube((x0, y0, 1.62), (x1, y1, 1.62), 0.032, "hs3_titanium_satin", segs=10)
        if i % 4 == 0:
            b.box((x0, y0, 1.06), (0.07, 0.09, 1.08), "hs3_gunmetal_forged", bucket="fine", rot=(0.0, 0.0, yaw))

    # Integrated curved composite veranda lounge bench + warm marine storm lanterns
    b.chamfer_box((-3.8, -3.25, 0.82), (2.40, 0.72, 0.44), cut=0.10, mat="hs3_shell_pearl", bucket="plate",
                  rot=(0.0, 0.0, math.radians(-24.0)))
    b.chamfer_box((-3.8, -3.25, 1.06), (2.22, 0.60, 0.10), cut=0.03, mat="mk_upholstery", bucket="smooth",
                  rot=(0.0, 0.0, math.radians(-24.0)))
    # Flush rooftop dark-blue solar-skin collector strip integrated seamlessly into the wave crest
    b.chamfer_box((0.0, 0.45, 5.58), (7.60, 2.35, 0.10), cut=0.22, mat="mkf_solar_cell", bucket="plate")
    b.chamfer_box((0.0, 2.15, 5.42), (4.20, 0.68, 0.22), cut=0.08, mat="hs3_titanium_satin", bucket="mech")

    # Rear (+Y) Armored Pressurized Walkway Docking Portal (aligns seamlessly with coastal wave-break walkways, ZERO glass!)
    b.chamfer_box((0.0, 4.18, 2.12), (3.10, 0.88, 3.05), cut=0.26, mat="hs3_titanium_satin", bucket="macro_rib", axis="Y")
    b.chamfer_box((0.0, 4.54, 2.02), (2.15, 0.10, 2.38), cut=0.06, mat="hs3_shell_slate", bucket="plate", axis="Y")
    b.atlas_quad((0.0, 4.62, 3.36), 1.48, 0.36, atlas="signage", region="sector_07_transit", facing="+Y")

    # Wave 6D Tier-3 Coastal Hydro Pier Pod Porch, Desal Plumbing & Hatch Detailing (zero glass!)
    t3.add_bullnose_slat_bench_deck(b, center=(-3.8, -3.25, 1.02), length=2.28, depth=0.62, thick=0.045, slat_count=4, rot=(0.0, 0.0, math.radians(-24.0)), slat_mat="wood", palette=HS3_TIER3_PALETTE)
    t3.add_tufted_bolster_cushion(b, center=(-3.8, -3.25, 1.12), width=1.65, depth=0.52, thick=0.09, tufts_x=3, tufts_y=1, rot=(0.0, 0.0, math.radians(-24.0)), palette=HS3_TIER3_PALETTE)
    t3.add_compression_latch_handle(b, center=(+0.68, 4.60, 1.88), width=0.18, height=0.24, depth=0.042, rot=(0.0, 0.0, math.pi), palette=HS3_TIER3_PALETTE)
    t3.add_keypad_access_terminal(b, center=(-1.35, 4.60, 1.82), width=0.20, height=0.28, depth=0.05, rot=(0.0, 0.0, math.pi), palette=HS3_TIER3_PALETTE)
    t3.add_corrugated_ribbed_sheet_panel(b, center=(+3.45, 3.98, 2.35), width=2.20, height=1.25, depth=0.05, ribs=9, rot=(0.0, 0.0, math.pi), palette=HS3_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(-3.45, 3.92, 2.15), pipe_r=0.072, bend_r=0.20, rot=(0.0, 0.0, math.pi), palette=HS3_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(-3.45, 3.92, 1.38), radius=0.16, stem_h=0.14, rot=(-math.pi * 0.5, 0.0, 0.0), palette=HS3_TIER3_PALETTE)
    for sx in (-2.4, +2.4):
        t3.add_awning_tension_strut_and_grommet(b, p_wall=(sx, -2.55, 4.65), p_edge=(sx, -4.15, 4.88), strut_r=0.022, palette=HS3_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(b, center=(+5.65, -2.15, 1.66), radius=0.095, height=0.22, emitter_mat="emi_amber", palette=HS3_TIER3_PALETTE)


# ===========================================================================
# MODULE 9: `hs3_tidal_turbine_ring_12m`
# Half-submerged 12m sculptural titanium tidal-generator ring w/ glowing cyan hydro-blades
# ===========================================================================
def build_hs3_tidal_turbine_ring_12m(b: HomesteadV3Builder) -> None:
    """12m sculptural half-submerged titanium tidal-generator ring (pivot Z=0.0 = waterline!)."""
    R_out = 6.05
    R_in = 4.65
    n_seg = 40

    # 1. Sculpted toroidal-airfoil outer hydrodynamic composite & titanium shroud ring (vertical in XZ plane!)
    # Pivot Z = 0.0 sits cleanly at ocean waterline so Z in [-6.0..0.0] is submerged and [0.0..+6.0] arcs above sea!
    shroud_rings: list[list[Vector]] = []
    for i in range(n_seg + 1):
        a = 2.0 * math.pi * i / n_seg
        ca, sa = math.cos(a), math.sin(a)
        # Smooth teardrop-airfoil cross-section along Y (flow direction)
        sec_pts: list[Vector] = []
        for j in range(16):
            ja = 2.0 * math.pi * j / 16
            # Radial offset & axial (Y) chord
            r_loc = 0.5 * (R_out + R_in) + math.cos(ja) * (0.5 * (R_out - R_in))
            y_loc = math.sin(ja) * 1.45 * (0.86 + 0.14 * math.cos(ja))
            sec_pts.append(Vector((ca * r_loc, y_loc, sa * r_loc)))
        shroud_rings.append(sec_pts)
    b.loft_rings(shroud_rings, mat="hs3_shell_pearl", bucket="hull_subd2", cap_start=False, cap_end=False)

    # Brushed-titanium leading & trailing shroud trim bands + glowing cyan inner hydro-induction ring!
    for sy in (-1.38, 1.38):
        b.ring((0.0, sy, 0.0), R_out - 0.36, R_in + 0.24, 0.22, "hs3_titanium_satin", segs=36, bucket="mech",
               rot=(math.pi * 0.5, 0.0, 0.0))
    b.ring((0.0, 0.0, 0.0), R_in + 0.14, R_in - 0.04, 0.36, "hs3_emissive_hydro_cyan", segs=36, bucket="raw",
           rot=(math.pi * 0.5, 0.0, 0.0))

    # 2. Central Submerged Titanium Generator Nacelle & 8 Curved Hydro-Turbine Rotor Blades!
    nac_prof = [
        (0.08, -2.45), (0.68, -2.05), (1.08, -1.15), (1.16, 0.0),
        (1.08,  1.15), (0.68,  2.05), (0.08,  2.45),
    ]
    b.lathe(nac_prof, segs=24, mat="hs3_shell_slate", bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    b.ring((0.0, 0.0, 0.0), 1.24, 1.08, 0.55, "hs3_titanium_satin", segs=24, bucket="mech",
           rot=(math.pi * 0.5, 0.0, 0.0))
    for i in range(8):
        a = i * math.pi * 0.25
        b.push_xform(Matrix.Rotation(a, 4, "Y"))
        # Twisted sculptural hydrofoil turbine blade spanning hub (R=1.1m) -> inner ring (R=4.55m)
        blade_rings: list[list[Vector]] = []
        for s in range(7):
            t = s / 6.0
            rx = 1.05 + t * 3.50
            chord = 0.85 - 0.30 * t
            thick = 0.18 - 0.08 * t
            twist = math.radians(32.0 - 18.0 * t)
            ct, st = math.cos(twist), math.sin(twist)
            ring = []
            for k in range(10):
                ka = 2.0 * math.pi * k / 10
                ly = math.cos(ka) * chord * 0.5
                lz = math.sin(ka) * thick * 0.5
                ring.append(Vector((rx, ly * ct - lz * st, ly * st + lz * ct)))
            blade_rings.append(ring)
        b.loft_rings(blade_rings, mat="hs3_titanium_satin", bucket="hull_subd", cap_start=True, cap_end=True)
        # Glowing cyan hydrodynamic leading-edge strip along each rotor blade!
        b.tube((1.20, -0.36, 0.18), (4.42, -0.22, 0.06), 0.055, "hs3_emissive_hydro_cyan", segs=8, bucket="raw")
        b.pop_xform()

    # 3. Twin Deep Sea-Floor Mooring Pylons & Waterline Stabilizer Pontoons (plunging to Z = -12.0m)
    for sx in (-6.15, 6.15):
        b.airfoil_pylon(
            p_top=(sx, 0.0, 1.45), p_bot=(sx * 1.12, 0.0, -12.0),
            chord_top=2.85, thick_top=0.92, chord_bot=3.40, thick_bot=1.22,
            segs=20, stations=8, yaw_rad=0.0, mat="hs3_shell_slate",
        )
        # Buoyant pearlescent marine fender collar right at waterline (Z = 0.0)
        b.chamfer_box((sx, 0.0, 0.18), (1.35, 3.60, 0.72), cut=0.22, mat="hs3_shell_pearl", bucket="macro_hull")
        b.box((sx, 0.0, 0.24), (1.42, 2.85, 0.16), "hs3_accent_teal", bucket="fine")
        b.sphere((sx, -1.65, 0.75), 0.11, "mk_emissive_amber", u_segs=10, v_segs=8, bucket="raw")

    # 4. Upper Crown Maintenance Deck & Telemetry Control Cabinet at Z = +6.05m
    b.chamfer_box((0.0, 0.0, R_out + 0.18), (3.40, 2.15, 0.24), cut=0.24, mat="hs3_titanium_satin", bucket="plate")
    b.chamfer_box((0.0, 0.42, R_out + 0.92), (1.65, 0.85, 1.32), cut=0.14, mat="hs3_shell_pearl", bucket="plate")
    b.atlas_quad((0.0, -0.02, R_out + 1.02), 0.88, 0.62, atlas="ui", region="power_grid", facing="-Y")
    # Crown marine navigation strobe beacon
    b.cylinder((0.0, 0.42, R_out + 1.85), 0.12, 0.56, "hs3_gunmetal_forged", segs=10, bucket="mech")
    b.sphere((0.0, 0.42, R_out + 2.22), 0.14, "hs3_emissive_hydro_cyan", u_segs=12, v_segs=8, bucket="raw")

    # Wave 6D Tier-3 Tidal Turbine Crown Switchgear, Heatsink, Valves & Mooring Hardware
    t3.add_industrial_toggle_breaker_panel(b, center=(-0.95, 0.0, R_out + 0.92), width=0.44, height=0.30, rot=(0.0, 0.0, -math.pi * 0.5), palette=HS3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+0.95, 0.0, R_out + 0.92), width=0.34, height=0.26, depth=0.10, rot=(0.0, 0.0, math.pi * 0.5), palette=HS3_TIER3_PALETTE)
    t3.add_cooling_fin_heatsink_block(b, center=(0.0, 0.88, R_out + 0.92), width=0.92, depth=0.14, height=0.62, fin_count=14, rot=(0.0, 0.0, math.pi), palette=HS3_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(b, center=(0.0, 0.42, R_out + 2.02), radius=0.14, height=0.32, emitter_mat="emi_cyan", palette=HS3_TIER3_PALETTE)
    for sx in (-6.15, 6.15):
        t3.add_machined_anchor_flange(b, center=(sx, 0.0, 0.54), outer_r=0.46, inner_r=0.24, height=0.10, palette=HS3_TIER3_PALETTE)
        t3.add_flanged_pipe_elbow_manifold(b, center=(sx, +1.05, 0.82), pipe_r=0.072, bend_r=0.20, palette=HS3_TIER3_PALETTE)
        t3.add_rotary_handwheel_valve(b, center=(sx, -1.05, 0.72), radius=0.16, stem_h=0.14, palette=HS3_TIER3_PALETTE)


# ===========================================================================
# MODULE 10: `hs3_coastal_wavebreak_walkway_12m`
# Sweeping covered composite sea-walkway w/ wind-ribbed roof overhang, open railing & lanterns
# ===========================================================================
def build_hs3_coastal_wavebreak_walkway_12m(b: HomesteadV3Builder) -> None:
    """12m sweeping covered composite coastal walkway along X w/ aerodynamic spray canopy & ocean piers."""
    L = 12.0
    W = 3.80

    # 1. Streamlined deck box-girder + warm composite-cedar deck slats (Z = 0.0)
    b.chamfer_box((0.0, 0.0, -0.32), (L, W, 0.64), cut=0.16, mat="hs3_shell_slate", bucket="macro_hull")
    b.chamfer_box((0.0, 0.0, 0.04), (L, W - 0.36, 0.08), cut=0.06, mat="hs3_warm_timber_trim", bucket="plate")
    # Recessed continuous marine-cyan floor edge guide strip along both walkway curbs
    for sy in (-W * 0.44, W * 0.44):
        b.box((0.0, sy, 0.09), (L - 0.30, 0.06, 0.03), "hs3_emissive_hydro_cyan", bucket="raw")
    # Clean pearlescent side deck fascia skirts
    for sy in (-1.0, 1.0):
        b.box((0.0, sy * (W * 0.50 + 0.04), -0.18), (L, 0.14, 0.46), "hs3_shell_pearl", bucket="plate")
        b.box((0.0, sy * (W * 0.50 + 0.08), -0.26), (L, 0.06, 0.12), "hs3_accent_teal", bucket="fine")

    # 2. Twin Streamlined Titanium Ocean Support Piers plunging deeply to Z = -12.0m!
    for px in (-4.2, 4.2):
        b.airfoil_pylon(
            p_top=(px, 0.0, -0.45), p_bot=(px, 0.0, -12.0),
            chord_top=3.20, thick_top=0.88, chord_bot=3.85, thick_bot=1.18,
            segs=20, stations=8, yaw_rad=0.0, mat="hs3_titanium_satin",
        )
        b.ring((px, 0.0, -2.8), 1.65, 0.45, 0.24, "hs3_shell_slate", segs=18, bucket="mech")

    # 3. Sweeping Aerodynamic Wind-Ribbed Composite Spray-Shield Canopy (curving up from +Y over walkway!)
    n_c = 14
    canopy_rings: list[list[Vector]] = []
    for ix in range(7):
        xs = -L * 0.5 + (ix / 6.0) * L
        # Gentle organic wave undulation along the canopy edge
        wave_z = 0.14 * math.sin((ix / 6.0) * math.pi)
        ring: list[Vector] = []
        # Outer & inner contour of the curved C-wing canopy in YZ (open toward sea -Y!)
        outer_yz = [
            ( 1.98, 0.08), ( 2.12, 1.35), ( 1.98, 2.55), ( 1.42, 3.38 + wave_z),
            ( 0.25, 3.74 + wave_z), (-1.15, 3.68 + wave_z), (-2.18, 3.36 + wave_z),
        ]
        inner_yz = [
            (-2.06, 3.16 + wave_z), (-1.08, 3.44 + wave_z), ( 0.22, 3.48 + wave_z),
            ( 1.24, 3.14 + wave_z), ( 1.72, 2.40), ( 1.84, 1.30), ( 1.72, 0.08),
        ]
        for py, pz in outer_yz + inner_yz:
            ring.append(Vector((xs, py, pz)))
        canopy_rings.append(ring)
    b.loft_rings(canopy_rings, mat="hs3_shell_pearl", bucket="hull_subd2", cap_start=True, cap_end=True)

    # 6 Sculptural Brushed-Titanium External C-Arch Structural Ribs + Hanging Warm Deck Lanterns!
    for rx in (-5.0, -3.0, -1.0, 1.0, 3.0, 5.0):
        pts_arch = [
            Vector((rx,  1.92, 0.05)),
            Vector((rx,  2.16, 1.40)),
            Vector((rx,  1.96, 2.62)),
            Vector((rx,  1.38, 3.46)),
            Vector((rx,  0.15, 3.84)),
            Vector((rx, -1.25, 3.76)),
            Vector((rx, -2.18, 3.40)),
        ]
        b.sweep_polyline(pts_arch, radius=0.11, ring_segs=14, mat="hs3_titanium_satin", bucket="hull_subd")

    # 3 Sculpted Hanging Warm Marine Deck Lanterns suspended under the overhanging canopy!
    for lx in (-4.0, 0.0, 4.0):
        b.tube((lx, -0.55, 3.48), (lx, -0.55, 2.95), 0.022, "hs3_gunmetal_forged", segs=8)
        b.cylinder((lx, -0.55, 2.92), 0.24, 0.12, "hs3_shell_slate", segs=16, bucket="mech", r_top=0.10)
        b.cylinder((lx, -0.55, 2.74), 0.12, 0.26, "mk_emissive_warm", segs=16, bucket="raw", r_top=0.10)
        b.ring((lx, -0.55, 2.66), 0.16, 0.13, 0.03, "hs3_titanium_satin", segs=16, bucket="fine")

    # 4. Open Stainless Cable & Titanium Sea-Railing along the open ocean side (-Y, ZERO glass!)
    for gi in range(6):
        gx = -5.0 + gi * 2.0
        b.box((gx, -1.78, 0.14), (1.96, 0.12, 0.14), "hs3_titanium_satin", bucket="mech")
        b.box((gx - 0.98, -1.78, 0.64), (0.07, 0.09, 1.04), "hs3_gunmetal_forged", bucket="fine")
    for rz_w in (0.48, 0.84):
        b.tube((-L * 0.5, -1.78, rz_w), (L * 0.5, -1.78, rz_w), 0.016, "mk_chrome", segs=8)
    b.tube((-L * 0.5, -1.78, 1.18), (L * 0.5, -1.78, 1.18), 0.034, "hs3_titanium_satin", segs=12)

    # Wave 6D Tier-3 Coastal Wavebreak Walkway Timber Slats, Tension Struts, Storm Panels & Lantern Hardware (zero glass!)
    for bx in (-3.8, 0.0, +3.8):
        t3.add_corrugated_ribbed_sheet_panel(b, center=(bx, +1.74, 1.48), width=2.40, height=1.45, depth=0.05, ribs=10, palette=HS3_TIER3_PALETTE)
        t3.add_awning_tension_strut_and_grommet(b, p_wall=(bx, +1.62, 2.95), p_edge=(bx, -1.75, 3.25), strut_r=0.022, palette=HS3_TIER3_PALETTE)
        t3.add_gusset_bracket_rib(b, center=(bx, +1.72, 0.25), length=0.34, height=0.36, rot=(0.0, 0.0, -math.pi * 0.5), palette=HS3_TIER3_PALETTE)
    for sx in (-4.8, +4.8):
        t3.add_cable_gland_junction_box(b, center=(sx, +1.72, 1.52), width=0.34, height=0.26, depth=0.10, palette=HS3_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx, -1.78, 1.24), radius=0.09, height=0.22, emitter_mat="emi_amber", palette=HS3_TIER3_PALETTE)
        t3.add_recessed_hex_bolt_plate(b, center=(sx, -1.78, 0.24), width=0.32, height=0.24, rot=(math.pi * 0.5, 0.0, 0.0), palette=HS3_TIER3_PALETTE)
    t3.add_architectural_coping_drip_trim(b, center=(0.0, -1.96, 3.24), length=11.4, width=0.28, height=0.09, joints=4, palette=HS3_TIER3_PALETTE)
    t3.add_rivet_seam_strip(b, p0=(-5.6, +1.80, 0.55), p1=(+5.6, +1.80, 0.55), width=0.055, pitch=0.18, up=(0.0, -1.0, 0.0), palette=HS3_TIER3_PALETTE)


# ===========================================================================
# MODULE 11: `hs3_aquaculture_dock_16m`
# Floating hexagonal kelp/fish-farm research quay w/ illuminated underwater pens & davit crane
# ===========================================================================
def build_hs3_aquaculture_dock_16m(b: HomesteadV3Builder) -> None:
    """16m hexagonal coastal aquaculture quay w/ illuminated underwater cultivation pens, davit & locker."""
    R = 8.0

    # 1. Buoyant Hexagonal Composite Pontoon Perimeter Frame (leaving central twin sea-wells open!)
    # Outer 6-sided buoyant ring pontoon (Z = -0.85..+0.42m)
    b.ring((0.0, 0.0, -0.22), R + 0.35, R - 2.35, 1.24, "hs3_shell_slate", segs=6, bucket="macro_hull")
    b.ring((0.0, 0.0,  0.42), R + 0.25, R - 2.25, 0.14, "hs3_shell_pearl", segs=6, bucket="plate")
    b.ring((0.0, 0.0,  0.48), R - 0.15, R - 2.15, 0.06, "hs3_warm_timber_trim", segs=6, bucket="raw")
    # Center cross-pier dividing the open interior into TWO recessed illuminated aquaculture sea-pens!
    b.chamfer_box((0.0, 0.0, 0.12), (2.25, R * 1.42, 0.72), cut=0.14, mat="hs3_shell_pearl", bucket="macro_rib")
    b.box((0.0, 0.0, 0.50), (1.85, R * 1.32, 0.06), "hs3_warm_timber_trim", bucket="raw")

    # 6 Deep Mooring Anchor Pilings & Marine Corner Bollards (plunging to Z = -12.0m)
    for i in range(6):
        a = i * math.pi / 3.0
        px, py = math.cos(a) * (R + 0.15), math.sin(a) * (R + 0.15)
        b.cylinder((px, py, -5.60), 0.44, 12.80, "hs3_titanium_satin", segs=16, bucket="smooth")
        b.ring((px, py, 0.55), 0.58, 0.42, 0.22, "hs3_accent_teal", segs=16, bucket="mech")
        b.cylinder((px, py, 1.15), 0.26, 0.72, "hs3_gunmetal_forged", segs=12, bucket="mech")
        b.sphere((px, py, 1.56), 0.13, "mk_emissive_amber", u_segs=10, v_segs=8, bucket="raw")
        # Curved protective marine mooring bumpers along hexagonal flats
        a2 = (i + 1) * math.pi / 3.0
        mx, my = 0.5 * (math.cos(a) + math.cos(a2)) * (R + 0.28), 0.5 * (math.sin(a) + math.sin(a2)) * (R + 0.28)
        b.chamfer_box((mx, my, -0.05), (4.60, 0.42, 0.54), cut=0.10, mat="hs3_gunmetal_forged", bucket="mech",
                      rot=(0.0, 0.0, a + math.pi * 2.0 / 3.0))

    # 2. Dual Recessed Illuminated Underwater Cultivation Pens (X = -3.35m and +3.35m)
    for sx in (-3.35, 3.35):
        # Submerged glowing cyan-turquoise hydro-cultivation frame & light-wells!
        b.ring((sx, 0.0, -0.42), 2.38, 2.05, 0.28, "hs3_titanium_satin", segs=8, bucket="mech")
        b.ring((sx, 0.0, -0.85), 2.28, 2.02, 0.24, "hs3_emissive_hydro_cyan", segs=8, bucket="raw")
        b.ring((sx, 0.0, -1.95), 2.15, 1.85, 0.22, "hs3_emissive_hydro_cyan", segs=8, bucket="raw")
        # Submerged suspended kelp / bioluminescent sea-flora cultivation lines
        for ki in range(4):
            ka = ki * math.pi * 0.5 + math.pi * 0.25
            kx, ky = sx + math.cos(ka) * 1.15, math.sin(ka) * 1.15
            b.tube((kx, ky, -0.35), (kx, ky, -2.40), 0.035, "hs3_titanium_satin", segs=8)
            b.foliage_cluster((kx, ky, -0.58), radius=0.68, n_leaves=20, seed=int(abs(sx) * 10 + ki),
                              leaf_len=0.54, leaf_w=0.18)
        # Low safety perimeter titanium curb & recessed light strips around the open water pen
        b.ring((sx, 0.0, 0.52), 2.48, 2.34, 0.16, "hs3_titanium_satin", segs=8, bucket="mech")
        b.ring((sx, 0.0, 0.46), 2.36, 2.30, 0.06, "hs3_emissive_hydro_cyan", segs=8, bucket="raw")

    # 3. Sleek Articulated Marine Davit Hoist Crane on Center Pier (Z = 0.48..5.8m)
    b.cylinder((0.0, -2.65, 1.15), 0.62, 1.35, "hs3_shell_slate", segs=18, bucket="macro_rib")
    b.cylinder((0.0, -2.65, 2.05), 0.42, 0.62, "hs3_titanium_satin", segs=16, bucket="mech")
    # Swept aerodynamic davit boom arching over the West cultivation pen
    boom_pts = [
        Vector((0.0, -2.65, 2.15)),
        Vector((-0.55, -2.10, 4.15)),
        Vector((-1.95, -1.20, 5.45)),
        Vector((-3.35, -0.35, 5.25)),
    ]
    b.sweep_polyline(boom_pts, radius=0.22, ring_segs=12, mat="hs3_shell_pearl", bucket="smooth")
    b.tube((0.0, -2.35, 1.65), (-1.15, -1.75, 4.45), 0.11, "hs3_gunmetal_forged", segs=12)
    b.tube((-1.15, -1.75, 4.45), (-1.55, -1.48, 4.95), 0.065, "mk_chrome", segs=12)
    # Hoist cable & suspended titanium aquaculture harvest basket frame hovering over the water pen
    b.tube((-3.35, -0.35, 5.20), (-3.35, -0.35, 2.15), 0.025, "mk_chrome", segs=8)
    b.ring((-3.35, -0.35, 1.95), 0.72, 0.62, 0.12, "hs3_accent_teal", segs=12, bucket="mech")

    # 4. Rounded Composite Research & Equipment Locker Pod (+Y pier head)
    locker_rings = [
        _arch_section_ring(-2.15, 1.48, 0.48, 3.08, segs=28, shoulder_pow=2.6, bottom_taper=0.92),
        _arch_section_ring( 0.00, 1.56, 0.48, 3.24, segs=28, shoulder_pow=2.6, bottom_taper=0.92),
        _arch_section_ring( 2.15, 1.48, 0.48, 3.08, segs=28, shoulder_pow=2.6, bottom_taper=0.92),
    ]
    b.push_xform(Matrix.Translation(Vector((0.0, 5.85, 0.0))))
    b.loft_rings(locker_rings, mat="hs3_shell_pearl", bucket="hull_subd2", cap_start=True, cap_end=True)
    b.chamfer_box((0.0, -1.52, 1.75), (2.20, 0.24, 1.38), cut=0.14, mat="hs3_gunmetal_forged", bucket="plate")
    b.atlas_quad((-0.52, -1.65, 1.82), 0.86, 0.68, atlas="ui", region="hydroponic", facing="-Y")
    b.atlas_quad((+0.52, -1.65, 1.82), 0.86, 0.68, atlas="ui", region="weather_atmo", facing="-Y")
    b.atlas_quad((0.0, -1.58, 2.74), 1.65, 0.38, atlas="signage", region="hydro_dome_a", facing="-Y")
    b.pop_xform()

    # Wave 6D Tier-3 Aquaculture Quay Marine Cleats, Davit Hydraulic, Seawater Pump & Locker Detailing
    for sx in (-1.0, 1.0):
        t3.add_tie_down_d_ring_recess(b, center=(sx * 6.55, 0.0, 0.51), size=0.28, depth=0.044, palette=HS3_TIER3_PALETTE)
        t3.add_tie_down_d_ring_recess(b, center=(sx * 3.35, -5.85, 0.51), size=0.28, depth=0.044, palette=HS3_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 4.0, -6.92, 1.54), radius=0.10, height=0.24, emitter_mat="emi_amber", palette=HS3_TIER3_PALETTE)
    t3.add_telescoping_hydraulic_piston(b, p0=(0.0, -2.35, 1.65), p1=(-1.55, -1.48, 4.95), barrel_r=0.088, extend_frac=0.42, palette=HS3_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(+0.68, +2.65, 1.15), pipe_r=0.075, bend_r=0.20, palette=HS3_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(+0.68, +2.65, 0.78), radius=0.17, stem_h=0.15, palette=HS3_TIER3_PALETTE)
    t3.add_braided_hose_loom(b, p0=(+0.68, +2.65, 1.05), p1=(+0.95, +3.45, 0.72), p2=(+0.95, +4.05, 0.72), p3=(+0.68, +4.45, 1.05), radius=0.026, strands=2, palette=HS3_TIER3_PALETTE)
    t3.add_corrugated_ribbed_sheet_panel(b, center=(0.0, 7.36, 1.85), width=2.40, height=1.35, depth=0.055, ribs=10, rot=(0.0, 0.0, math.pi), palette=HS3_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-1.55, 4.30, 1.48), width=0.44, height=0.30, palette=HS3_TIER3_PALETTE)
    t3.add_keypad_access_terminal(b, center=(+1.55, 4.30, 1.48), width=0.20, height=0.28, palette=HS3_TIER3_PALETTE)


# ===========================================================================
# MODULE 12: `hs3_coastal_lighthouse_beacon_26m`
# 26m sweeping tapered curved titanium sea-spire w/ glowing cyan/amber holographic crown
# ===========================================================================
def build_hs3_coastal_lighthouse_beacon_26m(b: HomesteadV3Builder) -> None:
    """26m sweeping tapered curved titanium-and-pearl sea-spire w/ orbital-approach holographic lantern."""
    # 1. Heavy 8-Buttress Flared Cliffside / Sea-Rock Anchoring Skirt (Z = -6.0..+4.2m)
    skirt_prof = [
        (5.45, -6.00), (4.85, -2.00), (4.35, 0.00), (3.80, 1.65), (3.15, 3.45), (2.65, 4.40),
    ]
    b.lathe(skirt_prof, segs=24, mat="hs3_shell_slate", bucket="smooth")
    for i in range(8):
        a = i * math.pi * 0.25
        b.push_xform(Matrix.Rotation(a, 4, "Z"))
        pts_claw = [(5.65, -6.0), (5.10, -1.0), (4.35, 1.25), (3.25, 4.20), (2.45, 4.20), (3.80, -6.0)]
        b.extrude_poly(pts_claw, 0.48, axis="Y", center=(0.0, 0.0, 0.0), mat="hs3_titanium_satin", bucket="macro_rib")
        b.pop_xform()

    # 2. Sweeping Tapered Curved Monolithic Pearlescent Sea-Spire Shaft (Z = 4.0..21.8m)
    spire_rings: list[list[Vector]] = []
    n_st = 20
    for i in range(n_st + 1):
        t = i / n_st
        z = 4.0 + t * 17.80
        # Graceful sculptural S-lean & flare right below the lantern gallery
        r = 2.65 * (1.0 - 0.56 * (t ** 0.72)) + 0.42 * (t ** 4.0)
        x_curve = 0.65 * math.sin(t * math.pi * 0.85)
        ring: list[Vector] = []
        for s in range(28):
            a = 2.0 * math.pi * s / 28
            # Subtle 3-lobe hydrodynamic triangular-rounded cross-section that twists gently 45 deg up!
            tw = t * math.radians(48.0)
            lobe = 1.0 + 0.08 * math.cos(3.0 * (a - tw))
            ring.append(Vector((x_curve + math.cos(a) * r * lobe, math.sin(a) * r * lobe, z)))
        spire_rings.append(ring)
    b.loft_rings(spire_rings, mat="hs3_shell_pearl", bucket="hull_subd2", cap_start=True, cap_end=True)

    # Three Sweeping Helical Brushed-Titanium Exo-Ribs & Recessed Cyan Beacon Channels climbing the spire!
    for ri in range(3):
        a0 = ri * 2.0 * math.pi / 3.0
        pts_rib: list[Vector] = []
        pts_glow: list[Vector] = []
        for i in range(18):
            t = i / 17.0
            z = 4.2 + t * 17.4
            r = 2.65 * (1.0 - 0.56 * (t ** 0.72)) + 0.42 * (t ** 4.0)
            xc = 0.65 * math.sin(t * math.pi * 0.85)
            ang = a0 + t * math.radians(48.0)
            pts_rib.append(Vector((xc + math.cos(ang) * (r * 1.12), math.sin(ang) * (r * 1.12), z)))
            pts_glow.append(Vector((xc + math.cos(ang) * (r * 1.04), math.sin(ang) * (r * 1.04), z)))
        b.sweep_polyline(pts_rib, radius=0.18, ring_segs=14, mat="hs3_titanium_satin", bucket="hull_subd")
        b.sweep_polyline(pts_glow, radius=0.065, ring_segs=10, mat="hs3_emissive_hydro_cyan", bucket="raw")

    # Track M1: Bolted brushed-titanium compression collar rings every ~3.2m up the sea-spire,
    # vertical power/coolant conduit chase & recessed armored base service hatch!
    for t_c in (0.14, 0.32, 0.50, 0.68, 0.86):
        zc = 4.0 + t_c * 17.80
        rc = 2.65 * (1.0 - 0.56 * (t_c ** 0.72)) + 0.42 * (t_c ** 4.0)
        xc = 0.65 * math.sin(t_c * math.pi * 0.85)
        b.ring((xc, 0.0, zc), rc * 1.16, rc * 0.96, 0.34, "hs3_titanium_satin", segs=24, bucket="mech")
        b.ring((xc, 0.0, zc + 0.22), rc * 1.18, rc * 1.08, 0.10, "hs3_accent_teal", segs=24, bucket="fine")
        for li in range(6):
            la = li * math.pi / 3.0
            b.chamfer_box((xc + math.cos(la) * (rc * 1.18), math.sin(la) * (rc * 1.18), zc),
                          (0.28, 0.28, 0.52), cut=0.04, mat="hs3_gunmetal_forged", bucket="mech", rot=(0.0, 0.0, la))
    # Armored base service hatch & exhaust vent on -Y skirt + vertical power conduit riser
    b.push_xform(gdl.wall_frame_from_axis((0.0, -3.75, 1.55), facing="-Y", slope_deg=18.0))
    gdl.add_armored_service_hatch(b, center=(0.0, -0.22, 0.0), width=1.85, height=2.45, pal=gdl.HOMESTEAD_V3_PAL)
    b.pop_xform()
    b.push_xform(gdl.wall_frame_from_axis((0.0, +3.75, 1.65), facing="+Y", slope_deg=18.0))
    gdl.add_recessed_louver_bay(b, 2.2, 1.6, center=(0.0, -0.24, 0.2), depth=0.45, slats=4, pal=gdl.HOMESTEAD_V3_PAL)
    b.pop_xform()
    conduit_pts = [
        Vector((0.65 * math.sin((k / 14.0) * math.pi * 0.85),
                -(2.65 * (1.0 - 0.56 * ((k / 14.0) ** 0.72)) + 0.42 * ((k / 14.0) ** 4.0)) * 1.12,
                4.2 + (k / 14.0) * 17.2))
        for k in range(15)
    ]
    b.sweep_polyline(conduit_pts, radius=0.11, ring_segs=10, mat="hs3_gunmetal_forged", bucket="smooth")

    # 3. Cantilevered Orbital-Approach Lighthouse Lantern Crown & Holographic Rings (Z = 21.6..26.5m — ZERO glass!)
    cx_top = 0.65 * math.sin(math.pi * 0.85)
    # Swept flared gallery deck
    b.cylinder((cx_top, 0.0, 21.75), 1.85, 0.65, "hs3_shell_slate", segs=28, bucket="macro_rib", r_top=3.05)
    b.ring((cx_top, 0.0, 22.15), 3.12, 2.72, 0.24, "hs3_titanium_satin", segs=28, bucket="mech")
    # Open titanium gallery guardrail rings + stanchions (replaces translucent hs3_glass_clear!)
    for gz_r in (22.58, 22.90, 23.22):
        b.ring((cx_top, 0.0, gz_r), 3.06, 2.96, 0.06, "hs3_titanium_satin", segs=28, bucket="fine")
    for gi in range(12):
        ga = gi * 2.0 * math.pi / 12.0
        b.box((cx_top + math.cos(ga) * 3.00, math.sin(ga) * 3.00, 22.72), (0.08, 0.08, 0.98), "hs3_gunmetal_forged", bucket="fine", rot=(0.0, 0.0, ga))
    # Open armored Fresnel beacon cage framing the blazing cyan/amber emitter core (ZERO glass!)
    for fz_c in (22.65, 23.55, 24.45):
        b.ring((cx_top, 0.0, fz_c), 1.76, 1.62, 0.10, "hs3_titanium_satin", segs=24, bucket="mech")
    b.cylinder((cx_top, 0.0, 23.55), 0.92, 2.15, "hs3_emissive_hydro_cyan", segs=20, bucket="raw")
    b.ring((cx_top, 0.0, 23.55), 1.28, 1.04, 0.42, "mk_emissive_amber", segs=24, bucket="raw")
    # 6 Sleek curved lantern canopy struts
    for i in range(6):
        a = i * math.pi / 3.0
        b.beam((cx_top + math.cos(a) * 1.82, math.sin(a) * 1.82, 22.18),
               (cx_top + math.cos(a) * 1.65, math.sin(a) * 1.65, 25.05), 0.14, 0.18, "hs3_titanium_satin", bucket="mech")
    # Dual canted orbital-approach holographic emitter halo rings orbiting the crown!
    b.ring((cx_top, 0.0, 23.85), 3.85, 3.55, 0.16, "hs3_titanium_satin", segs=32, bucket="mech",
           rot=(math.radians(16.0), math.radians(-10.0), 0.0))
    b.ring((cx_top, 0.0, 23.85), 3.58, 3.46, 0.10, "hs3_emissive_hydro_cyan", segs=32, bucket="raw",
           rot=(math.radians(16.0), math.radians(-10.0), 0.0))
    b.ring((cx_top, 0.0, 24.35), 2.95, 2.78, 0.12, "mk_emissive_amber", segs=32, bucket="raw",
           rot=(math.radians(-14.0), math.radians(12.0), 0.0))
    # Sculpted aerodynamic crown cap & slender orbital transponder needle to Z = 26.8m
    b.cylinder((cx_top, 0.0, 25.15), 2.18, 0.45, "hs3_shell_pearl", segs=24, bucket="smooth", r_top=0.85)
    b.cylinder((cx_top, 0.0, 26.05), 0.24, 1.55, "hs3_titanium_satin", segs=12, bucket="smooth", r_top=0.05)
    b.sphere((cx_top, 0.0, 26.86), 0.16, "mk_emissive_amber", u_segs=12, v_segs=8, bucket="raw")

    # Wave 6D Tier-3 Coastal Lighthouse Base Hatch, Ballast Heatsink, Valves & Gallery Beacons (zero glass!)
    t3.add_compression_latch_handle(b, center=(+0.68, -3.96, 1.55), width=0.20, height=0.26, depth=0.045, palette=HS3_TIER3_PALETTE)
    t3.add_keypad_access_terminal(b, center=(-1.12, -3.92, 1.55), width=0.22, height=0.32, palette=HS3_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-2.15, -3.25, 1.48), width=0.46, height=0.32, rot=(0.0, 0.0, math.radians(-30.0)), palette=HS3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+2.15, -3.25, 1.48), width=0.36, height=0.28, depth=0.11, rot=(0.0, 0.0, math.radians(30.0)), palette=HS3_TIER3_PALETTE)
    t3.add_cooling_fin_heatsink_block(b, center=(cx_top, -2.25, 22.55), width=0.88, depth=0.16, height=0.52, fin_count=14, palette=HS3_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(+3.25, -1.65, 1.95), pipe_r=0.085, bend_r=0.24, palette=HS3_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(+3.25, -1.65, 1.25), radius=0.18, stem_h=0.16, rot=(0.0, math.pi * 0.5, 0.0), palette=HS3_TIER3_PALETTE)
    for sx in (-1.0, 1.0):
        t3.add_fresnel_strobe_beacon(b, center=(cx_top + sx * 2.75, 0.0, 23.26), radius=0.11, height=0.26, emitter_mat="emi_amber", palette=HS3_TIER3_PALETTE)


# ===========================================================================
# MODULE 13: `hs3_homestead_courtyard_pergola_10m`
# Curved titanium structural arches + tensioned catenary woven shade sails + bench & herb planter
# ===========================================================================
def build_hs3_homestead_courtyard_pergola_10m(b: HomesteadV3Builder) -> None:
    """10m x 6m x 3.8m curved titanium-ribbed shade pergola w/ catenary canvas sails, bench & herbs."""
    # 1. Four Sculpted Curved Sweeping Titanium Structural Arches along X = -4.6, -1.55, +1.55, +4.6m
    arch_xs = (-4.65, -1.55, 1.55, 4.65)
    for ax in arch_xs:
        # Sweeping parabolic-cantilever arch curving smoothly from rear (+Y=2.8m) to front (-Y=-2.8m)
        pts_a: list[Vector] = []
        for i in range(17):
            t = i / 16.0
            ang = math.pi * (1.0 - t)
            py = math.cos(ang) * 2.85
            pz = 0.0 + (math.sin(ang) ** 0.65) * 3.75
            pts_a.append(Vector((ax, py, pz)))
        b.sweep_polyline(pts_a, radius=0.14, ring_segs=12, mat="hs3_titanium_satin", bucket="smooth")
        # Sculpted composite shoulder fairings & bolted base anchor shoes (with -1.0m ground anchors!)
        for sy in (-1.0, 1.0):
            b.chamfer_box((ax, sy * 2.85, 0.36), (0.48, 0.56, 0.72), cut=0.08, mat="hs3_shell_pearl", bucket="plate")
            b.cylinder((ax, sy * 2.85, -0.50), 0.24, 1.00, "hs3_shell_slate", segs=8, bucket="mech")
            t3.add_machined_anchor_flange(b, center=(ax, sy * 2.85, 0.0), outer_r=0.34, inner_r=0.16, height=0.08, palette=HS3_TIER3_PALETTE)
    # Longitudinal tensioned titanium tie-spars linking the 4 arches overhead
    for py, pz in ((-2.15, 2.75), (0.0, 3.74), (2.15, 2.75)):
        b.tube((-4.75, py, pz), (4.75, py, pz), 0.065, "hs3_gunmetal_forged", segs=12)

    # 2. Three Overlapping True 3D Hyperbolic Catenary Woven Canvas Shade Sails (`canvas_tarp`!)
    sail_configs = [
        (-3.10, 2.95, 4.65, 3.35, "mkf_canvas_cream",  0.16),
        ( 0.00, 3.05, 4.85, 3.52, "mkf_canvas_tarp",  -0.14),
        ( 3.10, 2.95, 4.65, 3.35, "mkf_canvas_cream",  0.16),
    ]
    for sx, sw, sd, sz, mat_s, twist in sail_configs:
        b.catenary_cloth(
            width=sw, depth=sd, sag_x=0.20, sag_y=0.18, slope_z=-0.12,
            ripple_amp=0.022, thick=0.018, nx=26, ny=20,
            center=(sx, 0.0, sz), rot=(0.0, 0.0, 0.0), mat=mat_s,
            scallop_x=0.14, saddle_twist=twist,
        )
        # Tensioned stainless rigging turnbuckles at sail corners
        for cx in (-sw * 0.48, sw * 0.48):
            for cy in (-sd * 0.44, sd * 0.44):
                b.ring((sx + cx, cy, sz - 0.06), 0.048, 0.028, 0.022, "mk_chrome", segs=10, bucket="fine")

    # 3. Built-in Curved Composite & Warm Cedar Courtyard Bench + Recessed Illuminated Hydroponic Herb Trough!
    # Rear (+Y = 1.95m) curved monolithic composite planter trough packed with real 3D curved foliage!
    b.chamfer_box((0.0, 2.15, 0.42), (7.60, 1.15, 0.84), cut=0.18, mat="hs3_shell_pearl", bucket="macro_hull")
    b.box((0.0, 2.15, 0.80), (7.10, 0.82, 0.12), "mkf_soil_mulch", bucket="raw")
    b.box((0.0, 1.56, 0.72), (7.20, 0.04, 0.06), "mk_emissive_warm", bucket="raw")
    for ci, hx in enumerate((-3.0, -2.0, -1.0, 0.0, 1.0, 2.0, 3.0)):
        b.foliage_cluster((hx, 2.15, 0.86), radius=0.60, n_leaves=22, seed=80 + ci, leaf_len=0.42, leaf_w=0.17)
    # Integrated courtyard bench jutting forward from the planter wall w/ matte `canvas_tarp` seat pads
    b.chamfer_box((0.0, 1.24, 0.44), (6.40, 0.74, 0.14), cut=0.05, mat="hs3_warm_timber_trim", bucket="plate")
    for bx in (-2.05, 0.0, 2.05):
        b.chamfer_box((bx, 1.24, 0.56), (1.78, 0.62, 0.11), cut=0.04, mat="mk_upholstery", bucket="smooth")
    for lx in (-2.65, -0.85, 0.85, 2.65):
        b.box((lx, 1.24, 0.22), (0.14, 0.54, 0.42), "hs3_titanium_satin", bucket="mech")

    # 4. Warm Hanging Courtyard Lanterns suspended along central pergola spine
    for lx in (-3.10, 0.0, 3.10):
        b.tube((lx, 0.0, 3.72), (lx, 0.0, 3.05), 0.018, "hs3_gunmetal_forged", segs=8)
        b.cylinder((lx, 0.0, 2.98), 0.22, 0.10, "hs3_shell_slate", segs=14, bucket="mech", r_top=0.09)
        b.cylinder((lx, 0.0, 2.82), 0.10, 0.22, "mk_emissive_warm", segs=14, bucket="raw", r_top=0.085)

    # Wave 6D Tier-3 Frontier Courtyard Pergola Awning Rigging, Timber Bench, Drip Coping & Irrigation Hardware
    for ax in (-4.65, -1.55, +1.55, +4.65):
        t3.add_awning_tension_strut_and_grommet(b, p_wall=(ax, +2.35, 2.75), p_edge=(ax, +2.05, 3.30), strut_r=0.020, palette=HS3_TIER3_PALETTE)
        t3.add_awning_tension_strut_and_grommet(b, p_wall=(ax, -2.35, 2.75), p_edge=(ax, -2.05, 3.30), strut_r=0.020, palette=HS3_TIER3_PALETTE)
    t3.add_bullnose_slat_bench_deck(b, center=(0.0, 1.24, 0.51), length=6.32, depth=0.70, thick=0.046, slat_count=5, slat_mat="wood", palette=HS3_TIER3_PALETTE)
    for bx in (-2.05, 0.0, 2.05):
        t3.add_tufted_bolster_cushion(b, center=(bx, 1.24, 0.60), width=1.62, depth=0.56, thick=0.09, tufts_x=3, tufts_y=1, palette=HS3_TIER3_PALETTE)
    t3.add_architectural_coping_drip_trim(b, center=(0.0, 1.62, 0.86), length=7.40, width=0.22, height=0.08, joints=3, palette=HS3_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(-3.92, 2.15, 0.62), pipe_r=0.055, bend_r=0.16, palette=HS3_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(-3.92, 1.72, 0.52), radius=0.14, stem_h=0.12, rot=(math.pi * 0.5, 0.0, 0.0), palette=HS3_TIER3_PALETTE)
    t3.add_corrugated_ribbed_sheet_panel(b, center=(0.0, +2.74, 0.44), width=3.20, height=0.72, depth=0.045, ribs=12, rot=(0.0, 0.0, math.pi), palette=HS3_TIER3_PALETTE)


# ===========================================================================
# MODULE 14: `hs3_homestead_interior_shell_12m` (NAVIGABLE INTERIOR HERO!)
# Curved-ribbed sci-fi Homestead Living & Agri-Lab Interior overlooking the frontier!
# ===========================================================================
def build_hs3_homestead_interior_shell_12m(b: HomesteadV3Builder) -> None:
    """12m x 8m x 4.4m navigable curved-ribbed sci-fi Homestead Living & Agri-Lab Interior shell.

    Camera sits around (-2.5..-3.5, -2.6..-3.0, z=1.55..1.75) looking diagonally toward +Y/+X:
      - +Y front wall : Sweeping panoramic curved viewport (ultra-clear glass!) framing exterior Wyvern & mesa!
      - -X left wall  : Glowing 3-bay vertical hydroponic culinary herb & leafy-greens living wall!
      - +X right wall : Sleek curved climate/orbital telemetry wall console w/ 3 crisp `ui_screens_atlas` monitors
                        & pressurized bulkhead airlock door!
      - -Y rear wall  : Cozy recessed illuminated bunk alcove & curved galley counter w/ mugs & bottles!
      - Center        : Sculpted oval composite & cedar dining/work table + matte `canvas_tarp` curved lounge sofa
                        + suspended warm sculptural pendant fixtures!
    """
    # 1. Floor Deck (X: -6.0..+6.0, Y: -4.0..+4.0, Z = 0.0) — Clean satin light-slate composite + warm cedar trim!
    b.chamfer_box((0.0, 0.0, -0.14), (12.40, 8.40, 0.28), cut=0.14, mat="hs3_shell_slate", bucket="plate")
    # Inset warm composite-cedar lounge/living floor rug-deck + brushed brass inlay border
    b.chamfer_box((0.0, 0.10, 0.015), (9.60, 5.80, 0.03), cut=0.36, mat="hs3_warm_timber_trim", bucket="plate")
    b.chamfer_box((0.0, 0.10, 0.008), (9.84, 6.04, 0.02), cut=0.40, mat="mkf_brass_copper", bucket="fine")

    # 2. Unified Smooth Off-White Curved Wall-to-Ceiling Composite Hull Shell (Z = 0.0..4.40m)
    # Ceiling shell + curved rear (-Y) wall + curved upper valence above front (+Y) panoramic viewport
    # Build smooth extruded arch ribs along X from -6.1..+6.1m (leaving +Y opening at Z=0.68..3.52m!)
    hull_pts_yz = [
        # Rear lower sill -> curves smoothly up rear wall -> vaults across ceiling -> drops to front visor lintel!
        (-4.05, 0.00), (-4.18, 1.35), (-3.95, 2.85), (-3.15, 3.88),
        (-1.65, 4.35), ( 0.00, 4.46), ( 1.65, 4.35), ( 3.15, 3.92),
        ( 3.95, 3.55), ( 4.18, 3.55), ( 3.35, 4.22), ( 1.75, 4.68),
        ( 0.00, 4.78), (-1.75, 4.68), (-3.35, 4.18), (-4.25, 3.05),
        (-4.48, 1.35), (-4.38, 0.00),
    ]
    b.extrude_poly(hull_pts_yz, 12.20, axis="X", center=(0.0, 0.0, 0.0), mat="hs3_shell_pearl", bucket="smooth")

    # Front (+Y = +4.0m) low curved composite window sill bench wall below viewport (Z = 0.0..0.72m)
    b.chamfer_box((0.0, 3.96, 0.36), (12.10, 0.56, 0.72), cut=0.10, mat="hs3_shell_pearl", bucket="macro_hull")
    b.chamfer_box((0.0, 3.74, 0.72), (11.60, 0.44, 0.08), cut=0.04, mat="hs3_warm_timber_trim", bucket="plate")
    # Solid curved front corner cheek walls outside panoramic viewport (|X| in [4.45..6.15])
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 5.30, 3.96, 2.15), (1.75, 0.54, 2.95), cut=0.14, mat="hs3_shell_pearl", bucket="macro_hull")

    # End bulkhead walls at X = -6.05 and X = +6.05 (curved top matching vault!)
    end_wall_yz = [
        (-4.15, 0.0), (4.05, 0.0), (4.05, 3.60), (3.15, 4.02),
        (1.65, 4.44), (0.0, 4.54), (-1.65, 4.44), (-3.15, 3.98), (-4.15, 2.95),
    ]
    b.extrude_poly(end_wall_yz, 0.36, axis="X", center=(-6.10, 0.0, 0.0), mat="hs3_shell_pearl", bucket="plate")
    b.extrude_poly(end_wall_yz, 0.36, axis="X", center=(+6.10, 0.0, 0.0), mat="hs3_shell_pearl", bucket="plate")

    # 3. Six Sculpted Curved Composite & Satin-Titanium Interior Hull Ribs + Indirect Warm Ceiling Coves!
    for rx in (-5.65, -3.40, -1.15, 1.15, 3.40, 5.65):
        pts_rib = [
            Vector((rx, -3.96, 0.05)),
            Vector((rx, -4.02, 1.38)),
            Vector((rx, -3.76, 2.78)),
            Vector((rx, -2.98, 3.72)),
            Vector((rx, -1.55, 4.18)),
            Vector((rx,  0.00, 4.28)),
            Vector((rx,  1.55, 4.18)),
            Vector((rx,  2.98, 3.78)),
            Vector((rx,  3.82, 3.48)),
        ]
        b.sweep_polyline(pts_rib, radius=0.14, ring_segs=14, mat="hs3_titanium_satin", bucket="hull_subd")
        # Soft indirect warm architectural ceiling cove light tucked alongside each arch rib
        if abs(rx) < 4.8:
            b.box((rx, 0.0, 4.22), (0.06, 3.20, 0.04), "mk_emissive_warm", bucket="raw")

    # 4. Sweeping Panoramic Open-Mullioned Front Viewport (+Y = +3.96m, X = -4.45..+4.45m, Z = 0.72..3.52m — ZERO glass!)
    # Beveled satin-titanium outer surround + upper recessed sun-shutter louver valence + 2 slim mullions!
    b.chamfer_box((0.0, 3.94, 3.52), (9.10, 0.42, 0.16), cut=0.04, mat="hs3_titanium_satin", bucket="mech")
    b.chamfer_box((0.0, 3.94, 0.74), (9.10, 0.42, 0.14), cut=0.04, mat="hs3_titanium_satin", bucket="mech")
    for mx in (-4.44, -1.52, 1.52, 4.44):
        b.chamfer_box((mx, 3.94, 2.13), (0.14, 0.34, 2.82), cut=0.03, mat="hs3_titanium_satin", bucket="mech")
    # Recessed sun-baffle shutter valence along top of open panoramic viewport (replaces hs3_glass_clear!)
    for vx in (-2.98, 0.0, +2.98):
        t3.add_angled_louver_vent_grille(b, center=(vx, 3.94, 3.30), width=2.76, height=0.28, depth=0.14, blade_count=4, palette=HS3_TIER3_PALETTE)
    # Cozy built-in window seat cushions along the panoramic viewport sill!
    for wx in (-2.95, 0.0, 2.95):
        b.chamfer_box((wx, 3.68, 0.80), (2.68, 0.56, 0.10), cut=0.03, mat="mk_upholstery", bucket="smooth")

    # 5. Glowing 3-Bay Vertical Hydroponic Culinary Herb & Greens Wall (-X left wall, X = -5.55m)!
    b.chamfer_box((-5.72, 0.40, 1.98), (0.58, 5.45, 3.55), cut=0.14, mat="hs3_shell_slate", bucket="macro_rib")
    for bi, by in enumerate((-1.15, 0.40, 1.95)):
        # Recessed white ceramic vertical aeroponic alcove bay
        b.chamfer_box((-5.62, by, 1.98), (0.36, 1.38, 3.10), cut=0.06, mat="hs3_shell_pearl", bucket="plate")
        # Vertical full-spectrum grow-LED bars flanking each bay
        for dy in (-0.64, 0.64):
            b.box((-5.42, by + dy, 2.02), (0.04, 0.05, 2.78), "hs3_window_glow_hydro", bucket="raw")
        # 4 Tiered ceramic hydro-planter troughs per bay packed with lush 3D curved herbs & greens!
        for ti, tz in enumerate((0.88, 1.55, 2.22, 2.88)):
            b.chamfer_box((-5.48, by, tz), (0.44, 1.24, 0.20), cut=0.04, mat="hs3_shell_pearl", bucket="plate")
            b.box((-5.44, by, tz + 0.09), (0.36, 1.12, 0.05), "mkf_soil_mulch", bucket="raw")
            b.foliage_cluster((-5.38, by - 0.30, tz + 0.14), radius=0.36, n_leaves=16, seed=200 + bi * 20 + ti, leaf_len=0.34, leaf_w=0.14)
            b.foliage_cluster((-5.38, by + 0.30, tz + 0.14), radius=0.36, n_leaves=16, seed=250 + bi * 20 + ti, leaf_len=0.34, leaf_w=0.14)
        # Overhead stainless misting spray bar
        b.tube((-5.36, by - 0.56, 3.36), (-5.36, by + 0.56, 3.36), 0.022, "mk_chrome", segs=10)
    # Dedicated `hydroponic` UI diagnostic tablet mounted beside the green wall!
    b.chamfer_box((-5.64, 3.22, 1.56), (0.16, 0.68, 0.58), cut=0.03, mat="hs3_gunmetal_forged", bucket="mech")
    b.atlas_quad((-5.54, 3.22, 1.58), 0.56, 0.44, atlas="ui", region="hydroponic", facing="+X")

    # 6. Sleek Climate & Orbital Weather Telemetry Wall Console (+X right wall, X = +5.45m)!
    # Built-in cantilevered curved composite desk + warm cedar desktop + 3 crisp `ui_screens_atlas` monitors!
    b.chamfer_box((5.42, 0.65, 0.78), (1.02, 3.85, 0.12), cut=0.08, mat="hs3_warm_timber_trim", bucket="plate")
    b.chamfer_box((5.68, 0.65, 0.38), (0.52, 3.55, 0.74), cut=0.08, mat="hs3_shell_slate", bucket="plate")
    # Recessed brushed-titanium telemetry console shroud holding 3 real UI atlas displays (ZERO blank white!)
    b.chamfer_box((5.76, 0.65, 1.72), (0.34, 3.55, 1.34), cut=0.10, mat="hs3_gunmetal_forged", bucket="macro_rib")
    for sy_m, region_k in ((-0.42, "weather_atmo"), (0.65, "flight_hud"), (1.72, "hydroponic")):
        b.chamfer_box((5.62, sy_m, 1.74), (0.12, 0.98, 0.86), cut=0.03, mat="hs3_titanium_satin", bucket="mech")
        b.atlas_quad((5.54, sy_m, 1.74), 0.86, 0.74, atlas="ui", region=region_k, facing="-X")
    # Glowing tactile control strip & angled datapad on desk surface
    b.chamfer_box((5.28, 0.65, 0.86), (0.32, 1.25, 0.04), cut=0.02, mat="hs3_gunmetal_forged", bucket="fine")
    for bi in range(6):
        b.box((5.24, 0.25 + bi * 0.16, 0.89), (0.06, 0.08, 0.02),
              "mk_emissive_cyan" if bi % 2 == 0 else "mk_emissive_amber", bucket="raw")
    # Pressurized bulkhead airlock hatch at +X/-Y corner (X=+5.86, Y=-2.35m) w/ signage decal
    b.chamfer_box((5.86, -2.35, 1.32), (0.28, 1.92, 2.58), cut=0.20, mat="hs3_titanium_satin", bucket="macro_rib", axis="X")
    b.chamfer_box((5.78, -2.35, 1.28), (0.14, 1.48, 2.24), cut=0.14, mat="hs3_shell_pearl", bucket="plate", axis="X")
    b.ring((5.69, -2.35, 1.28), 0.24, 0.17, 0.06, "hs3_accent_livery", segs=16, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    b.atlas_quad((5.70, -2.35, 2.74), 1.32, 0.34, atlas="signage", region="airlock_pressurized", facing="-X")

    # 7. Open Recessed Illuminated Bunk & Galley Alcove (-Y rear wall, Y = -3.45m)!
    # Left rear (-X = -2.4m): OPEN recessed cozy sleeping niche (base platform + side dividers + top shelf, NEVER solid!)
    b.chamfer_box((-2.40, -3.45, 0.24), (3.10, 1.15, 0.44), cut=0.06, mat="hs3_shell_slate", bucket="plate")
    b.chamfer_box((-3.92, -3.45, 1.32), (0.14, 1.15, 2.48), cut=0.04, mat="hs3_shell_pearl", bucket="plate")
    b.chamfer_box((-0.88, -3.45, 1.32), (0.14, 1.15, 2.48), cut=0.04, mat="hs3_shell_pearl", bucket="plate")
    b.chamfer_box((-2.40, -3.45, 2.46), (3.18, 1.18, 0.16), cut=0.04, mat="hs3_shell_pearl", bucket="plate")
    b.chamfer_box((-2.40, -3.42, 0.56), (2.78, 1.04, 0.24), cut=0.08, mat="mkf_canvas_cream", bucket="smooth")
    b.chamfer_box((-3.38, -3.42, 0.76), (0.58, 0.84, 0.18), cut=0.06, mat="mk_upholstery", bucket="smooth")
    b.box((-2.40, -3.65, 2.34), (2.35, 0.08, 0.05), "mk_emissive_warm", bucket="raw")
    # Right rear (+X = +2.1m): Curved composite & cedar galley counter w/ brass espresso tap, mugs & bottles
    b.chamfer_box((2.10, -3.35, 0.46), (3.45, 0.96, 0.92), cut=0.14, mat="hs3_shell_pearl", bucket="macro_hull")
    b.chamfer_box((2.10, -3.35, 0.94), (3.55, 1.02, 0.08), cut=0.06, mat="hs3_warm_timber_trim", bucket="plate")
    b.chamfer_box((2.10, -3.62, 2.15), (3.35, 0.56, 0.68), cut=0.10, mat="hs3_shell_pearl", bucket="plate")
    b.box((2.10, -3.52, 1.78), (2.95, 0.08, 0.05), "mk_emissive_warm", bucket="raw")
    # Brass galley tap, ceramic mugs, opaque stoneware & copper flasks on counter (ZERO translucent bottles!)
    b.tube((1.15, -3.55, 0.98), (1.15, -3.55, 1.36), 0.025, "mkf_brass_copper", segs=10)
    b.tube((1.15, -3.55, 1.36), (1.15, -3.32, 1.32), 0.022, "mkf_brass_copper", segs=10)
    for mx, my, mat_b in ((1.85, -3.22, "hs3_accent_livery"), (2.05, -3.32, "hs3_accent_teal"), (2.22, -3.20, "mkf_brass_copper")):
        b.cylinder((mx, my, 1.12), 0.048, 0.26, mat_b, segs=12, bucket="smooth")
        b.cylinder((mx, my, 1.29), 0.022, 0.10, mat_b, segs=10, bucket="smooth")
    for cx_m in (2.75, 2.98):
        b.cylinder((cx_m, -3.16, 1.04), 0.052, 0.12, "hs3_shell_pearl", segs=12, bucket="smooth")

    # 8. Center Sculpted Oval Dining / Work Table + Curved Matte `canvas_tarp` Lounge Banquette + Pendant Lamps!
    # Organic oval composite-and-cedar center table at (0.0, 0.65, 0.0)
    t_rings = [
        _superellipse_ring(0.72, 0.42, 0.02, segs=28, power=2.2, y_offset=0.65),
        _superellipse_ring(0.46, 0.28, 0.42, segs=28, power=2.2, y_offset=0.65),
        _superellipse_ring(0.85, 0.48, 0.72, segs=28, power=2.2, y_offset=0.65),
    ]
    b.loft_rings(t_rings, mat="hs3_shell_pearl", bucket="smooth", cap_start=True, cap_end=True)
    # Tabletop in warm cedar w/ flush brushed-titanium rim & subtle illuminated holo-trim strip
    top_r = [
        _superellipse_ring(1.62, 0.96, 0.72, segs=32, power=2.4, y_offset=0.65),
        _superellipse_ring(1.66, 0.98, 0.80, segs=32, power=2.4, y_offset=0.65),
    ]
    b.loft_rings(top_r, mat="hs3_warm_timber_trim", bucket="smooth", cap_start=True, cap_end=True)
    # Tabletop lived-in homestead centerpiece: ceramic herb bowl, datapad & warm table lantern!
    b.cylinder((-0.65, 0.65, 0.88), 0.18, 0.12, "hs3_shell_pearl", segs=16, bucket="smooth", r_top=0.22)
    b.foliage_cluster((-0.65, 0.65, 0.94), radius=0.24, n_leaves=8, seed=401, leaf_len=0.22, leaf_w=0.09)
    b.chamfer_box((0.55, 0.55, 0.82), (0.38, 0.28, 0.025), cut=0.02, mat="hs3_gunmetal_forged", bucket="fine",
                  rot=(0.0, 0.0, math.radians(-18.0)))
    b.cylinder((0.05, 0.78, 0.94), 0.085, 0.22, "mk_emissive_warm", segs=14, bucket="raw", r_top=0.068)
    b.cylinder((0.05, 0.78, 0.83), 0.11, 0.05, "mkf_brass_copper", segs=14, bucket="fine")

    # Curved Plush Matte `canvas_tarp` Upholstered Lounge Banquette wrapping -Y/-X side of table
    for ci, (cx, cy, yaw_d) in enumerate((
        (-1.25, -0.82,  24.0),
        ( 0.00, -1.05,   0.0),
        ( 1.25, -0.82, -24.0),
    )):
        b.push_xform(Matrix.Translation(Vector((cx, cy, 0.0))) @ Matrix.Rotation(math.radians(yaw_d), 4, "Z"))
        b.chamfer_box((0.0, 0.0, 0.22), (1.18, 0.86, 0.40), cut=0.08, mat="hs3_shell_pearl", bucket="plate")
        b.chamfer_box((0.0, 0.04, 0.48), (1.12, 0.74, 0.16), cut=0.05, mat="mk_upholstery", bucket="hull_subd2")
        b.chamfer_box((0.0, -0.32, 0.80), (1.12, 0.22, 0.50), cut=0.06, mat="mk_upholstery", bucket="hull_subd2",
                      rot=(math.radians(-12.0), 0.0, 0.0))
        b.pop_xform()

    # Two Molded Composite + Matte Canvas Accent Chairs on +Y side of table (angled casually!)
    for cx, cy, yaw_d in ((-0.95, 1.98, 162.0), (1.05, 1.92, -158.0)):
        b.push_xform(Matrix.Translation(Vector((cx, cy, 0.0))) @ Matrix.Rotation(math.radians(yaw_d), 4, "Z"))
        b.cylinder((0.0, 0.0, 0.22), 0.07, 0.44, "hs3_titanium_satin", segs=12, bucket="smooth")
        b.cylinder((0.0, 0.0, 0.03), 0.28, 0.05, "hs3_gunmetal_forged", segs=16, bucket="mech")
        b.chamfer_box((0.0, 0.0, 0.46), (0.64, 0.58, 0.12), cut=0.08, mat="hs3_shell_pearl", bucket="plate")
        b.chamfer_box((0.0, 0.02, 0.54), (0.56, 0.50, 0.08), cut=0.03, mat="mk_upholstery", bucket="smooth")
        b.chamfer_box((0.0, -0.26, 0.84), (0.60, 0.10, 0.52), cut=0.06, mat="hs3_shell_pearl", bucket="plate",
                      rot=(math.radians(-14.0), 0.0, 0.0))
        b.pop_xform()

    # Three Sculpted Suspended Warm Pendant Lamps hanging above the center table (Z = 2.68..4.35m)
    for px in (-1.05, 0.0, 1.05):
        b.tube((px, 0.65, 4.35), (px, 0.65, 2.86), 0.014, "hs3_gunmetal_forged", segs=8)
        b.cylinder((px, 0.65, 2.78), 0.28, 0.16, "hs3_shell_pearl", segs=20, bucket="smooth", r_top=0.08)
        b.ring((px, 0.65, 2.72), 0.28, 0.24, 0.04, "mkf_brass_copper", segs=20, bucket="fine")
        b.sphere((px, 0.65, 2.68), 0.11, "mk_emissive_warm", u_segs=12, v_segs=8, bucket="raw")

    # Wave 6D Tier-3 Lived-In Frontier Homestead Interior Furniture, Hatch, Hydro & Telemetry Hardware (zero glass!)
    for cx_b, cy_b, yaw_b in ((-1.25, -0.82, 24.0), (0.0, -1.05, 0.0), (1.25, -0.82, -24.0)):
        t3.add_tufted_bolster_cushion(b, center=(cx_b, cy_b, 0.56), width=1.06, depth=0.66, thick=0.10, tufts_x=3, tufts_y=2, rot=(0.0, 0.0, math.radians(yaw_b)), palette=HS3_TIER3_PALETTE)
    for gx_d in (1.15, 2.10, 3.05):
        t3.add_recessed_drawer_pull_front(b, center=(gx_d, -2.86, 0.62), width=0.84, height=0.24, rot=(0.0, 0.0, math.pi), palette=HS3_TIER3_PALETTE)
        t3.add_recessed_drawer_pull_front(b, center=(gx_d, -2.86, 0.32), width=0.84, height=0.24, rot=(0.0, 0.0, math.pi), palette=HS3_TIER3_PALETTE)
    for sy_l in (-0.85, +2.15):
        t3.add_cantilever_desk_leg_frame(b, center=(5.38, sy_l, 0.0), depth=0.82, height=0.72, rot=(0.0, 0.0, math.pi * 0.5), palette=HS3_TIER3_PALETTE)
    t3.add_compression_latch_handle(b, center=(5.70, -1.92, 1.24), width=0.18, height=0.24, depth=0.042, rot=(0.0, 0.0, -math.pi * 0.5), palette=HS3_TIER3_PALETTE)
    t3.add_keypad_access_terminal(b, center=(5.82, -3.55, 1.38), width=0.20, height=0.28, depth=0.05, rot=(0.0, 0.0, -math.pi * 0.5), palette=HS3_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-5.72, -2.65, 1.52), width=0.44, height=0.30, rot=(0.0, 0.0, math.pi * 0.5), palette=HS3_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(-5.52, -2.20, 0.92), radius=0.15, stem_h=0.14, rot=(0.0, math.pi * 0.5, 0.0), palette=HS3_TIER3_PALETTE)
    t3.add_braided_hose_loom(b, p0=(-5.52, -2.20, 1.05), p1=(-5.38, -1.95, 1.45), p2=(-5.38, -1.65, 2.05), p3=(-5.52, -1.35, 2.45), radius=0.020, strands=2, palette=HS3_TIER3_PALETTE)


# ===========================================================================
# CANONICAL 14-MODULE HOMESTEAD & COASTAL HYDRO-VILLAGE v3 CATALOG
# ===========================================================================
HS3_CATALOG: list[dict[str, Any]] = [
    {"id": "hs3_drop_hab_monolith_12m",         "category": "frontier_hab",      "default_theme": "frontier", "builder": build_hs3_drop_hab_monolith_12m,         "desc": "Unified curved composite planetary drop-hab on 4 articulated hydraulic legs"},
    {"id": "hs3_geodesic_agri_dome_14m",        "category": "frontier_agri",     "default_theme": "frontier", "builder": build_hs3_geodesic_agri_dome_14m,        "desc": "14m geodesic glass-and-titanium bio-dome w/ glowing 3D hydroponic crops"},
    {"id": "hs3_solar_sail_wing_tower_16m",     "category": "frontier_tech",     "default_theme": "frontier", "builder": build_hs3_solar_sail_wing_tower_16m,     "desc": "16m tapered wind-blade mast w/ twin articulated solar-sail collector wings"},
    {"id": "hs3_atmo_moisture_spire_18m",       "category": "frontier_tech",     "default_theme": "frontier", "builder": build_hs3_atmo_moisture_spire_18m,       "desc": "18m fluted atmospheric moisture-condenser spire w/ cooling fins & cistern"},
    {"id": "hs3_pressurized_link_tunnel_8m",    "category": "frontier_hab",      "default_theme": "frontier", "builder": build_hs3_pressurized_link_tunnel_8m,    "desc": "8m smooth ribbed glass/composite connector tunnel w/ flexible bellows rings"},
    {"id": "hs3_frontier_pad_apron_22m",        "category": "landing_pad",       "default_theme": "frontier", "builder": build_hs3_frontier_pad_apron_22m,        "desc": "22m octagonal sci-fi landing pad w/ blast vanes, fuel boom & reticle (ZERO 'H'!)"},
    {"id": "hs3_wind_sculpted_granary_10m",     "category": "frontier_agri",     "default_theme": "frontier", "builder": build_hs3_wind_sculpted_granary_10m,     "desc": "10m wind-sculpted battered adobe-composite grain/water silo w/ level gauge"},
    {"id": "hs3_hydro_pier_pod_14m",            "category": "coastal_hydro",     "default_theme": "coastal",  "builder": build_hs3_hydro_pier_pod_14m,            "desc": "Pelagos cantilevered pearlescent composite wave-pod on titanium tide-pylons"},
    {"id": "hs3_tidal_turbine_ring_12m",        "category": "coastal_hydro",     "default_theme": "coastal",  "builder": build_hs3_tidal_turbine_ring_12m,        "desc": "Half-submerged 12m sculptural titanium tidal-generator ring w/ cyan hydro-blades"},
    {"id": "hs3_coastal_wavebreak_walkway_12m", "category": "coastal_hydro",     "default_theme": "coastal",  "builder": build_hs3_coastal_wavebreak_walkway_12m, "desc": "12m sweeping covered composite sea-walkway w/ wind-ribbed roof & deck lanterns"},
    {"id": "hs3_aquaculture_dock_16m",          "category": "coastal_hydro",     "default_theme": "coastal",  "builder": build_hs3_aquaculture_dock_16m,          "desc": "16m hexagonal kelp/fish-farm quay w/ illuminated underwater pens & davit crane"},
    {"id": "hs3_coastal_lighthouse_beacon_26m", "category": "coastal_hydro",     "default_theme": "coastal",  "builder": build_hs3_coastal_lighthouse_beacon_26m, "desc": "26m sweeping tapered curved titanium sea-spire w/ orbital approach beacon crown"},
    {"id": "hs3_homestead_courtyard_pergola_10m", "category": "frontier_hab",    "default_theme": "frontier", "builder": build_hs3_homestead_courtyard_pergola_10m, "desc": "10m curved titanium shade pergola w/ catenary canvas sails, bench & herb trough"},
    {"id": "hs3_homestead_interior_shell_12m",  "category": "navigable_interior","default_theme": "interior", "builder": build_hs3_homestead_interior_shell_12m,  "desc": "12m x 8m navigable curved-ribbed Homestead Living & Agri-Lab Interior shell"},
]

HS3_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in HS3_CATALOG}


def build_hs3_kit_cache(
    theme: str | None = None,
    *,
    theme_mats: dict[str, bpy.types.Material] | None = None,
    twilight: bool = False,
    part_ids: list[str] | None = None,
    export_dir: str | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, bpy.types.Material], dict[str, Any]]:
    """Builds and caches all 14 (or selected) Homestead & Coastal Hydro-Village v3 Mesh datablocks.

    When `theme` is None, each module uses its canonical `default_theme` (frontier / coastal / interior).
    When `export_dir` is provided, exports all `.glb` files + `homestead_v3_manifest.json`.
    """
    t0 = time.time()
    mat_bank: dict[str, dict[str, bpy.types.Material]] = {}

    def _mats_for(th: str) -> dict[str, bpy.types.Material]:
        if theme_mats is not None:
            return theme_mats
        if th not in mat_bank:
            mat_bank[th] = build_hs3_materials(th, twilight=twilight)
        return mat_bank[th]

    targets = HS3_CATALOG if part_ids is None else [HS3_BY_ID[pid] for pid in part_ids]
    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0

    for idx, spec in enumerate(targets, 1):
        pid = spec["id"]
        use_th = theme if theme is not None else spec["default_theme"]
        mats = _mats_for(use_th)

        builder_fn: Callable[[HomesteadV3Builder], None] = spec["builder"]
        hb = HomesteadV3Builder(pid)
        builder_fn(hb)
        mesh = hb.finish(mats)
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
            "default_theme": spec["default_theme"],
            "description": spec["desc"],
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
                f"[homestead_v3_kit] ({idx:02d}/{len(targets):02d}) {pid:36s} | "
                f"{tris:6,d} tris | {size[0]:.1f}x{size[1]:.1f}x{size[2]:.1f}m",
                flush=True,
            )

    elapsed = time.time() - t0
    manifest = {
        "library": "SpaceGame_Homestead_CoastalHydroVillage_v3",
        "version": "3.0",
        "module_count": len(manifest_parts),
        "total_unique_tris": total_tris,
        "avg_tris_per_module": round(total_tris / max(1, len(manifest_parts)), 1),
        "build_seconds": round(elapsed, 2),
        "modules": manifest_parts,
    }
    if export_dir:
        mpath = os.path.join(export_dir, "homestead_v3_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[homestead_v3_kit] Exported {len(manifest_parts)} GLBs + manifest ({total_tris:,d} unique tris) "
                f"in {elapsed:.1f}s -> {export_dir}",
                flush=True,
            )

    default_mats = _mats_for(theme if theme is not None else "frontier")
    return cache, default_mats, manifest


def stamp_hs3(
    col: bpy.types.Collection,
    mesh: bpy.types.Mesh,
    name: str,
    loc: tuple[float, float, float],
    *,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
    mat_bank: dict[str, bpy.types.Material] | None = None,
) -> bpy.types.Object:
    """Instantiates a cached HomesteadV3 (or MicroKit) mesh datablock with optional per-instance theme override."""
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    if isinstance(scale, (int, float)):
        obj.scale = Vector((float(scale), float(scale), float(scale)))
    else:
        obj.scale = Vector(scale)
    col.objects.link(obj)

    if mat_bank is not None:
        raw_keys = mesh.get("mk_slot_keys", "")
        if raw_keys:
            try:
                slot_keys = json.loads(raw_keys)
                for idx, sk in enumerate(slot_keys):
                    if idx < len(obj.material_slots) and sk in mat_bank:
                        obj.material_slots[idx].link = "OBJECT"
                        obj.material_slots[idx].material = mat_bank[sk]
            except Exception:
                pass
    return obj


def main() -> int:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_hs3_kit_cache(export_dir=HS3_OUT_DIR, verbose=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
