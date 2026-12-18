#!/usr/bin/env python3
"""Wyvern V6 — Star-Citizen Polaris-Grade Lifting-Body Arrow Courier & Tactical Gunship Builder.

Complete sculptural exterior & material overhaul (Crusader C1 Spirit x RSI Zeus Mk II x Aegis
Vanguard x RSI Polaris granularity) built on Track S5's 4K Paneling PBR Suite & 24-Part 3D
Exterior Greeble Kit (`sc_ext_*`):

  - ZERO olive-green! ZERO tan/cream camo! ZERO toy orange! ZERO clearcoat (`Coat Weight = 0.0`)!
  - Star-Citizen Polaris / Crusader / Aegis Aerospace Palette:
      * Dead-matte to satin-matte (`Roughness 0.50-0.76`, `Coat Weight = 0.0`)
      * Weathered gunship charcoal structural core (`#2B3038`, 4K dark paneling PBR)
      * Dark titanium-slate mid armor (`#3F4754`, 4K paneling PBR)
      * Crisp weathered cool chalk-grey stepped armor carapace (`#848C96`, 4K light paneling PBR)
      * Brushed machined titanium chines & collars + dark mechanical waist recesses (`4K trim`)
      * Razor-thin restrained muted steel-blue tactical accent markings (`#3B5873`)
      * Subtle hooded warm-amber / red / green jewel slit nav lights
  - Sleek Predatory Lifting-Body Arrow Silhouette (~25.5 m L x 22.0 m W x 5.9 m H):
      * Chiseled multi-chine faceted arrow prow sloping cleanly DOWN ahead of the windscreen
        (ZERO duck-bill spoon, ZERO boxy nose, >10 deg unobstructed downward pilot sightline!)
      * Tightly integrated flush canted 2-seat armored cockpit canopy (ZERO center mullion bar!)
      * Stepped dorsal armor carapace over recessed mechanical waist chines & dorsal pipe trench
      * Sculpted twin vectoring main engine shoulder nacelles integrated cleanly into aft fuselage
        flanks with an aerodynamic bypass channel preserving clear daylight into the Port Cargo
        Viewport, plus canted twin stealth vertical stabilizers & recessed 2D polygonal exhausts
      * Sharp swept arrow-gull outer wings with layered overlapping armor plates & exposed 3D
        hydraulic flap actuators
      * Heavy 3D Surface Granularity: 30+ flush-snap `sc_ext_*` 3D greeble GLBs snapped cleanly
        to exact hull/wing/nacelle surface normals!
  - Preserved Realistic Walkable Small-Courier Interior (Deck Z = 0.00 m, Ground Z = -1.45 m):
      * Open rear hydraulic ramp -> Airlock Bay -> Mag-Lock Cargo Hold (clear port viewport!) ->
        Compact Midships Hab & Systems Cabin (flush pull-out S1 Power/Shield/Cooler/Avionics/
        LifeSupport bays, flush Engine-Drive Access Panel w/ valves/gauges/MFD, charcoal-slate
        crew bunk, live grated sub-floor conduit trench) -> 2-Seat Panoramic Cockpit!
  - Exports:
      * `SourceAssets/generated/ships_v6/wyvern_v6/wyvern_v6.glb`
      * `SourceAssets/generated/ships_v6/wyvern_v6/wyvern_v6_report.json` (`SpaceShipSystems.cpp` parity)
"""

from __future__ import annotations

import json
import math
import os
import sys
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

from loc_kit.geom import PROJECT, export_objs_glb  # noqa: E402
from ship_kits.exterior_paneling_kit import (  # noqa: E402
    EXT_KIT_OUT_DIR,
    SC_EXT_SLOTS,
    audit_materials_zero_clearcoat,
    build_sc_exterior_materials,
    make_sc_4k_panel_material,
)
from ship_kits.ship_geom import ShipKitBuilder  # noqa: E402
from ship_kits.ship_materials_lib import (  # noqa: E402
    TY_SHIP_TEX_DIR,
    TY_SLOTS,
    _TY_STENCIL_PX_RECTS,
    _draw_text,
    _fill_rect,
    _save_png_u8,
    _stroke_rect,
    build_tessel_yards_materials,
)
from ship_kits.tessel_yards_kit import (  # noqa: E402
    build_part,
    inspect_glb_materials,
)

WYVERN_V6_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v6", "wyvern_v6")

# Ship-space canonical constants (Blender: +X forward, +Y port/left, -Y starboard/right, +Z up)
GEAR_M = 1.45
BELLY_M = 0.54


# ---------------------------------------------------------------------------
# Shared Track S6A Utilities: 4K Polaris PBR Suite, Flush-Snap GLB Loader & Audits
# ---------------------------------------------------------------------------

def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _hex_to_linear(hex_str: str) -> tuple[float, float, float]:
    h = hex_str.lstrip("#")
    vals = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        lin = c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        vals.append(lin)
    return (vals[0], vals[1], vals[2])


def _zero_all_clearcoat(mat: bpy.types.Material) -> None:
    if not mat.use_nodes or mat.node_tree is None:
        return
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            for k in ("Coat Weight", "Clearcoat", "Sheen Weight"):
                inp = n.inputs.get(k)
                if inp is not None:
                    inp.default_value = 0.0


def _load_image_cached(fpath: str, key: str, colorspace: str = "sRGB", force_reload: bool = False) -> bpy.types.Image | None:
    if not fpath or not os.path.exists(fpath):
        return None
    im = bpy.data.images.get(key)
    if im is not None and force_reload:
        try:
            bpy.data.images.remove(im)
        except Exception:
            pass
        im = None
    if im is None:
        im = bpy.data.images.load(fpath, check_existing=False)
        im.name = key
    try:
        im.colorspace_settings.name = colorspace
    except Exception:
        pass
    return im


def generate_aerospace_stencil_atlas(
    out_path: str,
    callsign: str = "WYVERN // MK-VI",
    sub_label: str = "AEGIS-TESSEL COURIER",
    bg_dark: tuple[int, int, int] = (38, 43, 50),
    bg_light: tuple[int, int, int] = (132, 140, 150),
    accent_bar: tuple[int, int, int] = (59, 88, 115),
    chalk_ink: tuple[int, int, int] = (212, 218, 226),
    dark_ink: tuple[int, int, int] = (32, 37, 44),
    warn_ochre: tuple[int, int, int] = (146, 122, 68),
    teal_cool: tuple[int, int, int] = (68, 112, 132),
    oxide_red: tuple[int, int, int] = (122, 54, 48),
) -> str:
    """Generates a dead-matte weathered Polaris-palette 2048x2048 aerospace stencil atlas (ZERO olive/orange!)."""
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    st = np.zeros((2048, 2048, 3), dtype=np.uint8)
    st[:, :] = bg_dark

    def _plate(key: str, bg, border, headline_col, headline: str, sub: str, stripe_col=None) -> None:
        x0, y0, x1, y1 = _TY_STENCIL_PX_RECTS[key]
        _fill_rect(st, x0, y0, x1, y1, bg)
        _stroke_rect(st, x0 + 8, y0 + 8, x1 - 8, y1 - 8, border, t=6)
        if stripe_col is not None:
            _fill_rect(st, x0 + 20, y0 + 20, x0 + 58, y1 - 20, stripe_col)
            tx = x0 + 84
        else:
            tx = x0 + 40
        _draw_text(st, headline, tx, y0 + 68, scale=7, col=headline_col)
        _fill_rect(st, tx, y0 + 156, x1 - 40, y0 + 164, border)
        _draw_text(st, sub, tx, y0 + 194, scale=5, col=headline_col)

    _plate("tessel_badge",   bg_dark,  accent_bar, chalk_ink, callsign,        sub_label,                 stripe_col=accent_bar)
    _plate("no_step",        bg_light, dark_ink,   dark_ink,  "NO STEP",       "COMPOSITE ARMOR SKIN",    stripe_col=dark_ink)
    _plate("rescue_canopy",  bg_dark,  accent_bar, chalk_ink, "RESCUE >>",     "CANOPY JETTISON RELEASE", stripe_col=warn_ochre)
    _plate("danger_exhaust", bg_dark,  warn_ochre, warn_ochre,"CAUTION",       "VECTOR THRUST EXHAUST",   stripe_col=oxide_red)
    _plate("high_voltage",   bg_dark,  warn_ochre, warn_ochre,"HIGH VOLTAGE",  "MAIN POWER TRUNK BUS",    stripe_col=warn_ochre)
    _plate("cryo_coolant",   bg_dark,  teal_cool,  chalk_ink, "CRYO COOLANT",  "72K PRESSURIZED LINE",    stripe_col=teal_cool)
    _plate("airlock_sign",   bg_dark,  accent_bar, chalk_ink, "AIRLOCK 01",    "PRESSURIZED DECK ACCESS", stripe_col=accent_bar)
    _plate("engine_room",    bg_dark,  accent_bar, chalk_ink, "DRIVE ACCESS",  "THRUSTER MANIFOLD PANEL", stripe_col=warn_ochre)
    _plate("mag_lock",       bg_dark,  accent_bar, chalk_ink, "MAG-LOCK",      "CARGO DECK // SECURED",   stripe_col=accent_bar)
    _plate("tessel_stripe",  bg_light, dark_ink,   dark_ink,  callsign,        "FLIGHTLINE MAINTENANCE",  stripe_col=accent_bar)

    hx0, hy0, hx1, hy1 = _TY_STENCIL_PX_RECTS["hazard_chevrons"]
    yy, xx = np.mgrid[hy0:hy1, hx0:hx1]
    band = ((xx + yy) // 64) % 2
    st[hy0:hy1, hx0:hx1] = np.where(
        band[:, :, None] == 0,
        np.array(warn_ochre, dtype=np.uint8),
        np.array([34, 38, 44], dtype=np.uint8),
    )

    rng = np.random.default_rng(601 if "WYVERN" in callsign else 602)
    grain = rng.normal(0.0, 8.0, size=(2048, 2048, 1))
    scuff_mask = rng.random((256, 256, 1)) > 0.93
    scuff_big = np.repeat(np.repeat(scuff_mask, 8, axis=0), 8, axis=1)
    st_f = st.astype(np.float32) + grain
    st_f = np.where(scuff_big, st_f * 0.76 + np.array(bg_dark, dtype=np.float32) * 0.24, st_f)
    _save_png_u8(out_path, np.clip(st_f, 0, 255).astype(np.uint8))
    return out_path


def _make_matte_solid_shader(
    mat: bpy.types.Material,
    base_rgb: tuple[float, float, float],
    metallic: float,
    r_min: float,
    r_max: float,
    specular: float = 0.30,
    tex_stem: str | None = None,
    uv_scale: float = 0.95,
    normal_strength: float = 0.35,
    ao_strength: float = 0.46,
    edge_wear: float = 0.16,
    bump_strength: float = 0.07,
) -> None:
    """Rebuilds an interior/mechanical material into clean matte-satin weathered alloy (Coat Weight = 0.0!)."""
    mat.use_nodes = True
    mat.diffuse_color = (*base_rgb, 1.0)
    mat.metallic = metallic
    mat.roughness = (r_min + r_max) * 0.5
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (980, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (680, 0)
    bsdf.inputs["Metallic"].default_value = metallic
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    _zero_all_clearcoat(mat)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-960, 0)

    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.location = (-680, -240)
    n1.inputs["Scale"].default_value = 9.5
    n1.inputs["Detail"].default_value = 7.0
    n1.inputs["Roughness"].default_value = 0.66
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    # Optional 2K interior/deck/fabric detail map
    col_img = _load_image_cached(os.path.join(TY_SHIP_TEX_DIR, f"{tex_stem}_col.png"), f"s6a_{tex_stem}_col", "sRGB") if tex_stem else None
    orm_img = _load_image_cached(os.path.join(TY_SHIP_TEX_DIR, f"{tex_stem}_orm.png"), f"s6a_{tex_stem}_orm", "Non-Color") if tex_stem else None
    nor_img = _load_image_cached(os.path.join(TY_SHIP_TEX_DIR, f"{tex_stem}_nor.png"), f"s6a_{tex_stem}_nor", "Non-Color") if tex_stem else None

    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-740, 220)
    mp.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    if col_img is not None:
        tc_img = nt.nodes.new("ShaderNodeTexImage")
        tc_img.location = (-480, 260)
        tc_img.image = col_img
        nt.links.new(mp.outputs["Vector"], tc_img.inputs["Vector"])
        bc = nt.nodes.new("ShaderNodeBrightContrast")
        bc.location = (-220, 260)
        bc.inputs["Bright"].default_value = 0.32
        bc.inputs["Contrast"].default_value = 0.04
        nt.links.new(tc_img.outputs["Color"], bc.inputs["Color"])
        m_base = nt.nodes.new("ShaderNodeMix")
        m_base.data_type = "RGBA"
        m_base.blend_type = "MULTIPLY"
        m_base.clamp_result = True
        m_base.location = (-20, 260)
        m_base.inputs[0].default_value = 0.34
        m_base.inputs[6].default_value = (*base_rgb, 1.0)
        nt.links.new(bc.outputs["Color"], m_base.inputs[7])
        col_sock = m_base.outputs[2]
    else:
        rgb = nt.nodes.new("ShaderNodeRGB")
        rgb.location = (-20, 260)
        rgb.outputs[0].default_value = (*base_rgb, 1.0)
        col_sock = rgb.outputs[0]

    # Geometric AO crevice darkening
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.location = (60, 480)
    ao.inputs["Distance"].default_value = 0.36
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.location = (240, 480)
    ao_r.color_ramp.elements[0].position = 0.18
    ao_r.color_ramp.elements[0].color = (0.14, 0.15, 0.17, 1.0)
    ao_r.color_ramp.elements[1].position = 0.90
    ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.clamp_result = True
    mix_ao.location = (280, 260)
    mix_ao.inputs[0].default_value = ao_strength
    nt.links.new(col_sock, mix_ao.inputs[6])
    nt.links.new(ao_r.outputs["Color"], mix_ao.inputs[7])
    col_sock = mix_ao.outputs[2]

    if edge_wear > 0.01:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (220, 680)
        pt = nt.nodes.new("ShaderNodeMapRange")
        pt.clamp = True
        pt.location = (380, 680)
        pt.inputs["From Min"].default_value = 0.515
        pt.inputs["From Max"].default_value = 0.585
        pt.inputs["To Min"].default_value = 0.0
        pt.inputs["To Max"].default_value = edge_wear
        nt.links.new(geom.outputs["Pointiness"], pt.inputs["Value"])
        mix_ew = nt.nodes.new("ShaderNodeMix")
        mix_ew.data_type = "RGBA"
        mix_ew.clamp_result = True
        mix_ew.location = (480, 260)
        mix_ew.inputs[7].default_value = (0.48, 0.52, 0.56, 1.0)
        nt.links.new(pt.outputs["Result"], mix_ew.inputs[0])
        nt.links.new(col_sock, mix_ew.inputs[6])
        col_sock = mix_ew.outputs[2]

    nt.links.new(col_sock, bsdf.inputs["Base Color"])

    if orm_img is not None:
        to_img = nt.nodes.new("ShaderNodeTexImage")
        to_img.location = (-480, -40)
        to_img.image = orm_img
        nt.links.new(mp.outputs["Vector"], to_img.inputs["Vector"])
        sep_o = nt.nodes.new("ShaderNodeSeparateColor")
        sep_o.location = (-220, -40)
        nt.links.new(to_img.outputs["Color"], sep_o.inputs["Color"])
        r_src = sep_o.outputs["Green"]
    else:
        r_src = n1.outputs["Fac"]

    r_mr = nt.nodes.new("ShaderNodeMapRange")
    r_mr.clamp = True
    r_mr.location = (340, -40)
    r_mr.inputs["From Min"].default_value = 0.25
    r_mr.inputs["From Max"].default_value = 0.80
    r_mr.inputs["To Min"].default_value = r_min
    r_mr.inputs["To Max"].default_value = r_max
    nt.links.new(r_src, r_mr.inputs["Value"])
    nt.links.new(r_mr.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (420, -280)
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.0025
    nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])

    if nor_img is not None and normal_strength > 0.01:
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.location = (-480, -340)
        tn.image = nor_img
        nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (120, -340)
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(tn.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bump.inputs["Normal"])

    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def _build_heatblued_exhaust_shader(mat: bpy.types.Material, soot_level: float = 0.42) -> None:
    """Scorched heat-blued aerospace titanium exhaust alloy (matte-satin, Coat Weight = 0.0!)."""
    mat.use_nodes = True
    mat.metallic = 0.80
    mat.roughness = 0.56
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.80
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.34
    _zero_all_clearcoat(mat)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 5.5
    n.inputs["Detail"].default_value = 7.0
    n.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.22
    cr.elements[0].color = (0.045, 0.045, 0.052, 1.0)
    e1 = cr.elements.new(0.52)
    e1.color = (0.14, 0.16, 0.23, 1.0)
    e2 = cr.elements.new(0.74)
    e2.color = (0.28, 0.21, 0.16, 1.0)
    cr.elements[1].position = 0.90
    cr.elements[1].color = (0.40, 0.43, 0.48, 1.0)
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])

    mix_s = nt.nodes.new("ShaderNodeMix")
    mix_s.data_type = "RGBA"
    mix_s.inputs[0].default_value = soot_level
    mix_s.inputs[7].default_value = (0.04, 0.042, 0.046, 1.0)
    nt.links.new(ramp.outputs["Color"], mix_s.inputs[6])
    nt.links.new(mix_s.outputs[2], bsdf.inputs["Base Color"])

    r_mr = nt.nodes.new("ShaderNodeMapRange")
    r_mr.clamp = True
    r_mr.inputs["From Min"].default_value = 0.2
    r_mr.inputs["From Max"].default_value = 0.8
    r_mr.inputs["To Min"].default_value = 0.46
    r_mr.inputs["To Max"].default_value = 0.74
    nt.links.new(n.outputs["Fac"], r_mr.inputs["Value"])
    nt.links.new(r_mr.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def _build_crystal_canopy_shader(mat: bpy.types.Material, stealth_tint: bool = False) -> None:
    """Dark smoked anti-reflective aerospace canopy outside, 100% reflection-free crystal-clear inside POV!"""
    mat.use_nodes = True
    mat.roughness = 0.04
    mat.metallic = 0.0
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (680, 0)

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (-460, 280)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-460, 80)

    # Exterior: deep smoked charcoal aerospace glass (ZERO milky baby-blue haze!)
    transp_ext = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp_ext.location = (-140, 200)
    transp_ext.inputs["Color"].default_value = (0.34, 0.39, 0.44, 1.0) if not stealth_tint else (0.24, 0.28, 0.34, 1.0)

    # Interior (backfacing looking OUT from pilot seat): 97% crystal-clear optical glass!
    transp_int = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp_int.location = (-140, 340)
    transp_int.inputs["Color"].default_value = (0.94, 0.96, 0.98, 1.0)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.location = (-140, -60)
    glossy.inputs["Color"].default_value = (0.14, 0.18, 0.22, 1.0) if not stealth_tint else (0.11, 0.14, 0.18, 1.0)
    glossy.inputs["Roughness"].default_value = 0.04

    fres = nt.nodes.new("ShaderNodeFresnel")
    fres.location = (-320, -180)
    fres.inputs["IOR"].default_value = 1.48

    f_rng = nt.nodes.new("ShaderNodeMapRange")
    f_rng.clamp = True
    f_rng.location = (-100, -220)
    f_rng.inputs["From Min"].default_value = 0.0
    f_rng.inputs["From Max"].default_value = 1.0
    f_rng.inputs["To Min"].default_value = 0.10 if not stealth_tint else 0.14
    f_rng.inputs["To Max"].default_value = 0.48 if not stealth_tint else 0.56
    nt.links.new(fres.outputs["Fac"], f_rng.inputs["Value"])

    # Exterior shader = dark smoked transparent + crisp subtle dark sky Fresnel reflection
    mix_ext = nt.nodes.new("ShaderNodeMixShader")
    mix_ext.location = (180, 40)
    nt.links.new(f_rng.outputs["Result"], mix_ext.inputs["Fac"])
    nt.links.new(transp_ext.outputs["BSDF"], mix_ext.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_ext.inputs[2])

    # Backfacing (viewing OUT from pilot eye) switches cleanly to ZERO-glare pure crystal transparency!
    mix_side = nt.nodes.new("ShaderNodeMixShader")
    mix_side.location = (360, 140)
    nt.links.new(geom.outputs["Backfacing"], mix_side.inputs["Fac"])
    nt.links.new(mix_ext.outputs["Shader"], mix_side.inputs[1])
    nt.links.new(transp_int.outputs["BSDF"], mix_side.inputs[2])

    # Shadow rays pass straight through glass so daylight naturally illuminates cockpit interior
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (520, 140)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_side.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp_int.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])


