"""AWS 96-Core Cloud Cycles Export & 6-Shot Beauty Render Driver for `homestead_v2`.

ALWAYS run on AWS 96-core worker via Tools/cloud_blender.py (NEVER local Mac Blender!):
    python3 Tools/cloud_blender.py blender Tools/blender/loc_kit/preview_homestead_v2.py \
      --sync-out SourceAssets/generated/loc_kit/homestead_v2

Outputs into SourceAssets/generated/loc_kit/homestead_v2/:
  - colony_ui_screens.png (crisp 1024x512 PIL colonial life-support & hydroponic UI texture)
  - 30 high-poly visual GLBs (<name>.glb) + 30 collision GLBs (<name>_c.glb)
  - homestead_v2_components.json (validated manifest with bounds, sockets, tri counts)
  - homestead_v2_scenes_manifest.json (settlement instancing & render timing telemetry)
  - 6 crisp 1600x900 Cycles beauty JPEGs (samples=64, adaptive sampling + OpenImageDenoise):
      1. hs2_1_component_catalogue.jpg         (labeled 6x5 studio grid of all 30 high-poly sci-fi parts)
      2. hs2_2_pelagos_hydro_arcology_hero.jpg (Pelagos Tidewatch Offshore Hydro-Arcology over sunlit teal swells)
      3. hs2_3_arden_colony_homestead_hero.jpg (Arden Greenhollow Frontier Bio-Colony & twin geodesic bio-domes)
      4. hs2_4_navigable_hab_interior.jpg      (Navigable Lived-In Sci-Fi Hab Interior overlooking ocean + airlock)
      5. hs2_5_navigable_biodome_interior.jpg  (Soaring 7.2m Navigable Geodesic Bio-Dome + 4.5m aeroponic towers)
      6. hs2_6_vesper_arctic_outpost.jpg       (Vesper Timberline Arctic Bio-Outpost in misty polar twilight)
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

from loc_kit import homestead_v2_components as hs2  # noqa: E402
from loc_kit import homestead_v2_composer as comp  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import clear_scene  # noqa: E402

OUT_DIR = hs2.HS2_OUT_DIR

CAT_COLORS: dict[str, tuple[int, int, int]] = {
    "1_foundation_rig": (244, 152, 54),
    "2_hab_biodome":    (52,  214, 232),
    "3_interiors":      (86,  228, 146),
    "4_frontier_tech":  (164, 178, 246),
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
    img = bpy.data.images.new("_tmp_hs2_jpg", width=w, height=h, alpha=False)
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
# 1. Scene, Camera, Lighting & Atmospheric Mist Helpers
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


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 26.0) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("Hs2Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.08
    cam_data.clip_end = 2500.0
    cam_obj = bpy.data.objects.new("Hs2Cam", cam_data)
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
    spot_blend: float = 0.40,
    angle_deg: float = 1.4,
    visible_glossy: bool = True,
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
    if not visible_glossy:
        try:
            lobj.visible_glossy = False
            lobj.visible_transmission = False
        except Exception:
            pass
    collection.objects.link(lobj)
    return lobj


def aim_light(obj: bpy.types.Object, target) -> None:
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def set_gradient_world(
    scene: bpy.types.Scene,
    horizon_col: tuple[float, float, float],
    zenith_col: tuple[float, float, float],
    ground_col: tuple[float, float, float],
    strength: float = 1.0,
    mist_density: float = 0.0,
    mist_color: tuple[float, float, float] = (0.72, 0.84, 0.94),
    mist_radius: float = 160.0,
    mist_anisotropy: float = 0.62,
) -> None:
    world = bpy.data.worlds.new("Hs2World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Use World Normal.Z (exact vertical elevation sin(el) in [-1..+1]: 0.0 = exact horizon, +0.45 = upper sky!)
    geom_w = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*ground_col, 1.0)
    e1 = ramp.color_ramp.elements.new(0.14)
    e1.color = (*horizon_col, 1.0)
    ramp.color_ramp.elements[1].position = 0.92
    ramp.color_ramp.elements[1].color = (*zenith_col, 1.0)

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = -0.05
    map_r.inputs["From Max"].default_value = 0.42
    map_r.inputs["To Min"].default_value = 0.0
    map_r.inputs["To Max"].default_value = 1.0

    # Incoming ray points FROM camera -> sky, so -Incoming.Z is +elevation! (TexCoord.Generated Z on World is also ray.z in Blender,
    # wait: TexCoord.Generated in World gives ray vector (dx, dy, dz) in [-1..+1] directly, where +Z = UP!)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Keep HS2_MistBox huge enough (radius=260m, centered at z=80m) so its top face NEVER clips inside camera frustum!
    if mist_density > 1e-6:
        scene.cycles.volume_step_rate = 5.0
        scene.cycles.volume_max_steps = 16
        mat = bpy.data.materials.new("HS2_HomogeneousMist")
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
        bmesh.ops.create_cube(bm, size=max(mist_radius, 240.0) * 2.0)
        mesh = bpy.data.meshes.new("HS2_MistBox")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mat)
        vobj = bpy.data.objects.new("HS2_MistBox", mesh)
        vobj.location = Vector((0.0, 12.0, 90.0))
        scene.collection.objects.link(vobj)


# ==============================================================================================
# 2. Cinematic Lighting Rigs for Exteriors & Navigable Interiors
# ==============================================================================================

def add_hab_and_biodome_practical_lights(
    col: bpy.types.Collection,
    origin: tuple[float, float, float],
    *,
    exterior_boost: float = 1.0,
) -> None:
    """Adds warm cozy hab practicals + glowing emerald/full-spectrum bio-dome lighting (ZERO glossy white light-orb glare!)."""
    ox, oy, oz = origin
    # Warm 3000K lived-in hab ceiling glow (visible_glossy=False eliminates artificial white discs in glass!)
    for lx in (-11.8, -7.8, -4.0):
        add_light(
            col, f"HabWarm_{lx:.0f}", "AREA", (ox + lx, oy, oz + 3.25),
            energy=240.0 * exterior_boost, color=(1.0, 0.76, 0.40), size=2.4, size_y=3.2, visible_glossy=False,
        )
    # Focused cozy accent pools inside the hab: sleeping pod reading cove, galley, colony holo-table, life-support console
    add_light(col, "HabBunkWarm", "POINT", (ox - 11.8, oy + 2.75, oz + 2.15), energy=120.0, color=(1.0, 0.72, 0.36), size=0.30, visible_glossy=False)
    add_light(col, "HabGalleyWarm", "POINT", (ox - 11.8, oy - 2.65, oz + 2.05), energy=130.0, color=(1.0, 0.78, 0.46), size=0.30, visible_glossy=False)
    add_light(col, "HabHoloTableCyan", "POINT", (ox - 6.2, oy + 0.55, oz + 1.25), energy=85.0, color=(0.18, 0.90, 1.0), size=0.30, visible_glossy=False)
    add_light(col, "HabConsoleCyan", "POINT", (ox - 4.3, oy - 1.85, oz + 1.65), energy=95.0, color=(0.24, 0.92, 1.0), size=0.25, visible_glossy=False)

    # Soaring Geodesic Bio-Dome full-spectrum grow-lights & warm misting glow (visible_glossy=False for crystal-clear dome glass!)
    for dx in (0.5, 4.5, 8.5, 12.0):
        add_light(
            col, f"BioGrow_{dx:.0f}", "AREA", (ox + dx, oy, oz + 6.45),
            energy=420.0 * exterior_boost, color=(0.86, 1.0, 0.88), size=2.6, size_y=3.2, visible_glossy=False,
        )
        add_light(
            col, f"BioWarmFill_{dx:.0f}", "POINT", (ox + dx, oy, oz + 2.35),
            energy=180.0 * exterior_boost, color=(1.0, 0.88, 0.62), size=0.55, visible_glossy=False,
        )


def setup_pelagos_lighting(scene: bpy.types.Scene, col: bpy.types.Collection, hab_origin: tuple[float, float, float]) -> None:
    """Dramatic golden/blue-hour coastal sunset raking across the offshore hydro-arcology & shimmering ocean."""
    set_gradient_world(
        scene,
        horizon_col=(0.98, 0.56, 0.24),
        zenith_col=(0.035, 0.12, 0.28),
        ground_col=(0.015, 0.06, 0.10),
        strength=0.68,
        mist_density=0.0011,
        mist_color=(0.76, 0.84, 0.92),
        mist_radius=175.0,
        mist_anisotropy=0.64,
    )
    # Low golden-hour sun raking diagonally from West-South-West across the titanium ribs & ocean swells!
    sun = add_light(col, "PelagosSun", "SUN", (0, 0, 80), energy=5.4, color=(1.0, 0.78, 0.48), angle_deg=1.4)
    aim_light(sun, (58.0, 36.0, 11.5))

    # Subtle glowing turquoise underwater/splash-zone hydro-intake lights reflecting off the ocean swells!
    for idx, (hx, hy) in enumerate(((16.5, -15.5), (-8.8, -14.8), (24.8, 0.0), (-14.5, -6.5))):
        add_light(col, f"HydroGlow_{idx}", "POINT", (hx, hy, -5.85), energy=3600.0, color=(0.06, 0.90, 1.0), size=1.2)
    # Warm amber dock & landing pad approach lights
    sp_pad = add_light(col, "PadFlood", "SPOT", (-12.0, -24.0, 12.5), energy=26000.0, color=(0.78, 0.92, 1.0), size=0.8, spot_deg=86.0, spot_blend=0.45)
    aim_light(sp_pad, (-20.0, -10.0, 0.0))
    add_light(col, "DockWarmGlow", "POINT", (6.5, -18.5, -1.8), energy=2600.0, color=(1.0, 0.70, 0.34), size=0.8)
    add_light(col, "DeckCourtyardWarm", "POINT", (2.0, -5.0, 3.8), energy=3200.0, color=(1.0, 0.78, 0.44), size=1.0)
    add_hab_and_biodome_practical_lights(col, hab_origin, exterior_boost=2.4)


def setup_arden_lighting(scene: bpy.types.Scene, col: bpy.types.Collection, hab_origin: tuple[float, float, float]) -> None:
    """Warm cinematic golden-hour frontier sunlight over terraced green-ochre alien hills."""
    set_gradient_world(
        scene,
        horizon_col=(0.98, 0.64, 0.30),
        zenith_col=(0.08, 0.24, 0.50),
        ground_col=(0.14, 0.16, 0.10),
        strength=0.72,
        mist_density=0.0010,
        mist_color=(0.96, 0.80, 0.60),
        mist_radius=175.0,
        mist_anisotropy=0.62,
    )
    sun = add_light(col, "ArdenSun", "SUN", (0, 0, 80), energy=6.2, color=(1.0, 0.82, 0.54), angle_deg=1.3)
    aim_light(sun, (54.0, 34.0, 14.5))

    # Glowing interior lights inside BOTH soaring Geodesic Bio-Domes + Pad flood + Holo-Beacon pools
    add_hab_and_biodome_practical_lights(col, hab_origin, exterior_boost=2.2)
    for dx in (8.0, 12.0, 16.0):
        add_light(col, f"LowerBioGlow_{dx:.0f}", "POINT", (dx, -4.0, 3.2), energy=1000.0, color=(0.82, 1.0, 0.82), size=0.8, visible_glossy=False)
    add_light(col, "PadSpotArden", "SPOT", (-8.0, -22.0, 12.0), energy=22000.0, color=(0.84, 0.94, 1.0), size=0.8, spot_deg=84.0)
    aim_light(col.objects["PadSpotArden"], (-16.0, -8.0, 0.0))
    add_light(col, "BeaconCyanPool", "POINT", (-6.5, -10.5, 4.2), energy=1800.0, color=(0.14, 0.90, 1.0), size=0.6)


def setup_vesper_lighting(scene: bpy.types.Scene, col: bpy.types.Collection, hab_origin: tuple[float, float, float]) -> None:
    """Dramatic blue-hour arctic twilight + volumetric snow mist + blazing warm golden winter bio-dome sanctuary!"""
    set_gradient_world(
        scene,
        horizon_col=(0.76, 0.42, 0.22),
        zenith_col=(0.015, 0.045, 0.16),
        ground_col=(0.08, 0.13, 0.22),
        strength=0.46,
        mist_density=0.0014,
        mist_color=(0.60, 0.78, 0.96),
        mist_radius=175.0,
        mist_anisotropy=0.65,
    )
    # Crisp low polar rim sun catching snowy composite drop-hab ridges & mountain peaks!
    sun = add_light(col, "VesperPolarSun", "SUN", (0, 0, 80), energy=4.4, color=(1.0, 0.72, 0.42), angle_deg=1.6)
    aim_light(sun, (62.0, 32.0, 9.5))

    # Blazing warm 2900K amber sanctuary glow inside Hab, Lower Pod, and Heated Winter Bio-Dome!
    add_hab_and_biodome_practical_lights(col, hab_origin, exterior_boost=3.0)
    ox, oy, oz = hab_origin
    for dx in (1.0, 6.0, 11.0):
        add_light(col, f"WinterDomeGold_{dx:.0f}", "POINT", (ox + dx, oy, oz + 2.8), energy=2000.0, color=(1.0, 0.74, 0.34), size=0.9, visible_glossy=False)
    add_light(col, "LowerHabAmber", "POINT", (8.0, -4.0, 2.2), energy=2000.0, color=(1.0, 0.70, 0.30), size=0.7, visible_glossy=False)
    # Piercing cyan holo-beacon glows casting icy blue reflections across snowdrifts!
    add_light(col, "VesperBeacon1", "POINT", (-6.0, -9.8, 4.3), energy=3600.0, color=(0.12, 0.90, 1.0), size=0.6)
    add_light(col, "VesperBeacon2", "POINT", (14.8, 1.5, 7.8), energy=3200.0, color=(0.12, 0.90, 1.0), size=0.6)
    sp_pad = add_light(col, "VesperPadSpot", "SPOT", (-8.0, -22.0, 12.0), energy=24000.0, color=(0.68, 0.88, 1.0), size=0.8, spot_deg=86.0)
    aim_light(sp_pad, (-15.5, -7.5, 0.0))


# ==============================================================================================
# 3. Render 1: 1600x900 Labeled Studio Component Catalogue (All 30 High-Poly Sci-Fi Parts!)
# ==============================================================================================

def render_component_catalogue(
    cache: comp.Hs2ComponentCache,
    out_path: str,
    samples: int = 24,
) -> None:
    print("[preview_homestead_v2] Rendering Render 1: 30-part High-Poly Sci-Fi Component Catalogue...", flush=True)
    t0 = time.time()
    cols, rows = 6, 5
    sheet_w, sheet_h = 1600, 900
    header_h = 54
    pad = 6
    cell_w = (sheet_w - pad * (cols + 1)) // cols
    cell_h = (sheet_h - header_h - pad * (rows + 1)) // rows
    label_h = 26
    thumb_w = cell_w
    thumb_h = cell_h - label_h

    canvas = np.full((sheet_h, sheet_w, 3), (15, 19, 25), dtype=np.uint8)
    canvas[:header_h, :] = (10, 14, 20)
    canvas[header_h - 2:header_h, :] = (52, 214, 232)
    total_tris = sum(cache.tris.values())
    hs2.draw_txt(canvas, "HOMESTEAD_V2 KIT - 30 HIGH-POLY SCI-FI FRONTIER & HYDRO-ARCOLOGY PARTS (4.0M X 3.6M)", 16, 12, 2, (244, 246, 250))
    hs2.draw_txt(canvas, f"TOTAL: {total_tris:,} TRIS  |  RIG/FOUNDATIONS + DROP-HABS/BIODOMES + NAVIGABLE INTERIORS + FRONTIER TECH", 16, 36, 1, (176, 196, 214))

    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    configure_render(sc, width=thumb_w, height=thumb_h, samples=samples, exposure=0.14)
    set_gradient_world(sc, (0.09, 0.12, 0.17), (0.14, 0.18, 0.25), (0.05, 0.07, 0.09), strength=0.92)

    lcol = bpy.data.collections.new("StudioLights")
    sc.collection.children.link(lcol)
    k1 = add_light(lcol, "Key", "AREA", (12, -14, 14), energy=3600.0, color=(1.0, 0.94, 0.86), size=6.0)
    k2 = add_light(lcol, "Fill", "AREA", (-14, -8, 9), energy=1600.0, color=(0.74, 0.88, 1.0), size=7.0)
    k3 = add_light(lcol, "Rim", "AREA", (0, 14, 11), energy=2200.0, color=(0.98, 0.80, 0.56), size=5.0)

    part_names = list(hs2.HS2_COMPONENTS.keys())
    with tempfile.TemporaryDirectory() as tmpdir:
        for idx, pname in enumerate(part_names):
            r = idx // cols
            c = idx % cols
            obj_col = bpy.data.collections.new(f"Cat_{pname}")
            sc.collection.children.link(obj_col)
            obj = cache.place(obj_col, pname, (0.0, 0.0, 0.0), biome="pelagos")

            meta = cache.meta[pname]
            bmin = Vector(meta["bounds_min"])
            bmax = Vector(meta["bounds_max"])
            center = (bmin + bmax) * 0.5
            extent = bmax - bmin
            radius = max(0.75, extent.length * 0.52)

            if pname == "hs2_scifi_pad_16m":
                cam_dir = Vector((0.60, -0.96, 1.18)).normalized()
            elif pname in ("hs2_arcology_deck_8m", "hs2_int_deck_floor_4m", "hs2_int_colony_hub_table", "hs2_cargo_drone_pad"):
                cam_dir = Vector((0.76, -1.04, 0.92)).normalized()
            elif pname in ("hs2_hab_rib_shell_4m", "hs2_hab_airlock_portal_4m", "hs2_hab_viewport_bay_4m", "hs2_hab_endcap_bulkhead_4m"):
                cam_dir = Vector((0.68, +1.22, 0.42)).normalized()  # Show rich exterior +Y face!
            elif pname in ("hs2_biodome_portal_8m", "hs2_int_curved_rib_frame"):
                cam_dir = Vector((1.15, -0.78, 0.42)).normalized()
            elif pname in ("hs2_ocean_stilt_leg_16m", "hs2_hydro_intake_pylon", "hs2_atmo_wind_spire", "hs2_int_aeroponic_tower"):
                cam_dir = Vector((0.75, -1.25, 0.26)).normalized()
            else:
                cam_dir = Vector((0.72, -1.20, 0.46)).normalized()

            dist = radius * (2.22 if pname in ("hs2_ocean_stilt_leg_16m", "hs2_hydro_intake_pylon", "hs2_atmo_wind_spire", "hs2_holo_beacon_totem") else 1.98)
            eye = center + cam_dir * dist
            cam_obj = set_camera(sc, eye, center, lens=36.0)

            k1.location = center + Vector((1.8, -2.0, 2.2)) * radius * (-1.0 if cam_dir.y > 0 else 1.0)
            aim_light(k1, center)
            k1.data.energy = 115.0 * (radius ** 2)
            k2.location = center + Vector((-2.2, -1.2, 1.4)) * radius * (-1.0 if cam_dir.y > 0 else 1.0)
            aim_light(k2, center)
            k2.data.energy = 55.0 * (radius ** 2)
            k3.location = center + Vector((0.0, 2.2, 1.8)) * radius * (-1.0 if cam_dir.y > 0 else 1.0)
            aim_light(k3, center)
            k3.data.energy = 75.0 * (radius ** 2)

            tmp_jpg = os.path.join(tmpdir, f"{pname}.jpg")
            sc.render.filepath = tmp_jpg
            bpy.ops.render.render(write_still=True)
            thumb = read_image_u8(tmp_jpg)

            x0 = pad + c * (cell_w + pad)
            y0 = header_h + pad + r * (cell_h + pad)
            canvas[y0:y0 + thumb_h, x0:x0 + thumb_w] = thumb[:thumb_h, :thumb_w]
            cat_col = CAT_COLORS.get(meta["category"], (200, 200, 200))
            canvas[y0 + thumb_h:y0 + cell_h, x0:x0 + cell_w] = (20, 24, 32)
            canvas[y0 + thumb_h:y0 + thumb_h + 3, x0:x0 + cell_w] = cat_col
            hs2.draw_txt(canvas, meta["label"][:22], x0 + 6, y0 + thumb_h + 6, 1, (238, 242, 248))
            hs2.draw_txt(canvas, f"{meta['triangles']:,} TRIS", x0 + 6, y0 + thumb_h + 16, 1, cat_col)

            # Remove temporary objects cleanly
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.collections.remove(obj_col)
            bpy.data.objects.remove(cam_obj, do_unlink=True)

    save_rgb_jpeg(out_path, canvas, quality=93)
    print(f"[preview_homestead_v2] Saved Render 1 ({out_path}) in {time.time() - t0:.1f}s", flush=True)


# ==============================================================================================
# 4. Main Export & 6-Shot Beauty Render Pipeline
# ==============================================================================================

def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--cat-samples", type=int, default=24)
    parser.add_argument("--skip-export", action="store_true")
    parser.add_argument("--only", type=str, default="", help="Comma-separated render indices 1..6")
    args = parser.parse_args(argv)

    wanted = {int(s.strip()) for s in args.only.split(",") if s.strip()} if args.only else {1, 2, 3, 4, 5, 6}
    os.makedirs(OUT_DIR, exist_ok=True)
    hs2.ensure_colony_ui_texture(os.path.join(OUT_DIR, "colony_ui_screens.png"), force=True)

    t_start = time.time()
    manifest_summary: dict[str, Any] = {"renders": {}, "scenes": {}}

    # Step 0: Export all 30 visual GLBs + 30 collision GLBs + homestead_v2_components.json
    if not args.skip_export:
        comp_manifest = hs2.export_all_hs2_components(out_dir=OUT_DIR, biome="pelagos")
        manifest_summary["component_count"] = comp_manifest["component_count"]
        manifest_summary["total_unique_tris"] = comp_manifest["total_triangles"]

    # Build cached prototypes once for all renders
    clear_scene()
    cache = comp.Hs2ComponentCache(base_biome="pelagos")
    cache.ensure_all()

    sc = bpy.context.scene

    # ---- RENDER 1: 30-Part Studio Component Catalogue ----
    if 1 in wanted:
        r1 = os.path.join(OUT_DIR, "hs2_1_component_catalogue.jpg")
        render_component_catalogue(cache, r1, samples=args.cat_samples)
        manifest_summary["renders"]["1"] = r1

    # ---- RENDER 2 & RENDER 4: Pelagos Tidewatch Offshore Hydro-Arcology + Navigable Hab Interior ----
    if 2 in wanted or 4 in wanted:
        clear_scene_keep_cache(sc)
        pcol = bpy.data.collections.new("PelagosArcology")
        sc.collection.children.link(pcol)
        pinfo = comp.compose_pelagos_arcology(cache, pcol)
        manifest_summary["scenes"]["pelagos"] = pinfo
        hab_o = pinfo["hab_origin"]  # (4.0, 4.0, 0.0)

        if 2 in wanted:
            print("[preview_homestead_v2] Rendering Render 2: Pelagos Tidewatch Offshore Hydro-Arcology Hero...", flush=True)
            t0 = time.time()
            lcol = bpy.data.collections.new("PelagosLights")
            sc.collection.children.link(lcol)
            setup_pelagos_lighting(sc, lcol, hab_o)
            # Also illuminate the East Elevated Bio-Dome Platform softly for grand arcology depth!
            add_light(lcol, "EastBioGlow", "POINT", (46.0, 10.0, 6.2), energy=2600.0, color=(0.86, 1.0, 0.88), size=1.0, visible_glossy=False)
            configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.06)
            set_camera(sc, eye=(-28.0, -56.0, 9.8), target=(8.0, 3.0, 3.8), lens=24.0)
            r2 = os.path.join(OUT_DIR, "hs2_2_pelagos_hydro_arcology_hero.jpg")
            sc.render.filepath = r2
            bpy.ops.render.render(write_still=True)
            manifest_summary["renders"]["2"] = r2
            print(f"[preview_homestead_v2] Saved Render 2 in {time.time() - t0:.1f}s", flush=True)
            # Clean lighting for interior shot
            for o in list(lcol.objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(lcol)
            mist_box = bpy.data.objects.get("HS2_MistBox")
            if mist_box is not None:
                bpy.data.objects.remove(mist_box, do_unlink=True)

        if 4 in wanted:
            print("[preview_homestead_v2] Rendering Render 4: Navigable Lived-In Sci-Fi Hab Interior...", flush=True)
            t0 = time.time()
            lcol = bpy.data.collections.new("HabIntLights")
            sc.collection.children.link(lcol)
            # Crisp sunlit golden coastal sky visible right through the wide panoramic canted viewports!
            set_gradient_world(
                sc,
                horizon_col=(0.98, 0.66, 0.34),
                zenith_col=(0.08, 0.24, 0.48),
                ground_col=(0.02, 0.09, 0.14),
                strength=0.82,
            )
            sun = add_light(lcol, "HabIntSun", "SUN", (0, 0, 80), energy=6.0, color=(1.0, 0.84, 0.58), angle_deg=1.4)
            aim_light(sun, (28.0, -34.0, 14.0))  # Streams warm ocean sun diagonally through North panoramic viewports!
            add_hab_and_biodome_practical_lights(lcol, hab_o, exterior_boost=1.05)
            # Extra focused warm rim on the living alcove & galley + gentle cool fill near the holo-table
            add_light(lcol, "HabCoveFill", "AREA", (hab_o[0] - 8.5, hab_o[1] + 0.8, hab_o[2] + 3.15), energy=260.0, color=(1.0, 0.82, 0.56), size=2.4, size_y=2.8)
            add_light(lcol, "BioPortalDaylight", "SPOT", (hab_o[0] + 4.5, hab_o[1] + 0.5, hab_o[2] + 4.2), energy=14000.0, color=(0.92, 1.0, 0.90), size=1.0, spot_deg=72.0)
            aim_light(lcol.objects["BioPortalDaylight"], (hab_o[0] - 2.0, hab_o[1] + 0.0, hab_o[2] + 1.2))

            configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.14)
            # Eye-level unobstructed moody Star Citizen / Firefly lived-in hab interior framing:
            # Sleeping pod alcove + matte bedding (left), Synthetic Galley & Water-Recycler (right),
            # Timber-Inlaid Holo-Table + 4 Matte Chairs (center), Wide Canted Ocean Viewports (left-mid),
            # 3-Screen PIL Life-Support Workstation (right-mid), Open Airlock into Glowing Geodesic Bio-Dome (center-back)!
            eye_int = (hab_o[0] - 13.55, hab_o[1] - 0.10, hab_o[2] + 1.62)
            tgt_int = (hab_o[0] - 1.80,  hab_o[1] + 0.30, hab_o[2] + 1.40)
            set_camera(sc, eye=eye_int, target=tgt_int, lens=18.0)
            r4 = os.path.join(OUT_DIR, "hs2_4_navigable_hab_interior.jpg")
            sc.render.filepath = r4
            bpy.ops.render.render(write_still=True)
            manifest_summary["renders"]["4"] = r4
            print(f"[preview_homestead_v2] Saved Render 4 in {time.time() - t0:.1f}s", flush=True)

    # ---- RENDER 3 & RENDER 5: Arden Greenhollow Frontier Bio-Colony + Soaring Geodesic Bio-Dome Interior ----
    if 3 in wanted or 5 in wanted:
        clear_scene_keep_cache(sc)
        acol = bpy.data.collections.new("ArdenColony")
        sc.collection.children.link(acol)
        ainfo = comp.compose_arden_colony(cache, acol)
        manifest_summary["scenes"]["arden"] = ainfo
        hab_o = ainfo["hab_origin"]  # (6.0, 10.0, 3.6)

        if 3 in wanted:
            print("[preview_homestead_v2] Rendering Render 3: Arden Greenhollow Frontier Bio-Colony Hero...", flush=True)
            t0 = time.time()
            lcol = bpy.data.collections.new("ArdenLights")
            sc.collection.children.link(lcol)
            setup_arden_lighting(sc, lcol, hab_o)
            add_light(lcol, "EastValleyBio", "POINT", (50.0, 16.0, 6.2), energy=2600.0, color=(0.86, 1.0, 0.88), size=1.0, visible_glossy=False)
            configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.06)
            set_camera(sc, eye=(-22.0, -49.0, 11.2), target=(8.0, 6.0, 6.2), lens=24.0)
            r3 = os.path.join(OUT_DIR, "hs2_3_arden_colony_homestead_hero.jpg")
            sc.render.filepath = r3
            bpy.ops.render.render(write_still=True)
            manifest_summary["renders"]["3"] = r3
            print(f"[preview_homestead_v2] Saved Render 3 in {time.time() - t0:.1f}s", flush=True)
            for o in list(lcol.objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(lcol)
            mist_box = bpy.data.objects.get("HS2_MistBox")
            if mist_box is not None:
                bpy.data.objects.remove(mist_box, do_unlink=True)

        if 5 in wanted:
            print("[preview_homestead_v2] Rendering Render 5: Soaring 7.2m Navigable Geodesic Bio-Dome Interior...", flush=True)
            t0 = time.time()
            lcol = bpy.data.collections.new("BioIntLights")
            sc.collection.children.link(lcol)
            set_gradient_world(
                sc,
                horizon_col=(0.98, 0.72, 0.40),
                zenith_col=(0.10, 0.28, 0.56),
                ground_col=(0.16, 0.20, 0.12),
                strength=0.88,
            )
            # Golden sunlit rays slicing dramatically across the geodesic glass vault & lush emerald aeroponic towers!
            sun = add_light(lcol, "BioSun", "SUN", (0, 0, 80), energy=6.8, color=(1.0, 0.86, 0.62), angle_deg=1.3)
            aim_light(sun, (42.0, -32.0, 18.0))
            add_hab_and_biodome_practical_lights(lcol, hab_o, exterior_boost=1.15)
            # Subtle mist/grow-light uplight pools accentuating the vertical emerald foliage columns (visible_glossy=False!)
            for tx in (0.2, 3.8, 7.4, 11.0):
                add_light(lcol, f"AeroGlowN_{tx:.0f}", "POINT", (hab_o[0] + tx, hab_o[1] + 1.45, hab_o[2] + 2.45), energy=120.0, color=(0.82, 1.0, 0.86), size=0.45, visible_glossy=False)
                add_light(lcol, f"AeroGlowS_{tx:.0f}", "POINT", (hab_o[0] + tx, hab_o[1] - 1.45, hab_o[2] + 2.45), energy=120.0, color=(0.82, 1.0, 0.86), size=0.45, visible_glossy=False)

            configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.14)
            # Sweeping wide architectural shot right inside the open bio-dome portal looking down the soaring 7.2m glass dome!
            eye_bio = (hab_o[0] - 1.15, hab_o[1] - 0.35, hab_o[2] + 1.85)
            tgt_bio = (hab_o[0] + 12.2, hab_o[1] + 0.25, hab_o[2] + 2.75)
            set_camera(sc, eye=eye_bio, target=tgt_bio, lens=19.0)
            r5 = os.path.join(OUT_DIR, "hs2_5_navigable_biodome_interior.jpg")
            sc.render.filepath = r5
            bpy.ops.render.render(write_still=True)
            manifest_summary["renders"]["5"] = r5
            print(f"[preview_homestead_v2] Saved Render 5 in {time.time() - t0:.1f}s", flush=True)

    # ---- RENDER 6: Vesper Timberline Arctic Bio-Outpost in Blue-Hour Twilight ----
    if 6 in wanted:
        print("[preview_homestead_v2] Rendering Render 6: Vesper Timberline Arctic Bio-Outpost...", flush=True)
        t0 = time.time()
        clear_scene_keep_cache(sc)
        vcol = bpy.data.collections.new("VesperOutpost")
        sc.collection.children.link(vcol)
        vinfo = comp.compose_vesper_outpost(cache, vcol)
        manifest_summary["scenes"]["vesper"] = vinfo

        lcol = bpy.data.collections.new("VesperLights")
        sc.collection.children.link(lcol)
        setup_vesper_lighting(sc, lcol, vinfo["hab_origin"])
        add_light(lcol, "EastArcticBio", "POINT", (42.0, 15.0, 6.2), energy=2800.0, color=(1.0, 0.74, 0.34), size=1.0, visible_glossy=False)
        configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.10)
        set_camera(sc, eye=(-20.0, -45.5, 10.6), target=(6.5, 6.5, 6.0), lens=24.0)
        r6 = os.path.join(OUT_DIR, "hs2_6_vesper_arctic_outpost.jpg")
        sc.render.filepath = r6
        bpy.ops.render.render(write_still=True)
        manifest_summary["renders"]["6"] = r6
        print(f"[preview_homestead_v2] Saved Render 6 in {time.time() - t0:.1f}s", flush=True)

    manifest_summary["total_elapsed_sec"] = round(time.time() - t_start, 2)
    summary_path = os.path.join(OUT_DIR, "homestead_v2_scenes_manifest.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(manifest_summary, f, indent=2)
    print(f"[preview_homestead_v2] ALL DONE in {manifest_summary['total_elapsed_sec']}s -> {summary_path}", flush=True)


if __name__ == "__main__":
    main()
