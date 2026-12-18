#!/usr/bin/env python3
"""Halcyon V6 — RSI Polaris-Grade 4K Paneled Heavy Corvette with Sleek Integrated 5-Seat Cockpit Prow.

Manufacturer: Tessel Yards (Mk-VI Deep-Range Military Corvette — HALCYON // KF-207)
Design Evolution (V5.5 -> V6 Iteration 2 — True Recessed 3D Cutouts & Low-Profile Flush Relief!):
  - KILLED the protruding "turtle head" bulbous overhanging bridge pod & pinched neck!
  - Replaced with a razor-sleek, low-profile, monotonically tapering wedge prow & raked 5-pane
    smoked-glass armored corvette cockpit (RSI Zeus Mk II / Anvil Carrack / Crusader Mercury)
    housing a tight, atmospheric 5-seater tactical flight deck with 100.0% UNOBSTRUCTED sightline!
  - PRESERVED Halcyon's beloved creative broader compound-curved vaulted upper hull overhanging a
    slimmer tucked underbelly keel (~55 m L), quad stern vectoring drives over the open rear rover
    ramp, tucked chin casemate cannons, 2-deck corridor, crew quarters & 2-story Engine Room!
  - TRUE POLARIS SURFACE GRANULARITY (USER ART-DIRECTION COMPLIANT — ZERO RAISED LEGO BLOCKS!):
      * Serious weathered gunship-charcoal & cool titanium-slate 4K beveled paneling PBR
        (`sc_hull_panel_{dark,light}_4k_*`, ~7.2 m cohesive military panel scale, DirectX G-flipped
        normal maps, strict Coat Weight = 0.0, ZERO toy orange, ZERO noisy wallpaper!)
      * GENUINE RECESSED 3D HULL CHANNELS & SPLIT-CARAPACE CUTOUT BAYS: outer curved carapace
        armor plates split cleanly to form real `0.26 m`-deep recessed structural trenches & shoulder
        cutouts! Mechanical trusses (`sc_ext_truss_cutout_bay_4m`), dorsal pipe & amber cooling slit
        trenches, RCS pockets, chaff bays & vents are dropped DOWN INTO those recessed cavities so
        their perimeter bezels sit FLUSH with surrounding armor and their trusses/pipes sit BELOW
        the outer hull surface!
      * RAZOR-FLUSH LOW-PROFILE ARMOR & SENSOR RELIEF: glacis plates, service hatches, chine ribs,
        AESA radar & hooded slit lights use compressed Z-height (`0.28–0.42`) sunk flush into the
        skin (`3–7 cm` proud crisp composite plating — ZERO chunky raised blocks!).
  - FULL C++ SpaceShipSystems.cpp report parity + automated 0-clearcoat & 100% sightline audits!

Exports exclusively inside SourceAssets/generated/ships_v6/halcyon_v6/:
  - halcyon_v6.glb
  - halcyon_v6_report.json
  - halcyon_v6_registry_decal.png
"""

from __future__ import annotations

import json
import math
import os
import sys
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

from loc_kit.geom import PROJECT, export_objs_glb  # noqa: E402
from ship_kits.exterior_paneling_kit import (  # noqa: E402
    build_part as build_sc_ext_part,
    build_sc_exterior_materials,
    make_sc_4k_panel_material,
)
from ship_kits.ship_geom import ShipKitBuilder  # noqa: E402
from ship_kits.ship_materials_lib import (  # noqa: E402
    TY_SLOTS,
    _draw_text,
    _fill_rect,
    _make_atlas_material,
    _save_png_u8,
    _stroke_rect,
    build_tessel_yards_materials,
)
from ship_kits.tessel_yards_kit import (  # noqa: E402
    build_part as build_ty_part,
    inspect_glb_materials,
)

HALCYON_V6_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v6", "halcyon_v6")
HALCYON_V6_GLB_PATH = os.path.join(HALCYON_V6_OUT_DIR, "halcyon_v6.glb")
HALCYON_V6_REPORT_PATH = os.path.join(HALCYON_V6_OUT_DIR, "halcyon_v6_report.json")
HALCYON_V6_DECAL_PATH = os.path.join(HALCYON_V6_OUT_DIR, "halcyon_v6_registry_decal.png")


# ---------------------------------------------------------------------------
# Strict Zero-Clearcoat Enforcement & Audit + 4K Polaris-Grade Material Suite
# ---------------------------------------------------------------------------
def enforce_and_audit_zero_clearcoat(materials: list[bpy.types.Material] | None = None) -> dict[str, Any]:
    """Forces Coat Weight = 0.0 across ALL Principled BSDF materials and audits for zero violations."""
    mat_list = list(bpy.data.materials) if materials is None else list(materials)
    checked = 0
    violations: list[str] = []
    for mat in mat_list:
        if mat is None or not mat.use_nodes or mat.node_tree is None:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                for inp_name in ("Coat Weight", "Clearcoat", "Sheen Weight"):
                    inp = node.inputs.get(inp_name)
                    if inp is not None:
                        inp.default_value = 0.0
                checked += 1
                cw = node.inputs.get("Coat Weight") or node.inputs.get("Clearcoat")
                if cw is not None and float(cw.default_value) > 1e-5:
                    violations.append(f"{mat.name}: Coat Weight={cw.default_value}")
    return {
        "checked_bsdf": checked,
        "clearcoat_violations": violations,
        "zero_clearcoat_pass": len(violations) == 0,
    }


def _tune_material_ao_distance(mat: bpy.types.Material, dist: float) -> None:
    if not mat.use_nodes or mat.node_tree is None:
        return
    for node in mat.node_tree.nodes:
        if node.type == "AMBIENT_OCCLUSION" and node.inputs.get("Distance") is not None:
            node.inputs["Distance"].default_value = dist


