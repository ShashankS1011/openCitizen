"""Builds, exports, and renders SpaceGame's 30-Part Living, Medbay, Civic & Street-Life
Micro-Detail Kit (`micro_kit_living_civic`).

Usage (run on LIVE NVIDIA L4 GPU via Tools/cloud_gpu.py):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_micro_kit_living_civic.py \
      --sync-out SourceAssets/generated/loc_kit/micro_kit_living_civic

Outputs into SourceAssets/generated/loc_kit/micro_kit_living_civic/:
  - 30 individual hyper-detailed `.glb` files (`<part_id>.glb`)
  - `micro_kit_living_civic_manifest.json` (exact tri counts, vertex counts, bounds, categories, slots)
  - `mkl_1_catalogue_medbay_living.jpg`      (2400x1600, 96 samples, 5x3 studio catalogue of parts 1-15)
  - `mkl_2_catalogue_civic_street.jpg`       (2400x1600, 96 samples, 5x3 studio catalogue of parts 16-30)
  - `mkl_3_hab_and_medbay_interior_proof.jpg`(1600x900,  96 samples, navigable Two-Room Hab & Medbay Suite)
"""

from __future__ import annotations

import argparse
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
from loc_kit import micro_kit_living_civic as mkl  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402

OUT_DIR = mkl.LIVING_CIVIC_OUT_DIR

CAT_LABELS: dict[str, tuple[str, tuple[int, int, int]]] = {
    "A_medbay_clinic":  ("MEDBAY",     ( 74, 232, 214)),
    "B_hab_living":     ("HAB LIVING", (248, 174,  88)),
    "C_civic_starport": ("CIVIC",      ( 96, 198, 252)),
    "D_street_infra":   ("STREET",     (244, 214,  86)),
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
    img = bpy.data.images.new("_tmp_mkl_jpg", width=w, height=h, alpha=False)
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
    # Strictly OPTIX RT-core raytracing + OPENIMAGEDENOISE GPU denoiser (NEVER cycles.denoiser="OPTIX")
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = True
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
    horizon=(0.15, 0.18, 0.23),
    zenith=(0.06, 0.08, 0.12),
    ground=(0.04, 0.05, 0.06),
    strength: float = 0.90,
) -> None:
    world = bpy.data.worlds.get("MklStudioWorld")
    if world is None:
        world = bpy.data.worlds.new("MklStudioWorld")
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


def _get_floor_mat(name: str = "MKL_StudioFloor", base_col=(0.065, 0.072, 0.085), rough: float = 0.42, metal: float = 0.08) -> bpy.types.Material:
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
    mesh = bpy.data.meshes.new("_mkl_floor")
    hs = size * 0.5
    cx, cy = center
    mesh.from_pydata(
        [(cx - hs, cy - hs, z), (cx + hs, cy - hs, z), (cx + hs, cy + hs, z), (cx - hs, cy + hs, z)],
        [], [(0, 1, 2, 3)],
    )
    mesh.materials.append(mat if mat is not None else _get_floor_mat())
    obj = bpy.data.objects.new("_mkl_floor", mesh)
    scene.collection.objects.link(obj)
    return obj


def add_box_obj(
    scene: bpy.types.Scene,
    name: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat: bpy.types.Material,
) -> bpy.types.Object:
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.scale = Vector(size)
    scene.collection.objects.link(obj)
    return obj


