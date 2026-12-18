"""Builds, exports, and renders the AAA Industrial Mega-Refinery & Starport Cargo Hub Kit (`refinery_v2`).

Usage (ALWAYS run on AWS 96-core worker via Tools/cloud_blender.py — NEVER local Mac Blender!):
    python3 Tools/cloud_blender.py blender Tools/blender/loc_kit/preview_refinery_v2.py \
      --sync-in SourceAssets/pbr_library/decals \
      --sync-in SourceAssets/generated/ship_v4/ship.glb \
      --sync-out SourceAssets/generated/loc_kit/refinery_v2

Outputs into SourceAssets/generated/loc_kit/refinery_v2/:
  - 24 visual GLBs (<name>.glb) + 24 collision GLBs (<name>_c.glb)
  - refinery_v2_components.json (sockets, bounds, tri counts, materials)
  - refinery_v2_scenes_manifest.json (scene stats)
  - 6 dramatic 1600x900 Cycles renders (samples=64, adaptive sampling + OpenImageDenoise):
      1. rf2_1_component_catalogue.jpg
      2. rf2_2_cinder_megarefinery_wide.jpg
      3. rf2_3_cargo_apron_gantry_eyelevel.jpg
      4. rf2_4_navigable_smelter_cargo_hall.jpg
      5. rf2_5_refinery_control_deck_interior.jpg
      6. rf2_6_biome_variants_compare.jpg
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
from loc_kit import refinery_v2_components as rf2  # noqa: E402
from loc_kit import refinery_v2_composer as comp  # noqa: E402

OUT_DIR = rf2.RF2_OUT_DIR

CAT_COLORS: dict[str, tuple[int, int, int]] = {
    "1_refinery_towers":     (248, 138,  48),
    "2_cargo_starport":      ( 64, 206, 246),
    "3_navigable_interiors": (118, 232, 146),
}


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
    img = bpy.data.images.new("_tmp_rf2_jpg", width=w, height=h, alpha=False)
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


# ==============================================================================================
# 1. Scene, Camera & Fast Homogeneous Atmospheric Fog/Smog Helpers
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
) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.02
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 93
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 24.0) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("Rf2Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.15
    cam_data.clip_end = 4000.0
    cam_obj = bpy.data.objects.new("Rf2Cam", cam_data)
    cam_obj.location = Vector(eye)
    cam_obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


def add_light(
    collection: bpy.types.Collection,
    name: str,
    ltype: str,
    loc,
    energy: float,
    color=(1.0, 1.0, 1.0),
    rot_deg=(0, 0, 0),
    size: float = 1.0,
    size_y: float | None = None,
    spot_deg: float = 78.0,
    spot_blend: float = 0.45,
    angle_deg: float = 1.5,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type=ltype)
    ldata.energy = energy
    ldata.color = color
    if ltype == "AREA":
        if size_y is not None:
            ldata.shape = "RECTANGLE"
            ldata.size = size
            ldata.size_y = size_y
        else:
            ldata.size = size
    elif ltype == "POINT":
        ldata.shadow_soft_size = size
    elif ltype == "SPOT":
        ldata.shadow_soft_size = size
        ldata.spot_size = math.radians(spot_deg)
        ldata.spot_blend = spot_blend
    elif ltype == "SUN":
        ldata.angle = math.radians(angle_deg)
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = Vector(loc)
    lobj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    collection.objects.link(lobj)
    return lobj


def aim_light(obj: bpy.types.Object, target) -> None:
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def set_atmospheric_world(
    scene: bpy.types.Scene,
    horizon_col: tuple[float, float, float],
    zenith_col: tuple[float, float, float],
    ground_col: tuple[float, float, float],
    strength: float = 0.72,
    mist_density: float = 0.0,
    mist_color: tuple[float, float, float] = (0.85, 0.56, 0.34),
    mist_box_size: tuple[float, float, float] = (900.0, 900.0, 340.0),
    mist_center: tuple[float, float, float] = (0.0, 40.0, 110.0),
    mist_anisotropy: float = 0.65,
) -> None:
    world = bpy.data.worlds.new("Rf2World")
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
    ramp.color_ramp.elements[0].color = (*ground_col, 1.0)
    e1 = ramp.color_ramp.elements.new(0.45)
    e1.color = (*horizon_col, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (*zenith_col, 1.0)

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = -0.25
    map_r.inputs["From Max"].default_value = 0.68
    map_r.inputs["To Min"].default_value = 0.0
    map_r.inputs["To Max"].default_value = 1.0

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Fast analytical homogeneous volumetric industrial smog/mist layer!
    if mist_density > 1e-7:
        scene.cycles.volume_step_rate = 6.0
        scene.cycles.volume_max_steps = 16
        mat = bpy.data.materials.new("RF2_AtmoSmog")
        mat.use_nodes = True
        mnt = mat.node_tree
        mnt.nodes.clear()
        mout = mnt.nodes.new("ShaderNodeOutputMaterial")
        vol = mnt.nodes.new("ShaderNodeVolumeScatter")
        vol.inputs["Color"].default_value = (*mist_color, 1.0)
        vol.inputs["Density"].default_value = float(mist_density)
        vol.inputs["Anisotropy"].default_value = float(mist_anisotropy)
        mnt.links.new(vol.outputs["Volume"], mout.inputs["Volume"])

        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        mesh = bpy.data.meshes.new("RF2_AtmoSmogBox")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mat)
        vobj = bpy.data.objects.new("RF2_AtmoSmogBox", mesh)
        vobj.location = Vector(mist_center)
        vobj.scale = Vector(mist_box_size)
        scene.collection.objects.link(vobj)


# ==============================================================================================
# 2. Moody Cinematic Industrial Lighting Rigs (Cinder, Hale, Kharis & Interiors)
# ==============================================================================================

def setup_cinder_lighting(scene: bpy.types.Scene, col: bpy.types.Collection, mist_density: float = 0.00046) -> None:
    """Fiery volcanic twilight smog + dramatic low amber rim sun + cool cyan apron floodlights + blazing smelter pools!"""
    set_atmospheric_world(
        scene,
        horizon_col=(0.94, 0.36, 0.10),
        zenith_col=(0.025, 0.042, 0.095),
        ground_col=(0.14, 0.06, 0.03),
        strength=0.56,
        mist_density=mist_density,
        mist_color=(0.86, 0.44, 0.22),
        mist_box_size=(2600.0, 2600.0, 1400.0),
        mist_center=(0.0, 40.0, 320.0),
        mist_anisotropy=0.68,
    )
    # Dramatic low fiery dusk rim sun raking the cracking towers, cranes & Wyverns
    sun = add_light(col, "CinderDuskSun", "SUN", (-240, -110, 110), energy=4.6, color=(1.0, 0.62, 0.28), angle_deg=1.8)
    aim_light(sun, (20.0, 60.0, 35.0))
    # Cool moody twilight sky counter-fill so dark gunmetal trusses & containers keep razor-sharp specular relief
    fill = add_light(col, "CinderSkyFill", "SUN", (220, -140, 145), energy=0.95, color=(0.48, 0.72, 1.0), angle_deg=8.0)
    aim_light(fill, (-20.0, 40.0, 20.0))

    # Practical starport apron floodlight pools (crisp cool-white/cyan) illuminating PAD 01, PAD 02 & gantry canyons!
    for idx, (lx, ly, tx, ty, col_rgb) in enumerate((
        (-52.0, -74.0, -28.0, -56.0, (0.76, 0.92, 1.00)),
        ( 26.0, -76.0,  10.0, -40.0, (0.82, 0.94, 1.00)),
        ( 70.0, -74.0,  48.0, -56.0, (0.76, 0.92, 1.00)),
        (-12.0,  26.0,  10.0, -14.0, (1.00, 0.78, 0.46)),
        ( 54.0,  26.0,  18.0,   8.0, (0.78, 0.92, 1.00)),
    )):
        sp = add_light(col, f"ApronFlood_{idx}", "SPOT", (lx, ly, 24.5), energy=260000.0,
                       color=col_rgb, size=1.8, spot_deg=92.0, spot_blend=0.52)
        aim_light(sp, (tx, ty, 2.0))

    # Blazing molten orange-amber furnace & flare crown glow pools lighting up the smog around the cracking towers!
    for idx, (fx, fy, fz, en) in enumerate((
        (-10.0,  86.0, 22.0, 340000.0),
        (-10.0,  94.0, 96.0, 280000.0),
        ( 34.0,  82.0, 24.0, 280000.0),
        ( 34.0,  88.0, 82.0, 240000.0),
        (-50.0, 102.0, 74.0, 220000.0),
        ( 16.0, 118.0, 98.0, 300000.0),
        (-24.0,  48.0, 12.0, 190000.0),
        ( 22.0,  48.0, 12.0, 190000.0),
    )):
        add_light(col, f"SmelterGlow_{idx}", "POINT", (fx, fy, fz), energy=en, color=(1.0, 0.40, 0.08), size=5.5)


def setup_hale_lighting(scene: bpy.types.Scene, col: bpy.types.Collection) -> None:
    """Cold stormy arctic twilight + piercing cyan floodlights + icy glacial snow-mist (Render 6 Left)."""
    set_atmospheric_world(
        scene,
        horizon_col=(0.46, 0.66, 0.86),
        zenith_col=(0.018, 0.055, 0.145),
        ground_col=(0.14, 0.22, 0.34),
        strength=0.68,
        mist_density=0.00048,
        mist_color=(0.64, 0.84, 1.00),
        mist_box_size=(2600.0, 2600.0, 1400.0),
        mist_center=(0.0, 40.0, 320.0),
        mist_anisotropy=0.64,
    )
    sun = add_light(col, "HaleArcticSun", "SUN", (-220, -140, 130), energy=4.4, color=(0.82, 0.92, 1.0), angle_deg=2.2)
    aim_light(sun, (20.0, 60.0, 35.0))
    fill = add_light(col, "HaleIceFill", "SUN", (220, -120, 160), energy=1.1, color=(0.44, 0.72, 1.0), angle_deg=9.0)
    aim_light(fill, (-20.0, 40.0, 20.0))

    # Piercing cyan cryo-floodlights + warm safety-amber accents in snow mist
    for idx, (lx, ly, tx, ty) in enumerate((
        (-52.0, -74.0, -28.0, -56.0),
        ( 26.0, -76.0,  10.0, -40.0),
        ( 70.0, -74.0,  48.0, -56.0),
    )):
        sp = add_light(col, f"HaleFlood_{idx}", "SPOT", (lx, ly, 24.5), energy=290000.0,
                       color=(0.18, 0.90, 1.00), size=1.8, spot_deg=92.0, spot_blend=0.50)
        aim_light(sp, (tx, ty, 2.0))
    for idx, (fx, fy, fz, col_rgb) in enumerate((
        (-10.0,  86.0, 34.0, (0.14, 0.88, 1.00)),
        ( 34.0,  84.0, 56.0, (0.14, 0.88, 1.00)),
        (-86.0,  34.0, 24.0, (0.20, 0.92, 1.00)),
        ( 16.0, 118.0, 96.0, (1.00, 0.62, 0.16)),
    )):
        add_light(col, f"HaleCryoGlow_{idx}", "POINT", (fx, fy, fz), energy=280000.0, color=col_rgb, size=6.0)


def setup_kharis_lighting(scene: bpy.types.Scene, col: bpy.types.Collection) -> None:
    """Dusty golden desert industrial haze + intense low desert sun + warm sodium floods (Render 6 Right)."""
    set_atmospheric_world(
        scene,
        horizon_col=(0.98, 0.64, 0.28),
        zenith_col=(0.08, 0.18, 0.36),
        ground_col=(0.36, 0.22, 0.10),
        strength=0.72,
        mist_density=0.00050,
        mist_color=(0.98, 0.72, 0.40),
        mist_box_size=(2600.0, 2600.0, 1400.0),
        mist_center=(0.0, 40.0, 320.0),
        mist_anisotropy=0.72,
    )
    sun = add_light(col, "KharisDesertSun", "SUN", (-240, -120, 145), energy=6.2, color=(1.0, 0.78, 0.44), angle_deg=1.5)
    aim_light(sun, (25.0, 65.0, 36.0))
    fill = add_light(col, "KharisSkyFill", "SUN", (220, -100, 160), energy=1.0, color=(0.56, 0.78, 0.96), angle_deg=9.0)
    aim_light(fill, (-20.0, 40.0, 20.0))

    for idx, (fx, fy, fz) in enumerate((
        (-10.0,  86.0, 28.0),
        ( 34.0,  84.0, 52.0),
        ( 16.0, 118.0, 96.0),
    )):
        add_light(col, f"KharisFurnace_{idx}", "POINT", (fx, fy, fz), energy=260000.0, color=(1.0, 0.48, 0.10), size=5.5)


def setup_smelter_hall_lighting(scene: bpy.types.Scene, col: bpy.types.Collection) -> None:
    """Dramatic cathedral-scale interior lighting: blazing molten plasma-smelter core vs. cool cyan vaulted high-bay lamps
    + restrained volumetric steam haze for deep cinema contrast!"""
    set_atmospheric_world(
        scene,
        horizon_col=(0.92, 0.38, 0.10),
        zenith_col=(0.02, 0.035, 0.08),
        ground_col=(0.08, 0.03, 0.015),
        strength=0.45,
        mist_density=0.0014,
        mist_color=(0.86, 0.52, 0.30),
        mist_box_size=(22.0, 40.0, 15.0),
        mist_center=(0.0, 0.0, 6.2),
        mist_anisotropy=0.68,
    )
    # Blazing molten orange core lights right around the hero `rf2_int_smelter_core_unit`!
    add_light(col, "CoreFurnaceMain", "POINT", (-0.6, 2.0, 5.2), energy=26000.0, color=(1.0, 0.36, 0.05), size=1.2)
    add_light(col, "CoreFurnaceRim",  "POINT", (-0.6, 5.4, 6.4), energy=16000.0, color=(1.0, 0.42, 0.08), size=1.4)
    add_light(col, "CoreCyanArc",     "POINT", (-0.6, 2.5, 7.8), energy=5200.0,  color=(0.12, 0.88, 1.0), size=0.8)

    # Overhead industrial vaulted bay area lights (cool cyan center spine + subtle warm sodium flank accents)
    for hy in (-11.0, -3.5, 4.5, 11.5):
        add_light(col, f"BayCyan_{int(hy)}", "AREA", (0.0, hy, 10.1), energy=2200.0,
                  color=(0.38, 0.84, 1.0), size=2.2, size_y=2.8)
        add_light(col, f"BayAmberW_{int(hy)}", "AREA", (-4.8, hy, 9.8), energy=1100.0,
                  color=(1.0, 0.58, 0.18), size=1.6, size_y=2.2)
        add_light(col, f"BayAmberE_{int(hy)}", "AREA", ( 4.8, hy, 9.8), energy=1100.0,
                  color=(1.0, 0.58, 0.18), size=1.6, size_y=2.2)

    # Control Overlook interior glow (illuminates the cantilevered glass room from inside!)
    add_light(col, "OverlookGlow", "AREA", (-3.8, 10.6, 8.2), energy=3200.0, color=(0.16, 0.88, 1.0), size=4.0, size_y=3.0)
    # Dramatic fiery exterior shaft streaming through the parted North freight blast gate!
    gate_sun = add_light(col, "BlastGateShaft", "SPOT", (0.0, 26.0, 7.2), energy=145000.0,
                         color=(1.0, 0.48, 0.12), size=2.0, spot_deg=48.0, spot_blend=0.42)
    aim_light(gate_sun, (0.0, 4.0, 2.0))
    # Restrained cool foreground fill so the pallet loader, forklift & grates read crisply against dark shadow
    add_light(col, "FgCargoFill", "AREA", (2.2, -11.5, 4.0), energy=650.0, color=(0.62, 0.82, 1.0), size=3.8, size_y=2.6)


def setup_control_deck_lighting(scene: bpy.types.Scene, col: bpy.types.Collection) -> None:
    """Atmospheric dual-zone lighting for Render 5: crisp dim-moody control deck interior (so OLED
    `ui_screens_atlas` monitors pop razor-sharp!) + blazing fiery mega-refinery vista outside the glass!"""
    set_atmospheric_world(
        scene,
        horizon_col=(0.96, 0.38, 0.10),
        zenith_col=(0.025, 0.045, 0.10),
        ground_col=(0.14, 0.06, 0.03),
        strength=0.60,
        mist_density=0.00055,
        mist_color=(0.88, 0.46, 0.22),
        mist_box_size=(420.0, 320.0, 180.0),
        mist_center=(0.0, -75.0, 52.0),
        mist_anisotropy=0.68,
    )
    # Exterior fiery rim sun raking the cranes & 105m cracking stacks seen through the canted glass!
    sun = add_light(col, "VistaRimSun", "SUN", (-160, 40, 85), energy=5.2, color=(1.0, 0.62, 0.28), angle_deg=1.6)
    aim_light(sun, (0.0, -68.0, 32.0))
    # Exterior molten furnace & apron floodlights lighting up the smelter core, gantry cranes & stacks!
    add_light(col, "ExtCoreGlow", "POINT", (-5.5, -14.5, 6.2), energy=65000.0, color=(1.0, 0.42, 0.08), size=2.4)
    add_light(col, "ExtCraneFlood", "SPOT", (20.0, -34.0, 24.0), energy=240000.0, color=(0.68, 0.90, 1.0), size=2.0, spot_deg=85.0)
    aim_light(bpy.data.objects["ExtCraneFlood"], (0.0, -24.0, 4.0))
    for idx, (fx, fy, fz) in enumerate(((-12.0, -68.0, 26.0), (16.0, -76.0, 42.0), (-12.0, -74.0, 84.0), (16.0, -82.0, 88.0))):
        add_light(col, f"ExtStackGlow_{idx}", "POINT", (fx, fy, fz), energy=300000.0, color=(1.0, 0.40, 0.08), size=5.5)

    # Tasteful interior control-deck lighting: soft cool-cyan overhead desk wash + subtle warm rim on matte chairs
    # (kept deliberately restrained so the `ui_screens_atlas` OLED screens stay super saturated & crisp!)
    add_light(col, "DeckOverheadL", "AREA", (-2.2, 0.6, 17.6), energy=260.0, color=(0.62, 0.86, 1.0), size=2.4, size_y=1.6)
    add_light(col, "DeckOverheadR", "AREA", ( 2.2, 0.6, 17.6), energy=260.0, color=(0.62, 0.86, 1.0), size=2.4, size_y=1.6)
    add_light(col, "DeckConsoleWarm", "AREA", (0.0, -1.6, 17.4), energy=180.0, color=(1.0, 0.72, 0.36), size=4.6, size_y=1.0)
    add_light(col, "DeckBackFill", "AREA", (0.0, 2.4, 16.4), energy=160.0, color=(0.76, 0.88, 1.0), size=3.8, size_y=1.8)


# ==============================================================================================
# 3. Render 1: 1600x900 Labeled 6x4 Studio Component Catalogue (All 24 Parts!)
# ==============================================================================================

def render_component_catalogue(
    cache: comp.Rf2ComponentCache,
    out_path: str,
    samples: int = 24,
) -> None:
    print("[preview_refinery_v2] Rendering Render 1: 24-Part High-Density Component Catalogue...", flush=True)
    t0 = time.time()
    cols, rows = 6, 4
    sheet_w, sheet_h = 1600, 900
    header_h = 54
    pad = 6
    cell_w = (sheet_w - pad * (cols + 1)) // cols
    cell_h = (sheet_h - header_h - pad * (rows + 1)) // rows
    label_h = 28
    thumb_w = cell_w
    thumb_h = cell_h - label_h

    canvas = np.full((sheet_h, sheet_w, 3), (15, 17, 22), dtype=np.uint8)
    canvas[:header_h, :] = (10, 12, 17)
    canvas[header_h - 2:header_h, :] = (248, 138, 48)
    total_tris = sum(cache.tris.values())
    avg_tris = total_tris // max(1, len(cache.tris))
    rf2.draw_pixel_text(canvas, "REFINERY_V2 KIT - 24 HIGH-DENSITY MEGA-REFINERY, CARGO & INTERIOR COMPONENTS", 14, 10, scale=2, color=(244, 246, 250))
    rf2.draw_pixel_text(canvas, f"TOTAL: {total_tris:,} UNIQUE TRIS ({avg_tris:,} AVG/PART) | 8 TOWERS/TANKS + 8 STARPORT CARGO + 8 NAVIGABLE INTERIORS", 14, 36, scale=1, color=(188, 198, 212))

    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    configure_render(sc, width=thumb_w, height=thumb_h, samples=samples, exposure=0.58)
    set_atmospheric_world(sc, (0.14, 0.16, 0.22), (0.18, 0.22, 0.30), (0.08, 0.09, 0.12), strength=1.18)

    lcol = bpy.data.collections.new("StudioLights")
    sc.collection.children.link(lcol)
    k1 = add_light(lcol, "Key", "AREA", (32, -38, 36), energy=32000.0, color=(1.0, 0.92, 0.84), size=14.0)
    k2 = add_light(lcol, "Fill", "AREA", (-36, -24, 22), energy=15000.0, color=(0.72, 0.88, 1.0), size=16.0)
    k3 = add_light(lcol, "Rim", "AREA", (0, 36, 28), energy=20000.0, color=(1.0, 0.76, 0.48), size=12.0)

    part_names = list(rf2.RF2_COMPONENTS.keys())
    with tempfile.TemporaryDirectory() as tmpdir:
        for idx, pname in enumerate(part_names):
            r = idx // cols
            c = idx % cols
            obj_col = bpy.data.collections.new(f"Cat_{pname}")
            sc.collection.children.link(obj_col)
            obj = cache.place(obj_col, pname, (0.0, 0.0, 0.0), biome="cinder")

            meta = cache.meta[pname]
            bmin = Vector(meta["bounds_min"])
            bmax = Vector(meta["bounds_max"])
            center = (bmin + bmax) * 0.5
            span = (bmax - bmin).length
            dist = max(4.2, span * 1.15)

            if "cargo_pad" in pname or "apron_slab" in pname:
                eye = center + Vector((dist * 0.45, -dist * 0.65, dist * 0.65))
            elif "logistics_console" in pname:
                # Console screens face +Y! Frame from +Y front-3/4 so all crisp UI screens & matte chairs show!
                eye = center + Vector((dist * 0.42, dist * 0.88, dist * 0.34))
            elif "control_overlook" in pname or "hall_wall" in pname or "blast_gate" in pname:
                eye = center + Vector((dist * 0.48, -dist * 0.88, dist * 0.30))
            else:
                eye = center + Vector((dist * 0.54, -dist * 0.82, dist * 0.38))

            set_camera(sc, eye, center, lens=36.0)
            # Scale light distance/energy proportionally for small interior props vs giant 24m cranes
            scale_l = max(0.18, span / 24.0)
            k1.location = center + Vector((32 * scale_l, -38 * scale_l, 36 * scale_l))
            k2.location = center + Vector((-36 * scale_l, -24 * scale_l, 22 * scale_l))
            k3.location = center + Vector((0, 36 * scale_l, 28 * scale_l))
            k1.data.energy = 32000.0 * (scale_l ** 2)
            k2.data.energy = 15000.0 * (scale_l ** 2)
            k3.data.energy = 20000.0 * (scale_l ** 2)
            if "logistics_console" in pname:
                k1.location = center + Vector((24 * scale_l, 34 * scale_l, 26 * scale_l))
            aim_light(k1, center)
            aim_light(k2, center)
            aim_light(k3, center)

            tmp_jpg = os.path.join(tmpdir, f"{idx:02d}_{pname}.jpg")
            sc.render.filepath = tmp_jpg
            bpy.ops.render.render(write_still=True)
            thumb = read_image_u8(tmp_jpg)

            x0 = pad + c * (cell_w + pad)
            y0 = header_h + pad + r * (cell_h + pad)
            canvas[y0:y0 + thumb_h, x0:x0 + thumb_w] = thumb
            cat = meta["category"]
            ccol = CAT_COLORS.get(cat, (180, 190, 200))
            canvas[y0 + thumb_h:y0 + cell_h, x0:x0 + cell_w] = (20, 23, 30)
            canvas[y0 + thumb_h:y0 + thumb_h + 2, x0:x0 + cell_w] = ccol
            short = pname.replace("rf2_", "")
            rf2.draw_pixel_text(canvas, short[:26], x0 + 5, y0 + thumb_h + 5, scale=1, color=(238, 242, 248))
            rf2.draw_pixel_text(canvas, f"{meta['tris']:,} TRIS", x0 + 5, y0 + thumb_h + 16, scale=1, color=ccol)

            sc.collection.children.unlink(obj_col)
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.collections.remove(obj_col)

    save_rgb_jpeg(out_path, canvas, quality=93)
    print(f"[preview_refinery_v2] Saved {out_path} in {time.time() - t0:.1f}s", flush=True)


# ==============================================================================================
# 4. Main Build, Export & 6-Render Pipeline
# ==============================================================================================

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-export", action="store_true")
    parser.add_argument("--only", type=str, default="", help="Comma-separated render IDs (1..6)")
    parser.add_argument("--samples", type=int, default=64)
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(argv)
    only_set = {s.strip() for s in args.only.split(",") if s.strip()} if args.only else {"1", "2", "3", "4", "5", "6"}

    t_all = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)

    # Step 1: Build & Export all 24 visual GLBs + 24 collision GLBs + JSON manifest
    if not args.skip_export:
        print("[preview_refinery_v2] Exporting all 24 high-density refinery_v2 components + colliders...", flush=True)
        rf2.export_all_components(OUT_DIR, biome="cinder")

    # Warm component cache once for all renders
    cache = comp.Rf2ComponentCache(base_biome="cinder")
    for pname in rf2.RF2_COMPONENTS.keys():
        cache.get_mesh(pname)
    total_unique = sum(cache.tris.values())
    print(f"[preview_refinery_v2] Component cache warmed: {len(cache.meshes)} parts, {total_unique:,d} unique tris!", flush=True)

    sc = bpy.context.scene
    scenes_manifest: dict[str, Any] = {
        "kit": "refinery_v2",
        "unique_tris": total_unique,
        "renders": {},
    }

    # Render 1: 6x4 Component Catalogue
    if "1" in only_set:
        p1 = os.path.join(OUT_DIR, "rf2_1_component_catalogue.jpg")
        render_component_catalogue(cache, p1, samples=24)
        scenes_manifest["renders"]["rf2_1_component_catalogue.jpg"] = {
            "parts": len(rf2.RF2_COMPONENTS),
            "total_tris": total_unique,
        }

    # Renders 2 & 3 share the 400m x 300m Cinder Volcanic Mega-Refinery & Intermodal Cargo Spaceport!
    if any(k in only_set for k in ("2", "3")):
        print("[preview_refinery_v2] Composing 400m x 300m Cinder Mega-Refinery & Intermodal Starport...", flush=True)
        clear_scene_keep_cache(sc)
        c_stats = comp.compose_megarefinery_complex(sc, cache, biome="cinder")
        lcol = bpy.data.collections.new("CinderLights")
        sc.collection.children.link(lcol)
        setup_cinder_lighting(sc, lcol, mist_density=0.00044)

        if "2" in only_set:
            t0 = time.time()
            p2 = os.path.join(OUT_DIR, "rf2_2_cinder_megarefinery_wide.jpg")
            configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.14)
            # Sweeping wide vista capturing PAD 01 + Wyverns, 24m straddle cranes, cryo-sphere farm & 112m cracking towers!
            set_camera(sc, eye=(-136.0, -162.0, 60.0), target=(4.0, 32.0, 28.0), lens=24.0)
            sc.render.filepath = p2
            bpy.ops.render.render(write_still=True)
            print(f"[preview_refinery_v2] Saved {p2} in {time.time() - t0:.1f}s", flush=True)
            scenes_manifest["renders"]["rf2_2_cinder_megarefinery_wide.jpg"] = c_stats

        if "3" in only_set:
            t0 = time.time()
            p3 = os.path.join(OUT_DIR, "rf2_3_cargo_apron_gantry_eyelevel.jpg")
            configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.20)
            # Dramatic human-scale eye-level shot on freight apron past Wyvern V4.5 & ISO containers up beneath 24m gantry cranes to 112m towers!
            set_camera(sc, eye=(-22.0, -82.0, 4.2), target=(8.0, 22.0, 26.0), lens=20.0)
            sc.render.filepath = p3
            bpy.ops.render.render(write_still=True)
            print(f"[preview_refinery_v2] Saved {p3} in {time.time() - t0:.1f}s", flush=True)
            scenes_manifest["renders"]["rf2_3_cargo_apron_gantry_eyelevel.jpg"] = c_stats

    # Render 4: Soaring 12m-Tall Navigable Smelter & Cargo Transfer Hall Interior
    if "4" in only_set:
        t0 = time.time()
        print("[preview_refinery_v2] Composing Navigable Cathedral-Scale Smelter & Cargo Hall...", flush=True)
        clear_scene_keep_cache(sc)
        h_stats = comp.compose_navigable_smelter_hall(sc, cache, biome="cinder")
        lcol = bpy.data.collections.new("HallLights")
        sc.collection.children.link(lcol)
        setup_smelter_hall_lighting(sc, lcol)
        p4 = os.path.join(OUT_DIR, "rf2_4_navigable_smelter_cargo_hall.jpg")
        configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.05)
        set_camera(sc, eye=(4.2, -13.6, 2.75), target=(-0.6, 4.8, 4.7), lens=20.0)
        sc.render.filepath = p4
        bpy.ops.render.render(write_still=True)
        print(f"[preview_refinery_v2] Saved {p4} in {time.time() - t0:.1f}s", flush=True)
        scenes_manifest["renders"]["rf2_4_navigable_smelter_cargo_hall.jpg"] = h_stats

    # Render 5: Navigable Refinery & Cargo Logistics Control Deck Interior
    if "5" in only_set:
        t0 = time.time()
        print("[preview_refinery_v2] Composing Navigable Refinery & Cargo Logistics Control Deck...", flush=True)
        clear_scene_keep_cache(sc)
        d_stats = comp.compose_control_deck_vista(sc, cache, biome="cinder")
        lcol = bpy.data.collections.new("DeckLights")
        sc.collection.children.link(lcol)
        setup_control_deck_lighting(sc, lcol)
        p5 = os.path.join(OUT_DIR, "rf2_5_refinery_control_deck_interior.jpg")
        configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.12)
        # Inside the cantilevered control room behind twin separated angled consoles & matte chairs looking straight through crystal-clear canted glass!
        set_camera(sc, eye=(0.0, 2.18, 16.08), target=(0.0, -14.0, 14.35), lens=20.0)
        sc.render.filepath = p5
        bpy.ops.render.render(write_still=True)
        print(f"[preview_refinery_v2] Saved {p5} in {time.time() - t0:.1f}s", flush=True)
        scenes_manifest["renders"]["rf2_5_refinery_control_deck_interior.jpg"] = d_stats

    # Render 6: Side-by-Side Biome Variants Compare (LEFT: Hale Arctic Cryo-Refinery | RIGHT: Kharis Desert Ore-Refinery!)
    if "6" in only_set:
        t0 = time.time()
        print("[preview_refinery_v2] Rendering Render 6: Hale Arctic (L) vs. Kharis Desert (R) Biome Compare...", flush=True)
        half_w, full_h = 798, 900
        with tempfile.TemporaryDirectory() as tmpdir:
            # Left: Hale Arctic Cryo-Refinery & Propellant Depot
            clear_scene_keep_cache(sc)
            hale_stats = comp.compose_megarefinery_complex(sc, cache, biome="hale")
            lcol = bpy.data.collections.new("HaleLights")
            sc.collection.children.link(lcol)
            setup_hale_lighting(sc, lcol)
            configure_render(sc, width=half_w, height=full_h, samples=args.samples, exposure=0.14)
            set_camera(sc, eye=(-106.0, -124.0, 44.0), target=(4.0, 42.0, 32.0), lens=26.0)
            tmp_l = os.path.join(tmpdir, "hale_left.jpg")
            sc.render.filepath = tmp_l
            bpy.ops.render.render(write_still=True)
            img_l = read_image_u8(tmp_l)

            # Right: Kharis Desert Ore-Refinery & Freight Stop
            clear_scene_keep_cache(sc)
            kharis_stats = comp.compose_megarefinery_complex(sc, cache, biome="kharis")
            lcol = bpy.data.collections.new("KharisLights")
            sc.collection.children.link(lcol)
            setup_kharis_lighting(sc, lcol)
            configure_render(sc, width=half_w, height=full_h, samples=args.samples, exposure=0.06)
            set_camera(sc, eye=(106.0, -124.0, 44.0), target=(-4.0, 42.0, 32.0), lens=26.0)
            tmp_r = os.path.join(tmpdir, "kharis_right.jpg")
            sc.render.filepath = tmp_r
            bpy.ops.render.render(write_still=True)
            img_r = read_image_u8(tmp_r)

        canvas = np.full((900, 1600, 3), (18, 22, 28), dtype=np.uint8)
        canvas[:, 0:half_w] = img_l
        canvas[:, half_w + 4:1600] = img_r
        canvas[:, half_w:half_w + 4] = (242, 162, 54)
        # Clean semi-opaque dark top biome banner headers
        canvas[0:42, 0:half_w] = (canvas[0:42, 0:half_w].astype(np.float32) * 0.25 + np.array([10, 18, 30]) * 0.75).astype(np.uint8)
        canvas[0:42, half_w + 4:1600] = (canvas[0:42, half_w + 4:1600].astype(np.float32) * 0.25 + np.array([32, 18, 10]) * 0.75).astype(np.uint8)
        canvas[40:42, 0:half_w] = (64, 212, 248)
        canvas[40:42, half_w + 4:1600] = (248, 152, 56)
        rf2.draw_pixel_text(canvas, "HALE ARCTIC CRYO-REFINERY & PROPELLANT DEPOT", 18, 14, scale=2, color=(216, 244, 255))
        rf2.draw_pixel_text(canvas, "KHARIS DESERT ORE-REFINERY & FREIGHT STOP", half_w + 22, 14, scale=2, color=(255, 232, 200))

        p6 = os.path.join(OUT_DIR, "rf2_6_biome_variants_compare.jpg")
        save_rgb_jpeg(p6, canvas, quality=93)
        print(f"[preview_refinery_v2] Saved {p6} in {time.time() - t0:.1f}s", flush=True)
        scenes_manifest["renders"]["rf2_6_biome_variants_compare.jpg"] = {"hale": hale_stats, "kharis": kharis_stats}

    scenes_manifest["total_elapsed_s"] = round(time.time() - t_all, 2)
    with open(os.path.join(OUT_DIR, "refinery_v2_scenes_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(scenes_manifest, f, indent=2)
    print(f"[preview_refinery_v2] ALL DONE in {time.time() - t_all:.1f}s -> {OUT_DIR}", flush=True)


if __name__ == "__main__":
    main()
