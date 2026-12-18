"""Exports all 72 Urban Expansion Tier-1 Micro-Kit GLBs + manifests and renders
3 high-resolution 1600x900 Cycles OptiX showcase proof images (each combining
a wide hero environmental vignette, a close-up detail vignette, and an organized
8x3 studio catalog grid showing ALL 24 parts of the kit).

Usage (run on LIVE AWS NVIDIA L4 GPU via Tools/cloud_gpu.py):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_micro_kit_urban_expansion.py \
      --sync-out SourceAssets/generated/loc_kit/micro_kit_underworld_grunge \
      --sync-out SourceAssets/generated/loc_kit/micro_kit_high_society \
      --sync-out SourceAssets/generated/loc_kit/micro_kit_transit_systems \
      -- --kit all

Outputs:
  1. SourceAssets/generated/loc_kit/micro_kit_underworld_grunge/
       - 24 `.glb` files + `micro_kit_underworld_grunge_manifest.json`
       - `mku_catalog_and_alley_vignette.jpg` (1600x900)
  2. SourceAssets/generated/loc_kit/micro_kit_high_society/
       - 24 `.glb` files + `micro_kit_high_society_manifest.json`
       - `mkhs_catalog_and_atrium_vignette.jpg` (1600x900)
  3. SourceAssets/generated/loc_kit/micro_kit_transit_systems/
       - 24 `.glb` files + `micro_kit_transit_systems_manifest.json`
       - `mktr_catalog_and_station_vignette.jpg` (1600x900)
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

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_underworld_grunge as mku  # noqa: E402
from loc_kit import micro_kit_high_society as mkhs  # noqa: E402
from loc_kit import micro_kit_transit_systems as mktr  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402

# ---------------------------------------------------------------------------
# Crisp 5x7 Bitmap Font + Image Compositing Utilities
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
    """Crisp 2x2 box-filter supersample downscale (zero PIL dependency required!)."""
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
    img = bpy.data.images.new("_tmp_exp_jpg", width=w, height=h, alpha=False)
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


def configure_cycles(scene: bpy.types.Scene, width: int, height: int, samples: int = 80, exposure: float = 0.14) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.016
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def set_gradient_world(scene: bpy.types.Scene, name: str, horizon, zenith, ground, strength: float = 0.85) -> None:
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
    import bmesh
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


def add_sun_light(scene: bpy.types.Scene, name: str, rot_deg, energy: float, color=(1.0, 0.96, 0.88), angle_deg: float = 1.8) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    scene.collection.objects.link(obj)
    return obj


def add_point_light(scene: bpy.types.Scene, name: str, loc, energy: float, color=(1.0, 0.85, 0.65), radius: float = 0.25) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    scene.collection.objects.link(obj)
    return obj


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 40.0) -> bpy.types.Object:
    cd = bpy.data.cameras.new("ExpCam")
    cd.lens = lens
    cd.clip_start = 0.08
    cd.clip_end = 1500.0
    cam = bpy.data.objects.new("ExpCam", cd)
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


def get_studio_floor_mat(name: str, base_col=(0.062, 0.070, 0.084), rough: float = 0.42, metal: float = 0.14) -> bpy.types.Material:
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


def setup_studio_rig(scene: bpy.types.Scene, center: Vector, radius: float, warm_boost: float = 1.0) -> None:
    r = max(0.8, float(radius))
    pwr = (r / 2.2) ** 2
    add_area_light(scene, "KeyLight", center + Vector((-r * 2.0, -r * 2.3, r * 1.9)), center,
                   energy=960.0 * pwr * warm_boost, size=r * 1.6, color=(1.00, 0.96, 0.90))
    add_area_light(scene, "FillLight", center + Vector((r * 2.2, -r * 1.8, r * 1.1)), center,
                   energy=520.0 * pwr, size=r * 2.3, color=(0.82, 0.91, 1.00))
    add_area_light(scene, "RimLight", center + Vector((r * 0.8, r * 2.3, r * 1.9)), center,
                   energy=760.0 * pwr, size=r * 1.7, color=(0.76, 0.92, 1.00))
    add_area_light(scene, "TopBox", center + Vector((0.0, -r * 0.2, r * 2.9)), center,
                   energy=300.0 * pwr, size=r * 2.4, color=(0.97, 0.98, 1.00))


def short_label(pid: str, prefix: str) -> str:
    s = pid
    if s.startswith(prefix):
        s = s[len(prefix):]
    s = s.replace("_", " ").upper()
    if len(s) > 22:
        s = s[:21] + "."
    return s


# ---------------------------------------------------------------------------
# Reusable 1600x900 Showcase Sheet Composer (2 Vignettes Top + 8x3 Grid Bottom)
# ---------------------------------------------------------------------------
def render_kit_showcase_sheet(
    scene: bpy.types.Scene,
    *,
    kit_title: str,
    prefix: str,
    cache: dict[str, bpy.types.Mesh],
    catalog: list[dict[str, Any]],
    cat_colors: dict[str, tuple[int, int, int]],
    accent_col: tuple[int, int, int],
    vignette_builder_fn,
    wide_cam: tuple[tuple[float, float, float], tuple[float, float, float], float],
    closeup_cam: tuple[tuple[float, float, float], tuple[float, float, float], float],
    wide_caption: str,
    closeup_caption: str,
    cam_overrides: dict[str, tuple[float, float, float]],
    out_path: str,
    vignette_samples: int = 80,
    tile_samples: int = 48,
    studio_floor_col=(0.062, 0.070, 0.084),
    studio_world_cfg=((0.16, 0.19, 0.24), (0.07, 0.09, 0.13), (0.04, 0.045, 0.055), 0.92),
    vignette_exposure: float = 0.12,
) -> dict[str, Any]:
    """Renders an exact 1600x900 showcase proof combining 2 hero vignettes + all 24 parts in an 8x3 grid."""
    t0 = time.time()
    W, H = 1600, 900
    canvas = np.full((H, W, 3), (11, 14, 19), dtype=np.uint8)

    # 1. Header bar (y=0..34)
    draw_rect(canvas, 0, 0, W, 34, (17, 22, 30))
    draw_rect(canvas, 0, 32, W, 34, accent_col)
    draw_text(canvas, kit_title, 14, 11, scale=2, col=(242, 246, 252))
    total_tris = sum(mk._mesh_tri_count(cache[s["id"]]) for s in catalog)
    stats_str = f"{len(catalog)} PARTS | {total_tris:,d} UNIQUE TRIS | CYCLES OPTIX"
    draw_text(canvas, stats_str, W - len(stats_str) * 6 - 14, 13, scale=1, col=accent_col)

    # 2. Top Vignette Band (y=40..476): Left Wide (960x436) + Right Close-Up (616x436)
    clear_scene_keep_cache(scene)
    vignette_builder_fn(scene)

    configure_cycles(scene, width=960, height=436, samples=vignette_samples, exposure=vignette_exposure)
    set_camera(scene, wide_cam[0], wide_cam[1], lens=wide_cam[2])
    wide_rgb = render_to_u8(scene)
    print(f"  [vignette wide 960x436] rendered ({time.time() - t0:.1f}s)", flush=True)

    configure_cycles(scene, width=616, height=436, samples=vignette_samples, exposure=vignette_exposure)
    set_camera(scene, closeup_cam[0], closeup_cam[1], lens=closeup_cam[2])
    close_rgb = render_to_u8(scene)
    print(f"  [vignette closeup 616x436] rendered ({time.time() - t0:.1f}s)", flush=True)

    # Paste Wide & Close-Up vignettes with clean frames & corner captions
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

    configure_cycles(scene, width=tile_w * 2, height=tile_h * 2, samples=tile_samples, exposure=0.22)
    set_gradient_world(scene, "ExpStudioWorld", *studio_world_cfg)
    fl_mat = get_studio_floor_mat(f"ExpStudioFloor_{prefix}", base_col=studio_floor_col)

    for idx, spec in enumerate(catalog):
        pid = spec["id"]
        c_col = cat_colors.get(spec["category"], accent_col)
        r, c = idx // cols, idx % cols

        clear_scene_keep_cache(scene)
        az_deg, el_deg, d_mult = cam_overrides.get(pid, (32.0, 20.0, 1.24))
        obj = mk.stamp(cache, pid, loc=(0.0, 0.0, 0.0))
        bpy.context.view_layer.update()
        bmin, bmax = object_world_bounds([obj])
        center = (bmin + bmax) * 0.5
        ext = bmax - bmin
        radius = max(0.45, ext.length * 0.5)

        add_box_mesh(scene, "_studio_fl", (center.x, center.y, bmin.z - 0.06), (max(36.0, radius * 16.0), max(36.0, radius * 16.0), 0.10), fl_mat)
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

        # Tiny top-left group color tab + top-right tri badge
        draw_rect(canvas, x0, y0, x0 + 4, y0 + 16, c_col)
        tris = mk._mesh_tri_count(cache[pid])
        t_lbl = f"{tris / 1000.0:.1f}K"
        bw = len(t_lbl) * 6 + 6
        draw_rect(canvas, x0 + tile_w - bw - 2, y0 + 2, x0 + tile_w - 2, y0 + 13, (12, 16, 22))
        draw_text(canvas, t_lbl, x0 + tile_w - bw + 1, y0 + 4, scale=1, col=(244, 214, 122))

        # Bottom label bar (15 px tall)
        draw_rect(canvas, x0, y0 + tile_h - 15, x0 + tile_w, y0 + tile_h, (11, 15, 21))
        draw_rect(canvas, x0, y0 + tile_h - 15, x0 + tile_w, y0 + tile_h - 14, c_col)
        draw_text(canvas, short_label(pid, prefix), x0 + 4, y0 + tile_h - 11, scale=1, col=(234, 240, 248))
        print(f"  [tile {idx + 1:02d}/{len(catalog):02d}] {pid:38s} ({tris:6,d} tris)", flush=True)

    save_rgb_jpeg(out_path, canvas, quality=94)
    elapsed = round(time.time() - t0, 1)
    print(f"[preview_urban_exp] Saved {out_path} ({W}x{H}) in {elapsed:.1f}s", flush=True)
    return {"output": out_path, "parts": len(catalog), "total_tris": total_tris, "elapsed_s": elapsed}


# ===========================================================================
# KIT 1 VIGNETTE — MOODY NEON-LIT RAINY UNDERWORLD BACK-ALLEY
# ===========================================================================
def run_underworld(scene: bpy.types.Scene, *, export_glbs: bool, v_spp: int, t_spp: int) -> dict[str, Any]:
    mats = mku.build_theme_materials("underworld_alley")
    cache = mku.build_underworld_cache(
        mats, export_dir=(mku.UNDERWORLD_OUT_DIR if export_glbs else None), verbose=True,
    )

    def build_alley_vignette(sc: bpy.types.Scene) -> None:
        set_gradient_world(sc, "MkuAlleyWorld", (0.04, 0.08, 0.14), (0.015, 0.025, 0.055), (0.01, 0.015, 0.022), strength=0.65)
        # Wet glossy asphalt back-alley ground + flanking grimy brutalist canyon building walls
        add_box_mesh(sc, "AlleyRoad", (0.0, 0.0, -0.15), (32.0, 14.0, 0.30), mats["mku_asphalt_oil_slick"])
        add_box_mesh(sc, "SidewalkNorth", (0.0, 4.4, 0.06), (26.0, 4.2, 0.12), mats["mku_grimy_concrete"])
        add_box_mesh(sc, "SidewalkSouth", (0.0, -4.6, 0.06), (26.0, 4.2, 0.12), mats["mku_grimy_concrete"])
        add_box_mesh(sc, "WallNorth", (0.0, 6.2, 4.8), (26.0, 1.2, 9.6), mats["mku_grimy_concrete"])
        add_box_mesh(sc, "WallSouth", (0.0, -6.4, 4.8), (26.0, 1.2, 9.6), mats["mku_grimy_concrete"])
        add_box_mesh(sc, "WallEnd", (11.5, 0.0, 5.2), (1.4, 16.0, 10.4), mats["mku_scrap_metal"])

        # North Alley Row (Hero Noodle Bar, Roll Shutter, Awning, Fire Escape, Neon Signs, Pipe Manifold!)
        mk.stamp(cache, "mku_noodle_bar_counter_4m",       loc=(-1.2, 4.1, 0.12))
        mk.stamp(cache, "mku_flicker_noodle_sign_2m",      loc=(-1.2, 3.6, 2.75))
        mk.stamp(cache, "mku_chained_roll_shutter_4m",     loc=(3.4, 5.3, 0.12))
        mk.stamp(cache, "mku_corrugated_alley_awning_4m",  loc=(3.4, 4.6, 0.12))
        mk.stamp(cache, "mku_vertical_neon_blade_sign_3m", loc=(1.1, 4.9, 2.20), rot_deg=(0.0, 0.0, -10.0))
        mk.stamp(cache, "mku_vertical_neon_blade_sign_3m", loc=(6.2, 4.9, 2.50), rot_deg=(0.0, 0.0, 8.0))
        mk.stamp(cache, "mku_rusted_fire_escape_landing_4m", loc=(-5.8, 4.85, 0.12))
        mk.stamp(cache, "mku_tangled_pipe_manifold_4m",    loc=(7.6, 5.35, 0.12))
        mk.stamp(cache, "mku_exposed_breaker_bank_2m",     loc=(-3.8, 5.30, 0.12))
        mk.stamp(cache, "mku_security_camera_turret_1m",   loc=(1.2, 5.25, 3.85))
        mk.stamp(cache, "mku_grimy_vending_kiosk_2m",      loc=(6.4, 4.45, 0.12), rot_deg=(0.0, 0.0, -14.0))
        mk.stamp(cache, "mku_worn_holo_menu_board_2m",     loc=(-5.0, 2.55, 0.12), rot_deg=(0.0, 0.0, -24.0))

        # Center Street & Overhead Festoon / Floodlights / Drainage Culvert / Bollards
        mk.stamp(cache, "mku_overhead_cable_festoon_6m",   loc=(0.5, 0.0, 0.12), rot_deg=(0.0, 0.0, 90.0))
        mk.stamp(cache, "mku_overhead_cable_festoon_6m",   loc=(6.2, 0.0, 0.12), rot_deg=(0.0, 0.0, 90.0))
        mk.stamp(cache, "mku_hanging_cage_floodlight_2m",  loc=(2.8, 2.4, 3.85))
        mk.stamp(cache, "mku_storm_gutter_culvert_4m",     loc=(1.6, 2.25, -0.08))
        mk.stamp(cache, "mku_steam_vent_grate_2m",         loc=(4.9, 2.65, 0.12))
        mk.stamp(cache, "mku_battered_concrete_bollard_row_4m", loc=(-3.4, -2.5, 0.0))

        # South Alley Row (Black-Market Stall, Dumpster, Oil Drums, Crates, Condenser, Scrubber, Generator, Chimney!)
        mk.stamp(cache, "mku_blackmarket_stall_canopy_4m", loc=(2.4, -4.1, 0.12), rot_deg=(0.0, 0.0, 180.0))
        mk.stamp(cache, "mku_alley_dumpster_compactor_3m", loc=(-2.4, -4.3, 0.12), rot_deg=(0.0, 0.0, 174.0))
        mk.stamp(cache, "mku_oil_drum_spill_cluster_2m",   loc=(-5.2, -3.5, 0.12), rot_deg=(0.0, 0.0, 32.0))
        mk.stamp(cache, "mku_metal_milk_crate_stack_1m",   loc=(-0.2, -3.4, 0.12), rot_deg=(0.0, 0.0, 18.0))
        mk.stamp(cache, "mku_dripping_condenser_unit_2m",  loc=(5.8, -4.8, 0.12), rot_deg=(0.0, 0.0, 180.0))
        mk.stamp(cache, "mku_industrial_air_scrubber_3m",  loc=(8.4, -4.2, 0.12), rot_deg=(0.0, 0.0, 165.0))
        mk.stamp(cache, "mku_salvaged_generator_skid_3m",  loc=(9.0, 2.4, 0.12), rot_deg=(0.0, 0.0, -78.0))
        mk.stamp(cache, "mku_alley_steam_chimney_4m",      loc=(9.8, -1.6, 0.12))

        # Moody Cyber-Noir Practical Lighting (cool alley moonlight + rich magenta/cyan/amber neon pools!)
        add_area_light(sc, "AlleyMoonKey", (-8.0, -4.0, 11.0), (2.0, 1.0, 1.0), energy=4200.0, size=6.0, color=(0.54, 0.72, 1.00))
        add_point_light(sc, "NoodleWarm", (-1.2, 2.8, 2.4), energy=950.0, color=(1.00, 0.62, 0.22), radius=0.45)
        add_point_light(sc, "NeonMagenta", (1.2, 3.6, 3.4), energy=1200.0, color=(1.00, 0.16, 0.56), radius=0.55)
        add_point_light(sc, "NeonCyan", (5.8, 3.2, 3.0), energy=1100.0, color=(0.12, 0.92, 1.00), radius=0.55)
        add_point_light(sc, "MarketAmber", (2.4, -2.8, 2.3), energy=900.0, color=(1.00, 0.68, 0.28), radius=0.45)
        add_point_light(sc, "AlleyBackCyan", (9.2, 0.0, 3.8), energy=1400.0, color=(0.18, 0.80, 1.00), radius=0.90)

    cam_overrides = {
        "mku_vertical_neon_blade_sign_3m":   (52.0, 14.0, 1.56),
        "mku_overhead_cable_festoon_6m":     (22.0, 12.0, 1.36),
        "mku_hanging_cage_floodlight_2m":    (28.0, 16.0, 1.28),
        "mku_storm_gutter_culvert_4m":       (30.0, 32.0, 1.24),
        "mku_alley_steam_chimney_4m":        (32.0, 16.0, 1.54),
        "mku_corrugated_alley_awning_4m":    (36.0, 16.0, 1.30),
        "mku_chained_roll_shutter_4m":       (22.0, 14.0, 1.44),
        "mku_exposed_breaker_bank_2m":       (24.0, 16.0, 1.44),
        "mku_grimy_vending_kiosk_2m":        (28.0, 16.0, 1.46),
        "mku_worn_holo_menu_board_2m":       (24.0, 16.0, 1.44),
    }
    return render_kit_showcase_sheet(
        scene,
        kit_title="TIER-1 UNDERWORLD GRUNGE MICRO-KIT  (MKU_)",
        prefix="mku_",
        cache=cache,
        catalog=mku.UNDERWORLD_CATALOG,
        cat_colors={
            "1_alley_utility":  (248, 152,  52),
            "2_neon_clutter":   (246,  64, 158),
            "3_market_cantina": ( 64, 224, 248),
        },
        accent_col=(246, 78, 148),
        vignette_builder_fn=build_alley_vignette,
        wide_cam=((-8.8, -1.6, 2.75), (2.2, 1.2, 1.85), 28.0),
        closeup_cam=((-3.4, -0.3, 1.95), (0.8, 4.3, 1.90), 34.0),
        wide_caption="MOODY NEON UNDERWORLD BACK-ALLEY PROOF",
        closeup_caption="HERO CLOSE-UP: NOODLE BAR, BLADE NEON & SHUTTER",
        cam_overrides=cam_overrides,
        out_path=os.path.join(mku.UNDERWORLD_OUT_DIR, "mku_catalog_and_alley_vignette.jpg"),
        vignette_samples=v_spp,
        tile_samples=t_spp,
        studio_floor_col=(0.048, 0.054, 0.064),
        vignette_exposure=0.28,
    )


# ===========================================================================
# KIT 2 VIGNETTE — SUNLIT MARBLE & BRASS CONCORD CAPITOL LUXURY ATRIUM
# ===========================================================================
def run_high_society(scene: bpy.types.Scene, *, export_glbs: bool, v_spp: int, t_spp: int) -> dict[str, Any]:
    mats = mkhs.build_theme_materials("concord_capitol")
    cache = mkhs.build_high_society_cache(
        mats, export_dir=(mkhs.HIGH_SOCIETY_OUT_DIR if export_glbs else None), verbose=True,
    )

    def build_atrium_vignette(sc: bpy.types.Scene) -> None:
        set_gradient_world(sc, "MkhsAtriumWorld", (0.76, 0.84, 0.94), (0.34, 0.54, 0.82), (0.48, 0.44, 0.38), strength=1.15)
        # Grand polished Carrara marble & warm travertine Capitol plaza atrium deck + colonnade backdrop!
        add_box_mesh(sc, "AtriumFloor", (0.0, 0.0, -0.15), (34.0, 26.0, 0.30), mats["mkhs_marble_pearl_ceramic"])
        add_box_mesh(sc, "AtriumCarpetInlay", (0.0, 0.0, 0.006), (18.0, 10.0, 0.012), mats["mkhs_travertine_sandstone"])
        add_box_mesh(sc, "AtriumBackWall", (0.0, 9.6, 4.6), (30.0, 0.8, 9.2), mats["mkhs_travertine_sandstone"])
        add_box_mesh(sc, "AtriumMezzSlab", (0.0, 7.6, 3.16), (26.0, 3.8, 0.24), mats["mkhs_marble_pearl_ceramic"])

        # Grand Monumental Colonnade & Gallery Archway Backdrop (Y=+5.8..+8.6)
        for cx in (-9.6, -4.8, 4.8, 9.6):
            mk.stamp(cache, "mkhs_fluted_travertine_column_6m", loc=(cx, 5.8, 0.0))
        mk.stamp(cache, "mkhs_illuminated_arch_portal_4m", loc=(0.0, 6.4, 0.0))
        mk.stamp(cache, "mkhs_indoor_water_wall_feature_4m", loc=(-7.2, 8.6, 0.0))
        mk.stamp(cache, "mkhs_indoor_water_wall_feature_4m", loc=(7.2, 8.6, 0.0))
        mk.stamp(cache, "mkhs_floating_glass_stair_flight_4m", loc=(7.0, 4.4, 0.0), rot_deg=(0.0, 0.0, 180.0))
        mk.stamp(cache, "mkhs_curved_brass_glass_balustrade_4m", loc=(-4.6, 5.85, 3.28))
        mk.stamp(cache, "mkhs_curved_brass_glass_balustrade_4m", loc=(4.6, 5.85, 3.28))
        mk.stamp(cache, "mkhs_ornate_halo_chandelier_4m", loc=(0.0, 0.8, 5.65))
        mk.stamp(cache, "mkhs_sculptural_pendant_lamp_2m", loc=(-5.8, -2.0, 4.25))

        # Centerpiece Plaza Water, Kinetic Astrolabe & Mediterranean Olive Trees!
        mk.stamp(cache, "mkhs_tiered_marble_fountain_6m", loc=(-3.2, 0.4, 0.0))
        mk.stamp(cache, "mkhs_gilded_astrolabe_sculpture_4m", loc=(3.8, 0.8, 0.0))
        mk.stamp(cache, "mkhs_sculpted_olive_tree_planter_3m", loc=(-8.4, 1.4, 0.0))
        mk.stamp(cache, "mkhs_sculpted_olive_tree_planter_3m", loc=(8.6, 1.2, 0.0))
        mk.stamp(cache, "mkhs_reflecting_pool_jet_basin_4m", loc=(0.2, -5.2, 0.0))
        mk.stamp(cache, "mkhs_ceremonial_banner_pylon_6m", loc=(-6.4, -4.6, 0.0))
        mk.stamp(cache, "mkhs_ceremonial_banner_pylon_6m", loc=(7.8, -4.2, 0.0))

        # Foreground Luxury Hospitality Lounge, Cocktail Bar, Concierge & Gallery Accents!
        mk.stamp(cache, "mkhs_curved_velvet_lounge_sofa_4m", loc=(-5.6, -2.4, 0.0), rot_deg=(0.0, 0.0, -28.0))
        mk.stamp(cache, "mkhs_marble_brass_coffee_table_2m", loc=(-4.6, -3.9, 0.0), rot_deg=(0.0, 0.0, -28.0))
        mk.stamp(cache, "mkhs_designer_accent_armchair_1m", loc=(-3.4, -4.7, 0.0), rot_deg=(0.0, 0.0, 140.0))
        mk.stamp(cache, "mkhs_concierge_reception_desk_4m", loc=(0.0, 3.8, 0.0))
        mk.stamp(cache, "mkhs_upscale_cocktail_bar_4m", loc=(5.8, -2.6, 0.0), rot_deg=(0.0, 0.0, 26.0))
        mk.stamp(cache, "mkhs_holo_art_pedestal_2m", loc=(1.6, 2.2, 0.0))
        mk.stamp(cache, "mkhs_velvet_stanchion_barrier_3m", loc=(3.8, -1.6, 0.0), rot_deg=(0.0, 0.0, 8.0))
        mk.stamp(cache, "mkhs_brass_wayfinding_monolith_3m", loc=(-2.2, 4.2, 0.0), rot_deg=(0.0, 0.0, 12.0))
        mk.stamp(cache, "mkhs_botanical_glass_terrarium_3m", loc=(-8.6, -2.6, 0.0), rot_deg=(0.0, 0.0, 35.0))

        # Sunlit Golden Capitol Sky Light + Warm Architectural Fill!
        add_sun_light(sc, "CapitolSun", (46.0, 12.0, -34.0), energy=4.8, color=(1.00, 0.94, 0.82), angle_deg=1.6)
        add_area_light(sc, "AtriumSkyBounce", (0.0, -6.0, 10.0), (0.0, 2.0, 1.0), energy=3200.0, size=10.0, color=(0.86, 0.93, 1.00))
        add_point_light(sc, "ChandelierGlow", (0.0, 0.8, 5.2), energy=1400.0, color=(1.00, 0.86, 0.58), radius=1.2)

    cam_overrides = {
        "mkhs_fluted_travertine_column_6m":     (28.0, 14.0, 1.62),
        "mkhs_ceremonial_banner_pylon_6m":      (24.0, 14.0, 1.60),
        "mkhs_brass_wayfinding_monolith_3m":    (24.0, 14.0, 1.54),
        "mkhs_holo_art_pedestal_2m":            (28.0, 18.0, 1.44),
        "mkhs_floating_glass_stair_flight_4m":  (34.0, 18.0, 1.42),
        "mkhs_ornate_halo_chandelier_4m":       (30.0, 16.0, 1.28),
        "mkhs_sculptural_pendant_lamp_2m":      (30.0, 14.0, 1.46),
        "mkhs_velvet_stanchion_barrier_3m":     (26.0, 22.0, 1.26),
        "mkhs_reflecting_pool_jet_basin_4m":    (34.0, 30.0, 1.24),
        "mkhs_executive_conference_table_5m":   (34.0, 28.0, 1.24),
        "mkhs_luxury_terrace_pergola_6m":       (34.0, 20.0, 1.28),
        "mkhs_indoor_water_wall_feature_4m":    (26.0, 16.0, 1.42),
        "mkhs_illuminated_arch_portal_4m":      (24.0, 14.0, 1.44),
        "mkhs_botanical_glass_terrarium_3m":    (28.0, 16.0, 1.40),
        "mkhs_sculpted_olive_tree_planter_3m":  (30.0, 18.0, 1.38),
    }
    return render_kit_showcase_sheet(
        scene,
        kit_title="TIER-1 HIGH-SOCIETY & LUXURY CONCORD CIVIC MICRO-KIT  (MKHS_)",
        prefix="mkhs_",
        cache=cache,
        catalog=mkhs.HIGH_SOCIETY_CATALOG,
        cat_colors={
            "1_plaza_atrium":  (242, 198,  84),
            "2_luxury_lounge": ( 64, 212, 162),
            "3_civic_gallery": (146, 186, 252),
        },
        accent_col=(236, 194, 88),
        vignette_builder_fn=build_atrium_vignette,
        wide_cam=((-1.2, -12.6, 4.4), (0.2, 1.8, 1.8), 29.0),
        closeup_cam=((0.4, -4.6, 2.2), (3.4, 0.6, 1.9), 36.0),
        wide_caption="SUNLIT MARBLE & BRASS CONCORD CAPITOL ATRIUM PROOF",
        closeup_caption="HERO CLOSE-UP: GILDED ASTROLABE, BAR & FOUNTAIN",
        cam_overrides=cam_overrides,
        out_path=os.path.join(mkhs.HIGH_SOCIETY_OUT_DIR, "mkhs_catalog_and_atrium_vignette.jpg"),
        vignette_samples=v_spp,
        tile_samples=t_spp,
        studio_floor_col=(0.088, 0.092, 0.102),
        studio_world_cfg=((0.22, 0.24, 0.28), (0.10, 0.12, 0.16), (0.06, 0.06, 0.07), 1.05),
        vignette_exposure=-0.12,
    )


# ===========================================================================
# KIT 3 VIGNETTE — SLEEK FUTURISTIC MAGLEV & STREET-TRAM STATION (ZERO CARS!)
# ===========================================================================
def run_transit(scene: bpy.types.Scene, *, export_glbs: bool, v_spp: int, t_spp: int) -> dict[str, Any]:
    mats = mktr.build_theme_materials("concord_transit")
    cache = mktr.build_transit_cache(
        mats, export_dir=(mktr.TRANSIT_OUT_DIR if export_glbs else None), verbose=True,
    )

    def build_station_vignette(sc: bpy.types.Scene) -> None:
        set_gradient_world(sc, "MktrStationWorld", (0.68, 0.80, 0.94), (0.28, 0.48, 0.78), (0.28, 0.30, 0.34), strength=1.22)
        # Main station concourse terrazzo/concrete deck & sunken street-tram promenade channel (ZERO road cars!)
        add_box_mesh(sc, "ConcourseDeck", (0.0, 0.0, -0.15), (50.0, 28.0, 0.30), mats["mktr_station_concrete_deck"])
        # Recessed tram mag-guideway track channel along foreground promenade (Y=-6.6)
        add_box_mesh(sc, "TramTrackBed", (0.0, -6.6, 0.015), (46.0, 2.8, 0.03), mats["mktr_carbon_slate"])
        add_box_mesh(sc, "TramCopperRail", (0.0, -6.6, 0.035), (46.0, 0.65, 0.025), mats["mktr_copper_coil"])
        add_box_mesh(sc, "TramGlowEdgeA", (0.0, -5.3, 0.035), (46.0, 0.08, 0.02), mats["mktr_emissive_mag_cyan"])
        add_box_mesh(sc, "TramGlowEdgeB", (0.0, -7.9, 0.035), (46.0, 0.08, 0.02), mats["mktr_emissive_mag_cyan"])

        # Elevated Maglev Track Viaduct + Tunnel Portal + Buffer Stop + Noise Barriers (Y=+5.6)!
        mk.stamp(cache, "mktr_elevated_magrail_track_beam_16m", loc=(-8.0, 5.6, 0.0))
        mk.stamp(cache, "mktr_elevated_magrail_track_beam_16m", loc=(8.0, 5.6, 0.0))
        mk.stamp(cache, "mktr_monorail_tunnel_portal_12m",      loc=(-17.6, 5.6, 0.0), rot_deg=(0.0, 0.0, -90.0))
        mk.stamp(cache, "mktr_rail_buffer_stop_and_signal_6m",  loc=(18.4, 5.6, 1.88))
        mk.stamp(cache, "mktr_acoustic_glass_noise_barrier_8m", loc=(-4.0, 8.2, 0.0))
        mk.stamp(cache, "mktr_acoustic_glass_noise_barrier_8m", loc=(4.0, 8.2, 0.0))

        # HERO BULLET-NOSE MAGLEV TRAIN (Lead Cab pulling forward past PSDs into full sunlit view + Passenger Coach!)
        mk.stamp(cache, "mktr_maglev_lead_cab_car_14m",         loc=(7.6, 5.6, 1.98))
        mk.stamp(cache, "mktr_maglev_passenger_coach_14m",      loc=(-6.5, 5.6, 1.98))

        # Raised Boarding Platform Deck (Z=0..2.18) with Automated Glass PSDs & Tactile Platform Edges!
        add_box_mesh(sc, "MagPlatformDeck", (-1.0, 0.8, 1.09), (34.0, 5.8, 2.18), mats["mktr_station_concrete_deck"])
        mk.stamp(cache, "mktr_platform_screen_door_bay_8m",     loc=(-6.6, 3.45, 2.18))
        mk.stamp(cache, "mktr_platform_screen_door_bay_8m",     loc=(1.4, 3.45, 2.18))
        mk.stamp(cache, "mktr_tactile_platform_edge_strip_8m",  loc=(-6.6, 2.55, 2.02), rot_deg=(0.0, 0.0, 180.0))
        mk.stamp(cache, "mktr_tactile_platform_edge_strip_8m",  loc=(1.4, 2.55, 2.02), rot_deg=(0.0, 0.0, 180.0))
        mk.stamp(cache, "mktr_tactile_platform_edge_strip_8m",  loc=(9.4, 2.55, 2.02), rot_deg=(0.0, 0.0, 180.0))

        # Station Vaulted Concourse Arches (framing left & right ends — zero camera blocking!), Departure Gantry, Escalators & Turbolift!
        mk.stamp(cache, "mktr_pedestrian_concourse_arch_8m",    loc=(-10.8, 0.4, 2.18), rot_deg=(0.0, 0.0, 90.0))
        mk.stamp(cache, "mktr_overhead_departure_gantry_8m",    loc=(-1.2, 0.4, 2.18))
        mk.stamp(cache, "mktr_suspended_direction_sign_4m",     loc=(4.5, 0.4, 5.05))
        mk.stamp(cache, "mktr_platform_bench_and_shelter_6m",   loc=(-6.2, 0.6, 2.18), rot_deg=(0.0, 0.0, 180.0))
        mk.stamp(cache, "mktr_ticket_holo_kiosk_2m",            loc=(6.2, 0.2, 2.18), rot_deg=(0.0, 0.0, -28.0))
        mk.stamp(cache, "mktr_transit_route_map_wall_4m",       loc=(-11.8, 1.6, 2.18), rot_deg=(0.0, 0.0, -48.0))
        mk.stamp(cache, "mktr_emergency_comm_pillar_2m",        loc=(9.8, 1.4, 2.18), rot_deg=(0.0, 0.0, -25.0))
        mk.stamp(cache, "mktr_panoramic_turbolift_car_4m",      loc=(15.4, 1.2, 0.0), rot_deg=(0.0, 0.0, -24.0))
        mk.stamp(cache, "mktr_station_escalator_bank_8m",       loc=(-11.2, -3.2, 0.0), rot_deg=(0.0, 0.0, 90.0))

        # Ground-Level Concourse Fare Gates, Security Scanner, Tram Boarding Pavilion & HERO ARTICULATED STREET TRAM!
        mk.stamp(cache, "mktr_contactless_fare_gate_bank_6m",   loc=(2.8, -2.8, 0.0))
        mk.stamp(cache, "mktr_luggage_security_scanner_3m",     loc=(8.4, -3.0, 0.0))
        mk.stamp(cache, "mktr_tram_boarding_canopy_shelter_10m",loc=(-4.2, -4.4, 0.0))
        mk.stamp(cache, "mktr_street_tram_articulated_car_12m", loc=(-2.6, -6.6, 0.02))
        mk.stamp(cache, "mktr_charging_dock_bollard_2m",        loc=(5.6, -5.4, 0.0))

        # Crisp Golden-White Architectural Daylight Sun + Bright Sky Bounce!
        add_sun_light(sc, "StationSun", (40.0, 16.0, -42.0), energy=5.8, color=(1.00, 0.96, 0.90), angle_deg=1.4)
        add_area_light(sc, "StationSkyFill", (4.0, -14.0, 14.0), (2.0, 2.0, 2.0), energy=4800.0, size=16.0, color=(0.86, 0.94, 1.00))
        add_point_light(sc, "PlatformGlow", (4.0, 2.4, 5.4), energy=1800.0, color=(0.90, 0.97, 1.00), radius=1.4)

    cam_overrides = {
        "mktr_maglev_lead_cab_car_14m":          (36.0, 16.0, 1.24),
        "mktr_maglev_passenger_coach_14m":       (34.0, 16.0, 1.24),
        "mktr_elevated_magrail_track_beam_16m":  (34.0, 22.0, 1.22),
        "mktr_magrail_power_collector_pylon_6m": (30.0, 14.0, 1.54),
        "mktr_guideway_switch_junction_16m":     (34.0, 28.0, 1.24),
        "mktr_street_tram_articulated_car_12m":  (34.0, 16.0, 1.24),
        "mktr_monorail_tunnel_portal_12m":       (28.0, 16.0, 1.34),
        "mktr_platform_screen_door_bay_8m":      (24.0, 14.0, 1.28),
        "mktr_panoramic_turbolift_car_4m":       (28.0, 14.0, 1.44),
        "mktr_station_escalator_bank_8m":        (36.0, 22.0, 1.26),
        "mktr_ticket_holo_kiosk_2m":             (24.0, 14.0, 1.48),
        "mktr_tactile_platform_edge_strip_8m":   (30.0, 32.0, 1.22),
        "mktr_tram_boarding_canopy_shelter_10m": (30.0, 16.0, 1.26),
        "mktr_suspended_direction_sign_4m":      (26.0, 14.0, 1.26),
        "mktr_emergency_comm_pillar_2m":         (28.0, 16.0, 1.56),
        "mktr_charging_dock_bollard_2m":         (26.0, 16.0, 1.42),
    }
    return render_kit_showcase_sheet(
        scene,
        kit_title="TIER-1 FUTURISTIC MAGLEV, STREET TRAM & RAIL STATION MICRO-KIT  (MKTR_)",
        prefix="mktr_",
        cache=cache,
        catalog=mktr.TRANSIT_CATALOG,
        cat_colors={
            "1_maglev_tram":    ( 52, 212, 252),
            "2_station_flow":   ( 68, 232, 144),
            "3_rail_concourse": (248, 178,  52),
        },
        accent_col=(56, 214, 250),
        vignette_builder_fn=build_station_vignette,
        wide_cam=((17.8, -15.6, 6.2), (0.6, 1.0, 2.5), 27.0),
        closeup_cam=((15.4, -4.4, 4.3), (5.2, 4.2, 3.2), 34.0),
        wide_caption="CONCORD MAGLEV & STREET-TRAM STATION HUB PROOF",
        closeup_caption="HERO CLOSE-UP: BULLET-NOSE MAGLEV, PSDs & GANTRY",
        cam_overrides=cam_overrides,
        out_path=os.path.join(mktr.TRANSIT_OUT_DIR, "mktr_catalog_and_station_vignette.jpg"),
        vignette_samples=v_spp,
        tile_samples=t_spp,
        studio_floor_col=(0.068, 0.076, 0.090),
        studio_world_cfg=((0.20, 0.23, 0.28), (0.09, 0.12, 0.16), (0.05, 0.06, 0.07), 0.98),
        vignette_exposure=0.14,
    )


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--kit", default="all", choices=["all", "underworld", "high_society", "transit"])
    parser.add_argument("--skip-export", action="store_true")
    parser.add_argument("--vignette-samples", type=int, default=80)
    parser.add_argument("--tile-samples", type=int, default=48)
    args = parser.parse_args(argv)

    scene = bpy.context.scene
    summary: dict[str, Any] = {}
    targets = ["underworld", "high_society", "transit"] if args.kit == "all" else [args.kit]
    for k in targets:
        print(f"\n================ BUILDING & RENDERING KIT: {k.upper()} ================", flush=True)
        if k == "underworld":
            summary[k] = run_underworld(scene, export_glbs=not args.skip_export, v_spp=args.vignette_samples, t_spp=args.tile_samples)
        elif k == "high_society":
            summary[k] = run_high_society(scene, export_glbs=not args.skip_export, v_spp=args.vignette_samples, t_spp=args.tile_samples)
        elif k == "transit":
            summary[k] = run_transit(scene, export_glbs=not args.skip_export, v_spp=args.vignette_samples, t_spp=args.tile_samples)

    print("\n================ URBAN EXPANSION SUMMARY ================", flush=True)
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