def _build_matte_stencil_shader(mat: bpy.types.Material, atlas_path: str) -> None:
    mat.use_nodes = True
    mat.roughness = 0.72
    mat.metallic = 0.04
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.04
    bsdf.inputs["Roughness"].default_value = 0.72
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.24
    _zero_all_clearcoat(mat)

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _load_image_cached(atlas_path, f"s6a_stencil_{os.path.basename(atlas_path)}", "sRGB", force_reload=True)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def build_wyvern_v6_materials(out_dir: str) -> dict[str, bpy.types.Material]:
    """Builds Wyvern V6's Star-Citizen Polaris / Crusader / Aegis 4K paneling PBR suite.

    ZERO olive-green, ZERO tan/cream camo, ZERO toy orange, STRICT Coat Weight = 0.0!
    """
    raw = build_tessel_yards_materials(livery="standard", wear=0.14)
    os.makedirs(out_dir, exist_ok=True)
    stencil_path = generate_aerospace_stencil_atlas(
        os.path.join(out_dir, "wyvern_v6_stencils_atlas.png"),
        callsign="WYVERN // MK-VI",
        sub_label="AEGIS-TESSEL COURIER",
    )

    out_mats: dict[str, bpy.types.Material] = {}
    for slot, src_m in raw.items():
        name = f"WYV6_{slot}"
        old = bpy.data.materials.get(name)
        if old is not None:
            try:
                bpy.data.materials.remove(old)
            except Exception:
                pass
        m = src_m.copy()
        m.name = name
        out_mats[slot] = m

    # === 1. HERO EXTERIOR HULL ARMOR: TRACK S5 4K PANELING PBR (DirectX->OpenGL G-flipped!) ===
    # Calibrated high-contrast RSI Polaris palette (deep gunship charcoal core vs dark titanium-slate
    # vs crisp cool chalk-grey carapace vs unmistakable muted Polaris steel-blue tactical markings!)
    # Primary gunship charcoal (#2B3038) — deep rich dark military aerospace hull
    out_mats["ty_hull_gunmetal"] = make_sc_4k_panel_material(
        "WYV6_ty_hull_gunmetal", "sc_hull_panel_dark_4k",
        tint=(0.36, 0.40, 0.47), uv_scale=0.30,
        rough_min=0.52, rough_max=0.74, metallic_scale=0.92, metallic_bias=0.08,
        specular=0.30, normal_strength=1.24, ao_strength=0.58, edge_wear=0.28, micro_bump=0.07,
    )
    # Dark titanium-slate mid armor (#3F4754) — distinct mid-dark naval aerospace slate
    out_mats["ty_hull_slate"] = make_sc_4k_panel_material(
        "WYV6_ty_hull_slate", "sc_hull_panel_dark_4k",
        tint=(0.64, 0.70, 0.78), uv_scale=0.32,
        rough_min=0.52, rough_max=0.72, metallic_scale=0.95, metallic_bias=0.10,
        specular=0.31, normal_strength=1.20, ao_strength=0.54, edge_wear=0.24, micro_bump=0.07,
    )
    # Crisp weathered cool chalk-grey armor carapace (#848C96) — pops boldly against charcoal core!
    out_mats["ty_hull_ceramic_white"] = make_sc_4k_panel_material(
        "WYV6_ty_hull_ceramic_white", "sc_hull_panel_light_4k",
        tint=(0.74, 0.79, 0.85), uv_scale=0.30,
        rough_min=0.56, rough_max=0.76, metallic_scale=0.72, metallic_bias=0.04,
        specular=0.28, normal_strength=1.18, ao_strength=0.52, edge_wear=0.16, micro_bump=0.07,
    )
    # Razor-thin restrained muted Polaris steel-blue tactical accent (#3B5873) — ZERO olive / ZERO orange!
    out_mats["ty_hull_accent_amber"] = make_sc_4k_panel_material(
        "WYV6_ty_hull_accent_amber", "sc_hull_panel_light_4k",
        tint=(0.17, 0.31, 0.48), uv_scale=0.34,
        rough_min=0.58, rough_max=0.76, metallic_scale=0.42, metallic_bias=0.04,
        specular=0.26, normal_strength=1.05, ao_strength=0.54, edge_wear=0.20, micro_bump=0.06,
    )
    # Recessed mechanical waist chines & intake cavities — 4K hard-surface greeble trim sheet!
    out_mats["ty_armor_carbon"] = make_sc_4k_panel_material(
        "WYV6_ty_armor_carbon", "sc_hull_greeble_trim_4k",
        tint=(0.24, 0.27, 0.32), uv_scale=0.40,
        rough_min=0.64, rough_max=0.82, metallic_scale=0.85, metallic_bias=0.05,
        specular=0.26, normal_strength=1.28, ao_strength=0.62, edge_wear=0.16, micro_bump=0.08,
    )
    # Dark muted oxide-maroon (interior valve wheels / fire-cutout markers ONLY)
    _make_matte_solid_shader(
        out_mats["ty_hull_accent_crimson"], _hex_to_linear("#64322C"),
        metallic=0.12, r_min=0.62, r_max=0.76, specular=0.26, tex_stem="ship_machinery",
    )

    # === 2. MACHINED AEROSPACE ALLOYS (Dull brushed titanium, copper thermal coils, scorched exhausts) ===
    _make_matte_solid_shader(
        out_mats["ty_titanium_bare"], _hex_to_linear("#7D8590"),
        metallic=0.86, r_min=0.40, r_max=0.54, specular=0.36, tex_stem="ship_machinery", uv_scale=1.2,
    )
    _make_matte_solid_shader(
        out_mats["ty_copper_coil"], _hex_to_linear("#8D5A36"),
        metallic=0.82, r_min=0.44, r_max=0.58, specular=0.34, tex_stem="ship_machinery", uv_scale=1.2,
    )
    _make_matte_solid_shader(
        out_mats["ty_brass_fitting"], _hex_to_linear("#86734A"),
        metallic=0.80, r_min=0.44, r_max=0.58, specular=0.34, tex_stem="ship_machinery", uv_scale=1.2,
    )
    _build_heatblued_exhaust_shader(out_mats["ty_titanium_heatblued"], soot_level=0.40)

    # Hydraulic piston chrome rods (strictly tiny actuators, Coat Weight = 0.0!)
    m_ch = out_mats["ty_chrome_rod"]
    m_ch.use_nodes = True
    for n in m_ch.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            n.inputs["Metallic"].default_value = 0.95
            if not n.inputs["Roughness"].is_linked:
                n.inputs["Roughness"].default_value = 0.18
    _zero_all_clearcoat(m_ch)

    # === 3. WALKABLE INTERIOR: CRISP COOL-GRAPHITE / NAVAL-SLATE / CHALK-GREY (ZERO OLIVE!) ===
    _make_matte_solid_shader(
        out_mats["ty_int_wall_light"], _hex_to_linear("#848C96"),
        metallic=0.12, r_min=0.56, r_max=0.72, specular=0.28, tex_stem="ship_interior_wall", uv_scale=0.68,
    )
    _make_matte_solid_shader(
        out_mats["ty_int_wall_mid"], _hex_to_linear("#434C58"),
        metallic=0.34, r_min=0.54, r_max=0.70, specular=0.30, tex_stem="ship_interior_wall", uv_scale=0.75,
    )
    _make_matte_solid_shader(
        out_mats["ty_int_frame_dark"], _hex_to_linear("#232830"),
        metallic=0.46, r_min=0.54, r_max=0.70, specular=0.32, tex_stem="ship_hull_composite", uv_scale=0.82,
    )
    _make_matte_solid_shader(
        out_mats["ty_floor_deck_tile"], _hex_to_linear("#2F353E"),
        metallic=0.44, r_min=0.58, r_max=0.76, specular=0.29, tex_stem="ship_deck_grate", uv_scale=0.92,
    )
    _make_matte_solid_shader(
        out_mats["ty_floor_grate"], _hex_to_linear("#48505B"),
        metallic=0.74, r_min=0.48, r_max=0.66, specular=0.34, tex_stem="ship_deck_grate", uv_scale=1.25,
    )

    # === 4. CONDUITS & COOL-CHARCOAL TACTICAL FABRICS (NO OLIVE BUNK!) ===
    _make_matte_solid_shader(
        out_mats["ty_pipe_power_amber"], _hex_to_linear("#8E5D34"),
        metallic=0.34, r_min=0.54, r_max=0.68, specular=0.30, tex_stem="ship_machinery",
    )
    _make_matte_solid_shader(
        out_mats["ty_pipe_coolant_cyan"], _hex_to_linear("#386578"),
        metallic=0.34, r_min=0.54, r_max=0.68, specular=0.30, tex_stem="ship_machinery",
    )
    _make_matte_solid_shader(
        out_mats["ty_pipe_fuel_red"], _hex_to_linear("#6E3028"),
        metallic=0.28, r_min=0.56, r_max=0.70, specular=0.30, tex_stem="ship_machinery",
    )
    _make_matte_solid_shader(
        out_mats["ty_hazard_yellow"], _hex_to_linear("#967A3E"),
        metallic=0.08, r_min=0.64, r_max=0.78, specular=0.25, tex_stem="ship_hull_composite",
    )
    _make_matte_solid_shader(
        out_mats["ty_hose_rubber"], _hex_to_linear("#191C21"),
        metallic=0.0, r_min=0.80, r_max=0.92, specular=0.18, tex_stem="ship_fabric", uv_scale=2.2, edge_wear=0.04,
    )
    _make_matte_solid_shader(
        out_mats["ty_fabric_seat"], _hex_to_linear("#262C34"),
        metallic=0.0, r_min=0.82, r_max=0.94, specular=0.16, tex_stem="ship_fabric", uv_scale=1.8, edge_wear=0.04,
    )
    # Cool gunship slate-blue woven crew bunk blanket (100% ZERO olive-khaki!)
    _make_matte_solid_shader(
        out_mats["ty_fabric_bunk"], _hex_to_linear("#3A4656"),
        metallic=0.0, r_min=0.84, r_max=0.94, specular=0.14, tex_stem="ship_fabric", uv_scale=1.6, edge_wear=0.04,
    )

    # === 5. CRYSTAL-CLEAR CANOPY GLASS, MATTE STENCILS & RESTRAINED EMISSIVES ===
    _build_crystal_canopy_shader(out_mats["ty_canopy_glass"], stealth_tint=False)
    _build_matte_stencil_shader(out_mats["ty_decal_stencil"], stencil_path)

    for emi_slot, col_rgba, strength in (
        ("ty_emi_amber",    (1.00, 0.44, 0.10, 1.0), 3.6),
        ("ty_emi_ion_blue", (0.18, 0.62, 1.00, 1.0), 5.2),
        ("ty_emi_cyan",     (0.18, 0.80, 0.96, 1.0), 3.8),
        ("ty_emi_warm",     (1.00, 0.90, 0.76, 1.0), 3.4),
    ):
        if emi_slot in out_mats and out_mats[emi_slot].use_nodes:
            for n in out_mats[emi_slot].node_tree.nodes:
                if n.type == "EMISSION":
                    n.inputs["Color"].default_value = col_rgba
                    n.inputs["Strength"].default_value = strength
                elif n.type == "BSDF_PRINCIPLED":
                    if n.inputs.get("Emission Color") is not None:
                        n.inputs["Emission Color"].default_value = col_rgba
                    if n.inputs.get("Emission Strength") is not None:
                        n.inputs["Emission Strength"].default_value = strength

    # Enforce strict Coat Weight == 0.0 on EVERY SINGLE material!
    for m in out_mats.values():
        _zero_all_clearcoat(m)

    return out_mats


def build_ship_sc_greeble_materials(palette: str = "wyvern") -> dict[str, bpy.types.Material]:
    """Builds a ship-calibrated copy of the Track S5 `sc_ext_*` 4K Cycles shader suite
    (strict Coat Weight = 0.0!) so every flush-snap `sc_ext_*` GLB blends seamlessly with
    Wyvern V6's gunship charcoal/chalk-grey OR Shrike V6's dead-matte Have-Glass V stealth skin!"""
    base = build_sc_exterior_materials()
    pfx = "WYV6_SC" if palette == "wyvern" else "SHK6_SC"
    out = dict(base)
    if palette == "wyvern":
        out["sc_ext_armor_dark"] = make_sc_4k_panel_material(
            f"{pfx}_sc_ext_armor_dark", "sc_hull_panel_dark_4k",
            tint=(0.38, 0.42, 0.49), uv_scale=0.34,
            rough_min=0.52, rough_max=0.74, metallic_scale=0.92, metallic_bias=0.08,
            specular=0.30, normal_strength=1.22, ao_strength=0.58, edge_wear=0.28, micro_bump=0.07,
        )
        out["sc_ext_armor_slate"] = make_sc_4k_panel_material(
            f"{pfx}_sc_ext_armor_slate", "sc_hull_panel_dark_4k",
            tint=(0.62, 0.68, 0.76), uv_scale=0.36,
            rough_min=0.52, rough_max=0.72, metallic_scale=0.95, metallic_bias=0.10,
            specular=0.31, normal_strength=1.18, ao_strength=0.54, edge_wear=0.24, micro_bump=0.07,
        )
        out["sc_ext_armor_light"] = make_sc_4k_panel_material(
            f"{pfx}_sc_ext_armor_light", "sc_hull_panel_light_4k",
            tint=(0.74, 0.79, 0.85), uv_scale=0.34,
            rough_min=0.56, rough_max=0.76, metallic_scale=0.74, metallic_bias=0.04,
            specular=0.28, normal_strength=1.16, ao_strength=0.52, edge_wear=0.16, micro_bump=0.07,
        )
        out["sc_ext_armor_stripe_blue"] = make_sc_4k_panel_material(
            f"{pfx}_sc_ext_armor_stripe_blue", "sc_hull_panel_light_4k",
            tint=(0.17, 0.31, 0.48), uv_scale=0.40,
            rough_min=0.58, rough_max=0.76, metallic_scale=0.42, metallic_bias=0.04,
            specular=0.26, normal_strength=1.02, ao_strength=0.54, edge_wear=0.20, micro_bump=0.06,
        )
    else:
        out["sc_ext_armor_dark"] = make_sc_4k_panel_material(
            f"{pfx}_sc_ext_armor_dark", "sc_hull_panel_dark_4k",
            tint=(0.24, 0.27, 0.33), uv_scale=0.38,
            rough_min=0.60, rough_max=0.80, metallic_scale=0.64, metallic_bias=0.04,
            specular=0.26, normal_strength=1.24, ao_strength=0.60, edge_wear=0.26, micro_bump=0.07,
        )
        out["sc_ext_armor_slate"] = make_sc_4k_panel_material(
            f"{pfx}_sc_ext_armor_slate", "sc_hull_panel_dark_4k",
            tint=(0.40, 0.45, 0.53), uv_scale=0.40,
            rough_min=0.56, rough_max=0.76, metallic_scale=0.82, metallic_bias=0.08,
            specular=0.28, normal_strength=1.20, ao_strength=0.56, edge_wear=0.24, micro_bump=0.07,
        )
        out["sc_ext_armor_light"] = make_sc_4k_panel_material(
            f"{pfx}_sc_ext_armor_light", "sc_hull_panel_light_4k",
            tint=(0.50, 0.55, 0.62), uv_scale=0.38,
            rough_min=0.52, rough_max=0.70, metallic_scale=0.92, metallic_bias=0.10,
            specular=0.30, normal_strength=1.14, ao_strength=0.52, edge_wear=0.20, micro_bump=0.06,
        )
        out["sc_ext_armor_stripe_blue"] = make_sc_4k_panel_material(
            f"{pfx}_sc_ext_armor_stripe_blue", "sc_hull_panel_light_4k",
            tint=(0.14, 0.26, 0.42), uv_scale=0.42,
            rough_min=0.58, rough_max=0.76, metallic_scale=0.42, metallic_bias=0.02,
            specular=0.25, normal_strength=1.00, ao_strength=0.54, edge_wear=0.20, micro_bump=0.06,
        )
    # Boost recessed warm-amber Polaris thermal slits slightly so they glow like crisp embers in daylight!
    if "sc_ext_emi_slit_amber" in out and out["sc_ext_emi_slit_amber"].use_nodes:
        for n in out["sc_ext_emi_slit_amber"].node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED" and n.inputs.get("Emission Strength") is not None:
                n.inputs["Emission Strength"].default_value = 9.5
    for m in out.values():
        _zero_all_clearcoat(m)
    return out


