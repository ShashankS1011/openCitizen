#!/usr/bin/env python3
"""Track S6C — Kestrel V6 & Sovereign V6 Polaris 4K + Recessed 3D Greeble Cycles OptiX Renderer.

Builds both `Kestrel V6` (Varda Aerospace) and `Sovereign V6` (Aurelian Works / Concord Naval Yards)
on AWS NVIDIA L4 GPU, runs strict zero-clearcoat (`Coat Weight = 0.0`) & 3D BVH pilot/bridge sightline
audits, exports SpaceShipSystems.cpp-compatible GLBs + JSON reports, and renders all 7 required
matte concrete tarmac daylight / macro / interior / unobstructed POV JPEGs (`<= 1400x1000`, `< 450 KB`):

  1. SourceAssets/generated/ships_v6/kestrel_v6/kestrel_v6_1_hero_3q_exterior.jpg
  2. SourceAssets/generated/ships_v6/kestrel_v6/kestrel_v6_2_macro_recessed_greebles_and_aft.jpg
  3. SourceAssets/generated/ships_v6/kestrel_v6/kestrel_v6_3_interior_and_cockpit_pov.jpg
  4. SourceAssets/generated/ships_v6/sovereign_v6/sovereign_v6_1_hero_3q_exterior.jpg
  5. SourceAssets/generated/ships_v6/sovereign_v6/sovereign_v6_2_macro_recessed_greebles_and_profile.jpg
  6. SourceAssets/generated/ships_v6/sovereign_v6/sovereign_v6_3_interior_and_bridge_pov.jpg
  7. SourceAssets/generated/ships_v6/ships_s6c_master_sheet_6up.jpg

Usage (AWS NVIDIA L4 GPU — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/ships/render_ships_s6c_v6.py \
      --sync-in SourceAssets/generated/ship_textures \
      --sync-in SourceAssets/generated/ship_kits/exterior_paneling_kit \
      --sync-out SourceAssets/generated/ships_v6/kestrel_v6 \
      --sync-out SourceAssets/generated/ships_v6/sovereign_v6 \
      --sync-out SourceAssets/generated/ships_v6/ships_s6c_master_sheet_6up.jpg
"""

from __future__ import annotations

import argparse
import json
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
from ship_kits.preview_exterior_paneling_kit import (  # noqa: E402
    draw_text,
    fill_rect,
    fit_rgb_u8,
    read_image_u8,
    save_jpeg_under_limit,
)
from ships.build_kestrel_v6 import (  # noqa: E402
    GROUND_Z as KES_GROUND_Z,
    KESTREL_V6_OUT_DIR,
    PORT_BOOM_Y,
    build_kestrel_v6_scene,
)
from ships.build_sovereign_v6 import (  # noqa: E402
    BRIDGE_CY,
    GROUND_Z as SOV_GROUND_Z,
    LOWER_DECK_Z,
    SOVEREIGN_V6_OUT_DIR,
    UPPER_DECK_Z,
    build_sovereign_v6_scene,
)

SHIPS_V6_ROOT = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v6")

# Crisp Polaris Aerospace Editorial Palette (ZERO toy orange, ZERO olive!)
UI_BAR_BG = (17, 21, 27)
UI_ACCENT_VARDA = (66, 108, 144)      # Muted Varda steel-blue
UI_ACCENT_AURELIAN = (140, 118, 82)   # Restrained oxidized aged-bronze
UI_TEXT_CHALK = (232, 236, 240)
UI_TEXT_SUB = (168, 184, 198)


# ---------------------------------------------------------------------------
# Cycles OptiX, Dead-Matte Concrete Tarmac, Raking Daylight & Orbital Backdrop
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
            me = ob.data if ob.type == "MESH" else None
            bpy.data.objects.remove(ob, do_unlink=True)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)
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


def _configure_cycles_agx(
    scene: bpy.types.Scene,
    width: int,
    height: int,
    samples: int = 96,
    exposure: float = 0.14,
) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.014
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


def _add_camera(
    scene: bpy.types.Scene,
    pos,
    target,
    lens: float = 34.0,
    clip_start: float = 0.04,
    clip_end: float = 1200.0,
) -> bpy.types.Object:
    cam_d = bpy.data.cameras.new("S6CCam")
    cam_d.lens = lens
    cam_d.clip_start = clip_start
    cam_d.clip_end = clip_end
    cam = bpy.data.objects.new("S6CCam", cam_d)
    scene.collection.objects.link(cam)
    cam.location = Vector(pos)
    d = Vector(target) - Vector(pos)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    return cam


def _add_sun(
    scene: bpy.types.Scene,
    name: str,
    azimuth_deg: float,
    elevation_deg: float = 22.0,
    energy: float = 6.0,
    color=(1.0, 0.96, 0.90),
    angle_deg: float = 0.85,
) -> bpy.types.Object:
    el = math.radians(elevation_deg)
    az = math.radians(azimuth_deg)
    sun_pos = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    lgt = bpy.data.lights.new(name, type="SUN")
    lgt.energy = energy
    lgt.color = color
    lgt.angle = math.radians(angle_deg)
    ob = bpy.data.objects.new(name, lgt)
    scene.collection.objects.link(ob)
    ob.location = sun_pos * 50.0
    ob.rotation_euler = (-sun_pos).to_track_quat("-Z", "Y").to_euler()
    return ob


def _mute_light(ob: bpy.types.Object) -> bpy.types.Object:
    for attr in ("visible_camera", "visible_glossy", "visible_transmission"):
        if hasattr(ob, attr):
            try:
                setattr(ob, attr, False)
            except Exception:
                pass
    return ob


def _add_point(
    scene: bpy.types.Scene,
    name: str,
    pos,
    energy: float,
    color=(1.0, 1.0, 1.0),
    radius: float = 0.28,
    hide_glossy: bool = False,
) -> bpy.types.Object:
    lgt = bpy.data.lights.new(name, type="POINT")
    lgt.energy = energy
    lgt.color = color
    lgt.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, lgt)
    scene.collection.objects.link(ob)
    ob.location = Vector(pos)
    if hide_glossy:
        _mute_light(ob)
    return ob


def _add_area(
    scene: bpy.types.Scene,
    name: str,
    pos,
    target,
    energy: float,
    color=(1.0, 1.0, 1.0),
    size: float = 2.0,
    size_y: float | None = None,
    hide_glossy: bool = False,
) -> bpy.types.Object:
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
        _mute_light(ob)
    return ob


