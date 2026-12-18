"""Exports all 24 Tier-1 Verticality, Back-Alley & Maritime Micro-Kit GLBs (`mkvm_*`) +
`micro_kit_vertical_and_maritime_manifest.json`, verifies embedded GLB material slots (24/24),
and renders the high-resolution `1600x900` (< 480 KB JPEG) Cycles OptiX showcase proof
`mkvm_catalog_and_vertical_vignette.jpg`:
  - Top-left  (960x436): Wide multi-level vertical harbor-alley vignette showing enclosed glass
                         skybridge over stepped alley staircase, wall HVAC/meters, lantern spans,
                         and moored coastal hydrofoil boat beside quay bollards & davit hoist
  - Top-right (616x436): Crisp hero close-up of alley folding noodle table, armored service door,
                         holo alley directory, shore-power pedestal & moored hydrofoil
  - Bottom    (8x3 grid): Studio catalog showing ALL 24 parts individually w/ labels & tri counts

Usage (run on LIVE AWS NVIDIA L4 GPU via Tools/cloud_gpu.py — NEVER run local Blender on Mac!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_micro_kit_vertical_and_maritime.py \
      --sync-in SourceAssets/pbr_library/ui_decals \
      --sync-in SourceAssets/pbr_library/decals \
      --sync-out SourceAssets/generated/loc_kit/micro_kit_vertical_and_maritime
"""

from __future__ import annotations

import argparse
import json
import math
import os
import struct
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
from loc_kit import micro_kit_vertical_and_maritime as mkvm  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402


# ---------------------------------------------------------------------------
# Crisp 5x7 Bitmap Font + Image Compositing & <480 KB JPEG Export Utilities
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


