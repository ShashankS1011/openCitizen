#!/usr/bin/env python3
"""Cycles OptiX 4-Shot Visual Proof Renderer for `city_diversity_interiors_kit`
(`preview_city_diversity_interiors.py`).

Renders all 4 showcase-grade 1600×900 full scanned-PBR Cycles OptiX renders on the live
AWS NVIDIA L4 GPU into `SourceAssets/generated/loc_kit/city_diversity_interiors_kit/`:

  1. `cdi_1_diverse_6_silhouettes_street.jpg`
     Wide daylight urban showcase lining up all 6 brand-new diverse building silhouettes
     along a non-car sci-fi pedestrian concourse.
  2. `cdi_2_enterable_cantina_and_shop_interior.jpg`
     Human eye-level (Z = +1.75 m) standing INSIDE the walkable 2-level City Cantina Bar,
     looking past illuminated bar stools, booths, mezzanine stairs & glowing screens straight
     out through the open street doorway onto the illuminated Tech Market Shop across the plaza!
  3. `cdi_3_working_class_diner_and_tenement_alley.jpg`
     Human eye-level (Z = +1.75 m) looking from a gritty back-alley through the open
     pass-through door of the Industrial Dive Diner with the weathered Brutalist Concrete
     Tenement & exterior caged steel fire-escape stairs towering above!
  4. `cdi_4_floorplan_cutaway_2level_walkability.jpg`
     Crisp architectural isometric roof-off / cutaway floorplan view exposing the full
     walkable 2-level interior layout of the Cantina Bar + Tech Shop + Medbay Clinic +
     Apartment Stairwell + Transit Skybridge Hall (+ Dive Diner) snapped around a pedestrian courtyard!

ALWAYS run on live AWS NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_city_diversity_interiors.py \\
      --sync-out SourceAssets/generated/loc_kit/city_diversity_interiors_kit -- --samples 96
"""

from __future__ import annotations

import argparse
import math
import os
import sys
import time
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit import city_diversity_interiors_kit as cdi  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import micro_kit_living_civic as mkl  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import urban_street_kit as urb  # noqa: E402

OUT_DIR = cdi.CDI_OUT_DIR


# ---------------------------------------------------------------------------
# Scene, Cycles GPU, Sky & Lighting Helpers
# ---------------------------------------------------------------------------
def clear_scene_objects(scene: bpy.types.Scene) -> None:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for cam in list(bpy.data.cameras):
        if cam.users == 0:
            bpy.data.cameras.remove(cam)
    for lgt in list(bpy.data.lights):
        if lgt.users == 0:
            bpy.data.lights.remove(lgt)


def configure_cycles_render(
    scene: bpy.types.Scene,
    *,
    width: int = 1600,
    height: int = 900,
    samples: int = 96,
    exposure: float = 0.0,
) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    # Strictly OPTIX RT raytracing + OPENIMAGEDENOISE GPU denoiser
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = True
    scene.cycles.adaptive_threshold = 0.012
    scene.cycles.max_bounces = 10
    scene.cycles.diffuse_bounces = 5
    scene.cycles.glossy_bounces = 4
    scene.cycles.transparent_max_bounces = 10
    scene.cycles.transmission_bounces = 8
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def setup_sky_world(scene: bpy.types.Scene, *, mode: str = "daylight") -> None:
    """Photorealistic procedural coastal daylight / warm golden dusk / studio isometric sky."""
    wname = f"CDI_World_{mode}"
    world = bpy.data.worlds.get(wname)
    if world is None:
        world = bpy.data.worlds.new(wname)
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elts = ramp.color_ramp.elements

    if mode == "daylight":
        bg.inputs["Strength"].default_value = 1.25
        elts[0].position = 0.0
        elts[0].color = (0.18, 0.23, 0.27, 1.0)
        elts[1].position = 0.48
        elts[1].color = (0.98, 0.88, 0.74, 1.0)
        e2 = ramp.color_ramp.elements.new(0.60)
        e2.color = (0.42, 0.70, 0.94, 1.0)
        e3 = ramp.color_ramp.elements.new(0.88)
        e3.color = (0.10, 0.28, 0.58, 1.0)
    elif mode == "golden_dusk":
        bg.inputs["Strength"].default_value = 0.72
        elts[0].position = 0.0
        elts[0].color = (0.04, 0.06, 0.10, 1.0)
        elts[1].position = 0.48
        elts[1].color = (0.86, 0.52, 0.34, 1.0)
        e2 = ramp.color_ramp.elements.new(0.58)
        e2.color = (0.16, 0.28, 0.48, 1.0)
        e3 = ramp.color_ramp.elements.new(0.88)
        e3.color = (0.04, 0.09, 0.22, 1.0)
    elif mode == "overcast_alley":
        bg.inputs["Strength"].default_value = 0.95
        elts[0].position = 0.0
        elts[0].color = (0.09, 0.11, 0.13, 1.0)
        elts[1].position = 0.48
        elts[1].color = (0.76, 0.62, 0.48, 1.0)
        e2 = ramp.color_ramp.elements.new(0.62)
        e2.color = (0.34, 0.46, 0.58, 1.0)
        e3 = ramp.color_ramp.elements.new(0.88)
        e3.color = (0.14, 0.22, 0.32, 1.0)
    else:  # isometric_studio
        bg.inputs["Strength"].default_value = 1.05
        elts[0].position = 0.0
        elts[0].color = (0.16, 0.19, 0.23, 1.0)
        elts[1].position = 0.48
        elts[1].color = (0.62, 0.68, 0.74, 1.0)
        e2 = ramp.color_ramp.elements.new(0.82)
        e2.color = (0.28, 0.38, 0.52, 1.0)

    mr = pbr._map_range(nt, sep.outputs["Z"], -0.22, 0.68, 0.0, 1.0, clamp=True)
    nt.links.new(mr, ramp.inputs["Fac"])

    n_cl = nt.nodes.new("ShaderNodeTexNoise")
    n_cl.inputs["Scale"].default_value = 3.6
    n_cl.inputs["Detail"].default_value = 6.0
    n_cl.inputs["Roughness"].default_value = 0.58
    nt.links.new(tc.outputs["Generated"], n_cl.inputs["Vector"])
    cl_mask = pbr._map_range(nt, n_cl.outputs["Fac"], 0.48, 0.78, 0.0, 0.38 if mode != "isometric_studio" else 0.12, clamp=True)
    cl_alt = pbr._map_range(nt, sep.outputs["Z"], 0.06, 0.26, 0.0, 1.0, clamp=True)
    cl_fac = pbr._math(nt, "MULTIPLY", cl_mask, cl_alt, use_clamp=True)
    cl_col = (1.00, 0.92, 0.82) if mode == "daylight" else (0.90, 0.68, 0.54)
    sky_col = pbr._mix_rgba(nt, "MIX", cl_fac, ramp.outputs["Color"], cl_col)
    nt.links.new(sky_col, bg.inputs["Color"])


