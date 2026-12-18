#!/usr/bin/env python3
"""Fast Cycles Aerospace Studio Renderer for Wyvern V4 (and SpaceGame ships).

Loads ship.glb + all moving part_*.glb meshes (placing aim-framed parts from report.json),
binds the real 2048x2048 PBR texture suite from SourceAssets/generated/ship_textures/
(DirectX -> OpenGL normal flip, ORM unpacking, Wear vertex-color edge highlights & grime,
subtle gold/cyan dichroic canopy glass, emissive thrusters, and tactical 3-MFD cockpit HUDs),
and renders 8 crisp 1280x720 beauty JPEGs into the ship output directory:

  1. studio_1_hero_front_34.jpg
  2. studio_2_hero_rear_34.jpg
  3. studio_3_top_silhouette.jpg
  4. studio_4_side_profile.jpg
  5. studio_5_nose_canopy_closeup.jpg
  6. studio_6_cockpit_interior.jpg
  7. studio_7_cabin_interior.jpg
  8. studio_8_cabin_aft.jpg

Usage (on AWS c7i.4xlarge):
  python3 Tools/cloud_blender.py blender Tools/blender/render_ship_studio.py \\
    --sync-in SourceAssets/generated/ship_textures \\
    --sync-in SourceAssets/generated/ship_v4 \\
    --sync-out SourceAssets/generated/ship_v4 \\
    -- --ship-dir SourceAssets/generated/ship_v4 --tex-dir SourceAssets/generated/ship_textures
"""

import argparse
import json
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

try:
    from PIL import Image, ImageDraw
except ImportError:
    Image = None
    ImageDraw = None

SHIP_TO_BLENDER = Matrix((
    (0.0, -1.0, 0.0, 0.0),
    (-1.0, 0.0, 0.0, 0.0),
    (0.0, 0.0, 1.0, 0.0),
    (0.0, 0.0, 0.0, 1.0),
))


def to_blender(p):
    return Vector((-p[1], -p[0], p[2]))


# ----------------------------------------------------------------------------------------------
# PBR Slot Specs (Pass 2 Satin-Matte Military Aerospace — mirrors Tools/unreal/ship_materials.py)
# ----------------------------------------------------------------------------------------------

PBR_SPECS = {
    # slot: (tex_set, uv_scale, base_linear_rgb, metallic, roughness, normal_strength, spec_ior, wear_weight)
    # Painted aerospace composite: authentic satin-matte (0.54-0.64), ZERO glossy car-paint clearcoat!
    # Lower roughness (0.28-0.36) reserved STRICTLY for bare machined metal, barrels, pistons & chipped edges!
    "hull_primary":    ("ship_hull_composite", 0.34, (0.64, 0.66, 0.70), 0.06, 0.58, 0.95, 0.42, 0.50),
    "hull_secondary":  ("ship_hull_composite", 0.40, (0.072, 0.084, 0.104), 0.22, 0.56, 1.00, 0.44, 0.45),
    "hull_accent":     ("ship_hull_composite", 0.44, (0.58, 0.052, 0.008), 0.05, 0.54, 0.80, 0.42, 0.35),
    "hull_trim":       ("ship_hull_composite", 0.52, (0.16, 0.18, 0.21), 0.52, 0.46, 1.00, 0.46, 0.28),
    "hull_trim_sheet": ("ship_hull_trim",      1.00, (1.00, 1.00, 1.00), 0.00, 0.56, 1.05, 0.46, 0.08),
    "armor_dark":      ("ship_hull_composite", 0.48, (0.028, 0.032, 0.038), 0.20, 0.64, 1.00, 0.40, 0.15),
    "metal_bare":      ("ship_hull_composite", 0.65, (0.58, 0.61, 0.66), 0.94, 0.30, 0.70, 0.52, 0.08),
    "metal_dark":      ("ship_hull_composite", 0.65, (0.082, 0.092, 0.106), 0.86, 0.36, 0.82, 0.50, 0.08),
    "machinery":       ("ship_machinery",      0.70, (0.76, 0.76, 0.76), 0.84, 0.36, 1.15, 0.50, 0.10),
    "hazard":          ("ship_hull_composite", 0.60, (0.74, 0.42, 0.015), 0.04, 0.58, 0.72, 0.42, 0.22),
    "decal_dark":      ("ship_hull_composite", 0.55, (0.022, 0.024, 0.030), 0.04, 0.64, 0.58, 0.38, 0.15),
    "interior_panel":  ("ship_interior_wall",  0.55, (0.48, 0.50, 0.53), 0.05, 0.62, 0.92, 0.42, 0.20),
    "interior_dark":   ("ship_interior_wall",  0.55, (0.085, 0.095, 0.112), 0.16, 0.60, 0.94, 0.42, 0.16),
    "floor_grate":     ("ship_deck_grate",     0.85, (0.20, 0.215, 0.235), 0.74, 0.46, 1.20, 0.48, 0.12),
    "seat_fabric":     ("ship_fabric",         1.45, (0.055, 0.065, 0.088), 0.00, 0.90, 0.98, 0.36, 0.00),
    "rubber":          ("ship_fabric",         1.25, (0.020, 0.022, 0.026), 0.00, 0.86, 0.60, 0.36, 0.00),
}

