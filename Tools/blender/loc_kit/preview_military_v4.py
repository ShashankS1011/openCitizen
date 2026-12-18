"""Renders Ultimate Sherman-Scale Military Citadel v4 (`military_v4`) on NVIDIA L4 OptiX GPU!

Usage (ALWAYS run on live NVIDIA L4 GPU via Tools/cloud_gpu.py — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_military_v4.py \
      --sync-out SourceAssets/generated/loc_kit/military_v4

Outputs 6 cinematic 1600x900 NVIDIA L4 OptiX Cycles renders (samples=96) into
SourceAssets/generated/loc_kit/military_v4/:
  1. mil4_1_sherman_citadel_wide_hero.jpg         — 550m Bastion Sherman v4 Wide Vista (Monumental + micro_kit!)
  2. mil4_2_cantilever_undertruss_wyvern_scale.jpg — Ref-#2 Overhead Truss + Wyvern + 2-Tier Under-Deck Trusses!
  3. mil4_3_navigable_hangar_interior.jpg          — Soaring 16m 100% micro_kit Capital Hangar Bay + Wyvern!
  4. mil4_4_warroom_command_interior.jpg           — Two-Tier Fleet Command War Room Overlook + 3D Holo Table!
  5. mil4_5_pelagos_ocean_and_cinder_obsidian.jpg  — Side-by-Side Pelagos Ocean (L) vs. Cinder Obsidian (R)!
  6. mil4_6_frontier_forward_outpost.jpg           — Small-Scale ~65m Frontier Forward Outpost (Same Grammar!)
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
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import military_v4_composer as m4  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402

OUT_DIR = m4.MIL4_OUT_DIR


# ==============================================================================================
# Compact 5x7 Pixel Bitmap Font & Image I/O (Zero External Dependencies!)
# ==============================================================================================
_FONT_5X7: dict[str, tuple[str, ...]] = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10011", "10101", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "11110", "10001", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def draw_text(img: np.ndarray, text: str, x0: int, y0: int, scale: int = 1, color=(236, 244, 252)) -> None:
    h, w, _ = img.shape
    cx = x0
    for ch in text.upper():
        rows = _FONT_5X7.get(ch, _FONT_5X7[" "])
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit == "1":
                    py0 = y0 + ry * scale
                    px0 = cx + rx * scale
                    if 0 <= py0 < h and 0 <= px0 < w:
                        img[py0:min(h, py0 + scale), px0:min(w, px0 + scale)] = color
        cx += 6 * scale


def read_image_u8(filepath: str) -> np.ndarray:
    img = bpy.data.images.load(filepath, check_existing=False)
    w, h = img.size[0], img.size[1]
    pix = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(pix)
    bpy.data.images.remove(img)
    arr = pix.reshape(h, w, 4)[::-1, :, :3]
    return np.clip(np.round(arr * 255.0), 0, 255).astype(np.uint8)


def save_rgb_jpeg(path_jpg: str, rgb_u8: np.ndarray, quality: int = 94) -> None:
    os.makedirs(os.path.dirname(path_jpg), exist_ok=True)
    try:
        from PIL import Image
        Image.fromarray(rgb_u8, mode="RGB").save(path_jpg, format="JPEG", quality=quality, subsampling=0)
        return
    except Exception:
        pass
    h, w, _ = rgb_u8.shape
    srgb = rgb_u8[::-1, :, :].astype(np.float32) / 255.0
    lin = np.where(srgb <= 0.04045, srgb / 12.92, np.power((srgb + 0.055) / 1.055, 2.4))
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = lin
    img = bpy.data.images.new("_tmp_mil4_jpg", width=w, height=h, alpha=False)
    img.pixels.foreach_set(rgba.reshape(-1))
    sc = bpy.context.scene
    old_vt, old_exp = sc.view_settings.view_transform, sc.view_settings.exposure
    old_fmt, old_q = sc.render.image_settings.file_format, sc.render.image_settings.quality
    try:
        sc.view_settings.view_transform = "Standard"
        try:
            sc.view_settings.look = "None"
        except Exception:
            pass
        sc.view_settings.exposure = 0.0
        sc.render.image_settings.file_format = "JPEG"
        sc.render.image_settings.quality = quality
        img.save_render(path_jpg, scene=sc)
    finally:
        sc.view_settings.view_transform = old_vt
        sc.view_settings.exposure = old_exp
        sc.render.image_settings.file_format = old_fmt
        sc.render.image_settings.quality = old_q
        bpy.data.images.remove(img)


# ==============================================================================================
# Scene, Camera, Lighting & Atmospheric Haze Helpers (NVIDIA L4 OptiX Tuned!)
# ==============================================================================================
def clear_scene_keep_caches(scene: bpy.types.Scene) -> None:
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


def configure_render(
    scene: bpy.types.Scene,
    width: int = 1600,
    height: int = 900,
    samples: int = 96,
    exposure: float = 0.06,
) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.014
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 4.0
    scene.cycles.volume_max_steps = 24
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 24.0) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("Mil4Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.12
    cam_data.clip_end = 6000.0
    cam_obj = bpy.data.objects.new("Mil4Cam", cam_data)
    cam_obj.location = Vector(eye)
    cam_obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


def add_light(
    collection: bpy.types.Collection,
    name: str,
    ltype: str,
    loc,
    energy: float,
    color=(1.0, 1.0, 1.0),
    rot_deg=(0.0, 0.0, 0.0),
    size: float = 1.0,
    size_y: float | None = None,
    angle_deg: float = 1.6,
    spot_deg: float = 82.0,
    spot_blend: float = 0.50,
    hide_glossy: bool = False,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type=ltype)
    ldata.energy = energy
    ldata.color = color
    if ltype == "AREA":
        if size_y is not None:
            ldata.shape = "RECTANGLE"
            ldata.size = size
            ldata.size_y = size_y
        else:
            ldata.size = size
    elif ltype == "POINT":
        ldata.shadow_soft_size = size
    elif ltype == "SPOT":
        ldata.shadow_soft_size = size
        ldata.spot_size = math.radians(spot_deg)
        ldata.spot_blend = spot_blend
    elif ltype == "SUN":
        ldata.angle = math.radians(angle_deg)
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = Vector(loc)
    lobj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    if hide_glossy:
        lobj.visible_camera = False
        lobj.visible_glossy = False
        lobj.visible_transmission = False
    collection.objects.link(lobj)
    return lobj


def aim_light(obj: bpy.types.Object, target) -> None:
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def set_atmospheric_world(
    scene: bpy.types.Scene,
    horizon_rgb: tuple[float, float, float],
    zenith_rgb: tuple[float, float, float],
    ground_rgb: tuple[float, float, float],
    strength: float = 0.85,
) -> None:
    world = bpy.data.worlds.new("Mil4World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*ground_rgb, 1.0)
    e1 = ramp.color_ramp.elements.new(0.42)
    e1.color = (*horizon_rgb, 1.0)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (*zenith_rgb, 1.0)

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.25
    mr.inputs["From Max"].default_value = 0.62
    mr.clamp = True
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_mist_box(
    collection: bpy.types.Collection,
    center=(0.0, 50.0, 18.0),
    size=(1800.0, 1800.0, 280.0),
    color=(0.56, 0.72, 0.88),
    density: float = 0.00034,
    anisotropy: float = 0.58,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    mesh = bpy.data.meshes.new("MIL4_MistBox")
    bm.to_mesh(mesh)
    bm.free()
    mat = bpy.data.materials.new("MIL4_MistMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vs = nt.nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Color"].default_value = (*color, 1.0)
    vs.inputs["Density"].default_value = density
    vs.inputs["Anisotropy"].default_value = anisotropy
    nt.links.new(vs.outputs["Volume"], out.inputs["Volume"])
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("MIL4_MistBox", mesh)
    obj.location = Vector(center)
    obj.scale = Vector(size)
    collection.objects.link(obj)
    return obj


# ==============================================================================================
# Cinematic Lighting Rigs per Shot / Biome
# ==============================================================================================
def setup_citadel_lighting(scene: bpy.types.Scene, lcol: bpy.types.Collection, biome: str = "vesper") -> None:
    if biome == "vesper":
        # Dramatic Star Citizen Sherman twilight break: deep cobalt alpine zenith + warm golden horizon rim!
        set_atmospheric_world(
            scene,
            horizon_rgb=(0.44, 0.48, 0.56),
            zenith_rgb=(0.032, 0.068, 0.145),
            ground_rgb=(0.08, 0.12, 0.18),
            strength=0.88,
        )
        # Low-angle golden-amber raking sun carving deep sculptural relief across huge 320m monoliths & snowy cliffs!
        sun = add_light(lcol, "Sun_ShermanGold", "SUN", (-280, -180, 145), energy=5.2, color=(1.00, 0.80, 0.56), angle_deg=1.3)
        aim_light(sun, (20.0, 50.0, 20.0))
        # Cool alpine sky bounce fill lifting dark gunmetal truss detail cleanly!
        fill = add_light(lcol, "Sun_AlpineFill", "SUN", (260, -120, 160), energy=1.35, color=(0.50, 0.76, 1.00), angle_deg=6.0)
        aim_light(fill, (-40.0, 40.0, 10.0))

        # Concentrated cinematic practical glow inside the 46m Central Hangar Trench & under cantilevered arms!
        add_light(lcol, "Trench_Cyan", "AREA", (0.0, 32.0, 14.5), energy=520000.0, color=(0.18, 0.88, 1.00), size=28.0, size_y=46.0)
        add_light(lcol, "Trench_WarmCore", "POINT", (0.0, 48.0, 10.0), energy=340000.0, color=(1.00, 0.72, 0.36), size=9.0)
        for ax in (-102.0, +102.0):
            add_light(lcol, f"ArmKey_{ax}", "POINT", (ax, -76.0, 16.0), energy=220000.0, color=(0.82, 0.92, 1.00), size=10.0)
            add_light(lcol, f"UnderTruss_{ax}", "POINT", (ax, -78.0, -14.0), energy=300000.0, color=(0.14, 0.82, 1.00), size=14.0)
        add_light(lcol, "Monolith_Rim", "AREA", (0.0, 68.0, 76.0), energy=210000.0, color=(0.74, 0.88, 1.00), rot_deg=(46, 0, 0), size=64.0, size_y=32.0)
        add_mist_box(lcol, center=(0.0, 60.0, 16.0), size=(1900.0, 1900.0, 290.0), color=(0.56, 0.70, 0.84), density=0.00030, anisotropy=0.58)
    elif biome == "pelagos":
        # Stormy North-Atlantic ocean twilight break + crisp cyan naval floodlights!
        set_atmospheric_world(
            scene,
            horizon_rgb=(0.14, 0.28, 0.42),
            zenith_rgb=(0.018, 0.044, 0.088),
            ground_rgb=(0.016, 0.034, 0.056),
            strength=0.90,
        )
        sun = add_light(lcol, "Sun_StormBreak", "SUN", (-260, -160, 130), energy=3.8, color=(0.68, 0.88, 1.00), angle_deg=2.4)
        aim_light(sun, (10.0, 40.0, 20.0))
        fill = add_light(lcol, "Sun_SeaFill", "SUN", (240, -120, 150), energy=1.2, color=(0.36, 0.68, 0.92), angle_deg=7.0)
        aim_light(fill, (-20.0, 40.0, 10.0))
        add_light(lcol, "Trench_Cyan", "AREA", (0.0, 32.0, 14.5), energy=680000.0, color=(0.08, 0.94, 1.00), size=30.0, size_y=48.0)
        for ax in (-102.0, 0.0, +102.0):
            add_light(lcol, f"OceanFlood_{ax}", "POINT", (ax, -80.0, -16.0), energy=540000.0, color=(0.08, 0.94, 1.00), size=14.0)
            add_light(lcol, f"DeckFlood_{ax}", "POINT", (ax, -72.0, 18.0), energy=280000.0, color=(0.74, 0.94, 1.00), size=10.0)
        add_light(lcol, "Tower_Cyan", "POINT", (0.0, 86.0, 74.0), energy=560000.0, color=(0.24, 0.86, 1.00), size=20.0)
        add_mist_box(lcol, center=(0.0, 60.0, 10.0), size=(1900.0, 1900.0, 250.0), color=(0.20, 0.46, 0.64), density=0.00038, anisotropy=0.52)
    elif biome == "cinder":
        # Smoldering volcanic obsidian caldera dusk + dramatic warm-amber rim sun + molten under-glow!
        set_atmospheric_world(
            scene,
            horizon_rgb=(0.36, 0.14, 0.06),
            zenith_rgb=(0.042, 0.018, 0.016),
            ground_rgb=(0.06, 0.022, 0.012),
            strength=0.82,
        )
        sun = add_light(lcol, "Sun_EmberRim", "SUN", (-280, -170, 135), energy=4.2, color=(1.00, 0.68, 0.36), angle_deg=2.0)
        aim_light(sun, (20.0, 50.0, 20.0))
        fill = add_light(lcol, "Sun_AshFill", "SUN", (240, -100, 140), energy=1.05, color=(0.68, 0.44, 0.34), angle_deg=7.0)
        aim_light(fill, (-20.0, 40.0, 15.0))
        add_light(lcol, "Trench_Amber", "AREA", (0.0, 32.0, 14.5), energy=640000.0, color=(1.00, 0.50, 0.10), size=30.0, size_y=48.0)
        for ax in (-102.0, 0.0, +102.0):
            add_light(lcol, f"MagmaUp_{ax}", "POINT", (ax, -78.0, -30.0), energy=680000.0, color=(1.00, 0.34, 0.04), size=20.0)
            add_light(lcol, f"DeckAmber_{ax}", "POINT", (ax, -72.0, 18.0), energy=300000.0, color=(1.00, 0.72, 0.34), size=10.0)
        add_light(lcol, "Tower_Ember", "POINT", (0.0, 86.0, 76.0), energy=520000.0, color=(1.00, 0.56, 0.18), size=20.0)
        add_mist_box(lcol, center=(0.0, 60.0, 10.0), size=(1900.0, 1900.0, 250.0), color=(0.54, 0.24, 0.10), density=0.00040, anisotropy=0.48)


def setup_scale_shot_lighting(scene: bpy.types.Scene, lcol: bpy.types.Collection) -> None:
    """Dramatic Star Citizen Ref-#2 moody alpine rim sun + overhead canopy floods + under-truss grazing light!"""
    set_atmospheric_world(
        scene,
        horizon_rgb=(0.44, 0.52, 0.62),
        zenith_rgb=(0.055, 0.10, 0.19),
        ground_rgb=(0.10, 0.14, 0.20),
        strength=0.95,
    )
    sun = add_light(lcol, "ScaleSun", "SUN", (-140, -120, 88), energy=4.8, color=(1.00, 0.84, 0.62), angle_deg=1.4)
    aim_light(sun, (24.0, 12.0, 4.0))
    fill = add_light(lcol, "ScaleSkyFill", "SUN", (120, -80, 110), energy=1.15, color=(0.54, 0.78, 1.00), angle_deg=7.0)
    aim_light(fill, (0.0, 10.0, 4.0))
    # Overhead micro_kit hangar roof floods casting moody pools across Wyvern & dark wet-slate deck!
    add_light(lcol, "CanopyFloodCool", "AREA", (2.0, -2.0, 9.8), energy=12000.0, color=(0.82, 0.94, 1.00), size=12.0, size_y=10.0)
    add_light(lcol, "CanopyFloodWarm", "AREA", (8.0, 10.0, 9.8), energy=9000.0, color=(1.00, 0.78, 0.46), size=10.0, size_y=8.0)
    # Side grazing highlight revealing every dark-gunmetal Warren truss, gusset & pipe manifold under the adjacent arm!
    sp = add_light(lcol, "UnderTrussGraze", "AREA", (24.0, -18.0, 1.8), energy=26000.0, color=(0.48, 0.82, 1.00), size=16.0, size_y=8.0)
    aim_light(sp, (42.0, 4.0, 3.8))
    # Sculptural key rim on foreground hero Wyvern V4.5 cockpit & intake ducts
    wk = add_light(lcol, "WyvernHeroKey", "AREA", (-9.0, -12.0, 4.8), energy=8500.0, color=(0.94, 0.96, 1.00), size=5.5, size_y=3.5)
    aim_light(wk, (3.2, 2.5, 2.2))
    add_mist_box(lcol, center=(46.0, 34.0, 12.0), size=(980.0, 980.0, 220.0), color=(0.58, 0.72, 0.86), density=0.00030, anisotropy=0.58)


