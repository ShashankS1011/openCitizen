"""Builds, exports, and renders the AAA High-Density Sherman-Scale Military Citadel v3 (`military_v3`).

Usage (ALWAYS run on AWS 96-core c7a.24xlarge via Tools/cloud_blender.py — NEVER local Mac Blender!):
    python3 Tools/cloud_blender.py blender Tools/blender/loc_kit/preview_military_v3.py \
      --sync-in SourceAssets/generated/ship_v4 \
      --sync-out SourceAssets/generated/loc_kit/military_v3

Outputs into SourceAssets/generated/loc_kit/military_v3/:
  - 26 ultra-detailed visual GLBs (<name>.glb) + 26 collision GLBs (<name>_c.glb)
  - citadel_v3_ui.png, citadel_v3_ops_ui.png, citadel_v3_tower_slits.png
  - military_v3_components.json & military_v3_scenes_manifest.json
  - 6 high-res 1600x900 Cycles renders (samples=64, adaptive sampling + OpenImageDenoise):
      1. mc3_mil_1_component_catalogue.jpg
      2. mc3_mil_2_sherman_megabase_wide.jpg
      3. mc3_mil_3_cantilever_deck_wyvern_scale.jpg
      4. mc3_mil_4_navigable_hangar_interior.jpg
      5. mc3_mil_5_warroom_overlook_interior.jpg
      6. mc3_mil_6_biome_variants_compare.jpg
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

from loc_kit import military_v3_components as mc  # noqa: E402
from loc_kit import military_v3_composer as comp  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import clear_scene  # noqa: E402

OUT_DIR = mc.MC3_MIL_OUT_DIR

CAT_COLORS: dict[str, tuple[int, int, int]] = {
    "1_megastructure": (48, 210, 250),
    "2_weapons_eng":   (250, 146, 46),
    "3_interiors":     (82, 232, 152),
}


def draw_text(img: np.ndarray, text: str, x0: int, y0: int, scale: int = 1, color=(238, 242, 248)) -> None:
    mc.draw_txt(img, text, x0, y0, scale, color)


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
    img = bpy.data.images.new("_tmp_mc3_jpg", width=w, height=h, alpha=False)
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
# Scene, Camera, Cinematic Lighting & Bounded Atmospheric Mist Helpers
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
    scene.cycles.adaptive_threshold = 0.018
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_max_steps = 32
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 24.0) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("Mc3MilCam")
    cam_data.lens = lens
    cam_data.clip_start = 0.1
    cam_data.clip_end = 5000.0
    cam_obj = bpy.data.objects.new("Mc3MilCam", cam_data)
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
    rot_deg=(0.0, 0.0, 0.0),
    size: float = 1.0,
    size_y: float | None = None,
    angle_deg: float = 1.8,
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
    elif ltype == "SUN":
        ldata.angle = math.radians(angle_deg)
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = Vector(loc)
    lobj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    collection.objects.link(lobj)
    return lobj


def set_gradient_sky(
    scene: bpy.types.Scene,
    horizon_rgb: tuple[float, float, float],
    zenith_rgb: tuple[float, float, float],
    strength: float = 1.0,
) -> None:
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("Mc3MilWorld")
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
    mr.inputs["From Min"].default_value = -0.04
    mr.inputs["From Max"].default_value = 0.48
    mr.clamp = True
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (*horizon_rgb, 1.0)
    mix.inputs[7].default_value = (*zenith_rgb, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mix.inputs[0])
    nt.links.new(mix.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_atmospheric_mist_box(
    collection: bpy.types.Collection,
    center=(0.0, 40.0, 20.0),
    size=(1400.0, 1400.0, 240.0),
    color=(0.68, 0.78, 0.90),
    density: float = 0.00055,
    anisotropy: float = 0.55,
) -> bpy.types.Object:
    """Bounded Cycles Volume Scatter haze box for breathtaking Sherman aerial perspective."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    mesh = bpy.data.meshes.new("AtmoMistBox")
    bm.to_mesh(mesh)
    bm.free()
    mat = bpy.data.materials.new("MC3M_AtmoMist")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vs = nt.nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Color"].default_value = (*color, 1.0)
    vs.inputs["Density"].default_value = density
    vs.inputs["Anisotropy"].default_value = anisotropy
    nt.links.new(vs.outputs["Volume"], out.inputs["Volume"])
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("AtmoMistBox", mesh)
    obj.location = Vector(center)
    obj.scale = Vector(size)
    collection.objects.link(obj)
    return obj


