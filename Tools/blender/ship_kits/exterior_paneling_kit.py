"""Track S5 — Star-Citizen 24-Part 3D Ship Exterior Surface-Greeble & Paneling Sub-Kit.

Builds & exports 24 reusable flush-snap Nanite-ready 3D exterior ship surface assemblies
(`sc_ext_*`) with an embedded 4K Star-Citizen matte-satin military aerospace PBR shader library
(`Coat Weight = 0.0`, Roughness `0.50–0.84`, Specular `0.26–0.36` — ZERO glossy plastic, ZERO
Nerf orange, ZERO olive/cream camo!):

  Mounting Law (Universal Flush-Snap):
    - Base flush plane at `Z = 0.000 m` (zero vertices below `Z = 0.0`)
    - `+Z` = Outward hull surface normal
    - `+X` = Forward flight direction
    - Clean multi-material slots exported to Nanite GLBs in
      `SourceAssets/generated/ship_kits/exterior_paneling_kit/`

  24 Parts across 3 Tactical Groups:
    - Group 1: Recessed Mechanical Cutouts & Truss Bays (6)
    - Group 2: Layered Stepped Armor & Spine Overlays (6)
    - Group 3: Tactical Micro-Thrusters, Sensors, Aerials & Jewel Slit Lights (12)
"""

from __future__ import annotations

import json
import math
import os
import struct
import sys
from typing import Any, Callable

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402
from ship_kits.ship_geom import ShipKitBuilder, export_ship_glb  # noqa: E402

EXT_KIT_OUT_DIR = os.path.join(
    PROJECT, "SourceAssets", "generated", "ship_kits", "exterior_paneling_kit"
)
SC_SHIP_TEX_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ship_textures")


# ---------------------------------------------------------------------------
# 18 Canonical Star-Citizen Exterior Greeble & Armor Material Slots
# ---------------------------------------------------------------------------
SC_EXT_SLOTS: list[str] = [
    # 4K-textured primary aerospace hull armor & trim
    "sc_ext_armor_dark",         # Dark Polaris gunship titanium-slate (4K dark paneling)
    "sc_ext_armor_light",        # Weathered cool chalk-titanium (4K light paneling)
    "sc_ext_armor_slate",        # Mid-tone cool naval slate armor (4K dark lifted)
    "sc_ext_armor_stripe_blue",  # Muted tactical steel-blue military trim armor (4K paneling)
    "sc_ext_greeble_trim",       # 4K 12-band hard-surface mechanical trim sheet
    # Matte-satin dark mechanical internals & aerospace alloys
    "sc_ext_recess_iron",        # Deep dark anodized mechanical cavity iron-graphite
    "sc_ext_truss_steel",        # Bead-blasted dark structural spaceframe truss steel
    "sc_ext_titanium_machined",  # Satin machined bare titanium collars/fasteners/probes
    "sc_ext_chrome_piston",      # Precision hydraulic linkage chrome rod
    "sc_ext_pipe_braid",         # Dark braided pressure/coolant conduit jacket
    "sc_ext_pipe_copper",        # Oxidized military copper-bronze thermal line
    "sc_ext_blast_soot",         # Scorched carbon-black thruster throat & exhaust plenum
    "sc_ext_radar_dielectric",   # Dead-matte dark stealth AESA carbon-weave radome
    "sc_ext_optic_lens",         # Deep smoked anti-reflective optical sensor dome
    # Restrained jewel-like recessed slit & nav lights (ZERO giant neon bars!)
    "sc_ext_emi_slit_amber",     # Polaris recessed warm-amber thermal / formation slit
    "sc_ext_emi_nav_red",        # Crisp port wingtip formation / strobe red jewel
    "sc_ext_emi_nav_green",      # Crisp starboard wingtip formation / strobe green jewel
    "sc_ext_emi_flood_cool",     # Crisp recessed hull-inspection cool-white floodlight
]

# Wave 5B Canonical Opaque Matte-Satin Tier-3 Palette for `tier3_detail_lib.Tier3Adapter` (ZERO glass, Coat=0.0!)
_SC_EXT_T3_PALETTE: dict[str, str] = {
    "hull": "sc_ext_armor_light",
    "gunmetal": "sc_ext_armor_dark",
    "frame": "sc_ext_truss_steel",
    "dark": "sc_ext_recess_iron",
    "chrome": "sc_ext_chrome_piston",
    "brass": "sc_ext_titanium_machined",
    "copper": "sc_ext_pipe_copper",
    "rubber": "sc_ext_pipe_braid",
    "fabric": "sc_ext_radar_dielectric",
    "wood": "sc_ext_armor_slate",
    "concrete": "sc_ext_armor_dark",
    "grate": "sc_ext_truss_steel",
    "ceramic": "sc_ext_armor_light",
    "accent": "sc_ext_armor_stripe_blue",
    "accent_red": "sc_ext_pipe_copper",
    "accent_blue": "sc_ext_armor_stripe_blue",
    "hazard": "sc_ext_greeble_trim",
    "emi_cyan": "sc_ext_emi_flood_cool",
    "emi_amber": "sc_ext_emi_slit_amber",
    "emi_warm": "sc_ext_emi_slit_amber",
    "emi_red": "sc_ext_emi_nav_red",
    "emi_green": "sc_ext_emi_nav_green",
    "ui_screen": "sc_ext_radar_dielectric",
    "signage": "sc_ext_greeble_trim",
}


def _sc_ad(b: ShipKitBuilder) -> t3.Tier3Adapter:
    """Wraps a ShipKitBuilder(slots=SC_EXT_SLOTS) in a Tier3Adapter with matte-satin sc_ext_* slots."""
    return t3.Tier3Adapter(b, palette=_SC_EXT_T3_PALETTE)


