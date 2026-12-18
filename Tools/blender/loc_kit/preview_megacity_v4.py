"""Renders Megacity v4 (`megacity_v4`) — Seamless Street-to-Skyline `micro_kit` + `megacity_v3` District!

Usage (ALWAYS run on live NVIDIA L4 GPU via Tools/cloud_gpu.py — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_megacity_v4.py \
      --sync-out SourceAssets/generated/loc_kit/megacity_v4

Outputs 4 dramatic 1600x900 NVIDIA L4 OptiX Cycles renders (samples=96) into
SourceAssets/generated/loc_kit/megacity_v4/:
  1. mc4_1_vesper_street_to_skyline_hero.jpg  — Wide establishing shot (100% micro_kit low-rise + 315m skyline!)
  2. mc4_2_eyelevel_starport_promenade.jpg    — Eye-level promenade beside signage, trusses, floodlights & Wyvern V4.5!
  3. mc4_3_microkit_concourse_interior.jpg    — Inside navigable micro_kit concourse looking out at Wyvern & towers!
  4. mc4_4_arden_twilight_harbor_v4.jpg       — Arden Port Meridian Coastal Twilight v4 with micro_kit waterfront docks!
"""

from __future__ import annotations

import argparse
import json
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

from loc_kit import megacity_v3_components as mc3  # noqa: E402
from loc_kit import megacity_v3_composer as mc3_comp  # noqa: E402
from loc_kit import megacity_v4_composer as mc4  # noqa: E402
from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402

OUT_DIR = mc4.MC4_OUT_DIR


# ---------------------------------------------------------------------------
# Scene, Camera & Cinematic Lighting Helpers
# ---------------------------------------------------------------------------
def clear_scene_keep_caches(scene: bpy.types.Scene) -> None:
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
    samples: int = 96,
    exposure: float = 0.06,
) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 24.0) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("Mc4Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.12
    cam_data.clip_end = 5000.0
    cam_obj = bpy.data.objects.new("Mc4Cam", cam_data)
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
    strength: float = 0.65,
    mist_density: float = 0.0,
    mist_color: tuple[float, float, float] = (0.64, 0.80, 0.96),
    mist_box_size: tuple[float, float, float] = (1800.0, 2000.0, 760.0),
    mist_center: tuple[float, float, float] = (0.0, 320.0, 220.0),
    mist_anisotropy: float = 0.65,
) -> bpy.types.Object | None:
    world = bpy.data.worlds.new("Mc4World")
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

    if mist_density > 1e-7:
        scene.cycles.volume_step_rate = 5.0
        scene.cycles.volume_max_steps = 16
        mat = bpy.data.materials.new("MC4_AtmoHaze")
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
        mesh = bpy.data.meshes.new("MC4_AtmoHazeBox")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mat)
        vobj = bpy.data.objects.new("MC4_AtmoHazeBox", mesh)
        vobj.location = Vector(mist_center)
        vobj.scale = Vector(mist_box_size)
        scene.collection.objects.link(vobj)
        return vobj
    return None


