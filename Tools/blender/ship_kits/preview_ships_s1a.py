#!/usr/bin/env python3
"""Track S1A-V5.5 — Photorealistic Daylight Tarmac Showcase & Cycles OptiX Renderer (`Wyvern V5.5` + `Shrike V5.5`).

Builds, exports (`wyvern_v5.glb`, `shrike_v5.glb` + SpaceShipSystems JSON reports), and renders
all 8 film-photography daylight tarmac & orbital flight showcase JPEGs (ALL <= 1400x1000 and < 480 KB!)
on AWS NVIDIA L4 GPU:

Usage:
    python3 Tools/cloud_gpu.py blender Tools/blender/ship_kits/preview_ships_s1a.py \
      --sync-out SourceAssets/generated/ships_v5/wyvern_v5 \
      --sync-out SourceAssets/generated/ships_v5/shrike_v5 \
      --sync-out SourceAssets/generated/ships_v5/ships_s1a_master_sheet_6up.jpg
"""

from __future__ import annotations

import math
import os
import sys
import tempfile
import time
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402
from ship_kits.build_shrike_v5 import (  # noqa: E402
    GEAR_M as SHRIKE_GEAR_M,
    SHRIKE_OUT_DIR,
    build_shrike_v5,
)
from ship_kits.build_wyvern_v5 import (  # noqa: E402
    GEAR_M as WYVERN_GEAR_M,
    WYVERN_OUT_DIR,
    build_wyvern_v5,
)
from ship_kits.preview_tessel_yards_kit import (  # noqa: E402
    add_area_light,
    add_camera,
    add_point_light,
    clear_objects,
    configure_cycles,
    fit_rgb_u8,
    render_to_u8,
    save_jpeg_under_limit,
    set_world,
)
from ship_kits.ship_materials_lib import (  # noqa: E402
    _draw_text,
    _fill_rect,
    build_tessel_yards_materials,
)

SHIPS_V5_ROOT = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v5")

# Muted military slate-steel UI banner accent (ZERO bright toy orange!)
UI_BAR_BG = (20, 24, 29)
UI_ACCENT_OLIVE = (104, 118, 92)
UI_ACCENT_STEEL = (78, 108, 132)
UI_TEXT_CHALK = (232, 236, 240)
UI_TEXT_SUB = (176, 188, 198)


# ---------------------------------------------------------------------------
# Photorealistic Daylight Starport Concrete Tarmac & Raking Natural Sunlight
# ---------------------------------------------------------------------------

def _cleanup_props(prop_objs: list[bpy.types.Object]) -> None:
    for ob in prop_objs:
        try:
            bpy.data.objects.remove(ob, do_unlink=True)
        except Exception:
            pass
    prop_objs.clear()


def _cleanup_lights_and_cams(scene: bpy.types.Scene) -> None:
    for ob in list(bpy.data.objects):
        if ob.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(ob, do_unlink=True)
    for cam in list(bpy.data.cameras):
        if cam.users == 0:
            bpy.data.cameras.remove(cam)
    for lgt in list(bpy.data.lights):
        if lgt.users == 0:
            bpy.data.lights.remove(lgt)


def _set_cycles_filmic(scene: bpy.types.Scene, width: int, height: int, samples: int = 96, exposure: float = 0.05) -> None:
    configure_cycles(scene, width, height, samples=samples, exposure=exposure)
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium Contrast"
    except Exception:
        pass


def _add_sun_light(
    scene: bpy.types.Scene,
    name: str,
    azimuth_deg: float,
    elevation_deg: float = 24.0,
    energy: float = 4.6,
    color: tuple[float, float, float] = (1.0, 0.94, 0.86),
    angle_deg: float = 0.95,
) -> bpy.types.Object:
    """Adds a crisp natural raking sun lamp from exact azimuth & elevation angles."""
    el = math.radians(elevation_deg)
    az = math.radians(azimuth_deg)
    # Vector pointing FROM sun position TO origin
    sun_pos = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    direction = -sun_pos
    lgt = bpy.data.lights.new(name, type="SUN")
    lgt.energy = energy
    lgt.color = color
    lgt.angle = math.radians(angle_deg)
    ob = bpy.data.objects.new(name, lgt)
    scene.collection.objects.link(ob)
    ob.location = sun_pos * 40.0
    ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return ob