# ---------------------------------------------------------------------------
# 4K Star-Citizen Matte-Satin PBR Material Library (Strict Coat Weight = 0.0!)
# ---------------------------------------------------------------------------
def _load_image_cached(path: str, colorspace: str = "sRGB") -> bpy.types.Image | None:
    if not os.path.exists(path):
        return None
    abs_p = os.path.abspath(path)
    for img in bpy.data.images:
        if os.path.abspath(bpy.path.abspath(img.filepath)) == abs_p:
            try:
                img.colorspace_settings.name = colorspace
            except Exception:
                pass
            return img
    img = bpy.data.images.load(abs_p, check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    return img


def _zero_clearcoat(bsdf: bpy.types.ShaderNodeBsdfPrincipled) -> None:
    """Enforces strict Coat Weight = 0.0 across Blender 4.x/5.x Principled BSDF."""
    for inp_name in ("Coat Weight", "Clearcoat", "Sheen Weight"):
        inp = bsdf.inputs.get(inp_name)
        if inp is not None:
            inp.default_value = 0.0


def _wire_dx_normal_map(
    nt: bpy.types.NodeTree,
    vec_out,
    nor_path: str,
    strength: float,
    x_pos: float = -520.0,
    y_pos: float = -460.0,
):
    """Loads a DirectX/UE5 (+Y down) normal map, flips G -> 1-G for Cycles OpenGL tangent space,
    and returns the NormalMap output socket."""
    tex_nor = nt.nodes.new("ShaderNodeTexImage")
    tex_nor.location = (x_pos, y_pos)
    tex_nor.image = _load_image_cached(nor_path, "Non-Color")
    nt.links.new(vec_out, tex_nor.inputs["Vector"])

    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.location = (x_pos + 280, y_pos)
    nt.links.new(tex_nor.outputs["Color"], sep.inputs["Color"])

    inv_g = nt.nodes.new("ShaderNodeMath")
    inv_g.operation = "SUBTRACT"
    inv_g.location = (x_pos + 460, y_pos - 20)
    inv_g.inputs[0].default_value = 1.0
    nt.links.new(sep.outputs["Green"], inv_g.inputs[1])

    comb = nt.nodes.new("ShaderNodeCombineColor")
    comb.location = (x_pos + 640, y_pos)
    nt.links.new(sep.outputs["Red"], comb.inputs["Red"])
    nt.links.new(inv_g.outputs["Value"], comb.inputs["Green"])
    nt.links.new(sep.outputs["Blue"], comb.inputs["Blue"])

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.location = (x_pos + 840, y_pos)
    nmap.space = "TANGENT"
    nmap.inputs["Strength"].default_value = strength
    nt.links.new(comb.outputs["Color"], nmap.inputs["Color"])
    return nmap.outputs["Normal"]


def make_sc_4k_panel_material(
    name: str,
    tex_stem: str = "sc_hull_panel_dark_4k",
    tint: tuple[float, float, float] = (1.0, 1.0, 1.0),
    uv_scale: float = 0.26,
    rough_min: float = 0.54,
    rough_max: float = 0.78,
    metallic_scale: float = 1.0,
    metallic_bias: float = 0.0,
    specular: float = 0.30,
    normal_strength: float = 1.05,
    ao_strength: float = 0.52,
    edge_wear: float = 0.22,
    micro_bump: float = 0.08,
    use_uv_coords: bool = True,
) -> bpy.types.Material:
    """Builds a Star-Citizen 4K textured matte-satin aerospace armor shader (ZERO clearcoat!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        bpy.data.materials.remove(existing)

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.roughness = (rough_min + rough_max) * 0.5
    mat.metallic = max(0.0, min(1.0, 0.45 * metallic_scale + metallic_bias))
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1180, 140)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (860, 140)
    _zero_clearcoat(bsdf)
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = specular

    col_path = os.path.join(SC_SHIP_TEX_DIR, f"{tex_stem}_col.png")
    nor_path = os.path.join(SC_SHIP_TEX_DIR, f"{tex_stem}_nor.png")
    orm_path = os.path.join(SC_SHIP_TEX_DIR, f"{tex_stem}_orm.png")
    hgt_path = os.path.join(SC_SHIP_TEX_DIR, f"{tex_stem}_height.png")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1220, 100)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-1000, 100)
    mp.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    nt.links.new(tc.outputs["UV" if use_uv_coords else "Object"], mp.inputs["Vector"])

    # Macro weathering noise (breaks up large surfaces so even tiled 4K looks 100% organic!)
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-860, -820)
    n_macro.inputs["Scale"].default_value = 0.24
    n_macro.inputs["Detail"].default_value = 6.0
    n_macro.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.location = (-860, -1060)
    n_micro.inputs["Scale"].default_value = 26.0
    n_micro.inputs["Detail"].default_value = 5.0
    n_micro.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

    # 1. Albedo + Tint + 4K Cavity AO + Cycles Geometric AO + Subtle Edge-Wear
    if os.path.exists(col_path):
        tex_col = nt.nodes.new("ShaderNodeTexImage")
        tex_col.location = (-680, 340)
        tex_col.image = _load_image_cached(col_path, "sRGB")
        nt.links.new(mp.outputs["Vector"], tex_col.inputs["Vector"])
        col_sock = tex_col.outputs["Color"]
    else:
        rgb = nt.nodes.new("ShaderNodeRGB")
        rgb.location = (-680, 340)
        rgb.outputs[0].default_value = (0.28, 0.30, 0.33, 1.0)
        col_sock = rgb.outputs[0]

    if tint != (1.0, 1.0, 1.0):
        m_tint = nt.nodes.new("ShaderNodeMix")
        m_tint.data_type = "RGBA"
        m_tint.blend_type = "MULTIPLY"
        m_tint.clamp_result = True
        m_tint.location = (-360, 340)
        m_tint.inputs[0].default_value = 1.0
        m_tint.inputs[7].default_value = (*tint, 1.0)
        nt.links.new(col_sock, m_tint.inputs[6])
        col_sock = m_tint.outputs[2]

    # Subtle world-space macro oxidation shift (+/- 8% value breakup across large wings!)
    m_ramp = nt.nodes.new("ShaderNodeValToRGB")
    m_ramp.location = (-440, -820)
    m_ramp.color_ramp.elements[0].position = 0.25
    m_ramp.color_ramp.elements[0].color = (0.84, 0.85, 0.87, 1.0)
    m_ramp.color_ramp.elements[1].position = 0.78
    m_ramp.color_ramp.elements[1].color = (1.08, 1.08, 1.07, 1.0)
    nt.links.new(n_macro.outputs["Fac"], m_ramp.inputs["Fac"])

    mix_mac = nt.nodes.new("ShaderNodeMix")
    mix_mac.data_type = "RGBA"
    mix_mac.blend_type = "MULTIPLY"
    mix_mac.clamp_result = True
    mix_mac.location = (-120, 340)
    mix_mac.inputs[0].default_value = 0.42
    nt.links.new(col_sock, mix_mac.inputs[6])
    nt.links.new(m_ramp.outputs["Color"], mix_mac.inputs[7])
    col_sock = mix_mac.outputs[2]

    # Load 4K ORM (R=AO, G=Roughness, B=Metallic)
    orm_sep = None
    if os.path.exists(orm_path):
        tex_orm = nt.nodes.new("ShaderNodeTexImage")
        tex_orm.location = (-680, -40)
        tex_orm.image = _load_image_cached(orm_path, "Non-Color")
        nt.links.new(mp.outputs["Vector"], tex_orm.inputs["Vector"])
        orm_sep = nt.nodes.new("ShaderNodeSeparateColor")
        orm_sep.location = (-380, -40)
        nt.links.new(tex_orm.outputs["Color"], orm_sep.inputs["Color"])

        # Multiply 4K cavity AO lightly for super crisp panel trenches
        ao_tex_mix = nt.nodes.new("ShaderNodeMix")
        ao_tex_mix.data_type = "RGBA"
        ao_tex_mix.blend_type = "MULTIPLY"
        ao_tex_mix.clamp_result = True
        ao_tex_mix.location = (80, 340)
        ao_tex_mix.inputs[0].default_value = 0.36
        nt.links.new(col_sock, ao_tex_mix.inputs[6])
        nt.links.new(orm_sep.outputs["Red"], ao_tex_mix.inputs[7])
        col_sock = ao_tex_mix.outputs[2]

    # Cycles real geometric cavity AO (darkens 3D truss pockets, louver bays & armor overhangs!)
    ao_node = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_node.samples = 8
    ao_node.location = (60, 560)
    ao_node.inputs["Distance"].default_value = 0.38
    ao_ramp = nt.nodes.new("ShaderNodeValToRGB")
    ao_ramp.location = (240, 560)
    ao_ramp.color_ramp.elements[0].position = 0.18
    ao_ramp.color_ramp.elements[0].color = (0.14, 0.15, 0.17, 1.0)
    ao_ramp.color_ramp.elements[1].position = 0.92
    ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao_node.outputs["AO"], ao_ramp.inputs["Fac"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.clamp_result = True
    mix_ao.location = (380, 340)
    mix_ao.inputs[0].default_value = ao_strength
    nt.links.new(col_sock, mix_ao.inputs[6])
    nt.links.new(ao_ramp.outputs["Color"], mix_ao.inputs[7])
    col_sock = mix_ao.outputs[2]

    # Subtle 3D convex bevel edge wear (bare titanium catching raking storm light!)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (60, 780)
    pt_rng = nt.nodes.new("ShaderNodeMapRange")
    pt_rng.clamp = True
    pt_rng.location = (240, 780)
    pt_rng.inputs["From Min"].default_value = 0.512
    pt_rng.inputs["From Max"].default_value = 0.575
    pt_rng.inputs["To Min"].default_value = 0.0
    pt_rng.inputs["To Max"].default_value = edge_wear
    nt.links.new(geom.outputs["Pointiness"], pt_rng.inputs["Value"])

    mix_edge = nt.nodes.new("ShaderNodeMix")
    mix_edge.data_type = "RGBA"
    mix_edge.blend_type = "MIX"
    mix_edge.clamp_result = True
    mix_edge.location = (600, 340)
    mix_edge.inputs[7].default_value = (0.54, 0.57, 0.60, 1.0)
    nt.links.new(pt_rng.outputs["Result"], mix_edge.inputs[0])
    nt.links.new(col_sock, mix_edge.inputs[6])
    nt.links.new(mix_edge.outputs[2], bsdf.inputs["Base Color"])

    # 2. Roughness (strict matte-satin military range!) & Metallic
    if orm_sep is not None:
        r_rng = nt.nodes.new("ShaderNodeMapRange")
        r_rng.clamp = True
        r_rng.location = (340, -20)
        r_rng.inputs["From Min"].default_value = 0.44
        r_rng.inputs["From Max"].default_value = 0.88
        r_rng.inputs["To Min"].default_value = rough_min
        r_rng.inputs["To Max"].default_value = rough_max
        nt.links.new(orm_sep.outputs["Green"], r_rng.inputs["Value"])

        # Slight roughness reduction along worn 3D bevels for crisp edge glint
        r_sub = nt.nodes.new("ShaderNodeMath")
        r_sub.operation = "MULTIPLY"
        r_sub.location = (480, -140)
        r_sub.inputs[1].default_value = 0.25
        nt.links.new(pt_rng.outputs["Result"], r_sub.inputs[0])

        r_fin = nt.nodes.new("ShaderNodeMath")
        r_fin.operation = "SUBTRACT"
        r_fin.use_clamp = True
        r_fin.location = (640, -40)
        nt.links.new(r_rng.outputs["Result"], r_fin.inputs[0])
        nt.links.new(r_sub.outputs["Value"], r_fin.inputs[1])
        nt.links.new(r_fin.outputs["Value"], bsdf.inputs["Roughness"])

        # Metallic scaled + biased cleanly
        m_mul = nt.nodes.new("ShaderNodeMath")
        m_mul.operation = "MULTIPLY"
        m_mul.location = (340, -220)
        m_mul.inputs[1].default_value = metallic_scale
        nt.links.new(orm_sep.outputs["Blue"], m_mul.inputs[0])

        m_add = nt.nodes.new("ShaderNodeMath")
        m_add.operation = "ADD"
        m_add.use_clamp = True
        m_add.location = (540, -220)
        m_add.inputs[1].default_value = metallic_bias
        nt.links.new(m_mul.outputs["Value"], m_add.inputs[0])
        nt.links.new(m_add.outputs["Value"], bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Roughness"].default_value = (rough_min + rough_max) * 0.5
        bsdf.inputs["Metallic"].default_value = max(0.0, min(1.0, 0.45 * metallic_scale + metallic_bias))

    # 3. Crisp 4K Normal Map (DirectX G-flipped!) + Micro-Height & Metal Grain Bump
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (620, -440)
    bump.inputs["Strength"].default_value = micro_bump
    bump.inputs["Distance"].default_value = 0.0025

    if os.path.exists(hgt_path):
        tex_h = nt.nodes.new("ShaderNodeTexImage")
        tex_h.location = (-680, -1240)
        tex_h.image = _load_image_cached(hgt_path, "Non-Color")
        nt.links.new(mp.outputs["Vector"], tex_h.inputs["Vector"])
        h_mix = nt.nodes.new("ShaderNodeMix")
        h_mix.data_type = "FLOAT"
        h_mix.location = (180, -1060)
        h_mix.inputs[0].default_value = 0.35
        nt.links.new(tex_h.outputs["Color"], h_mix.inputs[2])
        nt.links.new(n_micro.outputs["Fac"], h_mix.inputs[3])
        nt.links.new(h_mix.outputs[0], bump.inputs["Height"])
    else:
        nt.links.new(n_micro.outputs["Fac"], bump.inputs["Height"])

    if os.path.exists(nor_path) and normal_strength > 0.01:
        nor_out = _wire_dx_normal_map(nt, mp.outputs["Vector"], nor_path, normal_strength, x_pos=-560.0, y_pos=-460.0)
        nt.links.new(nor_out, bump.inputs["Normal"])

    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_solid_aerospace_metal(
    name: str,
    base_rgb: tuple[float, float, float],
    metallic: float,
    rough_min: float,
    rough_max: float,
    specular: float = 0.32,
    ao_strength: float = 0.54,
    edge_wear: float = 0.24,
    noise_scale: float = 18.0,
    bump_strength: float = 0.09,
) -> bpy.types.Material:
    """Matte-satin weathered mechanical alloy (trusses, pipes, iron bays, blast soot — Coat=0.0!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        bpy.data.materials.remove(existing)

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.roughness = (rough_min + rough_max) * 0.5
    mat.metallic = metallic
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (920, 120)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (640, 120)
    bsdf.inputs["Metallic"].default_value = metallic
    _zero_clearcoat(bsdf)
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = specular

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-780, 0)

    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.location = (-540, 120)
    n1.inputs["Scale"].default_value = noise_scale
    n1.inputs["Detail"].default_value = 7.0
    n1.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    # Subtle mottled metallic value breakup
    c_ramp = nt.nodes.new("ShaderNodeValToRGB")
    c_ramp.location = (-260, 220)
    c_ramp.color_ramp.elements[0].position = 0.22
    c_ramp.color_ramp.elements[0].color = (base_rgb[0] * 0.78, base_rgb[1] * 0.78, base_rgb[2] * 0.80, 1.0)
    c_ramp.color_ramp.elements[1].position = 0.78
    c_ramp.color_ramp.elements[1].color = (min(1.0, base_rgb[0] * 1.18), min(1.0, base_rgb[1] * 1.18), min(1.0, base_rgb[2] * 1.18), 1.0)
    nt.links.new(n1.outputs["Fac"], c_ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.location = (-260, 440)
    ao.inputs["Distance"].default_value = 0.30
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.location = (-40, 440)
    ao_r.color_ramp.elements[0].position = 0.18
    ao_r.color_ramp.elements[0].color = (0.14, 0.15, 0.16, 1.0)
    ao_r.color_ramp.elements[1].position = 0.90
    ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.clamp_result = True
    mix_ao.location = (180, 260)
    mix_ao.inputs[0].default_value = ao_strength
    nt.links.new(c_ramp.outputs["Color"], mix_ao.inputs[6])
    nt.links.new(ao_r.outputs["Color"], mix_ao.inputs[7])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-40, 660)
    pt = nt.nodes.new("ShaderNodeMapRange")
    pt.clamp = True
    pt.location = (160, 660)
    pt.inputs["From Min"].default_value = 0.515
    pt.inputs["From Max"].default_value = 0.585
    pt.inputs["To Min"].default_value = 0.0
    pt.inputs["To Max"].default_value = edge_wear
    nt.links.new(geom.outputs["Pointiness"], pt.inputs["Value"])

    mix_ew = nt.nodes.new("ShaderNodeMix")
    mix_ew.data_type = "RGBA"
    mix_ew.clamp_result = True
    mix_ew.location = (400, 260)
    mix_ew.inputs[7].default_value = (0.56, 0.59, 0.62, 1.0)
    nt.links.new(pt.outputs["Result"], mix_ew.inputs[0])
    nt.links.new(mix_ao.outputs[2], mix_ew.inputs[6])
    nt.links.new(mix_ew.outputs[2], bsdf.inputs["Base Color"])

    r_mr = nt.nodes.new("ShaderNodeMapRange")
    r_mr.clamp = True
    r_mr.location = (240, 20)
    r_mr.inputs["From Min"].default_value = 0.25
    r_mr.inputs["From Max"].default_value = 0.78
    r_mr.inputs["To Min"].default_value = rough_min
    r_mr.inputs["To Max"].default_value = rough_max
    nt.links.new(n1.outputs["Fac"], r_mr.inputs["Value"])
    nt.links.new(r_mr.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (340, -180)
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.0025
    nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_smoked_optic_lens(name: str) -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        bpy.data.materials.remove(existing)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.roughness = 0.06
    mat.metallic = 0.15
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.04, 0.08, 0.12, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.18
    bsdf.inputs["Roughness"].default_value = 0.06
    if bsdf.inputs.get("IOR") is not None:
        bsdf.inputs["IOR"].default_value = 1.56
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.45
    _zero_clearcoat(bsdf)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_jewel_emissive(name: str, rgb: tuple[float, float, float], strength: float) -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        bpy.data.materials.remove(existing)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.roughness = 0.28
    mat.metallic = 0.0
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["Metallic"].default_value = 0.0
    if bsdf.inputs.get("Emission Color") is not None:
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    if bsdf.inputs.get("Emission Strength") is not None:
        bsdf.inputs["Emission Strength"].default_value = strength
    _zero_clearcoat(bsdf)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_sc_exterior_materials() -> dict[str, bpy.types.Material]:
    """Builds all 18 Star-Citizen exterior matte-satin PBR shaders with embedded 4K maps & 0 clearcoat."""
    mats: dict[str, bpy.types.Material] = {
        "sc_ext_armor_dark": make_sc_4k_panel_material(
            "sc_ext_armor_dark", "sc_hull_panel_dark_4k",
            tint=(0.94, 0.96, 1.00), uv_scale=0.34,
            rough_min=0.54, rough_max=0.76, metallic_scale=0.95, metallic_bias=0.06,
            specular=0.32, normal_strength=1.15, ao_strength=0.54, edge_wear=0.26, micro_bump=0.07,
        ),
        "sc_ext_armor_light": make_sc_4k_panel_material(
            "sc_ext_armor_light", "sc_hull_panel_light_4k",
            tint=(0.96, 0.98, 1.00), uv_scale=0.34,
            rough_min=0.56, rough_max=0.78, metallic_scale=0.90, metallic_bias=0.02,
            specular=0.28, normal_strength=1.10, ao_strength=0.50, edge_wear=0.16, micro_bump=0.07,
        ),
        "sc_ext_armor_slate": make_sc_4k_panel_material(
            "sc_ext_armor_slate", "sc_hull_panel_light_4k",
            tint=(0.64, 0.68, 0.73), uv_scale=0.36,
            rough_min=0.54, rough_max=0.76, metallic_scale=1.05, metallic_bias=0.12,
            specular=0.31, normal_strength=1.12, ao_strength=0.52, edge_wear=0.22, micro_bump=0.07,
        ),
        "sc_ext_armor_stripe_blue": make_sc_4k_panel_material(
            "sc_ext_armor_stripe_blue", "sc_hull_panel_light_4k",
            tint=(0.34, 0.48, 0.62), uv_scale=0.40,
            rough_min=0.58, rough_max=0.78, metallic_scale=0.55, metallic_bias=0.0,
            specular=0.26, normal_strength=0.95, ao_strength=0.52, edge_wear=0.24, micro_bump=0.06,
        ),
        "sc_ext_greeble_trim": make_sc_4k_panel_material(
            "sc_ext_greeble_trim", "sc_hull_greeble_trim_4k",
            tint=(0.96, 0.98, 1.00), uv_scale=0.42,
            rough_min=0.52, rough_max=0.78, metallic_scale=1.0, metallic_bias=0.05,
            specular=0.32, normal_strength=1.20, ao_strength=0.56, edge_wear=0.24, micro_bump=0.08,
        ),
        "sc_ext_recess_iron": _make_solid_aerospace_metal(
            "sc_ext_recess_iron", (0.055, 0.062, 0.072),
            metallic=0.52, rough_min=0.66, rough_max=0.82, specular=0.26,
            ao_strength=0.62, edge_wear=0.10, noise_scale=16.0, bump_strength=0.10,
        ),
        "sc_ext_truss_steel": _make_solid_aerospace_metal(
            "sc_ext_truss_steel", (0.145, 0.160, 0.180),
            metallic=0.78, rough_min=0.52, rough_max=0.68, specular=0.34,
            ao_strength=0.58, edge_wear=0.28, noise_scale=22.0, bump_strength=0.09,
        ),
        "sc_ext_titanium_machined": _make_solid_aerospace_metal(
            "sc_ext_titanium_machined", (0.48, 0.51, 0.55),
            metallic=0.88, rough_min=0.42, rough_max=0.56, specular=0.36,
            ao_strength=0.44, edge_wear=0.14, noise_scale=30.0, bump_strength=0.06,
        ),
        "sc_ext_chrome_piston": _make_solid_aerospace_metal(
            "sc_ext_chrome_piston", (0.78, 0.81, 0.85),
            metallic=0.96, rough_min=0.20, rough_max=0.30, specular=0.38,
            ao_strength=0.26, edge_wear=0.0, noise_scale=40.0, bump_strength=0.02,
        ),
        "sc_ext_pipe_braid": _make_solid_aerospace_metal(
            "sc_ext_pipe_braid", (0.11, 0.12, 0.135),
            metallic=0.38, rough_min=0.62, rough_max=0.78, specular=0.26,
            ao_strength=0.54, edge_wear=0.12, noise_scale=46.0, bump_strength=0.16,
        ),
        "sc_ext_pipe_copper": _make_solid_aerospace_metal(
            "sc_ext_pipe_copper", (0.42, 0.24, 0.14),
            metallic=0.82, rough_min=0.46, rough_max=0.62, specular=0.34,
            ao_strength=0.48, edge_wear=0.14, noise_scale=24.0, bump_strength=0.07,
        ),
        "sc_ext_blast_soot": _make_solid_aerospace_metal(
            "sc_ext_blast_soot", (0.042, 0.044, 0.050),
            metallic=0.42, rough_min=0.72, rough_max=0.86, specular=0.24,
            ao_strength=0.64, edge_wear=0.06, noise_scale=28.0, bump_strength=0.12,
        ),
        "sc_ext_radar_dielectric": _make_solid_aerospace_metal(
            "sc_ext_radar_dielectric", (0.095, 0.105, 0.120),
            metallic=0.14, rough_min=0.66, rough_max=0.80, specular=0.24,
            ao_strength=0.54, edge_wear=0.08, noise_scale=52.0, bump_strength=0.10,
        ),
        "sc_ext_optic_lens": _make_smoked_optic_lens("sc_ext_optic_lens"),
        "sc_ext_emi_slit_amber": _make_jewel_emissive("sc_ext_emi_slit_amber", (1.00, 0.36, 0.06), strength=6.5),
        "sc_ext_emi_nav_red": _make_jewel_emissive("sc_ext_emi_nav_red", (0.98, 0.10, 0.06), strength=7.5),
        "sc_ext_emi_nav_green": _make_jewel_emissive("sc_ext_emi_nav_green", (0.10, 0.90, 0.32), strength=7.0),
        "sc_ext_emi_flood_cool": _make_jewel_emissive("sc_ext_emi_flood_cool", (0.86, 0.94, 1.00), strength=8.5),
    }
    return mats


def audit_materials_zero_clearcoat(mats: dict[str, bpy.types.Material]) -> dict[str, Any]:
    """Verifies EVERY Principled BSDF material has Coat Weight == 0.0 (strict realism law!)."""
    violations: list[str] = []
    checked = 0
    for name, mat in mats.items():
        if not mat.use_nodes or mat.node_tree is None:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                checked += 1
                cw = node.inputs.get("Coat Weight") or node.inputs.get("Clearcoat")
                if cw is not None and float(cw.default_value) > 1e-5:
                    violations.append(f"{name}: Coat Weight={cw.default_value}")
    return {"checked_bsdf": checked, "clearcoat_violations": violations, "zero_clearcoat_pass": len(violations) == 0}


# ---------------------------------------------------------------------------
# Reusable Hard-Surface Sub-Primitives (Flush Z=0 Mounting Law!)
# ---------------------------------------------------------------------------
def _oct_ring(hx: float, hy: float, c: float) -> list[tuple[float, float]]:
    c = min(c, hx * 0.6, hy * 0.6)
    return [
        (-hx + c, -hy), (hx - c, -hy), (hx, -hy + c), (hx, hy - c),
        (hx - c, hy), (-hx + c, hy), (-hx, hy - c), (-hx, -hy + c),
    ]


def _bolt(b: ShipKitBuilder, pos: tuple[float, float, float], r: float = 0.014, h: float = 0.012, rot=(0.0, 0.0, 0.0)) -> None:
    b.push_tr(pos, rot)
    b.cylinder((0.0, 0.0, h * 0.25), r * 1.38, h * 0.5, "sc_ext_recess_iron", segs=12, bucket="fine")
    b.cylinder((0.0, 0.0, h * 0.65), r, h * 0.75, "sc_ext_titanium_machined", segs=6, bucket="fine")
    b.pop_xform()


def _bolt_row(b: ShipKitBuilder, p0: tuple[float, float, float], p1: tuple[float, float, float], count: int, r: float = 0.014) -> None:
    for i in range(count):
        t = i / max(1, count - 1) if count > 1 else 0.5
        p = (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, p0[2] + (p1[2] - p0[2]) * t)
        _bolt(b, p, r=r)


def _beveled_frame_skirt(
    b: ShipKitBuilder,
    sx: float,
    sy: float,
    wall: float,
    height: float,
    chamfer: float = 0.14,
    mat: str = "sc_ext_armor_dark",
    backing_mat: str = "sc_ext_recess_iron",
    base_thick: float = 0.024,
) -> None:
    """Builds a flush-snap Z=0 chamfered armored surround frame enclosing a dark recessed cavity."""
    hx, hy = sx * 0.5, sy * 0.5
    outer = _oct_ring(hx, hy, chamfer)
    inner = _oct_ring(max(0.05, hx - wall), max(0.05, hy - wall), max(0.02, chamfer - wall * 0.45))
    # Dark flush recessed floor plate at Z=0..base_thick
    b.extrude_poly(outer, base_thick, axis="Z", center=(0.0, 0.0, base_thick * 0.5), mat=backing_mat, bucket="plate")
    # Sloped/beveled armored outer collar ring rising cleanly from Z=0..height
    b.hollow_frame_extrude(outer, inner, height, axis="Z", center=(0.0, 0.0, height * 0.5), mat=mat, bucket="plate")


def _tapered_shroud_ring(
    b: ShipKitBuilder,
    outer_bot: list[tuple[float, float]],
    outer_top: list[tuple[float, float]],
    inner_top: list[tuple[float, float]],
    z0: float,
    z1: float,
    mat: str = "sc_ext_armor_dark",
    bucket: str = "plate",
) -> None:
    """Sloped compound-bevel outer armor skirt (Zero boxy 90-deg walls — authentic Star Citizen silhouette!)."""
    sec0 = [(x, y, z0) for x, y in outer_bot]
    sec1 = [(x, y, z1) for x, y in outer_top]
    sec2 = [(x, y, z1) for x, y in inner_top]
    sec3 = [(x, y, z0 + 0.025) for x, y in inner_top]
    b.loft_sections([sec0, sec1, sec2, sec3], mat=mat, bucket=bucket, cap_start=False, cap_end=False, closed_ring=True)


def _rcs_nozzle(b: ShipKitBuilder, pos: tuple[float, float, float], rot: tuple[float, float, float], scale: float = 1.0) -> None:
    """Precision lathed Star-Citizen reaction-control thruster bell with scorched soot liner & titanium collar."""
    b.push_tr(pos, rot, scale=scale)
    # Outer titanium flange collar
    b.ring((0.0, 0.0, 0.02), 0.115, 0.082, 0.036, "sc_ext_titanium_machined", segs=22, bucket="mech")
    # Bell contour (outer metal)
    b.lathe(
        [(0.048, -0.05), (0.056, -0.01), (0.078, 0.04), (0.095, 0.095), (0.084, 0.095), (0.066, 0.035), (0.036, -0.045)],
        segs=24, mat="sc_ext_blast_soot", bucket="smooth", closed=True,
    )
    # Inner dark throat cap
    b.cylinder((0.0, 0.0, -0.032), 0.038, 0.025, "sc_ext_recess_iron", segs=18, bucket="smooth")
    b.pop_xform()


def _sc_hydraulic_piston(
    b: ShipKitBuilder,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    barrel_r: float = 0.034,
    barrel_frac: float = 0.54,
    barrel_mat: str = "sc_ext_truss_steel",
    collar_mat: str = "sc_ext_titanium_machined",
) -> None:
    """Two-stage hydraulic piston using purely sc_ext_* material slots."""
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    if d.length < 1e-4:
        return
    u = d.normalized()
    vmid = v0 + u * (d.length * barrel_frac)
    b.tube(tuple(v0), tuple(vmid), barrel_r, barrel_mat, segs=18, bucket="smooth")
    b.tube(tuple(vmid - u * (barrel_r * 1.15)), tuple(vmid + u * (barrel_r * 0.55)), barrel_r * 1.18, collar_mat, segs=14, bucket="mech")
    b.tube(tuple(vmid), tuple(v1), barrel_r * 0.54, "sc_ext_chrome_piston", segs=16, bucket="smooth")
    for end_p in (v0, v1):
        b.sphere(tuple(end_p), barrel_r * 0.90, "sc_ext_titanium_machined", u_segs=12, v_segs=10, bucket="smooth")


def _sc_clevis_yoke(
    b: ShipKitBuilder,
    center: tuple[float, float, float],
    width: float = 0.14,
    depth: float = 0.13,
    pin_r: float = 0.022,
    mat: str = "sc_ext_truss_steel",
) -> None:
    """Heavy aerospace clevis hinge yoke using purely sc_ext_* material slots."""
    b.push_tr(center, (0.0, 0.0, 0.0))
    ear_t = max(0.022, width * 0.22)
    b.box((0.0, 0.0, 0.0), (width, depth * 0.72, ear_t * 1.3), mat, bucket="mech")
    for sx in (-1.0, 1.0):
        ex = sx * (width * 0.5 - ear_t * 0.5)
        b.box((ex, 0.0, depth * 0.45), (ear_t, depth * 0.70, depth * 0.82), mat, bucket="mech")
        b.cylinder((ex, 0.0, depth * 0.78), depth * 0.34, ear_t * 1.08, mat, segs=16, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((0.0, 0.0, depth * 0.78), pin_r, width * 1.28, "sc_ext_chrome_piston", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    b.pop_xform()


# ===========================================================================
# GROUP 1: RECESSED MECHANICAL CUTOUTS & TRUSS BAYS (6 PARTS)
# ===========================================================================

def build_truss_cutout_bay_4m(b: ShipKitBuilder) -> None:
    """1. Armored recessed cutout pocket revealing exposed diagonal spaceframe trusswork (RSI Polaris signature!)."""
    # Flush dark recessed well floor
    ob = _oct_ring(2.00, 0.68, 0.24)
    ot = _oct_ring(1.88, 0.58, 0.22)
    it = _oct_ring(1.66, 0.42, 0.16)
    b.extrude_poly(ob, 0.028, axis="Z", center=(0.0, 0.0, 0.014), mat="sc_ext_recess_iron", bucket="plate")
    _tapered_shroud_ring(b, ob, ot, it, 0.0, 0.24, mat="sc_ext_armor_dark")

    # Stepped overhanging chamfered light-titanium armor brow along +Y side (exact Polaris shadow overhang!)
    brow_pts = [(-1.82, 0.22), (1.82, 0.22), (1.92, 0.40), (1.76, 0.60), (-1.76, 0.60), (-1.92, 0.40)]
    b.extrude_poly(brow_pts, 0.085, axis="Z", center=(0.0, 0.0, 0.278), mat="sc_ext_armor_light", bucket="plate")
    # Tactical muted slate-blue leading bevel strip on armor brow
    b.chamfer_box((0.0, 0.55, 0.26), (3.10, 0.10, 0.055), cut=0.02, mat="sc_ext_armor_stripe_blue", bucket="mech")

    # Sub-floor dark mechanical ribs & bulkhead cross-stiffeners
    for xi in range(-4, 5):
        b.box((xi * 0.38, 0.0, 0.055), (0.055, 0.84, 0.065), "sc_ext_truss_steel", bucket="mech")

    # Iconic 3D Diagonal Warren Spaceframe Truss (2 parallel chord beams + zig-zag diagonal struts + gussets!)
    for sy in (-0.28, 0.24):
        b.box((0.0, sy, 0.155), (3.32, 0.075, 0.080), "sc_ext_truss_steel", bucket="mech")
        b.box((0.0, sy, 0.198), (3.30, 0.095, 0.022), "sc_ext_titanium_machined", bucket="fine")

    n_bays = 7
    x_start, x_end = -1.54, 1.54
    pitch = (x_end - x_start) / n_bays
    for i in range(n_bays):
        xa = x_start + i * pitch
        xm = xa + pitch * 0.5
        xb = xa + pitch
        p_a = (xa, -0.26, 0.155)
        p_m = (xm, 0.22, 0.155)
        p_b = (xb, -0.26, 0.155)
        b.beam(p_a, p_m, 0.056, 0.056, "sc_ext_truss_steel", bucket="mech")
        b.beam(p_m, p_b, 0.056, 0.056, "sc_ext_truss_steel", bucket="mech")
        # Secondary vertical tie strut & riveted triangular gusset collar at each node
        b.beam((xm, -0.26, 0.105), (xm, 0.22, 0.105), 0.032, 0.032, "sc_ext_recess_iron", bucket="fine")
        b.chamfer_box((xa, -0.26, 0.192), (0.12, 0.11, 0.026), cut=0.025, mat="sc_ext_titanium_machined", bucket="fine")
        b.chamfer_box((xm, 0.22, 0.192), (0.12, 0.11, 0.026), cut=0.025, mat="sc_ext_titanium_machined", bucket="fine")
        _bolt(b, (xa, -0.26, 0.205), r=0.011, h=0.010)
        _bolt(b, (xm, 0.22, 0.205), r=0.011, h=0.010)

    # Exposed recessed pressure & coolant conduit lines snaking underneath the truss!
    b.tube((-1.62, -0.08, 0.095), (1.62, -0.08, 0.095), 0.032, "sc_ext_pipe_braid", segs=16, bucket="smooth")
    b.tube((-1.62, 0.05, 0.085), (1.62, 0.05, 0.085), 0.022, "sc_ext_pipe_copper", segs=14, bucket="smooth")
    for cx in (-1.15, -0.38, 0.38, 1.15):
        b.box((cx, -0.02, 0.105), (0.06, 0.24, 0.055), "sc_ext_titanium_machined", bucket="fine")

    # Two armored retaining cross-straps bridging the forward & aft ends of the cutout
    for sx in (-1.28, 1.28):
        b.chamfer_box((sx, -0.08, 0.245), (0.24, 0.96, 0.048), cut=0.04, mat="sc_ext_armor_slate", bucket="plate")
        _bolt(b, (sx, -0.46, 0.270), r=0.014)
        _bolt(b, (sx, 0.34, 0.270), r=0.014)

    _bolt_row(b, (-1.62, -0.50, 0.242), (1.62, -0.50, 0.242), 9, r=0.013)
    _bolt_row(b, (-1.62, 0.44, 0.322), (1.62, 0.44, 0.322), 9, r=0.013)
    # Wave 5B Tier-3 hull detail: riveted brow splice seam, flanged coolant elbows, recessed inspection hatches & gussets
    ad = _sc_ad(b)
    t3.add_rivet_seam_strip(
        ad, p0=(-1.64, 0.34, 0.318), p1=(1.64, 0.34, 0.318),
        width=0.068, thick=0.008, pitch=0.19, rivet_r=0.006, up=(0.0, 0.0, 1.0),
        strip_mat="frame", groove_mat="dark", rivet_mat="brass",
    )
    for sx in (-1.52, 1.52):
        t3.add_recessed_hex_bolt_plate(
            ad, center=(sx, -0.49, 0.240), width=0.28, height=0.14, thick=0.014,
            cols=2, rows=2, bolt_r=0.007, plate_mat="frame", bolt_mat="brass", recess_mat="dark",
        )
        t3.add_flanged_pipe_elbow_manifold(
            ad, center=(sx * 0.96, -0.06, 0.095), pipe_r=0.028, bend_r=0.085, angle_deg=90.0,
            bolt_count=6, rot=(0.0, math.pi * 0.5, 0.0 if sx < 0 else math.pi),
            pipe_mat="copper", flange_mat="frame", gasket_mat="dark", bolt_mat="brass",
        )
    for gx in (-0.82, 0.0, 0.82):
        t3.add_gusset_bracket_rib(
            ad, center=(gx, -0.38, 0.042), length=0.14, height=0.14, thick=0.018,
            flange_w=0.048, lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="brass",
        )
    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


def build_dorsal_pipe_trench_4m(b: ShipKitBuilder) -> None:
    """2. Recessed dorsal hull spine mechanical channel w/ braided pipes, shutoff manifold & bridge clamps."""
    ob = _oct_ring(2.00, 0.58, 0.18)
    ot = _oct_ring(1.90, 0.50, 0.16)
    it = _oct_ring(1.74, 0.34, 0.11)
    b.extrude_poly(ob, 0.026, axis="Z", center=(0.0, 0.0, 0.013), mat="sc_ext_recess_iron", bucket="plate")
    _tapered_shroud_ring(b, ob, ot, it, 0.0, 0.23, mat="sc_ext_armor_dark")

    # Recessed floor cross-sleepers
    for xi in range(-6, 7):
        b.box((xi * 0.28, 0.0, 0.042), (0.045, 0.66, 0.036), "sc_ext_truss_steel", bucket="fine")

    # 4 parallel longitudinal mechanical pipes & braided conduits
    pipes = [
        (-0.21, 0.115, 0.038, "sc_ext_pipe_braid"),
        (-0.08, 0.132, 0.030, "sc_ext_titanium_machined"),
        (0.06,  0.110, 0.026, "sc_ext_pipe_copper"),
        (0.20,  0.125, 0.042, "sc_ext_truss_steel"),
    ]
    for py, pz, pr, pm in pipes:
        b.tube((-1.72, py, pz), (1.72, py, pz), pr, pm, segs=18, bucket="smooth")
        for fx in (-1.35, -0.65, 0.65, 1.35):
            b.cylinder((fx, py, pz), pr * 1.32, 0.048, "sc_ext_titanium_machined", segs=12, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # Braided flexible Bezier crossover jumper hose curving across the manifold
    b.bezier_hose(
        (-0.56, -0.21, 0.155), (-0.34, -0.26, 0.215), (0.28, 0.18, 0.215), (0.54, 0.06, 0.145),
        radius=0.020, segs=22, ring_segs=12, mat="sc_ext_pipe_braid", clamp_mat="sc_ext_titanium_machined", n_clamps=2, ribbed=True,
    )

    # Central machined shutoff manifold block + twin pressure valves & coupling nuts
    b.chamfer_box((0.0, 0.0, 0.125), (0.42, 0.56, 0.15), cut=0.04, mat="sc_ext_truss_steel", bucket="mech")
    for vy in (-0.15, 0.15):
        b.cylinder((0.0, vy, 0.215), 0.065, 0.042, "sc_ext_titanium_machined", segs=8, bucket="fine")
        b.torus((0.0, vy, 0.242), 0.072, 0.012, "sc_ext_armor_stripe_blue", major_segs=20, minor_segs=10, bucket="smooth")
        b.tube((-0.068, vy, 0.242), (0.068, vy, 0.242), 0.009, "sc_ext_titanium_machined", segs=8, bucket="smooth")
        b.tube((0.0, vy - 0.068, 0.242), (0.0, vy + 0.068, 0.242), 0.009, "sc_ext_titanium_machined", segs=8, bucket="smooth")

    # 4 heavy stepped armored bridge clamp straps spanning over the pipe chase
    for bx in (-1.42, -0.78, 0.78, 1.42):
        b.chamfer_box((bx, 0.0, 0.252), (0.26, 0.96, 0.058), cut=0.035, mat="sc_ext_armor_light", bucket="plate")
        b.chamfer_box((bx, 0.0, 0.284), (0.14, 0.72, 0.022), cut=0.02, mat="sc_ext_greeble_trim", bucket="fine")
        _bolt(b, (bx, -0.40, 0.282), r=0.013)
        _bolt(b, (bx, 0.40, 0.282), r=0.013)

    # Wave 5B Tier-3 hull detail: flanged pipe manifolds, braided bypass loom, handwheel shutoff, junction box & rivet seams
    ad = _sc_ad(b)
    for sy in (-0.42, 0.42):
        t3.add_rivet_seam_strip(
            ad, p0=(-1.66, sy, 0.230), p1=(1.66, sy, 0.230),
            width=0.062, thick=0.008, pitch=0.22, rivet_r=0.006, up=(0.0, 0.0, 1.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        )
    for sx in (-1.08, 1.08):
        t3.add_flanged_pipe_elbow_manifold(
            ad, center=(sx, 0.10, 0.115), pipe_r=0.030, bend_r=0.085, angle_deg=90.0,
            bolt_count=6, rot=(math.pi * 0.5, 0.0, 0.0 if sx < 0 else math.pi),
            pipe_mat="copper", flange_mat="frame", gasket_mat="dark", bolt_mat="brass",
        )
        t3.add_cable_gland_junction_box(
            ad, center=(sx, -0.22, 0.095), width=0.22, height=0.16, depth=0.075,
            glands_bottom=2, glands_side=1, rot=(math.pi * 0.5, 0.0, 0.0),
            box_mat="frame", lid_mat="gunmetal", gasket_mat="dark", gland_mat="brass", led_mat="emi_amber",
        )
    t3.add_rotary_handwheel_valve(
        ad, center=(-0.44, 0.0, 0.155), radius=0.095, spokes=5, stem_h=0.105,
        wheel_mat="accent", body_mat="gunmetal", stem_mat="chrome", nut_mat="brass",
    )
    t3.add_braided_hose_loom(
        ad, p0=(0.24, -0.22, 0.125), p1=(0.48, -0.28, 0.195), p2=(0.82, 0.18, 0.195), p3=(1.08, 0.16, 0.125),
        radius=0.016, strands=2, segs=16, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="frame", clamp_mat="chrome", accent_mat="brass",
    )

    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


def build_cooling_slit_trench_4m(b: ShipKitBuilder) -> None:
    """3. Deep louvered heat-exchanger trench w/ delicate Polaris warm-amber recessed thermal slit core."""
    ob = _oct_ring(2.00, 0.46, 0.16)
    ot = _oct_ring(1.90, 0.38, 0.14)
    it = _oct_ring(1.74, 0.25, 0.09)
    b.extrude_poly(ob, 0.026, axis="Z", center=(0.0, 0.0, 0.013), mat="sc_ext_blast_soot", bucket="plate")
    _tapered_shroud_ring(b, ob, ot, it, 0.0, 0.21, mat="sc_ext_armor_dark")

    # Deep recessed warm-amber glowing thermal core strip tucked cleanly inside the vent well!
    b.box((0.0, 0.04, 0.045), (3.30, 0.09, 0.028), "sc_ext_emi_slit_amber", bucket="raw")
    # Dark cross-bars fragmenting the core into authentic segmented radiator cells
    for xi in range(-5, 6):
        b.box((xi * 0.30, 0.04, 0.068), (0.036, 0.46, 0.042), "sc_ext_blast_soot", bucket="fine")

    # 26 angled 3D titanium heat-exchanger cooling blades shielding the recessed core
    n_fins = 26
    for i in range(n_fins):
        fx = -1.62 + (i + 0.5) * (3.24 / n_fins)
        b.box((fx, 0.0, 0.135), (0.022, 0.46, 0.115), "sc_ext_truss_steel", bucket="mech", rot=(0.0, math.radians(32.0), 0.0))

    # Twin longitudinal copper thermal manifold rods tying the radiator fins
    for fy in (-0.15, 0.15):
        b.tube((-1.70, fy, 0.110), (1.70, fy, 0.110), 0.016, "sc_ext_pipe_copper", segs=12, bucket="smooth")

    # Sleek overhanging beveled armor hood brow (leaves a razor-sharp ~7cm shadow slit catching amber bounce!)
    hood_pts = [(-1.86, -0.02), (1.86, -0.02), (1.92, 0.18), (1.80, 0.42), (-1.80, 0.42), (-1.92, 0.18)]
    b.extrude_poly(hood_pts, 0.068, axis="Z", center=(0.0, 0.0, 0.242), mat="sc_ext_armor_slate", bucket="plate")
    b.chamfer_box((0.0, 0.34, 0.278), (3.10, 0.10, 0.024), cut=0.02, mat="sc_ext_armor_stripe_blue", bucket="fine")
    # 3 slim armor retaining bridge ribs across the slit opening
    for rx in (-1.05, 0.0, 1.05):
        b.chamfer_box((rx, -0.16, 0.215), (0.14, 0.34, 0.038), cut=0.02, mat="sc_ext_armor_dark", bucket="mech")
        _bolt(b, (rx, -0.28, 0.236), r=0.012)

    _bolt_row(b, (-1.65, 0.22, 0.278), (1.65, 0.22, 0.278), 8, r=0.012)
    # Wave 5B Tier-3 hull detail: recessed radiator louver banks, copper heatsink fin blocks, splice seams & access plates
    ad = _sc_ad(b)
    for hx in (-1.28, 0.0, 1.28):
        t3.add_cooling_fin_heatsink_block(
            ad, center=(hx, 0.18, 0.270), width=0.52, depth=0.042, height=0.22, fin_count=12,
            rot=(math.pi * 0.5, 0.0, 0.0), fin_mat="frame", base_mat="dark", pipe_mat="copper", clamp_mat="brass",
        )
    for lx in (-0.64, 0.64):
        t3.add_angled_louver_vent_grille(
            ad, center=(lx, 0.18, 0.268), width=0.56, height=0.22, depth=0.040, blade_count=7, angle_deg=28.0,
            rot=(math.pi * 0.5, 0.0, 0.0), frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="brass",
        )
        t3.add_recessed_hex_bolt_plate(
            ad, center=(lx, -0.32, 0.210), width=0.36, height=0.11, thick=0.014,
            cols=3, rows=1, bolt_r=0.007, plate_mat="frame", bolt_mat="brass", recess_mat="dark",
        )
    t3.add_rivet_seam_strip(
        ad, p0=(-1.68, 0.34, 0.284), p1=(1.68, 0.34, 0.284),
        width=0.058, thick=0.008, pitch=0.18, rivet_r=0.006, up=(0.0, 0.0, 1.0),
        strip_mat="frame", groove_mat="dark", rivet_mat="brass",
    )
    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


def build_armor_notch_rib_3m(b: ShipKitBuilder) -> None:
    """4. Stepped overlapping bevel armor collar revealing dark mechanical rib internals & damper struts."""
    ob = _oct_ring(1.50, 0.55, 0.18)
    b.extrude_poly(ob, 0.026, axis="Z", center=(0.0, 0.0, 0.013), mat="sc_ext_recess_iron", bucket="plate")

    # Exposed dark internal hull ribs running transversely across the notched cutaway
    for xi in range(-4, 5):
        b.chamfer_box((xi * 0.26, 0.0, 0.095), (0.065, 0.88, 0.135), cut=0.016, mat="sc_ext_truss_steel", bucket="mech")
    # Twin longitudinal torque tubes & chrome damper linkages tucked between ribs
    b.tube((-1.26, -0.16, 0.110), (1.26, -0.16, 0.110), 0.026, "sc_ext_titanium_machined", segs=16, bucket="smooth")
    _sc_hydraulic_piston(b, (-0.90, 0.14, 0.115), (-0.15, 0.14, 0.115), barrel_r=0.032)
    _sc_hydraulic_piston(b, (0.90, 0.14, 0.115), (0.15, 0.14, 0.115), barrel_r=0.032)

    # Asymmetric stepped overlapping upper armor collars (notched C-brackets leaving center mechanics visible!)
    left_plate = [(-1.50, -0.42), (-0.42, -0.42), (-0.24, -0.22), (-0.82, -0.22), (-0.98, 0.22), (-0.28, 0.22), (-0.46, 0.48), (-1.42, 0.48), (-1.50, 0.34)]
    right_plate = [(1.50, -0.42), (0.42, -0.42), (0.24, -0.22), (0.82, -0.22), (0.98, 0.22), (0.28, 0.22), (0.46, 0.48), (1.42, 0.48), (1.50, 0.34)]
    b.extrude_poly(left_plate, 0.17, axis="Z", center=(0.0, 0.0, 0.105), mat="sc_ext_armor_dark", bucket="plate")
    b.extrude_poly(right_plate, 0.17, axis="Z", center=(0.0, 0.0, 0.105), mat="sc_ext_armor_dark", bucket="plate")

    # Second higher stepped composite armor tier on outer wings
    b.chamfer_box((-1.14, 0.0, 0.222), (0.58, 0.84, 0.065), cut=0.09, mat="sc_ext_armor_light", bucket="plate")
    b.chamfer_box((1.14, 0.0, 0.222), (0.58, 0.84, 0.065), cut=0.09, mat="sc_ext_armor_light", bucket="plate")

    # Fore & aft perimeter bevel cheeks
    for sy in (-0.46, 0.46):
        b.chamfer_box((0.0, sy, 0.105), (2.40, 0.16, 0.17), cut=0.04, mat="sc_ext_armor_slate", bucket="plate")
        _bolt_row(b, (-1.05, sy, 0.192), (1.05, sy, 0.192), 6, r=0.013)

    # Wave 5B Tier-3 hull detail: stepped reactive armor tiles, telescoping damper pistons, gussets & riveted seams
    ad = _sc_ad(b)
    for sx in (-1.14, 1.14):
        t3.add_ballistic_reactive_armor_tile(
            ad, center=(sx, 0.0, 0.252), width=0.46, height=0.58, thick=0.036,
            rot=(math.pi * 0.5, 0.0, 0.0), tile_mat="hull", frame_mat="gunmetal", backing_mat="dark", bolt_mat="brass", stripe_mat="accent",
        )
    t3.add_telescoping_hydraulic_piston(
        ad, p0=(-0.78, -0.02, 0.155), p1=(0.78, -0.02, 0.155),
        barrel_r=0.028, extend_frac=0.44, stages=2, barrel_mat="frame", collar_mat="accent", rod_mat="chrome", seal_mat="rubber",
    )
    for sy in (-0.36, 0.36):
        t3.add_rivet_seam_strip(
            ad, p0=(-1.12, sy, 0.192), p1=(1.12, sy, 0.192),
            width=0.056, thick=0.008, pitch=0.18, rivet_r=0.006, up=(0.0, 0.0, 1.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        )
    for gx in (-0.52, 0.52):
        t3.add_gusset_bracket_rib(
            ad, center=(gx, -0.34, 0.035), length=0.15, height=0.13, thick=0.018,
            flange_w=0.046, lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="brass",
        )
    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


def build_service_bay_hatch_2m(b: ShipKitBuilder) -> None:
    """5. Flush hinged exterior armored maintenance panel w/ recessed latch pocket, hinges & frame seam."""
    # Outer low-profile chamfered mounting frame moat (flush Z=0..0.095m!)
    ob = _oct_ring(1.00, 0.70, 0.16)
    ot = _oct_ring(0.95, 0.65, 0.15)
    it = _oct_ring(0.84, 0.54, 0.12)
    b.extrude_poly(ob, 0.024, axis="Z", center=(0.0, 0.0, 0.012), mat="sc_ext_recess_iron", bucket="plate")
    _tapered_shroud_ring(b, ob, ot, it, 0.0, 0.095, mat="sc_ext_armor_dark")

    # Hinged armored door lid nested cleanly inside moat with crisp 2.5cm perimeter shadow gap
    lid_outer = _oct_ring(0.80, 0.50, 0.11)
    b.extrude_poly(lid_outer, 0.068, axis="Z", center=(0.0, 0.0, 0.068), mat="sc_ext_armor_light", bucket="plate")
    # Stepped center armor reinforcement panel + tactical blue edge stripe
    b.chamfer_box((-0.06, 0.0, 0.114), (1.12, 0.66, 0.028), cut=0.08, mat="sc_ext_armor_slate", bucket="plate")
    b.chamfer_box((-0.56, 0.0, 0.108), (0.12, 0.68, 0.018), cut=0.02, mat="sc_ext_armor_stripe_blue", bucket="fine")

    # 3 heavy external machined hinge knuckles along -X edge with chrome hinge pin
    for hy in (-0.30, 0.0, 0.30):
        b.chamfer_box((-0.82, hy, 0.095), (0.16, 0.11, 0.062), cut=0.018, mat="sc_ext_truss_steel", bucket="mech")
        b.cylinder((-0.82, hy, 0.118), 0.024, 0.125, "sc_ext_titanium_machined", segs=14, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        b.cylinder((-0.82, hy, 0.118), 0.013, 0.145, "sc_ext_chrome_piston", segs=12, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))

    # Deep recessed T-handle pull-latch pocket on +X side of hatch lid
    b.chamfer_box((0.60, 0.0, 0.092), (0.24, 0.30, 0.044), cut=0.03, mat="sc_ext_recess_iron", bucket="mech")
    b.box((0.60, 0.0, 0.106), (0.18, 0.24, 0.018), "sc_ext_blast_soot", bucket="fine")
    # Titanium pull-latch lever bar & twin side cam-lock studs
    b.tube((0.60, -0.09, 0.114), (0.60, 0.09, 0.114), 0.014, "sc_ext_titanium_machined", segs=12, bucket="smooth")
    b.box((0.55, 0.0, 0.114), (0.09, 0.042, 0.022), "sc_ext_titanium_machined", bucket="fine")
    for ly in (-0.34, 0.34):
        b.cylinder((0.66, ly, 0.106), 0.032, 0.022, "sc_ext_titanium_machined", segs=8, bucket="fine")
        b.box((0.66, ly, 0.118), (0.046, 0.010, 0.008), "sc_ext_recess_iron", bucket="fine")

    # Perimeter countersunk fasteners around outer frame & lid
    _bolt_row(b, (-0.74, -0.59, 0.096), (0.74, -0.59, 0.096), 6, r=0.011)
    _bolt_row(b, (-0.74, 0.59, 0.096), (0.74, 0.59, 0.096), 6, r=0.011)
    _bolt_row(b, (-0.52, -0.26, 0.129), (0.38, -0.26, 0.129), 4, r=0.009)
    _bolt_row(b, (-0.52, 0.26, 0.129), (0.38, 0.26, 0.129), 4, r=0.009)
    # Wave 5B Tier-3 hull detail: heavy armored knuckle hinges, flush compression latch, tie-downs, inspection plates & seams
    ad = _sc_ad(b)
    for hy in (-0.30, 0.30):
        t3.add_hinge_knuckle_pin(
            ad, center=(-0.82, hy, 0.102), length=0.20, leaf_w=0.078, leaf_t=0.012,
            knuckle_r=0.020, knuckles=5, rot=(math.pi * 0.5, 0.0, 0.0),
            mat="frame", pin_mat="chrome", dark_mat="dark",
        )
    t3.add_compression_latch_handle(
        ad, center=(0.56, 0.0, 0.112), width=0.22, height=0.28, depth=0.038,
        rot=(math.pi * 0.5, 0.0, -math.pi * 0.5), housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
    )
    for sx in (-0.36, 0.16):
        t3.add_recessed_hex_bolt_plate(
            ad, center=(sx, 0.0, 0.126), width=0.38, height=0.32, thick=0.014,
            cols=3, rows=2, bolt_r=0.008, plate_mat="frame", bolt_mat="brass", recess_mat="dark",
        )
    for sy in (-0.58, 0.58):
        t3.add_rivet_seam_strip(
            ad, p0=(-0.74, sy, 0.095), p1=(0.74, sy, 0.095),
            width=0.056, thick=0.008, pitch=0.16, rivet_r=0.006, up=(0.0, 0.0, 1.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        )
    for ty in (-0.38, 0.38):
        t3.add_tie_down_d_ring_recess(
            ad, center=(-0.54, ty, 0.106), size=0.16, depth=0.032, ring_r=0.044,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
        )
    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


def build_ventral_manifold_bay_3m(b: ShipKitBuilder) -> None:
    """6. Underslung utility conduit & refueling umbilical junction recessed pocket."""
    ob = _oct_ring(1.50, 0.62, 0.18)
    ot = _oct_ring(1.42, 0.54, 0.16)
    it = _oct_ring(1.26, 0.40, 0.12)
    b.extrude_poly(ob, 0.026, axis="Z", center=(0.0, 0.0, 0.013), mat="sc_ext_recess_iron", bucket="plate")
    _tapered_shroud_ring(b, ob, ot, it, 0.0, 0.24, mat="sc_ext_armor_dark")

    # Twin heavy circular refueling quick-disconnect sockets on left bay (-X)
    for rx, ry in ((-0.76, -0.14), (-0.76, 0.16)):
        b.ring((rx, ry, 0.09), 0.135, 0.088, 0.12, "sc_ext_truss_steel", segs=24, bucket="mech")
        b.ring((rx, ry, 0.155), 0.122, 0.092, 0.036, "sc_ext_titanium_machined", segs=24, bucket="fine")
        b.cylinder((rx, ry, 0.075), 0.065, 0.09, "sc_ext_pipe_copper", segs=18, bucket="smooth")
        b.cylinder((rx, ry, 0.135), 0.032, 0.055, "sc_ext_chrome_piston", segs=14, bucket="smooth")
        # 4 radial bayonet locking lugs
        for k in range(4):
            ang = k * math.pi * 0.5 + math.pi * 0.25
            b.box((rx + math.cos(ang) * 0.11, ry + math.sin(ang) * 0.11, 0.162), (0.032, 0.022, 0.026), "sc_ext_titanium_machined", bucket="fine", rot=(0.0, 0.0, ang))

    # Central pressure-distribution collector & shutoff lever
    b.chamfer_box((0.02, 0.0, 0.11), (0.48, 0.58, 0.15), cut=0.04, mat="sc_ext_armor_slate", bucket="mech")
    b.chamfer_box((0.02, 0.0, 0.195), (0.34, 0.36, 0.035), cut=0.03, mat="sc_ext_greeble_trim", bucket="fine")
    # Braided umbilical feed hoses looping from disconnects -> manifold -> aft bulkhead
    b.bezier_hose((-0.64, -0.14, 0.12), (-0.42, -0.28, 0.17), (-0.28, -0.24, 0.16), (-0.18, -0.14, 0.13), radius=0.026, mat="sc_ext_pipe_braid", clamp_mat="sc_ext_titanium_machined", ribbed=True)
    b.bezier_hose((-0.64, 0.16, 0.12), (-0.42, 0.28, 0.18), (-0.28, 0.22, 0.15), (-0.18, 0.14, 0.13), radius=0.024, mat="sc_ext_pipe_copper", clamp_mat="sc_ext_titanium_machined")

    # Aft junction conduits & protective tubular roll-bar guard rails on +X half
    for py, pr, pm in ((-0.20, 0.034, "sc_ext_pipe_braid"), (-0.05, 0.028, "sc_ext_titanium_machined"), (0.12, 0.030, "sc_ext_pipe_copper"), (0.24, 0.022, "sc_ext_truss_steel")):
        b.tube((0.24, py, 0.105), (1.24, py, 0.105), pr, pm, segs=16, bucket="smooth")
    for gx in (0.48, 0.94):
        b.chamfer_box((gx, 0.0, 0.225), (0.11, 0.84, 0.042), cut=0.02, mat="sc_ext_armor_light", bucket="mech")
        _bolt(b, (gx, -0.34, 0.248), r=0.011)
        _bolt(b, (gx, 0.34, 0.248), r=0.011)

    # Low-profile recessed inspection status slit
    b.box((0.02, -0.34, 0.192), (0.20, 0.024, 0.014), "sc_ext_emi_slit_amber", bucket="raw")
    # Wave 5B Tier-3 hull detail: machined refueling flanges, shutoff valve, braided umbilical loom, junction box & seams
    ad = _sc_ad(b)
    for rx, ry in ((-0.76, -0.14), (-0.76, 0.16)):
        t3.add_machined_anchor_flange(
            ad, center=(rx, ry, 0.032), outer_r=0.145, inner_r=0.092, height=0.052,
            bolt_count=8, gusset_count=4, mat="frame", gasket_mat="dark", bolt_mat="brass",
        )
    t3.add_rotary_handwheel_valve(
        ad, center=(0.02, 0.0, 0.165), radius=0.088, spokes=5, stem_h=0.085,
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome", nut_mat="brass",
    )
    t3.add_flanged_pipe_elbow_manifold(
        ad, center=(0.68, -0.12, 0.110), pipe_r=0.028, bend_r=0.085, angle_deg=90.0,
        bolt_count=6, rot=(math.pi * 0.5, 0.0, 0.0),
        pipe_mat="copper", flange_mat="frame", gasket_mat="dark", bolt_mat="brass",
    )
    t3.add_cable_gland_junction_box(
        ad, center=(0.72, 0.18, 0.145), width=0.22, height=0.18, depth=0.075,
        glands_bottom=3, glands_side=1, rot=(math.pi * 0.5, 0.0, 0.0),
        box_mat="frame", lid_mat="gunmetal", gasket_mat="dark", gland_mat="brass", led_mat="emi_amber",
    )
    for sy in (-0.47, 0.47):
        t3.add_rivet_seam_strip(
            ad, p0=(-1.22, sy, 0.240), p1=(1.22, sy, 0.240),
            width=0.056, thick=0.008, pitch=0.18, rivet_r=0.006, up=(0.0, 0.0, 1.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        )
    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


# ===========================================================================
# GROUP 2: LAYERED STEPPED ARMOR & SPINE OVERLAYS (6 PARTS)
# ===========================================================================

def build_stepped_glacis_plate_4m(b: ShipKitBuilder) -> None:
    """7. Compound-beveled multi-tiered overlapping composite armor slab w/ chamfer notches & tie-downs."""
    # Tier 1 base stepped armor slab (compound sloped sides via loft_sections!)
    p0 = [(-2.00, -0.82), (-1.70, -1.05), (1.72, -1.05), (2.00, -0.78), (2.00, 0.72), (1.68, 1.05), (-1.66, 1.05), (-2.00, 0.76)]
    p1 = [(-1.90, -0.74), (-1.62, -0.95), (1.64, -0.95), (1.90, -0.70), (1.90, 0.64), (1.60, 0.95), (-1.58, 0.95), (-1.90, 0.68)]
    b.loft_sections(
        [[(x, y, 0.0) for x, y in p0], [(x, y, 0.105) for x, y in p1]],
        mat="sc_ext_armor_dark", bucket="plate",
    )

    # Tier 2 asymmetric overlapping armor sub-plates with crisp expansion gaps between them!
    sub_a = [(-1.74, -0.82), (0.12, -0.82), (0.36, -0.58), (0.36, 0.78), (-1.50, 0.78), (-1.74, 0.54)]
    sub_b = [(0.44, -0.80), (1.58, -0.80), (1.78, -0.58), (1.78, 0.56), (1.54, 0.78), (0.44, 0.78)]
    b.extrude_poly(sub_a, 0.068, axis="Z", center=(0.0, 0.0, 0.138), mat="sc_ext_armor_light", bucket="plate")
    b.extrude_poly(sub_b, 0.068, axis="Z", center=(0.0, 0.0, 0.138), mat="sc_ext_armor_slate", bucket="plate")

    # Tier 3 raised central ballistic spine patch + muted steel-blue tactical accent bevel
    patch = [(-1.24, -0.44), (0.04, -0.44), (0.20, -0.26), (0.20, 0.36), (-1.08, 0.36), (-1.24, 0.18)]
    b.extrude_poly(patch, 0.046, axis="Z", center=(0.0, 0.0, 0.195), mat="sc_ext_armor_dark", bucket="plate")
    b.chamfer_box((1.12, -0.58, 0.182), (1.08, 0.16, 0.022), cut=0.03, mat="sc_ext_armor_stripe_blue", bucket="fine")

    # Bolted seam-bridging expansion straps linking sub-plates A and B
    for sy in (-0.34, 0.28):
        b.chamfer_box((0.40, sy, 0.182), (0.28, 0.15, 0.030), cut=0.025, mat="sc_ext_titanium_machined", bucket="fine")
        _bolt(b, (0.31, sy, 0.198), r=0.011)
        _bolt(b, (0.49, sy, 0.198), r=0.011)

    # 4 recessed zero-G tie-down ring pockets near slab corners
    for tx, ty in ((-1.46, -0.62), (-1.46, 0.56), (1.46, -0.62), (1.46, 0.56)):
        b.chamfer_box((tx, ty, 0.172), (0.20, 0.16, 0.022), cut=0.03, mat="sc_ext_recess_iron", bucket="fine")
        b.tube((tx - 0.065, ty, 0.184), (tx + 0.065, ty, 0.184), 0.012, "sc_ext_titanium_machined", segs=12, bucket="smooth")

    # Compact recessed breather louver cluster on aft plate
    b.chamfer_box((1.12, 0.18, 0.174), (0.72, 0.38, 0.024), cut=0.04, mat="sc_ext_recess_iron", bucket="fine")
    for li in range(7):
        b.box((0.84 + li * 0.092, 0.18, 0.184), (0.024, 0.30, 0.022), "sc_ext_truss_steel", bucket="fine", rot=(0.0, 0.42, 0.0))

    _bolt_row(b, (-1.08, -0.34, 0.220), (0.06, -0.34, 0.220), 6, r=0.011)
    _bolt_row(b, (-1.08, 0.26, 0.220), (0.06, 0.26, 0.220), 6, r=0.011)
    # Wave 5B Tier-3 hull detail: stepped ERA armor tiles, recessed louver bay, access latch, tie-downs & riveted seams
    ad = _sc_ad(b)
    for ex in (-0.86, -0.28):
        t3.add_ballistic_reactive_armor_tile(
            ad, center=(ex, -0.04, 0.214), width=0.46, height=0.44, thick=0.030,
            rot=(math.pi * 0.5, 0.0, 0.0), tile_mat="hull", frame_mat="gunmetal", backing_mat="dark", bolt_mat="brass", stripe_mat="accent",
        )
    t3.add_angled_louver_vent_grille(
        ad, center=(1.12, 0.18, 0.172), width=0.68, height=0.34, depth=0.042, blade_count=8, angle_deg=28.0,
        rot=(math.pi * 0.5, 0.0, 0.0), frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="brass",
    )
    t3.add_compression_latch_handle(
        ad, center=(0.82, -0.26, 0.176), width=0.18, height=0.22, depth=0.032,
        rot=(math.pi * 0.5, 0.0, 0.0), housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
    )
    for tx, ty in ((-1.46, -0.62), (-1.46, 0.56), (1.46, -0.62), (1.46, 0.56)):
        t3.add_tie_down_d_ring_recess(
            ad, center=(tx, ty, 0.174), size=0.20, depth=0.036, ring_r=0.056,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
        )
    for sy in (-0.76, 0.72):
        t3.add_rivet_seam_strip(
            ad, p0=(-1.42, sy, 0.174), p1=(1.42, sy, 0.174),
            width=0.060, thick=0.008, pitch=0.20, rivet_r=0.006, up=(0.0, 0.0, 1.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        )
    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


def build_chine_edge_rib_4m(b: ShipKitBuilder) -> None:
    """8. Sculpted knife-edge hull chine armor strake w/ recessed fastener seam & aero splitter."""
    # Compound multi-station aerodynamic chine loft (tapers sleekly fore & aft!)
    stations = [
        (-2.00, 0.22, 0.05),
        (-1.60, 0.40, 0.22),
        (-0.80, 0.42, 0.27),
        (0.80,  0.42, 0.27),
        (1.60,  0.38, 0.22),
        (2.00,  0.18, 0.04),
    ]
    secs = []
    for x, hy, hz in stations:
        secs.append([
            (x, -hy, 0.0),
            (x, -hy * 0.68, hz),
            (x,  hy * 0.28, hz * 0.96),
            (x,  hy * 0.82, hz * 0.48),
            (x,  hy, 0.0),
        ])
    b.loft_sections(secs, mat="sc_ext_armor_dark", bucket="plate")

    # Stepped overlapping upper wear-plate strakes with crisp expansion gaps
    for sx in (-1.02, 0.0, 1.02):
        b.chamfer_box((sx, -0.08, 0.268), (0.94, 0.36, 0.036), cut=0.05, mat="sc_ext_armor_light", bucket="plate")
    # Tactical steel-blue beveled leading facet rib along +Y flank
    b.chamfer_box((0.0, 0.22, 0.195), (3.10, 0.11, 0.055), cut=0.03, mat="sc_ext_armor_stripe_blue", bucket="mech", rot=(math.radians(26.0), 0.0, 0.0))

    # Recessed side fastener channel & exposed internal stiffener gussets along -Y edge
    b.box((0.0, -0.34, 0.11), (3.15, 0.075, 0.09), "sc_ext_recess_iron", bucket="mech")
    for xi in range(-4, 5):
        b.box((xi * 0.36, -0.35, 0.11), (0.042, 0.10, 0.115), "sc_ext_truss_steel", bucket="fine")
        _bolt(b, (xi * 0.36, -0.18, 0.288), r=0.012)
        _bolt(b, (xi * 0.36, 0.04, 0.288), r=0.012)

    # Wave 5B Tier-3 hull detail: riveted dorsal spine seam, recessed hex armor plates, heatsink fins & side gussets
    ad = _sc_ad(b)
    t3.add_rivet_seam_strip(
        ad, p0=(-1.48, -0.08, 0.286), p1=(1.48, -0.08, 0.286),
        width=0.062, thick=0.008, pitch=0.16, rivet_r=0.006, up=(0.0, 0.0, 1.0),
        strip_mat="frame", groove_mat="dark", rivet_mat="brass",
    )
    for sx in (-1.02, 0.0, 1.02):
        t3.add_recessed_hex_bolt_plate(
            ad, center=(sx, -0.08, 0.286), width=0.44, height=0.22, thick=0.014,
            cols=3, rows=2, bolt_r=0.007, plate_mat="frame", bolt_mat="brass", recess_mat="dark",
        )
    for hx in (-0.52, 0.52):
        t3.add_cooling_fin_heatsink_block(
            ad, center=(hx, -0.32, 0.115), width=0.40, depth=0.065, height=0.10, fin_count=10,
            rot=(0.0, 0.0, 0.0), fin_mat="frame", base_mat="dark", pipe_mat="copper", clamp_mat="brass",
        )
        t3.add_gusset_bracket_rib(
            ad, center=(hx, -0.24, 0.030), length=0.13, height=0.12, thick=0.018,
            flange_w=0.046, lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="brass",
        )

    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


def build_spine_fairing_ridge_4m(b: ShipKitBuilder) -> None:
    """9. Raised faceted aerospace dorsal spine housing w/ cooling slots & inspection hatches."""
    # Tapered hexagonal dorsal carapace loft (exact RSI Polaris upper superstructure ridge!)
    stations = [
        (-2.00, 0.42, 0.14),
        (-1.62, 0.58, 0.36),
        (-0.80, 0.60, 0.40),
        (0.95,  0.58, 0.40),
        (1.62,  0.50, 0.32),
        (2.00,  0.34, 0.10),
    ]
    secs = []
    for x, hy, hz in stations:
        secs.append([
            (x, -hy, 0.0),
            (x, -hy * 0.88, hz * 0.46),
            (x, -hy * 0.56, hz),
            (x,  hy * 0.56, hz),
            (x,  hy * 0.88, hz * 0.46),
            (x,  hy, 0.0),
        ])
    b.loft_sections(secs, mat="sc_ext_armor_dark", bucket="plate")

    # Stepped segmented dorsal carapace armor caps along the top spine
    for idx, sx in enumerate((-1.05, 0.0, 1.05)):
        m = "sc_ext_armor_light" if idx == 1 else "sc_ext_armor_slate"
        b.chamfer_box((sx, 0.0, 0.405), (0.94, 0.58, 0.048), cut=0.08, mat=m, bucket="plate")
        # Dual top recessed inspection hatch borders
        b.chamfer_box((sx, 0.0, 0.432), (0.58, 0.34, 0.018), cut=0.04, mat="sc_ext_greeble_trim", bucket="fine")

    # Flanking recessed mechanical cooling louver trenches on both port & starboard angled cheeks
    for sy in (-1.0, 1.0):
        ang = math.radians(-38.0 * sy)
        b.box((0.0, sy * 0.45, 0.255), (2.72, 0.08, 0.16), "sc_ext_recess_iron", bucket="mech", rot=(ang, 0.0, 0.0))
        for i in range(16):
            lx = -1.24 + i * 0.165
            b.box((lx, sy * 0.47, 0.262), (0.032, 0.075, 0.145), "sc_ext_truss_steel", bucket="fine", rot=(ang, 0.32, 0.0))
        # Subtle muted steel-blue edge trim stripe below vents
        b.box((0.0, sy * 0.54, 0.105), (2.96, 0.055, 0.068), "sc_ext_armor_stripe_blue", bucket="fine", rot=(math.radians(-14.0 * sy), 0.0, 0.0))

    # Aft armored thermal vent grille & tiny recessed amber beacon slit on trailing bevel
    b.chamfer_box((-1.78, 0.0, 0.24), (0.28, 0.54, 0.14), cut=0.04, mat="sc_ext_blast_soot", bucket="mech", rot=(0.0, math.radians(-34.0), 0.0))
    for k in range(4):
        b.box((-1.80, -0.18 + k * 0.12, 0.25), (0.24, 0.022, 0.10), "sc_ext_titanium_machined", bucket="fine", rot=(0.0, math.radians(-34.0), 0.0))
    b.box((1.58, 0.0, 0.345), (0.04, 0.26, 0.018), "sc_ext_emi_slit_amber", bucket="raw")

    # Wave 5B Tier-3 hull detail: riveted structural spine ribs, hinged access hatches, latches, radiator louvers & heatsinks
    ad = _sc_ad(b)
    for sy in (-0.24, 0.24):
        t3.add_rivet_seam_strip(
            ad, p0=(-1.48, sy, 0.430), p1=(1.48, sy, 0.430),
            width=0.056, thick=0.008, pitch=0.16, rivet_r=0.006, up=(0.0, 0.0, 1.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        )
    for sx in (-1.05, 0.0, 1.05):
        t3.add_recessed_hex_bolt_plate(
            ad, center=(sx, 0.0, 0.432), width=0.52, height=0.28, thick=0.014,
            cols=3, rows=2, bolt_r=0.008, plate_mat="frame", bolt_mat="brass", recess_mat="dark",
        )
    t3.add_compression_latch_handle(
        ad, center=(0.46, 0.0, 0.430), width=0.16, height=0.20, depth=0.032,
        rot=(math.pi * 0.5, 0.0, 0.0), housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
    )
    t3.add_hinge_knuckle_pin(
        ad, center=(-0.46, 0.0, 0.430), length=0.22, leaf_w=0.068, leaf_t=0.012,
        knuckle_r=0.016, knuckles=5, rot=(math.pi * 0.5, 0.0, 0.0),
        mat="frame", pin_mat="chrome", dark_mat="dark",
    )
    for sy in (-1.0, 1.0):
        ang = math.radians(-38.0 * sy)
        for lx in (-0.75, 0.75):
            t3.add_angled_louver_vent_grille(
                ad, center=(lx, sy * 0.44, 0.255), width=0.72, height=0.15, depth=0.052,
                blade_count=6, angle_deg=26.0, rot=(ang, 0.0, 0.0 if sy < 0 else math.pi),
                frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="brass",
            )
        t3.add_cooling_fin_heatsink_block(
            ad, center=(0.0, sy * 0.44, 0.255), width=0.64, depth=0.060, height=0.14,
            fin_count=12, rot=(ang, 0.0, 0.0 if sy < 0 else math.pi),
            fin_mat="frame", base_mat="dark", pipe_mat="copper", clamp_mat="brass",
        )

    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


def build_intake_louver_cheek_3m(b: ShipKitBuilder) -> None:
    """10. Low-profile flush boundary-layer supersonic intake grille & splitter louver bank."""
    # Flush dark intake floor & swept aerodynamic cowl shell (opening faces +X forward!)
    ob = _oct_ring(1.50, 0.55, 0.16)
    b.extrude_poly(ob, 0.024, axis="Z", center=(0.0, 0.0, 0.012), mat="sc_ext_blast_soot", bucket="plate")

    # Swept supersonic hood (tallest at +X intake lip, tapering cleanly back into hull at -X!)
    stations = [
        (-1.50, 0.44, 0.04),
        (-1.10, 0.54, 0.22),
        (0.10,  0.55, 0.32),
        (1.25,  0.54, 0.34),
        (1.48,  0.50, 0.31),
    ]
    secs = []
    for x, hy, hz in stations:
        secs.append([
            (x, -hy, 0.0),
            (x, -hy * 0.90, hz * 0.62),
            (x, -hy * 0.72, hz),
            (x,  hy * 0.72, hz),
            (x,  hy * 0.90, hz * 0.62),
            (x,  hy, 0.0),
        ])
    # Hollow open front mouth by capping rear only and carving recessed dark intake throat box
    b.loft_sections(secs[:-1], mat="sc_ext_armor_dark", bucket="plate", cap_start=True, cap_end=False)
    # Sharp forward intake lip shroud (hollow ring at +X mouth!)
    o_mouth = _oct_ring(0.54, 0.17, 0.08)
    i_mouth = _oct_ring(0.45, 0.12, 0.05)
    b.hollow_frame_extrude(o_mouth, i_mouth, 0.36, axis="X", center=(1.32, 0.0, 0.175), mat="sc_ext_armor_light", bucket="plate")
    b.box((1.06, 0.0, 0.16), (0.34, 0.88, 0.24), "sc_ext_blast_soot", bucket="plate")

    # Central supersonic boundary-layer splitter vane + 11 angled titanium intake louvers!
    b.chamfer_box((1.24, 0.0, 0.175), (0.44, 0.048, 0.25), cut=0.012, mat="sc_ext_titanium_machined", bucket="mech")
    for side in (-1.0, 1.0):
        for i in range(5):
            lz = 0.068 + i * 0.052
            b.box((1.28, side * 0.23, lz), (0.28, 0.38, 0.014), "sc_ext_truss_steel", bucket="fine", rot=(0.0, math.radians(-16.0), 0.0))

    # Top bypass bleed louver bay & tactical blue accent stripe on hood roof
    b.chamfer_box((-0.18, 0.0, 0.312), (1.18, 0.62, 0.036), cut=0.07, mat="sc_ext_recess_iron", bucket="mech")
    for i in range(9):
        b.box((-0.66 + i * 0.12, 0.0, 0.326), (0.026, 0.52, 0.028), "sc_ext_truss_steel", bucket="fine", rot=(0.0, 0.45, 0.0))
    for sy in (-0.42, 0.42):
        b.chamfer_box((0.42, sy, 0.295), (1.35, 0.08, 0.022), cut=0.018, mat="sc_ext_armor_stripe_blue", bucket="fine")

    # Wave 5B Tier-3 hull detail: recessed top radiator louver banks, copper heatsink blocks, inspection hatch, gussets & seams
    ad = _sc_ad(b)
    for lx in (-0.46, 0.14):
        t3.add_angled_louver_vent_grille(
            ad, center=(lx, 0.0, 0.320), width=0.56, height=0.52, depth=0.044,
            blade_count=8, angle_deg=30.0, rot=(math.pi * 0.5, 0.0, 0.0),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="brass",
        )
    for sy in (-0.34, 0.34):
        t3.add_rivet_seam_strip(
            ad, p0=(-0.95, sy, 0.312), p1=(1.15, sy, 0.312),
            width=0.056, thick=0.008, pitch=0.16, rivet_r=0.006, up=(0.0, 0.0, 1.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        )
        t3.add_cooling_fin_heatsink_block(
            ad, center=(0.68, sy * 1.38, 0.165), width=0.62, depth=0.055, height=0.16,
            fin_count=12, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi),
            fin_mat="frame", base_mat="dark", pipe_mat="copper", clamp_mat="brass",
        )
        t3.add_gusset_bracket_rib(
            ad, center=(-0.72, sy * 1.25, 0.035), length=0.14, height=0.16, thick=0.018,
            flange_w=0.048, lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5 if sy < 0 else math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="brass",
        )
    t3.add_recessed_hex_bolt_plate(
        ad, center=(0.74, 0.0, 0.326), width=0.46, height=0.38, thick=0.014,
        cols=3, rows=2, bolt_r=0.008, plate_mat="frame", bolt_mat="brass", recess_mat="dark",
    )
    t3.add_compression_latch_handle(
        ad, center=(-0.92, 0.0, 0.255), width=0.16, height=0.22, depth=0.032,
        rot=(math.pi * 0.5, 0.0, 0.0), housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
    )

    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


def build_wing_flap_actuator_2m(b: ShipKitBuilder) -> None:
    """11. Sculpted wing-root aerodynamic actuator fairing & chrome hydraulic linkage blister."""
    # Flush tapered mounting sole plate
    sole = _oct_ring(1.00, 0.34, 0.12)
    b.extrude_poly(sole, 0.022, axis="Z", center=(0.0, 0.0, 0.011), mat="sc_ext_armor_dark", bucket="plate")

    # Sleek faceted forward canoe fairing (aero teardrop via loft_sections, open aft mechanical bay!)
    stations = [
        (1.00,  0.10, 0.04),
        (0.76,  0.26, 0.22),
        (0.32,  0.32, 0.30),
        (-0.22, 0.30, 0.29),
    ]
    secs = []
    for x, hy, hz in stations:
        secs.append([
            (x, -hy, 0.0),
            (x, -hy * 0.86, hz * 0.65),
            (x, -hy * 0.48, hz),
            (x,  hy * 0.48, hz),
            (x,  hy * 0.86, hz * 0.65),
            (x,  hy, 0.0),
        ])
    b.loft_sections(secs, mat="sc_ext_armor_light", bucket="plate")

    # Aft exposed mechanical actuator cradle (-0.22 to -0.96)
    b.chamfer_box((-0.58, 0.0, 0.055), (0.76, 0.54, 0.065), cut=0.06, mat="sc_ext_recess_iron", bucket="mech")
    # Heavy machined clevis hinge yokes & twin gleaming chrome hydraulic pistons!
    for sy in (-0.13, 0.13):
        _sc_clevis_yoke(b, (-0.86, sy, 0.10), width=0.14, depth=0.13, pin_r=0.022, mat="sc_ext_truss_steel")
        _sc_hydraulic_piston(b, (-0.18, sy, 0.18), (-0.86, sy, 0.195), barrel_r=0.036, barrel_frac=0.52)
    # Braided hydraulic pressure lines curving into the fairing bulkhead
    for sy in (-0.21, 0.21):
        b.bezier_hose((-0.20, sy, 0.12), (-0.36, sy * 1.15, 0.18), (-0.54, sy * 1.05, 0.14), (-0.68, sy * 0.72, 0.09), radius=0.014, mat="sc_ext_pipe_braid", clamp_mat="sc_ext_titanium_machined", n_clamps=1)

    # Top inspection plate + fasteners on canoe fairing
    b.chamfer_box((0.22, 0.0, 0.305), (0.64, 0.28, 0.022), cut=0.04, mat="sc_ext_armor_dark", bucket="fine")
    _bolt_row(b, (-0.04, -0.10, 0.318), (0.48, -0.10, 0.318), 4, r=0.009)
    _bolt_row(b, (-0.04, 0.10, 0.318), (0.48, 0.10, 0.318), 4, r=0.009)
    # Wave 5B Tier-3 hull detail: telescoping hydraulic actuator, braided looms, manifold elbow, inspection hatch & rivet seams
    ad = _sc_ad(b)
    t3.add_telescoping_hydraulic_piston(
        ad, p0=(-0.18, 0.0, 0.155), p1=(-0.86, 0.0, 0.165),
        barrel_r=0.032, extend_frac=0.46, stages=2, barrel_mat="frame", collar_mat="accent", rod_mat="chrome", seal_mat="rubber",
    )
    t3.add_braided_hose_loom(
        ad, p0=(-0.22, -0.18, 0.12), p1=(-0.42, -0.24, 0.18), p2=(-0.64, -0.22, 0.15), p3=(-0.80, -0.14, 0.10),
        radius=0.014, strands=2, segs=14, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="frame", clamp_mat="chrome", accent_mat="brass",
    )
    t3.add_flanged_pipe_elbow_manifold(
        ad, center=(-0.46, 0.18, 0.10), pipe_r=0.024, bend_r=0.072, angle_deg=90.0,
        bolt_count=6, rot=(math.pi * 0.5, 0.0, 0.0),
        pipe_mat="copper", flange_mat="frame", gasket_mat="dark", bolt_mat="brass",
    )
    t3.add_recessed_hex_bolt_plate(
        ad, center=(0.22, 0.0, 0.316), width=0.52, height=0.22, thick=0.014,
        cols=3, rows=2, bolt_r=0.007, plate_mat="frame", bolt_mat="brass", recess_mat="dark",
    )
    for sy in (-0.16, 0.16):
        t3.add_rivet_seam_strip(
            ad, p0=(-0.16, sy, 0.302), p1=(0.68, sy, 0.255),
            width=0.046, thick=0.007, pitch=0.14, rivet_r=0.005, up=(0.0, 0.0, 1.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        )
    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


def build_hull_bumper_strake_3m(b: ShipKitBuilder) -> None:
    """12. Reinforced structural rub-rail & docking bumper rib w/ bevel cutouts & skid shoes."""
    # Continuous heavy beveled mounting base flange
    base = _oct_ring(1.50, 0.31, 0.11)
    b.extrude_poly(base, 0.045, axis="Z", center=(0.0, 0.0, 0.0225), mat="sc_ext_armor_dark", bucket="plate")

    # 4 segmented impact-absorber armor blocks separated by recessed shear notches
    for sx in (-1.05, -0.35, 0.35, 1.05):
        p0 = _oct_ring(0.31, 0.26, 0.07)
        p1 = _oct_ring(0.27, 0.20, 0.06)
        b.loft_sections(
            [[(sx + x, y, 0.040) for x, y in p0], [(sx + x, y, 0.225) for x, y in p1]],
            mat="sc_ext_armor_slate", bucket="plate",
        )
        # Bare machined titanium rub-shoe cap on top of each shock bumper
        b.chamfer_box((sx, 0.0, 0.240), (0.44, 0.28, 0.032), cut=0.04, mat="sc_ext_titanium_machined", bucket="mech")
        # Dual vertical recessed shock-absorber groove ribs
        b.box((sx, 0.0, 0.257), (0.34, 0.04, 0.012), "sc_ext_recess_iron", bucket="fine")
        for sy in (-0.25, 0.25):
            _bolt(b, (sx - 0.14, sy, 0.048), r=0.013)
            _bolt(b, (sx + 0.14, sy, 0.048), r=0.013)

    # Exposed structural spine tie-bar running continuously through the shear gaps
    b.box((0.0, 0.0, 0.125), (2.78, 0.22, 0.095), "sc_ext_truss_steel", bucket="mech")
    for gx in (-0.70, 0.0, 0.70):
        b.cylinder((gx, 0.0, 0.145), 0.036, 0.34, "sc_ext_chrome_piston", segs=14, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))

    # Wave 5B Tier-3 hull detail: ERA reactive armor bumper caps, structural shear gussets, bolt plates & riveted flange seams
    ad = _sc_ad(b)
    for sx in (-1.05, -0.35, 0.35, 1.05):
        t3.add_ballistic_reactive_armor_tile(
            ad, center=(sx, 0.0, 0.252), width=0.40, height=0.26, thick=0.026,
            rot=(math.pi * 0.5, 0.0, 0.0), tile_mat="hull", frame_mat="gunmetal", backing_mat="dark", bolt_mat="brass", stripe_mat="accent",
        )
    for sy in (-0.26, 0.26):
        t3.add_rivet_seam_strip(
            ad, p0=(-1.32, sy, 0.046), p1=(1.32, sy, 0.046),
            width=0.052, thick=0.007, pitch=0.16, rivet_r=0.005, up=(0.0, 0.0, 1.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        )
    for gx in (-0.70, 0.0, 0.70):
        t3.add_gusset_bracket_rib(
            ad, center=(gx, -0.22, 0.045), length=0.13, height=0.12, thick=0.018,
            flange_w=0.044, lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="brass",
        )

    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


# ===========================================================================
# GROUP 3: TACTICAL MICRO-THRUSTERS, SENSORS, AERIALS & JEWEL SLIT LIGHTS (12)
# ===========================================================================

def build_rcs_quad_cluster_1m(b: ShipKitBuilder) -> None:
    """13. Flush recessed 4-nozzle reaction-control thruster pocket w/ scorched blast collars."""
    ob = _oct_ring(0.52, 0.52, 0.15)
    ot = _oct_ring(0.47, 0.47, 0.14)
    it = _oct_ring(0.37, 0.37, 0.10)
    b.extrude_poly(ob, 0.024, axis="Z", center=(0.0, 0.0, 0.012), mat="sc_ext_blast_soot", bucket="plate")
    _tapered_shroud_ring(b, ob, ot, it, 0.0, 0.19, mat="sc_ext_armor_dark")

    # Cross blast-deflector vanes & central pressurized propellant manifold hub
    b.box((0.0, 0.0, 0.085), (0.72, 0.048, 0.12), "sc_ext_truss_steel", bucket="mech")
    b.box((0.0, 0.0, 0.085), (0.048, 0.72, 0.12), "sc_ext_truss_steel", bucket="mech")
    b.cylinder((0.0, 0.0, 0.105), 0.095, 0.11, "sc_ext_titanium_machined", segs=16, bucket="mech")
    b.cylinder((0.0, 0.0, 0.168), 0.052, 0.025, "sc_ext_armor_stripe_blue", segs=8, bucket="fine")

    # 4 canted precision lathed RCS thruster bells nestled in the 4 quadrants!
    c = 0.175
    tilt = math.radians(16.0)
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        _rcs_nozzle(b, (sx * c, sy * c, 0.105), (sy * tilt, -sx * tilt, 0.0), scale=0.92)

    # Perimeter titanium bolts on octagonal armor collar
    for k in range(8):
        ang = k * math.pi * 0.25 + math.pi * 0.125
        _bolt(b, (math.cos(ang) * 0.43, math.sin(ang) * 0.43, 0.192), r=0.012)
    # Wave 5B Tier-3 RCS detail: central propellant flange, 4 braided feed looms, thermal heatsink fins & riveted collar seams
    ad = _sc_ad(b)
    t3.add_machined_anchor_flange(
        ad, center=(0.0, 0.0, 0.145), outer_r=0.115, inner_r=0.055, height=0.044,
        bolt_count=8, gusset_count=4, mat="frame", gasket_mat="dark", bolt_mat="brass",
    )
    for sx, sy in ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)):
        t3.add_braided_hose_loom(
            ad,
            p0=(sx * 0.055, sy * 0.055, 0.135),
            p1=(sx * 0.11, sy * 0.04, 0.125),
            p2=(sx * 0.15, sy * 0.10, 0.112),
            p3=(sx * 0.175, sy * 0.175, 0.095),
            radius=0.011, strands=2, segs=12, ring_segs=8, n_clamps=1,
            hose_mat="rubber", braid_mat="copper", clamp_mat="chrome", accent_mat="brass",
        )
    for sy in (-0.42, 0.42):
        t3.add_rivet_seam_strip(
            ad, p0=(-0.28, sy, 0.190), p1=(0.28, sy, 0.190),
            width=0.046, thick=0.007, pitch=0.095, rivet_r=0.005, up=(0.0, 0.0, 1.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        )
    for sx in (-0.42, 0.42):
        t3.add_rivet_seam_strip(
            ad, p0=(sx, -0.28, 0.190), p1=(sx, 0.28, 0.190),
            width=0.046, thick=0.007, pitch=0.095, rivet_r=0.005, up=(0.0, 0.0, 1.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        )
    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


def build_rcs_linear_bank_2m(b: ShipKitBuilder) -> None:
    """14. Flush twin-axis wingtip/prow vernier thruster strip (6 inline precision nozzles)."""
    ob = _oct_ring(1.00, 0.32, 0.11)
    ot = _oct_ring(0.94, 0.27, 0.10)
    it = _oct_ring(0.84, 0.18, 0.07)
    b.extrude_poly(ob, 0.022, axis="Z", center=(0.0, 0.0, 0.011), mat="sc_ext_blast_soot", bucket="plate")
    _tapered_shroud_ring(b, ob, ot, it, 0.0, 0.165, mat="sc_ext_armor_dark")

    # 3 paired canted vernier nozzles separated by armored heat-shield dividers
    for ix, sx in enumerate((-0.56, 0.0, 0.56)):
        _rcs_nozzle(b, (sx, -0.075, 0.095), (math.radians(-18.0), 0.0, 0.0), scale=0.66)
        _rcs_nozzle(b, (sx,  0.075, 0.095), (math.radians(18.0), 0.0, 0.0), scale=0.66)
        if ix < 2:
            b.chamfer_box((sx + 0.28, 0.0, 0.145), (0.095, 0.46, 0.068), cut=0.016, mat="sc_ext_armor_light", bucket="mech")

    # Small recessed amber RCS telemetry slit + tactical accent edge
    b.box((0.88, 0.0, 0.168), (0.032, 0.14, 0.012), "sc_ext_emi_slit_amber", bucket="raw")
    _bolt_row(b, (-0.78, -0.225, 0.167), (0.78, -0.225, 0.167), 6, r=0.010)
    _bolt_row(b, (-0.78, 0.225, 0.167), (0.78, 0.225, 0.167), 6, r=0.010)
    # Wave 5B Tier-3 vernier detail: flanged propellant manifolds, heatsink dividers, riveted collar seams & bolt plates
    ad = _sc_ad(b)
    for sy in (-0.225, 0.225):
        t3.add_rivet_seam_strip(
            ad, p0=(-0.78, sy, 0.165), p1=(0.78, sy, 0.165),
            width=0.046, thick=0.007, pitch=0.14, rivet_r=0.005, up=(0.0, 0.0, 1.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        )
    for dx in (-0.28, 0.28):
        t3.add_cooling_fin_heatsink_block(
            ad, center=(dx, 0.0, 0.166), width=0.08, depth=0.032, height=0.34, fin_count=8,
            rot=(math.pi * 0.5, 0.0, 0.0), fin_mat="frame", base_mat="dark", pipe_mat="copper", clamp_mat="brass",
        )
    for sx in (-0.78, 0.78):
        t3.add_recessed_hex_bolt_plate(
            ad, center=(sx, 0.0, 0.164), width=0.12, height=0.26, thick=0.012,
            cols=2, rows=2, bolt_r=0.006, plate_mat="frame", bolt_mat="brass", recess_mat="dark",
        )
    t3.add_flanged_pipe_elbow_manifold(
        ad, center=(-0.28, -0.14, 0.078), pipe_r=0.020, bend_r=0.056, angle_deg=90.0,
        bolt_count=6, rot=(math.pi * 0.5, 0.0, 0.0),
        pipe_mat="copper", flange_mat="frame", gasket_mat="dark", bolt_mat="brass",
    )
    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


def build_comms_needle_array_3m(b: ShipKitBuilder) -> None:
    """15. Thin angled forward aerospace comms needles & ECM pitot probes (iconic RSI Polaris wings!)."""
    # Sleek swept armored root blister (sits cleanly at -X = -1.45..-0.40, needles project forward to +1.55!)
    stations = [
        (-1.45, 0.16, 0.04),
        (-1.20, 0.30, 0.24),
        (-0.62, 0.33, 0.30),
        (-0.34, 0.26, 0.24),
        (-0.18, 0.16, 0.14),
    ]
    secs = []
    for x, hy, hz in stations:
        secs.append([
            (x, -hy, 0.0),
            (x, -hy * 0.85, hz * 0.65),
            (x, -hy * 0.45, hz),
            (x,  hy * 0.45, hz),
            (x,  hy * 0.85, hz * 0.65),
            (x,  hy, 0.0),
        ])
    b.loft_sections(secs, mat="sc_ext_armor_dark", bucket="plate")
    b.chamfer_box((-0.82, 0.0, 0.292), (0.62, 0.28, 0.032), cut=0.04, mat="sc_ext_armor_light", bucket="plate")
    b.chamfer_box((-0.72, 0.24, 0.18), (0.58, 0.06, 0.048), cut=0.012, mat="sc_ext_armor_stripe_blue", bucket="fine")

    # Primary 1.85 m razor-thin tapered aerospace comms needle projecting forward (+X)
    b.cylinder((-0.24, 0.0, 0.18), 0.056, 0.20, "sc_ext_truss_steel", segs=16, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.tube((-0.16, 0.0, 0.18), (1.55, 0.0, 0.18), 0.026, "sc_ext_titanium_machined", segs=16, bucket="smooth", r1=0.0045)
    # Machined dipole ring collars & subtle cross-sensor fins along the primary needle
    for rx, rr in ((0.16, 0.034), (0.58, 0.026), (1.02, 0.019)):
        b.cylinder((rx, 0.0, 0.18), rr, 0.032, "sc_ext_truss_steel", segs=14, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    b.box((0.58, 0.0, 0.18), (0.14, 0.22, 0.008), "sc_ext_titanium_machined", bucket="fine")
    b.box((0.58, 0.0, 0.18), (0.14, 0.008, 0.18), "sc_ext_titanium_machined", bucket="fine")

    # Twin staggered flanking ECM pitot needles
    for sy, tip_x, z_off in ((-0.16, 1.05, 0.135), (0.16, 0.82, 0.215)):
        b.cylinder((-0.34, sy, z_off), 0.032, 0.14, "sc_ext_truss_steel", segs=12, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        b.tube((-0.28, sy, z_off), (tip_x, sy, z_off), 0.015, "sc_ext_titanium_machined", segs=12, bucket="smooth", r1=0.0035)

    # Swept dorsal ECM blade fin atop housing
    fin_pts = [(-1.05, 0.28), (-0.64, 0.28), (-0.86, 0.52), (-1.12, 0.52)]
    b.extrude_poly(fin_pts, 0.026, axis="Y", center=(0.0, 0.0, 0.0), mat="sc_ext_truss_steel", bucket="fine")
    # Tiny red anti-collision tip jewel on primary comms needle
    b.sphere((1.55, 0.0, 0.18), 0.011, "sc_ext_emi_nav_red", u_segs=12, v_segs=10, bucket="raw")
    # Wave 5B Tier-3 ECM blister detail: waveguide emitter collar, heatsinks, junction box, bolt plates, gussets & seams
    ad = _sc_ad(b)
    t3.add_holo_projector_emitter_lens(
        ad, center=(-0.22, 0.0, 0.18), radius=0.072, height=0.058, rot=(0.0, math.pi * 0.5, 0.0),
        housing_mat="frame", baffle_mat="dark", ring_mat="brass", emitter_mat="emi_amber",
    )
    t3.add_recessed_hex_bolt_plate(
        ad, center=(-0.78, 0.0, 0.305), width=0.52, height=0.22, thick=0.014,
        cols=3, rows=2, bolt_r=0.007, plate_mat="frame", bolt_mat="brass", recess_mat="dark",
    )
    t3.add_cable_gland_junction_box(
        ad, center=(-1.04, 0.0, 0.265), width=0.20, height=0.16, depth=0.065,
        glands_bottom=3, glands_side=1, rot=(math.pi * 0.5, 0.0, 0.0),
        box_mat="frame", lid_mat="gunmetal", gasket_mat="dark", gland_mat="brass", led_mat="emi_amber",
    )
    for sy in (-1.0, 1.0):
        t3.add_cooling_fin_heatsink_block(
            ad, center=(-0.72, sy * 0.27, 0.155), width=0.52, depth=0.052, height=0.14,
            fin_count=12, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi),
            fin_mat="frame", base_mat="dark", pipe_mat="copper", clamp_mat="brass",
        )
        t3.add_rivet_seam_strip(
            ad, p0=(-1.22, sy * 0.16, 0.275), p1=(-0.44, sy * 0.14, 0.275),
            width=0.044, thick=0.007, pitch=0.12, rivet_r=0.005, up=(0.0, 0.0, 1.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        )
        t3.add_gusset_bracket_rib(
            ad, center=(-0.92, sy * 0.04, 0.295), length=0.12, height=0.16, thick=0.014,
            flange_w=0.040, lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5 if sy > 0 else -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="brass",
        )
    t3.add_braided_hose_loom(
        ad, p0=(-1.12, -0.22, 0.12), p1=(-0.96, -0.28, 0.18), p2=(-0.62, -0.28, 0.16), p3=(-0.42, -0.20, 0.12),
        radius=0.012, strands=2, segs=14, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="copper", clamp_mat="chrome", accent_mat="brass",
    )
    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


def build_phased_radar_plate_2m(b: ShipKitBuilder) -> None:
    """16. Angled faceted low-profile conformal AESA phased-array radar tile."""
    # Flush beveled octagonal stealth housing rising slightly higher on aft edge (canted forward!)
    ob = _oct_ring(1.00, 0.65, 0.18)
    ot = _oct_ring(0.92, 0.57, 0.16)
    sec0 = [(x, y, 0.0) for x, y in ob]
    sec1 = [(x, y, 0.145 + (0.92 - x) * 0.042) for x, y in ot]
    b.loft_sections([sec0, sec1], mat="sc_ext_armor_dark", bucket="plate")

    # Canted recessed matte dielectric carbon-weave AESA array face (tilted slightly forward +X)
    tilt_y = math.radians(2.4)
    b.push_tr((0.0, 0.0, 0.185), (0.0, tilt_y, 0.0))
    b.chamfer_box((0.0, 0.0, 0.0), (1.56, 0.96, 0.032), cut=0.14, mat="sc_ext_radar_dielectric", bucket="plate")
    # Subdivided metallic calibration grid ribs & transceiver quad tiles across AESA face
    for gx in (-0.36, 0.0, 0.36):
        b.box((gx, 0.0, 0.018), (0.026, 0.88, 0.012), "sc_ext_titanium_machined", bucket="fine")
    for gy in (-0.22, 0.22):
        b.box((0.0, gy, 0.018), (1.42, 0.024, 0.012), "sc_ext_titanium_machined", bucket="fine")
    # Tactical muted steel-blue perimeter trim bezel strips
    for sy in (-0.49, 0.49):
        b.chamfer_box((0.0, sy, 0.008), (1.24, 0.068, 0.022), cut=0.015, mat="sc_ext_armor_stripe_blue", bucket="fine")
    # Precision corner alignment fasteners
    for fx in (-0.70, 0.70):
        for fy in (-0.42, 0.42):
            _bolt(b, (fx, fy, 0.018), r=0.013)
    b.pop_xform()

    # Aft waveguide cooling slots along taller rear bevel wall
    for ky in (-0.32, -0.16, 0.0, 0.16, 0.32):
        b.box((-0.94, ky, 0.115), (0.06, 0.095, 0.075), "sc_ext_blast_soot", bucket="fine")
    # Wave 5B Tier-3 AESA radar detail: T/R calibration bolt plates, radiator louver bank, heatsinks, junction box & seams
    ad = _sc_ad(b)
    for tx in (-0.54, 0.0, 0.54):
        for ty in (-0.28, 0.28):
            t3.add_recessed_hex_bolt_plate(
                ad, center=(tx, ty, 0.194 + (0.54 - tx) * 0.020), width=0.28, height=0.18, thick=0.012,
                cols=2, rows=2, bolt_r=0.006, rot=(0.0, tilt_y, 0.0),
                plate_mat="fabric", bolt_mat="brass", recess_mat="dark",
            )
    t3.add_angled_louver_vent_grille(
        ad, center=(-0.92, 0.0, 0.118), width=0.72, height=0.12, depth=0.048,
        blade_count=7, angle_deg=26.0, rot=(0.0, 0.0, -math.pi * 0.5),
        frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="brass",
    )
    for sy in (-1.0, 1.0):
        t3.add_cooling_fin_heatsink_block(
            ad, center=(-0.22, sy * 0.57, 0.095), width=0.78, depth=0.048, height=0.10,
            fin_count=14, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi),
            fin_mat="frame", base_mat="dark", pipe_mat="copper", clamp_mat="brass",
        )
        t3.add_rivet_seam_strip(
            ad, p0=(-0.74, sy * 0.51, 0.198), p1=(0.74, sy * 0.51, 0.168),
            width=0.048, thick=0.007, pitch=0.14, rivet_r=0.005, up=(0.0, 0.0, 1.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        )
    t3.add_cable_gland_junction_box(
        ad, center=(0.86, 0.0, 0.088), width=0.22, height=0.12, depth=0.052,
        glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi * 0.5),
        box_mat="frame", lid_mat="gunmetal", gasket_mat="dark", gland_mat="brass", led_mat="emi_amber",
    )
    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


def build_optical_sensor_blister_1m(b: ShipKitBuilder) -> None:
    """17. Armored low-profile electro-optical star-tracker & threat-warning dome."""
    # Flush octagonal beveled armored collar base
    ob = _oct_ring(0.52, 0.44, 0.14)
    ot = _oct_ring(0.45, 0.38, 0.12)
    b.loft_sections(
        [[(x, y, 0.0) for x, y in ob], [(x, y, 0.115) for x, y in ot]],
        mat="sc_ext_armor_dark", bucket="plate",
    )
    # Rotating armored gimbal turret drum
    b.cylinder((0.0, 0.0, 0.175), 0.28, 0.14, "sc_ext_truss_steel", segs=28, bucket="mech")
    b.ring((0.0, 0.0, 0.135), 0.32, 0.26, 0.042, "sc_ext_titanium_machined", segs=28, bucket="fine")

    # Sculpted armored visor hood overhanging the forward optical head
    hood = [(-0.34, -0.26), (0.14, -0.26), (0.30, -0.14), (0.30, 0.14), (0.14, 0.26), (-0.34, 0.26)]
    b.extrude_poly(hood, 0.13, axis="Z", center=(0.0, 0.0, 0.265), mat="sc_ext_armor_light", bucket="plate")
    b.chamfer_box((-0.08, 0.0, 0.335), (0.42, 0.32, 0.026), cut=0.05, mat="sc_ext_armor_dark", bucket="fine")

    # Recessed primary smoked glass optical dome lens + titanium bezel ring (facing +X)
    b.cylinder((0.22, 0.0, 0.21), 0.105, 0.11, "sc_ext_titanium_machined", segs=24, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.sphere((0.265, 0.0, 0.21), (0.068, 0.088, 0.088), "sc_ext_optic_lens", u_segs=24, v_segs=18, bucket="smooth")

    # Dual flanking FLIR & laser-designator micro-apertures
    for sy in (-0.16, 0.16):
        b.cylinder((0.18, sy, 0.195), 0.042, 0.09, "sc_ext_titanium_machined", segs=16, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        b.sphere((0.22, sy, 0.195), 0.032, "sc_ext_optic_lens", u_segs=14, v_segs=10, bucket="smooth")

    # Tiny recessed status sensor LED on starboard bezel
    b.box((-0.24, 0.27, 0.24), (0.06, 0.015, 0.014), "sc_ext_emi_slit_amber", bucket="raw")
    for k in range(6):
        ang = k * math.pi / 3.0
        _bolt(b, (math.cos(ang) * 0.37, math.sin(ang) * 0.33, 0.118), r=0.011)
    # Wave 5B Tier-3 optical blister detail: gimbal flange, opaque emitter turret, cooling fins, junction box & seams
    ad = _sc_ad(b)
    t3.add_machined_anchor_flange(
        ad, center=(0.0, 0.0, 0.105), outer_r=0.33, inner_r=0.24, height=0.055,
        bolt_count=10, gusset_count=4, mat="frame", gasket_mat="dark", bolt_mat="brass",
    )
    t3.add_holo_projector_emitter_lens(
        ad, center=(0.20, 0.0, 0.21), radius=0.098, height=0.072, rot=(0.0, math.pi * 0.5, 0.0),
        housing_mat="frame", baffle_mat="dark", ring_mat="brass", emitter_mat="emi_cyan",
    )
    t3.add_recessed_hex_bolt_plate(
        ad, center=(-0.08, 0.0, 0.340), width=0.36, height=0.24, thick=0.014,
        cols=3, rows=2, bolt_r=0.007, plate_mat="frame", bolt_mat="brass", recess_mat="dark",
    )
    for sy in (-1.0, 1.0):
        t3.add_cooling_fin_heatsink_block(
            ad, center=(-0.10, sy * 0.26, 0.245), width=0.32, depth=0.048, height=0.10,
            fin_count=10, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi),
            fin_mat="frame", base_mat="dark", pipe_mat="copper", clamp_mat="brass",
        )
    t3.add_cable_gland_junction_box(
        ad, center=(-0.34, 0.0, 0.235), width=0.22, height=0.14, depth=0.058,
        glands_bottom=2, glands_side=1, rot=(0.0, 0.0, -math.pi * 0.5),
        box_mat="frame", lid_mat="gunmetal", gasket_mat="dark", gland_mat="brass", led_mat="emi_amber",
    )
    for sy in (-0.34, 0.34):
        t3.add_rivet_seam_strip(
            ad, p0=(-0.28, sy, 0.115), p1=(0.28, sy, 0.115),
            width=0.042, thick=0.007, pitch=0.095, rivet_r=0.005, up=(0.0, 0.0, 1.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        )
    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


def build_slit_nav_light_amber_1m(b: ShipKitBuilder) -> None:
    """18. Tiny crisp armored cowl housing a narrow glowing amber formation slit (Polaris dorsal jewel!)."""
    # Razor-sleek beveled armored housing (Z=0..0.135m)
    ob = _oct_ring(0.58, 0.19, 0.07)
    ot = _oct_ring(0.52, 0.15, 0.06)
    b.loft_sections(
        [[(x, y, 0.0) for x, y in ob], [(x, y, 0.105) for x, y in ot]],
        mat="sc_ext_armor_dark", bucket="plate",
    )
    # Recessed dark optical pocket on +Y face & overhanging brow cap (flush exterior jewel slit!)
    b.box((0.0, 0.155, 0.056), (0.86, 0.068, 0.058), "sc_ext_recess_iron", bucket="fine")
    # Narrow jewel-like glowing amber slit core protruding cleanly inside dark recess under overhanging brow!
    b.box((0.0, 0.182, 0.056), (0.80, 0.022, 0.026), "sc_ext_emi_slit_amber", bucket="raw")
    # 5 delicate machined titanium guard fins subdividing the glowing slit
    for i in range(5):
        fx = -0.32 + i * 0.16
        b.box((fx, 0.188, 0.056), (0.016, 0.032, 0.052), "sc_ext_titanium_machined", bucket="fine")

    # Stepped beveled protective brow plate overhanging the recessed amber slit
    b.chamfer_box((0.0, 0.02, 0.118), (1.02, 0.36, 0.032), cut=0.045, mat="sc_ext_armor_light", bucket="plate")
    _bolt_row(b, (-0.38, -0.05, 0.136), (0.38, -0.05, 0.136), 4, r=0.009)
    # Wave 5B Tier-3 cowl detail: dual recessed hex armor plates, heatsink fin strips, louvers, junction box & rivet seams
    ad = _sc_ad(b)
    for sx in (-0.24, 0.24):
        t3.add_recessed_hex_bolt_plate(
            ad, center=(sx, 0.02, 0.134), width=0.38, height=0.22, thick=0.012,
            cols=3, rows=2, bolt_r=0.006, plate_mat="frame", bolt_mat="brass", recess_mat="dark",
        )
        t3.add_cooling_fin_heatsink_block(
            ad, center=(sx, -0.155, 0.068), width=0.36, depth=0.042, height=0.072,
            fin_count=12, rot=(0.0, 0.0, 0.0), fin_mat="frame", base_mat="dark", pipe_mat="copper", clamp_mat="brass",
        )
    t3.add_angled_louver_vent_grille(
        ad, center=(0.0, 0.02, 0.136), width=0.26, height=0.22, depth=0.028,
        blade_count=6, angle_deg=26.0, rot=(math.pi * 0.5, 0.0, 0.0),
        frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="brass",
    )
    t3.add_cable_gland_junction_box(
        ad, center=(-0.48, 0.0, 0.068), width=0.16, height=0.088, depth=0.044,
        glands_bottom=2, glands_side=1, rot=(0.0, 0.0, -math.pi * 0.5),
        box_mat="frame", lid_mat="gunmetal", gasket_mat="dark", gland_mat="brass", led_mat="emi_amber",
    )
    for sy in (-0.11, 0.14):
        t3.add_rivet_seam_strip(
            ad, p0=(-0.44, sy, 0.134), p1=(0.44, sy, 0.134),
            width=0.038, thick=0.006, pitch=0.095, rivet_r=0.0045, up=(0.0, 0.0, 1.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        )
    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


def build_slit_nav_light_red_green_1m(b: ShipKitBuilder) -> None:
    """19. Recessed wingtip armored formation & anti-collision strobe housing (port red + stbd green!)."""
    # Faceted wingtip aero pod
    stations = [
        (-0.52, 0.16, 0.05),
        (-0.34, 0.22, 0.14),
        (0.32,  0.22, 0.14),
        (0.52,  0.14, 0.05),
    ]
    secs = []
    for x, hy, hz in stations:
        secs.append([(x, -hy, 0.0), (x, -hy * 0.85, hz), (x, hy * 0.85, hz), (x, hy, 0.0)])
    b.loft_sections(secs, mat="sc_ext_armor_dark", bucket="plate")

    # Upper protective armor cap with central anti-collision strobe recess
    b.chamfer_box((0.0, 0.0, 0.148), (0.68, 0.34, 0.026), cut=0.045, mat="sc_ext_armor_light", bucket="plate")
    b.ring((0.0, 0.0, 0.165), 0.062, 0.042, 0.020, "sc_ext_titanium_machined", segs=18, bucket="fine")
    b.sphere((0.0, 0.0, 0.165), (0.038, 0.038, 0.022), "sc_ext_emi_flood_cool", u_segs=14, v_segs=10, bucket="raw")

    # Port side (-Y): crisp recessed RED wingtip formation slit + guard ribs
    b.box((0.0, -0.205, 0.072), (0.60, 0.052, 0.062), "sc_ext_recess_iron", bucket="fine")
    b.box((0.0, -0.224, 0.072), (0.54, 0.022, 0.030), "sc_ext_emi_nav_red", bucket="raw")
    # Starboard side (+Y): crisp recessed GREEN wingtip formation slit + guard ribs
    b.box((0.0, 0.205, 0.072), (0.60, 0.052, 0.062), "sc_ext_recess_iron", bucket="fine")
    b.box((0.0, 0.224, 0.072), (0.54, 0.022, 0.030), "sc_ext_emi_nav_green", bucket="raw")
    for sy in (-0.230, 0.230):
        for fx in (-0.18, 0.0, 0.18):
            b.box((fx, sy, 0.072), (0.016, 0.028, 0.056), "sc_ext_titanium_machined", bucket="fine")

    # Wave 5B Tier-3 wingtip pod detail: armored Fresnel strobe, hex anchor plates, heatsinks, junction box & seams
    ad = _sc_ad(b)
    t3.add_fresnel_strobe_beacon(
        ad, center=(0.0, 0.0, 0.156), radius=0.052, height=0.044, guard_posts=4,
        base_mat="frame", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_cyan",
    )
    for sx in (-0.21, 0.21):
        t3.add_recessed_hex_bolt_plate(
            ad, center=(sx, 0.0, 0.160), width=0.20, height=0.24, thick=0.012,
            cols=2, rows=2, bolt_r=0.006, plate_mat="frame", bolt_mat="brass", recess_mat="dark",
        )
        t3.add_cooling_fin_heatsink_block(
            ad, center=(sx, 0.0, 0.145), width=0.14, depth=0.026, height=0.16,
            fin_count=10, rot=(math.pi * 0.5, 0.0, 0.0), fin_mat="frame", base_mat="dark", pipe_mat="copper", clamp_mat="brass",
        )
    for sy in (-0.135, 0.135):
        t3.add_rivet_seam_strip(
            ad, p0=(-0.31, sy, 0.160), p1=(0.31, sy, 0.160),
            width=0.038, thick=0.006, pitch=0.085, rivet_r=0.0045, up=(0.0, 0.0, 1.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        )
    t3.add_cable_gland_junction_box(
        ad, center=(-0.38, 0.0, 0.072), width=0.14, height=0.082, depth=0.044,
        glands_bottom=2, glands_side=1, rot=(0.0, 0.0, -math.pi * 0.5),
        box_mat="frame", lid_mat="gunmetal", gasket_mat="dark", gland_mat="brass", led_mat="emi_amber",
    )
    t3.add_cable_gland_junction_box(
        ad, center=(0.38, 0.0, 0.072), width=0.14, height=0.082, depth=0.044,
        glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi * 0.5),
        box_mat="frame", lid_mat="gunmetal", gasket_mat="dark", gland_mat="brass", led_mat="emi_green",
    )

    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


def build_dorsal_floodlight_pod_1m(b: ShipKitBuilder) -> None:
    """20. Armored recessed hull-inspection & landing floodlight housing w/ twin gimbal reflectors."""
    ob = _oct_ring(0.52, 0.36, 0.11)
    b.extrude_poly(ob, 0.026, axis="Z", center=(0.0, 0.0, 0.013), mat="sc_ext_armor_dark", bucket="plate")

    # Swept armored protective hood open at +X front
    stations = [
        (-0.50, 0.28, 0.04),
        (-0.32, 0.34, 0.22),
        (0.28,  0.34, 0.25),
        (0.46,  0.32, 0.24),
    ]
    secs = []
    for x, hy, hz in stations:
        secs.append([(x, -hy, 0.0), (x, -hy * 0.90, hz * 0.72), (x, -hy * 0.65, hz), (x, hy * 0.65, hz), (x, hy * 0.90, hz * 0.72), (x, hy, 0.0)])
    b.loft_sections(secs[:-1], mat="sc_ext_armor_dark", bucket="plate", cap_start=True, cap_end=False)
    o_f = _oct_ring(0.34, 0.125, 0.06)
    i_f = _oct_ring(0.28, 0.090, 0.04)
    b.hollow_frame_extrude(o_f, i_f, 0.22, axis="X", center=(0.35, 0.0, 0.128), mat="sc_ext_armor_light", bucket="plate")

    # Twin recessed machined reflector lamp barrels + cool-white emitter lenses + cross guard grilles
    for sy in (-0.125, 0.125):
        b.cylinder((0.26, sy, 0.125), 0.088, 0.16, "sc_ext_truss_steel", segs=22, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((0.35, sy, 0.125), 0.092, 0.072, 0.032, "sc_ext_titanium_machined", segs=22, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((0.325, sy, 0.125), 0.072, 0.016, "sc_ext_emi_flood_cool", segs=20, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
        # Protective impact cross-bars over floodlight glass
        b.box((0.365, sy, 0.125), (0.010, 0.155, 0.010), "sc_ext_truss_steel", bucket="fine")
        b.box((0.365, sy, 0.125), (0.010, 0.010, 0.155), "sc_ext_truss_steel", bucket="fine")

    # Aft heat-sink cooling fins on rear lamp casing
    for i in range(6):
        b.box((-0.38, -0.18 + i * 0.072, 0.14), (0.14, 0.014, 0.13), "sc_ext_titanium_machined", bucket="fine")
    # Wave 5B Tier-3 floodlight pod detail: optical emitter barrels, rear copper heatsink, top bolt plate, junction box & seams
    ad = _sc_ad(b)
    for sy in (-0.125, 0.125):
        t3.add_holo_projector_emitter_lens(
            ad, center=(0.28, sy, 0.125), radius=0.076, height=0.062, rot=(0.0, math.pi * 0.5, 0.0),
            housing_mat="frame", baffle_mat="dark", ring_mat="brass", emitter_mat="emi_cyan",
        )
    t3.add_cooling_fin_heatsink_block(
        ad, center=(-0.36, 0.0, 0.135), width=0.40, depth=0.065, height=0.14,
        fin_count=14, rot=(0.0, 0.0, -math.pi * 0.5),
        fin_mat="frame", base_mat="dark", pipe_mat="copper", clamp_mat="brass",
    )
    t3.add_recessed_hex_bolt_plate(
        ad, center=(-0.02, 0.0, 0.248), width=0.44, height=0.30, thick=0.014,
        cols=3, rows=2, bolt_r=0.007, plate_mat="frame", bolt_mat="brass", recess_mat="dark",
    )
    for sy in (-1.0, 1.0):
        t3.add_cable_gland_junction_box(
            ad, center=(-0.04, sy * 0.30, 0.115), width=0.22, height=0.12, depth=0.052,
            glands_bottom=2, glands_side=1, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi),
            box_mat="frame", lid_mat="gunmetal", gasket_mat="dark", gland_mat="brass", led_mat="emi_amber",
        )
        t3.add_rivet_seam_strip(
            ad, p0=(-0.28, sy * 0.20, 0.244), p1=(0.24, sy * 0.20, 0.244),
            width=0.040, thick=0.006, pitch=0.095, rivet_r=0.005, up=(0.0, 0.0, 1.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        )
    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


def build_chaff_flare_dispenser_1m(b: ShipKitBuilder) -> None:
    """21. Flush countermeasure launcher magazine tile w/ 16 individual recessed cells."""
    ob = _oct_ring(0.52, 0.45, 0.11)
    ot = _oct_ring(0.48, 0.41, 0.10)
    it = _oct_ring(0.39, 0.32, 0.07)
    b.extrude_poly(ob, 0.024, axis="Z", center=(0.0, 0.0, 0.012), mat="sc_ext_recess_iron", bucket="plate")
    _tapered_shroud_ring(b, ob, ot, it, 0.0, 0.155, mat="sc_ext_armor_dark")

    # Recessed steel magazine block housing 4x4 = 16 countermeasure launch tubes!
    b.chamfer_box((0.0, 0.0, 0.075), (0.74, 0.60, 0.115), cut=0.05, mat="sc_ext_truss_steel", bucket="mech")
    for ix in range(4):
        for iy in range(4):
            cx = -0.255 + ix * 0.170
            cy = -0.205 + iy * 0.136
            b.ring((cx, cy, 0.138), 0.054, 0.038, 0.032, "sc_ext_titanium_machined", segs=16, bucket="fine")
            b.cylinder((cx, cy, 0.115), 0.038, 0.045, "sc_ext_blast_soot", segs=14, bucket="smooth")
            # Recessed metallic flare/chaff cartridge foil cap inside every second cell
            cap_m = "sc_ext_pipe_copper" if (ix + iy) % 2 == 0 else "sc_ext_armor_light"
            b.cylinder((cx, cy, 0.118), 0.028, 0.012, cap_m, segs=12, bucket="fine")

    # Tactical steel-blue reload cassette rim & quick-release bail handle on +X flange
    b.chamfer_box((-0.43, 0.0, 0.160), (0.06, 0.44, 0.016), cut=0.01, mat="sc_ext_armor_stripe_blue", bucket="fine")
    b.tube((0.43, -0.14, 0.178), (0.43, 0.14, 0.178), 0.011, "sc_ext_titanium_machined", segs=10, bucket="smooth")
    for sy in (-0.14, 0.14):
        b.box((0.43, sy, 0.166), (0.032, 0.024, 0.026), "sc_ext_truss_steel", bucket="fine")
    # Wave 5B Tier-3 countermeasure bay detail: reload latch, cassette hinges, igniter junction box & perimeter seams
    ad = _sc_ad(b)
    t3.add_compression_latch_handle(
        ad, center=(0.43, 0.0, 0.154), width=0.14, height=0.18, depth=0.030,
        rot=(math.pi * 0.5, 0.0, -math.pi * 0.5), housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
    )
    for hy in (-0.22, 0.22):
        t3.add_hinge_knuckle_pin(
            ad, center=(-0.43, hy, 0.155), length=0.16, leaf_w=0.052, leaf_t=0.010,
            knuckle_r=0.014, knuckles=5, rot=(math.pi * 0.5, 0.0, 0.0),
            mat="frame", pin_mat="chrome", dark_mat="dark",
        )
    for sy in (-0.365, 0.365):
        t3.add_rivet_seam_strip(
            ad, p0=(-0.34, sy, 0.154), p1=(0.34, sy, 0.154),
            width=0.044, thick=0.007, pitch=0.10, rivet_r=0.005, up=(0.0, 0.0, 1.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        )
    t3.add_cable_gland_junction_box(
        ad, center=(-0.44, 0.0, 0.082), width=0.16, height=0.095, depth=0.048,
        glands_bottom=2, glands_side=1, rot=(0.0, 0.0, -math.pi * 0.5),
        box_mat="frame", lid_mat="gunmetal", gasket_mat="dark", gland_mat="brass", led_mat="emi_amber",
    )
    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


def build_hardpoint_recess_collar_2m(b: ShipKitBuilder) -> None:
    """22. Armored octagonal utility/turret/weapon mounting ring bezel w/ geared slew raceway."""
    # Flush recessed central utility floor & stepped octagonal heavy armor bezel
    ob = _oct_ring(1.00, 1.00, 0.42)
    ot = _oct_ring(0.92, 0.92, 0.38)
    it = _oct_ring(0.68, 0.68, 0.28)
    b.extrude_poly(ob, 0.026, axis="Z", center=(0.0, 0.0, 0.013), mat="sc_ext_recess_iron", bucket="plate")
    _tapered_shroud_ring(b, ob, ot, it, 0.0, 0.24, mat="sc_ext_armor_dark")

    # 8 radial chamfered armor buttress gussets & upper light-titanium ring segments
    for k in range(8):
        ang = k * math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        b.push_tr((ca * 0.80, sa * 0.80, 0.252), (0.0, 0.0, ang))
        b.chamfer_box((0.0, 0.0, 0.0), (0.24, 0.42, 0.042), cut=0.04, mat="sc_ext_armor_light" if k % 2 == 0 else "sc_ext_armor_slate", bucket="plate")
        _bolt(b, (0.0, -0.14, 0.023), r=0.014)
        _bolt(b, (0.0, 0.14, 0.023), r=0.014)
        b.pop_xform()

    # Recessed machined turret slew-bearing ring + 24 gear-tooth lock lugs!
    b.ring((0.0, 0.0, 0.105), 0.63, 0.50, 0.13, "sc_ext_truss_steel", segs=36, bucket="mech")
    b.ring((0.0, 0.0, 0.175), 0.61, 0.52, 0.028, "sc_ext_titanium_machined", segs=36, bucket="fine")
    for gi in range(24):
        ang = 2.0 * math.pi * gi / 24.0
        b.box((math.cos(ang) * 0.485, math.sin(ang) * 0.485, 0.125), (0.042, 0.036, 0.085), "sc_ext_titanium_machined", bucket="fine", rot=(0.0, 0.0, ang))

    # Central power/data hardpoint rotary umbilical junction core
    b.cylinder((0.0, 0.0, 0.075), 0.22, 0.10, "sc_ext_armor_slate", segs=16, bucket="mech")
    b.ring((0.0, 0.0, 0.132), 0.20, 0.14, 0.024, "sc_ext_pipe_copper", segs=16, bucket="fine")
    for k in range(4):
        ang = k * math.pi * 0.5
        b.tube((math.cos(ang) * 0.20, math.sin(ang) * 0.20, 0.075), (math.cos(ang) * 0.50, math.sin(ang) * 0.50, 0.075), 0.024, "sc_ext_pipe_braid", segs=12, bucket="smooth")

    # Wave 5B Tier-3 hardpoint collar detail: machined rotary flange, braided umbilical looms, radial gussets & hex plates
    ad = _sc_ad(b)
    t3.add_machined_anchor_flange(
        ad, center=(0.0, 0.0, 0.125), outer_r=0.22, inner_r=0.12, height=0.048,
        bolt_count=8, gusset_count=4, mat="frame", gasket_mat="dark", bolt_mat="brass",
    )
    for k in range(4):
        ang = k * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        t3.add_braided_hose_loom(
            ad,
            p0=(ca * 0.18, sa * 0.18, 0.088),
            p1=(ca * 0.30 - sa * 0.06, sa * 0.30 + ca * 0.06, 0.115),
            p2=(ca * 0.42 + sa * 0.05, sa * 0.42 - ca * 0.05, 0.105),
            p3=(ca * 0.48, sa * 0.48, 0.082),
            radius=0.015, strands=2, segs=12, ring_segs=8, n_clamps=1,
            hose_mat="rubber", braid_mat="copper", clamp_mat="chrome", accent_mat="brass",
        )
        t3.add_recessed_hex_bolt_plate(
            ad, center=(ca * 0.78, sa * 0.78, 0.272), width=0.24, height=0.20, thick=0.012,
            cols=2, rows=2, bolt_r=0.007, rot=(0.0, 0.0, ang),
            plate_mat="frame", bolt_mat="brass", recess_mat="dark",
        )
    for k in range(4):
        ang = k * math.pi * 0.5
        t3.add_gusset_bracket_rib(
            ad, center=(math.cos(ang) * 0.64, math.sin(ang) * 0.64, 0.032),
            length=0.15, height=0.16, thick=0.020, flange_w=0.050, lightening_holes=1,
            rot=(0.0, 0.0, ang + math.pi), mat="frame", flange_mat="gunmetal", bolt_mat="brass",
        )

    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")
    b.add_socket("turret_mount", (0.0, 0.0, 0.18), (0.0, 0.0, 1.0), "hardpoint")


def build_cargo_tie_hoist_lug_1m(b: ShipKitBuilder) -> None:
    """23. Recessed heavy-lift hull crane lug & zero-G EVA tether handhold rail."""
    ob = _oct_ring(0.50, 0.40, 0.11)
    ot = _oct_ring(0.45, 0.35, 0.10)
    it = _oct_ring(0.32, 0.23, 0.06)
    b.extrude_poly(ob, 0.024, axis="Z", center=(0.0, 0.0, 0.012), mat="sc_ext_recess_iron", bucket="plate")
    _tapered_shroud_ring(b, ob, ot, it, 0.0, 0.135, mat="sc_ext_armor_dark")

    # Forged heavy-lift central hoist clevis ears + gleaming load-rated chrome cross-pin
    for sx in (-0.15, 0.15):
        b.chamfer_box((sx, 0.0, 0.088), (0.065, 0.28, 0.135), cut=0.018, mat="sc_ext_truss_steel", bucket="mech")
        b.cylinder((sx, 0.0, 0.125), 0.068, 0.072, "sc_ext_titanium_machined", segs=18, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((0.0, 0.0, 0.125), 0.036, 0.44, "sc_ext_chrome_piston", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))

    # Twin flanking zero-G EVA tether grab rails on top of fore/aft armor bezels
    for sy in (-0.29, 0.29):
        for sx in (-0.24, 0.24):
            b.box((sx, sy, 0.148), (0.056, 0.048, 0.032), "sc_ext_truss_steel", bucket="fine")
            b.cylinder((sx, sy, 0.168), 0.015, 0.044, "sc_ext_truss_steel", segs=10, bucket="fine")
        b.tube((-0.24, sy, 0.186), (0.24, sy, 0.186), 0.013, "sc_ext_titanium_machined", segs=12, bucket="smooth")

    for sx in (-0.38, 0.38):
        for sy in (-0.26, 0.26):
            _bolt(b, (sx, sy, 0.137), r=0.012)
    # Wave 5B Tier-3 heavy-lift lug detail: flanking tie-down D-rings, load gussets, hex anchor plates & riveted collar seams
    ad = _sc_ad(b)
    for sx in (-0.34, 0.34):
        t3.add_recessed_hex_bolt_plate(
            ad, center=(sx, 0.0, 0.135), width=0.14, height=0.34, thick=0.012,
            cols=2, rows=3, bolt_r=0.006, plate_mat="frame", bolt_mat="brass", recess_mat="dark",
        )
        t3.add_gusset_bracket_rib(
            ad, center=(sx * 0.62, 0.0, 0.030), length=0.10, height=0.11, thick=0.016,
            flange_w=0.044, lightening_holes=1, rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
            mat="frame", flange_mat="gunmetal", bolt_mat="brass",
        )
    for sy in (-0.29, 0.29):
        t3.add_rivet_seam_strip(
            ad, p0=(-0.34, sy, 0.135), p1=(0.34, sy, 0.135),
            width=0.044, thick=0.007, pitch=0.095, rivet_r=0.005, up=(0.0, 0.0, 1.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        )
    for sx in (-0.22, 0.22):
        t3.add_tie_down_d_ring_recess(
            ad, center=(sx, 0.0, 0.056), size=0.16, depth=0.028, ring_r=0.044,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
        )
    t3.add_machined_anchor_flange(
        ad, center=(0.0, 0.0, 0.028), outer_r=0.16, inner_r=0.08, height=0.042,
        bolt_count=8, gusset_count=4, mat="frame", gasket_mat="dark", bolt_mat="brass",
    )
    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


def build_vent_exhaust_grille_2m(b: ShipKitBuilder) -> None:
    """24. Angled armored gas-vent louver manifold w/ scorched blast plenum & airfoil vanes."""
    ob = _oct_ring(1.00, 0.58, 0.16)
    ot = _oct_ring(0.93, 0.51, 0.14)
    it = _oct_ring(0.80, 0.40, 0.10)
    b.extrude_poly(ob, 0.024, axis="Z", center=(0.0, 0.0, 0.012), mat="sc_ext_blast_soot", bucket="plate")
    _tapered_shroud_ring(b, ob, ot, it, 0.0, 0.20, mat="sc_ext_armor_dark")

    # Swept forward leading aero fairing lip (+X) & stepped aft exhaust deflector ramp (-X)
    b.chamfer_box((0.86, 0.0, 0.215), (0.22, 0.96, 0.052), cut=0.04, mat="sc_ext_armor_light", bucket="plate")
    b.chamfer_box((-0.86, 0.0, 0.195), (0.20, 0.92, 0.042), cut=0.04, mat="sc_ext_armor_slate", bucket="plate")

    # 14 angled airfoil exhaust louver blades inside deep scorched plenum
    for i in range(14):
        lx = -0.68 + i * 0.105
        b.box((lx, 0.0, 0.125), (0.024, 0.76, 0.135), "sc_ext_truss_steel", bucket="mech", rot=(0.0, math.radians(-30.0), 0.0))

    # Twin longitudinal machined titanium splitter bars locking the exhaust blades
    for sy in (-0.18, 0.18):
        b.chamfer_box((0.0, sy, 0.192), (1.58, 0.044, 0.040), cut=0.010, mat="sc_ext_titanium_machined", bucket="fine")
        _bolt_row(b, (-0.70, sy, 0.214), (0.70, sy, 0.214), 5, r=0.010)

    _bolt_row(b, (-0.72, -0.46, 0.202), (0.72, -0.46, 0.202), 6, r=0.011)
    _bolt_row(b, (-0.72, 0.46, 0.202), (0.72, 0.46, 0.202), 6, r=0.011)
    # Wave 5B Tier-3 exhaust grille detail: dual radiator heatsinks, recessed vent louver banks, elbow manifold & seams
    ad = _sc_ad(b)
    for sx in (-0.38, 0.38):
        t3.add_angled_louver_vent_grille(
            ad, center=(sx, 0.0, 0.195), width=0.66, height=0.34, depth=0.044,
            blade_count=7, angle_deg=30.0, rot=(math.pi * 0.5, 0.0, 0.0),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="brass",
        )
    for sy in (-0.46, 0.46):
        t3.add_rivet_seam_strip(
            ad, p0=(-0.74, sy, 0.200), p1=(0.74, sy, 0.200),
            width=0.052, thick=0.008, pitch=0.14, rivet_r=0.0055, up=(0.0, 0.0, 1.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="brass",
        )
    for sx in (-0.86, 0.86):
        t3.add_recessed_hex_bolt_plate(
            ad, center=(sx, 0.0, 0.214 if sx > 0 else 0.196), width=0.18, height=0.58, thick=0.014,
            cols=2, rows=4, bolt_r=0.007, plate_mat="frame", bolt_mat="brass", recess_mat="dark",
        )
    t3.add_cooling_fin_heatsink_block(
        ad, center=(0.0, -0.32, 0.192), width=0.56, depth=0.036, height=0.14,
        fin_count=12, rot=(math.pi * 0.5, 0.0, 0.0),
        fin_mat="frame", base_mat="dark", pipe_mat="copper", clamp_mat="brass",
    )
    t3.add_flanged_pipe_elbow_manifold(
        ad, center=(-0.48, 0.30, 0.088), pipe_r=0.024, bend_r=0.068, angle_deg=90.0,
        bolt_count=6, rot=(math.pi * 0.5, 0.0, 0.0),
        pipe_mat="copper", flange_mat="frame", gasket_mat="dark", bolt_mat="brass",
    )
    b.add_socket("hull_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "flush_base")


# ===========================================================================
# 24-Part Registry, Flush-Z Enforcement, Binary GLB Verification & Export
# ===========================================================================
EXTERIOR_PANELING_PARTS: dict[str, tuple[Callable[[ShipKitBuilder], None], dict[str, Any]]] = {
    # Group 1: Recessed Mechanical Cutouts & Truss Bays (6)
    "sc_ext_truss_cutout_bay_4m":    (build_truss_cutout_bay_4m,    {"group": "1_cutouts", "label": "TRUSS CUTOUT BAY 4M",     "span": (4.0, 1.36)}),
    "sc_ext_dorsal_pipe_trench_4m":  (build_dorsal_pipe_trench_4m,  {"group": "1_cutouts", "label": "DORSAL PIPE TRENCH 4M",   "span": (4.0, 1.16)}),
    "sc_ext_cooling_slit_trench_4m": (build_cooling_slit_trench_4m, {"group": "1_cutouts", "label": "COOLING SLIT TRENCH 4M",  "span": (4.0, 0.92)}),
    "sc_ext_armor_notch_rib_3m":     (build_armor_notch_rib_3m,     {"group": "1_cutouts", "label": "ARMOR NOTCH RIB 3M",      "span": (3.0, 1.10)}),
    "sc_ext_service_bay_hatch_2m":   (build_service_bay_hatch_2m,   {"group": "1_cutouts", "label": "SERVICE BAY HATCH 2M",    "span": (2.0, 1.40)}),
    "sc_ext_ventral_manifold_bay_3m":(build_ventral_manifold_bay_3m,{"group": "1_cutouts", "label": "VENTRAL MANIFOLD BAY 3M", "span": (3.0, 1.24)}),
    # Group 2: Layered Stepped Armor & Spine Overlays (6)
    "sc_ext_stepped_glacis_plate_4m":(build_stepped_glacis_plate_4m,{"group": "2_armor",   "label": "STEPPED GLACIS PLATE 4M", "span": (4.0, 2.10)}),
    "sc_ext_chine_edge_rib_4m":      (build_chine_edge_rib_4m,      {"group": "2_armor",   "label": "CHINE EDGE RIB 4M",       "span": (4.0, 0.84)}),
    "sc_ext_spine_fairing_ridge_4m": (build_spine_fairing_ridge_4m, {"group": "2_armor",   "label": "SPINE FAIRING RIDGE 4M",  "span": (4.0, 1.20)}),
    "sc_ext_intake_louver_cheek_3m": (build_intake_louver_cheek_3m, {"group": "2_armor",   "label": "INTAKE LOUVER CHEEK 3M",  "span": (3.0, 1.10)}),
    "sc_ext_wing_flap_actuator_2m":  (build_wing_flap_actuator_2m,  {"group": "2_armor",   "label": "WING FLAP ACTUATOR 2M",   "span": (2.0, 0.70)}),
    "sc_ext_hull_bumper_strake_3m":  (build_hull_bumper_strake_3m,  {"group": "2_armor",   "label": "HULL BUMPER STRAKE 3M",   "span": (3.0, 0.62)}),
    # Group 3: Tactical Micro-Thrusters, Sensors, Aerials & Jewel Slit Lights (12)
    "sc_ext_rcs_quad_cluster_1m":    (build_rcs_quad_cluster_1m,    {"group": "3_tactical","label": "RCS QUAD CLUSTER 1M",     "span": (1.05, 1.05)}),
    "sc_ext_rcs_linear_bank_2m":     (build_rcs_linear_bank_2m,     {"group": "3_tactical","label": "RCS LINEAR BANK 2M",      "span": (2.0, 0.65)}),
    "sc_ext_comms_needle_array_3m":  (build_comms_needle_array_3m,  {"group": "3_tactical","label": "COMMS NEEDLE ARRAY 3M",   "span": (3.0, 0.68)}),
    "sc_ext_phased_radar_plate_2m":  (build_phased_radar_plate_2m,  {"group": "3_tactical","label": "PHASED RADAR PLATE 2M",   "span": (2.0, 1.30)}),
    "sc_ext_optical_sensor_blister_1m":(build_optical_sensor_blister_1m,{"group": "3_tactical","label": "OPTICAL SENSOR BLISTER", "span": (1.05, 0.88)}),
    "sc_ext_slit_nav_light_amber_1m":(build_slit_nav_light_amber_1m,{"group": "3_tactical","label": "SLIT NAV LIGHT AMBER",    "span": (1.16, 0.38)}),
    "sc_ext_slit_nav_light_red_green_1m":(build_slit_nav_light_red_green_1m,{"group": "3_tactical","label": "SLIT NAV RED/GREEN", "span": (1.05, 0.44)}),
    "sc_ext_dorsal_floodlight_pod_1m":(build_dorsal_floodlight_pod_1m,{"group": "3_tactical","label": "DORSAL FLOODLIGHT POD", "span": (1.05, 0.72)}),
    "sc_ext_chaff_flare_dispenser_1m":(build_chaff_flare_dispenser_1m,{"group": "3_tactical","label": "CHAFF/FLARE DISPENSER", "span": (1.05, 0.90)}),
    "sc_ext_hardpoint_recess_collar_2m":(build_hardpoint_recess_collar_2m,{"group": "3_tactical","label": "HARDPOINT COLLAR 2M", "span": (2.0, 2.0)}),
    "sc_ext_cargo_tie_hoist_lug_1m": (build_cargo_tie_hoist_lug_1m, {"group": "3_tactical","label": "CARGO TIE HOIST LUG",     "span": (1.00, 0.80)}),
    "sc_ext_vent_exhaust_grille_2m": (build_vent_exhaust_grille_2m, {"group": "3_tactical","label": "VENT EXHAUST GRILLE 2M",  "span": (2.0, 1.16)}),
}

PART_ORDER: list[str] = list(EXTERIOR_PANELING_PARTS.keys())


def inspect_glb_materials(filepath: str) -> dict[str, Any]:
    """Pure-Python binary glTF 2.0 header/JSON inspector verifying embedded multi-material slots."""
    with open(filepath, "rb") as fh:
        magic, _version, total_len = struct.unpack("<4sII", fh.read(12))
        if magic != b"glTF":
            raise ValueError(f"Not a valid GLB file: {filepath}")
        chunk_len, chunk_type = struct.unpack("<I4s", fh.read(8))
        if chunk_type != b"JSON":
            raise ValueError(f"First GLB chunk is not JSON: {filepath}")
        gltf = json.loads(fh.read(chunk_len).decode("utf-8"))
    mats = [m.get("name", "") for m in gltf.get("materials", [])]
    n_prims = sum(len(m.get("primitives", [])) for m in gltf.get("meshes", []))
    return {
        "file_bytes": total_len,
        "material_count": len(mats),
        "materials": mats,
        "primitive_count": n_prims,
        "valid_multi_material": len(mats) >= 2 and all(bool(n) for n in mats),
    }


def _seat_flush_z0(obj: bpy.types.Object) -> None:
    """Shifts mesh vertices cleanly in Z if any bevel slightly undershot Z=0 so Z_min == 0.000 m."""
    me = obj.data
    if not me.vertices:
        return
    min_z = min(v.co.z for v in me.vertices)
    if abs(min_z) > 1e-5:
        for v in me.vertices:
            v.co.z -= min_z
        me.update()


def _mesh_stats(obj: bpy.types.Object) -> dict[str, Any]:
    me = obj.data
    me.calc_loop_triangles()
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    bmin = [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)]
    bmax = [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)]
    size = [round(bmax[i] - bmin[i], 4) for i in range(3)]
    return {
        "tris": len(me.loop_triangles),
        "verts": len(me.vertices),
        "bbox_min": bmin,
        "bbox_max": bmax,
        "bbox_size": size,
        "slots": [m.name for m in me.materials if m is not None],
    }


def build_part(
    part_id: str,
    mats: dict[str, bpy.types.Material] | None = None,
) -> tuple[bpy.types.Object, list[dict[str, Any]]]:
    """Builds a single flush-snap Star-Citizen exterior greeble part (`Z_min = 0.000 m`)."""
    if part_id not in EXTERIOR_PANELING_PARTS:
        raise KeyError(f"Unknown exterior paneling part_id: {part_id!r}")
    if mats is None:
        mats = build_sc_exterior_materials()
    builder_fn, _meta = EXTERIOR_PANELING_PARTS[part_id]
    b = ShipKitBuilder(part_id, slots=SC_EXT_SLOTS)
    builder_fn(b)
    obj = b.finish(mats)
    _seat_flush_z0(obj)
    return obj, b.sockets


def build_and_export_all(
    out_dir: str = EXT_KIT_OUT_DIR,
    keep_meshes: bool = False,
) -> tuple[dict[str, Any], dict[str, bpy.types.Mesh], dict[str, bpy.types.Material]]:
    """Builds all 24 exterior greeble parts, verifies 0 clearcoat & multi-material GLBs, and writes manifest."""
    os.makedirs(out_dir, exist_ok=True)
    mats = build_sc_exterior_materials()
    cc_audit = audit_materials_zero_clearcoat(mats)
    if not cc_audit["zero_clearcoat_pass"]:
        raise RuntimeError(f"Clearcoat audit FAILED: {cc_audit['clearcoat_violations']}")

    manifest_parts: dict[str, Any] = {}
    cached_meshes: dict[str, bpy.types.Mesh] = {}
    total_tris = 0
    total_verts = 0
    valid_glbs = 0

    for idx, part_id in enumerate(PART_ORDER, start=1):
        _fn, meta = EXTERIOR_PANELING_PARTS[part_id]
        obj, sockets = build_part(part_id, mats=mats)
        stats = _mesh_stats(obj)
        glb_path = os.path.join(out_dir, f"{part_id}.glb")
        export_ship_glb(obj, glb_path)
        glb_check = inspect_glb_materials(glb_path)

        total_tris += stats["tris"]
        total_verts += stats["verts"]
        if glb_check["valid_multi_material"]:
            valid_glbs += 1

        manifest_parts[part_id] = {
            "index": idx,
            "id": part_id,
            "glb": f"{part_id}.glb",
            "group": meta["group"],
            "label": meta["label"],
            "sockets": sockets,
            **stats,
            "glb_bytes": glb_check["file_bytes"],
            "glb_material_count": glb_check["material_count"],
            "glb_materials": glb_check["materials"],
            "glb_valid_multi_material": glb_check["valid_multi_material"],
        }
        print(
            f"[exterior_paneling_kit] ({idx:02d}/{len(PART_ORDER)}) {part_id:36s} | "
            f"{stats['tris']:6,d} tris | {glb_check['material_count']:2d} mats | "
            f"Z=[{stats['bbox_min'][2]:.3f}..{stats['bbox_max'][2]:.3f}] | "
            f"{glb_check['file_bytes'] // 1024:4d} KB",
            flush=True,
        )

        mesh_ref = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if keep_meshes:
            mesh_ref.use_fake_user = True
            cached_meshes[part_id] = mesh_ref
        else:
            bpy.data.meshes.remove(mesh_ref)

    manifest = {
        "kit_id": "sc_exterior_paneling_greeble_kit_v1",
        "part_count": len(PART_ORDER),
        "valid_multi_material_glbs": valid_glbs,
        "total_tris": total_tris,
        "total_verts": total_verts,
        "clearcoat_audit": cc_audit,
        "textures_4k": [
            "SourceAssets/generated/ship_textures/sc_hull_panel_light_4k_{col,nor,orm,height}.png",
            "SourceAssets/generated/ship_textures/sc_hull_panel_dark_4k_{col,nor,orm,height}.png",
            "SourceAssets/generated/ship_textures/sc_hull_greeble_trim_4k_{col,nor,orm,height}.png",
        ],
        "parts": manifest_parts,
    }
    manifest_path = os.path.join(out_dir, "exterior_paneling_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    print(
        f"[exterior_paneling_kit] COMPLETE: {valid_glbs}/{len(PART_ORDER)} valid multi-material GLBs | "
        f"{total_tris:,d} total Nanite tris | clearcoat_violations=0 | manifest -> {manifest_path}",
        flush=True,
    )
    return manifest, cached_meshes, mats


if __name__ == "__main__":
    build_and_export_all(keep_meshes=False)