def setup_vesper_v4_lighting(
    scene: bpy.types.Scene,
    col: bpy.types.Collection,
    concourse_rig: mc4.LocalMicroRig,
    mist_density: float = 0.00032,
) -> bpy.types.Object | None:
    """Polar golden-blue alpine twilight sun + crisp promenade practical floods + warm concourse interior rig."""
    haze_obj = set_atmospheric_world(
        scene,
        horizon_col=(0.82, 0.50, 0.25),
        zenith_col=(0.025, 0.075, 0.22),
        ground_col=(0.08, 0.13, 0.22),
        strength=0.64,
        mist_density=mist_density,
        mist_color=(0.64, 0.80, 0.96),
        mist_box_size=(1800.0, 2000.0, 760.0),
        mist_center=(0.0, 320.0, 220.0),
        mist_anisotropy=0.65,
    )
    # Dramatic low-angle polar golden rim sun carving crisp speculars across micro_kit bevels & 315m skyline!
    sun = add_light(col, "VesperV4Sun", "SUN", (-220, -140, 175), energy=5.4, color=(1.0, 0.76, 0.48), angle_deg=1.4)
    aim_light(sun, (40.0, 76.0, 40.0))
    # Cool alpine sky bounce fill so shaded metal bevels & promenade facades read crisply
    fill = add_light(col, "VesperV4Fill", "SUN", (220, -80, 160), energy=1.05, color=(0.56, 0.78, 1.0), angle_deg=8.0)
    aim_light(fill, (-40.0, 60.0, 20.0))

    # Practical Starport Apron Floodlights highlighting the Hero Wyvern V4.5, Promenade & Grand Dome!
    for idx, (lx, ly, lz, tx, ty, col_rgb, en) in enumerate((
        (-38.0, -50.0, 8.2, -21.0, -44.0, (0.86, 0.95, 1.00), 32000.0),
        (-38.0, -34.0, 8.2, -22.0, -38.0, (1.00, 0.86, 0.62), 26000.0),
        ( 46.0, -48.0, 24.0,  28.0, -44.0, (0.82, 0.94, 1.00), 150000.0),
        (  8.0, -36.0, 24.0,   8.0,  -4.0, (1.00, 0.82, 0.54), 160000.0),
    )):
        sp = add_light(col, f"PromSpot_{idx}", "SPOT", (lx, ly, lz), energy=en, color=col_rgb, size=1.4, spot_deg=84.0, spot_blend=0.55)
        aim_light(sp, (tx, ty, 0.5))

    # Warm pendant & storefront practical pools tucked slightly behind trusses (zero glare on signage!)
    for idx, (px, py, pz, en, rgb) in enumerate((
        (-43.2, -55.0, 4.4, 3400.0, (1.00, 0.86, 0.64)),
        (-43.2, -48.0, 4.2, 3000.0, (0.64, 0.92, 1.00)),
        (-43.2, -41.5, 4.4, 3400.0, (1.00, 0.82, 0.56)),
        (-43.2, -32.0, 4.2, 3000.0, (1.00, 0.80, 0.52)),
        (-43.2, -24.0, 4.6, 3600.0, (0.70, 0.92, 1.00)),
    )):
        add_light(col, f"PromPractical_{idx}", "POINT", (px, py, pz), energy=en, color=rgb, size=0.8)

    add_light(col, "TransitDomeWarmV4", "POINT", (8.0, -4.0, 10.0), energy=68000.0, color=(1.0, 0.78, 0.46), size=4.0)
    add_light(col, "SkyHangarCyanV4", "POINT", (-14.0, 99.0, 96.0), energy=24000.0, color=(0.14, 0.88, 1.0), size=2.5)
    add_light(col, "OpsHangarCyanV4", "POINT", (-48.0, 14.0, 57.0), energy=20000.0, color=(0.14, 0.88, 1.0), size=2.2)

    # Interior Concourse Architectural Lighting (rich cinematic contrast: moody aerospace interior + blazing PRT-03 UI!)
    for idx, (lx, ly, lz, en, rgb, sz) in enumerate((
        (-4.5,  2.2, 4.8,  920.0, (1.00, 0.88, 0.72), 1.3),
        ( 4.5,  2.2, 4.8,  920.0, (1.00, 0.88, 0.72), 1.3),
        (-4.0, -2.0, 4.8,  720.0, (0.76, 0.90, 1.00), 1.5),
        ( 4.0, -2.0, 4.8,  720.0, (0.76, 0.90, 1.00), 1.5),
        ( 0.15, -0.55, 1.45, 520.0, (0.12, 0.90, 1.00), 0.50),  # Cyan holo-waypoint emitter pool!
        (-2.6,  1.2, 1.9,  320.0, (0.52, 0.90, 1.00), 0.65),    # Left console screen bounce
        ( 2.9,  1.4, 1.9,  320.0, (0.52, 0.90, 1.00), 0.65),    # Right console screen bounce
    )):
        wpos = concourse_rig.to_world(lx, ly, lz)
        add_light(col, f"ConcourseIntLight_{idx}", "POINT", wpos, energy=en, color=rgb, size=sz)

    # Soft directional interior bounce area light from ceiling behind camera onto consoles & chairs
    cam_fill_pos = concourse_rig.to_world(0.0, -3.5, 4.5)
    cam_fill_tgt = concourse_rig.to_world(0.2, 1.8, 0.9)
    af = add_light(col, "ConcourseKeyArea", "AREA", cam_fill_pos, energy=620.0, color=(1.0, 0.94, 0.86), size=5.0, size_y=2.2)
    aim_light(af, cam_fill_tgt)
    return haze_obj


