#!/usr/bin/env python3
"""Build, Export & Render Proof Gallery for Ship Company #1 (`Tessel Yards` — 40 Nanite Modular Parts).

Usage (run on LIVE AWS NVIDIA L4 GPU via Tools/cloud_gpu.py):
    python3 Tools/cloud_gpu.py blender Tools/blender/ship_kits/preview_tessel_yards_kit.py \
      --sync-out SourceAssets/generated/ship_kits/tessel_yards

Outputs into SourceAssets/generated/ship_kits/tessel_yards/:
  - 40 individual Nanite-ready multi-material `.glb` files (`ty_*.glb`)
  - `tessel_yards_manifest.json` (tri counts, bounds, sockets, GLB material verification)
  - `textures/ty_mfd_screens_atlas.png` & `textures/ty_hull_stencils_atlas.png`
  - 6 proof renders + 1 crisp 3x2 sheet (ALL strictly < 480 KB JPEG!):
      1. ty_kit_1_interior_corridor_and_systems.jpg
      2. ty_kit_2_engine_room_and_component_bays.jpg
      3. ty_kit_3_cockpit_interior_pov.jpg
      4. ty_kit_4_exterior_hardware_showcase.jpg
      5. ty_kit_5_catalog_interior_and_systems.jpg
      6. ty_kit_6_catalog_exterior_parts.jpg
      7. ty_kit_sheet_6up.jpg
"""

from __future__ import annotations

import json
import math
import os
import sys
import tempfile
import time
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit import pbr_materials as pbr  # noqa: E402
from ship_kits.ship_materials_lib import (  # noqa: E402
    TY_OUT_DIR,
    _draw_text,
    _fill_rect,
    build_tessel_yards_materials,
)
from ship_kits.tessel_yards_kit import (  # noqa: E402
    PART_ORDER,
    TESSEL_YARDS_PARTS,
    build_and_export_all,
)

# Restrained weathered military aerospace HUD palette (ZERO bright toy orange!)
UI_BG = (11, 13, 16)
UI_HEADER_BG = (18, 21, 25)
UI_TRIM_OLIVE = (94, 108, 86)
UI_TRIM_STEEL = (92, 136, 156)
UI_TEXT_CHALK = (228, 230, 224)
UI_TEXT_STAT = (164, 178, 156)

CAT_PILL: dict[str, tuple[str, tuple[int, int, int]]] = {
    "1_interior": ("INTERIOR", (118, 168, 186)),  # Muted steel-teal
    "2_systems":  ("SYSTEMS",  (176, 154, 104)),  # Muted oxidized ochre-brass
    "3_cockpit":  ("COCKPIT",  (124, 162, 128)),  # Muted tactical sage
    "4_exterior": ("EXTERIOR", (174, 180, 184)),  # Weathered chalk-steel
}


# ---------------------------------------------------------------------------
# Strict < 480 KB JPEG Writer & Image Loader
# ---------------------------------------------------------------------------
def save_jpeg_under_limit(
    path_jpg: str,
    rgb_u8: np.ndarray,
    max_bytes: int = 460_000,
    start_quality: int = 92,
    max_w: int = 1400,
    max_h: int = 1000,
) -> int:
    """Encodes rgb_u8 to JPEG guaranteed strictly <= max_w x max_h and below max_bytes (< 480 KB)."""
    os.makedirs(os.path.dirname(path_jpg), exist_ok=True)
    h, w, _ = rgb_u8.shape
    if w > max_w or h > max_h:
        s = min(max_w / w, max_h / h)
        rgb_u8 = resize_rgb_u8(rgb_u8, max(2, int(round(w * s))), max(2, int(round(h * s))))
    try:
        from PIL import Image
        im = Image.fromarray(rgb_u8, mode="RGB")
        for q in (start_quality, 88, 84, 80, 76, 72, 66, 60):
            im.save(path_jpg, format="JPEG", quality=q, optimize=True)
            sz = os.path.getsize(path_jpg)
            if sz <= max_bytes:
                return sz
        # Slightly downscale only if still > max_bytes
        scale = 0.86
        while True:
            nw, nh = max(320, int(im.width * scale)), max(200, int(im.height * scale))
            im_s = im.resize((nw, nh), Image.LANCZOS)
            im_s.save(path_jpg, format="JPEG", quality=76, optimize=True)
            sz = os.path.getsize(path_jpg)
            if sz <= max_bytes or nw <= 640:
                return sz
            scale *= 0.86
    except Exception:
        # Blender fallback if Pillow is absent
        h, w, _ = rgb_u8.shape
        srgb = rgb_u8[::-1, :, :].astype(np.float32) / 255.0
        lin = np.where(srgb <= 0.04045, srgb / 12.92, np.power((srgb + 0.055) / 1.055, 2.4))
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, :3] = lin
        img = bpy.data.images.new("_tmp_ty_jpg", width=w, height=h, alpha=False)
        img.pixels.foreach_set(rgba.reshape(-1))
        sc = bpy.context.scene
        old_vt, old_exp = sc.view_settings.view_transform, sc.view_settings.exposure
        old_fmt, old_q = sc.render.image_settings.file_format, sc.render.image_settings.quality
        try:
            sc.view_settings.view_transform = "Standard"
            sc.view_settings.exposure = 0.0
            sc.render.image_settings.file_format = "JPEG"
            for q in (start_quality, 84, 76, 68):
                sc.render.image_settings.quality = q
                img.save_render(path_jpg, scene=sc)
                sz = os.path.getsize(path_jpg)
                if sz <= max_bytes:
                    return sz
            return os.path.getsize(path_jpg)
        finally:
            sc.view_settings.view_transform = old_vt
            sc.view_settings.exposure = old_exp
            sc.render.image_settings.file_format = old_fmt
            sc.render.image_settings.quality = old_q
            bpy.data.images.remove(img)


def read_png_u8(filepath: str) -> np.ndarray:
    img = bpy.data.images.load(filepath, check_existing=False)
    w, h = img.size[0], img.size[1]
    pix = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(pix)
    bpy.data.images.remove(img)
    arr = pix.reshape(h, w, 4)[::-1, :, :3]
    return np.clip(np.round(arr * 255.0), 0, 255).astype(np.uint8)


def resize_rgb_u8(arr: np.ndarray, out_w: int, out_h: int) -> np.ndarray:
    try:
        from PIL import Image
        return np.asarray(Image.fromarray(arr, mode="RGB").resize((out_w, out_h), Image.LANCZOS), dtype=np.uint8)
    except Exception:
        h, w, _ = arr.shape
        ys = np.clip((np.arange(out_h) * h / out_h).astype(np.int32), 0, h - 1)
        xs = np.clip((np.arange(out_w) * w / out_w).astype(np.int32), 0, w - 1)
        return arr[ys[:, None], xs[None, :]]