def add_area_light(scene: bpy.types.Scene, name: str, loc, target, energy: float, size: float, color=(1.0, 1.0, 1.0), size_y: float | None = None) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.color = color
    if size_y is not None:
        ld.shape = "RECTANGLE"
        ld.size = size
        ld.size_y = size_y
    else:
        ld.size = size
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(obj)
    return obj


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 44.0) -> bpy.types.Object:
    cd = bpy.data.cameras.new("MklCam")
    cd.lens = lens
    cd.clip_start = 0.08
    cd.clip_end = 1500.0
    cam = bpy.data.objects.new("MklCam", cd)
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def setup_3point_rig(scene: bpy.types.Scene, center: Vector, radius: float, warm_key: bool = True) -> None:
    r = max(1.0, float(radius))
    pwr = (r / 2.2) ** 2
    key_col = (1.0, 0.96, 0.90) if warm_key else (0.95, 0.98, 1.0)
    add_area_light(scene, "KeyLight", center + Vector((-r * 2.1, -r * 2.5, r * 1.9)), center,
                   energy=840.0 * pwr, size=r * 1.6, color=key_col)
    add_area_light(scene, "FillLight", center + Vector((r * 2.4, -r * 1.6, r * 1.2)), center,
                   energy=420.0 * pwr, size=r * 2.2, color=(0.80, 0.90, 1.0))
    add_area_light(scene, "RimLight", center + Vector((r * 0.5, r * 2.5, r * 1.8)), center,
                   energy=560.0 * pwr, size=r * 1.8, color=(0.88, 0.95, 1.0))
    add_area_light(scene, "TopSoftbox", center + Vector((0.0, -r * 0.2, r * 2.8)), center,
                   energy=280.0 * pwr, size=r * 2.4, color=(0.98, 0.98, 1.0))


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
# 1 & 2. Two 5x3 Studio Catalogue Sheets (2400x1600, 96 samples each)
# ---------------------------------------------------------------------------
# Per-part camera angle overrides: (azimuth_deg from -Y, elevation_deg, dist_mult)
CATALOG_CAM_OVERRIDES: dict[str, tuple[float, float, float]] = {
    # Group A — Medbay & Clinic
    "mkl_medbay_scanner_bed":          (30.0, 22.0, 1.18),
    "mkl_cryo_stasis_pod":             (24.0, 15.0, 1.24),
    "mkl_med_cabinet_wall_4m":         (22.0, 16.0, 1.18),
    "mkl_surgical_instrument_trolley": (32.0, 22.0, 1.24),
    "mkl_decon_airlock_arch":          (28.0, 16.0, 1.22),
    "mkl_bio_specimen_cylinder":       (24.0, 15.0, 1.24),

    # Group B — Crew Quarters & Hab Living
    "mkl_sleep_bunk_pod_4m":           (20.0, 14.0, 1.18),
    "mkl_hab_galley_kitchenette_4m":   (24.0, 16.0, 1.18),
    "mkl_crew_locker_bank_4m":         (24.0, 16.0, 1.18),
    "mkl_lounge_sofa_curved":          (26.0, 24.0, 1.18),
    "mkl_holo_coffee_table":           (30.0, 32.0, 1.18),
    "mkl_personal_workstation_desk":   (28.0, 22.0, 1.22),
    "mkl_hydro_wall_planter_4m":       (22.0, 16.0, 1.18),
    "mkl_potted_palm_planter":         (26.0, 18.0, 1.24),

    # Group C — Starport Concourse & Civic Interiors
    "mkl_security_scanner_arch":       (24.0, 18.0, 1.20),
    "mkl_vending_dispenser_unit":      (22.0, 14.0, 1.22),
    "mkl_curved_reception_counter_4m": (26.0, 24.0, 1.16),
    "mkl_glass_elevator_car_4m":       (30.0, 18.0, 1.24),
    "mkl_atrium_planter_bench_4m":     (30.0, 24.0, 1.18),
    "mkl_ring_chandelier_4m":          (28.0, 16.0, 1.18),  # Studio 3/4 view revealing gleaming gold rings, cables & warm coves!
    "mkl_holo_directory_kiosk":        (24.0, 16.0, 1.24),
    "mkl_recycling_compactor_bin":     (28.0, 22.0, 1.20),

    # Group D — Street-Life & Exterior Infrastructure
    "mkl_hologram_ad_pylon_6m":        (24.0, 10.0, 1.32),
    "mkl_transformer_substation_4m":   (28.0, 22.0, 1.18),
    "mkl_rooftop_hvac_chiller_4m":     (34.0, 28.0, 1.20),
    "mkl_folding_blast_shutter_4m":    (22.0, 14.0, 1.20),
    "mkl_fire_suppression_cabinet":    (20.0, 14.0, 1.20),
    "mkl_parking_stanchion_bollard":   (28.0, 24.0, 1.18),
    "mkl_street_drain_curb_4m":        (28.0, 34.0, 1.16),
    "mkl_crosswalk_beacon_post":       (30.0, 12.0, 1.32),
}


