#!/usr/bin/env python3
"""SpaceGame Ecumenopolis ("CORUSCANT") Phase 4 — 6-District Planet-Wide Diversity Showcase Renderer.

Synthesizes EVERY SpaceGame architectural & modular innovation IN-MEMORY (100% intact
scanned CC0 PBR multi-slot materials, ZERO bare slabs, ZERO snow, ZERO exterior moss,
ZERO modern 2024 zebra-crosswalk car roads!):

  Kits synthesized:
    - `urban_street_kit` (grand civic stairs + ramps, 3 non-repeating shopfront arcades,
      pedestrian skywalks, dense midrise rows, courtyard blocks, commercial gallerias,
      enterable vaulted transit concourse, freight rail yards, back-alleys)
    - `groundworks_kit` (battered retaining embankments, grated steel walkways, industrial
      deckways/junctions, precast plaza tiles, access ramps, grand stairs, security fences)
    - `meridian_landmarks_kit` (`mer_concord_spire_540m` + `mer_concord_capitol_140m`)
    - `military_v4_5_composer` (`m45_double_wide_carrier_arm_144m`, `m45_garrison_hangar_monolith`)
    - `megacity_v6_kit`, `megacity_industrial_v1_kit`, `macro_arch_kit`
    - `refinery_v3_kit`, `cargo_hub_v1_kit`, `mine_v3_kit`, `orbital_v3_kit`
    - `starport_town_v2_kit`, `shanty_v3_kit`
    - ALL 6 Tier-1 `micro_kit*` libraries (`micro_kit`, `micro_kit_frontier`, `micro_kit_variants`,
      `micro_kit_variants_wave2`, `micro_kit_living_civic`, `micro_kit_hangar_armory`)
    - Real sculpted 171k-tri Wyvern V4.5 + ALL 5 deployed landing gear GLBs

Renders 6 COMPLETELY DIFFERENT Coruscant World Districts at 1600x900 Cycles OptiX + OIDN
into `SourceAssets/generated/cities/ecumenopolis_proto/districts/`:
  1. `ecu_d1_imperial_senate_grand_plaza.jpg`         — Monumental Ceremonial Senate Plaza & Spire Core
  2. `ecu_d2_the_works_industrial_foundry_trench.jpg` — "The Works" Smoky Industrial Smelter Abyss
  3. `ecu_d3_orbital_tether_mega_starport.jpg`        — Sky-High Intermodal Mega-Starport & Orbital Tether
  4. `ecu_d4_working_class_terraced_bazaar.jpg`       — Sunlit Terraced Working-Class Residential & Market Canyon
  5. `ecu_d5_interior_concourse_to_skyline.jpg`       — Eye-Level Sky-Terminal Interior Looking Out Over Coruscant
  6. `ecu_d6_high_altitude_polycentric_horizon.jpg`   — 600m High-Altitude Sweeping Polycentric Horizon Vista

Usage (ALWAYS run on live NVIDIA L4 GPU workstation — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_ecumenopolis_districts.py \\
      --sync-out SourceAssets/generated/cities/ecumenopolis_proto/districts \\
      -- --samples 64 --shots 1,2,3,4,5,6
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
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

from loc_kit import cargo_hub_v1_kit as cg1  # noqa: E402
from loc_kit import groundworks_kit as gw  # noqa: E402
from loc_kit import macro_arch_kit as mac  # noqa: E402
from loc_kit import megacity_industrial_v1_kit as indc  # noqa: E402
from loc_kit import megacity_v6_kit as mc6  # noqa: E402
from loc_kit import meridian_landmarks_kit as mlk  # noqa: E402
from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import micro_kit_hangar_armory as mkh  # noqa: E402
from loc_kit import micro_kit_living_civic as mkl  # noqa: E402
from loc_kit import micro_kit_variants as mkv  # noqa: E402
from loc_kit import micro_kit_variants_wave2 as mkw2  # noqa: E402
from loc_kit import military_v4_5_composer as m45  # noqa: E402
from loc_kit import mine_v3_kit as mn3  # noqa: E402
from loc_kit import orbital_v3_kit as orb3  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import refinery_v3_kit as rf3  # noqa: E402
from loc_kit import shanty_v3_kit as sh3  # noqa: E402
from loc_kit import starport_town_v2_kit as st2  # noqa: E402
from loc_kit import urban_street_kit as urb  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "cities", "ecumenopolis_proto", "districts")
MAPS_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "cities", "ecumenopolis_proto", "maps")
DECALS_DIR = os.path.join(PROJECT, "SourceAssets", "pbr_library", "decals")
SIGNAGE_ATLAS_PATH = os.path.join(DECALS_DIR, "scifi_signage_atlas.png")
UI_SCREENS_ATLAS_PATH = os.path.join(DECALS_DIR, "ui_screens_atlas.png")

SIGNAGE_UV_CROPS: dict[str, tuple[float, float, float, float]] = {
    "hangar_bay": (0.015, 0.808, 0.490, 0.990),
    "airlock": (0.510, 0.808, 0.985, 0.990),
    "high_voltage": (0.015, 0.616, 0.490, 0.798),
    "maglock_deck": (0.510, 0.616, 0.985, 0.798),
    "restricted": (0.015, 0.425, 0.490, 0.606),
    "sector_transit": (0.510, 0.425, 0.985, 0.606),
    "hydro_dome": (0.015, 0.234, 0.490, 0.415),
    "deep_core": (0.510, 0.234, 0.985, 0.415),
    "chevrons": (0.005, 0.122, 0.995, 0.212),
    "hazard": (0.005, 0.015, 0.995, 0.102),
}

UI_UV_GRID: dict[str, tuple[int, int]] = {
    "nav_starchart": (0, 0),
    "system_overview": (1, 0),
    "flight_departures": (2, 0),
    "deep_core_bore": (3, 0),
    "military_radar": (1, 1),
    "reactor_core": (2, 1),
    "cargo_manifest": (0, 2),
    "weather_atmo": (1, 2),
    "subspace_comms": (2, 2),
    "flight_hud": (3, 3),
}


# ---------------------------------------------------------------------------
# Render Engine, Camera & Lighting Helpers (OptiX NVIDIA L4 + OIDN + AgX)
# ---------------------------------------------------------------------------
def reset_scene() -> bpy.types.Collection:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("CoruscantDistrict")
    bpy.context.scene.collection.children.link(col)
    return col


def configure_cycles(
    scene: bpy.types.Scene,
    *,
    samples: int = 64,
    width: int = 1600,
    height: int = 900,
    exposure: float = 0.05,
    volume_bounces: int = 0,
) -> str:
    info = pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 95
    scene.cycles.adaptive_threshold = 0.018
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.volume_bounces = int(volume_bounces)
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.sample_clamp_direct = 14.0
    scene.cycles.sample_clamp_indirect = 5.5
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    try:
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        if hasattr(scene.cycles, "denoising_use_gpu"):
            scene.cycles.denoising_use_gpu = (scene.cycles.device == "GPU")
    except Exception:
        pass
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
        scene.view_settings.look = "High Contrast"
    scene.view_settings.exposure = float(exposure)
    return f"{info.get('backend', scene.cycles.device)} ({info.get('devices', [])})"


def set_camera(
    scene: bpy.types.Scene,
    eye: tuple[float, float, float],
    target: tuple[float, float, float],
    *,
    lens: float = 24.0,
    clip_end: float = 18000.0,
    shift_y: float = 0.0,
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("CoruscantCam")
    cam_data.lens = float(lens)
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.12
    cam_data.clip_end = float(clip_end)
    cam_data.shift_y = float(shift_y)
    cam_obj = bpy.data.objects.new("CoruscantCam", cam_data)
    cam_obj.location = Vector(eye)
    cam_obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


def add_light(
    col: bpy.types.Collection,
    name: str,
    ltype: str,
    loc: tuple[float, float, float],
    *,
    energy: float,
    color: tuple[float, float, float] = (1.0, 1.0, 1.0),
    target: tuple[float, float, float] | None = None,
    angle_deg: float = 1.2,
    size: float = 2.0,
    hide_glossy: bool = True,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name=name, type=ltype)
    ldata.energy = float(energy)
    ldata.color = color
    if ltype == "SUN":
        ldata.angle = math.radians(angle_deg)
    elif ltype == "POINT":
        ldata.shadow_soft_size = float(size)
    elif ltype == "AREA":
        ldata.size = float(size)
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    lobj.location = Vector(loc)
    if target is not None:
        lobj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if hide_glossy and ltype == "POINT" and size >= 2.0 and hasattr(lobj, "visible_glossy"):
        lobj.visible_glossy = False
    col.objects.link(lobj)
    return lobj


def setup_coruscant_sky(
    scene: bpy.types.Scene,
    *,
    mode: str = "golden_senate",
) -> None:
    """Rich procedural atmospheric sky tuned per Coruscant district archetype!"""
    world = bpy.data.worlds.new(f"CoruscantWorld_{mode}")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elts = ramp.color_ramp.elements

    if mode == "golden_senate":
        bg.inputs["Strength"].default_value = 1.32
        elts[0].position = 0.0
        elts[0].color = (0.34, 0.28, 0.22, 1.0)
        elts[1].position = 0.44
        elts[1].color = (1.00, 0.78, 0.50, 1.0)     # Warm golden-hour Coruscant horizon glow
        e2 = ramp.color_ramp.elements.new(0.58)
        e2.color = (0.44, 0.68, 0.92, 1.0)          # Crisp upper-atmosphere sapphire azure
        e3 = ramp.color_ramp.elements.new(0.88)
        e3.color = (0.10, 0.24, 0.52, 1.0)
        cloud_col = (1.00, 0.88, 0.70)
        cloud_amt = 0.42
    elif mode == "works_smog":
        bg.inputs["Strength"].default_value = 0.78
        elts[0].position = 0.0
        elts[0].color = (0.06, 0.035, 0.020, 1.0)
        elts[1].position = 0.42
        elts[1].color = (0.72, 0.34, 0.14, 1.0)     # Heavy smoky smelter amber-rust horizon
        e2 = ramp.color_ramp.elements.new(0.60)
        e2.color = (0.28, 0.22, 0.19, 1.0)          # Sooty bronze industrial cloud deck
        e3 = ramp.color_ramp.elements.new(0.88)
        e3.color = (0.08, 0.09, 0.12, 1.0)
        cloud_col = (0.78, 0.44, 0.20)
        cloud_amt = 0.55
    elif mode == "high_starport":
        bg.inputs["Strength"].default_value = 1.38
        elts[0].position = 0.0
        elts[0].color = (0.24, 0.30, 0.38, 1.0)
        elts[1].position = 0.43
        elts[1].color = (0.94, 0.86, 0.76, 1.0)     # Crisp sunlit high-altitude horizon haze
        e2 = ramp.color_ramp.elements.new(0.56)
        e2.color = (0.30, 0.58, 0.92, 1.0)          # High-altitude cobalt sky
        e3 = ramp.color_ramp.elements.new(0.86)
        e3.color = (0.05, 0.14, 0.36, 1.0)          # Near-stratosphere deep blue
        cloud_col = (0.98, 0.95, 0.90)
        cloud_amt = 0.48
    elif mode == "bazaar_afternoon":
        bg.inputs["Strength"].default_value = 1.28
        elts[0].position = 0.0
        elts[0].color = (0.30, 0.22, 0.16, 1.0)
        elts[1].position = 0.45
        elts[1].color = (1.00, 0.72, 0.42, 1.0)     # Dusty warm amber late-afternoon canyon glow
        e2 = ramp.color_ramp.elements.new(0.60)
        e2.color = (0.48, 0.66, 0.84, 1.0)
        e3 = ramp.color_ramp.elements.new(0.88)
        e3.color = (0.14, 0.26, 0.48, 1.0)
        cloud_col = (1.00, 0.84, 0.62)
        cloud_amt = 0.36
    else:  # polycentric_horizon
        bg.inputs["Strength"].default_value = 1.24
        elts[0].position = 0.0
        elts[0].color = (0.26, 0.24, 0.22, 1.0)
        elts[1].position = 0.44
        elts[1].color = (0.98, 0.76, 0.50, 1.0)     # Sweeping golden planetary mist band
        e2 = ramp.color_ramp.elements.new(0.57)
        e2.color = (0.38, 0.62, 0.88, 1.0)
        e3 = ramp.color_ramp.elements.new(0.86)
        e3.color = (0.08, 0.20, 0.44, 1.0)
        cloud_col = (1.00, 0.88, 0.72)
        cloud_amt = 0.40

    mr = pbr._map_range(nt, sep.outputs["Z"], -0.22, 0.68, 0.0, 1.0, loc=(-220, 40), clamp=True)
    nt.links.new(mr, ramp.inputs["Fac"])

    n_cl = nt.nodes.new("ShaderNodeTexNoise")
    n_cl.inputs["Scale"].default_value = 4.2
    n_cl.inputs["Detail"].default_value = 6.0
    n_cl.inputs["Roughness"].default_value = 0.58
    nt.links.new(tc.outputs["Generated"], n_cl.inputs["Vector"])
    cl_mask = pbr._map_range(nt, n_cl.outputs["Fac"], 0.48, 0.78, 0.0, cloud_amt, loc=(-120, -220), clamp=True)
    cl_alt = pbr._map_range(nt, sep.outputs["Z"], 0.04, 0.26, 0.0, 1.0, loc=(-120, -380), clamp=True)
    cl_fac = pbr._math(nt, "MULTIPLY", cl_mask, cl_alt, loc=(60, -220), use_clamp=True)
    sky_col = pbr._mix_rgba(nt, "MIX", cl_fac, ramp.outputs["Color"], cloud_col, loc=(220, 60))
    nt.links.new(sky_col, bg.inputs["Color"])


def add_volumetric_haze_box(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    size: tuple[float, float, float],
    *,
    color: tuple[float, float, float] = (0.92, 0.56, 0.28),
    density: float = 0.0014,
    anisotropy: float = 0.52,
    emission_color: tuple[float, float, float] = (0.0, 0.0, 0.0),
    emission_strength: float = 0.0,
) -> bpy.types.Object:
    """Localized bounded volumetric industrial/atmospheric haze volume (keeps crisp areas clean!)."""
    mat = bpy.data.materials.new(f"Vol_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vs = nt.nodes.new("ShaderNodeVolumePrincipled")
    vs.inputs["Color"].default_value = (*color, 1.0)
    vs.inputs["Density"].default_value = float(density)
    vs.inputs["Anisotropy"].default_value = float(anisotropy)
    if emission_strength > 0.0:
        vs.inputs["Emission Color"].default_value = (*emission_color, 1.0)
        vs.inputs["Emission Strength"].default_value = float(emission_strength)
    nt.links.new(vs.outputs["Volume"], out.inputs["Volume"])

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.visible_shadow = False
    col.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Coruscant District-Tuned Zero-Snow / Zero-Moss Material Libraries
# ---------------------------------------------------------------------------
def build_coruscant_mc6_materials(*, warm_luxury: bool = True, twilight: bool = False) -> dict[str, bpy.types.Material]:
    pfx = f"Cor4MC6_{'Warm' if warm_luxury else 'Cool'}_{'Tw' if twilight else 'Day'}"
    emi = 2.0 if twilight else 1.25
    pearl_tint = (0.90, 0.87, 0.82) if warm_luxury else (0.82, 0.86, 0.91)
    steel_tint = (0.24, 0.34, 0.48) if warm_luxury else (0.20, 0.30, 0.44)
    return {
        "mc6_pearl_cladding": mc6._make_arch_cladding_material(
            f"{pfx}_pearl_cladding", "interior_plaster", tint=pearl_tint,
            metallic=0.12, rough_lo=0.28, rough_hi=0.56, rough_bias=-0.06,
            scan_scale=0.45, bump_strength=0.60, panel_scale=0.13,
            panel_seam_strength=0.58, panel_var=0.070, frost_amount=0.0, grime_amount=0.16, wet_bias=0.0,
        ),
        "mc6_pearl_trim": mc6._make_arch_cladding_material(
            f"{pfx}_pearl_trim", "painted_steel", tint=(0.82, 0.80, 0.78) if warm_luxury else (0.76, 0.80, 0.86),
            metallic=0.38, rough_lo=0.22, rough_hi=0.48, rough_bias=-0.08,
            scan_scale=0.55, bump_strength=0.52, panel_scale=0.20,
            panel_seam_strength=0.44, panel_var=0.055, frost_amount=0.0, grime_amount=0.14, wet_bias=0.0,
        ),
        "mc6_steel_blue": mc6._make_arch_cladding_material(
            f"{pfx}_steel_blue", "brushed_titanium", tint=steel_tint,
            metallic=0.78, rough_lo=0.20, rough_hi=0.46, rough_bias=-0.08,
            scan_scale=0.48, bump_strength=0.64, panel_scale=0.15,
            panel_seam_strength=0.56, panel_var=0.065, frost_amount=0.0, grime_amount=0.20, wet_bias=0.0,
        ),
        "mc6_slate_armor": mc6._make_arch_cladding_material(
            f"{pfx}_slate_armor", "brushed_titanium", tint=(0.15, 0.20, 0.28),
            metallic=0.78, rough_lo=0.22, rough_hi=0.50, rough_bias=-0.04,
            scan_scale=0.46, bump_strength=0.68, panel_scale=0.15,
            panel_seam_strength=0.52, panel_var=0.065, frost_amount=0.0, grime_amount=0.24, wet_bias=0.0,
        ),
        "mc6_gunmetal_mech": mc6._make_arch_cladding_material(
            f"{pfx}_gunmetal_mech", "brushed_titanium", tint=(0.16, 0.19, 0.24),
            metallic=0.84, rough_lo=0.24, rough_hi=0.54, rough_bias=0.0,
            scan_scale=0.65, bump_strength=0.72, panel_scale=0.26,
            panel_seam_strength=0.35, panel_var=0.05, frost_amount=0.0, grime_amount=0.28, wet_bias=0.0,
        ),
        "mc6_concrete_light": mc6._make_arch_cladding_material(
            f"{pfx}_concrete_light", "concrete_brutalist", tint=(0.66, 0.64, 0.60) if warm_luxury else (0.58, 0.62, 0.68),
            metallic=0.04, rough_lo=0.42, rough_hi=0.80, rough_bias=0.0,
            scan_scale=0.40, bump_strength=0.72, panel_scale=0.12,
            panel_seam_strength=0.60, panel_var=0.075, frost_amount=0.0, grime_amount=0.22, wet_bias=0.0,
        ),
        "mc6_concrete_dark": mc6._make_arch_cladding_material(
            f"{pfx}_concrete_dark", "concrete_brutalist", tint=(0.22, 0.24, 0.28),
            metallic=0.04, rough_lo=0.46, rough_hi=0.84, rough_bias=0.04,
            scan_scale=0.38, bump_strength=0.78, panel_scale=0.12,
            panel_seam_strength=0.54, panel_var=0.08, frost_amount=0.0, grime_amount=0.32, wet_bias=0.0,
        ),
        "mc6_brushed_champagne": mc6._make_arch_cladding_material(
            f"{pfx}_brushed_champagne", "brushed_titanium", tint=(0.90, 0.74, 0.42),
            metallic=0.95, rough_lo=0.14, rough_hi=0.32, rough_bias=-0.18,
            scan_scale=0.75, bump_strength=0.34, panel_scale=0.30,
            panel_seam_strength=0.16, panel_var=0.03, frost_amount=0.0, grime_amount=0.08, wet_bias=0.0,
        ),
        "mc6_dark_terrazzo": mc6._make_arch_cladding_material(
            f"{pfx}_dark_terrazzo", "concrete_brutalist", tint=(0.13, 0.15, 0.19),
            metallic=0.12, rough_lo=0.16, rough_hi=0.38, rough_bias=-0.22,
            scan_scale=0.55, bump_strength=0.36, panel_scale=0.18,
            panel_seam_strength=0.44, panel_var=0.04, frost_amount=0.0, grime_amount=0.12, wet_bias=0.0,
        ),
        "mc6_glass_curtain": mc6._make_mc6_curtain_glass(f"{pfx}_glass_curtain", twilight=twilight),
        "mc6_glass_atrium": mc6._make_frosted_atrium_glass(f"{pfx}_glass_atrium", twilight=twilight),
        "mc6_glass_clear": mc6._make_clear_biodome_glass(f"{pfx}_glass_clear"),
        "mc6_pad_deck": pbr.make_scifi_pad_material(f"{pfx}_pad_deck", climate="none", wealth=0.92),
        "mc6_emi_cyan": pbr.get_emissive_material(f"{pfx}_emi_cyan", (0.18, 0.88, 1.00), strength=7.5 * emi),
        "mc6_emi_violet": pbr.get_emissive_material(f"{pfx}_emi_gold_slit", (1.00, 0.76, 0.34), strength=7.0 * emi),
        "mc6_emi_gold": pbr.get_emissive_material(f"{pfx}_emi_gold", (1.00, 0.74, 0.30), strength=8.0 * emi),
        "mc6_emi_beacon": pbr.get_emissive_material(f"{pfx}_emi_beacon", (1.00, 0.14, 0.08), strength=14.0 * emi),
        "mc6_ui_screen": mk._make_atlas_material(f"{pfx}_ui_screen", mk.UI_ATLAS_PATH, emission_strength=4.0 * emi, roughness=0.12, base_mult=0.22),
        "mc6_signage_plate": mk._make_atlas_material(f"{pfx}_signage_plate", mk.SIGNAGE_ATLAS_PATH, emission_strength=2.6 * emi, roughness=0.22, base_mult=0.52),
    }


def build_coruscant_mer_materials(mc6_mats: dict[str, bpy.types.Material], *, water_pools: bool = True) -> dict[str, bpy.types.Material]:
    water_mat = pbr.get_glass_material("Cor4_CapitolPool", tint=(0.06, 0.18, 0.28), roughness=0.02, ior=1.333) if water_pools else mc6_mats["mc6_dark_terrazzo"]
    return {
        "mer_limestone_cladding": mc6_mats["mc6_pearl_cladding"],
        "mer_limestone_trim": mc6_mats["mc6_pearl_trim"],
        "mer_slate_titanium": mc6_mats["mc6_steel_blue"],
        "mer_gunmetal_mech": mc6_mats["mc6_gunmetal_mech"],
        "mer_concrete_seawall": mc6_mats["mc6_concrete_dark"],
        "mer_concrete_plaza": mc6_mats["mc6_concrete_light"],
        "mer_terrazzo_dark": mc6_mats["mc6_dark_terrazzo"],
        "mer_champagne_gold": mc6_mats["mc6_brushed_champagne"],
        "mer_cedar_soffit": mc6_mats["mc6_brushed_champagne"],
        "mer_glass_curtain": mc6_mats["mc6_glass_curtain"],
        "mer_glass_atrium": mc6_mats["mc6_glass_atrium"],
        "mer_glass_clear": mc6_mats["mc6_glass_clear"],
        "mer_pad_deck": mc6_mats["mc6_pad_deck"],
        "mer_emi_gold": mc6_mats["mc6_emi_gold"],
        "mer_emi_cyan": mc6_mats["mc6_emi_cyan"],
        "mer_emi_beacon": mc6_mats["mc6_emi_beacon"],
        "mer_foliage_emerald": mc6_mats["mc6_dark_terrazzo"],  # Zero exterior moss/foliage spam!
        "mer_water_pool": water_mat,
    }


def build_coruscant_urb_materials(*, style: str = "luxury", twilight: bool = False) -> dict[str, bpy.types.Material]:
    """Zero-moss Coruscant-tuned `urban_street_kit` material dictionary!"""
    mats = urb.build_urban_street_materials(twilight=twilight)
    pfx = f"Cor4Urb_{style}_{'Tw' if twilight else 'Day'}"
    if style == "luxury":
        mats["urb_sidewalk_granite"] = urb._make_world_pbr_mat(
            f"{pfx}_sidewalk", "sandstone_block", tint=(0.82, 0.79, 0.74),
            rough_lo=0.34, rough_hi=0.66, scan_scale=0.48, bump_strength=0.55,
            panel_scale=0.22, panel_seam_strength=0.42, moss_amount=0.0, grime_amount=0.14,
        )
        mats["urb_curb_stone"] = urb._make_world_pbr_mat(
            f"{pfx}_curb", "adobe_plaster", tint=(0.88, 0.85, 0.80),
            rough_lo=0.32, rough_hi=0.62, scan_scale=0.52, bump_strength=0.45,
            panel_scale=0.25, panel_seam_strength=0.35, moss_amount=0.0, grime_amount=0.12,
        )
        mats["urb_retaining_concrete"] = urb._make_world_pbr_mat(
            f"{pfx}_retain", "concrete_brutalist", tint=(0.56, 0.56, 0.58),
            rough_lo=0.42, rough_hi=0.78, scan_scale=0.38, bump_strength=0.68,
            panel_scale=0.16, panel_seam_strength=0.50, moss_amount=0.0, grime_amount=0.22,
        )
        mats["urb_limestone_facade"] = urb._make_world_pbr_mat(
            f"{pfx}_facade", "concrete_brutalist", tint=(0.84, 0.81, 0.76),
            rough_lo=0.34, rough_hi=0.66, scan_scale=0.42, bump_strength=0.56,
            panel_scale=0.15, panel_seam_strength=0.48, moss_amount=0.0, grime_amount=0.16,
        )
        mats["urb_limestone_trim"] = urb._make_world_pbr_mat(
            f"{pfx}_trim", "adobe_plaster", tint=(0.90, 0.87, 0.82),
            rough_lo=0.30, rough_hi=0.58, scan_scale=0.48, bump_strength=0.44,
            panel_scale=0.22, panel_seam_strength=0.38, moss_amount=0.0, grime_amount=0.12,
        )
    elif style == "working_bazaar":
        # Warm weathered terracotta/ochre/sandstone working-class mid-tier Coruscant palette!
        mats["urb_sidewalk_granite"] = urb._make_world_pbr_mat(
            f"{pfx}_sidewalk", "sandstone_block", tint=(0.58, 0.52, 0.44),
            rough_lo=0.48, rough_hi=0.84, scan_scale=0.46, bump_strength=0.74,
            panel_scale=0.24, panel_seam_strength=0.50, moss_amount=0.0, grime_amount=0.36,
        )
        mats["urb_curb_stone"] = urb._make_world_pbr_mat(
            f"{pfx}_curb", "concrete_brutalist", tint=(0.64, 0.58, 0.50),
            rough_lo=0.46, rough_hi=0.82, scan_scale=0.48, bump_strength=0.68,
            panel_scale=0.24, panel_seam_strength=0.44, moss_amount=0.0, grime_amount=0.32,
        )
        mats["urb_retaining_concrete"] = urb._make_world_pbr_mat(
            f"{pfx}_retain", "concrete_brutalist", tint=(0.36, 0.34, 0.32),
            rough_lo=0.54, rough_hi=0.88, scan_scale=0.36, bump_strength=0.84,
            panel_scale=0.16, panel_seam_strength=0.56, moss_amount=0.0, grime_amount=0.42,
        )
        mats["urb_limestone_facade"] = urb._make_world_pbr_mat(
            f"{pfx}_facade", "adobe_plaster", tint=(0.68, 0.56, 0.44),
            rough_lo=0.50, rough_hi=0.84, scan_scale=0.42, bump_strength=0.74,
            panel_scale=0.16, panel_seam_strength=0.46, moss_amount=0.0, grime_amount=0.36,
        )
        mats["urb_limestone_trim"] = urb._make_world_pbr_mat(
            f"{pfx}_trim", "sandstone_block", tint=(0.76, 0.66, 0.54),
            rough_lo=0.44, rough_hi=0.78, scan_scale=0.48, bump_strength=0.62,
            panel_scale=0.22, panel_seam_strength=0.42, moss_amount=0.0, grime_amount=0.30,
        )
        mats["urb_planter_foliage"] = mats["urb_terrazzo_dark"]
    else:  # works_industrial
        mats["urb_sidewalk_granite"] = urb._make_world_pbr_mat(
            f"{pfx}_sidewalk", "concrete_brutalist", tint=(0.24, 0.23, 0.22),
            rough_lo=0.54, rough_hi=0.90, scan_scale=0.40, bump_strength=0.86,
            panel_scale=0.18, panel_seam_strength=0.56, moss_amount=0.0, grime_amount=0.52,
        )
        mats["urb_retaining_concrete"] = urb._make_world_pbr_mat(
            f"{pfx}_retain", "concrete_brutalist", tint=(0.18, 0.17, 0.17),
            rough_lo=0.58, rough_hi=0.92, scan_scale=0.36, bump_strength=0.92,
            panel_scale=0.14, panel_seam_strength=0.58, moss_amount=0.0, grime_amount=0.56,
        )
        mats["urb_limestone_facade"] = mats["urb_retaining_concrete"]
        mats["urb_limestone_trim"] = mats["urb_sidewalk_granite"]
        mats["urb_planter_foliage"] = mats["urb_terrazzo_dark"]
    return mats


def build_coruscant_gw_materials(*, style: str = "luxury") -> dict[str, bpy.types.Material]:
    """Zero-moss Coruscant-tuned `groundworks_kit` material dictionary!"""
    mats = gw.build_groundworks_materials(prefix=f"Cor4GW_{style}")
    pfx = f"Cor4GW_{style}_NoMoss"
    if style == "luxury":
        deck_tint, ret_tint, curb_tint, stone_tint = (0.76, 0.74, 0.70), (0.48, 0.50, 0.54), (0.84, 0.82, 0.78), (0.78, 0.75, 0.70)
    elif style == "working_bazaar":
        deck_tint, ret_tint, curb_tint, stone_tint = (0.50, 0.46, 0.40), (0.34, 0.32, 0.30), (0.62, 0.56, 0.48), (0.58, 0.50, 0.42)
    elif style == "starport":
        deck_tint, ret_tint, curb_tint, stone_tint = (0.36, 0.40, 0.46), (0.24, 0.28, 0.34), (0.52, 0.56, 0.62), (0.32, 0.36, 0.42)
    else:  # works_industrial
        deck_tint, ret_tint, curb_tint, stone_tint = (0.22, 0.21, 0.21), (0.16, 0.16, 0.16), (0.30, 0.28, 0.26), (0.24, 0.23, 0.22)

    mats["gw_concrete_deck"] = gw._make_gw_world_pbr(f"{pfx}_deck", "concrete_brutalist", tint=deck_tint, moss_amount=0.0, rain_streak=0.14)
    mats["gw_concrete_retaining"] = gw._make_gw_world_pbr(f"{pfx}_ret", "concrete_brutalist", tint=ret_tint, moss_amount=0.0, rain_streak=0.22)
    mats["gw_concrete_curb"] = gw._make_gw_world_pbr(f"{pfx}_curb", "concrete_brutalist", tint=curb_tint, moss_amount=0.0, rain_streak=0.10)
    mats["gw_plaza_stone"] = gw._make_gw_world_pbr(f"{pfx}_stone", "sandstone_block", tint=stone_tint, moss_amount=0.0, rain_streak=0.08)
    return mats


def build_coruscant_mil45_palette() -> dict[str, bpy.types.Material]:
    """Zero-snow aerospace Coruscant Starport palette for `military_v4_5` carrier deck & hangars!"""
    mats = m45.build_mil45_palette()
    pfx = "Cor4M45_Aero"
    mats["mk_concrete"] = m45._make_world_triplanar_pbr(
        f"{pfx}_concrete", "concrete_brutalist", tint=(0.40, 0.44, 0.50),
        macro_scale=0.105, detail_scale=0.34, detail_blend=0.54,
        metallic=0.0, rough_lo=0.56, rough_hi=0.88, streak_amount=0.12, snow_amount=0.0,
        ao_distance=3.0, ao_strength=0.72, edge_wear=0.34, is_metal=False,
    )
    mats["mk_armor_hull"] = m45._make_world_triplanar_pbr(
        f"{pfx}_armor", "brushed_titanium", tint=(0.38, 0.44, 0.52),
        macro_scale=0.14, detail_scale=0.38, detail_blend=0.24,
        metallic=0.70, rough_lo=0.28, rough_hi=0.64, streak_amount=0.06, snow_amount=0.0,
        ao_distance=2.2, ao_strength=0.65, edge_wear=0.40, is_metal=True,
    )
    mats["mk_gunmetal"] = m45._make_world_triplanar_pbr(
        f"{pfx}_gunmetal", "brushed_titanium", tint=(0.20, 0.25, 0.32),
        macro_scale=0.16, detail_scale=0.44, detail_blend=0.24,
        metallic=0.84, rough_lo=0.24, rough_hi=0.58, streak_amount=0.05, snow_amount=0.0,
        ao_distance=2.0, ao_strength=0.62, edge_wear=0.45, is_metal=True,
    )
    mats["mk_steel_frame"] = m45._make_world_triplanar_pbr(
        f"{pfx}_frame", "brushed_titanium", tint=(0.28, 0.34, 0.42),
        macro_scale=0.18, detail_scale=0.46, detail_blend=0.24,
        metallic=0.78, rough_lo=0.28, rough_hi=0.64, streak_amount=0.05, snow_amount=0.0,
        ao_distance=1.6, ao_strength=0.60, edge_wear=0.42, is_metal=True,
    )
    return mats


# ---------------------------------------------------------------------------
# Fast Selective In-Memory Kit Builders (100% Real Multi-Slot Scanned PBR!)
# ---------------------------------------------------------------------------
def build_mc6_subset(mats: dict[str, bpy.types.Material], ids: list[str]) -> dict[str, bpy.types.Mesh]:
    want = set(ids)
    out: dict[str, bpy.types.Mesh] = {}
    for spec in mc6.MC6_CATALOG:
        mid = spec["id"]
        if mid not in want:
            continue
        b = mc6.MegaBuilderV6(mid)
        spec["builder"](b)
        m = b.finish(mats)
        m.use_fake_user = True
        out[mid] = m
    return out


def build_indc_subset(mats: dict[str, bpy.types.Material], ids: list[str]) -> dict[str, bpy.types.Mesh]:
    want = set(ids)
    out: dict[str, bpy.types.Mesh] = {}
    for spec in indc.INDC_CATALOG:
        mid = spec["id"]
        if mid not in want:
            continue
        b = indc.FoundryBuilder(mid)
        spec["builder"](b)
        m = b.finish(mats)
        m.use_fake_user = True
        out[mid] = m
    return out


def build_rf3_subset(mats: dict[str, bpy.types.Material], ids: list[str]) -> dict[str, bpy.types.Mesh]:
    want = set(ids)
    out: dict[str, bpy.types.Mesh] = {}
    for spec in rf3.RF3_CATALOG:
        mid = spec["id"]
        if mid not in want:
            continue
        b = rf3.RefineryBuilder(mid)
        spec["builder"](b)
        m = b.finish(mats)
        m.use_fake_user = True
        out[mid] = m
    return out


def build_cg1_subset(mats: dict[str, bpy.types.Material], ids: list[str]) -> dict[str, bpy.types.Mesh]:
    want = set(ids)
    out: dict[str, bpy.types.Mesh] = {}
    for spec in cg1.CG1_CATALOG:
        mid = spec["id"]
        if mid not in want:
            continue
        b = cg1.CargoHubBuilder(mid)
        spec["builder"](b)
        m = b.finish(mats)
        m.use_fake_user = True
        out[mid] = m
    return out


def build_mn3_subset(mats: dict[str, bpy.types.Material], ids: list[str]) -> dict[str, bpy.types.Mesh]:
    want = set(ids)
    out: dict[str, bpy.types.Mesh] = {}
    for spec in mn3.MN3_CATALOG:
        mid = spec["id"]
        if mid not in want:
            continue
        b = mn3.MineBuilder(mid)
        spec["builder"](b)
        m = b.finish(mats)
        m.use_fake_user = True
        out[mid] = m
    return out


def build_orb3_subset(mats: dict[str, bpy.types.Material], ids: list[str]) -> dict[str, bpy.types.Mesh]:
    want = set(ids)
    out: dict[str, bpy.types.Mesh] = {}
    for spec in orb3.ORB3_CATALOG:
        mid = spec["id"]
        if mid not in want:
            continue
        b = orb3.OrbitalBuilder(mid)
        spec["builder"](b)
        m = b.finish(mats)
        m.use_fake_user = True
        out[mid] = m
    return out


def build_st2_subset(mats: dict[str, bpy.types.Material], ids: list[str]) -> dict[str, bpy.types.Mesh]:
    want = set(ids)
    out: dict[str, bpy.types.Mesh] = {}
    for spec in st2.ST2_CATALOG:
        mid = spec["id"]
        if mid not in want:
            continue
        b = st2.TownBuilder(mid)
        spec["builder"](b)
        m = b.finish(mats)
        m.use_fake_user = True
        out[mid] = m
    return out


def build_sh3_subset(mats: dict[str, bpy.types.Material], ids: list[str]) -> dict[str, bpy.types.Mesh]:
    want = set(ids)
    out: dict[str, bpy.types.Mesh] = {}
    for spec in sh3.SHANTY_V3_CATALOG:
        mid = spec["id"]
        if mid not in want:
            continue
        b = sh3.ShantyV3Builder(mid)
        spec["builder"](b)
        m = b.finish(mats)
        m.use_fake_user = True
        out[mid] = m
    return out


def build_macro_subset(ids: list[str], theme: str = "megacity_vesper") -> dict[str, bpy.types.Mesh]:
    want = set(ids)
    mats = mac.build_macro_theme_materials(theme)
    out: dict[str, bpy.types.Mesh] = {}
    for spec in mac.MACRO_CATALOG:
        mid = spec["id"]
        if mid not in want:
            continue
        b = mac.MacroBuilder(mid)
        spec["builder"](b)
        m = b.finish(mats)
        m.use_fake_user = True
        out[mid] = m
    return out


def build_urb_subset(mats: dict[str, bpy.types.Material], ids: list[str], *, add_shop_variants: bool = False) -> dict[str, bpy.types.Mesh]:
    want = set(ids)
    out: dict[str, bpy.types.Mesh] = {}
    for spec in urb.URBAN_STREET_CATALOG:
        pid = spec["id"]
        if pid not in want:
            continue
        obj = spec["builder"](mats)
        m = obj.data
        m.use_fake_user = True
        out[pid] = m
        bpy.data.objects.remove(obj, do_unlink=True)
    if add_shop_variants:
        for vi in (1, 2):
            obj = urb.build_urb_shopfront_arcade_24m(mats, sign_variant=vi)
            m = obj.data
            m.use_fake_user = True
            out[f"urb_shopfront_arcade_24m__v{vi}"] = m
            bpy.data.objects.remove(obj, do_unlink=True)
    return out


def build_gw_subset(mats: dict[str, bpy.types.Material], ids: list[str]) -> dict[str, bpy.types.Mesh]:
    cache, _ = gw.build_groundworks_kit_cache(mats=mats, part_ids=ids, verbose=False)
    for m in cache.values():
        m.use_fake_user = True
    return cache


def build_micro_subset(
    kit_name: str,
    ids: list[str],
    *,
    theme: str = "megacity_vesper",
    wealth: float = 0.85,
    wear: float = 0.22,
) -> dict[str, bpy.types.Mesh]:
    want = set(ids)
    out: dict[str, bpy.types.Mesh] = {}
    if kit_name == "mk":
        mats = mk.build_theme_materials(theme, climate="none", climate_amount=0.0, wealth=wealth, wear=wear)
        for spec in mk.MICRO_CATALOG:
            if spec["id"] in want:
                b = mk.MicroBuilder(spec["id"])
                spec["builder"](b)
                m = b.finish(mats)
                m.use_fake_user = True
                out[spec["id"]] = m
    elif kit_name == "mkf":
        mats = mkf.build_theme_materials(theme, climate="none", climate_amount=0.0, wealth=wealth, wear=wear)
        for spec in mkf.MICRO_KIT_FRONTIER_CATALOG:
            if spec["id"] in want:
                b = mkf.FrontierMicroBuilder(spec["id"])
                spec["builder"](b)
                m = b.finish(mats)
                m.use_fake_user = True
                out[spec["id"]] = m
    elif kit_name == "mkl":
        mats = mkl.build_theme_materials(theme, climate="none", climate_amount=0.0, wealth=wealth, wear=wear)
        for spec in mkl.LIVING_CIVIC_CATALOG:
            if spec["id"] in want:
                b = mkl.LivingCivicMicroBuilder(spec["id"])
                spec["builder"](b)
                m = b.finish(mats)
                m.use_fake_user = True
                out[spec["id"]] = m
    elif kit_name == "mkh":
        mats = mkh.build_theme_materials(theme, climate="none", climate_amount=0.0, wealth=wealth, wear=wear)
        for spec in mkh.MICRO_KIT_HANGAR_ARMORY_CATALOG:
            if spec["id"] in want:
                b = mkh.HangarArmoryBuilder(spec["id"])
                spec["builder"](b)
                m = b.finish(mats)
                m.use_fake_user = True
                out[spec["id"]] = m
    elif kit_name == "variants":
        w1_mats: dict[str, dict[str, bpy.types.Material]] = {}
        for spec in mkv.VARIANT_CATALOG:
            if spec["id"] in want:
                cult = spec["culture"]
                if cult not in w1_mats:
                    w1_mats[cult] = mkv.build_variant_materials(cult)
                b = mkv.VariantBuilder(spec["id"])
                spec["builder"](b)
                m = b.finish(w1_mats[cult])
                m.use_fake_user = True
                out[spec["id"]] = m
        w2_mats: dict[str, dict[str, bpy.types.Material]] = {}
        for spec in mkw2.VARIANT_CATALOG_W2:
            if spec["id"] in want:
                cult = spec["culture"]
                if cult not in w2_mats:
                    w2_mats[cult] = mkw2.build_variant_materials_w2(cult)
                b = mkw2.VariantBuilderW2(spec["id"])
                spec["builder"](b)
                m = b.finish(w2_mats[cult])
                m.use_fake_user = True
                out[spec["id"]] = m
    return out


# ---------------------------------------------------------------------------
# Precision Mesh Stamping & Wyvern V4.5 + Deployed Gear Loader
# ---------------------------------------------------------------------------
def stamp_mesh(
    col: bpy.types.Collection,
    mesh: bpy.types.Mesh,
    loc: tuple[float, float, float],
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float | tuple[float, float, float] = 1.0,
    ground_z: bool = True,
    center_xy: bool = True,
    name: str | None = None,
) -> bpy.types.Object:
    sx, sy, sz = (scale, scale, scale) if isinstance(scale, (int, float)) else scale
    if ground_z or center_xy:
        lo = Vector((1e9, 1e9, 1e9))
        hi = Vector((-1e9, -1e9, -1e9))
        for v in mesh.vertices:
            c = v.co
            if c.x < lo.x: lo.x = c.x
            if c.x > hi.x: hi.x = c.x
            if c.y < lo.y: lo.y = c.y
            if c.y > hi.y: hi.y = c.y
            if c.z < lo.z: lo.z = c.z
            if c.z > hi.z: hi.z = c.z
        cx = 0.5 * (lo.x + hi.x) if center_xy else 0.0
        cy = 0.5 * (lo.y + hi.y) if center_xy else 0.0
        cz = lo.z if ground_z else 0.0
        shift = Matrix.Translation(Vector((-cx, -cy, -cz)))
    else:
        shift = Matrix.Identity(4)

    smat = Matrix.Diagonal((sx, sy, sz, 1.0))
    rmat = Euler((math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), "XYZ").to_matrix().to_4x4()
    obj = bpy.data.objects.new(name or mesh.name, mesh)
    obj.matrix_world = Matrix.Translation(Vector(loc)) @ rmat @ smat @ shift
    col.objects.link(obj)
    return obj


class WyvernLoader:
    GEAR_FILES = (
        "part_gear_main_l.glb",
        "part_gear_main_r.glb",
        "part_gear_nose.glb",
        "part_gear_nose_foot.glb",
        "part_gear_nose_brace.glb",
    )

    def __init__(self, accent_tint: tuple[float, float, float] = (0.16, 0.38, 0.62)) -> None:
        self.accent_tint = accent_tint
        self.hull_parts: list[tuple[bpy.types.Mesh, Matrix]] = []
        self.gear_parts: list[tuple[bpy.types.Mesh, Matrix]] = []
        self.shift_grounded = Matrix.Identity(4)
        self.shift_flight = Matrix.Identity(4)
        self._loaded = False

    def _remap_mat(self, mname: str) -> bpy.types.Material:
        ml = mname.lower()
        if "glass" in ml:
            nm = pbr.get_glass_material("Cor4_WyvGlass", tint=(0.12, 0.24, 0.36), roughness=0.04, ior=1.52)
        elif "engine" in ml or "glow" in ml:
            nm = pbr.get_emissive_material("Cor4_WyvEngine", (0.16, 0.90, 1.00), strength=24.0)
        elif "light_red" in ml:
            nm = pbr.get_emissive_material("Cor4_WyvRed", (1.00, 0.16, 0.08), strength=14.0)
        elif "light_green" in ml:
            nm = pbr.get_emissive_material("Cor4_WyvGreen", (0.14, 0.96, 0.45), strength=12.0)
        elif "light" in ml or "screen" in ml or "display" in ml:
            nm = pbr.get_emissive_material("Cor4_WyvLight", (0.94, 0.96, 1.00), strength=8.0)
        elif "hazard" in ml:
            nm = pbr.get_layered_material("Cor4_WyvHazard", "painted_steel", tint=(0.94, 0.62, 0.10), climate="none", wealth=0.88, wear=0.18, metallic_override=0.18)
        elif "accent" in ml:
            nm = pbr.get_layered_material("Cor4_WyvAccent", "painted_steel", tint=self.accent_tint, climate="none", wealth=0.90, wear=0.14, metallic_override=0.45)
        elif "chrome" in ml or "piston" in ml:
            nm = pbr.get_layered_material("Cor4_WyvChrome", "brushed_titanium", tint=(0.90, 0.92, 0.96), climate="none", wealth=0.96, wear=0.06, rough_bias=-0.26, metallic_override=0.95)
        elif "hull_primary" in ml or "hull_trim" in ml:
            nm = pbr.get_layered_material("Cor4_WyvHullPri", "brushed_titanium", tint=(0.86, 0.90, 0.95), climate="none", wealth=0.92, wear=0.14, rough_bias=-0.08, metallic_override=0.58)
        elif "hull_secondary" in ml or "metal_bare" in ml or "strut" in ml or "gear" in ml:
            nm = pbr.get_layered_material("Cor4_WyvHullSec", "brushed_titanium", tint=(0.38, 0.46, 0.56), climate="none", wealth=0.88, wear=0.20, metallic_override=0.84)
        else:
            nm = pbr.get_layered_material("Cor4_WyvDarkArmor", "brushed_titanium", tint=(0.14, 0.18, 0.24), climate="none", wealth=0.84, wear=0.24, metallic_override=0.84)
        nm.use_fake_user = True
        return nm

    def _import_glb(self, path: str) -> list[tuple[bpy.types.Mesh, Matrix]]:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=path)
        new_objs = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()
        parts = []
        for o in new_objs:
            if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0:
                wm = o.matrix_world.copy()
                m = o.data
                m.use_fake_user = True
                for mi, mat in enumerate(m.materials):
                    m.materials[mi] = self._remap_mat(mat.name if mat else "")
                parts.append((m, wm))
        for o in new_objs:
            bpy.data.objects.remove(o, do_unlink=True)
        return parts

    def load(self) -> bool:
        if self._loaded:
            return len(self.hull_parts) > 0
        self._loaded = True
        ship_dir = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4")
        hull_path = os.path.join(ship_dir, "ship.glb")
        if not os.path.isfile(hull_path):
            return False
        self.hull_parts = self._import_glb(hull_path)
        self.gear_parts = []
        for gf in self.GEAR_FILES:
            gp = os.path.join(ship_dir, gf)
            if os.path.isfile(gp):
                self.gear_parts.extend(self._import_glb(gp))

        def _bounds(plist):
            lo = Vector((1e9, 1e9, 1e9))
            hi = Vector((-1e9, -1e9, -1e9))
            for m, wm in plist:
                for v in m.vertices:
                    wp = wm @ v.co
                    lo.x, hi.x = min(lo.x, wp.x), max(hi.x, wp.x)
                    lo.y, hi.y = min(lo.y, wp.y), max(hi.y, wp.y)
                    lo.z, hi.z = min(lo.z, wp.z), max(hi.z, wp.z)
            return lo, hi

        lo_g, hi_g = _bounds(self.hull_parts + self.gear_parts)
        self.shift_grounded = Matrix.Translation(Vector((-0.5 * (lo_g.x + hi_g.x), -0.5 * (lo_g.y + hi_g.y), -lo_g.z)))
        lo_f, hi_f = _bounds(self.hull_parts)
        self.shift_flight = Matrix.Translation(Vector((-0.5 * (lo_f.x + hi_f.x), -0.5 * (lo_f.y + hi_f.y), -0.5 * (lo_f.z + hi_f.z))))
        return True

    def place(
        self,
        col: bpy.types.Collection,
        loc: tuple[float, float, float],
        *,
        yaw_deg: float = 0.0,
        pitch_deg: float = 0.0,
        roll_deg: float = 0.0,
        scale: float = 1.0,
        gear_deployed: bool = True,
        label: str = "Wyvern",
    ) -> list[bpy.types.Object]:
        if not self.load():
            return []
        parts = (self.hull_parts + self.gear_parts) if gear_deployed else self.hull_parts
        shift = self.shift_grounded if gear_deployed else self.shift_flight
        base_m = (
            Matrix.Translation(Vector(loc))
            @ Euler((math.radians(pitch_deg), math.radians(roll_deg), math.radians(yaw_deg)), "XYZ").to_matrix().to_4x4()
            @ Matrix.Scale(scale, 4)
            @ shift
        )
        out = []
        for idx, (mesh, lm) in enumerate(parts):
            o = bpy.data.objects.new(f"{label}_{idx}", mesh)
            o.matrix_world = base_m @ lm
            col.objects.link(o)
            out.append(o)
        return out


# ---------------------------------------------------------------------------
# Architectural Detail Helpers (Zero Bare Slabs, Crisp Signage, Sky-Traffic!)
# ---------------------------------------------------------------------------
def make_signage_material(
    name: str,
    crop_key: str,
    emissive_strength: float = 4.5,
    tint: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Metallic"].default_value = 0.12

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(SIGNAGE_ATLAS_PATH, check_existing=True)

    uv = nt.nodes.new("ShaderNodeTexCoord")
    u0, v0, u1, v1 = SIGNAGE_UV_CROPS[crop_key]
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Location"].default_value = (u0, v0, 0.0)
    mapping.inputs["Scale"].default_value = (u1 - u0, v1 - v0, 1.0)
    nt.links.new(uv.outputs["UV"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    mix.inputs["B"].default_value = (*tint, 1.0)
    nt.links.new(tex.outputs["Color"], mix.inputs["A"])

    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = float(emissive_strength)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_ui_screen_material(name: str, grid_key: str, emissive_strength: float = 3.8) -> bpy.types.Material:
    col_i, row_i = UI_UV_GRID[grid_key]
    u0 = col_i * 0.25 + 0.008
    v0 = 1.0 - (row_i + 1) * 0.25 + 0.008
    du = 0.25 - 0.016
    dv = 0.25 - 0.016

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.10
    bsdf.inputs["Metallic"].default_value = 0.15

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(UI_SCREENS_ATLAS_PATH, check_existing=True)
    uv = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (u0, v0, 0.0)
    mp.inputs["Scale"].default_value = (du, dv, 1.0)
    nt.links.new(uv.outputs["UV"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = float(emissive_strength)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def add_framed_sign(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    rot_deg: tuple[float, float, float],
    width: float,
    height: float,
    crop_key: str,
    frame_mat: bpy.types.Material,
    *,
    is_ui: bool = False,
    emissive_strength: float = 4.2,
    tint: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> bpy.types.Object:
    sign_mat = (
        make_ui_screen_material(f"UI_{name}_{crop_key}", crop_key, emissive_strength=emissive_strength)
        if is_ui
        else make_signage_material(f"Sign_{name}_{crop_key}", crop_key, emissive_strength=emissive_strength, tint=tint)
    )
    bm = bmesh.new()
    ret = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(width + 0.34, 0.30, height + 0.30), verts=ret["verts"])
    for f in set(f for v in ret["verts"] for f in v.link_faces):
        f.material_index = 0

    uv_layer = bm.loops.layers.uv.verify()
    hw, hh = width * 0.5, height * 0.5
    yf = -0.17
    v0 = bm.verts.new((-hw, yf, -hh))
    v1 = bm.verts.new((hw, yf, -hh))
    v2 = bm.verts.new((hw, yf, hh))
    v3 = bm.verts.new((-hw, yf, hh))
    face = bm.faces.new((v0, v1, v2, v3))
    face.material_index = 1
    for loop, uvc in zip(face.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uvc

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(frame_mat)
    mesh.materials.append(sign_mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    col.objects.link(obj)
    return obj


def add_grooved_deck(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    size: tuple[float, float, float],
    mat: bpy.types.Material,
    seam_mat: bpy.types.Material | None = None,
    tile_m: float = 8.0,
) -> bpy.types.Object:
    sx, sy, sz = size
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    top_edges = [e for e in bm.edges if all(v.co.z > 0.0 for v in e.verts)]
    if top_edges:
        bmesh.ops.bevel(bm, geom=top_edges, offset=min(0.24, sz * 0.20), segments=2, affect="EDGES")

    if seam_mat and tile_m > 0.5:
        nx = max(1, min(32, int(sx // tile_m)))
        ny = max(1, min(32, int(sy // tile_m)))
        hz = sz * 0.5
        for ix in range(-nx // 2 + 1, nx // 2):
            x = ix * tile_m
            if abs(x) < sx * 0.48:
                r = bmesh.ops.create_cube(bm, size=1.0)
                bmesh.ops.scale(bm, vec=(0.12, sy * 0.98, 0.03), verts=r["verts"])
                bmesh.ops.translate(bm, vec=(x, 0.0, hz + 0.008), verts=r["verts"])
                for f in set(f for v in r["verts"] for f in v.link_faces):
                    f.material_index = 1
        for iy in range(-ny // 2 + 1, ny // 2):
            y = iy * tile_m
            if abs(y) < sy * 0.48:
                r = bmesh.ops.create_cube(bm, size=1.0)
                bmesh.ops.scale(bm, vec=(sx * 0.98, 0.12, 0.03), verts=r["verts"])
                bmesh.ops.translate(bm, vec=(0.0, y, hz + 0.008), verts=r["verts"])
                for f in set(f for v in r["verts"] for f in v.link_faces):
                    f.material_index = 1

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    if seam_mat:
        mesh.materials.append(seam_mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (loc[0], loc[1], loc[2] - sz * 0.5)
    col.objects.link(obj)
    return obj


def add_ceremonial_stairs(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    rot_z_deg: float,
    width_x: float,
    run_y: float,
    rise_z: float,
    steps: int,
    step_mat: bpy.types.Material,
    trim_mat: bpy.types.Material,
    glow_mat: bpy.types.Material,
) -> bpy.types.Object:
    bm = bmesh.new()
    dy = run_y / max(1, steps)
    dz = rise_z / max(1, steps)
    for i in range(steps):
        sh = (i + 1) * dz
        cy = -run_y * 0.5 + (i + 0.5) * dy
        ret = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(width_x, dy * 1.04, sh), verts=ret["verts"])
        bmesh.ops.translate(bm, vec=(0.0, cy, sh * 0.5), verts=ret["verts"])
        for f in set(f for v in ret["verts"] for f in v.link_faces):
            f.material_index = 0
        if i % 2 == 0:
            rg = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(width_x * 0.95, 0.06, 0.04), verts=rg["verts"])
            bmesh.ops.translate(bm, vec=(0.0, cy - dy * 0.50, sh - 0.04), verts=rg["verts"])
            for f in set(f for v in rg["verts"] for f in v.link_faces):
                f.material_index = 2

    slope_len = math.hypot(run_y, rise_z)
    slope_pitch = math.atan2(rise_z, run_y)
    for sx in (-width_x * 0.5 - 0.35, -width_x * 0.18, +width_x * 0.18, +width_x * 0.5 + 0.35):
        rw = 0.65 if abs(sx) > width_x * 0.4 else 0.26
        rc = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(rw, slope_len + 0.4, 1.10), verts=rc["verts"])
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Euler((slope_pitch, 0.0, 0.0), "XYZ").to_matrix(), verts=rc["verts"])
        bmesh.ops.translate(bm, vec=(sx, 0.0, rise_z * 0.5 + 0.40), verts=rc["verts"])
        for f in set(f for v in rc["verts"] for f in v.link_faces):
            f.material_index = 1

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(step_mat)
    mesh.materials.append(trim_mat)
    mesh.materials.append(glow_mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    col.objects.link(obj)
    return obj


def add_sculpted_airspeeder_stream(
    col: bpy.types.Collection,
    name: str,
    pts: list[tuple[float, float, float, float]],  # (x, y, z, yaw_deg)
    hull_mat: bpy.types.Material,
    head_mat: bpy.types.Material,
    tail_mat: bpy.types.Material,
    scale: float = 1.0,
) -> bpy.types.Object:
    """Sleek streamlined Coruscant sky-traffic ribbons (slim aerodynamic wedge craft + delicate
    luminous forward headlamp & elongated crimson/amber ion contrail streaks — NEVER black boxes!)."""
    bm = bmesh.new()

    def _add_speeder(px, py, pz, yaw_d):
        rm = Euler((0.0, 0.0, math.radians(yaw_d)), "XYZ").to_matrix()
        parts = [
            ((0.0, 0.0, 0.0), (1.35 * scale, 5.2 * scale, 0.42 * scale), 0),
            ((0.0, 0.4 * scale, 0.28 * scale), (0.85 * scale, 2.2 * scale, 0.24 * scale), 0),
            ((-0.95 * scale, -0.5 * scale, 0.0), (0.65 * scale, 2.6 * scale, 0.14 * scale), 0),
            ((+0.95 * scale, -0.5 * scale, 0.0), (0.65 * scale, 2.6 * scale, 0.14 * scale), 0),
            # Bright narrow leading-edge headlight streak & sleek elongated rear ion tail streak!
            ((0.0, +2.85 * scale, 0.02 * scale), (1.15 * scale, 0.65 * scale, 0.16 * scale), 1),
            ((0.0, -5.80 * scale, 0.04 * scale), (0.48 * scale, 6.20 * scale, 0.14 * scale), 2),
        ]
        for lpos, lsz, mi in parts:
            r = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=lsz, verts=r["verts"])
            bmesh.ops.translate(bm, vec=lpos, verts=r["verts"])
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rm, verts=r["verts"])
            bmesh.ops.translate(bm, vec=(px, py, pz), verts=r["verts"])
            for f in set(f for v in r["verts"] for f in v.link_faces):
                f.material_index = mi

    for px, py, pz, yd in pts:
        _add_speeder(px, py, pz, yd)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(hull_mat)
    mesh.materials.append(head_mat)
    mesh.materials.append(tail_mat)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def add_commuter_maglev_train(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    rot_z_deg: float,
    hull_mat: bpy.types.Material,
    trim_mat: bpy.types.Material,
    win_mat: bpy.types.Material,
    head_mat: bpy.types.Material,
    n_cars: int = 4,
) -> bpy.types.Object:
    """Sleek articulated Coruscant elevated commuter maglev train."""
    bm = bmesh.new()

    def _box(p, s, mi):
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=s, verts=r["verts"])
        bmesh.ops.translate(bm, vec=p, verts=r["verts"])
        for f in set(f for v in r["verts"] for f in v.link_faces):
            f.material_index = mi

    car_len = 13.5
    total_len = n_cars * (car_len + 0.9)
    for i in range(n_cars):
        cx = -total_len * 0.5 + (i + 0.5) * (car_len + 0.9)
        _box((cx, 0.0, 1.8), (car_len, 3.2, 3.0), 0)
        _box((cx, 0.0, 0.35), (car_len * 0.92, 2.8, 0.65), 1)
        _box((cx, 0.0, 3.35), (car_len * 0.88, 2.4, 0.38), 1)
        # Continuous illuminated passenger window ribbon along both flanks!
        _box((cx, -1.62, 2.05), (car_len * 0.88, 0.08, 1.15), 2)
        _box((cx, +1.62, 2.05), (car_len * 0.88, 0.08, 1.15), 2)
        if i < n_cars - 1:
            _box((cx + (car_len + 0.9) * 0.5, 0.0, 1.75), (1.1, 2.4, 2.4), 1)
    # Tapered front & rear noses + glowing headlights
    for sgn in (-1.0, 1.0):
        nx = sgn * (total_len * 0.5 + 1.4)
        _box((nx, 0.0, 1.55), (2.8, 2.6, 2.2), 0)
        _box((nx + sgn * 1.42, 0.0, 1.35), (0.14, 2.2, 0.34), 3)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in (hull_mat, trim_mat, win_mat, head_mat):
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    col.objects.link(obj)
    return obj


def add_heavy_freight_barge(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    rot_deg: tuple[float, float, float],
    hull_mat: bpy.types.Material,
    container_mat: bpy.types.Material,
    glow_amber_mat: bpy.types.Material,
    glow_cyan_mat: bpy.types.Material,
    scale: float = 1.0,
) -> bpy.types.Object:
    """Bulky industrial Coruscant bulk-ore / cargo sky-barge with stacked pods & repulsor thrusters."""
    bm = bmesh.new()

    def _box(p, s, mi):
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=s, verts=r["verts"])
        bmesh.ops.translate(bm, vec=p, verts=r["verts"])
        for f in set(f for v in r["verts"] for f in v.link_faces):
            f.material_index = mi

    _box((0.0, 0.0, 0.0), (11.5, 28.0, 4.2), 0)
    _box((0.0, -11.5, 3.6), (8.6, 5.2, 3.4), 0)      # rear bridge superstructure
    _box((0.0, -8.8, 4.2), (6.4, 0.25, 1.0), 2)       # warm glowing cockpit visor
    # 6 clamped intermodal cargo pods in forward hold
    for ix in (-2.9, +2.9):
        for iy in (-3.2, +3.6, +10.2):
            _box((ix, iy, 3.6), (4.6, 5.6, 3.8), 1)
    # 4 corner repulsor engine pods + glowing amber/cyan thrusters
    for sx in (-6.4, +6.4):
        for sy in (-10.0, +10.0):
            _box((sx, sy, -0.4), (2.2, 5.4, 2.8), 0)
            _box((sx, sy - 2.75, -0.4), (1.4, 0.22, 1.6), 3)
            _box((sx, sy, -1.85), (1.6, 3.6, 0.16), 2)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in (hull_mat, container_mat, glow_amber_mat, glow_cyan_mat):
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    obj.scale = (scale, scale, scale)
    col.objects.link(obj)
    return obj


def add_open_illuminated_hangar_bay(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    rot_z_deg: float,
    armor_mat: bpy.types.Material,
    steel_mat: bpy.types.Material,
    deck_mat: bpy.types.Material,
    warm_glow_mat: bpy.types.Material,
    cyan_glow_mat: bpy.types.Material,
    width_x: float = 34.0,
    depth_y: float = 40.0,
    height_z: float = 19.0,
) -> bpy.types.Object:
    """Deep, vaulted open starport hangar bay with armored chamfered portal brow,
    exposed interior truss ribs, warm recessed ceiling bay lights & lit rear bulkhead!"""
    bm = bmesh.new()

    def _box(p, s, mi):
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=s, verts=r["verts"])
        bmesh.ops.translate(bm, vec=p, verts=r["verts"])
        for f in set(f for v in r["verts"] for f in v.link_faces):
            f.material_index = mi

    hw, hd = width_x * 0.5, depth_y * 0.5
    # Floor, rear bulkhead, side walls, heavy armored cantilevered roof hood
    _box((0.0, 0.0, -0.4), (width_x + 4.0, depth_y + 4.0, 0.8), 2)
    _box((0.0, hd - 1.2, height_z * 0.5), (width_x + 2.0, 2.4, height_z), 0)
    for sx in (-1.0, 1.0):
        _box((sx * (hw + 1.6), 0.0, height_z * 0.5), (3.2, depth_y, height_z + 2.0), 0)
        # Battered exterior flank buttress ribs
        for ry in (-14.0, -4.0, +6.0, +16.0):
            _box((sx * (hw + 3.4), ry, height_z * 0.42), (1.8, 2.2, height_z * 0.84), 1)
        # Rich INTERIOR steel vertical column ribs, mid-deck service catwalk, armored wall bay panels & amber coves (ZERO bare interior side wall!)
        for ry in (-13.5, -6.5, +0.5, +7.5, +14.0):
            _box((sx * (hw - 0.55), ry, height_z * 0.50), (1.15, 1.10, height_z - 1.0), 1)
        _box((sx * (hw - 0.90), 0.0, height_z * 0.48), (1.80, depth_y - 3.0, 0.85), 1)  # upper interior maintenance gallery catwalk
        _box((sx * (hw - 1.68), 0.0, height_z * 0.55), (0.14, depth_y - 3.4, 1.10), 1)  # safety handrail
        _box((sx * (hw - 0.30), 0.0, height_z * 0.22), (0.60, depth_y - 4.0, height_z * 0.36), 1)  # dark armored lower bay bulkhead dado
        _box((sx * (hw - 0.48), 0.0, height_z * 0.43), (0.20, depth_y - 5.0, 0.24), 4)  # cyan gallery edge light
        _box((sx * (hw - 0.48), 0.0, height_z * 0.72), (0.20, depth_y - 5.0, 0.40), 3)  # warm bay wall wash light
    # Thick armored overhanging portal brow & roof parapet
    _box((0.0, -1.5, height_z + 1.6), (width_x + 6.4, depth_y + 5.0, 3.4), 0)
    _box((0.0, -hd - 2.0, height_z - 0.6), (width_x + 4.0, 2.6, 2.4), 1)
    # Interior structural gantry ribs + bright warm overhead hangar bay light banks!
    for ry in (-12.0, -4.0, +4.0, +12.0):
        _box((0.0, ry, height_z - 0.8), (width_x - 0.8, 0.9, 1.1), 1)
        _box((-width_x * 0.24, ry, height_z - 1.45), (7.5, 1.1, 0.20), 3)
        _box((+width_x * 0.24, ry, height_z - 1.45), (7.5, 1.1, 0.20), 3)
    # Rich recessed steel rear-bulkhead blast doors, vertical stiffening ribs, catwalk gallery & bay lights (ZERO bare wall!)
    for rx in (-14.0, -7.0, 0.0, +7.0, +14.0):
        _box((rx, hd - 2.6, height_z * 0.5), (1.1, 1.2, height_z - 1.2), 1)
    _box((0.0, hd - 2.8, height_z * 0.44), (width_x - 2.0, 1.6, 0.9), 1)  # mid-height service catwalk gallery
    _box((0.0, hd - 2.4, height_z * 0.21), (12.0, 0.6, height_z * 0.40), 1)  # central armored cargo blast door
    _box((-10.5, hd - 2.4, height_z * 0.21), (5.2, 0.5, height_z * 0.36), 1)
    _box((+10.5, hd - 2.4, height_z * 0.21), (5.2, 0.5, height_z * 0.36), 1)
    _box((0.0, hd - 2.55, height_z * 0.68), (width_x * 0.78, 0.22, 1.2), 3)
    _box((0.0, hd - 2.55, height_z * 0.48), (width_x * 0.84, 0.18, 0.35), 4)
    # Interior cyan mag-lock threshold!
    _box((0.0, -hd + 0.5, 0.04), (width_x * 0.86, 0.45, 0.08), 4)
    for sx in (-hw + 0.25, +hw - 0.25):
        _box((sx, -hd + 0.4, height_z * 0.48), (0.28, 0.36, height_z * 0.84), 4)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in (armor_mat, steel_mat, deck_mat, warm_glow_mat, cyan_glow_mat):
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    col.objects.link(obj)
    return obj


def add_orbital_tether_spine(
    col: bpy.types.Collection,
    name: str,
    xy: tuple[float, float],
    z_base: float,
    z_top: float,
    orb_cache: dict[str, bpy.types.Mesh],
    steel_mat: bpy.types.Material,
    armor_mat: bpy.types.Material,
    cyan_mat: bpy.types.Material,
    amber_mat: bpy.types.Material,
) -> None:
    """Colossal Orbital Tether Space-Elevator Anchor & Multi-Kilometer Ribbed Carbon-Titanium Spine
    punching straight up through upper Coruscant clouds!"""
    cx, cy = xy
    # Anchor base & transfer rings from real `orbital_v3_kit` modules!
    if "orb3_capital_drydock_cradle_110m" in orb_cache:
        stamp_mesh(col, orb_cache["orb3_capital_drydock_cradle_110m"], (cx, cy, z_base), scale=1.45, ground_z=True, name=f"{name}_BaseCradle")
    if "orb3_axial_command_core_120m" in orb_cache:
        for idx, zh in enumerate((z_base + 70.0, z_base + 260.0, z_base + 520.0)):
            stamp_mesh(col, orb_cache["orb3_axial_command_core_120m"], (cx, cy, zh), rot_deg=(0, 0, idx * 45.0), scale=1.35, ground_z=True, name=f"{name}_Core_{idx}")
    if "orb3_radial_spoke_truss_140m" in orb_cache:
        for idx, zh in enumerate((z_base + 185.0, z_base + 420.0, z_base + 760.0)):
            stamp_mesh(col, orb_cache["orb3_radial_spoke_truss_140m"], (cx, cy, zh), rot_deg=(0, 0, idx * 30.0), scale=1.10, ground_z=False, name=f"{name}_Ring_{idx}")
    if "orb3_cantilever_docking_arm_80m" in orb_cache:
        for ang in (0.0, 90.0, 180.0, 270.0):
            stamp_mesh(col, orb_cache["orb3_cantilever_docking_arm_80m"], (cx, cy, z_base + 310.0), rot_deg=(0, 0, ang), scale=1.05, ground_z=False, name=f"{name}_Arm_{int(ang)}")

    # Continuous ribbed hexagonal electromagnetic climber spine rising cleanly to z_top (~2,500 m!)
    bm = bmesh.new()
    span = z_top - z_base
    zc = 0.5 * (z_base + z_top)

    def _cyl(p, r, h, mi, segs=12):
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=h)
        bmesh.ops.translate(bm, vec=p, verts=ret["verts"])
        for f in set(f for v in ret["verts"] for f in v.link_faces):
            f.material_index = mi

    def _box(p, s, mi):
        ret = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=s, verts=ret["verts"])
        bmesh.ops.translate(bm, vec=p, verts=ret["verts"])
        for f in set(f for v in ret["verts"] for f in v.link_faces):
            f.material_index = mi

    # Central core column + 6 outer carbon-titanium tension ribs + glowing cyan mag-climber rails
    _cyl((0.0, 0.0, zc), 12.0, span, 0, segs=12)
    for k in range(6):
        ang = k * math.pi / 3.0
        rx, ry = math.cos(ang) * 18.5, math.sin(ang) * 18.5
        _cyl((rx, ry, zc), 3.2, span, 1, segs=8)
        gx, gy = math.cos(ang) * 14.5, math.sin(ang) * 14.5
        _box((gx, gy, zc), (1.4, 1.4, span), 2)
    # Horizontal structural tension collar stations every 95 m up the entire tether!
    z_cur = z_base + 120.0
    while z_cur < z_top:
        _cyl((0.0, 0.0, z_cur), 26.0, 8.5, 1, segs=12)
        _cyl((0.0, 0.0, z_cur), 27.2, 2.2, 2 if int(z_cur) % 190 < 95 else 3, segs=12)
        z_cur += 95.0

    mesh = bpy.data.meshes.new(f"{name}_Spine")
    bm.to_mesh(mesh)
    bm.free()
    for m in (steel_mat, armor_mat, cyan_mat, amber_mat):
        mesh.materials.append(m)
    obj = bpy.data.objects.new(f"{name}_Spine", mesh)
    obj.location = (cx, cy, 0.0)
    col.objects.link(obj)


def add_coruscant_horizon_crust(
    col: bpy.types.Collection,
    name: str,
    z_level: float,
    span_m: float = 16000.0,
) -> bpy.types.Object:
    """Continuous planetary megacity crust plane textured with our Phase 4 4K Coruscant
    albedo/emission/height maps so far-field city horizons NEVER drop into empty void!"""
    mat = bpy.data.materials.new(f"Cor4Crust_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.45
    bsdf.inputs["Roughness"].default_value = 0.48
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (14.0, 14.0, 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    alb_p = os.path.join(MAPS_DIR, "coruscant_albedo_4k.png")
    em_p = os.path.join(MAPS_DIR, "coruscant_emission_4k.png")
    if os.path.isfile(alb_p):
        t_alb = nt.nodes.new("ShaderNodeTexImage")
        t_alb.image = bpy.data.images.load(alb_p, check_existing=True)
        nt.links.new(mp.outputs["Vector"], t_alb.inputs["Vector"])
        nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.14, 0.16, 0.20, 1.0)
    if os.path.isfile(em_p) and "Emission Color" in bsdf.inputs:
        t_em = nt.nodes.new("ShaderNodeTexImage")
        t_em.image = bpy.data.images.load(em_p, check_existing=True)
        nt.links.new(mp.outputs["Vector"], t_em.inputs["Vector"])
        nt.links.new(t_em.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 0.65

    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=2, y_segments=2, size=span_m * 0.5)
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for loop in f.loops:
            loop[uv_layer].uv = ((loop.vert.co.x / span_m) + 0.5, (loop.vert.co.y / span_m) + 0.5)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (0.0, 0.0, z_level)
    col.objects.link(obj)
    return obj


# ===========================================================================
# SHOT 1: IMPERIAL SENATE GRAND PLAZA & DIPLOMATIC CORE
# ===========================================================================
def render_shot_1_senate_plaza(samples: int, width: int, height: int) -> dict[str, Any]:
    t0 = time.time()
    col = reset_scene()
    sc = bpy.context.scene
    setup_coruscant_sky(sc, mode="golden_senate")

    mc6_mats = build_coruscant_mc6_materials(warm_luxury=True, twilight=False)
    mer_mats = build_coruscant_mer_materials(mc6_mats, water_pools=True)
    urb_mats = build_coruscant_urb_materials(style="luxury", twilight=False)
    gw_mats = build_coruscant_gw_materials(style="luxury")

    # Build real in-memory multi-slot meshes across kits!
    mc6_cache = build_mc6_subset(mc6_mats, [
        "mc6_aspire_loop_arch_420m", "mc6_corporate_ziggurat_440m", "mc6_airfoil_blade_310m",
        "mc6_cornice_pilaster_tower_175m", "mc6_cornice_pilaster_slim_145m", "mc6_bevel_hood_monolith_130m",
        "mc6_curved_louver_wing_92m", "mc6_hooded_slate_slab_155m", "mc6_arcology_biodome_96m",
        "mc6_double_wide_civic_plaza_hall_72m", "mc6_elevated_maglev_viaduct_64m",
    ])
    urb_cache = build_urb_subset(urb_mats, [
        "urb_grand_civic_stairs_16m", "urb_shopfront_arcade_24m", "urb_commercial_galleria_48m",
        "urb_pedestrian_skywalk_24m", "urb_city_block_plinth_48m",
    ], add_shop_variants=True)
    gw_cache = build_gw_subset(gw_mats, [
        "gw_plaza_courtyard_tile_16m", "gw_retaining_embankment_wall_16m", "gw_access_ramp_12m",
    ])
    mac_cache = build_macro_subset([
        "mac_cascading_terrace_podium_16m", "mac_monumental_arch_portal_20m",
        "mac_crown_swept_sail_28m", "mac_civic_spire_needle_36m",
    ], theme="megacity_vesper")
    mkl_cache = build_micro_subset("mkl", [
        "mkl_holo_directory_kiosk", "mkl_hologram_ad_pylon_6m", "mkl_parking_stanchion_bollard",
    ], theme="megacity_vesper", wealth=0.96, wear=0.10)
    mkf_cache = build_micro_subset("mkf", [
        "mkf_glass_balustrade_4m", "mkf_street_lamp_arch_4m", "mkf_civic_planter_bench_4m",
    ], theme="megacity_vesper", wealth=0.96, wear=0.10)
    st2_mats = st2.build_starport_town_v2_materials(theme="frontier_civic")
    st2_cache = build_st2_subset(st2_mats, ["st2_civic_plaza_monument_16m"])

    # Hero Landmarks (Concord Capitol & Twin Asymmetric 540m Spires!)
    cap_obj = mlk.build_concord_capitol_140m(mer_mats)
    cap_mesh = cap_obj.data
    cap_mesh.use_fake_user = True
    bpy.data.objects.remove(cap_obj, do_unlink=True)

    spire_obj = mlk.build_concord_spire_540m(mer_mats)
    spire_mesh = spire_obj.data
    spire_mesh.use_fake_user = True
    bpy.data.objects.remove(spire_obj, do_unlink=True)

    # 1. Massive Open Stepped Monumental Ceremonial Plaza (HUGE breathing room — ZERO cramped clutter!)
    add_coruscant_horizon_crust(col, "SenateCrust", z_level=-220.0, span_m=16000.0)
    # Lower Ceremonial Esplanade (Z = 0.0, 260m wide x 240m deep)
    add_grooved_deck(col, "SenateEsplanadeLower", (0.0, -115.0, 0.0), (280.0, 240.0, 14.0), mc6_mats["mc6_concrete_light"], mc6_mats["mc6_brushed_champagne"], tile_m=12.0)
    # Dark honed terrazzo axial ceremonial carpet down the center + champagne gold trim inlays!
    add_grooved_deck(col, "SenateAxialCarpet", (0.0, -104.0, 0.08), (24.0, 148.0, 0.16), mc6_mats["mc6_dark_terrazzo"], mc6_mats["mc6_brushed_champagne"], tile_m=8.0)

    # TRUE HOLLOW Mirror Reflecting Water Basins flanking the axial carpet (4 curbs around mirror water!)
    water_mat = pbr.get_glass_material("SenateWaterMirror", tint=(0.04, 0.14, 0.24), roughness=0.012, ior=1.333)
    for sx in (-29.0, +29.0):
        # Dark slate basin bed + crystal mirror water surface at Z = +0.26 m
        add_grooved_deck(col, f"ReflectPoolBed_{int(sx)}", (sx, -94.0, 0.06), (17.0, 82.0, 0.12), mc6_mats["mc6_dark_terrazzo"])
        add_grooved_deck(col, f"ReflectPoolWater_{int(sx)}", (sx, -94.0, 0.26), (16.4, 81.2, 0.08), water_mat)
        # 4 sleek pearl-and-champagne coping curbs framing the open water!
        add_grooved_deck(col, f"PoolCurbL_{int(sx)}", (sx - 8.6, -94.0, 0.36), (1.0, 83.2, 0.36), mc6_mats["mc6_pearl_trim"])
        add_grooved_deck(col, f"PoolCurbR_{int(sx)}", (sx + 8.6, -94.0, 0.36), (1.0, 83.2, 0.36), mc6_mats["mc6_pearl_trim"])
        add_grooved_deck(col, f"PoolCurbN_{int(sx)}", (sx, -53.0, 0.36), (18.2, 1.0, 0.36), mc6_mats["mc6_pearl_trim"])
        add_grooved_deck(col, f"PoolCurbS_{int(sx)}", (sx, -135.0, 0.36), (18.2, 1.0, 0.36), mc6_mats["mc6_pearl_trim"])

    # Precast architectural courtyard plaza tiles framing immediate foreground
    for ix in (-64, -48, -32, -16, 0, 16, 32, 48, 64):
        for iy in (-156, -140):
            stamp_mesh(col, gw_cache["gw_plaza_courtyard_tile_16m"], (float(ix), float(iy), 0.02), ground_z=False, center_xy=False, name=f"PlazaTile_{ix}_{iy}")

    # Upper Senate Forecourt Terrace (Z = +8.0 m, Y = -16..+260 m)
    add_grooved_deck(col, "SenateUpperTerrace", (0.0, 128.0, 8.0), (380.0, 290.0, 22.0), mc6_mats["mc6_concrete_light"], mc6_mats["mc6_brushed_champagne"], tile_m=16.0)
    for rx in range(-128, 129, 16):
        if abs(rx) <= 46:
            continue
        stamp_mesh(col, gw_cache["gw_retaining_embankment_wall_16m"], (float(rx), -20.0, 8.0), rot_deg=(0, 0, 0), ground_z=False, center_xy=False, name=f"SenRetain_{rx}")

    # Central Monumental Ceremonial Grand Staircase + Flanking `urb_grand_civic_stairs_16m` (with ramps!)
    add_ceremonial_stairs(
        col, "SenateGrandCentralStairs", (0.0, -26.0, 0.0), 0.0,
        width_x=38.0, run_y=20.0, rise_z=8.0, steps=28,
        step_mat=mc6_mats["mc6_pearl_trim"], trim_mat=mc6_mats["mc6_brushed_champagne"], glow_mat=mc6_mats["mc6_emi_gold"],
    )
    stamp_mesh(col, urb_cache["urb_grand_civic_stairs_16m"], (-38.0, -26.0, 0.0), rot_deg=(0, 0, 0), ground_z=False, center_xy=False, name="SenCivicStair_L")
    stamp_mesh(col, urb_cache["urb_grand_civic_stairs_16m"], (+38.0, -26.0, 0.0), rot_deg=(0, 0, 0), scale=(-1.0, 1.0, 1.0), ground_z=False, center_xy=False, name="SenCivicStair_R")

    # 2. Hero Centerpiece: The Galactic Senate Hall / Concord Capitol (Front faces -Y down the Grand Plaza!)
    stamp_mesh(col, cap_mesh, (0.0, 98.0, 8.0), rot_deg=(0, 0, 0), scale=1.34, ground_z=False, center_xy=False, name="GalacticSenateCapitol")

    # 3. Flanking Diplomatic Colonnaded Pavilions & Shopfront Arcades (PROPERLY FACING INWARD INTO PLAZA!)
    for side in (-1.0, 1.0):
        # +90 on Left (-X) faces +X into plaza; -90 on Right (+X) faces -X into plaza!
        inward_yaw = 90.0 if side < 0 else -90.0
        stamp_mesh(col, urb_cache["urb_shopfront_arcade_24m" if side < 0 else "urb_shopfront_arcade_24m__v1"], (side * 66.0, -112.0, 0.0), rot_deg=(0, 0, inward_yaw), ground_z=False, center_xy=False, name=f"DipArcadeA_{int(side)}")
        stamp_mesh(col, urb_cache["urb_shopfront_arcade_24m__v2" if side < 0 else "urb_shopfront_arcade_24m"], (side * 66.0, -76.0, 0.0), rot_deg=(0, 0, inward_yaw), ground_z=False, center_xy=False, name=f"DipArcadeB_{int(side)}")
        stamp_mesh(col, urb_cache["urb_commercial_galleria_48m"], (side * 96.0, -96.0, 0.0), rot_deg=(0, 0, inward_yaw), ground_z=False, center_xy=False, name=f"DipGalleria_{int(side)}")
        stamp_mesh(col, mac_cache["mac_monumental_arch_portal_20m"], (side * 76.0, -42.0, 0.0), rot_deg=(0, 0, inward_yaw), scale=1.28, ground_z=True, name=f"DipArch_{int(side)}")

        # Midground flank towers set WIDER (X = +-148 m) so plaza feels genuinely monumental & never cramped!
        stamp_mesh(col, mc6_cache["mc6_curved_louver_wing_92m"], (side * 148.0, -40.0, 0.0), rot_deg=(0, 0, 14.0 * side), scale=1.18, ground_z=True, name=f"SenFlankLow_{int(side)}")
        stamp_mesh(col, mc6_cache["mc6_cornice_pilaster_slim_145m"], (side * 158.0, 62.0, 8.0), rot_deg=(0, 0, -10.0 * side), scale=1.15, ground_z=True, name=f"SenFlankMid_{int(side)}")

        # Diplomatic honor lamps, kiosks, plaza monuments & sleek balustrades
        for ly in (-134.0, -104.0, -74.0, -48.0):
            stamp_mesh(col, mkf_cache["mkf_street_lamp_arch_4m"], (side * 15.0, ly, 0.08), rot_deg=(0, 0, 0.0 if side < 0 else 180.0), scale=1.42, ground_z=True, name=f"SenLamp_{int(side)}_{int(ly)}")
        stamp_mesh(col, st2_cache["st2_civic_plaza_monument_16m"], (side * 49.0, -56.0, 0.0), rot_deg=(0, 0, 0.0), scale=0.88, ground_z=True, name=f"SenMon_{int(side)}")
        stamp_mesh(col, mkl_cache["mkl_holo_directory_kiosk"], (side * 17.5, -128.0, 0.08), rot_deg=(0, 0, 22.0 * side), scale=1.18, ground_z=True, name=f"SenKiosk_{int(side)}")
        for gx in range(52, 118, 4):
            stamp_mesh(col, mkf_cache["mkf_glass_balustrade_4m"], (side * float(gx), -18.2, 8.0), rot_deg=(0, 0, 0.0), ground_z=True, name=f"SenRail_{int(side)}_{gx}")

    # 4. Soaring Twin 540m Spire Silhouettes (FULL CROWNS FRAMED CLEANLY!) & Multi-Kilometer Skyline!
    stamp_mesh(col, spire_mesh, (-225.0, 460.0, -25.0), rot_deg=(0, 0, 18.0), scale=0.96, ground_z=False, center_xy=False, name="SenateSpire_Left")
    stamp_mesh(col, spire_mesh, (+235.0, 420.0, -25.0), rot_deg=(0, 0, -34.0), scale=0.90, ground_z=False, center_xy=False, name="SenateSpire_Right")
    stamp_mesh(col, mc6_cache["mc6_aspire_loop_arch_420m"], (-340.0, 285.0, -45.0), rot_deg=(0, 0, 22.0), scale=1.08, ground_z=True, name="SenLoop_L")
    stamp_mesh(col, mc6_cache["mc6_corporate_ziggurat_440m"], (+345.0, 295.0, -45.0), rot_deg=(0, 0, -16.0), scale=1.06, ground_z=True, name="SenZig_R")
    stamp_mesh(col, mc6_cache["mc6_airfoil_blade_310m"], (-115.0, 470.0, -35.0), rot_deg=(0, 0, 8.0), scale=1.10, ground_z=True, name="SenBlade_L")
    stamp_mesh(col, mc6_cache["mc6_airfoil_blade_310m"], (+132.0, 510.0, -35.0), rot_deg=(0, 0, -24.0), scale=1.08, ground_z=True, name="SenBlade_R")
    stamp_mesh(col, mc6_cache["mc6_arcology_biodome_96m"], (-152.0, 148.0, 8.0), rot_deg=(0, 0, 0.0), scale=0.95, ground_z=True, name="SenDome_L")
    stamp_mesh(col, mc6_cache["mc6_arcology_biodome_96m"], (+155.0, 152.0, 8.0), rot_deg=(0, 0, 45.0), scale=0.95, ground_z=True, name="SenDome_R")

    # Deep multi-kilometer skyline backdrop (zero empty gaps at horizon!)
    rng = random.Random(1001)
    bg_keys = [
        "mc6_corporate_ziggurat_440m", "mc6_aspire_loop_arch_420m", "mc6_airfoil_blade_310m",
        "mc6_cornice_pilaster_tower_175m", "mc6_cornice_pilaster_slim_145m",
        "mc6_bevel_hood_monolith_130m", "mc6_hooded_slate_slab_155m",
    ]
    for bi in range(88):
        ang = rng.uniform(-1.18, 1.18)
        dist = rng.uniform(580.0, 2650.0)
        bx = math.sin(ang) * dist
        by = math.cos(ang) * dist + 140.0
        if abs(bx) < 95.0 and by < 820.0:
            continue
        bkey = bg_keys[bi % len(bg_keys)]
        bsc = rng.uniform(0.95, 1.75)
        bz = rng.uniform(-220.0, -90.0)
        stamp_mesh(col, mc6_cache[bkey], (bx, by, bz), rot_deg=(0, 0, rng.uniform(0, 360)), scale=bsc, ground_z=True, name=f"SenSkyline_{bi}")

    # 5. Diplomatic Wyvern V4.5 Escorts in Clean Open Sky + Sleek Sweeping Sky-Traffic Ribbons!
    wyv = WyvernLoader(accent_tint=(0.86, 0.68, 0.26))  # Champagne-gold Senate Guard livery!
    wyv.place(col, (-58.0, 24.0, 74.0), yaw_deg=-24.0, pitch_deg=-2.0, roll_deg=16.0, scale=1.18, gear_deployed=False, label="SenateEscort_L")
    wyv.place(col, (+74.0, 48.0, 86.0), yaw_deg=-154.0, pitch_deg=-3.0, roll_deg=-14.0, scale=1.14, gear_deployed=False, label="SenateEscort_R")

    # Clean curving horizontal sky-traffic lanes (sleek silver craft + glowing gold/crimson ion trails!)
    sp_pts = []
    for k in range(22):
        t = (k / 21.0) * 2.0 - 1.0
        sp_pts.append((t * 420.0, 310.0 + 35.0 * math.sin(t * 2.0), 148.0 + 12.0 * math.cos(t * 2.0), 90.0))
        sp_pts.append((t * 460.0, 345.0 - 25.0 * math.sin(t * 2.0), 166.0 - 10.0 * math.cos(t * 2.0), -90.0))
    add_sculpted_airspeeder_stream(
        col, "SenateSkyTraffic", sp_pts,
        mc6_mats["mc6_pearl_trim"],
        pbr.get_emissive_material("Cor4_SpHead", (1.00, 0.94, 0.78), strength=16.0),
        pbr.get_emissive_material("Cor4_SpTail", (1.00, 0.34, 0.10), strength=18.0),
        scale=1.15,
    )

    # 6. Golden-Hour Diplomatic Lighting
    add_light(col, "Sun_SenateGold", "SUN", (-1100, -720, 390), energy=5.8, color=(1.00, 0.82, 0.56), target=(0, 100, 50), angle_deg=1.1)
    add_light(col, "Sun_SkyBounce", "SUN", (950, -520, 860), energy=1.35, color=(0.56, 0.80, 1.00), target=(0, 80, 40), angle_deg=6.0)
    add_light(col, "CapitolDomeGlow", "POINT", (0.0, 98.0, 74.0), energy=460000.0, color=(1.00, 0.78, 0.40), size=16.0)
    add_light(col, "CapitolAstrolabeGlow", "POINT", (0.0, 26.0, 22.0), energy=150000.0, color=(1.00, 0.84, 0.48), size=8.0)

    configure_cycles(sc, samples=samples, width=width, height=height, exposure=0.05)
    set_camera(sc, (-30.0, -162.0, 16.5), (2.0, 76.0, 54.0), lens=21.5, clip_end=18000.0)
    out_path = os.path.join(OUT_DIR, "ecu_d1_imperial_senate_grand_plaza.jpg")
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"file": out_path, "elapsed_s": round(time.time() - t0, 2)}


# ===========================================================================
# SHOT 2: "THE WORKS" COLOSSAL HEAVY INDUSTRIAL SMELTER & REFINERY TRENCH
# ===========================================================================
def render_shot_2_the_works(samples: int, width: int, height: int) -> dict[str, Any]:
    t0 = time.time()
    col = reset_scene()
    sc = bpy.context.scene
    setup_coruscant_sky(sc, mode="works_smog")

    # Dark, gritty, soot-and-amber industrial palettes (ZERO glossy blue luxury!)
    indc_mats = indc.build_indc_materials(theme="smog_dusk")
    rf3_mats = rf3.build_refinery_v3_materials(theme="megarefinery")
    cg1_mats = cg1.build_cargo_hub_v1_materials(theme="harbor_port")
    mn3_mats = mn3.build_mine_v3_materials(theme="megamine")
    urb_mats = build_coruscant_urb_materials(style="works_industrial", twilight=True)
    gw_mats = build_coruscant_gw_materials(style="works_industrial")

    indc_cache = build_indc_subset(indc_mats, [
        "indc_cbd_megapyramid_460m", "indc_split_foundry_tower_310m", "indc_exhaust_spire_tower_240m",
        "indc_battered_wing_monolith_150m", "indc_double_wide_customs_hall_80m",
        "indc_heavy_transit_viaduct_64m", "indc_perimeter_blast_seawall_64m",
    ])
    rf3_cache = build_rf3_subset(rf3_mats, [
        "rf3_cracker_monolith_150m", "rf3_smelter_bastion_96m", "rf3_straddle_gantry_crane_42m",
        "rf3_ore_conveyor_viaduct_48m", "rf3_plasma_bore_headframe_56m", "rf3_cryo_tank_monolith_32m",
        "rf3_ore_hopper_silo_24m", "rf3_container_stack_block_16m",
    ])
    cg1_cache = build_cg1_subset(cg1_mats, [
        "cg1_cantilever_port_crane_48m", "cg1_intermodal_magrail_viaduct_48m",
        "cg1_iso_freight_pod_cluster_16m", "cg1_automated_container_vault_44m",
    ])
    mn3_cache = build_mn3_subset(mn3_mats, [
        "mn3_excavator_bore_bridge_84m", "mn3_ore_crusher_monolith_52m", "mn3_ventilation_exhaust_stack_40m",
    ])
    urb_cache = build_urb_subset(urb_mats, ["urb_freight_rail_yard_48m"])
    gw_cache = build_gw_subset(gw_mats, [
        "gw_metal_walkway_deck_8m", "gw_industrial_deckway_16m", "gw_industrial_junction_16m",
        "gw_retaining_embankment_wall_16m", "gw_perimeter_security_fence_12m",
    ])
    var_cache = build_micro_subset("variants", [
        "mk_catwalk_grate_4m__industrial_heavy", "mk_pipe_bundle_4m__industrial_heavy",
        "mk_warren_truss_4m__industrial_heavy", "mk_floodlight_bank__industrial_heavy",
    ])
    mkh_cache = build_micro_subset("mkh", [
        "mkh_heavy_conduit_elbow_4m", "mkh_exterior_exhaust_hood_4m",
    ], theme="refinery_industrial", wealth=0.25, wear=0.72)
    mk_cache = build_micro_subset("mk", [
        "mk_switchgear_box", "mk_turbine_exhaust_unit",
    ], theme="refinery_industrial", wealth=0.25, wear=0.72)

    soot_concrete = gw_mats["gw_concrete_retaining"]
    forged_steel = gw_mats["gw_titanium_forged"]
    molten_amber = pbr.get_emissive_material("Works_MoltenSlag", (1.00, 0.36, 0.06), strength=22.0)
    flame_orange = pbr.get_emissive_material("Works_StackFlame", (1.00, 0.48, 0.10), strength=32.0)
    work_amber = pbr.get_emissive_material("Works_WorkAmber", (1.00, 0.62, 0.18), strength=12.0)
    work_cyan = pbr.get_emissive_material("Works_NavCyan", (0.25, 0.78, 0.90), strength=8.0)

    # 1. Deep Cavernous Smelter Trench Floor (Z = 0.0) & Continuous Freight Rail Yard
    add_coruscant_horizon_crust(col, "WorksCrust", z_level=-28.0, span_m=12000.0)
    add_grooved_deck(col, "WorksTrenchFloor", (0.0, 240.0, 0.0), (190.0, 900.0, 12.0), soot_concrete, forged_steel, tile_m=16.0)
    # Recessed glowing molten-slag / thermal exhaust channel running down the trench axis!
    add_grooved_deck(col, "MoltenSlagChannel", (0.0, 160.0, 0.18), (8.5, 580.0, 0.32), molten_amber)
    # Heavy freight rail yards & cargo container stacks flanking the slag trench
    for ry in (-24, 48, 120, 192, 264, 336):
        stamp_mesh(col, urb_cache["urb_freight_rail_yard_48m"], (-30.0, float(ry), 0.0), rot_deg=(0, 0, 90.0), ground_z=False, center_xy=False, name=f"RailYardL_{ry}")
        stamp_mesh(col, urb_cache["urb_freight_rail_yard_48m"], (+30.0, float(ry), 0.0), rot_deg=(0, 0, -90.0), ground_z=False, center_xy=False, name=f"RailYardR_{ry}")
        stamp_mesh(col, cg1_cache["cg1_iso_freight_pod_cluster_16m"], (-14.0 if ry % 96 == 0 else +14.0, float(ry + 18), 0.0), rot_deg=(0, 0, 90.0), ground_z=True, name=f"IsoPods_{ry}")

    # 2. Colossal Straddle Gantry Cranes & Excavator Bridges Spanning the Smelter Trench!
    for ci, cy in enumerate((-12.0, 68.0, 154.0, 242.0)):
        stamp_mesh(col, rf3_cache["rf3_straddle_gantry_crane_42m"], (0.0, cy, 0.0), rot_deg=(0, 0, 0.0), scale=1.45, ground_z=True, name=f"WorksGantry_{ci}")
    stamp_mesh(col, mn3_cache["mn3_excavator_bore_bridge_84m"], (0.0, 112.0, 32.0), rot_deg=(0, 0, 0.0), scale=1.22, ground_z=False, name="WorksExcavatorBridge")
    stamp_mesh(col, cg1_cache["cg1_cantilever_port_crane_48m"], (-48.0, 22.0, 0.0), rot_deg=(0, 0, 0.0), scale=1.20, ground_z=True, name="WorksPortCraneL")
    stamp_mesh(col, cg1_cache["cg1_cantilever_port_crane_48m"], (+48.0, 108.0, 0.0), rot_deg=(0, 0, 180.0), scale=1.25, ground_z=True, name="WorksPortCraneR")

    # 3. Foreground Elevated Grated Steel Inspection Catwalk (Z = +30.0 m — Commanding View Over Trench!)
    for cx in (-36.0, -28.0, -20.0, -12.0):
        stamp_mesh(col, gw_cache["gw_metal_walkway_deck_8m"], (cx, -98.0, 30.0), rot_deg=(0, 0, 0.0), ground_z=False, center_xy=False, name=f"FgWalk_{int(cx)}")
    stamp_mesh(col, gw_cache["gw_industrial_junction_16m"], (-24.0, -106.0, 30.0), rot_deg=(0, 0, 0.0), ground_z=False, center_xy=False, name="FgIndJunction")
    stamp_mesh(col, gw_cache["gw_industrial_deckway_16m"], (-40.0, -106.0, 30.0), rot_deg=(0, 0, 0.0), ground_z=False, center_xy=False, name="FgIndDeckL")
    stamp_mesh(col, gw_cache["gw_industrial_deckway_16m"], (-24.0, -122.0, 30.0), rot_deg=(0, 0, 90.0), ground_z=False, center_xy=False, name="FgIndDeckBack")
    # Solidly anchored left-wall pipes, switchgear & crisp industrial warning sign (ZERO floating center sign!)
    for py in (-100.0, -92.0, -84.0):
        stamp_mesh(col, var_cache["mk_pipe_bundle_4m__industrial_heavy"], (-34.0, py, 30.8), rot_deg=(0, 0, 90.0), scale=1.35, ground_z=True, name=f"FgPipe_{int(py)}")
    stamp_mesh(col, mkh_cache["mkh_heavy_conduit_elbow_4m"], (-33.0, -88.0, 30.2), rot_deg=(0, 0, -45.0), scale=1.35, ground_z=True, name="FgConduit")
    stamp_mesh(col, mk_cache["mk_switchgear_box"], (-31.5, -94.5, 30.1), rot_deg=(0, 0, 90.0), scale=1.25, ground_z=True, name="FgSwitchgear")
    stamp_mesh(col, var_cache["mk_floodlight_bank__industrial_heavy"], (-15.5, -96.2, 30.1), rot_deg=(0, 0, -28.0), scale=1.32, ground_z=True, name="FgFlood")
    # Mount DEEP-CORE BORE solidly onto the left smelter bastion flank (never floating in mid-air!)
    add_framed_sign(col, "WorksSign_DeepCore", (-42.0, -76.0, 35.5), (0.0, 0.0, 56.0), 8.2, 2.5, "deep_core", forged_steel, emissive_strength=4.2, tint=(1.00, 0.76, 0.36))

    # 4. Towering Heavy Industrial Foundry Canyon Walls & Twin Flaming Catalytic Stacks!
    stamp_mesh(col, rf3_cache["rf3_smelter_bastion_96m"], (-92.0, 30.0, 0.0), rot_deg=(0, 0, -90.0), scale=1.28, ground_z=True, name="WorksSmelterL1")
    stamp_mesh(col, mn3_cache["mn3_ore_crusher_monolith_52m"], (-86.0, 126.0, 0.0), rot_deg=(0, 0, -90.0), scale=1.35, ground_z=True, name="WorksCrusherL")
    stamp_mesh(col, rf3_cache["rf3_plasma_bore_headframe_56m"], (-78.0, -52.0, 0.0), rot_deg=(0, 0, 0.0), scale=1.35, ground_z=True, name="WorksHeadframeL")
    stamp_mesh(col, indc_cache["indc_split_foundry_tower_310m"], (-142.0, 185.0, -10.0), rot_deg=(0, 0, 18.0), scale=1.18, ground_z=True, name="WorksFoundryTowerL")
    stamp_mesh(col, indc_cache["indc_battered_wing_monolith_150m"], (-115.0, 295.0, -10.0), rot_deg=(0, 0, -12.0), scale=1.24, ground_z=True, name="WorksWingL")

    # Right Refinery & Flaming Catalytic Stack Wall — Positioned cleanly so FULL FLAMING CROWNS dominate right sky!
    stamp_mesh(col, rf3_cache["rf3_cracker_monolith_150m"], (+74.0, 92.0, -12.0), rot_deg=(0, 0, 15.0), scale=0.92, ground_z=True, name="WorksCrackerStack1")
    stamp_mesh(col, rf3_cache["rf3_cracker_monolith_150m"], (+106.0, 198.0, -12.0), rot_deg=(0, 0, -25.0), scale=1.08, ground_z=True, name="WorksCrackerStack2")
    stamp_mesh(col, indc_cache["indc_exhaust_spire_tower_240m"], (+142.0, 310.0, -20.0), rot_deg=(0, 0, 40.0), scale=1.05, ground_z=True, name="WorksExhaustSpireR")
    stamp_mesh(col, rf3_cache["rf3_smelter_bastion_96m"], (+96.0, -28.0, 0.0), rot_deg=(0, 0, 90.0), scale=1.16, ground_z=True, name="WorksSmelterR1")
    stamp_mesh(col, rf3_cache["rf3_cryo_tank_monolith_32m"], (+64.0, 14.0, 0.0), rot_deg=(0, 0, 0.0), scale=1.15, ground_z=True, name="WorksTankR1")
    stamp_mesh(col, mn3_cache["mn3_ventilation_exhaust_stack_40m"], (+66.0, 138.0, 0.0), rot_deg=(0, 0, 0.0), scale=1.28, ground_z=True, name="WorksVentStackR")
    stamp_mesh(col, indc_cache["indc_cbd_megapyramid_460m"], (+240.0, 520.0, -40.0), rot_deg=(0, 0, -14.0), scale=1.12, ground_z=True, name="WorksMegaPyramidR")
    stamp_mesh(col, indc_cache["indc_cbd_megapyramid_460m"], (-210.0, 560.0, -40.0), rot_deg=(0, 0, 24.0), scale=1.10, ground_z=True, name="WorksMegaPyramidL")

    # Flaming Catalytic Flare Crowns on the Twin Cracker Stacks + Fiery Glow Lights!
    for idx, (fx, fy, fz) in enumerate([(74.0, 92.0, 128.0), (106.0, 198.0, 152.0), (142.0, 310.0, 232.0)]):
        bm_f = bmesh.new()
        bmesh.ops.create_cone(bm_f, cap_ends=True, cap_tris=False, segments=14, radius1=4.8, radius2=0.9, depth=24.0)
        mf = bpy.data.meshes.new(f"StackFlame_{idx}")
        bm_f.to_mesh(mf)
        bm_f.free()
        mf.materials.append(flame_orange)
        of = bpy.data.objects.new(f"StackFlame_{idx}", mf)
        of.location = (fx, fy, fz)
        col.objects.link(of)
        add_light(col, f"FlareLight_{idx}", "POINT", (fx, fy, fz + 8.0), energy=1600000.0, color=(1.00, 0.40, 0.06), size=12.0)

    # 5. Elevated Heavy Freight Rail & Ore Conveyor Viaducts Cutting Across the Trench!
    for vx in (-48.0, 0.0, +48.0):
        stamp_mesh(col, cg1_cache["cg1_intermodal_magrail_viaduct_48m"], (vx, 42.0, 44.0), rot_deg=(0, 0, 0.0), scale=1.08, ground_z=False, name=f"FreightMagrail_{int(vx)}")
        stamp_mesh(col, rf3_cache["rf3_ore_conveyor_viaduct_48m"], (vx, 196.0, 62.0), rot_deg=(0, 0, 0.0), scale=1.12, ground_z=False, name=f"OreConveyor_{int(vx)}")
    for vx in (-64.0, 0.0, +64.0):
        stamp_mesh(col, indc_cache["indc_heavy_transit_viaduct_64m"], (vx, 325.0, 96.0), rot_deg=(0, 0, 0.0), scale=1.10, ground_z=False, name=f"HeavyViaductHi_{int(vx)}")

    # Heavy Industrial Freight Barge gliding cleanly through the dark steel & amber chasm!
    add_heavy_freight_barge(
        col, "WorksCargoBarge1", (16.0, 108.0, 62.0), (-2.0, 4.0, 174.0),
        forged_steel, rf3_mats.get("rf3_rust_iron", soot_concrete), work_amber, work_cyan, scale=1.28,
    )
    add_heavy_freight_barge(
        col, "WorksCargoBarge2", (-18.0, 245.0, 88.0), (1.0, -3.0, -8.0),
        forged_steel, soot_concrete, work_amber, work_cyan, scale=1.08,
    )

    # Far-field industrial Works monoliths disappearing into moody smoky depth
    rng = random.Random(2002)
    bg_ind = [
        "indc_cbd_megapyramid_460m", "indc_split_foundry_tower_310m",
        "indc_exhaust_spire_tower_240m", "indc_battered_wing_monolith_150m",
    ]
    for bi in range(44):
        bx = rng.uniform(-760.0, 760.0)
        by = rng.uniform(440.0, 1750.0)
        stamp_mesh(col, indc_cache[bg_ind[bi % len(bg_ind)]], (bx, by, -35.0), rot_deg=(0, 0, rng.uniform(0, 360)), scale=rng.uniform(0.95, 1.45), ground_z=True, name=f"WorksBg_{bi}")

    # 6. RESTRAINED Volumetric Industrial Haze starting FURTHER BACK (Y > 110 m!) so foreground/midground
    #    dark soot-steel & fiery molten furnace contrast is RAZOR-CRISP (ZERO washed-out orange soup!)
    add_volumetric_haze_box(
        col, "WorksSmogVolume", (0.0, 620.0, 155.0), (1400.0, 1020.0, 360.0),
        color=(0.74, 0.48, 0.30), density=0.00038, anisotropy=0.52,
    )
    # Dramatic dark charcoal-amber chiaroscuro lighting (cool smoky sky fill + raking warm industrial sun + molten furnace glow!)
    add_light(col, "Sun_WorksSmog", "SUN", (980, 520, 340), energy=4.4, color=(1.00, 0.72, 0.42), target=(0, 80, 30), angle_deg=1.8)
    add_light(col, "Sun_WorksFill", "SUN", (-920, -450, 780), energy=0.95, color=(0.44, 0.56, 0.72), target=(0, 80, 30), angle_deg=8.0)
    for sy in (-32.0, 42.0, 128.0, 224.0):
        add_light(col, f"SlagUp_{int(sy)}", "POINT", (0.0, sy, 6.5), energy=640000.0, color=(1.00, 0.38, 0.06), size=10.0)
    add_light(col, "FgCatwalkLamp", "POINT", (-22.0, -94.0, 36.0), energy=22000.0, color=(1.00, 0.78, 0.48), size=2.4)

    configure_cycles(sc, samples=samples, width=width, height=height, exposure=-0.04, volume_bounces=1)
    set_camera(sc, (-24.5, -104.0, 33.8), (12.0, 130.0, 58.0), lens=20.5, clip_end=14000.0)
    out_path = os.path.join(OUT_DIR, "ecu_d2_the_works_industrial_foundry_trench.jpg")
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"file": out_path, "elapsed_s": round(time.time() - t0, 2)}


# ===========================================================================
# SHOT 3: SKY-HIGH INTERMODAL MEGA-STARPORT & ORBITAL TETHER TERMINAL
# ===========================================================================
def render_shot_3_orbital_starport(samples: int, width: int, height: int) -> dict[str, Any]:
    t0 = time.time()
    col = reset_scene()
    sc = bpy.context.scene
    setup_coruscant_sky(sc, mode="high_starport")

    mc6_mats = build_coruscant_mc6_materials(warm_luxury=False, twilight=False)
    m45_mats = build_coruscant_mil45_palette()
    cg1_mats = cg1.build_cargo_hub_v1_materials(theme="harbor_port")
    orb3_mats = orb3.build_orb3_materials(theme="core_aerospace")
    st2_mats = st2.build_starport_town_v2_materials(theme="frontier_civic")
    gw_mats = build_coruscant_gw_materials(style="starport")

    m45_cache = m45.build_mil45_cache(m45_mats)
    mc6_cache = build_mc6_subset(mc6_mats, [
        "mc6_unified_skyport_apron_180m", "mc6_curved_louver_wing_92m",
        "mc6_airfoil_blade_310m", "mc6_aspire_loop_arch_420m", "mc6_corporate_ziggurat_440m",
        "mc6_cornice_pilaster_tower_175m", "mc6_cornice_pilaster_slim_145m",
        "mc6_bevel_hood_monolith_130m", "mc6_hooded_slate_slab_155m",
    ])
    mer_mats = build_coruscant_mer_materials(mc6_mats, water_pools=False)
    spire_obj = mlk.build_concord_spire_540m(mer_mats)
    spire_mesh = spire_obj.data
    spire_mesh.use_fake_user = True
    bpy.data.objects.remove(spire_obj, do_unlink=True)
    cg1_cache = build_cg1_subset(cg1_mats, [
        "cg1_unified_heavy_cargo_deck_76m", "cg1_cantilever_port_crane_48m",
        "cg1_freight_dispatch_tower_38m", "cg1_iso_freight_pod_cluster_16m",
    ])
    orb_cache = build_orb3_subset(orb3_mats, [
        "orb3_axial_command_core_120m", "orb3_cantilever_docking_arm_80m",
        "orb3_radial_spoke_truss_140m", "orb3_capital_drydock_cradle_110m",
        "orb3_comms_sensor_needle_90m",
    ])
    st2_cache = build_st2_subset(st2_mats, ["st2_control_tower_monolith_36m"])
    gw_cache = build_gw_subset(gw_mats, ["gw_concrete_terrace_pad_24m", "gw_perimeter_security_fence_12m", "gw_retaining_embankment_wall_16m"])
    mkh_cache = build_micro_subset("mkh", [
        "mkh_cryo_fuel_cart", "mkh_mobile_boarding_gantry", "mkh_mobile_power_apu_cart",
        "mkh_ordnance_loader_pallet", "mkh_magnetic_wheel_chock_rack", "mkh_thruster_service_cradle",
        "mkh_hydraulic_jack_stand_pair", "mkh_welding_bot_arm_pedestal", "mkh_deployable_cover_barricade",
        "mkh_rooftop_sensor_mast_8m",
    ], theme="military_sherman", wealth=0.84, wear=0.26)
    mkl_cache = build_micro_subset("mkl", ["mkl_holo_directory_kiosk", "mkl_parking_stanchion_bollard"], theme="megacity_vesper", wealth=0.88, wear=0.18)

    # 1. Suspended Sky-High Starport Flight Apron (Real Painted Octagonal Reticle Apron + Double-Wide Carrier Deck!)
    add_coruscant_horizon_crust(col, "StarportDeepCrust", z_level=-280.0, span_m=18000.0)
    # REAL `mc6_unified_skyport_apron_180m` provides painted octagonal pads, perimeter light bars & apron markings!
    stamp_mesh(col, mc6_cache["mc6_unified_skyport_apron_180m"], (-14.0, 6.0, 0.0), rot_deg=(0, 0, 90.0), scale=1.02, ground_z=False, center_xy=False, name="StarportUnifiedApron")
    add_grooved_deck(col, "StarportMainApronSub", (-24.0, 0.0, -0.35), (144.0, 196.0, 14.0), m45_mats["mk_ceramic_tile"], m45_mats["mk_steel_dark"], tile_m=12.0)
    add_grooved_deck(col, "StarportSubBastion", (-42.0, 0.0, -14.0), (112.0, 185.0, 250.0), m45_mats["mk_concrete"], m45_mats["mk_gunmetal"], tile_m=24.0)

    # Flush glowing amber/white painted taxiway stripes leading from Hangars 1-3 out onto the apron & Carrier Arm!
    taxi_amber = pbr.get_emissive_material("Starport_TaxiAmber", (1.00, 0.68, 0.14), strength=2.6)
    taxi_cyan = pbr.get_emissive_material("Starport_TaxiCyan", (0.20, 0.88, 1.00), strength=4.2)
    for ty in (-38.0, +14.0, +66.0):
        add_grooved_deck(col, f"TaxiLead_{int(ty)}", (-12.0, ty, 0.05), (46.0, 0.52, 0.02), taxi_amber)
    add_grooved_deck(col, "TaxiSpine", (14.0, 14.0, 0.05), (0.58, 132.0, 0.02), taxi_cyan)

    # HERO INNOVATION: Military v4.5 Unified Double-Wide Carrier Arm (`44m x 144m`, zero snow!)
    stamp_mesh(col, m45_cache["m45_double_wide_carrier_arm_144m"], (46.0, -12.0, 0.04), rot_deg=(0, 0, 180.0), ground_z=False, center_xy=False, name="StarportDoubleCarrierArm")
    stamp_mesh(col, cg1_cache["cg1_unified_heavy_cargo_deck_76m"], (86.0, -54.0, 0.0), rot_deg=(0, 0, 0.0), ground_z=False, center_xy=False, name="StarportCargoApronR")
    stamp_mesh(col, cg1_cache["cg1_cantilever_port_crane_48m"], (98.0, -30.0, 0.0), rot_deg=(0, 0, 180.0), scale=1.12, ground_z=True, name="StarportPortCrane")

    # 2. HUGE OPEN ILLUMINATED HANGAR BAYS (Closer at X = -58 m so glowing interiors & signage are CLEARLY VISIBLE!)
    warm_bay = pbr.get_emissive_material("Starport_HangarWarm", (1.00, 0.84, 0.56), strength=11.0)
    cyan_bay = pbr.get_emissive_material("Starport_HangarCyan", (0.18, 0.90, 1.00), strength=12.0)
    amber_bay = pbr.get_emissive_material("Starport_HangarAmber", (1.00, 0.62, 0.16), strength=10.5)
    for hi, hy in enumerate((-38.0, +14.0, +66.0)):
        add_open_illuminated_hangar_bay(
            col, f"OpenHangarBay_{hi + 1}", (-60.0, hy, 0.0), 90.0,
            m45_mats["mk_armor_hull"], m45_mats["mk_gunmetal"], m45_mats["mk_ceramic_tile"], warm_bay, cyan_bay,
            width_x=38.0, depth_y=36.0, height_z=21.0,
        )
        add_light(col, f"HangarIntLight_{hi + 1}", "POINT", (-52.0, hy, 14.0), energy=260000.0, color=(1.00, 0.84, 0.58), size=8.0)

    # Crisp PAD 01 / HANGAR BAY 01 & MAG-LOCK DECK Signage clearly readable in frame!
    add_framed_sign(col, "StarportSign_MagLock", (-40.2, -38.0, 21.8), (0.0, 0.0, 90.0), 11.4, 3.2, "maglock_deck", m45_mats["mk_gunmetal"], emissive_strength=4.8)
    add_framed_sign(col, "StarportSign_Hangar01", (-40.2, +14.0, 21.8), (0.0, 0.0, 90.0), 11.4, 3.2, "hangar_bay", m45_mats["mk_gunmetal"], emissive_strength=4.8)
    add_framed_sign(col, "StarportSign_Transit", (-40.2, +66.0, 21.8), (0.0, 0.0, 90.0), 11.4, 3.2, "sector_transit", m45_mats["mk_gunmetal"], emissive_strength=4.6)
    # Apron-side illuminated MAG-LOCK DECK & HANGAR BAY 01 entry gantry beacon sign facing camera clearly!
    add_framed_sign(col, "ApronSign_PadGate", (-34.0, -20.0, 9.6), (0.0, 0.0, 26.0), 8.2, 2.4, "hangar_bay", m45_mats["mk_gunmetal"], emissive_strength=4.8)
    add_framed_sign(col, "ApronSign_CarrierGate", (+46.0, -10.0, 9.2), (0.0, 0.0, -14.0), 9.6, 2.6, "maglock_deck", m45_mats["mk_gunmetal"], emissive_strength=4.8)
    # Sturdy structural pylon posts anchoring both apron gantry signs solidly to the tarmac!
    for px, py, ph in [(-37.8, -21.8, 9.6), (-30.2, -18.2, 9.6), (+41.2, -11.2, 9.2), (+50.8, -8.8, 9.2)]:
        add_grooved_deck(col, f"SignPost_{int(px)}_{int(py)}", (px, py, ph), (0.55, 0.55, ph), m45_mats["mk_gunmetal"])

    # ATC Control Tower + Passenger Terminal Wing rising cleanly behind the hangars
    stamp_mesh(col, st2_cache["st2_control_tower_monolith_36m"], (-58.0, 114.0, 0.0), rot_deg=(0, 0, -35.0), scale=1.45, ground_z=True, name="StarportATC")
    stamp_mesh(col, cg1_cache["cg1_freight_dispatch_tower_38m"], (-86.0, 42.0, 22.0), rot_deg=(0, 0, -90.0), scale=1.22, ground_z=True, name="StarportDispatch")
    stamp_mesh(col, mc6_cache["mc6_curved_louver_wing_92m"], (-106.0, -24.0, 0.0), rot_deg=(0, 0, -90.0), scale=1.08, ground_z=True, name="StarportTerminal")
    stamp_mesh(col, mkh_cache["mkh_rooftop_sensor_mast_8m"], (-58.0, 114.0, 52.0), scale=1.6, ground_z=True, name="StarportATCMast")

    # 3. Real Sculpted 171k-tri Wyvern V4.5 Fleet (Deployed Gear + Hangar Taxi + Banked Approach!) & Full GSE!
    wyv = WyvernLoader(accent_tint=(0.14, 0.44, 0.72))
    wyv.place(col, (-2.0, -26.0, 0.06), yaw_deg=-36.0, scale=1.08, gear_deployed=True, label="StarportWyvern_Pad1")
    wyv.place(col, (35.8, 52.0, 0.06), yaw_deg=12.0, scale=1.08, gear_deployed=True, label="StarportWyvern_Carrier")
    # Taxiing nose-out right at the glowing mouth of Hangar Bay #2 + parked Wyvern & GSE clearly visible inside Hangar Bay #1!
    wyv.place(col, (-44.0, +14.0, 0.06), yaw_deg=-90.0, scale=1.02, gear_deployed=True, label="StarportWyvern_Hangar2")
    wyv.place(col, (-54.0, -36.0, 0.06), yaw_deg=-72.0, scale=0.98, gear_deployed=True, label="StarportWyvern_Hangar1")
    wyv.place(col, (58.0, 118.0, 46.0), yaw_deg=-152.0, pitch_deg=-5.0, roll_deg=-18.0, scale=1.15, gear_deployed=False, label="StarportWyvern_Approach")

    gse_placements = [
        ("mkh_mobile_boarding_gantry", (8.5, -20.0, 0.06), 52.0, 1.15),
        ("mkh_cryo_fuel_cart", (-14.5, -20.5, 0.06), -22.0, 1.25),
        ("mkh_mobile_power_apu_cart", (-12.0, -34.0, 0.06), 35.0, 1.25),
        ("mkh_ordnance_loader_pallet", (3.5, -38.5, 0.06), -12.0, 1.20),
        ("mkh_magnetic_wheel_chock_rack", (-7.0, -36.5, 0.06), 15.0, 1.30),
        ("mkh_thruster_service_cradle", (-22.0, -12.0, 0.06), 85.0, 1.20),
        ("mkh_hydraulic_jack_stand_pair", (2.0, -16.0, 0.06), 0.0, 1.25),
        ("mkh_welding_bot_arm_pedestal", (-20.0, -30.0, 0.06), 45.0, 1.20),
        ("mkh_deployable_cover_barricade", (8.0, -46.0, 0.06), 0.0, 1.15),
        ("mkh_cryo_fuel_cart", (22.0, 32.0, 0.06), 78.0, 1.25),
        ("mkh_mobile_power_apu_cart", (54.0, 26.0, 0.06), -40.0, 1.25),
        ("mkh_mobile_boarding_gantry", (24.0, 56.0, 0.06), -80.0, 1.15),
    ]
    for gi, (gid, gloc, gyaw, gsc) in enumerate(gse_placements):
        stamp_mesh(col, mkh_cache[gid], gloc, rot_deg=(0, 0, gyaw), scale=gsc, ground_z=True, name=f"GSE_{gi}_{gid}")

    stamp_mesh(col, cg1_cache["cg1_iso_freight_pod_cluster_16m"], (-26.0, -56.0, 0.06), rot_deg=(0, 0, 14.0), scale=0.95, ground_z=True, name="ApronCargoPods")
    stamp_mesh(col, mkl_cache["mkl_holo_directory_kiosk"], (-22.0, -48.0, 0.06), rot_deg=(0, 0, -42.0), scale=1.18, ground_z=True, name="ApronKiosk")

    add_heavy_freight_barge(
        col, "StarportAscentShuttle", (-24.0, 340.0, 138.0), (16.0, -6.0, 18.0),
        m45_mats["mk_armor_hull"], cg1_mats.get("cg1_container_ochre", m45_mats["mk_gunmetal"]), amber_bay, cyan_bay, scale=1.35,
    )

    # 4. SIGNATURE MONUMENT: Colossal Orbital Tether Elevator Spine Punching ALL THE WAY UP Into the Upper Clouds!
    add_orbital_tether_spine(
        col, "OrbitalTetherAlpha", (95.0, 620.0), z_base=-260.0, z_top=3600.0,
        orb_cache=orb_cache, steel_mat=m45_mats["mk_gunmetal"], armor_mat=m45_mats["mk_armor_hull"],
        cyan_mat=cyan_bay, amber_mat=amber_bay,
    )

    # 5. Deep Planetary City Canyon Below (Z = -280 m) & Highly Varied Multi-Silhouette Skyline!
    stamp_mesh(col, spire_mesh, (+380.0, 880.0, -280.0), rot_deg=(0, 0, 22.0), scale=1.18, ground_z=False, center_xy=False, name="PortFarSpireR")
    stamp_mesh(col, spire_mesh, (-360.0, 940.0, -280.0), rot_deg=(0, 0, -18.0), scale=1.08, ground_z=False, center_xy=False, name="PortFarSpireL")
    rng = random.Random(3044)
    sky_keys = [
        "mc6_cornice_pilaster_tower_175m", "mc6_cornice_pilaster_slim_145m",
        "mc6_bevel_hood_monolith_130m", "mc6_hooded_slate_slab_155m",
        "mc6_airfoil_blade_310m", "mc6_curved_louver_wing_92m",
        "mc6_cornice_pilaster_tower_175m", "mc6_hooded_slate_slab_155m",
        "mc6_aspire_loop_arch_420m", "mc6_corporate_ziggurat_440m",
    ]
    for bi in range(185):
        ang = rng.uniform(-1.35, 1.35)
        dist = rng.uniform(540.0, 3400.0)
        bx = math.sin(ang) * dist + 40.0
        by = math.cos(ang) * dist + 110.0
        if math.hypot(bx - 95.0, by - 620.0) < 185.0:
            continue
        if abs(bx - 46.0) < 92.0 and by < 440.0:
            continue
        bsc = rng.uniform(0.75, 1.65)
        stamp_mesh(col, mc6_cache[sky_keys[bi % len(sky_keys)]], (bx, by, -280.0), rot_deg=(0, 0, rng.uniform(0, 360)), scale=bsc, ground_z=True, name=f"PortSkyline_{bi}")

    # Crisp high-altitude sunlit lighting
    add_light(col, "Sun_StarportHigh", "SUN", (-1150, -680, 740), energy=6.0, color=(1.00, 0.92, 0.80), target=(0, 60, 20), angle_deg=1.0)
    add_light(col, "Sun_StarportFill", "SUN", (920, -480, 960), energy=1.45, color=(0.50, 0.78, 1.00), target=(0, 60, 20), angle_deg=6.5)

    configure_cycles(sc, samples=samples, width=width, height=height, exposure=0.02)
    # Framed slightly wider & right-shifted so ALL 3 open glowing Hangars + Signage + Wyverns + Carrier Arm + Full Orbital Tether fill the shot!
    set_camera(sc, (-18.0, -96.0, 15.8), (6.0, 62.0, 36.0), lens=21.0, clip_end=20000.0)
    out_path = os.path.join(OUT_DIR, "ecu_d3_orbital_tether_mega_starport.jpg")
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"file": out_path, "elapsed_s": round(time.time() - t0, 2)}


# ===========================================================================
# SHOT 4: WORKING-CLASS TERRACED RESIDENTIAL & COMMERCIAL BAZAAR CANYON
# ===========================================================================
def render_shot_4_working_bazaar(samples: int, width: int, height: int) -> dict[str, Any]:
    t0 = time.time()
    col = reset_scene()
    sc = bpy.context.scene
    setup_coruscant_sky(sc, mode="bazaar_afternoon")

    urb_mats = build_coruscant_urb_materials(style="working_bazaar", twilight=False)
    gw_mats = build_coruscant_gw_materials(style="working_bazaar")
    st2_mats = st2.build_starport_town_v2_materials(theme="frontier_civic")
    sh3_mats = sh3.build_sh3_materials(theme="frontier_arid", twilight=False)
    indc_mats = indc.build_indc_materials(theme="smog_dusk")
    mc6_mats = build_coruscant_mc6_materials(warm_luxury=True, twilight=False)
    mer_mats = build_coruscant_mer_materials(mc6_mats, water_pools=False)

    urb_cache = build_urb_subset(urb_mats, [
        "urb_shopfront_arcade_24m", "urb_grand_civic_stairs_16m", "urb_pedestrian_skywalk_24m",
        "urb_dense_midrise_row_48m", "urb_courtyard_block_48m", "urb_back_alley_16m",
    ], add_shop_variants=True)
    gw_cache = build_gw_subset(gw_mats, [
        "gw_plaza_courtyard_tile_16m", "gw_retaining_embankment_wall_16m", "gw_concrete_grand_stairs_8m",
        "gw_access_ramp_12m", "gw_frontier_boardwalk_12m", "gw_industrial_deckway_16m",
    ])
    st2_cache = build_st2_subset(st2_mats, [
        "st2_arcade_townhouse_wide_20m", "st2_arcade_townhouse_narrow_12m", "st2_street_skybridge_arcade_16m",
    ])
    sh3_cache = build_sh3_subset(sh3_mats, [
        "sh3_cliff_terrace_bazaar_16m", "sh3_bazaar_canopy_vault_12m", "sh3_cantina_vault_shell_16m",
        "sh3_windcatcher_adobe_tower_16m", "sh3_canyon_suspension_bridge_24m",
    ])
    indc_cache = build_indc_subset(indc_mats, ["indc_stepped_workers_block_96m"])
    mc6_cache = build_mc6_subset(mc6_mats, [
        "mc6_elevated_maglev_viaduct_64m", "mc6_corporate_ziggurat_440m",
        "mc6_aspire_loop_arch_420m", "mc6_airfoil_blade_310m",
    ])
    spire_obj = mlk.build_concord_spire_540m(mer_mats)
    spire_mesh = spire_obj.data
    spire_mesh.use_fake_user = True
    bpy.data.objects.remove(spire_obj, do_unlink=True)

    mkf_cache = build_micro_subset("mkf", [
        "mkf_catenary_awning_4m", "mkf_street_kiosk_counter_4m", "mkf_strapped_cargo_cluster",
        "mkf_cable_reel_and_hoses", "mkf_neon_blade_sign_unit", "mkf_cantina_bar_module_4m",
        "mkf_awning_membrane_civic_4m",
    ], theme="refinery_industrial", wealth=0.40, wear=0.58)
    mkl_cache = build_micro_subset("mkl", [
        "mkl_vending_dispenser_unit", "mkl_recycling_compactor_bin", "mkl_rooftop_hvac_chiller_4m",
    ], theme="refinery_industrial", wealth=0.42, wear=0.55)
    mkh_cache = build_micro_subset("mkh", ["mkh_facade_cooling_fin_bank_4m"], theme="refinery_industrial", wealth=0.40, wear=0.58)

    # 1. ZERO Modern Car Roads / Crosswalks! Warm Weathered Terraced Pedestrian Bazaar Promenade!
    add_coruscant_horizon_crust(col, "BazaarCrust", z_level=-180.0, span_m=14000.0)
    # Turn off sterile white glowing floor lines on `gw_plaza_courtyard_tile_16m` for gritty working-class stone!
    gw_mats["gw_emi_warm"] = gw_mats["gw_concrete_retaining"]
    gw_mats["gw_emi_cyan"] = gw_mats["gw_seam_dark"]
    gw_cache = build_gw_subset(gw_mats, [
        "gw_plaza_courtyard_tile_16m", "gw_retaining_embankment_wall_16m", "gw_concrete_grand_stairs_8m",
        "gw_access_ramp_12m", "gw_frontier_boardwalk_12m", "gw_industrial_deckway_16m",
    ])
    # Warm weathered stone bazaar canyon floor (Z = 0.0)
    add_grooved_deck(col, "BazaarCanyonDeck", (0.0, 60.0, 0.0), (140.0, 280.0, 12.0), gw_mats["gw_plaza_stone"], gw_mats["gw_concrete_retaining"], tile_m=5.0)
    for py in range(-56, 152, 16):
        stamp_mesh(col, gw_cache["gw_plaza_courtyard_tile_16m"], (-8.0, float(py), 0.02), ground_z=False, center_xy=False, name=f"BazTileL_{py}")
        stamp_mesh(col, gw_cache["gw_plaza_courtyard_tile_16m"], (+8.0, float(py), 0.02), ground_z=False, center_xy=False, name=f"BazTileR_{py}")
    # Central recessed cast-iron drainage trench grate (authentic lived-in street spine, zero glowing stripes!)
    for py in range(-48, 144, 16):
        stamp_mesh(col, gw_cache["gw_industrial_deckway_16m"], (0.0, float(py), -0.22), rot_deg=(0, 0, 90.0), scale=(1.0, 0.28, 1.0), ground_z=False, center_xy=False, name=f"BazDrain_{py}")

    # Foreground elevated pedestrian stone terrace landing (where camera stands looking down into the market!)
    add_grooved_deck(col, "FgMarketLanding", (0.0, -56.0, 3.2), (34.0, 18.0, 3.4), gw_mats["gw_concrete_deck"], gw_mats["gw_concrete_curb"], tile_m=4.0)
    add_ceremonial_stairs(
        col, "FgMarketStairsDown", (0.0, -43.0, 0.0), 180.0,
        width_x=16.0, run_y=8.0, rise_z=3.2, steps=12,
        step_mat=gw_mats["gw_concrete_curb"], trim_mat=gw_mats["gw_titanium_forged"], glow_mat=urb_mats["urb_emi_amber"],
    )

    # 2. Lower Ground-Floor Market Stalls & Varied Shopfront Arcades (PROPERLY ROTATED TO FACE INTO CANYON!)
    # `urb_shopfront_arcade_24m` faces -Y -> +90 on Left (-X) faces +X INTO canyon; -90 on Right (+X) faces -X INTO canyon!
    shop_keys = ["urb_shopfront_arcade_24m", "urb_shopfront_arcade_24m__v1", "urb_shopfront_arcade_24m__v2"]
    for idx, sy in enumerate((-26.0, +4.0, +38.0, +68.0, +102.0)):
        stamp_mesh(col, urb_cache[shop_keys[idx % 3]], (-18.0, sy, 0.0), rot_deg=(0, 0, +90.0), ground_z=False, center_xy=False, name=f"BazShopL_{idx}")
        stamp_mesh(col, urb_cache[shop_keys[(idx + 1) % 3]], (+18.0, sy, 0.0), rot_deg=(0, 0, -90.0), ground_z=False, center_xy=False, name=f"BazShopR_{idx}")

    # Gritty narrow side-alleys branching off at Y = +21 m and Y = +85 m!
    for ay in (21.0, 85.0):
        stamp_mesh(col, urb_cache["urb_back_alley_16m"], (-26.0, ay, 0.0), rot_deg=(0, 0, 0.0), ground_z=False, center_xy=False, name=f"BazAlleyL_{int(ay)}")
        stamp_mesh(col, urb_cache["urb_back_alley_16m"], (+26.0, ay, 0.0), rot_deg=(0, 0, 180.0), ground_z=False, center_xy=False, name=f"BazAlleyR_{int(ay)}")

    # Asymmetric bustling market stalls, cantilevered canopies, noodle bars, cargo crates & street life!
    for idx, my in enumerate((-32.0, -21.0, -9.0, +6.0, +28.0, +44.0, +62.0, +88.0)):
        side = -1.0 if idx % 2 == 0 else 1.0
        inward = +90.0 if side < 0 else -90.0
        x_stall = side * (9.2 if idx % 3 == 0 else 10.8)
        stamp_mesh(col, mkf_cache["mkf_street_kiosk_counter_4m" if idx % 3 != 1 else "mkf_cantina_bar_module_4m"], (x_stall, my, 0.04), rot_deg=(0, 0, inward), scale=1.18, ground_z=True, name=f"BazKiosk_{idx}")
        stamp_mesh(col, mkf_cache["mkf_catenary_awning_4m"], (side * 8.4, my, 3.65), rot_deg=(0, 0, inward), scale=1.42, ground_z=False, name=f"BazTarp_{idx}")
        stamp_mesh(col, mkf_cache["mkf_strapped_cargo_cluster"], (-side * 10.6, my + 3.2, 0.04), rot_deg=(0, 0, idx * 35.0), scale=1.10, ground_z=True, name=f"BazCargo_{idx}")
        if idx % 2 == 0:
            stamp_mesh(col, mkf_cache["mkf_neon_blade_sign_unit"], (side * 12.2, my - 2.2, 4.8), rot_deg=(0, 0, 0.0 if side < 0 else 180.0), scale=1.22, ground_z=False, name=f"BazNeon_{idx}")
        if idx % 3 == 1:
            stamp_mesh(col, mkl_cache["mkl_vending_dispenser_unit"], (-side * 12.0, my - 3.5, 0.04), rot_deg=(0, 0, -inward), scale=1.12, ground_z=True, name=f"BazVend_{idx}")
            stamp_mesh(col, mkf_cache["mkf_cable_reel_and_hoses"], (side * 11.4, my + 4.8, 0.04), rot_deg=(0, 0, idx * 40.0), scale=1.15, ground_z=True, name=f"BazCable_{idx}")
    # Central asymmetric market island stall breaking the central symmetry cleanly!
    stamp_mesh(col, mkf_cache["mkf_street_kiosk_counter_4m"], (-1.8, -14.0, 0.04), rot_deg=(0, 0, 12.0), scale=1.12, ground_z=True, name="BazCenterStall")
    stamp_mesh(col, mkf_cache["mkf_awning_membrane_civic_4m"], (-1.8, -14.0, 3.3), rot_deg=(0, 0, 12.0), scale=1.25, ground_z=False, name="BazCenterCanopy")
    stamp_mesh(col, mkf_cache["mkf_strapped_cargo_cluster"], (+2.4, +16.0, 0.04), rot_deg=(0, 0, -24.0), scale=1.05, ground_z=True, name="BazCenterCrates")

    # Hanging Overhead Market String Lanterns crisscrossing the bazaar canyon!
    lantern_glow = pbr.get_emissive_material("Bazaar_LanternWarm", (1.00, 0.68, 0.24), strength=14.0)
    wire_mat = gw_mats["gw_titanium_forged"]
    bm_l = bmesh.new()
    for ly in (-28.0, -10.0, +8.0, +28.0, +50.0, +74.0):
        for k in range(11):
            t = k / 10.0
            lx = -14.0 + 28.0 * t
            lz = 7.6 - 1.45 * math.sin(t * math.pi)
            if k < 10:
                t2 = (k + 1) / 10.0
                lx2 = -14.0 + 28.0 * t2
                lz2 = 7.6 - 1.45 * math.sin(t2 * math.pi)
                mid = (0.5 * (lx + lx2), ly, 0.5 * (lz + lz2))
                r = bmesh.ops.create_cube(bm_l, size=1.0)
                bmesh.ops.scale(bm_l, vec=(math.hypot(lx2 - lx, lz2 - lz), 0.05, 0.05), verts=r["verts"])
                bmesh.ops.translate(bm_l, vec=mid, verts=r["verts"])
                for f in set(f for v in r["verts"] for f in v.link_faces):
                    f.material_index = 0
            if 1 <= k <= 9 and k % 2 == 1:
                rl = bmesh.ops.create_icosphere(bm_l, subdivisions=2, radius=0.22)
                bmesh.ops.translate(bm_l, vec=(lx, ly, lz - 0.30), verts=rl["verts"])
                for f in set(f for v in rl["verts"] for f in v.link_faces):
                    f.material_index = 1
    ml = bpy.data.meshes.new("BazaarLanterns")
    bm_l.to_mesh(ml)
    bm_l.free()
    ml.materials.append(wire_mat)
    ml.materials.append(lantern_glow)
    ol = bpy.data.objects.new("BazaarLanterns", ml)
    col.objects.link(ol)

    # 3. Stepped Mid-Level Residential Terraces (Z = +7.2 m) PROPERLY ROTATED TO FACE INTO CANYON!
    for side in (-1.0, 1.0):
        inward = +90.0 if side < 0 else -90.0
        for ty in (-34.0, -22.0, -10.0, +2.0, +34.0, +46.0, +58.0, +70.0, +98.0):
            stamp_mesh(col, gw_cache["gw_frontier_boardwalk_12m"], (side * 15.8, ty, 7.1), rot_deg=(0, 0, 90.0), ground_z=False, center_xy=False, name=f"BazWalk2_{int(side)}_{int(ty)}")
        stamp_mesh(col, gw_cache["gw_concrete_grand_stairs_8m"], (side * 13.8, -16.0, 0.0), rot_deg=(0, 0, -90.0 if side < 0 else 90.0), scale=0.95, ground_z=False, center_xy=False, name=f"BazSideStair_{int(side)}")

        # Shanty & Starport-Town terraced market tiers facing INTO the bazaar (+90 on Left, -90 on Right!)
        stamp_mesh(col, sh3_cache["sh3_cliff_terrace_bazaar_16m"], (side * 23.0, -24.0, 7.0), rot_deg=(0, 0, inward), scale=1.12, ground_z=True, name=f"BazTier2A_{int(side)}")
        stamp_mesh(col, st2_cache["st2_arcade_townhouse_wide_20m"], (side * 26.5, +2.0, 7.0), rot_deg=(0, 0, inward), scale=1.08, ground_z=True, name=f"BazTownA_{int(side)}")
        stamp_mesh(col, sh3_cache["sh3_bazaar_canopy_vault_12m"], (side * 22.0, +36.0, 7.0), rot_deg=(0, 0, inward), scale=1.18, ground_z=True, name=f"BazVaultB_{int(side)}")
        stamp_mesh(col, st2_cache["st2_arcade_townhouse_narrow_12m"], (side * 24.0, +54.0, 7.0), rot_deg=(0, 0, inward), scale=1.15, ground_z=True, name=f"BazTownB_{int(side)}")
        stamp_mesh(col, sh3_cache["sh3_windcatcher_adobe_tower_16m"], (side * 28.0, +72.0, 7.0), rot_deg=(0, 0, inward), scale=1.15, ground_z=True, name=f"BazWindT_{int(side)}")

        # Upper residential canyon rim blocks (`urb_dense_midrise_row_48m`, `urb_courtyard_block_48m`, `indc_stepped_workers_block_96m`)!
        stamp_mesh(col, urb_cache["urb_dense_midrise_row_48m"], (side * 44.0, -4.0, 12.0), rot_deg=(0, 0, inward), ground_z=False, center_xy=False, name=f"BazMidrise1_{int(side)}")
        stamp_mesh(col, urb_cache["urb_courtyard_block_48m"], (side * 52.0, +56.0, 14.0), rot_deg=(0, 0, inward), ground_z=False, center_xy=False, name=f"BazCourt_{int(side)}")
        stamp_mesh(col, indc_cache["indc_stepped_workers_block_96m"], (side * 68.0, +138.0, 0.0), rot_deg=(0, 0, inward), scale=1.08, ground_z=True, name=f"BazWorkers_{int(side)}")

    # Terminating Market Arch Gate at Y = +135 m (eliminates blank flat ground wedge at street end!)
    mac_cache = build_macro_subset(["mac_monumental_arch_portal_20m"], theme="megacity_vesper")
    stamp_mesh(col, mac_cache["mac_monumental_arch_portal_20m"], (0.0, 134.0, 0.0), rot_deg=(0, 0, 0.0), scale=(1.55, 1.2, 1.35), ground_z=True, name="BazEndArch")

    # 4. Crisscrossing Footbridges & Overhead Commuter Maglev Transit Viaduct!
    stamp_mesh(col, sh3_cache["sh3_canyon_suspension_bridge_24m"], (0.0, +14.0, 11.2), rot_deg=(0, 0, 0.0), scale=(1.35, 1.0, 1.0), ground_z=False, name="BazSuspBridge")
    stamp_mesh(col, st2_cache["st2_street_skybridge_arcade_16m"], (0.0, +48.0, 14.8), rot_deg=(0, 0, 0.0), scale=(2.1, 1.0, 1.05), ground_z=False, name="BazArcadeBridge")
    stamp_mesh(col, urb_cache["urb_pedestrian_skywalk_24m"], (0.0, +94.0, 20.5), rot_deg=(0, 0, 0.0), scale=(1.45, 1.0, 1.0), ground_z=False, name="BazSkywalk")

    # Overhead Commuter Maglev Viaduct + Live Illuminated Maglev Train!
    for vx in (-64.0, 0.0, +64.0):
        stamp_mesh(col, mc6_cache["mc6_elevated_maglev_viaduct_64m"], (vx, +76.0, 32.0), rot_deg=(0, 0, 0.0), ground_z=False, name=f"BazMaglev_{int(vx)}")
    add_commuter_maglev_train(
        col, "BazaarMaglevTrain", (-8.0, 74.5, 34.8), 0.0,
        mc6_mats["mc6_pearl_trim"], mc6_mats["mc6_steel_blue"],
        pbr.get_emissive_material("MaglevWin", (1.00, 0.84, 0.48), strength=7.5),
        pbr.get_emissive_material("MaglevHead", (0.28, 0.92, 1.00), strength=14.0),
        n_cars=4,
    )

    # 5. VISUAL WEALTH STRATIFICATION IN ONE FRAME: Gleaming Luxury Upper Spires Towering Far Behind the Working Canyon!
    stamp_mesh(col, spire_mesh, (-42.0, 620.0, -40.0), rot_deg=(0, 0, 16.0), scale=1.02, ground_z=False, center_xy=False, name="WealthSpire_Center")
    stamp_mesh(col, mc6_cache["mc6_aspire_loop_arch_420m"], (+128.0, 540.0, -30.0), rot_deg=(0, 0, -18.0), scale=1.10, ground_z=True, name="WealthLoop_R")
    stamp_mesh(col, mc6_cache["mc6_corporate_ziggurat_440m"], (-195.0, 560.0, -30.0), rot_deg=(0, 0, 12.0), scale=1.08, ground_z=True, name="WealthZig_L")
    stamp_mesh(col, mc6_cache["mc6_airfoil_blade_310m"], (+22.0, 480.0, -20.0), rot_deg=(0, 0, -8.0), scale=1.02, ground_z=True, name="WealthBlade_C")
    rng = random.Random(4004)
    for bi in range(36):
        bx = rng.uniform(-580.0, 580.0)
        by = rng.uniform(560.0, 1450.0)
        stamp_mesh(col, mc6_cache[["mc6_corporate_ziggurat_440m", "mc6_airfoil_blade_310m", "mc6_aspire_loop_arch_420m"][bi % 3]], (bx, by, -80.0), rot_deg=(0, 0, rng.uniform(0, 360)), scale=rng.uniform(0.9, 1.4), ground_z=True, name=f"WealthBg_{bi}")

    # Subtle golden atmospheric depth haze ONLY far behind the bazaar (Y > 280 m) to separate rich upper spires!
    add_volumetric_haze_box(
        col, "BazaarDistantMist", (0.0, 720.0, 220.0), (1400.0, 880.0, 520.0),
        color=(1.00, 0.84, 0.62), density=0.00024, anisotropy=0.45,
    )

    add_light(col, "Sun_BazaarWarm", "SUN", (-920, -480, 460), energy=5.8, color=(1.00, 0.78, 0.48), target=(0, 40, 12), angle_deg=1.2)
    add_light(col, "Sun_BazaarFill", "SUN", (780, -340, 820), energy=1.15, color=(0.56, 0.76, 0.98), target=(0, 40, 12), angle_deg=7.5)
    for ly in (-24.0, -4.0, +18.0, +44.0):
        add_light(col, f"BazaarWarmPool_{int(ly)}", "POINT", (0.0, ly, 5.8), energy=24000.0, color=(1.00, 0.70, 0.32), size=3.0)

    configure_cycles(sc, samples=samples, width=width, height=height, exposure=0.05, volume_bounces=1)
    set_camera(sc, (-2.6, -49.5, 4.95), (1.2, 54.0, 15.8), lens=21.0, clip_end=15000.0)
    out_path = os.path.join(OUT_DIR, "ecu_d4_working_class_terraced_bazaar.jpg")
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"file": out_path, "elapsed_s": round(time.time() - t0, 2)}


# ===========================================================================
# SHOT 5: ENTERABLE MONUMENTAL SKY-TERMINAL INTERIOR LOOKING OUT OVER CORUSCANT
# ===========================================================================
def render_shot_5_interior_concourse(samples: int, width: int, height: int) -> dict[str, Any]:
    t0 = time.time()
    col = reset_scene()
    sc = bpy.context.scene
    setup_coruscant_sky(sc, mode="golden_senate")

    mc6_mats = build_coruscant_mc6_materials(warm_luxury=True, twilight=False)
    mer_mats = build_coruscant_mer_materials(mc6_mats, water_pools=False)
    urb_mats = build_coruscant_urb_materials(style="luxury", twilight=False)
    # Enhance interior floor luster for luxury Coruscant sky-terminal marble/terrazzo reflections!
    urb_mats["urb_terrazzo_dark"] = urb._make_world_pbr_mat(
        "Cor5_TerrazzoPolished", "concrete_brutalist", tint=(0.14, 0.16, 0.20),
        metallic=0.14, rough_lo=0.12, rough_hi=0.30, scan_scale=0.55, bump_strength=0.28,
        panel_scale=0.20, panel_seam_strength=0.40, moss_amount=0.0, grime_amount=0.08, coat_weight=0.45, coat_rough=0.12,
    )

    urb_cache = build_urb_subset(urb_mats, ["urb_transit_hub_plaza_48m", "urb_pedestrian_skywalk_24m"])
    mc6_cache = build_mc6_subset(mc6_mats, [
        "mc6_aspire_loop_arch_420m", "mc6_corporate_ziggurat_440m", "mc6_airfoil_blade_310m",
        "mc6_cornice_pilaster_tower_175m", "mc6_cornice_pilaster_slim_145m",
        "mc6_elevated_maglev_viaduct_64m", "mc6_hooded_slate_slab_155m",
    ])
    spire_obj = mlk.build_concord_spire_540m(mer_mats)
    spire_mesh = spire_obj.data
    spire_mesh.use_fake_user = True
    bpy.data.objects.remove(spire_obj, do_unlink=True)

    mkl_cache = build_micro_subset("mkl", [
        "mkl_lounge_sofa_curved", "mkl_holo_coffee_table", "mkl_curved_reception_counter_4m",
        "mkl_hab_galley_kitchenette_4m", "mkl_ring_chandelier_4m", "mkl_holo_directory_kiosk",
        "mkl_hologram_ad_pylon_6m", "mkl_security_scanner_arch", "mkl_vending_dispenser_unit",
        "mkl_glass_elevator_car_4m",
    ], theme="megacity_vesper", wealth=0.95, wear=0.08)
    var_cache = build_micro_subset("variants", [
        "mk_int_ergo_chair__core_luxury", "mk_int_holo_pedestal__core_luxury",
    ])
    mkf_cache = build_micro_subset("mkf", ["mkf_glass_balustrade_4m", "mkf_street_lamp_arch_4m"], theme="megacity_vesper", wealth=0.95, wear=0.08)

    # 1. Enterable Monumental Vaulted Sky-Terminal Concourse (`urb_transit_hub_plaza_48m`, Floor Z = +0.22 m!)
    # Rich honed polished dark slate terrazzo central runway + warm champagne-gold inlays (dramatic sky reflections!)
    stamp_mesh(col, urb_cache["urb_transit_hub_plaza_48m"], (0.0, 0.0, 0.0), rot_deg=(0, 0, 0.0), ground_z=False, center_xy=False, name="SkyTerminalHall")
    add_grooved_deck(col, "TermCenterTerrazzoRunway", (0.0, 0.0, 0.242), (6.4, 34.0, 0.03), urb_mats["urb_terrazzo_dark"], mc6_mats["mc6_brushed_champagne"], tile_m=4.0)

    # Hanging Sculpted Ring Halo Chandeliers down the vaulted nave!
    for cy in (-6.5, +2.5, +11.5):
        stamp_mesh(col, mkl_cache["mkl_ring_chandelier_4m"], (0.0, cy, 13.6), rot_deg=(0, 0, 0.0), scale=1.35, ground_z=False, name=f"TermChandelier_{int(cy)}")

    # Left Aisle Interior Life: Sky-Café Counter, Curved Lounge Seating & Star-Chart Kiosk
    stamp_mesh(col, mkl_cache["mkl_curved_reception_counter_4m"], (-9.8, -4.5, 0.23), rot_deg=(0, 0, -68.0), scale=1.12, ground_z=True, name="TermCafeCounter")
    stamp_mesh(col, mkl_cache["mkl_hab_galley_kitchenette_4m"], (-13.6, -4.5, 0.23), rot_deg=(0, 0, -90.0), scale=1.08, ground_z=True, name="TermCafeBack")
    stamp_mesh(col, mkl_cache["mkl_lounge_sofa_curved"], (-8.2, +5.2, 0.23), rot_deg=(0, 0, -45.0), scale=1.12, ground_z=True, name="TermSofaL1")
    stamp_mesh(col, mkl_cache["mkl_holo_coffee_table"], (-6.4, +4.4, 0.23), rot_deg=(0, 0, 0.0), scale=1.10, ground_z=True, name="TermTableL1")
    stamp_mesh(col, var_cache["mk_int_ergo_chair__core_luxury"], (-5.2, +6.2, 0.23), rot_deg=(0, 0, 140.0), scale=1.10, ground_z=True, name="TermChairL1")
    stamp_mesh(col, mkl_cache["mkl_holo_directory_kiosk"], (-5.8, -8.8, 0.23), rot_deg=(0, 0, -32.0), scale=1.06, ground_z=True, name="TermStarKioskL")
    # Sleek off-center foreground executive lounge seating cluster (breaks empty center floor nicely!)
    stamp_mesh(col, mkl_cache["mkl_lounge_sofa_curved"], (-3.2, -5.2, 0.24), rot_deg=(0, 0, -28.0), scale=0.92, ground_z=True, name="TermFgSofaL")
    stamp_mesh(col, mkl_cache["mkl_holo_coffee_table"], (-1.8, -4.4, 0.24), rot_deg=(0, 0, 0.0), scale=0.88, ground_z=True, name="TermFgTableL")

    # Right Aisle Interior Life: Executive Seating, Holo Pedestal, Security Departure Arch (NO floating elevator!)
    stamp_mesh(col, mkl_cache["mkl_lounge_sofa_curved"], (+8.4, -3.5, 0.23), rot_deg=(0, 0, 135.0), scale=1.12, ground_z=True, name="TermSofaR1")
    stamp_mesh(col, mkl_cache["mkl_holo_coffee_table"], (+6.8, -4.2, 0.23), rot_deg=(0, 0, 0.0), scale=1.10, ground_z=True, name="TermTableR1")
    stamp_mesh(col, var_cache["mk_int_holo_pedestal__core_luxury"], (+3.6, +3.6, 0.24), rot_deg=(0, 0, 15.0), scale=1.08, ground_z=True, name="TermHoloPedR")
    stamp_mesh(col, mkl_cache["mkl_security_scanner_arch"], (+6.2, +11.2, 0.23), rot_deg=(0, 0, 0.0), scale=1.08, ground_z=True, name="TermSecArchR")
    stamp_mesh(col, mkl_cache["mkl_vending_dispenser_unit"], (+13.6, +2.0, 0.23), rot_deg=(0, 0, 90.0), scale=1.06, ground_z=True, name="TermVendR")

    # 100% NON-REPEATING overhead `ui_screens_atlas` screens (left = MET-10 Weather/Atmo, right = LOG-09 Cargo/Traffic — distinct from PRT-03 standing kiosk!)
    add_framed_sign(col, "TermBoard_Atmo", (-11.2, +12.2, 5.2), (0.0, 0.0, -18.0), 3.6, 2.2, "weather_atmo", mc6_mats["mc6_gunmetal_mech"], is_ui=True, emissive_strength=3.6)
    add_framed_sign(col, "TermBoard_Comms", (+11.2, +12.2, 5.2), (0.0, 0.0, +18.0), 3.6, 2.2, "subspace_comms", mc6_mats["mc6_gunmetal_mech"], is_ui=True, emissive_strength=3.6)

    # 2. Seamless Exterior Continuity Outside the Open Portal & Panoramic Windows (Y > +18 m — ZERO car roads!)
    add_coruscant_horizon_crust(col, "TermDeepCrust", z_level=-280.0, span_m=15000.0)
    add_grooved_deck(col, "TermObsDeck", (0.0, 32.0, 0.0), (54.0, 28.0, 6.0), mc6_mats["mc6_concrete_light"], mc6_mats["mc6_brushed_champagne"], tile_m=6.0)
    add_grooved_deck(col, "TermObsCarpet", (0.0, 31.0, 0.06), (14.4, 24.0, 0.12), mc6_mats["mc6_dark_terrazzo"], mc6_mats["mc6_brushed_champagne"], tile_m=6.0)
    for gx in range(-24, 25, 4):
        stamp_mesh(col, mkf_cache["mkf_glass_balustrade_4m"], (float(gx), 45.4, 0.02), rot_deg=(0, 0, 0.0), ground_z=True, name=f"ObsRail_{gx}")
    for sx in (-12.0, +12.0):
        stamp_mesh(col, mkf_cache["mkf_street_lamp_arch_4m"], (sx, 36.0, 0.02), rot_deg=(0, 0, 0.0 if sx < 0 else 180.0), scale=1.25, ground_z=True, name=f"ObsLamp_{int(sx)}")

    # 3. Roaring Coruscant Megaspire Canyon & Sun-Lit Banked Wyvern V4.5 Right Outside the Glass!
    for vx in (-64.0, 0.0, +64.0):
        stamp_mesh(col, mc6_cache["mc6_elevated_maglev_viaduct_64m"], (vx, 128.0, -14.0), rot_deg=(0, 0, 0.0), ground_z=False, name=f"ExtMaglev_{int(vx)}")
    add_commuter_maglev_train(
        col, "ExtMaglevTrain", (-12.0, 126.5, -11.2), 0.0,
        mc6_mats["mc6_pearl_trim"], mc6_mats["mc6_steel_blue"],
        pbr.get_emissive_material("ExtMagWin", (1.00, 0.84, 0.48), strength=7.5),
        pbr.get_emissive_material("ExtMagHead", (0.24, 0.92, 1.00), strength=14.0),
        n_cars=4,
    )

    stamp_mesh(col, spire_mesh, (-86.0, 345.0, -175.0), rot_deg=(0, 0, 14.0), scale=1.02, ground_z=False, center_xy=False, name="ExtSpire_L")
    stamp_mesh(col, mc6_cache["mc6_aspire_loop_arch_420m"], (+132.0, 325.0, -165.0), rot_deg=(0, 0, -16.0), scale=1.08, ground_z=True, name="ExtLoop_R")
    stamp_mesh(col, mc6_cache["mc6_airfoil_blade_310m"], (-172.0, 210.0, -135.0), rot_deg=(0, 0, 24.0), scale=1.05, ground_z=True, name="ExtBlade_L")
    stamp_mesh(col, mc6_cache["mc6_corporate_ziggurat_440m"], (+36.0, 560.0, -195.0), rot_deg=(0, 0, 8.0), scale=1.14, ground_z=True, name="ExtZig_Center")
    stamp_mesh(col, mc6_cache["mc6_cornice_pilaster_tower_175m"], (+184.0, 195.0, -120.0), rot_deg=(0, 0, -28.0), scale=1.18, ground_z=True, name="ExtTower_R")

    rng = random.Random(5005)
    bg_keys = ["mc6_corporate_ziggurat_440m", "mc6_airfoil_blade_310m", "mc6_aspire_loop_arch_420m", "mc6_hooded_slate_slab_155m"]
    for bi in range(46):
        ang = rng.uniform(-0.95, 0.95)
        dist = rng.uniform(460.0, 1850.0)
        bx = math.sin(ang) * dist
        by = math.cos(ang) * dist + 140.0
        stamp_mesh(col, mc6_cache[bg_keys[bi % len(bg_keys)]], (bx, by, -260.0), rot_deg=(0, 0, rng.uniform(0, 360)), scale=rng.uniform(0.95, 1.50), ground_z=True, name=f"ExtSkyline_{bi}")

    # HERO WYVERN V4.5 banking dramatically into golden sunlight right in the open sky gap outside the glass!
    wyv = WyvernLoader(accent_tint=(0.82, 0.64, 0.24))
    wyv.place(col, (3.5, 74.0, 14.8), yaw_deg=-54.0, pitch_deg=6.0, roll_deg=-26.0, scale=1.06, gear_deployed=False, label="ConcourseFlybyWyvern")
    # Rim sun-bounce on the passing Wyvern so its sleek hull catches bright metallic sky highlights!
    add_light(col, "WyvernRimKey", "POINT", (-14.0, 56.0, 26.0), energy=120000.0, color=(1.00, 0.88, 0.68), size=8.0)

    sp_pts = []
    for k in range(22):
        t = (k / 21.0) * 2.0 - 1.0
        sp_pts.append((t * 240.0, 155.0 + (k % 2) * 18.0, 8.0 + (k % 3) * 12.0, 90.0 if k % 2 == 0 else -90.0))
        sp_pts.append((t * 310.0, 250.0 + (k % 2) * 24.0, 44.0 + (k % 3) * 14.0, -90.0 if k % 2 == 0 else 90.0))
    add_sculpted_airspeeder_stream(
        col, "ConcourseSkyTraffic", sp_pts,
        mc6_mats["mc6_pearl_trim"],
        pbr.get_emissive_material("Cor5_SpHead", (1.00, 0.94, 0.80), strength=15.0),
        pbr.get_emissive_material("Cor5_SpTail", (1.00, 0.30, 0.10), strength=17.0),
        scale=1.05,
    )

    # 4. Balanced Architectural Interior + Golden Exterior Sunlight!
    add_light(col, "Sun_ConcourseGold", "SUN", (-920, 520, 380), energy=5.4, color=(1.00, 0.82, 0.58), target=(0, 20, 4), angle_deg=1.15)
    add_light(col, "Sun_ConcourseSky", "SUN", (720, -350, 780), energy=1.20, color=(0.56, 0.80, 1.00), target=(0, 10, 4), angle_deg=7.0)
    # Warm architectural vaulted interior cove & chandelier fill (never washes out the bright exterior!)
    add_light(col, "IntVault_1", "POINT", (0.0, -6.5, 11.8), energy=42000.0, color=(1.00, 0.85, 0.60), size=4.2)
    add_light(col, "IntVault_2", "POINT", (0.0, +4.5, 11.8), energy=38000.0, color=(1.00, 0.86, 0.64), size=4.2)
    add_light(col, "IntCafe_Fill", "POINT", (-8.5, -4.0, 5.2), energy=14000.0, color=(1.00, 0.84, 0.56), size=2.4)
    add_light(col, "IntLounge_Fill", "POINT", (+8.0, -2.5, 5.2), energy=12000.0, color=(0.86, 0.94, 1.00), size=2.4)

    configure_cycles(sc, samples=samples, width=width, height=height, exposure=0.06)
    # Strictly human eye-level (Z = 0.22 + 1.75 = 1.97 m!) inside the terminal looking out over Coruscant!
    set_camera(sc, (0.4, -14.6, 1.97), (1.0, 95.0, 20.0), lens=18.5, clip_end=18000.0)
    out_path = os.path.join(OUT_DIR, "ecu_d5_interior_concourse_to_skyline.jpg")
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"file": out_path, "elapsed_s": round(time.time() - t0, 2)}


# ===========================================================================
# SHOT 6: HIGH-ALTITUDE (~600 m) SWEEPING POLYCENTRIC HORIZON VISTA
# ===========================================================================
def render_shot_6_polycentric_horizon(samples: int, width: int, height: int) -> dict[str, Any]:
    t0 = time.time()
    col = reset_scene()
    sc = bpy.context.scene
    setup_coruscant_sky(sc, mode="polycentric_horizon")

    mc6_mats = build_coruscant_mc6_materials(warm_luxury=True, twilight=False)
    mer_mats = build_coruscant_mer_materials(mc6_mats, water_pools=True)
    m45_mats = build_coruscant_mil45_palette()
    indc_mats = indc.build_indc_materials(theme="smog_dusk")
    rf3_mats = rf3.build_refinery_v3_materials(theme="megarefinery")
    orb3_mats = orb3.build_orb3_materials(theme="core_aerospace")
    urb_bazaar_mats = build_coruscant_urb_materials(style="working_bazaar", twilight=False)
    urb_works_mats = build_coruscant_urb_materials(style="works_industrial", twilight=True)
    gw_mats = build_coruscant_gw_materials(style="working_bazaar")
    st2_mats = st2.build_starport_town_v2_materials(theme="frontier_civic")

    mc6_cache = build_mc6_subset(mc6_mats, [
        "mc6_aspire_loop_arch_420m", "mc6_corporate_ziggurat_440m", "mc6_airfoil_blade_310m",
        "mc6_cornice_pilaster_tower_175m", "mc6_cornice_pilaster_slim_145m",
        "mc6_bevel_hood_monolith_130m", "mc6_curved_louver_wing_92m", "mc6_hooded_slate_slab_155m",
        "mc6_arcology_biodome_96m", "mc6_elevated_maglev_viaduct_64m", "mc6_unified_skyport_apron_180m",
        "mc6_double_wide_civic_plaza_hall_72m",
    ])
    m45_cache = m45.build_mil45_cache(m45_mats)
    indc_cache = build_indc_subset(indc_mats, [
        "indc_cbd_megapyramid_460m", "indc_split_foundry_tower_310m", "indc_exhaust_spire_tower_240m",
        "indc_battered_wing_monolith_150m", "indc_stepped_workers_block_96m",
        "indc_perimeter_blast_seawall_64m", "indc_heavy_transit_viaduct_64m",
    ])
    rf3_cache = build_rf3_subset(rf3_mats, [
        "rf3_cracker_monolith_150m", "rf3_smelter_bastion_96m", "rf3_straddle_gantry_crane_42m",
    ])
    orb_cache = build_orb3_subset(orb3_mats, [
        "orb3_axial_command_core_120m", "orb3_cantilever_docking_arm_80m",
        "orb3_radial_spoke_truss_140m", "orb3_capital_drydock_cradle_110m",
    ])
    urb_baz = build_urb_subset(urb_bazaar_mats, [
        "urb_courtyard_block_48m", "urb_dense_midrise_row_48m", "urb_commercial_galleria_48m",
    ])
    urb_wrk = build_urb_subset(urb_works_mats, ["urb_freight_rail_yard_48m"])
    gw_cache = build_gw_subset(gw_mats, ["gw_retaining_embankment_wall_16m"])
    st2_cache = build_st2_subset(st2_mats, ["st2_arcade_townhouse_wide_20m", "st2_control_tower_monolith_36m"])

    cap_obj = mlk.build_concord_capitol_140m(mer_mats)
    cap_mesh = cap_obj.data
    cap_mesh.use_fake_user = True
    bpy.data.objects.remove(cap_obj, do_unlink=True)

    spire_obj = mlk.build_concord_spire_540m(mer_mats)
    spire_mesh = spire_obj.data
    spire_mesh.use_fake_user = True
    bpy.data.objects.remove(spire_obj, do_unlink=True)

    # 1. Continuous Endless Planetary Crust Foundation (ZERO empty void or exposed flat plateaus!)
    add_coruscant_horizon_crust(col, "HorizonPlanetaryCrust", z_level=-52.0, span_m=24000.0)
    # Stepped regional plateau decks establishing true elevation & district relief!
    add_grooved_deck(col, "LuxuryPlateau", (-540.0, 260.0, 26.0), (800.0, 1480.0, 82.0), mc6_mats["mc6_concrete_light"], mc6_mats["mc6_brushed_champagne"], tile_m=32.0)
    add_grooved_deck(col, "StarportPlateau", (-20.0, 160.0, 12.0), (310.0, 1180.0, 68.0), m45_mats["mk_ceramic_tile"], m45_mats["mk_steel_dark"], tile_m=24.0)
    add_grooved_deck(col, "MidrisePlateau", (370.0, 80.0, 4.0), (500.0, 1180.0, 60.0), gw_mats["gw_plaza_stone"], gw_mats["gw_concrete_retaining"], tile_m=20.0)
    add_grooved_deck(col, "WorksBasinFloor", (1020.0, 320.0, -34.0), (920.0, 1800.0, 24.0), gw_mats["gw_concrete_retaining"], m45_mats["mk_steel_dark"], tile_m=28.0)
    slag_mat = pbr.get_emissive_material("Horiz_WorksSlag", (1.00, 0.36, 0.06), strength=24.0)
    add_grooved_deck(col, "WorksBasinSlag", (880.0, 280.0, -33.6), (18.0, 1200.0, 0.6), slag_mat)

    # 2. DISTRICT A (LEFT): GLEAMING IMPERIAL LUXURY SPIRE CORE (100% Continuous Architectural Podium Fabric!)
    urb_lux_mats = build_coruscant_urb_materials(style="luxury", twilight=False)
    urb_lux = build_urb_subset(urb_lux_mats, ["urb_courtyard_block_48m", "urb_commercial_galleria_48m", "urb_dense_midrise_row_48m"])
    stamp_mesh(col, spire_mesh, (-420.0, 240.0, 26.0), rot_deg=(0, 0, 18.0), scale=1.06, ground_z=False, center_xy=False, name="Horiz_ConcordSpire")
    stamp_mesh(col, cap_mesh, (-380.0, -55.0, 26.0), rot_deg=(0, 0, -14.0), scale=1.35, ground_z=False, center_xy=False, name="Horiz_SenateCapitol")
    # Fill surrounding Luxury Core base with gleaming pearl-stone gallerias & podium blocks (ZERO empty grey slab!)
    rng_l = random.Random(6011)
    for lx in range(-860, -195, 72):
        for ly in range(-420, 820, 72):
            # Keep deliberate open Senate Ceremonial Forecourt in front of the Capitol (-380, -180..-80)!
            if -455 < lx < -305 and -220 < ly < -85:
                continue
            if math.hypot(lx + 420.0, ly - 240.0) < 70.0 or math.hypot(lx + 380.0, ly + 55.0) < 88.0:
                continue
            lk_p = ["urb_commercial_galleria_48m", "urb_courtyard_block_48m", "urb_dense_midrise_row_48m"][(lx // 72 + ly // 72) % 3]
            stamp_mesh(col, urb_lux[lk_p], (float(lx), float(ly), 26.0), rot_deg=(0, 0, rng_l.choice([0, 90, 180, 270])), scale=(1.35, 1.35, rng_l.uniform(1.0, 1.6)), ground_z=False, center_xy=False, name=f"LuxBase_{lx}_{ly}")

    lux_towers = [
        ("mc6_aspire_loop_arch_420m", (-610.0, 180.0, 26.0), 22.0, 1.05),
        ("mc6_corporate_ziggurat_440m", (-295.0, 420.0, 26.0), -14.0, 1.04),
        ("mc6_airfoil_blade_310m", (-540.0, 440.0, 26.0), 34.0, 1.15),
        ("mc6_airfoil_blade_310m", (-275.0, 125.0, 26.0), -8.0, 0.96),
        ("mc6_cornice_pilaster_tower_175m", (-560.0, -110.0, 26.0), 10.0, 1.18),
        ("mc6_cornice_pilaster_slim_145m", (-470.0, -230.0, 26.0), -18.0, 1.12),
        ("mc6_bevel_hood_monolith_130m", (-255.0, -195.0, 26.0), 12.0, 1.15),
        ("mc6_arcology_biodome_96m", (-510.0, 42.0, 26.0), 0.0, 1.10),
        ("mc6_double_wide_civic_plaza_hall_72m", (-325.0, -310.0, 26.0), 0.0, 1.15),
        ("mc6_hooded_slate_slab_155m", (-695.0, 320.0, 26.0), 28.0, 1.25),
        ("mc6_curved_louver_wing_92m", (-240.0, 280.0, 26.0), -90.0, 1.20),
        ("mc6_corporate_ziggurat_440m", (-740.0, 620.0, 26.0), 15.0, 1.12),
        ("mc6_aspire_loop_arch_420m", (-460.0, 680.0, 26.0), -20.0, 1.12),
        ("mc6_cornice_pilaster_tower_175m", (-790.0, -40.0, 26.0), -22.0, 1.35),
    ]
    for li, (lk, lpos, lyaw, lsc) in enumerate(lux_towers):
        stamp_mesh(col, mc6_cache[lk], lpos, rot_deg=(0, 0, lyaw), scale=lsc, ground_z=True, name=f"HorizLux_{li}")

    # 3. DISTRICT B (CENTER): WIDE ELEVATED TRANSIT CORRIDOR & OPEN INTERMODAL STARPORT APRON!
    for my in range(-420, 960, 64):
        stamp_mesh(col, mc6_cache["mc6_elevated_maglev_viaduct_64m"], (-168.0, float(my), 36.0), rot_deg=(0, 0, 90.0), scale=1.05, ground_z=False, name=f"HorizMagSpine_{my}")
    for mx in range(-160, 600, 64):
        stamp_mesh(col, mc6_cache["mc6_elevated_maglev_viaduct_64m"], (float(mx), 285.0, 48.0), rot_deg=(0, 0, 0.0), scale=1.05, ground_z=False, name=f"HorizMagCross_{mx}")

    # Vast Open Starport Flight Apron with 4 tiled `mc6_unified_skyport_apron_180m` pads + twin carrier arms (ZERO bare grey gap!)
    stamp_mesh(col, mc6_cache["mc6_unified_skyport_apron_180m"], (-20.0, -250.0, 12.15), rot_deg=(0, 0, 180.0), scale=1.08, ground_z=False, center_xy=False, name="HorizStarportApron0")
    stamp_mesh(col, mc6_cache["mc6_unified_skyport_apron_180m"], (-20.0, -45.0, 12.2), rot_deg=(0, 0, 0.0), scale=1.08, ground_z=False, center_xy=False, name="HorizStarportApron1")
    stamp_mesh(col, mc6_cache["mc6_unified_skyport_apron_180m"], (-20.0, +145.0, 12.2), rot_deg=(0, 0, 180.0), scale=1.08, ground_z=False, center_xy=False, name="HorizStarportApron2")
    stamp_mesh(col, mc6_cache["mc6_unified_skyport_apron_180m"], (-20.0, +395.0, 12.2), rot_deg=(0, 0, 0.0), scale=1.08, ground_z=False, center_xy=False, name="HorizStarportApron3")
    stamp_mesh(col, m45_cache["m45_double_wide_carrier_arm_144m"], (+38.0, -180.0, 12.35), rot_deg=(0, 0, 0.0), ground_z=False, center_xy=False, name="HorizCarrierArm1")
    stamp_mesh(col, m45_cache["m45_double_wide_carrier_arm_144m"], (-72.0, -180.0, 12.35), rot_deg=(0, 0, 0.0), ground_z=False, center_xy=False, name="HorizCarrierArm2")
    stamp_mesh(col, st2_cache["st2_control_tower_monolith_36m"], (-115.0, +48.0, 12.0), rot_deg=(0, 0, -45.0), scale=1.65, ground_z=True, name="HorizATC")
    warm_bay = pbr.get_emissive_material("Horiz_HangarWarm", (1.00, 0.84, 0.56), strength=10.0)
    cyan_bay = pbr.get_emissive_material("Horiz_HangarCyan", (0.18, 0.90, 1.00), strength=11.0)
    amber_bay = pbr.get_emissive_material("Horiz_HangarAmber", (1.00, 0.54, 0.14), strength=10.0)
    for hi, hy in enumerate((-85.0, -15.0, +65.0, +145.0, +385.0)):
        add_open_illuminated_hangar_bay(
            col, f"HorizHangar_{hi}", (-125.0, hy, 12.0), 90.0,
            m45_mats["mk_armor_hull"], m45_mats["mk_gunmetal"], m45_mats["mk_ceramic_tile"], warm_bay, cyan_bay,
            width_x=38.0, depth_y=40.0, height_z=22.0,
        )
    # Orbital Tether Elevator Spine rising straight up through the upper atmosphere behind the Starport!
    add_orbital_tether_spine(
        col, "HorizOrbitalTether", (18.0, 740.0), z_base=-40.0, z_top=3200.0,
        orb_cache=orb_cache, steel_mat=m45_mats["mk_gunmetal"], armor_mat=m45_mats["mk_armor_hull"],
        cyan_mat=cyan_bay, amber_mat=amber_bay,
    )

    wyv = WyvernLoader(accent_tint=(0.18, 0.44, 0.72))
    wyv.place(col, (-18.0, -42.0, 12.4), yaw_deg=-25.0, scale=1.35, gear_deployed=True, label="HorizWyv_1")
    wyv.place(col, (+38.0, -240.0, 12.4), yaw_deg=180.0, scale=1.35, gear_deployed=True, label="HorizWyv_2")
    wyv.place(col, (-34.0, +135.0, 12.4), yaw_deg=42.0, scale=1.35, gear_deployed=True, label="HorizWyv_3")
    wyv.place(col, (+110.0, -260.0, 185.0), yaw_deg=-132.0, pitch_deg=-5.0, roll_deg=-18.0, scale=1.85, gear_deployed=False, label="HorizWyv_Fly1")
    wyv.place(col, (-190.0, -180.0, 265.0), yaw_deg=36.0, pitch_deg=4.0, roll_deg=14.0, scale=1.85, gear_deployed=False, label="HorizWyv_Fly2")

    # 4. DISTRICT C (FOREGROUND / CENTER-RIGHT): ORGANIC STEPPED MID-RISE COURTYARD NEIGHBORHOODS!
    # Break rectangular edge monotony with varied organic sub-district rotations, continuous foreground coverage & transitional mid-towers!
    rng_m = random.Random(6006)
    mid_keys = ["urb_courtyard_block_48m", "urb_dense_midrise_row_48m", "urb_commercial_galleria_48m"]
    for gx in range(155, 625, 58):
        for gy in range(-560, 620, 58):
            if abs(gy - 285) < 42:
                continue
            mk_id = mid_keys[(gx // 58 + gy // 58) % len(mid_keys)]
            # Organic rotated neighborhood angle in southern sub-quarter!
            base_yaw = 14.0 if (gy < -120 and gx > 320) else 0.0
            yaw = base_yaw + rng_m.choice([0.0, 90.0, 180.0, 270.0])
            sc_h = rng_m.uniform(0.85, 1.55)
            stamp_mesh(col, urb_baz[mk_id], (float(gx + rng_m.uniform(-6, 6)), float(gy + rng_m.uniform(-6, 6)), 4.0), rot_deg=(0, 0, yaw), scale=(1.15, 1.15, sc_h), ground_z=False, center_xy=False, name=f"HorizMid_{gx}_{gy}")
    # Sprinkle 6 taller working-class residential mid-rise accents stepping up organically inside the neighborhood
    for rx, ry, rsc in [(280, -80, 1.1), (470, 90, 1.0), (350, 420, 1.2), (510, -240, 0.95), (240, 180, 1.05), (440, 520, 1.15)]:
        stamp_mesh(col, indc_cache["indc_stepped_workers_block_96m"], (float(rx), float(ry), 4.0), rot_deg=(0, 0, rng_m.choice([0, 90, 180, 270])), scale=rsc, ground_z=True, name=f"MidAccent_{rx}_{ry}")
    for wy in range(-520, 680, 64):
        stamp_mesh(col, indc_cache["indc_perimeter_blast_seawall_64m"], (615.0, float(wy), -34.0), rot_deg=(0, 0, 90.0), scale=(1.0, 1.0, 1.35), ground_z=True, name=f"WorksDropWall_{wy}")

    # 5. DISTRICT D (RIGHT & FAR-RIGHT): DARK SMOKY INDUSTRIAL WORKS BASIN (RICH VARIED SILHOUETTES — NO CONE CLONES!)
    works_hero = [
        ("indc_cbd_megapyramid_460m", (1120.0, 560.0, -34.0), -18.0, 1.15),  # Only 1 hero megapyramid in mid-Works!
        ("indc_split_foundry_tower_310m", (820.0, 390.0, -34.0), 12.0, 1.22),
        ("indc_split_foundry_tower_310m", (1080.0, 210.0, -34.0), -42.0, 1.10),
        ("indc_exhaust_spire_tower_240m", (760.0, 160.0, -34.0), 34.0, 1.28),
        ("indc_exhaust_spire_tower_240m", (980.0, 240.0, -34.0), -24.0, 1.18),
        ("rf3_cracker_monolith_150m", (710.0, -65.0, -34.0), 0.0, 1.38),
        ("rf3_cracker_monolith_150m", (845.0, +45.0, -34.0), 40.0, 1.42),
        ("rf3_cracker_monolith_150m", (995.0, -85.0, -34.0), -15.0, 1.32),
        ("rf3_smelter_bastion_96m", (745.0, -210.0, -34.0), 90.0, 1.40),
        ("rf3_smelter_bastion_96m", (940.0, +340.0, -34.0), -90.0, 1.38),
        ("rf3_smelter_bastion_96m", (1120.0, -180.0, -34.0), 0.0, 1.35),
        ("indc_battered_wing_monolith_150m", (1140.0, 60.0, -34.0), 20.0, 1.32),
        ("indc_battered_wing_monolith_150m", (740.0, 520.0, -34.0), -30.0, 1.25),
        ("indc_stepped_workers_block_96m", (685.0, +270.0, -34.0), 0.0, 1.25),
    ]
    for wi, (wk, wpos, wyaw, wsc) in enumerate(works_hero):
        src = indc_cache if wk.startswith("indc_") else rf3_cache
        stamp_mesh(col, src[wk], wpos, rot_deg=(0, 0, wyaw), scale=wsc, ground_z=True, name=f"HorizWorks_{wi}")
    for gy in range(-420, 640, 96):
        stamp_mesh(col, urb_wrk["urb_freight_rail_yard_48m"], (880.0, float(gy), -34.0), rot_deg=(0, 0, 90.0), scale=1.55, ground_z=False, center_xy=False, name=f"HorizWorksRail_{gy}")
        stamp_mesh(col, urb_wrk["urb_freight_rail_yard_48m"], (1060.0, float(gy + 32), -34.0), rot_deg=(0, 0, 0.0), scale=1.55, ground_z=False, center_xy=False, name=f"HorizWorksRail2_{gy}")
        if -260 <= gy <= 300:
            stamp_mesh(col, rf3_cache["rf3_straddle_gantry_crane_42m"], (880.0, float(gy + 35), -34.0), rot_deg=(0, 0, 0.0), scale=1.45, ground_z=True, name=f"HorizWorksCrane_{gy}")

    flame_mat = pbr.get_emissive_material("Horiz_WorksFlame", (1.00, 0.44, 0.08), strength=38.0)
    for fi, (fx, fy, fz) in enumerate([(710.0, -65.0, 178.0), (845.0, +45.0, 185.0), (995.0, -85.0, 168.0), (760.0, 160.0, 268.0)]):
        bm_f = bmesh.new()
        bmesh.ops.create_cone(bm_f, cap_ends=True, cap_tris=False, segments=12, radius1=8.0, radius2=1.5, depth=34.0)
        mf = bpy.data.meshes.new(f"HorizFlame_{fi}")
        bm_f.to_mesh(mf)
        bm_f.free()
        mf.materials.append(flame_mat)
        of = bpy.data.objects.new(f"HorizFlame_{fi}", mf)
        of.location = (fx, fy, fz)
        col.objects.link(of)
        add_light(col, f"HorizWorksLight_{fi}", "POINT", (fx, fy, fz - 40.0), energy=2600000.0, color=(1.00, 0.42, 0.08), size=28.0)

    # Localized Smoky Amber Industrial Haze hovering strictly over the right-side Works Basin!
    add_volumetric_haze_box(
        col, "HorizWorksSmogCloud", (980.0, 240.0, 115.0), (820.0, 1550.0, 310.0),
        color=(0.92, 0.50, 0.22), density=0.00068, anisotropy=0.55,
    )

    # 6. 100% SEAMLESS CONTINUOUS MULTI-KILOMETER HORIZON CITYSCAPE (850+ Varied Instances — ZERO FLAT CRUST GAPS!)
    rng_bg = random.Random(6068)
    lux_bg = [
        "mc6_corporate_ziggurat_440m", "mc6_aspire_loop_arch_420m", "mc6_airfoil_blade_310m",
        "mc6_cornice_pilaster_tower_175m", "mc6_cornice_pilaster_slim_145m", "mc6_bevel_hood_monolith_130m",
        "mc6_hooded_slate_slab_155m", "mc6_curved_louver_wing_92m",
    ]
    # Rich non-repetitive industrial mix (ZERO megapyramid cone-clones in far-field — ONLY 1 extra landmark megapyramid total!)
    ind_bg = [
        "indc_split_foundry_tower_310m", "indc_exhaust_spire_tower_240m", "indc_battered_wing_monolith_150m",
        "indc_stepped_workers_block_96m", "rf3_smelter_bastion_96m", "rf3_cracker_monolith_150m",
        "indc_battered_wing_monolith_150m", "indc_split_foundry_tower_310m",
    ]
    # Add ONLY 1 extra distant Works Megapyramid landmark far back-right so silhouette stays iconic, never cloned!
    stamp_mesh(col, indc_cache["indc_cbd_megapyramid_460m"], (1850.0, 1950.0, -52.0), rot_deg=(0, 0, 28.0), scale=1.25, ground_z=True, name="FarInd_LoneMegaPyramid")

    # A. Continuous low-to-mid urban block carpet from Y = 640..5400 m so ZERO flat crust plane peeks through!
    for gx in range(-3200, 4200, 185):
        for gy in range(660, 5400, 185):
            if math.hypot(gx - 18.0, gy - 740.0) < 140.0:
                continue
            jx = gx + rng_bg.uniform(-35.0, 35.0)
            jy = gy + rng_bg.uniform(-35.0, 35.0)
            if jx > 640.0:
                k_low = "urb_freight_rail_yard_48m" if rng_bg.random() < 0.45 else "indc_stepped_workers_block_96m"
                if k_low == "urb_freight_rail_yard_48m":
                    stamp_mesh(col, urb_wrk[k_low], (jx, jy, -48.0), rot_deg=(0, 0, rng_bg.choice([0, 90])), scale=rng_bg.uniform(2.8, 3.8), ground_z=False, center_xy=False, name=f"CarpetInd_{gx}_{gy}")
                else:
                    stamp_mesh(col, indc_cache[k_low], (jx, jy, -52.0), rot_deg=(0, 0, rng_bg.choice([0, 90, 180, 270])), scale=rng_bg.uniform(1.1, 1.8), ground_z=True, name=f"CarpetInd_{gx}_{gy}")
            else:
                k_low = mid_keys[(gx + gy) % len(mid_keys)]
                src_u = urb_lux if jx < -120.0 else urb_baz
                stamp_mesh(col, src_u[k_low], (jx, jy, -42.0), rot_deg=(0, 0, rng_bg.choice([0, 90, 180, 270])), scale=(rng_bg.uniform(2.8, 3.6), rng_bg.uniform(2.8, 3.6), rng_bg.uniform(1.6, 3.2)), ground_z=False, center_xy=False, name=f"CarpetUrb_{gx}_{gy}")

    # B. Polycentric Far-Field Spire Clusters & Industrial Foundry Ridges (380 varied tall towers out to 6.0 km!)
    for bi in range(380):
        bx = rng_bg.uniform(-3800.0, 4400.0)
        by = rng_bg.uniform(680.0, 6000.0)
        if math.hypot(bx - 18.0, by - 740.0) < 160.0:
            continue
        if bx > 620.0:
            k = ind_bg[bi % len(ind_bg)]
            src = indc_cache if k.startswith("indc_") else rf3_cache
            sc_b = rng_bg.uniform(0.85, 1.55)
            stamp_mesh(col, src[k], (bx, by, -52.0), rot_deg=(0, 0, rng_bg.uniform(0, 360)), scale=sc_b, ground_z=True, name=f"FarInd_{bi}")
        else:
            cluster = 0.5 + 0.5 * math.sin(bx / 540.0 + 0.4) * math.cos(by / 620.0)
            if cluster > 0.32:
                k = lux_bg[bi % len(lux_bg)]
                sc_b = rng_bg.uniform(0.75, 1.65) * (0.72 + 0.55 * cluster)
                stamp_mesh(col, mc6_cache[k], (bx, by, -52.0), rot_deg=(0, 0, rng_bg.uniform(0, 360)), scale=sc_b, ground_z=True, name=f"FarLux_{bi}")

    # Wide Golden Planetary Horizon Atmospheric Perspective Haze starting past Y = 1350 m (melts distant miles smoothly!)
    add_volumetric_haze_box(
        col, "HorizDistanceMist", (150.0, 4100.0, 380.0), (13000.0, 5600.0, 1400.0),
        color=(0.98, 0.82, 0.58), density=0.00028, anisotropy=0.48,
    )

    sp_pts = []
    for k in range(36):
        t = (k / 35.0) * 2.0 - 1.0
        sp_pts.append((-168.0 + (k % 2) * 28.0, t * 520.0 + 180.0, 96.0 + (k % 3) * 22.0, 0.0 if k % 2 == 0 else 180.0))
        sp_pts.append((t * 680.0 + 40.0, 285.0 + (k % 2) * 24.0, 118.0 + (k % 3) * 18.0, 90.0 if k % 2 == 0 else -90.0))
    add_sculpted_airspeeder_stream(
        col, "HorizSkyTraffic", sp_pts,
        mc6_mats["mc6_pearl_trim"],
        pbr.get_emissive_material("Cor6_SpHead", (1.00, 0.94, 0.80), strength=15.0),
        pbr.get_emissive_material("Cor6_SpTail", (1.00, 0.32, 0.10), strength=17.0),
        scale=1.6,
    )

    add_light(col, "Sun_HorizGold", "SUN", (-2600, -1400, 740), energy=5.8, color=(1.00, 0.82, 0.56), target=(150, 320, 40), angle_deg=1.15)
    add_light(col, "Sun_HorizSky", "SUN", (1800, -1100, 1400), energy=1.35, color=(0.54, 0.78, 1.00), target=(150, 320, 40), angle_deg=6.5)

    configure_cycles(sc, samples=samples, width=width, height=height, exposure=0.06, volume_bounces=1)
    # Lower, more sweeping cinematic aerial perspective (`Z = 485 m`) so miles of city interlock seamlessly to the misty horizon!
    set_camera(sc, (-135.0, -860.0, 485.0), (140.0, 520.0, 95.0), lens=24.0, clip_end=26000.0)
    out_path = os.path.join(OUT_DIR, "ecu_d6_high_altitude_polycentric_horizon.jpg")
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"file": out_path, "elapsed_s": round(time.time() - t0, 2)}


# ===========================================================================
# Main CLI Driver
# ===========================================================================
SHOT_FUNCS = {
    1: ("ecu_d1_imperial_senate_grand_plaza.jpg", render_shot_1_senate_plaza),
    2: ("ecu_d2_the_works_industrial_foundry_trench.jpg", render_shot_2_the_works),
    3: ("ecu_d3_orbital_tether_mega_starport.jpg", render_shot_3_orbital_starport),
    4: ("ecu_d4_working_class_terraced_bazaar.jpg", render_shot_4_working_bazaar),
    5: ("ecu_d5_interior_concourse_to_skyline.jpg", render_shot_5_interior_concourse),
    6: ("ecu_d6_high_altitude_polycentric_horizon.jpg", render_shot_6_polycentric_horizon),
}


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Coruscant Phase 4 — 6-District Showcase Cycles Renderer")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--height", type=int, default=900)
    ap.add_argument("--shots", type=str, default="1,2,3,4,5,6")
    args = ap.parse_args(argv)

    os.makedirs(OUT_DIR, exist_ok=True)
    want = [int(s.strip()) for s in args.shots.split(",") if s.strip()]
    summary_path = os.path.join(OUT_DIR, "ecumenopolis_districts_render_summary.json")
    summary: dict[str, Any] = {"phase": 4, "samples": args.samples, "resolution": [args.width, args.height], "shots": {}}
    if os.path.isfile(summary_path):
        try:
            with open(summary_path, "r", encoding="utf-8") as fh:
                prev = json.load(fh)
            summary["shots"] = prev.get("shots", {})
        except Exception:
            pass

    for sid in want:
        if sid not in SHOT_FUNCS:
            continue
        fname, fn = SHOT_FUNCS[sid]
        print(f"[coruscant_d4] === Rendering Shot {sid}/6: {fname} ({args.width}x{args.height}, {args.samples} spp) ===", flush=True)
        res = fn(args.samples, args.width, args.height)
        summary["shots"][fname] = {"shot_id": sid, **res}
        print(f"[coruscant_d4] DONE Shot {sid}/6 -> {fname} in {res['elapsed_s']}s", flush=True)

    with open(summary_path, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(f"[coruscant_d4] Wrote summary -> {summary_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
