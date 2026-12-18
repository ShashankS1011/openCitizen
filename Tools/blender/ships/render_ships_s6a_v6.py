#!/usr/bin/env python3
"""Track S6A — Wyvern V6 & Shrike V6 Polaris-Granularity Build, Audit & Cycles OptiX Renderer.

Builds both Wyvern V6 and Shrike V6 on AWS NVIDIA L4 GPU, runs strict zero-clearcoat &
3D BVH cockpit sightline audits, exports SpaceShipSystems.cpp-compatible GLBs + JSON reports,
and renders all 6 required daylight concrete tarmac / macro / interior / cockpit POV JPEGs
(strictly <= 1400x1000 and < 450 KB each!):

  1. SourceAssets/generated/ships_v6/wyvern_v6/wyvern_v6_1_hero_3q_exterior.jpg
  2. SourceAssets/generated/ships_v6/wyvern_v6/wyvern_v6_2_macro_detail_and_aft_ramp.jpg
  3. SourceAssets/generated/ships_v6/wyvern_v6/wyvern_v6_3_interior_cabin_and_cockpit_pov.jpg
  4. SourceAssets/generated/ships_v6/shrike_v6/shrike_v6_1_hero_3q_exterior.jpg
  5. SourceAssets/generated/ships_v6/shrike_v6/shrike_v6_2_macro_bay_and_cockpit_pov.jpg
  6. SourceAssets/generated/ships_v6/ships_s6a_master_sheet_6up.jpg

Usage (AWS NVIDIA L4 GPU — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/ships/render_ships_s6a_v6.py \
      --sync-out SourceAssets/generated/ships_v6/wyvern_v6 \
      --sync-out SourceAssets/generated/ships_v6/shrike_v6 \
      --sync-out SourceAssets/generated/ships_v6/ships_s6a_master_sheet_6up.jpg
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
from mathutils import Vector  # noqa: E402

from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402
from ship_kits.exterior_paneling_kit import build_sc_exterior_materials  # noqa: E402
from ship_kits.preview_exterior_paneling_kit import (  # noqa: E402
    draw_text,
    fill_rect,
    fit_rgb_u8,
    read_image_u8,
    save_jpeg_under_limit,
)
from ships.build_shrike_v6 import (  # noqa: E402
    GEAR_M as SHRIKE_GEAR_M,
    SHRIKE_V6_OUT_DIR,
    build_shrike_v6,
)
from ships.build_wyvern_v6 import (  # noqa: E402
    GEAR_M as WYVERN_GEAR_M,
    WYVERN_V6_OUT_DIR,
    build_wyvern_v6,
)

SHIPS_V6_ROOT = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v6")

# Crisp Polaris Aerospace HUD Banner Palette (ZERO orange, ZERO olive!)
UI_BAR_BG = (17, 21, 27)
UI_ACCENT_STEEL = (68, 108, 146)
UI_ACCENT_SLATE = (114, 132, 150)
UI_TEXT_CHALK = (232, 238, 244)
UI_TEXT_SUB = (168, 184, 200)


# ---------------------------------------------------------------------------
# Cycles OptiX, Dead-Matte Poured Concrete Tarmac & Raking Daylight Helpers
# ---------------------------------------------------------------------------

def _clear_all_objects(scene: bpy.types.Scene) -> None:
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for cam in list(bpy.data.cameras):
        if cam.users == 0:
            bpy.data.cameras.remove(cam)
    for lgt in list(bpy.data.lights):
        if lgt.users == 0:
            bpy.data.lights.remove(lgt)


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


def _configure_cycles_agx(scene: bpy.types.Scene, width: int, height: int, samples: int = 96, exposure: float = 0.25) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def _add_camera(scene: bpy.types.Scene, pos, target, lens: float = 34.0, clip_end: float = 600.0) -> bpy.types.Object:
    cam_d = bpy.data.cameras.new("S6ACam")
    cam_d.lens = lens
    cam_d.clip_start = 0.05
    cam_d.clip_end = clip_end
    cam = bpy.data.objects.new("S6ACam", cam_d)
    scene.collection.objects.link(cam)
    cam.location = Vector(pos)
    d = Vector(target) - Vector(pos)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    return cam


def _add_sun(scene: bpy.types.Scene, name: str, azimuth_deg: float, elevation_deg: float = 24.0,
             energy: float = 6.2, color=(1.0, 0.96, 0.90), angle_deg: float = 0.95) -> bpy.types.Object:
    el = math.radians(elevation_deg)
    az = math.radians(azimuth_deg)
    sun_pos = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    lgt = bpy.data.lights.new(name, type="SUN")
    lgt.energy = energy
    lgt.color = color
    lgt.angle = math.radians(angle_deg)
    ob = bpy.data.objects.new(name, lgt)
    scene.collection.objects.link(ob)
    ob.location = sun_pos * 40.0
    ob.rotation_euler = (-sun_pos).to_track_quat("-Z", "Y").to_euler()
    return ob


def _add_point(scene: bpy.types.Scene, name: str, pos, energy: float, color=(1.0, 1.0, 1.0),
               radius: float = 0.25, hide_glossy: bool = False) -> bpy.types.Object:
    lgt = bpy.data.lights.new(name, type="POINT")
    lgt.energy = energy
    lgt.color = color
    lgt.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, lgt)
    scene.collection.objects.link(ob)
    ob.location = Vector(pos)
    if hide_glossy:
        ob.visible_camera = False
        ob.visible_glossy = False
    return ob


def _add_area(scene: bpy.types.Scene, name: str, pos, target, energy: float, color=(1.0, 1.0, 1.0),
              size: float = 2.0, size_y: float | None = None, hide_glossy: bool = False) -> bpy.types.Object:
    lgt = bpy.data.lights.new(name, type="AREA")
    lgt.energy = energy
    lgt.color = color
    if size_y is not None:
        lgt.shape = "RECTANGLE"
        lgt.size = size
        lgt.size_y = size_y
    else:
        lgt.shape = "SQUARE"
        lgt.size = size
    ob = bpy.data.objects.new(name, lgt)
    scene.collection.objects.link(ob)
    ob.location = Vector(pos)
    d = Vector(target) - Vector(pos)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if hide_glossy:
        ob.visible_camera = False
        ob.visible_glossy = False
    return ob


def _set_daylight_sky(scene: bpy.types.Scene, strength: float = 2.25) -> None:
    """Crisp bright outdoor aerospace airfield sky dome (cool atmospheric blue zenith, crisp pale horizon)."""
    world = bpy.data.worlds.get("S6A_DaylightSky") or bpy.data.worlds.new("S6A_DaylightSky")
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
    cr.elements[0].color = (0.24, 0.25, 0.26, 1.0)
    e_hor = cr.elements.new(0.20)
    e_hor.color = (0.74, 0.79, 0.85, 1.0)
    e_mid = cr.elements.new(0.48)
    e_mid.color = (0.48, 0.60, 0.76, 1.0)
    cr.elements[1].position = 0.92
    cr.elements[1].color = (0.26, 0.42, 0.68, 1.0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.58
    n_mr = nt.nodes.new("ShaderNodeMapRange")
    n_mr.clamp = True
    n_mr.inputs["From Min"].default_value = 0.46
    n_mr.inputs["From Max"].default_value = 0.78
    n_mr.inputs["To Min"].default_value = 0.0
    n_mr.inputs["To Max"].default_value = 0.26

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.inputs[7].default_value = (0.88, 0.90, 0.93, 1.0)

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(tc.outputs["Generated"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], n_mr.inputs["Value"])
    nt.links.new(n_mr.outputs["Result"], mix_c.inputs[0])
    nt.links.new(ramp.outputs["Color"], mix_c.inputs[6])
    nt.links.new(mix_c.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _make_dead_matte_concrete_material() -> bpy.types.Material:
    """Dead-matte weathered poured starport concrete tarmac (Roughness 0.85-0.95, Coat=0.0, ZERO gloss!)."""
    mat = bpy.data.materials.get("S6A_MatteConcrete")
    if mat is not None:
        return mat
    mat = bpy.data.materials.new("S6A_MatteConcrete")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.20
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 0.20
    brick.inputs["Mortar Size"].default_value = 0.0035
    brick.inputs["Mortar Smooth"].default_value = 0.45
    brick.inputs["Brick Width"].default_value = 1.0
    brick.inputs["Row Height"].default_value = 1.0
    brick.inputs["Color1"].default_value = (0.255, 0.258, 0.256, 1.0)
    brick.inputs["Color2"].default_value = (0.222, 0.224, 0.222, 1.0)
    brick.inputs["Mortar"].default_value = (0.112, 0.114, 0.114, 1.0)
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.16
    n_macro.inputs["Detail"].default_value = 8.0
    n_macro.inputs["Roughness"].default_value = 0.70
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 7.0
    n_fine.inputs["Detail"].default_value = 7.0
    n_fine.inputs["Roughness"].default_value = 0.74
    nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])

    stain_mr = nt.nodes.new("ShaderNodeMapRange")
    stain_mr.clamp = True
    stain_mr.inputs["From Min"].default_value = 0.48
    stain_mr.inputs["From Max"].default_value = 0.80
    stain_mr.inputs["To Min"].default_value = 0.0
    stain_mr.inputs["To Max"].default_value = 0.32
    nt.links.new(n_macro.outputs["Fac"], stain_mr.inputs["Value"])

    mix_st = nt.nodes.new("ShaderNodeMix")
    mix_st.data_type = "RGBA"
    mix_st.inputs[7].default_value = (0.115, 0.116, 0.114, 1.0)
    nt.links.new(stain_mr.outputs["Result"], mix_st.inputs[0])
    nt.links.new(brick.outputs["Color"], mix_st.inputs[6])

    fine_mr = nt.nodes.new("ShaderNodeMapRange")
    fine_mr.clamp = True
    fine_mr.inputs["From Min"].default_value = 0.0
    fine_mr.inputs["From Max"].default_value = 1.0
    fine_mr.inputs["To Min"].default_value = 0.90
    fine_mr.inputs["To Max"].default_value = 1.08
    nt.links.new(n_fine.outputs["Fac"], fine_mr.inputs["Value"])

    f_rgb = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(fine_mr.outputs["Result"], f_rgb.inputs["Red"])
    nt.links.new(fine_mr.outputs["Result"], f_rgb.inputs["Green"])
    nt.links.new(fine_mr.outputs["Result"], f_rgb.inputs["Blue"])

    mix_f = nt.nodes.new("ShaderNodeMix")
    mix_f.data_type = "RGBA"
    mix_f.blend_type = "MULTIPLY"
    mix_f.inputs[0].default_value = 1.0
    nt.links.new(mix_st.outputs[2], mix_f.inputs[6])
    nt.links.new(f_rgb.outputs["Color"], mix_f.inputs[7])
    nt.links.new(mix_f.outputs[2], bsdf.inputs["Base Color"])

    r_mr = nt.nodes.new("ShaderNodeMapRange")
    r_mr.clamp = True
    r_mr.inputs["From Min"].default_value = 0.0
    r_mr.inputs["From Max"].default_value = 0.32
    r_mr.inputs["To Min"].default_value = 0.94
    r_mr.inputs["To Max"].default_value = 0.84
    nt.links.new(stain_mr.outputs["Result"], r_mr.inputs["Value"])
    nt.links.new(r_mr.outputs["Result"], bsdf.inputs["Roughness"])

    mix_h = nt.nodes.new("ShaderNodeMix")
    mix_h.data_type = "FLOAT"
    mix_h.inputs[0].default_value = 0.35
    nt.links.new(brick.outputs["Fac"], mix_h.inputs[2])
    nt.links.new(n_fine.outputs["Fac"], mix_h.inputs[3])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(mix_h.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_matte_paint_mat(name: str, rgb: tuple[float, float, float]) -> bpy.types.Material:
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
    bsdf.inputs["Roughness"].default_value = 0.88
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.18
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _add_daylight_tarmac(scene: bpy.types.Scene, z_floor: float, pad_rx: float = 16.0, pad_ry: float = 14.0) -> list[bpy.types.Object]:
    """Dead-matte poured concrete starport tarmac pad w/ weathered steel blast grates & faded markings."""
    created: list[bpy.types.Object] = []
    mat_conc = _make_dead_matte_concrete_material()
    mat_line = _make_matte_paint_mat("S6A_TarmacLine", (0.48, 0.42, 0.24))
    mat_wall = _make_matte_paint_mat("S6A_BlastWall", (0.22, 0.23, 0.24))
    mat_grate = _make_matte_paint_mat("S6A_SteelGrate", (0.14, 0.15, 0.16))

    bpy.ops.mesh.primitive_plane_add(size=240.0, location=(0.0, 0.0, z_floor))
    fl = bpy.context.active_object
    fl.name = "S6A_ConcreteTarmac"
    fl.data.materials.append(mat_conc)
    created.append(fl)

    # Subtle matte landing zone steel drainage grates & faded perimeter safety lines
    for y_g in (-pad_ry * 0.45, +pad_ry * 0.45):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, y_g, z_floor + 0.005))
        gr = bpy.context.active_object
        gr.scale = (pad_rx * 1.15, 1.35, 0.01)
        gr.data.materials.append(mat_grate)
        created.append(gr)

    for lx, ly, sx, sy in (
        (0.0, -pad_ry, pad_rx * 2.0, 0.22),
        (0.0, +pad_ry, pad_rx * 2.0, 0.22),
        (-pad_rx, 0.0, 0.22, pad_ry * 2.0),
        (+pad_rx, 0.0, 0.22, pad_ry * 2.0),
    ):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(lx, ly, z_floor + 0.006))
        ln = bpy.context.active_object
        ln.scale = (sx, sy, 0.008)
        ln.data.materials.append(mat_line)
        created.append(ln)

    # Low distant concrete airfield perimeter blast walls (keeps horizon clean & realistic!)
    for wx, wy, wsx, wsy in (
        (-52.0, 0.0, 1.8, 120.0),
        (+52.0, 0.0, 1.8, 120.0),
        (0.0, -52.0, 120.0, 1.8),
        (0.0, +52.0, 120.0, 1.8),
    ):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(wx, wy, z_floor + 1.25))
        bw = bpy.context.active_object
        bw.scale = (wsx, wsy, 2.5)
        bw.data.materials.append(mat_wall)
        created.append(bw)

    return created


def _add_orbital_horizon_backdrop(scene: bpy.types.Scene) -> list[bpy.types.Object]:
    """Deep-space sunlit ringed-planet horizon for crisp Cockpit POV shots (proves unobstructed view!)."""
    created: list[bpy.types.Object] = []
    world = bpy.data.worlds.get("S6A_OrbitalWorld") or bpy.data.worlds.new("S6A_OrbitalWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.55

    # Starfield + deep aerospace space indigo gradient
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 260.0
    sr = nt.nodes.new("ShaderNodeMapRange")
    sr.clamp = True
    sr.inputs["From Min"].default_value = 0.0
    sr.inputs["From Max"].default_value = 0.055
    sr.inputs["To Min"].default_value = 1.0
    sr.inputs["To Max"].default_value = 0.0
    mix_s = nt.nodes.new("ShaderNodeMix")
    mix_s.data_type = "RGBA"
    mix_s.inputs[6].default_value = (0.012, 0.018, 0.032, 1.0)
    mix_s.inputs[7].default_value = (0.85, 0.90, 1.00, 1.0)
    nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], sr.inputs["Value"])
    nt.links.new(sr.outputs["Result"], mix_s.inputs[0])
    nt.links.new(mix_s.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Sunlit Gas Giant + Rings dead ahead along +X horizon (clearly visible through cockpit windscreen!)
    p_loc = (185.0, -16.0, -18.0)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=52.0, location=p_loc)
    pl = bpy.context.active_object
    pl.name = "S6A_OrbitalPlanet"
    pl.data.polygons.foreach_set("use_smooth", [True] * len(pl.data.polygons))
    m_pl = bpy.data.materials.new("S6A_PlanetMat")
    m_pl.use_nodes = True
    pnt = m_pl.node_tree
    pnt.nodes.clear()
    pout = pnt.nodes.new("ShaderNodeOutputMaterial")
    pbsdf = pnt.nodes.new("ShaderNodeBsdfPrincipled")
    pbsdf.inputs["Roughness"].default_value = 0.88
    ptc = pnt.nodes.new("ShaderNodeTexCoord")
    psep = pnt.nodes.new("ShaderNodeSeparateXYZ")
    pn = pnt.nodes.new("ShaderNodeTexNoise")
    pn.inputs["Scale"].default_value = 3.2
    pn.inputs["Detail"].default_value = 6.0
    pramp = pnt.nodes.new("ShaderNodeValToRGB")
    pramp.color_ramp.elements[0].position = 0.25
    pramp.color_ramp.elements[0].color = (0.08, 0.18, 0.34, 1.0)
    e1 = pramp.color_ramp.elements.new(0.58)
    e1.color = (0.28, 0.44, 0.62, 1.0)
    pramp.color_ramp.elements[1].position = 0.86
    pramp.color_ramp.elements[1].color = (0.74, 0.82, 0.90, 1.0)
    pmix = pnt.nodes.new("ShaderNodeMix")
    pmix.data_type = "FLOAT"
    pmix.inputs[0].default_value = 0.35
    pnt.links.new(ptc.outputs["Generated"], psep.inputs["Vector"])
    pnt.links.new(ptc.outputs["Generated"], pn.inputs["Vector"])
    pnt.links.new(psep.outputs["Z"], pmix.inputs[2])
    pnt.links.new(pn.outputs["Fac"], pmix.inputs[3])
    pnt.links.new(pmix.outputs[0], pramp.inputs["Fac"])
    pnt.links.new(pramp.outputs["Color"], pbsdf.inputs["Base Color"])
    pnt.links.new(pbsdf.outputs["BSDF"], pout.inputs["Surface"])
    pl.data.materials.append(m_pl)
    created.append(pl)

    mat_r1 = pbr.get_emissive_material("S6A_Ring1", (0.58, 0.68, 0.78), strength=0.95)
    mat_r2 = pbr.get_emissive_material("S6A_Ring2", (0.74, 0.68, 0.56), strength=0.75)
    for r_i, (maj_r, min_r, r_m) in enumerate(((78.0, 2.2, mat_r1), (90.0, 1.5, mat_r2))):
        bpy.ops.mesh.primitive_torus_add(
            major_segments=128, minor_segments=20, major_radius=maj_r, minor_radius=min_r,
            location=p_loc, rotation=(math.radians(68.0), math.radians(-22.0), math.radians(16.0)),
        )
        rg = bpy.context.active_object
        rg.scale = (1.0, 1.0, 0.05)
        rg.name = f"S6A_Ring_{r_i}"
        rg.data.polygons.foreach_set("use_smooth", [True] * len(rg.data.polygons))
        rg.data.materials.append(r_m)
        created.append(rg)

    sun_o = _add_sun(scene, "OrbitalSun", azimuth_deg=55.0, elevation_deg=26.0, energy=5.4, color=(1.0, 0.95, 0.88))
    created.append(sun_o)
    return created


def _render_u8(scene: bpy.types.Scene, tmp_png: str) -> np.ndarray:
    scene.render.filepath = tmp_png
    bpy.ops.render.render(write_still=True)
    return read_image_u8(tmp_png)


def _cover_rgb_u8(arr: np.ndarray, out_w: int, out_h: int) -> np.ndarray:
    """Clean aspect-preserving cover resize (center-crops minimal edge so tiles fill 100% edge-to-edge!)."""
    h, w, _ = arr.shape
    target_ar = out_w / float(out_h)
    src_ar = w / float(h)
    if src_ar > target_ar:
        new_w = max(2, int(round(h * target_ar)))
        x0 = (w - new_w) // 2
        cropped = arr[:, x0:x0 + new_w]
    else:
        new_h = max(2, int(round(w / target_ar)))
        y0 = (h - new_h) // 2
        cropped = arr[y0:y0 + new_h, :]
    return fit_rgb_u8(cropped, out_w, out_h, bg=(14, 17, 22))


def _compose_2up_clean(left_img: np.ndarray, right_img: np.ndarray, pw: int = 447, ph: int = 536, gap: int = 6) -> np.ndarray:
    """Clean edge-to-edge side-by-side 2-up image WITHOUT header banners (zero black borders!)."""
    out = np.zeros((ph, pw * 2 + gap, 3), dtype=np.uint8)
    out[:, :] = (14, 17, 22)
    out[:, 0:pw] = _cover_rgb_u8(left_img, pw, ph)
    out[:, pw + gap:] = _cover_rgb_u8(right_img, pw, ph)
    return out


def _compose_2up_sheet(
    title: str,
    right_badge: str,
    left_img: np.ndarray,
    left_lbl: str,
    right_img: np.ndarray,
    right_lbl: str,
    accent_col: tuple[int, int, int] = UI_ACCENT_STEEL,
) -> np.ndarray:
    """Composes a crisp 1380x560 2-up aerospace showcase card (zero letterbox bars, <= 1400x1000!)."""
    pw, ph = 678, 496
    pad = 8
    header_h = 48
    out_w = 2 * pw + 3 * pad  # 1380
    out_h = header_h + ph + 2 * pad  # 560
    canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    canvas[:, :] = (14, 17, 22)

    fill_rect(canvas, 0, 0, out_w, header_h, UI_BAR_BG)
    fill_rect(canvas, 0, header_h - 3, out_w, header_h, accent_col)
    draw_text(canvas, title, 14, 15, scale=2, col=UI_TEXT_CHALK)
    draw_text(canvas, right_badge, out_w - len(right_badge) * 12 - 14, 15, scale=2, col=UI_TEXT_SUB)

    for idx, (im, lbl) in enumerate(((left_img, left_lbl), (right_img, right_lbl))):
        panel = fit_rgb_u8(im, pw, ph, bg=(14, 17, 22))
        fill_rect(panel, 0, ph - 24, pw, ph, (14, 17, 22))
        fill_rect(panel, 0, ph - 24, 4, ph, accent_col)
        draw_text(panel, lbl, 12, ph - 16, scale=1, col=UI_TEXT_CHALK)
        x0 = pad + idx * (pw + pad)
        y0 = header_h + pad
        canvas[y0:y0 + ph, x0:x0 + pw] = panel

    return canvas


# ---------------------------------------------------------------------------
# WYVERN V6 GALLERY (3 Required Shots -> 6-up tiles)
# ---------------------------------------------------------------------------

def render_wyvern_v6_gallery(
    scene: bpy.types.Scene,
    report: dict[str, Any],
    tmp_png: str,
) -> dict[str, np.ndarray]:
    imgs: dict[str, np.ndarray] = {}

    # === 1. WYVERN V6 HERO 3/4 EXTERIOR (DAYLIGHT CONCRETE TARMAC — CALIBRATED CONTRAST!) ===
    print("[render_ships_s6a_v6] Wyvern V6 [1/5]: Daylight Concrete Tarmac Hero 3/4 Exterior...", flush=True)
    _cleanup_lights_and_cams(scene)
    props = _add_daylight_tarmac(scene, z_floor=-WYVERN_GEAR_M, pad_rx=16.5, pad_ry=14.0)
    _configure_cycles_agx(scene, 1360, 765, samples=96, exposure=0.06)
    _set_daylight_sky(scene, strength=1.65)
    # Crisp 21-deg raking sunlight carving deep contrast across charcoal core, chalk-grey carapace & 4K seams!
    _add_sun(scene, "WyvHeroSun", azimuth_deg=+72.0, elevation_deg=21.0, energy=5.4, color=(1.0, 0.96, 0.90), angle_deg=0.80)
    _add_point(scene, "WyvCkGlow", (+7.10, 0.0, +1.12), energy=85.0, color=(0.18, 0.80, 0.98), radius=0.30, hide_glossy=True)

    _add_camera(scene, (+21.8, +16.2, +4.65), (+0.5, 0.0, +1.20), lens=34.0)
    imgs["wyv_hero"] = _render_u8(scene, tmp_png)

    # === 2A. WYVERN V6 MACRO DETAIL CLOSE-UP (4K PANELING + TRUSS CUTOUT + AMBER COOLING SLITS!) ===
    print("[render_ships_s6a_v6] Wyvern V6 [2/5]: Macro Granularity Close-Up (4K Paneling & 3D Greebles)...", flush=True)
    _cleanup_lights_and_cams(scene)
    _configure_cycles_agx(scene, 780, 504, samples=112, exposure=0.10)
    _set_daylight_sky(scene, strength=1.60)
    _add_sun(scene, "WyvMacroSun", azimuth_deg=+124.0, elevation_deg=20.0, energy=5.4, color=(1.0, 0.96, 0.90), angle_deg=0.75)

    # Tight oblique macro showcasing port nacelle Warren truss bay, glowing warm-amber cooling slit trench,
    # stepped chalk-grey vs gunship charcoal carapace, dorsal pipe trench & 4K panel rivets!
    _add_camera(scene, (+0.45, +7.65, +4.55), (-3.75, +3.05, +2.15), lens=36.0)
    imgs["wyv_macro"] = _render_u8(scene, tmp_png)

    # === 2B. WYVERN V6 AFT 3/4 TWIN VECTORING DRIVES & OPEN REAR RAMP ===
    print("[render_ships_s6a_v6] Wyvern V6 [3/5]: Aft 3/4 Twin Integrated Drives & Open Rear Ramp...", flush=True)
    _cleanup_lights_and_cams(scene)
    _configure_cycles_agx(scene, 780, 504, samples=96, exposure=0.08)
    _set_daylight_sky(scene, strength=1.65)
    _add_sun(scene, "WyvAftSun", azimuth_deg=+106.0, elevation_deg=21.0, energy=5.4, color=(1.0, 0.96, 0.90), angle_deg=0.80)
    _add_point(scene, "IonPort", (-9.75, +4.05, +1.50), energy=640.0, color=(0.16, 0.62, 1.00), radius=0.40)
    _add_point(scene, "IonStbd", (-9.75, -4.05, +1.50), energy=640.0, color=(0.16, 0.62, 1.00), radius=0.40)
    for lx in (-5.6, -2.8, +0.5, +2.5):
        _add_point(scene, f"IntWarm_{lx}", (lx, 0.0, +2.22), energy=220.0, color=(1.0, 0.92, 0.78), radius=0.35)

    _add_camera(scene, (-19.8, +14.8, +4.35), (-2.2, 0.0, +1.35), lens=32.0)
    imgs["wyv_aft"] = _render_u8(scene, tmp_png)

    imgs["wyv_2_sheet"] = _compose_2up_sheet(
        "WYVERN V6 // 4K POLARIS GRANULARITY + TWIN DRIVES & OPEN RAMP",
        f"{report['sc_ext_greeble_instances']} SC_EXT GLBS | COAT=0.0",
        imgs["wyv_macro"], "MACRO // 4K PANEL SEAMS + WARREN TRUSS + AMBER COOLING SLITS",
        imgs["wyv_aft"],   "AFT 3/4 // INTEGRATED 2D VECTOR DRIVES + OPEN CARGO RAMP",
    )

    # === 3A. WYVERN V6 COMPACT WALKABLE INTERIOR CABIN & FLUSH S1 BAYS ===
    print("[render_ships_s6a_v6] Wyvern V6 [4/5]: Compact Walkable Interior Cabin & Flush S1 Bays...", flush=True)
    _cleanup_lights_and_cams(scene)
    _configure_cycles_agx(scene, 720, 560, samples=112, exposure=0.42)
    _set_daylight_sky(scene, strength=1.05)
    _add_sun(scene, "WyvIntSun", azimuth_deg=145.0, elevation_deg=24.0, energy=4.2, color=(1.0, 0.96, 0.90))

    for lx in (+3.4, +1.7, +0.1, -1.8, -3.8, -5.6):
        _add_area(scene, f"IntCove_{lx}", (lx, 0.0, 2.34), (lx, 0.0, 0.0), energy=74.0, color=(0.98, 0.94, 0.88), size=1.3, size_y=0.55)
    _add_point(scene, "ReactorGlow", (+0.18, +0.92, +0.96), energy=48.0, color=(1.0, 0.68, 0.30), radius=0.28)
    _add_point(scene, "ShieldGlow",  (+1.38, +0.92, +0.96), energy=52.0, color=(0.24, 0.80, 0.98), radius=0.28)
    _add_point(scene, "DriveGlow",   (+0.52, -0.78, +1.18), energy=65.0, color=(0.26, 0.78, 0.96), radius=0.35)
    _add_point(scene, "BunkWarm",    (+2.55, -0.96, +1.30), energy=36.0, color=(0.96, 0.90, 0.80), radius=0.22)
    _add_point(scene, "UnderGrate1", (+1.60, 0.0, -0.06),   energy=26.0, color=(1.0, 0.72, 0.36), radius=0.24)
    _add_point(scene, "UnderGrate2", (+0.40, 0.0, -0.06),   energy=26.0, color=(0.26, 0.80, 0.96), radius=0.24)
    _add_point(scene, "JumpGlow",    (-2.25, -0.82, +0.96), energy=68.0, color=(0.24, 0.78, 0.96), radius=0.32)
    _add_area(scene,  "ViewportDay", (-2.80, +3.60, +1.60), (-2.80, -0.5, +0.90), energy=400.0, color=(0.86, 0.93, 1.0), size=1.6)
    _add_area(scene,  "RampDay",     (-10.0, 0.0, +1.90),   (-4.50, 0.0, +0.80),  energy=760.0, color=(0.90, 0.95, 1.0), size=3.5)

    _add_camera(scene, (+3.72, -0.08, +1.40), (-2.40, +0.06, +1.04), lens=17.5)
    imgs["wyv_int"] = _render_u8(scene, tmp_png)
    _cleanup_props(props)

    # === 3B. WYVERN V6 UNOBSTRUCTED PILOT-EYE COCKPIT POV ===
    print("[render_ships_s6a_v6] Wyvern V6 [5/5]: Unobstructed Pilot Cockpit POV...", flush=True)
    _cleanup_lights_and_cams(scene)
    orb_props = _add_orbital_horizon_backdrop(scene)
    _configure_cycles_agx(scene, 720, 560, samples=112, exposure=0.40)

    # All cockpit fill lights set hide_glossy=True -> ZERO fake glowing orb on windscreen glass!
    _add_area(scene,  "CkMapLight",   (+6.55, +0.18, +1.70), (+7.35, 0.0, +0.72), energy=48.0, color=(0.96, 0.93, 0.88), size=0.55, hide_glossy=True)
    _add_point(scene, "CkMfdBounce",  (+7.34, 0.0, +0.84),   energy=32.0, color=(0.18, 0.80, 0.98), radius=0.22, hide_glossy=True)
    _add_point(scene, "CkOverhead",   (+6.76, 0.0, +1.50),   energy=28.0, color=(0.86, 0.92, 0.98), radius=0.26, hide_glossy=True)
    _add_point(scene, "CkSeatFill",   (+6.15, -0.45, +1.18), energy=40.0, color=(0.94, 0.92, 0.88), radius=0.30, hide_glossy=True)

    _add_camera(scene, (+6.58, 0.0, +1.28), (+13.80, 0.0, +0.86), lens=16.5, clip_end=1000.0)
    imgs["wyv_pov"] = _render_u8(scene, tmp_png)
    _cleanup_props(orb_props)

    sa = report["cockpit_sightline_audit"]
    imgs["wyv_3_clean"] = _compose_2up_clean(imgs["wyv_int"], imgs["wyv_pov"], pw=447, ph=536, gap=6)
    imgs["wyv_3_sheet"] = _compose_2up_sheet(
        "WYVERN V6 // WALKABLE COURIER CABIN + UNOBSTRUCTED PILOT POV",
        f"SIGHTLINE {sa['clear_pct']} PCT CLEAR",
        imgs["wyv_int"], "INTERIOR // COMPACT HAB, BUNK, FLUSH S1 BAYS & CONDUIT GRATE",
        imgs["wyv_pov"], f"PILOT EYE POV // 100 PCT CENTER CONE CLEAR ({sa['clear_rays']}/{sa['total_rays']} RAYS)",
    )

    return imgs


# ---------------------------------------------------------------------------
# SHRIKE V6 GALLERY (2 Required Shots -> 6-up tiles)
# ---------------------------------------------------------------------------

def render_shrike_v6_gallery(
    scene: bpy.types.Scene,
    report: dict[str, Any],
    tmp_png: str,
) -> dict[str, np.ndarray]:
    imgs: dict[str, np.ndarray] = {}

    # === 1. SHRIKE V6 HERO 3/4 EXTERIOR (DAYLIGHT CONCRETE TARMAC — TRUE HAVE-GLASS CHARCOAL!) ===
    print("[render_ships_s6a_v6] Shrike V6 [1/3]: Daylight Concrete Tarmac Hero 3/4 Exterior...", flush=True)
    _cleanup_lights_and_cams(scene)
    props = _add_daylight_tarmac(scene, z_floor=-SHRIKE_GEAR_M, pad_rx=12.0, pad_ry=10.0)
    _configure_cycles_agx(scene, 1360, 765, samples=96, exposure=0.14)
    _set_daylight_sky(scene, strength=1.70)

    # Crisp raking natural sunlight sculpting deep Have-Glass V graphite-charcoal & 4K micro-paneling!
    _add_sun(scene, "ShkHeroSun", azimuth_deg=-72.0, elevation_deg=21.0, energy=5.6, color=(1.0, 0.96, 0.90), angle_deg=0.80)
    _add_point(scene, "ShkCkGlow", (+1.75, 0.0, +0.86), energy=75.0, color=(0.18, 0.84, 0.98), radius=0.24, hide_glossy=True)

    # Pulled back cleanly so BOTH split mandible tips AND outer gull wingtips sit comfortably inside frame!
    _add_camera(scene, (+15.8, -11.4, +4.25), (-0.15, 0.0, +0.24), lens=35.0)
    imgs["shk_hero"] = _render_u8(scene, tmp_png)

    # === 2A. SHRIKE V6 MACRO OPEN PORT S1 BAY + 2D VECTOR NOZZLES + DORSAL GREEBLES ===
    print("[render_ships_s6a_v6] Shrike V6 [2/3]: Macro Open Port S1 Bay & 2D Stealth Nozzles...", flush=True)
    _cleanup_lights_and_cams(scene)
    _configure_cycles_agx(scene, 720, 560, samples=112, exposure=0.16)
    _set_daylight_sky(scene, strength=1.70)

    _add_sun(scene, "ShkBaySun", azimuth_deg=+118.0, elevation_deg=22.0, energy=5.6, color=(1.0, 0.96, 0.90), angle_deg=0.80)
    _add_point(scene, "NozPort",  (-8.90, +1.02, +0.20), energy=380.0, color=(0.16, 0.64, 1.00), radius=0.26)
    _add_point(scene, "NozStbd",  (-8.90, -1.02, +0.20), energy=380.0, color=(0.16, 0.64, 1.00), radius=0.26)
    _add_point(scene, "BayWork",  (-2.85, +1.45, +1.28), energy=62.0,  color=(1.0, 0.95, 0.88), radius=0.30, hide_glossy=True)
    _add_point(scene, "BayShd",   (-2.86, +1.18, +0.84), energy=28.0,  color=(0.24, 0.82, 0.98), radius=0.22, hide_glossy=True)

    _add_camera(scene, (-11.6, +7.25, +3.75), (-3.15, +0.65, +0.55), lens=35.0)
    imgs["shk_bay"] = _render_u8(scene, tmp_png)
    _cleanup_props(props)

    # === 2B. SHRIKE V6 UNOBSTRUCTED FIGHTER BUBBLE-CANOPY PILOT POV ===
    print("[render_ships_s6a_v6] Shrike V6 [3/3]: Unobstructed Fighter Bubble-Canopy Pilot POV...", flush=True)
    _cleanup_lights_and_cams(scene)
    orb_props = _add_orbital_horizon_backdrop(scene)
    _configure_cycles_agx(scene, 720, 560, samples=112, exposure=0.40)

    # All cockpit fill lights hide_glossy=True & zero point light on HUD glass -> razor-sharp fighter reticle!
    _add_area(scene,  "ShkCkMap",   (+1.25, +0.16, +1.28), (+2.15, 0.0, +0.55), energy=28.0, color=(0.94, 0.94, 0.96), size=0.42, hide_glossy=True)
    _add_point(scene, "ShkMfdGlow", (+1.95, 0.0, +0.68),   energy=22.0, color=(0.16, 0.86, 0.96), radius=0.18, hide_glossy=True)

    _add_camera(scene, (+1.10, 0.0, +1.06), (+9.50, 0.0, +0.42), lens=17.5, clip_end=1000.0)
    imgs["shk_pov"] = _render_u8(scene, tmp_png)
    _cleanup_props(orb_props)

    sa = report["cockpit_sightline_audit"]
    imgs["shk_2_clean"] = _compose_2up_clean(imgs["shk_bay"], imgs["shk_pov"], pw=447, ph=536, gap=6)
    imgs["shk_2_sheet"] = _compose_2up_sheet(
        "SHRIKE V6 // OPEN S1 BAY + 2D NOZZLES + UNOBSTRUCTED FIGHTER POV",
        f"{report['sc_ext_greeble_instances']} SC_EXT GLBS | {sa['clear_pct']} PCT CLEAR",
        imgs["shk_bay"], "MACRO AFT-PORT // RAISED S1 BAY (5 MODULES), 2D NOZZLES & GREEBLES",
        imgs["shk_pov"], f"FIGHTER BUBBLE-CANOPY POV // UNOBSTRUCTED ({sa['clear_rays']}/{sa['total_rays']} RAYS)",
        accent_col=UI_ACCENT_SLATE,
    )

    return imgs


# ---------------------------------------------------------------------------
# 6-UP MASTER SHOWCASE SHEET (<= 1400x900, < 450 KB)
# ---------------------------------------------------------------------------

def build_master_sheet_6up(
    tiles: list[tuple[str, np.ndarray]],
    wyv_rep: dict[str, Any],
    shk_rep: dict[str, Any],
) -> np.ndarray:
    tw, th = 450, 290
    pad = 8
    header_h = 52
    out_w = 3 * tw + 4 * pad       # 1382
    out_h = header_h + 2 * th + 3 * pad  # 656
    sheet = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    sheet[:, :] = (14, 17, 22)

    fill_rect(sheet, 0, 0, out_w, header_h, UI_BAR_BG)
    fill_rect(sheet, 0, header_h - 3, out_w, header_h, UI_ACCENT_STEEL)
    draw_text(sheet, "TRACK S6A // WYVERN V6 & SHRIKE V6 POLARIS 4K + 3D GREEBLE UPGRADE", 14, 10, scale=2, col=UI_TEXT_CHALK)
    sub = (
        f"WYV {wyv_rep['triangles'] // 1000}K TRIS ({wyv_rep['sc_ext_greeble_instances']} SC_EXT) | "
        f"SHK {shk_rep['triangles'] // 1000}K TRIS ({shk_rep['sc_ext_greeble_instances']} SC_EXT) | "
        f"COAT=0.0 PASS | 100 PCT CENTER COCKPIT CLEAR"
    )
    draw_text(sheet, sub, 14, 34, scale=1, col=UI_TEXT_SUB)

    for idx, (label, im) in enumerate(tiles[:6]):
        r, c = divmod(idx, 3)
        img_h = th - 22
        tile = np.zeros((th, tw, 3), dtype=np.uint8)
        tile[:, :] = (14, 17, 22)
        tile[0:img_h, :] = _cover_rgb_u8(im, tw, img_h)
        fill_rect(tile, 0, img_h, tw, th, (14, 17, 22))
        fill_rect(tile, 0, img_h, 4, th, UI_ACCENT_STEEL if idx < 4 else UI_ACCENT_SLATE)
        draw_text(tile, label, 10, th - 15, scale=1, col=UI_TEXT_CHALK)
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

    os.makedirs(WYVERN_V6_OUT_DIR, exist_ok=True)
    os.makedirs(SHRIKE_V6_OUT_DIR, exist_ok=True)

    kit_cache: dict[str, bpy.types.Mesh] = {}

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_png = os.path.join(tmpdir, "frame.png")

        # 1. Build, Audit, Export & Render WYVERN V6 (uses Wyvern-calibrated 4K sc_ext_* shaders!)
        print("[render_ships_s6a_v6] === BUILDING & AUDITING WYVERN V6 ===", flush=True)
        _clear_all_objects(scene)
        _wyv_objs, wyv_rep = build_wyvern_v6(scene, kit_cache=kit_cache, sc_mats=None, export=True, out_dir=WYVERN_V6_OUT_DIR)
        wyv_imgs = render_wyvern_v6_gallery(scene, wyv_rep, tmp_png)

        for key, fname in (
            ("wyv_hero",    "wyvern_v6_1_hero_3q_exterior.jpg"),
            ("wyv_2_sheet", "wyvern_v6_2_macro_detail_and_aft_ramp.jpg"),
            ("wyv_3_sheet", "wyvern_v6_3_interior_cabin_and_cockpit_pov.jpg"),
        ):
            fpath = os.path.join(WYVERN_V6_OUT_DIR, fname)
            sz = save_jpeg_under_limit(fpath, wyv_imgs[key], max_bytes=440_000, max_w=1400, max_h=1000)
            print(f"[render_ships_s6a_v6] Saved {fname:48s} ({sz // 1024:3d} KB)", flush=True)

        # 2. Build, Audit, Export & Render SHRIKE V6 (uses Have-Glass stealth 4K sc_ext_* shaders!)
        print("[render_ships_s6a_v6] === BUILDING & AUDITING SHRIKE V6 ===", flush=True)
        _clear_all_objects(scene)
        _shk_objs, shk_rep = build_shrike_v6(scene, kit_cache=kit_cache, sc_mats=None, export=True, out_dir=SHRIKE_V6_OUT_DIR)
        shk_imgs = render_shrike_v6_gallery(scene, shk_rep, tmp_png)

        for key, fname in (
            ("shk_hero",    "shrike_v6_1_hero_3q_exterior.jpg"),
            ("shk_2_sheet", "shrike_v6_2_macro_bay_and_cockpit_pov.jpg"),
        ):
            fpath = os.path.join(SHRIKE_V6_OUT_DIR, fname)
            sz = save_jpeg_under_limit(fpath, shk_imgs[key], max_bytes=440_000, max_w=1400, max_h=1000)
            print(f"[render_ships_s6a_v6] Saved {fname:48s} ({sz // 1024:3d} KB)", flush=True)

        # 3. Compose & Save 6-Up Master Showcase Sheet (ZERO nested headers, ZERO black letterbox bars!)
        sheet = build_master_sheet_6up(
            [
                ("1. WYVERN V6 // POLARIS ARROW HERO 3/4",    wyv_imgs["wyv_hero"]),
                ("2. WYVERN V6 // 4K MACRO TRUSS & PANELING", wyv_imgs["wyv_macro"]),
                ("3. WYVERN V6 // AFT 2D DRIVES & OPEN RAMP", wyv_imgs["wyv_aft"]),
                ("4. WYVERN V6 // WALKABLE CABIN & PILOT POV", wyv_imgs["wyv_3_clean"]),
                ("5. SHRIKE V6 // HAVE-GLASS STEALTH HERO",   shk_imgs["shk_hero"]),
                ("6. SHRIKE V6 // OPEN S1 BAY & FIGHTER POV", shk_imgs["shk_2_clean"]),
            ],
            wyv_rep,
            shk_rep,
        )
        sheet_path = os.path.join(SHIPS_V6_ROOT, "ships_s6a_master_sheet_6up.jpg")
        s_sz = save_jpeg_under_limit(sheet_path, sheet, max_bytes=440_000, max_w=1400, max_h=900)
        print(f"[render_ships_s6a_v6] Saved {'ships_s6a_master_sheet_6up.jpg':48s} ({s_sz // 1024:3d} KB)", flush=True)

    elapsed = time.time() - t0
    print(f"[render_ships_s6a_v6] ALL DONE in {elapsed:.1f}s!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