def render_catalogue_5x3_sheet(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    specs: list[dict[str, Any]],
    title: str,
    accent_col: tuple[int, int, int],
    out_path: str,
    samples: int = 96,
    index_offset: int = 0,
) -> float:
    """Renders 15 micro-parts into an exact 2400x1600 5x3 studio catalogue sheet."""
    t0 = time.time()
    cols, rows = 5, 3
    tile_w, tile_h = 462, 492
    pad_x, pad_y = 15, 14
    header_h = 68
    sheet_w = pad_x + cols * (tile_w + pad_x)          # 15 + 5*477 = 2400 EXACT
    sheet_h = header_h + pad_y + rows * (tile_h + pad_y)  # 68 + 14 + 3*506 = 1600 EXACT

    canvas = np.full((sheet_h, sheet_w, 3), (12, 15, 20), dtype=np.uint8)
    draw_rect(canvas, 0, 0, sheet_w, header_h, (18, 23, 31))
    draw_rect(canvas, 0, header_h - 3, sheet_w, header_h, accent_col)
    draw_text(canvas, title, 22, 22, scale=2, col=(240, 245, 250))

    sheet_tris = sum(mkl._mesh_tri_count(cache[s["id"]]) for s in specs)
    stats_str = f"{len(specs)} PARTS | {sheet_tris:,d} TRIS | {samples} SPP"
    draw_text(canvas, stats_str, sheet_w - len(stats_str) * 12 - 22, 22, scale=2, col=accent_col)

    configure_cycles(scene, width=tile_w, height=tile_h, samples=samples, exposure=0.16)
    set_studio_world(scene, horizon=(0.15, 0.18, 0.23), zenith=(0.06, 0.08, 0.12), ground=(0.04, 0.05, 0.06), strength=0.88)

    for idx, spec in enumerate(specs):
        pid = spec["id"]
        cat_tag, cat_col = CAT_LABELS[spec["category"]]
        r, c = idx // cols, idx % cols

        clear_scene_keep_cache(scene)
        az_deg, el_deg, d_mult = CATALOG_CAM_OVERRIDES.get(pid, (28.0, 20.0, 1.20))
        obj = mkl.stamp(cache, pid, loc=(0.0, 0.0, 0.0))
        bpy.context.view_layer.update()
        bmin, bmax = object_world_bounds([obj])
        center = (bmin + bmax) * 0.5
        ext = bmax - bmin
        radius = max(0.35, ext.length * 0.5)

        if spec["pivot"] == "ceiling_top":
            # Keep studio sky open above the chandelier so top/rim lights illuminate the brushed gold & radial cables!
            add_floor(scene, z=bmin.z - 0.85, size=max(24.0, radius * 14.0), center=(center.x, center.y))
        else:
            add_floor(scene, z=bmin.z - 0.010, size=max(24.0, radius * 16.0), center=(center.x, center.y))
        setup_3point_rig(scene, center, radius, warm_key=(spec["category"] in ("B_hab_living", "C_civic_starport")))
        if spec["pivot"] == "ceiling_top":
            # Subtle under-bounce fill so the underside warm coves & gold rims gleam evenly
            add_area_light(scene, "ChandelierBounce", center + Vector((0.0, -radius * 1.4, -radius * 1.1)), center,
                           energy=420.0 * (radius / 2.0) ** 2, size=radius * 2.0, color=(1.0, 0.94, 0.84))

        az = math.radians(az_deg)
        el = math.radians(el_deg)
        dist = radius * 2.28 * d_mult
        eye = center + Vector((
            math.sin(az) * math.cos(el) * dist,
            -math.cos(az) * math.cos(el) * dist,
            math.sin(el) * dist,
        ))
        z_bias = -ext.z * 0.03 if el_deg >= 0 else ext.z * 0.04
        set_camera(scene, eye, center + Vector((0.0, 0.0, z_bias)), lens=46.0)
        tile_rgb = render_to_u8(scene)

        x0 = pad_x + c * (tile_w + pad_x)
        y0 = header_h + pad_y + r * (tile_h + pad_y)
        draw_rect(canvas, x0 - 2, y0 - 2, x0 + tile_w + 2, y0 + tile_h + 2, (38, 46, 58))
        canvas[y0:y0 + tile_h, x0:x0 + tile_w] = tile_rgb

        # Top-left index + category pill
        pill_txt = f"{index_offset + idx + 1:02d} {cat_tag}"
        pw = len(pill_txt) * 6 + 18
        draw_rect(canvas, x0 + 6, y0 + 6, x0 + 6 + pw, y0 + 25, (14, 18, 24))
        draw_rect(canvas, x0 + 6, y0 + 6, x0 + 11, y0 + 25, cat_col)
        draw_text(canvas, pill_txt, x0 + 16, y0 + 11, scale=1, col=cat_col)

        # Top-right exact tri count badge
        tris = mkl._mesh_tri_count(cache[pid])
        t_lbl = f"{tris:,d} TRIS"
        bw = len(t_lbl) * 6 + 14
        draw_rect(canvas, x0 + tile_w - bw - 6, y0 + 6, x0 + tile_w - 6, y0 + 25, (14, 18, 24))
        draw_text(canvas, t_lbl, x0 + tile_w - bw, y0 + 11, scale=1, col=(244, 214, 122))

        # Bottom label ribbon with exact part ID
        draw_rect(canvas, x0, y0 + tile_h - 30, x0 + tile_w, y0 + tile_h, (13, 17, 23))
        draw_rect(canvas, x0, y0 + tile_h - 30, x0 + tile_w, y0 + tile_h - 28, (46, 56, 70))
        short_id = pid if len(pid) <= 34 else pid[:34]
        draw_text(canvas, short_id, x0 + 10, y0 + tile_h - 21, scale=1, col=(238, 244, 250))
        print(f"  [cat {index_offset + idx + 1:02d}/30] {pid:32s} ({tris:6,d} tris)", flush=True)

    save_rgb_jpeg(out_path, canvas, quality=94)
    dt = time.time() - t0
    print(f"[preview_mkl] Saved 5x3 catalogue ({sheet_w}x{sheet_h}) in {dt:.1f}s: {out_path}", flush=True)
    return dt


