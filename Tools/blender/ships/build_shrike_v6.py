#!/usr/bin/env python3
"""Shrike V6 — High-Granularity Polaris-Grade Have-Glass Stealth Interceptor Builder.

Preserves Shrike's predatory F-35 / Aegis Sabre / split-mandible forward-swept stealth
interceptor silhouette (~18.8 m L x 15.4 m W x 3.8 m H) while dramatically multiplying exterior
surface granularity using Track S5's 4K Paneling PBR Suite & 24-Part 3D Greeble Kit (`sc_ext_*`):

  - ZERO clearcoat (`Coat Weight = 0.0` strictly audited!), ZERO toy orange, ZERO olive/cream!
  - Dead-Matte Have-Glass Stealth Palette:
      * Primary Have-Glass V graphite-charcoal (`#242931`) with 4K `sc_hull_panel_dark_4k` PBR
        (OpenGL G-flipped normals, 4K ORM roughness 0.58-0.78, geometric cavity AO, edge wear!)
      * Secondary dark titanium-slate armor tiles (`#38404C`, 4K dark paneling lifted)
      * Dull brushed-titanium leading chines & split-spine fairings (`#7B838E`, 4K light paneling)
      * Low-visibility muted Polaris steel-blue squadron markings & stencils (`#38546E`)
      * Recessed matte carbon-graphite intake/weapon channels (`4K sc_hull_greeble_trim_4k`)
  - Dramatically Multiplied 3D Exterior Granularity:
      * Overlapping 45-deg chamfered stealth hull plates & sawtooth RAM expansion panel seams
        across forward mandibles, wing strakes, gull knuckles, outer scythe blades & spine
      * Recessed cantilevered S-duct louver intakes w/ boundary-layer diverter vanes
      * Sculpted dorsal split-spine fairing & recessed chin rotary cannon / EO-IR turret bay
      * Upgraded twin 2D flat-chevron stealth vectoring nozzles w/ heat-blued vector paddles
      * 26 scaled flush-snap `sc_ext_*` 3D greeble GLBs snapped cleanly to exact surface normals
        (micro-RCS pockets, exposed wing flap actuators, chaff/flare banks, cooling slit trenches,
        truss cutout bays, phased radar plates, exhaust grilles, comms needles, hooded nav slits!)
  - Single-Seat Stealth Interceptor Layout (NO walkable interior!):
      * Frameless crystal-clear faceted bubble canopy verified 100% UNOBSTRUCTED from pilot eye!
      * Hinged port dorsal maintenance hatch raised +52 deg on twin chrome hydraulic struts
        revealing all 5 physicalized Varda S1 modules + oxidized conduits + open fuse panel
      * Port telescoping boarding ladder & folding stealth tri-gear seated flush at Z = -1.180 m
  - Exports:
      * `SourceAssets/generated/ships_v6/shrike_v6/shrike_v6.glb`
      * `SourceAssets/generated/ships_v6/shrike_v6/shrike_v6_report.json` (`SpaceShipSystems.cpp` parity)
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

import bpy  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit.geom import PROJECT, export_objs_glb  # noqa: E402
from ship_kits.exterior_paneling_kit import (  # noqa: E402
    build_sc_exterior_materials,
    make_sc_4k_panel_material,
)
from ship_kits.ship_geom import ShipKitBuilder  # noqa: E402
from ship_kits.ship_materials_lib import (  # noqa: E402
    TY_SLOTS,
    build_tessel_yards_materials,
)
from ship_kits.tessel_yards_kit import inspect_glb_materials  # noqa: E402
from ship_kits.va_materials_lib import build_varda_aerospace_materials  # noqa: E402
from ship_kits.varda_aerospace_kit import build_part as build_va_part  # noqa: E402
from ships.build_wyvern_v6 import (  # noqa: E402
    _add_thick_ribbon,
    _build_crystal_canopy_shader,
    _build_heatblued_exhaust_shader,
    _build_matte_stencil_shader,
    _hex_to_linear,
    _lerp,
    _make_matte_solid_shader,
    _zero_all_clearcoat,
    audit_cockpit_sightline,
    audit_scene_clearcoat,
    build_ship_sc_greeble_materials,
    generate_aerospace_stencil_atlas,
    load_sc_ext_glb_mesh,
    place_sc_greeble_on_surface,
)

SHRIKE_V6_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v6", "shrike_v6")

GEAR_M = 1.18
BELLY_M = 0.44


# ---------------------------------------------------------------------------
# Dead-Matte Have-Glass 4K Paneling PBR Suite for Shrike V6 (Strict Coat=0.0!)
# ---------------------------------------------------------------------------

def build_shrike_v6_materials(out_dir: str) -> dict[str, bpy.types.Material]:
    """Builds Shrike V6's dead-matte Have-Glass V graphite-charcoal + dull titanium + steel-blue
    4K paneling PBR suite (DirectX->OpenGL G-flipped normals, ZERO clearcoat, ZERO orange!)."""
    raw = build_tessel_yards_materials(livery="standard", wear=0.14)
    os.makedirs(out_dir, exist_ok=True)
    stencil_path = generate_aerospace_stencil_atlas(
        os.path.join(out_dir, "shrike_v6_stencils_atlas.png"),
        callsign="SHRIKE // VX-6",
        sub_label="VARDA STEALTH INTERCEPTOR",
        bg_dark=(34, 39, 46),
        bg_light=(122, 130, 140),
        accent_bar=(56, 84, 110),
    )

    out_mats: dict[str, bpy.types.Material] = {}
    for slot, src_m in raw.items():
        name = f"SHK6_{slot}"
        old = bpy.data.materials.get(name)
        if old is not None:
            try:
                bpy.data.materials.remove(old)
            except Exception:
                pass
        m = src_m.copy()
        m.name = name
        out_mats[slot] = m

    # === 1. HERO STEALTH HULL: 4K DARK PANELING PBR ACROSS EVERY FACET (Fighter-scale uv_scale=0.38!) ===
    # True dead-matte F-35 Have-Glass V graphite-charcoal (#242931) + dull titanium chines + steel-blue!
    out_mats["ty_hull_gunmetal"] = make_sc_4k_panel_material(
        "SHK6_ty_hull_gunmetal", "sc_hull_panel_dark_4k",
        tint=(0.24, 0.27, 0.33), uv_scale=0.38,
        rough_min=0.62, rough_max=0.80, metallic_scale=0.62, metallic_bias=0.04,
        specular=0.26, normal_strength=1.28, ao_strength=0.60, edge_wear=0.28, micro_bump=0.07,
    )
    # Secondary dark titanium-slate overlapping stealth facets (#363E4B)
    out_mats["ty_hull_slate"] = make_sc_4k_panel_material(
        "SHK6_ty_hull_slate", "sc_hull_panel_dark_4k",
        tint=(0.44, 0.49, 0.57), uv_scale=0.40,
        rough_min=0.56, rough_max=0.76, metallic_scale=0.80, metallic_bias=0.08,
        specular=0.29, normal_strength=1.24, ao_strength=0.56, edge_wear=0.26, micro_bump=0.07,
    )
    # Dull weathered brushed-titanium leading chines & split-spine armor (#6E7682)
    out_mats["ty_hull_ceramic_white"] = make_sc_4k_panel_material(
        "SHK6_ty_hull_ceramic_white", "sc_hull_panel_light_4k",
        tint=(0.50, 0.55, 0.62), uv_scale=0.38,
        rough_min=0.50, rough_max=0.68, metallic_scale=1.02, metallic_bias=0.14,
        specular=0.32, normal_strength=1.16, ao_strength=0.52, edge_wear=0.20, micro_bump=0.06,
    )
    # Low-visibility muted Polaris steel-blue tactical markings (#344F68) — ZERO orange!
    out_mats["ty_hull_accent_amber"] = make_sc_4k_panel_material(
        "SHK6_ty_hull_accent_amber", "sc_hull_panel_light_4k",
        tint=(0.15, 0.27, 0.43), uv_scale=0.42,
        rough_min=0.60, rough_max=0.78, metallic_scale=0.42, metallic_bias=0.02,
        specular=0.25, normal_strength=1.02, ao_strength=0.54, edge_wear=0.20, micro_bump=0.06,
    )
    # Deep matte radar-absorbent carbon intake / cannon / service bay recesses — 4K greeble trim!
    out_mats["ty_armor_carbon"] = make_sc_4k_panel_material(
        "SHK6_ty_armor_carbon", "sc_hull_greeble_trim_4k",
        tint=(0.20, 0.23, 0.28), uv_scale=0.44,
        rough_min=0.66, rough_max=0.84, metallic_scale=0.68, metallic_bias=0.04,
        specular=0.24, normal_strength=1.30, ao_strength=0.62, edge_wear=0.16, micro_bump=0.08,
    )
    _make_matte_solid_shader(
        out_mats["ty_hull_accent_crimson"], _hex_to_linear("#4B5562"),
        metallic=0.28, r_min=0.58, r_max=0.74, specular=0.28, tex_stem="ship_machinery",
    )

    # === 2. AEROSPACE METALS, SCORCHED 2D NOZZLES, CONDUITS & COCKPIT ===
    _make_matte_solid_shader(
        out_mats["ty_titanium_bare"], _hex_to_linear("#767E8A"),
        metallic=0.86, r_min=0.40, r_max=0.56, specular=0.35, tex_stem="ship_machinery", uv_scale=1.25,
    )
    _make_matte_solid_shader(
        out_mats["ty_copper_coil"], _hex_to_linear("#8C5834"),
        metallic=0.82, r_min=0.44, r_max=0.58, specular=0.34, tex_stem="ship_machinery",
    )
    _make_matte_solid_shader(
        out_mats["ty_brass_fitting"], _hex_to_linear("#857246"),
        metallic=0.80, r_min=0.44, r_max=0.58, specular=0.34, tex_stem="ship_machinery",
    )
    _build_heatblued_exhaust_shader(out_mats["ty_titanium_heatblued"], soot_level=0.48)

    m_ch = out_mats["ty_chrome_rod"]
    m_ch.use_nodes = True
    for n in m_ch.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            n.inputs["Metallic"].default_value = 0.95
            if not n.inputs["Roughness"].is_linked:
                n.inputs["Roughness"].default_value = 0.18
    _zero_all_clearcoat(m_ch)

    _make_matte_solid_shader(out_mats["ty_int_frame_dark"],  _hex_to_linear("#1E222A"), 0.42, 0.56, 0.72, 0.30, "ship_hull_composite")
    _make_matte_solid_shader(out_mats["ty_int_wall_mid"],    _hex_to_linear("#3D4552"), 0.34, 0.56, 0.72, 0.30, "ship_interior_wall")
    _make_matte_solid_shader(out_mats["ty_floor_deck_tile"], _hex_to_linear("#2A3039"), 0.44, 0.58, 0.76, 0.28, "ship_deck_grate")
    _make_matte_solid_shader(out_mats["ty_floor_grate"],     _hex_to_linear("#434B56"), 0.72, 0.50, 0.68, 0.34, "ship_deck_grate")
    _make_matte_solid_shader(out_mats["ty_pipe_power_amber"],  _hex_to_linear("#8A5B32"), 0.34, 0.54, 0.68, 0.30, "ship_machinery")
    _make_matte_solid_shader(out_mats["ty_pipe_coolant_cyan"], _hex_to_linear("#3A6678"), 0.34, 0.54, 0.68, 0.30, "ship_machinery")
    _make_matte_solid_shader(out_mats["ty_pipe_fuel_red"],     _hex_to_linear("#6B2E26"), 0.28, 0.56, 0.70, 0.30, "ship_machinery")
    _make_matte_solid_shader(out_mats["ty_hazard_yellow"],     _hex_to_linear("#94783A"), 0.08, 0.64, 0.78, 0.26, "ship_hull_composite")
    _make_matte_solid_shader(out_mats["ty_hose_rubber"],       _hex_to_linear("#181B20"), 0.00, 0.80, 0.92, 0.18, "ship_fabric", 2.2, edge_wear=0.04)
    _make_matte_solid_shader(out_mats["ty_fabric_seat"],       _hex_to_linear("#232830"), 0.00, 0.82, 0.94, 0.16, "ship_fabric", 1.8, edge_wear=0.04)

    _build_crystal_canopy_shader(out_mats["ty_canopy_glass"], stealth_tint=True)
    # Crystal-clear HUD dichroic combiner glass (ZERO milky glow hiding reticle!)
    m_hud_g = out_mats["ty_glass_clear"]
    m_hud_g.use_nodes = True
    nt_g = m_hud_g.node_tree
    nt_g.nodes.clear()
    g_out = nt_g.nodes.new("ShaderNodeOutputMaterial")
    g_tr = nt_g.nodes.new("ShaderNodeBsdfTransparent")
    g_tr.inputs["Color"].default_value = (0.86, 0.96, 0.90, 1.0)
    nt_g.links.new(g_tr.outputs["BSDF"], g_out.inputs["Surface"])
    _build_matte_stencil_shader(out_mats["ty_decal_stencil"], stencil_path)

    for emi_slot, col_rgba, strength in (
        ("ty_emi_amber",    (1.00, 0.44, 0.10, 1.0), 3.4),
        ("ty_emi_ion_blue", (0.18, 0.62, 1.00, 1.0), 5.0),
        ("ty_emi_cyan",     (0.18, 0.82, 0.98, 1.0), 4.0),
        ("ty_emi_green",    (0.14, 0.92, 0.42, 1.0), 4.2),
        ("ty_emi_warm",     (1.00, 0.90, 0.76, 1.0), 3.2),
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

    for m in out_mats.values():
        _zero_all_clearcoat(m)

    return out_mats


def _build_shrike_va_mapped_materials(shk_ty_mats: dict[str, bpy.types.Material]) -> dict[str, bpy.types.Material]:
    """Maps every Varda Aerospace (`va_*`) slot cleanly onto Shrike V6's 4K matte stealth shaders."""
    va_base = dict(build_varda_aerospace_materials(livery="stealth"))
    remap = {
        "va_hull_stealth_carbon":  "ty_hull_gunmetal",
        "va_hull_titanium_silver": "ty_hull_ceramic_white",
        "va_hull_obsidian_slate":  "ty_hull_slate",
        "va_accent_cobalt":        "ty_hull_accent_amber",
        "va_accent_gold":          "ty_hull_accent_amber",
        "va_accent_crimson":       "ty_hull_accent_crimson",
        "va_armor_ram_dark":       "ty_armor_carbon",
        "va_titanium_bare":        "ty_titanium_bare",
        "va_titanium_heatblued":   "ty_titanium_heatblued",
        "va_chrome_rod":           "ty_chrome_rod",
        "va_gold_busbar":          "ty_brass_fitting",
        "va_copper_coil":          "ty_copper_coil",
        "va_int_wall_slate":       "ty_int_wall_mid",
        "va_int_wall_silver":      "ty_hull_ceramic_white",
        "va_int_frame_carbon":     "ty_int_frame_dark",
        "va_floor_titanium_deck":  "ty_floor_deck_tile",
        "va_floor_grate":          "ty_floor_grate",
        "va_pipe_power_gold":      "ty_pipe_power_amber",
        "va_pipe_coolant_cyan":    "ty_pipe_coolant_cyan",
        "va_pipe_fuel_cobalt":     "ty_pipe_fuel_red",
        "va_hose_rubber":          "ty_hose_rubber",
        "va_alcantara_dark":       "ty_fabric_seat",
        "va_alcantara_stitch":     "ty_hull_slate",
        "va_hazard_gold":          "ty_hazard_yellow",
        "va_canopy_gold_glass":    "ty_canopy_glass",
        "va_glass_smoked":         "ty_canopy_glass",
        "va_glass_sapphire":       "ty_glass_clear",
        "va_emi_ice_cyan":         "ty_emi_cyan",
        "va_emi_cobalt":           "ty_emi_ion_blue",
        "va_emi_gold":             "ty_emi_amber",
        "va_emi_hud_green":        "ty_emi_green",
        "va_emi_red":              "ty_emi_red",
        "va_emi_white":            "ty_emi_warm",
        "va_emi_thermal_amber":    "ty_emi_radiator_cherry",
    }
    out: dict[str, bpy.types.Material] = {}
    for va_slot, orig_mat in va_base.items():
        if va_slot in remap and remap[va_slot] in shk_ty_mats:
            out[va_slot] = shk_ty_mats[remap[va_slot]]
        else:
            cp_name = f"SHK6_{va_slot}"
            old = bpy.data.materials.get(cp_name)
            if old is not None:
                try:
                    bpy.data.materials.remove(old)
                except Exception:
                    pass
            m = orig_mat.copy()
            m.name = cp_name
            _zero_all_clearcoat(m)
            if m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED" and va_slot == "va_decal_stencil":
                        n.inputs["Roughness"].default_value = 0.72
                        if n.inputs.get("Emission Strength") is not None:
                            n.inputs["Emission Strength"].default_value = 0.0
            out[va_slot] = m
    return out


