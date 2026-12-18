"""Mos Karran V2 — Single-Load 12-Shot + 2 6-Up Sheet Cycles OptiX GPU Renderer.

Renders **Mos Karran V2** (`Content/Places/mos_karran_v2.json` — 4x expanded medina-grid
circular-domed Kharis frontier starport city) in **ONE single Blender scene load** (instant
Golden-Hour Daylight ↔ Tatooine Twin-Sun Dusk switching!) using 100% live IN-MEMORY scanned-PBR
meshes across `shanty_modular` (`fs_*`), `shanty_v2` (`sh2_*`), `shanty_v3` (`sh3_*`), curated
gritty `city_diversity_interiors` Waves 1–3, and gritty Tier-1 micro-kits (`mkf_*`, `mku_*`,
`mkh_*`, rugged `mkst_*`).

V2 Key Rendering Upgrades:
  1. **100% Warm Kharis Re-Theming Fix:** Reuses `fs_mats["fs_adobe"]`, `fs_mats["fs_adobe_trim"]`,
     `fs_mats["fs_corrugated"]` and a matte warm-baked rust shader (`MK_BakedDesertRust`, ZERO
     cool silver metallic edge highlight!) across ALL reused `cdi*`, `sh2*`, `sh3*`, and `mk*`
     meshes — completely eliminating the cool grey concrete/sheet-metal garage wall seen in V1 Shot 4!
  2. **Expanded 4× Wind-Rippled Terrain:** High-resolution desert basin out to `±900 m` and
     seamless stratified red-rock mesas out to `±26 km` (ZERO water, ZERO hard concrete slabs).
  3. **All 6 Sunken Docking Bays Populated** with heavily sand-weathered Wyvern V4.5 freighters
     plus 2 distant banking approach ships.
  4. **All 12 Showcase Photos (`1344×756`, strictly `< 480 KB`) + 2 Clean 6-Up Contact Sheets
     (`1380×900`, strictly `< 480 KB`):**
       - `mk_v2_01_city_macro_aerial_4x_scale.jpg`
       - `mk_v2_02_low_aerial_medina_grid_and_bays.jpg`
       - `mk_v2_03_wide_grand_bazaar_arterial.jpg`
       - `mk_v2_04_medium_medina_residential_street.jpg`
       - `mk_v2_05_skinny_smuggler_back_alley.jpg`
       - `mk_v2_06_central_docking_bay_94_and_spire.jpg`
       - `mk_v2_07_freight_twin_docking_bays_and_gantry.jpg`
       - `mk_v2_08_junkyard_and_ship_scrap_yard_eye_level.jpg`
       - `mk_v2_09_taller_windcatcher_keep_and_plaza.jpg`
       - `mk_v2_10_smuggler_pit_bay77_and_alley_exit.jpg`
       - `mk_v2_11_rooftop_terrace_skyline_and_junk_pockets.jpg`
       - `mk_v2_12_twin_sun_dusk_4x_starport_city.jpg`
       - `mk_v2_sheet_a_overview_and_streets.jpg` (3×2 of Shots 01–06)
       - `mk_v2_sheet_b_bays_junk_and_skyline.jpg` (3×2 of Shots 07–12)

Usage (ALWAYS run on AWS NVIDIA L4 GPU workstation — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_mos_karran.py \
      --sync-in Content/Places/mos_karran_v2.json \
      --sync-out SourceAssets/generated/cities/kharis_mos_karran -- --samples 40
"""

from __future__ import annotations

import argparse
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

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import city_diversity_interiors_kit as cdi  # noqa: E402
from loc_kit import city_diversity_interiors_kit_w2 as cdi2  # noqa: E402
from loc_kit import city_diversity_interiors_kit_w3 as cdi3  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import micro_kit_hangar_armory as mkh  # noqa: E402
from loc_kit import micro_kit_underworld_grunge as mku  # noqa: E402
from loc_kit import micro_kit_urban_streetscape as mkst  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import shanty_components as fs_kit  # noqa: E402
from loc_kit import shanty_v2_components as sh2  # noqa: E402
from loc_kit import shanty_v3_kit as sh3  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402
from loc_kit.kit_contract import SHANTY_THEMES, build_shanty_theme_materials  # noqa: E402
from sites.kharis_mos_karran_builder import (  # noqa: E402
    ALL_DOCKING_BAYS,
    CARAVANSERAI_TOWER_XY,
    CONTROL_SPIRE_XY,
    DOCK_BAY_03,
    DOCK_BAY_12,
    DOCK_BAY_14,
    DOCK_BAY_77,
    DOCK_BAY_77_YAW,
    DOCK_BAY_94,
    DOCK_BAY_94_YAW,
    DOCK_BAY_DRYDOCK,
    FOUNDRY_TOWER_XY,
    HERO_BAY77_ALLEY_ORIGIN,
    HERO_BAY77_ALLEY_YAW,
    HERO_JUNKYARD_1_XY,
    HERO_JUNKYARD_1_YAW,
    HERO_MED_MEDINA_ORIGIN,
    HERO_MED_MEDINA_YAW,
    HERO_SKINNY_ALLEY_ORIGIN,
    HERO_SKINNY_ALLEY_YAW,
    HERO_WIDE_BAZAAR_ORIGIN,
    HERO_WIDE_BAZAAR_YAW,
    JUNKYARD_POCKETS,
    MOISTURE_PLAZA_XY,
    MOISTURE_PLAZA_YAW,
    OUTER_HOMESTEAD_COMPOUNDS,
    WINDCATCHER_KEEP_XY,
    SpatialOccupancy,
    desert_packed_earth_weight,
    local_to_world,
    mos_karran_terrain_z,
)

OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "cities", "kharis_mos_karran")
SITE_JSON = os.path.join(PROJECT, "Content", "Places", "mos_karran_v2.json")


# ===========================================================================
# 1. Cycles GPU Setup (NVIDIA OptiX + GPU OIDN + AgX + Strictly < 480 KB Guard)
# ===========================================================================
def configure_cycles_render(
    scene: bpy.types.Scene,
    *,
    width: int = 1344,
    height: int = 756,
    samples: int = 40,
    exposure: float = 0.05,
    jpeg_quality: int = 86,
) -> dict[str, Any]:
    info = pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.024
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
    if scene.cycles.device == "CPU":
        scene.render.threads_mode = "AUTO"

    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = int(jpeg_quality)
    scene.view_settings.exposure = float(exposure)
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    return info


def enforce_jpeg_under_limit(path: str, max_bytes: int = 465_000) -> int:
    """Ensures EVERY output JPEG stays crisp and strictly < 480 KB."""
    sz = os.path.getsize(path)
    if sz <= max_bytes:
        return sz
    try:
        from PIL import Image
        im = Image.open(path).convert("RGB")
        for q in (82, 76, 70, 64, 58):
            im.save(path, "JPEG", quality=q, optimize=True, progressive=True)
            sz = os.path.getsize(path)
            if sz <= max_bytes:
                break
    except Exception:
        img = bpy.data.images.load(path)
        for q in (78, 70, 62):
            bpy.context.scene.render.image_settings.quality = q
            img.save_render(path)
            sz = os.path.getsize(path)
            if sz <= max_bytes:
                break
        bpy.data.images.remove(img)
    return sz


def set_camera(
    scene: bpy.types.Scene,
    eye: tuple[float, float, float],
    target: tuple[float, float, float],
    *,
    lens: float = 22.0,
    clip_end: float = 42000.0,
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("MK2_Cam")
    cam_data.lens = float(lens)
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.14
    cam_data.clip_end = float(clip_end)
    cam_obj = bpy.data.objects.new("MK2_Cam", cam_data)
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
    angle_deg: float = 1.4,
    size: float = 2.0,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name=name, type=ltype)
    ldata.energy = float(energy)
    ldata.color = color
    if ltype == "SUN":
        ldata.angle = math.radians(angle_deg)
    elif ltype == "POINT":
        ldata.shadow_soft_size = float(size)
    elif ltype == "AREA":
        ldata.size = float(size)
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    lobj.location = Vector(loc)
    if target is not None:
        lobj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if ltype == "POINT" and size >= 2.0 and hasattr(lobj, "visible_glossy"):
        lobj.visible_glossy = False
    col.objects.link(lobj)
    return lobj


def setup_tatooine_sky(scene: bpy.types.Scene, *, dusk: bool = False) -> None:
    world = bpy.data.worlds.get("MK2_World") or bpy.data.worlds.new("MK2_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (680, 0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.location = (420, 0)
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-580, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-360, 0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-80, 120)
    elts = ramp.color_ramp.elements
    if not dusk:
        bg.inputs["Strength"].default_value = 1.22
        elts[0].position = 0.0
        elts[0].color = (0.50, 0.31, 0.18, 1.0)
        elts[1].position = 0.44
        elts[1].color = (1.00, 0.80, 0.54, 1.0)
        e2 = ramp.color_ramp.elements.new(0.58)
        e2.color = (0.74, 0.78, 0.82, 1.0)
        e3 = ramp.color_ramp.elements.new(0.86)
        e3.color = (0.26, 0.44, 0.66, 1.0)
    else:
        bg.inputs["Strength"].default_value = 0.78
        elts[0].position = 0.0
        elts[0].color = (0.06, 0.024, 0.018, 1.0)
        elts[1].position = 0.43
        elts[1].color = (1.00, 0.46, 0.16, 1.0)
        e2 = ramp.color_ramp.elements.new(0.54)
        e2.color = (0.58, 0.22, 0.18, 1.0)
        e3 = ramp.color_ramp.elements.new(0.76)
        e3.color = (0.09, 0.08, 0.18, 1.0)

    mr = pbr._map_range(nt, sep.outputs["Z"], -0.16, 0.64, 0.0, 1.0, loc=(-220, 40), clamp=True)
    nt.links.new(mr, ramp.inputs["Fac"])

    n_cl = nt.nodes.new("ShaderNodeTexNoise")
    n_cl.location = (-360, -240)
    n_cl.inputs["Scale"].default_value = 2.4
    n_cl.inputs["Detail"].default_value = 5.0
    n_cl.inputs["Roughness"].default_value = 0.52
    nt.links.new(tc.outputs["Generated"], n_cl.inputs["Vector"])
    cl_mask = pbr._map_range(nt, n_cl.outputs["Fac"], 0.56, 0.84, 0.0, 0.26, loc=(-120, -240), clamp=True)
    cl_alt = pbr._map_range(nt, sep.outputs["Z"], 0.05, 0.26, 0.0, 1.0, loc=(-120, -420), clamp=True)
    cl_fac = pbr._math(nt, "MULTIPLY", cl_mask, cl_alt, loc=(60, -240), use_clamp=True)
    cl_col = (1.00, 0.88, 0.70) if not dusk else (0.94, 0.44, 0.18)
    sky_col = pbr._mix_rgba(nt, "MIX", cl_fac, ramp.outputs["Color"], cl_col, loc=(220, 60))
    nt.links.new(sky_col, bg.inputs["Color"])