# ==============================================================================================
# Lighting Setups per Scene / Biome
# ==============================================================================================
def setup_exterior_lighting(scene: bpy.types.Scene, lcol: bpy.types.Collection, biome: str = "vesper") -> None:
    if biome == "vesper":
        # Moody alpine twilight overcast sky + crisp low-angle pale-gold sun raking across wet slate & ridges!
        set_gradient_sky(scene, horizon_rgb=(0.24, 0.34, 0.46), zenith_rgb=(0.05, 0.09, 0.16), strength=0.88)
        add_light(lcol, "Sun_Alpine", "SUN", (0, 0, 220), energy=3.8, color=(1.00, 0.88, 0.74), rot_deg=(72, 0, -48), angle_deg=1.4)
        add_light(lcol, "Sun_RimFill", "SUN", (0, 0, 220), energy=0.95, color=(0.56, 0.78, 1.00), rot_deg=(58, 0, 128), angle_deg=5.0)
        # Practical illumination accents on the Central Hangar Trench, carrier decks & viaduct under-trusses
        add_light(lcol, "Trench_Glow", "AREA", (0.0, 24.0, 12.0), energy=420000.0, color=(0.24, 0.88, 1.00), rot_deg=(0, 0, 0), size=24.0, size_y=40.0)
        add_light(lcol, "Trench_Warm", "POINT", (0.0, 42.0, 9.5), energy=260000.0, color=(1.00, 0.78, 0.46), size=8.0)
        for ax in (-80.0, 80.0):
            add_light(lcol, f"ArmGlow_{ax}", "POINT", (ax, -64.0, 12.0), energy=180000.0, color=(0.76, 0.90, 1.00), size=10.0)
            add_light(lcol, f"UnderTruss_{ax}", "POINT", (ax, -68.0, -14.0), energy=240000.0, color=(0.18, 0.82, 1.00), size=12.0)
        add_light(lcol, "Tower_Key", "AREA", (0.0, 56.0, 62.0), energy=520000.0, color=(0.78, 0.90, 1.00), rot_deg=(48, 0, 0), size=56.0, size_y=28.0)
        add_atmospheric_mist_box(lcol, center=(0.0, 50.0, 18.0), size=(1500.0, 1500.0, 250.0), color=(0.64, 0.76, 0.88), density=0.00048, anisotropy=0.55)
    elif biome == "pelagos":
        # Dark stormy North-Atlantic ocean night-dusk + electric-cyan marine floodlights!
        set_gradient_sky(scene, horizon_rgb=(0.08, 0.18, 0.28), zenith_rgb=(0.015, 0.035, 0.065), strength=0.78)
        add_light(lcol, "Sun_StormBreak", "SUN", (0, 0, 220), energy=2.5, color=(0.62, 0.86, 1.00), rot_deg=(74, 0, -42), angle_deg=2.6)
        add_light(lcol, "Trench_Cyan", "AREA", (0.0, 24.0, 12.0), energy=580000.0, color=(0.08, 0.92, 1.00), rot_deg=(0, 0, 0), size=28.0, size_y=46.0)
        for ax in (-80.0, 0.0, 80.0):
            add_light(lcol, f"OceanFlood_{ax}", "POINT", (ax, -74.0, -18.0), energy=480000.0, color=(0.10, 0.94, 1.00), size=14.0)
            add_light(lcol, f"DeckFlood_{ax}", "POINT", (ax, -66.0, 16.0), energy=220000.0, color=(0.70, 0.94, 1.00), size=10.0)
        add_light(lcol, "Tower_Cyan", "POINT", (0.0, 74.0, 66.0), energy=420000.0, color=(0.30, 0.86, 1.00), size=18.0)
        add_atmospheric_mist_box(lcol, center=(0.0, 50.0, 12.0), size=(1500.0, 1500.0, 220.0), color=(0.24, 0.48, 0.62), density=0.00052, anisotropy=0.50)
    elif biome == "cinder":
        # Charred volcanic obsidian caldera dusk + blazing fiery magma under-glow & amber floodlights!
        set_gradient_sky(scene, horizon_rgb=(0.24, 0.09, 0.04), zenith_rgb=(0.035, 0.015, 0.012), strength=0.72)
        add_light(lcol, "Sun_Ember", "SUN", (0, 0, 220), energy=2.6, color=(1.00, 0.66, 0.36), rot_deg=(75, 0, -52), angle_deg=2.2)
        add_light(lcol, "Trench_Amber", "AREA", (0.0, 24.0, 12.0), energy=560000.0, color=(1.00, 0.48, 0.10), rot_deg=(0, 0, 0), size=28.0, size_y=46.0)
        # Molten volcanic under-lighting casting glowing amber/orange up onto the 60m viaduct piers & steel trusses!
        for ax in (-84.0, 0.0, 84.0):
            add_light(lcol, f"MagmaUp_{ax}", "POINT", (ax, -72.0, -34.0), energy=720000.0, color=(1.00, 0.34, 0.05), size=20.0)
            add_light(lcol, f"DeckAmber_{ax}", "POINT", (ax, -66.0, 16.0), energy=240000.0, color=(1.00, 0.66, 0.24), size=10.0)
        add_light(lcol, "Tower_Ember", "POINT", (0.0, 74.0, 68.0), energy=440000.0, color=(1.00, 0.52, 0.16), size=18.0)
        add_atmospheric_mist_box(lcol, center=(0.0, 50.0, 12.0), size=(1500.0, 1500.0, 220.0), color=(0.56, 0.24, 0.10), density=0.00054, anisotropy=0.45)