def setup_hangar_interior_lighting(scene: bpy.types.Scene, lcol: bpy.types.Collection) -> None:
    """Soaring 16m Capital Hangar Bay: moody steel-blue vault + crisp Wyvern rim + BRIGHT misty hangar mouth!"""
    set_atmospheric_world(
        scene,
        horizon_rgb=(0.50, 0.62, 0.76),
        zenith_rgb=(0.06, 0.12, 0.22),
        ground_rgb=(0.14, 0.20, 0.28),
        strength=1.18,
    )
    # Dramatic twilight alpine sun pouring right through the open hangar mouth (Y=+40m) onto the Wyvern & deck!
    sun = add_light(lcol, "Sun_ThroughMouth", "SUN", (-60, 160, 72), energy=5.0, color=(1.00, 0.86, 0.66), angle_deg=1.6)
    aim_light(sun, (0.0, 18.0, 2.0))
    # High-bay hangar ceiling fixtures along the 16m vault (rich contrast on wet-slate deck & Wyvern fuselage!)
    for ly, col_rgb, en in (
        (-2.0, (0.72, 0.88, 1.00), 10000.0),
        (10.0, (0.86, 0.94, 1.00), 15000.0),
        (22.0, (0.94, 0.96, 1.00), 17000.0),
        (34.0, (0.64, 0.90, 1.00), 14000.0),
    ):
        add_light(lcol, f"HangarVault_{ly}", "AREA", (0.0, ly, 13.6), energy=en, color=col_rgb, size=8.5, size_y=5.5)
    # Warm architectural task highlights on left console & right catwalk stairs
    add_light(lcol, "ConsoleKey", "AREA", (-5.5, -1.2, 4.2), energy=2600.0, color=(1.00, 0.82, 0.56), size=3.2, size_y=2.2)
    add_light(lcol, "CatwalkWarm", "POINT", (8.2, 6.0, 3.0), energy=2600.0, color=(1.00, 0.74, 0.40), size=1.4)
    add_light(lcol, "CatwalkUpper", "POINT", (8.6, 14.0, 6.2), energy=2200.0, color=(0.76, 0.90, 1.00), size=1.5)
    # Soft side rim key illuminating the sculpted Wyvern V4.5 fuselage, cockpit & wing nacelles
    wk = add_light(lcol, "WyvernKey", "AREA", (-6.2, 12.0, 5.2), energy=8200.0, color=(0.94, 0.97, 1.00), size=6.0, size_y=3.2)
    aim_light(wk, (0.4, 18.8, 2.4))
    # Crisp exterior hangar-apron floodlight + subtle mist box outside (Y > +46m) so runway, lasers & alpine peaks gleam clearly!
    add_light(lcol, "ExtMouthGlow", "AREA", (0.0, 66.0, 22.0), energy=240000.0, color=(0.72, 0.88, 1.00), size=32.0, size_y=32.0, hide_glossy=True)
    add_mist_box(lcol, center=(0.0, 220.0, 18.0), size=(1100.0, 340.0, 220.0), color=(0.64, 0.78, 0.92), density=0.00028, anisotropy=0.62)


