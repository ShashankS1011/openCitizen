"""Builds, exports, and renders the Monumental Sci-Fi Military Citadel & Fleet Airbase Kit (`military_v2`).

Usage (ALWAYS run on AWS 96-core worker via Tools/cloud_blender.py — NEVER local Mac Blender!):
    python3 Tools/cloud_blender.py blender Tools/blender/loc_kit/preview_military_v2.py \\
      --sync-out SourceAssets/generated/loc_kit/military_v2

Outputs into SourceAssets/generated/loc_kit/military_v2/:
  - 30 visual GLBs (<name>.glb) + 30 collision GLBs (<name>_c.glb)
  - citadel_tactical_ui.png (+ citadel_flight_ops_ui.png, citadel_tower_slits.png)
  - military_v2_components.json & military_v2_scenes_manifest.json
  - 6 dramatic 1600x900 Cycles renders (samples=64, adaptive sampling + OpenImageDenoise):
      1. mcit_1_component_catalogue.jpg
      2. mcit_2_sherman_cloud_citadel_hero.jpg
      3. mcit_3_cantilever_deck_scale_shot.jpg
      4. mcit_4_navigable_hangar_interior.jpg
      5. mcit_5_warroom_control_interior.jpg
      6. mcit_6_biome_variants_compare.jpg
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
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit import military_v2_components as mc  # noqa: E402
from loc_kit import military_v2_composer as comp  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import clear_scene  # noqa: E402

OUT_DIR = mc.MCIT_OUT_DIR

CAT_COLORS: dict[str, tuple[int, int, int]] = {
    "1_megastructure": (52, 206, 246),
    "2_weapons_props": (248, 142, 46),
    "3_interiors":     (88, 228, 154),
}


def draw_text(img: np.ndarray, text: str, x0: int, y0: int, scale: int = 1, color=(238, 242, 248)) -> None:
    mc._draw_txt(img, text, x0, y0, scale, color)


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
    img = bpy.data.images.new("_tmp_mcit_jpg", width=w, height=h, alpha=False)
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
# Scene, Camera, Lighting & Moody Volumetric Mist Helpers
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
    cam_data = bpy.data.cameras.new("McitCam")
    cam_data.lens = lens
    cam_data.clip_start = 0.1
    cam_data.clip_end = 4000.0
    cam_obj = bpy.data.objects.new("McitCam", cam_data)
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
    spot_deg: float = 80.0,
    spot_blend: float = 0.45,
    angle_deg: float = 1.6,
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


def set_moody_world(
    scene: bpy.types.Scene,
    horizon_col: tuple[float, float, float],
    zenith_col: tuple[float, float, float],
    ground_col: tuple[float, float, float],
    strength: float = 0.55,
    mist_density: float = 0.0,
    mist_color: tuple[float, float, float] = (0.48, 0.64, 0.82),
    mist_radius: float = 280.0,
    mist_center: tuple[float, float, float] = (0.0, 10.0, 20.0),
    mist_anisotropy: float = 0.64,
) -> None:
    world = bpy.data.worlds.new("McitWorld")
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
    e1 = ramp.color_ramp.elements.new(0.46)
    e1.color = (*horizon_col, 1.0)
    ramp.color_ramp.elements[1].position = 0.84
    ramp.color_ramp.elements[1].color = (*zenith_col, 1.0)

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = -0.30
    map_r.inputs["From Max"].default_value = 0.65
    map_r.inputs["To Min"].default_value = 0.0
    map_r.inputs["To Max"].default_value = 1.0

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Fast analytical homogeneous mist volume box (dramatic depth haze without slowing Cycles!)
    if mist_density > 1e-6:
        scene.cycles.volume_step_rate = 5.0
        scene.cycles.volume_max_steps = 16
        mat = bpy.data.materials.new("MCIT_MistVolume")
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
        bmesh.ops.create_cube(bm, size=mist_radius * 2.0)
        mesh = bpy.data.meshes.new("MCIT_MistBox")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mat)
        vobj = bpy.data.objects.new("MCIT_MistBox", mesh)
        vobj.location = Vector(mist_center)
        scene.collection.objects.link(vobj)


# ---------------------------------------------------------------------------
# Cinematic Lighting Rigs for All 6 Showcases
# ---------------------------------------------------------------------------
def setup_citadel_exterior_lighting(scene: bpy.types.Scene, col: bpy.types.Collection, biome: str) -> None:
    if biome == "vesper":
        # Stormy alpine slate-blue mist & dramatic directional rim-sunlight breaking through clouds!
        set_moody_world(
            scene,
            horizon_col=(0.32, 0.44, 0.58),
            zenith_col=(0.016, 0.036, 0.088),
            ground_col=(0.03, 0.05, 0.09),
            strength=0.48,
            mist_density=0.0010,
            mist_color=(0.48, 0.66, 0.86),
            mist_radius=300.0,
            mist_center=(0.0, 0.0, 25.0),
            mist_anisotropy=0.66,
        )
        # Oblique low-angle rim sunlight catching chamfered gunmetal edges & snow-dusted cliffs
        sun = add_light(col, "VesperRimSun", "SUN", (0, 0, 120), energy=4.4, color=(1.0, 0.84, 0.66), angle_deg=1.8)
        aim_light(sun, (85.0, 52.0, 16.0))
        # Piercing cyan hangar trench floods pouring out over the wet cantilevered flight deck!
        sp_h = add_light(col, "HangarMouthFlood", "SPOT", (0.0, 24.0, 12.0), energy=360000.0, color=(0.16, 0.88, 1.0), size=2.4, spot_deg=96.0, spot_blend=0.50)
        aim_light(sp_h, (0.0, -28.0, 0.0))
        add_light(col, "HangarCoreGlow", "POINT", (0.0, 34.0, 8.5), energy=220000.0, color=(0.18, 0.90, 1.0), size=4.0)
        # Port & Starboard cantilevered deck floodlight pools & warm amber pad accents
        for sx in (-1.0, 1.0):
            sp_w = add_light(col, f"WingFlood_{sx}", "SPOT", (sx * 46.0, -30.0, 22.0), energy=180000.0, color=(0.56, 0.86, 1.0), size=2.0, spot_deg=95.0, spot_blend=0.55)
            aim_light(sp_w, (sx * 58.0, -8.0, 0.0))
            add_light(col, f"TowerWarm_{sx}", "POINT", (sx * 28.0, 26.0, 42.0), energy=75000.0, color=(1.0, 0.66, 0.30), size=3.0)
            add_light(col, f"HoloRedWash_{sx}", "POINT", (sx * 16.0, -68.0, 14.0), energy=42000.0, color=(1.0, 0.16, 0.10), size=3.5)
        add_light(col, "IncomingShipRim", "POINT", (-18.0, -88.0, 34.0), energy=85000.0, color=(0.35, 0.88, 1.0), size=3.0)

    elif biome == "pelagos":
        # Stormy twilight ocean sky + intense electric-cyan floodlights reflecting off dark swells!
        set_moody_world(
            scene,
            horizon_col=(0.18, 0.34, 0.50),
            zenith_col=(0.010, 0.025, 0.072),
            ground_col=(0.012, 0.028, 0.048),
            strength=0.44,
            mist_density=0.0011,
            mist_color=(0.30, 0.54, 0.78),
            mist_radius=300.0,
            mist_center=(0.0, 0.0, 15.0),
            mist_anisotropy=0.68,
        )
        sun = add_light(col, "PelagosStormSun", "SUN", (0, 0, 120), energy=3.8, color=(0.76, 0.90, 1.0), angle_deg=2.2)
        aim_light(sun, (80.0, 48.0, 14.0))
        sp_h = add_light(col, "PelagosHangarFlood", "SPOT", (0.0, 24.0, 12.0), energy=420000.0, color=(0.10, 0.84, 1.0), size=2.4, spot_deg=98.0, spot_blend=0.50)
        aim_light(sp_h, (0.0, -32.0, -6.0))
        # Pier-level marine searchlights sweeping down onto the choppy dark ocean waves & 60m viaduct piers!
        for px, py in ((0.0, -52.0), (-56.0, -28.0), (+56.0, -28.0), (-84.0, -16.0), (+84.0, -16.0)):
            sp_o = add_light(col, f"OceanPierSpot_{px}_{py}", "SPOT", (px, py - 10.0, -4.0), energy=260000.0, color=(0.12, 0.84, 1.0), size=4.5, spot_deg=102.0, spot_blend=0.65)
            aim_light(sp_o, (px, py + 4.0, -38.0))
            add_light(col, f"DeckFlood_{px}_{py}", "POINT", (px, py, 14.0), energy=95000.0, color=(0.45, 0.86, 1.0), size=3.0)
        add_light(col, "PelagosAmberAccent", "POINT", (0.0, -40.0, 16.0), energy=65000.0, color=(1.0, 0.62, 0.16), size=3.0)

    else:
        # Cinder Volcanic Obsidian Dreadnought Base — smoky volcanic dusk & fiery magma underglow!
        set_moody_world(
            scene,
            horizon_col=(0.56, 0.20, 0.08),
            zenith_col=(0.032, 0.016, 0.022),
            ground_col=(0.18, 0.045, 0.012),
            strength=0.54,
            mist_density=0.0011,
            mist_color=(0.76, 0.34, 0.14),
            mist_radius=300.0,
            mist_center=(0.0, 0.0, 18.0),
            mist_anisotropy=0.68,
        )
        sun = add_light(col, "CinderRimSun", "SUN", (0, 0, 120), energy=5.2, color=(1.0, 0.66, 0.34), angle_deg=1.9)
        aim_light(sun, (85.0, 48.0, 14.0))
        sp_h = add_light(col, "CinderHangarFire", "SPOT", (0.0, 24.0, 12.0), energy=440000.0, color=(1.0, 0.46, 0.12), size=2.4, spot_deg=98.0, spot_blend=0.50)
        aim_light(sp_h, (0.0, -32.0, 0.0))
        # Fiery molten magma underglow illuminating the 60m viaduct piers & cantilevered under-deck buttresses from below!
        for px, py in ((0.0, -40.0), (-56.0, -24.0), (+56.0, -24.0), (-32.0, +4.0), (+32.0, +4.0)):
            add_light(col, f"MagmaUnderglow_{px}_{py}", "POINT", (px, py, -36.0), energy=320000.0, color=(1.0, 0.28, 0.04), size=8.0)
            add_light(col, f"DeckEmber_{px}_{py}", "POINT", (px, py, 14.0), energy=115000.0, color=(1.0, 0.58, 0.18), size=3.5)


def setup_scale_shot_lighting(scene: bpy.types.Scene, col: bpy.types.Collection) -> None:
    set_moody_world(
        scene,
        horizon_col=(0.34, 0.46, 0.60),
        zenith_col=(0.018, 0.040, 0.095),
        ground_col=(0.03, 0.05, 0.09),
        strength=0.46,
        mist_density=0.0012,
        mist_color=(0.50, 0.68, 0.88),
        mist_radius=240.0,
        mist_center=(45.0, 35.0, 18.0),
        mist_anisotropy=0.66,
    )
    # Dramatic low rim sunlight slashing across the parked 42m corvette & misty alpine cliffs!
    sun = add_light(col, "ScaleRimSun", "SUN", (0, 0, 100), energy=4.8, color=(1.0, 0.84, 0.64), angle_deg=1.6)
    aim_light(sun, (55.0, -36.0, 12.0))
    # Piercing downward overhead gantry crane floodlights pooling over the 42m Corvette & tiny 1.8m crew!
    sp1 = add_light(col, "GantryFlood_Crew", "SPOT", (5.5, -2.5, 13.8), energy=95000.0, color=(0.64, 0.90, 1.0), size=1.4, spot_deg=78.0, spot_blend=0.52)
    aim_light(sp1, (4.5, -3.5, 0.0))
    sp2 = add_light(col, "GantryFlood_Corvette", "SPOT", (14.5, 10.0, 14.2), energy=165000.0, color=(0.56, 0.88, 1.0), size=2.2, spot_deg=88.0, spot_blend=0.55)
    aim_light(sp2, (24.0, 8.0, 3.5))
    # Warm amber ground-crew task glow near the armored tow tug & marshaling figures
    add_light(col, "CrewAmberFill", "POINT", (2.8, -4.8, 2.4), energy=7500.0, color=(1.0, 0.62, 0.20), size=0.9)
    add_light(col, "CorvetteEngineBounce", "POINT", (36.0, 14.0, 5.2), energy=48000.0, color=(0.16, 0.88, 1.0), size=2.4)
    # Red/cyan approach pylon glow at far cantilevered cliff edge
    add_light(col, "EdgeHoloGlow", "POINT", (56.0, 2.0, 7.5), energy=55000.0, color=(1.0, 0.20, 0.12), size=3.0)
    # Under-deck cool bounce illuminating the cantilevered buttresses across the chasm!
    add_light(col, "ButtressRim", "POINT", (56.0, 42.0, -2.0), energy=90000.0, color=(0.24, 0.76, 1.0), size=4.0)


def setup_hangar_interior_lighting(scene: bpy.types.Scene, col: bpy.types.Collection) -> None:
    set_moody_world(
        scene,
        horizon_col=(0.30, 0.44, 0.60),
        zenith_col=(0.018, 0.042, 0.10),
        ground_col=(0.04, 0.06, 0.10),
        strength=0.45,
        mist_density=0.0018,
        mist_color=(0.46, 0.68, 0.90),
        mist_radius=120.0,
        mist_center=(0.0, 32.0, 8.0),
        mist_anisotropy=0.70,
    )
    # Dramatic misty low sunbeam slashing in through the parted far hangar blast mouth!
    sun = add_light(col, "HangarMouthSun", "SUN", (0, 60, 45), energy=5.2, color=(0.94, 0.88, 0.80), angle_deg=1.8)
    aim_light(sun, (2.0, 12.0, 2.0))
    # Moody high-contrast linear overhead vaulted rib floodlights (skip every other rib for pools of light & shadow!)
    for hy in (2.0, 14.0, 26.0):
        a = add_light(col, f"HangarRibLight_{hy}", "AREA", (0.0, hy, 11.4), energy=14500.0, color=(0.66, 0.88, 1.0), size=5.5, size_y=1.2)
        aim_light(a, (0.0, hy, 0.0))
    # Warm amber tactical task pools highlighting the tow tug, 1.8m crew, armory vaults & catwalk stairs!
    sp_crew = add_light(col, "HangarCrewSpot", "SPOT", (2.0, 5.5, 5.2), energy=8500.0, color=(1.0, 0.66, 0.26), size=0.6, spot_deg=72.0, spot_blend=0.55)
    aim_light(sp_crew, (2.2, 8.2, 0.8))
    add_light(col, "ArmoryAccentL", "POINT", (-5.6, 8.0, 2.6), energy=2200.0, color=(1.0, 0.62, 0.22), size=0.5)
    add_light(col, "CatwalkAccentR", "POINT", (+5.8, 11.0, 5.0), energy=3200.0, color=(0.24, 0.86, 1.0), size=0.7)
    # Piercing cyan portal atmospheric containment wash at the far parted blast gate!
    add_light(col, "PortalCyanBacklight", "POINT", (0.0, 38.0, 6.2), energy=85000.0, color=(0.16, 0.88, 1.0), size=3.5)


def setup_warroom_interior_lighting(scene: bpy.types.Scene, col: bpy.types.Collection) -> None:
    set_moody_world(
        scene,
        horizon_col=(0.24, 0.36, 0.52),
        zenith_col=(0.012, 0.030, 0.078),
        ground_col=(0.02, 0.04, 0.07),
        strength=0.46,
        mist_density=0.00055,
        mist_color=(0.44, 0.64, 0.86),
        mist_radius=220.0,
        mist_center=(0.0, 75.0, 10.0),
        mist_anisotropy=0.62,
    )
    # Dramatic oblique exterior rim sun catching the docked corvette & misty mountain peaks outside the panoramic glass!
    sun = add_light(col, "WarRoomExtSun", "SUN", (0, 0, 100), energy=4.6, color=(1.0, 0.84, 0.64), angle_deg=1.6)
    aim_light(sun, (55.0, -35.0, 12.0))
    # Hero glowing cyan up-light radiating from the sunken 3D Holographic Fleet Theatre Pit (invisible to camera/glass!)
    holo_pt = add_light(col, "HoloPitCoreGlow", "POINT", (0.0, 1.8, 1.85), energy=1600.0, color=(0.10, 0.86, 1.0), size=0.65)
    holo_ar = add_light(col, "HoloPitRimBounce", "AREA", (0.0, 1.8, 1.12), energy=620.0, color=(0.12, 0.86, 1.0), rot_deg=(180.0, 0.0, 0.0), size=2.4, size_y=2.4)
    for lobj in (holo_pt, holo_ar):
        lobj.visible_camera = False
        lobj.visible_transmission = False
        lobj.visible_glossy = False
    # Subtle moody recessed ceiling cove light strips (high contrast, NEVER evenly flooded!)
    for cx, cy in ((-4.0, 2.0), (+4.0, 2.0), (0.0, -2.5)):
        a = add_light(col, f"CoveLight_{cx}_{cy}", "AREA", (cx, cy, 6.85), energy=1150.0, color=(0.64, 0.86, 1.0), size=2.8, size_y=1.0)
        aim_light(a, (cx, cy, 0.0))
    # Focused warm amber task spots over the left & right tactical C2 consoles and armory vault!
    for tx, ty in ((-4.4, 4.4), (+4.4, 4.4), (-5.0, 0.2), (+4.8, -0.4)):
        sp = add_light(col, f"ConsoleTask_{tx}_{ty}", "SPOT", (tx * 0.88, ty, 3.3), energy=1350.0, color=(1.0, 0.66, 0.26), size=0.35, spot_deg=62.0, spot_blend=0.55)
        aim_light(sp, (tx, ty, 0.9))
    add_light(col, "ArmoryWarmGlow", "POINT", (-6.8, -2.0, 2.4), energy=950.0, color=(1.0, 0.60, 0.22), size=0.45)
    add_light(col, "CatwalkCyanGlow", "POINT", (+6.2, 2.0, 4.8), energy=1050.0, color=(0.16, 0.86, 1.0), size=0.6)
    # High downward exterior floodlight illuminating the docked corvette & cantilevered pad outside the panoramic glass!
    sp_ext = add_light(col, "ExtDeckFlood", "SPOT", (4.0, 34.0, 18.0), energy=260000.0, color=(0.24, 0.88, 1.0), size=2.5, spot_deg=92.0, spot_blend=0.55)
    aim_light(sp_ext, (4.0, 42.0, -10.0))
    sp_ext.visible_camera = False
    sp_ext.visible_transmission = False


# ---------------------------------------------------------------------------
# Render 1: Labeled 6x5 Studio Component Catalogue of All 30 Monumental Parts
# ---------------------------------------------------------------------------
def render_component_catalogue(
    cache: comp.McitComponentCache,
    out_path: str,
    samples: int = 24,
) -> None:
    print("[preview_military_v2] Rendering Render 1: 6x5 Studio Component Catalogue (30 monumental parts)...", flush=True)
    t0 = time.time()
    cols, rows = 6, 5
    sheet_w, sheet_h = 1600, 900
    header_h = 56
    pad = 4
    cell_w = (sheet_w - (cols + 1) * pad) // cols
    cell_h = (sheet_h - header_h - (rows + 1) * pad) // rows
    label_h = 26
    thumb_w = cell_w
    thumb_h = cell_h - label_h

    canvas = np.full((sheet_h, sheet_w, 3), (13, 17, 23), dtype=np.uint8)
    canvas[:header_h, :] = (9, 13, 19)
    canvas[header_h - 2:header_h, :] = (52, 206, 246)
    total_tris = sum(cache.tris.values())
    draw_text(canvas, "MILITARY_V2 CITADEL KIT - 30 HIGH-POLY MONUMENTAL PARTS (4M / 8M / 16M GRID)", 14, 11, scale=2, color=(244, 248, 252))
    draw_text(canvas, f"TOTAL: {total_tris:,} TRIS  |  10 MEGASTRUCTURE DECKS/TOWERS + 6 ORBITAL WEAPONS/CORVETTE + 14 SOARING INTERIORS", 14, 35, scale=1, color=(170, 192, 212))

    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    configure_render(sc, width=thumb_w, height=thumb_h, samples=samples, exposure=0.44)
    set_moody_world(sc, (0.11, 0.15, 0.22), (0.16, 0.21, 0.30), (0.06, 0.08, 0.11), strength=1.05)

    lcol = bpy.data.collections.new("StudioLights")
    sc.collection.children.link(lcol)
    k1 = add_light(lcol, "Key", "AREA", (12, -14, 14), energy=3600.0, color=(1.0, 0.94, 0.86), size=6.0)
    k2 = add_light(lcol, "Fill", "AREA", (-14, -8, 9), energy=1800.0, color=(0.68, 0.88, 1.0), size=7.0)
    k3 = add_light(lcol, "Rim", "AREA", (0, 14, 11), energy=2400.0, color=(0.98, 0.80, 0.56), size=5.0)

    part_names = list(mc.MCIT_COMPONENTS.keys())
    with tempfile.TemporaryDirectory() as tmpdir:
        for idx, pname in enumerate(part_names):
            r = idx // cols
            c = idx % cols
            obj_col = bpy.data.collections.new(f"Cat_{pname}")
            sc.collection.children.link(obj_col)
            obj = cache.place(obj_col, pname, (0.0, 0.0, 0.0), biome="vesper")

            meta = cache.meta[pname]
            bmin = Vector(meta["bounds_min"])
            bmax = Vector(meta["bounds_max"])
            center = (bmin + bmax) * 0.5
            extent = bmax - bmin
            radius = max(0.75, extent.length * 0.52)

            if pname in ("mcit_capital_pad_24m", "mcit_int_deck_floor_4m", "mcit_int_fleet_holo_pit"):
                cam_dir = Vector((0.62, -0.96, 1.15)).normalized()
            elif pname in ("mcit_int_cove_ceiling_4m", "mcit_overhead_gantry_boom"):
                cam_dir = Vector((0.78, -1.06, -0.45)).normalized()
            elif pname == "mcit_cantilever_flight_deck_16m":
                cam_dir = Vector((0.92, -1.05, 0.16)).normalized()
            elif pname == "mcit_viaduct_pier_60m":
                cam_dir = Vector((0.76, -1.25, 0.22)).normalized()
            elif pname == "mcit_corvette_docked_prop":
                cam_dir = Vector((0.95, -1.15, 0.58)).normalized()
            else:
                cam_dir = Vector((0.74, -1.22, 0.44)).normalized()

            dist = radius * (2.25 if pname in ("mcit_viaduct_pier_60m", "mcit_skybeam_beacon_tower", "mcit_deck_flood_pylon", "mcit_int_seam_rib_pillar") else 1.96)
            eye = center + cam_dir * dist
            cam_obj = set_camera(sc, eye, center, lens=35.0)

            k1.location = center + Vector((1.8, -2.0, 2.2)) * radius
            aim_light(k1, center)
            k1.data.energy = 125.0 * (radius ** 2)
            k2.location = center + Vector((-2.2, -1.2, 1.4)) * radius
            aim_light(k2, center)
            k2.data.energy = 60.0 * (radius ** 2)
            k3.location = center + Vector((0.0, 2.2, 1.8)) * radius
            aim_light(k3, center)
            k3.data.energy = 78.0 * (radius ** 2)

            tmp_png = os.path.join(tmpdir, f"thumb_{idx:02d}.png")
            sc.render.image_settings.file_format = "PNG"
            sc.render.filepath = tmp_png
            bpy.ops.render.render(write_still=True)
            thumb = read_image_u8(tmp_png)

            x0 = pad + c * (cell_w + pad)
            y0 = header_h + pad + r * (cell_h + pad)
            canvas[y0:y0 + thumb_h, x0:x0 + thumb_w] = thumb
            canvas[y0 + thumb_h:y0 + cell_h, x0:x0 + cell_w] = (19, 23, 30)
            cat_col = CAT_COLORS.get(meta["category"], (52, 206, 246))
            canvas[y0 + thumb_h:y0 + thumb_h + 3, x0:x0 + cell_w] = cat_col

            short_name = pname.replace("mcit_", "")
            tris_k = f"{meta['tris'] / 1000.0:.1f}K" if meta["tris"] >= 1000 else str(meta["tris"])
            draw_text(canvas, short_name[:23], x0 + 5, y0 + thumb_h + 6, scale=1, color=(236, 240, 246))
            draw_text(canvas, f"{tris_k} TRIS", x0 + cell_w - 64, y0 + thumb_h + 15, scale=1, color=cat_col)

            bpy.data.objects.remove(obj)
            bpy.data.collections.remove(obj_col)
            bpy.data.objects.remove(cam_obj)

    save_rgb_jpeg(out_path, canvas)
    print(f"[preview_military_v2] Saved {out_path} in {time.time() - t0:.1f}s", flush=True)


# ---------------------------------------------------------------------------
# Render 2: Bastion Prime — Vesper Cloud-Gorge Fleet Citadel Hero Vista
# ---------------------------------------------------------------------------
def render_hero_citadel(cache: comp.McitComponentCache, out_dir: str, samples: int = 64) -> dict[str, Any]:
    print("[preview_military_v2] Rendering Render 2: Bastion Prime Cloud-Gorge Fleet Citadel Hero (1600x900)...", flush=True)
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    _, stats = comp.compose_bastion_prime_citadel(sc, cache, biome="vesper", include_environment=True)
    lcol = bpy.data.collections.new("HeroLights")
    sc.collection.children.link(lcol)
    setup_citadel_exterior_lighting(sc, lcol, biome="vesper")

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.06)
    cam = set_camera(sc, eye=(-126.0, -158.0, 54.0), target=(4.0, 14.0, 14.0), lens=23.5)
    out_path = os.path.join(out_dir, "mcit_2_sherman_cloud_citadel_hero.jpg")
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    print(f"[preview_military_v2] Saved {out_path} in {time.time() - t0:.1f}s", flush=True)
    return stats


# ---------------------------------------------------------------------------
# Render 3: Dramatic Cantilevered Flight-Deck Profile Scale Shot
# ---------------------------------------------------------------------------
def render_cantilever_scale(cache: comp.McitComponentCache, out_dir: str, samples: int = 64) -> dict[str, Any]:
    print("[preview_military_v2] Rendering Render 3: Cantilevered Flight-Deck Profile Scale Shot (1600x900)...", flush=True)
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    _, stats = comp.compose_cantilever_scale_scene(sc, cache, biome="vesper")
    lcol = bpy.data.collections.new("ScaleLights")
    sc.collection.children.link(lcol)
    setup_scale_shot_lighting(sc, lcol)

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.04)
    cam = set_camera(sc, eye=(-7.5, -14.2, 4.6), target=(34.0, 15.0, 6.2), lens=21.5)
    out_path = os.path.join(out_dir, "mcit_3_cantilever_deck_scale_shot.jpg")
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    print(f"[preview_military_v2] Saved {out_path} in {time.time() - t0:.1f}s", flush=True)
    return stats


# ---------------------------------------------------------------------------
# Render 4: Soaring 12.6m Navigable Capital Hangar Interior
# ---------------------------------------------------------------------------
def render_hangar_interior(cache: comp.McitComponentCache, out_dir: str, samples: int = 64) -> dict[str, Any]:
    print("[preview_military_v2] Rendering Render 4: Navigable Capital Hangar Interior (1600x900)...", flush=True)
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    _, stats = comp.compose_navigable_hangar_interior(sc, cache, biome="vesper")
    lcol = bpy.data.collections.new("HangarIntLights")
    sc.collection.children.link(lcol)
    setup_hangar_interior_lighting(sc, lcol)

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.06)
    cam = set_camera(sc, eye=(-3.4, -3.6, 2.25), target=(0.35, 26.0, 4.1), lens=20.5)
    out_path = os.path.join(out_dir, "mcit_4_navigable_hangar_interior.jpg")
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    print(f"[preview_military_v2] Saved {out_path} in {time.time() - t0:.1f}s", flush=True)
    return stats


# ---------------------------------------------------------------------------
# Render 5: Soaring Two-Tier Citadel War Room & Flight-Control Overlook
# ---------------------------------------------------------------------------
def render_warroom_interior(cache: comp.McitComponentCache, out_dir: str, samples: int = 64) -> dict[str, Any]:
    print("[preview_military_v2] Rendering Render 5: Citadel War Room & Flight-Control Overlook (1600x900)...", flush=True)
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    _, stats = comp.compose_warroom_control_interior(sc, cache, biome="vesper")
    lcol = bpy.data.collections.new("WarRoomLights")
    sc.collection.children.link(lcol)
    setup_warroom_interior_lighting(sc, lcol)

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.04)
    cam = set_camera(sc, eye=(-2.5, -4.4, 2.35), target=(0.45, 7.6, 2.15), lens=20.0)
    out_path = os.path.join(out_dir, "mcit_5_warroom_control_interior.jpg")
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    print(f"[preview_military_v2] Saved {out_path} in {time.time() - t0:.1f}s", flush=True)
    return stats


# ---------------------------------------------------------------------------
# Render 6: Biome Variants Comparison — Pelagos Ocean vs. Cinder Volcanic
# ---------------------------------------------------------------------------
def render_biome_variants_compare(cache: comp.McitComponentCache, out_dir: str, samples: int = 64) -> dict[str, Any]:
    print("[preview_military_v2] Rendering Render 6: Pelagos Ocean vs. Cinder Volcanic Biome Comparison (1600x900)...", flush=True)
    t0 = time.time()
    sheet_w, sheet_h = 1600, 900
    header_h = 54
    half_w = 796
    panel_h = sheet_h - header_h
    divider_w = sheet_w - 2 * half_w

    canvas = np.full((sheet_h, sheet_w, 3), (11, 14, 20), dtype=np.uint8)
    canvas[header_h - 2:header_h, :half_w] = (34, 206, 250)
    canvas[header_h - 2:header_h, half_w + divider_w:] = (255, 114, 34)
    draw_text(canvas, "PELAGOS STORMY OCEAN NAVAL CITADEL (SAME 30 PARTS)", 18, 12, scale=2, color=(136, 228, 255))
    draw_text(canvas, "60M VIADUCT PIERS OVER CHOPPY STORM SWELLS + ELECTRIC-CYAN FLOODS", 18, 35, scale=1, color=(166, 198, 222))
    draw_text(canvas, "CINDER VOLCANIC OBSIDIAN DREADNOUGHT BASE (SAME 30 PARTS)", half_w + divider_w + 18, 12, scale=2, color=(255, 174, 96))
    draw_text(canvas, "CHARRED BASALT CITADEL OVER MOLTEN MAGMA CHASM + FIERY APPROACH LANES", half_w + divider_w + 18, 35, scale=1, color=(226, 176, 142))

    stats_out: dict[str, Any] = {}
    sc = bpy.context.scene
    with tempfile.TemporaryDirectory() as tmpdir:
        for side_idx, (biome, eye, target, exp) in enumerate((
            ("pelagos", (-118.0, -142.0, 32.0), (2.0, 12.0, -2.0), -0.02),
            ("cinder",  (-118.0, -142.0, 36.0), (2.0, 12.0, 2.0),  -0.06),
        )):
            clear_scene_keep_cache(sc)
            _, st = comp.compose_bastion_prime_citadel(sc, cache, biome=biome, include_environment=True)
            stats_out[biome] = st
            lcol = bpy.data.collections.new(f"BiomeLights_{biome}")
            sc.collection.children.link(lcol)
            setup_citadel_exterior_lighting(sc, lcol, biome=biome)

            configure_render(sc, width=half_w, height=panel_h, samples=samples, exposure=exp)
            cam = set_camera(sc, eye=eye, target=target, lens=23.0)
            tmp_png = os.path.join(tmpdir, f"biome_{biome}.png")
            sc.render.image_settings.file_format = "PNG"
            sc.render.filepath = tmp_png
            bpy.ops.render.render(write_still=True)
            panel = read_image_u8(tmp_png)
            x0 = 0 if side_idx == 0 else (half_w + divider_w)
            canvas[header_h:header_h + panel_h, x0:x0 + half_w] = panel
            bpy.data.objects.remove(cam)

    # Crisp center divider bar
    canvas[header_h:, half_w:half_w + divider_w] = (28, 34, 44)
    out_path = os.path.join(out_dir, "mcit_6_biome_variants_compare.jpg")
    save_rgb_jpeg(out_path, canvas)
    print(f"[preview_military_v2] Saved {out_path} in {time.time() - t0:.1f}s", flush=True)
    return stats_out


# ---------------------------------------------------------------------------
# Main Pipeline Entrypoint
# ---------------------------------------------------------------------------
def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    argv = sys.argv
    extra = argv[argv.index("--") + 1:] if "--" in argv else []
    only_renders = "--only-renders" in extra
    only_exports = "--only-exports" in extra
    shots: set[int] | None = None
    if "--shots" in extra:
        s_idx = extra.index("--shots")
        if s_idx + 1 < len(extra):
            shots = {int(x) for x in extra[s_idx + 1].split(",") if x.strip().isdigit()}

    t_all = time.time()
    print("=" * 88, flush=True)
    print("SpaceGame — Monumental Sci-Fi Military Citadel & Fleet Airbase (`military_v2`)", flush=True)
    print("=" * 88, flush=True)

    # 1. Export all 30 visual GLBs + 30 collision GLBs + tactical UI textures + military_v2_components.json
    if not only_renders:
        mc.export_all_components(out_dir=OUT_DIR, biome="vesper")
    if only_exports:
        return

    # 2. Build shared in-memory ComponentCache once for all 6 Cycles showcases
    clear_scene()
    mc.ensure_military_ui_textures()
    cache = comp.McitComponentCache(base_biome="vesper")
    for pname in mc.MCIT_COMPONENTS.keys():
        cache.get_mesh(pname)

    # 3. Render selected (or all 6) dramatic 1600x900 Cycles showcases (samples=64!)
    if shots is None or 1 in shots:
        render_component_catalogue(cache, os.path.join(OUT_DIR, "mcit_1_component_catalogue.jpg"), samples=24)

    st_hero = render_hero_citadel(cache, OUT_DIR, samples=64) if (shots is None or 2 in shots) else {}
    st_scale = render_cantilever_scale(cache, OUT_DIR, samples=64) if (shots is None or 3 in shots) else {}
    st_hangar = render_hangar_interior(cache, OUT_DIR, samples=64) if (shots is None or 4 in shots) else {}
    st_warroom = render_warroom_interior(cache, OUT_DIR, samples=64) if (shots is None or 5 in shots) else {}
    st_biomes = render_biome_variants_compare(cache, OUT_DIR, samples=64) if (shots is None or 6 in shots) else {}

    manifest = {
        "kit": "military_v2",
        "elapsed_s": round(time.time() - t_all, 2),
        "scenes": {
            "bastion_prime_vesper": st_hero,
            "cantilever_scale_shot": st_scale,
            "navigable_hangar_interior": st_hangar,
            "warroom_control_interior": st_warroom,
            "biome_variants_compare": st_biomes,
        },
        "renders": [
            "mcit_1_component_catalogue.jpg",
            "mcit_2_sherman_cloud_citadel_hero.jpg",
            "mcit_3_cantilever_deck_scale_shot.jpg",
            "mcit_4_navigable_hangar_interior.jpg",
            "mcit_5_warroom_control_interior.jpg",
            "mcit_6_biome_variants_compare.jpg",
        ],
    }
    mpath = os.path.join(OUT_DIR, "military_v2_scenes_manifest.json")
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[preview_military_v2] ALL DONE in {manifest['elapsed_s']:.1f}s -> {OUT_DIR}", flush=True)


if __name__ == "__main__":
    main()