def setup_scale_shot_lighting(scene: bpy.types.Scene, lcol: bpy.types.Collection) -> None:
    """Dramatic Star Citizen Ref #2 moody overcast alpine daylight + warm/cool hangar canopy highlights."""
    set_gradient_sky(scene, horizon_rgb=(0.30, 0.40, 0.50), zenith_rgb=(0.08, 0.13, 0.22), strength=0.95)
    add_light(lcol, "Sun_AlpineRim", "SUN", (0, 0, 140), energy=4.2, color=(1.00, 0.90, 0.78), rot_deg=(68, 0, -56), angle_deg=1.5)
    # Overhead hangar roof truss high-bay floods illuminating the sculpted Wyvern & wet-slate deck!
    add_light(lcol, "CanopyFlood_A", "AREA", (8.0, 4.0, 11.4), energy=28000.0, color=(0.88, 0.95, 1.00), rot_deg=(0, 0, 0), size=12.0, size_y=12.0)
    add_light(lcol, "CanopyFlood_Warm", "AREA", (16.0, 14.0, 11.0), energy=18000.0, color=(1.00, 0.80, 0.54), rot_deg=(12, 0, 0), size=10.0, size_y=8.0)
    # Rim light grazing the massive 5.4m-deep diagonal steel Warren under-deck trusses on the adjacent arm!
    add_light(lcol, "TrussGrazing", "AREA", (38.0, -18.0, -2.5), energy=22000.0, color=(0.48, 0.74, 0.96), rot_deg=(78, 0, -68), size=16.0, size_y=8.0)
    add_light(lcol, "WyvernKey", "AREA", (-4.0, -8.0, 6.2), energy=9500.0, color=(0.88, 0.94, 1.00), rot_deg=(62, 0, -32), size=6.0, size_y=4.0)
    add_atmospheric_mist_box(lcol, center=(40.0, 30.0, 12.0), size=(900.0, 900.0, 200.0), color=(0.66, 0.76, 0.86), density=0.00042, anisotropy=0.55)


def setup_hangar_interior_lighting(scene: bpy.types.Scene, lcol: bpy.types.Collection) -> None:
    """Soaring 14.4m Capital Hangar Interior: cool steel-blue vault lights + crisp Wyvern key + warm bay accents."""
    set_gradient_sky(scene, horizon_rgb=(0.24, 0.34, 0.44), zenith_rgb=(0.06, 0.11, 0.18), strength=0.85)
    add_light(lcol, "Sun_ThroughGate", "SUN", (0, 60, 40), energy=3.4, color=(0.94, 0.96, 1.00), rot_deg=(74, 0, 162), angle_deg=2.0)
    # High-bay hangar ceiling fixtures casting dramatic reflections onto the satin-slate deck & Wyvern fuselage!
    for ly, col_rgb, en in (
        (-2.0, (0.76, 0.90, 1.00), 11500.0),
        (10.0, (0.86, 0.94, 1.00), 16500.0),
        (22.0, (0.94, 0.96, 1.00), 19500.0),
        (34.0, (0.58, 0.88, 1.00), 14500.0),
    ):
        add_light(lcol, f"HangarBay_{ly}", "AREA", (0.0, ly, 12.6), energy=en, color=col_rgb, rot_deg=(0, 0, 0), size=9.0, size_y=5.5)
    # Warm architectural task glow inside the left armory vault & under the right catwalk stairs
    add_light(lcol, "ArmoryWarm", "AREA", (-5.8, 4.2, 3.2), energy=2600.0, color=(1.00, 0.76, 0.44), rot_deg=(0, -58, 0), size=4.5, size_y=2.2)
    add_light(lcol, "CatwalkWarm", "POINT", (5.6, 8.0, 2.5), energy=1800.0, color=(1.00, 0.72, 0.38), size=1.4)
    # Soft directional key on the sculpted Wyvern cockpit & landing gear
    add_light(lcol, "WyvernRim", "AREA", (-4.8, 10.5, 4.6), energy=5200.0, color=(0.92, 0.96, 1.00), rot_deg=(58, 0, -24), size=5.5, size_y=3.0)


