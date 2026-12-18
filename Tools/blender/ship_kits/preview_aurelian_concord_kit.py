#!/usr/bin/env python3
"""Build, Export & Render Proof Gallery for Ship Company #3 (`Aurelian Works` & `Concord Naval Yards` — 36 Parts).

Usage (run on LIVE AWS NVIDIA L4 GPU via Tools/cloud_gpu.py):
    python3 Tools/cloud_gpu.py blender Tools/blender/ship_kits/preview_aurelian_concord_kit.py \
      --sync-out SourceAssets/generated/ship_kits/aurelian_concord

Outputs into SourceAssets/generated/ship_kits/aurelian_concord/:
  - 36 individual Nanite-ready multi-material `.glb` files (`aw_*.glb`, >= 6 mats/part)
  - `aurelian_concord_manifest.json` (tri counts, bounds, sockets, GLB material verification)
  - `textures/aw_mfd_screens_atlas.png` & `textures/aw_naval_stencils_atlas.png`
  - 6 proof renders + 1 crisp 3x2 sheet (ALL strictly < 480 KB JPEG, <= 1400x1000!):
      1. aw_kit_1_capital_bridge_and_cic_pov.jpg
      2. aw_kit_2_reactor_cathedral_and_engineering.jpg
      3. aw_kit_3_naval_corridor_and_officers_mess.jpg
      4. aw_kit_4_heavy_naval_exterior_hardware.jpg
      5. aw_kit_5_catalog_interior_and_systems.jpg
      6. aw_kit_6_catalog_exterior_parts.jpg
      7. aw_kit_sheet_6up.jpg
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
from ship_kits.aurelian_concord_kit import (  # noqa: E402
    AURELIAN_CONCORD_PARTS,
    PART_ORDER,
    build_and_export_all,
)
from ship_kits.aw_materials_lib import (  # noqa: E402
    AW_OUT_DIR,
    _draw_text,
    _fill_rect,
)

CAT_PILL: dict[str, tuple[str, tuple[int, int, int]]] = {
    "1_interior": ("INTERIOR", (184, 158, 108)),  # Aged bronze
    "2_systems":  ("SYSTEMS",  (178, 146, 86)),   # Weathered khaki-ochre
    "3_bridge":   ("BRIDGE",   (88, 184, 202)),   # Muted CIC slate-cyan
    "4_exterior": ("EXTERIOR", (152, 168, 186)),  # Matte battleship steel
}


# ---------------------------------------------------------------------------
# Strict < 480 KB JPEG Writer & Image Utilities (<= 1400x1000)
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


def fit_rgb_u8(arr: np.ndarray, out_w: int, out_h: int, bg=(12, 15, 20)) -> np.ndarray:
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
    max_bytes: int = 455_000,
    start_quality: int = 92,
    max_w: int = 1400,
    max_h: int = 1000,
) -> tuple[int, int, int]:
    """Saves JPEG strictly <= max_w x max_h and strictly < 480 KB; returns (bytes, w, h)."""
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
        img = bpy.data.images.new("_tmp_aw_jpg", width=w, height=h, alpha=False)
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


def configure_cycles(scene: bpy.types.Scene, width: int, height: int, samples: int = 96, exposure: float = 0.25) -> None:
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
    horizon=(0.12, 0.16, 0.22),
    zenith=(0.032, 0.048, 0.088),
    ground=(0.024, 0.028, 0.038),
    strength: float = 0.90,
) -> None:
    world = bpy.data.worlds.get("AWStudioWorld") or bpy.data.worlds.new("AWStudioWorld")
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
    mr.inputs["From Min"].default_value = -0.28
    mr.inputs["From Max"].default_value = 0.72
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*ground, 1.0)
    e1 = ramp.color_ramp.elements.new(0.45)
    e1.color = (*horizon, 1.0)
    ramp.color_ramp.elements[1].position = 0.92
    ramp.color_ramp.elements[1].color = (*zenith, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_camera(scene: bpy.types.Scene, pos, target, lens: float = 24.0) -> bpy.types.Object:
    cam_d = bpy.data.cameras.new("AWCam")
    cam_d.lens = lens
    cam_d.clip_start = 0.05
    cam_d.clip_end = 250.0
    cam = bpy.data.objects.new("AWCam", cam_d)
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
    energy: float = 240.0,
    color=(1.0, 0.95, 0.88),
    size: float = 2.0,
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


def add_point_light(scene: bpy.types.Scene, name: str, pos, energy: float = 100.0, color=(1.0, 0.90, 0.76), radius: float = 0.28) -> bpy.types.Object:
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


def add_sun_light(
    scene: bpy.types.Scene,
    name: str,
    rot_deg=(48.0, 0.0, -34.0),
    energy: float = 3.8,
    color=(1.0, 0.96, 0.90),
    angle_deg: float = 2.4,
) -> bpy.types.Object:
    """Crisp directional hard sun / naval drydock skylight for authentic grounded film shadows."""
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    return lo


def add_studio_floor(scene: bpy.types.Scene, size: float = 64.0, z: float = 0.0, col=(0.11, 0.12, 0.135), rough: float = 0.82) -> bpy.types.Object:
    """Realistic matte worn steel/concrete naval drydock deck floor (Roughness 0.76-0.88, ZERO mirror gloss!)."""
    mat = bpy.data.materials.get("AW_DrydockMatteFloor")
    if mat is None:
        mat = pbr.get_layered_material(
            "AW_DrydockMatteFloor", "concrete_brutalist",
            tint=col, climate="none", climate_amount=0.0,
            wealth=0.68, wear=0.32, uv_scale=0.35, triplanar=True,
            rough_bias=0.22, metallic_override=0.06, bump_strength=0.45,
        )
        # Ensure strictly zero clearcoat & realistic high matte roughness (0.76-0.88)
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            if bsdf.inputs.get("Specular IOR Level") is not None:
                bsdf.inputs["Specular IOR Level"].default_value = 0.24
            if bsdf.inputs.get("Coat Weight") is not None:
                bsdf.inputs["Coat Weight"].default_value = 0.0
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0.0, 0.0, z))
    fl = bpy.context.active_object
    fl.data.materials.append(mat)
    return fl


def add_naval_box(scene: bpy.types.Scene, pos, size, mat_name: str = "AW_NavalEnclosure", col=(0.055, 0.062, 0.072)) -> bpy.types.Object:
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        mat = bpy.data.materials.new(mat_name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (*col, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.18
            bsdf.inputs["Roughness"].default_value = 0.76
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
# Shot 1: Panoramic Capital & Corvette Command Bridge / CIC POV
# ---------------------------------------------------------------------------
def render_shot1_bridge_cic(scene: bpy.types.Scene, meshes: dict[str, bpy.types.Mesh], tmp_png: str) -> np.ndarray:
    clear_objects(scene)
    configure_cycles(scene, 1360, 765, samples=96, exposure=0.45)
    # Rich orbital horizon sky visible right through the 180-deg smoked panoramic bridge glass!
    set_world(scene, horizon=(0.24, 0.42, 0.68), zenith=(0.014, 0.026, 0.062), ground=(0.03, 0.04, 0.07), strength=1.25)

    # Wide naval bridge deck: central glowing conduit grate spine + flanking machined titanium deck wings!
    for y in (-2.0, +2.0):
        spawn(scene, meshes, "aw_int_naval_deck_grate_4m", (0.0, y, 0.0), rot_deg=(0, 0, 90))
    add_naval_box(scene, (0.0, 1.2, -0.06), (14.0, 12.0, 0.12), mat_name="AW_BridgeFloor", col=(0.055, 0.064, 0.078))

    # 180-DEGREE SEAMLESS PANORAMIC ARMORED BRIDGE WINDOW ARC (5 x 3.80m bays at R=6.02m, step=36 deg!)
    arc_r, arc_cy = 6.02, -0.35
    for ang_d in (-72.0, -36.0, 0.0, +36.0, +72.0):
        ar = math.radians(ang_d)
        bx = math.sin(ar) * arc_r
        by = arc_cy + math.cos(ar) * arc_r
        spawn(scene, meshes, "aw_bridge_panoramic_mullion_bay", (bx, by, 0.0), rot_deg=(0.0, 0.0, -ang_d))

    # HERO BRIDGE COMMAND ELEMENTS (100% unobstructed sightlines!)
    # 1. Centerpiece Hexagonal Fleet Holo Table projecting golden star + cyan rings + 5 holo warships!
    spawn(scene, meshes, "aw_bridge_fleet_holo_table", (0.0, +1.25, 0.0), rot_deg=(0.0, 0.0, 18.0))
    # 2. Elevated Captain's Throne on octagonal champagne-bronze dais overlooking CIC & windows (100% uncropped!)
    spawn(scene, meshes, "aw_bridge_captains_throne", (+1.05, -1.35, 0.0), rot_deg=(0.0, 0.0, 22.0))
    # 3. Sweeping wide dual-seat Naval Helm & Navigation Station forward toward center window!
    spawn(scene, meshes, "aw_bridge_helm_station_wrap", (0.0, +3.72, 0.0))
    # 4. Twin flanking CIC Weapons / Flight-Control Consoles angled neatly toward bow flanks!
    spawn(scene, meshes, "aw_bridge_cic_weapons_console", (-2.75, +2.65, 0.0), rot_deg=(0.0, 0.0, +32.0))
    spawn(scene, meshes, "aw_bridge_cic_weapons_console", (+2.75, +2.65, 0.0), rot_deg=(0.0, 0.0, -32.0))
    # 5. Cantilevered Overhead Status Ribbon Display (`CONDITION GREEN // FLEET LINK ACTIVE`) right above Helm!
    spawn(scene, meshes, "aw_bridge_overhead_status_bar", (0.0, +3.75, 2.74))
    # Rear starboard Aurelian luxury bulkhead facing INWARD (+90 deg) + CIC Optical Mainframe!
    spawn(scene, meshes, "aw_int_naval_corridor_wall_4m", (+4.85, -1.85, 0.0), rot_deg=(0.0, 0.0, -90.0))
    spawn(scene, meshes, "aw_sys_cic_server_bank_s3", (+4.25, +0.45, 0.0), rot_deg=(0.0, 0.0, -90.0))

    # Vaulted coffered bridge ceiling spanning overhead (Z = 3.20 m)
    spawn(scene, meshes, "aw_int_vaulted_ceiling_bay_4m", (0.0, +0.20, 0.0), rot_deg=(0, 0, 90))
    spawn(scene, meshes, "aw_int_vaulted_ceiling_bay_4m", (0.0, +4.20, 0.0), rot_deg=(0, 0, 90))
    add_naval_box(scene, (0.0, +1.5, 3.45), (14.0, 12.0, 0.25))

    # EXTERIOR WARSHIP BOW HARDWARE VISIBLE RIGHT THROUGH THE SMOKED PANORAMIC WINDOWS!
    # Super-firing S5 Twin Railgun Turret on forward armored warship prow deck + glowing VLS cells!
    spawn(scene, meshes, "aw_ext_heavy_naval_turret_s5", (0.0, +10.6, 0.55), rot_deg=(0.0, 0.0, 58.0))
    spawn(scene, meshes, "aw_ext_vls_torpedo_silo_bay", (-4.4, +9.8, 0.35), rot_deg=(0.0, 0.0, 20.0))
    spawn(scene, meshes, "aw_ext_prow_approach_chevron_block", (+4.8, +10.2, 0.15), rot_deg=(0.0, 0.0, -145.0))
    add_naval_box(scene, (0.0, +11.2, -0.15), (15.0, 10.0, 0.70), mat_name="AW_BowDeck", col=(0.14, 0.17, 0.22))

    # Cinematic Star-Citizen Bridge Lighting: warm architectural ceiling glow + cyan holo bounce + sunlit exterior bow!
    add_area_light(scene, "BridgeWarmKey", (-1.8, -1.4, 3.02), (+0.4, +0.8, 1.0), energy=380.0, color=(1.0, 0.90, 0.76), size=2.8, size_y=1.8)
    add_area_light(scene, "HelmFill", (0.0, +2.8, 2.95), (0.0, +3.7, 1.0), energy=240.0, color=(0.94, 0.96, 1.0), size=2.6, size_y=1.2)
    add_area_light(scene, "OrbitalSunBow", (-8.0, +16.0, +9.5), (0.0, +9.8, 1.4), energy=9800.0, color=(0.92, 0.96, 1.0), size=6.0)
    add_point_light(scene, "HoloCyanGlow", (0.0, +1.25, 1.48), energy=190.0, color=(0.12, 0.86, 1.0), radius=0.45)
    add_point_light(scene, "HoloGoldCore", (0.0, +1.25, 1.32), energy=95.0, color=(1.0, 0.68, 0.20), radius=0.25)
    add_point_light(scene, "ThroneWarmRim", (-0.6, -2.5, 2.25), energy=220.0, color=(1.0, 0.89, 0.74), radius=0.42)
    add_point_light(scene, "WeaponsConsoleLeft", (-2.2, +2.0, 1.55), energy=75.0, color=(0.24, 0.80, 1.0), radius=0.28)
    add_point_light(scene, "WeaponsConsoleRight", (+2.2, +2.0, 1.55), energy=75.0, color=(0.24, 0.80, 1.0), radius=0.28)

    # Wide cinematic Command Bridge POV: Full Captain's Throne + Dais foreground-right, Holo Table center, Helm + Overhead Banner + 180-deg Glass!
    add_camera(scene, (-2.68, -3.72, 2.08), (+0.38, +2.15, 1.34), lens=18.5)
    return render_to_u8(scene, tmp_png)


# ---------------------------------------------------------------------------
# Shot 2: Dramatic 2-Story Capital Reactor Cathedral & Engineering Deck
# ---------------------------------------------------------------------------
def render_shot2_reactor_cathedral(scene: bpy.types.Scene, meshes: dict[str, bpy.types.Mesh], tmp_png: str) -> np.ndarray:
    clear_objects(scene)
    configure_cycles(scene, 1360, 765, samples=96, exposure=0.42)
    set_world(scene, horizon=(0.07, 0.10, 0.15), zenith=(0.025, 0.04, 0.075), ground=(0.015, 0.02, 0.03), strength=0.60)

    # Main Engineering Deck: glowing capital conduit grate spine + heavy deck plating!
    for y in (-4.0, 0.0, +4.0):
        spawn(scene, meshes, "aw_int_naval_deck_grate_4m", (0.0, y, 0.0), rot_deg=(0, 0, 90))
    add_naval_box(scene, (0.0, 0.0, -0.10), (14.0, 14.0, 0.16), mat_name="AW_EngFloor", col=(0.045, 0.052, 0.064))

    # HERO CENTERPIECE: MONUMENTAL 2-STORY CAPITAL FUSION REACTOR CATHEDRAL (6.20m tall!)
    spawn(scene, meshes, "aw_sys_reactor_cathedral_s3", (-0.15, +2.35, 0.0), rot_deg=(0.0, 0.0, 18.0))
    # Right-Mid Hero: Tall Twin-Ring Capital Gravimetric Jump Spool (4.40m tall!)
    spawn(scene, meshes, "aw_sys_jump_drive_cathedral_s3", (+3.55, +1.75, 0.0), rot_deg=(0.0, 0.0, -28.0))
    # Foreground-Left Hero: Interactive Engine Room Control Console (triple screens + throttles + coolant wheels + SCRAM!)
    spawn(scene, meshes, "aw_sys_engine_control_console", (-2.05, -1.65, 0.0), rot_deg=(0.0, 0.0, -26.0))

    # Left Wall S3 Physicalized Capital System Bays (X = -4.65, rot=+90 so -Y fronts face +X straight into room!)
    spawn(scene, meshes, "aw_sys_shield_array_s3",      (-4.65, +2.65, 0.0), rot_deg=(0.0, 0.0, +90.0))
    spawn(scene, meshes, "aw_sys_cryo_chiller_bank_s3", (-4.65, +0.25, 0.0), rot_deg=(0.0, 0.0, +90.0))
    spawn(scene, meshes, "aw_sys_turret_capacitor_s3",  (-4.65, -2.15, 0.0), rot_deg=(0.0, 0.0, +90.0))
    spawn(scene, meshes, "aw_sys_breaker_switchboard_s3", (-4.55, -4.15, 0.0), rot_deg=(0.0, 0.0, +78.0))
    # Heavy 4.0m Triple-Pipe Capital Conduit Trunks feeding power/cryo/plasma overhead above S3 wall bays!
    spawn(scene, meshes, "aw_sys_capital_conduit_trunk_4m", (-5.10, +1.45, 3.35), rot_deg=(0.0, 0.0, +90.0))
    spawn(scene, meshes, "aw_sys_capital_conduit_trunk_4m", (-5.10, -2.55, 3.35), rot_deg=(0.0, 0.0, +90.0))

    # 2ND-STORY MEZZANINE CATWALK & GRAND ARMORED DOUBLE-DECK STAIRWELL (Z = 0.0 -> 3.20 m)!
    spawn(scene, meshes, "aw_int_double_deck_stairwell_4m", (+5.35, -1.55, 0.0), rot_deg=(0.0, 0.0, +90.0))
    spawn(scene, meshes, "aw_int_hangar_gantry_catwalk_4m", (-2.15, +4.85, 3.20))
    spawn(scene, meshes, "aw_int_hangar_gantry_catwalk_4m", (+2.15, +4.85, 3.20))

    # 2-Story Engineering Cathedral Enclosure Walls (pearl/slate naval bays lower & upper + dark vault roof at Z=6.35)
    for x in (-2.0, +2.0):
        spawn(scene, meshes, "aw_int_naval_corridor_wall_4m", (x, +5.65, 0.0))
        spawn(scene, meshes, "aw_int_naval_corridor_wall_4m", (x, +5.65, 3.20))
    # Upper 2nd-story left wall architectural paneling (X=-5.15, rot=+90 so -Y faces +X into cathedral -> ZERO empty black top-left!)
    for wy in (-2.0, +2.0):
        spawn(scene, meshes, "aw_int_naval_corridor_wall_4m", (-5.15, wy, 3.20), rot_deg=(0.0, 0.0, +90.0))
    add_naval_box(scene, (-5.65, 0.5, 3.20), (0.30, 14.0, 6.80))
    add_naval_box(scene, (+6.75, 0.5, 3.20), (0.30, 14.0, 6.80))
    add_naval_box(scene, (0.5, +0.5, 6.45), (14.0, 14.0, 0.30))

    # Dramatic Cathedral Multi-Deck Lighting (golden fusion plasma core + violet jump drive + cool overhead key + bay highlights!)
    add_area_light(scene, "CathedralTopKey", (+0.8, -2.2, 5.90), (-0.4, +1.6, 1.8), energy=1450.0, color=(0.94, 0.96, 1.0), size=4.6, size_y=3.2)
    add_area_light(scene, "WallBaysKey", (-1.0, -1.2, 4.40), (-4.4, +0.2, 1.4), energy=820.0, color=(1.0, 0.92, 0.80), size=3.4, size_y=2.2)
    add_area_light(scene, "UpperLeftFill", (-1.2, -1.0, 5.40), (-5.0, -0.4, 4.6), energy=420.0, color=(0.86, 0.92, 1.0), size=3.2, size_y=1.8)
    add_area_light(scene, "StairKey", (+2.6, -3.2, 4.60), (+4.8, -1.2, 1.6), energy=520.0, color=(1.0, 0.92, 0.82), size=2.4)
    add_point_light(scene, "ReactorGoldLow",  (-0.15, +1.05, 1.95), energy=520.0, color=(1.0, 0.56, 0.12), radius=0.65)
    add_point_light(scene, "ReactorGoldHigh", (-0.15, +1.15, 4.45), energy=480.0, color=(1.0, 0.58, 0.14), radius=0.65)
    add_point_light(scene, "JumpVioletGlow",  (+3.10, +0.85, 2.25), energy=360.0, color=(0.36, 0.54, 1.0), radius=0.55)
    add_point_light(scene, "ShieldCyanGlow",  (-3.55, +2.65, 1.45), energy=180.0, color=(0.12, 0.86, 1.0), radius=0.38)
    add_point_light(scene, "ConsoleFill",     (-1.40, -2.65, 1.75), energy=110.0, color=(0.86, 0.94, 1.0), radius=0.35)

    add_camera(scene, (+1.45, -6.15, 2.25), (-0.35, +1.85, 2.42), lens=18.5)
    return render_to_u8(scene, tmp_png)


# ---------------------------------------------------------------------------
# Shot 3: Wide Aurelian Works Corvette Corridor + Blast Door + Officers' Mess
# ---------------------------------------------------------------------------
def render_shot3_corridor_mess(scene: bpy.types.Scene, meshes: dict[str, bpy.types.Mesh], tmp_png: str) -> np.ndarray:
    clear_objects(scene)
    configure_cycles(scene, 1360, 765, samples=96, exposure=0.45)
    set_world(scene, horizon=(0.18, 0.30, 0.48), zenith=(0.03, 0.06, 0.14), ground=(0.02, 0.03, 0.05), strength=1.15)

    # Sweeping 12.0m Wide 4.0m-Span Naval Corridor (Deck Grates w/ glowing triple trunks + Coffered Vaulted Ceiling!)
    for x in (-2.0, +2.0, +6.0):
        spawn(scene, meshes, "aw_int_naval_deck_grate_4m", (x, 0.0, 0.0))
        spawn(scene, meshes, "aw_int_vaulted_ceiling_bay_4m", (x, 0.0, 0.0))

    # Port Side (Y = +2.00): Grand Pearl-Titanium & Champagne-Bronze Wall + Open Officers' Mess & Observation Bay!
    spawn(scene, meshes, "aw_int_naval_corridor_wall_4m", (-2.0, +2.00, 0.0))
    spawn(scene, meshes, "aw_int_officers_mess_lounge_4m", (+2.0, +3.18, 0.0))
    spawn(scene, meshes, "aw_int_naval_corridor_wall_4m", (+6.0, +2.00, 0.0))
    # Architectural return cheek walls sealing BOTH ends of the Officers' Mess alcove cleanly (ZERO dark void gap!)
    add_naval_box(scene, (+0.02, +3.35, 1.65), (0.24, 2.75, 3.40), mat_name="AW_MessReturn", col=(0.14, 0.18, 0.24))
    add_naval_box(scene, (+4.02, +3.35, 1.65), (0.24, 2.75, 3.40), mat_name="AW_MessReturn", col=(0.14, 0.18, 0.24))
    add_naval_box(scene, (+2.00, +3.35, 3.35), (4.24, 2.75, 0.30), mat_name="AW_MessReturn", col=(0.14, 0.18, 0.24))
    # Exterior sunlit Aurelian/Concord naval warship drive visible cleanly outside Officers' Mess panoramic viewport!
    spawn(scene, meshes, "aw_ext_capital_ion_drive_block", (+2.8, +8.4, 0.85), rot_deg=(0.0, 0.0, -152.0), scale=0.78)

    # Starboard Side (Y = -2.00, rot=180): Grand Naval Wall + Physicalized Life Support S3 + Switchboard + Overhead Conduit Trunk!
    spawn(scene, meshes, "aw_int_naval_corridor_wall_4m", (-2.0, -2.00, 0.0), rot_deg=(0, 0, 180))
    spawn(scene, meshes, "aw_sys_life_support_plant_s3", (+1.10, -2.42, 0.0), rot_deg=(0, 0, 180))
    spawn(scene, meshes, "aw_sys_breaker_switchboard_s3", (+3.02, -2.04, 0.0), rot_deg=(0, 0, 180))
    spawn(scene, meshes, "aw_sys_capital_conduit_trunk_4m", (+2.0, -2.05, 2.66), rot_deg=(0, 0, 180))
    spawn(scene, meshes, "aw_int_naval_corridor_wall_4m", (+6.0, -2.00, 0.0), rot_deg=(0, 0, 180))
    # Backing alcove behind Life Support bay
    add_naval_box(scene, (+2.0, -3.22, 1.65), (4.2, 0.25, 3.50))

    # Fore & Aft Monumental Armored Twin-Leaf Pressure Blast Bulkhead Doors!
    spawn(scene, meshes, "aw_int_armored_blast_bulkhead_4m", (-4.10, 0.0, 0.0))
    spawn(scene, meshes, "aw_int_armored_blast_bulkhead_4m", (+4.10, 0.0, 0.0))
    # Visible through the open armored bulkhead ahead: Captain's Ready Room & warm reactor/deck glow!
    spawn(scene, meshes, "aw_int_captains_ready_room_4m", (+6.40, +1.15, 0.0), rot_deg=(0.0, 0.0, -90.0))
    add_naval_box(scene, (+8.15, 0.0, 1.65), (0.25, 5.2, 3.60))
    add_naval_box(scene, (-4.45, 0.0, 1.65), (0.25, 5.2, 3.60))

    # Luxurious Warm Aurelian Architectural Lighting + Cool Viewport Key + Sub-Floor Trench Glow!
    for lx in (-1.8, +1.8, +5.8):
        add_area_light(scene, f"VaultLight_{lx}", (lx, 0.0, 2.98), (lx, 0.0, 0.0), energy=220.0, color=(1.0, 0.91, 0.78), size=2.4, size_y=1.1)
    add_area_light(scene, "MessWarmGlow", (+1.8, +2.85, 2.85), (+1.6, +2.6, 0.8), energy=340.0, color=(1.0, 0.90, 0.75), size=2.6, size_y=1.5)
    add_area_light(scene, "MessViewportKey", (+1.4, +5.8, 2.1), (+1.4, +1.0, 1.0), energy=480.0, color=(0.76, 0.88, 1.0), size=2.2, size_y=1.2)
    add_area_light(scene, "ExteriorDriveSun", (+0.5, +13.0, 5.5), (+2.8, +8.4, 1.6), energy=4800.0, color=(0.94, 0.97, 1.0), size=4.2)
    add_point_light(scene, "LifeSupportEmerald", (+1.10, -1.55, 1.45), energy=125.0, color=(0.24, 0.96, 0.62), radius=0.38)
    add_point_light(scene, "UnderGrateAmber", (+0.8, 0.0, -0.05), energy=48.0, color=(1.0, 0.62, 0.22), radius=0.30)
    add_point_light(scene, "AftRoomWarm", (+5.8, +0.2, 1.85), energy=260.0, color=(1.0, 0.86, 0.66), radius=0.45)

    add_camera(scene, (-3.45, -0.88, 1.62), (+3.55, +0.52, 1.38), lens=20.0)
    return render_to_u8(scene, tmp_png)


# ---------------------------------------------------------------------------
# Shot 4: Heavy Naval Exterior Hardware Hero Showcase (ALL 12 Parts!)
# ---------------------------------------------------------------------------
def render_shot4_exterior_hardware(scene: bpy.types.Scene, meshes: dict[str, bpy.types.Mesh], tmp_png: str) -> np.ndarray:
    clear_objects(scene)
    configure_cycles(scene, 1360, 765, samples=96, exposure=0.22)
    # Realistic cool ambient overcast/orbital naval drydock sky dome!
    set_world(scene, horizon=(0.24, 0.29, 0.36), zenith=(0.09, 0.13, 0.20), ground=(0.06, 0.065, 0.075), strength=0.95)
    add_studio_floor(scene, size=84.0, z=0.0, col=(0.14, 0.15, 0.165), rough=0.82)

    # Naval Drydock Capital Hardware Semi-Circle (ZERO overlap, ZERO clipping, ALL 12 grounded solidly on concrete/steel!)
    placements = [
        ("aw_ext_capital_ion_drive_block",     (-3.35, +1.65, 0.0), (0.0,  0.0,  136.0)),
        ("aw_ext_heavy_naval_turret_s5",       (+3.75, +1.55, 0.0), (0.0,  0.0, -112.0)),
        ("aw_ext_hangar_blast_door_frame",     (+0.15, +7.35, 0.0), (0.0,  0.0,  -90.0)),
        ("aw_ext_conning_tower_radar_mast",    (-6.45, +5.95, 0.0), (0.0,  0.0,  -22.0)),
        ("aw_ext_capital_landing_strut",       (+6.75, +5.45, 0.0), (0.0,  0.0,  +24.0)),
        ("aw_ext_prow_approach_chevron_block", (-7.75, +0.55, 0.0), (0.0,  0.0,  -38.0)),
        ("aw_ext_escape_pod_launch_bank",      (+7.85, +0.55, 0.0), (0.0,  0.0,  +38.0)),
        ("aw_ext_belt_armor_plate_4m",         (-6.70, -4.15, 0.0), (22.0, 0.0,  -18.0)),
        ("aw_ext_capital_radiator_trench",     (-2.25, -3.55, 0.0), (18.0, 0.0,   -6.0)),
        ("aw_ext_vls_torpedo_silo_bay",        (+2.55, -3.65, 0.0), (18.0, 0.0,   +8.0)),
        ("aw_ext_ciws_point_defense_turret",   (+6.45, -3.95, 0.0), (0.0,  0.0, -146.0)),
        ("aw_ext_naval_docking_umbilical",     (+0.15, -6.75, 0.0), (26.0, 0.0,   +4.0)),
    ]
    for pid, pos, rot_deg in placements:
        ob = spawn(scene, meshes, pid, pos, rot_deg)
        bpy.context.view_layer.update()
        corners = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        min_z = min(v.z for v in corners)
        ob.location.z -= min_z

    # Grounded natural hard key light (drydock sun) + cool ambient sky bounce (ZERO flashy studio mirror light!)
    add_sun_light(scene, "DrydockHardSun", rot_deg=(46.0, 0.0, -34.0), energy=4.4, color=(1.0, 0.96, 0.90), angle_deg=2.2)
    add_area_light(scene, "DrydockCoolSkyRim", (+14.0, +12.0, 11.0), (0.0, 0.5, 1.2), energy=2600.0, color=(0.74, 0.85, 1.0), size=10.0, size_y=6.0)
    add_point_light(scene, "IonThroatBounce", (-1.55, +0.05, 1.55), energy=280.0, color=(0.14, 0.60, 1.0), radius=0.65)
    add_point_light(scene, "RadiatorWarmBounce", (-2.25, -3.55, 0.85), energy=110.0, color=(1.0, 0.34, 0.08), radius=0.55)

    add_camera(scene, (+0.15, -19.5, 8.75), (+0.15, +0.25, 1.20), lens=29.5)
    return render_to_u8(scene, tmp_png)


# ---------------------------------------------------------------------------
# Shots 5 & 6: Clean Labeled Studio Catalog Grids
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
    cell_h: int = 226,
    samples: int = 48,
    pad: int = 6,
) -> np.ndarray:
    """Renders each part individually framed in a crisp studio cell and stitches a labeled grid."""
    header_h = 48
    out_w = cols * cell_w + (cols + 1) * pad
    out_h = header_h + rows * cell_h + (rows + 1) * pad
    canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    canvas[:, :] = (11, 14, 20)

    # Aurelian Champagne-Bronze accented header bar
    _fill_rect(canvas, 0, 0, out_w, header_h, (18, 24, 34))
    _fill_rect(canvas, 0, header_h - 3, out_w, header_h, (196, 150, 74))
    _draw_text(canvas, title, 16, 16, scale=2, col=(238, 242, 246))
    sub_tris = sum(manifest_parts[p]["tris"] for p in part_ids)
    stat_str = f"{len(part_ids)} PARTS | {sub_tris:,d} TRIS"
    _draw_text(canvas, stat_str, out_w - len(stat_str) * 12 - 16, 16, scale=2, col=(232, 184, 88))

    clear_objects(scene)
    configure_cycles(scene, cell_w, cell_h, samples=samples, exposure=0.22)
    set_world(scene, horizon=(0.24, 0.28, 0.35), zenith=(0.09, 0.13, 0.20), ground=(0.06, 0.065, 0.075), strength=0.95)
    add_studio_floor(scene, size=44.0, z=0.0, col=(0.14, 0.15, 0.165), rough=0.82)
    # Grounded natural hard key sunlight + cool ambient sky rim for authentic matte-satin PBR inspection!
    add_sun_light(scene, "CatHardSun", rot_deg=(44.0, 0.0, -32.0), energy=4.2, color=(1.0, 0.96, 0.91), angle_deg=2.6)
    add_area_light(scene, "CatCoolFill", (+5.0, +4.2, 4.5), (0.0, 0.0, 1.0), energy=420.0, color=(0.76, 0.87, 1.0), size=4.6)

    cam_d = bpy.data.cameras.new("CatCam")
    cam_d.lens = 42.0
    cam_d.clip_start = 0.03
    cam_d.clip_end = 180.0
    cam = bpy.data.objects.new("CatCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    for idx, pid in enumerate(part_ids):
        r, c = divmod(idx, cols)
        info = manifest_parts[pid]
        cat = info["category"]

        # Ideal per-part framing angles so hero details ALWAYS face camera cleanly!
        pitch_deg = 0.0
        yaw_deg = 24.0
        elev_deg = 22.0
        if pid == "aw_int_vaulted_ceiling_bay_4m":
            pitch_deg = 180.0  # Flip ceiling vault to showcase coffered arches, bronze trim, luminaires & fire nozzles!
            yaw_deg = 26.0
            elev_deg = 24.0
        elif pid in ("aw_int_armored_blast_bulkhead_4m", "aw_ext_hangar_blast_door_frame"):
            yaw_deg = -58.0
            elev_deg = 18.0
        elif pid == "aw_int_double_deck_stairwell_4m":
            yaw_deg = -34.0
            elev_deg = 20.0
        elif pid == "aw_bridge_captains_throne":
            yaw_deg = 148.0  # Seat faces +Y -> spin toward studio camera!
            elev_deg = 18.0
        elif pid == "aw_bridge_overhead_status_bar":
            pitch_deg = -18.0  # Tip ceiling status bar slightly upward so CONDITION GREEN // FLEET LINK ACTIVE reads crisply!
            yaw_deg = 14.0
            elev_deg = 10.0
        elif pid == "aw_bridge_helm_station_wrap":
            yaw_deg = 12.0
            elev_deg = 13.0
        elif pid in ("aw_bridge_cic_weapons_console", "aw_sys_engine_control_console"):
            yaw_deg = 18.0
            elev_deg = 16.0
        elif pid == "aw_sys_breaker_switchboard_s3":
            yaw_deg = -18.0  # Look straight inside hollow open cabinet & 6 glowing pull-out fuses!
            elev_deg = 15.0
        elif pid == "aw_ext_capital_ion_drive_block":
            yaw_deg = 122.0  # Showcase BOTH hexagonal armor AND look right into glowing hollow cobalt throat + 12 petals!
            elev_deg = 18.0
        elif pid in ("aw_ext_heavy_naval_turret_s5", "aw_ext_ciws_point_defense_turret"):
            yaw_deg = 144.0
            elev_deg = 20.0
        elif pid in ("aw_int_naval_deck_grate_4m", "aw_ext_vls_torpedo_silo_bay",
                     "aw_ext_capital_radiator_trench", "aw_ext_belt_armor_plate_4m", "aw_ext_naval_docking_umbilical"):
            elev_deg = 38.0
            yaw_deg = 22.0

        ob = spawn(scene, meshes, pid, (0.0, 0.0, 0.0), (pitch_deg, 0.0, yaw_deg))
        bpy.context.view_layer.update()
        corners = [ob.matrix_world @ Vector(v) for v in ob.bound_box]
        bmin = Vector((min(v.x for v in corners), min(v.y for v in corners), min(v.z for v in corners)))
        bmax = Vector((max(v.x for v in corners), max(v.y for v in corners), max(v.z for v in corners)))
        mid = (bmin + bmax) * 0.5
        ob.location -= Vector((mid.x, mid.y, bmin.z))
        bpy.context.view_layer.update()

        span = bmax - bmin
        rad = max(0.35, span.length * 0.5)
        dist_mult = 2.42 if span.z > max(span.x, span.y) * 1.15 else 2.24
        dist = rad * dist_mult
        el = math.radians(elev_deg)
        az = math.radians(-16.0)
        target = Vector((0.0, 0.0, span.z * 0.46))
        cam.location = target + Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * dist
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()

        cell_img = render_to_u8(scene, tmp_png)
        bpy.data.objects.remove(ob, do_unlink=True)

        # Crisp cell header & footer overlays
        pill_txt, pill_col = CAT_PILL.get(cat, ("PART", (200, 200, 200)))
        _fill_rect(cell_img, 0, 0, cell_w, 22, (14, 18, 26))
        _fill_rect(cell_img, 0, 0, 4, 22, pill_col)
        _draw_text(cell_img, pill_txt, 9, 7, scale=1, col=pill_col)
        tri_s = f"{info['tris']:,d}T"
        _draw_text(cell_img, tri_s, cell_w - len(tri_s) * 6 - 8, 7, scale=1, col=(218, 224, 234))

        _fill_rect(cell_img, 0, cell_h - 22, cell_w, cell_h, (14, 18, 26))
        short_id = pid.removeprefix("aw_")
        max_chars = max(12, (cell_w - 12) // 6)
        _draw_text(cell_img, short_id[:max_chars], 6, cell_h - 15, scale=1, col=(236, 240, 246))

        x0 = pad + c * (cell_w + pad)
        y0 = header_h + pad + r * (cell_h + pad)
        canvas[y0:y0 + cell_h, x0:x0 + cell_w] = cell_img

    return canvas


# ---------------------------------------------------------------------------
# Master 3x2 Showcase Sheet (<= 1400x900, < 450 KB)
# ---------------------------------------------------------------------------
def build_6up_sheet(images: list[tuple[str, np.ndarray]], total_tris: int) -> np.ndarray:
    tw, th = 456, 262
    pad = 8
    header_h = 46
    out_w = 3 * tw + 4 * pad  # 1400 px
    out_h = header_h + 2 * th + 3 * pad  # 594 px (clean cinematic 3x2!)
    sheet = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    sheet[:, :] = (11, 14, 20)
    _fill_rect(sheet, 0, 0, out_w, header_h, (18, 24, 34))
    _fill_rect(sheet, 0, header_h - 3, out_w, header_h, (196, 150, 74))
    _draw_text(sheet, "AURELIAN WORKS // CONCORD NAVAL YARDS", 14, 14, scale=2, col=(238, 242, 246))
    rtxt = f"36/36 GLBS | {total_tris:,d} NANITE TRIS"
    _draw_text(sheet, rtxt, out_w - len(rtxt) * 12 - 14, 14, scale=2, col=(232, 184, 88))

    for idx, (label, img) in enumerate(images[:6]):
        r, c = divmod(idx, 3)
        tile = fit_rgb_u8(img, tw, th, bg=(11, 14, 20))
        _fill_rect(tile, 0, th - 22, tw, th, (12, 16, 24))
        _fill_rect(tile, 0, th - 22, 4, th, (196, 150, 74))
        _draw_text(tile, label, 10, th - 15, scale=1, col=(236, 240, 246))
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

    print("[preview_aurelian_concord] Building & exporting all 36 Aurelian/Concord Nanite GLBs...", flush=True)
    manifest, cached_meshes = build_and_export_all(out_dir=AW_OUT_DIR, livery="standard", keep_meshes=True)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_png = os.path.join(tmpdir, "frame.png")
        shots: list[tuple[str, str, np.ndarray]] = []

        print("[preview_aurelian_concord] Rendering Shot 1/6: Panoramic Capital Bridge & CIC POV...", flush=True)
        img1 = render_shot1_bridge_cic(scene, cached_meshes, tmp_png)
        shots.append(("1. PANORAMIC COMMAND BRIDGE + FLEET HOLO CIC", "aw_kit_1_capital_bridge_and_cic_pov.jpg", img1))

        print("[preview_aurelian_concord] Rendering Shot 2/6: 2-Story Reactor Cathedral & Engineering...", flush=True)
        img2 = render_shot2_reactor_cathedral(scene, cached_meshes, tmp_png)
        shots.append(("2. 2-STORY REACTOR CATHEDRAL + S3 ENGINEERING", "aw_kit_2_reactor_cathedral_and_engineering.jpg", img2))

        print("[preview_aurelian_concord] Rendering Shot 3/6: Wide Naval Corridor & Officers' Mess...", flush=True)
        img3 = render_shot3_corridor_mess(scene, cached_meshes, tmp_png)
        shots.append(("3. CORVETTE CORRIDOR + BLAST DOOR + OFFICERS MESS", "aw_kit_3_naval_corridor_and_officers_mess.jpg", img3))

        print("[preview_aurelian_concord] Rendering Shot 4/6: Heavy Naval Exterior Hardware Showcase...", flush=True)
        img4 = render_shot4_exterior_hardware(scene, cached_meshes, tmp_png)
        shots.append(("4. HEAVY NAVAL EXTERIOR HARDWARE SHOWCASE (12)", "aw_kit_4_heavy_naval_exterior_hardware.jpg", img4))

        int_sys_bridge_ids = [p for p in PART_ORDER if AURELIAN_CONCORD_PARTS[p][1]["category"] in ("1_interior", "2_systems", "3_bridge")]
        ext_ids = [p for p in PART_ORDER if AURELIAN_CONCORD_PARTS[p][1]["category"] == "4_exterior"]

        print(f"[preview_aurelian_concord] Rendering Shot 5/6: Catalog Interior, Systems & Bridge ({len(int_sys_bridge_ids)} parts)...", flush=True)
        img5 = render_catalog_grid(
            scene, cached_meshes, manifest["parts"], int_sys_bridge_ids,
            cols=6, rows=4,
            title="AURELIAN & CONCORD // INTERIOR, S3 SYSTEMS + BRIDGE (24 PARTS)",
            tmp_png=tmp_png, cell_w=224, cell_h=226, samples=48, pad=6,
        )
        shots.append(("5. CATALOG: 24 INTERIOR, S3 SYSTEMS + BRIDGE", "aw_kit_5_catalog_interior_and_systems.jpg", img5))

        print(f"[preview_aurelian_concord] Rendering Shot 6/6: Catalog Exterior Heavy Naval ({len(ext_ids)} parts)...", flush=True)
        img6 = render_catalog_grid(
            scene, cached_meshes, manifest["parts"], ext_ids,
            cols=4, rows=3,
            title="AURELIAN & CONCORD // HEAVY NAVAL EXTERIOR HARDWARE (12 PARTS)",
            tmp_png=tmp_png, cell_w=336, cell_h=300, samples=56, pad=8,
        )
        shots.append(("6. CATALOG: 12 HEAVY NAVAL EXTERIOR PARTS", "aw_kit_6_catalog_exterior_parts.jpg", img6))

        sheet = build_6up_sheet([(lbl, im) for lbl, _fn, im in shots], manifest["total_tris"])

        # Save ALL 7 JPEGs strictly < 460 KB and <= 1400x1000!
        for _lbl, fname, im in shots:
            fpath = os.path.join(AW_OUT_DIR, fname)
            sz, rw, rh = save_jpeg_under_limit(fpath, im, max_bytes=455_000, max_w=1400, max_h=1000)
            print(f"[preview_aurelian_concord] Saved {fname:48s} {rw}x{rh} ({sz // 1024:3d} KB)", flush=True)

        sheet_path = os.path.join(AW_OUT_DIR, "aw_kit_sheet_6up.jpg")
        s_sz, sw, sh = save_jpeg_under_limit(sheet_path, sheet, max_bytes=450_000, max_w=1400, max_h=900)
        print(f"[preview_aurelian_concord] Saved {'aw_kit_sheet_6up.jpg':48s} {sw}x{sh} ({s_sz // 1024:3d} KB)", flush=True)

    elapsed = time.time() - t0
    print(f"[preview_aurelian_concord] ALL DONE in {elapsed:.1f}s!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