# ---------------------------------------------------------------------------
# 3. Navigable Two-Room Starport Hab & Medbay Suite Interior Proof (1600x900)
# ---------------------------------------------------------------------------
def render_hab_and_medbay_interior_proof(
    scene: bpy.types.Scene,
    combined_cache: dict[str, bpy.types.Mesh],
    theme_mats: dict[str, bpy.types.Material],
    out_path: str,
    samples: int = 96,
) -> tuple[float, dict[str, Any]]:
    """Renders a breathtaking lived-in Two-Room Starport Hab & Medbay Suite combining
    `micro_kit` architectural walls/floors/ceilings + all new `micro_kit_living_civic` parts!
    """
    t0 = time.time()
    clear_scene_keep_cache(scene)
    configure_cycles(scene, width=1600, height=900, samples=samples, exposure=0.14)
    set_studio_world(scene, horizon=(0.14, 0.20, 0.30), zenith=(0.04, 0.07, 0.14), ground=(0.03, 0.04, 0.06), strength=0.65)

    asm = mkl.MicroAssembler(combined_cache, mat_overrides=theme_mats)

    # --- A. Architectural Shell from `micro_kit.py` (12.4m x 8.2m x 3.6m Two-Room Suite) ---
    # Sleek warm dark architectural composite deck floor + Medbay light ceramic deck zone + flush floor utility trenches!
    add_box_obj(scene, "HabFloorDeck", (-1.95, 0.2, -0.05), (8.30, 9.20, 0.10), theme_mats["mk_ceramic_tile"])
    add_box_obj(scene, "MedbayFloorDeck", (4.20, 0.2, -0.048), (4.40, 9.20, 0.10), theme_mats["mkl_pearl_ceramic"])
    # Warm architectural timber lounge rug plinth under sofa & coffee table
    add_box_obj(scene, "LoungeTimberInlay", (-1.45, 0.25, 0.004), (3.85, 3.10, 0.008), theme_mats["mkl_warm_timber"])
    asm.stamp("mk_int_grate_trench_4m", loc=(-0.2, -2.55, 0.01))
    asm.stamp("mk_int_grate_trench_4m", loc=(4.1, -2.55, 0.01))

    # Back wall (Y = +4.25): Hab armor wall + panoramic starport viewport + Medbay clinical wall
    asm.stamp("mk_armor_panel_4m", loc=(-4.0, 4.25, 0.0))
    asm.stamp("mk_ballistic_window_4m", loc=(0.0, 4.25, 0.90))
    add_box_obj(scene, "BackWallSill", (0.0, 4.28, 0.45), (4.0, 0.36, 0.90), theme_mats["mk_interior_wall"])
    asm.stamp("mk_armor_panel_4m", loc=(4.0, 4.25, 0.0))

    # Left outer wall (X = -6.05) & Right outer wall (X = +6.15)
    asm.stamp("mk_armor_panel_4m", loc=(-6.05, 2.20, 0.0), rot_deg=(0.0, 0.0, -90.0))
    asm.stamp("mk_armor_panel_4m", loc=(-6.05, -1.80, 0.0), rot_deg=(0.0, 0.0, -90.0))
    asm.stamp("mk_armor_panel_4m", loc=(6.15, 2.20, 0.0), rot_deg=(0.0, 0.0, 90.0))
    asm.stamp("mk_armor_panel_4m", loc=(6.15, -1.80, 0.0), rot_deg=(0.0, 0.0, 90.0))

    # Interior seam rib pillars covering every wall seam cleanly!
    for px, py, rz in (
        (-5.90, 4.10, 0.0), (-2.05, 4.10, 0.0), (2.05, 4.10, 0.0), (5.95, 4.10, 0.0),
        (-5.90, 0.20, -90.0), (5.95, 0.20, 90.0),
    ):
        asm.stamp("mk_int_seam_rib_pillar", loc=(px, py, 0.0), rot_deg=(0.0, 0.0, rz))

    # Coffered ceiling (`mk_int_ceiling_cassette` at Z=3.62) + architectural light coves!
    for cx in (-4.0, 0.0, 4.0):
        for cy in (2.20, -1.80):
            asm.stamp("mk_int_ceiling_cassette", loc=(cx, cy, 3.62))
    asm.stamp("mk_light_cove_4m", loc=(-3.8, 3.92, 3.38))
    asm.stamp("mk_light_cove_4m", loc=(4.1, 3.92, 3.38))

    # --- B. Panoramic Glass Partition + Open Bulkhead Doorway Dividing Hab (Left) & Medbay (Right) at X = +2.05 ---
    # Open octagonal sliding pressure-door frame connecting the two rooms (center at Y = +2.10)!
    asm.stamp("mk_int_bulkhead_frame", loc=(2.05, 2.10, 0.0), rot_deg=(0.0, 0.0, 90.0))
    # Crystal-clear panoramic glass partition wall along front section (Y = -2.35..-0.05) so Medbay is gloriously visible!
    add_box_obj(scene, "MedGlassPartition", (2.05, -1.20, 1.78), (0.026, 2.30, 3.34), theme_mats["mkl_bio_glass"])
    add_box_obj(scene, "MedPartitionBase", (2.05, -1.20, 0.14), (0.14, 2.36, 0.28), theme_mats["mk_armor_hull"])
    add_box_obj(scene, "MedPartitionHead", (2.05, -1.20, 3.48), (0.16, 2.36, 0.24), theme_mats["mk_armor_hull"])
    add_box_obj(scene, "MedPartitionMullion", (2.05, -2.36, 1.80), (0.14, 0.14, 3.60), theme_mats["mk_gunmetal"])
    add_box_obj(scene, "MedPartitionGlow", (2.05, -1.20, 0.285), (0.15, 2.28, 0.018), theme_mats["mk_emissive_cyan"])

    # --- C. LEFT / CENTER ROOM — COZY STARPORT HAB LIVING & LOUNGE SUITE ---
    # 1. Overhead centerpiece: 4m concentric gold-and-white ring chandelier (scaled 0.72 -> 2.9m diam, hanging cleanly!)
    asm.stamp("mkl_ring_chandelier_4m", loc=(-1.35, 0.40, 3.58), scale=0.72)

    # 2. Left wall: 2-tier crew sleep bunk pod facing +X INTO the room (+90 deg!) + vending dispenser & recycling bin!
    asm.stamp("mkl_sleep_bunk_pod_4m", loc=(-5.28, 1.05, 0.0), rot_deg=(0.0, 0.0, 90.0))
    asm.stamp("mkl_vending_dispenser_unit", loc=(-5.42, -1.75, 0.0), rot_deg=(0.0, 0.0, 90.0))
    asm.stamp("mkl_recycling_compactor_bin", loc=(-5.48, -3.20, 0.0), rot_deg=(0.0, 0.0, 90.0))

    # 3. Back wall: Hab galley kitchenette (left-center) + 3-tier glowing living plant wall (center-right)!
    asm.stamp("mkl_hab_galley_kitchenette_4m", loc=(-2.75, 3.64, 0.0), scale=0.88)
    asm.stamp("mkl_hydro_wall_planter_4m", loc=(0.45, 3.74, 0.0), scale=0.76)

    # 4. Center lounge zone: Curved architectural lounge sofa embracing the holo coffee table + potted atrium palm!
    asm.stamp("mkl_lounge_sofa_curved", loc=(-1.45, 1.25, 0.0), rot_deg=(0.0, 0.0, -10.0))
    asm.stamp("mkl_holo_coffee_table", loc=(-1.35, -0.35, 0.0), rot_deg=(0.0, 0.0, -10.0))
    asm.stamp("mkl_potted_palm_planter", loc=(-3.88, -2.55, 0.0), rot_deg=(0.0, 0.0, 18.0))

    # 5. Personal workstation desk angled so its glowing NAV-01/COM-11 ultrawide OLED faces the camera!
    asm.stamp("mkl_personal_workstation_desk", loc=(0.72, -0.95, 0.0), rot_deg=(0.0, 0.0, -34.0))
    # Compact wall-mounted fire suppression cabinet cleanly recessed on the back bulkhead jamb beside the doorway!
    asm.stamp("mkl_fire_suppression_cabinet", loc=(1.94, 0.62, 1.15), rot_deg=(0.0, 0.0, 90.0), scale=0.62)

    # --- D. RIGHT ROOM — CLINICAL MEDBAY SUITE (Visible through open bulkhead & glass partition!) ---
    # 1. Back-right clinical wall: 4m medical specimen & vial cabinet wall with glowing red medical cross!
    asm.stamp("mkl_med_cabinet_wall_4m", loc=(4.10, 3.68, 0.0), scale=0.92)

    # 2. Medbay centerpiece: Articulated medical bio-scanner bed + surgical instrument trolley parked beside it!
    asm.stamp("mkl_medbay_scanner_bed", loc=(3.88, 0.72, 0.0), rot_deg=(0.0, 0.0, -24.0))
    asm.stamp("mkl_surgical_instrument_trolley", loc=(2.92, -0.78, 0.0), rot_deg=(0.0, 0.0, 32.0))

    # 3. Right wall: Vertical cryo stasis pod angled toward camera + glowing tall bio-specimen xenobotany cylinder!
    asm.stamp("mkl_cryo_stasis_pod", loc=(5.30, 1.55, 0.0), rot_deg=(0.0, 0.0, 34.0))
    asm.stamp("mkl_bio_specimen_cylinder", loc=(5.12, -1.25, 0.0), rot_deg=(0.0, 0.0, 32.0))

    # --- E. Warm-vs-Cool Architectural Two-Room Interior Lighting ---
    # Deep twilight starport backdrop plane outside the back ballistic window so it reads rich indigo instead of blown-out white!
    add_box_obj(scene, "TwilightBackdrop", (0.0, 7.20, 2.20), (14.0, 0.10, 7.0), _get_floor_mat("MKL_NightSkyWall", (0.018, 0.032, 0.068), 0.90, 0.0))

    # Warm golden residential lighting in Hab Living Suite (left/center)
    add_area_light(scene, "HabChandelierKey", (-1.35, 0.40, 2.30), (-1.35, 0.40, 0.2),
                   energy=680.0, size=2.4, color=(1.0, 0.89, 0.72))
    add_area_light(scene, "HabGalleyFill", (-2.60, 2.40, 2.95), (-2.80, 3.40, 1.1),
                   energy=340.0, size=2.2, color=(1.0, 0.92, 0.80))
    add_area_light(scene, "HabFrontSoftFill", (-2.60, -4.80, 2.40), (-1.20, 0.80, 1.1),
                   energy=540.0, size=4.2, color=(0.98, 0.94, 0.88))

    # Crisp cool clinical cyan-white illumination in Medbay Suite (right)
    add_area_light(scene, "MedbayOverheadKey", (4.05, 0.85, 3.15), (4.05, 0.85, 0.5),
                   energy=760.0, size=2.6, color=(0.82, 0.95, 1.0))
    add_area_light(scene, "MedbayFrontRim", (4.40, -4.40, 2.35), (4.10, 1.00, 1.1),
                   energy=460.0, size=3.4, color=(0.76, 0.92, 1.0))

    # Cool blue twilight starlight rim through the back panoramic ballistic viewport!
    add_area_light(scene, "WindowTwilightGlow", (0.0, 5.40, 2.15), (0.0, 1.00, 1.1),
                   energy=240.0, size=3.2, color=(0.36, 0.62, 1.0))

    # Wide architectural camera framing BOTH the cozy Hab Living Suite (incl. sleep bunks!) and the glowing Medbay Suite!
    set_camera(scene, (-0.25, -7.25, 2.15), (0.20, 1.25, 1.26), lens=23.5)

    img = render_to_u8(scene)
    st = asm.stats()

    # Crisp subtle bottom caption bar (1600x900 exact output preserved!)
    h, w, _ = img.shape
    bar_h = 44
    draw_rect(img, 0, h - bar_h, w, h, (12, 16, 22))
    draw_rect(img, 0, h - bar_h, w, h - bar_h + 2, (74, 232, 214))
    draw_text(
        img,
        "STARPORT HAB LIVING & CLINICAL MEDBAY SUITE PROOF  |  MICRO_KIT + MICRO_KIT_LIVING_CIVIC",
        18, h - 29, scale=2, col=(238, 244, 250),
    )
    stat_txt = f"{st['instances']} INSTANCES | {st['total_tris']:,d} TRIS | {samples} SPP"
    draw_text(img, stat_txt, w - len(stat_txt) * 12 - 18, h - 29, scale=2, col=(248, 198, 92))

    save_rgb_jpeg(out_path, img, quality=94)
    dt = time.time() - t0
    print(f"[preview_mkl] Saved interior proof ({w}x{h}) in {dt:.1f}s -> {st}: {out_path}", flush=True)
    return dt, st