def setup_warroom_interior_lighting(scene: bpy.types.Scene, lcol: bpy.types.Collection) -> None:
    """Two-tier Citadel War Room & Flight-Control Overlook: moody tactical interior + bright misty exterior view."""
    set_gradient_sky(scene, horizon_rgb=(0.28, 0.39, 0.50), zenith_rgb=(0.07, 0.12, 0.21), strength=1.05)
    add_light(lcol, "Sun_Outside", "SUN", (0, 60, 80), energy=3.8, color=(1.00, 0.90, 0.76), rot_deg=(68, 0, 142), angle_deg=1.8)
    # Coffered ceiling downlights + subtle cyan hologram table bounce!
    for cx in (-3.6, 3.6):
        for cy in (-2.4, 3.6):
            add_light(lcol, f"Ceil_{cx}_{cy}", "AREA", (cx, cy, 6.75), energy=3200.0, color=(0.82, 0.92, 1.00), rot_deg=(0, 0, 0), size=3.4, size_y=3.4)
    # Soft cyan upward spill from the wireframe 3D holographic theatre table
    add_light(lcol, "HoloUp", "POINT", (0.2, 1.5, 1.65), energy=420.0, color=(0.14, 0.88, 1.00), size=1.2)
    # Warm tactical accent on the left armory bulkhead & right second-tier stairs
    add_light(lcol, "ArmoryFill", "AREA", (-5.5, 1.8, 3.0), energy=1450.0, color=(1.00, 0.78, 0.48), rot_deg=(0, -65, 0), size=3.2, size_y=2.0)
    add_light(lcol, "StairAccent", "POINT", (5.4, 2.2, 4.4), energy=950.0, color=(0.82, 0.92, 1.00), size=1.2)
    # Exterior floodlight illuminating the flight deck & parked Wyvern visible through the panoramic windows!
    ext_l = add_light(lcol, "ExtDeckKey", "AREA", (8.0, 52.0, 14.0), energy=140000.0, color=(0.76, 0.92, 1.00), rot_deg=(0, 0, 0), size=24.0, size_y=24.0)
    ext_l.visible_camera = False
    ext_l.visible_glossy = False
    ext_l.visible_transmission = False


