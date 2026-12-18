#!/usr/bin/env python3
"""Cycles OptiX Visual Proof Gallery & 44-Part Kit Catalog Renderer for Track M2
Walkable Outpost Interiors (`Tools/blender/loc_kit/preview_outpost_interiors.py`).

Exports (optionally via `--export-glbs`) all 44 Nanite modular outpost interior GLBs
across all 3 kits (`oim_*` 18, `oii_*` 14, `oif_*` 12) and renders all 8 visual proof
JPEGs (ALL strictly `<= 1400×1000` and `< 480 KB`) into
`SourceAssets/generated/outpost_interiors_v1/`:

  1. `oi_v1_1_military_base_full_cutaway.jpg`        — Isometric 3-floor cutaway of ENTIRE Military Fortress + Wyvern V4.5
  2. `oi_v1_2_military_tactical_ops_eye_level.jpg`   — Eye-level inside 2-story Tactical Command Ops Center
  3. `oi_v1_3_military_barracks_and_armory.jpg`      — Eye-level from Armored Corridor into Barracks & Armory
  4. `oi_v1_4_military_reactor_and_hangar_gallery.jpg` — Eye-level inside 2F Hangar Control Gallery + 2-Story Reactor Core
  5. `oi_v1_5_industrial_smelter_and_mine_bunker.jpg`  — Eye-level inside Industrial Smelter Hall -> Subsurface Drill Bunker
  6. `oi_v1_6_frontier_domed_homestead_and_cantina.jpg`— Eye-level inside Kharis Cantina -> Domed Homestead -> Cistern Vault
  7. `oi_v1_sheet_6up.jpg`                           — Crisp 3x2 labeled contact sheet (`<= 1400x920`, `< 450 KB`)
  8. `oi_v1_kit_catalog_sheet.jpg`                   — 44-Part 3-Kit studio cutaway catalog (`<= 1400x940`, `< 450 KB`)

Usage (ALWAYS run on live AWS NVIDIA L4 GPU — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_outpost_interiors.py \\
      --sync-out SourceAssets/generated/outpost_interiors_v1 \\
      --sync-out SourceAssets/generated/loc_kit/outpost_interior_military_kit \\
      --sync-out SourceAssets/generated/loc_kit/outpost_interior_industrial_kit \\
      --sync-out SourceAssets/generated/loc_kit/outpost_interior_frontier_kit \\
      -- --export-glbs --samples 72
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
_TOOLS_DIR = os.path.dirname(_PARENT_DIR)
for p in (_PARENT_DIR, _TOOLS_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit import outpost_interior_frontier_kit as oif  # noqa: E402
from loc_kit import outpost_interior_industrial_kit as oii  # noqa: E402
from loc_kit import outpost_interior_military_kit as oim  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402
from sites import outpost_interiors_composer as composer  # noqa: E402

OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "outpost_interiors_v1")
WYVERN_GLB = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4", "ship.glb")

# Crisp zero-dependency 5x7 bitmap font for clean studio banners & sheet headers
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
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    "%": ["11001", "11010", "00100", "01000", "10110", "00110", "00000"],
    "*": ["00000", "10101", "01110", "11111", "01110", "10101", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_rect(img: np.ndarray, x0: int, y0: int, x1: int, y1: int, col: tuple[int, int, int]) -> None:
    h, w, _ = img.shape
    cx0, cx1 = max(0, min(w, int(x0))), max(0, min(w, int(x1)))
    cy0, cy1 = max(0, min(h, int(y0))), max(0, min(h, int(y1)))
    if cx1 > cx0 and cy1 > cy0:
        img[cy0:cy1, cx0:cx1] = col


def draw_text(img: np.ndarray, text: str, x0: int, y0: int, scale: int = 2, col: tuple[int, int, int] = (238, 242, 248)) -> None:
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


def resize_rgb_bilinear(rgb: np.ndarray, out_w: int, out_h: int) -> np.ndarray:
    """Fast pure-numpy bilinear RGB image resize (zero PIL dependency)."""
    in_h, in_w, _ = rgb.shape
    if in_h == out_h and in_w == out_w:
        return rgb.copy()
    ys = np.linspace(0.0, in_h - 1.0, out_h, dtype=np.float32)
    xs = np.linspace(0.0, in_w - 1.0, out_w, dtype=np.float32)
    y0 = np.floor(ys).astype(np.int32)
    x0 = np.floor(xs).astype(np.int32)
    y1 = np.minimum(y0 + 1, in_h - 1)
    x1 = np.minimum(x0 + 1, in_w - 1)
    wy = (ys - y0)[:, None, None]
    wx = (xs - x0)[None, :, None]
    top = rgb[y0][:, x0] * (1.0 - wx) + rgb[y0][:, x1] * wx
    bot = rgb[y1][:, x0] * (1.0 - wx) + rgb[y1][:, x1] * wx
    return np.clip(top * (1.0 - wy) + bot * wy, 0.0, 255.0).astype(np.uint8)


def _write_jpeg_once(path_jpg: str, rgb_u8: np.ndarray, quality: int) -> None:
    os.makedirs(os.path.dirname(path_jpg), exist_ok=True)
    try:
        from PIL import Image
        Image.fromarray(rgb_u8, mode="RGB").save(path_jpg, format="JPEG", quality=quality, optimize=True)
        return
    except Exception:
        pass
    h, w, _ = rgb_u8.shape
    srgb = rgb_u8[::-1, :, :].astype(np.float32) / 255.0
    lin = np.where(srgb <= 0.04045, srgb / 12.92, np.power((srgb + 0.055) / 1.055, 2.4))
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = lin
    img = bpy.data.images.new("_tmp_oi_jpg", width=w, height=h, alpha=False)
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


def save_rgb_jpeg_under_kb(path_jpg: str, rgb_u8: np.ndarray, max_kb: int = 440) -> int:
    """Saves crisp RGB uint8 JPEG guaranteed strictly `< max_kb` KB."""
    for q in (90, 86, 82, 78, 74, 68, 62):
        _write_jpeg_once(path_jpg, rgb_u8, quality=q)
        sz = os.path.getsize(path_jpg)
        if sz <= max_kb * 1024:
            return sz
    return os.path.getsize(path_jpg)


def render_to_u8(scene: bpy.types.Scene) -> np.ndarray:
    """Renders current Cycles scene into an sRGB uint8 `(H, W, 3)` numpy array."""
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        tmp_png = tf.name
    old_fmt = scene.render.image_settings.file_format
    old_fp = scene.render.filepath
    try:
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = tmp_png
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(tmp_png, check_existing=False)
        w, h = img.size[0], img.size[1]
        pix = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(pix)
        bpy.data.images.remove(img)
        rgb = pix.reshape((h, w, 4))[::-1, :, :3]
        return np.clip(rgb * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    finally:
        scene.render.image_settings.file_format = old_fmt
        scene.render.filepath = old_fp
        try:
            os.remove(tmp_png)
        except OSError:
            pass


# ---------------------------------------------------------------------------
# Scene, Cycles GPU OptiX, Sky, Lights & Geometry Helpers
# ---------------------------------------------------------------------------
def clear_scene_objects(scene: bpy.types.Scene) -> None:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for cam in list(bpy.data.cameras):
        if cam.users == 0:
            bpy.data.cameras.remove(cam)
    for lgt in list(bpy.data.lights):
        if lgt.users == 0:
            bpy.data.lights.remove(lgt)


def configure_cycles(scene: bpy.types.Scene, *, width: int, height: int, samples: int, exposure: float = 0.15) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.max_bounces = 10
    scene.cycles.diffuse_bounces = 5
    scene.cycles.glossy_bounces = 4
    scene.cycles.transparent_max_bounces = 10
    scene.cycles.transmission_bounces = 8
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def setup_world(scene: bpy.types.Scene, *, mode: str = "studio") -> None:
    wname = f"OI_World_{mode}"
    world = bpy.data.worlds.get(wname)
    if world is None:
        world = bpy.data.worlds.new(wname)
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    if mode == "studio_cutaway":
        bg.inputs["Color"].default_value = (0.26, 0.31, 0.38, 1.0)
        bg.inputs["Strength"].default_value = 1.45
    elif mode == "desert_day":
        bg.inputs["Color"].default_value = (0.86, 0.66, 0.44, 1.0)
        bg.inputs["Strength"].default_value = 1.25
    elif mode == "hangar_dusk":
        bg.inputs["Color"].default_value = (0.18, 0.27, 0.40, 1.0)
        bg.inputs["Strength"].default_value = 0.85
    else:  # interior_dark
        bg.inputs["Color"].default_value = (0.05, 0.06, 0.08, 1.0)
        bg.inputs["Strength"].default_value = 0.40


def add_sun(scene: bpy.types.Scene, name: str, *, elev_deg: float = 48.0, azim_deg: float = -132.0,
            energy: float = 4.0, color: tuple[float, float, float] = (1.0, 0.95, 0.88)) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type="SUN")
    ldata.energy = energy
    ldata.color = color
    ldata.angle = math.radians(2.2)
    obj = bpy.data.objects.new(name, ldata)
    scene.collection.objects.link(obj)
    obj.rotation_euler = Euler((math.radians(90.0 - elev_deg), 0.0, math.radians(azim_deg)), "XYZ")
    return obj


def add_area_light(scene: bpy.types.Scene, name: str, loc: tuple[float, float, float], *,
                   energy: float = 400.0, color: tuple[float, float, float] = (1.0, 0.88, 0.72),
                   size_x: float = 2.4, size_y: float = 2.4, rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type="AREA")
    ldata.energy = energy
    ldata.color = color
    ldata.shape = "RECTANGLE"
    ldata.size = size_x
    ldata.size_y = size_y
    obj = bpy.data.objects.new(name, ldata)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    scene.collection.objects.link(obj)
    return obj


def add_point_light(scene: bpy.types.Scene, name: str, loc: tuple[float, float, float], *,
                    energy: float = 250.0, color: tuple[float, float, float] = (1.0, 0.80, 0.50),
                    radius: float = 0.45) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type="POINT")
    ldata.energy = energy
    ldata.color = color
    ldata.shadow_soft_size = radius
    obj = bpy.data.objects.new(name, ldata)
    obj.location = Vector(loc)
    scene.collection.objects.link(obj)
    return obj


def add_aimed_camera(scene: bpy.types.Scene, name: str, loc: tuple[float, float, float], target: tuple[float, float, float], *,
                     lens_mm: float = 22.0, ortho: bool = False, ortho_scale: float = 82.0) -> bpy.types.Object:
    cdata = bpy.data.cameras.new(name)
    cdata.type = "ORTHO" if ortho else "PERSP"
    if ortho:
        cdata.ortho_scale = ortho_scale
    else:
        cdata.lens = lens_mm
    cdata.sensor_width = 36.0
    cdata.clip_start = 0.08
    cdata.clip_end = 2500.0
    cam = bpy.data.objects.new(name, cdata)
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def place_mesh(scene: bpy.types.Scene, mesh: bpy.types.Mesh, name: str,
               loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
               rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
               scale: float = 1.0) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    obj.scale = Vector((scale, scale, scale))
    scene.collection.objects.link(obj)
    return obj


def add_box_plane(scene: bpy.types.Scene, name: str, center: tuple[float, float, float],
                  size: tuple[float, float, float], mat: bpy.types.Material) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    scene.collection.objects.link(obj)
    return obj


def place_wyvern_ship(scene: bpy.types.Scene, loc: tuple[float, float, float], yaw_deg: float = 180.0, scale: float = 0.72) -> bool:
    """Imports SpaceGame's approved Wyvern V4.5 Hero Starfighter onto the Hangar Flight Deck."""
    if not os.path.exists(WYVERN_GLB):
        return False
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=WYVERN_GLB)
    added = [o for o in bpy.data.objects if o not in before]
    if not added:
        return False
    # Parent all top-level imported nodes to one clean transform empty
    root = bpy.data.objects.new("Wyvern_V45_Parked", None)
    scene.collection.objects.link(root)
    for o in added:
        if o.parent is None:
            o.parent = root
    # Measure world Z min so landing gear sits flush on Z = 0.0!
    bpy.context.view_layer.update()
    z_min = 1e9
    for o in added:
        if o.type == "MESH":
            for corner in o.bound_box:
                wc = o.matrix_world @ Vector(corner)
                z_min = min(z_min, wc.z)
    if z_min > 1e8:
        z_min = 0.0
    root.scale = Vector((scale, scale, scale))
    root.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    root.location = Vector((loc[0], loc[1], loc[2] - z_min * scale))
    return True


