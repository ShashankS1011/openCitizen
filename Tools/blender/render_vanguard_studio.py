#!/usr/bin/env python3
"""High-Resolution 1600x900 Cycles Studio Renderer for the 65m Vanguard Stealth Corvette
(VGD-01) and Pathfinder Deep-Space Explorer Corvette (VGD-09).

Stages the Vanguard on a moody wet-slate cantilevered sci-fi flight deck overlooking
misty blue alpine mountain cliffs, complete with 1.8m armored flight-deck crew figures,
a compact yellow deck tow tug, and an overhead cantilevered hangar gantry beam for
monumental 65m scale contrast.

Renders all 6 required 1600x900 Cycles shots (64 spp + OpenImageDenoise):
  1. vgd_1_hero_profile_deck_scale.jpg   — Epic cinematic profile scale shot on wet flight deck
  2. vgd_2_hero_front_34.jpg             — Dramatic menacing front 3/4 hero shot (VGD-01)
  3. vgd_3_rear_34_ramp_thrusters.jpg    — Rear 3/4 shot: lowered rover ramp + 4 cobalt thrusters
  4. vgd_4_navigable_command_bridge.jpg  — Eye-level inside Command Bridge looking over 35m bow
  5. vgd_5_cic_and_two_deck_engineering.jpg — Split: Deck 2 CIC Holo-Table (L) + Two-Deck Eng (R)
  6. vgd_6_explorer_variant.jpg          — Hero front 3/4 of PATHFINDER // VGD-09 Explorer variant

Usage (exclusively on AWS 96-core worker):
  python3 Tools/cloud_blender.py blender Tools/blender/render_vanguard_studio.py \
      --sync-out SourceAssets/generated/ship_vanguard \
      -- --out-dir SourceAssets/generated/ship_vanguard --samples 64
"""

from __future__ import annotations

import argparse
import math
import os
import subprocess
import sys
import time
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from loc_kit.pbr_materials import (  # noqa: E402
    enable_gpu_cycles,
    get_emissive_material,
    get_layered_material,
)


# ---------------------------------------------------------------------------
# 1. Cinematic Wet-Slate Cantilevered Flight Deck, Scale Crew, Tug & Alpine Cliffs
# ---------------------------------------------------------------------------

def _make_wet_slate_deck_material(name: str):
    """Creates a moody damp wet-slate cantilevered flight deck shader with rain-sheen puddles."""
    mat = get_layered_material(
        name, "concrete_brutalist",
        tint=(0.17, 0.20, 0.24),
        climate="none", climate_amount=0.0,
        wealth=0.68, wear=0.45, uv_scale=0.35, rough_bias=0.0, bump_strength=0.65,
    )
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    # Modulate roughness with macro puddle noise (0.16 damp sheen patches <-> 0.54 damp slate!)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.085
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.58
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.42
    mr.inputs["From Max"].default_value = 0.62
    mr.inputs["To Min"].default_value = 0.16
    mr.inputs["To Max"].default_value = 0.54
    mr.clamp = True
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    return mat