# ==============================================================================================
# RENDER 1: Studio Contact Sheet Catalogue of ALL 26 High-Density Parts (with Tri Counts!)
# ==============================================================================================
def render_component_catalogue(
    cache: comp.Mc3MilComponentCache,
    out_path: str,
    samples: int = 24,
) -> None:
    print("[preview_military_v3] Rendering Render 1: 26-Part High-Density Component Catalogue (1600x900)...", flush=True)
    t0 = time.time()
    names = list(mc.MC3_MIL_COMPONENTS.keys())
    total_tris = sum(cache.meta[n]["tris"] for n in names)

    # 5 rows x 6 cols layout (26 parts + clean summary banner!)
    cols, rows = 6, 5
    sheet_w, sheet_h = 1600, 900
    header_h = 56
    cell_w = sheet_w // cols  # 266
    cell_h = (sheet_h - header_h) // rows  # 168
    thumb_w = cell_w - 6
    thumb_h = cell_h - 28

    canvas = np.full((sheet_h, sheet_w, 3), (10, 14, 20), dtype=np.uint8)
    canvas[header_h - 2:header_h, :] = (46, 208, 248)
    draw_text(canvas, "MILITARY_V3 CITADEL KIT - 26 HIGH-DENSITY NANITE PARTS  (4M/8M/16M/24M GRID)", 16, 10, scale=2, color=(236, 244, 252))
    draw_text(
        canvas,
        f"TOTAL UNIQUE TRIS: {total_tris:,d}  |  12 MEGASTRUCTURE + 4 ORBITAL WEAPONS/FUEL + 10 SOARING INTERIORS",
        16, 36, scale=1, color=(136, 212, 242),
    )

    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    set_gradient_sky(sc, horizon_rgb=(0.20, 0.27, 0.36), zenith_rgb=(0.09, 0.14, 0.21), strength=1.45)
    lcol = bpy.data.collections.new("CatLights")
    sc.collection.children.link(lcol)
    add_light(lcol, "CatKey", "SUN", (0, 0, 100), energy=4.6, color=(1.00, 0.97, 0.92), rot_deg=(46, 0, -38), angle_deg=3.0)
    add_light(lcol, "CatFill", "SUN", (0, 0, 100), energy=2.4, color=(0.70, 0.88, 1.00), rot_deg=(62, 0, 138), angle_deg=6.0)
    add_light(lcol, "CatLowBounce", "SUN", (0, 0, -40), energy=1.6, color=(0.74, 0.86, 1.00), rot_deg=(128, 0, -42), angle_deg=8.0)
    add_light(lcol, "CatRim", "SUN", (0, 0, 100), energy=1.4, color=(1.00, 0.86, 0.68), rot_deg=(28, 0, 215), angle_deg=4.0)

    configure_render(sc, width=thumb_w, height=thumb_h, samples=samples, exposure=0.52)
    sc.render.image_settings.file_format = "PNG"

    with tempfile.TemporaryDirectory() as tmpdir:
        for idx, pname in enumerate(names):
            r = idx // cols
            c = idx % cols
            x0 = c * cell_w + 3
            y0 = header_h + r * cell_h + 2

            mesh = cache.get_mesh(pname, biome="vesper")
            meta = cache.meta[pname]
            obj_col = bpy.data.collections.new("CatItem")
            sc.collection.children.link(obj_col)
            obj = bpy.data.objects.new(pname, mesh)
            obj_col.objects.link(obj)

            bmin = Vector(meta["bounds_min"])
            bmax = Vector(meta["bounds_max"])
            # For tall skybeam tower, focus framing on the 24m tower base + lower skybeam shaft!
            if pname == "mc3_skybeam_emitter_tower":
                bmax = Vector((bmax.x, bmax.y, 30.0))
            elif pname == "mc3_laser_approach_emitter":
                bmin = Vector((bmin.x, -12.0, bmin.z))

            center = (bmin + bmax) * 0.5
            ext = bmax - bmin
            diag = max(ext.length, 1.0)
            dist = diag * 1.16

            # Choose optimal 3/4 hero showcase angle per component type!
            if pname in ("mc3_cantilever_deck_16m", "mc3_cantilever_nose_16m"):
                # Low dramatic upward 3/4 angle showcasing the colossal diagonal steel Warren under-deck trusses!
                view_dir = Vector((-0.78, -0.82, -0.18)).normalized()
            elif pname in ("mc3_hangar_roof_truss_24m", "mc3_int_cove_ceiling_8m"):
                # Look up into the dense steel space-frame trusses / illuminated coffered ceiling underside!
                view_dir = Vector((-0.72, -0.76, -0.44)).normalized()
            elif pname == "mc3_capital_pad_24m":
                view_dir = Vector((-0.65, -0.72, 0.58)).normalized()
            elif pname in ("mc3_int_tactical_console", "mc3_int_armory_corridor_4m", "mc3_int_hangar_wall_8m", "mc3_int_warroom_viewport_8m"):
                view_dir = Vector((-0.44, -0.88, 0.24)).normalized()
            elif pname == "mc3_int_fleet_holo_table":
                view_dir = Vector((-0.62, -0.72, 0.52)).normalized()
            else:
                view_dir = Vector((-0.72, -0.78, 0.36)).normalized()

            eye = center + view_dir * dist
            cam_obj = set_camera(sc, eye=eye, target=center, lens=36.0)
            tmp_png = os.path.join(tmpdir, f"{pname}.png")
            sc.render.filepath = tmp_png
            bpy.ops.render.render(write_still=True)

            thumb = read_image_u8(tmp_png)
            canvas[y0:y0 + thumb_h, x0:x0 + thumb_w] = thumb

            cat = mc.MC3_MIL_COMPONENTS[pname]["cat"]
            cat_col = CAT_COLORS.get(cat, (180, 200, 220))
            canvas[y0 + thumb_h:y0 + thumb_h + 2, x0:x0 + thumb_w] = cat_col
            short_name = pname.replace("mc3_", "")
            tris_k = f"{meta['tris'] / 1000.0:.1f}K" if meta["tris"] >= 1000 else str(meta["tris"])
            draw_text(canvas, short_name[:22], x0 + 4, y0 + thumb_h + 6, scale=1, color=(236, 240, 246))
            draw_text(canvas, f"{tris_k} TRIS", x0 + thumb_w - 64, y0 + thumb_h + 15, scale=1, color=cat_col)

            bpy.data.objects.remove(obj)
            bpy.data.collections.remove(obj_col)
            bpy.data.objects.remove(cam_obj)

    # Bottom-right summary legend block in the unused cells (row 4, cols 2..5)
    lx0 = 2 * cell_w + 12
    ly0 = header_h + 4 * cell_h + 16
    draw_text(canvas, "QUALITY AUDIT // MILITARY_V3 NANITE CITADEL", lx0, ly0, scale=2, color=(48, 210, 250))
    draw_text(canvas, f"TOTAL UNIQUE KIT GEOMETRY: {total_tris:,d} TRIANGLES ACROSS 26 PARTS", lx0, ly0 + 28, scale=1, color=(236, 244, 252))
    draw_text(canvas, "TIER A: WARREN I-BEAM TRUSSES, SLOPED MONOLITHS, 60M VIADUCT PIERS", lx0, ly0 + 48, scale=1, color=(176, 204, 226))
    draw_text(canvas, "TIER B: RECESSED ARMOR BAYS, MULTI-VANE LOUVERS, CATWALKS & RAILINGS", lx0, ly0 + 66, scale=1, color=(176, 204, 226))
    draw_text(canvas, "TIER C: BOLTED FLANGES, BEZIER PIPE BUNDLES, HYDRAULIC PISTONS, CAGES", lx0, ly0 + 84, scale=1, color=(176, 204, 226))
    draw_text(canvas, "HERO SHIPS: REAL SCULPTED 171K-TRI WYVERN V4 (ZERO BLOCKY PLACEHOLDERS!)", lx0, ly0 + 106, scale=1, color=(82, 232, 152))

    save_rgb_jpeg(out_path, canvas)
    print(f"[preview_military_v3] Saved {out_path} in {time.time() - t0:.1f}s", flush=True)


