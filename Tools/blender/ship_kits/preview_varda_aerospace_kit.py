#!/usr/bin/env python3
"""Build, Export & Render Proof Gallery for Ship Company #2 (`Varda Aerospace` — 36 Stealth Nanite Parts).

Usage (run on LIVE AWS NVIDIA L4 GPU via Tools/cloud_gpu.py):
    python3 Tools/cloud_gpu.py blender Tools/blender/ship_kits/preview_varda_aerospace_kit.py \
      --sync-out SourceAssets/generated/ship_kits/varda_aerospace

Outputs into SourceAssets/generated/ship_kits/varda_aerospace/:
  - 36 individual Nanite-ready multi-material `.glb` files (`va_*.glb`)
  - `varda_aerospace_manifest.json`
  - `textures/va_mfd_screens_atlas.png` & `textures/va_hull_stencils_atlas.png`
  - 7 crisp proof renders (ALL strictly <= 1400x1000 & < 480 KB JPEG!):
      1. va_kit_1_stealth_cockpit_pov.jpg
      2. va_kit_2_stealth_corridor_and_systems.jpg
      3. va_kit_3_exterior_service_bays_and_weapons.jpg
      4. va_kit_4_propulsion_and_stealth_hardware.jpg
      5. va_kit_5_catalog_interior_and_systems.jpg
      6. va_kit_6_catalog_exterior_parts.jpg
      7. va_kit_sheet_6up.jpg
"""

from __future__ import annotations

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
from ship_kits.ship_materials_lib import _draw_text, _fill_rect  # noqa: E402
from ship_kits.va_materials_lib import VA_OUT_DIR  # noqa: E402
from ship_kits.varda_aerospace_kit import (  # noqa: E402
    PART_ORDER,
    VARDA_AEROSPACE_PARTS,
    build_and_export_all,
)

CAT_PILL: dict[str, tuple[str, tuple[int, int, int]]] = {
    "1_interior": ("INTERIOR", (42, 214, 255)),
    "2_systems":  ("SYSTEMS",  (244, 182, 42)),
    "3_cockpit":  ("COCKPIT",  (44, 242, 138)),
    "4_exterior": ("EXTERIOR", (46, 148, 252)),
}


# ---------------------------------------------------------------------------
# Strict < 480 KB JPEG Writer & Image Utilities
# ---------------------------------------------------------------------------
def resize_rgb_u8(arr: np.ndarray, out_w: int, out_h: int) -> np.ndarray:
    try:
        from PIL import Image
        return np.asarray(Image.fromarray(arr, mode="RGB").resize((out_w, out_h), Image.LANCZOS), dtype=np.uint8)
    except Exception:
        h, w, _ = arr.shape
        ys = np.clip((np.arange(out_h) * h / out_h).astype(np.int32), 0, h - 1)
        xs = np.clip((np.arange(out_w) * w / out_w).astype(np.int32), 0, w - 1)
        return arr[ys[:, None], xs[None, :]]


def fit_rgb_u8(arr: np.ndarray, out_w: int, out_h: int, bg=(9, 12, 18)) -> np.ndarray:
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


def save_jpeg_under_limit(
    path_jpg: str,
    rgb_u8: np.ndarray,
    max_bytes: int = 460_000,
    start_quality: int = 92,
    max_w: int = 1400,
    max_h: int = 1000,
) -> tuple[int, int, int]:
    """Encodes rgb_u8 to JPEG strictly <= max_w x max_h and < 480 KB; returns (bytes, w, h)."""
    os.makedirs(os.path.dirname(path_jpg), exist_ok=True)
    h, w, _ = rgb_u8.shape
    if w > max_w or h > max_h:
        s = min(max_w / w, max_h / h)
        rgb_u8 = resize_rgb_u8(rgb_u8, max(2, int(round(w * s))), max(2, int(round(h * s))))
        h, w, _ = rgb_u8.shape
    try:
        from PIL import Image
        im = Image.fromarray(rgb_u8, mode="RGB")
        for q in (start_quality, 88, 84, 80, 76, 72, 66, 60):
            im.save(path_jpg, format="JPEG", quality=q, optimize=True)
            sz = os.path.getsize(path_jpg)
            if sz <= max_bytes:
                return sz, im.width, im.height
        scale = 0.88
        while True:
            nw, nh = max(320, int(im.width * scale)), max(200, int(im.height * scale))
            im_s = im.resize((nw, nh), Image.LANCZOS)
            im_s.save(path_jpg, format="JPEG", quality=76, optimize=True)
            sz = os.path.getsize(path_jpg)
            if sz <= max_bytes or nw <= 640:
                return sz, nw, nh
            scale *= 0.88
    except Exception:
        srgb = rgb_u8[::-1, :, :].astype(np.float32) / 255.0
        lin = np.where(srgb <= 0.04045, srgb / 12.92, np.power((srgb + 0.055) / 1.055, 2.4))
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, :3] = lin
        img = bpy.data.images.new("_tmp_va_jpg", width=w, height=h, alpha=False)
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
                    return sz, w, h
            return os.path.getsize(path_jpg), w, h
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


# ---------------------------------------------------------------------------
# Cycles OptiX Studio Lighting & Scene Assembly Helpers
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


def configure_cycles(scene: bpy.types.Scene, width: int, height: int, samples: int = 96, exposure: float = 0.36) -> None:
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
    horizon=(0.12, 0.17, 0.26),
    zenith=(0.032, 0.048, 0.095),
    ground=(0.022, 0.028, 0.040),
    strength: float = 1.05,
) -> None:
    world = bpy.data.worlds.get("VAStudioWorld") or bpy.data.worlds.new("VAStudioWorld")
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


