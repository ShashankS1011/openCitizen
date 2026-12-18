#!/usr/bin/env python3
"""Track I — Kharis Frontier Outposts & Desert Locations 12-Shot Cycles OptiX Showcase Renderer.

Renders **12 crisp `1600×900` Cycles OptiX + OpenImageDenoise showcase photos** across ALL 4
non-city tiers of Kharis's calibrated frontier catalog (`Content/Places/kharis_loc_01..15.json`)
PLUS **2 fast-loading `1400×1050` (`< 480 KB`) 6-up contact sheets** — ALL in a single warm
Blender process sharing one persistent in-memory Kharis-weathered PBR mesh cache!

Every single kit (`shanty_modular`, `shanty_v2`, `shanty_v3`, `starport_town_v2`,
`micro_kit_frontier`, `micro_kit_underworld_grunge`, `micro_kit_hangar_armory`, `mine_pit_kit`,
`mine_v3`, `refinery_v2`, `refinery_v3`, `military_v3`, `military_v4_5`, `groundworks_kit`,
and Wave 1–3 enterable interiors `Cantina`, `Dive Diner`, `Ship-Parts Garage`, `Bounty Armory`,
`Blackmarket Den`, `Covered Bazaar`, `Medbay`) is explicitly re-materialized for **poor,
sun-bleached, dusty, rusted Kharis desert grit** (ZERO snow, ZERO moss, ZERO clean white/chrome
Concord gloss, ZERO modern car roads, ZERO helicopter 'H'!).

Outputs under `SourceAssets/generated/kharis/outposts_v1/` (every JPEG compressed `< 480 KB`!):
  Sheet 1 (`kho_sheet_1_tiny_small.jpg` — Tiny & Small Tiers):
    01. `kho_01.jpg` — kharis_loc_01 (Tiny): Moisture-Farmer Domed Homestead — Golden-Hour Oblique
    02. `kho_02.jpg` — kharis_loc_01 (Tiny): Moisture-Farmer Domed Homestead — Eye-Level Courtyard
    03. `kho_03.jpg` — kharis_loc_03 (Tiny): Dune-Edge Nomad Fuel & Water Cache — Low Desert Oblique
    04. `kho_04.jpg` — kharis_loc_05 (Small): Jawa-Style Salvage & Scrapper Yard — Eye-Level Alley & Gantry
    05. `kho_05.jpg` — kharis_loc_06 (Small): Sun-Baked Desert Trade Waystation — Courtyard & Cantina
    06. `kho_06.jpg` — kharis_loc_07 (Small): Sand-Blasted Frontier Bunker Garrison — Red-Rock Bluff
  Sheet 2 (`kho_sheet_2_medium_large.jpg` — Medium & Large Tiers):
    07. `kho_07.jpg` — kharis_loc_10 (Medium): Canyon Crossroads Bazaar Town — Eye-Level Cloth Bazaar Alley
    08. `kho_08.jpg` — kharis_loc_11 (Medium): Deep-Desert Ore Smelter & Refinery Plant — Golden-Hour Aerial
    09. `kho_09.jpg` — kharis_loc_12 (Medium): Red-Rock Canyon Starport Trading Post — Sunken Bays & Wyverns
    10. `kho_10.jpg` — kharis_loc_13 (Medium): Terraced Mesa Adobe Cliff Village — Stepped Domes Climbing Cliff
    11. `kho_11.jpg` — kharis_loc_14 (Large):  Red-Canyon Abyssal Spice/Ore Quarry — -112m Chasm & Bore Gantry
    12. `kho_12.jpg` — kharis_loc_15 (Large):  Sandstone Gorge Desert Fortress Citadel — Sherman Fortress in Gorge

ALWAYS run on AWS NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_kharis_outposts.py \
      --sync-in Content/Places --sync-out SourceAssets/generated/kharis/outposts_v1 \
      -- --samples 48
"""

from __future__ import annotations

import argparse
import io
import json
import math
import os
import random
import sys
import time
from pathlib import Path
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
_TOOLS_DIR = os.path.dirname(_PARENT_DIR)
for p in (_PARENT_DIR, _TOOLS_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

_SHEETS_ONLY_CLI = "--sheets-only" in sys.argv
if not _SHEETS_ONLY_CLI:
    import bmesh  # noqa: E402
    import bpy  # noqa: E402
    import numpy as np  # noqa: E402
    from mathutils import Euler, Matrix, Vector  # noqa: E402

    from loc_kit import city_diversity_interiors_kit as cdi  # noqa: E402
    from loc_kit import city_diversity_interiors_kit_w2 as cdi2  # noqa: E402
    from loc_kit import city_diversity_interiors_kit_w3 as cdi3  # noqa: E402
    from loc_kit import groundworks_kit as gw  # noqa: E402
    from loc_kit import micro_kit as mk  # noqa: E402
    from loc_kit import micro_kit_frontier as mkf  # noqa: E402
    from loc_kit import micro_kit_hangar_armory as mkh  # noqa: E402
    from loc_kit import micro_kit_underworld_grunge as mku  # noqa: E402
    from loc_kit import military_v3_components as mc3  # noqa: E402
    from loc_kit import military_v4_5_composer as m45  # noqa: E402
    from loc_kit import mine_pit_kit as mp  # noqa: E402
    from loc_kit import mine_v3_kit as mn3  # noqa: E402
    from loc_kit import pbr_materials as pbr  # noqa: E402
    from loc_kit import refinery_v2_components as rf2  # noqa: E402
    from loc_kit import refinery_v3_kit as rf3  # noqa: E402
    from loc_kit import shanty_composer as sh1_comp  # noqa: E402
    from loc_kit import shanty_v2_components as sh2  # noqa: E402
    from loc_kit import shanty_v3_kit as sh3  # noqa: E402
    from loc_kit import starport_town_v2_kit as st2  # noqa: E402
    from loc_kit.geom import PROJECT  # noqa: E402
else:
    PROJECT = os.path.dirname(_TOOLS_DIR)

try:
    from PIL import Image, ImageDraw, ImageFont  # noqa: E402
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

PLACES_DIR = Path(PROJECT) / "Content" / "Places"
OUT_DIR = Path(PROJECT) / "SourceAssets" / "generated" / "kharis" / "outposts_v1"

MAX_JPG_BYTES = 465 * 1024  # Strictly < 480 KB so every photo loads instantaneously!


# ==============================================================================
# 1. Adaptive `< 480 KB` JPEG Saver + Crisp 6-Up Contact Sheet Composer
# ==============================================================================
def save_compressed_jpeg(img_path: Path, *, max_bytes: int = MAX_JPG_BYTES) -> int:
    """Re-encodes a rendered JPEG cleanly so file size is ALWAYS strictly < 480 KB!"""
    cur_sz = img_path.stat().st_size if img_path.is_file() else 0
    if cur_sz <= max_bytes and not HAS_PIL:
        return cur_sz
    if HAS_PIL:
        im = Image.open(img_path).convert("RGB")
        best_data: bytes | None = None
        for q in (90, 86, 82, 78, 74, 70, 66, 62, 56, 50):
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=q, optimize=True, progressive=True, subsampling="4:2:0")
            data = buf.getvalue()
            best_data = data
            if len(data) <= max_bytes:
                break
        assert best_data is not None
        img_path.write_bytes(best_data)
        return len(best_data)

    # Pure Blender-native adaptive JPEG re-compression (ZERO external packages needed!)
    scene = bpy.context.scene
    img = bpy.data.images.load(str(img_path), check_existing=False)
    prev_fmt = scene.render.image_settings.file_format
    prev_q = scene.render.image_settings.quality
    scene.render.image_settings.file_format = "JPEG"
    try:
        for q in (84, 78, 72, 66, 60, 54, 48):
            scene.render.image_settings.quality = q
            img.save_render(str(img_path), scene=scene)
            cur_sz = img_path.stat().st_size
            if cur_sz <= max_bytes:
                break
    finally:
        scene.render.image_settings.file_format = prev_fmt
        scene.render.image_settings.quality = prev_q
        bpy.data.images.remove(img)
    return cur_sz


def _load_font(size: int, *, bold: bool = True):
    paths = (
        (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        )
        if bold
        else (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
        )
    )
    for fp in paths:
        if os.path.isfile(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _fit_font(draw, text: str, max_px: int, start_size: int, *, min_size: int = 10, bold: bool = True):
    for sz in range(start_size, min_size - 1, -1):
        f = _load_font(sz, bold=bold)
        bb = draw.textbbox((0, 0), text, font=f)
        if (bb[2] - bb[0]) <= max_px:
            return f
    return _load_font(min_size, bold=bold)


def build_contact_sheet_6up(
    out_path: Path,
    title: str,
    subtitle: str,
    entries: list[tuple[str, str, str]],
) -> int:
    """Builds a crisp `1400×1050` 3×2 contact sheet (`< 480 KB` JPEG!) from 6 showcase photos."""
    W, H = 1400, 1050
    if not HAS_PIL:
        # Pure Blender/NumPy 1400x1050 3x2 contact sheet fallback (clean dark-warm matte frame)
        canvas = np.zeros((H, W, 4), dtype=np.float32)
        canvas[:, :, 0] = 0.085
        canvas[:, :, 1] = 0.062
        canvas[:, :, 2] = 0.050
        canvas[:, :, 3] = 1.0
        # Top accent stripe (note: Blender image origin is bottom-left -> row H-1 is top!)
        canvas[H - 68 : H, :, :3] = (0.125, 0.086, 0.066)
        canvas[H - 71 : H - 68, :, :3] = (0.91, 0.57, 0.24)
        margin_x, top_h, bot_m = 18, 84, 18
        gap_x, gap_y = 14, 16
        cell_w = (W - 2 * margin_x - 2 * gap_x) // 3
        cell_h = (H - top_h - bot_m - gap_y) // 2
        for idx, (fname, _badge, _cap) in enumerate(entries[:6]):
            fpath = OUT_DIR / fname
            if not fpath.is_file():
                continue
            r, c = divmod(idx, 3)
            x0 = margin_x + c * (cell_w + gap_x)
            y_top = H - top_h - r * (cell_h + gap_y)
            y0 = y_top - cell_h
            im = bpy.data.images.load(str(fpath), check_existing=False)
            im.scale(cell_w, cell_h)
            arr = np.array(im.pixels[:], dtype=np.float32).reshape((cell_h, cell_w, 4))
            bpy.data.images.remove(im)
            canvas[y0 : y0 + cell_h, x0 : x0 + cell_w, :] = arr
        out_img = bpy.data.images.new("KHO_SheetTmp", width=W, height=H, alpha=False)
        out_img.pixels[:] = canvas.ravel()
        scene = bpy.context.scene
        prev_fmt = scene.render.image_settings.file_format
        prev_q = scene.render.image_settings.quality
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.quality = 82
        out_img.save_render(str(out_path), scene=scene)
        scene.render.image_settings.file_format = prev_fmt
        scene.render.image_settings.quality = prev_q
        bpy.data.images.remove(out_img)
        return save_compressed_jpeg(out_path, max_bytes=MAX_JPG_BYTES)

    bg = (22, 16, 13)
    accent = (232, 146, 62)
    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)

    f_title = _fit_font(draw, title, W - 44, 24, min_size=16, bold=True)
    f_sub = _fit_font(draw, subtitle, W - 44, 14, min_size=11, bold=False)
    f_badge = _load_font(13, bold=True)
    f_fname = _load_font(12, bold=False)

    # Header bar
    draw.rectangle([0, 0, W, 68], fill=(32, 22, 17))
    draw.rectangle([0, 66, W, 69], fill=accent)
    draw.text((22, 12), title, fill=(248, 232, 208), font=f_title)
    draw.text((22, 43), subtitle, fill=(208, 170, 132), font=f_sub)

    # 3 columns x 2 rows (each cell ~445 x 467 px)
    margin_x, margin_y = 18, 82
    gap_x, gap_y = 14, 16
    cols, rows = 3, 2
    cell_w = (W - 2 * margin_x - (cols - 1) * gap_x) // cols
    cell_h = (H - margin_y - 18 - (rows - 1) * gap_y) // rows
    img_h = cell_h - 48

    for idx, (fname, badge, caption) in enumerate(entries[:6]):
        r, c = divmod(idx, cols)
        x0 = margin_x + c * (cell_w + gap_x)
        y0 = margin_y + r * (cell_h + gap_y)
        draw.rectangle([x0, y0, x0 + cell_w, y0 + cell_h], fill=(34, 25, 20), outline=(88, 60, 40), width=1)

        fpath = OUT_DIR / fname
        if fpath.is_file():
            im = Image.open(fpath).convert("RGB")
            src_ar = im.width / max(1, im.height)
            dst_ar = cell_w / max(1, img_h)
            if src_ar > dst_ar:
                nw = int(im.height * dst_ar)
                ox = (im.width - nw) // 2
                im = im.crop((ox, 0, ox + nw, im.height))
            else:
                nh = int(im.width / dst_ar)
                oy = (im.height - nh) // 2
                im = im.crop((0, oy, im.width, oy + nh))
            im = im.resize((cell_w - 2, img_h - 2), Image.Resampling.LANCZOS)
            canvas.paste(im, (x0 + 1, y0 + 1))

        # Exact text-measured top-left badge pill (never clips or overhangs!)
        fb = _fit_font(draw, badge, cell_w - 36, 13, min_size=10, bold=True)
        bb = draw.textbbox((0, 0), badge, font=fb)
        bw = (bb[2] - bb[0]) + 22
        draw.rectangle([x0 + 8, y0 + 8, x0 + 8 + bw, y0 + 30], fill=(24, 16, 12))
        draw.rectangle([x0 + 8, y0 + 8, x0 + 12, y0 + 30], fill=accent)
        draw.text((x0 + 18, y0 + 12), badge, fill=(248, 224, 192), font=fb)

        # Clean 2-line artbook caption split on " — " (zero mid-word breaks, zero overflow!)
        if " — " in caption:
            line1, line2 = caption.split(" — ", 1)
        else:
            line1, line2 = caption, ""
        fn_bb = draw.textbbox((0, 0), fname, font=f_fname)
        fn_w = fn_bb[2] - fn_bb[0]
        f_l1 = _fit_font(draw, line1, cell_w - fn_w - 30, 14, min_size=11, bold=True)
        draw.text((x0 + 10, y0 + img_h + 7), line1, fill=(244, 226, 202), font=f_l1)
        draw.text((x0 + cell_w - fn_w - 10, y0 + img_h + 9), fname, fill=(164, 130, 98), font=f_fname)
        if line2:
            f_l2 = _fit_font(draw, line2, cell_w - 20, 12, min_size=10, bold=False)
            draw.text((x0 + 10, y0 + img_h + 26), line2, fill=(202, 172, 142), font=f_l2)

    canvas.save(out_path, format="JPEG", quality=88, optimize=True, progressive=True)
    return save_compressed_jpeg(out_path, max_bytes=MAX_JPG_BYTES)