# ==============================================================================================
# RENDER 2: Breathtaking 500m Sherman-Scale Wide Hero Vista (Vesper Cloud-Gorge Fleet Base)
# ==============================================================================================
def render_sherman_megabase_wide(cache: comp.Mc3MilComponentCache, out_dir: str, samples: int = 64) -> dict[str, Any]:
    print("[preview_military_v3] Rendering Render 2: 500m Sherman-Scale Wide Hero Vista (1600x900)...", flush=True)
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    _, stats = comp.compose_sherman_megabase(sc, cache, biome="vesper", include_environment=True)
    lcol = bpy.data.collections.new("HeroLights")
    sc.collection.children.link(lcol)
    setup_exterior_lighting(sc, lcol, biome="vesper")

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.04)
    cam = set_camera(sc, eye=(-218.0, -252.0, 96.0), target=(8.0, 34.0, 12.0), lens=24.0)
    out_path = os.path.join(out_dir, "mc3_mil_2_sherman_megabase_wide.jpg")
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    print(f"[preview_military_v3] Saved {out_path} in {time.time() - t0:.1f}s", flush=True)
    return stats


# ==============================================================================================
# RENDER 3: Iconic Ref #2 Profile Scale Shot (Overhead Truss + Wyvern + Under-Deck Trusses!)
# ==============================================================================================
def render_cantilever_scale(cache: comp.Mc3MilComponentCache, out_dir: str, samples: int = 64) -> dict[str, Any]:
    print("[preview_military_v3] Rendering Render 3: Ref #2 Cantilever Deck + Wyvern Scale Shot (1600x900)...", flush=True)
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    _, stats = comp.compose_cantilever_scale_scene(sc, cache, biome="vesper")
    lcol = bpy.data.collections.new("ScaleLights")
    sc.collection.children.link(lcol)
    setup_scale_shot_lighting(sc, lcol)

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.02)
    cam = set_camera(sc, eye=(-9.2, -16.8, 4.4), target=(34.0, 12.0, 5.2), lens=22.0)
    out_path = os.path.join(out_dir, "mc3_mil_3_cantilever_deck_wyvern_scale.jpg")
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    print(f"[preview_military_v3] Saved {out_path} in {time.time() - t0:.1f}s", flush=True)
    return stats


