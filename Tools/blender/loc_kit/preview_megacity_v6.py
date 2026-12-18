"""SpaceGame Core Megacity v6 — New Babbage Ultimate PBR Showcase Composer & 4-Shot Cycles OptiX Renderer (`preview_megacity_v6.py`).

Composes ONE cohesive, bespoke hand-crafted New Babbage (`microTech`) alpine waterfront metropolis
implementing all 5 Permanent Manmade Design Laws (`Docs/MODULAR_GRAMMAR.md`), then renders 4
1600x900 96-sample Cycles OptiX GPU showcase frames into `SourceAssets/generated/loc_kit/megacity_v6/`:
  1. `mc6_1_new_babbage_hero_skyline.jpg`       — Signature High-Altitude New Babbage Composition
  2. `mc6_2_facade_pbr_and_starport_closeup.jpg` — Close-Up PBR Texture & Scale Proof Shot
  3. `mc6_3_grand_waterfront_panorama.jpg`      — Sweeping Wide Elevated Waterfront Panorama
  4. `mc6_4_alpine_twilight_skyline.jpg`        — Dramatic Blue-Hour Alpine Twilight Vista

Usage (ALWAYS run on live NVIDIA L4 GPU — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_megacity_v6.py \
      --sync-in SourceAssets/generated/ship_v4 \
      --sync-out SourceAssets/generated/loc_kit/megacity_v6 -- --samples 96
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

from loc_kit import megacity_v6_kit as mc6  # noqa: E402
from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_variants as mkv  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

OUT_DIR = mc6.MC6_OUT_DIR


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
# ZERO placeholder ships, ZERO diamond-plate `dark_metal`!
# ---------------------------------------------------------------------------
class WyvernV6Loader:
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
            nm = pbr.get_glass_material("MC6_WyvernGlass", tint=(0.14, 0.24, 0.34), roughness=0.05, ior=1.52)
        elif "engine" in ml or "glow" in ml:
            nm = pbr.get_emissive_material("MC6_WyvernEngine", (0.14, 0.92, 1.00), strength=14.0)
        elif "light_red" in ml:
            nm = pbr.get_emissive_material("MC6_WyvernRed", (1.00, 0.14, 0.08), strength=10.0)
        elif "light_green" in ml:
            nm = pbr.get_emissive_material("MC6_WyvernGreen", (0.14, 0.96, 0.45), strength=9.0)
        elif "light" in ml or "screen" in ml or "display" in ml:
            nm = pbr.get_emissive_material("MC6_WyvernLight", (0.90, 0.96, 1.00), strength=6.5)
        elif "hazard" in ml:
            nm = pbr.get_layered_material("MC6_WyvernHazard", "painted_steel", tint=(0.94, 0.62, 0.10), climate="none", wealth=0.88, wear=0.18, metallic_override=0.18)
        elif "accent" in ml:
            nm = pbr.get_layered_material("MC6_WyvernAccent", "painted_steel", tint=(0.16, 0.38, 0.62), climate="none", wealth=0.90, wear=0.14, metallic_override=0.42)
        elif "chrome" in ml or "piston" in ml:
            nm = pbr.get_layered_material("MC6_WyvernChrome", "brushed_titanium", tint=(0.88, 0.91, 0.95), climate="none", wealth=0.96, wear=0.06, rough_bias=-0.26, metallic_override=0.95)
        elif "hull_primary" in ml or "hull_trim" in ml:
            nm = pbr.get_layered_material("MC6_WyvernHullPri", "brushed_titanium", tint=(0.88, 0.92, 0.96), climate="none", wealth=0.92, wear=0.14, rough_bias=-0.08, metallic_override=0.58)
        elif "hull_secondary" in ml or "metal_bare" in ml or "strut" in ml or "gear" in ml:
            nm = pbr.get_layered_material("MC6_WyvernHullSec", "brushed_titanium", tint=(0.40, 0.48, 0.58), climate="none", wealth=0.88, wear=0.20, metallic_override=0.84)
        else:
            # Smooth brushed titanium dark gunmetal (NEVER diamond-plate `dark_metal`!)
            nm = pbr.get_layered_material("MC6_WyvernDarkArmor", "brushed_titanium", tint=(0.15, 0.19, 0.25), climate="none", wealth=0.84, wear=0.24, metallic_override=0.84)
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
            print(f"[preview_megacity_v6] WARNING: {hull_path} not found!", flush=True)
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

        # Compute exact bounding box for grounded (hull + deployed gear) & flight (hull only)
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
            f"[preview_megacity_v6] Loaded Wyvern V4.5 + {loaded_gear}/5 deployed gear GLBs: "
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
# Environment: Dark Fjord Water, Frosted Peninsula Deck & Craggy Alpine Range
# ---------------------------------------------------------------------------
def build_alpine_environment(col: bpy.types.Collection, theme: str = "alpine_day") -> dict[str, bpy.types.Object]:
    """Builds dark fjord water (Z=-18m), snow-dusted peninsula urban plateau, and craggy snow-capped alpine peaks."""
    twilight = (theme == "alpine_twilight")
    objs: dict[str, bpy.types.Object] = {}

    # 1. Dark Reflective Arctic Fjord Water at Z = -18.0 m
    water_mat = bpy.data.materials.new(f"MC6_FjordWater_{theme}")
    water_mat.use_nodes = True
    nt = water_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.012, 0.032, 0.064, 1.0) if not twilight else (0.007, 0.018, 0.038, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.055 if twilight else 0.072
    bsdf.inputs["IOR"].default_value = 1.333
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.72)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 175.0
    n1.inputs["Detail"].default_value = 6.0
    n1.inputs["Roughness"].default_value = 0.54
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 520.0
    n2.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])

    mix_n = pbr._mix_float(nt, 0.34, n1.outputs["Fac"], n2.outputs["Fac"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.13 if twilight else 0.17
    bump.inputs["Distance"].default_value = 0.15
    nt.links.new(mix_n, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bm_w = bmesh.new()
    bmesh.ops.create_grid(bm_w, x_segments=12, y_segments=12, size=3200.0)
    wmesh = bpy.data.meshes.new(f"MC6_FjordOcean_{theme}")
    bm_w.to_mesh(wmesh)
    bm_w.free()
    wmesh.materials.append(water_mat)
    wobj = bpy.data.objects.new(f"MC6_FjordOcean_{theme}", wmesh)
    wobj.location = Vector((0.0, -240.0, -18.0))
    col.objects.link(wobj)
    objs["ocean"] = wobj

    # 2. Frosted Architectural Peninsula Urban Plateau (trimmed cleanly inside the harbor seawalls!)
    plaza_mat = mc6._make_arch_cladding_material(
        f"MC6_CivicPlateau_{theme}", "concrete_brutalist",
        tint=(0.66, 0.72, 0.80) if not twilight else (0.28, 0.35, 0.46),
        metallic=0.02, rough_lo=0.42, rough_hi=0.84, scan_scale=0.32,
        bump_strength=0.72, panel_scale=0.08, panel_seam_strength=0.58,
        panel_var=0.08, frost_amount=0.68 if not twilight else 0.50,
        grime_amount=0.26, wet_bias=-0.12 if twilight else 0.0,
    )
    bm_p = bmesh.new()
    bmesh.ops.create_cube(bm_p, size=1.0)
    pmesh = bpy.data.meshes.new(f"MC6_PeninsulaDeck_{theme}")
    bm_p.to_mesh(pmesh)
    bm_p.free()
    pmesh.materials.append(plaza_mat)
    pobj = bpy.data.objects.new(f"MC6_PeninsulaDeck_{theme}", pmesh)
    pobj.location = Vector((0.0, 274.0, -12.15))
    pobj.scale = Vector((750.0, 648.0, 24.0))
    col.objects.link(pobj)
    objs["plateau"] = pobj

    # Snow-lined Grand Central Transit Boulevard Spine running from Skyport toward Aspire Grand!
    blvd_mat = mc6._make_arch_cladding_material(
        f"MC6_CentralBlvd_{theme}", "concrete_brutalist",
        tint=(0.24, 0.30, 0.38) if not twilight else (0.14, 0.18, 0.26),
        metallic=0.08, rough_lo=0.22, rough_hi=0.56, scan_scale=0.45,
        bump_strength=0.48, panel_scale=0.14, panel_seam_strength=0.52,
        panel_var=0.05, frost_amount=0.30, grime_amount=0.22, wet_bias=-0.18 if twilight else 0.0,
    )
    bm_b = bmesh.new()
    bmesh.ops.create_cube(bm_b, size=1.0)
    bmesh_m = bpy.data.meshes.new(f"MC6_Boulevard_{theme}")
    bm_b.to_mesh(bmesh_m)
    bm_b.free()
    bmesh_m.materials.append(blvd_mat)
    bobj = bpy.data.objects.new(f"MC6_Boulevard_{theme}", bmesh_m)
    bobj.location = Vector((28.0, 155.0, -0.04))
    bobj.rotation_euler = Euler((0.0, 0.0, math.radians(-10.0)), "XYZ")
    bobj.scale = Vector((58.0, 390.0, 0.25))
    col.objects.link(bobj)
    objs["boulevard"] = bobj

    # 3. Photorealistic Craggy Snow-Capped Alpine Mountain Range (sweeping glacial ridges + dark granite rock faces!)
    mtn_mat = pbr.get_layered_material(
        f"MC6_AlpinePeaks_{theme}", "cliff_rock",
        tint=(0.20, 0.26, 0.36) if not twilight else (0.07, 0.11, 0.19),
        climate="arctic", climate_amount=0.56 if not twilight else 0.40,
        wealth=0.68, wear=0.52, uv_scale=0.009, triplanar=True,
        rough_bias=0.14, bump_strength=1.35,
    )
    bm_m = bmesh.new()
    nx, ny = 180, 108
    xs = np.linspace(-3200.0, 3200.0, nx + 1)
    ys = np.linspace(120.0, 3100.0, ny + 1)

    def _ridged_alpine(x: float, y: float) -> float:
        # Multi-octave ridged glacial massif (craggy realistic ridges, ZERO spiky cones!)
        r1 = 1.0 - abs(math.sin(x * 0.00145 + y * 0.00055 + 0.7))
        r2 = 1.0 - abs(math.cos(x * 0.00290 - y * 0.00215 + 1.3))
        r3 = 1.0 - abs(math.sin(x * 0.00610 + y * 0.00520 - 0.5))
        r4 = 1.0 - abs(math.cos(x * 0.01350 - y * 0.01180 + 2.1))
        r5 = 1.0 - abs(math.sin(x * 0.02700 + y * 0.02350))
        val = 0.42 * (r1 ** 1.35) + 0.30 * (r2 ** 1.45) + 0.16 * (r3 ** 1.50) + 0.08 * (r4 ** 1.60) + 0.04 * r5
        return val

    grid = []
    for x in xs:
        row = []
        for y in ys:
            # Keep the city peninsula footprint (|x| < 580, y < 640) cleanly underwater/below plateau!
            # Curve natural alpine headlands gently forward on the far left (x < -720) & far right (x > 780)
            # so sunlit snow peaks frame the far left of `mc6_1` exactly like New Babbage!
            dist_back = max(0.0, y - 620.0)
            dist_left = max(0.0, (-x - 680.0)) if y > 220.0 else 0.0
            dist_right = max(0.0, (x - 760.0)) if y > 280.0 else 0.0
            eff_d = max(dist_back, dist_left * 0.72, dist_right * 0.65)
            ramp = min(1.0, eff_d / 560.0)
            ramp = ramp * ramp * (3.0 - 2.0 * ramp)

            ridge = _ridged_alpine(float(x), float(y))
            # Graceful valley saddle behind the central 420m spire so Aspire owns the crisp blue sky!
            center_dip = 0.54 + 0.46 * min(1.0, abs(float(x) - 60.0) / 1050.0)
            h = (440.0 * (eff_d / 1650.0) ** 0.78) * ridge * center_dip
            z = -28.0 + ramp * (34.0 + h)
            row.append(bm_m.verts.new(Vector((float(x), float(y), float(z)))))
        grid.append(row)
    for ix in range(nx):
        for iy in range(ny):
            try:
                bm_m.faces.new([grid[ix][iy], grid[ix + 1][iy], grid[ix + 1][iy + 1], grid[ix][iy + 1]])
            except ValueError:
                pass
    bmesh.ops.recalc_face_normals(bm_m, faces=bm_m.faces)
    mmesh = bpy.data.meshes.new(f"MC6_AlpineRange_{theme}")
    bm_m.to_mesh(mmesh)
    bm_m.free()
    mmesh.polygons.foreach_set("use_smooth", [True] * len(mmesh.polygons))
    mmesh.materials.append(mtn_mat)
    mobj = bpy.data.objects.new(f"MC6_AlpineRange_{theme}", mmesh)
    col.objects.link(mobj)
    objs["mountains"] = mobj

    # 4. Subtle Translucent Alpine Valley Mist Sheet drifting over distant foothills (aerial depth!)
    mist_mat = bpy.data.materials.new(f"MC6_AlpineMist_{theme}")
    mist_mat.use_nodes = True
    mnt = mist_mat.node_tree
    mnt.nodes.clear()
    mout = mnt.nodes.new("ShaderNodeOutputMaterial")
    tr = mnt.nodes.new("ShaderNodeBsdfTransparent")
    diff = mnt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (0.78, 0.89, 1.00, 1.0) if not twilight else (0.18, 0.30, 0.52, 1.0)
    tc2 = mnt.nodes.new("ShaderNodeTexCoord")
    ns = mnt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 3.6
    ns.inputs["Detail"].default_value = 5.0
    mnt.links.new(tc2.outputs["Generated"], ns.inputs["Vector"])
    mr = pbr._map_range(mnt, ns.outputs["Fac"], 0.32, 0.78, 0.0, 0.24 if not twilight else 0.16)
    mix_s = mnt.nodes.new("ShaderNodeMixShader")
    mnt.links.new(mr, mix_s.inputs["Fac"])
    mnt.links.new(tr.outputs["BSDF"], mix_s.inputs[1])
    mnt.links.new(diff.outputs["BSDF"], mix_s.inputs[2])
    mnt.links.new(mix_s.outputs["Shader"], mout.inputs["Surface"])

    bm_ms = bmesh.new()
    bmesh.ops.create_grid(bm_ms, x_segments=4, y_segments=4, size=1.0)
    msmesh = bpy.data.meshes.new(f"MC6_ValleyMist_{theme}")
    bm_ms.to_mesh(msmesh)
    bm_ms.free()
    msmesh.materials.append(mist_mat)
    msobj = bpy.data.objects.new(f"MC6_ValleyMist_{theme}", msmesh)
    msobj.location = Vector((-120.0, 680.0, 48.0))
    msobj.scale = Vector((3200.0, 960.0, 1.0))
    col.objects.link(msobj)
    objs["mist"] = msobj

    return objs


# ---------------------------------------------------------------------------
# Tier C Concentrated 20% Human/Ship-Scale `micro_kit` + `micro_kit_variants`
# Positioned right on the Unified Wide Waterfront Apron beside PAD 03 East (mc6_2!)
# ---------------------------------------------------------------------------
def build_tier_c_skyport_promenade(
    col: bpy.types.Collection,
    var_cache: dict[str, bpy.types.Mesh],
    mk_cache: dict[str, bpy.types.Mesh],
    var_mats: dict[str, dict[str, bpy.types.Material]],
) -> dict[str, int]:
    """Concentrates `core_luxury` + `industrial_heavy` `micro_kit_variants` & `micro_kit` on the
    Unified Wide Waterfront Transit Apron right beside `PAD 03` East (`(56, -78)`) for `mc6_2`!"""
    lux_mats = var_mats["core_luxury"]
    ind_mats = var_mats["industrial_heavy"]

    # Promenade boarding arcade positioned along the West flank of PAD 03 (`X = 24..36, Y = -86..-42`)
    # facing +X directly toward the docked Hero Wyvern V4.5 on PAD 03 (`(56, -78)`)!
    rig_lux = LocalRig(var_cache, col, (28.0, -68.0, 0.08), yaw_deg=0.0, mat_overrides=lux_mats)
    rig_ind = LocalRig(var_cache, col, (28.0, -68.0, 0.08), yaw_deg=0.0, mat_overrides=ind_mats)
    rig_mk = LocalRig(mk_cache, col, (28.0, -68.0, 0.08), yaw_deg=0.0, mat_overrides=lux_mats)

    # Raised dark-terrazzo boarding promenade curb plinth
    bm_pl = bmesh.new()
    bmesh.ops.create_cube(bm_pl, size=1.0)
    pl_mesh = bpy.data.meshes.new("MC6_EastPromPlinth")
    bm_pl.to_mesh(pl_mesh)
    bm_pl.free()
    pl_mesh.materials.append(lux_mats["mkv_dark_marble"])
    pl_obj = bpy.data.objects.new("MC6_EastPromPlinth", pl_mesh)
    pl_obj.location = Vector((26.5, -68.0, 0.22))
    pl_obj.scale = Vector((11.0, 48.0, 0.28))
    col.objects.link(pl_obj)

    # 1. `core_luxury` 2-Storey Starport Boarding Terminal Arcade facing +X onto PAD 03 Wyvern!
    for bi, ly in enumerate((-16.0, -12.0, -8.0, -4.0, 0.0, 4.0, 8.0, 12.0)):
        if bi in (2, 6):
            rig_lux.stamp("mk_int_bulkhead_frame__core_luxury", (-1.5, ly, 0.28), rot_deg=(0, 0, 90.0))
        elif bi % 2 == 0:
            rig_lux.stamp("mk_ballistic_window_4m__core_luxury", (-1.5, ly, 0.78), rot_deg=(0, 0, 90.0))
            rig_lux.stamp("mk_armor_panel_4m__core_luxury", (-1.9, ly, 0.28), rot_deg=(0, 0, 90.0), scale=(1.0, 0.4, 0.22))
        else:
            rig_lux.stamp("mk_armor_panel_4m__core_luxury", (-1.5, ly, 0.28), rot_deg=(0, 0, 90.0))
        rig_lux.stamp("mk_armor_panel_4m__core_luxury", (-1.5, ly, 3.88), rot_deg=(0, 0, 90.0))
        if bi in (1, 4, 7):
            rig_lux.stamp("mk_maint_balcony_4m__core_luxury", (-1.1, ly, 3.88), rot_deg=(0, 0, 90.0))

    bm_arc = bmesh.new()
    bmesh.ops.create_cube(bm_arc, size=1.0)
    arc_mesh = bpy.data.meshes.new("MC6_LuxArcadeCore")
    bm_arc.to_mesh(arc_mesh)
    bm_arc.free()
    arc_mesh.materials.append(lux_mats["mkv_white_ceramic"])
    arc_obj = bpy.data.objects.new("MC6_LuxArcadeCore", arc_mesh)
    arc_obj.location = Vector((23.8, -70.0, 3.85))
    arc_obj.scale = Vector((4.8, 32.0, 7.2))
    col.objects.link(arc_obj)
    # Sleek chamfered dark-slate roof cap over the boarding arcade so it looks architectural from aerial views too!
    bm_cap = bmesh.new()
    bmesh.ops.create_cube(bm_cap, size=1.0)
    cap_mesh = bpy.data.meshes.new("MC6_LuxArcadeRoofCap")
    bm_cap.to_mesh(cap_mesh)
    bm_cap.free()
    cap_mesh.materials.append(lux_mats["mkv_dark_marble"])
    cap_obj = bpy.data.objects.new("MC6_LuxArcadeRoofCap", cap_mesh)
    cap_obj.location = Vector((23.8, -70.0, 7.62))
    cap_obj.scale = Vector((5.4, 33.0, 0.45))
    col.objects.link(cap_obj)

    for ly in (-12.0, 0.0, 10.0):
        rig_lux.stamp("mk_comms_dish_assembly__core_luxury", (-3.5, ly, 7.82), rot_deg=(0, 0, 35.0))
        rig_lux.stamp("mk_floodlight_bank__core_luxury", (-1.2, ly + 2.0, 7.82), rot_deg=(0, 0, 68.0))

    # Overhead Shrouded Aero Truss (`core_luxury`) Boarding Gantry + Holo Sign
    for tx in (0.5, 4.5, 8.5):
        rig_lux.stamp("mk_warren_truss_4m__core_luxury", (tx, -6.0, 5.8), rot_deg=(0, 0, 0.0))
    rig_mk.stamp("mk_holo_sign_housing", (4.5, -6.7, 5.05), rot_deg=(0, 0, 0.0), scale=1.22)
    rig_mk.stamp("mk_ibeam_column_4m", (10.2, -6.0, 0.28), scale=(1.0, 1.0, 1.42))

    # 2. `industrial_heavy` Dockside Fuel & Cryo-Umbilical Service Bay right next to the Wyvern!
    for ly in (-22.0, -18.0):
        rig_ind.stamp("mk_armor_panel_4m__industrial_heavy", (-1.5, ly, 0.28), rot_deg=(0, 0, 90.0))
    rig_ind.stamp("mk_maint_balcony_4m__industrial_heavy", (-1.0, -20.0, 3.88), rot_deg=(0, 0, 90.0))
    for tx in (0.5, 4.5, 8.5):
        rig_ind.stamp("mk_warren_truss_4m__industrial_heavy", (tx, -20.0, 5.2), rot_deg=(0, 0, 0.0))
    rig_mk.stamp("mk_ibeam_column_4m", (10.2, -20.0, 0.28), scale=(1.0, 1.0, 1.32), mat_overrides=ind_mats)
    rig_ind.stamp("mk_floodlight_bank__industrial_heavy", (10.2, -20.4, 5.95), rot_deg=(0, 0, -45.0))
    rig_ind.stamp("mk_int_tactical_console__industrial_heavy", (8.2, -23.5, 0.28), rot_deg=(0, 0, 138.0))

    # Crisp Apron Safety Rails, Grate Trenches, Strobe Bollards & Taxiway Strips framing PAD 03!
    for ly in range(-22, 16, 4):
        rig_mk.stamp("mk_safety_rail_4m", (3.8, float(ly), 0.28), rot_deg=(0, 0, 90.0))
        rig_mk.stamp("mk_int_grate_trench_4m", (1.2, float(ly), 0.285), rot_deg=(0, 0, 90.0))
        if ly % 8 == 0:
            rig_mk.stamp("mk_deck_strobe_bollard", (4.6, float(ly), 0.14), rot_deg=(0, 0, 0.0))
    for tx, ty, rot in ((12.0, -22.0, 0.0), (14.0, -14.0, 18.0), (16.0, -6.0, 36.0)):
        rig_mk.stamp("mk_taxiway_guide_strip", (tx, ty, 0.10), rot_deg=(0, 0, rot))

    # 3. Bio-Dome Plaza Entrance Pavilions (`core_luxury`)
    rig_dome = LocalRig(var_cache, col, (236.0, -10.0, 0.0), yaw_deg=0.0, mat_overrides=lux_mats)
    for sx in (-16.0, -12.0, 12.0, 16.0):
        rig_dome.stamp("mk_armor_panel_4m__core_luxury", (sx, 0.0, 0.0), rot_deg=(0, 0, 0.0), scale=1.32)
        rig_dome.stamp("mk_ballistic_window_4m__core_luxury", (sx, 0.0, 4.7), rot_deg=(0, 0, 0.0), scale=1.32)
    for sx in (-14.0, 14.0):
        rig_dome.stamp("mk_comms_dish_assembly__core_luxury", (sx, 1.5, 8.4), rot_deg=(0, 0, 20.0), scale=1.22)

    return {
        "variant_instances": rig_lux.count + rig_ind.count + rig_dome.count,
        "micro_instances": rig_mk.count,
    }


# ---------------------------------------------------------------------------
# Master Bespoke New Babbage City Composer (ZERO Identical Duplicates!)
# ---------------------------------------------------------------------------
def compose_megacity_v6(
    scene: bpy.types.Scene,
    mc6_cache: dict[str, bpy.types.Mesh],
    var_cache: dict[str, bpy.types.Mesh],
    var_mats: dict[str, dict[str, bpy.types.Material]],
    wyvern: WyvernV6Loader,
    mc6_mats: dict[str, bpy.types.Material],
    theme: str = "alpine_day",
) -> dict[str, Any]:
    """Composes the entire bespoke hand-crafted New Babbage alpine peninsula city."""
    col = bpy.data.collections.new(f"MegacityV6_{theme}")
    scene.collection.children.link(col)

    build_alpine_environment(col, theme=theme)
    mc6_objs: list[bpy.types.Object] = []

    def place_mc6(mod_id: str, loc, rot_deg=(0, 0, 0), scale=1.0, name=None):
        o = mc6.stamp_mc6(mc6_cache, mod_id, loc=loc, rot_deg=rot_deg, scale=scale,
                          collection=col, mat_overrides=mc6_mats, name=name)
        mc6_objs.append(o)
        return o

    # =====================================================================
    # 1. UNIFIED WATERFRONT INFRASTRUCTURE (Law #2: One Wide Multi-Pad Apron!)
    # =====================================================================
    # ONE unified 188m x 96m waterfront starport transit apron (PAD 01/02/03 at Y=-78..-80!)
    place_mc6("mc6_unified_skyport_apron_180m", (0.0, -52.0, 0.0), name="HeroUnifiedSkyportApron")

    # Continuous battered alpine harbor seawall quays flanking the unified apron AND wrapping West/East peninsula edges!
    for sx in (-320.0, -256.0, -192.0, -128.0, 128.0, 192.0, 256.0, 320.0):
        place_mc6("mc6_harbor_seawall_quay_64m", (sx, -48.0, 0.0), name=f"Seawall_S_{int(sx)}")
    for sy in (16.0, 80.0, 144.0, 208.0, 272.0, 336.0, 400.0, 464.0):
        place_mc6("mc6_harbor_seawall_quay_64m", (-362.0, sy, 0.0), rot_deg=(0, 0, -90.0), name=f"Seawall_W_{int(sy)}")
        place_mc6("mc6_harbor_seawall_quay_64m", ( 362.0, sy, 0.0), rot_deg=(0, 0,  90.0), name=f"Seawall_E_{int(sy)}")

    # Sweeping 700m Elevated Maglev Viaduct Spine on sculptural Y-pylons (Y = -4m, Z = 20m clear!)
    for vx in (-320.0, -256.0, -192.0, -128.0, -64.0, 0.0, 64.0, 128.0, 192.0, 256.0, 320.0):
        place_mc6("mc6_elevated_maglev_viaduct_64m", (vx, -4.0, 0.0), name=f"MaglevViaduct_{int(vx)}")

    # =====================================================================
    # 2. TIER A — HAND-CRAFTED BESPOKE SKYLINE LANDMARKS (ZERO DUPLICATES!)
    # =====================================================================
    # THE ONE AND ONLY Iconic 420m Aspire-Grand White Loop-Arch Mega-Tower!
    place_mc6("mc6_aspire_loop_arch_420m", (78.0, 315.0, 0.0), rot_deg=(0, 0, -10.0), name="HeroAspireLoopArch420m")

    # THE ONE Sleek Dark Blue-Steel Curved Airfoil Blade Spire (right beside Aspire Grand!)
    place_mc6("mc6_airfoil_blade_310m", (-14.0, 245.0, 0.0), rot_deg=(0, 0, -12.0), name="HeroAirfoilBlade310m")

    # Distant Western Alpine Corporate Ziggurat Arcology (anchors far-west panorama & twilight without crowding mc6_1!)
    place_mc6("mc6_corporate_ziggurat_440m", (-320.0, 445.0, 0.0), rot_deg=(0, 0, 16.0),
              scale=(0.88, 0.88, 0.88), name="WestCorporateZiggurat440m")

    # =====================================================================
    # 3. TIER B — BESPOKE ADAPTED FOREGROUND & MID-RISE COMPOSITE BUILDINGS
    # =====================================================================
    # Foreground-Right New Babbage Hero + Close-Up `mc6_2` PBR Showcase Star!
    # Angled dynamically (-46 deg) so BOTH `mc6_1` AND low-angle `mc6_2` inspect its frosted bevel hood,
    # 3D panel expansion seams, violet chamfer edge lights & dark diagonal exoskeleton glass!
    place_mc6("mc6_bevel_hood_monolith_130m", (134.0, 14.0, 0.0), rot_deg=(0, 0, -46.0),
              scale=(1.10, 1.10, 1.28), name="HeroBevelHoodMonolith")

    # Left-Side New Babbage Cornice-Crowned Steel-Blue Pilaster Towers (TWO Distinct Bespoke Designs!)
    place_mc6("mc6_cornice_pilaster_tower_175m", (-98.0, 148.0, 0.0), rot_deg=(0, 0, 18.0),
              name="LeftCornicePilasterTower175m")
    place_mc6("mc6_cornice_pilaster_slim_145m", (-152.0, 102.0, 0.0), rot_deg=(0, 0, 24.0),
              name="LeftCornicePilasterSlim145m")

    # Broad Frosted Dark-Slate Hooded Slab tucked between the Left Pilaster Tower & Airfoil Blade!
    place_mc6("mc6_hooded_slate_slab_155m", (-66.0, 222.0, 0.0), rot_deg=(0, 0, 10.0),
              name="MidLeftHoodedSlateSlab155m")

    # Unified Double-Wide Rounded-Corner Composite Civic Hall (Law #2: ZERO side-by-side seam!)
    # Its rich recessed rooftop mechanical courtyard & snow-dusted parapet anchor the lower foreground of `mc6_1`!
    place_mc6("mc6_double_wide_civic_plaza_hall_72m", (-24.0, 56.0, 0.0), rot_deg=(0, 0, 6.0),
              name="HeroDoubleWideCivicHall72m")

    # Sweeping Curved Horizontal-Louver Corporate Terrace Wing anchoring the Midground Plaza!
    place_mc6("mc6_curved_louver_wing_92m", (92.0, 132.0, 0.0), rot_deg=(0, 0, -24.0),
              name="HeroCurvedLouverWing92m")

    # Grand 96m Ribbed Clear-Glass Civic Bio-Dome prominently sited on the Eastern Waterfront Plaza!
    place_mc6("mc6_arcology_biodome_96m", (236.0, 44.0, 0.0), name="HeroCivicBioDome96m")

    # Cohesive Flanking Urban Perimeter Buildings (varied orientation, elevation & silhouette — ZERO twins!)
    place_mc6("mc6_curved_louver_wing_92m", (-222.0, 58.0, 0.0), rot_deg=(0, 0, 152.0),
              scale=(0.86, 0.86, 0.82), name="WestHarborLouverTerrace")
    place_mc6("mc6_hooded_slate_slab_155m", (244.0, 255.0, 0.0), rot_deg=(0, 0, -82.0),
              scale=(1.15, 0.90, 1.24), name="EastBackSlateMonolith")
    place_mc6("mc6_cornice_pilaster_slim_145m", (212.0, 198.0, 0.0), rot_deg=(0, 0, -68.0),
              scale=(1.04, 1.04, 1.18), name="EastMidPilasterTower")
    place_mc6("mc6_cornice_pilaster_tower_175m", (-268.0, 232.0, 0.0), rot_deg=(0, 0, 84.0),
              scale=(0.94, 1.06, 1.14), name="WestFlankPilasterTower")
    place_mc6("mc6_double_wide_civic_plaza_hall_72m", (306.0, 148.0, 0.0), rot_deg=(0, 0, -86.0),
              scale=(0.86, 0.90, 0.92), name="EastCivicPlazaAnnex")
    place_mc6("mc6_cornice_pilaster_slim_145m", (178.0, 418.0, 0.0), rot_deg=(0, 0, -16.0),
              scale=(1.16, 1.16, 1.46), name="FarEastBackCorporateTower")
    place_mc6("mc6_hooded_slate_slab_155m", (-96.0, 398.0, 0.0), rot_deg=(0, 0, 8.0),
              scale=(1.08, 1.02, 1.38), name="FarCenterBackTower")

    # =====================================================================
    # 4. REAL SCULPTED WYVERN V4.5s (3 DOCKED ON DEPLOYED GEAR + 1 APPROACHING!)
    # =====================================================================
    # PAD 01 West (docked on all 5 deployed hydraulic landing gear GLBs!)
    wyvern.place(col, (-56.0, -78.0, 0.18), yaw_deg=32.0, scale=1.0, gear_deployed=True, label="Wyvern_Pad01")
    # PAD 02 Center (docked on deployed landing gear!)
    wyvern.place(col, (  0.0, -80.0, 0.18), yaw_deg=-24.0, scale=1.0, gear_deployed=True, label="Wyvern_Pad02")
    # PAD 03 East — Close-Up Hero Wyvern for `mc6_2_facade_pbr_and_starport_closeup.jpg`!
    wyvern.place(col, ( 56.0, -78.0, 0.18), yaw_deg=-132.0, scale=1.0, gear_deployed=True, label="Wyvern_Pad03_Hero")
    # Dramatic Approaching Wyvern V4.5 (gear retracted, glowing cyan thrusters!)
    wyvern.place(col, (-98.0, -148.0, 68.0), yaw_deg=38.0, pitch_deg=-6.0, roll_deg=-15.0,
                 scale=1.0, gear_deployed=False, label="Wyvern_Approach")

    # =====================================================================
    # 5. TIER C CONCENTRATED 20% `micro_kit` + `micro_kit_variants` DRESSING
    # =====================================================================
    tier_c = build_tier_c_skyport_promenade(col, var_cache, var_cache, var_mats)

    return {
        "collection": col,
        "mc6_instances": len(mc6_objs),
        **tier_c,
    }


# ---------------------------------------------------------------------------
# Cycles OptiX GPU Configuration, Polar Alpine Daylight & Blue-Hour Twilight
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
    cam_data = bpy.data.cameras.new("MC6_Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.15
    cam_data.clip_end = 9000.0
    cam_obj = bpy.data.objects.new("MC6_Cam", cam_data)
    cam_obj.location = Vector(eye)
    cam_obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


def add_light(col, name, ltype, loc, energy, color=(1, 1, 1), size=1.0, spot_deg=80.0, angle_deg=1.0):
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy = energy
    ld.color = color
    if ltype == "POINT":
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


def set_alpine_sky_world(
    scene: bpy.types.Scene,
    horizon_col: tuple[float, float, float],
    mid_col: tuple[float, float, float],
    zenith_col: tuple[float, float, float],
    ground_col: tuple[float, float, float],
    strength: float = 0.92,
    cloud_opacity: float = 0.44,
    cloud_tint: tuple[float, float, float] = (0.98, 0.99, 1.00),
    mist_density: float = 0.0,
    mist_color: tuple[float, float, float] = (0.76, 0.88, 1.00),
) -> bpy.types.Object | None:
    world = bpy.data.worlds.new("MC6_World")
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

    mr = pbr._map_range(nt, sep.outputs["Z"], -0.18, 0.62, 0.0, 1.0)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*ground_col, 1.0)
    # Set the top element FIRST before inserting mid-stops so the default white stop is NEVER left dangling at 1.0!
    ramp.color_ramp.elements[1].position = 0.92
    ramp.color_ramp.elements[1].color = (*zenith_col, 1.0)
    e1 = ramp.color_ramp.elements.new(0.24)
    e1.color = (*horizon_col, 1.0)
    e2 = ramp.color_ramp.elements.new(0.52)
    e2.color = (*mid_col, 1.0)
    nt.links.new(mr, ramp.inputs["Fac"])
    sky_col = ramp.outputs["Color"]

    if cloud_opacity > 1e-3:
        # Delicate wispy diagonal high-altitude alpine cirrus cloud streaks (matching New Babbage sky!)
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(-22.0))
        mp.inputs["Scale"].default_value = (1.35, 5.4, 14.0)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 3.1
        ns.inputs["Detail"].default_value = 8.0
        ns.inputs["Roughness"].default_value = 0.56
        nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])

        cmask = pbr._map_range(nt, ns.outputs["Fac"], 0.50, 0.78, 0.0, cloud_opacity, interp="SMOOTHSTEP")
        # Keep cirrus streaks gracefully suspended between horizon and mid-sky
        h_lo = pbr._map_range(nt, sep.outputs["Z"], 0.03, 0.14, 0.0, 1.0, interp="SMOOTHSTEP")
        h_hi = pbr._map_range(nt, sep.outputs["Z"], 0.48, 0.72, 1.0, 0.0, interp="SMOOTHSTEP")
        band = pbr._math(nt, "MULTIPLY", h_lo, h_hi)
        cfac = pbr._math(nt, "MULTIPLY", cmask, band, use_clamp=True)
        sky_col = pbr._mix_rgba(nt, "MIX", cfac, sky_col, cloud_tint)

    nt.links.new(sky_col, bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    if mist_density > 1e-7:
        scene.cycles.volume_step_rate = 6.0
        scene.cycles.volume_max_steps = 16
        mat = bpy.data.materials.new("MC6_VolMist")
        mat.use_nodes = True
        mnt = mat.node_tree
        mnt.nodes.clear()
        mout = mnt.nodes.new("ShaderNodeOutputMaterial")
        vol = mnt.nodes.new("ShaderNodeVolumeScatter")
        vol.inputs["Color"].default_value = (*mist_color, 1.0)
        vol.inputs["Density"].default_value = float(mist_density)
        vol.inputs["Anisotropy"].default_value = 0.65
        mnt.links.new(vol.outputs["Volume"], mout.inputs["Volume"])
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        mesh = bpy.data.meshes.new("MC6_VolMistBox")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mat)
        vobj = bpy.data.objects.new("MC6_VolMistBox", mesh)
        vobj.location = Vector((0.0, 320.0, 240.0))
        vobj.scale = Vector((3600.0, 3200.0, 1080.0))
        scene.collection.objects.link(vobj)
        return vobj
    return None


def setup_lighting_alpine_day(scene: bpy.types.Scene, col: bpy.types.Collection) -> bpy.types.Object | None:
    """Crisp high-altitude polar blue alpine daylight matching the New Babbage reference screenshot!"""
    mist = set_alpine_sky_world(
        scene,
        horizon_col=(0.74, 0.87, 0.99),
        mid_col=(0.24, 0.54, 0.86),
        zenith_col=(0.055, 0.21, 0.54),
        ground_col=(0.48, 0.60, 0.74),
        strength=0.94,
        cloud_opacity=0.48,
        cloud_tint=(0.99, 0.99, 1.00),
        mist_density=0.000085,
        mist_color=(0.80, 0.90, 1.00),
    )
    # Crisp high-altitude polar sunlight raking from upper-left/front-left -> sharp blue shadows on white cladding!
    sun = add_light(col, "MC6_AlpineSun", "SUN", (-380, -240, 275), energy=6.3, color=(1.00, 0.96, 0.91), angle_deg=0.90)
    aim(sun, (50.0, 190.0, 50.0))
    # Luminous polar-blue sky bounce fill keeping shaded titanium & bevel hoods rich and legible
    fill = add_light(col, "MC6_AlpineSkyFill", "SUN", (340, -140, 230), energy=1.45, color=(0.54, 0.79, 1.00), angle_deg=9.5)
    aim(fill, (0.0, 180.0, 40.0))

    # Subtle dockside fill spotlights highlighting the parked Hero Wyvern V4.5 & promenade on PAD 03 (`mc6_2`)
    sp1 = add_light(col, "MC6_Pad03Fill", "SPOT", (34.0, -90.0, 11.5), energy=48000.0, color=(0.92, 0.97, 1.00), size=1.4, spot_deg=85.0)
    aim(sp1, (56.0, -78.0, 2.2))
    sp1.visible_glossy = False
    return mist


def setup_lighting_alpine_twilight(scene: bpy.types.Scene, col: bpy.types.Collection) -> bpy.types.Object | None:
    """Dramatic blue-hour alpine twilight reflected across dark fjord water (ZERO point-light orb reflections!)."""
    mist = set_alpine_sky_world(
        scene,
        horizon_col=(0.50, 0.35, 0.38),
        mid_col=(0.075, 0.16, 0.34),
        zenith_col=(0.012, 0.035, 0.110),
        ground_col=(0.010, 0.022, 0.048),
        strength=0.46,
        cloud_opacity=0.32,
        cloud_tint=(0.76, 0.62, 0.68),
        mist_density=0.00016,
        mist_color=(0.24, 0.38, 0.62),
    )
    # Cool blue-hour sky key + low golden-peach sunset rim kissing the frosted pearl & titanium edges!
    sun = add_light(col, "MC6_TwlBlue", "SUN", (300, -240, 150), energy=2.5, color=(0.54, 0.76, 1.00), angle_deg=3.2)
    aim(sun, (20.0, 180.0, 60.0))
    rim = add_light(col, "MC6_TwlSunsetRim", "SUN", (-360, -140, 74), energy=2.6, color=(1.00, 0.62, 0.34), angle_deg=2.6)
    aim(rim, (40.0, 180.0, 50.0))

    # Architectural twilight uplight pools (ALL `visible_glossy=False` & `visible_transmission=False` -> ZERO orbs!)
    for idx, (lx, ly, lz, en, rgb, sz) in enumerate((
        (  0.0, -80.0, 16.0, 260000.0, (0.20, 0.88, 1.00),  6.0),
        (-56.0, -78.0, 14.0, 220000.0, (1.00, 0.74, 0.36),  5.0),
        ( 56.0, -78.0, 14.0, 220000.0, (0.22, 0.88, 1.00),  5.0),
        ( 78.0, 290.0, 95.0, 820000.0, (0.26, 0.86, 1.00), 16.0),
        (-14.0, 220.0, 88.0, 420000.0, (0.36, 0.68, 1.00), 14.0),
        (132.0,   4.0, 48.0, 320000.0, (0.56, 0.44, 1.00), 10.0),
        (236.0,  44.0, 26.0, 620000.0, (1.00, 0.76, 0.36),  9.0),
        (-98.0, -148.0, 62.0, 220000.0, (0.14, 0.92, 1.00), 4.0),
    )):
        tp = add_light(col, f"MC6_TwlPool_{idx}", "POINT", (lx, ly, lz), energy=en, color=rgb, size=sz)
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
    parser = argparse.ArgumentParser(description="Render 4 Megacity v6 New Babbage Ultimate shots on NVIDIA L4 GPU.")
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

    # 1. Build ALL cached bespoke modules ONCE (exporting 13 GLBs + megacity_v6_manifest.json!)
    print("[preview_megacity_v6] Building Megacity v6 13-module New Babbage kit + micro_kit_variants...", flush=True)
    mc6_cache, mats_day, mc6_manifest = mc6.build_mc6_kit_cache(
        theme="alpine_day", export_dir=(None if args.skip_export else args.out_dir), verbose=True,
    )
    mats_twilight = mc6.build_mc6_materials("alpine_twilight")

    extra_mk_ids = [
        "mk_ibeam_column_4m", "mk_holo_sign_housing", "mk_safety_rail_4m",
        "mk_int_grate_trench_4m", "mk_deck_strobe_bollard", "mk_taxiway_guide_strip",
    ]
    var_cache, var_mats, var_manifest = mkv.build_variant_kit_cache(
        export_dir=None, include_bases=True, extra_base_ids=extra_mk_ids, verbose=False,
    )
    print(
        f"[preview_megacity_v6] Cached {mc6_manifest['module_count']} mc6 modules ({mc6_manifest['total_unique_tris']:,d} tris) "
        f"+ {var_manifest['variant_count']} micro_kit_variants ({var_manifest['total_variant_tris']:,d} tris)",
        flush=True,
    )

    wyvern = WyvernV6Loader()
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
        print(f"[preview_megacity_v6] Rendered shot {shot_idx} -> {filename} in {dt:.1f}s", flush=True)
        bpy.data.objects.remove(cam, do_unlink=True)

    # =========================================================================
    # PASS A — CRISP POLAR ALPINE DAYLIGHT (Shots 1, 2 & 3!)
    # =========================================================================
    if wanted & {1, 2, 3}:
        clear_scene_keep_caches(scene)
        configure_cycles(scene, width=args.width, height=args.height, samples=args.samples, exposure=-0.05)
        city_day = compose_megacity_v6(scene, mc6_cache, var_cache, var_mats, wyvern, mats_day, theme="alpine_day")
        mist_day = setup_lighting_alpine_day(scene, city_day["collection"])

        if 1 in wanted:
            # Shot 1: Signature High-Altitude New Babbage Composition (directly echoing reference screenshot!)
            _render_shot(
                1, "mc6_1_new_babbage_hero_skyline.jpg",
                eye=(44.0, -148.0, 126.0),
                target=(20.0, 265.0, 212.0),
                lens=22.0, exposure=-0.04, mist_obj=mist_day, hide_mist=False,
            )

        if 2 in wanted:
            # Shot 2: Close-Up PBR Texture & Scale Proof Shot from the Unified Wide Waterfront Apron!
            _render_shot(
                2, "mc6_2_facade_pbr_and_starport_closeup.jpg",
                eye=(36.0, -98.0, 3.2),
                target=(92.0, 38.0, 62.0),
                lens=19.0, exposure=0.04, mist_obj=mist_day, hide_mist=True,
            )

        if 3 in wanted:
            # Shot 3: Sweeping Wide Elevated Waterfront Panorama showing the ENTIRE cohesive peninsula city!
            _render_shot(
                3, "mc6_3_grand_waterfront_panorama.jpg",
                eye=(-232.0, -468.0, 162.0),
                target=(26.0, 175.0, 138.0),
                lens=23.0, exposure=-0.04, mist_obj=mist_day, hide_mist=False,
            )

    # =========================================================================
    # PASS B — DRAMATIC BLUE-HOUR ALPINE TWILIGHT (Shot 4!)
    # =========================================================================
    if 4 in wanted:
        clear_scene_keep_caches(scene)
        configure_cycles(scene, width=args.width, height=args.height, samples=args.samples, exposure=0.40)
        city_twl = compose_megacity_v6(scene, mc6_cache, var_cache, var_mats, wyvern, mats_twilight, theme="alpine_twilight")
        mist_twl = setup_lighting_alpine_twilight(scene, city_twl["collection"])

        # Shot 4: Blue-Hour Alpine Twilight Skyline reflected across dark fjord water (unobstructed Aspire void + glowing Bio-Dome!)
        _render_shot(
            4, "mc6_4_alpine_twilight_skyline.jpg",
            eye=(-158.0, -430.0, 56.0),
            target=(34.0, 192.0, 152.0),
            lens=23.0, exposure=0.44, mist_obj=mist_twl, hide_mist=False,
        )

    report = {
        "total_elapsed_s": round(time.time() - t_start, 2),
        "mc6_module_count": mc6_manifest["module_count"],
        "mc6_unique_tris": mc6_manifest["total_unique_tris"],
        "variant_unique_tris": var_manifest["total_variant_tris"],
        "wyvern_tris_with_gear": wyvern.total_tris,
        "wyvern_gear_tris": wyvern.gear_tris,
        "render_times_s": render_times,
    }
    rpath = os.path.join(args.out_dir, "mc6_render_report.json")
    with open(rpath, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    print(f"[preview_megacity_v6] ALL DONE in {report['total_elapsed_s']:.1f}s! Report: {rpath}", flush=True)


if __name__ == "__main__":
    main()
