#!/usr/bin/env python3
"""Track S6B Master Build, Export & Photorealistic Cycles OptiX Showcase Renderer (`Halcyon V6` + `Bastion V6`).

Usage (run on LIVE AWS NVIDIA L4 GPU via Tools/cloud_gpu.py):
    python3 Tools/cloud_gpu.py blender Tools/blender/ships/render_ships_s6b_v6.py \
      --sync-in SourceAssets/generated/ship_textures \
      --sync-in SourceAssets/generated/ship_kits/exterior_paneling_kit \
      --sync-out SourceAssets/generated/ships_v6

Optional CLI flags after `--`:
    --only halcyon|bastion   (build & render a single ship during fast visual iteration)
    --samples 96             (override Cycles sample count)

Produces strictly inside SourceAssets/generated/ships_v6/:
  - halcyon_v6/halcyon_v6.glb + halcyon_v6_report.json
  - halcyon_v6/halcyon_v6_1_hero_3q_exterior.jpg
  - halcyon_v6/halcyon_v6_2_profile_macro_and_aft_drives.jpg
  - halcyon_v6/halcyon_v6_3_cockpit_pov_and_engine_room.jpg
  - bastion_v6/bastion_v6.glb + bastion_v6_report.json
  - bastion_v6/bastion_v6_1_hero_3q_capital_carrier.jpg
  - bastion_v6/bastion_v6_2_macro_hull_and_aft_drives.jpg
  - bastion_v6/bastion_v6_3_bridge_pov_and_reactor.jpg
  - ships_s6b_master_sheet_6up.jpg

All JPEGs are strictly <= 1400x1000 and < 450 KB!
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
from ship_kits.preview_tessel_yards_kit import (  # noqa: E402
    add_area_light,
    add_camera,
    add_point_light,
    clear_objects,
    render_to_u8,
)
from ships.build_bastion_v6 import (  # noqa: E402
    BASTION_V6_OUT_DIR,
    BASTION_V6_REPORT_PATH,
    build_bastion_v6_scene,
)
from ships.build_halcyon_v6 import (  # noqa: E402
    HALCYON_V6_OUT_DIR,
    HALCYON_V6_REPORT_PATH,
    build_halcyon_v6_scene,
)

SHIPS_V6_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v6")


# ---------------------------------------------------------------------------
# Cycles OptiX Configuration & Photorealistic Atmospheric / Tarmac Worlds
# ---------------------------------------------------------------------------
def configure_v6_cycles(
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


def set_daylight_tarmac_world(
    scene: bpy.types.Scene,
    horizon=(0.76, 0.81, 0.87),
    mid_sky=(0.48, 0.60, 0.74),
    zenith=(0.26, 0.39, 0.58),
    ground=(0.30, 0.31, 0.31),
    strength: float = 2.40,
) -> None:
    """Crisp overcast-cool military starport daylight sky (Edwards AFB / Andor / Star Citizen Hurston!)."""
    world = bpy.data.worlds.get("S6BDaylightWorld") or bpy.data.worlds.new("S6BDaylightWorld")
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
    mr.inputs["From Min"].default_value = -0.06
    mr.inputs["From Max"].default_value = 0.62

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (*ground, 1.0)
    e1 = cr.elements.new(0.11)
    e1.color = (*horizon, 1.0)
    e2 = cr.elements.new(0.44)
    e2.color = (*mid_sky, 1.0)
    cr.elements[1].position = 0.90
    cr.elements[1].color = (*zenith, 1.0)

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def set_polaris_atmospheric_warship_world(
    scene: bpy.types.Scene,
    strength: float = 1.85,
) -> None:
    """Crisp RSI Polaris-grade high-altitude atmospheric sky dome with luminous horizon haze
    and soft high-altitude stratus clouds (clean atmospheric depth, zero water-ripple look!)."""
    world = bpy.data.worlds.get("S6BPolarisAtmoWorld") or bpy.data.worlds.new("S6BPolarisAtmoWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Very broad, soft atmospheric cloud mist (gentle low-frequency stratus, never wavy water!)
    mp_c = nt.nodes.new("ShaderNodeMapping")
    mp_c.inputs["Scale"].default_value = (0.65, 0.65, 1.80)
    nt.links.new(tc.outputs["Generated"], mp_c.inputs["Vector"])

    noise_big = nt.nodes.new("ShaderNodeTexNoise")
    noise_big.inputs["Scale"].default_value = 1.55
    noise_big.inputs["Detail"].default_value = 5.0
    noise_big.inputs["Roughness"].default_value = 0.52
    noise_big.inputs["Distortion"].default_value = 0.12
    nt.links.new(mp_c.outputs["Vector"], noise_big.inputs["Vector"])

    # Map world direction Z in [-0.30..+0.48] so downward-angled carrier views clearly see
    # luminous silver-mist horizon break + crisp atmospheric sky gradient!
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = -0.32
    mr.inputs["From Max"].default_value = 0.48
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

    sky_ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = sky_ramp.color_ramp
    cr.elements[0].position = 0.00
    cr.elements[0].color = (0.145, 0.180, 0.230, 1.0)  # Soft lower cloud deck shadow
    e1 = cr.elements.new(0.28)
    e1.color = (0.285, 0.340, 0.415, 1.0)              # Sunlit upper cloud bank mist
    e2 = cr.elements.new(0.46)
    e2.color = (0.540, 0.600, 0.675, 1.0)              # Bright luminous silver-blue horizon haze
    e3 = cr.elements.new(0.70)
    e3.color = (0.165, 0.225, 0.315, 1.0)              # Crisp high-altitude steel-blue sky
    cr.elements[1].position = 0.98
    cr.elements[1].color = (0.048, 0.072, 0.118, 1.0)  # Deep stratosphere zenith
    nt.links.new(mr.outputs["Result"], sky_ramp.inputs["Fac"])

    c_ramp = nt.nodes.new("ShaderNodeValToRGB")
    c_ramp.color_ramp.elements[0].position = 0.28
    c_ramp.color_ramp.elements[0].color = (0.82, 0.85, 0.90, 1.0)
    c_ramp.color_ramp.elements[1].position = 0.76
    c_ramp.color_ramp.elements[1].color = (1.18, 1.19, 1.20, 1.0)
    nt.links.new(noise_big.outputs["Fac"], c_ramp.inputs["Fac"])

    mix_sky = nt.nodes.new("ShaderNodeMix")
    mix_sky.data_type = "RGBA"
    mix_sky.blend_type = "MULTIPLY"
    mix_sky.clamp_result = False
    mix_sky.inputs[0].default_value = 0.36
    nt.links.new(sky_ramp.outputs["Color"], mix_sky.inputs[6])
    nt.links.new(c_ramp.outputs["Color"], mix_sky.inputs[7])

    nt.links.new(mix_sky.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def set_dim_interior_world(scene: bpy.types.Scene) -> None:
    world = bpy.data.worlds.get("S6BInteriorWorld") or bpy.data.worlds.new("S6BInteriorWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.03, 0.04, 0.055, 1.0)
    bg.inputs["Strength"].default_value = 0.25
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


# ---------------------------------------------------------------------------
# Dead-Matte Weathered Concrete Starport Tarmac (Strict Coat Weight = 0.0!)
# ---------------------------------------------------------------------------
def _make_matte_tarmac_material(name: str = "S6B_MatteStarportTarmac") -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.roughness = 0.89
    mat.metallic = 0.0
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.20
    for cc_name in ("Coat Weight", "Clearcoat", "Sheen Weight"):
        if bsdf.inputs.get(cc_name) is not None:
            bsdf.inputs[cc_name].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 0.055
    brick.inputs["Mortar Size"].default_value = 0.004
    brick.inputs["Mortar Smooth"].default_value = 0.35
    brick.inputs["Color1"].default_value = (0.33, 0.34, 0.34, 1.0)
    brick.inputs["Color2"].default_value = (0.29, 0.30, 0.30, 1.0)
    brick.inputs["Mortar"].default_value = (0.17, 0.18, 0.18, 1.0)
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.065
    n_macro.inputs["Detail"].default_value = 8.0
    n_macro.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 4.0
    n_fine.inputs["Detail"].default_value = 7.0
    n_fine.inputs["Roughness"].default_value = 0.78
    nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])

    grime_ramp = nt.nodes.new("ShaderNodeValToRGB")
    grime_ramp.color_ramp.elements[0].position = 0.28
    grime_ramp.color_ramp.elements[0].color = (0.64, 0.65, 0.64, 1.0)
    grime_ramp.color_ramp.elements[1].position = 0.75
    grime_ramp.color_ramp.elements[1].color = (1.10, 1.09, 1.06, 1.0)
    nt.links.new(n_macro.outputs["Fac"], grime_ramp.inputs["Fac"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.blend_type = "MULTIPLY"
    mix_col.clamp_result = True
    mix_col.inputs[0].default_value = 0.75
    nt.links.new(brick.outputs["Color"], mix_col.inputs[6])
    nt.links.new(grime_ramp.outputs["Color"], mix_col.inputs[7])

    sub_pos = nt.nodes.new("ShaderNodeVectorMath")
    sub_pos.operation = "DISTANCE"
    sub_pos.inputs[1].default_value = (-26.0, 0.0, 0.0)
    nt.links.new(tc.outputs["Object"], sub_pos.inputs[0])

    scorch_rng = nt.nodes.new("ShaderNodeMapRange")
    scorch_rng.clamp = True
    scorch_rng.inputs["From Min"].default_value = 3.5
    scorch_rng.inputs["From Max"].default_value = 18.0
    scorch_rng.inputs["To Min"].default_value = 0.54
    scorch_rng.inputs["To Max"].default_value = 1.0
    nt.links.new(sub_pos.outputs["Value"], scorch_rng.inputs["Value"])

    mix_scorch = nt.nodes.new("ShaderNodeMix")
    mix_scorch.data_type = "RGBA"
    mix_scorch.blend_type = "MULTIPLY"
    mix_scorch.clamp_result = True
    mix_scorch.inputs[0].default_value = 0.85
    nt.links.new(mix_col.outputs[2], mix_scorch.inputs[6])
    nt.links.new(scorch_rng.outputs["Result"], mix_scorch.inputs[7])
    nt.links.new(mix_scorch.outputs[2], bsdf.inputs["Base Color"])

    r_rng = nt.nodes.new("ShaderNodeMapRange")
    r_rng.clamp = True
    r_rng.inputs["From Min"].default_value = 0.25
    r_rng.inputs["From Max"].default_value = 0.75
    r_rng.inputs["To Min"].default_value = 0.84
    r_rng.inputs["To Max"].default_value = 0.96
    nt.links.new(n_macro.outputs["Fac"], r_rng.inputs["Value"])
    nt.links.new(r_rng.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(n_fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_faded_paint_mat(name: str, rgb: tuple[float, float, float]) -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.90
        bsdf.inputs["Metallic"].default_value = 0.0
        if bsdf.inputs.get("Specular IOR Level") is not None:
            bsdf.inputs["Specular IOR Level"].default_value = 0.16
        for cc_name in ("Coat Weight", "Clearcoat", "Sheen Weight"):
            if bsdf.inputs.get(cc_name) is not None:
                bsdf.inputs[cc_name].default_value = 0.0
    return mat


def spawn_starport_tarmac_pad(scene: bpy.types.Scene, z_ground: float = -2.85) -> list[bpy.types.Object]:
    created: list[bpy.types.Object] = []
    tarmac_mat = _make_matte_tarmac_material()
    line_ochre = _make_faded_paint_mat("S6B_TarmacPaintOchre", (0.48, 0.41, 0.22))
    line_chalk = _make_faded_paint_mat("S6B_TarmacPaintChalk", (0.56, 0.56, 0.54))

    bpy.ops.mesh.primitive_plane_add(size=720.0, location=(0.0, 0.0, z_ground))
    ground = bpy.context.active_object
    ground.name = "_S6B_Staging_TarmacGround"
    ground.data.materials.append(tarmac_mat)
    created.append(ground)

    def _strip(nm: str, loc, sx: float, sy: float, mat):
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(loc[0], loc[1], z_ground + 0.012))
        ob = bpy.context.active_object
        ob.name = nm
        ob.scale = (sx, sy, 1.0)
        ob.data.materials.append(mat)
        created.append(ob)

    for sy in (-17.5, +17.5):
        _strip(f"_S6B_Staging_BayLine_{sy}", (0.0, sy, 0.0), 66.0, 0.42, line_ochre)
        _strip(f"_S6B_Staging_BaySub_{sy}",  (0.0, sy + (1.2 if sy > 0 else -1.2), 0.0), 62.0, 0.16, line_chalk)
    for sx in (-33.0, +33.0):
        _strip(f"_S6B_Staging_EndLine_{sx}", (sx, 0.0, 0.0), 0.42, 35.4, line_ochre)
    for cx in (-26.0, -14.0, -2.0, +10.0, +22.0, +38.0, +52.0):
        _strip(f"_S6B_Staging_CenterTick_{cx}", (cx, 0.0, 0.0), 4.2, 0.28, line_chalk)

    return created


def remove_staging_objects(objs: list[bpy.types.Object]) -> None:
    for ob in objs:
        try:
            me = ob.data if ob.type == "MESH" else None
            bpy.data.objects.remove(ob, do_unlink=True)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Light & Clean Composition Helpers
# ---------------------------------------------------------------------------
def _mute_light_orbs(light_obj: bpy.types.Object) -> bpy.types.Object:
    for attr in ("visible_glossy", "visible_transmission", "visible_camera"):
        if hasattr(light_obj, attr):
            try:
                setattr(light_obj, attr, False)
            except Exception:
                pass
    return light_obj


def add_int_area(scene, name, pos, target, energy, color, size, size_y=None):
    return _mute_light_orbs(add_area_light(scene, name, pos, target, energy=energy, color=color, size=size, size_y=size_y))


def add_int_point(scene, name, pos, energy, color, radius=0.35):
    return _mute_light_orbs(add_point_light(scene, name, pos, energy=energy, color=color, radius=radius))


def add_sun_light(scene, name, direction_from, energy=5.8, color=(1.0, 0.97, 0.93), angle_deg=0.9):
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    v = Vector(direction_from)
    lo.location = v
    lo.rotation_euler = (-v).normalized().to_track_quat("-Z", "Y").to_euler()
    return lo


def clear_lights_and_cameras(scene: bpy.types.Scene) -> None:
    for obj in list(scene.objects):
        if obj.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(obj, do_unlink=True)
    for cam in list(bpy.data.cameras):
        if cam.users == 0:
            bpy.data.cameras.remove(cam)
    for lgt in list(bpy.data.lights):
        if lgt.users == 0:
            bpy.data.lights.remove(lgt)


def compose_side_by_side(
    left_rgb: np.ndarray,
    right_rgb: np.ndarray,
    left_label: str,
    right_label: str,
    header_title: str,
    header_stat: str,
    out_w: int = 1380,
    out_h: int = 720,
) -> np.ndarray:
    pad = 8
    header_h = 44
    footer_h = 28
    panel_w = (out_w - pad * 3) // 2
    panel_h = out_h - header_h - footer_h - pad * 2

    canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    canvas[:, :] = (12, 15, 19)

    fill_rect(canvas, 0, 0, out_w, header_h, (18, 22, 28))
    fill_rect(canvas, 0, header_h - 3, out_w, header_h, (76, 112, 148))  # Polaris steel-blue trim
    draw_text(canvas, header_title, 16, 14, scale=2, col=(226, 232, 238))
    draw_text(canvas, header_stat, out_w - len(header_stat) * 12 - 16, 14, scale=2, col=(148, 178, 206))

    y0 = header_h + pad
    for idx, (img, lbl) in enumerate(((left_rgb, left_label), (right_rgb, right_label))):
        x0 = pad + idx * (panel_w + pad)
        fitted = fit_rgb_u8(img, panel_w, panel_h, bg=(10, 12, 16))
        canvas[y0:y0 + panel_h, x0:x0 + panel_w] = fitted
        ly = y0 + panel_h + 2
        fill_rect(canvas, x0, ly, x0 + panel_w, ly + footer_h - 2, (18, 22, 28))
        fill_rect(canvas, x0, ly, x0 + 5, ly + footer_h - 2, (92, 154, 188) if idx == 0 else (126, 144, 164))
        draw_text(canvas, lbl, x0 + 14, ly + 8, scale=1, col=(218, 224, 230))

    return canvas


def compose_halcyon_profile_macro_aft(
    profile_rgb: np.ndarray,
    macro_rgb: np.ndarray,
    aft_rgb: np.ndarray,
    header_title: str,
    header_stat: str,
    out_w: int = 1380,
    out_h: int = 920,
) -> np.ndarray:
    """3-panel showcase: Top wide pure side profile + Bottom-Left 4K macro close-up + Bottom-Right stern quad drives!"""
    pad = 8
    header_h = 42
    cap_h = 24
    top_h = 370
    bot_h = out_h - header_h - top_h - pad * 3 - cap_h * 2
    half_w = (out_w - pad * 3) // 2

    canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    canvas[:, :] = (12, 15, 19)

    fill_rect(canvas, 0, 0, out_w, header_h, (18, 22, 28))
    fill_rect(canvas, 0, header_h - 3, out_w, header_h, (76, 112, 148))
    draw_text(canvas, header_title, 16, 13, scale=2, col=(226, 232, 238))
    draw_text(canvas, header_stat, out_w - len(header_stat) * 12 - 16, 13, scale=2, col=(148, 178, 206))

    # Top full-width profile
    ty0 = header_h + pad
    full_w = out_w - pad * 2
    canvas[ty0:ty0 + top_h, pad:pad + full_w] = fit_rgb_u8(profile_rgb, full_w, top_h, bg=(16, 19, 24))
    ly0 = ty0 + top_h
    fill_rect(canvas, pad, ly0, pad + full_w, ly0 + cap_h, (18, 22, 28))
    fill_rect(canvas, pad, ly0, pad + 5, ly0 + cap_h, (92, 154, 188))
    draw_text(canvas, "A. FULL SIDE PROFILE // SLEEK INTEGRATED WEDGE COCKPIT PROW (ZERO TURTLE HEAD) + 2:1 OVERHANG KEEL", pad + 14, ly0 + 7, scale=1, col=(218, 224, 230))

    # Bottom pair: Macro 4K granularity + Stern quad drives
    by0 = ly0 + cap_h + pad
    for idx, (img, lbl) in enumerate((
        (macro_rgb, "B. MACRO 4K PANELING + FLUSH 3D WARREN TRUSS & COOLING SLITS"),
        (aft_rgb,   "C. QUAD VECTORING STERN DRIVES + OPEN HYDRAULIC ROVER RAMP"),
    )):
        x0 = pad + idx * (half_w + pad)
        canvas[by0:by0 + bot_h, x0:x0 + half_w] = fit_rgb_u8(img, half_w, bot_h, bg=(16, 19, 24))
        ly = by0 + bot_h
        fill_rect(canvas, x0, ly, x0 + half_w, ly + cap_h, (18, 22, 28))
        fill_rect(canvas, x0, ly, x0 + 5, ly + cap_h, (92, 154, 188) if idx == 0 else (126, 144, 164))
        draw_text(canvas, lbl, x0 + 12, ly + 7, scale=1, col=(218, 224, 230))

    return canvas


def compose_borderless_pair(left_rgb: np.ndarray, right_rgb: np.ndarray, out_w: int = 1280, out_h: int = 640) -> np.ndarray:
    pad = 4
    pw = (out_w - pad) // 2
    canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    canvas[:, :] = (14, 17, 22)
    canvas[:, :pw] = fit_rgb_u8(left_rgb, pw, out_h, bg=(10, 12, 15))
    canvas[:, pw + pad:pw + pad + pw] = fit_rgb_u8(right_rgb, pw, out_h, bg=(10, 12, 15))
    return canvas


def compose_borderless_trio(
    top_rgb: np.ndarray,
    bot_left_rgb: np.ndarray,
    bot_right_rgb: np.ndarray,
    out_w: int = 1280,
    out_h: int = 840,
) -> np.ndarray:
    pad = 4
    top_h = 370
    bot_h = out_h - top_h - pad
    pw = (out_w - pad) // 2
    canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    canvas[:, :] = (14, 17, 22)
    canvas[:top_h, :] = fit_rgb_u8(top_rgb, out_w, top_h, bg=(210, 214, 218))
    canvas[top_h + pad:, :pw] = fit_rgb_u8(bot_left_rgb, pw, bot_h, bg=(14, 17, 22))
    canvas[top_h + pad:, pw + pad:pw + pad + pw] = fit_rgb_u8(bot_right_rgb, pw, bot_h, bg=(14, 17, 22))
    return canvas


def build_master_6up_sheet(
    shots: list[tuple[str, np.ndarray]],
    halcyon_rep: dict[str, Any],
    bastion_rep: dict[str, Any],
    out_w: int = 1400,
    out_h: int = 920,
) -> np.ndarray:
    pad = 8
    header_h = 50
    cap_h = 26
    cols, rows = 3, 2
    tile_w = (out_w - pad * (cols + 1)) // cols
    tile_h = (out_h - header_h - pad * (rows + 1)) // rows
    img_h = tile_h - cap_h

    canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    canvas[:, :] = (11, 14, 18)

    fill_rect(canvas, 0, 0, out_w, header_h, (18, 22, 28))
    fill_rect(canvas, 0, header_h - 3, out_w, header_h, (76, 112, 148))
    draw_text(canvas, "TRACK S6B // HALCYON V6 CORVETTE + BASTION V6 FLEET CARRIER", 16, 16, scale=2, col=(230, 235, 240))
    stat = (
        f"H:{halcyon_rep['length']:.0f}M ({halcyon_rep['sc_ext_greebles_count']} EXT) | "
        f"B:{bastion_rep['length']:.0f}M ({bastion_rep['sc_ext_greebles_count']} EXT) | COAT=0"
    )
    draw_text(canvas, stat, out_w - len(stat) * 12 - 16, 16, scale=2, col=(148, 178, 206))

    for idx, (label, rgb) in enumerate(shots[:6]):
        r, c = divmod(idx, cols)
        x0 = pad + c * (tile_w + pad)
        y0 = header_h + pad + r * (tile_h + pad)
        fitted = fit_rgb_u8(rgb, tile_w, img_h, bg=(10, 12, 16))
        canvas[y0:y0 + img_h, x0:x0 + tile_w] = fitted
        fill_rect(canvas, x0, y0 + img_h, x0 + tile_w, y0 + tile_h, (18, 22, 28))
        accent = (88, 152, 188) if r == 0 else (112, 138, 166)
        fill_rect(canvas, x0, y0 + img_h, x0 + 5, y0 + tile_h, accent)
        draw_text(canvas, label, x0 + 12, y0 + img_h + 9, scale=1, col=(220, 226, 232))

    return canvas


# ---------------------------------------------------------------------------
# HALCYON V6 RENDER SUITE (Daylight Matte Tarmac + Sleek 5-Seat Cockpit POV!)
# ---------------------------------------------------------------------------
def add_halcyon_v6_interior_lights(scene: bpy.types.Scene) -> None:
    # Tight 5-Seat Corvette Cockpit (X = 14.9 .. 22.3, Z = 3.18 .. 5.45)
    add_int_area(scene, "H6_CockpitTop1", (17.2, 0.0, 5.28), (18.2, 0.0, 3.2), energy=190.0, color=(0.94, 0.96, 1.0), size=2.0, size_y=1.6)
    add_int_area(scene, "H6_CockpitTop2", (19.6, 0.0, 5.10), (20.4, 0.0, 3.2), energy=160.0, color=(0.90, 0.95, 1.0), size=1.6, size_y=1.2)
    add_int_point(scene, "H6_PilotMfdGlow", (20.6,  0.0, 4.05), energy=75.0, color=(0.24, 0.80, 0.96), radius=0.30)
    add_int_point(scene, "H6_PortMfdGlow",  (18.7, +1.4, 4.00), energy=60.0, color=(0.24, 0.80, 0.96), radius=0.25)
    add_int_point(scene, "H6_StbdMfdGlow",  (18.7, -1.4, 4.00), energy=60.0, color=(0.94, 0.72, 0.36), radius=0.25)

    # 2-Story Engine Room (X = -10.5 .. -0.5, Z = 0.0 .. 6.05)
    add_int_area(scene, "H6_EngTop1", (-3.8, 0.0, 5.64), (-4.8, 0.0, 0.2), energy=860.0, color=(0.95, 0.96, 0.98), size=4.6, size_y=3.2)
    add_int_area(scene, "H6_EngTop2", (-8.0, 0.0, 5.64), (-7.5, 0.0, 0.5), energy=760.0, color=(0.98, 0.94, 0.86), size=4.0, size_y=3.0)
    add_int_point(scene, "H6_EngManPort", (-7.3, +2.45, 1.55), energy=290.0, color=(0.24, 0.76, 0.94), radius=0.55)
    add_int_point(scene, "H6_EngManStbd", (-7.3, -2.45, 1.55), energy=290.0, color=(0.24, 0.76, 0.94), radius=0.55)
    add_int_point(scene, "H6_JumpCore",   (-8.3,  0.0,  1.50), energy=360.0, color=(0.28, 0.84, 0.98), radius=0.55)
    add_int_point(scene, "H6_ReactorPort", (-3.9, +3.45, 1.15), energy=190.0, color=(0.94, 0.70, 0.34), radius=0.45)
    add_int_point(scene, "H6_ShieldStbd",  (-3.9, -3.45, 1.15), energy=190.0, color=(0.26, 0.80, 0.96), radius=0.45)
    add_int_point(scene, "H6_UnderGrate",  (-4.5,  0.0,  0.10), energy=115.0, color=(0.92, 0.68, 0.32), radius=0.45)
    add_int_area(scene, "H6_CargoTop", (-13.6, 0.0, 2.75), (-14.2, 0.0, 0.0), energy=480.0, color=(0.98, 0.92, 0.80), size=4.0, size_y=2.8)


def render_halcyon_v6_shots(
    scene: bpy.types.Scene,
    tmp_png: str,
    report: dict[str, Any],
    samples: int = 96,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    os.makedirs(HALCYON_V6_OUT_DIR, exist_ok=True)
    tarmac_objs = spawn_starport_tarmac_pad(scene, z_ground=-2.85)

    try:
        # ---- SHOT 1: Dramatic Daylight Starport Tarmac 3/4 Hero (Sleek Integrated Cockpit Prow + 4K Paneling!) ----
        clear_lights_and_cameras(scene)
        configure_v6_cycles(scene, 1360, 820, samples=max(96, samples), exposure=0.16)
        set_daylight_tarmac_world(scene, strength=2.45)
        # Crisp raking afternoon key sun catching beveled 4K panel seams, recessed trusses & sleek wedge nose!
        add_sun_light(scene, "H6_DaylightSun", (36.0, 44.0, 26.0), energy=6.4, color=(1.0, 0.97, 0.93), angle_deg=0.85)
        add_halcyon_v6_interior_lights(scene)
        cam = add_camera(scene, (45.5, 30.5, 10.6), (2.0, 0.0, 2.4), lens=38.0)
        cam.data.clip_end = 1000.0
        shot1 = render_to_u8(scene, tmp_png)
        sz1 = save_jpeg_under_limit(
            os.path.join(HALCYON_V6_OUT_DIR, "halcyon_v6_1_hero_3q_exterior.jpg"),
            shot1,
            max_bytes=440_000,
        )
        print(f"[render_s6b] Halcyon V6 Shot 1 saved ({sz1 // 1024} KB)", flush=True)

        # ---- SHOT 2A: Pure Full-Length Side Profile (Proves ZERO Turtle Head + Monotonic Sleek Nose!) ----
        clear_lights_and_cameras(scene)
        configure_v6_cycles(scene, 1360, 390, samples=samples, exposure=0.16)
        set_daylight_tarmac_world(scene, strength=2.45)
        add_sun_light(scene, "H6_ProfileSun", (28.0, 48.0, 26.0), energy=6.2, color=(1.0, 0.97, 0.93), angle_deg=0.90)
        add_halcyon_v6_interior_lights(scene)
        cam = add_camera(scene, (0.0, 110.0, 3.0), (0.0, 0.0, 2.5), lens=55.0)
        cam.data.clip_end = 1000.0
        profile_img = render_to_u8(scene, tmp_png)

        # ---- SHOT 2B: Macro Close-Up on Halcyon V6 Split-Carapace Recessed Warren Truss & Cooling Trench! ----
        clear_lights_and_cameras(scene)
        configure_v6_cycles(scene, 720, 480, samples=samples, exposure=0.20)
        set_daylight_tarmac_world(scene, strength=2.25)
        add_sun_light(scene, "H6_MacroSun", (26.0, 36.0, 18.0), energy=6.8, color=(1.0, 0.97, 0.92), angle_deg=0.75)
        add_halcyon_v6_interior_lights(scene)
        cam = add_camera(scene, (10.5, 18.0, 13.4), (-2.6, 6.2, 6.5), lens=44.0)
        cam.data.clip_end = 500.0
        macro_img = render_to_u8(scene, tmp_png)

        # ---- SHOT 2C: Dramatic Low-3/4 Stern Quad Drives + Open Hydraulic Rover Ramp ----
        clear_lights_and_cameras(scene)
        configure_v6_cycles(scene, 720, 480, samples=samples, exposure=0.16)
        set_daylight_tarmac_world(scene, strength=2.40)
        add_sun_light(scene, "H6_SternSun", (-34.0, 44.0, 26.0), energy=6.2, color=(1.0, 0.97, 0.92), angle_deg=0.90)
        for ey, ez in ((+3.85, 4.60), (-3.85, 4.60), (+8.45, 4.16), (-8.45, 4.16)):
            add_point_light(scene, f"H6_IonGlow_{ey}", (-27.8, ey, ez), energy=1800.0, color=(0.24, 0.68, 1.0), radius=1.0)
        add_halcyon_v6_interior_lights(scene)
        cam = add_camera(scene, (-50.5, 33.5, 8.8), (-4.0, 0.0, 2.5), lens=34.0)
        cam.data.clip_end = 1000.0
        aft_img = render_to_u8(scene, tmp_png)

        shot2 = compose_halcyon_profile_macro_aft(
            profile_img,
            macro_img,
            aft_img,
            "HALCYON V6 // PROFILE, 4K GRANULARITY MACRO & QUAD STERN DRIVES",
            f"{report['length']:.1f}M L | {report['sc_ext_greebles_count']} 3D GREEBLES | COAT=0",
        )
        shot2_clean = compose_borderless_trio(profile_img, macro_img, aft_img)
        sz2 = save_jpeg_under_limit(
            os.path.join(HALCYON_V6_OUT_DIR, "halcyon_v6_2_profile_macro_and_aft_drives.jpg"),
            shot2,
            max_bytes=440_000,
        )
        print(f"[render_s6b] Halcyon V6 Shot 2 saved ({sz2 // 1024} KB)", flush=True)

        # ---- SHOT 3A: UNOBSTRUCTED 5-Seat Corvette Cockpit POV (Looking straight through wide raked windshield!) ----
        clear_lights_and_cameras(scene)
        configure_v6_cycles(scene, 820, 720, samples=samples, exposure=0.28)
        set_daylight_tarmac_world(scene, strength=1.80)
        add_sun_light(scene, "H6_CockpitSun", (44.0, 26.0, 24.0), energy=5.4, color=(1.0, 0.96, 0.90), angle_deg=1.1)
        add_halcyon_v6_interior_lights(scene)
        # Eye-level over-the-shoulder / rear-center tactical POV inside the tight 5-seat cockpit showing
        # front pilot station + flanking co-pilot/nav stations + 100% UNOBSTRUCTED forward/downward tarmac view!
        cam = add_camera(scene, (17.20, -0.05, 4.62), (26.5, 0.0, 3.85), lens=17.5)
        cam.data.clip_start = 0.05
        cam.data.clip_end = 800.0
        cockpit_img = render_to_u8(scene, tmp_png)

        # ---- SHOT 3B: Eye-Level Inside Halcyon V6's 2-Story Physicalized Engine Room ----
        clear_lights_and_cameras(scene)
        configure_v6_cycles(scene, 820, 720, samples=samples, exposure=0.45)
        set_dim_interior_world(scene)
        add_halcyon_v6_interior_lights(scene)
        add_int_area(scene, "H6_EngCamFill", (-1.4, -1.8, 3.6), (-6.2, 2.2, 1.5), energy=360.0, color=(0.94, 0.96, 0.98), size=2.4, size_y=1.6)
        cam = add_camera(scene, (-0.95, -2.62, 2.08), (-8.0, 1.05, 1.92), lens=17.5)
        cam.data.clip_start = 0.05
        cam.data.clip_end = 150.0
        eng_img = render_to_u8(scene, tmp_png)

        sl = report["sightline_audit"]
        shot3 = compose_side_by_side(
            cockpit_img,
            eng_img,
            f"A. 5-SEAT CORVETTE COCKPIT POV // SIGHTLINE {sl['unobstructed_pct']:.0f} PCT CLEAR",
            "B. 2-STORY ENGINE ROOM // MANIFOLDS, JUMP CORE, BAYS + MEZZANINE",
            "HALCYON V6 // 5-SEATER CORVETTE COCKPIT + WALKABLE 2-DECK INTERIOR",
            f"{report['length']:.1f}M L | {report['triangles']:,d} TRIS",
        )
        shot3_clean = compose_borderless_pair(cockpit_img, eng_img)
        sz3 = save_jpeg_under_limit(
            os.path.join(HALCYON_V6_OUT_DIR, "halcyon_v6_3_cockpit_pov_and_engine_room.jpg"),
            shot3,
            max_bytes=440_000,
        )
        print(f"[render_s6b] Halcyon V6 Shot 3 saved ({sz3 // 1024} KB)", flush=True)
        return shot1, shot2_clean, shot3, shot3_clean
    finally:
        remove_staging_objects(tarmac_objs)


# ---------------------------------------------------------------------------
# BASTION V6 RENDER SUITE (Polaris Atmospheric Warship Lighting + Bridge POV!)
# ---------------------------------------------------------------------------
def add_bastion_v6_interior_lights(scene: bpy.types.Scene) -> None:
    for hx in (-42.0, -18.0, +6.0, +30.0, +46.0):
        add_int_area(scene, f"B6_HangarTop_{hx}", (hx, 0.0, 8.65), (hx, 0.0, 0.0),
                     energy=11000.0, color=(0.98, 0.94, 0.86), size=10.0, size_y=6.5)
    add_int_point(scene, "B6_BowPortalCyan",   ( 48.5, 0.0, 4.5), energy=5600.0, color=(0.24, 0.80, 0.96), radius=2.5)
    add_int_point(scene, "B6_SternPortalCyan", (-54.5, 0.0, 4.5), energy=5600.0, color=(0.24, 0.80, 0.96), radius=2.5)

    # Starboard Conning Tower Capital Bridge
    add_int_point(scene, "B6_BridgeHolo", (9.50, -12.4, 17.80), energy=460.0, color=(0.24, 0.80, 0.96), radius=0.60)
    add_int_area(scene, "B6_BridgeTop1", (6.5, -12.4, 19.55), (9.5, -12.4, 16.3), energy=540.0, color=(0.98, 0.94, 0.86), size=4.0, size_y=3.0)
    add_int_area(scene, "B6_BridgeTop2", (12.8, -12.4, 19.45), (13.4, -12.4, 16.3), energy=460.0, color=(0.90, 0.95, 1.0), size=3.8, size_y=2.8)
    add_int_point(scene, "B6_BridgeHelmGlow", (13.6, -12.4, 17.35), energy=130.0, color=(0.26, 0.82, 0.96), radius=0.40)
    add_int_point(scene, "B6_BridgeATRGlow",  (12.0,  -9.6, 17.35), energy=100.0, color=(0.26, 0.82, 0.96), radius=0.35)
    add_int_point(scene, "B6_BridgeWeapGlow", (12.0, -15.2, 17.35), energy=100.0, color=(0.92, 0.70, 0.34), radius=0.35)

    # Capital Reactor Drive Cathedral
    add_int_area(scene, "B6_ReactTop1", (-31.5, 0.0, 15.95), (-33.5, 0.0, 10.4), energy=2800.0, color=(0.94, 0.96, 0.98), size=7.5, size_y=5.5)
    add_int_area(scene, "B6_ReactTop2", (-41.5, 0.0, 15.95), (-41.0, 0.0, 10.6), energy=2600.0, color=(0.98, 0.94, 0.86), size=7.5, size_y=5.5)
    add_int_point(scene, "B6_JumpCathedral", (-41.2,  0.0, 12.8), energy=1450.0, color=(0.24, 0.82, 0.98), radius=0.95)
    add_int_point(scene, "B6_ManPort",       (-38.8, +3.6, 12.6), energy=780.0,  color=(0.24, 0.78, 0.96), radius=0.75)
    add_int_point(scene, "B6_ManStbd",       (-38.8, -3.6, 12.6), energy=780.0,  color=(0.24, 0.78, 0.96), radius=0.75)
    add_int_point(scene, "B6_PwrPort",       (-32.8, +5.8, 12.0), energy=480.0,  color=(0.94, 0.70, 0.34), radius=0.65)
    add_int_point(scene, "B6_PwrStbd",       (-32.8, -5.8, 12.0), energy=480.0,  color=(0.26, 0.80, 0.96), radius=0.65)
    add_int_point(scene, "B6_TrenchGlow1",   (-30.5,  0.0, 10.12), energy=260.0, color=(0.94, 0.68, 0.28), radius=0.45)
    add_int_point(scene, "B6_TrenchGlow2",   (-36.0,  0.0, 10.12), energy=280.0, color=(0.24, 0.80, 0.96), radius=0.45)
    add_int_point(scene, "B6_TrenchGlow3",   (-41.0,  0.0, 10.12), energy=260.0, color=(0.94, 0.68, 0.28), radius=0.45)


def render_bastion_v6_shots(
    scene: bpy.types.Scene,
    tmp_png: str,
    report: dict[str, Any],
    samples: int = 96,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    os.makedirs(BASTION_V6_OUT_DIR, exist_ok=True)

    # ---- SHOT 4: Dramatic RSI Polaris-Grade Atmospheric Warship 3/4 Capital Carrier Hero ----
    clear_lights_and_cameras(scene)
    configure_v6_cycles(scene, 1360, 820, samples=max(96, samples), exposure=0.22)
    set_polaris_atmospheric_warship_world(scene, strength=1.75)
    # Crisp raking storm-break sun (~25 deg elevation) carving EVERY 4K seam, Warren truss & armor step!
    add_sun_light(scene, "B6_WarshipSun", (95.0, -118.0, 64.0), energy=7.2, color=(1.0, 0.97, 0.93), angle_deg=0.75)
    # Cool storm-cloud deck bounce uplight revealing deep ventral keel flying-buttress trusses & silos!
    add_area_light(scene, "B6_CloudAlbedoFill", (18.0, -32.0, -96.0), (0.0, 0.0, -2.0), energy=280000.0, color=(0.56, 0.68, 0.82), size=120.0)
    add_bastion_v6_interior_lights(scene)
    cam = add_camera(scene, (142.0, -92.0, 32.0), (4.0, -2.0, 4.0), lens=36.5)
    cam.data.clip_end = 4000.0
    shot4 = render_to_u8(scene, tmp_png)
    sz4 = save_jpeg_under_limit(
        os.path.join(BASTION_V6_OUT_DIR, "bastion_v6_1_hero_3q_capital_carrier.jpg"),
        shot4,
        max_bytes=440_000,
    )
    print(f"[render_s6b] Bastion V6 Shot 4 saved ({sz4 // 1024} KB)", flush=True)

    # ---- SHOT 5A: Macro Close-Up on Bastion V6 Recessed Bow Truss Pockets, Flight Deck Trench & Island! ----
    clear_lights_and_cameras(scene)
    configure_v6_cycles(scene, 780, 700, samples=samples, exposure=0.25)
    set_polaris_atmospheric_warship_world(scene, strength=1.75)
    add_sun_light(scene, "B6_MacroSun", (75.0, -98.0, 44.0), energy=7.6, color=(1.0, 0.97, 0.92), angle_deg=0.65)
    add_bastion_v6_interior_lights(scene)
    cam = add_camera(scene, (56.0, -42.0, 26.5), (18.0, -11.0, 10.8), lens=38.0)
    cam.data.clip_end = 2500.0
    macro_hull_img = render_to_u8(scene, tmp_png)

    # ---- SHOT 5B: Dramatic Stern-Starboard 3/4 Stacked 6-Drive Block + Through-Deck Hangar Mouth ----
    clear_lights_and_cameras(scene)
    configure_v6_cycles(scene, 780, 700, samples=samples, exposure=0.22)
    set_polaris_atmospheric_warship_world(scene, strength=1.70)
    add_sun_light(scene, "B6_SternSun", (-82.0, -116.0, 62.0), energy=7.0, color=(1.0, 0.97, 0.93), angle_deg=0.75)
    add_area_light(scene, "B6_SternCloudFill", (-28.0, -24.0, -92.0), (-24.0, 0.0, -2.0), energy=240000.0, color=(0.56, 0.68, 0.82), size=110.0)
    for side in (-1.0, 1.0):
        for ex, ey, ez in ((-74.0, side * 17.2, 7.6), (-70.2, side * 26.8, 4.5), (-69.6, side * 7.2, -6.3)):
            add_point_light(scene, f"B6_Ion_{ex}_{ey}", (ex, ey, ez), energy=15000.0, color=(0.24, 0.68, 1.0), radius=2.2)
    add_bastion_v6_interior_lights(scene)
    cam = add_camera(scene, (-144.0, -84.0, 22.5), (-18.0, -2.0, 3.6), lens=32.5)
    cam.data.clip_end = 4000.0
    aft_drives_img = render_to_u8(scene, tmp_png)

    shot5 = compose_side_by_side(
        macro_hull_img,
        aft_drives_img,
        "A. MACRO HULL GRANULARITY // 4K SEAMS, WARREN TRUSS BAYS & SLIT TRENCHES",
        "B. 6-DRIVE CAPITAL PROPULSION STACK (4 UPPER + 2 KEEL) + HANGAR MOUTH",
        "BASTION V6 // POLARIS-GRADE HULL GRANULARITY & AFT CAPITAL DRIVES",
        f"{report['length']:.1f}M L | {report['sc_ext_greebles_count']} 3D GREEBLES",
    )
    shot5_clean = compose_borderless_pair(macro_hull_img, aft_drives_img)
    sz5 = save_jpeg_under_limit(
        os.path.join(BASTION_V6_OUT_DIR, "bastion_v6_2_macro_hull_and_aft_drives.jpg"),
        shot5,
        max_bytes=440_000,
    )
    print(f"[render_s6b] Bastion V6 Shot 5 saved ({sz5 // 1024} KB)", flush=True)

    # ---- SHOT 6A: UNOBSTRUCTED Capital Bridge Command POV (Clearly showing sunlit 64m bow flight deck!) ----
    clear_lights_and_cameras(scene)
    configure_v6_cycles(scene, 820, 720, samples=samples, exposure=0.30)
    set_polaris_atmospheric_warship_world(scene, strength=1.75)
    add_sun_light(scene, "B6_BridgeSun", (110.0, -56.0, 62.0), energy=6.8, color=(1.0, 0.97, 0.93), angle_deg=0.85)
    add_bastion_v6_interior_lights(scene)
    # Positioned on the Bridge command sightline looking past helm & air-boss straight out through
    # the wide unobstructed 5.2m panoramic viewport OVER the sunlit 4K-paneled bow flight deck & prow turrets!
    cam = add_camera(scene, (8.80, -12.60, 18.70), (54.0, -4.20, 9.60), lens=18.5)
    cam.data.clip_start = 0.05
    cam.data.clip_end = 4000.0
    cap_bridge_img = render_to_u8(scene, tmp_png)

    # ---- SHOT 6B: Eye-Level Inside Bastion V6's Reactor Cathedral (Open Grated Conduit Trench + Jump Core!) ----
    clear_lights_and_cameras(scene)
    configure_v6_cycles(scene, 820, 720, samples=samples, exposure=0.42)
    set_dim_interior_world(scene)
    add_bastion_v6_interior_lights(scene)
    add_int_area(scene, "B6_ReactCamFill", (-27.0, -1.8, 14.7), (-39.0, 1.5, 11.8), energy=1300.0, color=(0.94, 0.96, 0.98), size=4.5, size_y=3.0)
    cam = add_camera(scene, (-26.8, -1.65, 12.92), (-42.5, 0.35, 11.35), lens=17.5)
    cam.data.clip_start = 0.05
    cam.data.clip_end = 200.0
    cap_react_img = render_to_u8(scene, tmp_png)

    sl = report["sightline_audit"]
    shot6 = compose_side_by_side(
        cap_bridge_img,
        cap_react_img,
        f"A. CAPITAL BRIDGE COMMAND POV // SIGHTLINE {sl['unobstructed_pct']:.0f} PCT CLEAR OVER BOW",
        "B. REACTOR CATHEDRAL // OPEN GRATED CONDUIT TRENCH + JUMP CORE",
        "BASTION V6 // UNOBSTRUCTED CAPITAL BRIDGE POV + REACTOR DRIVE CATHEDRAL",
        f"{report['length']:.1f}M L | {report['triangles']:,d} TRIS",
    )
    shot6_clean = compose_borderless_pair(cap_bridge_img, cap_react_img)
    sz6 = save_jpeg_under_limit(
        os.path.join(BASTION_V6_OUT_DIR, "bastion_v6_3_bridge_pov_and_reactor.jpg"),
        shot6,
        max_bytes=440_000,
    )
    print(f"[render_s6b] Bastion V6 Shot 6 saved ({sz6 // 1024} KB)", flush=True)
    return shot4, shot5_clean, shot6, shot6_clean


# ---------------------------------------------------------------------------
# Master Pipeline: Build, Audit, Export Both Ships + Render All 6 Shots + 6-Up Sheet
# ---------------------------------------------------------------------------
def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--only", choices=["both", "halcyon", "bastion"], default="both")
    p.add_argument("--samples", type=int, default=96)
    return p.parse_args(argv)


def main() -> None:
    args = _parse_args()
    t0 = time.time()
    os.makedirs(SHIPS_V6_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    h_rep: dict[str, Any] | None = None
    b_rep: dict[str, Any] | None = None
    h1 = h2 = h3_clean = b1 = b2_clean = b3_clean = None

    with tempfile.TemporaryDirectory(prefix="s6b_v6_renders_") as td:
        tmp_png = os.path.join(td, "frame.png")

        if args.only in ("both", "halcyon"):
            print("[render_s6b] === PHASE 1: HALCYON V6 CORVETTE ===", flush=True)
            clear_objects(scene)
            _h_objs, h_rep = build_halcyon_v6_scene(scene, export_glb=True)
            h1, h2, _h3, h3_clean = render_halcyon_v6_shots(scene, tmp_png, h_rep, samples=args.samples)

        if args.only in ("both", "bastion"):
            print("[render_s6b] === PHASE 2: BASTION V6 FLEET CARRIER ===", flush=True)
            clear_objects(scene)
            # Clear cached hull materials so Bastion's 9m-tile 4K shaders bind fresh with zero name collision!
            _b_objs, b_rep = build_bastion_v6_scene(scene, export_glb=True)
            b1, b2_clean, _b3, b3_clean = render_bastion_v6_shots(scene, tmp_png, b_rep, samples=args.samples)

        # Load existing renders/reports if running --only single ship so 6-up sheet ALWAYS stays updated!
        if h_rep is None and os.path.exists(HALCYON_V6_REPORT_PATH):
            with open(HALCYON_V6_REPORT_PATH, "r", encoding="utf-8") as fh:
                h_rep = json.load(fh)
            h1 = read_image_u8(os.path.join(HALCYON_V6_OUT_DIR, "halcyon_v6_1_hero_3q_exterior.jpg"))
            h2 = read_image_u8(os.path.join(HALCYON_V6_OUT_DIR, "halcyon_v6_2_profile_macro_and_aft_drives.jpg"))
            h3_clean = read_image_u8(os.path.join(HALCYON_V6_OUT_DIR, "halcyon_v6_3_cockpit_pov_and_engine_room.jpg"))
        if b_rep is None and os.path.exists(BASTION_V6_REPORT_PATH):
            with open(BASTION_V6_REPORT_PATH, "r", encoding="utf-8") as fh:
                b_rep = json.load(fh)
            b1 = read_image_u8(os.path.join(BASTION_V6_OUT_DIR, "bastion_v6_1_hero_3q_capital_carrier.jpg"))
            b2_clean = read_image_u8(os.path.join(BASTION_V6_OUT_DIR, "bastion_v6_2_macro_hull_and_aft_drives.jpg"))
            b3_clean = read_image_u8(os.path.join(BASTION_V6_OUT_DIR, "bastion_v6_3_bridge_pov_and_reactor.jpg"))

        if all(x is not None for x in (h_rep, b_rep, h1, h2, h3_clean, b1, b2_clean, b3_clean)):
            sheet = build_master_6up_sheet(
                [
                    ("1. HALCYON V6 // DAYLIGHT TARMAC HERO (SLEEK PROW)", h1),
                    ("2. HALCYON V6 // PROFILE, 4K MACRO & QUAD DRIVES", h2),
                    ("3. HALCYON V6 // 5-SEAT COCKPIT POV + ENGINE ROOM", h3_clean),
                    ("4. BASTION V6 // POLARIS-GRADE 155M CARRIER HERO", b1),
                    ("5. BASTION V6 // 4K HULL MACRO + 6-DRIVE STACK", b2_clean),
                    ("6. BASTION V6 // BRIDGE COMMAND POV + REACTOR", b3_clean),
                ],
                h_rep,
                b_rep,
            )
            sheet_path = os.path.join(SHIPS_V6_DIR, "ships_s6b_master_sheet_6up.jpg")
            sz_sheet = save_jpeg_under_limit(sheet_path, sheet, max_bytes=440_000, max_w=1400, max_h=920)
            elapsed = time.time() - t0
            print(
                f"[render_s6b] ALL COMPLETE in {elapsed:.1f}s | 6-up sheet ({sz_sheet // 1024} KB) -> {sheet_path}",
                flush=True,
            )


if __name__ == "__main__":
    main()