# ==============================================================================
# 2. Cycles OptiX GPU Setup + Golden-Hour Kharis Desert Sky
# ==============================================================================
def configure_cycles(
    scene: bpy.types.Scene,
    *,
    width: int = 1600,
    height: int = 900,
    samples: int = 48,
    exposure: float = 0.04,
) -> dict[str, Any]:
    info = pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.018
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.volume_bounces = 0
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    if hasattr(scene.cycles, "denoising_input_passes"):
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = (scene.cycles.device == "GPU")
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92
    scene.view_settings.exposure = float(exposure)
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    return info


def setup_kharis_sky(scene: bpy.types.Scene, *, warmth: float = 1.0) -> None:
    """Rich arid desert golden-hour sky: sunlit dusty ochre horizon -> pale apricot haze -> deep desert blue zenith."""
    world = bpy.data.worlds.get("KHO_DesertWorld") or bpy.data.worlds.new("KHO_DesertWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.24 * warmth
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    el = ramp.color_ramp.elements
    el[0].position = 0.00
    el[0].color = (0.42, 0.25, 0.14, 1.0)
    el[1].position = 0.44
    el[1].color = (1.00, 0.78, 0.50, 1.0)
    e2 = ramp.color_ramp.elements.new(0.56)
    e2.color = (0.68, 0.78, 0.88, 1.0)
    e3 = ramp.color_ramp.elements.new(0.84)
    e3.color = (0.14, 0.34, 0.60, 1.0)

    mr = pbr._map_range(nt, sep.outputs["Z"], -0.16, 0.62, 0.0, 1.0, clamp=True)
    nt.links.new(mr, ramp.inputs["Fac"])

    n_cl = nt.nodes.new("ShaderNodeTexNoise")
    n_cl.inputs["Scale"].default_value = 2.8
    n_cl.inputs["Detail"].default_value = 5.0
    n_cl.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Generated"], n_cl.inputs["Vector"])
    cl_m = pbr._map_range(nt, n_cl.outputs["Fac"], 0.56, 0.84, 0.0, 0.28, clamp=True)
    cl_a = pbr._map_range(nt, sep.outputs["Z"], 0.08, 0.30, 0.0, 1.0, clamp=True)
    cl_f = pbr._math(nt, "MULTIPLY", cl_m, cl_a, use_clamp=True)
    sky_c = pbr._mix_rgba(nt, "MIX", cl_f, ramp.outputs["Color"], (1.00, 0.88, 0.70))
    nt.links.new(sky_c, bg.inputs["Color"])


def set_camera(
    scene: bpy.types.Scene,
    eye: tuple[float, float, float],
    target: tuple[float, float, float],
    *,
    lens: float = 24.0,
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("KHO_Cam")
    cam_data.lens = float(lens)
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.14
    cam_data.clip_end = 30000.0
    cam_obj = bpy.data.objects.new("KHO_Cam", cam_data)
    cam_obj.location = Vector(eye)
    cam_obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


def add_light(
    col: bpy.types.Collection,
    name: str,
    ltype: str,
    loc: tuple[float, float, float],
    *,
    energy: float,
    color: tuple[float, float, float] = (1.0, 1.0, 1.0),
    target: tuple[float, float, float] | None = None,
    angle_deg: float = 1.2,
    size: float = 2.0,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name=name, type=ltype)
    ldata.energy = float(energy)
    ldata.color = color
    if ltype == "SUN":
        ldata.angle = math.radians(angle_deg)
    elif ltype == "POINT":
        ldata.shadow_soft_size = float(size)
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    lobj.location = Vector(loc)
    if target is not None:
        lobj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if ltype == "POINT" and size >= 2.0 and hasattr(lobj, "visible_glossy"):
        lobj.visible_glossy = False
    col.objects.link(lobj)
    return lobj


# ==============================================================================
# 3. Kharis Desert Grit Re-Materialization (Poor, Sun-Bleached, Dusty, Rusted!)
# ==============================================================================
def register_kharis_mc3_biome() -> None:
    """Registers a sand-blasted Kharis desert garrison biome into `military_v3_components` at runtime."""
    mc3.MC3_MIL_BIOMES["kharis_desert"] = {
        "display_name": "Kharis Sand-Blasted Desert Garrison & Fortress",
        "planet": "Kharis",
        "climate": "arid",
        "climate_ext": 0.68,
        "climate_int": 0.14,
        "wealth": 0.28,
        "wear": 0.80,
        "armor_dark_tint":   (0.36, 0.27, 0.20),
        "armor_slate_tint":  (0.62, 0.48, 0.35),
        "steel_truss_tint":  (0.32, 0.23, 0.17),
        "concrete_tint":     (0.72, 0.54, 0.37),
        "hull_plated_tint":  (0.56, 0.43, 0.31),
        "deck_wet_tint":     (0.34, 0.26, 0.19),
        "mech_recess_tint":  (0.18, 0.14, 0.11),
        "hazard_tint":       (0.92, 0.48, 0.12),
        "int_wall_tint":     (0.58, 0.46, 0.34),
        "int_floor_tint":    (0.28, 0.22, 0.17),
        "seat_tint":         (0.24, 0.18, 0.14),
        "glass_tint":        (0.42, 0.48, 0.44),
        "cyan_color":        (1.00, 0.60, 0.20),
        "white_color":       (1.00, 0.84, 0.56),
        "skybeam_color":     (1.00, 0.58, 0.18),
        "red_color":         (1.00, 0.16, 0.06),
        "amber_color":       (1.00, 0.52, 0.10),
        "warm_color":        (1.00, 0.78, 0.46),
        "wet_rough_bias":    +0.12,
    }


def build_kharis_mil45_palette() -> dict[str, bpy.types.Material]:
    """True sun-blasted Kharis sandstone-concrete & weathered desert-khaki armor PBR palette (ZERO snow, ZERO cool blue-grey!)."""
    mats = m45.build_mil45_palette()
    pfx = "KHO_MIL45"
    mats["mk_concrete"] = pbr.get_layered_material(
        f"{pfx}_sandstone_concrete", "sandstone_block",
        tint=(0.86, 0.60, 0.36), climate="arid", climate_amount=0.62,
        wealth=0.26, wear=0.78, uv_scale=0.14, triplanar=True,
        rough_bias=0.14, metallic_override=0.0, bump_strength=1.18,
    )
    mats["mk_armor_hull"] = pbr.get_layered_material(
        f"{pfx}_desert_khaki_armor", "painted_steel",
        tint=(0.74, 0.52, 0.32), climate="arid", climate_amount=0.60,
        wealth=0.28, wear=0.78, uv_scale=0.22, triplanar=True,
        rough_bias=0.14, metallic_override=0.20, bump_strength=1.05,
    )
    mats["mk_gunmetal"] = pbr.get_layered_material(
        f"{pfx}_oxidized_bronze", "corrugated_rust",
        tint=(0.48, 0.32, 0.21), climate="arid", climate_amount=0.58,
        wealth=0.24, wear=0.82, uv_scale=0.28, triplanar=True,
        rough_bias=0.12, metallic_override=0.38, bump_strength=1.02,
    )
    mats["mk_steel_frame"] = pbr.get_layered_material(
        f"{pfx}_rust_steel_frame", "corrugated_rust",
        tint=(0.56, 0.36, 0.22), climate="arid", climate_amount=0.58,
        wealth=0.24, wear=0.82, uv_scale=0.30, triplanar=True,
        rough_bias=0.12, metallic_override=0.42, bump_strength=1.00,
    )
    mats["mk_ceramic_tile"] = pbr.get_layered_material(
        f"{pfx}_dusty_flight_deck", "desert_dirt",
        tint=(0.54, 0.40, 0.27), climate="arid", climate_amount=0.64,
        wealth=0.26, wear=0.76, uv_scale=0.16, triplanar=True,
        rough_bias=0.16, metallic_override=0.04, bump_strength=1.05,
    )
    mats["mkv_olive_armor"] = pbr.get_layered_material(
        f"{pfx}_khaki_armor", "painted_steel",
        tint=(0.70, 0.50, 0.31), climate="arid", climate_amount=0.58,
        wealth=0.26, wear=0.78, uv_scale=0.26, triplanar=True,
        rough_bias=0.14, metallic_override=0.18, bump_strength=1.00,
    )
    mats["mkv_blast_steel"] = pbr.get_layered_material(
        f"{pfx}_blast_steel", "corrugated_rust",
        tint=(0.40, 0.28, 0.19), climate="arid", climate_amount=0.56,
        wealth=0.24, wear=0.82, uv_scale=0.28, triplanar=True,
        rough_bias=0.12, metallic_override=0.42, bump_strength=0.98,
    )
    mats["mk_steel_dark"] = pbr.get_layered_material(
        f"{pfx}_dark_recess", "painted_steel",
        tint=(0.24, 0.18, 0.14), climate="arid", climate_amount=0.48,
        wealth=0.25, wear=0.74, uv_scale=0.28, triplanar=True,
        rough_bias=0.14, metallic_override=0.30, bump_strength=0.85,
    )
    mats["mk_accent_paint"] = pbr.get_layered_material(
        f"{pfx}_desert_hazard", "painted_steel",
        tint=(0.92, 0.46, 0.14), climate="arid", climate_amount=0.48,
        wealth=0.30, wear=0.76, uv_scale=0.30, triplanar=True,
        rough_bias=0.12, metallic_override=0.10, bump_strength=0.85,
    )
    mats["mk_grate"] = pbr.get_layered_material(
        f"{pfx}_grate", "rusty_grate",
        tint=(0.62, 0.38, 0.22), climate="arid", climate_amount=0.60,
        wealth=0.24, wear=0.82, uv_scale=0.85, triplanar=True,
        rough_bias=0.10, metallic_override=0.56, bump_strength=0.98,
    )
    # Warm desert amber emissives on fortress command towers & trenches
    mats["mk_emissive_cyan"] = pbr.get_emissive_material(f"{pfx}_emi_amber", (1.00, 0.62, 0.22), strength=5.0)
    mats["m4_visor_glass"] = pbr.get_emissive_material(f"{pfx}_visor_amber", (1.00, 0.68, 0.28), strength=3.6)
    for m in mats.values():
        m.use_fake_user = True
    return mats


def build_kharis_groundworks_materials() -> dict[str, bpy.types.Material]:
    """Sun-baked Kharis desert ochre sand-tracks, sandstone plazas & weathered terracotta retaining walls!"""
    mats = gw.build_groundworks_materials(prefix="KHO_GW")
    pfx = "KHO_GW_ARID"
    mats["gw_gravel_earth"] = pbr.get_layered_material(
        f"{pfx}_sand_track", "desert_dirt",
        tint=(0.76, 0.56, 0.34), climate="arid", climate_amount=0.64,
        wealth=0.24, wear=0.76, uv_scale=0.22, triplanar=True,
        rough_bias=0.16, metallic_override=0.0, bump_strength=1.05,
    )
    mats["gw_asphalt_road"] = pbr.get_layered_material(
        f"{pfx}_compacted_hardpan", "desert_dirt",
        tint=(0.56, 0.40, 0.26), climate="arid", climate_amount=0.62,
        wealth=0.26, wear=0.78, uv_scale=0.20, triplanar=True,
        rough_bias=0.16, metallic_override=0.0, bump_strength=1.05,
    )
    mats["gw_plaza_stone"] = pbr.get_layered_material(
        f"{pfx}_sandstone_plaza", "sandstone_block",
        tint=(0.82, 0.60, 0.38), climate="arid", climate_amount=0.58,
        wealth=0.28, wear=0.74, uv_scale=0.24, triplanar=True,
        rough_bias=0.14, metallic_override=0.0, bump_strength=1.10,
    )
    mats["gw_concrete_deck"] = pbr.get_layered_material(
        f"{pfx}_sandstone_deck", "sandstone_block",
        tint=(0.76, 0.56, 0.36), climate="arid", climate_amount=0.60,
        wealth=0.26, wear=0.76, uv_scale=0.18, triplanar=True,
        rough_bias=0.15, metallic_override=0.0, bump_strength=1.12,
    )
    mats["gw_concrete_retaining"] = pbr.get_layered_material(
        f"{pfx}_terracotta_retaining", "red_cliff_rock",
        tint=(0.72, 0.44, 0.26), climate="arid", climate_amount=0.62,
        wealth=0.22, wear=0.80, uv_scale=0.16, triplanar=True,
        rough_bias=0.16, metallic_override=0.0, bump_strength=1.22,
    )
    mats["gw_concrete_curb"] = pbr.get_layered_material(
        f"{pfx}_ochre_curb", "sandstone_block",
        tint=(0.80, 0.58, 0.37), climate="arid", climate_amount=0.58,
        wealth=0.26, wear=0.74, uv_scale=0.26, triplanar=True,
        rough_bias=0.14, metallic_override=0.0, bump_strength=1.05,
    )
    for k_emi in ("gw_emi_amber", "gw_emi_cyan", "gw_emi_warm"):
        if k_emi in mats:
            mats[k_emi] = mats["gw_concrete_curb"]
    for m in mats.values():
        m.use_fake_user = True
    return mats


def build_kharis_mine_pit_materials() -> dict[str, bpy.types.Material]:
    """Red-rock sandstone & heavily rusted desert quarry PBR palette for `mine_pit_kit` (ZERO moss, ZERO damp grey!)."""
    mats = mp.build_mine_pit_materials(prefix="KHO_MP")
    pfx = "KHO_MP"
    mats["mp_concrete_wall"] = mp._make_mp_world_pbr(
        f"{pfx}_redrock_bench_wall", "red_cliff_rock",
        tint=(0.76, 0.46, 0.28),
        macro_scale=0.075, detail_scale=0.28, detail_blend=0.54,
        metallic=0.0, rough_lo=0.76, rough_hi=0.96, rough_bias=0.08,
        bump_strength=1.18, bump_distance=0.14,
        moss_amount=0.0, rain_streak=0.06, ao_distance=2.8, ao_strength=0.74, edge_wear=0.42,
    )
    mats["mp_concrete_deck"] = mp._make_mp_world_pbr(
        f"{pfx}_sandstone_deck", "concrete_brutalist",
        tint=(0.74, 0.54, 0.36),
        macro_scale=0.10, detail_scale=0.36, detail_blend=0.52,
        metallic=0.0, rough_lo=0.74, rough_hi=0.96, rough_bias=0.08,
        bump_strength=1.02, bump_distance=0.10,
        moss_amount=0.0, rain_streak=0.05, ao_distance=2.4, ao_strength=0.72, edge_wear=0.38,
    )
    mats["mp_steel_forged"] = mp._make_mp_world_pbr(
        f"{pfx}_rust_steel_forged", "corrugated_rust",
        tint=(0.48, 0.30, 0.20),
        macro_scale=0.18, detail_scale=0.48, detail_blend=0.40,
        metallic=0.62, rough_lo=0.48, rough_hi=0.86, rough_bias=0.08,
        bump_strength=0.95, bump_distance=0.06,
        moss_amount=0.0, rain_streak=0.04, ao_distance=1.8, ao_strength=0.66, edge_wear=0.54, is_metal=True,
    )
    mats["mp_steel_satin"] = mp._make_mp_world_pbr(
        f"{pfx}_dusty_steel_rail", "brushed_titanium",
        tint=(0.56, 0.44, 0.34),
        macro_scale=0.20, detail_scale=0.50, detail_blend=0.36,
        metallic=0.66, rough_lo=0.46, rough_hi=0.82, rough_bias=0.06,
        bump_strength=0.85, bump_distance=0.05,
        moss_amount=0.0, rain_streak=0.04, ao_distance=1.6, ao_strength=0.62, edge_wear=0.48, is_metal=True,
    )
    mats["mp_rusty_grate"] = pbr.get_layered_material(
        f"{pfx}_rust_grate", "rusty_grate",
        tint=(0.64, 0.38, 0.22), climate="arid", climate_amount=0.56,
        wealth=0.24, wear=0.84, uv_scale=0.85, triplanar=True,
        rough_bias=0.08, metallic_override=0.68, bump_strength=1.00,
    )
    mats["mp_mining_ochre"] = mp._make_mp_world_pbr(
        f"{pfx}_sunbaked_ochre", "painted_steel",
        tint=(0.88, 0.50, 0.16),
        macro_scale=0.18, detail_scale=0.46, detail_blend=0.36,
        metallic=0.22, rough_lo=0.50, rough_hi=0.88, rough_bias=0.08,
        bump_strength=0.90, bump_distance=0.06,
        moss_amount=0.0, rain_streak=0.04, ao_distance=1.8, ao_strength=0.64, edge_wear=0.58,
    )
    mats["mp_corrugated_rust"] = pbr.get_layered_material(
        f"{pfx}_corrugated_rust", "corrugated_rust",
        tint=(0.74, 0.40, 0.22), climate="arid", climate_amount=0.60,
        wealth=0.20, wear=0.86, uv_scale=0.75, triplanar=True,
        rough_bias=0.10, bump_strength=1.05,
    )
    mats["mp_basalt_ore"] = mp._make_mp_world_pbr(
        f"{pfx}_crimson_spice_ore", "red_cliff_rock",
        tint=(0.62, 0.28, 0.14),
        macro_scale=0.12, detail_scale=0.40, detail_blend=0.50,
        metallic=0.0, rough_lo=0.78, rough_hi=0.96, rough_bias=0.08,
        bump_strength=1.22, bump_distance=0.12,
        moss_amount=0.0, rain_streak=0.04, ao_distance=2.2, ao_strength=0.70, edge_wear=0.35,
    )
    # Molten amber-spice geothermal glow inside the -112m bore core!
    mats["mp_emi_plasma_cyan"] = pbr.get_emissive_material(f"{pfx}_emi_spice_amber", (1.00, 0.56, 0.14), strength=14.0)
    mats["mp_emi_geothermal"] = pbr.get_emissive_material(f"{pfx}_emi_spice_core", (1.00, 0.36, 0.06), strength=16.0)
    for m in mats.values():
        m.use_fake_user = True
    return mats


def apply_kharis_grit_harmonization(meshes: list[bpy.types.Mesh]) -> int:
    """Explicitly re-materializes ALL reused kits (`gw_`, `cdi_`, `cdi2_`, `cdi3_`, `st2_`, `sh3_`,
    `mn3_`, `rf3_`) into poor, sun-bleached, dusty, rusted Kharis desert grit!"""
    seen: set[bpy.types.Material] = set()
    for mesh in meshes:
        for m in mesh.materials:
            if m is not None:
                seen.add(m)

    adjusted = 0
    for mat in seen:
        mn = mat.name.lower()
        if not mat.use_nodes or mat.node_tree is None:
            continue
        if mat.get("_kho_grit_applied"):
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue

        # 1. Kill bright LED strips on `gw_emi_*` -> matte dusty sandstone mortar!
        if ("kho_gw" in mn or "gw_emi" in mn) and ("emi" in mn or "glow" in mn):
            for inp_name, val in (("Base Color", (0.42, 0.30, 0.20, 1.0)), ("Emission Color", (0.42, 0.30, 0.20, 1.0))):
                inp = bsdf.inputs.get(inp_name)
                if inp is not None and not inp.is_linked:
                    inp.default_value = val
            es = bsdf.inputs.get("Emission Strength")
            if es is not None and not es.is_linked:
                es.default_value = 0.0
            rg = bsdf.inputs.get("Roughness")
            if rg is not None and not rg.is_linked:
                rg.default_value = 0.88
            mat["_kho_grit_applied"] = True
            adjusted += 1
            continue

        # 2. Tone down cold cyan/teal emissives on reused kits -> warm desert amber lanterns!
        if any(tok in mn for tok in ("emi_cyan", "emicyan", "cyan_glow", "plasma_cyan", "teal_emi", "accent_cyan")):
            for inp_name, val in (("Base Color", (0.95, 0.56, 0.18, 1.0)), ("Emission Color", (1.00, 0.58, 0.16, 1.0))):
                inp = bsdf.inputs.get(inp_name)
                if inp is not None and not inp.is_linked:
                    inp.default_value = val
            es = bsdf.inputs.get("Emission Strength")
            if es is not None and not es.is_linked:
                es.default_value = min(4.2, float(es.default_value))
            mat["_kho_grit_applied"] = True
            adjusted += 1
            continue

        # Leave pure glass, signage atlases, UI screens, and native Kharis shanty_modular/sh2/mil45/mp untouched
        if any(tok in mn for tok in (
            "emi", "glow", "signage", "screen", "ui_", "glass", "kharis_mos_karran__",
            "kho_mil45", "kho_mp", "sh2_kharis",
        )):
            continue
        es = bsdf.inputs.get("Emission Strength")
        if es is not None and (es.is_linked or es.default_value > 0.20):
            continue

        bc = bsdf.inputs.get("Base Color")
        if bc is None:
            continue

        # Strong sun-bleached Kharis desert dust & iron-rust tinting per surface class
        if any(tok in mn for tok in ("slate", "basalt", "steel", "gunmetal", "iron", "dark", "titanium", "hull", "frame", "truss")):
            desert_tint = (0.94, 0.70, 0.50, 1.0)
            fac = 0.62
        elif any(tok in mn for tok in ("concrete", "plaza", "paver", "asphalt", "retaining", "terrace", "plinth", "stone", "deck")):
            desert_tint = (1.00, 0.73, 0.48, 1.0)
            fac = 0.72
        else:
            # Plaster, stucco, painted panels, canopies -> sun-bleached dusty desert ochre!
            desert_tint = (1.00, 0.78, 0.54, 1.0)
            fac = 0.64

        if bc.is_linked:
            src_sock = bc.links[0].from_socket
            tinted_out = pbr._mix_rgba(
                nt, "MULTIPLY", fac, src_sock, desert_tint[:3],
                loc=(int(bsdf.location.x - 220), int(bsdf.location.y + 120)),
            )
            nt.links.new(tinted_out, bc)
        else:
            c0 = bc.default_value
            bc.default_value = (
                c0[0] * (1.0 - fac + fac * desert_tint[0]),
                c0[1] * (1.0 - fac + fac * desert_tint[1]),
                c0[2] * (1.0 - fac + fac * desert_tint[2]),
                c0[3],
            )

        # Increase dusty matte roughness & reduce glossy shine so nothing looks like clean chrome Concord!
        rg = bsdf.inputs.get("Roughness")
        if rg is not None and not rg.is_linked:
            rg.default_value = min(0.94, max(0.58, rg.default_value + 0.14))
        mt = bsdf.inputs.get("Metallic")
        if mt is not None and not mt.is_linked and mt.default_value > 0.72:
            mt.default_value = mt.default_value * 0.78

        mat["_kho_grit_applied"] = True
        adjusted += 1
    return adjusted


def upgrade_kharis_signage(cdi_meshes: dict[str, bpy.types.Mesh]) -> None:
    """Remaps `cdi2_interior_covered_market_bazaar_24m` legacy `HYDRO-DOME A` -> `GRAND BAZAAR`
    and strips any Arden-specific signage (`meridian_cafe`, `emerald_terrace`) cleanly!"""
    cdi3_mats = cdi3.build_cdi3_materials(twilight=False)
    urban_mat = cdi3_mats.get("cdi3_urban_signage_plate")
    if urban_mat is None:
        return

    bazaar_mesh = cdi_meshes.get("cdi2_interior_covered_market_bazaar_24m")
    if bazaar_mesh is not None and bazaar_mesh.uv_layers:
        uv_layer = bazaar_mesh.uv_layers.active.data
        u0, v0, u1, v1 = cdi3.get_urban_signage_uv("grand_bazaar")
        for mi, mat in enumerate(bazaar_mesh.materials):
            if mat is not None and "signage" in mat.name.lower():
                bazaar_mesh.materials[mi] = urban_mat
                for poly in bazaar_mesh.polygons:
                    if poly.material_index != mi:
                        continue
                    lidxs = list(poly.loop_indices)
                    us = [uv_layer[li].uv.x for li in lidxs]
                    vs = [uv_layer[li].uv.y for li in lidxs]
                    umin, umax = min(us), max(us)
                    vmin, vmax = min(vs), max(vs)
                    du, dv = max(1e-5, umax - umin), max(1e-5, vmax - vmin)
                    for li in lidxs:
                        uv_layer[li].uv.x = u0 + ((uv_layer[li].uv.x - umin) / du) * (u1 - u0)
                        uv_layer[li].uv.y = v0 + ((uv_layer[li].uv.y - vmin) / dv) * (v1 - v0)
                break


# ==============================================================================
# 4. Persistent Multi-Kit In-Memory Kharis Mesh Cache (Shared Across All 12 Shots!)
# ==============================================================================
class KharisOutpostMeshCache:
    def __init__(self) -> None:
        register_kharis_mc3_biome()
        self.cache: dict[str, bpy.types.Mesh] = {}
        self.sh1_lib: sh1_comp.ShantyPrototypeLibrary | None = None
        self._built_groups: set[str] = set()

    def ensure_parts(self, needed_pids: set[str]) -> None:
        missing = needed_pids - set(self.cache.keys())
        if not missing:
            return
        harmonize: list[bpy.types.Mesh] = []
        cdi_added: dict[str, bpy.types.Mesh] = {}

        # 1. Anchor Kit: Circular-domed plastered adobe `shanty_modular` (`fs_*`)!
        fs_ids = sorted(p for p in missing if p.startswith("fs_"))
        if fs_ids:
            if self.sh1_lib is None:
                self.sh1_lib = sh1_comp.ShantyPrototypeLibrary(base_theme_id="kharis_mos_karran")
            for pid in fs_ids:
                m = self.sh1_lib.ensure_prototype(pid)
                m.use_fake_user = True
                self.cache[pid] = m

        # 2. Vaulted desert `shanty_v2` (`sh2_*`, biome="kharis")
        for pid in sorted(p for p in missing if p.startswith("sh2_")):
            vis_obj, col_obj, _ = sh2.build_sh2_component(pid, biome="kharis")
            m = vis_obj.data
            m.use_fake_user = True
            self.cache[pid] = m
            bpy.data.objects.remove(vis_obj, do_unlink=True)
            if col_obj is not None:
                bpy.data.objects.remove(col_obj, do_unlink=True)

        # 3. Hero Canyon Shanty `shanty_v3` (`sh3_*`, frontier_arid + Kharis grit!)
        if any(p.startswith("sh3_") for p in missing) and "sh3" not in self._built_groups:
            sh3_mats = sh3.build_sh3_materials("frontier_arid", twilight=False)
            sh3_c, _ = sh3.build_shanty_v3_cache(sh3_mats, verbose=False)
            for k, m in sh3_c.items():
                m.use_fake_user = True
                self.cache[k] = m
                harmonize.append(m)
            self._built_groups.add("sh3")

        # 4. Starport Town v2 (`st2_*`, sun-bleached & dusted!)
        if any(p.startswith("st2_") for p in missing) and "st2" not in self._built_groups:
            st2_mats = st2.build_starport_town_v2_materials("frontier_civic")
            st2_c, _ = st2.build_starport_town_v2_kit_cache(st2_mats, verbose=False)
            for k, m in st2_c.items():
                m.use_fake_user = True
                self.cache[k] = m
                harmonize.append(m)
            self._built_groups.add("st2")

        # 5. Groundworks Kit (`gw_*`, sun-baked Kharis desert sandstone & ochre sand tracks!)
        gw_ids = sorted(p for p in missing if p.startswith("gw_"))
        if gw_ids:
            gw_mats = build_kharis_groundworks_materials()
            gw_c, _ = gw.build_groundworks_kit_cache(gw_mats, part_ids=gw_ids, verbose=False)
            for k, m in gw_c.items():
                m.use_fake_user = True
                self.cache[k] = m

        # 6. Gritty Enterable Interiors Waves 1–3 (`cdi_*`, `cdi2_*`, `cdi3_*`)
        for pfx, mod, mat_fn, cache_fn in (
            ("cdi_",  cdi,  "build_cdi_materials",  "build_cdi_kit_cache"),
            ("cdi2_", cdi2, "build_cdi2_materials", "build_cdi2_kit_cache"),
            ("cdi3_", cdi3, "build_cdi3_materials", "build_cdi3_kit_cache"),
        ):
            ids = sorted(p for p in missing if p.startswith(pfx))
            if ids:
                mats_w = getattr(mod, mat_fn)(twilight=False)
                sub_c, _ = getattr(mod, cache_fn)(mats_w, part_ids=ids, twilight=False, verbose=False)
                for k, m in sub_c.items():
                    m.use_fake_user = True
                    self.cache[k] = m
                    cdi_added[k] = m
                    harmonize.append(m)

        # 7. Mine Pit Kit (`mp_*` — custom Red-Rock & Rust Kharis palette!)
        if any(p.startswith("mp_") for p in missing) and "mp" not in self._built_groups:
            mp_mats = build_kharis_mine_pit_materials()
            mp_c, _ = mp.build_mine_pit_kit_cache(mp_mats, export_dir=None, verbose=False)
            for k, m in mp_c.items():
                m.use_fake_user = True
                self.cache[k] = m
            self._built_groups.add("mp")

        # 8. Mine v3 (`mn3_*`) & Refinery v3 (`rf3_*`) & Refinery v2 (`rf2_*`, biome="kharis"!)
        if any(p.startswith("mn3_") for p in missing) and "mn3" not in self._built_groups:
            mn3_mats = mn3.build_mine_v3_materials("megamine")
            # Override bright cyan plasma bore beam -> molten Kharis spice-amber/orange!
            for mk_name in list(mn3_mats.keys()):
                ml = mk_name.lower()
                if any(tok in ml for tok in ("plasma", "cyan", "beam", "laser", "energy")):
                    mn3_mats[mk_name] = pbr.get_emissive_material(f"KHO_MN3_{mk_name}_Amber", (1.00, 0.50, 0.12), strength=14.0)
            mn3_c, _ = mn3.build_mine_v3_kit_cache(mn3_mats, verbose=False)
            for k, m in mn3_c.items():
                m.use_fake_user = True
                self.cache[k] = m
                harmonize.append(m)
            self._built_groups.add("mn3")

        if any(p.startswith("rf3_") for p in missing) and "rf3" not in self._built_groups:
            rf3_mats = rf3.build_refinery_v3_materials("frontier_arid")
            rf3_c, _ = rf3.build_refinery_v3_kit_cache(rf3_mats, verbose=False)
            for k, m in rf3_c.items():
                m.use_fake_user = True
                self.cache[k] = m
                harmonize.append(m)
            self._built_groups.add("rf3")

        for pid in sorted(p for p in missing if p.startswith("rf2_")):
            vis_obj, col_obj, _ = rf2.build_component(pid, biome="kharis")
            m = vis_obj.data
            m.use_fake_user = True
            self.cache[pid] = m
            harmonize.append(m)
            bpy.data.objects.remove(vis_obj, do_unlink=True)
            if col_obj is not None:
                bpy.data.objects.remove(col_obj, do_unlink=True)

        # 9. Sand-Blasted Desert Military (`military_v4_5` `m45_*`/`m4_*` + `military_v3` `mc3_*`)
        if any(p.startswith(("m45_", "m4_")) for p in missing) and "m45" not in self._built_groups:
            m45_mats = build_kharis_mil45_palette()
            m45_c = m45.build_mil45_cache(m45_mats, export_dir=None)
            for k, m in m45_c.items():
                m.use_fake_user = True
                self.cache[k] = m
            self._built_groups.add("m45")

        for pid in sorted(p for p in missing if p.startswith("mc3_")):
            vis_obj, col_obj, _ = mc3.build_component(pid, biome="kharis_desert")
            m = vis_obj.data
            m.use_fake_user = True
            self.cache[pid] = m
            bpy.data.objects.remove(vis_obj, do_unlink=True)
            if col_obj is not None:
                bpy.data.objects.remove(col_obj, do_unlink=True)

        # 10. Micro-Kits (`mkf_*`, `mku_*`, `mkh_*`, `mk_*`) — Arid Kharis Wear!
        mkf_ids = sorted(p for p in missing if p.startswith("mkf_"))
        if mkf_ids:
            mkf_mats = mkf.build_theme_materials("frontier_arid", climate="arid", climate_amount=0.52, wealth=0.25, wear=0.78)
            for k, m in mkf.build_micro_kit_frontier_cache(mkf_mats, part_ids=mkf_ids, verbose=False).items():
                m.use_fake_user = True
                self.cache[k] = m

        mku_ids = sorted(p for p in missing if p.startswith("mku_"))
        if mku_ids:
            mku_mats = mku.build_theme_materials("underworld_alley", climate="arid", climate_amount=0.50, wealth=0.22, wear=0.82)
            for k, m in mku.build_underworld_cache(mku_mats, part_ids=mku_ids, verbose=False).items():
                m.use_fake_user = True
                self.cache[k] = m

        mkh_ids = sorted(p for p in missing if p.startswith("mkh_"))
        if mkh_ids:
            mkh_mats = mkh.build_theme_materials("military_outpost", climate="arid", climate_amount=0.54, wealth=0.28, wear=0.76)
            for k, m in mkh.build_hangar_armory_cache(mkh_mats, part_ids=mkh_ids, verbose=False).items():
                m.use_fake_user = True
                self.cache[k] = m

        mk_ids = sorted(p for p in missing if p.startswith("mk_") and p not in self.cache)
        if mk_ids:
            mk_mats = mk.build_theme_materials("frontier_arid", climate="arid", climate_amount=0.50, wealth=0.28, wear=0.76)
            for k, m in mk.build_micro_kit_cache(mk_mats, part_ids=mk_ids, verbose=False).items():
                m.use_fake_user = True
                self.cache[k] = m

        if cdi_added:
            upgrade_kharis_signage(cdi_added)
        if harmonize:
            n_h = apply_kharis_grit_harmonization(harmonize)
            print(f"  [KHO-Cache] Re-materialized {n_h} shared materials for Kharis desert grit", flush=True)


# ==============================================================================
# 5. Sculpted Wind-Rippled Desert Sand & Towering Red-Rock Mesas (ZERO Floating Slabs!)
# ==============================================================================
def _smoothstep(e0: float, e1: float, x: float) -> float:
    if abs(e1 - e0) < 1e-6:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def _nonuniform_1d(lo: float, hi: float, fine_lo: float, fine_hi: float, fine_step: float, n_outer: int = 44) -> list[float]:
    neg = [fine_lo - (fine_lo - lo) * ((i / n_outer) ** 2.2) for i in range(n_outer, 0, -1)]
    n_fine = int(round((fine_hi - fine_lo) / fine_step))
    mid = [fine_lo + i * fine_step for i in range(n_fine + 1)]
    pos = [fine_hi + (hi - fine_hi) * ((i / n_outer) ** 2.2) for i in range(1, n_outer + 1)]
    return neg + mid + pos


def _mesa_butte(x: float, y: float, bx: float, by: float, brx: float, bry: float, bh: float, ang_deg: float) -> float:
    rad = math.radians(-ang_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    dx, dy = x - bx, y - by
    lx = dx * ca - dy * sa
    ly = dx * sa + dy * ca
    ang = math.atan2(ly, lx + 1e-6)
    facet = 1.0 + 0.14 * math.sin(3.0 * ang + bx * 0.01) + 0.08 * math.cos(5.0 * ang - by * 0.01) + 0.05 * math.sin(9.0 * ang)
    r = math.hypot(lx / brx, ly / bry) * facet
    plateau = 1.0 - _smoothstep(0.58, 1.05, r)
    talus = 0.22 * (1.0 - _smoothstep(0.92, 1.38, r))
    return bh * min(1.0, plateau + talus)


def _dune_ripples(x: float, y: float) -> float:
    # Sweeping golden Saharan/Wadi-Rum S-curve sand dune crests!
    w1 = math.sin(x * 0.018 + y * 0.011 + 1.1 * math.sin(y * 0.008))
    w2 = math.cos(x * 0.036 - y * 0.024 + 0.6 * math.cos(x * 0.015))
    # Sharpened dune crest ridges
    crest = (1.0 - abs(w1)) ** 1.65 * 4.8 + w2 * 1.4
    return crest


def _stratify(z: float, amount: float = 0.26, band_m: float = 12.0) -> float:
    if z <= 8.0 or amount <= 0.0:
        return z
    step_z = math.floor(z / band_m) * band_m + band_m * _smoothstep(0.20, 0.80, (z % band_m) / band_m)
    return z * (1.0 - amount) + step_z * amount


def build_kharis_desert_terrain_material(style: str) -> bpy.types.Material:
    """Photoreal layered Kharis desert terrain: wind-rippled golden sand, fractured red-rock cliffs,
    stratified Monument-Valley sandstone bands & dusty hardpan around outposts (ZERO bare slabs!)."""
    mname = f"KHO_TerrainMat_{style}"
    existing = bpy.data.materials.get(mname)
    if existing is not None:
        return existing

    mats = pbr.list_available_materials()
    red_maps = mats["red_cliff_rock"].get("maps", {})
    dirt_maps = mats["desert_dirt"].get("maps", {})

    mat = bpy.data.materials.new(mname)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.24)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    def _box(rel: str | None, scale: float, cs: str):
        if not rel:
            return None
        fp = pbr.PBR_LIB_DIR / rel
        if not fp.is_file():
            return None
        mpn = nt.nodes.new("ShaderNodeMapping")
        mpn.inputs["Scale"].default_value = (scale, scale, scale)
        nt.links.new(geom.outputs["Position"], mpn.inputs["Vector"])
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.projection = "BOX"
        tex.projection_blend = 0.28
        tex.image = pbr._load_image_cached(fp, colorspace=cs)
        nt.links.new(mpn.outputs["Vector"], tex.inputs["Vector"])
        return tex

    t_red_c = _box(red_maps.get("col"), 0.024, "sRGB")
    t_red_n = _box(red_maps.get("nor_gl"), 0.024, "Non-Color")
    t_dirt_c = _box(dirt_maps.get("col"), 0.065, "sRGB")
    t_dirt_n = _box(dirt_maps.get("nor_gl"), 0.065, "Non-Color")

    # Macro wind-blown sand-drift color variation
    n_mac = nt.nodes.new("ShaderNodeTexNoise")
    n_mac.inputs["Scale"].default_value = 0.0045
    n_mac.inputs["Detail"].default_value = 7.0
    n_mac.inputs["Roughness"].default_value = 0.60
    nt.links.new(geom.outputs["Position"], n_mac.inputs["Vector"])

    # Fine wind-rippled sand wave normal micro-detail!
    mp_rip = nt.nodes.new("ShaderNodeMapping")
    mp_rip.inputs["Scale"].default_value = (0.35, 1.35, 0.35)
    mp_rip.inputs["Rotation"].default_value = (0.0, 0.0, 0.48)
    nt.links.new(geom.outputs["Position"], mp_rip.inputs["Vector"])
    w_rip = nt.nodes.new("ShaderNodeTexWave")
    w_rip.wave_type = "BANDS"
    w_rip.bands_direction = "Y"
    w_rip.inputs["Scale"].default_value = 1.65
    w_rip.inputs["Distortion"].default_value = 3.2
    w_rip.inputs["Detail"].default_value = 4.0
    nt.links.new(mp_rip.outputs["Vector"], w_rip.inputs["Vector"])

    # Horizontal geological red-rock stratification noise
    mp_st = nt.nodes.new("ShaderNodeMapping")
    mp_st.inputs["Scale"].default_value = (0.0022, 0.0022, 0.032)
    nt.links.new(geom.outputs["Position"], mp_st.inputs["Vector"])
    n_st = nt.nodes.new("ShaderNodeTexNoise")
    n_st.inputs["Scale"].default_value = 1.0
    n_st.inputs["Detail"].default_value = 9.0
    n_st.inputs["Roughness"].default_value = 0.66
    n_st.inputs["Distortion"].default_value = 0.40
    nt.links.new(mp_st.outputs["Vector"], n_st.inputs["Vector"])

    strata_ramp = nt.nodes.new("ShaderNodeValToRGB")
    se = strata_ramp.color_ramp.elements
    se[0].position = 0.24
    se[0].color = (0.36, 0.14, 0.08, 1.0)
    se[1].position = 0.50
    se[1].color = (0.58, 0.26, 0.14, 1.0)
    s2 = strata_ramp.color_ramp.elements.new(0.72)
    s2.color = (0.72, 0.40, 0.22, 1.0)
    s3 = strata_ramp.color_ramp.elements.new(0.90)
    s3.color = (0.82, 0.56, 0.34, 1.0)
    nt.links.new(n_st.outputs["Fac"], strata_ramp.inputs["Fac"])

    cliff_col = (
        pbr._mix_rgba(nt, "MULTIPLY", 0.78, strata_ramp.outputs["Color"], t_red_c.outputs["Color"])
        if t_red_c is not None else strata_ramp.outputs["Color"]
    )

    if style in ("dune_basin", "sweeping_dunes"):
        sand_a, sand_b = (0.72, 0.50, 0.29), (0.88, 0.66, 0.40)
    elif style in ("abyssal_red_quarry", "badlands_industrial"):
        sand_a, sand_b = (0.56, 0.31, 0.18), (0.74, 0.45, 0.27)
    else:
        sand_a, sand_b = (0.64, 0.42, 0.24), (0.82, 0.58, 0.35)

    sand_var = pbr._mix_rgba(nt, "MIX", n_mac.outputs["Fac"], sand_a, sand_b)
    floor_col = (
        pbr._mix_rgba(nt, "MULTIPLY", 0.76, sand_var, t_dirt_c.outputs["Color"])
        if t_dirt_c is not None else sand_var
    )

    # Steep slopes -> fractured red sandstone cliff rock; flats -> wind-rippled desert sand!
    cliff_mask = pbr._map_range(nt, sep_n.outputs["Z"], 0.68, 0.93, 1.0, 0.0, clamp=True)
    if style == "abyssal_red_quarry":
        pit_m = pbr._map_range(nt, sep_p.outputs["Z"], -2.4, -0.3, 0.96, 0.0, clamp=True)
        rock_fac = pbr._math(nt, "MAXIMUM", cliff_mask, pit_m, use_clamp=True)
    else:
        alt_m = pbr._map_range(nt, sep_p.outputs["Z"], 28.0, 95.0, 0.0, 0.55, clamp=True)
        rock_fac = pbr._math(nt, "MAXIMUM", cliff_mask, alt_m, use_clamp=True)

    final_col = pbr._mix_rgba(nt, "MIX", rock_fac, floor_col, cliff_col)
    nt.links.new(final_col, bsdf.inputs["Base Color"])

    rough = pbr._map_range(nt, n_mac.outputs["Fac"], 0.2, 0.8, 0.82, 0.95, clamp=True)
    nt.links.new(rough, bsdf.inputs["Roughness"])

    # Layered normal: scanned red cliff rock on steep faces + scanned desert dirt + subtle wind ripples on sand!
    norm_sock = None
    if t_red_n is not None and t_dirt_n is not None:
        mix_n = pbr._mix_rgba(nt, "MIX", rock_fac, t_dirt_n.outputs["Color"], t_red_n.outputs["Color"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 0.82
        nt.links.new(mix_n, nm.inputs["Color"])
        norm_sock = nm.outputs["Normal"]
    b_rip = nt.nodes.new("ShaderNodeBump")
    sand_only = pbr._math(nt, "SUBTRACT", 1.0, rock_fac, use_clamp=True)
    rip_str = pbr._math(nt, "MULTIPLY", sand_only, 0.22, use_clamp=True)
    nt.links.new(rip_str, b_rip.inputs["Strength"])
    b_rip.inputs["Distance"].default_value = 0.14
    nt.links.new(w_rip.outputs["Fac"], b_rip.inputs["Height"])
    if norm_sock is not None:
        nt.links.new(norm_sock, b_rip.inputs["Normal"])
    nt.links.new(b_rip.outputs["Normal"], bsdf.inputs["Normal"])

    mat.use_fake_user = True
    return mat


def build_tailored_desert_terrain(col: bpy.types.Collection, site_id: str, style: str, flat_r: float) -> bpy.types.Object:
    """Builds a high-resolution, infinite-horizon (`±6 km`) sculpted Kharis desert terrain tailored
    strictly to each site's exact pads, steps, cliffs, or `-112 m` abyssal quarry pit!"""
    if style == "abyssal_red_quarry":
        xs = _nonuniform_1d(-5500.0, 5500.0, -156.0, 156.0, 2.0, n_outer=54)
        ys = _nonuniform_1d(-5500.0, 5500.0, -156.0, 156.0, 2.0, n_outer=54)
    elif style == "sandstone_gorge_citadel":
        xs = _nonuniform_1d(-6000.0, 6000.0, -480.0, 480.0, 6.0, n_outer=64)
        ys = _nonuniform_1d(-6000.0, 6000.0, -180.0, 220.0, 5.0, n_outer=64)
    elif style == "terraced_red_cliff":
        xs = _nonuniform_1d(-4500.0, 4500.0, -180.0, 180.0, 3.0, n_outer=48)
        ys = _nonuniform_1d(-4500.0, 4500.0, -90.0, 200.0, 2.5, n_outer=48)
    elif style in ("dune_basin", "sweeping_dunes", "arroyo_wash"):
        fr = max(48.0, min(140.0, flat_r * 1.4))
        step = 1.5 if flat_r < 45.0 else 3.0
        xs = _nonuniform_1d(-4200.0, 4200.0, -fr, fr, step, n_outer=44)
        ys = _nonuniform_1d(-4200.0, 4200.0, -fr, fr, step, n_outer=44)
    else:
        fr = max(140.0, min(280.0, flat_r * 1.25))
        step = 4.0
        xs = _nonuniform_1d(-4800.0, 4800.0, -fr, fr, step, n_outer=48)
        ys = _nonuniform_1d(-4800.0, 4800.0, -fr, fr, step, n_outer=48)

    bm = bmesh.new()
    verts = []
    pit_radii = [120.0 - 12.0 * t for t in range(7)]  # 120, 108, 96, 84, 72, 60, 48 -> -112m!

    # Dramatic Monument-Valley horizon mesas shared across desert vistas
    horizon_mesas = (
        (-1350.0, +1450.0, 440.0, 280.0, 175.0, +18.0),
        ( +220.0, +1850.0, 520.0, 310.0, 195.0,  -8.0),
        (+1550.0, +1200.0, 460.0, 290.0, 168.0, -22.0),
        (+1950.0,  -480.0, 480.0, 320.0, 154.0, +14.0),
        (-1850.0,  -520.0, 460.0, 310.0, 162.0, -16.0),
        ( -420.0, -2100.0, 560.0, 340.0, 160.0, +10.0),
    )

    for y in ys:
        row = []
        for x in xs:
            r = math.hypot(x, y)
            dun = _dune_ripples(x, y)
            hm = 0.0
            if r > 650.0:
                for bx, by, brx, bry, bh, bang in horizon_mesas:
                    hm = max(hm, _mesa_butte(x, y, bx, by, brx, bry, bh, bang))

            if style == "terraced_red_cliff":
                # Karran-Steps Cliff Village (`kharis_loc_13`): 6 STEEP 18 m-Deep Red-Rock Ledges + Towering Mesa Backwall!
                t1 = _smoothstep(-14.0,  -8.0, y) * 3.98
                t2 = _smoothstep(  6.0,  10.0, y) * 4.00
                t3 = _smoothstep( 24.0,  28.0, y) * 4.00
                t4 = _smoothstep( 42.0,  46.0, y) * 4.00
                t5 = _smoothstep( 60.0,  64.0, y) * 4.00
                t6 = _smoothstep( 78.0,  82.0, y) * 4.00
                z_steps = -0.14 + t1 + t2 + t3 + t4 + t5 + t6
                # Towering fractured crimson mesa wall rising IMMEDIATELY behind Summit Tier 6 (`Y > 100`) & flanking bluffs!
                back_cliff = _smoothstep(100.0, 165.0, y) * (126.0 + 20.0 * math.sin(x * 0.015) + 10.0 * math.cos(x * 0.038))
                side_bluff = _smoothstep(108.0, 185.0, abs(x)) * _smoothstep(-28.0, 44.0, y) * (66.0 + 14.0 * math.sin(y * 0.022))
                valley_dunes = (1.0 - _smoothstep(-140.0, -45.0, y)) * dun * 0.85
                z = _stratify(z_steps + back_cliff + side_bluff, 0.24, 14.0) + valley_dunes + hm
                # Keep the Tier-3 cantilevered mid-cliff pad pocket (`X in [64..96], Y in [20..46]`) clear below deck!
                if 60.0 < x < 100.0 and 18.0 < y < 48.0:
                    w_pad = (1.0 - _smoothstep(12.0, 18.0, abs(x - 80.0))) * (1.0 - _smoothstep(10.0, 16.0, abs(y - 34.0)))
                    z = z * (1.0 - w_pad) + 8.5 * w_pad

            elif style == "mesa_bluff_garrison":
                # Fort Dust-7 Garrison (`kharis_loc_07`): Steep Red-Rock Mesa Bluff + Deep Canyon Gorge strictly West of apron!
                # Keep full apron & turrets (`X >= -24`) solidly grounded in rock; plunge gorge steeply for `X < -24`!
                gorge = -36.0 * _smoothstep(-24.0, -56.0, x) * (1.0 - _smoothstep(160.0, 320.0, abs(y)))
                east_step = 3.60 * _smoothstep(80.0, 88.0, x) * (1.0 - _smoothstep(78.0, 140.0, abs(y)))
                back_mesa = _smoothstep(128.0, 260.0, x) * (68.0 + 16.0 * math.sin(y * 0.015))
                flank_rim = _smoothstep(92.0, 195.0, abs(y)) * (34.0 + 10.0 * math.cos(x * 0.016))
                z = _stratify(-0.14 + gorge + east_step + back_mesa + flank_rim, 0.22, 12.0) + hm

            elif style == "abyssal_red_quarry":
                # Crimson Maw Abyssal Quarry (`kharis_loc_14`): Exact 7-tier `-112 m` pit + sweeping Red Canyon rim walls!
                basin_m = (1.0 - _smoothstep(430.0, 580.0, abs(x - 30.0))) * (1.0 - _smoothstep(210.0, 360.0, abs(y)))
                canyon_walls = (1.0 - basin_m) * (42.0 + 32.0 * (1.0 - abs(math.sin(x * 0.004 + y * 0.003))))
                # Broad dramatic stratified crimson canyon wall framing North & NW behind tunnel portal & smelter!
                north_canyon = _smoothstep(164.0, 255.0, y) * (92.0 + 24.0 * math.sin(x * 0.009) + 12.0 * math.cos(x * 0.022)) * (1.0 - _smoothstep(240.0, 420.0, x))
                west_mesa = _smoothstep(-220.0, -340.0, x) * _smoothstep(45.0, 150.0, y) * (76.0 + 16.0 * math.sin(y * 0.014))
                z = _stratify(-0.24 + canyon_walls + north_canyon + west_mesa, 0.22, 14.0) + hm
                # Level rim deck around pit
                rim_m = (1.0 - _smoothstep(192.0, 232.0, abs(x))) * (1.0 - _smoothstep(154.0, 182.0, abs(y)))
                z = z * (1.0 - rim_m) + (-0.24) * rim_m
                # Stepped East Smelter Bench (`X in [216..530], Y in [-125..+125]`) -> Z = +3.38m!
                sm_m = _smoothstep(210.0, 222.0, x) * (1.0 - _smoothstep(525.0, 565.0, x)) * (1.0 - _smoothstep(115.0, 150.0, abs(y)))
                z = z * (1.0 - sm_m) + 3.38 * sm_m
                # West Canyon Haulage Approach (`X in [-455..-150], Y in [-45..+45]`) -> Z = -0.22m!
                wc_m = _smoothstep(-465.0, -440.0, x) * (1.0 - _smoothstep(-165.0, -140.0, x)) * (1.0 - _smoothstep(38.0, 72.0, abs(y)))
                z = z * (1.0 - wc_m) + (-0.22) * wc_m
                # Carve exact 7-tier -112m tapered red-rock quarry chasm inside R = 120m!
                d_inf = max(abs(x), abs(y))
                if d_inf < 126.0:
                    pit_z = -0.24
                    for t_idx, rad_t in enumerate(pit_radii):
                        if d_inf < rad_t + 3.0:
                            drop_f = 1.0 - _smoothstep(rad_t - 2.6, rad_t + 1.8, d_inf)
                            pit_z = min(pit_z, -0.24 - 16.0 * t_idx - 16.0 * drop_f)
                    z = min(z, max(-112.45, pit_z))

            elif style == "sandstone_gorge_citadel":
                # Citadel Red-Bastion (`kharis_loc_15`): Towering Stratified Red-Rock Sandstone Gorge cradling Sherman Fortress!
                # Deep windswept red-rock gorge floor (`Z = -54 m`) w/ craggy canyon wash & scree relief under carrier arms!
                scree = (
                    3.8 * math.sin(x * 0.045 + y * 0.032)
                    + 2.4 * math.cos(x * 0.095 - y * 0.075)
                    + 1.6 * math.sin(x * 0.19 + y * 0.16)
                )
                gorge_mask = (1.0 - _smoothstep(-28.0, 32.0, y)) * (1.0 - _smoothstep(245.0, 420.0, abs(x)))
                gorge_drop = (-54.0 + scree) * gorge_mask
                # Towering sheer Crimson Gorge Headwall rising BEHIND the Rear Command Tower (`Y > +168 m`!) & flanking the Bastion!
                headwall = _smoothstep(148.0, 260.0, y) * (175.0 + 28.0 * math.sin(x * 0.008) + 14.0 * math.cos(x * 0.020))
                shoulder_cliffs = _smoothstep(74.0, 170.0, y) * _smoothstep(76.0, 165.0, abs(x)) * (128.0 + 22.0 * math.sin(x * 0.011))
                # Flanking Canyon Gorge Cliffs enclosing West (`X < -465`) & East (`X > +475`) canyon walls!
                flank_w = _smoothstep(-455.0, -560.0, x) * (135.0 + 22.0 * math.cos(y * 0.011))
                flank_e = _smoothstep( 465.0,  580.0, x) * (148.0 + 24.0 * math.sin(y * 0.010))
                south_walls = _smoothstep(295.0, 520.0, abs(x)) * (1.0 - _smoothstep(-160.0, 40.0, y)) * 96.0
                z = _stratify(-0.30 + gorge_drop + headwall + shoulder_cliffs + flank_w + flank_e + south_walls, 0.25, 16.0) + hm

                # Carve exact rock-cut fortress shelves into the cliff face so ZERO slabs float & Rear Tower stands grounded!
                # Central Citadel Bastion shelf (Z = -0.30m)
                w_cen = (1.0 - _smoothstep(168.0, 200.0, abs(x))) * _smoothstep(22.0, 42.0, y) * (1.0 - _smoothstep(86.0, 118.0, y))
                z = z * (1.0 - w_cen) + (-0.30) * w_cen
                # Upper Citadel & Rear Command Monolith Alcove (`|X| < 72, Y in [96..172]`, Z = +54.5m -> grounds Rear Tower 100%!)
                w_rear = (1.0 - _smoothstep(68.0, 108.0, abs(x))) * _smoothstep(86.0, 106.0, y) * (1.0 - _smoothstep(168.0, 198.0, y))
                z = z * (1.0 - w_rear) + 54.5 * w_rear
                # West Armor Wing lower shelf (`X in [-326..-205], Y in [34..108]`, Z = +3.35m)
                w_w1 = _smoothstep(-332.0, -318.0, x) * (1.0 - _smoothstep(-208.0, -194.0, x)) * _smoothstep(28.0, 42.0, y) * (1.0 - _smoothstep(102.0, 126.0, y))
                z = z * (1.0 - w_w1) + 3.35 * w_w1
                # Far-West Redoubt shelf (`X in [-468..-368], Y in [32..104]`, Z = +10.55m)
                w_w2 = _smoothstep(-472.0, -458.0, x) * (1.0 - _smoothstep(-370.0, -356.0, x)) * _smoothstep(26.0, 40.0, y) * (1.0 - _smoothstep(98.0, 122.0, y))
                z = z * (1.0 - w_w2) + 10.55 * w_w2
                # East Artillery Terrace 1 (`X in [218..288], Y in [24..94]`, Z = +6.95m)
                w_e1 = _smoothstep(214.0, 226.0, x) * (1.0 - _smoothstep(284.0, 298.0, x)) * _smoothstep(20.0, 32.0, y) * (1.0 - _smoothstep(90.0, 114.0, y))
                z = z * (1.0 - w_e1) + 6.95 * w_e1
                # East Mid Terrace 2 (`X in [296..368], Y in [54..124]`, Z = +17.75m)
                w_e2 = _smoothstep(292.0, 304.0, x) * (1.0 - _smoothstep(364.0, 378.0, x)) * _smoothstep(50.0, 62.0, y) * (1.0 - _smoothstep(120.0, 144.0, y))
                z = z * (1.0 - w_e2) + 17.75 * w_e2
                # Far-East Summit Terrace 3 (`X in [408..480], Y in [60..130]`, Z = +24.95m)
                w_e3 = _smoothstep(404.0, 416.0, x) * (1.0 - _smoothstep(474.0, 490.0, x)) * _smoothstep(56.0, 68.0, y) * (1.0 - _smoothstep(124.0, 150.0, y))
                z = z * (1.0 - w_e3) + 24.95 * w_e3

            elif style == "badlands_industrial":
                # Red-Slag Smelter Works (`kharis_loc_11`): Flat industrial floor + +3.45m North Smelter bench + crimson badlands!
                ramp = _smoothstep(flat_r * 0.92, flat_r * 1.55, r)
                z = -0.14 + ramp * (dun * 1.6 + 18.0 * _smoothstep(280.0, 680.0, r)) + hm
                # Stepped North High-Smelter Bench (`X in [-98..+98], Y in [+80..+160]`) -> Z = +3.44m
                sm_m = (1.0 - _smoothstep(96.0, 112.0, abs(x))) * _smoothstep(74.0, 84.0, y) * (1.0 - _smoothstep(154.0, 185.0, y))
                z = z * (1.0 - sm_m) + 3.44 * sm_m
                # Nearby red-rock badland buttes framing the background
                z += _mesa_butte(x, y, -290.0, 360.0, 185.0, 125.0, 88.0, 18.0)
                z += _mesa_butte(x, y,  310.0, 340.0, 195.0, 130.0, 96.0, -24.0)

            elif style in ("canyon_starport_bowl", "canyon_crossroads"):
                # Dramatic Red-Rock Canyon Floor encircled by towering Utah/Wadi-Rum canyon walls!
                ramp = _smoothstep(flat_r * 0.88, flat_r * 1.48, r)
                # Keep South foreground clear for dramatic camera sightlines; raise canyon walls North, West, East!
                north_wall = _smoothstep(130.0, 320.0, y) * (88.0 + 18.0 * math.sin(x * 0.012))
                side_walls = _smoothstep(215.0, 390.0, abs(x)) * _smoothstep(-120.0, 80.0, y) * (76.0 + 14.0 * math.cos(y * 0.014))
                z = _stratify(-0.12 + ramp * dun * 1.2 + north_wall + side_walls, 0.24, 14.0) + hm
                if style == "canyon_starport_bowl":
                    # Small raised terrace under the Control Tower at (-42, +22, +3.6m)
                    w_ct = (1.0 - _smoothstep(12.0, 20.0, abs(x + 42.0))) * (1.0 - _smoothstep(12.0, 20.0, abs(y - 22.0)))
                    z = z * (1.0 - w_ct) + 3.45 * w_ct

            else:
                # Dune Basin / Sweeping Dunes / Arroyo Wash (`kharis_loc_01`, `03`, `05`, `06`)
                # Gentle wind-blown sand undulation even near outskirts + sweeping S-curve golden dunes + nearby red-rock mesas!
                ramp = _smoothstep(flat_r * 0.78, flat_r * 1.65, r)
                soft_bed = -0.10 + 0.06 * math.sin(x * 0.14) * math.cos(y * 0.14)
                near_butte = 0.0
                if flat_r < 60.0:
                    near_butte = max(
                        _mesa_butte(x, y, -165.0, 210.0, 95.0, 62.0, 56.0, 22.0),
                        _mesa_butte(x, y,  190.0, 235.0, 115.0, 70.0, 68.0, -18.0),
                    )
                else:
                    near_butte = max(
                        _mesa_butte(x, y, -290.0, 280.0, 140.0, 92.0, 82.0, 18.0),
                        _mesa_butte(x, y,  310.0, 260.0, 150.0, 98.0, 90.0, -22.0),
                    )
                z = _stratify(soft_bed + ramp * (dun * 1.55 + 1.8) + near_butte, 0.22, 12.0) + hm

            row.append(bm.verts.new((x, y, z)))
        verts.append(row)

    ny, nx = len(ys), len(xs)
    for iy in range(ny - 1):
        for ix in range(nx - 1):
            f = bm.faces.new((verts[iy][ix], verts[iy][ix + 1], verts[iy + 1][ix + 1], verts[iy + 1][ix]))
            f.smooth = True

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"KHO_Terrain_{site_id}")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(build_kharis_desert_terrain_material(style))
    obj = bpy.data.objects.new(mesh.name, mesh)
    col.objects.link(obj)
    return obj


# ==============================================================================
# 6. Desert-Weathered Wyvern V4.5 Starships & Craggy Red-Rock Outcrop Boulders
# ==============================================================================
class DesertWyvernLoader:
    GEAR_FILES = (
        "part_gear_main_l.glb", "part_gear_main_r.glb",
        "part_gear_nose.glb", "part_gear_nose_foot.glb", "part_gear_nose_brace.glb",
    )

    def __init__(self) -> None:
        self.hull_parts: list[tuple[bpy.types.Mesh, Matrix]] = []
        self.gear_parts: list[tuple[bpy.types.Mesh, Matrix]] = []
        self.ground_z_offset: float = 0.0
        self._loaded = False
        self.m_pri = pbr.get_layered_material("KHO_WyvPri", "painted_steel", tint=(0.74, 0.60, 0.44), climate="arid", climate_amount=0.48, wealth=0.32, wear=0.72, uv_scale=0.5, triplanar=True)
        self.m_sec = pbr.get_layered_material("KHO_WyvSec", "brushed_titanium", tint=(0.38, 0.30, 0.24), climate="arid", climate_amount=0.45, wealth=0.30, wear=0.74, uv_scale=0.5, triplanar=True)
        self.m_acc = pbr.get_layered_material("KHO_WyvAcc", "painted_steel", tint=(0.82, 0.36, 0.14), climate="arid", climate_amount=0.38, wealth=0.36, wear=0.70, uv_scale=0.6, triplanar=True)
        self.m_drk = pbr.get_layered_material("KHO_WyvDrk", "brushed_titanium", tint=(0.20, 0.17, 0.14), climate="arid", climate_amount=0.35, wealth=0.34, wear=0.68, uv_scale=0.6, triplanar=True)

    def _remap(self, mname: str) -> bpy.types.Material:
        ml = mname.lower()
        if "glass" in ml:
            return pbr.get_glass_material("KHO_WyvGlass", tint=(0.18, 0.22, 0.22), roughness=0.08, ior=1.52)
        if "engine" in ml or "glow" in ml:
            return pbr.get_emissive_material("KHO_WyvEng", (1.00, 0.54, 0.16), strength=14.0)
        if "light_red" in ml:
            return pbr.get_emissive_material("KHO_WyvRed", (1.00, 0.16, 0.08), strength=8.0)
        if "light" in ml or "screen" in ml:
            return pbr.get_emissive_material("KHO_WyvScr", (1.00, 0.80, 0.44), strength=5.0)
        if "hazard" in ml or "accent" in ml:
            return self.m_acc
        if "hull_primary" in ml or "hull_trim" in ml:
            return self.m_pri
        if "hull_secondary" in ml or "metal_bare" in ml or "gear" in ml:
            return self.m_sec
        return self.m_drk

    def _import_parts(self, glb_path: str) -> list[tuple[bpy.types.Mesh, Matrix]]:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=glb_path)
        new_objs = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()
        out = []
        for o in new_objs:
            if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0:
                wm = o.matrix_world.copy()
                m = o.data.copy()
                m.use_fake_user = True
                for mi, mat in enumerate(m.materials):
                    m.materials[mi] = self._remap(mat.name if mat else "")
                out.append((m, wm))
        for o in new_objs:
            bpy.data.objects.remove(o, do_unlink=True)
        return out

    def load(self) -> bool:
        if self._loaded:
            return len(self.hull_parts) > 0
        self._loaded = True
        ship_dir = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4")
        hull_p = os.path.join(ship_dir, "ship.glb")
        if not os.path.isfile(hull_p):
            return False
        self.hull_parts = self._import_parts(hull_p)
        for gf in self.GEAR_FILES:
            gp = os.path.join(ship_dir, gf)
            if os.path.isfile(gp):
                self.gear_parts.extend(self._import_parts(gp))
        min_z = 999.0
        for m, wm in self.hull_parts + self.gear_parts:
            for v in m.vertices:
                wz = (wm @ v.co).z
                if wz < min_z:
                    min_z = wz
        self.ground_z_offset = -min_z if min_z < 900.0 else 0.0
        return True

    def place(
        self, col: bpy.types.Collection, loc: tuple[float, float, float],
        *, rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0), landed: bool = True, scale: float = 1.0, name: str = "Wyvern",
    ) -> None:
        if not self.load():
            return
        z_shift = self.ground_z_offset * scale if landed else 0.0
        xform = (
            Matrix.Translation(Vector((loc[0], loc[1], loc[2] + z_shift)))
            @ Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix().to_4x4()
            @ Matrix.Diagonal((scale, scale, scale, 1.0))
        )
        for i, (m, lm) in enumerate(self.hull_parts + (self.gear_parts if landed else [])):
            obj = bpy.data.objects.new(f"{name}_{i}", m)
            obj.matrix_world = xform @ lm
            col.objects.link(obj)


def build_desert_boulder_prototypes() -> list[bpy.types.Mesh]:
    rmat = pbr.get_layered_material("KHO_RedRockBoulder", "red_cliff_rock", tint=(0.56, 0.30, 0.18), climate="arid", climate_amount=0.42, wealth=0.25, wear=0.78, uv_scale=0.24, triplanar=True)
    out = []
    for bi, seed in enumerate((17, 43)):
        rng = random.Random(seed)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in bm.verts:
            v.co.x *= rng.uniform(0.95, 1.55)
            v.co.y *= rng.uniform(0.82, 1.35)
            v.co.z *= rng.uniform(0.35, 0.72)
            if v.co.z < 0:
                v.co.z *= 0.42
        m = bpy.data.meshes.new(f"KHO_Boulder_{bi}")
        bm.to_mesh(m)
        bm.free()
        m.materials.append(rmat)
        m.use_fake_user = True
        out.append(m)
    return out


# ==============================================================================
# 7. Site Instantiator & 12-Shot Showcase Camera Specifications
# ==============================================================================
def clear_scene_only(scene: bpy.types.Scene) -> None:
    """Clears scene objects, collections & lights WITHOUT deleting fake-user cached meshes/materials!"""
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(scene.collection.children):
        scene.collection.children.unlink(col)
    for col in list(bpy.data.collections):
        if col.users == 0:
            bpy.data.collections.remove(col)
    for lgt in list(bpy.data.lights):
        if lgt.users == 0:
            bpy.data.lights.remove(lgt)
    for cam in list(bpy.data.cameras):
        if cam.users == 0:
            bpy.data.cameras.remove(cam)
    for m in list(bpy.data.meshes):
        if m.name.startswith("KHO_Terrain_") and m.users == 0:
            bpy.data.meshes.remove(m)


def compose_site_scene(
    scene: bpy.types.Scene,
    site_id: str,
    mesh_cache: KharisOutpostMeshCache,
    wyverns: DesertWyvernLoader,
    boulders: list[bpy.types.Mesh],
    *,
    sun_pos: tuple[float, float, float] = (-950.0, -780.0, 420.0),
    sun_energy: float = 6.2,
    extra_lights: list[tuple[tuple[float, float, float], float, tuple[float, float, float], float]] | None = None,
    ship_placements: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    clear_scene_only(scene)
    setup_kharis_sky(scene)

    col_env = bpy.data.collections.new("KHO_Env")
    col_site = bpy.data.collections.new("KHO_Site")
    col_ships = bpy.data.collections.new("KHO_Ships")
    col_lights = bpy.data.collections.new("KHO_Lights")
    for c in (col_env, col_site, col_ships, col_lights):
        scene.collection.children.link(c)

    site_path = PLACES_DIR / f"{site_id}.json"
    site = json.loads(site_path.read_text(encoding="utf-8"))
    part_ids = site["block_part_ids"]
    mesh_cache.ensure_parts(set(part_ids))

    # 1. Sculpted Kharis Desert Terrain tailored cleanly to this site's terrain_style!
    build_tailored_desert_terrain(col_env, site_id, site["terrain_style"], float(site["flat_radius_m"]))

    # 2. Instantiate 100% of site JSON instances!
    placed = 0
    missing = 0
    for idx, row in enumerate(site["instances"]):
        pid = part_ids[int(row[0])]
        mesh = mesh_cache.cache.get(pid)
        if mesh is None:
            missing += 1
            continue
        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        pitch = float(row[6]) if len(row) >= 7 else 0.0
        roll = float(row[7]) if len(row) >= 8 else 0.0
        sc = float(row[8]) if len(row) >= 9 else 1.0
        obj = bpy.data.objects.new(f"I_{idx}_{pid}", mesh)
        obj.location = Vector((x, y, z))
        obj.rotation_euler = Euler((math.radians(roll), math.radians(pitch), math.radians(yaw)), "XYZ")
        obj.scale = Vector((sc, sc, sc))
        col_site.objects.link(obj)
        placed += 1

    # 3. Real Desert-Weathered Wyvern V4.5 Starships on selected pads / approaches!
    for si, sp in enumerate(ship_placements or []):
        wyverns.place(
            col_ships,
            tuple(sp["loc"]),
            rot_deg=tuple(sp.get("rot", (0.0, 0.0, 0.0))),
            landed=bool(sp.get("landed", True)),
            scale=float(sp.get("scale", 0.92)),
            name=f"Wyv_{site_id}_{si}",
        )

    # 4. Skip scattered random boulder pebbles on smooth wind-rippled dunes (keeps desert horizon crisp & photoreal!)

    # 5. Dramatic Golden-Hour Raking Kharis Desert Sun + Warm Sky Bounce + Local Lantern/Interior Fill!
    add_light(col_lights, "Sun_KharisGold", "SUN", sun_pos, energy=sun_energy, color=(1.00, 0.80, 0.56), target=(0.0, 0.0, 4.0), angle_deg=1.1)
    add_light(col_lights, "Sun_DesertBounce", "SUN", (-sun_pos[0], -sun_pos[1], 950.0), energy=1.10, color=(0.76, 0.86, 1.00), target=(0.0, 0.0, 0.0), angle_deg=8.0)

    # Practical warm desert lanterns from site JSON + shot-specific interior/courtyard accents
    for li, lt in enumerate(site.get("lights", [])):
        add_light(
            col_lights, f"SiteLt_{li}", "POINT",
            (float(lt["x"]), float(lt["y"]), float(lt["z"])),
            energy=min(45000.0, float(lt.get("lumens_suggested", 60000.0)) * 0.16),
            color=tuple(lt.get("colour", [1.0, 0.72, 0.34])),
            size=2.4,
        )
    for ei, (eloc, eene, ecol, esz) in enumerate(extra_lights or []):
        add_light(col_lights, f"ShotLt_{ei}", "POINT", eloc, energy=eene, color=ecol, size=esz)

    return {"site_id": site_id, "placed": placed, "missing": missing, "span_m": site["bounds"]["footprint_span_m"]}


SHOWCASE_SHOTS: list[dict[str, Any]] = [
    # --- SHEET 1: TINY & SMALL TIERS (kho_01 .. kho_06) ---
    {
        "id": 1,
        "filename": "kho_01.jpg",
        "site_id": "kharis_loc_01",
        "badge": "TINY · 49m",
        "caption": "Lars-Ridge Domed Homestead — Adobe Domes & Moisture Vaporators",
        "eye": (-28.0, -34.0, 18.5),
        "target": (2.0, 2.0, 2.5),
        "lens": 28.0,
        "exposure": 0.04,
        "sun_pos": (-820.0, -560.0, 340.0),
        "sun_energy": 6.2,
        "ships": [{"loc": (20.0, -1.0, 0.10), "rot": (0.0, 0.0, 152.0), "landed": True, "scale": 0.42}],
        "extra_lights": [((0.0, -2.0, 3.2), 4500.0, (1.0, 0.72, 0.34), 1.6)],
    },
    {
        "id": 2,
        "filename": "kho_02.jpg",
        "site_id": "kharis_loc_01",
        "badge": "TINY · EYE-LEVEL",
        "caption": "Lars-Ridge Homestead Courtyard — Vaulted Archway, Cistern & Shade",
        "eye": (3.2, -9.2, 1.85),
        "target": (-2.4, 5.2, 2.8),
        "lens": 21.0,
        "exposure": 0.08,
        "sun_pos": (-860.0, -480.0, 380.0),
        "sun_energy": 6.0,
        "ships": [{"loc": (20.0, -1.0, 0.10), "rot": (0.0, 0.0, 152.0), "landed": True, "scale": 0.42}],
        "extra_lights": [
            ((0.0, 6.2, 2.6), 9000.0, (1.0, 0.68, 0.28), 1.4),
            ((-5.8, -3.5, 2.4), 3500.0, (1.0, 0.74, 0.38), 1.5),
        ],
    },
    {
        "id": 3,
        "filename": "kho_03.jpg",
        "site_id": "kharis_loc_03",
        "badge": "TINY · 46m",
        "caption": "Dune-Well Nomad Cache — Canvas Tents, Cisterns & Landing Circle",
        "eye": (-26.0, -29.0, 13.5),
        "target": (1.0, 1.0, 1.8),
        "lens": 26.0,
        "exposure": 0.05,
        "sun_pos": (-900.0, -520.0, 360.0),
        "sun_energy": 6.2,
        "ships": [{"loc": (14.0, 0.0, 0.12), "rot": (0.0, 0.0, -148.0), "landed": True, "scale": 0.56}],
        "extra_lights": [((-6.5, 4.5, 2.6), 4500.0, (1.0, 0.70, 0.30), 1.5)],
    },
    {
        "id": 4,
        "filename": "kho_04.jpg",
        "site_id": "kharis_loc_05",
        "badge": "SMALL · 149m · EYE-LEVEL",
        "caption": "Rust-Gulch Scrapper Yard — Salvage Alley, Derrick Crane & Garage",
        "eye": (-34.5, -5.8, 3.85),
        "target": (10.0, 8.5, 7.8),
        "lens": 19.5,
        "exposure": 0.05,
        "sun_pos": (-880.0, -640.0, 420.0),
        "sun_energy": 6.2,
        "ships": [{"loc": (66.0, 0.0, 0.14), "rot": (0.0, 0.0, 165.0), "landed": True, "scale": 0.84}],
        "extra_lights": [
            ((14.0, 14.5, 4.2), 11000.0, (1.0, 0.72, 0.32), 2.0),
            ((-10.0, 4.0, 4.5), 4000.0, (1.0, 0.68, 0.28), 1.8),
        ],
    },
    {
        "id": 5,
        "filename": "kho_05.jpg",
        "site_id": "kharis_loc_06",
        "badge": "SMALL · 130m",
        "caption": "Sirocco Arch Waystation — Arched Courtyard, Cantina & Dusty Pad",
        "eye": (-38.0, -48.0, 22.0),
        "target": (10.0, 4.0, 4.2),
        "lens": 26.0,
        "exposure": -0.02,
        "sun_pos": (-920.0, -540.0, 380.0),
        "sun_energy": 5.8,
        "ships": [{"loc": (60.0, 0.0, 0.14), "rot": (0.0, 0.0, 145.0), "landed": True, "scale": 0.84}],
        "extra_lights": [
            ((0.0, 19.0, 4.0), 8000.0, (1.0, 0.68, 0.28), 2.2),
        ],
    },
    {
        "id": 6,
        "filename": "kho_06.jpg",
        "site_id": "kharis_loc_07",
        "badge": "SMALL · 227m",
        "caption": "Fort Dust-7 Bunker Garrison — Sand-Blasted Desert Arm & Radar",
        "eye": (-152.0, -134.0, 58.0),
        "target": (18.0, 4.0, 8.0),
        "lens": 27.0,
        "exposure": 0.02,
        "sun_pos": (-920.0, -980.0, 540.0),
        "sun_energy": 6.2,
        "ships": [
            {"loc": (-74.0, 0.0, 0.18), "rot": (0.0, 0.0, -90.0), "landed": True, "scale": 0.86},
            {"loc": (32.0, -34.0, 0.16), "rot": (0.0, 0.0, 180.0), "landed": True, "scale": 0.82},
        ],
        "extra_lights": [((22.0, 0.0, 7.0), 28000.0, (1.0, 0.72, 0.36), 3.0)],
    },

    # --- SHEET 2: MEDIUM & LARGE TIERS (kho_07 .. kho_12) ---
    {
        "id": 7,
        "filename": "kho_07.jpg",
        "site_id": "kharis_loc_10",
        "badge": "MEDIUM · 394m · EYE-LEVEL",
        "caption": "Mos Vaelen Crossroads — Shaded Adobe Bazaar Alley & Grand Bazaar",
        "eye": (-41.5, -1.6, 2.35),
        "target": (24.0, 4.2, 5.4),
        "lens": 18.5,
        "exposure": -0.02,
        "sun_pos": (-840.0, -680.0, 460.0),
        "sun_energy": 5.8,
        "ships": [{"loc": (194.0, 26.0, 0.14), "rot": (0.0, 0.0, 165.0), "landed": True, "scale": 0.88}],
        "extra_lights": [
            ((-28.0, 12.0, 4.2), 10000.0, (1.0, 0.72, 0.34), 2.2),
            ((24.0, 12.0, 4.2), 10000.0, (1.0, 0.66, 0.28), 2.2),
        ],
    },
    {
        "id": 8,
        "filename": "kho_08.jpg",
        "site_id": "kharis_loc_11",
        "badge": "MEDIUM · 372m",
        "caption": "Red-Slag Smelter Works — Rusted Desert Refinery & Conveyor Decks",
        "eye": (-215.0, -205.0, 96.0),
        "target": (6.0, 30.0, 18.0),
        "lens": 25.0,
        "exposure": 0.03,
        "sun_pos": (-1100.0, -780.0, 460.0),
        "sun_energy": 6.4,
        "ships": [
            {"loc": (-168.0, 0.0, 0.16), "rot": (0.0, 0.0, 24.0), "landed": True, "scale": 1.04},
            {"loc": (168.0, 0.0, 0.16), "rot": (0.0, 0.0, 158.0), "landed": True, "scale": 1.00},
        ],
        "extra_lights": [((0.0, 96.0, 16.0), 85000.0, (1.0, 0.44, 0.12), 5.0)],
    },
    {
        "id": 9,
        "filename": "kho_09.jpg",
        "site_id": "kharis_loc_12",
        "badge": "MEDIUM · 434m",
        "caption": "Sandshear Docking Canyon — Sunken Bays, Wyverns & Control Tower",
        "eye": (-162.0, -168.0, 74.0),
        "target": (4.0, -12.0, 8.0),
        "lens": 24.5,
        "exposure": 0.03,
        "sun_pos": (-1080.0, -760.0, 450.0),
        "sun_energy": 6.2,
        "ships": [
            {"loc": (-84.0, 24.0, 0.14), "rot": (0.0, 0.0, 18.0), "landed": True, "scale": 0.88},
            {"loc": (0.0, 32.0, 0.14), "rot": (0.0, 0.0, -14.0), "landed": True, "scale": 0.92},
            {"loc": (84.0, 24.0, 0.14), "rot": (0.0, 0.0, 162.0), "landed": True, "scale": 0.86},
            {"loc": (28.0, -56.0, 44.0), "rot": (-6.0, 10.0, -28.0), "landed": False, "scale": 0.92},
        ],
        "extra_lights": [((-42.0, 24.0, 26.0), 38000.0, (1.0, 0.70, 0.32), 3.0)],
    },
    {
        "id": 10,
        "filename": "kho_10.jpg",
        "site_id": "kharis_loc_13",
        "badge": "MEDIUM · 376m",
        "caption": "Karran-Steps Cliff Village — Stepped Adobe Domes Climbing Red Cliff",
        "eye": (-106.0, -76.0, 36.0),
        "target": (6.0, 44.0, 18.0),
        "lens": 25.0,
        "exposure": 0.02,
        "sun_pos": (-1050.0, -680.0, 460.0),
        "sun_energy": 6.2,
        "ships": [
            {"loc": (-86.0, -34.0, 0.14), "rot": (0.0, 0.0, 34.0), "landed": True, "scale": 0.84},
            {"loc": (80.0, 34.0, 12.14), "rot": (0.0, 0.0, -28.0), "landed": True, "scale": 0.82},
        ],
        "extra_lights": [
            ((0.0, 20.0, 12.0), 22000.0, (1.0, 0.70, 0.32), 3.0),
            ((0.0, 56.0, 20.0), 20000.0, (1.0, 0.70, 0.32), 3.0),
        ],
    },
    {
        "id": 11,
        "filename": "kho_11.jpg",
        "site_id": "kharis_loc_14",
        "badge": "LARGE · 961m · -112m PIT",
        "caption": "Crimson Maw Abyssal Quarry — -112m Stepped Red-Rock Chasm & Gantry",
        "eye": (-255.0, -285.0, 188.0),
        "target": (24.0, 6.0, -34.0),
        "lens": 23.0,
        "exposure": 0.05,
        "sun_pos": (-1280.0, -820.0, 560.0),
        "sun_energy": 6.5,
        "ships": [
            {"loc": (-126.0, -68.0, 0.14), "rot": (0.0, 0.0, 18.0), "landed": True, "scale": 1.05},
            {"loc": (-126.0, 68.0, 0.14), "rot": (0.0, 0.0, -22.0), "landed": True, "scale": 1.02},
            {"loc": (174.0, -172.0, 0.14), "rot": (0.0, 0.0, 145.0), "landed": True, "scale": 1.08},
        ],
        "extra_lights": [
            ((0.0, 0.0, -96.0), 280000.0, (1.0, 0.48, 0.12), 10.0),
            ((0.0, 0.0, -48.0), 160000.0, (1.0, 0.54, 0.16), 8.0),
        ],
    },
    {
        "id": 12,
        "filename": "kho_12.jpg",
        "site_id": "kharis_loc_15",
        "badge": "LARGE · 949m · CITADEL",
        "caption": "Citadel Red-Bastion — Sand-Blasted Fortress Carved Into Gorge",
        "eye": (-295.0, -345.0, 136.0),
        "target": (12.0, 56.0, 28.0),
        "lens": 22.5,
        "exposure": 0.02,
        "sun_pos": (-780.0, -1480.0, 740.0),
        "sun_energy": 6.4,
        "ships": [
            {"loc": (-10.2, -34.0, 0.14), "rot": (0.0, 0.0, 180.0), "landed": True, "scale": 1.06},
            {"loc": (10.2, -64.0, 0.14), "rot": (0.0, 0.0, 180.0), "landed": True, "scale": 1.02},
            {"loc": (-96.0, -64.0, 0.14), "rot": (0.0, 0.0, 180.0), "landed": True, "scale": 0.96},
            {"loc": (96.0, -60.0, 0.14), "rot": (0.0, 0.0, 180.0), "landed": True, "scale": 0.96},
            {"loc": (-140.0, -140.0, 74.0), "rot": (-6.0, 12.0, 28.0), "landed": False, "scale": 1.05},
        ],
        "extra_lights": [
            ((0.0, 46.0, 12.0), 160000.0, (1.0, 0.72, 0.34), 6.0),
            ((0.0, 108.0, 74.0), 120000.0, (1.0, 0.68, 0.30), 6.0),
        ],
    },
]


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(description="Render 12 Kharis Outposts showcase photos + 2 6-up contact sheets on AWS GPU.")
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--height", type=int, default=900)
    ap.add_argument("--shots", type=str, default="1,2,3,4,5,6,7,8,9,10,11,12")
    ap.add_argument("--sheets-only", action="store_true")
    args = ap.parse_args(argv)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    want_shots = {int(s.strip()) for s in args.shots.split(",") if s.strip()}

    t_all = time.time()
    render_report: dict[str, Any] = {"shots": {}, "sheets": {}}

    if not args.sheets_only:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        mesh_cache = KharisOutpostMeshCache()
        wyverns = DesertWyvernLoader()
        boulders = build_desert_boulder_prototypes()

        # Group consecutive shots sharing the same site_id (e.g., shots 1 & 2 on kharis_loc_01) to avoid rebuilding!
        loaded_site: str | None = None
        selected = [s for s in SHOWCASE_SHOTS if s["id"] in want_shots]

        for spec in selected:
            sid = spec["site_id"]
            t0 = time.time()
            # Rebuild scene if site changed or sun/lights differ significantly
            info = compose_site_scene(
                sc, sid, mesh_cache, wyverns, boulders,
                sun_pos=spec["sun_pos"],
                sun_energy=spec["sun_energy"],
                extra_lights=spec.get("extra_lights"),
                ship_placements=spec.get("ships"),
            )
            loaded_site = sid
            build_s = round(time.time() - t0, 2)

            t_r = time.time()
            configure_cycles(sc, width=args.width, height=args.height, samples=args.samples, exposure=spec["exposure"])
            set_camera(sc, spec["eye"], spec["target"], lens=spec["lens"])
            out_path = OUT_DIR / spec["filename"]
            sc.render.filepath = str(out_path)
            bpy.ops.render.render(write_still=True)
            kb = save_compressed_jpeg(out_path, max_bytes=MAX_JPG_BYTES) / 1024.0
            rend_s = round(time.time() - t_r, 2)
            print(
                f"[KHO {spec['id']:02d}/12] {spec['filename']} ({sid}) | build={build_s:.1f}s render={rend_s:.1f}s | "
                f"{kb:.1f} KB | placed={info['placed']} miss={info['missing']}",
                flush=True,
            )
            render_report["shots"][spec["filename"]] = {
                "shot_id": spec["id"],
                "site_id": sid,
                "build_s": build_s,
                "render_s": rend_s,
                "size_kb": round(kb, 1),
                "placed": info["placed"],
                "missing": info["missing"],
            }

    # Build BOTH 1400x1050 <480 KB 6-Up Contact Sheets whenever their component shots exist!
    s1_entries = [(s["filename"], s["badge"], s["caption"]) for s in SHOWCASE_SHOTS[:6]]
    if all((OUT_DIR / e[0]).is_file() for e in s1_entries):
        s1_path = OUT_DIR / "kho_sheet_1_tiny_small.jpg"
        kb1 = build_contact_sheet_6up(
            s1_path,
            "KHARIS FRONTIER OUTPOSTS — SHEET 1: TINY (30–75 m) & SMALL (120–280 m)",
            "Circular-domed plastered adobe (shanty_modular), vaporators, salvage yards, waystations & desert garrisons · Cycles OptiX",
            s1_entries,
        ) / 1024.0
        render_report["sheets"]["kho_sheet_1_tiny_small.jpg"] = {"size_kb": round(kb1, 1)}
        print(f"[KHO-Sheet 1] Saved {s1_path} ({kb1:.1f} KB)", flush=True)

    s2_entries = [(s["filename"], s["badge"], s["caption"]) for s in SHOWCASE_SHOTS[6:12]]
    if all((OUT_DIR / e[0]).is_file() for e in s2_entries):
        s2_path = OUT_DIR / "kho_sheet_2_medium_large.jpg"
        kb2 = build_contact_sheet_6up(
            s2_path,
            "KHARIS FRONTIER OUTPOSTS — SHEET 2: MEDIUM (350–700 m) & LARGE HERO MEGASTRUCTURES",
            "Mos Vaelen Bazaar, Red-Slag Refinery, Sandshear Starport, Karran-Steps Cliff Village, -112m Crimson Maw Quarry & Citadel Red-Bastion",
            s2_entries,
        ) / 1024.0
        render_report["sheets"]["kho_sheet_2_medium_large.jpg"] = {"size_kb": round(kb2, 1)}
        print(f"[KHO-Sheet 2] Saved {s2_path} ({kb2:.1f} KB)", flush=True)

    render_report["total_s"] = round(time.time() - t_all, 1)
    rep_path = OUT_DIR / "kharis_outposts_v1_render_report.json"
    if rep_path.is_file():
        try:
            prev = json.loads(rep_path.read_text(encoding="utf-8"))
            merged_shots = dict(prev.get("shots", {}))
            merged_shots.update(render_report["shots"])
            render_report["shots"] = merged_shots
            merged_sheets = dict(prev.get("sheets", {}))
            merged_sheets.update(render_report["sheets"])
            render_report["sheets"] = merged_sheets
        except Exception:
            pass
    rep_path.write_text(json.dumps(render_report, indent=2) + "\n", encoding="utf-8")
    print(f"[preview_kharis_outposts] Complete in {render_report['total_s']}s -> {OUT_DIR}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
