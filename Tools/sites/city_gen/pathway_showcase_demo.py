#!/usr/bin/env python3
"""3D Multi-Level City Pathways & Weaving Systems — 260x260 m Urban Verticality Showcase Demo.

Driven directly by `Tools/sites/city_gen/pathway_graph_engine.py` using SpaceGame's REAL validated
scanned-PBR modular kits (`city_diversity_interiors_kit` Waves 1-3, `micro_kit_vertical_and_maritime`
strictly non-maritime parts 1-18, `micro_kit_transit_systems`, `micro_kit_urban_streetscape`,
`micro_kit_underworld_grunge`, `micro_kit_high_society`, `groundworks_kit`, `megacity_v6_kit`).

STRICTLY ZERO road cars / hovercars / asphalt crosswalks, ZERO maritime boats/harbor bollards,
ZERO untextured primitive greyboxes!

Renders all 6 hero views + 3x2 contact sheet (`<= 1400x1200`, `< 480 KB` JPEGs) + live
`pathway_engine_v1_graph.json` & `pathway_engine_v1_report.json` into
`SourceAssets/generated/cities/pathway_engine_v1/`:
  1. `pw_v1_1_3d_pathway_weave_diagram.jpg`      — Isometric Architectural Cutaway / Color-Coded 3D Weave Map
  2. `pw_v1_2_raised_skypathway_promenade.jpg`   — Eye-level walking along continuous raised skypathway (+6.5 m)
  3. `pw_v1_3_subway_descent_and_underpass.jpg`  — Eye-level at Subway descent (0 m -> -6 m) & sunken underpass
  4. `pw_v1_4_maintenance_catwalk_and_pipe_alley.jpg` — Eye-level on gritty maintenance steel-grate catwalk (+3.8 m)
  5. `pw_v1_5_winding_alley_arcade_shortcut.jpg` — Eye-level inside dog-leg narrow back-alley climbing to skypathway
  6. `pw_v1_6_four_level_transit_interchange.jpg` — Hero 4-Level Vertical Transit Interchange (-6 / 0 / +6.5 / +12 m)
  7. `pw_v1_sheet_6up.jpg`                       — Clean 3x2 contact sheet combining all 6 views with captions

Usage (ALWAYS run on AWS NVIDIA L4 GPU workstation — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/sites/city_gen/pathway_showcase_demo.py \
      --sync-in SourceAssets/pbr_library/ui_decals \
      --sync-in SourceAssets/pbr_library/decals \
      --sync-out SourceAssets/generated/cities/pathway_engine_v1 -- --samples 56
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_SITES_DIR = os.path.dirname(_THIS_DIR)
_TOOLS_DIR = os.path.dirname(_SITES_DIR)
_REPO_ROOT = os.path.dirname(_TOOLS_DIR)
_BLENDER_DIR = os.path.join(_TOOLS_DIR, "blender")
for p in (_REPO_ROOT, _TOOLS_DIR, _BLENDER_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import city_diversity_interiors_kit as cdi  # noqa: E402
from loc_kit import city_diversity_interiors_kit_w2 as cdi2  # noqa: E402
from loc_kit import city_diversity_interiors_kit_w3 as cdi3  # noqa: E402
from loc_kit import groundworks_kit as gw  # noqa: E402
from loc_kit import megacity_v6_kit as mc6  # noqa: E402
from loc_kit import micro_kit_high_society as mkhs  # noqa: E402
from loc_kit import micro_kit_transit_systems as mktr  # noqa: E402
from loc_kit import micro_kit_underworld_grunge as mku  # noqa: E402
from loc_kit import micro_kit_urban_streetscape as mkst  # noqa: E402
from loc_kit import micro_kit_vertical_and_maritime as mkvm  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402

from Tools.sites.city_gen.pathway_graph_engine import (  # noqa: E402
    LAYER_GROUND,
    LAYER_MAINTENANCE,
    LAYER_SKYPATH,
    LAYER_SKYTRANSIT,
    LAYER_SUBSURFACE,
    LAYER_VERTICAL,
    PathwayGraph,
    analyze_pathway_graph,
    audit_placements_compliance,
    build_grid_city_inputs,
    emit_pathway_placements,
    generate_city_pathway_graph,
)


OUT_DIR = os.path.join(_REPO_ROOT, "SourceAssets", "generated", "cities", "pathway_engine_v1")


# ===========================================================================
# 1. Crisp 5x7 Bitmap Font, Legend Overlay & <480 KB JPEG Export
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
    "%": ["11001", "11010", "00100", "01000", "10110", "00110", "00000"],
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    "<": ["00010", "00100", "01000", "10000", "01000", "00100", "00010"],
    "=": ["00000", "00000", "11111", "00000", "11111", "00000", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_rect(img: np.ndarray, x0: int, y0: int, x1: int, y1: int, col: tuple[int, int, int], alpha: float = 1.0) -> None:
    h, w, _ = img.shape
    cx0, cx1 = max(0, min(w, int(x0))), max(0, min(w, int(x1)))
    cy0, cy1 = max(0, min(h, int(y0))), max(0, min(h, int(y1)))
    if cx1 <= cx0 or cy1 <= cy0:
        return
    if alpha >= 0.999:
        img[cy0:cy1, cx0:cx1] = col
    else:
        bg = img[cy0:cy1, cx0:cx1].astype(np.float32)
        fg = np.array(col, dtype=np.float32)
        img[cy0:cy1, cx0:cx1] = np.clip(bg * (1.0 - alpha) + fg * alpha, 0, 255).astype(np.uint8)


def draw_text(img: np.ndarray, text: str, x0: int, y0: int, scale: int = 2, col: tuple[int, int, int] = (240, 246, 252)) -> None:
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


def resize_rgb_bilinear(img: np.ndarray, out_w: int, out_h: int) -> np.ndarray:
    try:
        from PIL import Image
        return np.array(Image.fromarray(img, mode="RGB").resize((out_w, out_h), Image.Resampling.LANCZOS))
    except Exception:
        h, w, _ = img.shape
        ys = np.linspace(0, h - 1, out_h).astype(np.int32)
        xs = np.linspace(0, w - 1, out_w).astype(np.int32)
        return img[ys][:, xs]


def read_image_u8(filepath: str) -> np.ndarray:
    img = bpy.data.images.load(filepath, check_existing=False)
    w, h = img.size[0], img.size[1]
    pix = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(pix)
    bpy.data.images.remove(img)
    arr = pix.reshape(h, w, 4)[::-1, :, :3]
    return np.clip(np.round(arr * 255.0), 0, 255).astype(np.uint8)


def save_rgb_jpeg_under_limit(path_jpg: str, rgb_u8: np.ndarray, max_bytes: int = 465_000) -> tuple[int, int]:
    """Saves high-quality JPEG strictly under `max_bytes` (< 480 KB), returning (quality, byte_size)."""
    os.makedirs(os.path.dirname(path_jpg), exist_ok=True)
    for q in (90, 88, 86, 84, 82, 80, 78, 75, 72):
        used_pil = False
        try:
            from PIL import Image
            Image.fromarray(rgb_u8, mode="RGB").save(
                path_jpg, format="JPEG", quality=q, optimize=True, progressive=True,
            )
            used_pil = True
        except Exception:
            used_pil = False
        if not used_pil:
            h, w, _ = rgb_u8.shape
            srgb = rgb_u8[::-1, :, :].astype(np.float32) / 255.0
            lin = np.where(srgb <= 0.04045, srgb / 12.92, np.power((srgb + 0.055) / 1.055, 2.4))
            rgba = np.ones((h, w, 4), dtype=np.float32)
            rgba[:, :, :3] = lin
            img = bpy.data.images.new("_tmp_pw_jpg", width=w, height=h, alpha=False)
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
                sc.render.image_settings.quality = q
                img.save_render(path_jpg, scene=sc)
            finally:
                sc.view_settings.view_transform = old_vt
                sc.view_settings.exposure = old_exp
                sc.render.image_settings.file_format = old_fmt
                sc.render.image_settings.quality = old_q
                bpy.data.images.remove(img)
        sz = os.path.getsize(path_jpg)
        if sz <= max_bytes:
            return q, sz
    return 72, os.path.getsize(path_jpg)


# ===========================================================================
# 2. Cycles OptiX Engine, Sky, Lighting & Procedural Textured Architectural Helpers
# ===========================================================================

def configure_cycles(scene: bpy.types.Scene, width: int = 1280, height: int = 720, samples: int = 56, exposure: float = 0.05) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.018
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.volume_bounces = 0
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    if hasattr(scene.cycles, "denoising_input_passes"):
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = (scene.cycles.device == "GPU")
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.exposure = float(exposure)
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def set_world_sky(scene: bpy.types.Scene, *, mode: str = "daylight") -> None:
    world = bpy.data.worlds.get("PW_World") or bpy.data.worlds.new("PW_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elts = ramp.color_ramp.elements
    if mode == "diagram":
        bg.inputs["Strength"].default_value = 0.62
        elts[0].position = 0.0
        elts[0].color = (0.045, 0.068, 0.105, 1.0)
        elts[1].position = 0.50
        elts[1].color = (0.095, 0.145, 0.220, 1.0)
        e2 = ramp.color_ramp.elements.new(0.88)
        e2.color = (0.040, 0.065, 0.115, 1.0)
    elif mode == "moody_industrial":
        bg.inputs["Strength"].default_value = 0.72
        elts[0].position = 0.0
        elts[0].color = (0.06, 0.08, 0.12, 1.0)
        elts[1].position = 0.48
        elts[1].color = (0.58, 0.46, 0.38, 1.0)
        e2 = ramp.color_ramp.elements.new(0.62)
        e2.color = (0.24, 0.36, 0.52, 1.0)
        e3 = ramp.color_ramp.elements.new(0.88)
        e3.color = (0.06, 0.14, 0.26, 1.0)
    else:
        # Bright crisp coastal-alpine sci-fi daylight
        bg.inputs["Strength"].default_value = 1.48
        elts[0].position = 0.0
        elts[0].color = (0.18, 0.26, 0.34, 1.0)
        elts[1].position = 0.46
        elts[1].color = (1.00, 0.90, 0.74, 1.0)
        e2 = ramp.color_ramp.elements.new(0.58)
        e2.color = (0.48, 0.74, 0.96, 1.0)
        e3 = ramp.color_ramp.elements.new(0.86)
        e3.color = (0.12, 0.32, 0.62, 1.0)

    mr = pbr._map_range(nt, sep.outputs["Z"], -0.22, 0.68, 0.0, 1.0, clamp=True)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(mr, ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def set_camera(scene: bpy.types.Scene, eye: tuple[float, float, float], target: tuple[float, float, float], lens: float = 24.0) -> bpy.types.Object:
    cam_data = bpy.data.cameras.get("PW_Cam") or bpy.data.cameras.new("PW_Cam")
    cam_data.lens = float(lens)
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.12
    cam_data.clip_end = 4000.0
    cam_obj = bpy.data.objects.get("PW_Cam")
    if cam_obj is None:
        cam_obj = bpy.data.objects.new("PW_Cam", cam_data)
        scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector(eye)
    cam_obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj
    return cam_obj


def add_light(
    col: bpy.types.Collection,
    name: str,
    ltype: str,
    loc: tuple[float, float, float],
    *,
    energy: float,
    color: tuple[float, float, float] = (1.0, 1.0, 1.0),
    target: tuple[float, float, float] | None = None,
    size: float = 1.5,
    angle_deg: float = 1.4,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name=name, type=ltype)
    ld.energy = float(energy)
    ld.color = color
    if ltype == "SUN":
        ld.angle = math.radians(angle_deg)
    elif ltype == "POINT":
        ld.shadow_soft_size = float(size)
    elif ltype == "AREA":
        ld.size = float(size)
    obj = bpy.data.objects.new(name=name, object_data=ld)
    obj.location = Vector(loc)
    if target is not None:
        obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if ltype == "POINT" and size >= 1.2:
        if hasattr(obj, "visible_glossy"):
            obj.visible_glossy = False
        if hasattr(obj, "visible_transmission"):
            obj.visible_transmission = False
        if hasattr(obj, "visible_camera"):
            obj.visible_camera = False
    col.objects.link(obj)
    return obj


def make_cutaway_glass_mat(name: str = "PW_CutawayDeckGlass") -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.06, 0.09, 0.13, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.55
    mix.inputs["Fac"].default_value = 0.24
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_emissive_ribbon_mat(name: str, rgb: tuple[float, float, float], strength: float = 2.6) -> bpy.types.Material:
    """Richly saturated architectural diagram shader that preserves pure hue under AgX (zero white washout!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.35
    if bsdf.inputs.get("Emission Color") is not None:
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = float(strength)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def add_textured_box(
    col: bpy.types.Collection,
    name: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat: bpy.types.Material,
    *,
    yaw_deg: float = 0.0,
    uv_scale: float = 0.22,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            if az >= ax and az >= ay:
                lp[uv_layer].uv = (co.x * uv_scale, co.y * uv_scale)
            elif ax >= ay:
                lp[uv_layer].uv = (co.y * uv_scale, co.z * uv_scale)
            else:
                lp[uv_layer].uv = (co.x * uv_scale, co.z * uv_scale)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    col.objects.link(obj)
    return obj


def add_tube_segment(
    bm: bmesh.types.BMesh,
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    radius: float,
    segs: int = 8,
    mat_idx: int = 0,
) -> None:
    va, vb = Vector(a), Vector(b)
    d = vb - va
    length = d.length
    if length < 0.05:
        return
    z_axis = d.normalized()
    up = Vector((0.0, 0.0, 1.0)) if abs(z_axis.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    x_axis = up.cross(z_axis).normalized()
    y_axis = z_axis.cross(x_axis).normalized()

    ring_a = []
    ring_b = []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        off = (x_axis * math.cos(ang) + y_axis * math.sin(ang)) * radius
        ring_a.append(bm.verts.new(va + off))
        ring_b.append(bm.verts.new(vb + off))
    for i in range(segs):
        j = (i + 1) % segs
        try:
            f = bm.faces.new((ring_a[i], ring_a[j], ring_b[j], ring_b[i]))
            f.material_index = mat_idx
        except ValueError:
            pass
    try:
        fa = bm.faces.new(list(reversed(ring_a)))
        fa.material_index = mat_idx
        fb = bm.faces.new(ring_b)
        fb.material_index = mat_idx
    except ValueError:
        pass


# ===========================================================================
# 3. Live Real-Kit Mesh Cache Loader (ZERO Maritime, ZERO Road Cars!)
# ===========================================================================

def build_showcase_kit_caches() -> tuple[dict[str, bpy.types.Mesh], dict[str, bpy.types.Material]]:
    """Builds all validated SpaceGame scanned-PBR modular meshes in-memory on the GPU worker."""
    cache: dict[str, bpy.types.Mesh] = {}
    t0 = time.time()

    # 1. `micro_kit_vertical_and_maritime` — STRICTLY non-maritime parts (1..18)
    mkvm_ids = [
        "mkvm_enclosed_glass_skybridge_8m",
        "mkvm_open_mezzanine_catwalk_6m",
        "mkvm_narrow_alley_stair_flight_4m",
        "mkvm_exterior_glass_lift_shaft_12m",
        "mkvm_rooftop_skygarden_pergola_6m",
        "mkvm_cantilever_balcony_rail_planter_4m",
        "mkvm_vertical_district_address_pylon_5m",
        "mkvm_tram_overhead_catenary_arch_10m",
        "mkvm_terraced_retaining_planter_wall_6m",
        "mkvm_pedestrian_underpass_arch_rib_8m",
        "mkvm_wall_hvac_condenser_stack_3m",
        "mkvm_alley_folding_noodle_table_2m",
        "mkvm_wall_utility_meter_cabinet_3m",
        "mkvm_alley_overhead_lantern_span_6m",
        "mkvm_armored_service_door_intercom_3m",
        "mkvm_alley_crate_barrel_alcove_3m",
        "mkvm_holo_alley_directory_wall_3m",
        "mkvm_exterior_rain_downspout_pipe_6m",
    ]
    mkvm_mats = mkvm.build_theme_materials("harbor_vertical")
    cache.update(mkvm.build_vert_maritime_cache(mkvm_mats, part_ids=mkvm_ids, verbose=False))

    # 2. `micro_kit_transit_systems`
    mktr_ids = [
        "mktr_maglev_lead_cab_car_14m",
        "mktr_maglev_passenger_coach_14m",
        "mktr_elevated_magrail_track_beam_16m",
        "mktr_magrail_power_collector_pylon_6m",
        "mktr_acoustic_glass_noise_barrier_8m",
        "mktr_street_tram_articulated_car_12m",
        "mktr_platform_screen_door_bay_8m",
        "mktr_contactless_fare_gate_bank_6m",
        "mktr_station_escalator_bank_8m",
        "mktr_overhead_departure_gantry_8m",
        "mktr_ticket_holo_kiosk_2m",
        "mktr_tactile_platform_edge_strip_8m",
        "mktr_tram_boarding_canopy_shelter_10m",
        "mktr_transit_route_map_wall_4m",
        "mktr_pedestrian_concourse_arch_8m",
        "mktr_suspended_direction_sign_4m",
        "mktr_emergency_comm_pillar_2m",
    ]
    mktr_mats = mktr.build_theme_materials("concord_transit")
    cache.update(mktr.build_transit_cache(mktr_mats, part_ids=mktr_ids, verbose=False))

    # 3. `micro_kit_urban_streetscape`
    mkst_ids = [
        "mkst_solar_shade_pergola_6m",
        "mkst_cafe_bistro_patio_set_3m",
        "mkst_terraced_amphitheater_bench_6m",
        "mkst_tall_civic_streetlamp_7m",
        "mkst_low_path_bollard_cluster_4m",
        "mkst_wall_alley_sconce_pair_2m",
        "mkst_neighborhood_holo_map_kiosk_3m",
        "mkst_street_food_synth_cart_3m",
        "mkst_tree_grate_planter_bed_4m",
        "mkst_pedestrian_overhead_wayfinding_arch_8m",
        "mkst_rain_shelter_walkway_canopy_8m",
        "mkst_recessed_trench_drain_grate_4m",
        "mkst_exterior_conduit_cable_tray_6m",
        "mkst_rooftop_solar_fin_array_6m",
        "mkst_rooftop_hvac_air_handler_4m",
        "mkst_rooftop_access_bulkhead_4m",
    ]
    mkst_mats = mkst.build_theme_materials("arden_civic")
    cache.update(mkst.build_streetscape_cache(mkst_mats, part_ids=mkst_ids, verbose=False))

    # 4. `micro_kit_underworld_grunge`
    mku_ids = [
        "mku_overhead_cable_festoon_6m",
        "mku_hanging_cage_floodlight_2m",
        "mku_vertical_neon_blade_sign_3m",
        "mku_flicker_noodle_sign_2m",
        "mku_noodle_bar_counter_4m",
        "mku_corrugated_alley_awning_4m",
        "mku_tangled_pipe_manifold_4m",
        "mku_rusted_fire_escape_landing_4m",
        "mku_salvaged_generator_skid_3m",
    ]
    mku_mats = mku.build_theme_materials("underworld_alley")
    cache.update(mku.build_underworld_cache(mku_mats, part_ids=mku_ids, verbose=False))

    # 5. `micro_kit_high_society`
    mkhs_ids = [
        "mkhs_curved_brass_glass_balustrade_4m",
        "mkhs_illuminated_arch_portal_4m",
        "mkhs_sculpted_olive_tree_planter_3m",
        "mkhs_brass_wayfinding_monolith_3m",
    ]
    mkhs_mats = mkhs.build_theme_materials("concord_capitol")
    cache.update(mkhs.build_high_society_cache(mkhs_mats, part_ids=mkhs_ids, verbose=False))

    # 6. Wave 1-3 Buildings & Enterable Storefronts (`cdi`, `cdi2`, `cdi3` — ZERO maritime!)
    cdi_ids = [
        "cdi_stepped_terrace_apartments_32m",
        "cdi_cylindrical_atrium_tower_32m",
        "cdi_diagrid_corporate_midrise_32m",
        "cdi_brutalist_concrete_tenement_32m",
        "cdi_interior_city_cantina_bar_16m",
        "cdi_interior_tech_market_shop_16m",
    ]
    c1, _ = cdi.build_cdi_kit_cache(part_ids=cdi_ids, twilight=False, verbose=False)
    cache.update(c1)

    cdi2_ids = [
        "cdi2_botanical_greenhouse_tower_32m",
        "cdi2_cantilever_research_lab_32m",
        "cdi2_artdeco_residential_crescent_32m",
        "cdi2_weathered_foundry_brewery_32m",
        "cdi2_modular_container_flats_32m",
        "cdi2_interior_covered_market_bazaar_24m",
        "cdi2_interior_ship_parts_garage_20m",
    ]
    c2, _ = cdi2.build_cdi2_kit_cache(part_ids=cdi2_ids, twilight=False, verbose=False)
    cache.update(c2)

    cdi3_ids = [
        "cdi3_skybridge_arcade_galleria_28m",
        "cdi3_high_society_embassy_pavilion_32m",
        "cdi3_hillside_terrace_townhomes_24m",
        "cdi3_underworld_noodle_alley_block_24m",
        "cdi3_elevated_tram_maglev_transfer_hub_32m",
        "cdi3_interior_corner_cafe_bakery_16m",
        "cdi3_interior_walkin_apartment_block_18m",
    ]
    c3, _ = cdi3.build_cdi3_kit_cache(part_ids=cdi3_ids, twilight=False, verbose=False)
    cache.update(c3)

    # 7. Groundworks & Skyline Backdrop Towers
    gw_mats = gw.build_groundworks_materials(prefix="GW_PW")
    gwc, _ = gw.build_groundworks_kit_cache(
        gw_mats,
        part_ids=["gw_plaza_courtyard_tile_16m", "gw_concrete_terrace_pad_12m", "gw_industrial_deckway_16m"],
        verbose=False,
    )
    cache.update(gwc)

    mc6_mats = mc6.build_mc6_materials("alpine_day")
    want_mc6 = {"mc6_cornice_pilaster_tower_175m", "mc6_hooded_slate_slab_155m", "mc6_curved_louver_wing_92m"}
    for spec in mc6.MC6_CATALOG:
        if spec["id"] in want_mc6:
            b = mc6.MegaBuilderV6(spec["id"])
            spec["builder"](b)
            cache[spec["id"]] = b.finish(mc6_mats)

    for m in cache.values():
        m.use_fake_user = True

    # Shared scanned-PBR architectural materials for ground decks, sunken pit walls & skypath slabs
    cdi3_mats = cdi3.build_cdi3_materials(twilight=False)
    arch_mats: dict[str, bpy.types.Material] = {
        "paving_light": cdi3_mats["cdi3_travertine_sci_fi"],
        "paving_slate": cdi3_mats["cdi3_hab_slate_floor"],
        "paving_dark": cdi3_mats["cdi3_underworld_concrete"],
        "concrete_wall": cdi3_mats["cdi3_composite_concrete"],
        "steel_trim": mkvm_mats["mkvm_titanium_silver"],
        "slate_trim": mkvm_mats["mkvm_anodized_slate"],
        "chrome_rail": mkvm_mats["mk_chrome"],
        "emi_cyan": cdi3_mats["cdi3_emi_solar_cyan"],
        "emi_warm": mkvm_mats["mkvm_emissive_warm_led"],
        "emi_amber": cdi3_mats["cdi3_emi_cell_amber"],
        "industrial_alloy": cdi3_mats["cdi3_underworld_alloy"],
        "cutaway_deck": make_cutaway_glass_mat("PW_CutawayDeck"),
    }

    print(f"[pathway_showcase] Built {len(cache)} live scanned-PBR modular meshes in {time.time() - t0:.1f}s", flush=True)
    return cache, arch_mats


# ===========================================================================
# 4. District Scene Assembler (Driven by Live `PathwayGraph` + 5 Hero Zones)
# ===========================================================================

class ScenePlacer:
    def __init__(self, cache: dict[str, bpy.types.Mesh], col: bpy.types.Collection) -> None:
        self.cache = cache
        self.col = col
        self.placed_records: list[dict[str, Any]] = []
        self._seq = 0

    def place(
        self,
        part_id: str,
        x: float,
        y: float,
        z: float,
        yaw_deg: float = 0.0,
        *,
        scale: float | tuple[float, float, float] = 1.0,
        pitch_deg: float = 0.0,
        category: str = "arch",
    ) -> bpy.types.Object | None:
        mesh = self.cache.get(part_id)
        if mesh is None:
            print(f"[pathway_showcase] WARNING: missing mesh '{part_id}'", flush=True)
            return None
        self._seq += 1
        obj = bpy.data.objects.new(f"PW_{self._seq:04d}_{part_id}", mesh)
        obj.location = Vector((x, y, z))
        obj.rotation_euler = Euler((0.0, math.radians(pitch_deg), math.radians(yaw_deg)), "XYZ")
        if isinstance(scale, (tuple, list)):
            obj.scale = Vector(scale)
        else:
            obj.scale = Vector((scale, scale, scale))
        self.col.objects.link(obj)
        self.placed_records.append({"part_id": part_id, "category": category, "x": x, "y": y, "z": z})
        return obj


def build_ground_slab_with_cutouts(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    cutouts: list[tuple[float, float, float, float]],
    tunnel_roof_zones: list[tuple[float, float, float, float]] | None = None,
) -> list[bpy.types.Object]:
    """Builds a continuous textured ground promenade slab (`X,Y in [-160,+160], Z in [-6.5, 0.0]`)
    with EXACT open-air cutouts for `-6.0 m` sunken subway pits AND hollow thin-roof tunnel zones
    (`Z in [-1.35, 0.0]`, hollow open passageway below `-1.35 m` down to `-6.0 m`!) so subterranean
    pedestrian underpasses & subway tunnels are 100% OPEN and unobstructed!"""
    t_zones = tunnel_roof_zones or []
    all_rects = list(cutouts) + list(t_zones)
    xs = sorted({-160.0, 160.0} | {v for (x0, x1, _, _) in all_rects for v in (x0, x1)})
    ys = sorted({-160.0, 160.0} | {v for (_, _, y0, y1) in all_rects for v in (y0, y1)})

    deck_objs: list[bpy.types.Object] = []
    idx = 0
    for i in range(len(xs) - 1):
        xa, xb = xs[i], xs[i + 1]
        mx = 0.5 * (xa + xb)
        sx = xb - xa
        if sx < 0.2:
            continue
        for j in range(len(ys) - 1):
            ya, yb = ys[j], ys[j + 1]
            my = 0.5 * (ya + yb)
            sy = yb - ya
            if sy < 0.2:
                continue
            if any(x0 < mx < x1 and y0 < my < y1 for (x0, x1, y0, y1) in cutouts):
                continue
            in_tunnel_roof = any(x0 < mx < x1 and y0 < my < y1 for (x0, x1, y0, y1) in t_zones)
            idx += 1
            if in_tunnel_roof:
                # Street roof deck ONLY (`Z in [-1.35, 0.0]`) leaving full `4.65 m` hollow subterranean tunnel below!
                obj = add_textured_box(
                    col, f"PW_TunnelRoofDeck_{idx:03d}",
                    (mx, my, -0.675), (sx, sy, 1.35),
                    mats["paving_light"], uv_scale=0.14,
                )
            else:
                obj = add_textured_box(
                    col, f"PW_GroundDeck_{idx:03d}",
                    (mx, my, -3.25), (sx, sy, 6.50),
                    mats["paving_light"], uv_scale=0.14,
                )
            deck_objs.append(obj)

    # Flush guided Street Tramway track ribbon running East-West along `Y = -2.0 m` (strictly ZERO asphalt road cars!)
    add_textured_box(col, "PW_TramTrackBed", (0.0, -2.0, 0.015), (272.0, 4.2, 0.03), mats["paving_slate"], uv_scale=0.25)
    for ry in (-2.75, -1.25):
        add_textured_box(col, f"PW_TramRail_{ry}", (0.0, ry, 0.04), (272.0, 0.11, 0.04), mats["chrome_rail"], uv_scale=0.5)
    add_textured_box(col, "PW_TramGuideGlow", (0.0, -2.0, 0.035), (272.0, 0.18, 0.02), mats["emi_cyan"], uv_scale=0.5)
    return deck_objs


def build_open_skypath_segment(
    col: bpy.types.Collection,
    placer: ScenePlacer,
    mats: dict[str, bpy.types.Material],
    a: tuple[float, float],
    b: tuple[float, float],
    deck_z: float = 6.5,
    width_m: float = 4.6,
    *,
    add_rails: bool = True,
    add_pylons: bool = True,
    pylon_stride_m: float = 16.0,
) -> None:
    """Builds a solid, PBR-textured elevated open-air pedestrian promenade deck with titanium fascia,
    recessed cyan floor guide strips, lush glass-planter balustrades (`mkvm_cantilever_balcony_rail_planter_4m`)
    and grounded structural support pylons (`mktr_magrail_power_collector_pylon_6m`) down to Z = 0.0!"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    if length < 1.0:
        return
    ang = math.degrees(math.atan2(dy, dx))
    mx, my = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
    rad = math.radians(ang)
    cx, sy = math.cos(rad), math.sin(rad)
    nx, ny = -sy, cx

    # Main chamfered architectural concrete/travertine walkway slab (top flush at `deck_z`)
    add_textured_box(col, f"PW_SkySlab_{int(mx)}_{int(my)}", (mx, my, deck_z - 0.28), (length, width_m, 0.56), mats["paving_light"], yaw_deg=ang, uv_scale=0.22)
    # Brushed-titanium under-fascia spine + twin glowing cyan edge guide channels!
    add_textured_box(col, f"PW_SkySpine_{int(mx)}_{int(my)}", (mx, my, deck_z - 0.62), (length, width_m * 0.62, 0.20), mats["slate_trim"], yaw_deg=ang, uv_scale=0.25)
    for side in (-1.0, 1.0):
        lx, ly = mx + nx * side * (width_m * 0.42), my + ny * side * (width_m * 0.42)
        add_textured_box(col, f"PW_SkyCyan_{int(lx)}_{int(ly)}", (lx, ly, deck_z + 0.015), (length - 0.4, 0.12, 0.02), mats["emi_cyan"], yaw_deg=ang)

    # Glass-and-greenery cantilevered balustrades along BOTH sides (flush with `deck_z`!)
    if add_rails:
        n_bays = max(1, int(round(length / 4.2)))
        for i in range(n_bays):
            t = (i + 0.5) / n_bays
            px, py = a[0] + t * dx, a[1] + t * dy
            for side in (-1.0, 1.0):
                bx = px + nx * side * (width_m * 0.5 + 0.35)
                by = py + ny * side * (width_m * 0.5 + 0.35)
                # `mkvm_cantilever_balcony_rail_planter_4m` has wall mount at +Y, glass rail at -Y, floor at Z=0.58!
                ry = (ang + (0.0 if side < 0 else 180.0)) % 360.0
                placer.place(
                    "mkvm_cantilever_balcony_rail_planter_4m",
                    bx, by, deck_z - 0.58, ry, category="skypath_balustrade",
                )

    # Structural pylons anchored solidly to Z = 0.0 so ZERO skywalk ever floats!
    if add_pylons:
        n_py = max(1, int(length // pylon_stride_m))
        for i in range(n_py):
            t = (i + 0.5) / n_py
            px, py = a[0] + t * dx, a[1] + t * dy
            # Avoid dropping a pylon inside the Street Tramway (`Y in [-4.5..+0.5]`) or sunken pits!
            if -4.8 < py < 0.8:
                continue
            if (-46.5 < px < -17.5 and -44.5 < py < -19.5) or (-12.5 < px < 12.5 and -24.5 < py < -7.5):
                continue
            placer.place(
                "mktr_magrail_power_collector_pylon_6m",
                px, py, 0.0, ang,
                scale=(0.82, 0.82, (deck_z - 0.55) / 6.0),
                category="skypath_pylon",
            )


def build_pathway_ribbon_overlay(
    col: bpy.types.Collection,
    graph: PathwayGraph,
) -> bpy.types.Object:
    """Constructs the crisp, color-coded 3D glowing pathway weave diagram directly from our LIVE `PathwayGraph`!
    Colors strictly match the architectural legend:
      - Cyan   : Continuous Raised Skypathways (`L+1_skypath`)
      - Blue   : Subway & Sunken Underpasses (`L-1_subsurface`)
      - Amber  : Winding Dog-Leg Back-Alleys & Arcade Cut-Throughs (`L0_ground` alleys/arcades)
      - Orange : Maintenance Catwalks & Pipe-Run Service Routes (`LM_maintenance`)
      - Violet : Elevated Skytransit Maglev (`L+2_skytransit`)
      - Green  : Vertical Stairs, Escalators & Exterior Glass Lifts (`LV_vertical`)
      - Soft Slate-White: Ground pedestrian promenades (`L0_ground` promenades)"""
    palette_specs = [
        ("cyan_skypath",    (0.00, 0.78, 1.00), 2.8),
        ("blue_subsurface", (0.04, 0.24, 1.00), 3.6),
        ("amber_alley",     (1.00, 0.58, 0.02), 2.6),
        ("orange_maint",    (1.00, 0.18, 0.00), 3.2),
        ("violet_maglev",   (0.68, 0.08, 1.00), 3.4),
        ("green_vertical",  (0.04, 0.92, 0.20), 3.2),
        ("white_promenade", (0.35, 0.44, 0.56), 0.7),
    ]
    mats = [make_emissive_ribbon_mat(f"PW_Ribbon_{n}", rgb, s) for (n, rgb, s) in palette_specs]
    idx_map = {n: i for i, (n, _, _) in enumerate(palette_specs)}

    bm = bmesh.new()
    for edge in graph.edges.values():
        pts = edge.waypoints
        if len(pts) < 2:
            continue
        if edge.layer == LAYER_SKYPATH:
            mi, rad, z_lift = idx_map["cyan_skypath"], 0.86, 0.65
        elif edge.layer == LAYER_SUBSURFACE:
            mi, rad, z_lift = idx_map["blue_subsurface"], 1.12, 0.60
        elif edge.layer == LAYER_MAINTENANCE:
            mi, rad, z_lift = idx_map["orange_maint"], 0.84, 0.60
        elif edge.layer == LAYER_SKYTRANSIT:
            mi, rad, z_lift = idx_map["violet_maglev"], 1.15, 0.85
        elif edge.layer == LAYER_VERTICAL:
            mi, rad, z_lift = idx_map["green_vertical"], 0.76, 0.0
        else:
            if any(k in edge.kind for k in ("alley", "arcade", "courtyard", "bazaar", "market", "stepped")):
                mi, rad, z_lift = idx_map["amber_alley"], 0.74, 0.70
            else:
                mi, rad, z_lift = idx_map["white_promenade"], 0.24, 0.35

        for a, b in zip(pts[:-1], pts[1:]):
            add_tube_segment(
                bm,
                (a[0], a[1], a[2] + z_lift),
                (b[0], b[1], b[2] + z_lift),
                radius=rad, segs=8, mat_idx=mi,
            )

    # Also add vertical green highlight beacons at every VerticalConnector & TransitHubNode!
    for vc in graph.connectors.values():
        add_tube_segment(
            bm,
            (vc.x, vc.y, vc.z_bottom),
            (vc.x, vc.y, vc.z_top + 0.6),
            radius=0.88, segs=8, mat_idx=idx_map["green_vertical"],
        )

    mesh = bpy.data.meshes.new("PW_3DWeaveRibbons")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new("PW_3DWeaveRibbons", mesh)
    col.objects.link(obj)
    return obj


def build_showcase_district(
    scene: bpy.types.Scene,
    graph: PathwayGraph,
    cache: dict[str, bpy.types.Mesh],
    mats: dict[str, bpy.types.Material],
) -> dict[str, Any]:
    """Assembles the complete 260x260 m grounded sci-fi multi-level verticality proof district!"""
    col_arch = bpy.data.collections.new("PW_Architecture")
    col_lights = bpy.data.collections.new("PW_Lights")
    col_ribbons = bpy.data.collections.new("PW_WeaveRibbons")
    for c in (col_arch, col_lights, col_ribbons):
        scene.collection.children.link(c)

    placer = ScenePlacer(cache, col_arch)

    # 1. Ground deck with TWO cleanly carved open sunken subway lightwell pits AND hollow tunnel voids:
    #    - Pit A (Shot 3 Subway Descent & Sunken Underpass Plaza): X in [-46, -18], Y in [-44, -20]
    #    - Pit B (Shot 6 4-Level Transit Interchange Subway Trench): X in [-11, +11], Y in [-23, -9]
    #    - Tunnel Roof Zones (street roof ONLY from Z=-1.35..0.0 -> 4.65m HOLLOW glowing tunnels below!):
    #        * Tunnel A: X in [-18, +14], Y in [-36.2, -27.8] (Shot 3 vaulted underpass!)
    #        * Tunnel B: X in [-4.2, +4.2], Y in [-9.0, +10.0] (Shot 6 subway concourse!)
    cutouts = [
        (-46.0, -18.0, -44.0, -20.0),
        (-11.0, +11.0, -23.0,  -9.0),
    ]
    tunnel_roof_zones = [
        (-18.0, +14.0, -36.2, -27.8),
        (-4.2,   +4.2,  -9.0, +10.0),
    ]
    ground_deck_objs = build_ground_slab_with_cutouts(col_arch, mats, cutouts, tunnel_roof_zones)

    # Outer urban dark horizon ground skirt beyond ±160 m so horizon never drops into void
    add_textured_box(col_arch, "PW_HorizonGround", (0.0, 0.0, -7.2), (1600.0, 1600.0, 1.0), mats["paving_dark"], uv_scale=0.04)

    # =====================================================================
    # HERO ZONE A: 4-LEVEL VERTICAL TRANSIT INTERCHANGE AT (0, 0) (Shot 6!)
    #   Level -1 (-6.0 m): Open Subway lightwell trench + vaulted concourse
    #   Level  0 ( 0.0 m): Street Tram promenade + articulated sci-fi tram
    #   Level +1 (+6.5 m): Continuous Raised Skypathway + glass lift shaft
    #   Level +2 (+12.0 m): Elevated Maglev Guideway + 3-car bullet trainset
    # =====================================================================
    # Level -1 Pit B floor & solid retaining walls (`X in [-11,+11], Y in [-23,-9], Z=-6.0`)
    add_textured_box(col_arch, "PW_HubSubFloor", (0.0, -14.0, -6.25), (26.0, 34.0, 0.50), mats["paving_slate"], uv_scale=0.22)
    add_textured_box(col_arch, "PW_HubSubWallW", (-11.3, -16.0, -3.0), (0.60, 14.6, 6.0), mats["concrete_wall"], uv_scale=0.20)
    add_textured_box(col_arch, "PW_HubSubWallE", (+11.3, -16.0, -3.0), (0.60, 14.6, 6.0), mats["concrete_wall"], uv_scale=0.20)
    add_textured_box(col_arch, "PW_HubSubWallS", (0.0, -23.3, -3.0), (23.2, 0.60, 6.0), mats["concrete_wall"], uv_scale=0.20)
    # Recessed ceiling apron along North edge (`Y = -9.0`, Z = -1.3..0.0) framing tunnel entrance cleanly!
    add_textured_box(col_arch, "PW_HubSubLintelN", (0.0, -9.0, -0.70), (22.6, 0.80, 1.40), mats["slate_trim"], uv_scale=0.22)
    add_textured_box(col_arch, "PW_HubSubCyanStrip", (0.0, -9.42, -1.34), (20.0, 0.14, 0.10), mats["emi_cyan"])

    # Sculpted Illuminated Pedestrian Underpass Tunnel heading North under the Tram Boulevard (`Z = -6.0 m`)!
    for ty in (-7.2, -2.8, +1.6, +6.0):
        placer.place("mkvm_pedestrian_underpass_arch_rib_8m", 0.0, ty, -6.0, 0.0, category="hub_subway_tunnel")
    # Glowing Subway Fare Gates, Platform Screen Doors, Kiosks & Route Map inside Level -1 Trench!
    placer.place("mktr_contactless_fare_gate_bank_6m", 0.0, -10.4, -6.0, 0.0, category="hub_fare_gates")
    placer.place("mktr_platform_screen_door_bay_8m", -6.2, -11.5, -6.0, 90.0, category="hub_psd")
    placer.place("mktr_ticket_holo_kiosk_2m", +6.4, -12.0, -6.0, -90.0, category="hub_ticket_kiosk")
    placer.place("mktr_transit_route_map_wall_4m", +8.5, -16.0, -6.0, -90.0, category="hub_route_map")
    placer.place("mktr_suspended_direction_sign_4m", 0.0, -10.8, -2.6, 0.0, category="hub_sub_sign")
    # Gleaming Underground Subway Train nose visible right behind the glass Platform Screen Doors!
    placer.place("mktr_maglev_lead_cab_car_14m", -8.8, -11.0, -5.90, 90.0, category="hub_subway_train")

    # Twin Dual-Lane Escalators descending cleanly from Street Plaza (`Z = 0.0`, `Y = -22`) -> Mid-Landing (`Z = -3.96`) -> Stair to `-6.0`!
    add_textured_box(col_arch, "PW_HubSubLanding", (-3.5, -19.2, -4.18), (9.5, 4.2, 0.44), mats["concrete_wall"], uv_scale=0.22)
    placer.place("mktr_station_escalator_bank_8m", +4.4, -19.2, -3.96, 0.0, category="hub_subway_escalator")
    placer.place("mkvm_narrow_alley_stair_flight_4m", -4.8, -15.4, -6.0, 180.0, scale=(1.1, 1.0, 1.12), category="hub_subway_stair")
    # Street-level safety balustrades rimming the open Level -1 Subway Lightwell Trench (`Z = 0.0`)
    for bx in (-8.5, -4.2, +4.2, +8.5):
        placer.place("mkhs_curved_brass_glass_balustrade_4m", bx, -23.3, 0.0, 0.0, category="hub_pit_rail")
    for by in (-20.8, -16.0, -11.2):
        placer.place("mkhs_curved_brass_glass_balustrade_4m", -11.3, by, 0.0, 90.0, category="hub_pit_rail")
        placer.place("mkhs_curved_brass_glass_balustrade_4m", +11.3, by, 0.0, -90.0, category="hub_pit_rail")
    # Overhead transit wayfinding arch welcoming commuters down into Level -1 Subway!
    placer.place("mktr_pedestrian_concourse_arch_8m", +8.5, -19.2, 0.0, 90.0, category="hub_subway_portal")

    # Level 0 (Z = 0.0 m): Articulated Street Tram + Boarding Shelter + Brushed-Titanium Catenary Arches!
    placer.place("mktr_street_tram_articulated_car_12m", -3.2, -2.0, 0.04, 0.0, category="street_tram")
    placer.place("mktr_street_tram_articulated_car_12m", +46.0, -2.0, 0.04, 180.0, category="street_tram")
    placer.place("mktr_tram_boarding_canopy_shelter_10m", +10.5, +1.8, 0.0, 0.0, category="tram_shelter")
    for ax in (-56.0, -34.0, -14.0, +14.0, +36.0, +58.0):
        placer.place("mkvm_tram_overhead_catenary_arch_10m", ax, -2.0, 0.0, 90.0, category="tram_catenary")
    placer.place("mkvm_vertical_district_address_pylon_5m", -13.6, -6.4, 0.0, 20.0, category="hub_address_pylon")
    placer.place("mkst_neighborhood_holo_map_kiosk_3m", +13.4, -6.2, 0.0, -25.0, category="hub_map_kiosk")
    placer.place("mkst_tall_civic_streetlamp_7m", -15.5, -10.5, 0.0, 0.0, category="hub_streetlamp")
    placer.place("mkst_tall_civic_streetlamp_7m", +15.8, -10.5, 0.0, 180.0, category="hub_streetlamp")
    placer.place("mkst_tree_grate_planter_bed_4m", -16.8, -16.5, 0.0, 15.0, category="hub_planter")
    placer.place("mkst_tree_grate_planter_bed_4m", +17.2, -16.5, 0.0, -15.0, category="hub_planter")

    # Level +1 (Z = +6.5 m): Continuous Raised Skypathway weaving right across the Interchange + Glass Lift Shaft!
    # Enclosed panoramic glass skybridge spanning `X = -12..+12` at `Y = +5.2, Z = +6.5` (3 seamless 8 m bays!)
    for sx in (-8.0, 0.0, +8.0):
        placer.place("mkvm_enclosed_glass_skybridge_8m", sx, +5.2, 6.5 - 0.56, 0.0, category="hub_skybridge")
    # Structural piers supporting the skybridge ends cleanly down to Z = 0.0!
    for px in (-12.2, +12.2):
        placer.place("mktr_magrail_power_collector_pylon_6m", px, +5.2, 0.0, 0.0, scale=(0.90, 0.90, 1.02), category="hub_sky_pylon")
    # Sleek Exterior Panoramic Glass Lift Shaft rising cleanly from Street (Z = 0.0) through Skypath (+6.5 m) to Maglev (+12.0 m)!
    placer.place("mkvm_exterior_glass_lift_shaft_12m", +14.6, +5.2, 0.0, -20.0, scale=(1.0, 1.0, 1.08), category="hub_glass_lift")
    placer.place("mkvm_exterior_glass_lift_shaft_12m", -14.6, +5.2, 0.0, +20.0, scale=(1.0, 1.0, 1.08), category="hub_glass_lift")
    # Skybridge-to-Street grand escalator bank on East side (+19, +2)
    add_textured_box(col_arch, "PW_HubEscLand", (+24.8, +5.2, 3.74), (6.5, 5.2, 0.44), mats["concrete_wall"], uv_scale=0.22)
    placer.place("mktr_magrail_power_collector_pylon_6m", +24.8, +5.2, 0.0, 0.0, scale=(0.75, 0.75, 0.60), category="hub_esc_pylon")
    placer.place("mktr_station_escalator_bank_8m", +19.5, +5.2, 0.0, 0.0, category="hub_sky_escalator")
    placer.place("mktr_station_escalator_bank_8m", +24.8, +8.2, 3.96, 90.0, scale=(0.78, 0.95, 0.65), category="hub_sky_escalator_top")

    # Level +2 (Z = +12.0 m): Continuous Elevated Skytransit Maglev Guideway along `Y = +12.2 m` + 3-Car Bullet Trainset!
    for mx in range(-112, 120, 16):
        placer.place("mktr_elevated_magrail_track_beam_16m", float(mx), +12.2, 12.0 - 2.28, 0.0, category="maglev_beam")
        if abs(mx) % 32 == 16:
            placer.place(
                "mktr_magrail_power_collector_pylon_6m",
                float(mx), +12.2, 0.0, 0.0,
                scale=(1.15, 1.15, (12.0 - 2.15) / 6.0),
                category="maglev_pylon",
            )
    # Gleaming 3-Car Bullet-Nose Maglev Trainset gliding right across the top of the 4-Level Interchange!
    placer.place("mktr_maglev_lead_cab_car_14m", +16.3, +12.2, 11.98, 0.0, category="maglev_train")
    placer.place("mktr_maglev_passenger_coach_14m", +2.0, +12.2, 11.98, 0.0, category="maglev_train")
    placer.place("mktr_maglev_lead_cab_car_14m", -12.3, +12.2, 11.98, 180.0, category="maglev_train")
    # Overhead departure gantry & acoustic glass barriers framing the elevated Maglev station deck!
    placer.place("mktr_overhead_departure_gantry_8m", -22.0, +12.2, 11.75, 90.0, scale=1.15, category="maglev_gantry")
    placer.place("mktr_overhead_departure_gantry_8m", +26.0, +12.2, 11.75, 90.0, scale=1.15, category="maglev_gantry")
    # Elevated Transfer Hub architecture flanking directly behind the Maglev deck (`Y = +26.0`)
    placer.place("cdi3_elevated_tram_maglev_transfer_hub_32m", 0.0, +27.5, 0.0, 0.0, scale=1.0, category="transfer_hub_building")

    # =====================================================================
    # HERO ZONE B: CONTINUOUS MULTI-BLOCK RAISED SKYPATHWAY LOOP (+6.5 m) (Shot 2!)
    #   Forms a massive unbroken 600+ m closed elevated pedestrian loop weaving across
    #   blocks, plazas, upper shopping galleries & street tram corridors!
    # =====================================================================
    # Main open sunlit raised promenade along `Y = -7.8 m` (West wing `X = -66..-14`),
    # sweeping smoothly North across `X = -14` to join the central Interchange Skypathway (`Y = +5.2`)
    # so Shot 2 sees a continuous sweeping raised promenade + glass skybridge AND Shot 6 sees ALL 4 levels unobstructed!
    build_open_skypath_segment(col_arch, placer, mats, (-66.0, -7.8), (-14.0, -7.8), deck_z=6.5, width_m=4.6)
    placer.place("mkvm_enclosed_glass_skybridge_8m", -14.0, -1.3, 6.5 - 0.56, 90.0, scale=(1.55, 1.0, 1.0), category="skypath_glass_bridge")
    build_open_skypath_segment(col_arch, placer, mats, (+14.0, -7.8), (+66.0, -7.8), deck_z=6.5, width_m=4.6)
    placer.place("mkvm_enclosed_glass_skybridge_8m", +14.0, -1.3, 6.5 - 0.56, 90.0, scale=(1.55, 1.0, 1.0), category="skypath_glass_bridge")

    # Transverse N-S continuous raised skypathway arms closing the multi-block loop!
    # West N-S arm (`X = -64, Y = -56..+56`)
    build_open_skypath_segment(col_arch, placer, mats, (-64.0, -56.0), (-64.0, -10.0), deck_z=6.5, width_m=4.4)
    placer.place("mkvm_enclosed_glass_skybridge_8m", -64.0, -2.0, 6.5 - 0.56, 90.0, scale=(1.45, 1.0, 1.0), category="skypath_glass_bridge")
    build_open_skypath_segment(col_arch, placer, mats, (-64.0, +5.2), (-64.0, +56.0), deck_z=6.5, width_m=4.4)
    # East N-S arm (`X = +64, Y = -56..+56`)
    build_open_skypath_segment(col_arch, placer, mats, (+64.0, -56.0), (+64.0, -10.0), deck_z=6.5, width_m=4.4)
    placer.place("mkvm_enclosed_glass_skybridge_8m", +64.0, -2.0, 6.5 - 0.56, 90.0, scale=(1.45, 1.0, 1.0), category="skypath_glass_bridge")
    build_open_skypath_segment(col_arch, placer, mats, (+64.0, +5.2), (+64.0, +56.0), deck_z=6.5, width_m=4.4)
    # North & South E-W closing rings (`Y = +56` & `Y = -56`) + Mid-West arm connecting Shot 2 & Shot 3!
    build_open_skypath_segment(col_arch, placer, mats, (-64.0, +56.0), (+64.0, +56.0), deck_z=6.5, width_m=4.4)
    build_open_skypath_segment(col_arch, placer, mats, (-64.0, -56.0), (+64.0, -56.0), deck_z=6.5, width_m=4.4)
    # Mid-East N-S skypath connecting our Shot 5 Alley Stair Cascade (`X = +44, Y = -28`) straight into the main skypath loop!
    build_open_skypath_segment(col_arch, placer, mats, (+44.0, -56.0), (+44.0, -10.0), deck_z=6.5, width_m=4.2)
    # Mid-West elevated terrace gallery connecting Hub (`-12, +5.2`) across to West ring (`-64, +5.2`)!
    build_open_skypath_segment(col_arch, placer, mats, (-64.0, +5.2), (-12.0, +5.2), deck_z=6.5, width_m=4.4)
    build_open_skypath_segment(col_arch, placer, mats, (+12.0, +5.2), (+64.0, +5.2), deck_z=6.5, width_m=4.4)

    # Rich Pedestrian Life & Upper-Gallery Amenities tucked neatly along Shot 2 Gallery Bay (`Y = -12.5, Z = +6.5`),
    # keeping the central +6.5m raised promenade 100% OPEN and unobstructed!
    placer.place("mkvm_vertical_district_address_pylon_5m", -13.2, -10.8, 6.5, -15.0, scale=0.88, category="skypath_wayfinding")
    placer.place("mkst_cafe_bistro_patio_set_3m", -21.5, -12.8, 6.5, 10.0, scale=0.88, category="skypath_cafe")
    placer.place("mkvm_rooftop_skygarden_pergola_6m", -29.0, -13.8, 6.5, 0.0, scale=0.95, category="skypath_pergola")
    add_textured_box(col_arch, "PW_SkyGalleryBay", (-26.0, -13.4, 6.5 - 0.28), (18.0, 7.6, 0.56), mats["paving_light"], uv_scale=0.22)
    placer.place("mktr_magrail_power_collector_pylon_6m", -29.0, -14.5, 0.0, 0.0, scale=(0.85, 0.85, 1.0), category="skypath_gallery_pylon")
    placer.place("mkst_tall_civic_streetlamp_7m", -20.0, -5.6, 6.5, 0.0, scale=0.82, category="skypath_lamp")
    placer.place("mkst_tall_civic_streetlamp_7m", -42.0, -5.6, 6.5, 0.0, scale=0.82, category="skypath_lamp")
    placer.place("mkvm_exterior_glass_lift_shaft_12m", -38.5, -12.2, 0.0, 0.0, scale=(1.0, 1.0, 0.95), category="skypath_lift")
    # Extra Street Tram right along the sunlit lower avenue at `X = -22, Y = -2.0` clearly visible looking down from Shot 2!
    placer.place("mktr_street_tram_articulated_car_12m", -21.5, -2.0, 0.04, 0.0, category="street_tram_west")
    # Upper-floor shopping gallery backdrop framing the right side of Shot 2 (`Y = -24`? Keep clear of Pit A `Y in [-44,-20]` -> place at `X = -32, Y = +24` and `X = +26, Y = -22`!)
    placer.place("cdi3_skybridge_arcade_galleria_28m", -36.0, +24.5, 0.0, 0.0, scale=1.0, category="upper_gallery_building")
    placer.place("cdi2_botanical_greenhouse_tower_32m", +34.0, +28.0, 0.0, 0.0, scale=0.95, category="skyline_building")

    # =====================================================================
    # HERO ZONE C: SUBWAY DESCENT & SUNKEN UNDERPASS PLAZA (Shot 3!)
    #   Open sunken lightwell pit A: `X in [-46, -18], Y in [-44, -20], Z = -6.0`
    #   Sunlit stepped court -> covered escalators -> vaulted glowing underpass!
    # =====================================================================
    # Subterranean floor slab (`Z = -6.0 m`, extending East under avenue to `X = +16`!)
    add_textured_box(col_arch, "PW_SubPitFloor", (-18.0, -32.0, -6.25), (68.0, 26.0, 0.50), mats["paving_slate"], uv_scale=0.22)
    # Solid perimeter concrete retaining walls framing the sunlit sunken lightwell pit (`Z = -6.0..0.0`)
    add_textured_box(col_arch, "PW_SubPitWallW", (-46.3, -32.0, -3.0), (0.60, 24.6, 6.0), mats["concrete_wall"], uv_scale=0.18)
    add_textured_box(col_arch, "PW_SubPitWallN", (-32.0, -19.7, -3.0), (28.6, 0.60, 6.0), mats["concrete_wall"], uv_scale=0.18)
    add_textured_box(col_arch, "PW_SubPitWallS", (-32.0, -44.3, -3.0), (28.6, 0.60, 6.0), mats["concrete_wall"], uv_scale=0.18)
    # East portal lintel header above the vaulted pedestrian underpass mouth (`X = -18.0`, Z = -1.35..0.0)
    add_textured_box(col_arch, "PW_SubPortalHead", (-17.8, -32.0, -0.70), (1.0, 24.6, 1.40), mats["slate_trim"], uv_scale=0.20)
    add_textured_box(col_arch, "PW_SubPortalGlow", (-18.32, -32.0, -1.32), (0.14, 18.0, 0.12), mats["emi_cyan"])

    # Sunlit Terraced Retaining Planter Walls cascading greenery down the North & South pit flanks!
    for tx in (-41.0, -34.5, -28.0, -21.5):
        placer.place("mkvm_terraced_retaining_planter_wall_6m", tx, -21.4, -6.0, 0.0, scale=(1.0, 1.0, 1.15), category="sunken_planter_wall")
        placer.place("mkvm_terraced_retaining_planter_wall_6m", tx, -42.6, -6.0, 180.0, scale=(1.0, 1.0, 1.15), category="sunken_planter_wall")
    # Street-rim glass safety balustrades enclosing the sunken plaza rim cleanly at Z = 0.0!
    for tx in (-43.0, -38.5, -34.0, -29.5, -25.0, -20.5):
        placer.place("mkhs_curved_brass_glass_balustrade_4m", tx, -19.8, 0.0, 180.0, category="sunken_rim_rail")
        placer.place("mkhs_curved_brass_glass_balustrade_4m", tx, -44.2, 0.0, 0.0, category="sunken_rim_rail")

    # Covered Dual-Lane Escalators descending cleanly West -> East (`Z = 0.0 -> -3.96 m` -> solid mid terrace -> stair to `-6.0 m`)!
    add_textured_box(col_arch, "PW_SubMidTerrace", (-35.5, -32.0, -5.00), (6.4, 14.0, 2.04), mats["concrete_wall"], uv_scale=0.22)
    # Upper escalator climbs +X from `-3.96` up to `0.0` -> rotate 180° so high end docks at `X = -45.5, Z = 0.0` and low end lands at `X = -37.5, Z = -3.96`!
    placer.place("mktr_station_escalator_bank_8m", -41.5, -30.2, -3.96, 180.0, category="subway_escalator")
    placer.place("mktr_station_escalator_bank_8m", -41.5, -33.8, -3.96, 180.0, category="subway_escalator")
    # Sleek Rain/Sun Canopy grounded squarely on the solid West street deck (`X = -47.6`) sheltering escalator entry!
    placer.place("mkst_rain_shelter_walkway_canopy_8m", -47.6, -32.0, 0.0, 90.0, scale=(1.1, 1.0, 1.0), category="subway_canopy")
    # Wide lower stair flights stepping cleanly from Mid Terrace (`Z = -3.96`) down onto Sunken Plaza (`Z = -6.0`)!
    placer.place("mkvm_narrow_alley_stair_flight_4m", -30.4, -30.2, -6.0, 90.0, scale=(1.1, 1.0, 1.12), category="subway_lower_stair")
    placer.place("mkvm_narrow_alley_stair_flight_4m", -30.4, -33.8, -6.0, 90.0, scale=(1.1, 1.0, 1.12), category="subway_lower_stair")
    # Exterior Glass Lift Shaft rising straight out of the Sunken Plaza (`-6.0 m`) up past street (`0.0 m`) to `+6.5 m`!
    placer.place("mkvm_exterior_glass_lift_shaft_12m", -22.5, -24.8, -6.0, 0.0, scale=(1.0, 1.0, 1.10), category="subway_glass_lift")

    # Illuminated Subterranean Pedestrian Underpass Tunnel (`mkvm_pedestrian_underpass_arch_rib_8m`, 7 seamless bays along +X)!
    for ux in (-15.8, -11.4, -7.0, -2.6, +1.8, +6.2, +10.6):
        placer.place("mkvm_pedestrian_underpass_arch_rib_8m", ux, -32.0, -6.0, -90.0, category="underpass_tunnel_arch")
    # Subterranean Transit Amenities: Contactless Fare Gates, Route Map, Ticket Kiosks, Hanging Signs & Platform Screen Doors!
    placer.place("mktr_contactless_fare_gate_bank_6m", -19.8, -32.0, -6.0, 90.0, category="subway_fare_gates")
    placer.place("mktr_ticket_holo_kiosk_2m", -24.5, -36.6, -6.0, 180.0, category="subway_kiosk")
    placer.place("mktr_transit_route_map_wall_4m", -24.5, -27.2, -6.0, 0.0, category="subway_map")
    placer.place("mkvm_vertical_district_address_pylon_5m", -25.8, -38.8, -6.0, 45.0, scale=0.88, category="subway_pylon")
    placer.place("mktr_suspended_direction_sign_4m", -18.5, -32.0, -2.5, 90.0, category="subway_sign")
    placer.place("mktr_platform_screen_door_bay_8m", -9.0, -28.6, -6.0, 0.0, category="subway_psd")
    placer.place("mktr_platform_screen_door_bay_8m", -1.0, -28.6, -6.0, 0.0, category="subway_psd")
    placer.place("mktr_tactile_platform_edge_strip_8m", -9.0, -29.4, -6.0, 0.0, category="subway_tactile")
    placer.place("mktr_tactile_platform_edge_strip_8m", -1.0, -29.4, -6.0, 0.0, category="subway_tactile")
    placer.place("mktr_transit_route_map_wall_4m", +11.8, -32.0, -6.0, -90.0, category="subway_tunnel_end_map")
    placer.place("mkst_cafe_bistro_patio_set_3m", -25.5, -26.5, -6.0, 20.0, category="sunken_plaza_cafe")
    placer.place("mkst_recessed_trench_drain_grate_4m", -24.5, -32.0, -6.19, 0.0, category="sunken_drain")

    # =====================================================================
    # HERO ZONE D: GRITTY MAINTENANCE CATWALK & PIPE-RUN SERVICE ALLEY (Shot 4!)
    #   Location: Rear industrial corridor along `Y = +66.0 m`, `X in [+8, +58]`
    #   Catwalk deck at `Z = +3.8 m` cantilevered off North industrial wall (`Y = +69.6`)!
    # =====================================================================
    # Dark rain-dampened brutalist alley floor strip along `Y = +65.5`
    add_textured_box(col_arch, "PW_MaintAlleyFloor", (+33.0, +65.5, 0.02), (56.0, 10.5, 0.04), mats["paving_dark"], uv_scale=0.28)
    # Continuous rear industrial concrete/steel service wall backing the North catwalk (`Y = +69.8`)
    # so cantilevered brackets bolt solidly into textured architecture (ZERO air gap!)
    add_textured_box(col_arch, "PW_MaintNorthWall", (+33.0, +70.2, 6.2), (56.0, 1.0, 12.4), mats["industrial_alloy"], uv_scale=0.18)
    add_textured_box(col_arch, "PW_MaintSouthWall", (+33.0, +60.6, 5.4), (54.0, 1.0, 10.8), mats["concrete_wall"], uv_scale=0.18)
    # Backing foundry silhouettes rising above BOTH service walls!
    placer.place("cdi2_weathered_foundry_brewery_32m", +24.0, +86.5, 0.0, 0.0, scale=0.98, category="maint_foundry_n1")
    placer.place("cdi2_modular_container_flats_32m", +54.0, +84.5, 0.0, 0.0, scale=0.95, category="maint_foundry_n2")
    placer.place("cdi_brutalist_concrete_tenement_32m", +24.0, +46.5, 0.0, 180.0, scale=0.88, category="maint_foundry_s1")
    placer.place("cdi2_weathered_foundry_brewery_32m", +52.0, +46.0, 0.0, 180.0, scale=0.85, category="maint_foundry_s2")

    # Continuous 42 m Perforated Steel-Grate Cantilevered Maintenance Catwalk (`mkvm_open_mezzanine_catwalk_6m`, 7 bays!)
    # `mkvm_open_mezzanine_catwalk_6m` wall mount at local Y=+1.24, grate at Z=+0.96 -> place at Y=+68.45, Z=+2.84!
    for cx_m in (+15.0, +21.0, +27.0, +33.0, +39.0, +45.0, +51.0):
        placer.place("mkvm_open_mezzanine_catwalk_6m", cx_m, +68.45, 3.80 - 0.96, 0.0, category="maint_catwalk")
    # Recessed armored service doors, HVAC stacks, utility cabinets & rainwater downspouts mounted flush on North wall!
    for dx_m in (+20.5, +34.5, +47.5):
        placer.place("mkvm_armored_service_door_intercom_3m", dx_m, +69.65, 3.80, 0.0, category="maint_service_door")
        placer.place("mkvm_armored_service_door_intercom_3m", dx_m + 3.0, +69.65, 0.0, 0.0, category="maint_service_door_grd")
    for hx_m in (+24.8, +39.8, +52.0):
        placer.place("mkvm_wall_hvac_condenser_stack_3m", hx_m, +69.55, 3.85, 0.0, category="maint_hvac_wall")
    for ux_m in (+17.5, +30.5, +43.5):
        placer.place("mkvm_wall_utility_meter_cabinet_3m", ux_m, +69.62, 3.85, 0.0, category="maint_meter_wall")
        placer.place("mkvm_exterior_rain_downspout_pipe_6m", ux_m + 1.8, +69.55, 0.0, 0.0, category="maint_downspout")
        placer.place("mkst_exterior_conduit_cable_tray_6m", ux_m, +69.60, 6.65, 0.0, category="maint_conduit_tray")
    # Opposite South industrial wall: fire-escape landings, tangled pipe manifolds & conduit runs!
    for fx_m in (+22.0, +36.0, +49.0):
        placer.place("mku_rusted_fire_escape_landing_4m", fx_m, +61.45, 4.10, 180.0, category="maint_fire_escape")
        placer.place("mku_tangled_pipe_manifold_4m", fx_m + 2.0, +61.6, 0.0, 180.0, category="maint_pipe_manifold")
        placer.place("mkst_wall_alley_sconce_pair_2m", fx_m - 2.0, +61.3, 3.0, 180.0, category="maint_sconce")
    # Overhead spanning industrial cable festoons, steel conduit pipes & hanging cage floodlights!
    for ox_m in (+19.0, +28.0, +37.0, +46.0):
        placer.place("mku_overhead_cable_festoon_6m", ox_m, +65.4, 5.2, 90.0, scale=(1.45, 1.0, 1.0), category="maint_festoon")
        placer.place("mku_hanging_cage_floodlight_2m", ox_m + 4.0, +65.5, 6.4, 0.0, scale=1.1, category="maint_floodlight")
    # Overhead dark weathered anodized-slate steel utility pipes spanning high along the opposite wall (ZERO center white glare!)
    for py_p, pz_p in ((+62.6, 7.4), (+64.4, 7.8)):
        add_textured_box(col_arch, f"PW_PipeRun_{py_p}", (+33.0, py_p, pz_p), (52.0, 0.30, 0.30), mats["slate_trim"], uv_scale=0.5)
    # Industrial terminus building & overhead skybridge closing the far East horizon of the pipe canyon (`X = +66, Y = +66`)!
    placer.place("cdi2_interior_ship_parts_garage_20m", +68.0, +66.0, 0.0, -90.0, scale=0.95, category="maint_far_terminus")
    placer.place("mkvm_enclosed_glass_skybridge_8m", +56.0, +65.5, 8.2, 90.0, scale=(1.4, 1.0, 1.0), category="maint_far_skybridge")
    # Exterior Steel Service Staircase tucked cleanly alongside the catwalk (`Y = +65.4`) climbing Alley (0.0) -> Catwalk (+3.8 m)!
    add_textured_box(col_arch, "PW_MaintStairLand", (+41.2, +65.2, 0.90), (3.4, 3.2, 1.80), mats["concrete_wall"], uv_scale=0.25)
    placer.place("mkvm_narrow_alley_stair_flight_4m", +37.4, +65.2, 0.0, -90.0, category="maint_service_stair_lo")
    placer.place("mkvm_narrow_alley_stair_flight_4m", +41.4, +66.4, 1.80, 0.0, scale=(0.92, 0.72, 1.08), category="maint_service_stair_hi")
    # Ground-level gritty utility crates, generator skids & flush trench drains in the pipe alley below!
    for gx_m in (+20.0, +28.5, +46.5):
        placer.place("mkvm_alley_crate_barrel_alcove_3m", gx_m, +63.2, 0.0, 20.0, category="maint_crates")
        placer.place("mkst_recessed_trench_drain_grate_4m", gx_m + 2.0, +65.4, -0.17, 0.0, category="maint_drain")
    placer.place("mku_salvaged_generator_skid_3m", +31.5, +62.8, 0.0, 175.0, category="maint_gen_skid")

    # =====================================================================
    # HERO ZONE E: DOG-LEG WINDING NARROW BACK-ALLEY & ARCADE SHORTCUT (Shot 5!)
    #   Slicing through Block (2, 1): starts at (+14, -36), dog-legs around (+28, -32)
    #   to (+42, -26) where an open stone-and-steel stair cascade climbs straight UP to +6.5 m!
    # =====================================================================
    # Warm dark wet-stone alley pavement strip following the dog-leg bend!
    add_textured_box(col_arch, "PW_AlleyFloor1", (+21.0, -34.0, 0.02), (18.0, 6.2, 0.04), mats["paving_dark"], yaw_deg=14.0, uv_scale=0.30)
    add_textured_box(col_arch, "PW_AlleyFloor2", (+36.0, -29.0, 0.02), (20.0, 7.2, 0.04), mats["paving_dark"], yaw_deg=22.0, uv_scale=0.30)

    # Real Enterable Storefronts & Arcade Buildings tightly framing the dog-leg bend (~5.2 m canyon width)!
    # North flank (facing South into alley): Corner Cafe + Tech Market Shop + Skybridge Arcade Galleria!
    placer.place("cdi3_interior_corner_cafe_bakery_16m", +18.5, -23.0, 0.0, 14.0, scale=0.95, category="alley_cafe")
    placer.place("cdi_interior_tech_market_shop_16m", +34.5, -18.2, 0.0, 22.0, scale=0.95, category="alley_shop")
    # South flank (facing North into alley): City Cantina Bar + Walk-In Apartment Block + Underworld Noodle Conduit!
    placer.place("cdi_interior_city_cantina_bar_16m", +20.0, -44.2, 0.0, 194.0, scale=0.95, category="alley_cantina")
    placer.place("cdi3_interior_walkin_apartment_block_18m", +37.5, -40.2, 0.0, 202.0, scale=0.94, category="alley_apartments")
    placer.place("cdi3_underworld_noodle_alley_block_24m", +56.5, -24.5, 0.0, 112.0, scale=0.95, category="alley_arcade_terminus")

    # Intimate Glowing Overhead Lantern Spans, Neon Blade Signs, Folding Noodle Tables & Holo Directories!
    for lx_a, ly_a, yaw_a in ((+18.5, -34.6, 104.0), (+25.0, -32.8, 106.0), (+31.5, -30.5, 112.0)):
        placer.place("mkvm_alley_overhead_lantern_span_6m", lx_a, ly_a, 3.35, yaw_a, scale=1.02, category="alley_lantern_span")
    placer.place("mkvm_alley_folding_noodle_table_2m", +20.8, -32.4, 0.0, 14.0, category="alley_noodle_table")
    placer.place("mkvm_alley_folding_noodle_table_2m", +26.2, -35.0, 0.0, 194.0, category="alley_noodle_table")
    placer.place("mku_noodle_bar_counter_4m", +24.8, -30.2, 0.0, 14.0, scale=0.88, category="alley_noodle_bar")
    placer.place("mku_flicker_noodle_sign_2m", +24.8, -30.2, 2.85, 14.0, category="alley_noodle_sign")
    placer.place("mkvm_holo_alley_directory_wall_3m", +28.8, -34.4, 0.0, 196.0, category="alley_directory")
    placer.place("mkvm_alley_crate_barrel_alcove_3m", +17.4, -36.8, 0.0, 15.0, category="alley_crates")
    placer.place("mku_vertical_neon_blade_sign_3m", +21.5, -31.2, 3.20, -76.0, category="alley_neon_sign")
    placer.place("mku_vertical_neon_blade_sign_3m", +30.5, -33.5, 3.30, +112.0, category="alley_neon_sign")
    placer.place("mkst_wall_alley_sconce_pair_2m", +22.5, -31.0, 2.45, 14.0, category="alley_sconce")
    placer.place("mkst_wall_alley_sconce_pair_2m", +29.5, -33.8, 2.45, 202.0, category="alley_sconce")
    placer.place("mkst_recessed_trench_drain_grate_4m", +22.0, -33.8, -0.21, 14.0, category="alley_drain")
    placer.place("mkst_recessed_trench_drain_grate_4m", +31.0, -30.8, -0.21, 22.0, category="alley_drain")

    # HERO ALLEY STAIR CASCADE climbing directly from the dog-leg bend (`Z = 0.0`) UP onto the `+6.5 m` Raised Skypathway (`X = +44, Y = -26`)!
    # 3 solid grounded stair flights + textured concrete/stone landings (ZERO floating steps!)
    add_textured_box(col_arch, "PW_AlleyStairL1", (+38.6, -28.0, 0.90), (3.4, 3.4, 1.80), mats["concrete_wall"], yaw_deg=22.0, uv_scale=0.25)
    add_textured_box(col_arch, "PW_AlleyStairL2", (+41.2, -26.8, 1.80), (3.6, 3.6, 3.60), mats["concrete_wall"], yaw_deg=22.0, uv_scale=0.25)
    add_textured_box(col_arch, "PW_AlleyStairL3", (+43.8, -25.6, 2.75), (4.2, 4.6, 5.50), mats["concrete_wall"], yaw_deg=0.0, uv_scale=0.25)
    placer.place("mkvm_narrow_alley_stair_flight_4m", +35.6, -29.2, 0.0, -68.0, category="alley_climb_stair_1")
    placer.place("mkvm_narrow_alley_stair_flight_4m", +38.8, -27.9, 1.80, -68.0, category="alley_climb_stair_2")
    placer.place("mkvm_narrow_alley_stair_flight_4m", +41.8, -26.6, 3.60, -68.0, scale=(1.0, 1.0, 1.15), category="alley_climb_stair_3")
    placer.place("mkvm_narrow_alley_stair_flight_4m", +44.0, -23.2, 5.10, 0.0, scale=(1.0, 0.85, 0.85), category="alley_climb_stair_4")
    # Overhead glass skybridge crowning the alley bend at `Z = +6.5 m`!
    placer.place("mkvm_enclosed_glass_skybridge_8m", +44.0, -26.5, 6.5 - 0.56, 90.0, scale=(1.35, 1.0, 1.0), category="alley_overhead_skybridge")

    # =====================================================================
    # SURROUNDING 260x260 m URBAN FABRIC & SKYLINE TOWERS (Full City Scale!)
    #   Zero gaps, zero empty void behind any camera!
    # =====================================================================
    perimeter_buildings = [
        # West & NW Civic Blocks
        ("cdi2_artdeco_residential_crescent_32m", -94.0, -32.0, 0.0, 1.0),
        ("cdi_stepped_terrace_apartments_32m",    -94.0, +32.0, 0.0, 1.0),
        ("cdi3_high_society_embassy_pavilion_32m",-32.0, +88.0, 0.0, 1.0),
        ("cdi2_cantilever_research_lab_32m",      -94.0, +94.0, 0.0, 1.0),
        ("cdi_diagrid_corporate_midrise_32m",     -94.0, -94.0, 0.0, 1.0),
        ("cdi3_hillside_terrace_townhomes_24m",   -32.0, -92.0, 180.0, 1.05),
        # East & SE Commercial / Market Blocks
        ("cdi2_interior_covered_market_bazaar_24m", +92.0, -32.0, -90.0, 1.0),
        ("cdi_cylindrical_atrium_tower_32m",        +94.0, +34.0, 0.0, 1.0),
        ("cdi2_cantilever_research_lab_32m",        +94.0, +94.0, 90.0, 1.0),
        ("cdi_stepped_terrace_apartments_32m",      +94.0, -94.0, 0.0, 1.0),
        ("cdi3_skybridge_arcade_galleria_28m",      +32.0, -92.0, 180.0, 1.0),
        ("cdi3_hillside_terrace_townhomes_24m",      0.0,  -92.0, 180.0, 1.05),
        # Outer Hero Skyline Towers framing every horizon (never blocking interior sightlines!)
        ("mc6_cornice_pilaster_tower_175m",       -78.0, +138.0, 0.0, 0.72),
        ("mc6_hooded_slate_slab_155m",            +14.0, +144.0, 0.0, 0.75),
        ("mc6_curved_louver_wing_92m",            +98.0, +136.0, -30.0, 0.85),
        ("mc6_hooded_slate_slab_155m",           +138.0, +42.0, 90.0, 0.72),
        ("mc6_cornice_pilaster_tower_175m",      +142.0, -48.0, 90.0, 0.68),
        ("mc6_curved_louver_wing_92m",           -138.0, +44.0, 0.0, 0.82),
        ("mc6_hooded_slate_slab_155m",           -140.0, -52.0, 0.0, 0.70),
    ]
    diagram_hide_objs: list[bpy.types.Object] = []
    for pid, bx, by, byaw, bsc in perimeter_buildings:
        obj = placer.place(pid, bx, by, 0.0, byaw, scale=bsc, category="district_building")
        # Hide the 2 closest SW foreground mega-towers ONLY during Shot 1 isometric cutaway so ZERO edges are cropped!
        if obj is not None and pid.startswith("mc6_") and bx < -100.0 and by < 0.0:
            diagram_hide_objs.append(obj)
        if obj is not None and pid == "cdi_diagrid_corporate_midrise_32m" and bx < -80.0 and by < -80.0:
            diagram_hide_objs.append(obj)

    # Rooftop sky-garden pergola & solar/HVAC clusters crowning flat mid-rise roofs
    placer.place("mkvm_rooftop_skygarden_pergola_6m", -32.0, -92.0, 18.4, 0.0, category="rooftop_garden")
    placer.place("mkst_rooftop_solar_fin_array_6m", +32.0, -92.0, 19.9, 0.0, category="rooftop_solar")
    placer.place("mkst_rooftop_hvac_air_handler_4m", +24.0, +86.5, 28.6, 0.0, category="rooftop_hvac")

    # Street-level promenade amenities along main avenues (ZERO road cars!)
    for px in (-48.0, -24.0, +24.0, +48.0):
        placer.place("mkst_tall_civic_streetlamp_7m", px, -11.5, 0.0, 0.0, category="avenue_lamp")
        placer.place("mkst_tree_grate_planter_bed_4m", px + 5.0, -11.8, 0.0, 15.0, category="avenue_planter")
    placer.place("mkst_solar_shade_pergola_6m", -54.0, -14.5, 0.0, 0.0, category="avenue_pergola")
    placer.place("mkst_street_food_synth_cart_3m", +26.0, -12.0, 0.0, 180.0, category="avenue_cart")

    # =====================================================================
    # PRACTICAL & ATMOSPHERIC LIGHTING
    # =====================================================================
    sun_obj = add_light(col_lights, "PW_Sun", "SUN", (-120.0, -110.0, 150.0), energy=4.6, color=(1.0, 0.92, 0.78), target=(0.0, 0.0, 0.0), angle_deg=1.4)
    # Shot 3 Sunken Subway & Hollow Underpass Tunnel glowing architectural lighting!
    add_light(col_lights, "PW_SubTunnel1", "POINT", (-14.0, -32.0, -2.5), energy=42000, color=(0.76, 0.94, 1.0), size=1.6)
    add_light(col_lights, "PW_SubTunnel2", "POINT", (-4.0, -32.0, -2.5), energy=45000, color=(1.0, 0.90, 0.72), size=1.6)
    add_light(col_lights, "PW_SubTunnel3", "POINT", (+6.0, -32.0, -2.5), energy=42000, color=(0.70, 0.94, 1.0), size=1.6)
    add_light(col_lights, "PW_SubPitWarm", "POINT", (-28.0, -32.0, -2.5), energy=32000, color=(1.0, 0.88, 0.68), size=2.0)
    # Shot 6 Hub Level -1 Subway Trench & Hollow Tunnel glowing practicals
    add_light(col_lights, "PW_HubSubL1", "POINT", (0.0, -15.5, -2.6), energy=42000, color=(0.72, 0.94, 1.0), size=1.8)
    add_light(col_lights, "PW_HubSubL2", "POINT", (0.0, -4.0, -2.4), energy=42000, color=(1.0, 0.88, 0.68), size=1.8)
    add_light(col_lights, "PW_HubSubL3", "POINT", (0.0, +4.0, -2.4), energy=38000, color=(0.70, 0.94, 1.0), size=1.8)
    add_light(col_lights, "PW_HubTramL", "POINT", (-2.0, -2.0, 4.8), energy=26000, color=(1.0, 0.90, 0.72), size=2.0)
    add_light(col_lights, "PW_HubSkyL", "POINT", (0.0, +5.2, 9.2), energy=26000, color=(0.82, 0.95, 1.0), size=2.0)
    # Shot 4 Gritty Maintenance Catwalk & Pipe-Alley practical lights (warm sodium amber + cyan service glow!)
    add_light(col_lights, "PW_MaintL1", "POINT", (+22.0, +66.4, 5.6), energy=18000, color=(1.0, 0.64, 0.28), size=1.2)
    add_light(col_lights, "PW_MaintL2", "POINT", (+34.0, +66.4, 5.6), energy=18000, color=(0.38, 0.90, 1.0), size=1.2)
    add_light(col_lights, "PW_MaintL3", "POINT", (+46.0, +66.0, 5.4), energy=20000, color=(1.0, 0.68, 0.30), size=1.4)
    add_light(col_lights, "PW_MaintFar", "POINT", (+58.0, +66.0, 4.8), energy=24000, color=(0.50, 0.88, 1.0), size=1.6)
    add_light(col_lights, "PW_MaintGrd", "POINT", (+32.0, +64.5, 2.2), energy=14000, color=(1.0, 0.56, 0.22), size=1.4)
    # Shot 5 Dog-Leg Back-Alley warm lantern & neon practical lights!
    add_light(col_lights, "PW_AlleyL1", "POINT", (+19.5, -34.2, 3.2), energy=16000, color=(1.0, 0.66, 0.28), size=1.2)
    add_light(col_lights, "PW_AlleyL2", "POINT", (+27.5, -32.0, 3.4), energy=18000, color=(1.0, 0.34, 0.56), size=1.2)
    add_light(col_lights, "PW_AlleyL3", "POINT", (+36.5, -28.6, 4.2), energy=22000, color=(0.35, 0.92, 1.0), size=1.5)

    # Color-coded 3D Pathway Weave Ribbons (visible ONLY in Shot 1!)
    ribbon_obj = build_pathway_ribbon_overlay(col_ribbons, graph)

    # Audit every placed instance for strict ZERO road cars / ZERO maritime compliance!
    violations = audit_placements_compliance(placer.placed_records, graph.profile)
    if violations:
        raise RuntimeError(f"Showcase compliance failed! Forbidden assets detected: {violations}")

    return {
        "sun_obj": sun_obj,
        "ground_deck_objs": ground_deck_objs,
        "diagram_hide_objs": diagram_hide_objs,
        "ribbon_obj": ribbon_obj,
        "placed_count": len(placer.placed_records),
        "violations": violations,
    }


# ===========================================================================
# 5. Legend Overlay & 3x2 Contact Sheet Compositors
# ===========================================================================

def annotate_weave_diagram(rgb: np.ndarray, report: dict[str, Any]) -> np.ndarray:
    """Adds a crisp, translucent architectural HUD title + 6-layer color legend + live metrics bar to Shot 1."""
    out = rgb.copy()
    h, w, _ = out.shape
    # Top title banner
    draw_rect(out, 0, 0, w, 46, (10, 14, 22), alpha=0.84)
    draw_text(out, "SPACEGAME 3D MULTI-LEVEL CITY PATHWAYS & WEAVING ENGINE - 260X260M PROOF DISTRICT", 18, 15, scale=2, col=(240, 248, 255))

    # Bottom crisp 2-row color legend + quantitative metrics footer
    bar_h = 84
    draw_rect(out, 0, h - bar_h, w, h, (10, 14, 22), alpha=0.88)
    legend_items = [
        ((14, 235, 255), "CYAN: CONTINUOUS RAISED SKYPATHWAYS (+6.5M)"),
        ((38, 114, 255), "BLUE: SUBWAY & SUNKEN UNDERPASSES (-6.0M)"),
        ((255, 184, 28), "AMBER: DOG-LEG BACK-ALLEYS & ARCADES (0M)"),
        ((255, 84, 14),  "ORANGE: MAINTENANCE CATWALKS & PIPE ALLEYS (+3.8M)"),
        ((196, 64, 255), "VIOLET: ELEVATED SKYTRANSIT MAGLEV (+12.0M)"),
        ((38, 245, 92),  "GREEN: STAIRS, ESCALATORS & GLASS LIFTS"),
    ]
    for idx, (col, label) in enumerate(legend_items):
        col_i = idx % 3
        row_i = idx // 3
        lx = 18 + col_i * 422
        ly = h - bar_h + 12 + row_i * 24
        draw_rect(out, lx, ly + 1, lx + 16, ly + 13, col, alpha=1.0)
        draw_text(out, label, lx + 24, ly + 2, scale=1, col=(235, 242, 248))

    metrics_str = (
        f"3D CONNECTED: {report['giant_component_pct']:.1f}%  |  "
        f"MULTI-LAYER ROUTE DIVERSITY: {report['multi_layer_route_diversity_pct']:.1f}%  |  "
        f"SKYPATH LOOPS: {report['skypath_loop_count']} (AVG {report['avg_skypath_chain_length_m']:.0f}M)  |  "
        f"DEAD ENDS: {report['dead_end_ratio']*100:.1f}%  |  "
        f"VERT LINKS: {report['vertical_transitions_count']}  |  "
        f"0 ROAD CARS / 0 MARITIME"
    )
    draw_text(out, metrics_str, 18, h - 18, scale=1, col=(142, 224, 248))
    return out


def build_contact_sheet_6up(
    shot_paths: list[tuple[str, str]],
    out_jpg: str,
) -> tuple[int, int]:
    """Combines all 6 shots into a crisp 1380x860 (`<= 1400x1200`, `< 480 KB` JPEG) 3x2 contact sheet."""
    sheet_w, sheet_h = 1380, 860
    canvas = np.full((sheet_h, sheet_w, 3), (14, 18, 25), dtype=np.uint8)
    draw_rect(canvas, 0, 0, sheet_w, 44, (10, 14, 22), alpha=1.0)
    draw_text(canvas, "SPACEGAME PROCEDURAL 3D MULTI-LEVEL PATHWAYS ENGINE V1 - 6-VIEW ARCHITECTURAL PROOF", 22, 14, scale=2, col=(238, 246, 255))

    pad = 12
    top_y = 54
    tile_w = (sheet_w - pad * 4) // 3  # 444 px
    tile_h = (sheet_h - top_y - pad * 3) // 2  # 385 px
    cap_h = 28
    img_h = tile_h - cap_h

    for idx, (path, caption) in enumerate(shot_paths[:6]):
        c = idx % 3
        r = idx // 3
        x0 = pad + c * (tile_w + pad)
        y0 = top_y + r * (tile_h + pad)
        raw = read_image_u8(path)
        thumb = resize_rgb_bilinear(raw, tile_w, img_h)
        canvas[y0 : y0 + img_h, x0 : x0 + tile_w] = thumb
        draw_rect(canvas, x0, y0 + img_h, x0 + tile_w, y0 + tile_h, (22, 28, 38), alpha=1.0)
        draw_text(canvas, caption, x0 + 8, y0 + img_h + 9, scale=1, col=(232, 242, 252))

    return save_rgb_jpeg_under_limit(out_jpg, canvas, max_bytes=465_000)


# ===========================================================================
# 6. Main Render Driver
# ===========================================================================

def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="SpaceGame 3D Pathway Engine Showcase Demo Renderer")
    parser.add_argument("--out-dir", type=str, default=OUT_DIR)
    parser.add_argument("--samples", type=int, default=56)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    args = parser.parse_args(argv)

    os.makedirs(args.out_dir, exist_ok=True)
    t_start = time.time()

    # 1. Run our live `pathway_graph_engine.py` on the 260x260 m 4x4 Metropolis Proof District!
    blocks, avenues, transit_lines = build_grid_city_inputs(
        nx=4, ny=4, block_size_m=48.0, avenue_width_m=16.0,
        origin=(0.0, 0.0), district="vertical_proof_core",
        profile="metropolis_4layer", plaza_coords=((1, 1), (2, 1)),
    )
    graph = generate_city_pathway_graph(
        blocks, avenues, transit_lines,
        terrain_fn=lambda _x, _y: 0.0,
        profile="metropolis_4layer",
        seed=202612,
    )
    emitted = emit_pathway_placements(graph)
    report = analyze_pathway_graph(graph, check_placements=emitted["placements"])
    report_dict = report.to_dict()

    # Persist live graph + quantitative analysis JSONs alongside renders
    with open(os.path.join(args.out_dir, "pathway_engine_v1_graph.json"), "w", encoding="utf-8") as fh:
        json.dump(graph.to_dict(), fh, indent=2)
    with open(os.path.join(args.out_dir, "pathway_engine_v1_report.json"), "w", encoding="utf-8") as fh:
        json.dump({
            "report": report_dict,
            "placements_summary": {
                "placement_count": emitted["placement_count"],
                "unique_parts": emitted["unique_parts"],
                "kits_referenced": emitted["kits_referenced"],
                "forbidden_asset_violations": emitted["forbidden_asset_violations"],
            },
        }, fh, indent=2)

    # 2. Clear default Blender scene & build all live scanned-PBR modular meshes once!
    scene = bpy.context.scene
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    cache, mats = build_showcase_kit_caches()
    built = build_showcase_district(scene, graph, cache, mats)
    configure_cycles(scene, width=args.width, height=args.height, samples=args.samples, exposure=0.08)

    shot_specs = [
        {
            "file": "pw_v1_1_3d_pathway_weave_diagram.jpg",
            "caption": "1. 3D PATHWAY WEAVE CUTAWAY (5 LAYERS + VERTICAL LINKS)",
            "eye": (-176.0, -182.0, 178.0),
            "target": (2.0, 4.0, 2.0),
            "lens": 33.0,
            "mode": "diagram",
            "exposure": 0.02,
            "show_ribbons": True,
            "cutaway_ground": True,
            "annotate_diagram": True,
        },
        {
            "file": "pw_v1_2_raised_skypathway_promenade.jpg",
            "caption": "2. CONTINUOUS RAISED SKYPATHWAY PROMENADE (+6.5M)",
            "eye": (-35.0, -9.2, 8.65),
            "target": (-2.0, +1.5, 5.2),
            "lens": 21.0,
            "mode": "daylight",
            "exposure": 0.24,
            "show_ribbons": False,
            "cutaway_ground": False,
            "annotate_diagram": False,
        },
        {
            "file": "pw_v1_3_subway_descent_and_underpass.jpg",
            "caption": "3. SUBWAY DESCENT (0M -> -6M) & SUNKEN UNDERPASS",
            "eye": (-45.0, -37.2, 1.90),
            "target": (-10.0, -32.0, -4.2),
            "lens": 20.0,
            "mode": "daylight",
            "exposure": 0.24,
            "show_ribbons": False,
            "cutaway_ground": False,
            "annotate_diagram": False,
        },
        {
            "file": "pw_v1_4_maintenance_catwalk_and_pipe_alley.jpg",
            "caption": "4. MAINTENANCE STEEL CATWALK & PIPE ALLEY (+3.8M)",
            "eye": (+16.2, +68.0, 5.45),
            "target": (+48.0, +65.4, 3.8),
            "lens": 24.0,
            "mode": "moody_industrial",
            "exposure": 0.24,
            "show_ribbons": False,
            "cutaway_ground": False,
            "annotate_diagram": False,
        },
        {
            "file": "pw_v1_5_winding_alley_arcade_shortcut.jpg",
            "caption": "5. DOG-LEG BACK-ALLEY & STAIR CLIMB TO SKYPATH",
            "eye": (+14.6, -35.6, 1.75),
            "target": (+38.0, -28.0, 3.8),
            "lens": 23.0,
            "mode": "daylight",
            "exposure": 0.16,
            "show_ribbons": False,
            "cutaway_ground": False,
            "annotate_diagram": False,
        },
        {
            "file": "pw_v1_6_four_level_transit_interchange.jpg",
            "caption": "6. 4-LEVEL TRANSIT INTERCHANGE (-6 / 0 / +6.5 / +12M)",
            "eye": (-8.5, -34.5, 5.4),
            "target": (+1.5, +3.0, 4.8),
            "lens": 19.5,
            "mode": "daylight",
            "exposure": 0.24,
            "show_ribbons": False,
            "cutaway_ground": False,
            "annotate_diagram": False,
        },
    ]

    rendered_paths: list[tuple[str, str]] = []
    with tempfile.TemporaryDirectory() as tmpdir:
        for spec in shot_specs:
            t_shot = time.time()
            # Toggle ribbons, cutaway deck & foreground diagram blockers cleanly in-place!
            built["ribbon_obj"].hide_render = not spec["show_ribbons"]
            built["ribbon_obj"].hide_viewport = not spec["show_ribbons"]
            for hobj in built["diagram_hide_objs"]:
                hobj.hide_render = bool(spec["show_ribbons"])
                hobj.hide_viewport = bool(spec["show_ribbons"])
            deck_mat = mats["cutaway_deck"] if spec["cutaway_ground"] else mats["paving_light"]
            for dobj in built["ground_deck_objs"]:
                if dobj.data.materials:
                    dobj.data.materials[0] = deck_mat
            built["sun_obj"].data.energy = 1.8 if spec["mode"] == "diagram" else (2.6 if spec["mode"] == "moody_industrial" else 5.2)

            set_world_sky(scene, mode=spec["mode"])
            scene.view_settings.exposure = float(spec["exposure"])
            set_camera(scene, spec["eye"], spec["target"], lens=spec["lens"])

            tmp_png = os.path.join(tmpdir, spec["file"].replace(".jpg", ".png"))
            scene.render.filepath = tmp_png
            bpy.ops.render.render(write_still=True)

            rgb = read_image_u8(tmp_png)
            if spec["annotate_diagram"]:
                rgb = annotate_weave_diagram(rgb, report_dict)
            out_jpg = os.path.join(args.out_dir, spec["file"])
            q, sz = save_rgb_jpeg_under_limit(out_jpg, rgb, max_bytes=465_000)
            rendered_paths.append((out_jpg, spec["caption"]))
            print(
                f"[pathway_showcase] Rendered {spec['file']} ({args.width}x{args.height}, q={q}, {sz/1024.0:.1f} KB) "
                f"in {time.time() - t_shot:.1f}s",
                flush=True,
            )

    # 3. Build 3x2 Contact Sheet (`pw_v1_sheet_6up.jpg`, <= 1400x1200, < 480 KB JPEG)
    sheet_path = os.path.join(args.out_dir, "pw_v1_sheet_6up.jpg")
    sq, ssz = build_contact_sheet_6up(rendered_paths, sheet_path)
    print(
        f"[pathway_showcase] Built pw_v1_sheet_6up.jpg (1380x860, q={sq}, {ssz/1024.0:.1f} KB) | "
        f"Total time: {time.time() - t_start:.1f}s | Placed={built['placed_count']} | Violations={built['violations']}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
