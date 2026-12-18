#!/usr/bin/env python3
"""Kestrel V6 — Varda Aerospace (~34 m) Star-Citizen Polaris-Grade Asymmetric Twin-Boom Stealth Gunship.

Track S6C Upgrade of Company #2 (`Varda Aerospace` `va_*` kit + Track S5 4K Paneling PBR & `sc_ext_*` GLBs):
  - PRESERVES Kestrel V5's bold, beloved asymmetric twin-boom stealth recon/strike silhouette:
      * Port Predatory Tandem Twin-Seat Stealth Cockpit & Recon Boom (Y_bl = +3.80 m, X -> +17.8 m)
        now upgraded with a unified frameless F-22/Eclipse-style stealth tandem bubble canopy
        (ZERO forward center mullion, 100% UNOBSTRUCTED pilot BVH sightline, Backfacing optical glass!)
      * Starboard Heavy Asymmetric Weapons & Long-Range E-WAR Sensor Boom (Y_bl = -4.80 m, X -> +13.6 m)
        with chin EO/IR turret, twin nose rail/autocannons, paired cowled plasma cannons, splayed
        ventral 4x AIM-90 stealth missile bay, and towering folding E-WAR radar blade fin (Z -> +5.55 m)
      * Curved Central Armored Spine housing the full walkable Varda Stealth Ops Cabin (`va_int_*` +
        `va_sys_*` 6x pull-out S1 rack + S2 Engine Manifold + Jump Spool + ventral airlock/ladder)
      * Dramatic 2.2:1 Asymmetric Crescent Gull Wings (18.2 m Starboard recon scythe w/ drop-pod +
        10.9 m Port strike winglet w/ twin slung missiles), staggered twin 2D vectoring nozzles w/
        YF-23 scorched blast trough, canted V-tail fin & 4 grounded stealth struts (Z = -1.650 m)
  - 4K STAR-CITIZEN POLARIS PANELING PBR (DirectX -> OpenGL Normal G-Flip, STRICT Coat Weight = 0.0!):
      * Dead-matte Have-Glass carbon-graphite (`#242931`, `sc_hull_panel_dark_4k`)
      * Gunship titanium-slate stepped armor (`#3A414D`, `sc_hull_panel_dark_4k` lifted)
      * Cool stealth light-slate titanium trim & chines (`sc_hull_panel_light_4k`)
      * Restrained muted Varda steel-blue tactical markings (`#365169`, ZERO toy orange, ZERO olive!)
      * Recessed dark RAM mechanical channels (`sc_hull_greeble_trim_4k`)
      * Dead-matte weathered registry stencil `KESTREL // VA-11`
  - FLUSH & RECESSED 3D SURFACE GRANULARITY (34 `sc_ext_*` GLBs — ZERO chunky raised blocks!):
      * Genuine carved 3D recessed dorsal machinery channels on the Central Spine, Port Boom aft
        deck, Starboard Boom aft/fore decks & wing roots — dropping `sc_ext_truss_cutout_bay_4m`,
        `sc_ext_dorsal_pipe_trench_4m`, `sc_ext_cooling_slit_trench_4m`, `sc_ext_vent_exhaust_grille_2m`,
        `sc_ext_rcs_quad_cluster_1m` & `sc_ext_chaff_flare_dispenser_1m` FLUSH (`+/-2-5 cm`) so
        mechanical trusses, conduits & warm-amber cooling slits sit BELOW the hull skin!
      * Surface plates, hatches, AESA SLAR arrays, ribs & nav slits compressed in Z (`0.25-0.44x`)
        and BVH-snapped cleanly to exact airframe surface normals!
  - Exports strictly inside `SourceAssets/generated/ships_v6/kestrel_v6/`:
      * `kestrel_v6.glb`
      * `kestrel_v6_report.json` (`SpaceShipSystems.cpp` compatible + Clearcoat=0 & BVH sightline audits)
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

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

from loc_kit.geom import PROJECT, export_objs_glb  # noqa: E402
from ship_kits.exterior_paneling_kit import (  # noqa: E402
    EXT_KIT_OUT_DIR,
    audit_materials_zero_clearcoat,
    build_sc_exterior_materials,
    make_sc_4k_panel_material,
)
from ship_kits.ship_materials_lib import (  # noqa: E402
    _draw_text,
    _fill_rect,
    _make_atlas_material,
    _save_png_u8,
    _stroke_rect,
)
from ship_kits.va_materials_lib import (  # noqa: E402
    VA_SLOTS,
    VardaKitBuilder,
    build_varda_aerospace_materials,
)
from ship_kits.varda_aerospace_kit import (  # noqa: E402
    build_part as build_va_part,
    inspect_glb_materials,
)
from ships.build_wyvern_v6 import (  # noqa: E402
    _build_crystal_canopy_shader,
    _zero_all_clearcoat,
    audit_cockpit_sightline,
    audit_scene_clearcoat,
    load_sc_ext_glb_mesh,
    place_sc_greeble_on_surface,
)

KESTREL_V6_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v6", "kestrel_v6")
KESTREL_V6_GLB_PATH = os.path.join(KESTREL_V6_OUT_DIR, "kestrel_v6.glb")
KESTREL_V6_REPORT_PATH = os.path.join(KESTREL_V6_OUT_DIR, "kestrel_v6_report.json")
KESTREL_V6_DECAL_PATH = os.path.join(KESTREL_V6_OUT_DIR, "kestrel_v6_registry_decal.png")

# Ground & Coordinate Constants (Blender: +X Forward, +Y Port/Left, -Y Starboard/Right, +Z Up)
GROUND_Z = -1.65
PORT_BOOM_Y = +3.80   # r = -3.80 m Port in Unreal ship-space
STBD_BOOM_Y = -4.80   # r = +4.80 m Starboard in Unreal ship-space

KESTREL_V6_SLOTS: list[str] = list(VA_SLOTS) + ["va_kestrel_registry"]


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _tune_ao_distance(mat: bpy.types.Material, dist: float) -> None:
    if not mat.use_nodes or mat.node_tree is None:
        return
    for n in mat.node_tree.nodes:
        if n.type == "AMBIENT_OCCLUSION" and n.inputs.get("Distance") is not None:
            n.inputs["Distance"].default_value = dist


class KestrelV6Builder(VardaKitBuilder):
    """VardaKitBuilder extended with Kestrel V6's dead-matte weathered hull registry stencil slot."""

    def __init__(self, name: str):
        super().__init__(name)
        self.slots = list(KESTREL_V6_SLOTS)
        self.slot_idx = {s: i for i, s in enumerate(self.slots)}

    def registry_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        facing: str = "+Z",
        tilt_x: float = 0.0,
        yaw_z: float = 0.0,
        roll_y: float = 0.0,
    ) -> None:
        self._atlas_quad(
            center, width, height, "va_kestrel_registry",
            (0.01, 0.02, 0.99, 0.98), facing, tilt_x, yaw_z, roll_y,
        )


# ---------------------------------------------------------------------------
# 4K Polaris Have-Glass Stealth Material Suite (STRICT Coat Weight = 0.0!)
# ---------------------------------------------------------------------------

