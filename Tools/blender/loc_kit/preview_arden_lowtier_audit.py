"""Arden 6-Biome Low-Tier Location Visual Audit Renderer (Pass 2: Full Scanned-PBR Cycles).

Loads 6 REAL generated `Content/Places/arden_loc_*.json` site layouts, resolves every part
against its real scanned-PBR modular kit cache (`arden_outpost_v1_kit`, `homestead_v3_kit`,
`shanty_v3_kit`, `refinery_v3_kit`, `micro_kit_frontier`, `micro_kit_living_civic`,
`micro_kit_hangar_armory`, + PBR-shaded GLB fallback for `military_v4_5` & variants),
seats each settlement organically onto sculpted Arden biome terrain archetypes, renders 6 crisp
1600x900 Cycles + OpenImageDenoise shots + a 3x2 summary contact sheet into:
    `SourceAssets/generated/arden/lowtier_audit/`

Six Representative Arden Biomes & Archetypes:
  1. arden_loc_01 (Kelpwatch Cove)       — Coastal Hydro-Village on Turquoise Cove
  2. arden_loc_10 (Greenbrook Farmstead) — Frontier Homestead on Fertile Highland Meadow
  3. arden_loc_18 (Mossgate Observatory) — Forest Xenobotany Outpost on Mossy Conifer River Gorge
  4. arden_loc_23 (Watchtower Six)       — Mountain Recon Outpost on Rocky Alpine Ridge
  5. arden_loc_29 (Fuelstop Nine)        — Fuel Relay & Extraction Camp on Steep Fjord Cliff
  6. arden_loc_31 (Scrapper's Hollow)    — Salvage Waystation in Mossy Forest Ravine Hollow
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
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import arden_outpost_v1_kit as ard  # noqa: E402
from loc_kit import homestead_v3_kit as hs3  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import micro_kit_hangar_armory as mkh  # noqa: E402
from loc_kit import micro_kit_living_civic as mkl  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import refinery_v3_kit as rf3  # noqa: E402
from loc_kit import shanty_v3_kit as sh3  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

REGISTRY_PATH = os.path.join(PROJECT, "SourceAssets", "generated", "modular_master_registry.json")
PLACES_DIR = os.path.join(PROJECT, "Content", "Places")
OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "arden", "lowtier_audit")

AUDIT_SHOTS: list[dict[str, Any]] = [
    {
        "site_id": "arden_loc_01",
        "out_name": "audit_01_kelpwatch_cove_coastal.jpg",
        "biome": "coastal_cove",
        "hs3_theme": "coastal",
        "sun_elev": 22.0,
        "sun_azim": 38.0,
        "cam_local": (46.0, -70.0, 23.0),
        "target_local": (0.0, -3.0, 3.5),
        "lens": 28.0,
    },
    {
        "site_id": "arden_loc_10",
        "out_name": "audit_02_greenbrook_farmstead_meadow.jpg",
        "biome": "fertile_meadow",
        "hs3_theme": "frontier",
        "sun_elev": 25.0,
        "sun_azim": -48.0,
        "cam_local": (50.0, -68.0, 23.0),
        "target_local": (-2.0, 4.0, 4.0),
        "lens": 28.0,
    },
    {
        "site_id": "arden_loc_18",
        "out_name": "audit_03_mossgate_observatory_gorge.jpg",
        "biome": "conifer_gorge",
        "hs3_theme": "frontier",
        "sun_elev": 19.0,
        "sun_azim": 52.0,
        "cam_local": (10.0, -76.0, 24.0),
        "target_local": (2.0, 1.0, 3.5),
        "lens": 26.0,
    },
    {
        "site_id": "arden_loc_23",
        "out_name": "audit_04_watchtower_six_alpine_ridge.jpg",
        "biome": "alpine_ridge",
        "hs3_theme": "frontier",
        "sun_elev": 21.0,
        "sun_azim": -36.0,
        "cam_local": (-44.0, -64.0, 20.0),
        "target_local": (1.0, 4.0, 5.0),
        "lens": 28.0,
    },
    {
        "site_id": "arden_loc_29",
        "out_name": "audit_05_fuelstop_nine_fjord_cliff.jpg",
        "biome": "fjord_cliff",
        "hs3_theme": "frontier",
        "sun_elev": 18.0,
        "sun_azim": 54.0,
        "cam_local": (-52.0, -74.0, 24.0),
        "target_local": (2.0, 2.0, 6.0),
        "lens": 27.0,
    },
    {
        "site_id": "arden_loc_31",
        "out_name": "audit_06_scrappers_hollow_salvage.jpg",
        "biome": "salvage_hollow",
        "hs3_theme": "frontier",
        "sun_elev": 20.0,
        "sun_azim": -42.0,
        "cam_local": (-48.0, -62.0, 21.0),
        "target_local": (1.0, 4.0, 5.0),
        "lens": 27.0,
    },
]


# ==============================================================================
# 1. Scene Management (Keep Cached PBR Meshes & Materials Alive Between Shots!)
# ==============================================================================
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


def configure_cycles(scene: bpy.types.Scene, *, samples: int = 72, width: int = 1600, height: int = 900) -> dict[str, Any]:
    info = pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.018
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.view_settings.exposure = 0.05
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    return info


def setup_arden_atmosphere(scene: bpy.types.Scene, sun_elev_deg: float, sun_azim_deg: float) -> None:
    """Crisp cinema-grade Arden temperate morning gradient sky + directional golden sun."""
    world = bpy.data.worlds.new("ArdenSky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.95

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = -0.04
    mr.inputs["From Max"].default_value = 0.62
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "B_SPLINE"
    e0 = ramp.color_ramp.elements[0]
    e0.position = 0.0
    e0.color = (0.48, 0.56, 0.58, 1.0)  # misty temperate valley horizon
    e1 = ramp.color_ramp.elements[1]
    e1.position = 0.20
    e1.color = (0.72, 0.78, 0.76, 1.0)  # warm pale golden-blue horizon glow
    e2 = ramp.color_ramp.elements.new(0.55)
    e2.color = (0.24, 0.44, 0.74, 1.0)  # clear Arden mid-sky azure
    e3 = ramp.color_ramp.elements.new(1.0)
    e3.color = (0.10, 0.24, 0.52, 1.0)  # deep crisp zenith blue

    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Golden-morning directional SUN lamp
    sun_data = bpy.data.lights.new("ArdenSun", type="SUN")
    sun_data.energy = 3.8
    sun_data.color = (1.0, 0.93, 0.82)
    sun_data.angle = math.radians(1.4)
    sun_obj = bpy.data.objects.new("ArdenSun", sun_data)
    elev = math.radians(sun_elev_deg)
    azim = math.radians(sun_azim_deg)
    sun_dir = Vector((math.cos(elev) * math.sin(azim), math.cos(elev) * math.cos(azim), math.sin(elev)))
    sun_obj.rotation_euler = (-sun_dir).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(sun_obj)


def set_camera(scene: bpy.types.Scene, eye: Vector, target: Vector, lens: float) -> None:
    cam_data = bpy.data.cameras.new("AuditCam")
    cam_data.lens = float(lens)
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.1
    cam_data.clip_end = 2200.0
    cam_obj = bpy.data.objects.new("AuditCam", cam_data)
    cam_obj.location = eye
    cam_obj.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj


# ==============================================================================
# 2. Rich Multi-Layer Arden Biome Terrain & Water Shaders
# ==============================================================================
def make_arden_terrain_material(biome: str) -> bpy.types.Material:
    mat = bpy.data.materials.new(f"MAT_ArdenTerrain_{biome}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.88
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.035
    n_macro.inputs["Detail"].default_value = 8.0
    n_macro.inputs["Roughness"].default_value = 0.65
    nt.links.new(tex_coord.outputs["Object"], n_macro.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 0.55
    n_micro.inputs["Detail"].default_value = 12.0
    n_micro.inputs["Roughness"].default_value = 0.72
    nt.links.new(tex_coord.outputs["Object"], n_micro.inputs["Vector"])

    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    # Deep natural photoreal linear albedos (avoid pastel oversaturation!)
    palettes = {
        "coastal_cove":   ((0.035, 0.075, 0.024, 1.0), (0.068, 0.110, 0.032, 1.0), (0.075, 0.078, 0.075, 1.0), (0.16, 0.14, 0.10, 1.0)),
        "fertile_meadow": ((0.036, 0.095, 0.022, 1.0), (0.082, 0.135, 0.034, 1.0), (0.090, 0.085, 0.072, 1.0), (0.08, 0.07, 0.045, 1.0)),
        "conifer_gorge":  ((0.024, 0.062, 0.022, 1.0), (0.048, 0.088, 0.028, 1.0), (0.060, 0.065, 0.068, 1.0), (0.06, 0.065, 0.055, 1.0)),
        "alpine_ridge":   ((0.045, 0.065, 0.032, 1.0), (0.082, 0.085, 0.048, 1.0), (0.062, 0.068, 0.078, 1.0), (0.09, 0.095, 0.10, 1.0)),
        "fjord_cliff":    ((0.028, 0.064, 0.026, 1.0), (0.055, 0.082, 0.035, 1.0), (0.052, 0.058, 0.068, 1.0), (0.07, 0.075, 0.082, 1.0)),
        "salvage_hollow": ((0.038, 0.068, 0.026, 1.0), (0.076, 0.084, 0.040, 1.0), (0.068, 0.062, 0.056, 1.0), (0.095, 0.078, 0.058, 1.0)),
    }
    grass_a, grass_b, rock_col, shore_col = palettes.get(biome, palettes["fertile_meadow"])

    mix_grass = nt.nodes.new("ShaderNodeMix")
    mix_grass.data_type = "RGBA"
    mix_grass.inputs["A"].default_value = grass_a
    mix_grass.inputs["B"].default_value = grass_b
    nt.links.new(n_macro.outputs["Fac"], mix_grass.inputs["Factor"])

    # Subtle compacted earth/gravel apron right around site center (r < 26m)
    vlen = nt.nodes.new("ShaderNodeVectorMath")
    vlen.operation = "LENGTH"
    nt.links.new(geom.outputs["Position"], vlen.inputs[0])
    gravel_range = nt.nodes.new("ShaderNodeMapRange")
    gravel_range.clamp = True
    gravel_range.inputs["From Min"].default_value = 10.0
    gravel_range.inputs["From Max"].default_value = 30.0
    gravel_range.inputs["To Min"].default_value = 0.55
    gravel_range.inputs["To Max"].default_value = 0.0
    nt.links.new(vlen.outputs["Value"], gravel_range.inputs["Value"])

    mix_yard = nt.nodes.new("ShaderNodeMix")
    mix_yard.data_type = "RGBA"
    mix_yard.inputs["B"].default_value = (0.085, 0.082, 0.072, 1.0)
    nt.links.new(gravel_range.outputs["Result"], mix_yard.inputs["Factor"])
    nt.links.new(mix_grass.outputs["Result"], mix_yard.inputs["A"])

    # Steep slope -> rocky granite/basalt cliffs
    slope_ramp = nt.nodes.new("ShaderNodeValToRGB")
    slope_ramp.color_ramp.elements[0].position = 0.72
    slope_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    slope_ramp.color_ramp.elements[1].position = 0.90
    slope_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(sep_n.outputs["Z"], slope_ramp.inputs["Fac"])

    mix_rock = nt.nodes.new("ShaderNodeMix")
    mix_rock.data_type = "RGBA"
    mix_rock.inputs["B"].default_value = rock_col
    nt.links.new(slope_ramp.outputs["Color"], mix_rock.inputs["Factor"])
    nt.links.new(mix_yard.outputs["Result"], mix_rock.inputs["A"])

    # Low-elevation sand/pebble shoreline
    shore_ramp = nt.nodes.new("ShaderNodeMapRange")
    shore_ramp.clamp = True
    shore_ramp.inputs["From Min"].default_value = -2.2
    shore_ramp.inputs["From Max"].default_value = -0.35
    shore_ramp.inputs["To Min"].default_value = 1.0
    shore_ramp.inputs["To Max"].default_value = 0.0
    nt.links.new(sep_p.outputs["Z"], shore_ramp.inputs["Value"])

    mix_shore = nt.nodes.new("ShaderNodeMix")
    mix_shore.data_type = "RGBA"
    mix_shore.inputs["B"].default_value = shore_col
    nt.links.new(shore_ramp.outputs["Result"], mix_shore.inputs["Factor"])
    nt.links.new(mix_rock.outputs["Result"], mix_shore.inputs["A"])

    # Micro organic mottling
    mix_det = nt.nodes.new("ShaderNodeMix")
    mix_det.data_type = "RGBA"
    mix_det.blend_type = "MULTIPLY"
    mix_det.inputs["Factor"].default_value = 0.35
    nt.links.new(mix_shore.outputs["Result"], mix_det.inputs["A"])
    nt.links.new(n_micro.outputs["Color"], mix_det.inputs["B"])
    nt.links.new(mix_det.outputs["Result"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.48
    bump.inputs["Distance"].default_value = 0.40
    nt.links.new(n_micro.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_water_material(biome: str) -> bpy.types.Material:
    mat = bpy.data.materials.new(f"MAT_ArdenWater_{biome}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    if biome == "coastal_cove":
        bsdf.inputs["Base Color"].default_value = (0.012, 0.115, 0.145, 1.0)
    elif biome == "fjord_cliff":
        bsdf.inputs["Base Color"].default_value = (0.008, 0.048, 0.088, 1.0)
    else:
        bsdf.inputs["Base Color"].default_value = (0.012, 0.095, 0.110, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.06
    bsdf.inputs["IOR"].default_value = 1.333
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.72

    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexNoise")
    wave.inputs["Scale"].default_value = 0.42
    wave.inputs["Detail"].default_value = 7.0
    wave.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.16
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _fbm(x: float, y: float, seed: float = 0.0) -> float:
    val = 0.0
    amp = 0.55
    freq = 0.022
    for o in range(4):
        p = seed + o * 1.73
        val += amp * math.sin(x * freq + p) * math.cos(y * freq * 1.13 - p * 0.7)
        val += amp * 0.5 * math.sin((x * 0.71 - y * 0.69) * freq * 1.37 + p * 1.3)
        freq *= 2.05
        amp *= 0.48
    return val


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    """Proper smoothstep supporting BOTH ascending (edge0 < edge1) and descending (edge0 > edge1) transitions."""
    if abs(edge1 - edge0) < 1e-6:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def build_biome_terrain(
    scene: bpy.types.Scene,
    biome: str,
    flat_r: float,
    blend_r: float,
    world_rot_z: float,
    mirror_x: float,
) -> None:
    """Sculpt a 480m x 480m biome-faithful Arden terrain rotated to match the site's JSON orientation."""
    size = 480.0
    grid = 120
    step = size / grid
    half = size * 0.5

    bm = bmesh.new()
    verts_grid: list[list[bmesh.types.BMVert]] = []

    for iy in range(grid + 1):
        row = []
        ly = -half + iy * step
        for ix in range(grid + 1):
            lx = -half + ix * step
            r = math.hypot(lx, ly)
            blend = _smoothstep(flat_r * 0.72, flat_r + blend_r * 0.9, r)
            n = _fbm(lx, ly, seed=abs(hash(biome)) % 97)

            if biome == "coastal_cove":
                # FIXED: ly < -2m -> sea_t = 1 (turquoise ocean bay under docks & turbines!)
                # ly > -2m -> headland = 1 (dry grassy headland under pads, habs & conifers!)
                shore_y = -2.0 + 3.2 * math.sin(lx * 0.032)
                sea_t = _smoothstep(shore_y + 1.5, shore_y - 12.0, ly)
                headland = 1.0 - sea_t
                back_hill = _smoothstep(28.0, 120.0, ly) * (22.0 + 10.0 * n)
                flank_cliff = _smoothstep(34.0, 110.0, abs(lx)) * _smoothstep(-30.0, 20.0, ly) * (15.0 + 6.0 * n)
                z = headland * (-0.06 + back_hill + flank_cliff + blend * 3.5 * n) + sea_t * (-9.5 + 1.6 * n)
                pad_flat = 1.0 - _smoothstep(22.0, 36.0, math.hypot(lx, ly - 14.0))
                z = z * (1.0 - pad_flat) + (-0.06) * pad_flat

            elif biome == "fertile_meadow":
                hills = blend * (14.0 + 11.0 * n + 10.0 * _smoothstep(28.0, 140.0, ly))
                z = -0.06 + hills

            elif biome == "conifer_gorge":
                gorge_w = 12.5 + 2.8 * math.sin(ly * 0.03)
                in_gorge = 1.0 - _smoothstep(gorge_w * 0.52, gorge_w * 1.28, abs(lx))
                bank_rise = _smoothstep(38.0, 130.0, r) * (28.0 + 12.0 * n)
                z = -0.05 + bank_rise + 1.2 * blend * n - in_gorge * (11.0 - 0.8 * n)
                west_flat = 1.0 - _smoothstep(14.0, 24.0, math.hypot(lx + 26.0, ly + 2.0))
                east_flat = 1.0 - _smoothstep(16.0, 27.0, math.hypot(lx - 24.0, ly - 2.0))
                bank_flat = max(west_flat, east_flat)
                z = z * (1.0 - bank_flat) + (-0.05) * bank_flat

            elif biome == "alpine_ridge":
                # Broad solid crest supporting bunker, pad, supply depot & back conifers; dramatic drop-offs outside!
                drop_south = _smoothstep(-22.0, -78.0, ly) * (-34.0 + 7.0 * n)
                drop_flanks = _smoothstep(34.0, 100.0, abs(lx)) * (-24.0 + 6.0 * n)
                back_peak = _smoothstep(32.0, 135.0, ly) * (30.0 + 14.0 * n)
                z = -0.06 + drop_south + drop_flanks + back_peak + blend * 4.5 * n
                crest_flat = 1.0 - _smoothstep(26.0, 40.0, math.hypot(lx, ly - 6.0))
                z = z * (1.0 - crest_flat) + (-0.06) * crest_flat

            elif biome == "fjord_cliff":
                # FIXED: ly < -30m drops sharply into deep sapphire fjord water; far fjord wall rises in distance!
                cliff_y = -32.0 + 3.5 * math.sin(lx * 0.028)
                fjord_t = _smoothstep(cliff_y + 2.0, cliff_y - 18.0, ly)
                back_ridge = _smoothstep(36.0, 135.0, ly) * (32.0 + 12.0 * n)
                flank_rise = _smoothstep(44.0, 120.0, abs(lx)) * _smoothstep(-25.0, 40.0, ly) * (18.0 + 7.0 * n)
                z = (1.0 - fjord_t) * (-0.06 + back_ridge + flank_rise + blend * 4.0 * n) + fjord_t * (-24.0 + 3.0 * n)
                yard_flat = 1.0 - _smoothstep(28.0, 42.0, math.hypot(lx, ly - 4.0))
                z = z * (1.0 - yard_flat) + (-0.06) * yard_flat

            else:  # salvage_hollow
                bowl_rim = _smoothstep(32.0, 115.0, r) * (22.0 + 9.0 * n)
                south_mouth = _smoothstep(-28.0, -82.0, ly) * (-12.0 + 3.0 * n)
                z = -0.06 + bowl_rim + south_mouth + blend * 3.0 * n
                floor_flat = 1.0 - _smoothstep(28.0, 42.0, math.hypot(lx, ly - 4.0))
                z = z * (1.0 - floor_flat) + (-0.06) * floor_flat

            mx = lx * mirror_x
            ca, sa = math.cos(world_rot_z), math.sin(world_rot_z)
            wx = mx * ca - ly * sa
            wy = mx * sa + ly * ca
            row.append(bm.verts.new((wx, wy, z)))
        verts_grid.append(row)

    for iy in range(grid):
        for ix in range(grid):
            v00 = verts_grid[iy][ix]
            v10 = verts_grid[iy][ix + 1]
            v11 = verts_grid[iy + 1][ix + 1]
            v01 = verts_grid[iy + 1][ix]
            if mirror_x < 0:
                bm.faces.new((v00, v01, v11, v10))
            else:
                bm.faces.new((v00, v10, v11, v01))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"Terrain_{biome}")
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True

    obj = bpy.data.objects.new(f"Terrain_{biome}", mesh)
    obj.data.materials.append(make_arden_terrain_material(biome))
    scene.collection.objects.link(obj)

    water_z_map = {
        "coastal_cove": -2.5,
        "conifer_gorge": -6.0,
        "fjord_cliff": -14.5,
    }
    if biome in water_z_map:
        wz = water_z_map[biome]
        bm_w = bmesh.new()
        s = 240.0
        v0 = bm_w.verts.new((-s, -s, wz))
        v1 = bm_w.verts.new((s, -s, wz))
        v2 = bm_w.verts.new((s, s, wz))
        v3 = bm_w.verts.new((-s, s, wz))
        bm_w.faces.new((v0, v1, v2, v3))
        wmesh = bpy.data.meshes.new(f"Water_{biome}")
        bm_w.to_mesh(wmesh)
        bm_w.free()
        wobj = bpy.data.objects.new(f"Water_{biome}", wmesh)
        wobj.data.materials.append(make_water_material(biome))
        scene.collection.objects.link(wobj)


