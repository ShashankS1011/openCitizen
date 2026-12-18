"""Builds, exports, and renders the AAA High-Poly Core Megacity v2 & Epic-Guide Interiors Kit (`megacity_v2`).

Usage (ALWAYS run on AWS 96-core worker via Tools/cloud_blender.py — NEVER local Mac Blender!):
    python3 Tools/cloud_blender.py blender Tools/blender/loc_kit/preview_megacity_v2.py \
      --sync-out SourceAssets/generated/loc_kit/megacity_v2

Outputs into SourceAssets/generated/loc_kit/megacity_v2/:
  - 30 visual GLBs (<name>.glb) + 30 collision GLBs (<name>_c.glb)
  - megacity_v2_components.json (sockets, bounds, tri counts, materials, portal clearances)
  - megacity_v2_scenes_manifest.json (instance & tri counts across all composed scenes)
  - 6 crisp 1600x900 Cycles renders (samples=64, adaptive sampling + OpenImageDenoise):
      1. mc_1_component_catalogue.jpg
      2. mc_2_vesper_highspire_hero.jpg
      3. mc_3_undercity_neon_alley.jpg
      4. mc_4_epic_scifi_corridor.jpg
      5. mc_5_starport_atrium_interior.jpg
      6. mc_6_kharis_desert_megacity.jpg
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

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit import megacity_v2_components as mc  # noqa: E402
from loc_kit import megacity_v2_composer as comp  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import clear_scene  # noqa: E402

OUT_DIR = mc.MC_OUT_DIR

CAT_COLORS: dict[str, tuple[int, int, int]] = {
    "1_undercity":         (242, 118, 52),
    "2_mid_plaza_transit": (58,  204, 238),
    "3_upper_towers":      (132, 184, 246),
    "4_scifi_interiors":   (98,  226, 152),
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
    img = bpy.data.images.new("_tmp_mc_jpg", width=w, height=h, alpha=False)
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
# Scene, Camera & Lighting Helpers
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


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 26.0) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("McCam")
    cam_data.lens = lens
    cam_data.clip_start = 0.08
    cam_data.clip_end = 3000.0
    cam_obj = bpy.data.objects.new("McCam", cam_data)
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


def set_gradient_world(
    scene: bpy.types.Scene,
    horizon_col: tuple[float, float, float],
    zenith_col: tuple[float, float, float],
    ground_col: tuple[float, float, float],
    strength: float = 1.0,
    mist_density: float = 0.0,
    mist_color: tuple[float, float, float] = (0.65, 0.78, 0.92),
    mist_radius: float = 140.0,
    mist_anisotropy: float = 0.62,
) -> None:
    world = bpy.data.worlds.new("McWorld")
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
    e1 = ramp.color_ramp.elements.new(0.48)
    e1.color = (*horizon_col, 1.0)
    ramp.color_ramp.elements[1].position = 0.86
    ramp.color_ramp.elements[1].color = (*zenith_col, 1.0)

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = -0.35
    map_r.inputs["From Max"].default_value = 0.72
    map_r.inputs["To Min"].default_value = 0.0
    map_r.inputs["To Max"].default_value = 1.0

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Fast analytical homogeneous volumetric mist box enclosing the scene (10x faster than world ray-marching!)
    if mist_density > 1e-6:
        import bmesh as _bm_mod
        scene.cycles.volume_step_rate = 5.0
        scene.cycles.volume_max_steps = 16
        mat = bpy.data.materials.new("MC_HomogeneousMist")
        mat.use_nodes = True
        mnt = mat.node_tree
        mnt.nodes.clear()
        mout = mnt.nodes.new("ShaderNodeOutputMaterial")
        vol = mnt.nodes.new("ShaderNodeVolumeScatter")
        vol.inputs["Color"].default_value = (*mist_color, 1.0)
        vol.inputs["Density"].default_value = float(mist_density)
        vol.inputs["Anisotropy"].default_value = float(mist_anisotropy)
        mnt.links.new(vol.outputs["Volume"], mout.inputs["Volume"])
        bm = _bm_mod.new()
        _bm_mod.ops.create_cube(bm, size=mist_radius * 2.0)
        mesh = bpy.data.meshes.new("MC_MistVolumeBox")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mat)
        vobj = bpy.data.objects.new("MC_MistVolumeBox", mesh)
        vobj.location = Vector((0.0, 10.0, mist_radius * 0.45))
        scene.collection.objects.link(vobj)


# ---------------------------------------------------------------------------
# Lighting Setups for All Megacity & Interior Showcases
# ---------------------------------------------------------------------------
def setup_megacity_exterior_lighting(scene: bpy.types.Scene, col: bpy.types.Collection, biome: str) -> None:
    if biome == "vesper":
        # Moody Blade-Runner / New-Babbage Blue-Hour Polar Twilight + Volumetric Alpine Mist!
        set_gradient_world(
            scene,
            horizon_col=(0.74, 0.36, 0.16),
            zenith_col=(0.012, 0.036, 0.13),
            ground_col=(0.06, 0.10, 0.18),
            strength=0.44,
            mist_density=0.0014,
            mist_color=(0.56, 0.74, 0.94),
            mist_radius=175.0,
            mist_anisotropy=0.65,
        )
        sun = add_light(col, "VesperSun", "SUN", (0, 0, 80), energy=4.2, color=(1.0, 0.68, 0.38), angle_deg=1.6)
        aim_light(sun, (58.0, 34.0, 9.5))
        # Crisp cinematic spotlights pooling on Skyport PAD 01, Grand Lobby Portal & Citadel Halo!
        sp_pad = add_light(col, "SkyportFlood", "SPOT", (-14.0, -28.0, 12.0), energy=36000.0, color=(0.76, 0.92, 1.0), size=0.6, spot_deg=86.0, spot_blend=0.45)
        aim_light(sp_pad, (-24.5, -16.0, 0.0))
        sp_lob = add_light(col, "LobbyPortalWash", "SPOT", (0.0, -7.5, 6.8), energy=22000.0, color=(1.0, 0.80, 0.54), size=0.8, spot_deg=85.0, spot_blend=0.50)
        aim_light(sp_lob, (0.0, +4.0, 1.8))
        add_light(col, "PlazaCyanBounceL", "POINT", (-8.0, -14.0, 3.2), energy=3400.0, color=(0.18, 0.84, 1.0), size=0.8)
        add_light(col, "PlazaWarmBounceR", "POINT", (+8.0, -14.0, 3.2), energy=3400.0, color=(1.0, 0.72, 0.38), size=0.8)
        add_light(col, "CitadelHaloGlow", "POINT", (0.0, +42.0, 64.0), energy=65000.0, color=(0.18, 0.86, 1.0), size=4.0)
    else:
        # Dramatic Dune / Blade-Runner-2049 Golden-Dust Desert Sunset + Warm Atmospheric Haze!
        set_gradient_world(
            scene,
            horizon_col=(0.98, 0.52, 0.18),
            zenith_col=(0.06, 0.16, 0.38),
            ground_col=(0.36, 0.18, 0.08),
            strength=0.56,
            mist_density=0.0018,
            mist_color=(0.98, 0.68, 0.36),
            mist_radius=175.0,
            mist_anisotropy=0.68,
        )
        sun = add_light(col, "KharisSun", "SUN", (0, 0, 80), energy=5.8, color=(1.0, 0.78, 0.46), angle_deg=1.4)
        aim_light(sun, (54.0, 32.0, 12.5))
        sp_pad = add_light(col, "KharisPadSpot", "SPOT", (-14.0, -28.0, 12.0), energy=32000.0, color=(0.24, 0.92, 0.88), size=0.6, spot_deg=86.0, spot_blend=0.45)
        aim_light(sp_pad, (-24.5, -16.0, 0.0))
        sp_lob = add_light(col, "KharisLobbyWarm", "SPOT", (0.0, -7.0, 6.8), energy=20000.0, color=(1.0, 0.76, 0.42), size=0.8, spot_deg=85.0, spot_blend=0.50)
        aim_light(sp_lob, (0.0, +4.0, 1.8))
        add_light(col, "KharisHaloGlow", "POINT", (0.0, +42.0, 64.0), energy=55000.0, color=(0.18, 0.90, 0.84), size=4.0)


def setup_atrium_interior_lights(col: bpy.types.Collection, biome: str = "vesper") -> None:
    """Dramatic cathedral-scale chiaroscuro inside the navigable Starport Lobby Atrium."""
    b = mc.MC_BIOMES[biome]
    warm = b["warm_color"]
    cyan = b["cyan_color"]

    # Golden polar sunbeam slashing dramatically through the double-height South & North Glass Portals!
    sp_sun = add_light(col, "PortalDaylight", "SPOT", (-2.6, 0.6, 5.6), energy=34000.0, color=(1.0, 0.78, 0.48), size=0.85, spot_deg=64.0, spot_blend=0.35)
    aim_light(sp_sun, (0.8, 14.5, 0.2))
    # Cool blue-hour skylight pooling subtly through the vaulted overhead skylight coffers (moody contrast!)
    for iy, ay in enumerate((7.0, 12.0, 17.0)):
        add_light(col, f"AtriumSkylight_{iy}", "AREA", (0.0, ay, 6.80), energy=420.0, color=(0.54, 0.78, 1.0), size=2.2, size_y=3.0)
    # Warm indirect cove lights grazing the architectural wood slats & dark anodized arch ribs!
    for iy, ay in enumerate((7.5, 12.0, 16.5)):
        add_light(col, f"AtriumCoveW_{iy}", "AREA", (-2.4, ay, 5.65), energy=260.0, color=warm, rot_deg=(0, -35, 0), size=0.45, size_y=3.0)
        add_light(col, f"AtriumCoveE_{iy}", "AREA", (+2.4, ay, 5.65), energy=260.0, color=warm, rot_deg=(0, +35, 0), size=0.45, size_y=3.0)
    # Focused pools on Lounge Pod, Mezzanine Stair & Check-In Reception Desk!
    add_light(col, "LoungeWarmPool", "SPOT", (-1.45, 7.6, 3.6), energy=1400.0, color=warm, size=0.35, spot_deg=68.0, spot_blend=0.50)
    aim_light(col.objects["LoungeWarmPool"], (-1.55, 8.6, 0.4))
    add_light(col, "MezzStairGlow", "POINT", (+2.10, 12.0, 4.45), energy=320.0, color=warm, size=0.45)
    add_light(col, "CheckinDisplayGlow", "AREA", (-0.85, 14.8, 2.25), energy=260.0, color=cyan, rot_deg=(75, 0, 0), size=2.2, size_y=0.9)
    add_light(col, "SecGateGlow", "POINT", (+1.35, 15.2, 2.35), energy=220.0, color=(0.24, 0.96, 0.62), size=0.30)


def setup_undercity_alley_lighting(scene: bpy.types.Scene, col: bpy.types.Collection) -> None:
    """High-contrast Blade-Runner / Coruscant noir undercity lighting w/ volumetric alley mist & wet neon bounce."""
    set_gradient_world(
        scene,
        horizon_col=(0.10, 0.20, 0.34),
        zenith_col=(0.010, 0.028, 0.09),
        ground_col=(0.015, 0.02, 0.035),
        strength=0.34,
        mist_density=0.0052,
        mist_color=(0.38, 0.58, 0.78),
        mist_radius=95.0,
        mist_anisotropy=0.68,
    )
    sun = add_light(col, "UpperSkyRim", "SUN", (0, 0, 90), energy=2.8, color=(0.66, 0.84, 1.0), angle_deg=2.4)
    aim_light(sun, (28.0, 20.0, 22.0))

    # Hero Foreground Noodle/Data Kiosk warm amber & neon magenta pool washing over wet steel grates!
    add_light(col, "KioskWarmAwning", "POINT", (-1.55, 6.0, 2.45), energy=1850.0, color=(1.0, 0.60, 0.16), size=0.42)
    add_light(col, "KioskMagentaSign", "AREA", (-1.75, 5.8, 3.05), energy=920.0, color=(1.0, 0.14, 0.58), rot_deg=(0, 90, 0), size=1.4, size_y=0.7)

    # Overhead Conduit Bridge hanging street lamps cutting volumetric cones through the alley mist!
    for idx, (ly, lz, lcol) in enumerate((
        (8.8,  4.45, (1.0, 0.52, 0.12)),
        (16.5, 4.00, (0.12, 0.86, 1.0)),
        (28.5, 4.65, (1.0, 0.50, 0.14)),
    )):
        sp = add_light(col, f"BridgeLamp_{idx}", "SPOT", (0.0, ly, lz), energy=5200.0, color=lcol, size=0.32, spot_deg=88.0, spot_blend=0.50)
        aim_light(sp, (0.0, ly + 0.5, 0.0))

    add_light(col, "EastCyanNeon1", "POINT", (+2.6, 4.2, 2.5), energy=820.0, color=(0.12, 0.88, 1.0), size=0.38)
    add_light(col, "EastSteamFan", "POINT", (+2.8, 11.8, 1.9), energy=1250.0, color=(1.0, 0.40, 0.08), size=0.50)
    add_light(col, "WestSteamFan", "POINT", (-2.8, 15.8, 1.9), energy=1150.0, color=(1.0, 0.40, 0.08), size=0.50)
    add_light(col, "MidKioskGlow", "POINT", (+1.8, 18.0, 2.6), energy=1450.0, color=(1.0, 0.24, 0.64), size=0.45)
    add_light(col, "ArchSodiumGlow", "POINT", (0.0, 22.0, 4.1), energy=2200.0, color=(1.0, 0.54, 0.12), size=0.50)
    add_light(col, "FarAlleyCyan", "POINT", (0.0, 34.0, 4.8), energy=4800.0, color=(0.16, 0.84, 1.0), size=1.2)
    add_light(col, "UpperCanyonGlow", "POINT", (0.0, 26.0, 22.0), energy=18000.0, color=(0.20, 0.72, 1.0), size=4.0)


def setup_epic_corridor_lighting(scene: bpy.types.Scene, col: bpy.types.Collection) -> None:
    """Moody, high-contrast Epic Developer Community Guide practical lighting (warm coves + crisp cyan ribs + shadow pockets)."""
    set_gradient_world(
        scene,
        horizon_col=(0.74, 0.48, 0.28),
        zenith_col=(0.06, 0.16, 0.36),
        ground_col=(0.06, 0.09, 0.14),
        strength=0.50,
    )
    # Alternating moody warm overhead ceiling cove lighting (deep dramatic rhythm down the corridor!)
    for iy in range(6):
        cy = iy * 4.0
        e_warm = 95.0 if iy in (1, 3, 4) else 280.0
        add_light(col, f"CoveWarmL_{iy}", "AREA", (-1.18, cy, 3.46), energy=e_warm, color=(1.0, 0.80, 0.54), rot_deg=(0, 24, 0), size=0.22, size_y=3.0)
        add_light(col, f"CoveWarmR_{iy}", "AREA", (+1.18, cy, 3.46), energy=e_warm, color=(1.0, 0.80, 0.54), rot_deg=(0, -24, 0), size=0.22, size_y=3.0)
    # Crisp cyan practical accent pools hugging the 4.0m seam-covering structural rib pillars & floor conduit grates!
    for jy in (2.0, 6.0, 14.0, 18.0):
        add_light(col, f"RibCyanL_{jy}", "POINT", (-1.56, jy, 1.75), energy=68.0, color=(0.10, 0.86, 1.0), size=0.20)
        add_light(col, f"RibCyanR_{jy}", "POINT", (+1.56, jy, 1.75), energy=68.0, color=(0.10, 0.86, 1.0), size=0.20)
    # Dramatic emerald/cyan accent rim grazing the Hero Octagonal Bulkhead Doorway!
    add_light(col, "BulkheadMidAccent", "POINT", (0.0, 9.4, 2.78), energy=130.0, color=(0.16, 0.96, 0.54), size=0.24)
    add_light(col, "BulkheadBackRim", "AREA", (0.0, 11.4, 3.25), energy=360.0, color=(0.58, 0.86, 1.0), size=1.8, size_y=1.2)
    # Bright golden/arctic Starport Atrium spilling dramatically through the far Bulkhead Portal (Y = 22.0)!
    add_light(col, "DestAtriumSky", "AREA", (0.0, 26.0, 6.4), energy=5400.0, color=(0.94, 0.96, 1.0), size=3.8, size_y=4.5)
    add_light(col, "DestAtriumWarm", "POINT", (0.0, 25.0, 2.8), energy=1800.0, color=(1.0, 0.80, 0.52), size=0.8)


# ---------------------------------------------------------------------------
# Render 1: 1600x900 Labeled Studio Component Catalogue (All 30 High-Poly Parts!)
# ---------------------------------------------------------------------------
def render_component_catalogue(
    cache: comp.McComponentCache,
    out_path: str,
    samples: int = 24,
) -> None:
    print("[preview_megacity_v2] Rendering Render 1: 30-part High-Poly Component Catalogue...", flush=True)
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

    canvas = np.full((sheet_h, sheet_w, 3), (16, 19, 24), dtype=np.uint8)
    canvas[:header_h, :] = (11, 14, 20)
    canvas[header_h - 2:header_h, :] = (58, 204, 238)
    total_tris = sum(cache.tris.values())
    draw_text(canvas, "MEGACITY_V2 KIT - 30 HIGH-POLY NANITE TIER-1 COMPONENTS (4.0M X 3.6M GRID)", 16, 12, scale=2, color=(244, 246, 250))
    draw_text(canvas, f"TOTAL: {total_tris:,} TRIS  |  3-TIER VERTICALITY: UNDERCITY + PLAZA/SKYPORT + SPIRES + EPIC-GUIDE INTERIORS", 16, 36, scale=1, color=(178, 194, 212))

    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    configure_render(sc, width=thumb_w, height=thumb_h, samples=samples, exposure=0.14)
    set_gradient_world(sc, (0.08, 0.11, 0.16), (0.13, 0.17, 0.24), (0.05, 0.06, 0.08), strength=0.90)

    lcol = bpy.data.collections.new("StudioLights")
    sc.collection.children.link(lcol)
    k1 = add_light(lcol, "Key", "AREA", (12, -14, 14), energy=3600.0, color=(1.0, 0.94, 0.86), size=6.0)
    k2 = add_light(lcol, "Fill", "AREA", (-14, -8, 9), energy=1600.0, color=(0.74, 0.88, 1.0), size=7.0)
    k3 = add_light(lcol, "Rim", "AREA", (0, 14, 11), energy=2200.0, color=(0.98, 0.80, 0.56), size=5.0)

    part_names = list(mc.MC_COMPONENTS.keys())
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
            # Frame cleanly around the visible architectural upper body for -4.0m skirt modules!
            if bmin.z < -2.2 and pname not in ("mc_under_megacolumn_8m",):
                bmin = Vector((bmin.x, bmin.y, max(bmin.z, -1.2)))
            center = (bmin + bmax) * 0.5
            extent = bmax - bmin
            radius = max(0.75, extent.length * 0.54)

            if pname == "mc_skyport_pad_12m":
                cam_dir = Vector((0.62, -0.98, 1.18)).normalized()
            elif pname == "mc_int_cove_ceiling_4m":
                cam_dir = Vector((0.76, -1.04, -0.48)).normalized()
            elif pname in ("mc_under_grate_walkway_4m", "mc_plaza_deck_8m", "mc_int_deck_floor_4m", "mc_int_lounge_pod_4m"):
                cam_dir = Vector((0.76, -1.02, 0.92)).normalized()
            elif pname == "mc_tower_corner_fin_4m":
                cam_dir = Vector((-1.0, -1.0, 0.42)).normalized()
            else:
                cam_dir = Vector((0.72, -1.22, 0.46)).normalized()

            dist = radius * (2.25 if pname in ("mc_tower_spire_mast", "mc_holo_totem_pylon", "mc_int_seam_rib_pillar") else 1.98)
            eye = center + cam_dir * dist
            cam_obj = set_camera(sc, eye, center, lens=36.0)

            k1.location = center + Vector((1.8, -2.0, 2.2)) * radius
            aim_light(k1, center)
            k1.data.energy = 115.0 * (radius ** 2)
            k2.location = center + Vector((-2.2, -1.2, 1.4)) * radius
            aim_light(k2, center)
            k2.data.energy = 55.0 * (radius ** 2)
            k3.location = center + Vector((0.0, 2.2, 1.8)) * radius
            aim_light(k3, center)
            k3.data.energy = 72.0 * (radius ** 2)

            tmp_png = os.path.join(tmpdir, f"thumb_{idx:02d}.png")
            sc.render.image_settings.file_format = "PNG"
            sc.render.filepath = tmp_png
            bpy.ops.render.render(write_still=True)
            thumb = read_image_u8(tmp_png)

            x0 = pad + c * (cell_w + pad)
            y0 = header_h + pad + r * (cell_h + pad)
            canvas[y0:y0 + thumb_h, x0:x0 + thumb_w] = thumb
            canvas[y0 + thumb_h:y0 + cell_h, x0:x0 + cell_w] = (22, 26, 33)
            cat_col = CAT_COLORS.get(meta["category"], (58, 204, 238))
            canvas[y0 + thumb_h:y0 + thumb_h + 3, x0:x0 + cell_w] = cat_col

            short_name = pname.replace("mc_", "")
            tris_k = f"{meta['tris'] / 1000.0:.1f}K" if meta["tris"] >= 1000 else str(meta["tris"])
            draw_text(canvas, short_name[:22], x0 + 5, y0 + thumb_h + 6, scale=1, color=(236, 240, 246))
            draw_text(canvas, f"{tris_k} TRIS", x0 + cell_w - 64, y0 + thumb_h + 15, scale=1, color=cat_col)

            bpy.data.objects.remove(obj)
            bpy.data.collections.remove(obj_col)
            bpy.data.objects.remove(cam_obj)

    save_rgb_jpeg(out_path, canvas)
    print(f"[preview_megacity_v2] Saved {out_path} in {time.time() - t0:.1f}s", flush=True)


# ---------------------------------------------------------------------------
# Renders 2 & 5: Vesper New Highspire Hero Vista + Navigable Starport Atrium
# ---------------------------------------------------------------------------
def render_vesper_suite(
    cache: comp.McComponentCache,
    out_dir: str,
    samples: int = 64,
    shots: set[int] | None = None,
) -> dict[str, Any]:
    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    _, stats = comp.compose_megacity_district(sc, cache, biome="vesper", include_terrain=True)
    if shots is not None and not ({2, 5} & shots):
        return stats

    ext_lights = bpy.data.collections.new("ExtLights_Vesper")
    sc.collection.children.link(ext_lights)
    setup_megacity_exterior_lighting(sc, ext_lights, "vesper")

    int_lights = bpy.data.collections.new("IntLights_Vesper")
    sc.collection.children.link(int_lights)
    setup_atrium_interior_lights(int_lights, "vesper")

    # Render 2: Sweeping Golden/Blue-Hour Hero Vista of Vesper New Highspire!
    if shots is None or 2 in shots:
        print("[preview_megacity_v2] Rendering Render 2: Vesper New Highspire Hero Vista (1600x900)...", flush=True)
        t0 = time.time()
        configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.10)
        cam2 = set_camera(sc, eye=(-58.0, -84.0, 27.5), target=(-1.0, +16.0, 28.0), lens=21.0)
        sc.render.filepath = os.path.join(out_dir, "mc_2_vesper_highspire_hero.jpg")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam2)
        print(f"[preview_megacity_v2] Saved mc_2_vesper_highspire_hero.jpg in {time.time() - t0:.1f}s", flush=True)

    # Render 5: Inside the Navigable Double-Height Starport Lobby Atrium!
    if shots is None or 5 in shots:
        print("[preview_megacity_v2] Rendering Render 5: Starport Lobby Atrium Interior (1600x900)...", flush=True)
        t0 = time.time()
        configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.12)
        cam5 = set_camera(sc, eye=(-0.85, 5.25, 2.05), target=(0.15, 15.80, 2.55), lens=20.5)
        sc.render.filepath = os.path.join(out_dir, "mc_5_starport_atrium_interior.jpg")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam5)
        print(f"[preview_megacity_v2] Saved mc_5_starport_atrium_interior.jpg in {time.time() - t0:.1f}s", flush=True)

    return stats


# ---------------------------------------------------------------------------
# Render 3: Dramatic Eye-Level Coruscant-Style Neon Undercity Alley
# ---------------------------------------------------------------------------
def render_undercity_alley(
    cache: comp.McComponentCache,
    out_dir: str,
    samples: int = 64,
) -> dict[str, Any]:
    print("[preview_megacity_v2] Rendering Render 3: Coruscant-Style Neon Undercity Alley (1600x900)...", flush=True)
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    _, stats = comp.compose_undercity_alley(sc, cache, biome="vesper")
    lcol = bpy.data.collections.new("UndercityLights")
    sc.collection.children.link(lcol)
    setup_undercity_alley_lighting(sc, lcol)

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.10)
    cam3 = set_camera(sc, eye=(0.55, -2.5, 1.65), target=(-0.25, 24.0, 7.6), lens=21.0)
    sc.render.filepath = os.path.join(out_dir, "mc_3_undercity_neon_alley.jpg")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam3)
    print(f"[preview_megacity_v2] Saved mc_3_undercity_neon_alley.jpg in {time.time() - t0:.1f}s", flush=True)
    return stats


# ---------------------------------------------------------------------------
# Render 4: Epic-Guide Navigable Modular Sci-Fi Interior Corridor
# ---------------------------------------------------------------------------
def render_epic_corridor(
    cache: comp.McComponentCache,
    out_dir: str,
    samples: int = 64,
) -> dict[str, Any]:
    print("[preview_megacity_v2] Rendering Render 4: Epic-Guide Sci-Fi Interior Corridor (1600x900)...", flush=True)
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    _, stats = comp.compose_epic_corridor(sc, cache, biome="vesper")
    lcol = bpy.data.collections.new("CorridorLights")
    sc.collection.children.link(lcol)
    setup_epic_corridor_lighting(sc, lcol)

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.06)
    cam4 = set_camera(sc, eye=(-0.48, 0.55, 1.66), target=(0.14, 18.0, 1.64), lens=22.5)
    sc.render.filepath = os.path.join(out_dir, "mc_4_epic_scifi_corridor.jpg")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam4)
    print(f"[preview_megacity_v2] Saved mc_4_epic_scifi_corridor.jpg in {time.time() - t0:.1f}s", flush=True)
    return stats


# ---------------------------------------------------------------------------
# Render 6: Kharis Sunreach Desert Megacity (Same 30 Parts, Desert Theme!)
# ---------------------------------------------------------------------------
def render_kharis_megacity(
    cache: comp.McComponentCache,
    out_dir: str,
    samples: int = 64,
) -> dict[str, Any]:
    print("[preview_megacity_v2] Rendering Render 6: Kharis Sunreach Desert Megacity (1600x900)...", flush=True)
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    _, stats = comp.compose_megacity_district(sc, cache, biome="kharis", include_terrain=True)
    lcol = bpy.data.collections.new("ExtLights_Kharis")
    sc.collection.children.link(lcol)
    setup_megacity_exterior_lighting(sc, lcol, "kharis")
    int_lcol = bpy.data.collections.new("IntLights_Kharis")
    sc.collection.children.link(int_lcol)
    setup_atrium_interior_lights(int_lcol, "kharis")

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.22)
    cam6 = set_camera(sc, eye=(-56.0, -82.0, 26.5), target=(-1.0, +16.0, 27.5), lens=21.0)
    sc.render.filepath = os.path.join(out_dir, "mc_6_kharis_desert_megacity.jpg")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam6)
    print(f"[preview_megacity_v2] Saved mc_6_kharis_desert_megacity.jpg in {time.time() - t0:.1f}s", flush=True)
    return stats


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
    print("=" * 84, flush=True)
    print("SpaceGame — AAA High-Poly Core Megacity v2 & Epic-Guide Sci-Fi Interiors (`megacity_v2`)", flush=True)
    print("=" * 84, flush=True)

    # 1. Export all 30 visual GLBs + 30 collision GLBs + megacity_v2_components.json
    if not only_renders:
        mc.export_all_components(out_dir=OUT_DIR, biome="vesper")
    if only_exports:
        return

    # 2. Build shared in-memory ComponentCache once for all 6 Cycles renders
    clear_scene()
    cache = comp.McComponentCache(base_biome="vesper")
    for pname in mc.MC_COMPONENTS.keys():
        cache.get_mesh(pname)

    # 3. Render selected (or all 6) high-res 1600x900 Cycles showcases (samples=64!)
    if shots is None or 1 in shots:
        render_component_catalogue(cache, os.path.join(OUT_DIR, "mc_1_component_catalogue.jpg"), samples=24)

    stats_vesper = render_vesper_suite(cache, OUT_DIR, samples=64, shots=shots)
    stats_under = render_undercity_alley(cache, OUT_DIR, samples=64) if (shots is None or 3 in shots) else {}
    stats_corr = render_epic_corridor(cache, OUT_DIR, samples=64) if (shots is None or 4 in shots) else {}
    stats_kharis = render_kharis_megacity(cache, OUT_DIR, samples=64) if (shots is None or 6 in shots) else {}

    # 4. Write megacity_v2_scenes_manifest.json
    manifest = {
        "kit": "megacity_v2",
        "elapsed_s": round(time.time() - t_all, 2),
        "scenes": {
            "vesper_highspire": stats_vesper,
            "undercity_alley": stats_under,
            "epic_corridor": stats_corr,
            "kharis_sunreach": stats_kharis,
        },
        "renders": [
            "mc_1_component_catalogue.jpg",
            "mc_2_vesper_highspire_hero.jpg",
            "mc_3_undercity_neon_alley.jpg",
            "mc_4_epic_scifi_corridor.jpg",
            "mc_5_starport_atrium_interior.jpg",
            "mc_6_kharis_desert_megacity.jpg",
        ],
    }
    mpath = os.path.join(OUT_DIR, "megacity_v2_scenes_manifest.json")
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[preview_megacity_v2] ALL DONE in {manifest['elapsed_s']:.1f}s -> {OUT_DIR}", flush=True)


if __name__ == "__main__":
    main()
