"""Builds, exports, and renders the Monumental Deep-Core Mega-Mine & Plasma-Bore Kit (`mine_v2`).

Usage (ALWAYS run on 96-core AWS worker via Tools/cloud_blender.py — NEVER local Mac Blender!):
    python3 Tools/cloud_blender.py blender Tools/blender/loc_kit/preview_mine_v2.py \
      --sync-out SourceAssets/generated/loc_kit/mine_v2

Outputs into SourceAssets/generated/loc_kit/mine_v2/:
  - bore_telemetry_ui.png (1024x512 PIL geological & plasma-bore telemetry UI texture)
  - 28 visual GLBs (<name>.glb) + 28 collision GLBs (<name>_c.glb)
  - mine_v2_components.json & mine_v2_complexes_manifest.json
  - 6 crisp 1600x900 Cycles renders (samples=64 + OpenImageDenoise + Volumetric Haze):
      1. mn2_1_component_catalogue.jpg
      2. mn2_2_cinder_cliff_megamine_hero.jpg
      3. mn2_3_titanium_tunnel_walkthrough.jpg
      4. mn2_4_plasma_bore_megacavern.jpg
      5. mn2_5_control_bridge_overlook.jpg
      6. mn2_6_biome_variants_compare.jpg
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

from loc_kit import mine_v2_components as mc  # noqa: E402
from loc_kit import mine_v2_composer as comp  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import clear_scene  # noqa: E402

OUT_DIR = mc.MINE_V2_OUT_DIR

CAT_COLORS: dict[str, tuple[int, int, int]] = {
    "1_exterior_megastructure": (244, 136, 42),
    "2_tunnels_and_megacavern": (48,  204, 242),
    "3_scifi_mining_tech_props": (132, 214, 96),
}


def draw_text(img: np.ndarray, text: str, x0: int, y0: int, scale: int = 1, color=(238, 244, 250)) -> None:
    mc._draw_ui_text(img, text, x0, y0, scale, color)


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
    img = bpy.data.images.new("_tmp_mn2_jpg", width=w, height=h, alpha=False)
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
# Scene, Camera, Volumetric Mist & Cinematic Lighting Helpers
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
    scene.cycles.adaptive_threshold = 0.018
    scene.cycles.volume_bounces = 0
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 93
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 24.0) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("MN2Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.08
    cam_data.clip_end = 4000.0
    cam_obj = bpy.data.objects.new("MN2Cam", cam_data)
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
    spot_deg: float = 75.0,
    spot_blend: float = 0.40,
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
    # Never let invisible helper AREA/POINT cards appear as white blobs in bridge glass or brushed titanium!
    if ltype in ("AREA", "POINT"):
        lobj.visible_camera = False
        lobj.visible_transmission = False
        lobj.visible_glossy = False
    collection.objects.link(lobj)
    return lobj


def aim_light(obj: bpy.types.Object, target) -> None:
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def set_gradient_world(
    scene: bpy.types.Scene,
    horizon_col: tuple[float, float, float],
    zenith_col: tuple[float, float, float],
    ground_col: tuple[float, float, float],
    strength: float = 0.70,
) -> None:
    world = bpy.data.worlds.new("MN2World")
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
    e1 = ramp.color_ramp.elements.new(0.49)
    e1.color = (*horizon_col, 1.0)
    ramp.color_ramp.elements[1].position = 0.86
    ramp.color_ramp.elements[1].color = (*zenith_col, 1.0)

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.35
    mr.inputs["From Max"].default_value = 0.72
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_volumetric_mist_box(
    scene: bpy.types.Scene,
    collection: bpy.types.Collection,
    name: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    density: float,
    color: tuple[float, float, float],
    anisotropy: float = 0.65,
) -> bpy.types.Object:
    """Fast homogeneous Cycles volumetric mist volume for moody cinematic canyon & cavern depth!"""
    scene.cycles.volume_step_rate = 4.0
    scene.cycles.volume_max_steps = 16
    mat = bpy.data.materials.new(f"M_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Color"].default_value = (*color, 1.0)
    vol.inputs["Density"].default_value = float(density)
    vol.inputs["Anisotropy"].default_value = float(anisotropy)
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Exterior & Subterranean Cinematic Lighting Setups
# ---------------------------------------------------------------------------
def setup_exterior_lighting(scene: bpy.types.Scene, col: bpy.types.Collection, biome: str) -> None:
    if biome == "cinder":
        # Brooding Mustafar/Volcanic Slate Twilight + Focused Canyon Magma Under-Glow + Crisp Ash Mist!
        set_gradient_world(
            scene,
            horizon_col=(0.56, 0.22, 0.10),
            zenith_col=(0.018, 0.032, 0.068),
            ground_col=(0.18, 0.05, 0.015),
            strength=0.44,
        )
        add_volumetric_mist_box(
            scene, col, "CinderCanyonMist",
            center=(0.0, -35.0, 12.0), size=(420.0, 340.0, 160.0),
            density=0.00085, color=(0.56, 0.40, 0.32), anisotropy=0.68,
        )
        # Crisp raking volcanic rim sun carving deep dark shadows across basalt strata, sculpted Ironclad Miner & megastructure!
        sun = add_light(col, "CinderSun", "SUN", (0, 0, 120), energy=5.4, color=(1.0, 0.72, 0.42), angle_deg=1.3)
        aim_light(sun, (58.0, 34.0, 16.0))
        # Controlled magma chasm under-glow rimming the diagonal blast struts without washing out shadows!
        add_light(col, "MagmaBounce1", "POINT", (0.0, -30.0, -21.0), energy=75000.0, color=(1.0, 0.24, 0.03), size=6.5)
        add_light(col, "MagmaBounce2", "POINT", (-38.0, -18.0, -20.0), energy=55000.0, color=(1.0, 0.28, 0.04), size=5.5)
        add_light(col, "MagmaBounce3", "POINT", (38.0, -18.0, -20.0), energy=55000.0, color=(1.0, 0.26, 0.04), size=5.5)
        # Dramatic cool-cyan & warm floodlight pools on the 32m Pad, 192.8k-tri Ironclad Miner & 14m Blast Portal!
        sp_portal = add_light(col, "PortalHeroSpot", "SPOT", (-14.0, -18.0, 18.5), energy=68000.0, color=(1.0, 0.76, 0.44), size=1.2, spot_deg=78.0, spot_blend=0.45)
        aim_light(sp_portal, (0.0, 2.5, 5.5))
        sp_hauler = add_light(col, "HaulerRimSpot", "SPOT", (-26.0, -54.0, 18.0), energy=95000.0, color=(0.64, 0.86, 1.0), size=1.6, spot_deg=76.0, spot_blend=0.48)
        aim_light(sp_hauler, (-1.0, -29.5, 3.8))
        add_light(col, "PortalInteriorGlow", "POINT", (0.0, 5.5, 5.5), energy=28000.0, color=(1.0, 0.52, 0.12), size=1.8)
        add_light(col, "RadGlowL", "POINT", (-16.0, -5.0, 7.5), energy=24000.0, color=(1.0, 0.30, 0.04), size=2.0)
        add_light(col, "RadGlowR", "POINT", (22.0, -6.0, 8.5), energy=22000.0, color=(1.0, 0.30, 0.04), size=2.0)
        add_light(col, "UpperRefinerySpot", "POINT", (36.0, -8.0, 18.5), energy=26000.0, color=(1.0, 0.68, 0.32), size=2.2)

    elif biome == "kharis":
        # Monumental Dune-style Sun-Baked Red Sandstone Mega-Canyon + Warm Golden Dust Haze!
        set_gradient_world(
            scene,
            horizon_col=(1.00, 0.54, 0.22),
            zenith_col=(0.08, 0.18, 0.42),
            ground_col=(0.44, 0.20, 0.09),
            strength=0.60,
        )
        add_volumetric_mist_box(
            scene, col, "KharisDustMist",
            center=(0.0, -35.0, 12.0), size=(420.0, 340.0, 160.0),
            density=0.0011, color=(0.98, 0.66, 0.38), anisotropy=0.68,
        )
        sun = add_light(col, "KharisSun", "SUN", (0, 0, 120), energy=6.8, color=(1.0, 0.78, 0.48), angle_deg=1.3)
        aim_light(sun, (54.0, 30.0, 16.0))
        add_light(col, "CanyonSandBounce", "POINT", (0.0, -30.0, -20.0), energy=120000.0, color=(0.96, 0.48, 0.22), size=8.0)
        sp_portal = add_light(col, "KharisPortalSpot", "SPOT", (-14.0, -18.0, 18.5), energy=68000.0, color=(0.24, 0.92, 0.88), size=1.0, spot_deg=78.0, spot_blend=0.45)
        aim_light(sp_portal, (0.0, 2.5, 5.5))
        add_light(col, "KharisPortalGlow", "POINT", (0.0, 5.5, 5.5), energy=28000.0, color=(1.0, 0.64, 0.18), size=1.8)

    else:  # hale
        # Dramatic Polar Blue-Hour Glacial Abyss + Snow Mist + Blazing Ice-Cyan Bore & Cryo Radiators!
        set_gradient_world(
            scene,
            horizon_col=(0.24, 0.48, 0.78),
            zenith_col=(0.012, 0.036, 0.12),
            ground_col=(0.08, 0.18, 0.32),
            strength=0.52,
        )
        add_volumetric_mist_box(
            scene, col, "HaleGlacialMist",
            center=(0.0, -35.0, 12.0), size=(420.0, 340.0, 160.0),
            density=0.0012, color=(0.54, 0.80, 1.00), anisotropy=0.66,
        )
        sun = add_light(col, "HalePolarSun", "SUN", (0, 0, 120), energy=4.8, color=(0.96, 0.78, 0.56), angle_deg=1.5)
        aim_light(sun, (64.0, 32.0, 11.0))
        add_light(col, "GlacierUnderGlow", "POINT", (0.0, -30.0, -19.0), energy=160000.0, color=(0.16, 0.76, 1.0), size=8.0)
        sp_portal = add_light(col, "HalePortalSpot", "SPOT", (-14.0, -18.0, 18.5), energy=85000.0, color=(0.30, 0.92, 1.0), size=1.0, spot_deg=78.0, spot_blend=0.45)
        aim_light(sp_portal, (0.0, 2.5, 5.5))
        add_light(col, "HalePortalGlow", "POINT", (0.0, 5.5, 5.5), energy=34000.0, color=(0.20, 0.90, 1.0), size=1.8)
        add_light(col, "HaleRadGlowL", "POINT", (-16.0, -5.0, 7.5), energy=36000.0, color=(0.18, 0.86, 1.0), size=2.4)
        add_light(col, "HaleRadGlowR", "POINT", (22.0, -6.0, 8.5), energy=32000.0, color=(0.18, 0.86, 1.0), size=2.4)


def setup_subterranean_lighting(scene: bpy.types.Scene, col: bpy.types.Collection, biome: str = "cinder") -> None:
    """Dramatic volumetric chiaroscuro inside the Titanium Tunnel, 16m Plasma-Bore Cavern & Control Bridge!"""
    b = mc.MN2_BIOMES[biome]
    plasma = b["plasma_color"]
    amber = b["amber_color"]
    warm = b["warm_color"]
    cyan = b["cyan_color"]

    # Pitch-dark subterranean world background so ZERO external ambient bleeds into our underground cavern!
    set_gradient_world(scene, (0.01, 0.012, 0.018), (0.005, 0.008, 0.014), (0.01, 0.008, 0.008), strength=0.05)

    # Moody subterranean volumetric mist box enclosing tunnel + entire 16m Plasma-Bore Mega-Cavern + Control Bridge!
    mist_col = (0.78, 0.44, 0.24) if biome == "cinder" else ((0.96, 0.72, 0.44) if biome == "kharis" else (0.48, 0.82, 1.0))
    add_volumetric_mist_box(
        scene, col, "CavernVolumetricMist",
        center=(0.0, 44.0, 3.0), size=(38.0, 88.0, 46.0),
        density=0.0022, color=mist_col, anisotropy=0.70,
    )

    # === 1. HIGH-CONCEPT TITANIUM-RIBBED EXCAVATION TUNNEL LIGHTS (Y = 10..34) ===
    for idx, y in enumerate((10.0, 14.0, 18.0, 24.0, 30.0, 34.0)):
        e_top = 340.0 if y == 24.0 else 210.0
        add_light(col, f"TunRibWarm_{idx}", "AREA", (0.0, y, 3.72), energy=e_top, color=warm, size=1.2, size_y=0.6)
        add_light(col, f"TunCyanBounce_{idx}", "POINT", (0.0, y, 0.45), energy=75.0, color=cyan, size=0.45)
        add_light(col, f"TunRockGrazeL_{idx}", "POINT", (-1.85, y + 1.0, 1.55), energy=85.0, color=amber, size=0.35)
        add_light(col, f"TunRockGrazeR_{idx}", "POINT", (+1.85, y + 1.0, 1.55), energy=85.0, color=amber, size=0.35)
    sp_drone = add_light(col, "TunDroneSpot", "SPOT", (-0.65, 16.5, 3.45), energy=1600.0, color=cyan, size=0.25, spot_deg=62.0, spot_blend=0.45)
    aim_light(sp_drone, (1.02, 19.2, 1.1))
    add_light(col, "TunnelPortalCavernSpill", "POINT", (0.0, 37.5, 2.8), energy=7200.0, color=plasma, size=1.4)

    # === 2. COLOSSAL 16m-TALL PLASMA-BORE MEGA-CAVERN LIGHTING (MOODY CHIAROSCURO!) ===
    # Rich molten-orange Plasma-Bore Laser Core Lights contrasting against deep dark titanium shadows!
    core_col = (1.0, 0.34, 0.05) if biome == "cinder" else plasma
    for idx, bz in enumerate((-15.0, -8.0, -2.0, 2.8, 7.2, 11.0)):
        e_core = 18000.0 if bz < 0 else (12000.0 if bz < 8 else 8500.0)
        add_light(col, f"PlasmaCoreLight_{idx}", "POINT", (0.0, 53.5, bz), energy=e_core, color=core_col, size=1.10)
    sp_up = add_light(col, "BoreAbyssUpGlow", "SPOT", (0.0, 53.5, -12.0), energy=68000.0, color=core_col, size=2.2, spot_deg=92.0, spot_blend=0.55)
    aim_light(sp_up, (0.0, 53.5, 14.0))

    # Cool High-Contrast Architectural Cyan/Ice Vault Rim Lights so dark-titanium 16m mega-ribs pop!
    for idx, cy in enumerate((42.0, 50.0, 58.0, 66.0)):
        add_light(col, f"VaultCyanL_{idx}", "SPOT", (-7.6, cy, 13.8), energy=5200.0, color=cyan, size=0.85, spot_deg=82.0, spot_blend=0.50)
        aim_light(col.objects[f"VaultCyanL_{idx}"], (0.0, cy, 4.0))
        add_light(col, f"VaultCyanR_{idx}", "SPOT", (+7.6, cy, 13.8), energy=5200.0, color=cyan, size=0.85, spot_deg=82.0, spot_blend=0.50)
        aim_light(col.objects[f"VaultCyanR_{idx}"], (0.0, cy, 4.0))
    sp_crane = add_light(col, "GantryHeroSpot", "SPOT", (-4.5, 37.5, 14.2), energy=14000.0, color=warm, size=1.0, spot_deg=76.0, spot_blend=0.45)
    aim_light(sp_crane, (-0.5, 45.5, 10.5))
    add_light(col, "NorthBridgeCyan", "POINT", (0.0, 64.0, 9.2), energy=4200.0, color=cyan, size=1.4)
    add_light(col, "WestCatwalkAmber", "POINT", (-6.8, 52.0, 5.4), energy=2400.0, color=amber, size=1.0)
    add_light(col, "EastCatwalkAmber", "POINT", (6.8, 56.0, 5.4), energy=2400.0, color=amber, size=1.0)

    # === 3. ELEVATED PANORAMIC CONTROL BRIDGE INTERIOR LIGHTS (X=4.8..9.6, Y=40.9..48.1, Z=6.8..10.4) ===
    add_light(col, "BridgeCeilCove1", "AREA", (7.4, 43.2, 10.25), energy=145.0, color=warm, size=1.4, size_y=1.8)
    add_light(col, "BridgeCeilCove2", "AREA", (7.4, 46.2, 10.25), energy=145.0, color=warm, size=1.4, size_y=1.8)
    add_light(col, "ConsoleScreenBounce", "AREA", (6.45, 44.8, 8.15), energy=120.0, color=cyan, rot_deg=(0, 82, 18), size=0.8, size_y=2.4)
    add_light(col, "BridgeCoreAnalyzerGlow", "POINT", (8.10, 47.0, 8.45), energy=150.0, color=cyan, size=0.35)


# ---------------------------------------------------------------------------
# Render 1: 1600x900 Labeled 7x4 Studio Component Catalogue (All 28 Parts!)
# ---------------------------------------------------------------------------
def render_component_catalogue(
    cache: comp.MineV2ComponentCache,
    out_path: str,
    samples: int = 24,
) -> None:
    print("[preview_mine_v2] Rendering Render 1: 28-part Monumental High-Poly Component Catalogue (7x4)...", flush=True)
    t0 = time.time()
    cols, rows = 7, 4
    sheet_w, sheet_h = 1600, 900
    header_h = 54
    pad = 6
    cell_w = (sheet_w - pad * (cols + 1)) // cols
    cell_h = (sheet_h - header_h - pad * (rows + 1)) // rows
    label_h = 26
    thumb_w = cell_w
    thumb_h = cell_h - label_h

    canvas = np.full((sheet_h, sheet_w, 3), (14, 17, 22), dtype=np.uint8)
    canvas[:header_h, :] = (10, 12, 17)
    canvas[header_h - 2:header_h, :] = (244, 136, 42)
    total_tris = sum(cache.tris.values())
    draw_text(canvas, "MINE_V2 KIT - 28 MONUMENTAL HIGH-CONCEPT SCI-FI COMPONENTS (4M / 8M / 16M GRID)", 16, 12, scale=2, color=(244, 246, 250))
    draw_text(canvas, f"TOTAL: {total_tris:,} TRIS  |  EXTERIOR MEGA-DECK (8)  +  TITANIUM TUNNELS & 16M PLASMA-BORE CAVERN (12)  +  SCI-FI PROPS (8)", 16, 36, scale=1, color=(184, 198, 214))

    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    configure_render(sc, width=thumb_w, height=thumb_h, samples=samples, exposure=0.52)
    set_gradient_world(sc, (0.14, 0.17, 0.23), (0.20, 0.25, 0.34), (0.08, 0.10, 0.13), strength=1.25)

    lcol = bpy.data.collections.new("StudioLights")
    sc.collection.children.link(lcol)
    k1 = add_light(lcol, "Key", "AREA", (12, -14, 14), energy=3600.0, color=(1.0, 0.94, 0.86), size=6.0)
    k2 = add_light(lcol, "Fill", "AREA", (-14, -8, 9), energy=1600.0, color=(0.74, 0.88, 1.0), size=7.0)
    k3 = add_light(lcol, "Rim", "AREA", (0, 14, 11), energy=2200.0, color=(1.0, 0.78, 0.52), size=5.0)

    part_names = list(mc.MN2_COMPONENTS.keys())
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
            # Frame cleanly around the hero architectural upper mass for deep-shaft/skirt modules!
            if pname == "mn2_plasma_bore_emitter_rig":
                bmin = Vector((bmin.x, bmin.y, -4.0))
            elif pname == "mn2_bore_shaft_collar_16m":
                bmin = Vector((bmin.x, bmin.y, -5.5))
            elif pname in ("mn2_cliff_buttress_wall_8m", "mn2_cliff_rock_face_16m", "mn2_cliff_mega_portal_16m"):
                bmin = Vector((bmin.x, bmin.y, max(bmin.z, -2.0)))
            center = (bmin + bmax) * 0.5
            extent = bmax - bmin
            radius = max(0.75, extent.length * 0.54)

            if pname in ("mn2_cliff_scifi_pad_24m", "mn2_bore_shaft_collar_16m"):
                cam_dir = Vector((0.68, -1.04, 0.96)).normalized()
            elif pname == "mn2_bore_console_bank":
                cam_dir = Vector((1.15, -0.78, 0.52)).normalized()
            elif pname == "mn2_control_bridge_overlook_8m":
                cam_dir = Vector((-1.10, -0.92, 0.42)).normalized()
            elif pname == "mn2_hauler_scale_silhouette":
                cam_dir = Vector((0.88, -1.15, 0.46)).normalized()
            else:
                cam_dir = Vector((0.76, -1.18, 0.48)).normalized()

            dist = radius * 2.02
            eye = center + cam_dir * dist
            cam_obj = set_camera(sc, eye, center, lens=35.0)

            k1.location = center + Vector((1.8, -2.0, 2.2)) * radius
            aim_light(k1, center)
            k1.data.energy = 260.0 * (radius ** 2)
            k2.location = center + Vector((-2.2, -1.2, 1.4)) * radius
            aim_light(k2, center)
            k2.data.energy = 125.0 * (radius ** 2)
            k3.location = center + Vector((0.0, 2.2, 1.8)) * radius
            aim_light(k3, center)
            k3.data.energy = 155.0 * (radius ** 2)

            tmp_png = os.path.join(tmpdir, f"thumb_{idx:02d}.png")
            sc.render.image_settings.file_format = "PNG"
            sc.render.filepath = tmp_png
            bpy.ops.render.render(write_still=True)
            thumb = read_image_u8(tmp_png)

            x0 = pad + c * (cell_w + pad)
            y0 = header_h + pad + r * (cell_h + pad)
            canvas[y0:y0 + thumb_h, x0:x0 + thumb_w] = thumb
            canvas[y0 + thumb_h:y0 + cell_h, x0:x0 + cell_w] = (20, 24, 31)
            cat_col = CAT_COLORS.get(meta["category"], (244, 136, 42))
            canvas[y0 + thumb_h:y0 + thumb_h + 3, x0:x0 + cell_w] = cat_col

            short_name = pname.replace("mn2_", "")
            tris_k = f"{meta['tris'] / 1000.0:.1f}K" if meta["tris"] >= 1000 else str(meta["tris"])
            draw_text(canvas, short_name[:22], x0 + 5, y0 + thumb_h + 6, scale=1, color=(236, 240, 246))
            draw_text(canvas, f"{tris_k} TRIS", x0 + cell_w - 64, y0 + thumb_h + 15, scale=1, color=cat_col)

            bpy.data.objects.remove(obj)
            bpy.data.collections.remove(obj_col)
            bpy.data.objects.remove(cam_obj)

    save_rgb_jpeg(out_path, canvas)
    print(f"[preview_mine_v2] Saved {out_path} in {time.time() - t0:.1f}s", flush=True)


# ---------------------------------------------------------------------------
# Render 2: Cinder Monumental Cliffside Deep-Core Mega-Mine Hero Vista
# ---------------------------------------------------------------------------
def render_cinder_hero(cache: comp.MineV2ComponentCache, out_dir: str, samples: int = 64) -> dict[str, Any]:
    print("[preview_mine_v2] Rendering Render 2: Cinder Cliffside Deep-Core Mega-Mine Hero Vista (1600x900)...", flush=True)
    t0 = time.time()
    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    _, stats = comp.compose_megamine_complex(sc, cache, biome="cinder", include_exterior_cliffs=True)

    lcol = bpy.data.collections.new("ExtLights_Cinder")
    sc.collection.children.link(lcol)
    setup_exterior_lighting(sc, lcol, "cinder")

    configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.06)
    cam = set_camera(sc, eye=(-44.0, -76.0, 21.5), target=(4.0, -9.0, 8.5), lens=23.0)
    sc.render.filepath = os.path.join(out_dir, "mn2_2_cinder_cliff_megamine_hero.jpg")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    print(f"[preview_mine_v2] Saved mn2_2_cinder_cliff_megamine_hero.jpg in {time.time() - t0:.1f}s", flush=True)
    return stats


# ---------------------------------------------------------------------------
# Renders 3, 4, 5: Subterranean Titanium Tunnel + 16m Plasma-Bore Cavern + Control Bridge
# ---------------------------------------------------------------------------
def render_subterranean_suite(
    cache: comp.MineV2ComponentCache,
    out_dir: str,
    samples: int = 64,
    shots: set[int] | None = None,
) -> None:
    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    comp.compose_megamine_complex(sc, cache, biome="cinder", include_exterior_cliffs=False)

    lcol = bpy.data.collections.new("SubLights_Cinder")
    sc.collection.children.link(lcol)
    setup_subterranean_lighting(sc, lcol, "cinder")

    # Render 3: Eye-Level Titanium-Ribbed Pressurized Excavation Tunnel Walkthrough
    if shots is None or 3 in shots:
        print("[preview_mine_v2] Rendering Render 3: Titanium-Ribbed Excavation Tunnel Walkthrough (1600x900)...", flush=True)
        t0 = time.time()
        configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.22)
        cam3 = set_camera(sc, eye=(-0.48, 12.8, 1.78), target=(0.10, 38.0, 2.20), lens=21.0)
        sc.render.filepath = os.path.join(out_dir, "mn2_3_titanium_tunnel_walkthrough.jpg")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam3)
        print(f"[preview_mine_v2] Saved mn2_3_titanium_tunnel_walkthrough.jpg in {time.time() - t0:.1f}s", flush=True)

    # Render 4: Jaw-Dropping Wide Shot Inside the 16m-Tall Plasma-Bore Mega-Cavern!
    if shots is None or 4 in shots:
        print("[preview_mine_v2] Rendering Render 4: 16m-Tall Plasma-Bore Mega-Cavern Hero Wide (1600x900)...", flush=True)
        t0 = time.time()
        configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.38)
        cam4 = set_camera(sc, eye=(-4.4, 38.2, 5.0), target=(0.4, 53.8, 5.6), lens=17.5)
        sc.render.filepath = os.path.join(out_dir, "mn2_4_plasma_bore_megacavern.jpg")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam4)
        print(f"[preview_mine_v2] Saved mn2_4_plasma_bore_megacavern.jpg in {time.time() - t0:.1f}s", flush=True)

    # Render 5: Inside the Navigable Panoramic Deep-Core Bore Operations Control Bridge!
    if shots is None or 5 in shots:
        print("[preview_mine_v2] Rendering Render 5: Panoramic Deep-Core Bore Control Bridge Overlook (1600x900)...", flush=True)
        t0 = time.time()
        configure_render(sc, width=1600, height=900, samples=samples, exposure=-0.28)
        cam5 = set_camera(sc, eye=(8.25, 42.65, 8.62), target=(-0.4, 53.2, 6.45), lens=19.5)
        sc.render.filepath = os.path.join(out_dir, "mn2_5_control_bridge_overlook.jpg")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam5)
        print(f"[preview_mine_v2] Saved mn2_5_control_bridge_overlook.jpg in {time.time() - t0:.1f}s", flush=True)


# ---------------------------------------------------------------------------
# Render 6: Side-by-Side Biome Variants (Kharis Red-Sandstone vs. Hale Glacial Ice-Core)
# ---------------------------------------------------------------------------
def render_biome_compare(
    cache: comp.MineV2ComponentCache,
    out_path: str,
    samples: int = 64,
) -> dict[str, Any]:
    print("[preview_mine_v2] Rendering Render 6: Biome Variants Comparison (Kharis Sandstone vs Hale Glacial)...", flush=True)
    t0 = time.time()
    sc = bpy.context.scene
    all_stats: dict[str, Any] = {}
    panels: list[np.ndarray] = []

    with tempfile.TemporaryDirectory() as tmpdir:
        for biome, exp in (("kharis", -0.14), ("hale", 0.04)):
            clear_scene_keep_cache(sc)
            _, st = comp.compose_megamine_complex(sc, cache, biome=biome, include_exterior_cliffs=True)
            all_stats[biome] = st
            lcol = bpy.data.collections.new(f"ExtLights_{biome}")
            sc.collection.children.link(lcol)
            setup_exterior_lighting(sc, lcol, biome)

            configure_render(sc, width=800, height=900, samples=samples, exposure=exp)
            cam = set_camera(sc, eye=(-46.0, -78.0, 22.0), target=(3.0, -9.0, 8.5), lens=26.0)
            tmp_png = os.path.join(tmpdir, f"biome_{biome}.png")
            sc.render.image_settings.file_format = "PNG"
            sc.render.filepath = tmp_png
            bpy.ops.render.render(write_still=True)
            panels.append(read_image_u8(tmp_png))
            bpy.data.objects.remove(cam)

    combined = np.concatenate(panels, axis=1)
    # Crisp 4px dark divider + top & bottom comparison labels
    combined[:, 798:802, :] = (14, 18, 24)
    combined[:42, :, :] = (12, 15, 22)
    combined[40:42, :800, :] = (232, 128, 48)
    combined[40:42, 800:, :] = (46, 212, 255)
    draw_text(combined, "KHARIS RED-SANDSTONE MEGA-CANYON EXCAVATION", 18, 14, scale=2, color=(255, 214, 168))
    draw_text(combined, "HALE GLACIAL ICE-CORE DEEP-BORE COMPLEX", 818, 14, scale=2, color=(184, 238, 255))

    save_rgb_jpeg(out_path, combined)
    print(f"[preview_mine_v2] Saved {out_path} in {time.time() - t0:.1f}s", flush=True)
    return all_stats


# ---------------------------------------------------------------------------
# Main Entrypoint
# ---------------------------------------------------------------------------
def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    samples = 64
    cat_samples = 24
    skip_export = False
    shots: set[int] | None = None

    i = 0
    while i < len(argv):
        if argv[i] == "--samples" and i + 1 < len(argv):
            samples = int(argv[i + 1])
            i += 2
        elif argv[i] == "--cat-samples" and i + 1 < len(argv):
            cat_samples = int(argv[i + 1])
            i += 2
        elif argv[i] == "--skip-export":
            skip_export = True
            i += 1
        elif argv[i] == "--shots" and i + 1 < len(argv):
            shots = {int(s.strip()) for s in argv[i + 1].split(",") if s.strip()}
            i += 2
        else:
            i += 1

    os.makedirs(OUT_DIR, exist_ok=True)
    t_all = time.time()

    # 1. Generate PIL Telemetry UI & Export All 28 Visual + 28 Collision GLBs
    if not skip_export:
        mc.export_all_components(OUT_DIR, biome="cinder")
    else:
        mc.ensure_bore_telemetry_ui(os.path.join(OUT_DIR, "bore_telemetry_ui.png"))

    # 2. Build shared in-memory component cache (28 meshes built ONCE!)
    clear_scene()
    cache = comp.MineV2ComponentCache(base_biome="cinder")
    for pname in mc.MN2_COMPONENTS.keys():
        cache.get_mesh(pname)

    manifest: dict[str, Any] = {"kit": "mine_v2", "complexes": {}}

    # Render 1: 7x4 Studio Component Catalogue
    if shots is None or 1 in shots:
        render_component_catalogue(cache, os.path.join(OUT_DIR, "mn2_1_component_catalogue.jpg"), samples=cat_samples)

    # Render 2: Cinder Cliffside Mega-Mine Hero Vista
    if shots is None or 2 in shots:
        manifest["complexes"]["cinder"] = render_cinder_hero(cache, OUT_DIR, samples=samples)

    # Renders 3, 4, 5: Subterranean Titanium Tunnel + 16m Plasma-Bore Cavern + Panoramic Control Bridge
    if shots is None or bool({3, 4, 5} & shots):
        render_subterranean_suite(cache, OUT_DIR, samples=samples, shots=shots)

    # Render 6: Biome Variants Comparison (Kharis vs. Hale)
    if shots is None or 6 in shots:
        biome_stats = render_biome_compare(cache, os.path.join(OUT_DIR, "mn2_6_biome_variants_compare.jpg"), samples=samples)
        manifest["complexes"].update(biome_stats)

    if manifest["complexes"]:
        mpath = os.path.join(OUT_DIR, "mine_v2_complexes_manifest.json")
        with open(mpath, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)

    print(f"[preview_mine_v2] ALL DONE in {time.time() - t_all:.1f}s -> {OUT_DIR}", flush=True)


if __name__ == "__main__":
    main()
