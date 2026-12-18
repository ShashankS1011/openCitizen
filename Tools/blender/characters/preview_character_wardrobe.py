#!/usr/bin/env python3
"""SpaceGame Hard-Sci-Fi Character Wardrobe Kit — 4-Shot 1600x900 Cycles OptiX Visual Proof Renderer (Pass 2).

Renders 4 dramatic, mathematically framed 1600x900 Cycles OptiX GPU shots into
`SourceAssets/generated/characters/wardrobe_v1/`:

  1. char_v1_1_full_6_outfit_lineup.jpg            — ALL 6 hard-sci-fi outfits head-to-boot in staggered studio lineup
  2. char_v1_2_pilot_and_marine_hero_closeup.jpg   — Tight 3/4 upper-body & full-helmet close-up (Pilot + Marine)
  3. char_v1_3_civic_spacer_and_miner_closeup.jpg  — Tight 3/4 close-up (Civic Coat + Frontier Spacer + Industrial Rig)
  4. char_v1_4_in_world_starport_scale_check.jpg   — 4 dressed 1.76 m characters on golden-hour Vaelen Cross starport
                                                     apron beside Wyvern V4.5, ATC Tower, Customs Warehouse & micro_kit

ALWAYS run on AWS NVIDIA L4 GPU (NEVER local Mac Blender!):
  python3 Tools/cloud_gpu.py blender Tools/blender/characters/preview_character_wardrobe.py \\
    --sync-out SourceAssets/generated/characters/wardrobe_v1 \\
    -- --wardrobe-dir SourceAssets/generated/characters/wardrobe_v1 --samples 112
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from typing import Any

import bpy
from mathutils import Euler, Vector

HERE = Path(__file__).resolve().parent
BLENDER_DIR = HERE.parent
LOC_KIT_DIR = BLENDER_DIR / "loc_kit"
PROJECT = HERE.parents[2]
for p in (str(HERE), str(LOC_KIT_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import character_pbr as cpbr  # noqa: E402
import pbr_materials as loc_pbr  # noqa: E402


ARCHETYPE_ORDER = [
    "concord_flightsuit_pilot",
    "arden_marine_armor",
    "industrial_rig_jumpsuit",
    "concord_civic_coat",
    "frontier_spacer_jacket",
    "dockworker_vest_rig",
]


def _clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for m in list(bpy.data.meshes):
        if m.users == 0:
            bpy.data.meshes.remove(m)
    for mat in list(bpy.data.materials):
        if mat.users == 0:
            bpy.data.materials.remove(mat)
    for lt in list(bpy.data.lights):
        if lt.users == 0:
            bpy.data.lights.remove(lt)
    for cam in list(bpy.data.cameras):
        if cam.users == 0:
            bpy.data.cameras.remove(cam)


def _setup_cycles_optix(scene: bpy.types.Scene, width: int = 1600, height: int = 900, samples: int = 112, exposure: float = -0.35):
    loc_pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 95
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        try:
            scene.view_settings.look = "None"
        except Exception:
            pass
    scene.view_settings.exposure = exposure
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.sample_clamp_indirect = 8.0


def _import_glb_under_empty(glb_path: Path, name: str, parent_empty: bpy.types.Object) -> list[bpy.types.Object]:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    imported = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    for o in imported:
        if o.parent is None:
            o.parent = parent_empty
    return imported


def load_dressed_character(
    wardrobe_dir: Path,
    manifest: dict[str, Any],
    archetype: str,
    loc: tuple[float, float, float],
    yaw_deg: float = 0.0,
    tag: str = "",
) -> bpy.types.Object:
    entry = manifest["outfits"][archetype]
    root_name = f"Char_{tag or archetype}"
    root = bpy.data.objects.new(root_name, None)
    bpy.context.scene.collection.objects.link(root)

    outfit_glb = wardrobe_dir / entry["glb"]
    standin_glb = wardrobe_dir / entry["standin_showcase_glb"]
    skin_overrides = entry.get("standin_skin_overrides", {})

    objs = _import_glb_under_empty(outfit_glb, f"{root_name}_outfit", root)
    if standin_glb.exists():
        objs += _import_glb_under_empty(standin_glb, f"{root_name}_body", root)

    for obj in objs:
        if obj.type == "MESH":
            cpbr.upgrade_object_materials_to_cycles(obj, skin_overrides=skin_overrides)

    root.location = Vector(loc)
    root.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    return root


def _aim_object(obj: bpy.types.Object, target: tuple[float, float, float]):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _add_area_light(
    name: str,
    loc: tuple[float, float, float],
    target: tuple[float, float, float],
    energy: float,
    color: tuple[float, float, float],
    size_x: float,
    size_y: float,
    hide_glossy: bool = False,
):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"
    ld.size = size_x
    ld.size_y = size_y
    ld.energy = energy
    ld.color = color
    obj = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(loc)
    _aim_object(obj, target)
    if hide_glossy:
        try:
            obj.visible_glossy = False
        except Exception:
            pass
    return obj


def _set_camera(scene: bpy.types.Scene, eye: tuple[float, float, float], target: tuple[float, float, float], lens: float = 50.0, fstop: float = 5.6):
    cd = bpy.data.cameras.new("StudioCam")
    cd.lens = lens
    cd.clip_start = 0.05
    cd.clip_end = 1000.0
    cd.dof.use_dof = True
    cd.dof.focus_distance = float((Vector(target) - Vector(eye)).length)
    cd.dof.aperture_fstop = fstop
    cam = bpy.data.objects.new("StudioCam", cd)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = Vector(eye)
    _aim_object(cam, target)
    scene.camera = cam
    return cam


def _build_studio_hangar_stage(scene: bpy.types.Scene, wide: bool = True):
    """Moody, subtly reflective dark brushed-titanium hangar studio deck + soft architectural backdrop."""
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.022, 0.028, 0.040, 1.0)
    bg.inputs["Strength"].default_value = 0.35
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    bpy.ops.mesh.primitive_plane_add(size=28.0, location=(0.0, 2.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "StudioHangarDeck"
    fmat = loc_pbr.get_layered_material(
        "CharStudio_HangarFloor", "brushed_titanium",
        tint=(0.095, 0.108, 0.125), climate="none", climate_amount=0.0,
        wealth=0.84, wear=0.22, uv_scale=0.60, triplanar=True,
        rough_bias=-0.16, metallic_override=0.52, bump_strength=0.18,
    )
    floor.data.materials.append(fmat)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.92, 0.002))
    stripe = bpy.context.active_object
    stripe.scale = (12.0 if wide else 4.5, 0.045, 0.004)
    stripe.data.materials.append(cpbr.build_cycles_material("ind_safety_amber"))

    bpy.ops.mesh.primitive_plane_add(size=26.0, location=(0.0, 4.8, 5.0))
    wall = bpy.context.active_object
    wall.name = "StudioBackdropWall"
    wall.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    wmat = loc_pbr.get_layered_material(
        "CharStudio_Backdrop", "concrete_brutalist",
        tint=(0.052, 0.060, 0.074), climate="none", climate_amount=0.0,
        wealth=0.85, wear=0.10, uv_scale=0.35, triplanar=True,
        rough_bias=0.14, metallic_override=0.08, bump_strength=0.18,
    )
    wall.data.materials.append(wmat)

    rib_mat = loc_pbr.get_layered_material(
        "CharStudio_WallRib", "brushed_titanium",
        tint=(0.055, 0.062, 0.072), climate="none", climate_amount=0.0,
        wealth=0.82, wear=0.14, uv_scale=0.55, triplanar=True,
        rough_bias=0.0, metallic_override=0.72, bump_strength=0.22,
    )
    strip_mat = cpbr.build_cycles_material("emissive_cyan_hud", extra_spec={"strength": 2.4})
    for rx in (-4.8, -2.4, 0.0, 2.4, 4.8):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(rx, 4.55, 2.6))
        rib = bpy.context.active_object
        rib.scale = (0.18, 0.28, 5.4)
        rib.data.materials.append(rib_mat)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(rx + 0.12, 4.44, 1.85))
        cove = bpy.context.active_object
        cove.scale = (0.018, 0.02, 2.8)
        cove.data.materials.append(strip_mat)


# ---------------------------------------------------------------------------
# SHOT 1: Full 6-Outfit Hard-Sci-Fi Studio Lineup (ALL 6 Characters Completely Framed!)
# ---------------------------------------------------------------------------

def render_shot_1_lineup(wardrobe_dir: Path, manifest: dict[str, Any], samples: int):
    _clear_scene()
    scene = bpy.context.scene
    _setup_cycles_optix(scene, 1600, 900, samples=samples, exposure=-0.35)
    _build_studio_hangar_stage(scene, wide=True)

    # Alternating depth stagger + clean X spacing -> ZERO overlapping fingertips & ALL 6 fit cleanly!
    xs = [-2.50, -1.50, -0.50, +0.50, +1.50, +2.50]
    ys = [+0.28, -0.26, +0.20, -0.26, +0.20, -0.24]
    yaws = [18.0, 13.0, 7.0, -7.0, -13.0, -18.0]
    for arch, x, y, yaw in zip(ARCHETYPE_ORDER, xs, ys, yaws):
        load_dressed_character(wardrobe_dir, manifest, arch, (x, y, 0.0), yaw_deg=yaw)

    # Moody AAA 3-Point Softbox + Rim Lighting (rich darks, gleaming metallic highlights, warm skin!)
    _add_area_light("Key_WarmSoftbox", (-4.2, -5.2, 3.5), (0.3, 0.0, 1.00), 920.0, (1.00, 0.89, 0.76), 4.0, 2.4)
    _add_area_light("Fill_CoolBounce", (+4.6, -4.8, 2.1), (-0.4, 0.0, 1.00), 260.0, (0.68, 0.84, 1.00), 4.4, 2.6, hide_glossy=True)
    _add_area_light("Rim_BackCool", (0.0, +3.2, 3.0), (0.0, 0.0, 1.15), 980.0, (0.60, 0.82, 1.00), 7.2, 1.2)
    _add_area_light("Rim_SideAmber", (-5.4, +1.6, 2.1), (-1.2, 0.0, 1.10), 420.0, (1.00, 0.64, 0.30), 2.0, 2.4)
    _add_area_light("Top_HangarSoft", (0.0, -0.4, 4.8), (0.0, 0.0, 1.0), 280.0, (0.94, 0.96, 1.00), 6.5, 1.8, hide_glossy=True)

    # Mathematically framed: 46 mm at 8.80 m -> 6.89 m wide -> ALL 6 characters separated with generous margins!
    _set_camera(scene, eye=(0.0, -8.80, 1.06), target=(0.0, 0.0, 0.92), lens=46.0, fstop=7.1)
    out_path = wardrobe_dir / "char_v1_1_full_6_outfit_lineup.jpg"
    scene.render.filepath = str(out_path)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[preview_wardrobe] Rendered {out_path.name} in {time.time() - t0:.1f}s")


# ---------------------------------------------------------------------------
# SHOT 2: Tight Hero 3/4 Upper-Body & Full-Helmet Close-up (Concord Pilot + Arden Marine)
# ---------------------------------------------------------------------------

def render_shot_2_pilot_marine_closeup(wardrobe_dir: Path, manifest: dict[str, Any], samples: int):
    _clear_scene()
    scene = bpy.context.scene
    _setup_cycles_optix(scene, 1600, 900, samples=samples, exposure=-0.40)
    _build_studio_hangar_stage(scene, wide=False)

    load_dressed_character(wardrobe_dir, manifest, "concord_flightsuit_pilot", (-0.48, -0.06, 0.0), yaw_deg=18.0)
    load_dressed_character(wardrobe_dir, manifest, "arden_marine_armor", (+0.48, +0.08, 0.0), yaw_deg=-22.0)

    # Dramatic raking key light + crisp dual colored rim lights carving armor chamfers & visors!
    _add_area_light("Hero_Key", (-2.4, -2.5, 2.40), (0.0, 0.0, 1.38), 380.0, (1.00, 0.90, 0.78), 1.6, 1.4)
    _add_area_light("Hero_Fill", (+2.6, -2.2, 1.75), (-0.1, 0.0, 1.36), 115.0, (0.68, 0.84, 1.00), 2.2, 1.8, hide_glossy=True)
    _add_area_light("Hero_RimLeft", (-1.9, +1.8, 2.20), (-0.35, 0.0, 1.45), 420.0, (0.58, 0.82, 1.00), 1.6, 1.8)
    _add_area_light("Hero_RimRight", (+2.0, +1.7, 2.15), (+0.38, 0.0, 1.45), 480.0, (1.00, 0.62, 0.28), 1.6, 1.8)
    _add_area_light("Hero_VisorCatch", (0.2, -1.8, 2.60), (0.0, 0.0, 1.58), 120.0, (0.94, 0.97, 1.00), 0.7, 0.35)

    # Full headroom above BOTH helmets & comms whip antenna while showing torso harnesses & glowing HUDs!
    _set_camera(scene, eye=(0.0, -3.22, 1.46), target=(0.0, 0.0, 1.41), lens=58.0, fstop=4.5)
    out_path = wardrobe_dir / "char_v1_2_pilot_and_marine_hero_closeup.jpg"
    scene.render.filepath = str(out_path)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[preview_wardrobe] Rendered {out_path.name} in {time.time() - t0:.1f}s")


# ---------------------------------------------------------------------------
# SHOT 3: Tight Hero 3/4 Close-up (Civic Coat + Frontier Spacer + Industrial Rig)
# ---------------------------------------------------------------------------

def render_shot_3_civic_spacer_miner_closeup(wardrobe_dir: Path, manifest: dict[str, Any], samples: int):
    _clear_scene()
    scene = bpy.context.scene
    _setup_cycles_optix(scene, 1600, 900, samples=samples, exposure=-0.38)
    _build_studio_hangar_stage(scene, wide=False)

    # Staggered trio with zero overlapping hands & clean view of Andor coat clasps, leather/scarf & dorsal hydraulic pistons!
    load_dressed_character(wardrobe_dir, manifest, "concord_civic_coat", (-0.82, +0.12, 0.0), yaw_deg=18.0)
    load_dressed_character(wardrobe_dir, manifest, "frontier_spacer_jacket", (0.00, -0.18, 0.0), yaw_deg=-10.0)
    load_dressed_character(wardrobe_dir, manifest, "industrial_rig_jumpsuit", (+0.82, +0.12, 0.0), yaw_deg=-26.0)

    _add_area_light("Trio_Key", (-2.8, -2.7, 2.45), (0.05, 0.0, 1.30), 480.0, (1.00, 0.88, 0.74), 1.9, 1.7)
    _add_area_light("Trio_Fill", (+3.0, -2.5, 1.85), (-0.1, 0.0, 1.28), 145.0, (0.72, 0.86, 1.00), 2.5, 1.9, hide_glossy=True)
    _add_area_light("Trio_RimCool", (-1.0, +2.3, 2.35), (0.0, 0.0, 1.38), 540.0, (0.62, 0.84, 1.00), 3.6, 1.4)
    _add_area_light("Trio_RimWarm", (+2.5, +1.5, 2.15), (+0.55, 0.0, 1.38), 460.0, (1.00, 0.64, 0.30), 1.6, 1.8)

    _set_camera(scene, eye=(0.0, -3.72, 1.40), target=(0.0, 0.0, 1.30), lens=55.0, fstop=5.0)
    out_path = wardrobe_dir / "char_v1_3_civic_spacer_and_miner_closeup.jpg"
    scene.render.filepath = str(out_path)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[preview_wardrobe] Rendered {out_path.name} in {time.time() - t0:.1f}s")


# ---------------------------------------------------------------------------
# SHOT 4: In-World Vaelen Cross / Starport Apron Scale Check (Balanced Golden-Hour Exposure!)
# ---------------------------------------------------------------------------

def _apply_world_pbr_to_imported(objs: list[bpy.types.Object], is_ship: bool = False):
    for obj in objs:
        if obj.type != "MESH" or obj.data is None:
            continue
        # Handle GLBs exported without embedded material slots (st2_* & mk_* architecture/props!)
        if len(obj.data.materials) == 0:
            oname = obj.name.lower()
            if "bollard" in oname or "strobe" in oname:
                key = "CharScale_Fallback_Bollard"
                m = bpy.data.materials.get(key) or loc_pbr.get_layered_material(
                    key, "painted_steel", tint=(0.68, 0.30, 0.06), climate="arid", climate_amount=0.18,
                    wealth=0.68, wear=0.45, uv_scale=0.85, rough_bias=0.0, metallic_override=0.30,
                )
            elif "console" in oname or "cryo" in oname or "floodlight" in oname or "mk_" in oname:
                key = "CharScale_Fallback_MicroMetal"
                m = bpy.data.materials.get(key) or loc_pbr.get_layered_material(
                    key, "brushed_titanium", tint=(0.20, 0.23, 0.27), climate="arid", climate_amount=0.16,
                    wealth=0.72, wear=0.38, uv_scale=0.75, rough_bias=0.02, metallic_override=0.68,
                )
            else:
                key = "CharScale_Fallback_StarportArch"
                m = bpy.data.materials.get(key) or loc_pbr.get_layered_material(
                    key, "concrete_brutalist", tint=(0.48, 0.42, 0.35), climate="arid", climate_amount=0.30,
                    wealth=0.68, wear=0.42, uv_scale=0.22, rough_bias=0.04, metallic_override=0.08,
                )
            obj.data.materials.append(m)
            continue
        for i, mat in enumerate(obj.data.materials):
            if mat is None:
                continue
            s = mat.name.lower().split(".")[0]
            key = f"CharScale_{'Ship' if is_ship else 'Env'}_{s}"
            existing = bpy.data.materials.get(key)
            if existing is not None:
                obj.data.materials[i] = existing
                continue
            if is_ship:
                if s == "hull_primary":
                    m = loc_pbr.get_layered_material(key, "brushed_titanium", tint=(0.64, 0.62, 0.58), climate="arid", climate_amount=0.14, wealth=0.78, wear=0.35, uv_scale=0.65, rough_bias=-0.04, metallic_override=0.42, bump_strength=0.30)
                elif s in ("hull_secondary", "interior_panel"):
                    m = loc_pbr.get_layered_material(key, "brushed_titanium", tint=(0.20, 0.23, 0.26), climate="arid", climate_amount=0.12, wealth=0.76, wear=0.36, uv_scale=0.72, rough_bias=-0.02, metallic_override=0.70, bump_strength=0.34)
                elif s == "hull_accent":
                    m = loc_pbr.get_layered_material(key, "painted_steel", tint=(0.76, 0.28, 0.05), climate="arid", climate_amount=0.08, wealth=0.80, wear=0.30, uv_scale=0.80, rough_bias=-0.02, metallic_override=0.22, bump_strength=0.30)
                elif s in ("glass", "visor"):
                    m = cpbr.build_cycles_material("pilot_visor_gold", mat_override=bpy.data.materials.new(key))
                elif "light" in s or "engine" in s or "screen" in s or "display" in s:
                    col = (0.15, 0.80, 1.0) if ("engine" in s or "screen" in s or "display" in s) else (1.0, 0.88, 0.65)
                    m = loc_pbr.get_emissive_material(key, col, strength=5.5)
                else:
                    m = loc_pbr.get_layered_material(key, "brushed_titanium", tint=(0.12, 0.135, 0.155), climate="arid", climate_amount=0.10, wealth=0.78, wear=0.32, uv_scale=0.85, rough_bias=0.02, metallic_override=0.80, bump_strength=0.30)
                obj.data.materials[i] = m
            else:
                if "emissive_cyan" in s or "ui_screen" in s:
                    m = loc_pbr.get_emissive_material(key, (0.10, 0.82, 1.0), strength=4.5)
                elif "emissive_amber" in s or "emissive_warm" in s:
                    m = loc_pbr.get_emissive_material(key, (1.0, 0.60, 0.16), strength=5.0)
                elif "emissive_red" in s:
                    m = loc_pbr.get_emissive_material(key, (1.0, 0.12, 0.06), strength=5.5)
                elif "glass" in s or "visor" in s:
                    m = loc_pbr.get_glass_material(key, tint=(0.35, 0.55, 0.68), roughness=0.08)
                elif "asphalt" in s or "tarmac" in s or "pad" in s:
                    m = loc_pbr.get_layered_material(key, "asphalt_pad", tint=(0.36, 0.35, 0.34), climate="arid", climate_amount=0.22, wealth=0.65, wear=0.42, uv_scale=0.35)
                elif "sandstone" in s or "plaster" in s or "paver" in s or "conc" in s:
                    m = loc_pbr.get_layered_material(key, "sandstone_block", tint=(0.56, 0.48, 0.38), climate="arid", climate_amount=0.26, wealth=0.68, wear=0.38, uv_scale=0.38)
                elif "ochre" in s or "accent" in s:
                    m = loc_pbr.get_layered_material(key, "painted_steel", tint=(0.68, 0.34, 0.06), climate="arid", climate_amount=0.14, wealth=0.72, wear=0.40, uv_scale=0.65)
                elif "chrome" in s or "titanium" in s or "armor" in s or "ceramic" in s:
                    m = loc_pbr.get_layered_material(key, "brushed_titanium", tint=(0.28, 0.31, 0.35), climate="arid", climate_amount=0.14, wealth=0.75, wear=0.34, uv_scale=0.65)
                else:
                    m = loc_pbr.get_layered_material(key, "brushed_titanium", tint=(0.14, 0.155, 0.175), climate="arid", climate_amount=0.14, wealth=0.70, wear=0.38, uv_scale=0.75, metallic_override=0.65)
                obj.data.materials[i] = m


def _place_glb_grounded(glb_path: Path, loc: tuple[float, float, float], yaw_deg: float = 0.0, scale: float = 1.0, is_ship: bool = False, extra_glbs: list[Path] | None = None) -> tuple[bpy.types.Object, float]:
    root = bpy.data.objects.new(glb_path.stem, None)
    bpy.context.scene.collection.objects.link(root)
    all_objs = _import_glb_under_empty(glb_path, glb_path.stem, root)
    for eg in (extra_glbs or []):
        if eg.exists():
            all_objs += _import_glb_under_empty(eg, eg.stem, root)
    bpy.context.view_layer.update()

    lo_x = lo_y = lo_z = 1e9
    hi_x = hi_y = hi_z = -1e9
    for o in all_objs:
        if o.type != "MESH" or o.data is None:
            continue
        mw = o.matrix_world
        for v in o.data.vertices:
            wp = mw @ v.co
            lo_x, hi_x = min(lo_x, wp.x), max(hi_x, wp.x)
            lo_y, hi_y = min(lo_y, wp.y), max(hi_y, wp.y)
            lo_z, hi_z = min(lo_z, wp.z), max(hi_z, wp.z)

    _apply_world_pbr_to_imported(all_objs, is_ship=is_ship)
    if lo_z < 1e8:
        cx, cy = 0.5 * (lo_x + hi_x), 0.5 * (lo_y + hi_y)
        for o in all_objs:
            if o.parent == root:
                o.location.x -= cx
                o.location.y -= cy
                o.location.z -= lo_z
    root.location = Vector(loc)
    root.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    root.scale = Vector((scale, scale, scale))
    return root, (hi_z - lo_z) * scale if lo_z < 1e8 else 0.0


def render_shot_4_starport_scale_check(wardrobe_dir: Path, manifest: dict[str, Any], samples: int):
    _clear_scene()
    scene = bpy.context.scene
    # Balanced cinematic golden-hour exposure (ZERO white-out!)
    _setup_cycles_optix(scene, 1600, 900, samples=samples, exposure=-0.50)

    # Crisp golden-hour Nishita/Multiple-Scattering desert sky (sun_disc=False so single SUN lamp controls contrast!)
    world = bpy.data.worlds.new("StarportWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = False
    sky.sun_elevation = math.radians(16.0)
    sky.sun_rotation = math.radians(125.0)
    sky.air_density = 1.45
    if hasattr(sky, "aerosol_density"):
        sky.aerosol_density = 2.10
    elif hasattr(sky, "dust_density"):
        sky.dust_density = 2.10
    if hasattr(sky, "ozone_density"):
        sky.ozone_density = 1.4
    bg.inputs["Strength"].default_value = 0.22
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Starport Apron Tarmac Deck at Z = 0.000 m + desert surround
    bpy.ops.mesh.primitive_plane_add(size=180.0, location=(0.0, 20.0, -0.02))
    desert = bpy.context.active_object
    desert.data.materials.append(loc_pbr.get_layered_material("CharScale_Desert", "desert_dirt", tint=(0.62, 0.48, 0.34), climate="arid", climate_amount=0.4, uv_scale=0.12))

    bpy.ops.mesh.primitive_plane_add(size=72.0, location=(0.0, 12.0, 0.0))
    apron_slab = bpy.context.active_object
    apron_slab.data.materials.append(loc_pbr.get_layered_material("CharScale_Apron", "asphalt_pad", tint=(0.34, 0.33, 0.32), climate="arid", climate_amount=0.22, wealth=0.68, wear=0.38, uv_scale=0.28))

    # Painted starport landing-pad hazard edge stripes
    pad_stripe_mat = cpbr.build_cycles_material("ind_safety_amber")
    for sy_line in (-1.2, 2.8):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, sy_line, 0.003))
        st = bpy.context.active_object
        st.scale = (28.0, 0.16, 0.006)
        st.data.materials.append(pad_stripe_mat)

    st2_dir = PROJECT / "SourceAssets" / "generated" / "loc_kit" / "starport_town_v2"
    mk_dir = PROJECT / "SourceAssets" / "generated" / "loc_kit" / "micro_kit"
    ship_dir = PROJECT / "SourceAssets" / "generated" / "ship_v4"

    tower_glb = st2_dir / "st2_control_tower_monolith_36m.glb"
    if tower_glb.exists():
        _place_glb_grounded(tower_glb, (-21.0, 34.0, 0.0), yaw_deg=-22.0)
    wh_glb = st2_dir / "st2_cargo_customs_warehouse_28m.glb"
    if wh_glb.exists():
        _place_glb_grounded(wh_glb, (+23.0, 36.0, 0.0), yaw_deg=18.0)

    ship_glb = ship_dir / "ship.glb"
    gear_glbs = [
        ship_dir / "part_gear_main_l.glb",
        ship_dir / "part_gear_main_r.glb",
        ship_dir / "part_gear_nose.glb",
        ship_dir / "part_gear_nose_foot.glb",
        ship_dir / "part_gear_nose_brace.glb",
    ]
    if ship_glb.exists():
        _place_glb_grounded(ship_glb, (+4.8, 12.8, 0.0), yaw_deg=-124.0, is_ship=True, extra_glbs=gear_glbs)

    # Flanking micro_kit starport props cleanly placed to frame (NOT block) the 4 crew members!
    prop_placements = [
        (mk_dir / "mk_deck_strobe_bollard.glb", (-4.4, 2.2, 0.0), 0.0, 1.0),
        (mk_dir / "mk_deck_strobe_bollard.glb", (+4.2, 2.2, 0.0), 0.0, 1.0),
        (mk_dir / "mk_int_tactical_console.glb", (-4.8, 5.8, 0.0), -32.0, 1.0),
        (mk_dir / "mk_cryo_sphere_cluster.glb", (-8.2, 10.5, 0.0), 15.0, 0.85),
        (mk_dir / "mk_floodlight_bank.glb", (+9.0, 6.5, 0.0), -42.0, 1.0),
    ]
    for p_glb, p_loc, p_yaw, p_sc in prop_placements:
        if p_glb.exists():
            _place_glb_grounded(p_glb, p_loc, yaw_deg=p_yaw, scale=p_sc)

    # 4 Dressed 1.76 m Characters standing naturally on the tarmac (all boots 100% visible in frame!)
    crew = [
        ("arden_marine_armor", (-1.92, 0.65, 0.0), 18.0),
        ("concord_flightsuit_pilot", (-0.64, 0.28, 0.0), 8.0),
        ("dockworker_vest_rig", (+0.66, 0.36, 0.0), -10.0),
        ("frontier_spacer_jacket", (+1.92, 0.72, 0.0), -20.0),
    ]
    for arch, c_loc, c_yaw in crew:
        load_dressed_character(wardrobe_dir, manifest, arch, c_loc, yaw_deg=c_yaw)

    # Single crisp late-afternoon golden-hour directional sun + subtle cool sky fill
    sun_d = bpy.data.lights.new("StarportSun", "SUN")
    sun_d.energy = 3.8
    sun_d.color = (1.00, 0.82, 0.58)
    sun_d.angle = math.radians(1.2)
    sun_o = bpy.data.objects.new("StarportSun", sun_d)
    bpy.context.scene.collection.objects.link(sun_o)
    sun_o.location = Vector((-18.0, -14.0, 14.0))
    _aim_object(sun_o, (2.0, 6.0, 1.5))

    _add_area_light("ApronCrewFill", (+3.6, -4.0, 2.5), (0.0, 0.5, 1.15), 220.0, (0.72, 0.86, 1.00), 3.6, 2.2, hide_glossy=True)

    # Clean eye-level wide shot showing ALL 4 crew head-to-boot grounded on tarmac + towering Wyvern V4.5 + ATC Tower!
    _set_camera(scene, eye=(-0.35, -6.55, 1.38), target=(+0.45, 5.2, 1.58), lens=34.0, fstop=8.0)
    out_path = wardrobe_dir / "char_v1_4_in_world_starport_scale_check.jpg"
    scene.render.filepath = str(out_path)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[preview_wardrobe] Rendered {out_path.name} in {time.time() - t0:.1f}s")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render 4 Cycles OptiX Visual Proof Shots for Character Wardrobe Kit")
    parser.add_argument("--wardrobe-dir", default="SourceAssets/generated/characters/wardrobe_v1")
    parser.add_argument("--samples", type=int, default=112)
    parser.add_argument("--shots", default="1,2,3,4", help="Comma-separated shot numbers to render (1,2,3,4)")
    args = parser.parse_args(argv)

    wardrobe_dir = Path(args.wardrobe_dir)
    if not wardrobe_dir.is_absolute():
        wardrobe_dir = PROJECT / wardrobe_dir
    manifest_path = wardrobe_dir / "wardrobe_v1_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Missing manifest {manifest_path}; run scifi_character_wardrobe_kit.py first.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    wanted = {s.strip() for s in args.shots.split(",") if s.strip()}
    t_all = time.time()
    if "1" in wanted:
        render_shot_1_lineup(wardrobe_dir, manifest, args.samples)
    if "2" in wanted:
        render_shot_2_pilot_marine_closeup(wardrobe_dir, manifest, args.samples)
    if "3" in wanted:
        render_shot_3_civic_spacer_miner_closeup(wardrobe_dir, manifest, args.samples)
    if "4" in wanted:
        render_shot_4_starport_scale_check(wardrobe_dir, manifest, args.samples)
    print(f"[preview_wardrobe] Completed shots {sorted(wanted)} in {time.time() - t_all:.1f}s")


if __name__ == "__main__":
    main()