# Livery overrides (mirrors Tools/unreal/ship_materials.py LIVERY_PRESETS)
LIVERY_OVERRIDES = {
    "vanguard": {},
    "medivac": {
        "hull_primary":   {"base": (0.76, 0.77, 0.78), "metallic": 0.04, "roughness": 0.56},
        "hull_secondary": {"base": (0.068, 0.072, 0.082), "metallic": 0.20, "roughness": 0.58},
        "hull_accent":    {"base": (0.64, 0.022, 0.018), "metallic": 0.05, "roughness": 0.52},
    },
}

EMISSIVE_SPECS = {
    "engine_glow": ((0.16, 0.78, 1.00), 18.0),
    "light_white": ((1.00, 0.93, 0.80), 9.5),
    "light_red":   ((1.00, 0.08, 0.04), 14.0),
    "light_green": ((0.10, 1.00, 0.26), 14.0),
    "screen":      ((0.06, 0.84, 0.96), 4.2),
}


# ----------------------------------------------------------------------------------------------
# Texture Loader & Tactical MFD HUD Image Generator
# ----------------------------------------------------------------------------------------------

_IMAGE_CACHE = {}


def load_img(path, colorspace="sRGB"):
    key = (path, colorspace)
    if key not in _IMAGE_CACHE:
        img = bpy.data.images.load(path, check_existing=True)
        try:
            img.colorspace_settings.name = colorspace
        except Exception:
            pass
        _IMAGE_CACHE[key] = img
    return _IMAGE_CACHE[key]