# ==============================================================================================
# RENDER 4: Soaring 14.4m-Tall Navigable Capital Hangar Interior (with Sculpted Wyvern!)
# ==============================================================================================
def render_hangar_interior(cache: comp.Mc3MilComponentCache, out_dir: str, samples: int = 64) -> dict[str, Any]:
    print("[preview_military_v3] Rendering Render 4: 14.4m Navigable Capital Hangar Interior (1600x900)...", flush=True)
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    _, stats = comp.compose_navigable_hangar_interior(sc, cache, biome="vesper")
    lcol = bpy.data.collections.new("HangarLights")
    sc.collection.children.link(lcol)
    setup_hangar_interior_lighting(sc, lcol)

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.04)
    cam = set_camera(sc, eye=(-4.1, -5.8, 2.35), target=(0.25, 22.0, 4.15), lens=20.0)
    out_path = os.path.join(out_dir, "mc3_mil_4_navigable_hangar_interior.jpg")
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    print(f"[preview_military_v3] Saved {out_path} in {time.time() - t0:.1f}s", flush=True)
    return stats


# ==============================================================================================
# RENDER 5: Soaring Two-Tier Citadel War Room & Flight-Control Overlook Interior
# ==============================================================================================
def render_warroom_interior(cache: comp.Mc3MilComponentCache, out_dir: str, samples: int = 64) -> dict[str, Any]:
    print("[preview_military_v3] Rendering Render 5: Two-Tier War Room & Control Overlook (1600x900)...", flush=True)
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    _, stats = comp.compose_warroom_control_interior(sc, cache, biome="vesper")
    lcol = bpy.data.collections.new("WarRoomLights")
    sc.collection.children.link(lcol)
    setup_warroom_interior_lighting(sc, lcol)

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.04)
    cam = set_camera(sc, eye=(-2.65, -4.75, 2.32), target=(0.35, 7.6, 2.10), lens=19.5)
    out_path = os.path.join(out_dir, "mc3_mil_5_warroom_overlook_interior.jpg")
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    print(f"[preview_military_v3] Saved {out_path} in {time.time() - t0:.1f}s", flush=True)
    return stats


# ==============================================================================================
# RENDER 6: Side-by-Side Biome Variants — Pelagos Stormy Ocean (L) vs. Cinder Volcanic (R)
# ==============================================================================================
def render_biome_variants_compare(cache: comp.Mc3MilComponentCache, out_dir: str, samples: int = 64) -> dict[str, Any]:
    print("[preview_military_v3] Rendering Render 6: Pelagos Ocean vs. Cinder Volcanic Biomes (1600x900)...", flush=True)
    t0 = time.time()
    sheet_w, sheet_h = 1600, 900
    header_h = 56
    half_w = 796
    panel_h = sheet_h - header_h
    divider_w = sheet_w - 2 * half_w

    canvas = np.full((sheet_h, sheet_w, 3), (10, 14, 20), dtype=np.uint8)
    canvas[header_h - 2:header_h, :half_w] = (34, 212, 252)
    canvas[header_h - 2:header_h, half_w + divider_w:] = (255, 114, 34)
    draw_text(canvas, "PELAGOS STORMY OCEAN NAVAL CITADEL (SAME 26 PARTS)", 16, 12, scale=2, color=(136, 232, 255))
    draw_text(canvas, "500M CANTILEVERED FLEET BASE ON 60M PIERS OVER CHOPPY STORM SWELLS + CYAN FLOODS", 16, 36, scale=1, color=(166, 202, 224))
    draw_text(canvas, "CINDER VOLCANIC OBSIDIAN FORTRESS (SAME 26 PARTS)", half_w + divider_w + 16, 12, scale=2, color=(255, 174, 96))
    draw_text(canvas, "CHARRED BASALT CITADEL OVER MOLTEN MAGMA FISSURES + FIERY AMBER FLOODS", half_w + divider_w + 16, 36, scale=1, color=(226, 176, 142))

    stats_out: dict[str, Any] = {}
    sc = bpy.context.scene
    with tempfile.TemporaryDirectory() as tmpdir:
        for side_idx, (biome, eye, target, exp) in enumerate((
            ("pelagos", (-206.0, -238.0, 74.0), (8.0, 28.0, 4.0),  0.04),
            ("cinder",  (-206.0, -238.0, 78.0), (8.0, 28.0, 6.0), -0.02),
        )):
            clear_scene_keep_cache(sc)
            _, st = comp.compose_sherman_megabase(sc, cache, biome=biome, include_environment=True)
            stats_out[biome] = st
            lcol = bpy.data.collections.new(f"BiomeLights_{biome}")
            sc.collection.children.link(lcol)
            setup_exterior_lighting(sc, lcol, biome=biome)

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

    canvas[header_h:, half_w:half_w + divider_w] = (28, 34, 44)
    out_path = os.path.join(out_dir, "mc3_mil_6_biome_variants_compare.jpg")
    save_rgb_jpeg(out_path, canvas)
    print(f"[preview_military_v3] Saved {out_path} in {time.time() - t0:.1f}s", flush=True)
    return stats_out