def _make_alpine_cliff_material(name: str, haze_dist_min: float = 110.0, haze_dist_max: float = 420.0):
    """Creates rugged alpine mountain rock + snow-dusted upper ridges + aerial perspective mist!"""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.035
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.68
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

    # Rock slate-blue vs snow-dusted upper slopes (driven by Normal.Z + Height + Noise)
    m_snow = nt.nodes.new("ShaderNodeMapRange")
    m_snow.inputs["From Min"].default_value = 0.58
    m_snow.inputs["From Max"].default_value = 0.80
    m_snow.clamp = True
    nt.links.new(sep_n.outputs["Z"], m_snow.inputs["Value"])

    mix_rock = nt.nodes.new("ShaderNodeMix")
    mix_rock.data_type = "RGBA"
    mix_rock.inputs[6].default_value = (0.048, 0.068, 0.098, 1.0)   # dark wet alpine basalt/slate
    mix_rock.inputs[7].default_value = (0.46, 0.56, 0.68, 1.0)     # misty blue-white alpine snow dust
    nt.links.new(m_snow.outputs["Result"], mix_rock.inputs[0])

    # Aerial Perspective Distance Haze (blends seamlessly into misty blue alpine atmosphere!)
    cam = nt.nodes.new("ShaderNodeCameraData")
    m_haze = nt.nodes.new("ShaderNodeMapRange")
    m_haze.inputs["From Min"].default_value = haze_dist_min
    m_haze.inputs["From Max"].default_value = haze_dist_max
    m_haze.inputs["To Min"].default_value = 0.16
    m_haze.inputs["To Max"].default_value = 0.84
    m_haze.clamp = True
    nt.links.new(cam.outputs["View Z Depth"], m_haze.inputs["Value"])

    mix_haze = nt.nodes.new("ShaderNodeMix")
    mix_haze.data_type = "RGBA"
    nt.links.new(m_haze.outputs["Result"], mix_haze.inputs[0])
    nt.links.new(mix_rock.outputs[2], mix_haze.inputs[6])
    mix_haze.inputs[7].default_value = (0.20, 0.30, 0.42, 1.0)  # misty cool alpine blue-grey
    nt.links.new(mix_haze.outputs[2], bsdf.inputs["Base Color"])

    # Subtle ambient emission on far hazy peaks so they glow softly like atmospheric scattering!
    nt.links.new(mix_haze.outputs[2], bsdf.inputs["Emission Color"])
    m_em = nt.nodes.new("ShaderNodeMapRange")
    m_em.inputs["From Min"].default_value = 0.15
    m_em.inputs["From Max"].default_value = 0.85
    m_em.inputs["To Min"].default_value = 0.02
    m_em.inputs["To Max"].default_value = 0.34
    m_em.clamp = True
    nt.links.new(m_haze.outputs["Result"], m_em.inputs["Value"])
    nt.links.new(m_em.outputs["Result"], bsdf.inputs["Emission Strength"])

    bsdf.inputs["Roughness"].default_value = 0.86
    if bsdf.inputs.get("Coat Weight"):
        bsdf.inputs["Coat Weight"].default_value = 0.0

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.65
    bump.inputs["Distance"].default_value = 0.8
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_mist_veil_material(name: str):
    """Lightweight soft translucent valley mist veil drifting beneath the cantilevered flight deck."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.34, 0.46, 0.58, 1.0)
    em.inputs["Strength"].default_value = 0.55

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.025
    noise.inputs["Detail"].default_value = 4.0
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.38
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 0.24
    mr.clamp = True
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])

    nt.links.new(mr.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _add_box_to_bm(bm: bmesh.types.BMesh, center, size, rot=(0, 0, 0)):
    res = bmesh.ops.create_cube(bm, size=1.0)
    m = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    bmesh.ops.transform(bm, matrix=m, verts=res["verts"])


def _add_cyl_to_bm(bm: bmesh.types.BMesh, center, r1, r2, depth, segs=14, rot=(0, 0, 0)):
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    m = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=res["verts"])


def _link_bm(scene, name: str, bm: bmesh.types.BMesh, mat: bpy.types.Material, smooth: bool = False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = smooth
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    scene.collection.objects.link(obj)
    return obj


def _build_scale_crew_and_tug(scene) -> list[bpy.types.Object]:
    """Builds 5 articulated 1.8m armored flight-deck crew silhouettes & a compact yellow deck tug
    parked right beside the Vanguard's landing gear for epic 65m capital-corvette scale contrast!
    """
    mat_suit = get_layered_material("env_crew_suit", "canvas_tarp", tint=(0.14, 0.17, 0.21), climate="none", climate_amount=0.0, wealth=0.80, wear=0.25, rough_bias=0.10)
    mat_vest = get_layered_material("env_crew_vest", "painted_steel", tint=(0.94, 0.44, 0.02), climate="none", climate_amount=0.0, wealth=0.88, wear=0.20, rough_bias=0.10, metallic_override=0.08)
    mat_helm = get_layered_material("env_crew_helm", "painted_steel", tint=(0.76, 0.78, 0.80), climate="none", climate_amount=0.0, wealth=0.90, wear=0.15, rough_bias=0.08, metallic_override=0.12)
    mat_tug_y = get_layered_material("env_tug_yellow", "painted_steel", tint=(0.96, 0.72, 0.015), climate="none", climate_amount=0.0, wealth=0.86, wear=0.35, rough_bias=0.08, metallic_override=0.12)
    mat_tug_d = get_layered_material("env_tug_dark", "dark_metal", tint=(0.08, 0.09, 0.10), climate="none", climate_amount=0.0, wealth=0.72, wear=0.35, rough_bias=0.06, metallic_override=0.65)
    mat_wand = get_emissive_material("env_marshal_wand", (1.0, 0.36, 0.04), strength=14.0)
    mat_head = get_emissive_material("env_tug_headlight", (1.0, 0.90, 0.72), strength=14.0)

    bm_suit = bmesh.new()
    bm_vest = bmesh.new()
    bm_helm = bmesh.new()
    bm_wand = bmesh.new()

    # 5 Armored Flight-Deck Crew Figures (EXACT 1.80 m height from Z = 0.00 m boots to Z = 1.80 m helmet top!)
    crew_poses = [
        (11.6, 15.8, -40.0, True),   # Marshaller holding glowing wands near forward starboard gear!
        (12.8, 14.3, -110.0, False), # Deck chief observing forward gear
        (15.2, 6.2, -15.0, False),   # Tug driver beside yellow deck tug
        (13.6, -15.5, 35.0, True),   # Marshaller near aft starboard wing-root gear
        (4.4, -31.8, 170.0, False),  # Tech officer standing near foot of lowered stern ramp
    ]
    for cx, cy, yaw_d, has_wands in crew_poses:
        m = Matrix.Translation(Vector((cx, cy, 0.0))) @ Euler((0.0, 0.0, math.radians(yaw_d)), "XYZ").to_matrix().to_4x4()

        def p(x, y, z):
            v = m @ Vector((x, y, z))
            return (v.x, v.y, v.z)

        # Boots & Legs (Z = 0.00 .. 0.88 m)
        for sx in (-0.11, 0.11):
            _add_box_to_bm(bm_suit, p(sx, 0.03, 0.08), (0.12, 0.24, 0.16), (0, 0, math.radians(yaw_d)))
            _add_cyl_to_bm(bm_suit, p(sx, 0.0, 0.48), 0.075, 0.09, 0.74, segs=10)
        # Torso & High-Vis Flight-Deck Safety Vest (Z = 0.88 .. 1.46 m)
        _add_box_to_bm(bm_suit, p(0.0, 0.0, 1.18), (0.42, 0.24, 0.56), (0, 0, math.radians(yaw_d)))
        _add_box_to_bm(bm_vest, p(0.0, 0.0, 1.22), (0.45, 0.27, 0.36), (0, 0, math.radians(yaw_d)))
        # Arms (raised if marshaller with glowing orange wands!)
        for sx in (-1.0, 1.0):
            if has_wands:
                _add_cyl_to_bm(bm_suit, p(sx * 0.34, 0.08, 1.42), 0.055, 0.065, 0.44, segs=8, rot=(math.radians(25), sx * math.radians(-55), math.radians(yaw_d)))
                _add_cyl_to_bm(bm_wand, p(sx * 0.54, 0.18, 1.62), 0.025, 0.025, 0.34, segs=8, rot=(math.radians(15), sx * math.radians(-20), math.radians(yaw_d)))
            else:
                _add_cyl_to_bm(bm_suit, p(sx * 0.27, 0.0, 1.12), 0.055, 0.065, 0.52, segs=8, rot=(0, sx * math.radians(12), math.radians(yaw_d)))
        # Armored Flight Helmet (top right at Z = 1.80 m!)
        _add_cyl_to_bm(bm_helm, p(0.0, 0.0, 1.65), 0.13, 0.12, 0.26, segs=12)
        _add_box_to_bm(bm_suit, p(0.0, 0.10, 1.67), (0.18, 0.08, 0.10), (0, 0, math.radians(yaw_d)))

    objs = [
        _link_bm(scene, "env_crew_suits", bm_suit, mat_suit, smooth=True),
        _link_bm(scene, "env_crew_vests", bm_vest, mat_vest, smooth=False),
        _link_bm(scene, "env_crew_helms", bm_helm, mat_helm, smooth=True),
        _link_bm(scene, "env_crew_wands", bm_wand, mat_wand, smooth=True),
    ]

    # Compact Yellow Flight-Deck Tow Tug (3.8 m L x 1.75 m W x 1.18 m H) right beside starboard gear!
    bm_ty = bmesh.new()
    bm_td = bmesh.new()
    bm_tl = bmesh.new()
    tx, ty_c, tyaw = 14.2, 8.8, math.radians(18.0)
    mt = Matrix.Translation(Vector((tx, ty_c, 0.0))) @ Euler((0.0, 0.0, tyaw), "XYZ").to_matrix().to_4x4()

    def pt(x, y, z):
        v = mt @ Vector((x, y, z))
        return (v.x, v.y, v.z)

    # Low-slung armored yellow tug body + operator cab hood
    _add_box_to_bm(bm_ty, pt(0.0, 0.0, 0.58), (1.72, 3.70, 0.62), (0, 0, tyaw))
    _add_box_to_bm(bm_ty, pt(0.0, -0.45, 1.00), (1.42, 1.65, 0.36), (0, 0, tyaw))
    _add_box_to_bm(bm_td, pt(0.0, 0.0, 0.32), (1.64, 3.82, 0.20), (0, 0, tyaw))
    # Dark windshield recess & rollbar
    _add_box_to_bm(bm_td, pt(0.0, 0.38, 1.02), (1.28, 0.16, 0.30), (math.radians(-18), 0, tyaw))
    # 4 Rugged tires planted at Z = 0.00 m (radius 0.34 m -> center Z = 0.34 m!)
    for wx in (-0.86, 0.86):
        for wy in (-1.22, 1.22):
            _add_cyl_to_bm(bm_td, pt(wx, wy, 0.34), 0.34, 0.34, 0.28, segs=16, rot=(0, math.radians(90), tyaw))
    # Forward tow bar hitch
    _add_box_to_bm(bm_td, pt(0.0, 2.35, 0.36), (0.28, 1.15, 0.14), (0, 0, tyaw))
    # Headlights & amber warning strobe
    _add_box_to_bm(bm_tl, pt(-0.56, 1.88, 0.64), (0.26, 0.06, 0.14), (0, 0, tyaw))
    _add_box_to_bm(bm_tl, pt(0.56, 1.88, 0.64), (0.26, 0.06, 0.14), (0, 0, tyaw))
    bm_beacon = bmesh.new()
    _add_cyl_to_bm(bm_beacon, pt(0.0, -0.55, 1.26), 0.11, 0.09, 0.18, segs=12)

    objs.extend([
        _link_bm(scene, "env_tug_body", bm_ty, mat_tug_y, smooth=False),
        _link_bm(scene, "env_tug_chassis", bm_td, mat_tug_d, smooth=True),
        _link_bm(scene, "env_tug_lights", bm_tl, mat_head, smooth=False),
        _link_bm(scene, "env_tug_beacon", bm_beacon, mat_wand, smooth=True),
    ])
    return objs


def build_studio_environment(scene: bpy.types.Scene) -> dict:
    """Builds the cantilevered wet-slate flight deck, misty blue alpine mountain cliffs,
    dark overhead hangar gantry beam, scale crew & tug, and moody alpine rim + interior lights!
    """
    mat_deck = _make_wet_slate_deck_material("vgd_wet_slate_deck")
    mat_steel = get_layered_material("vgd_deck_steel", "dark_metal", tint=(0.075, 0.085, 0.100), climate="none", climate_amount=0.0, wealth=0.72, wear=0.45, rough_bias=0.06, metallic_override=0.68)
    mat_line_y = get_layered_material("vgd_deck_yellow", "painted_steel", tint=(0.90, 0.56, 0.02), climate="none", climate_amount=0.0, wealth=0.80, wear=0.40, rough_bias=0.10, metallic_override=0.08)
    mat_line_w = get_layered_material("vgd_deck_white", "painted_steel", tint=(0.72, 0.75, 0.78), climate="none", climate_amount=0.0, wealth=0.80, wear=0.40, rough_bias=0.10, metallic_override=0.08)
    mat_beacon = get_emissive_material("vgd_deck_beacon", (1.0, 0.48, 0.05), strength=14.0)
    mat_gantry_l = get_emissive_material("vgd_gantry_light", (1.0, 0.84, 0.62), strength=10.0)
    mat_cliff = _make_alpine_cliff_material("vgd_alpine_cliff", 110.0, 410.0)
    mat_mist = _make_mist_veil_material("vgd_valley_mist")

    # 1. CANTILEVERED WET-SLATE FLIGHT DECK (Z = 0.00 m top surface, cliff drop-off at X = -22.5 m!)
    bm_deck = bmesh.new()
    _add_box_to_bm(bm_deck, (18.0, 4.0, -0.75), (81.0, 124.0, 1.50))  # X = -22.5 .. +58.5 m, top at Z = 0.00!
    _link_bm(scene, "env_flight_deck", bm_deck, mat_deck, smooth=False)

    # Cantilevered Dark Steel Edge Curb, Guard Stanchions & Structural Underside Trusses at X = -22.5 m!
    bm_st = bmesh.new()
    _add_box_to_bm(bm_st, (-22.65, 4.0, -0.35), (0.65, 124.0, 1.25))
    for cy in range(-48, 58, 12):
        _add_box_to_bm(bm_st, (-21.8, float(cy), -4.5), (3.2, 0.85, 7.2), rot=(0, math.radians(-26), 0))
        _add_box_to_bm(bm_st, (-22.7, float(cy), 0.35), (0.20, 0.20, 0.70))
    _link_bm(scene, "env_deck_steel", bm_st, mat_steel, smooth=False)

    # Flight-Deck Painted Safety Edge Lines, Centerline & Recessed Taxi Beacons
    bm_ly = bmesh.new()
    bm_lw = bmesh.new()
    bm_bc = bmesh.new()
    _add_box_to_bm(bm_ly, (-21.4, 4.0, 0.006), (0.48, 118.0, 0.012))
    _add_box_to_bm(bm_ly, (22.0, 4.0, 0.006), (0.36, 118.0, 0.012))
    for iy in range(-42, 52, 8):
        _add_box_to_bm(bm_lw, (0.0, float(iy), 0.006), (0.42, 3.2, 0.012))
        _add_box_to_bm(bm_bc, (-22.0, float(iy), 0.09), (0.28, 0.38, 0.16))
        _add_box_to_bm(bm_bc, (21.4, float(iy), 0.09), (0.28, 0.38, 0.16))
    _link_bm(scene, "env_deck_lines_y", bm_ly, mat_line_y, smooth=False)
    _link_bm(scene, "env_deck_lines_w", bm_lw, mat_line_w, smooth=False)
    _link_bm(scene, "env_deck_beacons", bm_bc, mat_beacon, smooth=False)

    # 2. DARK OVERHEAD CANTILEVERED HANGAR GANTRY BEAM (Hero framing for Shot 1 ONLY!)
    bm_gb = bmesh.new()
    bm_gl = bmesh.new()
    # Massive dark steel gantry girder spanning across Y = -55..+65 m at X = +18 m, Z = +17.8..+21.5 m
    _add_box_to_bm(bm_gb, (18.5, 4.0, 19.6), (4.6, 122.0, 2.8))
    _add_box_to_bm(bm_gb, (18.5, 4.0, 18.0), (5.4, 122.0, 0.45))
    for gy in range(-44, 56, 10):
        _add_box_to_bm(bm_gb, (18.5, float(gy), 17.4), (3.8, 0.65, 0.95))
        _add_box_to_bm(bm_gb, (12.0, float(gy), 19.2), (10.5, 0.72, 1.35))
        _add_box_to_bm(bm_gl, (18.5, float(gy) + 5.0, 17.72), (1.45, 2.60, 0.12))
    gantry_beam = _link_bm(scene, "env_gantry_beam", bm_gb, mat_steel, smooth=False)
    gantry_lights = _link_bm(scene, "env_gantry_lights", bm_gl, mat_gantry_l, smooth=False)

    # 3. SCULPTED 3D MISTY BLUE ALPINE MOUNTAIN CLIFF RANGES (X = -140..-390 m behind the flight deck!)
    bm_mt = bmesh.new()
    ridge_specs = [
        (-155.0, 220.0, 48.0, 0.0, 56, 1.15),   # Near dramatic sheer cliff escarpment
        (-265.0, 320.0, 82.0, 1.7, 64, 1.30),   # Mid towering alpine jagged ridge
        (-385.0, 420.0, 118.0, 3.4, 64, 1.45),  # Far monumental snow-crested alpine peaks
    ]
    for rx, y_half, max_h, phase, segs, steep in ridge_specs:
        # Build sculpted extruded ridge mesh (front face, crest, back slope)
        rows = []
        for row_idx, (dx, z_base, h_mul) in enumerate((
            (32.0, -55.0, 0.08),
            (12.0, -18.0, 0.56),
            (0.0,  0.0,   1.00),
            (-24.0, -28.0, 0.42),
        )):
            ring = []
            for i in range(segs + 1):
                t = i / segs
                yy = -y_half + t * (2.0 * y_half)
                # Multi-octave deterministic jagged alpine ridgeline!
                h = (
                    0.50 * abs(math.sin(t * 7.5 + phase)) ** 1.35
                    + 0.30 * abs(math.sin(t * 17.3 + phase * 2.1)) ** 1.2
                    + 0.20 * abs(math.cos(t * 33.7 - phase * 1.4))
                )
                # Envelope peaks nicely around the center/edges so Shot 1 & Shot 4 both frame soaring peaks!
                env = 0.65 + 0.35 * math.sin(t * math.pi)
                zz = z_base + max_h * h * env * h_mul
                xx = rx + dx + math.sin(t * 19.0 + row_idx * 1.3 + phase) * 8.5 * steep
                ring.append(bm_mt.verts.new((xx, yy, zz)))
            rows.append(ring)
        for r_i in range(len(rows) - 1):
            for c_i in range(segs):
                bm_mt.faces.new([rows[r_i][c_i], rows[r_i][c_i + 1], rows[r_i + 1][c_i + 1], rows[r_i + 1][c_i]])
    # Also place dramatic distant alpine peaks forward (+Y = +220..+360 m) so the Bridge Canopy (Shot 4)
    # looks out over the 35m bow prow straight into misty alpine mountain peaks!!
    for ry_f, x_half, max_h, phase in ((245.0, 260.0, 74.0, 0.9), (355.0, 360.0, 112.0, 2.6)):
        segs = 48
        rows = []
        for r_idx, (dy, zb, hm) in enumerate(((-22.0, -45.0, 0.1), (-8.0, -12.0, 0.55), (0.0, 0.0, 1.0), (22.0, -25.0, 0.4))):
            ring = []
            for i in range(segs + 1):
                t = i / segs
                xx = -x_half + t * (2.0 * x_half)
                h = (0.48 * abs(math.sin(t * 6.8 + phase)) ** 1.3 + 0.32 * abs(math.sin(t * 15.7 + phase * 1.8)) + 0.20 * abs(math.cos(t * 29.1)))
                zz = zb + max_h * h * hm
                yy = ry_f + dy + math.sin(t * 17.0 + r_idx) * 7.5
                ring.append(bm_mt.verts.new((xx, yy, zz)))
            rows.append(ring)
        for r_i in range(len(rows) - 1):
            for c_i in range(segs):
                bm_mt.faces.new([rows[r_i][c_i], rows[r_i][c_i + 1], rows[r_i + 1][c_i + 1], rows[r_i + 1][c_i]])
    _link_bm(scene, "env_alpine_cliffs", bm_mt, mat_cliff, smooth=False)

    # Translucent Alpine Valley Mist Veil Ribbons drifting below the cantilevered flight deck!
    bm_ms = bmesh.new()
    for mx, mz, mw in ((-85.0, -4.0, 110.0), (-185.0, 6.0, 160.0), (-290.0, 18.0, 220.0)):
        v0 = bm_ms.verts.new((mx, -260.0, mz))
        v1 = bm_ms.verts.new((mx - mw, -260.0, mz + 6.0))
        v2 = bm_ms.verts.new((mx - mw, 260.0, mz + 6.0))
        v3 = bm_ms.verts.new((mx, 260.0, mz))
        bm_ms.faces.new([v0, v1, v2, v3])
    _link_bm(scene, "env_valley_mist", bm_ms, mat_mist, smooth=True)

    # 4. 1.8m ARMORED FLIGHT-DECK CREW & COMPACT YELLOW DECK TUG
    scale_props = _build_scale_crew_and_tug(scene)

    # 5. MOODY ALPINE MIST SKY WORLD SHADER (Deep steel-blue zenith -> luminous misty pale-blue horizon!)
    world = bpy.data.worlds.new("VanguardAlpineWorld")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    tc = wnt.nodes.new("ShaderNodeTexCoord")
    sep = wnt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = wnt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.09, 0.14, 0.20, 1.0)
    e1 = ramp.color_ramp.elements.new(0.48)
    e1.color = (0.28, 0.40, 0.54, 1.0)  # Luminous misty alpine blue horizon!
    e2 = ramp.color_ramp.elements.new(0.62)
    e2.color = (0.12, 0.21, 0.34, 1.0)
    ramp.color_ramp.elements[-1].position = 0.92
    ramp.color_ramp.elements[-1].color = (0.04, 0.07, 0.13, 1.0)  # Deep crisp alpine upper sky
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.85
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wnt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    wnt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    wnt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    # 6. CINEMATIC LIGHTING RIG (Crisp Alpine Rim Sun + Sculpted Exterior Studio Key + Practical Interiors!)
    def add_sun(name, rot_deg, energy, color, angle_deg=1.4):
        ld = bpy.data.lights.new(name, type="SUN")
        ld.energy = energy
        ld.color = color
        ld.angle = math.radians(angle_deg)
        lo = bpy.data.objects.new(name, ld)
        lo.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
        scene.collection.objects.link(lo)
        return lo

    def add_area(name, loc, target, energy, color, sx, sy=None, visible_glossy=True):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.color = color
        ld.shape = "RECTANGLE" if sy else "SQUARE"
        ld.size = sx
        if sy:
            ld.size_y = sy
        lo = bpy.data.objects.new(name, ld)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(target) - lo.location).to_track_quat("-Z", "Y").to_euler()
        lo.visible_glossy = visible_glossy
        scene.collection.objects.link(lo)
        return lo

    # Crisp Alpine Rim Sunlight cutting across the faceted stealth chines & mountain ridges!
    sun_rim = add_sun("AlpineRimSun", (68.0, 12.0, -125.0), 4.6, (1.00, 0.92, 0.82), angle_deg=1.6)

    ext_lights = [
        sun_rim,
        add_area("KeyStbd",  (42.0, 32.0, 22.0),  (0.0, 6.0, 5.0),   68000.0, (1.00, 0.91, 0.78), 18.0, 9.0, True),
        add_area("FillCool", (-38.0, 24.0, 18.0), (0.0, 4.0, 5.0),   24000.0, (0.56, 0.78, 1.00), 20.0, 10.0, False),
        add_area("RearKey",  (28.0, -48.0, 16.0), (0.0, -18.0, 4.5), 34000.0, (0.98, 0.90, 0.78), 16.0, 8.0, True),
        add_area("TopRim",   (0.0, 6.0, 42.0),    (0.0, 6.0, 5.5),   22000.0, (0.76, 0.88, 1.00), 36.0, 16.0, False),
    ]

    # Practical Architectural Interior Lights (Moody Cyan-vs-Amber contrast for Bridge, CIC, Two-Deck Eng & Hangar!)
    int_lights = [
        # Command Bridge (low-key moody so MFD screens & bright exterior alpine view pop cleanly!)
        add_area("IntBridgeTop",  (0.0, 2.2, 8.82),  (0.0, 3.6, 6.4),  85.0, (1.00, 0.84, 0.62), 2.8, 2.2, False),
        add_area("IntBridgeRear", (0.0, -0.8, 8.20), (0.0, 2.8, 6.8),  68.0, (0.58, 0.84, 1.00), 2.6, 1.4, False),
        add_area("IntBridgeMFD",  (0.0, 5.1, 7.10),  (0.0, 2.2, 6.6),  48.0, (0.20, 0.82, 1.00), 3.4, 0.6, False),
        # Tactical CIC / War Room (Cyan holographic glow vs warm architectural amber cove fill!)
        add_area("IntCICHolo",    (0.0, -5.8, 7.15), (0.0, -5.8, 5.4), 175.0, (0.14, 0.84, 1.00), 1.6, 1.6, False),
        add_area("IntCICCoveA",   (0.0, -3.6, 8.22), (0.0, -4.8, 5.6), 140.0, (1.00, 0.78, 0.48), 2.8, 1.6, False),
        add_area("IntCICCoveB",   (0.0, -8.2, 8.22), (0.0, -6.8, 5.6), 130.0, (1.00, 0.78, 0.48), 2.8, 1.6, False),
        # Two-Deck Engineering & Fusion Core Hall (Dramatic cobalt-cyan core radiance + warm amber stairwell!)
        add_area("IntCoreCyanL",  (0.25, -13.35, 3.6), (-2.5, -13.35, 3.2), 290.0, (0.12, 0.82, 1.00), 1.0, 3.8, False),
        add_area("IntCoreCyanR",  (0.25, -13.35, 6.4), (2.8, -13.35, 6.2),  260.0, (0.12, 0.82, 1.00), 1.0, 3.4, False),
        add_area("IntStairWarm",  (-2.75, -13.0, 7.9), (-2.75, -13.5, 2.4), 210.0, (1.00, 0.76, 0.42), 1.8, 4.4, False),
        add_area("IntEngTop",     (0.0, -13.5, 8.22),  (0.0, -13.5, 2.0),   180.0, (0.76, 0.90, 1.00), 3.6, 3.6, False),
        # Stern Rover Hangar Bay (Bright warm-amber floodlights so Rover & Hangar glow dramatically out open ramp!)
        add_area("IntHangarA",    (0.0, -23.5, 4.98),  (0.0, -22.2, 1.8),   460.0, (1.00, 0.80, 0.50), 3.6, 2.6, False),
        add_area("IntHangarB",    (0.0, -19.2, 4.98),  (0.0, -20.5, 1.8),   380.0, (1.00, 0.84, 0.58), 3.6, 2.6, False),
        add_area("IntRampSpill",  (0.0, -26.5, 4.40),  (0.0, -29.0, 0.4),   280.0, (1.00, 0.76, 0.44), 4.2, 1.6, False),
    ]

    return {
        "gantry": [gantry_beam, gantry_lights],
        "scale_props": scale_props,
        "ext_lights": ext_lights,
        "int_lights": int_lights,
    }


def setup_camera(scene: bpy.types.Scene) -> bpy.types.Object:
    cam_d = bpy.data.cameras.new("VanguardCam")
    cam_o = bpy.data.objects.new("VanguardCam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o
    cam_d.clip_start = 0.08
    cam_d.clip_end = 1200.0
    return cam_o


def aim_camera(cam_o: bpy.types.Object, eye, target, lens: float = 36.0):
    cam_o.location = Vector(eye)
    cam_o.rotation_euler = (Vector(target) - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    cam_o.data.type = "PERSP"
    cam_o.data.lens = lens


def render_to(scene: bpy.types.Scene, out_path: Path, width: int, height: int, samples: int, exposure: float):
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.cycles.samples = samples
    scene.view_settings.exposure = exposure
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.render.filepath = str(out_path)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[vanguard_studio] rendered {out_path.name} ({width}x{height}, {samples} spp) in {time.time() - t0:.1f}s", flush=True)


# ---------------------------------------------------------------------------
# 2. Clean PIL Split Interior Compositor (Shot 5: CIC Left + Two-Deck Eng Right)
# ---------------------------------------------------------------------------

_SPLIT_SCRIPT = r'''
import sys
from PIL import Image, ImageDraw

img_l_path, img_r_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]

FONT_5X7 = {
    "A": ["01110","10001","10001","11111","10001","10001","10001"],
    "B": ["11110","10001","10001","11110","10001","10001","11110"],
    "C": ["01111","10000","10000","10000","10000","10000","01111"],
    "D": ["11110","10001","10001","10001","10001","10001","11110"],
    "E": ["11111","10000","10000","11110","10000","10000","11111"],
    "F": ["11111","10000","10000","11110","10000","10000","10000"],
    "G": ["01111","10000","10000","10111","10001","10001","01111"],
    "H": ["10001","10001","10001","11111","10001","10001","10001"],
    "I": ["11111","00100","00100","00100","00100","00100","11111"],
    "J": ["00111","00010","00010","00010","10010","10010","01100"],
    "K": ["10001","10010","10100","11000","10100","10010","10001"],
    "L": ["10000","10000","10000","10000","10000","10000","11111"],
    "M": ["10001","11011","10101","10101","10001","10001","10001"],
    "N": ["10001","11001","10101","10011","10001","10001","10001"],
    "O": ["01110","10001","10001","10001","10001","10001","01110"],
    "P": ["11110","10001","10001","11110","10000","10000","00000"],
    "Q": ["01110","10001","10001","10001","10101","10010","01101"],
    "R": ["11110","10001","10001","11110","10100","10010","10001"],
    "S": ["01111","10000","10000","01110","00001","00001","11110"],
    "T": ["11111","00100","00100","00100","00100","00100","00100"],
    "U": ["10001","10001","10001","10001","10001","10001","01110"],
    "V": ["10001","10001","10001","10001","10001","01010","00100"],
    "W": ["10001","10001","10001","10101","10101","11011","10001"],
    "X": ["10001","10001","01010","00100","01010","10001","10001"],
    "Y": ["10001","10001","01010","00100","00100","00100","00100"],
    "Z": ["11111","00001","00010","00100","01000","10000","11111"],
    "0": ["01110","10011","10101","10101","11001","10001","01110"],
    "1": ["00100","01100","00100","00100","00100","00100","01110"],
    "2": ["01110","10001","00001","00110","01000","10000","11111"],
    "-": ["00000","00000","00000","11111","00000","00000","00000"],
    "/": ["00001","00010","00010","00100","01000","01000","10000"],
    "+": ["00000","00100","00100","11111","00100","00100","00000"],
    " ": ["00000","00000","00000","00000","00000","00000","00000"],
}

def draw_lbl(dr, x, y, text, scale=2, color=(56, 214, 255)):
    cx = x
    for ch in text.upper():
        g = FONT_5X7.get(ch, FONT_5X7[" "])
        for r, row in enumerate(g):
            for c, bit in enumerate(row):
                if bit == "1":
                    dr.rectangle([cx + c*scale, y + r*scale, cx + (c+1)*scale - 1, y + (r+1)*scale - 1], fill=color)
        cx += 6 * scale

im_l = Image.open(img_l_path).convert("RGB").resize((798, 900), Image.LANCZOS)
im_r = Image.open(img_r_path).convert("RGB").resize((798, 900), Image.LANCZOS)
canvas = Image.new("RGB", (1600, 900), (10, 16, 24))
canvas.paste(im_l, (0, 0))
canvas.paste(im_r, (802, 0))
dr = ImageDraw.Draw(canvas)
dr.rectangle([798, 0, 802, 900], fill=(224, 108, 28))

dr.rectangle([16, 16, 610, 52], fill=(10, 16, 24), outline=(56, 214, 255), width=2)
draw_lbl(dr, 28, 27, "DECK 2 TACTICAL CIC // HOLO STAR-TABLE", scale=2, color=(56, 214, 255))

dr.rectangle([818, 16, 1495, 52], fill=(10, 16, 24), outline=(232, 134, 34), width=2)
draw_lbl(dr, 830, 27, "TWO-DECK FUSION CORE + INTERIOR STAIRWELL", scale=2, color=(232, 148, 44))

canvas.save(out_path, "JPEG", quality=94)
print(f"[composite] wrote {out_path}", flush=True)
'''


def composite_split(img_l: Path, img_r: Path, out_path: Path):
    try:
        import PIL  # noqa: F401
        old_argv = sys.argv
        sys.argv = ["split", str(img_l), str(img_r), str(out_path)]
        try:
            exec(_SPLIT_SCRIPT, {})
        finally:
            sys.argv = old_argv
    except ImportError:
        proc = subprocess.run(
            ["python3", "-c", _SPLIT_SCRIPT, str(img_l), str(img_r), str(out_path)],
            capture_output=True, text=True, check=True,
        )
        if proc.stdout.strip():
            print(proc.stdout.strip(), flush=True)


# ---------------------------------------------------------------------------
# 3. Main Render Orchestrator (All 6 High-Res 1600x900 Cycles Shots)
# ---------------------------------------------------------------------------

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render 6 dramatic 1600x900 Cycles shots of Vanguard.")
    parser.add_argument("--out-dir", default="SourceAssets/generated/ship_vanguard")
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--only", default="", help="Optional comma-separated shot numbers/substrings")
    args = parser.parse_args(argv)

    out_dir = (PROJECT / args.out_dir).resolve() if not os.path.isabs(args.out_dir) else Path(args.out_dir)
    only_tokens = [s.strip() for s in args.only.split(",") if s.strip()] if args.only else []

    def want(name: str) -> bool:
        return (not only_tokens) or any(tok in name for tok in only_tokens)

    t0 = time.time()
    corvette_blend = out_dir / "vanguard_corvette.blend"
    explorer_blend = out_dir / "vanguard_explorer.blend"
    assert corvette_blend.exists(), f"Missing {corvette_blend}; run make_vanguard_corvette.py first!"

    # =========================================================================
    # PHASE A: Shots 1-5 from `vanguard_corvette.blend` (VGD-01)
    # =========================================================================
    need_corvette = any(want(s) for s in (
        "vgd_1_hero_profile_deck_scale.jpg",
        "vgd_2_hero_front_34.jpg",
        "vgd_3_rear_34_ramp_thrusters.jpg",
        "vgd_4_navigable_command_bridge.jpg",
        "vgd_5_cic_and_two_deck_engineering.jpg",
    ))

    if need_corvette:
        bpy.ops.wm.open_mainfile(filepath=str(corvette_blend))
        scene = bpy.context.scene
        enable_gpu_cycles(scene, samples=args.samples, width=1600, height=900)
        env = build_studio_environment(scene)
        cam_o = setup_camera(scene)

        def set_gantry_visible(vis: bool):
            for o in env["gantry"]:
                o.hide_render = (not vis)

        # 1. EPIC CINEMATIC PROFILE SCALE SHOT (Wet flight deck, overhead beam, 1.8m crew, yellow tug, alpine cliffs!)
        if want("vgd_1_hero_profile_deck_scale.jpg"):
            set_gantry_visible(True)
            aim_camera(cam_o, (58.0, 14.0, 3.6), (-2.0, 4.5, 6.2), lens=28.0)
            render_to(scene, out_dir / "vgd_1_hero_profile_deck_scale.jpg", 1600, 900, args.samples, exposure=0.18)

        # 2. DRAMATIC MENACING FRONT 3/4 HERO SHOT (Razor-sharp wedge bow, twin railgun, intake louvers, bridge tower!)
        if want("vgd_2_hero_front_34.jpg"):
            set_gantry_visible(False)
            aim_camera(cam_o, (34.0, 57.5, 13.8), (0.0, 7.5, 5.2), lens=35.0)
            render_to(scene, out_dir / "vgd_2_hero_front_34.jpg", 1600, 900, args.samples, exposure=0.16)

        # 3. REAR 3/4 SHOT (Lowered stern vehicle ramp revealing lit rover hangar + 4 glowing cobalt fusion thrusters!)
        if want("vgd_3_rear_34_ramp_thrusters.jpg"):
            set_gantry_visible(False)
            aim_camera(cam_o, (25.5, -51.0, 8.6), (0.0, -16.5, 3.8), lens=35.0)
            render_to(scene, out_dir / "vgd_3_rear_34_ramp_thrusters.jpg", 1600, 900, args.samples, exposure=0.16)

        # 4. EYE-LEVEL ELEVATED COMMAND BRIDGE (Captain chair, Helm/Tactical MFD stations, out canopy over 35m bow & turret!)
        if want("vgd_4_navigable_command_bridge.jpg"):
            set_gantry_visible(False)
            aim_camera(cam_o, (-0.32, -0.58, 7.62), (0.12, 19.5, 6.52), lens=19.5)
            render_to(scene, out_dir / "vgd_4_navigable_command_bridge.jpg", 1600, 900, args.samples, exposure=0.22)

        # 5. SPLIT INTERIOR SHOWCASE: Deck 2 Tactical CIC Holo-Table (L) + Two-Deck Fusion Core & Staircase (R)
        if want("vgd_5_cic_and_two_deck_engineering.jpg"):
            set_gantry_visible(False)
            tmp_cic = out_dir / "_tmp_cic.jpg"
            tmp_eng = out_dir / "_tmp_eng.jpg"

            # Left: Deck 2 Tactical CIC / War Room (798x900)
            aim_camera(cam_o, (-1.68, -2.42, 6.96), (0.32, -6.45, 6.42), lens=18.5)
            render_to(scene, tmp_cic, 798, 900, args.samples, exposure=0.28)

            # Right: Two-Deck Main Engineering Fusion Core Hall + Interior Staircase + Upper Glass Balconies (798x900)
            aim_camera(cam_o, (-1.38, -16.05, 3.55), (0.28, -12.35, 4.95), lens=16.0)
            render_to(scene, tmp_eng, 798, 900, args.samples, exposure=0.24)

            composite_split(tmp_cic, tmp_eng, out_dir / "vgd_5_cic_and_two_deck_engineering.jpg")
            tmp_cic.unlink(missing_ok=True)
            tmp_eng.unlink(missing_ok=True)

    # =========================================================================
    # PHASE B: Shot 6 from `vanguard_explorer.blend` (VGD-09 // PATHFINDER!)
    # =========================================================================
    if want("vgd_6_explorer_variant.jpg"):
        assert explorer_blend.exists(), f"Missing {explorer_blend}; run make_vanguard_corvette.py --variant both first!"
        bpy.ops.wm.open_mainfile(filepath=str(explorer_blend))
        scene = bpy.context.scene
        enable_gpu_cycles(scene, samples=args.samples, width=1600, height=900)
        env = build_studio_environment(scene)
        for o in env["gantry"]:
            o.hide_render = True
        cam_o = setup_camera(scene)

        aim_camera(cam_o, (34.5, 57.0, 14.2), (0.0, 7.5, 5.4), lens=35.0)
        render_to(scene, out_dir / "vgd_6_explorer_variant.jpg", 1600, 900, args.samples, exposure=0.06)

    print(f"[vanguard_studio] ALL DONE in {time.time() - t0:.1f}s -> {out_dir}", flush=True)


if __name__ == "__main__":
    main()
