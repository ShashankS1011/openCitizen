"""Deep-Core Subterranean Mega-Mine & Canyon Excavation Complex v3 Kit (`mine_v3_kit.py`).

Upgrades SpaceGame's mining archetype to our peak NVIDIA L4 GPU + 5 Permanent Manmade
Design Laws (`Docs/MODULAR_GRAMMAR.md`) standard (Star Citizen Levski / Delamar Borehole
x Dune Open-Pit Excavation x The Expanse Deep-Core Mining):

  - 100% Full Scanned PBR Texturing Everywhere (ZERO Bare Slabs!):
      Real CC0 scanned `concrete_brutalist`, `brushed_titanium` (forged gunmetal),
      `painted_steel` (weathered mining ochre & hazard bands), `corrugated_rust`,
      `cliff_rock` (stratified dark basalt), `canvas_tarp` (matte chairs/hoses),
      `asphalt_pad`, and `make_scifi_pad_material()` (ZERO helicopter 'H'!).
      ZERO `dark_metal` (diamond-plate tread) anywhere; `rusty_grate` strictly on grating!
  - Unified Purpose-Scaled Megastructures + 80/20 Monumental Scale Hierarchy:
      ONE colossal unified 84m-span Cantilevered Plasma-Bore Excavator Bridge straddling
      the open pit (not two narrow bridges stitched together!), 52m Ore-Crusher Monolith,
      64m 38-deg Inclined Skip-Hoist Viaduct, 32m Cantilevered Cliff-Edge Freighter Pad,
      40m Ventilation Exhaust Monolith, 28m Unified Triple-Bay Mineral Silo Battery,
      28m Cavern Arch Rib, soaring 48m x 30m x 24m Subterranean Plasma-Bore Cavern with
      sculpted jagged basalt walls & glowing amber/cyan crystal veins, 20m Cantilevered
      Bore Operations Bridge, and 24m Mine Portal Tunnel Mouth!
  - Direct cross-kitbashing with `loc_kit.micro_kit_variants` (`industrial_heavy`) &
    `loc_kit.micro_kit`, using safe `BMVert`-keyed `include_part` and Blender 5.2.1-safe
    material slot compaction.

Exports 10 unique mining `.glb` modules (`450k-700k` unique tris) + `mine_v3_manifest.json`
into `SourceAssets/generated/loc_kit/mine_v3/`.

ALWAYS run on live NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/mine_v3_kit.py \
      --sync-out SourceAssets/generated/loc_kit/mine_v3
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
from loc_kit import micro_kit_variants as mkv  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

MN3_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "mine_v3")

_MN3_T3_PALETTE: dict[str, str] = {
    "hull": "mn3_steel_weathered",
    "gunmetal": "mn3_gunmetal_forged",
    "frame": "mn3_steel_weathered",
    "dark": "mk_steel_dark",
    "chrome": "mk_chrome",
    "brass": "mn3_mining_ochre",
    "copper": "mn3_corrugated_rust",
    "rubber": "mk_upholstery",
    "fabric": "mk_upholstery",
    "wood": "mn3_corrugated_rust",
    "concrete": "mn3_concrete_bastion",
    "grate": "mk_grate",
    "ceramic": "mn3_concrete_bastion",
    "accent": "mn3_mining_ochre",
    "accent_red": "mk_accent_red",
    "accent_blue": "mk_accent_blue",
    "hazard": "mn3_hazard_yellow",
    "emi_cyan": "mk_emissive_cyan",
    "emi_amber": "mk_emissive_amber",
    "emi_warm": "mk_emissive_warm",
    "emi_red": "mk_emissive_red",
    "emi_green": "mk_emissive_cyan",
    "ui_screen": "mk_ui_screen",
    "signage": "mk_signage_plate",
}

# ---------------------------------------------------------------------------
# Monumental + Cavern + Micro Bevel Buckets & Unified Material Slots
# ---------------------------------------------------------------------------
# (bevel_width_m, segments, sharp_angle_deg)
MN3_BUCKETS: dict[str, tuple[float, int, float]] = {
    **mk.MICRO_BUCKETS,
    "mega":     (0.28, 2, 26.0),   # Massive quarry piers, crusher monolith, tunnel portal
    "monolith": (0.13, 2, 26.0),   # Excavator box girders, arch ribs, silo bunkers, stacks
    "struct":   (0.055, 2, 26.0),  # Trusses, catwalk beams, crane booms, skip car, mullions
    "rock":     (0.0,  0, 62.0),   # Sculpted jagged basalt cavern walls & ore chunks (no bevel)
    "crystal":  (0.0,  0, 22.0),   # Crisp faceted glowing subterranean mineral crystal clusters
}

MN3_EXTRA_SLOTS: list[str] = [
    "mn3_concrete_bastion",   # Scanned concrete_brutalist — heavy quarry retaining walls & piers
    "mn3_gunmetal_forged",    # Scanned brushed_titanium — forged dark gunmetal heavy armor
    "mn3_steel_weathered",    # Scanned painted_steel — dark weathered structural steel
    "mn3_mining_ochre",       # Scanned painted_steel — heavy weathered caterpillar mining ochre
    "mn3_corrugated_rust",    # Scanned corrugated_rust — ore chutes, exhaust ducts, hopper skins
    "mn3_hazard_yellow",      # Scanned painted_steel — high-vis safety yellow stripes & bumpers
    "mn3_asphalt_apron",      # Scanned asphalt_pad — dark quarry haulage & pad apron
    "mn3_pad_deck",           # Real make_scifi_pad_material() octagonal PAD 01 reticle (ZERO 'H'!)
    "mn3_basalt_rock",        # Scanned cliff_rock layered w/ dark volcanic basalt stratification
    "mn3_crystal_cyan",       # Glowing electric-cyan subterranean mineral crystal veins
    "mn3_crystal_amber",      # Glowing geothermal-amber subterranean mineral crystal veins
    "mn3_plasma_cyan",        # Translucent shadowless electric-cyan plasma-bore energy sheath
    "mn3_plasma_core",        # Incandescent cyan-white / amber plasma-bore inner core
    "mn3_furnace_amber",      # Incandescent amber/orange crusher furnace & thermal vent core
    "mn3_clear_glass",        # Legacy slot alias -> bound to opaque obsidian glaze (ZERO translucent glass!)
    "mn3_visor_glass",        # Legacy slot alias -> bound to opaque obsidian glaze (ZERO translucent glass!)
    "mn3_obsidian_glaze",     # 100% Opaque Nanite-safe dark smoked obsidian industrial glaze
]

MN3_SLOTS: list[str] = list(mkv.VARIANT_SLOTS) + MN3_EXTRA_SLOTS
MN3_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(MN3_SLOTS)}


# ---------------------------------------------------------------------------
# Specialized Deep-Core Mining Shaders (Basalt Strata, Crystals, Plasma Beam, Glass)
# ---------------------------------------------------------------------------
def _make_clear_bridge_glass(
    name: str,
    tint: tuple[float, float, float] = (0.88, 0.95, 0.98),
    fresnel_blend: float = 0.012,
) -> bpy.types.Material:
    """Crystal-clear anti-reflective shadow-transparent panoramic bridge glass."""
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
    glossy.inputs["Color"].default_value = (*tint, 1.0)
    glossy.inputs["Roughness"].default_value = 0.025
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = fresnel_blend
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


def _make_visor_glass(
    name: str,
    tint: tuple[float, float, float] = (0.03, 0.06, 0.08),
    emit_rgb: tuple[float, float, float] = (0.18, 0.84, 1.00),
    emit_str: float = 1.45,
) -> bpy.types.Material:
    """Smoked exterior armored cab visor glass with subtle interior instrument glow."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*tint, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.30
    bsdf.inputs["Roughness"].default_value = 0.08
    if bsdf.inputs.get("Emission Color") is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_plasma_beam_mat(
    name: str,
    rgb: tuple[float, float, float] = (0.10, 0.88, 1.00),
    strength: float = 18.0,
    blend: float = 0.44,
) -> bpy.types.Material:
    """100% opaque Nanite-safe incandescent plasma-bore energy column shader with Fresnel core glow."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (rgb[0] * 0.25, rgb[1] * 0.25, rgb[2] * 0.25, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.05
    bsdf.inputs["Roughness"].default_value = 0.12
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = blend

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n_flow = nt.nodes.new("ShaderNodeTexNoise")
    n_flow.inputs["Scale"].default_value = 0.65
    n_flow.inputs["Detail"].default_value = 5.0
    n_flow.inputs["Roughness"].default_value = 0.6
    nt.links.new(geom.outputs["Position"], n_flow.inputs["Vector"])

    mr_n = nt.nodes.new("ShaderNodeMapRange")
    mr_n.inputs["From Min"].default_value = 0.15
    mr_n.inputs["From Max"].default_value = 0.85
    mr_n.inputs["To Min"].default_value = strength * 0.60
    mr_n.inputs["To Max"].default_value = strength * 1.15
    mr_n.clamp = True
    nt.links.new(n_flow.outputs["Fac"], mr_n.inputs["Value"])

    if bsdf.inputs.get("Emission Color") is not None:
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
        nt.links.new(mr_n.outputs["Result"], bsdf.inputs["Emission Strength"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_crystal_vein_mat(
    name: str,
    base_rgb: tuple[float, float, float],
    emit_rgb: tuple[float, float, float],
    strength: float = 3.6,
) -> bpy.types.Material:
    """Rich faceted jewel-like subterranean mineral crystal shader with Fresnel inner glow
    (preserves crisp 3D crystal prism facets under AgX — NEVER blows out to flat white!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.08
    bsdf.inputs["Roughness"].default_value = 0.14
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.78

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 1.6
    n1.inputs["Detail"].default_value = 6.0
    n1.inputs["Roughness"].default_value = 0.62
    nt.links.new(geom.outputs["Position"], n1.inputs["Vector"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35

    # Faceted internal crystal glow: brighter at core/edges, rich saturated color across facets!
    mr_n = nt.nodes.new("ShaderNodeMapRange")
    mr_n.inputs["From Min"].default_value = 0.18
    mr_n.inputs["From Max"].default_value = 0.82
    mr_n.inputs["To Min"].default_value = strength * 0.35
    mr_n.inputs["To Max"].default_value = strength * 1.15
    mr_n.clamp = True
    nt.links.new(n1.outputs["Fac"], mr_n.inputs["Value"])

    mul_f = nt.nodes.new("ShaderNodeMath")
    mul_f.operation = "MULTIPLY"
    nt.links.new(mr_n.outputs["Result"], mul_f.inputs[0])
    mr_l = nt.nodes.new("ShaderNodeMapRange")
    mr_l.inputs["From Min"].default_value = 0.0
    mr_l.inputs["From Max"].default_value = 1.0
    mr_l.inputs["To Min"].default_value = 0.52
    mr_l.inputs["To Max"].default_value = 1.25
    mr_l.clamp = True
    nt.links.new(lw.outputs["Facing"], mr_l.inputs["Value"])
    nt.links.new(mr_l.outputs["Result"], mul_f.inputs[1])

    if bsdf.inputs.get("Emission Color") is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
        nt.links.new(mul_f.outputs["Value"], bsdf.inputs["Emission Strength"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_furnace_amber_mat(name: str, strength: float = 14.0) -> bpy.types.Material:
    """Incandescent thermal furnace/crusher vent core shader with rich orange-gold gradient."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.08, 0.03, 0.01, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.35

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 0.60
    n1.inputs["Detail"].default_value = 7.0
    n1.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n1.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.20
    ramp.color_ramp.elements[0].color = (0.45, 0.08, 0.01, 1.0)
    e1 = ramp.color_ramp.elements.new(0.50)
    e1.color = (1.00, 0.34, 0.03, 1.0)
    ramp.color_ramp.elements[2].position = 0.80
    ramp.color_ramp.elements[2].color = (1.00, 0.76, 0.22, 1.0)
    nt.links.new(n1.outputs["Fac"], ramp.inputs["Fac"])

    if bsdf.inputs.get("Emission Color") is not None:
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_stratified_basalt_mat(
    name: str = "MN3_BasaltRock",
    *,
    uv_scale: float = 0.32,
    tint: tuple[float, float, float] = (0.16, 0.17, 0.19),
    vein_glow: bool = False,
) -> bpy.types.Material:
    """Real CC0 scanned `cliff_rock` triplanar PBR layered with dark volcanic basalt strata,
    deep geological crevices, and optional subtle subterranean mineral sheen (ZERO bare rock!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    # Start from real scanned `cliff_rock` via pbr_materials for full 2K CC0 albedo/normal/rough/AO/disp
    mat = pbr.get_layered_material(
        name,
        "cliff_rock",
        tint=tint,
        climate="volcanic",
        climate_amount=0.22,
        wealth=0.45,
        wear=0.68,
        uv_scale=uv_scale,
        triplanar=True,
        rough_bias=0.04,
        metallic_override=0.06,
        bump_strength=1.35,
    )
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return mat

    # Layer subtle world-space horizontal basalt strata bands + geological fracture bump on top!
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (600, -520)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 0.26
    wave.inputs["Distortion"].default_value = 6.5
    wave.inputs["Detail"].default_value = 8.0
    wave.inputs["Detail Roughness"].default_value = 0.68
    wave.location = (760, -520)
    nt.links.new(geom.outputs["Position"], wave.inputs["Vector"])

    # Multiply gentle stratified dark-to-slate contrast into existing Base Color link
    bc_inp = bsdf.inputs["Base Color"]
    if bc_inp.is_linked:
        prev_col = bc_inp.links[0].from_socket
        strata_col = nt.nodes.new("ShaderNodeMix")
        strata_col.data_type = "RGBA"
        strata_col.inputs[6].default_value = (0.52, 0.56, 0.64, 1.0)
        strata_col.inputs[7].default_value = (1.18, 1.12, 1.06, 1.0)
        strata_col.location = (880, 260)
        nt.links.new(wave.outputs["Fac"], strata_col.inputs[0])

        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs[0].default_value = 0.72
        mul.location = (980, 220)
        nt.links.new(prev_col, mul.inputs[6])
        nt.links.new(strata_col.outputs[2], mul.inputs[7])
        nt.links.new(mul.outputs[2], bc_inp)

    # Chain macro geological strata bump into existing Normal socket for crisp cliff relief at 1m..200m
    n_inp = bsdf.inputs["Normal"]
    strata_bump = nt.nodes.new("ShaderNodeBump")
    strata_bump.inputs["Strength"].default_value = 0.55
    strata_bump.inputs["Distance"].default_value = 0.65
    strata_bump.location = (940, -340)
    nt.links.new(wave.outputs["Fac"], strata_bump.inputs["Height"])
    if n_inp.is_linked:
        nt.links.new(n_inp.links[0].from_socket, strata_bump.inputs["Normal"])
    nt.links.new(strata_bump.outputs["Normal"], n_inp)

    if vein_glow:
        # Organic geological mineral fracture seams (distorted 3D wave bands masked by macro noise —
        # NEVER uniform Voronoi wireframe!) creating natural deep-core glowing amber/cyan rock fissures!
        n_mask = nt.nodes.new("ShaderNodeTexNoise")
        n_mask.inputs["Scale"].default_value = 0.14
        n_mask.inputs["Detail"].default_value = 6.0
        n_mask.inputs["Roughness"].default_value = 0.65
        n_mask.location = (600, -760)
        nt.links.new(geom.outputs["Position"], n_mask.inputs["Vector"])

        w_seam = nt.nodes.new("ShaderNodeTexWave")
        w_seam.wave_type = "BANDS"
        w_seam.bands_direction = "DIAGONAL"
        w_seam.inputs["Scale"].default_value = 0.11
        w_seam.inputs["Distortion"].default_value = 11.5
        w_seam.inputs["Detail"].default_value = 8.0
        w_seam.inputs["Detail Roughness"].default_value = 0.68
        w_seam.location = (600, -960)
        nt.links.new(geom.outputs["Position"], w_seam.inputs["Vector"])

        # Narrow crisp glowing hairline seam only where wave > 0.96 AND macro mineral pocket mask > 0.48!
        mr_line = nt.nodes.new("ShaderNodeMapRange")
        mr_line.inputs["From Min"].default_value = 0.955
        mr_line.inputs["From Max"].default_value = 0.998
        mr_line.inputs["To Min"].default_value = 0.0
        mr_line.inputs["To Max"].default_value = 1.0
        mr_line.clamp = True
        mr_line.location = (780, -960)
        nt.links.new(w_seam.outputs["Fac"], mr_line.inputs["Value"])

        mr_pock = nt.nodes.new("ShaderNodeMapRange")
        mr_pock.inputs["From Min"].default_value = 0.46
        mr_pock.inputs["From Max"].default_value = 0.72
        mr_pock.inputs["To Min"].default_value = 0.0
        mr_pock.inputs["To Max"].default_value = 2.2
        mr_pock.clamp = True
        mr_pock.location = (780, -760)
        nt.links.new(n_mask.outputs["Fac"], mr_pock.inputs["Value"])

        seam_str = nt.nodes.new("ShaderNodeMath")
        seam_str.operation = "MULTIPLY"
        seam_str.location = (960, -860)
        nt.links.new(mr_line.outputs["Result"], seam_str.inputs[0])
        nt.links.new(mr_pock.outputs["Result"], seam_str.inputs[1])

        # Sharp color-ramp split so mineral seams are EITHER pure rich geothermal amber OR pure electric cyan
        # (NEVER linear orange+cyan=white desaturation!)
        n_hue = nt.nodes.new("ShaderNodeTexNoise")
        n_hue.inputs["Scale"].default_value = 0.08
        n_hue.inputs["Detail"].default_value = 2.0
        n_hue.location = (600, -1140)
        nt.links.new(geom.outputs["Position"], n_hue.inputs["Vector"])

        hue_ramp = nt.nodes.new("ShaderNodeValToRGB")
        hue_ramp.color_ramp.interpolation = "CONSTANT"
        hue_ramp.color_ramp.elements[0].position = 0.0
        hue_ramp.color_ramp.elements[0].color = (1.00, 0.30, 0.02, 1.0)  # Pure saturated geothermal amber
        hue_ramp.color_ramp.elements[1].position = 0.50
        hue_ramp.color_ramp.elements[1].color = (0.02, 0.74, 1.00, 1.0)  # Pure saturated electric cyan
        hue_ramp.location = (820, -1140)
        nt.links.new(n_hue.outputs["Fac"], hue_ramp.inputs["Fac"])

        if bsdf.inputs.get("Emission Color") is not None:
            nt.links.new(hue_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
            nt.links.new(seam_str.outputs["Value"], bsdf.inputs["Emission Strength"])

    return mat


def build_mine_v3_materials(
    theme: str = "megamine",
) -> dict[str, bpy.types.Material]:
    """Builds all 54 PBR materials (`38 industrial_heavy variant slots + 16 deep-core mining slots`).

    Themes:
      - 'megamine': Open-pit volcanic basalt quarry + weathered ochre/gunmetal + electric cyan & amber
      - 'cavern':   Deep-core subterranean cavern + glowing mineral veins + crisp industrial steel
      - 'bridge':   Navigable Bore Operations Bridge + ultra-clear glass + crisp MIN-04/PWR-07/ENG-02 UI

    ZERO `dark_metal` (diamond-plate tread) anywhere! `rusty_grate` strictly on `mk_grate`.
    """
    is_cav = (theme == "cavern")
    is_brg = (theme == "bridge")
    clim = "none" if (is_cav or is_brg) else "volcanic"
    camt = 0.0 if (is_cav or is_brg) else 0.24
    wlth = 0.64 if is_brg else (0.54 if is_cav else 0.46)
    wr = 0.38 if is_brg else (0.54 if is_cav else 0.64)
    pfx = f"MN3_{theme}"

    # Start from our authentic `industrial_heavy` 38-slot variant material set
    mats = dict(mkv.build_variant_materials("industrial_heavy"))

    # Override all key base slots with theme-prefixed datablocks for disciplined mining cohesion!
    mats["mk_armor_hull"] = pbr.get_layered_material(
        f"{pfx}_mk_armor", "brushed_titanium",
        tint=(0.21, 0.22, 0.24), climate=clim, climate_amount=camt * 0.42,
        wealth=wlth, wear=wr * 0.85, uv_scale=0.58, triplanar=True,
        rough_bias=0.00, metallic_override=0.76, bump_strength=0.54,
    )
    mats["mk_gunmetal"] = pbr.get_layered_material(
        f"{pfx}_mk_gunmetal", "brushed_titanium",
        tint=(0.11, 0.125, 0.145), climate=clim, climate_amount=camt * 0.34,
        wealth=wlth, wear=wr * 0.90, uv_scale=0.72, triplanar=True,
        rough_bias=0.00, metallic_override=0.86, bump_strength=0.52,
    )
    mats["mk_steel_frame"] = pbr.get_layered_material(
        f"{pfx}_mk_frame", "painted_steel",
        tint=(0.18, 0.19, 0.21), climate=clim, climate_amount=camt * 0.38,
        wealth=wlth, wear=wr, uv_scale=0.60, triplanar=True,
        rough_bias=0.02, metallic_override=0.78, bump_strength=0.60,
    )
    mats["mk_steel_dark"] = pbr.get_layered_material(
        f"{pfx}_mk_dark", "brushed_titanium",
        tint=(0.055, 0.062, 0.072), climate=clim, climate_amount=camt * 0.22,
        wealth=wlth, wear=wr * 0.85, uv_scale=0.75, triplanar=True,
        rough_bias=0.04, metallic_override=0.84, bump_strength=0.48,
    )
    mats["mk_concrete"] = pbr.get_layered_material(
        f"{pfx}_mk_conc", "concrete_brutalist",
        tint=(0.145, 0.150, 0.160), climate=clim, climate_amount=camt * 0.45,
        wealth=wlth * 0.80, wear=wr, uv_scale=0.68, triplanar=True,
        rough_bias=0.06, metallic_override=0.0, bump_strength=1.45,
    )
    mats["mk_ceramic_tile"] = pbr.get_layered_material(
        f"{pfx}_mk_deck", "concrete_brutalist",
        tint=(0.058, 0.066, 0.076) if is_brg else (0.095, 0.100, 0.108),
        climate=clim, climate_amount=camt * 0.20, wealth=wlth, wear=wr * 0.82,
        uv_scale=0.88 if is_brg else 0.68, triplanar=True, rough_bias=-0.10 if is_brg else 0.02,
        metallic_override=0.22 if is_brg else 0.06, bump_strength=0.95,
    )
    mats["mk_hazard_yellow"] = pbr.get_layered_material(
        f"{pfx}_mk_hazyel", "painted_steel",
        tint=(0.96, 0.62, 0.04), climate=clim, climate_amount=camt * 0.16,
        wealth=0.68, wear=wr * 0.72, uv_scale=0.78, triplanar=True,
        rough_bias=-0.04, metallic_override=0.14, bump_strength=0.42,
    )
    mats["mk_grate"] = pbr.get_layered_material(
        f"{pfx}_mk_grate", "rusty_grate",
        tint=(0.16, 0.15, 0.14), climate=clim, climate_amount=camt * 0.25,
        wealth=0.52, wear=0.78, uv_scale=1.15, triplanar=True,
        rough_bias=0.02, metallic_override=0.84, bump_strength=1.10,
    )
    mats["mk_upholstery"] = pbr.get_layered_material(
        f"{pfx}_mk_upholstery", "canvas_tarp",
        tint=(0.11, 0.115, 0.125), climate="none", climate_amount=0.0,
        wealth=0.78, wear=0.30, uv_scale=1.8, triplanar=True,
        rough_bias=0.22, metallic_override=0.0, bump_strength=0.48,
    )
    mats["mkv_ind_cast"] = pbr.get_layered_material(
        f"{pfx}_ind_cast", "painted_steel",
        tint=(0.17, 0.18, 0.20), climate=clim, climate_amount=camt * 0.24,
        wealth=0.48, wear=0.64, uv_scale=0.64, triplanar=True,
        rough_bias=0.04, metallic_override=0.78, bump_strength=0.68,
    )
    mats["mkv_ind_pipe_orange"] = pbr.get_layered_material(
        f"{pfx}_ind_pipe_org", "painted_steel",
        tint=(0.76, 0.34, 0.06), climate=clim, climate_amount=camt * 0.18,
        wealth=0.54, wear=0.56, uv_scale=0.75, triplanar=True,
        rough_bias=-0.02, metallic_override=0.38, bump_strength=0.52,
    )
    # 100% Opaque Industrial Obsidian Glaze (replaces ALL translucent glass on Nanite mine geometry!)
    obsidian_mat = pbr.get_layered_material(
        f"{pfx}_obsidian_glaze", "brushed_titanium",
        tint=(0.04, 0.06, 0.08), climate="none", climate_amount=0.0,
        wealth=0.82, wear=0.18, uv_scale=0.65, triplanar=True,
        rough_bias=-0.22, metallic_override=0.86, bump_strength=0.18,
    )
    mats["mk_glass"] = obsidian_mat
    mats["mk_emissive_cyan"] = pbr.get_emissive_material(f"{pfx}_emi_cyan", (0.10, 0.88, 1.00), strength=8.5)
    mats["mk_emissive_amber"] = pbr.get_emissive_material(f"{pfx}_emi_amber", (1.00, 0.50, 0.08), strength=8.0 if is_brg else 9.5)
    mats["mk_emissive_warm"] = pbr.get_emissive_material(f"{pfx}_emi_warm", (1.00, 0.80, 0.44), strength=6.2 if is_brg else 8.8)
    mats["mk_emissive_red"] = pbr.get_emissive_material(f"{pfx}_emi_red", (1.00, 0.12, 0.05), strength=12.0)
    mats["mk_ui_screen"] = mk._make_atlas_material(
        f"{pfx}_ui", mk.UI_ATLAS_PATH, emission_strength=4.5 if is_brg else 3.4, roughness=0.12, base_mult=0.18,
    )
    mats["mk_signage_plate"] = mk._make_atlas_material(
        f"{pfx}_sign", mk.SIGNAGE_ATLAS_PATH, emission_strength=2.2, roughness=0.26, base_mult=0.52,
    )

    # 16 Deep-Core Mining v3 Extra Materials — 100% Scanned PBR everywhere!
    extra: dict[str, bpy.types.Material] = {
        "mn3_concrete_bastion": pbr.get_layered_material(
            f"{pfx}_conc_bastion", "concrete_brutalist",
            tint=(0.145, 0.150, 0.160) if not is_cav else (0.125, 0.132, 0.145),
            climate=clim, climate_amount=camt * 0.45, wealth=wlth * 0.72, wear=min(0.88, wr * 1.15),
            uv_scale=0.68, triplanar=True, rough_bias=0.06, metallic_override=0.0, bump_strength=1.48,
        ),
        "mn3_gunmetal_forged": pbr.get_layered_material(
            f"{pfx}_gunmetal_forged", "brushed_titanium",
            tint=(0.115, 0.130, 0.155), climate=clim, climate_amount=camt * 0.34,
            wealth=wlth * 0.86, wear=wr * 0.92, uv_scale=0.58, triplanar=True,
            rough_bias=-0.04, metallic_override=0.84, bump_strength=0.72,
        ),
        "mn3_steel_weathered": pbr.get_layered_material(
            f"{pfx}_steel_weath", "painted_steel",
            tint=(0.18, 0.19, 0.21), climate=clim, climate_amount=camt * 0.40,
            wealth=wlth * 0.84, wear=wr * 1.02, uv_scale=0.62, triplanar=True,
            rough_bias=0.02, metallic_override=0.76, bump_strength=0.82,
        ),
        "mn3_mining_ochre": pbr.get_layered_material(
            f"{pfx}_mining_ochre", "painted_steel",
            tint=(0.68, 0.36, 0.05), climate=clim, climate_amount=camt * 0.22,
            wealth=0.50, wear=wr * 0.95, uv_scale=0.62, triplanar=True,
            rough_bias=0.02, metallic_override=0.34, bump_strength=0.70,
        ),
        "mn3_corrugated_rust": pbr.get_layered_material(
            f"{pfx}_corrug_rust", "corrugated_rust",
            tint=(0.44, 0.20, 0.10), climate=clim, climate_amount=camt * 0.30,
            wealth=0.34, wear=0.76, uv_scale=0.56, triplanar=True,
            rough_bias=0.06, metallic_override=0.58, bump_strength=1.02,
        ),
        "mn3_hazard_yellow": pbr.get_layered_material(
            f"{pfx}_hazard_yel", "painted_steel",
            tint=(0.96, 0.64, 0.04), climate=clim, climate_amount=camt * 0.16,
            wealth=0.68, wear=wr * 0.72, uv_scale=0.78, triplanar=True,
            rough_bias=-0.04, metallic_override=0.14, bump_strength=0.44,
        ),
        "mn3_asphalt_apron": pbr.get_layered_material(
            f"{pfx}_asphalt", "asphalt_pad",
            tint=(0.082, 0.088, 0.096), climate=clim, climate_amount=camt * 0.30,
            wealth=wlth, wear=wr, uv_scale=0.32, triplanar=True,
            rough_bias=-0.04, metallic_override=0.08, bump_strength=0.88,
        ),
        "mn3_pad_deck": pbr.make_scifi_pad_material(
            f"{pfx}_scifi_pad", climate="volcanic", wealth=0.64,
        ),
        "mn3_basalt_rock": make_stratified_basalt_mat(
            f"{pfx}_basalt_rock",
            uv_scale=0.42 if is_cav else 0.28,
            tint=(0.14, 0.155, 0.18) if is_cav else (0.125, 0.132, 0.148),
            vein_glow=is_cav,
        ),
        "mn3_crystal_cyan": _make_crystal_vein_mat(
            f"{pfx}_cryst_cyan",
            base_rgb=(0.02, 0.42, 0.68),
            emit_rgb=(0.04, 0.80, 1.00),
            strength=3.6 if is_cav else 6.5,
        ),
        "mn3_crystal_amber": _make_crystal_vein_mat(
            f"{pfx}_cryst_amber",
            base_rgb=(0.56, 0.20, 0.02),
            emit_rgb=(1.00, 0.42, 0.03),
            strength=3.8 if is_cav else 6.8,
        ),
        "mn3_plasma_cyan": _make_plasma_beam_mat(
            f"{pfx}_plasma_cyan",
            rgb=(0.04, 0.80, 1.00),
            strength=5.8 if is_cav else 12.5,
            blend=0.38,
        ),
        "mn3_plasma_core": _make_plasma_beam_mat(
            f"{pfx}_plasma_core",
            rgb=(0.52, 0.96, 1.00),
            strength=10.5 if is_cav else 19.0,
            blend=0.58,
        ),
        "mn3_furnace_amber": _make_furnace_amber_mat(f"{pfx}_furnace", strength=11.5),
        "mn3_clear_glass": obsidian_mat,
        "mn3_visor_glass": obsidian_mat,
        "mn3_obsidian_glaze": obsidian_mat,
    }
    mats.update(extra)
    return mats


# ---------------------------------------------------------------------------
# `MineBuilder(mkv.VariantBuilder)`: 54-Slot Monumental & Subterranean CAD Engine
# ---------------------------------------------------------------------------
def _chamfer_rect(hw: float, hd: float, cut: float) -> list[tuple[float, float]]:
    c = min(cut, hw * 0.44, hd * 0.44)
    return [
        (-hw + c, -hd), (hw - c, -hd),
        (hw, -hd + c), (hw, hd - c),
        (hw - c, hd), (-hw + c, hd),
        (-hw, hd - c), (-hw, -hd + c),
    ]


def _oct_pts(r: float) -> list[tuple[float, float]]:
    return [
        (math.cos(i * math.pi / 4.0 + math.pi / 8.0) * r,
         math.sin(i * math.pi / 4.0 + math.pi / 8.0) * r)
        for i in range(8)
    ]


class MineBuilder(mkv.VariantBuilder):
    """Monumental + subterranean + micro-detail mining CAD builder supporting all 54 MN3_SLOTS."""

    def _tag(self, faces, mat: str) -> None:
        idx = MN3_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def include_part(
        self,
        builder_fn: Callable[[mk.MicroBuilder], None],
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
        """Safe BMesh cross-kitbash override: keys vertex map by BMVert object (never uninitialized v.index!)."""
        tmp = MineBuilder(f"{self.name}_inc")
        builder_fn(tmp)

        if keep_box is not None:
            kmin, kmax = keep_box
            for bname, bm in list(tmp.buckets.items()):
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
                allowed_idx = {MN3_SLOT_IDX[m] for m in allowed_mats if m in MN3_SLOT_IDX} if allowed_mats else None
                for bname, bm in list(tmp.buckets.items()):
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
                if k in MN3_SLOT_IDX and v in MN3_SLOT_IDX:
                    idx_remap[MN3_SLOT_IDX[k]] = MN3_SLOT_IDX[v]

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

    def pad_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        depth: float,
        mat: str = "mn3_pad_deck",
    ) -> None:
        """Horizontal +Z quad with exact 0..1 UVs for `make_scifi_pad_material()` (ZERO helicopter 'H'!)."""
        hw, hd = width * 0.5, depth * 0.5
        cx, cy, cz = center
        pts = [
            tuple(self.xform @ Vector((cx - hw, cy - hd, cz))),
            tuple(self.xform @ Vector((cx + hw, cy - hd, cz))),
            tuple(self.xform @ Vector((cx + hw, cy + hd, cz))),
            tuple(self.xform @ Vector((cx - hw, cy + hd, cz))),
        ]
        self.atlas_quads.append((pts, mat, (0.0, 0.0, 1.0, 1.0)))

    def truss_span(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float,
        height: float,
        bays: int,
        chord_r: float = 0.14,
        brace_r: float = 0.09,
        mat: str = "mn3_steel_weathered",
    ) -> None:
        """True 3D triangulated heavy industrial box-truss span between p0 and p1."""
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 1e-3 or bays < 1:
            return
        fwd = d.normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(fwd.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        right = fwd.cross(up).normalized()
        up = right.cross(fwd).normalized()

        hw, hh = width * 0.5, height * 0.5
        corners = [(-hw, -hh), (+hw, -hh), (+hw, +hh), (-hw, +hh)]
        for cx, cz in corners:
            off = right * cx + up * cz
            self.beam(tuple(v0 + off), tuple(v1 + off), chord_r * 2.0, chord_r * 2.0, mat, bucket="struct")

        for bi in range(bays + 1):
            t = bi / bays
            base = v0.lerp(v1, t)
            pts = [base + right * cx + up * cz for cx, cz in corners]
            for ci in range(4):
                self.beam(tuple(pts[ci]), tuple(pts[(ci + 1) % 4]), brace_r * 1.8, brace_r * 1.8, mat, bucket="mech")
            if bi < bays:
                nxt = v0.lerp(v1, (bi + 1) / bays)
                npts = [nxt + right * cx + up * cz for cx, cz in corners]
                for side_a, side_b in ((0, 3), (1, 2)):
                    if bi % 2 == 0:
                        self.beam(tuple(pts[side_a]), tuple(npts[side_b]), brace_r * 1.6, brace_r * 1.6, mat, bucket="mech")
                    else:
                        self.beam(tuple(pts[side_b]), tuple(npts[side_a]), brace_r * 1.6, brace_r * 1.6, mat, bucket="mech")
                self.beam(tuple(pts[3]), tuple(npts[2]), brace_r * 1.4, brace_r * 1.4, mat, bucket="mech")
                self.beam(tuple(pts[0]), tuple(npts[1]), brace_r * 1.4, brace_r * 1.4, mat, bucket="mech")

    def panel_seam_bands(
        self,
        z_levels: list[float],
        pts_fn: Callable[[float], list[tuple[float, float]]],
        band_h: float = 0.55,
        outset: float = 1.018,
        mat: str = "mn3_steel_weathered",
        bucket: str = "struct",
    ) -> None:
        """Adds crisp 3D horizontal architectural expansion-joint belt bands around tapered concrete monoliths."""
        for bz in z_levels:
            pts = [(x * outset, y * outset) for x, y in pts_fn(bz)]
            self.tapered_prism(pts, pts, bz - band_h * 0.5, bz + band_h * 0.5, mat=mat, bucket=bucket)

    def crystal_cluster(
        self,
        center: tuple[float, float, float],
        normal: tuple[float, float, float],
        *,
        scale: float = 1.0,
        count: int = 5,
        seed: int = 1,
        mat: str = "mn3_crystal_cyan",
    ) -> None:
        """Sculpted faceted hexagonal mineral crystal spire cluster jutting out of basalt cavern rock!"""
        n_vec = Vector(normal)
        if n_vec.length < 1e-4:
            n_vec = Vector((0.0, 0.0, 1.0))
        else:
            n_vec.normalize()
        q = n_vec.to_track_quat("Z", "Y")
        self.push_xform(Matrix.Translation(Vector(center)) @ q.to_matrix().to_4x4())
        for i in range(count):
            a = (i * 2.39996 + seed * 1.37) % (2.0 * math.pi)
            tilt = (0.14 + 0.42 * ((i * 37 + seed * 13) % 10) / 10.0) if i > 0 else 0.05
            ox = math.cos(a) * 0.34 * scale * (0.0 if i == 0 else 1.0)
            oy = math.sin(a) * 0.34 * scale * (0.0 if i == 0 else 1.0)
            r_base = (0.28 if i == 0 else 0.16 + 0.10 * ((i + seed) % 3) / 2.0) * scale
            h_body = (1.65 if i == 0 else 0.85 + 0.72 * ((i * 7 + seed) % 5) / 4.0) * scale
            h_tip = h_body * 0.34
            m_sp = Matrix.Translation(Vector((ox, oy, -0.15 * scale))) @ Euler((tilt * math.sin(a), tilt * math.cos(a), a), "XYZ").to_matrix().to_4x4()
            self.push_xform(m_sp)
            # Hexagonal prism shaft + faceted pyramidal crystal point
            self.cylinder((0.0, 0.0, h_body * 0.5), r_base, h_body, mat, segs=6, bucket="crystal", r_top=r_base * 0.82)
            self.cylinder((0.0, 0.0, h_body + h_tip * 0.5), r_base * 0.82, h_tip, mat, segs=6, bucket="crystal", r_top=0.015)
            self.pop_xform()
        self.pop_xform()

    def ore_rock_chunk(
        self,
        center: tuple[float, float, float],
        radius: tuple[float, float, float],
        seed: int = 1,
        mat: str = "mn3_basalt_rock",
    ) -> None:
        """Jagged faceted basalt ore boulder for skip cars, hoppers, and cavern talus."""
        bm = self._bm("rock")
        m = self._xf(Matrix.Translation(Vector(center)) @ Matrix.Diagonal((radius[0], radius[1], radius[2], 1.0)))
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        verts = set(res["verts"])
        for v in verts:
            p = v.co
            d = (
                0.22 * math.sin(p.x * 3.7 + seed) * math.cos(p.y * 4.1 - seed * 0.7)
                + 0.14 * math.cos(p.z * 5.3 + seed * 1.4)
            )
            v.co = m @ (p * (1.0 + d))
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def _build_bucket_obj(self, bucket: str, bm: bmesh.types.BMesh, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for slot_name in MN3_SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg = MN3_BUCKETS[bucket]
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
                    lp[uv_layer].uv = (co.x * 0.25, co.y * 0.25)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * 0.25, co.z * 0.25)
                else:
                    lp[uv_layer].uv = (co.x * 0.25, co.z * 0.25)
        bm_uv.to_mesh(eval_mesh)
        bm_uv.free()

        if bucket == "crystal":
            eval_mesh.polygons.foreach_set("use_smooth", [False] * len(eval_mesh.polygons))
        else:
            eval_mesh.polygons.foreach_set("use_smooth", [True] * len(eval_mesh.polygons))
            sharp_deg = angle_deg if b_width == 0.0 else max(angle_deg, 42.0)
            if hasattr(eval_mesh, "set_sharp_from_angle"):
                eval_mesh.set_sharp_from_angle(angle=math.radians(sharp_deg))

        out_obj = bpy.data.objects.new(f"{self.name}_{bucket}", eval_mesh)
        bpy.context.scene.collection.objects.link(out_obj)

        if bucket not in ("raw", "smooth", "rock", "crystal"):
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
                f.material_index = MN3_SLOT_IDX[mat]
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_atlas")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in MN3_SLOTS:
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
            raise RuntimeError(f"MineBuilder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()

        joined = bpy.context.view_layer.objects.active
        mesh = joined.data

        # Blender 5.2.1 safe slot compaction: save & remap material_index BEFORE clear()!
        orig_mat_indices = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", orig_mat_indices)
        used_indices = sorted(set(orig_mat_indices))
        remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
        slot_keys = [MN3_SLOTS[i] for i in used_indices]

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
# SHARED HELPER: Heavy Cavern Arch Rib Geometry (reused cleanly inside Cavern too!)
# ===========================================================================
def _add_cavern_arch_rib_geom(
    b: MineBuilder,
    *,
    y_center: float = 0.0,
    span_x: float = 28.0,
    crown_z: float = 22.0,
    add_micro_parts: bool = True,
) -> None:
    """Monumental 28m-span x 22m-tall subterranean bolted steel-and-concrete arch rib
    with hydraulic rock-bolting jacks, hanging mine floodlight banks & overhead monorail."""
    hx = span_x * 0.5
    b.push_xform(Matrix.Translation(Vector((0.0, y_center, 0.0))))

    # 1. Twin Massive Battered Concrete Haunch Footing Piers (Z = -3.0..+6.4m) w/ expansion seams & rub plates!
    for sx in (-1.0, 1.0):
        px = sx * (hx - 1.4)
        b.tapered_prism(_chamfer_rect(2.4, 2.5, 0.55), _chamfer_rect(1.75, 2.0, 0.42), -3.0, 6.2,
                        mat="mn3_concrete_bastion", bucket="mega", center=(px, 0.0, 0.0))
        for bz, bw, bd in ((1.2, 2.15, 2.28), (3.4, 1.98, 2.14), (5.2, 1.86, 2.06)):
            b.tapered_prism(_chamfer_rect(bw, bd, 0.45), _chamfer_rect(bw, bd, 0.45),
                            bz - 0.14, bz + 0.14, mat="mn3_steel_weathered", bucket="struct", center=(px, 0.0, 0.0))
        # Vertical forged steel structural rub-ribs on the inner traffic face of each concrete pier
        for ry_r in (-1.15, +1.15):
            b.beam((px - sx * 2.05, ry_r, 0.0), (px - sx * 1.72, ry_r, 6.2), 0.24, 0.28, "mn3_gunmetal_forged", bucket="struct")
        b.chamfer_box((px, 0.0, 6.45), (3.8, 4.2, 0.75), cut=0.35, mat="mn3_gunmetal_forged", bucket="monolith")
        # Hazard safety bumper along inner traffic face of pier foot
        b.hazard_bumper((px - sx * 2.12, -2.0, 0.9), (px - sx * 2.12, +2.0, 0.9), radius=0.14, segments=7)

    # 2. Multi-Segment Double-Flanged Sweeping Parabolic Steel Box-Arch Rib (X = -12.6..+12.6, Z = 6.4..21.8m)
    n_seg = 12
    pts_in: list[tuple[float, float]] = []
    pts_out: list[tuple[float, float]] = []
    r_in_x, r_in_z = hx - 1.85, crown_z - 7.6
    r_out_x, r_out_z = hx - 0.15, crown_z - 5.6
    for i in range(n_seg + 1):
        ang = math.pi * (1.0 - i / n_seg)  # pi -> 0 (left to right)
        ca, sa = math.cos(ang), math.sin(ang)
        pts_in.append((ca * r_in_x, 6.2 + sa * r_in_z))
        pts_out.append((ca * r_out_x, 6.2 + sa * r_out_z))

    # Inner & outer heavy box-arch chords + triangulated steel web struts + bolted splice collars!
    for i in range(n_seg):
        x0i, z0i = pts_in[i]
        x1i, z1i = pts_in[i + 1]
        x0o, z0o = pts_out[i]
        x1o, z1o = pts_out[i + 1]
        # Twin parallel arch ribs (Y = -1.15 and +1.15) joined by heavy bolted web diaphragm!
        for sy in (-1.12, +1.12):
            b.beam((x0i, sy, z0i), (x1i, sy, z1i), 0.56, 0.62, "mn3_gunmetal_forged", bucket="monolith")
            b.beam((x0o, sy, z0o), (x1o, sy, z1o), 0.68, 0.72, "mn3_steel_weathered", bucket="monolith")
            # Diagonal web truss brace inside the rib depth
            b.beam((x0i, sy, z0i), (x1o, sy, z1o), 0.28, 0.34, "mn3_mining_ochre", bucket="struct")
            b.beam((x0o, sy, z0o), (x1i, sy, z1i), 0.24, 0.30, "mn3_gunmetal_forged", bucket="struct")
        # Transverse tie struts linking the twin parallel rib faces
        b.beam((x0i, -1.12, z0i), (x0i, +1.12, z0i), 0.36, 0.38, "mn3_gunmetal_forged", bucket="struct")
        b.beam((x0o, -1.12, z0o), (x0o, +1.12, z0o), 0.42, 0.42, "mn3_steel_weathered", bucket="struct")
        # Bolted splice plate + amber work marker on inner soffit
        mx_i, mz_i = (x0i + x1i) * 0.5, (z0i + z1i) * 0.5
        if i in (2, 5, 6, 9):
            b.box((mx_i, 0.0, mz_i - 0.12), (0.95, 1.85, 0.18), "mk_emissive_amber", bucket="raw")

    # 3. 10 Radial Hydraulic Rock-Bolting Anchor Jacks thrusting outward into cavern basalt ceiling!
    for ji in range(1, n_seg):
        if ji % 2 == 0 or ji in (1, n_seg - 1):
            xo, zo = pts_out[ji]
            xi, zi = pts_in[ji]
            dir_v = Vector((xo - xi, 0.0, zo - zi)).normalized()
            p_base = Vector((xo, 0.0, zo))
            p_mid = p_base + dir_v * 1.45
            p_tip = p_base + dir_v * 2.85
            b.tube(tuple(p_base), tuple(p_mid), 0.26, "mn3_mining_ochre", segs=14, bucket="smooth")
            b.tube(tuple(p_mid), tuple(p_tip), 0.15, "mk_chrome", segs=12, bucket="smooth")
            # Square forged rock-bearing anchor plate pressing into rock
            q_j = dir_v.to_track_quat("Z", "Y").to_euler()
            b.chamfer_box(tuple(p_tip), (1.35, 1.65, 0.24), cut=0.14, mat="mn3_gunmetal_forged", bucket="struct", rot=tuple(q_j))

    # 4. Suspended Overhead Heavy Ore-Conveyor Monorail I-Beam Track + High-Bay Mine Floods!
    z_mono = crown_z - 3.8
    b.ibeam((0.0, -2.4, z_mono), (0.0, +2.4, z_mono), 1.15, 0.85, 0.14, 0.16, mat="mn3_mining_ochre", bucket="struct")
    for sy in (-1.0, +1.0):
        b.beam((0.0, sy, z_mono + 0.55), (0.0, sy, crown_z - 1.2), 0.36, 0.36, "mn3_gunmetal_forged", bucket="struct")
        b.beam((-2.8, sy, crown_z - 1.8), (0.0, sy, z_mono + 0.35), 0.22, 0.24, "mn3_steel_weathered", bucket="mech")
        b.beam((+2.8, sy, crown_z - 1.8), (0.0, sy, z_mono + 0.35), 0.22, 0.24, "mn3_steel_weathered", bucket="mech")
    # Hanging dual sodium mine floodlight pods flanking the monorail
    for sx in (-4.8, +4.8):
        b.beam((sx, 0.0, crown_z - 2.6), (sx, 0.0, crown_z - 4.6), 0.24, 0.24, "mn3_gunmetal_forged", bucket="mech")
        b.chamfer_box((sx, 0.0, crown_z - 4.85), (2.2, 1.05, 0.45), cut=0.08, mat="mn3_gunmetal_forged", bucket="struct")
        b.box((sx, 0.0, crown_z - 5.10), (1.85, 0.72, 0.10), "mk_emissive_warm", bucket="raw")

    if add_micro_parts:
        b.include_part(mkv.build_floodlight_industrial_heavy, loc=(-8.4, -1.2, 15.2), rot_deg=(0.0, 148.0, 0.0), scale=1.15)
        b.include_part(mkv.build_floodlight_industrial_heavy, loc=(+8.4, -1.2, 15.2), rot_deg=(0.0, -148.0, 0.0), scale=1.15)
        b.include_part(mk.build_mk_pipe_bundle_4m, loc=(-11.6, 0.0, 8.2), rot_deg=(0.0, 0.0, 90.0), scale=1.10)
        b.include_part(mk.build_mk_pipe_bundle_4m, loc=(+11.6, 0.0, 8.2), rot_deg=(0.0, 0.0, -90.0), scale=1.10)

    b.pop_xform()


# ===========================================================================
# MODULE 1: `mn3_excavator_bore_bridge_84m`
# Colossal SINGLE UNIFIED 84m-span x 36m-tall Cantilevered Plasma-Bore Excavator Bridge!
# ===========================================================================
def build_mn3_excavator_bore_bridge_84m(b: MineBuilder) -> None:
    # Span X = -42..+42m (84m unified megastructure!), Deck Z = +6..+12m, Turret Crown Z = +36m!
    # Piers plunge cleanly down to Z = -28m so they anchor solidly into steep terraced quarry walls!
    # 1. Twin Colossal Battered Concrete & Gunmetal Quarry Abutment Piers at X = -37m & +37m!
    for sx in (-1.0, 1.0):
        px = sx * 36.8
        # Massive battered concrete abutment pier (Z = -28..+8.5m) with crisp expansion-joint collars!
        b.tapered_prism(_chamfer_rect(6.8, 10.2, 1.8), _chamfer_rect(5.2, 8.2, 1.4), -28.0, 8.5,
                        mat="mn3_concrete_bastion", bucket="mega", center=(px, 0.0, 0.0))
        # Crisp 3D concrete panel expansion-joint belt ribs (Law 1: ZERO bare slab!)
        for bz in (-20.0, -12.0, -4.0, 3.0):
            t = (bz + 28.0) / 36.5
            hw = 6.8 - 1.6 * t
            hd = 10.2 - 2.0 * t
            b.tapered_prism(_chamfer_rect(hw * 1.025, hd * 1.025, 1.5), _chamfer_rect(hw * 1.025, hd * 1.025, 1.5),
                            bz - 0.42, bz + 0.42, mat="mn3_steel_weathered", bucket="struct", center=(px, 0.0, 0.0))
        # Twin exterior battered concrete buttress fins gripping the quarry bench rock
        for sy in (-1.0, 1.0):
            b.beam((px + sx * 4.5, sy * 7.2, -26.0), (px + sx * 1.5, sy * 5.8, 8.2), 2.2, 2.8, "mn3_concrete_bastion", bucket="mega")
            gdl.dress_structural_beam_leg(
                b, (px + sx * 4.5, sy * 7.2, -26.0), (px + sx * 1.5, sy * 5.8, 8.2),
                2.2, 2.8, n_collars=6, add_pipe=True, add_flange_ribs=True, pal=gdl.MINE_V3_PAL,
            )
            # Massive Diagonal Cantilever Steel Haunch Box-Struts supporting the 84m bridge span!
            h0_lo = (px - sx * 4.2, sy * 5.4, -12.0)
            h1_lo = (px - sx * 18.5, sy * 5.4, 6.2)
            h0_hi = (px - sx * 4.4, sy * 5.4, -3.5)
            h1_hi = (px - sx * 12.2, sy * 5.4, 6.2)
            b.beam(h0_lo, h1_lo, 1.85, 2.1, "mn3_gunmetal_forged", bucket="monolith")
            b.beam(h0_hi, h1_hi, 1.25, 1.45, "mn3_mining_ochre", bucket="struct")
            # Track M1 Overhaul: Riveted flange collars, gusset plates, web truss lacing & hydraulic shock cylinders!
            gdl.dress_structural_beam_leg(b, h0_lo, h1_lo, 1.85, 2.1, n_collars=5, add_pipe=True, add_flange_ribs=True, pal=gdl.MINE_V3_PAL)
            gdl.dress_structural_beam_leg(b, h0_hi, h1_hi, 1.25, 1.45, n_collars=3, add_pipe=False, add_flange_ribs=True, pal=gdl.MINE_V3_PAL)
            # Triangulated diagonal lattice web linking upper & lower cantilever haunches
            for frac in (0.25, 0.55, 0.82):
                pa = Vector(h0_lo).lerp(Vector(h1_lo), frac)
                pb = Vector(h0_hi).lerp(Vector(h1_hi), min(0.95, frac + 0.08))
                b.beam(tuple(pa), tuple(pb), 0.44, 0.44, "mn3_steel_weathered", bucket="mech")
            # Heavy 2-stage hydraulic stabilizer shock piston locking cantilever haunch back into pier face!
            gdl.add_hydraulic_stabilizer(
                b,
                (px - sx * 5.8, sy * 5.4, -18.5),
                (px - sx * 12.6, sy * 5.4, -1.2),
                barrel_r=0.58,
                pal=gdl.MINE_V3_PAL,
            )
        # Transverse X-brace stiffening frame tying -Y and +Y diagonal cantilever haunches beneath bridge
        for frac in (0.38, 0.72):
            hx = (px - sx * 4.2) + (-sx * 14.3) * frac
            hz = -12.0 + 18.2 * frac
            b.beam((hx, -5.4, hz), (hx, +5.4, hz), 0.58, 0.58, "mn3_gunmetal_forged", bucket="struct")
        b.beam((px - sx * 9.6, -5.4, -5.1), (px - sx * 14.5, +5.4, +1.1), 0.36, 0.36, "mn3_steel_weathered", bucket="mech")
        b.beam((px - sx * 9.6, +5.4, -5.1), (px - sx * 14.5, -5.4, +1.1), 0.36, 0.36, "mn3_steel_weathered", bucket="mech")

        # Track M1 Overhaul: Eliminate bare monolith faces on ALL 4 sides of BOTH giant vertical abutment piers!
        # (Z = -28..+8.5m: bot hw=6.8, hd=10.2, cut=1.8; top hw=5.2, hd=8.2, cut=1.4)
        # 1a. Inner Pit-Facing (-sx) & Outer (+sx) Pier Walls: Full-Height X-Truss Exoskeleton, Triple Slurry Pipe
        #     Manifolds w/ Flanges & Valves, Multi-Tier Inspection Catwalks, Caged Access Ladders & Floodlights!
        for face_s in (-1.0, 1.0):
            xf_bot = px + face_s * 6.8
            xf_top = px + face_s * 5.2
            M_pier_x, pw_x, ph_x = gdl.wall_frame_from_quad(
                (xf_bot, -8.2, -26.5), (xf_bot, +8.2, -26.5),
                (xf_top, +6.6,  +7.8), (xf_top, -6.6,  +7.8),
                outward_hint=(face_s, 0.0, 0.0),
            )
            b.push_xform(M_pier_x)
            # Exposed 4-tier diagonal steel X-brace exoskeleton framing the entire 34m pier face!
            gdl.add_x_brace_truss_bay(
                b, pw_x * 0.82, ph_x * 0.90, y_off=-0.52,
                chord_w=0.46, brace_w=0.28, bays_z=4, gussets=True, pal=gdl.MINE_V3_PAL,
            )
            # Recessed armored intake/cooling louver panels & layered structural armor plates between truss bays
            for lz_f in (-0.28, +0.02, +0.30):
                gdl.add_recessed_louver_bay(
                    b, width=min(5.6, pw_x * 0.42), height=3.2,
                    center=(0.0, -0.18, lz_f * ph_x), depth=0.82, slats=5,
                    glow_mat=("mk_emissive_amber" if (face_s == -sx and lz_f > 0.2) else None),
                    pal=gdl.MINE_V3_PAL,
                )
            # Vertical triple pressurized slurry & plasma-coolant pipe rack running up the pier flank!
            gdl.add_pipe_manifold_run(
                b, length=ph_x * 0.92, vertical=True,
                center=(pw_x * 0.34, -0.58, 0.0), n_pipes=3, pipe_r=0.34, spacing=0.92,
                add_valves=True, pal=gdl.MINE_V3_PAL,
            )
            # Vertical caged steel inspection ladder + dual cantilevered maintenance catwalk landings!
            gdl.add_caged_ladder_run(
                b, height=ph_x * 0.88, center=(-pw_x * 0.34, -0.58, 0.0),
                width=0.68, cage=True, pal=gdl.MINE_V3_PAL,
            )
            for cz_f in (-0.16, +0.24):
                gdl.add_wall_catwalk_balcony(
                    b, length=pw_x * 0.78, depth=1.75, center=(0.0, -0.35, cz_f * ph_x),
                    rail_h=1.18, pal=gdl.MINE_V3_PAL,
                )
            # Dual downward quarry floodlight pods mounted under upper collar
            for fx_f in (-0.26, +0.26):
                gdl.add_wall_floodlight_pod(
                    b, center=(fx_f * pw_x, -0.52, ph_x * 0.40), scale=1.25,
                    glow_key="emi_warm", pal=gdl.MINE_V3_PAL,
                )
            b.pop_xform()

        # 1b. Broad -Y & +Y Flanks of Both Giant Vertical Piers: Armored Ribbed Relief, Louvers, Twin Hydraulics & Pipes!
        for sy in (-1.0, 1.0):
            yf_bot = sy * 10.2
            yf_top = sy * 8.2
            M_pier_y, pw_y, ph_y = gdl.wall_frame_from_quad(
                (px - 5.0, yf_bot, -26.5), (px + 5.0, yf_bot, -26.5),
                (px + 3.8, yf_top,  +7.8), (px - 3.8, yf_top,  +7.8),
                outward_hint=(0.0, sy, 0.0),
            )
            b.push_xform(M_pier_y)
            gdl.add_x_brace_truss_bay(
                b, pw_y * 0.86, ph_y * 0.90, y_off=-0.46,
                chord_w=0.42, brace_w=0.26, bays_z=4, gussets=True, pal=gdl.MINE_V3_PAL,
            )
            gdl.add_armor_panel_relief_grid(
                b, pw_y * 0.72, ph_y * 0.84, center=(0.0, -0.10, 0.0),
                cols=2, rows=4, plate_depth=0.34, pilasters=False, pal=gdl.MINE_V3_PAL,
            )
            gdl.add_pipe_manifold_run(
                b, length=ph_y * 0.90, vertical=True,
                center=(-pw_y * 0.28, -0.54, 0.0), n_pipes=2, pipe_r=0.30, spacing=0.82,
                add_valves=True, pal=gdl.MINE_V3_PAL,
            )
            gdl.add_recessed_louver_bay(
                b, width=pw_y * 0.44, height=3.6, center=(pw_y * 0.14, -0.26, ph_y * 0.14),
                depth=0.82, slats=5, glow_mat="mk_emissive_cyan", pal=gdl.MINE_V3_PAL,
            )
            gdl.add_recessed_louver_bay(
                b, width=pw_y * 0.44, height=3.4, center=(pw_y * 0.14, -0.26, -ph_y * 0.18),
                depth=0.82, slats=5, glow_mat=None, pal=gdl.MINE_V3_PAL,
            )
            gdl.add_wall_catwalk_balcony(
                b, length=pw_y * 0.84, depth=1.65, center=(0.0, -0.35, 0.02 * ph_y),
                rail_h=1.15, pal=gdl.MINE_V3_PAL,
            )
            # Twin heavy hydraulic stabilizer pistons flanking the pier shoulders
            gdl.add_hydraulic_stabilizer(
                b, (-pw_y * 0.38, -0.72, -ph_y * 0.44), (-pw_y * 0.34, -0.72, -ph_y * 0.06),
                barrel_r=0.38, pal=gdl.MINE_V3_PAL,
            )
            gdl.add_hydraulic_stabilizer(
                b, (+pw_y * 0.38, -0.72, +ph_y * 0.04), (+pw_y * 0.34, -0.72, +ph_y * 0.42),
                barrel_r=0.38, pal=gdl.MINE_V3_PAL,
            )
            b.pop_xform()

        # Heavy forged gunmetal saddle cap & counterweight anchor house (Z = 8.5..21.5m)
        b.chamfer_box((px, 0.0, 10.2), (12.2, 17.6, 3.6), cut=1.2, mat="mn3_gunmetal_forged", bucket="mega")
        # Massive armored Counterweight & Plasma Capacitor Bastion on outer pier shoulders!
        cx_cw = px + sx * 0.4
        b.tapered_prism(_chamfer_rect(5.8, 7.6, 1.4), _chamfer_rect(4.6, 6.4, 1.1), 11.8, 21.8,
                        mat="mn3_mining_ochre", bucket="monolith", center=(cx_cw, 0.0, 0.0))
        # Track M1 Overhaul: Dress BOTH giant blank +/-X faces AND rooftop of each Counterweight Bastion!
        for face_s in (-1.0, 1.0):
            gdl.dress_blank_wall_quad(
                b,
                (cx_cw + face_s * 5.8, -6.2, 12.0), (cx_cw + face_s * 5.8, +6.2, 12.0),
                (cx_cw + face_s * 4.6, +5.3, 21.5), (cx_cw + face_s * 4.6, -5.3, 21.5),
                outward_hint=(face_s, 0.0, 0.0),
                pal=gdl.MINE_V3_PAL,
                add_buttresses=True, add_louvers=True, add_pipes=True,
                add_catwalk=(face_s == sx), add_ladder=(face_s == sx),
                add_hatch=(face_s == -sx), add_floods=True, glow_louvers=True,
                bay_width_target=5.8,
            )
        # Rooftop armored radiator fin bank & twin blast-shielded capacitor exhaust stacks atop Z = 21.8m!
        gdl.add_rooftop_mechanical_cluster(
            b, center=(cx_cw, 0.0, 21.8), width=7.4, depth=9.2, height=2.6,
            rot_z_deg=90.0, pal=gdl.MINE_V3_PAL,
        )
        # Recessed thermal louver bay & glowing cyan capacitor core on each counterweight housing!
        for sy in (-1.0, 1.0):
            b.chamfer_box((cx_cw, sy * 6.9, 16.8), (6.4, 0.85, 4.4), cut=0.28, mat="mk_steel_dark", bucket="struct")
            b.box((cx_cw, sy * 6.65, 16.8), (5.2, 0.25, 3.4), "mk_emissive_cyan", bucket="raw")
            for li in range(5):
                b.box((cx_cw, sy * 7.15, 15.2 + li * 0.78), (5.6, 0.65, 0.18), "mn3_gunmetal_forged", bucket="mech")
        # Hazard bumper collar at pier entry deck
        b.hazard_bumper((px - sx * 5.6, -7.8, 12.4), (px - sx * 5.6, +7.8, 12.4), radius=0.22, segments=13)

    # 2. SINGLE UNIFIED 84m-SPAN CANTILEVERED BRIDGE SUPERSTRUCTURE (X = -42..+42m, Width = 14.4m!)
    # Sweeping monolithic twin outer ochre-and-gunmetal box girders (Y = -6.2m and +6.2m, Z = 6.2..13.2m)!
    for sy in (-6.2, +6.2):
        # Continuous 84m beveled heavy armor girder hull (80% bold clean planes!)
        b.chamfer_box((0.0, sy, 9.6), (84.0, 2.4, 6.4), cut=0.45, mat="mn3_mining_ochre", bucket="monolith")
        b.chamfer_box((0.0, sy, 6.35), (84.4, 2.85, 0.85), cut=0.18, mat="mn3_gunmetal_forged", bucket="struct")
        b.chamfer_box((0.0, sy, 12.85), (84.4, 2.85, 0.85), cut=0.18, mat="mn3_gunmetal_forged", bucket="struct")
        # Crisp structural vertical stiffener ribs & recessed expansion seams every 6m across all 84m!
        for rx in range(-36, 37, 6):
            side_out = sy + (1.28 if sy > 0 else -1.28)
            b.chamfer_box((rx, side_out, 9.6), (0.68, 0.48, 6.1), cut=0.10, mat="mn3_gunmetal_forged", bucket="struct")
            if abs(rx) <= 30 and rx % 12 == 0:
                b.box((rx + 3.0, side_out + (0.08 if sy > 0 else -0.08), 8.2), (4.6, 0.14, 0.26), "mk_emissive_amber", bucket="raw")
        # Under-girder deep triangulated steel Warren stiffening truss spanning X = -32..+32m!
        b.truss_span((-32.0, sy, 4.8), (+32.0, sy, 4.8), 1.8, 2.6, bays=16, chord_r=0.18, brace_r=0.11, mat="mn3_steel_weathered")

    # Unified armored deck floor spanning between girders (with central 11.6m octagonal bore bay cutout!)
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 24.5, 0.0, 7.4), (34.0, 10.6, 1.6), cut=0.30, mat="mn3_gunmetal_forged", bucket="monolith")
        b.box((sx * 24.5, 0.0, 8.26), (32.8, 9.4, 0.14), "mn3_asphalt_apron", bucket="struct")
        # Overhead portal cross-bracing trusses tying the twin 84m girders cleanly together!
        for tx in (14.0, 22.0, 30.0):
            b.truss_span((sx * tx, -5.8, 12.6), (sx * tx, +5.8, 12.6), 1.4, 1.6, bays=4, chord_r=0.14, brace_r=0.09, mat="mn3_gunmetal_forged")
            # Heavy pressurized plasma-coolant feed pipelines running along bridge spine into center turret!
        for py, pr, pm in ((-2.6, 0.56, "mn3_corrugated_rust"), (+2.6, 0.56, "mn3_steel_weathered")):
            b.tube((sx * 36.0, py, 10.6), (sx * 8.5, py, 10.6), pr, pm, segs=18, bucket="smooth")
            for fx in (12.0, 18.0, 24.0, 30.0):
                b.flange_joint((sx * fx, py, 10.6), (0.0, math.pi * 0.5, 0.0), pr, mat="mn3_gunmetal_forged", bolt_count=8)

    # Twin Continuous Exterior Cantilevered Service Catwalks along -Y and +Y flanks (Y = +-8.4m)!
    for sy in (-1.0, 1.0):
        cy = sy * 8.4
        b.box((0.0, cy, 8.0), (74.0, 1.85, 0.14), "mk_grate", bucket="fine")
        b.box((0.0, cy + sy * 0.92, 8.08), (74.0, 0.18, 0.34), "mn3_hazard_yellow", bucket="mech")
        b.tube((-37.0, cy + sy * 0.92, 9.25), (+37.0, cy + sy * 0.92, 9.25), 0.055, "mn3_hazard_yellow", segs=8, bucket="smooth")
        b.tube((-37.0, cy + sy * 0.92, 8.68), (+37.0, cy + sy * 0.92, 8.68), 0.042, "mn3_steel_weathered", segs=8, bucket="smooth")
        for sx_p in range(-34, 35, 6):
            b.tube((sx_p, cy + sy * 0.92, 8.0), (sx_p, cy + sy * 0.92, 9.28), 0.05, "mn3_gunmetal_forged", segs=8, bucket="smooth")
            b.beam((sx_p, sy * 6.8, 6.4), (sx_p, cy + sy * 0.85, 7.95), 0.24, 0.28, "mn3_gunmetal_forged", bucket="struct")

    # Large industrial signage plates on both sides of the central 84m bridge fascia!
    b.atlas_quad((0.0, -7.52, 9.8), 11.5, 3.2, atlas="signage", region="deep_core_bore", facing="-Y")
    b.atlas_quad((0.0, +7.52, 9.8), 11.5, 3.2, atlas="signage", region="deep_core_bore", facing="+Y")

    # 3. CENTRAL COLOSSAL PLASMA-BORE DERRICK TURRET & EMITTER SUPERSTRUCTURE (Z = 12..36m)!
    # Heavy octagonal armored turret collar straddling the twin bridge girders (X, Y = +-9.5m)
    b.tapered_prism(_chamfer_rect(10.2, 9.2, 2.8), _chamfer_rect(8.4, 7.8, 2.3), 12.2, 20.5,
                    mat="mn3_gunmetal_forged", bucket="mega")
    b.tapered_prism(_oct_pts(7.2), _oct_pts(4.6), 20.5, 31.8, mat="mn3_steel_weathered", bucket="monolith")
    b.tapered_prism(_oct_pts(4.8), _oct_pts(3.0), 31.8, 36.2, mat="mn3_mining_ochre", bucket="monolith")
    # 4 heavy sweeping A-frame turret buttress legs locking the derrick onto the 84m girders!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            p_a0 = (sx * 14.2, sy * 6.2, 12.6)
            p_a1 = (sx * 5.2, sy * 4.4, 30.8)
            b.beam(p_a0, p_a1, 1.35, 1.55, "mn3_gunmetal_forged", bucket="monolith")
            b.beam((sx * 14.8, sy * 6.2, 13.0), (sx * 6.0, sy * 4.4, 30.2), 0.55, 0.70, "mn3_mining_ochre", bucket="struct")
            gdl.dress_structural_beam_leg(
                b, p_a0, p_a1, 1.35, 1.55, n_collars=4, add_pipe=True, add_flange_ribs=True, pal=gdl.MINE_V3_PAL,
            )
            # Hydraulic recoil cylinder bracing turret shoulder onto bridge girder
            gdl.add_hydraulic_stabilizer(
                b, (sx * 12.2, sy * 6.2, 13.2), (sx * 8.4, sy * 6.2, 19.6),
                barrel_r=0.38, pal=gdl.MINE_V3_PAL,
            )
    # Track M1 Overhaul: Dress lower octagonal turret housing (Z=12.2..20.5m) w/ recessed louvers, vertical ribs,
    # wrap-around maintenance catwalk ring at Z=20.6m & vertical plasma-coolant feed risers!
    for sy in (-1.0, 1.0):
        M_ty, _, _ = gdl.wall_frame_from_quad(
            (-6.2, sy * 9.2, 12.6), (+6.2, sy * 9.2, 12.6),
            (+5.4, sy * 7.8, 20.2), (-5.4, sy * 7.8, 20.2),
            outward_hint=(0.0, sy, 0.0),
        )
        b.push_xform(M_ty)
        gdl.add_recessed_louver_bay(b, 6.2, 3.4, center=(0.0, -0.25, 0.4), depth=0.75, slats=5,
                                    glow_mat="mk_emissive_cyan", pal=gdl.MINE_V3_PAL)
        gdl.add_pipe_manifold_run(b, 6.6, vertical=True, center=(4.1, -0.45, 0.0), n_pipes=2, pipe_r=0.22,
                                  spacing=0.62, add_valves=False, pal=gdl.MINE_V3_PAL)
        gdl.add_pipe_manifold_run(b, 6.6, vertical=True, center=(-4.1, -0.45, 0.0), n_pipes=2, pipe_r=0.22,
                                  spacing=0.62, add_valves=False, pal=gdl.MINE_V3_PAL)
        b.pop_xform()
    # Wrap-around grated maintenance catwalk collar & safety rails around turret waist (Z = 20.6m)!
    b.ring((0.0, 0.0, 20.55), 10.6, 8.2, 0.28, "mn3_gunmetal_forged", segs=8, bucket="struct", rot=(0.0, 0.0, math.pi / 8.0))
    b.ring((0.0, 0.0, 20.72), 10.4, 8.4, 0.08, "mk_grate", segs=8, bucket="fine", rot=(0.0, 0.0, math.pi / 8.0))
    for i in range(8):
        a0 = i * math.pi / 4.0 + math.pi / 8.0
        a1 = (i + 1) * math.pi / 4.0 + math.pi / 8.0
        p0 = (math.cos(a0) * 10.35, math.sin(a0) * 10.35)
        p1 = (math.cos(a1) * 10.35, math.sin(a1) * 10.35)
        b.tube((p0[0], p0[1], 20.7), (p0[0], p0[1], 21.85), 0.055, "mn3_gunmetal_forged", segs=8, bucket="smooth")
        b.tube((p0[0], p0[1], 21.85), (p1[0], p1[1], 21.85), 0.052, "mn3_hazard_yellow", segs=8, bucket="smooth")
    # 8 sweeping radial thermal heat-rejection fins glowing electric cyan around upper bore turret!
    for i in range(8):
        ang = i * math.pi / 4.0
        b.push_xform(Matrix.Rotation(ang, 4, "Z"))
        b.chamfer_box((0.0, -6.4, 26.0), (0.68, 3.8, 10.2), cut=0.16, mat="mn3_gunmetal_forged", bucket="struct")
        b.box((0.0, -7.2, 26.0), (0.28, 1.9, 8.4), "mk_emissive_cyan", bucket="raw")
        b.pop_xform()
    # Twin crown telemetry spires + red aviation strobes at Z = 36..41m
    for sx in (-1.8, +1.8):
        b.cylinder((sx, 0.0, 38.4), 0.16, 4.8, "mn3_steel_weathered", segs=10, bucket="smooth", r_top=0.06)
        b.sphere((sx, 0.0, 40.9), 0.26, "mk_emissive_red", u_segs=12, v_segs=8, bucket="raw")

    # 4. SUSPENDED VERTICAL PLASMA-CUTTER EMITTER COLUMN & LUMINOUS BORE BEAM (Z = +12..-54m)!
    # Armored octagonal shaft collar beneath bridge + descending stepped plasma emitter bell (Z = +10..-16m)
    b.ring((0.0, 0.0, 6.2), 7.6, 5.0, 3.2, "mn3_gunmetal_forged", segs=8, bucket="monolith", rot=(0.0, 0.0, math.pi / 8.0))
    b.cylinder((0.0, 0.0, -2.5), 3.2, 22.0, "mn3_gunmetal_forged", segs=24, bucket="smooth", r_top=4.2)
    # 6 heavy magnetic plasma-focusing rings glowing electric-cyan & amber descending to Z = -15.5m!
    for rz, rr, emat in (
        ( 4.0, 5.2, "mk_emissive_cyan"),
        ( 0.0, 4.8, "mk_emissive_amber"),
        (-4.0, 4.4, "mk_emissive_cyan"),
        (-8.0, 4.0, "mk_emissive_amber"),
        (-12.0, 3.6, "mk_emissive_cyan"),
        (-15.5, 3.2, "mk_emissive_cyan"),
    ):
        b.ring((0.0, 0.0, rz), rr, rr - 0.78, 1.15, "mn3_steel_weathered", segs=24, bucket="struct")
        b.ring((0.0, 0.0, rz), rr - 0.74, rr - 1.12, 0.56, emat, segs=24, bucket="raw")
    # 4 articulated emitter claw-guide fins at nozzle tip (Z = -12..-18.5m)
    for i in range(4):
        ang = math.radians(45.0 + i * 90.0)
        b.push_xform(Matrix.Rotation(ang, 4, "Z"))
        b.beam((0.0, -4.6, 5.5), (0.0, -2.8, -17.5), 0.72, 0.85, "mn3_mining_ochre", bucket="struct")
        b.pop_xform()
    # Atmospheric translucent electric-cyan plasma-bore beam + incandescent inner core plunging into chasm!
    b.cylinder((0.0, 0.0, -35.0), 1.95, 42.0, "mn3_plasma_cyan", segs=24, bucket="raw", r_top=2.35, cap_ends=True)
    b.cylinder((0.0, 0.0, -35.0), 0.78, 42.0, "mn3_plasma_core", segs=18, bucket="raw", r_top=0.95, cap_ends=True)

    # 5. Concentrated `industrial_heavy` Micro-Detail at Pier Entries, Crown & Underside!
    b.include_part(mkv.build_bulkhead_industrial_heavy, loc=(-31.2, -5.6, 8.2), rot_deg=(0.0, 0.0, 90.0), scale=1.35)
    b.include_part(mkv.build_bulkhead_industrial_heavy, loc=(+31.2, -5.6, 8.2), rot_deg=(0.0, 0.0, -90.0), scale=1.35)
    b.include_part(mkv.build_comms_industrial_heavy, loc=(0.0, 5.8, 20.6), rot_deg=(0.0, 0.0, 180.0), scale=1.55)
    b.include_part(mkv.build_floodlight_industrial_heavy, loc=(-16.0, -7.8, 6.2), rot_deg=(0.0, 180.0, 0.0), scale=1.35)
    b.include_part(mkv.build_floodlight_industrial_heavy, loc=(+16.0, -7.8, 6.2), rot_deg=(0.0, 180.0, 0.0), scale=1.35)
    b.include_part(mk.build_mk_radiator_fin_bank, loc=(-24.0, -7.5, 9.6), scale=1.45)
    b.include_part(mk.build_mk_radiator_fin_bank, loc=(+24.0, -7.5, 9.6), scale=1.45)
    b.include_part(mk.build_mk_switchgear_box, loc=(-34.0, -8.8, 12.0), scale=1.25)

    # Wave 6F Tier-3 Deep-Pit Excavator Bridge Heavy Slurry Pipes, Rock-Anchor Plates, Pistons & Amber Beacons
    a = t3.Tier3Adapter(b, palette=_MN3_T3_PALETTE)
    for sx in (-1.0, 1.0):
        # 1. Heavy abutment rock-anchor splice plates, gusset ribs & flanged hydraulic slurry manifolds
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx * 34.0, -8.5, 4.5), width=2.2, height=1.6, thick=0.10,
            cols=3, rows=2, bolt_r=0.05, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sx * 20.0, -7.2, 12.0), pipe_r=0.38, bend_r=0.82, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, -math.pi * 0.5), pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(sx * 18.2, -7.4, 12.2), radius=0.42, spokes=5, stem_h=0.36,
            rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_telescoping_hydraulic_piston(
            a, p0=(sx * 7.8, -5.2, 8.2), p1=(sx * 4.8, -4.4, -2.5),
            barrel_r=0.28, extend_frac=0.45, stages=2, barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome",
        )
        t3.add_corrugated_ribbed_sheet_panel(
            a, center=(sx * 28.0, -7.8, 14.5), width=6.4, height=3.2, depth=0.16, ribs=12,
            rot=(0.0, 0.0, 0.0), sheet_mat="copper", frame_mat="gunmetal", rivet_mat="chrome",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(sx * 36.0, -7.6, 20.4), radius=0.28, height=0.52,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    # 2. Full-span braided hydraulic power & coolant loom slung along bridge girder
    t3.add_braided_hose_loom(
        a, p0=(-28.0, -6.8, 7.6), p1=(-10.0, -7.2, 6.8),
        p2=(+10.0, -7.2, 6.8), p3=(+28.0, -6.8, 7.6),
        radius=0.18, strands=3, n_clamps=7, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
    )


# ===========================================================================
# MODULE 2: `mn3_ore_crusher_monolith_52m`
# Brutalist 52m-tall stepped primary ore-crusher & magnetic separator bastion!
# ===========================================================================
def _carve_boxes_from_bmesh(
    bm: bmesh.types.BMesh,
    boxes: list[tuple[tuple[float, float, float], tuple[float, float, float]]],
    cut_mat_idx: int,
) -> None:
    """Track M3: Exact-Boolean hollows interior cavities & doorway portals out of a structural BMesh
    while preserving 100% of exterior faces, slopes, and Track M1 greeble detail."""
    if not boxes or len(bm.verts) == 0:
        return
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    m_tgt = bpy.data.meshes.new("_tmp_mn3_carve_tgt")
    bm.to_mesh(m_tgt)
    o_tgt = bpy.data.objects.new("_tmp_mn3_carve_tgt", m_tgt)
    bpy.context.scene.collection.objects.link(o_tgt)

    max_mi = max([int(cut_mat_idx)] + [int(p.material_index) for p in m_tgt.polygons] + [0])
    dummy_mats = [bpy.data.materials.new(f"_tmp_mn3_cmat_{i}") for i in range(max_mi + 1)]
    for dm in dummy_mats:
        m_tgt.materials.append(dm)

    bm_cut = bmesh.new()
    for (x0, y0, z0), (x1, y1, z1) in boxes:
        cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
        sx, sy, sz = max(0.05, abs(x1 - x0)), max(0.05, abs(y1 - y0)), max(0.05, abs(z1 - z0))
        mat_m = Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        bmesh.ops.create_cube(bm_cut, size=1.0, matrix=mat_m)
    bmesh.ops.recalc_face_normals(bm_cut, faces=list(bm_cut.faces))
    for f in bm_cut.faces:
        f.material_index = int(cut_mat_idx)

    m_cut = bpy.data.meshes.new("_tmp_mn3_carve_cut")
    bm_cut.to_mesh(m_cut)
    bm_cut.free()
    for dm in dummy_mats:
        m_cut.materials.append(dm)
    o_cut = bpy.data.objects.new("_tmp_mn3_carve_cut", m_cut)
    bpy.context.scene.collection.objects.link(o_cut)

    mod = o_tgt.modifiers.new("M3CarveHollow", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.use_self = True
    mod.use_hole_tolerant = True
    mod.object = o_cut

    dg = bpy.context.evaluated_depsgraph_get()
    eval_obj = o_tgt.evaluated_get(dg)
    eval_mesh = bpy.data.meshes.new_from_object(eval_obj)

    bm.clear()
    bm.from_mesh(eval_mesh)

    bpy.data.objects.remove(o_tgt, do_unlink=True)
    bpy.data.objects.remove(o_cut, do_unlink=True)
    bpy.data.meshes.remove(m_tgt)
    bpy.data.meshes.remove(m_cut)
    bpy.data.meshes.remove(eval_mesh)
    for dm in dummy_mats:
        bpy.data.materials.remove(dm)


def build_mn3_ore_crusher_monolith_52m(b: MineBuilder) -> None:
    # Base plaza Z = 0, deep cliff-embedding concrete plinth skirt Z = -14..0m, peak Z = +52m!
    # 1. Stepped Monumental Battered Concrete Bastion Base (Z = -14..+26m) w/ Expansion Seams!
    p0 = _chamfer_rect(20.5, 17.0, 5.2)
    p1 = _chamfer_rect(17.5, 14.5, 4.4)
    p2 = _chamfer_rect(14.6, 12.2, 3.6)
    p3 = _chamfer_rect(11.8, 10.2, 3.0)
    b.tapered_prism(p0, p1, -14.0, 10.0, mat="mn3_concrete_bastion", bucket="mega")
    b.tapered_prism(p1, p2, 10.0, 26.0, mat="mn3_concrete_bastion", bucket="mega")
    b.tapered_prism(p2, p3, 26.0, 44.0, mat="mn3_gunmetal_forged", bucket="mega")
    # Monumental beveled crown cap & magnetic separator penthouse (Z = 44..52m)
    b.tapered_prism(p3, _chamfer_rect(12.6, 11.0, 3.2), 43.2, 46.8, mat="mn3_mining_ochre", bucket="monolith")
    b.tapered_prism(_chamfer_rect(9.6, 8.6, 2.4), _chamfer_rect(7.6, 6.8, 1.8), 46.8, 52.4,
                    mat="mn3_gunmetal_forged", bucket="monolith")

    # Crisp 3D horizontal expansion-joint concrete bands breaking up the 52m cliff monolith!
    for bz, hw, hd in ((-4.0, 19.6, 16.2), (6.0, 18.2, 15.1), (18.0, 16.3, 13.5), (26.0, 15.0, 12.6), (36.0, 13.2, 11.2)):
        b.tapered_prism(_chamfer_rect(hw, hd, hw * 0.25), _chamfer_rect(hw, hd, hw * 0.25),
                        bz - 0.55, bz + 0.55, mat="mn3_steel_weathered", bucket="monolith")
    # Track M3: Hollow the 2-floor Crusher Headhouse interior (`Z = 0..8.6m`) + open front haulage
    # portal throat BEFORE Track M1's jaw-crusher hood, hydraulic rams, side cyclones & rear wall greebles!
    _crusher_carves = [
        # 1F & 2F Headhouse interior vault (`X:-13.0..+13.0, Y:-17.5..+11.2, Z:0..8.6`)
        ((-13.0, -17.5, -0.05), (+13.0, +11.2, 8.60)),
        # Open Front Haulage Bay Portal Throat (`X:-3.4..+3.4, Y:-22.0..-15.0, Z:0..3.95`)
        ((-3.40, -22.0, -0.05), (+3.40, -15.0, 3.95)),
    ]
    _carve_boxes_from_bmesh(b.buckets["mega"], _crusher_carves, MN3_SLOT_IDX["mn3_gunmetal_forged"])
    _carve_boxes_from_bmesh(b.buckets["monolith"], _crusher_carves, MN3_SLOT_IDX["mn3_gunmetal_forged"])

    # 4 Colossal Sloped Concrete & Steel Corner Buttress Fins sweeping -14..+44m!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.beam((sx * 19.5, sy * 15.8, -14.0), (sx * 12.2, sy * 10.4, 44.5), 3.0, 3.4, "mn3_concrete_bastion", bucket="mega")
            b.beam((sx * 20.6, sy * 16.6, -10.0), (sx * 13.0, sy * 11.0, 44.0), 0.95, 1.15, "mn3_steel_weathered", bucket="monolith")

    # 2. Colossal Recessed Primary Jaw-Crusher Intake Hopper & Chute Hood on Front Face (-Y, Z = 10..28m)!
    # Giant overhanging armored intake hood projecting from front face
    hood_prof = [(-11.5, 22.0), (11.5, 22.0), (13.0, 29.5), (8.2, 34.0), (-8.2, 34.0), (-13.0, 29.5)]
    b.extrude_poly(hood_prof, 8.6, axis="Y", center=(0.0, -16.8, 0.0), mat="mn3_mining_ochre", bucket="monolith")
    # Track M1 Overhaul: External exoskeleton arch ribs wrapping the polygonal intake hood + wear-plate relief
    # + twin heavy hydraulic jaw-actuator cylinders + brow inspection catwalk (eliminates blank faceted hood!)
    hood_rib = [(x * 1.045, z + (0.35 if z > 28.0 else -0.15)) for x, z in hood_prof]
    for ry_h in (-20.4, -17.6, -14.8):
        b.extrude_poly(hood_rib, 0.78, axis="Y", center=(0.0, ry_h, 0.0), mat="mn3_gunmetal_forged", bucket="struct")
    # Recessed armored front intake fascia vent & maintenance brow catwalk on hood front (-Y = -21.1m)
    b.push_xform(gdl.wall_frame_from_axis((0.0, -21.1, 27.6), facing="-Y", slope_deg=0.0))
    gdl.add_armor_panel_relief_grid(b, 18.0, 5.4, center=(0.0, -0.08, 0.0), cols=4, rows=2, plate_depth=0.30, pilasters=True, pal=gdl.MINE_V3_PAL)
    gdl.add_recessed_louver_bay(b, 8.6, 2.8, center=(0.0, -0.28, 0.4), depth=0.72, slats=4, glow_mat="mn3_furnace_amber", pal=gdl.MINE_V3_PAL)
    gdl.add_wall_catwalk_balcony(b, 15.0, depth=1.55, center=(0.0, -0.28, -4.4), rail_h=1.15, pal=gdl.MINE_V3_PAL)
    b.pop_xform()
    # Twin massive hydraulic jaw-crusher actuator rams bracing hopper cheeks against monolith flanks!
    for sx in (-1.0, 1.0):
        gdl.add_hydraulic_stabilizer(
            b, (sx * 14.8, -12.6, 12.2), (sx * 12.2, -19.8, 22.8),
            barrel_r=0.52, pal=gdl.MINE_V3_PAL,
        )
        # Side exoskeleton stiffener ribs & pipe run along sloped hopper apron cheeks
        for ry_c in (-19.2, -16.4, -13.6):
            b.beam((sx * 9.5, ry_c, 11.2), (sx * 12.4, ry_c, 22.4), 0.58, 0.72, "mn3_gunmetal_forged", bucket="struct")
    # Sloped hopper apron cheek walls & glowing crushed-ore throat mouth!
    b.tapered_prism(_chamfer_rect(9.2, 4.2, 1.4), _chamfer_rect(12.2, 6.4, 1.8), 11.0, 22.5,
                    mat="mn3_corrugated_rust", bucket="monolith", center=(0.0, -16.2, 0.0))
    b.chamfer_box((0.0, -17.8, 17.2), (14.4, 2.4, 7.2), cut=0.45, mat="mk_steel_dark", bucket="struct")
    b.box((0.0, -17.2, 17.2), (12.8, 0.45, 5.4), "mn3_furnace_amber", bucket="raw")
    # Heavy ribbed crusher anvil teeth bars visible across the glowing jaw throat!
    for tx in range(-5, 6, 2):
        b.chamfer_box((tx * 1.15, -18.2, 17.2), (0.58, 1.4, 6.0), cut=0.10, mat="mn3_gunmetal_forged", bucket="struct")
    # Massive boulder pile resting in the hopper mouth!
    for ox, oy, oz, rr, sd in (
        (-3.6, -18.8, 22.8, (1.8, 1.5, 1.3), 11),
        ( 0.4, -19.2, 23.2, (2.2, 1.7, 1.5), 23),
        (+4.2, -18.6, 22.6, (1.6, 1.4, 1.2), 37),
    ):
        b.ore_rock_chunk((ox, oy, oz), rr, seed=sd)

    # 3. Upper Magnetic-Induction Separator Louver Canyons (Z = 29..42m, Glowing Cyan & Amber Coils!)
    for sy in (-1.0, 1.0):
        fy = sy * 11.4
        b.chamfer_box((0.0, fy, 36.2), (17.5, 1.6, 9.6), cut=0.35, mat="mk_steel_dark", bucket="struct")
        b.box((0.0, fy - sy * 0.25, 36.2), (15.6, 0.35, 8.2), "mk_emissive_cyan" if sy < 0 else "mn3_furnace_amber", bucket="raw")
        for li in range(7):
            b.box((0.0, fy + sy * 0.48, 32.2 + li * 1.32), (16.4, 1.25, 0.26), "mn3_gunmetal_forged", bucket="struct",
                  rot=(math.radians(22.0 * (-sy)), 0.0, 0.0))

    # 4. Ground-Level Armored Ore-Discharge Haulage Bay & OPEN Walk-In Portal (Z = 0..9.6m)!
    # Track M3: Built with clean left/right armored cheeks & upper lintel leaving a 6.8m x 4.0m
    # OPEN walk-in portal (`X:-3.4..+3.4, Z:0..4.0`) straight into the Crusher Headhouse interior!
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 5.8, -18.2, 4.8), (4.8, 5.4, 9.6), cut=0.75, mat="mn3_gunmetal_forged", bucket="monolith")
        b.hazard_bumper((sx * 3.55, -21.0, 0.35), (sx * 3.55, -21.0, 3.85), radius=0.22, segments=9)
    b.chamfer_box((0.0, -18.2, 6.8), (16.4, 5.8, 5.6), cut=0.85, mat="mn3_gunmetal_forged", bucket="monolith")
    b.box((0.0, -21.05, 4.18), (7.6, 0.24, 0.26), "mk_emissive_amber", bucket="raw")
    b.box((0.0, -21.05, 8.3), (12.2, 0.25, 0.36), "mk_emissive_amber", bucket="raw")
    b.atlas_quad((0.0, -21.14, 10.6), 9.6, 2.8, atlas="signage", region="danger_high_voltage", facing="-Y")
    # Heavy vertical dust-cyclone separator drums on +/-X flanks (Z = 4..40m)
    for sx in (-1.0, 1.0):
        px = sx * 17.8
        b.cylinder((px, 0.0, 24.0), 3.1, 34.0, "mn3_corrugated_rust", segs=22, bucket="smooth", r_top=2.4)
        b.cylinder((px, 0.0, 3.8), 1.4, 8.0, "mn3_gunmetal_forged", segs=18, bucket="smooth", r_top=3.1)
        for rz in (12.0, 22.0, 32.0, 40.0):
            b.ring((px, 0.0, rz), 3.5, 2.5, 0.72, "mn3_gunmetal_forged", segs=20, bucket="struct")
            b.beam((sx * 12.5, 0.0, rz), (px, 0.0, rz), 1.3, 1.2, "mn3_steel_weathered", bucket="struct")
        # Sweeping gooseneck exhaust duct tying cyclones back into penthouse roof!
        pts_d = [Vector((px, 0.0, 41.2)), Vector((px, 0.0, 47.5)), Vector((sx * 11.5, 0.0, 49.0)), Vector((sx * 7.8, 0.0, 48.0))]
        b.sweep_polyline(pts_d, radius=1.25, ring_segs=16, mat="mn3_steel_weathered", bucket="smooth")

    # 5. Concentrated `industrial_heavy` Micro-Detail + Track M1 Overhaul of Blank Rear (+Y) & Flank (+/-X) Walls!
    # Rear (+Y) massive battered wall (Z=0..26m concrete + Z=26..44m gunmetal)
    gdl.dress_blank_wall_quad(
        b,
        (-13.8, +16.4, 0.5), (+13.8, +16.4, 0.5),
        (+11.2, +12.2, 25.5), (-11.2, +12.2, 25.5),
        outward_hint=(0.0, 1.0, 0.0), pal=gdl.MINE_V3_PAL,
        add_buttresses=True, add_louvers=True, add_pipes=True,
        add_catwalk=True, add_ladder=True, add_hatch=True, add_floods=True,
        glow_louvers=True, bay_width_target=8.5,
    )
    # Flank (+/-X) battered lower/upper wall faces flanking the dust-cyclone drums
    for sx in (-1.0, 1.0):
        for sy_off in (-1.0, 1.0):
            gdl.dress_blank_wall_quad(
                b,
                (sx * 19.2, sy_off * 4.0, 0.5), (sx * 19.2, sy_off * 11.4, 0.5),
                (sx * 14.6, sy_off * 8.8, 25.5), (sx * 14.6, sy_off * 3.8, 25.5),
                outward_hint=(sx, 0.0, 0.0), pal=gdl.MINE_V3_PAL,
                add_buttresses=True, add_louvers=True, add_pipes=(sy_off < 0),
                add_catwalk=False, add_ladder=(sy_off > 0 and sx > 0),
                add_hatch=False, add_floods=True, bay_width_target=6.5,
            )
    # Rooftop mechanical radiator & exhaust array atop Z=52.4m crown!
    gdl.add_rooftop_mechanical_cluster(
        b, center=(0.0, 1.2, 52.4), width=11.0, depth=8.0, height=2.8, pal=gdl.MINE_V3_PAL,
    )
    b.include_part(mkv.build_balcony_industrial_heavy, loc=(0.0, -14.8, 26.6), scale=1.55)
    b.include_part(mkv.build_floodlight_industrial_heavy, loc=(-11.5, -18.5, 10.2), rot_deg=(0.0, 0.0, 22.0), scale=1.35)
    b.include_part(mkv.build_floodlight_industrial_heavy, loc=(+11.5, -18.5, 10.2), rot_deg=(0.0, 0.0, -22.0), scale=1.35)
    b.include_part(mkv.build_comms_industrial_heavy, loc=(0.0, -4.2, 52.4), scale=1.55)
    b.include_part(mk.build_mk_radiator_fin_bank, loc=(-15.0, -14.0, 12.0), rot_deg=(0.0, 0.0, 28.0), scale=1.45)
    b.include_part(mk.build_mk_radiator_fin_bank, loc=(+15.0, -14.0, 12.0), rot_deg=(0.0, 0.0, -28.0), scale=1.45)
    b.include_part(mk.build_mk_switchgear_box, loc=(11.2, -20.2, 0.0), scale=1.30)

    # Wave 6F Tier-3 Ore-Crusher Monolith Bolted Chutes, Slurry Pipe Manifolds, Valves & Corrugated Shields
    a = t3.Tier3Adapter(b, palette=_MN3_T3_PALETTE)
    for sx in (-1.0, 1.0):
        t3.add_corrugated_ribbed_sheet_panel(
            a, center=(sx * 12.2, -14.2, 18.0), width=5.6, height=3.8, depth=0.16, ribs=12,
            rot=(0.0, 0.0, 0.0), sheet_mat="copper", frame_mat="gunmetal", rivet_mat="chrome",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sx * 14.2, -10.0, 8.0), pipe_r=0.38, bend_r=0.82, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
            pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(sx * 14.6, -8.2, 8.2), radius=0.42, spokes=5, stem_h=0.36,
            rot=(0.0, sx * math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx * 16.5, -13.5, 4.2), width=2.2, height=1.6, thick=0.10,
            cols=3, rows=2, bolt_r=0.05, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_gusset_bracket_rib(
            a, center=(sx * 10.5, -12.8, 25.4), length=1.80, height=1.60, thick=0.14, flange_w=0.36,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(sx * 8.5, -9.5, 51.8), radius=0.28, height=0.52,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-11.2, -16.8, 2.2), width=0.95, height=0.72, depth=0.14, cols=4, rows=2,
        rot=(0.0, 0.0, 0.0), panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome",
        guard_mat="accent_red", led_mat="emi_amber",
    )


# ===========================================================================
# MODULE 3: `mn3_inclined_skip_hoist_64m`
# Dramatic 64m-long 38-deg inclined ore-skip rail viaduct + armored skip car!
# ===========================================================================
def build_mn3_inclined_skip_hoist_64m(b: MineBuilder) -> None:
    # Origin (0,0,0) at cliffside head-house base; plunges 64m along -Y at 38 deg down into pit!
    ang = math.radians(38.0)
    ca, sa = math.cos(ang), math.sin(ang)
    L = 64.0

    # 1. Armored Upper Cliffside Winch Head-House & Twin Giant 4.8m Cable Sheave Wheels!
    b.tapered_prism(_chamfer_rect(8.6, 7.6, 1.8), _chamfer_rect(7.2, 6.4, 1.5), -14.0, 5.2,
                    mat="mn3_concrete_bastion", bucket="mega", center=(0.0, 5.5, 0.0))
    b.chamfer_box((0.0, 5.5, 8.6), (12.8, 10.8, 6.8), cut=1.1, mat="mn3_gunmetal_forged", bucket="monolith")
    b.chamfer_box((0.0, 6.5, 12.4), (10.6, 8.2, 1.8), cut=0.45, mat="mn3_mining_ochre", bucket="struct")
    # Twin colossal spoked forged steel cable hoist sheaves perched at brow (Y = +1.4, Z = 10.6m)!
    for sx in (-2.4, +2.4):
        b.ring((sx, 1.2, 10.6), 2.55, 1.95, 0.65, "mn3_mining_ochre", segs=24, bucket="struct", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((sx, 1.2, 10.6), 2.10, 1.75, 0.95, "mn3_gunmetal_forged", segs=24, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((sx, 1.2, 10.6), 0.68, 1.45, "mk_chrome", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        for si in range(8):
            sa_i = si * math.pi / 4.0
            b.beam((sx, 1.2, 10.6), (sx, 1.2 + math.cos(sa_i) * 2.0, 10.6 + math.sin(sa_i) * 2.0),
                   0.18, 0.24, "mn3_steel_weathered", bucket="mech")
        # A-frame sheave support cheeks anchored to head-house
        b.beam((sx, 5.8, 5.5), (sx, 1.2, 10.6), 0.72, 0.95, "mn3_gunmetal_forged", bucket="monolith")
        b.beam((sx, -1.6, 2.2), (sx, 1.2, 10.6), 0.72, 0.95, "mn3_gunmetal_forged", bucket="monolith")
    b.atlas_quad((0.0, 0.05, 8.2), 7.6, 2.2, atlas="signage", region="mag_lock_deck", facing="-Y")

    # 2. 4 Deep Telescoping Battered Concrete Cliff-Anchor Piers supporting the 64m 38-deg Viaduct!
    for s_dist in (10.0, 26.0, 42.0, 58.0):
        py = -s_dist * ca
        pz = -s_dist * sa
        # Deep concrete pier plunging 18m straight into quarry bench rock below the inclined girder!
        b.tapered_prism(_chamfer_rect(4.8, 3.0, 0.9), _chamfer_rect(3.8, 2.2, 0.65), pz - 18.0, pz - 1.4,
                        mat="mn3_concrete_bastion", bucket="mega", center=(0.0, py, 0.0))
        b.chamfer_box((0.0, py, pz - 1.2), (8.8, 3.8, 1.4), cut=0.28, mat="mn3_gunmetal_forged", bucket="monolith")
        for bz in (pz - 12.0, pz - 6.0):
            b.tapered_prism(_chamfer_rect(4.5, 2.8, 0.8), _chamfer_rect(4.5, 2.8, 0.8),
                            bz - 0.35, bz + 0.35, mat="mn3_steel_weathered", bucket="struct", center=(0.0, py, 0.0))

    # 3. Inclined 64m Heavy Rail Viaduct & Armored Trusses plunging 38 deg into the Pit!
    b.push_xform(Matrix.Rotation(ang, 4, "X"))  # Local -Y plunges down at 38 deg!
    # Twin main longitudinal heavy box-girder rails + under-slung triangulated Warren box trusses!
    for sx in (-3.2, +3.2):
        b.truss_span((sx, 0.0, -1.2), (sx, -L, -1.2), 1.4, 2.2, bays=16, chord_r=0.16, brace_r=0.09, mat="mn3_steel_weathered")
        # Heavy hardened rail girder + bright steel running rail head
        b.chamfer_box((sx, -L * 0.5, 0.15), (0.95, L, 0.62), cut=0.10, mat="mn3_gunmetal_forged", bucket="struct")
        b.box((sx, -L * 0.5, 0.58), (0.28, L, 0.24), "mk_chrome", bucket="mech")
    # Transverse heavy sleeper tie-beams & central rack-and-pinion emergency brake spine every 2.0m!
    b.box((0.0, -L * 0.5, 0.18), (0.85, L, 0.35), "mn3_mining_ochre", bucket="struct")
    for iy in range(0, int(L) + 1, 2):
        b.box((0.0, -float(iy), -0.05), (7.6, 0.42, 0.32), "mn3_gunmetal_forged", bucket="mech")
        if iy % 1 == 0:
            b.box((0.0, -float(iy), 0.42), (0.62, 0.22, 0.18), "mn3_gunmetal_forged", bucket="fine")
    # Grated maintenance walkway + yellow safety handrail & work light standards along -X edge!
    b.box((-4.75, -L * 0.5, 0.18), (1.65, L, 0.14), "mk_grate", bucket="fine")
    b.tube((-5.52, 0.0, 1.32), (-5.52, -L, 1.32), 0.055, "mn3_hazard_yellow", segs=8, bucket="smooth")
    b.tube((-5.52, 0.0, 0.76), (-5.52, -L, 0.76), 0.042, "mn3_steel_weathered", segs=8, bucket="smooth")
    for sy_p in range(0, int(L) + 1, 8):
        b.tube((-5.52, -float(sy_p), 0.18), (-5.52, -float(sy_p), 1.36), 0.05, "mn3_gunmetal_forged", segs=8, bucket="smooth")
        # Angled overhead mine work-lamp pole illuminating the skip track
        b.tube((+4.4, -float(sy_p), 0.0), (+4.4, -float(sy_p), 4.6), 0.12, "mn3_gunmetal_forged", segs=10, bucket="smooth")
        b.box((+3.4, -float(sy_p), 4.55), (2.2, 0.48, 0.22), "mn3_gunmetal_forged", bucket="mech")
        b.box((+3.0, -float(sy_p), 4.42), (1.5, 0.34, 0.08), "mk_emissive_amber", bucket="raw")

    # 4. Sculpted Heavy Wheeled Armored Ore-Skip Car positioned dramatically mid-incline (y = -24m)!
    sy_car = -24.0
    # Heavy welded bogie undercarriage + 8 flanged forged steel rail wheels gripping the rails!
    b.chamfer_box((0.0, sy_car, 1.35), (6.6, 9.8, 0.85), cut=0.18, mat="mn3_gunmetal_forged", bucket="struct")
    for sx in (-3.2, +3.2):
        for dy in (-3.4, -1.6, +1.6, +3.4):
            b.cylinder((sx, sy_car + dy, 0.92), 0.56, 0.44, "mk_steel_dark", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((sx, sy_car + dy, 0.92), 0.22, 0.82, "mk_chrome", segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    # Sloped heavy ochre-and-rust armored ore-dump hopper body + exterior stiffening ribs!
    b.tapered_prism(_chamfer_rect(2.8, 4.2, 0.5), _chamfer_rect(3.5, 4.9, 0.6), 1.75, 4.45,
                    mat="mn3_mining_ochre", bucket="monolith", center=(0.0, sy_car, 0.0))
    b.tapered_prism(_chamfer_rect(2.4, 3.8, 0.4), _chamfer_rect(3.1, 4.5, 0.5), 2.2, 4.55,
                    mat="mn3_corrugated_rust", bucket="struct", center=(0.0, sy_car, 0.0))
    for rx in (-2.4, 0.0, +2.4):
        b.box((rx, sy_car, 3.1), (0.32, 9.6, 2.5), "mn3_gunmetal_forged", bucket="struct")
    # Faceted dark basalt ore boulders + glowing cyan/amber crystal fragments heaped inside the skip car!
    for ox, oy, oz, rr, sd in (
        (-1.4, sy_car - 1.6, 4.5, (1.3, 1.2, 0.9), 5),
        (+1.2, sy_car - 1.2, 4.6, (1.4, 1.3, 1.0), 17),
        ( 0.0, sy_car + 0.8, 4.8, (1.7, 1.5, 1.1), 29),
        (-1.2, sy_car + 2.2, 4.4, (1.2, 1.1, 0.8), 41),
        (+1.5, sy_car + 2.0, 4.5, (1.3, 1.1, 0.9), 53),
    ):
        b.ore_rock_chunk((ox, oy, oz), rr, seed=sd)
    b.crystal_cluster((0.4, sy_car + 0.4, 5.2), (0.2, -0.3, 1.0), scale=0.85, count=4, seed=7, mat="mn3_crystal_cyan")
    b.crystal_cluster((-1.0, sy_car - 0.8, 4.9), (-0.3, 0.2, 1.0), scale=0.75, count=3, seed=19, mat="mn3_crystal_amber")
    # Front/rear hazard bumpers & dual taut steel haulage cables pulling the skip up to the sheaves!
    b.hazard_bumper((-3.0, sy_car - 5.1, 1.35), (+3.0, sy_car - 5.1, 1.35), radius=0.16, segments=9)
    b.hazard_bumper((-3.0, sy_car + 5.1, 1.35), (+3.0, sy_car + 5.1, 1.35), radius=0.16, segments=9)
    for sx in (-2.4, +2.4):
        b.clevis_yoke((sx, sy_car + 4.95, 2.2), rot=(math.pi * 0.5, 0.0, 0.0), width=0.55, depth=0.60, pin_r=0.11, mat="mn3_gunmetal_forged")
        b.tube((sx, sy_car + 5.1, 2.2), (sx, 0.0, 4.4), 0.11, "mk_chrome", segs=10, bucket="smooth")
    b.pop_xform()

    # Concentrated `industrial_heavy` hardware at head-house!
    b.include_part(mkv.build_floodlight_industrial_heavy, loc=(-5.8, 1.2, 5.4), rot_deg=(0.0, 0.0, 28.0), scale=1.25)
    b.include_part(mkv.build_floodlight_industrial_heavy, loc=(+5.8, 1.2, 5.4), rot_deg=(0.0, 0.0, -28.0), scale=1.25)
    b.include_part(mk.build_mk_switchgear_box, loc=(6.6, 5.5, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=1.25)

    # Wave 6F Tier-3 Inclined Skip-Hoist Head-House Brake Pistons, Slurry Conduits & Rock-Anchor Hardware
    a = t3.Tier3Adapter(b, palette=_MN3_T3_PALETTE)
    for sx in (-1.0, 1.0):
        t3.add_machined_anchor_flange(
            a, center=(sx * 4.8, 3.8, 0.04), outer_r=0.95, inner_r=0.52, height=0.22,
            bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx * 6.4, 2.2, 3.2), width=1.6, height=1.2, thick=0.08,
            cols=3, rows=2, bolt_r=0.04, rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sx * 5.6, -4.5, 1.4), pipe_r=0.26, bend_r=0.58, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
            pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(sx * 6.2, -3.2, 1.6), radius=0.34, spokes=5, stem_h=0.30,
            rot=(0.0, sx * math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_corrugated_ribbed_sheet_panel(
            a, center=(sx * 6.2, 6.0, 7.2), width=4.4, height=2.6, depth=0.14, ribs=10,
            rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            sheet_mat="copper", frame_mat="gunmetal", rivet_mat="chrome",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(sx * 5.8, 1.0, 9.8), radius=0.24, height=0.44,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-6.5, 5.2, 2.2), width=0.78, height=0.62, depth=0.12, cols=4, rows=2,
        rot=(0.0, 0.0, -math.pi * 0.5), panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome",
        guard_mat="accent_red", led_mat="emi_amber",
    )


# ===========================================================================
# MODULE 4: `mn3_quarry_cantilever_pad_32m`
# Heavy 32m cantilevered cliff-edge freighter loading pad (ZERO 'H'!) + crane boom!
# ===========================================================================
def build_mn3_quarry_cantilever_pad_32m(b: MineBuilder) -> None:
    # Walkable top deck cleanly at Z = 0.0m! Rear (+Y) anchors into cliff; front (-Y) cantilevers over abyss!
    # 1. Monumental Cantilevered Octagonal Steel Rim Carapace (32m x 32m!)
    p_top = _chamfer_rect(16.0, 16.0, 5.4)
    p_bot = _chamfer_rect(13.8, 13.8, 4.6)
    b.tapered_prism(p_bot, p_top, -2.5, -0.04, mat="mn3_gunmetal_forged", bucket="mega")
    b.ring((0.0, 0.0, -0.26), 16.55, 14.95, 0.56, "mn3_steel_weathered", segs=8, bucket="monolith", rot=(0.0, 0.0, math.pi / 8.0))
    # Dark asphalt rim + central 23.5m x 23.5m `make_scifi_pad_material()` octagonal PAD 01 deck (ZERO 'H'!)
    b.tapered_prism(_chamfer_rect(14.8, 14.8, 5.0), _chamfer_rect(14.8, 14.8, 5.0), -0.05, 0.005,
                    mat="mn3_asphalt_apron", bucket="struct")
    b.pad_quad((0.0, 0.0, 0.015), 23.6, 23.6, mat="mn3_pad_deck")

    # 2. Deep Exposed Under-Deck Warren Trusses + Giant Cliff-Anchor Concrete Piers & Diagonal Haunches!
    for sy in (-10.0, 0.0, +10.0):
        b.truss_span((-13.0, sy, -3.5), (+13.0, sy, -3.5), 1.3, 2.0, bays=6, chord_r=0.16, brace_r=0.10, mat="mn3_steel_weathered")
    for sx in (-10.0, 0.0, +10.0):
        b.truss_span((sx, -13.0, -3.5), (sx, +13.0, -3.5), 1.3, 2.0, bays=6, chord_r=0.16, brace_r=0.10, mat="mn3_gunmetal_forged")

    # Twin Colossal Battered Concrete Cliff-Anchor Abutment Piers at rear/mid (+Y = +7.5m, X = +-9.5m)
    # plunging deeply to Z = -28m so the pad NEVER floats over the quarry precipice!
    for sx in (-9.2, +9.2):
        b.tapered_prism(_chamfer_rect(3.8, 4.4, 0.9), _chamfer_rect(2.8, 3.2, 0.7), -28.0, -2.4,
                        mat="mn3_concrete_bastion", bucket="mega", center=(sx, 7.6, 0.0))
        for bz in (-20.0, -13.0, -6.5):
            b.tapered_prism(_chamfer_rect(3.5, 4.0, 0.8), _chamfer_rect(3.5, 4.0, 0.8),
                            bz - 0.38, bz + 0.38, mat="mn3_steel_weathered", bucket="struct", center=(sx, 7.6, 0.0))
        # Sweeping Heavy Diagonal Steel Haunch Struts cantilevering forward from the cliff piers to the abyss rim!
        b.beam((sx, 5.2, -16.5), (sx, -12.8, -2.6), 1.45, 1.75, "mn3_gunmetal_forged", bucket="monolith")
        b.beam((sx, 5.2, -9.2), (sx, -6.4, -2.6), 0.95, 1.15, "mn3_mining_ochre", bucket="struct")
    # Horizontal concrete & steel cross-bracing beam locking the two cliff piers together
    b.truss_span((-8.8, 7.6, -12.5), (+8.8, 7.6, -12.5), 1.6, 2.2, bays=5, chord_r=0.16, brace_r=0.10, mat="mn3_gunmetal_forged")

    # 3. Integrated Heavy Articulated Ore-Transfer Crane Boom on Rear-Right Corner (+X = +12.6, +Y = +9.8)!
    cx, cy = 12.6, 9.8
    b.tapered_prism(_chamfer_rect(2.8, 2.8, 0.7), _chamfer_rect(2.2, 2.2, 0.5), 0.0, 3.8,
                    mat="mn3_gunmetal_forged", bucket="monolith", center=(cx, cy, 0.0))
    b.ring((cx, cy, 4.0), 2.35, 1.65, 0.65, "mn3_steel_weathered", segs=20, bucket="struct")
    # Slewing turret cab + counterweight + angled lattice boom reaching out over loading deck!
    b.push_xform(Matrix.Translation(Vector((cx, cy, 4.4))) @ Matrix.Rotation(math.radians(132.0), 4, "Z"))
    b.chamfer_box((0.0, -0.4, 1.4), (3.8, 5.4, 2.8), cut=0.35, mat="mn3_mining_ochre", bucket="monolith")
    b.chamfer_box((1.5, 1.4, 1.5), (1.4, 2.2, 1.9), cut=0.22, mat="mn3_gunmetal_forged", bucket="struct")
    b.box((1.5, 2.52, 1.55), (1.1, 0.18, 1.15), "mn3_obsidian_glaze", bucket="plate")
    # Sweeping 14m diagonal ochre lattice crane boom rising to Z = +12.5m above deck!
    b.truss_span((0.0, 1.8, 1.8), (0.0, 11.8, 8.8), 1.35, 1.35, bays=6, chord_r=0.12, brace_r=0.075, mat="mn3_mining_ochre")
    # Twin hydraulic luffing rams & suspended hoist cables + heavy ore grapple hook!
    for rx in (-0.55, +0.55):
        b.tube((rx, 0.8, 2.6), (rx, 5.2, 4.4), 0.16, "mn3_gunmetal_forged", segs=12, bucket="smooth")
        b.tube((rx, 3.0, 3.5), (rx, 5.4, 4.5), 0.095, "mk_chrome", segs=10, bucket="smooth")
    b.tube((-0.22, 11.6, 8.6), (-0.22, 11.6, 4.4), 0.045, "mk_chrome", segs=8, bucket="smooth")
    b.tube((+0.22, 11.6, 8.6), (+0.22, 11.6, 4.4), 0.045, "mk_chrome", segs=8, bucket="smooth")
    # Sculpted multi-sheave industrial crane hook block + twin articulated heavy ore-grapple jaws!
    b.chamfer_box((0.0, 11.6, 4.15), (0.88, 0.64, 0.72), cut=0.14, mat="mn3_hazard_yellow", bucket="struct")
    b.cylinder((0.0, 11.6, 4.15), 0.34, 0.98, "mn3_gunmetal_forged", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((0.0, 11.6, 3.58), 0.14, 0.42, "mk_chrome", segs=12, bucket="smooth")
    for sx_j in (-1.0, 1.0):
        b.beam((0.0, 11.6, 3.42), (sx_j * 0.68, 11.6, 2.86), 0.18, 0.24, "mn3_gunmetal_forged", bucket="mech")
        b.beam((sx_j * 0.68, 11.6, 2.86), (sx_j * 0.32, 11.6, 2.28), 0.16, 0.22, "mn3_mining_ochre", bucket="mech")
    b.pop_xform()

    # 4. Rear Thruster Blast Deflectors (+Y), Perimeter Floods, Tie-Down Bollards & Deck Grates!
    for bx in (-7.2, -1.6, +4.0):
        b.push_xform(Matrix.Translation(Vector((bx, 14.2, 0.0))))
        b.chamfer_box((0.0, 0.5, 1.45), (4.6, 0.50, 3.0), cut=0.16, mat="mn3_gunmetal_forged",
                      bucket="monolith", rot=(math.radians(-24.0), 0.0, 0.0))
        for rx in (-1.5, +1.5):
            b.tube((rx, 1.45, 0.2), (rx, 0.85, 2.2), 0.12, "mn3_steel_weathered", segs=10, bucket="smooth")
        b.hazard_bumper((-2.1, -0.30, 0.26), (+2.1, -0.30, 0.26), radius=0.10, segments=7)
        b.pop_xform()

    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.chamfer_box((sx * 12.8, sy * 12.8, 0.52), (1.6, 1.6, 1.04), cut=0.24, mat="mn3_gunmetal_forged", bucket="struct")
            b.cylinder((sx * 12.8, sy * 12.8, 1.20), 0.38, 0.50, "mn3_hazard_yellow", segs=14, bucket="smooth")
            b.box((sx * 12.4, sy * 12.4, 0.90), (0.50, 0.50, 0.24), "mk_emissive_cyan", bucket="raw")
    for gx in (-6.0, -2.0, +2.0, +6.0):
        b.box((gx, -14.8, 0.04), (2.2, 0.42, 0.08), "mk_emissive_amber", bucket="raw")
    for sx in (-13.6, +13.6):
        b.box((sx, 0.0, 0.03), (1.3, 18.0, 0.08), "mk_grate", bucket="fine")
        b.box((sx + (0.78 if sx > 0 else -0.78), 0.0, 0.08), (0.24, 18.0, 0.14), "mk_emissive_cyan", bucket="raw")

    b.atlas_quad((0.0, -16.12, -1.2), 7.8, 2.0, atlas="signage", region="mag_lock_deck", facing="-Y")
    # Concentrated `industrial_heavy` hardware: Smelter Flood Banks, Pipe-Carrier Truss & Switchgear!
    b.include_part(mkv.build_floodlight_industrial_heavy, loc=(-13.2, +10.2, 0.0), rot_deg=(0.0, 0.0, -36.0), scale=1.30)
    b.include_part(mkv.build_floodlight_industrial_heavy, loc=(-13.2, -10.2, 0.0), rot_deg=(0.0, 0.0, -144.0), scale=1.20)
    b.include_part(mkv.build_truss_industrial_heavy, loc=(0.0, -14.8, -3.2), scale=(2.8, 1.0, 1.15))
    b.include_part(mk.build_mk_pipe_bundle_4m, loc=(-14.2, 0.0, -1.4), rot_deg=(0.0, 0.0, 90.0), scale=1.45)

    # Wave 6F Tier-3 Quarry Cantilever Freighter Pad Tie-Downs, Slurry Fuel Manifolds & Haunch Gussets (Pad deck 100% CLEAR!)
    a = t3.Tier3Adapter(b, palette=_MN3_T3_PALETTE)
    # 1. Flush perimeter deck cargo tie-down D-rings & storm-runoff grates tucked along outer pad border
    for sx in (-1.0, 1.0):
        for dy in (-12.0, 0.0, +12.0):
            t3.add_tie_down_d_ring_recess(
                a, center=(sx * 13.8, dy, 0.02), size=0.62, depth=0.07, ring_r=0.16,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            )
        # 2. Cliff pier anchor bolt plates, haunch gussets, refuel pipe manifolds, rotary valves & amber beacons
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx * 9.8, 5.2, -6.5), width=2.0, height=1.5, thick=0.10,
            cols=3, rows=2, bolt_r=0.045, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_gusset_bracket_rib(
            a, center=(sx * 9.8, -11.5, -3.2), length=1.80, height=1.50, thick=0.14, flange_w=0.36,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sx * 14.0, -10.5, -1.8), pipe_r=0.28, bend_r=0.62, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
            pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(sx * 14.2, -9.2, -1.4), radius=0.34, spokes=5, stem_h=0.30,
            rot=(0.0, sx * math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(sx * 14.5, -14.5, 0.28), radius=0.22, height=0.40,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    t3.add_grated_trench_frame(
        a, center=(0.0, -14.2, 0.01), length=14.0, width=0.52, depth=0.08, bar_pitch=0.16,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )


# ===========================================================================
# MODULE 5: `mn3_ventilation_exhaust_stack_40m`
# Monumental 40m armored subterranean air-scrubber & twin giant turbine fan monolith!
# ===========================================================================
def build_mn3_ventilation_exhaust_stack_40m(b: MineBuilder) -> None:
    # Footprint 20m x 18m, grounding skirt Z = -8..0m, height Z = 0..40m!
    # 1. Battered Poured-Concrete Subterranean Air-Plenum Bastion (Z = -8..+15m) w/ Seams!
    b.tapered_prism(_chamfer_rect(10.6, 9.6, 2.6), _chamfer_rect(9.0, 8.2, 2.2), -8.0, 15.0,
                    mat="mn3_concrete_bastion", bucket="mega")
    for bz, hw, hd in ((-2.0, 10.3, 9.3), (4.5, 9.9, 9.0), (11.0, 9.4, 8.6)):
        b.tapered_prism(_chamfer_rect(hw, hd, 2.3), _chamfer_rect(hw, hd, 2.3),
                        bz - 0.42, bz + 0.42, mat="mn3_steel_weathered", bucket="struct")

    # 2. Giant Twin Recessed 6.8m-Diameter Turbine Intake Cowls + 14-Blade Pitched Impeller Fans!
    for sy, rot_x in ((-1.0, math.pi * 0.5), (+1.0, -math.pi * 0.5)):
        fy = sy * 8.6
        b.push_xform(Matrix.Translation(Vector((0.0, fy, 7.8))) @ Matrix.Rotation(rot_x, 4, "X"))
        # Thick armored circular intake shroud ring + bolted flange collar
        b.ring((0.0, 0.0, 0.45), 4.2, 3.25, 2.2, "mn3_gunmetal_forged", segs=28, bucket="monolith")
        b.ring((0.0, 0.0, 1.55), 4.4, 3.45, 0.42, "mn3_mining_ochre", segs=28, bucket="struct")
        # Deep dark fan plenum interior + subtle glowing scrubber heat core
        b.cylinder((0.0, 0.0, -0.55), 3.22, 0.45, "mk_steel_dark", segs=24, bucket="smooth")
        b.ring((0.0, 0.0, -0.32), 3.18, 2.85, 0.25, "mk_emissive_cyan", segs=24, bucket="raw")
        # Central forged aerodynamic turbine nose cone hub + 14 true 3D pitched steel fan blades!
        b.cylinder((0.0, 0.0, 0.35), 0.92, 1.35, "mn3_gunmetal_forged", segs=18, bucket="smooth", r_top=0.42)
        b.sphere((0.0, 0.0, 1.02), 0.42, "mn3_mining_ochre", u_segs=14, v_segs=10, bucket="smooth")
        for bi in range(14):
            ba = bi * (2.0 * math.pi / 14.0)
            b.push_xform(Matrix.Rotation(ba, 4, "Z"))
            b.chamfer_box((1.98, 0.0, 0.12), (2.25, 0.58, 0.14), cut=0.04, mat="mn3_steel_weathered",
                          bucket="mech", rot=(math.radians(32.0), 0.0, 0.0))
            b.pop_xform()
        # Crossed exterior steel debris guard struts over the fan mouth
        for ga in (0.0, math.pi * 0.5):
            b.push_xform(Matrix.Rotation(ga, 4, "Z"))
            b.box((0.0, 0.0, 1.35), (6.8, 0.20, 0.24), "mn3_gunmetal_forged", bucket="struct")
            b.pop_xform()
        b.pop_xform()

    # 3. Towering Tapered Baffled Acoustic Exhaust Stack (Z = 15..40m) + Catwalk Collar!
    b.tapered_prism(_oct_pts(7.8), _oct_pts(5.4), 15.0, 32.0, mat="mn3_gunmetal_forged", bucket="mega")
    b.tapered_prism(_oct_pts(5.4), _oct_pts(6.6), 32.0, 39.8, mat="mn3_corrugated_rust", bucket="monolith")
    # External stiffening rib collars + wrap-around grated inspection catwalk at Z = 22m!
    for rz, rr in ((18.5, 7.6), (25.5, 6.7), (32.0, 5.9), (38.8, 6.9)):
        b.ring((0.0, 0.0, rz), rr + 0.48, rr - 0.20, 0.85, "mn3_mining_ochre" if rz == 32.0 else "mn3_steel_weathered",
               segs=8, bucket="struct", rot=(0.0, 0.0, math.pi / 8.0))
    # Catwalk deck + yellow rails at Z = 22m
    b.ring((0.0, 0.0, 22.0), 9.4, 6.8, 0.24, "mn3_gunmetal_forged", segs=8, bucket="struct", rot=(0.0, 0.0, math.pi / 8.0))
    b.ring((0.0, 0.0, 22.16), 9.2, 7.0, 0.08, "mk_grate", segs=8, bucket="fine", rot=(0.0, 0.0, math.pi / 8.0))
    for i in range(8):
        a0 = i * math.pi / 4.0 + math.pi / 8.0
        a1 = (i + 1) * math.pi / 4.0 + math.pi / 8.0
        p0 = (math.cos(a0) * 9.2, math.sin(a0) * 9.2)
        p1 = (math.cos(a1) * 9.2, math.sin(a1) * 9.2)
        b.tube((p0[0], p0[1], 22.1), (p0[0], p0[1], 23.3), 0.05, "mn3_gunmetal_forged", segs=8, bucket="smooth")
        b.tube((p0[0], p0[1], 23.3), (p1[0], p1[1], 23.3), 0.048, "mn3_hazard_yellow", segs=8, bucket="smooth")
    # Crown acoustic exhaust splitter baffles & warm glowing scrubber vent throat (Z = 39.8m)
    b.cylinder((0.0, 0.0, 38.6), 5.6, 0.65, "mn3_furnace_amber", segs=20, bucket="raw")
    for bx in (-3.6, -1.8, 0.0, +1.8, +3.6):
        b.chamfer_box((bx, 0.0, 39.6), (0.38, 10.6, 2.2), cut=0.08, mat="mn3_gunmetal_forged", bucket="struct")
    for sx in (-5.2, +5.2):
        b.cylinder((sx, 0.0, 40.8), 0.22, 1.2, "mk_emissive_red", segs=10, bucket="raw")

    # 4. Flank Pressurized Scrubber Pipe Manifolds + Track M1 Exoskeleton & Plenum Louvers!
    # 8 full-height vertical structural steel ribs & diagonal brace bays up the tapered exhaust stack (Z=15..39.8m)
    for ai in range(8):
        ang = ai * math.pi / 4.0 + math.pi / 8.0
        ca, sa = math.cos(ang), math.sin(ang)
        b.beam((ca * 7.85, sa * 7.85, 15.0), (ca * 5.45, sa * 5.45, 32.0), 0.52, 0.65, "mn3_steel_weathered", bucket="struct")
        b.beam((ca * 5.45, sa * 5.45, 32.0), (ca * 6.65, sa * 6.65, 39.6), 0.48, 0.58, "mn3_gunmetal_forged", bucket="struct")
    # Recessed armored pressure-relief louver bays & caged vertical service ladder on +/-X plenum walls!
    for sx in (-1.0, 1.0):
        gdl.dress_blank_wall_quad(
            b,
            (sx * 10.1, -6.2, 0.2), (sx * 10.1, +6.2, 0.2),
            (sx * 9.0,  +5.6, 14.6), (sx * 9.0,  -5.6, 14.6),
            outward_hint=(sx, 0.0, 0.0), pal=gdl.MINE_V3_PAL,
            add_buttresses=True, add_louvers=True, add_pipes=False,
            add_catwalk=False, add_ladder=(sx > 0), add_hatch=(sx < 0),
            add_floods=True, bay_width_target=6.0,
        )
    # Caged steel ladder continuing from Z=15m plenum top up to Z=22m catwalk & Z=38m crown!
    b.push_xform(gdl.wall_frame_from_axis((0.0, -7.2, 26.5), facing="-Y", slope_deg=8.0))
    gdl.add_caged_ladder_run(b, 22.0, center=(2.4, -0.55, 0.0), width=0.62, cage=True, pal=gdl.MINE_V3_PAL)
    b.pop_xform()
    for sx in (-1.0, 1.0):
        px = sx * 9.8
        b.tube((px, -3.2, 0.0), (px, -3.2, 29.0), 0.62, "mn3_corrugated_rust", segs=16, bucket="smooth")
        b.tube((px, +2.4, 0.0), (px, +2.4, 26.0), 0.50, "mn3_mining_ochre", segs=14, bucket="smooth")
        for fz in (6.0, 14.0, 22.0):
            b.flange_joint((px, -3.2, fz), (0.0, 0.0, 0.0), 0.62, mat="mn3_gunmetal_forged", bolt_count=8)
            b.flange_joint((px, +2.4, fz), (0.0, 0.0, 0.0), 0.50, mat="mn3_gunmetal_forged", bolt_count=8)
        b.handwheel_valve((px + sx * 0.72, -3.2, 3.2), rot=(0.0, sx * math.pi * 0.5, 0.0), radius=0.42, mat="mk_accent_red")
    b.include_part(mkv.build_armor_panel_industrial_heavy, loc=(-9.4, 0.0, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=1.35)
    b.include_part(mkv.build_balcony_industrial_heavy, loc=(0.0, -8.8, 15.2), scale=1.35)
    b.include_part(mk.build_mk_switchgear_box, loc=(7.6, -9.2, 0.0), scale=1.25)

    # Wave 6F Tier-3 Ventilation Scrubber Stack Slurry Elbows, Rotary Valves, Corrugated Ducts & Louvers
    a = t3.Tier3Adapter(b, palette=_MN3_T3_PALETTE)
    for sx in (-1.0, 1.0):
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sx * 9.8, -3.2, 2.8), pipe_r=0.44, bend_r=0.92, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
            pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(sx * 9.8, +2.4, 3.2), radius=0.42, spokes=5, stem_h=0.36,
            rot=(0.0, sx * math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_corrugated_ribbed_sheet_panel(
            a, center=(sx * 8.6, 0.0, 22.0), width=5.6, height=3.8, depth=0.16, ribs=12,
            rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            sheet_mat="copper", frame_mat="gunmetal", rivet_mat="chrome",
        )
        t3.add_angled_louver_vent_grille(
            a, center=(sx * 8.8, -5.2, 9.5), width=3.2, height=1.6, depth=0.18,
            blade_count=7, angle_deg=26.0, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx * 6.5, -9.2, 4.2), width=1.8, height=1.4, thick=0.09,
            cols=3, rows=2, bolt_r=0.045, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(sx * 6.5, -5.5, 40.6), radius=0.26, height=0.48,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    t3.add_braided_hose_loom(
        a, p0=(-9.2, -5.8, 12.0), p1=(-3.0, -6.4, 11.4),
        p2=(+3.0, -6.4, 11.4), p3=(+9.2, -5.8, 12.0),
        radius=0.16, strands=3, n_clamps=5, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
    )


# ===========================================================================
# MODULE 6: `mn3_mineral_silo_battery_28m`
# Unified monolithic triple-bay armored crushed-ore storage silo battery!
# ===========================================================================
def build_mn3_mineral_silo_battery_28m(b: MineBuilder) -> None:
    # Unified 34m x 16m x 28m single structural gantry & integrated triple-bay ore bunker (Law 2!)
    # 1. Single Continuous Battered Concrete End-Bastions & Haulage Drive-Through Underpass (Z = -6..+7.2m)!
    for sx in (-1.0, 1.0):
        b.tapered_prism(_chamfer_rect(3.6, 8.2, 1.0), _chamfer_rect(2.8, 7.2, 0.8), -6.0, 8.5,
                        mat="mn3_concrete_bastion", bucket="mega", center=(sx * 15.6, 0.0, 0.0))
        for bz, hw, hd in ((-1.0, 3.38, 7.92), (3.0, 3.16, 7.64), (6.5, 2.95, 7.38)):
            b.tapered_prism(_chamfer_rect(hw, hd, 0.88), _chamfer_rect(hw, hd, 0.88),
                            bz - 0.22, bz + 0.22, mat="mn3_steel_weathered", bucket="struct", center=(sx * 15.6, 0.0, 0.0))
        for ry_b in (-4.2, 0.0, +4.2):
            b.beam((sx * 18.8, ry_b, -5.5), (sx * 18.3, ry_b, 8.4), 0.55, 0.65, "mn3_gunmetal_forged", bucket="struct")
        b.hazard_bumper((sx * 12.6, -7.6, 1.1), (sx * 12.6, +7.6, 1.1), radius=0.18, segments=11)
    # Intermediate braced steel H-column portal piers dividing the 3 haulage loading bays cleanly
    for ix in (-5.2, +5.2):
        for sy in (-6.2, +6.2):
            b.tapered_prism(_chamfer_rect(1.6, 1.6, 0.35), _chamfer_rect(1.3, 1.3, 0.28), -6.0, 1.2,
                            mat="mn3_concrete_bastion", bucket="monolith", center=(ix, sy, 0.0))
            b.beam((ix, sy, 1.0), (ix, sy, 23.2), 1.05, 1.15, "mn3_gunmetal_forged", bucket="monolith")
        b.beam((ix, -6.2, 7.8), (ix, +6.2, 7.8), 0.95, 1.15, "mn3_steel_weathered", bucket="struct")

    # Continuous Heavy Longitudinal Transfer Box-Girders locking all 3 bays into ONE monolithic structure!
    for sy in (-6.4, +6.4):
        b.chamfer_box((0.0, sy, 8.6), (34.4, 1.45, 2.2), cut=0.26, mat="mn3_gunmetal_forged", bucket="monolith")
        b.chamfer_box((0.0, sy, 22.8), (34.4, 1.45, 1.9), cut=0.24, mat="mn3_mining_ochre", bucket="monolith")
        # Exterior armored vertical exoskeleton frame columns along the unified battery
        for fx in (-15.6, -10.4, -5.2, 0.0, 5.2, 10.4, 15.6):
            b.beam((fx, sy + (0.65 if sy > 0 else -0.65), 8.2), (fx, sy + (0.65 if sy > 0 else -0.65), 23.4),
                   0.62, 0.72, "mn3_steel_weathered", bucket="struct")

    # 2. Integrated Triple-Bay Octagonal Armored Ore Bunkers & Unified Discharge Hoppers (Z = 4.6..22.5m)!
    for bx in (-10.4, 0.0, +10.4):
        # Tapered lower steel ore-discharge chute funnel + twin hydraulic clam-shell dump gates!
        b.tapered_prism(_chamfer_rect(1.8, 2.2, 0.4), _chamfer_rect(4.6, 5.6, 1.2), 5.2, 9.6,
                        mat="mn3_corrugated_rust", bucket="monolith", center=(bx, 0.0, 0.0))
        b.chamfer_box((bx, 0.0, 4.6), (3.8, 4.4, 1.05), cut=0.18, mat="mn3_gunmetal_forged", bucket="struct")
        b.box((bx, 0.0, 4.15), (2.4, 0.36, 0.24), "mk_emissive_amber", bucket="raw")
        # Main octagonal armored mineral silo body interlocked cleanly inside the unified steel gantry!
        b.tapered_prism(_chamfer_rect(4.8, 5.8, 1.3), _chamfer_rect(4.8, 5.8, 1.3), 9.6, 22.2,
                        mat="mn3_mining_ochre" if bx == 0.0 else "mn3_gunmetal_forged", bucket="monolith", center=(bx, 0.0, 0.0))
        # Crisp horizontal structural stiffening collars on each bunker
        for rz in (12.8, 16.4, 19.8):
            b.tapered_prism(_chamfer_rect(5.05, 6.05, 1.35), _chamfer_rect(5.05, 6.05, 1.35),
                            rz - 0.34, rz + 0.34, mat="mn3_steel_weathered", bucket="struct", center=(bx, 0.0, 0.0))
        # Recessed vertical ore-level telemetry window strip
        b.box((bx, -5.88, 15.8), (0.65, 0.16, 7.6), "mk_emissive_cyan", bucket="raw")

    # 3. Unified Continuous Rooftop Ore-Feed Conveyor Penthouse Gallery (Z = 22.8..28.2m)!
    pent_prof = [(-4.8, 23.2), (4.8, 23.2), (5.2, 25.4), (3.4, 28.0), (-3.4, 28.0), (-5.2, 25.4)]
    b.extrude_poly(pent_prof, 34.8, axis="X", center=(0.0, 0.0, 0.0), mat="mn3_gunmetal_forged", bucket="monolith")
    for rx in (-15.0, -9.0, -3.0, 3.0, 9.0, 15.0):
        rib_p = [(y * 1.06, z + (0.22 if z > 25.0 else -0.10)) for y, z in pent_prof]
        b.extrude_poly(rib_p, 0.55, axis="X", center=(rx, 0.0, 0.0), mat="mn3_steel_weathered", bucket="struct")
    # Exterior cantilevered maintenance catwalk along front (-Y) at Z = 9.4m & 22.6m!
    for cz in (9.4, 22.6):
        b.box((0.0, -7.85, cz), (33.4, 1.55, 0.12), "mk_grate", bucket="fine")
        b.tube((-16.6, -8.58, cz + 1.12), (+16.6, -8.58, cz + 1.12), 0.048, "mn3_hazard_yellow", segs=8, bucket="smooth")
        for px in range(-16, 17, 4):
            b.tube((px, -8.58, cz), (px, -8.58, cz + 1.14), 0.045, "mn3_gunmetal_forged", segs=8, bucket="smooth")
    b.atlas_quad((0.0, -7.25, 25.4), 9.6, 2.4, atlas="signage", region="deep_core_bore", facing="-Y")
    # Concentrated `industrial_heavy` hardware + Track M1 End-Bastion & Rear Silo Flank Dressing!
    for sx in (-1.0, 1.0):
        gdl.dress_blank_wall_quad(
            b,
            (sx * 19.0, -6.4, 0.2), (sx * 19.0, +6.4, 0.2),
            (sx * 18.4, +5.8, 8.2), (sx * 18.4, -5.8, 8.2),
            outward_hint=(sx, 0.0, 0.0), pal=gdl.MINE_V3_PAL,
            add_buttresses=False, add_louvers=True, add_pipes=True,
            add_catwalk=False, add_ladder=(sx > 0), add_hatch=(sx < 0),
            add_floods=True, bay_width_target=6.2,
        )
        # Diagonal steel X-bracing bays on outer bunker end walls (Z=9..22m)
        M_end, ew, eh = gdl.wall_frame_from_quad(
            (sx * 15.6, -5.2, 9.2), (sx * 15.6, +5.2, 9.2),
            (sx * 15.6, +5.2, 22.2), (sx * 15.6, -5.2, 22.2),
            outward_hint=(sx, 0.0, 0.0),
        )
        b.push_xform(M_end)
        gdl.add_x_brace_truss_bay(b, ew * 0.88, eh * 0.90, y_off=-0.42, chord_w=0.34, brace_w=0.22,
                                  bays_z=2, gussets=True, pal=gdl.MINE_V3_PAL)
        gdl.add_caged_ladder_run(b, eh * 0.94, center=(-ew * 0.34, -0.52, 0.0), width=0.58, cage=True, pal=gdl.MINE_V3_PAL)
        b.pop_xform()
    # Rear (+Y) inspection catwalk, diagonal X-braces & pressurized slurry pipe rack across all 3 bunkers
    b.push_xform(gdl.wall_frame_from_axis((0.0, +6.6, 15.8), facing="+Y", slope_deg=0.0))
    gdl.add_wall_catwalk_balcony(b, 30.0, depth=1.45, center=(0.0, -0.25, -6.4), rail_h=1.12, pal=gdl.MINE_V3_PAL)
    gdl.add_pipe_manifold_run(b, 30.0, vertical=False, center=(0.0, -0.45, 2.2), n_pipes=2, pipe_r=0.26,
                              spacing=0.72, add_valves=True, pal=gdl.MINE_V3_PAL)
    b.pop_xform()
    b.include_part(mkv.build_balcony_industrial_heavy, loc=(0.0, -7.1, 9.4), scale=1.25)
    b.include_part(mkv.build_truss_industrial_heavy, loc=(-10.4, -7.2, 16.0), scale=(1.55, 0.95, 1.15))
    b.include_part(mkv.build_truss_industrial_heavy, loc=(+10.4, -7.2, 16.0), scale=(1.55, 0.95, 1.15))
    b.include_part(mk.build_mk_pipe_bundle_4m, loc=(0.0, 7.6, 10.2), scale=1.65)
    b.include_part(mk.build_mk_switchgear_box, loc=(15.6, -8.0, 0.0), scale=1.20)

    # Wave 6F Tier-3 Mineral Silo Battery Ore-Chute Valves, Corrugated Hopper Plates & Gantry Anchor Hardware
    # (Haulage drive-through underpass X=-12.2..+12.2, Z=0..4.0m kept 100% OPEN!)
    a = t3.Tier3Adapter(b, palette=_MN3_T3_PALETTE)
    for sx in (-1.0, 1.0):
        t3.add_machined_anchor_flange(
            a, center=(sx * 15.6, -7.4, 0.05), outer_r=0.88, inner_r=0.46, height=0.22,
            bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx * 15.6, -7.5, 4.4), width=1.8, height=1.4, thick=0.09,
            cols=3, rows=2, bolt_r=0.042, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sx * 14.4, +6.6, 12.2), pipe_r=0.34, bend_r=0.74, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
            pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(sx * 14.8, +6.8, 10.8), radius=0.36, spokes=5, stem_h=0.32,
            rot=(0.0, sx * math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_corrugated_ribbed_sheet_panel(
            a, center=(sx * 10.4, -6.1, 16.0), width=4.8, height=3.2, depth=0.14, ribs=11,
            rot=(0.0, 0.0, 0.0), sheet_mat="copper", frame_mat="gunmetal", rivet_mat="chrome",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(sx * 15.2, -4.8, 27.9), radius=0.24, height=0.44,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    for ix in (-5.2, +5.2):
        t3.add_gusset_bracket_rib(
            a, center=(ix, -6.2, 8.0), length=1.45, height=1.25, thick=0.12, flange_w=0.32,
            lightening_holes=2, rot=(0.0, 0.0, 0.0), mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-15.6, -7.8, 2.2), width=0.82, height=0.64, depth=0.12, cols=4, rows=2,
        rot=(0.0, 0.0, 0.0), panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome",
        guard_mat="accent_red", led_mat="emi_amber",
    )


# ===========================================================================
# MODULE 7: `mn3_cavern_rock_arch_rib_28m`
# Monumental 28m-span x 22m-tall subterranean tunnel reinforcement arch rib!
# ===========================================================================
def build_mn3_cavern_rock_arch_rib_28m(b: MineBuilder) -> None:
    _add_cavern_arch_rib_geom(b, y_center=0.0, span_x=28.0, crown_z=22.0, add_micro_parts=True)

    # Wave 6F Tier-3 Cavern Arch Rib Rock-Anchor Bolting, Gussets & Utility Manifolds
    # (Full 24m clear span between piers X=-10.2..+10.2, Z=0..15m kept 100% OPEN!)
    a = t3.Tier3Adapter(b, palette=_MN3_T3_PALETTE)
    for sx in (-1.0, 1.0):
        px = sx * 12.6
        t3.add_machined_anchor_flange(
            a, center=(px, -1.4, 0.06), outer_r=0.76, inner_r=0.40, height=0.20,
            bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=(px - sx * 1.9, 0.0, 3.6), width=1.6, height=1.2, thick=0.08,
            cols=3, rows=2, bolt_r=0.04, rot=(0.0, -math.pi * 0.5 if sx > 0 else math.pi * 0.5, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_gusset_bracket_rib(
            a, center=(px - sx * 0.9, 0.0, 6.8), length=1.35, height=1.15, thick=0.12, flange_w=0.30,
            lightening_holes=2, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sx * 11.4, -1.2, 7.6), pipe_r=0.24, bend_r=0.52, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
            pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(sx * 11.4, -1.5, 6.2), radius=0.30, spokes=5, stem_h=0.26,
            rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_telescoping_hydraulic_piston(
            a, p0=(sx * 12.2, 0.0, 7.2), p1=(sx * 13.6, 0.0, 9.8),
            barrel_r=0.22, extend_frac=0.45, stages=2,
            barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome", seal_mat="rubber",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(sx * 10.8, -1.3, 6.85), radius=0.20, height=0.36,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )


# ===========================================================================
# MODULE 8: `mn3_subterranean_bore_cavern_48m`
# Soaring 48m x 30m x 24m navigable Deep-Core Subterranean Plasma-Bore Cavern!
# ===========================================================================
def build_mn3_subterranean_bore_cavern_48m(b: MineBuilder) -> None:
    # Navigable subterranean vault: X in [-15, +15], Y in [-24, +24], Z in [0, +24m], Bore Shaft down to Z = -18m!
    # 1. TRUE SCULPTED JAGGED BASALT CAVERN SHELL (Walls + Vaulted Ceiling + Far Rock Face + Shaft Walls!)
    #    100% scanned `cliff_rock` stratified dark basalt PBR (ZERO bare smooth walls!)
    bm_rock = b._bm("rock")
    n_arc = 36   # around the arch profile from right floor -> ceiling -> left floor
    n_len = 34   # along Y = -25..+25m
    rx_base, rz_base = 15.6, 17.8
    grid_v: list[list[bmesh.types.BMVert]] = []
    for iy in range(n_len + 1):
        ty = iy / n_len
        y = -25.0 + ty * 50.0
        row = []
        for ia in range(n_arc + 1):
            ta = ia / n_arc
            # Angle from -0.24 rad (below floor) over pi/2 (ceiling) to pi + 0.24 rad
            ang = -0.24 + ta * (math.pi + 0.48)
            ca, sa = math.cos(ang), math.sin(ang)
            x0 = ca * rx_base
            z0 = 6.2 + sa * rz_base
            # Multi-octave jagged volcanic rock displacement (stratified ledges + fractured basalt crags!)
            d1 = math.sin(y * 0.28 + z0 * 0.42) * math.cos(x0 * 0.31 - y * 0.19) * 1.45
            d2 = math.sin(z0 * 1.15 + x0 * 0.65) * 0.58   # horizontal geological rock ledges!
            d3 = math.cos((x0 + y) * 0.85 - z0 * 0.72) * 0.46
            # Keep clearance slightly wider around the central bore deck and walkways
            disp = (d1 + d2 + d3) * 0.92
            rad = Vector((ca, 0.0, sa)).normalized()
            px = x0 + rad.x * disp
            pz = max(-3.5, z0 + rad.z * disp)
            row.append(bm_rock.verts.new(b.xform @ Vector((px, y, pz))))
        grid_v.append(row)

    rock_faces = []
    for iy in range(n_len):
        for ia in range(n_arc):
            try:
                # Inward-facing normals into the cavern!
                rock_faces.append(bm_rock.faces.new([
                    grid_v[iy][ia], grid_v[iy][ia + 1], grid_v[iy + 1][ia + 1], grid_v[iy + 1][ia]
                ]))
            except ValueError:
                pass

    # Far Excavated Basalt Bulkhead Rock Face at Y = +24.5m & Lower Rear Closure at Y = -24.5m
    # (Upper -Y zone Z > 7.2m forms the recessed armored Bore Control Overlook Alcove!)
    for y_end, flip, z_max_end in ((+24.5, False, 26.0), (-24.5, True, 7.6)):
        nx_e, nz_e = 18, 16 if not flip else 8
        end_g = []
        for iz in range(nz_e + 1):
            z = -2.0 + (iz / nz_e) * (z_max_end + 2.0)
            row = []
            for ix in range(nx_e + 1):
                x = -17.0 + (ix / nx_e) * 34.0
                crag = (
                    math.sin(x * 0.34 + z * 0.46) * 1.35
                    + math.cos(z * 1.05 - x * 0.42) * 0.62
                    + math.sin((x - z) * 0.78) * 0.42
                )
                yy = y_end - crag if not flip else y_end + crag
                row.append(bm_rock.verts.new(b.xform @ Vector((x, yy, z))))
            end_g.append(row)
        for iz in range(nz_e):
            for ix in range(nx_e):
                quad = [end_g[iz][ix], end_g[iz][ix + 1], end_g[iz + 1][ix + 1], end_g[iz + 1][ix]]
                try:
                    rock_faces.append(bm_rock.faces.new(list(reversed(quad)) if not flip else quad))
                except ValueError:
                    pass

    # Deep Vertical Excavated Basalt Bore Shaft Chasm Walls plunging Z = 0..-18m around (0, +4.0)!
    pit_y = 4.0
    pit_r = 5.9
    n_pr, n_pz = 28, 14
    shaft_g = []
    for iz in range(n_pz + 1):
        z = -18.0 + (iz / n_pz) * 18.2
        row = []
        for ir in range(n_pr):
            a = 2.0 * math.pi * ir / n_pr
            crag = 0.45 * math.sin(a * 5.0 + z * 0.6) + 0.28 * math.cos(z * 1.2 - a * 3.0)
            rr = pit_r + crag * (1.0 - max(0.0, (z + 2.0) / 2.2))
            row.append(bm_rock.verts.new(b.xform @ Vector((math.cos(a) * rr, pit_y + math.sin(a) * rr, z))))
        shaft_g.append(row)
    for iz in range(n_pz):
        for ir in range(n_pr):
            irn = (ir + 1) % n_pr
            try:
                rock_faces.append(bm_rock.faces.new([
                    shaft_g[iz][ir], shaft_g[iz + 1][ir], shaft_g[iz + 1][irn], shaft_g[iz][irn]
                ]))
            except ValueError:
                pass
    b._tag(rock_faces, "mn3_basalt_rock")

    # Glowing subterranean deep-core mineral floor glowing up from the bottom of the bore shaft (Z = -17.5m)!
    b.cylinder((0.0, pit_y, -17.4), 6.2, 0.8, "mn3_furnace_amber", segs=24, bucket="raw")
    b.ring((0.0, pit_y, -16.8), 5.4, 2.2, 0.55, "mn3_crystal_cyan", segs=24, bucket="raw")

    # 2. GLOWING SUBTERRANEAN AMBER & ELECTRIC-CYAN MINERAL CRYSTAL VEINS LACING THE BASALT WALLS!
    vein_specs = [
        # Left rock wall (-X): dramatic glowing amber & cyan diagonal crystal seams!
        (-13.6, -12.0,  3.6, (+1.0,  0.1,  0.2), 1.35, "mn3_crystal_amber", 11),
        (-14.0,  -6.5,  8.8, (+1.0,  0.0, -0.1), 1.55, "mn3_crystal_cyan",  17),
        (-13.4,  +1.5,  4.2, (+1.0, -0.2,  0.2), 1.45, "mn3_crystal_cyan",  23),
        (-13.8,  +7.5, 11.2, (+1.0, -0.1, -0.2), 1.65, "mn3_crystal_amber", 29),
        (-12.6, +15.0,  6.2, (+1.0, -0.2,  0.1), 1.50, "mn3_crystal_cyan",  31),
        (-10.8, +21.5,  9.5, (+0.7, -0.7, -0.1), 1.75, "mn3_crystal_amber", 37),
        # Right rock wall (+X): alternating rich cyan & geothermal amber veins!
        (+13.6, -11.0,  4.4, (-1.0,  0.1,  0.2), 1.35, "mn3_crystal_cyan",  41),
        (+14.0,  -4.5, 10.2, (-1.0,  0.0, -0.1), 1.60, "mn3_crystal_amber", 43),
        (+13.4,  +3.2,  3.8, (-1.0, -0.1,  0.2), 1.45, "mn3_crystal_amber", 47),
        (+13.8, +10.5,  9.8, (-1.0, -0.2, -0.1), 1.70, "mn3_crystal_cyan",  53),
        (+12.8, +17.5,  5.6, (-1.0, -0.2,  0.1), 1.55, "mn3_crystal_amber", 59),
        # Far excavated basalt face (+Y = +22.5m) & upper cavern vault ribs!
        ( -5.2, +22.6,  5.5, ( 0.2, -1.0,  0.1), 1.85, "mn3_crystal_cyan",  61),
        (  0.4, +22.8, 12.2, ( 0.0, -1.0, -0.2), 1.95, "mn3_crystal_amber", 67),
        ( +6.8, +22.4,  7.4, (-0.2, -1.0,  0.1), 1.75, "mn3_crystal_cyan",  71),
        # Glowing crystal clusters jutting right out of the deep bore-pit shaft rim walls (Z = -4..-11m)!
        ( -5.6, pit_y + 1.2, -4.2, (+1.0, -0.2, 0.3), 1.25, "mn3_crystal_cyan",  73),
        ( +5.6, pit_y - 0.8, -5.8, (-1.0,  0.2, 0.3), 1.30, "mn3_crystal_amber", 79),
        (  0.6, pit_y + 5.6, -3.5, ( 0.0, -1.0, 0.3), 1.35, "mn3_crystal_amber", 83),
        ( -2.8, pit_y + 4.8, -7.2, (+0.5, -0.8, 0.2), 1.45, "mn3_crystal_cyan",  89),
    ]
    for vx, vy, vz, vn, vsc, vmat, vsd in vein_specs:
        b.crystal_cluster((vx, vy, vz), vn, scale=vsc, count=6, seed=vsd, mat=vmat)

    # 3. FIVE MONUMENTAL 28m BOLTED STEEL-AND-CONCRETE CAVERN ARCH RIBS (Y = -13.5, -6.0, +1.5, +9.0, +16.5m)!
    for ry in (-13.5, -6.0, +1.5, +9.0, +16.5):
        _add_cavern_arch_rib_geom(b, y_center=ry, span_x=27.6, crown_z=22.4, add_micro_parts=(ry in (-6.0, +9.0)))

    # Continuous longitudinal overhead monorail beam & pressurized cavern utility pipes spanning all 5 ribs!
    b.ibeam((0.0, -22.0, 18.6), (0.0, +22.0, 18.6), 1.15, 0.85, 0.14, 0.16, mat="mn3_mining_ochre", bucket="struct")
    for sx in (-1.0, 1.0):
        for pz, pr, pm in ((9.8, 0.42, "mn3_corrugated_rust"), (11.0, 0.34, "mn3_mining_ochre"), (12.0, 0.26, "mn3_steel_weathered")):
            b.tube((sx * 12.2, -22.0, pz), (sx * 12.2, +22.0, pz), pr, pm, segs=14, bucket="smooth")
            for fy in (-16.0, -8.0, 0.0, +8.0, +16.0):
                b.flange_joint((sx * 12.2, fy, pz), (math.pi * 0.5, 0.0, 0.0), pr, mat="mn3_gunmetal_forged", bolt_count=6)

    # 4. WALKABLE MAIN CAVERN FLOOR DECK (Z = 0.0m) WITH OCTAGONAL CENTRAL BORE SHAFT COLLAR!
    # Built cleanly around the central open vertical shaft at (0, +4.0), R_hole = 5.9m!
    # Front approach deck (Y = -24..-2.0m), Rear deck (Y = +10.0..+23.0m), Left/Right flank decks (X = +-6.0..+-15.0m)
    b.box((0.0, -13.0, -0.45), (30.0, 22.0, 0.90), "mn3_concrete_bastion", bucket="monolith")
    b.box((0.0, +16.5, -0.45), (30.0, 13.0, 0.90), "mn3_concrete_bastion", bucket="monolith")
    for sx in (-1.0, 1.0):
        b.box((sx * 10.5, +4.0, -0.45), (9.0, 12.4, 0.90), "mn3_concrete_bastion", bucket="monolith")
    # Recessed grated sub-floor cable trenches & crisp 3D concrete deck expansion seams!
    for gx in (-4.4, +4.4):
        b.perforated_grate((gx, -11.0, 0.03), 1.25, 16.0, thick=0.05, cell_x=0.20, cell_y=0.18, bar_t=0.024,
                           mat="mk_grate", frame_mat="mn3_gunmetal_forged")
    for sy_s in (-18.0, -14.0, -10.0, -6.0, -2.0, +11.0, +16.0):
        b.box((0.0, sy_s, 0.015), (24.0, 0.14, 0.03), "mk_steel_dark", bucket="raw")
    for sx_s in (-8.6, 0.0, +8.6):
        b.box((sx_s, -12.0, 0.015), (0.14, 18.0, 0.03), "mk_steel_dark", bucket="raw")

    # Armored Octagonal Bore Shaft Safety Collar Ring + Walkable Grate Apron + Yellow Hazard Railings!
    b.ring((0.0, pit_y, 0.28), 8.2, 5.85, 0.65, "mn3_gunmetal_forged", segs=8, bucket="monolith", rot=(0.0, 0.0, math.pi / 8.0))
    b.ring((0.0, pit_y, 0.64), 7.8, 6.05, 0.14, "mk_grate", segs=8, bucket="fine", rot=(0.0, 0.0, math.pi / 8.0))
    b.ring((0.0, pit_y, 0.62), 6.18, 5.85, 0.24, "mn3_hazard_yellow", segs=8, bucket="struct", rot=(0.0, 0.0, math.pi / 8.0))
    # Octagonal perimeter safety railing around the open plasma-bore shaft (leaving a crisp sightline!)
    for i in range(8):
        a0 = i * math.pi / 4.0 + math.pi / 8.0
        a1 = (i + 1) * math.pi / 4.0 + math.pi / 8.0
        r_rail = 6.22
        p0 = (math.cos(a0) * r_rail, pit_y + math.sin(a0) * r_rail)
        p1 = (math.cos(a1) * r_rail, pit_y + math.sin(a1) * r_rail)
        b.tube((p0[0], p0[1], 0.64), (p0[0], p0[1], 1.78), 0.05, "mn3_gunmetal_forged", segs=8, bucket="smooth")
        b.tube((p0[0], p0[1], 1.78), (p1[0], p1[1], 1.78), 0.05, "mn3_hazard_yellow", segs=8, bucket="smooth")
        b.tube((p0[0], p0[1], 1.24), (p1[0], p1[1], 1.24), 0.038, "mn3_steel_weathered", segs=8, bucket="smooth")

    # 5. SOARING OVERHEAD CAVERN GANTRY CRANE + SUSPENDED VERTICAL PLASMA-BORE EMITTER COLUMN!
    # Twin heavy ochre-and-gunmetal crane bridge girders riding on longitudinal wall rails at Z = 15.2m!
    for sx in (-1.0, 1.0):
        b.ibeam((sx * 11.4, -22.0, 14.5), (sx * 11.4, +22.0, 14.5), 1.05, 0.72, 0.12, 0.14, mat="mn3_gunmetal_forged", bucket="struct")
    for dy in (-2.4, +2.4):
        b.chamfer_box((0.0, pit_y + dy, 15.6), (23.6, 1.15, 1.85), cut=0.22, mat="mn3_mining_ochre", bucket="monolith")
        b.box((0.0, pit_y + dy, 14.6), (22.4, 0.45, 0.18), "mk_emissive_amber", bucket="raw")
    # Suspended Heavy Multi-Ring Plasma-Bore Emitter Column descending from crane (Z = 15.5 down to Z = 3.8m)!
    b.chamfer_box((0.0, pit_y, 15.8), (6.4, 6.2, 2.6), cut=0.45, mat="mn3_gunmetal_forged", bucket="monolith")
    b.cylinder((0.0, pit_y, 9.6), 1.85, 10.6, "mn3_gunmetal_forged", segs=22, bucket="smooth", r_top=2.55)
    for rz, rr, emat in (
        (12.2, 3.3, "mk_emissive_cyan"),
        ( 9.6, 3.0, "mk_emissive_amber"),
        ( 7.0, 2.7, "mk_emissive_cyan"),
        ( 4.6, 2.4, "mk_emissive_cyan"),
    ):
        b.ring((0.0, pit_y, rz), rr, rr - 0.56, 0.78, "mn3_steel_weathered", segs=22, bucket="struct")
        b.ring((0.0, pit_y, rz), rr - 0.52, rr - 0.80, 0.36, emat, segs=22, bucket="raw")
    # 4 heavy articulated emitter stabilizer struts gripping the nozzle tip
    for i in range(4):
        ang = math.radians(45.0 + i * 90.0)
        ca, sa = math.cos(ang), math.sin(ang)
        b.beam((ca * 3.4, pit_y + sa * 3.4, 14.6), (ca * 2.1, pit_y + sa * 2.1, 4.0), 0.42, 0.48, "mn3_mining_ochre", bucket="struct")
    # Luminous Opaque Electric-Cyan Plasma-Bore Beam + Tight White-Cyan Core plunging straight down the shaft!
    b.cylinder((0.0, pit_y, -6.5), 0.96, 22.0, "mn3_plasma_cyan", segs=24, bucket="raw", r_top=1.18, cap_ends=True)
    b.cylinder((0.0, pit_y, -6.5), 0.30, 22.0, "mn3_plasma_core", segs=18, bucket="raw", r_top=0.38, cap_ends=True)
    # Glowing plasma containment energy rings pulsing subtly around the beam above the collar
    for pz_r in (1.2, 2.8):
        b.ring((0.0, pit_y, pz_r), 1.65, 1.38, 0.10, "mn3_plasma_cyan", segs=24, bucket="raw")

    # 6. ELEVATED CANTILEVERED SECOND-TIER WALKABLE CATWALKS (Z = 6.2m) ALONG BOTH CAVERN WALLS!
    for sx in (-1.0, 1.0):
        cx = sx * 10.4
        b.box((cx, 0.0, 6.2), (2.4, 40.0, 0.14), "mk_grate", bucket="fine")
        b.box((cx - sx * 1.18, 0.0, 6.28), (0.18, 40.0, 0.34), "mn3_hazard_yellow", bucket="mech")
        b.tube((cx - sx * 1.18, -20.0, 7.38), (cx - sx * 1.18, +20.0, 7.38), 0.048, "mn3_hazard_yellow", segs=8, bucket="smooth")
        b.tube((cx - sx * 1.18, -20.0, 6.82), (cx - sx * 1.18, +20.0, 6.82), 0.036, "mn3_steel_weathered", segs=8, bucket="smooth")
        for py in range(-18, 19, 4):
            b.tube((cx - sx * 1.18, py, 6.2), (cx - sx * 1.18, py, 7.40), 0.044, "mn3_gunmetal_forged", segs=8, bucket="smooth")
            b.beam((sx * 12.6, py, 4.4), (cx - sx * 1.0, py, 6.1), 0.24, 0.28, "mn3_gunmetal_forged", bucket="struct")

    # 7. Embedded `industrial_heavy` Subterranean Cavern Hardware (Stairs, Gantry Hoist, Hazard Airlock)!
    b.include_part(mk.build_mk_gantry_trolley_hoist, loc=(0.0, pit_y, 14.8), scale=1.40)
    b.include_part(mk.build_mk_stair_flight_4m, loc=(+8.6, -10.2, 0.0), scale=(1.05, 1.25, 1.48))
    b.include_part(mkv.build_bulkhead_industrial_heavy, loc=(-12.4, -4.0, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=1.18)
    # Crisp unobstructed Deep-Core Bore gantry sign mounted cleanly on the overhead crane girder fascia!
    b.atlas_quad((-6.2, pit_y - 3.04, 15.65), 4.6, 1.35, atlas="signage", region="deep_core_bore", facing="-Y")
    b.atlas_quad((+6.2, pit_y - 3.04, 15.65), 4.6, 1.35, atlas="signage", region="danger_high_voltage", facing="-Y")

    # Wave 6F Tier-3 Deep-Core Subterranean Cavern Slurry Manifolds, Tie-Downs, Gussets & Warning Beacons
    # (Main floor approach, stairs, Z=6.2m catwalks & bore-shaft sightline kept 100% OPEN!)
    a = t3.Tier3Adapter(b, palette=_MN3_T3_PALETTE)
    for sx in (-1.0, 1.0):
        # Flush deck tie-down D-rings along outer cavern apron edges
        for dy in (-16.0, -8.0, +14.0):
            t3.add_tie_down_d_ring_recess(
                a, center=(sx * 9.2, dy, 0.02), size=0.58, depth=0.06, ring_r=0.15,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            )
        # Under-catwalk structural gussets & perimeter slurry pipe elbows + rotary shutoff valves
        for gy in (-12.0, 0.0, +12.0):
            t3.add_gusset_bracket_rib(
                a, center=(sx * 11.4, gy, 5.4), length=1.35, height=1.10, thick=0.10, flange_w=0.28,
                lightening_holes=2, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sx * 12.0, -14.0, 9.8), pipe_r=0.34, bend_r=0.72, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
            pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(sx * 11.8, -11.5, 7.6), radius=0.34, spokes=5, stem_h=0.28,
            rot=(0.0, -sx * math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx * 11.8, +4.0, 2.4), width=1.6, height=1.2, thick=0.08,
            cols=3, rows=2, bolt_r=0.04, rot=(0.0, -sx * math.pi * 0.5, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(sx * 6.5, pit_y - 6.5, 1.85), radius=0.18, height=0.34,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    t3.add_grated_trench_frame(
        a, center=(0.0, -16.5, 0.01), length=12.0, width=0.58, depth=0.08, bar_pitch=0.16,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-11.6, -16.0, 1.8), width=0.76, height=0.60, depth=0.12, cols=4, rows=2,
        rot=(0.0, 0.0, math.pi * 0.5), panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome",
        guard_mat="accent_red", led_mat="emi_amber",
    )
    t3.add_braided_hose_loom(
        a, p0=(-11.4, pit_y - 2.0, 14.2), p1=(-4.0, pit_y - 2.2, 13.6),
        p2=(+4.0, pit_y - 2.2, 13.6), p3=(+11.4, pit_y - 2.0, 14.2),
        radius=0.14, strands=3, n_clamps=5, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
    )


# ===========================================================================
# MODULE 9: `mn3_bore_control_overlook_20m`
# Cantilevered 20m x 12m x 6m Armored Subterranean Bore Operations Bridge!
# ===========================================================================
def build_mn3_bore_control_overlook_20m(b: MineBuilder) -> None:
    # Watertight navigable control room: X in [-10, +10], Y in [-6, +6], Z in [0, 6.0m]!
    # Projects outward along +Y with dramatic canted panoramic glass + lower downward-viewing chin glass!
    # 1. Floor Deck + Grated Cable Trenches + Raised Rear Operations Dais
    b.box((0.0, 0.0, -0.35), (20.8, 13.4, 0.70), "mk_ceramic_tile", bucket="struct")
    # Heavy under-bridge cantilevered armored structural keel (visible from cavern below)
    b.tapered_prism(_chamfer_rect(8.6, 5.2, 1.8), _chamfer_rect(10.2, 6.6, 2.2), -2.6, -0.65,
                    mat="mn3_gunmetal_forged", bucket="monolith")
    for gx in (-5.4, +5.4):
        b.perforated_grate((gx, 0.6, 0.02), 1.15, 8.6, thick=0.05, cell_x=0.18, cell_y=0.16, bar_t=0.022,
                           mat="mk_grate", frame_mat="mn3_gunmetal_forged")
    # Crisp 3D recessed deck expansion seam trim grid across the bridge floor (ZERO flat bare floor!)
    for fx_s in (-8.2, -2.6, +2.6, +8.2):
        b.box((fx_s, 0.2, 0.012), (0.08, 11.2, 0.024), "mk_steel_dark", bucket="raw")
    for fy_s in (-3.6, -0.8, +2.0, +4.4):
        b.box((0.0, fy_s, 0.012), (19.0, 0.08, 0.024), "mk_steel_dark", bucket="raw")
    # Stepped rear dais (Y = -4.2..-1.4m so front operator chairs at Y >= 1.2m NEVER clip!)
    b.tapered_prism(_chamfer_rect(3.6, 1.4, 0.45), _chamfer_rect(3.3, 1.25, 0.40), 0.0, 0.22,
                    mat="mn3_gunmetal_forged", bucket="struct", center=(0.0, -2.8, 0.0))
    b.box((0.0, -1.36, 0.08), (5.6, 0.08, 0.06), "mk_emissive_cyan", bucket="raw")

    # 2. Sealed Armored Side Walls, Rear Concrete Bulkhead & Coffered Steel I-Beam Ceiling (Z = 5.6..6.4m)!
    b.box((0.0, 0.2, 6.15), (21.0, 14.2, 0.75), "mn3_gunmetal_forged", bucket="monolith")
    b.box((0.0, -6.2, 3.0), (20.8, 0.70, 6.4), "mn3_concrete_bastion", bucket="monolith")
    for sx in (-1.0, 1.0):
        b.box((sx * 10.2, 0.0, 3.0), (0.70, 13.4, 6.4), "mn3_concrete_bastion", bucket="monolith")
        # Heavy angled structural corner haunch piers framing the panoramic cavern drop-off!
        b.beam((sx * 9.8, 5.2, 0.0), (sx * 9.8, 6.65, 5.9), 0.85, 0.95, "mn3_gunmetal_forged", bucket="monolith")

    # Coffered ceiling I-beams + overhead mining coolant pipes + recessed warm ceiling strips
    for rx in (-7.5, -3.75, 0.0, 3.75, 7.5):
        b.ibeam((rx, -5.8, 5.56), (rx, +6.3, 5.56), 0.54, 0.40, 0.08, 0.09, mat="mn3_gunmetal_forged", bucket="struct", roll_deg=90.0)
    for ry in (-3.2, 0.2, 3.5):
        b.ibeam((-9.6, ry, 5.52), (+9.6, ry, 5.52), 0.46, 0.34, 0.07, 0.08, mat="mn3_steel_weathered", bucket="struct")
        b.box((0.0, ry + 1.35, 5.72), (15.6, 0.34, 0.08), "mk_emissive_warm", bucket="raw")
    b.tube((-9.4, -4.4, 4.98), (+9.4, -4.4, 4.98), 0.16, "mn3_mining_ochre", segs=14, bucket="smooth")
    b.tube((-9.4, -3.95, 4.98), (+9.4, -3.95, 4.98), 0.12, "mn3_corrugated_rust", segs=14, bucket="smooth")

    # 3. DRAMATIC OUTWARD-CANTED (16 DEG) PANORAMIC WINDOW + LOWER DOWNWARD-VIEW CHIN GLASS!
    # Low beveled protective kick-rail (Z = 0..0.38m) + angled downward-viewing floor-chin glass (Z = 0.38..1.02m)
    # so the camera can see straight down onto the glowing plasma-bore shaft & catwalks below!
    b.chamfer_box((0.0, 5.35, 0.19), (19.6, 0.65, 0.38), cut=0.08, mat="mn3_gunmetal_forged", bucket="struct")
    b.box((0.0, 5.02, 0.34), (18.4, 0.06, 0.06), "mk_emissive_amber", bucket="raw")
    # Slender horizontal transom bar at Z = 1.05m & upper brow header at Z = 5.15..6.0m
    b.chamfer_box((0.0, 5.58, 1.02), (19.6, 0.28, 0.16), cut=0.04, mat="mn3_gunmetal_forged", bucket="struct")
    b.chamfer_box((0.0, 6.68, 5.52), (20.2, 1.15, 0.96), cut=0.16, mat="mn3_gunmetal_forged", bucket="monolith")
    # 5 slender outward-canted structural mullions framing 4 wide open panoramic observation bays (ZERO translucent glass!)
    for mx in (-9.6, -4.8, 0.0, 4.8, 9.6):
        b.beam((mx, 5.38, 0.34), (mx, 5.58, 1.02), 0.24, 0.34, "mn3_gunmetal_forged", bucket="struct")
        b.beam((mx, 5.58, 1.02), (mx, 6.64, 5.15), 0.28, 0.42, "mn3_gunmetal_forged", bucket="struct")
    # Opaque beveled lower chin blast-shield spandrel & recessed mullions (ZERO translucent glass!)
    b.chamfer_box((0.0, 5.46, 0.68), (19.0, 0.14, 0.62), cut=0.04, mat="mn3_obsidian_glaze", bucket="struct", rot=(math.radians(-16.0), 0.0, 0.0))
    for mx_s in (-7.2, -2.4, +2.4, +7.2):
        b.beam((mx_s, 5.56, 1.02), (mx_s, 6.62, 5.15), 0.10, 0.14, "mn3_steel_weathered", bucket="mech")

    # 4. Crisp Wall-Mounted Deep-Core Bore Telemetry Board (`MIN-04`, `PWR-07`, `ENG-02`) on Left Wall!
    b.push_xform(Matrix.Translation(Vector((-9.72, 1.5, 2.55))) @ Matrix.Rotation(math.radians(90.0), 4, "Z"))
    b.chamfer_box((0.0, 0.12, 0.0), (5.2, 0.24, 1.85), cut=0.12, mat="mn3_gunmetal_forged", bucket="struct", axis="Y")
    b.atlas_quad((-1.58, -0.02, 0.0), 1.48, 1.44, atlas="ui", region="deep_core_bore", facing="-Y")
    b.atlas_quad(( 0.00, -0.02, 0.0), 1.48, 1.44, atlas="ui", region="reactor_core",   facing="-Y")
    b.atlas_quad((+1.58, -0.02, 0.0), 1.48, 1.44, atlas="ui", region="hull_diag",      facing="-Y")
    b.box((0.0, -0.01, 0.96), (5.0, 0.08, 0.08), "mk_emissive_cyan", bucket="raw")
    b.pop_xform()

    # Right wall signage + embedded `industrial_heavy` Control Deck Hardware!
    b.atlas_quad((9.76, 1.8, 4.05), 3.6, 1.15, atlas="signage", region="deep_core_bore", facing="-X")
    b.include_part(mkv.build_bulkhead_industrial_heavy, loc=(9.65, -2.4, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=1.0)
    b.include_part(mk.build_mk_int_pipe_chase_bay, loc=(-6.8, -5.55, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=1.05)
    b.include_part(mk.build_mk_switchgear_box, loc=(6.8, -5.55, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=1.05)

    # Wave 6F Tier-3 Bore Control Overlook Perimeter Switchgear, MFD Bezels, Ceiling Manifolds & Gussets
    # (Walkable control deck interior X=-8.2..+8.2, Y=-4.5..+4.2, Z=0..3.0m kept 100% OPEN!)
    a = t3.Tier3Adapter(b, palette=_MN3_T3_PALETTE)
    for sx in (-1.0, 1.0):
        t3.add_industrial_toggle_breaker_panel(
            a, center=(sx * 9.75, -4.4, 1.55), width=0.72, height=0.56, depth=0.10, cols=5, rows=2,
            rot=(0.0, 0.0, -sx * math.pi * 0.5), panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome",
            guard_mat="accent_red", led_mat="emi_amber",
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx * 9.75, 4.0, 2.2), width=1.2, height=0.95, thick=0.06,
            cols=3, rows=2, bolt_r=0.03, rot=(0.0, -sx * math.pi * 0.5, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_gusset_bracket_rib(
            a, center=(sx * 9.4, 4.9, 5.15), length=0.95, height=0.80, thick=0.08, flange_w=0.22,
            lightening_holes=2, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sx * 8.6, -4.4, 4.92), pipe_r=0.16, bend_r=0.36, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
            pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(sx * 8.8, -5.65, 2.4), radius=0.24, spokes=5, stem_h=0.20,
            rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(sx * 9.3, 6.2, 5.72), radius=0.16, height=0.28,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    for mx_d in (-2.4, +2.4):
        t3.add_recessed_mfd_bezel_screen(
            a, center=(mx_d, -5.78, 1.95), width=1.35, height=0.88, depth=0.12,
            tile="deep_core_bore" if mx_d < 0 else "reactor_core", hood_depth=0.06,
            rot=(0.0, 0.0, math.pi), bezel_mat="gunmetal", recess_mat="dark",
            key_mat="ceramic", led_mat="emi_cyan",
        )
    t3.add_grated_trench_frame(
        a, center=(0.0, -0.8, 0.01), length=11.0, width=0.48, depth=0.06, bar_pitch=0.14,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )


# ===========================================================================
# MODULE 10: `mn3_mine_portal_tunnel_mouth_24m`
# Monumental 24m-wide battered concrete subterranean haulage tunnel portal!
# ===========================================================================
def build_mn3_mine_portal_tunnel_mouth_24m(b: MineBuilder) -> None:
    # Width X = -12..+12m (24m!), wing walls to +-16m, tunnel drives deep +Y = 0..+18m into cliff!
    # Clear arched haulage opening: 13.0m wide x 10.5m tall! Grounding skirt Z = -6..0m!
    # 1. Colossal Battered Concrete Portal Headwall Piers & Angled Cliff-Biting Retaining Wing Walls!
    for sx in (-1.0, 1.0):
        # Massive battered concrete portal jamb bastion (X = +-6.5..+-12.5, Y = -4.5..+2.5, Z = -6..+17.5m)
        w0 = [(sx * 6.5, -4.6), (sx * 13.5, -2.8), (sx * 13.5, 4.5), (sx * 6.5, 4.5)]
        w1 = [(sx * 6.5, -2.6), (sx * 11.8, -1.2), (sx * 11.8, 4.5), (sx * 6.5, 4.5)]
        if sx < 0:
            w0, w1 = list(reversed(w0)), list(reversed(w1))
        b.tapered_prism(w0, w1, -6.0, 17.6, mat="mn3_concrete_bastion", bucket="mega")
        # Angled cliff-biting concrete wing wall extending outward to X = +-16.5m!
        wing_p = [(sx * 11.5, -1.8), (sx * 16.5, 1.8), (sx * 16.5, 5.5), (sx * 11.5, 4.5)]
        if sx < 0:
            wing_p = list(reversed(wing_p))
        b.tapered_prism(wing_p, [(x * 0.98, y + 0.8) for x, y in wing_p], -6.0, 12.8,
                        mat="mn3_concrete_bastion", bucket="mega")
        # Crisp 3D concrete expansion-joint steel bands on the massive portal bastions!
        for bz in (2.0, 7.5, 13.0):
            b.box((sx * 9.8, -3.5 + (bz + 6.0) * 0.08, bz), (6.2, 0.45, 0.55), "mn3_steel_weathered", bucket="struct")
        # Giant yellow/black hazard portal jamb crash bumpers!
        b.hazard_bumper((sx * 6.45, -4.3, 0.4), (sx * 6.45, -4.3, 9.6), radius=0.28, segments=11)

    # 2. Overhanging Beveled Concrete & Gunmetal Portal Brow Lintel + Hazard Gantry Sign Bridge!
    lintel_prof = [
        (-13.2, 10.6), (-6.8, 10.6), (-5.2, 11.8), (+5.2, 11.8), (+6.8, 10.6), (+13.2, 10.6),
        (+12.2, 18.2), (-12.2, 18.2),
    ]
    b.extrude_poly(lintel_prof, 8.6, axis="Y", center=(0.0, 0.2, 0.0), mat="mn3_concrete_bastion", bucket="mega")
    # Protruding armored gunmetal blast hood & hazard gantry bridge across the tunnel mouth!
    b.chamfer_box((0.0, -4.5, 13.6), (18.6, 3.6, 4.2), cut=0.65, mat="mn3_gunmetal_forged", bucket="monolith")
    b.chamfer_box((0.0, -5.2, 16.2), (16.4, 2.2, 1.4), cut=0.28, mat="mn3_mining_ochre", bucket="struct")
    b.atlas_quad((0.0, -6.34, 13.6), 10.6, 3.1, atlas="signage", region="deep_core_bore", facing="-Y")
    # Red/amber/cyan portal haulage traffic status light bars
    b.box((0.0, -6.36, 11.75), (12.4, 0.24, 0.34), "mk_emissive_amber", bucket="raw")
    for sx in (-7.8, +7.8):
        b.box((sx, -6.36, 13.6), (0.85, 0.28, 2.2), "mk_emissive_cyan", bucket="raw")

    # 3. Giant Split Armored Ribbed Hydraulic Blast Shutters (Partially Raised to Reveal Warm Tunnel!)
    # Upper blast shutter leaf tucked partly open (Z = 8.4..11.4m) + twin hydraulic actuator rams!
    b.chamfer_box((0.0, -2.8, 9.85), (13.4, 1.25, 3.1), cut=0.24, mat="mn3_mining_ochre", bucket="monolith")
    for sx in (-4.8, -1.6, +1.6, +4.8):
        b.box((sx, -3.48, 9.85), (0.58, 0.35, 2.85), "mn3_gunmetal_forged", bucket="struct")
    b.hazard_bumper((-6.2, -3.55, 8.45), (+6.2, -3.55, 8.45), radius=0.16, segments=13)
    for sx in (-5.6, +5.6):
        b.tube((sx, -3.6, 10.8), (sx, -3.6, 15.2), 0.28, "mn3_gunmetal_forged", segs=14, bucket="smooth")
        b.tube((sx, -3.6, 9.2), (sx, -3.6, 12.2), 0.16, "mk_chrome", segs=12, bucket="smooth")

    # 4. Deep 18m Vaulted Interior Subterranean Haulage Tunnel w/ 4 Steel Arch Ribs & Warm Interior Lighting!
    # Concrete haulage floor slab + recessed central rail/grate trough driving into Y = +18m!
    b.box((0.0, 7.0, -0.45), (16.0, 23.0, 0.90), "mn3_asphalt_apron", bucket="monolith")
    b.perforated_grate((0.0, 7.0, 0.02), 2.4, 21.0, thick=0.05, cell_x=0.22, cell_y=0.20, bar_t=0.025,
                       mat="mk_grate", frame_mat="mn3_gunmetal_forged")
    # Vaulted dark concrete/basalt interior tunnel barrel (Y = +1.5..+18.5m) + dark rear closure
    tun_outer = [(-8.2, -0.5), (-8.2, 8.2), (-5.2, 12.4), (+5.2, 12.4), (+8.2, 8.2), (+8.2, -0.5)]
    for i in range(len(tun_outer) - 1):
        x0, z0 = tun_outer[i]
        x1, z1 = tun_outer[i + 1]
        b.beam((x0, 10.0, z0), (x1, 10.0, z1), 1.4, 17.5, "mn3_concrete_bastion", bucket="monolith")
    # Track M3: Excavated basalt rear bulkhead at Y = +18.2m with an OPEN 6.8m x 4.0m armored
    # subsurface drift portal (`X:-3.4..+3.4, Z:0..4.0`) docking 0.000m flush to `oii_cargo_loading_dock_12m`!
    for sx in (-1.0, 1.0):
        b.box((sx * 5.8, 18.2, 6.2), (4.8, 1.2, 13.0), "mn3_basalt_rock", bucket="rock")
        b.chamfer_box((sx * 3.65, 17.9, 2.05), (0.65, 1.65, 4.1), cut=0.10, mat="mn3_gunmetal_forged", bucket="struct")
        b.hazard_bumper((sx * 3.35, 17.05, 0.35), (sx * 3.35, 17.05, 3.75), radius=0.16, segments=9)
    b.box((0.0, 18.2, 8.35), (7.6, 1.2, 8.7), "mn3_basalt_rock", bucket="rock")
    b.chamfer_box((0.0, 17.9, 4.25), (8.2, 1.75, 0.65), cut=0.12, mat="mn3_mining_ochre", bucket="struct")
    b.box((0.0, 17.00, 3.92), (6.6, 0.16, 0.18), "mk_emissive_amber", bucket="raw")

    # 4 Heavy Bolted Steel Interior Tunnel Arch Ribs + Warm Sodium Ceiling Light Troughs + Side Pipes!
    for ry in (1.0, 6.0, 11.0, 16.0):
        for sx in (-1.0, 1.0):
            b.beam((sx * 6.6, ry, 0.0), (sx * 6.6, ry, 8.0), 0.72, 0.85, "mn3_gunmetal_forged", bucket="struct")
            b.beam((sx * 6.6, ry, 8.0), (sx * 4.4, ry, 10.8), 0.72, 0.85, "mn3_gunmetal_forged", bucket="struct")
        b.beam((-4.4, ry, 10.8), (+4.4, ry, 10.8), 0.78, 0.85, "mn3_mining_ochre", bucket="struct")
        b.box((0.0, ry, 10.35), (6.4, 0.55, 0.22), "mk_emissive_warm", bucket="raw")
        for sx in (-6.25, +6.25):
            b.box((sx, ry, 4.6), (0.22, 0.45, 2.2), "mk_emissive_amber", bucket="raw")
    for sx in (-1.0, 1.0):
        b.tube((sx * 6.2, -2.0, 6.4), (sx * 6.2, +17.5, 6.4), 0.36, "mn3_corrugated_rust", segs=14, bucket="smooth")
        b.tube((sx * 6.2, -2.0, 7.3), (sx * 6.2, +17.5, 7.3), 0.28, "mn3_mining_ochre", segs=12, bucket="smooth")

    # 5. Concentrated `industrial_heavy` Portal Hardware!
    b.include_part(mkv.build_floodlight_industrial_heavy, loc=(-8.8, -4.6, 11.6), rot_deg=(0.0, 0.0, 18.0), scale=1.35)
    b.include_part(mkv.build_floodlight_industrial_heavy, loc=(+8.8, -4.6, 11.6), rot_deg=(0.0, 0.0, -18.0), scale=1.35)
    b.include_part(mkv.build_truss_industrial_heavy, loc=(0.0, -5.8, 17.6), scale=(3.4, 1.0, 1.15))
    b.include_part(mk.build_mk_switchgear_box, loc=(+9.6, -4.4, 0.0), scale=1.30)
    b.include_part(mk.build_mk_pipe_bundle_4m, loc=(-9.8, -4.2, 2.8), scale=1.35)

    # Wave 6F Tier-3 Mine Portal Tunnel Mouth Rock-Anchors, Hydraulic Shutter Rams, Slurry Valves & Threshold Grate
    # (13.0m x 10.5m front haulage mouth X=-6.0..+6.0, Z=0.05..8.0m AND 6.8m x 4.0m rear drift portal 100% OPEN!)
    a = t3.Tier3Adapter(b, palette=_MN3_T3_PALETTE)
    for sx in (-1.0, 1.0):
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx * 9.8, -3.7, 4.8), width=2.2, height=1.6, thick=0.10,
            cols=3, rows=2, bolt_r=0.048, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_corrugated_ribbed_sheet_panel(
            a, center=(sx * 9.6, -3.4, 9.8), width=3.8, height=2.6, depth=0.14, ribs=9,
            rot=(0.0, 0.0, 0.0), sheet_mat="copper", frame_mat="gunmetal", rivet_mat="chrome",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sx * 7.2, -3.2, 6.4), pipe_r=0.30, bend_r=0.66, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
            pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(sx * 7.6, -3.9, 2.2), radius=0.34, spokes=5, stem_h=0.28,
            rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_gusset_bracket_rib(
            a, center=(sx * 7.4, -3.6, 11.4), length=1.65, height=1.35, thick=0.14, flange_w=0.34,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_telescoping_hydraulic_piston(
            a, p0=(sx * 4.4, -3.8, 10.6), p1=(sx * 4.4, -3.8, 14.8),
            barrel_r=0.22, extend_frac=0.42, stages=2,
            barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome", seal_mat="rubber",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(sx * 7.8, -5.6, 17.1), radius=0.24, height=0.44,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-8.6, -4.1, 2.0), width=0.80, height=0.62, depth=0.12, cols=4, rows=2,
        rot=(0.0, 0.0, 0.0), panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome",
        guard_mat="accent_red", led_mat="emi_amber",
    )
    t3.add_grated_trench_frame(
        a, center=(0.0, -3.8, 0.01), length=11.6, width=0.56, depth=0.08, bar_pitch=0.16,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )


# ===========================================================================
# COMPLETE 10-MODULE DEEP-CORE MEGA-MINE V3 REGISTRY
# ===========================================================================
MN3_CATALOG: list[dict[str, Any]] = [
    {"id": "mn3_excavator_bore_bridge_84m",    "builder": build_mn3_excavator_bore_bridge_84m,    "desc": "Unified 84m-span x 36m-tall Cantilevered Plasma-Bore Excavator Bridge w/ emitter column & abutment piers"},
    {"id": "mn3_ore_crusher_monolith_52m",     "builder": build_mn3_ore_crusher_monolith_52m,     "desc": "Brutalist 52m-tall stepped primary ore-crusher & magnetic separator bastion w/ glowing jaw throat"},
    {"id": "mn3_inclined_skip_hoist_64m",      "builder": build_mn3_inclined_skip_hoist_64m,      "desc": "64m-long 38-deg inclined ore-skip rail viaduct plunging down quarry cliffside w/ wheeled skip car"},
    {"id": "mn3_quarry_cantilever_pad_32m",    "builder": build_mn3_quarry_cantilever_pad_32m,    "desc": "32m cantilevered cliff-edge freighter loading pad (PAD 01, ZERO H) w/ piers, haunches & crane boom"},
    {"id": "mn3_ventilation_exhaust_stack_40m","builder": build_mn3_ventilation_exhaust_stack_40m,"desc": "40m armored subterranean air-scrubber & twin 14-blade recessed turbine intake monolith"},
    {"id": "mn3_mineral_silo_battery_28m",     "builder": build_mn3_mineral_silo_battery_28m,     "desc": "Unified monolithic triple-bay armored crushed-ore storage silo battery & haulage underpass"},
    {"id": "mn3_cavern_rock_arch_rib_28m",     "builder": build_mn3_cavern_rock_arch_rib_28m,     "desc": "28m-span x 22m-tall subterranean bolted steel-and-concrete arch rib w/ hydraulic jacks & monorail"},
    {"id": "mn3_subterranean_bore_cavern_48m", "builder": build_mn3_subterranean_bore_cavern_48m, "desc": "Soaring 48m x 30m x 24m navigable Deep-Core Plasma-Bore Cavern w/ basalt walls, crystal veins & 5 ribs"},
    {"id": "mn3_bore_control_overlook_20m",    "builder": build_mn3_bore_control_overlook_20m,    "desc": "Cantilevered 20m x 12m x 6m Subterranean Bore Operations Bridge w/ canted panoramic & chin glass"},
    {"id": "mn3_mine_portal_tunnel_mouth_24m", "builder": build_mn3_mine_portal_tunnel_mouth_24m, "desc": "24m-wide battered concrete subterranean haulage tunnel portal w/ blast shutters & 18m lit throat"},
]
MN3_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in MN3_CATALOG}


def build_mine_v3_kit_cache(
    theme_mats: dict[str, bpy.types.Material] | None = None,
    *,
    export_dir: str | None = None,
    part_ids: list[str] | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, Any]]:
    """Builds, caches, and optionally exports Mine v3 monumental & cavern modules (+ manifest)."""
    mats = theme_mats if theme_mats is not None else build_mine_v3_materials("megamine")
    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    wanted = set(part_ids) if part_ids else None
    specs = [s for s in MN3_CATALOG if wanted is None or s["id"] in wanted]
    for idx, spec in enumerate(specs, 1):
        pid = spec["id"]
        t0 = time.time()
        mb = MineBuilder(pid)
        spec["builder"](mb)
        mesh = mb.finish(mats)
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
            dt = time.time() - t0
            print(
                f"[mine_v3_kit] ({idx:02d}/{len(MN3_CATALOG):02d}) {pid:36s} | "
                f"{tris:7,d} tris | {size[0]:6.1f}x{size[1]:6.1f}x{size[2]:6.1f}m ({dt:.2f}s)",
                flush=True,
            )

    manifest = {
        "library": "SpaceGame_Mine_V3_DeepCoreKit",
        "version": "3.0",
        "module_count": len(manifest_parts),
        "total_unique_tris": total_tris,
        "avg_tris_per_module": round(total_tris / max(1, len(manifest_parts)), 1),
        "modules": manifest_parts,
    }

    if export_dir:
        mpath = os.path.join(export_dir, "mine_v3_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[mine_v3_kit] Manifest written: {mpath} "
                f"({len(manifest_parts)} modules, {total_tris:,d} total unique tris)",
                flush=True,
            )

    return cache, manifest


def build_industrial_heavy_variants_cache(
    mats: dict[str, bpy.types.Material],
    *,
    verbose: bool = True,
) -> dict[str, bpy.types.Mesh]:
    """Builds ONLY the 8 `industrial_heavy` `micro_kit_variants` Mesh datablocks using MineBuilder
    (guarantees 100% solid donor geometry with safe BMVert-keyed include_part!)."""
    cache: dict[str, bpy.types.Mesh] = {}
    specs = [s for s in mkv.VARIANT_CATALOG if s["culture"] == "industrial_heavy"]
    for spec in specs:
        vid = spec["id"]
        vb = MineBuilder(vid)
        spec["builder"](vb)
        mesh = vb.finish(mats)
        cache[vid] = mesh
        if verbose:
            tris = mk._mesh_tri_count(mesh)
            print(f"[mine_v3_kit] Variant {vid:44s} | {tris:6,d} tris", flush=True)
    return cache


def main() -> None:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_mine_v3_materials("megamine")
    _, manifest = build_mine_v3_kit_cache(mats, export_dir=MN3_OUT_DIR, verbose=True)
    print(
        f"[mine_v3_kit] DONE in {time.time() - t0:.2f}s | "
        f"{manifest['module_count']} GLBs | {manifest['total_unique_tris']:,d} unique tris",
        flush=True,
    )


if __name__ == "__main__":
    main()
