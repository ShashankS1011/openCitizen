"""SpaceGame Core Megacity v5 Showcase Composer & 5-Shot Cycles OptiX Renderer (`preview_megacity_v5.py`).

Composes ONE cohesive, unmistakable high-sci-fi architectural civilization across THREE urban scales:
  - Tier A — Monumental Megastructures (`220-460 m` tall):
      `mc5_obsidian_ziggurat_460m` (deep steel-slate & pearl corporate ziggurat),
      `mc5_aero_wing_spire_380m` (iconic Aspire Grand sweeping white loop-arch tower),
      `mc5_monolith_slab_citadel_310m` (tapered blue-steel airfoil blade + angled slab),
      `mc5_civic_gate_arch_220m` (180m-span triumphal boulevard transit arch).
  - Tier B — Mid-Scale Cohesive Civic & Corporate Terraces (`48-140 m` tall):
      `mc5_arcology_dome_plaza_96m` (ribbed clear bio-dome civic commons),
      `mc5_terraced_wing_block_64m` (faceted bevel-hood glass monoliths),
      `mc5_battered_ministry_hall_48m` (unified rounded-shell civic halls),
      `mc5_midrise_sculpted_tower_140m` (cornice-crowned steel-blue pilaster towers),
      `mc5_cantilever_skyport_deck_180m`, `mc5_harbor_seawall_quay_64m`,
      `mc5_elevated_maglev_viaduct_64m`.
  - Tier C — Human & Ship-Scale Waterfront Starport & Navigable Grand Atrium (`8-26 m` tall):
      Concentrated 20% `micro_kit` + `micro_kit_variants` (`core_luxury` upper promenade &
      Grand Atrium VIP dressing + `industrial_heavy` lower harbor cargo quay) alongside
      real sculpted 171k-tri Wyvern V4.5 starships (`SourceAssets/generated/ship_v4/ship.glb`).

Usage (ALWAYS run on live NVIDIA L4 GPU — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_megacity_v5.py \
      --sync-out SourceAssets/generated/loc_kit/megacity_v5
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

from loc_kit import megacity_v5_kit as mc5  # noqa: E402
from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_variants as mkv  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

OUT_DIR = mc5.MC5_OUT_DIR

# ---------------------------------------------------------------------------
# Local Coordinate Stamping Rig (Clean World Placement for Micro-Kit & Variants)
# ---------------------------------------------------------------------------
class LocalRig:
    def __init__(
        self,
        cache: dict[str, bpy.types.Mesh],
        col: bpy.types.Collection,
        origin: tuple[float, float, float],
        yaw_deg: float = 0.0,
        mat_overrides: dict[str, bpy.types.Material] | None = None,
    ):
        self.cache = cache
        self.col = col
        self.origin = Vector(origin)
        self.yaw_deg = yaw_deg
        rad = math.radians(yaw_deg)
        self.c = math.cos(rad)
        self.s = math.sin(rad)
        self.mat_overrides = mat_overrides
        self.count = 0

    def to_world(self, lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return (
            self.origin.x + lx * self.c - ly * self.s,
            self.origin.y + lx * self.s + ly * self.c,
            self.origin.z + lz,
        )

    def stamp(
        self,
        part_id: str,
        loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
        mat_overrides: dict[str, bpy.types.Material] | None = None,
        name: str | None = None,
    ) -> bpy.types.Object:
        wloc = self.to_world(*loc)
        wrot = (rot_deg[0], rot_deg[1], rot_deg[2] + self.yaw_deg)
        ov = self.mat_overrides if mat_overrides is None else {**(self.mat_overrides or {}), **mat_overrides}
        obj = mk.stamp(
            self.cache, part_id, loc=wloc, rot_deg=wrot, scale=scale,
            collection=self.col, mat_overrides=ov, name=name,
        )
        self.count += 1
        return obj


# ---------------------------------------------------------------------------
# Real Sculpted Wyvern V4.5 Importer (171k tris, ZERO Placeholder Ships, ZERO diamond-plate!)
# ---------------------------------------------------------------------------
class WyvernLoader:
    def __init__(self) -> None:
        self.parts: list[tuple[bpy.types.Mesh, Matrix]] = []
        self.min_z: float = 0.0
        self.total_tris: int = 0
        self._loaded = False

    def load(self) -> bool:
        if self._loaded:
            return len(self.parts) > 0
        self._loaded = True
        candidates = [
            os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4", "ship.glb"),
            os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4", "wyvern_v4.glb"),
        ]
        glb_path = next((p for p in candidates if os.path.exists(p)), None)
        if glb_path is None:
            print("[preview_megacity_v5] WARNING: ship_v4/ship.glb not found!", flush=True)
            return False

        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=glb_path)
        new_objs = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()

        min_z = 1e9
        for o in new_objs:
            if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0:
                wm = o.matrix_world.copy()
                o.data.use_fake_user = True
                for mi, m in enumerate(o.data.materials):
                    mname = (m.name.lower() if m is not None else "")
                    if "glass" in mname:
                        nm = pbr.get_glass_material("MC5_WyvernGlass", tint=(0.14, 0.24, 0.34), roughness=0.05, ior=1.52)
                    elif "engine" in mname or "glow" in mname:
                        nm = pbr.get_emissive_material("MC5_WyvernEngine", (0.14, 0.90, 1.00), strength=12.0)
                    elif "light_red" in mname:
                        nm = pbr.get_emissive_material("MC5_WyvernRed", (1.00, 0.14, 0.08), strength=9.0)
                    elif "light_green" in mname:
                        nm = pbr.get_emissive_material("MC5_WyvernGreen", (0.14, 0.96, 0.45), strength=8.0)
                    elif "light" in mname or "screen" in mname or "display" in mname:
                        nm = pbr.get_emissive_material("MC5_WyvernLight", (0.90, 0.96, 1.00), strength=6.0)
                    elif "hazard" in mname:
                        nm = pbr.get_layered_material("MC5_WyvernHazard", "painted_steel", tint=(0.94, 0.62, 0.10), climate="none", wealth=0.88, wear=0.18, metallic_override=0.18)
                    elif "accent" in mname:
                        nm = pbr.get_layered_material("MC5_WyvernAccent", "painted_steel", tint=(0.16, 0.38, 0.62), climate="none", wealth=0.90, wear=0.14, metallic_override=0.42)
                    elif "hull_primary" in mname or "hull_trim" in mname:
                        nm = pbr.get_layered_material("MC5_WyvernHullPri", "brushed_titanium", tint=(0.86, 0.90, 0.95), climate="none", wealth=0.92, wear=0.14, rough_bias=-0.08, metallic_override=0.58)
                    elif "hull_secondary" in mname or "metal_bare" in mname:
                        nm = pbr.get_layered_material("MC5_WyvernHullSec", "brushed_titanium", tint=(0.44, 0.52, 0.62), climate="none", wealth=0.88, wear=0.20, metallic_override=0.82)
                    else:
                        # Smooth brushed titanium dark gunmetal (ZERO diamond-plate dark_metal!)
                        nm = pbr.get_layered_material("MC5_WyvernDarkArmor", "brushed_titanium", tint=(0.15, 0.18, 0.24), climate="none", wealth=0.84, wear=0.24, metallic_override=0.84)
                    nm.use_fake_user = True
                    o.data.materials[mi] = nm
                for corner in o.bound_box:
                    wc = wm @ Vector(corner)
                    if wc.z < min_z:
                        min_z = wc.z
                o.data.calc_loop_triangles()
                self.total_tris += len(o.data.loop_triangles)
                self.parts.append((o.data, wm))
        for o in new_objs:
            bpy.data.objects.remove(o, do_unlink=True)
        self.min_z = min_z if min_z < 1e8 else 0.0
        print(f"[preview_megacity_v5] Loaded Wyvern V4.5 ({len(self.parts)} parts, {self.total_tris:,d} tris, min_z={self.min_z:.2f}m)", flush=True)
        return len(self.parts) > 0

    def place(
        self,
        col: bpy.types.Collection,
        loc: tuple[float, float, float],
        yaw_deg: float = 0.0,
        pitch_deg: float = 0.0,
        roll_deg: float = 0.0,
        scale: float = 1.0,
        grounded: bool = True,
        label: str = "Wyvern",
    ) -> list[bpy.types.Object]:
        if not self.load():
            return []
        z_lift = (-self.min_z * scale) if grounded else 0.0
        base_m = (
            Matrix.Translation(Vector((loc[0], loc[1], loc[2] + z_lift)))
            @ Euler((math.radians(pitch_deg), math.radians(roll_deg), math.radians(yaw_deg)), "XYZ").to_matrix().to_4x4()
            @ Matrix.Scale(scale, 4)
        )
        placed = []
        for idx, (mesh, local_m) in enumerate(self.parts):
            o = bpy.data.objects.new(f"{label}_{idx}", mesh)
            o.matrix_world = base_m @ local_m
            col.objects.link(o)
            placed.append(o)
        return placed


# ---------------------------------------------------------------------------
# Environment Builders: Harbor Ocean, Civic Ground Plateau, Alpine Backdrop & Mist
# ---------------------------------------------------------------------------
def build_harbor_and_terrain(col: bpy.types.Collection, theme: str = "coastal_golden") -> dict[str, bpy.types.Object]:
    """Builds dark reflective harbor water (Z=-18m), civic urban plateau (Z=-0.3m), and 2km alpine peaks."""
    alpine = (theme == "alpine_babbage")
    twilight = (theme == "twilight_harbor")
    objs: dict[str, bpy.types.Object] = {}

    # 1. Wide Reflective Harbor Ocean Surface at Z = -18.0 m (with natural wind ripples!)
    water_mat = bpy.data.materials.new(f"MC5_Ocean_{theme}")
    water_mat.use_nodes = True
    nt = water_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (
        (0.015, 0.036, 0.068, 1.0) if not twilight else (0.008, 0.018, 0.036, 1.0)
    )
    bsdf.inputs["Roughness"].default_value = 0.055 if twilight else 0.075
    bsdf.inputs["IOR"].default_value = 1.333
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.68

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 160.0
    n1.inputs["Detail"].default_value = 6.0
    n1.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 460.0
    n2.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])

    mix_n = nt.nodes.new("ShaderNodeMix")
    mix_n.data_type = "FLOAT"
    mix_n.inputs[0].default_value = 0.35
    nt.links.new(n1.outputs["Fac"], mix_n.inputs[2])
    nt.links.new(n2.outputs["Fac"], mix_n.inputs[3])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14 if twilight else 0.18
    bump.inputs["Distance"].default_value = 0.16
    nt.links.new(mix_n.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bm_w = bmesh.new()
    bmesh.ops.create_grid(bm_w, x_segments=10, y_segments=10, size=2400.0)
    wmesh = bpy.data.meshes.new(f"MC5_HarborOcean_{theme}")
    bm_w.to_mesh(wmesh)
    bm_w.free()
    wmesh.materials.append(water_mat)
    wobj = bpy.data.objects.new(f"MC5_HarborOcean_{theme}", wmesh)
    wobj.location = Vector((0.0, -240.0, -18.0))
    col.objects.link(wobj)
    objs["ocean"] = wobj

    # 2. Clean Solid Urban Civic Plateau Deck trimmed cleanly to the seawall footprint (X in [-365..+365], Y in [-44..+560])
    # so harbor water wraps organically around the city peninsula instead of flat empty outer concrete slabs!
    plaza_mat = pbr.get_layered_material(
        f"MC5_CivicGround_{theme}", "concrete_brutalist",
        tint=(0.68, 0.72, 0.78) if alpine else ((0.44, 0.48, 0.54) if not twilight else (0.18, 0.22, 0.29)),
        climate="arctic" if alpine else ("temperate" if twilight else "none"),
        climate_amount=0.45 if alpine else (0.22 if twilight else 0.05),
        wealth=0.90, wear=0.18, uv_scale=0.05, triplanar=True,
        rough_bias=-0.04 if not twilight else -0.26, metallic_override=0.04, bump_strength=0.48,
    )
    bm_p = bmesh.new()
    bmesh.ops.create_cube(bm_p, size=1.0)
    pmesh = bpy.data.meshes.new(f"MC5_CivicPlateau_{theme}")
    bm_p.to_mesh(pmesh)
    bm_p.free()
    pmesh.materials.append(plaza_mat)
    pobj = bpy.data.objects.new(f"MC5_CivicPlateau_{theme}", pmesh)
    pobj.location = Vector((0.0, 278.0, -12.15))
    pobj.scale = Vector((750.0, 645.0, 24.0))
    col.objects.link(pobj)
    objs["plateau"] = pobj

    # Grand Central Civic Boulevard Pavement Spine (dark polished stone running from Skyport through Gate Arch!)
    blvd_mat = pbr.get_layered_material(
        f"MC5_Boulevard_{theme}", "concrete_brutalist",
        tint=(0.24, 0.28, 0.34) if not twilight else (0.12, 0.15, 0.22),
        climate="arctic" if alpine else "none",
        climate_amount=0.18 if alpine else 0.0,
        wealth=0.94, wear=0.12, uv_scale=0.08, triplanar=True,
        rough_bias=-0.20 if not twilight else -0.34, metallic_override=0.12, bump_strength=0.28,
    )
    bm_b = bmesh.new()
    bmesh.ops.create_cube(bm_b, size=1.0)
    bmesh_m = bpy.data.meshes.new(f"MC5_CentralBoulevard_{theme}")
    bm_b.to_mesh(bmesh_m)
    bm_b.free()
    bmesh_m.materials.append(blvd_mat)
    bobj = bpy.data.objects.new(f"MC5_CentralBoulevard_{theme}", bmesh_m)
    bobj.location = Vector((0.0, 175.0, -0.05))
    bobj.scale = Vector((66.0, 440.0, 0.25))
    col.objects.link(bobj)
    objs["boulevard"] = bobj

    # 3. Broad Realistic Distant Snow-Covered Alpine Range (gentle sweeping glacial ridges — ZERO spiky cones!)
    mtn_mat = pbr.get_layered_material(
        f"MC5_Mountains_{theme}", "cliff_rock",
        tint=(0.56, 0.64, 0.74) if alpine else ((0.26, 0.32, 0.42) if not twilight else (0.08, 0.12, 0.19)),
        climate="arctic", climate_amount=0.92 if alpine else (0.68 if not twilight else 0.42),
        wealth=0.65, wear=0.45, uv_scale=0.008, triplanar=True,
        rough_bias=0.14, bump_strength=1.20,
    )
    bm_m = bmesh.new()
    nx, ny = 140, 88
    xs = np.linspace(-2600.0, 2600.0, nx + 1)
    ys = np.linspace(540.0, 2850.0, ny + 1)
    grid = []
    for x in xs:
        row = []
        for y in ys:
            dy = max(0.0, y - 680.0)
            ramp = min(1.0, dy / 520.0)
            ramp = ramp * ramp * (3.0 - 2.0 * ramp)
            # Low-frequency sweeping alpine massif + gentle ridged sub-peaks (realistic ~22-30 deg mountain slopes!)
            m1 = 0.5 + 0.5 * math.sin(x * 0.0017 + 0.6) * math.cos(y * 0.0014 - 0.4)
            m2 = abs(math.sin(x * 0.0038 - y * 0.0029 + 1.1))
            m3 = abs(math.cos(x * 0.0082 + y * 0.0074)) * 0.32
            m4 = abs(math.sin(x * 0.0175 - y * 0.0145)) * 0.12
            ridge = 0.38 * m1 + 0.42 * (1.0 - abs(2.0 * m2 - 1.0)) + m3 + m4
            # Keep a graceful valley dip right behind the central 460m skyline so the towers own the sky cleanly!
            center_dip = 0.58 + 0.42 * min(1.0, abs(x) / 950.0)
            h = (360.0 * (dy / 1650.0) ** 0.85) * ridge * center_dip
            z = -24.0 + ramp * (26.0 + h)
            row.append(bm_m.verts.new(Vector((float(x), float(y), float(z)))))
        grid.append(row)
    for ix in range(nx):
        for iy in range(ny):
            try:
                bm_m.faces.new([grid[ix][iy], grid[ix + 1][iy], grid[ix + 1][iy + 1], grid[ix][iy + 1]])
            except ValueError:
                pass
    bmesh.ops.recalc_face_normals(bm_m, faces=bm_m.faces)
    mmesh = bpy.data.meshes.new(f"MC5_AlpineBackdrop_{theme}")
    bm_m.to_mesh(mmesh)
    bm_m.free()
    mmesh.polygons.foreach_set("use_smooth", [True] * len(mmesh.polygons))
    mmesh.materials.append(mtn_mat)
    mobj = bpy.data.objects.new(f"MC5_AlpineBackdrop_{theme}", mmesh)
    col.objects.link(mobj)
    objs["mountains"] = mobj

    # Subtle translucent horizon mist sheet floating low across distant city foothills for atmospheric scale depth!
    mist_mat = bpy.data.materials.new(f"MC5_HorizonMist_{theme}")
    mist_mat.use_nodes = True
    mnt = mist_mat.node_tree
    mnt.nodes.clear()
    mout = mnt.nodes.new("ShaderNodeOutputMaterial")
    tr = mnt.nodes.new("ShaderNodeBsdfTransparent")
    diff = mnt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (
        (0.76, 0.86, 0.96, 1.0) if alpine else ((0.88, 0.78, 0.68, 1.0) if not twilight else (0.18, 0.30, 0.48, 1.0))
    )
    tc2 = mnt.nodes.new("ShaderNodeTexCoord")
    ns = mnt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 3.2
    ns.inputs["Detail"].default_value = 5.0
    mnt.links.new(tc2.outputs["Generated"], ns.inputs["Vector"])
    mr = mnt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.35
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 0.22 if not twilight else 0.16
    mnt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
    mix_s = mnt.nodes.new("ShaderNodeMixShader")
    mnt.links.new(mr.outputs["Result"], mix_s.inputs["Fac"])
    mnt.links.new(tr.outputs["BSDF"], mix_s.inputs[1])
    mnt.links.new(diff.outputs["BSDF"], mix_s.inputs[2])
    mnt.links.new(mix_s.outputs["Shader"], mout.inputs["Surface"])

    bm_ms = bmesh.new()
    bmesh.ops.create_grid(bm_ms, x_segments=4, y_segments=4, size=1.0)
    msmesh = bpy.data.meshes.new(f"MC5_MistDeck_{theme}")
    bm_ms.to_mesh(msmesh)
    bm_ms.free()
    msmesh.materials.append(mist_mat)
    msobj = bpy.data.objects.new(f"MC5_MistDeck_{theme}", msmesh)
    msobj.location = Vector((0.0, 560.0, 42.0))
    msobj.scale = Vector((2200.0, 760.0, 1.0))
    col.objects.link(msobj)
    objs["mist"] = msobj

    return objs


# ---------------------------------------------------------------------------
# Tier C Concentrated 20% Human/Ship-Scale `micro_kit` + `micro_kit_variants` Dressing
# ---------------------------------------------------------------------------
def build_tier_c_waterfront_and_atrium_dressing(
    col: bpy.types.Collection,
    var_cache: dict[str, bpy.types.Mesh],
    mk_cache: dict[str, bpy.types.Mesh],
    var_mats: dict[str, dict[str, bpy.types.Material]],
    atrium_origin: tuple[float, float, float],
    atrium_yaw_deg: float,
) -> dict[str, int]:
    """Concentrates razor-sharp `core_luxury` & `industrial_heavy` `micro_kit_variants` + `micro_kit`
    ONLY where human/ship scale meets the monumental architecture:
      1. West Starport Promenade Arcade (`core_luxury` pearl-white/gold pavilions + overhead skywalk)
      2. Lower Harbor Cargo & Fuel Quay (`industrial_heavy` pipe-manifold bay + fuel truss beside West Wyvern)
      3. New Babbage Bio-Dome Ground Plaza Pavilions (`core_luxury` civic entrance colonnade)
      4. Inside the 26m-tall Grand Civic Atrium (`core_luxury` Executive Desks, VIP Balconies & Portals!)
    """
    lux_mats = var_mats["core_luxury"]
    ind_mats = var_mats["industrial_heavy"]
    stats = {"variant_instances": 0, "micro_instances": 0}

    # --- 1. WEST STARPORT PROMENADE (`core_luxury` Upper Arcade + `industrial_heavy` Cargo Quay!) ---
    # Positioned directly alongside West Skyport Finger (-62, -106) for jaw-dropping `mc5_2` scale shot!
    rig_lux = LocalRig(var_cache, col, (-84.0, -76.0, 0.0), yaw_deg=0.0, mat_overrides=lux_mats)
    rig_ind = LocalRig(var_cache, col, (-84.0, -76.0, 0.0), yaw_deg=0.0, mat_overrides=ind_mats)
    rig_mk = LocalRig(mk_cache, col, (-84.0, -76.0, 0.0), yaw_deg=0.0, mat_overrides=lux_mats)

    # Raised dark-marble promenade curb plinth along West Dock Edge (local X in [-12..+8], Y in [-38..+18])
    bm_pl = bmesh.new()
    bmesh.ops.create_cube(bm_pl, size=1.0)
    pl_mesh = bpy.data.meshes.new("MC5_WestPromPlinth")
    bm_pl.to_mesh(pl_mesh)
    bm_pl.free()
    pl_mesh.materials.append(lux_mats["mkv_dark_marble"])
    pl_obj = bpy.data.objects.new("MC5_WestPromPlinth", pl_mesh)
    pl_obj.location = Vector((-85.5, -80.0, 0.14))
    pl_obj.scale = Vector((14.0, 68.0, 0.28))
    col.objects.link(pl_obj)

    # 1a. Upper Luxury Starport Terminal Arcade (2-storey `core_luxury` pearl/gold façade facing +X onto parked Wyvern!)
    for bi, ly in enumerate((-26.0, -22.0, -18.0, -14.0, -10.0, -6.0, -2.0, 2.0, 6.0, 10.0)):
        # Ground storey: alternating Panoramic Atrium Windows, Civic Glass Portals, and Luxury Ceramic Walls
        if bi in (2, 7):
            rig_lux.stamp("mk_int_bulkhead_frame__core_luxury", (-4.2, ly, 0.28), rot_deg=(0, 0, 90.0))
        elif bi % 2 == 0:
            rig_lux.stamp("mk_ballistic_window_4m__core_luxury", (-4.2, ly, 0.78), rot_deg=(0, 0, 90.0))
            rig_lux.stamp("mk_armor_panel_4m__core_luxury", (-4.6, ly, 0.28), rot_deg=(0, 0, 90.0), scale=(1.0, 0.4, 0.22))
        else:
            rig_lux.stamp("mk_armor_panel_4m__core_luxury", (-4.2, ly, 0.28), rot_deg=(0, 0, 90.0))
        # Second storey: Glass VIP Balconies + Swept Ceramic Walls!
        rig_lux.stamp("mk_armor_panel_4m__core_luxury", (-4.2, ly, 3.88), rot_deg=(0, 0, 90.0))
        if bi in (1, 4, 7):
            rig_lux.stamp("mk_maint_balcony_4m__core_luxury", (-3.8, ly, 3.88), rot_deg=(0, 0, 90.0))
    # Opaque sleek pearl-ceramic roof & backing mass for the Luxury Terminal Arcade
    bm_arc = bmesh.new()
    bmesh.ops.create_cube(bm_arc, size=1.0)
    arc_mesh = bpy.data.meshes.new("MC5_LuxArcadeCore")
    bm_arc.to_mesh(arc_mesh)
    bm_arc.free()
    arc_mesh.materials.append(lux_mats["mkv_white_ceramic"])
    arc_obj = bpy.data.objects.new("MC5_LuxArcadeCore", arc_mesh)
    arc_obj.location = Vector((-92.5, -84.0, 3.95))
    arc_obj.scale = Vector((8.6, 42.0, 7.6))
    col.objects.link(arc_obj)

    # Rooftop `core_luxury` Shrouded Radomes & Civic Aero Uplights crowning the Promenade Arcade!
    for ly in (-22.0, -8.0, 6.0):
        rig_lux.stamp("mk_comms_dish_assembly__core_luxury", (-6.2, ly, 7.75), rot_deg=(0, 0, 40.0))
        rig_lux.stamp("mk_floodlight_bank__core_luxury", (-3.9, ly + 2.0, 7.75), rot_deg=(0, 0, 72.0))

    # Overhead Shrouded Aero Truss (`core_luxury`) Boarding Skywalk arching across the Promenade at Y=-92m!
    for tx in (-2.0, 2.0, 6.0):
        rig_lux.stamp("mk_warren_truss_4m__core_luxury", (tx, -16.0, 5.8), rot_deg=(0, 0, 0.0))
    rig_mk.stamp("mk_holo_sign_housing", (2.0, -16.7, 5.05), rot_deg=(0, 0, 0.0), scale=1.22)
    rig_mk.stamp("mk_ibeam_column_4m", (7.8, -16.0, 0.28), scale=(1.0, 1.0, 1.42))

    # 1b. Lower Harbor Cargo & Fuel Service Bay (`industrial_heavy` — right on the dock edge beside the parked Wyvern!)
    # Gives rich lived-in industrial-vs-luxury contrast right in the foreground of `mc5_2`!
    for ly in (-34.0, -30.0):
        rig_ind.stamp("mk_armor_panel_4m__industrial_heavy", (-4.2, ly, 0.28), rot_deg=(0, 0, 90.0))
    rig_ind.stamp("mk_maint_balcony_4m__industrial_heavy", (-3.7, -32.0, 3.88), rot_deg=(0, 0, 90.0))
    # Overhead Industrial Pipe-Carrier Truss fuel boom jutting out toward the Wyvern landing finger!
    for tx in (-1.5, 2.5, 6.5):
        rig_ind.stamp("mk_warren_truss_4m__industrial_heavy", (tx, -30.0, 5.2), rot_deg=(0, 0, 0.0))
    rig_mk.stamp("mk_ibeam_column_4m", (8.2, -30.0, 0.28), scale=(1.0, 1.0, 1.32), mat_overrides=ind_mats)
    rig_ind.stamp("mk_floodlight_bank__industrial_heavy", (8.2, -30.4, 5.95), rot_deg=(0, 0, -45.0))
    rig_ind.stamp("mk_int_tactical_console__industrial_heavy", (6.2, -33.5, 0.28), rot_deg=(0, 0, 140.0))

    # Crisp Promenade Safety Rails, Strobe Bollards, Grate Trenches & Taxiway Strips framing the parked Wyvern!
    for ly in range(-36, 16, 4):
        rig_mk.stamp("mk_safety_rail_4m", (5.4, float(ly), 0.28), rot_deg=(0, 0, 90.0))
        rig_mk.stamp("mk_int_grate_trench_4m", (1.2, float(ly), 0.285), rot_deg=(0, 0, 90.0))
        if ly % 8 == 0:
            rig_mk.stamp("mk_deck_strobe_bollard", (6.2, float(ly), 0.14), rot_deg=(0, 0, 0.0))
    for tx, ty, rot in ((14.0, -32.0, 0.0), (14.0, -24.0, 0.0), (18.0, -18.0, 45.0)):
        rig_mk.stamp("mk_taxiway_guide_strip", (tx, ty, 0.05), rot_deg=(0, 0, rot))

    # --- 2. NEW BABBAGE BIO-DOME GROUND PLAZA PAVILIONS (`core_luxury` for `mc5_3`!) ---
    rig_dome = LocalRig(var_cache, col, (150.0, 32.0, 0.0), yaw_deg=0.0, mat_overrides=lux_mats)
    for sx in (-16.0, -12.0, 12.0, 16.0):
        rig_dome.stamp("mk_armor_panel_4m__core_luxury", (sx, 0.0, 0.0), rot_deg=(0, 0, 0.0), scale=1.35)
        rig_dome.stamp("mk_ballistic_window_4m__core_luxury", (sx, 0.0, 4.8), rot_deg=(0, 0, 0.0), scale=1.35)
    for sx in (-14.0, 14.0):
        rig_dome.stamp("mk_comms_dish_assembly__core_luxury", (sx, 1.5, 8.6), rot_deg=(0, 0, 20.0), scale=1.25)
        rig_dome.stamp("mk_floodlight_bank__core_luxury", (sx, -1.2, 8.6), rot_deg=(0, 0, 0.0), scale=1.25)

    # --- 3. INSIDE THE 26m-TALL NAVIGABLE GRAND CIVIC ATRIUM (`mc5_4_grand_atrium_interior.jpg`!) ---
    rig_atr_v = LocalRig(var_cache, col, atrium_origin, yaw_deg=atrium_yaw_deg, mat_overrides=lux_mats)
    rig_atr_m = LocalRig(mk_cache, col, atrium_origin, yaw_deg=atrium_yaw_deg, mat_overrides=lux_mats)

    # Twin Executive Concierge & Flight-Ops Desks (`mk_int_tactical_console__core_luxury`) flanking the aisle!
    for sx, yaw in ((-4.6, 152.0), (4.6, -152.0)):
        rig_atr_v.stamp("mk_int_tactical_console__core_luxury", (sx, -2.5, 0.05), rot_deg=(0, 0, yaw), scale=1.25)
        rig_atr_m.stamp("mk_int_ergo_chair", (sx * 0.92, -1.1, 0.05), rot_deg=(0, 0, yaw + 180.0), scale=1.18)
    # Central Glowing Holographic Waypoint Sculpture anchoring the grand ceremonial aisle!
    rig_atr_m.stamp("mk_int_holo_pedestal", (0.0, 1.5, 0.05), rot_deg=(0, 0, 0.0), scale=1.35)
    # Recessed grated sub-floor lighting strips flanking the ceremonial aisle
    for tx in (-6.6, 6.6):
        for ty in (-8.0, -4.0, 0.0, 4.0, 8.0):
            rig_atr_m.stamp("mk_int_grate_trench_4m", (tx, ty, 0.04), rot_deg=(0, 0, 90.0))

    # Left & Right Mezzanine Galleries dressed with `core_luxury` Civic Glass Portals, VIP Balconies & Ceramic Walls!
    for sx, rot_in in ((-1.0, 90.0), (1.0, -90.0)):
        wx = sx * 22.8
        # Lower arcade Civic Glass Portals & Luxury Ceramic Walls along side bays
        for by in (-7.0, 0.0, 7.0):
            rig_atr_v.stamp("mk_int_bulkhead_frame__core_luxury", (wx, by, 0.05), rot_deg=(0, 0, rot_in), scale=1.35)
        # Upper Mezzanine (Z = 7.55m): Luxury Ceramic Walls + Cantilevered Glass VIP Balconies overlooking the atrium!
        for by in (-8.0, -3.2, 1.6, 6.4):
            rig_atr_v.stamp("mk_armor_panel_4m__core_luxury", (wx, by, 7.55), rot_deg=(0, 0, rot_in), scale=1.20)
        for by in (-4.5, 4.5):
            rig_atr_v.stamp("mk_maint_balcony_4m__core_luxury", (sx * 16.5, by, 7.55), rot_deg=(0, 0, rot_in), scale=1.15)
        # Sleek Civic Aero Uplights bathing the colossal 26m ribs in warm architectural uplight!
        for by in (-6.0, 2.0, 9.0):
            rig_atr_v.stamp("mk_floodlight_bank__core_luxury", (sx * 17.6, by, 7.55), rot_deg=(0, 0, rot_in), scale=1.05)
        # Executive Lounge Desks & Chairs up on the VIP Mezzanines!
        rig_atr_v.stamp("mk_int_tactical_console__core_luxury", (sx * 19.6, -1.0, 7.55), rot_deg=(0, 0, rot_in), scale=1.12)
        rig_atr_m.stamp("mk_int_ergo_chair", (sx * 20.6, -1.0, 7.55), rot_deg=(0, 0, rot_in + 180.0), scale=1.10)

    stats["variant_instances"] = rig_lux.count + rig_ind.count + rig_dome.count + rig_atr_v.count
    stats["micro_instances"] = rig_mk.count + rig_atr_m.count
    return stats


# ---------------------------------------------------------------------------
# Master Unified City Composer (All 3 Urban Tiers in ONE Cohesive Civilization!)
# ---------------------------------------------------------------------------
def compose_megacity_v5(
    scene: bpy.types.Scene,
    mc5_cache: dict[str, bpy.types.Mesh],
    var_cache: dict[str, bpy.types.Mesh],
    mk_cache: dict[str, bpy.types.Mesh],
    var_mats: dict[str, dict[str, bpy.types.Material]],
    wyvern: WyvernLoader,
    mc5_mats: dict[str, bpy.types.Material],
    theme: str = "coastal_golden",
) -> dict[str, Any]:
    """Composes the entire 1.2 km Core Megacity v5 with ZERO clashing styles & ZERO grid boxes."""
    col = bpy.data.collections.new(f"MegacityV5_{theme}")
    scene.collection.children.link(col)

    build_harbor_and_terrain(col, theme=theme)

    mc5_objs: list[bpy.types.Object] = []

    def place_mc5(mod_id: str, loc, rot_deg=(0, 0, 0), scale=1.0, name=None):
        o = mc5.stamp_mc5(mc5_cache, mod_id, loc=loc, rot_deg=rot_deg, scale=scale,
                          collection=col, mat_overrides=mc5_mats, name=name)
        mc5_objs.append(o)
        return o

    # =====================================================================
    # 1. WATERFRONT INFRASTRUCTURE: Seawall Quay + 180m Skyport + Maglev Viaduct
    # =====================================================================
    # Continuous Battered Harbor Seawall Quay flanking the Hero Skyport Deck!
    for sx in (-320.0, -256.0, -192.0, -128.0, 128.0, 192.0, 256.0, 320.0):
        place_mc5("mc5_harbor_seawall_quay_64m", (sx, -52.0, 0.0), name=f"Seawall_{int(sx)}")

    # Hero 180m Cantilevered Skyport Deck with 3 Octagonal Landing Fingers jutting over the harbor!
    place_mc5("mc5_cantilever_skyport_deck_180m", (0.0, -76.0, 0.0), name="HeroSkyportDeck")
    # Secondary Eastern Corporate Skyport Finger Pier
    place_mc5("mc5_cantilever_skyport_deck_180m", (270.0, -68.0, 0.0), scale=(0.75, 0.75, 0.90), name="EastSkyportDeck")

    # Sweeping 700m Elevated Maglev Viaduct Spine (Z = 20m clear above boulevard & harbor edge!)
    for vx in (-320.0, -256.0, -192.0, -128.0, -64.0, 0.0, 64.0, 128.0, 192.0, 256.0, 320.0):
        place_mc5("mc5_elevated_maglev_viaduct_64m", (vx, -12.0, 0.0), name=f"MaglevViaduct_{int(vx)}")

    # =====================================================================
    # 2. TIER A — MONUMENTAL MEGASTRUCTURES (220m - 460m, ONE UNIFIED CIVILIZATION!)
    # =====================================================================
    # Triumphal 180m-Span x 220m-Tall Civic Gate Arch straddling the Grand Central Boulevard!
    place_mc5("mc5_civic_gate_arch_220m", (0.0, 96.0, 0.0), name="HeroCivicGateArch")

    # Iconic 380m Sweeping White Loop-Arch Mega-Tower (Aspire Grand / New Babbage Hero!)
    place_mc5("mc5_aero_wing_spire_380m", (148.0, 255.0, 0.0), rot_deg=(0, 0, -14.0), name="HeroWhiteLoopArchSpire")

    # 310m Sleek Tapered Blue-Steel Airfoil Blade + Angled Twin-Slab Citadel!
    place_mc5("mc5_monolith_slab_citadel_310m", (-128.0, 232.0, 0.0), rot_deg=(0, 0, 16.0), name="HeroAirfoilBladeCitadel")

    # Colossal 460m Battered Deep-Slate & Pearl Corporate Ziggurat Arcology (Skyline Crown Jewel!)
    place_mc5("mc5_obsidian_ziggurat_460m", (-14.0, 368.0, 0.0), rot_deg=(0, 0, 4.0), name="HeroMegaZiggurat460m")

    # Distant Flanking Megastructures creating a sweeping 1.2 km panoramic horizon!
    place_mc5("mc5_aero_wing_spire_380m", (-320.0, 345.0, 0.0), rot_deg=(0, 0, 22.0), scale=(0.82, 0.82, 0.84), name="WestLoopArchSpire")
    place_mc5("mc5_monolith_slab_citadel_310m", (345.0, 315.0, 0.0), rot_deg=(0, 0, -20.0), scale=(0.88, 0.88, 0.90), name="EastAirfoilCitadel")
    place_mc5("mc5_midrise_sculpted_tower_140m", (205.0, 420.0, 0.0), rot_deg=(0, 0, -8.0), scale=(1.25, 1.25, 1.48), name="BackCorporateSpireE")
    place_mc5("mc5_midrise_sculpted_tower_140m", (-215.0, 425.0, 0.0), rot_deg=(0, 0, 12.0), scale=(1.22, 1.22, 1.42), name="BackCorporateSpireW")

    # =====================================================================
    # 3. TIER B — COHESIVE MID-SCALE CIVIC, BIO-DOME & SCULPTED TOWERS (48m - 165m!)
    # =====================================================================
    # New Babbage Civic Commons Bio-Dome Plazas (96m ribbed clear glass!)
    place_mc5("mc5_arcology_dome_plaza_96m", (150.0, 88.0, 0.0), name="HeroCivicBioDome")
    place_mc5("mc5_arcology_dome_plaza_96m", (-205.0, 118.0, 0.0), scale=0.82, name="WestBioDome")

    # Faceted Bevel-Hood Corporate Terrace Wings (Foreground-Right New Babbage Hero Aesthetic!)
    for idx, (tx, ty, yaw, sc) in enumerate((
        ( 242.0,  38.0, -24.0, (1.05, 1.05, 1.12)),
        (-152.0,  42.0,  18.0, (1.00, 1.00, 1.00)),
        (  94.0,  16.0,  -8.0, (0.86, 0.86, 0.92)),
        ( 268.0, 148.0, -16.0, (1.10, 1.10, 1.24)),
        (-262.0,  44.0,  14.0, (1.02, 1.02, 1.06)),
        ( -92.0, 165.0,   6.0, (0.95, 0.95, 1.08)),
    )):
        place_mc5("mc5_terraced_wing_block_64m", (tx, ty, 0.0), rot_deg=(0, 0, yaw), scale=sc, name=f"TerracedWing_{idx}")

    # Monumental Rounded-Shell Civic Ministry & Plaza Halls (48m — ZERO stacked rooms!)
    for idx, (mx, my, yaw, sc) in enumerate((
        (-105.0, 112.0,  10.0, (1.00, 1.00, 1.00)),
        ( 148.0, 182.0,  -6.0, (0.95, 0.95, 1.05)),
        (-288.0, 162.0,  18.0, (1.05, 1.05, 1.08)),
        ( 335.0,  86.0, -14.0, (0.98, 0.98, 0.96)),
    )):
        place_mc5("mc5_battered_ministry_hall_48m", (mx, my, 0.0), rot_deg=(0, 0, yaw), scale=sc, name=f"MinistryHall_{idx}")

    # Cornice-Crowned Steel-Blue Pilaster Towers (115m - 170m cohesive mid-tier skyline stepping!)
    for idx, (cx, cy, yaw, sc) in enumerate((
        (-172.0, 182.0,  12.0, (1.04, 1.04, 1.08)),
        ( 236.0, 195.0, -12.0, (1.06, 1.06, 1.14)),
        (  88.0, 178.0,  -5.0, (0.96, 0.96, 0.92)),
        (-268.0, 228.0,  16.0, (1.12, 1.12, 1.18)),
        ( 322.0, 165.0, -18.0, (1.08, 1.08, 1.10)),
        (  58.0, 265.0,   4.0, (1.00, 1.00, 1.16)),
        (-210.0, 295.0,  10.0, (1.10, 1.10, 1.22)),
    )):
        place_mc5("mc5_midrise_sculpted_tower_140m", (cx, cy, 0.0), rot_deg=(0, 0, yaw), scale=sc, name=f"SculptedTower_{idx}")

    # =====================================================================
    # 4. NAVIGABLE 26m-TALL GRAND CIVIC ATRIUM OVERLOOKING SKYPORT & SKYLINE!
    # =====================================================================
    # Positioned on the Elevated West Skyport Terrace (-114, -84, 5.5), yaw=-40 deg ->
    # Panoramic 46m x 23m slanted glass wall looks DIRECTLY across the parked Hero Wyvern V4.5,
    # the 220m Civic Gate Arch, the 380m White Loop-Arch Spire & the 460m Mega-Ziggurat!
    atrium_origin = (-116.0, -96.0, 5.5)
    atrium_yaw = -40.0
    place_mc5("mc5_grand_atrium_hall_interior_48m", atrium_origin, rot_deg=(0, 0, atrium_yaw), name="HeroGrandAtrium")
    # Solid architectural plinth descending beneath the elevated Grand Atrium down into the seawall/water!
    bm_ap = bmesh.new()
    bmesh.ops.create_cube(bm_ap, size=1.0)
    ap_mesh = bpy.data.meshes.new(f"MC5_AtriumBasePlinth_{theme}")
    bm_ap.to_mesh(ap_mesh)
    bm_ap.free()
    ap_mesh.materials.append(mc5_mats["mc5_concrete_dark"])
    ap_obj = bpy.data.objects.new(f"MC5_AtriumBasePlinth_{theme}", ap_mesh)
    ap_obj.location = Vector((atrium_origin[0], atrium_origin[1], -10.0))
    ap_obj.rotation_euler = Euler((0.0, 0.0, math.radians(atrium_yaw)), "XYZ")
    ap_obj.scale = Vector((54.0, 36.0, 30.0))
    col.objects.link(ap_obj)

    # =====================================================================
    # 5. REAL SCULPTED 171k-TRI WYVERN V4.5 STARSHIPS (DOCKED & FLYING!)
    # =====================================================================
    # West Finger Hero Wyvern (foreground starship for mc5_2 AND framed through mc5_4 Atrium window!)
    wyvern.place(col, (-62.0, -106.0, 0.04), yaw_deg=34.0, scale=1.0, grounded=True, label="Wyvern_WestFinger")
    # Center Finger Hero Wyvern (dwarfed directly below the 220m Gate Arch & 460m Ziggurat!)
    wyvern.place(col, (  0.0, -112.0, 0.04), yaw_deg=-26.0, scale=1.0, grounded=True, label="Wyvern_CenterFinger")
    # East Finger Wyvern
    wyvern.place(col, ( 62.0, -106.0, 0.04), yaw_deg=-145.0, scale=1.0, grounded=True, label="Wyvern_EastFinger")
    # Atrium Close-Up Apron Wyvern (elevated landing cradle right outside the slanted glass wall of mc5_4 so its
    # full sleek fuselage & wings sit dead-center through the panoramic glass bay with the 220m Gate Arch behind!)
    wyvern.place(col, (-82.0, -56.0, 5.2), yaw_deg=-52.0, pitch_deg=4.0, roll_deg=-6.0, scale=1.0, grounded=False, label="Wyvern_AtriumHover")
    # Dramatic Approach Wyvern soaring across the harbor sky!
    wyvern.place(col, ( 92.0, -158.0, 62.0), yaw_deg=142.0, pitch_deg=-8.0, roll_deg=14.0, scale=1.0, grounded=False, label="Wyvern_HarborApproach")
    wyvern.place(col, (-148.0, -150.0, 96.0), yaw_deg=24.0, pitch_deg=10.0, roll_deg=-16.0, scale=1.0, grounded=False, label="Wyvern_SkyDepart")

    # =====================================================================
    # 6. TIER C CONCENTRATED 20% `micro_kit` + `micro_kit_variants` DRESSING
    # =====================================================================
    tier_c_stats = build_tier_c_waterfront_and_atrium_dressing(
        col, var_cache, mk_cache, var_mats, atrium_origin=atrium_origin, atrium_yaw_deg=atrium_yaw,
    )

    return {
        "collection": col,
        "mc5_instances": len(mc5_objs),
        "atrium_origin": atrium_origin,
        "atrium_yaw": atrium_yaw,
        **tier_c_stats,
    }


# ---------------------------------------------------------------------------
# Camera, World Sky & Dramatic Lighting Setups (Golden Hour / Alpine New Babbage / Twilight!)
# ---------------------------------------------------------------------------
def configure_cycles(scene: bpy.types.Scene, width: int = 1600, height: int = 900, samples: int = 96, exposure: float = 0.0) -> dict[str, Any]:
    info = pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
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
    return info


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 24.0) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("MC5_Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.15
    cam_data.clip_end = 8000.0
    cam_obj = bpy.data.objects.new("MC5_Cam", cam_data)
    cam_obj.location = Vector(eye)
    cam_obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


def add_light(col, name, ltype, loc, energy, color=(1, 1, 1), size=1.0, size_y=None, spot_deg=80.0, angle_deg=1.4):
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy = energy
    ld.color = color
    if ltype == "AREA":
        ld.size = size
        if size_y is not None:
            ld.shape = "RECTANGLE"
            ld.size_y = size_y
    elif ltype == "POINT":
        ld.shadow_soft_size = size
    elif ltype == "SPOT":
        ld.shadow_soft_size = size
        ld.spot_size = math.radians(spot_deg)
        ld.spot_blend = 0.55
    elif ltype == "SUN":
        ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    lo.location = Vector(loc)
    col.objects.link(lo)
    return lo


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def set_sky_world(
    scene: bpy.types.Scene,
    horizon_col: tuple[float, float, float],
    zenith_col: tuple[float, float, float],
    ground_col: tuple[float, float, float],
    strength: float = 0.72,
    clouds: bool = True,
    mist_density: float = 0.0,
    mist_color: tuple[float, float, float] = (0.72, 0.82, 0.95),
) -> bpy.types.Object | None:
    world = bpy.data.worlds.new("MC5_World")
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
    mr.inputs["From Min"].default_value = -0.25
    mr.inputs["From Max"].default_value = 0.65
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*ground_col, 1.0)
    e1 = ramp.color_ramp.elements.new(0.42)
    e1.color = (*horizon_col, 1.0)
    ramp.color_ramp.elements[1].position = 0.88
    ramp.color_ramp.elements[1].color = (*zenith_col, 1.0)
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])

    sky_col = ramp.outputs["Color"]
    if clouds:
        # Crisp wispy high-altitude cirrus cloud streaks just like the New Babbage sky!
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1.6, 4.8, 12.0)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 2.8
        ns.inputs["Detail"].default_value = 7.0
        ns.inputs["Roughness"].default_value = 0.58
        nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
        cmask = nt.nodes.new("ShaderNodeMapRange")
        cmask.clamp = True
        cmask.inputs["From Min"].default_value = 0.52
        cmask.inputs["From Max"].default_value = 0.78
        cmask.inputs["To Min"].default_value = 0.0
        cmask.inputs["To Max"].default_value = 0.42
        nt.links.new(ns.outputs["Fac"], cmask.inputs["Value"])
        # Keep clouds only above horizon
        hmask = nt.nodes.new("ShaderNodeMapRange")
        hmask.clamp = True
        hmask.inputs["From Min"].default_value = 0.02
        hmask.inputs["From Max"].default_value = 0.16
        hmask.inputs["To Min"].default_value = 0.0
        hmask.inputs["To Max"].default_value = 1.0
        nt.links.new(sep.outputs["Z"], hmask.inputs["Value"])
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        nt.links.new(cmask.outputs["Result"], mul.inputs[0])
        nt.links.new(hmask.outputs["Result"], mul.inputs[1])
        mix_c = nt.nodes.new("ShaderNodeMix")
        mix_c.data_type = "RGBA"
        nt.links.new(mul.outputs["Value"], mix_c.inputs[0])
        nt.links.new(sky_col, mix_c.inputs[6])
        mix_c.inputs[7].default_value = (0.98, 0.97, 0.96, 1.0)
        sky_col = mix_c.outputs[2]

    nt.links.new(sky_col, bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    if mist_density > 1e-7:
        scene.cycles.volume_step_rate = 6.0
        scene.cycles.volume_max_steps = 16
        mat = bpy.data.materials.new("MC5_VolMist")
        mat.use_nodes = True
        mnt = mat.node_tree
        mnt.nodes.clear()
        mout = mnt.nodes.new("ShaderNodeOutputMaterial")
        vol = mnt.nodes.new("ShaderNodeVolumeScatter")
        vol.inputs["Color"].default_value = (*mist_color, 1.0)
        vol.inputs["Density"].default_value = float(mist_density)
        vol.inputs["Anisotropy"].default_value = 0.62
        mnt.links.new(vol.outputs["Volume"], mout.inputs["Volume"])
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        mesh = bpy.data.meshes.new("MC5_VolMistBox")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mat)
        vobj = bpy.data.objects.new("MC5_VolMistBox", mesh)
        vobj.location = Vector((0.0, 260.0, 220.0))
        vobj.scale = Vector((2600.0, 2400.0, 960.0))
        scene.collection.objects.link(vobj)
        return vobj
    return None


def setup_lighting_coastal_golden(
    scene: bpy.types.Scene,
    col: bpy.types.Collection,
    atrium_origin: tuple[float, float, float],
    atrium_yaw: float,
    *,
    mist_density: float = 0.00018,
) -> bpy.types.Object | None:
    """Warm golden-hour coastal sunlight sculpting monumental planes + practical promenade & atrium lights."""
    mist = set_sky_world(
        scene,
        horizon_col=(0.94, 0.64, 0.36),
        zenith_col=(0.055, 0.16, 0.38),
        ground_col=(0.10, 0.15, 0.24),
        strength=0.72,
        clouds=True,
        mist_density=mist_density,
        mist_color=(0.88, 0.80, 0.74),
    )
    # Dramatic warm golden-hour raking key sun carving crisp shadows & bevel speculars across the 460m skyline!
    sun = add_light(col, "MC5_GoldenSun", "SUN", (-340, -180, 220), energy=5.8, color=(1.00, 0.80, 0.54), angle_deg=1.3)
    aim(sun, (40.0, 140.0, 40.0))
    # Crisp sky bounce fill so shaded steel-blue faces stay luminous & legible
    fill = add_light(col, "MC5_SkyFill", "SUN", (320, -160, 200), energy=1.15, color=(0.56, 0.78, 1.00), angle_deg=9.0)
    aim(fill, (-40.0, 100.0, 20.0))

    # Practical Skyport & Promenade accent lights (enhancing `mc5_2` scale contrast!)
    sp1 = add_light(col, "MC5_PromFlood1", "SPOT", (-80.0, -96.0, 10.5), energy=55000.0, color=(0.88, 0.96, 1.00), size=1.4, spot_deg=86.0)
    aim(sp1, (-62.0, -106.0, 2.0))
    sp2 = add_light(col, "MC5_PromFlood2", "SPOT", (-82.0, -82.0, 10.5), energy=42000.0, color=(1.00, 0.86, 0.62), size=1.2, spot_deg=82.0)
    aim(sp2, (-76.0, -92.0, 1.0))

    # Grand Civic Atrium Interior Architectural Lighting (warm indirect coves + executive desk pools!)
    rad = math.radians(atrium_yaw)
    c, s = math.cos(rad), math.sin(rad)

    def atr_w(lx, ly, lz):
        return (atrium_origin[0] + lx * c - ly * s, atrium_origin[1] + lx * s + ly * c, atrium_origin[2] + lz)

    # Warm golden architectural uplight pools washing the 26m mega-ribs + clean desk pools!
    # `visible_glossy = False` prevents floating circular specular light-orbs in the panoramic glass!
    for idx, (lx, ly, lz, en, rgb, sz) in enumerate((
        (-10.0,  2.0, 18.0, 14000.0, (1.00, 0.90, 0.74), 3.2),
        ( 10.0,  2.0, 18.0, 14000.0, (1.00, 0.90, 0.74), 3.2),
        (  0.0, -4.0, 18.0, 11000.0, (0.88, 0.94, 1.00), 3.5),
        ( -4.6, -2.5,  3.2,  1600.0, (0.56, 0.92, 1.00), 0.9),
        (  4.6, -2.5,  3.2,  1600.0, (0.56, 0.92, 1.00), 0.9),
        (  0.0,  1.5,  2.4,  1400.0, (0.18, 0.90, 1.00), 0.7),
        (-16.0,  0.0, 11.5,  3600.0, (1.00, 0.86, 0.62), 1.8),
        ( 16.0,  0.0, 11.5,  3600.0, (1.00, 0.86, 0.62), 1.8),
    )):
        pt = add_light(col, f"MC5_AtriumPt_{idx}", "POINT", atr_w(lx, ly, lz), energy=en, color=rgb, size=sz)
        pt.visible_glossy = False
        pt.visible_transmission = False
    # Directed warm sunbeam key angling straight down through the skylight canyon onto the marble floor!
    skey = add_light(col, "MC5_AtriumSkylightKey", "AREA", atr_w(-5.5, 4.0, 23.5), energy=22000.0, color=(1.00, 0.88, 0.68), size=10.0, size_y=16.0)
    aim(skey, atr_w(2.5, -1.0, 0.0))
    skey.visible_glossy = False
    return mist


def setup_lighting_alpine_babbage(scene: bpy.types.Scene, col: bpy.types.Collection) -> bpy.types.Object | None:
    """Crisp bright polar-blue alpine daylight matching the user's New Babbage screenshot!"""
    mist = set_sky_world(
        scene,
        horizon_col=(0.74, 0.86, 0.98),
        zenith_col=(0.075, 0.24, 0.56),
        ground_col=(0.44, 0.56, 0.70),
        strength=0.92,
        clouds=True,
        mist_density=0.00010,
        mist_color=(0.82, 0.90, 0.99),
    )
    # Crisp bright high-altitude alpine sunlight with cool sky fill!
    sun = add_light(col, "MC5_AlpineSun", "SUN", (360, -240, 265), energy=6.4, color=(1.00, 0.96, 0.90), angle_deg=1.1)
    aim(sun, (40.0, 180.0, 60.0))
    fill = add_light(col, "MC5_AlpineSkyFill", "SUN", (-300, -120, 220), energy=1.65, color=(0.58, 0.80, 1.00), angle_deg=10.0)
    aim(fill, (60.0, 180.0, 40.0))
    return mist