# ---------------------------------------------------------------------------
# Track S5 Flush-Snap `sc_ext_*` GLB Loader & Surface-Normal Orientation Helper
# ---------------------------------------------------------------------------

def load_sc_ext_glb_mesh(
    part_id: str,
    sc_mats: dict[str, bpy.types.Material],
    cache: dict[str, bpy.types.Mesh],
    prefix: str = "s6a_sc",
) -> bpy.types.Mesh:
    """Imports a Track S5 `sc_ext_*.glb` once, applies transform, guarantees flush Z_min=0.0,
    and rebinds every material slot to our live 4K Cycles `sc_ext_*` PBR materials (Coat=0.0!)."""
    key = f"{prefix}__{part_id}"
    cached = cache.get(key)
    if cached is not None:
        return cached

    glb_path = os.path.join(EXT_KIT_OUT_DIR, f"{part_id}.glb")
    if not os.path.exists(glb_path):
        raise FileNotFoundError(f"Track S5 greeble GLB missing: {glb_path}")

    existing_objs = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    new_objs = [o for o in bpy.data.objects if o not in existing_objs]
    mesh_objs = [o for o in new_objs if o.type == "MESH"]
    non_mesh = [o for o in new_objs if o.type != "MESH"]

    if not mesh_objs:
        raise RuntimeError(f"No mesh imported from {glb_path}")

    # Bake full world transform into mesh vertices & join if GLB had multiple primitives
    bpy.ops.object.select_all(action="DESELECT")
    for o in mesh_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objs[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(mesh_objs) > 1:
        bpy.ops.object.join()
    merged = bpy.context.view_layer.objects.active
    mesh = merged.data
    mesh.name = key
    mesh.use_fake_user = True

    # Ensure flush Z_min == 0.000 m
    if mesh.vertices:
        min_z = min(v.co.z for v in mesh.vertices)
        if abs(min_z) > 1e-4:
            for v in mesh.vertices:
                v.co.z -= min_z
            mesh.update()

    # Rebind imported placeholder material slots cleanly to live 4K Cycles sc_ext_* shaders!
    for i, slot_mat in enumerate(mesh.materials):
        if slot_mat is None:
            continue
        base_name = slot_mat.name.split(".")[0]
        if base_name in sc_mats:
            mesh.materials[i] = sc_mats[base_name]
        else:
            # Strip leftover clearcoat on any fallback slot
            _zero_all_clearcoat(slot_mat)

    # Remove temporary imported objects & orphan placeholder materials
    bpy.data.objects.remove(merged, do_unlink=True)
    for o in non_mesh:
        try:
            bpy.data.objects.remove(o, do_unlink=True)
        except Exception:
            pass

    cache[key] = mesh
    return mesh


def place_sc_greeble_on_surface(
    scene: bpy.types.Scene,
    mesh: bpy.types.Mesh,
    name: str,
    pos: tuple[float, float, float],
    normal: tuple[float, float, float] = (0.0, 0.0, 1.0),
    forward_hint: tuple[float, float, float] = (1.0, 0.0, 0.0),
    scale: float | tuple[float, float, float] = 1.0,
    sink: float = 0.012,
) -> bpy.types.Object:
    """Places a flush-snap `sc_ext_*` mesh cleanly on ANY sloped hull/wing/nacelle surface.

    Constructs an exact right-handed basis (X=forward along surface, Y=left, Z=outward normal)
    and sinks the Z=0 base skirt by `sink` m into the bevel so ZERO floating gap ever appears!
    """
    z_ax = Vector(normal).normalized()
    f_raw = Vector(forward_hint)
    x_proj = f_raw - z_ax * f_raw.dot(z_ax)
    if x_proj.length < 1e-4:
        alt = Vector((0.0, 1.0, 0.0)) if abs(z_ax.x) > 0.9 else Vector((1.0, 0.0, 0.0))
        x_proj = alt - z_ax * alt.dot(z_ax)
    x_ax = x_proj.normalized()
    y_ax = z_ax.cross(x_ax).normalized()
    x_ax = y_ax.cross(z_ax).normalized()

    rot_m = Matrix((
        (x_ax.x, y_ax.x, z_ax.x),
        (x_ax.y, y_ax.y, z_ax.y),
        (x_ax.z, y_ax.z, z_ax.z),
    ))
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = Vector(pos) - z_ax * sink
    obj.rotation_euler = rot_m.to_euler("XYZ")
    obj.scale = (scale, scale, scale) if isinstance(scale, (int, float)) else scale
    return obj


def audit_cockpit_sightline(
    objs: list[bpy.types.Object],
    eye_pos: tuple[float, float, float],
    yaw_range_deg: tuple[float, float] = (-24.0, +24.0),
    pitch_range_deg: tuple[float, float] = (-6.0, +14.0),
    ignore_mat_substrings: tuple[str, ...] = ("canopy_glass", "glass_clear", "glass_sapphire", "emi_"),
    max_dist: float = 25.0,
) -> dict[str, Any]:
    """Performs a true 3D BVH raycast grid from `pilot_eye` to mathematically prove 100%
    UNOBSTRUCTED forward/downward pilot sightline (ZERO struts, ZERO nose block, ZERO console block!)."""
    bpy.context.view_layer.update()
    bm = bmesh.new()
    for ob in objs:
        if ob.type != "MESH" or ob.data is None:
            continue
        me = ob.data
        mats = [m.name.lower() if m else "" for m in me.materials]
        wm = ob.matrix_world
        # Copy only solid (non-glass, non-HUD-emissive) polygons into BVH
        vert_map: dict[int, bmesh.types.BMVert] = {}
        for poly in me.polygons:
            mname = mats[poly.material_index] if poly.material_index < len(mats) else ""
            if any(sub in mname for sub in ignore_mat_substrings):
                continue
            vlist = []
            for vi in poly.vertices:
                bv = vert_map.get(vi)
                if bv is None:
                    bv = bm.verts.new(wm @ me.vertices[vi].co)
                    vert_map[vi] = bv
                vlist.append(bv)
            try:
                bm.faces.new(vlist)
            except ValueError:
                pass
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bvh = BVHTree.FromBMesh(bm)

    origin = Vector(eye_pos)
    yaw_steps = [-24, -16, -8, 0, +8, +16, +24]
    pitch_steps = [-6, -2, +2, +6, +10, +14]
    yaw_steps = [y for y in yaw_steps if yaw_range_deg[0] <= y <= yaw_range_deg[1]]
    pitch_steps = [p for p in pitch_steps if pitch_range_deg[0] <= p <= pitch_range_deg[1]]

    total_rays = 0
    clear_rays = 0
    center_blocked = []
    blocked_details = []

    for yaw_d in yaw_steps:
        for pitch_d in pitch_steps:
            total_rays += 1
            yr = math.radians(yaw_d)
            pr = math.radians(pitch_d)
            direction = Vector((
                math.cos(pr) * math.cos(yr),
                math.cos(pr) * math.sin(yr),
                math.sin(pr),
            )).normalized()
            hit_loc, _hit_n, _idx, dist = bvh.ray_cast(origin + direction * 0.22, direction, max_dist)
            if hit_loc is None:
                clear_rays += 1
            else:
                rec = {"yaw_deg": yaw_d, "pitch_deg": pitch_d, "dist_m": round(float(dist), 3),
                       "hit": [round(float(hit_loc.x), 2), round(float(hit_loc.y), 2), round(float(hit_loc.z), 2)]}
                blocked_details.append(rec)
                if abs(yaw_d) <= 16 and -2 <= pitch_d <= 10:
                    center_blocked.append(rec)

    bm.free()
    clear_pct = round(100.0 * clear_rays / max(1, total_rays), 1)
    return {
        "eye_pos": list(eye_pos),
        "total_rays": total_rays,
        "clear_rays": clear_rays,
        "clear_pct": clear_pct,
        "center_cone_clear": len(center_blocked) == 0,
        "center_blocked": center_blocked,
        "edge_blocked_count": len(blocked_details) - len(center_blocked),
    }


def audit_scene_clearcoat(objs: list[bpy.types.Object]) -> dict[str, Any]:
    """Audits EVERY material assigned to EVERY ship mesh to verify strict Coat Weight == 0.0!"""
    seen: dict[str, bpy.types.Material] = {}
    for ob in objs:
        if ob.type == "MESH" and ob.data is not None:
            for m in ob.data.materials:
                if m is not None and m.name not in seen:
                    seen[m.name] = m
    return audit_materials_zero_clearcoat(seen)


# ---------------------------------------------------------------------------
# WYVERN V6 SCULPTURAL LIFTING-BODY ARROW FUSELAGE & CANOPY
# ---------------------------------------------------------------------------

def _add_thick_ribbon(
    b: ShipKitBuilder,
    outer_rows: list[list[tuple[float, float, float]]],
    inner_rows: list[list[tuple[float, float, float]]],
    mat: str,
    bucket: str = "heavy",
    cap_start: bool = True,
    cap_end: bool = True,
) -> None:
    if len(outer_rows) < 2 or len(outer_rows) != len(inner_rows):
        return
    closed_secs = [list(o_row) + list(reversed(i_row)) for o_row, i_row in zip(outer_rows, inner_rows)]
    b.loft_sections(closed_secs, mat=mat, bucket=bucket, cap_start=cap_start, cap_end=cap_end, closed_ring=True)


def _v6_half_profile(x: float) -> list[tuple[float, float]]:
    """Sleek Crusader C1 Spirit x RSI Zeus Mk II multi-chine lifting-body half-profile (y >= 0, z).

    Cleanly wraps Wyvern's compact walkable interior (X = -6.80..+8.20, Y = +/-1.80, Z = 0..2.60)
    while tapering forward into a razor-sleek downward-sloping faceted arrow prow (X = +9.25..+13.65)
    giving >10 deg completely unobstructed downward pilot sightline!

      0: belly_cl   (0,      z_bel)
      1: belly_edge (y_bel,  z_bel)
      2: lower_chine(y_low,  z_low)   <-- crisp outward faceted lower lifting-body chine
      3: waist_belt (y_belt, z_belt)  <-- sharp lateral waist chine
      4: shoulder   (y_sh,   z_sh)    <-- inward-tumbled stealth armored upper shoulder
      5: crown_edge (y_cr,   z_cr)    <-- stepped dorsal carapace outer rail
      6: spine_cl   (0,      z_top)
    """
    stations = [
        # x,     y_bel, z_bel, y_low, z_low, y_belt, z_belt, y_sh,  z_sh,  y_cr,  z_cr,  z_top
        (-6.80,  1.48, -0.50,  2.30,  0.16,  2.48,   0.86,   2.06,  2.14,  1.24,  2.74,  2.82),
        (-4.80,  1.56, -0.54,  2.44,  0.18,  2.66,   0.88,   2.18,  2.18,  1.30,  2.78,  2.86),
        (-1.00,  1.58, -0.54,  2.48,  0.18,  2.70,   0.88,   2.22,  2.20,  1.32,  2.80,  2.88),
        (+3.60,  1.52, -0.52,  2.40,  0.18,  2.60,   0.86,   2.14,  2.16,  1.26,  2.78,  2.86),
        (+4.85,  1.42, -0.48,  2.18,  0.16,  2.38,   0.84,   1.86,  2.04,  1.08,  2.68,  2.76),
        (+6.65,  1.16, -0.44,  1.72,  0.12,  1.90,   0.76,   1.42,  1.62,  0.86,  2.24,  2.32),
        (+8.15,  0.96, -0.38,  1.48,  0.10,  1.66,   0.66,   1.18,  1.12,  0.70,  1.46,  1.52),
        # Low-slung downward-sloping RSI Zeus / Crusader arrowhead prow (100% BELOW pilot sightline!)
        (+9.25,  0.86, -0.30,  1.36,  0.08,  1.54,   0.56,   1.04,  0.74,  0.58,  0.78,  0.80),
        (+10.75, 0.68, -0.14,  1.16,  0.14,  1.32,   0.48,   0.86,  0.64,  0.48,  0.68,  0.70),
        (+12.25, 0.44, +0.04,  0.82,  0.20,  0.94,   0.40,   0.60,  0.52,  0.34,  0.55,  0.56),
        (+13.35, 0.22, +0.16,  0.44,  0.26,  0.52,   0.35,   0.34,  0.42,  0.18,  0.44,  0.45),
        (+13.68, 0.14, +0.20,  0.28,  0.28,  0.32,   0.34,   0.22,  0.38,  0.12,  0.40,  0.41),
    ]
    if x <= stations[0][0]:
        st = stations[0]
    elif x >= stations[-1][0]:
        st = stations[-1]
    else:
        st = stations[0]
        for i in range(len(stations) - 1):
            x0, x1 = stations[i][0], stations[i + 1][0]
            if x0 <= x <= x1:
                t = (x - x0) / max(1e-6, x1 - x0)
                st = tuple(_lerp(stations[i][k], stations[i + 1][k], t) for k in range(len(stations[0])))
                break
    _, y_bel, z_bel, y_low, z_low, y_belt, z_belt, y_sh, z_sh, y_cr, z_cr, z_top = st
    return [
        (0.0,    z_bel),
        (y_bel,  z_bel),
        (y_low,  z_low),
        (y_belt, z_belt),
        (y_sh,   z_sh),
        (y_cr,   z_cr),
        (0.0,    z_top),
    ]


def _inset_profile(pts_yz: list[tuple[float, float]], wall_t: float = 0.14) -> list[tuple[float, float]]:
    out: list[tuple[float, float]] = []
    cy, cz = 0.0, 1.16
    for i, (y, z) in enumerate(pts_yz):
        if i == 0:
            out.append((0.0, z + wall_t))
        elif i == len(pts_yz) - 1:
            out.append((0.0, z - wall_t))
        else:
            vy, vz = cy - y, cz - z
            L = max(1e-4, math.hypot(vy, vz))
            ny = max(0.02, y + (vy / L) * wall_t)
            nz = z + (vz / L) * wall_t
            out.append((ny, nz))
    return out


def _build_wyvern_v6_fuselage(b: ShipKitBuilder) -> None:
    """Sculpts Wyvern V6's sleek faceted arrow prow, flush panoramic canopy & stepped dorsal carapace."""
    # ------------------------------------------------------------------
    # A. CHISELED FACETED ARROWHEAD PROW (X = +9.25 -> +13.68, ZERO duck-bill spoon!)
    # ------------------------------------------------------------------
    prow_xs = [9.25, 10.00, 10.75, 11.55, 12.35, 13.10, 13.68]
    prow_secs = []
    for x in prow_xs:
        p = _v6_half_profile(x)
        ring = [(x, y, z) for y, z in p] + [(x, -y, z) for y, z in reversed(p[1:-1])]
        prow_secs.append(ring)
    b.loft_sections(prow_secs, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

    # Stepped Cool Chalk-Grey Faceted Glacis Armor Plates flanking a recessed dark center sensor trough!
    for sy in (-1.0, 1.0):
        # Outer chalk-grey swept prow carapace cheek plate
        gl_o, gl_i = [], []
        for x in (9.28, 10.65, 12.15, 13.25):
            p = _v6_half_profile(x)
            ri = [(x, sy * (p[5][0] * 0.34), p[6][1] + 0.006),
                  (x, sy * (p[4][0] * 0.96), p[4][1] + 0.006),
                  (x, sy * (p[3][0] * 0.98), p[3][1] + 0.008)]
            ro = [(x, sy * (p[5][0] * 0.36), p[6][1] + 0.044),
                  (x, sy * (p[4][0] * 1.01), p[4][1] + 0.048),
                  (x, sy * (p[3][0] * 1.02), p[3][1] + 0.028)]
            if sy < 0:
                ri.reverse()
                ro.reverse()
            gl_i.append(ri)
            gl_o.append(ro)
        _add_thick_ribbon(b, gl_o, gl_i, mat="ty_hull_ceramic_white", bucket="plate")

        # Razor-thin Muted Polaris Steel-Blue Tactical Accent Chevron along prow chine shoulder!
        st_o, st_i = [], []
        for x in (9.55, 11.20, 12.60):
            p = _v6_half_profile(x)
            y_a, z_a = _lerp(p[4][0], p[3][0], 0.25), _lerp(p[4][1], p[3][1], 0.25)
            y_b, z_b = _lerp(p[4][0], p[3][0], 0.62), _lerp(p[4][1], p[3][1], 0.62)
            ri = [(x, sy * (y_a + 0.036), z_a + 0.025), (x, sy * (y_b + 0.032), z_b + 0.015)]
            ro = [(x, sy * (y_a + 0.058), z_a + 0.036), (x, sy * (y_b + 0.054), z_b + 0.026)]
            if sy < 0:
                ri.reverse()
                ro.reverse()
            st_i.append(ri)
            st_o.append(ro)
        _add_thick_ribbon(b, st_o, st_i, mat="ty_hull_accent_amber", bucket="fine")

        # Machined brushed-titanium sharp lateral prow leading chine blade!
        b.beam((9.30, sy * 1.56, 0.56), (11.55, sy * 1.14, 0.44), 0.056, 0.072, "ty_titanium_bare", bucket="mech")
        b.beam((11.55, sy * 1.14, 0.44), (13.68, sy * 0.34, 0.34), 0.048, 0.062, "ty_titanium_bare", bucket="mech")

        # Tucked recessed lower cheek weapon alcove framing underslung chin autocannons!
        b.chamfer_box((10.05, sy * 0.86, -0.06), (1.65, 0.50, 0.38), cut=0.05, mat="ty_armor_carbon", bucket="heavy")
        # Crisp faded WYVERN // MK-VI nose squadron stencil on lower prow cheek
        b.stencil_quad((10.95, sy * 1.24, 0.32), 0.86, 0.20, region="tessel_badge",
                       facing="+Y" if sy > 0 else "-Y", yaw_z=sy * -0.22)

    # Chiseled Blunt-Beveled Machined Titanium Arrowhead Nose Bumper Cap (X = +13.30 -> +13.84)
    b.loft_sections([
        [(13.28, -0.46, 0.22), (13.28, +0.46, 0.22), (13.28, +0.36, 0.46), (13.28, -0.36, 0.46)],
        [(13.72, -0.28, 0.24), (13.72, +0.28, 0.24), (13.72, +0.22, 0.41), (13.72, -0.22, 0.41)],
        [(13.86, -0.18, 0.27), (13.86, +0.18, 0.27), (13.86, +0.14, 0.36), (13.86, -0.14, 0.36)],
    ], mat="ty_titanium_bare", bucket="heavy")

    # Recessed Dark-Carbon Center Prow Sensor Spine & Lower Ventral Chin EO/IR Cradle!
    b.loft_sections([
        [(9.28, -0.18, 0.78), (9.28, +0.18, 0.78), (9.28, +0.15, 0.81), (9.28, -0.15, 0.81)],
        [(11.40, -0.14, 0.62), (11.40, +0.14, 0.62), (11.40, +0.11, 0.65), (11.40, -0.11, 0.65)],
        [(13.30, -0.09, 0.43), (13.30, +0.09, 0.43), (13.30, +0.07, 0.45), (13.30, -0.07, 0.45)],
    ], mat="ty_armor_carbon", bucket="mech")
    b.chamfer_box((11.15, 0.0, -0.02), (1.35, 0.92, 0.24), cut=0.06, mat="ty_armor_carbon", bucket="heavy")

    # ------------------------------------------------------------------
    # B. COCKPIT TUB LOWER HULL SHELL (X = +4.85 -> +9.25, OPEN ABOVE SILL!)
    # ------------------------------------------------------------------
    cockpit_xs = [4.85, 5.65, 6.65, 7.55, 8.40, 9.25]
    ck_out, ck_in = [], []
    for x in cockpit_xs:
        p = _v6_half_profile(x)
        pi = _inset_profile(p, wall_t=0.14)
        o_u = [(x, -p[3][0], p[3][1]), (x, -p[2][0], p[2][1]), (x, -p[1][0], p[1][1]),
               (x, p[0][0], p[0][1]),
               (x, p[1][0], p[1][1]), (x, p[2][0], p[2][1]), (x, p[3][0], p[3][1])]
        i_u = [(x, -pi[3][0], pi[3][1]), (x, -pi[2][0], pi[2][1]), (x, -pi[1][0], pi[1][1]),
               (x, pi[0][0], pi[0][1]),
               (x, pi[1][0], pi[1][1]), (x, pi[2][0], pi[2][1]), (x, pi[3][0], pi[3][1])]
        ck_out.append(o_u)
        ck_in.append(i_u)
    _add_thick_ribbon(b, ck_out, ck_in, mat="ty_hull_gunmetal", bucket="heavy")

    # Stepped Cool Chalk-Grey Cockpit Cheek Armor + Brushed-Titanium Chine Rail + RESCUE Stencils!
    for sy in (-1.0, 1.0):
        ch_o, ch_i = [], []
        for x in [4.90, 6.45, 7.95, 9.20]:
            p = _v6_half_profile(x)
            y2, z2 = p[2]
            y3, z3 = p[3]
            ym, zm = _lerp(y2, y3, 0.16), _lerp(z2, z3, 0.16)
            pts_o = [(x, sy * (ym + 0.055), zm), (x, sy * (y3 + 0.056), z3 + 0.015)]
            pts_i = [(x, sy * (ym + 0.010), zm), (x, sy * (y3 + 0.010), z3)]
            if sy < 0:
                pts_o.reverse()
                pts_i.reverse()
            ch_o.append(pts_o)
            ch_i.append(pts_i)
        _add_thick_ribbon(b, ch_o, ch_i, mat="ty_hull_ceramic_white", bucket="plate")
        b.stencil_quad((7.25, sy * 1.84, 0.46), 0.64, 0.16, region="rescue_canopy",
                       facing="+Y" if sy > 0 else "-Y", yaw_z=sy * -0.18)
        b.beam((4.90, sy * 2.40, 0.84), (9.22, sy * 1.56, 0.56), 0.068, 0.095, "ty_hull_slate", bucket="mech")
        b.beam((4.92, sy * 2.44, 0.78), (9.22, sy * 1.59, 0.51), 0.026, 0.036, "ty_hull_accent_amber", bucket="fine")

    # ------------------------------------------------------------------
    # C. TIGHTLY INTEGRATED FLUSH CANTED 2-SEAT ARMORED COCKPIT CANOPY (X = +9.25 -> +4.85)
    #    ZERO center mullion bar! Wide pushed-outboard A-pillars & high roof brow for 100%
    #    UNOBSTRUCTED >110 deg H x >36 deg V panoramic pilot sightline!
    # ------------------------------------------------------------------
    c_sill_r = [(9.25, 1.48, 0.56), (8.15, 1.62, 0.66), (6.65, 1.84, 0.76), (5.55, 2.12, 0.82), (4.85, 2.34, 0.84)]
    c_mid_r  = [(9.20, 1.04, 0.74), (8.10, 1.24, 1.18), (6.60, 1.44, 1.66), (5.55, 1.68, 1.94), (4.85, 1.86, 2.04)]
    c_top_r  = [(9.14, 0.62, 0.80), (8.02, 0.76, 1.58), (6.52, 0.90, 2.26), (5.50, 1.02, 2.54), (4.85, 1.08, 2.68)]

    def _mir(rail):
        return [(x, -y, z) for x, y, z in rail]

    c_sill_l, c_mid_l, c_top_l = _mir(c_sill_r), _mir(c_mid_r), _mir(c_top_r)

    # Sleek beveled dark gunship canopy frame beams (slimmed forward A-pillars -> razor sharp look & wide POV!)
    for rail, w_rib in (
        (c_sill_r, 0.092), (c_sill_l, 0.092),
        (c_mid_r,  0.056), (c_mid_l,  0.056),
        (c_top_r,  0.068), (c_top_l,  0.068),
    ):
        for i in range(len(rail) - 1):
            b.beam(rail[i], rail[i + 1], w_rib, w_rib, "ty_hull_gunmetal", bucket="heavy")
            b.beam(rail[i], rail[i + 1], w_rib * 0.45, w_rib * 1.14, "ty_titanium_bare", bucket="mech")

    # Transverse structural hoops strictly at nose foot (idx 0) and AFT of pilot eye (idx 2, 3, 4)!
    for idx, thick in ((0, 0.072), (2, 0.090), (3, 0.125), (4, 0.165)):
        hoop = [c_sill_l[idx], c_mid_l[idx], c_top_l[idx], c_top_r[idx], c_mid_r[idx], c_sill_r[idx]]
        for k in range(len(hoop) - 1):
            b.beam(hoop[k], hoop[k + 1], thick, thick * 1.12, "ty_hull_gunmetal", bucket="heavy")

    # Stepped Cool Chalk-Grey & Dark Slate Armored Canopy Roof Brow blending smoothly into dorsal spine (idx 2..4)!
    cowl_o, cowl_i = [], []
    for idx in (2, 3, 4):
        pt = c_top_r[idx]
        z_cl = pt[2] + (0.09 if idx >= 3 else 0.05)
        cowl_o.append([(pt[0], -pt[1] - 0.05, pt[2] + 0.02), (pt[0], 0.0, z_cl + 0.07), (pt[0], pt[1] + 0.05, pt[2] + 0.02)])
        cowl_i.append([(pt[0], -pt[1] + 0.02, pt[2] - 0.06), (pt[0], 0.0, z_cl - 0.06), (pt[0], pt[1] - 0.02, pt[2] - 0.06)])
    _add_thick_ribbon(b, cowl_o, cowl_i, mat="ty_hull_slate", bucket="plate")

    # Solid armored lower side cheeks & aft canopy shoulder fairings (dark interior liner, stepped slate/chalk exterior!)
    for sgn in (-1.0, 1.0):
        sr = c_sill_r if sgn > 0 else c_sill_l
        mr = c_mid_r if sgn > 0 else c_mid_l
        tr = c_top_r if sgn > 0 else c_top_l
        # Lower sill-to-mid solid cheek (idx 1..4; idx 0..1 has narrow angular lower cheek viewport!)
        lo_o, lo_i = [], []
        for idx in (0, 1, 2, 3, 4):
            row_o = [sr[idx], mr[idx]]
            row_i = [(p[0], p[1] - sgn * 0.10, p[2] - 0.03) for p in row_o]
            if sgn < 0:
                row_o.reverse()
                row_i.reverse()
            lo_o.append(row_o)
            lo_i.append(row_i)
        _add_thick_ribbon(b, lo_o, lo_i, mat="ty_int_frame_dark", bucket="plate")

        # Stepped dark titanium-slate outer cheek armor applique (strictly exterior)
        ext_o, ext_i = [], []
        for idx in (1, 2, 3):
            row_i = [(p[0], p[1] + sgn * 0.008, p[2]) for p in (sr[idx], mr[idx])]
            row_o = [(p[0], p[1] + sgn * 0.048, p[2] + 0.01) for p in (sr[idx], mr[idx])]
            if sgn < 0:
                row_i.reverse()
                row_o.reverse()
            ext_i.append(row_i)
            ext_o.append(row_o)
        _add_thick_ribbon(b, ext_o, ext_i, mat="ty_hull_slate", bucket="plate")

        # Aft solid armored upper cheek behind pilot eye hoop (idx 2..4)
        hi_o, hi_i = [], []
        for idx in (2, 3, 4):
            row_o = [mr[idx], tr[idx]]
            row_i = [(p[0], p[1] - sgn * 0.10, p[2] - 0.04) for p in row_o]
            if sgn < 0:
                row_o.reverse()
                row_i.reverse()
            hi_o.append(row_o)
            hi_i.append(row_i)
        _add_thick_ribbon(b, hi_o, hi_i, mat="ty_hull_ceramic_white", bucket="plate")

    # Crystal-Clear Smoked Armored Panoramic Windscreen & Side Flight Viewports (idx 0..2)
    for i in range(2):
        b.loft_sections([
            [c_top_l[i], c_top_r[i], (c_top_r[i][0], c_top_r[i][1], c_top_r[i][2] - 0.016), (c_top_l[i][0], c_top_l[i][1], c_top_l[i][2] - 0.016)],
            [c_top_l[i + 1], c_top_r[i + 1], (c_top_r[i + 1][0], c_top_r[i + 1][1], c_top_r[i + 1][2] - 0.016), (c_top_l[i + 1][0], c_top_l[i + 1][1], c_top_l[i + 1][2] - 0.016)],
        ], mat="ty_canopy_glass", bucket="raw")
        for mr, tr, sgn in ((c_mid_r, c_top_r, 1.0), (c_mid_l, c_top_l, -1.0)):
            b.loft_sections([
                [mr[i], tr[i], (tr[i][0], tr[i][1] - sgn * 0.012, tr[i][2] - 0.010), (mr[i][0], mr[i][1] - sgn * 0.012, mr[i][2] - 0.010)],
                [mr[i + 1], tr[i + 1], (tr[i + 1][0], tr[i + 1][1] - sgn * 0.012, tr[i + 1][2] - 0.010), (mr[i + 1][0], mr[i + 1][1] - sgn * 0.012, mr[i + 1][2] - 0.010)],
            ], mat="ty_canopy_glass", bucket="raw")

    # ------------------------------------------------------------------
    # D. HOLLOW MULTI-CHINE MIDSHIPS FUSELAGE SHELL (X = -6.80 -> +4.85)
    # ------------------------------------------------------------------
    mid_xs = [-6.80, -5.00, -3.50, -2.10, -0.50, +1.50, +3.60, +4.85]

    def _sector_strip(xs, idx_list, flip_y=False, mat="ty_hull_gunmetal", bucket="heavy", wall_t=0.14):
        out_r, in_r = [], []
        sgn = -1.0 if flip_y else 1.0
        for x in xs:
            p = _v6_half_profile(x)
            pi = _inset_profile(p, wall_t=wall_t)
            o_row = [(x, sgn * p[k][0], p[k][1]) for k in idx_list]
            i_row = [(x, sgn * pi[k][0], pi[k][1]) for k in idx_list]
            if flip_y:
                o_row.reverse()
                i_row.reverse()
            out_r.append(o_row)
            in_r.append(i_row)
        _add_thick_ribbon(b, out_r, in_r, mat=mat, bucket=bucket)

    # Armored Lifting-Body Belly & Lower Stealth Chines
    belly_o, belly_i = [], []
    for x in mid_xs:
        p = _v6_half_profile(x)
        pi = _inset_profile(p, wall_t=0.14)
        belly_o.append([
            (x, -p[3][0], p[3][1]), (x, -p[2][0], p[2][1]), (x, -p[1][0], p[1][1]),
            (x, p[0][0], p[0][1]),
            (x, p[1][0], p[1][1]), (x, p[2][0], p[2][1]), (x, p[3][0], p[3][1]),
        ])
        belly_i.append([
            (x, -pi[3][0], pi[3][1]), (x, -pi[2][0], pi[2][1]), (x, -pi[1][0], pi[1][1]),
            (x, pi[0][0], pi[0][1]),
            (x, pi[1][0], pi[1][1]), (x, pi[2][0], pi[2][1]), (x, pi[3][0], pi[3][1]),
        ])
    _add_thick_ribbon(b, belly_o, belly_i, mat="ty_hull_gunmetal", bucket="heavy")

    # Starboard continuous wall + Port wall split cleanly around Port Cargo Viewport (X = -3.50 .. -2.10!)
    _sector_strip(mid_xs, [3, 4, 5], flip_y=True, mat="ty_hull_gunmetal", bucket="heavy")
    _sector_strip([-6.80, -5.00, -3.50], [3, 4, 5], flip_y=False, mat="ty_hull_gunmetal", bucket="heavy")
    _sector_strip([-2.10, -0.50, +1.50, +3.60, +4.85], [3, 4, 5], flip_y=False, mat="ty_hull_gunmetal", bucket="heavy")
    vp_hdr_o, vp_hdr_i = [], []
    for x in (-3.50, -2.10):
        p = _v6_half_profile(x)
        pi = _inset_profile(p, wall_t=0.14)
        vp_hdr_o.append([(x, p[4][0], p[4][1]), (x, p[5][0], p[5][1])])
        vp_hdr_i.append([(x, pi[4][0], pi[4][1]), (x, pi[5][0], pi[5][1])])
    _add_thick_ribbon(b, vp_hdr_o, vp_hdr_i, mat="ty_hull_gunmetal", bucket="heavy")
    outer_vp = [(-0.78, -0.52), (0.78, -0.52), (0.78, 0.52), (-0.78, 0.52)]
    inner_vp = [(-0.62, -0.38), (0.62, -0.38), (0.62, 0.38), (-0.62, 0.38)]
    b.hollow_frame_extrude(outer_vp, inner_vp, 1.05, axis="Y", center=(-2.80, 2.02, 1.48), mat="ty_hull_gunmetal", bucket="heavy")

    # Continuous Dorsal Roof Deck (X = -6.80 -> +4.85)
    roof_o, roof_i = [], []
    for x in mid_xs:
        p = _v6_half_profile(x)
        pi = _inset_profile(p, wall_t=0.14)
        roof_o.append([(x, p[5][0], p[5][1]), (x, p[6][0], p[6][1]), (x, -p[5][0], p[5][1])])
        roof_i.append([(x, pi[5][0], pi[5][1]), (x, pi[6][0], pi[6][1]), (x, -pi[5][0], pi[5][1])])
    _add_thick_ribbon(b, roof_o, roof_i, mat="ty_hull_gunmetal", bucket="heavy")

    # ------------------------------------------------------------------
    # E. DRAMATIC STEPPED POLARIS DORSAL ARMOR CARAPACE FRAMING RECESSED SPINE TRENCH!
    #    Raised +16 cm stepped lateral armor shoulders frame a TRUE 3D RECESSED central
    #    dorsal channel (Y = -0.54..+0.54) where pipes, trusses & amber slits sit BELOW the rim!
    # ------------------------------------------------------------------
    for sy in (-1.0, 1.0):
        # Twin raised lateral dorsal armor carapace plates flanking the carved central spine trench!
        for x0, x1, mat_p in (
            (+2.25, +4.75, "ty_hull_slate"),
            (-1.20, +2.10, "ty_hull_ceramic_white"),
            (-4.40, -1.35, "ty_hull_ceramic_white"),
            (-6.75, -4.55, "ty_hull_slate"),
        ):
            po, pi = [], []
            for x in (x0, (x0 + x1) * 0.5, x1):
                p = _v6_half_profile(x)
                y5, z5 = p[5]
                y4, z4 = p[4]
                y_in = 0.54
                z_in = _lerp(p[6][1], z5, y_in / max(0.1, y5))
                ri = [(x, sy * y_in, z_in + 0.008), (x, sy * (y5 * 1.02), z5 + 0.010), (x, sy * (y4 * 0.94), z4 + 0.14)]
                ro = [(x, sy * (y_in + 0.05), z_in + 0.145), (x, sy * (y5 * 1.06), z5 + 0.135), (x, sy * (y4 * 0.99), z4 + 0.19)]
                if sy < 0:
                    ri.reverse()
                    ro.reverse()
                pi.append(ri)
                po.append(ro)
            _add_thick_ribbon(b, po, pi, mat=mat_p, bucket="plate")

        # Recessed Dark Mechanical Waist Chine Trench along mid-hull flanks (X = -6.65 .. +4.60, Z = +0.78 .. +1.28)
        b.box((-1.00, sy * 2.58, 0.94), (11.10, 0.16, 0.34), "ty_armor_carbon", bucket="mech")
        # Stepped Cool Chalk-Grey & Slate Upper Shoulder Armor Appliques above recessed waist!
        segs = [
            (-6.65, -3.62, "ty_hull_slate"),
            (-1.95, +1.55, "ty_hull_ceramic_white"),
            (+1.70, +4.65, "ty_hull_slate"),
        ] if sy > 0 else [
            (-6.65, -3.50, "ty_hull_slate"),
            (-3.35, +1.55, "ty_hull_ceramic_white"),
            (+1.70, +4.65, "ty_hull_slate"),
        ]
        for x0, x1, m_panel in segs:
            so, si = [], []
            for x in (x0, x1):
                p = _v6_half_profile(x)
                y3, z3 = p[3]
                y4, z4 = p[4]
                y5, z5 = p[5]
                ya, za = _lerp(y3, y4, 0.28), _lerp(z3, z4, 0.28)
                pts_i = [(x, sy * (ya + 0.012), za), (x, sy * (y4 + 0.012), z4), (x, sy * (y5 + 0.012), z5 - 0.04)]
                pts_o = [(x, sy * (ya + 0.072), za + 0.02), (x, sy * (y4 + 0.078), z4 + 0.01), (x, sy * (y5 + 0.062), z5 - 0.02)]
                if sy < 0:
                    pts_i.reverse()
                    pts_o.reverse()
                so.append(pts_o)
                si.append(pts_i)
            _add_thick_ribbon(b, so, si, mat=m_panel, bucket="plate")

        # Razor-thin Muted Steel-Blue Tactical Flank Accent Line + Brushed Titanium Rub-Rail!
        b.box((-0.95, sy * 2.72, 0.88), (10.90, 0.055, 0.095), "ty_hull_slate", bucket="mech")
        b.box((-0.95, sy * 2.75, 0.80), (10.50, 0.028, 0.036), "ty_hull_accent_amber", bucket="fine")
        b.box((-0.95, sy * 2.74, 0.96), (10.60, 0.024, 0.026), "ty_titanium_bare", bucket="fine")

        # Crisp faded Polaris-style squadron markings on upper flanks
        b.stencil_quad((+3.10, sy * 2.42, 1.62), 1.38, 0.32, region="tessel_badge", facing="+Y" if sy > 0 else "-Y")
        b.stencil_quad((-5.20, sy * 2.38, 1.56), 1.16, 0.26, region="tessel_stripe", facing="+Y" if sy > 0 else "-Y")

        # Low Armored Ventral Landing-Gear Sponsons (tucked cleanly BELOW Port Cargo Viewport Z < +0.56!)
        spon_secs = [
            [(+1.45, sy * 2.16, -0.34), (+1.45, sy * 2.86, -0.26), (+1.45, sy * 2.74, +0.34), (+1.45, sy * 2.20, +0.52)],
            [(-0.35, sy * 2.24, -0.44), (-0.35, sy * 3.58, -0.34), (-0.35, sy * 3.46, +0.44), (-0.35, sy * 2.32, +0.66)],
            [(-3.65, sy * 2.24, -0.44), (-3.65, sy * 3.66, -0.34), (-3.65, sy * 3.52, +0.46), (-3.65, sy * 2.32, +0.68)],
            [(-5.45, sy * 2.10, -0.36), (-5.45, sy * 2.94, -0.24), (-5.45, sy * 2.82, +0.38), (-5.45, sy * 2.18, +0.56)],
        ]
        if sy < 0:
            spon_secs = [list(reversed(s)) for s in spon_secs]
        b.loft_sections(spon_secs, mat="ty_hull_gunmetal", bucket="heavy")
        b.chamfer_box((-2.00, sy * 2.96, +0.56), (3.60, 0.88, 0.11), cut=0.05, mat="ty_hull_slate", bucket="plate")
        b.beam((-0.25, sy * 3.60, +0.10), (-3.75, sy * 3.68, +0.10), 0.075, 0.12, "ty_titanium_bare", bucket="mech")

    # Aft Armored Cargo Bay Portal Collar & Rear Ramp Overhang Hood (X = -6.80 -> -7.55)
    aft_out = [(-2.26, 0.14), (2.26, 0.14), (2.46, 0.86), (2.08, 2.14), (1.28, 2.80), (-1.28, 2.80), (-2.08, 2.14), (-2.46, 0.86)]
    aft_in  = [(-1.58, 0.02), (1.58, 0.02), (1.58, 0.98), (1.52, 2.08), (1.02, 2.66), (-1.02, 2.66), (-1.52, 2.08), (-1.58, 0.98)]
    b.hollow_frame_extrude(aft_out, aft_in, 0.44, axis="X", center=(-6.84, 0.0, 0.0), mat="ty_int_frame_dark", bucket="heavy")
    # Swept aft dorsal ramp-portal visor hood
    b.loft_sections([
        [(-6.60, -1.36, 2.74), (-6.60, +1.36, 2.74), (-6.60, +1.24, 2.88), (-6.60, -1.24, 2.88)],
        [(-7.65, -1.22, 2.64), (-7.65, +1.22, 2.64), (-7.65, +1.10, 2.78), (-7.65, -1.10, 2.78)],
    ], mat="ty_hull_slate", bucket="plate")
    for fy in (-0.80, 0.0, 0.80):
        b.box((-7.38, fy, 2.64), (0.14, 0.34, 0.07), "ty_hull_gunmetal", bucket="mech")
        b.box((-7.42, fy, 2.60), (0.06, 0.26, 0.026), "ty_emi_warm", bucket="raw")


# ---------------------------------------------------------------------------
# 2. SCULPTED TWIN VECTORING ENGINE SHOULDER NACELLES, CANTED TAILS & ARROW WINGS!
# ---------------------------------------------------------------------------

def _wing_z_and_thick(y_abs: float) -> tuple[float, float, float, float]:
    """Exact analytic wing loft surface (x_le, x_te, z_mid, thick) for flush-snap greeble alignment!"""
    stations = [
        (4.75, +1.95, -5.45, +1.56, 0.62),
        (7.45, -0.45, -6.15, +1.22, 0.42),
        (10.35, -3.25, -6.95, +0.80, 0.22),
    ]
    if y_abs <= stations[0][0]:
        return stations[0][1:]
    if y_abs >= stations[-1][0]:
        return stations[-1][1:]
    for i in range(len(stations) - 1):
        y0, y1 = stations[i][0], stations[i + 1][0]
        if y0 <= y_abs <= y1:
            t = (y_abs - y0) / (y1 - y0)
            return tuple(_lerp(stations[i][k], stations[i + 1][k], t) for k in range(1, 5))
    return stations[-1][1:]


def _build_wyvern_v6_nacelles_wings_and_tails(b: ShipKitBuilder) -> None:
    """Sculpts Crusader/Vanguard/Polaris integrated engine shoulder nacelles, arrow wings & canted fins!"""
    for sy in (-1.0, 1.0):
        # ------------------------------------------------------------------
        # A. INTEGRATED SCULPTED VECTORING ENGINE SHOULDER NACELLES!
        #    Y_center = +/-4.05, X = +2.85 -> -8.85, Z = +0.62 -> +2.42.
        #    Bridged solidly into fuselage fore & aft, creating a dramatic open
        #    aerodynamic bypass channel at X = -1.65..-4.05 preserving Port Viewport daylight!
        # ------------------------------------------------------------------
        ny = sy * 4.05
        nz = 1.52

        def _nac_ring(x: float, ry_in: float, ry_out: float, z_bot: float, z_top: float, ch_t: float = 0.22, ch_b: float = 0.26):
            yi = ny - sy * ry_in
            yo = ny + sy * ry_out
            pts = [
                (x, yi + sy * ch_b, z_bot),
                (x, yo - sy * ch_b, z_bot),
                (x, yo,             z_bot + ch_b * 1.15),
                (x, yo,             z_top - ch_t * 1.25),
                (x, yo - sy * ch_t, z_top),
                (x, yi + sy * ch_t, z_top),
                (x, yi,             z_top - ch_t * 1.25),
                (x, yi,             z_bot + ch_b * 1.15),
            ]
            return pts if sy > 0 else list(reversed(pts))

        nac_secs = [
            _nac_ring(+2.85, 0.56, 0.58, 0.92, 2.08, 0.16, 0.18),
            _nac_ring(+1.80, 0.78, 0.82, 0.70, 2.34, 0.22, 0.24),
            _nac_ring(-1.60, 0.82, 0.88, 0.62, 2.42, 0.24, 0.26),
            _nac_ring(-5.80, 0.84, 0.88, 0.64, 2.40, 0.24, 0.26),
            _nac_ring(-8.35, 0.82, 0.82, 0.74, 2.28, 0.22, 0.22),
            _nac_ring(-8.85, 0.76, 0.74, 0.82, 2.20, 0.20, 0.20),
        ]
        b.loft_sections(nac_secs, mat="ty_hull_gunmetal", bucket="heavy", cap_start=False, cap_end=False)

        # Forward Structural Shoulder Wing-Box Bridge (X = +1.75 -> -1.55, bridging fuselage to nacelle!)
        b.loft_sections([
            [(+1.75, sy * 2.15, 1.56), (+1.75, sy * 3.32, 1.48), (+1.75, sy * 3.32, 2.24), (+1.75, sy * 2.02, 2.44)],
            [(-1.55, sy * 2.22, 1.56), (-1.55, sy * 3.30, 1.50), (-1.55, sy * 3.30, 2.34), (-1.55, sy * 2.08, 2.52)],
        ] if sy > 0 else [
            list(reversed([(+1.75, sy * 2.15, 1.56), (+1.75, sy * 3.32, 1.48), (+1.75, sy * 3.32, 2.24), (+1.75, sy * 2.02, 2.44)])),
            list(reversed([(-1.55, sy * 2.22, 1.56), (-1.55, sy * 3.30, 1.50), (-1.55, sy * 3.30, 2.34), (-1.55, sy * 2.08, 2.52)])),
        ], mat="ty_hull_slate", bucket="heavy")

        # Aft Heavy Structural Engine Pylon & Ramp Flanking Arch (X = -4.05 -> -7.60, keeps X=-2.80 viewport 100% OPEN!)
        b.loft_sections([
            [(-4.05, sy * 2.16, 1.48), (-4.05, sy * 3.28, 1.42), (-4.05, sy * 3.28, 2.34), (-4.05, sy * 2.04, 2.54)],
            [(-7.45, sy * 2.05, 1.48), (-7.45, sy * 3.26, 1.42), (-7.45, sy * 3.26, 2.24), (-7.45, sy * 1.92, 2.46)],
        ] if sy > 0 else [
            list(reversed([(-4.05, sy * 2.16, 1.48), (-4.05, sy * 3.28, 1.42), (-4.05, sy * 3.28, 2.34), (-4.05, sy * 2.04, 2.54)])),
            list(reversed([(-7.45, sy * 2.05, 1.48), (-7.45, sy * 3.26, 1.42), (-7.45, sy * 3.26, 2.24), (-7.45, sy * 1.92, 2.46)])),
        ], mat="ty_hull_slate", bucket="heavy")
        # Auxiliary aft maneuvering vernier nozzle tucked neatly inside aft pylon shoulder!
        b.ring((-7.68, sy * 2.66, 1.92), 0.24, 0.16, 0.34, "ty_titanium_heatblued", segs=22, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((-7.62, sy * 2.66, 1.92), 0.155, 0.08, "ty_emi_ion_blue", segs=20, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))

        # TRUE 3D RECESSED NACELLE MACHINERY TRENCH: Twin raised split chamfered armor coaming
        # shoulders (inboard & outboard at Z = 2.40..2.54) framing a recessed dark trench floor
        # at Z = 2.38 so Warren truss bays, exhaust grilles & warm-amber cooling slits sit FLUSH
        # AND RECESSED BELOW the surrounding nacelle armor rim!
        b.chamfer_box((-3.20, ny - sy * 0.64, 2.46), (9.40, 0.34, 0.14), cut=0.05, mat="ty_hull_ceramic_white", bucket="plate")
        b.chamfer_box((-2.20, ny + sy * 0.68, 2.46), (7.60, 0.34, 0.14), cut=0.05, mat="ty_hull_ceramic_white", bucket="plate")
        b.chamfer_box((+1.55, ny, 2.45), (1.35, 1.24, 0.12), cut=0.06, mat="ty_hull_slate", bucket="plate")
        b.chamfer_box((-7.55, ny - sy * 0.22, 2.41), (1.72, 1.04, 0.10), cut=0.06, mat="ty_hull_accent_amber", bucket="plate")
        # Dark recessed inner trench bed floor lining the nacelle machinery bay
        b.box((-3.25, ny, 2.39), (8.40, 0.98, 0.04), "ty_armor_carbon", bucket="mech")
        # Outboard nacelle armored cheek panel + muted Polaris steel-blue aft collar
        b.chamfer_box((-3.20, ny + sy * 0.89, 1.56), (5.80, 0.08, 0.78), cut=0.05, mat="ty_hull_ceramic_white", bucket="plate")
        b.box((-6.90, ny + sy * 0.90, 1.56), (1.35, 0.07, 0.72), "ty_hull_accent_amber", bucket="plate")
        b.stencil_quad((-7.00, ny + sy * 0.955, 1.58), 0.88, 0.22, region="danger_exhaust", facing="+Y" if sy > 0 else "-Y")

        # Forward Chiseled Raking Stealth Supersonic S-Duct Intake Cowl (overhanging top chisel lip,
        # angled splitter vanes & deep recessed turbine cavity — ZERO flat square grill box!)
        b.loft_sections([
            [(+3.95, ny - sy * 0.48, 2.08), (+3.65, ny + sy * 0.56, 2.04),
             (+2.98, ny + sy * 0.56, 0.96), (+3.16, ny - sy * 0.52, 0.98)],
            [(+2.78, ny - sy * 0.58, 2.12), (+2.78, ny + sy * 0.62, 2.10),
             (+2.78, ny + sy * 0.60, 0.90), (+2.78, ny - sy * 0.58, 0.92)],
        ] if sy > 0 else [
            list(reversed([(+3.95, ny - sy * 0.48, 2.08), (+3.65, ny + sy * 0.56, 2.04),
                           (+2.98, ny + sy * 0.56, 0.96), (+3.16, ny - sy * 0.52, 0.98)])),
            list(reversed([(+2.78, ny - sy * 0.58, 2.12), (+2.78, ny + sy * 0.62, 2.10),
                           (+2.78, ny + sy * 0.60, 0.90), (+2.78, ny - sy * 0.58, 0.92)])),
        ], mat="ty_hull_slate", bucket="heavy", cap_start=False, cap_end=False)
        # Brushed-titanium razor overhanging upper intake brow lip + dark deep cavity + angled diverter vanes
        b.beam((+3.95, ny - sy * 0.48, 2.08), (+3.65, ny + sy * 0.56, 2.04), 0.068, 0.088, "ty_titanium_bare", bucket="mech")
        b.beam((+3.65, ny + sy * 0.56, 2.04), (+2.98, ny + sy * 0.56, 0.96), 0.056, 0.072, "ty_titanium_bare", bucket="mech")
        b.box((+2.92, ny, 1.50), (0.65, 0.96, 0.92), "ty_armor_carbon", bucket="mech")
        for vz in (1.24, 1.52, 1.80):
            b.box((+3.22 + (vz - 1.24) * 0.45, ny, vz), (0.48, 0.94, 0.036), "ty_hull_gunmetal", bucket="mech",
                  rot=(0.0, math.radians(-14.0), 0.0))
        b.compressor_rotor((+2.76, ny, 1.50), radius=0.40, n_blades=16, rot=(0.0, math.pi * 0.5, 0.0))

        # Sculpted Polygonal 2D/Vectoring Main Engine Exhaust Shroud & Scorched Heat-Blued Petals (X = -8.75 -> -9.55)!
        b.hollow_frame_extrude(
            [(-0.76, -0.60), (+0.76, -0.60), (+0.82, 0.0), (+0.74, +0.62), (-0.74, +0.62), (-0.82, 0.0)],
            [(-0.60, -0.44), (+0.60, -0.44), (+0.66, 0.0), (+0.58, +0.46), (-0.58, +0.46), (-0.66, 0.0)],
            0.78, axis="X", center=(-9.14, ny, 1.50), mat="ty_armor_carbon", bucket="heavy",
        )
        # Upper & Lower Angled Vectoring Thrust Paddles (Heat-Blued Scorched Titanium!)
        b.chamfer_box((-9.42, ny, 2.04), (0.64, 1.24, 0.085), cut=0.04, mat="ty_titanium_heatblued", bucket="mech",
                      rot=(0.0, math.radians(-10.0), 0.0))
        b.chamfer_box((-9.42, ny, 0.96), (0.64, 1.24, 0.085), cut=0.04, mat="ty_titanium_heatblued", bucket="mech",
                      rot=(0.0, math.radians(+10.0), 0.0))
        # Side vector actuator linkages flanking nozzle shroud
        for s_link in (-1.0, 1.0):
            b.hydraulic_piston((-8.35, ny + s_link * 0.80, 1.88), (-9.28, ny + s_link * 0.68, 2.02),
                               barrel_r=0.032, barrel_frac=0.56, barrel_mat="ty_hull_slate", collar_mat="ty_titanium_bare")

        # ------------------------------------------------------------------
        # B. CANTED 32-DEG SWEPT TWIN STEALTH VERTICAL STABILIZER FINS!
        #    Mounted cleanly on the OUTBOARD aft shoulder of each engine nacelle
        #    (Y = +/-4.72 -> +/-5.92) so the dorsal nacelle terrace (Y = +/-3.75..4.10)
        #    remains 100% clear for flush-snap cooling slit trenches & chaff dispensers!
        # ------------------------------------------------------------------
        def _vtail_sec(u: float) -> list[tuple[float, float, float]]:
            z = _lerp(2.26, 4.44, u)
            yc = sy * _lerp(4.72, 5.92, u)
            x_le = _lerp(-5.45, -8.85, u)
            x_te = _lerp(-8.75, -10.45, u)
            ht = _lerp(0.145, 0.045, u)
            pts = [
                (x_le, yc, z),
                (_lerp(x_le, x_te, 0.26), yc + sy * ht, z),
                (_lerp(x_le, x_te, 0.78), yc + sy * ht * 0.82, z),
                (x_te, yc, z),
                (_lerp(x_le, x_te, 0.78), yc - sy * ht * 0.82, z),
                (_lerp(x_le, x_te, 0.26), yc - sy * ht, z),
            ]
            return pts if sy > 0 else list(reversed(pts))

        # Non-overlapping contiguous fin bands -> ZERO coplanar Z-fighting!
        b.loft_sections([_vtail_sec(0.0),  _vtail_sec(0.24)], mat="ty_hull_gunmetal",      bucket="plate")
        b.loft_sections([_vtail_sec(0.24), _vtail_sec(0.74)], mat="ty_hull_slate",         bucket="plate")
        b.loft_sections([_vtail_sec(0.74), _vtail_sec(1.00)], mat="ty_hull_accent_amber",  bucket="plate")
        b.beam((-5.48, sy * 4.72, 2.28), (-8.85, sy * 5.92, 4.42), 0.092, 0.125, "ty_titanium_bare", bucket="mech")
        # Compact canted ventral stabilizer strake underneath aft nacelle
        b.loft_sections([
            [(-6.60, sy * 4.18, 0.76), (-8.65, sy * 4.18, 0.76), (-8.65, sy * 4.18, 0.70), (-6.60, sy * 4.18, 0.70)],
            [(-7.55, sy * 4.52, 0.08), (-9.05, sy * 4.52, 0.08), (-9.05, sy * 4.52, 0.04), (-7.55, sy * 4.52, 0.04)],
        ], mat="ty_hull_slate", bucket="mech")

        # ------------------------------------------------------------------
        # C. SHARP SWEPT ARROW-GULL OUTER WINGS (Y = +/-4.75 -> +/-10.95)!
        #    Layered overlapping cool chalk-grey & slate armor plates + recessed flaps!
        # ------------------------------------------------------------------
        def _wsec(y_abs: float, x_le: float, x_te: float, z_mid: float, thick: float) -> list[tuple[float, float, float]]:
            y = sy * y_abs
            ch = x_le - x_te
            x1 = x_le - ch * 0.18
            x2 = x_le - ch * 0.68
            ht = thick * 0.5
            pts = [
                (x_le, y, z_mid - ht * 0.10),
                (x1,   y, z_mid + ht * 0.94),
                (x2,   y, z_mid + ht * 1.00),
                (x_te, y, z_mid + ht * 0.10),
                (x_te, y, z_mid - ht * 0.14),
                (x2,   y, z_mid - ht * 0.86),
                (x1,   y, z_mid - ht * 0.78),
            ]
            return pts if sy > 0 else list(reversed(pts))

        w_secs = [
            _wsec(4.75, +1.95, -5.45, +1.56, 0.62),
            _wsec(7.45, -0.45, -6.15, +1.22, 0.42),
            _wsec(10.35, -3.25, -6.95, +0.80, 0.22),
        ]
        b.loft_sections(w_secs, mat="ty_hull_gunmetal", bucket="heavy")

        # Layered Overlapping Stepped Wing Armor Skins (Chalk-Grey & Mid-Slate + Muted Steel-Blue Tip Stripe!)
        def _wing_skin(y0: float, y1: float, f_le: float, f_te: float, mat_p: str, lift: float = 0.044) -> None:
            po, pi = [], []
            for ya in (y0, y1):
                xle, xte, zm, th = _wing_z_and_thick(ya)
                ch = xle - xte
                xa, xb = xle - ch * f_le, xle - ch * f_te
                zt = zm + th * 0.49
                ri = [(xa, sy * ya, zt + 0.006), (xb, sy * ya, zt + 0.006)]
                ro = [(xa, sy * ya, zt + lift),  (xb, sy * ya, zt + lift * 0.92)]
                if sy < 0:
                    ri.reverse()
                    ro.reverse()
                pi.append(ri)
                po.append(ro)
            _add_thick_ribbon(b, po, pi, mat=mat_p, bucket="plate")

        _wing_skin(4.92, 7.25, 0.16, 0.74, "ty_hull_ceramic_white", lift=0.052)
        _wing_skin(7.45, 9.25, 0.18, 0.72, "ty_hull_slate",         lift=0.044)
        _wing_skin(9.35, 10.22, 0.18, 0.70, "ty_hull_accent_amber", lift=0.036)
        # Forward leading-edge cool chalk-grey armor strake
        _wing_skin(5.10, 9.10, 0.04, 0.15, "ty_hull_slate",         lift=0.032)

        # Brushed-Titanium Razor Leading-Edge Chine along full swept wing!
        b.beam((+1.94, sy * 4.76, 1.54), (-0.45, sy * 7.45, 1.20), 0.105, 0.135, "ty_titanium_bare", bucket="mech")
        b.beam((-0.45, sy * 7.45, 1.20), (-3.25, sy * 10.35, 0.78), 0.085, 0.110, "ty_titanium_bare", bucket="mech")

        # Articulated Recessed Trailing-Edge Flaps (paired with 4 exposed Track S5 wing_flap_actuator_2m!)
        b.loft_sections([
            _wsec(5.25, -5.56, -6.12, 1.48, 0.22),
            _wsec(9.85, -6.82, -7.36, 0.86, 0.12),
        ], mat="ty_hull_slate", bucket="mech")

        # Sharp Faceted Split Arrow Wingtip Blades (Upper Canted Fin + Subtle Lower Keel!)
        wt_up = [
            _wsec(10.30, -3.22, -6.94, 0.80, 0.22),
            _wsec(10.68, -3.65, -7.20, 0.88, 0.15),
            _wsec(10.98, -4.35, -7.55, 1.62, 0.07),
        ]
        b.loft_sections(wt_up, mat="ty_hull_gunmetal", bucket="plate")
        wt_dn = [
            _wsec(10.32, -3.32, -6.90, 0.78, 0.16),
            _wsec(10.76, -3.95, -7.24, 0.24, 0.06),
        ]
        b.loft_sections(wt_dn, mat="ty_hull_slate", bucket="plate")

        # Flush horizontal NO STEP stencil on flat engine nacelle shoulder terrace
        b.stencil_quad((-1.80, ny, 2.49), 0.92, 0.22, region="no_step", facing="+Z")


# ---------------------------------------------------------------------------
# 3. REAR HYDRAULIC RAMP, LANDING GEAR WELLS & MATTE ORDNANCE
# ---------------------------------------------------------------------------

def _build_wyvern_v6_ramp_gear_and_ordnance(b: ShipKitBuilder) -> None:
    """Builds Wyvern V6's open rear hydraulic cargo ramp, landing gear wells & underwing ordnance."""
    x_h, z_h = -6.78, 0.00
    x_g, z_g = -11.12, -GEAR_M
    dx, dz = x_g - x_h, z_g - z_h
    ramp_len = math.hypot(dx, dz)
    ramp_pitch = math.atan2(-dz, -dx)

    b.push_tr(((x_h + x_g) * 0.5, 0.0, (z_h + z_g) * 0.5), (0.0, -ramp_pitch, 0.0))
    b.chamfer_box((0.0, 0.0, -0.065), (ramp_len, 2.38, 0.13), cut=0.03, mat="ty_hull_gunmetal", bucket="heavy")
    n_treads = 9
    for ti in range(n_treads):
        tx = -ramp_len * 0.44 + ti * (ramp_len * 0.88 / (n_treads - 1))
        b.box((tx, 0.0, 0.006), (0.34, 2.02, 0.016), "ty_floor_deck_tile", bucket="plate")
        b.box((tx, 0.0, 0.015), (0.045, 1.94, 0.008), "ty_titanium_bare", bucket="fine")
    for sy in (-1.0, 1.0):
        b.chamfer_box((0.0, sy * 1.12, 0.042), (ramp_len, 0.14, 0.12), cut=0.02, mat="ty_int_frame_dark", bucket="mech")
        b.box((0.0, sy * 1.01, 0.010), (ramp_len - 0.16, 0.055, 0.012), "ty_hazard_yellow", bucket="fine")
        b.box((0.0, sy * 1.06, 0.088), (ramp_len - 0.30, 0.018, 0.018), "ty_emi_amber", bucket="raw")
    b.box((-ramp_len * 0.5 - 0.14, 0.0, -0.026), (0.32, 2.34, 0.048), "ty_titanium_bare", bucket="mech", rot=(0.0, +ramp_pitch * 0.65, 0.0))
    b.pop_xform()

    for sy in (-1.0, 1.0):
        p_top = (-6.82, sy * 1.24, 1.96)
        p_bot = (-8.55, sy * 1.16, -0.48)
        b.clevis_yoke(p_top, rot=(0.0, math.pi * 0.65, 0.0), width=0.20, depth=0.20, pin_r=0.036)
        b.hydraulic_piston(p_top, p_bot, barrel_r=0.068, barrel_frac=0.56, barrel_mat="ty_hull_gunmetal", collar_mat="ty_titanium_bare")

    # Recessed landing gear wells (Nose X=+7.45, Main Sponsons X=-2.20, Y=+/-3.15)
    b.chamfer_box((+7.45, 0.0, -0.38), (1.35, 0.92, 0.18), cut=0.03, mat="ty_armor_carbon", bucket="mech")
    for sy in (-1.0, 1.0):
        b.chamfer_box((+7.45, sy * 0.54, -0.56), (1.18, 0.05, 0.34), cut=0.015, mat="ty_hull_gunmetal", bucket="plate",
                      rot=(sy * math.radians(32.0), 0.0, 0.0))
        b.chamfer_box((-2.20, sy * 3.15, -0.34), (1.92, 1.18, 0.24), cut=0.04, mat="ty_armor_carbon", bucket="heavy")
        for s_door in (-1.0, 1.0):
            b.chamfer_box((-2.20, sy * 3.15 + s_door * 0.60, -0.62), (1.68, 0.065, 0.54), cut=0.02, mat="ty_hull_slate", bucket="plate",
                          rot=(s_door * math.radians(-16.0), 0.0, 0.0))

    # Low-Vis Underwing Tactical Missiles (Cool Chalk-Grey + Muted Steel-Blue Rings — ZERO orange!)
    for sy in (-1.0, 1.0):
        for mx, my, mz in ((-3.35, sy * 6.95, 0.82), (-4.45, sy * 8.65, 0.54)):
            b.cylinder((mx, my, mz), 0.084, 2.10, "ty_hull_ceramic_white", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
            b.lathe([(0.004, 0.32), (0.044, 0.20), (0.084, 0.0)], center=(mx + 1.05, my, mz), segs=20,
                    mat="ty_armor_carbon", bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0), closed=False)
            b.ring((mx + 0.68, my, mz), 0.088, 0.082, 0.13, "ty_hull_accent_amber", segs=20, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
            b.ring((mx + 0.10, my, mz), 0.088, 0.082, 0.10, "ty_hull_slate", segs=20, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((mx - 1.08, my, mz), 0.068, 0.12, "ty_titanium_heatblued", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
            for fi in range(4):
                fa = fi * math.pi * 0.5 + math.pi * 0.25
                b.push_tr((mx - 0.78, my, mz), (fa, 0.0, 0.0))
                b.box((0.0, 0.13, 0.0), (0.32, 0.15, 0.015), "ty_hull_gunmetal", bucket="fine")
                b.pop_xform()


# ---------------------------------------------------------------------------
# 4. PRESERVED COMPACT WALKABLE SMALL-COURIER INTERIOR ENCLOSURES
# ---------------------------------------------------------------------------

def _build_wyvern_v6_interior_enclosures(b: ShipKitBuilder) -> None:
    """Preserves Wyvern's praised compact walkable cabin, flush Drive Access Panel & cockpit floor."""
    b.box((+6.85, 0.0, -0.07), (4.10, 2.50, 0.14), "ty_floor_deck_tile", bucket="heavy")
    b.box((+6.10, 0.0, 0.002), (2.20, 0.76, 0.008), "ty_hull_gunmetal", bucket="fine")
    for sy in (-0.36, 0.36):
        b.box((+6.10, sy, 0.004), (2.10, 0.022, 0.008), "ty_emi_cyan", bucket="raw")
    b.chamfer_box((+6.25, +0.82, 0.44), (0.58, 0.44, 0.88), cut=0.03, mat="ty_int_frame_dark", bucket="heavy")
    b.mfd_quad((+5.96, +0.82, 0.74), 0.34, 0.22, tile="tactical_radar", facing="-X", tilt_x=0.22)

    # Recessed interior alcove framing headers (nested 100% inside hull -> ZERO poke-through!)
    b.box((+1.95, +1.48, 1.95), (4.86, 0.56, 0.18), "ty_int_frame_dark", bucket="heavy")
    b.box((+1.95, -1.48, 1.95), (4.86, 0.56, 0.18), "ty_int_frame_dark", bucket="heavy")
    b.box((-2.55, -1.48, 1.95), (3.76, 0.56, 0.18), "ty_int_frame_dark", bucket="heavy")
    b.box((+1.95, +1.80, 0.96), (4.90, 0.06, 1.94), "ty_armor_carbon", bucket="heavy")
    b.box((+1.95, -1.80, 0.96), (4.90, 0.06, 1.94), "ty_armor_carbon", bucket="heavy")
    b.box((-2.55, -1.80, 0.96), (3.80, 0.06, 1.94), "ty_armor_carbon", bucket="heavy")
    b.box((+1.95, +1.50, -0.07), (4.86, 0.66, 0.14), "ty_floor_deck_tile", bucket="heavy")
    b.box((+1.95, -1.50, -0.07), (4.86, 0.66, 0.14), "ty_floor_deck_tile", bucket="heavy")
    b.box((-2.80, -1.46, -0.07), (4.16, 0.72, 0.14), "ty_floor_deck_tile", bucket="heavy")
    b.box((-2.80, +1.46, -0.07), (4.16, 0.72, 0.14), "ty_floor_deck_tile", bucket="heavy")

    # Fuel tank bulkhead cell
    b.chamfer_box((-0.96, -1.52, 0.94), (0.72, 0.52, 1.88), cut=0.04, mat="ty_int_frame_dark", bucket="heavy")
    for fz in (0.48, 0.94, 1.40):
        b.cylinder((-0.96, -1.50, fz), 0.14, 0.52, "ty_pipe_fuel_red", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((-0.96, -1.50, fz), 0.155, 0.135, 0.04, "ty_titanium_bare", segs=20, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    b.valve_handwheel((-0.96, -1.24, 1.05), radius=0.105, mat="ty_hull_accent_crimson", stem_mat="ty_brass_fitting", rot=(-math.pi * 0.5, 0.0, 0.0))

    # Compact Flush Starboard Engine-Drive Access Panel (manual valves, gauges, MFD — NO oversized engine room!)
    b.chamfer_box((+0.52, -1.54, 0.94), (1.56, 0.50, 1.88), cut=0.04, mat="ty_int_frame_dark", bucket="heavy")
    b.chamfer_box((+0.52, -1.32, 0.56), (1.38, 0.20, 0.74), cut=0.02, mat="ty_hull_gunmetal", bucket="plate")
    b.box((+0.52, -1.28, 1.38), (0.86, 0.10, 0.36), "ty_hull_gunmetal", bucket="mech")
    b.mfd_quad((+0.52, -1.225, 1.38), 0.76, 0.28, tile="engine_manifold", facing="+Y")
    b.stencil_quad((+0.52, -1.225, 1.74), 0.88, 0.16, region="engine_room", facing="+Y")
    b.valve_handwheel((+0.08, -1.22, 0.86), radius=0.115, mat="ty_hull_accent_crimson", stem_mat="ty_brass_fitting", rot=(-math.pi * 0.5, 0.0, 0.0))
    b.valve_handwheel((+0.96, -1.22, 0.86), radius=0.115, mat="ty_pipe_coolant_cyan", stem_mat="ty_brass_fitting", rot=(-math.pi * 0.5, 0.0, 0.0))
    b.toggle_switch_bank((+0.52, -1.22, 0.96), cols=5, rows=2, rot=(0.0, 0.0, math.pi))
    for gx, gmat in ((+0.30, "ty_emi_amber"), (+0.45, "ty_emi_cyan"), (+0.59, "ty_emi_cyan"), (+0.74, "ty_emi_amber")):
        b.pressure_gauge((gx, -1.22, 0.72), radius=0.046, glow_mat=gmat, rot=(-math.pi * 0.5, 0.0, 0.0))
    for pz, pmat in ((0.22, "ty_pipe_power_amber"), (0.34, "ty_pipe_coolant_cyan"), (0.46, "ty_pipe_fuel_red")):
        b.tube((-0.18, -1.28, pz), (+1.22, -1.28, pz), 0.032, pmat, segs=14)
    for cx in (-0.42, +0.78, +1.98, +3.18):
        b.tube((cx - 0.025, +1.25, 0.0), (cx - 0.025, +1.25, 2.06), 0.024, "ty_pipe_power_amber", segs=12)
        b.tube((cx + 0.025, +1.25, 0.0), (cx + 0.025, +1.25, 2.06), 0.022, "ty_pipe_coolant_cyan", segs=12)


# ---------------------------------------------------------------------------
# Kit Mesh Loader / Cache & Spawner
# ---------------------------------------------------------------------------

def _get_kit_mesh(part_id: str, mats: dict[str, bpy.types.Material], cache: dict[str, bpy.types.Mesh]) -> bpy.types.Mesh:
    key = f"wyv6__{part_id}"
    m = cache.get(key)
    if m is not None:
        return m
    obj, _sockets = build_part(part_id, mats=mats, livery="standard")
    mesh = obj.data
    mesh.name = key
    mesh.use_fake_user = True
    bpy.data.objects.remove(obj, do_unlink=True)
    cache[key] = mesh
    return mesh


def _get_airlock_bay_trimmed(mats: dict[str, bpy.types.Material], cache: dict[str, bpy.types.Mesh]) -> bpy.types.Mesh:
    key = "wyv6__ty_int_airlock_ramp_bay_4m__trimmed"
    if key in cache:
        return cache[key]
    src = _get_kit_mesh("ty_int_airlock_ramp_bay_4m", mats, cache)
    mesh = src.copy()
    mesh.name = key
    bm = bmesh.new()
    bm.from_mesh(mesh)
    to_del = [f for f in bm.faces if f.calc_center_median().x > 0.22]
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="FACES")
    bm.to_mesh(mesh)
    bm.free()
    mesh.use_fake_user = True
    cache[key] = mesh
    return mesh


def _spawn_part(
    scene: bpy.types.Scene,
    mesh: bpy.types.Mesh,
    name: str,
    pos: tuple[float, float, float],
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float | tuple[float, float, float] = 1.0,
) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = Vector(pos)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    obj.scale = (scale, scale, scale) if isinstance(scale, (int, float)) else scale
    return obj


# ---------------------------------------------------------------------------
# Assemble Complete Wyvern V6 & Export `SpaceShipSystems.cpp` Report
# ---------------------------------------------------------------------------

def build_wyvern_v6(
    scene: bpy.types.Scene,
    kit_cache: dict[str, bpy.types.Mesh] | None = None,
    sc_mats: dict[str, bpy.types.Material] | None = None,
    export: bool = True,
    out_dir: str = WYVERN_V6_OUT_DIR,
) -> tuple[list[bpy.types.Object], dict[str, Any]]:
    """Assembles Wyvern V6 (Polaris-granularity sleek arrow courier/gunship + 30+ sc_ext_* GLBs + walkable cabin)."""
    os.makedirs(out_dir, exist_ok=True)
    wyv_mats = build_wyvern_v6_materials(out_dir)
    if sc_mats is None:
        sc_mats = build_ship_sc_greeble_materials("wyvern")
    if kit_cache is None:
        kit_cache = {}

    objs: list[bpy.types.Object] = []

    # 1. Sculpted Sleek Lifting-Body Arrow Fuselage, Integrated Nacelles, Arrow Wings & Interior Shells
    b = ShipKitBuilder("wyvern_v6_airframe", slots=TY_SLOTS)
    _build_wyvern_v6_fuselage(b)
    _build_wyvern_v6_nacelles_wings_and_tails(b)
    _build_wyvern_v6_ramp_gear_and_ordnance(b)
    _build_wyvern_v6_interior_enclosures(b)
    airframe_obj = b.finish(wyv_mats)
    objs.append(airframe_obj)

    def place_ty(pid: str, name: str, pos, rot_deg=(0.0, 0.0, 0.0), scale=1.0):
        mesh = _get_airlock_bay_trimmed(wyv_mats, kit_cache) if pid == "__airlock_trimmed__" else _get_kit_mesh(pid, wyv_mats, kit_cache)
        ob = _spawn_part(scene, mesh, f"wyv6_{name}", pos, rot_deg, scale)
        objs.append(ob)
        return ob

    sc_greeble_count = 0

    def place_sc(pid: str, name: str, pos, normal=(0.0, 0.0, 1.0), fwd=(1.0, 0.0, 0.0), scale=1.0, sink=0.012):
        nonlocal sc_greeble_count
        mesh = load_sc_ext_glb_mesh(pid, sc_mats, kit_cache, prefix="wyv6_sc")
        ob = place_sc_greeble_on_surface(scene, mesh, f"wyv6_sc_{name}", pos, normal=normal, forward_hint=fwd, scale=scale, sink=sink)
        objs.append(ob)
        sc_greeble_count += 1
        return ob

    # ==================================================================
    # 2. TRACK S5 3D EXTERIOR SURFACE GRANULARITY (40 RECESSED & RAZOR-FLUSH `sc_ext_*` GLBs!)
    #    ZERO chunky raised bricks! Cutouts/trusses/pipes/RCS sit RECESSED BELOW the surrounding
    #    stepped armor rim, and armor/hatch/radar plates sit razor-flush (2-6 cm proud, Z scaled 0.26-0.46)!
    # ==================================================================
    # A. Carved Central Dorsal Spine Trench (surrounding stepped armor carapace top Z = +2.98;
    #    recessed spine bed Z = +2.86 -> pipe trench & cooling slits sit TRUE 3D RECESSED below rim!)
    place_sc("sc_ext_hardpoint_recess_collar_2m", "dorsal_turret_collar", (+3.15, 0.0, +2.86), (0, 0, 1), (1, 0, 0), (0.72, 0.72, 0.46), sink=0.008)
    place_sc("sc_ext_dorsal_pipe_trench_4m",      "spine_pipe_fwd",       (+0.55, 0.0, +2.86), (0, 0, 1), (1, 0, 0), (0.86, 0.86, 0.44), sink=0.008)
    place_sc("sc_ext_cooling_slit_trench_4m",     "spine_cool_mid",       (-2.75, 0.0, +2.86), (0, 0, 1), (1, 0, 0), (0.80, 0.98, 0.46), sink=0.008)
    place_sc("sc_ext_spine_fairing_ridge_4m",     "spine_fairing_aft",    (-5.55, 0.0, +2.82), (0, 0, 1), (1, 0, 0), (0.64, 0.82, 0.34), sink=0.012)

    # B. Sculpted Twin Engine Nacelles — Recessed Warren Trusses, Warm-Amber Cooling Slits, Vents & Chaff!
    #    All dropped INSIDE the carved nacelle armor coaming rim (floor top Z=2.41, rim top Z=2.53)!
    for sy, tag in ((+1.0, "port"), (-1.0, "stbd")):
        ny = sy * 4.05
        # Recessed dorsal Warren truss cutout bay — top flange FLUSH with surrounding 2.53 armor rim!
        place_sc("sc_ext_truss_cutout_bay_4m",      f"nac_truss_{tag}",  (-3.15, ny, +2.41), (0, 0, 1), (1, 0, 0), (0.72, 0.70, 0.42), sink=0.006)
        # Polaris warm-amber recessed thermal cooling slit trench dropped deep between armor rims!
        place_sc("sc_ext_cooling_slit_trench_4m",   f"nac_slit_{tag}",   (-5.75, sy * 3.84, +2.41), (0, 0, 1), (1, 0, 0), (0.58, 0.68, 0.46), sink=0.006)
        # Dorsal auxiliary exhaust vent grille recessed cleanly inside forward nacelle trench!
        place_sc("sc_ext_vent_exhaust_grille_2m",   f"nac_vent_{tag}",   (-0.20, ny, +2.41), (0, 0, 1), (1, 0, 0), (0.82, 0.78, 0.44), sink=0.006)
        # Chaff / flare countermeasure dispenser recessed flush into aft nacelle blue collar!
        place_sc("sc_ext_chaff_flare_dispenser_1m", f"nac_chaff_{tag}",  (-7.65, sy * 3.82, +2.44), (0, 0, 1), (1, 0, 0), (0.72, 0.72, 0.34), sink=0.038)
        # Forward nacelle outboard louver cheek plate cleanly above & aft of wing-root cannon!
        place_sc("sc_ext_intake_louver_cheek_3m",   f"nac_cheek_{tag}",  (-0.35, ny + sy * 0.87, +1.92), (0, sy, 0), (1, 0, 0), (0.68, 0.54, 0.30), sink=0.042)
        # Aft nacelle lateral RCS quad thruster pocket deeply recessed into hull flank!
        place_sc("sc_ext_rcs_quad_cluster_1m",      f"rcs_aft_{tag}",    (-7.65, ny + sy * 0.85, +1.54), (0, sy, 0), (1, 0, 0), (0.64, 0.64, 0.44), sink=0.068)

    # C. Swept Arrow-Gull Wings — Razor-Flush Glacis Plates, Embedded Flap Actuators & Flush Nav Slits!
    for sy, tag in ((+1.0, "port"), (-1.0, "stbd")):
        w_norm = (0.0, sy * 0.135, 0.991)
        y_g = 6.35
        xle, xte, zm, th = _wing_z_and_thick(y_g)
        # Ultra-low-profile razor-flush stepped glacis armor overlay (3 cm chamfered relief, NOT a slab!)
        place_sc("sc_ext_stepped_glacis_plate_4m", f"wing_glacis_{tag}",
                 ((xle + xte) * 0.50, sy * y_g, zm + th * 0.50 + 0.032),
                 w_norm, (0.76, -sy * 0.65, 0.0), (0.72, 0.68, 0.26), sink=0.032)
        # Exposed hydraulic flap actuators embedded purposefully along trailing flap hinge line!
        for fi, yf in enumerate((6.10, 8.35), start=1):
            xle_f, xte_f, zm_f, th_f = _wing_z_and_thick(yf)
            s_xy = 0.60 if fi == 1 else 0.48
            place_sc("sc_ext_wing_flap_actuator_2m", f"wing_flap_{fi}_{tag}",
                     (xte_f + 0.30, sy * yf, zm_f + th_f * 0.46),
                     w_norm, (1.0, 0.0, 0.0), (s_xy, s_xy, s_xy * 0.58), sink=0.056)
        # Recessed dorsal wing-root linear RCS pocket flush with shoulder bridge!
        place_sc("sc_ext_rcs_linear_bank_2m", f"wing_rcs_{tag}",
                 (+0.45, sy * 2.74, +2.38), (0.0, sy * 0.10, 0.995), (1, 0, 0), (0.68, 0.68, 0.40), sink=0.048)
        # Razor-flush wingtip hooded jewel slit nav light
        place_sc("sc_ext_slit_nav_light_red_green_1m", f"nav_tip_{tag}",
                 (-5.05, sy * 10.42, +0.92), (0.0, sy * 0.15, 0.988), (1, 0, 0), (0.54, 0.54, 0.34), sink=0.030)

    # D. Arrowhead Prow & Flanks — Flush AESA Plates, Deeply Recessed RCS Pockets & Low-Profile Ribs!
    for sy, tag in ((+1.0, "port"), (-1.0, "stbd")):
        # Razor-flush sloped AESA stealth radar panels integrated seamlessly into prow deck!
        place_sc("sc_ext_phased_radar_plate_2m", f"prow_radar_{tag}",
                 (+10.75, sy * 0.54, +0.72), (0.10, sy * 0.08, 0.99), (1, 0, 0), (0.62, 0.46, 0.24), sink=0.034)
        # Forward prow lateral RCS quad pocket deeply recessed into nose cheek (ZERO protruding cube!)
        place_sc("sc_ext_rcs_quad_cluster_1m",   f"rcs_fwd_{tag}",
                 (+10.35, sy * 1.36, +0.44), (0.18, sy * 0.96, 0.20), (1, 0, 0), (0.44, 0.44, 0.42), sink=0.072)
        # Sleek low-profile hooded amber formation slits embedded along prow shoulders
        place_sc("sc_ext_slit_nav_light_amber_1m", f"prow_slit_{tag}",
                 (+9.75, sy * 1.12, +0.74), (0.08, sy * 0.22, 0.97), (1, 0, 0), (0.56, 0.56, 0.32), sink=0.030)
        # Low-profile recessed dorsal shoulder armor notch rib flanking cockpit brow
        place_sc("sc_ext_armor_notch_rib_3m",    f"shoulder_rib_{tag}",
                 (+3.25, sy * 1.74, +2.50), (0.0, sy * 0.42, 0.90), (1, 0, 0), (0.68, 0.62, 0.30), sink=0.038)
        # Low-profile chine bumper strake embedded cleanly along sponson flank
        place_sc("sc_ext_chine_edge_rib_4m",     f"chine_rib_{tag}",
                 (-2.05, sy * 3.56, +0.44), (0.0, sy * 0.68, 0.73), (1, 0, 0), (0.76, 0.64, 0.32), sink=0.042)
        # Razor-flush exterior service bay hatch seated onto aft pylon terrace (3 cm chamfered relief!)
        place_sc("sc_ext_service_bay_hatch_2m",  f"aft_hatch_{tag}",
                 (-5.75, sy * 2.66, +2.44), (0.0, sy * 0.14, 0.99), (1, 0, 0), (0.76, 0.62, 0.32), sink=0.026)

    # Asymmetric Polaris Comms/EW Needle Arrays + Tucked Chin EO/IR + Flush Ramp Floodlight!
    place_sc("sc_ext_comms_needle_array_3m", "comms_stbd_fwd", (+4.15, -1.56, +2.74), (0.0, -0.22, 0.975), (1, 0, 0), (0.70, 0.70, 0.52), sink=0.042)
    place_sc("sc_ext_comms_needle_array_3m", "comms_port_aft", (-7.95, +4.78, +1.98), (0.0, +0.86, 0.50),  (-1, 0, 0), (0.60, 0.60, 0.48), sink=0.038)
    place_sc("sc_ext_optical_sensor_blister_1m", "chin_eoir_blister", (+11.15, 0.0, -0.12), (0, 0, -1), (1, 0, 0), (0.76, 0.76, 0.62), sink=0.035)
    place_sc("sc_ext_dorsal_floodlight_pod_1m",  "aft_ramp_flood",    (-6.85, 0.0, +2.82), (0, 0, 1), (-1, 0, 0), (0.66, 0.66, 0.42), sink=0.035)

    # ==================================================================
    # 3. EXTERIOR CORE HARDWARE KIT (Main Thruster Cores, Weapons, Turret, Landing Gear)
    # ==================================================================
    # Twin Integrated Main Vectoring Ion Thruster Cores nested cleanly inside aft nacelle shrouds!
    place_ty("ty_ext_main_thruster_pod", "thruster_port", (-7.45, +4.05, +0.76), (0, 0, 0), 1.18)
    place_ty("ty_ext_main_thruster_pod", "thruster_stbd", (-7.45, -4.05, +0.76), (0, 0, 0), 1.18)

    # Twin Underslung Chin Gimbal Autocannons tucked flush inside lower prow cheek alcoves!
    place_ty("ty_ext_gimbal_autocannon", "chin_gun_port", (+10.35, +0.86, -0.24), (0, 0, 0), 0.68)
    place_ty("ty_ext_gimbal_autocannon", "chin_gun_stbd", (+10.35, -0.86, -0.24), (0, 0, 0), 0.68)
    # Wing-Root Forward Heavy Autocannons tucked cleanly under nacelle outboard shoulders!
    place_ty("ty_ext_gimbal_autocannon", "wing_gun_port", (+1.95, +4.86, +1.18), (0, 0, 0), 0.76)
    place_ty("ty_ext_gimbal_autocannon", "wing_gun_stbd", (+1.95, -4.86, +1.18), (0, 0, 0), 0.76)

    # 4 Underwing Stealth Weapon Pylons carrying low-vis missiles!
    place_ty("ty_ext_wing_weapon_pylon", "pylon_in_port",  (-3.35, +6.95, +0.94), (0, 0, 0), 0.86)
    place_ty("ty_ext_wing_weapon_pylon", "pylon_in_stbd",  (-3.35, -6.95, +0.94), (0, 0, 0), 0.86)
    place_ty("ty_ext_wing_weapon_pylon", "pylon_out_port", (-4.45, +8.65, +0.66), (0, 0, 0), 0.78)
    place_ty("ty_ext_wing_weapon_pylon", "pylon_out_stbd", (-4.45, -8.65, +0.66), (0, 0, 0), 0.78)

    # Dorsal Remote Defense Turret nested cleanly inside Track S5 `sc_ext_hardpoint_recess_collar_2m`!
    place_ty("ty_ext_dorsal_turret_housing", "dorsal_turret", (+3.15, 0.0, +2.92), (0, 0, 0), 0.82)

    # Wide-Stance Articulated Landing Gear (Feet seated 100% FLUSH on concrete tarmac at Z = -1.450 m!)
    place_ty("ty_ext_landing_gear_strut", "gear_nose", (+7.45,  0.0,   -GEAR_M), (0, 0, 90), 0.76)
    place_ty("ty_ext_landing_gear_strut", "gear_port", (-2.20, +3.15,  -GEAR_M), (0, 0, 90), 0.86)
    place_ty("ty_ext_landing_gear_strut", "gear_stbd", (-2.20, -3.15,  -GEAR_M), (0, 0, 90), 0.86)

    # ==================================================================
    # 4. 100% PRESERVED WALKABLE SMALL-COURIER INTERIOR (Deck Z = 0.00 m!)
    # ==================================================================
    place_ty("__airlock_trimmed__", "airlock_bay", (-6.80, 0.0, 0.0), (0, 0, 180), (1.0, 0.84, 0.90))

    # Cargo & Mag-Lock Hold
    place_ty("ty_sys_cargo_mag_grid_2m",  "cargo_grid_aft", (-3.80, 0.0, 0.0), (0, 0, 0), 1.0)
    place_ty("ty_sys_cargo_mag_grid_2m",  "cargo_grid_fwd", (-1.80, 0.0, 0.0), (0, 0, 0), 1.0)
    place_ty("ty_int_ceiling_rib_duct_2m", "ceil_cargo_aft", (-3.80, 0.0, 0.0), (0, 0, 0), 1.0)
    place_ty("ty_int_ceiling_rib_duct_2m", "ceil_cargo_fwd", (-1.80, 0.0, 0.0), (0, 0, 0), 1.0)
    place_ty("ty_int_wall_ribbed_2m", "wall_cargo_p1", (-4.40, +1.20, 0.0), (0, 0, 0), (0.60, 1.0, 1.0))
    place_ty("ty_int_wall_window_2m", "wall_cargo_vp", (-2.80, +1.20, 0.0), (0, 0, 0), 1.0)
    place_ty("ty_int_wall_ribbed_2m", "wall_cargo_p2", (-1.20, +1.20, 0.0), (0, 0, 0), (0.60, 1.0, 1.0))
    place_ty("ty_sys_capacitor_bank_bay", "bay_capacitor", (-3.85, -1.50, 0.0), (0, 0, 180), 0.98)
    place_ty("ty_sys_jump_drive_core",    "bay_jump_drive", (-2.25, -1.42, 0.0), (0, 0, 180), 0.82)
    place_ty("ty_sys_conduit_power_run_2m",   "cond_cargo_pwr", (-3.20, -1.24, 2.02), (0, 0, 180), 1.0)
    place_ty("ty_sys_conduit_coolant_run_2m", "cond_cargo_clr", (-1.40, -1.24, 2.02), (0, 0, 180), 1.0)
    place_ty("ty_sys_conduit_junction_box",   "jbox_cargo",     (-1.26, +1.18, 0.86), (0, 0, 0),   0.92)

    # Midships Pressure Bulkhead + Compact Hab & Systems Cabin
    place_ty("ty_int_bulkhead_door_frame_2m", "bulkhead_mid", (-0.76, 0.0, 0.0), (0, 0, 0), 1.0)
    place_ty("ty_int_floor_grate_conduit_2m", "floor_eng_1", (+0.45, 0.0, 0.0), (0, 0, 0), 1.0)
    place_ty("ty_int_floor_grate_conduit_2m", "floor_eng_2", (+2.45, 0.0, 0.0), (0, 0, 0), 1.0)
    place_ty("ty_int_floor_corridor_solid_2m","floor_eng_3", (+4.00, 0.0, 0.0), (0, 0, 0), (0.65, 1.0, 1.0))
    place_ty("ty_int_ceiling_rib_duct_2m", "ceil_eng_1", (+0.45, 0.0, 0.0), (0, 0, 0), 1.0)
    place_ty("ty_int_ceiling_rib_duct_2m", "ceil_eng_2", (+2.45, 0.0, 0.0), (0, 0, 0), 1.0)
    place_ty("ty_int_ceiling_rib_duct_2m", "ceil_eng_3", (+4.00, 0.0, 0.0), (0, 0, 0), (0.65, 1.0, 1.0))

    # Port Wall Flush Pull-Out S1 Component Bays
    place_ty("ty_sys_power_plant_bay",      "bay_power_plant", (+0.18, +1.50, 0.0), (0, 0, 0), 0.98)
    place_ty("ty_sys_shield_generator_bay", "bay_shield",      (+1.38, +1.50, 0.0), (0, 0, 0), 0.98)
    place_ty("ty_sys_cooler_unit_bay",      "bay_cooler",      (+2.58, +1.50, 0.0), (0, 0, 0), 0.98)
    place_ty("ty_sys_avionics_blade_rack",  "bay_avionics",    (+3.78, +1.50, 0.0), (0, 0, 0), 0.98)
    place_ty("ty_sys_conduit_power_run_2m",   "cond_eng_p1", (+0.85, +1.24, 2.02), (0, 0, 0), 1.0)
    place_ty("ty_sys_conduit_coolant_run_2m", "cond_eng_p2", (+2.85, +1.24, 2.02), (0, 0, 0), 1.0)

    # Starboard Wall Habitation & Utility (Charcoal-Slate Crew Bunk + Life Support + Fuse Box)
    place_ty("ty_int_bunk_module_2m",       "crew_bunk_1",      (+2.55, -1.50, 0.0), (0, 0, 180), (0.86, 0.76, 0.85))
    place_ty("ty_sys_life_support_unit",    "bay_life_support", (+3.96, -1.50, 0.0), (0, 0, 180), 0.94)
    place_ty("ty_sys_conduit_power_run_2m",   "cond_eng_s1", (+0.85, -1.24, 2.02), (0, 0, 180), 1.0)
    place_ty("ty_sys_conduit_coolant_run_2m", "cond_eng_s2", (+2.85, -1.24, 2.02), (0, 0, 180), 1.0)
    place_ty("ty_sys_conduit_junction_box",   "jbox_eng",    (+1.48, -1.18, 0.92), (0, 0, 180), 0.84)

    # Cockpit Bulkhead + 2-Seat Panoramic Fighter-Style Cockpit (100% UNOBSTRUCTED SIGHTLINE!)
    place_ty("ty_int_bulkhead_door_frame_2m", "bulkhead_cockpit", (+4.72, 0.0, 0.0), (0, 0, 0), (1.0, 0.92, 0.94))
    place_ty("ty_cockpit_pilot_seat",         "pilot_seat",      (+6.72, 0.0, 0.0),   (0, 0, -90), 0.96)
    place_ty("ty_cockpit_hotas_and_throttle", "pilot_hotas",     (+7.04, 0.0, 0.0),   (0, 0, -90), 0.96)
    # Console lowered slightly (Z=-0.04, scale=0.92) -> wide crystal-clear downward view over glare shield!
    place_ty("ty_cockpit_mfd_console_wrap",   "pilot_mfd_wrap",  (+7.62, 0.0, -0.04), (0, 0, -90), 0.92)
    # Overhead breakers tucked cleanly aft & up above pilot crown -> ZERO encroachment into forward view!
    place_ty("ty_cockpit_overhead_breakers",  "pilot_overhead",  (+6.40, 0.0, +2.06), (0, 0, -90), 0.66)
    place_ty("ty_cockpit_pilot_seat",         "copilot_seat",    (+5.55, +0.76, 0.0), (0, 0, -90), 0.86)

    # ==================================================================
    # 5. HARD VERIFICATION AUDITS (CLEARCOAT=0 & PILOT SIGHTLINE!) + REPORT
    # ==================================================================
    bpy.context.view_layer.update()
    pilot_eye = (6.58, 0.0, 1.28)
    cc_audit = audit_scene_clearcoat(objs)
    sight_audit = audit_cockpit_sightline(objs, pilot_eye, yaw_range_deg=(-24.0, +24.0), pitch_range_deg=(-6.0, +14.0))

    if not cc_audit["zero_clearcoat_pass"]:
        raise RuntimeError(f"Wyvern V6 clearcoat audit FAILED: {cc_audit['clearcoat_violations']}")

    all_pts = []
    total_tris = 0
    for ob in objs:
        if ob.type == "MESH":
            ob.data.calc_loop_triangles()
            total_tris += len(ob.data.loop_triangles)
            for c in ob.bound_box:
                all_pts.append(ob.matrix_world @ Vector(c))
    xs = [p.x for p in all_pts]
    ys = [p.y for p in all_pts]
    zs = [p.z for p in all_pts]
    bmin = (min(xs), min(ys), min(zs))
    bmax = (max(xs), max(ys), max(zs))

    def pt_s(x: float, y_bl: float, z: float) -> list[float]:
        return [round(x, 3), round(-y_bl, 3), round(z, 3)]

    report: dict[str, Any] = {
        "name": "ship_wyvern",
        "version": "v6.0_polaris_arrow_4k",
        "manufacturer": "Tessel Yards",
        "class": "courier",
        "seats": 2,
        "triangles": total_tris,
        "sc_ext_greeble_instances": sc_greeble_count,
        "clearcoat_audit": cc_audit,
        "cockpit_sightline_audit": sight_audit,
        "comment": "Ship space, metres: f forward (+X), r right/starboard (-Y_bl), u up (+Z). Floor u=0, ground u=-gear_m.",
        "gear_m": GEAR_M,
        "belly_m": BELLY_M,
        "length": round(bmax[0] - bmin[0], 2),
        "width": round(bmax[1] - bmin[1], 2),
        "height": round(bmax[2] - bmin[2], 2),
        "bounds": {
            "f": [round(bmin[0], 3), round(bmax[0], 3)],
            "r": [round(-bmax[1], 3), round(-bmin[1], 3)],
            "u": [round(bmin[2], 3), round(bmax[2], 3)],
        },
        "hull_box": {
            "middle": [round((bmin[0] + bmax[0]) * 0.5, 3), 0.0, round((bmin[2] + bmax[2]) * 0.5, 3)],
            "half": [round((bmax[0] - bmin[0]) * 0.5, 3), round((bmax[1] - bmin[1]) * 0.5, 3), round((bmax[2] - bmin[2]) * 0.5, 3)],
        },
        "seat": {"f": 6.72, "r": 0.0, "u": 0.0},
        "pilot_eye": {"f": 6.58, "r": 0.0, "u": 1.28},
        "stand_by_seat": {"f": 5.85, "r": 0.0, "u": 0.0},
        "cockpit": {"f": [4.85, 8.20], "r": [-1.15, 1.15], "u": [0.0, 2.25]},
        "ramp_foot": {"f": -11.35, "r": 0.0, "u": -GEAR_M},
        "ramp": {
            "hinge_f": -6.78, "hinge_r": 0.0, "hinge_u": 0.0,
            "half_width": 1.19,
        },
        "rooms": [
            {"name": "airlock",     "label": "AIRLOCK",       "box": {"f": [-6.80, -4.80], "r": [-1.20, 1.20], "u": [0.0, 2.60]}},
            {"name": "cargo",       "label": "CARGO HOLD",    "box": {"f": [-4.80, -0.80], "r": [-1.20, 1.20], "u": [0.0, 2.60]}},
            {"name": "engineering", "label": "HAB & SYSTEMS", "box": {"f": [-0.55, +4.55], "r": [-1.20, 1.20], "u": [0.0, 2.60]}},
            {"name": "cockpit",     "label": "COCKPIT",       "box": {"f": [+4.85, +8.20], "r": [-1.15, 1.15], "u": [0.0, 2.25]}},
        ],
        "doors": [
            {"name": "ramp_portal",  "between": ["outside", "airlock"],     "at": [-6.80, 0.0, 0.0]},
            {"name": "mid_bulkhead", "between": ["cargo", "engineering"],   "at": [-0.76, 0.0, 0.0]},
            {"name": "cockpit_door", "between": ["engineering", "cockpit"], "at": [+4.72, 0.0, 0.0]},
        ],
        "bunks": [
            {"point": pt_s(2.55, -0.85, 0.0), "bed": pt_s(2.55, -1.52, 0.70), "faces": [0.0, -1.0, 0.0]},
        ],
        "stations": [
            {"name": "pilot",    "role": "pilot",     "seat": pt_s(6.72, 0.0, 0.0),  "stand": pt_s(5.85, 0.0, 0.0),  "faces": [1.0, 0.0, 0.0]},
            {"name": "copilot",  "role": "navigator", "seat": pt_s(5.55, 0.76, 0.0), "stand": pt_s(5.55, 0.10, 0.0), "faces": [1.0, 0.0, 0.0]},
            {"name": "engineer", "role": "engineer",  "seat": pt_s(0.52, -0.85, 0.0),"stand": pt_s(0.52, -0.85, 0.0),"faces": [0.0, 1.0, 0.0]},
        ],
        "components": [
            {"name": "power_plant",      "kind": "power_plant",       "point": pt_s(0.18, +1.52, 0.94), "stand": pt_s(0.18, +0.76, 0.0), "size": [1.12, 0.68, 1.88]},
            {"name": "shield_generator", "kind": "shield_generator",  "point": pt_s(1.38, +1.52, 0.94), "stand": pt_s(1.38, +0.76, 0.0), "size": [1.12, 0.68, 1.88]},
            {"name": "cooler",           "kind": "cooler",            "point": pt_s(2.58, +1.52, 0.94), "stand": pt_s(2.58, +0.76, 0.0), "size": [1.12, 0.68, 1.88]},
            {"name": "avionics",         "kind": "avionics",          "point": pt_s(3.78, +1.52, 0.94), "stand": pt_s(3.78, +0.76, 0.0), "size": [1.12, 0.68, 1.88]},
            {"name": "port_engine",      "kind": "engine",            "point": pt_s(0.12, -1.60, 0.96), "stand": pt_s(0.12, -0.78, 0.0), "size": [1.04, 1.35, 1.86]},
            {"name": "stbd_engine",      "kind": "engine",            "point": pt_s(0.92, -1.60, 0.96), "stand": pt_s(0.92, -0.78, 0.0), "size": [1.04, 1.35, 1.86]},
            {"name": "life_support",     "kind": "life_support",      "point": pt_s(3.96, -1.52, 0.90), "stand": pt_s(3.96, -0.76, 0.0), "size": [1.05, 0.64, 1.76]},
            {"name": "jump_drive",       "kind": "jump_drive",        "point": pt_s(-2.25, -1.56, 0.85),"stand": pt_s(-2.25, -0.78, 0.0),"size": [1.10, 0.96, 1.66]},
            {"name": "weapons_capacitor","kind": "weapons_capacitor", "point": pt_s(-3.85, -1.52, 0.94),"stand": pt_s(-3.85, -0.76, 0.0),"size": [1.12, 0.68, 1.88]},
            {"name": "fuel_tank",        "kind": "fuel_tank",         "point": pt_s(-0.96, -1.52, 0.94),"stand": pt_s(-0.96, -0.76, 0.0),"size": [0.72, 0.56, 1.88]},
            {"name": "cargo_racks",      "kind": "cargo_rack",        "point": pt_s(-2.80, 0.0, 0.15),  "stand": pt_s(-2.80, +0.65, 0.0),"size": [4.00, 2.00, 0.20]},
            {"name": "nose_sensor",      "kind": "utility",           "point": pt_s(11.15, 0.0, -0.14), "stand": pt_s(3.78, +0.76, 0.0), "size": [1.20, 0.88, 0.32]},
        ],
        "conduits": [
            {"from": "power_plant", "to": "port_engine",      "kind": "power",   "junction": {"point": pt_s(1.66, -1.18, 1.24), "stand": pt_s(1.66, -0.52, 0.0)}},
            {"from": "power_plant", "to": "stbd_engine",      "kind": "power",   "junction": {"point": pt_s(1.66, -1.18, 1.24), "stand": pt_s(1.66, -0.52, 0.0)}},
            {"from": "power_plant", "to": "shield_generator", "kind": "power",   "junction": {"point": pt_s(-1.26, +1.18, 1.22),"stand": pt_s(-1.26, +0.52, 0.0)}},
            {"from": "cooler",      "to": "weapons_capacitor","kind": "coolant", "junction": {"point": pt_s(-1.26, +1.18, 1.22),"stand": pt_s(-1.26, +0.52, 0.0)}},
            {"from": "power_plant", "to": "jump_drive",       "kind": "power",   "junction": {"point": pt_s(-1.26, +1.18, 1.22),"stand": pt_s(-1.26, +0.52, 0.0)}},
        ],
        "guns": [
            {"name": "chin_port", "point": pt_s(11.45, +0.86, -0.06), "direction": [1.0, 0.0, 0.0]},
            {"name": "chin_stbd", "point": pt_s(11.45, -0.86, -0.06), "direction": [1.0, 0.0, 0.0]},
            {"name": "wing_port", "point": pt_s(3.10,  +4.86, +1.36), "direction": [1.0, 0.0, 0.0]},
            {"name": "wing_stbd", "point": pt_s(3.10,  -4.86, +1.36), "direction": [1.0, 0.0, 0.0]},
        ],
        "turrets": [
            {"name": "dorsal_remote", "mount": pt_s(3.15, 0.0, 2.92), "up": [0.0, 0.0, 1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "copilot"},
        ],
        "engine_nozzles": [
            {"name": "main_port",    "point": pt_s(-9.25, +4.05, +1.50), "direction": [-1.0, 0.0, 0.0], "radius": 0.68},
            {"name": "main_stbd",    "point": pt_s(-9.25, -4.05, +1.50), "direction": [-1.0, 0.0, 0.0], "radius": 0.68},
            {"name": "vernier_port", "point": pt_s(-7.68, +2.66, +1.92), "direction": [-1.0, 0.0, 0.0], "radius": 0.20},
            {"name": "vernier_stbd", "point": pt_s(-7.68, -2.66, +1.92), "direction": [-1.0, 0.0, 0.0], "radius": 0.20},
        ],
        "lights": [
            {"kind": "cabin",   "point": pt_s(-5.60, 0.0, 2.48)},
            {"kind": "cabin",   "point": pt_s(-2.80, 0.0, 2.48)},
            {"kind": "cabin",   "point": pt_s(+0.45, 0.0, 2.48)},
            {"kind": "cabin",   "point": pt_s(+2.45, 0.0, 2.48)},
            {"kind": "cockpit", "point": pt_s(+6.20, 0.0, 2.02)},
            {"kind": "landing", "point": pt_s(+7.45, 0.0, -0.55)},
            {"kind": "landing", "point": pt_s(-2.20, +3.15, -0.35)},
            {"kind": "landing", "point": pt_s(-2.20, -3.15, -0.35)},
        ],
        "walk_graph": {
            "nodes": [
                {"at": pt_s(-11.35, 0.0, -GEAR_M)},
                {"at": pt_s(-6.78,  0.0, 0.0)},
                {"at": pt_s(-5.60,  0.0, 0.0)},
                {"at": pt_s(-2.80,  0.0, 0.0)},
                {"at": pt_s(-0.76,  0.0, 0.0)},
                {"at": pt_s(+0.52,  0.0, 0.0)},
                {"at": pt_s(+2.45,  0.0, 0.0)},
                {"at": pt_s(+4.72,  0.0, 0.0)},
                {"at": pt_s(+5.85,  0.0, 0.0)},
            ],
            "edges": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 7], [7, 8]],
        },
        "parts": [
            {"name": "ramp_main", "drive": "ramp", "window": [0.0, 1.0],
             "turns": [{"pivot": [-6.78, 0.0, 0.0], "axis": [0.0, 1.0, 0.0], "deg": 92.0}]},
            {"name": "gear_nose", "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 1.05]},
            {"name": "gear_port", "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 1.15]},
            {"name": "gear_stbd", "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 1.15]},
        ],
    }

    if export:
        os.makedirs(out_dir, exist_ok=True)
        glb_path = os.path.join(out_dir, "wyvern_v6.glb")
        export_objs_glb(objs, glb_path)
        glb_info = inspect_glb_materials(glb_path)
        report["glb"] = {
            "file": "wyvern_v6.glb",
            **glb_info,
        }
        rep_path = os.path.join(out_dir, "wyvern_v6_report.json")
        with open(rep_path, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
        print(
            f"[build_wyvern_v6] EXPORTED {glb_path} | {total_tris:,d} tris | {sc_greeble_count} sc_ext_* GLBs | "
            f"{glb_info['material_count']} mats | {glb_info['file_bytes'] // 1024:,d} KB | "
            f"L={report['length']}m W={report['width']}m H={report['height']}m | "
            f"clearcoat_pass={cc_audit['zero_clearcoat_pass']} | "
            f"cockpit_clear={sight_audit['clear_pct']}% (center={sight_audit['center_cone_clear']})",
            flush=True,
        )

    return objs, report


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_wyvern_v6(bpy.context.scene, export=True)
