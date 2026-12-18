"""Builds, exports, and renders SpaceGame's Multi-Floor Macro Architectural Kit (`macro_arch_kit`).

Usage (ALWAYS run on live NVIDIA L4 GPU via Tools/cloud_gpu.py — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_macro_arch_kit.py \
      --sync-out SourceAssets/generated/loc_kit/macro_arch_kit

Outputs into SourceAssets/generated/loc_kit/macro_arch_kit/:
  - 18 self-contained `.glb` files (`<mac_id>.glb`) containing BOTH continuous sculpted
    multi-floor macro forms AND all stamped `micro_kit` hyper-detail subcomponents!
  - `macro_arch_kit_manifest.json` (exact shell tris, micro tris, total tris, bounds, parts)
  - `mac_1_macro_modules_catalogue.jpg`        — Labeled 6x3 studio catalogue of all 18 macro modules
  - `mac_2_six_cohesive_buildings_showcase.jpg` — 3x2 studio showcase of 6 cohesive hero buildings (76m-182m)
  - `mac_3_cohesive_skyline_vista.jpg`         — 1600x900 golden/blue-hour district vista + Wyvern V4.5!
  - `mac_4_macro_to_micro_detail_closeup.jpg`  — 1600x900 telephoto macro-to-micro detail junction close-up!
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

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit import macro_arch_kit as mac  # noqa: E402
from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

OUT_DIR = mac.MACRO_OUT_DIR
WYVERN_GLB = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4", "ship.glb")

CAT_LABELS: dict[str, tuple[str, tuple[int, int, int]]] = {
    "1_structural": ("STRUCTURAL", (72, 202, 250)),
    "2_cutouts":    ("OVERHANG/BRIDGE", (248, 178, 68)),
    "3_crowns":     ("CROWN/SPIRE", (142, 236, 168)),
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
    img = bpy.data.images.new("_tmp_mac_jpg", width=w, height=h, alpha=False)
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
# Scene, Lighting, Camera & Cycles L4 OptiX Helpers
# ---------------------------------------------------------------------------
def clear_scene_keep_caches(scene: bpy.types.Scene) -> None:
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


def configure_cycles(
    scene: bpy.types.Scene,
    width: int,
    height: int,
    samples: int = 96,
    exposure: float = 0.08,
    file_format: str = "PNG",
) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8
    scene.render.image_settings.file_format = file_format
    if file_format == "JPEG":
        scene.render.image_settings.quality = 94
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def set_gradient_world(
    scene: bpy.types.Scene,
    horizon=(0.18, 0.23, 0.30),
    zenith=(0.05, 0.08, 0.14),
    ground=(0.03, 0.04, 0.06),
    strength: float = 0.82,
    mist_density: float = 0.0,
    mist_color=(0.62, 0.76, 0.94),
    mist_center=(0.0, 60.0, 110.0),
    mist_size=(1200.0, 1200.0, 480.0),
) -> bpy.types.Object | None:
    world = bpy.data.worlds.new("MacWorld")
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
    e1 = ramp.color_ramp.elements.new(0.47)
    e1.color = (*horizon, 1.0)
    ramp.color_ramp.elements[1].position = 0.86
    ramp.color_ramp.elements[1].color = (*zenith, 1.0)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.16
    mr.inputs["From Max"].default_value = 0.46
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    if mist_density > 1e-7:
        scene.cycles.volume_step_rate = 5.0
        scene.cycles.volume_max_steps = 16
        mat = bpy.data.materials.new("MAC_AtmoMist")
        mat.use_nodes = True
        mnt = mat.node_tree
        mnt.nodes.clear()
        mout = mnt.nodes.new("ShaderNodeOutputMaterial")
        vol = mnt.nodes.new("ShaderNodeVolumeScatter")
        vol.inputs["Color"].default_value = (*mist_color, 1.0)
        vol.inputs["Density"].default_value = float(mist_density)
        vol.inputs["Anisotropy"].default_value = 0.64
        mnt.links.new(vol.outputs["Volume"], mout.inputs["Volume"])
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        mesh = bpy.data.meshes.new("MAC_AtmoMistBox")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mat)
        vobj = bpy.data.objects.new("MAC_AtmoMistBox", mesh)
        vobj.location = Vector(mist_center)
        vobj.scale = Vector(mist_size)
        scene.collection.objects.link(vobj)
        return vobj
    return None


def _get_studio_floor_mat() -> bpy.types.Material:
    mat = bpy.data.materials.get("MAC_StudioFloor")
    if mat is not None:
        return mat
    mat = bpy.data.materials.new("MAC_StudioFloor")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.048, 0.056, 0.070, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.36
    bsdf.inputs["Metallic"].default_value = 0.16
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def add_studio_floor(scene: bpy.types.Scene, z: float = 0.0, size: float = 400.0, center=(0.0, 0.0)) -> bpy.types.Object:
    mesh = bpy.data.meshes.new("_mac_studio_floor")
    hs = size * 0.5
    cx, cy = center
    mesh.from_pydata(
        [(cx - hs, cy - hs, z), (cx + hs, cy - hs, z), (cx + hs, cy + hs, z), (cx - hs, cy + hs, z)],
        [], [(0, 1, 2, 3)],
    )
    mesh.materials.append(_get_studio_floor_mat())
    obj = bpy.data.objects.new("_mac_studio_floor", mesh)
    scene.collection.objects.link(obj)
    return obj


def add_light(
    scene: bpy.types.Scene,
    name: str,
    ltype: str,
    loc,
    energy: float,
    color=(1.0, 1.0, 1.0),
    target=None,
    size: float = 4.0,
    angle_deg: float = 1.6,
    spot_deg: float = 75.0,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy = energy
    ld.color = color
    if ltype == "AREA":
        ld.size = size
    elif ltype == "SUN":
        ld.angle = math.radians(angle_deg)
    elif ltype == "POINT":
        ld.shadow_soft_size = size
    elif ltype == "SPOT":
        ld.shadow_soft_size = size
        ld.spot_size = math.radians(spot_deg)
        ld.spot_blend = 0.50
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    if target is not None:
        obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(obj)
    return obj


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 40.0) -> bpy.types.Object:
    cd = bpy.data.cameras.new("MacCam")
    cd.lens = lens
    cd.clip_start = 0.12
    cd.clip_end = 6000.0
    cam = bpy.data.objects.new("MacCam", cd)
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


def objs_world_bounds(objs: list[bpy.types.Object]) -> tuple[Vector, Vector]:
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


def total_rendered_tris(objs: list[bpy.types.Object]) -> int:
    tot = 0
    for o in objs:
        if o.type == "MESH" and o.data:
            tot += mk._mesh_tri_count(o.data)
    return tot


# ---------------------------------------------------------------------------
# Real 171k-tri Sculpted Wyvern V4.5 Starship Loader (`ship_v4/ship.glb`)
# ---------------------------------------------------------------------------
def place_wyvern_v45(
    col: bpy.types.Collection,
    pad_center: tuple[float, float, float],
    *,
    yaw_deg: float = -36.0,
    target_length_m: float = 17.5,
    mats: dict[str, bpy.types.Material],
) -> list[bpy.types.Object]:
    if not os.path.exists(WYVERN_GLB):
        print(f"[preview_macro_arch_kit] WARNING: Wyvern GLB not found at {WYVERN_GLB}", flush=True)
        return []
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=WYVERN_GLB)
    imported = [o for o in bpy.data.objects if o not in before]
    if not imported:
        return []
    bpy.context.view_layer.update()
    mesh_objs = [o for o in imported if o.type == "MESH"]
    if not mesh_objs:
        return imported

    # Authentic aerospace PBR shaders on Wyvern V4.5 hull slots
    mat_hull = pbr.get_layered_material(
        "WYV_AeroHull", "brushed_titanium", tint=(0.82, 0.85, 0.90),
        climate="arctic", climate_amount=0.10, wealth=0.92, wear=0.18,
        uv_scale=0.65, triplanar=True, rough_bias=-0.06, metallic_override=0.72, bump_strength=0.32,
    )
    mat_dark = mats["mk_gunmetal"]
    mat_accent = pbr.get_layered_material(
        "WYV_AeroTrim", "painted_steel", tint=(0.86, 0.36, 0.10),
        climate="none", climate_amount=0.0, wealth=0.90, wear=0.18,
        uv_scale=0.70, triplanar=True, rough_bias=-0.08, metallic_override=0.38, bump_strength=0.28,
    )
    mat_teal = pbr.get_layered_material(
        "WYV_AeroSec", "painted_steel", tint=(0.14, 0.36, 0.56),
        climate="none", climate_amount=0.0, wealth=0.90, wear=0.18,
        uv_scale=0.70, triplanar=True, rough_bias=-0.06, metallic_override=0.45, bump_strength=0.28,
    )
    mat_glass = mats["mac_curtain_glass"]
    mat_cyan = mats["mk_emissive_cyan"]
    mat_amber = mats["mk_emissive_amber"]

    for o in mesh_objs:
        for slot in o.material_slots:
            mname = (slot.material.name if slot.material else "").lower()
            slot.link = "OBJECT"
            if any(k in mname for k in ("glass", "canopy", "cockpit", "visor")):
                slot.material = mat_glass
            elif any(k in mname for k in ("engine", "glow", "thrust")):
                slot.material = mat_cyan
            elif any(k in mname for k in ("light", "nav", "hazard")):
                slot.material = mat_amber
            elif any(k in mname for k in ("accent", "stripe", "trim", "orange", "red")):
                slot.material = mat_accent
            elif "secondary" in mname:
                slot.material = mat_teal
            elif any(k in mname for k in ("dark", "armor", "gear", "gun", "vent", "int", "mech", "metal", "rubber", "grate")):
                slot.material = mat_dark
            else:
                slot.material = mat_hull

    pts = [o.matrix_world @ Vector(c) for o in mesh_objs for c in o.bound_box]
    bmin = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    bmax = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ext = bmax - bmin
    sc = target_length_m / max(ext.x, ext.y, 1e-3)

    root = bpy.data.objects.new(f"WyvernV45_{int(pad_center[0])}", None)
    col.objects.link(root)
    cx, cy, z_bot = (bmin.x + bmax.x) * 0.5, (bmin.y + bmax.y) * 0.5, bmin.z
    for o in imported:
        for c_old in list(o.users_collection):
            c_old.objects.unlink(o)
        col.objects.link(o)
        if o.parent is None:
            o.parent = root
            o.location = Vector((o.location.x - cx, o.location.y - cy, o.location.z - z_bot))

    root.scale = Vector((sc, sc, sc))
    root.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    root.location = Vector((pad_center[0], pad_center[1], pad_center[2] + 0.03))
    bpy.context.view_layer.update()
    print(f"  [Wyvern V4.5] Docked 171k-tri hero ship at {pad_center} (scale={sc:.3f})", flush=True)
    return [root] + imported


# ---------------------------------------------------------------------------
# RENDER 1: 6x3 Studio Catalogue of All 18 Multi-Floor Macro Modules
# ---------------------------------------------------------------------------
CATALOG_CAM_OVERRIDES: dict[str, tuple[float, float, float]] = {
    # (azimuth_deg from -Y, elevation_deg, dist_mult)
    "mac_flared_mega_buttress_32m":      (50.0, 16.0, 1.18),
    "mac_battered_arcology_wall_28m":    (34.0, 18.0, 1.16),
    "mac_diagrid_exoskeleton_24m":       (28.0, 16.0, 1.14),
    "mac_curved_prow_spine_32m":         (36.0, 16.0, 1.18),
    "mac_monumental_arch_portal_20m":    (22.0, 12.0, 1.16),
    "mac_stepped_cantilever_spine_24m":  (54.0, 16.0, 1.18),
    "mac_cantilever_skyprow_16m":        (56.0, 18.0, 1.18),
    "mac_carved_sky_atrium_20m":         (24.0, 14.0, 1.16),
    "mac_double_deck_skyvault_24m":      (32.0, 16.0, 1.16),
    "mac_cascading_terrace_podium_16m":  (32.0, 26.0, 1.16),
    "mac_recessed_hangar_canyon_20m":    (28.0, 16.0, 1.16),
    "mac_twin_shaft_collar_16m":         (30.0, 20.0, 1.16),
    "mac_crown_swept_sail_28m":          (36.0, 18.0, 1.16),
    "mac_crown_split_monolith_24m":      (28.0, 18.0, 1.16),
    "mac_crown_terraced_observatory_20m":(32.0, 22.0, 1.16),
    "mac_crown_cantilever_helideck_16m": (42.0, 28.0, 1.18),
    "mac_crown_foundry_stacks_24m":      (34.0, 20.0, 1.16),
    "mac_civic_spire_needle_36m":        (32.0, 14.0, 1.22),
}


def render_macro_catalogue(
    scene: bpy.types.Scene,
    macro_cache: dict[str, dict[str, Any]],
    mk_cache: dict[str, bpy.types.Mesh],
    out_path: str,
    samples: int = 64,
) -> None:
    """Renders all 18 multi-floor macro modules into a crisp 6x3 16:9 studio catalogue sheet."""
    cols, rows = 6, 3
    tile_w, tile_h = 384, 412
    pad_x, pad_y = 14, 14
    header_h = 68
    sheet_w = pad_x + cols * (tile_w + pad_x)
    sheet_h = header_h + pad_y + rows * (tile_h + pad_y)

    canvas = np.full((sheet_h, sheet_w, 3), (11, 14, 20), dtype=np.uint8)
    draw_rect(canvas, 0, 0, sheet_w, header_h, (17, 22, 31))
    draw_rect(canvas, 0, header_h - 3, sheet_w, header_h, (72, 202, 250))
    draw_text(canvas, "MULTI-FLOOR MACRO ARCHITECTURAL KIT (18 MODULES | 12M-36M + MICRO_KIT DETAIL)", 24, 18, scale=3, col=(240, 244, 250))

    total_tris = sum(macro_cache[s["id"]]["total_tris"] for s in mac.MACRO_CATALOG)
    stats_str = f"18 MODULES | {total_tris:,d} COMBINED TRIS"
    draw_text(canvas, stats_str, sheet_w - len(stats_str) * 12 - 24, 24, scale=2, col=(118, 226, 252))

    configure_cycles(scene, width=tile_w, height=tile_h, samples=samples, exposure=0.52)
    studio_mats = mac.build_macro_theme_materials("studio")

    for idx, spec in enumerate(mac.MACRO_CATALOG):
        mid = spec["id"]
        cat_tag, cat_col = CAT_LABELS[spec["category"]]
        r, c = idx // cols, idx % cols

        clear_scene_keep_caches(scene)
        set_gradient_world(scene, horizon=(0.28, 0.34, 0.44), zenith=(0.09, 0.14, 0.22), ground=(0.06, 0.08, 0.11), strength=1.05)
        objs = mac.stamp_macro(macro_cache, mk_cache, mid, loc=(0.0, 0.0, 0.0), mat_overrides=studio_mats)
        bpy.context.view_layer.update()
        bmin, bmax = objs_world_bounds(objs)
        center = (bmin + bmax) * 0.5
        ext = bmax - bmin
        radius = max(4.0, ext.length * 0.5)

        add_studio_floor(scene, z=min(0.0, bmin.z) - 0.04, size=max(160.0, radius * 12.0), center=(center.x, center.y))
        add_light(scene, "KeySun", "SUN", center + Vector((-radius * 2.0, -radius * 2.2, radius * 2.1)), energy=4.8, color=(1.0, 0.94, 0.84), target=center, angle_deg=2.2)
        add_light(scene, "CoolFill", "SUN", center + Vector((radius * 2.4, -radius * 1.0, radius * 1.4)), energy=1.85, color=(0.68, 0.85, 1.0), target=center, angle_deg=7.5)
        add_light(scene, "RimSun", "SUN", center + Vector((radius * 0.8, radius * 2.5, radius * 1.8)), energy=2.1, color=(0.88, 0.95, 1.0), target=center, angle_deg=4.5)

        az_deg, el_deg, d_mult = CATALOG_CAM_OVERRIDES.get(mid, (34.0, 18.0, 1.18))
        az, el = math.radians(az_deg), math.radians(el_deg)
        lens = 44.0
        vfov = 2.0 * math.atan((36.0 * tile_h / tile_w) / (2.0 * lens))
        hfov = 2.0 * math.atan(36.0 / (2.0 * lens))
        dist = max((ext.z * 0.54) / math.tan(vfov * 0.5), (math.hypot(ext.x, ext.y) * 0.48) / math.tan(hfov * 0.5)) * 1.12 * d_mult
        eye = center + Vector((
            math.sin(az) * math.cos(el) * dist,
            -math.cos(az) * math.cos(el) * dist,
            math.sin(el) * dist,
        ))
        set_camera(scene, eye, center + Vector((0.0, 0.0, -ext.z * 0.02)), lens=lens)
        tile_rgb = render_to_u8(scene)

        x0 = pad_x + c * (tile_w + pad_x)
        y0 = header_h + pad_y + r * (tile_h + pad_y)
        draw_rect(canvas, x0 - 2, y0 - 2, x0 + tile_w + 2, y0 + tile_h + 2, (38, 48, 62))
        canvas[y0:y0 + tile_h, x0:x0 + tile_w] = tile_rgb

        # Top-left category & floor span pill
        pill_txt = f"{cat_tag} ({spec['floors']}F)"
        pw = len(pill_txt) * 6 + 18
        draw_rect(canvas, x0 + 6, y0 + 6, x0 + 6 + pw, y0 + 25, (12, 16, 22))
        draw_rect(canvas, x0 + 6, y0 + 6, x0 + 12, y0 + 25, cat_col)
        draw_text(canvas, pill_txt, x0 + 16, y0 + 10, scale=1, col=cat_col)

        # Top-right exact tri count badge
        tris = macro_cache[mid]["total_tris"]
        n_mic = macro_cache[mid]["micro_instances"]
        t_lbl = f"{tris // 1000}K TRIS | {n_mic} MK"
        bw = len(t_lbl) * 6 + 12
        draw_rect(canvas, x0 + tile_w - bw - 6, y0 + 6, x0 + tile_w - 6, y0 + 25, (12, 16, 22))
        draw_text(canvas, t_lbl, x0 + tile_w - bw, y0 + 10, scale=1, col=(244, 208, 118))

        # Bottom label ribbon with module ID
        draw_rect(canvas, x0, y0 + tile_h - 30, x0 + tile_w, y0 + tile_h, (12, 16, 22))
        draw_rect(canvas, x0, y0 + tile_h - 30, x0 + tile_w, y0 + tile_h - 28, (48, 60, 76))
        short_id = mid.replace("mac_", "")
        draw_text(canvas, short_id, x0 + 8, y0 + tile_h - 21, scale=1, col=(238, 244, 250))
        sz = macro_cache[mid]["size_m"]
        dim_txt = f"{int(round(sz[0]))}X{int(round(sz[1]))}X{int(round(sz[2]))}M"
        draw_text(canvas, dim_txt, x0 + tile_w - len(dim_txt) * 6 - 8, y0 + tile_h - 21, scale=1, col=(144, 196, 232))
        print(f"  [cat {idx+1:02d}/18] {mid:34s} rendered ({tris:,d} tris)", flush=True)

    save_rgb_jpeg(out_path, canvas, quality=94)
    print(f"[preview_macro_arch_kit] Saved 18-module catalogue: {out_path}", flush=True)


# ---------------------------------------------------------------------------
# RENDER 2: 3x2 Studio Showcase of 6 Cohesive Multi-Floor Hero Buildings
# ---------------------------------------------------------------------------
HERO_CAM_OVERRIDES: dict[str, tuple[float, float, float]] = {
    "01_sovereign_spire":   (34.0, 13.0, 1.06),
    "02_corporate_skyprow": (44.0, 15.0, 1.08),
    "03_starport_citadel":  (30.0, 16.0, 1.08),
    "04_skyvault_exchange": (26.0, 14.0, 1.08),
    "05_foundry_monolith":  (38.0, 16.0, 1.08),
    "06_frontier_keep":     (34.0, 18.0, 1.10),
}


def render_six_buildings_showcase(
    scene: bpy.types.Scene,
    macro_cache: dict[str, dict[str, Any]],
    mk_cache: dict[str, bpy.types.Mesh],
    out_path: str,
    samples: int = 96,
) -> None:
    """Renders 6 radically distinct cohesive hero buildings (76m-182m) into a 3x2 studio showcase."""
    cols, rows = 3, 2
    pw, ph = 620, 492
    pad = 14
    header_h = 66
    W = pad + cols * (pw + pad)
    H = header_h + pad + rows * (ph + pad)

    canvas = np.full((H, W, 3), (10, 13, 19), dtype=np.uint8)
    draw_rect(canvas, 0, 0, W, header_h, (16, 21, 30))
    draw_rect(canvas, 0, header_h - 3, W, header_h, (246, 174, 62))
    draw_text(canvas, "6 COHESIVE MULTI-FLOOR HERO BUILDINGS (ZERO STACKED-PANCAKE MONOTONY | MACRO + MICRO_KIT)", 20, 20, scale=2, col=(242, 246, 252))

    configure_cycles(scene, width=pw, height=ph, samples=samples, exposure=0.46)

    for idx, spec in enumerate(mac.HERO_BUILDINGS):
        bid = spec["id"]
        r, c = idx // cols, idx % cols
        clear_scene_keep_caches(scene)

        # Sleek twilight-studio architectural backdrop so glowing glass & titanium edges pop!
        set_gradient_world(
            scene,
            horizon=(0.38, 0.44, 0.54),
            zenith=(0.06, 0.11, 0.22),
            ground=(0.05, 0.07, 0.10),
            strength=1.08,
        )
        col = bpy.data.collections.new(bid)
        scene.collection.children.link(col)
        root, objs, meta = spec["builder"](macro_cache, mk_cache, col)
        bpy.context.view_layer.update()

        bmin, bmax = objs_world_bounds(objs)
        # Keep studio floor at Z = 0.0 (burial skirts sink cleanly below Z=0!)
        bmin_vis = Vector((bmin.x, bmin.y, 0.0))
        center = (bmin_vis + bmax) * 0.5
        ext = bmax - bmin_vis

        add_studio_floor(scene, z=0.0, size=900.0, center=(center.x, center.y))
        # Warm golden architectural key sun + cool sky bounce + dramatic rim light!
        add_light(scene, "KeySun", "SUN", center + Vector((-180, -210, 170)), energy=5.2, color=(1.0, 0.88, 0.72), target=center, angle_deg=1.8)
        add_light(scene, "SkyFill", "SUN", center + Vector((210, -110, 150)), energy=1.85, color=(0.64, 0.82, 1.0), target=center, angle_deg=8.0)
        add_light(scene, "RimSun", "SUN", center + Vector((60, 240, 160)), energy=2.15, color=(0.86, 0.94, 1.0), target=center, angle_deg=4.0)

        az_deg, el_deg, d_mult = HERO_CAM_OVERRIDES.get(bid, (34.0, 14.0, 1.06))
        az, el = math.radians(az_deg), math.radians(el_deg)
        # Exact vertical + horizontal FOV fit so 100% of every building (base to 182m spire tip) fits with margin!
        lens = 38.0
        vfov = 2.0 * math.atan((36.0 * ph / pw) / (2.0 * lens))
        hfov = 2.0 * math.atan(36.0 / (2.0 * lens))
        half_h = ext.z * 0.55
        half_w = math.hypot(ext.x, ext.y) * 0.50
        dist = max(half_h / math.tan(vfov * 0.5), half_w / math.tan(hfov * 0.5)) * 1.15 * d_mult
        eye = center + Vector((
            math.sin(az) * math.cos(el) * dist,
            -math.cos(az) * math.cos(el) * dist,
            math.sin(el) * dist,
        ))
        set_camera(scene, eye, center + Vector((0.0, 0.0, -ext.z * 0.03)), lens=lens)
        panel_rgb = render_to_u8(scene)

        tris = total_rendered_tris(objs)
        x0 = pad + c * (pw + pad)
        y0 = header_h + pad + r * (ph + pad)
        draw_rect(canvas, x0 - 2, y0 - 2, x0 + pw + 2, y0 + ph + 2, (46, 56, 72))
        canvas[y0:y0 + ph, x0:x0 + pw] = panel_rgb

        # Crisp caption bar
        draw_rect(canvas, x0, y0 + ph - 36, x0 + pw, y0 + ph, (12, 16, 22))
        draw_rect(canvas, x0, y0 + ph - 36, x0 + pw, y0 + ph - 34, (72, 198, 248))
        draw_text(canvas, spec["title"], x0 + 10, y0 + ph - 24, scale=1, col=(242, 246, 252))
        tr_lbl = f"{tris // 1000:,d}K TRIS | {len(objs)} INST"
        draw_text(canvas, tr_lbl, x0 + pw - len(tr_lbl) * 6 - 10, y0 + ph - 24, scale=1, col=(246, 198, 92))
        print(f"  [hero {idx+1}/6] {spec['title']} -> {tris:,d} tris, {len(objs)} objs", flush=True)

    save_rgb_jpeg(out_path, canvas, quality=94)
    print(f"[preview_macro_arch_kit] Saved 6-building hero showcase: {out_path}", flush=True)


# ---------------------------------------------------------------------------
# RENDER 3: Breathtaking Golden/Blue-Hour City District Skyline Vista
# ---------------------------------------------------------------------------
def _build_district_plaza_and_waterfront(
    col: bpy.types.Collection,
    mk_cache: dict[str, bpy.types.Mesh],
    mats: dict[str, bpy.types.Material],
) -> None:
    """Constructs a cohesive terraced civic starport plaza, reflective canal basin,
    distant mountain horizon ridges, and `micro_kit` streetscape promenade!"""
    b = mac.MacroBuilder("District_Plaza_Ground")
    # Main grand civic promenade terrace deck (Z = 0.0, spanning X=-240..+240, Y=-110..+240)
    b.chamfer_box((0.0, 70.0, -2.5), (460.0, 320.0, 5.0), cut=8.0, mat="mk_concrete", bucket="macro_heavy")
    # Sunken stepped waterfront apron & reflecting canal along the foreground (Y = -95..-145)
    b.chamfer_box((0.0, -58.0, -0.35), (150.0, 68.0, 0.70), cut=4.0, mat="mk_gunmetal", bucket="macro_heavy")
    # Raised architectural civic promenade causeways & glowing cyan/warm plaza curb ribs!
    for cx in (-36.0, 0.0, 36.0):
        b.box((cx, -24.0, 0.04), (6.0, 88.0, 0.10), "mk_armor_hull", bucket="plate")
        b.box((cx - 3.1, -24.0, 0.06), (0.14, 84.0, 0.08), "mk_emissive_cyan", bucket="raw")
        b.box((cx + 3.1, -24.0, 0.06), (0.14, 84.0, 0.08), "mk_emissive_cyan", bucket="raw")

    # Foreground Starport Apron Landing Pad (26m x 26m) using `make_scifi_pad_material()` (ZERO 'H'!)
    pad_cx, pad_cy = -14.0, -72.0
    b.chamfer_box((pad_cx, pad_cy, 0.14), (29.6, 29.6, 0.36), cut=3.4, mat="mk_gunmetal", bucket="macro_heavy")
    b.pad_deck_quad((pad_cx, pad_cy, 0.34), 25.6, 25.6, mat="mac_pad_surface")
    # Subtle glowing perimeter taxiway border around the plaza starport apron
    for sy in (-14.6, 14.6):
        b.box((pad_cx, pad_cy + sy, 0.33), (22.0, 0.18, 0.08), "mk_emissive_amber", bucket="raw")

    # Sculpted waterfront seawall retaining cliff dropping down to reflective twilight harbor water (Z = -4.2m)!
    b.chamfer_box((0.0, -96.0, -2.1), (520.0, 6.0, 4.2), cut=1.2, mat="mk_armor_hull", bucket="macro_heavy")
    b.box((0.0, -99.1, -0.45), (420.0, 0.25, 0.22), "mk_emissive_cyan", bucket="raw")

    plaza_mesh = b.finish(mats)
    plaza_obj = bpy.data.objects.new("District_Plaza_Ground", plaza_mesh)
    col.objects.link(plaza_obj)

    # Reflective twilight harbor water plane catching golden & cyan skyscraper reflections!
    water_mat = bpy.data.materials.new("MAC_TwilightWater")
    water_mat.use_nodes = True
    nt = water_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.014, 0.030, 0.058, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.055
    bsdf.inputs["Metallic"].default_value = 0.16
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 48.0
    noise.inputs["Detail"].default_value = 6.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    wm = bpy.data.meshes.new("TwilightHarborWater")
    wm.from_pydata([(-1200, -1200, -4.0), (1200, -1200, -4.0), (1200, 1200, -4.0), (-1200, 1200, -4.0)], [], [(0, 1, 2, 3)])
    wm.materials.append(water_mat)
    wobj = bpy.data.objects.new("TwilightHarborWater", wm)
    col.objects.link(wobj)

    # Distant dark-slate coastal alpine horizon ridge silhouettes (smooth, subtle, ZERO stark white triangles!)
    rng = np.random.default_rng(42)
    bm = bmesh.new()
    nx, ny = 96, 24
    grid = []
    for iy in range(ny):
        row = []
        ty = iy / (ny - 1)
        y = 320.0 + ty * 680.0
        for ix in range(nx):
            tx = ix / (nx - 1)
            x = -960.0 + tx * 1920.0
            env = math.sin(tx * math.pi) ** 0.7 * math.sin(ty * math.pi)
            h = -10.0 + env * (
                82.0
                + 48.0 * abs(math.sin(x * 0.0085 + 0.5) * math.cos(y * 0.0045))
                + 24.0 * abs(math.sin(x * 0.022 + y * 0.011))
                + 8.0 * rng.random()
            )
            row.append(bm.verts.new(Vector((x, y, h))))
        grid.append(row)
    for iy in range(ny - 1):
        for ix in range(nx - 1):
            bm.faces.new([grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_mesh = bpy.data.meshes.new("DistantAlpineRidges")
    bm.to_mesh(m_mesh)
    bm.free()
    m_mesh.polygons.foreach_set("use_smooth", [True] * len(m_mesh.polygons))
    m_mat = pbr.get_layered_material(
        "MAC_DistantPeaks", "concrete_brutalist", tint=(0.14, 0.19, 0.28),
        climate="none", climate_amount=0.0, wealth=0.50, wear=0.45,
        uv_scale=0.015, triplanar=True, rough_bias=0.22, metallic_override=0.0, bump_strength=0.45,
    )
    m_mesh.materials.append(m_mat)
    m_obj = bpy.data.objects.new("DistantAlpineRidges", m_mesh)
    col.objects.link(m_obj)

    # Stamp `micro_kit` streetscape details around the foreground starport apron & promenade!
    asm = mk.MicroAssembler(mk_cache, collection=col, mat_overrides=mats)
    for x in (-26.0, -18.0, -10.0, -2.0):
        asm.stamp("mk_deck_curb_edge_4m", loc=(x, -86.2, 0.32))
    for x in (-27.8, -0.2):
        for y in (-84.0, -72.0, -60.0):
            asm.stamp("mk_deck_strobe_bollard", loc=(x, y, 0.32), scale=1.18)
    for x in (-29.5, 1.5):
        asm.stamp("mk_floodlight_bank", loc=(x, -82.0, 0.34), rot_deg=(12.0, 0.0, 35.0 if x < -14 else -35.0), scale=1.30)
    for x in (-68.0, -60.0, -52.0, -44.0, 12.0, 20.0, 28.0, 36.0, 44.0):
        asm.stamp("mk_safety_rail_4m", loc=(x, -92.6, 0.0), scale=1.15)
    asm.stamp("mk_taxiway_guide_strip", loc=(pad_cx, -84.2, 0.34), rot_deg=(0.0, 0.0, 90.0), scale=1.30)
    asm.stamp("mk_maglock_deck_pit", loc=(pad_cx, pad_cy, 0.35), scale=1.30)
    asm.stamp("mk_holo_sign_housing", loc=(6.5, -72.0, 3.6), rot_deg=(0.0, 0.0, -24.0), scale=1.55)
    asm.stamp("mk_ibeam_column_4m", loc=(6.5, -71.8, 0.0), scale=(1.0, 1.0, 1.0))


def render_cohesive_skyline_vista(
    scene: bpy.types.Scene,
    macro_cache: dict[str, dict[str, Any]],
    mk_cache: dict[str, bpy.types.Mesh],
    out_path: str,
    samples: int = 96,
) -> None:
    """RENDER 3 (1600x900): Golden/Blue-Hour Cohesive Multi-Floor City District Vista + Wyvern V4.5!"""
    clear_scene_keep_caches(scene)
    configure_cycles(scene, width=1600, height=900, samples=samples, exposure=0.20, file_format="JPEG")

    # Dramatic Golden/Blue-Hour Twilight Sky + Subtle Atmospheric Depth Mist!
    set_gradient_world(
        scene,
        horizon=(0.94, 0.50, 0.22),
        zenith=(0.018, 0.062, 0.20),
        ground=(0.03, 0.06, 0.12),
        strength=0.72,
        mist_density=0.00018,
        mist_color=(0.74, 0.72, 0.84),
        mist_center=(0.0, 140.0, 120.0),
        mist_size=(1600.0, 1600.0, 540.0),
    )

    col = bpy.data.collections.new("SkylineDistrict")
    scene.collection.children.link(col)
    plaza_mats = mac.build_macro_theme_materials("starport_citadel")
    civic_mats = mac.build_macro_theme_materials("sovereign_arctic")
    _build_district_plaza_and_waterfront(col, mk_cache, plaza_mats)

    # Master-Planned Wide Amphitheater Skyline Composition (ALL 6 HERO BUILDINGS UNOBSTRUCTED!)
    placements = [
        (mac.build_hero_sovereign_spire,   (  -4.0,  88.0, 0.0), (0.0, 0.0,   8.0)),  # 182m Sovereign Flared Spire (Center Hero Peak!)
        (mac.build_hero_skyvault_exchange, (  74.0,  58.0, 0.0), (0.0, 0.0, -24.0)),  # 152m Twin-Shaft Skyvault Exchange (Right Hero!)
        (mac.build_hero_corporate_skyprow, ( -76.0,  34.0, 0.0), (0.0, 0.0,  32.0)),  # 140m Corporate Skyprow HQ (Left Midground!)
        (mac.build_hero_starport_citadel,  (  98.0, -16.0, 0.0), (0.0, 0.0, -38.0)),  # 111m Starport Arch Citadel (Right Gateway!)
        (mac.build_hero_foundry_monolith,  (-136.0,  76.0, 0.0), (0.0, 0.0,  22.0)),  # 121m Brutalist Foundry Monolith (Far-Left Anchor!)
        (mac.build_hero_frontier_keep,     (-106.0, -26.0, 0.0), (0.0, 0.0,  38.0)),  #  76m Frontier Guild Keep (Left Gateway!)
    ]
    total_tris = 0
    for fn, loc, rot_d in placements:
        _, b_objs, meta = fn(macro_cache, mk_cache, col, loc=loc, rot_deg=rot_d)
        total_tris += total_rendered_tris(b_objs)

    # Clear Urban Scale Variety: Mid-Scale 3-5 Storey Terraced Waterfront Civic Pavilions (16m-36m)!
    mac.stamp_macro(macro_cache, mk_cache, "mac_cascading_terrace_podium_16m", loc=(34.0, -56.0, 0.0), rot_deg=(0.0, 0.0, -32.0), scale=(0.82, 0.82, 0.90), collection=col, mat_overrides=civic_mats)
    mac.stamp_macro(macro_cache, mk_cache, "mac_crown_terraced_observatory_20m", loc=(34.0, -56.0, 14.2), rot_deg=(0.0, 0.0, -32.0), scale=(0.62, 0.62, 0.68), collection=col, mat_overrides=civic_mats)
    mac.stamp_macro(macro_cache, mk_cache, "mac_cascading_terrace_podium_16m", loc=(-56.0, -64.0, 0.0), rot_deg=(0.0, 0.0, 26.0), scale=(0.80, 0.80, 0.82), collection=col, mat_overrides=plaza_mats)

    # Real 171k-tri sculpted Wyvern V4.5 landed prominently on the foreground terraced starport plaza apron!
    place_wyvern_v45(col, (-14.0, -72.0, 0.34), yaw_deg=-26.0, target_length_m=22.0, mats=plaza_mats)
    # Second Wyvern V4.5 docked high on the Starport Arch Citadel's cantilevered VIP flight deck!
    cit_ang = math.radians(-38.0)
    lx_pad, ly_pad = 24.0, -1.5
    wx_pad = 98.0 + lx_pad * math.cos(cit_ang) - ly_pad * math.sin(cit_ang)
    wy_pad = -16.0 + lx_pad * math.sin(cit_ang) + ly_pad * math.cos(cit_ang)
    place_wyvern_v45(col, (wx_pad, wy_pad, 76.8), yaw_deg=-128.0, target_length_m=15.0, mats=plaza_mats)

    # Golden-Hour Low-Angle Raking Sun + Cool Twilight Azure Sky Bounce + Balanced Architectural Practicals!
    add_light(scene, "GoldenSun", "SUN", (-340, -140, 88), energy=6.4, color=(1.0, 0.68, 0.34), target=(0.0, 20.0, 40.0), angle_deg=1.4)
    add_light(scene, "TwilightSkyFill", "SUN", (260, -120, 200), energy=1.45, color=(0.54, 0.78, 1.0), target=(-20.0, 30.0, 30.0), angle_deg=9.0)
    # Practical plaza floodlight pools highlighting the Wyvern V4.5 & mid-scale civic terrace (zero blown-out white!)
    add_light(scene, "PadSpot1", "SPOT", (-30.0, -86.0, 12.0), energy=22000.0, color=(0.86, 0.95, 1.0), target=(-14.0, -72.0, 2.0), size=1.8, spot_deg=72.0)
    add_light(scene, "PadSpot2", "SPOT", (4.0, -86.0, 12.0), energy=18000.0, color=(1.0, 0.84, 0.58), target=(-14.0, -72.0, 2.0), size=1.8, spot_deg=72.0)
    ap = add_light(scene, "AtriumWarmPool", "POINT", (-4.0, 76.0, 92.0), energy=14000.0, color=(1.0, 0.82, 0.52), size=4.0)
    ap.visible_glossy = False

    # Dynamic 3/4 Cinematic Vista Camera sweeping diagonally across the twilight harbor & Wyvern V4.5 into the staggered skyline!
    set_camera(scene, eye=(-62.0, -198.0, 30.0), target=(12.0, 16.0, 56.0), lens=26.0)
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[preview_macro_arch_kit] Saved cohesive skyline vista: {out_path} ({time.time() - t0:.1f}s, {total_tris:,d} bldg tris)", flush=True)


# ---------------------------------------------------------------------------
# RENDER 4: Dramatic Telephoto Macro-to-Micro Detail Close-Up
# ---------------------------------------------------------------------------
def render_macro_to_micro_closeup(
    scene: bpy.types.Scene,
    macro_cache: dict[str, dict[str, Any]],
    mk_cache: dict[str, bpy.types.Mesh],
    out_path: str,
    samples: int = 96,
) -> None:
    """RENDER 4 (1600x900): Dramatic telephoto close-up framing where the sweeping 32m flared
    corner mega-buttress & 20m parabolic entry arch meet stamped `micro_kit` Warren trusses,
    bolted pipe manifolds, caged floodlights, hydraulic actuators & `HANGAR BAY 01` signage!
    """
    clear_scene_keep_caches(scene)
    configure_cycles(scene, width=1600, height=900, samples=samples, exposure=0.22, file_format="JPEG")

    set_gradient_world(
        scene,
        horizon=(0.82, 0.48, 0.24),
        zenith=(0.025, 0.072, 0.20),
        ground=(0.04, 0.06, 0.09),
        strength=0.74,
    )

    col = bpy.data.collections.new("MacroMicroCloseup")
    scene.collection.children.link(col)
    mats = mac.build_macro_theme_materials("starport_citadel")

    # Crisp dark-concrete starport plaza deck + backing tower facade wall so no empty void appears behind the arch!
    b_bg = mac.MacroBuilder("Closeup_Plaza_And_Backing")
    b_bg.chamfer_box((0.0, -6.0, -1.0), (180.0, 160.0, 2.0), cut=2.0, mat="mk_concrete", bucket="macro_heavy")
    b_bg.pad_deck_quad((10.5, -17.5, 0.04), 19.0, 19.0, mat="mac_pad_surface")
    # Recessed dark illuminated grand interior concourse behind the 20m parabolic entry arch!
    b_bg.chamfer_box((0.0, 14.0, 22.0), (58.0, 8.0, 46.0), cut=1.2, mat="mk_armor_hull", bucket="macro_heavy")
    b_bg.curtain_glass_bay((0.0, 9.6, 11.5), 20.0, 17.0, depth=2.0, n_mullions_x=5, n_decks_z=3, facing="-Y", lit_mask=(1, 1, 1))
    bg_mesh = b_bg.finish(mats)
    bg_obj = bpy.data.objects.new("Closeup_Plaza_And_Backing", bg_mesh)
    col.objects.link(bg_obj)

    # HERO MACRO JUNCTION:
    # 1. Soaring 20m Parabolic Civic/Starport Entry Arch Portal centered at (0, 0, 0)
    mac.stamp_macro(macro_cache, mk_cache, "mac_monumental_arch_portal_20m", loc=(0.0, 0.0, 0.0), collection=col, mat_overrides=mats)
    # 2. Sweeping 32m Flared Corner Mega-Buttress curving right alongside the left pier at (-14.2, -1.2, 0)!
    mac.stamp_macro(macro_cache, mk_cache, "mac_flared_mega_buttress_32m", loc=(-14.2, -1.2, 0.0), rot_deg=(0.0, 0.0, -18.0), collection=col, mat_overrides=mats)
    # 3. Continuous 28m Battered Arcology Wall rising above the 20m portal (Z = 20..48m) for seamless vertical continuity!
    mac.stamp_macro(macro_cache, mk_cache, "mac_battered_arcology_wall_28m", loc=(0.0, 3.8, 20.0), scale=(1.55, 1.0, 1.0), collection=col, mat_overrides=mats)
    # 4. Cantilevered Skyprow Overhang jutting overhead on the upper right (Z = 20m) framing the top edge!
    mac.stamp_macro(macro_cache, mk_cache, "mac_cantilever_skyprow_16m", loc=(18.5, 2.0, 19.5), rot_deg=(0.0, 0.0, 20.0), scale=0.88, collection=col, mat_overrides=mats)

    # HYPER-DETAILED `micro_kit` FOREGROUND ARCHITECTURAL BRIDGE & MECHANICAL JUNCTION
    # Connecting the 32m Flared Buttress footing straight into the 20m Parabolic Arch pier!
    asm = mk.MicroAssembler(mk_cache, collection=col, mat_overrides=mats)
    asm.line("mk_warren_truss_4m", (-10.8, -6.4, 5.2), (-6.8, -6.4, 5.2), count=2)
    asm.line("mk_catwalk_grate_4m", (-10.8, -6.4, 5.82), (-6.8, -6.4, 5.82), count=2)
    asm.line("mk_safety_rail_4m", (-10.8, -7.08, 5.82), (-6.8, -7.08, 5.82), count=2)
    asm.stamp("mk_gusset_node_cluster", loc=(-12.6, -6.4, 5.2), scale=1.18)
    asm.stamp("mk_gusset_node_cluster", loc=(-8.8, -6.4, 5.2), scale=1.15)
    # Pressurized tri-pipe coolant manifold + elbow + red shutoff valve & pressure gauges!
    asm.line("mk_pipe_bundle_4m", (-10.6, -7.1, 4.15), (-6.6, -7.1, 4.15), count=2)
    asm.stamp("mk_pipe_elbow_manifold", loc=(-12.6, -7.1, 4.15), rot_deg=(0.0, 0.0, 90.0))
    asm.stamp("mk_hydraulic_actuator", loc=(-11.6, -8.4, 2.8), rot_deg=(0.0, -32.0, 14.0), scale=1.15)
    # Crisp `HANGAR BAY 01` signage housing + caged floodlights + apron bollards right in hero focus!
    asm.stamp("mk_holo_sign_housing", loc=(-8.8, -7.35, 6.65), scale=1.25)
    asm.stamp("mk_floodlight_bank", loc=(-11.8, -10.8, 0.04), rot_deg=(34.0, 0.0, -18.0), scale=1.18)
    asm.stamp("mk_floodlight_bank", loc=(-5.8, -9.8, 0.04), rot_deg=(28.0, 0.0, 14.0), scale=1.12)
    asm.stamp("mk_deck_strobe_bollard", loc=(-6.5, -10.8, 0.04), scale=1.15)
    asm.stamp("mk_deck_strobe_bollard", loc=(-12.8, -12.0, 0.04), scale=1.15)
    asm.stamp("mk_switchgear_box", loc=(-9.4, -6.15, 0.34), scale=1.08)

    # Sculpted Wyvern V4.5 parked in the right foreground apron giving unmistakable aerospace scale!
    place_wyvern_v45(col, (9.2, -16.8, 0.06), yaw_deg=-132.0, target_length_m=17.5, mats=mats)

    # Dramatic Raking Golden Key Light + Cool Blue Bounce + Tasteful Warm Arch Pool (ZERO glossy orb or blown-out white!)
    add_light(scene, "CloseKeySun", "SUN", (-120, -90, 62), energy=5.0, color=(1.0, 0.76, 0.44), target=(-4.0, -4.0, 8.0), angle_deg=1.4)
    add_light(scene, "CloseCoolFill", "SUN", (110, -60, 85), energy=1.45, color=(0.56, 0.78, 1.0), target=(-6.0, -4.0, 8.0), angle_deg=7.0)
    arch_pt = add_light(scene, "ArchWarmPool", "POINT", (0.0, 1.5, 11.5), energy=6500.0, color=(1.0, 0.80, 0.48), size=3.0)
    arch_pt.visible_glossy = False
    mic_sp = add_light(scene, "MicroSpot", "SPOT", (-6.0, -17.0, 9.0), energy=8500.0, color=(0.86, 0.94, 1.0), target=(-9.5, -6.5, 5.0), size=1.4, spot_deg=68.0)
    mic_sp.visible_glossy = False

    # Hero Architectural Telephoto Compression Camera framing sweeping 32m buttress + 20m arch + micro_kit + Wyvern!
    set_camera(scene, eye=(-12.6, -34.5, 5.6), target=(-2.2, -3.5, 8.8), lens=34.0)
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[preview_macro_arch_kit] Saved macro-to-micro detail close-up: {out_path} ({time.time() - t0:.1f}s)", flush=True)


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------
def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Build, export & render SpaceGame Multi-Floor Macro Architectural Kit")
    ap.add_argument("--out-dir", default=OUT_DIR)
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--cat-samples", type=int, default=64)
    ap.add_argument("--skip-export", action="store_true")
    ap.add_argument("--only", default="all", help="all | catalogue | buildings | vista | closeup")
    args = ap.parse_args(argv)

    os.makedirs(args.out_dir, exist_ok=True)
    t_start = time.time()
    scene = bpy.context.scene

    print("[preview_macro_arch_kit] Building Tier-1 micro_kit cache (50 parts)...", flush=True)
    studio_mats = mac.build_macro_theme_materials("studio")
    mk_cache = mk.build_micro_kit_cache(theme_mats=studio_mats, export_dir=None, verbose=False)
    print(f"[preview_macro_arch_kit] Tier-1 micro_kit ready ({len(mk_cache)} parts).", flush=True)

    print("[preview_macro_arch_kit] Building 18 Multi-Floor Macro Architectural Mega-Modules...", flush=True)
    macro_cache = mac.build_macro_kit_cache(
        mk_cache,
        theme_mats=studio_mats,
        export_dir=None if args.skip_export else args.out_dir,
        verbose=True,
    )

    only_set = {x.strip().lower() for x in args.only.split(",") if x.strip()}
    if "all" in only_set or "catalogue" in only_set:
        render_macro_catalogue(
            scene, macro_cache, mk_cache,
            os.path.join(args.out_dir, "mac_1_macro_modules_catalogue.jpg"),
            samples=args.cat_samples,
        )
    if "all" in only_set or "buildings" in only_set:
        render_six_buildings_showcase(
            scene, macro_cache, mk_cache,
            os.path.join(args.out_dir, "mac_2_six_cohesive_buildings_showcase.jpg"),
            samples=args.samples,
        )
    if "all" in only_set or "vista" in only_set:
        render_cohesive_skyline_vista(
            scene, macro_cache, mk_cache,
            os.path.join(args.out_dir, "mac_3_cohesive_skyline_vista.jpg"),
            samples=args.samples,
        )
    if "all" in only_set or "closeup" in only_set:
        render_macro_to_micro_closeup(
            scene, macro_cache, mk_cache,
            os.path.join(args.out_dir, "mac_4_macro_to_micro_detail_closeup.jpg"),
            samples=args.samples,
        )

    print(f"[preview_macro_arch_kit] ALL DONE in {time.time() - t_start:.1f}s -> {args.out_dir}", flush=True)


if __name__ == "__main__":
    main()
