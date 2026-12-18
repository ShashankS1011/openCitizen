"""Exports all 24 Tier-1 Urban Streetscape, Courtyard & Neighborhood Life Micro-Kit GLBs
(`mkst_*`) + `micro_kit_urban_streetscape_manifest.json` and renders the high-resolution
`1600x900` Cycles OptiX showcase proof `mkst_catalog_and_street_vignette.jpg`:
  - Top-left  (960x436): Wide sunlit Arden sci-fi neighborhood plaza & street-alley vignette
  - Top-right (616x436): Hero close-up of street-food synth-cart, cafe patio set, map kiosk,
                         solar shade pergola & parcel lockers
  - Bottom    (8x3 grid): Studio catalog showing ALL 24 parts individually w/ labels & tri counts

Usage (run on LIVE AWS NVIDIA L4 GPU via Tools/cloud_gpu.py — NEVER run local Blender on Mac!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_micro_kit_urban_streetscape.py \
      --sync-in SourceAssets/pbr_library/ui_decals \
      --sync-in SourceAssets/pbr_library/decals \
      --sync-out SourceAssets/generated/loc_kit/micro_kit_urban_streetscape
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
from loc_kit import micro_kit_urban_streetscape as mkst  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402


# ---------------------------------------------------------------------------
# Crisp 5x7 Bitmap Font + Image Compositing Utilities (matching mku/mkhs/mktr)
# ---------------------------------------------------------------------------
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
    "|": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_rect(img: np.ndarray, x0: int, y0: int, x1: int, y1: int, col: tuple[int, int, int]) -> None:
    h, w, _ = img.shape
    cx0, cx1 = max(0, min(w, int(x0))), max(0, min(w, int(x1)))
    cy0, cy1 = max(0, min(h, int(y0))), max(0, min(h, int(y1)))
    if cx1 > cx0 and cy1 > cy0:
        img[cy0:cy1, cx0:cx1] = col


def draw_text(img: np.ndarray, text: str, x0: int, y0: int, scale: int = 1, col: tuple[int, int, int] = (238, 244, 250)) -> None:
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


def downsample_2x(rgb_u8: np.ndarray) -> np.ndarray:
    h, w, c = rgb_u8.shape
    h2, w2 = h // 2, w // 2
    arr = rgb_u8[: h2 * 2, : w2 * 2, :].reshape(h2, 2, w2, 2, c).astype(np.float32)
    return np.clip(np.round(arr.mean(axis=(1, 3))), 0, 255).astype(np.uint8)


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
    img = bpy.data.images.new("_tmp_mkst_jpg", width=w, height=h, alpha=False)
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


# ---------------------------------------------------------------------------
# Scene / Cycles OptiX / Lighting Helpers
# ---------------------------------------------------------------------------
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


def configure_cycles(scene: bpy.types.Scene, width: int, height: int, samples: int = 80, exposure: float = 0.05) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.016
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def set_gradient_world(scene: bpy.types.Scene, name: str, horizon, zenith, ground, strength: float = 0.95) -> None:
    world = bpy.data.worlds.get(name) or bpy.data.worlds.new(name)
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
    ramp.color_ramp.elements[0].color = (*ground, 1.0)
    e1 = ramp.color_ramp.elements.new(0.45)
    e1.color = (*horizon, 1.0)
    ramp.color_ramp.elements[1].position = 0.88
    ramp.color_ramp.elements[1].color = (*zenith, 1.0)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.30
    mr.inputs["From Max"].default_value = 0.72
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_box_mesh(scene: bpy.types.Scene, name: str, center, size, mat: bpy.types.Material) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = v.co.x * size[0] + center[0]
        v.co.y = v.co.y * size[1] + center[1]
        v.co.z = v.co.z * size[2] + center[2]
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    return obj


def add_area_light(scene: bpy.types.Scene, name: str, loc, target, energy: float, size: float, color=(1.0, 1.0, 1.0)) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.color = color
    ld.size = size
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(obj)
    return obj


def add_sun_light(scene: bpy.types.Scene, name: str, rot_deg, energy: float, color=(1.0, 0.96, 0.88), angle_deg: float = 1.6) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    scene.collection.objects.link(obj)
    return obj


def add_point_light(scene: bpy.types.Scene, name: str, loc, energy: float, color=(1.0, 0.86, 0.64), radius: float = 0.35) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    scene.collection.objects.link(obj)
    return obj


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 36.0) -> bpy.types.Object:
    cd = bpy.data.cameras.new("MkstCam")
    cd.lens = lens
    cd.clip_start = 0.08
    cd.clip_end = 1500.0
    cam = bpy.data.objects.new("MkstCam", cd)
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def render_to_u8(scene: bpy.types.Scene) -> np.ndarray:
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        tmp_path = tf.name
    try:
        scene.render.filepath = tmp_path
        bpy.ops.render.render(write_still=True)
        return read_image_u8(tmp_path)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def object_world_bounds(objs: list[bpy.types.Object]) -> tuple[Vector, Vector]:
    bmin = Vector((1e9, 1e9, 1e9))
    bmax = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        if o.type != "MESH" or not o.data or not o.data.vertices:
            continue
        mw = o.matrix_world
        for corner in o.bound_box:
            p = mw @ Vector(corner)
            bmin.x, bmin.y, bmin.z = min(bmin.x, p.x), min(bmin.y, p.y), min(bmin.z, p.z)
            bmax.x, bmax.y, bmax.z = max(bmax.x, p.x), max(bmax.y, p.y), max(bmax.z, p.z)
    if bmin.x > bmax.x:
        return Vector((-1, -1, -1)), Vector((1, 1, 1))
    return bmin, bmax


def get_studio_floor_mat(name: str, base_col=(0.072, 0.080, 0.092), rough: float = 0.42, metal: float = 0.14) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_col, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def setup_studio_rig(scene: bpy.types.Scene, center: Vector, radius: float, warm_boost: float = 1.04) -> None:
    r = max(0.8, float(radius))
    pwr = (r / 2.2) ** 2
    add_area_light(scene, "KeyLight", center + Vector((-r * 2.0, -r * 2.3, r * 1.9)), center,
                   energy=960.0 * pwr * warm_boost, size=r * 1.6, color=(1.00, 0.96, 0.90))
    add_area_light(scene, "FillLight", center + Vector((r * 2.2, -r * 1.8, r * 1.1)), center,
                   energy=540.0 * pwr, size=r * 2.3, color=(0.84, 0.92, 1.00))
    add_area_light(scene, "RimLight", center + Vector((r * 0.8, r * 2.3, r * 1.9)), center,
                   energy=760.0 * pwr, size=r * 1.7, color=(0.78, 0.92, 1.00))
    add_area_light(scene, "TopBox", center + Vector((0.0, -r * 0.2, r * 2.9)), center,
                   energy=300.0 * pwr, size=r * 2.4, color=(0.98, 0.98, 1.00))


def short_label(pid: str, prefix: str = "mkst_") -> str:
    s = pid[len(prefix):] if pid.startswith(prefix) else pid
    s = s.replace("_", " ").upper()
    if len(s) > 22:
        s = s[:21] + "."
    return s


# ===========================================================================
# SUNLIT ARDEN NEIGHBORHOOD PLAZA & STREET-ALLEY VIGNETTE (ALL 24 PARTS!)
# ===========================================================================
def build_streetscape_vignette(scene: bpy.types.Scene, cache: dict[str, bpy.types.Mesh], mats: dict[str, bpy.types.Material]) -> None:
    """Dresses ALL 24 Urban Streetscape parts cleanly on sunlit paved concourse stone & civic terrace."""
    set_gradient_world(
        scene, "MkstPlazaWorld",
        horizon=(0.72, 0.84, 0.96),
        zenith=(0.28, 0.50, 0.84),
        ground=(0.44, 0.42, 0.38),
        strength=1.18,
    )

    # 1. Paved Sunlit Concourse Plaza Ground + Architectural Travertine/Basalt Paving Bands
    add_box_mesh(scene, "PlazaBasePaving",    (0.0, 0.0, -0.15),   (48.0, 38.0, 0.30), mats["mkst_architectural_concrete"])
    add_box_mesh(scene, "PlazaHeroStoneDeck", (-1.5, 0.6, 0.004),  (16.5, 11.2, 0.008), mats["mkst_travertine_stone"])
    add_box_mesh(scene, "PlazaAvenueStrip",   (0.0, -4.1, 0.005),  (38.0, 2.2, 0.010),  mats["mkst_basalt_curb_slate"])
    add_box_mesh(scene, "PlazaSouthWalk",     (0.0, -7.8, 0.004),  (38.0, 5.2, 0.008),  mats["mkst_travertine_stone"])

    # 2. North Civic Neighborhood Pavilion (Z=0..5.20m) & Hillside Upper Terrace Deck (Z=1.60m) + East Alley Wall
    # Pavilion mass on North-West (X=-14.5..-2.2, Y=+8.0..+15.0, Z=0..5.20) hosting lockers, sconces & ROOFTOP UNITS!
    add_box_mesh(scene, "NorthPavilionWall",  (-8.35, 11.5, 2.60), (12.3, 7.0, 5.20),   mats["mkst_travertine_stone"])
    add_box_mesh(scene, "NorthPavilionBand",  (-8.35, 7.98, 4.95), (12.5, 0.36, 0.48),  mats["mkst_anodized_bronze"])
    add_box_mesh(scene, "NorthPavilionBase",  (-8.35, 7.96, 0.25), (12.4, 0.20, 0.50),  mats["mkst_basalt_curb_slate"])
    add_box_mesh(scene, "NorthPavilionWin1",  (-11.4, 7.99, 2.45), (3.4, 0.14, 2.50),   mats["mkst_smoked_glass"])
    add_box_mesh(scene, "NorthPavilionFrame", (-11.4, 7.96, 3.74), (3.6, 0.24, 0.12),   mats["mkst_anodized_bronze"])
    # Raised hillside terrace slab on North-East (X=-2.2..+14.0, Y=+8.1..+16.0, Z=0..1.60) matching the 4m hillside stair!
    add_box_mesh(scene, "HillsideTerrace",    (5.9, 12.1, 0.80),   (16.2, 8.0, 1.60),   mats["mkst_architectural_concrete"])
    add_box_mesh(scene, "HillsideTopWall",    (5.9, 15.6, 3.80),   (16.4, 0.9, 6.00),   mats["mkst_travertine_stone"])
    add_box_mesh(scene, "HillsideTerraceLip", (5.9, 8.08, 1.56),   (16.2, 0.24, 0.12),  mats["mkst_travertine_stone"])
    # East Neighborhood Alley Wall (X=+13.6, Y=-5.0..+12.0, Z=0..6.20) hosting exterior cable tray & sconces!
    add_box_mesh(scene, "EastAlleyWall",      (13.8, 3.5, 3.10),   (1.2, 17.5, 6.20),   mats["mkst_architectural_concrete"])
    add_box_mesh(scene, "EastAlleyCap",       (13.7, 3.5, 6.24),   (1.4, 17.7, 0.24),   mats["mkst_anodized_bronze"])

    # 3. HERO CAFE & NEIGHBORHOOD COURTYARD CLUSTER (Centerpiece for BOTH Wide & Close-Up!)
    # Solar Shade Pergola + Cafe Bistro Patio Set + Street-Food Synth Cart + Neighborhood Map Kiosk + Parcel Lockers!
    mk.stamp(cache, "mkst_solar_shade_pergola_6m",             loc=(-6.4, 3.2, 0.0))
    mk.stamp(cache, "mkst_cafe_bistro_patio_set_3m",           loc=(-6.4, 1.2, 0.0), rot_deg=(0.0, 0.0, -6.0))
    mk.stamp(cache, "mkst_street_food_synth_cart_3m",          loc=(-2.0, 2.2, 0.0), rot_deg=(0.0, 0.0, -14.0))
    mk.stamp(cache, "mkst_neighborhood_holo_map_kiosk_3m",     loc=(0.95, 1.45, 0.0), rot_deg=(0.0, 0.0, -28.0))
    mk.stamp(cache, "mkst_parcel_drop_locker_bank_4m",         loc=(-5.6, 7.55, 0.0))

    # 4. PLAZA CENTERPIECE, BOTANICALS, SEATING, AMENITIES & WALKWAY INFRASTRUCTURE
    mk.stamp(cache, "mkst_kinetic_plaza_wind_sculpture_5m",    loc=(7.6, -2.5, 0.0),  rot_deg=(0.0, 0.0, -18.0))
    mk.stamp(cache, "mkst_tree_grate_planter_bed_4m",          loc=(-10.4, -1.8, 0.0))
    mk.stamp(cache, "mkst_tree_grate_planter_bed_4m",          loc=(11.4, -5.2, 0.0), rot_deg=(0.0, 0.0, 45.0))
    mk.stamp(cache, "mkst_terraced_amphitheater_bench_6m",     loc=(-6.6, -6.8, 0.0), rot_deg=(0.0, 0.0, 14.0))
    mk.stamp(cache, "mkst_terraced_flowerbed_divider_6m",      loc=(4.0, -6.8, 0.0),  rot_deg=(0.0, 0.0, -10.0))
    mk.stamp(cache, "mkst_low_path_bollard_cluster_4m",        loc=(-0.6, -8.5, 0.0), rot_deg=(0.0, 0.0, 4.0))
    mk.stamp(cache, "mkst_civic_water_fountain_dispenser_2m",  loc=(-8.0, -3.8, 0.0), rot_deg=(0.0, 0.0, 24.0))
    mk.stamp(cache, "mkst_smart_recycling_compactor_2m",       loc=(-10.6, 6.2, 0.0), rot_deg=(0.0, 0.0, 14.0))
    mk.stamp(cache, "mkst_fire_suppression_hydrant_pylon_2m",  loc=(-0.2, -4.1, 0.0), rot_deg=(0.0, 0.0, -14.0))
    mk.stamp(cache, "mkst_public_comm_booth_pod_3m",           loc=(3.4, 4.5, 0.0),   rot_deg=(0.0, 0.0, -20.0))
    mk.stamp(cache, "mkst_recessed_trench_drain_grate_4m",     loc=(-4.6, -4.1, -0.21))
    mk.stamp(cache, "mkst_recessed_trench_drain_grate_4m",     loc=(3.4, -4.1, -0.21))

    # 5. HILLSIDE STAIR FLIGHT, OVERHEAD WAYFINDING ARCH, RAIN SHELTER & BOULEVARD STREETLAMPS
    mk.stamp(cache, "mkst_hillside_stair_railing_flight_4m",   loc=(0.2, 6.1, 0.0))
    mk.stamp(cache, "mkst_rain_shelter_walkway_canopy_8m",     loc=(7.8, 6.6, 0.0))
    mk.stamp(cache, "mkst_pedestrian_overhead_wayfinding_arch_8m", loc=(6.8, 2.8, 0.0), rot_deg=(0.0, 0.0, -18.0))
    mk.stamp(cache, "mkst_tall_civic_streetlamp_7m",           loc=(-9.8, 3.6, 0.0),  rot_deg=(0.0, 0.0, 12.0))
    mk.stamp(cache, "mkst_tall_civic_streetlamp_7m",           loc=(10.2, -1.2, 0.0), rot_deg=(0.0, 0.0, 170.0))

    # 6. WALL-MOUNTED ALLEY SCONCES, EXTERIOR CABLE TRAY & PAVILION ROOFTOP MECHANICALS (Z=5.20m)
    mk.stamp(cache, "mkst_wall_alley_sconce_pair_2m",          loc=(-10.8, 7.82, 2.85))
    mk.stamp(cache, "mkst_wall_alley_sconce_pair_2m",          loc=(-2.8, 7.82, 2.85))
    mk.stamp(cache, "mkst_exterior_conduit_cable_tray_6m",     loc=(12.98, 2.6, 1.35), rot_deg=(0.0, 0.0, -90.0))
    mk.stamp(cache, "mkst_rooftop_solar_fin_array_6m",         loc=(-10.6, 9.6, 5.20))
    mk.stamp(cache, "mkst_rooftop_hvac_air_handler_4m",        loc=(-4.6, 9.8, 5.20))
    mk.stamp(cache, "mkst_rooftop_access_bulkhead_4m",         loc=(-7.6, 13.0, 5.20))

    # 7. Crisp Golden-Morning Arden Sunlight + Cool Sky Fill + Warm Cafe/Kiosk Practical Pools
    add_sun_light(scene, "ArdenSun", (42.0, 12.0, -34.0), energy=6.2, color=(1.00, 0.95, 0.85), angle_deg=1.4)
    add_area_light(scene, "PlazaSkyFill", (2.0, -14.0, 12.0), (-1.0, 2.0, 1.5), energy=4200.0, size=14.0, color=(0.86, 0.94, 1.00))
    add_point_light(scene, "CafePergolaGlow", (-6.2, 1.8, 2.85), energy=540.0, color=(1.00, 0.84, 0.56), radius=0.65)
    add_point_light(scene, "FoodCartGlow",    (-2.0, 1.8, 2.05), energy=500.0, color=(1.00, 0.82, 0.52), radius=0.45)


def render_showcase_sheet(
    scene: bpy.types.Scene,
    *,
    export_glbs: bool = True,
    v_spp: int = 80,
    t_spp: int = 48,
) -> dict[str, Any]:
    """Exports all 24 GLBs + manifest and renders the 1600x900 mkst_catalog_and_street_vignette.jpg."""
    t0 = time.time()
    mats = mkst.build_theme_materials("arden_civic")
    cache = mkst.build_streetscape_cache(
        mats,
        export_dir=(mkst.STREETSCAPE_OUT_DIR if export_glbs else None),
        verbose=True,
    )

    W, H = 1600, 900
    accent_col = (72, 214, 178)  # Signature Arden civic sage-teal accent!
    cat_colors = {
        "1_plaza_lighting":   (244, 192,  76),
        "2_street_amenities": ( 64, 218, 166),
        "3_shelter_rooftop":  ( 92, 186, 250),
    }
    canvas = np.full((H, W, 3), (11, 14, 19), dtype=np.uint8)

    # 1. Header bar (y=0..34)
    draw_rect(canvas, 0, 0, W, 34, (17, 22, 30))
    draw_rect(canvas, 0, 32, W, 34, accent_col)
    kit_title = "TIER-1 URBAN STREETSCAPE, COURTYARD & NEIGHBORHOOD MICRO-KIT  (MKST_)"
    draw_text(canvas, kit_title, 14, 11, scale=2, col=(242, 246, 252))
    total_tris = sum(mk._mesh_tri_count(cache[s["id"]]) for s in mkst.STREETSCAPE_CATALOG)
    stats_str = f"{len(mkst.STREETSCAPE_CATALOG)} PARTS | {total_tris:,d} UNIQUE TRIS | CYCLES OPTIX"
    draw_text(canvas, stats_str, W - len(stats_str) * 6 - 14, 13, scale=1, col=accent_col)

    # 2. Top Vignette Band (y=40..476): Left Wide (960x436) + Right Hero Close-Up (616x436)
    clear_scene_keep_cache(scene)
    build_streetscape_vignette(scene, cache, mats)

    configure_cycles(scene, width=960, height=436, samples=v_spp, exposure=0.06)
    set_camera(scene, (-1.2, -16.4, 5.2), (-0.4, 2.2, 1.95), lens=24.5)
    wide_rgb = render_to_u8(scene)
    print(f"  [vignette wide 960x436] rendered ({time.time() - t0:.1f}s)", flush=True)

    configure_cycles(scene, width=616, height=436, samples=v_spp, exposure=0.05)
    set_camera(scene, (-1.3, -6.2, 2.10), (-2.6, 2.4, 1.50), lens=25.0)
    close_rgb = render_to_u8(scene)
    print(f"  [vignette closeup 616x436] rendered ({time.time() - t0:.1f}s)", flush=True)

    wide_caption = "SUNLIT ARDEN NEIGHBORHOOD PLAZA & STREET-ALLEY VIGNETTE (24 PARTS)"
    closeup_caption = "HERO CLOSE-UP: SYNTH-CART, CAFE PATIO, MAP KIOSK, PERGOLA & LOCKERS"
    draw_rect(canvas, 6, 38, 970, 478, (40, 48, 60))
    canvas[40:476, 8:968] = wide_rgb
    draw_rect(canvas, 8, 456, 8 + len(wide_caption) * 6 + 16, 476, (10, 14, 20))
    draw_rect(canvas, 8, 456, 12, 476, accent_col)
    draw_text(canvas, wide_caption, 18, 462, scale=1, col=(238, 244, 250))

    draw_rect(canvas, 974, 38, 1594, 478, (40, 48, 60))
    canvas[40:476, 976:1592] = close_rgb
    draw_rect(canvas, 976, 456, 976 + len(closeup_caption) * 6 + 16, 476, (10, 14, 20))
    draw_rect(canvas, 976, 456, 980, 476, accent_col)
    draw_text(canvas, closeup_caption, 986, 462, scale=1, col=(238, 244, 250))

    # 3. Bottom 8x3 Organized Studio Catalog Grid (ALL 24 Parts, 2x supersampled!)
    cols, rows = 8, 3
    tile_w, tile_h = 194, 132
    gap_x, gap_y = 5, 6
    pad_l, top_y = 6, 484

    cam_overrides: dict[str, tuple[float, float, float]] = {
        "mkst_solar_shade_pergola_6m":               (32.0, 18.0, 1.24),
        "mkst_cafe_bistro_patio_set_3m":             (30.0, 24.0, 1.20),
        "mkst_terraced_amphitheater_bench_6m":       (28.0, 22.0, 1.22),
        "mkst_tall_civic_streetlamp_7m":             (28.0, 12.0, 1.62),
        "mkst_low_path_bollard_cluster_4m":          (28.0, 20.0, 1.24),
        "mkst_wall_alley_sconce_pair_2m":            (26.0, 14.0, 1.24),
        "mkst_neighborhood_holo_map_kiosk_3m":       (24.0, 14.0, 1.44),
        "mkst_parcel_drop_locker_bank_4m":           (24.0, 15.0, 1.26),
        "mkst_street_food_synth_cart_3m":            (34.0, 18.0, 1.24),
        "mkst_smart_recycling_compactor_2m":         (28.0, 20.0, 1.28),
        "mkst_public_comm_booth_pod_3m":             (28.0, 16.0, 1.40),
        "mkst_civic_water_fountain_dispenser_2m":    (30.0, 18.0, 1.32),
        "mkst_tree_grate_planter_bed_4m":            (32.0, 20.0, 1.34),
        "mkst_terraced_flowerbed_divider_6m":        (30.0, 22.0, 1.22),
        "mkst_hillside_stair_railing_flight_4m":     (38.0, 22.0, 1.26),
        "mkst_pedestrian_overhead_wayfinding_arch_8m": (24.0, 14.0, 1.30),
        "mkst_rain_shelter_walkway_canopy_8m":       (34.0, 18.0, 1.16),
        "mkst_recessed_trench_drain_grate_4m":       (30.0, 36.0, 1.20),
        "mkst_rooftop_solar_fin_array_6m":           (28.0, 22.0, 1.18),
        "mkst_rooftop_hvac_air_handler_4m":          (32.0, 22.0, 1.26),
        "mkst_rooftop_access_bulkhead_4m":           (28.0, 16.0, 1.38),
        "mkst_exterior_conduit_cable_tray_6m":       (24.0, 15.0, 1.22),
        "mkst_fire_suppression_hydrant_pylon_2m":    (28.0, 18.0, 1.44),
        "mkst_kinetic_plaza_wind_sculpture_5m":      (28.0, 14.0, 1.54),
    }

    configure_cycles(scene, width=tile_w * 2, height=tile_h * 2, samples=t_spp, exposure=0.22)
    set_gradient_world(scene, "MkstStudioWorld", (0.20, 0.23, 0.28), (0.09, 0.12, 0.16), (0.05, 0.06, 0.07), strength=1.02)
    fl_mat = get_studio_floor_mat("MkstStudioFloor", base_col=(0.072, 0.080, 0.092))

    for idx, spec in enumerate(mkst.STREETSCAPE_CATALOG):
        pid = spec["id"]
        c_col = cat_colors.get(spec["category"], accent_col)
        r, c = idx // cols, idx % cols

        clear_scene_keep_cache(scene)
        az_deg, el_deg, d_mult = cam_overrides.get(pid, (30.0, 18.0, 1.26))
        obj = mk.stamp(cache, pid, loc=(0.0, 0.0, 0.0))
        bpy.context.view_layer.update()
        bmin, bmax = object_world_bounds([obj])
        center = (bmin + bmax) * 0.5
        ext = bmax - bmin
        radius = max(0.45, ext.length * 0.5)

        add_box_mesh(scene, "_studio_fl", (center.x, center.y, bmin.z - 0.06),
                     (max(36.0, radius * 16.0), max(36.0, radius * 16.0), 0.10), fl_mat)
        setup_studio_rig(scene, center, radius)

        az, el = math.radians(az_deg), math.radians(el_deg)
        dist = radius * 2.22 * d_mult
        eye = center + Vector((
            math.sin(az) * math.cos(el) * dist,
            -math.cos(az) * math.cos(el) * dist,
            math.sin(el) * dist,
        ))
        set_camera(scene, eye, center + Vector((0.0, 0.0, -ext.z * 0.04)), lens=46.0)
        tile_rgb = downsample_2x(render_to_u8(scene))

        x0 = pad_l + c * (tile_w + gap_x)
        y0 = top_y + r * (tile_h + gap_y)
        draw_rect(canvas, x0 - 1, y0 - 1, x0 + tile_w + 1, y0 + tile_h + 1, (38, 46, 58))
        canvas[y0:y0 + tile_h, x0:x0 + tile_w] = tile_rgb

        draw_rect(canvas, x0, y0, x0 + 4, y0 + 16, c_col)
        tris = mk._mesh_tri_count(cache[pid])
        t_lbl = f"{tris / 1000.0:.1f}K"
        bw = len(t_lbl) * 6 + 6
        draw_rect(canvas, x0 + tile_w - bw - 2, y0 + 2, x0 + tile_w - 2, y0 + 13, (12, 16, 22))
        draw_text(canvas, t_lbl, x0 + tile_w - bw + 1, y0 + 4, scale=1, col=(244, 214, 122))

        draw_rect(canvas, x0, y0 + tile_h - 15, x0 + tile_w, y0 + tile_h, (11, 15, 21))
        draw_rect(canvas, x0, y0 + tile_h - 15, x0 + tile_w, y0 + tile_h - 14, c_col)
        draw_text(canvas, short_label(pid, "mkst_"), x0 + 4, y0 + tile_h - 11, scale=1, col=(234, 240, 248))
        print(f"  [tile {idx + 1:02d}/{len(mkst.STREETSCAPE_CATALOG):02d}] {pid:44s} ({tris:6,d} tris)", flush=True)

    out_path = os.path.join(mkst.STREETSCAPE_OUT_DIR, "mkst_catalog_and_street_vignette.jpg")
    save_rgb_jpeg(out_path, canvas, quality=94)
    elapsed = round(time.time() - t0, 1)
    print(f"[preview_streetscape] Saved {out_path} ({W}x{H}) in {elapsed:.1f}s", flush=True)
    return {
        "output": out_path,
        "parts": len(mkst.STREETSCAPE_CATALOG),
        "total_tris": total_tris,
        "elapsed_s": elapsed,
    }


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-export", action="store_true")
    parser.add_argument("--vignette-samples", type=int, default=80)
    parser.add_argument("--tile-samples", type=int, default=48)
    args = parser.parse_args(argv)

    scene = bpy.context.scene
    summary = render_showcase_sheet(
        scene,
        export_glbs=not args.skip_export,
        v_spp=args.vignette_samples,
        t_spp=args.tile_samples,
    )
    print("\n================ URBAN STREETSCAPE SUMMARY ================", flush=True)
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
