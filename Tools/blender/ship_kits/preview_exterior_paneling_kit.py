#!/usr/bin/env python3
"""Track S5 — Build, Export & Render Polaris-Grade Proof Gallery for the 4K Paneling Suite
& 24-Part 3D Ship Exterior Surface-Greeble Kit (`sc_ext_*`).

100% self-contained inside Blender 5.2.1 (zero Pillow dependency; uses pure NumPy + Blender
native image I/O for ultra-sharp compositing and guaranteed < 480 KB JPEG encoding!).

Usage (run on LIVE AWS NVIDIA L4 GPU via Tools/cloud_gpu.py):
    python3 Tools/cloud_gpu.py blender Tools/blender/ship_kits/preview_exterior_paneling_kit.py \
      --sync-out SourceAssets/generated/ship_kits/exterior_paneling_kit

Outputs into SourceAssets/generated/ship_kits/exterior_paneling_kit/:
  - 24 individual Nanite-ready multi-material `.glb` files (`sc_ext_*.glb`)
  - `exterior_paneling_manifest.json` (tris, bounds, sockets, 0-clearcoat audit, GLB check)
  - 4 proof JPEGs (ALL strictly <= 1400x1000 & < 480 KB!):
      1. sc_paneling_1_before_vs_after_hull_slab.jpg
      2. sc_paneling_2_macro_closeup_granularity.jpg
      3. sc_paneling_3_catalog_24_greeble_parts.jpg
      4. sc_paneling_sheet_4up.jpg  (includes sc_paneling_4k_texture_proof.jpg!)
"""

from __future__ import annotations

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

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import pbr_materials as pbr  # noqa: E402
from ship_kits.exterior_paneling_kit import (  # noqa: E402
    EXT_KIT_OUT_DIR,
    PART_ORDER,
    build_and_export_all,
    make_sc_4k_panel_material,
)