def setup_warroom_interior_lighting(scene: bpy.types.Scene, lcol: bpy.types.Collection) -> None:
    """Two-Tier Fleet Command War Room: moody dark-slate interior + blazing 3D holo + crystal-clear exterior view!"""
    set_atmospheric_world(
        scene,
        horizon_rgb=(0.44, 0.54, 0.66),
        zenith_rgb=(0.05, 0.10, 0.20),
        ground_rgb=(0.12, 0.18, 0.26),
        strength=1.15,
    )
    sun = add_light(lcol, "Sun_WarRoomExt", "SUN", (-140, 160, 110), energy=5.2, color=(1.00, 0.84, 0.60), angle_deg=1.5)
    aim_light(sun, (0.0, 60.0, -10.0))
    # ALL interior & exterior practical lights set hide_glossy=True so ZERO round/square glare artifacts appear on panoramic glass!
    for cx in (-4.4, 4.4):
        for cy in (-2.4, 3.6):
            add_light(
                lcol, f"WR_Ceil_{cx}_{cy}", "AREA", (cx, cy, 7.05),
                energy=2400.0, color=(0.82, 0.92, 1.00), size=3.4, size_y=3.4, hide_glossy=True,
            )
    add_light(lcol, "HoloGlow", "POINT", (0.35, 1.55, 2.05), energy=720.0, color=(0.12, 0.90, 1.00), size=0.95, hide_glossy=True)
    add_light(lcol, "WR_LeftWarm", "POINT", (-6.2, 2.0, 3.2), energy=1450.0, color=(1.00, 0.78, 0.46), size=1.4, hide_glossy=True)
    add_light(lcol, "WR_MezzLight", "POINT", (7.4, 2.4, 5.4), energy=1650.0, color=(0.84, 0.94, 1.00), size=1.4, hide_glossy=True)
    add_light(lcol, "ExtRunwayKey", "AREA", (0.0, 66.0, 10.0), energy=360000.0, color=(0.76, 0.90, 1.00), size=34.0, size_y=34.0, hide_glossy=True)
    add_light(lcol, "ExtSideArmKey", "POINT", (-72.0, 74.0, 12.0), energy=260000.0, color=(0.24, 0.88, 1.00), size=12.0, hide_glossy=True)
    add_mist_box(lcol, center=(0.0, 290.0, 0.0), size=(1400.0, 520.0, 260.0), color=(0.60, 0.74, 0.88), density=0.00032, anisotropy=0.60)