def _build_crystal_hud_glass(mat: bpy.types.Material) -> None:
    """Ultra-clear dichroic optical HUD combiner glass (ZERO milky glaze hiding emerald reticle!)."""
    mat.use_nodes = True
    mat.roughness = 0.02
    mat.metallic = 0.0
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.86, 0.96, 0.94, 1.0)
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value = (0.14, 0.34, 0.30, 1.0)
    gl.inputs["Roughness"].default_value = 0.03
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.06
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(gl.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def build_kestrel_v6_materials(out_dir: str = KESTREL_V6_OUT_DIR) -> tuple[dict[str, bpy.types.Material], dict[str, bpy.types.Material]]:
    """Builds Kestrel V6's 4K Star-Citizen Polaris Have-Glass stealth PBR suite & matched `sc_ext_*` shaders.

    STRICT Coat Weight = 0.0 EVERYWHERE, ZERO toy orange, ZERO olive/cream camo!
    """
    os.makedirs(out_dir, exist_ok=True)
    decal_path = os.path.join(out_dir, "kestrel_v6_registry_decal.png")

    # 1. Dead-matte weathered Have-Glass registry stencil: KESTREL // VA-11
    w, h = 1024, 256
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    arr[:, :] = (39, 44, 52)  # Dead-matte Have-Glass carbon-graphite (#242931 lifted slightly for AgX)
    _stroke_rect(arr, 10, 10, w - 10, h - 10, (92, 102, 114), t=5)
    _fill_rect(arr, 22, 22, 74, h - 22, (56, 84, 110))      # Muted Varda steel-blue tactical bar
    _fill_rect(arr, 84, 22, 100, h - 22, (132, 140, 150))   # Cool stealth light-slate trim
    _draw_text(arr, "KESTREL // VA-11", 122, 50, scale=8, col=(204, 210, 218))
    _fill_rect(arr, 122, 134, w - 34, 140, (56, 84, 110))
    _draw_text(arr, "VARDA AEROSPACE // RECON STRIKE", 122, 166, scale=4, col=(144, 154, 166))
    rng = np.random.default_rng(61105)
    arr = np.clip(arr.astype(np.float32) + rng.normal(0.0, 6.5, size=(h, w, 1)), 0, 255).astype(np.uint8)
    _save_png_u8(decal_path, arr)

    raw_va = build_varda_aerospace_materials(livery="stealth", wear=0.14)
    out: dict[str, bpy.types.Material] = {}
    for slot, orig in raw_va.items():
        mname = f"KES6_{slot}"
        old = bpy.data.materials.get(mname)
        if old is not None:
            try:
                bpy.data.materials.remove(old)
            except Exception:
                pass
        m = orig.copy()
        m.name = mname
        if m.use_nodes and m.node_tree is not None:
            is_glass = "glass" in slot or "canopy" in slot
            is_emi = slot.startswith("va_emi_") or slot == "va_ui_mfd"
            for n in m.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    _zero_all_clearcoat(m)
                    if not is_glass and not is_emi and n.inputs.get("Specular IOR Level") is not None:
                        n.inputs["Specular IOR Level"].default_value = min(
                            float(n.inputs["Specular IOR Level"].default_value), 0.34
                        )
                    if slot == "va_decal_stencil":
                        n.inputs["Roughness"].default_value = 0.74
                        if n.inputs.get("Emission Strength") is not None:
                            n.inputs["Emission Strength"].default_value = 0.0
        out[slot] = m

    # === 2. ALL EXTERIOR HULL FACETS -> TRACK S5 4K PANELING PBR (DirectX -> OpenGL G-Flipped!) ===
    # Primary Dead-Matte Have-Glass Carbon-Graphite (#242931) — 6.6 m cohesive stealth tile scale
    out["va_hull_stealth_carbon"] = make_sc_4k_panel_material(
        "KES6_va_hull_stealth_carbon", "sc_hull_panel_dark_4k",
        tint=(0.27, 0.31, 0.37), uv_scale=0.30,
        rough_min=0.58, rough_max=0.76, metallic_scale=0.72, metallic_bias=0.06,
        specular=0.28, normal_strength=1.24, ao_strength=0.60, edge_wear=0.26, micro_bump=0.07,
    )
    # Secondary Gunship Titanium-Slate Stepped Armor (#3A414D) — crisp tonal step vs Have-Glass core!
    out["va_hull_obsidian_slate"] = make_sc_4k_panel_material(
        "KES6_va_hull_obsidian_slate", "sc_hull_panel_dark_4k",
        tint=(0.54, 0.60, 0.70), uv_scale=0.32,
        rough_min=0.52, rough_max=0.72, metallic_scale=0.90, metallic_bias=0.10,
        specular=0.30, normal_strength=1.20, ao_strength=0.54, edge_wear=0.24, micro_bump=0.07,
    )
    # Cool Stealth Light-Slate Titanium Trim & Leading Chines (#7D8692)
    out["va_hull_titanium_silver"] = make_sc_4k_panel_material(
        "KES6_va_hull_titanium_silver", "sc_hull_panel_light_4k",
        tint=(0.64, 0.69, 0.76), uv_scale=0.32,
        rough_min=0.48, rough_max=0.66, metallic_scale=0.96, metallic_bias=0.10,
        specular=0.32, normal_strength=1.14, ao_strength=0.50, edge_wear=0.20, micro_bump=0.06,
    )
    # Restrained Muted Varda Steel-Blue Tactical Markings (#365169) — ZERO toy orange, ZERO bright gold!
    out["va_accent_cobalt"] = make_sc_4k_panel_material(
        "KES6_va_accent_cobalt", "sc_hull_panel_light_4k",
        tint=(0.17, 0.30, 0.46), uv_scale=0.36,
        rough_min=0.58, rough_max=0.76, metallic_scale=0.44, metallic_bias=0.04,
        specular=0.26, normal_strength=1.04, ao_strength=0.54, edge_wear=0.18, micro_bump=0.06,
    )
    out["va_accent_gold"] = make_sc_4k_panel_material(
        "KES6_va_accent_gold", "sc_hull_panel_light_4k",
        tint=(0.19, 0.32, 0.47), uv_scale=0.36,
        rough_min=0.58, rough_max=0.76, metallic_scale=0.46, metallic_bias=0.04,
        specular=0.26, normal_strength=1.04, ao_strength=0.54, edge_wear=0.18, micro_bump=0.06,
    )
    # Recessed Dark RAM Mechanical Trench & Intake Cavity Lining (4K Hard-Surface Greeble Trim!)
    out["va_armor_ram_dark"] = make_sc_4k_panel_material(
        "KES6_va_armor_ram_dark", "sc_hull_greeble_trim_4k",
        tint=(0.20, 0.23, 0.28), uv_scale=0.42,
        rough_min=0.64, rough_max=0.80, metallic_scale=0.78, metallic_bias=0.04,
        specular=0.25, normal_strength=1.28, ao_strength=0.64, edge_wear=0.16, micro_bump=0.08,
    )

    for k in (
        "va_hull_stealth_carbon",
        "va_hull_obsidian_slate",
        "va_hull_titanium_silver",
        "va_accent_cobalt",
        "va_accent_gold",
        "va_armor_ram_dark",
    ):
        _tune_ao_distance(out[k], 0.56)

    # Crystal-clear smoked stealth canopy outside + 97% clear reflection-free inside POV!
    _build_crystal_canopy_shader(out["va_canopy_gold_glass"], stealth_tint=True)
    _build_crystal_hud_glass(out["va_glass_sapphire"])

    # Matte weathered KESTREL // VA-11 registry stencil
    reg_mat = _make_atlas_material(
        "KES6_va_kestrel_registry",
        decal_path,
        emission_strength=0.0,
        roughness=0.74,
        base_mult=0.92,
    )
    if reg_mat.use_nodes:
        for n in reg_mat.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                if n.inputs.get("Specular IOR Level") is not None:
                    n.inputs["Specular IOR Level"].default_value = 0.22
    _zero_all_clearcoat(reg_mat)
    out["va_kestrel_registry"] = reg_mat

    # === 3. MATCHED `sc_ext_*` 4K GREEBLE SHADER SUITE (1-to-1 Varda Have-Glass Calibration!) ===
    sc_base = build_sc_exterior_materials()
    sc_mats: dict[str, bpy.types.Material] = dict(sc_base)
    sc_mats["sc_ext_armor_dark"] = make_sc_4k_panel_material(
        "KES6_SC_sc_ext_armor_dark", "sc_hull_panel_dark_4k",
        tint=(0.26, 0.30, 0.36), uv_scale=0.36,
        rough_min=0.58, rough_max=0.76, metallic_scale=0.72, metallic_bias=0.06,
        specular=0.28, normal_strength=1.24, ao_strength=0.60, edge_wear=0.26, micro_bump=0.07,
    )
    sc_mats["sc_ext_armor_slate"] = make_sc_4k_panel_material(
        "KES6_SC_sc_ext_armor_slate", "sc_hull_panel_dark_4k",
        tint=(0.52, 0.58, 0.68), uv_scale=0.38,
        rough_min=0.52, rough_max=0.72, metallic_scale=0.90, metallic_bias=0.10,
        specular=0.30, normal_strength=1.20, ao_strength=0.56, edge_wear=0.24, micro_bump=0.07,
    )
    sc_mats["sc_ext_armor_light"] = make_sc_4k_panel_material(
        "KES6_SC_sc_ext_armor_light", "sc_hull_panel_light_4k",
        tint=(0.64, 0.69, 0.76), uv_scale=0.36,
        rough_min=0.50, rough_max=0.68, metallic_scale=0.92, metallic_bias=0.10,
        specular=0.30, normal_strength=1.14, ao_strength=0.52, edge_wear=0.20, micro_bump=0.06,
    )
    sc_mats["sc_ext_armor_stripe_blue"] = make_sc_4k_panel_material(
        "KES6_SC_sc_ext_armor_stripe_blue", "sc_hull_panel_light_4k",
        tint=(0.17, 0.30, 0.46), uv_scale=0.40,
        rough_min=0.58, rough_max=0.76, metallic_scale=0.44, metallic_bias=0.04,
        specular=0.26, normal_strength=1.04, ao_strength=0.54, edge_wear=0.18, micro_bump=0.06,
    )
    # Crisp Polaris warm-amber recessed thermal cooling slits visible inside carved trenches in daylight!
    if "sc_ext_emi_slit_amber" in sc_mats and sc_mats["sc_ext_emi_slit_amber"].use_nodes:
        for n in sc_mats["sc_ext_emi_slit_amber"].node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED" and n.inputs.get("Emission Strength") is not None:
                n.inputs["Emission Strength"].default_value = 9.0

    for m in list(out.values()) + list(sc_mats.values()):
        _zero_all_clearcoat(m)

    return out, sc_mats


# ---------------------------------------------------------------------------
# BVH Flush & Recessed Surface-Snap Engine for `sc_ext_*` GLBs
# ---------------------------------------------------------------------------

def build_mesh_bvh(obj: bpy.types.Object) -> BVHTree:
    bpy.context.view_layer.update()
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return bvh


def snap_sc_ext_on_bvh(
    scene: bpy.types.Scene,
    bvh: BVHTree,
    part_id: str,
    name: str,
    sc_mats: dict[str, bpy.types.Material],
    cache: dict[str, bpy.types.Mesh],
    ray_origin: tuple[float, float, float],
    ray_dir: tuple[float, float, float],
    scale: float | tuple[float, float, float] = 1.0,
    z_ratio: float = 0.38,
    fwd_hint: tuple[float, float, float] = (1.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
    sink: float = 0.032,
    prefix: str = "kes6_sc",
) -> bpy.types.Object | None:
    """Casts ray onto hull BVH and seats a FLUSH or RECESSED Track S5 `sc_ext_*.glb`
    cleanly onto the exact surface point & normal with compressed Z-relief (`z_ratio`)!"""
    ro = Vector(ray_origin)
    rd = Vector(ray_dir).normalized()
    hit_loc, hit_norm, _idx, _dist = bvh.ray_cast(ro, rd)
    if hit_loc is None or hit_norm is None:
        print(f"[{prefix}] WARN: BVH ray miss for {name} ({part_id}) from {ray_origin} dir {ray_dir}", flush=True)
        return None

    n = hit_norm.normalized()
    if n.dot(rd) > 0.0:
        n = -n

    fh = Vector(fwd_hint)
    x_ax = fh - n * fh.dot(n)
    if x_ax.length < 1e-4:
        alt = Vector((0.0, 1.0, 0.0)) if abs(n.x) > 0.9 else Vector((1.0, 0.0, 0.0))
        x_ax = alt - n * alt.dot(n)
    x_ax.normalize()
    y_ax = n.cross(x_ax).normalized()
    x_ax = y_ax.cross(n).normalized()

    rot_m = Matrix((
        (x_ax.x, y_ax.x, n.x),
        (x_ax.y, y_ax.y, n.y),
        (x_ax.z, y_ax.z, n.z),
    ))
    if abs(yaw_deg) > 1e-4:
        rot_m = rot_m @ Matrix.Rotation(math.radians(yaw_deg), 3, "Z")

    mesh = load_sc_ext_glb_mesh(part_id, sc_mats, cache, prefix=prefix)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = hit_loc - n * sink
    obj.rotation_euler = rot_m.to_euler("XYZ")
    if isinstance(scale, (int, float)):
        s = float(scale)
        obj.scale = (s, s, s * z_ratio)
    else:
        obj.scale = (float(scale[0]), float(scale[1]), float(scale[2]))
    return obj


def _add_thick_ribbon(
    b: KestrelV6Builder,
    outer_rows: list[list[tuple[float, float, float]]],
    inner_rows: list[list[tuple[float, float, float]]],
    mat: str,
    bucket: str = "plate",
    cap_start: bool = True,
    cap_end: bool = True,
) -> None:
    if len(outer_rows) < 2 or len(outer_rows) != len(inner_rows):
        return
    closed_secs = [list(o_row) + list(reversed(i_row)) for o_row, i_row in zip(outer_rows, inner_rows)]
    b.loft_sections(closed_secs, mat=mat, bucket=bucket, cap_start=cap_start, cap_end=cap_end, closed_ring=True)


# ---------------------------------------------------------------------------
# 1. CENTRAL ARMORED SPINE WITH CARVED 3D RECESSED DORSAL MACHINERY TRENCH
# ---------------------------------------------------------------------------

def _build_central_armored_spine(b: KestrelV6Builder) -> None:
    """Sculpts Kestrel V6's curved central fuselage bridge with a TRUE 3D RECESSED central dorsal
    machinery channel (framed by twin sleek stepped gunship-slate carapace shoulders!).

    Strictly hollow around walkable Varda Stealth Ops Cabin cavity:
      X in [-6.85, +5.25], Y in [-1.82, +2.05], Z in [-0.26, +2.74]
    """
    # Cross-section stations: (x, y_port_out, y_stbd_out, z_belly, z_chine, z_trench_bed, y_in_p, y_in_s, z_in_bot, z_in_top)
    # Note the flat recessed dorsal trench bed across Y in [-0.66, +0.66] at z_trench_bed!
    cabin_stations = [
        (-7.60, +3.65, -3.95, -0.46, +0.62, +3.02, +1.86, -1.86, -0.28, +2.76),
        (-5.20, +3.85, -4.15, -0.52, +0.58, +3.14, +1.86, -1.86, -0.28, +2.76),
        (-1.80, +3.95, -4.25, -0.54, +0.56, +3.20, +2.06, -1.86, -0.28, +2.76),
        (+1.80, +3.90, -4.10, -0.52, +0.56, +3.18, +2.06, -1.86, -0.28, +2.76),
        (+4.80, +3.75, -3.75, -0.48, +0.54, +3.04, +1.86, -1.86, -0.28, +2.76),
        (+6.20, +3.45, -3.15, -0.38, +0.52, +2.72, +1.65, -1.55, -0.24, +2.65),
    ]

    def _hollow_ring(st: tuple[float, ...]) -> list[tuple[float, float, float]]:
        x, yp, ys, zb, zc, zt, yip, yis, zib, zit = st
        outer = [
            (x, ys * 0.48, zb),
            (x, ys * 0.88, zb + 0.24),
            (x, ys,        zc),
            (x, ys * 0.86, zc + 1.15),
            (x, ys * 0.48, zt - 0.10),
            (x, -0.68,     zt),
            (x, +0.68,     zt),
            (x, yp * 0.48, zt - 0.08),
            (x, yp * 0.86, zc + 1.12),
            (x, yp,        zc),
            (x, yp * 0.88, zb + 0.24),
            (x, yp * 0.48, zb),
        ]
        inner = [
            (x, yip, zib),
            (x, yip, zit),
            (x, 0.0, zit + 0.04),
            (x, yis, zit),
            (x, yis, zib),
        ]
        return outer + inner

    b.loft_sections(
        [_hollow_ring(st) for st in cabin_stations],
        mat="va_hull_stealth_carbon",
        bucket="heavy",
        cap_start=True,
        cap_end=True,
    )

    def _interp_spine(xv: float) -> tuple[float, float, float]:
        for i in range(len(cabin_stations) - 1):
            a, c = cabin_stations[i], cabin_stations[i + 1]
            if a[0] <= xv <= c[0]:
                t = (xv - a[0]) / max(1e-6, c[0] - a[0])
                return (_lerp(a[1], c[1], t), _lerp(a[2], c[2], t), _lerp(a[5], c[5], t))
        s = cabin_stations[0] if xv < cabin_stations[0][0] else cabin_stations[-1]
        return (s[1], s[2], s[5])

    # Dark recessed RAM mechanical bed lining the carved central dorsal spine channel!
    bed_o, bed_i = [], []
    for xv in (-7.20, -5.20, -1.80, +1.80, +4.65):
        _yp, _ys, zt = _interp_spine(xv)
        bed_i.append([(xv, -0.66, zt - 0.01), (xv, +0.66, zt - 0.01)])
        bed_o.append([(xv, -0.64, zt + 0.015), (xv, +0.64, zt + 0.015)])
    _add_thick_ribbon(b, bed_o, bed_i, mat="va_armor_ram_dark", bucket="mech")

    # TWIN SLEEK STEPPED DORSAL CARAPACE ARMOR SHOULDERS FLANKING THE CARVED CENTRAL TRENCH!
    # Raised +0.145 m above the recessed trench floor (Y = +/-0.62 .. +/-2.15) so `sc_ext_*` pipe,
    # Warren truss & warm-amber cooling trenches drop DOWN INSIDE with flush rims & recessed internals!
    for sy in (-1.0, +1.0):
        for x0, x1, m_slot in (
            (-7.25, -4.15, "va_hull_obsidian_slate"),
            (-3.95, +0.15, "va_hull_obsidian_slate"),
            (+0.35, +4.45, "va_hull_titanium_silver" if sy < 0 else "va_hull_obsidian_slate"),
        ):
            po, pi = [], []
            for xv in (x0, (x0 + x1) * 0.5, x1):
                yp, ys, zt = _interp_spine(xv)
                y_sh = abs(yp if sy > 0 else ys) * 0.50
                ri = [(xv, sy * 0.62, zt - 0.015), (xv, sy * y_sh, zt - 0.14), (xv, sy * (y_sh + 0.34), zt - 0.30)]
                ro = [(xv, sy * 0.68, zt + 0.142), (xv, sy * (y_sh + 0.05), zt + 0.068), (xv, sy * (y_sh + 0.38), zt - 0.18)]
                if sy < 0:
                    ri.reverse()
                    ro.reverse()
                pi.append(ri)
                po.append(ro)
            _add_thick_ribbon(b, po, pi, mat=m_slot, bucket="plate")

        # Sleek sawtooth RAM stealth expansion seam trim & razor muted steel-blue tactical stripe!
        b.sawtooth_edge((-1.40, sy * 2.02, +3.18), 9.4, tooth_w=0.34, tooth_d=0.12, thick=0.020,
                        mat="va_hull_titanium_silver", rot=(0.0, 0.0, 0.0 if sy > 0 else math.pi))
        b.box((-1.50, sy * 1.16, +3.305), (8.20, 0.22, 0.022), "va_accent_cobalt", bucket="fine")

    # Forward & Aft transverse beveled armor bridge bulkheads closing the dorsal trench cleanly!
    b.chamfer_box((+4.58, 0.0, +3.16), (0.36, 1.44, 0.18), cut=0.05, mat="va_hull_obsidian_slate", bucket="mech")
    b.chamfer_box((-7.36, 0.0, +3.10), (0.36, 1.44, 0.18), cut=0.05, mat="va_hull_obsidian_slate", bucket="mech")

    # Crisp weathered matte registry stencil on port dorsal carapace shoulder (`KESTREL // VA-11`)!
    b.registry_quad((+2.15, +1.42, +3.305), 2.55, 0.64, facing="+Z", tilt_x=-0.04, yaw_z=0.0)

    # 2. SCULPTED SOLID FORWARD CENTRAL PROW FAIRING (X = +5.95 .. +10.65)
    fwd_center_secs = [
        [
            (+5.95, -3.05, -0.38), (+5.95, -3.35, +0.52), (+5.95, -2.55, +1.96),
            (+5.95,  0.00, +2.84), (+5.95, +2.75, +2.02), (+5.95, +3.55, +0.52), (+5.95, +3.05, -0.38),
        ],
        [
            (+7.80, -2.40, -0.26), (+7.80, -2.75, +0.44), (+7.80, -1.90, +1.46),
            (+7.80,  0.20, +2.08), (+7.80, +2.65, +1.50), (+7.80, +3.18, +0.44), (+7.80, +2.68, -0.26),
        ],
        [
            (+9.45, -1.62, -0.14), (+9.45, -1.98, +0.34), (+9.45, -1.28, +0.94),
            (+9.45,  0.40, +1.28), (+9.45, +2.45, +1.02), (+9.45, +2.90, +0.36), (+9.45, +2.28, -0.14),
        ],
        [
            (+10.65, -0.85, +0.04), (+10.65, -1.15, +0.26), (+10.65, -0.55, +0.50),
            (+10.65, +0.55, +0.62), (+10.65, +1.85, +0.52), (+10.65, +2.15, +0.26), (+10.65, +1.55, +0.04),
        ],
    ]
    b.loft_sections(fwd_center_secs, mat="va_hull_obsidian_slate", bucket="heavy", cap_start=True, cap_end=True)

    # Razor brushed-titanium leading edge brow + ultra-flush 3 cm stealth steel-blue chevron band!
    b.beam((+10.65, -1.12, +0.26), (+10.65, +2.12, +0.26), 0.13, 0.16, "va_hull_titanium_silver", bucket="heavy")
    b.box((+9.15, +0.30, +1.36), (1.10, 2.05, 0.025), "va_accent_cobalt", bucket="fine", rot=(0.0, 0.34, 0.0))

    # 3. AFT ENGINE TRANSITION TAIL & STAGGERED YF-23 BLAST TROUGH (X = -12.9 .. -7.5)
    aft_center_secs = [
        [
            (-7.50, -3.90, -0.44), (-7.50, -4.10, +0.62), (-7.50, -3.10, +2.05),
            (-7.50,  0.00, +3.02), (-7.50, +3.00, +2.05), (-7.50, +3.70, +0.62), (-7.50, +3.50, -0.44),
        ],
        [
            (-9.60, -3.95, -0.24), (-9.60, -4.25, +0.68), (-9.60, -3.35, +1.85),
            (-9.60,  0.00, +2.68), (-9.60, +3.25, +1.88), (-9.60, +3.85, +0.66), (-9.60, +3.55, -0.26),
        ],
        [
            (-11.40, -3.75, +0.02), (-11.40, -4.15, +0.76), (-11.40, -3.20, +1.62),
            (-11.40,  0.20, +2.12), (-11.40, +3.30, +1.70), (-11.40, +3.85, +0.64), (-11.40, +3.45, -0.06),
        ],
        [
            (-12.90, -1.45, +0.28), (-12.90, -2.05, +0.72), (-12.90, -1.25, +1.34),
            (-12.90, +1.10, +1.68), (-12.90, +3.20, +1.48), (-12.90, +3.65, +0.62), (-12.90, +3.25, +0.08),
        ],
    ]
    b.loft_sections(aft_center_secs, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

    # YF-23 Black Widow-style scorched heat-blued blast trough deck behind staggered Starboard 2D nozzle!
    b.chamfer_box((-13.45, -3.45, +0.44), (2.40, 1.85, 0.22), cut=0.12, mat="va_titanium_heatblued", bucket="heavy")
    for sy_rib in (-4.28, -2.62):
        b.chamfer_box((-13.40, sy_rib, +0.66), (2.30, 0.20, 0.36), cut=0.05, mat="va_armor_ram_dark", bucket="mech")

    # 4. VENTRAL BELLY KEEL ARMOR & AIRLOCK COLLAR WELL (strictly below cabin floor Z = -0.26)
    b.chamfer_box((-0.6, 0.0, -0.54), (11.6, 3.50, 0.24), cut=0.24, mat="va_armor_ram_dark", bucket="heavy")
    b.chamfer_box((+4.20, +0.20, -0.56), (2.40, 2.40, 0.20), cut=0.32, mat="va_hull_obsidian_slate", bucket="mech")


# ---------------------------------------------------------------------------
# 2. PORT TANDEM COCKPIT BOOM (UNIFIED FRAMELESS STEALTH CANOPY + RECESSED DECK!)
# ---------------------------------------------------------------------------

def _build_port_tandem_cockpit_boom(b: KestrelV6Builder) -> None:
    """Sculpts Kestrel V6's signature PORT Predatory Tandem Cockpit & Recon Boom (Y_bl = +3.80 m).

    Upgrades over V5:
      - Unified continuous F-22/Aegis-Eclipse frameless stealth tandem bubble canopy spanning BOTH
        Pilot & WSO stations seamlessly (ZERO awkward mid-canopy step, ZERO front mullion bar ->
        100% UNOBSTRUCTED pilot BVH sightline across yaw [-24,+24], pitch [-6,+14]!)
      - Carved recessed aft dorsal machinery channel flanked by sleek stepped titanium-slate coaming
        rails so Warren trusses, exhaust grilles & cooling slits sit FLUSH & RECESSED below the rim!
    """
    yc = PORT_BOOM_Y  # +3.80 m

    # 1. RAZOR-TAPERED COMPOUND-CURVED STEALTH NOSE CONE (X = +12.35 .. +17.80 m)
    nose_secs = [
        [
            (+12.35, yc - 0.88, -0.18), (+12.35, yc - 1.18, +0.44), (+12.35, yc - 0.86, +1.06),
            (+12.35, yc,        +1.14), (+12.35, yc + 0.86, +1.06), (+12.35, yc + 1.18, +0.44),
            (+12.35, yc + 0.88, -0.18),
        ],
        [
            (+14.40, yc - 0.62, -0.06), (+14.40, yc - 0.96, +0.42), (+14.40, yc - 0.60, +0.86),
            (+14.40, yc,        +0.94), (+14.40, yc + 0.60, +0.86), (+14.40, yc + 0.96, +0.42),
            (+14.40, yc + 0.62, -0.06),
        ],
        [
            (+16.35, yc - 0.30, +0.12), (+16.35, yc - 0.56, +0.42), (+16.35, yc - 0.30, +0.65),
            (+16.35, yc,        +0.71), (+16.35, yc + 0.30, +0.65), (+16.35, yc + 0.56, +0.42),
            (+16.35, yc + 0.30, +0.12),
        ],
        [
            (+17.80, yc - 0.04, +0.34), (+17.80, yc - 0.14, +0.44), (+17.80, yc - 0.05, +0.52),
            (+17.80, yc,        +0.54), (+17.80, yc + 0.05, +0.52), (+17.80, yc + 0.14, +0.44),
            (+17.80, yc + 0.04, +0.34),
        ],
    ]
    b.loft_sections(nose_secs, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

    # Brushed dull titanium knife-edge nose chines + pitot probe + flush steel-blue nose band + registry!
    for sy in (-1.0, 1.0):
        b.beam((+12.40, yc + sy * 1.18, +0.44), (+16.35, yc + sy * 0.56, +0.42), 0.10, 0.11,
               "va_hull_titanium_silver", bucket="heavy")
        b.beam((+16.35, yc + sy * 0.56, +0.42), (+17.80, yc + sy * 0.14, +0.44), 0.072, 0.080,
               "va_hull_titanium_silver", bucket="mech")
    b.cylinder((+18.22, yc, +0.44), 0.025, 0.88, "va_titanium_bare", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    # Ultra-flush 3 cm stealth steel-blue nose chevron band (NOT a thick raised brick!)
    b.chamfer_box((+14.15, yc, +0.94), (1.35, 0.86, 0.036), cut=0.015, mat="va_accent_cobalt", bucket="plate", rot=(0.0, 0.11, 0.0))
    b.registry_quad((+13.95, yc + 0.80, +0.74), 1.85, 0.44, facing="+Y", tilt_x=-0.42, yaw_z=-0.16)

    # 2. HOLLOW U-SHAPED TANDEM COCKPIT TUB (X = +5.10 .. +12.40 m, OPEN ABOVE SILL!)
    tub_stations = [
        # (x,   y_out, z_bel, z_ch,  z_sill, y_in, z_fl)
        (+5.10, 1.48, -0.34, +0.52, +1.40,  0.80, +0.40),
        (+7.20, 1.44, -0.32, +0.52, +1.32,  0.80, +0.42),
        (+9.20, 1.36, -0.28, +0.48, +1.18,  0.78, +0.18),
        (+11.20, 1.26, -0.22, +0.46, +1.08, 0.76, +0.18),
        (+12.40, 1.18, -0.18, +0.44, +1.06, 0.72, +0.18),
    ]

    def _tub_ring(st: tuple[float, ...]) -> list[tuple[float, float, float]]:
        x, yo, zb, zc, zs, yi, zf = st
        return [
            (x, yc - yi,        zs),
            (x, yc - yo * 0.78, zs + 0.03),
            (x, yc - yo,        zc),
            (x, yc - yo * 0.78, zb + 0.12),
            (x, yc,             zb),
            (x, yc + yo * 0.78, zb + 0.12),
            (x, yc + yo,        zc),
            (x, yc + yo * 0.78, zs + 0.03),
            (x, yc + yi,        zs),
            (x, yc + yi,        zf),
            (x, yc - yi,        zf),
        ]

    b.loft_sections([_tub_ring(st) for st in tub_stations], mat="va_hull_stealth_carbon", bucket="heavy",
                    cap_start=True, cap_end=True)

    # Sleek titanium cockpit sill rails & outboard stealth chines
    for sy in (-1.0, 1.0):
        b.beam((+5.20, yc + sy * 1.44, +0.52), (+12.40, yc + sy * 1.18, +0.44), 0.11, 0.13,
               "va_hull_titanium_silver", bucket="heavy")
        b.beam((+5.60, yc + sy * 0.88, +1.34), (+12.32, yc + sy * 0.76, +1.07), 0.082, 0.092,
               "va_hull_obsidian_slate", bucket="mech")

    # 3. UNIFIED FRAMELESS-FEEL F-22 / ECLIPSE TANDEM STEALTH BUBBLE CANOPY (X = +6.45 .. +12.35 m!)
    # Single continuous smooth compound-faceted stealth bubble — ZERO mid-seam glitch, ZERO forward
    # center mullions blocking pilot sightline (100% clear across yaw [-24,+24], pitch [-6,+14]!)
    # Stations: (x, y_sill, z_sill, y_ch, z_ch, y_top, z_top, z_cl)
    can_stations = [
        (+6.45,  0.88, 1.33,  0.74, 1.98,  0.38, 2.40, 2.44),  # 0: WSO aft pressure arch
        (+7.95,  0.86, 1.25,  0.72, 1.96,  0.37, 2.38, 2.42),  # 1: WSO crown
        (+9.42,  0.84, 1.17,  0.70, 1.84,  0.36, 2.22, 2.26),  # 2: Inter-seat tandem divider (AFT of pilot eye!)
        (+10.55, 0.82, 1.11,  0.67, 1.72,  0.35, 2.08, 2.12),  # 3: Pilot crown (wide panoramic headroom!)
        (+11.60, 0.79, 1.07,  0.60, 1.44,  0.30, 1.66, 1.70),  # 4: Swept forward frameless windscreen
        (+12.35, 0.74, 1.06,  0.50, 1.13,  0.22, 1.15, 1.16),  # 5: Razor nose windscreen foot (100% BELOW eye!)
    ]
    # Clean single-surface optical stealth canopy glass (outward normals -> Backfacing switches to 97% clear inside!)
    glass_secs = [
        [
            (x, yc + ys, zs), (x, yc + ych, zch), (x, yc + yt, zt),
            (x, yc, zcl),
            (x, yc - yt, zt), (x, yc - ych, zch), (x, yc - ys, zs),
        ]
        for (x, ys, zs, ych, zch, yt, zt, zcl) in can_stations
    ]
    b.loft_sections(
        glass_secs,
        mat="va_canopy_gold_glass",
        bucket="raw",
        cap_start=False,
        cap_end=False,
        closed_ring=False,
    )

    # Structural stealth canopy bow arches strictly at WSO rear (0) & inter-seat divider (2 — BEHIND pilot eye!),
    # plus razor low-profile nose foot seal (5 — BELOW -6 deg pilot sightline!) — ZERO bars inside forward bubble!
    for idx, bw in ((0, 0.088), (2, 0.072), (5, 0.044)):
        x, ys, zs, ych, zch, yt, zt, zcl = can_stations[idx]
        arch = [
            (x, yc - ys, zs), (x, yc - ych, zch), (x, yc - yt, zt),
            (x, yc, zcl),
            (x, yc + yt, zt), (x, yc + ych, zch), (x, yc + ys, zs),
        ]
        for k in range(len(arch) - 1):
            b.beam(arch[k], arch[k + 1], bw, bw * 1.12, "va_hull_obsidian_slate", bucket="heavy")
            if idx != 5:
                b.beam(arch[k], arch[k + 1], bw * 0.45, bw * 1.24, "va_hull_titanium_silver", bucket="fine")

    # Subtle lower sill longitudinal rails (strictly below eye level!) + rear WSO upper chine ribs (idx 0..2 ONLY!)
    for sy in (-1.0, +1.0):
        for i in range(len(can_stations) - 1):
            a, c = can_stations[i], can_stations[i + 1]
            b.beam((a[0], yc + sy * a[1], a[2]), (c[0], yc + sy * c[1], c[2]), 0.056, 0.056, "va_hull_obsidian_slate", bucket="mech")
        for i in range(2):  # WSO canopy side rail ONLY (strictly behind Pilot eye!)
            a, c = can_stations[i], can_stations[i + 1]
            b.beam((a[0], yc + sy * a[3], a[4]), (c[0], yc + sy * c[3], c[4]), 0.042, 0.046, "va_hull_obsidian_slate", bucket="mech")

    # Solid opaque aft turtledeck spine fairing smoothly from WSO headrest (+6.45) back into Port Boom!
    turtle_secs = [
        [
            (+2.85, yc - 1.28, +1.36), (+2.85, yc - 1.06, +2.06), (+2.85, yc - 0.56, +2.60),
            (+2.85, yc + 0.56, +2.60), (+2.85, yc + 1.06, +2.06), (+2.85, yc + 1.28, +1.36),
        ],
        [
            (+5.45, yc - 0.94, +1.36), (+5.45, yc - 0.78, +1.92), (+5.45, yc - 0.40, +2.36),
            (+5.45, yc + 0.40, +2.36), (+5.45, yc + 0.78, +1.92), (+5.45, yc + 0.94, +1.36),
        ],
        [
            (+6.45, yc - 0.90, +1.33), (+6.45, yc - 0.75, +1.98), (+6.45, yc - 0.38, +2.42),
            (+6.45, yc + 0.38, +2.42), (+6.45, yc + 0.75, +1.98), (+6.45, yc + 0.90, +1.33),
        ],
    ]
    b.loft_sections(turtle_secs, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

    # 4. PORT BOOM AFT BODY & CARVED RECESSED DORSAL MACHINERY TROUGH (X = -12.60 .. +5.30 m!)
    # Flat dorsal deck bed at Z_bed so twin stepped coaming rails frame a TRUE 3D RECESSED boom channel!
    port_aft_secs = [
        [
            (-12.60, yc - 1.15, +0.02), (-12.60, yc - 1.45, +0.62), (-12.60, yc - 1.15, +1.48),
            (-12.60, yc - 0.52, +1.64), (-12.60, yc + 0.52, +1.64), (-12.60, yc + 1.08, +1.44),
            (-12.60, yc + 1.38, +0.62), (-12.60, yc + 1.05, +0.02),
        ],
        [
            (-7.80, yc - 1.45, -0.34), (-7.80, yc - 1.75, +0.62), (-7.80, yc - 1.38, +1.98),
            (-7.80, yc - 0.56, +2.24), (-7.80, yc + 0.56, +2.24), (-7.80, yc + 1.24, +1.92),
            (-7.80, yc + 1.62, +0.62), (-7.80, yc + 1.26, -0.34),
        ],
        [
            (-1.50, yc - 1.55, -0.44), (-1.50, yc - 1.85, +0.58), (-1.50, yc - 1.42, +2.22),
            (-1.50, yc - 0.58, +2.50), (-1.50, yc + 0.58, +2.50), (-1.50, yc + 1.28, +2.10),
            (-1.50, yc + 1.66, +0.58), (-1.50, yc + 1.32, -0.44),
        ],
        [
            (+2.80, yc - 1.44, -0.38), (+2.80, yc - 1.68, +0.56), (+2.80, yc - 1.28, +2.06),
            (+2.80, yc - 0.56, +2.48), (+2.80, yc + 0.56, +2.48), (+2.80, yc + 1.22, +2.00),
            (+2.80, yc + 1.56, +0.56), (+2.80, yc + 1.24, -0.38),
        ],
        [
            (+5.30, yc - 1.32, -0.34), (+5.30, yc - 1.54, +0.54), (+5.30, yc - 1.16, +1.86),
            (+5.30, yc - 0.50, +2.20), (+5.30, yc + 0.50, +2.20), (+5.30, yc + 1.16, +1.82),
            (+5.30, yc + 1.48, +0.54), (+5.30, yc + 1.18, -0.34),
        ],
    ]
    b.loft_sections(port_aft_secs, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

    def _port_boom_z(xv: float) -> float:
        pts = [(-12.60, 1.64), (-7.80, 2.24), (-1.50, 2.50), (+2.80, 2.48)]
        for i in range(len(pts) - 1):
            if pts[i][0] <= xv <= pts[i + 1][0]:
                t = (xv - pts[i][0]) / (pts[i + 1][0] - pts[i][0])
                return _lerp(pts[i][1], pts[i + 1][1], t)
        return pts[0][1] if xv < pts[0][0] else pts[-1][1]

    # Recessed dark RAM trench floor + twin raised sleek titanium-slate coaming rails along Port Boom!
    pb_o, pb_i = [], []
    for xv in (-10.4, -7.8, -1.5, +2.2):
        zb = _port_boom_z(xv)
        pb_i.append([(xv, yc - 0.54, zb - 0.01), (xv, yc + 0.54, zb - 0.01)])
        pb_o.append([(xv, yc - 0.52, zb + 0.015), (xv, yc + 0.52, zb + 0.015)])
    _add_thick_ribbon(b, pb_o, pb_i, mat="va_armor_ram_dark", bucket="mech")

    for sy in (-1.0, +1.0):
        co, ci = [], []
        for xv in (-10.5, -7.8, -1.5, +2.4):
            zb = _port_boom_z(xv)
            ri = [(xv, yc + sy * 0.52, zb - 0.005), (xv, yc + sy * 0.96, zb - 0.16)]
            ro = [(xv, yc + sy * 0.56, zb + 0.135), (xv, yc + sy * 1.00, zb - 0.04)]
            if sy < 0:
                ri.reverse()
                ro.reverse()
            ci.append(ri)
            co.append(ro)
        _add_thick_ribbon(b, co, ci, mat="va_hull_obsidian_slate", bucket="plate")

    # Sleek low-profile Port Boom flank armor plate + muted steel-blue line + brushed titanium chine!
    b.chamfer_box((-3.8, yc + 1.62, +0.96), (8.2, 0.08, 0.86), cut=0.03, mat="va_hull_obsidian_slate", bucket="plate")
    b.box((-3.8, yc + 1.67, +1.22), (6.2, 0.025, 0.18), "va_accent_cobalt", bucket="fine")
    b.beam((-11.8, yc + 1.42, +0.62), (+4.8, yc + 1.50, +0.54), 0.13, 0.15, "va_hull_titanium_silver", bucket="heavy")


# ---------------------------------------------------------------------------
# 3. STARBOARD HEAVY WEAPONS & E-WAR SENSOR BOOM + RECESSED COOLING CHANNELS
# ---------------------------------------------------------------------------

def _build_starboard_weapons_sensor_boom(b: KestrelV6Builder) -> None:
    """Sculpts Kestrel V6's heavy STARBOARD Asymmetric Weapons & E-WAR Sensor Boom (Y_bl = -4.80 m)
    with carved recessed aft & fore machinery trenches and towering folding E-WAR radar blade fin!"""
    yc = STBD_BOOM_Y  # -4.80 m

    stbd_secs = [
        [
            (-11.40, yc - 1.22, +0.16), (-11.40, yc - 1.56, +0.74), (-11.40, yc - 1.18, +1.64),
            (-11.40, yc - 0.54, +1.80), (-11.40, yc + 0.54, +1.80), (-11.40, yc + 1.32, +1.68),
            (-11.40, yc + 1.78, +0.74), (-11.40, yc + 1.38, +0.12),
        ],
        [
            (-5.80, yc - 1.48, -0.34), (-5.80, yc - 1.92, +0.66), (-5.80, yc - 1.42, +2.06),
            (-5.80, yc - 0.58, +2.28), (-5.80, yc + 0.58, +2.28), (-5.80, yc + 1.58, +2.10),
            (-5.80, yc + 2.02, +0.66), (-5.80, yc + 1.58, -0.36),
        ],
        [
            (+1.80, yc - 1.54, -0.36), (+1.80, yc - 2.02, +0.64), (+1.80, yc - 1.46, +2.14),
            (+1.80, yc - 0.60, +2.36), (+1.80, yc + 0.60, +2.36), (+1.80, yc + 1.62, +2.16),
            (+1.80, yc + 2.06, +0.64), (+1.80, yc + 1.60, -0.36),
        ],
        [
            (+8.40, yc - 1.32, -0.24), (+8.40, yc - 1.72, +0.58), (+8.40, yc - 1.24, +1.76),
            (+8.40, yc - 0.52, +1.94), (+8.40, yc + 0.52, +1.94), (+8.40, yc + 1.32, +1.74),
            (+8.40, yc + 1.64, +0.58), (+8.40, yc + 1.28, -0.24),
        ],
        [
            (+11.80, yc - 0.88, -0.06), (+11.80, yc - 1.24, +0.52), (+11.80, yc - 0.86, +1.28),
            (+11.80, yc - 0.38, +1.40), (+11.80, yc + 0.38, +1.40), (+11.80, yc + 0.86, +1.28),
            (+11.80, yc + 1.20, +0.52), (+11.80, yc + 0.88, -0.06),
        ],
        [
            (+13.60, yc - 0.42, +0.18), (+13.60, yc - 0.68, +0.50), (+13.60, yc - 0.44, +0.86),
            (+13.60, yc - 0.16, +0.95), (+13.60, yc + 0.16, +0.95), (+13.60, yc + 0.44, +0.86),
            (+13.60, yc + 0.68, +0.50), (+13.60, yc + 0.42, +0.18),
        ],
    ]
    b.loft_sections(stbd_secs, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

    # CARVED RECESSED AFT STARBOARD BOOM COOLING TRENCH (X = -10.8 .. -4.2, behind radar blade hinge!)
    def _stbd_aft_z(xv: float) -> float:
        pts = [(-11.40, 1.80), (-5.80, 2.28), (-3.80, 2.30)]
        for i in range(len(pts) - 1):
            if pts[i][0] <= xv <= pts[i + 1][0]:
                t = (xv - pts[i][0]) / (pts[i + 1][0] - pts[i][0])
                return _lerp(pts[i][1], pts[i + 1][1], t)
        return pts[0][1] if xv < pts[0][0] else pts[-1][1]

    sb_o, sb_i = [], []
    for xv in (-10.6, -7.8, -5.8, -4.1):
        zb = _stbd_aft_z(xv)
        sb_i.append([(xv, yc - 0.54, zb - 0.01), (xv, yc + 0.54, zb - 0.01)])
        sb_o.append([(xv, yc - 0.52, zb + 0.015), (xv, yc + 0.52, zb + 0.015)])
    _add_thick_ribbon(b, sb_o, sb_i, mat="va_armor_ram_dark", bucket="mech")
    for sy in (-1.0, +1.0):
        co, ci = [], []
        for xv in (-10.6, -5.8, -4.0):
            zb = _stbd_aft_z(xv)
            ri = [(xv, yc + sy * 0.52, zb - 0.005), (xv, yc + sy * 1.05, zb - 0.14)]
            ro = [(xv, yc + sy * 0.56, zb + 0.135), (xv, yc + sy * 1.08, zb - 0.02)]
            if sy < 0:
                ri.reverse()
                ro.reverse()
            ci.append(ri)
            co.append(ro)
        _add_thick_ribbon(b, co, ci, mat="va_hull_obsidian_slate", bucket="plate")

    # Armored beveled sensor/gun prow face + heavy twin long-range rail/autocannon barrels!
    b.chamfer_box((+13.55, yc, +0.54), (0.36, 1.12, 0.64), cut=0.10, mat="va_armor_ram_dark", bucket="heavy")
    for dy_b in (-0.28, +0.28):
        b.cylinder((+14.55, yc + dy_b, +0.56), 0.072, 1.95, "va_hull_obsidian_slate", segs=18, bucket="mech",
                   rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((+15.65, yc + dy_b, +0.56), 0.048, 0.65, "va_titanium_heatblued", segs=16, bucket="fine",
                   rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((+15.92, yc + dy_b, +0.56), 0.068, 0.044, 0.14, "va_titanium_bare", segs=16, bucket="fine",
               rot=(0.0, math.pi * 0.5, 0.0))

    # Brushed-titanium outer chine blade & sculpted split-coaming E-WAR radome deck on Starboard Boom!
    b.beam((-10.8, yc - 1.58, +0.72), (+11.8, yc - 1.24, +0.52), 0.14, 0.16, "va_hull_titanium_silver", bucket="heavy")
    # Split low-profile radome coaming flanking a recessed forward E-WAR sensor deck (X = +3.2 .. +10.2)!
    for sy in (-1.0, +1.0):
        ro_s, ri_s = [], []
        for xv, z_top in ((+3.2, 2.26), (+6.6, 2.04), (+9.6, 1.66)):
            ri = [(xv, yc + sy * 0.44, z_top - 0.02), (xv, yc + sy * 0.92, z_top - 0.18)]
            ro = [(xv, yc + sy * 0.48, z_top + 0.10), (xv, yc + sy * 0.96, z_top - 0.08)]
            if sy < 0:
                ri.reverse()
                ro.reverse()
            ri_s.append(ri)
            ro_s.append(ro)
        _add_thick_ribbon(b, ro_s, ri_s, mat="va_hull_obsidian_slate", bucket="plate")
    b.box((+6.4, yc - 0.72, +2.06), (3.80, 0.24, 0.025), "va_accent_cobalt", bucket="fine", rot=(0.0, 0.09, 0.0))
    b.registry_quad((+6.2, yc - 1.66, +1.36), 2.30, 0.54, facing="-Y", tilt_x=0.38)

    # 2. TOWERING FOLDING HIGH-GAIN E-WAR RADAR BLADE FIN (B-Wing / Corsair Iconic Asymmetric Fin!)
    fin_hinge_y = yc - 0.68
    b.chamfer_box((-0.6, fin_hinge_y, +2.32), (6.40, 0.70, 0.48), cut=0.14, mat="va_hull_obsidian_slate", bucket="heavy")
    for hx in (-2.8, -0.6, +1.6):
        b.cylinder((hx, fin_hinge_y, +2.46), 0.15, 0.82, "va_titanium_bare", segs=20, bucket="mech",
                   rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((hx + 0.38, fin_hinge_y, +2.46), 0.18, 0.13, 0.08, "va_armor_ram_dark", segs=18, bucket="fine",
               rot=(0.0, math.pi * 0.5, 0.0))

    fin_secs = [
        # (z,     x_le,  x_mid, x_te,   y_off, half_t)
        (+2.45, +2.55, -0.35, -3.90,  0.00,  0.24),
        (+3.45, +1.35, -1.05, -4.45, -0.18,  0.19),
        (+4.55, -0.15, -1.90, -4.95, -0.38,  0.14),
        (+5.55, -1.75, -2.85, -5.25, -0.56,  0.08),
    ]
    blade_rings = []
    for z, xle, xm, xte, yoff, ht in fin_secs:
        yy = fin_hinge_y + yoff
        blade_rings.append([
            (xle, yy,      z),
            (xm,  yy - ht, z),
            (xte, yy,      z),
            (xm,  yy + ht, z),
        ])
    b.loft_sections(blade_rings, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

    b.beam((+2.55, fin_hinge_y, +2.45), (-1.75, fin_hinge_y - 0.56, +5.55), 0.12, 0.14,
           "va_hull_titanium_silver", bucket="heavy")
    b.chamfer_box((-1.55, fin_hinge_y - 0.31, +4.05), (3.10, 0.34, 0.42), cut=0.04, mat="va_accent_cobalt", bucket="plate",
                  rot=(0.17, 0.0, 0.0))
    b.chamfer_box((-3.35, fin_hinge_y - 0.56, +5.60), (3.55, 0.24, 0.22), cut=0.06, mat="va_hull_obsidian_slate", bucket="mech")
    b.box((-1.58, fin_hinge_y - 0.56, +5.60), (0.14, 0.16, 0.12), "va_emi_ice_cyan", bucket="raw")


# ---------------------------------------------------------------------------
# 4. 2.2:1 ASYMMETRIC CRESCENT GULL WINGS + WING-ROOT RECESSED TRUSS COLLARS
# ---------------------------------------------------------------------------

def _build_asymmetric_crescent_gull_wings(b: KestrelV6Builder) -> None:
    """Sculpts Kestrel V6's bold 2.2:1 Asymmetric Swept Crescent Gull Wings with razor-flush
    layered aerospace armor overlays and recessed wing-root truss bay coaming collars!"""
    # 1. STARBOARD LONG HIGH-ALTITUDE RECON CRESCENT WING (Y = -5.6 -> -18.15 m)
    stbd_wing_stations = [
        (-5.60, +5.40, +0.40, -6.20, +0.58, +1.56, +0.06, +0.52),
        (-7.60, +3.60, -0.60, -6.60, +0.84, +1.46, +0.44, +0.78),
        (-9.80, +1.40, -1.95, -7.20, +1.12, +1.56, +0.78, +1.04),
        (-13.40, -2.20, -4.55, -8.50, +0.62, +0.94, +0.40, +0.58),
        (-17.20, -6.10, -7.65, -9.85, +0.10, +0.30, +0.00, +0.08),
        (-18.15, -7.50, -8.55, -10.25, -0.46, -0.30, -0.50, -0.44),
    ]

    def _wing_ring(st: tuple[float, ...]) -> list[tuple[float, float, float]]:
        y, xle, xc, xte, zle, zt, zb, zte = st
        return [(xle, y, zle), (xc, y, zt), (xte, y, zte), (xc, y, zb)]

    b.loft_sections([_wing_ring(st) for st in stbd_wing_stations], mat="va_hull_stealth_carbon", bucket="heavy",
                    cap_start=True, cap_end=True)

    for i in range(len(stbd_wing_stations) - 1):
        a, c = stbd_wing_stations[i], stbd_wing_stations[i + 1]
        b.beam((a[1], a[0], a[4]), (c[1], c[0], c[4]), 0.13 if i < 3 else 0.085, 0.14 if i < 3 else 0.095,
               "va_hull_titanium_silver", bucket="heavy")

    # Recessed Starboard Wing-Root Structural Truss Pocket Collar (Y = -6.8 .. -8.8 m!)
    # Low-profile twin bevelled titanium-slate framing shoulders cradling a recessed Warren truss cutout!
    b.chamfer_box((-1.35, -7.35, +1.42), (3.85, 0.28, 0.12), cut=0.04, mat="va_hull_obsidian_slate", bucket="plate",
                  rot=(-0.05, 0.0, 0.36))
    b.chamfer_box((-2.25, -8.65, +1.46), (3.65, 0.28, 0.12), cut=0.04, mat="va_hull_obsidian_slate", bucket="plate",
                  rot=(-0.05, 0.0, 0.36))

    # Armored gull-knuckle pod fairing at Y = -9.80 m (streamlined low profile + steel-blue flash)
    b.chamfer_box((-2.25, -9.80, +1.02), (6.40, 0.94, 0.64), cut=0.14, mat="va_hull_obsidian_slate", bucket="heavy")
    b.box((-1.60, -9.80, +1.355), (4.60, 0.36, 0.025), "va_accent_cobalt", bucket="fine")
    # Razor-flush 3 cm steel-blue wing flash on outer recon scythe
    b.box((-3.85, -13.10, +0.76), (2.40, 0.42, 0.026), "va_accent_cobalt", bucket="fine", rot=(0.15, 0.0, 0.44))
    # Starboard wingtip emerald navigation beacon
    b.box((-8.15, -18.18, -0.40), (0.62, 0.06, 0.08), "va_emi_hud_green", bucket="raw")

    # 2. PORT SHORT AGGRESSIVE STRIKE WINGLET (Y = +4.6 -> +10.75 m)
    port_wing_stations = [
        (+4.60, +3.80, -0.60, -6.80, +0.54, +1.48, +0.06, +0.50),
        (+6.80, +1.60, -1.90, -7.20, +0.76, +1.32, +0.42, +0.72),
        (+9.20, -1.20, -3.70, -7.90, +0.48, +0.84, +0.28, +0.46),
        (+10.75, -3.35, -5.00, -8.35, +0.24, +0.46, +0.14, +0.22),
    ]
    b.loft_sections(
        [list(reversed(_wing_ring(st))) for st in port_wing_stations],
        mat="va_hull_stealth_carbon",
        bucket="heavy",
        cap_start=True,
        cap_end=True,
    )
    for i in range(len(port_wing_stations) - 1):
        a, c = port_wing_stations[i], port_wing_stations[i + 1]
        b.beam((a[1], a[0], a[4]), (c[1], c[0], c[4]), 0.125, 0.135, "va_hull_titanium_silver", bucket="heavy")

    # Port gull-knee hardpoint fairing + muted steel-blue strike flash + twin slung stealth missiles!
    b.chamfer_box((-2.20, +6.95, +0.76), (5.20, 0.76, 0.54), cut=0.12, mat="va_hull_obsidian_slate", bucket="heavy")
    b.box((-2.10, +6.95, +1.045), (3.80, 0.32, 0.025), "va_accent_cobalt", bucket="fine")
    b.chamfer_box((-2.10, +7.00, +0.16), (2.40, 0.18, 0.58), cut=0.04, mat="va_armor_ram_dark", bucket="mech")
    b.chamfer_box((-2.10, +7.00, -0.14), (2.10, 0.62, 0.12), cut=0.03, mat="va_hull_obsidian_slate", bucket="mech")
    for dy_m in (-0.22, +0.22):
        b.stealth_missile((-2.00, +7.00 + dy_m, -0.28), length=2.45, radius=0.085)

    # 3. STRUCTURAL LANDING GEAR WHEEL-WELL SPONSONS
    for gx, gy, gw in (
        (+10.20, PORT_BOOM_Y, 0.92),
        (-4.60,  PORT_BOOM_Y, 1.04),
        (-3.80,  STBD_BOOM_Y, 1.04),
        (+5.80,  STBD_BOOM_Y, 0.92),
    ):
        b.chamfer_box((gx, gy, -0.22), (1.75, gw, 0.44), cut=0.12, mat="va_armor_ram_dark", bucket="heavy")
        b.ring((gx, gy, -0.44), 0.36, 0.22, 0.10, "va_titanium_bare", segs=18, bucket="mech")

    # 4. CABIN INTERIOR ENCLOSURE BULKHEADS (100% preserved walkable Varda Ops Cabin!)
    b.chamfer_box((0.0, -1.44, +0.96), (3.16, 0.64, 0.06), cut=0.015, mat="va_int_frame_carbon", bucket="plate")
    b.chamfer_box((0.0, -1.80, +1.30), (3.44, 0.12, 2.66), cut=0.02, mat="va_int_frame_carbon", bucket="heavy")
    b.chamfer_box((0.0, -1.48, +2.24), (3.24, 0.66, 0.62), cut=0.03, mat="va_int_wall_slate", bucket="plate")
    for sx_end in (-1.68, +1.68):
        b.chamfer_box((sx_end, -1.46, +1.30), (0.24, 0.66, 2.62), cut=0.03, mat="va_int_frame_carbon", bucket="heavy")
    b.chamfer_box((-7.15, 0.0, +1.32), (0.24, 3.60, 2.86), cut=0.04, mat="va_int_frame_carbon", bucket="heavy")
    b.chamfer_box((+5.25, -0.55, +1.32), (0.22, 2.50, 2.84), cut=0.04, mat="va_int_wall_slate", bucket="heavy")
    b.chamfer_box((+5.10, +1.42, +0.16), (1.40, 1.15, 0.32), cut=0.04, mat="va_floor_titanium_deck", bucket="plate")


# ---------------------------------------------------------------------------
# Varda Aerospace Modular Kit Mesh Cache & Spawner
# ---------------------------------------------------------------------------

def _get_va_mesh(
    part_id: str,
    va_mats: dict[str, bpy.types.Material],
    cache: dict[str, bpy.types.Mesh],
) -> bpy.types.Mesh:
    key = f"kes6_va__{part_id}"
    m = cache.get(key)
    if m is not None:
        return m
    obj, _sockets = build_va_part(part_id, mats=va_mats, livery="stealth")
    mesh = obj.data
    mesh.name = key
    mesh.use_fake_user = True
    bpy.data.objects.remove(obj, do_unlink=True)
    cache[key] = mesh
    return mesh


def _spawn(
    scene: bpy.types.Scene,
    mesh: bpy.types.Mesh,
    name: str,
    pos: tuple[float, float, float],
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float | tuple[float, float, float] = 1.0,
) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = Vector(pos)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    obj.scale = (scale, scale, scale) if isinstance(scale, (int, float)) else tuple(float(s) for s in scale)
    return obj


def _ground_object_z(obj: bpy.types.Object, target_z: float) -> None:
    bpy.context.view_layer.update()
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    min_z = min(v.z for v in corners)
    obj.location.z += target_z - min_z


# ---------------------------------------------------------------------------
# Master Assembly: Kestrel V6 GLB + Clearcoat=0 & BVH Sightline Audits + Report
# ---------------------------------------------------------------------------

def build_kestrel_v6_scene(
    scene: bpy.types.Scene,
    kit_cache: dict[str, bpy.types.Mesh] | None = None,
    export_glb: bool = True,
    out_dir: str = KESTREL_V6_OUT_DIR,
) -> tuple[list[bpy.types.Object], dict[str, Any]]:
    """Assembles Kestrel V6 (Polaris-grade 4K Have-Glass Asymmetric Twin-Boom Stealth Gunship)."""
    os.makedirs(out_dir, exist_ok=True)
    va_mats, sc_mats = build_kestrel_v6_materials(out_dir)
    if kit_cache is None:
        kit_cache = {}

    objs: list[bpy.types.Object] = []
    used_va_parts: set[str] = set()
    used_sc_parts: dict[str, int] = {}

    # 1. Sculpted Asymmetric Twin-Boom Airframe + Carved Recessed Channels + Unified Frameless Canopy
    b = KestrelV6Builder("kestrel_v6_airframe")
    _build_central_armored_spine(b)
    _build_port_tandem_cockpit_boom(b)
    _build_starboard_weapons_sensor_boom(b)
    _build_asymmetric_crescent_gull_wings(b)
    airframe_obj = b.finish(va_mats)
    objs.append(airframe_obj)

    # Build exact BVH of sculpted airframe for zero-gap surface-normal snapping!
    airframe_bvh = build_mesh_bvh(airframe_obj)

    def place_va(
        pid: str,
        name: str,
        pos: tuple[float, float, float],
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float | tuple[float, float, float] = 1.0,
    ) -> bpy.types.Object:
        used_va_parts.add(pid)
        mesh = _get_va_mesh(pid, va_mats, kit_cache)
        ob = _spawn(scene, mesh, f"kes6_{name}", pos, rot_deg, scale)
        objs.append(ob)
        return ob

    sc_greeble_count = 0

    def place_sc_direct(
        pid: str,
        name: str,
        pos: tuple[float, float, float],
        normal: tuple[float, float, float] = (0.0, 0.0, 1.0),
        fwd: tuple[float, float, float] = (1.0, 0.0, 0.0),
        scale: float | tuple[float, float, float] = 1.0,
        sink: float = 0.012,
    ) -> bpy.types.Object:
        nonlocal sc_greeble_count
        mesh = load_sc_ext_glb_mesh(pid, sc_mats, kit_cache, prefix="kes6_sc")
        ob = place_sc_greeble_on_surface(
            scene, mesh, f"kes6_sc_{name}", pos, normal=normal, forward_hint=fwd, scale=scale, sink=sink
        )
        objs.append(ob)
        sc_greeble_count += 1
        used_sc_parts[pid] = used_sc_parts.get(pid, 0) + 1
        return ob

    def snap_sc(
        pid: str,
        name: str,
        ray_origin: tuple[float, float, float],
        ray_dir: tuple[float, float, float],
        scale: float | tuple[float, float, float] = 1.0,
        z_ratio: float = 0.34,
        fwd_hint: tuple[float, float, float] = (1.0, 0.0, 0.0),
        yaw_deg: float = 0.0,
        sink: float = 0.036,
    ) -> bpy.types.Object | None:
        nonlocal sc_greeble_count
        ob = snap_sc_ext_on_bvh(
            scene, airframe_bvh, pid, f"kes6_sc_{name}", sc_mats, kit_cache,
            ray_origin=ray_origin, ray_dir=ray_dir, scale=scale, z_ratio=z_ratio,
            fwd_hint=fwd_hint, yaw_deg=yaw_deg, sink=sink, prefix="kes6_sc",
        )
        if ob is not None:
            objs.append(ob)
            sc_greeble_count += 1
            used_sc_parts[pid] = used_sc_parts.get(pid, 0) + 1
        return ob

    # ==================================================================
    # 2. TRACK S5 FLUSH & RECESSED 3D SURFACE GRANULARITY (34 `sc_ext_*` GLBs!)
    #    FLUSH & RECESSED RELIEF LAW:
    #      - Mechanical cutouts/trusses/pipes/cooling slits/vents/RCS/chaff dropped INTO carved
    #        channels or sunk deep so perimeter bezels sit FLUSH (+/-2-5 cm) and internals BELOW skin!
    #      - Surface armor plates, hatches, AESA SLAR panels, ribs & nav slits compressed Z (0.25-0.44x)
    #        and snapped flush to exact hull normals (ZERO chunky raised bricks!)
    # ==================================================================

    # A. CARVED CENTRAL SPINE DORSAL MACHINERY TRENCH (4 assemblies — bed Z=3.14..3.20, rim Z=3.34..3.38!)
    place_sc_direct("sc_ext_dorsal_pipe_trench_4m",  "spine_pipe_fwd",    (+2.20, 0.0, +3.16), (0, 0, 1), (1, 0, 0), (0.94, 0.94, 0.44), sink=0.010)
    place_sc_direct("sc_ext_truss_cutout_bay_4m",    "spine_truss_mid",   (-1.85, 0.0, +3.20), (0, 0, 1), (1, 0, 0), (0.94, 0.86, 0.42), sink=0.010)
    place_sc_direct("sc_ext_cooling_slit_trench_4m", "spine_cool_aft",    (-5.65, 0.0, +3.13), (0, 0, 1), (1, 0, 0), (0.86, 1.04, 0.46), sink=0.010)
    snap_sc("sc_ext_vent_exhaust_grille_2m",         "spine_vent_tail",   (-8.75, 0.0, +5.5),  (0, 0, -1), scale=1.05, z_ratio=0.36, sink=0.048)

    # Central forward prow & spine shoulders (4 assemblies — razor-flush AESA, hatches & comms!)
    snap_sc("sc_ext_phased_radar_plate_2m",          "prow_center_aesa",  (+7.85, +0.25, +5.0), (0, 0, -1), scale=(0.86, 0.94, 0.22), sink=0.042)
    snap_sc("sc_ext_service_bay_hatch_2m",           "spine_hatch_port",  (-2.80, +1.55, +6.0), (0, 0, -1), scale=(0.88, 0.72, 0.30), sink=0.024)
    snap_sc("sc_ext_service_bay_hatch_2m",           "spine_hatch_stbd",  (-2.80, -1.55, +6.0), (0, 0, -1), scale=(0.88, 0.72, 0.30), sink=0.024)
    snap_sc("sc_ext_comms_needle_array_3m",          "spine_comms_stbd",  (+3.60, -1.65, +6.0), (0, 0, -1), scale=(0.76, 0.76, 0.48), sink=0.038)

    # B. PORT TANDEM COCKPIT & RECON BOOM (9 assemblies — carved aft trench + recessed RCS/chaff/vents!)
    # Recessed inside Port Boom carved dorsal channel (bed Z=2.24..2.50, coaming rim +0.135m proud!)
    place_sc_direct("sc_ext_vent_exhaust_grille_2m",   "pboom_vent_fwd",   (+1.05, PORT_BOOM_Y, +2.49), (0, 0, 1), (1, 0, 0), (0.94, 0.80, 0.44), sink=0.008)
    place_sc_direct("sc_ext_truss_cutout_bay_4m",      "pboom_truss_mid",  (-2.60, PORT_BOOM_Y, +2.46), (0.04, 0, 0.999), (1, 0, 0), (0.92, 0.72, 0.40), sink=0.008)
    place_sc_direct("sc_ext_cooling_slit_trench_4m",   "pboom_cool_aft",   (-7.40, PORT_BOOM_Y, +2.24), (0.06, 0, 0.998), (1, 0, 0), (0.86, 0.88, 0.44), sink=0.008)
    # Recessed chaff dispenser & tail floodlight on Port Boom aft deck
    snap_sc("sc_ext_chaff_flare_dispenser_1m",         "pboom_chaff_aft",  (-10.80, PORT_BOOM_Y, +5.0), (0, 0, -1), scale=0.82, z_ratio=0.34, sink=0.044)
    # Deeply recessed lateral RCS quad clusters on Port Boom nose cheek & tail flank (ZERO protruding cube!)
    snap_sc("sc_ext_rcs_quad_cluster_1m",              "pboom_rcs_nose",   (+13.20, PORT_BOOM_Y + 3.0, +0.44), (0, -1, 0), scale=0.52, z_ratio=0.40, sink=0.062)
    snap_sc("sc_ext_rcs_quad_cluster_1m",              "pboom_rcs_aft",    (-10.20, PORT_BOOM_Y + 3.5, +0.92), (0, -1, 0), scale=0.68, z_ratio=0.42, sink=0.072)
    # Flush intake louver cheek & low-profile shoulder rib on Port Boom outboard cheek
    snap_sc("sc_ext_intake_louver_cheek_3m",           "pboom_louver_out", (+2.20, PORT_BOOM_Y + 3.8, +1.28), (0, -1, 0), scale=0.82, z_ratio=0.28, sink=0.060)
    snap_sc("sc_ext_armor_notch_rib_3m",               "pboom_rib_turtle", (+4.60, PORT_BOOM_Y + 3.5, +1.55), (0, -1, -0.35), scale=0.78, z_ratio=0.28, sink=0.046)
    # Hooded low-profile amber formation slit on Port Boom nose shoulder (strictly outside cockpit view!)
    snap_sc("sc_ext_slit_nav_light_amber_1m",          "pboom_nav_nose",   (+14.80, PORT_BOOM_Y + 0.55, +3.0), (0, 0, -1), scale=0.56, z_ratio=0.30, sink=0.028)

    # C. STARBOARD WEAPONS & E-WAR SENSOR BOOM (9 assemblies — recessed aft cooling trench + SLAR arrays!)
    # Recessed inside carved aft Starboard Boom channel (behind radar blade fin!)
    place_sc_direct("sc_ext_cooling_slit_trench_4m",   "sboom_cool_aft",   (-6.50, STBD_BOOM_Y, +2.22), (0.08, 0, 0.996), (1, 0, 0), (0.86, 0.92, 0.44), sink=0.008)
    place_sc_direct("sc_ext_vent_exhaust_grille_2m",   "sboom_vent_aft",   (-9.60, STBD_BOOM_Y, +1.96), (0.09, 0, 0.996), (1, 0, 0), (0.84, 0.84, 0.42), sink=0.008)
    # Forward recessed E-WAR sensor deck inside split radome coaming (X = +4.2 .. +9.2)
    snap_sc("sc_ext_dorsal_pipe_trench_4m",            "sboom_pipe_fwd",   (+5.60, STBD_BOOM_Y, +5.0), (0, 0, -1), scale=(0.82, 0.68, 0.36), sink=0.044)
    snap_sc("sc_ext_phased_radar_plate_2m",            "sboom_aesa_fwd",   (+9.65, STBD_BOOM_Y, +5.0), (0, 0, -1), scale=(0.82, 0.58, 0.24), sink=0.040)
    # Flush Side-Looking Airborne Radar (SLAR) AESA panels & louver cheek along outer Starboard Boom flank!
    snap_sc("sc_ext_phased_radar_plate_2m",            "sboom_slar_1",     (+1.80, STBD_BOOM_Y - 4.0, +1.30), (0, +1, 0), scale=(1.10, 0.68, 0.25), sink=0.046)
    snap_sc("sc_ext_phased_radar_plate_2m",            "sboom_slar_2",     (-2.20, STBD_BOOM_Y - 4.0, +1.30), (0, +1, 0), scale=(1.10, 0.68, 0.25), sink=0.046)
    # Deeply recessed RCS quad pockets on Starboard Boom prow & tail + chaff dispenser + amber nav slit
    snap_sc("sc_ext_rcs_quad_cluster_1m",              "sboom_rcs_fwd",    (+11.10, STBD_BOOM_Y - 3.5, +0.62), (0, +1, 0), scale=0.58, z_ratio=0.40, sink=0.068)
    snap_sc("sc_ext_rcs_quad_cluster_1m",              "sboom_rcs_aft",    (-9.40,  STBD_BOOM_Y - 3.5, +1.05), (0, +1, 0), scale=0.68, z_ratio=0.42, sink=0.074)
    snap_sc("sc_ext_chaff_flare_dispenser_1m",         "sboom_chaff_aft",  (-10.60, STBD_BOOM_Y + 0.35, +5.0), (0, 0, -1), scale=0.78, z_ratio=0.34, sink=0.044)

    # D. 2.2:1 ASYMMETRIC CRESCENT GULL WINGS (8 assemblies — recessed wing-root cutouts, flush glacis & flap actuators!)
    # Recessed Starboard Wing-Root Warren Truss Bay nested between wing-root coaming shoulders!
    snap_sc("sc_ext_truss_cutout_bay_4m",              "stbd_root_truss",  (-1.80, -7.95, +4.0), (0, 0, -1), scale=(0.86, 0.76, 0.38), yaw_deg=21.0, sink=0.056)
    # Razor-flush stepped glacis composite skin overlay on Starboard mid-wing (3 cm subtle aerospace plating!)
    snap_sc("sc_ext_stepped_glacis_plate_4m",          "stbd_wing_glacis", (-4.10, -11.95, +4.0), (0, 0, -1), scale=(0.86, 0.78, 0.26), yaw_deg=24.0, sink=0.042)
    # Exposed hydraulic wing flap actuators embedded purposefully along Starboard trailing flap hinge!
    snap_sc("sc_ext_wing_flap_actuator_2m",            "stbd_flap_in",     (-6.45, -7.80, +4.0),  (0, 0, -1), scale=(0.74, 0.74, 0.42), sink=0.058)
    snap_sc("sc_ext_wing_flap_actuator_2m",            "stbd_flap_mid",    (-7.60, -11.40, +4.0), (0, 0, -1), scale=(0.66, 0.66, 0.38), sink=0.054)
    snap_sc("sc_ext_wing_flap_actuator_2m",            "stbd_flap_out",    (-8.20, -14.20, +4.0), (0, 0, -1), scale=(0.56, 0.56, 0.34), sink=0.048)
    # Port Strike Winglet: recessed wing-root vent grille + flush trailing flap actuator + wingtip nav slit!
    snap_sc("sc_ext_vent_exhaust_grille_2m",           "port_root_vent",   (-1.55, +5.85, +4.0),  (0, 0, -1), scale=(0.88, 0.76, 0.38), yaw_deg=-24.0, sink=0.052)
    snap_sc("sc_ext_wing_flap_actuator_2m",            "port_flap_act",    (-7.45, +8.15, +4.0),  (0, 0, -1), scale=(0.64, 0.64, 0.38), sink=0.052)
    snap_sc("sc_ext_slit_nav_light_red_green_1m",      "port_wing_nav",    (-4.55, +9.95, +4.0),  (0, 0, -1), scale=(0.56, 0.56, 0.32), sink=0.028)

    # ==================================================================
    # 3. VARDA AEROSPACE EXTERIOR STEALTH HARDWARE (`va_ext_*`)
    #    (Drops clunky V5 raised `va_ext_stealth_armor_chevron` in favor of our recessed `sc_ext_*`!)
    # ==================================================================
    place_va("va_ext_2d_vector_nozzle", "nozzle_2d_port", (-13.45, +2.85, +0.26), (0, 0, 0), 1.48)
    place_va("va_ext_2d_vector_nozzle", "nozzle_2d_stbd", (-11.65, -3.45, +0.36), (0, 0, 0), 1.48)

    place_va("va_ext_s_duct_intake_cowl", "sduct_port", (+3.35, +2.55, +0.58), (0, 0, -4), 1.24)
    place_va("va_ext_s_duct_intake_cowl", "sduct_stbd", (+1.55, -3.20, +0.62), (0, 0, +4), 1.24)

    place_va("va_ext_chin_eoir_sensor_pod", "chin_eoir_stbd", (+11.45, STBD_BOOM_Y, -0.60), (0, 0, 0), 1.65)
    place_va("va_ext_recessed_plasma_cannon", "plasma_cannon_outer", (+9.95, STBD_BOOM_Y - 1.38, +0.34), (0, 0, 0), 1.38)
    place_va("va_ext_recessed_plasma_cannon", "plasma_cannon_inner", (+9.10, STBD_BOOM_Y + 1.32, +0.20), (0, 0, 0), 1.32)
    place_va("va_ext_internal_weapon_bay", "ventral_missile_bay", (+2.15, STBD_BOOM_Y, -0.20), (180, 0, 0), 1.24)

    place_va("va_ext_cantilever_v_tail_fin", "vtail_port_aft", (-9.85, +2.75, +1.82), (0, 0, 0), 1.68)
    place_va("va_ext_swept_wingtip_rcs", "wingtip_rcs_port", (-5.45, +11.10, +0.16), (0, 0, 0), 1.32)
    place_va("va_ext_external_service_pod", "recon_pod_stbd_wing", (-2.25, -9.80, -0.08), (0, 0, 0), 1.22)
    place_va("va_ext_lerx_chine_strake", "lerx_stbd_root", (+5.35, -6.30, +0.36), (0, 0, 0), 1.48)

    # Sturdy Stealth Quad-Point Landing Gear Struts planted 100% FLUSH on Concrete Tarmac at Z = -1.650 m!
    for g_name, gx, gy, gscale in (
        ("gear_nose_port", +10.20, PORT_BOOM_Y, 1.06),
        ("gear_main_port",  -4.60, PORT_BOOM_Y, 1.10),
        ("gear_main_stbd",  -3.80, STBD_BOOM_Y, 1.10),
        ("gear_fore_stbd",  +5.80, STBD_BOOM_Y, 1.06),
    ):
        g_ob = place_va("va_ext_stealth_landing_gear", g_name, (gx, gy, GROUND_Z), (0, 0, 90), gscale)
        _ground_object_z(g_ob, GROUND_Z)

    # ==================================================================
    # 4. TANDEM TWIN-SEAT STEALTH COCKPIT (`va_cockpit_*` on Port Boom!)
    #    Pilot HUD dash lowered slightly (Z=+0.18, scale=0.80) under our unified frameless
    #    stealth bubble canopy -> 100% UNOBSTRUCTED pilot BVH sightline!
    # ==================================================================
    place_va("va_cockpit_ejection_seat",     "pilot_seat",      (+10.18, PORT_BOOM_Y, +0.20), (0, +6, -90), 0.88)
    place_va("va_cockpit_sidestick_hotas",   "pilot_hotas",     (+10.46, PORT_BOOM_Y, +0.20), (0, 0, -90),  0.86)
    place_va("va_cockpit_holo_hud_dash",     "pilot_hud_dash",  (+11.12, PORT_BOOM_Y, +0.18), (0, 0, -90),  0.80)

    # Stadium-Stepped Rear WSO / Recon Officer Station
    place_va("va_cockpit_ejection_seat",     "wso_seat",        (+7.28, PORT_BOOM_Y, +0.44), (0, +6, -90),  0.88)
    place_va("va_cockpit_wso_rear_station",  "wso_console",     (+8.32, PORT_BOOM_Y, +0.44), (0, 0, -90),   0.92)
    place_va("va_cockpit_avionics_firewall", "cockpit_firewall", (+6.15, PORT_BOOM_Y, +0.42), (0, 0, -90),  0.96)

    # ==================================================================
    # 5. WALKABLE TWIN-CREW VARDA STEALTH OPS CABIN (`va_int_*` + `va_sys_*`)
    # ==================================================================
    for cx in (-6.0, -4.0, -2.0, 0.0, +2.0, +4.0):
        place_va("va_int_floor_grate_spine_2m",    f"cabin_floor_{cx:+.0f}", (cx, 0.0, 0.0))
        place_va("va_int_ceiling_stealth_spine_2m", f"cabin_ceil_{cx:+.0f}", (cx, 0.0, 0.0))

    place_va("va_int_corridor_stealth_rib_2m", "wall_port_aft1", (-6.0, +1.20, 0.0))
    place_va("va_int_corridor_stealth_rib_2m", "wall_port_aft2", (-4.0, +1.20, 0.0))
    place_va("va_int_corridor_stealth_rib_2m", "wall_port_mid",  (-2.0, +1.20, 0.0))
    place_va("va_int_crew_jumpseat_pod_2m",    "crew_jumpseat",  (0.0,  +1.56, 0.0))
    place_va("va_int_corridor_stealth_rib_2m", "wall_port_fwd",  (+2.0, +1.20, 0.0))
    place_va("va_sys_conduit_flush_run_2m",    "conduit_port",   (+2.0, +1.18, +0.62))
    place_va("va_sys_relay_fuse_panel",        "fuse_panel_port", (+1.56, +1.16, +0.96))

    place_va("va_int_corridor_stealth_rib_2m", "wall_stbd_aft1", (-6.0, -1.20, 0.0), (0, 0, 180))
    place_va("va_int_corridor_stealth_rib_2m", "wall_stbd_aft2", (-4.0, -1.20, 0.0), (0, 0, 180))
    place_va("va_int_corridor_stealth_rib_2m", "wall_stbd_mid",  (-2.0, -1.20, 0.0), (0, 0, 180))
    place_va("va_sys_conduit_flush_run_2m",    "conduit_stbd_lo", (-2.0, -1.18, +0.62), (0, 0, 180))
    place_va("va_int_corridor_stealth_rib_2m", "wall_stbd_fwd",  (+4.0, -1.20, 0.0), (0, 0, 180))
    place_va("va_sys_conduit_flush_run_2m",    "conduit_stbd_hi", (0.0,  -1.20, +2.04), (0, 0, 180))

    rack_xs = (-1.00, 0.00, +1.00)
    lo_mods = ("va_sys_power_core_s1", "va_sys_shield_emitter_s1", "va_sys_cryo_cooler_s1")
    hi_mods = ("va_sys_capacitor_cell_s1", "va_sys_recon_avionics_pack", "va_sys_life_support_compact")
    for rx, lo_id, hi_id in zip(rack_xs, lo_mods, hi_mods):
        place_va(lo_id, f"bay_{lo_id}", (rx, -1.42, +0.06), (0, 0, 180))
        place_va(hi_id, f"bay_{hi_id}", (rx, -1.42, +1.00), (0, 0, 180))

    place_va("va_int_bulkhead_chevron_door_2m", "bulkhead_aft_eng", (-3.25, 0.0, 0.0))
    place_va("va_int_bulkhead_chevron_door_2m", "bulkhead_fwd_air", (+3.05, 0.0, 0.0))

    place_va("va_sys_engine_manifold_s2", "engine_manifold_s2", (-6.15, 0.0, 0.0), (0, 0, +90))
    place_va("va_sys_jump_spool_s1",      "jump_spool_s1",      (-4.65, -0.78, 0.0), (0, 0, +135))

    place_va("va_int_airlock_ventral_collar", "ventral_airlock", (+4.15, +0.05, -0.52), (0, 0, 0), 1.0)
    lad_ob = place_va("va_int_boarding_ladder_retractable", "boarding_ladder", (+4.15, +1.85, GROUND_Z), (0, 0, 180), 0.92)
    _ground_object_z(lad_ob, GROUND_Z)

    # ==================================================================
    # 6. HARD VERIFICATION AUDITS (CLEARCOAT=0 & PILOT BVH SIGHTLINE!) + REPORT
    # ==================================================================
    bpy.context.view_layer.update()
    pilot_eye = (+10.12, PORT_BOOM_Y, +1.42)
    cc_audit = audit_scene_clearcoat(objs)
    sight_audit = audit_cockpit_sightline(
        objs,
        pilot_eye,
        yaw_range_deg=(-24.0, +24.0),
        pitch_range_deg=(-6.0, +14.0),
        ignore_mat_substrings=("canopy", "glass", "emi_"),
        max_dist=30.0,
    )

    if not cc_audit["zero_clearcoat_pass"]:
        raise RuntimeError(f"Kestrel V6 clearcoat audit FAILED: {cc_audit['clearcoat_violations']}")

    total_tris = 0
    all_mat_names: set[str] = set()
    bmin = [1e9, 1e9, 1e9]
    bmax = [-1e9, -1e9, -1e9]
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

    def pt_s(x: float, y_bl: float, z: float) -> list[float]:
        """Converts Blender coords (+X fwd, +Y port, +Z up) -> SpaceShipSystems ship-space (+f, +r stbd, +u)."""
        return [round(x, 3), round(-y_bl, 3), round(z, 3)]

    glb_path = os.path.join(out_dir, "kestrel_v6.glb")
    glb_info: dict[str, Any] = {}
    if export_glb:
        export_objs_glb(objs, glb_path)
        glb_info = inspect_glb_materials(glb_path)

    report: dict[str, Any] = {
        "name": "kestrel_v6",
        "display_name": "Kestrel V6",
        "version": "v6.0_polaris_4k_recessed_stealth_gunship",
        "manufacturer": "Varda Aerospace",
        "hull_registry": "KESTREL // VA-11",
        "class": "gunship",
        "role": "Asymmetric Twin-Crew Long-Range Stealth Recon & Strike Gunship",
        "seats": 2,
        "triangles": total_tris,
        "object_count": len(objs),
        "sc_ext_greeble_instances": sc_greeble_count,
        "sc_ext_parts_used": dict(sorted(used_sc_parts.items())),
        "kit_parts_used": sorted(used_va_parts),
        "kit_part_type_count": len(used_va_parts),
        "clearcoat_audit": cc_audit,
        "cockpit_sightline_audit": sight_audit,
        "materials": sorted(all_mat_names),
        "glb": {"file": os.path.basename(glb_path), **glb_info},
        "comment": "Ship space, metres: f forward (+X), r right/starboard (-Y_bl), u up (+Z). Cabin floor u=0, ground u=-gear_m.",
        "gear_m": round(abs(GROUND_Z), 3),
        "belly_m": 0.56,
        "length": length,
        "width": width,
        "height": height,
        "bounds": {
            "f": [round(bmin[0], 3), round(bmax[0], 3)],
            "r": [round(-bmax[1], 3), round(-bmin[1], 3)],
            "u": [round(bmin[2], 3), round(bmax[2], 3)],
        },
        "hull_box": {
            "middle": [round((bmin[0] + bmax[0]) * 0.5, 3), round(-(bmin[1] + bmax[1]) * 0.5, 3), round((bmin[2] + bmax[2]) * 0.5, 3)],
            "half": [round(length * 0.5, 3), round(width * 0.5, 3), round(height * 0.5, 3)],
        },
        "seat": {"f": 10.18, "r": -PORT_BOOM_Y, "u": 0.20},
        "pilot_eye": {"f": 10.12, "r": -PORT_BOOM_Y, "u": 1.42},
        "stand_by_seat": {"f": 4.20, "r": -0.60, "u": 0.0},
        "boarding_point": {"f": 4.15, "r": -2.40, "u": GROUND_Z},
        "boarding_faces": [0.0, 1.0, 0.0],
        "rooms": [
            {"name": "stealth_ops_cabin", "label": "STEALTH OPS CABIN",    "box": {"f": [-3.2, 3.0],  "r": [-1.2, 1.2], "u": [0.0, 2.6]}},
            {"name": "aft_engineering",   "label": "AFT DRIVE BAY",        "box": {"f": [-6.8, -3.3], "r": [-1.2, 1.2], "u": [0.0, 2.6]}},
            {"name": "airlock_vestibule", "label": "VENTRAL AIRLOCK",      "box": {"f": [3.1, 5.1],   "r": [-1.2, 1.2], "u": [0.0, 2.6]}},
            {"name": "tandem_cockpit",    "label": "TANDEM RECON COCKPIT", "box": {"f": [6.1, 12.2],  "r": [-4.6, -3.0], "u": [0.2, 2.3]}},
        ],
        "doors": [
            {"name": "aft_chevron", "between": ["aft_engineering", "stealth_ops_cabin"], "at": [-3.25, 0.0, 0.0]},
            {"name": "fwd_chevron", "between": ["stealth_ops_cabin", "airlock_vestibule"], "at": [+3.05, 0.0, 0.0]},
        ],
        "stations": [
            {"name": "pilot",     "role": "pilot",  "seat": pt_s(10.18, PORT_BOOM_Y, 0.20), "stand": pt_s(4.20, 0.60, 0.0), "faces": [1.0, 0.0, 0.0]},
            {"name": "wso_recon", "role": "gunner", "seat": pt_s(7.28,  PORT_BOOM_Y, 0.44), "stand": pt_s(4.20, 0.60, 0.0), "faces": [1.0, 0.0, 0.0]},
            {"name": "jumpseat",  "role": "crew",   "seat": pt_s(0.0,   1.35, 0.0),         "stand": pt_s(0.0,  0.45, 0.0), "faces": [0.0, 1.0, 0.0]},
        ],
        "components": [
            {"name": "power_plant",       "kind": "power_plant",       "point": pt_s(-1.00, -1.42, 0.48), "stand": pt_s(-1.00, -0.45, 0.0), "size": [0.96, 0.65, 0.84]},
            {"name": "shield_generator",  "kind": "shield_generator",  "point": pt_s( 0.00, -1.42, 0.48), "stand": pt_s( 0.00, -0.45, 0.0), "size": [0.96, 0.65, 0.84]},
            {"name": "cooler",            "kind": "cooler",            "point": pt_s(+1.00, -1.42, 0.48), "stand": pt_s(+1.00, -0.45, 0.0), "size": [0.96, 0.66, 0.84]},
            {"name": "weapons_capacitor", "kind": "weapons_capacitor", "point": pt_s(-1.00, -1.42, 1.42), "stand": pt_s(-1.00, -0.45, 0.0), "size": [0.96, 0.65, 0.84]},
            {"name": "avionics",          "kind": "avionics",          "point": pt_s( 0.00, -1.42, 1.44), "stand": pt_s( 0.00, -0.45, 0.0), "size": [0.96, 0.67, 0.88]},
            {"name": "life_support",      "kind": "life_support",      "point": pt_s(+1.00, -1.42, 1.44), "stand": pt_s(+1.00, -0.45, 0.0), "size": [0.96, 0.65, 0.88]},
            {"name": "engine_manifold",   "kind": "engine",            "point": pt_s(-6.15,  0.00, 1.15), "stand": pt_s(-4.85,  0.00, 0.0), "size": [1.46, 2.40, 2.27]},
            {"name": "jump_drive",        "kind": "jump_drive",        "point": pt_s(-4.65, -0.78, 0.50), "stand": pt_s(-4.20,  0.10, 0.0), "size": [0.94, 0.68, 0.98]},
            {"name": "fuel_tank",         "kind": "fuel_tank",         "point": pt_s(-2.25, -9.80, 0.26), "stand": pt_s(-2.25, -9.80, GROUND_Z), "size": [3.14, 0.90, 0.82]},
        ],
        "conduits": [
            {"from": "power_plant", "to": "engine_manifold",   "kind": "power",   "junction": {"point": pt_s(+1.56, +1.16, 1.28), "stand": pt_s(+1.56, +0.45, 0.0)}},
            {"from": "power_plant", "to": "shield_generator",  "kind": "power",   "junction": {"point": pt_s(+1.56, +1.16, 1.28), "stand": pt_s(+1.56, +0.45, 0.0)}},
            {"from": "cooler",      "to": "weapons_capacitor", "kind": "coolant", "junction": {"point": pt_s(+1.56, +1.16, 1.28), "stand": pt_s(+1.56, +0.45, 0.0)}},
            {"from": "power_plant", "to": "avionics",          "kind": "power",   "junction": {"point": pt_s(+1.56, +1.16, 1.28), "stand": pt_s(+1.56, +0.45, 0.0)}},
        ],
        "guns": [
            {"name": "stbd_boom_rail_outer", "point": pt_s(+15.95, STBD_BOOM_Y - 0.28, +0.56), "direction": [1.0, 0.0, 0.0]},
            {"name": "stbd_boom_rail_inner", "point": pt_s(+15.95, STBD_BOOM_Y + 0.28, +0.56), "direction": [1.0, 0.0, 0.0]},
            {"name": "stbd_plasma_outer",    "point": pt_s(+11.72, STBD_BOOM_Y - 1.38, +0.62), "direction": [1.0, 0.0, 0.0]},
            {"name": "stbd_plasma_inner",    "point": pt_s(+10.80, STBD_BOOM_Y + 1.32, +0.48), "direction": [1.0, 0.0, 0.0]},
        ],
        "engine_nozzles": [
            {"name": "nozzle_port_2d", "point": pt_s(-15.25, +2.85, +0.88), "direction": [-1.0, 0.0, 0.0], "radius": 0.62},
            {"name": "nozzle_stbd_2d", "point": pt_s(-13.45, -3.45, +0.98), "direction": [-1.0, 0.0, 0.0], "radius": 0.62},
        ],
        "lights": [
            {"kind": "cockpit", "point": pt_s(+10.30, PORT_BOOM_Y, +1.65)},
            {"kind": "cabin",   "point": pt_s( 0.00,  0.00,        +2.35)},
            {"kind": "landing", "point": pt_s(+10.20, PORT_BOOM_Y, -0.60)},
            {"kind": "landing", "point": pt_s(+5.80,  STBD_BOOM_Y, -0.60)},
        ],
        "walk_graph": {
            "nodes": [
                {"at": pt_s(+4.15, +2.40, GROUND_Z)},
                {"at": pt_s(+4.15, +0.05, 0.0)},
                {"at": pt_s(+3.05,  0.00, 0.0)},
                {"at": pt_s( 0.00,  0.00, 0.0)},
                {"at": pt_s(-3.25,  0.00, 0.0)},
                {"at": pt_s(-4.85,  0.00, 0.0)},
            ],
            "edges": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5]],
        },
        "parts": [
            {"name": "gear_nose_port", "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 1.25]},
            {"name": "gear_main_port", "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 1.25]},
            {"name": "gear_main_stbd", "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 1.25]},
            {"name": "gear_fore_stbd", "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 1.25]},
        ],
    }

    if export_glb:
        rep_path = os.path.join(out_dir, "kestrel_v6_report.json")
        with open(rep_path, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
        print(
            f"[build_kestrel_v6] EXPORTED {glb_path} | {total_tris:,d} tris | {sc_greeble_count} sc_ext_* GLBs | "
            f"{glb_info.get('material_count', 0)} mats | {glb_info.get('file_bytes', 0) // 1024:,d} KB | "
            f"L={length}m W={width}m H={height}m | "
            f"clearcoat_pass={cc_audit['zero_clearcoat_pass']} ({cc_audit['checked_bsdf']} BSDFs) | "
            f"cockpit_clear={sight_audit['clear_pct']}% (center={sight_audit['center_cone_clear']})",
            flush=True,
        )

    return objs, report


def main() -> int:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_kestrel_v6_scene(bpy.context.scene, export_glb=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