# ---------------------------------------------------------------------------
# Curved Organic-Stealth Arched Fuselage Profile (X in [-7.95, +4.15])
# ---------------------------------------------------------------------------

def _shrike_half_profile(x: float) -> list[tuple[float, float]]:
    stations = [
        # x,     y_b,   z_bel,  y_ch,  z_ch,   y_s,   z_s,    y_sp,  z_sp,   z_top
        (-7.95,  0.48, -0.04,   0.78,  0.18,   0.64,  0.48,   0.32,  0.64,   0.68),
        (-7.10,  1.22, -0.26,   1.84,  0.14,   1.52,  0.58,   0.64,  0.86,   0.94),
        (-5.60,  1.32, -0.36,   1.94,  0.14,   1.56,  0.68,   0.74,  1.06,   1.16),
        (-3.20,  1.22, -0.40,   1.90,  0.16,   1.50,  0.76,   0.76,  1.20,   1.30),
        (-0.85,  1.06, -0.42,   1.68,  0.20,   1.20,  0.80,   0.66,  1.22,   1.30),
        (+0.50,  0.88, -0.42,   1.40,  0.22,   0.96,  0.80,   0.54,  1.10,   1.18),
        (+2.40,  0.72, -0.38,   1.20,  0.24,   0.84,  0.72,   0.46,  0.94,   0.98),
        (+3.65,  0.62, -0.32,   1.14,  0.22,   0.76,  0.62,   0.42,  0.68,   0.72),
        (+4.15,  0.46, -0.24,   0.98,  0.20,   0.66,  0.54,   0.34,  0.58,   0.62),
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
    _, y_b, z_bel, y_ch, z_ch, y_s, z_s, y_sp, z_sp, z_top = st
    return [
        (0.0,  z_bel),
        (y_b,  z_bel),
        (y_ch, z_ch),
        (y_s,  z_s),
        (y_sp, z_sp),
        (0.0,  z_top),
    ]


# ---------------------------------------------------------------------------
# 1. HIGH-GRANULARITY SPLIT-MANDIBLE NOSE, FRAMELESS BUBBLE CANOPY & SERVICE BAY
# ---------------------------------------------------------------------------

def _build_shrike_v6_fuselage_and_canopy(b: ShipKitBuilder) -> None:
    """Sculpts Shrike V6's overlapping 45-deg stealth mandible tiles, rotary cannon channel,
    frameless unobstructed bubble canopy & open port S1 maintenance bay."""
    # Recessed dark-carbon forward nose bulkhead & armored cannon bay shrouds (X = +3.75 -> +5.20)
    b.chamfer_box((+4.32, 0.0, +0.06), (1.15, 0.96, 0.44), cut=0.06, mat="ty_armor_carbon", bucket="heavy")
    b.chamfer_box((+4.22, 0.0, +0.40), (0.64, 0.72, 0.24), cut=0.05, mat="ty_hull_gunmetal", bucket="plate")
    # Faceted EO/IR nose optical sensor eye right under forward windscreen sill
    b.chamfer_box((+4.58, 0.0, +0.36), (0.36, 0.38, 0.18), cut=0.04, mat="ty_hull_slate", bucket="mech")
    b.cylinder((+4.76, 0.0, +0.36), 0.072, 0.05, "ty_glass_clear", segs=20, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((+4.74, 0.0, +0.36), 0.056, 0.042, 0.02, "ty_emi_cyan", segs=20, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))

    # HEAVY UNDERSLUNG TWIN-BARREL ROTARY CANNON CLUSTER + Armored Blast Shroud & Cooling Louvers!
    b.chamfer_box((+5.12, 0.0, +0.06), (1.42, 0.52, 0.30), cut=0.05, mat="ty_hull_slate", bucket="heavy")
    b.chamfer_box((+5.36, 0.0, +0.22), (1.12, 0.40, 0.09), cut=0.03, mat="ty_titanium_bare", bucket="plate")
    b.louver_slats((+5.25, 0.0, +0.27), 0.72, 0.24, 0.026, count=6, angle_deg=32.0, mat="ty_armor_carbon", rot=(-math.pi * 0.5, 0.0, 0.0))
    for sy_g in (-0.13, +0.13):
        b.cylinder((+6.72, sy_g, +0.06), 0.026, 2.15, "ty_titanium_bare", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        for bi in range(4):
            ba = bi * math.pi * 0.5 + math.pi * 0.25
            by = sy_g + math.cos(ba) * 0.044
            bz = +0.06 + math.sin(ba) * 0.044
            b.cylinder((+6.76, by, bz), 0.018, 2.24, "ty_titanium_bare" if bi % 2 == 0 else "ty_titanium_heatblued",
                       segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        for cx in (+6.05, +6.68, +7.30, +7.76):
            b.ring((cx, sy_g, +0.06), 0.076, 0.032, 0.062, "ty_titanium_bare", segs=18, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))

    # TWIN SCULPTED COMPOUND-CURVED ARMORED FORWARD MANDIBLES + MULTI-TIERED 45-DEG STEALTH ARMOR TILES!
    for sy in (-1.0, 1.0):
        mand_stations = [
            (+3.45, 0.38, 1.24, -0.26, +0.14, +0.58, +0.56),
            (+4.65, 0.44, 1.22, -0.20, +0.18, +0.58, +0.54),
            (+6.05, 0.45, 1.08, -0.10, +0.22, +0.52, +0.48),
            (+7.55, 0.38, 0.84, +0.02, +0.24, +0.44, +0.40),
            (+8.75, 0.29, 0.56, +0.12, +0.24, +0.34, +0.31),
            (+9.48, 0.22, 0.34, +0.18, +0.22, +0.25, +0.24),
        ]
        mand_secs = []
        for x, yi, yo, zb, zmo, zto, zti in mand_stations:
            ym_o = _lerp(yi, yo, 0.72)
            pts = [
                (x, sy * yi,   zb + 0.04),
                (x, sy * ym_o, zb),
                (x, sy * yo,   zmo),
                (x, sy * ym_o, zto),
                (x, sy * yi,   zti),
                (x, sy * (yi + 0.03), _lerp(zb + 0.04, zti, 0.5)),
            ]
            mand_secs.append(pts if sy > 0 else list(reversed(pts)))
        b.loft_sections(mand_secs, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

        # 3 Segmented Overlapping 45-Deg Stealth Armor Shingle Plates along each mandible (breaks smooth polygon!)
        def _mand_tile(i0: int, i1: int, mat_t: str, lift: float = 0.044):
            to_r, ti_r = [], []
            for x, yi, yo, zb, zmo, zto, zti in mand_stations[i0:i1 + 1]:
                ym_o = _lerp(yi, yo, 0.70)
                ri = [(x, sy * (yi + 0.03), zti + 0.008), (x, sy * ym_o, zto + 0.008), (x, sy * (yo - 0.03), zmo + 0.036)]
                ro = [(x, sy * (yi + 0.05), zti + lift),  (x, sy * ym_o, zto + lift + 0.008), (x, sy * (yo + 0.01), zmo + 0.052)]
                if sy < 0:
                    ri.reverse()
                    ro.reverse()
                ti_r.append(ri)
                to_r.append(ro)
            _add_thick_ribbon(b, to_r, ti_r, mat=mat_t, bucket="plate")

        _mand_tile(0, 1, "ty_hull_slate",         lift=0.048)
        _mand_tile(1, 2, "ty_hull_ceramic_white", lift=0.042)
        _mand_tile(2, 4, "ty_hull_slate",         lift=0.036)

        # Structural rib bridges & cooling louvre notches along inner mandible cannon channel wall!
        for rx, ryi, rzt in ((+5.05, 0.44, 0.52), (+6.35, 0.43, 0.46), (+7.55, 0.37, 0.39)):
            b.chamfer_box((rx, sy * (ryi + 0.04), rzt - 0.14), (0.36, 0.08, 0.24), cut=0.02, mat="ty_armor_carbon", bucket="mech")

        # Brushed-titanium razor outer leading chine & inner blast rail
        b.beam((+3.60, sy * 1.24, +0.16), (+6.05, sy * 1.09, +0.22), 0.056, 0.070, "ty_titanium_bare", bucket="mech")
        b.beam((+6.05, sy * 1.09, +0.22), (+9.42, sy * 0.34, +0.22), 0.046, 0.060, "ty_titanium_bare", bucket="mech")
        b.beam((+4.40, sy * 0.42, +0.26), (+8.95, sy * 0.27, +0.25), 0.042, 0.055, "ty_armor_carbon", bucket="mech")

        # Restrained Low-Vis Muted Steel-Blue Squadron Chevron along outer mandible cheek
        b.loft_sections([
            [(+4.35, sy * 1.04, +0.52), (+4.35, sy * 1.19, +0.36), (+4.35, sy * 1.21, +0.39), (+4.35, sy * 1.06, +0.55)],
            [(+7.20, sy * 0.73, +0.42), (+7.20, sy * 0.86, +0.31), (+7.20, sy * 0.88, +0.34), (+7.20, sy * 0.75, +0.45)],
            [(+8.75, sy * 0.46, +0.33), (+8.75, sy * 0.55, +0.26), (+8.75, sy * 0.57, +0.28), (+8.75, sy * 0.48, +0.35)],
        ], mat="ty_hull_accent_amber", bucket="fine")
        b.stencil_quad((+5.75, sy * 1.14, +0.24), 0.82, 0.20, region="tessel_badge",
                       facing="+Y" if sy > 0 else "-Y", yaw_z=sy * -0.14)

    # ------------------------------------------------------------------
    # B. OPEN FIGHTER COCKPIT TUB LOWER HULL (X = -0.60 -> +4.15)
    # ------------------------------------------------------------------
    ck_xs = [-0.60, 0.25, 1.25, 2.35, 3.35, 4.15]
    ck_o, ck_i = [], []
    for x in ck_xs:
        p = _shrike_half_profile(x)
        o_r = [(x, -p[3][0], p[3][1]), (x, -p[2][0], p[2][1]), (x, -p[1][0], p[1][1]),
               (x, p[0][0], p[0][1]),
               (x, p[1][0], p[1][1]), (x, p[2][0], p[2][1]), (x, p[3][0], p[3][1])]
        i_r = [(x, -p[3][0] + 0.12, p[3][1] - 0.02), (x, -p[2][0] + 0.24, p[2][1] + 0.04), (x, -p[1][0] + 0.14, p[1][1] + 0.12),
               (x, 0.0, p[0][1] + 0.14),
               (x, p[1][0] - 0.14, p[1][1] + 0.12), (x, p[2][0] - 0.24, p[2][1] + 0.04), (x, p[3][0] - 0.12, p[3][1] - 0.02)]
        ck_o.append(o_r)
        ck_i.append(i_r)
    _add_thick_ribbon(b, ck_o, ck_i, mat="ty_hull_gunmetal", bucket="heavy")

    b.box((+1.55, 0.0, -0.04), (3.85, 1.38, 0.08), "ty_floor_deck_tile", bucket="heavy")
    b.chamfer_box((-0.36, 0.0, 0.62), (0.18, 1.56, 1.18), cut=0.06, mat="ty_int_frame_dark", bucket="heavy")
    for sy in (-1.0, 1.0):
        b.box((+1.45, sy * 0.64, 0.42), (2.75, 0.22, 0.46), "ty_int_frame_dark", bucket="mech")
        b.box((+1.45, sy * 0.62, 0.66), (2.55, 0.16, 0.03), "ty_hull_slate", bucket="fine")
        b.box((+1.45, sy * 0.56, 0.675), (1.80, 0.02, 0.012), "ty_emi_cyan", bucket="raw")
        b.stencil_quad((+2.20, sy * 1.08, 0.50), 0.56, 0.14, region="rescue_canopy",
                       facing="+Y" if sy > 0 else "-Y", yaw_z=sy * -0.12)
        # Stepped titanium cockpit sill strake + steel-blue accent pinstripe
        b.beam((-0.55, sy * 1.20, 0.78), (+4.10, sy * 0.70, 0.56), 0.064, 0.090, "ty_hull_ceramic_white", bucket="plate")
        b.beam((-0.55, sy * 1.26, 0.72), (+4.10, sy * 0.74, 0.51), 0.028, 0.042, "ty_hull_accent_amber", bucket="fine")

    # ------------------------------------------------------------------
    # C. FRAMELESS FACETED F-22/SABRE BUBBLE STEALTH CANOPY (100% UNOBSTRUCTED PILOT POV!)
    #    ZERO forward bow/mid bars blocking the pilot! Only lower sill + rear arch behind pilot eye!
    # ------------------------------------------------------------------
    sill_p = [(4.12, 0.64, 0.56), (3.05, 0.76, 0.66), (1.80, 0.86, 0.74), (0.55, 0.94, 0.79), (-0.60, 1.16, 0.80)]
    mid_p  = [(4.08, 0.40, 0.64), (3.00, 0.54, 1.02), (1.78, 0.62, 1.26), (0.55, 0.62, 1.28), (-0.60, 0.72, 1.18)]
    top_p  = [(4.06, 0.12, 0.68), (2.96, 0.22, 1.16), (1.76, 0.28, 1.44), (0.55, 0.30, 1.42), (-0.60, 0.36, 1.30)]

    def _mir(pts):
        return [(x, -y, z) for x, y, z in pts]

    sill_s, mid_s, top_s = _mir(sill_p), _mir(mid_p), _mir(top_p)

    # Lower perimeter canopy sill rail ONLY + rear canopy arch strictly behind pilot eye (idx 3, 4)!
    for rail, r_w in ((sill_p, 0.068), (sill_s, 0.068)):
        for i in range(len(rail) - 1):
            b.beam(rail[i], rail[i + 1], r_w, r_w, "ty_hull_gunmetal", bucket="mech")
    for idx, thick in ((0, 0.046), (3, 0.068), (4, 0.098)):
        hoop = [sill_s[idx], mid_s[idx], top_s[idx], top_p[idx], mid_p[idx], sill_p[idx]]
        for k in range(len(hoop) - 1):
            b.beam(hoop[k], hoop[k + 1], thick, thick, "ty_hull_gunmetal", bucket="heavy")

    # Airtight matte graphite-slate turtle-deck behind pilot (idx 3..4)
    td_o, td_i = [], []
    for idx in (3, 4):
        row_o = [sill_s[idx], mid_s[idx], top_s[idx], (top_p[idx][0], 0.0, top_p[idx][2] + 0.015), top_p[idx], mid_p[idx], sill_p[idx]]
        row_i = [(p[0], p[1] * 0.86, p[2] - 0.04) for p in row_o]
        td_o.append(row_o)
        td_i.append(row_i)
    _add_thick_ribbon(b, td_o, td_i, mat="ty_hull_slate", bucket="plate")

    # Crystal-Clear Frameless Smoked Bubble Canopy Glass Panes (idx 0..3 -> 180 deg clean fighter view!)
    for i in range(3):
        b.loft_sections([
            [top_s[i], top_p[i], (top_p[i][0], top_p[i][1], top_p[i][2] - 0.012), (top_s[i][0], top_s[i][1], top_s[i][2] - 0.012)],
            [top_s[i + 1], top_p[i + 1], (top_p[i + 1][0], top_p[i + 1][1], top_p[i + 1][2] - 0.012), (top_s[i + 1][0], top_s[i + 1][1], top_s[i + 1][2] - 0.012)],
        ], mat="ty_canopy_glass", bucket="raw")
        for sr, mr, tr, sgn in ((sill_p, mid_p, top_p, 1.0), (sill_s, mid_s, top_s, -1.0)):
            b.loft_sections([
                [mr[i], tr[i], (tr[i][0], tr[i][1] - sgn * 0.010, tr[i][2] - 0.010), (mr[i][0], mr[i][1] - sgn * 0.010, mr[i][2] - 0.010)],
                [mr[i + 1], tr[i + 1], (tr[i + 1][0], tr[i + 1][1] - sgn * 0.010, tr[i + 1][2] - 0.010), (mr[i + 1][0], mr[i + 1][1] - sgn * 0.010, mr[i + 1][2] - 0.010)],
            ], mat="ty_canopy_glass", bucket="raw")
            b.loft_sections([
                [sr[i], mr[i], (mr[i][0], mr[i][1] - sgn * 0.010, mr[i][2]), (sr[i][0], sr[i][1] - sgn * 0.010, sr[i][2])],
                [sr[i + 1], mr[i + 1], (mr[i + 1][0], mr[i + 1][1] - sgn * 0.010, mr[i + 1][2]), (sr[i + 1][0], sr[i + 1][1] - sgn * 0.010, sr[i + 1][2])],
            ], mat="ty_canopy_glass", bucket="raw")

    # ------------------------------------------------------------------
    # D. HIGH-GRANULARITY AFT FUSELAGE + OPEN PORT EXTERNAL S1 SERVICE BAY!
    # ------------------------------------------------------------------
    rear_secs = []
    for x in [-7.95, -7.10, -6.20, -5.40, -4.55]:
        p = _shrike_half_profile(x)
        ring = [(x, y, z) for y, z in p] + [(x, -y, z) for y, z in reversed(p[1:-1])]
        rear_secs.append(ring)
    b.loft_sections(rear_secs, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

    col_secs = []
    for x in [-1.20, -0.60]:
        p = _shrike_half_profile(x)
        ring = [(x, y, z) for y, z in p] + [(x, -y, z) for y, z in reversed(p[1:-1])]
        col_secs.append(ring)
    b.loft_sections(col_secs, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

    mid_aft_secs = []
    for x in [-4.55, -2.90, -1.20]:
        p = _shrike_half_profile(x)
        ring = [
            (x, p[0][0],  p[0][1]),
            (x, p[1][0],  p[1][1]),
            (x, p[2][0],  p[2][1]),
            (x, 1.44,     0.44),
            (x, 0.38,     0.24),
            (x, 0.36,     1.04),
            (x, p[5][0],  p[5][1]),
            (x, -p[4][0], p[4][1]),
            (x, -p[3][0], p[3][1]),
            (x, -p[2][0], p[2][1]),
            (x, -p[1][0], p[1][1]),
        ]
        mid_aft_secs.append(ring)
    b.loft_sections(mid_aft_secs, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

    # Matte carbon bay pocket liner + oxidized copper power & steel-teal coolant conduits
    b.box((-2.88, +0.88, 0.28), (3.24, 0.98, 0.06), "ty_armor_carbon", bucket="mech")
    b.box((-2.88, +0.42, 0.66), (3.24, 0.06, 0.72), "ty_armor_carbon", bucket="mech")
    b.box((-2.88, +0.46, 0.96), (3.10, 0.025, 0.020), "ty_emi_warm", bucket="raw")
    b.tube((-4.52, +0.52, 0.90), (-1.22, +0.52, 0.90), 0.030, "ty_pipe_power_amber", segs=14)
    b.tube((-4.52, +0.52, 0.82), (-1.22, +0.52, 0.82), 0.026, "ty_pipe_coolant_cyan", segs=14)
    b.tube((-4.52, +1.30, 0.46), (-1.22, +1.30, 0.46), 0.024, "ty_pipe_power_amber", segs=12)
    b.tube((-4.52, +1.34, 0.40), (-1.22, +1.34, 0.40), 0.022, "ty_pipe_coolant_cyan", segs=12)

    # OPEN HINGED ARMORED EXTERNAL MAINTENANCE HATCH raised +52 deg on twin chrome hydraulic struts!
    b.push_tr((-2.88, +0.44, 1.12), (math.radians(+52.0), 0.0, 0.0))
    b.chamfer_box((0.0, +0.54, 0.035), (3.30, 1.06, 0.068), cut=0.04, mat="ty_hull_slate", bucket="plate")
    # Stepped segmented armor lid tiles on top of raised hatch!
    for hx in (-1.05, 0.0, +1.05):
        b.chamfer_box((hx, +0.54, 0.072), (0.94, 0.82, 0.022), cut=0.03, mat="ty_hull_gunmetal", bucket="mech")
    b.box((0.0, +0.54, -0.008), (3.10, 0.90, 0.024), "ty_int_frame_dark", bucket="mech")
    for rx in (-1.10, -0.36, +0.36, +1.10):
        b.box((rx, +0.54, -0.022), (0.045, 0.86, 0.032), "ty_hull_gunmetal", bucket="fine")
    b.box((0.0, +1.00, 0.048), (3.14, 0.075, 0.022), "ty_hull_accent_amber", bucket="fine")
    b.stencil_quad((0.0, +0.54, 0.088), 1.32, 0.32, region="no_step", facing="+Z")
    b.pop_xform()
    for sx in (-4.28, -1.48):
        b.hydraulic_piston((sx, +1.26, 0.44), (sx, +0.98, 1.80), barrel_r=0.024, barrel_frac=0.54,
                           barrel_mat="ty_hull_gunmetal", collar_mat="ty_titanium_bare")

    # Starboard Segmented 45-Deg Stealth Spine Armor Panels (3 distinct stepped plates!)
    for x0, x1, m_s in ((-6.80, -4.60, "ty_hull_slate"), (-4.42, -2.40, "ty_hull_ceramic_white"), (-2.22, -0.75, "ty_hull_slate")):
        st_o, st_i = [], []
        for x in (x0, x1):
            p = _shrike_half_profile(x)
            r_i = [(x, -p[4][0] * 0.96, p[4][1] + 0.010), (x, -p[3][0] * 0.99, p[3][1] + 0.010)]
            r_o = [(x, -p[4][0] * 0.99, p[4][1] + 0.056), (x, -p[3][0] * 1.02, p[3][1] + 0.048)]
            st_i.append(list(reversed(r_i)))
            st_o.append(list(reversed(r_o)))
        _add_thick_ribbon(b, st_o, st_i, mat=m_s, bucket="plate")

    # Sculpted Twin-Ridge Organic-Stealth Dorsal Split-Spine (flanking central recessed thermal channel!)
    for sy_sp in (-1.0, 1.0):
        for x0, x1, m_r in ((-7.55, -5.20, "ty_hull_slate"), (-5.05, -2.50, "ty_hull_ceramic_white"), (-2.35, -0.60, "ty_hull_slate")):
            sp_o, sp_i = [], []
            for x in (x0, (x0 + x1) * 0.5, x1):
                p = _shrike_half_profile(x)
                y_in = sy_sp * max(0.08, p[4][0] * 0.22)
                y_out = sy_sp * max(0.18, p[4][0] * 0.62)
                zt = p[5][1]
                ri = [(x, y_in, zt - 0.01), (x, y_out, zt - 0.03)]
                ro = [(x, y_in, zt + 0.068), (x, y_out, zt + 0.042)]
                if sy_sp < 0:
                    ri.reverse()
                    ro.reverse()
                sp_i.append(ri)
                sp_o.append(ro)
            _add_thick_ribbon(b, sp_o, sp_i, mat=m_r, bucket="plate")
    b.box((-2.85, 0.0, 1.32), (3.10, 0.14, 0.026), "ty_hull_accent_amber", bucket="fine")
    b.stencil_quad((-2.85, -1.16, 1.02), 1.12, 0.26, region="tessel_badge", facing="+Z", roll_y=-0.38)

    # Upgraded Aft Twin 2D Stealth Vectoring Exhaust Deck Shrouds + Hydraulic Nozzle Vector Actuators!
    for sy in (-1.0, 1.0):
        b.chamfer_box((-7.65, sy * 1.02, +0.60), (2.05, 1.12, 0.095), cut=0.09, mat="ty_armor_carbon", bucket="plate")
        b.chamfer_box((-7.65, sy * 1.02, -0.14), (1.82, 1.04, 0.085), cut=0.07, mat="ty_armor_carbon", bucket="plate")
        # Serrated heat-blued outer vectoring shroud tabs + twin vector actuators
        b.chamfer_box((-8.52, sy * 1.02, +0.58), (0.44, 0.94, 0.055), cut=0.05, mat="ty_titanium_heatblued", bucket="mech",
                      rot=(0.0, math.radians(-8.0), 0.0))
        b.chamfer_box((-8.45, sy * 1.02, -0.12), (0.44, 0.88, 0.055), cut=0.05, mat="ty_titanium_heatblued", bucket="mech",
                      rot=(0.0, math.radians(+8.0), 0.0))
        b.hydraulic_piston((-7.20, sy * 1.54, +0.46), (-8.38, sy * 1.48, +0.55),
                           barrel_r=0.022, barrel_frac=0.55, barrel_mat="ty_hull_slate", collar_mat="ty_titanium_bare")


# ---------------------------------------------------------------------------
# 2. HIGH-GRANULARITY FORWARD-SWEPT CRANKED-GULL BLADE WINGS, CANTED TAILS & LADDER
# ---------------------------------------------------------------------------

def _shrike_outer_wing_surface(y_abs: float) -> tuple[float, float, float, float]:
    """Analytic outer forward-swept wing (x_le, x_te, z_mid, thick) for exact flush-snap greeble placement!"""
    stations = [
        (3.06, +0.05, -4.55, +0.58, 0.29),
        (4.65, +0.98, -3.15, +0.20, 0.22),
        (6.35, +2.05, -1.65, -0.18, 0.14),
        (7.46, +1.35, -2.08, -0.34, 0.08),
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


def _build_shrike_v6_wings_tails_and_ladder(b: ShipKitBuilder) -> None:
    """Sculpts Shrike V6's faceted stealth armor wing tiling, cranked-gull blades, tails & ladder!"""
    for sy in (-1.0, 1.0):
        def _wsec(y_abs: float, x_le: float, x_te: float, z_mid: float, thick: float) -> list[tuple[float, float, float]]:
            y = sy * y_abs
            ch = x_le - x_te
            x1 = x_le - ch * 0.22
            x2 = x_le - ch * 0.68
            ht = thick * 0.5
            pts = [
                (x_le, y, z_mid),
                (x1,   y, z_mid + ht * 0.94),
                (x2,   y, z_mid + ht * 1.00),
                (x_te, y, z_mid + ht * 0.08),
                (x_te, y, z_mid - ht * 0.12),
                (x2,   y, z_mid - ht * 0.84),
                (x1,   y, z_mid - ht * 0.78),
            ]
            return pts if sy > 0 else list(reversed(pts))

        # A. Forward-Strake Inner Wing Roots (+10 deg upward dihedral to gull knuckle)
        root_secs = [
            _wsec(1.06, +3.65, -5.65, +0.20, 0.46),
            _wsec(2.05, +1.70, -5.30, +0.38, 0.38),
            _wsec(3.10, +0.05, -4.55, +0.58, 0.30),
        ]
        b.loft_sections(root_secs, mat="ty_hull_gunmetal", bucket="heavy")

        # Armored Gull-Wing Forward-Sweep Knuckle Fairing + Stepped Armor Ribs!
        b.chamfer_box((-2.15, sy * 3.12, +0.60), (4.24, 0.50, 0.40), cut=0.07, mat="ty_hull_slate", bucket="heavy")
        b.chamfer_box((-2.15, sy * 3.12, +0.81), (3.56, 0.34, 0.052), cut=0.04, mat="ty_hull_ceramic_white", bucket="plate")
        b.box((-2.15, sy * 3.12, +0.842), (3.30, 0.16, 0.020), "ty_hull_accent_amber", bucket="fine")
        for kx in (-3.65, -2.85, -1.35, -0.55):
            b.box((kx, sy * 3.12, +0.835), (0.06, 0.44, 0.036), "ty_titanium_bare", bucket="fine")

        # B. Aggressive Forward-Swept Cranked-Gull Outer Blade Wings (-14 deg negative dihedral!)
        outer_blade = [
            _wsec(3.06, +0.05, -4.55, +0.58, 0.29),
            _wsec(4.65, +0.98, -3.15, +0.20, 0.22),
            _wsec(6.35, +2.05, -1.65, -0.18, 0.14),
            _wsec(7.46, +1.35, -2.08, -0.34, 0.08),
        ]
        b.loft_sections(outer_blade, mat="ty_hull_gunmetal", bucket="heavy")

        # Dull Brushed-Titanium Forward-Swept Leading Chine Blades!
        b.beam((+3.62, sy * 1.08, +0.20), (+0.05, sy * 3.10, +0.58), 0.088, 0.098, "ty_hull_ceramic_white", bucket="mech")
        b.beam((+0.05, sy * 3.10, +0.58), (+2.05, sy * 6.35, -0.18), 0.076, 0.086, "ty_hull_ceramic_white", bucket="mech")
        b.beam((+2.05, sy * 6.35, -0.18), (+1.35, sy * 7.46, -0.34), 0.054, 0.062, "ty_titanium_bare", bucket="mech")

        # MULTI-LAYERED 45-DEG CHAMFERED STEALTH ARMOR WING TILES (breaks ALL flat wing polygons!)
        def _wskin_seg(y0, y1, f_le, f_te, mat_s, lift=0.040, outer=True):
            po, pi = [], []
            for ya in (y0, y1):
                if outer:
                    xle, xte, zm, th = _shrike_outer_wing_surface(ya)
                else:
                    t = (ya - 1.06) / (3.10 - 1.06)
                    xle = _lerp(+3.65, +0.05, t)
                    xte = _lerp(-5.65, -4.55, t)
                    zm  = _lerp(+0.20, +0.58, t)
                    th  = _lerp(0.46, 0.30, t)
                ch = xle - xte
                xa, xb = xle - ch * f_le, xle - ch * f_te
                zt = zm + th * 0.49
                ri = [(xa, sy * ya, zt + 0.005), (xb, sy * ya, zt + 0.005)]
                ro = [(xa, sy * ya, zt + lift),  (xb, sy * ya, zt + lift * 0.90)]
                if sy < 0:
                    ri.reverse()
                    ro.reverse()
                pi.append(ri)
                po.append(ro)
            _add_thick_ribbon(b, po, pi, mat=mat_s, bucket="plate")

        # Razor-thin 45-deg stealth armor tiles framing a TRUE recessed inner wing-root truss bay!
        _wskin_seg(1.48, 2.86, 0.14, 0.44, "ty_hull_slate",         lift=0.042, outer=False)
        _wskin_seg(1.52, 2.86, 0.80, 0.94, "ty_hull_slate",         lift=0.042, outer=False)
        _wskin_seg(1.48, 1.78, 0.44, 0.80, "ty_hull_ceramic_white", lift=0.042, outer=False)
        _wskin_seg(2.58, 2.86, 0.44, 0.80, "ty_hull_ceramic_white", lift=0.042, outer=False)
        _wskin_seg(3.38, 4.72, 0.14, 0.46, "ty_hull_slate",         lift=0.026, outer=True)
        _wskin_seg(3.42, 4.68, 0.52, 0.78, "ty_hull_ceramic_white", lift=0.022, outer=True)
        _wskin_seg(4.86, 6.26, 0.16, 0.50, "ty_hull_slate",         lift=0.022, outer=True)
        _wskin_seg(4.90, 6.18, 0.56, 0.80, "ty_hull_gunmetal",      lift=0.020, outer=True)
        # Articulated trailing-edge stealth elevon flaps on outer wing!
        b.loft_sections([
            _wsec(3.55, -4.16, -4.58, +0.46, 0.14),
            _wsec(6.15, -1.86, -2.26, -0.14, 0.08),
        ], mat="ty_hull_slate", bucket="mech")

        # Low-Vis Muted Steel-Blue Forward-Swept Squadron Stripe
        b.loft_sections([
            [(-0.75, sy * 3.35, +0.66), (-1.28, sy * 3.35, +0.66), (-1.28, sy * 3.35, +0.692), (-0.75, sy * 3.35, +0.692)],
            [(+0.78, sy * 6.20, -0.05), (+0.32, sy * 6.20, -0.05), (+0.32, sy * 6.20, -0.022), (+0.78, sy * 6.20, -0.022)],
        ], mat="ty_hull_accent_amber", bucket="fine")
        b.stencil_quad((-2.15, sy * 3.12, +0.856), 0.74, 0.18, region="no_step", facing="+Z")

        # Downturned Raptor Wingtip Stabilizer Blade
        tip_dn = [
            _wsec(7.42, +1.36, -2.06, -0.34, 0.085),
            _wsec(7.62, +0.96, -2.28, -0.44, 0.062),
            _wsec(7.72, +0.35, -2.55, -0.82, 0.038),
        ]
        b.loft_sections(tip_dn, mat="ty_hull_ceramic_white", bucket="plate")

        # Recessed Under-Wing Stealth Missile Bay
        b.chamfer_box((-2.25, sy * 2.45, +0.18), (2.35, 0.62, 0.16), cut=0.05, mat="ty_armor_carbon", bucket="mech")
        b.chamfer_box((-2.25, sy * 2.78, +0.02), (2.15, 0.045, 0.26), cut=0.02, mat="ty_hull_slate", bucket="plate",
                      rot=(sy * math.radians(18.0), 0.0, 0.0))
        mx, my, mz = -2.20, sy * 2.45, +0.02
        b.cylinder((mx, my, mz), 0.066, 1.88, "ty_hull_ceramic_white", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.lathe([(0.004, 0.28), (0.036, 0.16), (0.066, 0.0)], center=(mx + 0.94, my, mz), segs=18,
                mat="ty_armor_carbon", bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0), closed=False)
        b.ring((mx + 0.58, my, mz), 0.070, 0.064, 0.12, "ty_hull_accent_amber", segs=18, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

        # C. Canted 38-Deg Dorsal Stealth Tail Fins + Ventral Stabilizers
        def _fin_sec(u: float) -> list[tuple[float, float, float]]:
            z = _lerp(0.58, 2.58, u)
            yc = sy * _lerp(1.48, 2.88, u)
            xle = _lerp(-4.65, -7.85, u)
            xte = _lerp(-8.05, -9.28, u)
            ht = _lerp(0.11, 0.036, u)
            pts = [
                (xle, yc, z),
                (_lerp(xle, xte, 0.28), yc + sy * ht, z),
                (_lerp(xle, xte, 0.78), yc + sy * ht * 0.82, z),
                (xte, yc, z),
                (_lerp(xle, xte, 0.78), yc - sy * ht * 0.82, z),
                (_lerp(xle, xte, 0.28), yc - sy * ht, z),
            ]
            return pts if sy > 0 else list(reversed(pts))

        # Non-overlapping contiguous fin bands -> ZERO coplanar Z-fighting!
        b.loft_sections([_fin_sec(0.0),  _fin_sec(0.24)], mat="ty_hull_gunmetal",     bucket="plate")
        b.loft_sections([_fin_sec(0.24), _fin_sec(0.78)], mat="ty_hull_slate",        bucket="plate")
        b.loft_sections([_fin_sec(0.78), _fin_sec(1.00)], mat="ty_hull_accent_amber", bucket="plate")
        b.beam((-4.68, sy * 1.48, 0.60), (-7.85, sy * 2.88, 2.56), 0.084, 0.112, "ty_hull_ceramic_white", bucket="mech")

        def _vfin_sec(u: float) -> list[tuple[float, float, float]]:
            z = _lerp(-0.14, -0.60, u)
            yc = sy * _lerp(1.54, 2.18, u)
            xle = _lerp(-5.80, -7.10, u)
            xte = _lerp(-8.00, -8.55, u)
            ht = _lerp(0.075, 0.028, u)
            pts = [
                (xle, yc, z),
                (_lerp(xle, xte, 0.30), yc + sy * ht, z),
                (_lerp(xle, xte, 0.78), yc + sy * ht * 0.82, z),
                (xte, yc, z),
                (_lerp(xle, xte, 0.78), yc - sy * ht * 0.82, z),
                (_lerp(xle, xte, 0.30), yc - sy * ht, z),
            ]
            return pts if sy > 0 else list(reversed(pts))

        b.loft_sections([_vfin_sec(0.0), _vfin_sec(1.0)], mat="ty_hull_slate", bucket="plate")

    # D. Recessed Landing Gear Wheel Wells & Serrated Bay Doors
    b.chamfer_box((+3.75, 0.0, -0.26), (1.12, 0.72, 0.14), cut=0.025, mat="ty_armor_carbon", bucket="mech")
    for sy in (-1.0, 1.0):
        b.chamfer_box((+3.75, sy * 0.44, -0.44), (1.02, 0.042, 0.28), cut=0.012, mat="ty_hull_gunmetal", bucket="plate",
                      rot=(sy * math.radians(34.0), 0.0, 0.0))
        b.chamfer_box((-3.05, sy * 1.76, -0.28), (1.30, 0.84, 0.18), cut=0.03, mat="ty_armor_carbon", bucket="mech")
        for sd in (-1.0, 1.0):
            b.chamfer_box((-3.05, sy * 1.76 + sd * 0.46, -0.46), (1.18, 0.045, 0.34), cut=0.015, mat="ty_hull_slate", bucket="plate",
                          rot=(sd * math.radians(-28.0), 0.0, 0.0))

    # E. Deployed Port Telescoping Boarding Ladder (flush on tarmac Z = -1.180 m!)
    top_y, bot_y = +0.90, +1.38
    top_z, bot_z = +0.68, -GEAR_M
    for ox in (-0.21, +0.21):
        b.beam((+1.78 + ox, top_y, top_z), (+1.78 + ox, bot_y, bot_z + 0.04), 0.036, 0.044, "ty_titanium_bare", bucket="mech")
        b.box((+1.78 + ox, bot_y, bot_z + 0.022), (0.075, 0.12, 0.044), "ty_hose_rubber", bucket="fine")
        b.box((+1.78 + ox, top_y - 0.04, top_z), (0.065, 0.12, 0.075), "ty_hull_gunmetal", bucket="fine")
    for ri in range(6):
        t = (ri + 0.5) / 6.0
        ry = _lerp(bot_y, top_y, t)
        rz = _lerp(bot_z + 0.14, top_z - 0.12, t)
        b.chamfer_box((+1.78, ry, rz), (0.40, 0.075, 0.024), cut=0.006, mat="ty_hull_gunmetal", bucket="fine")
        b.box((+1.78, ry + 0.034, rz + 0.004), (0.34, 0.014, 0.010), "ty_hazard_yellow", bucket="fine")
    b.box((+1.78, +0.98, +0.54), (0.28, 0.022, 0.020), "ty_emi_amber", bucket="raw")


# ---------------------------------------------------------------------------
# Varda Kit Cache & Spawner
# ---------------------------------------------------------------------------

def _get_va_mesh(part_id: str, va_mats: dict[str, bpy.types.Material], cache: dict[str, bpy.types.Mesh]) -> bpy.types.Mesh:
    key = f"shk6_va__{part_id}"
    m = cache.get(key)
    if m is not None:
        return m
    obj, _sockets = build_va_part(part_id, mats=va_mats, livery="stealth")
    mesh = obj.data
    mesh.name = key
    mesh.use_fake_user = True
    bpy.data.objects.remove(obj, do_unlink=True)
    cache[key] = mesh
    return mesh


def _spawn(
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
# Assemble Complete Shrike V6 & Export `SpaceShipSystems.cpp` Report
# ---------------------------------------------------------------------------

def build_shrike_v6(
    scene: bpy.types.Scene,
    kit_cache: dict[str, bpy.types.Mesh] | None = None,
    sc_mats: dict[str, bpy.types.Material] | None = None,
    export: bool = True,
    out_dir: str = SHRIKE_V6_OUT_DIR,
) -> tuple[list[bpy.types.Object], dict[str, Any]]:
    """Assembles Shrike V6 (Polaris-granularity stealth interceptor + 26 sc_ext_* GLBs + open S1 bay)."""
    os.makedirs(out_dir, exist_ok=True)
    shk_mats = build_shrike_v6_materials(out_dir)
    va_mats = _build_shrike_va_mapped_materials(shk_mats)
    if sc_mats is None:
        sc_mats = build_ship_sc_greeble_materials("shrike")
    if kit_cache is None:
        kit_cache = {}

    objs: list[bpy.types.Object] = []

    # 1. High-Granularity Stealth Split-Mandible Airframe + Frameless Bubble Canopy + Open S1 Hatch
    b = ShipKitBuilder("shrike_v6_airframe", slots=TY_SLOTS)
    _build_shrike_v6_fuselage_and_canopy(b)
    _build_shrike_v6_wings_tails_and_ladder(b)
    airframe_obj = b.finish(shk_mats)
    objs.append(airframe_obj)

    def place_va(pid: str, name: str, pos, rot_deg=(0.0, 0.0, 0.0), scale=1.0):
        mesh = _get_va_mesh(pid, va_mats, kit_cache)
        ob = _spawn(scene, mesh, f"shk6_{name}", pos, rot_deg, scale)
        objs.append(ob)
        return ob

    sc_greeble_count = 0

    def place_sc(pid: str, name: str, pos, normal=(0.0, 0.0, 1.0), fwd=(1.0, 0.0, 0.0), scale=1.0, sink=0.010):
        nonlocal sc_greeble_count
        mesh = load_sc_ext_glb_mesh(pid, sc_mats, kit_cache, prefix="shk6_sc")
        ob = place_sc_greeble_on_surface(scene, mesh, f"shk6_sc_{name}", pos, normal=normal, forward_hint=fwd, scale=scale, sink=sink)
        objs.append(ob)
        sc_greeble_count += 1
        return ob

    # ==================================================================
    # 2. TRACK S5 3D EXTERIOR SURFACE GRANULARITY (27 RECESSED & RAZOR-FLUSH `sc_ext_*` GLBs!)
    #    Compressed Z + sunken mounting into carved stealth recesses -> ZERO protruding blocks!
    # ==================================================================
    # A. Dorsal Spine, Aft Cooling Slits & Starboard Recessed Service Deck (clear of open port S1 bay!)
    place_sc("sc_ext_spine_fairing_ridge_4m", "spine_aft_ridge",  (-5.85, 0.0, +1.14),   (0, 0, 1),          (1, 0, 0), (0.50, 0.54, 0.28), sink=0.038)
    # Recessed starboard dorsal pipe trench seated 100% cleanly flush on starboard spine armor (ZERO corner clip!)
    place_sc("sc_ext_dorsal_pipe_trench_4m",  "stbd_pipe_trench", (-2.95, -1.04, +1.03), (0.0, -0.42, 0.908),(1, 0, 0), (0.56, 0.44, 0.28), sink=0.022)
    place_sc("sc_ext_service_bay_hatch_2m",   "stbd_aft_hatch",   (-5.05, -1.10, +0.94), (0.0, -0.44, 0.898),(1, 0, 0), (0.50, 0.42, 0.22), sink=0.018)

    for sy, tag in ((+1.0, "port"), (-1.0, "stbd")):
        # Aft engine deck warm-amber thermal cooling slit trenches recessed cleanly into aft deck!
        place_sc("sc_ext_cooling_slit_trench_4m",   f"aft_cool_slit_{tag}",
                 (-6.15, sy * 0.96, +0.86), (0.0, sy * 0.28, 0.96), (1, 0, 0), (0.44, 0.50, 0.34), sink=0.048)
        # Aft chaff/flare countermeasure pockets recessed flush inboard of twin canted tail fins!
        place_sc("sc_ext_chaff_flare_dispenser_1m", f"chaff_{tag}",
                 (-7.22, sy * 0.98, +0.76), (0.0, sy * 0.24, 0.97), (1, 0, 0), (0.44, 0.44, 0.32), sink=0.044)
        # Forward wing-root S-duct boundary-layer exhaust grilles recessed flush into wing strake!
        place_sc("sc_ext_vent_exhaust_grille_2m",   f"sduct_vent_{tag}",
                 (+0.60, sy * 1.74, +0.52), (0.0, -sy * 0.17, 0.985), (1, 0, 0), (0.54, 0.46, 0.28), sink=0.012)
        # Inner wing-root Warren truss bay seated cleanly INSIDE the carved stealth armor pocket (ZERO clip!)
        place_sc("sc_ext_truss_cutout_bay_4m",      f"root_truss_{tag}",
                 (-2.85, sy * 2.18, +0.59), (0.0, -sy * 0.17, 0.985), (1, 0, 0), (0.48, 0.52, 0.30), sink=0.008)

        # Exposed hydraulic elevon flap actuators embedded cleanly along trailing-edge hinge line!
        ow_norm = (0.0, sy * 0.242, 0.970)
        for fi, yf in enumerate((4.25, 5.65), start=1):
            xle, xte, zm, th = _shrike_outer_wing_surface(yf)
            s_xy = 0.46 if fi == 1 else 0.36
            place_sc("sc_ext_wing_flap_actuator_2m", f"wing_flap_{fi}_{tag}",
                     (xte + 0.32, sy * yf, zm + th * 0.48),
                     ow_norm, (0.82, -sy * 0.57, 0.0), (s_xy, s_xy, s_xy * 0.56), sink=0.056)

        # Ultra-low-observable razor-flush AESA stealth radar panels embedded into mandible top deck!
        place_sc("sc_ext_phased_radar_plate_2m", f"mand_radar_{tag}",
                 (+5.35, sy * 0.80, +0.58), (0.05, sy * 0.08, 0.995), (1, 0, 0), (0.52, 0.34, 0.20), sink=0.032)
        # Deeply recessed micro-RCS quad thruster pockets (rim flush with mandible & aft stealth flanks!)
        place_sc("sc_ext_rcs_quad_cluster_1m",   f"rcs_fwd_{tag}",
                 (+6.65, sy * 0.98, +0.26), (0.16, sy * 0.98, 0.10), (1, 0, 0), (0.38, 0.38, 0.40), sink=0.068)
        place_sc("sc_ext_rcs_quad_cluster_1m",   f"rcs_aft_{tag}",
                 (-6.25, sy * 1.88, +0.24), (0.0, sy * 0.94, 0.34), (1, 0, 0), (0.40, 0.40, 0.40), sink=0.070)
        # Sleek low-profile mandible tip pitot/EW needle arrays
        place_sc("sc_ext_comms_needle_array_3m", f"comms_mand_{tag}",
                 (+7.95, sy * 0.64, +0.36), (0.06, sy * 0.22, 0.97), (1, 0, 0), (0.36, 0.36, 0.30), sink=0.038)
        # Razor-flush cockpit shoulder amber formation slits
        place_sc("sc_ext_slit_nav_light_amber_1m", f"slit_shoulder_{tag}",
                 (+2.50, sy * 1.00, +0.72), (0.04, sy * 0.42, 0.90), (1, 0, 0), (0.42, 0.42, 0.26), sink=0.028)
        # Razor-flush wingtip talon hooded jewel red/green nav slits
        place_sc("sc_ext_slit_nav_light_red_green_1m", f"nav_tip_{tag}",
                 (+1.10, sy * 7.28, -0.26), (0.0, sy * 0.24, 0.97), (1, 0, 0), (0.34, 0.34, 0.26), sink=0.026)

    # ==================================================================
    # 3. VARDA AEROSPACE STEALTH EXTERIOR HARDWARE (2D NOZZLES, S-DUCTS, CANNONS, GEAR)
    # ==================================================================
    place_va("va_ext_2d_vector_nozzle", "nozzle_2d_port", (-7.62, +1.02, -0.14), (0, 0, 0), 0.82)
    place_va("va_ext_2d_vector_nozzle", "nozzle_2d_stbd", (-7.62, -1.02, -0.14), (0, 0, 0), 0.82)

    place_va("va_ext_s_duct_intake_cowl", "sduct_port", (+1.38, +1.48, -0.28), (0, 0, -6), 0.66)
    place_va("va_ext_s_duct_intake_cowl", "sduct_stbd", (+1.38, -1.48, -0.28), (0, 0, +6), 0.66)

    place_va("va_ext_chin_eoir_sensor_pod", "chin_eoir", (+4.85, 0.0, -0.34), (0, 0, 0), 0.72)

    place_va("va_ext_recessed_plasma_cannon", "wing_gun_port", (-0.55, +3.12, +0.30), (0, 0, 0), 0.76)
    place_va("va_ext_recessed_plasma_cannon", "wing_gun_stbd", (-0.55, -3.12, +0.30), (0, 0, 0), 0.76)

    place_va("va_ext_serrated_radiator_louver", "dorsal_rad", (-4.45, 0.0, +1.06), (0, 0, 0), 0.56)

    place_va("va_ext_stealth_landing_gear", "gear_nose", (+3.75,  0.0,   -GEAR_M), (0, 0, 90), 0.66)
    place_va("va_ext_stealth_landing_gear", "gear_port", (-3.05, +1.76,  -GEAR_M), (0, 0, 90), 0.70)
    place_va("va_ext_stealth_landing_gear", "gear_stbd", (-3.05, -1.76,  -GEAR_M), (0, 0, 90), 0.70)

    # ==================================================================
    # 4. VARDA SINGLE-SEAT FIGHTER COCKPIT (NO WALKABLE INTERIOR!)
    # ==================================================================
    place_va("va_cockpit_ejection_seat",   "pilot_seat",  (+1.15, 0.0, +0.02), (0, +8, -90), 0.80)
    place_va("va_cockpit_sidestick_hotas", "pilot_hotas", (+1.56, 0.0, +0.02), (0, 0, -90),  0.78)
    place_va("va_cockpit_holo_hud_dash",   "pilot_mfds",  (+2.18, 0.0, +0.00), (0, 0, -90),  0.66)

    # ==================================================================
    # 5. OPEN PORT EXTERNAL MAINTENANCE BAY (5 Physicalized Varda S1 Modules + Fuse Box!)
    # ==================================================================
    place_va("va_sys_recon_avionics_pack", "ext_bay_avionics",    (-1.58, +1.04, +0.44), (-38, 0, 180), 0.68)
    place_va("va_sys_capacitor_cell_s1",   "ext_bay_capacitor",   (-2.22, +1.04, +0.44), (-38, 0, 180), 0.68)
    place_va("va_sys_shield_emitter_s1",   "ext_bay_shield",      (-2.86, +1.04, +0.44), (-38, 0, 180), 0.68)
    place_va("va_sys_power_core_s1",       "ext_bay_power_plant", (-3.50, +1.04, +0.44), (-38, 0, 180), 0.68)
    place_va("va_sys_cryo_cooler_s1",      "ext_bay_cooler",      (-4.14, +1.04, +0.44), (-38, 0, 180), 0.68)
    place_va("va_sys_relay_fuse_panel",    "ext_fuse_box",        (-1.26, +0.86, +0.34), (0, 0, -90),   0.62)

    # ==================================================================
    # 6. HARD VERIFICATION AUDITS (CLEARCOAT=0 & BUBBLE-CANOPY SIGHTLINE!) + REPORT
    # ==================================================================
    bpy.context.view_layer.update()
    pilot_eye = (1.10, 0.0, 1.06)
    cc_audit = audit_scene_clearcoat(objs)
    sight_audit = audit_cockpit_sightline(objs, pilot_eye, yaw_range_deg=(-24.0, +24.0), pitch_range_deg=(-6.0, +14.0))

    if not cc_audit["zero_clearcoat_pass"]:
        raise RuntimeError(f"Shrike V6 clearcoat audit FAILED: {cc_audit['clearcoat_violations']}")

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

    board_pt = pt_s(1.78, +1.65, -GEAR_M)
    service_stand = pt_s(-2.85, +1.85, -GEAR_M)

    report: dict[str, Any] = {
        "name": "ship_shrike",
        "version": "v6.0_polaris_stealth_4k",
        "manufacturer": "Varda Aerospace",
        "class": "fighter",
        "seats": 1,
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
        "seat": {"f": 1.15, "r": 0.0, "u": 0.02},
        "pilot_eye": {"f": 1.10, "r": 0.0, "u": 1.06},
        "boarding_point": {"f": 1.78, "r": -1.65, "u": -GEAR_M},
        "boarding_faces": [0.0, 1.0, 0.0],
        "cockpit": {"f": [-0.35, 3.60], "r": [-0.68, 0.68], "u": [0.0, 1.44]},
        "components": [
            {"name": "power_plant",      "kind": "power_plant",       "point": pt_s(-3.50, +1.04, 0.58), "stand": service_stand, "size": [0.58, 0.42, 0.62]},
            {"name": "shield_generator", "kind": "shield_generator",  "point": pt_s(-2.86, +1.04, 0.58), "stand": service_stand, "size": [0.58, 0.42, 0.62]},
            {"name": "cooler",           "kind": "cooler",            "point": pt_s(-4.14, +1.04, 0.58), "stand": service_stand, "size": [0.58, 0.42, 0.62]},
            {"name": "avionics",         "kind": "avionics",          "point": pt_s(-1.58, +1.04, 0.58), "stand": service_stand, "size": [0.58, 0.42, 0.62]},
            {"name": "weapons_capacitor","kind": "weapons_capacitor", "point": pt_s(-2.22, +1.04, 0.58), "stand": service_stand, "size": [0.58, 0.42, 0.62]},
            {"name": "port_engine",      "kind": "engine",            "point": pt_s(-7.62, +1.02, 0.20), "stand": service_stand, "size": [2.20, 1.04, 0.72]},
            {"name": "stbd_engine",      "kind": "engine",            "point": pt_s(-7.62, -1.02, 0.20), "stand": service_stand, "size": [2.20, 1.04, 0.72]},
            {"name": "jump_drive",       "kind": "jump_drive",        "point": pt_s(-5.00, 0.0, 0.45),   "stand": service_stand, "size": [0.90, 0.80, 0.70]},
            {"name": "life_support",     "kind": "life_support",      "point": pt_s(-0.60, +0.50, 0.40), "stand": board_pt,      "size": [0.50, 0.40, 0.55]},
            {"name": "fuel_tank",        "kind": "fuel_tank",         "point": pt_s(-3.40, -0.75, 0.42), "stand": service_stand, "size": [1.80, 0.65, 0.55]},
        ],
        "conduits": [
            {"from": "power_plant", "to": "port_engine",       "kind": "power",   "junction": {"point": pt_s(-1.26, +0.86, 0.44), "stand": service_stand}},
            {"from": "power_plant", "to": "stbd_engine",       "kind": "power",   "junction": {"point": pt_s(-1.26, +0.86, 0.44), "stand": service_stand}},
            {"from": "cooler",      "to": "weapons_capacitor", "kind": "coolant", "junction": {"point": pt_s(-1.26, +0.86, 0.44), "stand": service_stand}},
        ],
        "guns": [
            {"name": "nose_rotary_port", "point": pt_s(7.78, +0.125, +0.04), "direction": [1.0, 0.0, 0.0]},
            {"name": "nose_rotary_stbd", "point": pt_s(7.78, -0.125, +0.04), "direction": [1.0, 0.0, 0.0]},
            {"name": "wing_port",        "point": pt_s(0.65, +3.12,  +0.48), "direction": [1.0, 0.0, 0.0]},
            {"name": "wing_stbd",        "point": pt_s(0.65, -3.12,  +0.48), "direction": [1.0, 0.0, 0.0]},
        ],
        "engine_nozzles": [
            {"name": "engine_port", "point": pt_s(-8.62, +1.02, +0.20), "direction": [-1.0, 0.0, 0.0], "radius": 0.40},
            {"name": "engine_stbd", "point": pt_s(-8.62, -1.02, +0.20), "direction": [-1.0, 0.0, 0.0], "radius": 0.40},
        ],
        "lights": [
            {"kind": "cockpit", "point": pt_s(+1.45, 0.0, +1.10)},
            {"kind": "landing", "point": pt_s(+3.75, 0.0, -0.46)},
            {"kind": "landing", "point": pt_s(-3.05, +1.76, -0.42)},
            {"kind": "landing", "point": pt_s(-3.05, -1.76, -0.42)},
        ],
        "parts": [
            {"name": "gear_nose", "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 0.85]},
            {"name": "gear_port", "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 0.88]},
            {"name": "gear_stbd", "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 0.88]},
            {"name": "ladder",    "drive": "ramp", "window": [0.0, 1.0],  "slide": [0.0, -0.55, 0.85]},
            {"name": "service_hatch_port", "drive": "service", "window": [0.0, 1.0],
             "turns": [{"pivot": [-2.88, -0.44, 1.12], "axis": [1.0, 0.0, 0.0], "deg": 58.0}]},
        ],
    }

    if export:
        os.makedirs(out_dir, exist_ok=True)
        glb_path = os.path.join(out_dir, "shrike_v6.glb")
        export_objs_glb(objs, glb_path)
        glb_info = inspect_glb_materials(glb_path)
        report["glb"] = {
            "file": "shrike_v6.glb",
            **glb_info,
        }
        rep_path = os.path.join(out_dir, "shrike_v6_report.json")
        with open(rep_path, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
        print(
            f"[build_shrike_v6] EXPORTED {glb_path} | {total_tris:,d} tris | {sc_greeble_count} sc_ext_* GLBs | "
            f"{glb_info['material_count']} mats | {glb_info['file_bytes'] // 1024:,d} KB | "
            f"L={report['length']}m W={report['width']}m H={report['height']}m | "
            f"clearcoat_pass={cc_audit['zero_clearcoat_pass']} | "
            f"cockpit_clear={sight_audit['clear_pct']}% (center={sight_audit['center_cone_clear']})",
            flush=True,
        )

    return objs, report


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_shrike_v6(bpy.context.scene, export=True)