def setup_lighting_twilight_harbor(scene: bpy.types.Scene, col: bpy.types.Collection) -> bpy.types.Object | None:
    """Atmospheric blue-hour twilight reflected across dark harbor water with golden/cyan light canyons!"""
    mist = set_sky_world(
        scene,
        horizon_col=(0.46, 0.34, 0.36),
        zenith_col=(0.012, 0.032, 0.095),
        ground_col=(0.012, 0.022, 0.044),
        strength=0.44,
        clouds=True,
        mist_density=0.00020,
        mist_color=(0.24, 0.38, 0.60),
    )
    # Deep indigo twilight sky key + warm sunset rim catching monumental edges
    sun = add_light(col, "MC5_TwilightBlue", "SUN", (280, -220, 145), energy=2.4, color=(0.56, 0.76, 1.00), angle_deg=3.5)
    aim(sun, (-20.0, 140.0, 50.0))
    rim = add_light(col, "MC5_TwilightRim", "SUN", (-320, -140, 82), energy=2.2, color=(1.00, 0.62, 0.30), angle_deg=3.0)
    aim(rim, (40.0, 160.0, 40.0))

    # Dramatic architectural uplights & glowing harbor dock pools (visible_glossy=False so ZERO fake white blobs in ocean!)
    for idx, (lx, ly, lz, en, rgb, sz) in enumerate((
        (  0.0, -110.0, 16.0, 260000.0, (0.20, 0.88, 1.00), 6.0),
        (-62.0, -104.0, 14.0, 220000.0, (1.00, 0.72, 0.34), 5.0),
        ( 62.0, -104.0, 14.0, 220000.0, (0.24, 0.88, 1.00), 5.0),
        (  0.0,   96.0, 32.0, 480000.0, (1.00, 0.76, 0.40), 10.0),
        (148.0,  220.0, 72.0, 620000.0, (0.24, 0.86, 1.00), 14.0),
        (-14.0,  290.0, 95.0, 720000.0, (0.30, 0.82, 1.00), 16.0),
        (150.0,   88.0, 24.0, 340000.0, (1.00, 0.78, 0.44), 9.0),
        ( 92.0, -158.0, 58.0, 160000.0, (0.16, 0.90, 1.00), 4.0),
    )):
        tp = add_light(col, f"MC5_TwlPool_{idx}", "POINT", (lx, ly, lz), energy=en, color=rgb, size=sz)
        tp.visible_glossy = False
    return mist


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


