"""Frontier Trade & Starport Town v2 Preview Renderer (`preview_starport_town_v2.py`).

Builds & exports all 10 purpose-sculpted Frontier Starport Town v2 GLBs
(`starport_town_v2_kit.py`), loads our real sculpted 171k-tri Wyvern V4.5
(with all 5 deployed landing gear GLBs!) + `micro_kit` / `micro_kit_frontier` /
`micro_kit_variants` street, plaza, apron & interior dressing, and renders 4
dramatic 1600x900 96-sample Cycles OptiX GPU showcase shots into
`SourceAssets/generated/loc_kit/starport_town_v2/`:

  1. st2_1_frontier_starport_town_vista.jpg   — Sweeping golden-hour aerial vista of the ~240m Frontier Starport Town
  2. st2_2_eyelevel_high_street_plaza.jpg     — Eye-level (z=1.75m) High Street under skybridge -> Astrolabe Plaza -> Guildhall
  3. st2_3_starport_apron_wyvern_scale.jpg    — Low-angle unified twin-ship apron scale w/ 2 Wyvern V4.5s, ATC Tower & Guildhall
  4. st2_4_customs_trade_hall_interior.jpg    — Navigable Customs & Trade Hall interior framing docked Wyvern V4.5 & ATC outside

ALWAYS run on live NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_starport_town_v2.py \\
      --sync-out SourceAssets/generated/loc_kit/starport_town_v2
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
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import starport_town_v2_kit as st2  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

OUT_DIR = st2.ST2_OUT_DIR


# ==============================================================================================
# 1. Real Sculpted 171k-Tri Wyvern V4.5 Loader + All 5 Deployed Landing Gear GLBs
# ==============================================================================================
class WyvernFrontierCache:
    """Imports `SourceAssets/generated/ship_v4/ship.glb` + all 5 deployed landing gear GLBs once,
    applies Frontier-Civic weathered aerospace PBR, and grounds cleanly at Z = 0.0."""

    def __init__(self) -> None:
        self._parts: list[tuple[bpy.types.Mesh, Matrix]] | None = None
        self.tris: int = 0

    def _get_mat(self, slot_name: str, livery: str = "ochre") -> bpy.types.Material:
        key = f"ST2_Wyvern_{livery}_{slot_name}"
        existing = bpy.data.materials.get(key)
        if existing is not None:
            return existing
        s = slot_name.lower().split(".")[0]
        if s == "hull_primary":
            tint = (0.70, 0.67, 0.62) if livery == "ochre" else (0.54, 0.59, 0.62)
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=tint, climate="arid", climate_amount=0.14,
                wealth=0.78, wear=0.34, uv_scale=0.65, triplanar=True,
                rough_bias=-0.04, metallic_override=0.44, bump_strength=0.30,
            )
        if s in ("hull_secondary", "interior_panel"):
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.24, 0.27, 0.30), climate="arid", climate_amount=0.12,
                wealth=0.76, wear=0.36, uv_scale=0.72, triplanar=True,
                rough_bias=-0.02, metallic_override=0.72, bump_strength=0.34,
            )
        if s == "hull_accent":
            acc = (0.82, 0.36, 0.08) if livery == "ochre" else (0.14, 0.42, 0.46)
            return pbr.get_layered_material(
                key, "painted_steel", tint=acc, climate="arid", climate_amount=0.08,
                wealth=0.80, wear=0.30, uv_scale=0.80, triplanar=True,
                rough_bias=-0.02, metallic_override=0.22, bump_strength=0.30,
            )
        if s in ("armor_dark", "hull_trim", "hull_trim_sheet", "decal_dark", "interior_dark", "machinery"):
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.12, 0.135, 0.155), climate="arid", climate_amount=0.10,
                wealth=0.78, wear=0.34, uv_scale=0.85, triplanar=True,
                rough_bias=0.02, metallic_override=0.84, bump_strength=0.34,
            )
        if s == "metal_bare":
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.68, 0.72, 0.76), climate="none", climate_amount=0.0,
                wealth=0.92, wear=0.16, uv_scale=1.10, triplanar=True,
                rough_bias=-0.20, metallic_override=0.92, bump_strength=0.22,
            )
        if s in ("metal_dark", "floor_grate"):
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.14, 0.15, 0.17), climate="none", climate_amount=0.0,
                wealth=0.80, wear=0.32, uv_scale=1.0, triplanar=True,
                rough_bias=-0.02, metallic_override=0.88, bump_strength=0.34,
            )
        if s == "glass":
            return st2._make_civic_visor_glass(key, tint=(0.04, 0.08, 0.11), emit_rgb=(1.00, 0.64, 0.22), emit_str=0.45)
        if s in ("seat_fabric", "rubber"):
            return pbr.get_layered_material(
                key, "canvas_tarp", tint=(0.09, 0.09, 0.10), climate="none", climate_amount=0.0,
                wealth=0.85, wear=0.22, uv_scale=2.2, triplanar=True,
                rough_bias=0.24, metallic_override=0.0, bump_strength=0.30,
            )
        if s == "hazard":
            return pbr.get_layered_material(
                key, "painted_steel", tint=(0.94, 0.62, 0.06), climate="none", climate_amount=0.0,
                wealth=0.85, wear=0.24, uv_scale=1.0, triplanar=True,
                rough_bias=0.02, metallic_override=0.16, bump_strength=0.30,
            )
        if s == "engine_glow":
            return pbr.get_emissive_material(key, (0.16, 0.88, 1.00), strength=12.0)
        if s == "light_white":
            return pbr.get_emissive_material(key, (1.00, 0.94, 0.84), strength=11.0)
        if s == "light_red":
            return pbr.get_emissive_material(key, (1.00, 0.16, 0.05), strength=11.0)
        if s == "light_green":
            return pbr.get_emissive_material(key, (0.18, 0.96, 0.36), strength=11.0)
        return pbr.get_layered_material(
            key, "brushed_titanium", tint=(0.36, 0.39, 0.42), climate="arid", climate_amount=0.10,
            wealth=0.82, wear=0.28, uv_scale=0.80, triplanar=True,
            metallic_override=0.72, bump_strength=0.28,
        )

    def _load(self) -> list[tuple[bpy.types.Mesh, Matrix, list[str]]]:
        if self._parts is not None:
            return self._parts
        ship_dir = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4")
        primary = os.path.join(ship_dir, "ship.glb")
        if not os.path.isfile(primary):
            print(f"[preview_starport_town_v2] WARNING: missing {primary}!", flush=True)
            self._parts = []
            return self._parts

        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=primary)
        imported = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()
        mesh_objs = [o for o in imported if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0]

        for gname in (
            "part_gear_main_l.glb",
            "part_gear_main_r.glb",
            "part_gear_nose.glb",
            "part_gear_nose_foot.glb",
            "part_gear_nose_brace.glb",
        ):
            gp = os.path.join(ship_dir, gname)
            if os.path.isfile(gp):
                b_g = set(bpy.data.objects)
                bpy.ops.import_scene.gltf(filepath=gp)
                g_objs = [o for o in bpy.data.objects if o not in b_g]
                bpy.context.view_layer.update()
                imported.extend(g_objs)
                mesh_objs.extend([o for o in g_objs if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0])

        lo_x = lo_y = lo_z = 1e9
        hi_x = hi_y = hi_z = -1e9
        total_tris = 0
        parts: list[tuple[bpy.types.Mesh, Matrix, list[str]]] = []
        for o in mesh_objs:
            mw = o.matrix_world.copy()
            m = o.data
            slot_names = [mat.name if mat is not None else "default" for mat in m.materials]
            for i, sname in enumerate(slot_names):
                m.materials[i] = self._get_mat(sname, livery="ochre")
            m.calc_loop_triangles()
            total_tris += len(m.loop_triangles)
            for v in m.vertices:
                wp = mw @ v.co
                lo_x, hi_x = min(lo_x, wp.x), max(hi_x, wp.x)
                lo_y, hi_y = min(lo_y, wp.y), max(hi_y, wp.y)
                lo_z, hi_z = min(lo_z, wp.z), max(hi_z, wp.z)
            m.use_fake_user = True
            for mat in m.materials:
                if mat is not None:
                    mat.use_fake_user = True
            parts.append((m, mw, slot_names))

        cx, cy = (lo_x + hi_x) * 0.5, (lo_y + hi_y) * 0.5
        shift = Matrix.Translation(Vector((-cx, -cy, -lo_z)))
        self._parts = [(m, shift @ mw, snames) for (m, mw, snames) in parts]
        self.tris = total_tris
        for o in imported:
            if o.name in bpy.data.objects:
                bpy.data.objects.remove(o, do_unlink=True)
        print(
            f"[preview_starport_town_v2] Loaded Wyvern V4.5 + 5 Gear GLBs: "
            f"{len(self._parts)} meshes, {total_tris:,d} tris, "
            f"{hi_x - lo_x:.2f}m x {hi_y - lo_y:.2f}m x {hi_z - lo_z:.2f}m",
            flush=True,
        )
        return self._parts

    def place(
        self,
        collection: bpy.types.Collection,
        loc: tuple[float, float, float],
        yaw_deg: float = 0.0,
        scale: float = 1.0,
        livery: str = "ochre",
        tag: str = "WyvernV45",
    ) -> int:
        parts = self._load()
        if not parts:
            return 0
        root_m = (
            Matrix.Translation(Vector(loc))
            @ Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ").to_matrix().to_4x4()
            @ Matrix.Scale(scale, 4)
        )
        for idx, (mesh, local_m, snames) in enumerate(parts):
            obj = bpy.data.objects.new(f"{tag}_{idx:02d}", mesh)
            obj.matrix_world = root_m @ local_m
            if livery != "ochre":
                for si, sname in enumerate(snames):
                    if si < len(obj.material_slots):
                        obj.material_slots[si].link = "OBJECT"
                        obj.material_slots[si].material = self._get_mat(sname, livery=livery)
            collection.objects.link(obj)
        return self.tris


# ==============================================================================================
# 2. Cycles OptiX GPU, Camera, Lights (`hide_glossy`), Golden-Hour Sky & Highland Mesa Terrain
# ==============================================================================================
def configure_render(
    scene: bpy.types.Scene,
    width: int = 1600,
    height: int = 900,
    samples: int = 96,
    exposure: float = 0.0,
) -> None:
    pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.cycles.adaptive_threshold = 0.014
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 5.0
    scene.cycles.volume_max_steps = 20
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 24.0) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("ST2Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.10
    cam_data.clip_end = 5000.0
    cam_obj = bpy.data.objects.new("ST2Cam", cam_data)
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
    rot_deg=(0.0, 0.0, 0.0),
    target=None,
    size: float = 1.0,
    size_y: float | None = None,
    angle_deg: float = 1.4,
    spot_deg: float = 82.0,
    spot_blend: float = 0.50,
    hide_glossy: bool = False,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type=ltype)
    ldata.energy = float(energy)
    ldata.color = color
    if ltype == "AREA":
        if size_y is not None:
            ldata.shape = "RECTANGLE"
            ldata.size = float(size)
            ldata.size_y = float(size_y)
        else:
            ldata.size = float(size)
    elif ltype == "POINT":
        ldata.shadow_soft_size = float(size)
    elif ltype == "SPOT":
        ldata.shadow_soft_size = float(size)
        ldata.spot_size = math.radians(spot_deg)
        ldata.spot_blend = float(spot_blend)
    elif ltype == "SUN":
        ldata.angle = math.radians(angle_deg)
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = Vector(loc)
    if target is not None:
        lobj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    else:
        lobj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    if hide_glossy:
        lobj.visible_camera = False
        lobj.visible_glossy = False
        lobj.visible_transmission = False
    collection.objects.link(lobj)
    return lobj


def set_golden_hour_world(
    scene: bpy.types.Scene,
    sun_dir: tuple[float, float, float] = (-0.72, 0.54, 0.24),
    strength: float = 1.05,
) -> None:
    """Late-afternoon desert-highland golden-hour sky with warm amber horizon & crisp cobalt zenith."""
    world = bpy.data.worlds.new("ST2_GoldenHourWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.06
    mr.inputs["From Max"].default_value = 0.56
    mr.clamp = True
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "B_SPLINE"
    ramp.color_ramp.elements[0].position = 0.00
    ramp.color_ramp.elements[0].color = (0.34, 0.21, 0.13, 1.0)   # warm ochre ground bounce
    e_hor = ramp.color_ramp.elements.new(0.14)
    e_hor.color = (0.98, 0.62, 0.30, 1.0)                          # rich golden-amber horizon
    e_mid = ramp.color_ramp.elements.new(0.42)
    e_mid.color = (0.42, 0.56, 0.78, 1.0)                          # clear crisp desert sky blue
    ramp.color_ramp.elements[1].position = 0.96
    ramp.color_ramp.elements[1].color = (0.10, 0.22, 0.44, 1.0)    # deep alpine-highland cobalt zenith
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])

    # Warm directional solar horizon bloom
    sd = Vector(sun_dir).normalized()
    vdot = nt.nodes.new("ShaderNodeVectorMath")
    vdot.operation = "DOT_PRODUCT"
    vdot.inputs[1].default_value = (sd.x, sd.y, sd.z)
    nt.links.new(tc.outputs["Generated"], vdot.inputs[0])
    g_map = nt.nodes.new("ShaderNodeMapRange")
    g_map.clamp = True
    g_map.inputs["From Min"].default_value = 0.62
    g_map.inputs["From Max"].default_value = 1.00
    nt.links.new(vdot.outputs["Value"], g_map.inputs["Value"])
    g_pow = nt.nodes.new("ShaderNodeMath")
    g_pow.operation = "POWER"
    g_pow.inputs[1].default_value = 3.5
    nt.links.new(g_map.outputs["Result"], g_pow.inputs[0])
    g_mul = nt.nodes.new("ShaderNodeMath")
    g_mul.operation = "MULTIPLY"
    g_mul.inputs[1].default_value = 0.72
    nt.links.new(g_pow.outputs["Value"], g_mul.inputs[0])

    sky_col = pbr._mix_rgba(nt, "ADD", g_mul.outputs["Value"], ramp.outputs["Color"], (1.00, 0.72, 0.34), clamp_result=False)
    nt.links.new(sky_col, bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _make_highland_mesa_terrain_mat() -> bpy.types.Material:
    """Craggy stratified terracotta-ochre arid highland mesa rock + sandy plateau dust."""
    name = "ST2_HighlandMesaTerrain"
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.88

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    n_crag = nt.nodes.new("ShaderNodeTexNoise")
    n_crag.inputs["Scale"].default_value = 0.095
    n_crag.inputs["Detail"].default_value = 11.0
    n_crag.inputs["Roughness"].default_value = 0.74
    nt.links.new(geom.outputs["Position"], n_crag.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 0.55
    n_fine.inputs["Detail"].default_value = 8.0
    n_fine.inputs["Roughness"].default_value = 0.68
    nt.links.new(geom.outputs["Position"], n_fine.inputs["Vector"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 0.16
    wave.inputs["Distortion"].default_value = 4.8
    wave.inputs["Detail"].default_value = 7.0
    nt.links.new(geom.outputs["Position"], wave.inputs["Vector"])

    # Warm Ferrix / Utah highland red-ochre rock strata (rich contrast — never smooth pale beige sand!)
    strata = pbr._mix_rgba(nt, "MIX", wave.outputs["Fac"], (0.11, 0.045, 0.025), (0.34, 0.16, 0.082))
    crag = pbr._mix_rgba(nt, "MULTIPLY", 0.58, strata, n_crag.outputs["Color"])
    dust_mask = pbr._map_range(nt, sep_n.outputs["Z"], 0.84, 0.98, 0.0, 0.72)
    final_col = pbr._mix_rgba(nt, "MIX", dust_mask, crag, (0.38, 0.23, 0.13))
    nt.links.new(final_col, bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 1.00
    bump.inputs["Distance"].default_value = 2.6
    nt.links.new(pbr._mix_float(nt, 0.35, n_crag.outputs["Fac"], n_fine.outputs["Fac"]), bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_highland_mesa_terrain(col: bpy.types.Collection) -> None:
    """Sculpted arid-highland craggy mesa basin cradling the ~240m Frontier Starport Town plateau at Z = -0.18m."""
    nx, ny = 200, 200
    xs = np.linspace(-920.0, 920.0, nx)
    ys = np.linspace(-780.0, 960.0, ny)
    xx, yy = np.meshgrid(xs, ys)

    h = np.zeros_like(xx)
    for freq, amp, ph in ((0.0046, 1.0, 0.5), (0.011, 0.54, 2.0), (0.024, 0.30, 3.6), (0.052, 0.16, 5.2)):
        n1 = np.sin(xx * freq + ph) * np.cos(yy * freq * 1.12 - ph * 0.6)
        n2 = np.cos((xx * 0.72 + yy * 0.69) * freq * 1.22 + ph) * np.sin((xx * 0.61 - yy * 0.79) * freq * 0.94)
        h += amp * (np.clip(1.0 - np.abs(n1 * 0.54 + n2 * 0.46), 0.0, 1.0) ** 2.1)

    # Sharp stepped flat-topped highland mesas encircling the distant horizon (leaving 32%+ open golden sky!)
    terraced = np.floor(np.clip(h * 1.08, 0.0, 0.88) * 5.0) / 5.0 * 0.62 + h * 0.38
    dist_r = np.sqrt(((xx - 4.0) / 1.05) ** 2 + ((yy - 8.0) / 1.05) ** 2)
    ring_mesa = np.clip((dist_r - 175.0) / 310.0, 0.0, 1.0) ** 1.35
    # Keep a dramatic canyon pass opening toward the NE camera & South approach road
    ne_clear = 1.0 - 0.72 * np.exp(-(((xx - 120.0) / 140.0) ** 2)) * np.exp(-(((yy - 135.0) / 140.0) ** 2))
    zz = -0.8 + ring_mesa * ne_clear * (86.0 * terraced + 14.0) + (1.0 - ring_mesa) * ((h - 0.5) * 4.4)

    # Flat sculpted town mesa bench covering the entire ~240m town + starport apron cleanly at Z = -0.18m
    town_flat = np.exp(-(((xx - 4.0) / 118.0) ** 6)) * np.exp(-(((yy - 6.0) / 106.0) ** 6))
    zz = zz * (1.0 - town_flat) + (-0.18) * town_flat

    bm = bmesh.new()
    verts = [[bm.verts.new((float(xx[j, i]), float(yy[j, i]), float(zz[j, i]))) for i in range(nx)] for j in range(ny)]
    for j in range(ny - 1):
        for i in range(nx - 1):
            bm.faces.new([verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]])
    mesh = bpy.data.meshes.new("ST2_HighlandTerrain")
    bm.to_mesh(mesh)
    bm.free()
    mesh.shade_smooth()
    mesh.materials.append(_make_highland_mesa_terrain_mat())
    col.objects.link(bpy.data.objects.new("ST2_HighlandTerrain", mesh))


def build_town_paving_and_retaining_infrastructure(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> None:
    """Hand-crafted paved High Street, Central Civic Plaza, Starport Approach, Retaining Curbs & Expansion Seams.
    ZERO bare flat slabs — full scanned PBR sandstone flagstone + titanium drainage channels & expansion seams!"""
    tb = st2.TownBuilder("ST2_TownPavingInfra")

    # 1. Main High Street & Entry Approach Road (X=-7.5..+7.5, Y=-110..-8, Z=0.0)
    tb.chamfer_box((0.0, -56.0, -0.12), (15.6, 108.0, 0.24), cut=0.4, mat="st2_paver_stone", bucket="struct")
    # Recessed dark titanium expansion seam grid & central storm-drain grate channel along High Street
    tb.box((0.0, -52.0, 0.008), (0.68, 96.0, 0.016), "mk_grate", bucket="fine")
    for sx in (-4.4, +4.4):
        tb.box((sx, -52.0, 0.010), (0.20, 96.0, 0.020), "st2_slate_titanium", bucket="raw")
    for gy in range(-96, -6, 6):
        tb.box((0.0, float(gy), 0.010), (14.8, 0.18, 0.020), "st2_gunmetal_forged", bucket="raw")
    # Raised sandstone pedestrian sidewalks flanking High Street (Z=+0.14m)
    for sx in (-1.0, 1.0):
        tb.chamfer_box((sx * 8.4, -39.0, -0.02), (3.2, 52.0, 0.30), cut=0.08, mat="st2_sandstone_conc", bucket="struct")
        tb.box((sx * 6.82, -39.0, 0.13), (0.14, 52.0, 0.06), "st2_slate_titanium", bucket="mech")

    # 2. Central Civic Plaza Flagstone Deck (X=-44..+46, Y=-16..+46, Z=0.0)
    tb.chamfer_box((2.0, 15.0, -0.14), (92.0, 62.0, 0.28), cut=4.0, mat="st2_paver_stone", bucket="struct")
    # Architectural concentric titanium expansion strips framing the Astrolabe Plaza (centered 0, +2)
    for gx in range(-36, 42, 12):
        tb.box((float(gx), 15.0, 0.008), (0.24, 58.0, 0.016), "st2_slate_titanium", bucket="raw")
    for gy in (-10.0, +2.0, +14.0, +26.0, +38.0):
        tb.box((2.0, gy, 0.008), (88.0, 0.24, 0.016), "st2_slate_titanium", bucket="raw")

    # 3. Secondary Side Streets (West Market Lane & East Freight Avenue) + Starport Apron Connector
    tb.chamfer_box((-36.0, -34.0, -0.14), (56.0, 38.0, 0.28), cut=2.0, mat="st2_paver_stone", bucket="struct")
    tb.chamfer_box((+38.0, -34.0, -0.14), (56.0, 38.0, 0.28), cut=2.0, mat="st2_paver_stone", bucket="struct")
    # Heavy asphalt freight apron linking East Cargo Warehouse & Starport Apron
    tb.chamfer_box((56.0, 56.0, -0.14), (48.0, 42.0, 0.28), cut=2.5, mat="st2_apron_asphalt", bucket="struct")
    tb.chamfer_box((-46.0, 48.0, -0.14), (44.0, 48.0, 0.28), cut=2.5, mat="st2_apron_asphalt", bucket="struct")

    # 4. Low Perimeter Frontier Town Retaining Walls flanking the Gatehouse (Y=-64m, Z=-2.0..2.8m)
    for sx in (-1.0, 1.0):
        # Angled perimeter defensive/windbreak wall wings with recessed concrete panels & titanium cap
        tb.tapered_prism(
            [(sx * 12.2, -66.2), (sx * 54.0, -60.2), (sx * 54.0, -57.2), (sx * 12.2, -62.4)],
            [(sx * 12.2, -65.6), (sx * 53.6, -59.8), (sx * 53.6, -57.6), (sx * 12.2, -62.8)],
            -2.2, 2.8, mat="st2_sandstone_conc", bucket="mega",
        )
        tb.beam((sx * 12.2, -64.2, 2.95), (sx * 53.8, -58.7, 2.95), 0.72, 2.6, "st2_slate_titanium", bucket="struct")
        # Buttress piers along perimeter wall
        for t in (0.22, 0.48, 0.74, 0.98):
            wx = sx * (12.2 + t * 41.6)
            wy = -64.2 + t * 5.5
            tb.chamfer_box((wx, wy, 1.65), (1.8, 3.6, 3.6), cut=0.22, mat="st2_sandstone_conc", bucket="struct")
            tb.box((wx, wy - 1.82, 2.45), (0.65, 0.08, 0.14), "mk_emissive_amber", bucket="raw")

    mesh = tb.finish(mats)
    obj = bpy.data.objects.new("ST2_TownPavingInfra", mesh)
    col.objects.link(obj)


# ==============================================================================================
# 3. Complete Cohesive ~240m Frontier Starport Town Masterplan Assembler
# ==============================================================================================
def assemble_frontier_starport_town(
    col: bpy.types.Collection,
    town_cache: dict[str, bpy.types.Mesh],
    prop_cache: dict[str, bpy.types.Mesh],
    mats: dict[str, bpy.types.Material],
    wyverns: WyvernFrontierCache,
) -> dict[str, int]:
    """Assembles the entire cohesive ~240m Frontier Trade & Starport Town once — shared by all 4 shots!"""
    combined = {**town_cache, **prop_cache}
    asm = mk.MicroAssembler(combined, collection=col)

    # 1. Sculpted Arid-Highland Mesa Terrain + Paved Street/Plaza/Retaining Infrastructure
    build_highland_mesa_terrain(col)
    build_town_paving_and_retaining_infrastructure(col, mats)

    # 2. HERO STARPORT DISTRICT (North Edge, Y = +46..+82m)
    # ONE Unified Seamless 64m x 36m Twin-Ship Starport Landing Apron (ZERO side-by-side seam!)
    asm.stamp("st2_unified_twin_starport_apron_64m", loc=(+16.0, +64.0, 0.0), rot_deg=(0.0, 0.0, 0.0))
    # Purpose-sculpted 36m Canted ATC & Comms Tower commanding the apron & town skyline
    asm.stamp("st2_control_tower_monolith_36m", loc=(-25.0, +68.0, 0.0), rot_deg=(0.0, 0.0, -24.0))
    # Two Real Sculpted 171k-Tri Wyvern V4.5s on Deployed Landing Gear (centered on both octagonal PAD 01 reticles!)
    ship_tris = 0
    ship_tris += wyverns.place(col, (+0.5, +64.0, 0.036), yaw_deg=-122.0, scale=1.0, livery="ochre", tag="Wyvern_Pad01")
    ship_tris += wyverns.place(col, (+31.5, +64.0, 0.036), yaw_deg=-52.0, scale=1.0, livery="teal", tag="Wyvern_Pad02")

    # Starport Apron Ground Support Hardware (seated cleanly at Z = 0.0 — ZERO floating props!)
    asm.stamp("mk_pipe_manifold_wall__ind", loc=(+44.2, +57.8, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.95)
    asm.stamp("mk_pipe_bundle_4m",          loc=(+40.8, +55.6, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.95)
    asm.stamp("mk_pipe_elbow_manifold",     loc=(+38.2, +55.6, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=0.95)
    asm.stamp("mkf_strapped_cargo_cluster", loc=(+39.4, +52.4, 0.0), rot_deg=(0.0, 0.0, 18.0), scale=1.05)
    asm.stamp("mkf_strapped_cargo_cluster", loc=(+36.8, +51.6, 0.0), rot_deg=(0.0, 0.0, -14.0), scale=1.0)
    asm.stamp("mkf_cable_reel_and_hoses",   loc=(+34.5, +53.4, 0.0), rot_deg=(0.0, 0.0, 32.0), scale=1.0)
    asm.stamp("mk_floodlight__ind",         loc=(+44.5, +49.8, 0.0), rot_deg=(0.0, 0.0, -135.0), scale=1.0)
    asm.stamp("mk_switchgear_box",          loc=(+15.6, +51.2, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=1.0)
    asm.stamp("mkf_strapped_cargo_cluster", loc=(+13.2, +52.4, 0.0), rot_deg=(0.0, 0.0, 26.0), scale=1.0)
    asm.stamp("mk_cryo_sphere_cluster",     loc=(-19.0, +53.5, 0.0), rot_deg=(0.0, 0.0, 15.0), scale=1.08)
    asm.stamp("mk_radiator_fin_bank",       loc=(-14.5, +54.5, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=1.0)
    asm.stamp("mk_comms__ind",              loc=(-31.5, +55.5, 0.0), rot_deg=(0.0, 0.0, -35.0), scale=1.05)

    # 3. CIVIC CORE: Trade Guildhall + Navigable Customs & Trade Hall + Central Astrolabe Plaza
    # Landmark 4-storey Trade Guildhall crowning the NW Plaza head (angled to command High Street & Apron!)
    asm.stamp("st2_trade_guildhall_32m", loc=(-16.5, +28.5, 0.0), rot_deg=(0.0, 0.0, -16.0))
    # Navigable 32m x 18m x 11m Customs & Trade Hall on NE Plaza head (panoramic +Y bay looks straight onto Apron & Wyverns!)
    asm.stamp("st2_customs_trade_hall_interior_32m", loc=(+18.0, +31.0, 0.0), rot_deg=(0.0, 0.0, 0.0))
    # Central 16m Stepped Astrolabe Water-Condenser Fountain Plaza centerpiece!
    asm.stamp("st2_civic_plaza_monument_16m", loc=(0.0, +2.0, 0.0), rot_deg=(0.0, 0.0, 0.0))

    # 4. CARGO & FREIGHT DISTRICTS (East & West Flanks)
    asm.stamp("st2_cargo_customs_warehouse_28m", loc=(+66.0, +54.0, 0.0), rot_deg=(0.0, 0.0, -90.0))
    asm.stamp("st2_cargo_customs_warehouse_28m", loc=(-56.0, +32.0, 0.0), rot_deg=(0.0, 0.0, +90.0))
    # Secondary freight yard warehouse south-east
    asm.stamp("st2_cargo_customs_warehouse_28m", loc=(+58.0, +8.0, 0.0), rot_deg=(0.0, 0.0, -180.0))

    # 5. HIGH STREET CORRIDOR (Y = -64..-12m): Skybridge + Entry Gatehouse + Varied Alternating Townhouses!
    # 24m Frontier Town Entry Gatehouse framing arrival on South Road
    asm.stamp("st2_perimeter_gatehouse_24m", loc=(0.0, -64.0, 0.0), rot_deg=(0.0, 0.0, 0.0))
    # 16m Covered Pedestrian Skybridge spanning High Street cleanly at Y = -22m
    asm.stamp("st2_street_skybridge_arcade_16m", loc=(0.0, -22.0, 0.0), rot_deg=(0.0, 0.0, 0.0))

    # High Street West Side (X = -15.4, facing +X onto High Street -> rot_z = +90 deg)
    # Alternating 20m 3-storey wide & 12m 2-storey chamfered corner variants (ZERO identical adjacent clones!)
    asm.stamp("st2_arcade_townhouse_wide_20m",   loc=(-15.4, -36.5, 0.0), rot_deg=(0.0, 0.0, +90.0))
    asm.stamp("st2_arcade_townhouse_narrow_12m", loc=(-14.8, -14.5, 0.0), rot_deg=(0.0, 0.0, +90.0))
    asm.stamp("st2_arcade_townhouse_narrow_12m", loc=(-15.0, -53.5, 0.0), rot_deg=(0.0, 0.0, +90.0))

    # High Street East Side (X = +15.4, facing -X onto High Street -> rot_z = -90 deg)
    # Deliberately staggered rhythm vs West Side for authentic lived-in Star Wars Ferrix silhouette!
    asm.stamp("st2_arcade_townhouse_narrow_12m", loc=(+14.8, -33.5, 0.0), rot_deg=(0.0, 0.0, -90.0))
    asm.stamp("st2_arcade_townhouse_wide_20m",   loc=(+15.4, -50.5, 0.0), rot_deg=(0.0, 0.0, -90.0))
    asm.stamp("st2_arcade_townhouse_wide_20m",   loc=(+15.8, -12.5, 0.0), rot_deg=(0.0, 0.0, -90.0))

    # 6. SURROUNDING TERRACED TOWN QUARTERS (West & East Residential / Market Blocks filling ~240m footprint!)
    # Plaza West Terrace flanking Astrolabe Plaza
    asm.stamp("st2_arcade_townhouse_wide_20m",   loc=(-32.0, +2.0, 0.0), rot_deg=(0.0, 0.0, +90.0))
    asm.stamp("st2_arcade_townhouse_narrow_12m", loc=(-34.0, -16.0, 0.0), rot_deg=(0.0, 0.0, 0.0))
    asm.stamp("st2_arcade_townhouse_wide_20m",   loc=(-38.0, -40.0, 0.0), rot_deg=(0.0, 0.0, 0.0))
    asm.stamp("st2_arcade_townhouse_narrow_12m", loc=(-56.0, -38.0, 0.0), rot_deg=(0.0, 0.0, +90.0))
    asm.stamp("st2_arcade_townhouse_wide_20m",   loc=(-54.0, -12.0, 0.0), rot_deg=(0.0, 0.0, +90.0))

    # Plaza East Terrace & Merchant Quarter
    asm.stamp("st2_arcade_townhouse_narrow_12m", loc=(+34.0, +4.0, 0.0), rot_deg=(0.0, 0.0, -90.0))
    asm.stamp("st2_arcade_townhouse_wide_20m",   loc=(+38.0, -24.0, 0.0), rot_deg=(0.0, 0.0, 0.0))
    asm.stamp("st2_arcade_townhouse_narrow_12m", loc=(+38.0, -44.0, 0.0), rot_deg=(0.0, 0.0, +180.0))
    asm.stamp("st2_arcade_townhouse_wide_20m",   loc=(+56.0, -34.0, 0.0), rot_deg=(0.0, 0.0, -90.0))

    # 7. LIVED-IN HIGH STREET & PLAZA STREETSCAPE DRESSING (`micro_kit_frontier` + `micro_kit`)
    # Storm-drain curbs, cantilevered street lamps, market kiosks, catenary awnings, bonsai planters & cargo!
    for sy in (-46.0, -38.0, -30.0, -14.0):
        asm.stamp("mkf_storm_drain_curb_4m", loc=(-7.2, sy, 0.0), rot_deg=(0.0, 0.0, +90.0), scale=1.0)
        asm.stamp("mkf_storm_drain_curb_4m", loc=(+7.2, sy, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=1.0)

    # Arched Civic Street Lamps lining High Street & Plaza
    for ly in (-54.0, -40.0, -28.0, -12.0, +14.0):
        asm.stamp("mkf_street_lamp_arch_4m", loc=(-7.6, ly, 0.12), rot_deg=(0.0, 0.0, +90.0), scale=1.0)
        asm.stamp("mkf_street_lamp_arch_4m", loc=(+7.6, ly, 0.12), rot_deg=(0.0, 0.0, -90.0), scale=1.0)

    # Bustling High Street Vendor Kiosks & Draped Catenary Awnings (carefully framed for Shot 2!)
    asm.stamp("mkf_street_kiosk_counter_4m", loc=(-8.4, -34.0, 0.12), rot_deg=(0.0, 0.0, +90.0), scale=0.96)
    asm.stamp("mkf_street_kiosk_counter_4m", loc=(+8.4, -29.5, 0.12), rot_deg=(0.0, 0.0, -90.0), scale=0.96)
    asm.stamp("mkf_street_kiosk_counter_4m", loc=(-8.6, -15.0, 0.12), rot_deg=(0.0, 0.0, +90.0), scale=0.96)
    asm.stamp("mkf_catenary_awning_4m",      loc=(-9.2, -41.5, 0.12), rot_deg=(0.0, 0.0, +90.0), scale=1.05)
    asm.stamp("mkf_catenary_awning_4m",      loc=(+9.2, -37.5, 0.12), rot_deg=(0.0, 0.0, -90.0), scale=1.05)
    asm.stamp("mkf_awning_membrane_civic_4m", loc=(+9.2, -13.5, 0.12), rot_deg=(0.0, 0.0, -90.0), scale=1.05)

    # Gnarled Sculpted Bonsai Planters & Civic Benches along High Street & Astrolabe Plaza
    for px, py, yaw in (
        (-7.4, -44.2, 22.0), (+7.4, -42.6, -34.0),
        (-7.4, -27.5, 65.0), (+7.4, -25.2, -18.0),
        (-11.5, +11.0, 42.0), (+11.5, +11.0, -52.0),
        (-16.0, -8.5, 15.0), (+16.0, -8.5, -28.0),
    ):
        asm.stamp("mkf_sculpted_planter_tree", loc=(px, py, 0.12), rot_deg=(0.0, 0.0, yaw), scale=0.98)

    asm.stamp("mkf_civic_planter_bench_4m", loc=(-7.8, -38.2, 0.12), rot_deg=(0.0, 0.0, +90.0), scale=0.88)
    asm.stamp("mkf_civic_planter_bench_4m", loc=(+7.8, -34.2, 0.12), rot_deg=(0.0, 0.0, -90.0), scale=0.88)
    asm.stamp("mkf_transit_totem_holo",     loc=(-6.6, -18.5, 0.12), rot_deg=(0.0, 0.0, +28.0), scale=0.94)
    asm.stamp("mkf_transit_totem_holo",     loc=(+6.6, -18.5, 0.12), rot_deg=(0.0, 0.0, -28.0), scale=0.94)

    # Grounded Street Cargo Pallets, Cable Reels & Peripheral Utility Yards (Solar + Water Cisterns!)
    asm.stamp("mkf_strapped_cargo_cluster", loc=(+6.8, -40.8, 0.12), rot_deg=(0.0, 0.0, -22.0), scale=0.95)
    asm.stamp("mkf_strapped_cargo_cluster", loc=(-6.9, -29.8, 0.12), rot_deg=(0.0, 0.0, +16.0), scale=0.92)
    asm.stamp("mkf_cable_reel_and_hoses",   loc=(+6.9, -31.8, 0.12), rot_deg=(0.0, 0.0, 45.0), scale=0.90)
    asm.stamp("mkf_holo_bounty_jukebox",    loc=(-8.6, -31.0, 0.12), rot_deg=(0.0, 0.0, +90.0), scale=0.95)

    # Peripheral Frontier Utility Cluster (Solar Wings + Moisture Condensers + Water Cisterns on West & East rims)
    for ux in (-70.0, -64.0, -58.0):
        asm.stamp("mkf_solar_wing_panel_4m",     loc=(ux, +12.0, 0.0), rot_deg=(0.0, 0.0, 15.0), scale=1.15)
        asm.stamp("mkf_atmo_condenser_fin_unit", loc=(ux + 2.0, +4.0, 0.0), scale=1.12)
    for cx in (-44.0, -39.0, -34.0):
        asm.stamp("mkf_water_cistern_pod", loc=(cx, +52.0, 0.0), scale=1.12)
    for sx in (+48.0, +54.0, +60.0):
        asm.stamp("mkf_strapped_cargo_cluster", loc=(sx, +32.0, 0.0), rot_deg=(0.0, 0.0, sx * 3.0), scale=1.25)

    stats = asm.stats()
    stats["ship_tris"] = ship_tris
    stats["total_scene_tris"] = stats["total_tris"] + ship_tris
    return stats


# ==============================================================================================
# 4. Four Dramatic 1600x900 96-Sample Cycles OptiX Shots
# ==============================================================================================
def _clear_lights_and_cams(scene: bpy.types.Scene, light_col_name: str = "ST2_ShotLights") -> bpy.types.Collection:
    old = bpy.data.collections.get(light_col_name)
    if old is not None:
        for o in list(old.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        if old.name in scene.collection.children:
            scene.collection.children.unlink(old)
        bpy.data.collections.remove(old)
    for o in list(scene.collection.objects):
        if o.type == "CAMERA":
            bpy.data.objects.remove(o, do_unlink=True)
    lcol = bpy.data.collections.new(light_col_name)
    scene.collection.children.link(lcol)
    return lcol


def _render_shot(
    scene: bpy.types.Scene,
    filename: str,
    samples: int,
    exposure: float,
) -> dict[str, Any]:
    configure_render(scene, width=1600, height=900, samples=samples, exposure=exposure)
    out_path = os.path.join(OUT_DIR, filename)
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    kb = os.path.getsize(out_path) / 1024.0 if os.path.exists(out_path) else 0.0
    print(f"[preview_starport_town_v2] Rendered {filename} in {dt:.1f}s ({kb:.0f} KB)", flush=True)
    return {"file": filename, "path": out_path, "render_sec": round(dt, 2), "size_kb": round(kb, 1)}


def render_shot_1_aerial_vista(scene: bpy.types.Scene, samples: int) -> dict[str, Any]:
    """Shot 1: Sweeping late-afternoon golden-hour aerial hero vista of the entire ~240m Frontier Starport Town."""
    lcol = _clear_lights_and_cams(scene)
    # Dramatic low golden-hour sun raking from the West/SW casting long architectural shadows across the entire town & mesas!
    set_golden_hour_world(scene, sun_dir=(-0.74, -0.56, 0.22), strength=1.06)
    add_light(lcol, "Sun_GoldenVista", "SUN", (0, 0, 140), energy=6.4, color=(1.00, 0.78, 0.50),
              target=(74.0, 56.0, 118.0), angle_deg=1.30)
    # Subtle warm civic plaza & apron bounce accents (hide_glossy=True so zero orbs!)
    add_light(lcol, "Plaza_WarmAccent", "POINT", (0.0, 2.0, 11.0), energy=65000.0, color=(1.00, 0.68, 0.30), size=6.0, hide_glossy=True)
    add_light(lcol, "Apron_Accent", "POINT", (16.0, 64.0, 16.0), energy=85000.0, color=(1.00, 0.78, 0.48), size=8.0, hide_glossy=True)

    # Elevated NE hero ridge looking SW across the unified twin-ship starport apron (2 Wyverns!) & 36m ATC tower
    # into the Trade Guildhall, Customs Hall, Astrolabe Plaza, skybridge High Street, Gatehouse & golden-hour mesas!
    set_camera(scene, eye=(+98.0, +114.0, 44.0), target=(-10.0, +4.0, +12.5), lens=24.0)
    return _render_shot(scene, "st2_1_frontier_starport_town_vista.jpg", samples=samples, exposure=0.04)


def render_shot_2_high_street_eyelevel(scene: bpy.types.Scene, samples: int) -> dict[str, Any]:
    """Shot 2: Immersive human eye-level (z=1.75m) down High Street under skybridge -> Astrolabe Plaza -> Guildhall."""
    lcol = _clear_lights_and_cams(scene)
    # Warm raking golden-hour sunlight cutting across High Street facades & under skybridge!
    set_golden_hour_world(scene, sun_dir=(-0.74, 0.36, 0.32), strength=1.05)
    add_light(lcol, "Sun_HighStreet", "SUN", (0, 0, 140), energy=6.2, color=(1.00, 0.78, 0.52),
              target=(74.0, -36.0, 108.0), angle_deg=1.3)
    # Practical warm street-level lantern & arcade bounce pools (hide_glossy=True!)
    for ly in (-38.0, -28.0, -22.0, -12.0, +2.0):
        add_light(lcol, f"StreetWarm_{int(ly)}", "POINT", (0.0, ly, 4.4), energy=2600.0,
                  color=(1.00, 0.68, 0.30), size=1.4, hide_glossy=True)
    add_light(lcol, "Astrolabe_Glow", "POINT", (0.0, 2.0, 6.2), energy=9500.0, color=(1.00, 0.62, 0.20), size=2.2, hide_glossy=True)
    add_light(lcol, "Guildhall_Uplight", "AREA", (-14.0, 16.0, 2.8), energy=18000.0, color=(1.00, 0.74, 0.42),
              target=(-16.5, 28.5, 11.0), size=6.0, size_y=3.0, hide_glossy=True)

    set_camera(scene, eye=(+1.6, -37.2, 1.75), target=(-2.6, +16.0, 7.2), lens=22.0)
    return _render_shot(scene, "st2_2_eyelevel_high_street_plaza.jpg", samples=samples, exposure=0.14)


def render_shot_3_starport_apron_scale(scene: bpy.types.Scene, samples: int) -> dict[str, Any]:
    """Shot 3: Dramatic low-angle scale shot on the unified twin-ship apron beside Wyvern V4.5 -> ATC Tower & Guildhall."""
    lcol = _clear_lights_and_cams(scene)
    # Crisp late-afternoon side-rim sunlight sculpting Wyvern fuselage, fueling booms, ATC tower & Guildhall concrete!
    set_golden_hour_world(scene, sun_dir=(-0.62, -0.58, 0.30), strength=1.08)
    add_light(lcol, "Sun_Apron", "SUN", (0, 0, 140), energy=6.4, color=(1.00, 0.80, 0.56),
              target=(62.0, 58.0, 110.0), angle_deg=1.25)
    # Subtle warm apron floodlight pools illuminating landing gear & cargo manifolds (hide_glossy=True!)
    add_light(lcol, "Apron_Ship2Key", "AREA", (44.0, 52.0, 7.5), energy=11000.0, color=(1.00, 0.84, 0.62),
              target=(31.5, 64.0, 2.8), size=5.0, size_y=3.5, hide_glossy=True)
    add_light(lcol, "Apron_MidFill", "POINT", (16.0, 62.0, 8.0), energy=22000.0, color=(1.00, 0.74, 0.42), size=4.0, hide_glossy=True)

    set_camera(scene, eye=(+49.5, +46.2, 2.35), target=(+4.0, +63.5, 7.6), lens=23.0)
    return _render_shot(scene, "st2_3_starport_apron_wyvern_scale.jpg", samples=samples, exposure=0.06)


def render_shot_4_customs_hall_interior(scene: bpy.types.Scene, samples: int) -> dict[str, Any]:
    """Shot 4: Atmospheric navigable Starport Customs & Trade Hall interior framing Wyvern V4.5 & ATC tower outside!"""
    lcol = _clear_lights_and_cams(scene)
    # Sun angled to stream crisp golden diagonal shafts through the 3 overhead clerestory skylights AND illuminate Wyvern outside!
    set_golden_hour_world(scene, sun_dir=(0.48, 0.62, 0.42), strength=1.10)
    add_light(lcol, "Sun_InteriorShafts", "SUN", (0, 0, 140), energy=7.6, color=(1.00, 0.80, 0.54),
              target=(-48.0, -62.0, 98.0), angle_deg=1.15)

    # Interior practical bounce & skylight shaft fill lights — ALL `hide_glossy=True` so ZERO white reflection orbs on glass!
    add_light(lcol, "Int_Skylight_Main", "AREA", (18.0, 32.1, 9.8), energy=7800.0, color=(1.00, 0.82, 0.56),
              target=(15.5, 31.0, 0.0), size=14.0, size_y=2.2, hide_glossy=True)
    add_light(lcol, "Int_Skylight_Front", "AREA", (16.0, 36.6, 9.8), energy=5400.0, color=(1.00, 0.84, 0.60),
              target=(14.5, 35.5, 0.0), size=12.0, size_y=1.8, hide_glossy=True)
    add_light(lcol, "Int_CounterFill", "AREA", (17.5, 31.0, 4.2), energy=3600.0, color=(1.00, 0.74, 0.42),
              target=(17.5, 30.6, 1.0), size=7.0, size_y=2.4, hide_glossy=True)
    add_light(lcol, "Int_MezzFill", "POINT", (14.5, 25.4, 6.8), energy=2800.0, color=(1.00, 0.72, 0.38),
              size=1.8, hide_glossy=True)
    add_light(lcol, "Int_RightLounge", "POINT", (24.5, 34.5, 4.8), energy=2200.0, color=(1.00, 0.76, 0.46),
              size=1.8, hide_glossy=True)
    add_light(lcol, "Int_WindowBounce", "AREA", (15.0, 39.0, 4.5), energy=2400.0, color=(0.76, 0.88, 1.00),
              target=(16.0, 29.0, 1.8), size=10.0, size_y=3.5, hide_glossy=True)

    # Camera positioned cleanly inside the soaring double-height vaulted concourse (clear of mezzanine & far-West stairs!)
    # Looking diagonally WNW across trade/customs counters, overhead PRT-03/LOG-09/NAV-01 boards, vaulted ribs & skylights,
    # matte terracotta canvas benches, bonsai planters, and crystal-clear panoramic windows onto Wyvern V4.5 & 36m ATC Tower!
    set_camera(scene, eye=(+31.2, +30.0, 2.75), target=(+10.5, +41.5, 4.45), lens=20.0)
    return _render_shot(scene, "st2_4_customs_trade_hall_interior.jpg", samples=samples, exposure=0.14)


# ==============================================================================================
# Main Driver
# ==============================================================================================
def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="Frontier Starport Town v2 Kit Exporter & 4-Shot Preview Renderer")
    p.add_argument("--samples", type=int, default=96, help="Cycles samples per render (default: 96)")
    p.add_argument("--skip-export", action="store_true", help="Skip GLB export if already built")
    p.add_argument("--shots", type=str, default="1,2,3,4", help="Comma-separated shot numbers to render")
    return p.parse_args(argv)


def main() -> None:
    t_start = time.time()
    args = parse_args()
    shot_set = {s.strip() for s in args.shots.split(",") if s.strip()}

    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    # 1. Build unified Frontier-Civic PBR material palette (71 distinct datablocks, ZERO dark_metal!)
    mats = st2.build_starport_town_v2_materials("frontier_civic")

    # 2. Build & export all 10 purpose-sculpted Starport Town v2 modules (+ manifest)
    export_dir = None if args.skip_export else OUT_DIR
    town_cache, manifest = st2.build_starport_town_v2_kit_cache(mats, export_dir=export_dir, verbose=True)

    # 3. Build shared micro_kit / micro_kit_frontier / micro_kit_variants dressing props
    prop_cache = st2.build_dressing_micro_cache(mats, verbose=False)

    # 4. Load real sculpted 171k-tri Wyvern V4.5 + 5 deployed landing gear GLBs
    wyverns = WyvernFrontierCache()

    # 5. Assemble the unified ~240m Frontier Trade & Starport Town once for all 4 shots!
    town_col = bpy.data.collections.new("FrontierStarportTownV2")
    scene.collection.children.link(town_col)
    town_stats = assemble_frontier_starport_town(town_col, town_cache, prop_cache, mats, wyverns)
    print(
        f"[preview_starport_town_v2] Town assembled: {town_stats['instances']} instances | "
        f"{town_stats['total_scene_tris']:,d} rendered tris (incl. 2 Wyvern V4.5s: {town_stats['ship_tris']:,d} tris)",
        flush=True,
    )

    # 6. Render requested 1600x900 Cycles OptiX GPU shots
    shot_reports: list[dict[str, Any]] = []
    if "1" in shot_set:
        shot_reports.append(render_shot_1_aerial_vista(scene, args.samples))
    if "2" in shot_set:
        shot_reports.append(render_shot_2_high_street_eyelevel(scene, args.samples))
    if "3" in shot_set:
        shot_reports.append(render_shot_3_starport_apron_scale(scene, args.samples))
    if "4" in shot_set:
        shot_reports.append(render_shot_4_customs_hall_interior(scene, args.samples))

    # Write combined build + render report
    report = {
        "library": manifest["library"],
        "module_count": manifest["module_count"],
        "total_unique_tris": manifest["total_unique_tris"],
        "town_stats": town_stats,
        "shots": shot_reports,
        "total_elapsed_sec": round(time.time() - t_start, 2),
    }
    rpath = os.path.join(OUT_DIR, "starport_town_v2_render_report.json")
    with open(rpath, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)

    print(
        f"[preview_starport_town_v2] ALL DONE in {report['total_elapsed_sec']:.1f}s | "
        f"{manifest['module_count']} GLBs ({manifest['total_unique_tris']:,d} unique tris) | "
        f"{len(shot_reports)} renders -> {OUT_DIR}",
        flush=True,
    )


if __name__ == "__main__":
    main()