# ===========================================================================
# 2. Expanded 4× Bone-Dry Wind-Rippled Sand Dunes & Stratified Red-Rock Mesas
# ===========================================================================
def render_desert_terrain_z(x: float, y: float) -> float:
    z = mos_karran_terrain_z(x, y)
    r = math.hypot(x, y)
    # Crisp eroded crags strictly on outer red-rock mesas (`R > 980 m`, well outside 4× city!)
    if r > 980.0 and z > 24.0:
        crag_w = min(1.0, (r - 980.0) / 320.0) * min(1.0, (z - 24.0) / 38.0)
        crag = (
            7.8 * abs(math.sin(x / 180.0 + 0.55 * math.cos(y / 165.0)))
            + 4.6 * math.cos((x * 0.76 - y * 0.65) / 92.0)
            + 2.4 * math.sin((x * 0.45 + y * 0.89) / 48.0)
        )
        z += crag_w * (crag - 4.8)
    if r > 3200.0:
        ft = min(1.0, (r - 3200.0) / 5600.0)
        ft_s = ft * ft * (3.0 - 2.0 * ft)
        m1 = 1.0 - abs(math.sin(x / 2300.0 + 0.4 * math.cos(y / 2050.0)))
        m2 = 1.0 - abs(math.cos((x * 0.65 - y * 0.75) / 1450.0))
        mesa_band = min(1.0, max(0.0, (0.62 * m1 + 0.38 * m2 - 0.38) * 2.2))
        mesa_band = mesa_band * mesa_band * (3.0 - 2.0 * mesa_band)
        z += ft_s * (38.0 + 260.0 * mesa_band)
    return z


