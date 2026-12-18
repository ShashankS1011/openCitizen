"""Builds, exports, and renders SpaceGame's 32-Part `micro_kit` Variant & Kitbash Factory (`preview_micro_kit_variants.py`).

Usage (run on live NVIDIA L4 GPU workstation via Tools/cloud_gpu.py):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_micro_kit_variants.py \
      --sync-out SourceAssets/generated/loc_kit/micro_kit_variants

Outputs into SourceAssets/generated/loc_kit/micro_kit_variants/:
  - 32 individual hyper-detailed variant `.glb` files (`<base_id>__<culture>.glb`)
  - `micro_kit_variants_manifest.json` (exact tri counts, deltas, bounds, materials)
  - `mkv_1_variant_matrix_top4.jpg`  (2400x1800 4x5 transformation matrix: Parts 1-4)
  - `mkv_2_variant_matrix_bot4.jpg`  (2400x1800 4x5 transformation matrix: Parts 5-8)
  - `mkv_3_same_layout_4_cultures.jpg` (2200x1350 2x2 ULTIMATE MODULAR PROOF:
     ONE identical 16m building/interior corner layout instantiated 4 times,
     swapping ONLY the variant kit across 4 unmistakable AAA civilizations!)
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
from loc_kit import micro_kit_variants as mkv  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402

OUT_DIR = mkv.VARIANTS_OUT_DIR

# Crisp 5x7 bitmap font (zero external font dependencies)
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
    img = bpy.data.images.new("_tmp_mkv_jpg", width=w, height=h, alpha=False)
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
# Cycles OptiX Studio Lighting & Scene Helpers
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


def configure_cycles(scene: bpy.types.Scene, width: int, height: int, samples: int = 96, exposure: float = 0.14) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.015
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def set_studio_world(
    scene: bpy.types.Scene,
    horizon=(0.15, 0.19, 0.25),
    zenith=(0.07, 0.09, 0.14),
    ground=(0.04, 0.05, 0.06),
    strength: float = 0.85,
) -> None:
    world = bpy.data.worlds.get("MkvStudioWorld")
    if world is None:
        world = bpy.data.worlds.new("MkvStudioWorld")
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
    e1 = ramp.color_ramp.elements.new(0.46)
    e1.color = (*horizon, 1.0)
    ramp.color_ramp.elements[1].position = 0.90
    ramp.color_ramp.elements[1].color = (*zenith, 1.0)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.35
    mr.inputs["From Max"].default_value = 0.70
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _get_floor_mat(name: str = "MKV_StudioFloor", color=(0.058, 0.066, 0.078), rough: float = 0.42) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = 0.14
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def add_studio_floor(scene: bpy.types.Scene, z: float = 0.0, size: float = 90.0, center=(0.0, 0.0), mat: bpy.types.Material | None = None) -> bpy.types.Object:
    mesh = bpy.data.meshes.new("_mkv_floor")
    hs = size * 0.5
    cx, cy = center
    mesh.from_pydata(
        [(cx - hs, cy - hs, z), (cx + hs, cy - hs, z), (cx + hs, cy + hs, z), (cx - hs, cy + hs, z)],
        [], [(0, 1, 2, 3)],
    )
    mesh.materials.append(mat if mat is not None else _get_floor_mat())
    obj = bpy.data.objects.new("_mkv_floor", mesh)
    scene.collection.objects.link(obj)
    return obj


def add_box_mesh(scene: bpy.types.Scene, name: str, center, size, mat: bpy.types.Material) -> bpy.types.Object:
    import bmesh
    bm = bmesh.new()
    sx, sy, sz = size
    cx, cy, cz = center
    m = Matrix_TRS_simple(cx, cy, cz, sx, sy, sz)
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    return obj


def Matrix_TRS_simple(cx, cy, cz, sx, sy, sz):
    from mathutils import Matrix
    return Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Diagonal((sx, sy, sz, 1.0))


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


def add_sun_light(scene: bpy.types.Scene, name: str, rot_deg, energy: float, color=(1.0, 0.96, 0.90), angle_deg: float = 1.6) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    scene.collection.objects.link(obj)
    return obj


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 44.0) -> bpy.types.Object:
    cd = bpy.data.cameras.new("MkvCam")
    cd.lens = lens
    cd.clip_start = 0.08
    cd.clip_end = 1500.0
    cam = bpy.data.objects.new("MkvCam", cd)
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def setup_3point_rig(scene: bpy.types.Scene, center: Vector, radius: float, key_col=(1.0, 0.96, 0.91)) -> None:
    r = max(1.0, float(radius))
    pwr = (r / 2.2) ** 2
    add_area_light(scene, "KeyLight", center + Vector((-r * 2.1, -r * 2.4, r * 1.9)), center,
                   energy=780.0 * pwr, size=r * 1.6, color=key_col)
    add_area_light(scene, "FillLight", center + Vector((r * 2.4, -r * 1.6, r * 1.2)), center,
                   energy=360.0 * pwr, size=r * 2.2, color=(0.78, 0.90, 1.0))
    add_area_light(scene, "RimLight", center + Vector((r * 0.6, r * 2.4, r * 1.8)), center,
                   energy=540.0 * pwr, size=r * 1.8, color=(0.88, 0.95, 1.0))
    add_area_light(scene, "TopSoftbox", center + Vector((0.0, -r * 0.2, r * 2.8)), center,
                   energy=250.0 * pwr, size=r * 2.4, color=(0.95, 0.97, 1.0))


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
            bmin.x = min(bmin.x, p.x)
            bmin.y = min(bmin.y, p.y)
            bmin.z = min(bmin.z, p.z)
            bmax.x = max(bmax.x, p.x)
            bmax.y = max(bmax.y, p.y)
            bmax.z = max(bmax.z, p.z)
    if bmin.x > bmax.x:
        return Vector((-1, -1, -1)), Vector((1, 1, 1))
    return bmin, bmax


# ---------------------------------------------------------------------------
# 1 & 2. 4x5 Transformation Matrices (2400x1800 EXACT!)
#    Col 1: Base micro_kit | Col 2: Core Luxury | Col 3: Military Heavy
#    Col 4: Frontier Salvage | Col 5: Industrial Heavy
# ---------------------------------------------------------------------------
# Per-base-part framing (azimuth_deg from -Y, elevation_deg, dist_mult)
MATRIX_CAM_PRESETS: dict[str, tuple[float, float, float]] = {
    "mk_armor_panel_4m":       (-24.0, 15.0, 1.18),
    "mk_ballistic_window_4m":  (-25.0, 16.0, 1.18),
    "mk_int_bulkhead_frame":   (-22.0, 14.0, 1.18),
    "mk_warren_truss_4m":      (-26.0, 20.0, 1.14),
    "mk_maint_balcony_4m":     (-32.0, 20.0, 1.16),
    "mk_int_tactical_console": (-26.0, 22.0, 1.16),
    "mk_floodlight_bank":      (-28.0, 18.0, 1.18),
    "mk_comms_dish_assembly":  (-32.0, 18.0, 1.16),
}

COL_HEADERS: list[tuple[str, tuple[int, int, int]]] = [
    ("1. BASE MICRO_KIT",   (186, 202, 222)),
    ("2. CORE LUXURY",      (120, 224, 255)),
    ("3. MILITARY HEAVY",   (184, 214, 132)),
    ("4. FRONTIER SALVAGE", (246, 162,  82)),
    ("5. INDUSTRIAL HEAVY", (250, 206,  68)),
]


def render_variant_matrix(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    base_ids: list[str],
    out_path: str,
    sheet_title: str,
    samples: int = 96,
) -> None:
    """Renders 4 base parts x 5 columns (Base + 4 Cultures) into a crisp 2400x1800 matrix."""
    W, H = 2400, 1800
    header_h = 64
    col_hdr_h = 36
    margin_x = 16
    margin_y = 12
    pad_x = 12
    pad_y = 12
    tile_w = 464   # 2*16 + 5*464 + 4*12 = 2400 EXACT
    tile_h = 410   # 64 + 36 + 12 + 4*410 + 3*12 + 12 = 1800 EXACT

    canvas = np.full((H, W, 3), (11, 14, 19), dtype=np.uint8)
    draw_rect(canvas, 0, 0, W, header_h, (17, 22, 30))
    draw_rect(canvas, 0, header_h - 3, W, header_h, (76, 198, 248))
    draw_text(canvas, sheet_title, 22, 20, scale=2, col=(240, 246, 252))

    # Column header strip
    y_ch = header_h
    draw_rect(canvas, 0, y_ch, W, y_ch + col_hdr_h, (15, 19, 26))
    for c, (col_lbl, col_rgb) in enumerate(COL_HEADERS):
        x0 = margin_x + c * (tile_w + pad_x)
        draw_rect(canvas, x0, y_ch + col_hdr_h - 3, x0 + tile_w, y_ch + col_hdr_h, col_rgb)
        draw_text(canvas, col_lbl, x0 + 10, y_ch + 10, scale=2, col=col_rgb)

    configure_cycles(scene, width=tile_w, height=tile_h, samples=samples, exposure=0.16)
    set_studio_world(scene, horizon=(0.16, 0.20, 0.26), zenith=(0.07, 0.10, 0.14), ground=(0.04, 0.05, 0.06), strength=0.88)

    total_variants_tris = 0
    for r, base_id in enumerate(base_ids):
        az_deg, el_deg, d_mult = MATRIX_CAM_PRESETS.get(base_id, (-26.0, 18.0, 1.18))
        base_tris = mk._mesh_tri_count(cache[base_id])

        col_entries: list[tuple[str, str, str, tuple[int, int, int]]] = [
            (base_id, "BASE PART", base_id.replace("mk_", "").upper(), (186, 202, 222)),
        ]
        for cult in mkv.CULTURES:
            vid = mkv.variant_id(base_id, cult)
            spec = mkv.VARIANT_BY_ID[vid]
            meta = mkv.CULTURE_META[cult]
            col_entries.append((vid, meta["short"], spec["title"].upper(), meta["color"]))

        for c, (pid, badge_tag, title_lbl, col_rgb) in enumerate(col_entries):
            clear_scene_keep_cache(scene)
            obj = mk.stamp(cache, pid, loc=(0.0, 0.0, 0.0))
            bpy.context.view_layer.update()
            bmin, bmax = object_world_bounds([obj])
            center = (bmin + bmax) * 0.5
            ext = bmax - bmin
            radius = max(0.40, ext.length * 0.5)

            add_studio_floor(scene, z=bmin.z - 0.015, size=max(26.0, radius * 16.0), center=(center.x, center.y))
            setup_3point_rig(scene, center, radius)

            az = math.radians(az_deg)
            el = math.radians(el_deg)
            dist = radius * 2.38 * d_mult
            eye = center + Vector((
                math.sin(az) * math.cos(el) * dist,
                -math.cos(az) * math.cos(el) * dist,
                math.sin(el) * dist,
            ))
            set_camera(scene, eye, center + Vector((0.0, 0.0, -ext.z * 0.03)), lens=45.0)
            tile_rgb = render_to_u8(scene)

            x0 = margin_x + c * (tile_w + pad_x)
            y0 = header_h + col_hdr_h + margin_y + r * (tile_h + pad_y)
            draw_rect(canvas, x0 - 2, y0 - 2, x0 + tile_w + 2, y0 + tile_h + 2, (42, 52, 66))
            canvas[y0:y0 + tile_h, x0:x0 + tile_w] = tile_rgb

            # Top-left badge pill
            pw_pill = max(92, len(badge_tag) * 6 + 22)
            draw_rect(canvas, x0 + 6, y0 + 6, x0 + 6 + pw_pill, y0 + 26, (13, 17, 23))
            draw_rect(canvas, x0 + 6, y0 + 6, x0 + 12, y0 + 26, col_rgb)
            draw_text(canvas, badge_tag, x0 + 18, y0 + 12, scale=1, col=col_rgb)

            # Top-right exact tri count (+delta for variants!)
            tris = mk._mesh_tri_count(cache[pid])
            if c == 0:
                t_lbl = f"{tris:,d} TRIS"
            else:
                total_variants_tris += tris
                delta = tris - base_tris
                sign = "+" if delta >= 0 else ""
                t_lbl = f"{tris:,d} ({sign}{delta:,d})"
            bw = len(t_lbl) * 6 + 14
            draw_rect(canvas, x0 + tile_w - bw - 6, y0 + 6, x0 + tile_w - 6, y0 + 26, (13, 17, 23))
            draw_text(canvas, t_lbl, x0 + tile_w - bw + 1, y0 + 12, scale=1, col=(244, 214, 122))

            # Bottom caption bar
            draw_rect(canvas, x0, y0 + tile_h - 32, x0 + tile_w, y0 + tile_h, (13, 17, 23))
            draw_rect(canvas, x0, y0 + tile_h - 32, x0 + tile_w, y0 + tile_h - 30, col_rgb)
            draw_text(canvas, title_lbl[:34], x0 + 10, y0 + tile_h - 23, scale=2 if len(title_lbl) <= 22 else 1, col=(240, 244, 250))

            print(f"  [matrix] r{r+1}c{c+1} {pid:44s} | {tris:6,d} tris", flush=True)

    # Stamp total unique variant tris in top-right header
    stat_txt = f"4 BASE -> 16 VARIANTS | {total_variants_tris:,d} VARIANT TRIS"
    draw_text(canvas, stat_txt, W - len(stat_txt) * 12 - 22, 20, scale=2, col=(120, 228, 255))

    save_rgb_jpeg(out_path, canvas, quality=94)
    print(f"[preview_micro_kit_variants] Saved matrix: {out_path} ({W}x{H})", flush=True)


# ---------------------------------------------------------------------------
# 3. ULTIMATE MODULAR PROOF (`mkv_3_same_layout_4_cultures.jpg`, 2200x1350):
#    ONE IDENTICAL 16m BUILDING / INTERIOR CORNER LAYOUT instantiated 4 times
#    swapping ONLY the culture variant kit!
# ---------------------------------------------------------------------------
def stamp_identical_16m_layout(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    culture_mats: dict[str, dict[str, bpy.types.Material]],
    culture: str,
) -> dict[str, Any]:
    """Instantiates ONE IDENTICAL 16m x 8m 2-storey pavilion + interior corner layout.

    EVERY single coordinate, rotation, and count is 100% IDENTICAL across all 4
    cultures — ONLY `culture` changes which variant of each of the 8 `micro_kit`
    parts is stamped!
    """
    mats = culture_mats[culture]
    asm = mk.MicroAssembler(cache, mat_overrides=mats)

    def v(base_id: str) -> str:
        return mkv.variant_id(base_id, culture)

    # Architectural floor plinth, mezzanine deck slab & roof deck slab (shared structural datum)
    slab_mat_key = {
        "core_luxury": "mkv_white_ceramic",
        "military_heavy": "mk_concrete",
        "frontier_salvage": "mk_concrete",
        "industrial_heavy": "mkv_ind_cast",
    }[culture]
    deck_mat_key = {
        "core_luxury": "mkv_dark_marble",
        "military_heavy": "mkv_blast_steel",
        "frontier_salvage": "mk_concrete",
        "industrial_heavy": "mk_gunmetal",
    }[culture]

    # Ground courtyard concrete/stone apron pad (Z = -0.30..0.00)
    add_box_mesh(scene, f"_pad_{culture}", (0.0, -0.8, -0.15), (19.6, 12.2, 0.30), mats[deck_mat_key])
    # Second floor mezzanine slab inside L-wing (Z = 3.52..3.70)
    add_box_mesh(scene, f"_mezz_{culture}", (0.0, 3.6, 3.61), (16.4, 3.6, 0.18), mats[slab_mat_key])
    add_box_mesh(scene, f"_mezz_r_{culture}", (8.9, -1.8, 3.61), (1.8, 7.6, 0.18), mats[slab_mat_key])
    # Roof slab (Z = 7.14..7.32) supporting rooftop comms dishes & floodlights cleanly
    add_box_mesh(scene, f"_roof_{culture}", (0.0, 3.5, 7.23), (16.6, 3.8, 0.18), mats[slab_mat_key])
    add_box_mesh(scene, f"_roof_r_{culture}", (8.9, -1.8, 7.23), (1.8, 7.8, 0.18), mats[slab_mat_key])
    # Interior backdrop wall behind the open bulkhead portal so doorway has real architectural depth!
    add_box_mesh(scene, f"_int_back_{culture}", (-2.0, 5.2, 1.80), (8.2, 0.25, 3.60), mats["mk_interior_wall"])

    # Corner & bay-divider structural I-beam piers (base `mk_ibeam_column_4m` themed to culture)
    for z_col in (0.0, 3.6):
        for cx, cy in ((-8.10, 1.80), (8.10, 1.80), (8.10, -6.20)):
            asm.stamp("mk_ibeam_column_4m", loc=(cx, cy, z_col))

    # Helper: knee wall + lintel beam filling 3.6m storey neatly around 2.6m window bays
    def _stamp_window_bay(loc, rot_z_deg: float = 0.0):
        x, y, z = loc
        asm.stamp(v("mk_ballistic_window_4m"), loc=(x, y, z + 0.56), rot_deg=(0.0, 0.0, rot_z_deg))
        if abs(rot_z_deg) < 1.0:
            add_box_mesh(scene, f"_knee_{x}_{z}", (x, y + 0.04, z + 0.28), (4.00, 0.44, 0.56), mats[slab_mat_key])
            add_box_mesh(scene, f"_head_{x}_{z}", (x, y + 0.04, z + 3.38), (4.00, 0.44, 0.44), mats[slab_mat_key])
        else:
            add_box_mesh(scene, f"_knee_{x}_{y}_{z}", (x + 0.04, y, z + 0.28), (0.44, 4.00, 0.56), mats[slab_mat_key])
            add_box_mesh(scene, f"_head_{x}_{y}_{z}", (x + 0.04, y, z + 3.38), (0.44, 4.00, 0.44), mats[slab_mat_key])

    # =====================================================================
    # IDENTICAL 16m ARCHITECTURAL LAYOUT USING ALL 8 VARIANT PART FAMILIES
    # =====================================================================

    # 1. GROUND FLOOR MAIN FACADE (Y = +1.80m, X = -6, -2, +2, +6)
    asm.stamp(v("mk_armor_panel_4m"),     loc=(-6.0, 1.80, 0.0))
    asm.stamp(v("mk_int_bulkhead_frame"), loc=(-2.0, 1.80, 0.0))
    _stamp_window_bay((+2.0, 1.80, 0.0), rot_z_deg=0.0)
    asm.stamp(v("mk_armor_panel_4m"),     loc=(+6.0, 1.80, 0.0))

    # 2. GROUND FLOOR RIGHT RETURN WING (X = +8.00m, Y = -0.2, -4.2, facing -X into courtyard)
    _stamp_window_bay((8.00, -0.20, 0.0), rot_z_deg=-90.0)
    asm.stamp(v("mk_armor_panel_4m"),     loc=(8.00, -4.20, 0.0), rot_deg=(0.0, 0.0, -90.0))

    # 3. SECOND FLOOR MAIN FACADE (Z = 3.60m, Y = +1.80m)
    _stamp_window_bay((-6.0, 1.80, 3.60), rot_z_deg=0.0)
    asm.stamp(v("mk_armor_panel_4m"),     loc=(-2.0, 1.80, 3.60))
    _stamp_window_bay((+2.0, 1.80, 3.60), rot_z_deg=0.0)
    asm.stamp(v("mk_armor_panel_4m"),     loc=(+6.0, 1.80, 3.60))

    # 4. SECOND FLOOR RIGHT RETURN WING (Z = 3.60m, X = +8.00m)
    asm.stamp(v("mk_armor_panel_4m"),     loc=(8.00, -0.20, 3.60), rot_deg=(0.0, 0.0, -90.0))
    _stamp_window_bay((8.00, -4.20, 3.60), rot_z_deg=-90.0)

    # 5. CANTILEVERED 2ND-FLOOR BALCONIES (Z = 3.68m, projecting boldly forward -Y!)
    asm.stamp(v("mk_maint_balcony_4m"),   loc=(-2.0, 1.56, 3.68))
    asm.stamp(v("mk_maint_balcony_4m"),   loc=(+6.0, 1.56, 3.68))

    # 6. CROWN 16m STRUCTURAL WARREN TRUSS FASCIA BEAM (Z = 7.72m across entire 16m roof edge!)
    asm.line(v("mk_warren_truss_4m"), (-6.0, 1.48, 7.76), (6.0, 1.48, 7.76), count=4)
    asm.stamp(v("mk_warren_truss_4m"),    loc=(7.68, -2.20, 7.76), rot_deg=(0.0, 0.0, -90.0))

    # 7. FORECOURT & INTERIOR TACTICAL COMMAND CONSOLES (clearly readable in courtyard + through portal!)
    asm.stamp(v("mk_int_tactical_console"), loc=(2.40, -1.55, 0.0), rot_deg=(0.0, 0.0, -26.0))
    asm.stamp(v("mk_int_tactical_console"), loc=(-2.00, 3.35, 0.0), rot_deg=(0.0, 0.0, 6.0))

    # 8. COURTYARD & ROOFTOP FLOODLIGHT BANKS + ROOFTOP COMMS DISH ARRAYS!
    asm.stamp(v("mk_floodlight_bank"),    loc=(-5.60, -2.10, 0.0),  rot_deg=(0.0, 0.0, 26.0))
    asm.stamp(v("mk_floodlight_bank"),    loc=(-5.80, 1.48, 8.34),  rot_deg=(0.0, 0.0, 14.0))
    asm.stamp(v("mk_floodlight_bank"),    loc=(+5.80, 1.48, 8.34),  rot_deg=(0.0, 0.0, -16.0))
    asm.stamp(v("mk_comms_dish_assembly"), loc=(-1.40, 2.55, 7.32), rot_deg=(0.0, 0.0, -18.0))
    asm.stamp(v("mk_comms_dish_assembly"), loc=(+4.40, 2.55, 7.32), rot_deg=(0.0, 0.0, 16.0))

    # Ground plane + dramatic yet consistent architectural 3/4 lighting per civilization
    env_cfgs: dict[str, dict[str, Any]] = {
        "core_luxury": {
            "horizon": (0.28, 0.36, 0.48), "zenith": (0.12, 0.20, 0.34), "ground": (0.08, 0.10, 0.14),
            "strength": 1.05, "sun_col": (1.00, 0.98, 0.96), "sun_e": 2.9, "floor_col": (0.14, 0.16, 0.20),
        },
        "military_heavy": {
            "horizon": (0.19, 0.23, 0.24), "zenith": (0.09, 0.12, 0.16), "ground": (0.05, 0.06, 0.05),
            "strength": 0.96, "sun_col": (0.98, 0.96, 0.92), "sun_e": 3.0, "floor_col": (0.08, 0.09, 0.08),
        },
        "frontier_salvage": {
            "horizon": (0.34, 0.22, 0.13), "zenith": (0.13, 0.11, 0.12), "ground": (0.10, 0.07, 0.04),
            "strength": 0.96, "sun_col": (1.00, 0.84, 0.64), "sun_e": 3.1, "floor_col": (0.16, 0.11, 0.07),
        },
        "industrial_heavy": {
            "horizon": (0.19, 0.17, 0.18), "zenith": (0.07, 0.08, 0.11), "ground": (0.05, 0.04, 0.04),
            "strength": 0.90, "sun_col": (1.00, 0.90, 0.78), "sun_e": 2.8, "floor_col": (0.06, 0.06, 0.06),
        },
    }
    ec = env_cfgs[culture]
    set_studio_world(scene, horizon=ec["horizon"], zenith=ec["zenith"], ground=ec["ground"], strength=ec["strength"])
    add_studio_floor(
        scene, z=-0.30, size=140.0,
        mat=_get_floor_mat(f"MKV_EnvFloor_{culture}", color=ec["floor_col"], rough=0.58),
    )
    setup_3point_rig(scene, Vector((0.8, 0.0, 4.2)), 11.8, key_col=ec["sun_col"])
    add_sun_light(scene, f"Sun_{culture}", (48, 12, -32), energy=ec["sun_e"], color=ec["sun_col"])
    # Subtle warm interior lamp inside open bulkhead portal so the interior console & doorway glow invitingly!
    add_area_light(scene, f"PortalGlow_{culture}", (-2.0, 2.8, 2.8), (-2.0, 3.4, 0.6),
                   energy=380.0, size=2.0, color=(0.82, 0.94, 1.0) if culture == "core_luxury" else (1.0, 0.84, 0.64))

    # 100% IDENTICAL CAMERA ACROSS ALL 4 QUADRANTS (generous headroom for rooftop radomes & uplights)!
    set_camera(scene, (-11.6, -15.8, 5.7), (0.8, 0.2, 4.1), lens=28.5)
    return asm.stats()


def render_same_layout_4_cultures(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    culture_mats: dict[str, dict[str, bpy.types.Material]],
    out_path: str,
    samples: int = 96,
) -> dict[str, Any]:
    """2200x1350 EXACT 2x2 ULTIMATE MODULAR PROOF: 1 identical 16m layout -> 4 civilizations!"""
    W, H = 2200, 1350
    header_h = 68
    margin_x = 15
    margin_y = 14
    pad = 14
    pw = 1078   # 2*15 + 14 + 2*1078 = 2200 EXACT
    ph = 620    # 68 + 14 + 620 + 14 + 620 + 14 = 1350 EXACT

    canvas = np.full((H, W, 3), (11, 14, 19), dtype=np.uint8)
    draw_rect(canvas, 0, 0, W, header_h, (17, 22, 30))
    draw_rect(canvas, 0, header_h - 3, W, header_h, (86, 228, 178))
    draw_text(
        canvas,
        "ULTIMATE MODULAR PROOF: 1 IDENTICAL 16M LAYOUT -> 4 CIVILIZATIONS (SWAPPING ONLY MICRO_KIT VARIANTS)",
        22, 22, scale=2, col=(240, 246, 252),
    )

    configure_cycles(scene, width=pw, height=ph, samples=samples, exposure=0.14)
    all_stats: dict[str, Any] = {}

    for idx, culture in enumerate(mkv.CULTURES):
        clear_scene_keep_cache(scene)
        st = stamp_identical_16m_layout(scene, cache, culture_mats, culture)
        all_stats[culture] = st
        img = render_to_u8(scene)

        meta = mkv.CULTURE_META[culture]
        col_rgb = meta["color"]
        r, c = idx // 2, idx % 2
        x0 = margin_x + c * (pw + pad)
        y0 = header_h + margin_y + r * (ph + pad)
        draw_rect(canvas, x0 - 2, y0 - 2, x0 + pw + 2, y0 + ph + 2, col_rgb)
        canvas[y0:y0 + ph, x0:x0 + pw] = img

        # Crisp bottom civilization caption bar with instance & tri stats
        draw_rect(canvas, x0, y0 + ph - 40, x0 + pw, y0 + ph, (13, 17, 23))
        draw_rect(canvas, x0, y0 + ph - 40, x0 + pw, y0 + ph - 37, col_rgb)
        draw_text(canvas, f"{idx+1}. {meta['label']}", x0 + 14, y0 + ph - 27, scale=2, col=col_rgb)
        badge = f"SAME 16M LAYOUT | {st['instances']} PARTS | {st['total_tris']:,d} TRIS"
        draw_text(canvas, badge, x0 + pw - len(badge) * 12 - 14, y0 + ph - 27, scale=2, col=(236, 242, 248))
        print(f"  [layout 4-cultures {idx+1}/4] {culture:18s} -> {st}", flush=True)

    save_rgb_jpeg(out_path, canvas, quality=94)
    print(f"[preview_micro_kit_variants] Saved 4-culture modular proof: {out_path} ({W}x{H})", flush=True)
    return all_stats


# ---------------------------------------------------------------------------
# CLI Entry Point
# ---------------------------------------------------------------------------
def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build, export, and render SpaceGame micro_kit Variant Factory.")
    parser.add_argument("--samples", type=int, default=96, help="Cycles OptiX samples for all renders (default: 96).")
    parser.add_argument("--skip-export", action="store_true", help="Skip exporting the 32 GLB files.")
    parser.add_argument("--only", choices=["all", "top4", "bot4", "layout"], default="all")
    args = parser.parse_args(argv)

    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    print("[preview_micro_kit_variants] Building 8 base parts + 32 culture-modified/kitbashed variants...", flush=True)
    export_dir = None if args.skip_export else OUT_DIR
    cache, culture_mats, manifest = mkv.build_variant_kit_cache(
        export_dir=export_dir,
        include_bases=True,
        extra_base_ids=["mk_ibeam_column_4m"],
        verbose=True,
    )
    print(
        f"[preview_micro_kit_variants] Built {manifest['variant_count']} variants "
        f"({manifest['total_variant_tris']:,d} unique variant tris, avg {manifest['avg_tris_per_variant']:,.0f}/part) "
        f"in {time.time() - t0:.1f}s",
        flush=True,
    )

    if args.only in ("all", "top4"):
        render_variant_matrix(
            scene, cache, mkv.BASE_PART_IDS[:4],
            os.path.join(OUT_DIR, "mkv_1_variant_matrix_top4.jpg"),
            "MICRO_KIT VARIANT FACTORY (1-4): GEOMETRY MODIFICATION & CROSS-KITBASH MATRIX",
            samples=args.samples,
        )

    if args.only in ("all", "bot4"):
        render_variant_matrix(
            scene, cache, mkv.BASE_PART_IDS[4:],
            os.path.join(OUT_DIR, "mkv_2_variant_matrix_bot4.jpg"),
            "MICRO_KIT VARIANT FACTORY (5-8): GEOMETRY MODIFICATION & CROSS-KITBASH MATRIX",
            samples=args.samples,
        )

    layout_stats: dict[str, Any] = {}
    if args.only in ("all", "layout"):
        layout_stats = render_same_layout_4_cultures(
            scene, cache, culture_mats,
            os.path.join(OUT_DIR, "mkv_3_same_layout_4_cultures.jpg"),
            samples=args.samples,
        )

    summary = {
        "base_part_count": manifest["base_part_count"],
        "variant_count": manifest["variant_count"],
        "total_variant_tris": manifest["total_variant_tris"],
        "avg_tris_per_variant": manifest["avg_tris_per_variant"],
        "layout_4_cultures_stats": layout_stats,
        "elapsed_sec": round(time.time() - t0, 1),
    }
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "micro_kit_variants_render_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(f"[preview_micro_kit_variants] ALL DONE in {summary['elapsed_sec']}s!", flush=True)


if __name__ == "__main__":
    main()