def setup_outpost_lighting(scene: bpy.types.Scene, lcol: bpy.types.Collection) -> None:
    """Gritty alpine twilight break illuminating the compact 65m Frontier Forward Outpost!"""
    set_atmospheric_world(
        scene,
        horizon_rgb=(0.48, 0.50, 0.58),
        zenith_rgb=(0.036, 0.075, 0.16),
        ground_rgb=(0.09, 0.13, 0.19),
        strength=0.92,
    )
    sun = add_light(lcol, "OutpostSun", "SUN", (-180, -140, 82), energy=5.4, color=(1.00, 0.78, 0.52), angle_deg=1.4)
    aim_light(sun, (0.0, 8.0, 4.0))
    fill = add_light(lcol, "OutpostFill", "SUN", (160, -90, 110), energy=1.25, color=(0.52, 0.78, 1.00), angle_deg=6.5)
    aim_light(fill, (-4.0, 6.0, 2.0))
    # Practical warm amber & crisp cyan outpost pad/bunker floodlights!
    sp1 = add_light(lcol, "PadFloodA", "SPOT", (-2.2, 4.0, 6.5), energy=42000.0, color=(0.84, 0.94, 1.00), size=1.4, spot_deg=86.0)
    aim_light(sp1, (-14.2, -7.8, 0.5))
    sp2 = add_light(lcol, "BunkerFlood", "SPOT", (6.0, 2.0, 8.5), energy=28000.0, color=(1.00, 0.80, 0.48), size=1.2, spot_deg=82.0)
    aim_light(sp2, (8.0, 12.0, 3.0))
    add_light(lcol, "PadUnderGlow", "POINT", (-14.0, -16.0, -4.5), energy=18000.0, color=(0.14, 0.86, 1.00), size=2.4)
    add_light(lcol, "FuelYardGlow", "POINT", (-10.0, 16.0, 4.5), energy=12000.0, color=(1.00, 0.68, 0.30), size=1.8)
    add_mist_box(lcol, center=(0.0, 60.0, 12.0), size=(1200.0, 1200.0, 240.0), color=(0.58, 0.72, 0.86), density=0.00038, anisotropy=0.58)