def add_sun(
    scene: bpy.types.Scene,
    name: str,
    *,
    elev_deg: float = 34.0,
    azim_deg: float = -132.0,
    energy: float = 4.6,
    color: tuple[float, float, float] = (1.00, 0.94, 0.84),
    angle_deg: float = 1.6,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type="SUN")
    ldata.energy = energy
    ldata.color = color
    ldata.angle = math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ldata)
    scene.collection.objects.link(obj)
    obj.rotation_euler = Euler((math.radians(90.0 - elev_deg), 0.0, math.radians(azim_deg)), "XYZ")
    return obj


def add_area_light(
    scene: bpy.types.Scene,
    name: str,
    loc: tuple[float, float, float],
    *,
    energy: float = 400.0,
    color: tuple[float, float, float] = (1.0, 0.86, 0.64),
    size_x: float = 2.0,
    size_y: float = 2.0,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type="AREA")
    ldata.energy = energy
    ldata.color = color
    ldata.shape = "RECTANGLE"
    ldata.size = size_x
    ldata.size_y = size_y
    obj = bpy.data.objects.new(name, ldata)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    scene.collection.objects.link(obj)
    return obj


def add_point_light(
    scene: bpy.types.Scene,
    name: str,
    loc: tuple[float, float, float],
    *,
    energy: float = 220.0,
    color: tuple[float, float, float] = (1.0, 0.80, 0.50),
    radius: float = 0.35,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type="POINT")
    ldata.energy = energy
    ldata.color = color
    ldata.shadow_soft_size = radius
    obj = bpy.data.objects.new(name, ldata)
    obj.location = Vector(loc)
    scene.collection.objects.link(obj)
    return obj


def place_mesh(
    scene: bpy.types.Scene,
    mesh: bpy.types.Mesh,
    name: str,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float | tuple[float, float, float] = 1.0,
) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    if isinstance(scale, (int, float)):
        obj.scale = Vector((float(scale), float(scale), float(scale)))
    else:
        obj.scale = Vector(scale)
    scene.collection.objects.link(obj)
    return obj


def add_aimed_camera(
    scene: bpy.types.Scene,
    name: str,
    loc: tuple[float, float, float],
    target: tuple[float, float, float],
    *,
    lens_mm: float = 28.0,
    ortho: bool = False,
    ortho_scale: float = 68.0,
    clip_end: float = 2000.0,
) -> bpy.types.Object:
    cdata = bpy.data.cameras.new(name)
    cdata.type = "ORTHO" if ortho else "PERSP"
    if ortho:
        cdata.ortho_scale = ortho_scale
    else:
        cdata.lens = lens_mm
    cdata.sensor_width = 36.0
    cdata.clip_start = 0.1
    cdata.clip_end = clip_end
    cam = bpy.data.objects.new(name, cdata)
    cam.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def add_pbr_ground_plane(
    scene: bpy.types.Scene,
    name: str,
    center: tuple[float, float, float],
    size: tuple[float, float],
    mat: bpy.types.Material,
) -> bpy.types.Object:
    bm = bmesh.new()
    hw, hd = size[0] * 0.5, size[1] * 0.5
    cx, cy, cz = center
    vs = [
        bm.verts.new(Vector((cx - hw, cy - hd, cz))),
        bm.verts.new(Vector((cx + hw, cy - hd, cz))),
        bm.verts.new(Vector((cx + hw, cy + hd, cz))),
        bm.verts.new(Vector((cx - hw, cy + hd, cz))),
    ]
    bm.faces.new(vs)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    return obj