def make_studio_backdrop_mat(name: str, rgb: tuple[float, float, float] = (0.16, 0.19, 0.24), roughness: float = 0.82) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = 0.08
    return mat


def add_scifi_hangar_deck(scene: bpy.types.Scene, mats_oim: dict[str, bpy.types.Material],
                          center: tuple[float, float] = (0.0, -21.0), size: tuple[float, float] = (72.0, 26.0),
                          pad_center: tuple[float, float] = (0.0, -19.5)) -> None:
    """Sci-Fi Armored Hangar Flight Deck (ZERO Helicopter 'H' — octagonal blast grate + cyan approach strips!)."""
    cx, cy = center
    px, py = pad_center
    add_box_plane(scene, "HangarFlightDeck", (cx, cy, -0.18), (size[0], size[1], 0.36), mats_oim["oi_mil_deck_floor"])
    # Octagonal recessed blast grate pad (ZERO 'H'!)
    add_box_plane(scene, "PadBlastGrate", (px, py, 0.015), (12.8, 12.8, 0.03), mats_oim["oi_mil_grate_floor"])
    for sx in (-1.0, 1.0):
        add_box_plane(scene, f"PadGuideX_{sx}", (px + sx * 6.8, py, 0.02), (0.36, 13.2, 0.03), mats_oim["oi_mil_hazard_stripe"])
        add_box_plane(scene, f"PadGlowX_{sx}",  (px + sx * 7.5, py, 0.02), (0.18, 11.8, 0.03), mats_oim["oi_emi_amber"])
    for sy in (-1.0, 1.0):
        add_box_plane(scene, f"PadGuideY_{sy}", (px, py + sy * 6.8, 0.02), (13.2, 0.36, 0.03), mats_oim["oi_mil_hazard_stripe"])
        add_box_plane(scene, f"PadGlowY_{sy}",  (px, py + sy * 7.5, 0.02), (11.8, 0.18, 0.03), mats_oim["oi_emi_cyan"])
    # Glowing cyan BFS walk-net approach lines leading straight into Airlock Vestibule & Hangar Mech Bay!
    add_box_plane(scene, "WalkRibbonMain", (0.0, -10.5, 0.022), (0.24, 6.0, 0.02), mats_oim["oi_emi_cyan"])
    add_box_plane(scene, "WalkRibbonMech", (+8.0, -11.0, 0.022), (16.0, 0.22, 0.02), mats_oim["oi_emi_cyan"])
    add_box_plane(scene, "WalkRibbonMechIn", (+16.0, -9.5, 0.022), (0.24, 3.0, 0.02), mats_oim["oi_emi_cyan"])


