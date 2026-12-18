"""Builds, exports, and renders SpaceGame's 24-Part Hangar GSE, Armory/Tactical & Facade Greeble Kit.

Usage (run on LIVE NVIDIA L4 GPU via Tools/cloud_gpu.py):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_micro_kit_hangar_armory.py \
      --sync-out SourceAssets/generated/loc_kit/micro_kit_hangar_armory

Outputs into SourceAssets/generated/loc_kit/micro_kit_hangar_armory/:
  - 24 individual hyper-detailed `.glb` files (`<part_id>.glb`)
  - `micro_kit_hangar_armory_manifest.json` (exact tri counts, vertex counts, bounds, categories, slots)
  - `mkh_1_catalogue_gse_armory.jpg`          (2400x1600, 96 samples, 4x3 studio catalogue of parts 1-12)
  - `mkh_2_catalogue_tactical_greebles.jpg`   (2400x1600, 96 samples, 4x3 studio catalogue of parts 13-24)
  - `mkh_3_flight_deck_and_armory_proof.jpg`  (1600x900,  96 samples, Starfighter Hangar Prep & Armory Proof w/ Wyvern V4.5)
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
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_hangar_armory as mkh  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

OUT_DIR = mkh.MICRO_HANGAR_OUT_DIR

CAT_LABELS: dict[str, tuple[str, tuple[int, int, int]]] = {
    "1_hangar_gse":      ("HANGAR GSE", (248, 178,  52)),
    "2_armory_tactical": ("ARMORY",     ( 84, 212, 252)),
    "3_facade_greebles": ("GREEBLES",   (120, 232, 152)),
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
    "=": ["00000", "00000", "11111", "00000", "11111", "00000", "00000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ",": ["00000", "00000", "00000", "00000", "00100", "00100", "01000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "|": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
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
    img = bpy.data.images.new("_tmp_mkh_jpg", width=w, height=h, alpha=False)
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
# Studio Lighting, Floor & Camera Helpers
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


def configure_cycles(scene: bpy.types.Scene, width: int, height: int, samples: int = 96, exposure: float = 0.16) -> None:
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
    horizon=(0.14, 0.17, 0.22),
    zenith=(0.06, 0.08, 0.12),
    ground=(0.035, 0.042, 0.052),
    strength: float = 0.86,
) -> None:
    world = bpy.data.worlds.get("MkhStudioWorld")
    if world is None:
        world = bpy.data.worlds.new("MkhStudioWorld")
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


def _get_floor_mat(name: str = "MKH_StudioFloor", base_col=(0.058, 0.066, 0.078), rough: float = 0.42, metal: float = 0.12) -> bpy.types.Material:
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


def add_floor(scene: bpy.types.Scene, z: float = 0.0, size: float = 80.0, center=(0.0, 0.0), mat: bpy.types.Material | None = None) -> bpy.types.Object:
    mesh = bpy.data.meshes.new("_mkh_floor")
    hs = size * 0.5
    cx, cy = center
    mesh.from_pydata(
        [(cx - hs, cy - hs, z), (cx + hs, cy - hs, z), (cx + hs, cy + hs, z), (cx - hs, cy + hs, z)],
        [], [(0, 1, 2, 3)],
    )
    mesh.materials.append(mat if mat is not None else _get_floor_mat())
    obj = bpy.data.objects.new("_mkh_floor", mesh)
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


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 44.0) -> bpy.types.Object:
    cd = bpy.data.cameras.new("MkhCam")
    cd.lens = lens
    cd.clip_start = 0.08
    cd.clip_end = 1500.0
    cam = bpy.data.objects.new("MkhCam", cd)
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def setup_studio_key_rim_rig(scene: bpy.types.Scene, center: Vector, radius: float) -> None:
    """Strong warm-neutral studio key + crisp cool rim + soft front fill for AAA hard-surface bevels."""
    r = max(1.0, float(radius))
    pwr = (r / 2.2) ** 2
    add_area_light(scene, "KeyLight", center + Vector((-r * 2.1, -r * 2.4, r * 1.9)), center,
                   energy=920.0 * pwr, size=r * 1.5, color=(1.00, 0.96, 0.90))
    add_area_light(scene, "FillLight", center + Vector((r * 2.2, -r * 1.8, r * 1.0)), center,
                   energy=460.0 * pwr, size=r * 2.2, color=(0.80, 0.90, 1.00))
    add_area_light(scene, "CoolRimLight", center + Vector((r * 0.9, r * 2.3, r * 1.9)), center,
                   energy=740.0 * pwr, size=r * 1.7, color=(0.74, 0.90, 1.00))
    add_area_light(scene, "TopSoftbox", center + Vector((0.0, -r * 0.2, r * 2.8)), center,
                   energy=280.0 * pwr, size=r * 2.3, color=(0.95, 0.98, 1.00))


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


# ---------------------------------------------------------------------------
# Per-Part Optimal 3/4 Studio Camera Framing: (az_deg from -Y, el_deg, dist_mult)
# ---------------------------------------------------------------------------
CATALOG_CAM_OVERRIDES: dict[str, tuple[float, float, float]] = {
    # Sheet 1 (Parts 1 - 12: GSE + Armory)
    "mkh_cryo_fuel_cart":            (38.0, 22.0, 1.28),
    "mkh_mobile_boarding_gantry":    (56.0, 20.0, 1.28),
    "mkh_thruster_service_cradle":   (-34.0, 20.0, 1.22),
    "mkh_hydraulic_jack_stand_pair": (26.0, 22.0, 1.22),
    "mkh_mobile_power_apu_cart":     (30.0, 20.0, 1.22),
    "mkh_ordnance_loader_pallet":    (-32.0, 24.0, 1.22),
    "mkh_magnetic_wheel_chock_rack": (-28.0, 22.0, 1.24),
    "mkh_welding_bot_arm_pedestal":  (48.0, 20.0, 1.26),
    "mkh_rifle_weapon_rack_4m":      (18.0, 14.0, 1.24),
    "mkh_eva_suit_locker_bay":       (22.0, 14.0, 1.24),
    "mkh_ammo_magazine_crate_bank":  (32.0, 26.0, 1.20),
    "mkh_tactical_briefing_wall_4m": (16.0, 14.0, 1.22),

    # Sheet 2 (Parts 13 - 24: Tactical + Exterior Facade/Rooftop Greebles)
    "mkh_deployable_cover_barricade": (24.0, 22.0, 1.22),
    "mkh_automated_point_turret":     (36.0, 20.0, 1.22),
    "mkh_field_comms_uplink_case":    (26.0, 18.0, 1.44),
    "mkh_armor_workbench_station":    (22.0, 18.0, 1.24),
    "mkh_rooftop_sensor_mast_8m":     (28.0, 14.0, 1.50),
    "mkh_facade_cooling_fin_bank_4m": (24.0, 18.0, 1.22),
    "mkh_heavy_conduit_elbow_4m":     (28.0, 18.0, 1.26),
    "mkh_rooftop_maintenance_hatch":  (34.0, 28.0, 1.22),
    "mkh_exterior_exhaust_hood_4m":   (28.0, 20.0, 1.22),
    "mkh_rooftop_solar_bank_4m":      (34.0, 26.0, 1.22),
    "mkh_building_corner_bumper_4m":  (-42.0, 16.0, 1.56),
    "mkh_facade_maintenance_davit":   (52.0, 18.0, 1.28),
}


def render_catalogue_4x3_sheet(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    specs: list[dict[str, Any]],
    title: str,
    accent_col: tuple[int, int, int],
    out_path: str,
    samples: int = 96,
) -> float:
    """Renders 12 hyper-detailed micro-parts into an exact 2400x1600 4x3 studio catalogue sheet."""
    t_start = time.time()
    cols, rows = 4, 3
    tile_w, tile_h = 585, 496
    pad_x, pad_y = 12, 12
    header_h = 64
    sheet_w = pad_x + cols * (tile_w + pad_x)          # 12 + 4*597 = 2400
    sheet_h = header_h + pad_y + rows * (tile_h + pad_y)  # 64 + 12 + 3*508 = 1600

    canvas = np.full((sheet_h, sheet_w, 3), (11, 14, 19), dtype=np.uint8)
    draw_rect(canvas, 0, 0, sheet_w, header_h, (17, 22, 30))
    draw_rect(canvas, 0, header_h - 3, sheet_w, header_h, accent_col)
    draw_text(canvas, title, 22, 20, scale=2, col=(240, 245, 250))

    sheet_tris = sum(mkh._mesh_tri_count(cache[s["id"]]) for s in specs)
    stats_str = f"{len(specs)} PARTS | {sheet_tris:,d} UNIQUE TRIS"
    draw_text(canvas, stats_str, sheet_w - len(stats_str) * 12 - 22, 20, scale=2, col=accent_col)

    configure_cycles(scene, width=tile_w, height=tile_h, samples=samples, exposure=0.18)
    set_studio_world(scene)

    for idx, spec in enumerate(specs):
        pid = spec["id"]
        cat_tag, cat_col = CAT_LABELS[spec["category"]]
        r, c = idx // cols, idx % cols

        clear_scene_keep_cache(scene)
        az_deg, el_deg, d_mult = CATALOG_CAM_OVERRIDES.get(pid, (30.0, 20.0, 1.24))
        obj = mkh.stamp(cache, pid, loc=(0.0, 0.0, 0.0))
        bpy.context.view_layer.update()
        bmin, bmax = object_world_bounds([obj])
        center = (bmin + bmax) * 0.5
        ext = bmax - bmin
        radius = max(0.45, ext.length * 0.5)

        add_floor(scene, z=bmin.z - 0.010, size=max(28.0, radius * 16.0), center=(center.x, center.y))
        setup_studio_key_rim_rig(scene, center, radius)

        az = math.radians(az_deg)
        el = math.radians(el_deg)
        dist = radius * 2.28 * d_mult
        eye = center + Vector((
            math.sin(az) * math.cos(el) * dist,
            -math.cos(az) * math.cos(el) * dist,
            math.sin(el) * dist,
        ))
        set_camera(scene, eye, center + Vector((0.0, 0.0, -ext.z * 0.03)), lens=46.0)
        tile_rgb = render_to_u8(scene)

        x0 = pad_x + c * (tile_w + pad_x)
        y0 = header_h + pad_y + r * (tile_h + pad_y)
        draw_rect(canvas, x0 - 2, y0 - 2, x0 + tile_w + 2, y0 + tile_h + 2, (38, 46, 58))
        canvas[y0:y0 + tile_h, x0:x0 + tile_w] = tile_rgb

        # Top-left category pill
        pill_w = len(cat_tag) * 6 + 22
        draw_rect(canvas, x0 + 8, y0 + 8, x0 + 8 + pill_w, y0 + 28, (13, 17, 23))
        draw_rect(canvas, x0 + 8, y0 + 8, x0 + 13, y0 + 28, cat_col)
        draw_text(canvas, cat_tag, x0 + 20, y0 + 14, scale=1, col=cat_col)

        # Top-right exact tri count badge
        tris = mkh._mesh_tri_count(cache[pid])
        t_lbl = f"{tris:,d} TRIS"
        bw = len(t_lbl) * 6 + 16
        draw_rect(canvas, x0 + tile_w - bw - 8, y0 + 8, x0 + tile_w - 8, y0 + 28, (13, 17, 23))
        draw_text(canvas, t_lbl, x0 + tile_w - bw, y0 + 14, scale=1, col=(244, 214, 122))

        # Bottom label ribbon with exact part ID & dimensions
        draw_rect(canvas, x0, y0 + tile_h - 32, x0 + tile_w, y0 + tile_h, (12, 16, 22))
        draw_rect(canvas, x0, y0 + tile_h - 32, x0 + tile_w, y0 + tile_h - 30, (44, 54, 68))
        draw_text(canvas, pid, x0 + 10, y0 + tile_h - 22, scale=1, col=(238, 244, 250))
        dim_lbl = f"{ext.x:.1f}X{ext.y:.1f}X{ext.z:.1f}M"
        draw_text(canvas, dim_lbl, x0 + tile_w - len(dim_lbl) * 6 - 10, y0 + tile_h - 22, scale=1, col=(148, 168, 192))
        print(f"  [tile {idx+1:02d}/{len(specs):02d}] {pid:32s} ({tris:6,d} tris)", flush=True)

    save_rgb_jpeg(out_path, canvas, quality=94)
    elapsed = time.time() - t_start
    print(f"[preview_mkh] Saved 4x3 catalogue ({sheet_w}x{sheet_h}) in {elapsed:.1f}s -> {out_path}", flush=True)
    return elapsed


# ---------------------------------------------------------------------------
# Real Sculpted 171k-Tri Wyvern V4.5 Loader + All 5 Deployed Landing Gear GLBs
# ---------------------------------------------------------------------------
class WyvernHangarCache:
    """Imports `SourceAssets/generated/ship_v4/ship.glb` + all 5 deployed landing gear GLBs once,
    applies clean aerospace titanium PBR (ZERO dark_metal!), and grounds at Z = 0.0."""

    def __init__(self) -> None:
        self._parts: list[tuple[bpy.types.Mesh, Matrix, list[str]]] | None = None
        self.tris: int = 0
        self.size_xyz: tuple[float, float, float] = (0.0, 0.0, 0.0)

    def _get_mat(self, slot_name: str) -> bpy.types.Material:
        key = f"MKH_Wyvern_{slot_name}"
        existing = bpy.data.materials.get(key)
        if existing is not None:
            return existing
        s = slot_name.lower().split(".")[0]
        if s == "hull_primary":
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.68, 0.72, 0.76), climate="none", climate_amount=0.0,
                wealth=0.84, wear=0.26, uv_scale=0.65, triplanar=True,
                rough_bias=-0.06, metallic_override=0.58, bump_strength=0.26,
            )
        if s in ("hull_secondary", "interior_panel"):
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.24, 0.28, 0.34), climate="none", climate_amount=0.0,
                wealth=0.80, wear=0.30, uv_scale=0.72, triplanar=True,
                rough_bias=-0.02, metallic_override=0.76, bump_strength=0.30,
            )
        if s == "hull_accent":
            return pbr.get_layered_material(
                key, "painted_steel", tint=(0.86, 0.38, 0.08), climate="none", climate_amount=0.0,
                wealth=0.84, wear=0.24, uv_scale=0.80, triplanar=True,
                rough_bias=-0.04, metallic_override=0.24, bump_strength=0.28,
            )
        if s in ("armor_dark", "hull_trim", "hull_trim_sheet", "decal_dark", "interior_dark", "machinery", "metal_dark"):
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.13, 0.15, 0.18), climate="none", climate_amount=0.0,
                wealth=0.82, wear=0.28, uv_scale=0.85, triplanar=True,
                rough_bias=0.00, metallic_override=0.84, bump_strength=0.32,
            )
        if s == "floor_grate":
            return pbr.get_layered_material(
                key, "rusty_grate", tint=(0.34, 0.37, 0.41), climate="none", climate_amount=0.0,
                wealth=0.80, wear=0.30, uv_scale=1.1, triplanar=True,
                rough_bias=0.02, metallic_override=0.82, bump_strength=0.90,
            )
        if s == "metal_bare":
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.74, 0.78, 0.82), climate="none", climate_amount=0.0,
                wealth=0.94, wear=0.14, uv_scale=1.10, triplanar=True,
                rough_bias=-0.24, metallic_override=0.94, bump_strength=0.18,
            )
        if s == "glass":
            return pbr.get_glass_material(key, tint=(0.24, 0.44, 0.56), roughness=0.04, ior=1.48)
        if s in ("seat_fabric", "rubber"):
            return pbr.get_layered_material(
                key, "canvas_tarp", tint=(0.08, 0.09, 0.10), climate="none", climate_amount=0.0,
                wealth=0.86, wear=0.20, uv_scale=2.2, triplanar=True,
                rough_bias=0.22, metallic_override=0.0, bump_strength=0.30,
            )
        if s == "hazard":
            return pbr.get_layered_material(
                key, "painted_steel", tint=(0.94, 0.64, 0.08), climate="none", climate_amount=0.0,
                wealth=0.86, wear=0.22, uv_scale=1.0, triplanar=True,
                rough_bias=0.00, metallic_override=0.18, bump_strength=0.28,
            )
        if s == "engine_glow":
            return pbr.get_emissive_material(key, (0.14, 0.88, 1.00), strength=10.0)
        if s == "light_white":
            return pbr.get_emissive_material(key, (1.00, 0.94, 0.84), strength=10.0)
        if s == "light_red":
            return pbr.get_emissive_material(key, (1.00, 0.14, 0.06), strength=10.0)
        if s == "light_green":
            return pbr.get_emissive_material(key, (0.18, 0.96, 0.40), strength=10.0)
        if s in ("screen", "display_left", "display_centre", "display_right"):
            return pbr.get_emissive_material(key, (0.14, 0.78, 0.96), strength=4.2)
        return pbr.get_layered_material(
            key, "brushed_titanium", tint=(0.36, 0.40, 0.45), climate="none", climate_amount=0.0,
            wealth=0.84, wear=0.24, uv_scale=0.80, triplanar=True,
            metallic_override=0.72, bump_strength=0.26,
        )

    def _load(self) -> list[tuple[bpy.types.Mesh, Matrix, list[str]]]:
        if self._parts is not None:
            return self._parts
        ship_dir = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4")
        primary = os.path.join(ship_dir, "ship.glb")
        if not os.path.isfile(primary):
            print(f"[preview_mkh] WARNING: missing {primary}!", flush=True)
            self._parts = []
            return self._parts

        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=primary)
        imported = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()
        mesh_objs = [o for o in imported if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0]

        for gname in (
            "part_gear_main_l.glb",
            "part_gear_main_r.glb",
            "part_gear_nose.glb",
            "part_gear_nose_foot.glb",
            "part_gear_nose_brace.glb",
        ):
            gp = os.path.join(ship_dir, gname)
            if os.path.isfile(gp):
                b_g = set(bpy.data.objects)
                bpy.ops.import_scene.gltf(filepath=gp)
                g_objs = [o for o in bpy.data.objects if o not in b_g]
                bpy.context.view_layer.update()
                imported.extend(g_objs)
                mesh_objs.extend([o for o in g_objs if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0])

        lo_x = lo_y = lo_z = 1e9
        hi_x = hi_y = hi_z = -1e9
        total_tris = 0
        parts: list[tuple[bpy.types.Mesh, Matrix, list[str]]] = []
        for o in mesh_objs:
            mw = o.matrix_world.copy()
            m = o.data
            slot_names = [mat.name if mat is not None else "default" for mat in m.materials]
            for i, sname in enumerate(slot_names):
                m.materials[i] = self._get_mat(sname)
            m.calc_loop_triangles()
            total_tris += len(m.loop_triangles)
            for v in m.vertices:
                wp = mw @ v.co
                lo_x, hi_x = min(lo_x, wp.x), max(hi_x, wp.x)
                lo_y, hi_y = min(lo_y, wp.y), max(hi_y, wp.y)
                lo_z, hi_z = min(lo_z, wp.z), max(hi_z, wp.z)
            m.use_fake_user = True
            for mat in m.materials:
                if mat is not None:
                    mat.use_fake_user = True
            parts.append((m, mw, slot_names))

        cx, cy = (lo_x + hi_x) * 0.5, (lo_y + hi_y) * 0.5
        shift = Matrix.Translation(Vector((-cx, -cy, -lo_z)))
        self._parts = [(m, shift @ mw, snames) for (m, mw, snames) in parts]
        self.tris = total_tris
        self.size_xyz = (hi_x - lo_x, hi_y - lo_y, hi_z - lo_z)
        for o in imported:
            if o.name in bpy.data.objects:
                bpy.data.objects.remove(o, do_unlink=True)
        print(
            f"[preview_mkh] Loaded Wyvern V4.5 + 5 Gear GLBs: "
            f"{len(self._parts)} meshes, {total_tris:,d} tris, "
            f"X={self.size_xyz[0]:.2f}m x Y={self.size_xyz[1]:.2f}m x Z={self.size_xyz[2]:.2f}m",
            flush=True,
        )
        return self._parts

    def place(
        self,
        collection: bpy.types.Collection,
        loc: tuple[float, float, float],
        yaw_deg: float = 0.0,
        scale: float = 1.0,
        tag: str = "WyvernV45",
    ) -> int:
        parts = self._load()
        if not parts:
            return 0
        root_m = (
            Matrix.Translation(Vector(loc))
            @ Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ").to_matrix().to_4x4()
            @ Matrix.Scale(scale, 4)
        )
        for idx, (mesh, local_m, _snames) in enumerate(parts):
            obj = bpy.data.objects.new(f"{tag}_{idx:02d}", mesh)
            obj.matrix_world = root_m @ local_m
            collection.objects.link(obj)
        return self.tris


# ---------------------------------------------------------------------------
# 3. Starfighter Hangar Prep & Armory Bay Proof (`mkh_3_flight_deck_and_armory_proof.jpg`, 1600x900)
# ---------------------------------------------------------------------------
def render_flight_deck_and_armory_proof(
    scene: bpy.types.Scene,
    cache74: dict[str, bpy.types.Mesh],
    out_path: str,
    samples: int = 96,
) -> tuple[dict[str, Any], float]:
    """Builds and renders a dramatic lived-in Starfighter Hangar Prep & Armory Bay Proof
    surrounding our real sculpted 171k-tri Wyvern V4.5 + 5 deployed landing gear GLBs!"""
    t_start = time.time()
    clear_scene_keep_cache(scene)
    configure_cycles(scene, width=1600, height=900, samples=samples, exposure=0.06)
    set_studio_world(scene, horizon=(0.04, 0.055, 0.08), zenith=(0.02, 0.028, 0.045), ground=(0.015, 0.018, 0.024), strength=0.35)

    ov = mkh.build_theme_materials("military_hangar")
    asm = mkh.MicroAssembler(cache74, mat_overrides=ov)

    # 1. REAL SCULPTED 171k-TRI WYVERN V4.5 + ALL 5 DEPLOYED LANDING GEAR GLBs!
    # In ship_v4/ship.glb, nose points along local -Y and tail along local +Y (X=18.52m, Y=22.43m, Z=6.26m).
    # Yaw = +36 deg points the sleek cockpit nose heroically toward front-right (+0.59, -0.81) in 3/4 view!
    wyvern = WyvernHangarCache()
    wyvern._load()
    wyv_yaw = +36.0
    wyv_center = (-5.2, +5.2, 0.0)
    ship_tris = wyvern.place(scene.collection, loc=wyv_center, yaw_deg=wyv_yaw, scale=1.0, tag="Wyvern_Hangar01")

    # 2. ENCLOSED HANGAR BAY ARCHITECTURAL SHELL (micro_kit.py + exterior/interior greebles — ZERO black void!)
    deck_mat = pbr.get_layered_material(
        "MKH_HangarDeckFloor", "concrete_brutalist",
        tint=(0.14, 0.155, 0.18), climate="none", climate_amount=0.0,
        wealth=0.76, wear=0.44, uv_scale=0.28, triplanar=True,
        rough_bias=-0.16, metallic_override=0.14, bump_strength=0.48,
    )
    add_floor(scene, z=0.0, size=140.0, center=(0.0, 4.0), mat=deck_mat)

    # Dark structural steel hangar roof deck enclosing Z = 11.4m (eliminates any open black sky void!)
    roof_mat = pbr.get_layered_material(
        "MKH_HangarRoofDeck", "brushed_titanium",
        tint=(0.10, 0.115, 0.14), climate="none", climate_amount=0.0,
        wealth=0.72, wear=0.38, uv_scale=0.25, triplanar=True,
        rough_bias=0.08, metallic_override=0.78, bump_strength=0.38,
    )
    add_floor(scene, z=11.45, size=90.0, center=(0.0, 4.0), mat=roof_mat)

    # Recessed walkable floor grate trenches & taxiway guide light strips framing the Wyvern apron!
    for x in (-12.0, -8.0, -4.0, 0.0, +4.0, +8.0):
        asm.stamp("mk_int_grate_trench_4m", loc=(x, -10.8, 0.02))
    for y in (-6.0, -2.0, +2.0, +6.0, +10.0, +14.0):
        asm.stamp("mk_int_grate_trench_4m", loc=(+8.2, y, 0.02), rot_deg=(0.0, 0.0, 90.0))
    for gx in (-10.5, -5.8, -1.2):
        asm.stamp("mk_taxiway_guide_strip", loc=(gx, -9.2, 0.0), rot_deg=(0.0, 0.0, 0.0))

    # Rear Hangar Bulkhead Wall (Y = +17.5m, X = -20..+16m, 11.4m tall!)
    for x in (-18.0, -14.0, -10.0, -6.0, -2.0, +2.0, +6.0, +10.0, +14.0):
        if -11.0 <= x <= 3.0:
            asm.stamp("mk_blast_shutter_4m", loc=(x, 17.2, 0.0))
            asm.stamp("mk_blast_shutter_4m", loc=(x, 17.2, 3.20))
        else:
            asm.stamp("mk_armor_panel_4m", loc=(x, 17.4, 0.0))
            asm.stamp("mk_ribbed_bulkhead_4m", loc=(x, 17.4, 3.60))
        asm.stamp("mk_ribbed_bulkhead_4m", loc=(x, 17.4, 7.20))
        asm.stamp("mk_light_cove_4m", loc=(x, 16.9, 6.85))
    for x in (-16.0, -8.0, 0.0, +8.0, +15.8):
        asm.stamp("mk_ibeam_column_4m", loc=(x, 16.8, 0.0))
        asm.stamp("mk_ibeam_column_4m", loc=(x, 16.8, 4.0))
        asm.stamp("mk_ibeam_column_4m", loc=(x, 16.8, 8.0))
        asm.stamp("mk_floodlight_bank", loc=(x, 16.2, 8.4))
    # New Facade/Industrial Greebles mounted proudly on the Hangar Back Wall & Mezzanine!
    asm.stamp("mkh_building_corner_bumper_4m", loc=(-12.4, 16.4, 0.0), rot_deg=(0.0, 0.0, 0.0))
    asm.stamp("mkh_building_corner_bumper_4m", loc=(+5.2, 16.4, 0.0), rot_deg=(0.0, 0.0, 90.0))
    asm.stamp("mkh_facade_cooling_fin_bank_4m", loc=(-14.0, 16.7, 3.8))
    asm.stamp("mkh_exterior_exhaust_hood_4m",   loc=(+10.0, 16.6, 3.9))
    asm.stamp("mkh_heavy_conduit_elbow_4m",     loc=(+14.4, 16.4, 0.0))
    # Automated Point-Defense Sentry Turret guarding the upper hangar catwalk balcony!
    asm.stamp("mk_maint_balcony_4m",            loc=(+6.0, 16.4, 4.2))
    asm.stamp("mkh_automated_point_turret",     loc=(+6.0, 15.6, 5.25), rot_deg=(0.0, 0.0, 22.0))

    # Overhead Hangar Roof Warren Trusses, Coffered Ceiling Cassettes & Bridge Crane Hoist!
    for y_tr in (-6.0, +2.0, +10.0, +16.0):
        asm.line("mk_warren_truss_4m", (-18.0, y_tr, 10.6), (+14.0, y_tr, 10.6), count=9)
    for cx in (-12.0, -4.0, +4.0, +12.0):
        for cy in (-2.0, +6.0, +14.0):
            asm.stamp("mk_int_ceiling_cassette", loc=(cx, cy, 11.15))
    asm.stamp("mk_gantry_trolley_hoist", loc=(-1.0, +2.0, 10.1))
    for px in (-10.0, -2.0, +6.0):
        for py in (-4.0, +4.0):
            asm.stamp("mk_pendant_cage_lamp", loc=(px, py, 10.2))

    # 3. RIGHT-FLANK ILLUMINATED MILITARY ARMORY & BRIEFING ALCOVE (X = +13.8m, full 11m enclosed wall!)
    for y_w in (-10.0, -6.0, -2.0, +2.0, +6.0, +10.0, +14.0):
        asm.stamp("mk_armor_panel_4m", loc=(13.8, y_w, 0.0), rot_deg=(0.0, 0.0, -90.0))
        asm.stamp("mk_ribbed_bulkhead_4m", loc=(13.8, y_w, 3.60), rot_deg=(0.0, 0.0, -90.0))
        asm.stamp("mk_ribbed_bulkhead_4m", loc=(13.8, y_w, 7.20), rot_deg=(0.0, 0.0, -90.0))
        asm.stamp("mk_catwalk_grate_4m", loc=(12.6, y_w, 3.70), rot_deg=(0.0, 0.0, -90.0))
        asm.stamp("mk_safety_rail_4m", loc=(11.9, y_w, 3.72), rot_deg=(0.0, 0.0, -90.0))
        asm.stamp("mk_light_cove_4m", loc=(12.9, y_w, 3.40), rot_deg=(0.0, 0.0, -90.0))
    for y_col in (-8.0, 0.0, +8.0, +16.0):
        asm.stamp("mk_ibeam_column_4m", loc=(13.2, y_col, 0.0))
        asm.stamp("mk_ibeam_column_4m", loc=(13.2, y_col, 4.0))
        asm.stamp("mk_ibeam_column_4m", loc=(13.2, y_col, 8.0))
    # Facade/Mezzanine Davit Crane hoisting equipment on upper armory catwalk!
    asm.stamp("mkh_facade_maintenance_davit", loc=(12.2, +9.8, 3.74), rot_deg=(0.0, 0.0, -90.0))

    # HERO ARMORY BAY WALL EQUIPMENT (facing -X directly toward the camera & Wyvern!)
    asm.stamp("mkh_rifle_weapon_rack_4m",      loc=(12.8, -1.6, 0.0), rot_deg=(0.0, 0.0, -90.0))
    asm.stamp("mkh_eva_suit_locker_bay",       loc=(12.7, +2.4, 0.0), rot_deg=(0.0, 0.0, -90.0))
    asm.stamp("mkh_tactical_briefing_wall_4m", loc=(12.8, +6.6, 0.0), rot_deg=(0.0, 0.0, -90.0))
    asm.stamp("mkh_armor_workbench_station",   loc=(12.6, -5.6, 0.0), rot_deg=(0.0, 0.0, -90.0))
    asm.stamp("mkh_ammo_magazine_crate_bank",  loc=(10.0, -5.4, 0.0), rot_deg=(0.0, 0.0, -28.0))
    asm.stamp("mkh_field_comms_uplink_case",   loc=(9.8, +1.8, 0.0), rot_deg=(0.0, 0.0, -64.0))
    asm.stamp("mkh_deployable_cover_barricade",loc=(10.2, -9.8, 0.0), rot_deg=(0.0, 0.0, -24.0))

    # 4. FLIGHT-DECK GROUND-SUPPORT EQUIPMENT SURROUNDING THE WYVERN V4.5 (ZERO clipping, 100% grounded!)
    # 1) Mobile 3.2m Crew Boarding Stairs pulled cleanly alongside Wyvern's forward cockpit flank (ZERO wing clip!)
    asm.stamp("mkh_mobile_boarding_gantry",    loc=(+2.8, +0.2, 0.0), rot_deg=(0.0, 0.0, +122.0))
    # 2) Pressurized LH2 Cryo Fuel Cart staged prominently in open central flight-deck refueling lane!
    asm.stamp("mkh_cryo_fuel_cart",            loc=(+6.0, -0.8, 0.0), rot_deg=(0.0, 0.0, -32.0))
    # 3) Mobile Auxiliary Power Unit (APU) Ground Generator Cart w/ glowing PWR-07 screen facing camera!
    asm.stamp("mkh_mobile_power_apu_cart",     loc=(+5.4, -4.4, 0.0), rot_deg=(0.0, 0.0, -30.0))
    # 4) Engine Maintenance Dolly holding the Sculpted Removed Turbine/Ion Thruster (foreground center!)
    asm.stamp("mkh_thruster_service_cradle",   loc=(-1.6, -8.0, 0.0), rot_deg=(0.0, 0.0, +32.0))
    # 5) Articulated 4-Axis Industrial Robotic Welding Arm on bolted plinth reaching toward thruster!
    asm.stamp("mkh_welding_bot_arm_pedestal",  loc=(+1.6, -7.2, 0.0), rot_deg=(0.0, 0.0, -48.0))
    # 6) Armored Ordnance/Missile Loader Pallet cleanly framed on open apron clear of taxiway strip!
    asm.stamp("mkh_ordnance_loader_pallet",    loc=(-6.8, -6.4, 0.0), rot_deg=(0.0, 0.0, -24.0))
    # 7) Heavy Tripod Aerospace Landing-Gear Hydraulic Jack Stand Pair right by the nose-gear bay!
    asm.stamp("mkh_hydraulic_jack_stand_pair", loc=(-2.8, -4.2, 0.0), rot_deg=(0.0, 0.0, +24.0))
    # 8) Flight-Deck Safety Caddy holding yellow magnetic wheel chocks & glowing orange marshalling wands!
    asm.stamp("mkh_magnetic_wheel_chock_rack", loc=(+4.0, -7.8, 0.0), rot_deg=(0.0, 0.0, -18.0))

    # 5. DRAMATIC HIGH-CONTRAST CINEMATIC HANGAR BAY LIGHTING RIG!
    add_area_light(scene, "BayKeyMain", (-5.0, -4.0, 10.6), (-3.0, +3.0, 1.5), energy=12500.0, size=6.5, color=(0.94, 0.97, 1.00))
    add_area_light(scene, "BayKeyFront", (+0.5, -14.0, 6.8), (+0.5, -4.0, 1.2), energy=5800.0, size=5.5, color=(1.00, 0.93, 0.84))
    # Focused warm armory alcove fill making the 6 pulse rifles, EVA gold visors & workbench gleam!
    add_area_light(scene, "ArmoryFillWarm", (+9.2, +0.4, 3.6), (+12.8, +0.8, 1.3), energy=4200.0, size=4.6, color=(1.00, 0.90, 0.74))
    # Dramatic cool cyan backlight rim carving out the Wyvern silhouette & boarding gantry!
    add_area_light(scene, "HangarRimCyan", (-8.0, +14.8, 8.6), (-3.0, +2.0, 2.0), energy=13500.0, size=8.0, color=(0.56, 0.82, 1.00))
    # Foreground warm mechanic worklight highlighting thruster stator blades, ordnance & welding bot!
    add_area_light(scene, "MechWorkWarm", (-4.8, -12.4, 3.4), (-1.4, -7.4, 1.0), energy=2600.0, size=2.8, color=(1.00, 0.84, 0.64))

    # Wide cinematic 3/4 establishing camera framing Wyvern cockpit nose + ALL GSE + glowing Armory!
    set_camera(scene, eye=(-11.6, -18.4, 4.9), target=(+1.6, +1.4, 2.3), lens=25.0)

    rgb = render_to_u8(scene)
    # Subtle crisp bottom technical banner (leaving 94% of the 1600x900 frame pure cinematic render!)
    st = asm.stats()
    total_tris = st["total_tris"] + ship_tris
    H, W, _ = rgb.shape
    draw_rect(rgb, 0, H - 36, W, H, (10, 14, 20))
    draw_rect(rgb, 0, H - 36, W, H - 34, (248, 178, 52))
    draw_text(rgb, "STARFIGHTER HANGAR PREP & ARMORY BAY PROOF  |  WYVERN V4.5 + MICRO_KIT + HANGAR_ARMORY KIT", 16, H - 25, scale=2, col=(238, 244, 250))
    badge = f"{total_tris:,d} TRIS ({st['unique_parts']} KIT TYPES + WYVERN)"
    draw_text(rgb, badge, W - len(badge) * 12 - 16, H - 25, scale=2, col=(248, 198, 78))

    save_rgb_jpeg(out_path, rgb, quality=94)
    elapsed = time.time() - t_start
    st["ship_tris"] = ship_tris
    st["total_scene_tris"] = total_tris
    print(f"[preview_mkh] Saved Hangar & Armory Proof (1600x900) in {elapsed:.1f}s -> {out_path} ({st})", flush=True)
    return st, elapsed


# ---------------------------------------------------------------------------
# CLI Entry Point
# ---------------------------------------------------------------------------
def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build, export, and render SpaceGame 24-Part Hangar GSE & Armory Micro-Kit.")
    parser.add_argument("--samples", type=int, default=96, help="Cycles OptiX samples for all 3 renders (default: 96).")
    parser.add_argument("--skip-export", action="store_true", help="Skip individual GLB exports.")
    parser.add_argument("--only", choices=["all", "cat1", "cat2", "proof"], default="all")
    args = parser.parse_args(argv)

    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    os.makedirs(OUT_DIR, exist_ok=True)

    print("[preview_mkh] Building 32-slot PBR materials & 24 Hangar GSE / Armory / Facade Greeble parts...", flush=True)
    export_dir = None if args.skip_export else OUT_DIR
    if args.only in ("all", "proof"):
        cache74, _mats = mkh.build_combined_hangar_cache("studio", export_hangar_dir=export_dir, verbose=True)
        hangar_cache = {spec["id"]: cache74[spec["id"]] for spec in mkh.MICRO_KIT_HANGAR_ARMORY_CATALOG}
    else:
        mats = mkh.build_theme_materials("studio")
        hangar_cache = mkh.build_hangar_armory_cache(mats, export_dir=export_dir, verbose=True)
        cache74 = hangar_cache

    build_sec = time.time() - t0
    hangar_tris = sum(mkh._mesh_tri_count(m) for m in hangar_cache.values())
    print(f"[preview_mkh] Built 24 parts ({hangar_tris:,d} unique tris) in {build_sec:.1f}s", flush=True)

    render_times: dict[str, float] = {}
    if args.only in ("all", "cat1"):
        render_times["mkh_1_catalogue_gse_armory.jpg"] = round(
            render_catalogue_4x3_sheet(
                scene, hangar_cache,
                mkh.MICRO_KIT_HANGAR_ARMORY_CATALOG[:12],
                "TIER-1 HANGAR GSE & MILITARY ARMORY MICRO-KIT (PARTS 01-12)",
                (248, 178, 52),
                os.path.join(OUT_DIR, "mkh_1_catalogue_gse_armory.jpg"),
                samples=args.samples,
            ),
            1,
        )

    if args.only in ("all", "cat2"):
        render_times["mkh_2_catalogue_tactical_greebles.jpg"] = round(
            render_catalogue_4x3_sheet(
                scene, hangar_cache,
                mkh.MICRO_KIT_HANGAR_ARMORY_CATALOG[12:],
                "TIER-1 TACTICAL GEAR & EXTERIOR FACADE/ROOFTOP GREEBLES (PARTS 13-24)",
                (84, 212, 252),
                os.path.join(OUT_DIR, "mkh_2_catalogue_tactical_greebles.jpg"),
                samples=args.samples,
            ),
            1,
        )

    proof_stats: dict[str, Any] = {}
    if args.only in ("all", "proof"):
        proof_stats, proof_sec = render_flight_deck_and_armory_proof(
            scene, cache74,
            os.path.join(OUT_DIR, "mkh_3_flight_deck_and_armory_proof.jpg"),
            samples=args.samples,
        )
        render_times["mkh_3_flight_deck_and_armory_proof.jpg"] = round(proof_sec, 1)

    summary = {
        "part_count": len(hangar_cache),
        "total_unique_tris": hangar_tris,
        "avg_tris_per_part": round(hangar_tris / max(1, len(hangar_cache)), 1),
        "build_sec": round(build_sec, 1),
        "render_times_sec": render_times,
        "proof_stats": proof_stats,
        "elapsed_sec": round(time.time() - t0, 1),
    }
    with open(os.path.join(OUT_DIR, "micro_kit_hangar_armory_render_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(f"[preview_mkh] ALL DONE in {summary['elapsed_sec']}s! Summary: {summary}", flush=True)


if __name__ == "__main__":
    main()