# ---------------------------------------------------------------------------
# Main 5-Shot Render Pipeline
# ---------------------------------------------------------------------------
def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render 5 Megacity v5 showcase shots on NVIDIA L4 GPU.")
    parser.add_argument("--out-dir", default=OUT_DIR)
    parser.add_argument("--samples", type=int, default=96)
    parser.add_argument("--width", type=int, default=1600)
    parser.add_argument("--height", type=int, default=900)
    parser.add_argument("--shots", default="1,2,3,4,5", help="Comma-separated shot indices 1..5 to render.")
    args = parser.parse_args(argv)

    os.makedirs(args.out_dir, exist_ok=True)
    wanted = {int(s.strip()) for s in args.shots.split(",") if s.strip()}

    t_start = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    # 1. Build ALL cached libraries ONCE (zero duplicate mesh RAM across all 5 shots!)
    print("[preview_megacity_v5] Building Megacity v5 12-module kit + micro_kit_variants + micro_kit...", flush=True)
    mc5_cache, mats_golden, mc5_manifest = mc5.build_mc5_kit_cache(
        theme="coastal_golden", export_dir=args.out_dir, verbose=True,
    )
    mats_alpine = mc5.build_mc5_materials("alpine_babbage")
    mats_twilight = mc5.build_mc5_materials("twilight_harbor")

    # Build needed micro_kit_variants (`core_luxury` + `industrial_heavy`) + base `micro_kit` parts!
    extra_mk_ids = [
        "mk_ibeam_column_4m", "mk_holo_sign_housing", "mk_safety_rail_4m",
        "mk_int_grate_trench_4m", "mk_deck_strobe_bollard", "mk_taxiway_guide_strip",
        "mk_int_ergo_chair", "mk_int_holo_pedestal",
    ]
    var_cache, var_mats, var_manifest = mkv.build_variant_kit_cache(
        export_dir=None, include_bases=True, extra_base_ids=extra_mk_ids, verbose=False,
    )
    print(
        f"[preview_megacity_v5] Cached {mc5_manifest['module_count']} mc5 modules ({mc5_manifest['total_unique_tris']:,d} tris) "
        f"+ {var_manifest['variant_count']} micro_kit_variants ({var_manifest['total_variant_tris']:,d} tris)",
        flush=True,
    )

    wyvern = WyvernLoader()
    wyvern.load()

    render_times: dict[str, float] = {}

    def _render_shot(shot_idx: int, filename: str, eye, target, lens: float, exposure: float, mist_obj=None, hide_mist: bool = False):
        if mist_obj is not None:
            mist_obj.hide_render = hide_mist
        scene.view_settings.exposure = exposure
        cam = set_camera(scene, eye, target, lens=lens)
        out_path = os.path.join(args.out_dir, filename)
        scene.render.filepath = out_path
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        render_times[filename] = round(dt, 2)
        print(f"[preview_megacity_v5] Rendered shot {shot_idx} -> {filename} in {dt:.1f}s", flush=True)
        bpy.data.objects.remove(cam, do_unlink=True)

    # =========================================================================
    # PASS A — COASTAL GOLDEN-HOUR CITY (Shots 1, 2 & 4!)
    # =========================================================================
    if wanted & {1, 2, 4}:
        clear_scene_keep_caches(scene)
        gpu_info = configure_cycles(scene, width=args.width, height=args.height, samples=args.samples, exposure=0.05)
        city_a = compose_megacity_v5(scene, mc5_cache, var_cache, var_cache, var_mats, wyvern, mats_golden, theme="coastal_golden")
        mist_a = setup_lighting_coastal_golden(scene, city_a["collection"], city_a["atrium_origin"], city_a["atrium_yaw"])

        if 1 in wanted:
            # Shot 1: Epic Golden-Hour Wide Aerial Vista across the 1.2km waterfront & monumental skyline!
            _render_shot(
                1, "mc5_1_monumental_skyline_hero.jpg",
                eye=(-245.0, -510.0, 168.0),
                target=(18.0, 170.0, 178.0),
                lens=24.0, exposure=0.08, mist_obj=mist_a, hide_mist=False,
            )

        if 2 in wanted:
            # Shot 2: Dramatic Low-Angle Scale Contrast from `core_luxury` + `industrial_heavy` Starport Promenade
            # right beside parked Wyvern V4.5 (zero left wall obstruction!), gazing straight up into 220m Gate Arch & 460m Ziggurat!
            _render_shot(
                2, "mc5_2_scale_contrast_promenade.jpg",
                eye=(-75.5, -124.0, 3.6),
                target=(-18.0, 42.0, 82.0),
                lens=18.5, exposure=0.14, mist_obj=mist_a, hide_mist=False,
            )

        if 4 in wanted:
            # Shot 4: Soaring 26m-Tall Navigable Grand Civic Atrium Interior dressed in `core_luxury`
            # looking straight out through the crystal-clear panoramic curtain wall at Wyvern V4.5 & 460m skyline!
            ao = city_a["atrium_origin"]
            rad = math.radians(city_a["atrium_yaw"])
            ca, sa = math.cos(rad), math.sin(rad)

            def atr_w(lx, ly, lz):
                return (ao[0] + lx * ca - ly * sa, ao[1] + lx * sa + ly * ca, ao[2] + lz)

            _render_shot(
                4, "mc5_4_grand_atrium_interior.jpg",
                eye=atr_w(-1.0, -12.8, 3.6),
                target=atr_w(1.2, 16.0, 6.8),
                lens=19.5, exposure=0.22, mist_obj=mist_a, hide_mist=True,
            )

    # =========================================================================
    # PASS B — BRIGHT ALPINE NEW BABBAGE CIVIC DISTRICT (Shot 3!)
    # =========================================================================
    if 3 in wanted:
        clear_scene_keep_caches(scene)
        configure_cycles(scene, width=args.width, height=args.height, samples=args.samples, exposure=-0.04)
        city_b = compose_megacity_v5(scene, mc5_cache, var_cache, var_cache, var_mats, wyvern, mats_alpine, theme="alpine_babbage")
        mist_b = setup_lighting_alpine_babbage(scene, city_b["collection"])
        # Shot 3: Crisp High-Altitude Blue-Sky New Babbage Civic District (ZERO top clipping! Full 96m Bio-Dome +
        # Foreground Bevel-Hood Wing + Cornice-Crowned Steel-Blue Towers + 380m Loop-Arch Spire + 460m Ziggurat!)
        _render_shot(
            3, "mc5_3_new_babbage_civic_district.jpg",
            eye=(355.0, -205.0, 112.0),
            target=(58.0, 185.0, 168.0),
            lens=21.0, exposure=-0.04, mist_obj=mist_b, hide_mist=False,
        )

    # =========================================================================
    # PASS C — BLUE-HOUR TWILIGHT MEGASTRUCTURE HARBOR (Shot 5!)
    # =========================================================================
    if 5 in wanted:
        clear_scene_keep_caches(scene)
        configure_cycles(scene, width=args.width, height=args.height, samples=args.samples, exposure=0.38)
        city_c = compose_megacity_v5(scene, mc5_cache, var_cache, var_cache, var_mats, wyvern, mats_twilight, theme="twilight_harbor")
        mist_c = setup_lighting_twilight_harbor(scene, city_c["collection"])
        # Shot 5: Blue-Hour Twilight Wide Harbor reflected across dark ocean with glowing light canyons & docks!
        _render_shot(
            5, "mc5_5_twilight_megastructure_harbor.jpg",
            eye=(205.0, -475.0, 68.0),
            target=(-15.0, 165.0, 152.0),
            lens=23.5, exposure=0.42, mist_obj=mist_c, hide_mist=False,
        )

    report = {
        "total_elapsed_s": round(time.time() - t_start, 2),
        "mc5_module_count": mc5_manifest["module_count"],
        "mc5_unique_tris": mc5_manifest["total_unique_tris"],
        "variant_unique_tris": var_manifest["total_variant_tris"],
        "wyvern_tris": wyvern.total_tris,
        "render_times_s": render_times,
    }
    rpath = os.path.join(args.out_dir, "mc5_render_report.json")
    with open(rpath, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    print(f"[preview_megacity_v5] ALL DONE in {report['total_elapsed_s']:.1f}s! Report: {rpath}", flush=True)


if __name__ == "__main__":
    main()
