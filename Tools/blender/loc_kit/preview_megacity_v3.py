"""Builds, exports, and renders the Grand-Scale Sci-Fi Megacity v3 Kit (`megacity_v3`).

Usage (ALWAYS run on AWS 96-core worker via Tools/cloud_blender.py — NEVER local Mac Blender!):
    python3 Tools/cloud_blender.py blender Tools/blender/loc_kit/preview_megacity_v3.py \
      --sync-in SourceAssets/generated/ship_v4/ship.glb \
      --sync-out SourceAssets/generated/loc_kit/megacity_v3

Outputs into SourceAssets/generated/loc_kit/megacity_v3/:
  - 24 visual GLBs (<name>.glb) + 24 collision GLBs (<name>_c.glb)
  - city_billboards_atlas.png (1024x1024 crisp 2x2 holographic architectural signage atlas)
  - megacity_v3_components.json (sockets, bounds, tri counts, materials)
  - megacity_v3_scenes_manifest.json (scene stats)
  - 6 crisp 1600x900 Cycles renders (samples=64, adaptive sampling + OpenImageDenoise):
      1. mc3_1_component_catalogue.jpg
      2. mc3_2_vesper_metropolis_wide_hero.jpg
      3. mc3_3_starport_apron_scale_shot.jpg
      4. mc3_4_facade_diversity_closeup.jpg
      5. mc3_5_kharis_canyon_metropolis.jpg
      6. mc3_6_arden_coastal_twilight.jpg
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

from loc_kit import megacity_v3_components as mc3  # noqa: E402
from loc_kit import megacity_v3_composer as comp  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402

OUT_DIR = mc3.MC3_OUT_DIR

CAT_COLORS: dict[str, tuple[int, int, int]] = {
    "1_facades":           (58,  208, 244),
    "2_crowns":            (248, 178,  68),
    "3_infrastructure":    (128, 186, 248),
    "4_megascale_greeble": (96,  232, 162),
}


def draw_text(img: np.ndarray, text: str, x0: int, y0: int, scale: int = 1, color=(238, 242, 248)) -> None:
    mc3._draw_txt(img, text, x0, y0, scale, color)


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


# ---------------------------------------------------------------------------
# Scene, Camera & Cinematic Volumetric Atmosphere Helpers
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
    cam_data = bpy.data.cameras.new("Mc3Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.25
    cam_data.clip_end = 5000.0
    cam_obj = bpy.data.objects.new("Mc3Cam", cam_data)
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
    strength: float = 0.85,
    mist_density: float = 0.0,
    mist_color: tuple[float, float, float] = (0.65, 0.78, 0.92),
    mist_box_size: tuple[float, float, float] = (1400.0, 1600.0, 720.0),
    mist_center: tuple[float, float, float] = (0.0, 260.0, 220.0),
    mist_anisotropy: float = 0.64,
) -> None:
    world = bpy.data.worlds.new("Mc3World")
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
    map_r.inputs["From Max"].default_value = 0.68
    map_r.inputs["To Min"].default_value = 0.0
    map_r.inputs["To Max"].default_value = 1.0

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Fast analytical homogeneous volumetric atmospheric haze enclosing the 500m city + 1.8km mountains!
    if mist_density > 1e-7:
        scene.cycles.volume_step_rate = 6.0
        scene.cycles.volume_max_steps = 16
        mat = bpy.data.materials.new("MC3_AtmoHaze")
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
        mesh = bpy.data.meshes.new("MC3_AtmoHazeBox")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mat)
        vobj = bpy.data.objects.new("MC3_AtmoHazeBox", mesh)
        vobj.location = Vector(mist_center)
        vobj.scale = Vector(mist_box_size)
        scene.collection.objects.link(vobj)


# ---------------------------------------------------------------------------
# Cinematic Lighting Rigs for All 3 Planetary Metropolises
# ---------------------------------------------------------------------------
def setup_vesper_lighting(scene: bpy.types.Scene, col: bpy.types.Collection, mist_density: float = 0.00038) -> None:
    """New Babbage golden-blue alpine twilight rim sun + cool atmospheric depth + warm starport floods."""
    set_atmospheric_world(
        scene,
        horizon_col=(0.82, 0.48, 0.24),
        zenith_col=(0.025, 0.075, 0.22),
        ground_col=(0.08, 0.13, 0.22),
        strength=0.62,
        mist_density=mist_density,
        mist_color=(0.64, 0.80, 0.96),
        mist_box_size=(1800.0, 2000.0, 760.0),
        mist_center=(0.0, 320.0, 220.0),
        mist_anisotropy=0.65,
    )
    # Dramatic low-angle polar golden rim sun carving crisp shadows across exoskeletons & alpine peaks!
    sun = add_light(col, "VesperRimSun", "SUN", (-220, -140, 180), energy=5.2, color=(1.0, 0.74, 0.44), angle_deg=1.4)
    aim_light(sun, (40.0, 80.0, 42.0))
    # Subtle cool sky bounce sun from opposite side so shadow faces stay readable with icy-blue metallic sheen
    fill = add_light(col, "VesperSkyFill", "SUN", (220, -80, 160), energy=0.95, color=(0.56, 0.78, 1.0), angle_deg=8.0)
    aim_light(fill, (-40.0, 60.0, 20.0))

    # Practical starport apron floodlights + Grand Central Dome warm architectural glow!
    for idx, (lx, ly, tx, ty) in enumerate((
        (-52.0, -78.0, -32.0, -64.0),
        ( 52.0, -48.0,  32.0, -32.0),
        (  0.0, -40.0,   0.0,  -4.0),
    )):
        sp = add_light(col, f"StarportSpot_{idx}", "SPOT", (lx, ly, 26.0), energy=180000.0,
                       color=(0.82, 0.94, 1.0) if idx < 2 else (1.0, 0.82, 0.54),
                       size=2.0, spot_deg=88.0, spot_blend=0.50)
        aim_light(sp, (tx, ty, 0.0))
    add_light(col, "TransitDomeWarm", "POINT", (0.0, -4.0, 10.0), energy=65000.0, color=(1.0, 0.78, 0.46), size=4.0)
    # Tasteful cyan hangar ceiling lights tucked INSIDE the open recessed mid-tower sky-hangar cavities!
    add_light(col, "SkyHangarCyan", "POINT", (-14.0, 99.0, 96.0), energy=22000.0, color=(0.14, 0.88, 1.0), size=2.5)
    add_light(col, "OpsHangarCyan", "POINT", (-48.0, 14.0, 57.0), energy=18000.0, color=(0.14, 0.88, 1.0), size=2.2)


def setup_kharis_lighting(scene: bpy.types.Scene, col: bpy.types.Collection) -> None:
    """Dune / Sunreach dramatic golden-dust desert canyon sunset + rich turquoise/amber architectural contrast."""
    set_atmospheric_world(
        scene,
        horizon_col=(0.98, 0.54, 0.20),
        zenith_col=(0.06, 0.16, 0.36),
        ground_col=(0.38, 0.20, 0.09),
        strength=0.68,
        mist_density=0.00046,
        mist_color=(0.98, 0.68, 0.36),
        mist_box_size=(1800.0, 2000.0, 760.0),
        mist_center=(0.0, 320.0, 220.0),
        mist_anisotropy=0.70,
    )
    sun = add_light(col, "KharisSunset", "SUN", (-240, -120, 165), energy=6.4, color=(1.0, 0.76, 0.42), angle_deg=1.3)
    aim_light(sun, (55.0, 95.0, 48.0))
    fill = add_light(col, "KharisSkyFill", "SUN", (220, -100, 150), energy=0.90, color=(0.56, 0.78, 0.96), angle_deg=9.0)
    aim_light(fill, (-40.0, 80.0, 30.0))
    add_light(col, "CanyonRimGlowW", "POINT", (-108.0, -32.0, 18.0), energy=140000.0, color=(0.14, 0.92, 0.84), size=4.0)
    add_light(col, "CanyonRimGlowE", "POINT", ( 108.0, -16.0, 18.0), energy=140000.0, color=(1.0, 0.72, 0.32), size=4.0)
    add_light(col, "CanyonChasmWarm", "POINT", (0.0, 62.0, 34.0), energy=260000.0, color=(1.0, 0.62, 0.20), size=8.0)


def setup_arden_lighting(scene: bpy.types.Scene, col: bpy.types.Collection) -> None:
    """Moody rain-slicked coastal cyber-twilight with glowing cyan/amber harbor reflections across dark ocean."""
    set_atmospheric_world(
        scene,
        horizon_col=(0.24, 0.34, 0.48),
        zenith_col=(0.012, 0.028, 0.075),
        ground_col=(0.015, 0.025, 0.045),
        strength=0.46,
        mist_density=0.00042,
        mist_color=(0.30, 0.48, 0.68),
        mist_box_size=(1800.0, 2000.0, 740.0),
        mist_center=(0.0, 320.0, 200.0),
        mist_anisotropy=0.68,
    )
    # Cool moody twilight silver-blue break-through rim sun raking the wet steel facades!
    sun = add_light(col, "ArdenTwilightSun", "SUN", (220, -150, 115), energy=2.8, color=(0.62, 0.78, 1.0), angle_deg=3.5)
    aim_light(sun, (-30.0, 60.0, 36.0))
    # Warm harbor twilight counter-rim from western horizon
    rim = add_light(col, "ArdenHorizonRim", "SUN", (-240, -120, 75), energy=1.6, color=(1.0, 0.56, 0.24), angle_deg=4.0)
    aim_light(rim, (40.0, 80.0, 30.0))

    # Rich cyber-harbor practical light pools reflecting down onto the wet sea-aprons & dark ocean waves!
    for lx, ly, lz, e, c in (
        (-32.0, -52.0,  16.0, 180000.0, (0.10, 0.90, 1.0)),
        ( 32.0, -24.0,  16.0, 180000.0, (1.00, 0.58, 0.14)),
        (  0.0, -76.0,  12.0, 140000.0, (0.14, 0.88, 1.0)),
        (-28.0,  52.0,  72.0, 110000.0, (0.10, 0.92, 1.0)),
        ( 84.0,  36.0,  66.0, 110000.0, (1.00, 0.50, 0.14)),
        ( 38.0,  90.0, 112.0, 120000.0, (1.00, 0.68, 0.26)),
        (-86.0,  42.0,  72.0, 100000.0, (0.16, 0.94, 0.72)),
    ):
        add_light(col, f"ArdenHarborGlow_{int(lx)}_{int(ly)}", "POINT", (lx, ly, lz), energy=e, color=c, size=5.0)


# ---------------------------------------------------------------------------
# Render 1: 1600x900 Labeled 6x4 Studio Component Catalogue (All 24 Parts!)
# ---------------------------------------------------------------------------
def render_component_catalogue(
    cache: comp.Mc3ComponentCache,
    out_path: str,
    samples: int = 24,
) -> None:
    print("[preview_megacity_v3] Rendering Render 1: 24-Part High-Density Component Catalogue...", flush=True)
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

    canvas = np.full((sheet_h, sheet_w, 3), (15, 18, 24), dtype=np.uint8)
    canvas[:header_h, :] = (10, 13, 19)
    canvas[header_h - 2:header_h, :] = (58, 208, 244)
    total_tris = sum(cache.tris.values())
    draw_text(canvas, "MEGACITY_V3 KIT - 24 GRAND-SCALE MACRO-ARCHITECTURAL & VARIED FACADE COMPONENTS", 16, 12, scale=2, color=(244, 246, 250))
    draw_text(canvas, f"TOTAL: {total_tris:,} TRIS  |  6 FACADE LANGUAGES + 6 CROWNS + 6 INFRASTRUCTURE + 6 MEGASCALE GREEBLES", 16, 36, scale=1, color=(178, 194, 212))

    sc = bpy.context.scene
    clear_scene_keep_cache(sc)
    configure_render(sc, width=thumb_w, height=thumb_h, samples=samples, exposure=0.14)
    set_atmospheric_world(sc, (0.09, 0.12, 0.17), (0.14, 0.18, 0.25), (0.05, 0.06, 0.09), strength=0.92)

    lcol = bpy.data.collections.new("StudioLights")
    sc.collection.children.link(lcol)
    k1 = add_light(lcol, "Key", "AREA", (32, -38, 36), energy=28000.0, color=(1.0, 0.94, 0.86), size=14.0)
    k2 = add_light(lcol, "Fill", "AREA", (-36, -24, 22), energy=12000.0, color=(0.74, 0.88, 1.0), size=16.0)
    k3 = add_light(lcol, "Rim", "AREA", (0, 36, 28), energy=18000.0, color=(0.98, 0.80, 0.56), size=12.0)

    part_names = list(mc3.MC3_COMPONENTS.keys())
    with tempfile.TemporaryDirectory() as tmpdir:
        for idx, pname in enumerate(part_names):
            r = idx // cols
            c = idx % cols
            obj_col = bpy.data.collections.new(f"Cat_{pname}")
            sc.collection.children.link(obj_col)
            obj = cache.place(obj_col, pname, (0.0, 0.0, 0.0), biome="vesper", billboard_idx=0)

            meta = cache.meta[pname]
            bmin = Vector(meta["bounds_min"])
            bmax = Vector(meta["bounds_max"])
            center = (bmin + bmax) * 0.5
            span = (bmax - bmin).length
            dist = max(14.0, span * 1.18)

            # Frame cleanly from front-3/4 showing architectural relief & signage!
            eye = center + Vector((dist * 0.52, -dist * 0.84, dist * 0.36))
            if "skyport" in pname or "apron" in pname:
                eye = center + Vector((dist * 0.48, -dist * 0.68, dist * 0.62))
            elif "cantilever_wing" in pname:
                eye = center + Vector((-dist * 0.38, -dist * 0.92, dist * 0.32))
            set_camera(sc, eye, center, lens=36.0)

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
            canvas[y0 + thumb_h:y0 + cell_h, x0:x0 + cell_w] = (20, 24, 32)
            canvas[y0 + thumb_h:y0 + thumb_h + 2, x0:x0 + cell_w] = ccol
            short = pname.replace("mc3_", "")
            draw_text(canvas, short[:26], x0 + 5, y0 + thumb_h + 5, scale=1, color=(238, 242, 248))
            draw_text(canvas, f"{meta['tris']:,} TRIS", x0 + 5, y0 + thumb_h + 16, scale=1, color=ccol)

            sc.collection.children.unlink(obj_col)
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.collections.remove(obj_col)

    save_rgb_jpeg(out_path, canvas, quality=93)
    print(f"[preview_megacity_v3] Saved {out_path} in {time.time() - t0:.1f}s", flush=True)


# ---------------------------------------------------------------------------
# Main Build, Export & 6-Render Pipeline
# ---------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-export", action="store_true")
    parser.add_argument("--only", type=str, default="", help="Comma-separated render IDs (1..6) to render")
    parser.add_argument("--samples", type=int, default=64)
    # Parse args after Blender's `--` separator if present
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(argv)
    only_set = {s.strip() for s in args.only.split(",") if s.strip()} if args.only else {"1", "2", "3", "4", "5", "6"}

    t_all = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)

    # Step 1: Build & Export all 24 GLBs + 24 collision GLBs + billboard atlas + JSON manifest
    if not args.skip_export:
        print("[preview_megacity_v3] Exporting all 24 high-density components + colliders + atlas...", flush=True)
        mc3.export_all_components(OUT_DIR, biome="vesper")
    else:
        mc3.ensure_billboards_atlas()
        mc3.ensure_interior_maps()

    # Warm component mesh cache once for all 6 renders
    cache = comp.Mc3ComponentCache(base_biome="vesper")
    for pname in mc3.MC3_COMPONENTS.keys():
        cache.get_mesh(pname)

    sc = bpy.context.scene
    scenes_manifest: dict[str, Any] = {"kit": "megacity_v3", "renders": {}}

    # Render 1: 24-Part Component Catalogue
    if "1" in only_set:
        p1 = os.path.join(OUT_DIR, "mc3_1_component_catalogue.jpg")
        render_component_catalogue(cache, p1, samples=24)
        scenes_manifest["renders"]["mc3_1_component_catalogue.jpg"] = {"parts": len(mc3.MC3_COMPONENTS), "total_tris": sum(cache.tris.values())}

    # Renders 2, 3, 4 share the massive 520m x 420m Vesper New Highspire Metropolis (built ONCE!)
    if any(k in only_set for k in ("2", "3", "4")):
        print("[preview_megacity_v3] Composing Vesper New Highspire Metropolis (520m x 420m)...", flush=True)
        clear_scene_keep_cache(sc)
        v_stats = comp.compose_vesper_metropolis(sc, cache)
        lcol = bpy.data.collections.new("VesperLights")
        sc.collection.children.link(lcol)
        setup_vesper_lighting(sc, lcol, mist_density=0.00034)

        if "2" in only_set:
            t0 = time.time()
            p2 = os.path.join(OUT_DIR, "mc3_2_vesper_metropolis_wide_hero.jpg")
            configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.05)
            # Sweeping wide vista capturing the full 360m foreground viaduct, starport apron + Wyverns, all 18 towers & spire tops!
            set_camera(sc, eye=(-228.0, -342.0, 132.0), target=(4.0, 56.0, 108.0), lens=24.0)
            sc.render.filepath = p2
            bpy.ops.render.render(write_still=True)
            print(f"[preview_megacity_v3] Saved {p2} in {time.time() - t0:.1f}s", flush=True)
            scenes_manifest["renders"]["mc3_2_vesper_metropolis_wide_hero.jpg"] = v_stats

        if "3" in only_set:
            t0 = time.time()
            p3 = os.path.join(OUT_DIR, "mc3_3_starport_apron_scale_shot.jpg")
            configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.10)
            # Epic low-angle human-scale shot across the sprawling starport apron past 2 parked PBR Wyvern v4 ships & Grand Dome up to 315m towers!
            set_camera(sc, eye=(-76.0, -104.0, 11.5), target=(10.0, 36.0, 62.0), lens=20.0)
            sc.render.filepath = p3
            bpy.ops.render.render(write_still=True)
            print(f"[preview_megacity_v3] Saved {p3} in {time.time() - t0:.1f}s", flush=True)
            scenes_manifest["renders"]["mc3_3_starport_apron_scale_shot.jpg"] = v_stats

        if "4" in only_set:
            t0 = time.time()
            p4 = os.path.join(OUT_DIR, "mc3_4_facade_diversity_closeup.jpg")
            configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.08)
            # Mid-altitude telephoto showcasing ALL 6 facade languages + OPEN recessed sky-hangar + skybridges + billboards!
            set_camera(sc, eye=(-18.0, -96.0, 96.0), target=(-12.0, 68.0, 102.0), lens=32.0)
            sc.render.filepath = p4
            bpy.ops.render.render(write_still=True)
            print(f"[preview_megacity_v3] Saved {p4} in {time.time() - t0:.1f}s", flush=True)
            scenes_manifest["renders"]["mc3_4_facade_diversity_closeup.jpg"] = v_stats

    # Render 5: Kharis Sunreach Desert Canyon Metropolis (completely different canyon-gorge layout!)
    if "5" in only_set:
        t0 = time.time()
        print("[preview_megacity_v3] Composing Kharis Sunreach Desert Canyon Metropolis...", flush=True)
        clear_scene_keep_cache(sc)
        k_stats = comp.compose_kharis_canyon_metropolis(sc, cache)
        lcol = bpy.data.collections.new("KharisLights")
        sc.collection.children.link(lcol)
        setup_kharis_lighting(sc, lcol)
        p5 = os.path.join(OUT_DIR, "mc3_5_kharis_canyon_metropolis.jpg")
        configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.0)
        set_camera(sc, eye=(-22.0, -285.0, 118.0), target=(0.0, 74.0, 92.0), lens=22.0)
        sc.render.filepath = p5
        bpy.ops.render.render(write_still=True)
        print(f"[preview_megacity_v3] Saved {p5} in {time.time() - t0:.1f}s", flush=True)
        scenes_manifest["renders"]["mc3_5_kharis_canyon_metropolis.jpg"] = k_stats

    # Render 6: Arden Port Meridian Coastal Twilight Metropolis (over dark reflective ocean water!)
    if "6" in only_set:
        t0 = time.time()
        print("[preview_megacity_v3] Composing Arden Port Meridian Coastal Twilight Metropolis...", flush=True)
        clear_scene_keep_cache(sc)
        a_stats = comp.compose_arden_coastal_metropolis(sc, cache)
        lcol = bpy.data.collections.new("ArdenLights")
        sc.collection.children.link(lcol)
        setup_arden_lighting(sc, lcol)
        p6 = os.path.join(OUT_DIR, "mc3_6_arden_coastal_twilight.jpg")
        configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.22)
        # Wider lower harbor vantage capturing glowing reflections across the dark twilight ocean + 48m sea-viaduct piers!
        set_camera(sc, eye=(-192.0, -282.0, 36.0), target=(10.0, 56.0, 68.0), lens=22.0)
        sc.render.filepath = p6
        bpy.ops.render.render(write_still=True)
        print(f"[preview_megacity_v3] Saved {p6} in {time.time() - t0:.1f}s", flush=True)
        scenes_manifest["renders"]["mc3_6_arden_coastal_twilight.jpg"] = a_stats

    scenes_manifest["total_elapsed_s"] = round(time.time() - t_all, 2)
    with open(os.path.join(OUT_DIR, "megacity_v3_scenes_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(scenes_manifest, f, indent=2)
    print(f"[preview_megacity_v3] ALL DONE in {time.time() - t_all:.1f}s -> {OUT_DIR}", flush=True)


if __name__ == "__main__":
    main()