def _set_daylight_sky(scene: bpy.types.Scene, strength: float = 1.95) -> None:
    """Crisp overcast-cool military starport daylight sky matching Wyvern V6 & Halcyon V6!"""
    world = bpy.data.worlds.get("S6C_DaylightSky") or bpy.data.worlds.new("S6C_DaylightSky")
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
    mr.inputs["From Min"].default_value = -0.14
    mr.inputs["From Max"].default_value = 0.65

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0.25, 0.26, 0.27, 1.0)
    e_hor = cr.elements.new(0.18)
    e_hor.color = (0.76, 0.81, 0.87, 1.0)
    e_mid = cr.elements.new(0.48)
    e_mid.color = (0.48, 0.60, 0.76, 1.0)
    cr.elements[1].position = 0.92
    cr.elements[1].color = (0.26, 0.42, 0.68, 1.0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.0
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.56
    n_mr = nt.nodes.new("ShaderNodeMapRange")
    n_mr.clamp = True
    n_mr.inputs["From Min"].default_value = 0.48
    n_mr.inputs["From Max"].default_value = 0.80
    n_mr.inputs["To Min"].default_value = 0.0
    n_mr.inputs["To Max"].default_value = 0.24

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.inputs[7].default_value = (0.89, 0.91, 0.94, 1.0)

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(tc.outputs["Generated"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], n_mr.inputs["Value"])
    nt.links.new(n_mr.outputs["Result"], mix_c.inputs[0])
    nt.links.new(ramp.outputs["Color"], mix_c.inputs[6])
    nt.links.new(mix_c.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _set_interior_world(scene: bpy.types.Scene, strength: float = 0.25) -> None:
    world = bpy.data.worlds.get("S6C_InteriorWorld") or bpy.data.worlds.new("S6C_InteriorWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.03, 0.04, 0.055, 1.0)
    bg.inputs["Strength"].default_value = strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _make_dead_matte_concrete_material(name: str = "S6C_MatteConcrete", slab_scale: float = 0.14) -> bpy.types.Material:
    """Dead-matte poured concrete starport tarmac (Roughness 0.85-0.95, Coat Weight = 0.0!)."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.20
    for k in ("Coat Weight", "Clearcoat", "Sheen Weight"):
        if bsdf.inputs.get(k) is not None:
            bsdf.inputs[k].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = slab_scale
    brick.inputs["Mortar Size"].default_value = 0.0036
    brick.inputs["Mortar Smooth"].default_value = 0.44
    brick.inputs["Brick Width"].default_value = 1.0
    brick.inputs["Row Height"].default_value = 1.0
    brick.inputs["Color1"].default_value = (0.285, 0.288, 0.284, 1.0)
    brick.inputs["Color2"].default_value = (0.248, 0.250, 0.246, 1.0)
    brick.inputs["Mortar"].default_value = (0.128, 0.130, 0.128, 1.0)
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.11
    n_macro.inputs["Detail"].default_value = 8.0
    n_macro.inputs["Roughness"].default_value = 0.70
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 6.0
    n_fine.inputs["Detail"].default_value = 7.0
    n_fine.inputs["Roughness"].default_value = 0.75
    nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])

    stain_mr = nt.nodes.new("ShaderNodeMapRange")
    stain_mr.clamp = True
    stain_mr.inputs["From Min"].default_value = 0.46
    stain_mr.inputs["From Max"].default_value = 0.78
    stain_mr.inputs["To Min"].default_value = 0.0
    stain_mr.inputs["To Max"].default_value = 0.30
    nt.links.new(n_macro.outputs["Fac"], stain_mr.inputs["Value"])

    mix_st = nt.nodes.new("ShaderNodeMix")
    mix_st.data_type = "RGBA"
    mix_st.inputs[7].default_value = (0.125, 0.126, 0.124, 1.0)
    nt.links.new(stain_mr.outputs["Result"], mix_st.inputs[0])
    nt.links.new(brick.outputs["Color"], mix_st.inputs[6])

    fine_mr = nt.nodes.new("ShaderNodeMapRange")
    fine_mr.clamp = True
    fine_mr.inputs["From Min"].default_value = 0.0
    fine_mr.inputs["From Max"].default_value = 1.0
    fine_mr.inputs["To Min"].default_value = 0.91
    fine_mr.inputs["To Max"].default_value = 1.07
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
    r_mr.inputs["From Max"].default_value = 0.30
    r_mr.inputs["To Min"].default_value = 0.94
    r_mr.inputs["To Max"].default_value = 0.85
    nt.links.new(stain_mr.outputs["Result"], r_mr.inputs["Value"])
    nt.links.new(r_mr.outputs["Result"], bsdf.inputs["Roughness"])

    mix_h = nt.nodes.new("ShaderNodeMix")
    mix_h.data_type = "FLOAT"
    mix_h.inputs[0].default_value = 0.35
    nt.links.new(brick.outputs["Fac"], mix_h.inputs[2])
    nt.links.new(n_fine.outputs["Fac"], mix_h.inputs[3])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.15
    bump.inputs["Distance"].default_value = 0.014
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
    bsdf.inputs["Roughness"].default_value = 0.89
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.18
    for k in ("Coat Weight", "Clearcoat", "Sheen Weight"):
        if bsdf.inputs.get(k) is not None:
            bsdf.inputs[k].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _add_daylight_tarmac(
    scene: bpy.types.Scene,
    z_floor: float,
    pad_rx: float = 24.0,
    pad_ry: float = 22.0,
    slab_scale: float = 0.13,
) -> list[bpy.types.Object]:
    """Dead-matte poured concrete starport tarmac pad w/ weathered steel drainage grates & faded stripes."""
    created: list[bpy.types.Object] = []
    mat_conc = _make_dead_matte_concrete_material(f"S6C_Conc_{int(slab_scale * 100)}", slab_scale=slab_scale)
    mat_line = _make_matte_paint_mat("S6C_TarmacOchre", (0.46, 0.40, 0.22))
    mat_chalk = _make_matte_paint_mat("S6C_TarmacChalk", (0.56, 0.56, 0.54))
    mat_wall = _make_matte_paint_mat("S6C_BlastWall", (0.24, 0.25, 0.26))
    mat_grate = _make_matte_paint_mat("S6C_SteelGrate", (0.14, 0.15, 0.16))

    bpy.ops.mesh.primitive_plane_add(size=720.0, location=(0.0, 0.0, z_floor))
    fl = bpy.context.active_object
    fl.name = "S6C_ConcreteTarmac"
    fl.data.materials.append(mat_conc)
    created.append(fl)

    for y_g in (-pad_ry * 0.36, +pad_ry * 0.36):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, y_g, z_floor + 0.005))
        gr = bpy.context.active_object
        gr.scale = (pad_rx * 1.35, 2.20, 0.01)
        gr.data.materials.append(mat_grate)
        created.append(gr)

    for lx, ly, sx, sy in (
        (0.0, -pad_ry, pad_rx * 2.0, 0.34),
        (0.0, +pad_ry, pad_rx * 2.0, 0.34),
        (-pad_rx, 0.0, 0.34, pad_ry * 2.0),
        (+pad_rx, 0.0, 0.34, pad_ry * 2.0),
    ):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(lx, ly, z_floor + 0.006))
        ln = bpy.context.active_object
        ln.scale = (sx, sy, 0.008)
        ln.data.materials.append(mat_line)
        created.append(ln)

    for cx in (-pad_rx * 0.65, 0.0, +pad_rx * 0.65):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, 0.0, z_floor + 0.006))
        tk = bpy.context.active_object
        tk.scale = (3.4, 0.22, 0.008)
        tk.data.materials.append(mat_chalk)
        created.append(tk)

    # Distant matte concrete perimeter blast wall
    for wx, wy, wsx, wsy in (
        (-160.0, 0.0, 2.4, 340.0),
        (+160.0, 0.0, 2.4, 340.0),
        (0.0, -160.0, 340.0, 2.4),
        (0.0, +160.0, 340.0, 2.4),
    ):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(wx, wy, z_floor + 1.4))
        bw = bpy.context.active_object
        bw.scale = (wsx, wsy, 2.8)
        bw.data.materials.append(mat_wall)
        created.append(bw)

    return created


def _add_orbital_horizon_backdrop(scene: bpy.types.Scene, planet_offset_y: float = 0.0) -> list[bpy.types.Object]:
    """Deep-space sunlit ringed-planet horizon for crisp Cockpit & Bridge POV shots!"""
    created: list[bpy.types.Object] = []
    world = bpy.data.worlds.get("S6C_OrbitalWorld") or bpy.data.worlds.new("S6C_OrbitalWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.55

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

    p_loc = (210.0, planet_offset_y - 12.0, -14.0)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=54.0, location=p_loc)
    pl = bpy.context.active_object
    pl.name = "S6C_OrbitalPlanet"
    pl.data.polygons.foreach_set("use_smooth", [True] * len(pl.data.polygons))
    m_pl = bpy.data.materials.new("S6C_PlanetMat")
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

    mat_r1 = pbr.get_emissive_material("S6C_Ring1", (0.58, 0.68, 0.78), strength=0.95)
    mat_r2 = pbr.get_emissive_material("S6C_Ring2", (0.74, 0.68, 0.56), strength=0.75)
    for r_i, (maj_r, min_r, r_m) in enumerate(((80.0, 2.3, mat_r1), (92.0, 1.6, mat_r2))):
        bpy.ops.mesh.primitive_torus_add(
            major_segments=128, minor_segments=20, major_radius=maj_r, minor_radius=min_r,
            location=p_loc, rotation=(math.radians(68.0), math.radians(-22.0), math.radians(16.0)),
        )
        rg = bpy.context.active_object
        rg.scale = (1.0, 1.0, 0.05)
        rg.name = f"S6C_Ring_{r_i}"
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


# ---------------------------------------------------------------------------
# Clean Editorial Card & 6-Up Master Sheet Compositors (<= 1400x1000)
# ---------------------------------------------------------------------------

def _cover_rgb_u8(arr: np.ndarray, out_w: int, out_h: int) -> np.ndarray:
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
    out = np.zeros((ph, pw * 2 + gap, 3), dtype=np.uint8)
    out[:, :] = (14, 17, 22)
    out[:, 0:pw] = _cover_rgb_u8(left_img, pw, ph)
    out[:, pw + gap:] = _cover_rgb_u8(right_img, pw, ph)
    return out


def _compose_3up_clean(imgs: list[np.ndarray], out_w: int = 1260, out_h: int = 620, gap: int = 6) -> np.ndarray:
    pw = (out_w - gap * 2) // 3
    out = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    out[:, :] = (14, 17, 22)
    x = 0
    for idx, im in enumerate(imgs[:3]):
        w = pw if idx < 2 else (out_w - x)
        out[:, x:x + w] = _cover_rgb_u8(im, w, out_h)
        x += w + gap
    return out


def _compose_2up_sheet(
    title: str,
    right_badge: str,
    left_img: np.ndarray,
    left_lbl: str,
    right_img: np.ndarray,
    right_lbl: str,
    accent_col: tuple[int, int, int] = UI_ACCENT_VARDA,
) -> np.ndarray:
    pw, ph = 678, 512
    pad = 8
    header_h = 48
    out_w = 2 * pw + 3 * pad       # 1380
    out_h = header_h + ph + 2 * pad  # 576
    canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    canvas[:, :] = (14, 17, 22)

    fill_rect(canvas, 0, 0, out_w, header_h, UI_BAR_BG)
    fill_rect(canvas, 0, header_h - 3, out_w, header_h, accent_col)
    draw_text(canvas, title, 14, 15, scale=2, col=UI_TEXT_CHALK)
    draw_text(canvas, right_badge, out_w - len(right_badge) * 12 - 14, 15, scale=2, col=UI_TEXT_SUB)

    for idx, (im, lbl) in enumerate(((left_img, left_lbl), (right_img, right_lbl))):
        panel = _cover_rgb_u8(im, pw, ph)
        fill_rect(panel, 0, ph - 24, pw, ph, (14, 17, 22))
        fill_rect(panel, 0, ph - 24, 4, ph, accent_col)
        draw_text(panel, lbl, 12, ph - 16, scale=1, col=UI_TEXT_CHALK)
        x0 = pad + idx * (pw + pad)
        y0 = header_h + pad
        canvas[y0:y0 + ph, x0:x0 + pw] = panel
    return canvas


def _compose_3up_sheet(
    title: str,
    right_badge: str,
    panels: list[tuple[np.ndarray, str]],
    accent_col: tuple[int, int, int] = UI_ACCENT_AURELIAN,
    out_w: int = 1380,
    out_h: int = 660,
) -> np.ndarray:
    pad = 8
    header_h = 46
    pw = (out_w - pad * 4) // 3
    ph = out_h - header_h - pad * 2
    canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    canvas[:, :] = (14, 17, 22)

    fill_rect(canvas, 0, 0, out_w, header_h, UI_BAR_BG)
    fill_rect(canvas, 0, header_h - 3, out_w, header_h, accent_col)
    draw_text(canvas, title, 14, 14, scale=2, col=UI_TEXT_CHALK)
    draw_text(canvas, right_badge, out_w - len(right_badge) * 12 - 14, 14, scale=2, col=UI_TEXT_SUB)

    y0 = header_h + pad
    for idx, (im, lbl) in enumerate(panels[:3]):
        x0 = pad + idx * (pw + pad)
        panel = _cover_rgb_u8(im, pw, ph)
        fill_rect(panel, 0, ph - 24, pw, ph, (14, 17, 22))
        fill_rect(panel, 0, ph - 24, 4, ph, accent_col)
        draw_text(panel, lbl, 10, ph - 16, scale=1, col=UI_TEXT_CHALK)
        canvas[y0:y0 + ph, x0:x0 + pw] = panel
    return canvas


def _compose_profile_macro_aft_sheet(
    profile_rgb: np.ndarray,
    macro_rgb: np.ndarray,
    aft_rgb: np.ndarray,
    title: str,
    right_badge: str,
    accent_col: tuple[int, int, int] = UI_ACCENT_AURELIAN,
    out_w: int = 1380,
    out_h: int = 920,
) -> np.ndarray:
    pad = 8
    header_h = 44
    cap_h = 24
    top_h = 370
    bot_h = out_h - header_h - top_h - pad * 3 - cap_h * 2
    half_w = (out_w - pad * 3) // 2
    full_w = out_w - pad * 2

    canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    canvas[:, :] = (12, 15, 19)

    fill_rect(canvas, 0, 0, out_w, header_h, UI_BAR_BG)
    fill_rect(canvas, 0, header_h - 3, out_w, header_h, accent_col)
    draw_text(canvas, title, 14, 13, scale=2, col=UI_TEXT_CHALK)
    draw_text(canvas, right_badge, out_w - len(right_badge) * 12 - 14, 13, scale=2, col=UI_TEXT_SUB)

    ty0 = header_h + pad
    canvas[ty0:ty0 + top_h, pad:pad + full_w] = _cover_rgb_u8(profile_rgb, full_w, top_h)
    ly0 = ty0 + top_h
    fill_rect(canvas, pad, ly0, pad + full_w, ly0 + cap_h, UI_BAR_BG)
    fill_rect(canvas, pad, ly0, pad + 5, ly0 + cap_h, accent_col)
    draw_text(canvas, "A. SIDE PROFILE // VAULTED CHALK-BONE SAUCER OVERHANG + TRUSSED SALVAGE KEEL & GRAPPLER ARMS", pad + 14, ly0 + 7, scale=1, col=UI_TEXT_CHALK)

    by0 = ly0 + cap_h + pad
    for idx, (im, lbl) in enumerate((
        (macro_rgb, "B. MACRO 4K PANELING // SPLIT-CARAPACE RECESSED WARREN TRUSS & AMBER RADIATOR POCKET"),
        (aft_rgb,   "C. AFT 3/4 // OUTRIGGER PARABOLIC ION DRIVES + LOWERED HYDRAULIC SALVAGE RAMP"),
    )):
        x0 = pad + idx * (half_w + pad)
        canvas[by0:by0 + bot_h, x0:x0 + half_w] = _cover_rgb_u8(im, half_w, bot_h)
        ly = by0 + bot_h
        fill_rect(canvas, x0, ly, x0 + half_w, ly + cap_h, UI_BAR_BG)
        fill_rect(canvas, x0, ly, x0 + 5, ly + cap_h, accent_col)
        draw_text(canvas, lbl, x0 + 12, ly + 7, scale=1, col=UI_TEXT_CHALK)
    return canvas


def _compose_borderless_trio(top_rgb: np.ndarray, bl_rgb: np.ndarray, br_rgb: np.ndarray, out_w: int = 1280, out_h: int = 840) -> np.ndarray:
    pad = 4
    top_h = 370
    bot_h = out_h - top_h - pad
    pw = (out_w - pad) // 2
    canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    canvas[:, :] = (14, 17, 22)
    canvas[:top_h, :] = _cover_rgb_u8(top_rgb, out_w, top_h)
    canvas[top_h + pad:, :pw] = _cover_rgb_u8(bl_rgb, pw, bot_h)
    canvas[top_h + pad:, pw + pad:pw + pad + pw] = _cover_rgb_u8(br_rgb, pw, bot_h)
    return canvas


def build_master_sheet_6up(
    tiles: list[tuple[str, np.ndarray]],
    kes_rep: dict[str, Any],
    sov_rep: dict[str, Any],
) -> np.ndarray:
    tw, th = 456, 304
    pad = 8
    header_h = 54
    out_w = 3 * tw + 4 * pad       # 1400
    out_h = header_h + 2 * th + 3 * pad  # 686
    sheet = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    sheet[:, :] = (12, 15, 20)

    fill_rect(sheet, 0, 0, out_w, header_h, UI_BAR_BG)
    fill_rect(sheet, 0, header_h - 3, out_w, header_h, UI_ACCENT_VARDA)
    draw_text(sheet, "TRACK S6C // KESTREL V6 & SOVEREIGN V6 POLARIS 4K + RECESSED 3D GREEBLES", 14, 10, scale=2, col=UI_TEXT_CHALK)
    sub = (
        f"KES {kes_rep['triangles'] // 1000}K TRIS ({kes_rep['sc_ext_greeble_instances']} SC_EXT | POV {kes_rep['cockpit_sightline_audit']['clear_pct']} PCT)  |  "
        f"SOV {sov_rep['triangles'] // 1000}K TRIS ({sov_rep['sc_ext_greeble_instances']} SC_EXT | POV {sov_rep['bridge_sightline_audit']['clear_pct']} PCT)  |  COAT=0.0 PASS"
    )
    draw_text(sheet, sub, 14, 35, scale=1, col=UI_TEXT_SUB)

    for idx, (label, im) in enumerate(tiles[:6]):
        r, c = divmod(idx, 3)
        img_h = th - 24
        tile = np.zeros((th, tw, 3), dtype=np.uint8)
        tile[:, :] = (14, 17, 22)
        tile[0:img_h, :] = _cover_rgb_u8(im, tw, img_h)
        fill_rect(tile, 0, img_h, tw, th, UI_BAR_BG)
        fill_rect(tile, 0, img_h, 4, th, UI_ACCENT_VARDA if r == 0 else UI_ACCENT_AURELIAN)
        draw_text(tile, label, 10, th - 16, scale=1, col=UI_TEXT_CHALK)
        x0 = pad + c * (tw + pad)
        y0 = header_h + pad + r * (th + pad)
        sheet[y0:y0 + th, x0:x0 + tw] = tile
    return sheet


# ---------------------------------------------------------------------------
# KESTREL V6 GALLERY (3 Required Shots -> 6-up tiles)
# ---------------------------------------------------------------------------

def _add_kestrel_interior_lights(scene: bpy.types.Scene) -> None:
    _add_point(scene, "K6_PilotHUD",  (+10.85, PORT_BOOM_Y, +1.18), 32.0, (0.20, 0.92, 0.58), 0.18, hide_glossy=True)
    _add_point(scene, "K6_PilotFill", (+10.05, PORT_BOOM_Y + 0.35, +1.68), 64.0, (0.90, 0.95, 1.0), 0.28, hide_glossy=True)
    _add_point(scene, "K6_WSOGlow",   (+8.15,  PORT_BOOM_Y, +1.36), 44.0, (0.24, 0.80, 0.96), 0.22, hide_glossy=True)
    _add_point(scene, "K6_WSOFill",   (+7.10,  PORT_BOOM_Y + 0.32, +1.85), 76.0, (0.92, 0.96, 1.0), 0.30, hide_glossy=True)

    for lx in (-2.0, 0.0, +2.0):
        _add_area(scene, f"K6_SpineTop_{lx:+.0f}", (lx, 0.0, 2.28), (lx, 0.0, 0.0), 95.0, (0.86, 0.94, 1.0), 1.4, 0.55, hide_glossy=True)
    _add_area(scene, "K6_RackWash", (0.0, +0.35, 1.72), (0.0, -1.35, 0.92), 165.0, (0.94, 0.97, 1.0), 2.6, 0.85, hide_glossy=True)
    _add_point(scene, "K6_Jumpseat",   (0.0, +0.85, 1.56), 115.0, (0.86, 0.94, 1.0), 0.32, hide_glossy=True)
    _add_point(scene, "K6_EngMan",     (-4.95, 0.0, 1.38), 260.0, (0.18, 0.68, 1.0), 0.45, hide_glossy=True)
    _add_point(scene, "K6_PowerWarm",  (-1.00, -0.82, 0.56), 55.0, (0.96, 0.74, 0.34), 0.28, hide_glossy=True)
    _add_point(scene, "K6_TrenchGlow", (0.0, 0.0, -0.05), 38.0, (0.20, 0.84, 1.0), 0.24, hide_glossy=True)


def render_kestrel_v6_gallery(
    scene: bpy.types.Scene,
    report: dict[str, Any],
    tmp_png: str,
    samples: int = 96,
) -> dict[str, np.ndarray]:
    os.makedirs(KESTREL_V6_OUT_DIR, exist_ok=True)
    imgs: dict[str, np.ndarray] = {}
    tarmac = _add_daylight_tarmac(scene, z_floor=KES_GROUND_Z, pad_rx=22.0, pad_ry=20.0, slab_scale=0.14)

    try:
        # 1. KESTREL V6 HERO 3/4 EXTERIOR (Daylight Concrete Tarmac!)
        print("[render_s6c] Kestrel V6 [1/5]: Daylight Concrete Tarmac Hero 3/4 Exterior...", flush=True)
        _cleanup_lights_and_cams(scene)
        _configure_cycles_agx(scene, 1360, 780, samples=max(96, samples), exposure=0.18)
        _set_daylight_sky(scene, strength=1.85)
        _add_sun(scene, "KesHeroSun", azimuth_deg=+84.0, elevation_deg=22.0, energy=6.2, color=(1.0, 0.96, 0.90), angle_deg=0.80)
        _add_kestrel_interior_lights(scene)
        _add_camera(scene, (+32.0, +21.5, +8.4), (+0.5, -2.2, +1.15), lens=34.0)
        imgs["kes_hero"] = _render_u8(scene, tmp_png)

        # 2A. KESTREL V6 MACRO RECESSED GREEBLES CLOSE-UP (Carved Spine & Port Boom Trenches + 4K Paneling!)
        print("[render_s6c] Kestrel V6 [2/5]: Macro Close-Up Recessed Dorsal Trenches & 4K Paneling...", flush=True)
        _cleanup_lights_and_cams(scene)
        _configure_cycles_agx(scene, 780, 540, samples=max(104, samples), exposure=0.22)
        _set_daylight_sky(scene, strength=1.75)
        _add_sun(scene, "KesMacroSun", azimuth_deg=+122.0, elevation_deg=20.0, energy=6.4, color=(1.0, 0.96, 0.90), angle_deg=0.72)
        # Tight oblique macro framing carved Central Spine Warren truss/pipe/cooling trenches + Port Boom recessed truss!
        _add_camera(scene, (+5.4, +9.4, +6.6), (-2.6, +1.4, +2.75), lens=38.0)
        imgs["kes_macro"] = _render_u8(scene, tmp_png)

        # 2B. KESTREL V6 AFT 3/4 STAGGERED 2D VECTOR NOZZLES, BLAST TROUGH & GULL WINGS
        print("[render_s6c] Kestrel V6 [3/5]: Aft 3/4 Staggered 2D Nozzles & Crescent Gull Wings...", flush=True)
        _cleanup_lights_and_cams(scene)
        _configure_cycles_agx(scene, 780, 540, samples=samples, exposure=0.18)
        _set_daylight_sky(scene, strength=1.85)
        _add_sun(scene, "KesAftSun", azimuth_deg=-102.0, elevation_deg=22.0, energy=6.2, color=(1.0, 0.96, 0.90), angle_deg=0.80)
        _add_point(scene, "NozPort", (-15.35, +2.85, +0.86), 880.0, (0.18, 0.66, 1.0), 0.42)
        _add_point(scene, "NozStbd", (-13.55, -3.45, +0.96), 880.0, (0.18, 0.66, 1.0), 0.42)
        _add_kestrel_interior_lights(scene)
        _add_camera(scene, (-31.5, -19.5, +6.8), (-2.0, -1.8, +1.25), lens=31.0)
        imgs["kes_aft"] = _render_u8(scene, tmp_png)

        imgs["kes_2_clean"] = _compose_2up_clean(imgs["kes_macro"], imgs["kes_aft"], pw=447, ph=536, gap=6)
        imgs["kes_2_sheet"] = _compose_2up_sheet(
            "KESTREL V6 // RECESSED 3D TRENCHES + 4K HAVE-GLASS + STAGGERED 2D DRIVES",
            f"{report['sc_ext_greeble_instances']} SC_EXT GLBS | COAT=0.0",
            imgs["kes_macro"], "MACRO // CARVED SPINE + BOOM WARREN TRUSS, PIPE & COOLING SLIT TRENCHES",
            imgs["kes_aft"],   "AFT 3/4 // STAGGERED 2D VECTOR NOZZLES, BLAST TROUGH & 2.2:1 GULL WINGS",
            accent_col=UI_ACCENT_VARDA,
        )

        # 3A. KESTREL V6 WALKABLE VARDA STEALTH OPS CABIN
        print("[render_s6c] Kestrel V6 [4/5]: Walkable Varda Stealth Ops Cabin...", flush=True)
        _cleanup_lights_and_cams(scene)
        _configure_cycles_agx(scene, 740, 560, samples=max(104, samples), exposure=0.48)
        _set_interior_world(scene, strength=0.25)
        _add_kestrel_interior_lights(scene)
        _add_area(scene, "K6_CabinFill", (+2.20, +0.15, +1.85), (-2.0, -0.35, +1.0), 85.0, (0.88, 0.95, 1.0), 1.4, 0.9, hide_glossy=True)
        _add_camera(scene, (+2.38, +0.26, +1.36), (-4.60, -0.18, +1.10), lens=20.0)
        imgs["kes_int"] = _render_u8(scene, tmp_png)
    finally:
        _cleanup_props(tarmac)

    # 3B. KESTREL V6 DEDICATED UNOBSTRUCTED TANDEM PILOT-EYE COCKPIT POV (Orbital Ringed Planet Horizon!)
    print("[render_s6c] Kestrel V6 [5/5]: Unobstructed Tandem Pilot-Eye Cockpit POV...", flush=True)
    _cleanup_lights_and_cams(scene)
    orb_props = _add_orbital_horizon_backdrop(scene, planet_offset_y=PORT_BOOM_Y)
    try:
        _configure_cycles_agx(scene, 740, 560, samples=max(104, samples), exposure=0.42)
        _add_area(scene, "K6_CkMap", (+10.35, PORT_BOOM_Y + 0.16, +1.76), (+11.15, PORT_BOOM_Y, +0.86), 44.0, (0.94, 0.96, 1.0), 0.52, hide_glossy=True)
        _add_point(scene, "K6_CkMfd", (+10.95, PORT_BOOM_Y, +0.96), 28.0, (0.18, 0.88, 0.72), 0.20, hide_glossy=True)
        _add_point(scene, "K6_CkFill", (+9.85, PORT_BOOM_Y - 0.35, +1.32), 34.0, (0.88, 0.92, 0.98), 0.28, hide_glossy=True)
        # Exact Pilot-Eye BVH Audit Camera (+10.12, +3.80, +1.42) looking straight over glowing emerald HUD!
        _add_camera(scene, (+10.12, PORT_BOOM_Y, +1.42), (+18.50, PORT_BOOM_Y, +1.14), lens=17.0, clip_start=0.04, clip_end=1000.0)
        imgs["kes_pov"] = _render_u8(scene, tmp_png)
    finally:
        _cleanup_props(orb_props)

    sa = report["cockpit_sightline_audit"]
    imgs["kes_3_clean"] = _compose_2up_clean(imgs["kes_int"], imgs["kes_pov"], pw=447, ph=536, gap=6)
    imgs["kes_3_sheet"] = _compose_2up_sheet(
        "KESTREL V6 // WALKABLE VARDA STEALTH CABIN + UNOBSTRUCTED PILOT POV",
        f"BVH SIGHTLINE {sa['clear_pct']} PCT CLEAR",
        imgs["kes_int"], "WALKABLE STEALTH OPS CABIN // 6X S1 RACK + CONDUIT SPINE + S2 DRIVE",
        imgs["kes_pov"], f"TANDEM PILOT-EYE POV // FRAMELESS CANOPY ({sa['clear_rays']}/{sa['total_rays']} RAYS CLEAR)",
        accent_col=UI_ACCENT_VARDA,
    )

    return imgs


# ---------------------------------------------------------------------------
# SOVEREIGN V6 GALLERY (3 Required Shots -> 6-up tiles)
# ---------------------------------------------------------------------------

def _add_sovereign_interior_lights(scene: bpy.types.Scene) -> None:
    _add_area(scene, "S6_BridgeKey1", (+14.6, BRIDGE_CY - 1.2, UPPER_DECK_Z + 2.95),
              (+17.2, BRIDGE_CY + 0.3, UPPER_DECK_Z + 1.0), 420.0, (1.0, 0.91, 0.78), 2.8, 1.8, hide_glossy=True)
    _add_area(scene, "S6_BridgeKey2", (+18.6, BRIDGE_CY, UPPER_DECK_Z + 2.88),
              (+19.6, BRIDGE_CY, UPPER_DECK_Z + 1.0), 300.0, (0.94, 0.97, 1.0), 2.6, 1.4, hide_glossy=True)
    _add_point(scene, "S6_HoloCyan",  (+16.85, BRIDGE_CY, UPPER_DECK_Z + 1.48), 220.0, (0.14, 0.84, 1.0), 0.45, hide_glossy=True)
    _add_point(scene, "S6_HoloGold",  (+16.85, BRIDGE_CY, UPPER_DECK_Z + 1.32), 95.0,  (1.0, 0.68, 0.22), 0.25, hide_glossy=True)
    _add_point(scene, "S6_ThroneRim", (+13.40, BRIDGE_CY - 1.9, UPPER_DECK_Z + 2.15), 220.0, (1.0, 0.90, 0.76), 0.40, hide_glossy=True)

    for lx in (+0.0, +4.0, +8.0):
        _add_area(scene, f"S6_CorrTop_{lx:+.0f}", (lx, 0.0, UPPER_DECK_Z + 2.96),
                  (lx, 0.0, UPPER_DECK_Z), 260.0, (1.0, 0.92, 0.80), 2.4, 1.1, hide_glossy=True)
    _add_area(scene, "S6_MessWarm",  (+4.0, +2.75, UPPER_DECK_Z + 2.82), (+4.0, +2.90, UPPER_DECK_Z + 0.8), 360.0, (1.0, 0.90, 0.74), 2.6, 1.4, hide_glossy=True)
    _add_area(scene, "S6_ReadyWarm", (+4.0, -2.75, UPPER_DECK_Z + 2.82), (+4.0, -2.90, UPPER_DECK_Z + 0.8), 280.0, (1.0, 0.90, 0.76), 2.4, 1.3, hide_glossy=True)
    _add_point(scene, "S6_CorrGrate", (+3.2, 0.0, UPPER_DECK_Z - 0.06), 55.0, (0.98, 0.66, 0.24), 0.30, hide_glossy=True)
    _add_point(scene, "S6_LifeSupp",  (+0.45, -1.55, UPPER_DECK_Z + 1.45), 120.0, (0.24, 0.92, 0.62), 0.36, hide_glossy=True)

    _add_area(scene, "S6_ReactTop1", (-6.2, -0.4, +5.95), (-8.5, +0.2, +1.5), 1450.0, (0.94, 0.96, 1.0), 4.6, 3.2, hide_glossy=True)
    _add_area(scene, "S6_ReactTop2", (-11.2, +0.2, +5.95), (-10.6, +0.3, +2.2), 1150.0, (1.0, 0.92, 0.80), 4.2, 3.0, hide_glossy=True)
    _add_area(scene, "S6_PortBays",  (-7.8, +1.0, +4.20), (-8.0, +4.2, +1.4), 760.0, (1.0, 0.93, 0.82), 4.0, 2.0, hide_glossy=True)
    _add_point(scene, "S6_ReactLo",  (-9.4, +0.35, +1.95), 520.0, (1.0, 0.58, 0.16), 0.65, hide_glossy=True)
    _add_point(scene, "S6_ReactHi",  (-9.4, +0.35, +4.45), 480.0, (1.0, 0.60, 0.18), 0.65, hide_glossy=True)
    _add_point(scene, "S6_JumpCore", (-10.2, -2.55, +2.15), 340.0, (0.36, 0.54, 1.0), 0.52, hide_glossy=True)
    _add_point(scene, "S6_Shield",   (-5.2, +3.35, +1.45), 160.0, (0.14, 0.84, 1.0), 0.38, hide_glossy=True)
    _add_point(scene, "S6_RampWarm", (-14.2, 0.0, +2.25), 460.0, (1.0, 0.90, 0.74), 0.60, hide_glossy=True)


def render_sovereign_v6_gallery(
    scene: bpy.types.Scene,
    report: dict[str, Any],
    tmp_png: str,
    samples: int = 96,
) -> dict[str, np.ndarray]:
    os.makedirs(SOVEREIGN_V6_OUT_DIR, exist_ok=True)
    imgs: dict[str, np.ndarray] = {}
    tarmac = _add_daylight_tarmac(scene, z_floor=SOV_GROUND_Z, pad_rx=32.0, pad_ry=24.0, slab_scale=0.10)

    try:
        # 1. SOVEREIGN V6 HERO 3/4 EXTERIOR (Daylight Concrete Tarmac!)
        print("[render_s6c] Sovereign V6 [1/7]: Daylight Concrete Tarmac Hero 3/4 Exterior...", flush=True)
        _cleanup_lights_and_cams(scene)
        _configure_cycles_agx(scene, 1360, 780, samples=max(96, samples), exposure=0.14)
        _set_daylight_sky(scene, strength=1.85)
        _add_sun(scene, "SovHeroSun", azimuth_deg=-22.0, elevation_deg=23.0, energy=6.0, color=(1.0, 0.96, 0.90), angle_deg=0.80)
        _add_sovereign_interior_lights(scene)
        _add_camera(scene, (+44.0, -33.0, +10.8), (+1.0, -1.2, +2.60), lens=34.5)
        imgs["sov_hero"] = _render_u8(scene, tmp_png)

        # 2A. SOVEREIGN V6 PURE SIDE PROFILE
        print("[render_s6c] Sovereign V6 [2/7]: Full-Length Daylight Side Profile...", flush=True)
        _cleanup_lights_and_cams(scene)
        _configure_cycles_agx(scene, 1360, 400, samples=samples, exposure=0.14)
        _set_daylight_sky(scene, strength=1.85)
        _add_sun(scene, "SovProfSun", azimuth_deg=-44.0, elevation_deg=23.0, energy=5.8, color=(1.0, 0.96, 0.90), angle_deg=0.85)
        _add_sovereign_interior_lights(scene)
        _add_camera(scene, (0.0, -98.0, +3.0), (0.0, 0.0, +2.85), lens=53.0)
        imgs["sov_profile"] = _render_u8(scene, tmp_png)

        # 2B. SOVEREIGN V6 MACRO RECESSED GREEBLES CLOSE-UP (Split-Carapace Curved Saucer Truss + Spine!)
        print("[render_s6c] Sovereign V6 [3/7]: Macro Close-Up Split-Carapace Recessed Cutouts & 4K Paneling...", flush=True)
        _cleanup_lights_and_cams(scene)
        _configure_cycles_agx(scene, 740, 500, samples=max(104, samples), exposure=0.16)
        _set_daylight_sky(scene, strength=1.75)
        _add_sun(scene, "SovMacroSun", azimuth_deg=-52.0, elevation_deg=20.0, energy=6.2, color=(1.0, 0.96, 0.90), angle_deg=0.72)
        # Tight oblique macro over Starboard vaulted saucer highlighting Bay #3 recessed Warren truss pocket,
        # Bay #2 glowing warm-amber cooling slit cutout, central recessed spine pipe trench & 4K ceramic seams!
        _add_camera(scene, (+10.5, -18.5, +15.8), (-4.2, -5.8, +7.6), lens=42.0)
        imgs["sov_macro"] = _render_u8(scene, tmp_png)

        # 2C. SOVEREIGN V6 AFT 3/4 PARABOLIC OUTRIGGER NACELLES & LOWERED SALVAGE RAMP
        print("[render_s6c] Sovereign V6 [4/7]: Aft 3/4 Parabolic Outrigger Drives & Salvage Ramp...", flush=True)
        _cleanup_lights_and_cams(scene)
        _configure_cycles_agx(scene, 740, 500, samples=samples, exposure=0.14)
        _set_daylight_sky(scene, strength=1.85)
        _add_sun(scene, "SovAftSun", azimuth_deg=-118.0, elevation_deg=23.0, energy=5.8, color=(1.0, 0.96, 0.90), angle_deg=0.85)
        for ey in (-11.65, +11.65):
            _add_point(scene, f"SovIon_{ey:+.0f}", (-24.4, ey, +5.20), 2400.0, (0.20, 0.66, 1.0), 1.2)
        _add_sovereign_interior_lights(scene)
        _add_camera(scene, (-50.0, -31.5, +8.8), (-3.5, 0.0, +3.00), lens=32.5)
        imgs["sov_aft"] = _render_u8(scene, tmp_png)

        imgs["sov_2_clean"] = _compose_borderless_trio(imgs["sov_profile"], imgs["sov_macro"], imgs["sov_aft"])
        imgs["sov_2_sheet"] = _compose_profile_macro_aft_sheet(
            imgs["sov_profile"],
            imgs["sov_macro"],
            imgs["sov_aft"],
            "SOVEREIGN V6 // PROFILE, SPLIT-CARAPACE RECESSED MACRO & OUTRIGGER DRIVES",
            f"{report['length']:.1f}M L | {report['sc_ext_greeble_instances']} SC_EXT | COAT=0.0",
            accent_col=UI_ACCENT_AURELIAN,
        )

        # 3B. SOVEREIGN V6 NAVAL CORRIDOR & OFFICERS' MESS LOUNGE
        print("[render_s6c] Sovereign V6 [5/7]: Main Naval Corridor & Officers' Mess Lounge...", flush=True)
        _cleanup_lights_and_cams(scene)
        _configure_cycles_agx(scene, 640, 620, samples=samples, exposure=0.44)
        _set_interior_world(scene, strength=0.28)
        _add_sovereign_interior_lights(scene)
        _add_camera(scene, (-1.15, -0.82, UPPER_DECK_Z + 1.58), (+6.20, +0.92, UPPER_DECK_Z + 1.36), lens=18.5)
        imgs["sov_mess"] = _render_u8(scene, tmp_png)

        # 3C. SOVEREIGN V6 2-STORY PARABOLIC REACTOR CATHEDRAL & ENGINEERING BAY
        print("[render_s6c] Sovereign V6 [6/7]: 2-Story Parabolic Reactor Cathedral...", flush=True)
        _cleanup_lights_and_cams(scene)
        _configure_cycles_agx(scene, 640, 620, samples=samples, exposure=0.44)
        _set_interior_world(scene, strength=0.24)
        _add_sovereign_interior_lights(scene)
        _add_area(scene, "S6_EngFill", (-3.8, +0.8, +3.6), (-10.2, -0.4, +1.8), 520.0, (0.94, 0.96, 1.0), 2.8, 1.8, hide_glossy=True)
        _add_camera(scene, (-3.80, +0.90, +2.25), (-10.8, -0.75, +2.38), lens=17.0)
        imgs["sov_eng"] = _render_u8(scene, tmp_png)
    finally:
        _cleanup_props(tarmac)

    # 3A. SOVEREIGN V6 DEDICATED UNOBSTRUCTED OFFSET STARBOARD BRIDGE POV (Orbital Ringed Planet Horizon!)
    print("[render_s6c] Sovereign V6 [7/7]: Unobstructed Offset Starboard Bridge POV...", flush=True)
    _cleanup_lights_and_cams(scene)
    orb_props = _add_orbital_horizon_backdrop(scene, planet_offset_y=BRIDGE_CY)
    try:
        _configure_cycles_agx(scene, 720, 620, samples=max(104, samples), exposure=0.36)
        _add_sovereign_interior_lights(scene)
        # Eye-level Command Bridge POV right behind the Helm Wrap framing the sweeping panoramic window arc,
        # 4 helm MFDs, flanking CIC consoles & ringed gas giant orbital horizon!
        _add_camera(scene, (+17.85, BRIDGE_CY, UPPER_DECK_Z + 1.66), (+27.5, BRIDGE_CY, UPPER_DECK_Z + 1.32), lens=15.8, clip_start=0.04, clip_end=1000.0)
        imgs["sov_bridge_pov"] = _render_u8(scene, tmp_png)
    finally:
        _cleanup_props(orb_props)

    sa = report["bridge_sightline_audit"]
    imgs["sov_3_clean"] = _compose_3up_clean([imgs["sov_bridge_pov"], imgs["sov_mess"], imgs["sov_eng"]])
    imgs["sov_3_sheet"] = _compose_3up_sheet(
        "SOVEREIGN V6 // UNOBSTRUCTED OFFSET BRIDGE POV, OFFICERS' MESS & REACTOR BAY",
        f"BRIDGE BVH {sa['clear_pct']} PCT CLEAR",
        [
            (imgs["sov_bridge_pov"], f"A. OFFSET BRIDGE POV // {sa['clear_rays']}/{sa['total_rays']} RAYS CLEAR"),
            (imgs["sov_mess"],       "B. NAVAL CORRIDOR + OFFICERS' MESS LOUNGE"),
            (imgs["sov_eng"],        "C. 2-STORY PARABOLIC REACTOR CATHEDRAL"),
        ],
        accent_col=UI_ACCENT_AURELIAN,
    )

    return imgs


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Track S6C Kestrel V6 & Sovereign V6 Builder & Renderer")
    ap.add_argument("--only", choices=("kestrel", "sovereign"), default=None)
    ap.add_argument("--samples", type=int, default=96)
    return ap.parse_args(argv)


def main() -> int:
    t0 = time.time()
    args = _parse_args()
    os.makedirs(SHIPS_V6_ROOT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    kes_imgs: dict[str, np.ndarray] | None = None
    sov_imgs: dict[str, np.ndarray] | None = None
    kes_rep: dict[str, Any] | None = None
    sov_rep: dict[str, Any] | None = None

    with tempfile.TemporaryDirectory(prefix="s6c_renders_") as td:
        tmp_png = os.path.join(td, "frame.png")

        if args.only in (None, "kestrel"):
            print("[render_s6c] === PHASE 1: KESTREL V6 (VARDA AEROSPACE) ===", flush=True)
            _clear_all_objects(scene)
            _k_objs, kes_rep = build_kestrel_v6_scene(scene, export_glb=True)
            kes_imgs = render_kestrel_v6_gallery(scene, kes_rep, tmp_png, samples=args.samples)

            p1 = os.path.join(KESTREL_V6_OUT_DIR, "kestrel_v6_1_hero_3q_exterior.jpg")
            p2 = os.path.join(KESTREL_V6_OUT_DIR, "kestrel_v6_2_macro_recessed_greebles_and_aft.jpg")
            p3 = os.path.join(KESTREL_V6_OUT_DIR, "kestrel_v6_3_interior_and_cockpit_pov.jpg")
            s1 = save_jpeg_under_limit(p1, kes_imgs["kes_hero"], max_bytes=440_000)
            s2 = save_jpeg_under_limit(p2, kes_imgs["kes_2_sheet"], max_bytes=440_000)
            s3 = save_jpeg_under_limit(p3, kes_imgs["kes_3_sheet"], max_bytes=440_000)
            print(f"[render_s6c] Kestrel V6 renders saved: hero={s1 // 1024}KB macro+aft={s2 // 1024}KB int+pov={s3 // 1024}KB", flush=True)

        if args.only in (None, "sovereign"):
            print("[render_s6c] === PHASE 2: SOVEREIGN V6 (AURELIAN WORKS) ===", flush=True)
            _clear_all_objects(scene)
            _s_objs, sov_rep = build_sovereign_v6_scene(scene, export_glb=True)
            sov_imgs = render_sovereign_v6_gallery(scene, sov_rep, tmp_png, samples=args.samples)

            p4 = os.path.join(SOVEREIGN_V6_OUT_DIR, "sovereign_v6_1_hero_3q_exterior.jpg")
            p5 = os.path.join(SOVEREIGN_V6_OUT_DIR, "sovereign_v6_2_macro_recessed_greebles_and_profile.jpg")
            p6 = os.path.join(SOVEREIGN_V6_OUT_DIR, "sovereign_v6_3_interior_and_bridge_pov.jpg")
            s4 = save_jpeg_under_limit(p4, sov_imgs["sov_hero"], max_bytes=440_000)
            s5 = save_jpeg_under_limit(p5, sov_imgs["sov_2_sheet"], max_bytes=440_000)
            s6 = save_jpeg_under_limit(p6, sov_imgs["sov_3_sheet"], max_bytes=440_000)
            print(f"[render_s6c] Sovereign V6 renders saved: hero={s4 // 1024}KB macro+prof={s5 // 1024}KB int+pov={s6 // 1024}KB", flush=True)

        # Assemble 6-up Master Showcase Sheet whenever both reports & renders exist!
        if args.only is None and kes_imgs is not None and sov_imgs is not None and kes_rep is not None and sov_rep is not None:
            sheet = build_master_sheet_6up(
                [
                    ("1. KESTREL V6 // HAVE-GLASS 4K HERO", kes_imgs["kes_hero"]),
                    ("2. KESTREL V6 // RECESSED TRENCHES + 2D NOZZLES", kes_imgs["kes_2_clean"]),
                    ("3. KESTREL V6 // STEALTH CABIN + PILOT POV", kes_imgs["kes_3_clean"]),
                    ("4. SOVEREIGN V6 // CHALK SAUCER + SALVAGE KEEL", sov_imgs["sov_hero"]),
                    ("5. SOVEREIGN V6 // PROFILE + SPLIT-CARAPACE MACRO", sov_imgs["sov_2_clean"]),
                    ("6. SOVEREIGN V6 // BRIDGE POV, MESS + REACTOR", sov_imgs["sov_3_clean"]),
                ],
                kes_rep,
                sov_rep,
            )
            sheet_path = os.path.join(SHIPS_V6_ROOT, "ships_s6c_master_sheet_6up.jpg")
            sz_m = save_jpeg_under_limit(sheet_path, sheet, max_bytes=440_000)
            print(f"[render_s6c] 6-up Master Sheet saved ({sz_m // 1024} KB) -> {sheet_path}", flush=True)

    print(f"[render_s6c] COMPLETE in {time.time() - t0:.1f}s!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