# ---------------------------------------------------------------------------
# CLI Entry Point
# ---------------------------------------------------------------------------
def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="Build, export & render SpaceGame Living/Medbay/Civic/Street Micro-Kit.")
    p.add_argument("--out-dir", default=OUT_DIR, help="Output directory for GLBs, manifest & renders.")
    p.add_argument("--samples", type=int, default=96, help="Cycles samples for all 3 renders (default: 96).")
    p.add_argument("--skip-export", action="store_true", help="Skip GLB export (renders only).")
    p.add_argument("--only", choices=["all", "cat1", "cat2", "proof"], default="all", help="Render subset.")
    return p.parse_args(argv)


def main() -> None:
    args = parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    t_start = time.time()

    scene = bpy.context.scene
    clear_scene_keep_cache(scene)

    print("[preview_mkl] Building 38 unified Tier-1 Living/Medbay/Civic PBR materials...", flush=True)
    mats = mkl.build_theme_materials("starport_clean")

    # Build + export all 30 Living/Medbay/Civic/Street micro-parts
    export_dir = None if args.skip_export else args.out_dir
    lc_cache = mkl.build_living_civic_cache(mats, export_dir=export_dir, verbose=True)

    # Also build the architectural `micro_kit` shell parts needed for the Two-Room Suite proof
    shell_ids = [
        "mk_armor_panel_4m",
        "mk_ballistic_window_4m",
        "mk_int_seam_rib_pillar",
        "mk_int_ceiling_cassette",
        "mk_int_grate_trench_4m",
        "mk_int_bulkhead_frame",
        "mk_light_cove_4m",
    ]
    base_cache = mk.build_micro_kit_cache(mats, part_ids=shell_ids, export_dir=None, verbose=False)
    combined_cache: dict[str, bpy.types.Mesh] = {}
    combined_cache.update(base_cache)
    combined_cache.update(lc_cache)

    timings: dict[str, float] = {}
    specs_1_15 = mkl.LIVING_CIVIC_CATALOG[:15]
    specs_16_30 = mkl.LIVING_CIVIC_CATALOG[15:]

    if args.only in ("all", "cat1"):
        timings["mkl_1_catalogue_medbay_living.jpg"] = render_catalogue_5x3_sheet(
            scene, lc_cache, specs_1_15,
            title="TIER-1 LIVING & CIVIC KIT  |  PARTS 01-15: MEDBAY, HAB QUARTERS & SECURITY",
            accent_col=(74, 232, 214),
            out_path=os.path.join(args.out_dir, "mkl_1_catalogue_medbay_living.jpg"),
            samples=args.samples,
            index_offset=0,
        )

    if args.only in ("all", "cat2"):
        timings["mkl_2_catalogue_civic_street.jpg"] = render_catalogue_5x3_sheet(
            scene, lc_cache, specs_16_30,
            title="TIER-1 LIVING & CIVIC KIT  |  PARTS 16-30: STARPORT CIVIC & STREET INFRA",
            accent_col=(244, 214, 86),
            out_path=os.path.join(args.out_dir, "mkl_2_catalogue_civic_street.jpg"),
            samples=args.samples,
            index_offset=15,
        )

    if args.only in ("all", "proof"):
        dt_p, st_p = render_hab_and_medbay_interior_proof(
            scene, combined_cache, mats,
            out_path=os.path.join(args.out_dir, "mkl_3_hab_and_medbay_interior_proof.jpg"),
            samples=args.samples,
        )
        timings["mkl_3_hab_and_medbay_interior_proof.jpg"] = dt_p

    total_tris = sum(mkl._mesh_tri_count(m) for m in lc_cache.values())
    total_time = time.time() - t_start
    print(
        f"\n[preview_mkl] COMPLETE in {total_time:.1f}s | 30 parts | {total_tris:,d} unique tris | timings={timings}",
        flush=True,
    )


if __name__ == "__main__":
    main()
