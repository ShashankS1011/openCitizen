"""Kharis Prime V1 — Single-Load 6-Shot Desert Canyon & Mos Eisley Frontier Hub Cycles OptiX Renderer.

Renders the **compact ~1.6 km Kharis Prime Desert Canyon & Turquoise Oasis Frontier Hub**
(`Content/Places/kharis_prime_v1.json`, built 100% on the reusable `Tools/sites/city_gen/` engine)
in **ONE single Blender scene load** (switching Golden-Hour Desert Daylight ↔ Warm Desert Dusk
in-place without rebuilding geometry!) using 100% live IN-MEMORY scanned-PBR meshes across ALL kits:
  - `shanty_v3_kit` (`frontier_arid`), `shanty_v2_components` (`biome="kharis"` — hand-plastered SubD
    Tatooine adobe domes, catenary sun-tarps, moisture cisterns & salvage stalls!), `homestead_v3_kit`
    (`frontier`), `starport_town_v2_kit`, `refinery_v3_kit`, `mine_v3_kit`, `groundworks_kit`,
    `urban_street_kit`, `city_diversity_interiors_kit` Waves 1–3 (w/ `HYDRO-DOME A` → `GRAND BAZAAR`
    remapped cleanly from `urban_storefront_signage_atlas.png`!), ALL 7 active Tier-1 micro-kits
    including all 24 brand-new `micro_kit_urban_streetscape` (`mkst_*`) parts, and real sculpted
    **Wyvern V4.5** desert starships!

Renders all 6 mandatory `1600×900` Cycles OptiX + OpenImageDenoise V1 shots into
`SourceAssets/generated/cities/kharis_prime/`:
  1. `khp_v1_1_canyon_oasis_mega_aerial.jpg`
  2. `khp_v1_2_grand_bazaar_promenade_and_tram.jpg`
  3. `khp_v1_3_shaded_desert_back_alley_eye_level.jpg`
  4. `khp_v1_4_mesa_neighborhood_patch_eye_level.jpg`
  5. `khp_v1_5_canyon_maglev_viaduct_and_starport.jpg`
  6. `khp_v1_6_desert_dusk_illuminated_canyon.jpg`

Usage (ALWAYS run on AWS NVIDIA L4 GPU workstation — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_kharis_prime.py \
      --sync-in Content/Places/kharis_prime_v1.json \
      --sync-out SourceAssets/generated/cities/kharis_prime -- --samples 44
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
from loc_kit import groundworks_kit as gw  # noqa: E402
from loc_kit import homestead_v3_kit as hs3  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import micro_kit_hangar_armory as mkh  # noqa: E402
from loc_kit import micro_kit_high_society as mkhs  # noqa: E402
from loc_kit import micro_kit_living_civic as mkl  # noqa: E402
from loc_kit import micro_kit_transit_systems as mktr  # noqa: E402
from loc_kit import micro_kit_underworld_grunge as mku  # noqa: E402
from loc_kit import micro_kit_urban_streetscape as mkst  # noqa: E402
from loc_kit import mine_v3_kit as mn3  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import refinery_v3_kit as rf3  # noqa: E402
from loc_kit import shanty_v2_components as sh2  # noqa: E402
from loc_kit import shanty_v3_kit as sh3  # noqa: E402
from loc_kit import starport_town_v2_kit as st2  # noqa: E402
from loc_kit import urban_street_kit as urb  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402
from sites.kharis_prime_city_builder import (  # noqa: E402
    CITADEL_ORIGIN,
    CITADEL_YAW,
    DESERT_ALLEY_ORIGIN,
    DESERT_ALLEY_YAW,
    NEIGHBORHOOD_PATCHES,
    PROMENADE_ORIGIN,
    PROMENADE_YAW,
    STARPORT_ORIGIN,
    STARPORT_YAW,
    VISTA_PATCH_ID,
    VISTA_PATCH_ORIGIN,
    VISTA_PATCH_YAW,
    WATER_Z,
    SpatialOccupancy,
    canyon_signed_dist,
    is_water,
    kharis_terrain_z,
    local_to_world,
    terrace_z,
    urban_crust_weight,
    urban_density,
)

OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "cities", "kharis_prime")
SITE_JSON = os.path.join(PROJECT, "Content", "Places", "kharis_prime_v1.json")


# ===========================================================================
# 1. Cycles GPU Setup (NVIDIA OptiX + GPU OIDN + AgX)
# ===========================================================================
def configure_cycles_render(
    scene: bpy.types.Scene,
    *,
    width: int = 1600,
    height: int = 900,
    samples: int = 44,
    exposure: float = 0.04,
) -> dict[str, Any]:
    info = pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.020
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
    scene.render.image_settings.quality = 94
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
    lens: float = 20.0,
    clip_end: float = 42000.0,
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("KHP_Cam")
    cam_data.lens = float(lens)
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.14
    cam_data.clip_end = float(clip_end)
    cam_obj = bpy.data.objects.new("KHP_Cam", cam_data)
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


def setup_desert_sky(scene: bpy.types.Scene, *, dusk: bool = False) -> None:
    """Rich arid desert golden-hour sky (warm dusty ochre horizon -> deep cerulean-amber zenith)
    and dramatic warm sunset / desert violet-indigo dusk sky for Shot 6!"""
    world = bpy.data.worlds.get("KHP_World") or bpy.data.worlds.new("KHP_World")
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
        bg.inputs["Strength"].default_value = 1.28
        elts[0].position = 0.0
        elts[0].color = (0.36, 0.22, 0.14, 1.0)
        elts[1].position = 0.45
        elts[1].color = (1.00, 0.78, 0.52, 1.0)
        e2 = ramp.color_ramp.elements.new(0.58)
        e2.color = (0.64, 0.76, 0.88, 1.0)
        e3 = ramp.color_ramp.elements.new(0.86)
        e3.color = (0.14, 0.34, 0.62, 1.0)
    else:
        bg.inputs["Strength"].default_value = 0.62
        elts[0].position = 0.0
        elts[0].color = (0.042, 0.020, 0.024, 1.0)
        elts[1].position = 0.44
        elts[1].color = (0.88, 0.36, 0.14, 1.0)
        e2 = ramp.color_ramp.elements.new(0.55)
        e2.color = (0.28, 0.14, 0.24, 1.0)
        e3 = ramp.color_ramp.elements.new(0.78)
        e3.color = (0.04, 0.055, 0.13, 1.0)

    mr = pbr._map_range(nt, sep.outputs["Z"], -0.18, 0.65, 0.0, 1.0, loc=(-220, 40), clamp=True)
    nt.links.new(mr, ramp.inputs["Fac"])

    n_cl = nt.nodes.new("ShaderNodeTexNoise")
    n_cl.location = (-360, -240)
    n_cl.inputs["Scale"].default_value = 2.6
    n_cl.inputs["Detail"].default_value = 5.0
    n_cl.inputs["Roughness"].default_value = 0.52
    nt.links.new(tc.outputs["Generated"], n_cl.inputs["Vector"])
    cl_mask = pbr._map_range(nt, n_cl.outputs["Fac"], 0.54, 0.82, 0.0, 0.32 if not dusk else 0.24, loc=(-120, -240), clamp=True)
    cl_alt = pbr._map_range(nt, sep.outputs["Z"], 0.06, 0.28, 0.0, 1.0, loc=(-120, -420), clamp=True)
    cl_fac = pbr._math(nt, "MULTIPLY", cl_mask, cl_alt, loc=(60, -240), use_clamp=True)
    cl_col = (1.00, 0.88, 0.72) if not dusk else (0.78, 0.32, 0.20)
    sky_col = pbr._mix_rgba(nt, "MIX", cl_fac, ramp.outputs["Color"], cl_col, loc=(220, 60))
    nt.links.new(sky_col, bg.inputs["Color"])


# ===========================================================================
# 2. Infinite-Horizon Red-Rock Desert Canyon, Stratified Mesas & Turquoise Oasis Water
# ===========================================================================
def render_desert_terrain_z(x: float, y: float) -> float:
    """Analytical red-rock desert canyon terrain extending seamlessly to ±24 km with craggy
    Monument-Valley-style flat-topped red-sandstone spires & mesas on the horizon (ZERO cutoff!)."""
    z = kharis_terrain_z(x, y)
    r = math.hypot(x, y)
    # Add crisp fractured rocky crag detail on surrounding canyon rims & mesas (outside town footprint!)
    if r > 780.0 and z > 36.0:
        crag_w = min(1.0, (r - 780.0) / 360.0) * min(1.0, (z - 36.0) / 45.0)
        crag = (
            9.5 * abs(math.sin(x / 185.0 + 0.6 * math.cos(y / 170.0)))
            + 5.2 * math.cos((x * 0.78 - y * 0.62) / 92.0)
            + 2.8 * math.sin((x * 0.45 + y * 0.89) / 46.0)
        )
        z += crag_w * (crag - 6.0)
    if r > 2800.0:
        ft = min(1.0, (r - 2800.0) / 5200.0)
        ft_s = ft * ft * (3.0 - 2.0 * ft)
        # Sweeping arid badlands ridges & far distant flat-topped mesas out to 24 km
        m1 = 1.0 - abs(math.sin(x / 2400.0 + 0.4 * math.cos(y / 2100.0)))
        m2 = 1.0 - abs(math.cos((x * 0.65 - y * 0.75) / 1450.0))
        mesa_band = min(1.0, max(0.0, (0.62 * m1 + 0.38 * m2 - 0.36) * 2.2))
        mesa_band = mesa_band * mesa_band * (3.0 - 2.0 * mesa_band)
        z += ft_s * (40.0 + 275.0 * mesa_band)
    return z


def build_kharis_desert_landscape_material(name: str, *, dusk: bool = False) -> bpy.types.Material:
    """Photoreal layered desert canyon shader using real scanned PBR textures (`red_cliff_rock`,
    `desert_dirt`, `sandstone_block`) with horizontal red-rock sedimentary strata bands, sunlit ochre
    sand drifts, wet turquoise-oasis silt banks, and compacted sandstone town hardpan!"""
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
    out.location = (1820, 80)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1500, 80)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Metallic"].default_value = 0.0
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.28)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1600, -80)
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-1320, 140)
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-1320, -140)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    attr_urb = nt.nodes.new("ShaderNodeAttribute")
    attr_urb.attribute_name = "UrbanCrust"
    attr_urb.location = (-1320, -760)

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
    t_dirt_col = _box_tex(dirt_maps.get("col"), 0.048, "sRGB", (-920, -40))
    t_dirt_nor = _box_tex(dirt_maps.get("nor_gl"), 0.048, "Non-Color", (-920, -340))
    t_sand_col = _box_tex(sand_maps.get("col"), 0.095, "sRGB", (-920, -640))

    # Macro organic terrain noise + anisotropic horizontally-bedded geological rock noise (ZERO periodic sine stripes!)
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-1040, 860)
    n_macro.inputs["Scale"].default_value = 0.0014
    n_macro.inputs["Detail"].default_value = 7.0
    n_macro.inputs["Roughness"].default_value = 0.62
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    # Horizontally-stretched 3D geological sedimentary noise (organic Utah/Wadi Rum sandstone bedding, NOT candy-cane bands!)
    mp_strata = nt.nodes.new("ShaderNodeMapping")
    mp_strata.location = (-1040, 1120)
    mp_strata.inputs["Scale"].default_value = (0.0016, 0.0016, 0.022)
    nt.links.new(geom.outputs["Position"], mp_strata.inputs["Vector"])

    n_strata = nt.nodes.new("ShaderNodeTexNoise")
    n_strata.location = (-780, 1120)
    n_strata.inputs["Scale"].default_value = 1.0
    n_strata.inputs["Detail"].default_value = 10.0
    n_strata.inputs["Roughness"].default_value = 0.68
    n_strata.inputs["Distortion"].default_value = 0.42
    nt.links.new(mp_strata.outputs["Vector"], n_strata.inputs["Vector"])

    z_band = pbr._mix_float(nt, 0.38, n_strata.outputs["Fac"], n_macro.outputs["Fac"], loc=(-420, 960))

    # Organic Utah / Wadi Rum Red-Rock Cliff Palette (deep weathered rust-ochre -> warm terracotta -> sun-baked sandstone!)
    strata_ramp = nt.nodes.new("ShaderNodeValToRGB")
    strata_ramp.location = (-100, 860)
    se = strata_ramp.color_ramp.elements
    if not dusk:
        se[0].position = 0.24
        se[0].color = (0.36, 0.16, 0.09, 1.0)
        se[1].position = 0.48
        se[1].color = (0.54, 0.27, 0.15, 1.0)
        s2 = strata_ramp.color_ramp.elements.new(0.68)
        s2.color = (0.66, 0.39, 0.23, 1.0)
        s3 = strata_ramp.color_ramp.elements.new(0.86)
        s3.color = (0.76, 0.54, 0.34, 1.0)
    else:
        se[0].position = 0.24
        se[0].color = (0.14, 0.058, 0.036, 1.0)
        se[1].position = 0.50
        se[1].color = (0.28, 0.120, 0.062, 1.0)
        s2 = strata_ramp.color_ramp.elements.new(0.80)
        s2.color = (0.42, 0.21, 0.11, 1.0)
    nt.links.new(z_band, strata_ramp.inputs["Fac"])

    # Combine scanned red_cliff_rock texture with organic fractured cliff strata
    cliff_col = (
        pbr._mix_rgba(nt, "MULTIPLY", 0.78, strata_ramp.outputs["Color"], t_red_col.outputs["Color"], loc=(180, 620))
        if t_red_col is not None
        else strata_ramp.outputs["Color"]
    )
    # Desert floor sun-baked ochre sand & subtle wind-drift macro variation (eliminates flat beige!)
    sand_a = (0.64, 0.42, 0.25) if not dusk else (0.26, 0.15, 0.085)
    sand_b = (0.80, 0.56, 0.34) if not dusk else (0.36, 0.21, 0.12)
    sand_var = pbr._mix_rgba(nt, "MIX", n_macro.outputs["Fac"], sand_a, sand_b, loc=(-80, 260))
    floor_col = (
        pbr._mix_rgba(nt, "MULTIPLY", 0.80, sand_var, t_dirt_col.outputs["Color"], loc=(180, 260))
        if t_dirt_col is not None
        else sand_var
    )
    # Slope mask: steep canyon cliffs & mesas -> fractured red sandstone rock; flat floors -> sunlit desert dirt
    cliff_mask = pbr._map_range(nt, sep_n.outputs["Z"], 0.66, 0.92, 1.0, 0.0, loc=(-240, 120), clamp=True)
    # Gently blend higher mesa escarpments & ridges into richer rust-ochre sandstone
    alt_red = pbr._map_range(nt, sep_p.outputs["Z"], 48.0, 140.0, 0.0, 0.55, loc=(-240, -60), clamp=True)
    rock_fac = pbr._math(nt, "MAXIMUM", cliff_mask, alt_red, loc=(0, 80), use_clamp=True)
    base_col = pbr._mix_rgba(nt, "MIX", rock_fac, floor_col, cliff_col, loc=(420, 380))

    # Wet darkened sandstone silt right along the turquoise oasis shoreline (`Z in [1.5..4.2 m]`)
    wet_mask = pbr._map_range(nt, sep_p.outputs["Z"], 1.8, 4.4, 0.75, 0.0, loc=(180, -140), clamp=True)
    wet_col = (0.24, 0.16, 0.10) if not dusk else (0.09, 0.06, 0.04)
    col_with_shore = pbr._mix_rgba(nt, "MIX", wet_mask, base_col, wet_col, loc=(680, 240))

    # Compacted desert sandstone town hardpan under our hub & 7 paved hamlets (`UrbanCrust`)
    urb_tint = (0.64, 0.46, 0.30) if not dusk else (0.26, 0.18, 0.11)
    urb_col = (
        pbr._mix_rgba(nt, "MULTIPLY", 0.70, urb_tint, t_sand_col.outputs["Color"], loc=(460, -480))
        if t_sand_col is not None
        else urb_tint
    )
    urb_fac = pbr._math(nt, "MULTIPLY", attr_urb.outputs["Fac"], 0.82, loc=(680, -480), use_clamp=True)
    final_col = pbr._mix_rgba(nt, "MIX", urb_fac, col_with_shore, urb_col, loc=(980, 180))
    nt.links.new(final_col, bsdf.inputs["Base Color"])

    # Roughness: dry matte desert dust/sandstone (`0.82–0.92`), glossy wet oasis edge (`0.22`)
    rough_dry = pbr._map_range(nt, n_macro.outputs["Fac"], 0.2, 0.8, 0.80, 0.94, loc=(680, -140), clamp=True)
    rough_final = pbr._mix_float(nt, wet_mask, rough_dry, 0.24, loc=(980, -120))
    nt.links.new(rough_final, bsdf.inputs["Roughness"])

    # Layered scanned normal bump (red rock on cliffs, rippled desert dirt on flats)
    if t_red_nor is not None and t_dirt_nor is not None:
        mix_nor = pbr._mix_rgba(nt, "MIX", rock_fac, t_dirt_nor.outputs["Color"], t_red_nor.outputs["Color"], loc=(680, -300))
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (1040, -300)
        nmap.inputs["Strength"].default_value = 0.78
        nt.links.new(mix_nor, nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def build_kharis_oasis_water_material(name: str, *, dusk: bool = False) -> bpy.types.Material:
    """Jewel-like sunlit turquoise desert oasis aquifer water shader w/ fine wind-ripple micro-normal."""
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

    bsdf.inputs["Base Color"].default_value = (0.015, 0.125, 0.145, 1.0) if not dusk else (0.008, 0.055, 0.075, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.055 if not dusk else 0.040
    bsdf.inputs["Metallic"].default_value = 0.02
    bsdf.inputs["IOR"].default_value = 1.333
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.72
        bsdf.inputs["Coat Roughness"].default_value = 0.025

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-560, -180)
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.location = (-280, -140)
    n1.inputs["Scale"].default_value = 0.48
    n1.inputs["Detail"].default_value = 7.0
    n1.inputs["Roughness"].default_value = 0.56
    nt.links.new(geom.outputs["Position"], n1.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (120, -160)
    bump.inputs["Strength"].default_value = 0.11
    bump.inputs["Distance"].default_value = 0.10
    nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_kharis_desert_terrain(col: bpy.types.Collection, *, dusk: bool = False) -> None:
    """Multi-resolution seamless red-rock desert canyon, mesas & horizon terrain + turquoise oasis aquifer plane."""
    # High-detail inner canyon grid (`-1050..+1050` at ~6.5 m) + medium mesa ring (`-3600..+3600`) + horizon (`-22km..+22km`)
    xs_in = [round(-1040.0 + i * (2080.0 / 260.0), 2) for i in range(261)]
    ys_in = [round(-920.0 + i * (1840.0 / 230.0), 2) for i in range(231)]
    # Outer graded rings extending smoothly to ±22,000 m
    ring_steps = [1180, 1360, 1580, 1840, 2150, 2550, 3050, 3650, 4400, 5400, 6800, 8800, 11800, 16000, 22000]
    xs = sorted([-v for v in reversed(ring_steps)] + xs_in + ring_steps)
    ys = sorted([-v for v in reversed(ring_steps)] + ys_in + ring_steps)

    nx, ny = len(xs), len(ys)
    bm = bmesh.new()
    urb_layer = bm.loops.layers.float.new("UrbanCrust")

    verts = [[None] * nx for _ in range(ny)]
    u_weights = [[0.0] * nx for _ in range(ny)]
    for iy, y in enumerate(ys):
        for ix, x in enumerate(xs):
            z = render_desert_terrain_z(x, y)
            verts[iy][ix] = bm.verts.new((x, y, z))
            if abs(x) < 1100.0 and abs(y) < 1000.0:
                u_weights[iy][ix] = urban_crust_weight(x, y)

    for iy in range(ny - 1):
        for ix in range(nx - 1):
            v00 = verts[iy][ix]
            v10 = verts[iy][ix + 1]
            v11 = verts[iy + 1][ix + 1]
            v01 = verts[iy + 1][ix]
            f = bm.faces.new((v00, v10, v11, v01))
            f.smooth = True
            ws = (u_weights[iy][ix], u_weights[iy][ix + 1], u_weights[iy + 1][ix + 1], u_weights[iy + 1][ix])
            for lp, wv in zip(f.loops, ws):
                lp[urb_layer] = wv

    mesh = bpy.data.meshes.new("KHP_DesertCanyonTerrain")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(build_kharis_desert_landscape_material(f"KHP_Landscape_{'Dusk' if dusk else 'Day'}", dusk=dusk))
    col.objects.link(bpy.data.objects.new("KHP_DesertCanyonTerrain", mesh))

    # Turquoise Oasis Aquifer Water Plane (`Z = WATER_Z = 2.0 m`) strictly spanning the canyon basin
    w_bm = bmesh.new()
    bmesh.ops.create_grid(
        w_bm, x_segments=24, y_segments=24, size=3400.0,
        matrix=Matrix.Translation(Vector((0.0, 0.0, WATER_Z))),
    )
    w_mesh = bpy.data.meshes.new("KHP_OasisAquiferWater")
    w_bm.to_mesh(w_mesh)
    w_bm.free()
    w_mesh.shade_smooth()
    w_mesh.materials.append(build_kharis_oasis_water_material(f"KHP_OasisWater_{'Dusk' if dusk else 'Day'}", dusk=dusk))
    col.objects.link(bpy.data.objects.new("KHP_OasisAquiferWater", w_mesh))


# ===========================================================================
# 3. Warm Desert Sandstone / Ochre / Weathered-Bronze Material Harmonizer & Signage Remap
# ===========================================================================
def apply_desert_dust_harmonization(meshes: list[bpy.types.Mesh]) -> int:
    """Warms temperate concrete/limestone/slate materials on shared kits (`urb_`, `gw_`, `cdi_`,
    `cdi2_`, `cdi3_`, `st2_`, `mktr_`, `mkst_`) into sun-baked Kharis sandstone, dusty ochre,
    and weathered bronze — leaving emissives, signage atlases, glass, foliage & water untouched!"""
    seen_mats: set[bpy.types.Material] = set()
    for mesh in meshes:
        for m in mesh.materials:
            if m is not None:
                seen_mats.add(m)

    adjusted = 0
    for mat in seen_mats:
        mn = mat.name.lower()
        if not mat.use_nodes or mat.node_tree is None:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue

        # A. Dusty Kharis Courtyard Seam Override: turn bright white LED paver grids (`gw_emi_*`) into matte dusty bronze-sandstone mortar!
        if ("khp_gw_" in mn or "gw_emi" in mn) and ("emi_warm" in mn or "emi_cyan" in mn):
            bc = bsdf.inputs.get("Base Color")
            ec = bsdf.inputs.get("Emission Color")
            es = bsdf.inputs.get("Emission Strength")
            if bc is not None and not bc.is_linked:
                bc.default_value = (0.38, 0.28, 0.19, 1.0)
            if ec is not None and not ec.is_linked:
                ec.default_value = (0.38, 0.28, 0.19, 1.0)
            if es is not None and not es.is_linked:
                es.default_value = 0.0
            rg = bsdf.inputs.get("Roughness")
            if rg is not None and not rg.is_linked:
                rg.default_value = 0.84
            adjusted += 1
            continue

        # B. Weathered Desert Rail Viaduct Override: tone down neon-cyan highway rails (`urb_emicyan`) to subtle warm amber beacons!
        if "urb_emicyan" in mn or "urb_emiemerald" in mn:
            bc = bsdf.inputs.get("Base Color")
            ec = bsdf.inputs.get("Emission Color")
            es = bsdf.inputs.get("Emission Strength")
            if bc is not None and not bc.is_linked:
                bc.default_value = (0.78, 0.44, 0.16, 1.0)
            if ec is not None and not ec.is_linked:
                ec.default_value = (1.00, 0.56, 0.18, 1.0)
            if es is not None and not es.is_linked:
                es.default_value = 1.15
            adjusted += 1
            continue

        if any(tok in mn for tok in (
            "emi", "glow", "signage", "screen", "ui_", "glass", "water", "foliage", "maple",
            "orn_", "blossom", "palm", "olive", "solar_pv", "sh3_", "sh2_", "hs3_", "khp_",
        )):
            continue
        # Skip emissive materials
        es = bsdf.inputs.get("Emission Strength")
        if es is not None and (es.is_linked or es.default_value > 0.15):
            continue

        # Inject a clean warm desert sandstone/terracotta Color Mix multiply-tint before BSDF Base Color
        bc = bsdf.inputs.get("Base Color")
        if bc is None:
            continue
        if any(tok in mn for tok in ("slate", "basalt", "steel", "gunmetal", "iron", "dark", "tram", "maglev", "viaduct")):
            # Warm weathered desert iron-bronze & dusty basalt (eliminates cold blue-grey!)
            desert_tint = (0.96, 0.78, 0.62, 1.0)
            fac = 0.52
        elif any(tok in mn for tok in ("concrete", "sidewalk", "curb", "plaza", "paver", "asphalt", "retaining", "terrace", "plinth")):
            # Sun-baked warm ochre desert sandstone paving & retaining walls
            desert_tint = (0.98, 0.74, 0.50, 1.0)
            fac = 0.64
        else:
            # Sun-bleached warm Tatooine limestone / adobe stucco / terracotta
            desert_tint = (1.00, 0.80, 0.58, 1.0)
            fac = 0.55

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
        # Slightly increase dusty desert roughness on painted/concrete surfaces
        rg = bsdf.inputs.get("Roughness")
        if rg is not None and not rg.is_linked:
            rg.default_value = min(0.92, rg.default_value + 0.08)
        adjusted += 1
    return adjusted


def upgrade_kharis_urban_signage(
    urb_cache: dict[str, bpy.types.Mesh],
    reg_cache: dict[str, bpy.types.Mesh],
    mkst_cache: dict[str, bpy.types.Mesh] | None = None,
) -> None:
    """Remaps ALL signage cleanly for planet Kharis (ZERO legacy `HYDRO-DOME A`, ZERO `MERIDIAN` / `EMERALD` Arden names!):
      1. `cdi2_interior_covered_market_bazaar_24m` legacy `HYDRO-DOME A` -> crisp 2K **`GRAND BAZAAR`**!
      2. `cdi3_*` & `mkst_*` polygons targeting `meridian_cafe` -> **`starport_lounge`** (or **`grand_bazaar`** on food carts!)
         and `emerald_terrace` -> **`apartments_01_24`**!
      3. `urb_shopfront_arcade_24m` fascia signs -> Kharis bazaar storefronts!"""
    cdi3_mats = cdi3.build_cdi3_materials(twilight=False)
    urban_mat = cdi3_mats.get("cdi3_urban_signage_plate")
    if urban_mat is None:
        return

    def _remap_polys(mesh: bpy.types.Mesh, slot_idx: int, region_fn) -> None:
        uv_layer = mesh.uv_layers.active.data
        for poly in mesh.polygons:
            if poly.material_index != slot_idx:
                continue
            reg_key = region_fn(poly)
            if reg_key is None:
                continue
            u0, v0, u1, v1 = cdi3.get_urban_signage_uv(reg_key)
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

    def _replace_uv_region(mesh: bpy.types.Mesh, from_key: str, to_key: str) -> None:
        if mesh is None or not mesh.uv_layers:
            return
        fu0, fv0, fu1, fv1 = cdi3.get_urban_signage_uv(from_key)
        tu0, tv0, tu1, tv1 = cdi3.get_urban_signage_uv(to_key)
        uv_layer = mesh.uv_layers.active.data
        sign_slots = {
            mi for mi, mat in enumerate(mesh.materials)
            if mat is not None and ("signage" in mat.name.lower() or "urban" in mat.name.lower())
        }
        if not sign_slots:
            return
        for poly in mesh.polygons:
            if poly.material_index not in sign_slots:
                continue
            lidxs = list(poly.loop_indices)
            cu = sum(uv_layer[li].uv.x for li in lidxs) / max(1, len(lidxs))
            cv = sum(uv_layer[li].uv.y for li in lidxs) / max(1, len(lidxs))
            if (fu0 - 0.015 <= cu <= fu1 + 0.015) and (fv0 - 0.015 <= cv <= fv1 + 0.015):
                fdu = max(1e-5, fu1 - fu0)
                fdv = max(1e-5, fv1 - fv0)
                for li in lidxs:
                    tx = max(0.0, min(1.0, (uv_layer[li].uv.x - fu0) / fdu))
                    ty = max(0.0, min(1.0, (uv_layer[li].uv.y - fv0) / fdv))
                    uv_layer[li].uv.x = tu0 + tx * (tu1 - tu0)
                    uv_layer[li].uv.y = tv0 + ty * (tv1 - tv0)

    # 1. Wave 2 Covered Market Bazaar -> `GRAND BAZAAR` (fixes legacy `HYDRO-DOME A` sign!)
    bazaar_mesh = reg_cache.get("cdi2_interior_covered_market_bazaar_24m")
    if bazaar_mesh is not None and bazaar_mesh.uv_layers:
        for mi, mat in enumerate(bazaar_mesh.materials):
            if mat is not None and "signage" in mat.name.lower():
                bazaar_mesh.materials[mi] = urban_mat
                _remap_polys(bazaar_mesh, mi, lambda _p: "grand_bazaar")
                break

    # 2. Remap Arden-specific city names (`meridian_cafe`, `emerald_terrace`, `harbor_guild`, `embassy_pavilion`) cleanly on Kharis!
    for mid, msh in reg_cache.items():
        _replace_uv_region(msh, "meridian_cafe", "starport_lounge")
        _replace_uv_region(msh, "emerald_terrace", "apartments_01_24")
        _replace_uv_region(msh, "harbor_guild", "blackmarket_salvage")
        _replace_uv_region(msh, "embassy_pavilion", "starport_lounge")

    if mkst_cache:
        for mid, msh in mkst_cache.items():
            _replace_uv_region(msh, "meridian_cafe", "grand_bazaar" if "cart" in mid else "starport_lounge")
            _replace_uv_region(msh, "emerald_terrace", "apartments_01_24")

    # 3. Urban shopfront arcade -> crisp desert bazaar banners (ZERO Meridian text!)
    arcade_regions = ["grand_bazaar", "blackmarket_salvage", "starport_lounge", "med_clinic"]
    for mkey in ("urb_shopfront_arcade_24m", "urb_shopfront_arcade_24m__v1", "urb_shopfront_arcade_24m__v2"):
        amesh = urb_cache.get(mkey)
        if amesh is None or not amesh.uv_layers:
            continue
        for mi, mat in enumerate(amesh.materials):
            if mat is not None and "signage" in mat.name.lower():
                amesh.materials[mi] = urban_mat
                def _bay_reg(poly, _m=amesh):
                    cx = sum(_m.vertices[vi].co.x for vi in poly.vertices) / max(1, len(poly.vertices))
                    bay_i = int(max(0, min(3, math.floor((cx + 12.0) / 6.0))))
                    return arcade_regions[bay_i % len(arcade_regions)]
                _remap_polys(amesh, mi, _bay_reg)
                break


# ===========================================================================
# 4. In-Memory Multi-Kit Cache Loader (100% of `kharis_prime_v1.json` Parts!)
# ===========================================================================
def build_all_kharis_mesh_caches(used_pids: set[str], *, eyelevel_detail: bool = True) -> dict[str, bpy.types.Mesh]:
    """Dynamically builds ONLY the exact meshes referenced in `kharis_prime_v1.json` across ALL kits
    (`shanty_v3`, `shanty_v2`, `homestead_v3`, `starport_town_v2`, `refinery_v3`, `mine_v3`,
    `groundworks_kit`, `urban_street_kit`, `city_diversity_interiors` Waves 1–3, and ALL 7 micro-kits
    including all 24 `mkst_*` urban streetscape parts!)."""
    cache: dict[str, bpy.types.Mesh] = {}
    harmonize_list: list[bpy.types.Mesh] = []

    # A. Urban Street Kit (only needed parts: plinth, back_alley, quay, viaduct, shopfront_arcade)
    urb_cache = urb.build_urban_street_cache(twilight=False)
    for k, m in urb_cache.items():
        m.use_fake_user = True
        cache[k] = m
        harmonize_list.append(m)

    # B. Groundworks Kit
    gw_ids = sorted(pid for pid in used_pids if pid.startswith("gw_"))
    if gw_ids:
        gw_mats = gw.build_groundworks_materials(prefix="KHP_GW_Day")
        gw_c, _ = gw.build_groundworks_kit_cache(gw_mats, part_ids=gw_ids, verbose=False)
        for k, m in gw_c.items():
            m.use_fake_user = True
            cache[k] = m
            harmonize_list.append(m)

    # C. City Diversity & Walkable Interiors (Waves 1, 2, 3)
    reg_cache: dict[str, bpy.types.Mesh] = {}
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
                reg_cache[k] = m
                harmonize_list.append(m)

    # (Urban signage remap runs AFTER `mkst_*` meshes are built below so street-food carts remap cleanly too!)

    # D. Native Desert Frontier Kits (`shanty_v3`, `shanty_v2` biome="kharis", `homestead_v3` frontier, `starport_town_v2`, `refinery_v3`, `mine_v3`)
    if any(pid.startswith("sh3_") for pid in used_pids):
        sh3_mats = sh3.build_sh3_materials("frontier_arid", twilight=False)
        sh3_c, _ = sh3.build_shanty_v3_cache(sh3_mats, verbose=False)
        for k, m in sh3_c.items():
            if k in used_pids:
                m.use_fake_user = True
                cache[k] = m

    sh2_ids = sorted(pid for pid in used_pids if pid.startswith("sh2_"))
    for sid in sh2_ids:
        vis_obj, col_obj, _meta = sh2.build_sh2_component(sid, biome="kharis")
        m = vis_obj.data
        m.use_fake_user = True
        cache[sid] = m
        bpy.data.objects.remove(vis_obj, do_unlink=True)
        if col_obj is not None:
            bpy.data.objects.remove(col_obj, do_unlink=True)

    hs3_ids = sorted(pid for pid in used_pids if pid.startswith("hs3_"))
    if hs3_ids:
        hs3_c, _, _ = hs3.build_hs3_kit_cache("frontier", twilight=False, part_ids=hs3_ids, verbose=False)
        for k, m in hs3_c.items():
            m.use_fake_user = True
            cache[k] = m

    if any(pid.startswith("st2_") for pid in used_pids):
        st2_mats = st2.build_starport_town_v2_materials("frontier_civic")
        st2_c, _ = st2.build_starport_town_v2_kit_cache(st2_mats, verbose=False)
        for k, m in st2_c.items():
            if k in used_pids:
                m.use_fake_user = True
                cache[k] = m
                harmonize_list.append(m)

    if any(pid.startswith("rf3_") for pid in used_pids):
        rf3_mats = rf3.build_refinery_v3_materials("frontier_arid")
        rf3_c, _ = rf3.build_refinery_v3_kit_cache(rf3_mats, verbose=False)
        for k, m in rf3_c.items():
            if k in used_pids:
                m.use_fake_user = True
                cache[k] = m

    if any(pid.startswith("mn3_") for pid in used_pids):
        mn3_mats = mn3.build_mine_v3_materials("megamine")
        mn3_c, _ = mn3.build_mine_v3_kit_cache(mn3_mats, verbose=False)
        for k, m in mn3_c.items():
            if k in used_pids:
                m.use_fake_user = True
                cache[k] = m
                harmonize_list.append(m)

    # E. ALL 7 Active Tier-1 Hyper-Detail Micro-Kits (incl. ALL 24 `mkst_*` urban streetscape parts!)
    mktr_ids = sorted(pid for pid in used_pids if pid.startswith("mktr_"))
    if mktr_ids:
        mktr_mats = mktr.build_theme_materials("concord_transit", climate="arid", climate_amount=0.34, wealth=0.45, wear=0.58)
        for k, m in mktr.build_transit_cache(mktr_mats, part_ids=mktr_ids, verbose=False).items():
            m.use_fake_user = True
            cache[k] = m
            harmonize_list.append(m)

    mkst_cache: dict[str, bpy.types.Mesh] = {}
    if eyelevel_detail:
        mkst_ids = sorted(pid for pid in used_pids if pid.startswith("mkst_"))
        if mkst_ids:
            mkst_mats = mkst.build_theme_materials("arden_civic", climate="arid", climate_amount=0.35, wealth=0.52, wear=0.50)
            for k, m in mkst.build_streetscape_cache(mkst_mats, part_ids=mkst_ids, verbose=False).items():
                m.use_fake_user = True
                cache[k] = m
                mkst_cache[k] = m
                harmonize_list.append(m)

        mkf_ids = sorted(pid for pid in used_pids if pid.startswith("mkf_"))
        if mkf_ids:
            mkf_mats = mkf.build_theme_materials("frontier_arid", climate="arid", climate_amount=0.38, wealth=0.42, wear=0.58)
            for k, m in mkf.build_micro_kit_frontier_cache(mkf_mats, part_ids=mkf_ids, verbose=False).items():
                m.use_fake_user = True
                cache[k] = m

        mku_ids = sorted(pid for pid in used_pids if pid.startswith("mku_"))
        if mku_ids:
            mku_mats = mku.build_theme_materials("underworld_alley", climate="arid", climate_amount=0.35, wealth=0.35, wear=0.65)
            for k, m in mku.build_underworld_cache(mku_mats, part_ids=mku_ids, verbose=False).items():
                m.use_fake_user = True
                cache[k] = m

        mkl_ids = sorted(pid for pid in used_pids if pid.startswith("mkl_"))
        if mkl_ids:
            mkl_mats = mkl.build_theme_materials("megacity_vesper", climate="arid", climate_amount=0.34, wealth=0.48, wear=0.54)
            for k, m in mkl.build_living_civic_cache(mkl_mats, part_ids=mkl_ids, verbose=False).items():
                m.use_fake_user = True
                cache[k] = m
                harmonize_list.append(m)

        mkh_ids = sorted(pid for pid in used_pids if pid.startswith("mkh_"))
        if mkh_ids:
            mkh_mats = mkh.build_theme_materials("military_outpost", climate="arid", climate_amount=0.35, wealth=0.42, wear=0.62)
            for k, m in mkh.build_hangar_armory_cache(mkh_mats, part_ids=mkh_ids, verbose=False).items():
                m.use_fake_user = True
                cache[k] = m

        mkhs_ids = sorted(pid for pid in used_pids if pid.startswith("mkhs_"))
        if mkhs_ids:
            mkhs_mats = mkhs.build_theme_materials("concord_capitol", climate="arid", climate_amount=0.30, wealth=0.58, wear=0.48)
            for k, m in mkhs.build_high_society_cache(mkhs_mats, part_ids=mkhs_ids, verbose=False).items():
                m.use_fake_user = True
                cache[k] = m
                harmonize_list.append(m)

    # Remap `GRAND BAZAAR` + replace Arden-specific `MERIDIAN`/`EMERALD` signs cleanly across `urb_`, `cdi*`, `mkst_`!
    upgrade_kharis_urban_signage(urb_cache, reg_cache, mkst_cache)

    # Harmonize shared temperate kits seamlessly into warm Kharis sandstone, dusty terracotta & weathered bronze!
    n_harm = apply_desert_dust_harmonization(harmonize_list)
    print(f"[preview_kharis_prime] Built {len(cache)} unique meshes | desert-harmonized {n_harm} shared materials", flush=True)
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
    name: str = "Inst",
) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler((math.radians(roll_deg), math.radians(pitch_deg), math.radians(yaw_deg)), "XYZ")
    obj.scale = Vector((scale, scale, scale)) if isinstance(scale, (int, float)) else Vector(scale)
    col.objects.link(obj)
    return obj


# ===========================================================================
# 5. Real Sculpted Desert-Weathered Wyvern V4.5 Starships & Canyon Scree Boulders / Oasis Palms
# ===========================================================================
class DesertWyvernLoader:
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
        self.m_primary = pbr.get_layered_material("KHP_WyvPrimary", "painted_steel", tint=(0.76, 0.64, 0.48), climate="arid", climate_amount=0.35, wealth=0.45, wear=0.58, uv_scale=0.5, triplanar=True)
        self.m_secondary = pbr.get_layered_material("KHP_WyvSecondary", "brushed_titanium", tint=(0.36, 0.30, 0.25), climate="arid", climate_amount=0.30, wealth=0.42, wear=0.60, uv_scale=0.5, triplanar=True)
        self.m_accent = pbr.get_layered_material("KHP_WyvAccent", "painted_steel", tint=(0.78, 0.36, 0.14), climate="arid", climate_amount=0.25, wealth=0.48, wear=0.55, uv_scale=0.6, triplanar=True)
        self.m_dark = pbr.get_layered_material("KHP_WyvDark", "brushed_titanium", tint=(0.18, 0.16, 0.15), climate="arid", climate_amount=0.25, wealth=0.45, wear=0.58, uv_scale=0.6, triplanar=True)

    def _remap(self, mname: str) -> bpy.types.Material:
        ml = mname.lower()
        if "glass" in ml:
            return pbr.get_glass_material("KHP_WyvGlass", tint=(0.14, 0.20, 0.24), roughness=0.06, ior=1.52)
        if "engine" in ml or "glow" in ml:
            return pbr.get_emissive_material("KHP_WyvEngine", (1.00, 0.56, 0.18), strength=14.0)
        if "light_red" in ml:
            return pbr.get_emissive_material("KHP_WyvRed", (1.00, 0.16, 0.08), strength=9.0)
        if "light_green" in ml:
            return pbr.get_emissive_material("KHP_WyvGreen", (0.16, 0.96, 0.45), strength=8.0)
        if "light" in ml or "screen" in ml:
            return pbr.get_emissive_material("KHP_WyvScreen", (1.00, 0.86, 0.54), strength=5.5)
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


def _stamp_desert_pad_plate(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    size_m: float,
    yaw_deg: float,
) -> None:
    """Grounded dusty octagonal sci-fi desert landing pad deck (ZERO helicopter 'H'!)."""
    pad_mat = pbr.make_scifi_pad_material(f"{name}_Mat", climate="arid", wealth=0.45)
    bm = bmesh.new()
    h = size_m * 0.5
    v0 = bm.verts.new((-h, -h, 0.0))
    v1 = bm.verts.new((+h, -h, 0.0))
    v2 = bm.verts.new((+h, +h, 0.0))
    v3 = bm.verts.new((-h, +h, 0.0))
    f = bm.faces.new((v0, v1, v2, v3))
    uv = bm.loops.layers.uv.new("UVMap")
    for lp, (u, v) in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        lp[uv].uv = (u, v)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(pad_mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    col.objects.link(obj)


def _build_desert_props_prototypes() -> dict[str, bpy.types.Mesh]:
    """Builds lightweight procedural craggy red-ochre sandstone outcrops, oasis date palms & dusk lantern beads."""
    protos: dict[str, bpy.types.Mesh] = {}
    rock_mat = pbr.get_layered_material("KHP_RedBoulderMat", "red_cliff_rock", tint=(0.46, 0.26, 0.16), climate="arid", climate_amount=0.32, wealth=0.35, wear=0.68, uv_scale=0.22, triplanar=True)
    # 2 angular weathered sandstone rock-outcrop formations (flat-faceted crags, NOT smooth pink pebbles!)
    for bi, seed in enumerate((11, 29)):
        rng_b = random.Random(seed)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in bm.verts:
            v.co.x *= rng_b.uniform(0.95, 1.55)
            v.co.y *= rng_b.uniform(0.80, 1.35)
            v.co.z *= rng_b.uniform(0.32, 0.68)
            if v.co.z < 0:
                v.co.z *= 0.40
        m = bpy.data.meshes.new(f"KHP_RedBoulder_{bi}")
        bm.to_mesh(m)
        bm.free()
        m.materials.append(rock_mat)
        m.use_fake_user = True
        protos[f"boulder_{bi}"] = m

    # Oasis date-palm cluster (for narrow green ribbon right along the turquoise aquifer water edge!)
    bark_mat = pbr.get_layered_material("KHP_PalmBark", "weathered_wood", tint=(0.46, 0.34, 0.22), climate="arid", climate_amount=0.2, wealth=0.5, wear=0.6, uv_scale=1.2, triplanar=True)
    frond_mat = bpy.data.materials.new("KHP_PalmFrond")
    frond_mat.use_nodes = True
    bsdf = frond_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.14, 0.34, 0.14, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.68
    bm = bmesh.new()
    # Slightly curved palm trunk
    segs = 7
    h_tot = 7.2
    prev_ring = None
    for si in range(segs + 1):
        t = si / segs
        r = 0.28 * (1.0 - 0.45 * t)
        cx = 0.75 * (t * t)
        cz = t * h_tot
        ring = [bm.verts.new((cx + r * math.cos(a), r * math.sin(a), cz)) for a in (k * math.tau / 6 for k in range(6))]
        if prev_ring is not None:
            for k in range(6):
                f = bm.faces.new((prev_ring[k], prev_ring[(k + 1) % 6], ring[(k + 1) % 6], ring[k]))
                f.material_index = 0
                f.smooth = True
        prev_ring = ring
    # 9 arching palm fronds radiating from crown
    crown = Vector((0.75, 0.0, h_tot))
    for fi in range(9):
        ang = fi * math.tau / 9.0 + 0.2
        ca, sa = math.cos(ang), math.sin(ang)
        px, py = -sa, ca
        p0 = crown
        p1 = crown + Vector((ca * 1.4, sa * 1.4, 0.75))
        p2 = crown + Vector((ca * 2.9, sa * 2.9, -0.35))
        v0 = bm.verts.new(p0)
        v1l = bm.verts.new(p1 + Vector((px * 0.48, py * 0.48, 0.0)))
        v1r = bm.verts.new(p1 - Vector((px * 0.48, py * 0.48, 0.0)))
        v2 = bm.verts.new(p2)
        for tri in ((v0, v1l, v2), (v0, v2, v1r)):
            f = bm.faces.new(tri)
            f.material_index = 1
            f.smooth = True
    pm = bpy.data.meshes.new("KHP_OasisDatePalm")
    bm.to_mesh(pm)
    bm.free()
    pm.materials.append(bark_mat)
    pm.materials.append(frond_mat)
    pm.use_fake_user = True
    protos["oasis_palm"] = pm

    # Warm amber & cyan dusk lantern cluster beads (ONLY visible on Shot 6 Dusk!)
    for bk, rgb in (("dusk_amber", (1.00, 0.62, 0.22)), ("dusk_warm", (1.00, 0.80, 0.44)), ("dusk_cyan", (0.20, 0.88, 0.92))):
        bm_b = bmesh.new()
        for ox, oy, oz, rad in ((0.0, 0.0, 1.4, 1.45), (-3.5, 2.2, 1.0, 1.05), (3.4, -2.5, 1.1, 1.10)):
            bmesh.ops.create_icosphere(bm_b, subdivisions=1, radius=rad, matrix=Matrix.Translation((ox, oy, oz)))
        mb = bpy.data.meshes.new(f"KHP_{bk}")
        bm_b.to_mesh(mb)
        bm_b.free()
        mb.materials.append(pbr.get_emissive_material(f"KHP_{bk}_Mat", rgb, strength=18.0))
        mb.use_fake_user = True
        protos[bk] = mb

    return protos


# ===========================================================================
# 6. Single-Load Scene Composition & Reversible Golden-Hour ↔ Desert Dusk Switcher
# ===========================================================================
def apply_lighting_mode(scene: bpy.types.Scene, ctx: dict[str, Any], *, dusk: bool) -> None:
    col_lights = ctx["col_lights"]
    col_dusk_beads = ctx["col_dusk_beads"]

    for obj in list(col_lights.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for lgt in list(bpy.data.lights):
        if lgt.users == 0:
            bpy.data.lights.remove(lgt)

    setup_desert_sky(scene, dusk=dusk)
    col_dusk_beads.hide_render = (not dusk)
    col_dusk_beads.hide_viewport = (not dusk)

    # Swap terrain & water materials + gently boost emissives on Dusk Shot 6!
    if dusk and not ctx["is_dusk_mats"]:
        terr = bpy.data.meshes.get("KHP_DesertCanyonTerrain")
        wat = bpy.data.meshes.get("KHP_OasisAquiferWater")
        if terr and terr.materials:
            ctx["terr_day_mat"] = terr.materials[0]
            terr.materials[0] = build_kharis_desert_landscape_material("KHP_Landscape_Dusk", dusk=True)
        if wat and wat.materials:
            ctx["wat_day_mat"] = wat.materials[0]
            wat.materials[0] = build_kharis_oasis_water_material("KHP_OasisWater_Dusk", dusk=True)
        boosted = []
        for mat in bpy.data.materials:
            if not mat.use_nodes or mat.node_tree is None:
                continue
            mn = mat.name.lower()
            if any(tok in mn for tok in ("dusk_", "landscape", "oasiswater")):
                continue
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED":
                    es = node.inputs.get("Emission Strength")
                    if es is not None and (not es.is_linked) and es.default_value > 0.08:
                        boosted.append((es, float(es.default_value)))
                        es.default_value = min(16.0, float(es.default_value) * 2.6)
        ctx["boosted_mats"] = boosted
        ctx["is_dusk_mats"] = True
    elif (not dusk) and ctx["is_dusk_mats"]:
        terr = bpy.data.meshes.get("KHP_DesertCanyonTerrain")
        wat = bpy.data.meshes.get("KHP_OasisAquiferWater")
        if terr and ctx.get("terr_day_mat"):
            terr.materials[0] = ctx["terr_day_mat"]
        if wat and ctx.get("wat_day_mat"):
            wat.materials[0] = ctx["wat_day_mat"]
        for sock, val in ctx.get("boosted_mats", []):
            sock.default_value = val
        ctx["is_dusk_mats"] = False

    if not dusk:
        # Dramatic low-angle golden-hour Kharis desert sun raking across crimson canyon strata & adobe domes!
        add_light(col_lights, "Sun_KharisGold", "SUN", (-1800, -1450, 740), energy=6.2, color=(1.00, 0.80, 0.56), target=(0, 0, 20), angle_deg=1.15)
        add_light(col_lights, "Sun_DesertBounce", "SUN", (1600, 1200, 1100), energy=1.15, color=(0.76, 0.86, 1.00), target=(0, 0, 20), angle_deg=7.5)

        # Warm interior spill inside Shot 2 Grand Bazaar Market Street (`PROMENADE_ORIGIN`)
        for lname, lx, ly, lz, ene, rgb, psz in (
            ("Bazaar_PortalGlow", +12.0, +21.5, 14.5, 28000.0, (1.00, 0.78, 0.40), 2.8),
            ("Bazaar_CafeGlow",   -22.0, +20.0, 13.8, 16000.0, (1.00, 0.80, 0.48), 2.2),
            ("Bazaar_CantinaGlow",-20.0, -20.0, 13.8, 18000.0, (1.00, 0.66, 0.30), 2.2),
            ("Bazaar_StreetFill", +12.0,  +2.0, 15.8, 14000.0, (1.00, 0.84, 0.60), 3.0),
        ):
            wx, wy = local_to_world(lx, ly, PROMENADE_ORIGIN, PROMENADE_YAW)
            add_light(col_lights, lname, "POINT", (wx, wy, lz), energy=ene, color=rgb, size=psz)

        # Atmospheric desert lantern & doorway spill inside Shot 3 Shaded Desert Back-Alley (`DESERT_ALLEY_ORIGIN`)
        for aname, lx, ly, lz, ene, rgb, psz in (
            ("Alley_Amber1",    -22.0, +1.5, 17.8, 2200.0, (1.00, 0.62, 0.24), 1.4),
            ("Alley_Amber2",     -5.0, -1.5, 18.0, 2000.0, (1.00, 0.50, 0.22), 1.4),
            ("Alley_CyanAcc",    +9.5, +1.6, 18.2, 1800.0, (0.22, 0.88, 0.96), 1.5),
            ("Alley_Terminus",  +28.0,  0.0, 18.8, 7200.0, (1.00, 0.58, 0.20), 2.2),
            ("Alley_CantinaIn", -13.0, +9.2, 17.4, 7200.0, (1.00, 0.74, 0.38), 1.8),
            ("Alley_DenIn",     -12.0, -9.2, 17.4, 6400.0, (1.00, 0.42, 0.28), 1.8),
            ("Alley_TechIn",    +10.5, +9.6, 17.8, 6000.0, (0.94, 0.88, 0.76), 1.8),
        ):
            ax, ay = local_to_world(lx, ly, DESERT_ALLEY_ORIGIN, DESERT_ALLEY_YAW)
            add_light(col_lights, aname, "POINT", (ax, ay, lz), energy=ene, color=rgb, size=psz)

        # Warm welcoming doorway glow inside Shot 4 Mesa-Rim Vista Enclave (`VISTA_PATCH_ORIGIN`)
        v_mid_z = ctx["vista_mid_z"]
        for vname, lx, ly, dz, ene, rgb, psz in (
            ("Vista_CafeWarm", -14.0, +4.0, 3.8, 18000.0, (1.00, 0.78, 0.44), 2.2),
            ("Vista_AptWarm",  +14.0, +2.0, 3.8, 16000.0, (1.00, 0.84, 0.58), 2.2),
            ("Vista_StepGlow",   0.0,-16.0, 4.8, 14000.0, (1.00, 0.86, 0.64), 2.8),
        ):
            vx, vy = local_to_world(lx, ly, VISTA_PATCH_ORIGIN, VISTA_PATCH_YAW)
            add_light(col_lights, vname, "POINT", (vx, vy, v_mid_z + dz), energy=ene, color=rgb, size=psz)
    else:
        # Dramatic Warm Desert Sunset / Twilight Rim + Glowing Amber Oasis Town & Shanty Enclave Pools!
        add_light(col_lights, "Sun_DesertDuskRim", "SUN", (-1900, -1400, 240), energy=1.35, color=(1.00, 0.46, 0.18), target=(0, 0, 20), angle_deg=2.4)
        add_light(col_lights, "Sun_TwilightSky", "SUN", (1400, 900, 1200), energy=0.42, color=(0.30, 0.36, 0.72), target=(0, 0, 20), angle_deg=9.0)
        dusk_pools = [
            ("Dusk_GrandBazaar",  (-185.0,  +20.0, 32.0), 1250000.0, (1.00, 0.64, 0.22), 22.0),
            ("Dusk_EastAlleys",   (+185.0,  +55.0, 34.0), 1050000.0, (1.00, 0.54, 0.18), 20.0),
            ("Dusk_CanyonRail",   ( +45.0,  -60.0, 30.0),  580000.0, (1.00, 0.60, 0.20), 18.0),
            ("Dusk_StarportYard", (+485.0, -130.0, 56.0), 1450000.0, (1.00, 0.52, 0.16), 28.0),
            ("Dusk_MesaCitadel",  (-550.0, +210.0, 72.0),  920000.0, (1.00, 0.72, 0.34), 22.0),
            ("Dusk_VistaPatch",   (+390.0, -545.0, 58.0),  380000.0, (1.00, 0.70, 0.32), 16.0),
            ("Dusk_SouthOasis",   (-230.0, -565.0, 28.0),  320000.0, (1.00, 0.66, 0.28), 14.0),
            ("Dusk_NorthGorge",   (+385.0, +535.0, 38.0),  320000.0, (1.00, 0.60, 0.22), 14.0),
            ("Dusk_WestBench",    (-665.0, -245.0, 56.0),  300000.0, (1.00, 0.64, 0.26), 14.0),
        ]
        for lname, lloc, lene, lcol, lsz in dusk_pools:
            add_light(col_lights, lname, "POINT", lloc, energy=lene, color=lcol, size=lsz)


def compose_kharis_prime_scene(scene: bpy.types.Scene, *, eyelevel_detail: bool = True) -> tuple[dict[str, Any], dict[str, Any]]:
    """Builds the complete Kharis Prime V1 scene ONCE (Golden-Hour Daylight + instant Dusk mode switch!)."""
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(scene.collection.children):
        scene.collection.children.unlink(col)
    for lgt in list(bpy.data.lights):
        if lgt.users == 0:
            bpy.data.lights.remove(lgt)

    col_env = bpy.data.collections.new("KHP_DesertEnvironment")
    col_town = bpy.data.collections.new("KHP_DesertTown")
    col_micro = bpy.data.collections.new("KHP_MicroStreetscape")
    col_ships = bpy.data.collections.new("KHP_WyvernShips")
    col_nature = bpy.data.collections.new("KHP_RocksAndOasisPalms")
    col_dusk_beads = bpy.data.collections.new("KHP_DuskLanternBeads")
    col_lights = bpy.data.collections.new("KHP_Lights")
    for c in (col_env, col_town, col_micro, col_ships, col_nature, col_dusk_beads, col_lights):
        scene.collection.children.link(c)

    site = json.loads(Path(SITE_JSON).read_text(encoding="utf-8"))
    part_ids = site["block_part_ids"]
    used_pids = set(part_ids)

    # 1. Red-Rock Desert Canyon Terrain & Turquoise Oasis Aquifer Water
    build_kharis_desert_terrain(col_env, dusk=False)

    # 2. Build 100% of referenced meshes in-memory across ALL unified kits!
    mesh_cache = build_all_kharis_mesh_caches(used_pids, eyelevel_detail=eyelevel_detail)
    protos = _build_desert_props_prototypes()
    wyverns = DesertWyvernLoader()

    # 3. Stamp Dusty Octagonal Sci-Fi Landing Pad Plates (`ZERO` helicopter 'H'!) & Real Wyvern V4.5 Starships!
    for pi, pd in enumerate(site["pads"]):
        pc = pd["centre"]
        prad = float(pd.get("radius_m", 24.0))
        pyaw = float(pd.get("yaw_deg", STARPORT_YAW))
        _stamp_desert_pad_plate(col_env, f"KHP_PadPlate_{pi}", (pc[0], pc[1], pc[2] + 0.04), prad * 2.0, pyaw)
        wyverns.place_ship(
            col_ships, (pc[0], pc[1], pc[2] + 0.12),
            rot_deg=(0.0, 0.0, pyaw + [18.0, -24.0, 145.0, -75.0][pi % 4]),
            landed=True, scale=1.08 if pi < 3 else 0.94, name=f"KHP_WyvPad_{pi}",
        )
    # 1 Desert Freighter banking smoothly over the canyon gorge on Starport approach (visible in Shots 1 & 5!)
    wyverns.place_ship(
        col_ships, (+210.0, -210.0, 96.0),
        rot_deg=(-6.0, 10.0, +24.0), landed=False, scale=1.12, name="KHP_WyvApproach",
    )

    # 4. Instantiate ALL 3,187 HISM instances directly from `Content/Places/kharis_prime_v1.json`!
    stats = {"town_meshes": 0, "micro_props": 0, "boulders": 0, "oasis_palms": 0, "dusk_beads": 0, "missing": 0}
    occ = SpatialOccupancy(cell_size=36.0)
    dusk_pts: list[tuple[float, float, float, str]] = []

    for idx, row in enumerate(site["instances"]):
        pid = part_ids[row[0]]
        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        pitch = float(row[6]) if len(row) >= 7 else 0.0
        roll = float(row[7]) if len(row) >= 8 else 0.0
        sc = float(row[8]) if len(row) >= 9 else 1.0

        # Track footprints for boulder/palm exclusion & warm dusk lantern glow beads!
        if pid.startswith(("urb_city_block", "gw_concrete_terrace_pad_24m")):
            occ.add(x, y, 25.0)
            if idx % 3 == 0:
                dusk_pts.append((x, y, z + 3.5, "dusk_amber" if idx % 2 == 0 else "dusk_warm"))
        elif pid.startswith(("sh3_", "st2_", "cdi_", "cdi2_", "cdi3_", "rf3_", "mn3_", "hs3_")):
            occ.add(x, y, 14.0)
            if pid.startswith(("cdi_", "cdi2_", "cdi3_")) and idx % 2 == 0:
                dusk_pts.append((x, y, z + 3.2, "dusk_warm"))
        elif pid == "urb_highway_viaduct_48m":
            occ.add(x, y, 16.0)
            dusk_pts.append((x, y, z + 15.0, "dusk_amber"))

        mesh = mesh_cache.get(pid)
        if mesh is None:
            if pid.startswith(("mkf_", "mkl_", "mkh_", "mku_", "mkhs_", "mkst_")) and not eyelevel_detail:
                continue
            stats["missing"] += 1
            continue

        is_micro = pid.startswith(("mkf_", "mkl_", "mkh_", "mku_", "mkhs_", "mkst_"))
        target_col = col_micro if is_micro else col_town
        stamp_mesh(target_col, mesh, (x, y, z), yaw_deg=yaw, pitch_deg=pitch, roll_deg=roll, scale=sc, name=f"KHP_{idx}")
        if is_micro:
            stats["micro_props"] += 1
        else:
            stats["town_meshes"] += 1

    # 5. Dusk Amber/Cyan Glow Beads over town & all 7 paved enclaves (Hidden on Daylight Shots 1–5, Shown on Shot 6!)
    for bi, (bx, by, bz, bkey) in enumerate(dusk_pts):
        stamp_mesh(col_dusk_beads, protos[bkey], (bx, by, bz), yaw_deg=(bi * 47.0) % 360.0, scale=0.85, name=f"DuskBead_{bi}")
        stats["dusk_beads"] += 1

    # 6. Clustered Sandstone Rock Outcrops (strictly hugging cliff slopes & desert washes — NO isolated pink pebbles!)
    rng_nat = random.Random(202619)
    for ci in range(72):
        cx_r = rng_nat.uniform(-1150.0, 1150.0)
        cy_r = rng_nat.uniform(-980.0, 980.0)
        if is_water(cx_r, cy_r, shore_margin=16.0):
            continue
        if occ.overlaps(cx_r, cy_r, 22.0) or urban_crust_weight(cx_r, cy_r) > 0.28:
            continue
        cz_r = render_desert_terrain_z(cx_r, cy_r)
        if cz_r < 22.0 or cz_r > 130.0:
            continue
        # Natural talus rock cluster of 2–4 overlapping weathered sandstone slabs
        n_sub = rng_nat.randint(2, 4)
        for si in range(n_sub):
            rx = cx_r + rng_nat.uniform(-14.0, 14.0)
            ry = cy_r + rng_nat.uniform(-14.0, 14.0)
            if is_water(rx, ry, shore_margin=6.0) or occ.overlaps(rx, ry, 12.0):
                continue
            rz = render_desert_terrain_z(rx, ry)
            bsc = rng_nat.uniform(3.4, 9.8) if si == 0 else rng_nat.uniform(1.8, 5.2)
            stamp_mesh(col_nature, protos[f"boulder_{(ci + si) % 2}"], (rx, ry, rz - 0.28 * bsc), yaw_deg=rng_nat.uniform(0, 360), scale=bsc, name=f"Boulder_{ci}_{si}")
            stats["boulders"] += 1

    # Oasis Date Palms strictly within 2..15m of the turquoise water's edge (natural desert oasis ribbon!)
    for pi in range(380):
        py = rng_nat.uniform(-680.0, 680.0)
        side = -1.0 if (pi % 2 == 0) else +1.0
        sd_target = rng_nat.uniform(2.5, 14.5)
        # Approximate X on left/right bank of oasis water
        cx_w = kharis_terrain_z  # unused alias guard
        from sites.kharis_prime_city_builder import canyon_center_x, oasis_half_width
        px = canyon_center_x(py) + side * (oasis_half_width(py) + sd_target)
        if is_water(px, py, shore_margin=1.8):
            continue
        if occ.overlaps(px, py, 8.5):
            continue
        pz = render_desert_terrain_z(px, py)
        if not (WATER_Z + 0.3 <= pz <= 11.5):
            continue
        psc = rng_nat.uniform(0.85, 1.45)
        stamp_mesh(col_nature, protos["oasis_palm"], (px, py, pz - 0.35), yaw_deg=rng_nat.uniform(0, 360), scale=psc, name=f"OasisPalm_{pi}")
        stats["oasis_palms"] += 1

    # Exact `vista_mid_z` for Shot 4 camera height
    vista_mid_z = terrace_z(VISTA_PATCH_ORIGIN[0], VISTA_PATCH_ORIGIN[1]) + 0.28

    ctx = {
        "col_lights": col_lights,
        "col_micro": col_micro,
        "col_dusk_beads": col_dusk_beads,
        "vista_mid_z": vista_mid_z,
        "is_dusk_mats": False,
    }
    apply_lighting_mode(scene, ctx, dusk=False)
    return stats, ctx


# ===========================================================================
# 7. 6 Showcase Camera Specs (`khp_v1_1..6`)
# ===========================================================================
_S2_EYE_XY = local_to_world(+41.0, -6.2, PROMENADE_ORIGIN, PROMENADE_YAW)
_S2_TGT_XY = local_to_world(-12.0, +15.0, PROMENADE_ORIGIN, PROMENADE_YAW)

_S3_EYE_XY = local_to_world(-29.5, -0.2, DESERT_ALLEY_ORIGIN, DESERT_ALLEY_YAW)
_S3_TGT_XY = local_to_world(+34.0, +0.3, DESERT_ALLEY_ORIGIN, DESERT_ALLEY_YAW)

_S4_EYE_XY = local_to_world(+2.6, +16.5, VISTA_PATCH_ORIGIN, VISTA_PATCH_YAW)
_S4_TGT_XY = local_to_world(-4.0, -55.0, VISTA_PATCH_ORIGIN, VISTA_PATCH_YAW)


def build_shot_specs(vista_mid_z: float) -> list[dict[str, Any]]:
    return [
        {
            "id": 1,
            "filename": "khp_v1_1_canyon_oasis_mega_aerial.jpg",
            "dusk": False,
            "eye": (-620.0, -1120.0, 520.0),
            "target": (+45.0, +30.0, 18.0),
            "lens": 21.0,
            "exposure": 0.04,
            "desc": "Golden-hour aerial of compact 1.6 km Kharis Prime carved into red-rock mesas around the turquoise oasis aquifer pool, 1-3 story Mos Eisley adobe domes & shaded bazaars, weathered canyon rail trestle into dusty Starport bays & 7 cohesive paved outer shanty enclaves (0 singletons on sand, 0 skyscrapers)",
        },
        {
            "id": 2,
            "filename": "khp_v1_2_grand_bazaar_promenade_and_tram.jpg",
            "dusk": False,
            "eye": (_S2_EYE_XY[0], _S2_EYE_XY[1], 12.10),
            "target": (_S2_TGT_XY[0], _S2_TGT_XY[1], 15.20),
            "lens": 17.5,
            "exposure": 0.04,
            "desc": "Eye-level shaded sandstone Grand Oasis Bazaar Market Street showing an articulated desert street tram under rusted starship hull-rib arches, draped cloth sun-canopies, remapped GRAND BAZAAR open portal, mkst_ solar shade pergolas, cafe patios, street-food synth-cart, parcel lockers & wayfinding arch against red-rock cliffs",
        },
        {
            "id": 3,
            "filename": "khp_v1_3_shaded_desert_back_alley_eye_level.jpg",
            "dusk": False,
            "eye": (_S3_EYE_XY[0], _S3_EYE_XY[1], 15.97),
            "target": (_S3_TGT_XY[0], _S3_TGT_XY[1], 17.10),
            "lens": 17.5,
            "exposure": -0.02,
            "desc": "Non-downtown eye-level view straight down a narrow procedurally generated Mos Eisley shaded desert bazaar & smuggler back-alley with flush mkst_ trench drains, wall sconces, overhead draped cloth sun-tarps & power festoons, salvage stalls, glowing signs & open enterable doorways",
        },
        {
            "id": 4,
            "filename": "khp_v1_4_mesa_neighborhood_patch_eye_level.jpg",
            "dusk": False,
            "eye": (_S4_EYE_XY[0], _S4_EYE_XY[1], vista_mid_z + 1.85),
            "target": (_S4_TGT_XY[0], _S4_TGT_XY[1], vista_mid_z - 2.40),
            "lens": 17.0,
            "exposure": 0.05,
            "desc": "Non-downtown eye-level view inside outer Mesa-Rim Cohesive Shanty Enclave (p_k_vista_se_mesa) with stepped sandstone stairs & mkst_ stair railings, solar shade pergola, street-food cart, moisture vaporator, open enterable Desert Cafe & Walk-In Adobe Flats looking across the red-rock canyon to Kharis Prime",
        },
        {
            "id": 5,
            "filename": "khp_v1_5_canyon_maglev_viaduct_and_starport.jpg",
            "dusk": False,
            "eye": (+95.0, -375.0, 92.0),
            "target": (+385.0, -110.0, 30.0),
            "lens": 23.0,
            "exposure": 0.04,
            "desc": "Dramatic oblique golden-hour vista of the weathered desert canyon rail trestle & railcar vaulting the turquoise oasis gorge straight into the dusty 4-pad Starport Apron (Wyvern V4.5 ships), weathered Flight Control Tower, Salvage Derrick Crane & low Ore-Refinery Yard",
        },
        {
            "id": 6,
            "filename": "khp_v1_6_desert_dusk_illuminated_canyon.jpg",
            "dusk": True,
            "eye": (-540.0, -980.0, 390.0),
            "target": (+35.0, +35.0, 18.0),
            "lens": 21.0,
            "exposure": 0.46,
            "desc": "Warm desert sunset / dusk panorama over compact Kharis Prime with glowing amber canyon alleys, bazaar lanterns reflected in the turquoise oasis pool, illuminated canyon rail trestle & 7 warm glowing outer shanty enclaves framed by crimson-ochre red-rock mesas",
        },
    ]


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Render 6 Kharis Prime V1 Compact Desert Canyon Frontier Hub Cycles OptiX shots in ONE scene load")
    ap.add_argument("--samples", type=int, default=44)
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--height", type=int, default=900)
    ap.add_argument("--shots", type=str, default="1,2,3,4,5,6")
    args = ap.parse_args(argv)

    want_shots = {int(s.strip()) for s in args.shots.split(",") if s.strip()}
    os.makedirs(OUT_DIR, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    t_build = time.time()
    need_eyelevel = bool(want_shots & {2, 3, 4, 5})
    stats, ctx = compose_kharis_prime_scene(sc, eyelevel_detail=need_eyelevel)
    build_s = round(time.time() - t_build, 2)
    print(f"[preview_kharis_prime V1] Built SINGLE-LOAD scene in {build_s}s | {stats}", flush=True)

    all_specs = build_shot_specs(ctx["vista_mid_z"])
    selected = [s for s in all_specs if s["id"] in want_shots]
    selected.sort(key=lambda s: (1 if s["dusk"] else 0, s["id"]))

    summary: dict[str, Any] = {
        "version": "kharis_prime_v1",
        "single_scene_load": True,
        "samples": args.samples,
        "resolution": [args.width, args.height],
        "shots": {},
    }

    current_dusk = False
    for spec in selected:
        if spec["dusk"] != current_dusk:
            t_sw = time.time()
            apply_lighting_mode(sc, ctx, dusk=spec["dusk"])
            current_dusk = spec["dusk"]
            print(f"[preview_kharis_prime V1] Switched to {'DUSK' if current_dusk else 'DAYLIGHT'} in {time.time() - t_sw:.2f}s", flush=True)

        # Keep micro streetscape props visible on all eye-level & oblique shots (2, 3, 4, 5); hide on far aerials (1, 6) for speed!
        ctx["col_micro"].hide_render = (spec["id"] not in (2, 3, 4, 5))

        t0 = time.time()
        configure_cycles_render(sc, width=args.width, height=args.height, samples=args.samples, exposure=spec["exposure"])
        set_camera(sc, spec["eye"], spec["target"], lens=spec["lens"])
        out_path = os.path.join(OUT_DIR, spec["filename"])
        sc.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        rs = round(time.time() - t0, 2)
        print(f"[preview_kharis_prime V1] [{spec['id']}/6] Saved {out_path} in {rs}s", flush=True)
        summary["shots"][spec["filename"]] = {
            "shot_id": spec["id"],
            "render_s": rs,
            "build_s": build_s,
            "stats": stats,
            "desc": spec["desc"],
        }

    sum_path = os.path.join(OUT_DIR, "kharis_prime_v1_render_summary.json")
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
    print(f"[preview_kharis_prime V1] Done! Summary: {sum_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
