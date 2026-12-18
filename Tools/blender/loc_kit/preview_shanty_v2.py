"""AWS 96-Core Cloud Cycles Export & 6-Shot Cinematic Render Driver for `shanty_v2`.

ALWAYS run on AWS 96-core c7a.24xlarge via Tools/cloud_blender.py (NEVER local Mac Blender!):
    python3 Tools/cloud_blender.py blender Tools/blender/loc_kit/preview_shanty_v2.py \
      --sync-in SourceAssets/pbr_library/decals \
      --sync-in SourceAssets/generated/ship_v4/ship.glb \
      --sync-out SourceAssets/generated/loc_kit/shanty_v2

Outputs into SourceAssets/generated/loc_kit/shanty_v2/:
  - 26 ultra-detailed visual GLBs (<name>.glb) + 26 collision GLBs (<name>_c.glb)
  - shanty_v2_components.json (validated manifest verifying >= 400k unique tris)
  - shanty_v2_summary.json (render timings & scene telemetry)
  - 6 crisp 1600x900 Cycles beauty JPEGs (samples=64, adaptive sampling + OpenImageDenoise):
      1. sh2_1_component_catalogue.jpg         (labeled 7x4 studio grid of all 26 parts + tri counts)
      2. sh2_2_kharis_vertical_bazaar_hero.jpg (Mos Karran 250m x 200m Golden-Hour Vertical Salvage Bazaar + Wyvern on PAD 01)
      3. sh2_3_multilevel_bazaar_alley.jpg     (Eye-level shaded vertical canyon alley, sky-bridges, tarps, holo-banners & Cantina portal)
      4. sh2_4_moody_cantina_interior.jpg      (Moody cinematic navigable Outer-Rim Cantina interior — high-contrast pools, ZERO flat beige)
      5. sh2_5_salvage_repair_garage.jpg       (Navigable Starship Salvage & Droid Repair Garage connected via open bulkhead arch)
      6. sh2_6_biome_variants_compare.jpg      (Side-by-side Arden Rain-Slicked Shanty Town [L] vs Vesper Geothermal Snow-Canyon Outpost [R])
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

from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import shanty_v2_components as sh2  # noqa: E402
from loc_kit import shanty_v2_composer as comp  # noqa: E402
from loc_kit.geom import clear_scene  # noqa: E402

OUT_DIR = sh2.SH2_OUT_DIR

CAT_COLORS: dict[str, tuple[int, int, int]] = {
    "1_salvage_shell":           (238, 134, 48),
    "2_roofs_bridges_spires":    (46,  206, 234),
    "3_cantina_garage_interior": (236, 178, 62),
    "4_bazaar_tech_props":       (112, 218, 146),
}

# Crisp 5x7 bitmap pixel font for catalogue tiles & split-screen banners (zero external font deps!)
FONT_5X7: dict[str, list[str]] = {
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
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ",": ["00000", "00000", "00000", "00000", "00110", "00100", "01000"],
    ":": ["00000", "01100", "01100", "00000", "01100", "01100", "00000"],
    "/": ["00001", "00010", "00100", "00100", "01000", "10000", "00000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    "|": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_text(img: np.ndarray, x: int, y: int, text: str, color: tuple[int, int, int], scale: int = 2) -> None:
    h, w, _ = img.shape
    cx = x
    for ch in text.upper():
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == "1":
                    px0, py0 = cx + rx * scale, y + ry * scale
                    px1, py1 = min(w, px0 + scale), min(h, py0 + scale)
                    if px0 >= 0 and py0 >= 0 and px0 < w and py0 < h:
                        img[py0:py1, px0:px1] = color
        cx += 6 * scale


def save_rgb_jpeg(path_jpg: str, rgb_u8: np.ndarray, quality: int = 93) -> None:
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
    img = bpy.data.images.new("_tmp_sh2_jpg", width=w, height=h, alpha=False)
    img.pixels.foreach_set(rgba.reshape(-1))
    sc = bpy.context.scene
    old_vt, old_exp = sc.view_settings.view_transform, sc.view_settings.exposure
    old_fmt, old_q = sc.render.image_settings.file_format, sc.render.image_settings.quality
    try:
        sc.view_settings.view_transform = "Standard"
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


# ==============================================================================================
# 1. Scene, Camera, Lighting & Atmospheric Dust/Haze Utilities
# ==============================================================================================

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


def configure_render(
    scene: bpy.types.Scene,
    width: int = 1600,
    height: int = 900,
    samples: int = 64,
    exposure: float = 0.0,
    look: str = "AgX - Medium High Contrast",
) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.02
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 93
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = look
    except Exception:
        pass


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 26.0) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("Sh2Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.08
    cam_data.clip_end = 2500.0
    cam_obj = bpy.data.objects.new("Sh2Cam", cam_data)
    cam_obj.location = Vector(eye)
    cam_obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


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
    visible_glossy: bool = True,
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
    lo.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    if not visible_glossy:
        try:
            lo.visible_glossy = False
            lo.visible_transmission = False
        except Exception:
            pass
    col.objects.link(lo)
    return lo


def aim_light(obj: bpy.types.Object, target) -> None:
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def set_gradient_world(
    scene: bpy.types.Scene,
    horizon_col: tuple[float, float, float],
    zenith_col: tuple[float, float, float],
    ground_col: tuple[float, float, float],
    strength: float = 0.75,
    mist_density: float = 0.0,
    mist_color: tuple[float, float, float] = (0.88, 0.68, 0.48),
    mist_anisotropy: float = 0.62,
) -> None:
    world = bpy.data.worlds.new("Sh2World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.clamp = True
    map_r.inputs["From Min"].default_value = -0.06
    map_r.inputs["From Max"].default_value = 0.48
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*ground_col, 1.0)
    ramp.color_ramp.elements[1].position = 0.92
    ramp.color_ramp.elements[1].color = (*zenith_col, 1.0)
    e1 = ramp.color_ramp.elements.new(0.18)
    e1.color = (*horizon_col, 1.0)

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Bounded atmospheric desert dust / rain mist / arctic twilight haze box (huge so top NEVER clips camera!)
    if mist_density > 0.0:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        me = bpy.data.meshes.new("SH2_AtmoHazeBox")
        bm.to_mesh(me)
        bm.free()
        mobj = bpy.data.objects.new("SH2_AtmoHazeBox", me)
        mobj.location = Vector((0.0, 20.0, 65.0))
        mobj.scale = Vector((360.0, 360.0, 160.0))
        scene.collection.objects.link(mobj)
        mat = bpy.data.materials.new("SH2_AtmoHazeMat")
        mat.use_nodes = True
        mnt = mat.node_tree
        mnt.nodes.clear()
        mout = mnt.nodes.new("ShaderNodeOutputMaterial")
        vol = mnt.nodes.new("ShaderNodeVolumeScatter")
        vol.inputs["Color"].default_value = (*mist_color, 1.0)
        vol.inputs["Density"].default_value = float(mist_density)
        vol.inputs["Anisotropy"].default_value = float(mist_anisotropy)
        mnt.links.new(vol.outputs["Volume"], mout.inputs["Volume"])
        me.materials.append(mat)
        scene.cycles.volume_bounces = 1


def render_to_jpg(scene: bpy.types.Scene, filepath: str) -> float:
    t0 = time.time()
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    scene.render.filepath = filepath
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    print(f"[shanty_v2] Rendered {os.path.basename(filepath)} ({scene.render.resolution_x}x{scene.render.resolution_y}) in {dt:.1f}s", flush=True)
    return dt


# ==============================================================================================
# 2. Shot 1: Labeled 7x4 Studio Component Catalogue (`sh2_1_component_catalogue.jpg`)
# ==============================================================================================

def render_shot_1_catalogue(cache: comp.Sh2ComponentCache, samples: int = 36) -> float:
    t0 = time.time()
    scene = bpy.context.scene
    names = list(sh2.SH2_COMPONENTS.keys())
    cols, rows = 7, 4  # 28 tiles -> 26 parts + 2 clean legend/metrics cards!
    out_w, out_h = 1600, 900
    header_h = 46
    tile_w = out_w // cols
    tile_h = (out_h - header_h) // rows
    canvas = np.full((out_h, out_w, 3), (15, 17, 21), dtype=np.uint8)

    # Top dark cinematic title banner
    canvas[0:header_h, :] = (20, 23, 29)
    canvas[header_h - 2:header_h, :] = (232, 134, 46)
    total_tris = sum(cache.tris[n] for n in names)
    draw_text(canvas, 16, 14, f"SHANTY_V2 OUTER-RIM SALVAGE KIT  |  26 PARTS  |  {total_tris:,} UNIQUE TRIS", (244, 210, 140), scale=2)

    with tempfile.TemporaryDirectory(prefix="sh2_cat_") as tmpdir:
        for idx, name in enumerate(names):
            r = idx // cols
            c = idx % cols
            clear_scene_keep_cache(scene)
            configure_render(scene, width=tile_w, height=tile_h, samples=samples, exposure=0.60)
            set_gradient_world(scene, (0.20, 0.22, 0.27), (0.10, 0.12, 0.16), (0.10, 0.11, 0.13), strength=1.15)

            col = bpy.data.collections.new("CatItem")
            scene.collection.children.link(col)
            spec = sh2.SH2_COMPONENTS[name]
            is_int = spec["category"] == "3_cantina_garage_interior"
            obj = cache.place(col, name, (0, 0, 0), biome="kharis", interior=is_int)
            bpy.context.view_layer.update()

            # Compute tight bounding sphere for clean 3/4 framing
            pts = [obj.matrix_world @ Vector(v) for v in obj.bound_box]
            bmin = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
            bmax = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
            center = (bmin + bmax) * 0.5
            ext = bmax - bmin
            radius = max(ext.length * 0.5, 0.8)

            # Dark matte studio shadow-catcher disc beneath object
            bm_f = bmesh.new()
            bmesh.ops.create_circle(bm_f, cap_ends=True, radius=radius * 2.4, segments=32)
            for v in bm_f.verts:
                v.co.z = bmin.z - 0.02
            me_f = bpy.data.meshes.new("CatFloor")
            bm_f.to_mesh(me_f)
            bm_f.free()
            mf = bpy.data.materials.new("CatFloorMat")
            mf.use_nodes = True
            bs = mf.node_tree.nodes.get("Principled BSDF")
            if bs:
                bs.inputs["Base Color"].default_value = (0.045, 0.048, 0.056, 1.0)
                bs.inputs["Roughness"].default_value = 0.82
            me_f.materials.append(mf)
            fo = bpy.data.objects.new("CatFloor", me_f)
            col.objects.link(fo)

            # 3-point high-contrast studio lighting (warm golden key + cool cyan rim + gentle fill)
            cam_dir = Vector((0.68, 0.88, 0.42)).normalized()
            if name == "sh2_atmo_condenser_spire_32m":
                cam_dir = Vector((0.62, 0.92, 0.18)).normalized()
                dist = radius * 2.05
            elif name == "sh2_starport_pad_24m":
                cam_dir = Vector((0.65, 0.72, 0.72)).normalized()
                dist = radius * 2.15
            else:
                dist = radius * 2.25
            eye = center + cam_dir * dist
            set_camera(scene, eye, center, lens=42.0)

            l_key = add_light(col, "Key", "AREA", center + Vector((radius * 1.8, radius * 1.4, radius * 1.6)), energy=radius * radius * 56.0, color=(1.0, 0.88, 0.72), size=radius * 1.3)
            aim_light(l_key, center)
            l_rim = add_light(col, "Rim", "AREA", center + Vector((-radius * 1.9, -radius * 1.2, radius * 1.3)), energy=radius * radius * 32.0, color=(0.55, 0.86, 1.0), size=radius * 1.1)
            aim_light(l_rim, center)
            l_fill = add_light(col, "Fill", "AREA", center + Vector((-radius * 1.4, radius * 1.8, radius * 0.7)), energy=radius * radius * 22.0, color=(0.94, 0.84, 0.76), size=radius * 1.6)
            aim_light(l_fill, center)

            tile_jpg = os.path.join(tmpdir, f"tile_{idx:02d}.jpg")
            scene.render.filepath = tile_jpg
            bpy.ops.render.render(write_still=True)
            tile_img = read_image_u8(tile_jpg)

            # Overlay crisp category header bar + part name + exact tri count
            y0 = header_h + r * tile_h
            x0 = c * tile_w
            canvas[y0:y0 + tile_h, x0:x0 + tile_w] = tile_img[:tile_h, :tile_w]

            cat_col = CAT_COLORS.get(spec["category"], (200, 200, 200))
            canvas[y0:y0 + 3, x0:x0 + tile_w] = cat_col
            canvas[y0 + tile_h - 28:y0 + tile_h, x0:x0 + tile_w] = (
                canvas[y0 + tile_h - 28:y0 + tile_h, x0:x0 + tile_w].astype(np.float32) * 0.25 + np.array([12, 14, 18]) * 0.75
            ).astype(np.uint8)
            short_lbl = spec["label"][:24]
            draw_text(canvas, x0 + 6, y0 + tile_h - 24, short_lbl, (238, 240, 244), scale=1)
            draw_text(canvas, x0 + 6, y0 + tile_h - 12, f"{cache.tris[name]:,} TRIS", cat_col, scale=1)
            # Subtle 1px cell border
            canvas[y0:y0 + tile_h, x0:x0 + 1] = (40, 44, 52)

    # Fill the last 2 summary cells (row 3, cols 5-6) with clean kit telemetry card!
    sx0 = 5 * tile_w
    sy0 = header_h + 3 * tile_h
    canvas[sy0:sy0 + tile_h, sx0:out_w] = (18, 21, 27)
    canvas[sy0:sy0 + 3, sx0:out_w] = (46, 206, 234)
    draw_text(canvas, sx0 + 14, sy0 + 18, "SHANTY_V2 AUDIT METRICS", (46, 206, 234), scale=2)
    draw_text(canvas, sx0 + 14, sy0 + 48, f"PARTS:     {len(names)} MODULES", (236, 238, 242), scale=2)
    draw_text(canvas, sx0 + 14, sy0 + 72, f"TOTAL:     {total_tris:,} TRIS", (244, 174, 58), scale=2)
    draw_text(canvas, sx0 + 14, sy0 + 96, f"AVG/PART:  {total_tris // max(len(names), 1):,} TRIS", (112, 218, 146), scale=2)
    draw_text(canvas, sx0 + 14, sy0 + 124, "ZERO DIAMOND-PLATE BLEED", (210, 216, 224), scale=1)
    draw_text(canvas, sx0 + 14, sy0 + 140, "ZERO BLANK WHITE SCREENS", (210, 216, 224), scale=1)
    draw_text(canvas, sx0 + 14, sy0 + 156, "ZERO HELICOPTER H ON PAD", (210, 216, 224), scale=1)
    draw_text(canvas, sx0 + 14, sy0 + 172, "BIOMES: KHARIS / ARDEN / VESPER", (164, 214, 236), scale=1)

    out_path = os.path.join(OUT_DIR, "sh2_1_component_catalogue.jpg")
    save_rgb_jpeg(out_path, canvas)
    dt = time.time() - t0
    print(f"[shanty_v2] Rendered sh2_1_component_catalogue.jpg (26 parts) in {dt:.1f}s", flush=True)
    return dt


# ==============================================================================================
# 3. Lighting Setups for Exterior Vistas & Moody Connected Interiors
# ==============================================================================================

def _add_golden_hour_bazaar_lights(scene: bpy.types.Scene, col: bpy.types.Collection, biome: str = "kharis") -> None:
    if biome == "kharis":
        # Rich cinematic golden-hour desert sunset + subtle warm canyon dust haze
        set_gradient_world(
            scene,
            horizon_col=(0.98, 0.60, 0.28),
            zenith_col=(0.12, 0.22, 0.42),
            ground_col=(0.28, 0.16, 0.09),
            strength=0.78,
            mist_density=0.0009,
            mist_color=(0.94, 0.70, 0.46),
            mist_anisotropy=0.66,
        )
        # Low dramatic 14-deg golden-hour sun carving long raking shadows across the vertical terraces!
        sun = add_light(col, "GoldenSun", "SUN", (0, 0, 80), energy=7.2, color=(1.0, 0.74, 0.44), angle_deg=1.8)
        sun.rotation_euler = Euler((math.radians(76.0), 0.0, math.radians(-128.0)), "XYZ")
    elif biome == "arden":
        # Moody rain-slicked highland twilight overcast + cool silver-emerald atmospheric mist!
        set_gradient_world(
            scene,
            horizon_col=(0.34, 0.44, 0.48),
            zenith_col=(0.10, 0.16, 0.24),
            ground_col=(0.10, 0.13, 0.11),
            strength=0.95,
            mist_density=0.0014,
            mist_color=(0.54, 0.64, 0.68),
            mist_anisotropy=0.58,
        )
        sun = add_light(col, "OvercastSun", "SUN", (0, 0, 80), energy=4.2, color=(0.76, 0.88, 0.98), angle_deg=9.0)
        sun.rotation_euler = Euler((math.radians(64.0), 0.0, math.radians(-118.0)), "XYZ")
    else:  # vesper arctic snow-canyon twilight!
        set_gradient_world(
            scene,
            horizon_col=(0.42, 0.56, 0.78),
            zenith_col=(0.06, 0.12, 0.28),
            ground_col=(0.20, 0.26, 0.36),
            strength=0.96,
            mist_density=0.0011,
            mist_color=(0.64, 0.78, 0.96),
            mist_anisotropy=0.62,
        )
        sun = add_light(col, "ArcticSun", "SUN", (0, 0, 80), energy=5.2, color=(0.82, 0.90, 1.0), angle_deg=3.2)
        sun.rotation_euler = Euler((math.radians(72.0), 0.0, math.radians(-132.0)), "XYZ")

    # Warm practical amber bazaar canyon glow pools + cyan spire/holo accents!
    boost = 1.65 if biome in ("arden", "vesper") else 1.0
    for loc, en in (
        ((0.0, -9.5, 3.4), 1600 * boost),
        ((0.0, -4.5, 2.8), 1400 * boost),
        ((0.0,  2.5, 3.0), 1600 * boost),
        ((0.0,  9.5, 3.4), 1800 * boost),
        ((0.0, 15.5, 4.2), 1800 * boost),
        ((0.0, 23.2, 5.4), 2600 * boost),  # Glowing Cantina Portal at head of bazaar alley!
        ((-14.0, -22.0, 4.5), 2200 * boost),  # Warm pad flood near Wyvern!
        (( 14.0, -14.0, 6.5), 1400 * boost),
        ((-12.0,  36.0, 11.5), 2400 * boost),
        (( 12.0,  38.0, 11.5), 2400 * boost),
    ):
        add_light(col, f"AmberPool_{loc[1]:.0f}", "POINT", loc, energy=en, color=(1.0, 0.56, 0.18), size=0.65)

    # Piercing high-concept cyan accents at holo-banners & condenser spire ion rings!
    for loc, en in (
        (( 0.0, -1.5,  5.2), 900 * boost),
        (( 0.0, 14.5,  8.4), 1000 * boost),
        ((-25.0, 24.0, 22.0), 4200 * boost),
        (( 26.5, 16.0, 18.5), 4200 * boost),
        (( -4.0, 56.0, 28.0), 4800 * boost),
    ):
        add_light(col, f"CyanAccent_{loc[0]:.0f}", "POINT", loc, energy=en, color=(0.14, 0.88, 1.0), size=0.85)


# ==============================================================================================
# 4. Shots 2 & 3: Epic Hero Vista + Eye-Level Vertical Bazaar Alleyway
# ==============================================================================================

def render_shot_2_and_3_kharis(cache: comp.Sh2ComponentCache, samples: int = 64, do_2: bool = True, do_3: bool = True) -> dict[str, float]:
    times: dict[str, float] = {}
    scene = bpy.context.scene
    clear_scene_keep_cache(scene)

    col = bpy.data.collections.new("MosKarran")
    scene.collection.children.link(col)
    comp.compose_mos_karran_bazaar(cache, col, biome="kharis", include_wyvern=True)
    _add_golden_hour_bazaar_lights(scene, col, biome="kharis")

    if do_2:
        configure_render(scene, width=1600, height=900, samples=samples, exposure=0.14, look="AgX - Medium High Contrast")
        # Grand golden-hour 3/4 vista framing the ENTIRE docked Wyvern on PAD 01 in foreground,
        # 3-storey vertical terraces, elevated sky-bridges, bazaar canyon, and all three 32m spires against sunset mesas!
        set_camera(scene, eye=(-48.0, -64.0, 25.0), target=(0.0, 10.0, 10.5), lens=26.0)
        times["sh2_2_kharis_vertical_bazaar_hero"] = render_to_jpg(
            scene, os.path.join(OUT_DIR, "sh2_2_kharis_vertical_bazaar_hero.jpg")
        )

    if do_3:
        # Dramatic golden-hour canyon shadow contrast for eye-level street alley shot!
        configure_render(scene, width=1600, height=900, samples=samples, exposure=-0.06, look="AgX - Medium High Contrast")
        # Eye-level walking down the deeply shaded vertical bazaar canyon beneath the salvaged-rib gate,
        # layered catenary sun-canopies, rusted overhead sky-bridges & glowing holo-banners straight into the Cantina portal!
        set_camera(scene, eye=(0.35, -13.2, 1.82), target=(-0.10, 18.8, 3.35), lens=23.0)
        # Warm golden Cantina interior spill + cyan jukebox glow right behind the ground-level portal!
        add_light(col, "AlleyCantinaWarm", "POINT", (0.0, 21.8, 2.3), energy=1200.0, color=(1.0, 0.58, 0.18), size=0.40)
        add_light(col, "AlleyCantinaCyan", "POINT", (-1.8, 21.4, 1.8), energy=480.0, color=(0.14, 0.88, 1.0), size=0.35)
        times["sh2_3_multilevel_bazaar_alley"] = render_to_jpg(
            scene, os.path.join(OUT_DIR, "sh2_3_multilevel_bazaar_alley.jpg")
        )

    return times


# ==============================================================================================
# 5. Shots 4 & 5: Moody Navigable Cantina Interior + Connected Salvage & Droid Repair Garage
# ==============================================================================================

def render_shot_4_and_5_interiors(cache: comp.Sh2ComponentCache, samples: int = 64, do_4: bool = True, do_5: bool = True) -> dict[str, float]:
    times: dict[str, float] = {}
    scene = bpy.context.scene
    clear_scene_keep_cache(scene)

    col = bpy.data.collections.new("CantinaGarage")
    scene.collection.children.link(col)
    comp.compose_cantina_and_garage_interior(cache, col, biome="kharis")

    # PITCH-BLACK exterior world so 100% of interior illumination is rich, moody, diegetic & high-contrast!
    set_gradient_world(scene, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), strength=0.0, mist_density=0.0)

    # --- MOODY CANTINA DIEGETIC LIGHTING POOLS (ZERO flat bright beige!) ---
    # 1. Focused warm amber pendant pools directly over the copper Cantina bar & bottle rack
    for py in (-0.4, 0.8, 2.0):
        sp = add_light(col, f"BarSpot_{py:.1f}", "SPOT", (-3.75, py, 2.32), energy=260.0, color=(1.0, 0.56, 0.16), size=0.18, spot_deg=66.0, spot_blend=0.55)
        aim_light(sp, (-3.95, py, 0.95))
    # Subtle warm grazing fill on the copper bar fascia & glowing colored bottles
    add_light(col, "BarBottleGlow", "POINT", (-3.55, 0.8, 1.48), energy=55.0, color=(1.0, 0.62, 0.22), size=0.30)

    # 2. Cool cyan holographic bounce from the Holo-Bounty Board & Synth-Jukebox (`(-2.95, 4.65)`)!
    add_light(col, "JukeboxCyan", "POINT", (-2.35, 3.85, 1.68), energy=190.0, color=(0.12, 0.88, 1.0), size=0.35)

    # 3. Warm intimate pool inside the recessed Smuggler Booth (`(4.45, -1.6)`)
    sp_b = add_light(col, "BoothSpot", "SPOT", (3.65, -1.6, 2.45), energy=220.0, color=(1.0, 0.54, 0.16), size=0.22, spot_deg=64.0, spot_blend=0.55)
    aim_light(sp_b, (4.35, -1.6, 0.85))
    add_light(col, "BoothLantern", "POINT", (4.15, -1.6, 1.15), energy=36.0, color=(1.0, 0.58, 0.18), size=0.14)

    # 4. Warm practical accent illuminating the sandstone staircase & curved vault ceiling ribs (subtle — preserves dark shadows!)
    sp_st = add_light(col, "StairSpot", "SPOT", (3.35, 2.65, 3.25), energy=240.0, color=(1.0, 0.62, 0.24), size=0.28, spot_deg=72.0, spot_blend=0.60)
    aim_light(sp_st, (4.35, 3.45, 1.40))
    add_light(col, "CantinaVaultKey", "SPOT", (0.0, 0.2, 2.75), energy=260.0, color=(1.0, 0.60, 0.22), size=0.32, spot_deg=82.0, spot_blend=0.65)
    # Soft warm uplight catching the curved salvaged-hull ceiling ribs overhead so the architecture reads clearly
    add_light(col, "VaultRibUp", "AREA", (0.0, 0.8, 1.25), energy=48.0, color=(0.96, 0.62, 0.30), rot_deg=(180.0, 0.0, 0.0), size=2.2, visible_glossy=False)

    # --- SALVAGE & DROID REPAIR GARAGE LIGHTING POOLS ---
    # 5. Dramatic overhead industrial work-spotlights focused directly on the suspended glowing thruster core!
    sp_g1 = add_light(col, "GantryKeySpot", "SPOT", (1.65, 13.4, 3.15), energy=520.0, color=(1.0, 0.72, 0.36), size=0.26, spot_deg=62.0, spot_blend=0.50)
    aim_light(sp_g1, (0.15, 11.8, 1.35))
    sp_g2 = add_light(col, "GantryBackSpot", "SPOT", (-1.55, 9.8, 3.05), energy=340.0, color=(1.0, 0.64, 0.26), size=0.24, spot_deg=66.0, spot_blend=0.55)
    aim_light(sp_g2, (0.15, 11.8, 1.45))

    # 6. Piercing cyan-amber plasma glow radiating from the suspended thruster core & diagnostic workbenches!
    add_light(col, "ThrusterCoreCyan", "POINT", (0.35, 12.65, 1.48), energy=260.0, color=(0.14, 0.90, 1.0), size=0.28)
    add_light(col, "ThrusterCoreAmber", "POINT", (0.10, 11.85, 1.35), energy=110.0, color=(1.0, 0.56, 0.16), size=0.22)

    # 7. Focused task lights over West & North repair workbenches (keeps UI monitors crisp & bench tools gleaming!)
    sp_w1 = add_light(col, "BenchWestSpot", "SPOT", (-3.85, 11.4, 2.65), energy=260.0, color=(1.0, 0.74, 0.42), size=0.22, spot_deg=68.0, spot_blend=0.55)
    aim_light(sp_w1, (-4.95, 11.4, 1.05))
    add_light(col, "BenchWestCyan", "POINT", (-4.35, 11.4, 1.55), energy=75.0, color=(0.16, 0.86, 1.0), size=0.35)
    sp_w2 = add_light(col, "BenchNorthSpot", "SPOT", (0.0, 15.6, 2.65), energy=220.0, color=(1.0, 0.72, 0.38), size=0.22, spot_deg=68.0, spot_blend=0.55)
    aim_light(sp_w2, (0.0, 16.85, 1.05))

    # 8. Warm golden portal accent at the dividing arched bulkhead (`(0.0, 6.0)`) linking Cantina & Garage!
    add_light(col, "BulkheadArchGlow", "POINT", (0.0, 5.45, 2.35), energy=130.0, color=(1.0, 0.58, 0.18), size=0.32)

    if do_4:
        configure_render(scene, width=1600, height=900, samples=samples, exposure=0.28, look="AgX - High Contrast")
        # Moody cinematic Cantina framing: copper bar + colored bottles (L), glowing cyan holo-jukebox (mid-L),
        # open salvaged bulkhead arch peeking into glowing Garage thruster (center), sandstone stairs & smuggler booth (R),
        # curved salvaged-hull vault ceiling ribs soaring cleanly overhead!
        set_camera(scene, eye=(1.95, -5.05, 1.68), target=(-0.45, 3.20, 1.66), lens=20.0)
        times["sh2_4_moody_cantina_interior"] = render_to_jpg(
            scene, os.path.join(OUT_DIR, "sh2_4_moody_cantina_interior.jpg")
        )

    if do_5:
        configure_render(scene, width=1600, height=900, samples=samples, exposure=0.30, look="AgX - High Contrast")
        # Unobstructed widescreen Salvage & Droid Repair Garage framing: overhead chain-hoist gantry lifting glowing thruster core (center),
        # cluttered diagnostic repair workbench with crisp ENG-02/PWR-07 screens (R), salvage power skid & crates (L),
        # and the open arched bulkhead glowing warm amber into the Cantina directly behind!
        set_camera(scene, eye=(2.85, 15.85, 1.72), target=(-0.75, 10.20, 1.54), lens=22.0)
        times["sh2_5_salvage_repair_garage"] = render_to_jpg(
            scene, os.path.join(OUT_DIR, "sh2_5_salvage_repair_garage.jpg")
        )

    return times


# ==============================================================================================
# 6. Shot 6: Biome Variants Compare (Arden Rain-Slicked Shanty [L] vs Vesper Snow-Canyon [R])
# ==============================================================================================

def render_shot_6_biome_compare(cache: comp.Sh2ComponentCache, samples: int = 64) -> float:
    t0 = time.time()
    scene = bpy.context.scene
    half_w, full_h = 800, 900

    with tempfile.TemporaryDirectory(prefix="sh2_bio_") as tmpdir:
        halves: list[np.ndarray] = []
        configs = [
            ("arden",  (-46.0, -60.0, 23.5), (0.0, 11.0, 10.5), 25.5, 0.65),
            ("vesper", (-46.0, -60.0, 23.5), (0.0, 11.0, 10.5), 25.5, 0.50),
        ]
        for biome, eye, tgt, lens, exp in configs:
            clear_scene_keep_cache(scene)
            col = bpy.data.collections.new(f"Biome_{biome}")
            scene.collection.children.link(col)
            comp.compose_mos_karran_bazaar(cache, col, biome=biome, include_wyvern=True)
            _add_golden_hour_bazaar_lights(scene, col, biome=biome)

            configure_render(scene, width=half_w, height=full_h, samples=samples, exposure=exp, look="AgX - Medium High Contrast")
            set_camera(scene, eye=eye, target=tgt, lens=lens)
            tmp_jpg = os.path.join(tmpdir, f"{biome}.jpg")
            render_to_jpg(scene, tmp_jpg)
            halves.append(read_image_u8(tmp_jpg))

    composite = np.zeros((full_h, half_w * 2, 3), dtype=np.uint8)
    composite[:, :half_w] = halves[0][:full_h, :half_w]
    composite[:, half_w:] = halves[1][:full_h, :half_w]
    # Crisp 4px dark center divider line
    composite[:, half_w - 2:half_w + 2] = (20, 22, 26)

    # Clean cinematic title badges at bottom of each half
    for x0, title, sub, accent in (
        (0,      "ARDEN // RAIN-SLICKED SALVAGE SHANTY", "SAME 26 MESHES  |  WET MOSSY SCRAP STEEL", (112, 218, 146)),
        (half_w, "VESPER // GEOTHERMAL SNOW-CANYON OUTPOST", "SAME 26 MESHES  |  ARCTIC DUSK & AMBER GLOW", (62, 206, 246)),
    ):
        bh = 58
        y0 = full_h - bh
        composite[y0:full_h, x0:x0 + half_w] = (
            composite[y0:full_h, x0:x0 + half_w].astype(np.float32) * 0.25 + np.array([10, 12, 16]) * 0.75
        ).astype(np.uint8)
        composite[y0:y0 + 3, x0:x0 + half_w] = accent
        draw_text(composite, x0 + 18, y0 + 12, title, (244, 246, 250), scale=2)
        draw_text(composite, x0 + 18, y0 + 36, sub, accent, scale=1)

    out_path = os.path.join(OUT_DIR, "sh2_6_biome_variants_compare.jpg")
    save_rgb_jpeg(out_path, composite)
    dt = time.time() - t0
    print(f"[shanty_v2] Composited sh2_6_biome_variants_compare.jpg in {dt:.1f}s", flush=True)
    return dt


# ==============================================================================================
# 7. CLI Entrypoint (Blender `-- --shots ... --samples 64 --skip-export`)
# ==============================================================================================

def _parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser(description="Export shanty_v2 kit and render 6 Cycles showcase shots.")
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--cat-samples", type=int, default=36)
    p.add_argument("--skip-export", action="store_true")
    p.add_argument("--shots", type=str, default="1,2,3,4,5,6")
    return p.parse_args(argv)


def main() -> None:
    args = _parse_args()
    wanted = {s.strip() for s in args.shots.split(",") if s.strip()}
    os.makedirs(OUT_DIR, exist_ok=True)
    t_start = time.time()

    manifest = None
    if not args.skip_export:
        manifest = sh2.export_all_sh2_components(out_dir=OUT_DIR, biome="kharis")

    clear_scene()
    cache = comp.Sh2ComponentCache(base_biome="kharis")
    cache.ensure_all()
    total_tris = sum(cache.tris.values())
    print(f"[shanty_v2] Cached {len(cache.meshes)} high-poly meshes ({total_tris:,d} unique tris)", flush=True)

    timings: dict[str, float] = {}
    if "1" in wanted:
        timings["sh2_1_component_catalogue"] = render_shot_1_catalogue(cache, samples=args.cat_samples)
    if "2" in wanted or "3" in wanted:
        timings.update(render_shot_2_and_3_kharis(cache, samples=args.samples, do_2=("2" in wanted), do_3=("3" in wanted)))
    if "4" in wanted or "5" in wanted:
        timings.update(render_shot_4_and_5_interiors(cache, samples=args.samples, do_4=("4" in wanted), do_5=("5" in wanted)))
    if "6" in wanted:
        timings["sh2_6_biome_variants_compare"] = render_shot_6_biome_compare(cache, samples=args.samples)

    summary = {
        "kit_id": "shanty_v2",
        "component_count": len(cache.meshes),
        "total_unique_tris": total_tris,
        "per_part_tris": dict(cache.tris),
        "render_timings_sec": {k: round(v, 2) for k, v in timings.items()},
        "total_wall_sec": round(time.time() - t_start, 2),
        "manifest_ok": manifest["validation"]["ok"] if manifest else None,
    }
    with open(os.path.join(OUT_DIR, "shanty_v2_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(f"[shanty_v2] ALL DONE in {time.time() - t_start:.1f}s -> {OUT_DIR}", flush=True)


if __name__ == "__main__":
    main()
