"""SpaceGame Orbital Station, Spaceport Hub & Capital Drydock v3 (`orbital_v3_kit.py`).

Flagship Unified Sculptural Aerospace Carapace Kit (Star Citizen Port Tressler /
Seraphim Station x 2001: A Space Odyssey x The Expanse):
  - ONE Unified Aerospace Architectural Language:
      Crisp matte pearl-white composite outer hulls (`interior_plaster`), cool brushed
      titanium structural ribs (`brushed_titanium`), dark forged-gunmetal radiator &
      mechanical trenches, crinkled gold MLI thermal foil, dark panoramic observation
      glass, and razor-sharp cyan/amber/red docking & containment lighting.
      ZERO `dark_metal` (diamond-plate tread) anywhere! ZERO helicopter 'H' pads!
  - 80/20 Monumental Planes vs. Concentrated Mechanical & Interior Detail:
      80% sweeping unbroken chamfered orbital carapaces (440m habitat centrifuge ring,
      120m axial command monolith, 110m open-frame Capital Drydock cradle, 140m
      solar-thermal radiator wings, 80m cantilevered docking piers) paired with 20%
      concentrated hard-surface detail at docking collars, truss ribs, drydock clamps,
      reactor manifolds, and navigable interiors.
  - Multi-Scale Orbital Tier:
      Scales seamlessly from a Colossal 600m Core-World Orbital Hub & Capital Drydock
      down to a Compact ~95m Frontier Orbital Relay & Fuel Waystation.

Exports 12 sculpted aerospace `.glb` modules (~450k-650k unique tris) +
`orbital_v3_manifest.json` into `SourceAssets/generated/loc_kit/orbital_v3/`.

NEVER run locally on Mac — ALWAYS run on the live NVIDIA L4 GPU via `Tools/cloud_gpu.py`!
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from typing import Any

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

ORB3_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "orbital_v3")

_ORB3_T3_BUCKET_MAP: dict[str, str] = {
    "heavy": "shell",
    "plate": "shell",
    "mech": "frame",
    "fine": "detail",
    "smooth": "smooth",
    "raw": "raw",
}

_ORB3_T3_PALETTE: dict[str, str] = {
    "hull": "orb3_pearl_hull",
    "gunmetal": "orb3_gunmetal",
    "frame": "orb3_titanium",
    "dark": "orb3_slate_deck",
    "chrome": "orb3_titanium",
    "brass": "orb3_gold_foil",
    "copper": "orb3_gold_foil",
    "rubber": "orb3_slate_deck",
    "fabric": "orb3_slate_deck",
    "wood": "orb3_ceramic_warm",
    "concrete": "orb3_slate_deck",
    "grate": "orb3_gunmetal",
    "ceramic": "orb3_ceramic_warm",
    "accent": "orb3_accent_orange",
    "accent_red": "orb3_accent_orange",
    "accent_blue": "orb3_accent_blue",
    "hazard": "orb3_accent_orange",
    "emi_cyan": "orb3_emi_cyan",
    "emi_amber": "orb3_emi_amber",
    "emi_warm": "orb3_emi_warm",
    "emi_red": "orb3_emi_red",
    "emi_green": "orb3_emi_cyan",
    "ui_screen": "orb3_ui_screen",
    "signage": "orb3_signage_plate",
}

# ---------------------------------------------------------------------------
# Hard-Surface Aerospace Bevel Buckets & Canonical Material Slots
# ---------------------------------------------------------------------------
# (bevel_width_m, segments, sharp_angle_deg)
ORB3_BUCKETS: dict[str, tuple[float, int, float]] = {
    "mega":   (0.32, 3, 26.0),  # Colossal outer hull carapaces, drydock arches, monolith shells
    "shell":  (0.14, 3, 25.0),  # Mid-scale fairings, docking piers, interior arch ribs, collars
    "frame":  (0.055, 2, 26.0), # Structural girders, window mullions, clamp yokes, handrails
    "detail": (0.020, 2, 30.0), # Radiator fins, louvers, actuators, bolts, antennas, consoles
    "smooth": (0.0,  0, 58.0),  # High-res lofted rings, spheres, parabolic dishes, cylinders
    "raw":    (0.0,  0, 32.0),  # Glass viewports, emissive strips/plasma, pad decks, UV decals
}

ORB3_SLOTS: list[str] = [
    "orb3_pearl_hull",      # Matte off-white/pearl aerospace composite outer hull carapace
    "orb3_ceramic_warm",    # Warm ivory aerospace interior composite arch ribs & ceilings
    "orb3_titanium",        # Cool brushed titanium structural ribs, bulkheads & collars
    "orb3_gunmetal",        # Dark forged-gunmetal mechanical trenches, trusses & radiators
    "orb3_slate_deck",      # Dark polished architectural aerospace deck & terrazzo concourse
    "orb3_gold_foil",       # Crinkled gold MLI thermal foil & brushed champagne-gold inlays
    "orb3_accent_orange",   # Aerospace EVA/docking safety orange-amber hull stripes
    "orb3_accent_blue",     # Aerospace corporate cobalt accent band
    "orb3_solar_cell",      # Iridescent deep-navy photovoltaic array panels
    "orb3_glass_visor",     # Legacy slot alias -> bound to opaque obsidian glaze (ZERO translucent glass!)
    "orb3_glass_clear",     # Legacy slot alias -> bound to opaque obsidian glaze (ZERO translucent glass!)
    "orb3_pad_deck",        # Real asphalt + sci-fi octagonal reticle landing pad (ZERO 'H'!)
    "orb3_emi_cyan",        # Crisp cyan docking & architectural light channels
    "orb3_emi_amber",       # Warm amber docking strobes & guidance rails
    "orb3_emi_radiator",    # Glowing molten-salt cherry-amber thermal radiator fins
    "orb3_emi_warm",        # Warm-white interior concourse cove lighting
    "orb3_emi_red",         # Aviation/orbital anti-collision red beacons
    "orb3_emi_plasma",      # Electric-azure fusion containment core plasma glow
    "orb3_ui_screen",       # Real 2K ui_screens_atlas.png
    "orb3_signage_plate",   # Real 2K scifi_signage_atlas.png
    "orb3_obsidian_glaze",  # 100% Opaque dark mirror-anodized aerospace glaze (ZERO transparency!)
]
ORB3_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(ORB3_SLOTS)}


# ---------------------------------------------------------------------------
# Specialized Aerospace Glass & Unified PBR Material Factory
# (ZERO `dark_metal` diamond-plate anywhere!)
# ---------------------------------------------------------------------------
def _make_clear_orbital_glass(
    name: str,
    tint: tuple[float, float, float] = (0.88, 0.95, 1.00),
    fresnel_blend: float = 0.045,
) -> bpy.types.Material:
    """Ultra-clear anti-reflective orbital observation glass (shadow-ray bypass, zero white glare!)."""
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


def _make_exterior_visor_glass(
    name: str,
    tint: tuple[float, float, float] = (0.03, 0.07, 0.12),
    emit_rgb: tuple[float, float, float] = (0.58, 0.80, 0.96),
    emit_str: float = 1.15,
) -> bpy.types.Material:
    """Dark panoramic orbital exterior viewport glass with subtle warm-cyan interior deck glow."""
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
    bsdf.inputs["Metallic"].default_value = 0.36
    bsdf.inputs["Roughness"].default_value = 0.06
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.65
        bsdf.inputs["Coat Roughness"].default_value = 0.03

    # Subtle internal deck-light variation so panoramic station viewports feel alive without blocky grids!
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n_life = nt.nodes.new("ShaderNodeTexNoise")
    n_life.inputs["Scale"].default_value = 0.14
    n_life.inputs["Detail"].default_value = 4.0
    n_life.inputs["Roughness"].default_value = 0.55
    nt.links.new(geom.outputs["Position"], n_life.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = emit_str * 0.28
    mr.inputs["To Max"].default_value = emit_str * 1.45
    mr.clamp = True
    nt.links.new(n_life.outputs["Fac"], mr.inputs["Value"])

    if bsdf.inputs.get("Emission Color") is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _add_aerospace_panel_seams(
    mat: bpy.types.Material,
    *,
    panel_scale: float = 0.24,
    seam_width: float = 0.032,
    seam_darken: float = 0.62,
    panel_var: float = 0.09,
    seam_bump: float = 0.55,
    rough_var: float = 0.10,
) -> bpy.types.Material:
    """Enhances a real scanned CC0 PBR material with crisp 3D aerospace hull panel seams,
    subtle panel-to-panel tonal & roughness variation, and recessed seam normal grooves —
    guaranteeing ZERO bare/flat clay slabs even on 440m orbital carapaces!
    """
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return mat

    # Object-space coordinates so seams stay crisp and consistent on both macro shells & closeups
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-100, -1100)

    # Brick texture in 2D projections (XY + XZ blended via normal) for clean staggered aerospace hull plates!
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-340, -1260)

    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-120, -1380)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    abs_z = nt.nodes.new("ShaderNodeMath")
    abs_z.operation = "ABSOLUTE"
    abs_z.location = (60, -1380)
    nt.links.new(sep_n.outputs["Z"], abs_z.inputs[0])

    abs_x = nt.nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    abs_x.location = (60, -1520)
    nt.links.new(sep_n.outputs["X"], abs_x.inputs[0])

    # Project Object XYZ into 3 orthogonal brick planes (XY for top/bot, YZ for +-X, XZ for +-Y)
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (80, -1100)
    nt.links.new(tc.outputs["Object"], sep_p.inputs["Vector"])

    def _make_plate_brick(vec_a, vec_b, loc):
        comb = nt.nodes.new("ShaderNodeCombineXYZ")
        comb.location = (loc[0] - 180, loc[1])
        nt.links.new(vec_a, comb.inputs["X"])
        nt.links.new(vec_b, comb.inputs["Y"])
        brk = nt.nodes.new("ShaderNodeTexBrick")
        brk.location = loc
        brk.offset = 0.5
        brk.offset_frequency = 2
        brk.squash = 1.0
        brk.inputs["Color1"].default_value = (1.0 - panel_var, 1.0 - panel_var * 0.95, 1.0 - panel_var * 0.85, 1.0)
        brk.inputs["Color2"].default_value = (1.0 + panel_var * 0.45, 1.0 + panel_var * 0.48, 1.0 + panel_var * 0.52, 1.0)
        brk.inputs["Mortar"].default_value = (seam_darken, seam_darken * 1.02, seam_darken * 1.06, 1.0)
        brk.inputs["Scale"].default_value = panel_scale
        brk.inputs["Mortar Size"].default_value = seam_width
        brk.inputs["Mortar Smooth"].default_value = 0.25
        brk.inputs["Bias"].default_value = 0.0
        brk.inputs["Brick Width"].default_value = 1.65
        brk.inputs["Row Height"].default_value = 0.85
        nt.links.new(comb.outputs["Vector"], brk.inputs["Vector"])
        return brk

    b_xy = _make_plate_brick(sep_p.outputs["X"], sep_p.outputs["Y"], (460, -960))
    b_xz = _make_plate_brick(sep_p.outputs["X"], sep_p.outputs["Z"], (460, -1240))
    b_yz = _make_plate_brick(sep_p.outputs["Y"], sep_p.outputs["Z"], (460, -1520))

    # Triplanar-style crisp blend by dominant normal axis (YZ vs XZ, then XY on top/bottom)
    w_x = nt.nodes.new("ShaderNodeMapRange")
    w_x.location = (240, -1520)
    w_x.clamp = True
    w_x.inputs["From Min"].default_value = 0.45
    w_x.inputs["From Max"].default_value = 0.72
    nt.links.new(abs_x.outputs["Value"], w_x.inputs["Value"])

    w_z = nt.nodes.new("ShaderNodeMapRange")
    w_z.location = (240, -1360)
    w_z.clamp = True
    w_z.inputs["From Min"].default_value = 0.52
    w_z.inputs["From Max"].default_value = 0.78
    nt.links.new(abs_z.outputs["Value"], w_z.inputs["Value"])

    # Blend plate color multipliers
    c_side = pbr._mix_rgba(nt, "MIX", w_x.outputs["Result"], b_xz.outputs["Color"], b_yz.outputs["Color"], loc=(700, -1260), clamp_result=False)
    c_plate = pbr._mix_rgba(nt, "MIX", w_z.outputs["Result"], c_side, b_xy.outputs["Color"], loc=(860, -1160), clamp_result=False)

    # Blend mortar/seam mask (1.0 inside seam groove, 0.0 on plate face)
    f_side = pbr._mix_float(nt, w_x.outputs["Result"], b_xz.outputs["Fac"], b_yz.outputs["Fac"], loc=(700, -1480))
    f_seam = pbr._mix_float(nt, w_z.outputs["Result"], f_side, b_xy.outputs["Fac"], loc=(860, -1440))

    # 1. Multiply Base Color by plate variation + darkened panel seam grooves!
    col_in = bsdf.inputs["Base Color"]
    if col_in.is_linked:
        orig_col = col_in.links[0].from_socket
        new_col = pbr._mix_rgba(nt, "MULTIPLY", 0.92, orig_col, c_plate, loc=(1020, 320), clamp_result=True)
        nt.links.new(new_col, col_in)

    # 2. Modulate Roughness per panel & make seam grooves matte-grimy!
    r_in = bsdf.inputs["Roughness"]
    if r_in.is_linked:
        orig_r = r_in.links[0].from_socket
        plate_r_shift = pbr._map_range(nt, c_plate, 0.88, 1.08, -rough_var, +rough_var, loc=(960, -80))
        r_var = pbr._math(nt, "ADD", orig_r, plate_r_shift, loc=(1100, -80), use_clamp=True)
        r_final = pbr._mix_float(nt, f_seam, r_var, 0.86, loc=(1240, -80))
        nt.links.new(r_final, r_in)

    # 3. Chain crisp recessed hull-plate seam groove bump into BSDF Normal!
    n_in = bsdf.inputs["Normal"]
    inv_seam = pbr._math(nt, "SUBTRACT", 1.0, f_seam, loc=(1020, -1440), use_clamp=True)
    seam_bump_node = nt.nodes.new("ShaderNodeBump")
    seam_bump_node.location = (1180, -1380)
    seam_bump_node.inputs["Strength"].default_value = seam_bump
    seam_bump_node.inputs["Distance"].default_value = 0.035
    nt.links.new(inv_seam, seam_bump_node.inputs["Height"])
    if n_in.is_linked:
        orig_n = n_in.links[0].from_socket
        nt.links.new(orig_n, seam_bump_node.inputs["Normal"])
    nt.links.new(seam_bump_node.outputs["Normal"], n_in)
    return mat


def _make_obsidian_orbital_glaze(
    name: str,
    tint: tuple[float, float, float] = (0.03, 0.06, 0.11),
) -> bpy.types.Material:
    """100% Opaque Nanite-safe dark mirror-anodized aerospace glaze (ZERO transparent BSDF!)."""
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
    bsdf.inputs["Metallic"].default_value = 0.86
    bsdf.inputs["Roughness"].default_value = 0.08
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.72
        bsdf.inputs["Coat Roughness"].default_value = 0.04
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.use_fake_user = True
    return mat


def build_orb3_materials(theme: str = "core_aerospace") -> dict[str, bpy.types.Material]:
    """Builds the cohesive 21-slot Orbital v3 opaque PBR material palette (ZERO translucent glass!).

    Themes:
      - `core_aerospace`: Crisp pearl-white composite + brushed titanium + dark forged gunmetal + gold foil
      - `frontier_relay`: Slightly more weathered utilitarian pearl-grey + safety-orange & gold MLI foil
    """
    is_frontier = (theme == "frontier_relay")
    # Avoid 'ore' substring inside 'core_aerospace' so UE 5.8 MI resolver maps titanium -> MI_PBR_BrushedTitanium!
    pfx = "ORB3_aerospace" if theme == "core_aerospace" else f"ORB3_{theme}"
    wlth = 0.72 if is_frontier else 0.90
    wr = 0.42 if is_frontier else 0.22

    pearl_tint = (0.80, 0.81, 0.82) if is_frontier else (0.91, 0.93, 0.96)
    tit_tint = (0.48, 0.52, 0.57) if is_frontier else (0.58, 0.64, 0.71)
    gun_tint = (0.12, 0.14, 0.17) if is_frontier else (0.15, 0.18, 0.23)

    pearl_mat = _add_aerospace_panel_seams(
        pbr.get_layered_material(
            f"{pfx}_pearl_hull", "interior_plaster",
            tint=pearl_tint, climate="none", climate_amount=0.0,
            wealth=wlth, wear=wr * 0.85, uv_scale=0.38, triplanar=True,
            rough_bias=-0.16, metallic_override=0.14, bump_strength=0.34,
        ),
        panel_scale=0.22, seam_width=0.026, seam_darken=0.58, panel_var=0.085, seam_bump=0.58, rough_var=0.09,
    )
    ceramic_mat = _add_aerospace_panel_seams(
        pbr.get_layered_material(
            f"{pfx}_ceramic_warm", "interior_plaster",
            tint=(0.93, 0.92, 0.89), climate="none", climate_amount=0.0,
            wealth=0.92, wear=0.16, uv_scale=0.52, triplanar=True,
            rough_bias=-0.18, metallic_override=0.08, bump_strength=0.28,
        ),
        panel_scale=0.45, seam_width=0.022, seam_darken=0.68, panel_var=0.06, seam_bump=0.42, rough_var=0.07,
    )
    titanium_mat = _add_aerospace_panel_seams(
        pbr.get_layered_material(
            f"{pfx}_titanium", "brushed_titanium",
            tint=tit_tint, climate="none", climate_amount=0.0,
            wealth=wlth, wear=wr, uv_scale=0.42, triplanar=True,
            rough_bias=-0.06, metallic_override=0.84, bump_strength=0.46,
        ),
        panel_scale=0.30, seam_width=0.028, seam_darken=0.52, panel_var=0.10, seam_bump=0.52, rough_var=0.10,
    )
    gunmetal_mat = _add_aerospace_panel_seams(
        pbr.get_layered_material(
            f"{pfx}_gunmetal", "brushed_titanium",
            tint=gun_tint, climate="none", climate_amount=0.0,
            wealth=wlth * 0.88, wear=wr * 1.10, uv_scale=0.48, triplanar=True,
            rough_bias=0.04, metallic_override=0.88, bump_strength=0.54,
        ),
        panel_scale=0.36, seam_width=0.030, seam_darken=0.48, panel_var=0.10, seam_bump=0.50, rough_var=0.10,
    )
    slate_mat = _add_aerospace_panel_seams(
        pbr.get_layered_material(
            f"{pfx}_slate_deck", "concrete_brutalist",
            tint=(0.15, 0.17, 0.21), climate="none", climate_amount=0.0,
            wealth=0.90, wear=0.22, uv_scale=0.55, triplanar=True,
            rough_bias=-0.22, metallic_override=0.16, bump_strength=0.38,
        ),
        panel_scale=0.55, seam_width=0.020, seam_darken=0.55, panel_var=0.08, seam_bump=0.38, rough_var=0.08,
    )

    mats: dict[str, bpy.types.Material] = {
        "orb3_pearl_hull": pearl_mat,
        "orb3_ceramic_warm": ceramic_mat,
        "orb3_titanium": titanium_mat,
        "orb3_gunmetal": gunmetal_mat,
        "orb3_slate_deck": slate_mat,
        "orb3_gold_foil": pbr.get_layered_material(
            f"{pfx}_gold_foil", "brushed_titanium",
            tint=(0.96, 0.72, 0.22), climate="none", climate_amount=0.0,
            wealth=0.94, wear=0.14, uv_scale=0.85, triplanar=True,
            rough_bias=-0.12, metallic_override=0.97, bump_strength=0.85,
        ),
        "orb3_accent_orange": pbr.get_layered_material(
            f"{pfx}_accent_orange", "painted_steel",
            tint=(0.94, 0.36, 0.08), climate="none", climate_amount=0.0,
            wealth=wlth, wear=wr, uv_scale=0.55, triplanar=True,
            rough_bias=-0.04, metallic_override=0.28, bump_strength=0.42,
        ),
        "orb3_accent_blue": pbr.get_layered_material(
            f"{pfx}_accent_blue", "painted_steel",
            tint=(0.12, 0.36, 0.62), climate="none", climate_amount=0.0,
            wealth=wlth, wear=wr * 0.85, uv_scale=0.55, triplanar=True,
            rough_bias=-0.06, metallic_override=0.34, bump_strength=0.38,
        ),
        "orb3_solar_cell": _add_aerospace_panel_seams(
            pbr.get_layered_material(
                f"{pfx}_solar_cell", "brushed_titanium",
                tint=(0.04, 0.11, 0.28), climate="none", climate_amount=0.0,
                wealth=0.96, wear=0.08, uv_scale=0.65, triplanar=True,
                rough_bias=-0.26, metallic_override=0.76, bump_strength=0.26,
            ),
            panel_scale=1.10, seam_width=0.025, seam_darken=0.38, panel_var=0.07, seam_bump=0.35, rough_var=0.06,
        ),
        "orb3_glass_visor": _make_obsidian_orbital_glaze(
            f"{pfx}_obsidian_glaze", tint=(0.025, 0.06, 0.11),
        ),
        "orb3_glass_clear": _make_obsidian_orbital_glaze(
            f"{pfx}_obsidian_glaze", tint=(0.025, 0.06, 0.11),
        ),
        "orb3_obsidian_glaze": _make_obsidian_orbital_glaze(
            f"{pfx}_obsidian_glaze", tint=(0.025, 0.06, 0.11),
        ),
        "orb3_pad_deck": pbr.make_scifi_pad_material(
            f"{pfx}_pad_deck", climate="none", wealth=0.90 if not is_frontier else 0.66,
        ),
        "orb3_emi_cyan": pbr.get_emissive_material(f"{pfx}_emi_cyan", (0.10, 0.90, 1.00), strength=8.5),
        "orb3_emi_amber": pbr.get_emissive_material(f"{pfx}_emi_amber", (1.00, 0.52, 0.08), strength=9.0),
        "orb3_emi_radiator": pbr.get_emissive_material(f"{pfx}_emi_radiator", (1.00, 0.24, 0.03), strength=8.8),
        "orb3_emi_warm": pbr.get_emissive_material(f"{pfx}_emi_warm", (1.00, 0.93, 0.80), strength=7.2),
        "orb3_emi_red": pbr.get_emissive_material(f"{pfx}_emi_red", (1.00, 0.10, 0.06), strength=14.0),
        "orb3_emi_plasma": pbr.get_emissive_material(f"{pfx}_emi_plasma", (0.22, 0.84, 1.00), strength=16.0),
        "orb3_ui_screen": mk._make_atlas_material(
            f"{pfx}_ui_screen", mk.UI_ATLAS_PATH, emission_strength=4.2, roughness=0.12, base_mult=0.20,
        ),
        "orb3_signage_plate": mk._make_atlas_material(
            f"{pfx}_signage_plate", mk.SIGNAGE_ATLAS_PATH, emission_strength=2.6, roughness=0.24, base_mult=0.45,
        ),
    }
    return mats


# ---------------------------------------------------------------------------
# Sculptural Aerospace CAD Builder (`OrbitalBuilder`)
# ---------------------------------------------------------------------------
def _rot_mat(rot: tuple[float, float, float]) -> Matrix:
    if rot == (0.0, 0.0, 0.0):
        return Matrix.Identity(4)
    return Euler(rot, "XYZ").to_matrix().to_4x4()


def chamfer_rect_pts(sx: float, sy: float, cut: float) -> list[tuple[float, float]]:
    hx, hy = sx * 0.5, sy * 0.5
    c = min(cut, hx * 0.88, hy * 0.88)
    return [
        (-hx + c, -hy), (hx - c, -hy),
        (hx, -hy + c), (hx, hy - c),
        (hx - c, hy), (-hx + c, hy),
        (-hx, hy - c), (-hx, -hy + c),
    ]


def octagon_pts(radius: float, rot_rad: float = math.pi / 8.0) -> list[tuple[float, float]]:
    return [
        (math.cos(rot_rad + 2.0 * math.pi * i / 8.0) * radius,
         math.sin(rot_rad + 2.0 * math.pi * i / 8.0) * radius)
        for i in range(8)
    ]


def polygon_pts(radius: float, n: int = 16, rot_rad: float = 0.0) -> list[tuple[float, float]]:
    return [
        (math.cos(rot_rad + 2.0 * math.pi * i / n) * radius,
         math.sin(rot_rad + 2.0 * math.pi * i / n) * radius)
        for i in range(n)
    ]


class OrbitalBuilder:
    """High-craft sculptural orbital aerospace CAD builder (Blender 5.2.1 safe!)."""

    def __init__(self, name: str):
        self.name = name
        self.buckets: dict[str, bmesh.types.BMesh] = {}
        self.uv_quads: list[tuple[list[tuple[float, float, float]], str, tuple[float, float, float, float]]] = []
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
        eff = _ORB3_T3_BUCKET_MAP.get(bucket, bucket)
        if eff not in ORB3_BUCKETS:
            eff = "detail"
        bm = self.buckets.get(eff)
        if bm is None:
            bm = bmesh.new()
            self.buckets[eff] = bm
        return bm

    def _tag(self, faces, mat: str) -> None:
        idx = ORB3_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def _xf(self, m: Matrix) -> Matrix:
        return self.xform @ m

    # -- Core Sculptural Solids --

    def box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: str = "orb3_pearl_hull",
        bucket: str = "shell",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        sx, sy, sz = size
        if sx <= 1e-4 or sy <= 1e-4 or sz <= 1e-4:
            return
        bm = self._bm(bucket)
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot) @ Matrix.Diagonal((sx, sy, sz, 1.0)))
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def chamfer_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        cut: float = 0.6,
        mat: str = "orb3_pearl_hull",
        bucket: str = "shell",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        axis: str = "Z",
    ) -> None:
        sx, sy, sz = size
        if axis == "Z":
            self.extrude_poly(chamfer_rect_pts(sx, sy, cut), sz, axis="Z", center=center, mat=mat, bucket=bucket, rot=rot)
        elif axis == "Y":
            self.extrude_poly(chamfer_rect_pts(sx, sz, cut), sy, axis="Y", center=center, mat=mat, bucket=bucket, rot=rot)
        else:
            self.extrude_poly(chamfer_rect_pts(sy, sz, cut), sx, axis="X", center=center, mat=mat, bucket=bucket, rot=rot)

    def extrude_poly(
        self,
        pts_2d: list[tuple[float, float]],
        depth: float,
        axis: str = "Z",
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "orb3_pearl_hull",
        bucket: str = "shell",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        n = len(pts_2d)
        if n < 3 or depth <= 1e-4:
            return
        area = sum(pts_2d[i][0] * pts_2d[(i + 1) % n][1] - pts_2d[(i + 1) % n][0] * pts_2d[i][1] for i in range(n))
        pts = list(pts_2d) if area >= 0.0 else list(reversed(pts_2d))
        hd = depth * 0.5
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)

        def _p3(a: float, b: float, d: float) -> Vector:
            if axis == "Z":
                return m @ Vector((a, b, d))
            if axis == "Y":
                return m @ Vector((a, d, b))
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

    def loft_sections(
        self,
        rings: list[list[tuple[float, float, float]]],
        mat: str = "orb3_pearl_hull",
        bucket: str = "smooth",
        cap_bottom: bool = True,
        cap_top: bool = True,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        if len(rings) < 2 or len(rings[0]) < 3:
            return
        n = len(rings[0])
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)
        vrings = [[bm.verts.new(m @ Vector(p)) for p in ring] for ring in rings]
        faces = []
        for k in range(len(vrings) - 1):
            r0, r1 = vrings[k], vrings[k + 1]
            for i in range(n):
                j = (i + 1) % n
                try:
                    faces.append(bm.faces.new([r0[i], r0[j], r1[j], r1[i]]))
                except ValueError:
                    pass
        if cap_bottom:
            try:
                faces.append(bm.faces.new(list(reversed(vrings[0]))))
            except ValueError:
                pass
        if cap_top:
            try:
                faces.append(bm.faces.new(vrings[-1]))
            except ValueError:
                pass
        self._tag(faces, mat)

    def loft_xy_layers(
        self,
        layers: list[tuple[float, list[tuple[float, float]]]],
        mat: str = "orb3_pearl_hull",
        bucket: str = "smooth",
        cap_bottom: bool = True,
        cap_top: bool = True,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        rings = [[(x, y, z) for (x, y) in pts] for (z, pts) in layers]
        self.loft_sections(rings, mat=mat, bucket=bucket, cap_bottom=cap_bottom, cap_top=cap_top, center=center, rot=rot)

    def lathe(
        self,
        profile_rz: list[tuple[float, float]],
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        segs: int = 36,
        mat: str = "orb3_pearl_hull",
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        closed: bool = True,
    ) -> None:
        if len(profile_rz) < 2:
            return
        rings: list[list[tuple[float, float, float]]] = []
        for r, z in profile_rz:
            rr = max(1e-3, r)
            ring = [(math.cos(2.0 * math.pi * i / segs) * rr, math.sin(2.0 * math.pi * i / segs) * rr, z) for i in range(segs)]
            rings.append(ring)
        self.loft_sections(rings, mat=mat, bucket=bucket, cap_bottom=closed, cap_top=closed, center=center, rot=rot)

    def sweep_arc_profile(
        self,
        profile_rz: list[tuple[float, float]],
        radius: float,
        angle0_deg: float,
        angle1_deg: float,
        n_segs: int = 32,
        mat: str = "orb3_pearl_hull",
        bucket: str = "smooth",
        cap_ends: bool = True,
    ) -> None:
        """Sweeps a closed 2D cross-section `(dr, dz)` around Z at radial offset `radius` from angle0 to angle1!"""
        rings: list[list[tuple[float, float, float]]] = []
        for s in range(n_segs + 1):
            t = s / n_segs
            ang = math.radians(angle0_deg + (angle1_deg - angle0_deg) * t)
            ca, sa = math.cos(ang), math.sin(ang)
            ring = [((radius + dr) * ca, (radius + dr) * sa, dz) for (dr, dz) in profile_rz]
            rings.append(ring)
        do_cap = cap_ends and (abs(angle1_deg - angle0_deg) < 359.9)
        self.loft_sections(rings, mat=mat, bucket=bucket, cap_bottom=do_cap, cap_top=do_cap)

    def sweep_arch_rib(
        self,
        pts: list[tuple[float, float, float]],
        width: float,
        depth: float,
        mat: str = "orb3_pearl_hull",
        bucket: str = "shell",
        axis_ref: tuple[float, float, float] = (0.0, 1.0, 0.0),
    ) -> None:
        """Sweeps a chamfered octagonal structural beam/arch rib along an arbitrary 3D curve."""
        if len(pts) < 2:
            return
        vs = [Vector(p) for p in pts]
        ref = Vector(axis_ref).normalized()
        rings: list[list[tuple[float, float, float]]] = []
        hw, hd = width * 0.5, depth * 0.5
        c = min(hw, hd) * 0.28
        for i, p in enumerate(vs):
            if i == 0:
                tang = (vs[1] - vs[0]).normalized()
            elif i == len(vs) - 1:
                tang = (vs[-1] - vs[-2]).normalized()
            else:
                tang = (vs[i + 1] - vs[i - 1]).normalized()
            side = ref.cross(tang)
            if side.length < 1e-4:
                side = Vector((1.0, 0.0, 0.0)).cross(tang)
            side.normalize()
            up = tang.cross(side).normalized()
            ring = [
                tuple(p - side * (hw - c) - up * hd),
                tuple(p + side * (hw - c) - up * hd),
                tuple(p + side * hw       - up * (hd - c)),
                tuple(p + side * hw       + up * (hd - c)),
                tuple(p + side * (hw - c) + up * hd),
                tuple(p - side * (hw - c) + up * hd),
                tuple(p - side * hw       + up * (hd - c)),
                tuple(p - side * hw       - up * (hd - c)),
            ]
            rings.append(ring)
        self.loft_sections(rings, mat=mat, bucket=bucket, cap_bottom=True, cap_top=True)

    def cylinder(
        self,
        center: tuple[float, float, float],
        radius: float,
        height: float,
        mat: str = "orb3_titanium",
        segs: int = 24,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        r_top: float | None = None,
        cap_ends: bool = True,
    ) -> None:
        if radius <= 1e-4 or height <= 1e-4:
            return
        bm = self._bm(bucket)
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        res = bmesh.ops.create_cone(
            bm, cap_ends=cap_ends, cap_tris=False, segments=segs,
            radius1=radius, radius2=(radius if r_top is None else max(1e-4, r_top)),
            depth=height, matrix=m,
        )
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def ring(
        self,
        center: tuple[float, float, float],
        r_out: float,
        r_in: float,
        height: float,
        mat: str = "orb3_titanium",
        segs: int = 32,
        bucket: str = "shell",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        if r_out <= r_in + 1e-4 or height <= 1e-4:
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
                (ob[i], ob[j], ot[j], ot[i]),
                (ib[j], ib[i], it[i], it[j]),
                (ot[i], ot[j], it[j], it[i]),
                (ib[i], ib[j], ob[j], ob[i]),
            ):
                try:
                    faces.append(bm.faces.new(quad))
                except ValueError:
                    pass
        self._tag(faces, mat)

    def beam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float,
        depth: float,
        mat: str = "orb3_gunmetal",
        bucket: str = "frame",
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
        mat: str = "orb3_gunmetal",
        segs: int = 14,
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

    def sphere(
        self,
        center: tuple[float, float, float],
        radius: float | tuple[float, float, float],
        mat: str = "orb3_pearl_hull",
        u_segs: int = 28,
        v_segs: int = 18,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        bm = self._bm(bucket)
        rx, ry, rz = (radius, radius, radius) if isinstance(radius, (int, float)) else radius
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot) @ Matrix.Diagonal((rx, ry, rz, 1.0)))
        res = bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=1.0, matrix=m)
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def sweep_polyline(
        self,
        pts: list[Vector] | list[tuple[float, float, float]],
        radius: float = 0.04,
        ring_segs: int = 12,
        mat: str = "orb3_gunmetal",
        bucket: str = "smooth",
        cap_ends: bool = True,
    ) -> None:
        """Sweeps a smooth circular tube along a 3D polyline (for Tier-3 braided looms, elbows & rings)."""
        if len(pts) < 2 or radius <= 1e-4:
            return
        vs = [p if isinstance(p, Vector) else Vector(p) for p in pts]
        rings: list[list[tuple[float, float, float]]] = []
        n = max(4, int(ring_segs))
        for i, p in enumerate(vs):
            if i == 0:
                tang = (vs[1] - vs[0])
            elif i == len(vs) - 1:
                tang = (vs[-1] - vs[-2])
            else:
                tang = (vs[i + 1] - vs[i - 1])
            if tang.length < 1e-6:
                continue
            tang = tang.normalized()
            ref = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.92 else Vector((1.0, 0.0, 0.0))
            side = tang.cross(ref).normalized()
            up = side.cross(tang).normalized()
            ring = [
                tuple(p + (side * math.cos(math.tau * k / n) + up * math.sin(math.tau * k / n)) * radius)
                for k in range(n)
            ]
            rings.append(ring)
        if len(rings) >= 2:
            self.loft_sections(rings, mat=mat, bucket=bucket, cap_bottom=cap_ends, cap_top=cap_ends)

    def truss_span(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float,
        height: float,
        n_bays: int = 8,
        chord_r: float = 0.22,
        mat: str = "orb3_gunmetal",
    ) -> None:
        """3D triangulated aerospace box-truss span with longitudinal chords & diagonal lacings."""
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        if axis.length < 1e-3:
            return
        u = axis.normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(u.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        side = u.cross(ref).normalized()
        up = side.cross(u).normalized()
        hw, hh = width * 0.5, height * 0.5
        for sx in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                off = side * (sx * hw) + up * (sz * hh)
                self.tube(tuple(v0 + off), tuple(v1 + off), chord_r, mat, segs=10, bucket="smooth")
        for i in range(n_bays):
            t0, t1 = i / n_bays, (i + 1) / n_bays
            c0, c1 = v0.lerp(v1, t0), v0.lerp(v1, t1)
            for sx in (-1.0, 1.0):
                so = side * (sx * hw)
                pb0, pt0 = c0 + so - up * hh, c0 + so + up * hh
                pb1, pt1 = c1 + so - up * hh, c1 + so + up * hh
                self.tube(tuple(pb0), tuple(pt0), chord_r * 0.65, mat, segs=8, bucket="smooth")
                if i % 2 == 0:
                    self.tube(tuple(pb0), tuple(pt1), chord_r * 0.68, mat, segs=8, bucket="smooth")
                else:
                    self.tube(tuple(pt0), tuple(pb1), chord_r * 0.68, mat, segs=8, bucket="smooth")
            # Cross-bracing top & bottom
            for sz in (-1.0, 1.0):
                uo = up * (sz * hh)
                self.tube(tuple(c0 - side * hw + uo), tuple(c0 + side * hw + uo), chord_r * 0.62, mat, segs=8, bucket="smooth")
                if i % 2 == 0:
                    self.tube(tuple(c0 - side * hw + uo), tuple(c1 + side * hw + uo), chord_r * 0.56, mat, segs=8, bucket="smooth")
                else:
                    self.tube(tuple(c0 + side * hw + uo), tuple(c1 - side * hw + uo), chord_r * 0.56, mat, segs=8, bucket="smooth")

    def radiator_fin_pack(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        depth: float,
        n_fins: int = 12,
        mat: str = "orb3_gunmetal",
        glow_mat: str | None = "orb3_emi_radiator",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        self.box((0.0, depth * 0.25, 0.0), (width, depth * 0.45, height), "orb3_gunmetal", bucket="frame")
        for i in range(n_fins):
            t = (i + 0.5) / n_fins - 0.5
            fx = t * width * 0.90
            self.box((fx, -depth * 0.12, 0.0), (max(0.06, width / (n_fins * 3.4)), depth * 0.68, height * 0.90), mat, bucket="detail")
        if glow_mat:
            self.box((0.0, -depth * 0.04, 0.0), (width * 0.86, depth * 0.14, height * 0.72), glow_mat, bucket="raw")
        self.pop_xform()

    def rcs_thruster_pod(
        self,
        center: tuple[float, float, float],
        scale: float = 1.0,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Aerospace 4-nozzle RCS vernier attitude-control thruster cluster pod."""
        s = float(scale)
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot) @ Matrix.Diagonal((s, s, s, 1.0)))
        self.chamfer_box((0.0, 0.0, 0.0), (1.35, 1.35, 1.15), cut=0.28, mat="orb3_titanium", bucket="detail")
        self.cylinder((0.0, 0.0, 0.0), 0.48, 1.25, "orb3_gold_foil", segs=16, bucket="smooth")
        for ang, rx, ry in ((0.0, 0.0, math.pi * 0.5), (math.pi * 0.5, math.pi * 0.5, 0.0), (0.0, 0.0, -math.pi * 0.5), (math.pi * 0.5, -math.pi * 0.5, 0.0)):
            pass
        for dx, dy, r_vec in (
            ( 0.88, 0.0, (0.0,  math.pi * 0.5, 0.0)),
            (-0.88, 0.0, (0.0, -math.pi * 0.5, 0.0)),
            (0.0,  0.88, (-math.pi * 0.5, 0.0, 0.0)),
            (0.0, -0.88, ( math.pi * 0.5, 0.0, 0.0)),
        ):
            self.cylinder((dx, dy, 0.0), 0.16, 0.55, "orb3_gunmetal", segs=14, bucket="smooth", r_top=0.34, rot=r_vec)
        self.pop_xform()

    def bolted_flange(
        self,
        center: tuple[float, float, float],
        r_pipe: float,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        n_bolts: int = 8,
        mat: str = "orb3_titanium",
    ) -> None:
        """Machined bolted pipe flange collar with circumferential fasteners."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        self.ring((0.0, 0.0, 0.0), r_pipe * 1.48, r_pipe * 0.96, r_pipe * 0.42, mat, segs=20, bucket="detail")
        for i in range(n_bolts):
            a = 2.0 * math.pi * i / n_bolts
            self.cylinder((math.cos(a) * r_pipe * 1.26, math.sin(a) * r_pipe * 1.26, 0.0),
                          r_pipe * 0.10, r_pipe * 0.56, "orb3_gunmetal", segs=6, bucket="detail")
        self.pop_xform()

    def parabolic_dish_unit(
        self,
        center: tuple[float, float, float],
        radius: float = 3.2,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """High-detail aerospace parabolic relay dish with tripod feed-horn & backing ring."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        r = float(radius)
        prof = [
            (r * 0.12, 0.0),
            (r * 0.45, r * 0.10),
            (r * 0.78, r * 0.28),
            (r * 1.00, r * 0.44),
            (r * 1.02, r * 0.48),
            (r * 0.94, r * 0.48),
            (r * 0.46, r * 0.15),
        ]
        self.lathe(prof, segs=28, mat="orb3_pearl_hull", bucket="smooth")
        self.ring((0.0, 0.0, r * 0.46), r * 1.04, r * 0.93, r * 0.06, "orb3_gold_foil", segs=28, bucket="detail")
        self.cylinder((0.0, 0.0, -r * 0.10), r * 0.34, r * 0.24, "orb3_gunmetal", segs=18, bucket="detail")
        # Tripod feed-horn assembly
        tip = (0.0, 0.0, r * 0.88)
        self.cylinder(tip, r * 0.10, r * 0.22, "orb3_gold_foil", segs=14, bucket="smooth", r_top=r * 0.05)
        self.sphere((0.0, 0.0, r * 0.98), r * 0.07, "orb3_emi_cyan", u_segs=10, v_segs=8, bucket="raw")
        for i in range(3):
            a = i * 2.0 * math.pi / 3.0
            self.tube((math.cos(a) * r * 0.82, math.sin(a) * r * 0.82, r * 0.34), tip, r * 0.032, "orb3_titanium", segs=8, bucket="smooth")
        self.pop_xform()

    def pad_deck_quad(
        self,
        center: tuple[float, float, float],
        size: float,
        mat: str = "orb3_pad_deck",
    ) -> None:
        cx, cy, cz = center
        hs = size * 0.5
        pts = [
            tuple(self.xform @ Vector((cx - hs, cy - hs, cz))),
            tuple(self.xform @ Vector((cx + hs, cy - hs, cz))),
            tuple(self.xform @ Vector((cx + hs, cy + hs, cz))),
            tuple(self.xform @ Vector((cx - hs, cy + hs, cz))),
        ]
        self.uv_quads.append((pts, mat, (0.0, 0.0, 1.0, 1.0)))

    def atlas_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        *,
        atlas: str = "ui",
        region: str = "flight_departures",
        facing: str = "-Y",
        tilt_x: float = 0.0,
        yaw_z: float = 0.0,
        roll_y: float = 0.0,
    ) -> None:
        hw, hh = width * 0.5, height * 0.5
        base_pts = [Vector((-hw, 0.0, -hh)), Vector((+hw, 0.0, -hh)), Vector((+hw, 0.0, +hh)), Vector((-hw, 0.0, +hh))]
        face_yaw = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}.get(facing, 0.0)
        rot_m = (
            Matrix.Rotation(face_yaw + yaw_z, 4, "Z")
            @ Matrix.Rotation(tilt_x, 4, "X")
            @ Matrix.Rotation(roll_y, 4, "Y")
        )
        m = self.xform @ Matrix.Translation(Vector(center)) @ rot_m
        pts = [tuple(m @ p) for p in base_pts]
        if atlas == "ui":
            uv_rect = mk.get_ui_tile_uv(region)
            mat = "orb3_ui_screen"
        else:
            uv_rect = mk.get_signage_uv(region)
            mat = "orb3_signage_plate"
        self.uv_quads.append((pts, mat, uv_rect))

    # -- Finalization (Safe Blender 5.2.1 Material Slot Compaction + Weighted Normals!) --

    def _build_bucket_obj(self, bucket: str, bm: bmesh.types.BMesh, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for sk in ORB3_SLOTS:
            mesh.materials.append(mats[sk])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg = ORB3_BUCKETS[bucket]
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
                    lp[uv_layer].uv = (co.x * 0.12, co.y * 0.12)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * 0.12, co.z * 0.12)
                else:
                    lp[uv_layer].uv = (co.x * 0.12, co.z * 0.12)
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

    def _build_uv_quads_obj(self, mats: dict[str, bpy.types.Material]) -> bpy.types.Object | None:
        if not self.uv_quads:
            return None
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.verify()
        for pts, mat, (u0, v0, u1, v1) in self.uv_quads:
            vs = [bm.verts.new(Vector(p)) for p in pts]
            try:
                f = bm.faces.new(vs)
                f.material_index = ORB3_SLOT_IDX[mat]
                for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_uvquads")
        bm.to_mesh(mesh)
        bm.free()
        for sk in ORB3_SLOTS:
            mesh.materials.append(mats[sk])
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def finish(self, mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
        objs: list[bpy.types.Object] = []
        for bucket in sorted(self.buckets.keys()):
            bm = self.buckets[bucket]
            if len(bm.verts) == 0:
                bm.free()
                continue
            objs.append(self._build_bucket_obj(bucket, bm, mats))
        self.buckets.clear()

        uv_obj = self._build_uv_quads_obj(mats)
        if uv_obj is not None:
            objs.append(uv_obj)
        self.uv_quads.clear()

        if not objs:
            raise RuntimeError(f"OrbitalBuilder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1:
            bpy.ops.object.join()

        joined = bpy.context.view_layer.objects.active
        mesh = joined.data

        # SAFE Blender 5.2.1 material slot compaction (save -> clear -> rebuild -> remap!)
        orig_idx = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", orig_idx)
        used = sorted(set(orig_idx))
        remap = {old_i: new_i for new_i, old_i in enumerate(used)}
        slot_keys = [ORB3_SLOTS[i] for i in used]

        mesh.materials.clear()
        for sk in slot_keys:
            mesh.materials.append(mats[sk])
        mesh.polygons.foreach_set("material_index", [remap[i] for i in orig_idx])
        mesh["orb3_slot_keys"] = json.dumps(slot_keys)

        old = bpy.data.meshes.get(self.name)
        if old is not None and old != mesh:
            old.name = f"{self.name}_old"
        mesh.name = self.name
        mesh.use_fake_user = True
        mesh.calc_loop_triangles()

        bpy.data.objects.remove(joined, do_unlink=True)
        return mesh


# ===========================================================================
# 12 PURPOSE-SCULPTED AEROSPACE ORBITAL MODULES
# ===========================================================================

# ---------------------------------------------------------------------------
# 1. `orb3_axial_command_core_120m` — Iconic 120m Axial Command Monolith
#    Z = -60..+60m, Equatorial Spoke-Hub Distribution Ring R = 52m!
# ---------------------------------------------------------------------------
def build_orb3_axial_command_core_120m(b: OrbitalBuilder) -> None:
    """120m vertical tapered octagonal white-composite & titanium axial command monolith."""
    # Main sculpted tapered octagonal monolith spine (continuous unbroken aerospace carapace!)
    spine_layers = [
        (-60.0, octagon_pts(15.0)),
        (-48.0, octagon_pts(21.0)),
        (-28.0, octagon_pts(26.5)),
        (-16.0, octagon_pts(29.0)),
        ( 16.0, octagon_pts(29.0)),
        ( 26.0, octagon_pts(26.0)),
        ( 34.0, octagon_pts(21.5)),
        ( 46.0, octagon_pts(19.5)),
        ( 56.0, octagon_pts(15.5)),
        ( 60.0, octagon_pts(12.0)),
    ]
    b.loft_xy_layers(spine_layers, mat="orb3_pearl_hull", bucket="mega")

    # Recessed dark gunmetal mechanical waist canyons & gold-foil thermal telemetry bands
    b.ring((0.0, 0.0, -34.0), 25.4, 21.8, 7.5, "orb3_gunmetal", segs=16, bucket="shell")
    b.ring((0.0, 0.0, -34.0), 25.9, 24.4, 1.4, "orb3_gold_foil", segs=16, bucket="frame")
    b.ring((0.0, 0.0, +24.0), 26.8, 22.8, 5.2, "orb3_gunmetal", segs=16, bucket="shell")
    b.ring((0.0, 0.0, +48.5), 18.8, 16.0, 4.4, "orb3_gunmetal", segs=16, bucket="shell")

    # Sculpted Recessed 360-deg Panoramic Command Bridge Glaze Band (Z = +34.5..+41.5m, 100% Opaque!)
    b.ring((0.0, 0.0, +38.0), 22.4, 19.2, 6.4, "orb3_gunmetal", segs=16, bucket="shell")
    b.ring((0.0, 0.0, +38.0), 21.8, 20.6, 4.6, "orb3_obsidian_glaze", segs=24, bucket="shell")
    # Overhanging chamfered pearl-white dorsal visor brow hood & titanium mullions
    b.loft_xy_layers([
        (41.2, octagon_pts(22.6)),
        (42.8, octagon_pts(23.8)),
        (45.2, octagon_pts(21.8)),
    ], mat="orb3_pearl_hull", bucket="mega")
    b.ring((0.0, 0.0, +34.7), 22.2, 21.8, 0.35, "orb3_emi_cyan", segs=24, bucket="raw")
    b.ring((0.0, 0.0, +41.1), 22.6, 22.2, 0.35, "orb3_emi_cyan", segs=24, bucket="raw")
    for i in range(16):
        a = i * math.pi / 8.0
        ca, sa = math.cos(a), math.sin(a)
        b.beam((ca * 21.9, sa * 21.9, 34.8), (ca * 22.6, sa * 22.6, 41.4), 0.55, 0.95, "orb3_titanium", bucket="frame")

    # 8 Sweeping Full-Height External Brushed-Titanium Structural Buttress Spines (80/20 rhythm!)
    for i in range(8):
        a = i * math.pi / 4.0
        b.push_xform(Matrix.Rotation(a, 4, "Z"))
        # Clean vertical aerodynamic fairing fin hugging the chamfered octagon corners
        fin_pts = [
            (20.5, 0.0, -52.0),
            (27.8, 0.0, -24.0),
            (30.6, 0.0,   0.0),
            (28.4, 0.0, +24.0),
            (22.8, 0.0, +48.0),
            (16.8, 0.0, +58.0),
        ]
        b.sweep_arch_rib(fin_pts, width=2.4, depth=2.8, mat="orb3_titanium", bucket="shell", axis_ref=(0.0, 1.0, 0.0))
        # Crisp cyan altitude marker inlays along upper/lower buttress shoulders
        b.box((29.2, 0.0, +19.0), (0.35, 0.45, 7.5), "orb3_emi_cyan", bucket="raw")
        b.box((27.4, 0.0, -21.0), (0.35, 0.45, 7.5), "orb3_emi_amber", bucket="raw")
        # Aerospace blue/orange identification stripes on alternate cardinal faces
        if i % 2 == 0:
            b.box((26.2, 0.0, +29.5), (1.1, 7.8, 1.2), "orb3_accent_blue", bucket="frame")
        else:
            b.box((26.2, 0.0, -25.5), (1.1, 7.2, 1.0), "orb3_accent_orange", bucket="frame")
        b.pop_xform()

    # Equatorial Concentric Spoke-Hub Distribution Ring (R = 30..44m, Z = -12..+12m)
    # + 4 Cardinal Armored Spoke-Docking Collars reaching exact R = 52.0m (bolts flush to 140m spokes!)
    eq_prof = [(-6.5, -9.5), (4.5, -9.5), (8.0, -6.0), (8.0, +6.0), (4.5, +9.5), (-6.5, +9.5), (-9.0, +6.0), (-9.0, -6.0)]
    b.sweep_arc_profile(eq_prof, radius=37.0, angle0_deg=0.0, angle1_deg=360.0, n_segs=48, mat="orb3_pearl_hull", bucket="smooth")
    b.ring((0.0, 0.0, +9.6), 43.2, 34.0, 1.4, "orb3_titanium", segs=48, bucket="shell")
    b.ring((0.0, 0.0, -9.6), 43.2, 34.0, 1.4, "orb3_titanium", segs=48, bucket="shell")
    b.ring((0.0, 0.0, 0.0), 45.4, 44.6, 2.8, "orb3_obsidian_glaze", segs=48, bucket="shell")
    b.ring((0.0, 0.0, +2.0), 45.5, 45.0, 0.35, "orb3_emi_cyan", segs=48, bucket="raw")
    b.ring((0.0, 0.0, -2.0), 45.5, 45.0, 0.35, "orb3_emi_cyan", segs=48, bucket="raw")

    for i in range(4):
        a = i * math.pi * 0.5
        b.push_xform(Matrix.Rotation(a, 4, "Z"))
        # Massive tapered spoke-root nacelle collar from R=38m to exact R=52.0m!
        b.chamfer_box((44.5, 0.0, 0.0), (15.5, 16.5, 15.5), cut=3.2, mat="orb3_pearl_hull", bucket="mega", axis="X")
        b.chamfer_box((51.4, 0.0, 0.0), (2.6, 13.8, 12.8), cut=2.4, mat="orb3_titanium", bucket="shell", axis="X")
        b.ring((52.2, 0.0, 0.0), 5.6, 3.8, 1.6, "orb3_gunmetal", segs=24, bucket="frame", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((52.5, 0.0, 0.0), 6.2, 5.8, 0.4, "orb3_emi_amber", segs=24, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
        # Diagonal brace struts tying spoke-collar back into upper & lower axial spine!
        for sz in (-1.0, 1.0):
            b.beam((26.0, -4.2, sz * 26.0), (46.0, -4.2, sz * 7.5), 1.6, 1.8, "orb3_titanium", bucket="frame")
            b.beam((26.0, +4.2, sz * 26.0), (46.0, +4.2, sz * 7.5), 1.6, 1.8, "orb3_titanium", bucket="frame")
        # Concentrated recessed thermal radiator pack on collar flank
        b.radiator_fin_pack((43.0, -8.5, 0.0), width=7.5, height=6.5, depth=1.8, n_fins=10, mat="orb3_gunmetal", glow_mat="orb3_emi_radiator")
        b.pop_xform()

    # Dorsal Docking Crown & Comms Spire Socket (Z = +56..+60m)
    b.ring((0.0, 0.0, +58.5), 14.2, 8.8, 3.4, "orb3_titanium", segs=32, bucket="shell")
    b.ring((0.0, 0.0, +60.2), 11.8, 11.2, 0.5, "orb3_emi_cyan", segs=32, bucket="raw")
    for i in range(8):
        a = i * math.pi / 4.0 + math.pi / 8.0
        ca, sa = math.cos(a), math.sin(a)
        # Dorsal & ventral RCS attitude thruster vernier quads on monolith shoulders!
        b.rcs_thruster_pod((ca * 21.5, sa * 21.5, +46.0), scale=1.35, rot=(0.0, 0.0, a))
        b.rcs_thruster_pod((ca * 22.8, sa * 22.8, -42.0), scale=1.45, rot=(0.0, 0.0, a))
        # External vertical cryo-coolant riser pipes tucked cleanly into the recessed mechanical canyons
        b.tube((ca * 24.6, sa * 24.6, -42.0), (ca * 24.6, sa * 24.6, -26.0), 0.52, "orb3_titanium", segs=12, bucket="smooth")
        b.bolted_flange((ca * 24.6, sa * 24.6, -34.0), 0.52, n_bolts=8, mat="orb3_gold_foil")
        if i % 2 == 0:
            b.sphere((ca * 13.8, sa * 13.8, 60.4), 0.75, "orb3_emi_red", u_segs=12, v_segs=8, bucket="raw")

    # Ventral Reactor Docking Collar (Z = -60..-56m)
    b.ring((0.0, 0.0, -58.8), 16.5, 11.5, 3.2, "orb3_gunmetal", segs=32, bucket="shell")
    b.ring((0.0, 0.0, -60.1), 13.8, 12.8, 0.45, "orb3_emi_plasma", segs=32, bucket="raw")

    # Wave 6F Tier-3 Hard-Sci-Fi Orbital Command Core Engineering: Airlock Rings, Whipple Shields & Umbilicals
    a = t3.Tier3Adapter(b, palette=_ORB3_T3_PALETTE)
    for i in range(4):
        ang = i * math.pi * 0.5
        ca, sa = math.cos(ang), math.sin(ang)
        # 1. Spoke-collar pressure-seal anchor flanges, docking clamp gussets & micrometeoroid Whipple-shield tiles
        t3.add_machined_anchor_flange(
            a, center=(51.2 * ca, 51.2 * sa, 0.0), outer_r=4.2, inner_r=2.8, height=0.65,
            bolt_count=12, gusset_count=6, rot=(0.0, math.pi * 0.5, ang),
            mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_gusset_bracket_rib(
            a, center=(40.0 * ca, 40.0 * sa, 8.6), length=2.40, height=2.10, thick=0.18, flange_w=0.48,
            lightening_holes=3, rot=(0.0, 0.0, ang), mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_ballistic_reactive_armor_tile(
            a, center=(29.2 * ca, 29.2 * sa, 14.0), width=3.20, height=2.40, thick=0.22,
            rot=(0.0, 0.0, ang + math.pi * 0.5), tile_mat="hull", frame_mat="gunmetal",
            backing_mat="dark", bolt_mat="chrome", stripe_mat="hazard",
        )
        # 2. External cryogenic coolant pipe manifolds, braided umbilical looms, radiator heatsinks & beacons
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(25.2 * ca, 25.2 * sa, -22.0), pipe_r=0.42, bend_r=0.95, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, ang), pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_braided_hose_loom(
            a, p0=(24.5 * ca, 24.5 * sa, -32.0), p1=(26.0 * ca, 26.0 * sa, -18.0),
            p2=(26.0 * ca, 26.0 * sa, -4.0), p3=(24.5 * ca, 24.5 * sa, +10.0),
            radius=0.22, strands=3, n_clamps=6, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
        )
        t3.add_cooling_fin_heatsink_block(
            a, center=(43.0 * ca - 8.2 * sa, 43.0 * sa + 8.2 * ca, 0.0), width=5.6, depth=0.65, height=3.2, fin_count=14,
            rot=(0.0, 0.0, ang), fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(12.2 * ca, 12.2 * sa, 60.35), radius=0.38, height=0.68,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_red",
        )


# ---------------------------------------------------------------------------
# 2. `orb3_habitat_ring_arc_90deg` — Sweeping 90-deg Arc of 440m Habitat Ring
#    Center Radius R = 206m (R_in = 192m, R_out = 220m -> Exact 440m Diameter!)
# ---------------------------------------------------------------------------
def build_orb3_habitat_ring_arc_90deg(b: OrbitalBuilder) -> None:
    """90-degree sweeping chamfered white-composite arc of a 440m-diameter centrifuge habitat ring."""
    R = 206.0
    # 1. Main sweeping unbroken chamfered pearl-white outer carapace hull (width 28m, height 20m!)
    hull_prof = [
        (-13.5, -5.8),
        (-9.0,  -9.8),
        ( 7.5,  -9.8),
        (13.8,  -5.4),
        (13.8,  +5.4),
        ( 7.5,  +9.8),
        (-9.0,  +9.8),
        (-13.5, +5.8),
    ]
    b.sweep_arc_profile(hull_prof, radius=R, angle0_deg=0.0, angle1_deg=90.0, n_segs=64, mat="orb3_pearl_hull", bucket="smooth", cap_ends=True)

    # 2. Upper & Lower Dark Recessed Structural Mechanical Channels along outer rim
    trench_prof = [(12.8, -3.2), (14.4, -2.6), (14.4, +2.6), (12.8, +3.2)]
    b.sweep_arc_profile(trench_prof, radius=R, angle0_deg=1.5, angle1_deg=88.5, n_segs=48, mat="orb3_gunmetal", bucket="smooth", cap_ends=True)
    # Recessed glowing cyan outer perimeter trim ribbon & cryogenic loop pipe
    b.sweep_arc_profile([(14.3, -0.45), (14.65, -0.35), (14.65, +0.35), (14.3, +0.45)],
                        radius=R, angle0_deg=2.0, angle1_deg=88.0, n_segs=48, mat="orb3_emi_cyan", bucket="raw", cap_ends=True)
    b.sweep_arc_profile([(14.15, +1.45), (14.75, +1.45), (14.75, +2.05), (14.15, +2.05)],
                        radius=R, angle0_deg=2.0, angle1_deg=88.0, n_segs=48, mat="orb3_titanium", bucket="smooth", cap_ends=True)

    # 3. Inner & Upper-Bevel Sweeping Opaque Obsidian Observation Ribbons (ZERO translucent glass!)
    inner_glass = [(-13.85, -3.2), (-13.40, -3.2), (-13.40, +3.2), (-13.85, +3.2)]
    b.sweep_arc_profile(inner_glass, radius=R, angle0_deg=3.0, angle1_deg=87.0, n_segs=56, mat="orb3_obsidian_glaze", bucket="shell", cap_ends=True)
    # Upper-inner diagonal panoramic sky-gallery ribbon
    upper_glass = [(-12.6, +6.6), (-9.4, +9.4), (-9.1, +9.1), (-12.3, +6.3)]
    b.sweep_arc_profile(upper_glass, radius=R, angle0_deg=4.0, angle1_deg=86.0, n_segs=56, mat="orb3_obsidian_glaze", bucket="shell", cap_ends=True)
    # Continuous subtle cyan light sill framing the inner panoramic ribbon
    b.sweep_arc_profile([(-13.95, -3.55), (-13.55, -3.55), (-13.55, -3.25), (-13.95, -3.25)],
                        radius=R, angle0_deg=3.0, angle1_deg=87.0, n_segs=48, mat="orb3_emi_cyan", bucket="raw", cap_ends=True)
    b.sweep_arc_profile([(-13.95, +3.25), (-13.55, +3.25), (-13.55, +3.55), (-13.95, +3.55)],
                        radius=R, angle0_deg=3.0, angle1_deg=87.0, n_segs=48, mat="orb3_emi_cyan", bucket="raw", cap_ends=True)

    # Crisp aerospace structural viewport mullions every 3 deg (true colossal scale cue!)
    for m_deg in range(6, 86, 3):
        if m_deg % 15 == 0:
            continue
        ang = math.radians(m_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        b.beam((ca * (R - 13.9), sa * (R - 13.9), -3.5), (ca * (R - 13.9), sa * (R - 13.9), +3.5), 0.42, 0.55, "orb3_titanium", bucket="detail")
        b.beam((ca * (R - 12.6), sa * (R - 12.6), +6.5), (ca * (R - 9.2), sa * (R - 9.2), +9.5), 0.42, 0.52, "orb3_titanium", bucket="detail")

    # 4. Crisp Monumental Brushed-Titanium Expansion Rib Bulkheads every 15 deg
    for deg in (0.0, 15.0, 30.0, 45.0, 60.0, 75.0, 90.0):
        is_major = (deg in (0.0, 45.0, 90.0))
        span_deg = 2.6 if is_major else 1.2
        a0 = max(0.0, deg - span_deg * 0.5)
        a1 = min(90.0, deg + span_deg * 0.5)
        pad = 1.15 if is_major else 0.55
        rib_prof = [(dr + (pad if dr > 0 else -pad), dz + (pad if dz > 0 else -pad)) for (dr, dz) in hull_prof]
        b.sweep_arc_profile(rib_prof, radius=R, angle0_deg=a0, angle1_deg=a1, n_segs=3,
                            mat="orb3_titanium" if is_major else "orb3_gunmetal", bucket="shell", cap_ends=True)
        ang = math.radians(deg)
        ca, sa = math.cos(ang), math.sin(ang)
        if is_major:
            for sz in (-10.8, +10.8):
                b.cylinder((ca * (R + 10.5), sa * (R + 10.5), sz), 0.75, 1.8, "orb3_titanium", segs=14, bucket="detail")
                b.sphere((ca * (R + 10.5), sa * (R + 10.5), sz + (1.1 if sz > 0 else -1.1)), 0.55, "orb3_emi_red", u_segs=10, v_segs=8, bucket="raw")
        elif deg in (30.0, 60.0):
            # Dorsal EVA airlock & observation cupola blister pods!
            b.push_xform(Matrix.Rotation(ang, 4, "Z") @ Matrix.Translation(Vector((R, 0.0, +10.2))))
            b.chamfer_box((0.0, 0.0, 1.4), (9.5, 11.2, 3.2), cut=1.6, mat="orb3_pearl_hull", bucket="shell")
            b.ring((0.0, 0.0, 3.1), 3.6, 2.5, 1.2, "orb3_titanium", segs=20, bucket="frame")
            b.sphere((0.0, 0.0, 3.3), 2.5, "orb3_obsidian_glaze", u_segs=20, v_segs=12, bucket="smooth")
            b.rcs_thruster_pod((+12.2, 0.0, -0.8), scale=1.25)
            b.pop_xform()

    # 5. Concentrated 20% Mechanical Radiator & Solar-Auxiliary Clusters on Outer Rim at 22.5 & 67.5 deg
    for deg in (22.5, 67.5):
        ang = math.radians(deg)
        b.push_xform(Matrix.Rotation(ang, 4, "Z") @ Matrix.Translation(Vector((R + 14.8, 0.0, 0.0))))
        b.chamfer_box((1.2, 0.0, 0.0), (3.4, 24.0, 11.5), cut=1.2, mat="orb3_titanium", bucket="shell", axis="X")
        b.radiator_fin_pack((2.8, -5.8, 0.0), width=9.0, height=7.2, depth=2.0, n_fins=14,
                            mat="orb3_gunmetal", glow_mat="orb3_emi_radiator", rot=(0.0, 0.0, -math.pi * 0.5))
        b.radiator_fin_pack((2.8, +5.8, 0.0), width=9.0, height=7.2, depth=2.0, n_fins=14,
                            mat="orb3_gunmetal", glow_mat="orb3_emi_radiator", rot=(0.0, 0.0, -math.pi * 0.5))
        # Gold-foil thermal capacitor drums flanking the radiator bay
        for sy in (-13.5, +13.5):
            b.cylinder((0.8, sy, 0.0), 2.1, 7.6, "orb3_gold_foil", segs=22, bucket="smooth")
            b.bolted_flange((0.8, sy, +2.6), 2.05, n_bolts=8, mat="orb3_titanium")
            b.bolted_flange((0.8, sy, -2.6), 2.05, n_bolts=8, mat="orb3_titanium")
        b.pop_xform()

    # 6. Massive Armored Radial-Spoke Docking Knuckle at deg = 0.0 (inner face at exact R = 192m!)
    b.chamfer_box((R - 14.5, 0.0, 0.0), (10.5, 22.0, 18.0), cut=3.2, mat="orb3_pearl_hull", bucket="mega", axis="X")
    b.chamfer_box((R - 19.2, 0.0, 0.0), (3.2, 16.5, 14.2), cut=2.4, mat="orb3_titanium", bucket="shell", axis="X")
    b.ring((R - 20.6, 0.0, 0.0), 6.2, 4.2, 2.2, "orb3_gunmetal", segs=28, bucket="frame", rot=(0.0, math.pi * 0.5, 0.0))
    b.bolted_flange((R - 20.8, 0.0, 0.0), 4.6, rot=(0.0, math.pi * 0.5, 0.0), n_bolts=12, mat="orb3_titanium")
    b.ring((R - 21.2, 0.0, 0.0), 6.8, 6.4, 0.45, "orb3_emi_cyan", segs=28, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    b.sweep_arc_profile([(-6.0, +9.9), (+5.0, +9.9), (+5.0, +10.25), (-6.0, +10.25)],
                        radius=R, angle0_deg=41.5, angle1_deg=48.5, n_segs=6, mat="orb3_accent_blue", bucket="frame", cap_ends=True)

    # Wave 6F Tier-3 Zero-G Habitat Ring Pressure-Seal Airlocks, Whipple Shields, Coolant Manifolds & Radiator Fins
    a = t3.Tier3Adapter(b, palette=_ORB3_T3_PALETTE)
    # 1. Spoke-knuckle pressure-seal docking flange & EVA airlock hatches at 30 & 60 deg
    t3.add_machined_anchor_flange(
        a, center=(R - 20.4, 0.0, 0.0), outer_r=4.6, inner_r=3.0, height=0.72,
        bolt_count=12, gusset_count=6, rot=(0.0, math.pi * 0.5, 0.0),
        mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    for deg in (15.0, 30.0, 45.0, 60.0, 75.0):
        ang = math.radians(deg)
        ca, sa = math.cos(ang), math.sin(ang)
        # Bolted micrometeoroid Whipple-shield armor tiles along dorsal hull carapace
        t3.add_ballistic_reactive_armor_tile(
            a, center=((R + 4.0) * ca, (R + 4.0) * sa, +9.88), width=3.6, height=2.6, thick=0.22,
            rot=(math.pi * 0.5, 0.0, ang), tile_mat="hull", frame_mat="gunmetal",
            backing_mat="dark", bolt_mat="chrome", stripe_mat="hazard",
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=((R - 4.0) * ca, (R - 4.0) * sa, -9.85), width=2.4, height=1.8, thick=0.14,
            cols=3, rows=2, bolt_r=0.06, rot=(math.pi, 0.0, ang),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
    for deg in (22.5, 67.5):
        ang = math.radians(deg)
        ca, sa = math.cos(ang), math.sin(ang)
        t3.add_cooling_fin_heatsink_block(
            a, center=((R + 15.8) * ca, (R + 15.8) * sa, +4.2), width=5.4, depth=0.65, height=2.8, fin_count=14,
            rot=(0.0, 0.0, ang + math.pi * 0.5), fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=((R + 15.4) * ca, (R + 15.4) * sa, -4.6), pipe_r=0.45, bend_r=1.0, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, ang), pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=((R + 15.6) * ca, (R + 15.6) * sa, -2.0), radius=0.48, spokes=5, stem_h=0.42,
            rot=(0.0, math.pi * 0.5, ang), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
    for deg in (30.0, 60.0):
        ang = math.radians(deg)
        ca, sa = math.cos(ang), math.sin(ang)
        t3.add_machined_anchor_flange(
            a, center=(R * ca, R * sa, +13.3), outer_r=3.2, inner_r=2.1, height=0.48,
            bolt_count=10, gusset_count=5, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_braided_hose_loom(
            a, p0=((R + 9.0) * ca, (R + 9.0) * sa, +9.8), p1=((R + 12.0) * ca, (R + 12.0) * sa, +8.4),
            p2=((R + 14.0) * ca, (R + 14.0) * sa, +5.0), p3=((R + 14.2) * ca, (R + 14.2) * sa, +1.5),
            radius=0.22, strands=2, n_clamps=5, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
        )


# ---------------------------------------------------------------------------
# 3. `orb3_radial_spoke_truss_140m` — Sculpted 140m Radial Structural Spoke
#    Spans local X = 0.0..140.0m (connects Axial Collar R=52m -> Ring Knuckle R=192m!)
# ---------------------------------------------------------------------------
def build_orb3_radial_spoke_truss_140m(b: OrbitalBuilder) -> None:
    """140m structural radial spoke combining tapered white aerodynamic fairings with dark truss core."""
    # 1. Central pressurized cylindrical transit/elevator tube spanning full 140m
    b.tube((0.0, 0.0, 0.0), (140.0, 0.0, 0.0), 3.4, "orb3_pearl_hull", segs=28, bucket="smooth")
    for rx in range(8, 136, 10):
        b.bolted_flange((float(rx), 0.0, 0.0), 3.35, rot=(0.0, math.pi * 0.5, 0.0), n_bolts=10, mat="orb3_titanium")

    # 2. Exposed 3D triangulated forged-gunmetal Warren truss spine enveloping transit tube
    b.truss_span((4.0, 0.0, 0.0), (136.0, 0.0, 0.0), width=10.6, height=9.2, n_bays=22, chord_r=0.38, mat="orb3_gunmetal")

    # 3. Bold Sweeping Tapered White-Composite Aerodynamic Fairing Shrouds on Top, Bottom & Ends (80/20!)
    for x0, x1, w0, w1, h0, h1 in (
        (0.0,   24.0, 14.2, 11.4, 12.6, 10.2),
        (116.0, 140.0, 11.4, 14.2, 10.2, 12.6),
    ):
        p0 = chamfer_rect_pts(w0, h0, 2.6)
        p1 = chamfer_rect_pts(w1, h1, 2.2)
        rings = [[(x0, py, pz) for py, pz in p0], [(x1, py, pz) for py, pz in p1]]
        b.loft_sections(rings, mat="orb3_pearl_hull", bucket="mega", cap_bottom=True, cap_top=True)

    # Dorsal & Ventral continuous sweeping white aerodynamic shroud blades spanning middle 96m
    for sz in (-1.0, 1.0):
        b.chamfer_box((70.0, 0.0, sz * 5.2), (104.0, 7.6, 2.4), cut=1.1, mat="orb3_pearl_hull", bucket="mega", axis="X")
        b.chamfer_box((70.0, 0.0, sz * 6.3), (96.0, 3.8, 0.65), cut=0.35, mat="orb3_titanium", bucket="shell", axis="X")
        for sy in (-3.85, +3.85):
            b.box((70.0, sy, sz * 5.2), (92.0, 0.16, 0.24), "orb3_emi_cyan", bucket="raw")

    # 4. Mid-Span Boost / Pressurized Maintenance Transfer Node at X = 70m!
    b.chamfer_box((70.0, 0.0, 0.0), (14.0, 15.2, 13.6), cut=2.8, mat="orb3_pearl_hull", bucket="mega", axis="X")
    b.chamfer_box((70.0, 0.0, 0.0), (6.5, 16.2, 14.4), cut=2.8, mat="orb3_titanium", bucket="shell", axis="X")
    for sy in (-7.9, +7.9):
        b.box((70.0, sy, 0.0), (5.0, 0.35, 3.6), "orb3_obsidian_glaze", bucket="shell")
        b.box((70.0, sy * 1.02, -2.2), (5.2, 0.16, 0.25), "orb3_emi_amber", bucket="raw")
        b.rcs_thruster_pod((70.0, sy * 1.08, +4.8), scale=1.1)

    # 5. Quad External Coolant & Cryo Propellant Mains flanking the truss with bolted gold-foil couplings
    for sy in (-5.6, +5.6):
        b.tube((18.0, sy, -1.8), (122.0, sy, -1.8), 0.55, "orb3_titanium", segs=14, bucket="smooth")
        b.tube((18.0, sy, +1.8), (122.0, sy, +1.8), 0.42, "orb3_accent_orange", segs=12, bucket="smooth")
        for gx in (28.0, 44.0, 58.0, 82.0, 96.0, 112.0):
            b.cylinder((gx, sy, -1.8), 0.92, 2.2, "orb3_gold_foil", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
            b.bolted_flange((gx, sy, +1.8), 0.44, rot=(0.0, math.pi * 0.5, 0.0), n_bolts=6, mat="orb3_titanium")

    # Wave 6F Tier-3 Radial Spoke Pressure-Seal Bulkhead Flanges, Umbilicals, Whipple Shields & Valve Stations
    a = t3.Tier3Adapter(b, palette=_ORB3_T3_PALETTE)
    # 1. End-to-end pressure-seal docking flanges & mid-span transfer node airlock flanges
    for fx in (1.2, 62.6, 77.4, 138.8):
        t3.add_machined_anchor_flange(
            a, center=(fx, 0.0, 0.0), outer_r=3.9, inner_r=2.8, height=0.52,
            bolt_count=12, gusset_count=6, rot=(0.0, math.pi * 0.5, 0.0),
            mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
    # 2. External braided cryo umbilical looms, flanged manifold elbows, rotary shutoff valves & Whipple shields
    for sy in (-1.0, 1.0):
        t3.add_braided_hose_loom(
            a, p0=(24.0, sy * 5.2, 0.0), p1=(48.0, sy * 5.8, -0.6),
            p2=(92.0, sy * 5.8, -0.6), p3=(116.0, sy * 5.2, 0.0),
            radius=0.18, strands=3, n_clamps=6, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
        )
        for mx in (36.0, 104.0):
            t3.add_flanged_pipe_elbow_manifold(
                a, center=(mx, sy * 5.4, -1.8), pipe_r=0.34, bend_r=0.72, angle_deg=90.0, bolt_count=8,
                rot=(0.0, 0.0, -math.pi * 0.5 if sy < 0 else math.pi * 0.5),
                pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
            t3.add_rotary_handwheel_valve(
                a, center=(mx + 1.8, sy * 5.9, -1.8), radius=0.42, spokes=5, stem_h=0.38,
                rot=(sy * math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
            )
            t3.add_ballistic_reactive_armor_tile(
                a, center=(mx, sy * 3.85, +5.2), width=3.4, height=2.2, thick=0.18,
                rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi), tile_mat="hull", frame_mat="gunmetal",
                backing_mat="dark", bolt_mat="chrome", stripe_mat="hazard",
            )
        t3.add_gusset_bracket_rib(
            a, center=(70.0, sy * 6.8, +5.2), length=1.80, height=1.50, thick=0.14, flange_w=0.38,
            lightening_holes=2, rot=(0.0, 0.0, math.pi * 0.5 if sy > 0 else -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(70.0, sy * 7.4, +6.45), radius=0.24, height=0.42,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )


# ---------------------------------------------------------------------------
# 4. `orb3_capital_drydock_cradle_110m` — Colossal 110m Open-Frame Capital Drydock
#    Y = -55..+55m (110m long), X = -24..+24m (48m wide), Z = -18..+18m (36m tall)
#    Open clear interior bay: 38m wide x 28m tall!
# ---------------------------------------------------------------------------
def build_orb3_capital_drydock_cradle_110m(b: OrbitalBuilder) -> None:
    """Colossal 110m x 48m x 36m open-frame orbital starship drydock gantry cradle."""
    # 1. Colossal Unbroken Dorsal & Ventral White-Composite Spine Carapaces (110m long!)
    b.chamfer_box((0.0, 0.0, +16.2), (16.5, 110.0, 4.6), cut=2.2, mat="orb3_pearl_hull", bucket="mega", axis="Y")
    b.chamfer_box((0.0, 0.0, -16.2), (18.5, 110.0, 4.8), cut=2.4, mat="orb3_pearl_hull", bucket="mega", axis="Y")
    b.truss_span((0.0, -52.0, +12.6), (0.0, +52.0, +12.6), width=9.5, height=2.6, n_bays=18, chord_r=0.28, mat="orb3_gunmetal")
    b.truss_span((0.0, -52.0, -12.6), (0.0, +52.0, -12.6), width=11.0, height=2.6, n_bays=18, chord_r=0.28, mat="orb3_gunmetal")

    # Twin Longitudinal Side Service Walkways / Flank Gantry Spines at X = +-22.5m
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 22.8, 0.0, -4.5), (3.8, 108.0, 4.2), cut=0.85, mat="orb3_pearl_hull", bucket="mega", axis="Y")
        b.chamfer_box((sx * 22.8, 0.0, +7.2), (3.4, 108.0, 3.4), cut=0.75, mat="orb3_titanium", bucket="shell", axis="Y")
        b.truss_span((sx * 21.8, -51.0, +1.4), (sx * 21.8, +51.0, +1.4), width=2.4, height=6.4, n_bays=20, chord_r=0.22, mat="orb3_gunmetal")
        b.box((sx * 20.6, 0.0, -4.5), (0.24, 104.0, 0.36), "orb3_emi_cyan", bucket="raw")
        b.box((sx * 20.6, 0.0, +7.2), (0.24, 104.0, 0.32), "orb3_emi_amber", bucket="raw")
        b.box((sx * 20.8, 0.0, -2.6), (0.28, 104.0, 0.55), "orb3_accent_orange", bucket="frame")
        # Walkway guard rails along inner flank gantry deck (-4.5m top = -2.4m)
        for rz in (-1.45, -1.90):
            b.tube((sx * 20.9, -51.0, rz), (sx * 20.9, +51.0, rz), 0.06, "orb3_titanium", segs=8, bucket="smooth")
        for py in range(-48, 52, 8):
            b.cylinder((sx * 20.9, float(py), -1.9), 0.075, 1.15, "orb3_gunmetal", segs=8, bucket="detail")
        for pz in (-5.6, -4.2, -3.2):
            b.tube((sx * 24.4, -52.0, pz), (sx * 24.4, +52.0, pz), 0.36, "orb3_titanium" if pz < -5 else "orb3_gunmetal", segs=12, bucket="smooth")

    # 2. SEVEN MONUMENTAL SWEEPING CURVED WHITE/TITANIUM RIB ARCHES (spaced every 16.5m!)
    arch_ys = (-49.5, -33.0, -16.5, 0.0, +16.5, +33.0, +49.5)
    for idx, ay in enumerate(arch_ys):
        is_portal = (idx in (0, 6))
        rw = 3.8 if is_portal else 2.6
        rd = 3.2 if is_portal else 2.3
        for sx in (-1.0, 1.0):
            pts = [
                (sx *  6.5, ay, +16.4),
                (sx * 16.2, ay, +14.8),
                (sx * 22.6, ay, +10.2),
                (sx * 24.0, ay,  +2.5),
                (sx * 24.0, ay,  -4.5),
                (sx * 22.2, ay, -11.2),
                (sx * 15.8, ay, -15.2),
                (sx *  7.2, ay, -16.4),
            ]
            b.sweep_arch_rib(pts, width=rw, depth=rd, mat="orb3_pearl_hull", bucket="mega", axis_ref=(0.0, 1.0, 0.0))
            in_pts = [(p[0] * 0.90, p[1], p[2] * 0.91) for p in pts]
            b.sweep_arch_rib(in_pts, width=rw * 0.55, depth=rd * 0.52, mat="orb3_titanium", bucket="shell", axis_ref=(0.0, 1.0, 0.0))

            # Articulated Hydraulic MAG-CLAMP & REPAIR MANIPULATOR ARMS on interior arches!
            if idx in (1, 2, 3, 4, 5):
                arm_z = 2.8 if idx % 2 == 0 else -1.8
                b.chamfer_box((sx * 20.2, ay, arm_z), (2.4, 2.8, 3.0), cut=0.45, mat="orb3_gunmetal", bucket="frame")
                p_sh = (sx * 19.2, ay, arm_z)
                p_el = (sx * 13.8, ay + (1.8 if idx % 2 == 0 else -1.8), arm_z + 1.4)
                p_wr = (sx * 11.2, ay + (0.6 if idx % 2 == 0 else -0.6), arm_z - 0.6)
                b.beam(p_sh, p_el, 0.95, 1.15, "orb3_titanium", bucket="frame")
                b.beam(p_el, p_wr, 0.72, 0.85, "orb3_accent_orange", bucket="frame")
                b.tube((sx * 19.2, ay, arm_z - 1.3), (sx * 15.6, ay + (1.0 if idx % 2 == 0 else -1.0), arm_z + 0.5), 0.24, "orb3_gold_foil", segs=12, bucket="smooth")
                b.cylinder(p_el, 0.78, 1.5, "orb3_gunmetal", segs=16, bucket="detail", rot=(math.pi * 0.5, 0.0, 0.0))
                b.chamfer_box(p_wr, (1.4, 2.4, 1.8), cut=0.25, mat="orb3_gunmetal", bucket="detail")
                b.box((p_wr[0] - sx * 0.72, p_wr[1], p_wr[2]), (0.18, 1.8, 1.2), "orb3_emi_amber", bucket="raw")
                # Twin precision magnetic clamp jaws & articulated welding emitter nozzle!
                for dz in (-0.65, +0.65):
                    b.beam((p_wr[0] - sx * 0.4, p_wr[1], p_wr[2] + dz), (p_wr[0] - sx * 1.8, p_wr[1], p_wr[2] + dz * 0.65),
                           0.32, 0.36, "orb3_titanium", bucket="detail")

            # High-Intensity Overhead Floodlight Projector Booms aimed into the ship bay!
            if idx in (1, 2, 3, 4, 5):
                b.beam((sx * 15.5, ay, +13.5), (sx * 12.2, ay, +10.2), 0.65, 0.65, "orb3_gunmetal", bucket="frame")
                b.chamfer_box((sx * 11.8, ay, +9.8), (1.8, 3.2, 1.1), cut=0.22, mat="orb3_gunmetal", bucket="detail", rot=(0.0, sx * math.radians(32), 0.0))
                b.box((sx * 11.3, ay, +9.35), (1.3, 2.6, 0.22), "orb3_emi_warm", bucket="raw", rot=(0.0, sx * math.radians(32), 0.0))

    # 3. Massive Forward & Aft Portal Brow Signage (`HANGAR BAY 01` & `MAG-LOCK DECK`) + Navigation Beacons!
    for sy_end, facing, reg in ((-54.8, "-Y", "hangar_bay_01"), (+54.8, "+Y", "mag_lock_deck")):
        b.chamfer_box((0.0, sy_end, +15.8), (18.0, 2.2, 4.8), cut=0.65, mat="orb3_gunmetal", bucket="shell")
        b.atlas_quad((0.0, sy_end + (-1.15 if facing == "-Y" else +1.15), +15.8), 14.5, 3.8, atlas="signage", region=reg, facing=facing)
        for sx in (-23.6, +23.6):
            for sz in (-12.5, +12.5):
                b.sphere((sx, sy_end, sz), 0.85, "orb3_emi_red" if sz > 0 else "orb3_emi_cyan", u_segs=12, v_segs=8, bucket="raw")

    # 4. Twin Traveling Overhead Bridge-Crane Hoist Beams inside dorsal spine!
    for cy, hx in ((-10.0, +4.2), (+24.0, -5.5)):
        b.chamfer_box((0.0, cy, +11.2), (24.0, 2.4, 1.8), cut=0.35, mat="orb3_accent_orange", bucket="frame")
        b.chamfer_box((hx, cy, +9.8), (3.8, 3.2, 2.0), cut=0.35, mat="orb3_gunmetal", bucket="detail")
        b.cylinder((hx, cy - 0.8, +9.0), 0.55, 2.6, "orb3_gold_foil", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.box((hx, cy, +8.75), (2.4, 1.8, 0.24), "orb3_emi_amber", bucket="raw")

    # 5. Dorsal Aft Umbilical Docking Collar Bulkhead (keeps entire 110m ship bay 100% open end-to-end!)
    b.chamfer_box((0.0, +55.5, +16.2), (14.5, 4.5, 5.2), cut=1.2, mat="orb3_titanium", bucket="shell", axis="Y")
    b.ring((0.0, +57.8, +16.2), 3.6, 2.4, 1.4, "orb3_gunmetal", segs=24, bucket="frame", rot=(math.pi * 0.5, 0.0, 0.0))

    # Wave 6F Tier-3 Capital Drydock Zero-G Hydraulic Clamps, Umbilical Looms & Gantry Engineering
    # (Preserves 100% open 38m x 28m x 110m starship drydock bay & flank service walkways!)
    a = t3.Tier3Adapter(b, palette=_ORB3_T3_PALETTE)
    # 1. Aft dorsal umbilical pressure-seal airlock anchor flange
    t3.add_machined_anchor_flange(
        a, center=(0.0, +57.8, +16.2), outer_r=3.6, inner_r=2.4, height=0.55,
        bolt_count=12, gusset_count=6, rot=(math.pi * 0.5, 0.0, 0.0),
        mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    for sx in (-1.0, 1.0):
        # 2. Heavy telescoping hydraulic stabilizer pistons on interior mag-clamp booms + arch gusset ribs
        for ay in (-33.0, 0.0, +33.0):
            t3.add_telescoping_hydraulic_piston(
                a, p0=(sx * 21.8, ay, +6.2), p1=(sx * 16.5, ay, +2.6),
                barrel_r=0.28, extend_frac=0.45, stages=2, barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome",
            )
            t3.add_gusset_bracket_rib(
                a, center=(sx * 21.6, ay, -6.4), length=1.80, height=1.60, thick=0.14, flange_w=0.38,
                lightening_holes=2, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
            t3.add_recessed_hex_bolt_plate(
                a, center=(sx * 24.72, ay, -4.5), width=2.2, height=1.6, thick=0.12,
                cols=3, rows=2, bolt_r=0.055, rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0),
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
        # 3. Full-length flank braided umbilical looms, cryo fuel manifolds, rotary valves & control breaker panels
        t3.add_braided_hose_loom(
            a, p0=(sx * 24.4, -46.0, -3.5), p1=(sx * 24.8, -15.0, -4.2),
            p2=(sx * 24.8, +15.0, -4.2), p3=(sx * 24.4, +46.0, -3.5),
            radius=0.22, strands=3, n_clamps=7, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sx * 24.2, -16.5, +7.2), pipe_r=0.36, bend_r=0.78, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
            pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(sx * 24.5, -14.5, +7.2), radius=0.45, spokes=5, stem_h=0.40,
            rot=(0.0, sx * math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_industrial_toggle_breaker_panel(
            a, center=(sx * 20.9, 0.0, -1.35), width=1.10, height=0.82, depth=0.16, cols=4, rows=2,
            rot=(0.0, 0.0, -math.pi * 0.5 if sx > 0 else math.pi * 0.5),
            panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(sx * 22.8, -53.8, +9.2), radius=0.36, height=0.64,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )


# ---------------------------------------------------------------------------
# 5. `orb3_cantilever_docking_arm_80m` — Sweeping 80m Tapered Docking Pier & Pad
#    Y = 0..+80m (root at Y=0, octagonal pad centered at Y=+62m, Z=0.0 deck!)
# ---------------------------------------------------------------------------
def build_orb3_cantilever_docking_arm_80m(b: OrbitalBuilder) -> None:
    """Sweeping 80m tapered orbital docking pier with octagonal sci-fi landing pad (ZERO 'H'!)."""
    # 1. Sweeping Tapered White-Composite & Titanium Cantilevered Pier Arm (Y = 0..+46m)
    pier_rings = [
        [(px,  0.0, pz) for px, pz in chamfer_rect_pts(15.5, 11.0, 2.8)],
        [(px, 16.0, pz - 1.2) for px, pz in chamfer_rect_pts(12.2, 8.2, 2.2)],
        [(px, 44.0, pz - 2.4) for px, pz in chamfer_rect_pts(9.6, 5.4, 1.6)],
    ]
    b.loft_sections(pier_rings, mat="orb3_pearl_hull", bucket="mega", cap_bottom=True, cap_top=True)
    b.truss_span((0.0, 6.0, -5.8), (0.0, 62.0, -4.6), width=6.2, height=3.2, n_bays=16, chord_r=0.26, mat="orb3_gunmetal")
    # Diagonal under-pad heavy titanium blast support struts
    for sx in (-1.0, 1.0):
        b.beam((sx * 4.5, 34.0, -5.8), (sx * 12.5, 56.0, -3.4), 1.05, 1.25, "orb3_titanium", bucket="frame")
        b.beam((sx * 4.5, 42.0, -5.4), (sx * 12.5, 68.0, -3.4), 1.05, 1.25, "orb3_titanium", bucket="frame")
        b.tube((sx * 5.8, 4.0, -1.8), (sx * 5.8, 44.0, -1.8), 0.42, "orb3_accent_orange", segs=12, bucket="smooth")
        for fy in (10.0, 22.0, 34.0):
            b.bolted_flange((sx * 5.8, fy, -1.8), 0.42, rot=(math.pi * 0.5, 0.0, 0.0), n_bolts=6, mat="orb3_titanium")

    # Armored pressurized boarding corridor gallery atop pier spine (Y = 2..42m)
    b.chamfer_box((0.0, 22.0, +3.2), (5.8, 40.0, 4.2), cut=0.95, mat="orb3_pearl_hull", bucket="shell", axis="Y")
    for sx in (-2.95, +2.95):
        b.box((sx, 22.0, +3.6), (0.18, 34.0, 1.45), "orb3_obsidian_glaze", bucket="shell")
        b.box((sx * 1.01, 22.0, +2.65), (0.16, 34.0, 0.22), "orb3_emi_cyan", bucket="raw")
        for my in range(8, 40, 4):
            b.box((sx * 1.02, float(my), +3.6), (0.16, 0.24, 1.65), "orb3_titanium", bucket="detail")

    # 2. Armored Umbilical Airlock Gatehouse & Telescoping Boarding Bellows facing the landing pad!
    b.chamfer_box((0.0, 43.2, +3.6), (11.5, 4.8, 7.2), cut=1.4, mat="orb3_titanium", bucket="shell", axis="Y")
    b.chamfer_box((0.0, 45.6, +2.2), (4.6, 1.2, 4.4), cut=0.85, mat="orb3_gunmetal", bucket="frame", axis="Y")
    for by in (46.4, 47.0, 47.6):
        b.ring((0.0, by, +2.2), 2.15, 1.72, 0.36, "orb3_titanium", segs=20, bucket="detail", rot=(math.pi * 0.5, 0.0, 0.0))
    b.atlas_quad((0.0, 45.7, +5.8), 7.8, 2.1, atlas="signage", region="sector_07_transit", facing="+Y")
    b.box((0.0, 45.75, +4.45), (8.6, 0.16, 0.24), "orb3_emi_cyan", bucket="raw")

    # 3. Monumental 36m x 36m Octagonal External Orbital Landing Pad Deck (centered at Y = 62m, Z = 0.0!)
    p_top = [(x, y + 62.0) for (x, y) in octagon_pts(18.5)]
    p_bot = [(x, y + 62.0) for (x, y) in octagon_pts(14.8)]
    b.loft_xy_layers([(-3.8, p_bot), (-0.12, p_top)], mat="orb3_pearl_hull", bucket="mega")
    b.ring((0.0, 62.0, -0.05), 18.6, 15.8, 0.48, "orb3_titanium", segs=8, bucket="shell", rot=(0.0, 0.0, math.pi / 8.0))
    b.pad_deck_quad((0.0, 62.0, 0.02), size=29.0, mat="orb3_pad_deck")

    # 4. Crisp Cyan/Amber Perimeter Pad Strobe Bollards, Refueling Booms & Laser Approach Emitter Rails!
    for i in range(8):
        a = i * math.pi / 4.0 + math.pi / 8.0
        px, py = math.cos(a) * 16.8, 62.0 + math.sin(a) * 16.8
        b.chamfer_box((px, py, 0.45), (0.85, 0.85, 0.90), cut=0.18, mat="orb3_gunmetal", bucket="detail")
        b.cylinder((px, py, 1.02), 0.24, 0.36, "orb3_emi_amber" if i % 2 == 0 else "orb3_emi_cyan", segs=12, bucket="raw")

    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 11.2, 77.5, -0.8), (2.4, 6.8, 2.2), cut=0.45, mat="orb3_titanium", bucket="shell")
        b.box((sx * 11.2, 81.0, -0.4), (1.2, 0.28, 0.55), "orb3_emi_red" if sx < 0 else "orb3_emi_cyan", bucket="raw")
        b.radiator_fin_pack((sx * 13.5, 62.0, -2.2), width=8.5, height=2.4, depth=1.6, n_fins=12,
                            mat="orb3_gunmetal", glow_mat=None, rot=(0.0, 0.0, sx * math.pi * 0.5))
        # Twin pad-side cryogenic fueling tower arms!
        b.cylinder((sx * 14.8, 49.5, 2.0), 0.65, 4.2, "orb3_titanium", segs=14, bucket="detail")
        b.beam((sx * 14.8, 49.5, 3.8), (sx * 11.8, 52.5, 3.2), 0.32, 0.38, "orb3_accent_orange", bucket="detail")
        b.cylinder((sx * 15.6, 49.5, 1.5), 1.15, 2.8, "orb3_gold_foil", segs=16, bucket="smooth")

    # Wave 6F Tier-3 Cantilever Docking Arm Airlock Collar, Cryo Fuel Manifolds & Pad Tie-Downs (29m pad 100% CLEAR!)
    a = t3.Tier3Adapter(b, palette=_ORB3_T3_PALETTE)
    # 1. Telescoping boarding bellows pressure-seal anchor flange & overhead blast-door track
    t3.add_machined_anchor_flange(
        a, center=(0.0, 47.8, +2.2), outer_r=2.35, inner_r=1.65, height=0.40,
        bolt_count=12, gusset_count=6, rot=(math.pi * 0.5, 0.0, 0.0),
        mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_sliding_door_track_and_seal(
        a, center=(0.0, 45.8, +4.4), length=4.6, track_w=0.26, track_h=0.14, is_overhead=True,
        track_mat="gunmetal", rail_mat="chrome", seal_mat="rubber", carriage_mat="frame",
    )
    # 2. Pad-perimeter recessed tie-down D-rings (strictly outside 29m center landing zone!), cryo fuel elbows & valves
    for sx in (-1.0, 1.0):
        for py in (53.0, 62.0, 71.0):
            t3.add_tie_down_d_ring_recess(
                a, center=(sx * 15.6, py, 0.03), size=0.68, depth=0.08, ring_r=0.18,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sx * 14.8, 49.5, 0.45), pipe_r=0.28, bend_r=0.62, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
            pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(sx * 14.2, 48.2, 1.45), radius=0.34, spokes=5, stem_h=0.30,
            rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_braided_hose_loom(
            a, p0=(sx * 5.6, 8.0, -2.4), p1=(sx * 5.6, 20.0, -3.0),
            p2=(sx * 5.6, 32.0, -3.0), p3=(sx * 5.6, 44.0, -2.6),
            radius=0.16, strands=3, n_clamps=6, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
        )
        t3.add_gusset_bracket_rib(
            a, center=(sx * 5.6, 43.2, +0.2), length=1.40, height=1.20, thick=0.11, flange_w=0.30,
            lightening_holes=2, rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(sx * 11.2, 79.8, 0.35), radius=0.28, height=0.52,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx * 5.6, 43.2, +4.2), width=1.40, height=1.05, thick=0.08,
            cols=3, rows=2, bolt_r=0.036, rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )


# ---------------------------------------------------------------------------
# 6. `orb3_solar_thermal_wing_140m` — 140m Twin-Blade Solar & Radiator Array
#    Spans local X = 0..+140m (rotary gimbal hub at X=0!)
# ---------------------------------------------------------------------------
def build_orb3_solar_thermal_wing_140m(b: OrbitalBuilder) -> None:
    """140m twin-blade aerospace photovoltaic & glowing molten-salt thermal radiator array."""
    # 1. Precision Motorized Rotary Gimbal Hub (X = 0..16m)
    b.cylinder((4.5, 0.0, 0.0), 5.4, 9.0, "orb3_pearl_hull", segs=28, bucket="smooth", r_top=4.4, rot=(0.0, math.pi * 0.5, 0.0))
    b.bolted_flange((9.5, 0.0, 0.0), 4.1, rot=(0.0, math.pi * 0.5, 0.0), n_bolts=12, mat="orb3_titanium")
    b.cylinder((12.8, 0.0, 0.0), 4.2, 4.6, "orb3_gold_foil", segs=28, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((15.2, 0.0, 0.0), 4.5, 3.6, 1.4, "orb3_gunmetal", segs=24, bucket="frame", rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((15.4, 0.0, 0.0), 4.65, 4.45, 0.35, "orb3_emi_amber", segs=24, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    # 4 Rotary Servo Gimbal Hydraulic Cylinders around hub!
    for i in range(4):
        a = i * math.pi * 0.5 + math.pi * 0.25
        cy, cz = math.cos(a) * 4.8, math.sin(a) * 4.8
        b.tube((2.5, cy * 1.15, cz * 1.15), (14.5, cy * 0.85, cz * 0.85), 0.35, "orb3_titanium", segs=12, bucket="smooth")

    # 2. Tensioned Central Titanium Spine Mast (X = 15..140m)
    b.truss_span((15.0, 0.0, 0.0), (138.0, 0.0, 0.0), width=2.8, height=2.6, n_bays=24, chord_r=0.18, mat="orb3_titanium")
    b.chamfer_box((139.0, 0.0, 0.0), (2.4, 3.2, 2.4), cut=0.5, mat="orb3_pearl_hull", bucket="shell")
    b.sphere((140.4, 0.0, 0.0), 0.72, "orb3_emi_red", u_segs=12, v_segs=8, bucket="raw")

    # 3. Twin Sweeping Iridescent Photovoltaic Solar Array Wings (Y = +3..+22m, 6 hinged panels!)
    for idx in range(6):
        x0 = 20.0 + idx * 19.2
        xc = x0 + 8.8
        w_span = 18.2 - idx * 1.15
        yc = 3.0 + w_span * 0.5
        b.box((xc, yc, 0.0), (17.8, w_span, 0.28), "orb3_titanium", bucket="frame")
        b.box((xc, yc, 0.0), (17.1, w_span - 0.75, 0.34), "orb3_solar_cell", bucket="raw")
        for gx in (-5.4, 0.0, +5.4):
            b.box((xc + gx, yc, 0.0), (0.18, w_span - 0.6, 0.38), "orb3_gold_foil", bucket="detail")
        for gy_frac in (0.20, 0.40, 0.60, 0.80):
            b.box((xc, 3.0 + w_span * gy_frac, 0.0), (17.2, 0.16, 0.38), "orb3_titanium", bucket="detail")
        b.beam((x0 + 3.5, 1.3, 0.0), (x0 + 3.5, 3.2, 0.0), 0.45, 0.55, "orb3_gunmetal", bucket="detail")
        b.beam((x0 + 14.0, 1.3, 0.0), (x0 + 14.0, 3.2, 0.0), 0.45, 0.55, "orb3_gunmetal", bucket="detail")

    # 4. Glowing Molten-Salt Thermal Radiator Fin Wings (Y = -3..-19m, 5 segmented radiator bays!)
    for idx in range(5):
        x0 = 22.0 + idx * 21.5
        xc = x0 + 9.8
        w_rad = 15.2 - idx * 0.95
        yc = -(3.0 + w_rad * 0.5)
        # Perimeter forged-gunmetal frame rails (leaving interior open for glowing molten-salt fins!)
        b.box((xc, -3.3, 0.0), (19.6, 0.65, 0.50), "orb3_gunmetal", bucket="frame")
        b.box((xc, -(3.0 + w_rad - 0.3), 0.0), (19.6, 0.65, 0.50), "orb3_gunmetal", bucket="frame")
        b.box((x0 + 0.35, yc, 0.0), (0.65, w_rad, 0.50), "orb3_gunmetal", bucket="frame")
        b.box((x0 + 19.25, yc, 0.0), (0.65, w_rad, 0.50), "orb3_gunmetal", bucket="frame")
        # Glowing cherry-amber molten-salt radiator sheet visible from BOTH top & bottom!
        b.box((xc, yc, 0.0), (18.4, w_rad - 1.2, 0.30), "orb3_emi_radiator", bucket="raw")
        for r_i in range(9):
            rx = (x0 + 1.4) + r_i * 2.10
            b.tube((rx, -3.2, 0.0), (rx, -(3.0 + w_rad - 0.4), 0.0), 0.18, "orb3_gunmetal", segs=8, bucket="smooth")
        b.tube((x0 + 1.0, -2.5, 0.0), (x0 + 18.8, -2.5, 0.0), 0.36, "orb3_titanium", segs=12, bucket="smooth")
        b.beam((x0 + 4.0, -1.3, 0.0), (x0 + 4.0, -3.2, 0.0), 0.48, 0.58, "orb3_gunmetal", bucket="detail")
        b.beam((x0 + 15.5, -1.3, 0.0), (x0 + 15.5, -3.2, 0.0), 0.48, 0.58, "orb3_gunmetal", bucket="detail")

    # Wave 6F Tier-3 Solar-Thermal Wing Rotary Gimbal Servo Pistons, Coolant Manifolds & Heatsink Blocks
    a = t3.Tier3Adapter(b, palette=_ORB3_T3_PALETTE)
    # 1. Rotary gimbal root pressure-seal anchor flange + 4 telescoping gimbal servo actuators
    t3.add_machined_anchor_flange(
        a, center=(1.0, 0.0, 0.0), outer_r=5.2, inner_r=3.6, height=0.65,
        bolt_count=12, gusset_count=6, rot=(0.0, math.pi * 0.5, 0.0),
        mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    for i in range(4):
        ang = i * math.pi * 0.5
        cy, cz = math.cos(ang) * 4.5, math.sin(ang) * 4.5
        t3.add_telescoping_hydraulic_piston(
            a, p0=(3.0, cy * 1.05, cz * 1.05), p1=(14.0, cy * 0.85, cz * 0.85),
            barrel_r=0.26, extend_frac=0.45, stages=2, barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome",
        )
    # 2. Molten-salt thermal loop flanged elbows, rotary isolation valves, braided power looms & cooling-fin blocks
    for rx in (24.0, 66.0, 108.0):
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(rx, -2.4, 0.0), pipe_r=0.28, bend_r=0.62, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, -math.pi * 0.5), pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(rx + 1.8, -2.4, +0.9), radius=0.32, spokes=5, stem_h=0.28,
            rot=(0.0, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_cooling_fin_heatsink_block(
            a, center=(rx, +2.0, +0.9), width=3.8, depth=0.45, height=1.2, fin_count=14,
            rot=(math.pi * 0.5, 0.0, 0.0), fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=(rx, 0.0, +1.35), width=1.8, height=1.4, thick=0.10, cols=3, rows=2, bolt_r=0.04,
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
    t3.add_braided_hose_loom(
        a, p0=(16.0, +1.8, 0.0), p1=(56.0, +2.2, 0.4),
        p2=(96.0, +2.2, 0.4), p3=(134.0, +1.8, 0.0),
        radius=0.14, strands=3, n_clamps=7, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
    )
    t3.add_fresnel_strobe_beacon(
        a, center=(139.0, 0.0, +1.35), radius=0.28, height=0.52,
        base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_red",
    )


# ---------------------------------------------------------------------------
# 7. `orb3_fusion_reactor_bulb_64m` — Ventral 64m Armored Fusion Reactor Pod
#    Z = -64..0m (mounts flush under axial command core at Z = -60m!)
# ---------------------------------------------------------------------------
def build_orb3_fusion_reactor_bulb_64m(b: OrbitalBuilder) -> None:
    """Ventral 64m armored fusion containment reactor bulb w/ titanium petals & plasma rings."""
    # 1. Upper Docking Collar & Magnetic Neck (Z = -14..0m)
    b.lathe([(14.5, 0.0), (15.6, -3.0), (12.2, -10.0), (11.5, -14.0)], segs=40, mat="orb3_titanium", bucket="smooth")
    b.ring((0.0, 0.0, -7.5), 14.2, 11.8, 2.2, "orb3_gunmetal", segs=40, bucket="frame")

    # 2. Central Glowing Electric-Azure Fusion Plasma Containment Core & Toroidal Coils (Z = -48..-14m)
    b.sphere((0.0, 0.0, -31.0), (11.2, 11.2, 15.5), "orb3_emi_plasma", u_segs=36, v_segs=24, bucket="raw")
    for rz, r_out, r_in, h in (
        (-18.5, 14.2, 10.6, 2.4),
        (-24.8, 16.4, 12.2, 2.8),
        (-31.0, 17.2, 12.8, 3.2),
        (-37.2, 16.4, 12.2, 2.8),
        (-43.5, 14.2, 10.6, 2.4),
    ):
        b.ring((0.0, 0.0, rz), r_out, r_in, h, "orb3_gunmetal", segs=48, bucket="shell")
        b.ring((0.0, 0.0, rz), r_out + 0.25, r_out - 0.15, 0.45, "orb3_emi_cyan", segs=48, bucket="raw")

    # 3. 8 Sweeping Curved Pearl-White & Titanium Armored Heat-Shield Petals + Cryo Manifolds!
    for i in range(8):
        a = i * math.pi / 4.0
        b.push_xform(Matrix.Rotation(a, 4, "Z"))
        petal_pts = [
            (13.2, 0.0, -11.5),
            (17.8, 0.0, -20.0),
            (19.6, 0.0, -31.0),
            (18.0, 0.0, -42.5),
            (13.8, 0.0, -52.0),
            ( 9.5, 0.0, -58.5),
        ]
        b.sweep_arch_rib(petal_pts, width=3.8, depth=2.6, mat="orb3_pearl_hull", bucket="mega", axis_ref=(0.0, 1.0, 0.0))
        in_pts = [(p[0] - 1.4, p[1], p[2]) for p in petal_pts]
        b.sweep_arch_rib(in_pts, width=2.2, depth=1.4, mat="orb3_titanium", bucket="shell", axis_ref=(0.0, 1.0, 0.0))
        # Magnetic field injector cylinders clamped onto equatorial coil + cryo feed manifolds
        b.cylinder((17.8, 0.0, -31.0), 1.45, 4.2, "orb3_titanium", segs=18, bucket="detail", rot=(0.0, math.pi * 0.5, 0.0))
        b.bolted_flange((19.2, 0.0, -31.0), 1.35, rot=(0.0, math.pi * 0.5, 0.0), n_bolts=8, mat="orb3_gold_foil")
        b.tube((15.0, 1.8, -14.0), (14.5, 1.8, -48.0), 0.46, "orb3_titanium", segs=12, bucket="smooth")
        b.bolted_flange((14.8, 1.8, -24.0), 0.48, n_bolts=6, mat="orb3_gunmetal")
        b.bolted_flange((14.6, 1.8, -38.0), 0.48, n_bolts=6, mat="orb3_gunmetal")
        if i % 2 == 0:
            b.cylinder((15.4, 0.0, -16.0), 1.9, 6.2, "orb3_gold_foil", segs=22, bucket="smooth", rot=(0.0, math.radians(-18), 0.0))
        # Ventral exhaust diverter fin vane
        b.beam((10.5, 0.0, -55.0), (12.6, 0.0, -63.0), 0.55, 2.2, "orb3_titanium", bucket="detail")
        b.pop_xform()

    # 4. Ventral Plasma Exhaust Venturi Nozzle & Magnetic Diverter Crown (Z = -64..-50m)
    b.lathe([(12.5, -50.0), (10.4, -56.0), (12.8, -62.0), (11.6, -64.0), (9.2, -60.0)],
            segs=40, mat="orb3_gunmetal", bucket="smooth")
    b.ring((0.0, 0.0, -63.2), 11.4, 9.6, 1.2, "orb3_emi_plasma", segs=40, bucket="raw")

    # Wave 6F Tier-3 Fusion Reactor Containment Flanges, Cryo Manifolds, Radiator Fins & Magnetic Injector Detail
    a = t3.Tier3Adapter(b, palette=_ORB3_T3_PALETTE)
    # 1. Dorsal axial-core mating anchor flange
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, -0.35), outer_r=14.6, inner_r=11.0, height=0.70,
        bolt_count=16, gusset_count=8, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    for i in range(4):
        ang = i * math.pi * 0.5
        ca, sa = math.cos(ang), math.sin(ang)
        # 2. High-pressure deuterium/cryo flanged pipe elbows, rotary shutoff valves & cooling-fin heatsinks
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(15.4 * ca, 15.4 * sa, -14.5), pipe_r=0.45, bend_r=1.0, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, ang), pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(15.6 * ca - 2.2 * sa, 15.6 * sa + 2.2 * ca, -19.0), radius=0.48, spokes=5, stem_h=0.42,
            rot=(0.0, math.pi * 0.5, ang), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_cooling_fin_heatsink_block(
            a, center=(18.4 * ca, 18.4 * sa, -31.0), width=4.6, depth=0.58, height=2.6, fin_count=14,
            rot=(0.0, 0.0, ang + math.pi * 0.5), fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
        t3.add_braided_hose_loom(
            a, p0=(14.0 * ca, 14.0 * sa, -12.0), p1=(16.8 * ca, 16.8 * sa, -24.0),
            p2=(16.8 * ca, 16.8 * sa, -38.0), p3=(13.6 * ca, 13.6 * sa, -50.0),
            radius=0.22, strands=3, n_clamps=6, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
        )
        t3.add_gusset_bracket_rib(
            a, center=(13.2 * ca, 13.2 * sa, -9.0), length=2.20, height=1.90, thick=0.16, flange_w=0.44,
            lightening_holes=2, rot=(0.0, 0.0, ang), mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=(19.8 * ca, 19.8 * sa, -22.5), width=2.2, height=1.6, thick=0.12,
            cols=3, rows=2, bolt_r=0.055, rot=(math.pi * 0.5, 0.0, ang + math.pi * 0.5),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )


# ---------------------------------------------------------------------------
# 8. `orb3_comms_sensor_needle_90m` — Sleek 90m Dorsal Aerospace Relay Spire
#    Z = 0..+90m (mounts cleanly atop Axial Command Core at Z = +60m!)
# ---------------------------------------------------------------------------
def build_orb3_comms_sensor_needle_90m(b: OrbitalBuilder) -> None:
    """Sleek 90m dorsal telemetry & deep-space relay spire with shrouded radomes & phased arrays."""
    # 1. Sweeping Tapered Pearl-White Aerodynamic Spire Base Shroud (Z = 0..32m)
    b.loft_xy_layers([
        ( 0.0, octagon_pts(11.5)),
        (10.0, octagon_pts(8.2)),
        (22.0, octagon_pts(5.4)),
        (32.0, octagon_pts(3.6)),
    ], mat="orb3_pearl_hull", bucket="mega")
    b.cylinder((0.0, 0.0, 48.0), 3.1, 36.0, "orb3_titanium", segs=28, bucket="smooth", r_top=1.55)
    b.truss_span((0.0, 0.0, 32.0), (0.0, 0.0, 74.0), width=4.6, height=4.6, n_bays=12, chord_r=0.18, mat="orb3_gunmetal")
    b.cylinder((0.0, 0.0, 77.5), 1.4, 24.5, "orb3_pearl_hull", segs=20, bucket="smooth", r_top=0.35)

    # 2. Concentric Machined Telemetry Rings & Microwave Transponder Decks
    for rz, ro, ri, h in (
        (18.0, 9.2, 6.2, 2.0),
        (34.0, 6.8, 3.2, 1.8),
        (50.0, 5.4, 2.4, 1.4),
        (64.0, 4.2, 1.7, 1.1),
        (76.0, 2.8, 1.1, 0.8),
    ):
        b.ring((0.0, 0.0, rz), ro, ri, h, "orb3_gunmetal", segs=32, bucket="shell")
        b.ring((0.0, 0.0, rz), ro + 0.15, ro - 0.12, 0.30, "orb3_emi_cyan", segs=32, bucket="raw")

    # 3. Three Shrouded Pearl-White & Gold-Trimmed Deep-Space Radome Spheres (120 deg apart!)
    for i in range(3):
        a = i * 2.0 * math.pi / 3.0
        b.push_xform(Matrix.Rotation(a, 4, "Z"))
        b.beam((4.2, 0.0, 24.0), (10.5, 0.0, 27.5), 1.4, 1.6, "orb3_titanium", bucket="frame")
        b.sphere((11.2, 0.0, 29.8), 3.6, "orb3_pearl_hull", u_segs=32, v_segs=20, bucket="smooth")
        b.ring((11.2, 0.0, 29.8), 3.78, 3.45, 0.55, "orb3_gold_foil", segs=32, bucket="detail")
        b.ring((11.2, 0.0, 29.8), 3.72, 3.52, 0.18, "orb3_emi_cyan", segs=32, bucket="raw")
        b.ring((11.2, 0.0, 29.8), 3.74, 3.50, 0.35, "orb3_titanium", segs=28, bucket="detail", rot=(math.pi * 0.5, 0.0, 0.0))
        b.pop_xform()

    # 4. 4 Swept Faceted Phased-Array Telemetry Fins + Parabolic Relay Dishes!
    for i in range(4):
        a = i * math.pi * 0.5 + math.pi * 0.25
        b.push_xform(Matrix.Rotation(a, 4, "Z"))
        blade_pts = [(2.6, 0.0, 36.0), (8.6, 0.0, 42.0), (6.4, 0.0, 56.0), (2.0, 0.0, 62.0)]
        b.sweep_arch_rib(blade_pts, width=0.85, depth=1.6, mat="orb3_pearl_hull", bucket="shell", axis_ref=(0.0, 1.0, 0.0))
        b.box((6.2, 0.0, 46.5), (3.4, 0.95, 7.8), "orb3_solar_cell", bucket="detail")
        b.box((8.8, 0.0, 42.0), (0.28, 0.28, 1.8), "orb3_emi_amber", bucket="raw")
        b.beam((2.2, 0.0, 54.0), (7.5, 0.0, 54.0), 0.65, 0.65, "orb3_gunmetal", bucket="frame")
        b.parabolic_dish_unit((7.8, 0.0, 54.0), radius=3.4 if i % 2 == 0 else 2.4, rot=(0.0, math.radians(65), 0.0))
        b.pop_xform()

    # 5. Blazing Anti-Collision Strobe Crown at Z = +90m
    b.sphere((0.0, 0.0, 90.2), 0.95, "orb3_emi_red", u_segs=14, v_segs=10, bucket="raw")
    for sx in (-4.8, +4.8):
        b.beam((0.0, 0.0, 76.0), (sx, 0.0, 76.0), 0.28, 0.28, "orb3_titanium", bucket="detail")
        b.sphere((sx, 0.0, 76.0), 0.48, "orb3_emi_red", u_segs=10, v_segs=8, bucket="raw")

    # Wave 6F Tier-3 Deep-Space Relay Spire Waveguide Looms, RF Heatsinks, Anchor Flanges & Radome Gussets
    a = t3.Tier3Adapter(b, palette=_ORB3_T3_PALETTE)
    # 1. Base mounting anchor flange + telemetry collar anchor flanges (strictly inside octagonal base flats!)
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 0.35), outer_r=10.2, inner_r=7.6, height=0.65,
        bolt_count=16, gusset_count=8, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    for i in range(4):
        ang = i * math.pi * 0.5
        ca, sa = math.cos(ang), math.sin(ang)
        # 2. Base shroud Whipple-shield panels, RF cooling-fin heatsinks & radome support gussets
        t3.add_ballistic_reactive_armor_tile(
            a, center=(8.6 * ca, 8.6 * sa, 8.5), width=2.8, height=2.2, thick=0.18,
            rot=(0.0, 0.0, ang + math.pi * 0.5), tile_mat="hull", frame_mat="gunmetal",
            backing_mat="dark", bolt_mat="chrome", stripe_mat="hazard",
        )
        t3.add_cooling_fin_heatsink_block(
            a, center=(8.4 * ca, 8.4 * sa, 18.0), width=3.2, depth=0.45, height=1.8, fin_count=12,
            rot=(0.0, 0.0, ang + math.pi * 0.5), fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
        t3.add_gusset_bracket_rib(
            a, center=(5.2 * ca, 5.2 * sa, 34.0), length=1.60, height=1.40, thick=0.12, flange_w=0.34,
            lightening_holes=2, rot=(0.0, 0.0, ang), mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_cable_gland_junction_box(
            a, center=(6.6 * ca, 6.6 * sa, 18.0), width=0.85, height=0.68, depth=0.28, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, ang + math.pi * 0.5), box_mat="gunmetal", lid_mat="frame", led_mat="emi_cyan",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(5.2 * ca, 5.2 * sa, 50.85), radius=0.24, height=0.44,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_red",
        )
    # 3. Vertical braided RF waveguide looms climbing the spire core
    for sgn in (-1.0, 1.0):
        t3.add_braided_hose_loom(
            a, p0=(sgn * 6.8, 0.0, 10.0), p1=(sgn * 4.2, 0.0, 28.0),
            p2=(sgn * 2.8, 0.0, 50.0), p3=(sgn * 1.8, 0.0, 72.0),
            radius=0.16, strands=2, n_clamps=6, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
        )


# ---------------------------------------------------------------------------
# 9. `orb3_fuel_depot_pod_48m` — Modular Insulated Gold-Foil Propellant Pod
#    48m x 22m x 20m (X = -24..+24m)
# ---------------------------------------------------------------------------
def build_orb3_fuel_depot_pod_48m(b: OrbitalBuilder) -> None:
    """Modular cluster of insulated gold-foil & pearl-white propellant tanks in chamfered frame."""
    for sx in (-22.0, -7.5, +7.5, +22.0):
        b.chamfer_box((sx, 0.0, 0.0), (2.4, 21.6, 19.6), cut=4.2, mat="orb3_pearl_hull", bucket="mega", axis="X")
        b.chamfer_box((sx, 0.0, 0.0), (3.1, 18.8, 16.8), cut=3.6, mat="orb3_titanium", bucket="shell", axis="X")
    for sy in (-9.6, +9.6):
        for sz in (-8.4, +8.4):
            b.beam((-22.5, sy, sz), (+22.5, sy, sz), 1.15, 1.15, "orb3_titanium", bucket="frame")
    b.truss_span((-21.0, 0.0, -9.2), (+21.0, 0.0, -9.2), width=12.0, height=1.8, n_bays=14, chord_r=0.22, mat="orb3_gunmetal")
    b.truss_span((-21.0, 0.0, +9.2), (+21.0, 0.0, +9.2), width=12.0, height=1.8, n_bays=14, chord_r=0.22, mat="orb3_gunmetal")

    tank_specs = [
        (-14.8, -5.0, "orb3_gold_foil"),
        (-14.8, +5.0, "orb3_pearl_hull"),
        (  0.0, -5.0, "orb3_gold_foil"),
        (  0.0, +5.0, "orb3_gold_foil"),
        (+14.8, -5.0, "orb3_pearl_hull"),
        (+14.8, +5.0, "orb3_gold_foil"),
    ]
    for tx, ty, tmat in tank_specs:
        b.cylinder((tx, ty, 0.0), 4.4, 8.6, tmat, segs=32, bucket="smooth")
        b.sphere((tx, ty, +4.3), 4.4, tmat, u_segs=32, v_segs=16, bucket="smooth")
        b.sphere((tx, ty, -4.3), 4.4, tmat, u_segs=32, v_segs=16, bucket="smooth")
        b.ring((tx, ty, 0.0), 4.72, 4.25, 1.15, "orb3_titanium", segs=32, bucket="frame")
        b.ring((tx, ty, +4.2), 4.58, 4.20, 0.65, "orb3_accent_orange", segs=28, bucket="detail")
        b.bolted_flange((tx, ty, +8.8), 1.25, n_bolts=8, mat="orb3_gunmetal")
        b.bolted_flange((tx, ty, -8.8), 1.25, n_bolts=8, mat="orb3_gunmetal")

    for sz in (-8.2, +8.2):
        b.tube((-22.0, 0.0, sz), (+22.0, 0.0, sz), 0.62, "orb3_titanium", segs=16, bucket="smooth")
        b.tube((-22.0, 2.2, sz), (+22.0, 2.2, sz), 0.42, "orb3_accent_orange", segs=12, bucket="smooth")
        for fx in (-14.8, 0.0, +14.8):
            b.bolted_flange((fx, 0.0, sz), 0.64, rot=(0.0, math.pi * 0.5, 0.0), n_bolts=8, mat="orb3_gunmetal")
    for sx in (-24.0, +24.0):
        b.ring((sx, 0.0, 0.0), 4.6, 3.2, 1.8, "orb3_gunmetal", segs=28, bucket="frame", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((sx + (0.6 if sx > 0 else -0.6), 0.0, 0.0), 5.0, 4.7, 0.35, "orb3_emi_amber", segs=28, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    for ux in (-10.0, +10.0):
        b.beam((ux, -10.5, 0.0), (ux, -15.5, 1.8), 0.65, 0.75, "orb3_titanium", bucket="frame")
        b.beam((ux, -15.5, 1.8), (ux, -19.2, -0.4), 0.48, 0.58, "orb3_accent_orange", bucket="frame")
        b.cylinder((ux, -19.6, -0.4), 0.85, 1.1, "orb3_gunmetal", segs=18, bucket="detail", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((ux, -20.2, -0.4), 0.92, 0.72, 0.25, "orb3_emi_cyan", segs=18, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))

    # Wave 6F Tier-3 Orbital Fuel Depot Cryo Valve Manifolds, Braided Transfer Looms & Whipple-Shield Bulkheads
    a = t3.Tier3Adapter(b, palette=_ORB3_T3_PALETTE)
    # 1. End pressure-seal transfer flanges at X = ±24.0m
    for sx in (-1.0, 1.0):
        t3.add_machined_anchor_flange(
            a, center=(sx * 24.0, 0.0, 0.0), outer_r=4.5, inner_r=3.0, height=0.60,
            bolt_count=12, gusset_count=6, rot=(0.0, math.pi * 0.5, 0.0),
            mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(sx * 22.0, -9.2, +9.95), radius=0.26, height=0.46,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    # 2. Cryo manifold flanged elbows, rotary isolation handwheels & braided propellant transfer looms
    for fx in (-14.8, 0.0, +14.8):
        for sz in (-8.2, +8.2):
            t3.add_flanged_pipe_elbow_manifold(
                a, center=(fx, 0.0, sz), pipe_r=0.42, bend_r=0.90, angle_deg=90.0, bolt_count=8,
                rot=(0.0, 0.0, 0.0), pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
        t3.add_rotary_handwheel_valve(
            a, center=(fx, -9.6, 0.0), radius=0.44, spokes=5, stem_h=0.38,
            rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_braided_hose_loom(
            a, p0=(fx, -5.0, +8.2), p1=(fx, -2.0, +9.2),
            p2=(fx, +2.0, +9.2), p3=(fx, +5.0, +8.2),
            radius=0.18, strands=2, n_clamps=4, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
        )
    # 3. Bulkhead Whipple-shield plates, gusset brackets & refueling boom telescoping hydraulic actuators
    for sx in (-22.0, -7.5, +7.5, +22.0):
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx, -10.82, 0.0), width=1.8, height=2.2, thick=0.12,
            cols=2, rows=3, bolt_r=0.05, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_gusset_bracket_rib(
            a, center=(sx, -9.4, +7.6), length=1.40, height=1.20, thick=0.11, flange_w=0.30,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
    for ux in (-10.0, +10.0):
        t3.add_telescoping_hydraulic_piston(
            a, p0=(ux, -10.5, -2.2), p1=(ux, -15.5, +1.2),
            barrel_r=0.22, extend_frac=0.45, stages=2, barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome",
        )


# ---------------------------------------------------------------------------
# 10. `orb3_galleria_concourse_interior_36m` — Navigable Spaceport Galleria
#     X = -18..+18m (36m wide), Y = -11..+11m (22m deep), Z = 0..+14m (14m tall!)
#     Sweeping floor-to-ceiling curved panoramic star-observation viewport at +Y!
# ---------------------------------------------------------------------------
def build_orb3_galleria_concourse_interior_36m(b: OrbitalBuilder) -> None:
    """Soaring 36m x 22m x 14m navigable Orbital Spaceport Galleria & Star-Observation Concourse."""
    # 1. Polished Dark Orbital Terrazzo Concourse Floor w/ Brushed-Gold & Cyan Guide Inlays
    b.box((0.0, 0.0, -0.35), (36.8, 22.8, 0.70), "orb3_slate_deck", bucket="shell")
    for fy in (-5.5, 0.0, +6.2):
        b.box((0.0, fy, 0.012), (34.4, 0.28, 0.02), "orb3_gold_foil", bucket="detail")
    for fx in (-12.0, -6.0, 0.0, +6.0, +12.0):
        b.box((fx, 0.2, 0.010), (0.20, 19.6, 0.02), "orb3_titanium", bucket="detail")
    b.box((0.0, +8.4, 0.014), (33.0, 0.16, 0.02), "orb3_emi_cyan", bucket="raw")

    # 2. Watertight Rear (-Y), Left (-X), Right (+X) Sculpted Warm-Ceramic Walls & Ceiling Spine
    b.box((0.0, -11.4, 7.0), (37.2, 0.85, 14.8), "orb3_ceramic_warm", bucket="shell")
    b.box((-18.4, 0.0, 7.0), (0.85, 23.2, 14.8), "orb3_ceramic_warm", bucket="shell")
    b.box((+18.4, 0.0, 7.0), (0.85, 23.2, 14.8), "orb3_ceramic_warm", bucket="shell")
    b.box((0.0, -4.8, 14.1), (37.2, 14.0, 0.90), "orb3_ceramic_warm", bucket="shell")
    # Recessed indirect warm-white architectural ceiling light coves + acoustic slat baffles!
    for cx in (-14.8, -9.0, -3.0, +3.0, +9.0, +14.8):
        b.box((cx, -4.5, 13.55), (3.4, 11.2, 0.16), "orb3_emi_warm", bucket="raw")
        b.chamfer_box((cx, -4.5, 13.45), (4.0, 11.8, 0.30), cut=0.14, mat="orb3_pearl_hull", bucket="frame")
        for by in (-9.0, -6.5, -4.0, -1.5, +1.0):
            b.box((cx, by, 13.28), (3.5, 0.14, 0.26), "orb3_titanium", bucket="detail")

    # 3. SEVEN SOARING SCULPTED PEARL-WHITE AEROSPACE ARCH RIBS sweeping from rear wall over the panoramic dome!
    rib_xs = (-17.6, -12.0, -6.0, 0.0, +6.0, +12.0, +17.6)
    for rx in rib_xs:
        is_end = (abs(rx) > 16.0)
        rw = 1.15 if is_end else 0.72
        rd = 1.05 if is_end else 0.82
        arch_pts = [
            (rx, -10.8,  0.0),
            (rx, -10.6,  5.5),
            (rx, -10.0, 10.6),
            (rx,  -7.2, 13.2),
            (rx,  -1.5, 13.6),
            (rx,  +4.0, 12.8),
            (rx,  +7.8, 10.2),
            (rx, +10.2,  6.2),
            (rx, +11.0,  2.2),
            (rx, +11.1,  0.0),
        ]
        b.sweep_arch_rib(arch_pts, width=rw, depth=rd, mat="orb3_pearl_hull", bucket="shell", axis_ref=(1.0, 0.0, 0.0))
        gold_pts = [(p[0], p[1] - 0.32 if p[1] > 2.0 else p[1] + 0.28, p[2] - 0.34 if p[2] > 9.0 else p[2]) for p in arch_pts[1:-1]]
        b.sweep_arch_rib(gold_pts, width=0.12, depth=0.14, mat="orb3_gold_foil", bucket="detail", axis_ref=(1.0, 0.0, 0.0))

    # 4. COLOSSAL SWEEPING CURVED PANORAMIC STAR-OBSERVATION GLASS DOME AT +Y!
    b.chamfer_box((0.0, +10.95, 0.36), (36.0, 0.95, 0.72), cut=0.18, mat="orb3_pearl_hull", bucket="shell", axis="X")
    b.box((0.0, +10.48, 0.72), (35.4, 0.16, 0.05), "orb3_gold_foil", bucket="detail")
    b.box((0.0, +10.42, 0.16), (35.4, 0.10, 0.08), "orb3_emi_cyan", bucket="raw")
    # Recessed floor-sill HVAC diffuser slot grilles along panoramic window base
    for gx in range(-15, 16, 3):
        b.box((float(gx), +10.18, 0.025), (2.2, 0.36, 0.03), "orb3_gunmetal", bucket="detail")
    dome_curve_yz = [
        (+11.05,  0.70),
        (+10.90,  2.80),
        (+10.15,  6.15),
        ( +7.85, 10.10),
        ( +4.10, 12.75),
        ( +1.60, 13.55),
    ]
    for k in range(len(dome_curve_yz) - 1):
        y0, z0 = dome_curve_yz[k]
        y1, z1 = dome_curve_yz[k + 1]
        ym, zm = (y0 + y1) * 0.5, (z0 + z1) * 0.5
        seg_len = math.hypot(y1 - y0, z1 - z0)
        ang_x = math.atan2(y1 - y0, z1 - z0)
        # Opaque dark-anodized obsidian architectural spandrel ribs at top/base + open framed panoramic bays (ZERO glass!)
        if k in (0, len(dome_curve_yz) - 2):
            b.box((0.0, ym, zm), (35.6, 0.08, seg_len), "orb3_obsidian_glaze", bucket="shell", rot=(-ang_x, 0.0, 0.0))
        if k >= 1:
            b.beam((-17.6, y1, z1), (+17.6, y1, z1), 0.24, 0.28, "orb3_titanium", bucket="frame")

    # 5. Sweeping Elevated VIP Mezzanine Balcony Deck along Rear (-Y = -10.8..-5.2m, Z = 4.6m)!
    b.chamfer_box((0.0, -8.2, 4.40), (35.6, 5.8, 0.52), cut=0.16, mat="orb3_pearl_hull", bucket="shell", axis="X")
    b.box((0.0, -8.2, 4.68), (35.2, 5.4, 0.06), "orb3_slate_deck", bucket="detail")
    b.box((0.0, -5.25, 4.42), (35.6, 0.14, 0.36), "orb3_gold_foil", bucket="detail")
    b.box((0.0, -5.55, 4.10), (34.4, 0.16, 0.08), "orb3_emi_warm", bucket="raw")
    # Opaque obsidian-anodized knee balustrade + dual titanium/gold rails (ZERO translucent glass!)
    b.box((0.0, -5.36, 4.98), (34.4, 0.06, 0.52), "orb3_obsidian_glaze", bucket="frame")
    b.box((0.0, -5.36, 5.46), (34.6, 0.06, 0.05), "orb3_titanium", bucket="detail")
    b.box((0.0, -5.36, 5.82), (34.6, 0.10, 0.06), "orb3_gold_foil", bucket="detail")
    for mx in (-15.0, -10.0, -5.0, 0.0, +5.0, +10.0, +15.0):
        b.cylinder((mx, -5.36, 5.24), 0.045, 1.12, "orb3_titanium", segs=12, bucket="detail")

    # Unified Sculpted Grand VIP Mezzanine Staircase along Right Wing (X = +13.6..+16.4, Y = -5.2..+2.8)!
    n_steps = 20
    for si in range(n_steps):
        t = si / n_steps
        sy = +2.4 - t * 7.4
        sz = 0.12 + t * 4.48
        b.chamfer_box((+15.0, sy, sz), (2.7, 0.44, 0.12), cut=0.03, mat="orb3_pearl_hull", bucket="detail")
        b.box((+15.0, sy + 0.19, sz - 0.04), (2.5, 0.04, 0.03), "orb3_emi_warm", bucket="raw")
    # Twin sweeping pearl-white stair stringers & glass balustrades
    for sx in (+13.62, +16.38):
        b.beam((sx, +2.6, 0.0), (sx, -5.1, 4.45), 0.20, 0.48, "orb3_pearl_hull", bucket="frame")
        b.beam((sx, +2.6, 1.05), (sx, -5.1, 5.65), 0.09, 0.07, "orb3_gold_foil", bucket="detail")

    # 6. Hero Illuminated `PRT-03 // FLIGHT DEPARTURES` Monoliths & `SECTOR 07 TRANSIT` Wall Headers!
    for sx, reg in ((-8.8, "flight_departures"), (+8.8, "nav_starchart")):
        b.chamfer_box((sx, -10.65, 7.6), (5.8, 0.45, 3.4), cut=0.22, mat="orb3_gunmetal", bucket="frame", axis="Y")
        b.atlas_quad((sx, -10.40, 7.6), 5.2, 2.9, atlas="ui", region=reg, facing="+Y")
        b.box((sx, -10.42, 9.35), (5.4, 0.12, 0.10), "orb3_emi_cyan", bucket="raw")
    b.chamfer_box((0.0, -10.65, 8.2), (7.6, 0.45, 2.2), cut=0.18, mat="orb3_gunmetal", bucket="frame", axis="Y")
    b.atlas_quad((0.0, -10.40, 8.2), 6.8, 1.75, atlas="signage", region="sector_07_transit", facing="+Y")

    for sy in (-7.0, -2.5, +2.0, +6.5):
        for sx in (-1.0, 1.0):
            b.chamfer_box((sx * 17.7, sy, 6.2), (0.65, 1.45, 11.8), cut=0.22, mat="orb3_pearl_hull", bucket="shell")
            b.box((sx * 17.32, sy, 6.2), (0.08, 0.16, 10.6), "orb3_emi_warm", bucket="raw")

    # Wave 6F Tier-3 Orbital Galleria Concourse Interior Furnishings, Telemetry MFDs & Life-Support Hardware
    # (Preserves 100% open walkable central concourse, VIP mezzanine deck & grand staircase!)
    a = t3.Tier3Adapter(b, palette=_ORB3_T3_PALETTE)
    # 1. Flush life-support HVAC grated floor trenches along panoramic bay sill (+Y)
    for gx in (-12.0, -4.0, +4.0, +12.0):
        t3.add_grated_trench_frame(
            a, center=(gx, +9.85, 0.01), length=4.8, width=0.46, depth=0.07, bar_pitch=0.14,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
    # 2. Architectural concourse bullnose benches tucked along panoramic bay (leaving central aisle 100% open!)
    for bx in (-9.0, 0.0, +9.0):
        t3.add_bullnose_slat_bench_deck(
            a, center=(bx, +8.85, 0.48), length=3.20, depth=0.62, thick=0.075, slat_count=5,
            slat_mat="wood", rail_mat="gunmetal", bolt_mat="chrome", spacer_mat="dark",
        )
    # 3. Rear concourse recessed flight-info MFD stations, biometric access keypads & NEMA control boxes
    for kx in (-12.0, -6.0, 0.0, +6.0):
        t3.add_recessed_mfd_bezel_screen(
            a, center=(kx, -10.85, 1.85), width=1.25, height=0.78, depth=0.085,
            tile="flight_departures" if kx <= 0 else "nav_starchart", hood_depth=0.05,
            rot=(0.0, 0.0, math.pi), bezel_mat="gunmetal", recess_mat="dark", key_mat="ceramic", led_mat="emi_cyan",
        )
        t3.add_keypad_access_terminal(
            a, center=(kx + 1.15, -10.88, 1.42), width=0.22, height=0.30, depth=0.055,
            rot=(0.0, 0.0, math.pi), housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic",
            scan_mat="emi_cyan", status_mat="emi_green",
        )
    # 4. Arch-rib structural anchor flanges, mezzanine support gussets & life-support louver vents
    for rx in (-12.0, -6.0, 0.0, +6.0, +12.0):
        t3.add_machined_anchor_flange(
            a, center=(rx, -10.6, 0.02), outer_r=0.48, inner_r=0.24, height=0.10,
            bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_gusset_bracket_rib(
            a, center=(rx, -5.65, 3.85), length=0.75, height=0.68, thick=0.055, flange_w=0.16,
            lightening_holes=2, rot=(0.0, 0.0, math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
    for sx in (-1.0, 1.0):
        t3.add_angled_louver_vent_grille(
            a, center=(sx * 17.85, -4.5, 2.2), width=2.40, height=1.10, depth=0.13,
            blade_count=6, angle_deg=26.0, rot=(0.0, 0.0, -math.pi * 0.5 if sx > 0 else math.pi * 0.5),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
        t3.add_cable_gland_junction_box(
            a, center=(sx * 17.85, +4.2, 1.65), width=0.34, height=0.28, depth=0.11, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, -math.pi * 0.5 if sx > 0 else math.pi * 0.5),
            box_mat="gunmetal", lid_mat="frame", led_mat="emi_cyan",
        )


# ---------------------------------------------------------------------------
# 11. `orb3_drydock_engineering_interior_28m` — Drydock Operations & Control Gallery
#     X = -14..+14m (28m wide), Y = -8..+8m (16m deep), Z = 0..+10m (10m tall!)
#     Sweeping 24m canted panoramic bay window at +Y looking into Capital Drydock!
# ---------------------------------------------------------------------------
def build_orb3_drydock_engineering_interior_28m(b: OrbitalBuilder) -> None:
    """Navigable 28m x 16m x 10m Drydock Operations & Mag-Clamp Control Gallery."""
    b.box((0.0, 0.0, -0.35), (28.8, 16.8, 0.70), "orb3_slate_deck", bucket="shell")
    b.box((0.0, -0.4, 10.35), (28.8, 17.6, 0.75), "orb3_gunmetal", bucket="shell")
    b.box((-14.4, 0.0, 5.0), (0.80, 17.2, 10.8), "orb3_gunmetal", bucket="shell")
    b.box((+14.4, 0.0, 5.0), (0.80, 17.2, 10.8), "orb3_gunmetal", bucket="shell")
    b.box((0.0, -8.4, 5.0), (28.8, 0.80, 10.8), "orb3_gunmetal", bucket="shell")

    # Recessed center tactical floor deck step & orange/amber safety perimeter trim
    b.chamfer_box((0.0, +1.8, 0.08), (18.0, 8.6, 0.16), cut=1.2, mat="orb3_titanium", bucket="frame", axis="Z")
    b.box((0.0, +6.15, 0.17), (16.4, 0.24, 0.04), "orb3_accent_orange", bucket="detail")
    b.box((0.0, +6.05, 0.19), (16.0, 0.08, 0.04), "orb3_emi_amber", bucket="raw")

    # SWEEPING 24M CANTED (14-deg) CRYSTAL-CLEAR PANORAMIC DRYDOCK OBSERVATION BAY AT +Y!
    b.chamfer_box((0.0, +7.65, 0.48), (28.0, 1.15, 0.96), cut=0.18, mat="orb3_pearl_hull", bucket="shell", axis="X")
    b.box((0.0, +7.05, 0.96), (26.4, 0.18, 0.08), "orb3_emi_cyan", bucket="raw")
    # Recessed sill cooling louver banks under panoramic window
    for lx in (-9.8, -3.3, +3.3, +9.8):
        b.radiator_fin_pack((lx, +7.05, 0.46), width=4.6, height=0.56, depth=0.30, n_fins=12, mat="orb3_gunmetal", glow_mat=None)
    b.chamfer_box((0.0, +9.45, 9.25), (28.0, 1.65, 1.75), cut=0.28, mat="orb3_pearl_hull", bucket="shell", axis="X")
    b.box((0.0, +8.60, 8.38), (26.4, 0.18, 0.08), "orb3_emi_amber", bucket="raw")

    for mx in (-13.2, -6.6, 0.0, +6.6, +13.2):
        b.beam((mx, +7.75, 0.92), (mx, +9.62, 8.45), 0.42, 0.56, "orb3_titanium", bucket="frame")
        b.beam((mx, +7.45, 1.00), (mx, +9.32, 8.35), 0.18, 0.20, "orb3_pearl_hull", bucket="detail")
    b.beam((-13.4, +9.20, 6.75), (+13.4, +9.20, 6.75), 0.22, 0.28, "orb3_gunmetal", bucket="frame")
    # Upper opaque dark-anodized sun-baffle transom leaving lower drydock observation bay open-framed (ZERO translucent glass!)
    b.box((0.0, +9.26, 7.62), (26.4, 0.08, 1.65), "orb3_obsidian_glaze", bucket="frame", rot=(math.radians(-14.0), 0.0, 0.0))

    # Monumental Structural Aerospace Interior Ribs & Overhead Warren Truss Ceiling Beams!
    for rx in (-13.2, -6.6, 0.0, +6.6, +13.2):
        rib_pts = [
            (rx, -7.8, 0.0),
            (rx, -7.8, 8.8),
            (rx, -4.5, 9.8),
            (rx, +4.5, 9.8),
            (rx, +9.4, 8.6),
        ]
        b.sweep_arch_rib(rib_pts, width=0.58, depth=0.68, mat="orb3_pearl_hull", bucket="shell", axis_ref=(1.0, 0.0, 0.0))
    for ty in (-4.8, 0.0, +4.4):
        b.truss_span((-13.4, ty, 9.25), (+13.4, ty, 9.25), width=0.95, height=0.85, n_bays=16, chord_r=0.075, mat="orb3_gunmetal")
        b.box((0.0, ty, 8.75), (24.0, 0.24, 0.10), "orb3_emi_warm", bucket="raw")

    # Crisp Overhead Diagnostic Wall Displays (`ENG-02`, `NAV-01`, `HANGAR BAY 01`) on Left & Right Walls!
    for sx, facing, ui_reg, sign_reg in (
        (-13.7, "+X", "hull_diag",     "hangar_bay_01"),
        (+13.7, "-X", "nav_starchart", "mag_lock_deck"),
    ):
        b.chamfer_box((sx, +1.5, 3.2), (0.38, 4.8, 2.8), cut=0.14, mat="orb3_titanium", bucket="frame", axis="X")
        b.atlas_quad((sx + (0.22 if facing == "+X" else -0.22), +1.5, 3.2), 4.2, 2.35, atlas="ui", region=ui_reg, facing=facing)
        b.chamfer_box((sx, +1.5, 6.2), (0.38, 5.2, 1.5), cut=0.12, mat="orb3_gunmetal", bucket="frame", axis="X")
        b.atlas_quad((sx + (0.22 if facing == "+X" else -0.22), +1.5, 6.2), 4.6, 1.15, atlas="signage", region=sign_reg, facing=facing)

    # Rear Elevated Drydock Supervisor Mezzanine Catwalk Deck + Unified Industrial Staircase!
    b.chamfer_box((0.0, -6.0, 4.05), (27.2, 3.6, 0.42), cut=0.12, mat="orb3_titanium", bucket="frame", axis="X")
    b.box((0.0, -4.18, 4.05), (26.8, 0.16, 0.28), "orb3_accent_orange", bucket="detail")
    for pz in (1.4, 2.4, 6.2, 7.2):
        b.tube((-13.4, -7.75, pz), (+13.4, -7.75, pz), 0.18, "orb3_titanium" if pz > 4 else "orb3_accent_orange", segs=12, bucket="smooth")
        for fx in (-9.0, -3.0, +3.0, +9.0):
            b.bolted_flange((fx, -7.75, pz), 0.19, rot=(0.0, math.pi * 0.5, 0.0), n_bolts=6, mat="orb3_gunmetal")
    # Unified right-side supervisor stair flight (X = +11.6, Y = -4.2..+1.4)
    for si in range(16):
        t = si / 16.0
        sy = +1.2 - t * 5.2
        sz = 0.15 + t * 3.85
        b.box((+11.6, sy, sz), (1.7, 0.34, 0.08), "orb3_titanium", bucket="detail")
    for sx in (+10.72, +12.48):
        b.beam((sx, +1.3, 0.0), (sx, -4.1, 4.0), 0.14, 0.34, "orb3_gunmetal", bucket="frame")
        b.beam((sx, +1.3, 1.0), (sx, -4.1, 5.0), 0.07, 0.07, "orb3_accent_orange", bucket="detail")

    # Wave 6F Tier-3 Drydock Engineering Control Gallery Telemetry Consoles, Piping, Valves & Breaker Panels
    # (Preserves 100% open walkable ops floor, rear mezzanine catwalk & right-side supervisor stairs!)
    a = t3.Tier3Adapter(b, palette=_ORB3_T3_PALETTE)
    # 1. Panoramic bay sill telemetry MFD stations facing operators (-Y) along +Y sill
    for cx, tile_id in ((-9.0, "hull_diag"), (-3.0, "reactor_core"), (+3.0, "power_grid"), (+9.0, "nav_starchart")):
        t3.add_recessed_mfd_bezel_screen(
            a, center=(cx, +6.98, 1.18), width=1.18, height=0.62, depth=0.08,
            tile=tile_id, hood_depth=0.05, rot=(math.radians(-24.0), 0.0, 0.0),
            bezel_mat="gunmetal", recess_mat="dark", key_mat="ceramic", led_mat="emi_cyan",
        )
    # 2. Rear bulkhead hydraulic/coolant flanged elbows, rotary shutoff valves, breaker panels & braided cable looms
    for rx in (-9.0, -3.0, +3.0):
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(rx, -7.65, 1.9), pipe_r=0.14, bend_r=0.32, angle_deg=90.0, bolt_count=6,
            rot=(0.0, 0.0, math.pi * 0.5), pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(rx + 1.1, -7.62, 1.65), radius=0.18, spokes=5, stem_h=0.16,
            rot=(-math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_industrial_toggle_breaker_panel(
            a, center=(rx - 1.4, -7.92, 1.75), width=0.52, height=0.42, depth=0.075, cols=4, rows=2,
            rot=(0.0, 0.0, math.pi), panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome",
            guard_mat="accent_red", led_mat="emi_amber",
        )
    t3.add_braided_hose_loom(
        a, p0=(-12.0, -7.68, 3.2), p1=(-4.0, -7.52, 3.0),
        p2=(+4.0, -7.52, 3.0), p3=(+10.0, -7.68, 3.2),
        radius=0.055, strands=3, n_clamps=6, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
    )
    # 3. Flush deck cable trench grates, structural arch gussets & side bulkhead NEMA boxes
    for gx in (-6.5, +6.5):
        t3.add_grated_trench_frame(
            a, center=(gx, -2.2, 0.01), length=5.2, width=0.44, depth=0.07, bar_pitch=0.14,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
        t3.add_gusset_bracket_rib(
            a, center=(gx, -4.45, 3.55), length=0.72, height=0.64, thick=0.055, flange_w=0.15,
            lightening_holes=2, rot=(0.0, 0.0, math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
    for sx in (-1.0, 1.0):
        t3.add_cable_gland_junction_box(
            a, center=(sx * 13.85, -2.5, 1.65), width=0.34, height=0.28, depth=0.11, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, -math.pi * 0.5 if sx > 0 else math.pi * 0.5),
            box_mat="gunmetal", lid_mat="frame", led_mat="emi_amber",
        )


# ---------------------------------------------------------------------------
# 12. `orb3_frontier_relay_core_52m` — Compact ~52m Frontier Orbital Relay Core
#     Z = -26..+26m (for the Small-Scale ~95m Frontier Orbital Relay & Fuel Depot!)
# ---------------------------------------------------------------------------
def build_orb3_frontier_relay_core_52m(b: OrbitalBuilder) -> None:
    """Compact 52m monolithic Frontier Orbital Relay / Waystation hub in the exact same aerospace grammar."""
    core_layers = [
        (-24.0, octagon_pts(7.2)),
        (-16.0, octagon_pts(11.4)),
        ( -6.0, octagon_pts(13.2)),
        ( +8.0, octagon_pts(13.2)),
        (+16.0, octagon_pts(10.8)),
        (+22.0, octagon_pts(7.6)),
        (+26.0, octagon_pts(5.2)),
    ]
    b.loft_xy_layers(core_layers, mat="orb3_pearl_hull", bucket="mega")

    b.ring((0.0, 0.0, -10.5), 12.6, 10.4, 4.2, "orb3_gunmetal", segs=24, bucket="shell")
    b.ring((0.0, 0.0, -10.5), 12.9, 12.1, 1.1, "orb3_gold_foil", segs=24, bucket="frame")

    # Compact Curved Command Observation Blister Dome (+Y = +12..+17m, Z = +5..+13m, Opaque Obsidian!)
    b.chamfer_box((0.0, +12.5, +9.0), (11.2, 7.4, 6.6), cut=1.8, mat="orb3_pearl_hull", bucket="mega")
    b.chamfer_box((0.0, +15.8, +9.0), (9.2, 2.2, 3.4), cut=0.8, mat="orb3_obsidian_glaze", bucket="shell")
    b.box((0.0, +16.95, +7.05), (8.6, 0.16, 0.22), "orb3_emi_amber", bucket="raw")
    for mx in (-3.2, -1.6, 0.0, +1.6, +3.2):
        b.beam((mx, +16.75, +7.2), (mx, +16.75, +10.8), 0.30, 0.38, "orb3_titanium", bucket="frame")

    # 4 External Brushed-Titanium Structural Rib Buttresses + RCS Attitude Thrusters
    for i in range(4):
        a = i * math.pi * 0.5 + math.pi * 0.25
        b.push_xform(Matrix.Rotation(a, 4, "Z"))
        pts = [(8.4, 0.0, -21.0), (13.4, 0.0, -6.0), (13.8, 0.0, +8.0), (9.6, 0.0, +20.0)]
        b.sweep_arch_rib(pts, width=1.6, depth=1.9, mat="orb3_titanium", bucket="shell", axis_ref=(0.0, 1.0, 0.0))
        b.box((13.6, 0.0, +1.5), (0.35, 0.40, 4.6), "orb3_emi_cyan" if i % 2 == 0 else "orb3_emi_amber", bucket="raw")
        b.rcs_thruster_pod((11.6, 0.0, +17.0), scale=1.05)
        b.pop_xform()
    b.ring((0.0, 0.0, +14.8), 11.4, 10.6, 1.1, "orb3_accent_orange", segs=24, bucket="frame")

    # Integrated Compact Propellant Tanks (Gold MLI Foil) & Twin Side Thermal Radiator Vanes!
    for sx in (-1.0, 1.0):
        for sy in (-4.8, +4.8):
            b.cylinder((sx * 14.5, sy, -3.5), 2.8, 7.6, "orb3_gold_foil", segs=26, bucket="smooth")
            b.sphere((sx * 14.5, sy, +0.3), 2.8, "orb3_gold_foil", u_segs=26, v_segs=14, bucket="smooth")
            b.sphere((sx * 14.5, sy, -7.3), 2.8, "orb3_gold_foil", u_segs=26, v_segs=14, bucket="smooth")
            b.ring((sx * 14.5, sy, -3.5), 3.05, 2.70, 0.85, "orb3_titanium", segs=26, bucket="frame")
            b.bolted_flange((sx * 14.5, sy, +3.2), 0.78, n_bolts=8, mat="orb3_gunmetal")
        b.chamfer_box((sx * 13.8, 0.0, -3.5), (4.6, 13.8, 2.2), cut=0.5, mat="orb3_gunmetal", bucket="frame")

        b.truss_span((sx * 14.0, 0.0, +6.0), (sx * 34.0, 0.0, +6.0), width=1.6, height=1.4, n_bays=10, chord_r=0.14, mat="orb3_titanium")
        # Open-frame gunmetal radiator borders so glowing molten-salt core shines brightly on both faces!
        b.box((sx * 24.5, 0.0, +9.85), (16.6, 0.42, 0.45), "orb3_gunmetal", bucket="frame")
        b.box((sx * 24.5, 0.0, +2.15), (16.6, 0.42, 0.45), "orb3_gunmetal", bucket="frame")
        b.box((sx * 16.4, 0.0, +6.0), (0.48, 0.42, 7.8), "orb3_gunmetal", bucket="frame")
        b.box((sx * 32.6, 0.0, +6.0), (0.48, 0.42, 7.8), "orb3_gunmetal", bucket="frame")
        b.box((sx * 24.5, 0.0, +6.0), (15.8, 0.24, 7.2), "orb3_emi_radiator", bucket="raw")
        for rx in (17.5, 19.8, 22.1, 24.5, 26.9, 29.2, 31.5):
            b.tube((sx * rx, 0.0, +2.3), (sx * rx, 0.0, +9.7), 0.16, "orb3_gunmetal", segs=8, bucket="smooth")

    # Single Integrated Cantilevered Octagonal Docking Pad & Airlock Collar (Y = -12..-42m, Z = -3.2!)
    b.chamfer_box((0.0, -16.5, -2.0), (7.6, 10.5, 5.2), cut=1.2, mat="orb3_pearl_hull", bucket="shell", axis="Y")
    for by in (-22.0, -22.6, -23.2):
        b.ring((0.0, by, -1.6), 1.85, 1.45, 0.34, "orb3_titanium", segs=18, bucket="detail", rot=(math.pi * 0.5, 0.0, 0.0))
    b.atlas_quad((0.0, -21.8, +0.2), 5.4, 1.45, atlas="signage", region="hangar_bay_01", facing="-Y")
    p_top = [(x, y - 33.5) for (x, y) in octagon_pts(14.6)]
    p_bot = [(x, y - 33.5) for (x, y) in octagon_pts(11.6)]
    b.loft_xy_layers([(-6.0, p_bot), (-3.30, p_top)], mat="orb3_pearl_hull", bucket="mega")
    b.ring((0.0, -33.5, -3.22), 14.8, 12.6, 0.42, "orb3_titanium", segs=8, bucket="shell", rot=(0.0, 0.0, math.pi / 8.0))
    b.pad_deck_quad((0.0, -33.5, -3.18), size=23.0, mat="orb3_pad_deck")
    b.truss_span((0.0, -12.0, -7.2), (0.0, -34.0, -6.2), width=4.8, height=2.2, n_bays=10, chord_r=0.20, mat="orb3_gunmetal")
    for sx in (-1.0, 1.0):
        b.beam((sx * 6.5, -13.5, -14.0), (sx * 10.2, -30.5, -5.8), 0.95, 1.10, "orb3_titanium", bucket="frame")
    for i in range(8):
        a = i * math.pi / 4.0 + math.pi / 8.0
        px, py = math.cos(a) * 13.4, -33.5 + math.sin(a) * 13.4
        b.cylinder((px, py, -2.75), 0.28, 0.72, "orb3_gunmetal", segs=12, bucket="detail")
        b.sphere((px, py, -2.30), 0.24, "orb3_emi_amber" if i % 2 == 0 else "orb3_emi_cyan", u_segs=10, v_segs=8, bucket="raw")

    # Ventral Compact Fusion Battery Cap & Dorsal Relay Telemetry Spire + Parabolic Dish!
    b.lathe([(7.4, -22.5), (6.0, -25.8), (4.2, -26.4)], segs=28, mat="orb3_gunmetal", bucket="smooth")
    b.ring((0.0, 0.0, -25.6), 5.6, 4.2, 0.55, "orb3_emi_plasma", segs=28, bucket="raw")
    b.ring((0.0, 0.0, +25.8), 5.4, 3.6, 1.4, "orb3_titanium", segs=28, bucket="frame")
    b.truss_span((0.0, 0.0, +26.2), (0.0, 0.0, +42.0), width=2.4, height=2.4, n_bays=7, chord_r=0.14, mat="orb3_gunmetal")
    b.parabolic_dish_unit((+3.8, +2.2, +32.5), radius=3.8, rot=(math.radians(-22), math.radians(62), math.radians(18)))
    b.sphere((0.0, 0.0, +42.6), 0.65, "orb3_emi_red", u_segs=12, v_segs=8, bucket="raw")

    # Wave 6F Tier-3 Frontier Orbital Relay Airlock Flanges, Whipple Shields, Cryo Manifolds & Pad Tie-Downs
    # (Preserves 23m cantilevered docking pad top surface at Z=-3.18m 100% clear!)
    a = t3.Tier3Adapter(b, palette=_ORB3_T3_PALETTE)
    # 1. Docking airlock pressure-seal flange & dorsal spire anchor flange
    t3.add_machined_anchor_flange(
        a, center=(0.0, -23.4, -1.6), outer_r=2.05, inner_r=1.40, height=0.38,
        bolt_count=10, gusset_count=5, rot=(math.pi * 0.5, 0.0, 0.0),
        mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, +25.8), outer_r=5.2, inner_r=3.4, height=0.55,
        bolt_count=12, gusset_count=6, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    # 2. Propellant tank cryo elbows, rotary shutoff valves, braided transfer looms & Whipple-shield armor tiles
    for sx in (-1.0, 1.0):
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sx * 14.5, 0.0, +2.8), pipe_r=0.34, bend_r=0.72, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
            pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(sx * 14.8, -1.8, +2.6), radius=0.38, spokes=5, stem_h=0.34,
            rot=(0.0, sx * math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_braided_hose_loom(
            a, p0=(sx * 11.8, -4.8, +3.2), p1=(sx * 13.8, -2.0, +1.5),
            p2=(sx * 13.8, +2.0, +1.5), p3=(sx * 11.8, +4.8, +3.2),
            radius=0.16, strands=2, n_clamps=5, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
        )
        t3.add_ballistic_reactive_armor_tile(
            a, center=(sx * 12.6, 0.0, +11.2), width=2.8, height=2.2, thick=0.18,
            rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            tile_mat="hull", frame_mat="gunmetal", backing_mat="dark", bolt_mat="chrome", stripe_mat="hazard",
        )
        t3.add_cooling_fin_heatsink_block(
            a, center=(sx * 13.6, 0.0, -10.5), width=3.4, depth=0.45, height=1.8, fin_count=12,
            rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
        # Pad-perimeter ship tie-down D-rings (outside 23m center reticle) & Fresnel beacons
        for dy in (-41.0, -26.0):
            t3.add_tie_down_d_ring_recess(
                a, center=(sx * 10.6, dy, -3.17), size=0.58, depth=0.07, ring_r=0.15,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            )
        t3.add_fresnel_strobe_beacon(
            a, center=(sx * 12.2, -33.5, -3.15), radius=0.22, height=0.42,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )


# ===========================================================================
# COMPLETE 12-MODULE REGISTRY, CACHE BUILDER, GLB EXPORT & INSTANCING API
# ===========================================================================
ORB3_CATALOG: list[dict[str, Any]] = [
    {"id": "orb3_axial_command_core_120m",         "tier": "A_megastructure",  "builder": build_orb3_axial_command_core_120m},
    {"id": "orb3_habitat_ring_arc_90deg",          "tier": "A_megastructure",  "builder": build_orb3_habitat_ring_arc_90deg},
    {"id": "orb3_radial_spoke_truss_140m",         "tier": "A_megastructure",  "builder": build_orb3_radial_spoke_truss_140m},
    {"id": "orb3_capital_drydock_cradle_110m",     "tier": "A_megastructure",  "builder": build_orb3_capital_drydock_cradle_110m},
    {"id": "orb3_cantilever_docking_arm_80m",      "tier": "B_infrastructure", "builder": build_orb3_cantilever_docking_arm_80m},
    {"id": "orb3_solar_thermal_wing_140m",         "tier": "B_infrastructure", "builder": build_orb3_solar_thermal_wing_140m},
    {"id": "orb3_fusion_reactor_bulb_64m",         "tier": "B_infrastructure", "builder": build_orb3_fusion_reactor_bulb_64m},
    {"id": "orb3_comms_sensor_needle_90m",         "tier": "B_infrastructure", "builder": build_orb3_comms_sensor_needle_90m},
    {"id": "orb3_fuel_depot_pod_48m",              "tier": "B_infrastructure", "builder": build_orb3_fuel_depot_pod_48m},
    {"id": "orb3_galleria_concourse_interior_36m", "tier": "C_hero_interior",  "builder": build_orb3_galleria_concourse_interior_36m},
    {"id": "orb3_drydock_engineering_interior_28m","tier": "C_hero_interior",  "builder": build_orb3_drydock_engineering_interior_28m},
    {"id": "orb3_frontier_relay_core_52m",         "tier": "D_frontier_small", "builder": build_orb3_frontier_relay_core_52m},
]


def _mesh_tri_count(mesh: bpy.types.Mesh) -> int:
    mesh.calc_loop_triangles()
    return len(mesh.loop_triangles)


def _mesh_bounds(mesh: bpy.types.Mesh) -> tuple[list[float], list[float]]:
    if not mesh.vertices:
        return [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    return [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)], [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)]


def build_orb3_kit_cache(
    theme: str = "core_aerospace",
    *,
    export_dir: str | None = None,
    module_ids: list[str] | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, bpy.types.Material], dict[str, Any]]:
    """Builds all 12 Orbital v3 sculptural aerospace modules, optionally exporting GLBs + manifest JSON."""
    mats = build_orb3_materials(theme)
    targets = [s for s in ORB3_CATALOG if (module_ids is None or s["id"] in module_ids)]
    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    cache: dict[str, bpy.types.Mesh] = {}
    manifest_mods: list[dict[str, Any]] = []
    total_tris = 0

    for idx, spec in enumerate(targets, 1):
        mid = spec["id"]
        t0 = time.time()
        b = OrbitalBuilder(mid)
        spec["builder"](b)
        mesh = b.finish(mats)
        cache[mid] = mesh

        tris = _mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = _mesh_bounds(mesh)
        size = [round(bmax[i] - bmin[i], 2) for i in range(3)]
        slot_keys = json.loads(mesh.get("orb3_slot_keys", "[]"))
        total_tris += tris

        if export_dir:
            tmp = bpy.data.objects.new(mid, mesh)
            bpy.context.scene.collection.objects.link(tmp)
            export_glb(tmp, os.path.join(export_dir, f"{mid}.glb"))
            bpy.data.objects.remove(tmp, do_unlink=True)

        manifest_mods.append({
            "index": idx,
            "id": mid,
            "tier": spec["tier"],
            "tris": tris,
            "verts": verts,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": size,
            "materials": slot_keys,
            "glb": f"{mid}.glb" if export_dir else None,
        })
        if verbose:
            print(
                f"[orbital_v3_kit] ({idx:02d}/{len(targets):02d}) {mid:39s} | "
                f"{tris:7,d} tris | {size[0]:6.1f}x{size[1]:6.1f}x{size[2]:6.1f}m | {time.time() - t0:.2f}s",
                flush=True,
            )

    manifest = {
        "library": "SpaceGame_Orbital_v3_AerospaceKit",
        "version": "3.0",
        "theme": theme,
        "module_count": len(manifest_mods),
        "total_unique_tris": total_tris,
        "avg_tris_per_module": round(total_tris / max(1, len(manifest_mods)), 1),
        "modules": manifest_mods,
    }
    if export_dir:
        mpath = os.path.join(export_dir, "orbital_v3_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[orbital_v3_kit] Manifest written: {mpath} "
                f"({len(manifest_mods)} modules, {total_tris:,d} total unique tris)",
                flush=True,
            )
    return cache, mats, manifest


def stamp_orb3(
    cache: dict[str, bpy.types.Mesh],
    module_id: str,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
    collection: bpy.types.Collection | None = None,
    mat_overrides: dict[str, bpy.types.Material] | None = None,
    name: str | None = None,
) -> bpy.types.Object:
    """Instantly stamps an instanced Orbital v3 module with optional per-instance theme overrides."""
    mesh = cache[module_id]
    obj = bpy.data.objects.new(name or module_id, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    if isinstance(scale, (int, float)):
        obj.scale = Vector((float(scale), float(scale), float(scale)))
    else:
        obj.scale = Vector(scale)

    target_col = collection if collection is not None else bpy.context.scene.collection
    target_col.objects.link(obj)

    if mat_overrides:
        slot_keys = json.loads(mesh.get("orb3_slot_keys", "[]"))
        for idx, sk in enumerate(slot_keys):
            if sk in mat_overrides and idx < len(obj.material_slots):
                obj.material_slots[idx].link = "OBJECT"
                obj.material_slots[idx].material = mat_overrides[sk]
    return obj


# ---------------------------------------------------------------------------
# CLI Entrypoint (Build & Export all 12 GLBs + Manifest on L4 GPU)
# ---------------------------------------------------------------------------
def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build & export Orbital v3 aerospace kit GLBs.")
    parser.add_argument("--out-dir", default=ORB3_OUT_DIR)
    parser.add_argument("--theme", default="core_aerospace")
    args = parser.parse_args(argv)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    t0 = time.time()
    _, _, manifest = build_orb3_kit_cache(theme=args.theme, export_dir=args.out_dir, verbose=True)
    print(
        f"[orbital_v3_kit] DONE: {manifest['module_count']} modules, "
        f"{manifest['total_unique_tris']:,d} unique tris in {time.time() - t0:.1f}s",
        flush=True,
    )


if __name__ == "__main__":
    main()