def make_tactical_mfd_image(slot_name):
    """Generates crisp 512x320 Star Citizen-style tactical cockpit MFD display graphics."""
    w, h = 512, 320
    arr = np.zeros((h, w, 4), dtype=np.float32)
    arr[:, :] = (0.012, 0.045, 0.065, 1.0)
    # Subtle radar grid
    arr[::32, :, :3] = (0.025, 0.11, 0.14)
    arr[:, ::32, :3] = (0.025, 0.11, 0.14)
    # Crisp cyan frame border
    arr[:4, :, :3] = arr[-4:, :, :3] = arr[:, :4, :3] = arr[:, -4:, :3] = (0.14, 0.85, 0.96)
    arr[26:28, 10:-10, :3] = (0.10, 0.58, 0.70)

    if Image is not None:
        rgb = np.clip(arr[:, :, :3] * 255.0, 0, 255).astype(np.uint8)
        im = Image.fromarray(rgb, mode="RGB")
        dr = ImageDraw.Draw(im)
        cyan = (36, 224, 248)
        dim = (22, 130, 154)
        amber = (255, 168, 32)
        green = (58, 242, 120)
        red = (255, 72, 58)

        if slot_name == "display_left":
            # Ship status & radar schematic
            dr.text((16, 8), "WYV-04 // HULL & SHIELD INTEGRITY", fill=cyan)
            # Radar rings
            cx, cy = 148, 178
            for rad in (36, 72, 108):
                dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=dim, width=2)
            dr.line([(cx - 115, cy), (cx + 115, cy)], fill=dim, width=1)
            dr.line([(cx, cy - 115), (cx, cy + 115)], fill=dim, width=1)
            # Stylized ship chevron
            dr.polygon([(cx, cy - 52), (cx + 42, cy + 36), (cx, cy + 18), (cx - 42, cy + 36)], outline=cyan, width=3)
            dr.ellipse([cx - 64, cy - 64, cx + 64, cy + 64], outline=green, width=2)
            # Status bars on right
            bars = [("SHD FWD", 0.96, cyan), ("SHD AFT", 0.92, cyan), ("HULL", 1.00, green),
                    ("REACTOR", 0.84, amber), ("COOLANT", 0.78, green)]
            for idx, (lbl, frac, col) in enumerate(bars):
                y = 62 + idx * 46
                dr.text((296, y), lbl, fill=cyan)
                dr.rectangle([296, y + 16, 484, y + 32], outline=dim, width=2)
                dr.rectangle([299, y + 19, 299 + int(182 * frac), y + 29], fill=col)

        elif slot_name == "display_centre":
            # Flight artificial horizon + pitch ladder + heading tape + target reticle
            dr.text((16, 8), "NAV // ATTITUDE  HDG 042  ALT 1.5M  GEAR DN", fill=cyan)
            cx, cy = 256, 174
            # Artificial horizon & pitch ladder
            dr.line([(72, cy), (210, cy)], fill=cyan, width=3)
            dr.line([(302, cy), (440, cy)], fill=cyan, width=3)
            for dy in (-68, -34, 34, 68):
                w_bar = 64 if abs(dy) == 34 else 42
                dr.line([(cx - 46 - w_bar, cy + dy), (cx - 46, cy + dy)], fill=dim, width=2)
                dr.line([(cx + 46, cy + dy), (cx + 46 + w_bar, cy + dy)], fill=dim, width=2)
            # Center velocity vector reticle
            dr.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], outline=green, width=3)
            dr.line([(cx - 38, cy), (cx - 22, cy)], fill=green, width=3)
            dr.line([(cx + 22, cy), (cx + 38, cy)], fill=green, width=3)
            dr.line([(cx, cy - 36), (cx, cy - 22)], fill=green, width=3)
            # Heading tape ticks
            for x in range(80, 440, 24):
                dr.line([(x, 38), (x, 50 if (x - 80) % 72 == 0 else 44)], fill=cyan, width=2)
            dr.polygon([(cx, 54), (cx - 7, 64), (cx + 7, 64)], fill=amber)
            # Speed & altitude vertical tapes
            dr.rectangle([20, 68, 62, 280], outline=dim, width=2)
            dr.rectangle([450, 68, 492, 280], outline=dim, width=2)
            dr.rectangle([22, 162, 60, 186], fill=cyan)
            dr.rectangle([452, 162, 490, 186], fill=cyan)
            dr.text((156, 286), "VTOL THRUSTERS STANDBY", fill=green)

        else:
            # Right MFD: Weapons, thrusters & power triangle
            dr.text((16, 8), "TAC // WEAPONS & PROPULSION", fill=cyan)
            # Power triangle
            tri = [(126, 76), (52, 212), (200, 212)]
            dr.polygon(tri, outline=cyan, width=2)
            dr.ellipse([116, 146, 136, 166], fill=amber)
            dr.text((112, 56), "WPN", fill=red)
            dr.text((34, 218), "ENG", fill=cyan)
            dr.text((184, 218), "SHD", fill=green)
            # Weapon loadout readout
            items = [
                ("CHIN 30MM TWIN", "RDY 480", green),
                ("CHEEK BLASTERS", "RDY 98%", cyan),
                ("PYLON MSL x4", "ARMED", amber),
                ("MAIN THRUST L/R", "IDLE 12%", cyan),
                ("RCS QUADS", "NOMINAL", green),
            ]
            for idx, (k, v, col) in enumerate(items):
                y = 66 + idx * 44
                dr.rectangle([238, y, 490, y + 34], outline=dim, width=2)
                dr.text((248, y + 10), k, fill=cyan)
                dr.text((408, y + 10), v, fill=col)

        arr[:, :, :3] = np.asarray(im, dtype=np.float32) / 255.0

    img = bpy.data.images.new(f"hud_{slot_name}", w, h, alpha=True)
    img.pixels.foreach_set(arr[::-1].reshape(-1))
    img.pack()
    return img


# ----------------------------------------------------------------------------------------------
# Cycles PBR Shader Builder
# ----------------------------------------------------------------------------------------------

def _mix_color(nt, blend_type, x, y):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    n.blend_type = blend_type
    n.location = (x, y)
    return n