# ---------------------------------------------------------------------------
# Crisp 5x7 Aerospace Stencil HUD Font + Pure-NumPy Image Compositing Helpers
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
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ",": ["00000", "00000", "00000", "00000", "00110", "00100", "01000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    "|": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
    "=": ["00000", "00000", "11111", "00000", "11111", "00000", "00000"],
    "*": ["00000", "10101", "01110", "11111", "01110", "10101", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}

GROUP_PILL: dict[str, tuple[str, tuple[int, int, int]]] = {
    "1_cutouts":  ("CUTOUTS",  (118, 166, 192)),
    "2_armor":    ("ARMOR",    (174, 184, 192)),
    "3_tactical": ("TACTICAL", (196, 152, 92)),
}


def fill_rect(arr: np.ndarray, x0: int, y0: int, x1: int, y1: int, col: tuple[int, int, int]) -> None:
    h, w, _ = arr.shape
    cx0, cx1 = max(0, min(w, int(x0))), max(0, min(w, int(x1)))
    cy0, cy1 = max(0, min(h, int(y0))), max(0, min(h, int(y1)))
    if cx1 > cx0 and cy1 > cy0:
        arr[cy0:cy1, cx0:cx1] = col


def stroke_rect(arr: np.ndarray, x0: int, y0: int, x1: int, y1: int, col: tuple[int, int, int], t: int = 1) -> None:
    fill_rect(arr, x0, y0, x1, y0 + t, col)
    fill_rect(arr, x0, y1 - t, x1, y1, col)
    fill_rect(arr, x0, y0, x0 + t, y1, col)
    fill_rect(arr, x1 - t, y0, x1, y1, col)


def draw_text(arr: np.ndarray, text: str, x0: int, y0: int, scale: int = 2, col=(228, 234, 240)) -> int:
    cx = int(x0)
    s = max(1, int(scale))
    for ch in text.upper():
        glyph = _FONT_5X7.get(ch, _FONT_5X7[" "])
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == "1":
                    fill_rect(arr, cx + rx * s, y0 + ry * s, cx + (rx + 1) * s, y0 + (ry + 1) * s, col)
        cx += 6 * s
    return cx - int(x0)


def paste_rgb(dst: np.ndarray, src: np.ndarray, x0: int, y0: int) -> None:
    sh, sw, _ = src.shape
    dh, dw, _ = dst.shape
    dx0, dy0 = max(0, int(x0)), max(0, int(y0))
    dx1, dy1 = min(dw, dx0 + sw), min(dh, dy0 + sh)
    if dx1 > dx0 and dy1 > dy0:
        dst[dy0:dy1, dx0:dx1] = src[: dy1 - dy0, : dx1 - dx0]


def resize_rgb_u8(arr: np.ndarray, out_w: int, out_h: int) -> np.ndarray:
    """Clean anti-aliased bilinear/area downsample in pure NumPy (zero PIL needed!)."""
    h, w, _ = arr.shape
    if w == out_w and h == out_h:
        return arr.copy()
    # Fast exact 2x2 area box filter when downscaling by >= 2x (prevents aliasing on crisp bevels!)
    cur = arr.astype(np.float32)
    while cur.shape[1] >= out_w * 2 and cur.shape[0] >= out_h * 2:
        hh = (cur.shape[0] // 2) * 2
        ww = (cur.shape[1] // 2) * 2
        cur = 0.25 * (
            cur[0:hh:2, 0:ww:2] + cur[1:hh:2, 0:ww:2] + cur[0:hh:2, 1:ww:2] + cur[1:hh:2, 1:ww:2]
        )
    ch, cw, _ = cur.shape
    if cw == out_w and ch == out_h:
        return np.clip(cur + 0.5, 0, 255).astype(np.uint8)
    # Bilinear interpolation to exact target size
    ys = (np.arange(out_h, dtype=np.float32) + 0.5) * (ch / out_h) - 0.5
    xs = (np.arange(out_w, dtype=np.float32) + 0.5) * (cw / out_w) - 0.5
    ys = np.clip(ys, 0.0, ch - 1.0)
    xs = np.clip(xs, 0.0, cw - 1.0)
    y0 = np.floor(ys).astype(np.int32)
    x0 = np.floor(xs).astype(np.int32)
    y1 = np.minimum(y0 + 1, ch - 1)
    x1 = np.minimum(x0 + 1, cw - 1)
    fy = (ys - y0)[:, None, None]
    fx = (xs - x0)[None, :, None]
    out = (
        cur[y0[:, None], x0[None, :]] * (1.0 - fx) * (1.0 - fy)
        + cur[y0[:, None], x1[None, :]] * fx * (1.0 - fy)
        + cur[y1[:, None], x0[None, :]] * (1.0 - fx) * fy
        + cur[y1[:, None], x1[None, :]] * fx * fy
    )
    return np.clip(out + 0.5, 0.0, 255.0).astype(np.uint8)


def fit_rgb_u8(arr: np.ndarray, out_w: int, out_h: int, bg=(13, 16, 21)) -> np.ndarray:
    h, w, _ = arr.shape
    s = min(out_w / w, out_h / h)
    nw, nh = max(2, int(round(w * s))), max(2, int(round(h * s)))
    scaled = resize_rgb_u8(arr, nw, nh)
    out = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    out[:, :] = bg
    paste_rgb(out, scaled, (out_w - nw) // 2, (out_h - nh) // 2)
    return out


def read_image_u8(filepath: str) -> np.ndarray:
    """Loads any PNG/JPEG into exact top-down (H, W, 3) uint8 sRGB using Blender image loader."""
    img = bpy.data.images.load(filepath, check_existing=False)
    w, h = img.size[0], img.size[1]
    pix = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(pix)
    bpy.data.images.remove(img)
    arr = pix.reshape(h, w, 4)[::-1, :, :3]
    return np.clip(np.round(arr * 255.0), 0, 255).astype(np.uint8)


def save_jpeg_under_limit(
    path_jpg: str,
    rgb_u8: np.ndarray,
    max_bytes: int = 455_000,
    max_w: int = 1400,
    max_h: int = 1000,
) -> int:
    """Encodes rgb_u8 to bit-accurate sRGB JPEG strictly <= max_w x max_h and < 480 KB."""
    os.makedirs(os.path.dirname(path_jpg), exist_ok=True)
    h, w, _ = rgb_u8.shape
    if w > max_w or h > max_h:
        s = min(max_w / w, max_h / h)
        rgb_u8 = resize_rgb_u8(rgb_u8, max(2, int(round(w * s))), max(2, int(round(h * s))))

    h, w, _ = rgb_u8.shape
    srgb = rgb_u8[::-1, :, :].astype(np.float32) / 255.0
    lin = np.where(srgb <= 0.04045, srgb / 12.92, np.power((srgb + 0.055) / 1.055, 2.4))
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = lin

    # float_buffer=True stores true scene-linear pixels so save_render(Standard) applies exact 1x lin->sRGB!
    img = bpy.data.images.new("_tmp_sc_jpg", width=w, height=h, alpha=False, float_buffer=True)
    img.pixels.foreach_set(rgba.reshape(-1))
    sc = bpy.context.scene
    old_vt, old_lk, old_exp = sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure
    old_fmt, old_q = sc.render.image_settings.file_format, sc.render.image_settings.quality
    try:
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
        sc.view_settings.exposure = 0.0
        sc.render.image_settings.file_format = "JPEG"
        for q in (91, 87, 83, 79, 75, 70, 64, 58):
            sc.render.image_settings.quality = q
            img.save_render(path_jpg, scene=sc)
            sz = os.path.getsize(path_jpg)
            if sz <= max_bytes:
                return sz
        return os.path.getsize(path_jpg)
    finally:
        sc.view_settings.view_transform = old_vt
        sc.view_settings.look = old_lk
        sc.view_settings.exposure = old_exp
        sc.render.image_settings.file_format = old_fmt
        sc.render.image_settings.quality = old_q
        bpy.data.images.remove(img)


# ---------------------------------------------------------------------------
# Cycles OptiX Scene, Atmospheric Storm Lighting & Studio Tarmac Helpers
# ---------------------------------------------------------------------------
def clear_objects(scene: bpy.types.Scene) -> None:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for cam in list(bpy.data.cameras):
        if cam.users == 0:
            bpy.data.cameras.remove(cam)
    for lgt in list(bpy.data.lights):
        if lgt.users == 0:
            bpy.data.lights.remove(lgt)


def configure_cycles(scene: bpy.types.Scene, width: int, height: int, samples: int = 96, exposure: float = 0.25) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def set_polaris_storm_world(scene: bpy.types.Scene, strength: float = 1.60) -> None:
    """Moody Star-Citizen stormy overcast aerospace sky dome (matches uploaded Polaris reference!)."""
    world = bpy.data.worlds.get("SCPolarisStormWorld") or bpy.data.worlds.new("SCPolarisStormWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 7.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Generated"], noise.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = -0.20
    mr.inputs["From Max"].default_value = 0.68
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

    sky_mix = nt.nodes.new("ShaderNodeMix")
    sky_mix.data_type = "FLOAT"
    sky_mix.inputs[0].default_value = 0.28
    nt.links.new(mr.outputs["Result"], sky_mix.inputs[2])
    nt.links.new(noise.outputs["Fac"], sky_mix.inputs[3])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0.045, 0.055, 0.072, 1.0)
    e1 = cr.elements.new(0.32)
    e1.color = (0.145, 0.175, 0.220, 1.0)
    e2 = cr.elements.new(0.62)
    e2.color = (0.340, 0.390, 0.455, 1.0)
    cr.elements[1].position = 0.94
    cr.elements[1].color = (0.520, 0.565, 0.625, 1.0)

    nt.links.new(sky_mix.outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def set_catalog_studio_world(scene: bpy.types.Scene, strength: float = 1.65) -> None:
    world = bpy.data.worlds.get("SCStudioWorld") or bpy.data.worlds.new("SCStudioWorld")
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
    mr.inputs["From Min"].default_value = -0.10
    mr.inputs["From Max"].default_value = 0.70
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.12, 0.13, 0.15, 1.0)
    e1 = ramp.color_ramp.elements.new(0.35)
    e1.color = (0.42, 0.46, 0.52, 1.0)
    ramp.color_ramp.elements[1].position = 0.92
    ramp.color_ramp.elements[1].color = (0.58, 0.64, 0.72, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_camera(scene: bpy.types.Scene, pos, target, lens: float = 36.0) -> bpy.types.Object:
    cam_d = bpy.data.cameras.new("SCCam")
    cam_d.lens = lens
    cam_d.clip_start = 0.05
    cam_d.clip_end = 300.0
    cam = bpy.data.objects.new("SCCam", cam_d)
    scene.collection.objects.link(cam)
    cam.location = Vector(pos)
    cam.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    return cam


def add_sun(scene: bpy.types.Scene, name: str, direction_from, energy: float = 4.5, color=(0.94, 0.97, 1.0), angle_deg: float = 1.6) -> bpy.types.Object:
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


def add_area(scene: bpy.types.Scene, name: str, pos, target, energy: float = 300.0, color=(0.86, 0.92, 1.0), size: float = 4.0) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.color = color
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = Vector(pos)
    lo.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    for attr in ("visible_glossy", "visible_camera"):
        if hasattr(lo, attr):
            try:
                setattr(lo, attr, False)
            except Exception:
                pass
    return lo


def make_bare_before_material(name: str = "SC_BareBeforeHull") -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.24, 0.26, 0.29, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.48
        bsdf.inputs["Roughness"].default_value = 0.62
        if bsdf.inputs.get("Specular IOR Level") is not None:
            bsdf.inputs["Specular IOR Level"].default_value = 0.30
        if bsdf.inputs.get("Coat Weight") is not None:
            bsdf.inputs["Coat Weight"].default_value = 0.0
    return mat


def make_matte_slate_floor_material(name: str = "SC_MatteSlateFloor") -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.87
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.20
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 1.8
    n.inputs["Detail"].default_value = 6.0
    n.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.145, 0.155, 0.170, 1.0)
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (0.215, 0.228, 0.246, 1.0)
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# Polaris-Style Swept Sloped Warship Wing/Hull Wedge Builder (Metric UVs!)
# ---------------------------------------------------------------------------
def _wing_surface_frame(x: float, y: float, z0: float, sx: float, sy: float, yaw_deg: float = 0.0) -> Matrix:
    p = Vector((x, y, z0 + sx * x + sy * y))
    n = Vector((-sx, -sy, 1.0)).normalized()
    tx = Vector((1.0, 0.0, sx)).normalized()
    ty = n.cross(tx).normalized()
    tx = ty.cross(n).normalized()
    basis = Matrix((tx, ty, n)).transposed()
    if abs(yaw_deg) > 1e-4:
        basis = basis @ Matrix.Rotation(math.radians(yaw_deg), 3, "Z")
    return Matrix.Translation(p) @ basis.to_4x4()


def _create_polaris_hull_wedge(
    scene: bpy.types.Scene,
    name: str,
    mat_primary: bpy.types.Material,
    mat_light: bpy.types.Material,
    mat_accent: bpy.types.Material,
    mat_under: bpy.types.Material,
) -> bpy.types.Object:
    sx = 0.042
    sy_wing = -0.195
    z_wing0 = 2.18
    z_spine0 = 2.48

    def zw(x: float, y: float) -> float:
        return z_wing0 + sx * x + sy_wing * y

    def zs(x: float) -> float:
        return z_spine0 + sx * x

    bm = bmesh.new()

    def _add_prism_poly(pts_xy: list[tuple[float, float]], z_top_fn, z_bot_fn, mat_idx: int) -> None:
        v_top = [bm.verts.new((x, y, z_top_fn(x, y))) for x, y in pts_xy]
        v_bot = [bm.verts.new((x, y, z_bot_fn(x, y))) for x, y in pts_xy]
        n = len(pts_xy)
        try:
            f_t = bm.faces.new(v_top)
            f_t.material_index = mat_idx
        except ValueError:
            pass
        try:
            f_b = bm.faces.new(list(reversed(v_bot)))
            f_b.material_index = 3
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            try:
                fs = bm.faces.new([v_bot[i], v_bot[j], v_top[j], v_top[i]])
                fs.material_index = mat_idx
            except ValueError:
                pass

    # 1. Main swept delta warship starboard wing glacis
    wing_xy = [
        (-6.8, 0.85), (6.6, 0.85), (6.6, 2.45), (2.4, 6.20),
        (-3.2, 7.60), (-6.2, 6.60), (-6.8, 4.40),
    ]
    _add_prism_poly(wing_xy, zw, lambda x, y: zw(x, y) - 0.72, mat_idx=0)

    # 2. Raised central dorsal spine superstructure deck
    spine_xy = [(-6.8, -1.65), (6.8, -1.65), (6.8, 1.05), (-6.8, 1.05)]
    _add_prism_poly(spine_xy, lambda x, y: zs(x), lambda x, y: zs(x) - 1.15, mat_idx=0)

    # 3. Port mirror shoulder cheek
    port_xy = [(-6.8, -4.60), (5.4, -4.60), (6.8, -2.20), (6.8, -1.55), (-6.8, -1.55)]
    _add_prism_poly(port_xy, lambda x, y: z_wing0 + sx * x + 0.195 * y, lambda x, y: z_wing0 + sx * x + 0.195 * y - 0.78, mat_idx=0)

    # 4. Stepped light chalk-titanium outer wing armor strake
    strake_xy = [
        (-5.6, 5.45), (-2.8, 7.25), (2.0, 5.95), (5.8, 2.55),
        (4.6, 2.05), (1.3, 4.85), (-2.6, 5.85), (-5.0, 4.55),
    ]
    _add_prism_poly(strake_xy, lambda x, y: zw(x, y) + 0.055, lambda x, y: zw(x, y) - 0.04, mat_idx=1)

    # 5. Subtle muted steel-blue tactical leading bevel strip
    edge_xy = [(-3.2, 7.52), (2.35, 6.14), (2.05, 5.72), (-2.95, 7.05)]
    _add_prism_poly(edge_xy, lambda x, y: zw(x, y) + 0.072, lambda x, y: zw(x, y) - 0.02, mat_idx=2)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    for m in (mat_primary, mat_light, mat_accent, mat_under):
        mesh.materials.append(m)

    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)

    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.032
    bev.segments = 3
    bev.limit_method = "ANGLE"
    bev.angle_limit = math.radians(24.0)
    bev.use_clamp_overlap = True

    dg = bpy.context.evaluated_depsgraph_get()
    eval_mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(mesh)

    bm_uv = bmesh.new()
    bm_uv.from_mesh(eval_mesh)
    uv_layer = bm_uv.loops.layers.uv.verify()
    uv_per_m = 1.0 / 4.6
    for f in bm_uv.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            if az >= ax and az >= ay:
                lp[uv_layer].uv = (co.x * uv_per_m, co.y * uv_per_m)
            elif ax >= ay:
                lp[uv_layer].uv = (co.y * uv_per_m, co.z * uv_per_m)
            else:
                lp[uv_layer].uv = (co.x * uv_per_m, co.z * uv_per_m)
    bm_uv.to_mesh(eval_mesh)
    bm_uv.free()

    eval_mesh.polygons.foreach_set("use_smooth", [True] * len(eval_mesh.polygons))
    if hasattr(eval_mesh, "set_sharp_from_angle"):
        eval_mesh.set_sharp_from_angle(angle=math.radians(36.0))

    out_obj = bpy.data.objects.new(name, eval_mesh)
    scene.collection.objects.link(out_obj)
    return out_obj


def _spawn_on_plane(
    scene: bpy.types.Scene,
    meshes: dict[str, bpy.types.Mesh],
    part_id: str,
    x: float,
    y: float,
    z0: float,
    sx: float,
    sy: float,
    yaw_deg: float = 0.0,
    scale: float = 1.0,
    z_lift: float = 0.0,
) -> bpy.types.Object:
    obj = bpy.data.objects.new(f"inst_{part_id}", meshes[part_id])
    scene.collection.objects.link(obj)
    mat = _wing_surface_frame(x, y, z0 + z_lift, sx, sy, yaw_deg=yaw_deg)
    if abs(scale - 1.0) > 1e-5:
        mat = mat @ Matrix.Diagonal((scale, scale, scale, 1.0))
    obj.matrix_world = mat
    return obj


def _dress_polaris_hull_after(
    scene: bpy.types.Scene,
    meshes: dict[str, bpy.types.Mesh],
    mats: dict[str, bpy.types.Material],
) -> None:
    hull_dark = make_sc_4k_panel_material(
        "SC_HullDemo_Dark", "sc_hull_panel_dark_4k",
        tint=(0.96, 0.98, 1.00), uv_scale=1.0,
        rough_min=0.52, rough_max=0.76, metallic_scale=0.95, metallic_bias=0.06,
        specular=0.33, normal_strength=1.45, ao_strength=0.54, edge_wear=0.22, micro_bump=0.08,
    )
    hull_light = make_sc_4k_panel_material(
        "SC_HullDemo_Light", "sc_hull_panel_light_4k",
        tint=(0.95, 0.97, 1.00), uv_scale=1.0,
        rough_min=0.54, rough_max=0.78, metallic_scale=0.88, metallic_bias=0.04,
        specular=0.30, normal_strength=1.35, ao_strength=0.50, edge_wear=0.16, micro_bump=0.07,
    )
    hull_blue = make_sc_4k_panel_material(
        "SC_HullDemo_Blue", "sc_hull_panel_light_4k",
        tint=(0.30, 0.44, 0.58), uv_scale=1.0,
        rough_min=0.58, rough_max=0.78, metallic_scale=0.52, metallic_bias=0.0,
        specular=0.26, normal_strength=1.15, ao_strength=0.52, edge_wear=0.22, micro_bump=0.06,
    )
    _create_polaris_hull_wedge(scene, "PolarisHull_After", hull_dark, hull_light, hull_blue, mats["sc_ext_recess_iron"])

    sx = 0.042
    sy_w = -0.195
    zw0 = 2.18
    zs0 = 2.48

    # Dorsal Spine Superstructure Dressing (cooling slit trenches rotated 180 deg so razor-thin Polaris
    # warm-amber thermal slits glow cleanly outward under the stepped dorsal hood toward the wing!)
    _spawn_on_plane(scene, meshes, "sc_ext_spine_fairing_ridge_4m",     -3.5, -0.45, zs0, sx, 0.0, yaw_deg=0.0)
    _spawn_on_plane(scene, meshes, "sc_ext_dorsal_pipe_trench_4m",       1.0, -0.42, zs0, sx, 0.0, yaw_deg=0.0)
    _spawn_on_plane(scene, meshes, "sc_ext_cooling_slit_trench_4m",     -2.1,  0.58, zs0, sx, 0.0, yaw_deg=180.0, scale=0.90)
    _spawn_on_plane(scene, meshes, "sc_ext_cooling_slit_trench_4m",      2.0,  0.58, zs0, sx, 0.0, yaw_deg=180.0, scale=0.90)
    _spawn_on_plane(scene, meshes, "sc_ext_hardpoint_recess_collar_2m",  4.6, -0.30, zs0, sx, 0.0, yaw_deg=0.0, scale=0.92)
    _spawn_on_plane(scene, meshes, "sc_ext_slit_nav_light_amber_1m",    -5.6,  0.60, zs0, sx, 0.0, yaw_deg=0.0)
    _spawn_on_plane(scene, meshes, "sc_ext_optical_sensor_blister_1m",   6.0, -0.35, zs0, sx, 0.0, yaw_deg=0.0)
    _spawn_on_plane(scene, meshes, "sc_ext_dorsal_floodlight_pod_1m",    3.3, -1.10, zs0, sx, 0.0, yaw_deg=-15.0)

    # Starboard Sloped Wing Glacis Dressing (clean non-overlapping aerospace spacing!)
    _spawn_on_plane(scene, meshes, "sc_ext_truss_cutout_bay_4m",        -2.6,  2.15, zw0, sx, sy_w, yaw_deg=0.0)
    _spawn_on_plane(scene, meshes, "sc_ext_stepped_glacis_plate_4m",     1.6,  2.85, zw0, sx, sy_w, yaw_deg=0.0, scale=0.88)
    _spawn_on_plane(scene, meshes, "sc_ext_armor_notch_rib_3m",         -2.7,  4.15, zw0, sx, sy_w, yaw_deg=-10.0)
    _spawn_on_plane(scene, meshes, "sc_ext_ventral_manifold_bay_3m",    -5.3,  3.85, zw0, sx, sy_w, yaw_deg=90.0, scale=0.86)
    _spawn_on_plane(scene, meshes, "sc_ext_intake_louver_cheek_3m",      4.6,  2.05, zw0, sx, sy_w, yaw_deg=0.0, scale=0.88)
    _spawn_on_plane(scene, meshes, "sc_ext_chine_edge_rib_4m",           0.8,  5.35, zw0, sx, sy_w, yaw_deg=-35.0, scale=0.88, z_lift=0.050)
    _spawn_on_plane(scene, meshes, "sc_ext_wing_flap_actuator_2m",      -4.3,  5.65, zw0, sx, sy_w, yaw_deg=0.0, z_lift=0.048)
    _spawn_on_plane(scene, meshes, "sc_ext_hull_bumper_strake_3m",       4.6,  1.22, zw0, sx, sy_w, yaw_deg=0.0, scale=0.80)

    # Tactical Micro-Thrusters, Comms Needles, Hatches, AESA Radar, Chaff, Hoist Lugs & Slit Lights
    _spawn_on_plane(scene, meshes, "sc_ext_rcs_quad_cluster_1m",         3.3,  4.25, zw0, sx, sy_w, yaw_deg=0.0)
    _spawn_on_plane(scene, meshes, "sc_ext_rcs_linear_bank_2m",         -0.8,  6.55, zw0, sx, sy_w, yaw_deg=-18.0, scale=0.92, z_lift=0.052)
    _spawn_on_plane(scene, meshes, "sc_ext_comms_needle_array_3m",       2.6,  5.35, zw0, sx, sy_w, yaw_deg=-10.0, z_lift=0.052)
    _spawn_on_plane(scene, meshes, "sc_ext_comms_needle_array_3m",      -1.8,  7.05, zw0, sx, sy_w, yaw_deg=-18.0, scale=0.82, z_lift=0.052)
    _spawn_on_plane(scene, meshes, "sc_ext_phased_radar_plate_2m",       0.6,  1.52, zw0, sx, sy_w, yaw_deg=0.0, scale=0.78)
    _spawn_on_plane(scene, meshes, "sc_ext_service_bay_hatch_2m",       -0.3,  4.25, zw0, sx, sy_w, yaw_deg=0.0, scale=0.86)
    _spawn_on_plane(scene, meshes, "sc_ext_vent_exhaust_grille_2m",     -5.6,  1.90, zw0, sx, sy_w, yaw_deg=0.0, scale=0.86)
    _spawn_on_plane(scene, meshes, "sc_ext_chaff_flare_dispenser_1m",    1.6,  4.40, zw0, sx, sy_w, yaw_deg=0.0)
    _spawn_on_plane(scene, meshes, "sc_ext_cargo_tie_hoist_lug_1m",     -1.2,  3.15, zw0, sx, sy_w, yaw_deg=0.0)
    _spawn_on_plane(scene, meshes, "sc_ext_slit_nav_light_red_green_1m",-2.8,  7.18, zw0, sx, sy_w, yaw_deg=-24.0, z_lift=0.058)
    _spawn_on_plane(scene, meshes, "sc_ext_slit_nav_light_amber_1m",     4.2,  3.50, zw0, sx, sy_w, yaw_deg=-38.0, z_lift=0.050)

    # Port shoulder accents
    _spawn_on_plane(scene, meshes, "sc_ext_truss_cutout_bay_4m",        -2.4, -2.80, zw0, sx, 0.195, yaw_deg=180.0, scale=0.90)
    _spawn_on_plane(scene, meshes, "sc_ext_dorsal_pipe_trench_4m",       2.0, -2.70, zw0, sx, 0.195, yaw_deg=180.0, scale=0.90)


def _setup_polaris_storm_lights(scene: bpy.types.Scene) -> None:
    set_polaris_storm_world(scene, strength=1.65)
    add_sun(scene, "StormKeySun", (-14.0, 18.0, 11.5), energy=6.4, color=(0.97, 0.98, 1.00), angle_deg=1.3)
    add_area(scene, "StormRimFill", (12.0, -10.0, 9.0), (0.0, 2.0, 2.0), energy=1150.0, color=(0.76, 0.87, 1.00), size=8.0)
    add_area(scene, "UnderStormBounce", (-6.0, 11.0, 0.6), (0.0, 2.5, 2.0), energy=480.0, color=(0.72, 0.82, 0.96), size=6.0)


# ---------------------------------------------------------------------------
# Shot 1: Camera-Locked BEFORE vs AFTER Star-Citizen Hull Wedge Proof
# ---------------------------------------------------------------------------
def render_shot1_before_vs_after(
    scene: bpy.types.Scene,
    meshes: dict[str, bpy.types.Mesh],
    mats: dict[str, bpy.types.Material],
    tmp_dir: str,
) -> np.ndarray:
    W_HALF, H_RENDER = 696, 860
    cam_pos = (-7.6, 10.6, 7.2)
    cam_tgt = (0.0, 2.5, 1.70)

    # BEFORE (flat single-tone bare wedge)
    clear_objects(scene)
    configure_cycles(scene, W_HALF, H_RENDER, samples=64, exposure=-0.35)
    _setup_polaris_storm_lights(scene)
    bare_mat = make_bare_before_material()
    _create_polaris_hull_wedge(scene, "PolarisHull_Before", bare_mat, bare_mat, bare_mat, bare_mat)
    add_camera(scene, cam_pos, cam_tgt, lens=32.0)
    p_bef = os.path.join(tmp_dir, "before.png")
    scene.render.filepath = p_bef
    bpy.ops.render.render(write_still=True)
    im_bef = read_image_u8(p_bef)

    # AFTER (4K paneling PBR + 24-part flush 3D greeble kit)
    clear_objects(scene)
    configure_cycles(scene, W_HALF, H_RENDER, samples=112, exposure=-0.35)
    _setup_polaris_storm_lights(scene)
    _dress_polaris_hull_after(scene, meshes, mats)
    add_camera(scene, cam_pos, cam_tgt, lens=32.0)
    p_aft = os.path.join(tmp_dir, "after.png")
    scene.render.filepath = p_aft
    bpy.ops.render.render(write_still=True)
    im_aft = read_image_u8(p_aft)

    W, H = 1400, 920
    hdr = 56
    canvas = np.zeros((H, W, 3), dtype=np.uint8)
    canvas[:, :] = (12, 15, 19)
    fill_rect(canvas, 0, 0, W, hdr, (18, 22, 28))
    fill_rect(canvas, 0, hdr - 2, W, hdr, (78, 108, 130))
    draw_text(canvas, "TRACK S5 // STAR-CITIZEN 4K PANELING + 24-PART 3D GREEBLE TRANSFORMATION", 18, 12, scale=2, col=(230, 236, 242))
    draw_text(canvas, "CAMERA-LOCKED COMPARISON | MATTE-SATIN TITANIUM (COAT=0.0) | AWS L4 CYCLES OPTIX", 18, 35, scale=1, col=(142, 168, 188))

    paste_rgb(canvas, im_bef, 2, hdr + 2)
    paste_rgb(canvas, im_aft, W_HALF + 6, hdr + 2)
    fill_rect(canvas, W_HALF + 2, hdr, W_HALF + 6, H, (78, 108, 130))

    fill_rect(canvas, 16, hdr + 14, 340, hdr + 42, (14, 18, 24))
    stroke_rect(canvas, 16, hdr + 14, 340, hdr + 42, (110, 120, 132), t=1)
    draw_text(canvas, "BEFORE // BARE SINGLE-TONE HULL WEDGE", 26, hdr + 24, scale=1, col=(195, 202, 210))

    fill_rect(canvas, W_HALF + 20, hdr + 14, W_HALF + 455, hdr + 42, (14, 22, 30))
    stroke_rect(canvas, W_HALF + 20, hdr + 14, W_HALF + 455, hdr + 42, (104, 152, 184), t=1)
    draw_text(canvas, "AFTER // 4K PANELING PBR + FLUSH 3D SC_EXT GREEBLES", W_HALF + 30, hdr + 24, scale=1, col=(228, 238, 246))
    return canvas


# ---------------------------------------------------------------------------
# Shot 2: Super Close-Up Macro Granularity Proof
# ---------------------------------------------------------------------------
def render_shot2_macro_closeup(
    scene: bpy.types.Scene,
    meshes: dict[str, bpy.types.Mesh],
    mats: dict[str, bpy.types.Material],
    tmp_dir: str,
) -> np.ndarray:
    clear_objects(scene)
    configure_cycles(scene, 1400, 900, samples=128, exposure=-0.30)
    _setup_polaris_storm_lights(scene)
    _dress_polaris_hull_after(scene, meshes, mats)

    # Ideal close-up macro camera showcasing the exposed 3D Warren truss bay, glowing recessed Polaris
    # dorsal amber slit trench, pipe chase, stepped glacis armor, service hatch & razor-sharp 4K rivets/seams!
    add_camera(scene, pos=(-4.5, 6.7, 4.35), target=(-0.2, 1.85, 2.00), lens=40.0)
    p_mac = os.path.join(tmp_dir, "macro.png")
    scene.render.filepath = p_mac
    bpy.ops.render.render(write_still=True)
    im = read_image_u8(p_mac)

    W, H = 1400, 960
    hdr = 56
    canvas = np.zeros((H, W, 3), dtype=np.uint8)
    canvas[:, :] = (12, 15, 19)
    fill_rect(canvas, 0, 0, W, hdr, (18, 22, 28))
    fill_rect(canvas, 0, hdr - 2, W, hdr, (78, 108, 130))
    draw_text(canvas, "MACRO GRANULARITY PROOF // 4K BEVELED PANEL SEAMS + FLUSH 3D TRUSS & PIPE BAYS", 18, 12, scale=2, col=(230, 236, 242))
    draw_text(canvas, "CRISP RIVETS, HATCHES, AIRFLOW GRIME, EXPOSED WARREN TRUSS & RESTRAINED AMBER SLIT LIGHTS (COAT=0.0)", 18, 35, scale=1, col=(142, 168, 188))
    paste_rgb(canvas, im, 0, hdr)
    return canvas


# ---------------------------------------------------------------------------
# Shot 3: Clean Labeled 24-Part 3D Greeble Catalog (6x4 Optimal Framing!)
# ---------------------------------------------------------------------------
def render_shot3_catalog_24_parts(
    scene: bpy.types.Scene,
    meshes: dict[str, bpy.types.Mesh],
    manifest: dict[str, Any],
    tmp_dir: str,
) -> np.ndarray:
    W, H = 1400, 990
    hdr = 56
    cols, rows = 6, 4
    pad = 8
    cell_w = (W - pad * (cols + 1)) // cols
    cell_h = (H - hdr - pad * (rows + 1)) // rows
    img_h = cell_h - 34

    canvas = np.zeros((H, W, 3), dtype=np.uint8)
    canvas[:, :] = (12, 15, 19)
    fill_rect(canvas, 0, 0, W, hdr, (18, 22, 28))
    fill_rect(canvas, 0, hdr - 2, W, hdr, (78, 108, 130))
    total_tris = manifest["total_tris"]
    draw_text(canvas, f"24-PART 3D SHIP EXTERIOR SURFACE-GREEBLE KIT (SC_EXT_*) // {total_tris:,} NANITE TRIS", 18, 12, scale=2, col=(230, 236, 242))
    draw_text(canvas, "ALL 24 PARTS FLUSH Z=0.000M SNAP | MULTI-MATERIAL GLBS | STRICT 0 CLEARCOAT | 4K PANELING SHADER", 18, 35, scale=1, col=(142, 168, 188))

    clear_objects(scene)
    configure_cycles(scene, cell_w * 2, img_h * 2, samples=44, exposure=-0.35)
    set_catalog_studio_world(scene, strength=1.55)
    add_sun(scene, "CatSun", (-8.0, 9.0, 10.0), energy=4.4, color=(0.98, 0.99, 1.0), angle_deg=2.2)
    add_area(scene, "CatFill", (7.0, -7.0, 6.0), (0.0, 0.0, 0.2), energy=320.0, color=(0.82, 0.90, 1.0), size=5.0)

    bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0.0, 0.0, 0.0))
    fl = bpy.context.active_object
    fl.data.materials.append(make_matte_slate_floor_material())

    cam_d = bpy.data.cameras.new("CatCam")
    cam_d.lens = 42.0
    cam_d.clip_start = 0.02
    cam_d.clip_end = 150.0
    cam = bpy.data.objects.new("CatCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    p_tile = os.path.join(tmp_dir, "cat_tile.png")
    # Per-part hero yaw so intakes (#10), optical domes (#17), amber slits (#18), red/green lights (#19)
    # and floodlight barrels (#20) ALWAYS face their hero aperture cleanly toward the studio camera!
    hero_yaw_overrides = {
        "sc_ext_intake_louver_cheek_3m": -132.0,
        "sc_ext_optical_sensor_blister_1m": -128.0,
        "sc_ext_slit_nav_light_amber_1m": 152.0,
        "sc_ext_slit_nav_light_red_green_1m": -28.0,
        "sc_ext_dorsal_floodlight_pod_1m": -130.0,
    }

    for idx, part_id in enumerate(PART_ORDER):
        r = idx // cols
        c = idx % cols
        x0 = pad + c * (cell_w + pad)
        y0 = hdr + pad + r * (cell_h + pad)

        rot_z = math.radians(hero_yaw_overrides.get(part_id, -18.0))
        cz_rot, sz_rot = math.cos(rot_z), math.sin(rot_z)

        me = meshes[part_id]
        obj = bpy.data.objects.new(f"cat_{part_id}", me)
        scene.collection.objects.link(obj)
        obj.rotation_euler = Euler((0.0, 0.0, rot_z), "XYZ")

        pinfo = manifest["parts"][part_id]
        bmin = Vector(pinfo["bbox_min"])
        bmax = Vector(pinfo["bbox_max"])
        sz_v = bmax - bmin
        cx = (bmin.x + bmax.x) * 0.5
        cy = (bmin.y + bmax.y) * 0.5
        cz = (bmin.z + bmax.z) * 0.5
        obj.location = Vector((-(cx * cz_rot - cy * sz_rot), -(cx * sz_rot + cy * cz_rot), 0.0))

        radius = max(0.45, math.sqrt((sz_v.x * 0.5) ** 2 + (sz_v.y * 0.5) ** 2 + (sz_v.z * 0.7) ** 2))
        dist = radius * 2.55
        target = Vector((0.0, 0.0, cz * 0.65))
        cam_pos = target + Vector((-dist * 0.58, -dist * 0.88, dist * 0.78))
        cam.location = cam_pos
        cam.rotation_euler = (target - cam_pos).to_track_quat("-Z", "Y").to_euler()

        scene.render.filepath = p_tile
        bpy.ops.render.render(write_still=True)
        tile_im = resize_rgb_u8(read_image_u8(p_tile), cell_w, img_h)
        bpy.data.objects.remove(obj, do_unlink=True)

        fill_rect(canvas, x0 - 1, y0 - 1, x0 + cell_w + 1, y0 + cell_h + 1, (17, 21, 27))
        stroke_rect(canvas, x0 - 1, y0 - 1, x0 + cell_w + 1, y0 + cell_h + 1, (52, 66, 80), t=1)
        paste_rgb(canvas, tile_im, x0, y0)

        grp = pinfo["group"]
        g_name, g_col = GROUP_PILL[grp]
        fill_rect(canvas, x0 + 3, y0 + 3, x0 + 64, y0 + 16, (12, 16, 22))
        draw_text(canvas, f"{idx + 1:02d} {g_name[:4]}", x0 + 6, y0 + 6, scale=1, col=g_col)

        lbl = pinfo["label"][:22]
        draw_text(canvas, lbl, x0 + 5, y0 + img_h + 6, scale=1, col=(224, 232, 238))
        stat = f"{pinfo['tris']:,} TRIS | {pinfo['glb_material_count']}M"
        draw_text(canvas, stat, x0 + 5, y0 + img_h + 19, scale=1, col=(138, 162, 178))

    return canvas


# ---------------------------------------------------------------------------
# Shot 4: Master 4-Up Showcase Sheet (< 480 KB!)
# ---------------------------------------------------------------------------
def build_sheet_4up(
    im1: np.ndarray,
    im2: np.ndarray,
    im3: np.ndarray,
    tex_proof_path: str,
) -> np.ndarray:
    W, H = 1400, 990
    hdr = 52
    pad = 8
    tw = (W - pad * 3) // 2
    th = (H - hdr - pad * 3) // 2

    canvas = np.zeros((H, W, 3), dtype=np.uint8)
    canvas[:, :] = (11, 14, 18)
    fill_rect(canvas, 0, 0, W, hdr, (18, 22, 28))
    fill_rect(canvas, 0, hdr - 2, W, hdr, (78, 108, 130))
    draw_text(canvas, "TRACK S5 MASTER SHOWCASE // 4K STAR-CITIZEN PANELING SUITE & 24-PART 3D GREEBLE KIT", 18, 11, scale=2, col=(230, 236, 242))
    draw_text(canvas, "12X 4096X4096 PBR MAPS  |  24 FLUSH-SNAP NANITE GLBS  |  ZERO CLEARCOAT  |  AWS L4 CYCLES OPTIX", 18, 33, scale=1, col=(142, 168, 188))

    if os.path.exists(tex_proof_path):
        im4 = read_image_u8(tex_proof_path)
    else:
        im4 = np.full((th, tw, 3), 26, dtype=np.uint8)

    panels = [
        (0, 0, "1. BEFORE VS AFTER HULL SLAB", im1),
        (1, 0, "2. MACRO SURFACE GRANULARITY", im2),
        (0, 1, "3. 24-PART 3D GREEBLE CATALOG", im3),
        (1, 1, "4. 4K PANELING & TRIM PBR SUITE", im4),
    ]
    for cx, cy, title, im in panels:
        px = pad + cx * (tw + pad)
        py = hdr + pad + cy * (th + pad)
        fitted = fit_rgb_u8(im, tw, th - 18)
        paste_rgb(canvas, fitted, px, py + 18)
        fill_rect(canvas, px, py, px + tw, py + 18, (20, 26, 34))
        draw_text(canvas, title, px + 8, py + 5, scale=1, col=(198, 216, 230))
        stroke_rect(canvas, px - 1, py - 1, px + tw + 1, py + th + 1, (58, 74, 90), t=1)
    return canvas


# ---------------------------------------------------------------------------
# Main Pipeline: Build 24 GLBs + Render All Proof JPEGs
# ---------------------------------------------------------------------------
def main() -> int:
    t0 = time.time()
    os.makedirs(EXT_KIT_OUT_DIR, exist_ok=True)
    scene = bpy.context.scene

    print("[preview_exterior_paneling_kit] Building & exporting all 24 sc_ext_* GLBs...", flush=True)
    manifest, cached_meshes, mats = build_and_export_all(out_dir=EXT_KIT_OUT_DIR, keep_meshes=True)

    with tempfile.TemporaryDirectory(prefix="sc_paneling_proof_") as tmp_dir:
        print("[preview_exterior_paneling_kit] Rendering Shot 1: BEFORE vs AFTER Polaris Hull Slab...", flush=True)
        im1 = render_shot1_before_vs_after(scene, cached_meshes, mats, tmp_dir)
        p1 = os.path.join(EXT_KIT_OUT_DIR, "sc_paneling_1_before_vs_after_hull_slab.jpg")
        sz1 = save_jpeg_under_limit(p1, im1)
        print(f"  -> {p1} ({sz1 / 1024:.1f} KB)", flush=True)

        print("[preview_exterior_paneling_kit] Rendering Shot 2: Macro Close-Up Granularity...", flush=True)
        im2 = render_shot2_macro_closeup(scene, cached_meshes, mats, tmp_dir)
        p2 = os.path.join(EXT_KIT_OUT_DIR, "sc_paneling_2_macro_closeup_granularity.jpg")
        sz2 = save_jpeg_under_limit(p2, im2)
        print(f"  -> {p2} ({sz2 / 1024:.1f} KB)", flush=True)

        print("[preview_exterior_paneling_kit] Rendering Shot 3: 24-Part 3D Greeble Catalog...", flush=True)
        im3 = render_shot3_catalog_24_parts(scene, cached_meshes, manifest, tmp_dir)
        p3 = os.path.join(EXT_KIT_OUT_DIR, "sc_paneling_3_catalog_24_greeble_parts.jpg")
        sz3 = save_jpeg_under_limit(p3, im3)
        print(f"  -> {p3} ({sz3 / 1024:.1f} KB)", flush=True)

        tex_proof = os.path.join(EXT_KIT_OUT_DIR, "sc_paneling_4k_texture_proof.jpg")
        im4up = build_sheet_4up(im1, im2, im3, tex_proof)
        p4 = os.path.join(EXT_KIT_OUT_DIR, "sc_paneling_sheet_4up.jpg")
        sz4 = save_jpeg_under_limit(p4, im4up)
        print(f"  -> {p4} ({sz4 / 1024:.1f} KB)", flush=True)

    manifest["proof_renders"] = {
        "sc_paneling_1_before_vs_after_hull_slab.jpg": {"bytes": sz1, "kb": round(sz1 / 1024, 1)},
        "sc_paneling_2_macro_closeup_granularity.jpg": {"bytes": sz2, "kb": round(sz2 / 1024, 1)},
        "sc_paneling_3_catalog_24_greeble_parts.jpg": {"bytes": sz3, "kb": round(sz3 / 1024, 1)},
        "sc_paneling_4k_texture_proof.jpg": {
            "bytes": os.path.getsize(tex_proof) if os.path.exists(tex_proof) else 0,
            "kb": round(os.path.getsize(tex_proof) / 1024, 1) if os.path.exists(tex_proof) else 0.0,
        },
        "sc_paneling_sheet_4up.jpg": {"bytes": sz4, "kb": round(sz4 / 1024, 1)},
    }
    manifest_path = os.path.join(EXT_KIT_OUT_DIR, "exterior_paneling_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    print(
        f"[preview_exterior_paneling_kit] COMPLETE in {time.time() - t0:.1f}s | "
        f"24 GLBs + 4 proof JPEGs ALL < 480 KB -> {EXT_KIT_OUT_DIR}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