def add_camera(scene: bpy.types.Scene, pos, target, lens: float = 28.0) -> bpy.types.Object:
    cam_d = bpy.data.cameras.new("VACam")
    cam_d.lens = lens
    cam_d.clip_start = 0.04
    cam_d.clip_end = 200.0
    cam = bpy.data.objects.new("VACam", cam_d)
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
    energy: float = 220.0,
    color=(0.94, 0.97, 1.0),
    size: float = 1.6,
    size_y: float | None = None,
    visible_glossy: bool = True,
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
    try:
        lo.visible_glossy = visible_glossy
        lo.visible_camera = False
    except Exception:
        pass
    return lo


def add_point_light(
    scene: bpy.types.Scene,
    name: str,
    pos,
    energy: float = 80.0,
    color=(0.82, 0.92, 1.0),
    radius: float = 0.22,
    visible_glossy: bool = False,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = Vector(pos)
    try:
        lo.visible_glossy = visible_glossy
        lo.visible_camera = False
    except Exception:
        pass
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


def ground_on_z(ob: bpy.types.Object, target_z: float = 0.0) -> None:
    bpy.context.view_layer.update()
    corners = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    min_z = min(v.z for v in corners)
    ob.location.z += target_z - min_z


def add_studio_floor(
    scene: bpy.types.Scene,
    size: float = 36.0,
    z: float = 0.0,
    col=(0.14, 0.15, 0.165),
    rough: float = 0.80,
) -> bpy.types.Object:
    """Realistic worn matte concrete/titanium aerospace hangar flightline deck (ZERO mirror-glossy black plastic!)."""
    mat = bpy.data.materials.get("VA_HangarConcreteDeck")
    if mat is None:
        try:
            mat = pbr.get_layered_material(
                "VA_HangarConcreteDeck", "concrete_brutalist",
                tint=col, climate="none", climate_amount=0.0,
                wealth=0.68, wear=0.32, uv_scale=0.35, triplanar=True,
                rough_bias=0.22, metallic_override=0.0, bump_strength=0.26,
            )
        except Exception:
            mat = bpy.data.materials.new("VA_HangarConcreteDeck")
            mat.use_nodes = True
            nt = mat.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            bsdf.inputs["Base Color"].default_value = (*col, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.0
            bsdf.inputs["Roughness"].default_value = rough
            if bsdf.inputs.get("Specular IOR Level") is not None:
                bsdf.inputs["Specular IOR Level"].default_value = 0.24
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0.0, 0.0, z))
    fl = bpy.context.active_object
    fl.data.materials.append(mat)
    return fl