def build_pbr_material(mat, tex_dir, wear_attr_name, livery="vanguard"):
    name = mat.name.split(".")[0]
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)

    # 1. Live cockpit MFD display screens
    if name in ("display_left", "display_centre", "display_right"):
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (380, 0)
        bsdf.inputs["Base Color"].default_value = (0.01, 0.015, 0.02, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.08
        bsdf.inputs["Emission Strength"].default_value = 2.8
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.location = (40, 0)
        tex.image = make_tactical_mfd_image(name)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return

    # 2. Emissive lights, thrusters & backlit screens
    if name in EMISSIVE_SPECS:
        col, strength = EMISSIVE_SPECS[name]
        em = nt.nodes.new("ShaderNodeEmission")
        em.location = (380, 0)
        em.inputs["Color"].default_value = (*col, 1.0)
        em.inputs["Strength"].default_value = strength
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        return

    # 3. Dichroic Gold/Cyan Aerospace Canopy Glass (clear AR inside, subtle warm gold/cyan grazing outside)
    if name == "glass":
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.location = (-280, 220)
        lw.inputs["Blend"].default_value = 0.26

        # Subtle gold-amber to cool-cyan grazing aerospace reflection tint
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.location = (-40, 280)
        ramp.color_ramp.elements[0].position = 0.12
        ramp.color_ramp.elements[0].color = (0.12, 0.52, 0.66, 1.0)
        ramp.color_ramp.elements[1].position = 0.68
        ramp.color_ramp.elements[1].color = (0.92, 0.64, 0.18, 1.0)
        nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])

        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        transp.location = (180, -80)
        transp.inputs["Color"].default_value = (0.72, 0.82, 0.85, 1.0)

        glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
        glossy.location = (180, 140)
        glossy.inputs["Roughness"].default_value = 0.045
        nt.links.new(ramp.outputs["Color"], glossy.inputs["Color"])

        m_range = nt.nodes.new("ShaderNodeMapRange")
        m_range.location = (-40, 20)
        m_range.inputs["From Min"].default_value = 0.0
        m_range.inputs["From Max"].default_value = 1.0
        m_range.inputs["To Min"].default_value = 0.08
        m_range.inputs["To Max"].default_value = 0.52
        nt.links.new(lw.outputs["Fresnel"], m_range.inputs["Value"])

        # Keep cockpit interior view crisp & anti-reflective (attenuate reflection when viewing glass backface)
        geom_node = nt.nodes.new("ShaderNodeNewGeometry")
        geom_node.location = (-280, -140)
        inv_bf = nt.nodes.new("ShaderNodeMath")
        inv_bf.operation = "MULTIPLY_ADD"
        inv_bf.location = (-40, -140)
        inv_bf.inputs[1].default_value = -0.92
        inv_bf.inputs[2].default_value = 1.0
        nt.links.new(geom_node.outputs["Backfacing"], inv_bf.inputs[0])

        fac_mul = nt.nodes.new("ShaderNodeMath")
        fac_mul.operation = "MULTIPLY"
        fac_mul.location = (180, -200)
        nt.links.new(m_range.outputs["Result"], fac_mul.inputs[0])
        nt.links.new(inv_bf.outputs["Value"], fac_mul.inputs[1])

        mix_sh = nt.nodes.new("ShaderNodeMixShader")
        mix_sh.location = (440, 40)
        nt.links.new(fac_mul.outputs["Value"], mix_sh.inputs["Fac"])
        nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
        nt.links.new(glossy.outputs["BSDF"], mix_sh.inputs[2])
        nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
        return

    # 4. Standard 2K PBR Textured Ship Material (Satin-Matte Military Aerospace!)
    spec = PBR_SPECS.get(name, PBR_SPECS["hull_primary"])
    tex_set, uv_scale, base_rgb, metallic, roughness, nor_strength, spec_ior, wear_w = spec
    ov = LIVERY_OVERRIDES.get(livery, {}).get(name)
    if ov:
        base_rgb = ov.get("base", base_rgb)
        metallic = ov.get("metallic", metallic)
        roughness = ov.get("roughness", roughness)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (420, 0)
    bsdf.inputs["Specular IOR Level"].default_value = spec_ior
    # ZERO glossy car-paint clearcoat on military aerospace hulls!
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1080, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-880, 0)
    mp.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    # Load 2K COL, ORM, NOR
    t_col = nt.nodes.new("ShaderNodeTexImage")
    t_col.location = (-620, 320)
    t_col.image = load_img(os.path.join(tex_dir, f"{tex_set}_col.png"), "sRGB")
    nt.links.new(mp.outputs["Vector"], t_col.inputs["Vector"])

    t_orm = nt.nodes.new("ShaderNodeTexImage")
    t_orm.location = (-620, 0)
    t_orm.image = load_img(os.path.join(tex_dir, f"{tex_set}_orm.png"), "Non-Color")
    nt.links.new(mp.outputs["Vector"], t_orm.inputs["Vector"])

    t_nor = nt.nodes.new("ShaderNodeTexImage")
    t_nor.location = (-620, -320)
    t_nor.image = load_img(os.path.join(tex_dir, f"{tex_set}_nor.png"), "Non-Color")
    nt.links.new(mp.outputs["Vector"], t_nor.inputs["Vector"])

    # Unpack ORM (R=AO, G=Roughness, B=Metallic)
    sep_orm = nt.nodes.new("ShaderNodeSeparateColor")
    sep_orm.location = (-320, 0)
    nt.links.new(t_orm.outputs["Color"], sep_orm.inputs["Color"])

    is_trim_sheet = (name == "hull_trim_sheet")

    if is_trim_sheet:
        # Direct UV trim/stencil/chevron/heat-blued-nozzle sheet: preserve crisp stencil & temper colors!
        final_col_sock = t_col.outputs["Color"]
        # Direct ORM.G roughness and ORM.B metallic so titanium thruster rings gleam & stencils stay matte!
        nt.links.new(sep_orm.outputs[1], bsdf.inputs["Roughness"])
        nt.links.new(sep_orm.outputs[2], bsdf.inputs["Metallic"])
        nt.links.new(final_col_sock, bsdf.inputs["Base Color"])
    else:
        # Base color = BaseRGB * normalized texture albedo * AO * Wear vertex color
        col_gain = _mix_color(nt, "MULTIPLY", -320, 340)
        col_gain.inputs["Factor"].default_value = 1.0
        col_gain.inputs[7].default_value = (
            min(base_rgb[0] * 1.24, 1.0),
            min(base_rgb[1] * 1.24, 1.0),
            min(base_rgb[2] * 1.24, 1.0),
            1.0,
        )
        nt.links.new(t_col.outputs["Color"], col_gain.inputs[6])

        # Multiply deepened AO from ORM.R
        ao_mix = _mix_color(nt, "MULTIPLY", -100, 320)
        ao_mix.inputs["Factor"].default_value = 0.72
        nt.links.new(col_gain.outputs[2], ao_mix.inputs[6])
        nt.links.new(sep_orm.outputs[0], ao_mix.inputs[7])

        final_col_sock = ao_mix.outputs[2]
        edge_wear_sock = None
        if wear_attr_name and wear_w > 0.0:
            vcol = nt.nodes.new("ShaderNodeVertexColor")
            vcol.location = (-620, 560)
            vcol.layer_name = wear_attr_name
            sep_w = nt.nodes.new("ShaderNodeSeparateColor")
            sep_w.location = (-400, 560)
            nt.links.new(vcol.outputs["Color"], sep_w.inputs["Color"])

            # Crevice & underside grime darkening from Wear.G
            grime_fac = nt.nodes.new("ShaderNodeMath")
            grime_fac.operation = "MULTIPLY"
            grime_fac.location = (-160, 520)
            grime_fac.inputs[1].default_value = 0.34 * wear_w
            nt.links.new(sep_w.outputs[1], grime_fac.inputs[0])

            grime_mix = _mix_color(nt, "MIX", 100, 380)
            grime_mix.inputs[7].default_value = (0.036, 0.038, 0.042, 1.0)
            nt.links.new(grime_fac.outputs["Value"], grime_mix.inputs["Factor"])
            nt.links.new(final_col_sock, grime_mix.inputs[6])

            # Fine titanium edge-chip wear strictly on exposed sharp convex edges (Wear.R)
            edge_pow = nt.nodes.new("ShaderNodeMath")
            edge_pow.operation = "POWER"
            edge_pow.location = (-160, 660)
            edge_pow.inputs[1].default_value = 3.8
            nt.links.new(sep_w.outputs[0], edge_pow.inputs[0])

            edge_scale = nt.nodes.new("ShaderNodeMath")
            edge_scale.operation = "MULTIPLY"
            edge_scale.location = (20, 660)
            edge_scale.inputs[1].default_value = 0.32 * wear_w
            nt.links.new(edge_pow.outputs["Value"], edge_scale.inputs[0])
            edge_wear_sock = edge_scale.outputs["Value"]

            edge_mix = _mix_color(nt, "MIX", 220, 440)
            edge_mix.inputs[7].default_value = (0.62, 0.65, 0.70, 1.0)
            nt.links.new(edge_wear_sock, edge_mix.inputs["Factor"])
            nt.links.new(grime_mix.outputs[2], edge_mix.inputs[6])
            final_col_sock = edge_mix.outputs[2]

        nt.links.new(final_col_sock, bsdf.inputs["Base Color"])

        # Roughness: remap ORM.G centered around 0.58 (satin-matte) into [roughness - 0.14, roughness + 0.14]
        # Bare machined fasteners/edge chips (ORM.G ~ 0.30 or Wear.R) drop cleanly toward ~0.32!
        r_map = nt.nodes.new("ShaderNodeMapRange")
        r_map.location = (40, 100)
        r_map.clamp = True
        r_map.inputs["From Min"].default_value = 0.28
        r_map.inputs["From Max"].default_value = 0.82
        r_map.inputs["To Min"].default_value = max(0.24, roughness - 0.18 if metallic < 0.7 else roughness - 0.08)
        r_map.inputs["To Max"].default_value = min(0.96, roughness + 0.16)
        nt.links.new(sep_orm.outputs[1], r_map.inputs["Value"])

        if edge_wear_sock is not None:
            r_chip = nt.nodes.new("ShaderNodeMix")
            r_chip.data_type = "FLOAT"
            r_chip.location = (230, 100)
            r_chip.inputs[3].default_value = 0.30
            nt.links.new(edge_wear_sock, r_chip.inputs["Factor"])
            nt.links.new(r_map.outputs["Result"], r_chip.inputs[2])
            nt.links.new(r_chip.outputs[0], bsdf.inputs["Roughness"])
        else:
            nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

        # Metallic: keep painted hull composite matte-dielectric except where ORM.B (fasteners) or edge-chip!
        m_map = nt.nodes.new("ShaderNodeMapRange")
        m_map.location = (40, -100)
        m_map.clamp = True
        m_map.inputs["From Min"].default_value = 0.05
        m_map.inputs["From Max"].default_value = 0.90
        m_map.inputs["To Min"].default_value = metallic
        m_map.inputs["To Max"].default_value = min(0.95, max(metallic, 0.88))
        nt.links.new(sep_orm.outputs[2], m_map.inputs["Value"])

        if edge_wear_sock is not None:
            m_chip = nt.nodes.new("ShaderNodeMix")
            m_chip.data_type = "FLOAT"
            m_chip.location = (230, -100)
            m_chip.inputs[3].default_value = 0.92
            nt.links.new(edge_wear_sock, m_chip.inputs["Factor"])
            nt.links.new(m_map.outputs["Result"], m_chip.inputs[2])
            nt.links.new(m_chip.outputs[0], bsdf.inputs["Metallic"])
        else:
            nt.links.new(m_map.outputs["Result"], bsdf.inputs["Metallic"])

    # DirectX -> OpenGL tangent-space Normal flip (invert G channel!)
    sep_n = nt.nodes.new("ShaderNodeSeparateColor")
    sep_n.location = (-320, -320)
    nt.links.new(t_nor.outputs["Color"], sep_n.inputs["Color"])

    inv_g = nt.nodes.new("ShaderNodeMath")
    inv_g.operation = "SUBTRACT"
    inv_g.location = (-120, -340)
    inv_g.inputs[0].default_value = 1.0
    nt.links.new(sep_n.outputs[1], inv_g.inputs[1])

    comb_n = nt.nodes.new("ShaderNodeCombineColor")
    comb_n.location = (60, -320)
    nt.links.new(sep_n.outputs[0], comb_n.inputs[0])
    nt.links.new(inv_g.outputs["Value"], comb_n.inputs[1])
    nt.links.new(sep_n.outputs[2], comb_n.inputs[2])

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.location = (200, -320)
    nmap.inputs["Strength"].default_value = nor_strength
    nt.links.new(comb_n.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


# ----------------------------------------------------------------------------------------------
# Scene Assembly: Import GLBs, Hangar Studio Floor & Aerospace Lighting
# ----------------------------------------------------------------------------------------------

def import_glb_objects(filepath):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=filepath)
    return [o for o in bpy.data.objects if o not in before]