def _set_daylight_sky(
    scene: bpy.types.Scene,
    strength: float = 2.35,
    horizon: tuple[float, float, float] = (0.76, 0.80, 0.85),
    zenith: tuple[float, float, float] = (0.30, 0.46, 0.72),
    ground: tuple[float, float, float] = (0.28, 0.27, 0.25),
) -> None:
    """Realistic crisp outdoor daylight sky dome (Andor / Rogue One airfield sky + warm sunlit tarmac bounce)."""
    world = bpy.data.worlds.get("S1A_DaylightSky") or bpy.data.worlds.new("S1A_DaylightSky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = -0.15
    mr.inputs["From Max"].default_value = 0.65

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (*ground, 1.0)
    e_hor = cr.elements.new(0.20)
    e_hor.color = (*horizon, 1.0)
    e_mid = cr.elements.new(0.48)
    e_mid.color = (0.50, 0.63, 0.78, 1.0)
    cr.elements[1].position = 0.92
    cr.elements[1].color = (*zenith, 1.0)

    # Subtle high-altitude pale cirrus cloud wisps in bright daylight sky!
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.0
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.56
    n_mr = nt.nodes.new("ShaderNodeMapRange")
    n_mr.clamp = True
    n_mr.inputs["From Min"].default_value = 0.46
    n_mr.inputs["From Max"].default_value = 0.78
    n_mr.inputs["To Min"].default_value = 0.0
    n_mr.inputs["To Max"].default_value = 0.28

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.inputs[7].default_value = (0.90, 0.91, 0.92, 1.0)

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(tc.outputs["Generated"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], n_mr.inputs["Value"])
    nt.links.new(n_mr.outputs["Result"], mix_c.inputs[0])
    nt.links.new(ramp.outputs["Color"], mix_c.inputs[6])
    nt.links.new(mix_c.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _make_weathered_concrete_material() -> bpy.types.Material:
    """Dead-matte sun-baked weathered poured starport concrete tarmac (Roughness 0.82-0.92, subtle 2cm seams!)."""
    mat = bpy.data.materials.get("S1A_ConcreteTarmac")
    if mat is not None:
        return mat
    mat = bpy.data.materials.new("S1A_ConcreteTarmac")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.24
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # 1. Realistic Poured Concrete Expansion Joint Grid (subtle 2cm joints — ZERO thick black CG lines!)
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 0.20
    brick.inputs["Mortar Size"].default_value = 0.0038
    brick.inputs["Mortar Smooth"].default_value = 0.45
    brick.inputs["Brick Width"].default_value = 1.0
    brick.inputs["Row Height"].default_value = 1.0
    brick.inputs["Color1"].default_value = (0.265, 0.258, 0.244, 1.0)
    brick.inputs["Color2"].default_value = (0.228, 0.222, 0.210, 1.0)
    brick.inputs["Mortar"].default_value = (0.115, 0.112, 0.106, 1.0)
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])

    # 2. Multi-scale aggregate weathering, tire/oil staining & exhaust blast breakup
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.16
    n_macro.inputs["Detail"].default_value = 8.0
    n_macro.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 6.5
    n_fine.inputs["Detail"].default_value = 7.0
    n_fine.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])

    stain_mr = nt.nodes.new("ShaderNodeMapRange")
    stain_mr.clamp = True
    stain_mr.inputs["From Min"].default_value = 0.46
    stain_mr.inputs["From Max"].default_value = 0.78
    stain_mr.inputs["To Min"].default_value = 0.0
    stain_mr.inputs["To Max"].default_value = 0.36
    nt.links.new(n_macro.outputs["Fac"], stain_mr.inputs["Value"])

    mix_stain = nt.nodes.new("ShaderNodeMix")
    mix_stain.data_type = "RGBA"
    mix_stain.inputs[7].default_value = (0.115, 0.110, 0.102, 1.0)
    nt.links.new(stain_mr.outputs["Result"], mix_stain.inputs[0])
    nt.links.new(brick.outputs["Color"], mix_stain.inputs[6])

    fine_mr = nt.nodes.new("ShaderNodeMapRange")
    fine_mr.clamp = True
    fine_mr.inputs["From Min"].default_value = 0.0
    fine_mr.inputs["From Max"].default_value = 1.0
    fine_mr.inputs["To Min"].default_value = 0.88
    fine_mr.inputs["To Max"].default_value = 1.10
    nt.links.new(n_fine.outputs["Fac"], fine_mr.inputs["Value"])

    fine_rgb = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(fine_mr.outputs["Result"], fine_rgb.inputs["Red"])
    nt.links.new(fine_mr.outputs["Result"], fine_rgb.inputs["Green"])
    nt.links.new(fine_mr.outputs["Result"], fine_rgb.inputs["Blue"])

    mix_fin = nt.nodes.new("ShaderNodeMix")
    mix_fin.data_type = "RGBA"
    mix_fin.blend_type = "MULTIPLY"
    mix_fin.inputs[0].default_value = 1.0
    nt.links.new(mix_stain.outputs[2], mix_fin.inputs[6])
    nt.links.new(fine_rgb.outputs["Color"], mix_fin.inputs[7])
    nt.links.new(mix_fin.outputs[2], bsdf.inputs["Base Color"])

    r_mr = nt.nodes.new("ShaderNodeMapRange")
    r_mr.clamp = True
    r_mr.inputs["From Min"].default_value = 0.0
    r_mr.inputs["From Max"].default_value = 0.36
    r_mr.inputs["To Min"].default_value = 0.91
    r_mr.inputs["To Max"].default_value = 0.80
    nt.links.new(stain_mr.outputs["Result"], r_mr.inputs["Value"])
    nt.links.new(r_mr.outputs["Result"], bsdf.inputs["Roughness"])

    mix_h = nt.nodes.new("ShaderNodeMix")
    mix_h.data_type = "FLOAT"
    mix_h.inputs[0].default_value = 0.35
    nt.links.new(brick.outputs["Fac"], mix_h.inputs[2])
    nt.links.new(n_fine.outputs["Fac"], mix_h.inputs[3])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(mix_h.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_bolted_steel_pad_material() -> bpy.types.Material:
    """Dead-matte weathered bolted-steel starport tie-down apron deck plates (Roughness 0.76-0.86)."""
    mat = bpy.data.materials.get("S1A_BoltedSteelPad")
    if mat is not None:
        return mat
    mat = bpy.data.materials.new("S1A_BoltedSteelPad")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.38
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.30
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 0.65
    brick.inputs["Mortar Size"].default_value = 0.008
    brick.inputs["Color1"].default_value = (0.145, 0.150, 0.155, 1.0)
    brick.inputs["Color2"].default_value = (0.120, 0.125, 0.130, 1.0)
    brick.inputs["Mortar"].default_value = (0.065, 0.068, 0.072, 1.0)
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.6
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    r_mr = nt.nodes.new("ShaderNodeMapRange")
    r_mr.clamp = True
    r_mr.inputs["From Min"].default_value = 0.25
    r_mr.inputs["From Max"].default_value = 0.75
    r_mr.inputs["To Min"].default_value = 0.74
    r_mr.inputs["To Max"].default_value = 0.86
    nt.links.new(noise.outputs["Fac"], r_mr.inputs["Value"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.010
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])

    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(r_mr.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_matte_paint_material(name: str, rgb: tuple[float, float, float]) -> bpy.types.Material:
    """Weathered dead-matte painted concrete airfield striping (ZERO neon glow!)."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.86
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _add_daylight_tarmac(
    scene: bpy.types.Scene,
    z_floor: float,
    pad_rx: float = 15.5,
    pad_ry: float = 13.0,
) -> list[bpy.types.Object]:
    """Realistic dead-matte weathered concrete & bolted-steel starport tarmac apron (ZERO glossy black/neon!)."""
    created: list[bpy.types.Object] = []

    mat_concrete = _make_weathered_concrete_material()
    mat_steel = _make_bolted_steel_pad_material()
    mat_paint_chalk = _make_matte_paint_material("S1A_PaintChalk", (0.36, 0.35, 0.32))
    mat_paint_ochre = _make_matte_paint_material("S1A_PaintOchre", (0.28, 0.21, 0.07))

    # 1. Expansive weathered poured-concrete starport tarmac apron (280m x 280m)
    bpy.ops.mesh.primitive_plane_add(size=280.0, location=(0.0, 0.0, z_floor))
    fl = bpy.context.active_object
    fl.name = "S1A_ConcreteTarmac"
    fl.data.materials.append(mat_concrete)
    created.append(fl)

    def _slab(name, loc, scale, mat):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
        ob = bpy.context.active_object
        ob.name = name
        ob.scale = scale
        ob.data.materials.append(mat)
        created.append(ob)

    # 2. Flush bolted-steel landing pad tie-down runner strips under gear tracks (non-glossy!)
    for sy in (-1.0, 1.0):
        _slab(f"SteelTrack_{sy}", (-1.5, sy * (pad_ry * 0.28), z_floor + 0.004), (pad_rx * 1.15, 2.2, 0.008), mat_steel)
    _slab("SteelNosePlate", (+pad_rx * 0.42, 0.0, z_floor + 0.004), (3.4, 3.0, 0.008), mat_steel)

    # 3. Faded matte painted airfield perimeter markings & taxi center dashes (ZERO glowing neon!)
    for sy in (-1.0, 1.0):
        _slab(f"MarkSide_{sy}", (0.0, sy * pad_ry, z_floor + 0.005), (pad_rx * 1.85, 0.24, 0.006), mat_paint_ochre)
        _slab(f"MarkInner_{sy}", (0.0, sy * (pad_ry - 0.48), z_floor + 0.005), (pad_rx * 1.68, 0.10, 0.006), mat_paint_chalk)
    for sx in (-1.0, 1.0):
        _slab(f"MarkEnd_{sx}", (sx * pad_rx, 0.0, z_floor + 0.005), (0.24, pad_ry * 1.80, 0.006), mat_paint_chalk)
    for dx in (-pad_rx * 0.80, -pad_rx * 0.46, +pad_rx * 0.48, +pad_rx * 0.80):
        _slab(f"TaxiDash_{dx}", (dx, 0.0, z_floor + 0.005), (2.0, 0.16, 0.006), mat_paint_ochre)

    # 4. Distant low weathered concrete blast berms & starport perimeter bollards (62m out — clean sky behind ship!)
    for bx, by, sx, sy_b, sz in (
        (-62.0, 0.0, 2.2, 72.0, 2.6),
        (0.0, -64.0, 80.0, 2.2, 2.4),
        (+64.0, 0.0, 2.2, 72.0, 2.2),
        (0.0, +64.0, 80.0, 2.2, 2.4),
    ):
        _slab(f"AirfieldBerm_{bx}_{by}", (bx, by, z_floor + sz * 0.5), (sx, sy_b, sz), mat_concrete)
    return created


def _add_orbital_horizon_backdrop(scene: bpy.types.Scene) -> list[bpy.types.Object]:
    """Sunlit orbital ringed planet limb + crisp starfield framed cleanly out Wyvern's panoramic windscreen."""
    created: list[bpy.types.Object] = []

    world = bpy.data.worlds.get("S1A_OrbitalWorld") or bpy.data.worlds.new("S1A_OrbitalWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.45
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 210.0
    ramp_st = nt.nodes.new("ShaderNodeValToRGB")
    ramp_st.color_ramp.elements[0].position = 0.0
    ramp_st.color_ramp.elements[0].color = (1.0, 0.97, 0.92, 1.0)
    ramp_st.color_ramp.elements[1].position = 0.070
    ramp_st.color_ramp.elements[1].color = (0.006, 0.012, 0.026, 1.0)
    nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], ramp_st.inputs["Fac"])
    nt.links.new(ramp_st.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    mat_planet = bpy.data.materials.get("S1A_PlanetMatV55")
    if mat_planet is None:
        mat_planet = bpy.data.materials.new("S1A_PlanetMatV55")
        mat_planet.use_nodes = True
        pnt = mat_planet.node_tree
        pnt.nodes.clear()
        pout = pnt.nodes.new("ShaderNodeOutputMaterial")
        pbsdf = pnt.nodes.new("ShaderNodeBsdfPrincipled")
        pbsdf.inputs["Roughness"].default_value = 0.82
        ptc = pnt.nodes.new("ShaderNodeTexCoord")
        noise = pnt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 5.4
        noise.inputs["Detail"].default_value = 9.0
        noise.inputs["Distortion"].default_value = 1.5
        pramp = pnt.nodes.new("ShaderNodeValToRGB")
        pramp.color_ramp.elements[0].position = 0.24
        pramp.color_ramp.elements[0].color = (0.05, 0.16, 0.30, 1.0)
        e1 = pramp.color_ramp.elements.new(0.54)
        e1.color = (0.18, 0.40, 0.58, 1.0)
        pramp.color_ramp.elements[1].position = 0.78
        pramp.color_ramp.elements[1].color = (0.82, 0.86, 0.90, 1.0)
        lw = pnt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.34
        aramp = pnt.nodes.new("ShaderNodeValToRGB")
        aramp.color_ramp.elements[0].position = 0.24
        aramp.color_ramp.elements[0].color = (0.03, 0.08, 0.15, 1.0)
        e_mid = aramp.color_ramp.elements.new(0.68)
        e_mid.color = (0.16, 0.48, 0.78, 1.0)
        aramp.color_ramp.elements[1].position = 0.96
        aramp.color_ramp.elements[1].color = (0.55, 0.82, 0.96, 1.0)
        pnt.links.new(ptc.outputs["Object"], noise.inputs["Vector"])
        pnt.links.new(noise.outputs["Fac"], pramp.inputs["Fac"])
        pnt.links.new(pramp.outputs["Color"], pbsdf.inputs["Base Color"])
        pnt.links.new(lw.outputs["Facing"], aramp.inputs["Fac"])
        pnt.links.new(aramp.outputs["Color"], pbsdf.inputs["Emission Color"])
        pbsdf.inputs["Emission Strength"].default_value = 2.4
        pnt.links.new(pbsdf.outputs["BSDF"], pout.inputs["Surface"])

    p_loc = (168.0, -16.0, +29.0)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=54.0, location=p_loc)
    planet = bpy.context.active_object
    planet.name = "S1A_OrbitalPlanet"
    planet.data.polygons.foreach_set("use_smooth", [True] * len(planet.data.polygons))
    planet.data.materials.append(mat_planet)
    created.append(planet)

    mat_ring1 = pbr.get_emissive_material("S1A_PlanetRing1", (0.48, 0.66, 0.84), strength=1.35)
    mat_ring2 = pbr.get_emissive_material("S1A_PlanetRing2", (0.78, 0.68, 0.52), strength=1.10)
    for r_idx, (maj_r, min_r, r_mat) in enumerate(((80.0, 2.2, mat_ring1), (93.0, 1.6, mat_ring2))):
        bpy.ops.mesh.primitive_torus_add(
            major_segments=128, minor_segments=24, major_radius=maj_r, minor_radius=min_r,
            location=p_loc, rotation=(math.radians(68.0), math.radians(-22.0), math.radians(18.0)),
        )
        ring = bpy.context.active_object
        ring.scale = (1.0, 1.0, 0.06)
        ring.name = f"S1A_PlanetRing_{r_idx}"
        ring.data.polygons.foreach_set("use_smooth", [True] * len(ring.data.polygons))
        ring.data.materials.append(r_mat)
        created.append(ring)

    sun_o = _add_sun_light(scene, "OrbitalSun", azimuth_deg=55.0, elevation_deg=26.0, energy=5.2, color=(1.0, 0.95, 0.88))
    created.append(sun_o)
    return created


def _add_ortho_camera(scene: bpy.types.Scene, pos, target, ortho_scale: float, up_axis: str = "Y") -> bpy.types.Object:
    cam_d = bpy.data.cameras.new("OrthoCam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = ortho_scale
    cam_d.clip_start = 0.1
    cam_d.clip_end = 300.0
    cam = bpy.data.objects.new("OrthoCam", cam_d)
    scene.collection.objects.link(cam)
    cam.location = Vector(pos)
    d = Vector(target) - Vector(pos)
    cam.rotation_euler = d.to_track_quat("-Z", up_axis).to_euler()
    scene.camera = cam
    return cam


# ---------------------------------------------------------------------------
# WYVERN V5.5 — 5 Photorealistic Daylight Tarmac, Blueprint, Interior & Flight Renders
# ---------------------------------------------------------------------------

def render_wyvern_gallery(
    scene: bpy.types.Scene,
    wyv_objs: list[bpy.types.Object],
    report: dict[str, Any],
    tmp_png: str,
) -> dict[str, np.ndarray]:
    imgs: dict[str, np.ndarray] = {}

    # === SHOT 1: WYVERN V5.5 DAYLIGHT TARMAC HERO 3/4 FRONT EXTERIOR ===
    print("[preview_ships_s1a] Rendering Wyvern V5.5 Shot 1/5: Daylight Tarmac Hero 3/4 Exterior...", flush=True)
    _cleanup_lights_and_cams(scene)
    props = _add_daylight_tarmac(scene, z_floor=-WYVERN_GEAR_M, pad_rx=16.5, pad_ry=14.0)
    _set_cycles_filmic(scene, 1360, 765, samples=96, exposure=0.40)
    _set_daylight_sky(scene, strength=2.35)

    # Crisp 24-deg raking natural sunlight on camera-side 3/4 hemisphere (az=+82 deg -> lights port prow, gull-wing & tilt-nacelle!)
    _add_sun_light(scene, "DaylightSun", azimuth_deg=+82.0, elevation_deg=24.0, energy=6.6, color=(1.0, 0.95, 0.87), angle_deg=0.90)
    add_point_light(scene, "CkGlow", (+7.10, 0.0, +1.15), energy=95.0, color=(0.24, 0.80, 0.95), radius=0.35)

    add_camera(scene, (+21.8, +16.2, +3.75), (+0.4, 0.0, +1.28), lens=34.0)
    imgs["wyv_1"] = render_to_u8(scene, tmp_png)

    # === SHOT 2: WYVERN V5.5 DAYLIGHT TARMAC AFT 3/4 — TWIN BOOMS, GULL TILT-NACELLES & OPEN RAMP ===
    print("[preview_ships_s1a] Rendering Wyvern V5.5 Shot 2/5: Daylight Aft Thrusters & Open Ramp...", flush=True)
    _cleanup_lights_and_cams(scene)
    _set_cycles_filmic(scene, 1360, 765, samples=96, exposure=0.42)
    _set_daylight_sky(scene, strength=2.35)

    _add_sun_light(scene, "DaylightSunAft", azimuth_deg=+96.0, elevation_deg=24.0, energy=6.6, color=(1.0, 0.95, 0.87), angle_deg=0.90)
    add_point_light(scene, "IonPort", (-5.50, +6.10, +1.95), energy=650.0, color=(0.14, 0.62, 1.0), radius=0.45)
    add_point_light(scene, "IonStbd", (-5.50, -6.10, +1.95), energy=650.0, color=(0.14, 0.62, 1.0), radius=0.45)
    for lx in (-5.6, -2.8, +0.5, +2.5):
        add_point_light(scene, f"IntWarm_{lx}", (lx, 0.0, +2.22), energy=220.0, color=(1.0, 0.90, 0.74), radius=0.35)

    add_camera(scene, (-21.8, +15.2, +4.05), (-1.8, 0.0, +1.42), lens=33.0)
    imgs["wyv_2"] = render_to_u8(scene, tmp_png)

    # === SHOT 3: WYVERN V5.5 CRISP ORTHOGRAPHIC BLUEPRINT 3-VIEW (TOP + SIDE + HEAD-ON GULL-WING!) ===
    print("[preview_ships_s1a] Rendering Wyvern V5.5 Shot 3/5: Orthographic Blueprint 3-View...", flush=True)
    _cleanup_props(props)
    _cleanup_lights_and_cams(scene)
    set_world(scene, horizon=(0.18, 0.21, 0.25), zenith=(0.13, 0.16, 0.21), ground=(0.10, 0.12, 0.15), strength=1.55)

    _add_sun_light(scene, "OrthoSunTop", azimuth_deg=35.0, elevation_deg=55.0, energy=5.2, color=(1.0, 0.98, 0.95), angle_deg=8.0)
    add_area_light(scene, "OrthoFillTop", (-10.0, -18.0, +26.0), (0.0, 0.0, 0.0), energy=18000.0, color=(0.86, 0.92, 1.0), size=24.0)
    _set_cycles_filmic(scene, 760, 760, samples=56, exposure=0.45)
    _add_ortho_camera(scene, (+0.0, 0.0, +42.0), (+0.0, 0.0, 0.0), ortho_scale=28.2, up_axis="X")
    v_top = render_to_u8(scene, tmp_png)

    _cleanup_lights_and_cams(scene)
    _add_sun_light(scene, "OrthoSunSide", azimuth_deg=70.0, elevation_deg=32.0, energy=5.4, color=(1.0, 0.97, 0.93), angle_deg=6.0)
    add_area_light(scene, "SideFill", (-8.0, +24.0, +10.0), (0.0, 0.0, 1.4), energy=16000.0, color=(0.86, 0.92, 1.0), size=22.0)
    _set_cycles_filmic(scene, 600, 376, samples=56, exposure=0.48)
    _add_ortho_camera(scene, (+0.0, +40.0, +1.55), (+0.0, 0.0, +1.55), ortho_scale=28.6, up_axis="Y")
    v_side = render_to_u8(scene, tmp_png)

    _cleanup_lights_and_cams(scene)
    _add_sun_light(scene, "OrthoSunFront", azimuth_deg=+28.0, elevation_deg=28.0, energy=5.4, color=(1.0, 0.97, 0.93), angle_deg=6.0)
    add_area_light(scene, "FrontFill", (+24.0, -16.0, +8.0), (0.0, 0.0, 1.4), energy=16000.0, color=(0.86, 0.92, 1.0), size=20.0)
    _set_cycles_filmic(scene, 600, 376, samples=56, exposure=0.52)
    _add_ortho_camera(scene, (+40.0, 0.0, +1.55), (0.0, 0.0, +1.55), ortho_scale=25.6, up_axis="Y")
    v_front = render_to_u8(scene, tmp_png)

    bp = np.zeros((820, 1380, 3), dtype=np.uint8)
    bp[:, :] = (16, 19, 24)
    _fill_rect(bp, 0, 0, 1380, 48, UI_BAR_BG)
    _fill_rect(bp, 0, 45, 1380, 48, UI_ACCENT_OLIVE)
    _draw_text(bp, "WYVERN V5.5 // CRANKED GULL-WING TWIN-BOOM DROPSHIP 3-VIEW", 16, 16, scale=2, col=UI_TEXT_CHALK)
    dim_str = f"L {report['length']:.1f}M X W {report['width']:.1f}M X H {report['height']:.1f}M"
    _draw_text(bp, dim_str, 1380 - len(dim_str) * 12 - 16, 16, scale=2, col=UI_TEXT_SUB)
    bp[54:814, 8:768] = v_top
    bp[54:430, 774:1374] = v_side
    bp[438:814, 774:1374] = v_front
    for rx0, ry0, lbl in (
        (8, 54, "TOP PLANFORM // GULL TILT-NACELLES + TWIN BOOMS"),
        (774, 54, "PORT PROFILE // OVERHANGING PROW + HIGH WING"),
        (774, 438, "HEAD-ON // CRANKED GULL-WING + LOWER SPONSONS"),
    ):
        _fill_rect(bp, rx0, ry0, rx0 + 380, ry0 + 22, (16, 19, 24))
        _fill_rect(bp, rx0, ry0, rx0 + 4, ry0 + 22, UI_ACCENT_OLIVE)
        _draw_text(bp, lbl, rx0 + 10, ry0 + 7, scale=1, col=UI_TEXT_CHALK)
    imgs["wyv_3"] = bp

    # === SHOT 4: WYVERN V5.5 WALKABLE INTERIOR — MATTE-SATIN HAB, SYSTEMS BAYS & CARGO HOLD ===
    print("[preview_ships_s1a] Rendering Wyvern V5.5 Shot 4/5: Walkable Matte-Satin Interior...", flush=True)
    _cleanup_lights_and_cams(scene)
    props = _add_daylight_tarmac(scene, z_floor=-WYVERN_GEAR_M, pad_rx=16.5, pad_ry=14.0)
    _set_cycles_filmic(scene, 1360, 765, samples=112, exposure=0.48)
    _set_daylight_sky(scene, strength=1.08)
    _add_sun_light(scene, "IntExtSun", azimuth_deg=145.0, elevation_deg=24.0, energy=4.5, color=(1.0, 0.95, 0.88))

    # Realistic warm industrial overhead coves + cool daylight streaming through open rear ramp & port viewport!
    for lx in (+3.4, +1.7, +0.1, -1.8, -3.8, -5.6):
        add_area_light(scene, f"IntCove_{lx}", (lx, 0.0, 2.34), (lx, 0.0, 0.0), energy=74.0, color=(1.0, 0.93, 0.82), size=1.3, size_y=0.55)
    add_point_light(scene, "ReactorGlow", (+0.18, +0.92, +0.96), energy=48.0, color=(1.0, 0.68, 0.30), radius=0.28)
    add_point_light(scene, "ShieldGlow",  (+1.38, +0.92, +0.96), energy=52.0, color=(0.24, 0.80, 0.98), radius=0.28)
    add_point_light(scene, "DriveGlow",   (+0.52, -0.78, +1.18), energy=65.0, color=(0.26, 0.78, 0.96), radius=0.35)
    add_point_light(scene, "BunkWarm",    (+2.55, -0.96, +1.30), energy=34.0, color=(1.0, 0.86, 0.64), radius=0.22)
    add_point_light(scene, "UnderGrate1", (+1.60, 0.0, -0.06),   energy=24.0, color=(1.0, 0.72, 0.36), radius=0.24)
    add_point_light(scene, "UnderGrate2", (+0.40, 0.0, -0.06),   energy=24.0, color=(0.26, 0.80, 0.96), radius=0.24)
    add_point_light(scene, "JumpGlow",    (-2.25, -0.82, +0.96), energy=68.0, color=(0.24, 0.78, 0.96), radius=0.32)
    add_area_light(scene,  "ViewportDay", (-2.80, +3.60, +1.60), (-2.80, -0.5, +0.90), energy=360.0, color=(0.86, 0.93, 1.0), size=1.6)
    add_area_light(scene,  "RampDay",     (-10.0, 0.0, +1.90),   (-4.50, 0.0, +0.80),  energy=780.0, color=(0.90, 0.95, 1.0), size=3.5)

    add_camera(scene, (+3.72, -0.10, +1.42), (-2.40, +0.06, +1.06), lens=17.5)
    imgs["wyv_4"] = render_to_u8(scene, tmp_png)
    _cleanup_props(props)

    # === SHOT 5: WYVERN V5.5 PILOT-EYE COCKPIT POV IN ORBITAL FLIGHT ===
    print("[preview_ships_s1a] Rendering Wyvern V5.5 Shot 5/5: Pilot Cockpit POV In Flight...", flush=True)
    _cleanup_lights_and_cams(scene)
    orb_props = _add_orbital_horizon_backdrop(scene)
    _set_cycles_filmic(scene, 1360, 765, samples=112, exposure=0.46)

    add_area_light(scene, "CkMapLight",   (+6.55, +0.20, +1.58), (+7.30, 0.0, +0.76), energy=56.0, color=(1.0, 0.92, 0.80), size=0.55)
    add_point_light(scene, "CkMfdBounce", (+7.32, 0.0, +0.88),   energy=38.0, color=(0.18, 0.80, 0.98), radius=0.22)
    add_point_light(scene, "CkOverhead",  (+6.76, 0.0, +1.36),   energy=38.0, color=(0.86, 0.92, 0.98), radius=0.26)
    add_point_light(scene, "CkSeatFill",  (+6.15, -0.45, +1.15), energy=48.0, color=(1.0, 0.92, 0.84), radius=0.30)

    cam5 = add_camera(scene, (+6.60, +0.06, +1.18), (+11.80, -0.06, +1.00), lens=15.0)
    cam5.data.clip_end = 1000.0
    imgs["wyv_5"] = render_to_u8(scene, tmp_png)
    _cleanup_props(orb_props)

    return imgs


# ---------------------------------------------------------------------------
# SHRIKE V5.5 — 2 Photorealistic Daylight Tarmac Showcase Renders
# ---------------------------------------------------------------------------

def render_shrike_gallery(
    scene: bpy.types.Scene,
    shk_objs: list[bpy.types.Object],
    report: dict[str, Any],
    tmp_png: str,
) -> dict[str, np.ndarray]:
    imgs: dict[str, np.ndarray] = {}

    # === SHOT 6: SHRIKE V5.5 DAYLIGHT TARMAC HERO 3/4 FRONT EXTERIOR ===
    print("[preview_ships_s1a] Rendering Shrike V5.5 Shot 1/2: Daylight Tarmac Hero 3/4 Exterior...", flush=True)
    _cleanup_lights_and_cams(scene)
    props = _add_daylight_tarmac(scene, z_floor=-SHRIKE_GEAR_M, pad_rx=11.8, pad_ry=9.8)
    _set_cycles_filmic(scene, 1360, 765, samples=96, exposure=0.52)
    _set_daylight_sky(scene, strength=2.45)

    # Crisp 24-deg raking sunlight on camera-side starboard 3/4 hemisphere (az=-82 deg -> lights split mandibles, rotary cannon & gull wing!)
    _add_sun_light(scene, "ShkSunFront", azimuth_deg=-82.0, elevation_deg=24.0, energy=6.8, color=(1.0, 0.95, 0.87), angle_deg=0.90)
    add_point_light(scene, "ShkCkGlow", (+1.75, 0.0, +0.86), energy=85.0, color=(0.20, 0.82, 0.98), radius=0.26)

    # Predatory 3/4 front-starboard angle slightly elevated to showcase split-prong mandibles + rotary channel + forward-swept gull blades!
    add_camera(scene, (+14.8, -10.4, +3.45), (+0.3, 0.0, +0.22), lens=35.0)
    imgs["shk_1"] = render_to_u8(scene, tmp_png)

    # === SHOT 7: SHRIKE V5.5 DAYLIGHT AFT 2D STEALTH NOZZLES + OPEN S1 MAINTENANCE BAY 2-UP SHEET ===
    print("[preview_ships_s1a] Rendering Shrike V5.5 Shot 2/2: Daylight Aft 2D Nozzles & Open S1 Service Bay...", flush=True)

    # Panel A (Left): Daylight Aft-Port 3/4 (Twin 2D flat-chevron stealth nozzles + canted dorsal/ventral fins + forward-swept blades!)
    _cleanup_lights_and_cams(scene)
    _set_cycles_filmic(scene, 680, 620, samples=96, exposure=0.54)
    _set_daylight_sky(scene, strength=2.40)

    _add_sun_light(scene, "ShkSunAft", azimuth_deg=+96.0, elevation_deg=24.0, energy=6.6, color=(1.0, 0.95, 0.87), angle_deg=0.90)
    add_point_light(scene, "NozPort", (-8.80, +1.02, +0.20), energy=360.0, color=(0.18, 0.64, 1.0), radius=0.28)
    add_point_light(scene, "NozStbd", (-8.80, -1.02, +0.20), energy=360.0, color=(0.18, 0.64, 1.0), radius=0.28)
    add_point_light(scene, "BayLight", (-2.85, +1.28, +1.08), energy=38.0, color=(1.0, 0.92, 0.80), radius=0.26)

    add_camera(scene, (-14.8, +9.8, +3.75), (-1.1, +0.1, +0.28), lens=34.0)
    shk_aft = render_to_u8(scene, tmp_png)

    # Panel B (Right): Crisp Daylight Close-Up of OPEN Port Maintenance Bay (5 Weathered Varda S1 Modules + Raised Hatch + Ladder + Canopy!)
    _cleanup_lights_and_cams(scene)
    _set_cycles_filmic(scene, 680, 620, samples=112, exposure=0.52)
    _set_daylight_sky(scene, strength=2.40)

    _add_sun_light(scene, "ShkSunClose", azimuth_deg=+36.0, elevation_deg=26.0, energy=6.2, color=(1.0, 0.95, 0.88), angle_deg=0.90)
    add_point_light(scene, "BayWork", (-2.85, +1.42, +1.28), energy=48.0, color=(1.0, 0.94, 0.86), radius=0.30)
    add_point_light(scene, "BayShd",  (-2.86, +1.18, +0.84), energy=24.0, color=(0.24, 0.82, 0.98), radius=0.22)
    add_point_light(scene, "CkClose", (+1.65, +0.20, +0.96), energy=75.0, color=(0.22, 0.82, 0.98), radius=0.26)

    add_camera(scene, (+2.15, +6.45, +2.65), (-1.45, +0.62, +0.44), lens=32.0)
    shk_close = render_to_u8(scene, tmp_png)
    _cleanup_props(props)

    sh_clean = np.zeros((620, 1368, 3), dtype=np.uint8)
    sh_clean[:, :] = (16, 19, 24)
    sh_clean[:, 0:680] = shk_aft
    sh_clean[:, 688:1368] = shk_close
    imgs["shk_2_clean"] = sh_clean

    sh = np.zeros((686, 1380, 3), dtype=np.uint8)
    sh[:, :] = (16, 19, 24)
    _fill_rect(sh, 0, 0, 1380, 48, UI_BAR_BG)
    _fill_rect(sh, 0, 45, 1380, 48, UI_ACCENT_STEEL)
    _draw_text(sh, "SHRIKE V5.5 // 2D STEALTH VECTOR NOZZLES + OPEN S1 SERVICE BAY", 14, 16, scale=2, col=UI_TEXT_CHALK)
    sh[56:676, 8:688] = shk_aft
    sh[56:676, 692:1372] = shk_close
    for rx0, lbl in (
        (8, "AFT 3/4 // 2D FLAT-CHEVRON NOZZLES + FORWARD-SWEPT GULL WINGS"),
        (692, "CLOSE-UP // 5 WEATHERED S1 MODULES + RAISED HATCH + LADDER"),
    ):
        _fill_rect(sh, rx0, 654, rx0 + 680, 676, (16, 19, 24))
        _fill_rect(sh, rx0, 654, rx0 + 4, 676, UI_ACCENT_STEEL)
        _draw_text(sh, lbl, rx0 + 10, 661, scale=1, col=UI_TEXT_CHALK)
    imgs["shk_2"] = sh

    return imgs


# ---------------------------------------------------------------------------
# 3x2 Master Showcase Sheet (<= 1400x900, < 480 KB, ZERO toy orange UI!)
# ---------------------------------------------------------------------------

def build_master_sheet_6up(
    tiles: list[tuple[str, np.ndarray]],
    wyv_rep: dict[str, Any],
    shk_rep: dict[str, Any],
) -> np.ndarray:
    tw, th = 450, 276
    pad = 8
    header_h = 48
    out_w = 3 * tw + 4 * pad       # 1382
    out_h = header_h + 2 * th + 3 * pad  # 624
    sheet = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    sheet[:, :] = (16, 19, 24)

    _fill_rect(sheet, 0, 0, out_w, header_h, UI_BAR_BG)
    _fill_rect(sheet, 0, header_h - 3, out_w, header_h, UI_ACCENT_STEEL)
    _draw_text(sheet, "SPACEGAME V5.5 // WYVERN GULL-WING + SHRIKE SPLIT-MANDIBLE", 14, 15, scale=2, col=UI_TEXT_CHALK)
    rtxt = f"WYV {wyv_rep['triangles'] // 1000}K | SHK {shk_rep['triangles'] // 1000}K TRIS"
    _draw_text(sheet, rtxt, out_w - len(rtxt) * 12 - 14, 15, scale=2, col=UI_TEXT_SUB)

    for idx, (label, im) in enumerate(tiles[:6]):
        r, c = divmod(idx, 3)
        tile = fit_rgb_u8(im, tw, th, bg=(16, 19, 24))
        _fill_rect(tile, 0, th - 22, tw, th, (16, 19, 24))
        _fill_rect(tile, 0, th - 22, 4, th, UI_ACCENT_OLIVE if idx < 4 else UI_ACCENT_STEEL)
        _draw_text(tile, label, 10, th - 15, scale=1, col=UI_TEXT_CHALK)
        x0 = pad + c * (tw + pad)
        y0 = header_h + pad + r * (th + pad)
        sheet[y0:y0 + th, x0:x0 + tw] = tile
    return sheet


# ---------------------------------------------------------------------------
# Main Entrypoint
# ---------------------------------------------------------------------------

def main() -> int:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    os.makedirs(WYVERN_OUT_DIR, exist_ok=True)
    os.makedirs(SHRIKE_OUT_DIR, exist_ok=True)

    ty_raw_mats = build_tessel_yards_materials(livery="standard", wear=0.14)
    kit_cache: dict[str, bpy.types.Mesh] = {}

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_png = os.path.join(tmpdir, "frame.png")

        # 1. Build, Export & Render WYVERN V5.5
        print("[preview_ships_s1a] === BUILDING & EXPORTING WYVERN V5.5 ===", flush=True)
        clear_objects(scene)
        wyv_objs, wyv_rep = build_wyvern_v5(scene, mats=ty_raw_mats, kit_cache=kit_cache, export=True, out_dir=WYVERN_OUT_DIR)
        wyv_imgs = render_wyvern_gallery(scene, wyv_objs, wyv_rep, tmp_png)

        wyv_files = [
            ("wyv_1", "wyvern_v5_1_hero_3q_exterior.jpg"),
            ("wyv_2", "wyvern_v5_2_aft_thrusters_and_open_ramp.jpg"),
            ("wyv_3", "wyvern_v5_3_orthographic_blueprint_3view.jpg"),
            ("wyv_4", "wyvern_v5_4_interior_engineering_and_cargo.jpg"),
            ("wyv_5", "wyvern_v5_5_cockpit_pov_in_flight.jpg"),
        ]
        for key, fname in wyv_files:
            fpath = os.path.join(WYVERN_OUT_DIR, fname)
            sz = save_jpeg_under_limit(fpath, wyv_imgs[key], max_bytes=455_000, max_w=1400, max_h=1000)
            print(f"[preview_ships_s1a] Saved {fname:48s} ({sz // 1024:3d} KB)", flush=True)

        # 2. Build, Export & Render SHRIKE V5.5
        print("[preview_ships_s1a] === BUILDING & EXPORTING SHRIKE V5.5 ===", flush=True)
        clear_objects(scene)
        shk_objs, shk_rep = build_shrike_v5(scene, mats=ty_raw_mats, kit_cache=kit_cache, export=True, out_dir=SHRIKE_OUT_DIR)
        shk_imgs = render_shrike_gallery(scene, shk_objs, shk_rep, tmp_png)

        shk_files = [
            ("shk_1", "shrike_v5_1_hero_3q_exterior.jpg"),
            ("shk_2", "shrike_v5_2_aft_in_flight_and_cockpit_sheet.jpg"),
        ]
        for key, fname in shk_files:
            fpath = os.path.join(SHRIKE_OUT_DIR, fname)
            sz = save_jpeg_under_limit(fpath, shk_imgs[key], max_bytes=455_000, max_w=1400, max_h=1000)
            print(f"[preview_ships_s1a] Saved {fname:48s} ({sz // 1024:3d} KB)", flush=True)

        # 3. Build & Save Crisp 3x2 Master Showcase Sheet
        sheet = build_master_sheet_6up(
            [
                ("1. WYVERN V5.5 // GULL-WING HERO 3/4", wyv_imgs["wyv_1"]),
                ("2. WYVERN V5.5 // TWIN BOOMS + OPEN RAMP", wyv_imgs["wyv_2"]),
                ("3. WYVERN V5.5 // MATTE HAB & SYSTEMS", wyv_imgs["wyv_4"]),
                ("4. WYVERN V5.5 // COCKPIT POV (IN FLIGHT)", wyv_imgs["wyv_5"]),
                ("5. SHRIKE V5.5 // SPLIT-MANDIBLE HERO 3/4", shk_imgs["shk_1"]),
                ("6. SHRIKE V5.5 // 2D NOZZLES + OPEN S1 BAY", shk_imgs["shk_2_clean"]),
            ],
            wyv_rep,
            shk_rep,
        )
        sheet_path = os.path.join(SHIPS_V5_ROOT, "ships_s1a_master_sheet_6up.jpg")
        s_sz = save_jpeg_under_limit(sheet_path, sheet, max_bytes=450_000, max_w=1400, max_h=900)
        print(f"[preview_ships_s1a] Saved {'ships_s1a_master_sheet_6up.jpg':48s} ({s_sz // 1024:3d} KB)", flush=True)

    elapsed = time.time() - t0
    print(f"[preview_ships_s1a] ALL DONE in {elapsed:.1f}s!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
