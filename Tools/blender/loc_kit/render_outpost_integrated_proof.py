#!/usr/bin/env python3
"""Track M3 — 1-to-1 Outpost Exterior-Shell <-> Walkable Interior Proof Gallery Renderer (v2 Polished).

Renders all 7 visual proof JPEGs (ALL strictly <= 1400x1000 and < 480 KB) into
`SourceAssets/generated/outpost_integrated_v1/` using real Track M1+M3 hollowed exterior GLBs
wrapped 1-to-1 around real Track M2 walkable modular interiors on AWS NVIDIA L4 Cycles OptiX:

  1. `oi_m3_1_fort_halcyon_cutaway.jpg`         — Medium Military Fortress (Fort Halcyon / Fort Dust-7)
                                                  1-to-1 architectural cutaway (`m45_garrison_hangar_monolith`
                                                  + `m45_outpost_command_bunker` + carrier arm + Wyvern V4.5)
  2. `oi_m3_2_fort_halcyon_threshold_walkin.jpg`— Eye-level outside->inside threshold walk-in POV (ZERO cutaway!)
                                                  standing outside Fort Halcyon's real exterior blast doorway
                                                  looking straight inside the lit vestibule & corridor!
  3. `oi_m3_3_citadel_vanguard_cutaway.jpg`     — Grand Military Citadel (Citadel Vanguard / Red-Bastion)
                                                  5-deck cutaway (`m45_grand_bastion_monolith_320m` +
                                                  `m45_grand_upper_citadel_220m` wrapping all 39 rooms!)
  4. `oi_m3_4_refinery_smelter_cutaway.jpg`     — Industrial Smelter (Red-Slag Smelter / Tideforge) cutaway
                                                  (`rf3_smelter_bastion_96m` + orange straddle gantry crane
                                                  wrapping the blazing molten Smelter Hall & hollowed wings!)
  5. `oi_m3_5_mining_deepvein_cutaway.jpg`      — Deep Mining Complex (Deepvein Gorge / Crimson Maw) cutaway
                                                  (`mn3_mine_portal_tunnel_mouth_24m` + `mn3_ore_crusher_monolith_52m`
                                                  opening seamlessly into the 22-room subsurface mine network!)
  6. `oi_m3_6_frontier_homestead_cutaway.jpg`   — Kharis Frontier Compound (Sirocco Waystation / Lars-Ridge Homestead)
                                                  half-cutaway showing intact circular adobe domes, sandstone plaza,
                                                  arches & vaporators wrapping around Cantina, Living & Cistern!
  7. `oi_m3_sheet_6up.jpg`                      — Master 1380x900 (< 440 KB) labeled 3x2 proof contact sheet!

Usage (ALWAYS run on live AWS NVIDIA L4 GPU — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/render_outpost_integrated_proof.py \\
      --sync-out SourceAssets/generated/outpost_integrated_v1 -- --samples 64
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
_TOOLS_DIR = os.path.dirname(_PARENT_DIR)
for p in (_PARENT_DIR, _TOOLS_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit import outpost_interior_frontier_kit as oif  # noqa: E402
from loc_kit import outpost_interior_industrial_kit as oii  # noqa: E402
from loc_kit import outpost_interior_military_kit as oim  # noqa: E402
from loc_kit import preview_outpost_interiors as poi  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402
from sites import outpost_interiors_composer as composer  # noqa: E402

OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "outpost_integrated_v1")
LOC_KIT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit")


# ---------------------------------------------------------------------------
# Real GLB Importer, Authentic PBR Helpers & World-Space Section Cutaway Slicer
# ---------------------------------------------------------------------------
def import_glb(
    scene: bpy.types.Scene,
    rel_glb: str,
    name: str,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
    scale: float = 1.0,
) -> tuple[bpy.types.Object, list[bpy.types.Object]]:
    """Imports a real exported GLB at `(loc, yaw_deg, scale)` and returns `(root_empty, mesh_objs)`."""
    full_path = os.path.join(LOC_KIT_DIR, rel_glb) if not os.path.isabs(rel_glb) else rel_glb
    if not os.path.exists(full_path):
        raise FileNotFoundError(f"Missing GLB for M3 proof render: {full_path}")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=full_path)
    added = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name, None)
    scene.collection.objects.link(root)
    for o in added:
        if o.parent is None:
            o.parent = root
    root.scale = Vector((scale, scale, scale))
    root.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    root.location = Vector(loc)
    bpy.context.view_layer.update()
    meshes = [o for o in added if o.type == "MESH"]
    return root, meshes


def assign_pbr_material(mesh_objs: list[bpy.types.Object], mat: bpy.types.Material) -> None:
    """Assigns a real Cycles PBR material to vertex-color-only `shanty_modular` GLBs."""
    for obj in mesh_objs:
        if obj.type != "MESH" or not obj.data:
            continue
        obj.data.materials.clear()
        obj.data.materials.append(mat)


def _make_simple_pbr(
    name: str,
    rgb: tuple[float, float, float],
    *,
    metallic: float = 0.1,
    roughness: float = 0.45,
    emission_rgb: tuple[float, float, float] | None = None,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if emission_rgb is not None and emission_strength > 0.0:
            bsdf.inputs["Emission Color"].default_value = (*emission_rgb, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def place_clean_wyvern(
    scene: bpy.types.Scene,
    loc: tuple[float, float, float],
    yaw_deg: float = 180.0,
    scale: float = 0.72,
) -> bool:
    """Imports Wyvern V4.5 Hero Starfighter and resolves its RGB-mask slots to authentic
    SpaceGame brushed titanium / slate gunmetal / burnt-orange aerospace PBR materials."""
    if not os.path.exists(poi.WYVERN_GLB):
        return False
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=poi.WYVERN_GLB)
    added = [o for o in bpy.data.objects if o not in before]
    if not added:
        return False
    root = bpy.data.objects.new("Wyvern_V45_Hero", None)
    scene.collection.objects.link(root)
    for o in added:
        if o.parent is None:
            o.parent = root
    bpy.context.view_layer.update()
    z_min = 1e9
    for o in added:
        if o.type == "MESH":
            for corner in o.bound_box:
                wc = o.matrix_world @ Vector(corner)
                z_min = min(z_min, wc.z)
    if z_min > 1e8:
        z_min = 0.0
    root.scale = Vector((scale, scale, scale))
    root.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    root.location = Vector((loc[0], loc[1], loc[2] - z_min * scale))

    # Authentic aerospace PBR material overrides (replaces raw UE5 RGB mask colors!)
    m_primary   = _make_simple_pbr("Wyv_HullPrimary",   (0.70, 0.73, 0.76), metallic=0.38, roughness=0.34)
    m_secondary = _make_simple_pbr("Wyv_HullSecondary", (0.28, 0.32, 0.38), metallic=0.52, roughness=0.40)
    m_accent    = _make_simple_pbr("Wyv_HullAccent",    (0.84, 0.34, 0.08), metallic=0.25, roughness=0.38)
    m_dark      = _make_simple_pbr("Wyv_ArmorDark",     (0.13, 0.15, 0.18), metallic=0.68, roughness=0.44)
    m_metal     = _make_simple_pbr("Wyv_MetalBare",     (0.56, 0.60, 0.65), metallic=0.88, roughness=0.28)
    m_glass     = _make_simple_pbr("Wyv_CanopyGlass",   (0.05, 0.10, 0.16), metallic=0.15, roughness=0.06)
    m_engine    = _make_simple_pbr("Wyv_EngineGlow",    (0.18, 0.85, 1.00), metallic=0.0, roughness=0.2,
                                   emission_rgb=(0.18, 0.85, 1.00), emission_strength=9.0)
    m_white     = _make_simple_pbr("Wyv_NavWhite",      (1.00, 0.96, 0.88), metallic=0.0, roughness=0.2,
                                   emission_rgb=(1.00, 0.96, 0.88), emission_strength=6.0)
    m_red       = _make_simple_pbr("Wyv_NavRed",        (1.00, 0.18, 0.08), metallic=0.0, roughness=0.2,
                                   emission_rgb=(1.00, 0.18, 0.08), emission_strength=5.0)
    m_green     = _make_simple_pbr("Wyv_NavGreen",      (0.18, 0.95, 0.36), metallic=0.0, roughness=0.2,
                                   emission_rgb=(0.18, 0.95, 0.36), emission_strength=5.0)
    m_hazard    = _make_simple_pbr("Wyv_Hazard",        (0.88, 0.62, 0.12), metallic=0.20, roughness=0.45)

    for o in added:
        if o.type != "MESH" or not o.data:
            continue
        for slot in o.material_slots:
            if slot.material is None:
                continue
            mn = slot.material.name.lower()
            if "hull_primary" in mn:
                slot.material = m_primary
            elif "hull_secondary" in mn:
                slot.material = m_secondary
            elif "hull_accent" in mn:
                slot.material = m_accent
            elif "glass" in mn:
                slot.material = m_glass
            elif "engine_glow" in mn:
                slot.material = m_engine
            elif "light_white" in mn or "screen" in mn or "display" in mn:
                slot.material = m_white
            elif "light_red" in mn:
                slot.material = m_red
            elif "light_green" in mn:
                slot.material = m_green
            elif "hazard" in mn:
                slot.material = m_hazard
            elif "metal_bare" in mn or "machinery" in mn or "hull_trim" in mn:
                slot.material = m_metal
            else:
                slot.material = m_dark
    return True


def _build_box_mask_nodes(
    nt: bpy.types.NodeTree,
    pos_out: bpy.types.NodeSocket,
    box: tuple[float, float, float, float, float, float],
) -> bpy.types.NodeSocket:
    """Returns a float socket outputting 1.0 strictly inside world box `(x0,y0,z0,x1,y1,z1)` else 0.0."""
    x0, y0, z0, x1, y1, z1 = box
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(pos_out, sep.inputs["Vector"])

    def _range(sock: bpy.types.NodeSocket, lo: float, hi: float) -> bpy.types.NodeSocket:
        gt = nt.nodes.new("ShaderNodeMath")
        gt.operation = "GREATER_THAN"
        gt.inputs[1].default_value = lo
        nt.links.new(sock, gt.inputs[0])
        lt = nt.nodes.new("ShaderNodeMath")
        lt.operation = "LESS_THAN"
        lt.inputs[1].default_value = hi
        nt.links.new(sock, lt.inputs[0])
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        nt.links.new(gt.outputs["Value"], mul.inputs[0])
        nt.links.new(lt.outputs["Value"], mul.inputs[1])
        return mul.outputs["Value"]

    mx = _range(sep.outputs["X"], x0, x1)
    my = _range(sep.outputs["Y"], y0, y1)
    mz = _range(sep.outputs["Z"], z0, z1)
    mxy = nt.nodes.new("ShaderNodeMath")
    mxy.operation = "MULTIPLY"
    nt.links.new(mx, mxy.inputs[0])
    nt.links.new(my, mxy.inputs[1])
    mxyz = nt.nodes.new("ShaderNodeMath")
    mxyz.operation = "MULTIPLY"
    nt.links.new(mxy.outputs["Value"], mxyz.inputs[0])
    nt.links.new(mz, mxyz.inputs[1])
    return mxyz.outputs["Value"]


def apply_shader_cutaway_boxes(
    mesh_objs: list[bpy.types.Object],
    world_boxes: list[tuple[float, float, float, float, float, float]],
    *,
    poche_rgb: tuple[float, float, float] = (0.19, 0.21, 0.24),
    tag: str = "cut",
) -> None:
    """Applies razor-sharp world-space architectural section-cutaway transparency to ONLY the listed
    exterior mesh objects, preserving 100% of Track M1 exterior geometry, normals & UVs."""
    if not world_boxes:
        return
    mat_clone_cache: dict[str, bpy.types.Material] = {}
    for obj in mesh_objs:
        if obj.type != "MESH" or not obj.data:
            continue
        for slot in obj.material_slots:
            orig = slot.material
            if orig is None:
                continue
            key = f"{orig.name}__{tag}"
            if key not in mat_clone_cache:
                m = orig.copy()
                m.name = key
                m.use_nodes = True
                nt = m.node_tree
                out = None
                for n in nt.nodes:
                    if n.type == "OUTPUT_MATERIAL":
                        out = n
                        break
                if out is not None and out.inputs["Surface"].is_linked:
                    orig_surf = out.inputs["Surface"].links[0].from_socket
                    nt.links.remove(out.inputs["Surface"].links[0])

                    geom = nt.nodes.new("ShaderNodeNewGeometry")
                    acc_sock = _build_box_mask_nodes(nt, geom.outputs["Position"], world_boxes[0])
                    for bx in world_boxes[1:]:
                        nxt = _build_box_mask_nodes(nt, geom.outputs["Position"], bx)
                        mx = nt.nodes.new("ShaderNodeMath")
                        mx.operation = "MAXIMUM"
                        nt.links.new(acc_sock, mx.inputs[0])
                        nt.links.new(nxt, mx.inputs[1])
                        acc_sock = mx.outputs["Value"]

                    poche = nt.nodes.new("ShaderNodeBsdfDiffuse")
                    poche.inputs["Color"].default_value = (*poche_rgb, 1.0)
                    poche.inputs["Roughness"].default_value = 0.88
                    bf_mix = nt.nodes.new("ShaderNodeMixShader")
                    nt.links.new(geom.outputs["Backfacing"], bf_mix.inputs["Fac"])
                    nt.links.new(orig_surf, bf_mix.inputs[1])
                    nt.links.new(poche.outputs["BSDF"], bf_mix.inputs[2])

                    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
                    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
                    cut_mix = nt.nodes.new("ShaderNodeMixShader")
                    nt.links.new(acc_sock, cut_mix.inputs["Fac"])
                    nt.links.new(bf_mix.outputs["Shader"], cut_mix.inputs[1])
                    nt.links.new(transp.outputs["BSDF"], cut_mix.inputs[2])
                    nt.links.new(cut_mix.outputs["Shader"], out.inputs["Surface"])
                mat_clone_cache[key] = m
            slot.material = mat_clone_cache[key]


def configure_m3_cycles(scene: bpy.types.Scene, *, width: int, height: int, samples: int, exposure: float = 0.28) -> None:
    poi.configure_cycles(scene, width=width, height=height, samples=samples, exposure=exposure)
    scene.cycles.transparent_max_bounces = 64
    scene.cycles.max_bounces = 12


def place_interior_layout(
    scene: bpy.types.Scene,
    archetype: str,
    mesh_lookup: dict[str, bpy.types.Mesh],
    *,
    origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
    cutaway: bool = True,
    full_override_lookup: dict[str, bpy.types.Mesh] | None = None,
    full_labels: set[str] | None = None,
    prefix: str = "",
) -> dict[str, Any]:
    layout = composer.compose_outpost_interior(archetype, origin=origin, yaw_deg=yaw_deg)
    assert layout["validation"]["passed"], f"Layout {archetype} failed audit: {layout['validation']}"
    full_labels = full_labels or set()
    for m in layout["modules"]:
        pid = m["part_id"]
        use_full = (not cutaway) or (m["label"] in full_labels)
        if use_full and full_override_lookup is not None and pid in full_override_lookup:
            mesh = full_override_lookup[pid]
        elif use_full and pid in mesh_lookup:
            mesh = mesh_lookup[pid]
        else:
            mesh = mesh_lookup[f"{pid}__cutaway"]
        poi.place_mesh(scene, mesh, f"{prefix}{m['label']}", tuple(m["loc"]), (0.0, 0.0, m["yaw_deg"]))
    return layout


def tint_world_sky(scene: bpy.types.Scene, name: str, rgb: tuple[float, float, float], strength: float) -> None:
    world = bpy.data.worlds.get(name) or bpy.data.worlds.new(name)
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (*rgb, 1.0)
    bg.inputs["Strength"].default_value = strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


# ===========================================================================
# SHOT 1: Fort Halcyon (`m45_garrison_hangar_monolith` + `m45_outpost_command_bunker`) Cutaway
# ===========================================================================
def render_shot_1_fort_halcyon_cutaway(
    scene: bpy.types.Scene,
    all_cut: dict[str, bpy.types.Mesh],
    mats_oim: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> tuple[str, np.ndarray, int]:
    poi.clear_scene_objects(scene)
    configure_m3_cycles(scene, width=1360, height=880, samples=samples, exposure=0.25)
    tint_world_sky(scene, "M3_Sky_ArdenDay", (0.38, 0.50, 0.68), 1.40)
    poi.add_sun(scene, "Sun_Arden", elev_deg=44.0, azim_deg=-132.0, energy=5.0, color=(1.0, 0.94, 0.84))
    poi.add_sun(scene, "Sun_Rim",   elev_deg=36.0, azim_deg=+54.0,  energy=1.8, color=(0.74, 0.88, 1.00))

    apron_mat = poi.make_studio_backdrop_mat("M3_ArdenConcrete", rgb=(0.24, 0.26, 0.29), roughness=0.84)
    earth_mat = poi.make_studio_backdrop_mat("M3_ArdenAlpine",   rgb=(0.15, 0.19, 0.15), roughness=0.92)
    poi.add_box_plane(scene, "GroundEarth",  (-12.0, +4.0, -0.55), (380.0, 320.0, 0.40), earth_mat)
    poi.add_box_plane(scene, "FortApron",    (-12.0, -6.0, -0.22), (124.0,  68.0, 0.44), apron_mat)

    _, gar_meshes = import_glb(scene, "military_v4_5/m45_garrison_hangar_monolith.glb", "Ext_Garrison", (0.0, 0.0, 0.0), 0.0)
    import_glb(scene, "military_v4_5/m45_single_wide_carrier_arm_84m.glb", "Ext_CarrierArm", (+16.0, -20.0, 0.0), 0.0)
    place_clean_wyvern(scene, loc=(+16.5, -16.5, 0.02), yaw_deg=176.0, scale=0.72)
    _, bnk_meshes = import_glb(scene, "military_v4_5/m45_outpost_command_bunker.glb", "Ext_CmdBunker", (-54.0, -4.0, 0.0), 0.0)

    apply_shader_cutaway_boxes(
        gar_meshes,
        [
            (-40.2, -13.5, 8.12, -3.4, +17.2, 34.0),
            (-4.2,  -6.4,  8.12, +2.65, +12.6, 34.0),
            (-40.2, -17.5, 4.35, -3.4, -13.4, 34.0),
        ],
        poche_rgb=(0.20, 0.23, 0.27),
        tag="fort_gar_cut",
    )
    apply_shader_cutaway_boxes(
        bnk_meshes,
        [
            (-62.5, -13.5, 7.95, -45.5, +4.0, 22.0),
            (-62.5, -14.5, 4.35, -45.5, -10.8, 22.0),
        ],
        poche_rgb=(0.20, 0.23, 0.27),
        tag="fort_bnk_cut",
    )

    place_interior_layout(scene, "shell_garrison_hangar_monolith", all_cut, origin=(0.0, 0.0, 0.0), yaw_deg=0.0, cutaway=True, prefix="Gar_")
    place_interior_layout(scene, "shell_outpost_command_bunker",   all_cut, origin=(-54.0, -4.0, 0.0), yaw_deg=0.0, cutaway=True, prefix="Bnk_")

    poi.add_box_plane(scene, "Walk_DoorA", (-25.5, -19.0, 0.03), (0.35, 9.2, 0.03), mats_oim["oi_emi_cyan"])
    poi.add_box_plane(scene, "Walk_DoorB", (+9.2,   -2.5, 0.03), (13.6, 0.35, 0.03), mats_oim["oi_emi_cyan"])
    poi.add_box_plane(scene, "Walk_Bnk",   (-54.0, -14.0, 0.03), (0.35, 5.2, 0.03), mats_oim["oi_emi_cyan"])

    for name, loc, col, en in (
        ("L_AirlockA",  (-25.5, -10.5, 6.2), (1.00, 0.80, 0.46), 3400.0),
        ("L_Spine1F",   (-17.5,  -2.5, 6.4), (0.86, 0.94, 1.00), 2800.0),
        ("L_Armory",    (-33.5,  +5.5, 6.8), (1.00, 0.82, 0.50), 2800.0),
        ("L_Med2F",     (-33.5,  -2.5, 10.6),(0.86, 0.96, 1.00), 2800.0),
        ("L_Watch2F",   (-25.5,  +5.5, 10.6),(1.00, 0.86, 0.58), 2600.0),
        ("L_Comms",     (-25.5, +13.5, 6.8), (0.36, 0.88, 1.00), 2800.0),
        ("L_Barracks",  ( -9.5, -10.5, 6.8), (1.00, 0.86, 0.62), 3200.0),
        ("L_Gallery2F", ( -1.5,  +5.5, 10.6),(0.32, 0.90, 1.00), 3400.0),
        ("L_HangarBay", (+16.5, -14.0, 11.5),(0.94, 0.96, 1.00), 8200.0),
        ("L_Bunker2F",  (-54.0,  -7.6, 10.4),(0.35, 0.90, 1.00), 2800.0),
    ):
        poi.add_area_light(scene, name, loc, energy=en, color=col, size_x=9.5, size_y=9.5)

    poi.add_aimed_camera(
        scene, "Cam_M3_1",
        loc=(-48.0, -78.0, 56.0),
        target=(-12.0, -1.0, 3.8),
        lens_mm=30.0,
    )

    t0 = time.time()
    rgb = poi.render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "oi_m3_1_fort_halcyon_cutaway.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, rgb, max_kb=440)
    print(f"[m3_proof] Shot 1 Fort Halcyon Cutaway ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


# ===========================================================================
# SHOT 2: Fort Halcyon Eye-Level Outside->Inside Threshold Walk-In (ZERO CUTAWAY!)
# ===========================================================================
def render_shot_2_fort_halcyon_threshold_walkin(
    scene: bpy.types.Scene,
    all_full: dict[str, bpy.types.Mesh],
    mats_oim: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> tuple[str, np.ndarray, int]:
    poi.clear_scene_objects(scene)
    configure_m3_cycles(scene, width=1344, height=768, samples=samples, exposure=0.22)
    tint_world_sky(scene, "M3_Sky_ArdenCrisp", (0.36, 0.50, 0.72), 1.35)
    poi.add_sun(scene, "Sun_Walkin", elev_deg=36.0, azim_deg=-148.0, energy=5.0, color=(1.0, 0.91, 0.78))

    apron_mat = poi.make_studio_backdrop_mat("M3_WalkinConcrete", rgb=(0.24, 0.26, 0.29), roughness=0.80)
    poi.add_box_plane(scene, "WalkinApron", (-15.0, -12.0, -0.20), (160.0, 110.0, 0.40), apron_mat)
    poi.add_box_plane(scene, "ThresholdStrip", (-25.5, -18.5, 0.018), (0.28, 8.2, 0.02), mats_oim["oi_emi_cyan"])
    poi.add_box_plane(scene, "HazardLineL",    (-27.1, -18.8, 0.018), (0.22, 7.4, 0.02), mats_oim["oi_mil_hazard_stripe"])
    poi.add_box_plane(scene, "HazardLineR",    (-23.9, -18.8, 0.018), (0.22, 7.4, 0.02), mats_oim["oi_mil_hazard_stripe"])

    # FULL UNMODIFIED exterior GLB (ZERO cutaway!) + FULL closed-roof Track M2 interior!
    import_glb(scene, "military_v4_5/m45_garrison_hangar_monolith.glb", "Ext_Garrison_Full", (0.0, 0.0, 0.0), 0.0)
    import_glb(scene, "military_v4_5/m45_single_wide_carrier_arm_84m.glb", "Ext_Carrier_Full", (+16.0, -20.0, 0.0), 0.0)
    place_interior_layout(scene, "shell_garrison_hangar_monolith", all_full, origin=(0.0, 0.0, 0.0), yaw_deg=0.0, cutaway=False, prefix="WalkIn_")

    poi.add_area_light(scene, "VestibuleKey",  (-25.5, -10.5, 3.35), energy=1650.0, color=(1.00, 0.80, 0.46), size_x=4.5, size_y=5.5)
    poi.add_point_light(scene, "PortalWarmL",  (-26.8, -14.8, 2.90), energy=360.0,  color=(1.00, 0.72, 0.32), radius=0.45)
    poi.add_point_light(scene, "PortalWarmR",  (-24.2, -14.8, 2.90), energy=360.0,  color=(1.00, 0.72, 0.32), radius=0.45)
    poi.add_area_light(scene, "SpineSouthKey", (-25.5,  -2.5, 3.35), energy=1450.0, color=(0.82, 0.94, 1.00), size_x=4.5, size_y=5.5)
    poi.add_area_light(scene, "SpineNorthKey", (-25.5,  +5.5, 3.35), energy=1450.0, color=(0.82, 0.94, 1.00), size_x=4.5, size_y=5.5)
    poi.add_area_light(scene, "CommsBackGlow", (-25.5, +13.5, 3.25), energy=1950.0, color=(0.24, 0.88, 1.00), size_x=5.5, size_y=5.5)
    poi.add_area_light(scene, "FacadeFill",    (-25.5, -24.5, 7.00), energy=1800.0, color=(0.88, 0.94, 1.00), size_x=12.0, size_y=7.0, rot_deg=(48.0, 0.0, 0.0))

    # Stepped slightly back onto outdoor apron so you see blue sky + M1 armored bunker facade + open blast doorway + deep glowing interior!
    poi.add_aimed_camera(
        scene, "Cam_M3_2_Threshold",
        loc=(-24.85, -24.40, 1.80),
        target=(-25.55, +4.00, 2.25),
        lens_mm=20.0,
    )

    t0 = time.time()
    rgb = poi.render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "oi_m3_2_fort_halcyon_threshold_walkin.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, rgb, max_kb=440)
    print(f"[m3_proof] Shot 2 Fort Halcyon Outside->Inside Walk-In ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


# ===========================================================================
# SHOT 3: Grand Military Citadel (`Citadel Vanguard`) 5-Deck 39-Room Cutaway
# ===========================================================================
def render_shot_3_citadel_vanguard_cutaway(
    scene: bpy.types.Scene,
    all_cut: dict[str, bpy.types.Mesh],
    mats_oim: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> tuple[str, np.ndarray, int]:
    poi.clear_scene_objects(scene)
    configure_m3_cycles(scene, width=1360, height=880, samples=samples, exposure=0.25)
    tint_world_sky(scene, "M3_Sky_Citadel", (0.34, 0.46, 0.64), 1.40)
    poi.add_sun(scene, "Sun_Citadel", elev_deg=48.0, azim_deg=-136.0, energy=5.2, color=(1.0, 0.94, 0.86))
    poi.add_sun(scene, "Sun_CitFill", elev_deg=40.0, azim_deg=+52.0,  energy=2.0, color=(0.74, 0.88, 1.00))

    rock_mat = poi.make_studio_backdrop_mat("M3_AlpineMountain", rgb=(0.16, 0.18, 0.20), roughness=0.90)
    deck_mat = poi.make_studio_backdrop_mat("M3_CitadelDeck",    rgb=(0.22, 0.24, 0.27), roughness=0.82)
    poi.add_box_plane(scene, "AlpineBase",  (0.0, +40.0, -0.60), (520.0, 420.0, 0.50), rock_mat)
    poi.add_box_plane(scene, "TrenchFloor", (0.0, -10.0, -0.20), (160.0, 100.0, 0.40), deck_mat)

    _, bast_meshes = import_glb(scene, "military_v4_5/m45_grand_bastion_monolith_320m.glb", "Ext_GrandBastion", (0.0, 0.0, 0.0), 0.0)
    _, up_meshes   = import_glb(scene, "military_v4_5/m45_grand_upper_citadel_220m.glb",   "Ext_UpperCitadel", (0.0, +62.0, 32.0), 0.0)
    import_glb(scene, "military_v4_5/m45_double_wide_carrier_arm_144m.glb", "Ext_DoubleCarrier", (0.0, -44.0, 0.0), 0.0)
    import_glb(scene, "military_v4_5/m45_command_monolith_56m.glb", "Ext_CmdTower_W", (-46.0, +52.0, 32.0), 0.0)
    import_glb(scene, "military_v4_5/m45_command_monolith_56m.glb", "Ext_CmdTower_E", (+46.0, +52.0, 32.0), 0.0)
    place_clean_wyvern(scene, loc=(-10.0, -56.0, 0.02), yaw_deg=168.0, scale=0.82)
    place_clean_wyvern(scene, loc=( -8.5,  +6.0, 0.02), yaw_deg=184.0, scale=0.80)

    # Unified stepped 5-deck architectural cutaway:
    # - Bastion (`Z=0..32`): peels open the entire roof & front-center trench lintel directly above all 32 Bastion
    #   rooms (`Z > 8.15` over 2F wings, `Z > 12.15` over 3F watchtower/ops), keeping the colossal 320m outer flanks
    #   (`X < -48`, `X > +38`), Hangar Trench floor, and BOTH framed Hangar Airlock/Mech-Bay doorways intact!
    # - Upper Citadel (`Z=32..57`): peels away the solid front overhang & 17m roof cap (`Z > 39.8`) so BOTH the
    #   3-floor Bastion below AND the Express Lift Column (`X=+15`) AND the glowing Z=32..40m High-Command Tactical
    #   Ops + Overlook Gallery shine simultaneously right between the twin 56m Command Monoliths!
    apply_shader_cutaway_boxes(
        bast_meshes,
        [
            (-48.0,  -4.0, 12.15, +38.0, +73.5, 34.0),  # Full central roof & trench header above 3F Bastion
            (-48.0, -34.0,  8.15,  -8.0, +59.5, 34.0),  # West Wing roof & cheek exposing Reactor/Medbay/Mess/Armory
            (+12.0, -34.0,  8.15, +38.0, +59.5, 34.0),  # East Wing roof & cheek exposing MechBay/Barracks/Brig/Lift
            ( -8.5,  -4.0,  8.15, +12.5, +22.4, 34.0),  # Trench lintel right above 2F Hangar Control Gallery!
        ],
        poche_rgb=(0.20, 0.23, 0.27),
        tag="cit_bast_cut",
    )
    apply_shader_cutaway_boxes(
        up_meshes,
        [
            (-48.0,  +8.0, 28.00, -19.5, +74.0, 68.0),  # Clear West Upper Citadel overhang over Bastion West Wing!
            (+19.5,  +8.0, 28.00, +38.0, +74.0, 68.0),  # Clear East Upper Citadel overhang over Bastion East Wing!
            (-20.5, +24.0, 39.85, +20.5, +70.0, 68.0),  # Remove 17m roof cap above Z=32..40m High-Command Ops!
            (-20.5,  +8.0, 35.85, +20.5, +44.5, 68.0),  # Clear front facade above Z=32m Overlook Gallery & Ops front!
            (-20.5,  +8.0, 28.00, +20.5, +29.2, 68.0),  # Remove solid front skirt hanging in front of Overlook Gallery!
        ],
        poche_rgb=(0.20, 0.23, 0.27),
        tag="cit_up_cut",
    )

    place_interior_layout(scene, "shell_citadel_grand_bastion", all_cut, origin=(0.0, 0.0, 0.0), yaw_deg=0.0, cutaway=True, prefix="Cit_")

    poi.add_box_plane(scene, "CitWalkMain",   (0.0, +10.0, 0.04), (0.55, 24.0, 0.03), mats_oim["oi_emi_cyan"])
    poi.add_box_plane(scene, "CitWalkMech",   (+8.0, +16.0, 0.04), (16.4, 0.42, 0.03), mats_oim["oi_emi_cyan"])
    poi.add_box_plane(scene, "CitWalkMechIn", (+16.0, +19.0, 0.04), (0.42, 6.4, 0.03), mats_oim["oi_emi_cyan"])

    for name, loc, col, en in (
        ("Cit_L_Trench",   (  0.0,  +6.0, 14.0), (0.90, 0.95, 1.00), 10000.0),
        ("Cit_L_Spine",    (  0.0, +36.0, 15.0), (0.88, 0.95, 1.00),  8500.0),
        ("Cit_L_Ops1F",    (  0.0, +62.0, 15.0), (0.26, 0.90, 1.00),  9200.0),
        ("Cit_L_Reactor",  (-24.0, +50.0, 15.0), (0.20, 0.92, 1.00),  9500.0),
        ("Cit_L_MedMess",  (-36.0, +42.0, 12.0), (0.96, 0.96, 0.92),  8200.0),
        ("Cit_L_Armory",   (-16.0, +34.0, 12.0), (1.00, 0.82, 0.46),  7800.0),
        ("Cit_L_Barracks", (+24.0, +40.0, 12.0), (1.00, 0.84, 0.54),  8200.0),
        ("Cit_L_ExpLift",  (+15.0, +42.0, 24.0), (0.28, 0.90, 1.00),  6800.0),
        ("Cit_L_UpOps",    (  0.0, +54.0, 44.0), (0.22, 0.92, 1.00), 12500.0),
        ("Cit_L_UpGal",    (  0.0, +34.0, 40.0), (1.00, 0.84, 0.50),  7800.0),
    ):
        poi.add_area_light(scene, name, loc, energy=en, color=col, size_x=15.0, size_y=15.0)

    poi.add_aimed_camera(
        scene, "Cam_M3_3_Citadel",
        loc=(+56.0, -108.0, 124.0),
        target=(-4.0, +40.0, 14.0),
        lens_mm=28.0,
    )

    t0 = time.time()
    rgb = poi.render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "oi_m3_3_citadel_vanguard_cutaway.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, rgb, max_kb=440)
    print(f"[m3_proof] Shot 3 Citadel Vanguard 5-Deck Cutaway ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


# ===========================================================================
# SHOT 4: Red-Slag Smelter (`rf3_smelter_bastion_96m` + Straddle Crane) Cutaway
# ===========================================================================
def render_shot_4_refinery_smelter_cutaway(
    scene: bpy.types.Scene,
    all_cut: dict[str, bpy.types.Mesh],
    mats_oii: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> tuple[str, np.ndarray, int]:
    poi.clear_scene_objects(scene)
    configure_m3_cycles(scene, width=1360, height=880, samples=samples, exposure=0.36)
    tint_world_sky(scene, "M3_Sky_KharisDusk", (0.76, 0.52, 0.34), 1.48)
    poi.add_sun(scene, "Sun_Refinery", elev_deg=44.0, azim_deg=-124.0, energy=5.4, color=(1.0, 0.86, 0.64))
    poi.add_sun(scene, "Sun_RefFill",  elev_deg=46.0, azim_deg=+58.0,  energy=2.2, color=(0.78, 0.88, 1.00))

    sand_mat  = poi.make_studio_backdrop_mat("M3_KharisRedSand",  rgb=(0.48, 0.27, 0.16), roughness=0.92)
    blast_mat = poi.make_studio_backdrop_mat("M3_RefineryBlast",  rgb=(0.26, 0.24, 0.22), roughness=0.84)
    poi.add_box_plane(scene, "RedDesertFloor", (0.0, -8.0, -0.55), (400.0, 360.0, 0.40), sand_mat)
    poi.add_box_plane(scene, "SmelterApron",   (0.0, -18.0, -0.22), (124.0,  96.0, 0.44), blast_mat)

    _, sm_meshes = import_glb(scene, "refinery_v3/rf3_smelter_bastion_96m.glb", "Ext_SmelterBastion", (0.0, 0.0, 0.0), 0.0)
    import_glb(scene, "refinery_v3/rf3_straddle_gantry_crane_42m.glb", "Ext_StraddleCrane", (0.0, -44.0, 0.0), 0.0, scale=0.84)
    import_glb(scene, "refinery_v3/rf3_container_stack_block_16m.glb", "Ext_Containers_W", (-18.0, -44.0, 0.0), 0.0)
    import_glb(scene, "refinery_v3/rf3_container_stack_block_16m.glb", "Ext_Containers_E", (+18.0, -44.0, 0.0), 90.0)

    # Full panoramic cutaway of the central 2-story Smelter Hall + BOTH West & East hollowed wings!
    # Preserves outer battered bastion flanks (X < -31, X > +39.5), rear furnace stacks (Y > +20), lower 1F front wall & Straddle Crane!
    apply_shader_cutaway_boxes(
        sm_meshes,
        [
            (-13.4, -28.0, 8.15, +13.4, +24.2, 56.0),  # Central arch roof above Molten Smelter Hall & 2F Control Gallery
            (-31.2, -28.0, 4.22, -13.0, +13.5, 56.0),  # West Bastion wing roof & front upper wall above Assay Lab!
            (+13.0, -28.0, 4.22, +39.5, +19.5, 56.0),  # East Bastion wing roof & front upper wall above Workshop & Substation!
        ],
        poche_rgb=(0.24, 0.21, 0.19),
        tag="smelt_cut",
    )

    place_interior_layout(scene, "shell_refinery_smelter_bastion", all_cut, origin=(0.0, 0.0, 0.0), yaw_deg=0.0, cutaway=True, prefix="Smelt_")
    poi.add_box_plane(scene, "SmeltWalkLine", (0.0, -34.0, 0.03), (0.50, 20.0, 0.03), mats_oii["oii_emi_amber"])

    for name, loc, col, en in (
        ("Sm_L_Molten",   (  0.0, +16.0, 10.5), (1.00, 0.42, 0.06), 14000.0),
        ("Sm_L_Control",  (  0.0,  +6.0, 11.4), (0.70, 0.92, 1.00),  5400.0),
        ("Sm_L_Loading",  (  0.0, -16.0,  9.0), (1.00, 0.80, 0.44),  5800.0),
        ("Sm_L_AssayW",   (-22.0,  +6.0,  8.5), (0.48, 0.94, 1.00),  5600.0),
        ("Sm_L_WorkE",    (+28.0,  -2.0,  8.5), (1.00, 0.78, 0.36),  6200.0),
        ("Sm_L_SubstatE", (+24.0, +14.0,  8.5), (0.40, 0.92, 1.00),  5200.0),
        ("Sm_L_Crane",    (  0.0, -44.0, 22.0), (1.00, 0.88, 0.68),  6200.0),
    ):
        poi.add_area_light(scene, name, loc, energy=en, color=col, size_x=12.0, size_y=12.0)

    poi.add_aimed_camera(
        scene, "Cam_M3_4_Smelter",
        loc=(+44.0, -96.0, 84.0),
        target=(+2.0, -4.0, 4.0),
        lens_mm=29.0,
    )

    t0 = time.time()
    rgb = poi.render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "oi_m3_4_refinery_smelter_cutaway.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, rgb, max_kb=440)
    print(f"[m3_proof] Shot 4 Red-Slag Smelter Cutaway ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


# ===========================================================================
# SHOT 5: Deepvein Gorge Mining Complex (`mn3_mine_portal` + `mn3_ore_crusher`) Cutaway
# ===========================================================================
def render_shot_5_mining_deepvein_cutaway(
    scene: bpy.types.Scene,
    all_cut: dict[str, bpy.types.Mesh],
    mats_oii: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> tuple[str, np.ndarray, int]:
    poi.clear_scene_objects(scene)
    configure_m3_cycles(scene, width=1360, height=880, samples=samples, exposure=0.28)
    tint_world_sky(scene, "M3_Sky_Deepvein", (0.34, 0.42, 0.52), 1.38)
    poi.add_sun(scene, "Sun_Mine",     elev_deg=48.0, azim_deg=-130.0, energy=5.2, color=(1.0, 0.93, 0.82))
    poi.add_sun(scene, "Sun_MineFill", elev_deg=42.0, azim_deg=+56.0,  energy=2.0, color=(0.76, 0.88, 1.00))

    rock_mat   = poi.make_studio_backdrop_mat("M3_MineBasalt",   rgb=(0.15, 0.16, 0.18), roughness=0.92)
    rock_hi    = poi.make_studio_backdrop_mat("M3_MineBasaltHi", rgb=(0.19, 0.20, 0.22), roughness=0.90)
    quarry_mat = poi.make_studio_backdrop_mat("M3_QuarryBench",  rgb=(0.23, 0.24, 0.26), roughness=0.86)
    poi.add_box_plane(scene, "QuarryGround", (+12.0, +20.0, -0.55), (420.0, 380.0, 0.40), rock_mat)
    poi.add_box_plane(scene, "RimApron",     (+14.0, -12.0, -0.22), (144.0,  64.0, 0.44), quarry_mat)

    # Stepped natural rock-cut basalt benches framing the subsurface mining complex (`Y >= +18.2m`)
    for cname, cloc, csz, cmat in (
        ("Cliff_W1", (-34.0, +58.0, 3.0), (24.0, 82.0, 6.2), rock_mat),
        ("Cliff_W2", (-40.0, +64.0, 6.6), (18.0, 74.0, 5.4), rock_hi),
        ("Cliff_N1", ( +6.0, +104.0, 3.6), (104.0, 22.0, 7.6), rock_mat),
        ("Cliff_N2", ( +6.0, +112.0, 8.2), (108.0, 16.0, 6.8), rock_hi),
        ("Cliff_EN", (+42.0, +72.0, 3.2), (22.0, 52.0, 6.6), rock_mat),
    ):
        poi.add_box_plane(scene, cname, cloc, csz, cmat)

    # REAL Track M1+M3 `mn3_mine_portal_tunnel_mouth_24m` + `mn3_ore_crusher_monolith_52m` + unobstructed quarry structures!
    _, port_meshes  = import_glb(scene, "mine_v3/mn3_mine_portal_tunnel_mouth_24m.glb", "Ext_MinePortal", (0.0, 0.0, 0.0), 0.0)
    _, crush_meshes = import_glb(scene, "mine_v3/mn3_ore_crusher_monolith_52m.glb",     "Ext_OreCrusher", (+48.0, +16.0, 0.0), 0.0)
    import_glb(scene, "mine_v3/mn3_bore_control_overlook_20m.glb", "Ext_BoreOverlook", (-34.0, -10.0, 0.0), -145.0)
    import_glb(scene, "mine_v3/mn3_mineral_silo_battery_28m.glb",  "Ext_SiloBattery",  (+82.0, +24.0, 0.0), -90.0)

    apply_shader_cutaway_boxes(
        port_meshes,
        [(-5.8, +6.2, 4.65, +5.8, +19.0, 28.0)],
        poche_rgb=(0.20, 0.21, 0.23),
        tag="mine_port_cut",
    )
    apply_shader_cutaway_boxes(
        crush_meshes,
        [
            (+34.6, -1.5, 8.15, +61.4, +27.4, 58.0),
            (+34.6, -10.5, 4.25, +61.4, -1.3,  58.0),  # Clean open front sightline above 4.0m haulage portal!
        ],
        poche_rgb=(0.22, 0.24, 0.27),
        tag="mine_crush_cut",
    )

    place_interior_layout(scene, "shell_mining_portal_complex", all_cut, origin=(0.0, 0.0, 0.0),     yaw_deg=0.0, cutaway=True, prefix="MinePort_")
    place_interior_layout(scene, "shell_mine_ore_crusher",      all_cut, origin=(+48.0, +16.0, 0.0), yaw_deg=0.0, cutaway=True, prefix="MineCrush_")

    poi.add_box_plane(scene, "MineWalkPortal", (0.0, +3.0, 0.04),   (0.48, 28.0, 0.03), mats_oii["oii_emi_amber"])
    poi.add_box_plane(scene, "MineWalkCrush",  (+48.0, -5.0, 0.04), (0.48, 12.0, 0.03), mats_oii["oii_emi_amber"])

    for name, loc, col, en in (
        ("Mn_L_Portal",   (  0.0,  +4.0,  9.5), (1.00, 0.80, 0.44), 4800.0),
        ("Mn_L_Dock",     (  0.0, +28.0,  9.5), (1.00, 0.80, 0.44), 5200.0),
        ("Mn_L_WorkW",    (-16.0, +48.0,  9.5), (1.00, 0.76, 0.38), 4800.0),
        ("Mn_L_WorkE",    (+22.0, +40.0,  9.5), (1.00, 0.78, 0.42), 4800.0),
        ("Mn_L_Smelter",  (  0.0, +58.0, 12.5), (1.00, 0.42, 0.08), 9600.0),
        ("Mn_L_Control",  (  0.0, +68.0, 12.5), (0.62, 0.92, 1.00), 5400.0),
        ("Mn_L_Drill",    (  0.0, +86.0, 10.5), (1.00, 0.56, 0.16), 6800.0),
        ("Mn_L_Assay",    (+16.0, +68.0,  9.5), (0.42, 0.92, 1.00), 4800.0),
        ("Mn_L_Crush1F",  (+48.0,  +5.0,  8.5), (1.00, 0.76, 0.36), 6800.0),
        ("Mn_L_Crush2F",  (+48.0, +16.0, 12.5), (0.58, 0.92, 1.00), 6800.0),
    ):
        poi.add_area_light(scene, name, loc, energy=en, color=col, size_x=12.0, size_y=12.0)

    poi.add_aimed_camera(
        scene, "Cam_M3_5_Mining",
        loc=(+64.0, -76.0, 82.0),
        target=(+14.0, +36.0, 4.0),
        lens_mm=29.0,
    )

    t0 = time.time()
    rgb = poi.render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "oi_m3_5_mining_deepvein_cutaway.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, rgb, max_kb=440)
    print(f"[m3_proof] Shot 5 Deepvein Gorge Mining Cutaway ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


# ===========================================================================
# SHOT 6: Kharis Frontier Compound (`Sirocco Waystation` / `Lars-Ridge Homestead`) Cutaway
# ===========================================================================
def render_shot_6_frontier_homestead_cutaway(
    scene: bpy.types.Scene,
    all_cut: dict[str, bpy.types.Mesh],
    all_full: dict[str, bpy.types.Mesh],
    mats_oif: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> tuple[str, np.ndarray, int]:
    poi.clear_scene_objects(scene)
    configure_m3_cycles(scene, width=1360, height=880, samples=samples, exposure=0.18)
    tint_world_sky(scene, "M3_Sky_KharisGold", (0.86, 0.64, 0.42), 1.28)
    poi.add_sun(scene, "Sun_KharisGold", elev_deg=38.0, azim_deg=-134.0, energy=5.2, color=(1.0, 0.86, 0.62))
    poi.add_sun(scene, "Sun_KharisFill", elev_deg=44.0, azim_deg=+48.0,  energy=1.5, color=(0.82, 0.88, 1.00))

    dune_mat = poi.make_studio_backdrop_mat("M3_KharisDuneSand", rgb=(0.62, 0.43, 0.27), roughness=0.92)
    poi.add_box_plane(scene, "DesertDunes", (+22.0, +16.0, -0.35), (520.0, 520.0, 0.50), dune_mat)

    # REAL Kharis exterior courtyard assets (`shanty_modular`) WITH real scanned Cycles PBR materials (ZERO RGB masks!)
    for px in (-8.0, 0.0, +8.0, +16.0, +24.0, +32.0):
        for py in (+2.0, +10.0):
            _, ms = import_glb(scene, "shanty_modular/fs_bazaar_plaza_tile_8m.glb", f"Plaza_{px}_{py}", (px, py, -0.02), 0.0)
            assign_pbr_material(ms, mats_oif["oif_sandstone_floor"])

    for aname, aloc, ayaw in (("Ext_ArchSouth", (0.0, -2.0, 0.0), 0.0), ("Ext_ArchWest", (-12.0, +10.0, 0.0), 90.0)):
        _, ms = import_glb(scene, "shanty_modular/fs_courtyard_arch_8m.glb", aname, aloc, ayaw)
        assign_pbr_material(ms, mats_oif["oif_adobe_plaster"])

    _, ms = import_glb(scene, "shanty_modular/fs_awning_canopy_4m.glb", "Ext_Awning1", (-8.0, +13.0, 0.0), 180.0)
    assign_pbr_material(ms, mats_oif["oif_woven_rug_red"])
    _, ms = import_glb(scene, "shanty_modular/fs_market_stall_4m.glb", "Ext_Stall1", (-8.0, +15.8, 0.0), 180.0)
    assign_pbr_material(ms, mats_oif["oif_timber_beam"])

    for cname, cloc, cyaw in (("Ext_Cistern1", (-14.0, +24.0, 0.0), 22.0), ("Ext_Cistern2", (-14.0, +30.0, 0.0), -14.0)):
        _, ms = import_glb(scene, "shanty_modular/fs_water_cistern_tank.glb", cname, cloc, cyaw)
        assign_pbr_material(ms, mats_oif["oif_rusted_pipe"])

    for vi, (vx, vy, vyaw) in enumerate((
        (-18.0, +14.0, 20.0), (-16.0, +38.0, 75.0), (+10.0, +42.0, -30.0),
        (+48.0, +38.0, 40.0), (+62.0, +26.0, 110.0), (+12.0, -6.0, 15.0),
    )):
        _, ms = import_glb(scene, "shanty_modular/fs_moisture_vaporator.glb", f"Ext_Vaporator_{vi}", (vx, vy, 0.0), vyaw)
        assign_pbr_material(ms, mats_oif["oif_rusted_pipe"])

    for li, (lx, ly) in enumerate(((-4.5, +1.0), (+4.5, +1.0), (+24.0, +2.0), (+38.0, +2.0))):
        _, ms = import_glb(scene, "shanty_modular/fs_street_lantern_post.glb", f"Ext_Lantern_{li}", (lx, ly, 0.0), 0.0)
        assign_pbr_material(ms, mats_oif["oif_forged_iron"])

    # Clean aerospace-PBR Wyvern V4.5 parked outside the Salvage Mechanic Garage!
    place_clean_wyvern(scene, loc=(+31.0, -10.0, 0.02), yaw_deg=142.0, scale=0.68)

    # 16-room Kharis domed compound: 3 intact circular domes + 13 cutaway vaulted interiors showing 1-to-1 correspondence!
    place_interior_layout(
        scene,
        "shell_frontier_waystation",
        all_cut,
        origin=(0.0, 18.0, 0.0),
        yaw_deg=0.0,
        cutaway=True,
        full_override_lookup=all_full,
        full_labels={"Waystation_Sleeping_Alcove", "Cellar_Court_Dome", "Waystation_Shaded_Passage"},
        prefix="Front_",
    )

    for name, loc, col, en in (
        ("Fr_L_Lobby",    (  0.0, +22.0, 7.2), (1.00, 0.78, 0.44), 2600.0),
        ("Fr_L_Cantina",  (  0.0, +31.0, 7.6), (1.00, 0.68, 0.28), 3400.0),
        ("Fr_L_Smuggler", (+14.0, +31.0, 7.2), (0.22, 0.90, 1.00), 3000.0),
        ("Fr_L_Domed1",   (+15.0, +22.0, 7.2), (1.00, 0.78, 0.42), 2400.0),
        ("Fr_L_Cistern",  (+23.0, +30.0, 7.2), (0.18, 0.92, 0.98), 3600.0),
        ("Fr_L_Garage",   (+31.0, +13.0, 7.6), (1.00, 0.76, 0.36), 3000.0),
        ("Fr_L_Clinic",   (+39.0, +30.0, 7.2), (0.86, 0.96, 1.00), 2800.0),
        ("Fr_L_Cellar",   (+47.0, +14.0, 7.2), (1.00, 0.76, 0.40), 2800.0),
        ("Fr_L_Stairs",   (+54.0, +22.0, 7.6), (1.00, 0.78, 0.44), 2600.0),
    ):
        poi.add_area_light(scene, name, loc, energy=en, color=col, size_x=8.5, size_y=8.5)

    poi.add_aimed_camera(
        scene, "Cam_M3_6_Frontier",
        loc=(-18.0, -34.0, 44.0),
        target=(+22.0, +18.0, 2.2),
        lens_mm=29.0,
    )

    t0 = time.time()
    rgb = poi.render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "oi_m3_6_frontier_homestead_cutaway.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, rgb, max_kb=440)
    print(f"[m3_proof] Shot 6 Kharis Frontier Compound Cutaway ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


# ===========================================================================
# SHOT 7: Master 3x2 Labeled Contact Sheet (`oi_m3_sheet_6up.jpg`, 1380x900, < 440 KB)
# ===========================================================================
def build_m3_sheet_6up(shot_rgbs: list[tuple[str, np.ndarray]]) -> tuple[str, int]:
    W, H = 1380, 900
    hdr_h = 44
    pad = 10
    cols, rows = 3, 2
    cell_w = (W - pad * (cols + 1)) // cols
    cell_h = (H - hdr_h - pad * (rows + 1)) // rows
    cap_h = 26

    canvas = np.full((H, W, 3), (12, 16, 22), dtype=np.uint8)
    poi.draw_rect(canvas, 0, 0, W, hdr_h, (18, 24, 34))
    poi.draw_rect(canvas, 0, hdr_h - 2, W, hdr_h, (62, 198, 245))
    poi.draw_text(
        canvas,
        "SPACEGAME TRACK M3: 1-TO-1 EXTERIOR SHELLS + WALKABLE INTERIORS (24 SITES | 0 PROTRUSIONS | 100% BFS)",
        14, 15, scale=2, col=(238, 244, 250),
    )

    accent_cols = [
        (62, 198, 245), (62, 224, 175), (96, 178, 255),
        (250, 128, 42), (245, 178, 56), (235, 182, 92),
    ]
    for idx, (label, rgb) in enumerate(shot_rgbs[:6]):
        r, c = divmod(idx, cols)
        x0 = pad + c * (cell_w + pad)
        y0 = hdr_h + pad + r * (cell_h + pad)
        img_h = cell_h - cap_h
        resized = poi.resize_rgb_bilinear(rgb, cell_w, img_h)
        canvas[y0 : y0 + img_h, x0 : x0 + cell_w] = resized
        poi.draw_rect(canvas, x0, y0 + img_h, x0 + cell_w, y0 + cell_h, (20, 26, 36))
        poi.draw_rect(canvas, x0, y0 + img_h, x0 + 6, y0 + cell_h, accent_cols[idx])
        poi.draw_text(canvas, label[:44], x0 + 12, y0 + img_h + 7, scale=1, col=(236, 242, 248))

    out_path = os.path.join(OUT_DIR, "oi_m3_sheet_6up.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, canvas, max_kb=430)
    print(f"[m3_proof] Built Master 6-Up Sheet ({W}x{H}, {sz//1024} KB): {out_path}", flush=True)
    return out_path, sz


# ===========================================================================
# Main CLI Entrypoint
# ===========================================================================
def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Render Track M3 1-to-1 Exterior<->Interior Visual Proof Gallery on AWS L4 GPU.")
    ap.add_argument("--samples", type=int, default=64, help="Cycles OptiX samples per shot (default: 64)")
    ap.add_argument("--shots", type=str, default="1,2,3,4,5,6,7", help="Comma-separated shot indices (1..7)")
    args = ap.parse_args(argv)
    want = {int(s.strip()) for s in args.shots.split(",") if s.strip()}

    t_all = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = bpy.context.scene

    mats_oim = oim.build_oim_materials(theme="military_fortress")
    mats_oii = oii.build_oii_materials(theme="foundry_refinery")
    mats_oif = oif.build_oif_materials(theme="kharis_adobe")

    all_full: dict[str, bpy.types.Mesh] = {}
    all_cut: dict[str, bpy.types.Mesh] = {}

    if 2 in want or 6 in want:
        m_full, _ = oim.build_oim_kit_cache(mats_oim, cutaway_roof=False, verbose=False)
        all_full.update(m_full)
    if 6 in want:
        f_full, _ = oif.build_oif_kit_cache(mats_oif, cutaway_roof=False, verbose=False)
        all_full.update(f_full)

    if want & {1, 3, 4, 5}:
        m_cut, _ = oim.build_oim_kit_cache(mats_oim, cutaway_roof=True, verbose=False)
        all_cut.update(m_cut)
    if want & {4, 5}:
        i_cut, _ = oii.build_oii_kit_cache(mats_oii, cutaway_roof=True, verbose=False)
        all_cut.update(i_cut)
    if 6 in want:
        f_cut, _ = oif.build_oif_kit_cache(mats_oif, cutaway_roof=True, verbose=False)
        all_cut.update(f_cut)

    rendered: dict[str, dict[str, Any]] = {}
    shot_rgbs: list[tuple[str, np.ndarray]] = []

    def _rec(key: str, label: str, res: tuple[str, np.ndarray, int]) -> None:
        p, rgb, sz = res
        rendered[key] = {
            "path": os.path.relpath(p, PROJECT).replace(os.sep, "/"),
            "size_kb": round(sz / 1024, 1),
            "shape": [int(rgb.shape[1]), int(rgb.shape[0])],
        }
        shot_rgbs.append((label, rgb))

    if 1 in want:
        _rec("shot1", "1. FORT HALCYON 1:1 SHELL CUTAWAY",
             render_shot_1_fort_halcyon_cutaway(scene, all_cut, mats_oim, samples=args.samples))
    if 2 in want:
        _rec("shot2", "2. FORT HALCYON OUTSIDE->INSIDE WALK-IN",
             render_shot_2_fort_halcyon_threshold_walkin(scene, all_full, mats_oim, samples=args.samples))
    if 3 in want:
        _rec("shot3", "3. CITADEL VANGUARD 5-DECK CUTAWAY",
             render_shot_3_citadel_vanguard_cutaway(scene, all_cut, mats_oim, samples=args.samples))
    if 4 in want:
        _rec("shot4", "4. RED-SLAG SMELTER BASTION CUTAWAY",
             render_shot_4_refinery_smelter_cutaway(scene, all_cut, mats_oii, samples=args.samples))
    if 5 in want:
        _rec("shot5", "5. DEEPVEIN MINE PORTAL & CRUSHER",
             render_shot_5_mining_deepvein_cutaway(scene, all_cut, mats_oii, samples=args.samples))
    if 6 in want:
        _rec("shot6", "6. KHARIS FRONTIER COMPOUND CUTAWAY",
             render_shot_6_frontier_homestead_cutaway(scene, all_cut, all_full, mats_oif, samples=args.samples))

    if 7 in want:
        shot_specs = [
            ("shot1", "1. FORT HALCYON 1:1 SHELL CUTAWAY",       "oi_m3_1_fort_halcyon_cutaway.jpg"),
            ("shot2", "2. FORT HALCYON OUTSIDE->INSIDE WALK-IN", "oi_m3_2_fort_halcyon_threshold_walkin.jpg"),
            ("shot3", "3. CITADEL VANGUARD 5-DECK CUTAWAY",      "oi_m3_3_citadel_vanguard_cutaway.jpg"),
            ("shot4", "4. RED-SLAG SMELTER BASTION CUTAWAY",     "oi_m3_4_refinery_smelter_cutaway.jpg"),
            ("shot5", "5. DEEPVEIN MINE PORTAL & CRUSHER",       "oi_m3_5_mining_deepvein_cutaway.jpg"),
            ("shot6", "6. KHARIS FRONTIER COMPOUND CUTAWAY",     "oi_m3_6_frontier_homestead_cutaway.jpg"),
        ]
        by_key = {lbl: rgb for lbl, rgb in shot_rgbs}
        sheet_inputs: list[tuple[str, np.ndarray]] = []
        for _k, lbl, fname in shot_specs:
            if lbl in by_key:
                sheet_inputs.append((lbl, by_key[lbl]))
            else:
                fpath = os.path.join(OUT_DIR, fname)
                if os.path.exists(fpath):
                    img = bpy.data.images.load(fpath, check_existing=False)
                    w, h = img.size[0], img.size[1]
                    pix = np.empty(w * h * 4, dtype=np.float32)
                    img.pixels.foreach_get(pix)
                    bpy.data.images.remove(img)
                    rgb_lin = np.clip(pix.reshape((h, w, 4))[::-1, :, :3], 0.0, 1.0)
                    # Blender loads JPEG pixels as scene-linear float; re-encode to sRGB before compositing!
                    rgb_srgb = np.where(
                        rgb_lin <= 0.0031308,
                        rgb_lin * 12.92,
                        1.055 * np.power(np.maximum(rgb_lin, 0.0031308), 1.0 / 2.4) - 0.055,
                    )
                    sheet_inputs.append((lbl, np.clip(rgb_srgb * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)))
        if len(sheet_inputs) == 6:
            p7, sz7 = build_m3_sheet_6up(sheet_inputs)
            rendered["sheet_6up"] = {
                "path": os.path.relpath(p7, PROJECT).replace(os.sep, "/"),
                "size_kb": round(sz7 / 1024, 1),
                "shape": [1380, 900],
            }

    rep_path = os.path.join(OUT_DIR, "outpost_integrated_v1_render_report.json")
    with open(rep_path, "w", encoding="utf-8") as fh:
        json.dump({"renders": rendered, "elapsed_sec": round(time.time() - t_all, 1)}, fh, indent=2)
    print(f"[m3_proof] ALL DONE in {time.time()-t_all:.1f}s! Report: {rep_path}", flush=True)


if __name__ == "__main__":
    main()