# ==============================================================================================
# Individual Render Entrypoints (All 1600x900, L4 OptiX samples=96!)
# ==============================================================================================
def render_1_wide_hero(mk_cache, palettes, wyverns, samples: int) -> dict[str, Any]:
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_caches(sc)
    _, st = m4.compose_sherman_citadel_v4(sc, mk_cache, palettes, wyverns, biome="vesper", include_environment=True)
    lcol = bpy.data.collections.new("HeroLights")
    sc.collection.children.link(lcol)
    setup_citadel_lighting(sc, lcol, biome="vesper")
    configure_render(sc, width=1600, height=900, samples=samples, exposure=0.02)
    set_camera(sc, eye=(-244.0, -276.0, 108.0), target=(10.0, 36.0, 18.0), lens=23.5)
    out = os.path.join(OUT_DIR, "mil4_1_sherman_citadel_wide_hero.jpg")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    st["elapsed_s"] = round(time.time() - t0, 2)
    print(f"[preview_military_v4] [1/6] Saved {out} in {st['elapsed_s']}s | {st}", flush=True)
    return st


def render_2_cantilever_scale(mk_cache, palettes, wyverns, samples: int) -> dict[str, Any]:
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_caches(sc)
    _, st = m4.compose_cantilever_scale_v4(sc, mk_cache, palettes, wyverns, biome="vesper")
    lcol = bpy.data.collections.new("ScaleLights")
    sc.collection.children.link(lcol)
    setup_scale_shot_lighting(sc, lcol)
    configure_render(sc, width=1600, height=900, samples=samples, exposure=0.04)
    set_camera(sc, eye=(-11.5, -18.5, 4.4), target=(26.0, 10.0, 5.4), lens=21.5)
    out = os.path.join(OUT_DIR, "mil4_2_cantilever_undertruss_wyvern_scale.jpg")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    st["elapsed_s"] = round(time.time() - t0, 2)
    print(f"[preview_military_v4] [2/6] Saved {out} in {st['elapsed_s']}s | {st}", flush=True)
    return st