def build_dressing_cache(mats: dict[str, bpy.types.Material]) -> dict[str, bpy.types.Mesh]:
    """Builds small shared street/plaza dressing props in memory using CityDiversityBuilder."""
    props = {
        "tree":       mkf.build_mkf_sculpted_planter_tree,
        "lamp_arch":  mkf.build_mkf_street_lamp_arch_4m,
        "bench":      mkl.build_mkl_atrium_planter_bench_4m,
        "totem":      mkf.build_mkf_transit_totem_holo,
        "bollard":    mkl.build_mkl_parking_stanchion_bollard,
        "crates":     mkf.build_mkf_strapped_cargo_cluster,
        "substation": mkl.build_mkl_transformer_substation_4m,
        "bin":        mkl.build_mkl_recycling_compactor_bin,
    }
    out: dict[str, bpy.types.Mesh] = {}
    for k, fn in props.items():
        b = cdi.CityDiversityBuilder(f"cdi_prop_{k}")
        fn(b)
        out[k] = b.finish(mats)
    return out


# ===========================================================================
# SHOT 1 — Wide Daylight Showcase of ALL 6 Diverse Urban Building Silhouettes
# ===========================================================================
def render_shot_1_diverse_6_silhouettes(
    scene: bpy.types.Scene,
    cdi_day: dict[str, bpy.types.Mesh],
    urb_day: dict[str, bpy.types.Mesh],
    props_day: dict[str, bpy.types.Mesh],
    mats_day: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> str:
    clear_scene_objects(scene)
    configure_cycles_render(scene, width=1600, height=900, samples=samples, exposure=-0.08)
    setup_sky_world(scene, mode="daylight")
    add_sun(scene, "Sun_Daylight", elev_deg=31.0, azim_deg=-138.0, energy=4.8, color=(1.00, 0.94, 0.84), angle_deg=1.4)

    # Continuous dark honed civic sub-plaza deck (ZERO bare striped concrete in foreground!)
    add_pbr_ground_plane(scene, "ConcourseUnderDeck", (0.0, 20.0, -0.06), (620.0, 520.0), mats_day["cdi_terrazzo_dark"])

    # Dual Non-car Sci-Fi Pedestrian Promenade Concourses (`urb_boulevard_4lane_32m`, ZERO car lanes!)
    for ix in range(-4, 5):
        place_mesh(scene, urb_day["urb_boulevard_4lane_32m"], f"Promenade_N_{ix}", (ix * 32.0, -22.0, 0.0))
        place_mesh(scene, urb_day["urb_boulevard_4lane_32m"], f"Promenade_S_{ix}", (ix * 32.0, -54.0, 0.0))
        place_mesh(scene, urb_day["urb_city_block_plinth_48m"], f"Plinth_{ix}", (ix * 48.0, +18.0, -0.04))

    # ALL 6 BRAND-NEW DIVERSE URBAN BUILDING SILHOUETTES lined up along the pedestrian concourse!
    # Intentional skyline & wealth rhythm: Cultural(22m) -> Wealthy Stepped(42m) -> Cylindrical(56m)
    # -> Diagrid Financial(48m) -> Artisan Sawtooth(20m) -> Gritty Brutalist Tenement(34m)!
    lineup = [
        ("cdi_civic_library_pavilion_32m",      (-88.5, +14.0, 0.0)),
        ("cdi_stepped_terrace_apartments_32m",  (-53.0, +14.0, 0.0)),
        ("cdi_cylindrical_atrium_tower_32m",    (-17.5, +16.0, 0.0)),
        ("cdi_diagrid_corporate_midrise_32m",   (+18.0, +15.0, 0.0)),
        ("cdi_sawtooth_workshop_lofts_32m",     (+53.5, +13.0, 0.0)),
        ("cdi_brutalist_concrete_tenement_32m", (+89.0, +13.0, 0.0)),
    ]
    for pid, loc in lineup:
        place_mesh(scene, cdi_day[pid], f"Hero_{pid}", loc)

    # Crisp pedestrian promenade furniture along the concourse edge (trees, benches, holo totems, lamps)
    for tx in (-106.0, -70.5, -35.0, +0.2, +35.8, +71.2, +106.5):
        place_mesh(scene, props_day["tree"], f"ConcTree_{tx}", (tx, -5.0, 0.0), scale=1.22)
        place_mesh(scene, props_day["lamp_arch"], f"ConcLamp_{tx}", (tx + 3.2, -7.2, 0.0), scale=1.15)
        place_mesh(scene, props_day["tree"], f"ConcTreeS_{tx}", (tx, -38.0, 0.0), scale=1.28)
    for bx in (-70.5, -17.5, +18.0, +71.2):
        place_mesh(scene, props_day["bench"], f"ConcBench_{bx}", (bx, -10.4, 0.0), scale=1.08)
    for kx in (-35.0, +35.8):
        place_mesh(scene, props_day["totem"], f"ConcTotem_{kx}", (kx, -9.0, 0.0), scale=1.08)

    # Wide rectilinear daylight establishing shot framing ALL 6 diverse silhouettes cleanly edge-to-edge!
    add_aimed_camera(
        scene, "Cam_Shot1",
        loc=(-14.0, -124.0, 17.8),
        target=(+0.5, +14.0, 21.8),
        lens_mm=20.8,
    )

    out_path = os.path.join(OUT_DIR, "cdi_1_diverse_6_silhouettes_street.jpg")
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[preview_cdi] Rendered Shot 1 ({time.time() - t0:.1f}s): {out_path}", flush=True)
    return out_path


# ===========================================================================
# SHOT 2 — Eye-Level (Z=+1.75m) INSIDE Walkable 2-Level Cantina -> Tech Shop
# ===========================================================================
def render_shot_2_cantina_to_tech_shop(
    scene: bpy.types.Scene,
    cdi_tw: dict[str, bpy.types.Mesh],
    urb_tw: dict[str, bpy.types.Mesh],
    props_tw: dict[str, bpy.types.Mesh],
    mats_tw: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> str:
    clear_scene_objects(scene)
    configure_cycles_render(scene, width=1600, height=900, samples=samples, exposure=0.22)
    setup_sky_world(scene, mode="golden_dusk")
    add_sun(scene, "Sun_GoldenDusk", elev_deg=14.0, azim_deg=-152.0, energy=2.4, color=(1.00, 0.72, 0.44), angle_deg=2.4)

    # Ground plaza deck spanning cleanly between Cantina Bar (Y=0) and Tech Market Shop (Y=-28.5)
    add_pbr_ground_plane(scene, "PlazaDeck", (0.0, -18.0, -0.02), (180.0, 180.0), mats_tw["cdi_terrazzo_light"])
    place_mesh(scene, urb_tw["urb_side_street_24m"], "PlazaLane_A", (-4.0, -14.8, 0.0))
    place_mesh(scene, urb_tw["urb_side_street_24m"], "PlazaLane_B", (+20.0, -14.8, 0.0))

    # 1. Hero Walkable 2-Level City Cantina Bar (Camera stands INSIDE at Z = +1.75m!)
    place_mesh(scene, cdi_tw["cdi_interior_city_cantina_bar_16m"], "Hero_CantinaBar", (0.0, 0.0, 0.0))

    # 2. Hero Walkable Tech Market Shop DIRECTLY ACROSS the pedestrian plaza facing +Y straight into the Cantina!
    #    Aligned so looking out through the Cantina's open doorway (X=-1.6, Y=-7.83) frames the glowing Tech Shop portal!
    place_mesh(
        scene, cdi_tw["cdi_interior_tech_market_shop_16m"], "Hero_TechMarketShop",
        (-4.8, -28.0, 0.0), rot_deg=(0.0, 0.0, 180.0),
    )

    # Flanking urban context visible outside through the Cantina's storefront windows (alive city beyond!)
    place_mesh(scene, cdi_tw["cdi_stepped_terrace_apartments_32m"], "Ctx_SteppedTower", (-26.0, -34.0, 0.0), rot_deg=(0.0, 0.0, 180.0))
    place_mesh(scene, cdi_tw["cdi_cylindrical_atrium_tower_32m"], "Ctx_CylTower", (+16.0, -40.0, 0.0), rot_deg=(0.0, 0.0, 180.0))
    place_mesh(scene, props_tw["tree"], "PlazaTree_L", (+6.2, -14.0, 0.0), scale=1.02)
    place_mesh(scene, props_tw["lamp_arch"], "PlazaLamp_R", (-10.2, -15.4, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=1.05)
    place_mesh(scene, props_tw["totem"], "PlazaTotem", (+2.6, -15.6, 0.0), scale=0.95)

    # Rich, warm, balanced architectural practical lights INSIDE the Cantina Bar (moody amber + crisp bounce!)
    add_area_light(scene, "Bar_ChandelierFill", (+0.6, -1.6, 6.9), energy=680.0, color=(1.00, 0.80, 0.52), size_x=3.2, size_y=3.2)
    add_area_light(scene, "Bar_BottleWallGlow", (+6.4, -0.2, 2.8), energy=520.0, color=(1.00, 0.62, 0.22), size_x=0.6, size_y=5.6, rot_deg=(0.0, -90.0, 0.0))
    add_point_light(scene, "Bar_CounterLamp1", (+2.6, -2.6, 3.2), energy=260.0, color=(1.00, 0.74, 0.40), radius=0.35)
    add_point_light(scene, "Bar_CounterLamp2", (+2.6, +1.0, 3.2), energy=260.0, color=(1.00, 0.74, 0.40), radius=0.35)
    add_point_light(scene, "Bar_BoothLamp1", (-5.2, -2.8, 2.6), energy=210.0, color=(1.00, 0.72, 0.38), radius=0.30)
    add_point_light(scene, "Bar_BoothLamp2", (-5.2, +1.6, 2.6), energy=210.0, color=(1.00, 0.72, 0.38), radius=0.30)
    add_area_light(scene, "Bar_StairGlow", (+2.2, +5.8, 5.6), energy=380.0, color=(1.00, 0.82, 0.54), size_x=4.6, size_y=1.6)
    add_area_light(scene, "Bar_MezzanineLounge", (-5.0, +0.2, 7.2), energy=420.0, color=(1.00, 0.80, 0.54), size_x=3.2, size_y=6.0)

    # Crisp cool cyan-white interior illumination INSIDE the Tech Market Shop across the plaza (pops vividly!)
    add_area_light(scene, "Shop_ShowroomA", (-4.8, -25.0, 4.5), energy=1500.0, color=(0.76, 0.96, 1.00), size_x=8.0, size_y=5.0)
    add_area_light(scene, "Shop_PortalSplash", (-4.8, -20.6, 3.8), energy=820.0, color=(0.56, 0.94, 0.98), size_x=7.0, size_y=2.2)

    # HUMAN EYE-LEVEL CAMERA (`Z = +1.75 m`) standing INSIDE the Cantina Bar!
    # Frames: glowing backlit bottle wall + curved bar & stools (left), dressed double-height South wall
    # w/ glowing OLED screens (top), mezzanine staircase & VIP balcony + cozy booths (right),
    # AND straight out through the wide open doorway onto the glowing Tech Market Shop across the plaza!
    add_aimed_camera(
        scene, "Cam_Shot2",
        loc=(+4.4, +4.7, 1.75),
        target=(-1.5, -7.2, 2.25),
        lens_mm=17.5,
    )

    out_path = os.path.join(OUT_DIR, "cdi_2_enterable_cantina_and_shop_interior.jpg")
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[preview_cdi] Rendered Shot 2 ({time.time() - t0:.1f}s): {out_path}", flush=True)
    return out_path


# ===========================================================================
# SHOT 3 — Eye-Level (Z=+1.75m) Back-Alley -> Open Pass-Through Dive Diner + Tenement
# ===========================================================================
def render_shot_3_diner_and_tenement_alley(
    scene: bpy.types.Scene,
    cdi_tw: dict[str, bpy.types.Mesh],
    urb_tw: dict[str, bpy.types.Mesh],
    props_tw: dict[str, bpy.types.Mesh],
    mats_tw: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> str:
    clear_scene_objects(scene)
    configure_cycles_render(scene, width=1600, height=900, samples=samples, exposure=0.16)
    setup_sky_world(scene, mode="overcast_alley")
    # Warm raking late-afternoon sun lighting the towering Brutalist Tenement & exterior fire-escape stairs!
    add_sun(scene, "Sun_AlleySlant", elev_deg=28.0, azim_deg=+38.0, energy=4.2, color=(1.00, 0.86, 0.66), angle_deg=1.8)

    # Clean, UNOBSTRUCTED gritty wet-concrete back alley with recessed central cast-iron drain trench!
    add_pbr_ground_plane(scene, "AlleyDeck", (0.0, 0.0, -0.02), (180.0, 180.0), mats_tw["cdi_worn_concrete_floor"])
    # Flush recessed cast-iron alley drainage grate running East-West at Y = +9.8m (ZERO blocking pipes across lens!)
    add_pbr_ground_plane(scene, "AlleyDrainGrate", (0.0, +9.8, 0.008), (48.0, 0.92), mats_tw["cdi_steel_grate"])
    add_pbr_ground_plane(scene, "AlleyCurbSouth", (0.0, +7.35, 0.014), (48.0, 0.36), mats_tw["cdi_brutalist_concrete"])
    add_pbr_ground_plane(scene, "AlleyCurbNorth", (0.0, +13.6, 0.014), (48.0, 0.36), mats_tw["cdi_brutalist_concrete"])

    # 1. Hero Walkable Industrial Dive Diner (at origin: Rear pass-through door at X=-0.8, Y=+6.83 facing +Y!)
    place_mesh(scene, cdi_tw["cdi_interior_industrial_dive_diner_16m"], "Hero_DiveDiner", (0.0, 0.0, 0.0))

    # 2. Hero Weathered Brutalist Concrete Tenement TOWERING directly behind the Diner with its
    #    6-storey exterior caged steel fire-escape staircase facing +Y straight toward the alley camera!
    place_mesh(
        scene, cdi_tw["cdi_brutalist_concrete_tenement_32m"], "Hero_TenementRear",
        (-5.2, -23.0, 0.0), rot_deg=(0.0, 0.0, 180.0),
    )
    # Second Brutalist Tenement flanking the West side of the alley (its +X caged fire escape overhangs the alley!)
    place_mesh(
        scene, cdi_tw["cdi_brutalist_concrete_tenement_32m"], "Flank_TenementWest",
        (-25.5, +4.0, 0.0), rot_deg=(0.0, 0.0, 0.0),
    )
    # Artisan Sawtooth Workshop Lofts framing the East side of the working-class quarter
    place_mesh(
        scene, cdi_tw["cdi_sawtooth_workshop_lofts_32m"], "Flank_SawtoothEast",
        (+26.5, -2.0, 0.0), rot_deg=(0.0, 0.0, 180.0),
    )

    # Gritty working-class alley foreground dressing cleanly tucked to flanks (100% clear sightline through doorway!)
    place_mesh(scene, props_tw["substation"], "AlleyTransformer", (+6.4, +10.2, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.86)
    place_mesh(scene, props_tw["crates"], "AlleyCrates_L", (-7.6, +10.4, 0.0), rot_deg=(0.0, 0.0, 22.0), scale=0.92)
    place_mesh(scene, props_tw["lamp_arch"], "AlleyLamp_W", (-6.8, +11.6, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=1.08)

    # Rich warm glowing practical lighting INSIDE the Dive Diner (shining straight out the rear pass-through door!)
    add_area_light(scene, "Diner_AisleWarm1", (-0.8, +2.6, 4.1), energy=820.0, color=(1.00, 0.74, 0.34), size_x=2.4, size_y=4.2)
    add_area_light(scene, "Diner_AisleWarm2", (-0.8, -2.8, 4.1), energy=780.0, color=(1.00, 0.78, 0.44), size_x=2.4, size_y=4.2)
    add_area_light(scene, "Diner_KitchenPassGlow", (+3.6, 0.0, 2.5), energy=640.0, color=(1.00, 0.68, 0.26), size_x=1.4, size_y=6.8)
    add_point_light(scene, "Alley_RearDoorSconce", (-0.8, +8.4, 3.0), energy=340.0, color=(1.00, 0.62, 0.22), radius=0.35)
    # Soft overcast sky fill + dramatic angled facade fill illuminating the towering Brutalist Tenement & fire-escape cages!
    add_area_light(scene, "Alley_SkyCanyonBounce", (0.0, +10.5, 18.0), energy=2600.0, color=(0.80, 0.88, 0.98), size_x=16.0, size_y=10.0)
    add_area_light(
        scene, "Tenement_FireEscapeKey", (-2.0, -4.0, 24.0),
        energy=22000.0, color=(1.00, 0.88, 0.72), size_x=22.0, size_y=18.0, rot_deg=(72.0, 0.0, 180.0),
    )

    # HUMAN EYE-LEVEL CAMERA (`Z = +1.75 m`) standing cleanly in the unobstructed gritty back-alley!
    # Frames BOTH the open glowing pass-through Dive Diner doorway (lower half) AND the towering 34m
    # Brutalist Concrete Tenement + 6-storey exterior caged steel fire-escape stairs & rooftop cisterns above!
    add_aimed_camera(
        scene, "Cam_Shot3",
        loc=(-1.30, +16.8, 1.75),
        target=(-0.60, -4.0, 7.6),
        lens_mm=17.5,
    )

    out_path = os.path.join(OUT_DIR, "cdi_3_working_class_diner_and_tenement_alley.jpg")
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[preview_cdi] Rendered Shot 3 ({time.time() - t0:.1f}s): {out_path}", flush=True)
    return out_path


# ===========================================================================
# SHOT 4 — Crisp Architectural Isometric Roof-Off Cutaway Floorplan Courtyard
# ===========================================================================
def render_shot_4_floorplan_cutaway(
    scene: bpy.types.Scene,
    cdi_cut: dict[str, bpy.types.Mesh],
    urb_day: dict[str, bpy.types.Mesh],
    props_day: dict[str, bpy.types.Mesh],
    mats_day: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> str:
    clear_scene_objects(scene)
    configure_cycles_render(scene, width=1600, height=900, samples=samples, exposure=0.05)
    setup_sky_world(scene, mode="isometric_studio")
    # Crisp clean architectural daylight raking diagonally down into EVERY cutaway room & stairwell!
    add_sun(scene, "Sun_IsometricKey", elev_deg=52.0, azim_deg=-130.0, energy=4.4, color=(1.00, 0.96, 0.90), angle_deg=2.2)

    # Clean dark architectural presentation mat underneath + seamless flush pedestrian courtyard superblock!
    add_pbr_ground_plane(scene, "PresentationBase", (0.0, 0.0, -0.18), (260.0, 260.0), mats_day["cdi_terrazzo_dark"])
    add_pbr_ground_plane(scene, "CourtyardPlaza", (+2.5, +1.5, -0.02), (66.0, 48.0), mats_day["cdi_terrazzo_light"])
    # Flush inlaid dark basalt central pedestrian promenade ribbon + glowing cyan walk-net paths to ALL 6 doorways!
    add_pbr_ground_plane(scene, "CourtyardSpine", (+2.5, +1.0, 0.008), (60.0, 6.2), mats_day["cdi_terrazzo_dark"])
    add_pbr_ground_plane(scene, "CourtyardTrimN", (+2.5, +4.16, 0.012), (60.0, 0.14), mats_day["cdi_emi_warm"])
    add_pbr_ground_plane(scene, "CourtyardTrimS", (+2.5, -2.16, 0.012), (60.0, 0.14), mats_day["cdi_emi_warm"])
    add_pbr_ground_plane(scene, "CourtyardCenterLine", (+2.5, +1.0, 0.014), (58.0, 0.12), mats_day["cdi_emi_cyan"])
    # Flush threshold walkway aprons connecting straight into all 6 open doorways (zero curbs or step clashes!)
    for tx, ty in ((-22.4, +5.8), (+2.5, +5.8), (+23.4, +5.8), (-19.5, -3.4), (+2.0, -3.4), (+23.8, -3.4)):
        add_pbr_ground_plane(scene, f"DoorSpur_{tx}_{ty}", (tx, ty, 0.011), (3.4, 3.6), mats_day["cdi_terrazzo_dark"])
        add_pbr_ground_plane(scene, f"DoorGuide_{tx}_{ty}", (tx, ty, 0.015), (0.12, 3.6), mats_day["cdi_emi_cyan"])

    # Snap real elevated pedestrian skybridge (`urb_pedestrian_skywalk_24m`) off the Transit Hall's North Z=+6.0m portal!
    place_mesh(scene, urb_day["urb_pedestrian_skywalk_24m"], "ConnectedSkywalk_North", (+2.5, +33.2, +6.0), rot_deg=(0.0, 0.0, 90.0))

    # ALL 6 WALKABLE ROOF-OFF / CUTAWAY INTERIORS snapped cleanly around the shared pedestrian courtyard!
    # Taller 2-3F multi-level buildings along the North row (facing -Y into courtyard) so NOTHING occludes them:
    #   1. North-West:   Apartment Lobby & 3-Floor Switchback Stairs (16×14×12.4m)
    #   2. North-Center: Transit Skybridge Hall w/ Twin Escalators, Grand Stair & Glass Lift (24×14×10.4m)
    #   3. North-East:   2-Level City Cantina Bar w/ Curved Bar, Bottle Wall & VIP Mezzanine (16×16×8.4m)
    # Single-storey 5.2m interiors along the South row (facing +Y into courtyard) -> 100% unobstructed view inside!
    #   4. South-West:   Medbay Clinic w/ Reception, Lounge & 3 Open Med-Bed Bays (16×16×5.2m)
    #   5. South-Center: Tech Market Shop w/ Glass Display Cases, UI Kiosks & Open Stockroom (16×14×5.2m)
    #   6. South-East:   Industrial Dive Diner w/ Front+Rear Pass-Through Doors, Stools & Kitchen (16×14×5.2m)
    place_mesh(scene, cdi_cut["cdi_interior_apartment_lobby_stairs_16m__cutaway"], "Cut_AptLobby",    (-20.0, +14.5, 0.0), rot_deg=(0.0, 0.0, 0.0))
    place_mesh(scene, cdi_cut["cdi_interior_transit_skybridge_hall_24m__cutaway"], "Cut_TransitHall", (+2.5,  +14.5, 0.0), rot_deg=(0.0, 0.0, 0.0))
    place_mesh(scene, cdi_cut["cdi_interior_city_cantina_bar_16m__cutaway"],       "Cut_CantinaBar",  (+25.0, +15.5, 0.0), rot_deg=(0.0, 0.0, 0.0))

    place_mesh(scene, cdi_cut["cdi_interior_medbay_clinic_16m__cutaway"],          "Cut_Medbay",      (-19.5, -12.5, 0.0), rot_deg=(0.0, 0.0, 180.0))
    place_mesh(scene, cdi_cut["cdi_interior_tech_market_shop_16m__cutaway"],       "Cut_TechShop",    (+2.0,  -11.5, 0.0), rot_deg=(0.0, 0.0, 180.0))
    place_mesh(scene, cdi_cut["cdi_interior_industrial_dive_diner_16m__cutaway"],  "Cut_DiveDiner",   (+23.0, -11.5, 0.0), rot_deg=(0.0, 0.0, 180.0))

    # Central Pedestrian Courtyard Amenities (trees, civic benches, holo wayfinding totem, bollards — zero blocked doors!)
    place_mesh(scene, props_day["tree"],  "Cyd_TreeW",  (-9.5, +1.0, 0.0), scale=1.05)
    place_mesh(scene, props_day["tree"],  "Cyd_TreeE",  (+13.5, +1.0, 0.0), scale=1.05)
    place_mesh(scene, props_day["bench"], "Cyd_BenchC", (+2.0, +1.0, 0.0), scale=1.00)
    place_mesh(scene, props_day["totem"], "Cyd_Totem",  (+7.8, +1.0, 0.0), scale=1.00)
    place_mesh(scene, props_day["totem"], "Cyd_TotemW", (-3.8, +1.0, 0.0), scale=1.00)

    # Gentle overhead soft interior fill cards per cutaway room so under-mezzanine zones read crystal-clear!
    add_area_light(scene, "Fill_Cantina", (+25.0, +15.5, 11.0), energy=850.0, color=(1.00, 0.80, 0.54), size_x=10.0, size_y=10.0)
    add_area_light(scene, "Fill_Transit", (+2.5,  +14.5, 13.5), energy=950.0, color=(0.86, 0.96, 1.00), size_x=16.0, size_y=10.0)
    add_area_light(scene, "Fill_Apt",     (-20.0, +14.5, 15.0), energy=850.0, color=(1.00, 0.92, 0.80), size_x=10.0, size_y=10.0)
    add_area_light(scene, "Fill_Medbay",  (-19.5, -12.5, 9.0),  energy=800.0, color=(0.86, 0.98, 1.00), size_x=10.0, size_y=10.0)
    add_area_light(scene, "Fill_Tech",    (+2.0,  -11.5, 9.0),  energy=800.0, color=(0.88, 0.98, 0.96), size_x=10.0, size_y=9.0)
    add_area_light(scene, "Fill_Diner",   (+23.0, -11.5, 9.0),  energy=750.0, color=(1.00, 0.82, 0.56), size_x=10.0, size_y=9.0)

    # Crisp True Architectural Isometric / Orthographic Cutaway Camera exposing ALL 6 walkable interiors & courtyard!
    add_aimed_camera(
        scene, "Cam_Shot4",
        loc=(+18.0, -56.0, 62.0),
        target=(+2.0, +2.5, 1.8),
        ortho=True,
        ortho_scale=68.0,
    )

    out_path = os.path.join(OUT_DIR, "cdi_4_floorplan_cutaway_2level_walkability.jpg")
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[preview_cdi] Rendered Shot 4 ({time.time() - t0:.1f}s): {out_path}", flush=True)
    return out_path


# ===========================================================================
# Main CLI Entrypoint
# ===========================================================================
def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Render all 4 Cycles OptiX visual proof shots for city_diversity_interiors_kit.")
    ap.add_argument("--samples", type=int, default=96, help="Cycles samples per pixel (default: 96)")
    ap.add_argument("--shots", type=str, default="1,2,3,4", help="Comma-separated shot indices to render (default: 1,2,3,4)")
    args = ap.parse_args(argv)
    want = {int(s.strip()) for s in args.shots.split(",") if s.strip()}

    os.makedirs(OUT_DIR, exist_ok=True)
    scene = bpy.context.scene
    t_all = time.time()

    # Build needed in-memory full-PBR mesh caches once and reuse cleanly across shots
    mats_day = cdi.build_cdi_materials(twilight=False)
    mats_tw = cdi.build_cdi_materials(twilight=True)

    cdi_day: dict[str, bpy.types.Mesh] = {}
    cdi_tw: dict[str, bpy.types.Mesh] = {}
    cdi_cut: dict[str, bpy.types.Mesh] = {}
    urb_day: dict[str, bpy.types.Mesh] = {}
    urb_tw: dict[str, bpy.types.Mesh] = {}
    props_day: dict[str, bpy.types.Mesh] = {}
    props_tw: dict[str, bpy.types.Mesh] = {}

    if 1 in want:
        cdi_day, _ = cdi.build_cdi_kit_cache(
            mats_day,
            part_ids=[s["id"] for s in cdi.CDI_CATALOG if s["group"] == "A_diverse_silhouettes"],
            verbose=False,
        )
        urb_day = urb.build_urban_street_cache(twilight=False)
        props_day = build_dressing_cache(mats_day)
        render_shot_1_diverse_6_silhouettes(scene, cdi_day, urb_day, props_day, mats_day, samples=args.samples)

    if 2 in want or 3 in want:
        needed_tw = [
            "cdi_stepped_terrace_apartments_32m",
            "cdi_cylindrical_atrium_tower_32m",
            "cdi_brutalist_concrete_tenement_32m",
            "cdi_sawtooth_workshop_lofts_32m",
            "cdi_interior_city_cantina_bar_16m",
            "cdi_interior_tech_market_shop_16m",
            "cdi_interior_industrial_dive_diner_16m",
        ]
        cdi_tw, _ = cdi.build_cdi_kit_cache(mats_tw, part_ids=needed_tw, verbose=False)
        urb_tw = urb.build_urban_street_cache(twilight=True)
        props_tw = build_dressing_cache(mats_tw)
        if 2 in want:
            render_shot_2_cantina_to_tech_shop(scene, cdi_tw, urb_tw, props_tw, mats_tw, samples=args.samples)
        if 3 in want:
            render_shot_3_diner_and_tenement_alley(scene, cdi_tw, urb_tw, props_tw, mats_tw, samples=args.samples)

    if 4 in want:
        if not urb_day:
            urb_day = urb.build_urban_street_cache(twilight=False)
        if not props_day:
            props_day = build_dressing_cache(mats_day)
        cdi_cut, _ = cdi.build_cdi_kit_cache(
            mats_day,
            part_ids=[s["id"] for s in cdi.CDI_CATALOG if s["group"] == "B_walkable_interiors"],
            cutaway_roof=True,
            verbose=False,
        )
        render_shot_4_floorplan_cutaway(scene, cdi_cut, urb_day, props_day, mats_day, samples=args.samples)

    print(f"[preview_cdi] Completed shots {sorted(want)} in {time.time() - t_all:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