def add_stealth_box(scene: bpy.types.Scene, pos, size, col=(0.078, 0.085, 0.096), mat_name: str = "VA_DarkEnclosure") -> bpy.types.Object:
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        mat = bpy.data.materials.new(mat_name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (*col, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.25
            bsdf.inputs["Roughness"].default_value = 0.72
            if bsdf.inputs.get("Specular IOR Level") is not None:
                bsdf.inputs["Specular IOR Level"].default_value = 0.26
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
# Shot 1: Stealth Fighter Cockpit POV (Over-Shoulder Eye-Level!)
# ---------------------------------------------------------------------------
def render_shot1_cockpit_pov(scene: bpy.types.Scene, meshes: dict[str, bpy.types.Mesh], tmp_png: str) -> np.ndarray:
    clear_objects(scene)
    configure_cycles(scene, 1360, 765, samples=96, exposure=0.48)
    # Crisp luminous cobalt-gold orbital twilight horizon outside gold-tinted stealth canopy!
    set_world(scene, horizon=(0.36, 0.56, 0.92), zenith=(0.022, 0.052, 0.14), ground=(0.055, 0.085, 0.15), strength=1.85)

    # Precision-snapped Varda Shrike stealth fighter cockpit (ZERO pillar clipping, ZERO HUD occlusion!)
    spawn(scene, meshes, "va_int_floor_grate_spine_2m", (0.0, 0.18, 0.0), rot_deg=(0, 0, 90))
    spawn(scene, meshes, "va_cockpit_ejection_seat", (0.0, -0.02, 0.0))
    spawn(scene, meshes, "va_cockpit_sidestick_hotas", (0.0, +0.18, 0.0))
    spawn(scene, meshes, "va_cockpit_holo_hud_dash", (0.0, +0.76, 0.0))
    # Rear canopy arch sits safely behind camera at Y=-0.94; crown clears HUD combiner cleanly!
    spawn(scene, meshes, "va_cockpit_flush_canopy_arch", (0.0, +0.20, 0.66), scale=1.18)
    spawn(scene, meshes, "va_cockpit_avionics_firewall", (0.0, -1.24, 0.0))

    # Sleek exterior stealth fighter nose chines, recessed plasma cannons & chin EO/IR visible outside windscreen!
    spawn(scene, meshes, "va_ext_lerx_chine_strake", (-1.18, 2.55, 0.48), rot_deg=(0, 0, 90), scale=0.88)
    spawn(scene, meshes, "va_ext_lerx_chine_strake", (+1.18, 2.55, 0.48), rot_deg=(0, 0, 90), scale=0.88)
    spawn(scene, meshes, "va_ext_recessed_plasma_cannon", (-1.38, 2.25, 0.56), rot_deg=(0, 0, 90), scale=0.80)
    spawn(scene, meshes, "va_ext_recessed_plasma_cannon", (+1.38, 2.25, 0.56), rot_deg=(0, 0, 90), scale=0.80)
    spawn(scene, meshes, "va_ext_chin_eoir_sensor_pod", (0.0, 3.05, 0.42), rot_deg=(0, 0, 90), scale=0.95)

    # Dark lower stealth cockpit tub cheek walls
    for sx in (-1.0, 1.0):
        add_stealth_box(scene, (sx * 0.96, 0.05, 0.33), (0.14, 2.40, 0.66))

    # Clean aerospace cockpit lighting (visible_glossy=False on fill lights -> ZERO giant light spheres on canopy glass!)
    add_area_light(scene, "OrbitalSunKey", (3.6, 4.2, 3.2), (0.0, 0.25, 0.72), energy=920.0, color=(0.98, 0.92, 0.82), size=2.2, visible_glossy=False)
    add_area_light(scene, "CoolRimL", (-3.2, 3.0, 2.4), (0.0, 0.0, 0.78), energy=460.0, color=(0.56, 0.82, 1.0), size=2.0, visible_glossy=False)
    add_area_light(scene, "CockpitMapFill", (-0.30, -0.25, 1.54), (0.04, 0.26, 0.68), energy=95.0, color=(0.88, 0.95, 1.0), size=0.65, visible_glossy=False)
    add_point_light(scene, "SeatHighlight", (-0.64, -0.36, 1.26), energy=75.0, color=(1.0, 0.95, 0.86), radius=0.28, visible_glossy=False)
    add_point_light(scene, "HUDGreenBounce", (0.0, 0.56, 0.92), energy=28.0, color=(0.16, 0.98, 0.66), radius=0.20, visible_glossy=False)
    add_point_light(scene, "HOTASRightFill", (0.48, 0.14, 1.02), energy=55.0, color=(0.86, 0.94, 1.0), radius=0.24, visible_glossy=False)

    # Elevated over-left-shoulder fighter POV cleanly INSIDE canopy & IN FRONT of rear arch:
    # Shows 30-deg reclined quilted ejection seat + twin gold overhead handles + EJECTION SEAT decal (lower right),
    # BOTH left split throttle & right F-22 sidestick HOTAS, ALL 3 curved MFDs, emerald HUD combiner & clear gold canopy!
    add_camera(scene, (-0.44, -0.86, 1.44), (0.06, 0.56, 0.82), lens=15.0)
    return render_to_u8(scene, tmp_png)


# ---------------------------------------------------------------------------
# Shot 2: Varda Stealth Courier Corridor + Physicalized S1/S2 Systems
# ---------------------------------------------------------------------------
def render_shot2_corridor_and_systems(scene: bpy.types.Scene, meshes: dict[str, bpy.types.Mesh], tmp_png: str) -> np.ndarray:
    clear_objects(scene)
    configure_cycles(scene, 1360, 765, samples=96, exposure=0.56)
    set_world(scene, horizon=(0.10, 0.16, 0.28), zenith=(0.03, 0.05, 0.11), ground=(0.02, 0.025, 0.04), strength=0.90)

    # Continuous 8m stealth courier corridor: dark titanium + smoked glass floor trench & inverted-V stealth ceiling!
    for x in (-2.0, 0.0, 2.0, 4.0):
        spawn(scene, meshes, "va_int_floor_grate_spine_2m", (x, 0.0, 0.0))
        spawn(scene, meshes, "va_int_ceiling_stealth_spine_2m", (x, 0.0, 0.0))
    spawn(scene, meshes, "va_int_floor_grate_spine_2m", (6.0, 0.0, 0.0))
    spawn(scene, meshes, "va_int_ceiling_stealth_spine_2m", (6.0, 0.0, 0.0))

    # Port wall (Y = +1.20 facing -Y): faceted stealth walls + folding crew jumpseat/helmet pod + flush conduit & open 3-fuse box!
    spawn(scene, meshes, "va_int_corridor_stealth_rib_2m", (-2.0, 1.20, 0.0))
    spawn(scene, meshes, "va_int_crew_jumpseat_pod_2m", (0.0, 1.56, 0.0))
    spawn(scene, meshes, "va_int_corridor_stealth_rib_2m", (2.0, 1.20, 0.0))
    spawn(scene, meshes, "va_sys_conduit_flush_run_2m", (2.0, 1.18, 0.62))
    spawn(scene, meshes, "va_sys_relay_fuse_panel", (1.56, 1.16, 0.96))

    # Starboard wall (Y = -1.20 facing +Y): faceted wall + 2-tier open recessed S1 stealth physicalized component alcove!
    spawn(scene, meshes, "va_int_corridor_stealth_rib_2m", (-2.0, -1.20, 0.0), rot_deg=(0, 0, 180))
    spawn(scene, meshes, "va_sys_conduit_flush_run_2m", (-2.0, -1.18, 0.62), rot_deg=(0, 0, 180))

    # 6 physicalized S1 stealth component cartridges neatly racked on lower (Z=0.06) & upper (Z=1.00) stealth bay shelves!
    bay_xs = (-0.42, 0.56, 1.54)
    lower_sys = ("va_sys_power_core_s1", "va_sys_shield_emitter_s1", "va_sys_cryo_cooler_s1")
    upper_sys = ("va_sys_capacitor_cell_s1", "va_sys_recon_avionics_pack", "va_sys_life_support_compact")
    for bx, pid_lo, pid_hi in zip(bay_xs, lower_sys, upper_sys):
        spawn(scene, meshes, pid_lo, (bx, -1.42, 0.06), rot_deg=(0, 0, 180))
        spawn(scene, meshes, pid_hi, (bx, -1.42, 1.00), rot_deg=(0, 0, 180))
    # Sleek carbon shelf divider, top header & rear alcove firewall framing the 6 S1 modules
    add_stealth_box(scene, (0.56, -1.44, 0.96), (3.10, 0.62, 0.06))
    add_stealth_box(scene, (0.56, -1.78, 1.28), (3.30, 0.14, 2.66))
    add_stealth_box(scene, (0.56, -1.48, 2.26), (3.16, 0.64, 0.56))
    add_stealth_box(scene, (2.36, -1.46, 1.28), (0.48, 0.64, 2.60))
    spawn(scene, meshes, "va_sys_conduit_flush_run_2m", (0.56, -1.20, 2.04), rot_deg=(0, 0, 180))

    # Fore & Aft razor-chamfered hexagonal chevron pressure bulkheads!
    spawn(scene, meshes, "va_int_bulkhead_chevron_door_2m", (-3.05, 0.0, 0.0))
    spawn(scene, meshes, "va_int_bulkhead_chevron_door_2m", (2.96, 0.0, 0.0))

    # Aft interceptor engineering chamber visible right through the split chevron doorway!
    spawn(scene, meshes, "va_sys_engine_manifold_s2", (5.15, 0.0, 0.0), rot_deg=(0, 0, 90))
    spawn(scene, meshes, "va_sys_jump_spool_s1", (4.10, -0.78, 0.0), rot_deg=(0, 0, 145))
    spawn(scene, meshes, "va_int_corridor_stealth_rib_2m", (4.2, 1.20, 0.0))
    spawn(scene, meshes, "va_int_corridor_stealth_rib_2m", (4.2, -1.20, 0.0), rot_deg=(0, 0, 180))
    add_stealth_box(scene, (6.50, 0.0, 1.35), (0.20, 4.0, 2.90))
    add_stealth_box(scene, (-3.35, 0.0, 1.35), (0.20, 3.6, 2.90))

    # Crisp Star-Citizen stealth interior lighting: ice-cyan overhead spine washes + gold/cyan module highlights!
    for lx in (-1.4, 0.5, 2.2):
        add_area_light(scene, f"SpineKey_{lx}", (lx, 0.0, 2.26), (lx, 0.0, 0.0), energy=88.0, color=(0.82, 0.94, 1.0), size=1.4, size_y=0.55)
    add_area_light(scene, "RackWash", (0.56, 0.25, 1.75), (0.56, -1.35, 0.95), energy=145.0, color=(0.94, 0.97, 1.0), size=2.4, size_y=0.8)
    add_point_light(scene, "EngineCobalt", (4.35, 0.0, 1.35), energy=220.0, color=(0.14, 0.64, 1.0), radius=0.42)
    add_point_light(scene, "PowerGoldBounce", (-0.42, -0.82, 0.52), energy=60.0, color=(1.0, 0.72, 0.24), radius=0.28)
    add_point_light(scene, "JumpSeatWash", (-0.10, 0.88, 1.56), energy=125.0, color=(0.82, 0.94, 1.0), radius=0.35)
    add_point_light(scene, "FloorTrenchGlow", (0.7, 0.0, -0.06), energy=36.0, color=(0.16, 0.84, 1.0), radius=0.26)

    add_camera(scene, (-2.38, 0.24, 1.38), (2.80, -0.14, 1.12), lens=22.0)
    return render_to_u8(scene, tmp_png)


# ---------------------------------------------------------------------------
# Shot 3: Exterior Fighter Maintenance Hatches (Pulled-Out S1 Modules) + Open Stealth Missile Bay & Chin EO/IR
# ---------------------------------------------------------------------------
def render_shot3_service_bays_and_weapons(scene: bpy.types.Scene, meshes: dict[str, bpy.types.Mesh], tmp_png: str) -> np.ndarray:
    clear_objects(scene)
    configure_cycles(scene, 1360, 765, samples=96, exposure=0.40)
    set_world(scene, horizon=(0.14, 0.20, 0.30), zenith=(0.04, 0.065, 0.12), ground=(0.025, 0.032, 0.045), strength=1.10)
    # Matte concrete hangar tarmac floor in Shot 3 (ZERO glossy plastic reflections!)
    add_studio_floor(scene, size=40.0, z=0.0, col=(0.15, 0.16, 0.175), rough=0.82)

    # Sleek dark-carbon fighter fuselage maintenance wall backdrop housing 3 OPEN external hatch bays!
    add_stealth_box(scene, (0.0, 2.28, 1.25), (7.60, 0.42, 2.50), col=(0.048, 0.058, 0.078))
    add_stealth_box(scene, (0.0, 1.92, 0.22), (7.60, 0.88, 0.44), col=(0.056, 0.068, 0.090))
    # Flush matte stealth fuselage armor panels above hatches (vertical 90 deg -> zero overhead glare!)
    for ax in (-2.2, 0.0, 2.2):
        spawn(scene, meshes, "va_ext_stealth_armor_chevron", (ax, 1.72, 2.48), rot_deg=(90, 0, 0))

    # 3 OPEN EXTERNAL FIGHTER SERVICE HATCH BAYS (`va_int_external_hatch_bay_frame`) WITH PULLED-OUT S1 MODULES!
    hatch_specs = [
        (-1.62, "va_sys_power_core_s1",     0.54),  # Proudly slid halfway out: gold heatsink + glowing fusion core!
        ( 0.00, "va_sys_shield_emitter_s1", 0.36),  # Partway out: ice-cyan toroidal shield rings!
        (+1.62, "va_sys_cryo_cooler_s1",    0.22),  # Slid out cleanly: twin micro-turbines & cryo valve!
    ]
    for hx, mod_id, pull_y in hatch_specs:
        spawn(scene, meshes, "va_int_external_hatch_bay_frame", (hx, 1.56, 0.44))
        spawn(scene, meshes, mod_id, (hx, 1.56 + 0.34 - pull_y, 0.65))

    # Retractable sleek fighter boarding ladder deployed gracefully on far left flank!
    spawn(scene, meshes, "va_int_boarding_ladder_retractable", (-3.05, 1.56, 0.0))

    # FOREGROUND HERO: OPEN SERRATED VENTRAL STEALTH MISSILE BAY (doors splayed wide 138 deg -> ALL 4 AIM-90 MISSILES SHINE!)
    bay_ob = spawn(scene, meshes, "va_ext_internal_weapon_bay", (0.78, -0.95, 0.0), rot_deg=(0.0, 0.0, -28.0))
    ground_on_z(bay_ob, 0.0)

    # FOREGROUND LEFT: DIAMOND-FACETED SAPPHIRE CHIN EO/IR TARGETING POD + RECESSED TWIN PLASMA CANNON (100% uncropped!)
    eoir_ob = spawn(scene, meshes, "va_ext_chin_eoir_sensor_pod", (-1.52, -0.52, 0.0), rot_deg=(0.0, 0.0, -32.0))
    ground_on_z(eoir_ob, 0.0)
    gun_ob = spawn(scene, meshes, "va_ext_recessed_plasma_cannon", (-1.62, -1.58, 0.0), rot_deg=(0.0, 0.0, -22.0))
    ground_on_z(gun_ob, 0.0)

    # Grounded realistic aerospace hangar lighting (crisp raking sunlight/bay key + cool overcast sky fill, ZERO glossy toy glare!)
    set_world(scene, horizon=(0.24, 0.28, 0.34), zenith=(0.10, 0.14, 0.21), ground=(0.06, 0.065, 0.075), strength=1.18)
    add_area_light(scene, "HangarRakingKey", (-5.2, -5.6, 5.2), (0.0, 0.4, 0.7), energy=2200.0, color=(1.0, 0.96, 0.91), size=3.4, size_y=2.2)
    add_area_light(scene, "SkyBounceRim", (5.8, 3.8, 4.8), (0.0, 0.2, 0.7), energy=1200.0, color=(0.76, 0.86, 0.98), size=4.6, size_y=2.8)
    add_area_light(scene, "BayWorkFill", (0.0, -2.2, 1.95), (0.0, 1.50, 1.05), energy=360.0, color=(0.92, 0.95, 0.98), size=3.6, size_y=0.9, visible_glossy=False)
    add_point_light(scene, "PowerOchreKey", (-1.62, 0.80, 1.08), energy=55.0, color=(0.94, 0.82, 0.56), radius=0.25)
    add_point_light(scene, "ShieldCyanKey", (0.0, 0.92, 1.08), energy=55.0, color=(0.36, 0.82, 0.96), radius=0.25)
    add_point_light(scene, "MissileBayWash", (0.75, -1.15, 1.55), energy=125.0, color=(0.96, 0.98, 1.0), radius=0.35)

    add_camera(scene, (-0.36, -5.15, 2.38), (-0.12, 0.22, 0.72), lens=30.0)
    return render_to_u8(scene, tmp_png)


# ---------------------------------------------------------------------------
# Shot 4: Twin 2D-Vectoring Stealth Nozzles + S-Duct Intakes + V-Tails + Wingtips + Tri-Gear
# ---------------------------------------------------------------------------
def render_shot4_propulsion_and_hardware(scene: bpy.types.Scene, meshes: dict[str, bpy.types.Mesh], tmp_png: str) -> np.ndarray:
    clear_objects(scene)
    configure_cycles(scene, 1360, 765, samples=96, exposure=0.42)
    set_world(scene, horizon=(0.24, 0.29, 0.36), zenith=(0.10, 0.15, 0.23), ground=(0.06, 0.068, 0.078), strength=1.22)
    add_studio_floor(scene, size=48.0, z=0.0, col=(0.15, 0.16, 0.175), rough=0.82)

    # Museum-grade Star-Citizen Varda stealth hardware flightline tarmac layout (ZERO overlap, ZERO edge cropping, ALL on Z=0!)
    placements = [
        # CENTER HERO PAIR: TWIN CLEANLY SEPARATED F-22/YF-23 2D-VECTORING NOZZLES (turned 126 deg -> BOTH open cobalt throats shine!)
        ("va_ext_2d_vector_nozzle",         (-0.98,  0.65, 0.0), (0.0,  0.0,  126.0)),
        ("va_ext_2d_vector_nozzle",         (+0.92,  0.15, 0.0), (0.0,  0.0,  126.0)),
        # BACK ROW: Twin Canted Stealth V-Tail Fins framing Ventral Stealth Airlock Collar!
        ("va_ext_cantilever_v_tail_fin",    (-3.20,  2.25, 0.0), (0.0,  0.0,  -32.0)),
        ("va_int_airlock_ventral_collar",   (-0.10,  3.55, 0.0), (44.0, 0.0,   10.0)),
        ("va_ext_cantilever_v_tail_fin",    (+3.10,  2.25, 0.0), (0.0,  0.0, -148.0)),
        # MID FLANKS: Cantilevered S-Duct Caret Intake (left) & Sleek Wheeled Folding Tri-Gear (right)!
        ("va_ext_s_duct_intake_cowl",       (-3.25, -0.35, 0.0), (0.0,  0.0,  -34.0)),
        ("va_ext_stealth_landing_gear",     (+3.45, -0.05, 0.0), (0.0,  0.0,  -32.0)),
        # FOREGROUND ARC: LERX Chine Strake, Serrated Thermal Louver, Armor Chevron, Swept Wingtip RCS & Recon Pod!
        ("va_ext_lerx_chine_strake",        (-2.55, -2.35, 0.0), (14.0, 0.0,  -16.0)),
        ("va_ext_serrated_radiator_louver", (-0.42, -2.00, 0.0), (20.0, 0.0,    8.0)),
        ("va_ext_stealth_armor_chevron",    (+1.68, -2.10, 0.0), (20.0, 0.0,  -10.0)),
        ("va_ext_swept_wingtip_rcs",        (+3.25, -2.05, 0.0), (14.0, 0.0, -152.0)),
        ("va_ext_external_service_pod",     (-0.68, -3.45, 0.0), (0.0,  0.0,  -16.0)),
    ]
    for pid, pos, rot_deg in placements:
        ob = spawn(scene, meshes, pid, pos, rot_deg)
        ground_on_z(ob, 0.0)

    # Crisp raking daylight aerospace flightline lighting + cool overcast sky fill (ZERO neon / toy-orange kicker!)
    add_area_light(scene, "FlightlineSunKey", (-6.2, -7.0, 5.4), (0.0, 0.2, 0.5), energy=2800.0, color=(1.0, 0.96, 0.91), size=3.8, size_y=2.6)
    add_area_light(scene, "OvercastSkyRim", (6.4, 5.4, 5.2), (0.0, 0.0, 0.5), energy=1500.0, color=(0.74, 0.85, 0.98), size=5.4, size_y=3.2)
    add_area_light(scene, "CoolSideFill", (-6.4, 3.6, 3.2), (0.0, 0.0, 0.4), energy=540.0, color=(0.82, 0.88, 0.96), size=3.4)
    add_point_light(scene, "NozzleGlow1", (-0.30, -0.35, 0.52), energy=95.0, color=(0.22, 0.64, 0.98), radius=0.28)
    add_point_light(scene, "NozzleGlow2", (+1.60, -0.85, 0.52), energy=95.0, color=(0.22, 0.64, 0.98), radius=0.28)

    add_camera(scene, (0.10, -10.35, 4.45), (0.08, 0.05, 0.52), lens=34.0)
    return render_to_u8(scene, tmp_png)


# ---------------------------------------------------------------------------
# Shots 5 & 6: Clean Labeled Studio Catalog Grids (All 36 Parts!)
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
    cell_w: int = 224,
    cell_h: int = 228,
    samples: int = 48,
    pad: int = 6,
) -> np.ndarray:
    header_h = 46
    out_w = cols * cell_w + (cols + 1) * pad
    out_h = header_h + rows * cell_h + (rows + 1) * pad
    canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    canvas[:, :] = (9, 12, 18)

    _fill_rect(canvas, 0, 0, out_w, header_h, (15, 20, 30))
    _fill_rect(canvas, 0, header_h - 3, out_w, header_h, (24, 152, 216))
    _fill_rect(canvas, 0, header_h - 6, 260, header_h - 3, (224, 156, 36))
    _draw_text(canvas, title, 14, 15, scale=2, col=(238, 244, 255))
    sub_tris = sum(manifest_parts[p]["tris"] for p in part_ids)
    stat_str = f"{len(part_ids)} PARTS | {sub_tris:,d} TRIS"
    _draw_text(canvas, stat_str, out_w - len(stat_str) * 12 - 14, 15, scale=2, col=(244, 182, 42))

    clear_objects(scene)
    configure_cycles(scene, cell_w, cell_h, samples=samples, exposure=0.40)
    set_world(scene, horizon=(0.25, 0.30, 0.36), zenith=(0.10, 0.14, 0.22), ground=(0.06, 0.07, 0.08), strength=1.22)
    add_studio_floor(scene, size=18.0, z=0.0, col=(0.15, 0.16, 0.175), rough=0.82)
    add_area_light(scene, "CatKey", (-3.2, -3.4, 3.6), (0.0, 0.0, 0.6), energy=920.0, color=(1.0, 0.97, 0.93), size=2.4)
    add_area_light(scene, "CatRim", (3.2, 2.8, 2.8), (0.0, 0.0, 0.6), energy=560.0, color=(0.74, 0.86, 0.98), size=2.8)
    add_area_light(scene, "CatFill", (2.4, -3.2, 1.8), (0.0, 0.0, 0.5), energy=360.0, color=(0.90, 0.94, 0.98), size=2.6)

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

        # Ideal per-part studio presentation angles so EVERY hero detail face looks right at camera!
        pitch_deg = 0.0
        yaw_deg = 24.0
        elev_deg = 22.0
        if pid in ("va_cockpit_ejection_seat", "va_cockpit_sidestick_hotas", "va_cockpit_flush_canopy_arch", "va_cockpit_avionics_firewall"):
            yaw_deg = 148.0  # Front face is +Y -> spin toward studio camera (-Y)!
        elif pid in ("va_cockpit_holo_hud_dash", "va_cockpit_wso_rear_station"):
            yaw_deg = 16.0
            elev_deg = 15.0  # Ergonomic pilot-eye angle showcasing curved MFDs, HUD combiner & dual trackballs!
        elif pid == "va_int_ceiling_stealth_spine_2m":
            pitch_deg = 180.0  # Flip ceiling spine to showcase inverted-V ice-cyan cove strips & ducts!
            yaw_deg = 24.0
            elev_deg = 24.0
        elif pid == "va_int_bulkhead_chevron_door_2m":
            yaw_deg = -58.0
        elif pid == "va_sys_relay_fuse_panel":
            yaw_deg = -26.0  # Look right inside the 3 glowing stealth fuse cartridges!
            elev_deg = 16.0
        elif pid == "va_ext_2d_vector_nozzle":
            yaw_deg = 128.0  # Look directly into the open hollow 2D chevron throat + blazing cobalt flameholder!
            elev_deg = 16.0
        elif pid == "va_ext_cantilever_v_tail_fin":
            yaw_deg = -32.0  # Front-lit brushed titanium leading edge + gold/cobalt squadron tail flash!
            elev_deg = 18.0
        elif pid in ("va_ext_recessed_plasma_cannon", "va_ext_external_service_pod"):
            yaw_deg = 144.0
        elif pid in ("va_ext_s_duct_intake_cowl", "va_ext_chin_eoir_sensor_pod"):
            yaw_deg = -40.0  # Showcase diamond caret mouth & sapphire EO/IR prism!
        elif pid == "va_ext_internal_weapon_bay":
            yaw_deg = -32.0
            elev_deg = 32.0  # Clearly look inside wide-splayed serrated doors at all 4 tucked AIM-90 missiles!
        elif pid in ("va_int_floor_grate_spine_2m", "va_int_airlock_ventral_collar",
                     "va_ext_lerx_chine_strake", "va_ext_swept_wingtip_rcs",
                     "va_ext_serrated_radiator_louver", "va_ext_stealth_armor_chevron"):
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
        rad = max(0.30, span.length * 0.5)
        # Extra headroom for tall narrow parts like landing gear & retractable boarding ladder!
        dist_mult = 2.58 if span.z > max(span.x, span.y) * 1.25 else 2.28
        dist = rad * dist_mult
        el = math.radians(elev_deg)
        az = math.radians(-18.0)
        target = Vector((0.0, 0.0, span.z * 0.48))
        cam.location = target + Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * dist
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()

        cell_img = render_to_u8(scene, tmp_png)
        bpy.data.objects.remove(ob, do_unlink=True)

        pill_txt, pill_col = CAT_PILL.get(cat, ("PART", (200, 200, 200)))
        _fill_rect(cell_img, 0, 0, cell_w, 22, (12, 16, 24))
        _fill_rect(cell_img, 0, 0, 4, 22, pill_col)
        _draw_text(cell_img, pill_txt, 9, 7, scale=1, col=pill_col)
        tri_s = f"{info['tris']:,d}T"
        _draw_text(cell_img, tri_s, cell_w - len(tri_s) * 6 - 8, 7, scale=1, col=(218, 226, 238))

        _fill_rect(cell_img, 0, cell_h - 22, cell_w, cell_h, (12, 16, 24))
        short_id = pid.removeprefix("va_")
        max_chars = max(14, (cell_w - 14) // 6)
        _draw_text(cell_img, short_id[:max_chars], 7, cell_h - 15, scale=1, col=(236, 244, 255))

        x0 = pad + c * (cell_w + pad)
        y0 = header_h + pad + r * (cell_h + pad)
        canvas[y0:y0 + cell_h, x0:x0 + cell_w] = cell_img

    return canvas


# ---------------------------------------------------------------------------
# Shot 7: Master 1400x900 (< 480 KB) 6-Up Star-Citizen Showcase Sheet
# ---------------------------------------------------------------------------
def build_6up_sheet(images: list[tuple[str, np.ndarray]], total_tris: int) -> np.ndarray:
    tw, th = 452, 266
    pad = 10
    header_h = 48
    out_w = 3 * tw + 4 * pad  # 1396 px <= 1400!
    out_h = header_h + 2 * th + 3 * pad  # 610 px <= 900!
    sheet = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    sheet[:, :] = (9, 12, 18)
    _fill_rect(sheet, 0, 0, out_w, header_h, (15, 21, 32))
    _fill_rect(sheet, 0, header_h - 3, out_w, header_h, (24, 152, 216))
    _fill_rect(sheet, 0, header_h - 6, 300, header_h - 3, (224, 156, 36))
    _draw_text(sheet, "VARDA AEROSPACE // STAR-CITIZEN STEALTH SHIP KIT", 14, 15, scale=2, col=(238, 246, 255))
    rtxt = f"36/36 GLBS | {total_tris:,d} NANITE TRIS"
    _draw_text(sheet, rtxt, out_w - len(rtxt) * 12 - 14, 15, scale=2, col=(244, 182, 42))

    for idx, (label, img) in enumerate(images[:6]):
        r, c = divmod(idx, 3)
        tile = fit_rgb_u8(img, tw, th, bg=(9, 12, 18))
        _fill_rect(tile, 0, th - 22, tw, th, (11, 15, 23))
        _fill_rect(tile, 0, th - 22, 4, th, (24, 152, 216) if idx % 2 == 0 else (224, 156, 36))
        _draw_text(tile, label, 10, th - 15, scale=1, col=(238, 244, 255))
        x0 = pad + c * (tw + pad)
        y0 = header_h + pad + r * (th + pad)
        sheet[y0:y0 + th, x0:x0 + tw] = tile
    return sheet


# ---------------------------------------------------------------------------
# Main Entrypoint
# ---------------------------------------------------------------------------
def main() -> int:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    print("[preview_varda_aerospace] Building & exporting all 36 Varda Aerospace Nanite GLBs...", flush=True)
    manifest, cached_meshes = build_and_export_all(out_dir=VA_OUT_DIR, livery="stealth", keep_meshes=True)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_png = os.path.join(tmpdir, "frame.png")
        shots: list[tuple[str, str, np.ndarray]] = []

        print("[preview_varda_aerospace] Rendering Shot 1/6: Stealth Fighter Cockpit POV...", flush=True)
        img1 = render_shot1_cockpit_pov(scene, cached_meshes, tmp_png)
        shots.append(("1. STEALTH FIGHTER COCKPIT POV // 30-DEG SEAT + HUD", "va_kit_1_stealth_cockpit_pov.jpg", img1))

        print("[preview_varda_aerospace] Rendering Shot 2/6: Stealth Courier Corridor & S1/S2 Systems...", flush=True)
        img2 = render_shot2_corridor_and_systems(scene, cached_meshes, tmp_png)
        shots.append(("2. STEALTH CORRIDOR + S1/S2 PHYSICALIZED SYSTEMS", "va_kit_2_stealth_corridor_and_systems.jpg", img2))

        print("[preview_varda_aerospace] Rendering Shot 3/6: Exterior Service Bays + Weapons Bay...", flush=True)
        img3 = render_shot3_service_bays_and_weapons(scene, cached_meshes, tmp_png)
        shots.append(("3. EXTERNAL S1 SERVICE HATCHES + MISSILE BAY + EO/IR", "va_kit_3_exterior_service_bays_and_weapons.jpg", img3))

        print("[preview_varda_aerospace] Rendering Shot 4/6: Twin 2D Nozzles + Stealth Hardware...", flush=True)
        img4 = render_shot4_propulsion_and_hardware(scene, cached_meshes, tmp_png)
        shots.append(("4. TWIN 2D VECTOR NOZZLES + STEALTH HARDWARE", "va_kit_4_propulsion_and_stealth_hardware.jpg", img4))

        int_sys_ids = [p for p in PART_ORDER if VARDA_AEROSPACE_PARTS[p][1]["category"] in ("1_interior", "2_systems", "3_cockpit")]
        ext_ids = [p for p in PART_ORDER if VARDA_AEROSPACE_PARTS[p][1]["category"] == "4_exterior"]

        print(f"[preview_varda_aerospace] Rendering Shot 5/6: Catalog Interior, Systems & Cockpit ({len(int_sys_ids)} parts)...", flush=True)
        img5 = render_catalog_grid(
            scene, cached_meshes, manifest["parts"], int_sys_ids,
            cols=6, rows=4,
            title="VARDA AEROSPACE // INTERIOR, S1/S2 SYSTEMS & COCKPIT (24 PARTS)",
            tmp_png=tmp_png, cell_w=224, cell_h=228, samples=48, pad=6,
        )
        shots.append(("5. CATALOG: 24 INTERIOR, SYSTEMS + COCKPIT", "va_kit_5_catalog_interior_and_systems.jpg", img5))

        print(f"[preview_varda_aerospace] Rendering Shot 6/6: Catalog Exterior Stealth Hardware ({len(ext_ids)} parts)...", flush=True)
        img6 = render_catalog_grid(
            scene, cached_meshes, manifest["parts"], ext_ids,
            cols=4, rows=3,
            title="VARDA AEROSPACE // EXTERIOR STEALTH HARDWARE KIT (12 PARTS)",
            tmp_png=tmp_png, cell_w=336, cell_h=300, samples=56, pad=8,
        )
        shots.append(("6. CATALOG: 12 EXTERIOR STEALTH HARDWARE PARTS", "va_kit_6_catalog_exterior_parts.jpg", img6))

        sheet = build_6up_sheet([(lbl, im) for lbl, _fn, im in shots], manifest["total_tris"])

        for _lbl, fname, im in shots:
            fpath = os.path.join(VA_OUT_DIR, fname)
            sz, rw, rh = save_jpeg_under_limit(fpath, im, max_bytes=460_000, max_w=1400, max_h=1000)
            print(f"[preview_varda_aerospace] Saved {fname:48s} {rw}x{rh} ({sz // 1024:3d} KB)", flush=True)

        sheet_path = os.path.join(VA_OUT_DIR, "va_kit_sheet_6up.jpg")
        s_sz, sw, sh = save_jpeg_under_limit(sheet_path, sheet, max_bytes=450_000, max_w=1400, max_h=900)
        print(f"[preview_varda_aerospace] Saved {'va_kit_sheet_6up.jpg':48s} {sw}x{sh} ({s_sz // 1024:3d} KB)", flush=True)

    print(f"[preview_varda_aerospace] ALL DONE in {time.time() - t0:.1f}s!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