def render_3_hangar_interior(mk_cache, palettes, wyverns, samples: int) -> dict[str, Any]:
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_caches(sc)
    _, st = m4.compose_navigable_hangar_interior_v4(sc, mk_cache, palettes, wyverns)
    lcol = bpy.data.collections.new("HangarLights")
    sc.collection.children.link(lcol)
    setup_hangar_interior_lighting(sc, lcol)
    configure_render(sc, width=1600, height=900, samples=samples, exposure=0.04)
    set_camera(sc, eye=(-5.6, -5.8, 2.55), target=(0.8, 24.0, 4.8), lens=19.5)
    out = os.path.join(OUT_DIR, "mil4_3_navigable_hangar_interior.jpg")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    st["elapsed_s"] = round(time.time() - t0, 2)
    print(f"[preview_military_v4] [3/6] Saved {out} in {st['elapsed_s']}s | {st}", flush=True)
    return st


def render_4_warroom_interior(mk_cache, palettes, wyverns, samples: int) -> dict[str, Any]:
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_caches(sc)
    _, st = m4.compose_warroom_interior_v4(sc, mk_cache, palettes, wyverns)
    lcol = bpy.data.collections.new("WarRoomLights")
    sc.collection.children.link(lcol)
    setup_warroom_interior_lighting(sc, lcol)
    configure_render(sc, width=1600, height=900, samples=samples, exposure=0.06)
    set_camera(sc, eye=(-3.4, -5.2, 2.75), target=(0.55, 7.8, 1.72), lens=18.2)
    out = os.path.join(OUT_DIR, "mil4_4_warroom_command_interior.jpg")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    st["elapsed_s"] = round(time.time() - t0, 2)
    print(f"[preview_military_v4] [4/6] Saved {out} in {st['elapsed_s']}s | {st}", flush=True)
    return st


