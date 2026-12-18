#!/usr/bin/env python3
"""Wyvern V5.5 — Bold Articulated Cranked Gull-Wing / Twin-Boom Dropship & Photorealistic Matte-Satin PBR Builder.

Completely re-sculpted creative aerospace silhouette (Anvil Valkyrie x Drake Corsair x Halo Pelican x
Republic Gunship) with film-grade photorealistic weathered matte-satin aerospace metal (Andor / Rogue One /
F-35 stealth — ZERO glossy plastic clearcoat, ZERO bright toy orange!):

  - Dimensions: ~25.4 m L x 22.8 m W x 6.0 m H (ground Z = -1.45 m, walkable deck Z = 0.00 m)
  - Bold Creative Exterior Silhouette:
      * Compound-curved Overhanging Armored Raptor Prow over a tucked ventral chin step housing
        a recessed twin-eye EO/IR chin sensor blister & twin underslung gimbal autocannons
      * Low-profile flush armored 2-seat dropship cockpit canopy seamlessly integrated into dorsal spine
      * High-mounted Cranked Gull-Wings (sweeping UPWARD +15 deg from high dorsal shoulders to raised
        forged gull-knuckles, then cranking sharply DOWNWARD -22 deg into outer swept raptor blade tips!)
      * Massive articulated Mid-Wing Twin-Shroud VTOL / Main Vectoring Tilt-Nacelle Pods mounted on
        heavy forged titanium gimbal collars + ventral hover louvers + glowing cobalt ion exhausts
      * Low armored ventral landing-gear sponsons creating dramatic layered negative space under wings
      * High-mounted sculpted Twin Tail Booms + canted vertical stabilizers framing the open rear drop-ramp
      * Asymmetric military details: offset starboard dorsal comms/dish mast, sunken port-offset dorsal
        remote defense turret, deep louvered dorsal radiator spine, wide-stance multi-piston landing gear
  - Photorealistic Weathered Matte-Satin Livery (ZERO toy orange!):
      * Matte warm chalk-grey (#9E9B92) + desaturated olive-drab armor (#4F5648) + dark gunship charcoal
        structural chassis (#262B31) + dull brushed titanium leading edges + weathered chalk stencils
        (`WYVERN // V-09`) + worn tactical olive-canvas crew bunk + oxidized industrial conduits
  - 100% Walkable Small-Courier Physicalized Interior (NO oversized engine room!):
      * Open rear hydraulic ramp -> Airlock Bay -> Mag-Lock Cargo Hold (real port viewport!) ->
        Octagonal bulkhead -> Compact Midships Hab & Systems Cabin (flush PowerPlant / Shield / Cooler /
        Avionics / LifeSupport bays, flush Engine-Drive Access Panel w/ valves/gauges/MFD, tactical-olive
        crew bunk, 3D conduit floor grate) -> 2-Seat Armored Fighter-Style Cockpit
  - Exports:
      * `SourceAssets/generated/ships_v5/wyvern_v5/wyvern_v5.glb`
      * `SourceAssets/generated/ships_v5/wyvern_v5/wyvern_v5_report.json` (`SpaceShipSystems.cpp` compatible)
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
from mathutils import Euler, Vector  # noqa: E402

from loc_kit.geom import PROJECT, export_objs_glb  # noqa: E402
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

WYVERN_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v5", "wyvern_v5")

# Ship-space canonical constants (Blender: +X forward, +Y port/left, -Y starboard/right, +Z up)
GEAR_M = 1.45
BELLY_M = 0.56


# ---------------------------------------------------------------------------
# Color & Photorealistic Matte-Satin Weathering PBR Engine (Shared S1A Post-Pass)
# ---------------------------------------------------------------------------

def _hex_to_linear(hex_str: str) -> tuple[float, float, float]:
    """Converts sRGB hex '#RRGGBB' into physically accurate linear RGB for Blender Principled BSDF."""
    h = hex_str.lstrip("#")
    vals = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        lin = c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        vals.append(lin)
    return (vals[0], vals[1], vals[2])


def generate_ship_stencil_atlas(
    out_path: str,
    callsign: str = "WYVERN // V-09",
    sub_label: str = "TACTICAL COURIER DIVISION",
    bg_dark: tuple[int, int, int] = (40, 44, 42),
    bg_light: tuple[int, int, int] = (144, 141, 132),
    accent_bar: tuple[int, int, int] = (86, 94, 78),
    chalk_ink: tuple[int, int, int] = (206, 204, 194),
    dark_ink: tuple[int, int, int] = (36, 40, 44),
    ochre_warn: tuple[int, int, int] = (158, 128, 62),
    teal_cool: tuple[int, int, int] = (72, 118, 130),
    oxide_red: tuple[int, int, int] = (128, 56, 48),
) -> str:
    """Generates a faded, weathered, matte military 2048x2048 stencil atlas with ZERO toy orange!"""
    st = np.zeros((2048, 2048, 3), dtype=np.uint8)
    st[:, :] = bg_dark

    def _plate(key: str, bg, border, headline_col, headline: str, sub: str, stripe_col=None) -> None:
        x0, y0, x1, y1 = _TY_STENCIL_PX_RECTS[key]
        _fill_rect(st, x0, y0, x1, y1, bg)
        _stroke_rect(st, x0 + 8, y0 + 8, x1 - 8, y1 - 8, border, t=6)
        if stripe_col is not None:
            _fill_rect(st, x0 + 20, y0 + 20, x0 + 60, y1 - 20, stripe_col)
            tx = x0 + 88
        else:
            tx = x0 + 42
        _draw_text(st, headline, tx, y0 + 68, scale=7, col=headline_col)
        _fill_rect(st, tx, y0 + 156, x1 - 42, y0 + 164, border)
        _draw_text(st, sub, tx, y0 + 194, scale=5, col=headline_col)

    _plate("tessel_badge",   bg_dark,  accent_bar, chalk_ink, callsign,        sub_label,                  stripe_col=accent_bar)
    _plate("no_step",        bg_light, dark_ink,   dark_ink,  "NO STEP",       "COMPOSITE ARMOR SKIN",     stripe_col=dark_ink)
    _plate("rescue_canopy",  bg_dark,  ochre_warn, chalk_ink, "RESCUE >>",     "CANOPY JETTISON HANDLE",   stripe_col=ochre_warn)
    _plate("danger_exhaust", bg_dark,  ochre_warn, ochre_warn,"CAUTION",       "VECTOR EXHAUST BLAST",     stripe_col=oxide_red)
    _plate("high_voltage",   bg_dark,  ochre_warn, ochre_warn,"HIGH VOLTAGE",  "MAIN POWER TRUNK BUS",     stripe_col=ochre_warn)
    _plate("cryo_coolant",   bg_dark,  teal_cool,  chalk_ink, "CRYO COOLANT",  "72K PRESSURIZED LINE",     stripe_col=teal_cool)
    _plate("airlock_sign",   bg_dark,  accent_bar, chalk_ink, "AIRLOCK 01",    "PRESSURIZED DECK ACCESS",  stripe_col=accent_bar)
    _plate("engine_room",    bg_dark,  ochre_warn, chalk_ink, "DRIVE ACCESS",  "THRUSTER MANIFOLD PANEL",  stripe_col=ochre_warn)
    _plate("mag_lock",       bg_dark,  accent_bar, chalk_ink, "MAG-LOCK",      "CARGO DECK // SECURED",    stripe_col=ochre_warn)
    _plate("tessel_stripe",  bg_light, dark_ink,   dark_ink,  callsign,        "FLIGHTLINE MAINTENANCE",   stripe_col=accent_bar)

    # Faded weathered ochre/charcoal industrial hazard chevrons (ZERO neon yellow/orange!)
    hx0, hy0, hx1, hy1 = _TY_STENCIL_PX_RECTS["hazard_chevrons"]
    yy, xx = np.mgrid[hy0:hy1, hx0:hx1]
    band = ((xx + yy) // 64) % 2
    st[hy0:hy1, hx0:hx1] = np.where(
        band[:, :, None] == 0,
        np.array(ochre_warn, dtype=np.uint8),
        np.array([34, 37, 40], dtype=np.uint8),
    )

    # Subtle weathered paint scuffing & faded speckle noise so decals look painted onto real aged metal!
    rng = np.random.default_rng(42 if "WYVERN" in callsign else 109)
    grain = rng.normal(0.0, 9.0, size=(2048, 2048, 1))
    scuff_mask = rng.random((256, 256, 1)) > 0.92
    scuff_big = np.repeat(np.repeat(scuff_mask, 8, axis=0), 8, axis=1)
    st_f = st.astype(np.float32) + grain
    st_f = np.where(scuff_big, st_f * 0.72 + np.array(bg_dark, dtype=np.float32) * 0.28, st_f)
    st_out = np.clip(st_f, 0, 255).astype(np.uint8)
    _save_png_u8(out_path, st_out)
    return out_path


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


def _build_weathered_matte_shader(
    mat: bpy.types.Material,
    base_rgb: tuple[float, float, float],
    metallic: float,
    r_min: float,
    r_max: float,
    spec_ior: float = 0.30,
    tex_stem: str | None = "ship_hull_composite",
    uv_scale: float = 0.70,
    normal_strength: float = 0.36,
    ao_dist: float = 0.45,
    ao_strength: float = 0.48,
    streak_amp: float = 0.12,
    panel_shift: float = 0.11,
    edge_wear: float = 0.22,
    oil_can_bump: float = 0.06,
    soot_dark: float = 0.0,
) -> None:
    """Rebuilds a material's Principled BSDF into photorealistic Andor/Rogue-One weathered matte-satin metal.

    - ZERO glossy plastic clearcoat (Coat Weight strictly 0.0)
    - Object-space multi-scale procedural weathering:
        1) Voronoi/Noise panel-to-panel tonal shift (breaks any tiling)
        2) Directional longitudinal re-entry/rain grime streaks modulating BOTH albedo & roughness (+/- 0.14)
        3) Strong geometric crevice Ambient Occlusion dirt (Distance = 0.45)
        4) Bevel-normal edge wear showing subtle dull worn titanium along chamfered panel edges
        5) Subtle sheet-metal oil-canning micro-bump chained cleanly with 2K ship panel normals
    """
    mat.use_nodes = True
    mat.diffuse_color = (*base_rgb, 1.0)
    mat.metallic = metallic
    mat.roughness = (r_min + r_max) * 0.5
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1320, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (980, 0)
    bsdf.inputs["Metallic"].default_value = metallic
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = spec_ior
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.0
    if bsdf.inputs.get("Coat Roughness") is not None:
        bsdf.inputs["Coat Roughness"].default_value = 0.50

    # Coordinates: UV for 2K micro-rivets/panel seams + Object for seamless multi-scale weathering!
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1320, 0)

    mp_uv = nt.nodes.new("ShaderNodeMapping")
    mp_uv.location = (-1080, 260)
    mp_uv.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    nt.links.new(tc.outputs["UV"], mp_uv.inputs["Vector"])

    # --- A. Optional 2K Ship Texture Base (Micro-rivets, subtle panel lines, fabric weave) ---
    col_path = os.path.join(TY_SHIP_TEX_DIR, f"{tex_stem}_col.png") if tex_stem else ""
    orm_path = os.path.join(TY_SHIP_TEX_DIR, f"{tex_stem}_orm.png") if tex_stem else ""
    nor_path = os.path.join(TY_SHIP_TEX_DIR, f"{tex_stem}_nor.png") if tex_stem else ""

    tex_col_img = _load_image_cached(col_path, f"s1a_tex_{tex_stem}_col", "sRGB") if tex_stem else None
    tex_orm_img = _load_image_cached(orm_path, f"s1a_tex_{tex_stem}_orm", "Non-Color") if tex_stem else None
    tex_nor_img = _load_image_cached(nor_path, f"s1a_tex_{tex_stem}_nor", "Non-Color") if tex_stem else None

    if tex_col_img is not None:
        tex_col = nt.nodes.new("ShaderNodeTexImage")
        tex_col.location = (-820, 420)
        tex_col.image = tex_col_img
        nt.links.new(mp_uv.outputs["Vector"], tex_col.inputs["Vector"])

        # Lift 2K ship texture cleanly around neutral white so micro-rivets show WITHOUT darkening our hex albedo!
        bc = nt.nodes.new("ShaderNodeBrightContrast")
        bc.location = (-540, 420)
        bc.inputs["Bright"].default_value = 0.34
        bc.inputs["Contrast"].default_value = 0.05
        nt.links.new(tex_col.outputs["Color"], bc.inputs["Color"])

        mix_base = nt.nodes.new("ShaderNodeMix")
        mix_base.data_type = "RGBA"
        mix_base.blend_type = "MULTIPLY"
        mix_base.clamp_result = True
        mix_base.location = (-320, 420)
        mix_base.inputs[0].default_value = 0.36
        mix_base.inputs[6].default_value = (*base_rgb, 1.0)
        nt.links.new(bc.outputs["Color"], mix_base.inputs[7])
        col_stream = mix_base.outputs[2]
    else:
        rgb_node = nt.nodes.new("ShaderNodeRGB")
        rgb_node.location = (-320, 420)
        rgb_node.outputs[0].default_value = (*base_rgb, 1.0)
        col_stream = rgb_node.outputs[0]

    # --- B. Object-Space Panel-to-Panel Tonal Variation (Voronoi F1 Manhattan blocks!) ---
    vor_panel = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_panel.location = (-820, 140)
    vor_panel.feature = "F1"
    vor_panel.distance = "MANHATTAN"
    vor_panel.inputs["Scale"].default_value = 0.55
    vor_panel.inputs["Randomness"].default_value = 0.22
    nt.links.new(tc.outputs["Object"], vor_panel.inputs["Vector"])

    # Convert Voronoi color -> subtle 0.88..1.12 tonal multiplier
    sep_vor = nt.nodes.new("ShaderNodeSeparateColor")
    sep_vor.location = (-580, 140)
    nt.links.new(vor_panel.outputs["Color"], sep_vor.inputs["Color"])

    panel_rng = nt.nodes.new("ShaderNodeMapRange")
    panel_rng.location = (-380, 140)
    panel_rng.inputs["From Min"].default_value = 0.0
    panel_rng.inputs["From Max"].default_value = 1.0
    panel_rng.inputs["To Min"].default_value = 1.0 - panel_shift
    panel_rng.inputs["To Max"].default_value = 1.0 + panel_shift
    nt.links.new(sep_vor.outputs["Red"], panel_rng.inputs["Value"])

    panel_rgb = nt.nodes.new("ShaderNodeCombineColor")
    panel_rgb.location = (-180, 140)
    nt.links.new(panel_rng.outputs["Result"], panel_rgb.inputs["Red"])
    nt.links.new(panel_rng.outputs["Result"], panel_rgb.inputs["Green"])
    nt.links.new(panel_rng.outputs["Result"], panel_rgb.inputs["Blue"])

    mix_panel = nt.nodes.new("ShaderNodeMix")
    mix_panel.data_type = "RGBA"
    mix_panel.blend_type = "MULTIPLY"
    mix_panel.clamp_result = True
    mix_panel.location = (40, 380)
    mix_panel.inputs[0].default_value = 1.0
    nt.links.new(col_stream, mix_panel.inputs[6])
    nt.links.new(panel_rgb.outputs["Color"], mix_panel.inputs[7])
    col_stream = mix_panel.outputs[2]

    # --- C. Directional Longitudinal Rain / Re-Entry Grime Streaks (Stretched along ship X!) ---
    mp_streak = nt.nodes.new("ShaderNodeMapping")
    mp_streak.location = (-1060, -140)
    mp_streak.inputs["Scale"].default_value = (0.42, 2.85, 2.45)
    nt.links.new(tc.outputs["Object"], mp_streak.inputs["Vector"])

    n_streak = nt.nodes.new("ShaderNodeTexNoise")
    n_streak.location = (-820, -140)
    n_streak.inputs["Scale"].default_value = 1.35
    n_streak.inputs["Detail"].default_value = 7.0
    n_streak.inputs["Roughness"].default_value = 0.62
    n_streak.inputs["Distortion"].default_value = 0.35
    nt.links.new(mp_streak.outputs["Vector"], n_streak.inputs["Vector"])

    # Large-scale blotchy weathering grime patches
    n_grime = nt.nodes.new("ShaderNodeTexNoise")
    n_grime.location = (-820, -380)
    n_grime.inputs["Scale"].default_value = 0.68
    n_grime.inputs["Detail"].default_value = 6.0
    n_grime.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n_grime.inputs["Vector"])

    mix_wfac = nt.nodes.new("ShaderNodeMix")
    mix_wfac.data_type = "FLOAT"
    mix_wfac.location = (-560, -240)
    mix_wfac.inputs[0].default_value = 0.48
    nt.links.new(n_streak.outputs["Fac"], mix_wfac.inputs[2])
    nt.links.new(n_grime.outputs["Fac"], mix_wfac.inputs[3])

    # Streak grime darkening mask (subtle warm charcoal-umber soot streaks!)
    streak_mask = nt.nodes.new("ShaderNodeMapRange")
    streak_mask.clamp = True
    streak_mask.location = (-340, -140)
    streak_mask.inputs["From Min"].default_value = 0.48
    streak_mask.inputs["From Max"].default_value = 0.80
    streak_mask.inputs["To Min"].default_value = 0.0
    streak_mask.inputs["To Max"].default_value = min(0.42, 0.17 + soot_dark)
    nt.links.new(mix_wfac.outputs[0], streak_mask.inputs["Value"])

    mix_streak = nt.nodes.new("ShaderNodeMix")
    mix_streak.data_type = "RGBA"
    mix_streak.blend_type = "MIX"
    mix_streak.clamp_result = True
    mix_streak.location = (240, 360)
    mix_streak.inputs[7].default_value = (0.048, 0.046, 0.042, 1.0)
    nt.links.new(streak_mask.outputs["Result"], mix_streak.inputs[0])
    nt.links.new(col_stream, mix_streak.inputs[6])
    col_stream = mix_streak.outputs[2]

    # --- D. Strong Crevice Ambient Occlusion Dirt (Distance = 0.45 m!) ---
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 12
    ao.location = (220, 580)
    ao.inputs["Distance"].default_value = ao_dist

    ao_inv = nt.nodes.new("ShaderNodeMapRange")
    ao_inv.clamp = True
    ao_inv.location = (420, 580)
    ao_inv.inputs["From Min"].default_value = 0.18
    ao_inv.inputs["From Max"].default_value = 0.90
    ao_inv.inputs["To Min"].default_value = ao_strength
    ao_inv.inputs["To Max"].default_value = 0.0
    nt.links.new(ao.outputs["AO"], ao_inv.inputs["Value"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MIX"
    mix_ao.clamp_result = True
    mix_ao.location = (480, 360)
    mix_ao.inputs[7].default_value = (0.036, 0.034, 0.031, 1.0)
    nt.links.new(ao_inv.outputs["Result"], mix_ao.inputs[0])
    nt.links.new(col_stream, mix_ao.inputs[6])
    col_stream = mix_ao.outputs[2]

    # --- E. Gentle Bevel Edge-Wear (Worn dull brushed alloy glint along chamfered edges!) ---
    if edge_wear > 0.01:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-360, 720)
        bev = nt.nodes.new("ShaderNodeBevel")
        bev.samples = 4
        bev.location = (-360, 580)
        bev.inputs["Radius"].default_value = 0.024

        dot_n = nt.nodes.new("ShaderNodeVectorMath")
        dot_n.operation = "DOT_PRODUCT"
        dot_n.location = (-120, 660)
        nt.links.new(geom.outputs["Normal"], dot_n.inputs[0])
        nt.links.new(bev.outputs["Normal"], dot_n.inputs[1])

        # Edge factor: 1.0 on sharp edges (dot < 0.96), 0.0 on flat faces (dot > 0.992)
        edge_rng = nt.nodes.new("ShaderNodeMapRange")
        edge_rng.clamp = True
        edge_rng.location = (80, 660)
        edge_rng.inputs["From Min"].default_value = 0.992
        edge_rng.inputs["From Max"].default_value = 0.935
        edge_rng.inputs["To Min"].default_value = 0.0
        edge_rng.inputs["To Max"].default_value = 1.0
        nt.links.new(dot_n.outputs["Value"], edge_rng.inputs["Value"])

        # Break edge wear up naturally with high-frequency noise so it's chipped, never uniform wireframe!
        n_chip = nt.nodes.new("ShaderNodeTexNoise")
        n_chip.location = (-120, 820)
        n_chip.inputs["Scale"].default_value = 7.5
        n_chip.inputs["Detail"].default_value = 6.0
        nt.links.new(tc.outputs["Object"], n_chip.inputs["Vector"])

        chip_mul = nt.nodes.new("ShaderNodeMath")
        chip_mul.operation = "MULTIPLY"
        chip_mul.use_clamp = True
        chip_mul.location = (280, 740)
        nt.links.new(edge_rng.outputs["Result"], chip_mul.inputs[0])
        nt.links.new(n_chip.outputs["Fac"], chip_mul.inputs[1])

        wear_scale = nt.nodes.new("ShaderNodeMath")
        wear_scale.operation = "MULTIPLY"
        wear_scale.use_clamp = True
        wear_scale.location = (480, 740)
        wear_scale.inputs[1].default_value = edge_wear
        nt.links.new(chip_mul.outputs["Value"], wear_scale.inputs[0])

        mix_wear = nt.nodes.new("ShaderNodeMix")
        mix_wear.data_type = "RGBA"
        mix_wear.blend_type = "MIX"
        mix_wear.clamp_result = True
        mix_wear.location = (700, 360)
        # Worn dull aluminum/titanium primer scrape catching daylight along chamfered bevels!
        mix_wear.inputs[7].default_value = (0.34, 0.36, 0.38, 1.0)
        nt.links.new(wear_scale.outputs["Value"], mix_wear.inputs[0])
        nt.links.new(col_stream, mix_wear.inputs[6])
        col_stream = mix_wear.outputs[2]
    else:
        wear_scale = None

    nt.links.new(col_stream, bsdf.inputs["Base Color"])

    # --- F. Photorealistic Matte-Satin Roughness (ORM + Directional Streaks +/- 0.14 + Crevice Grime!) ---
    if tex_orm_img is not None:
        tex_orm = nt.nodes.new("ShaderNodeTexImage")
        tex_orm.location = (-820, -640)
        tex_orm.image = tex_orm_img
        nt.links.new(mp_uv.outputs["Vector"], tex_orm.inputs["Vector"])
        sep_orm = nt.nodes.new("ShaderNodeSeparateColor")
        sep_orm.location = (-560, -640)
        nt.links.new(tex_orm.outputs["Color"], sep_orm.inputs["Color"])
        r_base_out = sep_orm.outputs["Green"]
    else:
        r_base_out = n_grime.outputs["Fac"]

    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.clamp = True
    r_map.location = (-260, -540)
    r_map.inputs["From Min"].default_value = 0.0
    r_map.inputs["From Max"].default_value = 1.0
    r_map.inputs["To Min"].default_value = r_min
    r_map.inputs["To Max"].default_value = r_max
    nt.links.new(r_base_out, r_map.inputs["Value"])

    # Streak roughness modulation (+/- streak_amp, ~ +/- 0.12..0.14!)
    r_mod = nt.nodes.new("ShaderNodeMapRange")
    r_mod.clamp = True
    r_mod.location = (-260, -320)
    r_mod.inputs["From Min"].default_value = 0.22
    r_mod.inputs["From Max"].default_value = 0.78
    r_mod.inputs["To Min"].default_value = -streak_amp
    r_mod.inputs["To Max"].default_value = +streak_amp
    nt.links.new(mix_wfac.outputs[0], r_mod.inputs["Value"])

    r_sum = nt.nodes.new("ShaderNodeMath")
    r_sum.operation = "ADD"
    r_sum.use_clamp = True
    r_sum.location = (40, -440)
    nt.links.new(r_map.outputs["Result"], r_sum.inputs[0])
    nt.links.new(r_mod.outputs["Result"], r_sum.inputs[1])

    # Crevices are slightly flatter/dustier (+0.08 roughness in deep AO!)
    r_ao_add = nt.nodes.new("ShaderNodeMath")
    r_ao_add.operation = "MULTIPLY_ADD"
    r_ao_add.use_clamp = True
    r_ao_add.location = (280, -440)
    r_ao_add.inputs[1].default_value = 0.16
    nt.links.new(ao_inv.outputs["Result"], r_ao_add.inputs[0])
    nt.links.new(r_sum.outputs["Value"], r_ao_add.inputs[2])

    # Clamp safely into realistic matte-satin envelope (NEVER shiny plastic < 0.36!)
    r_clamp = nt.nodes.new("ShaderNodeClamp")
    r_clamp.location = (540, -440)
    r_clamp.inputs["Min"].default_value = max(0.36, r_min - 0.08)
    r_clamp.inputs["Max"].default_value = min(0.95, r_max + 0.12)
    nt.links.new(r_ao_add.outputs["Value"], r_clamp.inputs["Value"])
    nt.links.new(r_clamp.outputs["Result"], bsdf.inputs["Roughness"])

    # --- G. Normal Chain: 2K Ship Micro-Panel Normals + Subtle Sheet-Metal Oil-Canning Micro-Bump ---
    nor_stream = None
    if tex_nor_img is not None and normal_strength > 0.01:
        tex_nor = nt.nodes.new("ShaderNodeTexImage")
        tex_nor.location = (-820, -900)
        tex_nor.image = tex_nor_img
        nt.links.new(mp_uv.outputs["Vector"], tex_nor.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (-440, -900)
        nmap.space = "TANGENT"
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(tex_nor.outputs["Color"], nmap.inputs["Color"])
        nor_stream = nmap.outputs["Normal"]

    if oil_can_bump > 0.005:
        n_oil = nt.nodes.new("ShaderNodeTexNoise")
        n_oil.location = (-440, -1120)
        n_oil.inputs["Scale"].default_value = 1.65
        n_oil.inputs["Detail"].default_value = 5.0
        n_oil.inputs["Roughness"].default_value = 0.55
        nt.links.new(tc.outputs["Object"], n_oil.inputs["Vector"])

        n_micro = nt.nodes.new("ShaderNodeTexNoise")
        n_micro.location = (-440, -1320)
        n_micro.inputs["Scale"].default_value = 24.0
        n_micro.inputs["Detail"].default_value = 4.0
        nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

        mix_b = nt.nodes.new("ShaderNodeMix")
        mix_b.data_type = "FLOAT"
        mix_b.location = (-160, -1180)
        mix_b.inputs[0].default_value = 0.30
        nt.links.new(n_oil.outputs["Fac"], mix_b.inputs[2])
        nt.links.new(n_micro.outputs["Fac"], mix_b.inputs[3])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (220, -980)
        bump.inputs["Strength"].default_value = oil_can_bump
        bump.inputs["Distance"].default_value = 0.012
        nt.links.new(mix_b.outputs[0], bump.inputs["Height"])
        if nor_stream is not None:
            nt.links.new(nor_stream, bump.inputs["Normal"])
        nor_stream = bump.outputs["Normal"]

    if nor_stream is not None:
        nt.links.new(nor_stream, bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def _build_heatblued_scorched_shader(mat: bpy.types.Material, soot_level: float = 0.42) -> None:
    """Realistic scorched heat-blued titanium exhaust liner with matte carbon soot (ZERO toy sheen!)."""
    mat.use_nodes = True
    mat.metallic = 0.84
    mat.roughness = 0.48
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (860, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (540, 0)
    bsdf.inputs["Metallic"].default_value = 0.84
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.40
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-680, 0)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-440, 220)
    lw.inputs["Blend"].default_value = 0.35

    n_heat = nt.nodes.new("ShaderNodeTexNoise")
    n_heat.location = (-440, -20)
    n_heat.inputs["Scale"].default_value = 5.5
    n_heat.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], n_heat.inputs["Vector"])

    mix_f = nt.nodes.new("ShaderNodeMix")
    mix_f.data_type = "FLOAT"
    mix_f.location = (-200, 140)
    mix_f.inputs[0].default_value = 0.48
    nt.links.new(lw.outputs["Facing"], mix_f.inputs[2])
    nt.links.new(n_heat.outputs["Fac"], mix_f.inputs[3])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (20, 180)
    cr = ramp.color_ramp
    cr.elements[0].position = 0.16
    cr.elements[0].color = (0.045, 0.048, 0.056, 1.0)  # scorched soot-dark gunmetal
    e1 = cr.elements.new(0.46)
    e1.color = (0.10, 0.12, 0.24, 1.0)                # deep heat-blued cobalt
    e2 = cr.elements.new(0.70)
    e2.color = (0.20, 0.13, 0.19, 1.0)                # tempered violet-bronze
    cr.elements[1].position = 0.90
    cr.elements[1].color = (0.30, 0.23, 0.15, 1.0)    # straw heat-temper

    # Matte soot overlay darkening & raising roughness
    n_soot = nt.nodes.new("ShaderNodeTexNoise")
    n_soot.location = (-440, -260)
    n_soot.inputs["Scale"].default_value = 2.6
    n_soot.inputs["Detail"].default_value = 7.0
    nt.links.new(tc.outputs["Object"], n_soot.inputs["Vector"])

    soot_mr = nt.nodes.new("ShaderNodeMapRange")
    soot_mr.clamp = True
    soot_mr.location = (-160, -240)
    soot_mr.inputs["From Min"].default_value = 0.38
    soot_mr.inputs["From Max"].default_value = 0.72
    soot_mr.inputs["To Min"].default_value = 0.0
    soot_mr.inputs["To Max"].default_value = soot_level
    nt.links.new(n_soot.outputs["Fac"], soot_mr.inputs["Value"])

    mix_soot = nt.nodes.new("ShaderNodeMix")
    mix_soot.data_type = "RGBA"
    mix_soot.location = (280, 160)
    mix_soot.inputs[7].default_value = (0.018, 0.018, 0.020, 1.0)
    nt.links.new(soot_mr.outputs["Result"], mix_soot.inputs[0])
    nt.links.new(ramp.outputs["Color"], mix_soot.inputs[6])
    nt.links.new(mix_f.outputs[0], ramp.inputs["Fac"])
    nt.links.new(mix_soot.outputs[2], bsdf.inputs["Base Color"])

    # Roughness: 0.38 on bare tempered metal up to 0.76 in matte carbon soot patches!
    r_mr = nt.nodes.new("ShaderNodeMapRange")
    r_mr.clamp = True
    r_mr.location = (220, -180)
    r_mr.inputs["From Min"].default_value = 0.0
    r_mr.inputs["From Max"].default_value = soot_level if soot_level > 0.01 else 0.4
    r_mr.inputs["To Min"].default_value = 0.38
    r_mr.inputs["To Max"].default_value = 0.74
    nt.links.new(soot_mr.outputs["Result"], r_mr.inputs["Value"])
    nt.links.new(r_mr.outputs["Result"], bsdf.inputs["Roughness"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def _build_smoked_canopy_shader(mat: bpy.types.Material, stealth_tint: bool = False) -> None:
    """Realistic smoked optical aerospace canopy glass (sharp Fresnel reflection, ZERO cyan plastic look!)."""
    mat.use_nodes = True
    mat.roughness = 0.035
    mat.metallic = 0.08
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (320, 0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-80, 180)
    lw.inputs["Blend"].default_value = 0.22 if stealth_tint else 0.14

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (40, 40)
    # Subtle neutral-smoked tint for Wyvern; darker gold-smoke radar-blocking stealth tint for Shrike
    transp.inputs["Color"].default_value = (0.44, 0.42, 0.36, 1.0) if stealth_tint else (0.76, 0.80, 0.82, 1.0)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.location = (40, -140)
    glossy.inputs["Color"].default_value = (0.58, 0.54, 0.44, 1.0) if stealth_tint else (0.72, 0.76, 0.80, 1.0)
    glossy.inputs["Roughness"].default_value = 0.035

    nt.links.new(lw.outputs["Fresnel"], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def _build_matte_stencil_shader(mat: bpy.types.Material, atlas_path: str) -> None:
    """Matte painted aircraft stencil shader (Coat=0, Roughness=0.68, Emission=0 -> real painted paint!)."""
    mat.use_nodes = True
    mat.roughness = 0.68
    mat.metallic = 0.04
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)
    bsdf.inputs["Roughness"].default_value = 0.68
    bsdf.inputs["Metallic"].default_value = 0.04
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.26
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.0
    if bsdf.inputs.get("Emission Strength") is not None:
        bsdf.inputs["Emission Strength"].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-480, 0)
    img = _load_image_cached(atlas_path, f"s1a_stencil_{os.path.basename(atlas_path)}", "sRGB", force_reload=True)
    if img is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.location = (-200, 0)
        tex.extension = "CLIP"
        tex.image = img
        nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.18, 0.19, 0.18, 1.0)

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def apply_photoreal_matte_pbr(
    mats: dict[str, bpy.types.Material],
    ship_palette: str = "wyvern",
    stencil_atlas_path: str | None = None,
) -> dict[str, bpy.types.Material]:
    """Deterministic post-pass transforming all 34 Tessel Yards slots into film-grade weathered matte-satin PBR!

    Clones every material datablock into ship-unique names (`WYV55_*` or `SHK55_*`) so Wyvern and Shrike
    are 100% isolated in memory and export with `valid_multi_material: true` straight into GLB.
    """
    pfx = "WYV55" if ship_palette == "wyvern" else "SHK55"
    out_mats: dict[str, bpy.types.Material] = {}

    for slot, src_mat in mats.items():
        new_name = f"{pfx}_{slot}"
        old = bpy.data.materials.get(new_name)
        if old is not None:
            try:
                bpy.data.materials.remove(old)
            except Exception:
                pass
        m = src_mat.copy()
        m.name = new_name
        out_mats[slot] = m

    # ALWAYS generate ship-specific weathered matte squadron stencil atlas (ZERO toy orange!)
    if ship_palette == "wyvern":
        if stencil_atlas_path is None:
            stencil_atlas_path = os.path.join(WYVERN_OUT_DIR, "wyvern_v5_stencils_atlas.png")
        generate_ship_stencil_atlas(
            stencil_atlas_path,
            callsign="WYVERN // V-09",
            sub_label="HEAVY TACTICAL DROPSHIP",
            bg_dark=(46, 50, 46),
            bg_light=(164, 160, 150),
            accent_bar=(88, 97, 80),
            chalk_ink=(222, 219, 208),
            dark_ink=(36, 40, 44),
        )
    else:
        if stencil_atlas_path is None:
            shk_dir = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v5", "shrike_v5")
            stencil_atlas_path = os.path.join(shk_dir, "shrike_v5_stencils_atlas.png")
        generate_ship_stencil_atlas(
            stencil_atlas_path,
            callsign="SHRIKE // VX-4",
            sub_label="STEALTH INTERCEPTOR WING",
            bg_dark=(38, 43, 50),
            bg_light=(126, 134, 144),
            accent_bar=(70, 99, 125),
            chalk_ink=(204, 210, 218),
            dark_ink=(30, 34, 40),
        )

    # 1. Ship-Specific Exterior Hull & Armor Palettes (ZERO bright toy orange, calibrated daylight reflectance!)
    if ship_palette == "wyvern":
        hull_specs = {
            # Weathered matte military warm chalk-grey (#A6A39A)
            "ty_hull_ceramic_white": (_hex_to_linear("#A6A39A"), 0.06, 0.62, 0.78, 0.28, "ship_hull_composite", 0.68, 0.34, 0.14, 0.11, 0.24, 0.065),
            # Desaturated olive-drab aerospace armor (#586150) — replaces ALL toy orange hull/bunk/kit trim!
            "ty_hull_accent_amber":  (_hex_to_linear("#586150"), 0.10, 0.62, 0.78, 0.28, "ship_hull_composite", 0.75, 0.34, 0.14, 0.10, 0.26, 0.060),
            # Dark gunship charcoal structural chassis (#373E46) — rich readable dark alloy under daylight!
            "ty_hull_gunmetal":      (_hex_to_linear("#373E46"), 0.50, 0.50, 0.68, 0.35, "ship_hull_composite", 0.78, 0.42, 0.13, 0.10, 0.30, 0.065),
            # Weathered dull gunship slate-alloy (#666D75)
            "ty_hull_slate":         (_hex_to_linear("#666D75"), 0.44, 0.50, 0.66, 0.35, "ship_hull_composite", 0.74, 0.38, 0.13, 0.10, 0.26, 0.055),
            # Faded dark tactical oxide-maroon (#66322B) — valve wheels & tiny industrial markers only
            "ty_hull_accent_crimson":(_hex_to_linear("#66322B"), 0.10, 0.64, 0.78, 0.28, "ship_hull_composite", 0.85, 0.28, 0.10, 0.08, 0.16, 0.045),
            # Dead-matte ballistic carbon composite (#252A30)
            "ty_armor_carbon":       (_hex_to_linear("#252A30"), 0.18, 0.66, 0.82, 0.26, "ship_hull_composite", 1.15, 0.38, 0.12, 0.08, 0.18, 0.055),
        }
    else:
        hull_specs = {
            # Dead-matte radar-absorbent carbon-graphite stealth skin (#323842 — real F-35 Have Glass V!)
            "ty_hull_gunmetal":      (_hex_to_linear("#323842"), 0.22, 0.64, 0.80, 0.28, "ship_hull_composite", 0.82, 0.38, 0.14, 0.11, 0.28, 0.060),
            # Dull weathered brushed-titanium leading chines & dorsal fairings (#828B96)
            "ty_hull_ceramic_white": (_hex_to_linear("#828B96"), 0.56, 0.46, 0.62, 0.38, "ship_hull_composite", 0.72, 0.34, 0.12, 0.10, 0.26, 0.055),
            # Low-vis dark graphite-slate composite armor (#48515D)
            "ty_hull_slate":         (_hex_to_linear("#48515D"), 0.34, 0.56, 0.72, 0.32, "ship_hull_composite", 0.76, 0.38, 0.13, 0.10, 0.26, 0.055),
            # Restrained low-visibility muted gunship steel-blue squadron stripe (#46637D) — ZERO orange!
            "ty_hull_accent_amber":  (_hex_to_linear("#46637D"), 0.14, 0.62, 0.76, 0.28, "ship_hull_composite", 0.80, 0.32, 0.12, 0.08, 0.20, 0.050),
            # Muted dark charcoal-steel secondary trim (#4F5864)
            "ty_hull_accent_crimson":(_hex_to_linear("#4F5864"), 0.26, 0.60, 0.74, 0.30, "ship_hull_composite", 0.85, 0.30, 0.10, 0.08, 0.18, 0.045),
            # Ultra-matte radar-absorbent carbon intake/weapon channel (#22262C)
            "ty_armor_carbon":       (_hex_to_linear("#22262C"), 0.14, 0.70, 0.84, 0.24, "ship_hull_composite", 1.15, 0.36, 0.12, 0.08, 0.16, 0.050),
        }

    for slot, (rgb, met, r0, r1, spec, stem, uvs, nstr, samp, psh, ewear, obump) in hull_specs.items():
        if slot in out_mats:
            _build_weathered_matte_shader(
                out_mats[slot], rgb, met, r0, r1, spec_ior=spec,
                tex_stem=stem, uv_scale=uvs, normal_strength=nstr,
                ao_dist=0.45, ao_strength=0.36, streak_amp=samp,
                panel_shift=psh, edge_wear=ewear, oil_can_bump=obump,
            )

    # 2. Precision Aerospace Metals (Brushed dull titanium 0.40-0.56, chrome strictly on hydraulic rods!)
    metal_specs = {
        "ty_titanium_bare": (_hex_to_linear("#7D838A"), 0.84, 0.40, 0.56, 0.42, "ship_machinery", 1.25, 0.26, 0.10, 0.08, 0.14, 0.045),
        "ty_copper_coil":   (_hex_to_linear("#8D5933"), 0.82, 0.42, 0.58, 0.40, "ship_machinery", 1.30, 0.24, 0.08, 0.06, 0.10, 0.040),
        "ty_brass_fitting": (_hex_to_linear("#8A7342"), 0.80, 0.42, 0.58, 0.40, "ship_machinery", 1.30, 0.22, 0.08, 0.06, 0.10, 0.035),
    }
    for slot, (rgb, met, r0, r1, spec, stem, uvs, nstr, samp, psh, ewear, obump) in metal_specs.items():
        if slot in out_mats:
            _build_weathered_matte_shader(
                out_mats[slot], rgb, met, r0, r1, spec_ior=spec,
                tex_stem=stem, uv_scale=uvs, normal_strength=nstr,
                ao_dist=0.40, ao_strength=0.42, streak_amp=samp,
                panel_shift=psh, edge_wear=ewear, oil_can_bump=obump,
            )
    if "ty_titanium_heatblued" in out_mats:
        _build_heatblued_scorched_shader(out_mats["ty_titanium_heatblued"], soot_level=0.48 if ship_palette == "shrike" else 0.38)
    # Keep mirror chrome strictly on tiny hydraulic piston rods only!
    if "ty_chrome_rod" in out_mats:
        m_ch = out_mats["ty_chrome_rod"]
        m_ch.use_nodes = True
        for n in m_ch.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Metallic"].default_value = 0.96
                if not n.inputs["Roughness"].is_linked:
                    n.inputs["Roughness"].default_value = 0.16
                if n.inputs.get("Coat Weight") is not None:
                    n.inputs["Coat Weight"].default_value = 0.0

    # 3. Matte-Satin Weathered Interior Walls, Bulkheads & Decking (Roughness 0.54-0.76, ZERO glossy shine!)
    int_specs = {
        "ty_int_wall_light":  (_hex_to_linear("#908D84"), 0.05, 0.58, 0.74, 0.28, "ship_interior_wall", 0.65, 0.30, 0.10, 0.08, 0.14, 0.045),
        "ty_int_wall_mid":    (_hex_to_linear("#4E555B"), 0.34, 0.56, 0.72, 0.32, "ship_interior_wall", 0.75, 0.36, 0.11, 0.08, 0.18, 0.050),
        "ty_int_frame_dark":  (_hex_to_linear("#262B30"), 0.46, 0.54, 0.70, 0.34, "ship_hull_composite",0.82, 0.40, 0.11, 0.08, 0.20, 0.050),
        "ty_floor_deck_tile": (_hex_to_linear("#353A3F"), 0.42, 0.58, 0.76, 0.30, "ship_deck_grate",    0.92, 0.48, 0.13, 0.09, 0.22, 0.060),
        "ty_floor_grate":     (_hex_to_linear("#484D52"), 0.72, 0.50, 0.68, 0.36, "ship_deck_grate",    1.25, 0.55, 0.12, 0.08, 0.20, 0.055),
    }
    for slot, (rgb, met, r0, r1, spec, stem, uvs, nstr, samp, psh, ewear, obump) in int_specs.items():
        if slot in out_mats:
            _build_weathered_matte_shader(
                out_mats[slot], rgb, met, r0, r1, spec_ior=spec,
                tex_stem=stem, uv_scale=uvs, normal_strength=nstr,
                ao_dist=0.45, ao_strength=0.48, streak_amp=samp,
                panel_shift=psh, edge_wear=ewear, oil_can_bump=obump,
            )

    # 4. Authentic Calmed Industrial Conduits, Worn Tactical Fabrics & Faded Ochre Hazard Trim!
    soft_specs = {
        # Oxidized dull copper-ochre power pipes (NO bright safety orange!)
        "ty_pipe_power_amber":  (_hex_to_linear("#895B32"), 0.30, 0.56, 0.70, 0.30, "ship_machinery", 1.25, 0.20, 0.09, 0.06, 0.12, 0.040),
        # Muted weathered steel-teal coolant pipes
        "ty_pipe_coolant_cyan": (_hex_to_linear("#3A6673"), 0.32, 0.54, 0.68, 0.30, "ship_machinery", 1.25, 0.20, 0.09, 0.06, 0.12, 0.040),
        # Dark oxide-red fuel pipes
        "ty_pipe_fuel_red":     (_hex_to_linear("#6B2C25"), 0.26, 0.58, 0.72, 0.30, "ship_machinery", 1.25, 0.20, 0.09, 0.06, 0.12, 0.040),
        # Faded chipped industrial ochre hazard trim (ramp thresholds / subtle latches)
        "ty_hazard_yellow":     (_hex_to_linear("#96783A"), 0.08, 0.66, 0.80, 0.26, "ship_hull_composite", 1.00, 0.26, 0.12, 0.08, 0.20, 0.045),
        # Dead-matte braided black rubber hoses
        "ty_hose_rubber":       (_hex_to_linear("#1A1C1E"), 0.00, 0.82, 0.94, 0.18, "ship_fabric",    2.20, 0.42, 0.08, 0.05, 0.05, 0.040),
        # Worn flight seat charcoal-olive ballistic weave
        "ty_fabric_seat":       (_hex_to_linear("#2C302D"), 0.00, 0.84, 0.94, 0.16, "ship_fabric",    1.80, 0.55, 0.08, 0.06, 0.04, 0.040),
        # Worn tactical olive-khaki canvas crew bunk!
        "ty_fabric_bunk":       (_hex_to_linear("#5B614D"), 0.00, 0.86, 0.95, 0.14, "ship_fabric",    1.55, 0.55, 0.08, 0.06, 0.04, 0.040),
    }
    for slot, (rgb, met, r0, r1, spec, stem, uvs, nstr, samp, psh, ewear, obump) in soft_specs.items():
        if slot in out_mats:
            _build_weathered_matte_shader(
                out_mats[slot], rgb, met, r0, r1, spec_ior=spec,
                tex_stem=stem, uv_scale=uvs, normal_strength=nstr,
                ao_dist=0.40, ao_strength=0.44, streak_amp=samp,
                panel_shift=psh, edge_wear=ewear, oil_can_bump=obump,
            )

    # 5. Realistic Smoked Canopy Glass & Matte Painted Stencils + Restrained Emissives
    if "ty_canopy_glass" in out_mats:
        _build_smoked_canopy_shader(out_mats["ty_canopy_glass"], stealth_tint=(ship_palette == "shrike"))
    if "ty_decal_stencil" in out_mats:
        _build_matte_stencil_shader(out_mats["ty_decal_stencil"], stencil_atlas_path)

    # Tone down overly cartoony glowing amber LED strips into realistic restrained instrument indicators
    if "ty_emi_amber" in out_mats:
        for n in out_mats["ty_emi_amber"].node_tree.nodes:
            if n.type == "EMISSION":
                n.inputs["Color"].default_value = (0.95, 0.62, 0.22, 1.0)
                n.inputs["Strength"].default_value = 3.2
            elif n.type == "BSDF_PRINCIPLED" and n.inputs.get("Emission Color") is not None:
                n.inputs["Emission Color"].default_value = (0.95, 0.62, 0.22, 1.0)
                n.inputs["Emission Strength"].default_value = 3.2
    if "ty_emi_ion_blue" in out_mats:
        for n in out_mats["ty_emi_ion_blue"].node_tree.nodes:
            if n.type == "EMISSION":
                n.inputs["Color"].default_value = (0.16, 0.60, 0.96, 1.0)
                n.inputs["Strength"].default_value = 4.6
            elif n.type == "BSDF_PRINCIPLED" and n.inputs.get("Emission Color") is not None:
                n.inputs["Emission Color"].default_value = (0.16, 0.60, 0.96, 1.0)
                n.inputs["Emission Strength"].default_value = 4.6

    # Guarantee Coat Weight == 0.0 on EVERY non-glass Principled BSDF material!
    for slot, m in out_mats.items():
        if slot in ("ty_canopy_glass", "ty_glass_clear") or not m.use_nodes:
            continue
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED" and n.inputs.get("Coat Weight") is not None:
                n.inputs["Coat Weight"].default_value = 0.0

    return out_mats


# ---------------------------------------------------------------------------
# Precision Aerospace Lofting Helpers
# ---------------------------------------------------------------------------

def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _add_thick_ribbon(
    b: ShipKitBuilder,
    outer_rows: list[list[tuple[float, float, float]]],
    inner_rows: list[list[tuple[float, float, float]]],
    mat: str,
    bucket: str = "heavy",
    cap_start: bool = True,
    cap_end: bool = True,
) -> None:
    """Lofts a true closed thick curved hull shell strip (outer + inner surface + edges -> ZERO open backfaces)."""
    if len(outer_rows) < 2 or len(outer_rows) != len(inner_rows):
        return
    closed_secs = [list(o_row) + list(reversed(i_row)) for o_row, i_row in zip(outer_rows, inner_rows)]
    b.loft_sections(closed_secs, mat=mat, bucket=bucket, cap_start=cap_start, cap_end=cap_end, closed_ring=True)


def _hull_half_profile(x: float) -> list[tuple[float, float]]:
    """Compound-curved dropship half-profile (y >= 0, z) along fuselage X in [-6.80, +12.45].

    Features a muscular high-shouldered midships armored hull transitioning into an unmistakable
    OVERHANGING ARMORED RAPTOR PROW above a TUCKED VENTRAL CHIN STEP (X > +8.40)!

      0: belly_cl   (0,      z_bel)
      1: belly_edge (y_bel,  z_bel)
      2: lower_knee (y_low,  z_low)
      3: belt_chine (y_belt, z_belt)
      4: shoulder   (y_sh,   z_sh)
      5: crown_edge (y_cr,   z_cr)
      6: spine_cl   (0,      z_top)
    """
    stations = [
        # x,     y_bel, z_bel, y_low, z_low, y_belt, z_belt, y_sh,  z_sh,  y_cr,  z_cr,  z_top
        (-6.80,  1.44, -0.52,  2.10,  0.24,  2.26,   1.04,   1.94,  2.18,  1.18,  2.80,  2.92),
        (-4.80,  1.52, -0.56,  2.28,  0.26,  2.46,   1.08,   2.08,  2.22,  1.24,  2.88,  3.02),
        (-1.00,  1.54, -0.56,  2.32,  0.26,  2.50,   1.08,   2.10,  2.24,  1.26,  2.90,  3.04),
        (+3.80,  1.50, -0.54,  2.26,  0.24,  2.42,   1.04,   2.04,  2.20,  1.22,  2.88,  3.02),
        (+4.85,  1.40, -0.50,  2.06,  0.22,  2.20,   0.98,   1.76,  2.08,  1.04,  2.72,  2.84),
        (+6.20,  1.18, -0.46,  1.68,  0.18,  1.86,   0.86,   1.38,  1.66,  0.80,  2.20,  2.28),
        (+8.20,  0.90, -0.40,  1.34,  0.16,  1.52,   0.68,   1.12,  1.12,  0.60,  1.38,  1.42),
        # Sharp TUCKED VENTRAL CHIN STEP begins behind overhanging armored raptor brow!
        (+9.35,  0.66, -0.02,  1.12,  0.28,  1.36,   0.62,   0.96,  0.88,  0.54,  0.98,  1.00),
        (+10.75, 0.56, +0.26,  0.98,  0.42,  1.18,   0.64,   0.86,  0.82,  0.50,  0.89,  0.91),
        (+11.85, 0.42, +0.34,  0.76,  0.44,  0.90,   0.58,   0.66,  0.70,  0.38,  0.75,  0.77),
        (+12.45, 0.24, +0.38,  0.42,  0.44,  0.52,   0.52,   0.38,  0.58,  0.22,  0.61,  0.62),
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
    cy, cz = 0.0, 1.18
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


# ---------------------------------------------------------------------------
# 1. OVERHANGING ARMORED RAPTOR PROW, FLUSH DROPSHIP CANOPY & MAIN FUSELAGE
# ---------------------------------------------------------------------------

def _build_wyvern_fuselage(b: ShipKitBuilder) -> None:
    """Sculpts Wyvern V5.5's overhanging raptor prow, tucked weaponized chin, armored cockpit & hollow hull."""
    # ------------------------------------------------------------------
    # A. OVERHANGING ARMORED RAPTOR PROW + TUCKED VENTRAL CHIN STEP (X = +9.35 -> +12.45)
    # ------------------------------------------------------------------
    prow_xs = [9.35, 9.95, 10.75, 11.45, 12.00, 12.45]
    prow_secs = []
    for x in prow_xs:
        p = _hull_half_profile(x)
        ring = [(x, y, z) for y, z in p] + [(x, -y, z) for y, z in reversed(p[1:-1])]
        prow_secs.append(ring)
    b.loft_sections(prow_secs, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

    # Compound-curved matte chalk-grey upper raptor beak hood + olive-drab armored cheek jaws!
    hood_xs = [9.32, 10.10, 10.95, 11.75, 12.35]
    hood_o, hood_i = [], []
    for x in hood_xs:
        p = _hull_half_profile(x)
        upper = [p[4], p[5], p[6], (-p[5][0], p[5][1]), (-p[4][0], p[4][1])]
        hood_i.append([(x, y * 1.008, z + 0.008) for y, z in upper])
        hood_o.append([(x, y * 1.032, z + 0.056) for y, z in upper])
    _add_thick_ribbon(b, hood_o, hood_i, mat="ty_hull_ceramic_white", bucket="plate")

    # Sculpted overhanging blunt-beveled dull brushed-titanium raptor prow nose guard (ZERO pointy cone!)
    b.loft_sections([
        [(11.95, -0.68, 0.44), (11.95, +0.68, 0.44), (11.95, +0.58, 0.78), (11.95, -0.58, 0.78)],
        [(12.52, -0.44, 0.40), (12.52, +0.44, 0.40), (12.52, +0.36, 0.64), (12.52, -0.36, 0.64)],
        [(12.66, -0.34, 0.42), (12.66, +0.34, 0.42), (12.66, +0.28, 0.56), (12.66, -0.28, 0.56)],
    ], mat="ty_titanium_bare", bucket="heavy")
    # Recessed dark armored center nose ridge (kept sleek below Pilot POV sightline!)
    b.loft_sections([
        [(9.45, -0.18, 0.99), (9.45, +0.18, 0.99), (9.45, +0.14, 1.03), (9.45, -0.14, 1.03)],
        [(11.15, -0.16, 0.89), (11.15, +0.16, 0.89), (11.15, +0.12, 0.93), (11.15, -0.12, 0.93)],
        [(12.35, -0.11, 0.67), (12.35, +0.11, 0.67), (12.35, +0.08, 0.71), (12.35, -0.08, 0.71)],
    ], mat="ty_hull_slate", bucket="mech")

    for sy in (-1.0, 1.0):
        # Muscular overhanging olive-drab armored prow mandible jaw plates (framing the tucked chin!)
        jaw_secs = [
            [(9.25, sy * 0.96, 0.56), (9.25, sy * 1.44, 0.52), (9.25, sy * 1.38, 0.88), (9.25, sy * 0.92, 0.90)],
            [(10.80, sy * 0.80, 0.48), (10.80, sy * 1.28, 0.46), (10.80, sy * 1.18, 0.84), (10.80, sy * 0.76, 0.86)],
            [(12.15, sy * 0.48, 0.40), (12.15, sy * 0.88, 0.40), (12.15, sy * 0.76, 0.68), (12.15, sy * 0.44, 0.70)],
        ]
        if sy < 0:
            jaw_secs = [list(reversed(s)) for s in jaw_secs]
        b.loft_sections(jaw_secs, mat="ty_hull_accent_amber", bucket="heavy")
        # Brushed titanium leading nose cheek blade edge
        b.beam((9.45, sy * 1.42, 0.62), (12.22, sy * 0.86, 0.48), 0.075, 0.095, "ty_titanium_bare", bucket="mech")
        # Tucked ventral chin cannon recess cheek pods under the overhanging jaw!
        b.chamfer_box((9.75, sy * 0.78, +0.06), (1.35, 0.46, 0.44), cut=0.05, mat="ty_armor_carbon", bucket="heavy")
        # Weathered WYVERN // V-09 nose squadron stencil on jaw flank
        b.stencil_quad((10.55, sy * 1.31, 0.68), 0.96, 0.24, region="tessel_badge",
                       facing="+Y" if sy > 0 else "-Y", yaw_z=sy * -0.19)

    # Tucked Ventral Chin Recessed Twin-Eye EO/IR Sensor Turret Blister (under the overhanging raptor beak!)
    b.chamfer_box((10.95, 0.0, +0.28), (1.30, 0.92, 0.34), cut=0.06, mat="ty_armor_carbon", bucket="heavy")
    b.chamfer_box((11.20, 0.0, +0.10), (0.86, 0.66, 0.28), cut=0.05, mat="ty_hull_gunmetal", bucket="mech")
    for sy in (-0.18, +0.18):
        b.cylinder((11.58, sy, +0.08), 0.115, 0.16, "ty_hull_slate", segs=22, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((11.65, sy, +0.08), 0.082, 0.04, "ty_glass_clear", segs=20, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((11.63, sy, +0.08), 0.065, 0.048, 0.02, "ty_emi_cyan", segs=20, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))

    # ------------------------------------------------------------------
    # B. COCKPIT TUB LOWER HULL SHELL (X = +4.85 -> +9.35, OPEN ABOVE SILL FOR CANOPY!)
    # ------------------------------------------------------------------
    cockpit_xs = [4.85, 5.60, 6.45, 7.40, 8.35, 9.35]
    ck_out, ck_in = [], []
    for x in cockpit_xs:
        p = _hull_half_profile(x)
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

    # Sloped matte warm-chalk armored cockpit cheek shields + olive-drab sill rails + RESCUE stencils
    for sy in (-1.0, 1.0):
        ch_o, ch_i = [], []
        for x in [4.90, 6.30, 7.90, 9.25]:
            p = _hull_half_profile(x)
            y2, z2 = p[2]
            y3, z3 = p[3]
            ym, zm = _lerp(y2, y3, 0.18), _lerp(z2, z3, 0.18)
            pts_o = [(x, sy * (ym + 0.055), zm), (x, sy * (y3 + 0.058), z3 + 0.02)]
            pts_i = [(x, sy * (ym + 0.010), zm), (x, sy * (y3 + 0.010), z3)]
            if sy < 0:
                pts_o.reverse()
                pts_i.reverse()
            ch_o.append(pts_o)
            ch_i.append(pts_i)
        _add_thick_ribbon(b, ch_o, ch_i, mat="ty_hull_ceramic_white", bucket="plate")
        b.stencil_quad((7.25, sy * 1.72, 0.56), 0.64, 0.16, region="rescue_canopy",
                       facing="+Y" if sy > 0 else "-Y", yaw_z=sy * -0.17)
        # Olive-drab armored sill bumper rail (ZERO bright orange!)
        b.beam((4.92, sy * 2.24, 0.96), (9.30, sy * 1.38, 0.64), 0.075, 0.11, "ty_hull_accent_amber", bucket="mech")

    # ------------------------------------------------------------------
    # C. LOW-PROFILE FLUSH ARMORED 2-SEAT DROPSHIP CANOPY (X = +9.35 -> +4.85)
    #    Heavily armored gunship cheek brow + tight angular viewports + clear panoramic windscreen!
    # ------------------------------------------------------------------
    c_sill_r = [(9.35, 1.32, 0.62), (8.20, 1.50, 0.72), (6.75, 1.78, 0.84), (5.50, 2.02, 0.94), (4.85, 2.18, 0.98)]
    c_mid_r  = [(9.30, 0.96, 0.86), (8.15, 1.12, 1.14), (6.70, 1.36, 1.58), (5.50, 1.58, 1.94), (4.85, 1.76, 2.08)]
    c_top_r  = [(9.26, 0.52, 0.98), (8.10, 0.62, 1.44), (6.65, 0.78, 2.06), (5.50, 0.92, 2.54), (4.85, 1.04, 2.72)]

    def _mir(rail):
        return [(x, -y, z) for x, y, z in rail]

    c_sill_l, c_mid_l, c_top_l = _mir(c_sill_r), _mir(c_mid_r), _mir(c_top_r)

    # Heavy beveled gunship structural canopy frame beams (NO center bar blocking Pilot POV!)
    for rail in (c_sill_r, c_sill_l, c_mid_r, c_mid_l, c_top_r, c_top_l):
        for i in range(len(rail) - 1):
            w_rib = 0.115 if rail in (c_sill_r, c_sill_l) else 0.095
            b.beam(rail[i], rail[i + 1], w_rib, w_rib, "ty_hull_gunmetal", bucket="heavy")
            b.beam(rail[i], rail[i + 1], w_rib * 0.48, w_rib * 1.16, "ty_hull_slate", bucket="mech")
    for idx, thick in ((0, 0.105), (2, 0.105), (3, 0.140), (4, 0.180)):
        hoop = [c_sill_l[idx], c_mid_l[idx], c_top_l[idx], c_top_r[idx], c_mid_r[idx], c_sill_r[idx]]
        for k in range(len(hoop) - 1):
            b.beam(hoop[k], hoop[k + 1], thick, thick * 1.18, "ty_hull_gunmetal", bucket="heavy")

    # Armored roof brow cowl over rear cockpit (idx 2..4) blending smoothly into dorsal deck!
    cowl_o, cowl_i = [], []
    for idx in (2, 3, 4):
        pt = c_top_r[idx]
        z_cl = pt[2] + (0.12 if idx >= 3 else 0.07)
        cowl_o.append([(pt[0], -pt[1] - 0.06, pt[2] + 0.02), (pt[0], 0.0, z_cl + 0.10), (pt[0], pt[1] + 0.06, pt[2] + 0.02)])
        cowl_i.append([(pt[0], -pt[1] + 0.02, pt[2] - 0.07), (pt[0], 0.0, z_cl - 0.06), (pt[0], pt[1] - 0.02, pt[2] - 0.07)])
    _add_thick_ribbon(b, cowl_o, cowl_i, mat="ty_hull_accent_amber", bucket="plate")

    # Solid armored lower side cheek plates (dark gunship charcoal exterior + dark interior liner ->
    # crisp armored dropship flight deck with ZERO milky panels in Shot 1 or bright side walls in Shot 5!)
    for sgn in (-1.0, 1.0):
        sr = c_sill_r if sgn > 0 else c_sill_l
        mr = c_mid_r if sgn > 0 else c_mid_l
        tr = c_top_r if sgn > 0 else c_top_l
        lo_o, lo_i = [], []
        for idx in (0, 1, 2, 3, 4):
            row_o = [sr[idx], mr[idx]]
            row_i = [(p[0], p[1] - sgn * 0.11, p[2] - 0.03) for p in row_o]
            if sgn < 0:
                row_o.reverse()
                row_i.reverse()
            lo_o.append(row_o)
            lo_i.append(row_i)
        _add_thick_ribbon(b, lo_o, lo_i, mat="ty_int_frame_dark", bucket="plate")
        # Stepped olive-drab outer armored applique over lower cockpit cheek (strictly exterior only!)
        ext_o, ext_i = [], []
        for idx in (1, 2, 3):
            row_i = [(p[0], p[1] + sgn * 0.010, p[2]) for p in (sr[idx], mr[idx])]
            row_o = [(p[0], p[1] + sgn * 0.052, p[2] + 0.01) for p in (sr[idx], mr[idx])]
            if sgn < 0:
                row_i.reverse()
                row_o.reverse()
            ext_i.append(row_i)
            ext_o.append(row_o)
        _add_thick_ribbon(b, ext_o, ext_i, mat="ty_hull_accent_amber", bucket="plate")
        # Solid armored aft upper side cheek behind mid-hoop (idx 2..4)
        hi_o, hi_i = [], []
        for idx in (2, 3, 4):
            row_o = [mr[idx], tr[idx]]
            row_i = [(p[0], p[1] - sgn * 0.11, p[2] - 0.04) for p in row_o]
            if sgn < 0:
                row_o.reverse()
                row_i.reverse()
            hi_o.append(row_o)
            hi_i.append(row_i)
        _add_thick_ribbon(b, hi_o, hi_i, mat="ty_hull_accent_amber", bucket="plate")

    # Smoked Armored Optical Canopy Glass (Panoramic forward windscreen idx 0..2 + angular upper side flight viewports idx 0..2!)
    for i in range(2):
        b.loft_sections([
            [c_top_l[i], c_top_r[i], (c_top_r[i][0], c_top_r[i][1], c_top_r[i][2] - 0.018), (c_top_l[i][0], c_top_l[i][1], c_top_l[i][2] - 0.018)],
            [c_top_l[i + 1], c_top_r[i + 1], (c_top_r[i + 1][0], c_top_r[i + 1][1], c_top_r[i + 1][2] - 0.018), (c_top_l[i + 1][0], c_top_l[i + 1][1], c_top_l[i + 1][2] - 0.018)],
        ], mat="ty_canopy_glass", bucket="raw")
        for mr, tr, sgn in ((c_mid_r, c_top_r, 1.0), (c_mid_l, c_top_l, -1.0)):
            b.loft_sections([
                [mr[i], tr[i], (tr[i][0], tr[i][1] - sgn * 0.014, tr[i][2] - 0.010), (mr[i][0], mr[i][1] - sgn * 0.014, mr[i][2] - 0.010)],
                [mr[i + 1], tr[i + 1], (tr[i + 1][0], tr[i + 1][1] - sgn * 0.014, tr[i + 1][2] - 0.010), (mr[i + 1][0], mr[i + 1][1] - sgn * 0.014, mr[i + 1][2] - 0.010)],
            ], mat="ty_canopy_glass", bucket="raw")

    # ------------------------------------------------------------------
    # D. MAIN HOLLOW MULTI-CHINE MIDSHIPS FUSELAGE SHELL (X = -6.80 -> +4.85)
    # ------------------------------------------------------------------
    mid_xs = [-6.80, -5.00, -3.50, -2.10, -0.50, +1.50, +3.60, +4.85]

    def _sector_strip(xs, idx_list, flip_y=False, mat="ty_hull_gunmetal", bucket="heavy", wall_t=0.14):
        out_r, in_r = [], []
        sgn = -1.0 if flip_y else 1.0
        for x in xs:
            p = _hull_half_profile(x)
            pi = _inset_profile(p, wall_t=wall_t)
            o_row = [(x, sgn * p[k][0], p[k][1]) for k in idx_list]
            i_row = [(x, sgn * pi[k][0], pi[k][1]) for k in idx_list]
            if flip_y:
                o_row.reverse()
                i_row.reverse()
            out_r.append(o_row)
            in_r.append(i_row)
        _add_thick_ribbon(b, out_r, in_r, mat=mat, bucket=bucket)

    # Belly pan & lower stealth chines (both sides)
    belly_o, belly_i = [], []
    for x in mid_xs:
        p = _hull_half_profile(x)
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

    # Starboard upper wall (continuous) & Port upper wall (split cleanly around Port Cargo Viewport!)
    _sector_strip(mid_xs, [3, 4, 5], flip_y=True, mat="ty_hull_gunmetal", bucket="heavy")
    _sector_strip([-6.80, -5.00, -3.50], [3, 4, 5], flip_y=False, mat="ty_hull_gunmetal", bucket="heavy")
    _sector_strip([-2.10, -0.50, +1.50, +3.60, +4.85], [3, 4, 5], flip_y=False, mat="ty_hull_gunmetal", bucket="heavy")
    vp_hdr_o, vp_hdr_i = [], []
    for x in (-3.50, -2.10):
        p = _hull_half_profile(x)
        pi = _inset_profile(p, wall_t=0.14)
        vp_hdr_o.append([(x, p[4][0], p[4][1]), (x, p[5][0], p[5][1])])
        vp_hdr_i.append([(x, pi[4][0], pi[4][1]), (x, pi[5][0], pi[5][1])])
    _add_thick_ribbon(b, vp_hdr_o, vp_hdr_i, mat="ty_hull_gunmetal", bucket="heavy")
    outer_vp = [(-0.78, -0.52), (0.78, -0.52), (0.78, 0.52), (-0.78, 0.52)]
    inner_vp = [(-0.62, -0.38), (0.62, -0.38), (0.62, 0.38), (-0.62, 0.38)]
    b.hollow_frame_extrude(outer_vp, inner_vp, 0.92, axis="Y", center=(-2.80, 1.94, 1.48), mat="ty_hull_gunmetal", bucket="heavy")

    # Continuous Dorsal Roof Deck (X = -6.80 -> +4.85)
    roof_o, roof_i = [], []
    for x in mid_xs:
        p = _hull_half_profile(x)
        pi = _inset_profile(p, wall_t=0.14)
        roof_o.append([(x, p[5][0], p[5][1]), (x, p[6][0], p[6][1]), (x, -p[5][0], p[5][1])])
        roof_i.append([(x, pi[5][0], pi[5][1]), (x, pi[6][0], pi[6][1]), (x, -pi[5][0], pi[5][1])])
    _add_thick_ribbon(b, roof_o, roof_i, mat="ty_hull_gunmetal", bucket="heavy")

    # ------------------------------------------------------------------
    # E. WEATHERED MATTE WARM CHALK-GREY & OLIVE-DRAB STEPPED ARMOR CLADDING
    # ------------------------------------------------------------------
    for x0, x1, mat_p in (
        (+2.40, +4.75, "ty_hull_accent_amber"),
        (-0.80, +2.25, "ty_hull_ceramic_white"),
        (-4.10, -0.95, "ty_hull_ceramic_white"),
        (-6.65, -4.25, "ty_hull_slate"),
    ):
        po, pi = [], []
        for x in (x0, (x0 + x1) * 0.5, x1):
            p = _hull_half_profile(x)
            y5, z5 = p[5]
            z6 = p[6][1]
            po.append([(x, y5 * 0.98, z5 + 0.072), (x, 0.0, z6 + 0.078), (x, -y5 * 0.98, z5 + 0.072)])
            pi.append([(x, y5 * 0.96, z5 + 0.015), (x, 0.0, z6 + 0.015), (x, -y5 * 0.96, z5 + 0.015)])
        _add_thick_ribbon(b, po, pi, mat=mat_p, bucket="plate")

    # Side stepped armor panels (chalk-grey & desaturated olive-drab military break-up — ZERO toy orange!)
    for sy in (-1.0, 1.0):
        segs = [
            (-6.60, -3.65, "ty_hull_ceramic_white"),
            (-1.95, +1.40, "ty_hull_ceramic_white"),
            (+1.55, +4.65, "ty_hull_accent_amber"),
        ] if sy > 0 else [
            (-6.60, -3.50, "ty_hull_ceramic_white"),
            (-3.35, +1.40, "ty_hull_ceramic_white"),
            (+1.55, +4.65, "ty_hull_accent_amber"),
        ]
        for x0, x1, m_panel in segs:
            so, si = [], []
            for x in (x0, x1):
                p = _hull_half_profile(x)
                y3, z3 = p[3]
                y4, z4 = p[4]
                y5, z5 = p[5]
                pts_i = [(x, sy * (y3 + 0.015), z3 + 0.04), (x, sy * (y4 + 0.015), z4), (x, sy * (y5 + 0.015), z5 - 0.04)]
                pts_o = [(x, sy * (y3 + 0.070), z3 + 0.05), (x, sy * (y4 + 0.070), z4 + 0.01), (x, sy * (y5 + 0.060), z5 - 0.02)]
                if sy < 0:
                    pts_i.reverse()
                    pts_o.reverse()
                so.append(pts_o)
                si.append(pts_i)
            _add_thick_ribbon(b, so, si, mat=m_panel, bucket="plate")
        # Low-vis charcoal belt armor bumper rail + subtle weathered dull titanium trim strip!
        b.box((-0.90, sy * 2.54, 1.08), (11.20, 0.055, 0.16), "ty_hull_slate", bucket="mech")
        b.box((-0.90, sy * 2.56, 0.96), (10.80, 0.028, 0.036), "ty_titanium_bare", bucket="fine")
        # Faded chalk-on-olive military squadron ID stencils
        b.stencil_quad((+2.85, sy * 2.38, 1.62), 1.40, 0.34, region="tessel_badge", facing="+Y" if sy > 0 else "-Y")
        b.stencil_quad((-5.15, sy * 2.32, 1.56), 1.18, 0.28, region="tessel_stripe", facing="+Y" if sy > 0 else "-Y")

    # ------------------------------------------------------------------
    # F. LOW ARMORED VENTRAL LANDING-GEAR SPONSONS (Creates dramatic negative space under high gull-wings!)
    # ------------------------------------------------------------------
    for sy in (-1.0, 1.0):
        # Sculpted compound-angled lower dropship sponsons hugging lower hull (X = -5.60 -> +2.60, Y = 2.18 -> 3.68!)
        spon_secs = [
            [(+2.60, sy * 2.02, -0.32), (+2.60, sy * 2.66, -0.26), (+2.60, sy * 2.58, +0.44), (+2.60, sy * 2.06, +0.62)],
            [(+0.20, sy * 2.10, -0.44), (+0.20, sy * 3.54, -0.34), (+0.20, sy * 3.44, +0.58), (+0.20, sy * 2.20, +0.84)],
            [(-3.40, sy * 2.12, -0.46), (-3.40, sy * 3.66, -0.34), (-3.40, sy * 3.52, +0.62), (-3.40, sy * 2.22, +0.86)],
            [(-5.65, sy * 1.98, -0.38), (-5.65, sy * 2.86, -0.24), (-5.65, sy * 2.74, +0.48), (-5.65, sy * 2.08, +0.70)],
        ]
        if sy < 0:
            spon_secs = [list(reversed(s)) for s in spon_secs]
        b.loft_sections(spon_secs, mat="ty_hull_gunmetal", bucket="heavy")
        # Matte olive-drab armored sponson top applique + dull brushed titanium outer bumper edge + side cooling gills!
        b.chamfer_box((-1.60, sy * 2.94, +0.72), (4.60, 0.96, 0.14), cut=0.05, mat="ty_hull_accent_amber", bucket="plate")
        b.beam((+0.35, sy * 3.58, +0.16), (-3.55, sy * 3.68, +0.16), 0.08, 0.14, "ty_titanium_bare", bucket="mech")
        b.louver_slats((-0.60, sy * 3.62, +0.26), 1.35, 0.34, 0.05, count=7, angle_deg=30.0, mat="ty_armor_carbon",
                       rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi))
        # Forward sponson auxiliary atmospheric bleed scoop mouth
        b.chamfer_box((+2.20, sy * 2.52, +0.12), (0.62, 0.42, 0.48), cut=0.04, mat="ty_armor_carbon", bucket="mech")

    # ------------------------------------------------------------------
    # G. DEEP LOUVERED DORSAL RADIATOR SPINE & OFFSET STARBOARD COMMS DISH MAST!
    # ------------------------------------------------------------------
    # Deep recessed dorsal thermal radiator spine channel (X = -6.30 -> -2.75, Y = 0.0, Z = +2.98)
    b.hollow_frame_extrude(
        [(-1.82, -0.74), (+1.82, -0.74), (+1.82, +0.74), (-1.82, +0.74)],
        [(-1.66, -0.58), (+1.66, -0.58), (+1.66, +0.58), (-1.66, +0.58)],
        0.24, axis="Z", center=(-4.52, 0.0, 3.04), mat="ty_hull_gunmetal", bucket="heavy",
    )
    b.box((-4.52, 0.0, 2.96), (3.30, 1.14, 0.05), "ty_armor_carbon", bucket="mech")
    b.box((-4.52, 0.0, 2.99), (2.96, 0.78, 0.02), "ty_emi_radiator_cherry", bucket="raw")
    for i in range(28):
        fx = -6.08 + i * (3.12 / 27.0)
        b.box((fx, 0.0, 3.09), (0.022, 1.06, 0.14), "ty_titanium_heatblued" if i % 5 == 0 else "ty_hull_slate", bucket="fine")
    for ry in (-0.36, 0.0, +0.36):
        b.tube((-6.12, ry, 3.07), (-2.92, ry, 3.07), 0.022, "ty_copper_coil", segs=12)

    # ASYMMETRIC STARBOARD DORSAL COMMS / SENSOR MAST & TILTED OCTAGONAL DISH FAIRING (X=+3.15, Y=-1.04, Z=+3.02)
    b.chamfer_box((+3.15, -1.04, 3.06), (1.42, 0.56, 0.24), cut=0.05, mat="ty_hull_gunmetal", bucket="heavy")
    b.chamfer_box((+3.30, -1.04, 3.30), (0.64, 0.34, 0.36), cut=0.04, mat="ty_hull_slate", bucket="mech")
    # Tilted armored directional octagonal radar/comms dish + feed horn!
    b.push_tr((+3.36, -1.06, 3.68), (math.radians(-14.0), math.radians(+26.0), math.radians(-18.0)))
    b.ring((0.0, 0.0, 0.0), 0.44, 0.08, 0.07, "ty_hull_ceramic_white", segs=8, bucket="plate", rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((+0.04, 0.0, 0.0), 0.46, 0.40, 0.09, "ty_hull_gunmetal", segs=8, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((+0.14, 0.0, 0.0), 0.042, 0.28, "ty_titanium_bare", segs=14, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((+0.28, 0.0, 0.0), 0.065, 0.06, "ty_armor_carbon", segs=14, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    b.pop_xform()
    # Dual swept UHF whip/blade antennas + armored roof conduit cable on starboard fairing
    b.beam((+2.68, -1.16, 3.16), (+2.20, -1.24, 3.92), 0.022, 0.032, "ty_armor_carbon", bucket="fine")
    b.beam((+2.92, -0.90, 3.16), (+2.58, -0.94, 3.66), 0.018, 0.026, "ty_titanium_bare", bucket="fine")
    b.bezier_hose((+2.65, -1.02, 3.14), (+2.10, -0.98, 3.18), (+1.65, -0.82, 3.12), (+1.25, -0.72, 2.98),
                  radius=0.026, mat="ty_hose_rubber", clamp_mat="ty_titanium_bare", n_clamps=2, ribbed=True)

    # Heavy beveled aft cargo bay portal collar at X = -6.80 framing open rear ramp cleanly!
    aft_out = [(-2.18, 0.16), (2.18, 0.16), (2.26, 1.04), (1.94, 2.18), (1.18, 2.84), (-1.18, 2.84), (-1.94, 2.18), (-2.26, 1.04)]
    aft_in  = [(-1.58, 0.02), (1.58, 0.02), (1.58, 0.98), (1.52, 2.08), (1.02, 2.66), (-1.02, 2.66), (-1.52, 2.08), (-1.58, 0.98)]
    b.hollow_frame_extrude(aft_out, aft_in, 0.40, axis="X", center=(-6.82, 0.0, 0.0), mat="ty_int_frame_dark", bucket="heavy")
    for fy in (-0.82, 0.0, 0.82):
        b.box((-7.02, fy, 2.68), (0.14, 0.34, 0.08), "ty_hull_gunmetal", bucket="mech")
        b.box((-7.06, fy, 2.64), (0.06, 0.26, 0.03), "ty_emi_warm", bucket="raw")
    for sy in (-1.0, 1.0):
        b.cylinder((-7.00, sy * 1.44, 2.26), 0.062, 0.08, "ty_emi_amber", segs=16, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))


# ---------------------------------------------------------------------------
# 2. BOLD CRANKED GULL-WINGS + ARTICULATED MID-WING TILT-NACELLES + TWIN TAIL BOOMS!
# ---------------------------------------------------------------------------

def _build_wyvern_wings_and_tail_booms(b: ShipKitBuilder) -> None:
    """Sculpts unmistakable cranked gull-wings, mid-wing VTOL/main tilt-nacelle pods & twin tail booms!"""
    for sy in (-1.0, 1.0):
        def _wing_sec(y_abs: float, x_le: float, x_te: float, z_mid: float, thick: float) -> list[tuple[float, float, float]]:
            y = sy * y_abs
            ch = x_le - x_te
            x1 = x_le - ch * 0.16
            x2 = x_le - ch * 0.64
            ht = thick * 0.5
            pts = [
                (x_le, y, z_mid - ht * 0.12),
                (x1,   y, z_mid + ht * 0.94),
                (x2,   y, z_mid + ht * 1.00),
                (x_te, y, z_mid + ht * 0.10),
                (x_te, y, z_mid - ht * 0.16),
                (x2,   y, z_mid - ht * 0.88),
                (x1,   y, z_mid - ht * 0.78),
            ]
            return pts if sy > 0 else list(reversed(pts))

        # ------------------------------------------------------------------
        # A. HIGH-MOUNTED INBOARD SHOULDER WING (UPWARD +15 DEG DIHEDRAL TO GULL KNUCKLE!)
        #    Sits cleanly ABOVE the Port Cargo Viewport (Z_mid = 2.38 -> 2.94)!
        # ------------------------------------------------------------------
        inboard_gull = [
            _wing_sec(1.88, +3.75, -4.35, 2.38, 0.78),
            _wing_sec(3.15, +2.85, -3.95, 2.68, 0.70),
            _wing_sec(4.52, +1.95, -3.50, 2.94, 0.62),
        ]
        b.loft_sections(inboard_gull, mat="ty_hull_gunmetal", bucket="heavy")

        # Stepped matte warm chalk-grey & olive-drab upper shoulder armor skins + brushed titanium leading edge!
        sh_o, sh_i = [], []
        for ya, xle, xte, zm, th in (
            (2.05, +3.60, -4.25, 2.42, 0.76),
            (4.36, +2.05, -3.55, 2.91, 0.63),
        ):
            ch = xle - xte
            xa, xb = xle - ch * 0.16, xle - ch * 0.76
            zt = zm + th * 0.49
            ri = [(xa, sy * ya, zt + 0.008), (xb, sy * ya, zt + 0.008)]
            ro = [(xa, sy * ya, zt + 0.056), (xb, sy * ya, zt + 0.052)]
            if sy < 0:
                ri.reverse()
                ro.reverse()
            sh_i.append(ri)
            sh_o.append(ro)
        _add_thick_ribbon(b, sh_o, sh_i, mat="ty_hull_ceramic_white", bucket="plate")
        b.beam((+3.72, sy * 1.94, 2.36), (+1.95, sy * 4.52, 2.92), 0.12, 0.16, "ty_titanium_bare", bucket="mech")

        # Sculpted Tapered Aerodynamic GULL-WING KNUCKLE JOINT FAIRING at Y = +/-4.52, Z = +2.94!
        ky = sy * 4.54
        knuck_secs = [
            [(+2.10, ky - 0.14, 2.86), (+2.10, ky + 0.14, 2.86), (+2.10, ky + 0.10, 3.04), (+2.10, ky - 0.10, 3.04)],
            [(+1.10, ky - 0.36, 2.66), (+1.10, ky + 0.36, 2.66), (+1.10, ky + 0.28, 3.30), (+1.10, ky - 0.28, 3.30)],
            [(-1.20, ky - 0.38, 2.64), (-1.20, ky + 0.38, 2.64), (-1.20, ky + 0.30, 3.32), (-1.20, ky - 0.30, 3.32)],
            [(-3.10, ky - 0.28, 2.70), (-3.10, ky + 0.28, 2.70), (-3.10, ky + 0.22, 3.22), (-3.10, ky - 0.22, 3.22)],
            [(-3.75, ky - 0.10, 2.88), (-3.75, ky + 0.10, 2.88), (-3.75, ky + 0.08, 3.02), (-3.75, ky - 0.08, 3.02)],
        ]
        b.loft_sections(knuck_secs, mat="ty_hull_accent_amber", bucket="heavy")
        for rx in (+0.65, -0.75, -2.15):
            b.box((rx, ky, 3.33), (0.14, 0.56, 0.045), "ty_titanium_bare", bucket="fine")

        # ------------------------------------------------------------------
        # B. SHARP CRANKED NEGATIVE-DIHEDRAL OUTER GULL BLADE WINGS (Y = 4.52 -> 10.95, -23 DEG DROOP!)
        # ------------------------------------------------------------------
        outer_gull = [
            _wing_sec(4.50, +1.95, -3.50, 2.94, 0.60),
            _wing_sec(6.10, +0.65, -3.95, 2.26, 0.54),   # Mid-wing heavy Tilt-Nacelle gimbal bay!
            _wing_sec(8.45, -1.25, -4.65, 1.38, 0.34),
            _wing_sec(10.80, -3.05, -5.25, 0.56, 0.17),
        ]
        b.loft_sections(outer_gull, mat="ty_hull_gunmetal", bucket="heavy")

        # Layered matte chalk-grey & olive-drab outer wing armor skins + raw dull brushed titanium leading edge!
        def _outer_skin(y0: float, y1: float, mat_p: str) -> None:
            def _iw(ya: float):
                if ya <= 6.10:
                    t = (ya - 4.50) / (6.10 - 4.50)
                    return (_lerp(1.95, 0.65, t), _lerp(-3.50, -3.95, t), _lerp(2.94, 2.26, t), _lerp(0.60, 0.54, t))
                t = (ya - 6.10) / (10.80 - 6.10)
                return (_lerp(0.65, -3.05, t), _lerp(-3.95, -5.25, t), _lerp(2.26, 0.56, t), _lerp(0.54, 0.17, t))
            po, pi = [], []
            for ya in (y0, y1):
                xle, xte, zm, th = _iw(ya)
                ch = xle - xte
                xa, xb = xle - ch * 0.18, xle - ch * 0.74
                zt = zm + th * 0.49
                ri = [(xa, sy * ya, zt + 0.008), (xb, sy * ya, zt + 0.008)]
                ro = [(xa, sy * ya, zt + 0.052), (xb, sy * ya, zt + 0.048)]
                if sy < 0:
                    ri.reverse()
                    ro.reverse()
                pi.append(ri)
                po.append(ro)
            _add_thick_ribbon(b, po, pi, mat=mat_p, bucket="plate")

        _outer_skin(4.88, 5.42, "ty_hull_ceramic_white")
        _outer_skin(6.88, 8.85, "ty_hull_ceramic_white")
        _outer_skin(8.98, 10.55, "ty_hull_accent_amber")

        # Raw dull brushed-titanium leading-edge thermal sheath along full cranked outer gull wing!
        b.beam((+1.94, sy * 4.54, 2.92), (+0.65, sy * 6.10, 2.24), 0.11, 0.14, "ty_titanium_bare", bucket="mech")
        b.beam((+0.65, sy * 6.10, 2.24), (-3.05, sy * 10.80, 0.56), 0.095, 0.12, "ty_titanium_bare", bucket="mech")
        # Articulated trailing-edge flaps
        b.loft_sections([
            _wing_sec(7.05, -4.18, -4.85, 1.88, 0.20),
            _wing_sec(10.15, -4.88, -5.52, 0.78, 0.14),
        ], mat="ty_hull_slate", bucket="mech")
        # Weathered matte NO STEP stencil seated flush on dorsal tilt-nacelle fairing (zero slope clip!)
        b.stencil_quad((-0.75, sy * 4.54, 3.36), 0.96, 0.24, region="no_step", facing="+Z")

        # SPLIT RAPTOR WINGTIP STABILIZER TALONS (Upper fin + downturned lower blade!)
        wt_up = [
            _wing_sec(10.72, -3.00, -5.24, 0.56, 0.18),
            _wing_sec(11.08, -3.35, -5.50, 0.64, 0.13),
            _wing_sec(11.34, -3.95, -5.85, 1.48, 0.07),
        ]
        b.loft_sections(wt_up, mat="ty_hull_gunmetal", bucket="plate")
        wt_dn = [
            _wing_sec(10.76, -3.10, -5.20, 0.54, 0.14),
            _wing_sec(11.18, -3.65, -5.52, -0.14, 0.06),
        ]
        b.loft_sections(wt_dn, mat="ty_hull_slate", bucket="plate")
        b.box((-3.52, sy * 11.06, 0.60), (0.34, 0.08, 0.065), "ty_emi_red" if sy > 0 else "ty_emi_green", bucket="raw")

        # ------------------------------------------------------------------
        # C. ARTICULATED HEAVY MID-WING TWIN-SHROUD VTOL / MAIN TILT-NACELLE PODS!
        #    Mounted at the mid-wing gull bend (Y = +/-6.10, Z = +1.96) on forged titanium gimbal hubs!
        # ------------------------------------------------------------------
        ny = sy * 6.10
        nz = 1.96

        def _pod_ring(x: float, ry: float, rz: float, zc: float = nz):
            return [
                (x, ny - ry * 0.68, zc - rz),
                (x, ny + ry * 0.68, zc - rz),
                (x, ny + ry,        zc - rz * 0.34),
                (x, ny + ry,        zc + rz * 0.38),
                (x, ny + ry * 0.64, zc + rz),
                (x, ny - ry * 0.64, zc + rz),
                (x, ny - ry,        zc + rz * 0.38),
                (x, ny - ry,        zc - rz * 0.34),
            ]

        # Heavy multi-station armored twin-shroud nacelle fuselage (X = +1.65 -> -3.85!)
        nac_secs = [
            _pod_ring(+1.65, 0.68, 0.54, nz - 0.04),
            _pod_ring(+0.95, 0.90, 0.74, nz),
            _pod_ring(-0.65, 0.94, 0.78, nz + 0.02),
            _pod_ring(-2.65, 0.90, 0.74, nz),
            _pod_ring(-3.85, 0.78, 0.64, nz - 0.02),
        ]
        b.loft_sections(nac_secs, mat="ty_hull_gunmetal", bucket="heavy", cap_start=False, cap_end=False)

        # Layered matte olive-drab upper nacelle clamshell cowling + chalk-grey armored flank cheeks!
        cap_o, cap_i = [], []
        for x, ry, rz, zc in ((+1.25, 0.84, 0.68, nz - 0.01), (-0.65, 0.94, 0.78, nz + 0.02), (-3.45, 0.84, 0.68, nz - 0.01)):
            ri = [(x, ny - ry * 0.92, zc + rz * 0.34), (x, ny - ry * 0.62, zc + rz + 0.01),
                  (x, ny + ry * 0.62, zc + rz + 0.01), (x, ny + ry * 0.92, zc + rz * 0.34)]
            ro = [(x, ny - ry * 0.98, zc + rz * 0.38), (x, ny - ry * 0.64, zc + rz + 0.085),
                  (x, ny + ry * 0.64, zc + rz + 0.085), (x, ny + ry * 0.98, zc + rz * 0.38)]
            cap_i.append(ri)
            cap_o.append(ro)
        _add_thick_ribbon(b, cap_o, cap_i, mat="ty_hull_accent_amber", bucket="plate")
        # Chalk-grey outboard armored nacelle cheek plate + cooling louver slats + weathered caution stencil
        b.chamfer_box((-1.05, ny + sy * 0.94, nz + 0.04), (3.45, 0.12, 0.68), cut=0.05, mat="ty_hull_ceramic_white", bucket="plate")
        b.louver_slats((-1.20, ny + sy * 1.01, nz - 0.06), 1.65, 0.28, 0.05, count=8, angle_deg=32.0, mat="ty_titanium_bare",
                       rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi))
        b.stencil_quad((-2.60, ny + sy * 1.01, nz + 0.14), 0.72, 0.18, region="danger_exhaust", facing="+Y" if sy > 0 else "-Y")

        # Forward Hooded Supersonic Nacelle Intake Scoop (dull titanium chisel lip + splitter + 16-blade rotor!)
        b.ring((+1.62, ny, nz - 0.04), 0.64, 0.48, 0.34, "ty_titanium_bare", segs=28, bucket="heavy", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((+1.24, ny, nz - 0.04), 0.52, 0.46, 0.66, "ty_armor_carbon", segs=28, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((+0.88, ny, nz - 0.04), 0.47, 0.08, "ty_armor_carbon", segs=24, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
        b.compressor_rotor((+1.36, ny, nz - 0.04), radius=0.45, n_blades=16, rot=(0.0, math.pi * 0.5, 0.0))
        b.box((+1.58, ny, nz - 0.04), (0.34, 0.96, 0.048), "ty_hull_gunmetal", bucket="mech")

        # Heavy Forged Titanium Tilt-Gimbal Rotary Trunnion Collars + Hydraulic Tilt-Actuator Pistons!
        b.ring((-1.10, ny - sy * 0.96, nz + 0.16), 0.54, 0.34, 0.30, "ty_titanium_bare", segs=24, bucket="heavy", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((-1.10, ny + sy * 0.94, nz + 0.04), 0.46, 0.28, 0.24, "ty_titanium_bare", segs=24, bucket="heavy", rot=(math.pi * 0.5, 0.0, 0.0))
        b.hydraulic_piston((-0.20, sy * 4.82, 2.66), (-0.25, ny - sy * 0.68, nz + 0.72), barrel_r=0.055, barrel_frac=0.55,
                           barrel_mat="ty_hull_slate", collar_mat="ty_titanium_bare")
        b.hydraulic_piston((-2.05, sy * 4.82, 2.66), (-2.05, ny - sy * 0.68, nz + 0.72), barrel_r=0.055, barrel_frac=0.55,
                           barrel_mat="ty_hull_slate", collar_mat="ty_titanium_bare")

        # Ventral VTOL Hover Vectoring Louver Duct Box under each Mid-Wing Tilt-Nacelle!
        b.chamfer_box((-1.15, ny, nz - 0.80), (1.88, 1.04, 0.22), cut=0.04, mat="ty_hull_gunmetal", bucket="heavy")
        b.box((-1.15, ny, nz - 0.86), (1.56, 0.78, 0.08), "ty_armor_carbon", bucket="mech")
        for vi in range(7):
            vx = -1.80 + vi * (1.30 / 6.0)
            b.box((vx, ny, nz - 0.88), (0.045, 0.76, 0.14), "ty_titanium_heatblued", bucket="fine", rot=(0.0, math.radians(24.0), 0.0))

        # ------------------------------------------------------------------
        # D. HIGH-MOUNTED SCULPTED TWIN TAIL BOOMS + CANTED VERTICAL STABILIZERS!
        #    Extend cleanly aft from upper rear hull corners framing the open rear cargo ramp!
        # ------------------------------------------------------------------
        def _boom_ring(x: float, cy: float, cz: float, ry: float, rz: float):
            return [
                (x, cy - ry * 0.65, cz - rz),
                (x, cy + ry * 0.65, cz - rz),
                (x, cy + ry,        cz - rz * 0.20),
                (x, cy + ry * 0.85, cz + rz * 0.55),
                (x, cy + ry * 0.45, cz + rz),
                (x, cy - ry * 0.45, cz + rz),
                (x, cy - ry * 0.85, cz + rz * 0.55),
                (x, cy - ry,        cz - rz * 0.20),
            ]

        boom_secs = [
            _boom_ring(-4.20, sy * 2.28, 2.34, 0.58, 0.48),
            _boom_ring(-6.80, sy * 2.40, 2.42, 0.50, 0.42),
            _boom_ring(-9.60, sy * 2.50, 2.46, 0.42, 0.34),
            _boom_ring(-11.55, sy * 2.54, 2.48, 0.32, 0.26),
            _boom_ring(-12.20, sy * 2.55, 2.48, 0.22, 0.18),
        ]
        b.loft_sections(boom_secs, mat="ty_hull_gunmetal", bucket="heavy")
        # Matte chalk-grey upper boom armor + dull brushed titanium flank trim + aft vernier ion thruster bell!
        b.chamfer_box((-7.90, sy * 2.44, 2.84), (6.50, 0.54, 0.11), cut=0.04, mat="ty_hull_ceramic_white", bucket="plate")
        b.box((-7.90, sy * 2.88, 2.46), (6.40, 0.045, 0.10), "ty_hull_accent_amber", bucket="fine")
        b.ring((-12.22, sy * 2.55, 2.48), 0.22, 0.15, 0.28, "ty_titanium_heatblued", segs=24, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((-12.20, sy * 2.55, 2.48), 0.145, 0.08, "ty_emi_ion_blue", segs=22, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))

        # Canted 30-deg Swept Twin Vertical Stabilizers (Matte Chalk-Grey + Olive-Drab Upper Rudder + Titanium LE!)
        def _vtail_sec(u: float) -> list[tuple[float, float, float]]:
            z = _lerp(2.74, 4.62, u)
            yc = sy * _lerp(2.48, 3.68, u)
            x_le = _lerp(-7.85, -10.65, u)
            x_te = _lerp(-11.60, -12.68, u)
            ht = _lerp(0.14, 0.048, u)
            pts = [
                (x_le, yc, z),
                (_lerp(x_le, x_te, 0.28), yc + sy * ht, z),
                (_lerp(x_le, x_te, 0.78), yc + sy * ht * 0.85, z),
                (x_te, yc, z),
                (_lerp(x_le, x_te, 0.78), yc - sy * ht * 0.85, z),
                (_lerp(x_le, x_te, 0.28), yc - sy * ht, z),
            ]
            return pts if sy > 0 else list(reversed(pts))

        b.loft_sections([_vtail_sec(0.0), _vtail_sec(0.55), _vtail_sec(0.78)], mat="ty_hull_ceramic_white", bucket="plate")
        b.loft_sections([_vtail_sec(0.76), _vtail_sec(1.00)], mat="ty_hull_accent_amber", bucket="plate")
        b.beam((-7.88, sy * 2.48, 2.76), (-10.65, sy * 3.68, 4.60), 0.11, 0.14, "ty_titanium_bare", bucket="mech")
        b.beam((-10.25, sy * 3.06, 3.55), (-11.15, sy * 3.38, 4.10), 0.026, 0.040, "ty_emi_warm", bucket="raw")
        # Asymmetric tailcap EW sensor bullet on port fin tip; whip mast on starboard fin tip!
        if sy > 0:
            b.cylinder((-11.65, +3.68, 4.64), 0.095, 1.35, "ty_hull_gunmetal", segs=18, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        else:
            b.beam((-11.20, -3.68, 4.60), (-12.35, -3.76, 4.92), 0.018, 0.022, "ty_titanium_bare", bucket="fine")
        # Compact canted ventral stabilizer fins cleanly flanking open ramp
        b.loft_sections([
            [(-9.25, sy * 2.50, 2.20), (-11.55, sy * 2.52, 2.20), (-11.55, sy * 2.52, 2.16), (-9.25, sy * 2.50, 2.16)],
            [(-10.15, sy * 2.72, 1.48), (-11.80, sy * 2.74, 1.48), (-11.80, sy * 2.74, 1.44), (-10.15, sy * 2.72, 1.44)],
        ], mat="ty_hull_gunmetal", bucket="mech")


# ---------------------------------------------------------------------------
# 3. HYDRAULIC REAR BOARDING RAMP, WIDE LANDING GEAR WELLS & MATTE ORDNANCE
# ---------------------------------------------------------------------------

def _build_wyvern_ramp_gear_wells_and_missiles(b: ShipKitBuilder) -> None:
    """Adds full-length hydraulic rear boarding ramp, armored sponson gear wells & matte ordnance."""
    # 1. FULL-LENGTH HYDRAULIC REAR BOARDING RAMP (Hinge X=-6.78, Z=0.00 -> Ground X=-11.12, Z=-1.45)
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
        # Faded chipped industrial ochre hazard threshold strip (ONLY on ramp threshold!)
        b.box((0.0, sy * 1.01, 0.010), (ramp_len - 0.16, 0.055, 0.012), "ty_hazard_yellow", bucket="fine")
        b.box((0.0, sy * 1.06, 0.088), (ramp_len - 0.30, 0.018, 0.018), "ty_emi_amber", bucket="raw")
    b.box((-ramp_len * 0.5 - 0.14, 0.0, -0.026), (0.32, 2.34, 0.048), "ty_titanium_bare", bucket="mech", rot=(0.0, +ramp_pitch * 0.65, 0.0))
    b.pop_xform()

    # Twin gleaming chrome hydraulic ramp-actuating pistons (chrome strictly on hydraulic rods!)
    for sy in (-1.0, 1.0):
        p_top = (-6.82, sy * 1.24, 1.96)
        p_bot = (-8.55, sy * 1.16, -0.48)
        b.clevis_yoke(p_top, rot=(0.0, math.pi * 0.65, 0.0), width=0.20, depth=0.20, pin_r=0.036)
        b.hydraulic_piston(p_top, p_bot, barrel_r=0.068, barrel_frac=0.56, barrel_mat="ty_hull_gunmetal", collar_mat="ty_titanium_bare")

    # 2. RECESSED LANDING GEAR WHEEL WELLS (Nose gear tucked behind chin step X=+7.45 + Sponson main wells X=-2.20, Y=+/-3.15!)
    b.chamfer_box((+7.45, 0.0, -0.40), (1.35, 0.92, 0.18), cut=0.03, mat="ty_armor_carbon", bucket="mech")
    for sy in (-1.0, 1.0):
        b.chamfer_box((+7.45, sy * 0.54, -0.58), (1.18, 0.05, 0.34), cut=0.015, mat="ty_hull_gunmetal", bucket="plate",
                      rot=(sy * math.radians(32.0), 0.0, 0.0))
    for sy in (-1.0, 1.0):
        b.chamfer_box((-2.20, sy * 3.15, -0.34), (1.92, 1.18, 0.24), cut=0.04, mat="ty_armor_carbon", bucket="heavy")
        for s_door in (-1.0, 1.0):
            b.chamfer_box((-2.20, sy * 3.15 + s_door * 0.60, -0.62), (1.68, 0.065, 0.54), cut=0.02, mat="ty_hull_slate", bucket="plate",
                          rot=(s_door * math.radians(-16.0), 0.0, 0.0))

    # 3. UNDERWING MILITARY AIR-TO-SPACE MISSILES (Weathered matte military grey/olive — ZERO toy orange bands!)
    for sy in (-1.0, 1.0):
        for mx, my, mz in ((-2.45, sy * 7.85, 0.92), (-3.40, sy * 9.35, 0.44)):
            b.cylinder((mx, my, mz), 0.088, 2.20, "ty_hull_ceramic_white", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
            b.lathe([(0.004, 0.34), (0.045, 0.22), (0.088, 0.0)], center=(mx + 1.10, my, mz), segs=20,
                    mat="ty_armor_carbon", bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0), closed=False)
            b.ring((mx + 0.72, my, mz), 0.092, 0.085, 0.14, "ty_hull_accent_amber", segs=20, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
            b.ring((mx + 0.12, my, mz), 0.092, 0.085, 0.10, "ty_hull_slate", segs=20, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((mx - 1.12, my, mz), 0.072, 0.12, "ty_titanium_heatblued", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
            for fi in range(4):
                fa = fi * math.pi * 0.5 + math.pi * 0.25
                b.push_tr((mx - 0.82, my, mz), (fa, 0.0, 0.0))
                b.box((0.0, 0.14, 0.0), (0.34, 0.16, 0.016), "ty_hull_gunmetal", bucket="fine")
                b.pop_xform()


# ---------------------------------------------------------------------------
# 4. WALKABLE SMALL-COURIER INTERIOR ENCLOSURES (100% PRESERVED & MATTE-WEATHERED!)
# ---------------------------------------------------------------------------

def _build_wyvern_interior_shell_enclosures(b: ShipKitBuilder) -> None:
    """Clean dark interior pressure-wall pocket backs, flush Engine-Drive Access Panel & cockpit floor."""
    b.box((+6.85, 0.0, -0.07), (4.10, 2.50, 0.14), "ty_floor_deck_tile", bucket="heavy")
    b.box((+6.10, 0.0, 0.002), (2.20, 0.76, 0.008), "ty_hull_gunmetal", bucket="fine")
    for sy in (-0.36, 0.36):
        b.box((+6.10, sy, 0.004), (2.10, 0.022, 0.008), "ty_emi_cyan", bucket="raw")
    b.chamfer_box((+6.25, +0.82, 0.44), (0.58, 0.44, 0.88), cut=0.03, mat="ty_int_frame_dark", bucket="heavy")
    b.mfd_quad((+5.96, +0.82, 0.74), 0.34, 0.22, tile="tactical_radar", facing="-X", tilt_x=0.22)

    # Recessed component alcove framing headers (strictly nested inside hull -> ZERO poke-through!)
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

    # Compact Flush Starboard Engine-Drive Access Panel (manual valves, gauges, diagnostic MFD — NO oversized engine room!)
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
# Kit Mesh Loader / Cache & Object Spawner
# ---------------------------------------------------------------------------

def _get_kit_mesh(part_id: str, mats: dict[str, bpy.types.Material], cache: dict[str, bpy.types.Mesh]) -> bpy.types.Mesh:
    key = f"wyv55__{part_id}"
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


def _get_airlock_bay_no_short_ramp(mats: dict[str, bpy.types.Material], cache: dict[str, bpy.types.Mesh]) -> bpy.types.Mesh:
    key = "wyv55__ty_int_airlock_ramp_bay_4m__trimmed"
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
# Assemble Complete Wyvern V5.5 & Generate SpaceShipSystems.cpp Report
# ---------------------------------------------------------------------------

def build_wyvern_v5(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material] | None = None,
    kit_cache: dict[str, bpy.types.Mesh] | None = None,
    export: bool = True,
    out_dir: str = WYVERN_OUT_DIR,
) -> tuple[list[bpy.types.Object], dict[str, Any]]:
    """Assembles Wyvern V5.5 (bold gull-wing dropship + photoreal matte-satin PBR + walkable interior)."""
    raw_mats = mats if mats is not None else build_tessel_yards_materials(livery="standard", wear=0.14)
    os.makedirs(out_dir, exist_ok=True)
    wyv_mats = apply_photoreal_matte_pbr(
        raw_mats,
        ship_palette="wyvern",
        stencil_atlas_path=os.path.join(out_dir, "wyvern_v5_stencils_atlas.png"),
    )
    if kit_cache is None:
        kit_cache = {}

    objs: list[bpy.types.Object] = []

    # 1. Bespoke Wyvern V5.5 sculpted hull, overhanging prow, cranked gull-wings, tilt-nacelles & ramp
    b = ShipKitBuilder("wyvern_v5_airframe", slots=TY_SLOTS)
    _build_wyvern_fuselage(b)
    _build_wyvern_wings_and_tail_booms(b)
    _build_wyvern_ramp_gear_wells_and_missiles(b)
    _build_wyvern_interior_shell_enclosures(b)
    airframe_obj = b.finish(wyv_mats)
    objs.append(airframe_obj)

    def place(pid: str, name: str, pos, rot_deg=(0.0, 0.0, 0.0), scale=1.0):
        mesh = _get_airlock_bay_no_short_ramp(wyv_mats, kit_cache) if pid == "__airlock_trimmed__" else _get_kit_mesh(pid, wyv_mats, kit_cache)
        ob = _spawn_part(scene, mesh, f"wyv_{name}", pos, rot_deg, scale)
        objs.append(ob)
        return ob

    # ==================================================================
    # 2. EXTERIOR HARDWARE KIT ASSEMBLY (ZERO floating parts!)
    # ==================================================================
    # Twin Articulated Mid-Wing Tilt-Nacelle Main Vectoring Ion Exhausts (embedded inside gull tilt-pods!)
    place("ty_ext_main_thruster_pod", "thruster_port", (-3.55, +6.10, +1.25), (0, 0, 0), 1.12)
    place("ty_ext_main_thruster_pod", "thruster_stbd", (-3.55, -6.10, +1.25), (0, 0, 0), 1.12)

    # Twin High Shoulder Hooded Supersonic Intakes tucked cleanly into upper gull-wing roots!
    place("ty_ext_intake_scoop_cowl", "intake_port", (+3.35, +2.32, +2.06), (0, 0, -6), 0.88)
    place("ty_ext_intake_scoop_cowl", "intake_stbd", (+3.35, -2.32, +2.06), (0, 0, +6), 0.88)

    # Twin Underslung Chin Gimbal Autocannons tucked cleanly under the overhanging raptor prow!
    place("ty_ext_gimbal_autocannon", "chin_gun_port", (+9.95, +0.78, -0.26), (0, 0, 0), 0.72)
    place("ty_ext_gimbal_autocannon", "chin_gun_stbd", (+9.95, -0.78, -0.26), (0, 0, 0), 0.72)
    # Gull-Knuckle Heavy Forward Autocannons + 4 Underwing Stealth Ordnance Pylons!
    place("ty_ext_gimbal_autocannon", "wing_gun_port", (+1.35, +4.54, +2.38), (0, 0, 0), 0.84)
    place("ty_ext_gimbal_autocannon", "wing_gun_stbd", (+1.35, -4.54, +2.38), (0, 0, 0), 0.84)
    place("ty_ext_wing_weapon_pylon", "pylon_in_port",  (-2.45, +7.85, +1.04), (0, 0, 0), 0.90)
    place("ty_ext_wing_weapon_pylon", "pylon_in_stbd",  (-2.45, -7.85, +1.04), (0, 0, 0), 0.90)
    place("ty_ext_wing_weapon_pylon", "pylon_out_port", (-3.40, +9.35, +0.56), (0, 0, 0), 0.82)
    place("ty_ext_wing_weapon_pylon", "pylon_out_stbd", (-3.40, -9.35, +0.56), (0, 0, 0), 0.82)

    # Asymmetric Dorsal Hardware: Port-Offset Sunken Remote Turret + Recessed Dorsal Docking Collar!
    place("ty_ext_dorsal_turret_housing",  "dorsal_turret",  (+1.35, +0.44, +2.92), (0, 0, 0), 0.86)
    place("ty_ext_airlock_docking_collar", "docking_collar", (-1.55, 0.0,   +2.94), (0, 0, 0), 0.78)

    # Flush Recessed 4-Axis Maneuvering RCS Thruster Quads (Overhanging Prow Cheeks + Aft Twin Booms!)
    place("ty_ext_rcs_thruster_quad", "rcs_fwd_port", (+10.35, +1.34, +0.62), (+78, 0, 0), 0.64)
    place("ty_ext_rcs_thruster_quad", "rcs_fwd_stbd", (+10.35, -1.34, +0.62), (-78, 0, 0), 0.64)
    place("ty_ext_rcs_thruster_quad", "rcs_aft_port", (-9.65,  +2.88, +2.46), (+90, 0, 0), 0.68)
    place("ty_ext_rcs_thruster_quad", "rcs_aft_stbd", (-9.65,  -2.88, +2.46), (-90, 0, 0), 0.68)

    # Rugged Wide-Stance Articulated Landing Gear (Feet seated FLUSH on tarmac at Z = -1.450 m!)
    place("ty_ext_landing_gear_strut", "gear_nose", (+7.45,  0.0,   -GEAR_M), (0, 0, 90), 0.76)
    place("ty_ext_landing_gear_strut", "gear_port", (-2.20, +3.15,  -GEAR_M), (0, 0, 90), 0.86)
    place("ty_ext_landing_gear_strut", "gear_stbd", (-2.20, -3.15,  -GEAR_M), (0, 0, 90), 0.86)

    # ==================================================================
    # 3. 100% WALKABLE SMALL-COURIER PHYSICALIZED INTERIOR (Deck Z = 0.00 m!)
    # ==================================================================
    place("__airlock_trimmed__", "airlock_bay", (-6.80, 0.0, 0.0), (0, 0, 180), (1.0, 0.84, 0.90))

    # Cargo & Mag-Lock Hold
    place("ty_sys_cargo_mag_grid_2m",  "cargo_grid_aft", (-3.80, 0.0, 0.0), (0, 0, 0), 1.0)
    place("ty_sys_cargo_mag_grid_2m",  "cargo_grid_fwd", (-1.80, 0.0, 0.0), (0, 0, 0), 1.0)
    place("ty_int_ceiling_rib_duct_2m", "ceil_cargo_aft", (-3.80, 0.0, 0.0), (0, 0, 0), 1.0)
    place("ty_int_ceiling_rib_duct_2m", "ceil_cargo_fwd", (-1.80, 0.0, 0.0), (0, 0, 0), 1.0)
    place("ty_int_wall_ribbed_2m", "wall_cargo_p1", (-4.40, +1.20, 0.0), (0, 0, 0), (0.60, 1.0, 1.0))
    place("ty_int_wall_window_2m", "wall_cargo_vp", (-2.80, +1.20, 0.0), (0, 0, 0), 1.0)
    place("ty_int_wall_ribbed_2m", "wall_cargo_p2", (-1.20, +1.20, 0.0), (0, 0, 0), (0.60, 1.0, 1.0))
    place("ty_sys_capacitor_bank_bay", "bay_capacitor", (-3.85, -1.50, 0.0), (0, 0, 180), 0.98)
    place("ty_sys_jump_drive_core",    "bay_jump_drive", (-2.25, -1.42, 0.0), (0, 0, 180), 0.82)
    place("ty_sys_conduit_power_run_2m",   "cond_cargo_pwr", (-3.20, -1.24, 2.02), (0, 0, 180), 1.0)
    place("ty_sys_conduit_coolant_run_2m", "cond_cargo_clr", (-1.40, -1.24, 2.02), (0, 0, 180), 1.0)
    place("ty_sys_conduit_junction_box",   "jbox_cargo",     (-1.26, +1.18, 0.86), (0, 0, 0),   0.92)

    # Midships Pressure Bulkhead + Compact Hab & Systems Cabin
    place("ty_int_bulkhead_door_frame_2m", "bulkhead_mid", (-0.76, 0.0, 0.0), (0, 0, 0), 1.0)
    place("ty_int_floor_grate_conduit_2m", "floor_eng_1", (+0.45, 0.0, 0.0), (0, 0, 0), 1.0)
    place("ty_int_floor_grate_conduit_2m", "floor_eng_2", (+2.45, 0.0, 0.0), (0, 0, 0), 1.0)
    place("ty_int_floor_corridor_solid_2m","floor_eng_3", (+4.00, 0.0, 0.0), (0, 0, 0), (0.65, 1.0, 1.0))
    place("ty_int_ceiling_rib_duct_2m", "ceil_eng_1", (+0.45, 0.0, 0.0), (0, 0, 0), 1.0)
    place("ty_int_ceiling_rib_duct_2m", "ceil_eng_2", (+2.45, 0.0, 0.0), (0, 0, 0), 1.0)
    place("ty_int_ceiling_rib_duct_2m", "ceil_eng_3", (+4.00, 0.0, 0.0), (0, 0, 0), (0.65, 1.0, 1.0))

    # Port Wall Flush Pull-Out Component Cabinets
    place("ty_sys_power_plant_bay",      "bay_power_plant", (+0.18, +1.50, 0.0), (0, 0, 0), 0.98)
    place("ty_sys_shield_generator_bay", "bay_shield",      (+1.38, +1.50, 0.0), (0, 0, 0), 0.98)
    place("ty_sys_cooler_unit_bay",      "bay_cooler",      (+2.58, +1.50, 0.0), (0, 0, 0), 0.98)
    place("ty_sys_avionics_blade_rack",  "bay_avionics",    (+3.78, +1.50, 0.0), (0, 0, 0), 0.98)
    place("ty_sys_conduit_power_run_2m",   "cond_eng_p1", (+0.85, +1.24, 2.02), (0, 0, 0), 1.0)
    place("ty_sys_conduit_coolant_run_2m", "cond_eng_p2", (+2.85, +1.24, 2.02), (0, 0, 0), 1.0)

    # Starboard Wall Habitation & Utility (Worn tactical-olive Crew Bunk + Life Support + Fuse Box)
    place("ty_int_bunk_module_2m",       "crew_bunk_1",      (+2.55, -1.50, 0.0), (0, 0, 180), (0.86, 0.76, 0.85))
    place("ty_sys_life_support_unit",    "bay_life_support", (+3.96, -1.50, 0.0), (0, 0, 180), 0.94)
    place("ty_sys_conduit_power_run_2m",   "cond_eng_s1", (+0.85, -1.24, 2.02), (0, 0, 180), 1.0)
    place("ty_sys_conduit_coolant_run_2m", "cond_eng_s2", (+2.85, -1.24, 2.02), (0, 0, 180), 1.0)
    place("ty_sys_conduit_junction_box",   "jbox_eng",    (+1.48, -1.18, 0.92), (0, 0, 180), 0.84)

    # Cockpit Bulkhead + 2-Seat Fighter-Style Cockpit
    place("ty_int_bulkhead_door_frame_2m", "bulkhead_cockpit", (+4.72, 0.0, 0.0), (0, 0, 0), (1.0, 0.92, 0.94))
    place("ty_cockpit_pilot_seat",         "pilot_seat",      (+6.72, 0.0, 0.0),  (0, 0, -90), 0.96)
    place("ty_cockpit_hotas_and_throttle", "pilot_hotas",     (+7.04, 0.0, 0.0),  (0, 0, -90), 0.96)
    place("ty_cockpit_mfd_console_wrap",   "pilot_mfd_wrap",  (+7.60, 0.0, 0.0),  (0, 0, -90), 0.94)
    place("ty_cockpit_overhead_breakers",  "pilot_overhead",  (+6.96, 0.0, 1.66), (0, 0, -90), 0.72)
    place("ty_cockpit_pilot_seat",         "copilot_seat",    (+5.55, +0.76, 0.0), (0, 0, -90), 0.86)

    # ==================================================================
    # 4. COMPUTE BOUNDS & EXPORT `SpaceShipSystems.cpp` COMPATIBLE REPORT
    # ==================================================================
    bpy.context.view_layer.update()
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
        "version": "v5.5_tessel_gullwing_matte",
        "manufacturer": "Tessel Yards",
        "class": "courier",
        "triangles": total_tris,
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
        "pilot_eye": {"f": 6.58, "r": 0.0, "u": 1.24},
        "stand_by_seat": {"f": 5.85, "r": 0.0, "u": 0.0},
        "ramp_foot": {"f": -11.35, "r": 0.0, "u": -GEAR_M},
        "ramp": {
            "hinge_f": -6.78, "hinge_r": 0.0, "hinge_u": 0.0,
            "half_width": 1.19,
        },
        "rooms": [
            {"name": "airlock",     "label": "AIRLOCK",         "box": {"f": [-6.80, -4.80], "r": [-1.20, 1.20], "u": [0.0, 2.60]}},
            {"name": "cargo",       "label": "CARGO HOLD",      "box": {"f": [-4.80, -0.80], "r": [-1.20, 1.20], "u": [0.0, 2.60]}},
            {"name": "engineering", "label": "HAB & SYSTEMS",   "box": {"f": [-0.55, +4.55], "r": [-1.20, 1.20], "u": [0.0, 2.60]}},
            {"name": "cockpit",     "label": "COCKPIT",         "box": {"f": [+4.85, +8.20], "r": [-1.15, 1.15], "u": [0.0, 2.15]}},
        ],
        "doors": [
            {"name": "ramp_portal",  "between": ["outside", "airlock"],         "at": [-6.80, 0.0, 0.0]},
            {"name": "mid_bulkhead", "between": ["cargo", "engineering"],       "at": [-0.76, 0.0, 0.0]},
            {"name": "cockpit_door", "between": ["engineering", "cockpit"],     "at": [+4.72, 0.0, 0.0]},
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
            {"name": "nose_sensor",      "kind": "utility",           "point": pt_s(11.20, 0.0, 0.10),  "stand": pt_s(3.78, +0.76, 0.0), "size": [1.30, 0.92, 0.34]},
        ],
        "conduits": [
            {"from": "power_plant", "to": "port_engine",      "kind": "power",   "junction": {"point": pt_s(1.66, -1.18, 1.24), "stand": pt_s(1.66, -0.52, 0.0)}},
            {"from": "power_plant", "to": "stbd_engine",      "kind": "power",   "junction": {"point": pt_s(1.66, -1.18, 1.24), "stand": pt_s(1.66, -0.52, 0.0)}},
            {"from": "power_plant", "to": "shield_generator", "kind": "power",   "junction": {"point": pt_s(-1.26, +1.18, 1.22),"stand": pt_s(-1.26, +0.52, 0.0)}},
            {"from": "cooler",      "to": "weapons_capacitor","kind": "coolant", "junction": {"point": pt_s(-1.26, +1.18, 1.22),"stand": pt_s(-1.26, +0.52, 0.0)}},
            {"from": "power_plant", "to": "jump_drive",       "kind": "power",   "junction": {"point": pt_s(-1.26, +1.18, 1.22),"stand": pt_s(-1.26, +0.52, 0.0)}},
        ],
        "guns": [
            {"name": "chin_port", "point": pt_s(11.00, +0.78, -0.06), "direction": [1.0, 0.0, 0.0]},
            {"name": "chin_stbd", "point": pt_s(11.00, -0.78, -0.06), "direction": [1.0, 0.0, 0.0]},
            {"name": "wing_port", "point": pt_s(2.55,  +4.54, +2.62), "direction": [1.0, 0.0, 0.0]},
            {"name": "wing_stbd", "point": pt_s(2.55,  -4.54, +2.62), "direction": [1.0, 0.0, 0.0]},
        ],
        "turrets": [
            {"name": "dorsal_remote", "mount": pt_s(1.35, +0.44, 2.92), "up": [0.0, 0.0, 1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "copilot"},
        ],
        "engine_nozzles": [
            {"name": "main_port", "point": pt_s(-5.18, +6.10, +1.95), "direction": [-1.0, 0.0, 0.0], "radius": 0.64},
            {"name": "main_stbd", "point": pt_s(-5.18, -6.10, +1.95), "direction": [-1.0, 0.0, 0.0], "radius": 0.64},
            {"name": "boom_port", "point": pt_s(-12.22, +2.55, +2.48),"direction": [-1.0, 0.0, 0.0], "radius": 0.18},
            {"name": "boom_stbd", "point": pt_s(-12.22, -2.55, +2.48),"direction": [-1.0, 0.0, 0.0], "radius": 0.18},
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
        glb_path = os.path.join(out_dir, "wyvern_v5.glb")
        export_objs_glb(objs, glb_path)
        glb_info = inspect_glb_materials(glb_path)
        report["glb"] = {
            "file": "wyvern_v5.glb",
            **glb_info,
        }
        rep_path = os.path.join(out_dir, "wyvern_v5_report.json")
        with open(rep_path, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
        print(
            f"[build_wyvern_v5] EXPORTED {glb_path} | {total_tris:,d} tris | "
            f"{glb_info['material_count']} mats | {glb_info['file_bytes'] // 1024:,d} KB | "
            f"L={report['length']}m W={report['width']}m H={report['height']}m",
            flush=True,
        )

    return objs, report


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_wyvern_v5(bpy.context.scene, export=True)