# ==============================================================================
# 3. Full Scanned-PBR Modular Kit Cache (Zero White Clay!)
# ==============================================================================
class PBRMeshLibrary:
    """Builds and caches real scanned-PBR Mesh datablocks for every kit used in our 6 audit shots."""

    def __init__(self) -> None:
        with open(REGISTRY_PATH, "r", encoding="utf-8") as fh:
            reg = json.load(fh)
        self.ue2info: dict[str, dict[str, str]] = {}
        for kit in reg["modular_kits"]:
            folder = kit["ue_content_folder"].rstrip("/")
            for p in kit["parts"]:
                self.ue2info[f"{folder}/SM_{p['id']}"] = {
                    "id": p["id"],
                    "culture": kit["culture"],
                    "glb": os.path.join(PROJECT, p["visual_glb"]),
                }

        self.caches: dict[str, dict[str, bpy.types.Mesh]] = {}
        self.glb_cache: dict[str, list[tuple[bpy.types.Mesh, Matrix]]] = {}
        self._fallback_mats: dict[str, bpy.types.Material] = {}

    def _fallback_material(self, culture: str) -> bpy.types.Material:
        if culture in self._fallback_mats:
            return self._fallback_mats[culture]
        mat = bpy.data.materials.new(f"MAT_FallbackPBR_{culture}")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

        # Rich realistic dark armor / industrial metallic shaders for GLB-fallback parts (military_v4_5, variants)
        presets = {
            "military_v4_5": ((0.14, 0.155, 0.165, 1.0), 0.45, 0.48),
            "micro_kit_variants": ((0.16, 0.17, 0.18, 1.0), 0.55, 0.42),
            "micro_kit_variants_w2": ((0.18, 0.19, 0.20, 1.0), 0.58, 0.40),
            "micro_kit": ((0.20, 0.21, 0.22, 1.0), 0.62, 0.38),
        }
        col, met, rgh = presets.get(culture, ((0.18, 0.19, 0.20, 1.0), 0.40, 0.46))
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Metallic"].default_value = met
        bsdf.inputs["Roughness"].default_value = rgh

        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 1.8
        noise.inputs["Detail"].default_value = 8.0
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

        mix_c = nt.nodes.new("ShaderNodeMix")
        mix_c.data_type = "RGBA"
        mix_c.inputs["A"].default_value = col
        mix_c.inputs["B"].default_value = (col[0] * 0.55, col[1] * 0.58, col[2] * 0.60, 1.0)
        nt.links.new(noise.outputs["Fac"], mix_c.inputs["Factor"])
        nt.links.new(mix_c.outputs["Result"], bsdf.inputs["Base Color"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.18
        bump.inputs["Distance"].default_value = 0.08
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        self._fallback_mats[culture] = mat
        return mat

    def ensure_kit(self, cache_key: str, needed_ids: list[str] | None = None) -> None:
        if cache_key in self.caches:
            return
        t0 = time.time()
        if cache_key == "arden_outpost_v1":
            mats = ard.build_arden_palette("morning")
            res = ard.build_arden_kit_cache(mats, export_dir=None, verbose=False)
            self.caches[cache_key] = res[0] if isinstance(res, tuple) else res
        elif cache_key == "homestead_v3_coastal":
            res = hs3.build_hs3_kit_cache("coastal", export_dir=None, verbose=False)
            self.caches[cache_key] = res[0] if isinstance(res, tuple) else res
        elif cache_key == "homestead_v3_frontier":
            res = hs3.build_hs3_kit_cache("frontier", export_dir=None, verbose=False)
            self.caches[cache_key] = res[0] if isinstance(res, tuple) else res
        elif cache_key == "shanty_v3":
            res = sh3.build_shanty_v3_cache(export_dir=None, verbose=False)
            self.caches[cache_key] = res[0] if isinstance(res, tuple) else res
        elif cache_key == "refinery_v3":
            res = rf3.build_refinery_v3_kit_cache(export_dir=None, verbose=False)
            self.caches[cache_key] = res[0] if isinstance(res, tuple) else res
        elif cache_key == "micro_kit_frontier":
            mats = mkf.build_theme_materials("biodome_colony", climate="temperate", climate_amount=0.35, wealth=0.68, wear=0.32)
            self.caches[cache_key] = mkf.build_micro_kit_frontier_cache(mats, part_ids=needed_ids, export_dir=None, verbose=False)
        elif cache_key == "micro_kit_living_civic":
            self.caches[cache_key] = mkl.build_living_civic_cache(part_ids=needed_ids, export_dir=None, verbose=False)
        elif cache_key == "micro_kit_hangar_armory":
            self.caches[cache_key] = mkh.build_hangar_armory_cache(part_ids=needed_ids, export_dir=None, verbose=False)
        else:
            self.caches[cache_key] = {}
        print(f"[audit] Built PBR kit cache '{cache_key}' ({len(self.caches[cache_key])} parts) in {time.time()-t0:.1f}s")

    def get_meshes(self, ue_path: str, hs3_theme: str) -> list[tuple[bpy.types.Mesh, Matrix]]:
        info = self.ue2info[ue_path]
        pid = info["id"]
        culture = info["culture"]

        cache_key = f"homestead_v3_{hs3_theme}" if culture == "homestead_v3" else culture
        if cache_key in (
            "arden_outpost_v1", "homestead_v3_coastal", "homestead_v3_frontier",
            "shanty_v3", "refinery_v3",
        ):
            self.ensure_kit(cache_key)
            if pid in self.caches[cache_key]:
                return [(self.caches[cache_key][pid], Matrix.Identity(4))]

        if cache_key in ("micro_kit_frontier", "micro_kit_living_civic", "micro_kit_hangar_armory"):
            if cache_key in self.caches and pid in self.caches[cache_key]:
                return [(self.caches[cache_key][pid], Matrix.Identity(4))]

        # Fallback: import GLB and assign rich PBR metallic shader to empty slots
        if ue_path not in self.glb_cache:
            glb = info["glb"]
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=glb)
            after = [o for o in bpy.data.objects if o not in before]
            bpy.context.view_layer.update()
            fb_mat = self._fallback_material(culture)
            parts: list[tuple[bpy.types.Mesh, Matrix]] = []
            for o in after:
                if o.type == "MESH" and o.data is not None:
                    if len(o.data.materials) == 0:
                        o.data.materials.append(fb_mat)
                    else:
                        for si in range(len(o.data.materials)):
                            if o.data.materials[si] is None:
                                o.data.materials[si] = fb_mat
                    o.data.use_fake_user = True
                    parts.append((o.data, o.matrix_world.copy()))
            for o in after:
                bpy.data.objects.remove(o, do_unlink=True)
            self.glb_cache[ue_path] = parts
        return self.glb_cache[ue_path]


def instantiate_site(
    scene: bpy.types.Scene,
    report: dict[str, Any],
    lib: PBRMeshLibrary,
    hs3_theme: str,
) -> None:
    blocks = report["blocks"]
    site_col = bpy.data.collections.new(report["site_id"])
    scene.collection.children.link(site_col)

    for idx, row in enumerate(report["instances"]):
        bidx = int(row[0])
        ue_path = blocks[bidx]
        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        pitch = float(row[6]) if len(row) >= 9 else 0.0
        roll = float(row[7]) if len(row) >= 9 else 0.0
        scale = float(row[8]) if len(row) >= 9 else 1.0

        inst_mat = (
            Matrix.Translation(Vector((x, y, z)))
            @ Euler((math.radians(roll), math.radians(pitch), math.radians(yaw)), "XYZ").to_matrix().to_4x4()
            @ Matrix.Scale(scale, 4)
        )
        for sub_i, (mesh_data, sub_mat) in enumerate(lib.get_meshes(ue_path, hs3_theme)):
            obj = bpy.data.objects.new(f"I{idx:03d}_{sub_i}", mesh_data)
            obj.matrix_world = inst_mat @ sub_mat
            site_col.objects.link(obj)

    for li, lamp in enumerate(report.get("lamps", [])):
        lx, ly, lz = float(lamp["x"]), float(lamp["y"]), float(lamp["z"])
        col = lamp.get("colour", [1.0, 0.88, 0.70])
        lum = float(lamp.get("lumens_suggested", 32000.0))
        ldata = bpy.data.lights.new(f"Lamp_{li}", type="POINT")
        ldata.energy = lum * 0.04
        ldata.color = (float(col[0]), float(col[1]), float(col[2]))
        ldata.shadow_soft_size = 0.7
        lobj = bpy.data.objects.new(f"Lamp_{li}", ldata)
        lobj.location = (lx, ly, lz)
        site_col.objects.link(lobj)


def infer_site_frame(report: dict[str, Any]) -> tuple[float, float]:
    rng = random.Random(int(report["seed"]))
    site_yaw = rng.choice([0.0, 22.0, -18.0, 45.0, -35.0, 90.0, -90.0, 135.0, -145.0, 180.0])
    mirror_x = rng.choice([-1.0, 1.0])
    return math.radians(site_yaw), mirror_x


def local_to_world(pt: tuple[float, float, float], rot_z: float, mirror_x: float) -> Vector:
    mx = pt[0] * mirror_x
    ca, sa = math.cos(rot_z), math.sin(rot_z)
    return Vector((mx * ca - pt[1] * sa, mx * sa + pt[1] * ca, pt[2]))


# ==============================================================================
# 4. Native Blender 3x2 Contact Sheet Builder (Zero External Dependencies!)
# ==============================================================================
def build_contact_sheet_native(image_paths: list[str], out_path: str) -> None:
    tw, th = 800, 450
    W, H = tw * 3, th * 2
    canvas = np.zeros((H, W, 4), dtype=np.float32)
    canvas[:, :, 3] = 1.0

    for idx, path in enumerate(image_paths[:6]):
        if not os.path.isfile(path):
            continue
        im = bpy.data.images.load(path, check_existing=False)
        im.scale(tw, th)
        px = np.array(im.pixels[:], dtype=np.float32).reshape((th, tw, 4))
        bpy.data.images.remove(im)
        col = idx % 3
        row = 1 - (idx // 3)  # Blender image Y=0 is bottom!
        canvas[row * th:(row + 1) * th, col * tw:(col + 1) * tw, :] = px

    out_im = bpy.data.images.new("ArdenAuditSheet", width=W, height=H, alpha=False)
    out_im.pixels.foreach_set(canvas.ravel())
    out_im.filepath_raw = out_path
    out_im.file_format = "JPEG"
    out_im.save()
    bpy.data.images.remove(out_im)
    print(f"[audit] Saved native 3x2 showcase contact sheet -> {out_path}")


# ==============================================================================
# 5. Main Entry Point
# ==============================================================================
def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render 6-biome Arden low-tier scanned-PBR audit shots.")
    parser.add_argument("--samples", type=int, default=72)
    parser.add_argument("--width", type=int, default=1600)
    parser.add_argument("--height", type=int, default=900)
    parser.add_argument("--only", default="")
    args = parser.parse_args(argv)

    only = {x.strip() for x in args.only.split(",") if x.strip()} or None
    os.makedirs(OUT_DIR, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    lib = PBRMeshLibrary()

    # Pre-scan exact micro_kit_* part IDs needed across our 6 shots so cache builds fast!
    needed_micro: dict[str, set[str]] = {
        "micro_kit_frontier": set(),
        "micro_kit_living_civic": set(),
        "micro_kit_hangar_armory": set(),
    }
    reports: dict[str, dict[str, Any]] = {}
    for shot in AUDIT_SHOTS:
        sid = shot["site_id"]
        with open(os.path.join(PLACES_DIR, f"{sid}.json"), "r", encoding="utf-8") as fh:
            rep = json.load(fh)
        reports[sid] = rep
        for ue in rep["blocks"]:
            info = lib.ue2info[ue]
            if info["culture"] in needed_micro:
                needed_micro[info["culture"]].add(info["id"])

    for mk_key, pids in needed_micro.items():
        if pids:
            lib.ensure_kit(mk_key, sorted(pids))

    t_all = time.time()
    out_paths: list[str] = []

    for shot in AUDIT_SHOTS:
        sid = shot["site_id"]
        out_jpg = os.path.join(OUT_DIR, shot["out_name"])
        out_paths.append(out_jpg)
        if only and sid not in only:
            continue

        report = reports[sid]
        t0 = time.time()
        clear_scene_objects(scene)
        backend = configure_cycles(scene, samples=args.samples, width=args.width, height=args.height)
        rot_z, mirror_x = infer_site_frame(report)

        setup_arden_atmosphere(scene, shot["sun_elev"], shot["sun_azim"] + math.degrees(rot_z))
        build_biome_terrain(scene, shot["biome"], report["flat_r"], report["blend_r"], rot_z, mirror_x)
        instantiate_site(scene, report, lib, shot["hs3_theme"])

        eye = local_to_world(shot["cam_local"], rot_z, mirror_x)
        tgt = local_to_world(shot["target_local"], rot_z, mirror_x)
        set_camera(scene, eye, tgt, shot["lens"])

        scene.render.filepath = out_jpg
        bpy.ops.render.render(write_still=True)
        print(f"[audit] Rendered {shot['out_name']} ({backend.get('backend','CPU')}, {args.samples} spp) in {time.time()-t0:.1f}s")

    sheet_path = os.path.join(OUT_DIR, "arden_lowtier_6biome_showcase.jpg")
    build_contact_sheet_native(out_paths, sheet_path)
    print(f"[audit] Pass 2 complete in {time.time()-t_all:.1f}s")


if __name__ == "__main__":
    main()