def setup_arden_v4_lighting(scene: bpy.types.Scene, col: bpy.types.Collection) -> None:
    """Rain-slicked coastal cyber-twilight with rich amber & electric-cyan harbor reflections across dark ocean."""
    set_atmospheric_world(
        scene,
        horizon_col=(0.24, 0.35, 0.50),
        zenith_col=(0.012, 0.028, 0.075),
        ground_col=(0.014, 0.024, 0.044),
        strength=0.48,
        mist_density=0.00036,
        mist_color=(0.30, 0.48, 0.68),
        mist_box_size=(1800.0, 2000.0, 740.0),
        mist_center=(0.0, 320.0, 200.0),
        mist_anisotropy=0.68,
    )
    sun = add_light(col, "ArdenV4TwilightSun", "SUN", (220, -150, 115), energy=3.0, color=(0.64, 0.80, 1.0), angle_deg=3.2)
    aim_light(sun, (-30.0, 60.0, 36.0))
    rim = add_light(col, "ArdenV4HorizonRim", "SUN", (-240, -120, 75), energy=1.9, color=(1.0, 0.58, 0.24), angle_deg=3.8)
    aim_light(rim, (40.0, 80.0, 30.0))

    # Downward-aimed harbor dock floodlights illuminating micro_kit waterfront blocks & Wyverns (ZERO floating light blobs in ocean!)
    for idx, (lx, ly, lz, tx, ty, e, c) in enumerate((
        (-132.0, -58.0,  16.0, -132.0, -56.0, 220000.0, (1.00, 0.60, 0.18)),
        ( -84.0, -64.0,  16.0,  -84.0, -58.0, 200000.0, (0.14, 0.90, 1.00)),
        ( -46.0, -76.0,  16.0,  -46.0, -68.0, 240000.0, (0.14, 0.92, 1.00)),
        (   0.0, -76.0,  16.0,    0.0, -64.0, 200000.0, (0.20, 0.90, 1.00)),
        (  46.0, -76.0,  16.0,   46.0, -68.0, 240000.0, (1.00, 0.62, 0.16)),
        (  96.0, -58.0,  16.0,   96.0, -56.0, 200000.0, (0.14, 0.90, 1.00)),
        ( 138.0, -56.0,  16.0,  138.0, -54.0, 200000.0, (1.00, 0.56, 0.16)),
        ( -32.0, -48.0,  22.0,  -32.0, -44.0, 220000.0, (0.20, 0.90, 1.00)),
        (  32.0, -24.0,  22.0,   32.0, -18.0, 220000.0, (1.00, 0.62, 0.18)),
    )):
        sp = add_light(col, f"ArdenV4DockSpot_{idx}", "SPOT", (lx, ly, lz), energy=e, color=c, size=2.4, spot_deg=92.0, spot_blend=0.55)
        aim_light(sp, (tx, ty, -12.0))

    # Mid-tower billboard & skybridge practical accent pools
    for lx, ly, lz, e, c in (
        (-28.0,  52.0,  72.0, 110000.0, (0.10, 0.92, 1.00)),
        ( 84.0,  36.0,  66.0, 110000.0, (1.00, 0.50, 0.14)),
        ( 38.0,  90.0, 112.0, 120000.0, (1.00, 0.68, 0.26)),
        (-86.0,  42.0,  72.0, 100000.0, (0.16, 0.94, 0.72)),
    ):
        add_light(col, f"ArdenV4TowerGlow_{int(lx)}_{int(ly)}", "POINT", (lx, ly, lz), energy=e, color=c, size=4.0)


