"""SpaceGame Corporate Foundry Megacity v1 — Lorville / Hurston x Blade Runner Showcase Composer & 4-Shot Cycles OptiX Renderer (`preview_megacity_industrial_v1.py`).

Composes ONE cohesive 1.2 km brutalist corporate-foundry metropolis enforcing ALL FIVE Permanent
Manmade Design Laws (`Docs/MODULAR_GRAMMAR.md`), then renders 4 1600x900 96-sample Cycles OptiX GPU
showcase frames into `SourceAssets/generated/loc_kit/megacity_industrial_v1/`:
  1. `indc_1_lorville_smog_dusk_skyline.jpg`     — Amber-Smog Golden-Dusk Wide Aerial Skyline Vista
  2. `indc_2_spaceport_trench_wyvern_scale.jpg`  — Low-Angle Spaceport Trench Scale Proof w/ Wyvern V4.5
  3. `indc_3_brutalist_transit_hall_interior.jpg`— Navigable 22 m Monumental Corporate Transit Hall Interior
  4. `indc_4_blade_runner_night_foundry.jpg`     — Moody Blade Runner / Lorville Night Harbor Reflection Vista

Usage (ALWAYS run on live NVIDIA L4 GPU — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_megacity_industrial_v1.py \\
      --sync-in SourceAssets/generated/ship_v4 \\
      --sync-out SourceAssets/generated/loc_kit/megacity_industrial_v1 -- --samples 96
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

from loc_kit import megacity_industrial_v1_kit as indc  # noqa: E402
from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_variants as mkv  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

OUT_DIR = indc.INDC_OUT_DIR

# Canonical placement for the navigable 44m x 24m x 22m Brutalist Corporate Transit Hall
# Placed on the SW pier rim of the Spaceport Trench with yaw = +18 deg so a wide sweeping interior
# camera from local (-16.5, -7.5) looking across 5 mega-ribs + customs desks + PRT-03/LOG-09 totems
# frames BOTH the parked PAD 01 Wyvern (-54, -76) AND the full 460m Mega-Pyramid (32, 410)!
HALL_ORIGIN = (-68.0, -118.0, 0.20)
HALL_YAW_DEG = 18.0


# ---------------------------------------------------------------------------
# Local Coordinate Stamping Rig for Tier C `micro_kit` + `micro_kit_variants`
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
# Real Sculpted Wyvern V4.5 Importer (Main Hull + ALL 5 Deployed Landing Gear GLBs!)
# Corporate-Industrial Gunmetal / Oxidized Bronze / Ochre-Hazard Livery (ZERO diamond-plate!)
# ---------------------------------------------------------------------------
class WyvernFoundryLoader:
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
        self.shift_grounded: Matrix = Matrix.Identity(4)
        self.shift_flight: Matrix = Matrix.Identity(4)
        self.total_tris: int = 0
        self.gear_tris: int = 0
        self._loaded = False

    def _remap_wyvern_mat(self, mname: str) -> bpy.types.Material:
        ml = mname.lower()
        if "glass" in ml:
            nm = pbr.get_glass_material("INDC_WyvernGlass", tint=(0.24, 0.18, 0.12), roughness=0.05, ior=1.52)
        elif "engine" in ml or "glow" in ml:
            nm = pbr.get_emissive_material("INDC_WyvernEngine", (1.00, 0.56, 0.14), strength=16.0)
        elif "light_red" in ml:
            nm = pbr.get_emissive_material("INDC_WyvernRed", (1.00, 0.14, 0.06), strength=11.0)
        elif "light_green" in ml:
            nm = pbr.get_emissive_material("INDC_WyvernGreen", (0.20, 0.96, 0.42), strength=9.0)
        elif "light" in ml or "screen" in ml or "display" in ml:
            nm = pbr.get_emissive_material("INDC_WyvernLight", (1.00, 0.80, 0.45), strength=7.2)
        elif "hazard" in ml:
            nm = pbr.get_layered_material("INDC_WyvernHazard", "painted_steel", tint=(0.94, 0.56, 0.08),
                                          climate="volcanic", climate_amount=0.14, wealth=0.64, wear=0.38, metallic_override=0.22)
        elif "accent" in ml:
            nm = pbr.get_layered_material("INDC_WyvernAccent", "painted_steel", tint=(0.62, 0.34, 0.12),
                                          climate="volcanic", climate_amount=0.16, wealth=0.62, wear=0.40, metallic_override=0.46)
        elif "chrome" in ml or "piston" in ml:
            nm = pbr.get_layered_material("INDC_WyvernChrome", "brushed_titanium", tint=(0.82, 0.78, 0.72),
                                          climate="none", wealth=0.90, wear=0.14, rough_bias=-0.24, metallic_override=0.94)
        elif "hull_primary" in ml or "hull_trim" in ml:
            nm = pbr.get_layered_material("INDC_WyvernHullPri", "brushed_titanium", tint=(0.44, 0.41, 0.38),
                                          climate="volcanic", climate_amount=0.14, wealth=0.68, wear=0.34, rough_bias=-0.04, metallic_override=0.68)
        elif "hull_secondary" in ml or "metal_bare" in ml or "strut" in ml or "gear" in ml:
            nm = pbr.get_layered_material("INDC_WyvernHullSec", "brushed_titanium", tint=(0.24, 0.23, 0.22),
                                          climate="volcanic", climate_amount=0.16, wealth=0.62, wear=0.40, metallic_override=0.84)
        else:
            # Smooth brushed obsidian-bronze titanium (NEVER diamond-plate `dark_metal`!)
            nm = pbr.get_layered_material("INDC_WyvernDarkArmor", "brushed_titanium", tint=(0.13, 0.125, 0.12),
                                          climate="volcanic", climate_amount=0.14, wealth=0.64, wear=0.38, metallic_override=0.84)
        nm.use_fake_user = True
        return nm

    def _import_glb_parts(self, glb_path: str) -> tuple[list[tuple[bpy.types.Mesh, Matrix]], int]:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=glb_path)
        new_objs = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()

        parts: list[tuple[bpy.types.Mesh, Matrix]] = []
        tris = 0
        for o in new_objs:
            if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0:
                wm = o.matrix_world.copy()
                m = o.data
                m.use_fake_user = True
                for mi, mat in enumerate(m.materials):
                    mname = mat.name if mat is not None else ""
                    m.materials[mi] = self._remap_wyvern_mat(mname)
                m.calc_loop_triangles()
                tris += len(m.loop_triangles)
                parts.append((m, wm))
        for o in new_objs:
            bpy.data.objects.remove(o, do_unlink=True)
        return parts, tris

    def load(self) -> bool:
        if self._loaded:
            return len(self.hull_parts) > 0
        self._loaded = True
        ship_dir = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4")
        hull_path = os.path.join(ship_dir, "ship.glb")
        if not os.path.isfile(hull_path):
            print(f"[preview_megacity_industrial_v1] WARNING: {hull_path} not found!", flush=True)
            return False

        self.hull_parts, hull_tris = self._import_glb_parts(hull_path)
        self.gear_parts = []
        self.gear_tris = 0
        loaded_gear = 0
        for gf in self.GEAR_FILES:
            gp = os.path.join(ship_dir, gf)
            if os.path.isfile(gp):
                gp_parts, gp_tris = self._import_glb_parts(gp)
                self.gear_parts.extend(gp_parts)
                self.gear_tris += gp_tris
                loaded_gear += 1
        self.total_tris = hull_tris + self.gear_tris

        def _bounds(parts_list):
            lo_x = lo_y = lo_z = 1e9
            hi_x = hi_y = hi_z = -1e9
            for m, wm in parts_list:
                for v in m.vertices:
                    wp = wm @ v.co
                    lo_x, hi_x = min(lo_x, wp.x), max(hi_x, wp.x)
                    lo_y, hi_y = min(lo_y, wp.y), max(hi_y, wp.y)
                    lo_z, hi_z = min(lo_z, wp.z), max(hi_z, wp.z)
            return lo_x, hi_x, lo_y, hi_y, lo_z, hi_z

        all_parts = self.hull_parts + self.gear_parts
        lx, hx, ly, hy, lz, hz = _bounds(all_parts)
        cx, cy = 0.5 * (lx + hx), 0.5 * (ly + hy)
        self.shift_grounded = Matrix.Translation(Vector((-cx, -cy, -lz)))
        flx, fhx, fly, fhy, flz, fhz = _bounds(self.hull_parts)
        self.shift_flight = Matrix.Translation(Vector((-0.5 * (flx + fhx), -0.5 * (fly + fhy), -0.5 * (flz + fhz))))

        print(
            f"[preview_megacity_industrial_v1] Loaded Wyvern V4.5 + {loaded_gear}/5 deployed gear GLBs: "
            f"{len(self.hull_parts)} hull + {len(self.gear_parts)} gear parts, "
            f"{self.total_tris:,d} total tris ({hx - lx:.2f}x{hy - ly:.2f}x{hz - lz:.2f}m)",
            flush=True,
        )
        return len(self.hull_parts) > 0

    def place(
        self,
        col: bpy.types.Collection,
        loc: tuple[float, float, float],
        yaw_deg: float = 0.0,
        pitch_deg: float = 0.0,
        roll_deg: float = 0.0,
        scale: float = 1.0,
        gear_deployed: bool = True,
        label: str = "Wyvern",
    ) -> list[bpy.types.Object]:
        if not self.load():
            return []
        parts = (self.hull_parts + self.gear_parts) if gear_deployed else self.hull_parts
        shift = self.shift_grounded if gear_deployed else self.shift_flight
        base_m = (
            Matrix.Translation(Vector(loc))
            @ Euler((math.radians(pitch_deg), math.radians(roll_deg), math.radians(yaw_deg)), "XYZ").to_matrix().to_4x4()
            @ Matrix.Scale(scale, 4)
            @ shift
        )
        placed = []
        for idx, (mesh, local_m) in enumerate(parts):
            o = bpy.data.objects.new(f"{label}_{idx}", mesh)
            o.matrix_world = base_m @ local_m
            col.objects.link(o)
            placed.append(o)
        return placed


# ---------------------------------------------------------------------------
# Environment: Dark Slag-Harbor Water, Brutalist Industrial Plateau & Volcanic Mesas
# ---------------------------------------------------------------------------
def build_foundry_environment(col: bpy.types.Collection, theme: str = "smog_dusk") -> dict[str, bpy.types.Object]:
    """Builds dark reflective industrial harbor water (Z=-18m), battered foundry plateau, freight avenue,
    distant basalt slag-ridge mesas (NO snow!), and amber smog horizon veil."""
    night = (theme == "foundry_night")
    objs: dict[str, bpy.types.Object] = {}

    # 1. Dark Oily Industrial Harbor Water at Z = -18.0 m (glorious amber reflections at dusk & night!)
    water_mat = bpy.data.materials.new(f"INDC_HarborWater_{theme}")
    water_mat.use_nodes = True
    nt = water_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.014, 0.012, 0.010, 1.0) if not night else (0.006, 0.007, 0.009, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.042 if night else 0.060
    bsdf.inputs["IOR"].default_value = 1.333
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.78)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 165.0
    n1.inputs["Detail"].default_value = 6.0
    n1.inputs["Roughness"].default_value = 0.52
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 490.0
    n2.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])

    mix_n = pbr._mix_float(nt, 0.32, n1.outputs["Fac"], n2.outputs["Fac"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.11 if night else 0.16
    bump.inputs["Distance"].default_value = 0.14
    nt.links.new(mix_n, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bm_w = bmesh.new()
    bmesh.ops.create_grid(bm_w, x_segments=12, y_segments=12, size=3400.0)
    wmesh = bpy.data.meshes.new(f"INDC_HarborWater_{theme}")
    bm_w.to_mesh(wmesh)
    bm_w.free()
    wmesh.materials.append(water_mat)
    wobj = bpy.data.objects.new(f"INDC_HarborWater_{theme}", wmesh)
    wobj.location = Vector((0.0, -240.0, -18.0))
    col.objects.link(wobj)
    objs["ocean"] = wobj

    # 2. Brutalist Industrial Foundry Peninsula Plateau (100% scanned dual-scale concrete_brutalist!)
    plaza_mat = indc._make_foundry_pbr_material(
        f"INDC_FoundryPlateau_{theme}", "concrete_brutalist",
        tint=(0.18, 0.17, 0.16) if not night else (0.10, 0.10, 0.105),
        metallic=0.04, rough_lo=0.42, rough_hi=0.86, macro_scale=0.055, detail_scale=0.22,
        bump_strength=0.84, panel_scale=0.08, panel_seam_strength=0.60,
        panel_var=0.08, streak_amount=0.0, dust_amount=0.30, grime_amount=0.38,
        wet_bias=-0.16 if night else 0.0,
    )
    bm_p = bmesh.new()
    bmesh.ops.create_cube(bm_p, size=1.0)
    pmesh = bpy.data.meshes.new(f"INDC_PlateauDeck_{theme}")
    bm_p.to_mesh(pmesh)
    bm_p.free()
    pmesh.materials.append(plaza_mat)
    pobj = bpy.data.objects.new(f"INDC_PlateauDeck_{theme}", pmesh)
    pobj.location = Vector((0.0, 316.0, -12.15))
    pobj.scale = Vector((840.0, 748.0, 24.0))
    col.objects.link(pobj)
    objs["plateau"] = pobj

    # Grand Central Industrial Freight Canyon Spine running from Spaceport Trench to the 460m Mega-Pyramid!
    blvd_mat = indc._make_foundry_pbr_material(
        f"INDC_FreightAvenue_{theme}", "concrete_brutalist",
        tint=(0.11, 0.105, 0.102) if not night else (0.075, 0.075, 0.082),
        metallic=0.08, rough_lo=0.20, rough_hi=0.52, macro_scale=0.08, detail_scale=0.30,
        bump_strength=0.52, panel_scale=0.14, panel_seam_strength=0.55,
        panel_var=0.06, streak_amount=0.0, dust_amount=0.18, grime_amount=0.30,
        wet_bias=-0.20 if night else 0.0,
    )
    bm_b = bmesh.new()
    bmesh.ops.create_cube(bm_b, size=1.0)
    bmesh_m = bpy.data.meshes.new(f"INDC_FreightAvenue_{theme}")
    bm_b.to_mesh(bmesh_m)
    bm_b.free()
    bmesh_m.materials.append(blvd_mat)
    bobj = bpy.data.objects.new(f"INDC_FreightAvenue_{theme}", bmesh_m)
    bobj.location = Vector((16.0, 175.0, -0.04))
    bobj.rotation_euler = Euler((0.0, 0.0, math.radians(-6.0)), "XYZ")
    bobj.scale = Vector((78.0, 440.0, 0.25))
    col.objects.link(bobj)
    objs["avenue"] = bobj

    # Glowing molten-amber freight-avenue median & lane guideway filaments connecting Viaduct to Mega-Pyramid!
    av_emi = pbr.get_emissive_material(f"INDC_AveGuide_{theme}", (1.00, 0.34, 0.03), strength=4.2 if not night else 8.2)
    for lx_off, lw in ((-34.0, 0.65), (-2.2, 0.45), (2.2, 0.45), (34.0, 0.65)):
        bm_g = bmesh.new()
        bmesh.ops.create_cube(bm_g, size=1.0)
        gmesh = bpy.data.meshes.new(f"INDC_AveStrip_{theme}_{int(lx_off)}")
        bm_g.to_mesh(gmesh)
        bm_g.free()
        gmesh.materials.append(av_emi)
        gobj = bpy.data.objects.new(gmesh.name, gmesh)
        ang = math.radians(-6.0)
        gobj.location = Vector((16.0 + lx_off * math.cos(ang), 175.0 + lx_off * math.sin(ang), 0.14))
        gobj.rotation_euler = Euler((0.0, 0.0, ang), "XYZ")
        gobj.scale = Vector((lw, 310.0, 0.18))
        col.objects.link(gobj)

    # 3. Craggy Volcanic / Industrial Slag-Mesa Ridges framing the distant dusty horizon (NO snow!)
    mesa_mat = pbr.get_layered_material(
        f"INDC_SlagMesas_{theme}", "cliff_rock",
        tint=(0.14, 0.11, 0.09) if not night else (0.045, 0.042, 0.045),
        climate="volcanic", climate_amount=0.45,
        wealth=0.32, wear=0.72, uv_scale=0.008, triplanar=True,
        rough_bias=0.16, bump_strength=1.35,
    )
    bm_m = bmesh.new()
    nx, ny = 150, 96
    xs = np.linspace(-3400.0, 3400.0, nx + 1)
    ys = np.linspace(160.0, 3200.0, ny + 1)

    def _mesa_ridge(x: float, y: float) -> float:
        r1 = 1.0 - abs(math.sin(x * 0.0014 + y * 0.0005 + 0.6))
        r2 = 1.0 - abs(math.cos(x * 0.0028 - y * 0.0022 + 1.4))
        r3 = 1.0 - abs(math.sin(x * 0.0062 + y * 0.0054 - 0.3))
        r4 = 1.0 - abs(math.cos(x * 0.0140 - y * 0.0110 + 2.0))
        val = 0.44 * (r1 ** 1.35) + 0.30 * (r2 ** 1.45) + 0.18 * (r3 ** 1.55) + 0.08 * r4
        # Flatten upper crests slightly into gritty industrial basalt mesas
        return min(0.76, val) * 1.25

    grid = []
    for x in xs:
        row = []
        for y in ys:
            dist_back = max(0.0, y - 740.0)
            dist_left = max(0.0, (-x - 780.0)) if y > 260.0 else 0.0
            dist_right = max(0.0, (x - 820.0)) if y > 300.0 else 0.0
            eff_d = max(dist_back, dist_left * 0.72, dist_right * 0.65)
            ramp = min(1.0, eff_d / 600.0)
            ramp = ramp * ramp * (3.0 - 2.0 * ramp)

            ridge = _mesa_ridge(float(x), float(y))
            center_dip = 0.42 + 0.58 * min(1.0, abs(float(x) - 32.0) / 1100.0)
            h = (320.0 * (eff_d / 1700.0) ** 0.78) * ridge * center_dip
            z = -28.0 + ramp * (32.0 + h)
            row.append(bm_m.verts.new(Vector((float(x), float(y), float(z)))))
        grid.append(row)
    for ix in range(nx):
        for iy in range(ny):
            try:
                bm_m.faces.new([grid[ix][iy], grid[ix + 1][iy], grid[ix + 1][iy + 1], grid[ix][iy + 1]])
            except ValueError:
                pass
    bmesh.ops.recalc_face_normals(bm_m, faces=bm_m.faces)
    mmesh = bpy.data.meshes.new(f"INDC_SlagMesas_{theme}")
    bm_m.to_mesh(mmesh)
    bm_m.free()
    mmesh.polygons.foreach_set("use_smooth", [True] * len(mmesh.polygons))
    mmesh.materials.append(mesa_mat)
    mobj = bpy.data.objects.new(f"INDC_SlagMesas_{theme}", mmesh)
    col.objects.link(mobj)
    objs["mesas"] = mobj

    # 4. Translucent Amber-Smog Industrial Haze Band drifting across the distant foundry basin
    smog_mat = bpy.data.materials.new(f"INDC_SmogVeil_{theme}")
    smog_mat.use_nodes = True
    snt = smog_mat.node_tree
    snt.nodes.clear()
    sout = snt.nodes.new("ShaderNodeOutputMaterial")
    tr = snt.nodes.new("ShaderNodeBsdfTransparent")
    diff = snt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (0.76, 0.48, 0.24, 1.0) if not night else (0.28, 0.14, 0.06, 1.0)
    tc2 = snt.nodes.new("ShaderNodeTexCoord")
    ns = snt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 3.4
    ns.inputs["Detail"].default_value = 5.0
    snt.links.new(tc2.outputs["Generated"], ns.inputs["Vector"])
    mr = pbr._map_range(snt, ns.outputs["Fac"], 0.30, 0.78, 0.0, 0.24 if not night else 0.18)
    mix_s = snt.nodes.new("ShaderNodeMixShader")
    snt.links.new(mr, mix_s.inputs["Fac"])
    snt.links.new(tr.outputs["BSDF"], mix_s.inputs[1])
    snt.links.new(diff.outputs["BSDF"], mix_s.inputs[2])
    snt.links.new(mix_s.outputs["Shader"], sout.inputs["Surface"])

    bm_sm = bmesh.new()
    bmesh.ops.create_grid(bm_sm, x_segments=4, y_segments=4, size=1.0)
    smmesh = bpy.data.meshes.new(f"INDC_SmogVeil_{theme}")
    bm_sm.to_mesh(smmesh)
    bm_sm.free()
    smmesh.materials.append(smog_mat)
    smobj = bpy.data.objects.new(f"INDC_SmogVeil_{theme}", smmesh)
    smobj.location = Vector((0.0, 740.0, 58.0))
    smobj.scale = Vector((3400.0, 960.0, 1.0))
    col.objects.link(smobj)
    objs["smog_veil"] = smobj

    return objs


# ---------------------------------------------------------------------------
# Tier C Concentrated 20% `micro_kit` + `micro_kit_variants` (`industrial_heavy` + `frontier_salvage`)
# ---------------------------------------------------------------------------
def build_tier_c_industrial_dressing(
    col: bpy.types.Collection,
    var_cache: dict[str, bpy.types.Mesh],
    var_mats: dict[str, dict[str, bpy.types.Material]],
) -> dict[str, int]:
    """Concentrates hyper-detailed `industrial_heavy` + `frontier_salvage` `micro_kit_variants` &
    `micro_kit` hardware inside the Heavy Spaceport Trench (Shot 2!) and inside the 22 m Brutalist
    Corporate Transit Hall Interior (Shot 3!)."""
    ind_mats = var_mats["industrial_heavy"]
    sal_mats = var_mats["frontier_salvage"]

    # =====================================================================
    # A. EAST SPACEPORT TRENCH SERVICE BAY & PIPE GANTRIES (`PAD 03`, Shot 2!)
    # Positioned right along the East Trench Blast Wall (`X = 76..86, Y = -96..-52`) beside
    # Hero Wyvern 3 at `(56, -76)` so Shot 2 (from `(74, -104, 3.2)`) frames rich industrial detail!
    # =====================================================================
    rig_ind = LocalRig(var_cache, col, (82.0, -76.0, 0.14), yaw_deg=0.0, mat_overrides=ind_mats)
    rig_sal = LocalRig(var_cache, col, (82.0, -76.0, 0.14), yaw_deg=0.0, mat_overrides=sal_mats)
    rig_mk = LocalRig(var_cache, col, (82.0, -76.0, 0.14), yaw_deg=0.0, mat_overrides=ind_mats)

    # 1. `industrial_heavy` Armored Fuel & Cargo Service Bays hugging the East Trench Wall facing -X!
    for bi, ly in enumerate((-16.0, -12.0, -8.0, -4.0, 0.0, 4.0, 8.0, 12.0)):
        if bi in (1, 5):
            rig_ind.stamp("mk_int_bulkhead_frame__industrial_heavy", (2.8, ly, 0.0), rot_deg=(0, 0, -90.0))
        elif bi == 3:
            rig_sal.stamp("mk_armor_panel_4m__frontier_salvage", (2.8, ly, 0.0), rot_deg=(0, 0, -90.0))
        else:
            rig_ind.stamp("mk_armor_panel_4m__industrial_heavy", (2.8, ly, 0.0), rot_deg=(0, 0, -90.0))
        if bi in (0, 2, 4, 6):
            rig_ind.stamp("mk_maint_balcony_4m__industrial_heavy", (2.2, ly, 3.8), rot_deg=(0, 0, -90.0))
        if bi in (1, 4, 7):
            rig_ind.stamp("mk_floodlight_bank__industrial_heavy", (2.4, ly, 7.6), rot_deg=(0, 0, -110.0))

    # Overhead `industrial_heavy` Pipe-Manifold Warren Truss Gantry + `HANGAR BAY 01` Holo Sign!
    # Positioned at Y = -88..-84 (`ly = -12..-8`), cantilevered out from East Wall toward PAD 03!
    for tx in (-6.5, -2.5, 1.5):
        rig_ind.stamp("mk_warren_truss_4m__industrial_heavy", (tx, -12.0, 6.4), rot_deg=(0, 0, 0.0))
    rig_mk.stamp("mk_ibeam_column_4m", (-8.2, -12.0, 0.0), scale=(1.0, 1.0, 1.55))
    rig_mk.stamp("mk_holo_sign_housing", (-4.2, -12.7, 5.55), rot_deg=(0, 0, 0.0), scale=1.28)
    rig_ind.stamp("mk_comms_dish_assembly__industrial_heavy", (1.2, -12.0, 8.8), rot_deg=(0, 0, -135.0))

    # Foreground right-side industrial fuel skid, pipe bundles, switchgear & tactical deck console!
    rig_ind.stamp("mk_int_tactical_console__industrial_heavy", (-3.5, -18.5, 0.0), rot_deg=(0, 0, -148.0))
    rig_mk.stamp("mk_pipe_bundle_4m", (-1.5, -17.5, 0.0), rot_deg=(0, 0, 90.0))
    rig_mk.stamp("mk_pipe_bundle_4m", (-1.5, -13.5, 0.0), rot_deg=(0, 0, 90.0))
    rig_mk.stamp("mk_switchgear_box", (0.8, -19.5, 0.0), rot_deg=(0, 0, -90.0))
    rig_mk.stamp("mk_cryo_sphere_cluster", (0.2, -4.5, 0.0), rot_deg=(0, 0, -90.0), scale=1.15)
    rig_sal.stamp("mk_ballistic_window_4m__frontier_salvage", (2.6, -20.0, 0.4), rot_deg=(0, 0, -90.0))

    # Deck grate trenches, safety rails, strobe bollards & taxiway strips flanking PAD 03!
    for ly in range(-20, 16, 4):
        rig_mk.stamp("mk_int_grate_trench_4m", (-4.6, float(ly), 0.02), rot_deg=(0, 0, 90.0))
        rig_mk.stamp("mk_safety_rail_4m", (-2.2, float(ly), 0.0), rot_deg=(0, 0, 90.0))
        if ly % 8 == 0:
            rig_mk.stamp("mk_deck_strobe_bollard", (-7.0, float(ly), 0.02))
    for tx, ty, rot in ((-14.0, -22.0, -12.0), (-16.0, -14.0, -24.0), (-18.0, -6.0, -34.0)):
        rig_mk.stamp("mk_taxiway_guide_strip", (tx, ty, 0.04), rot_deg=(0, 0, rot))

    # =====================================================================
    # B. NAVIGABLE BRUTALIST CORPORATE TRANSIT HALL INTERIOR (`Shot 3!`)
    # Grounded cleanly on `HALL_ORIGIN` (`Z = 0.20 m` floor, `Z = 6.92 m` mezzanine)!
    # =====================================================================
    rig_hi = LocalRig(var_cache, col, HALL_ORIGIN, yaw_deg=HALL_YAW_DEG, mat_overrides=ind_mats)
    rig_hs = LocalRig(var_cache, col, HALL_ORIGIN, yaw_deg=HALL_YAW_DEG, mat_overrides=sal_mats)
    rig_hmk = LocalRig(var_cache, col, HALL_ORIGIN, yaw_deg=HALL_YAW_DEG, mat_overrides=ind_mats)

    # 1. Foreground & Midground `industrial_heavy` Customs / Flight-Control Consoles + Chairs!
    # Positioned prominently in the Shot 3 foreground & midground without blocking the panoramic vista!
    rig_hi.stamp("mk_int_tactical_console__industrial_heavy", (-11.2, -2.4, 0.0), rot_deg=(0, 0, -48.0))
    rig_hmk.stamp("mk_int_ergo_chair", (-12.4, -3.1, 0.0), rot_deg=(0, 0, 132.0))
    rig_hi.stamp("mk_int_tactical_console__industrial_heavy", (-15.0, -1.2, 0.0), rot_deg=(0, 0, -32.0))
    rig_hmk.stamp("mk_int_ergo_chair", (-16.1, -2.1, 0.0), rot_deg=(0, 0, 148.0))

    # Right-of-center Customs & Cargo Manifest Checkpoint Desk (`(-3.2, -0.6)` & `(+6.4, -0.8)`)
    rig_hi.stamp("mk_int_tactical_console__industrial_heavy", (-3.2, -0.6, 0.0), rot_deg=(0, 0, -54.0))
    rig_hmk.stamp("mk_int_ergo_chair", (-2.1, -1.5, 0.0), rot_deg=(0, 0, 126.0))
    rig_hi.stamp("mk_int_tactical_console__industrial_heavy", (6.8, -0.6, 0.0), rot_deg=(0, 0, 40.0))
    rig_hmk.stamp("mk_int_ergo_chair", (7.8, -1.5, 0.0), rot_deg=(0, 0, -140.0))

    # 2. Industrial Bulkhead Frames, Wall Cabinets, Switchgear & Pipe Runs along West & East interior flanks
    for ly in (-3.0, 3.0):
        rig_hi.stamp("mk_int_bulkhead_frame__industrial_heavy", (-20.4, ly, 0.0), rot_deg=(0, 0, 90.0))
        rig_hi.stamp("mk_int_bulkhead_frame__industrial_heavy", ( 20.4, ly, 0.0), rot_deg=(0, 0, -90.0))
    rig_hmk.stamp("mk_int_wall_cabinet", (-20.5, 7.2, 0.0), rot_deg=(0, 0, 90.0))
    rig_hmk.stamp("mk_switchgear_box", (20.4, 7.2, 0.0), rot_deg=(0, 0, -90.0))
    rig_hmk.stamp("mk_pipe_bundle_4m", (-19.8, -7.8, 0.0), rot_deg=(0, 0, 0.0))
    rig_hmk.stamp("mk_pipe_bundle_4m", ( 19.8, -7.8, 0.0), rot_deg=(0, 0, 0.0))
    rig_hs.stamp("mk_armor_panel_4m__frontier_salvage", (20.6, -7.5, 0.0), rot_deg=(0, 0, -90.0))

    # 3. Elevated Catwalk Mezzanine (`Z = 6.92 m`) Floodlight Banks, Pipe Manifolds & Inspection Consoles!
    for my in (-3.5, 2.5, 6.2):
        rig_hi.stamp("mk_floodlight_bank__industrial_heavy", (-18.2, my, 6.92), rot_deg=(0, 0, 62.0))
        rig_hi.stamp("mk_floodlight_bank__industrial_heavy", ( 18.2, my, 6.92), rot_deg=(0, 0, -62.0))
    rig_hi.stamp("mk_int_tactical_console__industrial_heavy", (-18.8, 4.4, 6.92), rot_deg=(0, 0, -78.0))
    rig_hi.stamp("mk_int_tactical_console__industrial_heavy", ( 18.8, 4.4, 6.92), rot_deg=(0, 0,  78.0))
    rig_hmk.stamp("mk_holo_sign_housing", (0.0, -6.5, 11.4), rot_deg=(0, 0, 180.0), scale=1.35)

    # 4. Hanging Industrial Pendant Cage Lamps suspended cleanly from the elevated mezzanine & side bays
    for lx in (-13.0, -6.5, 6.5, 13.0):
        rig_hmk.stamp("mk_pendant_cage_lamp", (lx, -7.8, 6.45), scale=1.15)
        rig_hmk.stamp("mk_pendant_cage_lamp", (lx,  7.4, 13.2), scale=1.25)

    return {
        "variant_instances": rig_ind.count + rig_sal.count + rig_hi.count + rig_hs.count,
        "micro_instances": rig_mk.count + rig_hmk.count,
    }


# ---------------------------------------------------------------------------
# Master 1.2 km Corporate Foundry Megacity Composer (ONE Cohesive Civilization!)
# ---------------------------------------------------------------------------
def compose_megacity_industrial_v1(
    scene: bpy.types.Scene,
    indc_cache: dict[str, bpy.types.Mesh],
    var_cache: dict[str, bpy.types.Mesh],
    var_mats: dict[str, dict[str, bpy.types.Material]],
    wyvern: WyvernFoundryLoader,
    indc_mats: dict[str, bpy.types.Material],
    theme: str = "smog_dusk",
) -> dict[str, Any]:
    """Composes the entire 1.2 km Corporate Foundry Metropolis + Spaceport Trench + Transit Hall."""
    col = bpy.data.collections.new(f"MegacityIndustrialV1_{theme}")
    scene.collection.children.link(col)

    build_foundry_environment(col, theme=theme)
    indc_objs: list[bpy.types.Object] = []

    def place_indc(mod_id: str, loc, rot_deg=(0, 0, 0), scale=1.0, name=None):
        o = indc.stamp_indc(indc_cache, mod_id, loc=loc, rot_deg=rot_deg, scale=scale,
                            collection=col, mat_overrides=indc_mats, name=name)
        indc_objs.append(o)
        return o

    # =====================================================================
    # 1. UNIFIED SPACEPORT TRENCH, HARBOR SEAWALLS & HEAVY TRANSIT VIADUCT
    # =====================================================================
    # ONE Unified 180 m x 96 m Heavy Industrial Spaceport Landing Trench (PAD 01/02/03 at Y = -76..-78 m!)
    place_indc("indc_unified_spaceport_trench_180m", (0.0, -64.0, 0.0), name="HeroUnifiedSpaceportTrench180m")

    # Navigable 44 m x 24 m x 22 m Brutalist Corporate Transit Hall anchoring the SW Trench Pier!
    place_indc("indc_brutalist_transit_hall_interior_44m", HALL_ORIGIN, rot_deg=(0, 0, HALL_YAW_DEG),
               name="HeroBrutalistTransitHall44m")

    # Continuous Colossal Battered Slag-Harbor Blast Seawalls wrapping the waterfront peninsula!
    for sx in (-384.0, -320.0, -256.0, -192.0, -128.0, 128.0, 192.0, 256.0, 320.0, 384.0):
        place_indc("indc_perimeter_blast_seawall_64m", (sx, -56.0, 0.0), name=f"Seawall_S_{int(sx)}")
    for sy in (8.0, 72.0, 136.0, 200.0, 264.0, 328.0, 392.0, 456.0, 520.0):
        place_indc("indc_perimeter_blast_seawall_64m", (-416.0, sy, 0.0), rot_deg=(0, 0, -90.0), name=f"Seawall_W_{int(sy)}")
        place_indc("indc_perimeter_blast_seawall_64m", ( 416.0, sy, 0.0), rot_deg=(0, 0,  90.0), name=f"Seawall_E_{int(sy)}")

    # Sweeping 768 m Elevated Heavy Freight & Commuter Maglev Viaduct along Y = +18 m (Z = 22 m clear!)
    for vx in (-352.0, -288.0, -224.0, -160.0, -96.0, -32.0, 32.0, 96.0, 160.0, 224.0, 288.0, 352.0):
        place_indc("indc_heavy_transit_viaduct_64m", (vx, 18.0, 0.0), name=f"HeavyViaduct_{int(vx)}")

    # =====================================================================
    # 2. TIER A — THE ONE COLOSSAL 460 m CORPORATE MEGA-PYRAMID & HERO TOWERS
    # =====================================================================
    # THE ONE AND ONLY 210 m x 210 m x 460 m Lorville-CBD Obsidian & Bronze Mega-Pyramid!
    place_indc("indc_cbd_megapyramid_460m", (32.0, 410.0, 0.0), rot_deg=(0, 0, -6.0),
               name="HeroCBDMegaPyramid460m")

    # Monumental 310 m Asymmetrical Split-Foundry Tower flanking West side of Central Avenue!
    place_indc("indc_split_foundry_tower_310m", (-152.0, 262.0, 0.0), rot_deg=(0, 0, 14.0),
               name="WestSplitFoundryTower310m")

    # Brutalist 240 m Twin-Cowl Thermal Exhaust Spire flanking East midground!
    place_indc("indc_exhaust_spire_tower_240m", (176.0, 238.0, 0.0), rot_deg=(0, 0, -18.0),
               name="EastExhaustSpireTower240m")

    # =====================================================================
    # 3. TIER B — DISTINCT CORPORATE WINGS, CUSTOMS HALL & WORKERS' BLOCKS
    # (Clean unobstructed Central Transit Canyon X in [-65, +95] so Shots 2 & 3 see the Mega-Pyramid!)
    # =====================================================================
    # Sweeping 150 m Canted Dark-Slate & Bronze Corporate HQ framing East of the Spaceport Trench!
    place_indc("indc_battered_wing_monolith_150m", (166.0, 96.0, 0.0), rot_deg=(0, 0, -34.0),
               name="EastBatteredWingHQ150m")

    # Unified Double-Wide 110 m Trade & Freight Ministry Customs Hall anchoring West of Central Avenue!
    place_indc("indc_double_wide_customs_hall_80m", (-132.0, 102.0, 0.0), rot_deg=(0, 0, 10.0),
               name="WestDoubleWideCustomsHall80m")

    # Gritty Terraced Workers' Residential Blocks on East & West industrial waterfront quarters
    place_indc("indc_stepped_workers_block_96m", (272.0, 42.0, 0.0), rot_deg=(0, 0, -14.0),
               name="EastWaterfrontWorkersBlock96m")
    place_indc("indc_stepped_workers_block_96m", (-268.0, 44.0, 0.0), rot_deg=(0, 0, 100.0),
               scale=(0.94, 0.88, 0.88), name="WestWaterfrontWorkersBlock")

    # Deep 1.2 km Industrial Skyline Perimeter Wings (distinct rotation & proportion — ZERO awkward twins!)
    place_indc("indc_battered_wing_monolith_150m", (-258.0, 178.0, 0.0), rot_deg=(0, 0, 56.0),
               scale=(0.96, 1.06, 1.18), name="WestMidCorporateWing")
    place_indc("indc_exhaust_spire_tower_240m", (-318.0, 368.0, 0.0), rot_deg=(0, 0, 72.0),
               scale=(1.08, 0.94, 1.12), name="FarWestRefinerySpire")
    place_indc("indc_split_foundry_tower_310m", (306.0, 386.0, 0.0), rot_deg=(0, 0, -82.0),
               scale=(0.86, 0.92, 0.84), name="FarEastFoundryComplex")
    place_indc("indc_double_wide_customs_hall_80m", (322.0, 168.0, 0.0), rot_deg=(0, 0, -84.0),
               scale=(0.88, 0.90, 0.92), name="EastFreightMinistryAnnex")
    place_indc("indc_stepped_workers_block_96m", (-192.0, 462.0, 0.0), rot_deg=(0, 0, 20.0),
               scale=(1.22, 1.12, 1.42), name="FarNorthWestIndustrialSector")
    place_indc("indc_stepped_workers_block_96m", (228.0, 530.0, 0.0), rot_deg=(0, 0, -24.0),
               scale=(1.26, 1.16, 1.48), name="FarNorthEastIndustrialSector")

    # =====================================================================
    # 4. REAL SCULPTED WYVERN V4.5s (3 DOCKED ON DEPLOYED GEAR + 1 BANKING!)
    # =====================================================================
    # PAD 01 West — Parked outside the Transit Hall panoramic glass (Shot 3 Hero!)
    wyvern.place(col, (-54.0, -76.0, 0.18), yaw_deg=34.0, scale=1.0, gear_deployed=True, label="Wyvern_Pad01_Window")
    # PAD 02 Center — Anchoring the unified multi-pad trench (Shots 1 & 4!)
    wyvern.place(col, (  0.0, -78.0, 0.18), yaw_deg=-22.0, scale=1.0, gear_deployed=True, label="Wyvern_Pad02_Center")
    # PAD 03 East — Low-angle Spaceport Trench Hero (Shot 2!)
    wyvern.place(col, ( 56.0, -76.0, 0.18), yaw_deg=-134.0, scale=1.0, gear_deployed=True, label="Wyvern_Pad03_TrenchHero")
    # Banking Flying Wyvern V4.5 streaking across the smog-lit sky (Shots 1 & 4!)
    wyvern.place(col, (-104.0, -162.0, 72.0), yaw_deg=38.0, pitch_deg=-6.0, roll_deg=-18.0,
                 scale=1.0, gear_deployed=False, label="Wyvern_BankingFlight")

    # =====================================================================
    # 5. TIER C CONCENTRATED 20% `industrial_heavy` + `frontier_salvage` DRESSING
    # =====================================================================
    tier_c = build_tier_c_industrial_dressing(col, var_cache, var_mats)

    return {
        "collection": col,
        "indc_instances": len(indc_objs),
        **tier_c,
    }


# ---------------------------------------------------------------------------
# Cycles OptiX GPU Configuration & Atmospheric Smog Dusk / Blade Runner Night Worlds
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
    scene.render.image_settings.quality = 95
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    return info


def set_camera(scene: bpy.types.Scene, eye, target, lens: float = 22.0) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("INDC_Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.15
    cam_data.clip_end = 9000.0
    cam_obj = bpy.data.objects.new("INDC_Cam", cam_data)
    cam_obj.location = Vector(eye)
    cam_obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


def add_light(col, name, ltype, loc, energy, color=(1, 1, 1), size=1.0, spot_deg=70.0, angle_deg=1.0):
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy = energy
    ld.color = color
    if ltype == "POINT":
        ld.shadow_soft_size = size
    elif ltype == "SPOT":
        ld.shadow_soft_size = size
        ld.spot_size = math.radians(spot_deg)
        ld.spot_blend = 0.55
    elif ltype == "AREA":
        ld.size = size
    elif ltype == "SUN":
        ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    lo.location = Vector(loc)
    col.objects.link(lo)
    return lo


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def set_foundry_sky_world(
    scene: bpy.types.Scene,
    horizon_col: tuple[float, float, float],
    mid_col: tuple[float, float, float],
    zenith_col: tuple[float, float, float],
    ground_col: tuple[float, float, float],
    strength: float = 0.78,
    cloud_opacity: float = 0.55,
    cloud_tint: tuple[float, float, float] = (0.94, 0.62, 0.34),
    mist_density: float = 0.0,
    mist_color: tuple[float, float, float] = (0.86, 0.54, 0.28),
) -> bpy.types.Object | None:
    world = bpy.data.worlds.new("INDC_World")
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

    mr = pbr._map_range(nt, sep.outputs["Z"], -0.18, 0.65, 0.0, 1.0)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*ground_col, 1.0)
    ramp.color_ramp.elements[1].position = 0.92
    ramp.color_ramp.elements[1].color = (*zenith_col, 1.0)
    e1 = ramp.color_ramp.elements.new(0.24)
    e1.color = (*horizon_col, 1.0)
    e2 = ramp.color_ramp.elements.new(0.54)
    e2.color = (*mid_col, 1.0)
    nt.links.new(mr, ramp.inputs["Fac"])
    sky_col = ramp.outputs["Color"]

    if cloud_opacity > 1e-3:
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(-18.0))
        mp.inputs["Scale"].default_value = (1.5, 4.2, 12.0)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 3.2
        ns.inputs["Detail"].default_value = 8.0
        ns.inputs["Roughness"].default_value = 0.62
        nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])

        cmask = pbr._map_range(nt, ns.outputs["Fac"], 0.44, 0.76, 0.0, cloud_opacity, interp="SMOOTHSTEP")
        h_lo = pbr._map_range(nt, sep.outputs["Z"], 0.02, 0.14, 0.0, 1.0, interp="SMOOTHSTEP")
        h_hi = pbr._map_range(nt, sep.outputs["Z"], 0.48, 0.74, 1.0, 0.0, interp="SMOOTHSTEP")
        cfac = pbr._math(nt, "MULTIPLY", cmask, pbr._math(nt, "MULTIPLY", h_lo, h_hi), use_clamp=True)
        sky_col = pbr._mix_rgba(nt, "MIX", cfac, sky_col, cloud_tint)

    nt.links.new(sky_col, bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    if mist_density > 1e-7:
        scene.cycles.volume_step_rate = 5.5
        scene.cycles.volume_max_steps = 20
        mat = bpy.data.materials.new("INDC_VolSmog")
        mat.use_nodes = True
        mnt = mat.node_tree
        mnt.nodes.clear()
        mout = mnt.nodes.new("ShaderNodeOutputMaterial")
        vol = mnt.nodes.new("ShaderNodeVolumeScatter")
        vol.inputs["Color"].default_value = (*mist_color, 1.0)
        vol.inputs["Density"].default_value = float(mist_density)
        vol.inputs["Anisotropy"].default_value = 0.68
        mnt.links.new(vol.outputs["Volume"], mout.inputs["Volume"])
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        mesh = bpy.data.meshes.new("INDC_VolSmogBox")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mat)
        vobj = bpy.data.objects.new("INDC_VolSmogBox", mesh)
        vobj.location = Vector((0.0, 320.0, 240.0))
        vobj.scale = Vector((3800.0, 3400.0, 1100.0))
        scene.collection.objects.link(vobj)
        return vobj
    return None


def setup_lighting_smog_dusk(scene: bpy.types.Scene, col: bpy.types.Collection) -> dict[str, Any]:
    """Lorville / Hurston Amber-Smog Golden-Dusk lighting (warm molten sunlight + cool dusky smog fill!)."""
    mist = set_foundry_sky_world(
        scene,
        horizon_col=(0.86, 0.44, 0.16),
        mid_col=(0.30, 0.24, 0.28),
        zenith_col=(0.065, 0.085, 0.145),
        ground_col=(0.14, 0.10, 0.08),
        strength=0.72,
        cloud_opacity=0.58,
        cloud_tint=(0.98, 0.56, 0.24),
        mist_density=0.00020,
        mist_color=(0.88, 0.50, 0.22),
    )
    # Low golden-amber Lorville dusk sun raking across the concrete & bronze monoliths!
    sun = add_light(col, "INDC_DuskSun", "SUN", (-420, -210, 148), energy=6.4, color=(1.00, 0.68, 0.34), angle_deg=1.4)
    aim(sun, (32.0, 260.0, 60.0))
    # Cool dusky slate-blue industrial sky fill for cinematic warm/cool Hurston contrast!
    fill = add_light(col, "INDC_DuskyFill", "SUN", (360, -180, 240), energy=1.35, color=(0.46, 0.62, 0.86), angle_deg=11.0)
    aim(fill, (0.0, 180.0, 40.0))

    # Subtle dockside fill spotlights highlighting PAD 03 Wyvern & East Trench (`visible_glossy=False`!)
    sp_trench = add_light(col, "INDC_TrenchFill", "SPOT", (68.0, -96.0, 14.0), energy=110000.0, color=(1.00, 0.72, 0.36), size=2.0, spot_deg=92.0)
    aim(sp_trench, (56.0, -74.0, 2.2))
    sp_trench.visible_glossy = False

    sp_wall = add_light(col, "INDC_TrenchWallGraze", "SPOT", (64.0, -92.0, 6.0), energy=85000.0, color=(1.00, 0.60, 0.22), size=1.8, spot_deg=85.0)
    aim(sp_wall, (86.0, -76.0, 12.0))
    sp_wall.visible_glossy = False

    # Warm ambient pad beacon pool on PAD 01 so the Wyvern outside Shot 3's window gleams crisply!
    sp_pad1 = add_light(col, "INDC_Pad01Key", "SPOT", (-40.0, -92.0, 16.0), energy=140000.0, color=(1.00, 0.74, 0.38), size=2.2, spot_deg=82.0)
    aim(sp_pad1, (-54.0, -76.0, 2.5))
    sp_pad1.visible_glossy = False

    # --- TRANSIT HALL INTERIOR VOLUMETRIC DUST SHAFTS & ARCHITECTURAL LIGHTING (Shot 3!) ---
    # Delicate dusty air volume (Density=0.0014 -> razor-sharp dark concrete & bronze contrast + subtle golden shafts!)
    hall_rig = LocalRig({}, col, HALL_ORIGIN, yaw_deg=HALL_YAW_DEG)

    dust_mat = bpy.data.materials.new("INDC_HallDustVol")
    dust_mat.use_nodes = True
    dnt = dust_mat.node_tree
    dnt.nodes.clear()
    dout = dnt.nodes.new("ShaderNodeOutputMaterial")
    dvol = dnt.nodes.new("ShaderNodeVolumeScatter")
    dvol.inputs["Color"].default_value = (1.00, 0.62, 0.24, 1.0)
    dvol.inputs["Density"].default_value = 0.0014
    dvol.inputs["Anisotropy"].default_value = 0.78
    dnt.links.new(dvol.outputs["Volume"], dout.inputs["Volume"])
    bm_d = bmesh.new()
    bmesh.ops.create_cube(bm_d, size=1.0)
    dmesh = bpy.data.meshes.new("INDC_HallDustBox")
    bm_d.to_mesh(dmesh)
    bm_d.free()
    dmesh.materials.append(dust_mat)
    dust_obj = bpy.data.objects.new("INDC_HallDustBox", dmesh)
    dust_obj.location = Vector(hall_rig.to_world(0.0, 0.0, 10.6))
    dust_obj.rotation_euler = Euler((0.0, 0.0, math.radians(HALL_YAW_DEG)), "XYZ")
    dust_obj.scale = Vector((41.5, 21.5, 20.5))
    col.objects.link(dust_obj)
    dust_obj.hide_render = True  # Enabled ONLY during Shot 3 interior render!

    hall_lights: list[bpy.types.Object] = []
    # 3 crisp narrow diagonal molten-amber clerestory sun-shaft SPOT beams slicing across the vaulted ribs!
    for idx, (lx, tx) in enumerate(((-9.5, -5.0), (-1.5, 3.0), (7.5, 11.5))):
        sh = add_light(
            col, f"INDC_HallShaft_{idx}", "SPOT",
            hall_rig.to_world(lx, 5.2, 23.2),
            energy=290000.0, color=(1.00, 0.56, 0.16), size=0.65, spot_deg=19.0,
        )
        aim(sh, hall_rig.to_world(tx, -2.5, 0.0))
        sh.visible_glossy = False  # ZERO fake orb reflections on panoramic glass or basalt floor!
        sh.hide_render = True
        hall_lights.append(sh)

    # Moody warm-bronze & cool-slate architectural fills (`visible_glossy=False`, `visible_transmission=False`!)
    for idx, (lx, ly, lz, en, rgb, sz) in enumerate((
        (-13.5, -4.0,  4.2, 11000.0, (1.00, 0.60, 0.22), 2.4),
        ( -1.0,  0.5,  4.6, 12000.0, (1.00, 0.58, 0.20), 2.6),
        (  0.0, -5.5, 15.5, 22000.0, (0.50, 0.62, 0.84), 4.5),  # Cool industrial smoke vault fill for rib depth!
        (-11.5,  2.5,  3.2,  8500.0, (1.00, 0.54, 0.16), 1.6),  # Warm grazing rim on PRT-03 totem & customs desks
    )):
        fl = add_light(col, f"INDC_HallFill_{idx}", "POINT", hall_rig.to_world(lx, ly, lz), energy=en, color=rgb, size=sz)
        fl.visible_glossy = False
        fl.visible_transmission = False
        fl.hide_render = True
        hall_lights.append(fl)

    return {"mist": mist, "hall_dust": dust_obj, "hall_lights": hall_lights}


def setup_lighting_foundry_night(scene: bpy.types.Scene, col: bpy.types.Collection) -> bpy.types.Object | None:
    """Moody Blade Runner / Lorville Night lighting reflected in dark industrial harbor water (ZERO glossy orbs!)."""
    mist = set_foundry_sky_world(
        scene,
        horizon_col=(0.44, 0.18, 0.07),
        mid_col=(0.065, 0.052, 0.075),
        zenith_col=(0.010, 0.014, 0.028),
        ground_col=(0.008, 0.006, 0.006),
        strength=0.44,
        cloud_opacity=0.44,
        cloud_tint=(0.68, 0.30, 0.12),
        mist_density=0.00024,
        mist_color=(0.56, 0.26, 0.10),
    )
    # Cool dusky moonlight rim + low distant industrial smelter horizon glow!
    moon = add_light(col, "INDC_NightCool", "SUN", (320, -260, 165), energy=1.35, color=(0.42, 0.58, 0.86), angle_deg=3.5)
    aim(moon, (20.0, 220.0, 80.0))
    smelt = add_light(col, "INDC_SmelterHorizon", "SUN", (-380, -140, 56), energy=2.1, color=(1.00, 0.44, 0.12), angle_deg=3.2)
    aim(smelt, (32.0, 260.0, 60.0))

    # Dramatic molten-amber & furnace-orange urban uplight pools (ALL `visible_glossy=False` & `visible_transmission=False`!)
    for idx, (lx, ly, lz, en, rgb, sz) in enumerate((
        (  0.0, -78.0, 16.0, 340000.0, (1.00, 0.54, 0.12),  6.0),
        (-54.0, -76.0, 14.0, 280000.0, (1.00, 0.48, 0.10),  5.0),
        ( 56.0, -76.0, 14.0, 280000.0, (1.00, 0.58, 0.16),  5.0),
        ( 32.0, 360.0,120.0,1400000.0, (1.00, 0.44, 0.08), 18.0),
        ( 32.0, 385.0,295.0,1100000.0, (1.00, 0.50, 0.10), 16.0),
        (-152.0,232.0,110.0, 620000.0, (1.00, 0.42, 0.08), 14.0),
        ( 176.0,210.0,115.0, 640000.0, (1.00, 0.36, 0.06), 14.0),
        ( 166.0, 66.0, 58.0, 380000.0, (1.00, 0.54, 0.14), 10.0),
        (-132.0, 68.0, 42.0, 360000.0, (1.00, 0.52, 0.12), 10.0),
        (-104.0,-162.0,68.0, 280000.0, (1.00, 0.52, 0.12),  4.0),
    )):
        tp = add_light(col, f"INDC_NightPool_{idx}", "POINT", (lx, ly, lz), energy=en, color=rgb, size=sz)
        tp.visible_glossy = False
        tp.visible_transmission = False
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
# Main 4-Shot Render Pipeline
# ---------------------------------------------------------------------------
def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render 4 Corporate Foundry Megacity v1 shots on NVIDIA L4 GPU.")
    parser.add_argument("--out-dir", default=OUT_DIR)
    parser.add_argument("--samples", type=int, default=96)
    parser.add_argument("--width", type=int, default=1600)
    parser.add_argument("--height", type=int, default=900)
    parser.add_argument("--shots", default="1,2,3,4", help="Comma-separated shot indices 1..4 to render.")
    parser.add_argument("--skip-export", action="store_true", help="Skip re-exporting GLBs during fast re-render tweaks.")
    args = parser.parse_args(argv)

    os.makedirs(args.out_dir, exist_ok=True)
    wanted = {int(s.strip()) for s in args.shots.split(",") if s.strip()}

    t_start = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    # 1. Build ALL 10 Corporate Foundry modules ONCE (exporting 10 GLBs + manifest JSON!)
    print("[preview_megacity_industrial_v1] Building 10-module Corporate Foundry kit + micro_kit_variants...", flush=True)
    indc_cache, mats_dusk, indc_manifest = indc.build_indc_kit_cache(
        theme="smog_dusk", export_dir=(None if args.skip_export else args.out_dir), verbose=True,
    )
    mats_night = indc.build_indc_materials("foundry_night")

    extra_mk_ids = [
        "mk_ibeam_column_4m", "mk_holo_sign_housing", "mk_safety_rail_4m",
        "mk_int_grate_trench_4m", "mk_deck_strobe_bollard", "mk_taxiway_guide_strip",
        "mk_pipe_bundle_4m", "mk_switchgear_box", "mk_cryo_sphere_cluster",
        "mk_int_ergo_chair", "mk_int_wall_cabinet", "mk_pendant_cage_lamp",
    ]
    var_cache, var_mats, var_manifest = mkv.build_variant_kit_cache(
        export_dir=None, include_bases=True, extra_base_ids=extra_mk_ids, verbose=False,
    )
    print(
        f"[preview_megacity_industrial_v1] Cached {indc_manifest['module_count']} indc modules "
        f"({indc_manifest['total_unique_tris']:,d} tris) + {var_manifest['variant_count']} micro_kit_variants "
        f"({var_manifest['total_variant_tris']:,d} tris)",
        flush=True,
    )

    wyvern = WyvernFoundryLoader()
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
        print(f"[preview_megacity_industrial_v1] Rendered shot {shot_idx} -> {filename} in {dt:.1f}s", flush=True)
        bpy.data.objects.remove(cam, do_unlink=True)

    # =========================================================================
    # PASS A — AMBER-SMOG GOLDEN DUSK (Shots 1, 2 & 3!)
    # =========================================================================
    if wanted & {1, 2, 3}:
        clear_scene_keep_caches(scene)
        configure_cycles(scene, width=args.width, height=args.height, samples=args.samples, exposure=0.10)
        city_dusk = compose_megacity_industrial_v1(scene, indc_cache, var_cache, var_mats, wyvern, mats_dusk, theme="smog_dusk")
        l_dusk = setup_lighting_smog_dusk(scene, city_dusk["collection"])
        mist_dusk = l_dusk["mist"]
        hall_dust = l_dusk["hall_dust"]
        hall_lights = l_dusk["hall_lights"]

        if 1 in wanted:
            # Shot 1: Epic Amber-Smog Golden-Dusk Wide Aerial Skyline Vista (Full Spaceport Trench + 460m Pyramid!)
            _render_shot(
                1, "indc_1_lorville_smog_dusk_skyline.jpg",
                eye=(-198.0, -508.0, 168.0),
                target=(20.0, 215.0, 168.0),
                lens=21.0, exposure=0.14, mist_obj=mist_dusk, hide_mist=False,
            )

        if 2 in wanted:
            # Shot 2: Dramatic Low-Angle Spaceport Trench Scale Proof beside Wyvern V4.5 & East Blast Wall!
            _render_shot(
                2, "indc_2_spaceport_trench_wyvern_scale.jpg",
                eye=(74.0, -104.0, 3.2),
                target=(38.0, 180.0, 114.0),
                lens=18.0, exposure=0.22, mist_obj=mist_dusk, hide_mist=False,
            )

        if 3 in wanted:
            # Shot 3: Navigable 22 m Monumental Corporate Transit Hall Interior framing ribs, mezzanines,
            # PRT-03/LOG-09 monoliths, customs desks, Wyvern V4.5 & FULL 460 m Mega-Pyramid through clear glass!
            hall_dust.hide_render = False
            for hl in hall_lights:
                hl.hide_render = False
            hall_rig = LocalRig({}, city_dusk["collection"], HALL_ORIGIN, yaw_deg=HALL_YAW_DEG)
            eye_int = hall_rig.to_world(-16.5, -7.5, 3.0)
            tgt_int = hall_rig.to_world(-2.5, 12.0, 8.6)
            _render_shot(
                3, "indc_3_brutalist_transit_hall_interior.jpg",
                eye=eye_int,
                target=tgt_int,
                lens=18.0, exposure=0.18, mist_obj=mist_dusk, hide_mist=True,
            )
            hall_dust.hide_render = True
            for hl in hall_lights:
                hl.hide_render = True

    # =========================================================================
    # PASS B — MOODY BLADE RUNNER / LORVILLE NIGHT HARBOR VISTA (Shot 4!)
    # =========================================================================
    if 4 in wanted:
        clear_scene_keep_caches(scene)
        configure_cycles(scene, width=args.width, height=args.height, samples=args.samples, exposure=0.52)
        city_night = compose_megacity_industrial_v1(scene, indc_cache, var_cache, var_mats, wyvern, mats_night, theme="foundry_night")
        mist_night = setup_lighting_foundry_night(scene, city_night["collection"])

        # Shot 4: Moody Blade Runner / Lorville Night Vista reflected in dark industrial harbor water!
        _render_shot(
            4, "indc_4_blade_runner_night_foundry.jpg",
            eye=(-168.0, -470.0, 48.0),
            target=(22.0, 210.0, 158.0),
            lens=22.0, exposure=0.56, mist_obj=mist_night, hide_mist=False,
        )

    report = {
        "total_elapsed_s": round(time.time() - t_start, 2),
        "indc_module_count": indc_manifest["module_count"],
        "indc_unique_tris": indc_manifest["total_unique_tris"],
        "variant_unique_tris": var_manifest["total_variant_tris"],
        "wyvern_tris_with_gear": wyvern.total_tris,
        "wyvern_gear_tris": wyvern.gear_tris,
        "render_times_s": render_times,
    }
    rpath = os.path.join(args.out_dir, "indc_render_report.json")
    with open(rpath, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    print(f"[preview_megacity_industrial_v1] ALL DONE in {report['total_elapsed_s']:.1f}s! Report: {rpath}", flush=True)


if __name__ == "__main__":
    main()