def load_ship_assembly(ship_dir):
    report_path = os.path.join(ship_dir, "report.json")
    with open(report_path, "r", encoding="utf-8") as fh:
        report = json.load(fh)

    all_meshes = []
    main_objs = import_glb_objects(os.path.join(ship_dir, "ship.glb"))
    all_meshes.extend([o for o in main_objs if o.type == "MESH"])

    for part in report.get("parts", []):
        pfile = os.path.join(ship_dir, part["file"])
        if not os.path.exists(pfile):
            continue
        objs = import_glb_objects(pfile)
        mesh_objs = [o for o in objs if o.type == "MESH"]
        if "frame" in part:
            fr = part["frame"]
            o_pt, x_ax, y_ax, z_ax = fr["origin"], fr["x"], fr["y"], fr["z"]
            frame = Matrix((
                (x_ax[0], y_ax[0], z_ax[0], o_pt[0]),
                (x_ax[1], y_ax[1], z_ax[1], o_pt[1]),
                (x_ax[2], y_ax[2], z_ax[2], o_pt[2]),
                (0.0, 0.0, 0.0, 1.0),
            ))
            xform = SHIP_TO_BLENDER @ frame @ SHIP_TO_BLENDER
            for mo in mesh_objs:
                mo.matrix_world = xform @ mo.matrix_world
        all_meshes.extend(mesh_objs)

    wear_attr = ""
    for mo in all_meshes:
        if mo.data.color_attributes:
            wear_attr = mo.data.color_attributes[0].name
            break
    return report, all_meshes, wear_attr


