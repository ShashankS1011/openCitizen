"""Builds, exports, and renders SpaceGame's 30-Part Frontier/Civic/Organic Expansion Pack (`micro_kit_frontier`).

Usage (run on LIVE NVIDIA L4 GPU via Tools/cloud_gpu.py):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_micro_kit_frontier.py \
      --sync-out SourceAssets/generated/loc_kit/micro_kit_frontier

Outputs into SourceAssets/generated/loc_kit/micro_kit_frontier/:
  - 30 individual hyper-detailed `.glb` files (`<part_id>.glb`)
  - `micro_kit_frontier_manifest.json` (exact tri counts, vertex counts, bounds, categories, slots)
  - `mkf_1_catalogue_30_parts.jpg`    (2400x1800 crisp 6x5 studio catalogue of all 30 new parts)
  - `mkf_2_macro_closeups.jpg`        (2000x1250 2x2 macro close-up craft audit)
  - `mkf_3_combined_80part_proof.jpg` (2200x1350 2x2 showcase proving 50 micro_kit + 30 frontier = 80 unified parts!)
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
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402

OUT_DIR = mkf.MICRO_FRONTIER_OUT_DIR

CAT_LABELS: dict[str, tuple[str, tuple[int, int, int]]] = {
    "1_frontier_salvage": ("FRONTIER", (244, 162,  68)),
    "2_core_civic":       ("CIVIC",    ( 76, 208, 250)),
    "3_lived_in_organic": ("ORGANIC",  (114, 232, 148)),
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
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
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
    img = bpy.data.images.new("_tmp_mkf_jpg", width=w, height=h, alpha=False)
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
    horizon=(0.16, 0.19, 0.24),
    zenith=(0.07, 0.09, 0.13),
    ground=(0.04, 0.05, 0.06),
    strength: float = 0.90,
) -> None:
    world = bpy.data.worlds.get("MkfStudioWorld")
    if world is None:
        world = bpy.data.worlds.new("MkfStudioWorld")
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


def _get_floor_mat(name: str = "MKF_StudioFloor", base_col=(0.06, 0.068, 0.080), rough: float = 0.44, metal: float = 0.10) -> bpy.types.Material:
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
    mesh = bpy.data.meshes.new("_mkf_floor")
    hs = size * 0.5
    cx, cy = center
    mesh.from_pydata(
        [(cx - hs, cy - hs, z), (cx + hs, cy - hs, z), (cx + hs, cy + hs, z), (cx - hs, cy + hs, z)],
        [], [(0, 1, 2, 3)],
    )
    mesh.materials.append(mat if mat is not None else _get_floor_mat())
    obj = bpy.data.objects.new("_mkf_floor", mesh)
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
    cd = bpy.data.cameras.new("MkfCam")
    cd.lens = lens
    cd.clip_start = 0.08
    cd.clip_end = 1500.0
    cam = bpy.data.objects.new("MkfCam", cd)
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def setup_3point_rig(scene: bpy.types.Scene, center: Vector, radius: float, warm_key: bool = True) -> None:
    r = max(1.0, float(radius))
    pwr = (r / 2.2) ** 2
    key_col = (1.0, 0.95, 0.88) if warm_key else (0.97, 0.98, 1.0)
    add_area_light(scene, "KeyLight", center + Vector((-r * 2.1, -r * 2.4, r * 1.9)), center,
                   energy=820.0 * pwr, size=r * 1.6, color=key_col)
    add_area_light(scene, "FillLight", center + Vector((r * 2.4, -r * 1.6, r * 1.2)), center,
                   energy=380.0 * pwr, size=r * 2.2, color=(0.78, 0.89, 1.0))
    add_area_light(scene, "RimLight", center + Vector((r * 0.6, r * 2.4, r * 1.8)), center,
                   energy=540.0 * pwr, size=r * 1.8, color=(0.88, 0.94, 1.0))
    add_area_light(scene, "TopSoftbox", center + Vector((0.0, -r * 0.2, r * 2.8)), center,
                   energy=260.0 * pwr, size=r * 2.4, color=(0.96, 0.98, 1.0))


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


def _split_mk_counts(asm: mk.MicroAssembler) -> tuple[int, int]:
    """Counts how many instances came from micro_kit (mk_*) vs micro_kit_frontier (mkf_*)."""
    n_mk, n_mkf = 0, 0
    for o in asm.objects:
        if not o.data:
            continue
        if o.data.name.startswith("mkf_"):
            n_mkf += 1
        else:
            n_mk += 1
    return n_mk, n_mkf


# ---------------------------------------------------------------------------
# 1. 30-Part Studio Catalogue Sheet (`mkf_1_catalogue_30_parts.jpg`, 2400x1800)
# ---------------------------------------------------------------------------
# Per-part camera angle overrides: (azimuth_deg from -Y, elevation_deg, dist_mult)
CATALOG_CAM_OVERRIDES: dict[str, tuple[float, float, float]] = {
    "mkf_adobe_arch_rib_4m":       (26.0, 18.0, 1.24),
    "mkf_salvage_nacelle_shell_4m":(38.0, 22.0, 1.24),
    "mkf_catenary_awning_4m":      (34.0, 22.0, 1.24),
    "mkf_corrugated_patch_4m":     (24.0, 16.0, 1.22),
    "mkf_shutter_window_4m":       (26.0, 18.0, 1.22),
    "mkf_stone_step_riser_4m":     (34.0, 28.0, 1.24),
    "mkf_skywalk_timber_steel_4m": (34.0, 26.0, 1.24),
    "mkf_atmo_condenser_fin_unit": (28.0, 20.0, 1.24),
    "mkf_solar_wing_panel_4m":     (32.0, 28.0, 1.22),
    "mkf_biodome_hex_rib_4m":      (48.0, 22.0, 1.26),
    "mkf_ceramic_aero_fin_4m":     (58.0, 16.0, 1.40),
    "mkf_curved_glass_bay_4m":     (28.0, 18.0, 1.24),
    "mkf_neon_blade_sign_unit":    (62.0, 16.0, 1.24),
    "mkf_street_kiosk_counter_4m": (28.0, 18.0, 1.24),
    "mkf_civic_planter_bench_4m":  (30.0, 26.0, 1.22),
    "mkf_transit_totem_holo":      (22.0, 14.0, 1.40),
    "mkf_street_lamp_arch_4m":     (64.0, 16.0, 1.38),
    "mkf_storm_drain_curb_4m":     (28.0, 34.0, 1.24),
    "mkf_glass_balustrade_4m":     (30.0, 22.0, 1.22),
    "mkf_awning_membrane_civic_4m":(38.0, 22.0, 1.24),
    "mkf_sculpted_planter_tree":   (28.0, 18.0, 1.28),
    "mkf_aeroponic_foliage_cluster":(26.0, 24.0, 1.24),
    "mkf_cantina_bar_module_4m":   (28.0, 22.0, 1.22),
    "mkf_padded_booth_table_4m":   (28.0, 26.0, 1.24),
    "mkf_crew_bunk_pod_4m":        (15.0, 14.0, 1.24),
    "mkf_strapped_cargo_cluster":  (32.0, 24.0, 1.24),
    "mkf_tool_workbench_4m":       (26.0, 20.0, 1.22),
    "mkf_cable_reel_and_hoses":    (34.0, 24.0, 1.24),
    "mkf_water_cistern_pod":       (30.0, 18.0, 1.24),
    "mkf_holo_bounty_jukebox":     (22.0, 16.0, 1.24),
}


def render_catalogue_30_sheet(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    out_path: str,
    samples: int = 64,
) -> None:
    """Renders all 30 new Frontier/Civic/Organic micro-parts into an exact 2400x1800 6x5 studio catalogue."""
    cols, rows = 6, 5
    tile_w, tile_h = 386, 332
    pad_x, pad_y = 12, 12
    header_h = 68
    sheet_w = pad_x + cols * (tile_w + pad_x)   # 12 + 6*398 = 2400
    sheet_h = header_h + pad_y + rows * (tile_h + pad_y)  # 68 + 12 + 5*344 = 1800

    canvas = np.full((sheet_h, sheet_w, 3), (12, 15, 20), dtype=np.uint8)
    draw_rect(canvas, 0, 0, sheet_w, header_h, (18, 23, 31))
    draw_rect(canvas, 0, header_h - 3, sheet_w, header_h, (244, 162, 68))
    draw_text(canvas, "SPACEGAME TIER-1 FRONTIER, CIVIC & ORGANIC EXPANSION (30 PARTS | 50->80 LIBRARY)", 22, 20, scale=2, col=(240, 245, 250))

    specs = mkf.MICRO_KIT_FRONTIER_CATALOG
    total_tris = sum(mkf._mesh_tri_count(cache[s["id"]]) for s in specs)
    stats_str = f"30 PARTS | {total_tris:,d} UNIQUE TRIS"
    draw_text(canvas, stats_str, sheet_w - len(stats_str) * 12 - 22, 22, scale=2, col=(114, 232, 148))

    configure_cycles(scene, width=tile_w, height=tile_h, samples=samples, exposure=0.18)
    set_studio_world(scene, horizon=(0.16, 0.19, 0.24), zenith=(0.07, 0.09, 0.13), ground=(0.04, 0.05, 0.06), strength=0.88)

    for idx, spec in enumerate(specs):
        pid = spec["id"]
        cat_tag, cat_col = CAT_LABELS[spec["category"]]
        r, c = idx // cols, idx % cols

        clear_scene_keep_cache(scene)
        az_deg, el_deg, d_mult = CATALOG_CAM_OVERRIDES.get(pid, (30.0, 22.0, 1.24))
        obj = mkf.stamp(cache, pid, loc=(0.0, 0.0, 0.0))
        bpy.context.view_layer.update()
        bmin, bmax = object_world_bounds([obj])
        center = (bmin + bmax) * 0.5
        ext = bmax - bmin
        radius = max(0.35, ext.length * 0.5)

        add_floor(scene, z=bmin.z - 0.012, size=max(24.0, radius * 16.0), center=(center.x, center.y))
        setup_3point_rig(scene, center, radius)

        az = math.radians(az_deg)
        el = math.radians(el_deg)
        dist = radius * 2.36 * d_mult
        eye = center + Vector((
            math.sin(az) * math.cos(el) * dist,
            -math.cos(az) * math.cos(el) * dist,
            math.sin(el) * dist,
        ))
        set_camera(scene, eye, center + Vector((0.0, 0.0, -ext.z * 0.04)), lens=46.0)
        tile_rgb = render_to_u8(scene)

        x0 = pad_x + c * (tile_w + pad_x)
        y0 = header_h + pad_y + r * (tile_h + pad_y)
        draw_rect(canvas, x0 - 2, y0 - 2, x0 + tile_w + 2, y0 + tile_h + 2, (36, 44, 56))
        canvas[y0:y0 + tile_h, x0:x0 + tile_w] = tile_rgb

        # Top-left category pill
        draw_rect(canvas, x0 + 6, y0 + 6, x0 + 82, y0 + 24, (14, 18, 24))
        draw_rect(canvas, x0 + 6, y0 + 6, x0 + 11, y0 + 24, cat_col)
        draw_text(canvas, cat_tag, x0 + 16, y0 + 10, scale=1, col=cat_col)

        # Top-right exact tri count badge
        tris = mkf._mesh_tri_count(cache[pid])
        t_lbl = f"{tris:,d} TRIS"
        bw = len(t_lbl) * 6 + 12
        draw_rect(canvas, x0 + tile_w - bw - 6, y0 + 6, x0 + tile_w - 6, y0 + 24, (14, 18, 24))
        draw_text(canvas, t_lbl, x0 + tile_w - bw, y0 + 10, scale=1, col=(238, 208, 120))

        # Bottom label ribbon with exact part ID
        draw_rect(canvas, x0, y0 + tile_h - 26, x0 + tile_w, y0 + tile_h, (13, 17, 23))
        draw_rect(canvas, x0, y0 + tile_h - 26, x0 + tile_w, y0 + tile_h - 24, (42, 52, 66))
        short_id = pid if len(pid) <= 29 else pid[:29]
        draw_text(canvas, short_id, x0 + 8, y0 + tile_h - 19, scale=1, col=(236, 242, 248))
        print(f"  [cat {idx+1:02d}/30] {pid:30s} ({tris:6,d} tris)", flush=True)

    save_rgb_jpeg(out_path, canvas, quality=94)
    print(f"[preview_mkf] Saved 6x5 catalogue ({sheet_w}x{sheet_h}): {out_path}", flush=True)


# ---------------------------------------------------------------------------
# 2. Macro Close-Up Craft Audit (`mkf_2_macro_closeups.jpg`, 2000x1250)
# ---------------------------------------------------------------------------
def render_macro_closeups(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    out_path: str,
    samples: int = 96,
) -> None:
    """2x2 dramatic macro close-up audit inspecting botanical leaves, furniture upholstery, catenary cloth & neon atlases."""
    pw, ph = 976, 570
    pad = 16
    header_h = 62
    W = pad + 2 * (pw + pad)          # 2000
    H = header_h + pad + 2 * (ph + pad)  # 1250

    canvas = np.full((H, W, 3), (11, 14, 19), dtype=np.uint8)
    draw_rect(canvas, 0, 0, W, header_h, (18, 22, 30))
    draw_rect(canvas, 0, header_h - 3, W, header_h, (244, 168, 56))
    draw_text(canvas, "TIER-1 FRONTIER/CIVIC/ORGANIC MACRO CLOSE-UP AUDIT (LEAVES / CLOTH / CANTINA / NEON)", 20, 20, scale=2, col=(240, 244, 248))

    configure_cycles(scene, width=pw, height=ph, samples=samples, exposure=0.16)
    set_studio_world(scene, horizon=(0.15, 0.18, 0.24), zenith=(0.06, 0.08, 0.12), ground=(0.03, 0.04, 0.05), strength=0.85)

    def _shot_botanical():
        ov = mkf.build_theme_materials("megacity_civic")
        asm = mkf.MicroAssembler(cache, mat_overrides=ov)
        asm.stamp("mkf_sculpted_planter_tree", loc=(-1.25, 0.45, 0.0), rot_deg=(0.0, 0.0, 24.0))
        asm.stamp("mkf_civic_planter_bench_4m", loc=(1.45, 0.65, 0.0), rot_deg=(0.0, 0.0, -18.0))
        asm.stamp("mkf_aeroponic_foliage_cluster", loc=(0.55, -0.82, 0.0), rot_deg=(0.0, 0.0, 12.0))
        asm.stamp("mkf_glass_balustrade_4m", loc=(0.10, 1.95, 0.0))
        add_floor(scene, z=0.0, size=48.0, mat=_get_floor_mat("MKF_CivicFloor", (0.12, 0.13, 0.15), 0.38, 0.05))
        setup_3point_rig(scene, Vector((0.1, 0.2, 1.5)), 3.8)
        add_sun_light(scene, "BotSun", (46, 12, -28), energy=2.2, color=(1.0, 0.96, 0.88))
        set_camera(scene, (-2.35, -4.35, 2.25), (0.05, 0.30, 1.42), lens=38.0)
        return "SCULPTED PLAZA TREE + CIVIC PLANTER BENCH + AEROPONIC POD", asm.stats()

    def _shot_cantina():
        ov = mkf.build_theme_materials("frontier_arid")
        asm = mkf.MicroAssembler(cache, mat_overrides=ov)
        asm.stamp("mkf_cantina_bar_module_4m", loc=(-0.35, 0.95, 0.0), rot_deg=(0.0, 0.0, -10.0))
        asm.stamp("mkf_padded_booth_table_4m", loc=(2.55, 0.35, 0.0), rot_deg=(0.0, 0.0, -34.0))
        asm.stamp("mkf_holo_bounty_jukebox", loc=(-2.65, 0.45, 0.0), rot_deg=(0.0, 0.0, 28.0))
        add_floor(scene, z=0.0, size=48.0, mat=_get_floor_mat("MKF_CantinaFloor", (0.09, 0.075, 0.065), 0.55, 0.04))
        setup_3point_rig(scene, Vector((0.0, 0.5, 1.2)), 4.4, warm_key=True)
        add_area_light(scene, "CantinaAmber", (-0.6, -1.8, 2.5), (0.0, 0.6, 1.0), energy=480.0, size=2.6, color=(1.0, 0.82, 0.58))
        set_camera(scene, (-1.45, -4.85, 1.88), (-0.05, 0.55, 1.02), lens=34.0)
        return "CANTINA BAR + PADDED BOOTH (DATAPAD) + HOLO BOUNTY JUKEBOX", asm.stats()

    def _shot_frontier_arch():
        ov = mkf.build_theme_materials("frontier_arid")
        asm = mkf.MicroAssembler(cache, mat_overrides=ov)
        asm.stamp("mkf_adobe_arch_rib_4m", loc=(0.0, 1.05, 0.0))
        asm.stamp("mkf_catenary_awning_4m", loc=(0.0, -0.25, 0.0))
        asm.stamp("mkf_salvage_nacelle_shell_4m", loc=(3.65, 0.55, 0.0), rot_deg=(0.0, 0.0, -24.0))
        asm.stamp("mkf_stone_step_riser_4m", loc=(-3.55, 0.45, 0.0), rot_deg=(0.0, 0.0, 18.0))
        add_floor(scene, z=0.0, size=54.0, mat=_get_floor_mat("MKF_SandFloor", (0.16, 0.13, 0.10), 0.78, 0.0))
        setup_3point_rig(scene, Vector((0.6, 0.4, 1.7)), 4.8, warm_key=True)
        add_sun_light(scene, "DesertSun", (42, 18, -36), energy=2.8, color=(1.0, 0.92, 0.78))
        set_camera(scene, (-3.15, -5.25, 2.35), (0.65, 0.45, 1.55), lens=38.0)
        return "CATENARY AWNING + SUBD ADOBE ARCH + SALVAGE NACELLE VAULT", asm.stats()

    def _shot_street_kiosk():
        ov = mkf.build_theme_materials("megacity_civic")
        asm = mkf.MicroAssembler(cache, mat_overrides=ov)
        asm.stamp("mkf_street_kiosk_counter_4m", loc=(-0.45, 0.45, 0.0), rot_deg=(0.0, 0.0, -10.0))
        asm.stamp("mkf_neon_blade_sign_unit", loc=(2.15, 0.95, 1.05), rot_deg=(0.0, 0.0, -16.0))
        asm.stamp("mkf_strapped_cargo_cluster", loc=(2.05, -0.35, 0.0), rot_deg=(0.0, 0.0, -22.0))
        asm.stamp("mkf_transit_totem_holo", loc=(-3.05, 0.10, 0.0), rot_deg=(0.0, 0.0, 22.0))
        add_floor(scene, z=0.0, size=50.0, mat=_get_floor_mat("MKF_StreetFloor", (0.07, 0.08, 0.10), 0.36, 0.10))
        setup_3point_rig(scene, Vector((0.0, 0.3, 1.4)), 4.2, warm_key=False)
        set_camera(scene, (-2.65, -4.65, 2.05), (0.20, 0.35, 1.32), lens=38.0)
        return "STREET KIOSK (UI ATLAS) + NEON BLADE SIGN + CARGO CLUSTER", asm.stats()

    shots = [_shot_botanical, _shot_cantina, _shot_frontier_arch, _shot_street_kiosk]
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
        draw_text(canvas, st_txt, x0 + pw - len(st_txt) * 12 - 12, y0 + ph - 25, scale=2, col=(248, 198, 92))
        print(f"  [macro {idx+1}/4] {label} -> {st}", flush=True)

    save_rgb_jpeg(out_path, canvas, quality=94)
    print(f"[preview_mkf] Saved macro close-ups ({W}x{H}): {out_path}", flush=True)


# ---------------------------------------------------------------------------
# 3. COMBINED 80-PART PROOF (`mkf_3_combined_80part_proof.jpg`, 2200x1350)
#    Proves micro_kit.py (50) + micro_kit_frontier.py (30) = 80 Unified Parts!
# ---------------------------------------------------------------------------
def build_scene_outer_rim_cantina(scene: bpy.types.Scene, cache: dict[str, bpy.types.Mesh]) -> tuple[dict[str, Any], int, int]:
    """Scene 1: Outer-Rim Cantina Corner combining Frontier adobe/cantina/awning + Industrial pipes/beams/grates!"""
    ov = mkf.build_theme_materials("frontier_arid")
    asm = mkf.MicroAssembler(cache, mat_overrides=ov)

    # Frontier + Salvage architecture shell (L-shaped cantina corner)
    asm.stamp("mkf_adobe_arch_rib_4m", loc=(-2.0, 3.2, 0.0))
    asm.stamp("mkf_shutter_window_4m", loc=(2.0, 3.2, 0.0))
    asm.stamp("mkf_corrugated_patch_4m", loc=(5.2, 1.4, 0.0), rot_deg=(0.0, 0.0, -90.0))
    asm.stamp("mkf_corrugated_patch_4m", loc=(-5.2, 1.4, 0.0), rot_deg=(0.0, 0.0, 90.0))
    # Overhead salvaged starship nacelle vault roof + draped woven catenary awning!
    asm.stamp("mkf_salvage_nacelle_shell_4m", loc=(2.0, 2.2, 3.10))
    asm.stamp("mkf_catenary_awning_4m", loc=(-2.0, 1.75, 0.40))

    # Original micro_kit.py industrial reinforcement skeleton, plumbing, floor trench & lighting!
    asm.stamp("mk_ibeam_column_4m", loc=(-4.3, 3.1, 0.0))
    asm.stamp("mk_ibeam_column_4m", loc=(4.3, 3.1, 0.0))
    asm.stamp("mk_pipe_bundle_4m", loc=(2.0, 2.95, 2.75))
    asm.stamp("mk_conduit_riser_4m", loc=(4.85, 2.85, 0.0))
    asm.stamp("mk_int_grate_trench_4m", loc=(0.0, -1.55, 0.02))
    asm.stamp("mk_pendant_cage_lamp", loc=(-0.8, 0.65, 3.55))
    asm.stamp("mk_pendant_cage_lamp", loc=(2.2, 0.65, 3.55))
    asm.stamp("mk_holo_sign_housing", loc=(-2.0, 2.72, 3.42))
    asm.stamp("mk_switchgear_box", loc=(-4.75, 2.2, 0.0), rot_deg=(0.0, 0.0, 90.0))

    # Lived-in Cantina interior & outdoor patio props!
    asm.stamp("mkf_cantina_bar_module_4m", loc=(-0.85, 0.95, 0.0))
    asm.stamp("mkf_padded_booth_table_4m", loc=(2.95, 1.35, 0.0), rot_deg=(0.0, 0.0, -24.0))
    asm.stamp("mkf_holo_bounty_jukebox", loc=(-3.85, 1.65, 0.0), rot_deg=(0.0, 0.0, 28.0))
    asm.stamp("mkf_stone_step_riser_4m", loc=(-5.8, -1.8, 0.0), rot_deg=(0.0, 0.0, 18.0))
    asm.stamp("mkf_atmo_condenser_fin_unit", loc=(5.85, -1.35, 0.0))
    asm.stamp("mkf_water_cistern_pod", loc=(5.85, 3.35, 0.0))
    asm.stamp("mkf_strapped_cargo_cluster", loc=(-3.35, -2.25, 0.0), rot_deg=(0.0, 0.0, 16.0))

    add_floor(scene, z=0.0, size=90.0, mat=_get_floor_mat("MKF_DesertDeck", (0.15, 0.12, 0.095), 0.72, 0.0))
    setup_3point_rig(scene, Vector((0.2, 0.8, 2.2)), 8.2, warm_key=True)
    add_sun_light(scene, "CantinaSun", (44, 16, -34), energy=2.6, color=(1.0, 0.90, 0.74))
    set_camera(scene, (-6.8, -8.2, 4.15), (0.3, 1.1, 1.55), lens=32.0)
    n_mk, n_mkf = _split_mk_counts(asm)
    return asm.stats(), n_mk, n_mkf


def build_scene_neon_street_plaza(scene: bpy.types.Scene, cache: dict[str, bpy.types.Mesh]) -> tuple[dict[str, Any], int, int]:
    """Scene 2: Bustling Neon Street Kiosk Plaza combining Civic ceramic/glass/kiosk/trees + Megacity exoskeleton!"""
    ov = mkf.build_theme_materials("megacity_civic")
    asm = mkf.MicroAssembler(cache, mat_overrides=ov)

    # Background sleek corporate storefront arcade (ground + 2nd storey balcony!)
    for x in (-4.0, 0.0, 4.0):
        asm.stamp("mkf_curved_glass_bay_4m", loc=(x, 3.4, 0.0))
        asm.stamp("mk_ballistic_window_4m", loc=(x, 3.55, 3.85))
        asm.stamp("mk_light_cove_4m", loc=(x, 3.25, 3.48))
        asm.stamp("mkf_glass_balustrade_4m", loc=(x, 2.25, 3.45))
    for x in (-6.0, -2.0, 2.0, 6.0):
        asm.stamp("mkf_ceramic_aero_fin_4m", loc=(x, 3.25, 0.0))
        asm.stamp("mkf_ceramic_aero_fin_4m", loc=(x, 3.25, 3.60))
    asm.stamp("mk_maint_balcony_4m", loc=(4.0, 3.20, 3.55))
    asm.stamp("mk_parapet_cap_4m", loc=(-4.0, 3.45, 7.20))
    asm.stamp("mk_parapet_cap_4m", loc=(0.0, 3.45, 7.20))
    asm.stamp("mk_parapet_cap_4m", loc=(4.0, 3.45, 7.20))
    asm.stamp("mk_holo_sign_housing", loc=(0.0, 2.95, 6.65))

    # Projecting double-sided neon blade signs + civic PTFE shade-sail wing + street lamps!
    asm.stamp("mkf_neon_blade_sign_unit", loc=(-2.0, 2.25, 3.25))
    asm.stamp("mkf_neon_blade_sign_unit", loc=(2.0, 2.25, 3.25))
    asm.stamp("mkf_awning_membrane_civic_4m", loc=(4.2, -0.35, 0.0), rot_deg=(0.0, 0.0, -12.0))
    asm.stamp("mkf_street_lamp_arch_4m", loc=(-5.8, -1.6, 0.0), rot_deg=(0.0, 0.0, -16.0))
    asm.stamp("mkf_street_lamp_arch_4m", loc=(5.8, -1.6, 0.0), rot_deg=(0.0, 0.0, 16.0))

    # Foreground bustling plaza sidewalk curb, storm drains, street kiosk, transit totem, trees & planter bench!
    for x in (-4.0, 0.0, 4.0):
        asm.stamp("mkf_storm_drain_curb_4m", loc=(x, -3.25, 0.0))
    asm.stamp("mkf_street_kiosk_counter_4m", loc=(-2.35, -0.45, 0.0), rot_deg=(0.0, 0.0, 8.0))
    asm.stamp("mkf_civic_planter_bench_4m", loc=(3.25, -1.15, 0.0), rot_deg=(0.0, 0.0, -14.0))
    asm.stamp("mkf_sculpted_planter_tree", loc=(-5.15, 0.55, 0.0))
    asm.stamp("mkf_sculpted_planter_tree", loc=(5.35, 1.35, 0.0), rot_deg=(0.0, 0.0, 55.0))
    asm.stamp("mkf_transit_totem_holo", loc=(0.55, -1.85, 0.0), rot_deg=(0.0, 0.0, -12.0))
    asm.stamp("mk_deck_strobe_bollard", loc=(-1.2, -2.85, 0.22))
    asm.stamp("mk_deck_strobe_bollard", loc=(1.8, -2.85, 0.22))

    add_floor(scene, z=0.0, size=100.0, mat=_get_floor_mat("MKF_PlazaSlate", (0.08, 0.09, 0.11), 0.34, 0.12))
    setup_3point_rig(scene, Vector((0.0, 0.4, 3.0)), 10.2, warm_key=False)
    add_sun_light(scene, "CivicSun", (50, 14, -26), energy=2.1, color=(0.94, 0.96, 1.0))
    set_camera(scene, (-7.8, -10.8, 4.45), (0.2, 0.6, 2.35), lens=32.0)
    n_mk, n_mkf = _split_mk_counts(asm)
    return asm.stats(), n_mk, n_mkf


def build_scene_biodome_courtyard(scene: bpy.types.Scene, cache: dict[str, bpy.types.Mesh]) -> tuple[dict[str, Any], int, int]:
    """Scene 3: Bio-Dome Botanical Courtyard combining Geodesic hex ribs + Sculpted tree/aeroponics + Sci-Fi catwalks!"""
    ov = mkf.build_theme_materials("biodome_colony")
    asm = mkf.MicroAssembler(cache, mat_overrides=ov)

    # Vaulted geodesic hexagonal glass bio-dome wall arching dramatically over the courtyard!
    for x in (-4.0, 0.0, 4.0):
        asm.stamp("mkf_biodome_hex_rib_4m", loc=(x, 3.6, 2.05))
        asm.stamp("mkf_biodome_hex_rib_4m", loc=(x, 4.4, 0.0))
        asm.stamp("mk_int_grate_trench_4m", loc=(x, -1.95, 0.02))
    # Elevated frontier timber-and-steel skywalk deck + glass balustrade overlooking the botanical sanctuary!
    asm.stamp("mkf_skywalk_timber_steel_4m", loc=(-3.6, 1.85, 2.25))
    asm.stamp("mkf_skywalk_timber_steel_4m", loc=(0.4, 1.85, 2.25))
    asm.stamp("mk_ibeam_column_4m", loc=(-5.5, 2.45, 0.0))
    asm.stamp("mk_ibeam_column_4m", loc=(2.4, 2.45, 0.0))
    asm.stamp("mk_stair_flight_4m", loc=(4.2, -0.65, 0.0), rot_deg=(0.0, 0.0, 90.0))
    asm.stamp("mkf_glass_balustrade_4m", loc=(-2.2, -2.75, 0.0))
    asm.stamp("mkf_glass_balustrade_4m", loc=(2.2, -2.75, 0.0))

    # Hero botanical centerpiece: sculpted ornamental plaza tree + 3 illuminated aeroponic crop pods + planter bench!
    asm.stamp("mkf_sculpted_planter_tree", loc=(-0.2, 0.25, 0.0), rot_deg=(0.0, 0.0, 18.0))
    asm.stamp("mkf_aeroponic_foliage_cluster", loc=(-3.1, -0.35, 0.0))
    asm.stamp("mkf_aeroponic_foliage_cluster", loc=(2.7, -0.45, 0.0), rot_deg=(0.0, 0.0, 40.0))
    asm.stamp("mkf_aeroponic_foliage_cluster", loc=(-2.4, 1.95, 0.0), rot_deg=(0.0, 0.0, -30.0))
    asm.stamp("mkf_civic_planter_bench_4m", loc=(-0.2, -1.65, 0.0), rot_deg=(0.0, 0.0, 180.0))

    # Hydroponic support infrastructure from BOTH kits: water cistern, solar collector, pipes, tactical console & chair!
    asm.stamp("mkf_water_cistern_pod", loc=(-5.6, 0.65, 0.0))
    asm.stamp("mkf_solar_wing_panel_4m", loc=(5.4, 2.25, 0.0), rot_deg=(0.0, 0.0, -28.0))
    asm.stamp("mk_pipe_bundle_4m", loc=(-1.8, 3.15, 0.75))
    asm.stamp("mk_int_tactical_console", loc=(1.75, 1.65, 0.0), rot_deg=(0.0, 0.0, -28.0))
    asm.stamp("mk_int_ergo_chair", loc=(1.35, 0.65, 0.0), rot_deg=(0.0, 0.0, 18.0))
    asm.stamp("mk_pendant_cage_lamp", loc=(-2.2, 0.45, 3.45))
    asm.stamp("mk_pendant_cage_lamp", loc=(1.8, 0.45, 3.45))

    add_floor(scene, z=0.0, size=90.0, mat=_get_floor_mat("MKF_BioDeck", (0.11, 0.13, 0.12), 0.40, 0.06))
    setup_3point_rig(scene, Vector((0.0, 0.8, 2.6)), 9.6, warm_key=True)
    add_sun_light(scene, "BioSun", (46, 10, -22), energy=2.6, color=(1.0, 0.98, 0.90))
    set_camera(scene, (-7.4, -9.6, 4.55), (0.0, 1.2, 2.15), lens=29.0)
    n_mk, n_mkf = _split_mk_counts(asm)
    return asm.stats(), n_mk, n_mkf


def build_scene_frontier_mechanic_bay(scene: bpy.types.Scene, cache: dict[str, bpy.types.Mesh]) -> tuple[dict[str, Any], int, int]:
    """Scene 4: Frontier Mechanic Bay combining Industrial gantry/trusses/actuators + Workbench/bunk/reels/cargo!"""
    ov = mkf.build_theme_materials("salvage_mechanic")
    asm = mkf.MicroAssembler(cache, mat_overrides=ov)

    # Structural industrial hangar bay skeleton (micro_kit.py) + corrugated shanty walls & salvaged nacelle roof!
    for x in (-4.5, 0.0, 4.5):
        asm.stamp("mk_ibeam_column_4m", loc=(x, 3.2, 0.0))
        asm.stamp("mk_gusset_node_cluster", loc=(x, 3.2, 4.05))
    asm.line("mk_warren_truss_4m", (-4.0, 3.2, 4.15), (4.0, 3.2, 4.15), count=3)
    asm.line("mk_warren_truss_4m", (-4.0, -0.8, 4.15), (4.0, -0.8, 4.15), count=3)
    asm.stamp("mk_gantry_trolley_hoist", loc=(0.6, -0.8, 3.65))

    asm.stamp("mkf_corrugated_patch_4m", loc=(-2.2, 3.35, 0.0))
    asm.stamp("mkf_corrugated_patch_4m", loc=(2.2, 3.35, 0.0))
    asm.stamp("mkf_salvage_nacelle_shell_4m", loc=(-2.2, 1.4, 4.25))
    asm.stamp("mk_floodlight_bank", loc=(3.8, 3.05, 4.65))
    asm.stamp("mk_pendant_cage_lamp", loc=(-2.2, 0.6, 3.95))
    asm.stamp("mk_pendant_cage_lamp", loc=(2.4, 0.6, 3.95))

    # Mechanic bay floor grates, heavy industrial equipment & lived-in crew frontier workspace!
    for x in (-2.0, 2.0):
        asm.stamp("mk_int_grate_trench_4m", loc=(x, -0.75, 0.02))
    asm.stamp("mkf_tool_workbench_4m", loc=(-2.35, 2.45, 0.0))
    asm.stamp("mkf_crew_bunk_pod_4m", loc=(2.65, 2.35, 0.0))
    asm.stamp("mk_switchgear_box", loc=(-4.85, 1.45, 0.0), rot_deg=(0.0, 0.0, 90.0))
    asm.stamp("mk_cryo_sphere_cluster", loc=(4.85, 0.65, 0.0), rot_deg=(0.0, 0.0, -90.0))
    asm.stamp("mk_hydraulic_actuator", loc=(0.25, 0.45, 0.34), rot_deg=(0.0, 0.0, 18.0))

    # Foreground mechanic bay clutter: cable reel + fuel hoses, strapped cargo cluster, solar wing & condenser!
    asm.stamp("mkf_cable_reel_and_hoses", loc=(-2.65, -1.65, 0.0), rot_deg=(0.0, 0.0, 24.0))
    asm.stamp("mkf_strapped_cargo_cluster", loc=(1.85, -1.85, 0.0), rot_deg=(0.0, 0.0, -22.0))
    asm.stamp("mkf_solar_wing_panel_4m", loc=(-5.85, -1.35, 0.0), rot_deg=(0.0, 0.0, 32.0))
    asm.stamp("mkf_atmo_condenser_fin_unit", loc=(5.45, -1.75, 0.0))
    asm.stamp("mk_pipe_bundle_4m", loc=(0.0, 3.05, 2.72))

    add_floor(scene, z=0.0, size=90.0, mat=_get_floor_mat("MKF_ShopFloor", (0.075, 0.072, 0.068), 0.46, 0.14))
    setup_3point_rig(scene, Vector((0.0, 0.8, 2.3)), 9.2, warm_key=True)
    add_area_light(scene, "ShopInteriorWarm", (0.0, -0.6, 3.45), (0.0, 2.2, 1.2), energy=1150.0, size=4.8, color=(1.0, 0.92, 0.80))
    add_sun_light(scene, "BaySun", (48, 16, -34), energy=2.2, color=(1.0, 0.92, 0.82))
    set_camera(scene, (-7.2, -9.2, 4.45), (0.0, 0.8, 1.85), lens=32.0)
    n_mk, n_mkf = _split_mk_counts(asm)
    return asm.stats(), n_mk, n_mkf


def render_combined_80part_proof(
    scene: bpy.types.Scene,
    cache80: dict[str, bpy.types.Mesh],
    out_path: str,
    samples: int = 96,
) -> dict[str, Any]:
    """2x2 proof sheet (2200x1350) proving micro_kit (50) + micro_kit_frontier (30) = 80 Unified Tier-1 Parts!"""
    pw, ph = 1076, 618
    pad = 16
    header_h = 66
    W = pad + 2 * (pw + pad)          # 2200
    H = header_h + pad + 2 * (ph + pad)  # 1350

    canvas = np.full((H, W, 3), (11, 14, 19), dtype=np.uint8)
    draw_rect(canvas, 0, 0, W, header_h, (18, 22, 30))
    draw_rect(canvas, 0, header_h - 3, W, header_h, (82, 228, 172))
    draw_text(canvas, "UNIFIED 80-PART TIER-1 PROOF: MICRO_KIT (50) + MICRO_KIT_FRONTIER (30) = 4 LIVED-IN SCENES", 20, 20, scale=2, col=(240, 246, 252))

    configure_cycles(scene, width=pw, height=ph, samples=samples, exposure=0.16)
    set_studio_world(scene, horizon=(0.15, 0.19, 0.25), zenith=(0.06, 0.08, 0.13), ground=(0.03, 0.04, 0.05), strength=0.84)

    scenes = [
        ("OUTER-RIM CANTINA CORNER",       build_scene_outer_rim_cantina),
        ("BUSTLING NEON STREET KIOSK PLAZA", build_scene_neon_street_plaza),
        ("BIO-DOME BOTANICAL COURTYARD",   build_scene_biodome_courtyard),
        ("FRONTIER MECHANIC BAY",          build_scene_frontier_mechanic_bay),
    ]
    all_stats: dict[str, Any] = {}

    for idx, (title, fn) in enumerate(scenes):
        clear_scene_keep_cache(scene)
        st, n_mk, n_mkf = fn(scene, cache80)
        all_stats[title] = {**st, "mk_instances": n_mk, "mkf_instances": n_mkf}
        img = render_to_u8(scene)
        r, c = idx // 2, idx % 2
        x0 = pad + c * (pw + pad)
        y0 = header_h + pad + r * (ph + pad)
        draw_rect(canvas, x0 - 2, y0 - 2, x0 + pw + 2, y0 + ph + 2, (52, 64, 78))
        canvas[y0:y0 + ph, x0:x0 + pw] = img

        draw_rect(canvas, x0, y0 + ph - 38, x0 + pw, y0 + ph, (13, 17, 23))
        draw_text(canvas, title, x0 + 14, y0 + ph - 26, scale=2, col=(240, 246, 252))
        badge = f"{n_mk} MK + {n_mkf} MKF ({st['unique_parts']} TYPES) | {st['total_tris']:,d} TRIS"
        draw_text(canvas, badge, x0 + pw - len(badge) * 12 - 14, y0 + ph - 26, scale=2, col=(96, 236, 178))
        print(f"  [80-part {idx+1}/4] {title} -> {all_stats[title]}", flush=True)

    save_rgb_jpeg(out_path, canvas, quality=94)
    print(f"[preview_mkf] Saved combined 80-part proof ({W}x{H}): {out_path}", flush=True)
    return all_stats


# ---------------------------------------------------------------------------
# CLI Entry Point
# ---------------------------------------------------------------------------
def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build, export, and render SpaceGame Tier-1 Frontier/Civic/Organic Expansion.")
    parser.add_argument("--samples", type=int, default=96, help="Cycles OptiX samples for macro & 80-part scenes (default: 96).")
    parser.add_argument("--cat-samples", type=int, default=64, help="Cycles OptiX samples for 6x5 catalogue tiles (default: 64).")
    parser.add_argument("--skip-export", action="store_true", help="Skip individual GLB exports.")
    parser.add_argument("--only", choices=["all", "catalogue", "macro", "combined"], default="all")
    args = parser.parse_args(argv)

    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    os.makedirs(OUT_DIR, exist_ok=True)

    print("[preview_mkf] Building unified 38-slot PBR materials & 30 Frontier/Civic/Organic micro-parts...", flush=True)
    export_dir = None if args.skip_export else OUT_DIR
    if args.only in ("all", "combined"):
        cache80, _mats = mkf.build_combined_80_cache("studio", export_frontier_dir=export_dir, verbose=True)
        frontier_cache = {spec["id"]: cache80[spec["id"]] for spec in mkf.MICRO_KIT_FRONTIER_CATALOG}
    else:
        mats = mkf.build_theme_materials("studio")
        frontier_cache = mkf.build_micro_kit_frontier_cache(mats, export_dir=export_dir, verbose=True)
        cache80 = frontier_cache

    frontier_tris = sum(mkf._mesh_tri_count(m) for m in frontier_cache.values())
    combined_tris = sum(mkf._mesh_tri_count(m) for m in cache80.values())
    print(f"[preview_mkf] Built 30 frontier parts ({frontier_tris:,d} unique tris) | 80-part cache ({combined_tris:,d} unique tris) in {time.time() - t0:.1f}s", flush=True)

    if args.only in ("all", "catalogue"):
        render_catalogue_30_sheet(
            scene, frontier_cache,
            os.path.join(OUT_DIR, "mkf_1_catalogue_30_parts.jpg"),
            samples=args.cat_samples,
        )

    if args.only in ("all", "macro"):
        render_macro_closeups(
            scene, frontier_cache,
            os.path.join(OUT_DIR, "mkf_2_macro_closeups.jpg"),
            samples=args.samples,
        )

    combined_stats = {}
    if args.only in ("all", "combined"):
        combined_stats = render_combined_80part_proof(
            scene, cache80,
            os.path.join(OUT_DIR, "mkf_3_combined_80part_proof.jpg"),
            samples=args.samples,
        )

    summary = {
        "frontier_part_count": len(frontier_cache),
        "frontier_unique_tris": frontier_tris,
        "combined_part_count": len(cache80),
        "combined_unique_tris": combined_tris,
        "combined_proof_stats": combined_stats,
        "elapsed_sec": round(time.time() - t0, 1),
    }
    with open(os.path.join(OUT_DIR, "micro_kit_frontier_render_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(f"[preview_mkf] ALL DONE in {summary['elapsed_sec']}s!", flush=True)


if __name__ == "__main__":
    main()
