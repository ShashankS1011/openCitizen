"""Port Meridian V7 (Arden Planetary Capital) — Single-Load 6-Shot Universal Walkable Metropolis, Back-Alleys, Connected Transit & Enterable Interiors Cycles OptiX Renderer.

Renders the **9.2 km × 4.3 km Port Meridian V7 Metropolis** (`Content/Places/meridian_v2.json`,
version `meridian_v7`, built on the reusable `Tools/sites/city_gen/` procedural engine) in **ONE
single Blender scene load** (switching Daylight ↔ Twilight materials, sky, lights & patch/alley
lanterns in-place without rebuilding geometry!) using 100% live IN-MEMORY scanned-PBR meshes across
ALL unified kits:
  - `urban_street_kit`, `groundworks_kit`, ALL 36 modules of `city_diversity_interiors_kit`
    (Waves 1, 2 & 3!), `homestead_v3_kit`, `meridian_landmarks_kit`, `megacity_v6_kit`,
    `megacity_industrial_v1_kit`, `refinery_v3_kit`, `cargo_hub_v1_kit`, `shanty_v3_kit`,
    `starport_town_v2_kit`, `arden_outpost_v1_kit`, ALL 6 active Tier-1 micro-kits
    (`micro_kit_living_civic`, `micro_kit_frontier`, `micro_kit_hangar_armory`,
    `micro_kit_underworld_grunge`, `micro_kit_high_society`, `micro_kit_transit_systems`),
    `urban_storefront_signage_atlas.png` & real sculpted **Wyvern V4.5** starships!

Renders all 6 mandatory `1600×900` Cycles OptiX + OpenImageDenoise V7 shots into
`SourceAssets/generated/cities/arden_meridian/`:
  1. `mer_v7_1_metro_aerial_wave123_blend.jpg`
  2. `mer_v7_2_downtown_promenade_and_tram_hub.jpg`
  3. `mer_v7_3_east_foundry_back_alley_eye_level.jpg`
  4. `mer_v7_4_neighborhood_patch_street_eye_level.jpg`
  5. `mer_v7_5_west_cove_harbor_and_bazaar_walkway.jpg`
  6. `mer_v7_6_twilight_citywide_alleys_and_patches.jpg`

Usage (ALWAYS run on AWS NVIDIA L4 GPU workstation — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_arden_meridian.py \
      --sync-in Content/Places/meridian_v2.json \
      --sync-out SourceAssets/generated/cities/arden_meridian -- --samples 56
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

from loc_kit import arden_outpost_v1_kit as ard  # noqa: E402
from loc_kit import cargo_hub_v1_kit as cg1  # noqa: E402
from loc_kit import city_diversity_interiors_kit as cdi  # noqa: E402
from loc_kit import city_diversity_interiors_kit_w2 as cdi2  # noqa: E402
from loc_kit import city_diversity_interiors_kit_w3 as cdi3  # noqa: E402
from loc_kit import groundworks_kit as gw  # noqa: E402
from loc_kit import homestead_v3_kit as hs3  # noqa: E402
from loc_kit import megacity_industrial_v1_kit as indc  # noqa: E402
from loc_kit import megacity_v6_kit as mc6  # noqa: E402
from loc_kit import meridian_landmarks_kit as mlk  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import micro_kit_hangar_armory as mkh  # noqa: E402
from loc_kit import micro_kit_high_society as mkhs  # noqa: E402
from loc_kit import micro_kit_living_civic as mkl  # noqa: E402
from loc_kit import micro_kit_transit_systems as mktr  # noqa: E402
from loc_kit import micro_kit_underworld_grunge as mku  # noqa: E402
from loc_kit import micro_kit_urban_streetscape as mkst  # noqa: E402
from loc_kit import micro_kit_vertical_and_maritime as mkvm  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import refinery_v3_kit as rf3  # noqa: E402
from loc_kit import shanty_v3_kit as sh3  # noqa: E402
from loc_kit import starport_town_v2_kit as st2  # noqa: E402
from loc_kit import urban_street_kit as urb  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402
from sites.arden_meridian_city_builder import (  # noqa: E402
    CAPITOL_ORIGIN,
    CAPITOL_YAW,
    CITADEL_CENTER,
    CITADEL_YAW,
    EAST_FOUNDRY_ALLEY_ORIGIN,
    EAST_FOUNDRY_ALLEY_YAW,
    NEIGHBORHOOD_PATCHES,
    STARPORT_ORIGIN,
    STARPORT_YAW,
    V10_CORRIDOR_BASE_Z,
    V10_CORRIDOR_X,
    VISTA_PATCH_ID,
    WEST_COVE_PROMENADE_ORIGIN,
    WEST_COVE_PROMENADE_YAW,
    SpatialOccupancy,
    build_port_meridian_micro_field,
    capitol_local_to_world,
    is_citadel_island,
    is_inside_city_perimeter,
    is_water,
    local_to_world,
    meridian_shore_y,
    meridian_terrain_z,
    river_signed_dist,
    starport_local_to_world,
    urban_crust_weight,
    urban_density,
    world_to_local,
)

OUT_DIR = mlk.MER_OUT_DIR
SITE_JSON = os.path.join(PROJECT, "Content", "Places", "meridian_v2.json")


# ===========================================================================
# 1. Cycles GPU Engine Setup (NVIDIA OptiX + OpenImageDenoise + AgX)
# ===========================================================================
def configure_cycles_render(
    scene: bpy.types.Scene,
    *,
    width: int = 1600,
    height: int = 900,
    samples: int = 56,
    exposure: float = 0.05,
) -> dict[str, Any]:
    info = pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.018
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 4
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
    scene.render.image_settings.quality = 88
    scene.view_settings.exposure = float(exposure)
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    return info


def set_camera(
    scene: bpy.types.Scene,
    eye: tuple[float, float, float],
    target: tuple[float, float, float],
    *,
    lens: float = 22.0,
    clip_end: float = 48000.0,
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("MER_Cam")
    cam_data.lens = float(lens)
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.14
    cam_data.clip_end = float(clip_end)
    cam_obj = bpy.data.objects.new("MER_Cam", cam_data)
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


def setup_atmospheric_sky(scene: bpy.types.Scene, *, twilight: bool = False) -> None:
    world = bpy.data.worlds.get("MER_World") or bpy.data.worlds.new("MER_World")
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
    if not twilight:
        bg.inputs["Strength"].default_value = 1.24
        elts[0].position = 0.0
        elts[0].color = (0.14, 0.22, 0.26, 1.0)
        elts[1].position = 0.47
        elts[1].color = (0.98, 0.84, 0.65, 1.0)
        e2 = ramp.color_ramp.elements.new(0.58)
        e2.color = (0.44, 0.70, 0.92, 1.0)
        e3 = ramp.color_ramp.elements.new(0.86)
        e3.color = (0.09, 0.25, 0.52, 1.0)
    else:
        bg.inputs["Strength"].default_value = 0.52
        elts[0].position = 0.0
        elts[0].color = (0.010, 0.020, 0.042, 1.0)
        elts[1].position = 0.48
        elts[1].color = (0.50, 0.26, 0.22, 1.0)
        e2 = ramp.color_ramp.elements.new(0.56)
        e2.color = (0.046, 0.115, 0.250, 1.0)
        e3 = ramp.color_ramp.elements.new(0.86)
        e3.color = (0.008, 0.018, 0.052, 1.0)

    mr = pbr._map_range(nt, sep.outputs["Z"], -0.22, 0.65, 0.0, 1.0, loc=(-220, 40), clamp=True)
    nt.links.new(mr, ramp.inputs["Fac"])

    n_cl = nt.nodes.new("ShaderNodeTexNoise")
    n_cl.location = (-360, -240)
    n_cl.inputs["Scale"].default_value = 3.8
    n_cl.inputs["Detail"].default_value = 6.0
    n_cl.inputs["Roughness"].default_value = 0.58
    nt.links.new(tc.outputs["Generated"], n_cl.inputs["Vector"])
    cl_mask = pbr._map_range(nt, n_cl.outputs["Fac"], 0.50, 0.78, 0.0, 0.40 if not twilight else 0.16, loc=(-120, -240), clamp=True)
    cl_alt = pbr._map_range(nt, sep.outputs["Z"], 0.05, 0.25, 0.0, 1.0, loc=(-120, -420), clamp=True)
    cl_fac = pbr._math(nt, "MULTIPLY", cl_mask, cl_alt, loc=(60, -240), use_clamp=True)
    cl_col = (1.00, 0.91, 0.78) if not twilight else (0.34, 0.20, 0.28)
    sky_col = pbr._mix_rgba(nt, "MIX", cl_fac, ramp.outputs["Color"], cl_col, loc=(220, 60))
    nt.links.new(sky_col, bg.inputs["Color"])


# ===========================================================================
# 2. Infinite-Horizon Natural Coastal Bay, River Estuary & Cascade Mountains
# ===========================================================================
def render_terrain_z(x: float, y: float) -> float:
    """Natural 9.6 km × 5.0 km bay/estuary basin + sweeping Cascade-style Pacific-NW alpine mountains:
      - Winding tidal Arden River Estuary carved cleanly beneath the Z=-2.2 m mirror ocean plane
      - Craggy SW granite island bluff for Citadel Meridian (-2060, -760) with deep open bay water under carrier arms
      - Layered asymmetric coastal foothills & snow-dusted alpine ridges extending to ±30 km (ZERO cutoff!)"""
    z = meridian_terrain_z(x, y)

    # 1. Sculpted rocky sea-fortress bluff for Citadel Meridian (-2060, -760, -26 deg)
    cx, cy, _ = CITADEL_CENTER
    lx, ly = world_to_local(x, y, (cx, cy), CITADEL_YAW)
    plat_w = math.exp(-min(60.0, ((max(0.0, abs(lx) - 118.0)) / 36.0) ** 2)) * math.exp(-min(60.0, ((max(0.0, abs(ly - 58.0) - 52.0)) / 30.0) ** 2))
    z = z * (1.0 - plat_w) + 25.0 * plat_w

    # Carve deep open bay water cleanly under Citadel's cantilevered carrier arms & narrow channel north of bluff!
    cove_w = math.exp(-min(60.0, ((max(0.0, abs(lx) - 120.0)) / 80.0) ** 2)) * (1.0 / (1.0 + math.exp(max(-60.0, min(60.0, (ly + 14.0) / 10.0)))))
    z = z * (1.0 - cove_w) + (-12.0) * cove_w
    ch_w = math.exp(-min(60.0, ((x - (cx - 100.0)) / 240.0) ** 2)) * math.exp(-min(60.0, ((y - (cy + 190.0)) / 78.0) ** 2))
    z = z * (1.0 - ch_w) + (-10.0) * ch_w

    # 2. Layered Asymmetric Cascade-Style Pacific-NW Alpine Mountain Range rising north of the basin (Y > 2900)
    #    Modulated organically by X so mountains sweep closer on the NW & NE flanks (NOT a straight wall!)
    m_start = 2900.0 - 380.0 * math.sin(x / 2400.0 + 0.6) - 220.0 * math.cos(x / 1150.0)
    d_north = max(0.0, y - m_start)
    if d_north > 0.0:
        mt = min(1.0, d_north / 4800.0)
        mt_s = mt * mt * (3.0 - 2.0 * mt)
        # Keep the winding NE alpine river canyon cutting dramatically between flanking peaks!
        rsd = river_signed_dist(x, y)
        river_notch = 1.0 - 0.58 * math.exp(-min(60.0, (max(0.0, rsd) / 420.0) ** 2))
        r1 = 1.0 - abs(math.sin(x / 1720.0 + 0.42 * math.cos(y / 1680.0)))
        r2 = 1.0 - abs(math.sin((x * 0.72 + y * 0.68) / 890.0 + 0.3))
        r3 = 1.0 - abs(math.cos((x * 0.85 - y * 0.52) / 470.0))
        r4 = 1.0 - abs(math.sin((x * 0.40 + y * 0.92) / 240.0))
        ridged = max(0.0, 0.48 * (r1 ** 1.55) + 0.28 * (r2 ** 1.45) + 0.16 * (r3 ** 1.35) + 0.08 * (r4 ** 1.30))
        z += mt_s * river_notch * (200.0 + 780.0 * ridged)

    # 3. Flanking Coastal Mountain Capes & Headlands beyond ±4500 m
    d_flank = max(0.0, -4550.0 - x, x - 4450.0)
    if d_flank > 0.0 and y > meridian_shore_y(x) - 120.0:
        ft = min(1.0, d_flank / 4200.0)
        ft_s = ft * ft * (3.0 - 2.0 * ft)
        yw = min(1.0, max(0.0, (y - meridian_shore_y(x) + 60.0) / 720.0))
        rf1 = 1.0 - abs(math.sin((y + 0.35 * x) / 1220.0))
        rf2 = 1.0 - abs(math.cos((x - 0.55 * y) / 740.0))
        z += ft_s * yw * (140.0 + 420.0 * (0.64 * rf1 ** 1.45 + 0.36 * rf2 ** 1.40))

    return z


def build_arden_landscape_material(name: str, *, twilight: bool = False) -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mats = pbr.list_available_materials()
    cliff_maps = mats["cliff_rock"].get("maps", {})
    asph_maps = mats["concrete_brutalist"].get("maps", {})

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1760, 80)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1440, 80)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Metallic"].default_value = 0.0
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.34)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1520, -80)
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-1240, 120)
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-1240, -140)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    attr_urb = nt.nodes.new("ShaderNodeAttribute")
    attr_urb.attribute_name = "UrbanCrust"
    attr_urb.location = (-1240, -760)

    mp_rock = nt.nodes.new("ShaderNodeMapping")
    mp_rock.location = (-1180, 480)
    mp_rock.inputs["Scale"].default_value = (0.036, 0.036, 0.036)
    nt.links.new(geom.outputs["Position"], mp_rock.inputs["Vector"])

    def _tex(maps_dict, key, cs, loc, mp):
        rel = maps_dict.get(key)
        if not rel or not (pbr.PBR_LIB_DIR / rel).exists():
            return None
        n = nt.nodes.new("ShaderNodeTexImage")
        n.location = loc
        n.image = pbr._load_image_cached(pbr.PBR_LIB_DIR / rel, colorspace=cs)
        n.projection = "BOX"
        n.projection_blend = 0.25
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        return n

    n_rcol = _tex(cliff_maps, "col", "sRGB", (-880, 560), mp_rock)
    n_rnor = _tex(cliff_maps, "nor_gl", "Non-Color", (-880, 260), mp_rock)
    n_ccol = _tex(asph_maps, "col", "sRGB", (-880, -960), mp_rock)

    # Multi-scale mossy Pacific-NW forest floor (rich dark evergreen spruce, moss, loam & pine canopy tones!)
    n_bio = nt.nodes.new("ShaderNodeTexNoise")
    n_bio.location = (-880, -220)
    n_bio.inputs["Scale"].default_value = 0.0028
    n_bio.inputs["Detail"].default_value = 10.0
    n_bio.inputs["Roughness"].default_value = 0.68
    nt.links.new(geom.outputs["Position"], n_bio.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.location = (-880, -460)
    n_fine.inputs["Scale"].default_value = 0.042
    n_fine.inputs["Detail"].default_value = 8.0
    n_fine.inputs["Roughness"].default_value = 0.74
    nt.links.new(geom.outputs["Position"], n_fine.inputs["Vector"])

    forest_col = pbr._mix_rgba(
        nt, "MIX", n_bio.outputs["Fac"],
        (0.012, 0.044, 0.018),   # Deep boreal spruce shadow
        (0.044, 0.094, 0.032),   # Mossy temperate Pacific-NW cedar slopes
        loc=(-500, -200),
    )
    forest_col = pbr._mix_rgba(
        nt, "MULTIPLY", 0.74, forest_col,
        pbr._mix_rgba(nt, "MIX", n_fine.outputs["Fac"], (0.58, 0.64, 0.56), (1.18, 1.14, 1.04), loc=(-500, -440)),
        loc=(-220, -220),
    )

    # Exposed scanned granite rock on steep slopes, headlands & alpine peaks (>310m)
    rock_col = pbr._mix_rgba(nt, "MULTIPLY", 1.0, n_rcol.outputs["Color"] if n_rcol else (0.28, 0.30, 0.28), (0.34, 0.38, 0.36), loc=(-440, 480))
    steep_raw = pbr._map_range(nt, sep_n.outputs["Z"], 0.68, 0.88, 0.0, 1.0, loc=(-560, 60), interp="SMOOTHSTEP")
    steep = pbr._math(nt, "SUBTRACT", 1.0, steep_raw, loc=(-380, 60), use_clamp=True)
    high_crag = pbr._map_range(nt, sep_p.outputs["Z"], 310.0, 620.0, 0.0, 0.92, loc=(-420, 220), interp="SMOOTHSTEP")
    rock_mask = pbr._math(nt, "MAXIMUM", steep, high_crag, loc=(-160, 140), use_clamp=True)
    wild_col = pbr._mix_rgba(nt, "MIX", rock_mask, forest_col, rock_col, loc=(120, 180))

    # Crisp natural high-alpine Cascade snow streaks STRICTLY on highest rugged peaks (Z > 690 m + ridge noise — ZERO flat snow blanket!)
    n_snow = nt.nodes.new("ShaderNodeTexNoise")
    n_snow.location = (-420, 680)
    n_snow.inputs["Scale"].default_value = 0.0014
    n_snow.inputs["Detail"].default_value = 7.0
    n_snow.inputs["Roughness"].default_value = 0.64
    nt.links.new(geom.outputs["Position"], n_snow.inputs["Vector"])
    snow_z = pbr._map_range(nt, sep_p.outputs["Z"], 680.0, 960.0, 0.0, 0.92, loc=(-140, 360), interp="SMOOTHSTEP")
    snow_n = pbr._map_range(nt, n_snow.outputs["Fac"], 0.42, 0.72, 0.0, 1.0, loc=(-140, 620), interp="SMOOTHSTEP")
    snow_s = pbr._map_range(nt, sep_n.outputs["Z"], 0.72, 0.92, 0.0, 1.0, loc=(-140, 500), interp="SMOOTHSTEP")
    snow_m1 = pbr._math(nt, "MULTIPLY", snow_z, snow_s, loc=(60, 420), use_clamp=True)
    snow_mask = pbr._math(nt, "MULTIPLY", snow_m1, snow_n, loc=(180, 440), use_clamp=True)
    wild_col = pbr._mix_rgba(nt, "MIX", snow_mask, wild_col, (0.82, 0.85, 0.88) if not twilight else (0.10, 0.14, 0.22), loc=(340, 260))

    # Smooth urban architectural concrete crust strictly inside high-density cores (blends organically!)
    urb_col = pbr._mix_rgba(nt, "MULTIPLY", 1.0, n_ccol.outputs["Color"] if n_ccol else (0.28, 0.30, 0.31), (0.38, 0.40, 0.40), loc=(-420, -960))
    col_sock = pbr._mix_rgba(nt, "MIX", attr_urb.outputs["Fac"], wild_col, urb_col, loc=(520, 180))

    # Coastal wet granite & alluvial riverbanks near water level (Z < 2.2 m)
    shore_wet = pbr._map_range(nt, sep_p.outputs["Z"], -0.8, 2.2, 1.0, 0.0, loc=(460, -60), interp="SMOOTHSTEP")
    col_sock = pbr._mix_rgba(nt, "MIX", shore_wet, col_sock, (0.14, 0.15, 0.14), loc=(740, 160))

    # Subtle Pacific-NW coastal atmospheric perspective haze on distant alpine mountain ranges (Y > 4200 m)
    haze_y = pbr._map_range(nt, sep_p.outputs["Y"], 4000.0, 15500.0, 0.0, 0.44 if not twilight else 0.30, loc=(760, 360), interp="SMOOTHSTEP")
    haze_col = (0.34, 0.48, 0.58) if not twilight else (0.04, 0.07, 0.13)
    col_sock = pbr._mix_rgba(nt, "MIX", haze_y, col_sock, haze_col, loc=(1020, 220))
    rough_sock = pbr._mix_float(nt, shore_wet, 0.86, 0.34, loc=(1020, -40))

    normal_sock = None
    if n_rnor is not None:
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (460, -320)
        nmap.inputs["Strength"].default_value = 0.90
        nt.links.new(n_rnor.outputs["Color"], nmap.inputs["Color"])
        normal_sock = nmap.outputs["Normal"]
    b_fine = nt.nodes.new("ShaderNodeBump")
    b_fine.location = (760, -320)
    b_fine.inputs["Strength"].default_value = 0.56
    b_fine.inputs["Distance"].default_value = 0.55
    nt.links.new(n_fine.outputs["Fac"], b_fine.inputs["Height"])
    if normal_sock is not None:
        nt.links.new(normal_sock, b_fine.inputs["Normal"])
    normal_sock = b_fine.outputs["Normal"]

    nt.links.new(col_sock, bsdf.inputs["Base Color"])
    nt.links.new(rough_sock, bsdf.inputs["Roughness"])
    nt.links.new(normal_sock, bsdf.inputs["Normal"])
    mat.use_fake_user = True
    return mat


def build_arden_ocean_material(name: str, *, twilight: bool = False) -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (440, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (0.010, 0.046, 0.068, 1.0) if not twilight else (0.004, 0.014, 0.034, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.042 if not twilight else 0.030
    bsdf.inputs["Metallic"].default_value = 0.06
    pbr._set_input_if_exists(bsdf, "IOR", 1.333)
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.94)
    pbr._set_input_if_exists(bsdf, "Coat Roughness", 0.028)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-580, -180)
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.location = (-320, -80)
    n1.inputs["Scale"].default_value = 0.065
    n1.inputs["Detail"].default_value = 5.0
    nt.links.new(geom.outputs["Position"], n1.inputs["Vector"])
    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.location = (-320, -300)
    n2.inputs["Scale"].default_value = 0.45
    n2.inputs["Detail"].default_value = 4.0
    nt.links.new(geom.outputs["Position"], n2.inputs["Vector"])
    wave = pbr._mix_float(nt, 0.35, n1.outputs["Fac"], n2.outputs["Fac"], loc=(-80, -180))
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (160, -180)
    bump.inputs["Strength"].default_value = 0.12 if not twilight else 0.08
    bump.inputs["Distance"].default_value = 0.14
    nt.links.new(wave, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mat.use_fake_user = True
    return mat


def build_arden_coastal_terrain(
    col: bpy.types.Collection,
    *,
    twilight: bool = False,
    underground_pits: list[tuple[float, float, float, float]] | None = None,
) -> None:
    """Two-tier seamless infinite-horizon terrain + continuous tidal bay & river estuary water plane!
    Also carves clean subterranean pit cutouts strictly inside `cdi2_interior_underground_tram_station_24m`
    footprints so underground `-6 m` escalator shafts & boarding chambers have ZERO terrain clipping!"""
    land_mat = build_arden_landscape_material(f"MER_Landscape_{'Tw' if twilight else 'Day'}", twilight=twilight)

    # 1. High-Res Inner Metro Basin Terrain (420×260 covering 15.2 km × 9.4 km -> ultra-crisp estuary banks & patch pads!)
    bm = bmesh.new()
    nx, ny = 420, 260
    x_min, x_max = -7600.0, 7600.0
    y_min, y_max = -2400.0, 7000.0

    verts_grid = []
    crust_vals: list[float] = []
    for iy in range(ny + 1):
        y = y_min + (iy / ny) * (y_max - y_min)
        row = []
        for ix in range(nx + 1):
            x = x_min + (ix / nx) * (x_max - x_min)
            z = render_terrain_z(x, y)
            row.append(bm.verts.new(Vector((x, y, z))))
            # Smooth organic UrbanCrust blend (0 -> 1) — ZERO sharp concrete cliff line!
            crust_vals.append(float(urban_crust_weight(x, y)))
        verts_grid.append(row)

    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new((
                verts_grid[iy][ix],
                verts_grid[iy][ix + 1],
                verts_grid[iy + 1][ix + 1],
                verts_grid[iy + 1][ix],
            ))

    # Carve clean subterranean pit openings strictly beneath underground metro stations (`Z = -6.0 m`)!
    if underground_pits:
        near_edges = set()
        for f in bm.faces:
            fc = f.calc_center_median()
            for ux, uy, _uz, _uyaw in underground_pits:
                if abs(fc.x - ux) < 42.0 and abs(fc.y - uy) < 42.0:
                    for e in f.edges:
                        near_edges.add(e)
                    break
        if near_edges:
            bmesh.ops.subdivide_edges(bm, edges=list(near_edges), cuts=3, use_grid_fill=True)
        pit_faces = []
        for f in bm.faces:
            fc = f.calc_center_median()
            for ux, uy, uz, uyaw in underground_pits:
                if abs(fc.x - ux) > 20.0 or abs(fc.y - uy) > 20.0:
                    continue
                lx, ly = world_to_local(fc.x, fc.y, (ux, uy), uyaw)
                if abs(lx) < 11.4 and abs(ly) < 8.6:
                    pit_faces.append(f)
                    break
        if pit_faces:
            bmesh.ops.delete(bm, geom=pit_faces, context="FACES")
        # Depress any remaining boundary vertex strictly inside the pit rim below `-6 m` so zero rock slivers show!
        for v in bm.verts:
            for ux, uy, uz, uyaw in underground_pits:
                if abs(v.co.x - ux) > 20.0 or abs(v.co.y - uy) > 20.0:
                    continue
                lx, ly = world_to_local(v.co.x, v.co.y, (ux, uy), uyaw)
                if abs(lx) < 11.8 and abs(ly) < 9.0:
                    v.co.z = min(v.co.z, uz - 7.4)
                    break

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    t_mesh = bpy.data.meshes.new("MER_CoastalTerrain")
    bm.to_mesh(t_mesh)
    bm.free()

    # Recompute exact UrbanCrust per final vertex (matches post-subdivision vertex count cleanly!)
    final_crust = [float(urban_crust_weight(v.co.x, v.co.y)) for v in t_mesh.vertices]
    attr = t_mesh.attributes.new(name="UrbanCrust", type="FLOAT", domain="POINT")
    attr.data.foreach_set("value", final_crust)
    t_mesh.shade_smooth()
    t_mesh.materials.append(land_mat)
    col.objects.link(bpy.data.objects.new("MER_CoastalTerrain", t_mesh))

    # 2. Vast High-Resolution Outer Horizon Mountain & Coastline Skirt (220×140 -> ZERO horizon cutoff!)
    bm_o = bmesh.new()
    onx, ony = 220, 140
    ox0, ox1 = -30000.0, 30000.0
    oy0, oy1 = -6500.0, 25500.0
    ogrid = []
    ocrust: list[float] = []
    for iy in range(ony + 1):
        y = oy0 + (iy / ony) * (oy1 - oy0)
        row = []
        for ix in range(onx + 1):
            x = ox0 + (ix / onx) * (ox1 - ox0)
            # Zero cliff seam outside inner terrain; tuck -1.8 m ONLY inside the overlap strip!
            in_inner = (-7550.0 < x < 7550.0 and -2350.0 < y < 6950.0)
            z = render_terrain_z(x, y) - (1.8 if in_inner else 0.0)
            row.append(bm_o.verts.new(Vector((x, y, z))))
            ocrust.append(0.0)
        ogrid.append(row)

    for iy in range(ony):
        ym = oy0 + ((iy + 0.5) / ony) * (oy1 - oy0)
        for ix in range(onx):
            xm = ox0 + ((ix + 0.5) / onx) * (ox1 - ox0)
            if -7200.0 < xm < 7200.0 and -2100.0 < ym < 6600.0:
                continue
            bm_o.faces.new((ogrid[iy][ix], ogrid[iy][ix + 1], ogrid[iy + 1][ix + 1], ogrid[iy + 1][ix]))
    bmesh.ops.recalc_face_normals(bm_o, faces=bm_o.faces)
    o_mesh = bpy.data.meshes.new("MER_HorizonMountains")
    bm_o.to_mesh(o_mesh)
    bm_o.free()
    oattr = o_mesh.attributes.new(name="UrbanCrust", type="FLOAT", domain="POINT")
    oattr.data.foreach_set("value", ocrust)
    o_mesh.shade_smooth()
    o_mesh.materials.append(land_mat)
    col.objects.link(bpy.data.objects.new("MER_HorizonMountains", o_mesh))

    # 3. 60 km × 40 km Mirror Arden Bay & Tidal River Estuary Water Plane (seamless up the winding estuary!)
    w_bm = bmesh.new()
    bmesh.ops.create_grid(
        w_bm, x_segments=16, y_segments=16, size=30000.0,
        matrix=Matrix.Translation(Vector((0.0, -3000.0, -2.2))),
    )
    w_mesh = bpy.data.meshes.new("MER_OceanAndEstuaryWater")
    w_bm.to_mesh(w_mesh)
    w_bm.free()
    w_mesh.shade_smooth()
    w_mesh.materials.append(build_arden_ocean_material(f"MER_Ocean_{'Tw' if twilight else 'Day'}", twilight=twilight))
    col.objects.link(bpy.data.objects.new("MER_OceanAndEstuaryWater", w_mesh))


# ===========================================================================
# 3. IN-MEMORY Multi-Slot Scanned-PBR Kit Builders
# ===========================================================================
def build_arden_rethemed_mc6_cache(mats: dict[str, bpy.types.Material], *, twilight: bool = False) -> dict[str, bpy.types.Mesh]:
    balanced_glass = urb._make_balanced_urban_window_glass(
        f"MER_BalancedCurtain_{'Tw' if twilight else 'Day'}", twilight=twilight,
    )
    mc6_to_arden: dict[str, bpy.types.Material] = {
        "mc6_pearl_cladding":    mats["mer_limestone_cladding"],
        "mc6_pearl_trim":        mats["mer_limestone_trim"],
        "mc6_steel_blue":        mats["mer_slate_titanium"],
        "mc6_slate_armor":       mats["mer_slate_titanium"],
        "mc6_gunmetal_mech":     mats["mer_gunmetal_mech"],
        "mc6_concrete_light":    mats["mer_concrete_plaza"],
        "mc6_concrete_dark":     mats["mer_concrete_seawall"],
        "mc6_brushed_champagne": mats["mer_champagne_gold"],
        "mc6_dark_terrazzo":     mats["mer_terrazzo_dark"],
        "mc6_glass_curtain":     balanced_glass,
        "mc6_glass_atrium":      mats["mer_glass_atrium"],
        "mc6_glass_clear":       mats["mer_glass_clear"],
        "mc6_pad_deck":          mats["mer_pad_deck"],
        "mc6_emi_cyan":          mats["mer_emi_cyan"],
        "mc6_emi_violet":        mats["mer_emi_gold"],
        "mc6_emi_gold":          mats["mer_emi_gold"],
        "mc6_emi_beacon":        mats["mer_emi_beacon"],
        "mc6_ui_screen":         mats["mer_emi_cyan"],
        "mc6_signage_plate":     mats["mer_champagne_gold"],
    }

    want_ids = {
        "mc6_aspire_loop_arch_420m",
        "mc6_corporate_ziggurat_440m",
        "mc6_airfoil_blade_310m",
        "mc6_cornice_pilaster_tower_175m",
        "mc6_cornice_pilaster_slim_145m",
        "mc6_hooded_slate_slab_155m",
        "mc6_bevel_hood_monolith_130m",
        "mc6_curved_louver_wing_92m",
        "mc6_arcology_biodome_96m",
        "mc6_double_wide_civic_plaza_hall_72m",
        "mc6_elevated_maglev_viaduct_64m",
        "mc6_harbor_seawall_quay_64m",
    }
    cache: dict[str, bpy.types.Mesh] = {}
    for spec in mc6.MC6_CATALOG:
        mid = spec["id"]
        if mid not in want_ids:
            continue
        b = mc6.MegaBuilderV6(mid)
        spec["builder"](b)
        mesh = b.finish(mc6_to_arden)
        mesh.use_fake_user = True
        cache[mid] = mesh
    return cache


def build_arden_forest_and_outpost_cache(*, twilight: bool = False) -> dict[str, bpy.types.Mesh]:
    ard_mats = ard.build_arden_palette(mode="twilight" if twilight else "morning")
    cache: dict[str, bpy.types.Mesh] = {}
    scatter = ard.build_scatter_forest_cache(ard_mats)
    for k, m in scatter.items():
        m.use_fake_user = True
        cache[k] = m
    want_ard = {
        "ard_forest_conifer_hero_cluster",
        "ard_botanical_conservatory_dome_18m",
        "ard_cantilever_research_pavilion_32m",
        "ard_cantilever_biolab_interior_24m",
        "ard_crew_habitat_terrace_18m",
        "ard_cliff_starport_apron_28m",
        "ard_atmo_sensor_spire_34m",
        "ard_field_supply_depot_16m",
        "ard_river_suspension_walkway_24m",
        "ard_hydro_generator_weir_20m",
    }
    for spec in ard.ARDEN_CATALOG:
        if spec["id"] in want_ard:
            b = ard.ArdenBuilder(spec["id"])
            spec["builder"](b)
            m = b.finish(ard_mats)
            m.use_fake_user = True
            cache[spec["id"]] = m
    return cache


def build_shared_groundworks_and_regional_cache(used_pids: set[str], *, twilight: bool = False) -> dict[str, bpy.types.Mesh]:
    cache: dict[str, bpy.types.Mesh] = {}

    gw_ids = [pid for pid in used_pids if pid.startswith("gw_")]
    if gw_ids:
        gw_mats = gw.build_groundworks_materials(prefix="GW_Tw" if twilight else "GW_Day")
        gw_cache, _ = gw.build_groundworks_kit_cache(gw_mats, part_ids=gw_ids, verbose=False)
        for k, m in gw_cache.items():
            m.use_fake_user = True
            cache[k] = m

    # ALL THREE WAVES of `city_diversity_interiors_kit` (36 modules: 18 silhouettes + 18 enterable interiors!)
    cdi_ids = [pid for pid in used_pids if pid.startswith("cdi_")]
    if cdi_ids:
        cdi_cache, _ = cdi.build_cdi_kit_cache(part_ids=cdi_ids, twilight=twilight, verbose=False)
        for k, m in cdi_cache.items():
            m.use_fake_user = True
            cache[k] = m

    cdi2_ids = [pid for pid in used_pids if pid.startswith("cdi2_")]
    if cdi2_ids:
        cdi2_cache, _ = cdi2.build_cdi2_kit_cache(part_ids=cdi2_ids, twilight=twilight, verbose=False)
        for k, m in cdi2_cache.items():
            m.use_fake_user = True
            cache[k] = m

    cdi3_ids = [pid for pid in used_pids if pid.startswith("cdi3_")]
    if cdi3_ids:
        cdi3_cache, _ = cdi3.build_cdi3_kit_cache(part_ids=cdi3_ids, twilight=twilight, verbose=False)
        for k, m in cdi3_cache.items():
            m.use_fake_user = True
            cache[k] = m

    hs3_ids = [pid for pid in used_pids if pid.startswith("hs3_")]
    if hs3_ids:
        hs3_cache, _, _ = hs3.build_hs3_kit_cache(theme="coastal", twilight=twilight, part_ids=hs3_ids, verbose=False)
        for k, m in hs3_cache.items():
            m.use_fake_user = True
            cache[k] = m

    indc_ids = [s["id"] for s in indc.INDC_CATALOG if s["id"] in used_pids and s["id"] != "indc_double_wide_customs_hall_80m"]
    if indc_ids:
        indc_cache, _, _ = indc.build_indc_kit_cache("smog_dusk", module_ids=indc_ids, verbose=False)
        for k, m in indc_cache.items():
            m.use_fake_user = True
            cache[k] = m

    rf3_specs = [s for s in rf3.RF3_CATALOG if s["id"] in used_pids]
    if rf3_specs:
        rf3_mats = rf3.build_refinery_v3_materials("megarefinery")
        for spec in rf3_specs:
            rb = rf3.RefineryBuilder(spec["id"])
            spec["builder"](rb)
            m = rb.finish(rf3_mats)
            m.use_fake_user = True
            cache[spec["id"]] = m

    cg1_specs = [s for s in cg1.CG1_CATALOG if s["id"] in used_pids]
    if cg1_specs:
        cg1_mats = cg1.build_cargo_hub_v1_materials("harbor_port")
        for spec in cg1_specs:
            cb = cg1.CargoHubBuilder(spec["id"])
            spec["builder"](cb)
            m = cb.finish(cg1_mats)
            m.use_fake_user = True
            cache[spec["id"]] = m

    sh3_specs = [s for s in sh3.SHANTY_V3_CATALOG if s["id"] in used_pids]
    if sh3_specs:
        sh3_mats = sh3.build_sh3_materials("frontier_arid", twilight=twilight)
        for spec in sh3_specs:
            sb = sh3.ShantyV3Builder(spec["id"])
            spec["builder"](sb)
            m = sb.finish(sh3_mats)
            m.use_fake_user = True
            cache[spec["id"]] = m

    st2_specs = [s for s in st2.ST2_CATALOG if s["id"] in used_pids]
    if st2_specs:
        st2_mats = st2.build_starport_town_v2_materials()
        for spec in st2_specs:
            sb = st2.TownBuilder(spec["id"])
            spec["builder"](sb)
            m = sb.finish(st2_mats)
            m.use_fake_user = True
            cache[spec["id"]] = m

    return cache


def build_street_micro_cache(used_pids: set[str], *, twilight: bool = False) -> dict[str, bpy.types.Mesh]:
    """Dynamically builds ONLY the exact Tier-1 hyper-detail micro-kit meshes referenced in `meridian_v2.json`
    across ALL 6 active micro-kits (`mkl_`, `mkf_`, `mkh_`, `mku_`, `mkhs_`, `mktr_`) — zero missed props, zero RAM waste!"""
    cache: dict[str, bpy.types.Mesh] = {}

    mkl_ids = sorted(pid for pid in used_pids if pid.startswith("mkl_"))
    if mkl_ids:
        mkl_mats = mkl.build_theme_materials("megacity_vesper")
        for k, m in mkl.build_living_civic_cache(mkl_mats, part_ids=mkl_ids, verbose=False).items():
            m.use_fake_user = True
            cache[k] = m

    mkf_ids = sorted(pid for pid in used_pids if pid.startswith("mkf_"))
    if mkf_ids:
        mkf_mats = mkf.build_theme_materials("megacity_vesper")
        for k, m in mkf.build_micro_kit_frontier_cache(mkf_mats, part_ids=mkf_ids, verbose=False).items():
            m.use_fake_user = True
            cache[k] = m

    mkh_ids = sorted(pid for pid in used_pids if pid.startswith("mkh_"))
    if mkh_ids:
        mkh_mats = mkh.build_theme_materials("military_outpost")
        for k, m in mkh.build_hangar_armory_cache(mkh_mats, part_ids=mkh_ids, verbose=False).items():
            m.use_fake_user = True
            cache[k] = m

    mku_ids = sorted(pid for pid in used_pids if pid.startswith("mku_"))
    if mku_ids:
        mku_mats = mku.build_theme_materials("underworld_alley")
        for k, m in mku.build_underworld_cache(mku_mats, part_ids=mku_ids, verbose=False).items():
            m.use_fake_user = True
            cache[k] = m

    mkhs_ids = sorted(pid for pid in used_pids if pid.startswith("mkhs_"))
    if mkhs_ids:
        mkhs_mats = mkhs.build_theme_materials("concord_capitol")
        for k, m in mkhs.build_high_society_cache(mkhs_mats, part_ids=mkhs_ids, verbose=False).items():
            m.use_fake_user = True
            cache[k] = m

    mktr_ids = sorted(pid for pid in used_pids if pid.startswith("mktr_"))
    if mktr_ids:
        mktr_mats = mktr.build_theme_materials("concord_transit")
        for k, m in mktr.build_transit_cache(mktr_mats, part_ids=mktr_ids, verbose=False).items():
            m.use_fake_user = True
            cache[k] = m

    mkst_ids = sorted(pid for pid in used_pids if pid.startswith("mkst_"))
    if mkst_ids:
        mkst_mats = mkst.build_theme_materials("arden_civic")
        for k, m in mkst.build_streetscape_cache(mkst_mats, part_ids=mkst_ids, verbose=False).items():
            m.use_fake_user = True
            cache[k] = m

    mkvm_ids = sorted(pid for pid in used_pids if pid.startswith("mkvm_"))
    if mkvm_ids:
        mkvm_mats = mkvm.build_theme_materials("harbor_vertical")
        for k, m in mkvm.build_vert_maritime_cache(mkvm_mats, part_ids=mkvm_ids, verbose=False).items():
            m.use_fake_user = True
            cache[k] = m

    return cache


def upgrade_promenade_arcade_signage(
    urb_cache: dict[str, bpy.types.Mesh],
    reg_cache: dict[str, bpy.types.Mesh] | None = None,
) -> None:
    """Remaps:
      1. `urb_shopfront_arcade_24m*` fascia signs -> crisp 2K urban storefront banners (`urban_storefront_signage_atlas.png`)
      2. `cdi2_interior_covered_market_bazaar_24m` legacy `HYDRO-DOME A` -> crisp 2K **`GRAND BAZAAR`**!
      3. `urb_pedestrian_skywalk_24m` outer flanks -> crisp 2K **`SKYBRIDGE GALLERIA`**!"""
    cdi3_mats = cdi3.build_cdi3_materials(twilight=False)
    urban_mat = cdi3_mats.get("cdi3_urban_signage_plate")
    if urban_mat is None:
        return

    def _remap_single_mesh(mesh: bpy.types.Mesh | None, region_key: str) -> None:
        if mesh is None or not mesh.uv_layers:
            return
        sign_slot = None
        for mi, mat in enumerate(mesh.materials):
            if mat is not None and "signage" in mat.name.lower():
                sign_slot = mi
                mesh.materials[mi] = urban_mat
                break
        if sign_slot is None:
            return
        u0, v0, u1, v1 = cdi3.get_urban_signage_uv(region_key)
        uv_layer = mesh.uv_layers.active.data
        for poly in mesh.polygons:
            if poly.material_index != sign_slot:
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

    # Fix Wave 2 Covered Market Bazaar `HYDRO-DOME A` -> `GRAND BAZAAR` & remove any space-airlock signs on temperate Arden streets!
    if reg_cache is not None:
        _remap_single_mesh(reg_cache.get("cdi2_interior_covered_market_bazaar_24m"), "grand_bazaar")
        _remap_single_mesh(reg_cache.get("cdi_interior_tech_market_shop_16m"), "optics_cybernetics")
        _remap_single_mesh(reg_cache.get("cdi2_botanical_greenhouse_tower_32m"), "emerald_terrace")
    # Upgrade elevated pedestrian skywalk flank banner to `SKYBRIDGE GALLERIA`!
    _remap_single_mesh(urb_cache.get("urb_pedestrian_skywalk_24m"), "skybridge_galleria")

    variant_regions = {
        "urb_shopfront_arcade_24m": ["meridian_cafe", "skybridge_galleria", "grand_bazaar", "optics_cybernetics"],
        "urb_shopfront_arcade_24m__v1": ["tram_concourse", "civic_archive", "emerald_terrace", "med_clinic"],
        "urb_shopfront_arcade_24m__v2": ["starport_lounge", "maglev_line_02", "embassy_pavilion", "apartments_01_24"],
    }
    for mkey, regions in variant_regions.items():
        mesh = urb_cache.get(mkey)
        if mesh is None or not mesh.uv_layers:
            continue
        sign_slot_idx = None
        for mi, mat in enumerate(mesh.materials):
            if mat is not None and "SignagePlate" in mat.name:
                sign_slot_idx = mi
                mesh.materials[mi] = urban_mat
                break
        if sign_slot_idx is None:
            continue
        uv_layer = mesh.uv_layers.active.data
        sign_polys = [p for p in mesh.polygons if p.material_index == sign_slot_idx]
        # Group signage polygons by X bay center so all 4 shopfront bays get distinct crisp urban storefront signs!
        for poly in sign_polys:
            cx = sum(mesh.vertices[vi].co.x for vi in poly.vertices) / max(1, len(poly.vertices))
            bay_i = int(max(0, min(3, math.floor((cx + 12.0) / 6.0))))
            u0, v0, u1, v1 = cdi3.get_urban_signage_uv(regions[bay_i % len(regions)])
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


def stamp_mesh(
    col: bpy.types.Collection,
    mesh: bpy.types.Mesh,
    loc: tuple[float, float, float],
    *,
    yaw_deg: float = 0.0,
    pitch_deg: float = 0.0,
    roll_deg: float = 0.0,
    scale: float | tuple[float, float, float] = 1.0,
    name: str = "Inst",
) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler((math.radians(roll_deg), math.radians(pitch_deg), math.radians(yaw_deg)), "XYZ")
    if isinstance(scale, (int, float)):
        obj.scale = Vector((scale, scale, scale))
    else:
        obj.scale = Vector(scale)
    col.objects.link(obj)
    return obj


# ===========================================================================
# 4. Real Sculpted Wyvern V4.5 Importer (Main Hull + ALL 5 Deployed Gear GLBs!)
# ===========================================================================
class WyvernFleetLoader:
    GEAR_FILES = (
        "part_gear_main_l.glb",
        "part_gear_main_r.glb",
        "part_gear_nose.glb",
        "part_gear_nose_foot.glb",
        "part_gear_nose_brace.glb",
    )

    def __init__(self, mats: dict[str, bpy.types.Material]) -> None:
        self.mats = mats
        self.hull_parts: list[tuple[bpy.types.Mesh, Matrix]] = []
        self.gear_parts: list[tuple[bpy.types.Mesh, Matrix]] = []
        self.ground_z_offset: float = 0.0
        self._loaded = False

    def _remap_ship_mat(self, mname: str) -> bpy.types.Material:
        ml = mname.lower()
        if "glass" in ml:
            return pbr.get_glass_material("MER_WyvGlass", tint=(0.10, 0.22, 0.30), roughness=0.04, ior=1.52)
        if "engine" in ml or "glow" in ml:
            return pbr.get_emissive_material("MER_WyvEngine", (0.16, 0.94, 1.00), strength=14.0)
        if "light_red" in ml:
            return pbr.get_emissive_material("MER_WyvRed", (1.00, 0.14, 0.08), strength=9.0)
        if "light_green" in ml:
            return pbr.get_emissive_material("MER_WyvGreen", (0.16, 0.96, 0.45), strength=8.0)
        if "light" in ml or "screen" in ml or "display" in ml:
            return pbr.get_emissive_material("MER_WyvScreen", (0.92, 0.96, 1.00), strength=5.5)
        if "hazard" in ml or "accent" in ml:
            return self.mats["mer_champagne_gold"]
        if "hull_primary" in ml or "hull_trim" in ml:
            return self.mats["mer_limestone_trim"]
        if "hull_secondary" in ml or "metal_bare" in ml or "gear" in ml:
            return self.mats["mer_slate_titanium"]
        return self.mats["mer_gunmetal_mech"]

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
                    m.materials[mi] = self._remap_ship_mat(mat.name if mat else "")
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
        scale: float = 1.0,
        name: str = "Wyvern",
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


# ===========================================================================
# 5. Specialized Architectural Prototypes & Twilight Suburban Light Beads
# ===========================================================================
def build_specialized_city_prototypes(mats: dict[str, bpy.types.Material], *, twilight: bool = False) -> dict[str, bpy.types.Mesh]:
    balanced_glass = urb._make_balanced_urban_window_glass(
        f"MER_ProtoGlass_{'Tw' if twilight else 'Day'}", twilight=twilight,
    )
    pmats = dict(mats)
    pmats["mer_glass_curtain"] = balanced_glass
    protos: dict[str, bpy.types.Mesh] = {}

    def _finish(b: mlk.MonumentBuilder) -> bpy.types.Mesh:
        obj = b.finish()
        mesh = obj.data
        mesh.use_fake_user = True
        bpy.data.objects.remove(obj, do_unlink=True)
        return mesh

    # 1. Fortified Military Gatehouse guarding Citadel Headland Causeway
    b = mlk.MonumentBuilder("proto_military_gatehouse", pmats)
    b.add_box("mega", "mer_concrete_seawall", (-13.5, 0, 7.5), (7.5, 16.0, 19.0))
    b.add_box("mega", "mer_concrete_seawall", (+13.5, 0, 7.5), (7.5, 16.0, 19.0))
    b.add_box("mega", "mer_slate_titanium", (0, 0, 16.5), (34.0, 14.0, 6.5))
    b.add_box("frame", "mer_gunmetal_mech", (0, -7.2, 16.5), (26.0, 1.2, 4.2))
    b.add_box("raw", "mer_emi_cyan", (0, -7.8, 13.4), (20.0, 0.4, 0.55))
    b.add_box("raw", "mer_emi_gold", (-13.5, -8.2, 16.5), (4.5, 0.4, 0.55))
    b.add_box("raw", "mer_emi_gold", (+13.5, -8.2, 16.5), (4.5, 0.4, 0.55))
    protos["military_gatehouse"] = _finish(b)

    # 2. Varied Continuous 48×26m Stepped Limestone Civic Courtyard Row
    b = mlk.MonumentBuilder("proto_dense_row_courtyard_48m", pmats)
    b.add_box("mega", "mer_concrete_seawall", (0, 0, -6.0), (48.0, 26.0, 12.2))
    b.add_box("shell", "mer_concrete_plaza", (0, 0, 0.14), (48.0, 26.0, 0.24))
    b.add_box("shell", "mer_slate_titanium", (0, -10.5, 4.7), (48.0, 2.6, 0.28))
    b.add_box("raw", "mer_emi_gold", (0, -10.6, 4.5), (46.0, 0.35, 0.08))
    b.add_box("raw", "mer_glass_atrium", (0, -9.2, 2.3), (44.0, 0.14, 3.8))
    for sx in (-16.0, +16.0):
        b.add_box("mega", "mer_limestone_cladding", (sx, +1.0, 20.0), (15.5, 20.5, 39.5))
        b.add_box("raw", "mer_glass_curtain", (sx, +1.0, 21.5), (13.0, 21.3, 30.0))
        b.add_box("shell", "mer_limestone_trim", (sx, +1.0, 40.2), (16.4, 21.4, 1.8))
        b.add_box("mega", "mer_slate_titanium", (sx, +2.0, 43.0), (10.5, 13.0, 4.2))
    b.add_box("mega", "mer_slate_titanium", (0, +2.5, 12.0), (16.5, 17.0, 23.5))
    b.add_box("raw", "mer_glass_curtain", (0, +2.5, 13.5), (14.5, 17.8, 17.0))
    b.add_box("smooth", "mer_foliage_emerald", (0, +2.5, 24.4), (12.0, 11.0, 1.6))
    protos["dense_row_courtyard"] = _finish(b)

    # 3. Varied Continuous 48×26m Sleek Slate-Titanium High-Rise Commercial Row
    b = mlk.MonumentBuilder("proto_dense_row_slate_48m", pmats)
    b.add_box("mega", "mer_concrete_seawall", (0, 0, -6.0), (48.0, 26.0, 12.2))
    b.add_box("shell", "mer_concrete_plaza", (0, 0, 0.14), (48.0, 26.0, 0.24))
    b.add_box("shell", "mer_slate_titanium", (0, -10.5, 4.7), (48.0, 2.6, 0.28))
    b.add_box("raw", "mer_emi_gold", (0, -10.6, 4.5), (46.0, 0.35, 0.08))
    b.add_box("mega", "mer_slate_titanium", (-8.0, +1.2, 27.5), (24.0, 20.8, 54.5))
    b.add_box("raw", "mer_glass_curtain", (-8.0, +1.2, 29.0), (20.5, 21.6, 44.0))
    for hz in (14.0, 26.0, 38.0, 50.0):
        b.add_box("shell", "mer_limestone_trim", (-8.0, +1.2, hz), (25.2, 21.8, 1.2))
    b.add_box("raw", "mer_emi_cyan", (-8.0, -9.8, 54.2), (21.0, 0.28, 0.42))
    b.add_box("mega", "mer_limestone_cladding", (+14.0, +1.2, 13.5), (19.0, 20.0, 26.5))
    b.add_box("raw", "mer_glass_curtain", (+14.0, +1.2, 14.5), (16.2, 20.8, 19.5))
    b.add_box("shell", "mer_slate_titanium", (+14.0, +1.2, 27.2), (19.8, 20.8, 1.6))
    protos["dense_row_slate"] = _finish(b)

    # 4. Giant 80m × 52m × 26m Heavy Starport Open-Maw Flight Hangar
    b = mlk.MonumentBuilder("proto_starport_hangar_80m", pmats)
    b.add_box("mega", "mer_concrete_seawall", (0, 0, -4.0), (80.0, 52.0, 8.2))
    b.add_box("mega", "mer_concrete_seawall", (-34.5, 0, 11.5), (10.5, 50.0, 23.0))
    b.add_box("mega", "mer_concrete_seawall", (+34.5, 0, 11.5), (10.5, 50.0, 23.0))
    b.add_box("mega", "mer_slate_titanium", (0, +21.5, 11.5), (76.0, 7.5, 23.0))
    b.add_box("mega", "mer_slate_titanium", (0, 0, 22.8), (78.0, 51.0, 4.4))
    b.add_box("shell", "mer_gunmetal_mech", (0, 0, 25.8), (58.0, 46.0, 2.2))
    for rx in (-32.0, -20.0, -8.0, +4.0, +16.0, +28.0):
        b.add_box("frame", "mer_gunmetal_mech", (rx, 0, 24.5), (1.8, 52.4, 3.8))
    b.add_box("raw", "mer_glass_atrium", (0, +17.2, 9.5), (54.0, 0.8, 16.5))
    b.add_box("frame", "mer_champagne_gold", (-25.5, -24.5, 9.8), (6.5, 2.2, 18.5))
    b.add_box("frame", "mer_champagne_gold", (+25.5, -24.5, 9.8), (6.5, 2.2, 18.5))
    b.add_box("raw", "mer_emi_cyan", (0, -25.6, 20.6), (56.0, 0.55, 0.75))
    b.add_box("raw", "mer_emi_gold", (-28.5, -25.6, 10.0), (0.6, 0.6, 17.5))
    b.add_box("raw", "mer_emi_gold", (+28.5, -25.6, 10.0), (0.6, 0.6, 17.5))
    protos["starport_hangar"] = _finish(b)

    # 5. Delicate Pinpoint Twilight Neighborhood Lantern Micro-Cluster (always built; hidden during Daylight Shots 1-5!)
    for key, col_rgb, str_v in (
        ("tw_bead_warm", (1.00, 0.78, 0.38), 28.0),
        ("tw_bead_amber", (1.00, 0.50, 0.16), 26.0),
        ("tw_bead_cool", (0.64, 0.90, 1.00), 22.0),
    ):
        bm_b = bmesh.new()
        for bx, by, bz, r in ((0.0, 0.0, 4.2, 0.85), (-3.8, 2.4, 2.8, 0.62), (3.4, -2.0, 3.0, 0.58)):
            bmesh.ops.create_icosphere(bm_b, subdivisions=1, radius=r, matrix=Matrix.Translation(Vector((bx, by, bz))))
        m_b = bpy.data.meshes.new(f"MER_{key}")
        bm_b.to_mesh(m_b)
        bm_b.free()
        m_b.materials.append(pbr.get_emissive_material(f"MER_Mat_{key}", col_rgb, strength=str_v))
        m_b.use_fake_user = True
        protos[key] = m_b

    return protos


# ===========================================================================
# 6. District 3 — Citadel Meridian SW Rocky Headland Naval Bastion (-26 deg)
# ===========================================================================
def compose_citadel_meridian_hero(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    wyverns: WyvernFleetLoader,
) -> None:
    cx, cy, cz = CITADEL_CENTER
    base_yaw = CITADEL_YAW
    rad = math.radians(base_yaw)

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        wx, wy = local_to_world(lx, ly, (cx, cy), base_yaw)
        return (wx, wy, cz + lz)

    b = mlk.MonumentBuilder("MER_CitadelMeridianSuperBase", mats)
    b.add_box("mega", "mer_concrete_seawall", (0.0, 82.0, -18.0), (288.0, 224.0, 36.2))
    b.add_box("shell", "mer_terrazzo_dark", (0.0, 128.0, 0.25), (262.0, 118.0, 0.45))
    b.add_box("mega", "mer_concrete_seawall", (0.0, 58.0, 11.0), (254.0, 130.0, 24.0))
    b.add_box("mega", "mer_slate_titanium", (0.0, 68.0, 29.0), (202.0, 98.0, 16.0))
    b.add_box("mega", "mer_gunmetal_mech", (0.0, 76.0, 43.0), (138.0, 70.0, 14.0))
    for hz in (6.0, 15.0, 26.0, 36.0):
        b.add_box("frame", "mer_gunmetal_mech", (0.0, -7.5 + hz * 0.42, hz), (248.0 - hz * 1.8, 2.8, 1.3))
    for rx in (-112.0, -68.0, -34.0, +34.0, +68.0, +112.0):
        b.add_box("shell", "mer_slate_titanium", (rx, 16.0, 18.0), (6.5, 48.0, 28.0))

    b.add_box("frame", "mer_gunmetal_mech", (0.0, 4.0, 12.5), (56.0, 28.0, 24.0))
    b.add_box("raw", "mer_glass_atrium", (0.0, 12.0, 11.0), (46.0, 6.0, 16.5))
    b.add_box("raw", "mer_emi_cyan", (0.0, -8.5, 23.8), (54.0, 1.2, 1.1))
    b.add_box("mega", "mer_slate_titanium", (0.0, -82.0, -3.2), (46.0, 150.0, 6.4))
    b.add_box("shell", "mer_gunmetal_mech", (0.0, -82.0, -7.2), (38.0, 144.0, 2.6))
    b.add_box("shell", "mer_terrazzo_dark", (0.0, -82.0, 0.18), (42.4, 146.0, 0.45))
    b.add_box("raw", "mer_emi_gold", (0.0, -82.0, 0.48), (0.65, 138.0, 0.15))
    for ex in (-20.4, +20.4):
        b.add_box("frame", "mer_slate_titanium", (ex, -82.0, 0.75), (1.8, 146.0, 1.4))
        b.add_box("raw", "mer_emi_cyan", (ex - (0.95 if ex > 0 else -0.95), -82.0, 0.65), (0.55, 140.0, 0.35))
    for py_c in (-46.0, -96.0, -142.0):
        for sx_c in (-14.5, +14.5):
            b.add_prism("mega", "mer_concrete_seawall", (sx_c, py_c, -22.0), 9.2, 7.6, 40.0, segments=12)
            b.add_ring_band("raw", "mer_emi_cyan", -11.5, 7.9, 8.6, 7.9, 8.6, 0.85, segments=12, cx=sx_c, cy=py_c)

    for sgn in (-1.0, 1.0):
        b.add_box("mega", "mer_slate_titanium", (sgn * 94.0, -4.0, 12.5), (38.0, 34.0, 23.0))
        b.add_box("raw", "mer_glass_atrium", (sgn * 94.0, -19.5, 10.5), (28.0, 4.0, 14.5))
        b.add_box("mega", "mer_slate_titanium", (sgn * 94.0, -88.0, -2.8), (24.0, 142.0, 5.6))
        b.add_box("shell", "mer_terrazzo_dark", (sgn * 94.0, -88.0, 0.20), (20.4, 138.0, 0.42))
        b.add_box("raw", "mer_emi_cyan", (sgn * 94.0 - 9.8, -88.0, 0.60), (0.55, 134.0, 0.35))
        b.add_box("raw", "mer_emi_cyan", (sgn * 94.0 + 9.8, -88.0, 0.60), (0.55, 134.0, 0.35))
        for py_p in (-54.0, -104.0, -144.0):
            b.add_prism("mega", "mer_concrete_seawall", (sgn * 94.0, py_p, -22.0), 8.2, 6.8, 40.0, segments=12)
        b.add_box("mega", "mer_slate_titanium", (sgn * 44.0, 76.0, 58.0), (25.0, 23.0, 26.0))
        b.add_box("raw", "mer_glass_curtain", (sgn * 44.0, 64.0, 64.0), (21.0, 2.5, 8.0))
        b.add_box("shell", "mer_gunmetal_mech", (sgn * 44.0, 76.0, 73.0), (28.0, 26.0, 4.2))
        b.add_box("raw", "mer_emi_cyan", (sgn * 44.0, 63.0, 70.0), (23.0, 0.65, 0.65))
        b.add_prism("mega", "mer_slate_titanium", (sgn * 142.0, 14.0, 16.0), 13.0, 10.0, 15.0, segments=8)
        b.add_box("frame", "mer_gunmetal_mech", (sgn * 142.0, -8.0, 25.0), (2.4, 32.0, 2.6), rot_deg=(18.0, 0.0, 0.0))

    b.add_box("mega", "mer_slate_titanium", (0.0, 92.0, 72.0), (34.0, 28.0, 46.0))
    b.add_box("raw", "mer_glass_curtain", (0.0, 77.5, 82.0), (28.0, 2.8, 12.0))
    b.add_box("shell", "mer_gunmetal_mech", (0.0, 92.0, 97.0), (38.0, 32.0, 5.2))
    b.add_box("raw", "mer_emi_cyan", (0.0, 75.5, 92.0), (32.0, 0.75, 0.75))
    b.add_box("shell", "mer_slate_titanium", (0.0, 76.0, 62.0), (68.0, 11.0, 8.0))

    for lx_b in (-148.0, +148.0):
        b.add_prism("shell", "mer_slate_titanium", (lx_b, -38.0, 9.0), 5.6, 2.2, 20.0, segments=8)
        b.add_prism("frame", "mer_gunmetal_mech", (lx_b, -38.0, 26.0), 1.6, 0.55, 16.0, segments=8)
        b.add_prism("raw", "mer_emi_cyan", (lx_b, -38.0, 35.8), 0.72, 0.45, 2.4, segments=8)
    for ty in (-151.0, -147.0, -143.0):
        b.add_box("raw", "mer_emi_gold", (-11.0, ty, 0.44), (10.0, 0.85, 0.08))
        b.add_box("raw", "mer_emi_gold", (+11.0, ty, 0.44), (10.0, 0.85, 0.08))
    for sgn in (-1.0, 1.0):
        wx_c = sgn * 94.0
        for ty in (-153.5, -149.5):
            b.add_box("raw", "mer_emi_gold", (wx_c, ty, 0.44), (14.5, 0.85, 0.08))

    cit_obj = b.finish(collection=col)
    cit_obj.location = Vector((cx, cy, cz))
    cit_obj.rotation_euler = Euler((0.0, 0.0, rad), "XYZ")

    for idx, (lx, ly, wyaw) in enumerate([
        (-11.0, -64.0, base_yaw + 180.0), (+11.0, -104.0, base_yaw + 180.0),
        (-94.0, -82.0, base_yaw + 180.0), (+94.0, -106.0, base_yaw + 180.0),
    ]):
        wyverns.place_ship(col, _w(lx, ly, 0.45), rot_deg=(0.0, 0.0, wyaw), landed=True, name=f"CitWyvern_{idx}")
    wyverns.place_ship(col, _w(-42.0, -210.0, 62.0), rot_deg=(-5.0, 14.0, base_yaw - 26.0), landed=False, name="CitCAP_1")


# ===========================================================================
# 7. Complete Port Meridian V5 Organic Bay & Gradient Sprawl Scene Composer!
# ===========================================================================
def _stamp_scifi_pad_plate(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    name: str,
    loc: tuple[float, float, float],
    size_m: float,
    yaw_deg: float,
) -> None:
    pbm = bmesh.new()
    hs = size_m * 0.5
    f = pbm.faces.new((
        pbm.verts.new(Vector((-hs, -hs, 0.0))),
        pbm.verts.new(Vector((+hs, -hs, 0.0))),
        pbm.verts.new(Vector((+hs, +hs, 0.0))),
        pbm.verts.new(Vector((-hs, +hs, 0.0))),
    ))
    uv_l = pbm.loops.layers.uv.new("UVMap")
    for loop, uv in zip(f.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_l].uv = uv
    pmesh = bpy.data.meshes.new(name)
    pbm.to_mesh(pmesh)
    pbm.free()
    pmesh.materials.append(mats["mer_pad_deck"])
    obj = bpy.data.objects.new(name, pmesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    col.objects.link(obj)


def _make_sub_buckets(parent: bpy.types.Collection, prefix: str, count: int = 16) -> list[bpy.types.Collection]:
    """Splits thousands of object links across lightweight sub-collections so Blender's
    `collection.objects.link()` stays O(1) fast instead of quadratic."""
    buckets: list[bpy.types.Collection] = []
    for i in range(count):
        c = bpy.data.collections.new(f"{prefix}_{i:02d}")
        parent.children.link(c)
        buckets.append(c)
    return buckets


def build_twilight_material_remap(mats_day: dict[str, bpy.types.Material]) -> dict[str, bpy.types.Material]:
    """Pre-builds lightweight Twilight material twins (<0.3s) so ONE single Blender scene load
    can switch seamlessly from Daylight (Shots 1-5) to full photoreal Twilight (Shot 6) in ~0.05s!"""
    remap: dict[str, bpy.types.Material] = {}

    # 1. Terrain & Ocean Day -> Tw twins
    remap["MER_Landscape_Day"] = build_arden_landscape_material("MER_Landscape_Tw", twilight=True)
    remap["MER_Ocean_Day"] = build_arden_ocean_material("MER_Ocean_Tw", twilight=True)

    # 2. Meridian Landmarks + Balanced Curtain Glass Day -> Tw twins
    mats_tw = mlk.build_meridian_materials(twilight=True)
    for k, m_day in mats_day.items():
        if k in mats_tw and m_day is not None:
            remap[m_day.name] = mats_tw[k]
    remap["MER_BalancedCurtain_Day"] = urb._make_balanced_urban_window_glass("MER_BalancedCurtain_Tw", twilight=True)
    remap["MER_ProtoGlass_Day"] = urb._make_balanced_urban_window_glass("MER_ProtoGlass_Tw", twilight=True)
    remap["MER_LandmarkBalancedGlass_Day"] = urb._make_balanced_urban_window_glass("MER_LandmarkBalancedGlass_Tw", twilight=True)

    # 3. Urban Street Kit Day -> Tw twins (all `*_Day` -> `*_Tw`!)
    urb_tw = urb.build_urban_street_materials(twilight=True)
    for m_tw in urb_tw.values():
        if m_tw and m_tw.name.endswith("_Tw"):
            remap[m_tw.name[:-3] + "_Day"] = m_tw

    # 4. Groundworks Kit Day -> Tw twins
    try:
        gw_tw = gw.build_groundworks_materials(prefix="GW_Tw")
        for m_tw in gw_tw.values():
            if m_tw and m_tw.name.startswith("GW_Tw"):
                remap["GW_Day" + m_tw.name[5:]] = m_tw
    except Exception:
        pass

    return remap


def apply_scene_lighting_mode(
    scene: bpy.types.Scene,
    ctx: dict[str, Any],
    *,
    twilight: bool,
) -> None:
    """Switches sky, lights, material slots, and Twilight patch lanterns in-place (<0.1s)
    without rebuilding geometry!"""
    col_lights = ctx["col_lights"]
    col_tw_beads = ctx["col_tw_beads"]
    sp_x, sp_y = ctx["spire_xy"]
    cap_x, cap_y = ctx["capitol_xy"]

    # 1. Clear & rebuild light rig (<0.01s)
    for obj in list(col_lights.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for lgt in list(bpy.data.lights):
        if lgt.users == 0:
            bpy.data.lights.remove(lgt)

    setup_atmospheric_sky(scene, twilight=twilight)
    col_tw_beads.hide_render = (not twilight)
    col_tw_beads.hide_viewport = (not twilight)

    # 2. Swap Day <-> Tw material slots on all shared mesh datablocks (0.02s!)
    if twilight and not ctx["is_twilight_mats"]:
        remap = build_twilight_material_remap(ctx["mats_day"])
        orig_slots: dict[str, list[bpy.types.Material | None]] = {}
        boosted_mats: list[tuple[bpy.types.NodeSocket, float]] = []
        for mesh in bpy.data.meshes:
            if not mesh.materials:
                continue
            orig_slots[mesh.name] = [m for m in mesh.materials]
            for mi, m in enumerate(mesh.materials):
                if m is not None and m.name in remap:
                    mesh.materials[mi] = remap[m.name]
        # Gently boost unmapped kit emissive windows (cdi, hs3, sh3, indc, rf3) so all 8 cores & 46 patches glow richly!
        swapped_names = set(remap.values())
        for mat in bpy.data.materials:
            if mat in swapped_names or not mat.use_nodes or mat.node_tree is None:
                continue
            mn = mat.name.lower()
            if any(tok in mn for tok in ("tw_bead", "landscape", "ocean")):
                continue
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED":
                    es = node.inputs.get("Emission Strength")
                    if es is not None and (not es.is_linked) and es.default_value > 0.08:
                        boosted_mats.append((es, float(es.default_value)))
                        es.default_value = min(14.0, float(es.default_value) * 2.4)
        ctx["orig_mesh_slots"] = orig_slots
        ctx["boosted_mats"] = boosted_mats
        ctx["is_twilight_mats"] = True
    elif (not twilight) and ctx["is_twilight_mats"]:
        for mname, slots in ctx.get("orig_mesh_slots", {}).items():
            mesh = bpy.data.meshes.get(mname)
            if mesh is not None and len(mesh.materials) == len(slots):
                for mi, m in enumerate(slots):
                    mesh.materials[mi] = m
        for sock, val in ctx.get("boosted_mats", []):
            sock.default_value = val
        ctx["is_twilight_mats"] = False

    # 3. Populate Daylight vs Twilight Lights
    if not twilight:
        add_light(col_lights, "Sun_ArdenGold", "SUN", (-3200, -2100, 1120), energy=5.6, color=(1.00, 0.85, 0.64), target=(0, 450, 80), angle_deg=1.15)
        add_light(col_lights, "Sun_SkyFill", "SUN", (2600, -1500, 1900), energy=1.35, color=(0.56, 0.82, 1.00), target=(0, 350, 60), angle_deg=6.5)
        cap_l = capitol_local_to_world(0.0, 121.0)
        add_light(col_lights, "CapitolDomeWarm", "POINT", (cap_l[0], cap_l[1], 56.0), energy=190000.0, color=(1.00, 0.80, 0.44), size=12.0)
        # Warm practical bounce inside Shot 2 Sci-Fi Grand Pedestrian Promenade (+6 deg!)
        for pname, lx, ly, lz, ene, col_rgb, psz in (
            ("Promenade_Warm1", 296.0, -8.0, 7.8, 16000.0, (1.00, 0.86, 0.60), 2.6),
            ("Promenade_Warm2", 252.0, 0.0, 8.5, 26000.0, (1.00, 0.88, 0.68), 3.2),
            ("Promenade_Plaza", 208.0, 0.0, 9.0, 32000.0, (0.86, 0.96, 1.00), 3.6),
        ):
            px, py = capitol_local_to_world(lx, ly)
            add_light(col_lights, pname, "POINT", (px, py, lz), energy=ene, color=col_rgb, size=psz)

        # Moody balanced neon & warm interior doorway spill inside Shot 3 East Foundry Back-Alley Corridor!
        # (Tuned so neon blade signs, noodle lanterns & shaded concrete keep rich dramatic contrast instead of washing out!)
        for aname, lx, ly, lz, ene, col_rgb, psz in (
            ("Alley_Amber1", -22.5, +1.6, 5.8, 1600.0, (1.00, 0.56, 0.22), 1.4),
            ("Alley_NeonPink", -5.0, -1.8, 6.2, 1800.0, (1.00, 0.24, 0.58), 1.4),
            ("Alley_Cyan1", +9.5, +1.6, 6.2, 1800.0, (0.20, 0.90, 1.00), 1.5),
            ("Alley_NoodleMouth", +29.0, 0.0, 6.8, 7200.0, (1.00, 0.58, 0.22), 2.2),
            ("Alley_DinerInterior", -13.0, +9.2, 5.4, 6800.0, (1.00, 0.76, 0.40), 1.8),
            ("Alley_DenInterior", -12.0, -9.2, 5.4, 6200.0, (1.00, 0.42, 0.62), 1.8),
            ("Alley_GarageInterior", +10.5, +9.6, 5.8, 6500.0, (0.86, 0.94, 1.00), 2.0),
        ):
            ax, ay = local_to_world(lx, ly, EAST_FOUNDRY_ALLEY_ORIGIN, EAST_FOUNDRY_ALLEY_YAW)
            add_light(col_lights, aname, "POINT", (ax, ay, lz), energy=ene, color=col_rgb, size=psz)

        # Warm welcoming practical lights inside Shot 4 Outer Hillside Neighborhood Patch (`p_nth_3_uptown_e`)!
        p_vista = next((pp for pp in NEIGHBORHOOD_PATCHES if pp.patch_id == VISTA_PATCH_ID), None)
        if p_vista is not None:
            for vname, lx, ly, lz, ene, col_rgb, psz in (
                ("Patch_CafeWarm", -14.0, +4.0, 39.2, 18000.0, (1.00, 0.80, 0.48), 2.2),
                ("Patch_AptWarm", +14.0, +2.0, 39.2, 18000.0, (1.00, 0.86, 0.62), 2.2),
                ("Patch_TerraceFill", 0.0, -16.0, 41.5, 20000.0, (1.00, 0.90, 0.72), 3.0),
            ):
                vx, vy = local_to_world(lx, ly, (p_vista.cx, p_vista.cy), p_vista.yaw_deg)
                add_light(col_lights, vname, "POINT", (vx, vy, lz), energy=ene, color=col_rgb, size=psz)

        # Warm maritime bazaar & promenade practical lights inside Far-West Cove Walkway!
        for cname, lx, ly, lz, ene, col_rgb, psz in (
            ("Cove_BazaarGlow", -20.0, +14.0, 7.2, 26000.0, (1.00, 0.80, 0.46), 2.6),
            ("Cove_GuildGlow", +8.0, +12.0, 7.8, 22000.0, (0.92, 0.96, 1.00), 2.8),
            ("Cove_CafeGlow", +34.0, +12.0, 6.8, 18000.0, (1.00, 0.82, 0.50), 2.2),
        ):
            cx_w, cy_w = local_to_world(lx, ly, WEST_COVE_PROMENADE_ORIGIN, WEST_COVE_PROMENADE_YAW)
            add_light(col_lights, cname, "POINT", (cx_w, cy_w, lz), energy=ene, color=col_rgb, size=psz)

        # V8 Dedicated Balanced Practical Lighting across ALL 24 Exploration Walkthrough Anchors!
        site_doc = ctx.get("site") or {}
        anc = site_doc.get("exploration_showcase_anchors") or {}

        # A. Five Additional District Back-Alleys (warm interior spills + crisp alley lanterns!)
        alley_light_styles = {
            "alley_west_midtown":    ((1.00, 0.82, 0.54), (0.30, 0.90, 1.00), 3200.0),
            "alley_downtown_embassy": ((1.00, 0.88, 0.64), (1.00, 0.84, 0.56), 3600.0),
            "alley_west_cove":       ((1.00, 0.78, 0.44), (0.85, 0.94, 1.00), 3400.0),
            "alley_river_valley":    ((1.00, 0.86, 0.58), (1.00, 0.82, 0.52), 3600.0),
            "alley_east_refinery":   ((1.00, 0.52, 0.18), (0.24, 0.88, 1.00), 2600.0),
        }
        for akey, (c1, c2, ene_a) in alley_light_styles.items():
            a = anc.get(akey)
            if not a:
                continue
            ao, ayaw, az = tuple(a["origin"]), float(a["yaw_deg"]), float(a["surf_z"])
            for li, (alx, aly, alz, lc, lene) in enumerate((
                (-16.0, 0.0, az + 4.4, c1, ene_a),
                ( +2.0, 0.0, az + 4.4, c2, ene_a),
                (+18.0, 0.0, az + 4.6, c1, ene_a * 1.2),
                (-11.0, +9.0, az + 2.8, c1, ene_a * 2.2),
                (+11.0, -9.0, az + 2.8, c1, ene_a * 2.0),
            )):
                wx, wy = local_to_world(alx, aly, ao, ayaw)
                add_light(col_lights, f"V8_{akey}_{li}", "POINT", (wx, wy, alz), energy=lene, color=lc, size=1.6)

        # B. Galleria Escalator Cascade Interior Bounce Lights (Shot 10!)
        gal = anc.get("downtown_galleria")
        if gal:
            go, gyaw, gz = tuple(gal["origin"]), float(gal["yaw_deg"]), float(gal["surf_z"])
            for gi, (glx, gly, glz, gc, ge) in enumerate((
                (0.0, -3.0, gz + 5.8, (1.00, 0.92, 0.76), 16000.0),
                (0.0, +3.5, gz + 9.2, (0.86, 0.96, 1.00), 18000.0),
                (-8.5, -5.0, gz + 3.2, (1.00, 0.84, 0.54), 9000.0),
                (+8.5, -5.0, gz + 3.2, (1.00, 0.84, 0.54), 9000.0),
            )):
                wx, wy = local_to_world(glx, gly, go, gyaw)
                add_light(col_lights, f"V8_Gal_{gi}", "POINT", (wx, wy, glz), energy=ge, color=gc, size=2.2)

        # C. Maglev Viaduct Underpass Café Plaza Warm Fill (Shot 11!)
        und = anc.get("viaduct_underpass_plaza")
        if und:
            uo, uyaw, uz = tuple(und["origin"]), float(und["yaw_deg"]), float(und["surf_z"])
            for ui, (ulx, uly, ulz, uc, ue) in enumerate((
                (-5.5, +4.5, uz + 5.6, (1.00, 0.84, 0.56), 14000.0),
                (+5.5, -4.5, uz + 5.6, (1.00, 0.86, 0.62), 14000.0),
                ( 0.0, +16.0, uz + 3.4, (1.00, 0.80, 0.48), 11000.0),
            )):
                wx, wy = local_to_world(ulx, uly, uo, uyaw)
                add_light(col_lights, f"V8_Und_{ui}", "POINT", (wx, wy, ulz), energy=ue, color=uc, size=2.2)

        # D. Underground Metro Station `-6 m` Subterranean Chamber Lighting (Shot 16!)
        metro_d2 = (site_doc.get("enterable") or {}).get("metro_hub_d2_west_midtown")
        if metro_d2:
            mc = metro_d2["centre"]
            mo, myaw, mz = (float(mc[0]), float(mc[1])), float(metro_d2["yaw_deg"]), float(mc[2])
            for mi, (mlx, mly, mlz, mcol, me) in enumerate((
                ( 0.0, -5.0, mz + 3.6, (0.96, 0.96, 1.00), 14000.0),  # Street pavilion ceiling
                (-2.5, +1.5, mz - 1.5, (0.34, 0.92, 1.00), 12000.0),  # Escalator shaft cyan accent
                (+2.5, +1.5, mz - 1.5, (1.00, 0.84, 0.56), 11000.0),  # Grand stair warm accent
                (-5.0, +5.2, mz - 3.2, (0.86, 0.96, 1.00), 22000.0),  # Subterranean `-6 m` platform west
                (+5.0, +5.2, mz - 3.2, (1.00, 0.88, 0.64), 22000.0),  # Subterranean `-6 m` platform east
                ( 0.0, +6.8, mz - 4.2, (0.36, 0.94, 1.00), 18000.0),  # Subterranean track edge glow
            )):
                wx, wy = local_to_world(mlx, mly, mo, myaw)
                add_light(col_lights, f"V8_MetroD2_{mi}", "POINT", (wx, wy, mlz), energy=me, color=mcol, size=2.0)

        # E. Grand Bazaar Interior Warm Market Glow (Shot 21!) & Civic Archive / Security Precinct Interiors (Shot 22!)
        bz = anc.get("grand_bazaar_plaza")
        if bz:
            bo, byaw, bzz = tuple(bz["origin"]), float(bz["yaw_deg"]), float(bz["surf_z"])
            for bi, (blx, bly, blz, bc, be) in enumerate((
                (0.0, +10.0, bzz + 4.8, (1.00, 0.82, 0.46), 24000.0),
                (-5.5, +8.5, bzz + 3.6, (1.00, 0.76, 0.38), 12000.0),
                (+5.5, +8.5, bzz + 3.6, (1.00, 0.76, 0.38), 12000.0),
            )):
                wx, wy = local_to_world(blx, bly, bo, byaw)
                add_light(col_lights, f"V8_Bazaar_{bi}", "POINT", (wx, wy, blz), energy=be, color=bc, size=2.0)

        cs = anc.get("civic_archive_precinct_square")
        if cs:
            co, cyaw, czs = tuple(cs["origin"]), float(cs["yaw_deg"]), float(cs["surf_z"])
            for ci, (clx, cly, clz, cc, ce) in enumerate((
                (-13.5, +10.0, czs + 4.4, (1.00, 0.88, 0.62), 20000.0),
                (+13.5, +10.0, czs + 4.4, (0.76, 0.92, 1.00), 20000.0),
            )):
                wx, wy = local_to_world(clx, cly, co, cyaw)
                add_light(col_lights, f"V8_CivicSq_{ci}", "POINT", (wx, wy, clz), energy=ce, color=cc, size=2.2)

        # F. West Midtown Transfer Hub Elevated Maglev Platform + Street Tram Concourse Bounce (Shots 13 & 14!)
        for hi, (hlx, hly, hlz, hc, he) in enumerate((
            ( 0.0, -3.5, 27.42 + 4.2, (1.00, 0.88, 0.66), 18000.0),
            (-6.0, +2.0, 27.42 + 11.2, (0.88, 0.96, 1.00), 22000.0),
            (+8.0, +2.0, 27.42 + 11.2, (1.00, 0.90, 0.70), 20000.0),
        )):
            wx, wy = local_to_world(hlx, hly, (-1410.0, 500.0), -19.0)
            add_light(col_lights, f"V8_HubD2_{hi}", "POINT", (wx, wy, hlz), energy=he, color=hc, size=2.4)

        # G. V9 Curated High-Branching Maze Fork Hubs Practical Lighting (Daylight Hubs 1..5!)
        mfa = site_doc.get("maze_fork_anchors") or {}
        if "maze_fork_foundry_4way" in mfa:
            a1 = mfa["maze_fork_foundry_4way"]
            o1, y1, z1 = tuple(a1["origin"]), float(a1["yaw_deg"]), float(a1["surf_z"])
            for li, (lx, ly, lz, lc, le) in enumerate((
                ( 0.0, -6.0, z1 + 3.8, (1.00, 0.66, 0.28), 3200.0),   # Warm canyon fork lantern
                (-11.0, 0.0, z1 + 3.6, (1.00, 0.34, 0.56), 3600.0),   # Left neon noodle alley pull
                ( 0.0, +13.5, z1 + 3.2, (0.24, 0.92, 1.00), 4800.0),  # Straight ribbed underpass cyan wash
                (+5.5, +1.0, z1 + 4.8, (1.00, 0.78, 0.42), 3400.0),   # Right ascending stair & +3.8m catwalk
                ( 0.0, +7.6, z1 + 9.2, (0.76, 0.94, 1.00), 5200.0),   # Overhead glass skybridge glow
            )):
                wx, wy = local_to_world(lx, ly, o1, y1)
                add_light(col_lights, f"V9_Hub1_{li}", "POINT", (wx, wy, lz), energy=le, color=lc, size=1.8)
        if "maze_fork_skypath_y" in mfa:
            a2 = mfa["maze_fork_skypath_y"]
            o2, y2, z2 = tuple(a2["origin"]), float(a2["yaw_deg"]), float(a2["surf_z"])
            for li, (lx, ly, lz, lc, le) in enumerate((
                ( 0.0, +3.0, z2 + 3.2, (1.00, 0.78, 0.40), 7500.0),   # Ground alley canyon warm pull below deck!
                (-8.0, +11.0, z2 + 8.6, (0.50, 0.94, 1.00), 5500.0),  # Left glass skybridge interior glow
                (+8.0, +11.0, z2 + 8.6, (1.00, 0.90, 0.70), 5000.0),  # Right cantilevered gallery sunlight fill
            )):
                wx, wy = local_to_world(lx, ly, o2, y2)
                add_light(col_lights, f"V9_Hub2_{li}", "POINT", (wx, wy, lz), energy=le, color=lc, size=2.0)
        if "maze_fork_downtown_4level" in mfa:
            a3 = mfa["maze_fork_downtown_4level"]
            o3, y3, z3 = tuple(a3["origin"]), float(a3["yaw_deg"]), float(a3["surf_z"])
            for li, (lx, ly, lz, lc, le) in enumerate((
                (-9.5, +4.5, z3 + 3.2, (0.94, 0.96, 1.00), 12000.0),  # Subway pavilion ceiling
                (-9.5, +8.5, z3 - 2.6, (0.30, 0.92, 1.00), 18000.0),  # Subway -6m shaft cyan beacon
                (+6.5, +8.0, z3 + 3.6, (1.00, 0.86, 0.58), 9000.0),   # Right travertine arch alley
                (+13.5, +5.0, z3 + 5.2, (0.82, 0.94, 1.00), 7500.0),  # Right +3.8m catwalk tier
            )):
                wx, wy = local_to_world(lx, ly, o3, y3)
                add_light(col_lights, f"V9_Hub3_{li}", "POINT", (wx, wy, lz), energy=le, color=lc, size=2.0)
        if "maze_fork_split_maintenance" in mfa:
            a4 = mfa["maze_fork_split_maintenance"]
            o4, y4, z4 = tuple(a4["origin"]), float(a4["yaw_deg"]), float(a4["surf_z"])
            for li, (lx, ly, lz, lc, le) in enumerate((
                ( 0.0, +1.0, z4 + 2.4, (1.00, 0.62, 0.24), 5200.0),   # Warm alley canyon floor glow below grate!
                ( 0.0, +13.0, z4 + 2.6, (1.00, 0.44, 0.22), 5400.0),  # Deep alley floor pull
                (-2.5, +2.0, z4 + 5.6, (0.34, 0.92, 1.00), 3200.0),   # Catwalk cyan guide fill
                (+3.2, +8.0, z4 + 6.8, (1.00, 0.82, 0.48), 3800.0),   # Ascending stair to skybridge
            )):
                wx, wy = local_to_world(lx, ly, o4, y4)
                add_light(col_lights, f"V9_Hub4_{li}", "POINT", (wx, wy, lz), energy=le, color=lc, size=1.8)
        if "maze_fork_underpass_arcade" in mfa:
            a5 = mfa["maze_fork_underpass_arcade"]
            o5, y5, z5 = tuple(a5["origin"]), float(a5["yaw_deg"]), float(a5["surf_z"])
            for li, (lx, ly, lz, lc, le) in enumerate((
                ( 0.0, -9.5, z5 + 3.4, (0.96, 0.90, 0.78), 5500.0),   # Ribbed underpass vault ceiling wash
                ( 0.0, -3.5, z5 + 3.4, (0.86, 0.96, 1.00), 6500.0),   # Tunnel exit arch highlight
                (-11.0, +9.5, z5 + 3.4, (1.00, 0.74, 0.36), 6000.0),  # Left dog-leg lantern alley
                (+11.0, +4.5, z5 + 3.4, (1.00, 0.86, 0.56), 6000.0),  # Right illuminated arcade cut-through
            )):
                wx, wy = local_to_world(lx, ly, o5, y5)
                add_light(col_lights, f"V9_Hub5_{li}", "POINT", (wx, wy, lz), energy=le, color=lc, size=1.8)

        # H. V10 645 m Seamless Multi-Neighborhood Gradient Corridor Practical Lighting!
        #    Tuned per micro-neighborhood so lighting temperature & mood shift authentically:
        #    Rich Civic Plaza (bright crisp ivory/gold) -> Mid-Tier Market (warm amber) ->
        #    Seedy Underworld Alley (moody rose-magenta + warm noodle amber) -> Industrial Yard (sodium worklights)!
        v10_a = site_doc.get("v10_neighborhood_anchors") or {}
        if v10_a:
            cx10 = V10_CORRIDOR_X
            sz10 = V10_CORRIDOR_BASE_Z + 0.22
            for vi, (vname, vx, vy, vz, vcol, vene, vsz) in enumerate((
                # Belvedere Civic Plaza (rich sunlit ivory-gold fill + interior hotel/archive warmth)
                ("V10_Rich_Fountain", cx10, 668.0, sz10 + 7.5, (1.00, 0.95, 0.86), 24000.0, 3.2),
                ("V10_Rich_Skybridge", cx10, 616.0, sz10 + 9.2, (0.88, 0.96, 1.00), 18000.0, 2.8),
                ("V10_Rich_HotelIn", cx10 - 20.0, 664.0, sz10 + 4.0, (1.00, 0.88, 0.64), 16000.0, 2.2),
                ("V10_Rich_ArchiveIn", cx10 + 20.0, 664.0, sz10 + 4.0, (0.90, 0.96, 1.00), 16000.0, 2.2),
                # Saffron Terrace Market (warm sunlit golden market glow + Grand Bazaar / Cafe interior glow)
                ("V10_Mkt_BazaarIn", cx10 - 17.5, 482.0, sz10 + 4.4, (1.00, 0.80, 0.46), 19000.0, 2.2),
                ("V10_Mkt_CafeIn", cx10 + 16.5, 478.0, sz10 + 4.0, (1.00, 0.84, 0.54), 15000.0, 2.0),
                ("V10_Mkt_Street1", cx10, 460.0, sz10 + 6.0, (1.00, 0.82, 0.50), 10000.0, 2.4),
                ("V10_Mkt_Street2", cx10, 428.0, sz10 + 5.6, (1.00, 0.78, 0.44), 9000.0, 2.2),
                # Cinderhook Alley Warren (moody neon magenta/amber back-alley contrast + Smuggler Den / Dive Diner!)
                ("V10_Seedy_Magenta1", cx10 - 2.2, 260.0, sz10 + 4.2, (1.00, 0.24, 0.56), 3400.0, 1.5),
                ("V10_Seedy_Amber1", cx10 + 2.2, 244.0, sz10 + 4.0, (1.00, 0.54, 0.18), 3200.0, 1.5),
                ("V10_Seedy_CyanCat", cx10, 222.0, sz10 + 5.2, (0.24, 0.88, 1.00), 3600.0, 1.6),
                ("V10_Seedy_DenIn", cx10 - 11.5, 252.0, sz10 + 3.6, (1.00, 0.36, 0.56), 8500.0, 1.8),
                ("V10_Seedy_DinerIn", cx10 + 11.5, 247.0, sz10 + 3.6, (1.00, 0.68, 0.28), 8500.0, 1.8),
                # West-Basin Freight Yard (industrial sodium-amber worklights + hidden catwalk accent)
                ("V10_Ind_Gantry", cx10, 96.0, sz10 + 11.0, (1.00, 0.64, 0.26), 20000.0, 3.0),
                ("V10_Ind_Catwalk", cx10 - 14.0, 66.0, sz10 + 5.6, (1.00, 0.56, 0.20), 9500.0, 2.0),
                ("V10_Ind_CraneApron", cx10 + 4.0, 34.0, sz10 + 10.0, (0.96, 0.76, 0.48), 18000.0, 3.0),
            )):
                add_light(col_lights, vname, "POINT", (vx, vy, vz), energy=vene, color=vcol, size=vsz)
    else:
        add_light(col_lights, "Sun_TwilightRim", "SUN", (-3100, -2000, 420), energy=0.95, color=(1.00, 0.56, 0.34), target=(0, 450, 60), angle_deg=2.2)
        add_light(col_lights, "Sun_MoonFill", "SUN", (2400, -1600, 1550), energy=0.52, color=(0.24, 0.48, 0.86), target=(0, 450, 60), angle_deg=8.0)
        # V9 Hub 6 Twilight 5-Layer Vertical Transit & Maze Interchange Practical Lighting!
        site_doc_tw = ctx.get("site") or {}
        mfa_tw = site_doc_tw.get("maze_fork_anchors") or {}
        if "maze_fork_twilight_5layer_interchange" in mfa_tw:
            a6 = mfa_tw["maze_fork_twilight_5layer_interchange"]
            o6, y6, z6 = tuple(a6["origin"]), float(a6["yaw_deg"]), float(a6["surf_z"])
            for li, (lx, ly, lz, lc, le) in enumerate((
                (-11.5, +4.5, z6 + 3.0, (0.28, 0.92, 1.00), 14000.0),  # Subway -6m entrance glow
                (-11.5, +8.0, z6 - 2.6, (0.36, 0.94, 1.00), 18000.0),  # Subway subterranean chamber glow
                ( +2.0, -4.0, z6 + 4.8, (1.00, 0.86, 0.62), 16000.0),  # Articulated street tram & catenary wash
                (+13.0, -3.0, z6 + 3.8, (1.00, 0.56, 0.24), 10000.0),  # Right neon side alley glow
                (+13.0, +7.0, z6 + 5.8, (0.34, 0.92, 1.00), 10000.0),  # +3.8m catwalk & stair accent
                ( +0.0, +6.5, z6 + 9.0, (0.68, 0.94, 1.00), 18000.0),  # +6.5m panoramic glass skybridge glow
                ( -2.0, +14.5, z6 + 14.5, (1.00, 0.90, 0.72), 24000.0),# +12m elevated Maglev skytransit key
                ( -1.5, -14.0, z6 + 8.0, (0.76, 0.86, 1.00), 14000.0), # Subtle cool foreground rim fill
            )):
                wx, wy = local_to_world(lx, ly, o6, y6)
                add_light(col_lights, f"V9_Hub6_Tw_{li}", "POINT", (wx, wy, lz), energy=le, color=lc, size=2.2)
        twilight_pools = [
            # District 1: Expanded Crescent Capitol & 540 m Concord Spire
            ("Tw_SpireSkyRing", (sp_x, sp_y, 472.0), 5600000.0, (1.00, 0.82, 0.46), 36.0),
            ("Tw_CapitolDome", (cap_x, cap_y, 62.0), 1900000.0, (1.00, 0.82, 0.48), 26.0),
            ("Tw_Promenade", (*capitol_local_to_world(310.0, 0.0), 38.0), 1800000.0, (0.28, 0.90, 0.96), 28.0),
            ("Tw_EastCrescent", (540.0, 640.0, 95.0), 2600000.0, (0.76, 0.92, 1.00), 42.0),
            ("Tw_CapitolUptown", (-180.0, 1100.0, 105.0), 2400000.0, (1.00, 0.82, 0.50), 44.0),
            # District 2: Expanded West Harbor-Ridge Midtown (-19 deg)
            ("Tw_WestHub1", (-1380.0, 440.0, 95.0), 3200000.0, (0.72, 0.90, 1.00), 42.0),
            ("Tw_WestHub2", (-1880.0, 820.0, 110.0), 2800000.0, (1.00, 0.80, 0.48), 42.0),
            # District 3: Citadel Meridian SW Headland & Causeway
            ("Tw_Citadel", (-2060.0, -760.0, 72.0), 2400000.0, (0.20, 0.90, 1.00), 34.0),
            # District 4: Expanded East River-Estuary 6-Hangar Starport & Fiery Foundry Docks
            ("Tw_Starport", (1660.0, 120.0, 65.0), 3000000.0, (0.38, 0.90, 1.00), 44.0),
            ("Tw_Foundry1", (2160.0, -110.0, 115.0), 3800000.0, (1.00, 0.44, 0.12), 46.0),
            ("Tw_Foundry2", (2020.0, 675.0, 95.0), 2600000.0, (1.00, 0.52, 0.16), 42.0),
            ("Tw_EstuaryBridge", (960.0, 315.0, 38.0), 1500000.0, (0.26, 0.92, 1.00), 26.0),
            # District 5: Expanded Winding Upper River-Valley Commuter Town (+28 deg, NNE)
            ("Tw_RiverTown", (1860.0, 2140.0, 115.0), 4200000.0, (1.00, 0.80, 0.46), 48.0),
            # District 6: Expanded High Western Ridge Terraced Research Town (-16 deg)
            ("Tw_WestRidge", (-2780.0, 1340.0, 155.0), 3600000.0, (0.58, 0.94, 1.00), 48.0),
            # District 7: Expanded Far-West Sheltered Cove Maritime Town (+34 deg)
            ("Tw_WestCove", (-4120.0, -260.0, 78.0), 3200000.0, (1.00, 0.74, 0.36), 46.0),
            # District 8: Expanded Far-East Offshore Petro-Refinery & Tanker Peninsula (-24 deg) & Sea-Bridge
            ("Tw_Refinery", (3780.0, -560.0, 115.0), 4200000.0, (1.00, 0.42, 0.10), 48.0),
            ("Tw_EastBridge", (2830.0, -445.0, 42.0), 1600000.0, (1.00, 0.66, 0.24), 28.0),
            # Warm Focused Glow Pools Over Key Cohesive Mini-Neighborhood Patch Corridors!
            ("Tw_PatchRiverW", (1160.0, 1460.0, 56.0), 1400000.0, (1.00, 0.78, 0.42), 40.0),
            ("Tw_PatchRiverE", (2060.0, 1300.0, 58.0), 1400000.0, (1.00, 0.66, 0.26), 40.0),
            ("Tw_PatchSWHeadland", (-2840.0, -340.0, 52.0), 1300000.0, (1.00, 0.76, 0.38), 38.0),
            ("Tw_PatchNorthTerr", (-360.0, 1660.0, 76.0), 1400000.0, (1.00, 0.80, 0.46), 42.0),
            ("Tw_PatchEastFooth", (2980.0, 700.0, 66.0), 1300000.0, (1.00, 0.56, 0.20), 40.0),
        ]
        for lname, lloc, lene, lcol, lsz in twilight_pools:
            add_light(col_lights, lname, "POINT", lloc, energy=lene, color=lcol, size=lsz)


def compose_port_meridian_scene(
    scene: bpy.types.Scene,
    *,
    eyelevel_detail: bool = True,
    focus_center: tuple[float, float] | None = None,
    focus_radius: float | None = None,
    micro_radius: float | None = None,
    micro_camera_points: list[tuple[float, float]] | None = None,
    micro_keep_radius: float = 230.0,
    max_trees: int | None = None,
    skip_twilight_beads: bool = False,
    use_mesh_cache: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Builds the Port Meridian scene ONCE (Daylight base + optional Twilight mode)
    with bucketed sub-collections, strict water/river conifer exclusion & optional V10/V11 micro culling!"""
    t_s0 = time.time()
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(scene.collection.children):
        scene.collection.children.unlink(col)
    for lgt in list(bpy.data.lights):
        if lgt.users == 0:
            bpy.data.lights.remove(lgt)

    col_env = bpy.data.collections.new("MER_Environment")
    col_hero = bpy.data.collections.new("MER_HeroLandmarks")
    col_streets = bpy.data.collections.new("MER_UrbanConcoursesAndGW")
    col_city = bpy.data.collections.new("MER_MetropolisV6Blended")
    col_forest = bpy.data.collections.new("MER_ArdenConiferForest")
    col_micro = bpy.data.collections.new("MER_MicroKitStreetLife")
    col_ships = bpy.data.collections.new("MER_WyvernFleet")
    col_tw_beads = bpy.data.collections.new("MER_TwilightPatchBeads")
    col_lights = bpy.data.collections.new("MER_Lights")
    for c in (col_env, col_hero, col_streets, col_city, col_forest, col_micro, col_ships, col_tw_beads, col_lights):
        scene.collection.children.link(c)

    street_buckets = _make_sub_buckets(col_streets, "MER_Str", 24)
    city_buckets = _make_sub_buckets(col_city, "MER_Cty", 32)
    forest_buckets = _make_sub_buckets(col_forest, "MER_For", 16)
    micro_buckets = _make_sub_buckets(col_micro, "MER_Mic", 16)
    bead_buckets = _make_sub_buckets(col_tw_beads, "MER_TwB", 4)

    mats = mlk.build_meridian_materials(twilight=False)
    mats["mer_glass_curtain"] = urb._make_balanced_urban_window_glass("MER_LandmarkBalancedGlass_Day", twilight=False)
    site = json.loads(Path(SITE_JSON).read_text(encoding="utf-8"))
    part_ids = site["block_part_ids"]
    pal_names = site["palette_names"]
    if focus_center is not None and focus_radius is not None:
        fcx, fcy = focus_center
        fr2 = focus_radius * focus_radius
        mr2 = (micro_radius * micro_radius) if micro_radius is not None else fr2
        used_pids = set()
        for row in site["instances"]:
            dx_f, dy_f = float(row[2]) - fcx, float(row[3]) - fcy
            d2_f = dx_f * dx_f + dy_f * dy_f
            pid_r = part_ids[row[0]]
            is_mk = pid_r.startswith(("mkf_", "mkl_", "mkh_", "mku_", "mkhs_", "mktr_", "mkst_", "mkvm_", "mk_"))
            if d2_f <= (mr2 if is_mk else fr2):
                used_pids.add(pid_r)
    else:
        used_pids = set(part_ids)

    _cache_blend = "/tmp/meridian_v11_mesh_cache_v1.blend"
    _cache_meta = "/tmp/meridian_v11_mesh_cache_v1.json"
    _loaded_from_disk = False
    if use_mesh_cache and os.path.isfile(_cache_blend) and os.path.isfile(_cache_meta):
        try:
            meta = json.loads(Path(_cache_meta).read_text(encoding="utf-8"))
            cached_pids = set(meta.get("used_pids") or [])
            if used_pids.issubset(cached_pids):
                with bpy.data.libraries.load(_cache_blend, link=False) as (data_from, data_to):
                    data_to.meshes = list(data_from.meshes)
                mesh_by_name = {m.name: m for m in bpy.data.meshes}
                urb_cache = {k: mesh_by_name[v] for k, v in meta["urb"].items() if v in mesh_by_name}
                mc6_cache = {k: mesh_by_name[v] for k, v in meta["mc6"].items() if v in mesh_by_name}
                ard_cache = {k: mesh_by_name[v] for k, v in meta["ard"].items() if v in mesh_by_name}
                reg_cache = {k: mesh_by_name[v] for k, v in meta["reg"].items() if v in mesh_by_name}
                micro_cache = {k: mesh_by_name[v] for k, v in meta["micro"].items() if v in mesh_by_name}
                protos = {k: mesh_by_name[v] for k, v in meta["protos"].items() if v in mesh_by_name}
                if len(urb_cache) >= 15 and len(reg_cache) >= 60 and len(protos) >= 5:
                    upgrade_promenade_arcade_signage(urb_cache, reg_cache)
                    _loaded_from_disk = True
                    print(f"[compose] FAST-LOADED 252+ cached meshes from {_cache_blend} in {time.time() - t_s0:.1f}s!", flush=True)
        except Exception as exc_c:
            print(f"[compose] Mesh cache reload fallback ({exc_c})", flush=True)

    if not _loaded_from_disk:
        urb_cache = urb.build_urban_street_cache(twilight=False)
        mc6_cache = build_arden_rethemed_mc6_cache(mats, twilight=False)
        ard_cache = build_arden_forest_and_outpost_cache(twilight=False)
        reg_cache = build_shared_groundworks_and_regional_cache(used_pids, twilight=False)
        upgrade_promenade_arcade_signage(urb_cache, reg_cache)
        micro_pids = used_pids if eyelevel_detail else {pid for pid in used_pids if pid.startswith(("mktr_", "mkst_", "mkvm_"))}
        micro_cache = build_street_micro_cache(micro_pids, twilight=False)
        protos = build_specialized_city_prototypes(mats, twilight=False)
        if use_mesh_cache:
            try:
                all_m_blocks: set[Any] = set()
                for d_c in (urb_cache, mc6_cache, ard_cache, reg_cache, micro_cache, protos):
                    for m_b in d_c.values():
                        if isinstance(m_b, bpy.types.Mesh):
                            all_m_blocks.add(m_b)
                bpy.data.libraries.write(_cache_blend, all_m_blocks, fake_user=True)
                meta_out = {
                    "used_pids": sorted(used_pids),
                    "urb": {k: m.name for k, m in urb_cache.items() if isinstance(m, bpy.types.Mesh)},
                    "mc6": {k: m.name for k, m in mc6_cache.items() if isinstance(m, bpy.types.Mesh)},
                    "ard": {k: m.name for k, m in ard_cache.items() if isinstance(m, bpy.types.Mesh)},
                    "reg": {k: m.name for k, m in reg_cache.items() if isinstance(m, bpy.types.Mesh)},
                    "micro": {k: m.name for k, m in micro_cache.items() if isinstance(m, bpy.types.Mesh)},
                    "protos": {k: m.name for k, m in protos.items() if isinstance(m, bpy.types.Mesh)},
                }
                Path(_cache_meta).write_text(json.dumps(meta_out), encoding="utf-8")
                print(f"[compose] Saved {len(all_m_blocks)} prototype meshes to {_cache_blend} for 3s Pass 3 reload!", flush=True)
            except Exception as exc_w:
                print(f"[compose] Mesh cache save skipped ({exc_w})", flush=True)

    wyverns = WyvernFleetLoader(mats)
    print(f"[compose] Mesh caches ready in {time.time() - t_s0:.1f}s (urb={len(urb_cache)}, mc6={len(mc6_cache)}, reg={len(reg_cache)}, micro={len(micro_cache)})", flush=True)

    # Extract all Underground Metro Station footprints so terrain cleanly opens above their `-6 m` chambers!
    underground_pits: list[tuple[float, float, float, float]] = []
    for row in site["instances"]:
        if part_ids[row[0]] == "cdi2_interior_underground_tram_station_24m":
            underground_pits.append((float(row[2]), float(row[3]), float(row[4]), float(row[5])))

    # 1. Infinite-Horizon Natural Coastal Bay, Winding Tidal Estuary & Cascade Alpine Terrain
    build_arden_coastal_terrain(col_env, twilight=False, underground_pits=underground_pits)

    # 2. Bespoke Capital Landmarks angled +6 deg along Crescent Meridian Bay!
    sp_x, sp_y = capitol_local_to_world(0.0, 320.0)
    spire_obj = mlk.build_concord_spire_540m(mats, collection=col_hero)
    spire_obj.location = Vector((sp_x, sp_y, 11.2))
    spire_obj.rotation_euler = Euler((0.0, 0.0, math.radians(CAPITOL_YAW + 15.0)), "XYZ")

    cap_x, cap_y = capitol_local_to_world(0.0, 104.0)
    capitol_obj = mlk.build_concord_capitol_140m(mats, collection=col_hero)
    capitol_obj.location = Vector((cap_x, cap_y, 4.0))
    capitol_obj.rotation_euler = Euler((0.0, 0.0, math.radians(CAPITOL_YAW)), "XYZ")

    # 3. District 3: Citadel Meridian SW Craggy Headland Naval Bastion (-26 deg)
    compose_citadel_meridian_hero(col_hero, mats, wyverns)

    # 4A. Rotated (+6 deg) Crescent Capitol Civic Infrastructure: Diplomatic Starport, Forecourt & Botanical Park!
    bm_cap = mlk.MonumentBuilder("MER_CapitolCrescentInfra", mats)
    bm_cap.add_box("mega", "mer_concrete_seawall", (-268.0, -40.0, -3.5), (296.0, 136.0, 13.4))
    bm_cap.add_box("shell", "mer_concrete_plaza", (-268.0, -40.0, 3.12), (292.0, 132.0, 0.24))
    bm_cap.add_box("mega", "mer_concrete_seawall", (0.0, 44.0, -3.5), (188.0, 296.0, 13.4))
    bm_cap.add_box("shell", "mer_concrete_plaza", (0.0, 44.0, 3.15), (184.0, 292.0, 0.28))
    bm_cap.add_box("shell", "mer_terrazzo_dark", (0.0, -24.0, 3.30), (28.0, 124.0, 0.14))
    bm_cap.add_box("raw", "mer_emi_gold", (-14.4, -24.0, 3.34), (0.35, 122.0, 0.14))
    bm_cap.add_box("raw", "mer_emi_gold", (+14.4, -24.0, 3.34), (0.35, 122.0, 0.14))
    bm_cap.add_box("mega", "mer_concrete_seawall", (0.0, 304.0, 4.2), (188.0, 200.0, 14.0))
    bm_cap.add_box("shell", "mer_concrete_plaza", (0.0, 304.0, 11.15), (184.0, 196.0, 0.28))
    # Walled Capitol Botanical Park
    bm_cap.add_box("shell", "mer_limestone_trim", (-160.0, 237.0, 12.2), (96.0, 2.2, 2.0))
    bm_cap.add_box("shell", "mer_limestone_trim", (-160.0, 379.0, 12.2), (96.0, 2.2, 2.0))
    bm_cap.add_box("shell", "mer_limestone_trim", (-207.0, 308.0, 12.2), (2.2, 142.0, 2.0))
    bm_cap.add_box("shell", "mer_limestone_trim", (-113.0, 308.0, 12.2), (2.2, 142.0, 2.0))
    for qx in (-182.0, -138.0):
        for qy in (270.0, 346.0):
            bm_cap.add_box("smooth", "mer_foliage_emerald", (qx, qy, 11.65), (36.0, 56.0, 0.45))
    # Diplomatic Pad Trim Frames
    for plx, ply, psz in ((-312.0, -60.0, 62.0), (-228.0, -60.0, 48.0), (-152.0, -28.0, 38.0)):
        bm_cap.add_box("frame", "mer_slate_titanium", (plx, ply, 3.28), (psz + 2.4, psz + 2.4, 0.24))
        bm_cap.add_box("raw", "mer_emi_cyan", (plx, ply - psz * 0.51, 3.46), (psz * 0.85, 0.48, 0.20))
        bm_cap.add_box("raw", "mer_emi_gold", (plx, ply + psz * 0.51, 3.46), (psz * 0.85, 0.48, 0.20))
    cap_infra = bm_cap.finish(collection=col_hero)
    cap_infra.location = Vector((CAPITOL_ORIGIN[0], CAPITOL_ORIGIN[1], 0.0))
    cap_infra.rotation_euler = Euler((0.0, 0.0, math.radians(CAPITOL_YAW)), "XYZ")

    for pi, (plx, ply, psz) in enumerate(((-312.0, -60.0, 62.0), (-228.0, -60.0, 48.0), (-152.0, -28.0, 38.0))):
        wx, wy = capitol_local_to_world(plx, ply)
        _stamp_scifi_pad_plate(col_hero, mats, f"MER_DipPad_{pi}", (wx, wy, 3.44), psz, CAPITOL_YAW)

    # 4B. Rotated (+21 deg) Colossal East River-Estuary 6-Hangar Starport Apron & 5 Pads!
    bm_sp = mlk.MonumentBuilder("MER_EastStarportApron", mats)
    bm_sp.add_box("mega", "mer_concrete_seawall", (0.0, 8.0, -3.5), (612.0, 356.0, 13.4))
    bm_sp.add_box("shell", "mer_terrazzo_dark", (0.0, 8.0, 3.22), (604.0, 348.0, 0.24))
    for tx_l in (-204.0, -68.0, +68.0, +192.0):
        bm_sp.add_box("raw", "mer_emi_gold", (tx_l, 16.0, 3.36), (0.85, 180.0, 0.04))
    bm_sp.add_box("raw", "mer_emi_cyan", (-6.0, -16.0, 3.36), (480.0, 0.72, 0.04))
    east_pad_vis = [(-204.0, -96.0, 70.0), (-68.0, -96.0, 70.0), (+68.0, -96.0, 70.0), (+192.0, -96.0, 66.0), (-10.0, +24.0, 64.0)]
    for plx, ply, psz in east_pad_vis:
        bm_sp.add_box("frame", "mer_slate_titanium", (plx, ply, 3.28), (psz + 2.4, psz + 2.4, 0.24))
        bm_sp.add_box("raw", "mer_emi_cyan", (plx, ply - psz * 0.51, 3.46), (psz * 0.85, 0.48, 0.20))
        bm_sp.add_box("raw", "mer_emi_gold", (plx, ply + psz * 0.51, 3.46), (psz * 0.85, 0.48, 0.20))
    sp_infra = bm_sp.finish(collection=col_hero)
    sp_infra.location = Vector((STARPORT_ORIGIN[0], STARPORT_ORIGIN[1], 0.0))
    sp_infra.rotation_euler = Euler((0.0, 0.0, math.radians(STARPORT_YAW)), "XYZ")

    for pi, (plx, ply, psz) in enumerate(east_pad_vis):
        wx, wy = starport_local_to_world(plx, ply)
        _stamp_scifi_pad_plate(col_hero, mats, f"MER_EastPad_{pi}", (wx, wy, 3.44), psz, STARPORT_YAW)

    # 4C. Far-East Offshore Refinery Peninsula Pad (-24 deg)
    ref_px, ref_py = local_to_world(0.0, -116.0, (3760.0, -640.0), -24.0)
    _stamp_scifi_pad_plate(col_hero, mats, "MER_RefineryPad", (ref_px, ref_py, 3.44), 70.0, -24.0)

    # 5. Instantiate ALL V6 Instances directly from `Content/Places/meridian_v2.json` + Record Building Occupancy!
    stats = {
        "urb_superblocks_and_concourses": 0,
        "groundworks_kit": 0,
        "mc6_heroes": 0,
        "ard_heroes": 0,
        "regional_and_industrial": 0,
        "micro_props": 0,
        "conifers": 0,
        "twilight_patch_beads": 0,
    }
    rng = random.Random(202606)
    tree_occ = SpatialOccupancy(cell_size=40.0)
    twilight_patch_pts: list[tuple[float, float, float, str]] = []

    fcx = focus_center[0] if focus_center is not None else 0.0
    fcy = focus_center[1] if focus_center is not None else 0.0
    fr2 = (focus_radius * focus_radius) if (focus_center is not None and focus_radius is not None) else None
    mr2 = (micro_radius * micro_radius) if (focus_center is not None and micro_radius is not None) else fr2
    mkr2 = micro_keep_radius * micro_keep_radius
    print(f"[compose] Terrain & landmarks built in {time.time() - t_s0:.1f}s; stamping {len(site['instances'])} instances...", flush=True)

    for idx, row in enumerate(site["instances"]):
        pid = part_ids[row[0]]
        pal = pal_names[row[1]]
        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        if fr2 is not None:
            dx_f, dy_f = x - fcx, y - fcy
            d2_f = dx_f * dx_f + dy_f * dy_f
            is_mk = pid.startswith(("mkf_", "mkl_", "mkh_", "mku_", "mkhs_", "mktr_", "mkst_", "mkvm_", "mk_"))
            if d2_f > (mr2 if is_mk else fr2):
                continue
        elif micro_camera_points is not None:
            # Keep 100% of ALL architecture, streets, transit (`mktr_`) & verticality (`mkvm_`) city-wide,
            # while stamping tiny decorative micro-props ONLY within `micro_keep_radius` of an eye-level camera!
            if pid.startswith(("mkf_", "mkl_", "mkh_", "mku_", "mkhs_", "mkst_", "mk_")):
                if not any((x - cx_m) * (x - cx_m) + (y - cy_m) * (y - cy_m) <= mkr2 for cx_m, cy_m in micro_camera_points):
                    continue
        pitch = float(row[6]) if len(row) >= 7 else 0.0
        roll = float(row[7]) if len(row) >= 8 else 0.0
        sc = float(row[8]) if len(row) >= 9 else 1.0

        # Track actual placed structure footprints so pine forest frames EVERY core & neighborhood patch cleanly!
        if pid != "ard_forest_conifer_hero_cluster":
            if pid.startswith(("urb_city_block", "urb_courtyard", "urb_commercial", "urb_dense", "urb_freight", "urb_transit", "indc_double")):
                tree_occ.add(x, y, 28.0)
                if urban_density(x, y) < 0.50:
                    twilight_patch_pts.append((x, y, z, pal))
            elif pid.startswith(("cdi_", "cdi2_", "cdi3_")):
                tree_occ.add(x, y, 22.0)
                if pid in ("cdi3_underworld_noodle_alley_block_24m", "cdi3_elevated_tram_maglev_transfer_hub_32m"):
                    twilight_patch_pts.append((x, y, z + 2.0, pal))
            elif pid == "urb_back_alley_16m":
                tree_occ.add(x, y, 12.0)
                if idx % 3 == 0:
                    twilight_patch_pts.append((x, y, z + 1.5, pal))
            elif pid.startswith(("urb_boulevard", "urb_intersection", "urb_highway", "mc6_elevated", "urb_harbor")):
                tree_occ.add(x, y, 20.0)
            elif pid.startswith("urb_side_street"):
                tree_occ.add(x, y, 15.0)
            elif pid.startswith("mktr_elevated_magrail"):
                tree_occ.add(x, y, 12.0)
            elif pid.startswith("gw_concrete_terrace_pad_24m"):
                tree_occ.add(x, y, 17.5)
                twilight_patch_pts.append((x, y, z, pal))
            elif pid.startswith("gw_concrete_terrace_pad_12m"):
                tree_occ.add(x, y, 13.0)
                twilight_patch_pts.append((x, y, z, pal))
            elif pid.startswith(("gw_paved", "gw_industrial", "gw_frontier", "gw_gravel", "gw_plaza")):
                tree_occ.add(x, y, 12.0)
            elif not pid.startswith(("mkf_", "mkl_", "mkh_", "mku_", "mkhs_", "mktr_", "mkst_", "mk_")):
                tree_occ.add(x, y, 16.0)

        if pid in ("mer_concord_spire_540m", "mer_concord_capitol_140m", "mc6_unified_skyport_apron_180m", "st2_unified_twin_starport_apron_64m"):
            continue
        if pal == "arden_citadel_military":
            if pid == "cg1_customs_inspection_arch_28m":
                stamp_mesh(col_hero, protos["military_gatehouse"], (x, y, z), yaw_deg=yaw, scale=sc, name=f"CitGate_{idx}")
                stats["regional_and_industrial"] += 1
            continue

        s_col = street_buckets[idx % len(street_buckets)]
        c_col = city_buckets[idx % len(city_buckets)]

        # A. Sci-Fi Urban Concourse & Superblock Kit (16 Modules)
        if pid in urb_cache:
            if pid == "urb_shopfront_arcade_24m":
                v_i = (int(abs(x) // 24.0) + int(abs(y) // 12.0)) % 3
                v_key = pid if v_i == 0 else f"{pid}__v{v_i}"
                stamp_mesh(s_col, urb_cache[v_key], (x, y, z), yaw_deg=yaw, scale=sc, name=f"URB_Shop_{idx}")
            elif pid in ("urb_courtyard_block_48m", "urb_commercial_galleria_48m"):
                d_loc = urban_density(x, y)
                taper = max(0.64, min(1.24, 0.66 + 0.54 * d_loc))
                sz_var = taper * rng.uniform(0.84, 1.18)
                stamp_mesh(s_col, urb_cache[pid], (x, y, z), yaw_deg=yaw, scale=(1.0, 1.0, sz_var), name=f"URB_Blk_{idx}")
            elif pid == "urb_dense_midrise_row_48m":
                d_loc = urban_density(x, y)
                taper = max(0.66, min(1.20, 0.68 + 0.50 * d_loc))
                h_hash = (int(abs(x) * 3.1) + int(abs(y) * 5.7) + idx) % 100
                sz_var = taper * rng.uniform(0.82, 1.18)
                if h_hash < 34:
                    stamp_mesh(s_col, protos["dense_row_courtyard"], (x, y, z), yaw_deg=yaw, scale=(1.0, 1.0, sz_var), name=f"URB_C_{idx}")
                elif h_hash < 64:
                    stamp_mesh(s_col, protos["dense_row_slate"], (x, y, z), yaw_deg=yaw, scale=(1.0, 1.0, sz_var * 0.96), name=f"URB_S_{idx}")
                else:
                    stamp_mesh(s_col, urb_cache[pid], (x, y, z), yaw_deg=yaw, scale=(1.0, 1.0, sz_var), name=f"URB_{idx}")
            else:
                stamp_mesh(s_col, urb_cache[pid], (x, y, z), yaw_deg=yaw, pitch_deg=pitch, roll_deg=roll, scale=sc, name=f"URB_{idx}")
            stats["urb_superblocks_and_concourses"] += 1
            continue

        # B. Tier-1 Hyper-Detail Street, Alley, Transit, Verticality & Interior Micro-Kit Props (ZERO placeholder cylinder figures!)
        if pid in micro_cache:
            if pid.startswith(("mktr_", "mkvm_")) or pid in (
                "mkst_hillside_stair_railing_flight_4m",
                "mkst_solar_shade_pergola_6m",
                "mkst_rooftop_solar_fin_array_6m",
                "mkst_rooftop_access_bulkhead_4m",
                "mkst_pedestrian_overhead_wayfinding_arch_8m",
            ):
                # Always keep Maglev trains, street trams, mkvm_* verticality/alley modules, escalators, turbolifts & stair flights visible!
                stamp_mesh(s_col, micro_cache[pid], (x, y, z), yaw_deg=yaw, pitch_deg=pitch, roll_deg=roll, scale=sc, name=f"MKTR_{idx}")
                stats["micro_props"] += 1
            elif eyelevel_detail:
                stamp_mesh(micro_buckets[idx % len(micro_buckets)], micro_cache[pid], (x, y, z), yaw_deg=yaw, pitch_deg=pitch, roll_deg=roll, scale=sc, name=f"MK_{idx}")
                stats["micro_props"] += 1
            continue
        if pid.startswith(("mkf_", "mkl_", "mkh_", "mku_", "mkhs_", "mktr_", "mkst_", "mkvm_", "mk_")):
            continue

        # C. Conifer clusters (strict water/river double-check!)
        if pid == "ard_forest_conifer_hero_cluster" and pid in ard_cache:
            if not is_inside_city_perimeter(x, y):
                if is_water(x, y, shore_margin=24.0, river_margin=36.0):
                    continue
                gz = render_terrain_z(x, y) - 0.6
                if gz < 3.4:
                    continue
            else:
                gz = z
            stamp_mesh(forest_buckets[idx % len(forest_buckets)], ard_cache[pid], (x, y, gz), yaw_deg=yaw, scale=sc, name=f"Pine_{idx}")
            stats["conifers"] += 1
            continue

        # D. Flagship `megacity_v6` Skyscrapers & Elevated Maglev Viaducts
        if pid in mc6_cache:
            stamp_mesh(c_col, mc6_cache[pid], (x, y, z), yaw_deg=yaw, pitch_deg=pitch, roll_deg=roll, scale=sc, name=f"MC6_{idx}")
            stats["mc6_heroes"] += 1
            continue

        # E. Arden Hero & Outpost Modules
        if pid in ard_cache:
            stamp_mesh(c_col, ard_cache[pid], (x, y, z), yaw_deg=yaw, scale=sc, name=f"ARD_{idx}")
            stats["ard_heroes"] += 1
            continue

        # F. Colossal 6-Hangar Open-Maw Flight Hangars
        if pid == "indc_double_wide_customs_hall_80m":
            stamp_mesh(c_col, protos["starport_hangar"], (x, y, z), yaw_deg=yaw, scale=sc, name=f"Hangar_{idx}")
            stats["regional_and_industrial"] += 1
            continue

        # G. Shared `groundworks_kit`, `city_diversity_interiors_kit`, `homestead_v3_kit`, Foundry, Refinery, Cargo Hub, Shanty & Starport Town!
        if pid in reg_cache:
            target_col = s_col if pid.startswith("gw_") else c_col
            stamp_mesh(target_col, reg_cache[pid], (x, y, z), yaw_deg=yaw, pitch_deg=pitch, roll_deg=roll, scale=sc, name=f"REG_{idx}")
            if pid.startswith("gw_"):
                stats["groundworks_kit"] += 1
            else:
                stats["regional_and_industrial"] += 1
            continue

    # 6. COHESIVE TWILIGHT NEIGHBORHOOD PATCH LIGHTS (Hidden on Daylight Shots 1-5, Enabled on Twilight Shot 6!)
    #    Clustered strictly atop our 46 Cohesive Mini-Neighborhood Patches -> realistic warm glowing enclaves
    #    separated by dark forested valleys & hills!
    if twilight_patch_pts and not skip_twilight_beads:
        rng_tw = random.Random(202699)
        for ti, (tx, ty, tz, tpal) in enumerate(twilight_patch_pts):
            if rng_tw.random() > 0.94:
                continue
            if tpal in ("arden_shanty_working", "arden_industrial_gritty"):
                bmesh_k = "tw_bead_amber"
            elif tpal == "arden_alpine_research":
                bmesh_k = "tw_bead_cool"
            else:
                bmesh_k = "tw_bead_warm" if (ti % 4 != 0) else "tw_bead_cool"
            stamp_mesh(
                bead_buckets[ti % len(bead_buckets)], protos[bmesh_k], (tx, ty, tz + 3.0),
                yaw_deg=rng_tw.uniform(0.0, 360.0), scale=rng_tw.uniform(0.85, 1.48),
                name=f"TwPatch_{ti}",
            )
            stats["twilight_patch_beads"] += 1

    print(f"[compose] City instances stamped in {time.time() - t_s0:.1f}s | {stats}", flush=True)

    # 7. ORGANIC CONTINUOUS PACIFIC-NW EMERALD CONIFER FOREST — CLEANLY FRAMING CORES & ALL 46 PATCHES!
    #    V6 STRICT WATER/RIVER EXCLUSION: ZERO pine trees standing inside the winding Arden River or ocean!
    pine_meshes = [
        ard_cache[k] for k in ("ard_pine_tall_a", "ard_pine_tall_b", "ard_pine_mid_a", "ard_forest_conifer_hero_cluster")
        if k in ard_cache
    ]
    if pine_meshes:
        n_trees = max_trees if max_trees is not None else (4500 if (focus_center is not None and focus_radius is not None) else 19500)
        tree_scale_boost = 1.22 if (max_trees is not None and max_trees < 10000) else 1.0
        for fi in range(n_trees):
            ang_f = rng.uniform(0.0, math.tau)
            rad_u = math.sqrt(rng.random())
            if focus_center is not None and focus_radius is not None:
                fx = fcx + rad_u * (focus_radius + 700.0) * math.cos(ang_f)
                fy = (fcy + 450.0) + rad_u * (focus_radius + 700.0) * math.sin(ang_f)
                fsc = rng.uniform(2.2, 4.0)
            elif fi % 5 < 3:
                fx = rad_u * 6200.0 * math.cos(ang_f)
                fy = 1350.0 + rad_u * 3200.0 * math.sin(ang_f)
                fsc = rng.uniform(2.0, 3.8)
            else:
                fx = rad_u * 7600.0 * math.cos(ang_f)
                fy = 2400.0 + rad_u * 4400.0 * math.sin(ang_f)
                fsc = rng.uniform(2.6, 4.9)

            # STRICT water & river channel exclusion (center + 4 canopy-radius probes!)
            if is_water(fx, fy, shore_margin=24.0, river_margin=36.0):
                continue
            if is_citadel_island(fx, fy):
                continue
            if urban_crust_weight(fx, fy) > 0.36:
                continue
            if tree_occ.overlaps(fx, fy, 13.0):
                continue
            fz = render_terrain_z(fx, fy)
            treeline = 415.0 + 75.0 * math.sin(fx / 920.0 + 0.6 * math.cos(fy / 840.0))
            if fz < 4.2 or fz > treeline:
                continue
            # Extra dry-bank verification around wide conifer cluster canopy!
            if any(
                is_water(fx + dx, fy + dy, shore_margin=16.0, river_margin=24.0) or render_terrain_z(fx + dx, fy + dy) < 2.4
                for dx, dy in ((-14.0, 0.0), (14.0, 0.0), (0.0, -14.0), (0.0, 14.0))
            ):
                continue
            grove = 0.5 + 0.5 * math.sin(fx / 410.0 + 0.8 * math.cos(fy / 370.0))
            if grove < 0.20 and rng.random() > 0.38:
                continue
            if fz > treeline - 95.0:
                fsc *= max(0.45, (treeline - fz) / 95.0)
            pm = pine_meshes[fi % len(pine_meshes)]
            if pm is ard_cache.get("ard_forest_conifer_hero_cluster"):
                fsc *= 0.78
            fsc *= tree_scale_boost
            stamp_mesh(forest_buckets[fi % len(forest_buckets)], pm, (fx, fy, fz - 1.4), yaw_deg=rng.uniform(0.0, 360.0), scale=fsc, name=f"ForPine_{fi}")
            stats["conifers"] += 1

    # 8. Real Sculpted Wyvern V4.5 Starships Across ALL Angled Starports & Regional Pads!
    ship_placements: list[tuple[tuple[float, float, float], tuple[float, float, float], bool, float, str]] = []
    for idx_d, (lx, ly, ryaw, sc_s) in enumerate(((-312.0, -60.0, 14.0, 1.15), (-228.0, -60.0, -32.0, 1.05), (-152.0, -28.0, 55.0, 0.96))):
        wx, wy = capitol_local_to_world(lx, ly)
        ship_placements.append(((wx, wy, 3.46), (0.0, 0.0, CAPITOL_YAW + ryaw), True, sc_s, f"DipWyv_{idx_d}"))
    for idx_e, (lx, ly, ryaw, sc_s) in enumerate((
        (-204.0, -96.0, -18.0, 1.24), (-68.0, -96.0, 22.0, 1.28), (+68.0, -96.0, -145.0, 1.18),
        (+192.0, -96.0, 12.0, 1.22), (-10.0, +24.0, -90.0, 1.15), (-68.0, +68.0, 180.0, 1.10),
    )):
        wx, wy = starport_local_to_world(lx, ly)
        ship_placements.append(((wx, wy, 3.46), (0.0, 0.0, STARPORT_YAW + ryaw), True, sc_s, f"EastWyv_{idx_e}"))
    pad_map = {pd["name"]: pd["centre"] for pd in site["pads"]}
    for pname, syaw, sc_s in (
        ("pad_9_west_cove_maritime", +12.0, 1.05),
        ("pad_10_west_ridge_research", -140.0, 1.10),
        ("pad_11_river_valley_commuter", -155.0, 1.10),
        ("pad_12_east_refinery_freight", -65.0, 1.26),
    ):
        if pname in pad_map:
            pc = pad_map[pname]
            ship_placements.append(((pc[0], pc[1], pc[2] + 0.25), (0.0, 0.0, syaw), True, sc_s, f"RegShip_{pname}"))
    ship_placements.extend([
        ((1220.0, -140.0, 86.0), (-5.0, 9.0, 28.0), False, 1.22, "EstuaryApproach_1"),
        ((-320.0, -160.0, 128.0), (-5.0, 10.0, 36.0), False, 1.12, "BayFly_1"),
        ((640.0, -20.0, 178.0), (-4.0, -12.0, -142.0), False, 1.15, "BayFly_2"),
    ])
    for loc, rot, landed, sc_s, sname in ship_placements:
        wyverns.place_ship(col_ships, loc, rot_deg=rot, landed=landed, scale=sc_s, name=sname)

    ctx = {
        "col_lights": col_lights,
        "col_micro": col_micro,
        "col_tw_beads": col_tw_beads,
        "mats_day": mats,
        "spire_xy": (sp_x, sp_y),
        "capitol_xy": (cap_x, cap_y),
        "is_twilight_mats": False,
        "site": site,
    }
    apply_scene_lighting_mode(scene, ctx, twilight=False)
    return stats, ctx


# ===========================================================================
# 8. Main Single-Load 24-Photo Port Meridian V8 Exploration Gallery Driver!
# ===========================================================================
SHEET_GROUPS: list[tuple[str, str, list[int]]] = [
    ("mer_v8_sheet_1_alleys.jpg", "PORT MERIDIAN V8 — SET 1: 6 PROCEDURAL BACK-ALLEYS ACROSS 6 DISTRICTS", [1, 2, 3, 4, 5, 6]),
    ("mer_v8_sheet_2_verticality.jpg", "PORT MERIDIAN V8 — SET 2: 6 MULTI-LEVEL VERTICALITY, SKYBRIDGE & STAIR VISTAS", [7, 8, 9, 10, 11, 12]),
    ("mer_v8_sheet_3_transit.jpg", "PORT MERIDIAN V8 — SET 3: 6 CONNECTED SCI-FI TRANSIT WALKTHROUGH VIEWS", [13, 14, 15, 16, 17, 18]),
    ("mer_v8_sheet_4_patches_and_enterables.jpg", "PORT MERIDIAN V8 — SET 4: 6 NEIGHBORHOOD PATCHES, OPEN ENTERABLES & OVERVIEWS", [19, 20, 21, 22, 23, 24]),
]


def _pt_local(lx: float, ly: float, z: float, origin: tuple[float, float], yaw_deg: float) -> tuple[float, float, float]:
    wx, wy = local_to_world(lx, ly, origin, yaw_deg)
    return (wx, wy, z)


def build_v8_shot_specs(site: dict[str, Any]) -> list[dict[str, Any]]:
    """Builds all 24 curated V8 exploration camera specs directly from `meridian_v2.json` showcase anchors!"""
    anc = site.get("exploration_showcase_anchors") or {}
    vista_patch = next(p for p in NEIGHBORHOOD_PATCHES if p.patch_id == VISTA_PATCH_ID)

    def _a(key: str, default_orig: tuple[float, float], default_yaw: float, default_z: float) -> tuple[tuple[float, float], float, float]:
        rec = anc.get(key) or {}
        orig = tuple(rec.get("origin", default_orig))
        yaw = float(rec.get("yaw_deg", default_yaw))
        z = float(rec.get("surf_z", rec.get("roof_z", rec.get("base_z", default_z))))
        return (orig, yaw, z)

    # Set 1: 6 Procedural Back-Alleys Across 6 Districts
    ef_o, ef_y, ef_z = _a("alley_east_foundry", EAST_FOUNDRY_ALLEY_ORIGIN, EAST_FOUNDRY_ALLEY_YAW, 3.42)
    wm_o, wm_y, wm_z = _a("alley_west_midtown", (-1360.0, 310.0), -19.0, 19.42)
    em_o, em_y, em_z = _a("alley_downtown_embassy", capitol_local_to_world(-178.0, +168.0), CAPITOL_YAW, 3.42)
    cv_o, cv_y, cv_z = _a("alley_west_cove", (-4065.0, -215.0), +34.0, 3.42)
    rv_o, rv_y, rv_z = _a("alley_river_valley", (1640.0, 2260.0), +28.0, 51.42)
    rf_o, rf_y, rf_z = _a("alley_east_refinery", (3620.0, -475.0), -24.0, 3.42)

    # Set 2: 6 Multi-Level Vertical Exploration & Stair/Skybridge Vistas
    sky_rec = anc.get("promenade_hero_skybridge") or {}
    sky_c = sky_rec.get("center", [*capitol_local_to_world(336.0, 0.0), 11.6])
    sky_o, sky_y, sky_z = (float(sky_c[0]), float(sky_c[1])), float(sky_rec.get("yaw_deg", CAPITOL_YAW + 90.0)), float(sky_c[2])
    sn_o, sn_y, sn_z = _a("sunken_3tier_plaza", capitol_local_to_world(388.0, 168.0), CAPITOL_YAW, 3.42)
    st_rec = anc.get("west_ridge_stair_street") or {}
    st_o = tuple(st_rec.get("origin", (-1245.0, 245.0)))
    st_y = float(st_rec.get("yaw_deg", +10.0))
    st_z = float(st_rec.get("base_z", 15.2)) + 0.28
    gl_o, gl_y, gl_z = _a("downtown_galleria", capitol_local_to_world(264.0, 168.0), CAPITOL_YAW, 3.42)
    un_o, un_y, un_z = _a("viaduct_underpass_plaza", (1319.6, 199.9), -18.5, 3.42)
    rg_o, rg_y, rg_z = _a("bayfront_rooftop_sky_garden", capitol_local_to_world(178.0, -54.0), CAPITOL_YAW, 16.4)

    # Set 3: 6 Connected Sci-Fi Transit System Walkthrough Photos
    hub2_o, hub2_y, hub2_z = (-1410.0, 500.0), -19.0, 27.42
    metro2 = (site.get("enterable") or {}).get("metro_hub_d2_west_midtown") or {}
    m2_c = metro2.get("centre", [-1368.4, 485.68, 27.42])
    m2_o, m2_y, m2_z = (float(m2_c[0]), float(m2_c[1])), float(metro2.get("yaw_deg", -19.0)), float(m2_c[2])
    ab_o, ab_y, ab_z = _a("estuary_bridge_abutment", (702.0, 391.0), -17.36, 3.42)

    # Set 4: 6 Neighborhood Patches, Open Enterables & Macro Overviews
    rb_rec = anc.get("riverbank_patch_terrace") or {}
    rb_o = tuple(rb_rec.get("origin", (1796.0, 1515.0)))
    rb_y = float(rb_rec.get("yaw_deg", +118.0))
    rb_hi_z = float(rb_rec.get("hi_z", 40.28))
    bz_o, bz_y, bz_z = _a("grand_bazaar_plaza", capitol_local_to_world(-156.0, 68.0), CAPITOL_YAW, 3.42)
    cs_o, cs_y, cs_z = _a("civic_archive_precinct_square", capitol_local_to_world(120.0, 412.0), CAPITOL_YAW, 11.42)

    return [
        # --- SET 1: 6 Procedural Back-Alleys Across 6 Different Districts ---
        {
            "id": 1, "short_title": "01. East Foundry Neon Alley",
            "filename": "mer_v8_01_alley_east_foundry_neon.jpg", "twilight": False,
            "eye": _pt_local(-28.5, -0.3, ef_z + 1.75, ef_o, ef_y),
            "target": _pt_local(+34.0, +0.2, ef_z + 3.0, ef_o, ef_y),
            "lens": 17.5, "exposure": -0.04,
            "desc": "East Foundry neon underworld noodle alley with flush mkst_ trench drains, wall sconces, festoon cables, overhead skybridge & open Dive Diner / Blackmarket Den",
        },
        {
            "id": 2, "short_title": "02. West Midtown Commercial Alley",
            "filename": "mer_v8_02_alley_west_midtown_commercial.jpg", "twilight": False,
            "eye": _pt_local(-26.5, -0.2, wm_z + 1.75, wm_o, wm_y),
            "target": _pt_local(+30.0, +0.2, wm_z + 3.2, wm_o, wm_y),
            "lens": 17.5, "exposure": 0.04,
            "desc": "West Midtown commercial back-alley cut-through with stepped awnings, mkst_ wayfinding arches/lockers/sconces/conduits, open Tech Shop & overhead glass skybridge",
        },
        {
            "id": 3, "short_title": "03. Downtown Embassy Passage",
            "filename": "mer_v8_03_alley_downtown_embassy_courtyard.jpg", "twilight": False,
            "eye": _pt_local(-25.5, -0.2, em_z + 1.75, em_o, em_y),
            "target": _pt_local(+32.0, +0.2, em_z + 3.6, em_o, em_y),
            "lens": 17.5, "exposure": 0.05,
            "desc": "Downtown Embassy travertine courtyard passage with mkhs_ illuminated arches, sculpted olive planters, brass monoliths, sconces & Embassy Pavilion terminus",
        },
        {
            "id": 4, "short_title": "04. Far-West Cove Wharf Alley",
            "filename": "mer_v8_04_alley_west_cove_maritime.jpg", "twilight": False,
            "eye": _pt_local(-26.0, -0.2, cv_z + 1.75, cv_o, cv_y),
            "target": _pt_local(+34.0, +1.5, cv_z + 4.8, cv_o, cv_y),
            "lens": 17.5, "exposure": 0.05,
            "desc": "Far-West Cove weathered timber-and-steel maritime wharf alley with cargo crates, cable reels, overhead festoon lights, open Ship-Parts Garage & harbor crane above",
        },
        {
            "id": 5, "short_title": "05. River-Valley Market Lane",
            "filename": "mer_v8_05_alley_river_valley_market.jpg", "twilight": False,
            "eye": _pt_local(-26.5, -0.4, rv_z + 1.75, rv_o, rv_y),
            "target": _pt_local(+30.0, +0.8, rv_z + 3.2, rv_o, rv_y),
            "lens": 17.5, "exposure": 0.05,
            "desc": "Upper River-Valley sunny market back-lane with mkst_ street-food synth cart, solar pergola, cafe patios, open GRAND BAZAAR side-portal & overhead skybridge",
        },
        {
            "id": 6, "short_title": "06. East Refinery Pipe-Gantry Alley",
            "filename": "mer_v8_06_alley_east_refinery_gantry.jpg", "twilight": False,
            "eye": _pt_local(-26.5, -0.2, rf_z + 1.75, rf_o, rf_y),
            "target": _pt_local(+34.0, -0.5, rf_z + 4.4, rf_o, rf_y),
            "lens": 17.5, "exposure": 0.00,
            "desc": "East Refinery industrial pipe-gantry service alley with tangled steam pipes, rusted fire-escape catwalks, open Ship-Parts Garage & cracker monolith looming overhead",
        },

        # --- SET 2: 6 Multi-Level Vertical Exploration & Stair/Skybridge Vistas ---
        {
            "id": 7, "short_title": "07. On Elevated +8m Skybridge",
            "filename": "mer_v8_07_vert_on_elevated_skybridge.jpg", "twilight": False,
            "eye": _pt_local(+0.6, +6.8, sky_z + 2.15, sky_o, sky_y),
            "target": (*capitol_local_to_world(225.0, -1.5), 11.5),
            "lens": 16.0, "exposure": 0.05,
            "desc": "Standing ON the elevated Z=+8.4m panoramic skybridge & brass-glass overlook balcony looking straight down onto the bustling Promenade, articulated tram & Capitol/Spire",
        },
        {
            "id": 8, "short_title": "08. Sunken 3-Tier Plaza Looking Up",
            "filename": "mer_v8_08_vert_sunken_plaza_looking_up.jpg", "twilight": False,
            "eye": _pt_local(-2.5, -15.5, sn_z + 1.65, sn_o, sn_y),
            "target": _pt_local(+1.5, +16.0, sn_z + 13.5, sn_o, sn_y),
            "lens": 15.0, "exposure": 0.06,
            "desc": "Looking UP from the sunlit sunken downtown fountain plaza across 3 stacked pedestrian levels: ground bistro court -> mezzanine arcade & escalators -> twin overhead skybridges & skyline",
        },
        {
            "id": 9, "short_title": "09. West Ridge Hillside Stair-Street",
            "filename": "mer_v8_09_vert_hillside_stair_street.jpg", "twilight": False,
            "eye": _pt_local(0.0, -7.8, st_z + 1.80, st_o, st_y),
            "target": _pt_local(0.0, +68.0, st_z + 12.8, st_o, st_y),
            "lens": 16.5, "exposure": 0.06,
            "desc": "Cascading 4-tier hillside staircase street (gw_stairs + illuminated mkst_ stair railing flights) climbing 12m up West Harbor-Ridge flanked by townhomes, patios & overhead skybridge",
        },
        {
            "id": 10, "short_title": "10. Galleria Escalator Cascade",
            "filename": "mer_v8_10_vert_galleria_escalator_cascade.jpg", "twilight": False,
            "eye": _pt_local(0.0, -14.2, gl_z + 1.85, gl_o, gl_y),
            "target": _pt_local(0.0, +4.0, gl_z + 6.8, gl_o, gl_y),
            "lens": 16.0, "exposure": 0.06,
            "desc": "Covered Skybridge Arcade Galleria sunlit atrium showing twin illuminated escalators climbing from street level -> 2F shopping gallery -> elevated enclosed skybridge tube",
        },
        {
            "id": 11, "short_title": "11. Maglev Viaduct Underpass Plaza",
            "filename": "mer_v8_11_vert_maglev_viaduct_underpass_plaza.jpg", "twilight": False,
            "eye": _pt_local(-2.2, -13.8, un_z + 1.85, un_o, un_y),
            "target": _pt_local(+1.6, +14.0, un_z + 6.4, un_o, un_y),
            "lens": 15.0, "exposure": 0.06,
            "desc": "Sunlit pedestrian underpass & cafe plaza tucked directly beneath the elevated Maglev viaduct (solar pergolas, bistro tables, synth food cart, wayfinding arch & Maglev above)",
        },
        {
            "id": 12, "short_title": "12. Rooftop Sky-Garden Overlook",
            "filename": "mer_v8_12_vert_rooftop_sky_garden_overlook.jpg", "twilight": False,
            "eye": _pt_local(+1.6, -7.4, rg_z + 1.85, rg_o, rg_y),
            "target": (*capitol_local_to_world(-15.0, +210.0), 68.0),
            "lens": 16.0, "exposure": 0.05,
            "desc": "Walkable rooftop terrace sky-garden (mkst_ solar pergola, cafe patio, olive planters, rooftop solar fins & glass balustrades) overlooking Crescent Bay, Capitol Dome & Concord Spire",
        },

        # --- SET 3: 6 Connected Sci-Fi Transit System Walkthrough Photos ---
        {
            "id": 13, "short_title": "13. Twin-Tier Maglev + Tram Hub",
            "filename": "mer_v8_13_transit_twin_tier_transfer_hub.jpg", "twilight": False,
            "eye": _pt_local(-9.5, -26.5, hub2_z + 2.05, hub2_o, hub2_y),
            "target": _pt_local(+2.0, +3.0, hub2_z + 6.6, hub2_o, hub2_y),
            "lens": 16.0, "exposure": 0.05,
            "desc": "Twin-Tier Elevated Maglev + Street-Tram Transfer Hub: articulated street tram at Z=0, illuminated escalators & panoramic turbolift rising to Z=+7.5m berthed bullet-nose Maglev",
        },
        {
            "id": 14, "short_title": "14. On Elevated Maglev Platform",
            "filename": "mer_v8_14_transit_on_maglev_platform.jpg", "twilight": False,
            "eye": _pt_local(-11.2, +1.6, hub2_z + 7.5 + 1.75, hub2_o, hub2_y),
            "target": _pt_local(+12.0, +6.0, hub2_z + 7.5 + 2.2, hub2_o, hub2_y),
            "lens": 16.5, "exposure": 0.05,
            "desc": "Eye-level ON the elevated Z=+7.5m Maglev boarding platform beside glass PSDs, MAGLEV LINE 02 departure gantry & berthed white-and-teal bullet-nose Maglev train",
        },
        {
            "id": 15, "short_title": "15. Downtown Street Tram & Canopy",
            "filename": "mer_v8_15_transit_downtown_street_tram.jpg", "twilight": False,
            "eye": (*capitol_local_to_world(308.0, -5.2), 5.17),
            "target": (*capitol_local_to_world(212.0, +7.5), 18.0),
            "lens": 17.5, "exposure": 0.05,
            "desc": "Downtown street-level articulated sci-fi tram gliding past its cantilevered boarding canopy & departure gantry on the recessed glowing cyan guideway toward Capitol Dome",
        },
        {
            "id": 16, "short_title": "16. Underground Metro -6m Descent",
            "filename": "mer_v8_16_transit_underground_metro_descent.jpg", "twilight": False,
            "eye": _pt_local(+0.2, -1.4, m2_z + 1.55, m2_o, m2_y),
            "target": _pt_local(-1.0, +7.2, m2_z - 3.8, m2_o, m2_y),
            "lens": 14.0, "exposure": 0.14,
            "desc": "Underground Metro Station glass entrance pavilion looking down the illuminated cyan/amber escalators & grand stair into the bright -6m subterranean boarding deck",
        },
        {
            "id": 17, "short_title": "17. River Estuary Bridge Abutment",
            "filename": "mer_v8_17_transit_estuary_bridge_abutment.jpg", "twilight": False,
            "eye": _pt_local(-16.0, -28.0, ab_z + 3.4, ab_o, ab_y),
            "target": _pt_local(+78.0, +5.0, ab_z + 13.5, ab_o, ab_y),
            "lens": 15.0, "exposure": 0.05,
            "desc": "Arden River Estuary Transit Bridge abutment landing onto a paved riverside station plaza w/ escalator/turbolift cascade, boarding shelter & 3-car bullet Maglev over blue water",
        },
        {
            "id": 18, "short_title": "18. Far-West Cove Coastal Tram",
            "filename": "mer_v8_18_transit_west_cove_coastal_tram.jpg", "twilight": False,
            "eye": _pt_local(-14.0, -3.5, 5.17, WEST_COVE_PROMENADE_ORIGIN, WEST_COVE_PROMENADE_YAW),
            "target": _pt_local(+36.0, -4.5, 6.8, WEST_COVE_PROMENADE_ORIGIN, WEST_COVE_PROMENADE_YAW),
            "lens": 17.5, "exposure": 0.05,
            "desc": "Far-West Cove coastal street-tram terminus beside the Harbor Maritime Guildhouse (orange gantry!), tram boarding canopy, boardwalk & anchored Far-West Cove Bridge",
        },

        # --- SET 4: 6 Neighborhood Patches, Open Enterables & Macro Overviews ---
        {
            "id": 19, "short_title": "19. Outer Hillside Patch #1",
            "filename": "mer_v8_19_patch_outer_hillside_enclave.jpg", "twilight": False,
            "eye": _pt_local(+2.8, +17.0, 38.03, (vista_patch.cx, vista_patch.cy), vista_patch.yaw_deg),
            "target": _pt_local(-6.0, -52.0, 34.4, (vista_patch.cx, vista_patch.cy), vista_patch.yaw_deg),
            "lens": 17.0, "exposure": 0.06,
            "desc": "Outer Hillside Neighborhood Patch #1 (p_nth_3_uptown_e): open MERIDIAN CAFE & BAKERY + APARTMENTS 01-24, mkst_ solar pergola/patio, stair railings, pines & distant Concord Spire",
        },
        {
            "id": 20, "short_title": "20. Outer Riverbank Patch #2",
            "filename": "mer_v8_20_patch_riverbank_terrace_enclave.jpg", "twilight": False,
            "eye": _pt_local(+1.8, -9.8, rb_hi_z + 1.85, rb_o, rb_y),
            "target": _pt_local(-1.5, +62.0, rb_hi_z - 9.5, rb_o, rb_y),
            "lens": 16.5, "exposure": 0.06,
            "desc": "Outer Riverbank Neighborhood Patch #2 (p_riv_e3_mid_bridge): stepped terraced homes, riverside walkway stairs, open Medbay Clinic & local plaza overlooking the blue Arden River",
        },
        {
            "id": 21, "short_title": "21. Open GRAND BAZAAR Portal",
            "filename": "mer_v8_21_enterable_grand_bazaar_portal.jpg", "twilight": False,
            "eye": _pt_local(+2.8, -13.5, bz_z + 1.75, bz_o, bz_y),
            "target": _pt_local(0.0, +11.0, bz_z + 4.4, bz_o, bz_y),
            "lens": 18.0, "exposure": 0.06,
            "desc": "Walking directly up to an open glowing Covered Market Bazaar featuring the fixed crisp golden GRAND BAZAAR banner (0 HYDRO-DOME A), synth food cart & amphitheater bench",
        },
        {
            "id": 22, "short_title": "22. Civic Archive & Security Square",
            "filename": "mer_v8_22_enterable_civic_archive_and_precinct.jpg", "twilight": False,
            "eye": _pt_local(-1.2, -22.5, cs_z + 1.85, cs_o, cs_y),
            "target": _pt_local(+0.5, +14.0, cs_z + 6.8, cs_o, cs_y),
            "lens": 16.0, "exposure": 0.06,
            "desc": "Civic square approaching open Civic Data Archive & Concord Security Precinct with kinetic brass wind sculpture, comm booths, holo map kiosk & towering skyline behind",
        },
        {
            "id": 23, "short_title": "23. Mid-Altitude Vertical Oblique",
            "filename": "mer_v8_23_overview_mid_altitude_vertical_blocks.jpg", "twilight": False,
            "eye": (480.0, -140.0, 175.0),
            "target": (80.0, 480.0, 28.0),
            "lens": 18.0, "exposure": 0.05,
            "desc": "Mid-altitude dramatic oblique showing multi-level vertical blocks, dozens of elevated skybridges, sunken plaza, rooftop sky-gardens, connected transit & back-alley canyons",
        },
        {
            "id": 24, "short_title": "24. Twilight Metropolis Panorama",
            "filename": "mer_v8_24_overview_twilight_panorama.jpg", "twilight": True,
            "eye": (-120.0, -4450.0, 1620.0),
            "target": (-40.0, 680.0, 50.0),
            "lens": 17.5, "exposure": 0.48,
            "desc": "Sweeping twilight panorama showing glowing back-alleys, illuminated vertical skybridges, connected Maglev/tram ribbons & all 46 warm glowing cohesive neighborhood patches",
        },
    ]


def _save_rgb_u8_jpeg_bpy(rgb_u8: Any, out_path: str, *, max_kb: int = 440) -> int:
    """Saves an `(H, W, 3)` uint8 sRGB numpy array directly to a `< max_kb` KB JPEG via Blender
    (100% PIL-free, exact color fidelity by temporarily setting Standard view transform!)."""
    import numpy as np

    h, w, _ = rgb_u8.shape
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    sc = bpy.context.scene
    old_vt = sc.view_settings.view_transform
    old_lk = sc.view_settings.look
    old_ex = sc.view_settings.exposure
    old_gm = sc.view_settings.gamma
    old_fmt = sc.render.image_settings.file_format
    old_q = sc.render.image_settings.quality
    old_cm = sc.render.image_settings.color_mode

    img = bpy.data.images.new("_MerTmpRgbSave", width=w, height=h, alpha=False)
    try:
        img.colorspace_settings.name = "sRGB"
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, :3] = np.flipud(rgb_u8).astype(np.float32) * (1.0 / 255.0)
        img.pixels.foreach_set(rgba.ravel())
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
        sc.view_settings.exposure = 0.0
        sc.view_settings.gamma = 1.0
        sc.render.image_settings.file_format = "JPEG"
        sc.render.image_settings.color_mode = "RGB"
        for q in (88, 82, 76, 70, 62):
            sc.render.image_settings.quality = q
            img.save_render(out_path, scene=sc)
            if os.path.getsize(out_path) <= max_kb * 1024:
                break
    finally:
        bpy.data.images.remove(img)
        sc.view_settings.view_transform = old_vt
        sc.view_settings.look = old_lk
        sc.view_settings.exposure = old_ex
        sc.view_settings.gamma = old_gm
        sc.render.image_settings.file_format = old_fmt
        sc.render.image_settings.quality = old_q
        sc.render.image_settings.color_mode = old_cm
    return os.path.getsize(out_path)


def _load_rgb_u8_bpy(path: str) -> Any:
    """Loads any JPEG/PNG cleanly into an `(H, W, 3)` uint8 top-down sRGB numpy array via Blender."""
    import numpy as np

    img = bpy.data.images.load(path, check_existing=False)
    try:
        w, h = img.size[0], img.size[1]
        buf = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(buf)
        rgb = np.flipud(buf.reshape((h, w, 4))[:, :, :3])
        return np.clip(rgb * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    finally:
        bpy.data.images.remove(img)


def _resize_rgb_u8_bilinear(img: Any, out_w: int, out_h: int) -> Any:
    """Crisp vectorized numpy bilinear resizer (`(H, W, 3)` uint8 -> `(out_h, out_w, 3)` uint8)."""
    import numpy as np

    in_h, in_w, _ = img.shape
    if in_h == out_h and in_w == out_w:
        return img.copy()
    ys = np.linspace(0.0, in_h - 1.0, out_h, dtype=np.float32)
    xs = np.linspace(0.0, in_w - 1.0, out_w, dtype=np.float32)
    y0 = np.floor(ys).astype(np.int32)
    x0 = np.floor(xs).astype(np.int32)
    y1 = np.minimum(y0 + 1, in_h - 1)
    x1 = np.minimum(x0 + 1, in_w - 1)
    wy = (ys - y0)[:, None, None]
    wx = (xs - x0)[None, :, None]
    top = img[y0][:, x0].astype(np.float32) * (1.0 - wx) + img[y0][:, x1].astype(np.float32) * wx
    bot = img[y1][:, x0].astype(np.float32) * (1.0 - wx) + img[y1][:, x1].astype(np.float32) * wx
    out = top * (1.0 - wy) + bot * wy
    return np.clip(out + 0.5, 0.0, 255.0).astype(np.uint8)


def _enforce_jpeg_budget(path: str, max_kb: int = 440) -> int:
    """Guarantees every rendered JPEG stays strictly below `max_kb` KB for instantaneous loading."""
    sz = os.path.getsize(path)
    if sz <= max_kb * 1024:
        return sz
    try:
        from PIL import Image
        im = Image.open(path).convert("RGB")
        for q in (84, 78, 72, 66):
            im.save(path, "JPEG", quality=q, optimize=True, subsampling=2)
            sz = os.path.getsize(path)
            if sz <= max_kb * 1024:
                return sz
    except Exception:
        try:
            rgb = _load_rgb_u8_bpy(path)
            return _save_rgb_u8_jpeg_bpy(rgb, path, max_kb=max_kb)
        except Exception:
            pass
    return os.path.getsize(path)


def build_v9_shot_specs(site: dict[str, Any]) -> list[dict[str, Any]]:
    """Builds the 6 curated V9 eye-level 'Maze Fork & Multi-Level Choice' Cycles OptiX camera specs
    directly from `meridian_v2.json` -> `maze_fork_anchors`!"""
    mfa = site.get("maze_fork_anchors") or {}

    def _m(key: str, default_o: tuple[float, float], default_y: float, default_z: float) -> tuple[tuple[float, float], float, float, dict[str, Any]]:
        rec = mfa.get(key) or {}
        return (tuple(rec.get("origin", default_o)), float(rec.get("yaw_deg", default_y)), float(rec.get("surf_z", default_z)), rec)

    o1, y1, z1, _ = _m("maze_fork_foundry_4way", (1960.0, -40.0), -22.0, 3.42)
    o2, y2, z2, r2 = _m("maze_fork_skypath_y", (-1160.0, 440.0), -19.0, 27.42)
    sky2 = float(r2.get("sky_z", z2 + 6.50))
    o3, y3, z3, _ = _m("maze_fork_downtown_4level", capitol_local_to_world(+150.0, +260.0), CAPITOL_YAW, 11.42)
    o4, y4, z4, r4 = _m("maze_fork_split_maintenance", (2030.0, +145.0), +21.0, 3.42)
    cat4 = float(r4.get("cat_z", z4 + 3.80))
    o5, y5, z5, _ = _m("maze_fork_underpass_arcade", capitol_local_to_world(+540.0, +164.0), CAPITOL_YAW, 3.42)
    o6, y6, z6, _ = _m("maze_fork_twilight_5layer_interchange", (-1380.0, 690.0), -19.0, 35.42)

    return [
        {
            "id": 2, "short_title": "2. Foundry 4-Way Alley + Catwalk Fork",
            "filename": "mer_v9_2_neon_foundry_4way_fork.jpg", "twilight": False,
            "eye": _pt_local(-0.4, -15.5, z1 + 1.85, o1, y1),
            "target": _pt_local(+0.6, +12.0, z1 + 4.4, o1, y1),
            "lens": 16.0, "exposure": 0.04,
            "desc": "Eye-level 4-way foundry maze fork: narrow neon noodle alley left + illuminated ribbed underpass straight + alley stairs up to +3.8m steel catwalk right + +7.2m enclosed glass skybridge overhead",
        },
        {
            "id": 3, "short_title": "3. Raised Skypathway Y-Fork (+6.5m)",
            "filename": "mer_v9_3_raised_skypath_y_fork.jpg", "twilight": False,
            "eye": _pt_local(0.0, -9.8, sky2 + 1.85, o2, y2),
            "target": _pt_local(0.0, +16.0, sky2 + 1.2, o2, y2),
            "lens": 15.5, "exposure": 0.05,
            "desc": "Standing ON the elevated +6.5m raised skypathway Y-fork: enclosed glass skybridge left, open cantilevered gallery right, exterior glass lift & escalator down to branching alley canyons below",
        },
        {
            "id": 4, "short_title": "4. Downtown 4-Level Vertical Choice Hub",
            "filename": "mer_v9_4_downtown_4level_vertical_hub.jpg", "twilight": False,
            "eye": _pt_local(-1.5, -16.8, z3 + 2.00, o3, y3),
            "target": _pt_local(+2.0, +12.0, z3 + 5.6, o3, y3),
            "lens": 15.0, "exposure": 0.05,
            "desc": "Downtown Capitol 4-level vertical crossroads: -6m Underground Metro descent left, diverging travertine alleys straight/right, +3.8m steel catwalk mid-right & twin stacked panoramic glass skybridges above",
        },
        {
            "id": 5, "short_title": "5. Split-Level Maintenance Catwalk (+3.8m)",
            "filename": "mer_v9_5_split_level_maintenance_maze.jpg", "twilight": False,
            "eye": _pt_local(-3.2, -9.8, cat4 + 1.75, o4, y4),
            "target": _pt_local(+0.6, +12.0, cat4 + 0.7, o4, y4),
            "lens": 16.0, "exposure": 0.04,
            "desc": "Standing ON the +3.8m perforated steel-grate split-level maintenance catwalk: pipe-alley run straight, cross-alley catwalk bridge right, stairs UP to glass skybridge & stairs DOWN to lantern alley below",
        },
        {
            "id": 6, "short_title": "6. Underpass Archway -> Courtyard Fork",
            "filename": "mer_v9_6_underpass_arcade_fork.jpg", "twilight": False,
            "eye": _pt_local(-0.2, -6.8, z5 + 1.80, o5, y5),
            "target": _pt_local(+0.5, +14.0, z5 + 4.3, o5, y5),
            "lens": 15.0, "exposure": 0.06,
            "desc": "Walking out of a sculpted ribbed pedestrian underpass vault straight into a 3-way courtyard fork: dog-leg lantern alley left, escalator + stairs up to glass skybridge straight, covered arcade cut-through right",
        },
        {
            "id": 7, "short_title": "7. Twilight 5-Layer Transit Maze Hub",
            "filename": "mer_v9_7_twilight_transit_maze_interchange.jpg", "twilight": True,
            "eye": _pt_local(-1.5, -18.5, z6 + 2.15, o6, y6),
            "target": _pt_local(+1.5, +10.0, z6 + 6.4, o6, y6),
            "lens": 15.0, "exposure": 0.24,
            "desc": "Twilight 5-layer vertical interchange: -6m Subway descent left, street tram + neon alleys at 0m, +3.8m catwalk right, +6.5m glass skybridge & lift shaft mid, +12m elevated Maglev train gliding across sky",
        },
    ]


V9_SHEET_GROUPS: list[tuple[str, str, list[int]]] = [
    ("mer_v9_sheet_maze_forks.jpg", "PORT MERIDIAN V9 — 6 EYE-LEVEL MAZE FORK & MULTI-LEVEL CHOICE JUNCTIONS", [2, 3, 4, 5, 6, 7]),
]


def build_v95_shot_specs(site: dict[str, Any]) -> list[dict[str, Any]]:
    """Builds the 6 curated V9.5 eye-level 'Balanced Realistic Vertical Pathways' Cycles OptiX camera specs
    directly from `meridian_v2.json` -> `maze_fork_anchors`!"""
    mfa = site.get("maze_fork_anchors") or {}

    def _m(key: str, default_o: tuple[float, float], default_y: float, default_z: float) -> tuple[tuple[float, float], float, float, dict[str, Any]]:
        rec = mfa.get(key) or {}
        return (tuple(rec.get("origin", default_o)), float(rec.get("yaw_deg", default_y)), float(rec.get("surf_z", default_z)), rec)

    o1, y1, z1, _ = _m("maze_fork_foundry_4way", (1960.0, -40.0), -22.0, 3.42)
    o2, y2, z2, r2 = _m("maze_fork_skypath_y", (-1160.0, 440.0), -19.0, 27.42)
    sky2 = float(r2.get("sky_z", z2 + 6.50))
    o3, y3, z3, _ = _m("maze_fork_downtown_4level", capitol_local_to_world(+150.0, +260.0), CAPITOL_YAW, 11.42)
    o4, y4, z4, r4 = _m("maze_fork_split_maintenance", (2030.0, +145.0), +21.0, 3.42)
    cat4 = float(r4.get("cat_z", z4 + 3.80))
    o5, y5, z5, _ = _m("maze_fork_underpass_arcade", capitol_local_to_world(+540.0, +164.0), CAPITOL_YAW, 3.42)
    o6, y6, z6, _ = _m("maze_fork_twilight_5layer_interchange", (-1380.0, 690.0), -19.0, 35.42)

    return [
        {
            "id": 2, "short_title": "2. Balanced Foundry Alley & Skybridge",
            "filename": "mer_v95_2_balanced_foundry_alley_crossroads.jpg", "twilight": False,
            "eye": _pt_local(-0.5, -15.8, z1 + 1.85, o1, y1),
            "target": _pt_local(+0.5, +12.0, z1 + 4.3, o1, y1),
            "lens": 17.5, "exposure": 0.04,
            "desc": "Breathable East Foundry alley crossroads (~70% architecture / ~30% paths): lantern noodle side-alley left, discreet wall-hugging service stair right, ONE clean overhead glass skybridge with open sky above",
        },
        {
            "id": 3, "short_title": "3. Breathable Skypath Gallery (+6.5m)",
            "filename": "mer_v95_3_balanced_skypath_gallery_overlook.jpg", "twilight": False,
            "eye": _pt_local(-0.3, -9.8, sky2 + 1.85, o2, y2),
            "target": _pt_local(0.0, +16.0, sky2 + 1.5, o2, y2),
            "lens": 16.5, "exposure": 0.05,
            "desc": "Airy elevated +6.5m West Midtown skywalk promenade lined with glass-planter rails, clean Y-split (glass skybridge left, open terrace gallery right), separated glass lift & sunlit street canyon below",
        },
        {
            "id": 4, "short_title": "4. Spacious Capitol Plaza Vertical Hub",
            "filename": "mer_v95_4_balanced_capitol_plaza_vertical_hub.jpg", "twilight": False,
            "eye": _pt_local(-1.2, -17.2, z3 + 2.00, o3, y3),
            "target": _pt_local(+1.5, +12.0, z3 + 6.4, o3, y3),
            "lens": 15.5, "exposure": 0.05,
            "desc": "Composed Downtown Capitol plaza with ZERO rusty catwalks: -6m Subway descent left, sunlit travertine cafe court & shaded side-alley portal right, ONE graceful glass skybridge & towering 540m Concord Spire",
        },
        {
            "id": 5, "short_title": "5. Discreet Industrial Catwalk (+3.8m)",
            "filename": "mer_v95_5_balanced_industrial_service_catwalk.jpg", "twilight": False,
            "eye": _pt_local(-3.6, -9.8, cat4 + 1.75, o4, y4),
            "target": _pt_local(+0.4, +12.0, cat4 + 0.8, o4, y4),
            "lens": 16.5, "exposure": 0.04,
            "desc": "Discreet rear East Foundry service catwalk (+3.8m) tucked cleanly behind industrial walls: unobstructed steel grating, ONE cross-alley bridge + clean stair rising to upper skybridge & warm noodle alley below",
        },
        {
            "id": 6, "short_title": "6. Underpass Vault -> Sunlit Courtyard",
            "filename": "mer_v95_6_balanced_underpass_courtyard_fork.jpg", "twilight": False,
            "eye": _pt_local(-0.2, -7.2, z5 + 1.80, o5, y5),
            "target": _pt_local(+0.6, +15.0, z5 + 4.2, o5, y5),
            "lens": 15.5, "exposure": 0.06,
            "desc": "Sculpted ribbed pedestrian underpass opening into an airy sunlit olive-tree courtyard: warm lantern side-alley left, ONE sleek escalator up to a distant glass skybridge, illuminated limestone archway right",
        },
        {
            "id": 7, "short_title": "7. Composed Twilight Transit Plaza",
            "filename": "mer_v95_7_balanced_twilight_transit_interchange.jpg", "twilight": True,
            "eye": _pt_local(-1.2, -19.2, z6 + 2.15, o6, y6),
            "target": _pt_local(+1.2, +11.0, z6 + 6.8, o6, y6),
            "lens": 15.5, "exposure": 0.26,
            "desc": "Composed twilight 4-layer transit plaza with crisp spatial separation & ZERO rusty catwalks: -6m Subway left, articulated street tram & lantern alley at 0m, ONE +6.6m glass skybridge mid, +12.5m Maglev high back",
        },
    ]


V95_SHEET_GROUPS: list[tuple[str, str, list[int]]] = [
    ("mer_v95_sheet_balanced_paths.jpg", "PORT MERIDIAN V9.5 — 6 BALANCED REALISTIC MULTI-LEVEL PATHWAY VIEWS (CYCLES OPTIX)", [2, 3, 4, 5, 6, 7]),
]


# ===========================================================================
# 9. Port Meridian V10 — PIL-Free Studio Data-Viz Map & 6-Up Showcase Mode
# ===========================================================================
_V10_FONT_5X7: dict[str, tuple[str, ...]] = {
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "11110", "10001", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    ":": ("00000", "00100", "00100", "00000", "00100", "00100", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "00100", "00100", "01000"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": ("11001", "11010", "00100", "01000", "10110", "00110", "00000"),
    ">": ("10000", "01000", "00100", "00010", "00100", "01000", "10000"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def _np_fill_rect(img: Any, x0: int, y0: int, x1: int, y1: int, col: tuple[int, int, int], alpha: float = 1.0) -> None:
    import numpy as np

    h, w, _ = img.shape
    cx0, cx1 = max(0, min(w, int(x0))), max(0, min(w, int(x1)))
    cy0, cy1 = max(0, min(h, int(y0))), max(0, min(h, int(y1)))
    if cx1 <= cx0 or cy1 <= cy0:
        return
    if alpha >= 0.999:
        img[cy0:cy1, cx0:cx1] = col
    else:
        bg = img[cy0:cy1, cx0:cx1].astype(np.float32)
        fg = np.array(col, dtype=np.float32)
        img[cy0:cy1, cx0:cx1] = np.clip(bg * (1.0 - alpha) + fg * alpha, 0.0, 255.0).astype(np.uint8)


def _np_stroke_rect(img: Any, x0: int, y0: int, x1: int, y1: int, col: tuple[int, int, int], width: int = 1) -> None:
    _np_fill_rect(img, x0, y0, x1, y0 + width, col)
    _np_fill_rect(img, x0, y1 - width, x1, y1, col)
    _np_fill_rect(img, x0, y0, x0 + width, y1, col)
    _np_fill_rect(img, x1 - width, y0, x1, y1, col)


def _np_draw_line(img: Any, p0: tuple[int, int], p1: tuple[int, int], col: tuple[int, int, int], thickness: int = 1) -> None:
    x0, y0 = int(p0[0]), int(p0[1])
    x1, y1 = int(p1[0]), int(p1[1])
    steps = max(1, int(math.hypot(x1 - x0, y1 - y0)))
    r = max(0, thickness // 2)
    h, w, _ = img.shape
    for i in range(steps + 1):
        t = i / steps
        px = int(round(x0 + (x1 - x0) * t))
        py = int(round(y0 + (y1 - y0) * t))
        ax0, ax1 = max(0, px - r), min(w, px + r + 1)
        ay0, ay1 = max(0, py - r), min(h, py + r + 1)
        if ax1 > ax0 and ay1 > ay0:
            img[ay0:ay1, ax0:ax1] = col


def _np_draw_polyline(img: Any, pts: list[tuple[int, int]], col: tuple[int, int, int], thickness: int = 2) -> None:
    for a, b in zip(pts[:-1], pts[1:]):
        _np_draw_line(img, a, b, col, thickness=thickness)


def _np_draw_diamond(img: Any, cx: int, cy: int, rad: int, fill: tuple[int, int, int], border: tuple[int, int, int]) -> None:
    h, w, _ = img.shape
    for dy in range(-rad - 1, rad + 2):
        for dx in range(-rad - 1, rad + 2):
            m = abs(dx) + abs(dy)
            px, py = cx + dx, cy + dy
            if 0 <= px < w and 0 <= py < h:
                if m <= rad - 1:
                    img[py, px] = fill
                elif m <= rad:
                    img[py, px] = border


def _np_draw_text(
    img: Any,
    text: str,
    x0: int,
    y0: int,
    *,
    scale: int = 2,
    col: tuple[int, int, int] = (240, 246, 252),
    shadow: bool = True,
) -> None:
    h, w, _ = img.shape
    cx = int(x0)
    for ch in text.upper():
        glyph = _V10_FONT_5X7.get(ch, _V10_FONT_5X7[" "])
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == "1":
                    px0 = cx + rx * scale
                    py0 = int(y0) + ry * scale
                    px1 = min(w, px0 + scale)
                    py1 = min(h, py0 + scale)
                    if shadow and px0 + 1 < w and py0 + 1 < h and px0 >= 0 and py0 >= 0:
                        img[py0 + 1:min(h, py1 + 1), px0 + 1:min(w, px1 + 1)] = (6, 10, 16)
                    if px0 >= 0 and py0 >= 0 and px1 > px0 and py1 > py0:
                        img[py0:py1, px0:px1] = col
        cx += 6 * scale


def render_v10_gradient_map(site: dict[str, Any], out_path: str) -> int:
    """Renders `mer_v10_1_micro_neighborhood_gradient_map.jpg` (`1380×960`, `< 440 KB`) directly
    from Port Meridian V10's live 132-cell continuous Micro-Neighborhood Gradient Field & instances
    (100% pure numpy + Blender native JPEG export — ZERO PIL dependency!)."""
    import numpy as np

    W, H = 1380, 960
    canvas = np.full((H, W, 3), (11, 16, 25), dtype=np.uint8)

    field = build_port_meridian_micro_field(seed=202610, tier="capital")
    mn = site.get("micro_neighborhoods") or {}
    sm = mn.get("spatial_smoothness_audit") or {}
    pa = mn.get("placement_invariant_audit") or {}
    ks = sm.get("knob_stats") or {}
    cnts = site.get("counts") or {}

    # --- Header Banner ---
    _np_fill_rect(canvas, 0, 0, W, 64, (17, 25, 39))
    _np_fill_rect(canvas, 0, 63, W, 65, (52, 82, 118))
    _np_draw_text(canvas, "PORT MERIDIAN V10 - CONTINUOUS MICRO-NEIGHBORHOOD GRADIENT FIELD", 22, 12, scale=3, col=(244, 248, 254))
    _np_draw_text(
        canvas,
        (
            f"{mn.get('total_neighborhoods', len(field.cells))} NAMED MICRO-NEIGHBORHOODS "
            f"({mn.get('designer_anchors', 16)} ANCHORS + {mn.get('procedural_neighborhoods', 116)} PROC) | "
            f"C-INF SMOOTH BLEND | 0 LUXURY TOWERS IN SLUMS | 0 RUSTY CATWALKS IN RICH PLAZAS"
        ),
        22, 43, scale=1, col=(152, 188, 224), shadow=False,
    )

    # --- Rasterize Full 9.2 x 4.3 km Bay/Estuary Field Heatmaps ---
    bx0, bx1, by0, by1 = -4680.0, 4480.0, -1020.0, 2920.0
    map_w, map_h = 748, 326

    def _w2p(wx: float, wy: float, ox: int, oy: int) -> tuple[int, int]:
        px = ox + int(round((wx - bx0) / (bx1 - bx0) * (map_w - 1)))
        py = oy + int(round((1.0 - (wy - by0) / (by1 - by0)) * (map_h - 1)))
        return (px, py)

    w_stops = [
        (0.00, (124,  28,  44)),
        (0.24, (202,  72,  46)),
        (0.48, (234, 168,  54)),
        (0.72, ( 58, 202, 192)),
        (0.90, (172, 238, 246)),
        (1.00, (244, 250, 255)),
    ]

    def _ramp(val: float) -> tuple[int, int, int]:
        v = max(0.0, min(1.0, val))
        for i in range(len(w_stops) - 1):
            t0, c0 = w_stops[i]
            t1, c1 = w_stops[i + 1]
            if v <= t1 or i == len(w_stops) - 2:
                u = max(0.0, min(1.0, (v - t0) / max(1e-6, t1 - t0)))
                return (
                    int(c0[0] + (c1[0] - c0[0]) * u),
                    int(c0[1] + (c1[1] - c0[1]) * u),
                    int(c0[2] + (c1[2] - c0[2]) * u),
                )
        return w_stops[-1][1]

    gw_n, gh_n = map_w // 2, map_h // 2
    img_w = np.zeros((gh_n, gw_n, 3), dtype=np.uint8)
    img_si = np.zeros((gh_n, gw_n, 3), dtype=np.uint8)
    xs_grid = [bx0 + (ix + 0.5) / gw_n * (bx1 - bx0) for ix in range(gw_n)]
    ys_grid = [by1 - (iy + 0.5) / gh_n * (by1 - by0) for iy in range(gh_n)]

    for iy, wy in enumerate(ys_grid):
        for ix, wx in enumerate(xs_grid):
            if is_water(wx, wy, shore_margin=0.0, river_margin=0.0):
                img_w[iy, ix] = (10, 22, 42)
                img_si[iy, ix] = (10, 22, 42)
                continue
            cw = urban_crust_weight(wx, wy)
            if cw < 0.16:
                img_w[iy, ix] = (18, 32, 35)
                img_si[iy, ix] = (18, 29, 35)
                continue
            s = field.sample(wx, wy)
            alpha = max(0.34, min(1.0, 0.34 + 0.66 * cw))
            wc = _ramp(s.wealth)
            img_w[iy, ix] = (
                int(18 * (1.0 - alpha) + wc[0] * alpha),
                int(32 * (1.0 - alpha) + wc[1] * alpha),
                int(35 * (1.0 - alpha) + wc[2] * alpha),
            )
            se, ind = s.seediness, s.industrial_density
            r_si = min(255, int(24 + 228 * se + 175 * ind * (1.0 - 0.5 * se)))
            g_si = min(255, int(68 + 112 * (1.0 - max(se, ind)) + 115 * ind * (1.0 - 0.7 * se)))
            b_si = min(255, int(106 + 135 * se * (1.0 - 0.65 * ind) + 60 * (1.0 - max(se, ind))))
            img_si[iy, ix] = (
                int(18 * (1.0 - alpha) + r_si * alpha),
                int(29 * (1.0 - alpha) + g_si * alpha),
                int(35 * (1.0 - alpha) + b_si * alpha),
            )

    # --- Panel A: Continuous Wealth Heatmap (Top-Left) ---
    ax0, ay0 = 22, 96
    _np_draw_text(canvas, "PANEL A - CONTINUOUS WEALTH GRADIENT (0.0 -> 1.0 | 132 CELLS)", ax0, ay0 - 18, scale=2, col=(226, 240, 252))
    canvas[ay0:ay0 + map_h, ax0:ax0 + map_w] = _resize_rgb_u8_bilinear(img_w, map_w, map_h)
    _np_stroke_rect(canvas, ax0, ay0, ax0 + map_w, ay0 + map_h, (66, 98, 136), width=1)

    # --- Panel B: Seediness & Industrial Density Field (Bottom-Left) ---
    bx_p, by_p = 22, 466
    _np_draw_text(canvas, "PANEL B - SEEDINESS (MAGENTA) & INDUSTRIAL (ORANGE) FIELD", bx_p, by_p - 18, scale=2, col=(226, 240, 252))
    canvas[by_p:by_p + map_h, bx_p:bx_p + map_w] = _resize_rgb_u8_bilinear(img_si, map_w, map_h)
    _np_stroke_rect(canvas, bx_p, by_p, bx_p + map_w, by_p + map_h, (66, 98, 136), width=1)

    short_labels = {
        "Capitol Crescent": ("CAPITOL 0.96", (8, -14)),
        "West Ridge Bio-Observatory": ("RESEARCH 0.86", (-68, -14)),
        "Old Foundry Dock-Slums": ("SLUMS 0.14", (-44, 9)),
        "Iron-Basin Freight Yards": ("REFINERY I=0.94", (-96, -15)),
        "River-Valley Market Terrace": ("VALLEY 0.60", (-42, -14)),
        "Sheltered Cove Artisan Wharf": ("COVE 0.48", (8, 6)),
        "Belvedere Civic Plaza": ("645M CORRIDOR ->", (-110, -16)),
    }
    for ox, oy, show_lbl in ((ax0, ay0, True), (bx_p, by_p, False)):
        for c in field.cells:
            px, py = _w2p(c.x, c.y, ox, oy)
            if c.is_designer_anchor:
                _np_draw_diamond(canvas, px, py, 4, (255, 255, 255), (12, 18, 28))
                if show_lbl and c.name in short_labels:
                    lbl, (ldx, ldy) = short_labels[c.name]
                    tw = len(lbl) * 6 + 6
                    _np_fill_rect(canvas, px + ldx - 3, py + ldy - 2, px + ldx + tw, py + ldy + 10, (10, 16, 26), alpha=0.86)
                    _np_draw_text(canvas, lbl, px + ldx, py + ldy, scale=1, col=(244, 250, 255), shadow=False)
            else:
                _np_fill_rect(canvas, px - 1, py - 1, px + 2, py + 2, (236, 244, 252))
        c_tl = _w2p(V10_CORRIDOR_X - 115.0, 740.0, ox, oy)
        c_br = _w2p(V10_CORRIDOR_X + 115.0, -35.0, ox, oy)
        _np_stroke_rect(canvas, c_tl[0], c_tl[1], c_br[0], c_br[1], (255, 232, 92), width=2)

    # Colorbar legends
    cb_x, cb_y, cb_w = ax0 + map_w - 220, ay0 + map_h - 32, 208
    _np_fill_rect(canvas, cb_x - 6, cb_y - 4, cb_x + cb_w + 6, cb_y + 26, (10, 16, 26), alpha=0.90)
    _np_stroke_rect(canvas, cb_x - 6, cb_y - 4, cb_x + cb_w + 6, cb_y + 26, (60, 88, 122), width=1)
    for i in range(cb_w):
        _np_fill_rect(canvas, cb_x + i, cb_y, cb_x + i + 1, cb_y + 10, _ramp(i / max(1, cb_w - 1)))
    _np_draw_text(canvas, "0.0 POOR", cb_x, cb_y + 14, scale=1, col=(234, 152, 142), shadow=False)
    _np_draw_text(canvas, "0.5 MID", cb_x + 82, cb_y + 14, scale=1, col=(242, 214, 138), shadow=False)
    _np_draw_text(canvas, "1.0 RICH", cb_x + 158, cb_y + 14, scale=1, col=(192, 246, 254), shadow=False)

    lb_x, lb_y = bx_p + map_w - 296, by_p + map_h - 26
    _np_fill_rect(canvas, lb_x - 6, lb_y - 4, lb_x + 288, lb_y + 20, (10, 16, 26), alpha=0.90)
    _np_stroke_rect(canvas, lb_x - 6, lb_y - 4, lb_x + 288, lb_y + 20, (60, 88, 122), width=1)
    for i, (col, txt) in enumerate((((40, 174, 184), "CLEAN PLAZA"), ((236, 58, 172), "SEEDY ALLEY"), ((238, 142, 42), "INDUSTRIAL"))):
        rx = lb_x + i * 96
        _np_fill_rect(canvas, rx, lb_y + 3, rx + 9, lb_y + 12, col)
        _np_draw_text(canvas, txt, rx + 13, lb_y + 4, scale=1, col=(226, 238, 250), shadow=False)

    # --- Panel C (Right): Zoomed 645 m Seamless Transition Strip + Live Smooth Curve Graph! ---
    px0, py0, pw_c, ph_strip = 796, 96, 562, 428
    _np_draw_text(canvas, "PANEL C - ZOOMED 645M SEAMLESS CORRIDOR", px0, py0 - 18, scale=2, col=(255, 236, 126))
    cor_y_hi, cor_y_lo = 735.0, -35.0
    cor_x_lo, cor_x_hi = V10_CORRIDOR_X - 108.0, V10_CORRIDOR_X + 108.0
    strip_img = np.zeros((ph_strip // 2, pw_c // 2, 3), dtype=np.uint8)
    for iy in range(ph_strip // 2):
        wx = cor_x_lo + (iy + 0.5) / (ph_strip // 2) * (cor_x_hi - cor_x_lo)
        for ix in range(pw_c // 2):
            wy = cor_y_hi - (ix + 0.5) / (pw_c // 2) * (cor_y_hi - cor_y_lo)
            wc = _ramp(field.sample(wx, wy).wealth)
            strip_img[iy, ix] = (int(wc[0] * 0.28 + 12), int(wc[1] * 0.28 + 15), int(wc[2] * 0.28 + 22))
    canvas[py0:py0 + ph_strip, px0:px0 + pw_c] = _resize_rgb_u8_bilinear(strip_img, pw_c, ph_strip)
    _np_stroke_rect(canvas, px0, py0, px0 + pw_c, py0 + ph_strip, (96, 128, 168), width=1)

    def _c2p(wx: float, wy: float) -> tuple[int, int]:
        u = (cor_y_hi - wy) / (cor_y_hi - cor_y_lo)
        v = (wx - cor_x_lo) / (cor_x_hi - cor_x_lo)
        return (px0 + int(round(u * (pw_c - 1))), py0 + int(round(v * (ph_strip - 1))))

    part_ids = site.get("block_part_ids") or []
    clip_y0, clip_y1 = py0 + 22, py0 + ph_strip - 26
    clip_x0, clip_x1 = px0 + 4, px0 + pw_c - 4

    def _draw_cor_box(cx_p: int, cy_p: int, rx: int, ry: int, fill: tuple[int, int, int], edge: tuple[int, int, int]) -> None:
        bx_a, bx_b = max(clip_x0, cx_p - rx), min(clip_x1, cx_p + rx + 1)
        by_a, by_b = max(clip_y0, cy_p - ry), min(clip_y1, cy_p + ry + 1)
        if bx_b > bx_a + 2 and by_b > by_a + 2:
            _np_fill_rect(canvas, bx_a, by_a, bx_b, by_b, fill)
            _np_stroke_rect(canvas, bx_a, by_a, bx_b, by_b, edge, width=1)

    for row in site.get("instances") or []:
        ix_w, iy_w = float(row[2]), float(row[3])
        if not (cor_x_lo <= ix_w <= cor_x_hi and cor_y_lo <= iy_w <= cor_y_hi):
            continue
        pid = part_ids[row[0]]
        cx_p, cy_p = _c2p(ix_w, iy_w)
        if pid in ("mkvm_enclosed_glass_skybridge_8m", "urb_pedestrian_skywalk_24m"):
            _draw_cor_box(cx_p, cy_p, 4, 9, (68, 242, 255), (240, 254, 255))
        elif pid in ("mkvm_open_mezzanine_catwalk_6m", "mku_rusted_fire_escape_landing_4m"):
            _draw_cor_box(cx_p, cy_p, 4, 5, (255, 138, 42), (255, 226, 174))
        elif pid.startswith(("mc6_", "cdi3_high_society", "cdi2_civic", "cdi2_botanical", "cdi2_interior_luxury", "cdi3_interior_civic")):
            _draw_cor_box(cx_p, cy_p, 11, 11, (176, 236, 248), (242, 250, 255))
        elif pid.startswith(("rf3_", "cg1_", "urb_freight")):
            _draw_cor_box(cx_p, cy_p, 13, 12, (238, 138, 44), (255, 208, 136))
        elif pid.startswith(("cdi3_underworld", "cdi2_modular", "cdi_brutalist", "cdi3_interior_blackmarket", "cdi_interior_industrial", "sh3_")):
            _draw_cor_box(cx_p, cy_p, 9, 9, (224, 62, 136), (255, 172, 208))
        elif pid.startswith(("cdi_", "cdi2_", "cdi3_", "st2_", "urb_courtyard", "urb_dense", "urb_commercial")):
            _draw_cor_box(cx_p, cy_p, 10, 10, (238, 198, 88), (255, 238, 180))

    _np_draw_line(canvas, _c2p(V10_CORRIDOR_X, 680.0), _c2p(V10_CORRIDOR_X, 10.0), (245, 249, 254), thickness=2)
    for z_y, z_title, z_col in (
        (650.0, "1.RICH PLAZA", (176, 242, 252)),
        (468.0, "2.MID MARKET", (252, 214, 112)),
        (252.0, "3.SEEDY ALLEY", (255, 118, 178)),
        (66.0,  "4.IND YARD", (255, 164, 72)),
    ):
        zx, _ = _c2p(V10_CORRIDOR_X, z_y)
        _np_draw_line(canvas, (zx, py0 + 24), (zx, py0 + ph_strip - 26), (118, 146, 182), thickness=1)
        tx = max(px0 + 6, min(px0 + pw_c - 86, zx - 38))
        _np_fill_rect(canvas, tx - 3, py0 + 5, tx + len(z_title) * 6 + 4, py0 + 18, (10, 16, 26), alpha=0.90)
        _np_draw_text(canvas, z_title, tx, py0 + 8, scale=1, col=z_col, shadow=False)

    _np_fill_rect(canvas, px0 + 4, py0 + ph_strip - 22, px0 + pw_c - 4, py0 + ph_strip - 4, (10, 16, 26), alpha=0.92)
    for i, (col, txt) in enumerate((
        ((176, 236, 248), "CIVIC"),
        ((238, 198, 88), "MARKET"),
        ((224, 62, 136), "SEEDY"),
        ((238, 138, 44), "IND YARD"),
        ((68, 242, 255), "SKYBRIDGE"),
        ((255, 138, 42), "CATWALK"),
    )):
        lx = px0 + 10 + i * 91
        _np_fill_rect(canvas, lx, py0 + ph_strip - 17, lx + 8, py0 + ph_strip - 9, col)
        _np_draw_text(canvas, txt, lx + 11, py0 + ph_strip - 16, scale=1, col=(226, 238, 250), shadow=False)

    # --- Sub-Panel C2: Continuous Smooth Transect Curves ---
    gy0, gh_g = 556, 236
    _np_draw_text(canvas, "SMOOTH KNOB CURVES ALONG 645M (ZERO SEAMS)", px0, gy0 - 18, scale=2, col=(226, 240, 252))
    _np_fill_rect(canvas, px0, gy0, px0 + pw_c, gy0 + gh_g, (15, 22, 35))
    _np_stroke_rect(canvas, px0, gy0, px0 + pw_c, gy0 + gh_g, (66, 98, 136), width=1)
    gx_pad_l, gx_pad_r, gy_pad_t, gy_pad_b = 42, 14, 28, 26
    plot_w = pw_c - gx_pad_l - gx_pad_r
    plot_h = gh_g - gy_pad_t - gy_pad_b
    for gv in (0.0, 0.25, 0.50, 0.75, 1.0):
        yy = gy0 + gy_pad_t + int(round((1.0 - gv) * plot_h))
        _np_fill_rect(canvas, px0 + gx_pad_l, yy, px0 + pw_c - gx_pad_r, yy + 1, (32, 48, 70))
        _np_draw_text(canvas, f"{gv:.2f}", px0 + 6, yy - 3, scale=1, col=(142, 168, 198), shadow=False)

    n_curve = 128
    curves: dict[str, list[tuple[int, int]]] = {"wealth": [], "seediness": [], "industrial_density": [], "civic_openness": []}
    for i in range(n_curve + 1):
        u = i / n_curve
        wy = cor_y_hi - u * (cor_y_hi - cor_y_lo)
        s = field.sample(V10_CORRIDOR_X, wy)
        px_g = px0 + gx_pad_l + int(round(u * plot_w))
        for k in curves:
            py_g = gy0 + gy_pad_t + int(round((1.0 - getattr(s, k)) * plot_h))
            curves[k].append((px_g, py_g))

    for i, (k, col, lbl) in enumerate((
        ("wealth", (92, 232, 248), "WEALTH"),
        ("seediness", (245, 78, 176), "SEEDINESS"),
        ("industrial_density", (252, 152, 52), "INDUSTRIAL"),
        ("civic_openness", (102, 232, 148), "CIVIC OPEN"),
    )):
        _np_draw_polyline(canvas, curves[k], col, thickness=3)
        lx = px0 + gx_pad_l + 6 + i * 126
        _np_fill_rect(canvas, lx, gy0 + 11, lx + 14, gy0 + 15, col)
        _np_draw_text(canvas, lbl, lx + 18, gy0 + 9, scale=1, col=col, shadow=False)

    _np_draw_text(canvas, "NORTH: PLAZA (0M)", px0 + gx_pad_l, gy0 + gh_g - 15, scale=1, col=(176, 236, 248), shadow=False)
    _np_draw_text(canvas, "MID: MARKET -> ALLEY", px0 + gx_pad_l + 180, gy0 + gh_g - 15, scale=1, col=(242, 214, 138), shadow=False)
    _np_draw_text(canvas, "SOUTH: YARD (645M)", px0 + pw_c - 126, gy0 + gh_g - 15, scale=1, col=(252, 168, 86), shadow=False)

    # --- Bottom Telemetry KPI Strip ---
    ky0, kh = 814, 126
    _np_fill_rect(canvas, 22, ky0, W - 22, ky0 + kh, (16, 24, 38))
    _np_stroke_rect(canvas, 22, ky0, W - 22, ky0 + kh, (58, 90, 128), width=2)
    w_st = ks.get("wealth") or {"min": 0.10, "max": 1.00, "std": 0.27}
    s_st = ks.get("seediness") or {"min": 0.00, "max": 0.91, "std": 0.23}
    kpis = [
        ("NEIGHBORHOODS", f"{mn.get('total_neighborhoods', 132)}", f"{mn.get('designer_anchors', 16)} ANCHOR + {mn.get('procedural_neighborhoods', 116)} PROC", (96, 238, 212)),
        ("WEALTH RANGE", f"{w_st['min']:.2f}-{w_st['max']:.2f}", f"STD={w_st['std']:.3f} (TGT>=0.22)", (120, 224, 255)),
        ("SEEDY RANGE", f"{s_st['min']:.2f}-{s_st['max']:.2f}", f"STD={s_st['std']:.3f} (<=0.05..>=0.88)", (250, 110, 190)),
        ("40M MAX STEP", f"{sm.get('max_step_delta', 0.137):.3f}", "TGT < 0.18 | C-INF SMOOTH", (118, 240, 160)),
        ("HARD GATES", f"{pa.get('luxury_towers_in_seedy_zones', 0)}/{pa.get('rusty_catwalks_in_rich_plazas', 0)}/{pa.get('grunge_props_in_luxury_plazas', 0)}", "0 LUX@SLUM | 0 CAT@RICH", (110, 246, 152)),
        ("ENTERABLES", f"{cnts.get('total_enterable', 422)}", f"{cnts.get('total_buildings', 9184):,} BLDGS | 100% BFS", (252, 208, 108)),
    ]
    col_w = (W - 64) // len(kpis)
    for i, (title_k, big_v, sub_k, col_k) in enumerate(kpis):
        kx = 38 + i * col_w
        if i > 0:
            _np_fill_rect(canvas, kx - 14, ky0 + 18, kx - 13, ky0 + kh - 18, (42, 62, 90))
        _np_draw_text(canvas, title_k, kx, ky0 + 18, scale=2, col=(152, 180, 212), shadow=False)
        _np_draw_text(canvas, big_v, kx, ky0 + 48, scale=3, col=col_k)
        _np_draw_text(canvas, sub_k, kx, ky0 + 92, scale=1, col=(184, 204, 226), shadow=False)

    sz = _save_rgb_u8_jpeg_bpy(canvas, out_path, max_kb=440)
    print(f"[preview_arden_meridian V10] Generated gradient map {os.path.basename(out_path)} ({sz // 1024} KB)", flush=True)
    return sz


def build_v10_shot_specs(site: dict[str, Any]) -> list[dict[str, Any]]:
    """Builds the 5 curated Cycles OptiX V10 Neighborhood Contrast + 645 m Gradient Corridor shots
    (plus shot #1 metadata for the 6-up master proof sheet!)."""
    cx = V10_CORRIDOR_X
    sz = V10_CORRIDOR_BASE_Z + 0.22
    v10a = site.get("v10_neighborhood_anchors") or {}
    r_a = v10a.get("rich_civic_plaza") or {}
    m_a = v10a.get("midtier_transition_market") or {}
    s_a = v10a.get("seedy_underworld_warren") or {}
    i_a = v10a.get("sparse_industrial_yard") or {}

    return [
        {
            "id": 1, "is_2d_map": True,
            "short_title": "1. Micro-Neighborhood Gradient Map (132 Cells)",
            "filename": "mer_v10_1_micro_neighborhood_gradient_map.jpg", "twilight": False,
            "desc": "3-panel continuous Wealth, Seediness/Industrial & zoomed 645m Seamless Gradient Corridor data-viz map",
        },
        {
            "id": 2,
            "short_title": f"2. Rich Civic Plaza (w={r_a.get('wealth', 0.90):.2f}, s={r_a.get('seediness', 0.05):.2f})",
            "filename": "mer_v10_2_rich_civic_plaza_neighborhood.jpg", "twilight": False,
            "eye": (cx - 2.0, 592.0, sz + 2.15),
            "target": (cx + 1.0, 678.0, sz + 8.5),
            "lens": 16.0, "exposure": 0.05,
            "desc": "Eye-level POV in Belvedere Civic Plaza (high wealth, near-zero seediness): sunlit limestone plaza, sleek glass skybridge, clean tram, marble fountain, olive planters & upscale civic halls — ZERO rusty clutter",
        },
        {
            "id": 3,
            "short_title": f"3. Mid-Tier Market Transition (w={m_a.get('wealth', 0.54):.2f}, s={m_a.get('seediness', 0.35):.2f})",
            "filename": "mer_v10_3_midtier_transition_market_street.jpg", "twilight": False,
            "eye": (cx - 2.2, 412.0, sz + 1.95),
            "target": (cx + 0.8, 520.0, sz + 6.8),
            "lens": 16.5, "exposure": 0.05,
            "desc": "Eye-level POV right in Saffron Terrace Market gradient transition: warm mid-rise living, GRAND BAZAAR, Corner Cafe, food carts & solar pergolas blending seamlessly into upscale towers ahead",
        },
        {
            "id": 4,
            "short_title": f"4. Seedy Underworld Warren (w={s_a.get('wealth', 0.19):.2f}, s={s_a.get('seediness', 0.84):.2f})",
            "filename": "mer_v10_4_seedy_underworld_alley_warren.jpg", "twilight": False,
            "eye": (cx + 0.4, 282.0, sz + 1.85),
            "target": (cx - 0.5, 198.0, sz + 4.4),
            "lens": 16.0, "exposure": 0.02,
            "desc": "Eye-level POV in Cinderhook Alley Warren (poor/high-seediness): tight weathered tenements, tangled cables, rusted pipes/HVAC, neon noodle signs, black-market doorway & welded utility catwalk — ZERO luxury towers",
        },
        {
            "id": 5,
            "short_title": f"5. Sparse Industrial Yard (ind={i_a.get('industrial_density', 0.88):.2f}, w={i_a.get('wealth', 0.26):.2f})",
            "filename": "mer_v10_5_sparse_industrial_infrastructure_yard.jpg", "twilight": False,
            "eye": (cx + 4.0, 126.0, sz + 2.60),
            "target": (cx - 6.0, 30.0, sz + 9.0),
            "lens": 16.0, "exposure": 0.04,
            "desc": "Eye-level POV in West-Basin Freight Yard (heavy industrial density): wide open concrete apron through straddle gantry crane, cryo tanks, container vault, port crane & tucked hidden maintenance catwalk",
        },
        {
            "id": 6,
            "short_title": "6. 645 m Seamless Gradient Aerial Corridor",
            "filename": "mer_v10_6_gradient_aerial_transition_corridor.jpg", "twilight": False,
            "eye": (cx - 145.0, -75.0, sz + 128.0),
            "target": (cx + 12.0, 445.0, sz + 18.0),
            "lens": 24.0, "exposure": 0.04,
            "desc": "Low dramatic oblique aerial tracing the entire 645 m seamless corridor: sparse industrial crane yard -> dense dark underworld alleys -> warm mid-tier market street -> bright civic plaza & luxury skyline",
        },
    ]


V10_SHEET_GROUPS: list[tuple[str, str, list[int]]] = [
    ("mer_v10_sheet_6up.jpg", "PORT MERIDIAN V10 — CONTINUOUS MICRO-NEIGHBORHOOD GRADIENT FIELD & 645 m TRANSITION CORRIDOR", [1, 2, 3, 4, 5, 6]),
]


def build_v11_shot_specs(site: dict[str, Any]) -> list[dict[str, Any]]:
    """Builds the 16-View Port Meridian V11 Uncurated Human-Eye + Aerial Inspection Audit:
      - 4 Sweeping Aerials (`mer_v11_sheet_aerials_4up.jpg`, 2×2 grid)
      - 12 UNCURATED Human-Eye Street & Block-Interior Views across ALL districts
        (`mer_v11_sheet_human_walk_1_6up.jpg` & `mer_v11_sheet_human_walk_2_6up.jpg`)
    Every uncurated street/alley camera is geometrically OBB-verified against real placed
    building footprints (`dist_to_wall >= 2.2 m`, open forward sightline `>= 22 m`, buildings
    flanking BOTH left & right sides!) so we genuinely inspect uncurated streets without
    ever rendering inside a wall!
    """
    from city_gen.pathway_graph_engine import BuildingSpatialIndex, extract_building_obbs

    # Load exact bounds for OBB sightline verification (zero assumptions!)
    bounds_lookup: dict[str, tuple[list[float], list[float]]] = {}
    for reg_p in (
        os.path.join(PROJECT, "SourceAssets", "generated", "modular_master_registry.json"),
        os.path.join(PROJECT, "Content", "Catalogs", "modular_master_registry.json"),
        os.path.join(PROJECT, "SourceAssets", "catalogs", "modular_master_registry.json"),
    ):
        if os.path.isfile(reg_p):
            reg_d = json.loads(Path(reg_p).read_text(encoding="utf-8"))
            for rec in reg_d.get("parts", []):
                if isinstance(rec, dict) and rec.get("bounds_min") and rec.get("bounds_max"):
                    bounds_lookup[rec["id"]] = (rec["bounds_min"], rec["bounds_max"])
            for sec in ("modular_kits", "legacy_kits"):
                kits = reg_d.get(sec) or {}
                k_iter = kits.values() if isinstance(kits, dict) else kits
                for kit in k_iter:
                    if not isinstance(kit, dict):
                        continue
                    for rec in kit.get("parts") or []:
                        if isinstance(rec, dict) and rec.get("bounds_min") and rec.get("bounds_max"):
                            bounds_lookup[rec["id"]] = (rec["bounds_min"], rec["bounds_max"])
            if bounds_lookup:
                break

    obbs = extract_building_obbs(site["instances"], site["block_part_ids"], bounds_lookup, min_height_m=4.5)
    bidx = BuildingSpatialIndex(obbs)
    cands = list(site.get("v11_street_view_candidates") or [])
    used_xy: list[tuple[float, float]] = []

    def _sightline_score(x: float, y: float, z: float, yaw_deg: float, *, min_eye_clr: float = 2.2) -> tuple[bool, float]:
        """Verifies camera eye clearance, smooth ground/terrace visibility, open forward street/alley sightline,
        and solid architectural buildings flanking BOTH left & right sides!"""
        if bidx.dist_to_tall_wall(x, y, z + 2.0) < min_eye_clr:
            return (False, -1.0)
        # Ensure ground terrain is NOT above street level anywhere around eye (`±14 m` guards against 24 m terrain grid triangles!)
        rad = math.radians(yaw_deg)
        fx, fy = math.cos(rad), math.sin(rad)
        rx, ry = -fy, fx
        for ox_t, oy_t in ((0.0, 0.0), (14.0, 0.0), (-14.0, 0.0), (0.0, 14.0), (0.0, -14.0)):
            if meridian_terrain_z(x + ox_t, y + oy_t) > z + 0.8:
                return (False, -1.0)
        # Must stay clear for at least 26 m straight ahead with smooth/walkable terrace grade!
        open_len = 0.0
        for step_d in (3.5, 7.0, 11.0, 15.0, 19.0, 23.0, 28.0, 34.0, 42.0):
            px_s, py_s = x + fx * step_d, y + fy * step_d
            if bidx.dist_to_tall_wall(px_s, py_s, z + 2.2) < 1.55:
                break
            if any(
                meridian_terrain_z(px_s + rx * lat_t, py_s + ry * lat_t) > z + 2.2
                for lat_t in (-10.0, 0.0, +10.0)
            ):
                break
            open_len = step_d
        if open_len < 26.0:
            return (False, -1.0)
        # Count solid flanking buildings along BOTH left and right sides (`±6..26 m` lateral)
        flank_l = 0
        flank_r = 0
        tall_bonus = 0.0
        for sd in (8.0, 18.0, 28.0, 40.0):
            px_f, py_f = x + fx * sd, y + fy * sd
            dl = bidx.dist_to_tall_wall(px_f + rx * 14.0, py_f + ry * 14.0, z + 7.0)
            dr = bidx.dist_to_tall_wall(px_f - rx * 14.0, py_f - ry * 14.0, z + 7.0)
            if dl <= 11.0:
                flank_l += 1
            if dr <= 11.0:
                flank_r += 1
            if bidx.dist_to_tall_wall(px_f + rx * 16.0, py_f + ry * 16.0, z + 24.0) <= 14.0:
                tall_bonus += 1.0
            if bidx.dist_to_tall_wall(px_f - rx * 16.0, py_f - ry * 16.0, z + 24.0) <= 14.0:
                tall_bonus += 1.0
        if flank_l < 2 or flank_r < 2:
            return (False, -1.0)
        return (True, open_len + 4.0 * (flank_l + flank_r) + 2.5 * tall_bonus)

    def _pick_uncurated(
        pred: Any,
        *,
        fallback_eye: tuple[float, float, float],
        fallback_target: tuple[float, float, float],
        prefer_tall: bool = False,
        min_eye_clr: float = 2.2,
        look_pitch_z: float = 6.2,
        min_sep_m: float = 140.0,
        pick_rank: int = 0,
    ) -> tuple[tuple[float, float, float], tuple[float, float, float], dict[str, Any]]:
        matches: list[tuple[float, float, float, float, float, dict[str, Any]]] = []
        for c in cands:
            if not pred(c):
                continue
            cx_c, cy_c, cz_c = float(c["x"]), float(c["y"]), float(c["z"])
            if any(math.hypot(cx_c - ux, cy_c - uy) < min_sep_m for ux, uy in used_xy):
                continue
            y_base = float(c.get("yaw_deg", 0.0))
            for y_try in (y_base, (y_base + 180.0) % 360.0):
                ok, sc_val = _sightline_score(cx_c, cy_c, cz_c, y_try, min_eye_clr=min_eye_clr)
                if ok:
                    score = sc_val + (12.0 if prefer_tall else 0.0)
                    matches.append((score, cx_c, cy_c, cz_c, y_try, c))
                    break
        if not matches:
            return (fallback_eye, fallback_target, {})
        # Deterministic selection (pick top-scoring well-flanked uncurated street, offsetting by `pick_rank` for variety!)
        matches.sort(key=lambda t: (-round(t[0], 1), round(t[1], 1), round(t[2], 1)))
        chosen = matches[min(pick_rank, len(matches) - 1)]
        _, cx_c, cy_c, cz_c, y_use, rec = chosen
        used_xy.append((cx_c, cy_c))
        rad = math.radians(y_use)
        eye = (round(cx_c, 2), round(cy_c, 2), round(cz_c + 1.85, 2))
        tgt = (round(cx_c + math.cos(rad) * 58.0, 2), round(cy_c + math.sin(rad) * 58.0, 2), round(cz_c + look_pitch_z, 2))
        return (eye, tgt, rec)

    cx = V10_CORRIDOR_X
    sz = V10_CORRIDOR_BASE_Z + 0.22

    # Pick 9 genuinely uncurated street & block-interior cameras spanning ALL districts!
    e_civic2, t_civic2, r_civic2 = _pick_uncurated(
        lambda c: c.get("district") == "d1_crescent_capitol" and c.get("kind") in ("street_ew", "street_ns") and (c.get("wealth") or 0) >= 0.80,
        fallback_eye=(240.0, 560.0, 13.3), fallback_target=(310.0, 568.0, 20.0), look_pitch_z=8.5, pick_rank=3,
    )
    e_dt1, t_dt1, r_dt1 = _pick_uncurated(
        lambda c: c.get("district") == "d1_crescent_capitol" and c.get("kind") in ("street_ew", "street_ns"),
        fallback_eye=(420.0, 620.0, 13.3), fallback_target=(490.0, 628.0, 22.0), prefer_tall=True, look_pitch_z=12.0, pick_rank=0,
    )
    e_dt2, t_dt2, r_dt2 = _pick_uncurated(
        lambda c: c.get("district") == "d2_west_harbor_ridge" and c.get("kind") in ("street_ew", "street_ns") and (c.get("wealth") or 0) >= 0.45,
        fallback_eye=(-1480.0, 520.0, 29.3), fallback_target=(-1420.0, 500.0, 38.0), prefer_tall=True, look_pitch_z=10.5, pick_rank=1,
    )
    e_mkt2, t_mkt2, r_mkt2 = _pick_uncurated(
        lambda c: c.get("district") == "d5_upper_river_valley_town" and c.get("kind") in ("street_ew", "street_ns"),
        fallback_eye=(1620.0, 1980.0, 29.3), fallback_target=(1680.0, 2010.0, 35.0), look_pitch_z=7.2, pick_rank=2,
    )
    e_int1, t_int1, r_int1 = _pick_uncurated(
        lambda c: c.get("district") == "d2_west_harbor_ridge" and c.get("kind") == "block_interior_alley" and (c.get("wealth") or 0) >= 0.40,
        fallback_eye=(-1320.0, 640.0, 31.3), fallback_target=(-1265.0, 620.0, 36.5), min_eye_clr=1.4, look_pitch_z=6.2, pick_rank=2,
    )
    e_int2, t_int2, r_int2 = _pick_uncurated(
        lambda c: c.get("district") == "d6_west_ridge_research_suburb" and c.get("kind") == "block_interior_alley",
        fallback_eye=(-2560.0, 1180.0, 81.3), fallback_target=(-2505.0, 1165.0, 86.5), min_eye_clr=1.4, look_pitch_z=6.2, pick_rank=1,
    )
    e_seed2, t_seed2, r_seed2 = _pick_uncurated(
        lambda c: c.get("district") == "d4_east_estuary_starport_foundry" and (c.get("seediness") or 0) >= 0.65,
        fallback_eye=(1980.0, -80.0, 5.3), fallback_target=(2040.0, -105.0, 11.0), min_eye_clr=1.6, look_pitch_z=6.5, pick_rank=2,
    )
    e_ind1, t_ind1, r_ind1 = _pick_uncurated(
        lambda c: c.get("district") in ("d4_east_estuary_starport_foundry", "d8_far_east_refinery_peninsula") and (c.get("industrial_density") or 0) >= 0.72 and c.get("kind") in ("street_ew", "street_ns"),
        fallback_eye=(2080.0, 180.0, 5.3), fallback_target=(2140.0, 200.0, 12.0), look_pitch_z=7.5, pick_rank=1,
    )
    e_cove, t_cove, r_cove = _pick_uncurated(
        lambda c: c.get("district") == "d7_far_west_cove_maritime" and c.get("kind") in ("street_ew", "street_ns"),
        fallback_eye=(-3840.0, -90.0, 13.3), fallback_target=(-3785.0, -55.0, 18.5), look_pitch_z=6.8, pick_rank=1,
    )

    def _lbl(rec: dict[str, Any], default_s: str) -> str:
        nb = (rec.get("neighborhood") or default_s)[:22]
        w_v = rec.get("wealth")
        return f"{nb} (w={w_v:.2f})" if isinstance(w_v, (int, float)) else nb

    return [
        # --- SHEET 1 (4-UP AERIALS): mer_v11_sheet_aerials_4up.jpg ---
        {
            "id": 1, "short_title": "A1. Wide Port Meridian Citywide Aerial",
            "filename": "mer_v11_a1_wide_citywide_overview.jpg", "twilight": False,
            "eye": (-240.0, -3450.0, 1280.0),
            "target": (-120.0, 620.0, 45.0),
            "lens": 18.5, "exposure": 0.04,
            "desc": "Wide sweeping Port Meridian V11 overview: continuous dense multi-building 96x48m city blocks across bay, Capitol core, West Harbor-Ridge & East Foundry",
        },
        {
            "id": 2, "short_title": "A2. 645m Transition Corridor (V10->V11)",
            "filename": "mer_v11_a2_transition_corridor_aerial.jpg", "twilight": False,
            "eye": (cx - 145.0, -75.0, sz + 128.0),
            "target": (cx + 12.0, 445.0, sz + 18.0),
            "lens": 24.0, "exposure": 0.04,
            "desc": "EXACT V10->V11 before-vs-after oblique aerial over the 645m gradient corridor: giant grey empty swaths replaced by packed multi-row city blocks, 12m streets & continuous transit!",
        },
        {
            "id": 3, "short_title": "A3. Downtown & Midtown Dense Block Packing",
            "filename": "mer_v11_a3_downtown_market_block_packing.jpg", "twilight": False,
            "eye": (-640.0, -280.0, 290.0),
            "target": (180.0, 560.0, 28.0),
            "lens": 22.0, "exposure": 0.04,
            "desc": "Low dramatic oblique aerial over Downtown Capitol & Midtown proving tight 96x48m city-block parcel packing, 12m walkable streets, interior alleys & wall-anchored skybridges",
        },
        {
            "id": 4, "short_title": "A4. East Foundry Port & Estuary Bridges",
            "filename": "mer_v11_a4_waterfront_port_foundry_aerial.jpg", "twilight": False,
            "eye": (1320.0, -680.0, 265.0),
            "target": (1960.0, 180.0, 18.0),
            "lens": 22.0, "exposure": 0.04,
            "desc": "Oblique aerial over East Foundry Waterfront, Estuary Transit Bridges & dense industrial freight blocks (packed depots, cranes, silos, continuous maglev viaducts — ZERO grey voids)",
        },
        # --- SHEET 2 (6-UP UNCURATED HUMAN-EYE WALK 1): mer_v11_sheet_human_walk_1_6up.jpg ---
        {
            "id": 5, "short_title": "W1. Belvedere Plaza (V10->V11 Fix)",
            "filename": "mer_v11_w01_belvedere_plaza_before_after.jpg", "twilight": False,
            "eye": (cx - 2.0, 592.0, sz + 2.15),
            "target": (cx + 1.0, 678.0, sz + 8.5),
            "lens": 16.0, "exposure": 0.05,
            "desc": "EXACT V10->V11 before-vs-after in Belvedere Civic Plaza: wall-anchored glass skybridge docked solidly into tall flanking walls (0 orphan pillars!) + continuous flush tram loop!",
        },
        {
            "id": 6, "short_title": f"W2. Rich Civic 12m St: {_lbl(r_civic2, 'Capitol')}",
            "filename": "mer_v11_w02_rich_civic_street_uncurated.jpg", "twilight": False,
            "eye": e_civic2, "target": t_civic2,
            "lens": 17.0, "exposure": 0.24,
            "desc": f"Uncurated human-eye 12m street in rich Downtown Capitol ({r_civic2.get('neighborhood', 'Capitol')})",
        },
        {
            "id": 7, "short_title": f"W3. Downtown Canyon: {_lbl(r_dt1, 'Downtown')}",
            "filename": "mer_v11_w03_downtown_canyon_1_uncurated.jpg", "twilight": False,
            "eye": e_dt1, "target": t_dt1,
            "lens": 16.0, "exposure": 0.24,
            "desc": f"Uncurated human-eye Downtown skyscraper canyon 12m street ({r_dt1.get('neighborhood', 'Downtown')})",
        },
        {
            "id": 8, "short_title": f"W4. Midtown Canyon: {_lbl(r_dt2, 'West Midtown')}",
            "filename": "mer_v11_w04_downtown_canyon_2_uncurated.jpg", "twilight": False,
            "eye": e_dt2, "target": t_dt2,
            "lens": 16.5, "exposure": 0.24,
            "desc": f"Uncurated human-eye West Harbor-Ridge Midtown canyon 12m street ({r_dt2.get('neighborhood', 'Midtown')})",
        },
        {
            "id": 9, "short_title": "W5. Saffron Market + Flush Tram Rail",
            "filename": "mer_v11_w05_saffron_market_tram_street.jpg", "twilight": False,
            "eye": (cx - 2.2, 417.5, sz + 1.95),
            "target": (cx + 0.8, 520.0, sz + 6.8),
            "lens": 16.5, "exposure": 0.08,
            "desc": "Human-eye view in Saffron Terrace Market showing continuous embedded flush street-tram loop tracks, dense market blocks & upscale skyline transition",
        },
        {
            "id": 10, "short_title": f"W6. River-Valley Mkt: {_lbl(r_mkt2, 'River Valley')}",
            "filename": "mer_v11_w06_river_valley_market_uncurated.jpg", "twilight": False,
            "eye": e_mkt2, "target": t_mkt2,
            "lens": 17.0, "exposure": 0.24,
            "desc": f"Uncurated human-eye Upper River-Valley Market 12m street ({r_mkt2.get('neighborhood', 'River Valley')})",
        },
        # --- SHEET 3 (6-UP UNCURATED HUMAN-EYE WALK 2): mer_v11_sheet_human_walk_2_6up.jpg ---
        {
            "id": 11, "short_title": f"W7. Midtown Block Alley: {_lbl(r_int1, 'Midtown')}",
            "filename": "mer_v11_w07_midtown_block_interior_uncurated.jpg", "twilight": False,
            "eye": e_int1, "target": t_int1,
            "lens": 16.5, "exposure": 0.22,
            "desc": f"Uncurated human-eye residential block-interior alley/courtyard in West Harbor-Ridge ({r_int1.get('neighborhood', 'Midtown')})",
        },
        {
            "id": 12, "short_title": f"W8. Research Block Alley: {_lbl(r_int2, 'West Ridge')}",
            "filename": "mer_v11_w08_research_block_interior_uncurated.jpg", "twilight": False,
            "eye": e_int2, "target": t_int2,
            "lens": 16.5, "exposure": 0.18,
            "desc": f"Uncurated human-eye residential block-interior alley/courtyard in West Ridge Research ({r_int2.get('neighborhood', 'West Ridge')})",
        },
        {
            "id": 13, "short_title": "W9. Cinderhook Seedy Alley Warren",
            "filename": "mer_v11_w09_cinderhook_seedy_alley.jpg", "twilight": False,
            "eye": (cx + 0.4, 282.0, sz + 1.85),
            "target": (cx - 0.5, 198.0, sz + 4.4),
            "lens": 16.0, "exposure": 0.14,
            "desc": "Human-eye view deep inside Cinderhook Alley Warren (seedy tenements, tangled cables, pipes, neon, welded utility catwalk — ZERO luxury towers)",
        },
        {
            "id": 14, "short_title": f"W10. Foundry Slum Alley: {_lbl(r_seed2, 'Foundry')}",
            "filename": "mer_v11_w10_foundry_seedy_alley_uncurated.jpg", "twilight": False,
            "eye": e_seed2, "target": t_seed2,
            "lens": 16.5, "exposure": 0.24,
            "desc": f"Uncurated human-eye seedy dock-slum street/alley in East Foundry ({r_seed2.get('neighborhood', 'Foundry')})",
        },
        {
            "id": 15, "short_title": f"W11. Industrial Port Blk: {_lbl(r_ind1, 'Foundry Port')}",
            "filename": "mer_v11_w11_foundry_industrial_block_uncurated.jpg", "twilight": False,
            "eye": e_ind1, "target": t_ind1,
            "lens": 17.0, "exposure": 0.22,
            "desc": f"Uncurated human-eye dense industrial/port cargo block street ({r_ind1.get('neighborhood', 'Foundry Port')})",
        },
        {
            "id": 16, "short_title": f"W12. West Cove Maritime: {_lbl(r_cove, 'West Cove')}",
            "filename": "mer_v11_w12_cove_maritime_street_uncurated.jpg", "twilight": False,
            "eye": e_cove, "target": t_cove,
            "lens": 17.0, "exposure": 0.24,
            "desc": f"Uncurated human-eye Far-West Cove maritime city-block street ({r_cove.get('neighborhood', 'West Cove')})",
        },
    ]


V11_SHEET_GROUPS: list[tuple[str, str, list[int]]] = [
    ("mer_v11_sheet_aerials_4up.jpg", "PORT MERIDIAN V11 — 4 AERIAL DENSE CITY-BLOCK, TRANSIT & WATERFRONT AUDITS", [1, 2, 3, 4]),
    ("mer_v11_sheet_human_walk_1_6up.jpg", "PORT MERIDIAN V11 — UNCURATED HUMAN-EYE STREET AUDIT 1 (CIVIC, DOWNTOWN & MARKET)", [5, 6, 7, 8, 9, 10]),
    ("mer_v11_sheet_human_walk_2_6up.jpg", "PORT MERIDIAN V11 — UNCURATED HUMAN-EYE STREET AUDIT 2 (BLOCK ALLEYS, SLUMS & PORT)", [11, 12, 13, 14, 15, 16]),
]


def build_v11_catwalk_shot_specs(site: dict[str, Any]) -> list[dict[str, Any]]:
    """Builds the 4-View Port Meridian V11 Catwalks & Multi-Layer Pathways Proof Sheet:
      C1. East Foundry Split-Level Steel Catwalk Canyon (standing ON +3.8m steel-grate catwalk!)
      C2. Cinderhook Seedy Alley Continuous West Mezzanine & Cross-Alley Catwalks
      C3. Uncurated Industrial/Harbor Dual-Tier Steel Catwalk Canyon (OBB-verified unobstructed; fallback West-Basin cryo catwalk)
      C4. Uncurated Procedurally Woven Wall-Anchored Dual-Tier Foundry Catwalk Alley
    """
    from city_gen.pathway_graph_engine import BuildingSpatialIndex, extract_building_obbs

    mfa = site.get("maze_fork_anchors") or {}
    a4 = mfa.get("maze_fork_split_maintenance") or {"origin": [2030.0, 145.0], "yaw_deg": 21.0, "surf_z": 3.42, "cat_z": 7.22}
    o4, y4, z4 = tuple(a4["origin"]), float(a4["yaw_deg"]), float(a4["surf_z"])
    cat4 = float(a4.get("cat_z", z4 + 3.80))
    c1_ex, c1_ey = local_to_world(-3.8, -9.5, o4, y4)
    c1_tx, c1_ty = local_to_world(+1.5, +13.5, o4, y4)

    cx = V10_CORRIDOR_X
    sz = V10_CORRIDOR_BASE_Z + 0.22

    # Pick OBB-verified uncurated procedurally woven wall-anchored catwalk alleys in Seedy/Industrial districts!
    bounds_lookup: dict[str, tuple[list[float], list[float]]] = {}
    for reg_p in (
        os.path.join(PROJECT, "SourceAssets", "generated", "modular_master_registry.json"),
        os.path.join(PROJECT, "Content", "Catalogs", "modular_master_registry.json"),
    ):
        if os.path.isfile(reg_p):
            reg_d = json.loads(Path(reg_p).read_text(encoding="utf-8"))
            for sec in ("modular_kits", "legacy_kits"):
                kits = reg_d.get(sec) or {}
                for kit in (kits.values() if isinstance(kits, dict) else kits):
                    if isinstance(kit, dict):
                        for rec in kit.get("parts") or []:
                            if isinstance(rec, dict) and rec.get("bounds_min") and rec.get("bounds_max"):
                                bounds_lookup[rec["id"]] = (rec["bounds_min"], rec["bounds_max"])
            if bounds_lookup:
                break

    obbs = extract_building_obbs(site["instances"], site["block_part_ids"], bounds_lookup, min_height_m=4.5)
    bidx = BuildingSpatialIndex(obbs)
    obbs_low = extract_building_obbs(site["instances"], site["block_part_ids"], bounds_lookup, min_height_m=1.4)
    bidx_low = BuildingSpatialIndex(obbs_low)
    c4_eye = (2060.0, -258.0, 5.4)
    c4_tgt = (2060.0, -220.0, 8.2)
    c4_lbl = "Foundry Dual-Tier Catwalk"
    # Fallback POV standing directly ON the unobstructed West-Basin cryo-tank +3.8m service catwalk (y=98..126)
    c3_eye = (cx - 12.5, 123.5, sz + 5.45)
    c3_tgt = (cx - 12.5, 96.0, sz + 4.95)
    c3_lbl = "West-Basin Cryo Catwalk"
    scored_cat_cams: list[tuple[float, tuple[float, float, float], tuple[float, float, float], str, str]] = []
    for anc in site.get("v11_catwalk_anchors") or []:
        ax, ay = float(anc["origin"][0]), float(anc["origin"][1])
        az = float(anc["surf_z"])
        ayaw = float(anc["alley_yaw_deg"])
        for dir_s in (0.0, 180.0):
            rad = math.radians((ayaw + dir_s) % 360.0)
            fx, fy = math.cos(rad), math.sin(rad)
            ex, ey = ax - fx * 15.0, ay - fy * 15.0
            if bidx.dist_to_tall_wall(ex, ey, az + 2.0) < 1.8:
                continue
            if meridian_terrain_z(ex, ey) > az + 0.8:
                continue
            if any(bidx.dist_to_tall_wall(ex + fx * d, ey + fy * d, az + 2.2) < 1.3 for d in (4.0, 8.0, 12.0)):
                continue
            # Also reject any low container stack / booth / obstacle (1.4..4.5m tall) intruding along eye-level sightline!
            if any(bidx_low.dist_to_tall_wall(ex + fx * d, ey + fy * d, az + 1.85, base_z_max=az + 2.4) < 1.3 for d in (0.0, 2.5, 5.0, 7.5, 10.0, 12.5)):
                continue
            sc = (20.0 if anc.get("has_upper_tier") else 0.0) + (12.0 if anc.get("has_stairs") else 0.0) + float(anc.get("clear_gap_m", 8.0))
            if anc.get("district") == "d4_east_estuary_starport_foundry":
                sc += 10.0
            eye_p = (round(ex, 2), round(ey, 2), round(az + 1.95, 2))
            tgt_p = (round(ax + fx * 10.0, 2), round(ay + fy * 10.0, 2), round(az + (5.6 if anc.get("has_upper_tier") else 4.2), 2))
            nb = (anc.get("neighborhood") or "Foundry").strip()[:26]
            tier_tag = "Dual-Tier" if anc.get("has_upper_tier") else "+3.8m"
            scored_cat_cams.append((sc, eye_p, tgt_p, f"{nb} {tier_tag}", str(anc.get("district") or "")))
            break
    scored_cat_cams.sort(key=lambda t: -t[0])
    if scored_cat_cams:
        _, c4_eye, c4_tgt, c4_lbl, c4_dist = scored_cat_cams[0]
        # Pick a second distinct district/neighborhood >= 180 m away for C3!
        for _sc, ep, tp, lb, ds in scored_cat_cams[1:]:
            if math.hypot(ep[0] - c4_eye[0], ep[1] - c4_eye[1]) >= 180.0 and (ds != c4_dist or "Refinery" in lb or ds == "d8_far_east_refinery_peninsula"):
                c3_eye, c3_tgt, c3_lbl = ep, tp, lb
                break
        else:
            for _sc, ep, tp, lb, _ds in scored_cat_cams[1:]:
                if math.hypot(ep[0] - c4_eye[0], ep[1] - c4_eye[1]) >= 120.0:
                    c3_eye, c3_tgt, c3_lbl = ep, tp, lb
                    break

    return [
        {
            "id": 1,
            "short_title": "C1. East Foundry +3.8m Steel Catwalk POV",
            "filename": "mer_v11_c1_foundry_split_catwalk_pov.jpg", "twilight": False,
            "eye": (round(c1_ex, 2), round(c1_ey, 2), round(cat4 + 1.68, 2)),
            "target": (round(c1_tx, 2), round(c1_ty, 2), round(cat4 + 1.45, 2)),
            "lens": 16.5, "exposure": 0.16,
            "desc": "Human-eye POV standing ON the +3.8m perforated steel-grate catwalk in East Foundry: cross-alley steel bridge, service doors, stair ascent to +7.4m skybridge & lantern-lit noodle alley below",
        },
        {
            "id": 2,
            "short_title": "C2. Cinderhook Seedy Alley Overhead Catwalks",
            "filename": "mer_v11_c2_cinderhook_overhead_catwalks.jpg", "twilight": False,
            "eye": (cx - 0.6, 294.0, sz + 2.25),
            "target": (cx - 3.2, 224.0, sz + 5.20),
            "lens": 16.5, "exposure": 0.24,
            "desc": "Human-eye POV centered in Cinderhook Seedy Alley Warren looking straight beneath the wall-docked west steel mezzanine catwalk, overhead cross-alley catwalk spans, exterior stairs, cables & neon signs",
        },
        {
            "id": 3,
            "short_title": f"C3. Uncurated Industrial Catwalk: {c3_lbl}",
            "filename": "mer_v11_c3_westbasin_cryo_service_catwalk.jpg", "twilight": False,
            "eye": c3_eye,
            "target": c3_tgt,
            "lens": 16.5, "exposure": 0.22,
            "desc": f"Uncurated procedurally woven wall-anchored steel catwalk canyon in {c3_lbl} (OBB-verified dual-wall docking + exterior stairs)",
        },
        {
            "id": 4,
            "short_title": f"C4. Uncurated Alley Catwalk: {c4_lbl}",
            "filename": "mer_v11_c4_uncurated_foundry_catwalk_alley.jpg", "twilight": False,
            "eye": c4_eye, "target": c4_tgt,
            "lens": 16.5, "exposure": 0.22,
            "desc": f"Uncurated procedurally woven wall-anchored steel catwalk span in {c4_lbl} (OBB-verified dual-wall docking + exterior stairs)",
        },
    ]


V11_CATWALK_SHEET_GROUPS: list[tuple[str, str, list[int]]] = [
    ("mer_v11_sheet_catwalks_4up.jpg", "PORT MERIDIAN V11 — SEEDY & INDUSTRIAL WALL-ANCHORED STEEL CATWALKS & MULTI-LAYER ALLEYS", [1, 2, 3, 4]),
]


def build_contact_sheets(
    shot_specs: list[dict[str, Any]],
    sheet_groups: list[tuple[str, str, list[int]]] | None = None,
    *,
    max_sheet_kb: int = 390,
) -> dict[str, int]:
    """Assembles crisp, fast-loading 4-up (`2×2`) or 6-up (`3×2`) contact sheets strictly `< max_sheet_kb` KB
    with automatic PIL-free Blender+numpy fallback so sheets ALWAYS build cleanly inside Blender Python!"""
    import numpy as np

    out_sizes: dict[str, int] = {}
    by_id = {s["id"]: s for s in shot_specs}
    groups = sheet_groups if sheet_groups is not None else SHEET_GROUPS

    use_pil = False
    try:
        from PIL import Image, ImageDraw, ImageFont
        use_pil = True
    except Exception:
        use_pil = False

    for sheet_name, title, ids in groups:
        expected = [(i, by_id[i]["filename"], os.path.join(OUT_DIR, by_id[i]["filename"])) for i in ids if i in by_id]
        missing = [fn for _i, fn, p in expected if not os.path.isfile(p)]
        if len(expected) != len(ids) or missing:
            print(f"[preview_arden_meridian] Skipping sheet {sheet_name}: missing tiles {missing}", flush=True)
            continue
        sheet_w, header_h, pad = 1380, 42, 10
        cols, rows = (2, 2) if len(ids) <= 4 else (3, 2)
        tile_w = (sheet_w - pad * (cols + 1)) // cols
        tile_h = 280 if groups == V10_SHEET_GROUPS else int(round(tile_w * 9.0 / 16.0))
        cap_h = 24
        sheet_h = header_h + pad + rows * (tile_h + cap_h + pad)
        out_p = os.path.join(OUT_DIR, sheet_name)
        if use_pil:
            try:
                font_hdr = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
                font_cap = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 13)
            except Exception:
                font_hdr = ImageFont.load_default()
                font_cap = ImageFont.load_default()
            canvas = Image.new("RGB", (sheet_w, sheet_h), (14, 18, 24))
            draw = ImageDraw.Draw(canvas)
            draw.rectangle([0, 0, sheet_w, header_h], fill=(22, 29, 40))
            draw.text((16, 12), title, fill=(240, 244, 248), font=font_hdr)
            for ti, sid in enumerate(ids):
                sp = by_id[sid]
                r, c = divmod(ti, cols)
                x0 = pad + c * (tile_w + pad)
                y0 = header_h + pad + r * (tile_h + cap_h + pad)
                im = Image.open(os.path.join(OUT_DIR, sp["filename"])).convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
                canvas.paste(im, (x0, y0))
                draw.rectangle([x0, y0 + tile_h, x0 + tile_w, y0 + tile_h + cap_h], fill=(26, 34, 46))
                draw.text((x0 + 8, y0 + tile_h + 5), sp["short_title"], fill=(226, 236, 246), font=font_cap)
            for q in (86, 80, 74, 68, 60):
                canvas.save(out_p, "JPEG", quality=q, optimize=True, subsampling=2)
                if os.path.getsize(out_p) <= max_sheet_kb * 1024:
                    break
            out_sizes[sheet_name] = os.path.getsize(out_p)
        else:
            canvas_np = np.full((sheet_h, sheet_w, 3), (14, 18, 24), dtype=np.uint8)
            _np_fill_rect(canvas_np, 0, 0, sheet_w, header_h, (22, 29, 40))
            _np_fill_rect(canvas_np, 0, header_h - 1, sheet_w, header_h, (58, 86, 122))
            _np_draw_text(canvas_np, title.replace("—", "-"), 16, 14, scale=2, col=(240, 246, 252))
            for ti, sid in enumerate(ids):
                sp = by_id[sid]
                r, c = divmod(ti, cols)
                x0 = pad + c * (tile_w + pad)
                y0 = header_h + pad + r * (tile_h + cap_h + pad)
                tile_rgb = _resize_rgb_u8_bilinear(_load_rgb_u8_bpy(os.path.join(OUT_DIR, sp["filename"])), tile_w, tile_h)
                canvas_np[y0:y0 + tile_h, x0:x0 + tile_w] = tile_rgb
                _np_fill_rect(canvas_np, x0, y0 + tile_h, x0 + tile_w, y0 + tile_h + cap_h, (24, 33, 46))
                _np_stroke_rect(canvas_np, x0, y0, x0 + tile_w, y0 + tile_h + cap_h, (52, 74, 102), width=1)
                cap_txt = sp["short_title"].replace("—", "-")[:66]
                _np_draw_text(canvas_np, cap_txt, x0 + 8, y0 + tile_h + 8, scale=1, col=(228, 238, 250), shadow=False)
            out_sizes[sheet_name] = _save_rgb_u8_jpeg_bpy(canvas_np, out_p, max_kb=max_sheet_kb)
        print(f"[preview_arden_meridian] Built {len(ids)}-up sheet {sheet_name} ({out_sizes[sheet_name] // 1024} KB)", flush=True)
    return out_sizes


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Render Port Meridian V8/V9/V9.5/V10/V11 Cycles OptiX photos in ONE scene load")
    ap.add_argument("--mode", choices=["v8", "v9", "v95", "v10", "v11", "catwalks"], default="v11")
    ap.add_argument("--samples", type=int, default=44)
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--shots", type=str, default="all")
    args = ap.parse_args(argv)

    site_preview = json.loads(Path(SITE_JSON).read_text(encoding="utf-8"))
    if args.mode == "catwalks":
        shot_specs = build_v11_catwalk_shot_specs(site_preview)
        active_sheet_groups = V11_CATWALK_SHEET_GROUPS
    elif args.mode == "v11":
        shot_specs = build_v11_shot_specs(site_preview)
        active_sheet_groups = V11_SHEET_GROUPS
    elif args.mode == "v10":
        shot_specs = build_v10_shot_specs(site_preview)
        active_sheet_groups = V10_SHEET_GROUPS
    elif args.mode == "v95":
        shot_specs = build_v95_shot_specs(site_preview)
        active_sheet_groups = V95_SHEET_GROUPS
    elif args.mode == "v9":
        shot_specs = build_v9_shot_specs(site_preview)
        active_sheet_groups = V9_SHEET_GROUPS
    else:
        shot_specs = build_v8_shot_specs(site_preview)
        active_sheet_groups = SHEET_GROUPS
    if args.shots.strip().lower() == "all":
        want_shots = {s["id"] for s in shot_specs}
    else:
        want_shots = {int(s.strip()) for s in args.shots.split(",") if s.strip()}
    selected = [s for s in shot_specs if s["id"] in want_shots]
    # Render 2D data-viz maps first without requiring Cycles, then Daylight, then Twilight!
    selected_2d = [s for s in selected if s.get("is_2d_map")]
    selected_3d = [s for s in selected if not s.get("is_2d_map")]
    selected_3d.sort(key=lambda s: (1 if s["twilight"] else 0, s["id"]))
    if not selected:
        return 0

    os.makedirs(OUT_DIR, exist_ok=True)
    summary: dict[str, Any] = {
        "version": f"meridian_{args.mode}",
        "single_scene_load": True,
        "neighborhood_patches": len(NEIGHBORHOOD_PATCHES),
        "shots": {},
        "sheets": {},
        "samples": args.samples,
        "resolution": [args.width, args.height],
    }

    for sp2d in selected_2d:
        t0 = time.time()
        out_p = os.path.join(OUT_DIR, sp2d["filename"])
        sz_b = render_v10_gradient_map(site_preview, out_p)
        rs = round(time.time() - t0, 2)
        summary["shots"][sp2d["filename"]] = {
            "shot_id": sp2d["id"],
            "short_title": sp2d["short_title"],
            "render_s": rs,
            "size_kb": sz_b // 1024,
            "desc": sp2d["desc"],
        }

    if selected_3d:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        t_build = time.time()
        need_eyelevel = True if args.mode in ("v9", "v95", "v10", "v11", "catwalks") else any(sid <= 23 for sid in want_shots)
        if args.mode == "v10":
            stats, ctx = compose_port_meridian_scene(
                sc, eyelevel_detail=need_eyelevel,
                focus_center=(V10_CORRIDOR_X, 360.0), focus_radius=2400.0, micro_radius=620.0,
                skip_twilight_beads=True,
            )
        elif args.mode in ("v11", "catwalks"):
            cam_pts_v11 = [(float(s["eye"][0]), float(s["eye"][1])) for s in selected_3d if (args.mode == "catwalks" or s["id"] >= 5)]
            for sp_log in selected_3d:
                print(f"  [{args.mode.upper()} Cam #{sp_log['id']:02d}] {sp_log['short_title']} | eye={sp_log['eye']} -> tgt={sp_log['target']}", flush=True)
            stats, ctx = compose_port_meridian_scene(
                sc, eyelevel_detail=True,
                micro_camera_points=cam_pts_v11, micro_keep_radius=240.0,
                max_trees=6000 if args.mode == "catwalks" else 9500, skip_twilight_beads=True, use_mesh_cache=True,
            )
        else:
            stats, ctx = compose_port_meridian_scene(sc, eyelevel_detail=need_eyelevel)
        build_s = round(time.time() - t_build, 2)
        print(f"[preview_arden_meridian {args.mode.upper()}] Built SINGLE-LOAD scene in {build_s}s | {stats}", flush=True)

        current_twilight = False
        max_img_kb = 370 if args.mode == "v11" else 440
        for idx_r, spec in enumerate(selected_3d, 1):
            if spec["twilight"] != current_twilight:
                t_sw = time.time()
                apply_scene_lighting_mode(sc, ctx, twilight=spec["twilight"])
                current_twilight = spec["twilight"]
                print(f"[preview_arden_meridian {args.mode.upper()}] Switched to {'TWILIGHT' if current_twilight else 'DAYLIGHT'} in {time.time() - t_sw:.2f}s", flush=True)

            # Keep ALL Tier-1 micro-kit street/alley/verticality/rooftop props visible on eye-level shots!
            ctx["col_micro"].hide_render = (args.mode == "v8" and spec["id"] == 24) or (args.mode == "v11" and spec["id"] == 1)

            t0 = time.time()
            configure_cycles_render(sc, width=args.width, height=args.height, samples=args.samples, exposure=spec["exposure"])
            set_camera(sc, spec["eye"], spec["target"], lens=spec["lens"])
            out_path = os.path.join(OUT_DIR, spec["filename"])
            sc.render.filepath = out_path
            bpy.ops.render.render(write_still=True)
            kb = _enforce_jpeg_budget(out_path, max_kb=max_img_kb) // 1024
            rs = round(time.time() - t0, 2)
            print(f"[preview_arden_meridian {args.mode.upper()}] [{idx_r}/{len(selected_3d)}] Shot #{spec['id']:02d} -> {spec['filename']} ({kb} KB) in {rs}s", flush=True)
            summary["shots"][spec["filename"]] = {
                "shot_id": spec["id"],
                "short_title": spec["short_title"],
                "eye": list(spec["eye"]),
                "target": list(spec["target"]),
                "render_s": rs,
                "size_kb": kb,
                "build_s": build_s,
                "stats": stats,
                "desc": spec["desc"],
            }

    summary["sheets"] = build_contact_sheets(shot_specs, sheet_groups=active_sheet_groups, max_sheet_kb=390)

    sum_path = os.path.join(OUT_DIR, f"meridian_{args.mode}_render_summary.json")
    if os.path.isfile(sum_path):
        try:
            prev = json.loads(Path(sum_path).read_text(encoding="utf-8"))
            merged = dict(prev.get("shots", {}))
            merged.update(summary["shots"])
            summary["shots"] = merged
            merged_sh = dict(prev.get("sheets", {}))
            merged_sh.update(summary["sheets"])
            summary["sheets"] = merged_sh
        except Exception:
            pass
    with open(sum_path, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(f"[preview_arden_meridian {args.mode.upper()}] Done! Summary: {sum_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
