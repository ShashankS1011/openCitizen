"""Builds, exports, and renders SpaceGame's 50-Part Tier-1 Micro-Subcomponent Library (`micro_kit`).

Usage (run on AWS 96-core worker via Tools/cloud_blender.py):
    python3 Tools/cloud_blender.py blender Tools/blender/loc_kit/preview_micro_kit.py \
      --sync-in SourceAssets/pbr_library/decals \
      --sync-out SourceAssets/generated/loc_kit/micro_kit

Outputs into SourceAssets/generated/loc_kit/micro_kit/:
  - 50 individual engineered `.glb` files (`<part_id>.glb`)
  - `micro_kit_manifest.json` (exact tri counts, vertex counts, bounds, categories, material slots)
  - `micro_1a_catalogue_1_25.jpg`  (2500x1800 crisp 5x5 sheet: Structural & Envelope 1-25)
  - `micro_1b_catalogue_26_50.jpg` (2500x1800 crisp 5x5 sheet: Mechanical, Lighting/Sensors & Interior 26-50)
  - `micro_2_hero_closeups.jpg`    (2000x1250 2x2 macro close-up studio showcase)
  - `micro_3_hierarchical_tier2_proof.jpg` (2200x1350 2x2 showcase of 4 distinct 16m Tier-2 modules
                                            assembled 100% by stamping 50-85 micro-subcomponents!)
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
from loc_kit import pbr_materials as pbr  # noqa: E402

OUT_DIR = mk.MICRO_OUT_DIR

CAT_LABELS: dict[str, tuple[str, tuple[int, int, int]]] = {
    "1_structural":       ("STRUCT",   (72,  196, 248)),
    "2_envelope":         ("ENVELOPE", (246, 174,  64)),
    "3_mechanical":       ("MECH",     (242, 108,  78)),
    "4_lighting_sensors": ("OPTICS",   (112, 232, 168)),
    "5_interior":         ("INTERIOR", (196, 152, 250)),
}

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
    "%": ["11001", "11010", "00010", "00100", "01000", "01011", "10011"],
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
    img = bpy.data.images.new("_tmp_mk_jpg", width=w, height=h, alpha=False)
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
# Studio Lighting, Camera & Scene Reset Helpers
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


def configure_cycles(scene: bpy.types.Scene, width: int, height: int, samples: int = 64, exposure: float = 0.12) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.018
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def set_studio_world(scene: bpy.types.Scene, horizon=(0.14, 0.17, 0.22), zenith=(0.06, 0.08, 0.11), ground=(0.04, 0.05, 0.06), strength: float = 0.80) -> None:
    world = bpy.data.worlds.get("MkStudioWorld")
    if world is None:
        world = bpy.data.worlds.new("MkStudioWorld")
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
    e1 = ramp.color_ramp.elements.new(0.48)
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


def _get_studio_floor_mat() -> bpy.types.Material:
    mat = bpy.data.materials.get("MK_StudioFloor")
    if mat is not None:
        return mat
    mat = bpy.data.materials.new("MK_StudioFloor")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.055, 0.062, 0.074, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.42
    bsdf.inputs["Metallic"].default_value = 0.15
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def add_studio_floor(scene: bpy.types.Scene, z: float = 0.0, size: float = 80.0, center=(0.0, 0.0)) -> bpy.types.Object:
    mesh = bpy.data.meshes.new("_studio_floor")
    hs = size * 0.5
    cx, cy = center
    mesh.from_pydata(
        [(cx - hs, cy - hs, z), (cx + hs, cy - hs, z), (cx + hs, cy + hs, z), (cx - hs, cy + hs, z)],
        [], [(0, 1, 2, 3)],
    )
    mesh.materials.append(_get_studio_floor_mat())
    obj = bpy.data.objects.new("_studio_floor", mesh)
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


def add_sun_light(scene: bpy.types.Scene, name: str, rot_deg, energy: float, color=(1.0, 0.96, 0.90), angle_deg: float = 1.6) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    scene.collection.objects.link(obj)
    return obj


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 42.0) -> bpy.types.Object:
    cd = bpy.data.cameras.new("MkCam")
    cd.lens = lens
    cd.clip_start = 0.08
    cd.clip_end = 1500.0
    cam = bpy.data.objects.new("MkCam", cd)
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def setup_3point_rig(scene: bpy.types.Scene, center: Vector, radius: float) -> None:
    """Clean high-craft 3-point studio product lighting scaled automatically to subject radius."""
    r = max(1.0, float(radius))
    pwr = (r / 2.2) ** 2
    add_area_light(scene, "KeyLight", center + Vector((-r * 2.1, -r * 2.4, r * 1.9)), center,
                   energy=760.0 * pwr, size=r * 1.6, color=(1.0, 0.96, 0.91))
    add_area_light(scene, "FillLight", center + Vector((r * 2.4, -r * 1.6, r * 1.2)), center,
                   energy=340.0 * pwr, size=r * 2.2, color=(0.76, 0.88, 1.0))
    add_area_light(scene, "RimLight", center + Vector((r * 0.6, r * 2.4, r * 1.8)), center,
                   energy=520.0 * pwr, size=r * 1.8, color=(0.86, 0.94, 1.0))
    add_area_light(scene, "TopSoftbox", center + Vector((0.0, -r * 0.2, r * 2.8)), center,
                   energy=240.0 * pwr, size=r * 2.4, color=(0.95, 0.97, 1.0))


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
# 1. Catalogue Sheets (`micro_1a_catalogue_1_25.jpg` & `micro_1b_catalogue_26_50.jpg`)
# ---------------------------------------------------------------------------
# Per-part camera angle overrides (azimuth_deg from -Y, elevation_deg, dist_mult, optional flip_x_deg)
CATALOG_CAM_OVERRIDES: dict[str, tuple[float, float, float, float]] = {
    "mk_int_ceiling_cassette": (32.0,  28.0, 1.32, 180.0),  # flip upside-down in studio so acoustic coffers & coves shine!
    "mk_light_cove_4m":        (32.0,  28.0, 1.26, 180.0),  # flip upside-down so glowing diffuser & 12 louver baffles shine!
    "mk_aero_shroud_fin_4m":   (62.0,  18.0, 1.30,   0.0),  # dramatic side-3/4 showing swept airfoil & light spine!
    "mk_corner_bumper_4m":     (45.0,  18.0, 1.30,   0.0),  # face the 45-deg elastomer shock pads & scuff ribs directly!
    "mk_maglock_deck_pit":     (28.0,  42.0, 1.34,   0.0),
    "mk_int_grate_trench_4m":  (28.0,  38.0, 1.28,   0.0),
    "mk_catwalk_grate_4m":     (32.0,  34.0, 1.30,   0.0),
    "mk_taxiway_guide_strip":  (26.0,  36.0, 1.24,   0.0),
    "mk_laser_beacon_arm":     (54.0,  22.0, 1.18,   0.0),
    "mk_pipe_elbow_manifold":  (42.0,  28.0, 1.34,   0.0),
    "mk_diag_blast_brace_4m":  (58.0,  22.0, 1.28,   0.0),
    "mk_arch_rib_knee_4m":     (28.0,  20.0, 1.30,   0.0),
    "mk_stair_flight_4m":      (52.0,  24.0, 1.34,   0.0),
    "mk_maint_balcony_4m":     (34.0,  24.0, 1.34,   0.0),
    "mk_int_ergo_chair":       (34.0,  22.0, 1.32,   0.0),
    "mk_int_tactical_console": (26.0,  26.0, 1.30,   0.0),
    "mk_int_holo_pedestal":    (30.0,  32.0, 1.32,   0.0),
    "mk_gantry_trolley_hoist": (34.0,  16.0, 1.32,   0.0),
    "mk_pendant_cage_lamp":    (30.0,  14.0, 1.32,   0.0),
}


def render_catalogue_sheet(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    specs: list[dict[str, Any]],
    out_path: str,
    sheet_title: str,
    samples: int = 40,
) -> None:
    """Renders 25 parts into a crisp 5x5 studio catalogue sheet (2500x1800) with tri counts & badges."""
    cols, rows = 5, 5
    tile_w, tile_h = 480, 316
    pad_x, pad_y = 16, 14
    header_h = 68
    sheet_w = pad_x + cols * (tile_w + pad_x)
    sheet_h = header_h + pad_y + rows * (tile_h + pad_y)

    canvas = np.full((sheet_h, sheet_w, 3), (12, 15, 20), dtype=np.uint8)
    draw_rect(canvas, 0, 0, sheet_w, header_h, (18, 23, 31))
    draw_rect(canvas, 0, header_h - 3, sheet_w, header_h, (66, 192, 244))
    draw_text(canvas, sheet_title, 24, 16, scale=3, col=(238, 244, 250))

    total_sheet_tris = sum(mk._mesh_tri_count(cache[s["id"]]) for s in specs)
    stats_str = f"{len(specs)} PARTS | {total_sheet_tris:,d} UNIQUE TRIS"
    draw_text(canvas, stats_str, sheet_w - len(stats_str) * 12 - 24, 22, scale=2, col=(112, 224, 250))

    configure_cycles(scene, width=tile_w, height=tile_h, samples=samples, exposure=0.18)
    set_studio_world(scene, horizon=(0.15, 0.18, 0.23), zenith=(0.07, 0.09, 0.13), ground=(0.04, 0.05, 0.06), strength=0.85)

    for idx, spec in enumerate(specs):
        pid = spec["id"]
        cat = spec["category"]
        cat_tag, cat_col = CAT_LABELS[cat]
        r = idx // cols
        c = idx % cols

        clear_scene_keep_cache(scene)
        az_deg, el_deg, d_mult, flip_x = CATALOG_CAM_OVERRIDES.get(pid, (30.0, 22.0, 1.32, 0.0))
        obj = mk.stamp(cache, pid, loc=(0.0, 0.0, 0.0), rot_deg=(flip_x, 0.0, 0.0))
        bpy.context.view_layer.update()
        bmin, bmax = object_world_bounds([obj])
        center = (bmin + bmax) * 0.5
        ext = bmax - bmin
        radius = max(0.35, ext.length * 0.5)

        add_studio_floor(scene, z=bmin.z - 0.015, size=max(24.0, radius * 16.0), center=(center.x, center.y))
        setup_3point_rig(scene, center, radius)

        az = math.radians(az_deg)
        el = math.radians(el_deg)
        dist = radius * 2.45 * d_mult
        eye = center + Vector((
            math.sin(az) * math.cos(el) * dist,
            -math.cos(az) * math.cos(el) * dist,
            math.sin(el) * dist,
        ))
        set_camera(scene, eye, center + Vector((0.0, 0.0, -ext.z * 0.04)), lens=46.0)
        tile_rgb = render_to_u8(scene)

        # Stamp tile onto canvas with crisp border + dark caption bar
        x0 = pad_x + c * (tile_w + pad_x)
        y0 = header_h + pad_y + r * (tile_h + pad_y)
        draw_rect(canvas, x0 - 2, y0 - 2, x0 + tile_w + 2, y0 + tile_h + 2, (36, 44, 56))
        canvas[y0:y0 + tile_h, x0:x0 + tile_w] = tile_rgb

        # Top-left category pill
        draw_rect(canvas, x0 + 6, y0 + 6, x0 + 114, y0 + 26, (14, 18, 24))
        draw_rect(canvas, x0 + 6, y0 + 6, x0 + 12, y0 + 26, cat_col)
        draw_text(canvas, cat_tag, x0 + 18, y0 + 10, scale=1, col=cat_col)

        # Top-right exact tri count badge
        tris = mk._mesh_tri_count(cache[pid])
        t_lbl = f"{tris:,d} TRIS"
        bw = len(t_lbl) * 6 + 14
        draw_rect(canvas, x0 + tile_w - bw - 6, y0 + 6, x0 + tile_w - 6, y0 + 26, (14, 18, 24))
        draw_text(canvas, t_lbl, x0 + tile_w - bw + 1, y0 + 10, scale=1, col=(236, 206, 118))

        # Bottom label ribbon with part index & exact ID
        draw_rect(canvas, x0, y0 + tile_h - 30, x0 + tile_w, y0 + tile_h, (13, 17, 23))
        draw_rect(canvas, x0, y0 + tile_h - 30, x0 + tile_w, y0 + tile_h - 28, (42, 52, 66))
        draw_text(canvas, pid, x0 + 10, y0 + tile_h - 22, scale=2, col=(236, 242, 248))

        print(f"  [cat] {pid:26s} ({tris:6,d} tris) rendered", flush=True)

    save_rgb_jpeg(out_path, canvas, quality=94)
    print(f"[preview_micro_kit] Saved catalogue sheet: {out_path}", flush=True)


# ---------------------------------------------------------------------------
# 2. Macro Hero Close-Ups (`micro_2_hero_closeups.jpg`)
# ---------------------------------------------------------------------------
def render_hero_closeups(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    out_path: str,
    samples: int = 64,
) -> None:
    """2x2 dramatic macro close-up showcase proving real AAA bolt/flange/bevel/PBR/atlas micro-craft."""
    pw, ph = 980, 580
    pad = 16
    header_h = 64
    W = pad + 2 * (pw + pad)
    H = header_h + pad + 2 * (ph + pad)
    canvas = np.full((H, W, 3), (11, 14, 19), dtype=np.uint8)
    draw_rect(canvas, 0, 0, W, header_h, (18, 22, 30))
    draw_rect(canvas, 0, header_h - 3, W, header_h, (244, 168, 56))
    draw_text(canvas, "TIER-1 MICRO-KIT MACRO CLOSE-UP CRAFT AUDIT (BOLTS / FLANGES / BEVELS / ATLASES)", 22, 20, scale=2, col=(240, 244, 248))

    configure_cycles(scene, width=pw, height=ph, samples=samples, exposure=0.14)
    set_studio_world(scene, horizon=(0.14, 0.18, 0.24), zenith=(0.06, 0.08, 0.12), ground=(0.03, 0.04, 0.05), strength=0.80)

    def _shot_mechanical():
        asm = mk.MicroAssembler(cache)
        asm.stamp("mk_warren_truss_4m", loc=(0.0, 0.65, 1.30))
        asm.stamp("mk_gusset_node_cluster", loc=(-1.95, 0.65, 0.66))
        asm.stamp("mk_hydraulic_actuator", loc=(-0.15, -0.58, 0.36), rot_deg=(0.0, -8.0, 14.0))
        asm.stamp("mk_pipe_bundle_4m", loc=(0.15, 0.10, 0.56))
        add_studio_floor(scene, z=0.0, size=40.0)
        setup_3point_rig(scene, Vector((0.0, 0.0, 0.85)), 2.8)
        set_camera(scene, (2.25, -3.15, 1.75), (-0.10, 0.05, 0.72), lens=44.0)
        return "WARREN TRUSS + HYDRAULIC ACTUATOR + TRI-PIPE VALVE MANIFOLD", asm.stats()

    def _shot_envelope():
        asm = mk.MicroAssembler(cache)
        asm.stamp("mk_armor_panel_4m", loc=(-2.0, 0.0, 0.0))
        asm.stamp("mk_hvac_louver_bay_4m", loc=(2.0, 0.12, 0.60))
        asm.stamp("mk_thermal_tile_array", loc=(0.05, -0.45, 1.48), rot_deg=(0.0, 0.0, -14.0))
        asm.stamp("mk_aero_shroud_fin_4m", loc=(-3.85, 0.0, 0.0))
        add_studio_floor(scene, z=0.0, size=40.0)
        setup_3point_rig(scene, Vector((0.0, 0.0, 1.7)), 3.6)
        set_camera(scene, (-1.85, -4.45, 2.05), (0.35, -0.05, 1.65), lens=42.0)
        return "LAYERED ARMOR PANEL + HVAC LOUVER BAY + ABLATIVE HEX TILES", asm.stats()

    def _shot_interior():
        asm = mk.MicroAssembler(cache, mat_overrides=mk.build_theme_materials("interior_clean"))
        asm.stamp("mk_int_tactical_console", loc=(-0.85, 0.55, 0.0), rot_deg=(0.0, 0.0, -18.0))
        asm.stamp("mk_int_ergo_chair", loc=(-0.55, -0.42, 0.0), rot_deg=(0.0, 0.0, 26.0))
        asm.stamp("mk_int_holo_pedestal", loc=(1.35, 0.25, 0.0))
        asm.stamp("mk_int_access_hatch", loc=(-2.55, 1.15, 0.25), rot_deg=(0.0, 0.0, -24.0))
        asm.stamp("mk_int_grate_trench_4m", loc=(0.15, -0.85, 0.02))
        add_studio_floor(scene, z=0.0, size=40.0)
        setup_3point_rig(scene, Vector((0.2, 0.2, 0.9)), 2.8)
        set_camera(scene, (-1.95, -2.85, 1.88), (0.20, 0.35, 0.78), lens=42.0)
        return "TACTICAL CONSOLE (UI ATLAS) + SCULPTED ERGO CHAIR + HOLO TABLE", asm.stats()

    def _shot_optics():
        asm = mk.MicroAssembler(cache)
        asm.stamp("mk_floodlight_bank", loc=(-1.35, -0.25, 0.0), rot_deg=(0.0, 0.0, 20.0))
        asm.stamp("mk_comms_dish_assembly", loc=(1.20, 0.45, 0.0), rot_deg=(0.0, 0.0, -24.0))
        asm.stamp("mk_holo_sign_housing", loc=(-0.25, 0.85, 1.85))
        asm.stamp("mk_pendant_cage_lamp", loc=(-1.95, 0.35, 2.55))
        asm.stamp("mk_deck_strobe_bollard", loc=(0.05, -0.78, 0.0))
        add_studio_floor(scene, z=0.0, size=40.0)
        setup_3point_rig(scene, Vector((0.0, 0.2, 1.2)), 3.2)
        set_camera(scene, (-1.95, -4.10, 1.95), (0.05, 0.30, 1.18), lens=42.0)
        return "FLOODLIGHT WIRE CAGES + PARABOLIC DISH + SIGNAGE ATLAS HOUSING", asm.stats()

    shots = [_shot_mechanical, _shot_envelope, _shot_interior, _shot_optics]
    for idx, fn in enumerate(shots):
        clear_scene_keep_cache(scene)
        label, st = fn()
        img = render_to_u8(scene)
        r, c = idx // 2, idx % 2
        x0 = pad + c * (pw + pad)
        y0 = header_h + pad + r * (ph + pad)
        draw_rect(canvas, x0 - 2, y0 - 2, x0 + pw + 2, y0 + ph + 2, (48, 58, 72))
        canvas[y0:y0 + ph, x0:x0 + pw] = img
        draw_rect(canvas, x0, y0 + ph - 36, x0 + pw, y0 + ph, (14, 18, 24))
        draw_text(canvas, label, x0 + 12, y0 + ph - 25, scale=2, col=(238, 244, 250))
        st_txt = f"{st['total_tris']:,d} TRIS"
        draw_text(canvas, st_txt, x0 + pw - len(st_txt) * 12 - 14, y0 + ph - 25, scale=2, col=(248, 198, 92))
        print(f"  [hero {idx+1}/4] {label} -> {st}", flush=True)

    save_rgb_jpeg(out_path, canvas, quality=94)
    print(f"[preview_micro_kit] Saved macro hero close-ups: {out_path}", flush=True)


# ---------------------------------------------------------------------------
# 3. THE ARCHITECTURE PROOF: 4 Distinct 16m Tier-2 Modules Assembled 100%
#    From Stamped Micro-Subcomponents (`micro_3_hierarchical_tier2_proof.jpg`)
# ---------------------------------------------------------------------------
def build_tier2_sherman_flight_deck(scene: bpy.types.Scene, cache: dict[str, bpy.types.Mesh]) -> dict[str, Any]:
    """Sherman-Style Cantilevered Flight-Deck Truss Bay (16m x 8m) — 100% stamped micro-subcomponents!"""
    ov = mk.build_theme_materials("military_sherman")
    asm = mk.MicroAssembler(cache, mat_overrides=ov)

    # 1. Ground-level structural I-beam piers + armored collar bands + gusset nodes (Z=0..4.0m)
    for x in (-6.0, -2.0, 2.0, 6.0):
        asm.stamp("mk_ibeam_column_4m", loc=(x, 2.0, 0.0))
        asm.stamp("mk_column_collar_band", loc=(x, 2.0, 2.1))
        asm.stamp("mk_gusset_node_cluster", loc=(x, 2.0, 4.1))
        # Cantilevered heavy diagonal blast braces supporting the overhanging front flight deck!
        asm.stamp("mk_diag_blast_brace_4m", loc=(x, 1.55, 0.85), rot_deg=(0.0, 0.0, 180.0))
        # Hydraulic blast-deck stabilizer actuators flanking the piers
        asm.stamp("mk_hydraulic_actuator", loc=(x, 0.15, 2.85), rot_deg=(0.0, -28.0, 90.0))

    # 2. Primary 16m Warren truss deck-support box girder grid (front, center, rear + transverse trusses!)
    for y in (-2.0, 2.0):
        asm.line("mk_warren_truss_4m", (-6.0, y, 4.15), (6.0, y, 4.15), count=4)
    for x in (-6.0, -2.0, 2.0, 6.0):
        asm.stamp("mk_warren_truss_4m", loc=(x, 0.0, 4.15), rot_deg=(0.0, 0.0, 90.0))
        asm.stamp("mk_gusset_node_cluster", loc=(x, -2.0, 4.15))

    # 3. Walkable flight-deck surface (Z=4.72m): 3D perforated grating bays, recessed mag-lock pit, taxiway strips & armored deck curbs!
    for x in (-6.0, -2.0, 2.0, 6.0):
        asm.stamp("mk_catwalk_grate_4m", loc=(x, -1.65, 4.74))
        asm.stamp("mk_catwalk_grate_4m", loc=(x, 1.65, 4.74))
        asm.stamp("mk_int_grate_trench_4m", loc=(x, 0.0, 4.74))
        asm.stamp("mk_deck_curb_edge_4m", loc=(x, -2.42, 4.74))
        asm.stamp("mk_parapet_cap_4m", loc=(x, 2.52, 4.74), rot_deg=(0.0, 0.0, 180.0))

    # Central recessed starship mag-lock anchor pit + runway taxiway guide strips + apron bollards!
    asm.stamp("mk_maglock_deck_pit", loc=(0.0, 0.0, 4.76))
    for x in (-4.8, 4.8):
        asm.stamp("mk_taxiway_guide_strip", loc=(x, 0.0, 4.74))
    for x in (-7.4, -3.2, 3.2, 7.4):
        asm.stamp("mk_deck_strobe_bollard", loc=(x, -2.18, 4.74))

    # 4. Cantilevered approach laser beacons, floodlight banks, fuel pipe manifolds & gantry hoist!
    for x in (-6.0, 6.0):
        asm.stamp("mk_laser_beacon_arm", loc=(x, -2.50, 4.25))
        asm.stamp("mk_floodlight_bank", loc=(x, 2.10, 5.65))
    asm.line("mk_pipe_bundle_4m", (-4.0, -1.35, 3.35), (4.0, -1.35, 3.35), count=3)
    asm.stamp("mk_pipe_elbow_manifold", loc=(-6.55, -0.75, 3.35))
    asm.stamp("mk_holo_sign_housing", loc=(0.0, -2.55, 3.95))
    asm.stamp("mk_gantry_trolley_hoist", loc=(2.0, -0.55, 3.55))
    asm.stamp("mk_phased_radar_panel", loc=(-6.2, 2.25, 5.72), rot_deg=(0.0, 0.0, 18.0))
    asm.stamp("mk_comms_dish_assembly", loc=(6.2, 2.25, 5.72), rot_deg=(0.0, 0.0, -22.0))

    add_studio_floor(scene, z=0.0, size=90.0)
    setup_3point_rig(scene, Vector((0.0, 0.0, 3.2)), 10.5)
    add_sun_light(scene, "DeckSun", (52, 12, -32), energy=2.6, color=(1.0, 0.94, 0.86))
    set_camera(scene, (-12.8, -14.8, 8.2), (0.0, 0.2, 3.6), lens=34.0)
    return asm.stats()


def build_tier2_skyscraper_exoskeleton(scene: bpy.types.Scene, cache: dict[str, bpy.types.Mesh]) -> dict[str, Any]:
    """High-Detail Skyscraper Exoskeleton Facade Bay (16m wide x 3 storeys / 10.8m tall) — 100% stamped!"""
    ov = mk.build_theme_materials("megacity_vesper")
    asm = mk.MicroAssembler(cache, mat_overrides=ov)

    # 3 storeys (Z=0.0, 3.6, 7.2) across 4 horizontal 4m bays (X=-6, -2, +2, +6)
    for sz in (0.0, 3.6, 7.2):
        # Swept titanium aerodynamic exoskeleton fins framing every 4m bay & heavy corner bumpers!
        for x in (-4.0, 0.0, 4.0):
            asm.stamp("mk_aero_shroud_fin_4m", loc=(x, -0.18, sz))
        for x in (-8.05, 8.05):
            asm.stamp("mk_corner_bumper_4m", loc=(x, -0.15, sz))
        # Facade bays: mix of deep-recessed canted ballistic windows, layered armor panels, HVAC louvers & storm shutters!
        for bi, x in enumerate((-6.0, -2.0, 2.0, 6.0)):
            if sz == 0.0:
                if bi in (1, 2):
                    asm.stamp("mk_blast_shutter_4m", loc=(x, 0.0, 0.15))
                else:
                    asm.stamp("mk_armor_panel_4m", loc=(x, 0.0, 0.0))
            elif sz == 3.6:
                if bi in (0, 2):
                    asm.stamp("mk_ballistic_window_4m", loc=(x, 0.0, sz + 0.55))
                    asm.stamp("mk_light_cove_4m", loc=(x, -0.22, sz + 0.22))
                elif bi == 1:
                    asm.stamp("mk_hvac_louver_bay_4m", loc=(x, 0.08, sz + 0.55))
                    asm.stamp("mk_armor_panel_4m", loc=(x, 0.24, sz))
                else:
                    asm.stamp("mk_armor_panel_4m", loc=(x, 0.0, sz))
                    asm.stamp("mk_thermal_tile_array", loc=(x, -0.24, sz + 1.80))
            else:
                if bi in (1, 3):
                    asm.stamp("mk_ballistic_window_4m", loc=(x, 0.0, sz + 0.55))
                else:
                    asm.stamp("mk_armor_panel_4m", loc=(x, 0.0, sz))
                asm.stamp("mk_light_cove_4m", loc=(x, -0.26, sz + 3.42))

    # Cantilevered facade maintenance balconies w/ safety-cage ladders at Z=3.6m & Z=7.2m!
    asm.stamp("mk_maint_balcony_4m", loc=(-2.0, -0.22, 3.60))
    asm.stamp("mk_maint_balcony_4m", loc=(6.0, -0.22, 7.20))
    # Armored cantilevered holo-signage housing & vertical conduit risers!
    asm.stamp("mk_holo_sign_housing", loc=(2.0, -0.58, 3.45))
    asm.stamp("mk_holo_sign_housing", loc=(-6.0, -0.58, 7.05))
    for sz in (0.0, 3.6, 7.2):
        asm.stamp("mk_conduit_riser_4m", loc=(7.15, -0.28, sz))
    # Crown roof parapet caps (Z=10.8m) + rooftop sensor mast, phased radar & comms dish!
    asm.line("mk_parapet_cap_4m", (-6.0, -0.15, 10.80), (6.0, -0.15, 10.80), count=4)
    asm.stamp("mk_phased_radar_panel", loc=(-4.8, 0.55, 10.80), rot_deg=(0.0, 0.0, 15.0))
    asm.stamp("mk_sensor_mast_tall", loc=(0.0, 0.55, 10.80))
    asm.stamp("mk_comms_dish_assembly", loc=(4.8, 0.55, 10.80), rot_deg=(0.0, 0.0, -18.0))
    # Ground-level safety rail apron
    asm.line("mk_safety_rail_4m", (-6.0, -1.65, 0.0), (6.0, -1.65, 0.0), count=4)

    add_studio_floor(scene, z=0.0, size=90.0)
    setup_3point_rig(scene, Vector((0.0, 0.0, 5.8)), 12.0)
    add_sun_light(scene, "SkySun", (48, 16, -28), energy=2.5, color=(0.98, 0.96, 1.0))
    set_camera(scene, (-11.8, -17.5, 7.4), (0.0, 0.0, 6.2), lens=34.0)
    return asm.stats()


def build_tier2_refinery_manifold(scene: bpy.types.Scene, cache: dict[str, bpy.types.Mesh]) -> dict[str, Any]:
    """Heavy Refinery & Cargo Manifold Tower (16m x 8m x 8.5m) — 100% stamped micro-subcomponents!"""
    ov = mk.build_theme_materials("refinery_industrial")
    asm = mk.MicroAssembler(cache, mat_overrides=ov)

    # 1. Heavy 2-tier I-beam structural frame + collar bands + gusset nodes + Warren bridge trusses
    for x in (-6.0, -2.0, 2.0, 6.0):
        for y in (-2.0, 2.0):
            asm.stamp("mk_ibeam_column_4m", loc=(x, y, 0.0))
            asm.stamp("mk_ibeam_column_4m", loc=(x, y, 4.0))
            asm.stamp("mk_gusset_node_cluster", loc=(x, y, 4.0))
    for z in (4.0, 8.0):
        asm.line("mk_warren_truss_4m", (-6.0, -2.0, z), (6.0, -2.0, z), count=4)
        asm.line("mk_warren_truss_4m", (-6.0, +2.0, z), (6.0, +2.0, z), count=4)
    # Rear industrial ribbed bulkheads & turbine exhaust bays
    for x in (-4.0, 0.0, 4.0):
        asm.stamp("mk_ribbed_bulkhead_4m", loc=(x, 2.22, 0.0))
        asm.stamp("mk_ribbed_bulkhead_4m", loc=(x, 2.22, 3.6))
    for x in (-4.0, 4.0):
        asm.stamp("mk_turbine_exhaust_unit", loc=(x, 1.95, 5.65))

    # 2. Ground & mid-deck process machinery: twin cryo sphere clusters, radiator fin banks & switchgear!
    asm.stamp("mk_cryo_sphere_cluster", loc=(-4.0, -0.2, 0.0))
    asm.stamp("mk_cryo_sphere_cluster", loc=(0.0, -0.2, 0.0))
    asm.stamp("mk_radiator_fin_bank", loc=(-4.0, -0.2, 4.60))
    asm.stamp("mk_radiator_fin_bank", loc=(0.0, -0.2, 4.60))
    asm.stamp("mk_switchgear_box", loc=(3.8, 1.82, 0.0))
    asm.stamp("mk_switchgear_box", loc=(5.3, 1.82, 0.0))

    # 3. Walkable elevated 3D grated catwalk deck (Z=4.0m) + open-riser industrial stair flight + safety rails!
    asm.line("mk_catwalk_grate_4m", (-6.0, -2.95, 4.05), (6.0, -2.95, 4.05), count=4)
    asm.line("mk_safety_rail_4m", (-6.0, -3.62, 4.05), (2.0, -3.62, 4.05), count=3)
    asm.stamp("mk_stair_flight_4m", loc=(4.85, -6.45, 0.0))

    # 4. Dense piping & power arteries: horizontal pipe bundles, 90-deg elbows & vertical conduit risers!
    asm.line("mk_pipe_bundle_4m", (-4.0, -2.18, 2.75), (4.0, -2.18, 2.75), count=3)
    asm.stamp("mk_pipe_elbow_manifold", loc=(-6.55, -1.45, 2.75))
    asm.stamp("mk_pipe_elbow_manifold", loc=(6.55, -1.45, 2.75), rot_deg=(0.0, 0.0, 90.0))
    for x in (-6.55, 6.55):
        asm.stamp("mk_conduit_riser_4m", loc=(x, 0.4, 0.0), rot_deg=(0.0, 0.0, -90.0 if x < 0 else 90.0))
        asm.stamp("mk_conduit_riser_4m", loc=(x, 0.4, 4.0), rot_deg=(0.0, 0.0, -90.0 if x < 0 else 90.0))

    # 5. Overhead bridge-crane trolley hoist, pendant cage lamps, floodlights & rooftop sensor mast!
    asm.stamp("mk_gantry_trolley_hoist", loc=(4.0, -0.35, 7.55))
    for x in (-4.0, 0.0):
        asm.stamp("mk_pendant_cage_lamp", loc=(x, -2.85, 7.45))
    asm.stamp("mk_floodlight_bank", loc=(-6.0, -2.1, 8.60))
    asm.stamp("mk_sensor_mast_tall", loc=(6.0, 2.0, 8.60))
    asm.stamp("mk_holo_sign_housing", loc=(-2.0, -2.55, 7.85))

    add_studio_floor(scene, z=0.0, size=90.0)
    setup_3point_rig(scene, Vector((0.0, 0.0, 4.4)), 12.0)
    add_sun_light(scene, "RefSun", (50, 14, -36), energy=2.5, color=(1.0, 0.90, 0.80))
    set_camera(scene, (-13.2, -16.8, 7.8), (0.2, -0.5, 4.2), lens=34.0)
    return asm.stats()


def build_tier2_interior_corridor(scene: bpy.types.Scene, cache: dict[str, bpy.types.Mesh]) -> dict[str, Any]:
    """Epic-Guide Navigable Sci-Fi Interior Corridor & Tactical Bay (12m x 6m cutaway) — 100% stamped!"""
    ov = mk.build_theme_materials("interior_clean")
    asm = mk.MicroAssembler(cache, mat_overrides=ov)

    # 1. Back wall (Y=+2.2m) and left wall (X=-6.0m): layered armor panels + Epic-guide seam-rib pillars covering every joint!
    for x in (-4.0, 0.0, 4.0):
        asm.stamp("mk_armor_panel_4m", loc=(x, 2.25, 0.0))
        asm.stamp("mk_light_cove_4m", loc=(x, 2.05, 3.42))
    for x in (-6.0, -2.0, 2.0, 6.0):
        asm.stamp("mk_int_seam_rib_pillar", loc=(x, 2.15, 0.0))

    # Left wall: open navigable octagonal pressure-door bulkhead frame (2.4m x 2.8m clear opening!)
    asm.stamp("mk_int_bulkhead_frame", loc=(-6.0, 0.0, 0.0), rot_deg=(0.0, 0.0, 90.0))
    # Right wall: recessed life-support pipe chase bay + equipment locker cabinet + seam pillars!
    asm.stamp("mk_armor_panel_4m", loc=(6.0, 0.0, 0.0), rot_deg=(0.0, 0.0, -90.0))
    asm.stamp("mk_int_pipe_chase_bay", loc=(5.72, 0.85, 0.20), rot_deg=(0.0, 0.0, -90.0))
    asm.stamp("mk_int_wall_cabinet", loc=(5.72, -1.25, 0.0), rot_deg=(0.0, 0.0, -90.0))
    asm.stamp("mk_int_seam_rib_pillar", loc=(5.90, -2.0, 0.0), rot_deg=(0.0, 0.0, -90.0))

    # Back-wall functional interior hardware: recessed maintenance access hatch, wall cabinet, ballistic viewport & switchgear!
    asm.stamp("mk_int_access_hatch", loc=(-4.0, 2.06, 0.35))
    asm.stamp("mk_int_wall_cabinet", loc=(-0.95, 1.92, 0.0))
    asm.stamp("mk_ballistic_window_4m", loc=(4.0, 2.18, 0.52))
    asm.stamp("mk_switchgear_box", loc=(-4.95, 1.92, 0.0))

    # 2. Walkable recessed 3D steel-grate floor trenches revealing glowing sub-floor coolant/power pipes!
    for x in (-4.0, 0.0, 4.0):
        asm.stamp("mk_int_grate_trench_4m", loc=(x, -0.45, 0.02))
        asm.stamp("mk_catwalk_grate_4m", loc=(x, 1.05, 0.02))
        asm.stamp("mk_catwalk_grate_4m", loc=(x, -1.95, 0.02))

    # 3. Coffered acoustic-ribbed lighted ceiling cassettes (Z=3.60m) + vaulted arch rib haunches + pendant lamps!
    for x in (-4.0, 0.0, 4.0):
        asm.stamp("mk_int_ceiling_cassette", loc=(x, 0.15, 3.60))
    for x in (-2.0, 2.0):
        asm.stamp("mk_arch_rib_knee_4m", loc=(x, 2.05, 0.0), rot_deg=(0.0, 0.0, -90.0))
    for x in (-3.2, 3.2):
        asm.stamp("mk_pendant_cage_lamp", loc=(x, -0.45, 3.55))

    # 4. Tactical command workstation (3 crisp UI atlas screens!) + sculpted matte ergonomic chairs + holo war-table!
    asm.stamp("mk_int_tactical_console", loc=(1.35, 1.05, 0.0), rot_deg=(0.0, 0.0, -24.0))
    asm.stamp("mk_int_ergo_chair", loc=(1.75, 0.05, 0.0), rot_deg=(0.0, 0.0, 12.0))
    asm.stamp("mk_int_holo_pedestal", loc=(-1.95, -0.35, 0.0))
    asm.stamp("mk_int_ergo_chair", loc=(-3.25, -0.55, 0.0), rot_deg=(0.0, 0.0, -72.0))
    asm.stamp("mk_int_ergo_chair", loc=(-1.85, 0.85, 0.0), rot_deg=(0.0, 0.0, 172.0))
    asm.stamp("mk_holo_sign_housing", loc=(-4.2, 1.95, 2.68))
    asm.stamp("mk_int_access_hatch", loc=(3.2, 2.06, 0.35))
    asm.stamp("mk_conduit_riser_4m", loc=(-5.35, 1.95, 0.0))
    asm.stamp("mk_safety_rail_4m", loc=(-4.0, -2.55, 0.0))
    asm.stamp("mk_safety_rail_4m", loc=(4.0, -2.55, 0.0))

    add_studio_floor(scene, z=0.0, size=90.0)
    # Warm interior key + cool fill lighting inside the cutaway corridor
    setup_3point_rig(scene, Vector((0.0, 0.0, 1.8)), 7.5)
    add_area_light(scene, "IntWarmFill", (0.0, -3.5, 2.8), (0.0, 1.2, 1.4), energy=950.0, size=5.0, color=(1.0, 0.95, 0.88))
    set_camera(scene, (-5.8, -7.8, 3.25), (0.4, 0.8, 1.45), lens=30.0)
    return asm.stats()


def render_hierarchical_tier2_proof(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    out_path: str,
    samples: int = 64,
) -> dict[str, Any]:
    """Renders 2x2 showcase of 4 radically different 16m Tier-2 modules built 100% by stamping micro_kit parts!"""
    pw, ph = 1080, 620
    pad = 16
    header_h = 68
    W = pad + 2 * (pw + pad)
    H = header_h + pad + 2 * (ph + pad)
    canvas = np.full((H, W, 3), (11, 14, 19), dtype=np.uint8)
    draw_rect(canvas, 0, 0, W, header_h, (18, 22, 30))
    draw_rect(canvas, 0, header_h - 3, W, header_h, (82, 228, 172))
    draw_text(canvas, "HIERARCHICAL TIER-2 PROOF: 4 DISTINCT 16M MODULES ASSEMBLED 100% FROM MICRO_KIT", 22, 20, scale=2, col=(240, 246, 252))

    configure_cycles(scene, width=pw, height=ph, samples=samples, exposure=0.14)
    set_studio_world(scene, horizon=(0.15, 0.19, 0.25), zenith=(0.06, 0.08, 0.13), ground=(0.03, 0.04, 0.05), strength=0.82)

    modules = [
        ("SHERMAN FLIGHT-DECK TRUSS BAY",        build_tier2_sherman_flight_deck),
        ("SKYSCRAPER EXOSKELETON FACADE BAY",    build_tier2_skyscraper_exoskeleton),
        ("HEAVY REFINERY + CARGO MANIFOLD TOWER",build_tier2_refinery_manifold),
        ("EPIC-GUIDE NAVIGABLE INTERIOR CORRIDOR",build_tier2_interior_corridor),
    ]
    all_stats: dict[str, Any] = {}

    for idx, (title, fn) in enumerate(modules):
        clear_scene_keep_cache(scene)
        st = fn(scene, cache)
        all_stats[title] = st
        img = render_to_u8(scene)
        r, c = idx // 2, idx % 2
        x0 = pad + c * (pw + pad)
        y0 = header_h + pad + r * (ph + pad)
        draw_rect(canvas, x0 - 2, y0 - 2, x0 + pw + 2, y0 + ph + 2, (52, 64, 78))
        canvas[y0:y0 + ph, x0:x0 + pw] = img

        draw_rect(canvas, x0, y0 + ph - 38, x0 + pw, y0 + ph, (13, 17, 23))
        draw_text(canvas, title, x0 + 14, y0 + ph - 26, scale=2, col=(240, 246, 252))
        badge = f"{st['instances']} MICRO-PARTS ({st['unique_parts']} TYPES) | {st['total_tris']:,d} TRIS"
        draw_text(canvas, badge, x0 + pw - len(badge) * 12 - 14, y0 + ph - 26, scale=2, col=(96, 236, 178))
        print(f"  [tier2 {idx+1}/4] {title} -> {st}", flush=True)

    save_rgb_jpeg(out_path, canvas, quality=94)
    print(f"[preview_micro_kit] Saved hierarchical Tier-2 proof: {out_path}", flush=True)
    return all_stats


# ---------------------------------------------------------------------------
# CLI Entry Point
# ---------------------------------------------------------------------------
def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build, export, and render SpaceGame Tier-1 Micro-Kit.")
    parser.add_argument("--samples", type=int, default=64, help="Cycles samples for hero & Tier-2 renders (default: 64).")
    parser.add_argument("--cat-samples", type=int, default=48, help="Cycles samples for 5x5 catalogue tiles (default: 48).")
    parser.add_argument("--skip-export", action="store_true", help="Skip individual GLB exports.")
    parser.add_argument("--only", choices=["all", "catalogue", "hero", "tier2"], default="all")
    args = parser.parse_args(argv)

    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    print("[preview_micro_kit] Building studio PBR theme materials & 50 hyper-detailed micro-subcomponents...", flush=True)
    theme_mats = mk.build_theme_materials("studio")
    export_dir = None if args.skip_export else OUT_DIR
    cache = mk.build_micro_kit_cache(theme_mats, export_dir=export_dir, verbose=True)

    total_tris = sum(mk._mesh_tri_count(m) for m in cache.values())
    print(f"[preview_micro_kit] Built {len(cache)} parts | {total_tris:,d} total unique tris in {time.time() - t0:.1f}s", flush=True)

    if args.only in ("all", "catalogue"):
        render_catalogue_sheet(
            scene, cache, mk.MICRO_CATALOG[:25],
            os.path.join(OUT_DIR, "micro_1a_catalogue_1_25.jpg"),
            "SPACEGAME TIER-1 MICRO-KIT CATALOGUE (1-25): STRUCTURAL & ARMORED ENVELOPE",
            samples=args.cat_samples,
        )
        render_catalogue_sheet(
            scene, cache, mk.MICRO_CATALOG[25:],
            os.path.join(OUT_DIR, "micro_1b_catalogue_26_50.jpg"),
            "SPACEGAME TIER-1 MICRO-KIT CATALOGUE (26-50): MECHANICAL, OPTICS & INTERIOR",
            samples=args.cat_samples,
        )

    if args.only in ("all", "hero"):
        render_hero_closeups(
            scene, cache,
            os.path.join(OUT_DIR, "micro_2_hero_closeups.jpg"),
            samples=args.samples,
        )

    tier2_stats = {}
    if args.only in ("all", "tier2"):
        tier2_stats = render_hierarchical_tier2_proof(
            scene, cache,
            os.path.join(OUT_DIR, "micro_3_hierarchical_tier2_proof.jpg"),
            samples=args.samples,
        )

    summary = {
        "part_count": len(cache),
        "total_unique_tris": total_tris,
        "tier2_proof_stats": tier2_stats,
        "elapsed_sec": round(time.time() - t0, 1),
    }
    with open(os.path.join(OUT_DIR, "micro_kit_render_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(f"[preview_micro_kit] ALL DONE in {summary['elapsed_sec']}s!", flush=True)


if __name__ == "__main__":
    main()
