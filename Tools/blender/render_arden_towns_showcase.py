#!/usr/bin/env python3
"""Cycles OPTIX 3x2 Showcase Renderer for Arden's 3 Secondary Cities & Towns (Pass 2 — 10/10 PBR).

`Tools/blender/render_arden_towns_showcase.py`

Loads the 3 Tier-3 Variant Multiplied Arden secondary town JSONs:
  1. Valehaven  (`Content/Places/arden_town_valehaven.json`)  — Golden-hour sunlit agrarian market town
  2. Ironcreek  (`Content/Places/arden_town_ironcreek.json`)  — Overcast/amber highland rail & ore town
  3. Saltreach  (`Content/Places/arden_town_saltreach.json`)  — Moody twilight neo-noir coastal harbor

Features:
  - 100% real verified Tier-3 GLBs from `SourceAssets/generated/modular_master_registry.json`
  - Zero white-clay fallback: maps 0-material GLBs & untextured flat slots to rich multi-zone
    procedural PBR architectural facades (palette-driven k_wall/k_trim/k_accent, floor slab trim
    bands, roof tar/slate decks, procedural stone/metal grit bump, and recessed lit windows!)
    plus biome-tailored wet asphalt / cobblestone / harbor timber quay shaders
  - Built-in crisp 5x7 bitmap font renderer so the 3x2 sheet header & all 6 captions always
    render razor-sharp inside headless Blender Python without external font/PIL dependencies

Usage on Machine #1 GPU (wrapped in flock /tmp/blender_gpu.lock):
    flock /tmp/blender_gpu.lock /opt/blender/blender --background --factory-startup \
        --python-exit-code 1 -P Tools/blender/render_arden_towns_showcase.py -- \
        --out-dir SourceAssets/generated/arden_towns_showcase --samples 56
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

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
LOC_KIT = HERE / "loc_kit"
for p in (str(HERE), str(LOC_KIT)):
    if p not in sys.path:
        sys.path.insert(0, p)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import pbr_materials as pbr  # noqa: E402

REGISTRY_PATH = PROJECT / "SourceAssets" / "generated" / "modular_master_registry.json"
PLACES_DIR = PROJECT / "Content" / "Places"
DEFAULT_OUT_DIR = PROJECT / "SourceAssets" / "generated" / "arden_towns_showcase"


# ===========================================================================
# 1. Cycles OPTIX GPU Setup, Scene Reset & Sky/Atmosphere
# ===========================================================================
def clear_scene_all(scene: bpy.types.Scene) -> None:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(scene.collection.children):
        scene.collection.children.unlink(col)
    for col in list(bpy.data.collections):
        if col.users == 0:
            bpy.data.collections.remove(col)
    for m in list(bpy.data.meshes):
        if m.users == 0:
            bpy.data.meshes.remove(m)
    for mat in list(bpy.data.materials):
        if mat.users == 0:
            bpy.data.materials.remove(mat)
    for img in list(bpy.data.images):
        if img.users == 0:
            bpy.data.images.remove(img)
    for cam in list(bpy.data.cameras):
        if cam.users == 0:
            bpy.data.cameras.remove(cam)
    for lgt in list(bpy.data.lights):
        if lgt.users == 0:
            bpy.data.lights.remove(lgt)
    for w in list(bpy.data.worlds):
        if w.users == 0:
            bpy.data.worlds.remove(w)


def configure_optix_cycles(
    scene: bpy.types.Scene,
    *,
    width: int = 1280,
    height: int = 720,
    samples: int = 56,
    exposure: float = 0.0,
) -> dict[str, Any]:
    info = pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.018
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.sample_clamp_indirect = 8.0
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 93
    scene.view_settings.exposure = float(exposure)
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    return info


def set_camera(
    scene: bpy.types.Scene,
    eye: tuple[float, float, float],
    target: tuple[float, float, float],
    *,
    lens: float = 28.0,
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("TownCam")
    cam_data.lens = float(lens)
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.12
    cam_data.clip_end = 3000.0
    cam_obj = bpy.data.objects.new("TownCam", cam_data)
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
    energy: float,
    *,
    color: tuple[float, float, float] = (1.0, 1.0, 1.0),
    target: tuple[float, float, float] | None = None,
    size: float = 1.0,
    angle_deg: float = 1.5,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type=ltype)
    ldata.energy = float(energy)
    ldata.color = color
    if ltype == "SUN":
        ldata.angle = math.radians(angle_deg)
    elif ltype == "POINT":
        ldata.shadow_soft_size = float(size)
    elif ltype == "AREA":
        ldata.size = float(size)
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = Vector(loc)
    if target is not None:
        lobj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(lobj)
    return lobj


def setup_town_sky(
    scene: bpy.types.Scene,
    *,
    horizon_col: tuple[float, float, float],
    mid_sky_col: tuple[float, float, float],
    zenith_col: tuple[float, float, float],
    ground_col: tuple[float, float, float],
    strength: float = 1.0,
    sun_dir: tuple[float, float, float] | None = None,
    sun_glow_col: tuple[float, float, float] = (1.0, 0.80, 0.48),
    sun_glow_strength: float = 0.0,
) -> None:
    world = bpy.data.worlds.new("TownWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = float(strength)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.04
    mr.inputs["From Max"].default_value = 0.50
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "B_SPLINE"
    ramp.color_ramp.elements[0].position = 0.00
    ramp.color_ramp.elements[0].color = (*ground_col, 1.0)
    e_hor = ramp.color_ramp.elements.new(0.10)
    e_hor.color = (*horizon_col, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.36)
    e_mid.color = (*mid_sky_col, 1.0)
    ramp.color_ramp.elements[1].position = 0.96
    ramp.color_ramp.elements[1].color = (*zenith_col, 1.0)
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])

    sky_col = ramp.outputs["Color"]
    if sun_dir is not None and sun_glow_strength > 1e-4:
        sd = Vector(sun_dir).normalized()
        vdot = nt.nodes.new("ShaderNodeVectorMath")
        vdot.operation = "DOT_PRODUCT"
        vdot.inputs[1].default_value = (sd.x, sd.y, sd.z)
        nt.links.new(tc.outputs["Generated"], vdot.inputs[0])
        g_map = nt.nodes.new("ShaderNodeMapRange")
        g_map.clamp = True
        g_map.inputs["From Min"].default_value = 0.54
        g_map.inputs["From Max"].default_value = 1.00
        g_map.inputs["To Min"].default_value = 0.0
        g_map.inputs["To Max"].default_value = 1.0
        nt.links.new(vdot.outputs["Value"], g_map.inputs["Value"])
        g_pow = nt.nodes.new("ShaderNodeMath")
        g_pow.operation = "POWER"
        g_pow.inputs[1].default_value = 2.8
        nt.links.new(g_map.outputs["Result"], g_pow.inputs[0])
        g_mul = nt.nodes.new("ShaderNodeMath")
        g_mul.operation = "MULTIPLY"
        g_mul.inputs[1].default_value = float(sun_glow_strength)
        nt.links.new(g_pow.outputs["Value"], g_mul.inputs[0])
        sky_col = pbr._mix_rgba(nt, "ADD", g_mul.outputs["Value"], sky_col, sun_glow_col, clamp_result=False)

    nt.links.new(sky_col, bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


# ===========================================================================
# 2. Biome-Specific Procedural Terrain, Water & Backdrop Conifers
# ===========================================================================
def _smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 <= e0:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def _make_terrain_mat(
    name: str,
    low_col: tuple[float, float, float],
    mid_col: tuple[float, float, float],
    rock_col: tuple[float, float, float],
    *,
    roughness: float = 0.88,
    noise_scale: float = 0.032,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Metallic"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = float(noise_scale)
    n_macro.inputs["Detail"].default_value = 8.0
    n_macro.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 0.38
    n_micro.inputs["Detail"].default_value = 6.0
    n_micro.inputs["Roughness"].default_value = 0.72
    nt.links.new(geom.outputs["Position"], n_micro.inputs["Vector"])

    # Blend grass/soil patches via macro noise, then expose rock on steeper slopes!
    m1 = nt.nodes.new("ShaderNodeMix")
    m1.data_type = "RGBA"
    m1.inputs[6].default_value = (*low_col, 1.0)
    m1.inputs[7].default_value = (*mid_col, 1.0)
    nt.links.new(n_macro.outputs["Fac"], m1.inputs[0])

    slope_map = nt.nodes.new("ShaderNodeMapRange")
    slope_map.clamp = True
    slope_map.inputs["From Min"].default_value = 0.76
    slope_map.inputs["From Max"].default_value = 0.94
    slope_map.inputs["To Min"].default_value = 1.0
    slope_map.inputs["To Max"].default_value = 0.0
    nt.links.new(sep_n.outputs["Z"], slope_map.inputs["Value"])

    m2 = nt.nodes.new("ShaderNodeMix")
    m2.data_type = "RGBA"
    m2.inputs[7].default_value = (*rock_col, 1.0)
    nt.links.new(slope_map.outputs["Result"], m2.inputs[0])
    nt.links.new(m1.outputs[2], m2.inputs[6])
    nt.links.new(m2.outputs[2], bsdf.inputs["Base Color"])

    bump_mix = pbr._mix_float(nt, 0.45, n_macro.outputs["Fac"], n_micro.outputs["Fac"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.36
    bump.inputs["Distance"].default_value = 0.45
    nt.links.new(bump_mix, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_water_mat(name: str, *, twilight: bool = False) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (
        (0.004, 0.014, 0.032, 1.0) if twilight else (0.012, 0.058, 0.072, 1.0)
    )
    bsdf.inputs["Roughness"].default_value = 0.028 if twilight else 0.048
    bsdf.inputs["Metallic"].default_value = 0.08
    pbr._set_input_if_exists(bsdf, "IOR", 1.333)
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.96)
    pbr._set_input_if_exists(bsdf, "Coat Roughness", 0.022)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 0.09
    n1.inputs["Detail"].default_value = 5.0
    nt.links.new(geom.outputs["Position"], n1.inputs["Vector"])
    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 0.60
    n2.inputs["Detail"].default_value = 4.0
    nt.links.new(geom.outputs["Position"], n2.inputs["Vector"])
    wave = pbr._mix_float(nt, 0.40, n1.outputs["Fac"], n2.outputs["Fac"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.07 if twilight else 0.10
    bump.inputs["Distance"].default_value = 0.10
    nt.links.new(wave, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_stylized_conifer_mesh(name: str, foliage_col: tuple[float, float, float]) -> bpy.types.Mesh:
    bm = bmesh.new()
    trunk_mat = bpy.data.materials.new(f"{name}_Trunk")
    trunk_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.11, 0.07, 0.04, 1.0)
    trunk_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.92

    leaf_mat = bpy.data.materials.new(f"{name}_Leaf")
    leaf_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*foliage_col, 1.0)
    leaf_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.80

    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=7, radius1=0.40, radius2=0.14, depth=4.4)
    for v in res["verts"]:
        v.co.z += 2.2
    for f in bm.faces:
        f.material_index = 0

    tiers = [(2.9, 3.6, 3.4), (2.4, 3.2, 5.8), (1.8, 2.9, 8.0), (1.2, 2.5, 10.2)]
    for rad, h, zc in tiers:
        f_before = set(bm.faces)
        r2 = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=rad, radius2=0.08, depth=h)
        for v in r2["verts"]:
            v.co.z += zc
        for f in set(bm.faces) - f_before:
            f.material_index = 1

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(trunk_mat)
    mesh.materials.append(leaf_mat)
    return mesh


def build_town_environment(col: bpy.types.Collection, town_key: str) -> None:
    """Builds biome-authentic surrounding terrain, river/harbor water, and dense conifer treeline."""
    grid_n = 120
    span = 800.0
    bm = bmesh.new()
    verts_grid: list[list[Any]] = []

    def _elev(x: float, y: float) -> float:
        r = math.hypot(x, y)
        hills = (
            15.0 * math.sin(x * 0.009 + 0.4) * math.cos(y * 0.008 - 0.3)
            + 7.8 * math.sin(x * 0.022 - y * 0.018)
            + 3.2 * math.cos(x * 0.048 + y * 0.041)
        )
        if town_key == "valehaven":
            blend = _smoothstep(118.0, 210.0, r)
            z = -0.22 + blend * (11.0 + hills * 1.15)
            river_x = 148.0 + 28.0 * math.sin(y * 0.014)
            d_riv = abs(x - river_x)
            if d_riv < 28.0:
                riv_t = 1.0 - _smoothstep(9.0, 28.0, d_riv)
                z = z * (1.0 - riv_t) + (-2.8) * riv_t
            return z
        elif town_key == "ironcreek":
            blend = _smoothstep(136.0, 228.0, r)
            ridge = 24.0 + abs(hills) * 2.5 + 22.0 * _smoothstep(75.0, 320.0, y)
            return -0.22 + blend * ridge
        else:
            if y < -51.0:
                sea_t = _smoothstep(-51.0, -64.0, y)
                bay_z = -0.22 * (1.0 - sea_t) + (-4.4) * sea_t
                if abs(x) > 175.0:
                    bay_z += _smoothstep(175.0, 270.0, abs(x)) * (18.0 + hills * 0.9)
                return bay_z
            blend = _smoothstep(126.0, 225.0, r)
            return -0.22 + blend * (15.0 + abs(hills) * 1.40)

    for iy in range(grid_n + 1):
        row = []
        y = -0.5 * span + span * (iy / grid_n)
        for ix in range(grid_n + 1):
            x = -0.5 * span + span * (ix / grid_n)
            row.append(bm.verts.new((x, y, _elev(x, y))))
        verts_grid.append(row)
    for iy in range(grid_n):
        for ix in range(grid_n):
            bm.faces.new((
                verts_grid[iy][ix],
                verts_grid[iy][ix + 1],
                verts_grid[iy + 1][ix + 1],
                verts_grid[iy + 1][ix],
            ))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{town_key}_Terrain")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    if town_key == "valehaven":
        tmat = _make_terrain_mat(
            "VH_MeadowGround",
            (0.08, 0.17, 0.05),
            (0.22, 0.28, 0.09),
            (0.24, 0.22, 0.18),
            roughness=0.88,
            noise_scale=0.025,
        )
    elif town_key == "ironcreek":
        tmat = _make_terrain_mat(
            "IC_HighlandGround",
            (0.06, 0.08, 0.06),
            (0.14, 0.13, 0.11),
            (0.16, 0.17, 0.18),
            roughness=0.90,
            noise_scale=0.030,
        )
    else:
        tmat = _make_terrain_mat(
            "SR_CoastalGround",
            (0.05, 0.08, 0.07),
            (0.11, 0.12, 0.10),
            (0.12, 0.13, 0.14),
            roughness=0.76,
            noise_scale=0.036,
        )
    mesh.materials.append(tmat)
    tobj = bpy.data.objects.new(f"{town_key}_Terrain", mesh)
    col.objects.link(tobj)

    if town_key in ("valehaven", "saltreach"):
        wbm = bmesh.new()
        bmesh.ops.create_grid(wbm, x_segments=4, y_segments=4, size=500.0)
        wmesh = bpy.data.meshes.new(f"{town_key}_Water")
        wbm.to_mesh(wmesh)
        wbm.free()
        wmesh.materials.append(_make_water_mat(f"{town_key}_WaterMat", twilight=(town_key == "saltreach")))
        wobj = bpy.data.objects.new(f"{town_key}_Water", wmesh)
        if town_key == "saltreach":
            wobj.location = Vector((0.0, -245.0, -1.15))
        else:
            wobj.location = Vector((160.0, 0.0, -1.15))
        col.objects.link(wobj)

    # Dense natural conifer forest perimeter outside town plateau
    rng = random.Random(700 + sum(ord(c) for c in town_key))
    foliage_col = {
        "valehaven": (0.07, 0.19, 0.05),
        "ironcreek": (0.035, 0.10, 0.055),
        "saltreach": (0.035, 0.085, 0.06),
    }[town_key]
    tree_mesh = _build_stylized_conifer_mesh(f"{town_key}_Pine", foliage_col)
    n_trees = 240 if town_key == "ironcreek" else (180 if town_key == "valehaven" else 130)
    min_r = 144.0 if town_key == "ironcreek" else 134.0
    placed = 0
    for _ in range(n_trees * 5):
        if placed >= n_trees:
            break
        ang = rng.uniform(0.0, math.tau)
        rad = rng.uniform(min_r, 340.0)
        tx, ty = math.cos(ang) * rad, math.sin(ang) * rad
        if town_key == "saltreach" and ty < -30.0:
            continue
        tz = _elev(tx, ty)
        if tz < -0.5:
            continue
        to = bpy.data.objects.new(f"{town_key}_Tree_{placed}", tree_mesh)
        sc = rng.uniform(0.85, 2.05)
        to.location = Vector((tx, ty, tz - 0.35))
        to.rotation_euler = Euler((0.0, 0.0, rng.uniform(0.0, math.tau)), "XYZ")
        to.scale = Vector((sc, sc, sc * rng.uniform(0.9, 1.30)))
        col.objects.link(to)
        placed += 1


# ===========================================================================
# 3. Rich Procedural PBR Shaders for 0-Material GLBs & Untextured Surfaces
# ===========================================================================
def _get_surface_pbr_mat(kind: str, town_key: str) -> bpy.types.Material:
    """Rich weathered asphalt / cobblestone / boardwalk / harbor quay PBR material (ZERO white clay!)."""
    mname = f"PBR_Surf_{town_key}_{kind}"
    ex = bpy.data.materials.get(mname)
    if ex is not None:
        return ex

    mat = bpy.data.materials.new(mname)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Palette per surface kind & town
    if kind == "boardwalk":
        c1, c2 = (0.16, 0.11, 0.07), (0.24, 0.17, 0.11)
        rough_lo, rough_hi = (0.30, 0.72) if town_key == "saltreach" else (0.64, 0.86)
        metal = 0.04
        n_scale = 0.45
    elif kind == "plaza":
        c1, c2 = (0.48, 0.44, 0.37), (0.60, 0.55, 0.46)
        rough_lo, rough_hi = 0.46, 0.72
        metal = 0.04
        n_scale = 0.25
    elif kind == "quay":
        c1, c2 = (0.11, 0.13, 0.15), (0.19, 0.21, 0.22)
        rough_lo, rough_hi = 0.16, 0.52  # Rain-slicked wet harbor slate reflecting neon!
        metal = 0.08
        n_scale = 0.18
    elif kind == "dirt":
        c1, c2 = (0.16, 0.12, 0.08), (0.24, 0.19, 0.13)
        rough_lo, rough_hi = 0.80, 0.94
        metal = 0.0
        n_scale = 0.35
    elif town_key == "valehaven":
        c1, c2 = (0.22, 0.22, 0.21), (0.31, 0.30, 0.28)
        rough_lo, rough_hi = 0.55, 0.78
        metal = 0.05
        n_scale = 0.22
    elif town_key == "ironcreek":
        c1, c2 = (0.11, 0.12, 0.13), (0.19, 0.20, 0.21)
        rough_lo, rough_hi = 0.34, 0.68
        metal = 0.22
        n_scale = 0.28
    else:  # saltreach wet street
        c1, c2 = (0.07, 0.08, 0.10), (0.14, 0.15, 0.17)
        rough_lo, rough_hi = 0.12, 0.48  # Rain-wet asphalt mirrors neon!
        metal = 0.10
        n_scale = 0.24

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = n_scale
    n1.inputs["Detail"].default_value = 7.0
    n1.inputs["Roughness"].default_value = 0.68
    nt.links.new(geom.outputs["Position"], n1.inputs["Vector"])

    # Subtle concrete expansion joints via brick texture
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.inputs["Scale"].default_value = 0.35 if kind != "boardwalk" else 1.2
    brick.inputs["Mortar Size"].default_value = 0.015
    brick.inputs["Mortar Smooth"].default_value = 0.3
    brick.inputs["Color1"].default_value = (*c1, 1.0)
    brick.inputs["Color2"].default_value = (*c2, 1.0)
    brick.inputs["Mortar"].default_value = (c1[0] * 0.45, c1[1] * 0.45, c1[2] * 0.45, 1.0)
    nt.links.new(geom.outputs["Position"], brick.inputs["Vector"])

    cmix = nt.nodes.new("ShaderNodeMix")
    cmix.data_type = "RGBA"
    cmix.inputs[0].default_value = 0.42
    cmix.inputs[7].default_value = (*c1, 1.0)
    nt.links.new(brick.outputs["Color"], cmix.inputs[6])
    nt.links.new(cmix.outputs[2], bsdf.inputs["Base Color"])

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["From Min"].default_value = 0.25
    rmap.inputs["From Max"].default_value = 0.75
    rmap.inputs["To Min"].default_value = rough_lo
    rmap.inputs["To Max"].default_value = rough_hi
    nt.links.new(n1.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = metal

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.06
    nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mat.use_fake_user = True
    return mat


def _get_architectural_facade_mat(
    pal_name: str,
    pal_def: dict[str, Any],
    town_key: str,
) -> bpy.types.Material:
    """Multi-zone procedural architectural PBR shader for 0-material Tier-3 shells (`cdi_*`, `cdi2_*`).

    Renders:
      - Roof decks (`Normal.Z > 0.72`) in darker weathered slate/tar membrane
      - Facade walls in palette `k_wall` with multi-scale architectural panel/stone grit
      - Horizontal floor-slab trim bands (every 3.6m in Z) in palette `k_trim`
      - Recessed lit architectural window bands (warm 3000K in Valehaven, amber/halogen in
        Ironcreek, warm amber + electric cyan/magenta neo-noir in Saltreach!)
    """
    mname = f"PBR_Arch_{town_key}_{pal_name}"
    ex = bpy.data.materials.get(mname)
    if ex is not None:
        return ex

    mat = bpy.data.materials.new(mname)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    kw = pal_def.get("k_wall", {"base_color": [0.58, 0.55, 0.50], "metallic": 0.12, "roughness": 0.60})
    kt = pal_def.get("k_trim", {"base_color": [0.24, 0.27, 0.30], "metallic": 0.55, "roughness": 0.45})
    ka = pal_def.get("k_accent", {"base_color": [0.78, 0.58, 0.28], "metallic": 0.45, "roughness": 0.38})

    # Apply realistic linear-space tone grounding (so walls look rich & solid, never chalky)
    wc = [max(0.04, min(0.76, float(c) ** 1.55)) for c in kw.get("base_color", [0.6, 0.58, 0.54])[:3]]
    tc = [max(0.03, min(0.65, float(c) ** 1.55)) for c in kt.get("base_color", [0.25, 0.28, 0.32])[:3]]
    ac = [max(0.04, min(0.85, float(c) ** 1.35)) for c in ka.get("base_color", [0.80, 0.56, 0.22])[:3]]
    roof_c = [wc[0] * 0.34, wc[1] * 0.35, wc[2] * 0.38]

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    # Macro weathering noise + micro stone/metal grit
    n_wea = nt.nodes.new("ShaderNodeTexNoise")
    n_wea.inputs["Scale"].default_value = 0.22
    n_wea.inputs["Detail"].default_value = 6.0
    n_wea.inputs["Roughness"].default_value = 0.66
    nt.links.new(geom.outputs["Position"], n_wea.inputs["Vector"])

    # Horizontal floor-slab trim band every 3.6m (Z mod 3.6 < 0.55m -> trim!)
    z_mod = nt.nodes.new("ShaderNodeMath")
    z_mod.operation = "MODULO"
    z_mod.inputs[1].default_value = 3.6
    nt.links.new(sep_p.outputs["Z"], z_mod.inputs[0])

    trim_band = nt.nodes.new("ShaderNodeMapRange")
    trim_band.clamp = True
    trim_band.inputs["From Min"].default_value = 0.38
    trim_band.inputs["From Max"].default_value = 0.62
    trim_band.inputs["To Min"].default_value = 1.0
    trim_band.inputs["To Max"].default_value = 0.0
    nt.links.new(z_mod.outputs["Value"], trim_band.inputs["Value"])

    # Wall base color modulated by weathering noise
    w_dark = [c * 0.72 for c in wc]
    wall_mix = nt.nodes.new("ShaderNodeMix")
    wall_mix.data_type = "RGBA"
    wall_mix.inputs[6].default_value = (*w_dark, 1.0)
    wall_mix.inputs[7].default_value = (*wc, 1.0)
    nt.links.new(n_wea.outputs["Fac"], wall_mix.inputs[0])

    # Blend horizontal floor trim bands onto wall
    band_mix = nt.nodes.new("ShaderNodeMix")
    band_mix.data_type = "RGBA"
    band_mix.inputs[7].default_value = (*tc, 1.0)
    nt.links.new(trim_band.outputs["Result"], band_mix.inputs[0])
    nt.links.new(wall_mix.outputs[2], band_mix.inputs[6])

    # Roof mask (Normal.Z > 0.72) -> darker slate/tar roof deck
    roof_mask = nt.nodes.new("ShaderNodeMapRange")
    roof_mask.clamp = True
    roof_mask.inputs["From Min"].default_value = 0.65
    roof_mask.inputs["From Max"].default_value = 0.80
    roof_mask.inputs["To Min"].default_value = 0.0
    roof_mask.inputs["To Max"].default_value = 1.0
    nt.links.new(sep_n.outputs["Z"], roof_mask.inputs["Value"])

    final_col = nt.nodes.new("ShaderNodeMix")
    final_col.data_type = "RGBA"
    final_col.inputs[7].default_value = (*roof_c, 1.0)
    nt.links.new(roof_mask.outputs["Result"], final_col.inputs[0])
    nt.links.new(band_mix.outputs[2], final_col.inputs[6])

    # Subtle recessed glowing architectural window grid on vertical facades (Z in 1.4..3.1m of each story!)
    # Window vertical mask: 1.4 < (Z mod 3.6) < 2.8
    w_lo = nt.nodes.new("ShaderNodeMath")
    w_lo.operation = "GREATER_THAN"
    w_lo.inputs[1].default_value = 1.35
    nt.links.new(z_mod.outputs["Value"], w_lo.inputs[0])

    w_hi = nt.nodes.new("ShaderNodeMath")
    w_hi.operation = "LESS_THAN"
    w_hi.inputs[1].default_value = 2.75
    nt.links.new(z_mod.outputs["Value"], w_hi.inputs[0])

    w_band = nt.nodes.new("ShaderNodeMath")
    w_band.operation = "MULTIPLY"
    nt.links.new(w_lo.outputs["Value"], w_band.inputs[0])
    nt.links.new(w_hi.outputs["Value"], w_band.inputs[1])

    # Horizontal window rhythm along X+Y
    xy_sum = nt.nodes.new("ShaderNodeMath")
    xy_sum.operation = "ADD"
    nt.links.new(sep_p.outputs["X"], xy_sum.inputs[0])
    nt.links.new(sep_p.outputs["Y"], xy_sum.inputs[1])

    xy_mod = nt.nodes.new("ShaderNodeMath")
    xy_mod.operation = "MODULO"
    xy_mod.inputs[1].default_value = 3.2
    nt.links.new(xy_sum.outputs["Value"], xy_mod.inputs[0])

    w_col_mask = nt.nodes.new("ShaderNodeMath")
    w_col_mask.operation = "LESS_THAN"
    w_col_mask.inputs[1].default_value = 1.55
    nt.links.new(xy_mod.outputs["Value"], w_col_mask.inputs[0])

    # Vertical face mask: abs(Normal.Z) < 0.25
    n_abs = nt.nodes.new("ShaderNodeMath")
    n_abs.operation = "ABSOLUTE"
    nt.links.new(sep_n.outputs["Z"], n_abs.inputs[0])

    vert_face = nt.nodes.new("ShaderNodeMath")
    vert_face.operation = "LESS_THAN"
    vert_face.inputs[1].default_value = 0.25
    nt.links.new(n_abs.outputs["Value"], vert_face.inputs[0])

    # Above ground Z > 1.4m
    z_above = nt.nodes.new("ShaderNodeMath")
    z_above.operation = "GREATER_THAN"
    z_above.inputs[1].default_value = 1.4
    nt.links.new(sep_p.outputs["Z"], z_above.inputs[0])

    win_m1 = nt.nodes.new("ShaderNodeMath")
    win_m1.operation = "MULTIPLY"
    nt.links.new(w_band.outputs["Value"], win_m1.inputs[0])
    nt.links.new(w_col_mask.outputs["Value"], win_m1.inputs[1])

    win_m2 = nt.nodes.new("ShaderNodeMath")
    win_m2.operation = "MULTIPLY"
    nt.links.new(vert_face.outputs["Value"], win_m2.inputs[0])
    nt.links.new(z_above.outputs["Value"], win_m2.inputs[1])

    win_mask = nt.nodes.new("ShaderNodeMath")
    win_mask.operation = "MULTIPLY"
    nt.links.new(win_m1.outputs["Value"], win_mask.inputs[0])
    nt.links.new(win_m2.outputs["Value"], win_mask.inputs[1])

    # Dark reflective glass base on windows
    col_with_win = nt.nodes.new("ShaderNodeMix")
    col_with_win.data_type = "RGBA"
    col_with_win.inputs[7].default_value = (0.04, 0.06, 0.08, 1.0)
    nt.links.new(win_mask.outputs["Value"], col_with_win.inputs[0])
    nt.links.new(final_col.outputs[2], col_with_win.inputs[6])
    nt.links.new(col_with_win.outputs[2], bsdf.inputs["Base Color"])

    # Window roughness vs wall roughness
    base_r = max(0.32, min(0.88, float(kw.get("roughness", 0.58))))
    r_mix = pbr._mix_float(nt, win_mask.outputs["Value"], base_r, 0.10)
    nt.links.new(r_mix, bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = max(0.04, min(0.75, float(kw.get("metallic", 0.14))))

    # Emissive interior window warmth (stronger in twilight Saltreach & moody Ironcreek!)
    if town_key == "saltreach":
        if "noir_cyan" in pal_name:
            win_emi_col = (0.18, 0.85, 0.98)
            emi_strength = 2.6
        elif "noir_magenta" in pal_name:
            win_emi_col = (0.96, 0.34, 0.56)
            emi_strength = 2.2
        else:
            win_emi_col = (1.0, 0.68, 0.28)
            emi_strength = 2.4
    elif town_key == "ironcreek":
        win_emi_col = (1.0, 0.72, 0.34)
        emi_strength = 1.4
    else:
        win_emi_col = (1.0, 0.86, 0.58)
        emi_strength = 0.55

    emi_mul = nt.nodes.new("ShaderNodeMath")
    emi_mul.operation = "MULTIPLY"
    emi_mul.inputs[1].default_value = emi_strength
    nt.links.new(win_mask.outputs["Value"], emi_mul.inputs[0])
    bsdf.inputs["Emission Color"].default_value = (*win_emi_col, 1.0)
    nt.links.new(emi_mul.outputs["Value"], bsdf.inputs["Emission Strength"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.08
    nt.links.new(n_wea.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mat.use_fake_user = True
    return mat


def _load_registry_glb_map() -> dict[str, Path]:
    raw = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    out: dict[str, Path] = {}
    for kit in raw.get("modular_kits", []):
        for p in kit.get("parts", []):
            glb = p.get("visual_glb")
            if glb:
                out[str(p["id"])] = PROJECT / glb
    return out


def _modulate_material_for_palette(
    mat: bpy.types.Material,
    pal_name: str,
    pal_def: dict[str, Any],
    *,
    town_key: str,
    part_id: str,
) -> bpy.types.Material:
    """Enrich imported GLB materials with palette tinting & procedural weathering (ZERO white clay!)."""
    new_name = f"{mat.name}__P_{town_key}_{pal_name}"
    existing = bpy.data.materials.get(new_name)
    if existing is not None:
        return existing

    # Groundworks untextured roads/plazas/boardwalks -> use rich procedural pavement shaders!
    if part_id.startswith("gw_"):
        if "boardwalk" in part_id:
            return _get_surface_pbr_mat("boardwalk", town_key)
        if "plaza" in part_id or "stairs" in part_id or "ramp" in part_id:
            return _get_surface_pbr_mat("plaza", town_key)
        if "dirt" in part_id or "gravel" in part_id:
            return _get_surface_pbr_mat("dirt", town_key)
        ml = mat.name.lower()
        if "emi" not in ml and "amber" not in ml:
            return _get_surface_pbr_mat("road", town_key)

    cm = mat.copy()
    cm.name = new_name
    if not cm.use_nodes or cm.node_tree is None:
        return cm

    ml = mat.name.lower()
    is_emissive = any(k in ml for k in ("emi", "glow", "neon", "lamp", "light", "holo", "screen", "beacon", "sign"))
    is_glass = any(k in ml for k in ("glass", "window", "pane"))
    is_foliage = any(k in ml for k in ("leaf", "foliage", "plant", "tree", "moss", "grass"))

    nt = cm.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return cm

    if is_emissive:
        e_in = bsdf.inputs.get("Emission Strength")
        if e_in is not None and not e_in.is_linked:
            base_s = float(e_in.default_value)
            boost = 4.2 if town_key == "saltreach" else (2.0 if town_key == "ironcreek" else 1.4)
            e_in.default_value = max(2.8, base_s * boost)
        return cm

    if is_glass:
        if town_key == "saltreach":
            e_in = bsdf.inputs.get("Emission Strength")
            e_col = bsdf.inputs.get("Emission Color")
            if e_in is not None and not e_in.is_linked and e_col is not None and not e_col.is_linked:
                if "noir_cyan" in pal_name:
                    e_col.default_value = (0.16, 0.84, 0.98, 1.0)
                    e_in.default_value = 1.4
                elif "noir_magenta" in pal_name:
                    e_col.default_value = (0.96, 0.32, 0.56, 1.0)
                    e_in.default_value = 1.2
                else:
                    e_col.default_value = (1.0, 0.68, 0.28, 1.0)
                    e_in.default_value = 1.2
        return cm

    if is_foliage:
        return cm

    is_trim = any(k in ml for k in ("trim", "frame", "metal", "steel", "iron", "rail", "beam", "pipe", "grate", "gunmetal", "dark"))
    is_accent = any(k in ml for k in ("accent", "brass", "copper", "gold", "stripe", "hazard", "paint", "canopy", "awning", "acc"))
    slot = pal_def.get("k_accent") if is_accent else (pal_def.get("k_trim") if is_trim else pal_def.get("k_wall"))
    if isinstance(slot, dict) and "base_color" in slot:
        tint_rgb = [max(0.04, float(c) ** 1.45) for c in slot["base_color"][:3]]
        bc_in = bsdf.inputs.get("Base Color")
        if bc_in is not None:
            blend_fac = 0.56 if pal_name.startswith("t3_") else 0.34
            if bc_in.is_linked:
                src_sock = bc_in.links[0].from_socket
                nt.links.remove(bc_in.links[0])
                mix = nt.nodes.new("ShaderNodeMix")
                mix.data_type = "RGBA"
                mix.blend_type = "MIX"
                mix.inputs[0].default_value = blend_fac
                mix.inputs[7].default_value = (*tint_rgb, 1.0)
                nt.links.new(src_sock, mix.inputs[6])
                nt.links.new(mix.outputs[2], bc_in)
            else:
                orig = list(bc_in.default_value[:3])
                # Ground overly bright flat untextured colors so zero white clay appears
                if min(orig) > 0.68:
                    blend_fac = max(blend_fac, 0.68)
                bc_in.default_value = (
                    orig[0] * (1.0 - blend_fac) + tint_rgb[0] * blend_fac,
                    orig[1] * (1.0 - blend_fac) + tint_rgb[1] * blend_fac,
                    orig[2] * (1.0 - blend_fac) + tint_rgb[2] * blend_fac,
                    1.0,
                )
        r_in = bsdf.inputs.get("Roughness")
        if r_in is not None and not r_in.is_linked and "roughness" in slot:
            r_in.default_value = 0.50 * float(r_in.default_value) + 0.50 * float(slot["roughness"])
    return cm


class Tier3GlbAssetCache:
    """Imports each verified Tier-3 GLB once and caches palette-dressed multi-mesh subparts."""

    def __init__(self, glb_map: dict[str, Path], town_key: str) -> None:
        self.glb_map = glb_map
        self.town_key = town_key
        self._base: dict[str, list[tuple[bpy.types.Mesh, Matrix]]] = {}
        self._variants: dict[tuple[str, str], list[tuple[bpy.types.Mesh, Matrix]]] = {}

    def _load_base(self, part_id: str) -> list[tuple[bpy.types.Mesh, Matrix]]:
        if part_id in self._base:
            return self._base[part_id]
        glb_path = self.glb_map.get(part_id)
        if glb_path is None or not glb_path.is_file():
            print(f"[render_arden_towns] WARNING: missing GLB for {part_id}: {glb_path}", flush=True)
            self._base[part_id] = []
            return []
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(glb_path))
        new_objs = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()
        parts: list[tuple[bpy.types.Mesh, Matrix]] = []
        for o in new_objs:
            if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0:
                wm = o.matrix_world.copy()
                m = o.data
                m.use_fake_user = True
                parts.append((m, wm))
        for o in new_objs:
            bpy.data.objects.remove(o, do_unlink=True)
        self._base[part_id] = parts
        return parts

    def get_variant(
        self,
        part_id: str,
        pal_name: str,
        pal_def: dict[str, Any],
    ) -> list[tuple[bpy.types.Mesh, Matrix]]:
        key = (part_id, pal_name)
        if key in self._variants:
            return self._variants[key]
        base_parts = self._load_base(part_id)
        if part_id == "mkvm_coastal_hydrofoil_commuter_boat_12m":
            self._variants[key] = base_parts
            return base_parts

        dressed: list[tuple[bpy.types.Mesh, Matrix]] = []
        for m, wm in base_parts:
            mc = m.copy()
            mc.use_fake_user = True
            if len(mc.materials) == 0:
                # 0-material GLB (e.g. cdi_*, cdi2_*, urb_harbor_promenade_quay_48m) -> rich procedural PBR!
                if part_id == "urb_harbor_promenade_quay_48m":
                    mc.materials.append(_get_surface_pbr_mat("quay", self.town_key))
                elif part_id.startswith("gw_"):
                    kind = "boardwalk" if "boardwalk" in part_id else ("plaza" if "plaza" in part_id else "road")
                    mc.materials.append(_get_surface_pbr_mat(kind, self.town_key))
                else:
                    mc.materials.append(_get_architectural_facade_mat(pal_name, pal_def, self.town_key))
            else:
                for mi, mat in enumerate(mc.materials):
                    if mat is None:
                        mc.materials[mi] = _get_architectural_facade_mat(pal_name, pal_def, self.town_key)
                    elif pal_name.startswith("t3_") or part_id.startswith(("gw_", "st2_", "mkf_", "mkst_", "mkl_", "mku_", "mkh_", "mkvm_")):
                        mc.materials[mi] = _modulate_material_for_palette(
                            mat, pal_name, pal_def, town_key=self.town_key, part_id=part_id
                        )
            dressed.append((mc, wm))
        self._variants[key] = dressed
        return dressed


def place_optional_wyvern_on_pad(col: bpy.types.Collection, pad: dict[str, Any]) -> bool:
    ship_dir = PROJECT / "SourceAssets" / "generated" / "ship_v4"
    hull_p = ship_dir / "ship.glb"
    if not hull_p.is_file():
        return False
    gear_files = (
        "part_gear_main_l.glb",
        "part_gear_main_r.glb",
        "part_gear_nose.glb",
        "part_gear_nose_foot.glb",
        "part_gear_nose_brace.glb",
    )
    parts: list[tuple[bpy.types.Mesh, Matrix]] = []
    for p in [hull_p, *(ship_dir / g for g in gear_files if (ship_dir / g).is_file())]:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(p))
        new_objs = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()
        for o in new_objs:
            if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0:
                parts.append((o.data, o.matrix_world.copy()))
                o.data.use_fake_user = True
        for o in new_objs:
            bpy.data.objects.remove(o, do_unlink=True)
    if not parts:
        return False

    lo_x = lo_y = lo_z = 1e9
    hi_x = hi_y = hi_z = -1e9
    for m, wm in parts:
        for v in m.vertices:
            wp = wm @ v.co
            lo_x, hi_x = min(lo_x, wp.x), max(hi_x, wp.x)
            lo_y, hi_y = min(lo_y, wp.y), max(hi_y, wp.y)
            lo_z, hi_z = min(lo_z, wp.z), max(hi_z, wp.z)
    ext = max(hi_x - lo_x, hi_y - lo_y, 1.0)
    sc = 22.0 / ext
    shift = Matrix.Translation(Vector((-0.5 * (lo_x + hi_x), -0.5 * (lo_y + hi_y), -lo_z)))
    cx, cy, cz = (float(v) for v in pad["centre"])
    nx, ny = float(pad["nose"][0]), float(pad["nose"][1])
    yaw = math.atan2(ny, nx)
    base_m = (
        Matrix.Translation(Vector((cx, cy, cz + 0.25)))
        @ Euler((0.0, 0.0, yaw), "XYZ").to_matrix().to_4x4()
        @ Matrix.Scale(sc, 4)
        @ shift
    )
    for i, (m, lm) in enumerate(parts):
        o = bpy.data.objects.new(f"Wyvern_{i}", m)
        o.matrix_world = base_m @ lm
        col.objects.link(o)
    return True


# ===========================================================================
# 4. Town Composition & Shot Specs (3 Towns x 2 Shots = 6 Panels)
# ===========================================================================
TOWN_RENDER_SPECS: list[dict[str, Any]] = [
    {
        "key": "valehaven",
        "site_json": PLACES_DIR / "arden_town_valehaven.json",
        "title": "VALEHAVEN",
        "exposure": -0.05,
        "sky": {
            "horizon_col": (1.00, 0.70, 0.38),
            "mid_sky_col": (0.30, 0.52, 0.82),
            "zenith_col": (0.09, 0.24, 0.54),
            "ground_col": (0.11, 0.16, 0.06),
            "strength": 1.05,
            "sun_dir": (0.76, -0.52, 0.26),
            "sun_glow_col": (1.0, 0.74, 0.34),
            "sun_glow_strength": 1.30,
        },
        "sun": {
            "loc": (250.0, -170.0, 96.0),
            "target": (0.0, 0.0, 0.0),
            "energy": 6.6,
            "color": (1.0, 0.76, 0.44),
            "angle_deg": 1.3,
        },
        "practical_scale": 0.065,
        "wyvern_pad_idx": 0,
        "shots": [
            {
                "slot": 0,
                "name": "valehaven_aerial",
                "caption": "VALEHAVEN (AERIAL) - GOLDEN RIVER-VALLEY MARKET TOWN & SKYGARDENS",
                "eye": (-118.0, -110.0, 76.0),
                "target": (10.0, 12.0, 7.0),
                "lens": 31.0,
            },
            {
                "slot": 3,
                "name": "valehaven_street",
                "caption": "VALEHAVEN (EYE-LEVEL) - MARKET SQUARE, BALCONIES & CANOPIES",
                "eye": (-8.0, -34.0, 2.2),
                "target": (6.0, 32.0, 7.5),
                "lens": 26.0,
            },
        ],
    },
    {
        "key": "ironcreek",
        "site_json": PLACES_DIR / "arden_town_ironcreek.json",
        "title": "IRONCREEK",
        "exposure": 0.26,
        "sky": {
            "horizon_col": (0.56, 0.52, 0.46),
            "mid_sky_col": (0.28, 0.35, 0.43),
            "zenith_col": (0.13, 0.19, 0.27),
            "ground_col": (0.07, 0.08, 0.07),
            "strength": 0.88,
            "sun_dir": (0.68, 0.52, 0.26),
            "sun_glow_col": (1.0, 0.62, 0.28),
            "sun_glow_strength": 0.72,
        },
        "sun": {
            "loc": (220.0, 175.0, 96.0),
            "target": (0.0, 0.0, 0.0),
            "energy": 3.8,
            "color": (1.0, 0.70, 0.40),
            "angle_deg": 3.8,
        },
        "practical_scale": 0.14,
        "wyvern_pad_idx": 1,
        "shots": [
            {
                "slot": 1,
                "name": "ironcreek_aerial",
                "caption": "IRONCREEK (AERIAL) - HIGHLAND RAILHEAD GANTRY, SILOS & ORE DOCKS",
                "eye": (-134.0, -118.0, 90.0),
                "target": (14.0, 18.0, 14.0),
                "lens": 30.0,
            },
            {
                "slot": 4,
                "name": "ironcreek_street",
                "caption": "IRONCREEK (EYE-LEVEL) - FOUNDRY SHIFT ALLEY & STRADDLE GANTRY",
                "eye": (-4.0, -23.5, 2.0),
                "target": (-6.0, 50.0, 14.5),
                "lens": 24.0,
            },
        ],
    },
    {
        "key": "saltreach",
        "site_json": PLACES_DIR / "arden_town_saltreach.json",
        "title": "SALTREACH",
        "exposure": 0.16,
        "sky": {
            "horizon_col": (0.10, 0.17, 0.28),
            "mid_sky_col": (0.03, 0.06, 0.14),
            "zenith_col": (0.008, 0.018, 0.048),
            "ground_col": (0.008, 0.014, 0.022),
            "strength": 0.42,
            "sun_dir": (-0.75, 0.50, 0.12),
            "sun_glow_col": (0.98, 0.40, 0.16),
            "sun_glow_strength": 0.70,
        },
        "sun": {
            "loc": (-260.0, 180.0, 52.0),
            "target": (0.0, -20.0, 0.0),
            "energy": 0.72,
            "color": (0.58, 0.70, 0.98),
            "angle_deg": 5.5,
        },
        "practical_scale": 0.14,
        "wyvern_pad_idx": 1,
        "shots": [
            {
                "slot": 2,
                "name": "saltreach_aerial",
                "caption": "SALTREACH (AERIAL) - TWILIGHT HARBOR PIERS, HYDROFOILS & NOIR QUAY",
                "eye": (-96.0, -138.0, 70.0),
                "target": (6.0, -10.0, 7.0),
                "lens": 30.0,
            },
            {
                "slot": 5,
                "name": "saltreach_street",
                "caption": "SALTREACH (EYE-LEVEL) - WHARF PIERS, MOORED HYDROFOILS & NEON QUAY",
                "eye": (-16.0, -84.0, 2.8),
                "target": (12.0, -32.0, 4.2),
                "lens": 25.0,
            },
        ],
    },
]


def render_single_town(
    spec: dict[str, Any],
    glb_map: dict[str, Path],
    out_dir: Path,
    *,
    width: int,
    height: int,
    samples: int,
) -> dict[int, tuple[Path, str]]:
    t0 = time.time()
    scene = bpy.context.scene
    clear_scene_all(scene)
    configure_optix_cycles(scene, width=width, height=height, samples=samples, exposure=spec["exposure"])

    site = json.loads(spec["site_json"].read_text(encoding="utf-8"))
    town_key = spec["key"]

    col_env = bpy.data.collections.new(f"{town_key}_Env")
    col_town = bpy.data.collections.new(f"{town_key}_Town")
    col_lights = bpy.data.collections.new(f"{town_key}_Lights")
    for c in (col_env, col_town, col_lights):
        scene.collection.children.link(c)

    setup_town_sky(scene, **spec["sky"])
    sun_cfg = spec["sun"]
    add_light(
        col_lights,
        f"{town_key}_Sun",
        "SUN",
        sun_cfg["loc"],
        sun_cfg["energy"],
        color=sun_cfg["color"],
        target=sun_cfg["target"],
        angle_deg=sun_cfg["angle_deg"],
    )

    build_town_environment(col_env, town_key)

    cache = Tier3GlbAssetCache(glb_map, town_key)
    bp = site["block_part_ids"]
    pnames = site["palette_names"]
    palettes = site["palettes"]

    stamped = 0
    for idx, row in enumerate(site["instances"]):
        pid = bp[int(row[0])]
        pname = pnames[int(row[1])]
        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        pitch = float(row[6]) if len(row) >= 7 else 0.0
        roll = float(row[7]) if len(row) >= 8 else 0.0
        sc = float(row[8]) if len(row) >= 9 else 1.0

        # Float Saltreach hydrofoil hulls cleanly at waterline z = -1.12m
        if town_key == "saltreach" and pid == "mkvm_coastal_hydrofoil_commuter_boat_12m":
            z = -1.12

        parts = cache.get_variant(pid, pname, palettes.get(pname, {}))
        if not parts:
            continue
        world_m = (
            Matrix.Translation(Vector((x, y, z)))
            @ Euler((math.radians(roll), math.radians(pitch), math.radians(yaw)), "XYZ").to_matrix().to_4x4()
            @ Matrix.Scale(sc, 4)
        )
        for pi, (mesh, local_m) in enumerate(parts):
            obj = bpy.data.objects.new(f"{pid}_{idx}_{pi}", mesh)
            obj.matrix_world = world_m @ local_m
            col_town.objects.link(obj)
        stamped += 1

    pads = site.get("pads", [])
    if pads:
        pidx = min(spec.get("wyvern_pad_idx", 0), len(pads) - 1)
        place_optional_wyvern_on_pad(col_town, pads[pidx])

    p_scale = float(spec["practical_scale"])
    for li, lt in enumerate(site.get("lights", [])):
        pt = lt.get("point", [0.0, 0.0, 4.0])
        col_rgb = lt.get("colour", [1.0, 0.85, 0.60])
        lum = float(lt.get("lumens_suggested", 24000))
        kind = str(lt.get("kind", ""))
        if kind == "interior_warm_glow":
            energy = max(450.0, lum * p_scale * 0.55)
        else:
            energy = max(1200.0, lum * p_scale)
        add_light(
            col_lights,
            f"{town_key}_L_{li}",
            "POINT",
            (float(pt[0]), float(pt[1]), float(pt[2])),
            energy,
            color=(float(col_rgb[0]), float(col_rgb[1]), float(col_rgb[2])),
            size=0.65,
        )

    if town_key == "saltreach":
        # Moody contrasting amber + cyan twilight reflection pools right along the piers & moored hydrofoils
        for bx, by, bz, bcol, be in (
            (-34.0, -68.0, 3.6, (0.14, 0.86, 1.0), 3400.0),
            (-4.0, -64.0, 3.8, (1.0, 0.52, 0.14), 3800.0),
            (6.0, -70.0, 3.6, (0.14, 0.86, 1.0), 3400.0),
            (44.0, -68.0, 3.6, (1.0, 0.54, 0.16), 3200.0),
            (-24.0, -38.0, 4.5, (1.0, 0.50, 0.14), 4800.0),
            (14.0, -38.0, 4.5, (0.14, 0.84, 1.0), 4800.0),
        ):
            add_light(col_lights, f"SR_PierGlow_{bx}_{by}", "POINT", (bx, by, bz), be, color=bcol, size=0.85)

    print(
        f"[render_arden_towns] Composed {spec['title']}: {stamped} instances, "
        f"{len(site.get('lights', []))} practical lights in {time.time() - t0:.1f}s",
        flush=True,
    )

    rendered: dict[int, tuple[Path, str]] = {}
    for sh in spec["shots"]:
        t_sh = time.time()
        set_camera(scene, sh["eye"], sh["target"], lens=sh["lens"])
        out_p = out_dir / f"{sh['name']}.jpg"
        scene.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)
        rendered[sh["slot"]] = (out_p, sh["caption"])
        print(
            f"[render_arden_towns] Rendered {out_p.name} ({out_p.stat().st_size // 1024} KB) in {time.time() - t_sh:.1f}s",
            flush=True,
        )
    return rendered


# ===========================================================================
# 5. Built-in 5x7 Bitmap Font + Crisp 3x2 Showcase Sheet Assembler
# ===========================================================================
_FONT_5X7: dict[str, list[str]] = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    ",": ["00000", "00000", "00000", "00000", "00110", "00100", "01000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    "|": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def _draw_text_np(
    canvas: np.ndarray,
    text: str,
    x0: int,
    y0: int,
    *,
    scale: int = 2,
    col: tuple[int, int, int] = (238, 244, 252),
) -> None:
    h, w = canvas.shape[:2]
    cx = x0
    for ch in text.upper():
        glyph = _FONT_5X7.get(ch, _FONT_5X7[" "])
        for gy, row_str in enumerate(glyph):
            for gx, bit in enumerate(row_str):
                if bit == "1":
                    py = y0 + gy * scale
                    px = cx + gx * scale
                    if 0 <= py < h - scale and 0 <= px < w - scale:
                        canvas[py : py + scale, px : px + scale] = col
        cx += 6 * scale


def _load_rgb_u8_bpy(path: Path) -> np.ndarray:
    img = bpy.data.images.load(str(path), check_existing=False)
    w, h = img.size[0], img.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    rgba = buf.reshape((h, w, 4))[::-1, :, :3]
    return np.clip(np.round(rgba * 255.0), 0, 255).astype(np.uint8)


def _resize_rgb_bilinear(img: np.ndarray, out_w: int, out_h: int) -> np.ndarray:
    in_h, in_w = img.shape[:2]
    ys = np.linspace(0, in_h - 1, out_h)
    xs = np.linspace(0, in_w - 1, out_w)
    y0 = np.floor(ys).astype(np.int32)
    x0 = np.floor(xs).astype(np.int32)
    y1 = np.minimum(y0 + 1, in_h - 1)
    x1 = np.minimum(x0 + 1, in_w - 1)
    wy = (ys - y0)[:, None, None]
    wx = (xs - x0)[None, :, None]
    top = img[y0][:, x0] * (1.0 - wx) + img[y0][:, x1] * wx
    bot = img[y1][:, x0] * (1.0 - wx) + img[y1][:, x1] * wx
    return np.clip(np.round(top * (1.0 - wy) + bot * wy), 0, 255).astype(np.uint8)


def _save_rgb_u8_jpeg_bpy(rgb_u8: np.ndarray, out_path: Path, quality: int = 92) -> int:
    h, w = rgb_u8.shape[:2]
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = (rgb_u8[::-1, :, :].astype(np.float32)) / 255.0
    img = bpy.data.images.new("_SheetOut", width=w, height=h, alpha=False)
    img.pixels.foreach_set(rgba.ravel())
    scene = bpy.context.scene
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = quality
    img.save_render(filepath=str(out_path), scene=scene)
    bpy.data.images.remove(img)
    return out_path.stat().st_size


def assemble_3x2_sheet(
    slots: dict[int, tuple[Path, str]],
    out_path: Path,
    *,
    title: str = "ARDEN SECONDARY TOWNS - TIER-3 VARIANT MULTIPLIER 3X2 SHOWCASE (CYCLES OPTIX)",
) -> int:
    cols, rows = 3, 2
    tile_w, tile_h = 620, 348
    pad = 12
    header_h = 46
    cap_h = 28
    sheet_w = cols * tile_w + (cols + 1) * pad
    sheet_h = header_h + pad + rows * (tile_h + cap_h + pad)

    canvas_np = np.full((sheet_h, sheet_w, 3), (12, 16, 22), dtype=np.uint8)
    canvas_np[0:header_h, :] = (20, 28, 40)
    canvas_np[header_h - 2 : header_h, :] = (72, 114, 158)
    _draw_text_np(canvas_np, title, 18, 15, scale=2, col=(242, 247, 254))

    for slot_idx in range(6):
        if slot_idx not in slots:
            continue
        img_p, cap = slots[slot_idx]
        r, c = divmod(slot_idx, cols)
        x0 = pad + c * (tile_w + pad)
        y0 = header_h + pad + r * (tile_h + cap_h + pad)
        tile_rgb = _resize_rgb_bilinear(_load_rgb_u8_bpy(img_p), tile_w, tile_h)
        canvas_np[y0 : y0 + tile_h, x0 : x0 + tile_w] = tile_rgb
        canvas_np[y0 + tile_h : y0 + tile_h + cap_h, x0 : x0 + tile_w] = (22, 31, 44)
        # Subtle border around panel
        canvas_np[y0 : y0 + 1, x0 : x0 + tile_w] = (62, 88, 120)
        canvas_np[y0 + tile_h + cap_h - 1 : y0 + tile_h + cap_h, x0 : x0 + tile_w] = (62, 88, 120)
        canvas_np[y0 : y0 + tile_h + cap_h, x0 : x0 + 1] = (62, 88, 120)
        canvas_np[y0 : y0 + tile_h + cap_h, x0 + tile_w - 1 : x0 + tile_w] = (62, 88, 120)
        _draw_text_np(canvas_np, cap[:76], x0 + 10, y0 + tile_h + 10, scale=1, col=(230, 238, 250))

    return _save_rgb_u8_jpeg_bpy(canvas_np, out_path, quality=92)


def _parse_args() -> argparse.Namespace:
    raw = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Render 3x2 Cycles OPTIX showcase sheet for Arden secondary towns")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--samples", type=int, default=56)
    ap.add_argument("--towns", default="valehaven,ironcreek,saltreach")
    return ap.parse_args(raw)


def main() -> int:
    t_all = time.time()
    args = _parse_args()
    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    wanted = {t.strip().lower() for t in args.towns.split(",") if t.strip()}
    glb_map = _load_registry_glb_map()
    slots: dict[int, tuple[Path, str]] = {}

    for spec in TOWN_RENDER_SPECS:
        if spec["key"] not in wanted:
            for sh in spec["shots"]:
                existing_p = out_dir / f"{sh['name']}.jpg"
                if existing_p.is_file():
                    slots[sh["slot"]] = (existing_p, sh["caption"])
            continue
        rendered = render_single_town(
            spec,
            glb_map,
            out_dir,
            width=args.width,
            height=args.height,
            samples=args.samples,
        )
        slots.update(rendered)

    sheet_path = out_dir / "arden_towns_showcase_sheet.jpg"
    sheet_bytes = assemble_3x2_sheet(slots, sheet_path)
    print(
        f"[render_arden_towns] Assembled 3x2 sheet {sheet_path} "
        f"({sheet_bytes // 1024} KB) in {time.time() - t_all:.1f}s total!",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