def make_smoked_military_canopy_glass(name: str = "SC_V6_SmokedMilitaryCanopyGlass") -> bpy.types.Material:
    """Anti-reflective smoked armored cockpit/bridge optical glass:
    - Looks sleek, dark-tinted smoked aerospace glass from outside (NEVER a pale white sky mirror!)
    - Remains 100% crystal clear looking outward from inside the cockpit/bridge!
    - Strict Coat Weight = 0.0 (uses Fresnel Transparent + Dark Anti-Glare Glossy)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        bpy.data.materials.remove(existing)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = (0.06, 0.10, 0.14, 0.35)
    mat.metallic = 0.05
    mat.roughness = 0.04
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.18

    # Restrained dark anti-reflective Fresnel sheen (never blows out solid white in overcast sky!)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 0.06
    mr.inputs["To Max"].default_value = 0.36
    nt.links.new(lw.outputs["Fresnel"], mr.inputs["Value"])

    # Smoked neutral-cool transmission from outside while keeping interior POV crisp & clear
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    t_mix = nt.nodes.new("ShaderNodeMix")
    t_mix.data_type = "RGBA"
    t_mix.inputs[6].default_value = (0.58, 0.68, 0.76, 1.0)  # Front/outside view into dark cockpit
    t_mix.inputs[7].default_value = (0.90, 0.94, 0.96, 1.0)  # Backface/inside pilot looking OUT -> super clear!
    nt.links.new(geom.outputs["Backfacing"], t_mix.inputs[0])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(t_mix.outputs[2], transp.inputs["Color"])

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (0.34, 0.42, 0.48, 1.0)
    glossy.inputs["Roughness"].default_value = 0.045

    nt.links.new(mr.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_halcyon_v6_registry_material(mats: dict[str, bpy.types.Material]) -> dict[str, bpy.types.Material]:
    """Crisp weathered military titanium-slate & tactical steel-blue registry stencil (ZERO toy orange!)."""
    os.makedirs(HALCYON_V6_OUT_DIR, exist_ok=True)
    w, h = 1024, 256
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    arr[:, :] = (138, 145, 154)
    _stroke_rect(arr, 8, 8, w - 8, h - 8, (32, 38, 46), t=6)
    _fill_rect(arr, 18, 18, 72, h - 18, (60, 88, 118))
    _fill_rect(arr, 80, 18, 96, h - 18, (30, 36, 44))
    _draw_text(arr, "HALCYON // KF-207", 118, 50, scale=8, col=(24, 30, 38))
    _fill_rect(arr, 118, 134, w - 36, 140, (60, 88, 118))
    _draw_text(arr, "TESSEL YARDS MK-VI CORVETTE", 118, 164, scale=4, col=(46, 54, 64))

    rng = np.random.default_rng(60207)
    arr = np.clip(arr.astype(np.float32) + rng.normal(0.0, 6.5, size=(h, w, 1)), 0, 255).astype(np.uint8)
    _save_png_u8(HALCYON_V6_DECAL_PATH, arr)

    ext_mats = dict(mats)
    ext_mats["ty_ship_registry"] = _make_atlas_material(
        "TY_halcyon_v6_registry",
        HALCYON_V6_DECAL_PATH,
        emission_strength=0.0,
        roughness=0.68,
        base_mult=0.88,
    )
    return ext_mats


def build_halcyon_v6_materials() -> tuple[dict[str, bpy.types.Material], dict[str, bpy.types.Material]]:
    """Builds unified Halcyon V6 Polaris-grade military matte-satin 4K paneling PBR suite:
    - Cohesive gunship-charcoal & cool weathered titanium-slate livery (~7.2 m panel tile scale,
      uv_scale=0.28 -> crisp machined aerospace seams WITHOUT noisy checkerboard wallpaper!)
    - Smoked anti-reflective armored cockpit glass (sleek dark exterior, 100% clear interior POV!)
    - Strict Coat Weight = 0.0 everywhere, ZERO glossy plastic, ZERO toy orange!
    """
    ty_mats = build_tessel_yards_materials(livery="standard", wear=0.14)

    # Serious RSI Polaris military titanium-slate & gunship-charcoal 4K paneling (UV=0.5/m -> uv_scale=0.28 => 7.1m/tile!)
    ty_mats["ty_hull_gunmetal"] = make_sc_4k_panel_material(
        "HALCYON_V6_hull_gunmetal_4k",
        "sc_hull_panel_dark_4k",
        tint=(0.76, 0.80, 0.86),
        uv_scale=0.28,
        rough_min=0.54,
        rough_max=0.78,
        metallic_scale=0.96,
        metallic_bias=0.10,
        specular=0.30,
        normal_strength=1.18,
        ao_strength=0.56,
        edge_wear=0.22,
        micro_bump=0.06,
    )
    # Cohesive weathered cool titanium-grey upper carapace (matches RSI Polaris light-slate plates, NOT bright noisy white!)
    ty_mats["ty_hull_ceramic_white"] = make_sc_4k_panel_material(
        "HALCYON_V6_hull_chalk_4k",
        "sc_hull_panel_light_4k",
        tint=(0.68, 0.72, 0.77),
        uv_scale=0.27,
        rough_min=0.58,
        rough_max=0.80,
        metallic_scale=0.88,
        metallic_bias=0.06,
        specular=0.27,
        normal_strength=1.12,
        ao_strength=0.54,
        edge_wear=0.18,
        micro_bump=0.06,
    )
    ty_mats["ty_hull_slate"] = make_sc_4k_panel_material(
        "HALCYON_V6_hull_slate_4k",
        "sc_hull_panel_dark_4k",
        tint=(0.94, 0.98, 1.04),
        uv_scale=0.28,
        rough_min=0.54,
        rough_max=0.76,
        metallic_scale=1.00,
        metallic_bias=0.10,
        specular=0.30,
        normal_strength=1.16,
        ao_strength=0.54,
        edge_wear=0.22,
        micro_bump=0.06,
    )
    # Muted Polaris tactical naval steel-blue trim band (ZERO toy orange!)
    ty_mats["ty_hull_accent_amber"] = make_sc_4k_panel_material(
        "HALCYON_V6_hull_stripe_blue_4k",
        "sc_hull_panel_light_4k",
        tint=(0.28, 0.40, 0.54),
        uv_scale=0.32,
        rough_min=0.58,
        rough_max=0.78,
        metallic_scale=0.55,
        metallic_bias=0.0,
        specular=0.25,
        normal_strength=0.95,
        ao_strength=0.54,
        edge_wear=0.20,
        micro_bump=0.05,
    )
    ty_mats["ty_armor_carbon"] = make_sc_4k_panel_material(
        "HALCYON_V6_armor_carbon_4k",
        "sc_hull_panel_dark_4k",
        tint=(0.30, 0.33, 0.38),
        uv_scale=0.36,
        rough_min=0.68,
        rough_max=0.86,
        metallic_scale=0.60,
        metallic_bias=0.02,
        specular=0.22,
        normal_strength=1.10,
        ao_strength=0.62,
        edge_wear=0.12,
        micro_bump=0.07,
    )
    # Grounded dark tactical cockpit & engine deck plating (rich military contrast against glowing MFDs!)
    ty_mats["ty_floor_deck_tile"] = make_sc_4k_panel_material(
        "HALCYON_V6_deck_tile_4k",
        "sc_hull_panel_dark_4k",
        tint=(0.56, 0.60, 0.65),
        uv_scale=0.45,
        rough_min=0.62,
        rough_max=0.80,
        metallic_scale=0.65,
        metallic_bias=0.05,
        specular=0.24,
        normal_strength=0.90,
        ao_strength=0.56,
        edge_wear=0.14,
        micro_bump=0.06,
    )
    ty_mats["ty_canopy_glass"] = make_smoked_military_canopy_glass("HALCYON_V6_canopy_glass")

    for k in ("ty_hull_gunmetal", "ty_hull_ceramic_white", "ty_hull_slate", "ty_hull_accent_amber", "ty_armor_carbon"):
        _tune_material_ao_distance(ty_mats[k], 0.72)

    ty_mats = build_halcyon_v6_registry_material(ty_mats)
    sc_mats = build_sc_exterior_materials()
    # Harmonize sc_ext_armor_light slightly cooler/darker to match Polaris military titanium-slate seamlessly
    sc_mats["sc_ext_armor_light"] = make_sc_4k_panel_material(
        "sc_ext_armor_light",
        "sc_hull_panel_light_4k",
        tint=(0.74, 0.78, 0.83),
        uv_scale=0.34,
        rough_min=0.56,
        rough_max=0.78,
        metallic_scale=0.90,
        metallic_bias=0.04,
        specular=0.28,
        normal_strength=1.10,
        ao_strength=0.52,
        edge_wear=0.16,
        micro_bump=0.06,
    )
    enforce_and_audit_zero_clearcoat()
    return ty_mats, sc_mats


# ---------------------------------------------------------------------------
# Instancing + Flush/Recessed Non-Uniform Z Surface Mounting Engine
# ---------------------------------------------------------------------------
def _spawn_ty_kit(
    scene: bpy.types.Scene,
    kit_cache: dict[str, bpy.types.Mesh],
    mats: dict[str, bpy.types.Material],
    part_id: str,
    pos: tuple[float, float, float],
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float | tuple[float, float, float] = 1.0,
    name: str | None = None,
    out_list: list[bpy.types.Object] | None = None,
) -> bpy.types.Object:
    mesh = kit_cache.get(part_id)
    if mesh is None:
        tmp_obj, _ = build_ty_part(part_id, mats=mats)
        mesh = tmp_obj.data
        mesh.use_fake_user = True
        bpy.data.objects.remove(tmp_obj, do_unlink=True)
        kit_cache[part_id] = mesh
    obj = bpy.data.objects.new(name or part_id, mesh)
    scene.collection.objects.link(obj)
    obj.location = Vector(pos)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    if isinstance(scale, (int, float)):
        obj.scale = (float(scale), float(scale), float(scale))
    else:
        obj.scale = tuple(float(s) for s in scale)
    if out_list is not None:
        out_list.append(obj)
    return obj


def _get_sc_ext_mesh(
    sc_cache: dict[str, bpy.types.Mesh],
    sc_mats: dict[str, bpy.types.Material],
    part_id: str,
) -> bpy.types.Mesh:
    mesh = sc_cache.get(part_id)
    if mesh is None:
        tmp_obj, _ = build_sc_ext_part(part_id, mats=sc_mats)
        mesh = tmp_obj.data
        mesh.use_fake_user = True
        bpy.data.objects.remove(tmp_obj, do_unlink=True)
        sc_cache[part_id] = mesh
    return mesh


def _snap_sc_ext_on_bvh(
    scene: bpy.types.Scene,
    bvh: BVHTree,
    sc_cache: dict[str, bpy.types.Mesh],
    sc_mats: dict[str, bpy.types.Material],
    part_id: str,
    ray_origin: tuple[float, float, float],
    ray_dir: tuple[float, float, float],
    scale: float = 1.0,
    z_ratio: float = 0.42,
    fwd_hint: tuple[float, float, float] = (1.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
    embed: float = 0.045,
    name: str | None = None,
    out_list: list[bpy.types.Object] | None = None,
) -> bpy.types.Object | None:
    """Casts ray onto hull BVH and mounts a FLUSH or RECESSED `sc_ext_*` assembly with
    compressed Z-relief (`scale_z = scale * z_ratio`) and clean inward flush embed —
    eliminating chunky raised blocks while preserving crisp 3D recessed pockets & bevels!"""
    ro = Vector(ray_origin)
    rd = Vector(ray_dir).normalized()
    hit_loc, hit_norm, _face_idx, _dist = bvh.ray_cast(ro, rd)
    if hit_loc is None or hit_norm is None:
        print(f"[halcyon_v6] WARN: BVH snap miss for {name or part_id} from {ray_origin} dir {ray_dir}", flush=True)
        return None

    n = hit_norm.normalized()
    if n.dot(rd) > 0.0:
        n = -n

    fh = Vector(fwd_hint)
    x_tan = fh - n * fh.dot(n)
    if x_tan.length < 1e-4:
        alt = Vector((0.0, 1.0, 0.0)) if abs(n.y) < 0.8 else Vector((1.0, 0.0, 0.0))
        x_tan = alt - n * alt.dot(n)
    x_tan.normalize()
    y_tan = n.cross(x_tan).normalized()
    x_tan = y_tan.cross(n).normalized()

    rot_m = Matrix((
        (x_tan.x, y_tan.x, n.x),
        (x_tan.y, y_tan.y, n.y),
        (x_tan.z, y_tan.z, n.z),
    ))
    if abs(yaw_deg) > 1e-4:
        rot_m = rot_m @ Matrix.Rotation(math.radians(yaw_deg), 3, "Z")

    mesh = _get_sc_ext_mesh(sc_cache, sc_mats, part_id)
    obj = bpy.data.objects.new(name or part_id, mesh)
    scene.collection.objects.link(obj)
    scale_z = scale * z_ratio
    obj.location = hit_loc - n * (embed * scale)
    obj.rotation_euler = rot_m.to_euler("XYZ")
    obj.scale = (scale, scale, scale_z)
    if out_list is not None:
        out_list.append(obj)
    return obj


# ---------------------------------------------------------------------------
# Automated Pilot Sightline Audit (Ray-Casts Forward Cone vs Non-Glass Meshes!)
# ---------------------------------------------------------------------------
def audit_pilot_sightline(
    objs: list[bpy.types.Object],
    eye_pos: tuple[float, float, float],
    az_range_deg: tuple[float, float] = (-20.0, 20.0),
    el_range_deg: tuple[float, float] = (-6.0, 14.0),
    min_clear_dist: float = 12.0,
) -> dict[str, Any]:
    """Verifies pilot forward & downward sight cone is 100% free of opaque struts, hull or consoles."""
    dg = bpy.context.evaluated_depsgraph_get()
    opaque_bvhs: list[tuple[str, BVHTree, Matrix, Matrix]] = []
    for ob in objs:
        if ob.type != "MESH" or ob.data is None:
            continue
        me = ob.data
        glass_slots = {
            i for i, m in enumerate(me.materials)
            if m is not None and ("glass" in m.name.lower() or "canopy" in m.name.lower())
        }
        eval_ob = ob.evaluated_get(dg)
        eval_me = eval_ob.to_mesh()
        verts = [v.co.copy() for v in eval_me.vertices]
        polys = [
            tuple(p.vertices) for p in eval_me.polygons
            if p.material_index not in glass_slots
        ]
        eval_ob.to_mesh_clear()
        if polys:
            bvh = BVHTree.FromPolygons(verts, polys)
            mw = ob.matrix_world.copy()
            opaque_bvhs.append((ob.name, bvh, mw, mw.inverted()))

    origin = Vector(eye_pos)
    az_steps = 9
    el_steps = 7
    total_rays = 0
    blocked_rays = 0
    blockers: dict[str, int] = {}

    for ia in range(az_steps):
        az = math.radians(az_range_deg[0] + (az_range_deg[1] - az_range_deg[0]) * ia / max(1, az_steps - 1))
        for ie in range(el_steps):
            el = math.radians(el_range_deg[0] + (el_range_deg[1] - el_range_deg[0]) * ie / max(1, el_steps - 1))
            d_world = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))).normalized()
            total_rays += 1
            hit_name = None
            hit_dist = 1e9
            for nm, bvh, mw, inv in opaque_bvhs:
                lo = inv @ origin
                ld = (inv.to_3x3() @ d_world).normalized()
                hl, _hn, _fi, hd = bvh.ray_cast(lo + ld * 0.35, ld, min_clear_dist)
                if hl is not None:
                    wdist = ((mw @ hl) - origin).length
                    if 0.35 < wdist < min_clear_dist and wdist < hit_dist:
                        hit_dist = wdist
                        hit_name = nm
            if hit_name is not None:
                blocked_rays += 1
                blockers[hit_name] = blockers.get(hit_name, 0) + 1

    clear_pct = round(100.0 * (total_rays - blocked_rays) / max(1, total_rays), 2)
    return {
        "eye_pos": list(eye_pos),
        "azimuth_deg": list(az_range_deg),
        "elevation_deg": list(el_range_deg),
        "total_rays": total_rays,
        "blocked_rays": blocked_rays,
        "unobstructed_pct": clear_pct,
        "pass_100pct_clear": blocked_rays == 0,
        "blockers": blockers,
    }


# ---------------------------------------------------------------------------
# Halcyon V6 Exterior Hull: Broad Curved-Upper w/ GENUINE RECESSED SPLIT-ARMOR
# MECHANICAL CHANNELS + Tucked Underbelly + SLEEK 5-SEAT CORVETTE COCKPIT PROW!
# ---------------------------------------------------------------------------
def _build_halcyon_v6_exterior_hull(mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Sculpts Halcyon V6's Polaris-grade corvette hull with genuine recessed 3D armor channels:
      - Inner structural dark C-arch (`upper_stations`) sits `0.26 m` BELOW the outer curved
        carapace armor shells (`_curved_shoulder_shell`).
      - Outer curved carapace bays are purposefully SPLIT along a mid-shoulder recessed mechanical
        channel (`u in [0.46 .. 0.66]` left open on mid & aft bays, PLUS recessed longitudinal
        dorsal spine troughs!) so exposed 3D Warren spaceframe trusses, pipe trenches & amber
        cooling slits drop GENUINELY BELOW the surrounding outer armor surface — zero stuck-on blocks!
      - Seamless forward fairing collars bridge the curved carapace directly into the sleek
        monotonically tapering 5-seat armored cockpit prow!
    """
    slots = list(TY_SLOTS) + ["ty_ship_registry"]
    b = ShipKitBuilder("halcyon_v6_hull_exterior", slots=slots)

    # ==================================================================
    # 1. BROAD COMPOUND-CURVED VAULTED UPPER HULL CARAPACE (X = -21.8 .. +15.0)
    # ==================================================================
    upper_stations = [
        (-21.8,  9.20, 6.50, 2.55, 5.20, 6.20, 5.45),
        (-18.5, 10.25, 7.05, 2.40, 5.45, 6.22, 5.45),
        (-14.0, 10.70, 7.42, 2.35, 5.45, 6.25, 5.45),
        (-8.5,  10.85, 7.62, 2.35, 5.45, 6.25, 5.45),
        (-2.0,  10.75, 7.65, 2.35, 5.45, 6.25, 5.45),
        (+3.5,  10.05, 7.45, 2.38, 5.30, 6.20, 5.30),
        (+8.0,   8.40, 6.96, 2.44, 4.75, 6.08, 4.55),
        (+12.0,  6.55, 6.40, 2.52, 4.00, 5.90, 3.65),
        (+15.0,  5.15, 5.88, 2.58, 3.45, 5.66, 3.30),
    ]

    def _upper_c_arch_ring(st: tuple[float, ...]) -> list[tuple[float, float, float]]:
        x, ym, zc, zb, y_tuck, z_ic, y_in = st
        outer = [
            (x, -y_tuck,        zb),
            (x, -ym * 0.86,     zb + 0.30),
            (x, -ym * 1.00,     zb + 1.32),
            (x, -ym * 0.96,     zb + 2.45),
            (x, -ym * 0.78,     zc - 1.02),
            (x, -ym * 0.44,     zc - 0.22),
            (x,  0.0,           zc + 0.14),
            (x, +ym * 0.44,     zc - 0.22),
            (x, +ym * 0.78,     zc - 1.02),
            (x, +ym * 0.96,     zb + 2.45),
            (x, +ym * 1.00,     zb + 1.32),
            (x, +ym * 0.86,     zb + 0.30),
            (x, +y_tuck,        zb),
        ]
        inner = [
            (x, +y_in,          zb + 0.15),
            (x, +y_in,          z_ic),
            (x,  0.0,           z_ic + 0.08),
            (x, -y_in,          z_ic),
            (x, -y_in,          zb + 0.15),
        ]
        return outer + inner

    # Inner dark armored sub-hull structure (forms the GENUINE recessed floor of every cutout bay!)
    b.loft_sections(
        [_upper_c_arch_ring(st) for st in upper_stations],
        mat="ty_armor_carbon",
        bucket="heavy",
        cap_start=True,
        cap_end=True,
    )

    def _interp_upper(x_val: float) -> tuple[float, float, float, float]:
        for i in range(len(upper_stations) - 1):
            a, c = upper_stations[i], upper_stations[i + 1]
            if a[0] <= x_val <= c[0]:
                t = (x_val - a[0]) / max(1e-5, c[0] - a[0])
                return (
                    x_val,
                    a[1] + (c[1] - a[1]) * t,
                    a[2] + (c[2] - a[2]) * t,
                    a[3] + (c[3] - a[3]) * t,
                )
        s = upper_stations[0] if x_val < upper_stations[0][0] else upper_stations[-1]
        return (x_val, s[1], s[2], s[3])

    def _curved_shoulder_band(
        x_list: list[tuple[float, float, float, float]],
        side: float,
        u0: float = 0.0,
        u1: float = 1.0,
        t_off: float = 0.26,
        thick: float = 0.24,
        mat: str = "ty_hull_ceramic_white",
    ) -> None:
        """Builds a compound-curved armor carapace band over arc fraction [u0..u1].
        Splitting [0.0..0.44] (lower flank armor) and [0.68..1.00] (upper crown armor) leaves a
        GENUINE 0.26m-deep recessed structural channel in [0.44..0.68] for flush/recessed 3D trusses!"""
        secs = []
        n_arc = 7
        for x, ym, zc, zb in x_list:
            z0 = zb + 1.56
            zh = (zc + 0.08) - z0
            y_outer_base = ym * 0.995 + t_off
            y_crown = ym * 0.18 + t_off * 0.5
            pts_out = []
            pts_in = []
            for k in range(n_arc):
                u = u0 + (u1 - u0) * k / (n_arc - 1)
                ang = u * (math.pi * 0.48)
                cy = math.pow(max(0.0, math.cos(ang)), 0.86)
                sz = math.pow(max(0.0, math.sin(ang)), 0.88)
                yy = y_crown + (y_outer_base - y_crown) * cy
                zz = z0 + zh * sz
                ny = max(0.15, cy)
                nz = max(0.15, sz)
                nlen = math.hypot(ny, nz)
                ny, nz = ny / nlen, nz / nlen
                pts_out.append((x, side * yy, zz))
                pts_in.append((x, side * (yy - ny * thick), zz - nz * thick))
            ring = pts_out + list(reversed(pts_in))
            secs.append(ring if side > 0 else list(reversed(ring)))
        b.loft_sections(secs, mat=mat, bucket="plate", cap_start=True, cap_end=True)

    # 5 segmented overlapping carapace bays — mid & aft bays purposefully SPLIT with a genuine
    # recessed 0.26m-deep structural cutout pocket along mid-shoulder (`u in [0.43..0.67]`)!
    bay_specs = [
        # (x0, x1, mat_lower, mat_upper, split_channel)
        (-20.8, -13.6, "ty_hull_slate",         "ty_hull_slate",         False),
        (-13.1,  -5.2, "ty_hull_ceramic_white", "ty_hull_slate",         True),   # Recessed aft truss pocket!
        ( -4.7,  +3.2, "ty_hull_ceramic_white", "ty_hull_ceramic_white", True),   # Recessed mid cooling/truss pocket!
        ( +3.7, +10.2, "ty_hull_ceramic_white", "ty_hull_slate",         False),
        (+10.7, +15.1, "ty_hull_slate",         "ty_hull_gunmetal",      False),  # Seamless shoulder taper into cockpit!
    ]
    for side in (-1.0, 1.0):
        for x0, x1, m_lo, m_hi, has_channel in bay_specs:
            xs = [x0 + (x1 - x0) * k / 4.0 for k in range(5)]
            pts = [_interp_upper(xx) for xx in xs]
            if has_channel:
                # Lower cheek armor slab [0.00..0.42] + Upper crown armor slab [0.68..1.00]
                # framing a genuine recessed 0.26m-deep mechanical cutout bay in between!
                _curved_shoulder_band(pts, side, u0=0.00, u1=0.42, t_off=0.26, thick=0.24, mat=m_lo)
                _curved_shoulder_band(pts, side, u0=0.68, u1=1.00, t_off=0.26, thick=0.24, mat=m_hi)
            else:
                _curved_shoulder_band(pts, side, u0=0.00, u1=1.00, t_off=0.24, thick=0.24, mat=m_lo)

        # Sweeping Lower Overhang Curved Chine Skirt hugging the 2:1 undercut
        skirt_xs = [-21.0, -16.0, -10.0, -3.5, +2.5, +8.0, +12.2, +15.0]
        skirt_secs = []
        for xx in skirt_xs:
            _, ym, _, zb = _interp_upper(xx)
            ring = [
                (xx, side * (ym * 0.85), zb + 0.16),
                (xx, side * (ym * 1.03), zb + 1.32),
                (xx, side * (ym * 1.01), zb + 1.66),
                (xx, side * (ym * 0.84), zb + 0.48),
            ]
            skirt_secs.append(ring if side > 0 else list(reversed(ring)))
        b.loft_sections(skirt_secs, mat="ty_hull_slate", bucket="heavy")

        # Muted Polaris Tactical Steel-Blue Beltline Squadron Band along flank chine
        stripe_secs = []
        for xx in [-18.5, -11.0, -3.0, +4.0, +10.2, +14.8]:
            _, ym, _, zb = _interp_upper(xx)
            ring = [
                (xx, side * (ym * 1.018), zb + 1.50),
                (xx, side * (ym * 1.042), zb + 1.56),
                (xx, side * (ym * 1.028), zb + 1.88),
                (xx, side * (ym * 1.000), zb + 1.84),
            ]
            stripe_secs.append(ring if side > 0 else list(reversed(ring)))
        b.loft_sections(stripe_secs, mat="ty_hull_accent_amber", bucket="fine")

        # Recessed Armored Upper-Deck Porthole Slit Windows
        for wx in (-7.2, -4.6, -2.0, +0.6, +3.2, +5.8):
            _, ym, _, zb = _interp_upper(wx)
            _, ym_f, _, _ = _interp_upper(wx + 0.5)
            _, ym_b, _, _ = _interp_upper(wx - 0.5)
            yaw = side * math.atan2(ym_f - ym_b, 1.0)
            wy = side * (ym * 0.962 + 0.24)
            wz = zb + 2.38
            b.push_tr((wx, wy, wz), (side * math.radians(-18.0), 0.0, yaw))
            b.chamfer_box((0.0, 0.0, 0.0), (1.30, 0.20, 0.58), cut=0.07, mat="ty_int_frame_dark", bucket="mech")
            b.box((0.0, side * 0.05, 0.0), (1.04, 0.14, 0.36), "ty_armor_carbon", bucket="fine")
            b.box((0.0, side * 0.08, 0.0), (0.94, 0.04, 0.24), "ty_emi_warm", bucket="raw")
            b.box((0.0, side * 0.11, 0.0), (1.00, 0.02, 0.32), "ty_canopy_glass", bucket="raw")
            b.box((0.0, side * 0.12, 0.0), (0.06, 0.04, 0.34), "ty_titanium_bare", bucket="fine")
            b.pop_xform()

        # Weathered Matte Hull Registry Stencil ("HALCYON // KF-207") flush on flank
        b._atlas_quad(
            center=(-1.0, side * 11.02, 4.18),
            width=4.6,
            height=1.15,
            mat="ty_ship_registry",
            uv_rect=(0.0, 0.0, 1.0, 1.0),
            facing="+Y" if side > 0 else "-Y",
            tilt_x=side * math.radians(-18.5),
            yaw_z=0.0,
            roll_y=0.0,
        )

        # Exposed Structural Armored Rib Collars bridging cleanly between segmented carapace bays
        for rx in (-13.35, -4.95, +3.45, +10.45):
            _, ym, zc, zb = _interp_upper(rx)
            rib_pts = [
                (rx, side * (ym * 0.99 + 0.12), zb + 1.50),
                (rx, side * (ym * 0.95 + 0.12), zb + 2.60),
                (rx, side * (ym * 0.77 + 0.12), zc - 0.94),
                (rx, side * (ym * 0.43 + 0.10), zc - 0.12),
                (rx, side * (ym * 0.18 + 0.08), zc + 0.10),
            ]
            for k in range(len(rib_pts) - 1):
                b.beam(rib_pts[k], rib_pts[k + 1], 0.36, 0.26, "ty_hull_gunmetal", bucket="mech")

    # ==================================================================
    # 2. SCULPTED CONTINUOUS DORSAL SPINE WITH RECESSED CENTRAL TRENCHES!
    #    Two parallel dorsal spine rails frame a genuine recessed dark mechanical channel along Y=0!
    # ==================================================================
    spine_stations = [
        (-20.4, 2.35, 6.72, 7.42),
        (-14.5, 2.85, 7.28, 8.08),
        (-7.5,  2.95, 7.50, 8.32),
        (-1.2,  2.85, 7.52, 8.36),
        (+4.8,  2.40, 7.24, 8.00),
        (+9.8,  1.95, 6.66, 7.22),
        (+14.6, 1.55, 5.86, 6.26),
        (+18.2, 1.25, 5.44, 5.74),
    ]
    spine_secs = [
        [(x, -hw, zb), (x, +hw, zb), (x, +hw * 0.66, zt), (x, 0.0, zt + 0.10), (x, -hw * 0.66, zt)]
        for x, hw, zb, zt in spine_stations
    ]
    b.loft_sections(spine_secs, mat="ty_hull_gunmetal", bucket="heavy")

    # Flanking Raised Dorsal Armor Coaming Rails forming genuine recessed 0.22m-deep centerline channels
    # ahead of and behind the dorsal turret (so spine pipe/cooling trenches sit FLUSH inside the spine!)
    for side in (-1.0, 1.0):
        for dx, dl, dz, pitch in ((-11.2, 11.4, 8.16, -2.2), (+7.2, 10.6, 7.48, 8.2)):
            b.chamfer_box(
                (dx, side * 1.15, dz),
                (dl, 0.72, 0.26),
                cut=0.10,
                mat="ty_hull_slate",
                bucket="plate",
                rot=(0.0, math.radians(pitch), 0.0),
            )
    # Dorsal Super-Firing Turret Sunken Octagonal Barbette Collar (X = -2.2, Z = +8.36 m)
    b.ring((-2.2, 0.0, 8.38), 2.55, 1.72, 0.44, "ty_hull_gunmetal", segs=8, bucket="heavy")
    b.ring((-2.2, 0.0, 8.60), 2.25, 1.78, 0.14, "ty_titanium_bare", segs=16, bucket="mech")

    # Twin Recessed Aft Dorsal Heat-Sink Thermal Radiator Channels
    for side in (-1.0, 1.0):
        b.chamfer_box(
            (-16.5, side * 4.35, 7.22),
            (7.6, 2.55, 0.42),
            cut=0.18,
            mat="ty_armor_carbon",
            bucket="heavy",
            rot=(side * math.radians(10.0), math.radians(-5.5), 0.0),
        )
        b.box((-16.5, side * 3.05, 7.45), (7.4, 0.24, 0.34), "ty_hull_slate", bucket="plate",
              rot=(0.0, math.radians(-5.5), 0.0))
        b.box((-16.5, side * 5.65, 7.05), (7.4, 0.24, 0.34), "ty_hull_slate", bucket="plate",
              rot=(0.0, math.radians(-5.5), 0.0))

    # ==================================================================
    # 3. SLEEK INTEGRATED 5-SEAT ARMORED CORVETTE COCKPIT PROW & WEDGE NOSE!
    #    (X = +14.8 .. +26.8 m — MONOTONICALLY TAPERING, LOW-PROFILE, ZERO TURTLE HEAD!)
    # ==================================================================
    prow_lower_stations = [
        (14.8,  5.15, 4.18, 3.40, 2.56, 3.55, 4.10),
        (17.2,  4.35, 3.45, 2.80, 2.48, 3.48, 4.04),
        (19.6,  3.52, 2.65, 2.15, 2.50, 3.44, 4.00),
        (21.6,  2.78, 1.98, 1.60, 2.60, 3.40, 3.96),
        (22.55, 2.38, 1.48, 1.32, 2.68, 3.38, 3.94),
    ]
    prow_lower_rings = []
    for x, yc, ys, yb, zb, zc, zs in prow_lower_stations:
        prow_lower_rings.append([
            (x, -yb, zb),
            (x, +yb, zb),
            (x, +yc, zc),
            (x, +ys, zs - 0.08),
            (x, +ys * 0.90, 3.12),
            (x, -ys * 0.90, 3.12),
            (x, -ys, zs - 0.08),
            (x, -yc, zc),
        ])
    b.loft_sections(prow_lower_rings, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

    # Solid Tapered Armored Nose Glacis Beak ahead of windshield (X = +22.35 .. +26.80 m)
    # Recessed center sensor bay channel framed by sleek left/right nose glacis plates so nose AESA
    # sits FLUSH BELOW pilot's -6 deg downward sightline!
    nose_beak_stations = [
        (22.35, 1.35, 2.44, 1.52, 2.66, 3.38, 3.86),
        (23.80, 1.08, 1.92, 1.24, 2.82, 3.36, 3.70),
        (25.35, 0.76, 1.32, 0.88, 2.98, 3.34, 3.55),
        (26.80, 0.44, 0.78, 0.52, 3.14, 3.32, 3.42),
    ]
    nose_beak_rings = [
        [
            (x, -yb, zb),
            (x, +yb, zb),
            (x, +yc, zc),
            (x, +yt, zt),
            (x,  0.0, zt + 0.03),
            (x, -yt, zt),
            (x, -yc, zc),
        ]
        for x, yb, yc, yt, zb, zc, zt in nose_beak_stations
    ]
    b.loft_sections(nose_beak_rings, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

    # Flanking stepped nose glacis plates leaving a genuine recessed central AESA bay!
    for side in (-1.0, 1.0):
        n_plate = [
            [(22.55, side * 0.62, 3.86), (22.55, side * 1.44, 3.84), (22.55, side * 1.32, 3.96), (22.55, side * 0.66, 3.98)],
            [(24.60, side * 0.50, 3.64), (24.60, side * 1.06, 3.62), (24.60, side * 0.96, 3.74), (24.60, side * 0.54, 3.76)],
            [(26.55, side * 0.24, 3.45), (26.55, side * 0.56, 3.44), (26.55, side * 0.48, 3.52), (26.55, side * 0.28, 3.53)],
        ]
        if side < 0:
            n_plate = [list(reversed(s)) for s in n_plate]
        b.loft_sections(n_plate, mat="ty_hull_ceramic_white", bucket="plate")

    b.chamfer_box((26.78, 0.0, 3.30), (0.28, 0.90, 0.22), cut=0.05, mat="ty_armor_carbon", bucket="mech")
    for sy in (-1.0, 1.0):
        b.box((26.86, sy * 0.30, 3.30), (0.08, 0.18, 0.07), "ty_emi_warm", bucket="raw")
        cheek_secs = [
            [(14.8, sy * 4.20, 3.95), (14.8, sy * 5.26, 3.52), (14.8, sy * 5.02, 4.35), (14.8, sy * 3.96, 4.45)],
            [(18.2, sy * 3.12, 3.92), (18.2, sy * 4.08, 3.46), (18.2, sy * 3.85, 4.18), (18.2, sy * 2.98, 4.26)],
            [(21.5, sy * 2.02, 3.86), (21.5, sy * 2.86, 3.42), (21.5, sy * 2.66, 3.98), (21.5, sy * 1.92, 4.04)],
            [(25.6, sy * 0.88, 3.56), (25.6, sy * 1.26, 3.32), (25.6, sy * 1.14, 3.58), (25.6, sy * 0.82, 3.62)],
        ]
        if sy < 0:
            cheek_secs = [list(reversed(s)) for s in cheek_secs]
        b.loft_sections(cheek_secs, mat="ty_hull_slate", bucket="plate")

        b_stripe = [
            [(14.8, sy * 5.14, 3.64), (14.8, sy * 5.30, 3.70), (14.8, sy * 5.24, 3.96), (14.8, sy * 5.06, 3.92)],
            [(19.8, sy * 3.50, 3.52), (19.8, sy * 3.64, 3.56), (19.8, sy * 3.58, 3.78), (19.8, sy * 3.44, 3.74)],
            [(25.8, sy * 1.18, 3.36), (25.8, sy * 1.28, 3.40), (25.8, sy * 1.22, 3.52), (25.8, sy * 1.12, 3.48)],
        ]
        if sy < 0:
            b_stripe = [list(reversed(s)) for s in b_stripe]
        b.loft_sections(b_stripe, mat="ty_hull_accent_amber", bucket="fine")

    for cx, cw, cz in ((17.2, 4.2, 2.44), (20.4, 3.0, 2.52), (23.4, 1.9, 2.74)):
        b.chamfer_box((cx, 0.0, cz), (2.2, cw, 0.18), cut=0.18, mat="ty_armor_carbon", bucket="plate")

    # Sleek Low-Profile Tapered Cockpit Roof Hood + Seamless Shoulder Transition Collar (ZERO notch gap!)
    croof_stations = [
        (14.50, 4.25, 2.85, 5.56, 5.96),
        (16.60, 3.38, 2.28, 5.46, 5.80),
        (18.50, 2.62, 1.75, 5.34, 5.66),
        (20.10, 1.95, 1.32, 5.24, 5.48),
        (21.05, 1.30, 0.92, 5.18, 5.36),
    ]
    croof_secs = [
        [
            (x, -yo, zb),
            (x, +yo, zb),
            (x, +yo * 0.88, zt - 0.16),
            (x, +yt * 0.65, zt),
            (x,  0.0, zt + 0.08),
            (x, -yt * 0.65, zt),
            (x, -yo * 0.88, zt - 0.16),
        ]
        for x, yo, yt, zb, zt in croof_stations
    ]
    b.loft_sections(croof_secs, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

    ccap_secs = [
        [
            (x, -yt * 0.68, zt - 0.02),
            (x, +yt * 0.68, zt - 0.02),
            (x, +yt * 0.50, zt + 0.14),
            (x,  0.0, zt + 0.19),
            (x, -yt * 0.50, zt + 0.14),
        ]
        for x, _, yt, _, zt in croof_stations[:-1]
    ]
    b.loft_sections(ccap_secs, mat="ty_hull_ceramic_white", bucket="plate")

    # Seamless Armored Shoulder Cowl Collar sealing aft cockpit cheeks into curved carapace!
    for side in (-1.0, 1.0):
        sh_secs = [
            [(14.4, side * 3.20, 3.88), (14.4, side * 5.15, 3.88), (14.4, side * 4.42, 5.68), (14.4, side * 3.05, 5.68)],
            [(16.4, side * 3.08, 4.02), (16.4, side * 4.00, 4.02), (16.4, side * 3.40, 5.48), (16.4, side * 2.86, 5.48)],
        ]
        if side < 0:
            sh_secs = [list(reversed(s)) for s in sh_secs]
        b.loft_sections(sh_secs, mat="ty_hull_slate", bucket="heavy")

    # Raked 5-Pane Smoked Armored Corvette Canopy Windshield (100% UNOBSTRUCTED 2.5m Center Pane!)
    sill_pts = [
        (16.25, +3.30, 4.10),
        (18.70, +2.68, 4.04),
        (21.15, +1.96, 3.96),
        (22.45, +1.25, 3.92),
        (22.45, -1.25, 3.92),
        (21.15, -1.96, 3.96),
        (18.70, -2.68, 4.04),
        (16.25, -3.30, 4.10),
    ]
    brow_pts = [
        (16.25, +3.02, 5.46),
        (18.35, +2.44, 5.36),
        (20.10, +1.76, 5.26),
        (20.92, +1.18, 5.18),
        (20.92, -1.18, 5.18),
        (20.10, -1.76, 5.26),
        (18.35, -2.44, 5.36),
        (16.25, -3.02, 5.46),
    ]

    for i in range(len(sill_pts) - 1):
        p0, p1 = sill_pts[i], sill_pts[i + 1]
        q0, q1 = brow_pts[i], brow_pts[i + 1]
        sm = ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5)
        qm = ((q0[0] + q1[0]) * 0.5, (q0[1] + q1[1]) * 0.5)
        zs = (p0[2] + p1[2]) * 0.5
        zb = (q0[2] + q1[2]) * 0.5
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        slen = math.hypot(dx, dy)
        sang = math.atan2(dy, dx)

        ph = zs - 3.12
        b.chamfer_box(
            (sm[0], sm[1], 3.12 + ph * 0.5),
            (slen + 0.14, 0.30, ph),
            cut=0.04,
            mat="ty_int_frame_dark",
            bucket="heavy",
            rot=(0.0, 0.0, sang),
        )
        b.box((sm[0], sm[1], zs), (slen + 0.16, 0.34, 0.10), "ty_hull_gunmetal", bucket="mech", rot=(0.0, 0.0, sang))
        b.box((qm[0], qm[1], zb + 0.05), (slen + 0.16, 0.32, 0.14), "ty_hull_gunmetal", bucket="mech", rot=(0.0, 0.0, sang))

        g_bm = b._bm("raw")
        v0 = g_bm.verts.new(Vector(p0))
        v1 = g_bm.verts.new(Vector(p1))
        v2 = g_bm.verts.new(Vector(q1))
        v3 = g_bm.verts.new(Vector(q0))
        try:
            f = g_bm.faces.new([v0, v1, v2, v3])
            f.material_index = b.slot_idx["ty_canopy_glass"]
        except ValueError:
            pass

    for idx, (p, q) in enumerate(zip(sill_pts, brow_pts)):
        w_m = 0.11 if idx in (3, 4) else (0.15 if idx in (2, 5) else 0.22)
        b.beam((p[0], p[1], p[2] - 0.04), (q[0], q[1], q[2] + 0.06), w_m, 0.20, "ty_int_frame_dark", bucket="heavy")
        b.beam((p[0], p[1], p[2] - 0.02), (q[0], q[1], q[2] + 0.04), w_m * 0.42, 0.23, "ty_titanium_bare", bucket="mech")

    cockpit_floor_poly = [
        (14.80, -3.50), (17.20, -3.05), (19.60, -2.38), (21.60, -1.72), (22.30, -1.22),
        (22.30, +1.22), (21.60, +1.72), (19.60, +2.38), (17.20, +3.05), (14.80, +3.50),
    ]
    b.extrude_poly(cockpit_floor_poly, 0.16, axis="Z", center=(0.0, 0.0, 3.10), mat="ty_floor_deck_tile", bucket="heavy")
    for rx, rw, rz in ((16.2, 5.6, 5.44), (17.9, 4.6, 5.36), (19.5, 3.5, 5.26)):
        b.box((rx, 0.0, rz), (0.20, rw, 0.12), "ty_int_frame_dark", bucket="mech")
        b.box((rx + 0.14, 0.0, rz - 0.04), (0.05, rw * 0.68, 0.03), "ty_emi_warm", bucket="raw")

    # ==================================================================
    # 4. DISTINCTLY SMALLER, TUCKED-IN INDUSTRIAL UNDERBELLY KEEL (PRESERVED!)
    # ==================================================================
    for side in (-1.0, 1.0):
        u_flank = [
            (-16.8, 4.30, 4.95, 4.65, -0.35, 0.65, 2.55),
            (-13.8, 4.85, 5.55, 5.35, -1.35, 0.45, 2.55),
            (-6.0,  5.18, 5.68, 5.48, -1.55, 0.45, 2.55),
            (+3.0,  5.18, 5.65, 5.45, -1.55, 0.45, 2.55),
            (+8.5,  3.85, 5.25, 5.00, -1.35, 0.55, 2.55),
        ]
        uf_secs = []
        for x, y_in, y_out, y_top, zb, zm, zt in u_flank:
            pts = [
                (x, side * y_in,  zb),
                (x, side * y_out, zm),
                (x, side * y_top, zt),
                (x, side * y_in,  zt),
            ]
            uf_secs.append(pts if side > 0 else list(reversed(pts)))
        b.loft_sections(uf_secs, mat="ty_hull_gunmetal", bucket="heavy")

        for rx in (-12.5, -9.8, -7.1, -4.4, -1.7, +1.0, +3.7, +6.4):
            b.chamfer_box((rx, side * 5.62, 0.65), (0.34, 0.32, 3.35), cut=0.06, mat="ty_int_frame_dark", bucket="mech")
        b.tube((-12.5, side * 5.66, 1.95), (+7.5, side * 5.45, 1.95), 0.14, "ty_hull_slate", segs=12)
        b.tube((-12.5, side * 5.68, 1.55), (+7.5, side * 5.48, 1.55), 0.08, "ty_titanium_bare", segs=10)
        b.tube((-12.5, side * 5.66, 1.22), (+7.5, side * 5.46, 1.22), 0.065, "ty_pipe_power_amber", segs=10)

        for tx in (-11.0, -6.5, -2.0, +2.5):
            b.beam((tx, side * 5.50, 1.20), (tx, side * 8.65, 2.48), 0.28, 0.24, "ty_int_frame_dark", bucket="mech")
            b.beam((tx + 0.55, side * 5.50, 2.38), (tx + 0.55, side * 8.10, 2.52), 0.18, 0.18, "ty_titanium_bare", bucket="fine")

        spon_secs = [
            [(-14.2, side * 5.2, -1.25), (-14.2, side * 7.6, -1.20), (-14.2, side * 7.2, -0.25), (-14.2, side * 5.2, -0.15)],
            [(-12.2, side * 5.3, -1.48), (-12.2, side * 8.3, -1.36), (-12.2, side * 7.9, -0.18), (-12.2, side * 5.3, -0.04)],
            [(-4.5,  side * 5.3, -1.48), (-4.5,  side * 8.3, -1.36), (-4.5,  side * 7.9, -0.18), (-4.5,  side * 5.3, -0.04)],
            [(-2.2,  side * 5.2, -1.25), (-2.2,  side * 7.2, -1.18), (-2.2,  side * 6.8, -0.30), (-2.2,  side * 5.2, -0.18)],
        ]
        if side < 0:
            spon_secs = [list(reversed(s)) for s in spon_secs]
        b.loft_sections(spon_secs, mat="ty_hull_slate", bucket="heavy")
        b.chamfer_box((-8.3, side * 6.85, -0.08), (8.6, 2.15, 0.18), cut=0.18, mat="ty_hull_ceramic_white", bucket="plate")
        b.chamfer_box((-8.3, side * 8.20, -0.78), (0.95, 0.18, 0.26), cut=0.05, mat="ty_int_frame_dark", bucket="mech")
        b.box((-8.3, side * 8.29, -0.78), (0.64, 0.04, 0.11), "ty_emi_red" if side > 0 else "ty_emi_green", bucket="raw")
        for gx in (-11.6, -4.8):
            b.chamfer_box((gx, side * 7.10, -1.28), (2.4, 1.85, 0.56), cut=0.14, mat="ty_armor_carbon", bucket="heavy")

    belly_floor = [
        [(-16.8, -3.8, -0.35), (-16.8, +3.8, -0.35), (-16.8, +4.4, -0.16), (-16.8, -4.4, -0.16)],
        [(-13.6, -4.4, -1.48), (-13.6, +4.4, -1.48), (-13.6, +5.4, -0.16), (-13.6, -5.4, -0.16)],
        [(-5.0,  -4.6, -1.62), (-5.0,  +4.6, -1.62), (-5.0,  +5.5, -0.16), (-5.0,  -5.5, -0.16)],
        [(+5.5,  -4.5, -1.60), (+5.5,  +4.5, -1.60), (+5.5,  +5.4, -0.16), (+5.5,  -5.4, -0.16)],
        [(+8.8,  -3.9, -1.35), (+8.8,  +3.9, -1.35), (+8.8,  +4.9, -0.16), (+8.8,  -4.9, -0.16)],
    ]
    b.loft_sections(belly_floor, mat="ty_hull_gunmetal", bucket="heavy")
    for kx in (-10.0, -4.0, +2.0, +6.5):
        b.chamfer_box((kx, 0.0, -1.62), (3.2, 5.8, 0.22), cut=0.20, mat="ty_hull_slate", bucket="plate")
    b.ring((2.8, 0.0, -1.64), 1.95, 1.28, 0.34, "ty_int_frame_dark", segs=8, bucket="heavy")
    for side in (-1.0, 1.0):
        b.chamfer_box((7.8, side * 2.85, -1.20), (2.5, 1.75, 0.62), cut=0.14, mat="ty_armor_carbon", bucket="heavy")

    chin_curve = [
        [(8.6,  -3.95, -1.36), (8.6,  +3.95, -1.36), (8.6,  +4.95, +0.55), (8.6,  +4.75, +2.55), (8.6,  -4.75, +2.55), (8.6,  -4.95, +0.55)],
        [(10.8, -3.55, -0.88), (10.8, +3.55, -0.88), (10.8, +4.42, +0.78), (10.8, +4.25, +2.58), (10.8, -4.25, +2.58), (10.8, -4.42, +0.78)],
        [(13.0, -2.90, +0.05), (13.0, +2.90, +0.05), (13.0, +3.72, +1.18), (13.0, +3.72, +2.60), (13.0, -3.72, +2.60), (13.0, -3.72, +1.18)],
        [(15.0, -2.30, +1.35), (15.0, +2.30, +1.35), (15.0, +3.18, +1.96), (15.0, +3.38, +2.60), (15.0, -3.38, +2.60), (15.0, -3.18, +1.96)],
        [(16.4, -1.85, +2.28), (16.4, +1.85, +2.28), (16.4, +2.75, +2.45), (16.4, +2.92, +2.58), (16.4, -2.92, +2.58), (16.4, -2.75, +2.45)],
    ]
    b.loft_sections(chin_curve, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

    for side in (-1.0, 1.0):
        cheek_band = [
            [(8.7,  side * 4.55, -0.65), (8.7,  side * 5.10, +0.65), (8.7,  side * 4.95, +2.15), (8.7,  side * 4.45, +2.15)],
            [(11.0, side * 4.10, -0.22), (11.0, side * 4.60, +0.84), (11.0, side * 4.42, +2.15), (11.0, side * 3.95, +2.15)],
            [(13.2, side * 3.35, +0.62), (13.2, side * 3.85, +1.32), (13.2, side * 3.74, +2.22), (13.2, side * 3.25, +2.22)],
        ]
        if side < 0:
            cheek_band = [list(reversed(s)) for s in cheek_band]
        b.loft_sections(cheek_band, mat="ty_hull_accent_amber", bucket="plate")

        b.push_tr((11.8, side * 4.55, 0.85), (0.0, 0.0, side * -0.06))
        b.cylinder((-0.6, 0.0, 0.0), 0.92, 3.6, "ty_hull_slate", segs=12, bucket="heavy",
                   rot=(0.0, math.pi * 0.5, 0.0), r_top=0.72)
        b.cylinder((-2.5, 0.0, 0.0), 0.72, 1.2, "ty_hull_gunmetal", segs=12, bucket="heavy",
                   rot=(0.0, math.pi * 0.5, 0.0), r_top=0.35)
        b.ring((+1.22, 0.0, 0.0), 0.74, 0.52, 0.28, "ty_titanium_bare", segs=16, bucket="mech",
               rot=(0.0, math.pi * 0.5, 0.0))
        b.chamfer_box((-0.5, side * 0.45, 0.65), (3.2, 0.68, 0.42), cut=0.10, mat="ty_hull_ceramic_white", bucket="plate")
        b.pop_xform()

    # ==================================================================
    # 5. BROAD OVERHANGING CURVED STERN QUAD-ENGINE COWLING BLOCK (PRESERVED!)
    # ==================================================================
    transom_secs = [
        [(-18.8, -9.8, 2.50), (-18.8, +9.8, 2.50), (-18.8, +10.2, 4.40), (-18.8, +8.4, 6.25), (-18.8, 0.0, 6.95), (-18.8, -8.4, 6.25), (-18.8, -10.2, 4.40)],
        [(-21.8, -9.4, 2.55), (-21.8, +9.4, 2.55), (-21.8, +9.8,  4.25), (-21.8, +8.0, 5.95), (-21.8, 0.0, 6.45), (-21.8, -8.0, 5.95), (-21.8, -9.8,  4.25)],
        [(-24.2, -7.8, 2.68), (-24.2, +7.8, 2.68), (-24.2, +8.2,  4.10), (-24.2, +6.6, 5.55), (-24.2, 0.0, 5.90), (-24.2, -6.6, 5.55), (-24.2, -8.2,  4.10)],
    ]
    b.loft_sections(transom_secs, mat="ty_hull_gunmetal", bucket="heavy")

    for side in (-1.0, 1.0):
        out_hood = [
            [(-17.8, side * 6.5, 5.10), (-17.8, side * 10.6, 4.45), (-17.8, side * 10.2, 5.85), (-17.8, side * 6.8, 6.28)],
            [(-22.2, side * 6.4, 5.05), (-22.2, side * 10.7, 4.40), (-22.2, side * 10.2, 5.65), (-22.2, side * 6.7, 6.10)],
            [(-25.4, side * 6.8, 4.85), (-25.4, side * 10.2, 4.35), (-25.4, side * 9.8,  5.35), (-25.4, side * 7.0, 5.72)],
        ]
        if side < 0:
            out_hood = [list(reversed(s)) for s in out_hood]
        b.loft_sections(out_hood, mat="ty_hull_slate", bucket="heavy")
        b.chamfer_box(
            (-21.6, side * 8.45, 5.92),
            (5.8, 2.65, 0.24),
            cut=0.24,
            mat="ty_hull_ceramic_white",
            bucket="plate",
            rot=(side * math.radians(-9.0), math.radians(-5.0), 0.0),
        )

        in_hood = [
            [(-20.6, side * 2.1, 5.75), (-20.6, side * 5.6, 5.55), (-20.6, side * 5.2, 6.32), (-20.6, side * 2.4, 6.48)],
            [(-25.6, side * 2.2, 5.45), (-25.6, side * 5.5, 5.30), (-25.6, side * 5.1, 5.95), (-25.6, side * 2.5, 6.08)],
        ]
        if side < 0:
            in_hood = [list(reversed(s)) for s in in_hood]
        b.loft_sections(in_hood, mat="ty_hull_gunmetal", bucket="heavy")
        b.chamfer_box(
            (-23.2, side * 3.85, 6.18),
            (4.2, 2.25, 0.20),
            cut=0.20,
            mat="ty_hull_ceramic_white",
            bucket="plate",
            rot=(0.0, math.radians(-5.5), 0.0),
        )
        b.chamfer_box((-21.8, side * 8.45, 1.98), (5.2, 2.20, 0.34), cut=0.16, mat="ty_armor_carbon", bucket="heavy")

    # ==================================================================
    # 6. INTERNAL ARCHITECTURAL ENCLOSURE LINERS & WIDE STERN CARGO RAMP
    # ==================================================================
    b.box((-5.5, 0.0, 6.06), (10.4, 10.8, 0.16), "ty_int_frame_dark", bucket="heavy")
    for rx in (-9.5, -7.5, -5.5, -3.5, -1.5):
        b.box((rx, 0.0, 5.92), (0.34, 10.4, 0.26), "ty_hull_gunmetal", bucket="heavy")
        b.box((rx, 0.0, 5.78), (0.14, 7.6, 0.05), "ty_emi_warm", bucket="raw")
    for side in (-1.0, 1.0):
        b.box((-5.5, side * 4.20, 3.12), (10.0, 2.30, 0.16), "ty_floor_deck_tile", bucket="heavy")
        b.box((-5.5, side * 3.06, 3.14), (10.0, 0.14, 0.18), "ty_hull_slate", bucket="mech")
    b.box((-1.35, 0.0, 3.12), (2.05, 6.20, 0.16), "ty_floor_deck_tile", bucket="heavy")
    b.box((-2.34, 0.0, 3.14), (0.14, 6.10, 0.18), "ty_hull_slate", bucket="mech")

    ramp_dx = 6.05
    ramp_dz = 2.85
    ramp_len = math.hypot(ramp_dx, ramp_dz)
    ramp_ang = math.atan2(-ramp_dz, ramp_dx)
    b.push_tr((-16.5 - ramp_dx * 0.5, 0.0, -ramp_dz * 0.5), (0.0, ramp_ang, 0.0))
    b.chamfer_box((0.0, 0.0, -0.12), (ramp_len, 4.40, 0.24), cut=0.06, mat="ty_hull_gunmetal", bucket="heavy")
    for rx in (-2.2, -0.75, 0.75, 2.2):
        b.box((rx, 0.0, 0.01), (1.28, 3.80, 0.03), "ty_floor_deck_tile", bucket="plate")
    for side in (-1.0, 1.0):
        b.box((0.0, side * 2.08, 0.08), (ramp_len, 0.24, 0.20), "ty_int_frame_dark", bucket="mech")
        b.box((0.0, side * 1.92, 0.02), (ramp_len - 0.3, 0.14, 0.03), "ty_hazard_yellow", bucket="fine")
        b.box((0.0, side * 1.96, 0.16), (ramp_len - 0.6, 0.05, 0.05), "ty_emi_warm", bucket="raw")
    b.pop_xform()
    for side in (-1.0, 1.0):
        b.hydraulic_piston((-16.4, side * 2.25, 2.35), (-20.4, side * 2.15, -1.45), barrel_r=0.14, barrel_frac=0.55)

    b.chamfer_box((-17.8, 0.0, 2.95), (3.4, 5.8, 0.55), cut=0.16, mat="ty_hull_gunmetal", bucket="heavy")
    for side in (-1.0, 1.0):
        b.chamfer_box((-17.6, side * 2.95, 1.35), (3.2, 0.62, 3.05), cut=0.14, mat="ty_int_frame_dark", bucket="heavy")

    return b.finish(mats)


def _build_halcyon_v6_interior_bulkheads(mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    b = ShipKitBuilder("halcyon_v6_interior_shell", slots=TY_SLOTS)

    def _partition_with_door(x: float, half_w: float, z0: float, z1: float, door_hw: float = 1.15, door_h: float = 2.42):
        thick = 0.28
        flank_w = max(0.2, half_w - door_hw)
        for side in (-1.0, 1.0):
            b.box((x, side * (door_hw + flank_w * 0.5), (z0 + z1) * 0.5),
                  (thick, flank_w, z1 - z0), "ty_int_frame_dark", bucket="heavy")
            b.box((x + 0.15, side * (door_hw + flank_w * 0.5), (z0 + z1) * 0.5),
                  (0.06, flank_w - 0.16, (z1 - z0) - 0.24), "ty_int_wall_mid", bucket="plate")
            b.box((x - 0.15, side * (door_hw + flank_w * 0.5), (z0 + z1) * 0.5),
                  (0.06, flank_w - 0.16, (z1 - z0) - 0.24), "ty_int_wall_mid", bucket="plate")
        if z1 > z0 + door_h + 0.05:
            lh = z1 - (z0 + door_h)
            b.box((x, 0.0, z0 + door_h + lh * 0.5), (thick, door_hw * 2.04, lh), "ty_int_frame_dark", bucket="heavy")

    _partition_with_door(-10.55, 5.25, 0.0, 6.06, door_hw=1.25, door_h=2.50)
    _partition_with_door(-0.45,  5.25, 0.0, 3.08, door_hw=1.18, door_h=2.48)
    _partition_with_door(-0.45,  5.25, 3.14, 6.06, door_hw=1.18, door_h=2.48)
    _partition_with_door(14.85,  3.45, 3.12, 5.64, door_hw=1.10, door_h=2.36)
    b.box((8.45, 0.0, 1.45), (0.30, 7.2, 2.95), "ty_int_frame_dark", bucket="heavy")

    for side in (-1.0, 1.0):
        b.box((-5.5, side * 5.30, 3.04), (10.3, 0.22, 6.12), "ty_int_frame_dark", bucket="heavy")
        for rx in (-8.6, -5.5, -2.4):
            b.tube((rx, side * 5.08, 0.15), (rx, side * 5.08, 5.88), 0.075, "ty_pipe_power_amber", segs=14)
            b.tube((rx + 0.26, side * 5.08, 0.15), (rx + 0.26, side * 5.08, 5.88), 0.068, "ty_pipe_coolant_cyan", segs=14)
            b.box((rx + 0.13, side * 5.00, 3.16), (0.62, 0.24, 0.24), "ty_hull_gunmetal", bucket="mech")

    b.box((-13.55, 0.0, 2.98), (6.1, 8.8, 0.18), "ty_int_frame_dark", bucket="heavy")
    for side in (-1.0, 1.0):
        b.box((-13.55, side * 4.30, 1.48), (6.1, 0.22, 3.00), "ty_int_frame_dark", bucket="heavy")

    b.chamfer_box((17.90, 0.0, 3.19), (5.2, 1.25, 0.025), cut=0.18, mat="ty_hull_slate", bucket="plate")
    for side in (-1.0, 1.0):
        b.box((17.90, side * 0.64, 3.205), (4.8, 0.03, 0.015), "ty_emi_cyan", bucket="raw")

    return b.finish(mats)


# ---------------------------------------------------------------------------
# Assemble Complete Halcyon V6 Ship
# ---------------------------------------------------------------------------
def build_halcyon_v6_scene(
    scene: bpy.types.Scene,
    ty_mats: dict[str, bpy.types.Material] | None = None,
    sc_mats: dict[str, bpy.types.Material] | None = None,
    ty_cache: dict[str, bpy.types.Mesh] | None = None,
    sc_cache: dict[str, bpy.types.Mesh] | None = None,
    export_glb: bool = True,
) -> tuple[list[bpy.types.Object], dict[str, Any]]:
    """Assembles the complete Halcyon V6 Corvette inside `scene`, exports GLB & writes full C++ report."""
    if ty_mats is None or sc_mats is None:
        ty_mats, sc_mats = build_halcyon_v6_materials()
    if ty_cache is None:
        ty_cache = {}
    if sc_cache is None:
        sc_cache = {}

    objs: list[bpy.types.Object] = []

    hull_obj = _build_halcyon_v6_exterior_hull(ty_mats)
    objs.append(hull_obj)
    int_shell_obj = _build_halcyon_v6_interior_bulkheads(ty_mats)
    objs.append(int_shell_obj)

    def place_ty(pid: str, pos, rot_deg=(0.0, 0.0, 0.0), scale=1.0, name=None):
        return _spawn_ty_kit(scene, ty_cache, ty_mats, pid, pos, rot_deg, scale, name=name, out_list=objs)

    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    hull_bvh = BVHTree.FromObject(hull_obj, dg)
    sc_ext_placed: list[dict[str, Any]] = []

    def snap_ext(
        pid: str,
        origin: tuple[float, float, float],
        direction: tuple[float, float, float],
        scale: float = 1.0,
        z_ratio: float = 0.40,
        fwd_hint: tuple[float, float, float] = (1.0, 0.0, 0.0),
        yaw_deg: float = 0.0,
        embed: float = 0.045,
        name: str | None = None,
    ):
        ob = _snap_sc_ext_on_bvh(
            scene, hull_bvh, sc_cache, sc_mats, pid, origin, direction,
            scale=scale, z_ratio=z_ratio, fwd_hint=fwd_hint, yaw_deg=yaw_deg, embed=embed, name=name, out_list=objs,
        )
        if ob is not None:
            sc_ext_placed.append({
                "part_id": pid,
                "name": ob.name,
                "pos": [round(float(v), 3) for v in ob.location],
                "scale": scale,
                "z_ratio": z_ratio,
            })
        return ob

    # ==================================================================
    # 2. 46 PURPOSEFUL FLUSH & RECESSED `sc_ext_*` 3D SURFACE ASSEMBLIES!
    #    - Recessed cutout bays (trusses, pipe/cooling trenches, RCS, chaff, vents) drop INTO
    #      our real split-armor channels with flush perimeter bezels (`z_ratio=0.58-0.72`) so
    #      internal trusses & pipes sit genuinely BELOW surrounding outer armor plates!
    #    - Flush armor overlays, hatches, chine ribs, AESA & slit lights compress Z (`0.28-0.42`)
    #      so they sit razor-flush (`3-7 cm` proud — ZERO chunky protruding blocks!).
    # ==================================================================
    # 2A. Dorsal Centerline Recessed Mechanical Spine Channels & Recessed Nose AESA Bay (8 assemblies)
    snap_ext("sc_ext_phased_radar_plate_2m",     (24.0, 0.0, 6.0),  (0, 0, -1), scale=0.72, z_ratio=0.30, embed=0.025, name="halcyon_v6_nose_aesa_radar")
    snap_ext("sc_ext_spine_fairing_ridge_4m",    (15.6, 0.0, 9.0),  (0, 0, -1), scale=0.86, z_ratio=0.34, embed=0.055, name="halcyon_v6_brow_spine_ridge")
    # Dropped INSIDE the recessed dorsal spine trench between flanking coaming rails!
    snap_ext("sc_ext_cooling_slit_trench_4m",    ( 9.6, 0.0, 10.0), (0, 0, -1), scale=1.02, z_ratio=0.68, embed=0.035, name="halcyon_v6_fwd_cooling_trench")
    snap_ext("sc_ext_dorsal_pipe_trench_4m",     ( 4.6, 0.0, 11.0), (0, 0, -1), scale=1.06, z_ratio=0.68, embed=0.035, name="halcyon_v6_mid_pipe_trench")
    snap_ext("sc_ext_hardpoint_recess_collar_2m",(-2.2, 0.0, 11.0), (0, 0, -1), scale=1.26, z_ratio=0.45, embed=0.075, name="halcyon_v6_dorsal_turret_collar")
    snap_ext("sc_ext_dorsal_pipe_trench_4m",     (-8.2, 0.0, 11.0), (0, 0, -1), scale=1.10, z_ratio=0.68, embed=0.035, name="halcyon_v6_aft_pipe_trench")
    snap_ext("sc_ext_cooling_slit_trench_4m",    (-13.4, 0.0, 11.0),(0, 0, -1), scale=1.10, z_ratio=0.68, embed=0.035, name="halcyon_v6_aft_cooling_trench")
    snap_ext("sc_ext_vent_exhaust_grille_2m",    (-19.2, 0.0, 10.0),(0, 0, -1), scale=1.15, z_ratio=0.45, embed=0.045, name="halcyon_v6_stern_spine_vent")

    # 2B. Symmetric Port & Starboard Recessed Split-Carapace Channels + Flush Cheek & Chine Hardware (17 pairs = 34 assemblies!)
    for side, tag in ((+1.0, "port"), (-1.0, "stbd")):
        # Forward tapered cockpit prow cheeks: razor-flush amber slit, flush recessed RCS quad & cheek louver!
        snap_ext("sc_ext_slit_nav_light_amber_1m",   (23.5, side * 4.5, 4.4), (0, -side * 0.92, -0.38), scale=0.80, z_ratio=0.35, embed=0.025, name=f"halcyon_v6_nose_slit_{tag}")
        snap_ext("sc_ext_rcs_quad_cluster_1m",       (19.2, side * 6.0, 4.6), (0, -side * 0.92, -0.38), scale=0.84, z_ratio=0.48, embed=0.055, name=f"halcyon_v6_prow_rcs_{tag}")
        snap_ext("sc_ext_intake_louver_cheek_3m",    (13.6, side * 8.2, 6.2), (0, -side * 0.78, -0.62), scale=0.92, z_ratio=0.36, embed=0.050, name=f"halcyon_v6_cheek_louver_{tag}")
        snap_ext("sc_ext_optical_sensor_blister_1m", (12.2, side * 2.8, 9.5), (0, -side * 0.25, -0.96), scale=0.82, z_ratio=0.58, embed=0.040, name=f"halcyon_v6_prow_optic_{tag}")

        # GENUINE RECESSED SPLIT-CARAPACE SHOULDER CHANNELS (`u in [0.42..0.68]` -> ray hits inner dark carbon sub-hull
        # at y~8.3..8.6, z~7.0, 0.26 m BELOW the overhanging upper & lower light armor carapace slabs!
        # Trusses & cooling slits drop DIRECTLY INTO those recessed dark pockets!)
        snap_ext("sc_ext_truss_cutout_bay_4m",       (-1.6, side * 11.3, 9.90), (0, -side * 0.68, -0.73), scale=1.18, z_ratio=0.56, embed=0.032, name=f"halcyon_v6_mid_truss_{tag}")
        snap_ext("sc_ext_cooling_slit_trench_4m",    (+1.5, side * 11.2, 9.80), (0, -side * 0.68, -0.73), scale=0.82, z_ratio=0.56, embed=0.030, name=f"halcyon_v6_mid_cool_slit_{tag}")
        snap_ext("sc_ext_truss_cutout_bay_4m",       (-9.2, side * 11.0, 9.85), (0, -side * 0.68, -0.73), scale=1.22, z_ratio=0.56, embed=0.032, name=f"halcyon_v6_aft_truss_{tag}")

        # Purposeful Razor-Flush Composite Armor Plates, Service Hatches & Chaff Bays on Upper Crown (Z compressed 0.22-0.36 -> ultra-flush!)
        snap_ext("sc_ext_stepped_glacis_plate_4m",   ( 7.0, side * 5.2, 10.2), (0, -side * 0.42, -0.90), scale=1.00, z_ratio=0.22, embed=0.052, name=f"halcyon_v6_fwd_glacis_{tag}")
        snap_ext("sc_ext_service_bay_hatch_2m",      (-1.4, side * 4.8, 10.8), (0, -side * 0.30, -0.95), scale=1.00, z_ratio=0.22, embed=0.042, name=f"halcyon_v6_mid_hatch_{tag}")
        snap_ext("sc_ext_chaff_flare_dispenser_1m",  ( 5.4, side * 3.1, 10.5), (0, -side * 0.22, -0.97), scale=1.02, z_ratio=0.40, embed=0.048, name=f"halcyon_v6_chaff_{tag}")
        snap_ext("sc_ext_armor_notch_rib_3m",        (-9.6, side * 3.8, 11.0), (0, -side * 0.26, -0.96), scale=1.02, z_ratio=0.24, embed=0.050, name=f"halcyon_v6_aft_notch_rib_{tag}")

        # Outer Flank Chine Edge Ribs, Swept Polaris Comms Needles & Hooded Wingtip Slit Lights (Flush!)
        snap_ext("sc_ext_chine_edge_rib_4m",         ( 6.0, side * 12.2, 6.2), (0, -side * 0.92, -0.38), scale=0.96, z_ratio=0.32, embed=0.048, name=f"halcyon_v6_chine_rib_fwd_{tag}")
        snap_ext("sc_ext_hull_bumper_strake_3m",     (-8.5, side * 13.6, 5.2), (0, -side * 0.96, -0.28), scale=1.00, z_ratio=0.32, embed=0.048, name=f"halcyon_v6_bumper_strake_{tag}")
        snap_ext("sc_ext_comms_needle_array_3m",     (-14.2, side * 12.6, 7.6),(0, -side * 0.80, -0.60), scale=1.05, z_ratio=0.78, yaw_deg=side * -8.0, embed=0.045, name=f"halcyon_v6_comms_needle_{tag}")
        snap_ext("sc_ext_slit_nav_light_red_green_1m",(-15.5, side * 13.5, 4.6),(0, -side * 0.98, -0.18), scale=0.92, z_ratio=0.36, embed=0.028, name=f"halcyon_v6_nav_rg_{tag}")

        # Aft Engine Cowling Linear RCS Bank, Flap Actuator & Ventral Keel Manifold (Flush!)
        snap_ext("sc_ext_rcs_linear_bank_2m",        (-20.4, side * 13.0, 5.2),(0, -side * 0.98, -0.18), scale=1.00, z_ratio=0.48, embed=0.048, name=f"halcyon_v6_aft_rcs_bank_{tag}")
        snap_ext("sc_ext_wing_flap_actuator_2m",     (-21.4, side * 8.45, 9.0),(0, 0, -1),               scale=1.02, z_ratio=0.45, embed=0.042, name=f"halcyon_v6_eng_actuator_{tag}")
        snap_ext("sc_ext_ventral_manifold_bay_3m",   (-6.5,  side * 8.8,  0.9),(0, -side, 0),            scale=0.95, z_ratio=0.46, embed=0.050, name=f"halcyon_v6_keel_manifold_{tag}")

    # Stern ramp inspection floodlight pods & landing sponson recessed hoist lugs (4 assemblies)
    snap_ext("sc_ext_dorsal_floodlight_pod_1m", (-23.6, +2.0, 8.5), (0, 0, -1), scale=0.88, z_ratio=0.52, yaw_deg=180.0, embed=0.032, name="halcyon_v6_stern_flood_port")
    snap_ext("sc_ext_dorsal_floodlight_pod_1m", (-23.6, -2.0, 8.5), (0, 0, -1), scale=0.88, z_ratio=0.52, yaw_deg=180.0, embed=0.032, name="halcyon_v6_stern_flood_stbd")
    snap_ext("sc_ext_cargo_tie_hoist_lug_1m",   (-10.2, +6.85, 2.0), (0, 0, -1), scale=0.92, z_ratio=0.42, embed=0.025, name="halcyon_v6_hoist_lug_port")
    snap_ext("sc_ext_cargo_tie_hoist_lug_1m",   (-10.2, -6.85, 2.0), (0, 0, -1), scale=0.92, z_ratio=0.42, embed=0.025, name="halcyon_v6_hoist_lug_stbd")

    # ==================================================================
    # 3. EXTERIOR HARDWARE FROM TESSEL YARDS KIT (WITH 4K UPGRADED ARMOR!)
    # ==================================================================
    for side, tag in ((+1.0, "port"), (-1.0, "stbd")):
        place_ty("ty_ext_main_thruster_pod", (-23.8, side * 3.85, 3.18), (0, 0, 0), scale=2.30, name=f"halcyon_eng_in_{tag}")
        place_ty("ty_ext_main_thruster_pod", (-22.2, side * 8.45, 2.65), (0, 0, 0), scale=2.45, name=f"halcyon_eng_out_{tag}")
        place_ty("ty_ext_intake_scoop_cowl", (-12.0, side * 7.85, 5.55), (side * -38.0, 0, 0), scale=1.36, name=f"halcyon_intake_{tag}")
        place_ty("ty_ext_radiator_fin_bank", (-14.8, side * 4.35, 7.36), (side * 10.0, -5.5, 0), scale=1.35, name=f"halcyon_rad_fwd_{tag}")
        place_ty("ty_ext_radiator_fin_bank", (-18.2, side * 4.35, 7.04), (side * 10.0, -5.5, 0), scale=1.35, name=f"halcyon_rad_aft_{tag}")
        place_ty("ty_ext_airlock_docking_collar", (-1.8, side * 5.58, 0.85), (-90.0 if side > 0 else 90.0, 0, 0),
                 scale=1.05, name=f"halcyon_dock_{tag}")
        place_ty("ty_ext_gimbal_autocannon", (14.6, side * 4.48, 0.44), (0, 0, 0), scale=1.62, name=f"halcyon_chin_gun_{tag}")
        place_ty("ty_ext_nav_strobe_and_antenna", (-19.2, side * 6.85, 6.25), (side * -14.0, 0, 0), scale=1.20, name=f"halcyon_aft_ant_{tag}")

    place_ty("ty_ext_dorsal_turret_housing", (-2.2, 0.0, 8.50), (0, 0, 0), scale=1.95, name="halcyon_turret_dorsal")
    place_ty("ty_ext_dorsal_turret_housing", ( 2.8, 0.0, -1.66), (180, 0, 0), scale=1.58, name="halcyon_turret_ventral")
    place_ty("ty_ext_sensor_nose_array",     (20.4, 0.0, 2.50), (180, 0, 0), scale=1.18, name="halcyon_prow_chin_sensor")

    for tag, gx, gy, sc in (
        ("aft_port_1", -11.6, +7.10, 1.45),
        ("aft_stbd_1", -11.6, -7.10, 1.45),
        ("aft_port_2",  -4.8, +7.10, 1.45),
        ("aft_stbd_2",  -4.8, -7.10, 1.45),
        ("fwd_port",    +7.8, +2.85, 1.40),
        ("fwd_stbd",    +7.8, -2.85, 1.40),
    ):
        place_ty("ty_ext_landing_gear_strut", (gx, gy, -2.85), (0, 0, 90), scale=sc, name=f"halcyon_gear_{tag}")

    # ==================================================================
    # 4. LOWER DECK WALKABLE INTERIOR (Z = 0.00 m) — PRAISED V5 LAYOUT!
    # ==================================================================
    place_ty("ty_int_airlock_ramp_bay_4m", (-15.9, 0.0, 0.0), (0, 0, 180), scale=1.12, name="halcyon_stern_airlock_bay")
    for cx in (-14.4, -12.4):
        for cy in (-2.0, 0.0, 2.0):
            place_ty("ty_sys_cargo_mag_grid_2m", (cx, cy, 0.0), (0, 0, 0), scale=1.0, name=f"halcyon_cargo_grid_{cx}_{cy}")
    for wx in (-14.6, -12.6):
        place_ty("ty_int_wall_ribbed_2m", (wx,  3.95, 0.0), (0, 0, 0))
        place_ty("ty_int_wall_ribbed_2m", (wx, -3.95, 0.0), (0, 0, 180))
    place_ty("ty_int_bulkhead_door_frame_2m", (-10.55, 0.0, 0.0), (0, 0, 0), name="halcyon_door_cargo_eng")

    for ex in (-9.5, -7.5, -5.5, -3.5, -1.5):
        place_ty("ty_int_floor_grate_conduit_2m",  (ex,  0.0,  0.0))
        place_ty("ty_int_floor_corridor_solid_2m", (ex, +2.40, 0.0))
        place_ty("ty_int_floor_corridor_solid_2m", (ex, -2.40, 0.0))
        place_ty("ty_int_floor_corridor_solid_2m", (ex, +4.30, 0.0))
        place_ty("ty_int_floor_corridor_solid_2m", (ex, -4.30, 0.0))

    place_ty("ty_sys_engine_room_manifold", (-7.3, +3.70, 0.0), (0, 0, 0),   scale=1.12, name="halcyon_eng_manifold_port")
    place_ty("ty_sys_engine_room_manifold", (-7.3, -3.70, 0.0), (0, 0, 180), scale=1.12, name="halcyon_eng_manifold_stbd")
    place_ty("ty_sys_jump_drive_core",      (-9.1,  0.0,  0.0), (0, 0, 90),  scale=1.35, name="halcyon_jump_drive_core")

    for ay in (-3.2, +3.2):
        place_ty("ty_int_wall_ribbed_2m", (-10.32, ay, 0.0),  (0, 0, 90), scale=(1.15, 1.0, 1.15))
        place_ty("ty_int_wall_ribbed_2m", (-10.32, ay, 3.20), (0, 0, 90), scale=(1.15, 1.0, 1.05))
    place_ty("ty_sys_conduit_power_run_2m",   (-10.35, -1.6, 3.85), (0, 0, 90), scale=(1.6, 1.1, 1.1))
    place_ty("ty_sys_conduit_coolant_run_2m", (-10.35, +1.6, 3.85), (0, 0, 90), scale=(1.6, 1.1, 1.1))
    place_ty("ty_sys_conduit_power_run_2m",   (-10.35,  0.0, 4.75), (0, 0, 90), scale=(2.8, 1.1, 1.1))
    place_ty("ty_sys_conduit_junction_box",   (-10.32, -2.0, 1.15), (0, 0, 90), name="halcyon_jbox_aft_bulkhead")

    place_ty("ty_sys_power_plant_bay",      (-4.65, +4.55, 0.0), (0, 0, 0),   scale=1.08, name="halcyon_bay_power_port")
    place_ty("ty_sys_power_plant_bay",      (-3.20, +4.55, 0.0), (0, 0, 0),   scale=1.08, name="halcyon_bay_power_aux")
    place_ty("ty_sys_cooler_unit_bay",      (-1.75, +4.55, 0.0), (0, 0, 0),   scale=1.08, name="halcyon_bay_cooler_port")
    place_ty("ty_sys_shield_generator_bay", (-4.65, -4.55, 0.0), (0, 0, 180), scale=1.08, name="halcyon_bay_shield")
    place_ty("ty_sys_capacitor_bank_bay",   (-3.20, -4.55, 0.0), (0, 0, 180), scale=1.08, name="halcyon_bay_capacitor")
    place_ty("ty_sys_life_support_unit",    (-1.75, -4.55, 0.0), (0, 0, 180), scale=1.08, name="halcyon_bay_life_support")

    for cx in (-8.6, -6.6, -4.6, -2.6):
        place_ty("ty_sys_conduit_power_run_2m",   (cx, +5.05, 2.38), (0, 0, 0))
        place_ty("ty_sys_conduit_coolant_run_2m", (cx, +5.05, 2.74), (0, 0, 0))
        place_ty("ty_sys_conduit_power_run_2m",   (cx, -5.05, 2.38), (0, 0, 180))
        place_ty("ty_sys_conduit_coolant_run_2m", (cx, -5.05, 2.74), (0, 0, 180))
    place_ty("ty_sys_conduit_junction_box", (-5.65, +5.00, 1.08), (0, 0, 0),   name="halcyon_jbox_eng_port")
    place_ty("ty_sys_conduit_junction_box", (-5.65, -5.00, 1.08), (0, 0, 180), name="halcyon_jbox_eng_stbd")

    place_ty("ty_int_stairs_deck_flight_3m", (-3.85, +2.05, 0.0), (0, 0, 0), scale=(1.0, 1.0, 3.20 / 2.60), name="halcyon_eng_stairs")
    place_ty("ty_int_bulkhead_door_frame_2m", (-0.45, 0.0, 0.0), (0, 0, 0), name="halcyon_door_eng_crew")

    for qx in (0.8, 2.8, 4.8, 6.8):
        place_ty("ty_int_floor_grate_conduit_2m", (qx, 0.0, 0.0))
        place_ty("ty_int_ceiling_rib_duct_2m",    (qx, 0.0, 0.0))
    for bx in (1.2, 3.8, 6.4):
        place_ty("ty_int_bunk_module_2m", (bx, +1.85, 0.0), (0, 0, 0),   name=f"halcyon_bunk_port_{bx}")
        place_ty("ty_int_bunk_module_2m", (bx, -1.85, 0.0), (0, 0, 180), name=f"halcyon_bunk_stbd_{bx}")
    place_ty("ty_sys_conduit_junction_box", (7.4, +1.25, 1.05), (0, 0, 0), name="halcyon_jbox_crew")

    # ==================================================================
    # 5. UPPER DECK WALKABLE INTERIOR (Z = +3.20 m) — 5-SEATER CORVETTE COCKPIT!
    # ==================================================================
    for mx in (-9.2, -7.2, -5.2, -3.2):
        place_ty("ty_int_railing_safety_2m",      (mx, +3.12, 3.20), (0, 0, 0))
        place_ty("ty_int_railing_safety_2m",      (mx, -3.12, 3.20), (0, 0, 180))
        place_ty("ty_int_wall_ribbed_2m",         (mx, +4.95, 3.20), (0, 0, 0))
        place_ty("ty_int_wall_ribbed_2m",         (mx, -4.95, 3.20), (0, 0, 180))
        place_ty("ty_sys_conduit_power_run_2m",   (mx, +4.85, 5.22), (0, 0, 0))
        place_ty("ty_sys_conduit_coolant_run_2m", (mx, -4.85, 5.22), (0, 0, 180))
    place_ty("ty_int_railing_safety_2m", (-2.30, -2.05, 3.20), (0, 0, -90))
    place_ty("ty_int_railing_safety_2m", (-2.30,  0.00, 3.20), (0, 0, -90))

    place_ty("ty_int_bulkhead_door_frame_2m", (-0.45, 0.0, 3.20), (0, 0, 0), name="halcyon_door_mezz_spine")
    for sx in (0.8, 2.8, 4.8, 6.8, 8.8, 10.8, 12.8, 13.8):
        place_ty("ty_int_floor_grate_conduit_2m", (sx, 0.0, 3.20))
        place_ty("ty_int_ceiling_rib_duct_2m",    (sx, 0.0, 3.20))
        use_win = sx in (2.8, 6.8, 10.8)
        place_ty("ty_int_wall_window_2m" if use_win else "ty_int_wall_ribbed_2m", (sx, +1.35, 3.20), (0, 0, 0))
        place_ty("ty_int_wall_window_2m" if use_win else "ty_int_wall_ribbed_2m", (sx, -1.35, 3.20), (0, 0, 180))
    place_ty("ty_sys_avionics_blade_rack",  (8.4, +1.55, 3.20), (0, 0, 0),   name="halcyon_bay_avionics_spine")
    place_ty("ty_sys_conduit_junction_box", (4.2, -1.32, 4.25), (0, 0, 180), name="halcyon_jbox_upper_spine")

    # Tight 5-Seater Corvette Cockpit (Pilot MFD tuned low-profile so 100.0% of [-6..+14 deg] sightline is CLEAR!)
    place_ty("ty_int_bulkhead_door_frame_2m", (14.85, 0.0, 3.18), (0, 0, 0), scale=(1.0, 1.0, 0.94), name="halcyon_door_cockpit")

    # Seat 1 — Primary Front-Center Pilot Station (low-profile dash MFD -> 100% unobstructed forward & downward view!)
    place_ty("ty_cockpit_pilot_seat",         (20.15, 0.0, 3.18), (0, 0, -90), scale=1.02, name="halcyon_pilot_seat")
    place_ty("ty_cockpit_hotas_and_throttle", (20.38, 0.0, 3.18), (0, 0, -90), scale=1.00, name="halcyon_pilot_hotas")
    place_ty("ty_cockpit_mfd_console_wrap",   (20.96, 0.0, 3.06), (0, 0, -90), scale=(1.00, 1.00, 0.92), name="halcyon_pilot_mfd")
    place_ty("ty_cockpit_overhead_breakers",  (19.35, 0.0, 5.14), (0, 0, -90), scale=0.86, name="halcyon_pilot_overhead")

    # Seat 2 & 3 — Mid-Flanking Co-Pilot/Weapons (Port) + Navigator/Comms (Stbd)
    place_ty("ty_cockpit_pilot_seat",         (18.30, +1.52, 3.18), (0, 0, -98), scale=0.96, name="halcyon_copilot_seat_port")
    place_ty("ty_cockpit_hotas_and_throttle", (18.50, +1.48, 3.18), (0, 0, -98), scale=0.96, name="halcyon_copilot_hotas_port")
    place_ty("ty_cockpit_mfd_console_wrap",   (19.04, +1.40, 3.18), (0, 0, -98), scale=0.94, name="halcyon_copilot_mfd_port")

    place_ty("ty_cockpit_pilot_seat",         (18.30, -1.52, 3.18), (0, 0, -82), scale=0.96, name="halcyon_nav_seat_stbd")
    place_ty("ty_cockpit_hotas_and_throttle", (18.50, -1.48, 3.18), (0, 0, -82), scale=0.96, name="halcyon_nav_hotas_stbd")
    place_ty("ty_cockpit_mfd_console_wrap",   (19.04, -1.40, 3.18), (0, 0, -82), scale=0.94, name="halcyon_nav_mfd_stbd")

    # Seat 4 & 5 — Rear-Flanking Flight Engineer (Port) + Tactical Commander (Stbd)
    place_ty("ty_cockpit_pilot_seat",         (16.45, +1.92, 3.18), (0, 0, -104), scale=0.94, name="halcyon_flight_eng_seat")
    place_ty("ty_cockpit_mfd_console_wrap",   (17.12, +1.76, 3.18), (0, 0, -104), scale=0.92, name="halcyon_flight_eng_mfd")
    place_ty("ty_cockpit_pilot_seat",         (16.45, -1.92, 3.18), (0, 0, -76),  scale=0.94, name="halcyon_tact_cmd_seat")
    place_ty("ty_cockpit_mfd_console_wrap",   (17.12, -1.76, 3.18), (0, 0, -76),  scale=0.92, name="halcyon_tact_cmd_mfd")

    place_ty("ty_sys_avionics_blade_rack",    (15.32, +2.35, 3.18), (0, 0, 90), scale=0.94, name="halcyon_cockpit_avionics_port")
    place_ty("ty_sys_avionics_blade_rack",    (15.32, -2.35, 3.18), (0, 0, 90), scale=0.94, name="halcyon_cockpit_avionics_stbd")
    place_ty("ty_sys_conduit_junction_box",   (15.25, +3.10, 4.18), (0, 0, 90), scale=0.92, name="halcyon_jbox_cockpit")

    # ==================================================================
    # 6. AUDITS (ZERO-CLEARCOAT + 100% PILOT SIGHTLINE), EXPORT GLB & REPORT
    # ==================================================================
    cc_audit = enforce_and_audit_zero_clearcoat()
    if not cc_audit["zero_clearcoat_pass"]:
        raise RuntimeError(f"Halcyon V6 clearcoat audit FAILED: {cc_audit['clearcoat_violations']}")

    bpy.context.view_layer.update()
    pilot_eye = (20.12, 0.0, 4.50)
    sightline_audit = audit_pilot_sightline(
        objs,
        eye_pos=pilot_eye,
        az_range_deg=(-20.0, 20.0),
        el_range_deg=(-6.0, 14.0),
        min_clear_dist=14.0,
    )

    total_tris = 0
    bmin = [1e9, 1e9, 1e9]
    bmax = [-1e9, -1e9, -1e9]
    all_mat_names: set[str] = set()
    for ob in objs:
        if ob.type == "MESH" and ob.data is not None:
            ob.data.calc_loop_triangles()
            total_tris += len(ob.data.loop_triangles)
            for m in ob.data.materials:
                if m is not None:
                    all_mat_names.add(m.name)
            for c in ob.bound_box:
                wc = ob.matrix_world @ Vector(c)
                for i in range(3):
                    bmin[i] = min(bmin[i], float(wc[i]))
                    bmax[i] = max(bmax[i], float(wc[i]))

    length = round(bmax[0] - bmin[0], 2)
    width = round(bmax[1] - bmin[1], 2)
    height = round(bmax[2] - bmin[2], 2)

    glb_info: dict[str, Any] = {}
    if export_glb:
        os.makedirs(HALCYON_V6_OUT_DIR, exist_ok=True)
        export_objs_glb(objs, HALCYON_V6_GLB_PATH)
        glb_info = inspect_glb_materials(HALCYON_V6_GLB_PATH)

    rooms_list = [
        {"name": "cargo",          "label": "CARGO & ROVER HOLD",        "box": {"f": [-16.5, -10.6], "r": [-4.1, 4.1], "u": [0.0, 2.9]}},
        {"name": "engineering",    "label": "2-STORY ENGINE ROOM",       "box": {"f": [-10.5, -0.5],  "r": [-5.0, 5.0], "u": [0.0, 6.0]}},
        {"name": "quarters",       "label": "CREW QUARTERS (6 BERTHS)",  "box": {"f": [-0.3, 8.2],    "r": [-2.4, 2.4], "u": [0.0, 2.7]}},
        {"name": "mezzanine",      "label": "ENGINEERING MEZZANINE",     "box": {"f": [-10.3, -0.5],  "r": [-4.9, 4.9], "u": [3.2, 6.0]}},
        {"name": "tactical_spine", "label": "TACTICAL UPPER CORRIDOR",   "box": {"f": [-0.4, 14.8],   "r": [-1.4, 1.4], "u": [3.2, 5.65]}},
        {"name": "cockpit",        "label": "5-SEATER CORVETTE COCKPIT", "box": {"f": [14.85, 22.3],  "r": [-3.2, 3.2], "u": [3.18, 5.45]}},
    ]
    stations_list = [
        {"name": "pilot",            "role": "pilot",     "seat": {"f": 20.15, "r":  0.00, "u": 3.18}, "stand": {"f": 19.25, "r":  0.00, "u": 3.18}, "faces": [1.0,  0.0,  0.0]},
        {"name": "tactical_weapons", "role": "gunner",    "seat": {"f": 18.30, "r":  1.52, "u": 3.18}, "stand": {"f": 17.65, "r":  0.90, "u": 3.18}, "faces": [0.99, -0.14, 0.0]},
        {"name": "navigator",        "role": "navigator", "seat": {"f": 18.30, "r": -1.52, "u": 3.18}, "stand": {"f": 17.65, "r": -0.90, "u": 3.18}, "faces": [0.99,  0.14, 0.0]},
        {"name": "flight_engineer",  "role": "engineer",  "seat": {"f": 16.45, "r":  1.92, "u": 3.18}, "stand": {"f": 15.95, "r":  1.15, "u": 3.18}, "faces": [0.97, -0.24, 0.0]},
        {"name": "command_ops",      "role": "captain",   "seat": {"f": 16.45, "r": -1.92, "u": 3.18}, "stand": {"f": 15.95, "r": -1.15, "u": 3.18}, "faces": [0.97,  0.24, 0.0]},
        {"name": "engineer_port",    "role": "engineer",  "seat": {"f": -7.30, "r":  2.60, "u": 0.00}, "stand": {"f": -7.30, "r":  2.60, "u": 0.00}, "faces": [0.0,   1.0,  0.0]},
        {"name": "engineer_stbd",    "role": "engineer",  "seat": {"f": -7.30, "r": -2.60, "u": 0.00}, "stand": {"f": -7.30, "r": -2.60, "u": 0.00}, "faces": [0.0,  -1.0,  0.0]},
    ]
    components_list = [
        {"name": "power_plant",      "kind": "power_plant", "point": [-4.65,  4.55, 0.95], "stand": {"f": -4.65, "r":  3.55, "u": 0.0},  "size": [1.24, 0.74, 1.88]},
        {"name": "power_plant_aux",  "kind": "power_plant", "point": [-3.20,  4.55, 0.95], "stand": {"f": -3.20, "r":  3.55, "u": 0.0},  "size": [1.24, 0.74, 1.88]},
        {"name": "cooler",           "kind": "cooler",      "point": [-1.75,  4.55, 0.95], "stand": {"f": -1.75, "r":  3.55, "u": 0.0},  "size": [1.24, 0.72, 1.88]},
        {"name": "shield_generator", "kind": "shield",      "point": [-4.65, -4.55, 0.95], "stand": {"f": -4.65, "r": -3.55, "u": 0.0},  "size": [1.24, 0.72, 1.88]},
        {"name": "capacitor",        "kind": "capacitor",   "point": [-3.20, -4.55, 0.95], "stand": {"f": -3.20, "r": -3.55, "u": 0.0},  "size": [1.24, 0.70, 1.88]},
        {"name": "life_support",     "kind": "life_support","point": [-1.75, -4.55, 0.95], "stand": {"f": -1.75, "r": -3.55, "u": 0.0},  "size": [1.24, 0.70, 1.88]},
        {"name": "engine_port",      "kind": "engine",      "point": [-7.30,  3.70, 1.25], "stand": {"f": -7.30, "r":  2.40, "u": 0.0},  "size": [3.18, 1.94, 2.80]},
        {"name": "engine_stbd",      "kind": "engine",      "point": [-7.30, -3.70, 1.25], "stand": {"f": -7.30, "r": -2.40, "u": 0.0},  "size": [3.18, 1.94, 2.80]},
        {"name": "jump_drive",       "kind": "jump_drive",  "point": [-9.10,  0.00, 1.25], "stand": {"f": -7.80, "r":  0.00, "u": 0.0},  "size": [1.75, 1.56, 2.64]},
        {"name": "avionics",         "kind": "avionics",    "point": [15.32,  2.35, 4.10], "stand": {"f": 16.00, "r":  1.50, "u": 3.18}, "size": [1.16, 0.70, 1.76]},
        {"name": "fuel_tank",        "kind": "fuel_tank",   "point": [-9.20,  3.55, 1.10], "stand": {"f": -8.40, "r":  2.45, "u": 0.0},  "size": [1.40, 1.00, 2.00]},
    ]
    conduits_list = [
        {"from": "power_plant",     "to": "engine_port",      "junction": {"point": [-5.65,  5.00, 1.08], "stand": {"f": -5.65, "r":  4.10, "u": 0.0}}},
        {"from": "power_plant",     "to": "shield_generator", "junction": {"point": [-5.65, -5.00, 1.08], "stand": {"f": -5.65, "r": -4.10, "u": 0.0}}},
        {"from": "power_plant",     "to": "avionics",         "junction": {"point": [ 4.20, -1.32, 4.25], "stand": {"f":  4.20, "r": -0.45, "u": 3.20}}},
        {"from": "power_plant",     "to": "life_support",     "junction": {"point": [ 7.40,  1.25, 1.05], "stand": {"f":  7.40, "r":  0.45, "u": 0.0}}},
        {"from": "power_plant_aux", "to": "avionics",         "junction": {"point": [15.25,  3.10, 4.18], "stand": {"f": 15.85, "r":  2.30, "u": 3.18}}},
    ]
    doors_list = [
        {"name": "stern_ramp",     "at": [-16.50, 0.0, 0.0],  "between": ["outside", "cargo"]},
        {"name": "cargo_eng",      "at": [-10.55, 0.0, 0.0],  "between": ["cargo", "engineering"]},
        {"name": "eng_quarters",   "at": [-0.45,  0.0, 0.0],  "between": ["engineering", "quarters"]},
        {"name": "mezz_corridor",  "at": [-0.45,  0.0, 3.20], "between": ["mezzanine", "tactical_spine"]},
        {"name": "cockpit_door",   "at": [14.85,  0.0, 3.18], "between": ["tactical_spine", "cockpit"]},
        {"name": "airlock_port",   "at": [-1.80,  5.58, 0.85],"between": ["outside", "engineering"]},
        {"name": "airlock_stbd",   "at": [-1.80, -5.58, 0.85],"between": ["outside", "engineering"]},
    ]
    engine_nozzles_list = [
        {"name": "main_port_inner", "point": [-27.6,  3.85, 4.60], "direction": [-1.0, 0.0, 0.0], "radius": 1.42},
        {"name": "main_stbd_inner", "point": [-27.6, -3.85, 4.60], "direction": [-1.0, 0.0, 0.0], "radius": 1.42},
        {"name": "main_port_outer", "point": [-26.2,  8.45, 4.16], "direction": [-1.0, 0.0, 0.0], "radius": 1.54},
        {"name": "main_stbd_outer", "point": [-26.2, -8.45, 4.16], "direction": [-1.0, 0.0, 0.0], "radius": 1.54},
    ]
    thrusters_list = [
        {"name": "rcs_prow_port", "kind": "rcs_quad",   "point": [19.2,  3.6, 3.7], "direction": [0.0,  1.0, 0.0]},
        {"name": "rcs_prow_stbd", "kind": "rcs_quad",   "point": [19.2, -3.6, 3.7], "direction": [0.0, -1.0, 0.0]},
        {"name": "rcs_aft_port",  "kind": "rcs_linear", "point": [-20.4,  9.8, 4.9], "direction": [0.0,  1.0, 0.0]},
        {"name": "rcs_aft_stbd",  "kind": "rcs_linear", "point": [-20.4, -9.8, 4.9], "direction": [0.0, -1.0, 0.0]},
    ]
    ramp_spec = {"hinge_f": -16.5, "hinge_r": 0.0, "hinge_u": 0.0, "width": 4.4, "foot": [-22.6, 0.0, -2.85]}

    report = {
        "name": "halcyon_v6",
        "display_name": "Halcyon V6",
        "manufacturer": "Tessel Yards",
        "hull_registry": "HALCYON // KF-207",
        "class": "corvette",
        "role": "Heavy Multi-Deck Exploration / Gunship Corvette (5-Seat Cockpit)",
        "triangles": total_tris,
        "object_count": len(objs),
        "kit_parts_used": sorted(ty_cache.keys()),
        "sc_ext_greebles_count": len(sc_ext_placed),
        "sc_ext_parts_used": sorted(sc_cache.keys()),
        "sc_ext_placements": sc_ext_placed,
        "materials": sorted(all_mat_names),
        "clearcoat_audit": cc_audit,
        "sightline_audit": sightline_audit,
        "glb": os.path.basename(HALCYON_V6_GLB_PATH),
        "glb_verification": glb_info,
        "length": length,
        "width": width,
        "height": height,
        "gear_m": 2.85,
        "bounds": {
            "f": [round(bmin[0], 2), round(bmax[0], 2)],
            "r": [round(bmin[1], 2), round(bmax[1], 2)],
            "u": [round(bmin[2], 2), round(bmax[2], 2)],
        },
        "hull_box": {
            "middle": [round((bmin[0] + bmax[0]) * 0.5, 2), 0.0, round((bmin[2] + bmax[2]) * 0.5, 2)],
            "half": [round(length * 0.5, 2), round(width * 0.5, 2), round(height * 0.5, 2)],
        },
        "decks": {"lower": 0.0, "upper": 3.20},
        "seat": {"f": 20.15, "r": 0.0, "u": 3.18},
        "pilot_eye": {"f": pilot_eye[0], "r": pilot_eye[1], "u": pilot_eye[2]},
        "stand_by_seat": {"f": 19.25, "r": 0.0, "u": 3.18},
        "boarding_point": {"f": -22.6, "r": 0.0, "u": -2.85},
        "ramp": ramp_spec,
        "ramps": [ramp_spec],
        "cockpit": {
            "type": "5_seat_corvette_cockpit",
            "seat_count": 5,
            "box": {"f": [14.85, 22.3], "r": [-3.2, 3.2], "u": [3.18, 5.45]},
            "pilot_eye": {"f": pilot_eye[0], "r": pilot_eye[1], "u": pilot_eye[2]},
        },
        "walk_bounds": {
            "overall": {"f": [-16.5, 22.3], "r": [-5.0, 5.0], "u": [0.0, 6.0]},
            "rooms": rooms_list,
        },
        "rooms": rooms_list,
        "doors": doors_list,
        "hatches": doors_list,
        "stairs": [{"name": "engineering_mezzanine", "foot": [-5.20, 2.05, 0.0], "head": [-2.50, 2.05, 3.20]}],
        "bunks": [
            {"point": [1.2,  0.95, 0.0], "bed": [1.2,  1.85, 0.55], "faces": [0.0,  1.0, 0.0]},
            {"point": [3.8,  0.95, 0.0], "bed": [3.8,  1.85, 0.55], "faces": [0.0,  1.0, 0.0]},
            {"point": [6.4,  0.95, 0.0], "bed": [6.4,  1.85, 0.55], "faces": [0.0,  1.0, 0.0]},
            {"point": [1.2, -0.95, 0.0], "bed": [1.2, -1.85, 0.55], "faces": [0.0, -1.0, 0.0]},
            {"point": [3.8, -0.95, 0.0], "bed": [3.8, -1.85, 0.55], "faces": [0.0, -1.0, 0.0]},
            {"point": [6.4, -0.95, 0.0], "bed": [6.4, -1.85, 0.55], "faces": [0.0, -1.0, 0.0]},
        ],
        "stations": stations_list,
        "seats": stations_list[:5],
        "components": components_list,
        "systems": components_list,
        "conduits": conduits_list,
        "turrets": [
            {"name": "dorsal_spine",  "mount": [-2.2, 0.0,  8.50], "up": [0.0, 0.0,  1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "tactical_weapons"},
            {"name": "ventral_belly", "mount": [ 2.8, 0.0, -1.66], "up": [0.0, 0.0, -1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "navigator"},
        ],
        "guns": [
            {"name": "chin_casemate_port", "point": [17.0,  4.48, 0.88], "direction": [1.0, 0.0, 0.0]},
            {"name": "chin_casemate_stbd", "point": [17.0, -4.48, 0.88], "direction": [1.0, 0.0, 0.0]},
        ],
        "engine_nozzles": engine_nozzles_list,
        "engines": engine_nozzles_list,
        "thrusters": thrusters_list,
        "lights": [
            {"kind": "cockpit", "point": [18.8, 0.0, 5.25]},
            {"kind": "cabin",   "point": [ 5.5, 0.0, 5.40]},
            {"kind": "engine",  "point": [-5.5, 0.0, 5.70]},
            {"kind": "cargo",   "point": [-13.5, 0.0, 2.70]},
            {"kind": "landing", "point": [26.8,  0.30, 3.30]},
            {"kind": "landing", "point": [26.8, -0.30, 3.30]},
        ],
    }

    if export_glb:
        with open(HALCYON_V6_REPORT_PATH, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
        print(
            f"[build_halcyon_v6] COMPLETE: {length}m L x {width}m W x {height}m H | "
            f"{total_tris:,d} tris | {len(sc_ext_placed)} sc_ext_* flush/recessed greebles | "
            f"clearcoat_pass={cc_audit['zero_clearcoat_pass']} ({cc_audit['checked_bsdf']} BSDFs) | "
            f"sightline_clear={sightline_audit['unobstructed_pct']}% (pass={sightline_audit['pass_100pct_clear']}) | "
            f"{glb_info.get('file_bytes', 0) // 1024:,d} KB -> {HALCYON_V6_GLB_PATH}",
            flush=True,
        )

    return objs, report


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    build_halcyon_v6_scene(scene, export_glb=True)


if __name__ == "__main__":
    main()