def render_5_biomes_split(mk_cache, palettes, wyverns, samples: int) -> dict[str, Any]:
    t0 = time.time()
    sheet_w, sheet_h = 1600, 900
    header_h = 56
    half_w = 796
    panel_h = sheet_h - header_h
    divider_w = sheet_w - 2 * half_w

    canvas = np.full((sheet_h, sheet_w, 3), (10, 14, 20), dtype=np.uint8)
    canvas[header_h - 2:header_h, :half_w] = (34, 212, 252)
    canvas[header_h - 2:header_h, half_w + divider_w:] = (255, 118, 34)
    draw_text(canvas, "PELAGOS STORMY OCEAN NAVAL CITADEL (V4 MICRO-KIT + MONOLITHS)", 14, 12, scale=2, color=(138, 232, 255))
    draw_text(canvas, "550M CARRIER ARMS + 64M PIERS OVER CHOPPY STORM SWELLS + CYAN FLOODS", 14, 36, scale=1, color=(166, 204, 226))
    draw_text(canvas, "CINDER VOLCANIC OBSIDIAN FORTRESS (V4 MICRO-KIT + MONOLITHS)", half_w + divider_w + 14, 12, scale=2, color=(255, 178, 98))
    draw_text(canvas, "CHARRED OBSIDIAN MONOLITHS OVER MOLTEN MAGMA VEINS + AMBER BEACONS", half_w + divider_w + 14, 36, scale=1, color=(226, 178, 142))

    sc = bpy.context.scene
    stats_out: dict[str, Any] = {}
    with tempfile.TemporaryDirectory() as tmpdir:
        for side_idx, (biome, eye, target, exp) in enumerate((
            ("pelagos", (-234.0, -264.0, 88.0), (10.0, 32.0, 10.0), 0.16),
            ("cinder",  (-234.0, -264.0, 92.0), (10.0, 32.0, 12.0), 0.12),
        )):
            clear_scene_keep_caches(sc)
            _, st = m4.compose_sherman_citadel_v4(sc, mk_cache, palettes, wyverns, biome=biome, include_environment=True)
            stats_out[biome] = st
            lcol = bpy.data.collections.new(f"BiomeLights_{biome}")
            sc.collection.children.link(lcol)
            setup_citadel_lighting(sc, lcol, biome=biome)
            configure_render(sc, width=half_w, height=panel_h, samples=samples, exposure=exp)
            set_camera(sc, eye=eye, target=target, lens=23.0)
            tmp_png = os.path.join(tmpdir, f"mil4_{biome}.png")
            sc.render.image_settings.file_format = "PNG"
            sc.render.filepath = tmp_png
            bpy.ops.render.render(write_still=True)
            panel = read_image_u8(tmp_png)
            x0 = 0 if side_idx == 0 else (half_w + divider_w)
            canvas[header_h:header_h + panel_h, x0:x0 + half_w] = panel

    canvas[header_h:, half_w:half_w + divider_w] = (28, 34, 44)
    out = os.path.join(OUT_DIR, "mil4_5_pelagos_ocean_and_cinder_obsidian.jpg")
    save_rgb_jpeg(out, canvas)
    dt = round(time.time() - t0, 2)
    print(f"[preview_military_v4] [5/6] Saved {out} in {dt}s", flush=True)
    return {"elapsed_s": dt, "biomes": stats_out}