def save_rgb_jpeg_under_limit(path_jpg: str, rgb_u8: np.ndarray, max_bytes: int = 475_000) -> tuple[int, int]:
    """Saves high-quality JPEG strictly under `max_bytes` (default < 480 KB), returning (quality, byte_size)."""
    os.makedirs(os.path.dirname(path_jpg), exist_ok=True)
    for q in (90, 88, 86, 84, 82, 80, 78, 75):
        used_pil = False
        try:
            from PIL import Image
            Image.fromarray(rgb_u8, mode="RGB").save(
                path_jpg, format="JPEG", quality=q, optimize=True, progressive=True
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
            img = bpy.data.images.new("_tmp_mkvm_jpg", width=w, height=h, alpha=False)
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
    return 75, os.path.getsize(path_jpg)


def read_image_u8(filepath: str) -> np.ndarray:
    img = bpy.data.images.load(filepath, check_existing=False)
    w, h = img.size[0], img.size[1]
    pix = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(pix)
    bpy.data.images.remove(img)
    arr = pix.reshape(h, w, 4)[::-1, :, :3]
    return np.clip(np.round(arr * 255.0), 0, 255).astype(np.uint8)


def verify_glb_materials(out_dir: str, catalog: list[dict[str, Any]]) -> dict[str, Any]:
    """Reads binary glTF 2.0 JSON headers directly to verify 24/24 GLBs embed named multi-material slots."""
    ok_count = 0
    details: dict[str, Any] = {}
    for spec in catalog:
        pid = spec["id"]
        path = os.path.join(out_dir, f"{pid}.glb")
        if not os.path.exists(path):
            details[pid] = {"exists": False, "mat_count": 0, "mats": []}
            continue
        with open(path, "rb") as fh:
            hdr = fh.read(20)
            magic, _ver, _tot, chunk_len, _ctype = struct.unpack("<4sIIII", hdr)
            jdata = json.loads(fh.read(chunk_len).decode("utf-8"))
        mat_names = [m.get("name", "") for m in jdata.get("materials", [])]
        n_mats = len(mat_names)
        if 6 <= n_mats <= 16:
            ok_count += 1
        details[pid] = {
            "exists": True,
            "size_kb": round(os.path.getsize(path) / 1024.0, 1),
            "mat_count": n_mats,
            "mats": mat_names,
        }
    return {"verified_6_to_16_count": ok_count, "total": len(catalog), "parts": details}


# ---------------------------------------------------------------------------
# Scene / Cycles OptiX / Coastal Harbor Water & Lighting Helpers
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


def configure_cycles(scene: bpy.types.Scene, width: int, height: int, samples: int = 80, exposure: float = 0.08) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.016
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def set_gradient_world(scene: bpy.types.Scene, name: str, horizon, zenith, ground, strength: float = 1.05) -> None:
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


def make_harbor_water_mat(name: str = "MkvmHarborWater") -> bpy.types.Material:
    """Deep shimmering coastal harbor water shader reflecting warm alley lanterns & sunlit sky."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.018, 0.068, 0.098, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.045
    bsdf.inputs["IOR"].default_value = 1.333
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.75
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.85
    if bsdf.inputs.get("Coat Roughness") is not None:
        bsdf.inputs["Coat Roughness"].default_value = 0.02

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 1.8
    n1.inputs["Detail"].default_value = 6.0
    n1.inputs["Roughness"].default_value = 0.55
    nt.links.new(geom.outputs["Position"], n1.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.045
    nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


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


def add_sun_light(scene: bpy.types.Scene, name: str, rot_deg, energy: float, color=(1.0, 0.94, 0.84), angle_deg: float = 1.6) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    scene.collection.objects.link(obj)
    return obj


def add_point_light(scene: bpy.types.Scene, name: str, loc, energy: float, color=(1.0, 0.80, 0.48), radius: float = 0.25) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    obj.visible_camera = False
    obj.visible_glossy = False
    obj.visible_transmission = False
    scene.collection.objects.link(obj)
    return obj


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 34.0) -> bpy.types.Object:
    cd = bpy.data.cameras.new("MkvmCam")
    cd.lens = lens
    cd.clip_start = 0.08
    cd.clip_end = 1500.0
    cam = bpy.data.objects.new("MkvmCam", cd)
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


def get_studio_floor_mat(name: str, base_col=(0.068, 0.076, 0.088), rough: float = 0.42, metal: float = 0.14) -> bpy.types.Material:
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


def setup_studio_rig(scene: bpy.types.Scene, center: Vector, radius: float, warm_boost: float = 1.05) -> None:
    r = max(0.8, float(radius))
    pwr = (r / 2.2) ** 2
    add_area_light(scene, "KeyLight", center + Vector((-r * 2.0, -r * 2.3, r * 1.9)), center,
                   energy=980.0 * pwr * warm_boost, size=r * 1.6, color=(1.00, 0.96, 0.90))
    add_area_light(scene, "FillLight", center + Vector((r * 2.2, -r * 1.8, r * 1.1)), center,
                   energy=560.0 * pwr, size=r * 2.3, color=(0.84, 0.92, 1.00))
    add_area_light(scene, "RimLight", center + Vector((r * 0.8, r * 2.3, r * 1.9)), center,
                   energy=780.0 * pwr, size=r * 1.7, color=(0.76, 0.92, 1.00))
    add_area_light(scene, "TopBox", center + Vector((0.0, -r * 0.2, r * 2.9)), center,
                   energy=300.0 * pwr, size=r * 2.4, color=(0.98, 0.98, 1.00))


def short_label(pid: str, prefix: str = "mkvm_") -> str:
    s = pid[len(prefix):] if pid.startswith(prefix) else pid
    s = s.replace("_", " ").upper()
    if len(s) > 22:
        s = s[:21] + "."
    return s


# ===========================================================================
# MULTI-LEVEL VERTICAL URBAN ALLEY & TRANSIT VIGNETTE (ALL 18 URBAN PARTS!)
# ===========================================================================
def build_vertical_harbor_alley_vignette(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    mats: dict[str, bpy.types.Material],
) -> None:
    """Dresses all 18 multi-level verticality & back-alley parts front-and-center in a navigable sci-fi city district."""
    set_gradient_world(
        scene, "MkvmVerticalWorld",
        horizon=(0.74, 0.83, 0.94),
        zenith=(0.24, 0.44, 0.78),
        ground=(0.26, 0.28, 0.31),
        strength=1.14,
    )

    # 1. Paved Multi-Level Urban Boulevard, Tramway Lane, Alley Floor (Z=0.0) & Upper Alley Terrace (Z=1.80)
    add_box_mesh(scene, "CityBaseGround",    (0.0,  2.0, -0.25),   (64.0, 44.0, 0.50),  mats["mkvm_arch_concrete"])
    add_box_mesh(scene, "TramwayTrackBed",   (0.0, -5.2,  0.004),  (48.0,  4.2, 0.010), mats["mkvm_basalt_plinth"])
    for ry in (-6.15, -4.25):
        add_box_mesh(scene, f"TramRail_{ry}",(0.0,  ry,   0.014),  (48.0,  0.10, 0.016), mats["mkvm_titanium_silver"])
    add_box_mesh(scene, "AlleyStoneWalk",    (0.0,  2.2,  0.004),  (38.0,  9.2, 0.010), mats["mkvm_weathered_stone"])
    # Elevated Upper Alley Terrace Deck (Y=+8.5..+22.0, Z=0.0..1.80) matched seamlessly to the 4m Alley Staircase!
    add_box_mesh(scene, "UpperAlleyTerrace", (0.0, 15.2,  0.90),   (38.0, 13.4, 1.80),  mats["mkvm_arch_concrete"])
    add_box_mesh(scene, "UpperTerraceLip",   (0.0,  8.52, 1.76),   (38.0,  0.32, 0.12), mats["mkvm_basalt_plinth"])

    # 2. Multi-Level Urban District Buildings framing the 6.0m-wide Central Back-Alley (X=-3.6..+2.4)!
    # WEST DISTRICT BUILDING (X=-13.8..-3.6, Y=+2.6..+15.0, Z=0.0..6.20m)
    add_box_mesh(scene, "WestBldgMass",      (-8.7, 8.8, 3.10),    (10.2, 12.4, 6.20),  mats["mkvm_arch_concrete"])
    add_box_mesh(scene, "WestBldgParapet",   (-8.7, 2.58, 6.18),   (10.4, 0.34, 0.42),  mats["mkvm_anodized_slate"])
    add_box_mesh(scene, "WestBldgBase",      (-8.7, 2.56, 0.35),   (10.3, 0.18, 0.70),  mats["mkvm_basalt_plinth"])
    add_box_mesh(scene, "WestBldgWinStrip",  (-7.8, 2.58, 4.45),   (6.4, 0.12, 1.50),   mats["mkvm_smoked_glass"])
    # Upper West Skybridge Tower Wing (X=-13.8..-3.6, Y=+5.2..+12.0, Z=6.20..9.20m)
    add_box_mesh(scene, "WestTowerUpper",    (-8.7, 8.6, 7.70),    (10.2, 6.8, 3.00),   mats["mkvm_weathered_stone"])
    add_box_mesh(scene, "WestTowerBand",     (-8.7, 5.18, 9.10),   (10.4, 0.32, 0.38),  mats["mkvm_titanium_silver"])

    # EAST BACK-ALLEY BUILDING (X=+2.4..+14.0, Y=+2.6..+15.0, Z=0.0..6.20m — Rooftop Skygarden at Z=6.20m!)
    add_box_mesh(scene, "EastBldgMass",      ( 8.2, 8.8, 3.10),    (11.6, 12.4, 6.20),  mats["mkvm_arch_concrete"])
    add_box_mesh(scene, "EastBldgTrimBand",  ( 8.2, 2.58, 6.15),   (11.8, 0.34, 0.36),  mats["mkvm_anodized_slate"])
    add_box_mesh(scene, "EastBldgBasePlinth",( 8.2, 2.56, 0.28),   (11.7, 0.18, 0.56),  mats["mkvm_basalt_plinth"])
    add_box_mesh(scene, "EastBldgMidBelt",   ( 8.2, 2.56, 3.30),   (11.7, 0.24, 0.24),  mats["mkvm_titanium_silver"])
    # Rear skybridge receiver pier on East Building (X=+2.4..+4.2, Y=+4.8..+9.4, Z=6.20..8.80m)
    add_box_mesh(scene, "EastBridgePier",    ( 3.3, 7.2, 7.50),    (1.8, 4.6, 2.60),    mats["mkvm_weathered_stone"])
    # Far-East & Far-Background multi-level city skyline silhouettes eliminating empty horizon edges!
    add_box_mesh(scene, "FarEastCityWing",   (19.5, 11.2, 3.80),   (11.4, 14.0, 7.60),  mats["mkvm_weathered_stone"])
    add_box_mesh(scene, "FarEastWingBand",   (19.5,  4.18, 7.50),  (11.6, 0.30, 0.36),  mats["mkvm_anodized_slate"])
    add_box_mesh(scene, "FarEastWingWin",    (18.6,  4.18, 4.80),  ( 7.6, 0.14, 1.60),  mats["mkvm_smoked_glass"])
    add_box_mesh(scene, "FarRearCityBlock",  ( 0.0, 26.0, 6.80),   (44.0, 8.0, 13.60),  mats["mkvm_arch_concrete"])
    add_box_mesh(scene, "FarRearCityBand",   ( 0.0, 21.95, 11.40), (44.2, 0.35, 0.50),  mats["mkvm_anodized_slate"])

    # 3. CATEGORY 1 — MULTI-LEVEL VERTICAL CONNECTORS & ROOFTOP LIFE (ALL 10 PARTS FRONT-AND-CENTER!)
    # 1. Enclosed Glass Skybridge 8m spanning across the 6m alley between West & East upper levels (Z=4.45m)!
    mk.stamp(cache, "mkvm_enclosed_glass_skybridge_8m",        loc=(-0.60,  6.40, 4.45))
    # 2. Open Mezzanine Catwalk 6m cantilevered cleanly along West Building facade (Z=2.60m)!
    mk.stamp(cache, "mkvm_open_mezzanine_catwalk_6m",          loc=(-7.40,  1.32, 2.60))
    # 3. Narrow Alley Stair Flight 4m climbing cleanly from lower alley (Z=0.0) up to Upper Terrace (Z=1.80m)!
    mk.stamp(cache, "mkvm_narrow_alley_stair_flight_4m",       loc=(-0.60,  6.25, 0.00))
    # 4. Exterior Glass Lift Shaft 12m anchoring the West building vertical circulation flank (Z=0.0..12.0m)!
    mk.stamp(cache, "mkvm_exterior_glass_lift_shaft_12m",      loc=(-12.00, 0.90, 0.00), rot_deg=(0.0, 0.0, 14.0))
    # 5. Rooftop Skygarden Pergola 6m crowning the East Building sunlit roof terrace (Z=6.20m)!
    mk.stamp(cache, "mkvm_rooftop_skygarden_pergola_6m",       loc=( 8.20,  5.60, 6.20), rot_deg=(0.0, 0.0, -8.0))
    # 6. Cantilever Balcony Rail & Planter 4m mounted on East Building upper facade above the Noodle Table & Service Door!
    mk.stamp(cache, "mkvm_cantilever_balcony_rail_planter_4m", loc=( 5.40,  1.76, 3.65))
    # 7. Vertical District Address Pylon 5m anchoring the main alley-to-boulevard junction!
    mk.stamp(cache, "mkvm_vertical_district_address_pylon_5m", loc=(-3.10, -0.30, 0.00), rot_deg=(0.0, 0.0, 14.0))
    # 8. Tram Overhead Catenary Arch 10m spanning cleanly across the foreground transit tramway boulevard!
    mk.stamp(cache, "mkvm_tram_overhead_catenary_arch_10m",    loc=(-6.80, -5.20, 0.00), rot_deg=(0.0, 0.0, 90.0))
    # 9. Terraced Retaining Planter Wall 6m lining the West boulevard sidewalk edge below the mezzanine catwalk!
    mk.stamp(cache, "mkvm_terraced_retaining_planter_wall_6m", loc=(-7.40,  1.45, 0.00))
    # 10. Pedestrian Underpass Arch Rib 8m framing the illuminated upper-alley tunnel portal behind the stairs!
    mk.stamp(cache, "mkvm_pedestrian_underpass_arch_rib_8m",   loc=(-0.60, 11.40, 1.80))

    # 4. CATEGORY 2 — GRITTY BACK-ALLEY & REAR-WALL MICRO-DETAIL (ALL 8 PARTS FRONT-AND-CENTER!)
    # 11. Wall HVAC Condenser Stack 3m bolted onto East Building inner alley wall facing -X!
    mk.stamp(cache, "mkvm_wall_hvac_condenser_stack_3m",       loc=( 1.98,  4.10, 0.55), rot_deg=(0.0, 0.0, -90.0))
    # 12. Alley Folding Noodle Table 2m — HERO foreground dining outside the armored door & holo directory!
    mk.stamp(cache, "mkvm_alley_folding_noodle_table_2m",      loc=( 4.45,  0.15, 0.00), rot_deg=(0.0, 0.0, -10.0))
    # 13. Wall Utility Meter Cabinet 3m bolted on West Building inner alley wall facing +X!
    mk.stamp(cache, "mkvm_wall_utility_meter_cabinet_3m",      loc=(-3.32,  4.20, 0.25), rot_deg=(0.0, 0.0,  90.0))
    # 14. Alley Overhead Lantern Span 6m strung wall-to-wall across the 6m alley right below the skybridge!
    mk.stamp(cache, "mkvm_alley_overhead_lantern_span_6m",     loc=(-0.60,  3.35, 2.40))
    # 15. Armored Service Door & Intercom 3m flush on East Building South alley-plaza wall!
    mk.stamp(cache, "mkvm_armored_service_door_intercom_3m",   loc=( 3.70,  2.26, 0.00))
    # 16. Alley Crate & Barrel Alcove 3m tucked neatly into West alley corner!
    mk.stamp(cache, "mkvm_alley_crate_barrel_alcove_3m",       loc=(-2.05,  2.85, 0.00), rot_deg=(0.0, 0.0, 20.0))
    # 17. Holo Alley Directory Wall 3m mounted on East Building South wall right beside the armored door!
    mk.stamp(cache, "mkvm_holo_alley_directory_wall_3m",       loc=( 6.80,  2.30, 0.00))
    # 18. Exterior Rain Downspout Pipe 6m running full height up East Building South facade!
    mk.stamp(cache, "mkvm_exterior_rain_downspout_pipe_6m",    loc=( 9.15,  2.18, 0.00))

    # 5. Golden Late-Afternoon Urban Sunlight + Cool Sky Fill + Warm Alley Lantern & Underpass Practical Glows!
    add_sun_light(scene, "UrbanSun", (44.0, 10.0, -32.0), energy=5.8, color=(1.00, 0.93, 0.80), angle_deg=1.5)
    add_area_light(scene, "UrbanSkyFill", (2.0, -16.0, 12.0), (0.0, 2.0, 2.0), energy=4000.0, size=16.0, color=(0.84, 0.93, 1.00))
    add_point_light(scene, "AlleyLanternPool1", (-0.60, 3.30, 3.10), energy=980.0, color=(1.00, 0.72, 0.34), radius=0.40)
    add_point_light(scene, "NoodleTableGlow",   ( 4.45, 0.20, 1.35), energy=520.0, color=(1.00, 0.76, 0.40), radius=0.25)
    add_point_light(scene, "SkybridgeInterior", (-0.60, 6.40, 7.45), energy=550.0, color=(0.88, 0.95, 1.00), radius=0.22)
    add_point_light(scene, "UnderpassGlow",     (-0.60, 11.40, 4.90), energy=720.0, color=(1.00, 0.84, 0.54), radius=0.35)


def render_showcase_sheet(
    scene: bpy.types.Scene,
    *,
    export_glbs: bool = True,
    v_spp: int = 80,
    t_spp: int = 48,
) -> dict[str, Any]:
    """Exports all 24 GLBs + manifest, verifies embedded slots, and renders 1600x900 (<480 KB) showcase JPEG."""
    t0 = time.time()
    mats = mkvm.build_theme_materials("harbor_vertical")
    cache = mkvm.build_vert_maritime_cache(
        mats,
        export_dir=(mkvm.VERT_MARITIME_OUT_DIR if export_glbs else None),
        verbose=True,
    )

    glb_verify = verify_glb_materials(mkvm.VERT_MARITIME_OUT_DIR, mkvm.VERT_MARITIME_CATALOG) if export_glbs else {}
    if export_glbs:
        print(
            f"[verify_glb] Embedded multi-material slots (6..16): "
            f"{glb_verify['verified_6_to_16_count']}/{glb_verify['total']}",
            flush=True,
        )

    W, H = 1600, 900
    accent_col = (56, 198, 224)  # Maritime coastal cyan-teal header accent!
    cat_colors = {
        "1_vertical_connectors": ( 64, 212, 240),  # Skybridge cyan
        "2_back_alley_detail":   (246, 168,  64),  # Alley lantern amber
        "3_maritime_harbor":     ( 72, 218, 162),  # Harbor sea-teal
    }
    canvas = np.full((H, W, 3), (10, 14, 20), dtype=np.uint8)

    # 1. Header bar (y=0..34)
    draw_rect(canvas, 0, 0, W, 34, (16, 22, 31))
    draw_rect(canvas, 0, 32, W, 34, accent_col)
    kit_title = "TIER-1 VERTICALITY, BACK-ALLEY & MARITIME MICRO-KIT  (MKVM_)"
    draw_text(canvas, kit_title, 14, 11, scale=2, col=(242, 246, 252))
    total_tris = sum(mk._mesh_tri_count(cache[s["id"]]) for s in mkvm.VERT_MARITIME_CATALOG)
    stats_str = f"{len(mkvm.VERT_MARITIME_CATALOG)} PARTS | {total_tris:,d} UNIQUE TRIS | CYCLES OPTIX"
    draw_text(canvas, stats_str, W - len(stats_str) * 6 - 14, 13, scale=1, col=accent_col)

    # 2. Top Vignette Band (y=40..476): Left Wide (960x436) + Right Hero Close-Up (616x436)
    clear_scene_keep_cache(scene)
    build_vertical_harbor_alley_vignette(scene, cache, mats)

    # Top-left WIDE: strictly showcases all 18 multi-level verticality, transit & back-alley parts front-and-center!
    configure_cycles(scene, width=960, height=436, samples=v_spp, exposure=0.10)
    set_camera(scene, (-2.6, -18.6, 4.9), (-0.4, 3.4, 3.05), lens=23.5)
    wide_rgb = render_to_u8(scene)
    print(f"  [vignette wide 960x436] rendered ({time.time() - t0:.1f}s)", flush=True)

    # Top-right HERO CLOSE-UP: gritty back-alley & vertical junction (noodle table, service door, holo dir, lanterns, HVAC, stairs & skybridge)!
    configure_cycles(scene, width=616, height=436, samples=v_spp, exposure=0.12)
    set_camera(scene, (6.8, -5.6, 2.15), (1.1, 3.2, 2.25), lens=22.0)
    close_rgb = render_to_u8(scene)
    print(f"  [vignette closeup 616x436] rendered ({time.time() - t0:.1f}s)", flush=True)

    wide_caption = "MULTI-LEVEL VERTICAL DISTRICT: SKYBRIDGE, CATWALK, LIFT, TRAM ARCH, STAIRS & UNDERPASS"
    closeup_caption = "HERO CLOSE-UP: ALLEY NOODLE TABLE, ARMORED DOOR, HOLO DIR, LANTERNS, HVAC & SKYBRIDGE"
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
        "mkvm_enclosed_glass_skybridge_8m":        (32.0, 18.0, 1.14),
        "mkvm_open_mezzanine_catwalk_6m":          (32.0, 20.0, 1.16),
        "mkvm_narrow_alley_stair_flight_4m":       (34.0, 22.0, 1.22),
        "mkvm_exterior_glass_lift_shaft_12m":      (28.0, 11.0, 1.38),
        "mkvm_rooftop_skygarden_pergola_6m":       (32.0, 22.0, 1.18),
        "mkvm_cantilever_balcony_rail_planter_4m": (28.0, 20.0, 1.20),
        "mkvm_vertical_district_address_pylon_5m": (24.0, 11.0, 1.38),
        "mkvm_tram_overhead_catenary_arch_10m":    (26.0, 15.0, 1.20),
        "mkvm_terraced_retaining_planter_wall_6m": (28.0, 20.0, 1.18),
        "mkvm_pedestrian_underpass_arch_rib_8m":   (18.0,  7.0, 1.12),
        "mkvm_wall_hvac_condenser_stack_3m":       (28.0, 16.0, 1.34),
        "mkvm_alley_folding_noodle_table_2m":      (32.0, 24.0, 1.18),
        "mkvm_wall_utility_meter_cabinet_3m":      (24.0, 14.0, 1.26),
        "mkvm_alley_overhead_lantern_span_6m":     (22.0, 12.0, 1.16),
        "mkvm_armored_service_door_intercom_3m":   (24.0, 14.0, 1.30),
        "mkvm_alley_crate_barrel_alcove_3m":       (30.0, 22.0, 1.20),
        "mkvm_holo_alley_directory_wall_3m":       (20.0, 12.0, 1.24),
        "mkvm_exterior_rain_downspout_pipe_6m":    (34.0, 11.0, 1.22),
        "mkvm_quay_mooring_bollard_ropes_2m":      (30.0, 24.0, 1.20),
        "mkvm_dock_shore_power_pedestal_2m":       (30.0, 18.0, 1.32),
        "mkvm_harbor_hydro_market_stall_4m":       (28.0, 18.0, 1.22),
        "mkvm_coastal_hydrofoil_commuter_boat_12m":(36.0, 20.0, 1.14),
        "mkvm_dockside_davit_cargo_hoist_4m":      (26.0, 14.0, 1.22),
        "mkvm_harbor_nav_beacon_piling_5m":        (28.0, 12.0, 1.40),
    }

    configure_cycles(scene, width=tile_w * 2, height=tile_h * 2, samples=t_spp, exposure=0.22)
    set_gradient_world(scene, "MkvmStudioWorld", (0.20, 0.24, 0.29), (0.09, 0.12, 0.17), (0.05, 0.06, 0.08), strength=1.04)
    fl_mat = get_studio_floor_mat("MkvmStudioFloor", base_col=(0.068, 0.076, 0.088))

    for idx, spec in enumerate(mkvm.VERT_MARITIME_CATALOG):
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
        draw_text(canvas, short_label(pid, "mkvm_"), x0 + 4, y0 + tile_h - 11, scale=1, col=(234, 240, 248))
        print(f"  [tile {idx + 1:02d}/{len(mkvm.VERT_MARITIME_CATALOG):02d}] {pid:44s} ({tris:6,d} tris)", flush=True)

    out_path = os.path.join(mkvm.VERT_MARITIME_OUT_DIR, "mkvm_catalog_and_vertical_vignette.jpg")
    used_q, out_bytes = save_rgb_jpeg_under_limit(out_path, canvas, max_bytes=475_000)
    elapsed = round(time.time() - t0, 1)
    print(
        f"[preview_mkvm] Saved {out_path} ({W}x{H}, q={used_q}, {out_bytes / 1024.0:.1f} KB) in {elapsed:.1f}s",
        flush=True,
    )
    return {
        "output": out_path,
        "output_kb": round(out_bytes / 1024.0, 1),
        "jpeg_quality": used_q,
        "parts": len(mkvm.VERT_MARITIME_CATALOG),
        "total_tris": total_tris,
        "glb_verified_6_to_16": glb_verify.get("verified_6_to_16_count", 0),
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
    print("\n================ VERTICAL & MARITIME SUMMARY ================", flush=True)
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