def build_studio_environment(gear_h):
    scene = bpy.context.scene

    # Dramatic aerospace hangar floor deck at Z = -gear_h with subtle glossy reflection
    mesh = bpy.data.meshes.new("studio_hangar_deck")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=140.0)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, -gear_h - 0.002))
    bm.to_mesh(mesh)
    bm.free()
    floor_mat = bpy.data.materials.new("studio_hangar_deck")
    floor_mat.use_nodes = True
    nt = floor_mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.048, 0.054, 0.064, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.16
    bsdf.inputs["Roughness"].default_value = 0.48
    mesh.materials.append(floor_mat)
    floor_obj = bpy.data.objects.new("studio_hangar_deck", mesh)
    scene.collection.objects.link(floor_obj)

    # Subtle aerospace hangar sky dome gradient (gives crisp reflections on satin hull & dichroic glass)
    world = bpy.data.worlds.new("AerospaceStudioWorld")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    tc = wnt.nodes.new("ShaderNodeTexCoord")
    sep = wnt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = wnt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.045, 0.055, 0.072, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.22)
    e_mid.color = (0.12, 0.16, 0.22, 1.0)
    ramp.color_ramp.elements[-1].position = 0.85
    ramp.color_ramp.elements[-1].color = (0.28, 0.34, 0.44, 1.0)
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.25
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wnt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    wnt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    wnt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    def add_area(name, loc_ship, target_ship, energy, color, size_x, size_y=None):
        ldata = bpy.data.lights.new(name, type="AREA")
        ldata.energy = energy
        ldata.color = color
        ldata.shape = "RECTANGLE" if size_y else "SQUARE"
        ldata.size = size_x
        if size_y:
            ldata.size_y = size_y
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = to_blender(loc_ship)
        lobj.rotation_euler = (to_blender(target_ship) - lobj.location).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lobj)
        return lobj

    # Exterior 3-point aerospace studio lights (warm key, cool cyan rim, soft fill; hide harsh box glare from glass)
    key = add_area("KeyLight", (22.0, 16.0, 16.0), (0.0, 0.0, 1.0), 46000.0, (1.0, 0.96, 0.90), 11.0, 7.0)
    rim = add_area("RimCool", (-20.0, -15.0, 11.0), (-1.0, 0.0, 1.5), 32000.0, (0.64, 0.82, 1.0), 10.0, 6.0)
    fill = add_area("SideFill", (12.0, -20.0, 5.5), (1.0, 0.0, 0.8), 16000.0, (0.82, 0.90, 1.0), 12.0, 5.0)
    top = add_area("TopSoftbox", (-1.5, 0.0, 24.0), (0.0, 0.0, 1.0), 18000.0, (0.94, 0.97, 1.0), 18.0, 10.0)
    top.visible_glossy = False  # Prevents harsh rectangular glare bar across curved canopy glass!
    key.visible_glossy = True
    rim.visible_glossy = True
    fill.visible_glossy = False

    # Interior fill lights (clean soft cabin ceiling trough bounce & cockpit instrumentation fill)
    interior_lights = []
    for idx, cf in enumerate((-2.4, -0.6, 1.2, 2.5)):
        interior_lights.append(
            add_area(f"CabinFill_{idx}", (cf, 0.0, 2.26), (cf, 0.0, 0.0), 85.0, (1.0, 0.94, 0.84), 0.95, 1.25)
        )
    interior_lights.append(
        add_area("CockpitDomeFill", (4.10, 0.0, 2.02), (5.5, 0.0, 0.85), 65.0, (0.86, 0.95, 1.0), 0.70, 0.70)
    )
    interior_lights.append(
        add_area("CockpitBackFill", (3.50, 0.0, 1.75), (5.3, 0.0, 0.95), 42.0, (1.0, 0.93, 0.84), 0.85, 0.65)
    )
    return interior_lights


