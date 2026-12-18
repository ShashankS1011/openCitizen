#!/usr/bin/env python3
"""Arden Realistic 50-Location Overhaul v2 — Full Scanned-PBR Visual Audit Renderer (4-Shot Cycles OptiX).

Loads FOUR ACTUAL generated `spacegame_modular_site_v2` JSON layouts straight from `Content/Places/`
covering the full 0.5x -> 12x planetary scale spread & grounded Arden visual themes, instantiates
100% REAL scanned-PBR modular kits (`groundworks_kit`, `arden_outpost_v1`, `starport_town_v2` tuned
to Concord Civic Composite, `cargo_hub_v1`, `refinery_v3`, `military_v4_5`, `micro_kit*` — ZERO clay!),
scatters native Arden regional conifer forest right up to AND *through* every site honoring the
EXACT per-footprint `clear_boxes` from each site JSON (proving zero hardcoded trees & organic landscape
flow!), grounds 171k-tri Wyvern V4.5 gunships dead-flush on landing pads, and renders 4 crisp 1600x900
Cycles OptiX + OpenImageDenoise audit shots + a 2x2 scale-comparison contact sheet into:
    SourceAssets/generated/arden/realistic_audit/

4 Audit Shots:
  1. ard_v2_1_tiny_outpost_35m.jpg         — Watchtower Six (`arden_loc_01`, 43m Alpine Relay Outpost)
  2. ard_v2_2_mid_mining_depot_150m.jpg    — Redrock Extraction Depot (`arden_loc_19`, 144m Mining Depot)
  3. ard_v2_3_huge_regional_town_420m.jpg  — Vaelen Cross (`arden_loc_35`, 416m Concord Starport Town)
  4. ard_v2_4_huge_cargo_refinery_500m.jpg — Tideforge Refinery & Quay (`arden_loc_50`, 490m Coastal Complex)
  + ard_v2_contact_sheet_2x2.jpg

ALWAYS run on live NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_arden_realistic_audit.py \\
      --sync-in Content/Places --sync-out SourceAssets/generated/arden/realistic_audit -- --samples 64
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
from pathlib import Path
from typing import Any

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Vector

THIS_DIR = Path(__file__).resolve().parent
REPO_ROOT = THIS_DIR.parents[2]
if str(THIS_DIR.parent) not in sys.path:
    sys.path.insert(0, str(THIS_DIR.parent))

from loc_kit import arden_outpost_v1_kit as ard  # noqa: E402
from loc_kit import cargo_hub_v1_kit as cg1  # noqa: E402
from loc_kit import groundworks_kit as gw  # noqa: E402
from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import micro_kit_hangar_armory as mkh  # noqa: E402
from loc_kit import micro_kit_living_civic as mkl  # noqa: E402
from loc_kit import micro_kit_variants as mkv  # noqa: E402
from loc_kit import micro_kit_variants_wave2 as mkv2  # noqa: E402
from loc_kit import military_v4_5_composer as m45  # noqa: E402
from loc_kit import military_v4_composer as m4  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import refinery_v3_kit as rf3  # noqa: E402
from loc_kit import starport_town_v2_kit as st2  # noqa: E402

REGISTRY_PATH = REPO_ROOT / "SourceAssets" / "generated" / "modular_master_registry.json"
GW_MANIFEST_PATH = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit" / "groundworks_kit" / "groundworks_kit_manifest.json"
PLACES_DIR = REPO_ROOT / "Content" / "Places"
OUT_DIR = REPO_ROOT / "SourceAssets" / "generated" / "arden" / "realistic_audit"


# ===========================================================================
# 1. Scene, OptiX Cycles & Golden-Hour Temperate Atmosphere Setup
# ===========================================================================
def clear_scene_objects(scene: bpy.types.Scene) -> None:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(scene.collection.children):
        scene.collection.children.unlink(col)
    for col in list(bpy.data.collections):
        if col.users == 0:
            bpy.data.collections.remove(col)
    for cam in list(bpy.data.cameras):
        if cam.users == 0:
            bpy.data.cameras.remove(cam)
    for lgt in list(bpy.data.lights):
        if lgt.users == 0:
            bpy.data.lights.remove(lgt)


def configure_cycles(
    scene: bpy.types.Scene,
    *,
    samples: int = 64,
    width: int = 1600,
    height: int = 900,
    exposure: float = 0.08,
) -> dict[str, Any]:
    info = pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.018
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.sample_clamp_indirect = 8.0
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    return info


def setup_arden_atmosphere(
    scene: bpy.types.Scene,
    *,
    sun_elev_deg: float,
    sun_azim_deg: float,
    sun_energy: float = 5.4,
    sky_strength: float = 0.085,
) -> None:
    """Physically-based Rayleigh/Ozone temperate mountain sky (calibrated for Blender 5.2 radiometric scale!)
    plus rich warm golden-hour sunlight so lush Arden greens, concrete PBR & blue ocean reflections sing!
    """
    world = bpy.data.worlds.new("ArdenV2Sky")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = sky_strength

    sky = nt.nodes.new("ShaderNodeTexSky")
    for cand in ("MULTIPLE_SCATTERING", "NISHITA", "HOSEK_WILKIE"):
        try:
            sky.sky_type = cand
            break
        except TypeError:
            continue
    if hasattr(sky, "sun_disc"):
        sky.sun_disc = False
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(sun_elev_deg)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(sun_azim_deg + 90.0)
    if hasattr(sky, "altitude"):
        sky.altitude = 600.0
    if hasattr(sky, "air_density"):
        sky.air_density = 1.15
    if hasattr(sky, "dust_density"):
        sky.dust_density = 0.65
    if hasattr(sky, "ozone_density"):
        sky.ozone_density = 3.2

    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 1.15
    hsv.inputs["Value"].default_value = 1.0
    nt.links.new(sky.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_data = bpy.data.lights.new("ArdenSun", type="SUN")
    sun_data.energy = sun_energy
    sun_data.color = (1.0, 0.90, 0.74)
    sun_data.angle = math.radians(1.15)
    sun_obj = bpy.data.objects.new("ArdenSun", sun_data)
    elev = math.radians(sun_elev_deg)
    azim = math.radians(sun_azim_deg)
    sun_dir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), math.sin(elev)))
    sun_obj.rotation_euler = (-sun_dir).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(sun_obj)


def set_camera(
    scene: bpy.types.Scene,
    eye: tuple[float, float, float],
    target: tuple[float, float, float],
    *,
    lens: float = 28.0,
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("AuditCam")
    cam_data.lens = float(lens)
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.25
    cam_data.clip_end = 4800.0
    cam_obj = bpy.data.objects.new("AuditCam", cam_data)
    cam_obj.location = Vector(eye)
    cam_obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


# ===========================================================================
# 2. Natural Arden Landscape Terrain (Continues RIGHT THROUGH Every Site!)
# ===========================================================================
def _smoothstep(e0: float, e1: float, x: float) -> float:
    if abs(e1 - e0) < 1e-6:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def make_arden_landscape_material(biome: str) -> bpy.types.Material:
    """Rich natural Arden temperate meadow/forest/granite shader with ZERO artificial blank circle."""
    mat_name = f"MAT_ArdenV2Landscape_{biome}"
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.88
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.24
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    mats_meta = pbr.list_available_materials()
    rock_maps = mats_meta.get("cliff_rock", {}).get("maps", {})

    def _box_rock(key: str, cs: str, scale: float):
        rel = rock_maps.get(key)
        if not rel:
            return None
        path = pbr.PBR_LIB_DIR / rel
        if not path.exists():
            return None
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (scale, scale, scale)
        nt.links.new(geom.outputs["Position"], mp.inputs["Vector"])
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = pbr._load_image_cached(path, colorspace=cs)
        tex.projection = "BOX"
        tex.projection_blend = 0.28
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        return tex

    rc_macro = _box_rock("col", "sRGB", 0.028)
    rc_det = _box_rock("col", "sRGB", 0.14)
    rd_macro = _box_rock("disp", "Non-Color", 0.028)
    rd_det = _box_rock("disp", "Non-Color", 0.14)

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.025
    n_macro.inputs["Detail"].default_value = 8.0
    n_macro.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 0.55
    n_micro.inputs["Detail"].default_value = 10.0
    n_micro.inputs["Roughness"].default_value = 0.72
    nt.links.new(geom.outputs["Position"], n_micro.inputs["Vector"])

    # Natural lush temperate greens & rocky granite tones continuing RIGHT UP TO every curb & wall!
    palettes = {
        "alpine_outpost": ((0.032, 0.068, 0.026, 1.0), (0.068, 0.090, 0.038, 1.0), (0.34, 0.36, 0.40)),
        "valley_mining":  ((0.034, 0.074, 0.024, 1.0), (0.072, 0.098, 0.036, 1.0), (0.40, 0.35, 0.30)),
        "meadow_town":    ((0.030, 0.082, 0.022, 1.0), (0.068, 0.116, 0.034, 1.0), (0.38, 0.39, 0.37)),
        "coastal_harbor": ((0.032, 0.078, 0.025, 1.0), (0.070, 0.110, 0.035, 1.0), (0.40, 0.39, 0.36)),
    }
    grass_a, grass_b, rock_tint = palettes.get(biome, palettes["meadow_town"])

    mix_grass = nt.nodes.new("ShaderNodeMix")
    mix_grass.data_type = "RGBA"
    mix_grass.inputs["A"].default_value = grass_a
    mix_grass.inputs["B"].default_value = grass_b
    nt.links.new(n_macro.outputs["Fac"], mix_grass.inputs["Factor"])

    if rc_macro is not None and rc_det is not None:
        rock_mix = pbr._mix_rgba(nt, "MIX", 0.45, rc_macro.outputs["Color"], rc_det.outputs["Color"])
        rock_sock = pbr._mix_rgba(nt, "MULTIPLY", 1.0, rock_mix, rock_tint)
    else:
        rock_sock = (*rock_tint, 1.0)

    slope_ramp = nt.nodes.new("ShaderNodeValToRGB")
    slope_ramp.color_ramp.elements[0].position = 0.78 if biome in ("alpine_outpost", "valley_mining") else 0.74
    slope_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    slope_ramp.color_ramp.elements[1].position = 0.95 if biome in ("alpine_outpost", "valley_mining") else 0.92
    slope_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(sep_n.outputs["Z"], slope_ramp.inputs["Fac"])

    mix_rock = nt.nodes.new("ShaderNodeMix")
    mix_rock.data_type = "RGBA"
    nt.links.new(slope_ramp.outputs["Color"], mix_rock.inputs["Factor"])
    nt.links.new(mix_grass.outputs["Result"], mix_rock.inputs["A"])
    if isinstance(rock_sock, tuple):
        mix_rock.inputs["B"].default_value = rock_sock
    else:
        nt.links.new(rock_sock, mix_rock.inputs["B"])

    surf_col = mix_rock.outputs["Result"]
    if biome == "coastal_harbor":
        shore_mr = nt.nodes.new("ShaderNodeMapRange")
        shore_mr.clamp = True
        shore_mr.inputs["From Min"].default_value = -4.0
        shore_mr.inputs["From Max"].default_value = -0.6
        shore_mr.inputs["To Min"].default_value = 0.82
        shore_mr.inputs["To Max"].default_value = 0.0
        nt.links.new(sep_p.outputs["Z"], shore_mr.inputs["Value"])
        mix_shore = nt.nodes.new("ShaderNodeMix")
        mix_shore.data_type = "RGBA"
        mix_shore.inputs["B"].default_value = (0.11, 0.10, 0.085, 1.0)
        nt.links.new(shore_mr.outputs["Result"], mix_shore.inputs["Factor"])
        nt.links.new(surf_col, mix_shore.inputs["A"])
        surf_col = mix_shore.outputs["Result"]

    mix_det = nt.nodes.new("ShaderNodeMix")
    mix_det.data_type = "RGBA"
    mix_det.blend_type = "MULTIPLY"
    mix_det.inputs["Factor"].default_value = 0.34
    nt.links.new(surf_col, mix_det.inputs["A"])
    nt.links.new(n_micro.outputs["Color"], mix_det.inputs["B"])
    nt.links.new(mix_det.outputs["Result"], bsdf.inputs["Base Color"])

    normal_sock = None
    if rd_macro is not None:
        b1 = nt.nodes.new("ShaderNodeBump")
        b1.inputs["Strength"].default_value = 0.65
        b1.inputs["Distance"].default_value = 0.85
        nt.links.new(rd_macro.outputs["Color"], b1.inputs["Height"])
        normal_sock = b1.outputs["Normal"]
    if rd_det is not None:
        b2 = nt.nodes.new("ShaderNodeBump")
        b2.inputs["Strength"].default_value = 0.52
        b2.inputs["Distance"].default_value = 0.25
        nt.links.new(rd_det.outputs["Color"], b2.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, b2.inputs["Normal"])
        normal_sock = b2.outputs["Normal"]
    b3 = nt.nodes.new("ShaderNodeBump")
    b3.inputs["Strength"].default_value = 0.36
    b3.inputs["Distance"].default_value = 0.20
    nt.links.new(n_micro.outputs["Fac"], b3.inputs["Height"])
    if normal_sock is not None:
        nt.links.new(normal_sock, b3.inputs["Normal"])
    nt.links.new(b3.outputs["Normal"], bsdf.inputs["Normal"])

    mat.use_fake_user = True
    return mat


def make_water_material() -> bpy.types.Material:
    mat_name = "MAT_ArdenV2OceanWater"
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(mat_name)
    if mat.node_tree is None:
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.008, 0.048, 0.088, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.045
    bsdf.inputs["IOR"].default_value = 1.333
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.85
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    w_swell = nt.nodes.new("ShaderNodeTexNoise")
    w_swell.inputs["Scale"].default_value = 0.042
    w_swell.inputs["Detail"].default_value = 6.0
    w_swell.inputs["Roughness"].default_value = 0.58
    nt.links.new(geom.outputs["Position"], w_swell.inputs["Vector"])
    w_rip = nt.nodes.new("ShaderNodeTexNoise")
    w_rip.inputs["Scale"].default_value = 0.36
    w_rip.inputs["Detail"].default_value = 8.0
    w_rip.inputs["Roughness"].default_value = 0.62
    nt.links.new(geom.outputs["Position"], w_rip.inputs["Vector"])
    b1 = nt.nodes.new("ShaderNodeBump")
    b1.inputs["Strength"].default_value = 0.14
    b1.inputs["Distance"].default_value = 0.28
    nt.links.new(w_swell.outputs["Fac"], b1.inputs["Height"])
    b2 = nt.nodes.new("ShaderNodeBump")
    b2.inputs["Strength"].default_value = 0.09
    b2.inputs["Distance"].default_value = 0.08
    nt.links.new(w_rip.outputs["Fac"], b2.inputs["Height"])
    nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])
    nt.links.new(b2.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.use_fake_user = True
    return mat


def _ridged_mountain(x: float, y: float) -> float:
    """Crisp multi-octave ridged alpine/foothill heightfield (ZERO pillowy smooth sine blobs!)."""
    # Domain-warp slightly so ridges curve organically like eroded mountain ranges
    wx = x + 36.0 * math.sin(y * 0.0055 + 0.4)
    wy = y + 36.0 * math.cos(x * 0.0052 - 0.8)
    r1 = 1.0 - abs(math.sin(wx * 0.0044 + wy * 0.0028 + 0.6))
    r2 = 1.0 - abs(math.sin(wx * 0.0092 - wy * 0.0074 + 1.9))
    r3 = 1.0 - abs(math.sin(wx * 0.0190 + wy * 0.0165 - 0.5))
    r4 = 1.0 - abs(math.cos(wx * 0.0390 - wy * 0.0310 + 1.1))
    ridge = (r1 ** 1.8) * 34.0 + (r2 ** 2.0) * 18.0 + (r3 ** 2.1) * 7.5 + (r4 ** 2.0) * 2.8
    # Broad valley undulation
    broad = 12.0 * math.sin(wx * 0.0031 - 0.4) * math.cos(wy * 0.0029 + 0.7)
    return ridge + broad


def build_sculpted_terrain(scene: bpy.types.Scene, shot_kind: str) -> bpy.types.Object:
    """Sculpts natural ridged Arden terrain that smoothly cradles our stepped retaining terraces!"""
    if shot_kind == "alpine_outpost":
        extent, grid_n = 280.0, 180
    elif shot_kind == "valley_mining":
        extent, grid_n = 520.0, 190
    else:
        extent, grid_n = 1200.0, 210

    mesh = bpy.data.meshes.new(f"ArdenV2Terrain_{shot_kind}")
    bm = bmesh.new()
    step = (2.0 * extent) / grid_n
    verts = []

    for iy in range(grid_n + 1):
        row = []
        y = -extent + iy * step
        for ix in range(grid_n + 1):
            x = -extent + ix * step
            r = math.hypot(x, y)
            rmtn = _ridged_mountain(x, y)
            micro_rock = 1.8 * (1.0 - abs(math.sin(x * 0.055 + y * 0.048)))

            if shot_kind == "alpine_outpost":
                # Watchtower Six (arden_loc_01): rocky mountain shelf rising North (+Y), gentle slope South/West
                ridge_north = _smoothstep(2.0, 14.0, y) * 3.15 + _smoothstep(14.0, 56.0, y) * (15.0 + micro_rock * 2.4)
                ridge_east = _smoothstep(18.0, 68.0, x) * (12.0 + micro_rock * 2.0)
                slope_west = -_smoothstep(-20.0, -64.0, x) * (13.0 + micro_rock * 1.4)
                slope_south = -_smoothstep(-32.0, -76.0, y) * (11.0 + micro_rock * 1.2)
                outer = _smoothstep(30.0, 96.0, r) * (rmtn * 0.55)
                z = -0.26 + ridge_north + ridge_east + slope_west + slope_south + outer
                # Keep pad terrace & gravel approach corridor cleanly graded below Z=-0.34 so gravel track reads crisply!
                pad_clear = (1.0 - _smoothstep(12.0, 18.0, math.hypot(x + 10.0, y + 4.0)))
                z = min(z, -0.34) * pad_clear + z * (1.0 - pad_clear)
                road_clear = (1.0 - _smoothstep(4.5, 9.0, abs(x + 10.5))) * (1.0 - _smoothstep(15.0, 22.0, abs(y + 22.0)))
                z = min(z, -0.34) * road_clear + z * (1.0 - road_clear)
                # Keep upper concrete terrace cleanly clear below Z=+3.08 inside X=[-7..+16], Y=[1..12]
                in_ut = (1.0 - _smoothstep(11.5, 14.5, abs(x - 4.5))) * (1.0 - _smoothstep(5.5, 8.0, abs(y - 6.8)))
                z = min(z, 3.08) * in_ut + z * (1.0 - in_ut)

            elif shot_kind == "valley_mining":
                # Redrock Extraction Depot (arden_loc_19): stepped mountain valley basin!
                upper_bench = _smoothstep(7.0, 14.0, y) * 3.52
                rear_hills = _smoothstep(58.0, 165.0, y) * (24.0 + rmtn * 0.72 + micro_rock * 2.2)
                outer = _smoothstep(82.0, 210.0, r) * (rmtn * 0.72 + micro_rock * 1.5)
                z = -0.18 + upper_bench + rear_hills + outer
                lo_zone = (1.0 - _smoothstep(68.0, 84.0, abs(x))) * (1.0 - _smoothstep(-58.0, -70.0, y)) * (1.0 - _smoothstep(4.0, 10.0, y))
                z = (-0.18) * lo_zone + z * (1.0 - lo_zone)
                hi_zone = (1.0 - _smoothstep(48.0, 64.0, abs(x))) * (1.0 - _smoothstep(22.0, 29.0, abs(y - 34.0)))
                z = min(z, 3.35) * hi_zone + z * (1.0 - hi_zone)

            elif shot_kind == "meadow_town":
                # Vaelen Cross (arden_loc_35): broad lush temperate basin with crisp ridged alpine backdrop!
                east_terrace = _smoothstep(96.0, 108.0, x) * 3.52
                east_ridge = _smoothstep(186.0, 380.0, x) * (22.0 + rmtn * 0.95)
                outer = _smoothstep(205.0, 460.0, r) * (rmtn * 1.05)
                z = -0.18 + east_terrace + east_ridge + outer
                grid_zone = (1.0 - _smoothstep(152.0, 182.0, abs(x + 25.0))) * (1.0 - _smoothstep(138.0, 172.0, abs(y)))
                z = (z * (1.0 - grid_zone) + (-0.18) * grid_zone) if x < 98.0 else z
                ut_zone = (1.0 - _smoothstep(40.0, 52.0, abs(x - 144.0))) * (1.0 - _smoothstep(86.0, 106.0, abs(y)))
                z = min(z, 3.38) * ut_zone + z * (1.0 - ut_zone)

            else:
                # Tideforge Refinery & Quay (arden_loc_50): Engineered seawall along X=-134 (|Y|<=144),
                # natural rocky bay curving organically beyond the quay flanks, ridged mountains inland!
                out_quay = _smoothstep(140.0, 210.0, abs(y))
                natural_curve = 38.0 * math.sin(y * 0.0085 + 0.5) - 22.0 * abs(math.cos(y * 0.017))
                shore = -134.0 * (1.0 - out_quay) + (-148.0 + natural_curve) * out_quay
                if x < shore:
                    sea_t = _smoothstep(shore, shore - 85.0, x)
                    z = -0.35 * (1.0 - sea_t) + (-20.0 + rmtn * 0.08) * sea_t
                else:
                    upper = _smoothstep(96.0, 108.0, x) * 3.52
                    inland = _smoothstep(235.0, 440.0, x) * (26.0 + rmtn * 1.05)
                    outer = _smoothstep(250.0, 510.0, r) * (max(0.0, rmtn) * 0.90)
                    z = -0.18 + upper + inland + outer
                    yard = (1.0 - _smoothstep(118.0, 136.0, abs(x + 15.0))) * (1.0 - _smoothstep(144.0, 172.0, abs(y)))
                    if x < 98.0:
                        z = z * (1.0 - yard) + (-0.18) * yard
                    ut = (1.0 - _smoothstep(60.0, 76.0, abs(x - 164.0))) * (1.0 - _smoothstep(126.0, 152.0, abs(y)))
                    z = min(z, 3.38) * ut + z * (1.0 - ut)

            row.append(bm.verts.new((x, y, z)))
        verts.append(row)

    for iy in range(grid_n):
        for ix in range(grid_n):
            bm.faces.new((verts[iy][ix], verts[iy][ix + 1], verts[iy + 1][ix + 1], verts[iy + 1][ix]))
    bm.normal_update()
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(f"ArdenV2Terrain_{shot_kind}", mesh)
    obj.data.materials.append(make_arden_landscape_material(shot_kind))
    scene.collection.objects.link(obj)

    if shot_kind == "coastal_harbor":
        w_mesh = bpy.data.meshes.new("ArdenV2Ocean")
        w_bm = bmesh.new()
        bmesh.ops.create_grid(w_bm, x_segments=8, y_segments=8, size=extent * 1.6)
        w_bm.to_mesh(w_mesh)
        w_bm.free()
        w_obj = bpy.data.objects.new("ArdenV2Ocean", w_mesh)
        w_obj.location = Vector((-extent * 0.42, 0.0, -2.8))
        w_obj.data.materials.append(make_water_material())
        scene.collection.objects.link(w_obj)

    return obj


# ===========================================================================
# 3. 100% Scanned-PBR Modular Kit Library + Arden Visual Theme Overrides!
# ===========================================================================
def build_arden_concord_civic_st2_materials() -> dict[str, bpy.types.Material]:
    """Overrides starport_town_v2 from desert sandstone into Arden Concord Civic Composite
    (cool matte limestone-concrete + slate-blue brushed titanium + crisp dark glass — ZERO desert adobe!).
    """
    mats = st2.build_starport_town_v2_materials("frontier_civic")
    pfx = "ARD_CONCORD_ST2"

    # Matte warm-limestone / off-white architectural concrete cladding (ZERO beige desert adobe!)
    mats["st2_sandstone_conc"] = gw._make_gw_world_pbr(
        f"{pfx}_civic_concrete", "concrete_brutalist",
        tint=(0.74, 0.75, 0.76), macro_scale=0.11, detail_scale=0.36, detail_blend=0.50,
        metallic=0.0, rough_lo=0.56, rough_hi=0.88, bump_strength=0.78, bump_distance=0.075,
        moss_amount=0.14, rain_streak=0.16, ao_distance=2.2, ao_strength=0.64, edge_wear=0.22,
        desat_raw=0.28, val_boost=1.28,
    )
    mats["mk_concrete"] = gw._make_gw_world_pbr(
        f"{pfx}_mk_concrete", "concrete_brutalist",
        tint=(0.64, 0.66, 0.68), macro_scale=0.12, detail_scale=0.38, detail_blend=0.50,
        metallic=0.0, rough_lo=0.60, rough_hi=0.90, bump_strength=0.84, bump_distance=0.08,
        moss_amount=0.18, rain_streak=0.18, ao_distance=2.0, ao_strength=0.66, edge_wear=0.26,
        desat_raw=0.30, val_boost=1.22,
    )
    mats["st2_plaster_warm"] = gw._make_gw_world_pbr(
        f"{pfx}_plaster_limestone", "interior_plaster",
        tint=(0.82, 0.83, 0.84), macro_scale=0.16, detail_scale=0.46, detail_blend=0.44,
        metallic=0.02, rough_lo=0.42, rough_hi=0.74, bump_strength=0.52, bump_distance=0.04,
        moss_amount=0.08, rain_streak=0.10, ao_distance=1.8, ao_strength=0.52, edge_wear=0.14,
        desat_raw=0.24, val_boost=1.18,
    )
    # Slate-blue brushed titanium framing & aerodynamic hoods
    mats["st2_slate_titanium"] = gw._make_gw_world_pbr(
        f"{pfx}_slate_titanium", "brushed_titanium",
        tint=(0.24, 0.32, 0.42), macro_scale=0.16, detail_scale=0.46, detail_blend=0.34,
        metallic=0.78, rough_lo=0.26, rough_hi=0.58, rough_bias=-0.06, bump_strength=0.58, bump_distance=0.04,
        moss_amount=0.04, rain_streak=0.08, ao_distance=1.8, ao_strength=0.58, edge_wear=0.36,
        desat_raw=0.20, val_boost=2.05, is_metal=True,
    )
    mats["st2_gunmetal_forged"] = gw._make_gw_world_pbr(
        f"{pfx}_gunmetal", "brushed_titanium",
        tint=(0.14, 0.18, 0.23), macro_scale=0.18, detail_scale=0.52, detail_blend=0.34,
        metallic=0.84, rough_lo=0.28, rough_hi=0.62, rough_bias=-0.04, bump_strength=0.62, bump_distance=0.04,
        moss_amount=0.04, rain_streak=0.08, ao_distance=1.6, ao_strength=0.60, edge_wear=0.40,
        desat_raw=0.18, val_boost=1.90, is_metal=True,
    )
    # Replace arid ochre/terracotta accents with Concord slate-teal & crisp titanium trim
    mats["st2_accent_ochre"] = gw._make_gw_world_pbr(
        f"{pfx}_accent_slate_blue", "painted_steel",
        tint=(0.18, 0.36, 0.48), macro_scale=0.22, detail_scale=0.56, detail_blend=0.40,
        metallic=0.32, rough_lo=0.36, rough_hi=0.70, bump_strength=0.54, bump_distance=0.035,
        moss_amount=0.04, rain_streak=0.06, ao_distance=1.4, ao_strength=0.48, edge_wear=0.28,
        desat_raw=0.22, val_boost=1.65,
    )
    mats["st2_accent_teal"] = gw._make_gw_world_pbr(
        f"{pfx}_accent_teal", "painted_steel",
        tint=(0.14, 0.42, 0.46), macro_scale=0.22, detail_scale=0.56, detail_blend=0.40,
        metallic=0.28, rough_lo=0.36, rough_hi=0.70, bump_strength=0.52, bump_distance=0.035,
        moss_amount=0.04, rain_streak=0.06, ao_distance=1.4, ao_strength=0.46, edge_wear=0.26,
        desat_raw=0.22, val_boost=1.65,
    )
    mats["st2_paver_stone"] = gw._make_gw_world_pbr(
        f"{pfx}_paver_stone", "sandstone_block",
        tint=(0.54, 0.56, 0.56), macro_scale=0.14, detail_scale=0.42, detail_blend=0.50,
        metallic=0.0, rough_lo=0.58, rough_hi=0.90, bump_strength=0.88, bump_distance=0.07,
        moss_amount=0.16, rain_streak=0.10, ao_distance=1.8, ao_strength=0.62, edge_wear=0.20,
        desat_raw=0.28, val_boost=1.15,
    )
    mats["st2_corrugated_trim"] = gw._make_gw_world_pbr(
        f"{pfx}_slate_corrugated", "brushed_titanium",
        tint=(0.30, 0.34, 0.38), macro_scale=0.20, detail_scale=0.54, detail_blend=0.38,
        metallic=0.72, rough_lo=0.34, rough_hi=0.68, bump_strength=0.70, bump_distance=0.05,
        moss_amount=0.06, rain_streak=0.10, ao_distance=1.6, ao_strength=0.58, edge_wear=0.36,
        desat_raw=0.20, val_boost=1.95, is_metal=True,
    )
    for m in mats.values():
        m.use_fake_user = True
    return mats


def build_arden_mil45_palette() -> dict[str, bpy.types.Material]:
    """Temperate Arden Heavy Concrete & Gunmetal palette for military_v4_5 (ZERO snow!)."""
    mats = m45.build_mil45_palette()
    pfx = "ARD_V2_MIL45"
    mats["mk_concrete"] = m45._make_world_triplanar_pbr(
        f"{pfx}_concrete", "concrete_brutalist",
        tint=(0.40, 0.42, 0.44), macro_scale=0.105, detail_scale=0.34, detail_blend=0.54,
        metallic=0.0, rough_lo=0.64, rough_hi=0.95, rough_bias=0.02,
        normal_strength=1.35, bump_strength=0.98, bump_distance=0.13,
        streak_amount=0.22, snow_amount=0.0, ao_distance=3.2, ao_strength=0.74, edge_wear=0.36, is_metal=False,
    )
    mats["mk_armor_hull"] = m45._make_world_triplanar_pbr(
        f"{pfx}_armor", "brushed_titanium",
        tint=(0.28, 0.32, 0.35), macro_scale=0.14, detail_scale=0.38, detail_blend=0.24,
        metallic=0.70, rough_lo=0.30, rough_hi=0.70, rough_bias=-0.06,
        normal_strength=1.18, bump_strength=0.80, bump_distance=0.06,
        streak_amount=0.08, snow_amount=0.0, ao_distance=2.2, ao_strength=0.68, edge_wear=0.44, is_metal=True,
    )
    mats["mk_gunmetal"] = m45._make_world_triplanar_pbr(
        f"{pfx}_gunmetal", "brushed_titanium",
        tint=(0.16, 0.19, 0.22), macro_scale=0.16, detail_scale=0.44, detail_blend=0.24,
        metallic=0.84, rough_lo=0.26, rough_hi=0.64, rough_bias=-0.08,
        normal_strength=1.10, bump_strength=0.74, bump_distance=0.055,
        streak_amount=0.06, snow_amount=0.0, ao_distance=2.0, ao_strength=0.64, edge_wear=0.48, is_metal=True,
    )
    for m in mats.values():
        m.use_fake_user = True
    return mats


class RealisticPBRMeshLibrary:
    """Builds and caches 100% real scanned-PBR Mesh datablocks (ZERO clay fallbacks!)."""

    def __init__(self) -> None:
        self.reg_by_id: dict[str, dict[str, Any]] = {}
        raw = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        for kit in raw["modular_kits"]:
            for p in kit["parts"]:
                self.reg_by_id[p["id"]] = {"culture": kit["culture"], **p}
        gw_man = json.loads(GW_MANIFEST_PATH.read_text(encoding="utf-8"))
        for p in gw_man["parts"]:
            self.reg_by_id[p["id"]] = {"culture": "groundworks_kit", **p}

        self.caches: dict[str, dict[str, bpy.types.Mesh]] = {}
        self.variant_mats: dict[str, dict[str, bpy.types.Material]] = {}
        self.variant_meshes: dict[str, bpy.types.Mesh] = {}
        self.clay_fallbacks = 0

    def _mark_persistent(self, mesh_dict: dict[str, bpy.types.Mesh]) -> None:
        for mesh in mesh_dict.values():
            mesh.use_fake_user = True
            for mat in mesh.materials:
                if mat is not None:
                    mat.use_fake_user = True

    def ensure_kit(self, culture: str, needed_ids: list[str] | None = None) -> None:
        if culture in ("micro_kit_variants", "micro_kit_variants_w2"):
            return
        existing = self.caches.get(culture)
        if existing is not None:
            if not needed_ids or all(pid in existing for pid in needed_ids):
                return
        missing_ids = None
        if needed_ids:
            missing_ids = [pid for pid in needed_ids if pid not in (existing or {})]
            if not missing_ids:
                return
        t0 = time.time()
        if culture == "groundworks_kit":
            mats = gw.build_groundworks_materials()
            res = gw.build_groundworks_kit_cache(mats, export_dir=None, verbose=False)
            built = res[0]
        elif culture == "arden_outpost_v1":
            mats = ard.build_arden_palette("morning")
            res = ard.build_arden_kit_cache(mats, export_dir=None, verbose=False)
            built = res[0] if isinstance(res, tuple) else res
        elif culture == "starport_town_v2":
            mats = build_arden_concord_civic_st2_materials()
            res = st2.build_starport_town_v2_kit_cache(mats, export_dir=None, verbose=False)
            built = res[0] if isinstance(res, tuple) else res
        elif culture == "cargo_hub_v1":
            mats = cg1.build_cargo_hub_v1_materials("harbor_port")
            res = cg1.build_cargo_hub_v1_kit_cache(mats, export_dir=None, verbose=False)
            built = res[0] if isinstance(res, tuple) else res
        elif culture == "refinery_v3":
            mats = rf3.build_refinery_v3_materials("megarefinery")
            res = rf3.build_refinery_v3_kit_cache(mats, export_dir=None, verbose=False)
            built = res[0] if isinstance(res, tuple) else res
        elif culture == "military_v4_5":
            mats = build_arden_mil45_palette()
            built = m45.build_mil45_cache(mats, export_dir=None)
        elif culture == "micro_kit":
            mats = mk.build_theme_materials(
                "biodome_colony", climate="temperate", climate_amount=0.20, wealth=0.76, wear=0.28,
            )
            built = mk.build_micro_kit_cache(mats, part_ids=missing_ids, export_dir=None, verbose=False)
        elif culture == "micro_kit_frontier":
            mats = mkf.build_theme_materials(
                "biodome_colony", climate="temperate", climate_amount=0.24, wealth=0.72, wear=0.30,
            )
            built = mkf.build_micro_kit_frontier_cache(mats, part_ids=missing_ids, export_dir=None, verbose=False)
        elif culture == "micro_kit_living_civic":
            built = mkl.build_living_civic_cache(part_ids=missing_ids, export_dir=None, verbose=False)
        elif culture == "micro_kit_hangar_armory":
            built = mkh.build_hangar_armory_cache(part_ids=missing_ids, export_dir=None, verbose=False)
        else:
            built = {}

        self._mark_persistent(built)
        self.caches.setdefault(culture, {}).update(built)
        print(f"  [PBR-KIT] Built '{culture}' (+{len(built)} meshes, total={len(self.caches[culture])}) in {time.time() - t0:.1f}s", flush=True)

    def _get_variant_mesh(self, pid: str, *, wave2: bool = False) -> bpy.types.Mesh:
        if pid in self.variant_meshes:
            return self.variant_meshes[pid]
        if "military_v4_5" in self.caches and pid in self.caches["military_v4_5"]:
            m = self.caches["military_v4_5"][pid]
            self.variant_meshes[pid] = m
            return m
        if wave2 or pid in mkv2.VARIANT_W2_BY_ID:
            spec = mkv2.VARIANT_W2_BY_ID[pid]
            cult = spec["culture"]
            mat_key = f"w2_{cult}"
            if mat_key not in self.variant_mats:
                self.variant_mats[mat_key] = mkv2.build_variant_materials_w2(cult)
                for mat in self.variant_mats[mat_key].values():
                    mat.use_fake_user = True
            vb = mkv2.VariantBuilderW2(pid)
            spec["builder"](vb)
            mesh = vb.finish(self.variant_mats[mat_key])
        else:
            spec = mkv.VARIANT_BY_ID[pid]
            cult = spec["culture"]
            if cult not in self.variant_mats:
                self.variant_mats[cult] = mkv.build_variant_materials(cult)
                for mat in self.variant_mats[cult].values():
                    mat.use_fake_user = True
            vb = mkv.VariantBuilder(pid)
            spec["builder"](vb)
            mesh = vb.finish(self.variant_mats[cult])
        mesh.use_fake_user = True
        for mat in mesh.materials:
            if mat is not None:
                mat.use_fake_user = True
        self.variant_meshes[pid] = mesh
        return mesh

    def get_mesh(self, pid: str) -> bpy.types.Mesh:
        cult = self.reg_by_id[pid]["culture"]
        if cult == "micro_kit_variants":
            return self._get_variant_mesh(pid, wave2=False)
        if cult == "micro_kit_variants_w2":
            return self._get_variant_mesh(pid, wave2=True)
        if cult not in self.caches or pid not in self.caches[cult]:
            self.ensure_kit(cult, [pid])
        if pid in self.caches.get(cult, {}):
            return self.caches[cult][pid]
        raise RuntimeError(f"STRICT PBR CHECK FAILED: '{pid}' (culture='{cult}') missing from PBR cache!")


# ===========================================================================
# 4. Wyvern V4.5 Hero Ship + Native Regional Biome Tree Scatter (Respects clear_boxes!)
# ===========================================================================
class WyvernArdenCache(m4.WyvernFleetCache):
    def _get_wyvern_mat(self, slot_name: str) -> bpy.types.Material:
        key = f"ARDV2_Wyvern_{slot_name}"
        existing = bpy.data.materials.get(key)
        if existing is not None:
            return existing
        s = slot_name.lower().split(".")[0]
        if s == "hull_primary":
            mat = pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.66, 0.70, 0.75), climate="none", climate_amount=0.0,
                wealth=0.92, wear=0.18, uv_scale=0.65, triplanar=True, rough_bias=-0.08, metallic_override=0.45, bump_strength=0.22,
            )
        elif s in ("hull_secondary", "interior_panel"):
            mat = pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.24, 0.28, 0.34), climate="none", climate_amount=0.0,
                wealth=0.90, wear=0.22, uv_scale=0.70, triplanar=True, rough_bias=-0.04, metallic_override=0.72, bump_strength=0.28,
            )
        elif s == "hull_accent":
            mat = pbr.get_layered_material(
                key, "painted_steel", tint=(0.86, 0.32, 0.08), climate="none", climate_amount=0.0,
                wealth=0.92, wear=0.18, uv_scale=0.80, triplanar=True, rough_bias=-0.04, metallic_override=0.22, bump_strength=0.24,
            )
        else:
            mat = super()._get_wyvern_mat(slot_name)
        mat.use_fake_user = True
        return mat


def place_wyvern_on_pad(
    scene: bpy.types.Scene,
    site_col: bpy.types.Collection,
    wyverns: WyvernArdenCache,
    pad: dict[str, Any],
    *,
    tag: str,
    yaw_offset_deg: float = 0.0,
) -> None:
    cx, cy, cz = [float(v) for v in pad["centre"]]
    nx, ny, _ = pad.get("nose", [-1.0, 0.0, 0.0])
    yaw_deg = math.degrees(math.atan2(nx, -ny)) + yaw_offset_deg
    deps = bpy.context.evaluated_depsgraph_get()
    hit, loc, _nor, _idx, _obj, _mat = scene.ray_cast(
        deps, Vector((cx, cy, cz + 14.0)), Vector((0.0, 0.0, -1.0)),
    )
    ground_z = (loc.z + 0.02) if hit else (cz + 0.02)
    tris = wyverns.place(site_col, (cx, cy, ground_z), yaw_deg=yaw_deg, scale=1.0, tag=tag)
    print(f"  [WYVERN] Placed {tag} ({tris:,d} tris) on '{pad['name']}' at ({cx:.1f}, {cy:.1f}, {ground_z:.2f})", flush=True)


def _point_in_clear_boxes(x: float, y: float, clear_boxes: list[list[float]], margin: float = 3.2) -> bool:
    """Exact oriented-box test against `doc['clear_boxes']` so regional biome trees grow up to AND
    through open natural terrain pockets inside the settlement while staying 100% off buildings,
    pads, paved roads, plazas, stairs & ramps!
    """
    for cb in clear_boxes:
        cx, cy, _cz, hx, hy, _hz, yaw_deg = cb
        dx, dy = x - cx, y - cy
        rad = math.radians(-yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        lx = dx * ca - dy * sa
        ly = dx * sa + dy * ca
        if abs(lx) <= (hx + margin) and abs(ly) <= (hy + margin):
            return True
    return False


def scatter_regional_biome_trees(
    scene: bpy.types.Scene,
    conifer_mesh: bpy.types.Mesh,
    terrain_obj: bpy.types.Object,
    clear_boxes: list[list[float]],
    *,
    radius_max: float,
    count: int,
    seed: int,
    eye: tuple[float, float, float],
    target: tuple[float, float, float],
    exclude_x_less_than: float | None = None,
    scale_range: tuple[float, float] = (0.85, 1.45),
) -> int:
    """Simulates Arden's native UE5 regional biome foliage: grows organically right up to AND
    through open natural gaps inside every location, cleared ONLY under exact `clear_boxes`!
    """
    rng = random.Random(seed)
    col = bpy.data.collections.new("ArdenRegionalBiomeFoliage")
    scene.collection.children.link(col)
    eye_v = Vector(eye)
    tgt_v = Vector(target)
    cam_dir = (tgt_v - eye_v).normalized()
    deps = bpy.context.evaluated_depsgraph_get()
    terrain_eval = terrain_obj.evaluated_get(deps)
    inv_m = terrain_eval.matrix_world.inverted()

    placed = 0
    tries = 0
    while placed < count and tries < count * 18:
        tries += 1
        # Mix interior/edge organic clustering + broad regional forest coverage
        if placed < count * 0.35:
            rad = rng.uniform(0.0, radius_max * 0.48)
        else:
            rad = math.sqrt(rng.uniform(0.04, 1.0)) * radius_max
        ang = rng.uniform(0.0, math.tau)
        x = rad * math.cos(ang)
        y = rad * math.sin(ang)
        if exclude_x_less_than is not None and x < exclude_x_less_than:
            continue
        if _point_in_clear_boxes(x, y, clear_boxes, margin=4.5):
            continue
        # Keep immediate camera lens sightline cone clear so trees never block our audit lens
        if math.hypot(x - eye_v.x, y - eye_v.y) < 28.0:
            continue

        hit, loc, nor, _ = terrain_eval.ray_cast(inv_m @ Vector((x, y, 280.0)), Vector((0.0, 0.0, -1.0)))
        if not hit:
            continue
        wloc = terrain_eval.matrix_world @ loc
        if wloc.z < -0.5 or nor.z < 0.70:
            continue
        # Don't place a tall tree directly along the low foreground ray between camera & site center
        to_p = wloc - eye_v
        proj = to_p.dot(cam_dir)
        if 0.0 < proj < (tgt_v - eye_v).length * 0.65:
            perp = (to_p - cam_dir * proj).length
            if perp < 16.0:
                continue

        obj = bpy.data.objects.new(f"ArdenRegionPine_{placed:03d}", conifer_mesh)
        obj.location = Vector((wloc.x, wloc.y, wloc.z - 0.55))
        obj.rotation_euler = Euler((0.0, 0.0, rng.uniform(0.0, math.tau)), "XYZ")
        sc = rng.uniform(*scale_range)
        obj.scale = Vector((sc, sc, sc))
        col.objects.link(obj)
        placed += 1
    print(f"  [BIOME] Scattered {placed} native regional Arden conifers respecting {len(clear_boxes)} clear_boxes", flush=True)
    return placed


def instantiate_site(
    scene: bpy.types.Scene,
    site_json_path: Path,
    lib: RealisticPBRMeshLibrary,
    wyverns: WyvernArdenCache,
    *,
    wyvern_pads: tuple[int, ...] = (0,),
    wyvern_yaw_offsets: dict[int, float] | None = None,
) -> dict[str, Any]:
    doc = json.loads(site_json_path.read_text(encoding="utf-8"))
    part_ids = doc["block_part_ids"]
    assert "ard_forest_conifer_hero_cluster" not in part_ids, f"HARDCODED TREES FOUND IN {doc['name']}!"

    needed_by_cult: dict[str, list[str]] = {}
    for pid in part_ids:
        cult = lib.reg_by_id[pid]["culture"]
        needed_by_cult.setdefault(cult, []).append(pid)
    for cult, pids in needed_by_cult.items():
        if cult != "micro_kit_variants":
            lib.ensure_kit(cult, pids)

    site_col = bpy.data.collections.new(doc["name"])
    scene.collection.children.link(site_col)

    for idx, row in enumerate(doc["instances"]):
        pid = part_ids[int(row[0])]
        mdata = lib.get_mesh(pid)
        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        pitch = float(row[6]) if len(row) >= 7 else 0.0
        roll = float(row[7]) if len(row) >= 8 else 0.0
        scale = float(row[8]) if len(row) >= 9 else 1.0
        obj = bpy.data.objects.new(f"{pid}_{idx:03d}", mdata)
        obj.location = Vector((x, y, z))
        obj.rotation_euler = Euler((math.radians(roll), math.radians(pitch), math.radians(yaw)), "XYZ")
        obj.scale = Vector((scale, scale, scale))
        site_col.objects.link(obj)

    bpy.context.view_layer.update()

    yaw_offs = wyvern_yaw_offsets or {}
    pads = doc.get("pads", [])
    for pi in wyvern_pads:
        if 0 <= pi < len(pads):
            place_wyvern_on_pad(
                scene, site_col, wyverns, pads[pi],
                tag=f"Wyvern_{doc['name']}_pad{pi}",
                yaw_offset_deg=yaw_offs.get(pi, 0.0),
            )

    for i, lgt in enumerate(doc.get("lights", [])):
        lx, ly, lz = lgt["point"]
        cr, cg, cb = lgt.get("colour", [1.0, 0.9, 0.75])
        ldata = bpy.data.lights.new(f"SiteLight_{i:02d}", type="POINT")
        ldata.energy = float(lgt.get("lumens_suggested", 90000.0)) * 0.055
        ldata.color = (cr, cg, cb)
        ldata.shadow_soft_size = 1.2
        lobj = bpy.data.objects.new(f"SiteLight_{i:02d}", ldata)
        lobj.location = Vector((lx, ly, lz))
        site_col.objects.link(lobj)

    print(
        f"  [SITE] Instanced {len(doc['instances'])} full-PBR parts ({doc['counts']['groundworks_instances']} groundworks, "
        f"{len(doc['clear_boxes'])} clear_boxes, span={doc['bounds']['footprint_span_m']}m) for {doc['title']}",
        flush=True,
    )
    return doc


def build_contact_sheet_2x2(image_paths: list[Path], out_path: Path) -> None:
    tw, th = 800, 450
    W, H = tw * 2, th * 2
    canvas = np.zeros((H, W, 4), dtype=np.float32)
    canvas[:, :, 3] = 1.0
    for idx, p in enumerate(image_paths[:4]):
        if not p.is_file():
            continue
        im = bpy.data.images.load(str(p), check_existing=False)
        im.scale(tw, th)
        px = np.array(im.pixels[:], dtype=np.float32).reshape((th, tw, 4))
        bpy.data.images.remove(im)
        col = idx % 2
        row = 1 - (idx // 2)
        canvas[row * th : (row + 1) * th, col * tw : (col + 1) * tw, :] = px
    out_im = bpy.data.images.new("ArdenV2AuditSheet", width=W, height=H, alpha=False)
    out_im.pixels.foreach_set(canvas.ravel())
    out_im.filepath_raw = str(out_path)
    out_im.file_format = "JPEG"
    out_im.save()
    bpy.data.images.remove(out_im)
    print(f"[AUDIT] Saved 2x2 scale-comparison contact sheet -> {out_path}", flush=True)


# ===========================================================================
# 5. Four Realistic Audit Shots (0.5x Outpost -> 12x Huge Complex!)
# ===========================================================================
AUDIT_SHOTS: list[dict[str, Any]] = [
    {
        "out": "ard_v2_1_tiny_outpost_35m.jpg",
        "site": "arden_loc_01.json",
        "terrain_kind": "alpine_outpost",
        "eye": (-50.0, -56.0, 27.0),
        "target": (0.5, 1.0, 7.2),
        "lens": 27.0,
        "sun_elev": 28.0,
        "sun_azim": -72.0,
        "wyvern_pads": (0,),
        "wyvern_yaws": {0: 35.0},
        "forest_r": 180.0,
        "forest_count": 210,
        "forest_scale": (0.76, 1.20),
    },
    {
        "out": "ard_v2_2_mid_mining_depot_150m.jpg",
        "site": "arden_loc_19.json",
        "terrain_kind": "valley_mining",
        "eye": (-118.0, -142.0, 68.0),
        "target": (2.0, 4.0, 9.0),
        "lens": 28.0,
        "sun_elev": 26.0,
        "sun_azim": -62.0,
        "wyvern_pads": (0, 1),
        "wyvern_yaws": {0: 20.0, 1: -15.0},
        "forest_r": 320.0,
        "forest_count": 320,
        "forest_scale": (0.86, 1.38),
    },
    {
        "out": "ard_v2_3_huge_regional_town_420m.jpg",
        "site": "arden_loc_35.json",
        "terrain_kind": "meadow_town",
        "eye": (-278.0, -230.0, 114.0),
        "target": (12.0, 0.0, 9.0),
        "lens": 28.0,
        "sun_elev": 27.0,
        "sun_azim": -58.0,
        "wyvern_pads": (0, 1),
        "wyvern_yaws": {0: 0.0, 1: 15.0},
        "forest_r": 620.0,
        "forest_count": 480,
        "forest_scale": (0.95, 1.55),
    },
    {
        "out": "ard_v2_4_huge_cargo_refinery_500m.jpg",
        "site": "arden_loc_50.json",
        "terrain_kind": "coastal_harbor",
        "eye": (-362.0, -274.0, 148.0),
        "target": (28.0, 0.0, 30.0),
        "lens": 25.0,
        "sun_elev": 25.0,
        "sun_azim": -64.0,
        "wyvern_pads": (0, 2),
        "wyvern_yaws": {0: 0.0, 2: 18.0},
        "forest_r": 680.0,
        "forest_count": 420,
        "forest_scale": (1.00, 1.55),
        "exclude_x_lt": -124.0,
    },
]


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Render 4 full scanned-PBR Arden v2 realistic audit shots.")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--height", type=int, default=900)
    ap.add_argument("--only", type=str, default="")
    args = ap.parse_args(argv)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t_all = time.time()
    scene = bpy.context.scene
    info = configure_cycles(scene, samples=args.samples, width=args.width, height=args.height)
    print(f"[AUDIT] Cycles configured: {info}", flush=True)

    lib = RealisticPBRMeshLibrary()
    # Pre-build native Arden conifer asset strictly for regional biome scatter (NOT in site JSONs!)
    lib.ensure_kit("arden_outpost_v1")
    conifer_mesh = lib.get_mesh("ard_forest_conifer_hero_cluster")
    wyverns = WyvernArdenCache()

    only_set = {s.strip() for s in args.only.split(",") if s.strip()} if args.only else None
    rendered_paths: list[Path] = []
    report: dict[str, Any] = {"shots": []}

    for idx, shot in enumerate(AUDIT_SHOTS, start=1):
        if only_set and shot["out"] not in only_set and str(idx) not in only_set:
            rendered_paths.append(OUT_DIR / shot["out"])
            continue
        t0 = time.time()
        print(f"\n=== SHOT {idx}/4: {shot['out']} ({shot['site']}) ===", flush=True)
        clear_scene_objects(scene)
        setup_arden_atmosphere(scene, sun_elev_deg=shot["sun_elev"], sun_azim_deg=shot["sun_azim"])
        terrain_obj = build_sculpted_terrain(scene, shot["terrain_kind"])

        doc = instantiate_site(
            scene, PLACES_DIR / shot["site"], lib, wyverns,
            wyvern_pads=shot["wyvern_pads"],
            wyvern_yaw_offsets=shot["wyvern_yaws"],
        )
        trees_n = scatter_regional_biome_trees(
            scene, conifer_mesh, terrain_obj, doc["clear_boxes"],
            radius_max=shot["forest_r"],
            count=shot["forest_count"],
            seed=9200 + idx * 17,
            eye=shot["eye"],
            target=shot["target"],
            exclude_x_less_than=shot.get("exclude_x_lt"),
            scale_range=shot["forest_scale"],
        )
        set_camera(scene, shot["eye"], shot["target"], lens=shot["lens"])
        out_path = OUT_DIR / shot["out"]
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        print(f"  [RENDER] Saved {out_path} in {dt:.1f}s", flush=True)
        rendered_paths.append(out_path)
        report["shots"].append({
            "file": shot["out"],
            "site_id": doc["site_id"],
            "title": doc["title"],
            "visual_theme": doc["visual_theme"],
            "footprint_span_m": doc["bounds"]["footprint_span_m"],
            "instances": doc["counts"]["instances"],
            "groundworks_instances": doc["counts"]["groundworks_instances"],
            "clear_boxes": len(doc["clear_boxes"]),
            "regional_biome_trees": trees_n,
            "render_s": round(dt, 1),
        })

    sheet_path = OUT_DIR / "ard_v2_contact_sheet_2x2.jpg"
    build_contact_sheet_2x2(rendered_paths, sheet_path)
    report["total_s"] = round(time.time() - t_all, 1)
    (OUT_DIR / "realistic_audit_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\n[AUDIT] All 4 full scanned-PBR shots + 2x2 sheet finished in {report['total_s']}s!", flush=True)


if __name__ == "__main__":
    main()