def build_mos_karran_sand_material(name: str, *, dusk: bool = False) -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mats = pbr.list_available_materials()
    red_maps = mats["red_cliff_rock"].get("maps", {})
    dirt_maps = mats["desert_dirt"].get("maps", {})
    sand_maps = mats["sandstone_block"].get("maps", {})

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1860, 80)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1540, 80)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Metallic"].default_value = 0.0
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.24)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1620, -80)
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-1340, 140)
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-1340, -140)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    attr_pack = nt.nodes.new("ShaderNodeAttribute")
    attr_pack.attribute_name = "PackedEarth"
    attr_pack.location = (-1340, -760)

    def _box_tex(rel_path: str | None, scale: float, colorspace: str, loc: tuple[int, int]):
        if not rel_path:
            return None
        fpath = pbr.PBR_LIB_DIR / rel_path
        if not fpath.is_file():
            return None
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.location = (loc[0] - 220, loc[1])
        mp.inputs["Scale"].default_value = (scale, scale, scale)
        nt.links.new(geom.outputs["Position"], mp.inputs["Vector"])
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.location = loc
        tex.projection = "BOX"
        tex.projection_blend = 0.25
        tex.image = pbr._load_image_cached(fpath, colorspace=colorspace)
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        return tex

    t_red_col = _box_tex(red_maps.get("col"), 0.022, "sRGB", (-920, 560))
    t_red_nor = _box_tex(red_maps.get("nor_gl"), 0.022, "Non-Color", (-920, 260))
    t_dirt_col = _box_tex(dirt_maps.get("col"), 0.060, "sRGB", (-920, -40))
    t_dirt_nor = _box_tex(dirt_maps.get("nor_gl"), 0.060, "Non-Color", (-920, -340))
    # Use fine-scale organic desert_dirt (NOT rectangular sandstone_block masonry!) for PackedEarth
    # so open desert caravan approaches & plazas look like sun-baked packed sand, never a tiled mall slab!
    t_sand_col = _box_tex(dirt_maps.get("col"), 0.14, "sRGB", (-920, -640))

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-1040, 860)
    n_macro.inputs["Scale"].default_value = 0.0018
    n_macro.inputs["Detail"].default_value = 7.0
    n_macro.inputs["Roughness"].default_value = 0.62
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    mp_strata = nt.nodes.new("ShaderNodeMapping")
    mp_strata.location = (-1040, 1120)
    mp_strata.inputs["Scale"].default_value = (0.0018, 0.0018, 0.026)
    nt.links.new(geom.outputs["Position"], mp_strata.inputs["Vector"])
    n_strata = nt.nodes.new("ShaderNodeTexNoise")
    n_strata.location = (-780, 1120)
    n_strata.inputs["Scale"].default_value = 1.0
    n_strata.inputs["Detail"].default_value = 9.0
    n_strata.inputs["Roughness"].default_value = 0.66
    n_strata.inputs["Distortion"].default_value = 0.40
    nt.links.new(mp_strata.outputs["Vector"], n_strata.inputs["Vector"])
    z_band = pbr._mix_float(nt, 0.36, n_strata.outputs["Fac"], n_macro.outputs["Fac"], loc=(-420, 960))

    strata_ramp = nt.nodes.new("ShaderNodeValToRGB")
    strata_ramp.location = (-100, 860)
    se = strata_ramp.color_ramp.elements
    if not dusk:
        se[0].position = 0.24
        se[0].color = (0.42, 0.20, 0.11, 1.0)
        se[1].position = 0.50
        se[1].color = (0.60, 0.34, 0.19, 1.0)
        s2 = strata_ramp.color_ramp.elements.new(0.76)
        s2.color = (0.78, 0.54, 0.34, 1.0)
    else:
        se[0].position = 0.24
        se[0].color = (0.16, 0.068, 0.038, 1.0)
        se[1].position = 0.52
        se[1].color = (0.32, 0.145, 0.072, 1.0)
        s2 = strata_ramp.color_ramp.elements.new(0.80)
        s2.color = (0.48, 0.25, 0.125, 1.0)
    nt.links.new(z_band, strata_ramp.inputs["Fac"])

    cliff_col = (
        pbr._mix_rgba(nt, "MULTIPLY", 0.78, strata_ramp.outputs["Color"], t_red_col.outputs["Color"], loc=(180, 620))
        if t_red_col is not None else strata_ramp.outputs["Color"]
    )

    sand_a = (0.78, 0.58, 0.37) if not dusk else (0.32, 0.19, 0.105)
    sand_b = (0.92, 0.72, 0.48) if not dusk else (0.44, 0.26, 0.14)
    sand_var = pbr._mix_rgba(nt, "MIX", n_macro.outputs["Fac"], sand_a, sand_b, loc=(-80, 260))
    floor_col = (
        pbr._mix_rgba(nt, "MULTIPLY", 0.72, sand_var, t_dirt_col.outputs["Color"], loc=(180, 260))
        if t_dirt_col is not None else sand_var
    )

    cliff_mask = pbr._map_range(nt, sep_n.outputs["Z"], 0.72, 0.96, 1.0, 0.0, loc=(-240, 120), clamp=True)
    alt_red = pbr._map_range(nt, sep_p.outputs["Z"], 26.0, 96.0, 0.0, 0.82, loc=(-240, -60), clamp=True)
    rock_fac = pbr._math(nt, "MAXIMUM", cliff_mask, alt_red, loc=(0, 80), use_clamp=True)
    base_col = pbr._mix_rgba(nt, "MIX", rock_fac, floor_col, cliff_col, loc=(420, 380))

    pack_tint = (0.76, 0.52, 0.31) if not dusk else (0.30, 0.17, 0.09)
    pack_col = (
        pbr._mix_rgba(nt, "MULTIPLY", 0.58, pack_tint, t_sand_col.outputs["Color"], loc=(460, -480))
        if t_sand_col is not None else pack_tint
    )
    pack_fac = pbr._math(nt, "MULTIPLY", attr_pack.outputs["Fac"], 0.48, loc=(680, -480), use_clamp=True)
    final_col = pbr._mix_rgba(nt, "MIX", pack_fac, base_col, pack_col, loc=(980, 180))
    nt.links.new(final_col, bsdf.inputs["Base Color"])

    rough_dry = pbr._map_range(nt, n_macro.outputs["Fac"], 0.2, 0.8, 0.84, 0.95, loc=(680, -140), clamp=True)
    nt.links.new(rough_dry, bsdf.inputs["Roughness"])

    base_nor_sock = None
    if t_red_nor is not None and t_dirt_nor is not None:
        mix_nor = pbr._mix_rgba(nt, "MIX", rock_fac, t_dirt_nor.outputs["Color"], t_red_nor.outputs["Color"], loc=(680, -300))
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (940, -300)
        nmap.inputs["Strength"].default_value = 0.82
        nt.links.new(mix_nor, nmap.inputs["Color"])
        base_nor_sock = nmap.outputs["Normal"]

    mp_rip = nt.nodes.new("ShaderNodeMapping")
    mp_rip.location = (640, -680)
    mp_rip.inputs["Rotation"].default_value = (0.0, 0.0, 0.52)
    mp_rip.inputs["Scale"].default_value = (0.14, 0.035, 0.10)
    nt.links.new(geom.outputs["Position"], mp_rip.inputs["Vector"])
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (880, -680)
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = 1.6
    wave.inputs["Distortion"].default_value = 4.2
    wave.inputs["Detail"].default_value = 3.0
    nt.links.new(mp_rip.outputs["Vector"], wave.inputs["Vector"])

    bump_rip = nt.nodes.new("ShaderNodeBump")
    bump_rip.location = (1220, -320)
    bump_rip.inputs["Strength"].default_value = 0.26
    bump_rip.inputs["Distance"].default_value = 0.14
    nt.links.new(wave.outputs["Fac"], bump_rip.inputs["Height"])
    if base_nor_sock is not None:
        nt.links.new(base_nor_sock, bump_rip.inputs["Normal"])
    nt.links.new(bump_rip.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_mos_karran_desert_terrain(col: bpy.types.Collection, *, dusk: bool = False) -> None:
    """Expanded seamless bone-dry desert terrain (7.5 m inner grid across ±900 m, rings out to ±26 km)."""
    xs_in = [round(-900.0 + i * (1800.0 / 240.0), 2) for i in range(241)]
    ys_in = [round(-820.0 + i * (1640.0 / 220.0), 2) for i in range(221)]
    ring_steps = [1020, 1180, 1380, 1650, 2000, 2500, 3200, 4200, 5600, 7600, 10800, 16000, 25000]
    xs = sorted([-v for v in reversed(ring_steps)] + xs_in + ring_steps)
    ys = sorted([-v for v in reversed(ring_steps)] + ys_in + ring_steps)

    nx, ny = len(xs), len(ys)
    bm = bmesh.new()
    pack_layer = bm.loops.layers.float.new("PackedEarth")

    verts = [[None] * nx for _ in range(ny)]
    p_weights = [[0.0] * nx for _ in range(ny)]
    for iy, y in enumerate(ys):
        for ix, x in enumerate(xs):
            z = render_desert_terrain_z(x, y)
            verts[iy][ix] = bm.verts.new((x, y, z))
            if abs(x) < 920.0 and abs(y) < 840.0:
                p_weights[iy][ix] = desert_packed_earth_weight(x, y)

    for iy in range(ny - 1):
        for ix in range(nx - 1):
            v00 = verts[iy][ix]
            v10 = verts[iy][ix + 1]
            v11 = verts[iy + 1][ix + 1]
            v01 = verts[iy + 1][ix]
            f = bm.faces.new((v00, v10, v11, v01))
            f.smooth = True
            ws = (p_weights[iy][ix], p_weights[iy][ix + 1], p_weights[iy + 1][ix + 1], p_weights[iy + 1][ix])
            for lp, wv in zip(f.loops, ws):
                lp[pack_layer] = wv

    mesh = bpy.data.meshes.new("MK2_DesertTerrain")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(build_mos_karran_sand_material(f"MK2_Sand_{'Dusk' if dusk else 'Day'}", dusk=dusk))
    col.objects.link(bpy.data.objects.new("MK2_DesertTerrain", mesh))


# ===========================================================================
# 3. 100% WARM KHARIS RE-THEMING FIX (ZERO COOL GREY WALLS ANYWHERE!)
# ===========================================================================
def build_weathered_desert_signage_material(name: str = "MK2_WeatheredDesertSignage") -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (900, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (580, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Metallic"].default_value = 0.18
    bsdf.inputs["Roughness"].default_value = 0.78

    atlas_path = Path(PROJECT) / "SourceAssets" / "pbr_library" / "ui_decals" / "urban_storefront_signage_atlas.png"
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-260, 120)
    if atlas_path.is_file():
        tex.image = pbr._load_image_cached(atlas_path, colorspace="sRGB")

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-560, -240)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-320, -240)
    noise.inputs["Scale"].default_value = 2.8
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])
    grime_fac = pbr._map_range(nt, noise.outputs["Fac"], 0.35, 0.78, 0.14, 0.42, loc=(-80, -240), clamp=True)

    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.location = (-40, 120)
    hsv.inputs["Saturation"].default_value = 0.34
    hsv.inputs["Value"].default_value = 0.84
    nt.links.new(tex.outputs["Color"], hsv.inputs["Color"])

    warmed = pbr._mix_rgba(nt, "MULTIPLY", 0.90, hsv.outputs["Color"], (0.92, 0.68, 0.42), loc=(140, 120))
    weathered = pbr._mix_rgba(nt, "MIX", grime_fac, warmed, (0.50, 0.30, 0.16), loc=(340, 120))
    nt.links.new(weathered, bsdf.inputs["Base Color"])
    if bsdf.inputs.get("Emission Color") is not None:
        nt.links.new(weathered, bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 0.32
    return mat


def _build_matte_warm_baked_rust_material(
    name: str,
    base_id: str,
    tint: tuple[float, float, float],
    *,
    uv_scale: float = 0.72,
    metallic: float = 0.14,
    roughness: float = 0.82,
    dust_amount: float = 0.28,
) -> bpy.types.Material:
    """Custom matte sun-baked Kharis rust / oxidized scrap iron shader with ZERO cool silver
    edge-wear bleed (fixing V1 Shot 4's pale cool-grey metallic walls 100%!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mats = pbr.list_available_materials()
    spec = mats[base_id]
    maps = spec.get("maps", {})
    phys_m = float(spec.get("physical_size_m", 2.0))

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1100, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (800, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Metallic"].default_value = float(metallic)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.32)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-980, -180)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-740, 120)
    s = uv_scale / max(phys_m, 0.25)
    mp.inputs["Scale"].default_value = (s, s, s)
    nt.links.new(geom.outputs["Position"], mp.inputs["Vector"])

    def _tex(key: str, cs: str, loc: tuple[int, int]):
        rel = maps.get(key)
        if not rel:
            return None
        fp = pbr.PBR_LIB_DIR / rel
        if not fp.is_file():
            return None
        node = nt.nodes.new("ShaderNodeTexImage")
        node.location = loc
        node.projection = "BOX"
        node.projection_blend = 0.24
        node.image = pbr._load_image_cached(fp, colorspace=cs)
        nt.links.new(mp.outputs["Vector"], node.inputs["Vector"])
        return node

    n_col = _tex("col", "sRGB", (-440, 260))
    n_nor = _tex("nor_gl", "Non-Color", (-440, -140))

    # Warm dusty desert patina breakup (ochre-terracotta -> burnt sienna rust!)
    n_var = nt.nodes.new("ShaderNodeTexNoise")
    n_var.location = (-440, 520)
    n_var.inputs["Scale"].default_value = 0.28
    n_var.inputs["Detail"].default_value = 6.0
    nt.links.new(geom.outputs["Position"], n_var.inputs["Vector"])

    if n_col is not None:
        tinted = pbr._mix_rgba(nt, "MULTIPLY", 1.0, n_col.outputs["Color"], tint, loc=(-120, 260))
    else:
        tinted = tint

    # Blend warm Kharis ochre dust across upward faces & macro noise so EVERY metal stays warm!
    dust_fac = pbr._map_range(nt, n_var.outputs["Fac"], 0.28, 0.78, dust_amount * 0.45, dust_amount, loc=(80, 480), clamp=True)
    warmed = pbr._mix_rgba(nt, "MIX", dust_fac, tinted, (0.78, 0.54, 0.32), loc=(320, 240))
    nt.links.new(warmed, bsdf.inputs["Base Color"])

    if n_nor is not None:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.location = (220, -140)
        nm.inputs["Strength"].default_value = 1.05
        nt.links.new(n_nor.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_poor_kharis_replacement_palette(fs_mats: dict[str, bpy.types.Material]) -> dict[str, bpy.types.Material]:
    """100% warm dusty ochre/terracotta/baked-rust replacement palette directly anchored in
    `fs_mats["fs_adobe"]` + custom ZERO-cool-silver baked desert rust!"""
    baked_rust = _build_matte_warm_baked_rust_material(
        "MK2_BakedDesertRust", "corrugated_rust", tint=(0.94, 0.56, 0.30),
        uv_scale=0.78, metallic=0.14, roughness=0.82, dust_amount=0.30,
    )
    oxidized_iron = _build_matte_warm_baked_rust_material(
        "MK2_OxidizedWarmIron", "painted_steel", tint=(0.64, 0.36, 0.20),
        uv_scale=0.72, metallic=0.20, roughness=0.80, dust_amount=0.26,
    )
    warm_ochre_metal = _build_matte_warm_baked_rust_material(
        "MK2_WarmOchreSheetMetal", "painted_steel", tint=(0.86, 0.56, 0.32),
        uv_scale=0.65, metallic=0.12, roughness=0.84, dust_amount=0.36,
    )
    return {
        # Directly reuse the EXACT approved rich warm `fs_mats` adobe & sandstone shaders!
        "adobe": fs_mats["fs_adobe"],
        "adobe_trim": fs_mats["fs_adobe_trim"],
        "sandstone": fs_mats["fs_sandstone"],
        "corrugated_rust": baked_rust,
        "faded_metal": warm_ochre_metal,
        "dark_scrap": oxidized_iron,
        "rusty_grate": oxidized_iron,
        "wood": fs_mats["fs_wood"],
        "cloth_a": fs_mats["fs_canvas_a"],
        "cloth_b": fs_mats["fs_canvas_b"],
        "int_plaster": fs_mats["fs_adobe"],
        "int_floor": fs_mats["fs_sandstone"],
        "dusty_glass": pbr.get_glass_material("MK2_DustyDesertGlass", tint=(0.60, 0.48, 0.34), roughness=0.28, ior=1.48),
        "warm_lantern": pbr.get_emissive_material("MK2_RusticTungstenWarm", (1.00, 0.70, 0.30), strength=6.0),
        "amber_lantern": pbr.get_emissive_material("MK2_RusticSodiumAmber", (1.00, 0.50, 0.14), strength=5.0),
        "signage": build_weathered_desert_signage_material(),
        "dry_scrub": pbr.get_layered_material(
            "MK2_DryDesertScrub", "desert_dirt", tint=(0.56, 0.40, 0.22),
            climate="arid", climate_amount=0.45, wealth=0.14, wear=0.80, uv_scale=1.2, triplanar=True,
        ),
    }


def _remap_uv_slot_to_region(mesh: bpy.types.Mesh, slot_idx: int, region_key: str) -> None:
    if not mesh.uv_layers:
        return
    u0, v0, u1, v1 = cdi3.get_urban_signage_uv(region_key)
    uv_layer = mesh.uv_layers.active.data
    for poly in mesh.polygons:
        if poly.material_index != slot_idx:
            continue
        lidxs = list(poly.loop_indices)
        us = [uv_layer[li].uv.x for li in lidxs]
        vs = [uv_layer[li].uv.y for li in lidxs]
        umin, umax = min(us), max(us)
        vmin, vmax = min(vs), max(vs)
        du = max(1e-5, umax - umin)
        dv = max(1e-5, vmax - vmin)
        for li in lidxs:
            tx = (uv_layer[li].uv.x - umin) / du
            ty = (uv_layer[li].uv.y - vmin) / dv
            uv_layer[li].uv.x = u0 + tx * (u1 - u0)
            uv_layer[li].uv.y = v0 + ty * (v1 - v0)


SIGNAGE_BY_PART_ID: dict[str, str] = {
    "cdi2_interior_covered_market_bazaar_24m":   "grand_bazaar",
    "cdi_interior_city_cantina_bar_16m":         "noodle_ramen",
    "cdi_interior_industrial_dive_diner_16m":    "noodle_ramen",
    "cdi2_interior_ship_parts_garage_20m":       "blackmarket_salvage",
    "cdi3_interior_blackmarket_smuggler_den_18m": "blackmarket_salvage",
    "cdi2_interior_bounty_armory_guild_16m":     "blade_salvage_mods",
    "cdi_interior_medbay_clinic_16m":            "med_clinic",
    "cdi_interior_tech_market_shop_16m":         "blade_salvage_mods",
    "mkst_street_food_synth_cart_3m":            "grand_bazaar",
    "sh2_bazaar_salvage_stall_4m":               "grand_bazaar",
    "mku_worn_holo_menu_board_2m":               "blade_salvage_mods",
}


def retheme_reused_kits_for_poor_kharis(
    reused_meshes: dict[str, bpy.types.Mesh],
    poor_pal: dict[str, bpy.types.Material],
) -> int:
    """Re-themes EVERY reused `cdi*`, `sh2*`, `sh3*`, `mkf*`, `mku*`, `mkh*`, `mkst*` mesh
    strictly into warm sun-baked adobe plaster, warm terracotta rust, dusty sandstone & warm
    amber lantern glow — ZERO cool grey concrete or silver sheet-metal walls anywhere!"""
    replaced_slots = 0

    for pid, mesh in reused_meshes.items():
        if mesh is None:
            continue
        target_sign = SIGNAGE_BY_PART_ID.get(pid, "blackmarket_salvage")
        is_garage_or_armory = pid in (
            "cdi2_interior_ship_parts_garage_20m",
            "cdi2_interior_bounty_armory_guild_16m",
            "cdi_interior_medbay_clinic_16m",
            "cdi_interior_tech_market_shop_16m",
        )

        for mi, mat in enumerate(mesh.materials):
            if mat is None:
                continue
            mn = mat.name.lower()

            # Preserve pad markings on `sh2_starport_pad_24m`
            if "pad_surface" in mn or "scifi_pad" in mn:
                continue

            # 1. Signage / Screens / Decals -> Weathered desert stencil signage
            if any(tok in mn for tok in ("signage", "decal", "ui_screen", "screen", "menu", "holo_disp", "atlas")):
                mesh.materials[mi] = poor_pal["signage"]
                _remap_uv_slot_to_region(mesh, mi, target_sign)
                replaced_slots += 1
                continue

            # 2. Emissives -> Warm dusty tungsten / amber lantern glow (ZERO cyan/pink neon!)
            if any(tok in mn for tok in ("emi_", "emissive", "glow", "neon", "lamp", "light_strip", "forge_glow")):
                if any(tok in mn for tok in ("cyan", "blue", "teal", "holo", "solar", "emerald", "strip", "welding")):
                    if pid.startswith(("cdi", "sh2_", "sh3_")) and "sconce" not in pid and "floodlight" not in pid:
                        mesh.materials[mi] = poor_pal["amber_lantern"] if ("lamp" in mn or "lantern" in mn) else poor_pal["faded_metal"]
                    else:
                        mesh.materials[mi] = poor_pal["amber_lantern"]
                else:
                    mesh.materials[mi] = poor_pal["warm_lantern"] if "warm" in mn or "gold" in mn else poor_pal["amber_lantern"]
                replaced_slots += 1
                continue

            # 3. Glass -> Sand-pitted dusty smoked desert glass
            if "glass" in mn or "window" in mn or "crystal" in mn:
                mesh.materials[mi] = poor_pal["dusty_glass"]
                replaced_slots += 1
                continue

            # 4. Foliage / Planters -> Dry tawny desert scrub
            if any(tok in mn for tok in ("foliage", "plant", "leaf", "moss", "palm", "olive", "grass")):
                mesh.materials[mi] = poor_pal["dry_scrub"]
                replaced_slots += 1
                continue

            # 5. Cloth / Tarps / Awnings / Cushions -> Sun-faded burnt terracotta & ochre canvas
            if any(tok in mn for tok in ("cloth", "canvas", "tarp", "awning", "bazaar_saffron", "bazaar_terracotta", "bazaar_indigo", "bazaar_sage", "velvet", "cushion", "fabric")):
                mesh.materials[mi] = poor_pal["cloth_a"] if (mi % 2 == 0) else poor_pal["cloth_b"]
                replaced_slots += 1
                continue

            # 6. Wood / Timber -> Sun-bleached weathered desert timber
            if any(tok in mn for tok in ("wood", "cedar", "walnut", "timber", "plank")):
                mesh.materials[mi] = poor_pal["wood"]
                replaced_slots += 1
                continue

            # 7. Floors / Paving -> Dusty worn sandstone flagstones
            if any(tok in mn for tok in ("floor", "terrazzo", "oil_concrete", "paver", "cobble", "tarmac", "asphalt")):
                mesh.materials[mi] = poor_pal["sandstone"]
                replaced_slots += 1
                continue

            # 8. Grates / Drains -> Warm oxidized rusty iron grate
            if any(tok in mn for tok in ("grate", "mesh", "drain", "grille")):
                mesh.materials[mi] = poor_pal["rusty_grate"]
                replaced_slots += 1
                continue

            # 9. Salvage Garages & Enterable Building Main Cladding Fix (V1 Shot 4 Fix!):
            #    Map `cdi_corrugated_steel`, `cdi_brutalist_concrete`, `cdi2_armory_gunmetal` on
            #    enterable buildings directly to warm sun-baked `fs_adobe` / `MK2_WarmOchreSheetMetal`!
            if is_garage_or_armory and any(tok in mn for tok in ("corrugated_steel", "corrugatedsteel", "brutalist", "concrete", "armory_gunmetal", "armorygunmetal", "ceramic")):
                mesh.materials[mi] = poor_pal["adobe"] if ("concrete" in mn or "brutalist" in mn or "ceramic" in mn) else poor_pal["adobe_trim"]
                replaced_slots += 1
                continue

            # 10. Corrugated / Metals / Steel / Titanium / Hull / Frames -> Warm Baked Desert Rust & Oxidized Iron!
            if (
                any(tok in mn for tok in (
                    "corrugated", "rust", "steel", "titanium", "gunmetal", "alloy", "metal", "iron",
                    "chrome", "brass", "copper", "bronze", "gold", "hull", "container", "louver",
                    "cable", "rubber", "pipe", "recess", "navy", "cobalt", "charcoal", "hazard",
                ))
                and not any(tok in mn for tok in ("concrete", "limestone", "travertine", "plaster", "adobe", "sandstone"))
            ):
                if any(tok in mn for tok in ("corrugated", "rust", "container", "copper", "louver", "hull")):
                    mesh.materials[mi] = poor_pal["corrugated_rust"]
                elif any(tok in mn for tok in ("bronze", "gold", "brass", "painted", "accent", "orange", "red", "teal", "hazard", "ochre")):
                    mesh.materials[mi] = poor_pal["faded_metal"]
                else:
                    mesh.materials[mi] = poor_pal["dark_scrap"]
                replaced_slots += 1
                continue

            # 11. All Remaining Walls / Concrete / Limestone / Plaster / Stone -> Warm Sun-Baked Adobe!
            if any(tok in mn for tok in ("trim", "brick", "terracotta", "dado")):
                mesh.materials[mi] = poor_pal["adobe_trim"]
            elif "sandstone" in mn:
                mesh.materials[mi] = poor_pal["sandstone"]
            else:
                mesh.materials[mi] = poor_pal["adobe"]
            replaced_slots += 1

    return replaced_slots


# ===========================================================================
# 4. In-Memory Multi-Kit Cache Loader (All 88 Meshes in mos_karran_v2.json!)
# ===========================================================================
def build_all_mos_karran_meshes(used_pids: set[str], *, eyelevel_detail: bool = True) -> dict[str, bpy.types.Mesh]:
    cache: dict[str, bpy.types.Mesh] = {}
    reused_to_retheme: dict[str, bpy.types.Mesh] = {}

    mk_theme = SHANTY_THEMES["kharis_mos_karran"]
    fs_mats = build_shanty_theme_materials(mk_theme)
    fs_mats["fs_emissive_cyan"] = fs_mats["fs_emissive_amber"]
    fs_mats["fs_emissive_green"] = fs_mats["fs_emissive_warm"]
    # Warm down `fs_corrugated_alt` & `fs_dark_metal` slightly on native kit too so zero cool grey peeks out!
    fs_mats["fs_corrugated_alt"] = _build_matte_warm_baked_rust_material(
        "MK2_FS_WarmCorrugatedAlt", "painted_steel", tint=(0.76, 0.44, 0.24),
        uv_scale=0.78, metallic=0.14, roughness=0.82, dust_amount=0.30,
    )

    fs_ids = sorted(pid for pid in used_pids if pid.startswith("fs_"))
    for fid in fs_ids:
        vis_obj, col_obj, _meta = fs_kit.build_shanty_component(fid, materials=fs_mats, theme_id="kharis_mos_karran")
        m = vis_obj.data
        m.use_fake_user = True
        cache[fid] = m
        bpy.data.objects.remove(vis_obj, do_unlink=True)
        if col_obj is not None:
            cm = col_obj.data
            bpy.data.objects.remove(col_obj, do_unlink=True)
            if cm and cm.users == 0:
                bpy.data.meshes.remove(cm)

    for pfx, mod, mat_fn, cache_fn in (
        ("cdi_",  cdi,  "build_cdi_materials",  "build_cdi_kit_cache"),
        ("cdi2_", cdi2, "build_cdi2_materials", "build_cdi2_kit_cache"),
        ("cdi3_", cdi3, "build_cdi3_materials", "build_cdi3_kit_cache"),
    ):
        ids = sorted(pid for pid in used_pids if pid.startswith(pfx))
        if ids:
            mats_w = getattr(mod, mat_fn)(twilight=False)
            sub_c, _ = getattr(mod, cache_fn)(mats_w, part_ids=ids, twilight=False, verbose=False)
            for k, m in sub_c.items():
                m.use_fake_user = True
                cache[k] = m
                reused_to_retheme[k] = m

    sh2_ids = sorted(pid for pid in used_pids if pid.startswith("sh2_"))
    for sid in sh2_ids:
        vis_obj, col_obj, _meta = sh2.build_sh2_component(sid, biome="kharis")
        m = vis_obj.data
        m.use_fake_user = True
        cache[sid] = m
        reused_to_retheme[sid] = m
        bpy.data.objects.remove(vis_obj, do_unlink=True)
        if col_obj is not None:
            bpy.data.objects.remove(col_obj, do_unlink=True)

    sh3_ids = sorted(pid for pid in used_pids if pid.startswith("sh3_"))
    if sh3_ids:
        sh3_mats = sh3.build_sh3_materials("frontier_arid", twilight=False)
        sh3_c, _ = sh3.build_shanty_v3_cache(sh3_mats, verbose=False)
        for k, m in sh3_c.items():
            if k in used_pids:
                m.use_fake_user = True
                cache[k] = m
                reused_to_retheme[k] = m

    if eyelevel_detail:
        mkf_ids = sorted(pid for pid in used_pids if pid.startswith("mkf_"))
        if mkf_ids:
            mkf_mats = mkf.build_theme_materials("frontier_arid", climate="arid", climate_amount=0.55, wealth=0.18, wear=0.80)
            for k, m in mkf.build_micro_kit_frontier_cache(mkf_mats, part_ids=mkf_ids, verbose=False).items():
                m.use_fake_user = True
                cache[k] = m
                reused_to_retheme[k] = m

        mku_ids = sorted(pid for pid in used_pids if pid.startswith("mku_"))
        if mku_ids:
            mku_mats = mku.build_theme_materials("underworld_alley", climate="arid", climate_amount=0.55, wealth=0.15, wear=0.84)
            for k, m in mku.build_underworld_cache(mku_mats, part_ids=mku_ids, verbose=False).items():
                m.use_fake_user = True
                cache[k] = m
                reused_to_retheme[k] = m

        mkh_ids = sorted(pid for pid in used_pids if pid.startswith("mkh_"))
        if mkh_ids:
            mkh_mats = mkh.build_theme_materials("military_outpost", climate="arid", climate_amount=0.55, wealth=0.18, wear=0.82)
            for k, m in mkh.build_hangar_armory_cache(mkh_mats, part_ids=mkh_ids, verbose=False).items():
                m.use_fake_user = True
                cache[k] = m
                reused_to_retheme[k] = m

        mkst_ids = sorted(pid for pid in used_pids if pid.startswith("mkst_"))
        if mkst_ids:
            mkst_mats = mkst.build_theme_materials("arden_civic", climate="arid", climate_amount=0.55, wealth=0.15, wear=0.84)
            for k, m in mkst.build_streetscape_cache(mkst_mats, part_ids=mkst_ids, verbose=False).items():
                m.use_fake_user = True
                cache[k] = m
                reused_to_retheme[k] = m

    poor_pal = build_poor_kharis_replacement_palette(fs_mats)
    n_rethemed = retheme_reused_kits_for_poor_kharis(reused_to_retheme, poor_pal)
    print(f"[preview_mos_karran V2] Built {len(cache)} unique meshes ({len(fs_ids)} native fs_*) | re-themed {n_rethemed} reused slots to 100% warm ochre/terracotta/baked-rust Kharis PBR!", flush=True)
    return cache


def stamp_mesh(
    col: bpy.types.Collection,
    mesh: bpy.types.Mesh,
    loc: tuple[float, float, float],
    *,
    yaw_deg: float = 0.0,
    pitch_deg: float = 0.0,
    roll_deg: float = 0.0,
    scale: float | tuple[float, float, float] = 1.0,
    name: str = "M",
) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler((math.radians(roll_deg), math.radians(pitch_deg), math.radians(yaw_deg)), "XYZ")
    obj.scale = Vector((scale, scale, scale)) if isinstance(scale, (int, float)) else Vector(scale)
    col.objects.link(obj)
    return obj


# ===========================================================================
# 5. Heavily Sand-Weathered Wyvern V4.5 Freighters, Rocks & Twin Suns!
# ===========================================================================
class DustyFreighterWyvernLoader:
    GEAR_FILES = (
        "part_gear_main_l.glb",
        "part_gear_main_r.glb",
        "part_gear_nose.glb",
        "part_gear_nose_foot.glb",
        "part_gear_nose_brace.glb",
    )

    def __init__(self) -> None:
        self.hull_parts: list[tuple[bpy.types.Mesh, Matrix]] = []
        self.gear_parts: list[tuple[bpy.types.Mesh, Matrix]] = []
        self.ground_z_offset: float = 0.0
        self._loaded = False
        self.m_primary = pbr.get_layered_material("MK2_WyvSandHull", "painted_steel", tint=(0.78, 0.60, 0.42), climate="arid", climate_amount=0.58, wealth=0.18, wear=0.82, uv_scale=0.5, triplanar=True)
        self.m_secondary = pbr.get_layered_material("MK2_WyvRustMetal", "corrugated_rust", tint=(0.50, 0.34, 0.24), climate="arid", climate_amount=0.52, wealth=0.16, wear=0.84, uv_scale=0.6, triplanar=True)
        self.m_accent = pbr.get_layered_material("MK2_WyvRustRed", "painted_steel", tint=(0.74, 0.32, 0.14), climate="arid", climate_amount=0.45, wealth=0.18, wear=0.82, uv_scale=0.6, triplanar=True)
        self.m_dark = pbr.get_layered_material("MK2_WyvScorched", "dark_metal", tint=(0.28, 0.22, 0.18), climate="arid", climate_amount=0.45, wealth=0.15, wear=0.85, uv_scale=0.6, triplanar=True)

    def _remap(self, mname: str) -> bpy.types.Material:
        ml = mname.lower()
        if "glass" in ml:
            return pbr.get_glass_material("MK2_WyvGlass", tint=(0.24, 0.22, 0.18), roughness=0.16, ior=1.50)
        if "engine" in ml or "glow" in ml:
            return pbr.get_emissive_material("MK2_WyvEngine", (1.00, 0.54, 0.16), strength=10.0)
        if "light_red" in ml:
            return pbr.get_emissive_material("MK2_WyvRed", (1.00, 0.24, 0.08), strength=6.0)
        if "light" in ml or "screen" in ml:
            return pbr.get_emissive_material("MK2_WyvWarm", (1.00, 0.72, 0.34), strength=4.5)
        if "hazard" in ml or "accent" in ml:
            return self.m_accent
        if "hull_primary" in ml or "hull_trim" in ml:
            return self.m_primary
        if "hull_secondary" in ml or "metal_bare" in ml or "gear" in ml:
            return self.m_secondary
        return self.m_dark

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

    def place_ship(
        self,
        col: bpy.types.Collection,
        loc: tuple[float, float, float],
        *,
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        landed: bool = True,
        scale: float = 0.84,
        name: str = "MK2_Wyvern",
    ) -> None:
        if not self.load():
            return
        z_shift = self.ground_z_offset * scale if landed else 0.0
        xform = (
            Matrix.Translation(Vector((loc[0], loc[1], loc[2] + z_shift)))
            @ Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix().to_4x4()
            @ Matrix.Diagonal((scale, scale, scale, 1.0))
        )
        parts = self.hull_parts + (self.gear_parts if landed else [])
        for i, (m, lm) in enumerate(parts):
            obj = bpy.data.objects.new(f"{name}_{i}", m)
            obj.matrix_world = xform @ lm
            col.objects.link(obj)


def _build_desert_rock_and_dusk_protos() -> dict[str, bpy.types.Mesh]:
    protos: dict[str, bpy.types.Mesh] = {}
    rock_mat = pbr.get_layered_material(
        "MK2_SandstoneOutcrop", "red_cliff_rock", tint=(0.64, 0.38, 0.22),
        climate="arid", climate_amount=0.06, wealth=0.15, wear=0.72, uv_scale=0.22, triplanar=True,
        rough_bias=0.12, bump_strength=1.35,
    )
    for bi, seed in enumerate((17, 43)):
        rng_b = random.Random(seed)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in bm.verts:
            v.co.x *= rng_b.uniform(1.0, 1.65)
            v.co.y *= rng_b.uniform(0.85, 1.40)
            v.co.z *= rng_b.uniform(0.28, 0.58)
            if v.co.z < 0:
                v.co.z *= 0.35
        m = bpy.data.meshes.new(f"MK2_RockOutcrop_{bi}")
        bm.to_mesh(m)
        bm.free()
        m.materials.append(rock_mat)
        m.use_fake_user = True
        protos[f"rock_{bi}"] = m

    for bk, rgb in (("dusk_amber", (1.00, 0.58, 0.18)), ("dusk_warm", (1.00, 0.76, 0.38))):
        bm_b = bmesh.new()
        for ox, oy, oz, rad in ((0.0, 0.0, 1.1, 0.90), (-2.6, 1.8, 0.9, 0.70), (2.5, -1.9, 1.0, 0.75)):
            bmesh.ops.create_icosphere(bm_b, subdivisions=1, radius=rad, matrix=Matrix.Translation((ox, oy, oz)))
        mb = bpy.data.meshes.new(f"MK2_{bk}")
        bm_b.to_mesh(mb)
        bm_b.free()
        mb.materials.append(pbr.get_emissive_material(f"MK2_{bk}_Mat", rgb, strength=16.0))
        mb.use_fake_user = True
        protos[bk] = mb

    # Limb-darkened Tatooine Twin Suns sized for the 4× vista!
    for sk, rad, core_rgb, rim_rgb, core_st, rim_st in (
        ("twin_sun_primary",   175.0, (1.00, 0.78, 0.36), (0.98, 0.28, 0.05), 8.5, 2.2),
        ("twin_sun_companion", 112.0, (1.00, 0.62, 0.26), (0.86, 0.18, 0.04), 7.2, 1.8),
    ):
        bm_s = bmesh.new()
        bmesh.ops.create_uvsphere(bm_s, u_segments=32, v_segments=20, radius=rad)
        ms = bpy.data.meshes.new(f"MK2_{sk}")
        bm_s.to_mesh(ms)
        bm_s.free()
        ms.shade_smooth()
        smat = bpy.data.materials.new(f"MK2_{sk}_Mat")
        smat.use_nodes = True
        snt = smat.node_tree
        snt.nodes.clear()
        sout = snt.nodes.new("ShaderNodeOutputMaterial")
        semi = snt.nodes.new("ShaderNodeEmission")
        snt.links.new(semi.outputs["Emission"], sout.inputs["Surface"])
        lw = snt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.58
        col_mix = pbr._mix_rgba(snt, "MIX", lw.outputs["Facing"], core_rgb, rim_rgb, loc=(-120, 120))
        st_mix = pbr._mix_float(snt, lw.outputs["Facing"], core_st, rim_st, loc=(-120, -120))
        snt.links.new(col_mix, semi.inputs["Color"])
        snt.links.new(st_mix, semi.inputs["Strength"])
        ms.materials.append(smat)
        ms.use_fake_user = True
        protos[sk] = ms

    return protos


# ===========================================================================
# 6. Single-Load Scene Composition & Reversible Golden-Hour ↔ Twin-Sun Dusk Switch
# ===========================================================================
def apply_lighting_mode(scene: bpy.types.Scene, ctx: dict[str, Any], *, dusk: bool) -> None:
    col_lights = ctx["col_lights"]
    col_dusk_fx = ctx["col_dusk_fx"]

    for obj in list(col_lights.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for lgt in list(bpy.data.lights):
        if lgt.users == 0:
            bpy.data.lights.remove(lgt)

    setup_tatooine_sky(scene, dusk=dusk)
    col_dusk_fx.hide_render = (not dusk)
    col_dusk_fx.hide_viewport = (not dusk)

    if dusk and not ctx["is_dusk_mats"]:
        terr = bpy.data.meshes.get("MK2_DesertTerrain")
        if terr and terr.materials:
            ctx["terr_day_mat"] = terr.materials[0]
            terr.materials[0] = build_mos_karran_sand_material("MK2_Sand_Dusk", dusk=True)
        boosted = []
        for mat in bpy.data.materials:
            if not mat.use_nodes or mat.node_tree is None:
                continue
            mn = mat.name.lower()
            if any(tok in mn for tok in ("dusk_", "twin_sun", "mk2_sand")):
                continue
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED":
                    es = node.inputs.get("Emission Strength")
                    if es is not None and (not es.is_linked) and es.default_value > 0.08:
                        boosted.append((es, float(es.default_value)))
                        es.default_value = min(18.0, float(es.default_value) * 3.0)
        ctx["boosted_mats"] = boosted
        ctx["is_dusk_mats"] = True
    elif (not dusk) and ctx["is_dusk_mats"]:
        terr = bpy.data.meshes.get("MK2_DesertTerrain")
        if terr and ctx.get("terr_day_mat"):
            terr.materials[0] = ctx["terr_day_mat"]
        for sock, val in ctx.get("boosted_mats", []):
            sock.default_value = val
        ctx["is_dusk_mats"] = False

    if not dusk:
        # Warm low-angle Tatooine golden-hour sunlight sculpting domes, arches, vigas & sand ripples!
        add_light(col_lights, "Sun_TatooineGold", "SUN", (-1800, -1450, 680), energy=6.5, color=(1.00, 0.80, 0.56), target=(0, 0, 12), angle_deg=1.1)
        add_light(col_lights, "Sun_WarmSkyFill",  "SUN", (+1500, +1200, 1100), energy=1.05, color=(0.88, 0.84, 0.82), target=(0, 0, 12), angle_deg=8.0)

        # Warm practical interior & lantern pools in Hero Eye-Level Shots (03, 04, 05, 06, 08, 09, 10)
        for lname, lx, ly, lz, ene, rgb, psz in (
            ("Baz_TowerPortal", +96.0,  0.0, 10.2, 28000.0, (1.00, 0.72, 0.34), 2.6),
            ("Baz_MidCanopy",   +56.0,  0.0, 10.0, 14000.0, (1.00, 0.74, 0.38), 2.4),
            ("Baz_ForeWarm",    +32.0,  0.0,  9.6, 11000.0, (1.00, 0.76, 0.42), 2.2),
        ):
            wx, wy = local_to_world(lx, ly, HERO_WIDE_BAZAAR_ORIGIN, HERO_WIDE_BAZAAR_YAW)
            add_light(col_lights, lname, "POINT", (wx, wy, lz), energy=ene, color=rgb, size=psz)

        for aname, lx, ly, lz, ene, rgb, psz in (
            ("Alley_Diner",   -16.0, +4.0,  9.8, 16000.0, (1.00, 0.70, 0.32), 1.8),
            ("Alley_Den",     -15.5, -4.0,  9.8, 15000.0, (1.00, 0.52, 0.20), 1.8),
            ("Alley_Mid",      -2.0,  0.0,  9.8,  9000.0, (1.00, 0.64, 0.26), 1.6),
            ("Alley_Far",     +14.0,  0.0,  9.8, 10000.0, (1.00, 0.64, 0.26), 1.6),
        ):
            ax, ay = local_to_world(lx, ly, HERO_SKINNY_ALLEY_ORIGIN, HERO_SKINNY_ALLEY_YAW)
            add_light(col_lights, aname, "POINT", (ax, ay, lz), energy=ene, color=rgb, size=psz)

        # Warm salvage glow inside Bay 94 Garage & Bay 77 Smuggler Alley Exit
        gx, gy = local_to_world(-1.5, +18.0, DOCK_BAY_94, DOCK_BAY_94_YAW)
        add_light(col_lights, "Bay94_GarageWarm", "POINT", (gx, gy, 9.5), energy=26000.0, color=(1.00, 0.68, 0.28), size=2.4)
        b7x, b7y = local_to_world(+18.0, 0.0, HERO_BAY77_ALLEY_ORIGIN, HERO_BAY77_ALLEY_YAW)
        add_light(col_lights, "Bay77_GateWarm", "POINT", (b7x, b7y, 9.6), energy=16000.0, color=(1.00, 0.64, 0.26), size=2.0)
        # Warm glowing arc inside Hero Junkyard #1
        jx, jy = local_to_world(0.0, 0.0, HERO_JUNKYARD_1_XY, HERO_JUNKYARD_1_YAW)
        add_light(col_lights, "Junk1_WeldWarm", "POINT", (jx, jy, 9.4), energy=14000.0, color=(1.00, 0.62, 0.22), size=2.2)
    else:
        # Iconic Tatooine Twin-Sun Warm Amber Dusk Rim + Glowing Market Streets, Spires & All 6 Docking Bays!
        add_light(col_lights, "Sun_TwinSunRim", "SUN", (-2600, +2100, 260), energy=1.80, color=(1.00, 0.48, 0.16), target=(0, 0, 14), angle_deg=2.2)
        add_light(col_lights, "Sun_DuskSky",    "SUN", (+1800, -1600, 1250), energy=0.48, color=(0.38, 0.30, 0.60), target=(0, 0, 14), angle_deg=10.0)
        dusk_pools = [
            ("Dusk_Bay94",         (DOCK_BAY_94[0], DOCK_BAY_94[1], 28.0),                     520000.0, (1.00, 0.64, 0.22), 22.0),
            ("Dusk_ControlSpire",  (CONTROL_SPIRE_XY[0], CONTROL_SPIRE_XY[1], 32.0),           380000.0, (1.00, 0.58, 0.18), 18.0),
            ("Dusk_Bay12",         (DOCK_BAY_12[0], DOCK_BAY_12[1], 26.0),                     420000.0, (1.00, 0.60, 0.20), 20.0),
            ("Dusk_Bay14",         (DOCK_BAY_14[0], DOCK_BAY_14[1], 26.0),                     420000.0, (1.00, 0.60, 0.20), 20.0),
            ("Dusk_Bay77",         (DOCK_BAY_77[0], DOCK_BAY_77[1], 26.0),                     380000.0, (1.00, 0.56, 0.18), 18.0),
            ("Dusk_Bay03",         (DOCK_BAY_03[0], DOCK_BAY_03[1], 28.0),                     380000.0, (1.00, 0.62, 0.22), 18.0),
            ("Dusk_Drydock",       (DOCK_BAY_DRYDOCK[0], DOCK_BAY_DRYDOCK[1], 28.0),           420000.0, (1.00, 0.56, 0.16), 20.0),
            ("Dusk_Caravanserai",  (CARAVANSERAI_TOWER_XY[0], CARAVANSERAI_TOWER_XY[1], 28.0), 460000.0, (1.00, 0.64, 0.22), 22.0),
            ("Dusk_GrandBazaar",   (HERO_WIDE_BAZAAR_ORIGIN[0], HERO_WIDE_BAZAAR_ORIGIN[1], 26.0), 420000.0, (1.00, 0.62, 0.20), 22.0),
            ("Dusk_Windcatcher",   (WINDCATCHER_KEEP_XY[0], WINDCATCHER_KEEP_XY[1], 32.0),     440000.0, (1.00, 0.64, 0.22), 22.0),
            ("Dusk_OldMedina",     (HERO_MED_MEDINA_ORIGIN[0], HERO_MED_MEDINA_ORIGIN[1], 28.0), 360000.0, (1.00, 0.62, 0.20), 22.0),
            ("Dusk_SmugglerAlley", (HERO_SKINNY_ALLEY_ORIGIN[0], HERO_SKINNY_ALLEY_ORIGIN[1], 26.0), 340000.0, (1.00, 0.54, 0.16), 20.0),
            ("Dusk_HeroJunk1",     (HERO_JUNKYARD_1_XY[0], HERO_JUNKYARD_1_XY[1], 26.0),       340000.0, (1.00, 0.58, 0.18), 18.0),
            ("Dusk_Foundry",       (FOUNDRY_TOWER_XY[0], FOUNDRY_TOWER_XY[1], 32.0),           360000.0, (1.00, 0.54, 0.16), 18.0),
            ("Dusk_SEQuarter1",    (+170.0, -170.0, 26.0),                                     360000.0, (1.00, 0.60, 0.20), 20.0),
            ("Dusk_SEQuarter2",    (+245.0, -135.0, 26.0),                                     340000.0, (1.00, 0.58, 0.18), 20.0),
        ]
        for hs in OUTER_HOMESTEAD_COMPOUNDS:
            hx, hy = hs["xy"]
            dusk_pools.append((f"Dusk_{hs['id']}", (hx, hy, 26.0), 260000.0, (1.00, 0.60, 0.20), 16.0))
        for lname, lloc, lene, lcol, lsz in dusk_pools:
            add_light(col_lights, lname, "POINT", lloc, energy=lene, color=lcol, size=lsz)


def compose_mos_karran_scene(scene: bpy.types.Scene, *, eyelevel_detail: bool = True) -> tuple[dict[str, Any], dict[str, Any]]:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(scene.collection.children):
        scene.collection.children.unlink(col)
    for lgt in list(bpy.data.lights):
        if lgt.users == 0:
            bpy.data.lights.remove(lgt)

    col_env = bpy.data.collections.new("MK2_DesertEnvironment")
    col_town = bpy.data.collections.new("MK2_DomedAdobeCity")
    col_micro = bpy.data.collections.new("MK2_GrittyMicroProps")
    col_ships = bpy.data.collections.new("MK2_DesertFreighters")
    col_rocks = bpy.data.collections.new("MK2_SandstoneOutcrops")
    col_dusk_fx = bpy.data.collections.new("MK2_TwinSunAndDuskLanterns")
    col_lights = bpy.data.collections.new("MK2_Lights")
    for c in (col_env, col_town, col_micro, col_ships, col_rocks, col_dusk_fx, col_lights):
        scene.collection.children.link(c)

    site = json.loads(Path(SITE_JSON).read_text(encoding="utf-8"))
    part_ids = site["block_part_ids"]
    used_pids = set(part_ids)

    # 1. Expanded 4× Wind-Rippled Sand & Red-Rock Mesa Terrain
    build_mos_karran_desert_terrain(col_env, dusk=False)

    # 2. Build ALL 88 meshes in-memory & apply 100% Warm Kharis Re-Theming Fix!
    mesh_cache = build_all_mos_karran_meshes(used_pids, eyelevel_detail=eyelevel_detail)
    protos = _build_desert_rock_and_dusk_protos()
    wyverns = DustyFreighterWyvernLoader()

    # 3. Park 6 Sand-Weathered Wyvern V4.5 Freighters inside ALL 6 Sunken Docking Bays!
    #    - Bay 94: dramatic 3/4 view for Shot 06!
    #    - Bay 12 & 14: twin freighters angled cleanly for Shot 07!
    #    - Bay 77: dramatic 3/4 view seen straight through the skinny alley gate in Shot 10!
    bay_yaws = [DOCK_BAY_94_YAW + 28.0, -36.0, +144.0, DOCK_BAY_77_YAW + 128.0, +42.0, -68.0]
    bay_scales = [0.82, 0.80, 0.80, 0.76, 0.78, 0.80]
    for pi, pd in enumerate(site["pads"]):
        pc = pd["centre"]
        wyverns.place_ship(
            col_ships, (pc[0], pc[1], pc[2] + 0.04),
            rot_deg=(0.0, 0.0, bay_yaws[pi % len(bay_yaws)]),
            landed=True, scale=bay_scales[pi % len(bay_scales)], name=f"MK2_Freighter_Bay{pi + 1}",
        )
    # 2 distant freighters banking smoothly across the golden desert sky!
    wyverns.place_ship(col_ships, (-160.0, +240.0, 145.0), rot_deg=(-5.0, 12.0, -34.0), landed=False, scale=1.05, name="MK2_Freighter_Approach1")
    wyverns.place_ship(col_ships, (+240.0, +320.0, 165.0), rot_deg=(+4.0, -10.0, -142.0), landed=False, scale=1.00, name="MK2_Freighter_Approach2")

    # 4. Instantiate ALL 41,697 HISM instances from `Content/Places/mos_karran_v2.json`!
    stats = {"town_meshes": 0, "micro_props": 0, "rocks": 0, "dusk_beads": 0, "missing": 0}
    occ = SpatialOccupancy(cell_size=36.0)
    dusk_pts: list[tuple[float, float, float, str]] = []

    for idx, row in enumerate(site["instances"]):
        pid = part_ids[row[0]]
        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        pitch = float(row[6]) if len(row) >= 7 else 0.0
        roll = float(row[7]) if len(row) >= 8 else 0.0
        sc = float(row[8]) if len(row) >= 9 else 1.0

        if pid == "sh2_starport_pad_24m":
            occ.add(x, y, 22.0)
        elif pid.startswith(("cdi_", "cdi2_", "cdi3_")):
            occ.add(x, y, 12.0)
            if idx % 2 == 0:
                dusk_pts.append((x, y, z + 3.2, "dusk_warm"))
        elif pid == "fs_street_lantern_post" and idx % 3 == 0:
            dusk_pts.append((x, y, z + 3.8, "dusk_amber"))
        elif pid == "fs_roof_dome_4m" and idx % 24 == 0:
            dusk_pts.append((x, y, z - 1.2, "dusk_warm"))

        mesh = mesh_cache.get(pid)
        if mesh is None:
            if pid.startswith(("mkf_", "mkh_", "mku_", "mkst_")) and not eyelevel_detail:
                continue
            stats["missing"] += 1
            continue

        is_micro = pid.startswith(("mkf_", "mkh_", "mku_", "mkst_"))
        target_col = col_micro if is_micro else col_town
        stamp_mesh(target_col, mesh, (x, y, z), yaw_deg=yaw, pitch_deg=pitch, roll_deg=roll, scale=sc, name=f"M{idx}")
        if is_micro:
            stats["micro_props"] += 1
        else:
            stats["town_meshes"] += 1

    # 5. Twin Tatooine Suns + Warm Dusk Lantern Beads (Hidden on Daylight Shots 01–11, Shown on Shot 12!)
    #    Shot 12 camera: eye=(+510, -630, 225) -> target=(-25, +35, 18), view dir ≈ (-0.61, +0.76, -0.23)
    stamp_mesh(col_dusk_fx, protos["twin_sun_primary"],   (-4350.0, +5350.0, 660.0), scale=1.0, name="MK2_TwinSun_Primary")
    stamp_mesh(col_dusk_fx, protos["twin_sun_companion"], (-3960.0, +5660.0, 415.0), scale=1.0, name="MK2_TwinSun_Companion")
    for bi, (bx, by, bz, bkey) in enumerate(dusk_pts):
        stamp_mesh(col_dusk_fx, protos[bkey], (bx, by, bz), yaw_deg=(bi * 53.0) % 360.0, scale=0.80, name=f"MK2_DuskBead_{bi}")
        stats["dusk_beads"] += 1

    # 6. Clustered Weathered Sandstone Outcrops framing outer dunes & mesas (strictly outside town!)
    rng_r = random.Random(202699)
    for ci in range(96):
        cx_r = rng_r.uniform(-1150.0, 1150.0)
        cy_r = rng_r.uniform(-1050.0, 1050.0)
        if occ.overlaps(cx_r, cy_r, 22.0) or desert_packed_earth_weight(cx_r, cy_r) > 0.22:
            continue
        cz_r = render_desert_terrain_z(cx_r, cy_r)
        if cz_r < 7.5 or cz_r > 115.0:
            continue
        for si in range(rng_r.randint(2, 4)):
            rx = cx_r + rng_r.uniform(-14.0, 14.0)
            ry = cy_r + rng_r.uniform(-14.0, 14.0)
            if occ.overlaps(rx, ry, 12.0):
                continue
            rz = render_desert_terrain_z(rx, ry)
            bsc = rng_r.uniform(3.2, 9.2) if si == 0 else rng_r.uniform(1.8, 4.8)
            stamp_mesh(col_rocks, protos[f"rock_{(ci + si) % 2}"], (rx, ry, rz - 0.28 * bsc), yaw_deg=rng_r.uniform(0, 360), scale=bsc, name=f"MK2_Rock_{ci}_{si}")
            stats["rocks"] += 1

    ctx = {
        "col_lights": col_lights,
        "col_micro": col_micro,
        "col_dusk_fx": col_dusk_fx,
        "is_dusk_mats": False,
    }
    apply_lighting_mode(scene, ctx, dusk=False)
    return stats, ctx


# ===========================================================================
# 7. All 12 Showcase Mos Karran V2 Camera Specs (`mk_v2_01..12`)
# ===========================================================================
_S03_EYE = local_to_world(+40.5, -0.20, HERO_WIDE_BAZAAR_ORIGIN, HERO_WIDE_BAZAAR_YAW)
_S03_TGT = local_to_world(+112.0, +0.15, HERO_WIDE_BAZAAR_ORIGIN, HERO_WIDE_BAZAAR_YAW)

_S04_EYE = local_to_world(-40.0, -0.65, HERO_MED_MEDINA_ORIGIN, HERO_MED_MEDINA_YAW)
_S04_TGT = local_to_world(+55.0, -0.25, HERO_MED_MEDINA_ORIGIN, HERO_MED_MEDINA_YAW)

_S05_EYE = local_to_world(-24.8, +0.05, HERO_SKINNY_ALLEY_ORIGIN, HERO_SKINNY_ALLEY_YAW)
_S05_TGT = local_to_world(+38.0, -0.05, HERO_SKINNY_ALLEY_ORIGIN, HERO_SKINNY_ALLEY_YAW)

_S06_EYE = local_to_world(-4.5, -14.8, DOCK_BAY_94, DOCK_BAY_94_YAW)
_S06_TGT = local_to_world(+9.0, +16.0, DOCK_BAY_94, DOCK_BAY_94_YAW)

_S08_EYE = local_to_world(-15.5, -0.5, HERO_JUNKYARD_1_XY, HERO_JUNKYARD_1_YAW)
_S08_TGT = local_to_world(+11.0, +0.8, HERO_JUNKYARD_1_XY, HERO_JUNKYARD_1_YAW)

_S09_EYE = local_to_world(-1.0, -13.5, MOISTURE_PLAZA_XY, MOISTURE_PLAZA_YAW)
_S09_TGT = local_to_world(0.0, +32.0, MOISTURE_PLAZA_XY, MOISTURE_PLAZA_YAW)

_S10_EYE = local_to_world(+10.5, 0.0, HERO_BAY77_ALLEY_ORIGIN, HERO_BAY77_ALLEY_YAW)
_S10_TGT = local_to_world(+48.0, 0.0, HERO_BAY77_ALLEY_ORIGIN, HERO_BAY77_ALLEY_YAW)


def build_shot_specs() -> list[dict[str, Any]]:
    return [
        {
            "id": 1,
            "filename": "mk_v2_01_city_macro_aerial_4x_scale.jpg",
            "title": "01. 4x Macro Aerial (1.8 km2 Medina-Grid)",
            "dusk": False,
            "show_micro": False,
            "eye": (-455.0, -765.0, 325.0),
            "target": (0.0, +25.0, 14.0),
            "lens": 24.0,
            "exposure": 0.04,
            "desc": "High hero aerial of 4x larger aligned medina-grid Mos Karran V2 (1,468 x 1,223 m), 6 sunken docking bays, 4 taller weathered adobe/iron landmarks, 6 scattered junkyards, 6 outer aligned homesteads & red-rock desert mesas",
        },
        {
            "id": 2,
            "filename": "mk_v2_02_low_aerial_medina_grid_and_bays.jpg",
            "title": "02. Low Oblique: Aligned Medina Grid & Bays",
            "dusk": False,
            "show_micro": False,
            "eye": (-185.0, -405.0, 148.0),
            "target": (+15.0, +20.0, 12.0),
            "lens": 24.0,
            "exposure": 0.04,
            "desc": "Lower oblique aerial proving tight street-aligned medina grid blocks across offset district axes, wide/medium/skinny street hierarchy, Twin Freight Bays 12/14, Central Bay 94 + 26.8 m Control Spire & 19.8 m Caravanserai Tower",
        },
        {
            "id": 3,
            "filename": "mk_v2_03_wide_grand_bazaar_arterial.jpg",
            "title": "03. Wide Grand Bazaar Arterial (11.2m)",
            "dusk": False,
            "show_micro": True,
            "eye": (_S03_EYE[0], _S03_EYE[1], 8.05),
            "target": (_S03_TGT[0], _S03_TGT[1], 15.4),
            "lens": 20.5,
            "exposure": 0.04,
            "desc": "Eye-level Wide Main Bazaar Street (11.2 m) flanked continuously by aligned domed mudbrick storefronts, draped overhead terracotta/ochre canopies, archways, clay jars & the 19.8 m Grand Caravanserai Arch-Tower rising ahead",
        },
        {
            "id": 4,
            "filename": "mk_v2_04_medium_medina_residential_street.jpg",
            "title": "04. Medium Medina Street (6.4m) + Stairs",
            "dusk": False,
            "show_micro": True,
            "eye": (_S04_EYE[0], _S04_EYE[1], 9.38),
            "target": (_S04_TGT[0], _S04_TGT[1], 10.6),
            "lens": 22.0,
            "exposure": 0.04,
            "desc": "Eye-level Medium Medina Residential Street (6.4 m) showing tightly aligned walled domed houses, wooden vigas, exterior mudbrick rooftop stairs, recessed arched doorways, overhanging mudbrick cross-arches & cloth shade sails",
        },
        {
            "id": 5,
            "filename": "mk_v2_05_skinny_smuggler_back_alley.jpg",
            "title": "05. Skinny Smuggler Back-Alley (3.4m)",
            "dusk": False,
            "show_micro": True,
            "eye": (_S05_EYE[0], _S05_EYE[1], 8.12),
            "target": (_S05_TGT[0], _S05_TGT[1], 8.95),
            "lens": 19.5,
            "exposure": 0.04,
            "desc": "Eye-level Skinnier Shanty Back-Alley (3.4 m) with corrugated-rust overhangs, overhead cloth tarps & pipes, weathered non-neon stencil signs, flush drain, oil drums & open smuggler doorways",
        },
        {
            "id": 6,
            "filename": "mk_v2_06_central_docking_bay_94_and_spire.jpg",
            "title": "06. Bay 94, Warm Garage & 26.8m Spire",
            "dusk": False,
            "show_micro": True,
            "eye": (_S06_EYE[0], _S06_EYE[1], 8.35),
            "target": (_S06_TGT[0], _S06_TGT[1], 12.2),
            "lens": 19.0,
            "exposure": 0.04,
            "desc": "Docking Bay 94 sunken circular pit with sand-weathered Wyvern, curved blast walls, warm ochre-adobe salvage garage (zero cool grey!) & the 26.8 m Starport Control Spire rising boldly above",
        },
        {
            "id": 7,
            "filename": "mk_v2_07_freight_twin_docking_bays_and_gantry.jpg",
            "title": "07. South Freight Twin Bays (12 & 14)",
            "dusk": False,
            "show_micro": True,
            "eye": (-52.0, -264.0, 24.5),
            "target": (+32.0, -214.0, 10.0),
            "lens": 25.0,
            "exposure": 0.04,
            "desc": "South Bulk Freight Twin Docking Bays (Bay 12 & 14) with landed Wyverns, rusted loading gantries, central cargo derrick crane, stacked freight pods, fuel tanks & surrounding aligned bazaar walls",
        },
        {
            "id": 8,
            "filename": "mk_v2_08_junkyard_and_ship_scrap_yard_eye_level.jpg",
            "title": "08. Scattered Junk & Ship-Scrap Yard",
            "dusk": False,
            "show_micro": True,
            "eye": (_S08_EYE[0], _S08_EYE[1], 8.35),
            "target": (_S08_TGT[0], _S08_TGT[1], 9.2),
            "lens": 20.0,
            "exposure": 0.04,
            "desc": "Eye-level inside Hero Junkyard Pocket #1 packed with stripped ship hull ribs, half-buried tilted engine nacelles, salvage jib crane, welding cradles, oil drums, corrugated mechanic lean-tos & framing domed adobe walls",
        },
        {
            "id": 9,
            "filename": "mk_v2_09_taller_windcatcher_keep_and_plaza.jpg",
            "title": "09. Moisture Plaza & 22.8m Windcatcher Keep",
            "dusk": False,
            "show_micro": True,
            "eye": (_S09_EYE[0], _S09_EYE[1], 9.25),
            "target": (_S09_TGT[0], _S09_TGT[1], 17.4),
            "lens": 22.0,
            "exposure": 0.04,
            "desc": "Eye-level from Moisture-Guild Plaza looking past dense moisture vaporators & stepped adobe cisterns up at the 22.8 m Water-Guild Windcatcher & Cistern Keep flanked by 2-3 story terraced domed adobe blocks",
        },
        {
            "id": 10,
            "filename": "mk_v2_10_smuggler_pit_bay77_and_alley_exit.jpg",
            "title": "10. Smuggler Alley Exit -> Bay 77 Pit",
            "dusk": False,
            "show_micro": True,
            "eye": (_S10_EYE[0], _S10_EYE[1], 8.22),
            "target": (_S10_TGT[0], _S10_TGT[1], 9.15),
            "lens": 21.0,
            "exposure": 0.04,
            "desc": "Eye-level inside a skinny 3.6 m corrugated/mudbrick back-alley punching straight through a salvage gate directly into hidden sunken Docking Bay 77 (East Smuggler Pit) with a landed Wyvern",
        },
        {
            "id": 11,
            "filename": "mk_v2_11_rooftop_terrace_skyline_and_junk_pockets.jpg",
            "title": "11. Rooftop Terrace Skyline & Junk Pockets",
            "dusk": False,
            "show_micro": True,
            "eye": (-188.0, -195.0, 26.5),
            "target": (+25.0, +30.0, 12.0),
            "lens": 24.0,
            "exposure": 0.04,
            "desc": "Rooftop-terrace level vista skimming over terraced domed adobe roofs, Hero Junkyard #1 below, Caravanserai Tower, Central Bay 94 + 26.8 m Control Spire & the sprawling 4x medina skyline",
        },
        {
            "id": 12,
            "filename": "mk_v2_12_twin_sun_dusk_4x_starport_city.jpg",
            "title": "12. Twin-Sun Dusk 4x Starport City",
            "dusk": True,
            "show_micro": False,
            "eye": (+440.0, -545.0, 198.0),
            "target": (-20.0, +30.0, 18.0),
            "lens": 23.0,
            "exposure": 0.28,
            "desc": "Golden-amber Tatooine Twin-Sun dusk hero shot over the full 4x domed-adobe skyline, taller Control Spire & Windcatcher silhouettes, warm glowing recessed windows, all 6 illuminated docking bays & distant desert mesas",
        },
    ]


# ===========================================================================
# 8. Clean 6-Up Contact Sheet Composer (<= 1400×1000, strictly < 480 KB!)
# ===========================================================================
def compose_six_up_sheet(
    sheet_path: str,
    banner_title: str,
    tiles: list[tuple[str, str]],  # [(img_path, caption), ...] length 6
) -> int:
    """Assembles a crisp 3×2 showcase contact sheet (`1380×610`, strictly `< 480 KB`) with
    dark warm charcoal framing & clean readable tile labels. Uses PIL directly if available,
    else shells out to system python3 (which has Pillow), else pure Blender/numpy fallback!"""
    try:
        from PIL import Image, ImageDraw, ImageFont
        has_pil = True
    except Exception:
        has_pil = False

    if not has_pil:
        import subprocess
        script = (
            "import json, os, sys\n"
            "from PIL import Image, ImageDraw, ImageFont\n"
            "sheet_path, banner_title, tiles_json = sys.argv[1], sys.argv[2], sys.argv[3]\n"
            "tiles = json.loads(tiles_json)\n"
            "tw, th, pad, cap_h, hdr_h = 440, 248, 14, 26, 44\n"
            "cols, rows = 3, 2\n"
            "W = pad + cols * (tw + pad)\n"
            "H = hdr_h + pad + rows * (th + cap_h + pad)\n"
            "canvas = Image.new('RGB', (W, H), (28, 22, 18))\n"
            "draw = ImageDraw.Draw(canvas)\n"
            "def _font(sz):\n"
            "  for fp in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf', '/System/Library/Fonts/Helvetica.ttc'):\n"
            "    if os.path.isfile(fp):\n"
            "      try: return ImageFont.truetype(fp, sz)\n"
            "      except Exception: pass\n"
            "  return ImageFont.load_default()\n"
            "f_hdr, f_cap = _font(19), _font(13)\n"
            "draw.rectangle([0, 0, W, hdr_h], fill=(42, 31, 22))\n"
            "draw.rectangle([0, hdr_h - 2, W, hdr_h], fill=(214, 146, 78))\n"
            "draw.text((pad, 11), banner_title, fill=(248, 232, 206), font=f_hdr)\n"
            "for idx, (ipath, cap) in enumerate(tiles[:6]):\n"
            "  r, c = divmod(idx, cols)\n"
            "  x0, y0 = pad + c * (tw + pad), hdr_h + pad + r * (th + cap_h + pad)\n"
            "  if os.path.isfile(ipath):\n"
            "    im = Image.open(ipath).convert('RGB').resize((tw, th), Image.Resampling.LANCZOS)\n"
            "    canvas.paste(im, (x0, y0))\n"
            "  draw.rectangle([x0, y0 + th, x0 + tw, y0 + th + cap_h], fill=(44, 33, 24))\n"
            "  draw.rectangle([x0, y0, x0 + tw - 1, y0 + th + cap_h - 1], outline=(140, 98, 60), width=1)\n"
            "  draw.text((x0 + 8, y0 + th + 5), cap, fill=(244, 224, 194), font=f_cap)\n"
            "for q in (86, 80, 74, 68):\n"
            "  canvas.save(sheet_path, 'JPEG', quality=q, optimize=True, progressive=True)\n"
            "  if os.path.getsize(sheet_path) <= 465000: break\n"
        )
        for pybin in ("/usr/bin/python3", "python3"):
            proc = subprocess.run([pybin, "-c", script, sheet_path, banner_title, json.dumps(tiles)], capture_output=True, text=True)
            if proc.returncode == 0 and os.path.isfile(sheet_path):
                return os.path.getsize(sheet_path)
        # Pure Blender/numpy fallback (zero PIL dependency!)
        import numpy as np
        tw, th, pad = 440, 248, 12
        W = pad + 3 * (tw + pad)
        H = pad + 2 * (th + pad)
        arr = np.full((H, W, 4), [0.11, 0.09, 0.07, 1.0], dtype=np.float32)
        for idx, (ipath, _cap) in enumerate(tiles[:6]):
            if not os.path.isfile(ipath):
                continue
            r, c = divmod(idx, 3)
            img = bpy.data.images.load(ipath)
            img.scale(tw, th)
            px = np.array(img.pixels[:], dtype=np.float32).reshape((th, tw, 4))
            bpy.data.images.remove(img)
            # Blender images are bottom-up: row 0 is top -> y_bot = pad + (1 - r) * (th + pad)
            y0 = pad + (1 - r) * (th + pad)
            x0 = pad + c * (tw + pad)
            arr[y0:y0 + th, x0:x0 + tw, :] = px
        out_img = bpy.data.images.new("MK2_SheetTmp", width=W, height=H, alpha=False)
        out_img.pixels.foreach_set(arr.ravel())
        bpy.context.scene.render.image_settings.file_format = "JPEG"
        bpy.context.scene.render.image_settings.quality = 86
        out_img.save_render(sheet_path)
        bpy.data.images.remove(out_img)
        return enforce_jpeg_under_limit(sheet_path, max_bytes=465_000)

    tw, th = 440, 248
    pad = 14
    cap_h = 26
    hdr_h = 44
    cols, rows = 3, 2
    W = pad + cols * (tw + pad)
    H = hdr_h + pad + rows * (th + cap_h + pad)
    canvas = Image.new("RGB", (W, H), (28, 22, 18))
    draw = ImageDraw.Draw(canvas)

    def _font(sz: int):
        for fp in (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ):
            if os.path.isfile(fp):
                try:
                    return ImageFont.truetype(fp, sz)
                except Exception:
                    pass
        return ImageFont.load_default()

    f_hdr = _font(19)
    f_cap = _font(13)

    draw.rectangle([0, 0, W, hdr_h], fill=(42, 31, 22))
    draw.rectangle([0, hdr_h - 2, W, hdr_h], fill=(214, 146, 78))
    draw.text((pad, 11), banner_title, fill=(248, 232, 206), font=f_hdr)

    for idx, (ipath, cap) in enumerate(tiles[:6]):
        r, c = divmod(idx, cols)
        x0 = pad + c * (tw + pad)
        y0 = hdr_h + pad + r * (th + cap_h + pad)
        if os.path.isfile(ipath):
            im = Image.open(ipath).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
            canvas.paste(im, (x0, y0))
        draw.rectangle([x0, y0 + th, x0 + tw, y0 + th + cap_h], fill=(44, 33, 24))
        draw.rectangle([x0, y0, x0 + tw - 1, y0 + th + cap_h - 1], outline=(140, 98, 60), width=1)
        draw.text((x0 + 8, y0 + th + 5), cap, fill=(244, 224, 194), font=f_cap)

    canvas.save(sheet_path, "JPEG", quality=86, optimize=True, progressive=True)
    return enforce_jpeg_under_limit(sheet_path, max_bytes=465_000)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Render 12 Mos Karran V2 shots + 2 6-up sheets in ONE scene load")
    ap.add_argument("--samples", type=int, default=40)
    ap.add_argument("--width", type=int, default=1344)
    ap.add_argument("--height", type=int, default=756)
    ap.add_argument("--shots", type=str, default="1,2,3,4,5,6,7,8,9,10,11,12")
    ap.add_argument("--sheets-only", action="store_true")
    args = ap.parse_args(argv)

    os.makedirs(OUT_DIR, exist_ok=True)
    all_specs = build_shot_specs()

    if not args.sheets_only:
        want_shots = {int(s.strip()) for s in args.shots.split(",") if s.strip()}
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        t_build = time.time()
        need_eyelevel = any(s["show_micro"] for s in all_specs if s["id"] in want_shots)
        stats, ctx = compose_mos_karran_scene(sc, eyelevel_detail=need_eyelevel)
        build_s = round(time.time() - t_build, 2)
        print(f"[preview_mos_karran V2] Built SINGLE-LOAD scene in {build_s}s | {stats}", flush=True)

        selected = [s for s in all_specs if s["id"] in want_shots]
        selected.sort(key=lambda s: (1 if s["dusk"] else 0, s["id"]))

        summary: dict[str, Any] = {
            "version": "mos_karran_v2",
            "single_scene_load": True,
            "samples": args.samples,
            "resolution": [args.width, args.height],
            "build_s": build_s,
            "stats": stats,
            "shots": {},
        }

        current_dusk = False
        for spec in selected:
            if spec["dusk"] != current_dusk:
                t_sw = time.time()
                apply_lighting_mode(sc, ctx, dusk=spec["dusk"])
                current_dusk = spec["dusk"]
                print(f"[preview_mos_karran V2] Switched to {'TWIN-SUN DUSK' if current_dusk else 'GOLDEN DAYLIGHT'} in {time.time() - t_sw:.2f}s", flush=True)

            ctx["col_micro"].hide_render = (not spec["show_micro"])

            t0 = time.time()
            configure_cycles_render(sc, width=args.width, height=args.height, samples=args.samples, exposure=spec["exposure"], jpeg_quality=86)
            set_camera(sc, spec["eye"], spec["target"], lens=spec["lens"])
            out_path = os.path.join(OUT_DIR, spec["filename"])
            sc.render.filepath = out_path
            bpy.ops.render.render(write_still=True)
            sz_b = enforce_jpeg_under_limit(out_path, max_bytes=465_000)
            rs = round(time.time() - t0, 2)
            print(f"[preview_mos_karran V2] [{spec['id']:02d}/12] Saved {spec['filename']} ({sz_b // 1024} KB) in {rs}s", flush=True)
            summary["shots"][spec["filename"]] = {
                "shot_id": spec["id"],
                "render_s": rs,
                "size_kb": round(sz_b / 1024.0, 1),
                "desc": spec["desc"],
            }

        sum_path = os.path.join(OUT_DIR, "mos_karran_v2_render_summary.json")
        if os.path.isfile(sum_path):
            try:
                prev = json.loads(Path(sum_path).read_text(encoding="utf-8"))
                merged = dict(prev.get("shots", {}))
                merged.update(summary["shots"])
                summary["shots"] = merged
            except Exception:
                pass
        with open(sum_path, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2)

    # Assemble BOTH clean 6-up contact sheets whenever the constituent shots exist!
    sheet_a = os.path.join(OUT_DIR, "mk_v2_sheet_a_overview_and_streets.jpg")
    sheet_b = os.path.join(OUT_DIR, "mk_v2_sheet_b_bays_junk_and_skyline.jpg")
    tiles_a = [(os.path.join(OUT_DIR, s["filename"]), s["title"]) for s in all_specs[:6]]
    tiles_b = [(os.path.join(OUT_DIR, s["filename"]), s["title"]) for s in all_specs[6:12]]
    if all(os.path.isfile(p) for p, _ in tiles_a):
        sz_a = compose_six_up_sheet(sheet_a, "MOS KARRAN V2 (KHARIS) — SHEET A: 4x MEDINA-GRID AERIALS, 3 STREET WIDTHS & BAY 94 SPIRE", tiles_a)
        print(f"[preview_mos_karran V2] Composed {os.path.basename(sheet_a)} ({sz_a // 1024} KB)", flush=True)
    if all(os.path.isfile(p) for p, _ in tiles_b):
        sz_b = compose_six_up_sheet(sheet_b, "MOS KARRAN V2 (KHARIS) — SHEET B: TWIN FREIGHT BAYS, JUNKYARD, WINDCATCHER KEEP, BAY 77 & DUSK", tiles_b)
        print(f"[preview_mos_karran V2] Composed {os.path.basename(sheet_b)} ({sz_b // 1024} KB)", flush=True)

    print("[preview_mos_karran V2] Complete!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