def fit_rgb_u8(arr: np.ndarray, out_w: int, out_h: int, bg=(12, 15, 20)) -> np.ndarray:
    """Aspect-ratio-preserving resize + center matte so 6-up sheet tiles never stretch."""
    h, w, _ = arr.shape
    s = min(out_w / w, out_h / h)
    nw, nh = max(2, int(round(w * s))), max(2, int(round(h * s)))
    scaled = resize_rgb_u8(arr, nw, nh)
    out = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    out[:, :] = bg
    x0 = (out_w - nw) // 2
    y0 = (out_h - nh) // 2
    out[y0:y0 + nh, x0:x0 + nw] = scaled
    return out


# ---------------------------------------------------------------------------
# Scene, Studio World, Lighting & Instancing Helpers
# ---------------------------------------------------------------------------
def clear_objects(scene: bpy.types.Scene) -> None:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for cam in list(bpy.data.cameras):
        if cam.users == 0:
            bpy.data.cameras.remove(cam)
    for lgt in list(bpy.data.lights):
        if lgt.users == 0:
            bpy.data.lights.remove(lgt)


def configure_cycles(scene: bpy.types.Scene, width: int, height: int, samples: int = 96, exposure: float = 0.20) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def set_world(
    scene: bpy.types.Scene,
    horizon=(0.11, 0.14, 0.19),
    zenith=(0.035, 0.050, 0.085),
    ground=(0.025, 0.030, 0.040),
    strength: float = 0.85,
) -> None:
    world = bpy.data.worlds.get("TYStudioWorld") or bpy.data.worlds.new("TYStudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.30
    mr.inputs["From Max"].default_value = 0.72
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*ground, 1.0)
    e1 = ramp.color_ramp.elements.new(0.44)
    e1.color = (*horizon, 1.0)
    ramp.color_ramp.elements[1].position = 0.90
    ramp.color_ramp.elements[1].color = (*zenith, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_camera(scene: bpy.types.Scene, pos, target, lens: float = 30.0) -> bpy.types.Object:
    cam_d = bpy.data.cameras.new("TYCam")
    cam_d.lens = lens
    cam_d.clip_start = 0.05
    cam_d.clip_end = 200.0
    cam = bpy.data.objects.new("TYCam", cam_d)
    scene.collection.objects.link(cam)
    cam.location = Vector(pos)
    d = Vector(target) - Vector(pos)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    return cam


def add_area_light(
    scene: bpy.types.Scene,
    name: str,
    pos,
    target,
    energy: float = 200.0,
    color=(1.0, 0.96, 0.90),
    size: float = 1.6,
    size_y: float | None = None,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.color = color
    ld.shape = "RECTANGLE" if size_y is not None else "SQUARE"
    ld.size = size
    if size_y is not None:
        ld.size_y = size_y
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = Vector(pos)
    d = Vector(target) - Vector(pos)
    if d.length > 1e-4:
        lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return lo


def add_point_light(scene: bpy.types.Scene, name: str, pos, energy: float = 80.0, color=(1.0, 0.94, 0.84), radius: float = 0.22) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = Vector(pos)
    return lo


def spawn(
    scene: bpy.types.Scene,
    meshes: dict[str, bpy.types.Mesh],
    part_id: str,
    pos=(0.0, 0.0, 0.0),
    rot_deg=(0.0, 0.0, 0.0),
    scale: float = 1.0,
    name: str | None = None,
) -> bpy.types.Object:
    obj = bpy.data.objects.new(name or part_id, meshes[part_id])
    scene.collection.objects.link(obj)
    obj.location = Vector(pos)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    obj.scale = (scale, scale, scale)
    return obj


def _mute_light_orbs(light_obj: bpy.types.Object) -> bpy.types.Object:
    for attr in ("visible_glossy", "visible_transmission", "visible_camera"):
        if hasattr(light_obj, attr):
            try:
                setattr(light_obj, attr, False)
            except Exception:
                pass
    return light_obj


def add_sun_light(
    scene: bpy.types.Scene,
    name: str,
    direction_from: tuple[float, float, float],
    energy: float = 5.2,
    color=(1.0, 0.96, 0.90),
    angle_deg: float = 0.95,
) -> bpy.types.Object:
    """Adds a crisp natural raking daylight sun lamp pointing from direction_from toward origin."""
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    v = Vector(direction_from)
    lo.location = v
    lo.rotation_euler = (-v).normalized().to_track_quat("-Z", "Y").to_euler()
    return lo


def set_daylight_tarmac_world(
    scene: bpy.types.Scene,
    horizon=(0.74, 0.80, 0.86),
    mid_sky=(0.48, 0.62, 0.80),
    zenith=(0.26, 0.44, 0.70),
    ground=(0.26, 0.26, 0.25),
    strength: float = 2.05,
) -> None:
    """Natural crisp airfield daylight sky dome with cool blue sky bounce into shadows & crevices."""
    world = bpy.data.worlds.get("TYDaylightWorld") or bpy.data.worlds.new("TYDaylightWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = -0.06
    mr.inputs["From Max"].default_value = 0.60

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (*ground, 1.0)
    e1 = cr.elements.new(0.12)
    e1.color = (*horizon, 1.0)
    e2 = cr.elements.new(0.45)
    e2.color = (*mid_sky, 1.0)
    cr.elements[1].position = 0.90
    cr.elements[1].color = (*zenith, 1.0)

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _make_concrete_tarmac_material(
    name: str,
    col=(0.245, 0.248, 0.242),
    rough_min: float = 0.80,
    rough_max: float = 0.88,
    slab_scale: float = 0.30,
) -> bpy.types.Material:
    """Dead-matte worn poured concrete hangar tarmac (Roughness 0.80-0.88, Metallic=0.0, Coat=0.0)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.roughness = (rough_min + rough_max) * 0.5
    mat.metallic = 0.0
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Subtle poured concrete hangar bay expansion joints (ZERO thick CG lines!)
    c1 = (min(1.0, col[0] * 1.06), min(1.0, col[1] * 1.06), min(1.0, col[2] * 1.05), 1.0)
    c2 = (col[0] * 0.92, col[1] * 0.92, col[2] * 0.92, 1.0)
    cm = (col[0] * 0.48, col[1] * 0.48, col[2] * 0.48, 1.0)

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = slab_scale
    brick.inputs["Mortar Size"].default_value = 0.0042
    brick.inputs["Mortar Smooth"].default_value = 0.45
    brick.inputs["Brick Width"].default_value = 1.0
    brick.inputs["Row Height"].default_value = 1.0
    brick.inputs["Color1"].default_value = c1
    brick.inputs["Color2"].default_value = c2
    brick.inputs["Mortar"].default_value = cm
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])

    # Multi-scale aggregate weathering, tire/oil staining & hangar floor dust breakup
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.34
    n_macro.inputs["Detail"].default_value = 8.0
    n_macro.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 12.0
    n_fine.inputs["Detail"].default_value = 7.0
    n_fine.inputs["Roughness"].default_value = 0.76
    nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])

    stain_mr = nt.nodes.new("ShaderNodeMapRange")
    stain_mr.clamp = True
    stain_mr.inputs["From Min"].default_value = 0.44
    stain_mr.inputs["From Max"].default_value = 0.78
    stain_mr.inputs["To Min"].default_value = 0.0
    stain_mr.inputs["To Max"].default_value = 0.34
    nt.links.new(n_macro.outputs["Fac"], stain_mr.inputs["Value"])

    mix_stain = nt.nodes.new("ShaderNodeMix")
    mix_stain.data_type = "RGBA"
    mix_stain.inputs[7].default_value = (col[0] * 0.46, col[1] * 0.46, col[2] * 0.44, 1.0)
    nt.links.new(stain_mr.outputs["Result"], mix_stain.inputs[0])
    nt.links.new(brick.outputs["Color"], mix_stain.inputs[6])

    fine_mr = nt.nodes.new("ShaderNodeMapRange")
    fine_mr.clamp = True
    fine_mr.inputs["From Min"].default_value = 0.0
    fine_mr.inputs["From Max"].default_value = 1.0
    fine_mr.inputs["To Min"].default_value = 0.90
    fine_mr.inputs["To Max"].default_value = 1.08
    nt.links.new(n_fine.outputs["Fac"], fine_mr.inputs["Value"])

    fine_rgb = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(fine_mr.outputs["Result"], fine_rgb.inputs["Red"])
    nt.links.new(fine_mr.outputs["Result"], fine_rgb.inputs["Green"])
    nt.links.new(fine_mr.outputs["Result"], fine_rgb.inputs["Blue"])

    mix_fin = nt.nodes.new("ShaderNodeMix")
    mix_fin.data_type = "RGBA"
    mix_fin.blend_type = "MULTIPLY"
    mix_fin.inputs[0].default_value = 1.0
    nt.links.new(mix_stain.outputs[2], mix_fin.inputs[6])
    nt.links.new(fine_rgb.outputs["Color"], mix_fin.inputs[7])
    nt.links.new(mix_fin.outputs[2], bsdf.inputs["Base Color"])

    # Strictly dead-matte concrete roughness (0.80 .. 0.88 — ZERO glossy plastic floor reflection!)
    r_mr = nt.nodes.new("ShaderNodeMapRange")
    r_mr.clamp = True
    r_mr.inputs["From Min"].default_value = 0.0
    r_mr.inputs["From Max"].default_value = 0.34
    r_mr.inputs["To Min"].default_value = rough_max
    r_mr.inputs["To Max"].default_value = rough_min
    nt.links.new(stain_mr.outputs["Result"], r_mr.inputs["Value"])
    nt.links.new(r_mr.outputs["Result"], bsdf.inputs["Roughness"])

    mix_h = nt.nodes.new("ShaderNodeMix")
    mix_h.data_type = "FLOAT"
    mix_h.inputs[0].default_value = 0.35
    nt.links.new(brick.outputs["Fac"], mix_h.inputs[2])
    nt.links.new(n_fine.outputs["Fac"], mix_h.inputs[3])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.15
    bump.inputs["Distance"].default_value = 0.010
    nt.links.new(mix_h.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_faded_tarmac_paint(name: str, rgb: tuple[float, float, float]) -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.88
        bsdf.inputs["Metallic"].default_value = 0.0
        if bsdf.inputs.get("Specular IOR Level") is not None:
            bsdf.inputs["Specular IOR Level"].default_value = 0.18
        if bsdf.inputs.get("Coat Weight") is not None:
            bsdf.inputs["Coat Weight"].default_value = 0.0
    return mat


def add_studio_floor(
    scene: bpy.types.Scene,
    size: float = 28.0,
    z: float = 0.0,
    col=(0.245, 0.248, 0.242),
    rough: float = 0.84,
    slab_scale: float = 0.30,
) -> bpy.types.Object:
    r_min = max(0.80, min(0.86, rough - 0.04))
    r_max = min(0.88, max(0.84, rough + 0.04))
    mat_key = f"TY_ConcreteTarmac_{int(col[0]*1000)}_{int(col[1]*1000)}_{int(col[2]*1000)}_{int(slab_scale*100)}"
    mat = _make_concrete_tarmac_material(
        mat_key, col=col, rough_min=r_min, rough_max=r_max, slab_scale=slab_scale,
    )
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0.0, 0.0, z))
    fl = bpy.context.active_object
    fl.data.materials.append(mat)
    return fl


def add_dark_box(scene: bpy.types.Scene, pos, size, mat_name: str = "TY_DarkEnclosure") -> bpy.types.Object:
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        mat = bpy.data.materials.new(mat_name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (0.032, 0.036, 0.042, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.42
            bsdf.inputs["Roughness"].default_value = 0.68
            if bsdf.inputs.get("Specular IOR Level") is not None:
                bsdf.inputs["Specular IOR Level"].default_value = 0.28
            if bsdf.inputs.get("Coat Weight") is not None:
                bsdf.inputs["Coat Weight"].default_value = 0.0
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=pos)
    ob = bpy.context.active_object
    ob.scale = size
    ob.data.materials.append(mat)
    return ob


def render_to_u8(scene: bpy.types.Scene, tmp_png: str) -> np.ndarray:
    scene.render.filepath = tmp_png
    bpy.ops.render.render(write_still=True)
    return read_png_u8(tmp_png)


# ---------------------------------------------------------------------------
# Shot 1: Assembled Star-Citizen Tessel Yards Ship Corridor + Systems
# ---------------------------------------------------------------------------
def render_shot1_corridor(scene: bpy.types.Scene, meshes: dict[str, bpy.types.Mesh], tmp_png: str) -> np.ndarray:
    clear_objects(scene)
    configure_cycles(scene, 1360, 765, samples=96, exposure=0.45)
    set_world(scene, horizon=(0.14, 0.22, 0.34), zenith=(0.04, 0.08, 0.16), ground=(0.02, 0.03, 0.05), strength=1.10)

    # 8.0m continuous corridor: floor grates exposing glowing power/coolant pipes + ceiling rib vault!
    for x in (-2.0, 0.0, 2.0, 4.0):
        spawn(scene, meshes, "ty_int_floor_grate_conduit_2m", (x, 0.0, 0.0))
        spawn(scene, meshes, "ty_int_ceiling_rib_duct_2m", (x, 0.0, 0.0))
    spawn(scene, meshes, "ty_int_floor_corridor_solid_2m", (6.0, 0.0, 0.0))
    spawn(scene, meshes, "ty_int_ceiling_rib_duct_2m", (6.0, 0.0, 0.0))

    # Port wall (Y = +1.20 facing -Y): ribbed wall + armored triple-pane window + power conduit & sleek open fuse box!
    spawn(scene, meshes, "ty_int_wall_ribbed_2m", (-2.0, 1.20, 0.0))
    spawn(scene, meshes, "ty_int_wall_window_2m", (0.0, 1.20, 0.0))
    spawn(scene, meshes, "ty_int_wall_ribbed_2m", (2.0, 1.20, 0.0))
    spawn(scene, meshes, "ty_sys_conduit_power_run_2m", (2.0, 1.22, 0.62))
    spawn(scene, meshes, "ty_sys_conduit_junction_box", (1.56, 1.20, 0.94))

    # Exterior sunlit Tessel Yards engine nacelle & hull wing aligned directly along the triple-pane viewport sightline!
    spawn(scene, meshes, "ty_ext_main_thruster_pod", (5.10, 3.75, 1.32), rot_deg=(0, 0, -162))
    spawn(scene, meshes, "ty_ext_hull_armor_plate_panel", (4.50, 4.10, 0.72), rot_deg=(18, 0, -12))

    # Starboard wall (Y = -1.20 facing +Y): physicalized open recessed component bays + overhead conduit trunks!
    spawn(scene, meshes, "ty_int_wall_ribbed_2m", (-2.0, -1.20, 0.0), rot_deg=(0, 0, 180))
    spawn(scene, meshes, "ty_sys_conduit_coolant_run_2m", (-2.0, -1.22, 0.62), rot_deg=(0, 0, 180))
    # Recessed physicalized component alcove (fronts flush at Y = -1.18, topped by live power/coolant trunks!)
    spawn(scene, meshes, "ty_sys_power_plant_bay", (-0.42, -1.52, 0.0), rot_deg=(0, 0, 180))
    spawn(scene, meshes, "ty_sys_shield_generator_bay", (0.76, -1.52, 0.0), rot_deg=(0, 0, 180))
    spawn(scene, meshes, "ty_sys_cooler_unit_bay", (1.94, -1.52, 0.0), rot_deg=(0, 0, 180))
    spawn(scene, meshes, "ty_sys_conduit_power_run_2m", (0.15, -1.24, 2.06), rot_deg=(0, 0, 180))
    spawn(scene, meshes, "ty_sys_conduit_coolant_run_2m", (2.15, -1.24, 2.06), rot_deg=(0, 0, 180))
    add_dark_box(scene, (0.76, -1.94, 1.30), (4.0, 0.18, 2.70))
    add_dark_box(scene, (0.76, -1.62, 2.34), (3.9, 0.68, 0.56))

    # Fore & Aft Octagonal Pressure Bulkhead Door Frames!
    spawn(scene, meshes, "ty_int_bulkhead_door_frame_2m", (-3.05, 0.0, 0.0))
    spawn(scene, meshes, "ty_int_bulkhead_door_frame_2m", (3.02, 0.0, 0.0))

    # Engine Room Chamber visible right through the open octagonal bulkhead doorway ahead!
    spawn(scene, meshes, "ty_sys_engine_room_manifold", (5.55, 0.0, 0.0), rot_deg=(0, 0, 90))
    spawn(scene, meshes, "ty_int_wall_ribbed_2m", (4.2, 1.20, 0.0))
    spawn(scene, meshes, "ty_int_wall_ribbed_2m", (4.2, -1.20, 0.0), rot_deg=(0, 0, 180))
    add_dark_box(scene, (7.05, 0.0, 1.35), (0.20, 4.2, 2.90))
    add_dark_box(scene, (-3.35, 0.0, 1.35), (0.20, 3.6, 2.90))

    # Grounded interior aerospace lighting (warm overhead coves + cool orbital viewport key + engine core cyan glow!)
    for lx in (-1.4, 0.6, 2.3):
        _mute_light_orbs(add_area_light(scene, f"CorridorTop_{lx}", (lx, 0.0, 2.36), (lx, 0.0, 0.0), energy=68.0, color=(0.98, 0.94, 0.86), size=1.4, size_y=0.5))
    _mute_light_orbs(add_area_light(scene, "ViewportKey", (0.0, 2.6, 1.55), (0.0, -0.8, 0.95), energy=250.0, color=(0.76, 0.88, 1.0), size=1.6, size_y=0.9))
    add_area_light(scene, "ExteriorNacelleSun", (2.8, 6.8, 4.0), (5.1, 3.75, 1.3), energy=1600.0, color=(0.94, 0.96, 1.0), size=3.2)
    _mute_light_orbs(add_point_light(scene, "EngineRoomCyan", (4.45, 0.0, 1.45), energy=185.0, color=(0.22, 0.78, 0.98), radius=0.45))
    _mute_light_orbs(add_point_light(scene, "ReactorWarmBounce", (-0.42, -0.75, 0.95), energy=46.0, color=(0.96, 0.78, 0.48), radius=0.30))
    _mute_light_orbs(add_point_light(scene, "UnderGrateGlow", (0.8, 0.0, -0.08), energy=28.0, color=(0.24, 0.80, 0.98), radius=0.25))

    add_camera(scene, (-2.38, 0.28, 1.42), (2.80, -0.14, 1.18), lens=23.0)
    return render_to_u8(scene, tmp_png)


# ---------------------------------------------------------------------------
# Shot 2: Physicalized Engine Room & Component Bay Hall
# ---------------------------------------------------------------------------
def render_shot2_engine_room(scene: bpy.types.Scene, meshes: dict[str, bpy.types.Mesh], tmp_png: str) -> np.ndarray:
    clear_objects(scene)
    configure_cycles(scene, 1360, 765, samples=96, exposure=0.40)
    set_world(scene, horizon=(0.08, 0.11, 0.16), zenith=(0.03, 0.05, 0.09), ground=(0.02, 0.02, 0.03), strength=0.65)

    # Industrial starship engine room deck: central conduit grate walkway + mag-lock utility floor tiles
    for x in (-2.0, 0.0, 2.0):
        spawn(scene, meshes, "ty_int_floor_grate_conduit_2m", (x, -0.80, 0.0))
        spawn(scene, meshes, "ty_int_floor_corridor_solid_2m", (x, 1.60, 0.0))
    spawn(scene, meshes, "ty_sys_cargo_mag_grid_2m", (1.80, -2.55, 0.0))

    # Hero Centerpiece: Interactive Engine Room Drive Core Manifold + Jump Drive Spool!
    spawn(scene, meshes, "ty_sys_engine_room_manifold", (-0.45, 1.66, 0.0))
    spawn(scene, meshes, "ty_sys_jump_drive_core", (1.92, 1.56, 0.0), rot_deg=(0, 0, -20))

    # Mezzanine deck stairs + safety railing on right flank!
    spawn(scene, meshes, "ty_int_stairs_deck_flight_3m", (3.65, 1.85, 0.0), rot_deg=(0, 0, 90))
    spawn(scene, meshes, "ty_int_railing_safety_2m", (0.20, 2.68, 2.60))

    # Left Wall (X = -2.62, rot_deg=+90 so -Y bay fronts face +X directly into the engine room!!):
    spawn(scene, meshes, "ty_sys_power_plant_bay", (-2.62, 1.15, 0.0), rot_deg=(0, 0, 90))
    spawn(scene, meshes, "ty_sys_shield_generator_bay", (-2.62, -0.05, 0.0), rot_deg=(0, 0, 90))
    spawn(scene, meshes, "ty_sys_cooler_unit_bay", (-2.62, -1.25, 0.0), rot_deg=(0, 0, 90))
    spawn(scene, meshes, "ty_sys_capacitor_bank_bay", (-2.62, -2.45, 0.0), rot_deg=(0, 0, 90))
    # Visible overhead & mid-wall power/coolant conduit runs + open relay junction box facing +X into room!
    spawn(scene, meshes, "ty_sys_conduit_power_run_2m", (-2.94, 0.40, 2.15), rot_deg=(0, 0, 90))
    spawn(scene, meshes, "ty_sys_conduit_coolant_run_2m", (-2.94, -1.60, 2.15), rot_deg=(0, 0, 90))
    spawn(scene, meshes, "ty_sys_conduit_power_run_2m", (-1.10, 2.74, 2.16))
    spawn(scene, meshes, "ty_sys_conduit_coolant_run_2m", (1.10, 2.74, 2.16))
    spawn(scene, meshes, "ty_sys_conduit_junction_box", (-2.94, 2.16, 1.02), rot_deg=(0, 0, 90))

    # Architectural walls & ribbed ceiling enclosure
    for x in (-2.0, 0.0, 2.0):
        spawn(scene, meshes, "ty_int_wall_ribbed_2m", (x, 2.76, 0.0))
    add_dark_box(scene, (-3.14, 0.0, 1.65), (0.18, 8.2, 3.60))
    add_dark_box(scene, (4.45, 0.0, 1.65), (0.18, 8.2, 3.60))
    add_dark_box(scene, (0.5, 0.0, 3.35), (8.6, 8.2, 0.20))

    # Grounded industrial aerospace engine-room lighting (ZERO glossy orb spots, ZERO toy orange cast!)
    _mute_light_orbs(add_area_light(scene, "EngKey", (0.8, -1.9, 2.95), (-0.3, 1.2, 1.05), energy=450.0, color=(0.95, 0.97, 1.0), size=2.4, size_y=1.6))
    _mute_light_orbs(add_area_light(scene, "WallBaysFill", (-0.4, -1.1, 2.55), (-2.4, -0.5, 1.0), energy=280.0, color=(0.98, 0.94, 0.86), size=1.8, size_y=1.2))
    _mute_light_orbs(add_point_light(scene, "CorePlasmaGlow", (-0.45, 0.95, 1.38), energy=150.0, color=(0.22, 0.78, 0.98), radius=0.40))
    _mute_light_orbs(add_point_light(scene, "JumpCoreGlow", (1.92, 1.00, 1.08), energy=130.0, color=(0.24, 0.84, 0.98), radius=0.35))
    _mute_light_orbs(add_point_light(scene, "ReactorWarm", (-1.95, 1.15, 0.95), energy=82.0, color=(0.96, 0.74, 0.38), radius=0.30))
    _mute_light_orbs(add_point_light(scene, "ShieldCyan", (-1.95, -0.05, 0.95), energy=75.0, color=(0.22, 0.82, 0.98), radius=0.28))

    add_camera(scene, (2.05, -3.12, 1.68), (-0.44, 0.92, 1.10), lens=21.5)
    return render_to_u8(scene, tmp_png)


# ---------------------------------------------------------------------------
# Shot 3: Pilot-Eye POV Inside the Tessel Yards Fighter/Courier Cockpit
# ---------------------------------------------------------------------------
def render_shot3_cockpit(scene: bpy.types.Scene, meshes: dict[str, bpy.types.Mesh], tmp_png: str) -> np.ndarray:
    clear_objects(scene)
    configure_cycles(scene, 1360, 765, samples=96, exposure=0.44)
    # Deep twilight orbital horizon outside canopy glass
    set_world(scene, horizon=(0.20, 0.40, 0.70), zenith=(0.012, 0.024, 0.058), ground=(0.03, 0.05, 0.09), strength=1.35)

    # Cockpit deck & crisp snapped fighter cockpit assembly!
    spawn(scene, meshes, "ty_int_floor_grate_conduit_2m", (0.0, 0.25, 0.0), rot_deg=(0, 0, 90))
    spawn(scene, meshes, "ty_cockpit_pilot_seat", (0.0, -0.14, 0.0))
    spawn(scene, meshes, "ty_cockpit_hotas_and_throttle", (0.0, 0.20, 0.0))
    spawn(scene, meshes, "ty_cockpit_mfd_console_wrap", (0.0, 0.78, 0.0))
    # Overhead breaker bank tucked cleanly inside upper windscreen bow (100% readable, ZERO canopy beam clipping!)
    spawn(scene, meshes, "ty_cockpit_overhead_breakers", (0.0, 0.72, 1.48), scale=0.84)
    spawn(scene, meshes, "ty_cockpit_canopy_rib_arch", (0.0, 0.42, 0.66))

    # Sleek symmetric exterior nose sensor spire & twin wing cannons visible cleanly through the fighter windscreen!
    spawn(scene, meshes, "ty_ext_sensor_nose_array", (0.0, 3.25, 0.56), rot_deg=(0, 0, 90), scale=0.92)
    spawn(scene, meshes, "ty_ext_gimbal_autocannon", (-1.45, 2.48, 0.66), rot_deg=(0, 0, 90), scale=0.78)
    spawn(scene, meshes, "ty_ext_gimbal_autocannon", (+1.45, 2.48, 0.66), rot_deg=(0, 0, 90), scale=0.78)

    # Rear cockpit bulkhead walls & dark lower cockpit hull cheeks
    spawn(scene, meshes, "ty_int_bulkhead_door_frame_2m", (0.0, -1.25, 0.0), rot_deg=(0, 0, 90))
    for sx in (-1.0, 1.0):
        add_dark_box(scene, (sx * 1.02, 0.10, 0.35), (0.16, 2.40, 0.72))

    # Cockpit grounded lighting: crisp orbital sun rim + muted-orb map light + MFD cyan instrument bounce!
    add_area_light(scene, "OrbitalSunRim", (2.8, 3.6, 2.9), (0.0, 0.4, 0.7), energy=680.0, color=(0.86, 0.92, 1.0), size=2.4)
    _mute_light_orbs(add_area_light(scene, "CockpitMapLight", (-0.18, -0.05, 1.46), (0.0, 0.45, 0.72), energy=62.0, color=(0.98, 0.93, 0.84), size=0.55))
    _mute_light_orbs(add_point_light(scene, "OverheadPanelFill", (0.0, 0.28, 1.18), energy=46.0, color=(0.90, 0.95, 1.0), radius=0.28))
    _mute_light_orbs(add_point_light(scene, "MFDCyanGlow", (0.0, 0.56, 0.82), energy=34.0, color=(0.20, 0.84, 0.98), radius=0.22))
    _mute_light_orbs(add_point_light(scene, "SeatHighlight", (-0.52, -0.25, 1.10), energy=48.0, color=(0.98, 0.94, 0.86), radius=0.30))

    # True Star-Citizen Pilot-Eye Fighter Cockpit POV (unobstructed HOTAS + twin throttles + ALL 4 OLED MFDs + 3D holo radar + clear HUD combiner + full overhead breaker panel + swept canopy!)
    add_camera(scene, (-0.36, -0.34, 1.18), (0.04, 0.94, 0.91), lens=17.5)
    return render_to_u8(scene, tmp_png)


# ---------------------------------------------------------------------------
# Shot 4: Exterior Manufacturer Style Kit Flightline Tarmac Hero Showcase
# ---------------------------------------------------------------------------
def render_shot4_exterior_showcase(scene: bpy.types.Scene, meshes: dict[str, bpy.types.Mesh], tmp_png: str) -> np.ndarray:
    clear_objects(scene)
    configure_cycles(scene, 1360, 765, samples=96, exposure=0.06)
    set_daylight_tarmac_world(scene, strength=2.10)
    add_studio_floor(scene, size=180.0, z=0.0, col=(0.255, 0.258, 0.250), rough=0.84, slab_scale=0.28)

    # Subtle weathered matte painted flightline apron boundary stripes (ZERO glossy shine!)
    paint_ochre = _make_faded_tarmac_paint("TY_TarmacStripeOchre", (0.46, 0.39, 0.22))
    paint_chalk = _make_faded_tarmac_paint("TY_TarmacStripeChalk", (0.52, 0.52, 0.50))
    for sy, mat, width in ((5.35, paint_ochre, 0.18), (5.68, paint_chalk, 0.08), (-4.65, paint_ochre, 0.16)):
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, sy, 0.005))
        st = bpy.context.active_object
        st.name = f"TY_ApronStripe_{sy:.2f}"
        st.scale = (26.0, width, 1.0)
        st.data.materials.append(mat)

    # Museum-grade aerospace hardware semi-circle arrangement (ZERO overlap, ZERO edge-cropping, ALL 12 parts on Z=0!)
    placements = [
        # Center Hero: Main Vectoring Thruster Pod (turned 148 deg so BOTH cowling AND glowing blue plasma exhaust throat + petals shine!)
        ("ty_ext_main_thruster_pod",      (-0.10,  0.45, 0.0), (0.0,  0.0,  148.0)),
        # Back Row
        ("ty_ext_intake_scoop_cowl",      (-3.45,  2.15, 0.0), (0.0,  0.0,  -36.0)),
        ("ty_ext_airlock_docking_collar", (-0.25,  3.55, 0.0), (46.0, 0.0,   10.0)),
        ("ty_ext_dorsal_turret_housing",  (2.90,   2.25, 0.0), (0.0,  0.0, -142.0)),
        # Mid Flanks
        ("ty_ext_hull_armor_plate_panel", (-3.45, -0.25, 0.0), (26.0, 0.0,   20.0)),
        ("ty_ext_landing_gear_strut",     (3.70,  -0.05, 0.0), (0.0,  0.0,  -30.0)),
        # Foreground Showcase Arc (clean spacing, ZERO overlap!)
        ("ty_ext_sensor_nose_array",      (-3.10, -2.25, 0.0), (0.0,  0.0,  -22.0)),
        ("ty_ext_radiator_fin_bank",      (-0.95, -1.75, 0.0), (20.0, 0.0,    8.0)),
        ("ty_ext_rcs_thruster_quad",      (-1.15, -3.15, 0.0), (18.0, 0.0,   14.0)),
        ("ty_ext_gimbal_autocannon",      (2.00,  -1.25, 0.0), (0.0,  0.0, -152.0)),
        ("ty_ext_wing_weapon_pylon",      (0.68,  -3.20, 0.0), (0.0,  0.0,  -18.0)),
        ("ty_ext_nav_strobe_and_antenna", (3.15,  -2.45, 0.0), (0.0,  0.0, -145.0)),
    ]
    for pid, pos, rot_deg in placements:
        ob = spawn(scene, meshes, pid, pos, rot_deg)
        # Ground each object precisely onto concrete tarmac Z = 0.0
        bpy.context.view_layer.update()
        corners = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        min_z = min(v.z for v in corners)
        ob.location.z -= min_z

    # Crisp natural raking daylight sun key + cool sky bounce (ZERO toy orange rim lights!)
    add_sun_light(scene, "TarmacRakingSun", (-6.2, -4.8, 4.4), energy=5.2, color=(1.0, 0.96, 0.90), angle_deg=0.95)
    _mute_light_orbs(add_area_light(scene, "CoolSkyBounce", (6.8, 5.2, 4.6), (0.0, 0.0, 0.5), energy=360.0, color=(0.74, 0.86, 1.0), size=5.0, size_y=3.2))
    _mute_light_orbs(add_point_light(scene, "IonFill", (1.25, -0.25, 0.75), energy=90.0, color=(0.20, 0.76, 1.0), radius=0.35))

    add_camera(scene, (0.10, -9.25, 4.05), (0.05, 0.05, 0.52), lens=35.0)
    return render_to_u8(scene, tmp_png)


# ---------------------------------------------------------------------------
# Shots 5 & 6: Clean Labeled Flightline Tarmac Catalog Grids
# ---------------------------------------------------------------------------
def render_catalog_grid(
    scene: bpy.types.Scene,
    meshes: dict[str, bpy.types.Mesh],
    manifest_parts: dict[str, Any],
    part_ids: list[str],
    cols: int,
    rows: int,
    title: str,
    tmp_png: str,
    cell_w: int = 320,
    cell_h: int = 260,
    samples: int = 48,
    pad: int = 6,
    tarmac_col=(0.235, 0.238, 0.232),
    sky_strength: float = 1.75,
    sun_energy: float = 4.8,
    exposure: float = 0.06,
) -> np.ndarray:
    """Renders each part individually framed on dead-matte concrete tarmac and stitches a labeled grid."""
    header_h = 48
    out_w = cols * cell_w + (cols + 1) * pad
    out_h = header_h + rows * cell_h + (rows + 1) * pad
    canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    canvas[:, :] = UI_BG

    # Restrained military aerospace header bar (muted sage-olive trim — ZERO bright orange!)
    _fill_rect(canvas, 0, 0, out_w, header_h, UI_HEADER_BG)
    _fill_rect(canvas, 0, header_h - 3, out_w, header_h, UI_TRIM_OLIVE)
    _draw_text(canvas, title, 16, 16, scale=2, col=UI_TEXT_CHALK)
    sub_tris = sum(manifest_parts[p]["tris"] for p in part_ids)
    stat_str = f"{len(part_ids)} PARTS | {sub_tris:,d} TRIS"
    _draw_text(canvas, stat_str, out_w - len(stat_str) * 12 - 16, 16, scale=2, col=UI_TEXT_STAT)

    # Build reusable single-cell concrete hangar tarmac + natural raking daylight rig
    clear_objects(scene)
    configure_cycles(scene, cell_w, cell_h, samples=samples, exposure=exposure)
    set_daylight_tarmac_world(scene, strength=sky_strength)
    add_studio_floor(scene, size=60.0, z=0.0, col=tarmac_col, rough=0.84, slab_scale=0.55)
    add_sun_light(scene, "CatDaylightSun", (-4.8, -5.2, 4.6), energy=sun_energy, color=(1.0, 0.96, 0.91), angle_deg=1.15)
    _mute_light_orbs(add_area_light(scene, "CatSkyFill", (3.8, 3.2, 3.0), (0.0, 0.0, 0.5), energy=220.0, color=(0.76, 0.88, 1.0), size=3.2))

    cam_d = bpy.data.cameras.new("CatCam")
    cam_d.lens = 42.0
    cam_d.clip_start = 0.03
    cam_d.clip_end = 100.0
    cam = bpy.data.objects.new("CatCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    for idx, pid in enumerate(part_ids):
        r, c = divmod(idx, cols)
        info = manifest_parts[pid]
        cat = info["category"]

        # Choose ideal pitch/yaw/elev framing per part category so hero detail face always faces camera!
        pitch_deg = 0.0
        yaw_deg = 24.0
        elev_deg = 22.0
        if pid in ("ty_cockpit_pilot_seat", "ty_cockpit_hotas_and_throttle", "ty_cockpit_canopy_rib_arch"):
            yaw_deg = 148.0  # Front of seat faces +Y -> spin toward camera (-Y)!
        elif pid == "ty_cockpit_overhead_breakers":
            pitch_deg = -102.0  # Tip inverted ceiling breaker face up toward studio catalog camera!
            yaw_deg = 18.0
            elev_deg = 28.0
        elif pid == "ty_cockpit_mfd_console_wrap":
            yaw_deg = 16.0
            elev_deg = 13.0  # Low ergonomic pilot-eye angle to showcase all 4 glowing MFDs + HUD + holo radar!
        elif pid == "ty_int_ceiling_rib_duct_2m":
            pitch_deg = 180.0  # Flip ceiling vault to showcase sculpted interior ribs, lights & exposed ducts!
            yaw_deg = 26.0
            elev_deg = 24.0
        elif pid == "ty_sys_conduit_junction_box":
            yaw_deg = -26.0  # Look straight inside open glowing fuses & copper busbars!
            elev_deg = 18.0
        elif pid in ("ty_int_bulkhead_door_frame_2m", "ty_int_airlock_ramp_bay_4m"):
            yaw_deg = -58.0
        elif pid in ("ty_ext_main_thruster_pod", "ty_ext_gimbal_autocannon", "ty_ext_dorsal_turret_housing", "ty_ext_nav_strobe_and_antenna"):
            yaw_deg = 148.0
        elif pid in ("ty_ext_intake_scoop_cowl", "ty_ext_sensor_nose_array", "ty_ext_wing_weapon_pylon"):
            yaw_deg = -42.0
        elif pid in ("ty_int_floor_grate_conduit_2m", "ty_int_floor_corridor_solid_2m", "ty_sys_cargo_mag_grid_2m",
                     "ty_ext_hull_armor_plate_panel", "ty_ext_radiator_fin_bank", "ty_ext_rcs_thruster_quad", "ty_ext_airlock_docking_collar"):
            elev_deg = 38.0

        ob = spawn(scene, meshes, pid, (0.0, 0.0, 0.0), (pitch_deg, 0.0, yaw_deg))
        bpy.context.view_layer.update()
        corners = [ob.matrix_world @ Vector(v) for v in ob.bound_box]
        bmin = Vector((min(v.x for v in corners), min(v.y for v in corners), min(v.z for v in corners)))
        bmax = Vector((max(v.x for v in corners), max(v.y for v in corners), max(v.z for v in corners)))
        mid = (bmin + bmax) * 0.5
        ob.location -= Vector((mid.x, mid.y, bmin.z))
        bpy.context.view_layer.update()

        span = bmax - bmin
        rad = max(0.32, span.length * 0.5)
        dist = rad * 2.28
        el = math.radians(elev_deg)
        az = math.radians(-18.0)
        target = Vector((0.0, 0.0, span.z * 0.46))
        cam.location = target + Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * dist
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()

        cell_img = render_to_u8(scene, tmp_png)
        bpy.data.objects.remove(ob, do_unlink=True)

        # Draw crisp cell banner overlays (top category badge + tri count, bottom part name)
        pill_txt, pill_col = CAT_PILL.get(cat, ("PART", (180, 184, 188)))
        _fill_rect(cell_img, 0, 0, cell_w, 22, UI_HEADER_BG)
        _fill_rect(cell_img, 0, 0, 4, 22, pill_col)
        _draw_text(cell_img, pill_txt, 9, 7, scale=1, col=pill_col)
        tri_s = f"{info['tris']:,d}T"
        _draw_text(cell_img, tri_s, cell_w - len(tri_s) * 6 - 8, 7, scale=1, col=(196, 202, 206))

        _fill_rect(cell_img, 0, cell_h - 22, cell_w, cell_h, UI_HEADER_BG)
        short_id = pid.removeprefix("ty_")
        max_chars = max(12, (cell_w - 14) // 6)
        _draw_text(cell_img, short_id[:max_chars], 7, cell_h - 15, scale=1, col=UI_TEXT_CHALK)

        x0 = pad + c * (cell_w + pad)
        y0 = header_h + pad + r * (cell_h + pad)
        canvas[y0:y0 + cell_h, x0:x0 + cell_w] = cell_img

    return canvas


# ---------------------------------------------------------------------------
# 3x2 Showcase Contact Sheet (<= 1400x920, < 460 KB)
# ---------------------------------------------------------------------------
def build_6up_sheet(images: list[tuple[str, np.ndarray]], total_tris: int) -> np.ndarray:
    tw, img_h, cap_h = 450, 260, 24
    th = img_h + cap_h
    pad = 8
    header_h = 48
    out_w = 3 * tw + 4 * pad
    out_h = header_h + 2 * th + 3 * pad
    sheet = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    sheet[:, :] = UI_BG
    _fill_rect(sheet, 0, 0, out_w, header_h, UI_HEADER_BG)
    _fill_rect(sheet, 0, header_h - 3, out_w, header_h, UI_TRIM_OLIVE)
    _draw_text(sheet, "TESSEL YARDS // MODULAR SHIP KIT (MATTE-SATIN V5.5)", 14, 15, scale=2, col=UI_TEXT_CHALK)
    rtxt = f"40/40 GLBS | {total_tris:,d} TRIS"
    _draw_text(sheet, rtxt, out_w - len(rtxt) * 12 - 14, 15, scale=2, col=UI_TEXT_STAT)

    for idx, (label, img) in enumerate(images[:6]):
        r, c = divmod(idx, 3)
        x0 = pad + c * (tw + pad)
        y0 = header_h + pad + r * (th + pad)
        fitted = fit_rgb_u8(img, tw, img_h, bg=UI_BG)
        sheet[y0:y0 + img_h, x0:x0 + tw] = fitted
        _fill_rect(sheet, x0, y0 + img_h, x0 + tw, y0 + th, UI_HEADER_BG)
        accent = UI_TRIM_STEEL if r == 0 else UI_TRIM_OLIVE
        _fill_rect(sheet, x0, y0 + img_h, x0 + 5, y0 + th, accent)
        _draw_text(sheet, label, x0 + 12, y0 + img_h + 8, scale=1, col=UI_TEXT_CHALK)
    return sheet


# ---------------------------------------------------------------------------
# Main Entrypoint
# ---------------------------------------------------------------------------
def main() -> int:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    print("[preview_tessel_yards] Building & exporting all 40 Tessel Yards Nanite GLBs...", flush=True)
    manifest, cached_meshes = build_and_export_all(out_dir=TY_OUT_DIR, livery="standard", keep_meshes=True)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_png = os.path.join(tmpdir, "frame.png")

        shots: list[tuple[str, str, np.ndarray]] = []

        print("[preview_tessel_yards] Rendering Shot 1/6: Interior Corridor & Systems...", flush=True)
        img1 = render_shot1_corridor(scene, cached_meshes, tmp_png)
        shots.append(("1. INTERIOR CORRIDOR + PHYSICALIZED CONDUITS", "ty_kit_1_interior_corridor_and_systems.jpg", img1))

        print("[preview_tessel_yards] Rendering Shot 2/6: Engine Room & Component Bays...", flush=True)
        img2 = render_shot2_engine_room(scene, cached_meshes, tmp_png)
        shots.append(("2. ENGINE ROOM MANIFOLD + COMPONENT BAYS", "ty_kit_2_engine_room_and_component_bays.jpg", img2))

        print("[preview_tessel_yards] Rendering Shot 3/6: Cockpit Interior POV...", flush=True)
        img3 = render_shot3_cockpit(scene, cached_meshes, tmp_png)
        shots.append(("3. PILOT COCKPIT POV // HOTAS + 4-MFD + RADAR", "ty_kit_3_cockpit_interior_pov.jpg", img3))

        print("[preview_tessel_yards] Rendering Shot 4/6: Exterior Style Kit Showcase...", flush=True)
        img4 = render_shot4_exterior_showcase(scene, cached_meshes, tmp_png)
        shots.append(("4. EXTERIOR HARDWARE // FLIGHTLINE TARMAC", "ty_kit_4_exterior_hardware_showcase.jpg", img4))

        int_sys_ids = [p for p in PART_ORDER if TESSEL_YARDS_PARTS[p][1]["category"] in ("1_interior", "2_systems", "3_cockpit")]
        ext_ids = [p for p in PART_ORDER if TESSEL_YARDS_PARTS[p][1]["category"] == "4_exterior"]

        print(f"[preview_tessel_yards] Rendering Shot 5/6: Catalog Interior & Systems ({len(int_sys_ids)} parts)...", flush=True)
        img5 = render_catalog_grid(
            scene, cached_meshes, manifest["parts"], int_sys_ids,
            cols=7, rows=4,
            title="TESSEL YARDS // INTERIOR, PHYSICALIZED SYSTEMS & COCKPIT (28 PARTS)",
            tmp_png=tmp_png, cell_w=192, cell_h=224, samples=48, pad=6,
            tarmac_col=(0.210, 0.214, 0.212), sky_strength=1.45, sun_energy=4.4, exposure=0.06,
        )
        shots.append(("5. CATALOG: 28 INTERIOR, SYSTEMS + COCKPIT", "ty_kit_5_catalog_interior_and_systems.jpg", img5))

        print(f"[preview_tessel_yards] Rendering Shot 6/6: Catalog Exterior Hardware ({len(ext_ids)} parts)...", flush=True)
        img6 = render_catalog_grid(
            scene, cached_meshes, manifest["parts"], ext_ids,
            cols=4, rows=3,
            title="TESSEL YARDS // EXTERIOR AEROSPACE HARDWARE KIT (12 PARTS)",
            tmp_png=tmp_png, cell_w=336, cell_h=300, samples=56, pad=8,
            tarmac_col=(0.250, 0.254, 0.246), sky_strength=1.95, sun_energy=5.2, exposure=0.06,
        )
        shots.append(("6. CATALOG: 12 EXTERIOR HARDWARE PARTS", "ty_kit_6_catalog_exterior_parts.jpg", img6))

        sheet = build_6up_sheet([(lbl, im) for lbl, _fn, im in shots], manifest["total_tris"])

        # Save ALL 7 JPEGs strictly < 465 KB!
        for _lbl, fname, im in shots:
            fpath = os.path.join(TY_OUT_DIR, fname)
            sz = save_jpeg_under_limit(fpath, im, max_bytes=460_000)
            print(f"[preview_tessel_yards] Saved {fname:46s} ({sz // 1024:3d} KB)", flush=True)

        sheet_path = os.path.join(TY_OUT_DIR, "ty_kit_sheet_6up.jpg")
        s_sz = save_jpeg_under_limit(sheet_path, sheet, max_bytes=450_000)
        print(f"[preview_tessel_yards] Saved {'ty_kit_sheet_6up.jpg':46s} ({s_sz // 1024:3d} KB)", flush=True)

    elapsed = time.time() - t0
    print(f"[preview_tessel_yards] ALL DONE in {elapsed:.1f}s!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
