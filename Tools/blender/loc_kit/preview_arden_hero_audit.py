#!/usr/bin/env python3
"""Arden Regional Hero Locations — Full Scanned-PBR Visual Audit Renderer (4-Shot Cycles).

Loads our ACTUAL generated `spacegame_modular_site_v2` JSON layouts from
`Content/Places/arden_loc_{36,38,42,44}.json`, binds 100% REAL scanned-PBR
modular kit caches (`starport_town_v2_kit`, `arden_outpost_v1_kit`,
`military_v4_5_composer`, `military_v3_components`, `cargo_hub_v1_kit`,
`mine_v3_kit`, `micro_kit`, `micro_kit_variants`, `micro_kit_frontier`,
`micro_kit_living_civic`, `micro_kit_hangar_armory` — ZERO clay fallbacks!),
grounds real 171k-tri Wyvern V4.5 gunships + all 5 deployed landing gear GLBs
with crisp satin-matte aerospace titanium PBR dead-flush onto the tarmac pads,
seats each hero site organically onto sculpted scanned-rock + mossy Arden biome
terrain, and renders 4 crisp 1600x900 Cycles + OpenImageDenoise audit shots
+ a native 2x2 showcase contact sheet into:
    SourceAssets/generated/arden/hero_locations_audit/

Four Distinct Arden Regional Hero Archetypes:
  1. audit_1_timberline_port.jpg         — Timberline Port (arden_loc_36, Starport Town)
  2. audit_2_fort_halberd.jpg            — Fort Halberd (arden_loc_38, Military Garrison)
  3. audit_3_osprey_freight_terminal.jpg — Osprey Freight Terminal (arden_loc_42, Coastal Cargo Port)
  4. audit_4_ironvein_bore.jpg           — Ironvein Bore (arden_loc_44, Canyon Mega-Mine)

ALWAYS run on Cloud Blender (96-core EPYC / GPU — NEVER local Mac Blender!):
    python3 Tools/cloud_blender.py run Tools/blender/loc_kit/preview_arden_hero_audit.py \\
      --sync-out SourceAssets/generated/arden/hero_locations_audit -- --samples 64
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
import time
from pathlib import Path
from typing import Any

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

THIS_DIR = Path(__file__).resolve().parent
REPO_ROOT = THIS_DIR.parents[2]
if str(THIS_DIR.parent) not in sys.path:
    sys.path.insert(0, str(THIS_DIR.parent))

from loc_kit import arden_outpost_v1_kit as ard  # noqa: E402
from loc_kit import cargo_hub_v1_kit as cg1  # noqa: E402
from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import micro_kit_hangar_armory as mkh  # noqa: E402
from loc_kit import micro_kit_living_civic as mkl  # noqa: E402
from loc_kit import micro_kit_variants as mkv  # noqa: E402
from loc_kit import military_v3_components as mc3  # noqa: E402
from loc_kit import military_v4_5_composer as m45  # noqa: E402
from loc_kit import military_v4_composer as m4  # noqa: E402
from loc_kit import mine_v3_kit as mn3  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import starport_town_v2_kit as st2  # noqa: E402

REGISTRY_PATH = REPO_ROOT / "SourceAssets" / "generated" / "modular_master_registry.json"
PLACES_DIR = REPO_ROOT / "Content" / "Places"
OUT_DIR = REPO_ROOT / "SourceAssets" / "generated" / "arden" / "hero_locations_audit"
SHIP_DIR = REPO_ROOT / "SourceAssets" / "generated" / "ship_v4"


# ===========================================================================
# 1. Scene & Cycles Configuration (Keep Cached PBR Meshes Alive Between Shots)
# ===========================================================================

def clear_scene_objects(scene: bpy.types.Scene) -> None:
    """Clears only placed objects/lights/cameras/collections so cached PBR meshes stay warm."""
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
    exposure: float = 0.05,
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
    sun_energy: float = 4.2,
    sky_strength: float = 0.92,
) -> None:
    """Crisp golden-hour Arden temperate sky gradient + warm directional key sun."""
    world = bpy.data.worlds.new("ArdenHeroSky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = sky_strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = -0.05
    mr.inputs["From Max"].default_value = 0.60
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "B_SPLINE"
    e0 = ramp.color_ramp.elements[0]
    e0.position = 0.0
    e0.color = (0.48, 0.56, 0.60, 1.0)
    e1 = ramp.color_ramp.elements[1]
    e1.position = 0.18
    e1.color = (0.80, 0.80, 0.74, 1.0)  # warm golden-hour mist along horizon
    e2 = ramp.color_ramp.elements.new(0.52)
    e2.color = (0.24, 0.45, 0.76, 1.0)  # clear Arden azure mid-sky
    e3 = ramp.color_ramp.elements.new(1.0)
    e3.color = (0.09, 0.22, 0.50, 1.0)  # crisp deep zenith

    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm golden-hour directional SUN lamp aimed cleanly across the hero site!
    sun_data = bpy.data.lights.new("ArdenGoldenSun", type="SUN")
    sun_data.energy = sun_energy
    sun_data.color = (1.0, 0.91, 0.78)
    sun_data.angle = math.radians(1.2)
    sun_obj = bpy.data.objects.new("ArdenGoldenSun", sun_data)
    elev = math.radians(sun_elev_deg)
    azim = math.radians(sun_azim_deg)
    # Vector pointing FROM origin TOWARD the sun in world space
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
    cam_data.clip_end = 4200.0
    cam_obj = bpy.data.objects.new("AuditCam", cam_data)
    cam_obj.location = Vector(eye)
    cam_obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


# ===========================================================================
# 2. Scanned-Rock + Multi-Layer Arden Biome Terrain & Ocean/River Shaders
# ===========================================================================

def make_arden_terrain_material(biome: str) -> bpy.types.Material:
    """Blends real CC0 scanned `cliff_rock` on steep slopes/ridges with lush mossy Arden ground."""
    mat_name = f"MAT_ArdenHeroTerrain_{biome}"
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
        bsdf.inputs["Specular IOR Level"].default_value = 0.26
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    # Real CC0 scanned `cliff_rock` dual-scale box projection for dramatic craggy cliffs & quarries!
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

    rc_macro = _box_rock("col", "sRGB", 0.024)
    rc_det = _box_rock("col", "sRGB", 0.11)
    rd_macro = _box_rock("disp", "Non-Color", 0.024)
    rd_det = _box_rock("disp", "Non-Color", 0.11)

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.022
    n_macro.inputs["Detail"].default_value = 8.0
    n_macro.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 0.42
    n_micro.inputs["Detail"].default_value = 10.0
    n_micro.inputs["Roughness"].default_value = 0.72
    nt.links.new(geom.outputs["Position"], n_micro.inputs["Vector"])

    # Deep natural linear albedos (zero neon/plastic greens!)
    palettes = {
        "forest_valley": (
            (0.028, 0.072, 0.022, 1.0),
            (0.062, 0.108, 0.032, 1.0),
            (0.36, 0.37, 0.36),
            (0.078, 0.074, 0.064, 1.0),
        ),
        "highland_ridge": (
            (0.036, 0.066, 0.028, 1.0),
            (0.074, 0.088, 0.042, 1.0),
            (0.30, 0.34, 0.40),
            (0.072, 0.074, 0.078, 1.0),
        ),
        "coast": (
            (0.034, 0.080, 0.026, 1.0),
            (0.072, 0.116, 0.036, 1.0),
            (0.42, 0.40, 0.36),
            (0.082, 0.080, 0.072, 1.0),
        ),
        "river_gorge": (
            (0.026, 0.064, 0.022, 1.0),
            (0.060, 0.086, 0.034, 1.0),
            (0.40, 0.33, 0.27),  # iron-rich canyon granite & ochre ore rock!
            (0.088, 0.074, 0.060, 1.0),
        ),
    }
    grass_a, grass_b, rock_tint, apron_col = palettes.get(biome, palettes["forest_valley"])

    mix_grass = nt.nodes.new("ShaderNodeMix")
    mix_grass.data_type = "RGBA"
    mix_grass.inputs["A"].default_value = grass_a
    mix_grass.inputs["B"].default_value = grass_b
    nt.links.new(n_macro.outputs["Fac"], mix_grass.inputs["Factor"])

    # Subtle compacted gravel / cleared industrial apron around site center
    vlen = nt.nodes.new("ShaderNodeVectorMath")
    vlen.operation = "LENGTH"
    nt.links.new(geom.outputs["Position"], vlen.inputs[0])
    apron_r = nt.nodes.new("ShaderNodeMapRange")
    apron_r.clamp = True
    apron_r.inputs["From Min"].default_value = 28.0
    apron_r.inputs["From Max"].default_value = 96.0
    apron_r.inputs["To Min"].default_value = 0.58 if biome in ("coast", "river_gorge") else 0.42
    apron_r.inputs["To Max"].default_value = 0.0
    nt.links.new(vlen.outputs["Value"], apron_r.inputs["Value"])

    mix_yard = nt.nodes.new("ShaderNodeMix")
    mix_yard.data_type = "RGBA"
    mix_yard.inputs["B"].default_value = apron_col
    nt.links.new(apron_r.outputs["Result"], mix_yard.inputs["Factor"])
    nt.links.new(mix_grass.outputs["Result"], mix_yard.inputs["A"])

    # Scanned cliff rock color
    if rc_macro is not None and rc_det is not None:
        rock_mix = pbr._mix_rgba(nt, "MIX", 0.45, rc_macro.outputs["Color"], rc_det.outputs["Color"])
        rock_sock = pbr._mix_rgba(nt, "MULTIPLY", 1.0, rock_mix, rock_tint)
    else:
        rock_sock = (*rock_tint, 1.0)

    # Steep slope -> scanned craggy rock! (More exposed rock on highland_ridge & river_gorge)
    slope_ramp = nt.nodes.new("ShaderNodeValToRGB")
    slope_ramp.color_ramp.elements[0].position = 0.70 if biome in ("highland_ridge", "river_gorge") else 0.64
    slope_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    slope_ramp.color_ramp.elements[1].position = 0.92 if biome in ("highland_ridge", "river_gorge") else 0.86
    slope_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(sep_n.outputs["Z"], slope_ramp.inputs["Fac"])

    mix_rock = nt.nodes.new("ShaderNodeMix")
    mix_rock.data_type = "RGBA"
    nt.links.new(slope_ramp.outputs["Color"], mix_rock.inputs["Factor"])
    nt.links.new(mix_yard.outputs["Result"], mix_rock.inputs["A"])
    if isinstance(rock_sock, tuple):
        mix_rock.inputs["B"].default_value = rock_sock
    else:
        nt.links.new(rock_sock, mix_rock.inputs["B"])

    # Low shoreline sand/pebble wet band near water level
    if biome in ("coast", "river_gorge"):
        shore_lo = -3.8 if biome == "coast" else -36.0
        shore_hi = -0.8 if biome == "coast" else -24.0
        shore_mr = nt.nodes.new("ShaderNodeMapRange")
        shore_mr.clamp = True
        shore_mr.inputs["From Min"].default_value = shore_lo
        shore_mr.inputs["From Max"].default_value = shore_hi
        shore_mr.inputs["To Min"].default_value = 0.85
        shore_mr.inputs["To Max"].default_value = 0.0
        nt.links.new(sep_p.outputs["Z"], shore_mr.inputs["Value"])
        mix_shore = nt.nodes.new("ShaderNodeMix")
        mix_shore.data_type = "RGBA"
        mix_shore.inputs["B"].default_value = (0.12, 0.11, 0.09, 1.0)
        nt.links.new(shore_mr.outputs["Result"], mix_shore.inputs["Factor"])
        nt.links.new(mix_rock.outputs["Result"], mix_shore.inputs["A"])
        surf_col = mix_shore.outputs["Result"]
    else:
        surf_col = mix_rock.outputs["Result"]

    # Organic micro-mottling
    mix_det = nt.nodes.new("ShaderNodeMix")
    mix_det.data_type = "RGBA"
    mix_det.blend_type = "MULTIPLY"
    mix_det.inputs["Factor"].default_value = 0.34
    nt.links.new(surf_col, mix_det.inputs["A"])
    nt.links.new(n_micro.outputs["Color"], mix_det.inputs["B"])
    nt.links.new(mix_det.outputs["Result"], bsdf.inputs["Base Color"])

    # Layered scanned cliff_rock displacement bump + micro-soil bump!
    normal_sock = None
    if rd_macro is not None:
        b1 = nt.nodes.new("ShaderNodeBump")
        b1.inputs["Strength"].default_value = 0.72 if biome in ("highland_ridge", "river_gorge") else 0.42
        b1.inputs["Distance"].default_value = 0.95
        nt.links.new(rd_macro.outputs["Color"], b1.inputs["Height"])
        normal_sock = b1.outputs["Normal"]
    if rd_det is not None:
        b2 = nt.nodes.new("ShaderNodeBump")
        b2.inputs["Strength"].default_value = 0.55
        b2.inputs["Distance"].default_value = 0.25
        nt.links.new(rd_det.outputs["Color"], b2.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, b2.inputs["Normal"])
        normal_sock = b2.outputs["Normal"]

    b3 = nt.nodes.new("ShaderNodeBump")
    b3.inputs["Strength"].default_value = 0.38
    b3.inputs["Distance"].default_value = 0.22
    nt.links.new(n_micro.outputs["Fac"], b3.inputs["Height"])
    if normal_sock is not None:
        nt.links.new(normal_sock, b3.inputs["Normal"])
    nt.links.new(b3.outputs["Normal"], bsdf.inputs["Normal"])

    mat.use_fake_user = True
    return mat


def make_water_material(biome: str) -> bpy.types.Material:
    mat_name = f"MAT_ArdenHeroWater_{biome}"
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    if biome == "river_gorge":
        bsdf.inputs["Base Color"].default_value = (0.014, 0.072, 0.082, 1.0)
    else:
        bsdf.inputs["Base Color"].default_value = (0.010, 0.088, 0.125, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.055
    bsdf.inputs["IOR"].default_value = 1.333
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.72

    tc = nt.nodes.new("ShaderNodeTexCoord")
    w1 = nt.nodes.new("ShaderNodeTexNoise")
    w1.inputs["Scale"].default_value = 0.18
    w1.inputs["Detail"].default_value = 7.0
    w1.inputs["Roughness"].default_value = 0.56
    nt.links.new(tc.outputs["Object"], w1.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.11
    bump.inputs["Distance"].default_value = 0.15
    nt.links.new(w1.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.use_fake_user = True
    return mat


def _smoothstep(e0: float, e1: float, x: float) -> float:
    if abs(e1 - e0) < 1e-6:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def build_arden_terrain(
    scene: bpy.types.Scene,
    *,
    biome: str,
    flat_r: float,
    blend_r: float,
    extent: float = 900.0,
    grid_n: int = 160,
    seed: int = 42,
) -> bpy.types.Object:
    """Sculpts crisp biome-faithful Arden terrain tailored to each regional hero archetype."""
    mesh = bpy.data.meshes.new(f"ArdenHeroTerrain_{biome}")
    bm = bmesh.new()
    step = (2.0 * extent) / grid_n
    verts = []

    for iy in range(grid_n + 1):
        row = []
        y = -extent + iy * step
        for ix in range(grid_n + 1):
            x = -extent + ix * step
            r = math.hypot(x, y)
            # Multi-octave organic ridgelines
            h_hills = (
                20.0 * math.sin(x * 0.0062 + seed) * math.cos(y * 0.0056 - seed * 0.4)
                + 11.5 * math.sin((x + y) * 0.0115 + 1.3)
                + 5.5 * math.cos(x * 0.024 - y * 0.019)
                + 2.2 * math.sin(x * 0.052 + y * 0.048)
            )
            crag = 4.5 * abs(math.sin(x * 0.018 + y * 0.014 + seed * 0.3))

            if biome == "forest_valley":
                valley = 0.00018 * (x * x + y * y) + max(0.0, x - 62.0) * 0.16
                raw_z = valley + h_hills * 0.85
                blend = _smoothstep(flat_r * 0.86, flat_r + blend_r, r)
                z = raw_z * blend - 0.10

            elif biome == "highland_ridge":
                # Dramatic craggy mountain cliff plunging beneath the -X cantilevered carrier deck!
                # Solid terrace for X >= -10 (supporting Hangar Monolith, Control Tower & railguns).
                # Beneath West Aux Pad (-28, -54): buttressed retaining deck (X=-44..-12, Y=-70..-38)
                # sits solidly on a stepped granite outcrop at Z ~ -6..-14 so all 4 corner viaduct piers
                # plunge dramatically into solid mountain granite!
                if x < -10.0:
                    cliff_t = _smoothstep(-10.0, -88.0, x)
                    raw_z = -54.0 * cliff_t + (h_hills * 0.65 + crag * 1.4) - 0.25
                    # Keep the granite spur under the buttressed aux-pad retaining deck (-28, -54)
                    # seated at Z=-6..-12 so piers are clearly visible anchoring into rock!
                    d_aux = math.hypot((x + 28.0) / 28.0, (y + 54.0) / 28.0)
                    aux_spur = 1.0 - _smoothstep(0.62, 1.35, d_aux)
                    spur_z = -5.8 - 6.0 * _smoothstep(0.35, 1.0, d_aux) + crag * 0.5
                    raw_z = raw_z * (1.0 - aux_spur) + max(raw_z, spur_z) * aux_spur
                    # Keep the deep gorge directly beneath the carrier flight deck (-85..-12, Y=-24..+24) open!
                    deck_abyss = (1.0 - _smoothstep(18.0, 32.0, abs(y))) * _smoothstep(-10.0, -28.0, x)
                    raw_z = raw_z * (1.0 - 0.65 * deck_abyss) + (-56.0) * (0.65 * deck_abyss)
                    z = raw_z
                else:
                    ridge_rise = max(0.0, x - 88.0) * 0.36 + 0.00024 * (y * y)
                    raw_z = ridge_rise + h_hills * 1.15 + crag * 1.6
                    blend = _smoothstep(flat_r * 0.72, flat_r + blend_r, r)
                    z = raw_z * blend - 0.10

            elif biome == "coast":
                # Turquoise harbor along -X (ocean below Z=-2.4), rolling forested coastal hills inland (+X)
                shore_edge = -56.0 + 3.5 * math.sin(y * 0.025)
                if x < shore_edge:
                    sea_t = _smoothstep(shore_edge, shore_edge - 85.0, x)
                    z = -0.15 * (1.0 - sea_t) + (-16.0 + h_hills * 0.15) * sea_t
                else:
                    inland = max(0.0, x - flat_r * 0.80) * 0.20 + 0.00010 * (y * y)
                    raw_z = inland + max(0.0, h_hills) * 0.85 + crag * 0.6
                    blend = _smoothstep(flat_r * 0.82, flat_r + blend_r, r)
                    z = raw_z * blend - 0.10

            elif biome == "river_gorge":
                # Ironvein Bore: Deep stepped river/excavation canyon running along X in [-24..+24], Y < +42!
                # West rim shelf (-56..-26, Y=-42..+42) supports twin quarry cantilever pads + bore overlook.
                # East rim shelf (+26..+85, Y=-56..+64) supports Crusher Monolith, Silos, Exhaust & Skip-Hoist headhouse.
                # North canyon cliff wall (Y > +44) rises steeply over the Subterranean Bore Cavern portal!
                canyon_cx = 2.0 + 4.0 * math.sin(y * 0.018)
                in_canyon_x = 1.0 - _smoothstep(14.0, 29.0, abs(x - canyon_cx))
                south_open = 1.0 - _smoothstep(32.0, 46.0, y)
                pit_mask = in_canyon_x * south_open

                # Outer canyon walls rising around the mine site
                outer_hills = _smoothstep(flat_r * 0.78, flat_r + blend_r, r) * (32.0 + h_hills * 1.1 + crag * 2.2)
                north_cliff = _smoothstep(48.0, 125.0, y) * (42.0 + h_hills * 0.8 + crag * 2.5)
                east_ridge = _smoothstep(86.0, 185.0, x) * (28.0 + crag * 2.0)

                base_z = -0.12 + outer_hills + north_cliff + east_ridge
                # Flatten the working rim shelves cleanly
                west_shelf = (1.0 - _smoothstep(24.0, 38.0, abs(x + 42.0))) * (1.0 - _smoothstep(38.0, 52.0, abs(y)))
                east_shelf = (1.0 - _smoothstep(28.0, 44.0, abs(x - 56.0))) * (1.0 - _smoothstep(54.0, 72.0, abs(y - 6.0)))
                portal_pad = 1.0 - _smoothstep(18.0, 32.0, math.hypot(x + 8.0, y - 42.0))
                shelf = max(west_shelf, east_shelf, portal_pad)
                base_z = base_z * (1.0 - shelf) + (-0.12) * shelf

                # Plunge the canyon excavation gorge down to Z = -34m beneath the 84m Excavator Bridge!
                z = base_z * (1.0 - pit_mask) + (-34.0 + crag * 0.8) * pit_mask

            else:
                blend = _smoothstep(flat_r * 0.85, flat_r + blend_r, r)
                z = h_hills * blend - 0.10

            row.append(bm.verts.new((x, y, z)))
        verts.append(row)

    for iy in range(grid_n):
        for ix in range(grid_n):
            bm.faces.new((
                verts[iy][ix],
                verts[iy][ix + 1],
                verts[iy + 1][ix + 1],
                verts[iy + 1][ix],
            ))
    bm.normal_update()
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(f"ArdenHeroTerrain_{biome}", mesh)
    obj.data.materials.append(make_arden_terrain_material(biome))
    scene.collection.objects.link(obj)

    if biome in ("coast", "river_gorge"):
        wz = -2.4 if biome == "coast" else -29.5
        w_mesh = bpy.data.meshes.new(f"ArdenWater_{biome}")
        w_bm = bmesh.new()
        bmesh.ops.create_grid(w_bm, x_segments=8, y_segments=8, size=extent * 1.4)
        w_bm.to_mesh(w_mesh)
        w_bm.free()
        w_obj = bpy.data.objects.new(f"ArdenWater_{biome}", w_mesh)
        w_obj.location = Vector((-extent * 0.30 if biome == "coast" else 0.0, 0.0, wz))
        w_obj.data.materials.append(make_water_material(biome))
        scene.collection.objects.link(w_obj)

    return obj


# ===========================================================================
# 3. 100% Real Scanned-PBR Modular Kit Library (ZERO Clay Fallbacks!)
# ===========================================================================

def build_arden_mil45_palette() -> dict[str, bpy.types.Material]:
    """Builds the authentic `military_v4_5` dual-scale scanned PBR palette tuned for temperate Arden (ZERO arctic snow!)."""
    mats = m45.build_mil45_palette()
    pfx = "ARD_MIL45"

    mats["mk_concrete"] = m45._make_world_triplanar_pbr(
        f"{pfx}_concrete_brutalist", "concrete_brutalist",
        tint=(0.40, 0.43, 0.46),
        macro_scale=0.105, detail_scale=0.34, detail_blend=0.54,
        metallic=0.0, rough_lo=0.64, rough_hi=0.95, rough_bias=0.02,
        normal_strength=1.40, bump_strength=1.00, bump_distance=0.14,
        streak_amount=0.22, snow_amount=0.0, ao_distance=3.4, ao_strength=0.76,
        edge_wear=0.38, is_metal=False,
    )
    mats["mk_armor_hull"] = m45._make_world_triplanar_pbr(
        f"{pfx}_armor_hull", "brushed_titanium",
        tint=(0.30, 0.36, 0.38),
        macro_scale=0.14, detail_scale=0.38, detail_blend=0.22,
        metallic=0.66, rough_lo=0.32, rough_hi=0.72, rough_bias=-0.06,
        normal_strength=1.20, bump_strength=0.82, bump_distance=0.065,
        streak_amount=0.08, snow_amount=0.0, ao_distance=2.4, ao_strength=0.68,
        edge_wear=0.45, is_metal=True,
    )
    mats["mk_gunmetal"] = m45._make_world_triplanar_pbr(
        f"{pfx}_forged_gunmetal", "brushed_titanium",
        tint=(0.18, 0.22, 0.25),
        macro_scale=0.16, detail_scale=0.44, detail_blend=0.24,
        metallic=0.84, rough_lo=0.26, rough_hi=0.64, rough_bias=-0.08,
        normal_strength=1.12, bump_strength=0.76, bump_distance=0.055,
        streak_amount=0.06, snow_amount=0.0, ao_distance=2.0, ao_strength=0.65,
        edge_wear=0.50, is_metal=True,
    )
    mats["mk_steel_frame"] = m45._make_world_triplanar_pbr(
        f"{pfx}_steel_frame", "brushed_titanium",
        tint=(0.24, 0.29, 0.34),
        macro_scale=0.18, detail_scale=0.46, detail_blend=0.24,
        metallic=0.78, rough_lo=0.30, rough_hi=0.68, rough_bias=-0.04,
        normal_strength=1.15, bump_strength=0.74, bump_distance=0.05,
        streak_amount=0.06, snow_amount=0.0, ao_distance=1.6, ao_strength=0.62,
        edge_wear=0.48, is_metal=True,
    )
    mats["mkv_olive_armor"] = m45._make_world_triplanar_pbr(
        f"{pfx}_mkv_olive_era", "brushed_titanium",
        tint=(0.24, 0.34, 0.26),
        macro_scale=0.22, detail_scale=0.55, detail_blend=0.25,
        metallic=0.48, rough_lo=0.38, rough_hi=0.78, rough_bias=0.02,
        normal_strength=1.15, bump_strength=0.78, bump_distance=0.045,
        streak_amount=0.06, snow_amount=0.0, ao_distance=1.4, ao_strength=0.64,
        edge_wear=0.48, is_metal=True,
    )
    mats["mkv_blast_steel"] = m45._make_world_triplanar_pbr(
        f"{pfx}_mkv_blast_steel", "brushed_titanium",
        tint=(0.16, 0.19, 0.22),
        macro_scale=0.22, detail_scale=0.55, detail_blend=0.25,
        metallic=0.86, rough_lo=0.28, rough_hi=0.66, rough_bias=-0.06,
        normal_strength=1.08, bump_strength=0.68, bump_distance=0.04,
        streak_amount=0.05, snow_amount=0.0, ao_distance=1.2, ao_strength=0.62,
        edge_wear=0.52, is_metal=True,
    )
    for m in mats.values():
        m.use_fake_user = True
    return mats


class HeroPBRMeshLibrary:
    """Builds and caches 100% real scanned-PBR Mesh datablocks for all hero kits — ZERO clay fallbacks."""

    def __init__(self, reg_by_id: dict[str, dict[str, Any]]) -> None:
        self.reg_by_id = reg_by_id
        self.caches: dict[str, dict[str, bpy.types.Mesh]] = {}
        self.variant_mats: dict[str, dict[str, bpy.types.Material]] = {}
        self.variant_meshes: dict[str, bpy.types.Mesh] = {}
        self.mc3_meshes: dict[str, bpy.types.Mesh] = {}
        self._mc3_ui_ready = False
        self.clay_fallbacks = 0

    def _mark_persistent(self, mesh_dict: dict[str, bpy.types.Mesh]) -> None:
        for mesh in mesh_dict.values():
            mesh.use_fake_user = True
            for mat in mesh.materials:
                if mat is not None:
                    mat.use_fake_user = True

    def ensure_kit(self, culture: str, needed_ids: list[str] | None = None) -> None:
        if culture in self.caches:
            if not needed_ids or all(pid in self.caches[culture] for pid in needed_ids):
                return

        t0 = time.time()
        if culture == "arden_outpost_v1":
            mats = ard.build_arden_palette("morning")
            res = ard.build_arden_kit_cache(mats, export_dir=None, verbose=False)
            self.caches[culture] = res[0] if isinstance(res, tuple) else res
        elif culture == "starport_town_v2":
            mats = st2.build_starport_town_v2_materials("frontier_civic")
            res = st2.build_starport_town_v2_kit_cache(mats, export_dir=None, verbose=False)
            self.caches[culture] = res[0] if isinstance(res, tuple) else res
        elif culture == "cargo_hub_v1":
            mats = cg1.build_cargo_hub_v1_materials("harbor_port")
            res = cg1.build_cargo_hub_v1_kit_cache(mats, export_dir=None, verbose=False)
            self.caches[culture] = res[0] if isinstance(res, tuple) else res
        elif culture == "mine_v3":
            mats = mn3.build_mine_v3_materials("megamine")
            res = mn3.build_mine_v3_kit_cache(mats, export_dir=None, verbose=False)
            self.caches[culture] = res[0] if isinstance(res, tuple) else res
        elif culture == "military_v4_5":
            mats = build_arden_mil45_palette()
            self.caches[culture] = m45.build_mil45_cache(mats, export_dir=None)
        elif culture == "micro_kit":
            mats = mk.build_theme_materials(
                "biodome_colony", climate="temperate", climate_amount=0.20, wealth=0.76, wear=0.28,
            )
            self.caches[culture] = mk.build_micro_kit_cache(mats, part_ids=needed_ids, export_dir=None, verbose=False)
        elif culture == "micro_kit_frontier":
            mats = mkf.build_theme_materials(
                "biodome_colony", climate="temperate", climate_amount=0.25, wealth=0.72, wear=0.30,
            )
            self.caches[culture] = mkf.build_micro_kit_frontier_cache(mats, part_ids=needed_ids, export_dir=None, verbose=False)
        elif culture == "micro_kit_living_civic":
            self.caches[culture] = mkl.build_living_civic_cache(part_ids=needed_ids, export_dir=None, verbose=False)
        elif culture == "micro_kit_hangar_armory":
            self.caches[culture] = mkh.build_hangar_armory_cache(part_ids=needed_ids, export_dir=None, verbose=False)
        else:
            self.caches[culture] = {}

        self._mark_persistent(self.caches[culture])
        print(f"  [PBR-KIT] Built '{culture}' ({len(self.caches[culture])} meshes) in {time.time() - t0:.1f}s", flush=True)

    def _get_variant_mesh(self, pid: str) -> bpy.types.Mesh:
        if pid in self.variant_meshes:
            return self.variant_meshes[pid]
        # Prefer military_v4_5 cache for military_heavy variants if already built
        if "military_v4_5" in self.caches and pid in self.caches["military_v4_5"]:
            m = self.caches["military_v4_5"][pid]
            self.variant_meshes[pid] = m
            return m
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

    def _get_mc3_mesh(self, pid: str) -> bpy.types.Mesh:
        if pid in self.mc3_meshes:
            return self.mc3_meshes[pid]
        if not self._mc3_ui_ready:
            mc3.ensure_military_v3_ui_textures()
            self._mc3_ui_ready = True
        before = set(bpy.data.objects)
        main_obj, _col_obj, _meta = mc3.build_component(pid, biome="pelagos")
        mesh = main_obj.data
        mesh.name = f"MC3_{pid}"
        mesh.use_fake_user = True
        for mat in mesh.materials:
            if mat is not None:
                mat.use_fake_user = True
        # Clean up temporary builder objects so nothing stays at world origin
        for o in list(bpy.data.objects):
            if o not in before:
                bpy.data.objects.remove(o, do_unlink=True)
        self.mc3_meshes[pid] = mesh
        return mesh

    def get_mesh(self, pid: str) -> bpy.types.Mesh:
        info = self.reg_by_id[pid]
        culture = info["culture"]

        if culture == "military_v3":
            return self._get_mc3_mesh(pid)
        if culture == "micro_kit_variants":
            return self._get_variant_mesh(pid)

        if culture not in self.caches:
            self.ensure_kit(culture)
        if pid in self.caches.get(culture, {}):
            return self.caches[culture][pid]

        raise RuntimeError(f"STRICT PBR CHECK FAILED: part '{pid}' (culture='{culture}') missing from scanned PBR cache!")


# ===========================================================================
# 4. Real 171k-tri Wyvern V4.5 + 5 Deployed Landing Gear GLBs (Satin-Matte PBR)
# ===========================================================================

class WyvernArdenCache(m4.WyvernFleetCache):
    """Imports real 171k-tri Wyvern V4.5 + all 5 deployed landing gear GLBs with clean Arden titanium PBR."""

    def _get_wyvern_mat(self, slot_name: str) -> bpy.types.Material:
        key = f"ARD_Wyvern_{slot_name}"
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
    tag: str = "HeroShip_WyvernV45",
    yaw_offset_deg: float = 0.0,
) -> None:
    """Raycasts straight down onto the landing pad tarmac so all 5 landing gear feet sit dead-flush!"""
    cx, cy, cz = [float(v) for v in pad["centre"]]
    nx, ny, _ = pad.get("nose", [-1.0, 0.0, 0.0])
    # Wyvern local nose points along -Y -> rotating (0, -1) by yaw gives (sin(yaw), -cos(yaw)) = (nx, ny)
    yaw_deg = math.degrees(math.atan2(nx, -ny)) + yaw_offset_deg

    deps = bpy.context.evaluated_depsgraph_get()
    hit, loc, _nor, _idx, _obj, _mat = scene.ray_cast(
        deps, Vector((cx, cy, cz + 14.0)), Vector((0.0, 0.0, -1.0)),
    )
    ground_z = (loc.z + 0.02) if hit else (cz + 0.02)
    tris = wyverns.place(site_col, (cx, cy, ground_z), yaw_deg=yaw_deg, scale=1.0, tag=tag)
    print(f"  [WYVERN] Placed {tag} ({tris:,d} tris) on '{pad['name']}' at ({cx:.1f}, {cy:.1f}, {ground_z:.2f}) yaw={yaw_deg:.1f}°", flush=True)


# ===========================================================================
# 5. Modular Site V2 Full-PBR Instancer & Background Conifer Forest
# ===========================================================================

def instantiate_site(
    scene: bpy.types.Scene,
    site_json_path: Path,
    lib: HeroPBRMeshLibrary,
    wyverns: WyvernArdenCache,
    *,
    extra_wyvern_pads: tuple[int, ...] = (0,),
    wyvern_yaw_offsets: dict[int, float] | None = None,
) -> dict[str, Any]:
    doc = json.loads(site_json_path.read_text(encoding="utf-8"))
    part_ids = doc["block_part_ids"]

    # Ensure every needed kit is cached cleanly
    needed_by_culture: dict[str, list[str]] = {}
    for pid in part_ids:
        cult = lib.reg_by_id[pid]["culture"]
        needed_by_culture.setdefault(cult, []).append(pid)
    for cult, pids in needed_by_culture.items():
        if cult not in ("military_v3", "micro_kit_variants"):
            lib.ensure_kit(cult, pids)

    site_col = bpy.data.collections.new(doc["name"])
    scene.collection.children.link(site_col)

    placed = 0
    for idx, row in enumerate(doc["instances"]):
        pid = part_ids[row[0]]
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
        placed += 1

    bpy.context.view_layer.update()

    # Ground real 171k-tri Wyvern V4.5 gunships on designated landing pads (exact raycast!)
    yaw_offs = wyvern_yaw_offsets or {}
    pads = doc.get("pads", [])
    for pi in extra_wyvern_pads:
        if 0 <= pi < len(pads):
            place_wyvern_on_pad(
                scene, site_col, wyverns, pads[pi],
                tag=f"Wyvern_{doc['name']}_pad{pi}",
                yaw_offset_deg=yaw_offs.get(pi, 0.0),
            )

    # Warm practical architectural point lights from the JSON report
    for i, lgt in enumerate(doc.get("lights", [])):
        lx, ly, lz = lgt["point"]
        cr, cg, cb = lgt.get("colour", [1.0, 0.9, 0.75])
        ldata = bpy.data.lights.new(f"SiteLight_{i:02d}", type="POINT")
        ldata.energy = float(lgt.get("lumens_suggested", 90000.0)) * 0.06
        ldata.color = (cr, cg, cb)
        ldata.shadow_soft_size = 1.1
        lobj = bpy.data.objects.new(f"SiteLight_{i:02d}", ldata)
        lobj.location = Vector((lx, ly, lz))
        site_col.objects.link(lobj)

    print(
        f"  [SITE] Instanced {placed} full-PBR Nanite parts ({len(part_ids)} unique, clay_fallbacks={lib.clay_fallbacks}) "
        f"for {doc['title']} ({doc['name']})",
        flush=True,
    )
    return doc


def scatter_background_forest(
    scene: bpy.types.Scene,
    conifer_mesh: bpy.types.Mesh,
    terrain_obj: bpy.types.Object,
    *,
    inner_r: float,
    outer_r: float,
    count: int,
    seed: int,
    eye: tuple[float, float, float],
    exclude_x_less_than: float | None = None,
    exclude_boxes: list[tuple[float, float, float, float]] | None = None,
) -> None:
    """Scatters lush Arden scanned-PBR conifers on surrounding hills while keeping camera & pads 100% clear."""
    rng = random.Random(seed)
    col = bpy.data.collections.new("ArdenBackdropForest")
    scene.collection.children.link(col)
    exclude_boxes = exclude_boxes or []
    eye_v = Vector(eye)
    deps = bpy.context.evaluated_depsgraph_get()
    terrain_eval = terrain_obj.evaluated_get(deps)
    inv_m = terrain_eval.matrix_world.inverted()

    placed = 0
    tries = 0
    while placed < count and tries < count * 12:
        tries += 1
        ang = rng.uniform(0.0, math.tau)
        rad = rng.uniform(inner_r, outer_r)
        x = rad * math.cos(ang)
        y = rad * math.sin(ang)
        if exclude_x_less_than is not None and x < exclude_x_less_than:
            continue
        if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in exclude_boxes):
            continue
        # Keep foreground around camera clean
        if math.hypot(x - eye_v.x, y - eye_v.y) < 36.0:
            continue

        hit, loc, nor, _ = terrain_eval.ray_cast(inv_m @ Vector((x, y, 280.0)), Vector((0.0, 0.0, -1.0)))
        if not hit:
            continue
        wloc = terrain_eval.matrix_world @ loc
        if wloc.z < -0.3 or nor.z < 0.72:
            continue

        obj = bpy.data.objects.new(f"BgConifer_{placed:03d}", conifer_mesh)
        obj.location = Vector((wloc.x, wloc.y, wloc.z - 0.55))
        obj.rotation_euler = Euler((0.0, 0.0, rng.uniform(0.0, math.tau)), "XYZ")
        sc = rng.uniform(1.10, 1.75)
        obj.scale = Vector((sc, sc, sc))
        col.objects.link(obj)
        placed += 1


# ===========================================================================
# 6. Native Blender 2x2 Showcase Contact Sheet
# ===========================================================================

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
        row = 1 - (idx // 2)  # Blender Y=0 is bottom
        canvas[row * th : (row + 1) * th, col * tw : (col + 1) * tw, :] = px
    out_im = bpy.data.images.new("ArdenHeroAuditSheet", width=W, height=H, alpha=False)
    out_im.pixels.foreach_set(canvas.ravel())
    out_im.filepath_raw = str(out_path)
    out_im.file_format = "JPEG"
    out_im.save()
    bpy.data.images.remove(out_im)
    print(f"[AUDIT] Saved 2x2 full-PBR contact sheet -> {out_path}", flush=True)


# ===========================================================================
# 7. 4-Shot Hero Audit Roster (4 Distinct Arden Regional Hero Archetypes!)
# ===========================================================================

AUDIT_SHOTS: list[dict[str, Any]] = [
    {
        "id": "audit_1_timberline_port",
        "site": "arden_loc_36",
        "biome": "forest_valley",
        "eye": (-124.0, -86.0, 42.0),
        "target": (10.0, -4.0, 9.0),
        "lens": 28.0,
        "sun_elev": 23.0,
        "sun_azim": -138.0,  # Warm golden raking light from SW front-quarter!
        "sun_energy": 4.2,
        "exposure": 0.05,
        "wyvern_pads": (0, 2),
        "wyvern_yaws": {0: 14.0, 2: -18.0},
        "bg_trees": 180,
        "bg_exclude_x": None,
        "bg_exclude_boxes": [(-85.0, -96.0, 88.0, 74.0)],
    },
    {
        "id": "audit_2_fort_halberd",
        "site": "arden_loc_38",
        "biome": "highland_ridge",
        "eye": (-154.0, -104.0, 48.0),
        "target": (8.0, -6.0, 12.0),
        "lens": 26.0,
        "sun_elev": 24.0,
        "sun_azim": -142.0,  # Warm front-quarter golden light illuminating hangar facade, flight deck & aux pad!
        "sun_energy": 4.5,
        "exposure": 0.12,
        "wyvern_pads": (0, 2),  # 1 Wyvern on carrier flight deck + 1 Wyvern on buttressed aux pad!
        "wyvern_yaws": {0: 0.0, 2: -24.0},
        "bg_trees": 135,
        "bg_exclude_x": -8.0,
        "bg_exclude_boxes": [(-95.0, -98.0, 98.0, 96.0)],
    },
    {
        "id": "audit_3_osprey_freight_terminal",
        "site": "arden_loc_42",
        "biome": "coast",
        "eye": (-158.0, -108.0, 52.0),
        "target": (12.0, 6.0, 14.0),
        "lens": 26.0,
        "sun_elev": 22.0,
        "sun_azim": -132.0,  # Crisp golden coastal raking light across twin cranes & bay reflections!
        "sun_energy": 4.2,
        "exposure": 0.05,
        "wyvern_pads": (0,),
        "wyvern_yaws": {0: 12.0},
        "bg_trees": 140,
        "bg_exclude_x": -46.0,
        "bg_exclude_boxes": [(-85.0, -92.0, 110.0, 120.0)],
    },
    {
        "id": "audit_4_ironvein_bore",
        "site": "arden_loc_44",
        "biome": "river_gorge",
        "eye": (-146.0, -106.0, 54.0),
        "target": (14.0, -4.0, 12.0),
        "lens": 25.0,
        "sun_elev": 24.0,
        "sun_azim": -145.0,  # Golden light plunging into the iron-rich canyon bore pit & 84m excavator bridge!
        "sun_energy": 4.4,
        "exposure": 0.08,
        "wyvern_pads": (0,),
        "wyvern_yaws": {0: 16.0},
        "bg_trees": 150,
        "bg_exclude_x": None,
        "bg_exclude_boxes": [(-72.0, -70.0, 96.0, 118.0), (-26.0, -240.0, 28.0, 48.0)],
    },
]


def main() -> None:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--width", type=int, default=1600)
    parser.add_argument("--height", type=int, default=900)
    parser.add_argument("--only", type=str, default="")
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    args, _ = parser.parse_known_args(argv)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    reg_raw = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    reg_by_id: dict[str, dict[str, Any]] = {}
    for kit in reg_raw["modular_kits"]:
        for p in kit["parts"]:
            rec = dict(p)
            rec["culture"] = kit["culture"]
            reg_by_id[p["id"]] = rec

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    lib = HeroPBRMeshLibrary(reg_by_id)
    wyverns = WyvernArdenCache()

    # Pre-warm shared arden_outpost_v1 kit once (supplies scanned-PBR conifers across all 4 shots!)
    lib.ensure_kit("arden_outpost_v1")
    conifer_mesh = lib.get_mesh("ard_forest_conifer_hero_cluster")

    only_set = {s.strip() for s in args.only.split(",") if s.strip()}
    summary: list[dict[str, Any]] = []
    rendered_paths: list[Path] = []
    t_all = time.time()

    for shot in AUDIT_SHOTS:
        if only_set and shot["id"] not in only_set and shot["site"] not in only_set:
            continue
        t0 = time.time()
        print(f"\n=== Rendering Full-PBR Hero Audit: {shot['id']} ({shot['site']}) ===", flush=True)
        clear_scene_objects(scene)
        info = configure_cycles(
            scene,
            samples=args.samples,
            width=args.width,
            height=args.height,
            exposure=shot["exposure"],
        )
        setup_arden_atmosphere(
            scene,
            sun_elev_deg=shot["sun_elev"],
            sun_azim_deg=shot["sun_azim"],
            sun_energy=shot["sun_energy"],
        )

        site_path = PLACES_DIR / f"{shot['site']}.json"
        doc = instantiate_site(
            scene,
            site_path,
            lib,
            wyverns,
            extra_wyvern_pads=shot["wyvern_pads"],
            wyvern_yaw_offsets=shot["wyvern_yaws"],
        )
        terrain_obj = build_arden_terrain(
            scene,
            biome=shot["biome"],
            flat_r=float(doc["flat_radius_m"]),
            blend_r=float(doc["blend_radius_m"]),
            extent=880.0,
            grid_n=160,
            seed=int(doc["seed"]),
        )
        bpy.context.view_layer.update()

        scatter_background_forest(
            scene,
            conifer_mesh,
            terrain_obj,
            inner_r=float(doc["flat_radius_m"]) - 4.0,
            outer_r=float(doc["flat_radius_m"]) + 240.0,
            count=shot["bg_trees"],
            seed=int(doc["seed"]) + 77,
            eye=shot["eye"],
            exclude_x_less_than=shot["bg_exclude_x"],
            exclude_boxes=shot["bg_exclude_boxes"],
        )

        set_camera(scene, shot["eye"], shot["target"], lens=shot["lens"])
        out_jpg = OUT_DIR / f"{shot['id']}.jpg"
        scene.render.filepath = str(out_jpg)
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        backend = info.get("device", "CPU") if isinstance(info, dict) else str(info)
        print(f"  [DONE] {out_jpg.name} ({backend}, {args.samples} spp) in {dt:.1f}s", flush=True)
        rendered_paths.append(out_jpg)
        summary.append({
            "id": shot["id"],
            "site": shot["site"],
            "title": doc["title"],
            "biome": shot["biome"],
            "backend": backend,
            "samples": args.samples,
            "clay_fallbacks": lib.clay_fallbacks,
            "seconds": round(dt, 1),
            "output": str(out_jpg.relative_to(REPO_ROOT)),
        })

    if len(rendered_paths) == 4:
        build_contact_sheet_2x2(rendered_paths, OUT_DIR / "audit_contact_sheet_2x2.jpg")

    (OUT_DIR / "audit_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"\nAll full-PBR hero audit renders complete in {time.time() - t_all:.1f}s -> {OUT_DIR}", flush=True)


if __name__ == "__main__":
    main()