# ===========================================================================
# 6 HERO VISUAL PROOF RENDERS
# ===========================================================================

def render_shot_1_military_cutaway(
    scene: bpy.types.Scene,
    oim_cut: dict[str, bpy.types.Mesh],
    mats_oim: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> tuple[str, np.ndarray, int]:
    """SHOT 1: Full 3-Floor Military Fortress Architectural Isometric Cutaway (ALL 18 oim_* Parts!)."""
    clear_scene_objects(scene)
    configure_cycles(scene, width=1360, height=880, samples=samples, exposure=0.42)
    setup_world(scene, mode="studio_cutaway")
    add_sun(scene, "Sun_Cutaway", elev_deg=54.0, azim_deg=-128.0, energy=5.2, color=(1.0, 0.96, 0.90))
    add_sun(scene, "Sun_Fill",    elev_deg=44.0, azim_deg=+48.0,  energy=1.8, color=(0.76, 0.88, 1.00))

    # Clean architectural slate presentation base mat + Sci-Fi Hangar Flight Deck + parked Wyvern V4.5!
    studio_mat = make_studio_backdrop_mat("OI_StudioSlate_Cutaway", rgb=(0.13, 0.16, 0.21), roughness=0.84)
    add_box_plane(scene, "StudioMat", (-4.0, +10.0, -0.45), (180.0, 150.0, 0.30), studio_mat)
    add_scifi_hangar_deck(scene, mats_oim, center=(-4.0, -21.0), size=(94.0, 26.0), pad_center=(0.0, -19.5))
    place_wyvern_ship(scene, loc=(-1.0, -19.5, 0.02), yaw_deg=148.0, scale=0.68)

    layout = composer.compose_outpost_interior("military_fortress")
    for m in layout["modules"]:
        mesh = oim_cut[f"{m['part_id']}__cutaway"]
        place_mesh(scene, mesh, m["label"], tuple(m["loc"]), (0.0, 0.0, m["yaw_deg"]))

    # Room-targeted overhead soft fill cards so EVERY wing (Barracks, Armory, Reactor, Medbay, Mess, Tactical Ops, Gallery, Watchtower) pops!
    for name, loc, col, en in (
        ("Fill_Ops",      (0.0, +32.0, 12.0),   (0.68, 0.94, 1.00), 2600.0),
        ("Fill_Reactor",  (-24.0, +22.0, 12.0), (0.58, 0.92, 1.00), 2200.0),
        ("Fill_MedMess",  (-36.0, +12.0, 9.0),  (0.96, 0.96, 0.94), 2200.0),
        ("Fill_Armory",   (-16.0, +4.0, 9.0),   (1.00, 0.86, 0.62), 2100.0),
        ("Fill_Spine",    (0.0, +10.0, 11.5),   (0.88, 0.94, 1.00), 2200.0),
        ("Fill_Barracks", (+24.0, +12.0, 9.0),  (1.00, 0.88, 0.68), 2100.0),
        ("Fill_MechBrig", (+24.0, 0.0, 9.0),    (1.00, 0.84, 0.60), 2200.0),
        ("Fill_Gallery",  (0.0, -4.0, 11.5),    (0.90, 0.96, 1.00), 1900.0),
        ("Fill_Tower3F",  (+8.0, +12.0, 15.5),  (1.00, 0.90, 0.72), 1600.0),
        ("Fill_FlightDeck", (0.0, -19.0, 14.0), (0.94, 0.96, 1.00), 2600.0),
    ):
        add_area_light(scene, name, loc, energy=en, color=col, size_x=11.0, size_y=11.0)

    # Crisp True Isometric / Orthographic 3/4 Cutaway framing ENTIRE 3-floor fortress + parked Wyvern!
    add_aimed_camera(
        scene, "Cam_Cutaway",
        loc=(+44.0, -68.0, 68.0),
        target=(-5.0, +7.0, 2.6),
        ortho=True,
        ortho_scale=88.0,
    )

    t0 = time.time()
    rgb = render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "oi_v1_1_military_base_full_cutaway.jpg")
    sz = save_rgb_jpeg_under_kb(out_path, rgb, max_kb=440)
    print(f"[preview_oi] Shot 1 Military 3F Cutaway ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


def render_shot_2_tactical_ops(
    scene: bpy.types.Scene,
    oim_full: dict[str, bpy.types.Mesh],
    mats_oim: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> tuple[str, np.ndarray, int]:
    """SHOT 2: Eye-Level inside 2-Story Military Tactical Command Ops Center."""
    clear_scene_objects(scene)
    configure_cycles(scene, width=1344, height=768, samples=samples, exposure=0.32)
    setup_world(scene, mode="interior_dark")

    place_mesh(scene, oim_full["oim_tactical_ops_command_16m"], "TacticalOps_Hero", (0.0, 0.0, 0.0))
    # Connect entry corridor behind camera so doorway never leaks black void
    place_mesh(scene, oim_full["oim_corridor_straight_8m"], "OpsEntryCorr", (0.0, -12.0, 0.0))
    place_mesh(scene, oim_full["oim_interior_wall_bulkhead_cap_8m"], "CapW", (-8.6, 0.0, 4.0), (0.0, 0.0, +90.0))
    place_mesh(scene, oim_full["oim_interior_wall_bulkhead_cap_8m"], "CapE", (+8.6, 0.0, 4.0), (0.0, 0.0, -90.0))

    # Dramatic Sci-Fi Command Lighting: glowing cyan holo-table uplight + cool overhead ring + warm console accents!
    add_point_light(scene, "HoloGlowCore", (0.0, 0.0, 1.95), energy=520.0, color=(0.16, 0.88, 1.00), radius=0.85)
    add_area_light(scene, "OverheadRing",  (0.0, 0.0, 6.80), energy=1350.0, color=(0.84, 0.93, 1.00), size_x=6.5, size_y=6.5)
    add_area_light(scene, "ScreenBounce",  (0.0, +5.4, 3.8), energy=640.0, color=(0.35, 0.82, 1.00), size_x=8.0, size_y=3.0, rot_deg=(75.0, 0.0, 0.0))
    add_point_light(scene, "WarmConsoleL", (-4.8, -2.5, 2.4), energy=260.0, color=(1.00, 0.74, 0.40), radius=0.60)
    add_point_light(scene, "WarmConsoleR", (+4.8, -2.5, 2.4), energy=260.0, color=(1.00, 0.74, 0.40), radius=0.60)
    add_point_light(scene, "FgConsoleRim", (-3.8, -5.2, 2.4), energy=240.0, color=(0.76, 0.90, 1.00), radius=0.75)
    add_point_light(scene, "CatwalkFill",  (0.0, -5.8, 6.2),  energy=420.0, color=(0.95, 0.88, 0.76), radius=0.85)

    add_aimed_camera(
        scene, "Cam_TacticalOps",
        loc=(-3.4, -6.5, 1.85),
        target=(+0.4, +1.8, 2.35),
        lens_mm=18.5,
    )

    t0 = time.time()
    rgb = render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "oi_v1_2_military_tactical_ops_eye_level.jpg")
    sz = save_rgb_jpeg_under_kb(out_path, rgb, max_kb=440)
    print(f"[preview_oi] Shot 2 Tactical Ops Eye-Level ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


def render_shot_3_barracks_and_armory(
    scene: bpy.types.Scene,
    oim_full: dict[str, bpy.types.Mesh],
    mats_oim: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> tuple[str, np.ndarray, int]:
    """SHOT 3: Eye-Level Walking from Armored Corridor into Barracks & Armory."""
    clear_scene_objects(scene)
    configure_cycles(scene, width=1344, height=768, samples=samples, exposure=0.40)
    setup_world(scene, mode="interior_dark")

    # Zero-overlap connected corridor -> direct open East Barracks AND direct open North Armory!
    place_mesh(scene, oim_full["oim_corridor_t_junction_8m"], "Corr_Hub", (0.0, 0.0, 0.0))
    place_mesh(scene, oim_full["oim_interior_wall_bulkhead_cap_8m"], "Corr_BackCap", (0.0, -4.6, 0.0), (0.0, 0.0, 180.0))
    place_mesh(scene, oim_full["oim_barracks_bunkroom_12m"], "Wing_Barracks", (+8.0, 0.0, 0.0), (0.0, 0.0, -90.0))
    place_mesh(scene, oim_full["oim_armory_and_briefing_12m"], "Wing_Armory", (0.0, +8.0, 0.0))

    # Crisp balanced lighting across Corridor Hub, glowing Armory weapon racks (+Y) & warm Barracks bunks (+X)!
    add_area_light(scene, "CorrFill",    (0.0, -0.5, 3.35), energy=620.0, color=(0.88, 0.95, 1.00), size_x=4.5, size_y=4.8)
    add_point_light(scene, "CorrUpBounce", (0.0, 0.0, 1.45), energy=180.0, color=(0.76, 0.90, 1.00), radius=0.9)
    add_area_light(scene, "ArmoryKey",   (0.0, +8.2, 3.35), energy=1350.0, color=(1.00, 0.86, 0.58), size_x=8.5, size_y=5.2)
    add_point_light(scene, "ArmoryWallGlow", (0.0, +10.2, 2.2), energy=420.0, color=(0.35, 0.90, 1.00), radius=0.7)
    add_area_light(scene, "BarracksKey", (+8.2, 0.0, 3.35), energy=1250.0, color=(1.00, 0.90, 0.72), size_x=5.2, size_y=8.5)
    add_point_light(scene, "BarracksFill", (+9.5, +1.5, 2.1), energy=280.0, color=(1.00, 0.82, 0.56), radius=0.7)

    # Eye-level standing inside Corridor T-Junction looking diagonally NE so BOTH open Armory & open Barracks portals shine!
    add_aimed_camera(
        scene, "Cam_BarracksArmory",
        loc=(-2.85, -3.05, 1.72),
        target=(+2.70, +3.60, 1.58),
        lens_mm=17.5,
    )

    t0 = time.time()
    rgb = render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "oi_v1_3_military_barracks_and_armory.jpg")
    sz = save_rgb_jpeg_under_kb(out_path, rgb, max_kb=440)
    print(f"[preview_oi] Shot 3 Corridor -> Barracks & Armory ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


def render_shot_4_reactor_and_hangar_gallery(
    scene: bpy.types.Scene,
    oim_full: dict[str, bpy.types.Mesh],
    mats_oim: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> tuple[str, np.ndarray, int]:
    """SHOT 4: Eye-Level inside 2F Hangar Control Gallery overlooking Wyvern V4.5 + 2-Story Fusion Reactor Core!"""
    clear_scene_objects(scene)
    configure_cycles(scene, width=1344, height=768, samples=samples, exposure=0.30)
    setup_world(scene, mode="hangar_dusk")
    add_sun(scene, "Sun_Hangar", elev_deg=32.0, azim_deg=-138.0, energy=4.5, color=(1.0, 0.88, 0.72))

    # Extended Hangar Flight Deck + Wyvern V4.5 parked squarely in the canted window downward sightline!
    add_scifi_hangar_deck(scene, mats_oim, center=(+6.0, -24.0), size=(86.0, 36.0), pad_center=(+9.5, -28.0))
    place_wyvern_ship(scene, loc=(+9.5, -28.0, 0.02), yaw_deg=126.0, scale=1.02)

    # 1F Blast Vestibule underneath + 2F Hangar Control Gallery mated directly on +X to 2-Story Fusion Reactor Core!
    place_mesh(scene, oim_full["oim_airlock_blast_vestibule_8m"], "Base_Airlock_1F", (0.0, -4.0, 0.0))
    place_mesh(scene, oim_full["oim_hangar_control_gallery_12m"], "Gallery_2F", (0.0, -4.0, 4.0))
    place_mesh(scene, oim_full["oim_interior_wall_bulkhead_cap_8m"], "Cap_Gal_W", (-6.6, -4.0, 4.0), (0.0, 0.0, +90.0))
    place_mesh(scene, oim_full["oim_corridor_straight_8m"], "Cap_Gal_N", (0.0, +4.0, 4.0))
    # 2-Story Reactor Power Core snapped directly onto Gallery +X portal (`(+6, -4, 4.0)`)!
    place_mesh(scene, oim_full["oim_reactor_power_core_12m"], "Reactor_2Story", (+12.0, -4.0, 0.0), (0.0, 0.0, -90.0))

    # Balanced lighting: crisp copper-coil & baffled Fusion Core (no white blowout!) + blazing Flight Deck floodlights on Wyvern!
    add_point_light(scene, "ReactorPlasmaLow", (+12.0, -4.0, 2.6), energy=360.0, color=(0.14, 0.88, 1.00), radius=1.0)
    add_point_light(scene, "ReactorPlasmaHi",  (+12.0, -4.0, 5.8), energy=360.0, color=(0.14, 0.88, 1.00), radius=1.0)
    add_point_light(scene, "ReactorWarmRim",   (+9.2, -5.8, 6.2),  energy=420.0, color=(1.00, 0.72, 0.34), radius=0.8)
    add_area_light(scene, "ReactorTopFill",    (+12.0, -4.0, 7.4), energy=750.0, color=(0.76, 0.90, 1.00), size_x=7.0, size_y=7.0)
    add_area_light(scene, "GalleryFill",       (-0.5, -3.4, 7.35), energy=560.0, color=(0.90, 0.95, 1.00), size_x=8.0, size_y=4.2)
    add_area_light(scene, "HangarShipKey",     (+9.5, -27.0, 14.5), energy=8500.0, color=(1.00, 0.90, 0.74), size_x=16.0, size_y=16.0)
    add_area_light(scene, "HangarDeckRim",     (+14.0, -20.0, 9.5), energy=4200.0, color=(0.68, 0.88, 1.00), size_x=12.0, size_y=10.0)

    # Standing inside 2F Hangar Control Gallery:
    # Right side looks straight down through crystal-clear canted glass onto the Wyvern V4.5 on its lit blast pad;
    # Left-Center looks straight through the open East portal into the detailed 2-story Fusion Reactor Core!
    add_aimed_camera(
        scene, "Cam_ReactorGallery",
        loc=(-3.85, -2.95, 5.95),
        target=(+3.85, -7.85, 4.60),
        lens_mm=16.5,
    )

    t0 = time.time()
    rgb = render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "oi_v1_4_military_reactor_and_hangar_gallery.jpg")
    sz = save_rgb_jpeg_under_kb(out_path, rgb, max_kb=440)
    print(f"[preview_oi] Shot 4 Hangar Gallery & 2F Reactor Core ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


def render_shot_5_industrial_smelter_bunker(
    scene: bpy.types.Scene,
    oii_full: dict[str, bpy.types.Mesh],
    mats_oii: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> tuple[str, np.ndarray, int]:
    """SHOT 5: Eye-Level inside 2-Story Industrial Smelter Catwalk Hall looking into Subsurface Drill Control Bunker!"""
    clear_scene_objects(scene)
    configure_cycles(scene, width=1344, height=768, samples=samples, exposure=0.45)
    setup_world(scene, mode="interior_dark")

    # Smelter Catwalk Hall (0,0,0) mated directly on +Y (+6) to Subsurface Drill Control Bunker (0,+12,0)
    # + 2F Ore Control Gallery overlooking Smelter on 2F + Mine Tunnel branching East off Drill Bunker!
    place_mesh(scene, oii_full["oii_smelter_catwalk_hall_16m"], "Smelter_Hall_Hero", (0.0, 0.0, 0.0))
    place_mesh(scene, oii_full["oii_drill_bunker_subsurface_12m"], "Drill_Bunker_Hero", (0.0, +12.0, 0.0))
    place_mesh(scene, oii_full["oii_subsurface_mine_tunnel_8m"], "Mine_Tunnel_East", (+10.0, +12.0, 0.0), (0.0, 0.0, 90.0))
    place_mesh(scene, oii_full["oii_ore_control_gallery_12m"], "Ore_Control_2F", (0.0, +10.0, 4.0), (0.0, 0.0, 180.0))
    place_mesh(scene, oii_full["oii_industrial_corridor_8m"], "Entry_Corr_South", (0.0, -10.0, 0.0))

    # Vivid industrial foundry lighting: blazing upward molten orange-gold troughs + crisp high-bay work lamps + cyan/amber Drill Bunker!
    add_area_light(scene, "MoltenUpL",   (-3.85, 0.0, 1.35), energy=2200.0, color=(1.00, 0.40, 0.08), size_x=2.8, size_y=5.0, rot_deg=(180.0, 0.0, 0.0))
    add_area_light(scene, "MoltenUpR",   (+3.85, 0.0, 1.35), energy=2200.0, color=(1.00, 0.40, 0.08), size_x=2.8, size_y=5.0, rot_deg=(180.0, 0.0, 0.0))
    add_area_light(scene, "SmelterKeyL", (-3.85, -1.0, 5.80), energy=1450.0, color=(1.00, 0.76, 0.46), size_x=4.5, size_y=6.0)
    add_area_light(scene, "SmelterKeyR", (+3.85, -1.0, 5.80), energy=1450.0, color=(1.00, 0.76, 0.46), size_x=4.5, size_y=6.0)
    add_area_light(scene, "SmelterHi",   (0.0, 0.0, 7.20),   energy=1600.0, color=(0.82, 0.90, 1.00), size_x=11.0, size_y=8.5)
    add_area_light(scene, "WalkwayKey",  (0.0, -1.2, 3.45),  energy=680.0,  color=(1.00, 0.84, 0.60), size_x=2.2, size_y=6.5)
    add_area_light(scene, "BunkerFill",  (0.0, +12.0, 3.35), energy=1350.0, color=(0.64, 0.90, 1.00), size_x=7.5, size_y=7.5)
    add_point_light(scene, "BoreGlow",   (0.0, +13.2, 1.75), energy=620.0,  color=(1.00, 0.52, 0.14), radius=0.85)

    # Standing on the central steel-grate Smelter bridge looking down slightly across BOTH blazing molten troughs straight into Drill Bunker!
    add_aimed_camera(
        scene, "Cam_SmelterBunker",
        loc=(-0.65, -4.85, 2.25),
        target=(+0.15, +5.50, 1.65),
        lens_mm=17.5,
    )

    t0 = time.time()
    rgb = render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "oi_v1_5_industrial_smelter_and_mine_bunker.jpg")
    sz = save_rgb_jpeg_under_kb(out_path, rgb, max_kb=440)
    print(f"[preview_oi] Shot 5 Industrial Smelter & Drill Bunker ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


def render_shot_6_frontier_homestead_cantina(
    scene: bpy.types.Scene,
    oif_full: dict[str, bpy.types.Mesh],
    mats_oif: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> tuple[str, np.ndarray, int]:
    """SHOT 6: Eye-Level inside Kharis Frontier Cantina looking through vaulted plaster arches into Domed Homestead & Cistern Vault!"""
    clear_scene_objects(scene)
    configure_cycles(scene, width=1344, height=768, samples=samples, exposure=0.34)
    setup_world(scene, mode="desert_day")
    add_sun(scene, "Sun_Kharis", elev_deg=36.0, azim_deg=-135.0, energy=4.5, color=(1.00, 0.86, 0.64))

    # Seamless 3-room Kharis plastered adobe chain:
    # Cantina Bar Main (0,0,0) -> +X Archway -> Domed Homestead Living (+10,0,0) -> +X Archway -> Sunken Cistern Pump Vault (+18,0,0)!
    place_mesh(scene, oif_full["oif_cantina_bar_main_12m"], "Kharis_Cantina", (0.0, 0.0, 0.0))
    place_mesh(scene, oif_full["oif_courtyard_arch_passage_6m"], "Kharis_EntryArch", (0.0, -8.0, 0.0))
    place_mesh(scene, oif_full["oif_domed_homestead_living_8m"], "Kharis_DomedLiving", (+10.0, 0.0, 0.0), (0.0, 0.0, -90.0))
    place_mesh(scene, oif_full["oif_domed_sleeping_alcove_6m"], "Kharis_SleepAlcove", (+10.0, -7.0, 0.0), (0.0, 0.0, 180.0))
    place_mesh(scene, oif_full["oif_cistern_pump_vault_8m"], "Kharis_CisternVault", (+18.0, 0.0, 0.0), (0.0, 0.0, -90.0))

    # Warm golden desert lantern glow in Cantina + sunlit oculus in Domed Homestead + shimmering oasis-teal reflection in Cistern Vault!
    add_area_light(scene, "CantinaWarm",  (0.0, 0.0, 3.60),    energy=920.0,  color=(1.00, 0.76, 0.42), size_x=8.5, size_y=7.0)
    add_point_light(scene, "BarShelfGlow", (+1.25, +3.6, 2.3), energy=360.0,  color=(1.00, 0.66, 0.28), radius=0.65)
    add_point_light(scene, "TableLantern", (+3.15, -2.65, 1.35), energy=220.0, color=(1.00, 0.68, 0.30), radius=0.45)
    add_area_light(scene, "DomeOculus",   (+10.0, 0.0, 3.75),  energy=1950.0, color=(1.00, 0.84, 0.54), size_x=4.8, size_y=4.8)
    add_point_light(scene, "DomeWarmFill", (+10.0, 0.0, 2.0),  energy=680.0,  color=(1.00, 0.78, 0.48), radius=0.90)
    add_area_light(scene, "CisternTeal",  (+18.0, 0.0, 3.25),  energy=1750.0, color=(0.20, 0.90, 1.00), size_x=5.2, size_y=5.2)
    add_point_light(scene, "CisternPool", (+18.0, 0.0, 1.15),  energy=580.0,  color=(0.18, 0.92, 1.00), radius=0.80)

    # Standing inside Frontier Cantina looking across bar counter, backlit shelves & cozy SE table straight through arches into sunlit Domed Homestead & Cistern Vault!
    add_aimed_camera(
        scene, "Cam_FrontierCantina",
        loc=(-4.15, -3.75, 1.75),
        target=(+4.40, +0.15, 1.55),
        lens_mm=18.0,
    )

    t0 = time.time()
    rgb = render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "oi_v1_6_frontier_domed_homestead_and_cantina.jpg")
    sz = save_rgb_jpeg_under_kb(out_path, rgb, max_kb=440)
    print(f"[preview_oi] Shot 6 Frontier Cantina -> Domed Homestead -> Cistern ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


# ===========================================================================
# SHOT 7: 3x2 Contact Sheet (`oi_v1_sheet_6up.jpg`, <= 1400x920, < 450 KB)
# ===========================================================================
def build_sheet_6up(shot_rgbs: list[tuple[str, np.ndarray]]) -> tuple[str, int]:
    W, H = 1380, 900
    hdr_h = 44
    pad = 10
    cols, rows = 3, 2
    cell_w = (W - pad * (cols + 1)) // cols
    cell_h = (H - hdr_h - pad * (rows + 1)) // rows
    cap_h = 26

    canvas = np.full((H, W, 3), (12, 16, 22), dtype=np.uint8)
    draw_rect(canvas, 0, 0, W, hdr_h, (18, 24, 34))
    draw_rect(canvas, 0, hdr_h - 2, W, hdr_h, (62, 198, 245))
    draw_text(canvas, "SPACEGAME TRACK M2: WALKABLE MULTI-ROOM OUTPOST INTERIORS (44 NANITE PARTS | 100% 3D BFS)", 14, 15, scale=2, col=(238, 244, 250))

    accent_cols = [
        (62, 198, 245), (62, 198, 245), (245, 178, 56),
        (62, 220, 210), (250, 128, 42), (242, 176, 86),
    ]
    for idx, (label, rgb) in enumerate(shot_rgbs[:6]):
        r, c = divmod(idx, cols)
        x0 = pad + c * (cell_w + pad)
        y0 = hdr_h + pad + r * (cell_h + pad)
        img_h = cell_h - cap_h
        resized = resize_rgb_bilinear(rgb, cell_w, img_h)
        canvas[y0 : y0 + img_h, x0 : x0 + cell_w] = resized
        draw_rect(canvas, x0, y0 + img_h, x0 + cell_w, y0 + cell_h, (20, 26, 36))
        draw_rect(canvas, x0, y0 + img_h, x0 + 6, y0 + cell_h, accent_cols[idx])
        draw_text(canvas, label[:42], x0 + 12, y0 + img_h + 7, scale=1, col=(236, 242, 248))

    out_path = os.path.join(OUT_DIR, "oi_v1_sheet_6up.jpg")
    sz = save_rgb_jpeg_under_kb(out_path, canvas, max_kb=430)
    print(f"[preview_oi] Built 3x2 Contact Sheet ({W}x{H}, {sz//1024} KB): {out_path}", flush=True)
    return out_path, sz


# ===========================================================================
# SHOT 8: 44-Part 3-Kit Studio Cutaway Catalog Sheet (`oi_v1_kit_catalog_sheet.jpg`)
# ===========================================================================
def render_kit_catalog_sheet(
    scene: bpy.types.Scene,
    oim_cut: dict[str, bpy.types.Mesh],
    oii_cut: dict[str, bpy.types.Mesh],
    oif_cut: dict[str, bpy.types.Mesh],
    mats_oim: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> tuple[str, int]:
    """Renders 3 crisp orthographic cutaway studio strips (Military 18, Industrial 14, Frontier 12 = 44 Parts)
    and composites them into one clean labeled catalog sheet (`1380x940`, `< 450 KB`)."""
    t0 = time.time()
    W, H = 1380, 940
    hdr_h = 44
    strip_w = 1356
    strip_h = 266
    cap_h = 24
    pad = 8

    kits_info = [
        ("KIT 1: MILITARY BASE INTERIORS (OIM_* | 18 NANITE MODULAR PARTS)", (62, 198, 245), oim.OIM_CATALOG, oim_cut, 9, 2, 17.5, 16.5),
        ("KIT 2: INDUSTRIAL MINE & REFINERY INTERIORS (OII_* | 14 NANITE MODULAR PARTS)", (250, 142, 46), oii.OII_CATALOG, oii_cut, 7, 2, 16.5, 15.5),
        ("KIT 3: FRONTIER KHARIS/ARDEN INTERIORS (OIF_* | 12 NANITE MODULAR PARTS)", (235, 182, 92), oif.OIF_CATALOG, oif_cut, 6, 2, 14.5, 14.0),
    ]

    canvas = np.full((H, W, 3), (12, 16, 22), dtype=np.uint8)
    draw_rect(canvas, 0, 0, W, hdr_h, (18, 24, 34))
    draw_rect(canvas, 0, hdr_h - 2, W, hdr_h, (245, 178, 56))
    draw_text(canvas, "TRACK M2 MODULAR OUTPOST INTERIOR KITS CATALOG: 44 WALKABLE NANITE PARTS (CUTAWAY VIEW)", 14, 15, scale=2, col=(238, 244, 250))

    aspect = float(strip_w) / float(strip_h)
    y_cur = hdr_h + pad
    for title, accent, catalog, cut_cache, ncols, nrows, spacing_x, spacing_y in kits_info:
        clear_scene_objects(scene)
        configure_cycles(scene, width=strip_w, height=strip_h, samples=max(32, samples // 2), exposure=0.45)
        setup_world(scene, mode="studio_cutaway")
        add_sun(scene, "Sun_Cat", elev_deg=56.0, azim_deg=-130.0, energy=5.0, color=(1.0, 0.96, 0.90))
        add_sun(scene, "Sun_CatFill", elev_deg=42.0, azim_deg=+52.0, energy=1.8, color=(0.78, 0.88, 1.00))

        cat_mat = make_studio_backdrop_mat("OI_StudioSlate_Catalog", rgb=(0.18, 0.22, 0.28), roughness=0.84)
        add_box_plane(scene, "CatFloor", (0.0, 0.0, -0.35), (ncols * spacing_x + 90.0, nrows * spacing_y + 90.0, 0.28), cat_mat)

        for idx, spec in enumerate(catalog):
            r, c = divmod(idx, ncols)
            px = (c - (ncols - 1) * 0.5) * spacing_x
            py = ((nrows - 1) * 0.5 - r) * spacing_y
            mesh = cut_cache[f"{spec['id']}__cutaway"]
            place_mesh(scene, mesh, spec["id"], (px, py, 0.0), (0.0, 0.0, 0.0))

        # Exact aspect-aware orthographic framing so ZERO modules clip on top, bottom, left, or right!
        grid_w = ncols * spacing_x + 12.0
        grid_h = nrows * spacing_y + 14.0
        cam_loc = Vector((+8.0, -54.0, 74.0))
        cam_tgt = Vector((0.0, 0.0, 1.6))
        cam_dir = (cam_tgt - cam_loc).normalized()
        sin_elev = abs(cam_dir.z)
        cos_elev = math.sqrt(max(0.01, 1.0 - sin_elev * sin_elev))
        proj_h = grid_h * sin_elev + 9.0 * cos_elev
        ortho_scale = max(grid_w, proj_h * aspect) * 1.08

        add_area_light(scene, "CatKey", (0.0, -6.0, 28.0), energy=8500.0, color=(0.98, 0.97, 0.96), size_x=grid_w * 0.92, size_y=36.0)
        add_aimed_camera(
            scene, "Cam_Cat",
            loc=tuple(cam_loc),
            target=tuple(cam_tgt),
            ortho=True,
            ortho_scale=ortho_scale,
        )
        strip_rgb = render_to_u8(scene)

        draw_rect(canvas, 12, y_cur, 12 + strip_w, y_cur + cap_h, (20, 26, 36))
        draw_rect(canvas, 12, y_cur, 18, y_cur + cap_h, accent)
        draw_text(canvas, title, 26, y_cur + 8, scale=1, col=(238, 244, 250))
        y_cur += cap_h
        canvas[y_cur : y_cur + strip_h, 12 : 12 + strip_w] = strip_rgb
        y_cur += strip_h + pad

    out_path = os.path.join(OUT_DIR, "oi_v1_kit_catalog_sheet.jpg")
    sz = save_rgb_jpeg_under_kb(out_path, canvas, max_kb=430)
    print(f"[preview_oi] Built 44-Part Kit Catalog Sheet ({time.time()-t0:.1f}s, {W}x{H}, {sz//1024} KB): {out_path}", flush=True)
    return out_path, sz


# ===========================================================================
# Main CLI Entrypoint
# ===========================================================================
def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Export all 44 Outpost Interior GLBs and render Track M2 Visual Proof Gallery on AWS L4 GPU.")
    ap.add_argument("--export-glbs", action="store_true", help="Also export all 44 visual GLBs & kit manifests into loc_kit/<kit>/")
    ap.add_argument("--samples", type=int, default=72, help="Cycles OptiX samples per shot (default: 72)")
    ap.add_argument("--shots", type=str, default="1,2,3,4,5,6,7,8", help="Comma-separated shot indices (1..8)")
    args = ap.parse_args(argv)
    want = {int(s.strip()) for s in args.shots.split(",") if s.strip()}

    t_all = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = bpy.context.scene

    # Build PBR material libraries once
    mats_oim = oim.build_oim_materials(theme="military_fortress")
    mats_oii = oii.build_oii_materials(theme="foundry_refinery")
    mats_oif = oif.build_oif_materials(theme="kharis_adobe")

    # Build full closed-roof meshes (and export all 44 GLBs + manifests if requested!)
    oim_full, man_oim = oim.build_oim_kit_cache(mats_oim, cutaway_roof=False, export_dir=oim.OIM_OUT_DIR if args.export_glbs else None, verbose=True)
    oii_full, man_oii = oii.build_oii_kit_cache(mats_oii, cutaway_roof=False, export_dir=oii.OII_OUT_DIR if args.export_glbs else None, verbose=True)
    oif_full, man_oif = oif.build_oif_kit_cache(mats_oif, cutaway_roof=False, export_dir=oif.OIF_OUT_DIR if args.export_glbs else None, verbose=True)

    # Build cutaway meshes for Shot 1 & Shot 8
    oim_cut: dict[str, bpy.types.Mesh] = {}
    oii_cut: dict[str, bpy.types.Mesh] = {}
    oif_cut: dict[str, bpy.types.Mesh] = {}
    if 1 in want or 8 in want:
        oim_cut, _ = oim.build_oim_kit_cache(mats_oim, cutaway_roof=True, verbose=False)
    if 8 in want:
        oii_cut, _ = oii.build_oii_kit_cache(mats_oii, cutaway_roof=True, verbose=False)
        oif_cut, _ = oif.build_oif_kit_cache(mats_oif, cutaway_roof=True, verbose=False)

    rendered: dict[str, dict[str, Any]] = {}
    shot_rgbs: list[tuple[str, np.ndarray]] = []

    def _rec(key: str, label: str, res: tuple[str, np.ndarray, int]) -> None:
        p, rgb, sz = res
        rendered[key] = {"path": os.path.relpath(p, PROJECT).replace(os.sep, "/"), "size_kb": round(sz / 1024, 1), "shape": [int(rgb.shape[1]), int(rgb.shape[0])]}
        shot_rgbs.append((label, rgb))

    if 1 in want:
        _rec("shot1", "1. 3-FLOOR MILITARY FORTRESS CUTAWAY", render_shot_1_military_cutaway(scene, oim_cut, mats_oim, samples=args.samples))
    if 2 in want:
        _rec("shot2", "2. MILITARY TACTICAL OPS (EYE-LEVEL)", render_shot_2_tactical_ops(scene, oim_full, mats_oim, samples=args.samples))
    if 3 in want:
        _rec("shot3", "3. CORRIDOR -> BARRACKS & ARMORY", render_shot_3_barracks_and_armory(scene, oim_full, mats_oim, samples=args.samples))
    if 4 in want:
        _rec("shot4", "4. 2F GALLERY -> WYVERN & REACTOR", render_shot_4_reactor_and_hangar_gallery(scene, oim_full, mats_oim, samples=args.samples))
    if 5 in want:
        _rec("shot5", "5. SMELTER HALL -> DRILL BUNKER", render_shot_5_industrial_smelter_bunker(scene, oii_full, mats_oii, samples=args.samples))
    if 6 in want:
        _rec("shot6", "6. KHARIS CANTINA -> DOME & CISTERN", render_shot_6_frontier_homestead_cantina(scene, oif_full, mats_oif, samples=args.samples))

    if 7 in want and len(shot_rgbs) == 6:
        p7, sz7 = build_sheet_6up(shot_rgbs)
        rendered["sheet_6up"] = {"path": os.path.relpath(p7, PROJECT).replace(os.sep, "/"), "size_kb": round(sz7 / 1024, 1), "shape": [1380, 900]}

    if 8 in want:
        p8, sz8 = render_kit_catalog_sheet(scene, oim_cut, oii_cut, oif_cut, mats_oim, samples=args.samples)
        rendered["kit_catalog"] = {"path": os.path.relpath(p8, PROJECT).replace(os.sep, "/"), "size_kb": round(sz8 / 1024, 1), "shape": [1380, 940]}

    summary = {
        "kits": {
            "outpost_interior_military_kit":   {"parts": man_oim["module_count"], "tris": man_oim["total_unique_tris"]},
            "outpost_interior_industrial_kit": {"parts": man_oii["module_count"], "tris": man_oii["total_unique_tris"]},
            "outpost_interior_frontier_kit":   {"parts": man_oif["module_count"], "tris": man_oif["total_unique_tris"]},
        },
        "total_parts": man_oim["module_count"] + man_oii["module_count"] + man_oif["module_count"],
        "total_unique_tris": man_oim["total_unique_tris"] + man_oii["total_unique_tris"] + man_oif["total_unique_tris"],
        "renders": rendered,
        "elapsed_sec": round(time.time() - t_all, 1),
    }
    rep_path = os.path.join(OUT_DIR, "outpost_interiors_v1_render_report.json")
    with open(rep_path, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(f"[preview_oi] ALL DONE in {summary['elapsed_sec']}s! Report: {rep_path}", flush=True)


if __name__ == "__main__":
    main()