# ==============================================================================================
# Main Pipeline Entrypoint
# ==============================================================================================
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
    print("=" * 92, flush=True)
    print("SpaceGame — AAA High-Density Sherman-Scale Military Citadel v3 (`military_v3`)", flush=True)
    print("=" * 92, flush=True)

    # 1. Export all 26 ultra-detailed visual GLBs + 26 collision GLBs + tactical UI PNGs + JSON manifest
    export_manifest = {}
    if not only_renders:
        export_manifest = mc.export_all_components(out_dir=OUT_DIR, biome="vesper")
    if only_exports:
        return

    # 2. Build shared in-memory ComponentCache once for all 6 Cycles showcases
    clear_scene()
    mc.ensure_military_v3_ui_textures()
    cache = comp.Mc3MilComponentCache(base_biome="vesper")
    for pname in mc.MC3_MIL_COMPONENTS.keys():
        cache.get_mesh(pname)

    total_unique = sum(m["tris"] for m in cache.meta.values())
    print(f"[preview_military_v3] Cache ready: {len(cache.meshes)} parts | TOTAL UNIQUE TRIS = {total_unique:,d}", flush=True)

    # 3. Render selected (or all 6) high-res 1600x900 Cycles showcases (samples=64!)
    if shots is None or 1 in shots:
        render_component_catalogue(cache, os.path.join(OUT_DIR, "mc3_mil_1_component_catalogue.jpg"), samples=24)

    st_wide = render_sherman_megabase_wide(cache, OUT_DIR, samples=64) if (shots is None or 2 in shots) else {}
    st_scale = render_cantilever_scale(cache, OUT_DIR, samples=64) if (shots is None or 3 in shots) else {}
    st_hangar = render_hangar_interior(cache, OUT_DIR, samples=64) if (shots is None or 4 in shots) else {}
    st_warroom = render_warroom_interior(cache, OUT_DIR, samples=64) if (shots is None or 5 in shots) else {}
    st_biomes = render_biome_variants_compare(cache, OUT_DIR, samples=64) if (shots is None or 6 in shots) else {}

    manifest = {
        "kit": "military_v3",
        "component_count": len(cache.meshes),
        "total_unique_tris": total_unique,
        "elapsed_s": round(time.time() - t_all, 2),
        "scenes": {
            "sherman_megabase_vesper": st_wide,
            "cantilever_deck_wyvern_scale": st_scale,
            "navigable_hangar_interior": st_hangar,
            "warroom_overlook_interior": st_warroom,
            "biome_variants_compare": st_biomes,
        },
        "renders": [
            "mc3_mil_1_component_catalogue.jpg",
            "mc3_mil_2_sherman_megabase_wide.jpg",
            "mc3_mil_3_cantilever_deck_wyvern_scale.jpg",
            "mc3_mil_4_navigable_hangar_interior.jpg",
            "mc3_mil_5_warroom_overlook_interior.jpg",
            "mc3_mil_6_biome_variants_compare.jpg",
        ],
    }
    mpath = os.path.join(OUT_DIR, "military_v3_scenes_manifest.json")
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[preview_military_v3] ALL DONE in {manifest['elapsed_s']:.1f}s -> {OUT_DIR}", flush=True)


if __name__ == "__main__":
    main()