def render_6_frontier_outpost(mk_cache, palettes, wyverns, samples: int) -> dict[str, Any]:
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_caches(sc)
    _, st = m4.compose_frontier_forward_outpost_v4(sc, mk_cache, palettes, wyverns, biome="vesper")
    lcol = bpy.data.collections.new("OutpostLights")
    sc.collection.children.link(lcol)
    setup_outpost_lighting(sc, lcol)
    configure_render(sc, width=1600, height=900, samples=samples, exposure=0.06)
    set_camera(sc, eye=(-54.0, -48.0, 14.2), target=(0.0, 12.0, 5.8), lens=23.5)
    out = os.path.join(OUT_DIR, "mil4_6_frontier_forward_outpost.jpg")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    st["elapsed_s"] = round(time.time() - t0, 2)
    print(f"[preview_military_v4] [6/6] Saved {out} in {st['elapsed_s']}s | {st}", flush=True)
    return st


# ==============================================================================================
# Main Pipeline
# ==============================================================================================
def main() -> None:
    parser = argparse.ArgumentParser(description="Render Military Citadel v4 on NVIDIA L4 OptiX GPU.")
    parser.add_argument("--samples", type=int, default=96)
    parser.add_argument("--only", type=str, default="", help="Comma-separated render IDs (1..6)")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(argv)
    only_set = {s.strip() for s in args.only.split(",") if s.strip()} if args.only else {"1", "2", "3", "4", "5", "6"}

    t_all = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    print("[preview_military_v4] Building 50-part micro_kit cache + Military v4 macro monolith hulls...", flush=True)
    t0 = time.time()
    palettes = m4.build_mil4_palettes()
    mk_cache = mk.build_micro_kit_cache(palettes["vesper"], export_dir=None, verbose=False)
    m4.build_mil4_macro_and_addon_cache(mk_cache, palettes["vesper"])
    for m in mk_cache.values():
        m.use_fake_user = True
    unique_tris = sum(mk._mesh_tri_count(m) for m in mk_cache.values())
    print(
        f"[preview_military_v4] Cache ready: {len(mk_cache)} meshes ({unique_tris:,d} unique tris) in {time.time() - t0:.1f}s",
        flush=True,
    )

    wyverns = m4.WyvernFleetCache()

    manifest: dict[str, Any] = {
        "kit": "military_v4",
        "total_cached_meshes": len(mk_cache),
        "unique_tris": unique_tris,
        "samples": args.samples,
        "renders": {},
    }

    if "1" in only_set:
        manifest["renders"]["mil4_1_sherman_citadel_wide_hero.jpg"] = render_1_wide_hero(mk_cache, palettes, wyverns, args.samples)
    if "2" in only_set:
        manifest["renders"]["mil4_2_cantilever_undertruss_wyvern_scale.jpg"] = render_2_cantilever_scale(mk_cache, palettes, wyverns, args.samples)
    if "3" in only_set:
        manifest["renders"]["mil4_3_navigable_hangar_interior.jpg"] = render_3_hangar_interior(mk_cache, palettes, wyverns, args.samples)
    if "4" in only_set:
        manifest["renders"]["mil4_4_warroom_command_interior.jpg"] = render_4_warroom_interior(mk_cache, palettes, wyverns, args.samples)
    if "5" in only_set:
        manifest["renders"]["mil4_5_pelagos_ocean_and_cinder_obsidian.jpg"] = render_5_biomes_split(mk_cache, palettes, wyverns, args.samples)
    if "6" in only_set:
        manifest["renders"]["mil4_6_frontier_forward_outpost.jpg"] = render_6_frontier_outpost(mk_cache, palettes, wyverns, args.samples)

    manifest["total_elapsed_s"] = round(time.time() - t_all, 2)
    mpath = os.path.join(OUT_DIR, "military_v4_manifest.json")
    with open(mpath, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    print(f"[preview_military_v4] ALL DONE in {manifest['total_elapsed_s']}s -> {OUT_DIR}", flush=True)


if __name__ == "__main__":
    main()