# ---------------------------------------------------------------------------
# Main 4-Render Pipeline on NVIDIA L4 OptiX GPU
# ---------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(description="Render Megacity v4 Street-to-Skyline Showcase.")
    parser.add_argument("--samples", type=int, default=96)
    parser.add_argument("--only", type=str, default="", help="Comma-separated render IDs (1..4)")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(argv)
    only_set = {s.strip() for s in args.only.split(",") if s.strip()} if args.only else {"1", "2", "3", "4"}

    t_all = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    print("[preview_megacity_v4] Building 50-part micro_kit cache + extra concourse UI parts...", flush=True)
    t0 = time.time()
    palettes = mc4.build_v4_micro_palettes()
    mk_cache = mk.build_micro_kit_cache(palettes["vesper_civic"], export_dir=None, verbose=False)
    mc4.build_v4_extra_micro_parts(mk_cache, palettes["vesper_concourse_int"])
    mk_unique_tris = sum(mk._mesh_tri_count(m) for m in mk_cache.values())
    print(f"[preview_megacity_v4] micro_kit ready: {len(mk_cache)} parts ({mk_unique_tris:,d} unique tris) in {time.time() - t0:.1f}s", flush=True)

    print("[preview_megacity_v4] Warming megacity_v3 24-component macro cache + billboards...", flush=True)
    t1 = time.time()
    mc3.ensure_billboards_atlas()
    mc3.ensure_interior_maps()
    mc3_cache = mc3_comp.Mc3ComponentCache(base_biome="vesper")
    for pname in mc3.MC3_COMPONENTS.keys():
        mc3_cache.get_mesh(pname)
    mc3_unique_tris = sum(mc3_cache.tris.values())
    print(f"[preview_megacity_v4] megacity_v3 ready: {len(mc3_cache.meshes)} parts ({mc3_unique_tris:,d} unique tris) in {time.time() - t1:.1f}s", flush=True)

    sc = bpy.context.scene
    manifest: dict[str, Any] = {
        "kit": "megacity_v4",
        "micro_kit_parts": len(mk_cache),
        "micro_kit_unique_tris": mk_unique_tris,
        "megacity_v3_parts": len(mc3_cache.meshes),
        "megacity_v3_unique_tris": mc3_unique_tris,
        "samples": args.samples,
        "renders": {},
    }

    # --- RENDERS 1, 2, 3: Unified Vesper New Highspire v4 Street-to-Skyline + Concourse Interior ---
    if any(k in only_set for k in ("1", "2", "3")):
        t_v = time.time()
        print("[preview_megacity_v4] Composing Vesper New Highspire v4 (100% micro_kit low-rise + concourse + 18 towers)...", flush=True)
        clear_scene_keep_caches(sc)
        v_stats = mc4.compose_vesper_megacity_v4(sc, mc3_cache, mk_cache, palettes)
        concourse = v_stats["concourse"]
        lcol = bpy.data.collections.new("VesperV4Lights")
        sc.collection.children.link(lcol)
        haze_obj = setup_vesper_v4_lighting(sc, lcol, concourse["rig_int"], mist_density=0.00030)
        print(
            f"[preview_megacity_v4] Vesper v4 composed in {time.time() - t_v:.1f}s "
            f"({v_stats['mk_lowrise_blocks']} micro_kit blocks, {v_stats['mk_part_instances']:,d} micro_kit instances, "
            f"{v_stats['towers']} towers up to {v_stats['max_height_m']}m)",
            flush=True,
        )

        # Render 1: Epic Wide Establishing Shot (`mc4_1_vesper_street_to_skyline_hero.jpg`)
        if "1" in only_set:
            tr = time.time()
            p1 = os.path.join(OUT_DIR, "mc4_1_vesper_street_to_skyline_hero.jpg")
            configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.06)
            set_camera(sc, eye=(-224.0, -324.0, 124.0), target=(2.0, 48.0, 104.0), lens=24.0)
            sc.render.filepath = p1
            bpy.ops.render.render(write_still=True)
            dt = round(time.time() - tr, 2)
            print(f"[preview_megacity_v4] [1/4] Saved {p1} in {dt}s", flush=True)
            manifest["renders"]["mc4_1_vesper_street_to_skyline_hero.jpg"] = {
                "elapsed_s": dt,
                "mk_lowrise_blocks": v_stats["mk_lowrise_blocks"],
                "mk_part_instances": v_stats["mk_part_instances"],
                "towers": v_stats["towers"],
            }

        # Render 2: Jaw-Dropping Human-Scale Eye-Level Starport Promenade (`mc4_2_eyelevel_starport_promenade.jpg`)
        if "2" in only_set:
            tr = time.time()
            p2 = os.path.join(OUT_DIR, "mc4_2_eyelevel_starport_promenade.jpg")
            configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.10)
            # Standing on the micro_kit promenade beside HANGAR BAY 01 / SECTOR 07 TRANSIT, caged floods,
            # bolted overhead Warren-truss skywalks & parked Wyvern V4.5, looking up at 315m skyscrapers!
            set_camera(sc, eye=(-41.8, -62.2, 2.25), target=(-24.0, -14.0, 21.0), lens=19.0)
            sc.render.filepath = p2
            bpy.ops.render.render(write_still=True)
            dt = round(time.time() - tr, 2)
            print(f"[preview_megacity_v4] [2/4] Saved {p2} in {dt}s", flush=True)
            manifest["renders"]["mc4_2_eyelevel_starport_promenade.jpg"] = {"elapsed_s": dt}

        # Render 3: Inside the Navigable `micro_kit` Starport Security & Transit Concourse (`mc4_3_microkit_concourse_interior.jpg`)
        if "3" in only_set:
            tr = time.time()
            p3 = os.path.join(OUT_DIR, "mc4_3_microkit_concourse_interior.jpg")
            # Keep atmospheric haze box cleanly outside the foreground interior (move slightly further north)
            # so interior contrast stays razor-sharp while distant skyscrapers keep icy alpine depth!
            if haze_obj is not None:
                haze_obj.location = Vector((0.0, 480.0, 220.0))
                haze_obj.scale = Vector((1800.0, 1020.0, 760.0))
            configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.06)
            rig_i: mc4.LocalMicroRig = concourse["rig_int"]
            cam_eye = rig_i.to_world(-0.25, -3.70, 1.92)
            cam_tgt = rig_i.to_world(0.25, 24.0, 5.10)
            set_camera(sc, eye=cam_eye, target=cam_tgt, lens=18.5)
            sc.render.filepath = p3
            bpy.ops.render.render(write_still=True)
            dt = round(time.time() - tr, 2)
            print(f"[preview_megacity_v4] [3/4] Saved {p3} in {dt}s", flush=True)
            manifest["renders"]["mc4_3_microkit_concourse_interior.jpg"] = {"elapsed_s": dt}

    # --- RENDER 4: Arden Port Meridian Coastal Twilight v4 (`mc4_4_arden_twilight_harbor_v4.jpg`) ---
    if "4" in only_set:
        t_a = time.time()
        print("[preview_megacity_v4] Composing Arden Port Meridian Coastal Twilight v4 (100% micro_kit waterfront docks)...", flush=True)
        clear_scene_keep_caches(sc)
        a_stats = mc4.compose_arden_twilight_harbor_v4(sc, mc3_cache, mk_cache, palettes)
        lcol = bpy.data.collections.new("ArdenV4Lights")
        sc.collection.children.link(lcol)
        setup_arden_v4_lighting(sc, lcol)
        print(
            f"[preview_megacity_v4] Arden v4 composed in {time.time() - t_a:.1f}s "
            f"({a_stats['mk_lowrise_blocks']} micro_kit waterfront blocks, {a_stats['mk_part_instances']:,d} micro_kit instances)",
            flush=True,
        )
        tr = time.time()
        p4 = os.path.join(OUT_DIR, "mc4_4_arden_twilight_harbor_v4.jpg")
        configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.28)
        set_camera(sc, eye=(-156.0, -264.0, 48.0), target=(6.0, 42.0, 74.0), lens=21.0)
        sc.render.filepath = p4
        bpy.ops.render.render(write_still=True)
        dt = round(time.time() - tr, 2)
        print(f"[preview_megacity_v4] [4/4] Saved {p4} in {dt}s", flush=True)
        manifest["renders"]["mc4_4_arden_twilight_harbor_v4.jpg"] = {
            "elapsed_s": dt,
            "mk_lowrise_blocks": a_stats["mk_lowrise_blocks"],
            "mk_part_instances": a_stats["mk_part_instances"],
            "towers": a_stats["towers"],
        }

    manifest["total_elapsed_s"] = round(time.time() - t_all, 2)
    mpath = os.path.join(OUT_DIR, "megacity_v4_manifest.json")
    with open(mpath, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    print(f"[preview_megacity_v4] ALL DONE in {manifest['total_elapsed_s']}s -> {OUT_DIR}", flush=True)


if __name__ == "__main__":
    main()
