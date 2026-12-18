"""Cloud Cycles 6-Shot Cinematic Render Driver for `starport_town` (100% `micro_kit`-Assembled!).

Run on AWS NVIDIA L4 GPU (`Tools/cloud_gpu.py`) or 96-core CPU (`Tools/cloud_blender.py`):
    python3 Tools/cloud_blender.py blender Tools/blender/loc_kit/preview_starport_town.py \
      --sync-in SourceAssets/pbr_library/decals \
      --sync-in SourceAssets/generated/ship_v4/ship.glb \
      --sync-out SourceAssets/generated/loc_kit/starport_town

Outputs 6 high-res 1600x900 Cycles beauty JPEGs into SourceAssets/generated/loc_kit/starport_town/:
  1. st_1_building_archetypes_sheet.jpg          (2x3 studio showcase of 6 distinct 100% micro_kit buildings)
  2. st_2_arden_town_wide_hero.jpg               (Arden Meridian Crossing golden-hour wide hero vista + Wyvern)
  3. st_3_main_promenade_eyelevel.jpg            (Eye-level walking down Main Street toward 32m Tower)
  4. st_4_navigable_customs_hall_interior.jpg    (Inside 100% micro_kit Navigable Customs & Trade Exchange Hall)
  5. st_5_navigable_mechanic_hangar_interior.jpg (Inside 100% micro_kit Mechanic Hangar framing Wyvern outside)
  6. st_6_biome_variants_compare.jpg             (Kharis Desert Starport [L] vs Vesper Arctic Twilight [R])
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
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import starport_town_composer as stc  # noqa: E402

OUT_DIR = stc.OUT_DIR


# ===========================================================================
# 1. Crisp 5x7 Bitmap Text & Composite Image Utilities (Zero External Deps)
# ===========================================================================

_FONT_5X7: dict[str, list[str]] = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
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
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ",": ["00000", "00000", "00000", "00000", "00100", "00100", "01000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "|": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    "%": ["11001", "11010", "00010", "00100", "01000", "01011", "10011"],
    "'": ["00100", "00100", "00000", "00000", "00000", "00000", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_rect(img: np.ndarray, x0: int, y0: int, x1: int, y1: int, col: tuple[int, int, int]) -> None:
    h, w, _ = img.shape
    cx0, cx1 = max(0, min(w, int(x0))), max(0, min(w, int(x1)))
    cy0, cy1 = max(0, min(h, int(y0))), max(0, min(h, int(y1)))
    if cx1 > cx0 and cy1 > cy0:
        img[cy0:cy1, cx0:cx1] = col


def draw_text(img: np.ndarray, text: str, x0: int, y0: int, scale: int = 2, col: tuple[int, int, int] = (238, 244, 250)) -> None:
    h, w, _ = img.shape
    cx = int(x0)
    for ch in text.upper():
        glyph = _FONT_5X7.get(ch, _FONT_5X7[" "])
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == "1":
                    px0 = cx + rx * scale
                    py0 = int(y0) + ry * scale
                    px1 = min(w, px0 + scale)
                    py1 = min(h, py0 + scale)
                    if px0 >= 0 and py0 >= 0 and px1 > px0 and py1 > py0:
                        img[py0:py1, px0:px1] = col
        cx += 6 * scale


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
    img = bpy.data.images.new("_tmp_st_jpg", width=w, height=h, alpha=False)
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


def read_image_u8(filepath: str) -> np.ndarray:
    img = bpy.data.images.load(filepath, check_existing=False)
    w, h = img.size[0], img.size[1]
    pix = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(pix)
    bpy.data.images.remove(img)
    arr = pix.reshape(h, w, 4)[::-1, :, :3]
    return np.clip(np.round(arr * 255.0), 0, 255).astype(np.uint8)


def render_to_u8(scene: bpy.types.Scene) -> np.ndarray:
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        tmp = tf.name
    old_fmt = scene.render.image_settings.file_format
    try:
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        return read_image_u8(tmp)
    finally:
        scene.render.image_settings.file_format = old_fmt
        if os.path.exists(tmp):
            os.remove(tmp)


# ===========================================================================
# 2. Scene, Camera, Lighting & Atmospheric Haze Utilities
# ===========================================================================

def clear_scene_keep_cache(scene: bpy.types.Scene) -> None:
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
    width: int = 1600,
    height: int = 900,
    samples: int = 64,
    exposure: float = 0.05,
    look: str = "AgX - Medium High Contrast",
) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.018
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_max_steps = 32
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = look
    except Exception:
        pass


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 28.0) -> bpy.types.Object:
    cd = bpy.data.cameras.new("STCam")
    cd.lens = lens
    cd.clip_start = 0.1
    cd.clip_end = 4000.0
    co = bpy.data.objects.new("STCam", cd)
    co.location = Vector(eye)
    co.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(co)
    scene.camera = co
    return co


def add_light(
    col: bpy.types.Collection,
    name: str,
    ltype: str,
    loc,
    energy: float,
    color=(1.0, 1.0, 1.0),
    rot_deg=(0.0, 0.0, 0.0),
    size: float = 1.0,
    size_y: float | None = None,
    spot_deg: float = 72.0,
    spot_blend: float = 0.45,
    angle_deg: float = 1.6,
    aim_at=None,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy = energy
    ld.color = color
    if ltype == "AREA":
        if size_y is not None:
            ld.shape = "RECTANGLE"
            ld.size = size
            ld.size_y = size_y
        else:
            ld.size = size
    elif ltype == "POINT":
        ld.shadow_soft_size = size
    elif ltype == "SPOT":
        ld.shadow_soft_size = size
        ld.spot_size = math.radians(spot_deg)
        ld.spot_blend = spot_blend
    elif ltype == "SUN":
        ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    lo.location = Vector(loc)
    if aim_at is not None:
        lo.rotation_euler = (Vector(aim_at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    else:
        lo.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(lo)
    return lo


def set_gradient_world(
    scene: bpy.types.Scene,
    horizon: tuple[float, float, float],
    zenith: tuple[float, float, float],
    ground: tuple[float, float, float],
    strength: float = 0.85,
) -> None:
    world = bpy.data.worlds.new("STWorld")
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
    mr.inputs["From Min"].default_value = -0.05
    mr.inputs["From Max"].default_value = 0.52
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*ground, 1.0)
    e1 = ramp.color_ramp.elements.new(0.20)
    e1.color = (*horizon, 1.0)
    ramp.color_ramp.elements[1].position = 0.92
    ramp.color_ramp.elements[1].color = (*zenith, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_atmo_mist_box(
    col: bpy.types.Collection,
    center=(0.0, 10.0, 35.0),
    size=(720.0, 720.0, 160.0),
    color=(0.94, 0.78, 0.56),
    density: float = 0.00055,
    anisotropy: float = 0.58,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    mesh = bpy.data.meshes.new("ST_AtmoMistBox")
    bm.to_mesh(mesh)
    bm.free()
    mat = bpy.data.materials.new("ST_AtmoMistMat")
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
    obj = bpy.data.objects.new("ST_AtmoMistBox", mesh)
    obj.location = Vector(center)
    obj.scale = Vector(size)
    col.objects.link(obj)
    return obj


def add_studio_floor(scene: bpy.types.Scene, z: float = 0.0, size: float = 120.0) -> bpy.types.Object:
    mat = bpy.data.materials.get("ST_StudioFloor")
    if mat is None:
        mat = bpy.data.materials.new("ST_StudioFloor")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.055, 0.062, 0.075, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.40
        bsdf.inputs["Metallic"].default_value = 0.16
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size * 0.5)
    mesh = bpy.data.meshes.new("ST_StudioFloorMesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("ST_StudioFloor", mesh)
    obj.location = Vector((0.0, 0.0, z))
    scene.collection.objects.link(obj)
    return obj


# ===========================================================================
# 3. Planet Biome Lighting Setups (Arden Golden-Hour / Kharis Desert / Vesper Arctic)
# ===========================================================================

def setup_town_lighting(scene: bpy.types.Scene, biome: str = "arden", street_boost: bool = False) -> None:
    lcol = bpy.data.collections.new(f"Lights_{biome}")
    scene.collection.children.link(lcol)

    if biome == "arden":
        # Golden-hour alpine frontier sky: warm apricot-gold horizon, deep azure zenith, raking low gold sun!
        set_gradient_world(
            scene,
            horizon=(0.98, 0.62, 0.32),
            zenith=(0.14, 0.30, 0.56),
            ground=(0.16, 0.14, 0.11),
            strength=0.98,
        )
        # Dramatic golden-hour raking sun (26 deg elevation — clears rolling hills & bathes tower, Wyvern & Main St!)
        add_light(lcol, "ArdenSun", "SUN", (0, 0, 260), energy=5.2, color=(1.00, 0.80, 0.50), rot_deg=(64, 0, -54), angle_deg=1.5)
        add_light(lcol, "ArdenSkyFill", "SUN", (0, 0, 260), energy=1.05, color=(0.56, 0.78, 1.00), rot_deg=(50, 0, 128), angle_deg=6.0)
        add_atmo_mist_box(lcol, center=(0.0, 20.0, 110.0), size=(1400.0, 1400.0, 320.0), color=(0.96, 0.78, 0.54), density=0.00038, anisotropy=0.60)

        if street_boost:
            # Focused warm amber storefront pools tucked under eaves (ZERO blown-out glare on skybridge signage!)
            for y in (-34.0, -24.0, -8.0, 8.0, 22.0, 34.0):
                add_light(lcol, f"PromEaveL_{y}", "POINT", (-6.2, y, 4.1), energy=8200.0, color=(1.00, 0.66, 0.24), size=1.4)
                add_light(lcol, f"PromEaveR_{y}", "POINT", (+6.2, y, 4.1), energy=8200.0, color=(1.00, 0.66, 0.24), size=1.4)
            add_light(lcol, "Tower_BridgeGlow", "POINT", (3.0, 48.0, 23.0), energy=65000.0, color=(0.24, 0.88, 1.00), size=5.0)
        else:
            for y in (-34.0, -18.0, -2.0, 14.0, 28.0):
                add_light(lcol, f"PromWarm_{y}", "POINT", (0.0, y, 5.2), energy=55000.0, color=(1.00, 0.66, 0.26), size=2.4)
            add_light(lcol, "Pad01_HeroFill", "AREA", (54.0, -12.0, 18.0), energy=68000.0, color=(0.94, 0.96, 1.00), rot_deg=(0, 0, 0), size=22.0, size_y=22.0)
            add_light(lcol, "Tower_BridgeGlow", "POINT", (3.0, 48.0, 23.0), energy=85000.0, color=(0.24, 0.88, 1.00), size=5.0)
            add_light(lcol, "Hangar_WarmSpill", "POINT", (36.0, -12.0, 8.0), energy=75000.0, color=(1.00, 0.72, 0.34), size=4.0)

    elif biome == "kharis":
        # Blazing sun-baked desert canyon golden-ochre afternoon + warm desert dust haze!
        set_gradient_world(
            scene,
            horizon=(0.98, 0.68, 0.38),
            zenith=(0.22, 0.38, 0.60),
            ground=(0.28, 0.19, 0.12),
            strength=0.98,
        )
        add_light(lcol, "KharisSun", "SUN", (0, 0, 260), energy=5.6, color=(1.00, 0.82, 0.54), rot_deg=(60, 0, -48), angle_deg=1.8)
        add_light(lcol, "KharisBounce", "SUN", (0, 0, 260), energy=1.05, color=(0.96, 0.66, 0.38), rot_deg=(54, 0, 132), angle_deg=7.0)
        add_atmo_mist_box(lcol, center=(0.0, 20.0, 110.0), size=(1400.0, 1400.0, 320.0), color=(0.94, 0.70, 0.44), density=0.00046, anisotropy=0.62)

        for y in (-34.0, -16.0, 6.0, 26.0):
            add_light(lcol, f"KharisStreet_{y}", "POINT", (0.0, y, 5.2), energy=55000.0, color=(1.00, 0.64, 0.22), size=2.4)
        add_light(lcol, "KharisPad_Key", "AREA", (54.0, -12.0, 18.0), energy=55000.0, color=(1.00, 0.90, 0.74), rot_deg=(0, 0, 0), size=22.0, size_y=22.0)
        add_light(lcol, "KharisTower_Cyan", "POINT", (3.0, 48.0, 23.0), energy=80000.0, color=(0.18, 0.88, 0.96), size=5.0)

    elif biome == "vesper":
        # Crisp deep-cobalt Arctic Twilight sky + low glacial rim sun + BLAZING warm amber promenade & crisp cyan beacons!
        set_gradient_world(
            scene,
            horizon=(0.18, 0.32, 0.54),
            zenith=(0.03, 0.065, 0.16),
            ground=(0.06, 0.10, 0.16),
            strength=0.82,
        )
        add_light(lcol, "VesperSun", "SUN", (0, 0, 260), energy=2.8, color=(0.72, 0.88, 1.00), rot_deg=(68, 0, -52), angle_deg=2.2)
        add_light(lcol, "VesperRim", "SUN", (0, 0, 260), energy=0.85, color=(0.48, 0.72, 1.00), rot_deg=(54, 0, 126), angle_deg=6.0)
        add_atmo_mist_box(lcol, center=(0.0, 20.0, 110.0), size=(1400.0, 1400.0, 320.0), color=(0.38, 0.58, 0.82), density=0.00038, anisotropy=0.52)

        # Intense warm amber frontier town promenade lights glowing warmly on the snow!
        for y in (-36.0, -18.0, 0.0, 18.0, 32.0):
            add_light(lcol, f"VesperAmber_{y}", "POINT", (0.0, y, 5.4), energy=180000.0, color=(1.00, 0.58, 0.14), size=2.6)
        for wx, wy in ((-44.0, -2.0), (-42.0, 22.0), (-48.0, -24.0)):
            add_light(lcol, f"VesperHillAmber_{wy}", "POINT", (wx, wy, 9.0), energy=140000.0, color=(1.00, 0.62, 0.18), size=3.5)
        # Balanced cyan starport landing pads & 32m tower beacons (crisp markings, ZERO white blowout!)
        add_light(lcol, "VesperPad01_Cyan", "AREA", (54.0, -12.0, 18.0), energy=75000.0, color=(0.34, 0.88, 1.00), rot_deg=(0, 0, 0), size=22.0, size_y=22.0)
        add_light(lcol, "VesperPad02_Cyan", "POINT", (60.0, 32.0, 14.0), energy=75000.0, color=(0.24, 0.88, 1.00), size=6.0)
        add_light(lcol, "VesperTower_Cyan", "POINT", (3.0, 48.0, 25.0), energy=160000.0, color=(0.16, 0.92, 1.00), size=6.0)
        add_light(lcol, "VesperHangar_Amber", "POINT", (34.0, -12.0, 8.5), energy=130000.0, color=(1.00, 0.60, 0.16), size=4.0)


# ===========================================================================
# 4. SHOT 1: 2x3 Studio Showcase of 6 Distinct `micro_kit` Town Buildings
# ===========================================================================

def render_shot_1_archetypes_sheet(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    out_path: str,
    samples: int = 48,
) -> dict[str, Any]:
    """1600x900 2x3 studio showcase of 6 distinct Town Buildings assembled 100% from `micro_kit.py`."""
    # Exact 1600x900 layout: header 56px + 2 rows x 3 cols of (512 x 398) tiles with 16px gaps
    W, H = 1600, 900
    header_h = 56
    pad = 16
    tw, th = 512, 398  # 16 + 3*(512+16) = 1600; 56 + 16 + 2*(398+16) = 900!
    canvas = np.full((H, W, 3), (11, 14, 19), dtype=np.uint8)
    draw_rect(canvas, 0, 0, W, header_h, (18, 22, 30))
    draw_rect(canvas, 0, header_h - 3, W, header_h, (242, 166, 62))
    draw_text(canvas, "STARPORT TOWN: 6 BUILDING ARCHETYPES ASSEMBLED 100% FROM MICRO_KIT.PY", 18, 18, scale=2, col=(242, 246, 252))

    configure_cycles(scene, width=tw, height=th, samples=samples, exposure=0.14)
    palettes = stc.build_town_biome_palettes("arden")

    specs = [
        (
            "01 FLIGHT-CONTROL TOWER (32M)",
            lambda asm: stc.build_arch_01_flight_control_tower(asm, palettes, origin=(0, 0, 0), biome="arden", plinth_depth=0.6),
            (-27.0, -34.0, 21.0), (0.0, 0.0, 15.2), 34.0, 22.0,
        ),
        (
            "02 CANTILEVERED PAD DECK (ZERO H)",
            lambda asm: stc.build_arch_02_cantilevered_pad(asm, palettes, origin=(0, 0, 0), biome="arden"),
            (-26.0, -30.0, 18.5), (0.0, 0.0, 4.2), 34.0, 22.0,
        ),
        (
            "03 CUSTOMS & TRADE EXCHANGE HALL",
            lambda asm: stc.build_arch_03_customs_trade_hall(asm, palettes, origin=(0, 0, 0), biome="arden", with_interior=True, plinth_depth=0.6),
            (-22.0, -25.0, 12.0), (0.0, 0.0, 4.2), 34.0, 18.0,
        ),
        (
            "04 MECHANIC & REFUELING HANGAR",
            lambda asm: stc.build_arch_04_mechanic_hangar(asm, palettes, origin=(0, 0, 0), biome="arden", with_interior=True, plinth_depth=0.8),
            (25.0, -24.0, 12.2), (1.0, 0.0, 4.5), 34.0, 18.0,
        ),
        (
            "05 MERCHANTS' GUILD HALL (3-FLR)",
            lambda asm: stc.build_arch_05_guild_exchange_tower(asm, palettes, origin=(0, 0, 0), biome="arden", plinth_depth=0.6),
            (-19.5, -23.5, 11.5), (0.0, 0.0, 6.0), 34.0, 16.0,
        ),
        (
            "06 FUEL & CRYO-REFINING MANIFOLD",
            lambda asm: stc.build_arch_09_fuel_cryo_depot(asm, palettes, origin=(0, 0, 0), biome="arden", plinth_depth=0.6),
            (-16.5, -20.5, 9.2), (0.0, 0.0, 4.8), 34.0, 14.0,
        ),
    ]

    all_stats: dict[str, Any] = {}
    for idx, (title, fn, eye, target, lens, r_rig) in enumerate(specs):
        clear_scene_keep_cache(scene)
        set_gradient_world(scene, horizon=(0.16, 0.20, 0.26), zenith=(0.06, 0.08, 0.12), ground=(0.03, 0.04, 0.05), strength=0.82)
        col = bpy.data.collections.new(f"Arch_{idx}")
        scene.collection.children.link(col)
        asm = mk.MicroAssembler(cache, collection=col, mat_overrides=palettes["civic"])
        st = fn(asm)
        all_stats[title] = st

        add_studio_floor(scene, z=-0.02, size=180.0)
        lcol = bpy.data.collections.new(f"ArchLights_{idx}")
        scene.collection.children.link(lcol)
        add_light(lcol, "Sun", "SUN", (0, 0, 120), energy=3.2, color=(1.00, 0.92, 0.80), rot_deg=(54, 0, -38), angle_deg=1.8)
        add_light(lcol, "Key", "AREA", (target[0] - r_rig * 1.1, target[1] - r_rig * 1.2, target[2] + r_rig * 0.9),
                  energy=18000.0 * (r_rig / 15.0) ** 2, color=(1.00, 0.95, 0.88), size=r_rig * 0.7, aim_at=target)
        add_light(lcol, "Fill", "AREA", (target[0] + r_rig * 1.3, target[1] - r_rig * 0.7, target[2] + r_rig * 0.5),
                  energy=9000.0 * (r_rig / 15.0) ** 2, color=(0.68, 0.84, 1.00), size=r_rig * 0.9, aim_at=target)
        add_light(lcol, "Rim", "AREA", (target[0] + r_rig * 0.4, target[1] + r_rig * 1.5, target[2] + r_rig * 0.8),
                  energy=14000.0 * (r_rig / 15.0) ** 2, color=(0.86, 0.92, 1.00), size=r_rig * 0.7, aim_at=target)

        set_camera(scene, eye, target, lens=lens)
        tile_img = render_to_u8(scene)

        r, c = idx // 3, idx % 3
        x0 = pad + c * (tw + pad)
        y0 = header_h + pad + r * (th + pad)
        draw_rect(canvas, x0 - 2, y0 - 2, x0 + tw + 2, y0 + th + 2, (52, 64, 78))
        canvas[y0:y0 + th, x0:x0 + tw] = tile_img

        # Crisp bottom ribbon with building name + exact micro-part count & instanced tris!
        draw_rect(canvas, x0, y0 + th - 40, x0 + tw, y0 + th, (12, 16, 22))
        draw_rect(canvas, x0, y0 + th - 40, x0 + tw, y0 + th - 38, (54, 68, 84))
        draw_text(canvas, title, x0 + 8, y0 + th - 33, scale=1, col=(242, 246, 252))
        tris_m = st["total_tris"] / 1_000_000.0
        badge = f"{st['instances']} MICRO-PARTS ({st['unique_parts']} TYPES) | {tris_m:.2f}M TRIS"
        draw_text(canvas, badge, x0 + 8, y0 + th - 16, scale=1, col=(98, 238, 178))
        print(f"  [sheet {idx+1}/6] {title} -> {st}", flush=True)

    save_rgb_jpeg(out_path, canvas, quality=94)
    print(f"[preview_starport_town] Saved Shot 1: {out_path}", flush=True)
    return all_stats


# ===========================================================================
# 5. SHOT 2 & 3: Arden Meridian Crossing Wide Hero + Eye-Level Main Street!
# ===========================================================================

def render_shots_2_and_3_arden(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    out_wide: str,
    out_promenade: str,
    samples: int = 64,
    do_wide: bool = True,
    do_promenade: bool = True,
) -> dict[str, Any]:
    clear_scene_keep_cache(scene)
    stats = stc.compose_starport_town(scene, cache, biome="arden", include_interiors=False)

    if do_wide:
        configure_cycles(scene, width=1600, height=900, samples=samples, exposure=0.04)
        setup_town_lighting(scene, biome="arden", street_boost=False)
        # Heroic lower-elevation 3/4 establishing vista so the 32m Flight-Control Tower soars into the glowing
        # golden-hour sky above sweeping mountain ridges, with PAD 01 + Wyvern right-foreground & town center!
        set_camera(scene, eye=(94.0, -76.0, 25.5), target=(6.0, 12.0, 12.0), lens=27.0)
        img = render_to_u8(scene)
        save_rgb_jpeg(out_wide, img, quality=94)
        print(f"[preview_starport_town] Saved Shot 2 (Arden Wide Hero): {out_wide}", flush=True)

    if do_promenade:
        # Remove previous light collection and tune for rich eye-level street canyon drama!
        for col in list(scene.collection.children):
            if col.name.startswith("Lights_"):
                for o in list(col.objects):
                    bpy.data.objects.remove(o, do_unlink=True)
                scene.collection.children.unlink(col)
                bpy.data.collections.remove(col)
        configure_cycles(scene, width=1600, height=900, samples=samples, exposure=0.06)
        setup_town_lighting(scene, biome="arden", street_boost=True)
        # Eye-level walking North down Main Street (-Y -> +Y) framed by bolted micro_kit facades,
        # balconies, illuminated signage, overhead pedestrian truss skybridges & 32m Control Tower!
        set_camera(scene, eye=(-1.4, -40.5, 2.30), target=(2.4, 48.0, 13.5), lens=23.0)
        img = render_to_u8(scene)
        save_rgb_jpeg(out_promenade, img, quality=94)
        print(f"[preview_starport_town] Saved Shot 3 (Main Street Promenade): {out_promenade}", flush=True)

    return stats


# ===========================================================================
# 6. SHOT 4: Navigable Customs & Trade Exchange Hall Interior
# ===========================================================================

def render_shot_4_customs_interior(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    out_path: str,
    samples: int = 72,
) -> dict[str, Any]:
    clear_scene_keep_cache(scene)
    st = stc.compose_customs_hall_interior_scene(scene, cache, biome="arden")
    configure_cycles(scene, width=1600, height=900, samples=samples, exposure=0.22)

    # Golden-hour exterior sky visible through upper clerestory & open North bulkhead doorway!
    set_gradient_world(scene, horizon=(0.94, 0.62, 0.34), zenith=(0.16, 0.30, 0.52), ground=(0.14, 0.12, 0.10), strength=0.88)
    lcol = bpy.data.collections.new("CustomsIntLights")
    scene.collection.children.link(lcol)

    # Dramatic warm golden sun shaft raking diagonally through the open North doorway & upper windows!
    add_light(lcol, "ExtGoldenSun", "SUN", (0, 30, 40), energy=4.4, color=(1.00, 0.78, 0.46), rot_deg=(68, 0, 152), angle_deg=1.6)
    # Focused pools under suspended pendant cage lamps (moody high-contrast, ZERO flat washing!)
    for px, py in ((-5.0, -3.2), (0.0, -3.2), (5.0, -3.2), (-5.0, 2.8), (0.0, 2.8), (5.0, 2.8)):
        add_light(lcol, f"PendPool_{px}_{py}", "SPOT", (px, py, 4.65), energy=2200.0, color=(1.00, 0.80, 0.48),
                  rot_deg=(0, 0, 0), size=0.45, spot_deg=76.0, spot_blend=0.55)
    # Cyan holographic projector glow rising from central `mk_int_holo_pedestal`!
    add_light(lcol, "HoloTableGlow", "POINT", (-0.6, 0.4, 1.55), energy=650.0, color=(0.14, 0.90, 1.00), size=0.65)
    # Subtle warm console bounce on customs desks + upper vaulted arch grazing uplights
    add_light(lcol, "DeskBounce_R", "AREA", (2.6, 2.6, 2.2), energy=520.0, color=(0.68, 0.88, 1.00), size=2.4, aim_at=(3.4, 3.8, 0.9))
    add_light(lcol, "VaultGraze", "AREA", (0.0, 0.0, 6.6), energy=1400.0, color=(0.82, 0.90, 1.00), rot_deg=(0, 0, 0), size=14.0, size_y=8.0)
    # Warm doorway spill welcoming from outside
    add_light(lcol, "DoorSunSpill", "AREA", (0.0, 8.8, 2.2), energy=4200.0, color=(1.00, 0.82, 0.54), size=3.2, size_y=2.8, aim_at=(0.0, 1.0, 0.5))

    # Diagonal hero interior framing: holo table foreground, tactical consoles with crisp UI screens,
    # vaulted arch ribs, grated floor trenches, mezzanine catwalk + stair, open bulkhead doorway!
    set_camera(scene, eye=(-6.6, -5.6, 2.30), target=(2.0, 4.4, 2.15), lens=21.0)
    img = render_to_u8(scene)
    save_rgb_jpeg(out_path, img, quality=94)
    print(f"[preview_starport_town] Saved Shot 4 (Customs Hall Interior): {out_path} -> {st}", flush=True)
    return st


# ===========================================================================
# 7. SHOT 5: Navigable Mechanic & Refueling Hangar Interior (+ Wyvern Outside!)
# ===========================================================================

def render_shot_5_mechanic_hangar(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    out_path: str,
    samples: int = 72,
) -> dict[str, Any]:
    clear_scene_keep_cache(scene)
    st = stc.compose_mechanic_hangar_interior_scene(scene, cache, biome="arden")
    configure_cycles(scene, width=1600, height=900, samples=samples, exposure=0.16)

    set_gradient_world(scene, horizon=(0.94, 0.60, 0.32), zenith=(0.15, 0.29, 0.50), ground=(0.14, 0.12, 0.10), strength=0.90)
    lcol = bpy.data.collections.new("HangarIntLights")
    scene.collection.children.link(lcol)

    # Low golden-hour sun bathing the Wyvern V4.5 outside on PAD 01 & slicing right into the open hangar mouth!
    add_light(lcol, "HangarGoldenSun", "SUN", (40, -20, 40), energy=5.2, color=(1.00, 0.80, 0.50), rot_deg=(64, 0, -118), angle_deg=1.5)
    # Overhead industrial warm sodium/amber pools from hanging cage lamps + cool gantry truss fill!
    for px, py in ((-5.5, -3.0), (0.0, -3.0), (5.5, -3.0), (-5.5, 3.0), (0.0, 3.0), (5.5, 3.0)):
        add_light(lcol, f"HngLamp_{px}_{py}", "SPOT", (px, py, 5.55), energy=4200.0, color=(1.00, 0.78, 0.44),
                  rot_deg=(0, 0, 0), size=0.65, spot_deg=86.0, spot_blend=0.55)
    # Cool steel-blue industrial fill grazing the overhead 16m Warren roof trusses, crane hoist & satin concrete deck!
    add_light(lcol, "TrussCoolFill", "AREA", (0.0, 0.0, 6.9), energy=3600.0, color=(0.68, 0.86, 1.00), rot_deg=(0, 0, 0), size=14.0, size_y=10.0)
    # Crisp key on the cryo refueling spheres & diagnostic workbench
    add_light(lcol, "CryoKey", "AREA", (-1.0, 2.2, 3.6), energy=1800.0, color=(0.82, 0.92, 1.00), size=5.0, aim_at=(-1.2, 6.2, 1.4))
    add_light(lcol, "DoorGoldenShaft", "AREA", (11.5, 0.0, 2.8), energy=9500.0, color=(1.00, 0.82, 0.52), size=7.5, size_y=4.2, aim_at=(-2.0, 0.0, 0.4))
    # Subtle exterior fill on the parked Wyvern so its sculpted hull gleams through the open blast doors!
    add_light(lcol, "WyvernExteriorKey", "AREA", (20.0, -9.0, 7.5), energy=28000.0, color=(1.00, 0.90, 0.74), size=10.0, aim_at=(22.5, -0.4, 2.2))

    # Dramatic interior wide shot looking past cryo tanks, pipes, crane hoist, hydraulic booms & diagnostic console
    # straight out through the open blast doors framing the docked Wyvern V4.5 on PAD 01!
    set_camera(scene, eye=(-7.4, -3.2, 2.35), target=(14.0, 0.4, 2.45), lens=21.0)
    img = render_to_u8(scene)
    save_rgb_jpeg(out_path, img, quality=94)
    print(f"[preview_starport_town] Saved Shot 5 (Mechanic Hangar Interior): {out_path} -> {st}", flush=True)
    return st


# ===========================================================================
# 8. SHOT 6: Multi-Biome Side-by-Side Comparison (Kharis Desert vs Vesper Arctic)
# ===========================================================================

def render_shot_6_biome_compare(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    out_path: str,
    samples: int = 60,
) -> dict[str, Any]:
    """1600x900 side-by-side transformation of the exact same `micro_kit` town: Kharis Desert (L) vs Vesper Arctic (R)."""
    W, H = 1600, 900
    header_h = 54
    footer_h = 40
    pad = 12
    pw = (W - 3 * pad) // 2  # 782 px each
    ph = H - header_h - footer_h - 2 * pad  # 782 px tall!

    canvas = np.full((H, W, 3), (11, 14, 19), dtype=np.uint8)
    draw_rect(canvas, 0, 0, W, header_h, (18, 22, 30))
    draw_rect(canvas, 0, header_h - 3, W, header_h, (76, 206, 248))
    draw_text(
        canvas,
        "MULTI-BIOME PROOF: IDENTICAL MICRO_KIT TOWN RE-THEMED VIA OBJECT MATERIAL OVERRIDES",
        18, 18, scale=2, col=(242, 246, 252),
    )

    stats: dict[str, Any] = {}
    panels = [
        ("kharis", "KHARIS DUSTGATE TRADING TOWN (ARID DESERT CANYON)", (246, 174, 72), 0.02),
        ("vesper", "VESPER FROSTWATCH FRONTIER TOWN (ARCTIC TWILIGHT)", (102, 214, 252), 0.16),
    ]
    for idx, (biome, label, accent, exp) in enumerate(panels):
        clear_scene_keep_cache(scene)
        st = stc.compose_starport_town(scene, cache, biome=biome, include_interiors=False)
        stats[biome] = {
            "instances": st["instances"],
            "unique_parts": st["unique_parts"],
            "total_tris": st["total_tris"],
        }
        configure_cycles(scene, width=pw, height=ph, samples=samples, exposure=exp)
        setup_town_lighting(scene, biome=biome, street_boost=False)
        # Same heroic lower-elevation angle showing PAD 01 + Wyvern, Main Street, skybridges & 32m Tower against open sky!
        set_camera(scene, eye=(92.0, -74.0, 25.5), target=(6.0, 12.0, 12.0), lens=25.0)
        img = render_to_u8(scene)

        x0 = pad + idx * (pw + pad)
        y0 = header_h + pad
        draw_rect(canvas, x0 - 2, y0 - 2, x0 + pw + 2, y0 + ph + 2, accent)
        canvas[y0:y0 + ph, x0:x0 + pw] = img

        fy0 = y0 + ph + 4
        draw_rect(canvas, x0, fy0, x0 + pw, fy0 + footer_h - 4, (16, 20, 28))
        draw_text(canvas, label, x0 + 12, fy0 + 11, scale=2, col=accent)
        print(f"  [biome {idx+1}/2] {biome.upper()} rendered -> {stats[biome]}", flush=True)

    save_rgb_jpeg(out_path, canvas, quality=94)
    print(f"[preview_starport_town] Saved Shot 6 (Biome Comparison): {out_path}", flush=True)
    return stats


# ===========================================================================
# 9. CLI Entry Point
# ===========================================================================

def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render SpaceGame 100% micro_kit-Assembled Frontier Starport Town.")
    parser.add_argument("--samples", type=int, default=64, help="Cycles samples for hero/interior renders (default: 64).")
    parser.add_argument("--sheet-samples", type=int, default=48, help="Cycles samples for 2x3 archetype tiles (default: 48).")
    parser.add_argument(
        "--only",
        choices=["all", "sheet", "arden", "wide", "promenade", "customs", "hangar", "biomes"],
        default="all",
    )
    args = parser.parse_args(argv)

    os.makedirs(OUT_DIR, exist_ok=True)
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    print("[preview_starport_town] Building shared 50-part micro_kit mesh cache once...", flush=True)
    base_mats = mk.build_theme_materials("studio")
    cache = mk.build_micro_kit_cache(base_mats, export_dir=None, verbose=False)
    unique_tris = sum(mk._mesh_tri_count(m) for m in cache.values())
    print(f"[preview_starport_town] Micro-kit cache ready: {len(cache)} parts | {unique_tris:,d} unique tris in {time.time() - t0:.1f}s", flush=True)

    summary: dict[str, Any] = {
        "micro_kit_parts": len(cache),
        "micro_kit_unique_tris": unique_tris,
        "renders": {},
    }

    if args.only in ("all", "sheet"):
        summary["renders"]["st_1_building_archetypes_sheet.jpg"] = render_shot_1_archetypes_sheet(
            scene, cache, os.path.join(OUT_DIR, "st_1_building_archetypes_sheet.jpg"), samples=args.sheet_samples
        )

    if args.only in ("all", "arden", "wide", "promenade"):
        summary["renders"]["arden_town"] = render_shots_2_and_3_arden(
            scene, cache,
            os.path.join(OUT_DIR, "st_2_arden_town_wide_hero.jpg"),
            os.path.join(OUT_DIR, "st_3_main_promenade_eyelevel.jpg"),
            samples=args.samples,
            do_wide=(args.only in ("all", "arden", "wide")),
            do_promenade=(args.only in ("all", "arden", "promenade")),
        )

    if args.only in ("all", "customs"):
        summary["renders"]["st_4_navigable_customs_hall_interior.jpg"] = render_shot_4_customs_interior(
            scene, cache, os.path.join(OUT_DIR, "st_4_navigable_customs_hall_interior.jpg"), samples=max(args.samples, 64)
        )

    if args.only in ("all", "hangar"):
        summary["renders"]["st_5_navigable_mechanic_hangar_interior.jpg"] = render_shot_5_mechanic_hangar(
            scene, cache, os.path.join(OUT_DIR, "st_5_navigable_mechanic_hangar_interior.jpg"), samples=max(args.samples, 64)
        )

    if args.only in ("all", "biomes"):
        summary["renders"]["st_6_biome_variants_compare.jpg"] = render_shot_6_biome_compare(
            scene, cache, os.path.join(OUT_DIR, "st_6_biome_variants_compare.jpg"), samples=min(args.samples, 60)
        )

    spath = os.path.join(OUT_DIR, "starport_town_summary.json")
    if args.only != "all" and os.path.isfile(spath):
        try:
            prev = json.load(open(spath, "r", encoding="utf-8"))
            merged = dict(prev.get("renders", {}))
            merged.update(summary["renders"])
            summary["renders"] = merged
        except Exception:
            pass
    summary["elapsed_sec"] = round(time.time() - t0, 1)
    with open(spath, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(f"[preview_starport_town] ALL DONE in {summary['elapsed_sec']}s! Summary -> {spath}", flush=True)


if __name__ == "__main__":
    main()