def configure_cycles(samples=48):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 6

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
        scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = 0.15


# ----------------------------------------------------------------------------------------------
# 8 Studio Beauty Shots
# ----------------------------------------------------------------------------------------------

STUDIO_SHOTS = [
    # (filename, eye_ship, target_ship, lens_mm, samples, is_interior)
    ("studio_1_hero_front_34.jpg",      (22.5, 16.8, 5.8),   (0.2, 0.0, 1.0),   40, 48, False),
    ("studio_2_hero_rear_34.jpg",       (-23.8, 16.0, 6.4),  (-1.6, 0.0, 1.2),  39, 48, False),
    ("studio_3_top_silhouette.jpg",     (-0.2, 0.0, 46.0),   (-0.2, 0.0, 0.0),  40, 40, False),
    ("studio_4_side_profile.jpg",       (-0.2, 38.0, 1.6),   (-0.2, 0.0, 1.3),  46, 40, False),
    ("studio_5_nose_canopy_closeup.jpg",(13.5, 5.4, 2.3),    (6.2, 0.0, 0.65),  46, 56, False),
    ("studio_6_cockpit_interior.jpg",   (4.35, 0.44, 1.48),  (6.65, -0.05, 0.72), 20, 64, True),
    ("studio_7_cabin_interior.jpg",     (-5.10, 0.0, 1.22),  (3.20, 0.0, 1.08), 18, 64, True),
    ("studio_8_cabin_aft.jpg",          (2.65, 0.22, 1.58),  (-5.20, -0.10, 0.45), 18, 64, True),
]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render 8+1 Cycles beauty studio shots of Wyvern V4.5.")
    parser.add_argument("--ship-dir", default="SourceAssets/generated/ship_v4")
    parser.add_argument("--tex-dir", default="SourceAssets/generated/ship_textures")
    parser.add_argument("--medivac-dir", default="", help="Optional Medivac variant GLB dir for studio_9_medivac_variant.jpg")
    parser.add_argument("--livery", default="vanguard", choices=("vanguard", "medivac"))
    parser.add_argument("--only", default="", help="Comma-separated shot substrings to render")
    args = parser.parse_args(argv)

    ship_dir = os.path.abspath(args.ship_dir)
    tex_dir = os.path.abspath(args.tex_dir)
    medivac_dir = os.path.abspath(args.medivac_dir) if args.medivac_dir else os.path.join(ship_dir, "medivac_variant")
    only_filter = [s.strip() for s in args.only.split(",") if s.strip()] if args.only else []

    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    report, meshes, wear_attr = load_ship_assembly(ship_dir)
    print(f"[ship_studio] loaded {len(meshes)} mesh objects (wear_attr={wear_attr!r}, livery={args.livery})", flush=True)

    # Bind real 2K satin-matte PBR Cycles shaders to every ship material slot
    for mat in bpy.data.materials:
        if mat.name != "studio_hangar_deck":
            build_pbr_material(mat, tex_dir, wear_attr, livery=args.livery)

    gear_h = float(report.get("gear_m", 1.50))
    interior_lights = build_studio_environment(gear_h)
    configure_cycles(samples=48)

    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("StudioCamera")
    cam_obj = bpy.data.objects.new("StudioCamera", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    rendered = 0
    for fname, eye, target, lens, samples, is_int in STUDIO_SHOTS:
        if only_filter and not any(tok in fname for tok in only_filter):
            continue
        ts = time.time()
        cam_obj.location = to_blender(eye)
        if fname == "studio_3_top_silhouette.jpg":
            cam_obj.rotation_euler = (0.0, 0.0, math.radians(90.0))
        else:
            cam_obj.rotation_euler = (to_blender(target) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
        cam_data.lens = lens
        cam_data.clip_start = 0.05
        cam_data.clip_end = 400.0
        scene.cycles.samples = samples
        scene.view_settings.exposure = 0.35 if is_int else 0.15

        # Boost interior bounce lights for interior shots, keep gentle for exterior
        for lobj in interior_lights:
            lobj.hide_render = False
            lobj.data.energy = (110.0 if "Cabin" in lobj.name else 75.0) if is_int else 22.0

        out_path = os.path.join(ship_dir, fname)
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        rendered += 1
        print(f"[ship_studio] rendered {fname} ({samples} spp) in {time.time() - ts:.1f}s", flush=True)

    # 9th Beauty Shot: Modular Medivac / Search-and-Rescue Variant (swapped hardpoints + crimson-white livery!)
    want_medivac = (not only_filter) or any(tok in "studio_9_medivac_variant.jpg" for tok in only_filter)
    if want_medivac and os.path.exists(os.path.join(medivac_dir, "ship.glb")):
        ts = time.time()
        # Clear primary ship meshes while preserving hangar environment, camera & lights
        for mo in list(meshes):
            bpy.data.objects.remove(mo, do_unlink=True)
        for mat in list(bpy.data.materials):
            if mat.name != "studio_hangar_deck" and mat.users == 0:
                bpy.data.materials.remove(mat)
        _, med_meshes, med_wear = load_ship_assembly(medivac_dir)
        for mat in bpy.data.materials:
            if mat.name != "studio_hangar_deck":
                build_pbr_material(mat, tex_dir, med_wear, livery="medivac")
        cam_obj.location = to_blender((22.0, 16.2, 6.2))
        cam_obj.rotation_euler = (to_blender((0.0, 0.0, 1.15)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
        cam_data.lens = 40
        scene.cycles.samples = 52
        scene.view_settings.exposure = 0.14
        for lobj in interior_lights:
            lobj.data.energy = 24.0
        out_path = os.path.join(ship_dir, "studio_9_medivac_variant.jpg")
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        rendered += 1
        print(f"[ship_studio] rendered studio_9_medivac_variant.jpg (52 spp, {len(med_meshes)} meshes) in {time.time() - ts:.1f}s", flush=True)

    print(f"[ship_studio] DONE ({rendered} shots) in {time.time() - t0:.1f}s -> {ship_dir}", flush=True)


if __name__ == "__main__":
    main()
