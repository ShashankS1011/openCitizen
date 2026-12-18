"""Frontier Shanty & Salvage Bazaar v3 (`shanty_v3`) Canyon Composer & 5-Shot OptiX Renderer.

Composes a breathtaking 280 m x 200 m terraced red-rock desert canyon salvage bazaar fusing:
  - ALL 12 sweeping multi-floor `shanty_v3_kit.py` macro salvaged-architecture modules
    (633k+ unique macro tris, ZERO stacked-pancake boxes!)
  - ALL 80 unified Tier-1 hyper-detailed micro-subcomponents from `micro_kit.py` (50) +
    `micro_kit_frontier.py` (30) via true mesh-datablock instancing (`LocalMicroRig`)
  - Sculpted stratified red-rock sandstone canyon walls, terraced cliffs, floor & rock scatter
  - Real sculpted 171k-tri Wyvern V4.5 (`SourceAssets/generated/ship_v4/ship.glb`) docked on
    the cantilevered salvage pad AND a second Wyvern banking through the misty canyon gorge!

Renders 5 high-res 1600x900 96-sample Cycles OptiX GPU + OpenImageDenoise shots into
`SourceAssets/generated/loc_kit/shanty_v3/`:
  1. sh3_1_canyon_bazaar_grand_vista.jpg  — Golden-hour grand wide shot across the 280m gorge
  2. sh3_2_eyelevel_bazaar_alley.jpg      — Eye-level (z=1.7m) shaded canyon market alley
  3. sh3_3_salvage_cantina_interior.jpg   — Navigable Outer-Rim Cantina interior looking out at Wyvern & cliffs
  4. sh3_4_mechanic_bay_overlook.jpg      — Cantilevered repair gantry overlook beside docked Wyvern V4.5
  5. sh3_5_twilight_canyon_neon.jpg       — Blue-hour twilight canyon panorama w/ amber windows & neon signage

ALWAYS run on live NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_shanty_v3.py \
      --sync-out SourceAssets/generated/loc_kit/shanty_v3
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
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
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import shanty_v3_kit as sh3  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

OUT_DIR = sh3.SH3_OUT_DIR


# ---------------------------------------------------------------------------
# Deterministic Stratified Red-Rock Canyon Heightfield (280m x 200m + Horizon)
# ---------------------------------------------------------------------------
def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def canyon_height(x: float, y: float) -> float:
    """Continuous terraced red-rock sandstone canyon heightfield.

    Carves:
      - Flat main bazaar canyon floor around X in [-22, +22], Z = 0.0 m
      - West mid-cliff terrace plateau around X in [-46, -26], Y in [-54, +56], Z = 10.0 m
      - East cliff anchor terrace around X in [+34, +52], Y in [-46, +68], Z = 10.0..12.5 m
      - Dramatic Monument-Valley / Tatooine stratified red sandstone canyon cliffs rising
        to Z = 44..82 m along |X| > 46 m and curving around the northern horizon Y > +115 m!
    """
    # Subtle natural S-bend in the canyon gorge axis beyond the core bazaar
    bend = 7.5 * math.sin((y - 8.0) * 0.016) * _smoothstep(32.0, 95.0, abs(y))
    xc = x - bend

    # Multi-frequency sandstone strata organic noise (deterministic trig fbm)
    n1 = math.sin(x * 0.045 + y * 0.032) * math.cos(x * 0.028 - y * 0.051)
    n2 = math.sin(x * 0.11 - y * 0.09 + 1.3) * 0.45 + math.cos(x * 0.08 + y * 0.13) * 0.35
    n3 = math.sin(x * 0.24 + y * 0.21 + 2.7) * 0.20

    # Keep central bazaar corridor strictly grounded at Z = 0.0 m
    if -22.5 <= xc <= 22.5 and -88.0 <= y <= 105.0:
        # Gentle natural dust swell only far outside the street centerline
        edge_blend = _smoothstep(14.5, 22.5, abs(xc))
        micro = (n2 * 0.08 + n3 * 0.04) * _smoothstep(6.5, 13.0, abs(xc))
        return max(0.0, micro + edge_blend * 0.35)

    # West Canyon Cliff & Cantina Terrace (xc < -22.5)
    if xc < 0.0:
        ax = -xc
        # Step 1: 0 -> 10.0 m cliff face from ax = 22.5..29.0 m
        t1 = _smoothstep(22.5, 28.5, ax)
        z = t1 * 10.0
        # Keep West Cantina & Windcatcher Terrace level at Z = 10.0 m for ax in [28.5, 45.0]
        if ax > 44.0:
            # Dramatic Monument-Valley stepped red-rock sandstone mesa ledges climbing 10m -> 74m!
            t2 = _smoothstep(44.0, 56.0, ax)
            t3 = _smoothstep(64.0, 76.0, ax)
            t4 = _smoothstep(88.0, 108.0, ax)
            mesa = t2 * 18.0 + t3 * 24.0 + t4 * 22.0
            # Craggy angular cliff ridges (abs-folded ridge noise, zero smooth pillows!)
            ridge = (1.0 - abs(math.sin(x * 0.042 + y * 0.036))) * 6.5
            strata = math.sin(mesa * 0.55 + n1 * 1.1) * 1.15
            z += mesa + ridge * t2 + strata + n2 * 1.8
        else:
            # Subtle rock undulation only outside core Cantina footprint
            in_cantina = (-36.0 <= x <= -18.0) and (-8.0 <= y <= 18.0)
            if not in_cantina:
                z += (n2 * 0.22) * _smoothstep(26.0, 32.0, ax)
    else:
        # East Canyon Cliff & Salvage Pad Anchor Terrace (xc > 22.5)
        ax = xc
        # Leave sheer canyon drop directly under the cantilevered salvage pad (X=+12..+35, Y=+1..+27)!
        in_pad_drop = (22.0 <= x <= 35.5) and (-2.0 <= y <= 30.0)
        if in_pad_drop:
            # Steep natural rock scarp rising right at X = 32..36 to meet the pad's cliff abutment!
            t_scarp = _smoothstep(30.5, 35.8, x)
            z = t_scarp * 10.0 + n2 * 0.45 * (1.0 - t_scarp)
        else:
            t1 = _smoothstep(22.5, 33.5, ax)
            z = t1 * 10.0
            if ax > 45.0:
                t2 = _smoothstep(45.0, 58.0, ax)
                t3 = _smoothstep(68.0, 82.0, ax)
                t4 = _smoothstep(94.0, 114.0, ax)
                mesa = t2 * 20.0 + t3 * 24.0 + t4 * 24.0
                ridge = (1.0 - abs(math.sin(x * 0.038 - y * 0.044))) * 7.2
                strata = math.sin(mesa * 0.52 + n1 * 1.2) * 1.25
                z += mesa + ridge * t2 + strata + n2 * 1.9
            else:
                z += (n2 * 0.35 + _smoothstep(34.0, 45.0, ax) * 2.0)

    # Distant Northern Canyon Bend & Flat-Topped Horizon Buttes (Y > 108 m)
    if y > 108.0:
        tn = _smoothstep(108.0, 175.0, y)
        # Keep dramatic twisting canyon slot open along X = +4..+22 so alley eye-level sees deep canyon horizon!
        slot_keep = 1.0 - 0.78 * math.exp(-((xc - 10.0) / 24.0) ** 2)
        raw_h = 56.0 * slot_keep + 20.0 * (1.0 - abs(math.sin(x * 0.026 + 0.4)))
        # Stepped mesa cap quantization (crisp flat-topped Monument Valley ledges!)
        stepped = min(68.0, raw_h)
        z = max(z, tn * stepped + n1 * 3.2 + n2 * 1.6)

    # Distant Southern Valley floor slope behind wide camera (Y < -88 m)
    if y < -88.0:
        ts = _smoothstep(-88.0, -140.0, y)
        z = max(0.0, z * (1.0 - 0.15 * ts) + n1 * 1.8 * ts)

    return float(z)


def build_stratified_canyon_material(name: str = "SH3_RedSandstoneCanyon") -> bpy.types.Material:
    """Real scanned `red_cliff_rock` + `desert_dirt` blended by horizontal sedimentary strata & slope dust."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mats = pbr.list_available_materials()
    rock_maps = mats["red_cliff_rock"]["maps"]
    dirt_maps = mats["desert_dirt"]["maps"]

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1180, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (860, 0)
    bsdf.inputs["Metallic"].default_value = 0.0
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.34
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # Box-projected world-scale coordinates (zero UV stretching on steep cliffs!)
    mp_rock = nt.nodes.new("ShaderNodeMapping")
    mp_rock.inputs["Scale"].default_value = (0.09, 0.09, 0.13)
    nt.links.new(geom.outputs["Position"], mp_rock.inputs["Vector"])

    mp_dirt = nt.nodes.new("ShaderNodeMapping")
    mp_dirt.inputs["Scale"].default_value = (0.36, 0.36, 0.36)
    nt.links.new(geom.outputs["Position"], mp_dirt.inputs["Vector"])

    def _tex(maps_dict: dict, key: str, cs: str, vec_sock):
        rel = maps_dict.get(key)
        if not rel:
            return None
        path = pbr.PBR_LIB_DIR / rel
        if not path.exists():
            return None
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = pbr._load_image_cached(path, colorspace=cs)
        n.projection = "BOX"
        n.projection_blend = 0.28
        nt.links.new(vec_sock, n.inputs["Vector"])
        return n

    r_col = _tex(rock_maps, "col", "sRGB", mp_rock.outputs["Vector"])
    r_rough = _tex(rock_maps, "rough", "Non-Color", mp_rock.outputs["Vector"])
    r_disp = _tex(rock_maps, "disp", "Non-Color", mp_rock.outputs["Vector"])

    d_col = _tex(dirt_maps, "col", "sRGB", mp_dirt.outputs["Vector"])
    d_rough = _tex(dirt_maps, "rough", "Non-Color", mp_dirt.outputs["Vector"])
    d_disp = _tex(dirt_maps, "disp", "Non-Color", mp_dirt.outputs["Vector"])

    # Horizontal sedimentary strata bands driven by World Position.Z + 3D noise
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])
    n_strata = nt.nodes.new("ShaderNodeTexNoise")
    n_strata.inputs["Scale"].default_value = 0.055
    n_strata.inputs["Detail"].default_value = 5.0
    nt.links.new(geom.outputs["Position"], n_strata.inputs["Vector"])

    # Combine Z with warp noise -> wave bands of terracotta, ochre & dark ironstone strata!
    z_warped = pbr._math(nt, "ADD", pbr._math(nt, "MULTIPLY", sep_p.outputs["Z"], 0.22),
                         pbr._math(nt, "MULTIPLY", n_strata.outputs["Fac"], 1.8))
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 0.28
    wave.inputs["Distortion"].default_value = 3.2
    wave.inputs["Detail"].default_value = 4.0
    nt.links.new(geom.outputs["Position"], wave.inputs["Vector"])

    strata_tint = pbr._mix_rgba(
        nt, "MIX", wave.outputs["Fac"],
        (0.62, 0.28, 0.16),   # Deep iron-red sandstone cliff band
        (0.96, 0.62, 0.38),   # Warm sunlit ochre sandstone stratum
    )
    rock_c = pbr._mix_rgba(nt, "MULTIPLY", 0.88, r_col.outputs["Color"] if r_col else (0.65, 0.35, 0.22), strata_tint)

    # Sandy desert canyon floor & upward-facing ledge dust mask driven by World Normal.Z!
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    slope_dust = pbr._map_range(nt, sep_n.outputs["Z"], 0.62, 0.90, 0.0, 1.0, interp="SMOOTHSTEP")

    dirt_c = pbr._mix_rgba(nt, "MULTIPLY", 1.0, d_col.outputs["Color"] if d_col else (0.72, 0.50, 0.32), (0.94, 0.72, 0.50))
    # Subtle macro patch breakup across desert floor (zero tiling!)
    n_mac = nt.nodes.new("ShaderNodeTexNoise")
    n_mac.inputs["Scale"].default_value = 0.035
    n_mac.inputs["Detail"].default_value = 5.0
    nt.links.new(geom.outputs["Position"], n_mac.inputs["Vector"])
    mac_var = pbr._mix_rgba(nt, "MIX", n_mac.outputs["Fac"], (0.78, 0.72, 0.66), (1.10, 1.04, 0.96), clamp_result=False)

    final_col = pbr._mix_rgba(nt, "MULTIPLY", 0.75, pbr._mix_rgba(nt, "MIX", slope_dust, rock_c, dirt_c), mac_var)
    nt.links.new(final_col, bsdf.inputs["Base Color"])

    r_r = r_rough.outputs["Color"] if r_rough else 0.84
    d_r = d_rough.outputs["Color"] if d_rough else 0.90
    final_rough = pbr._map_range(nt, pbr._mix_float(nt, slope_dust, r_r, d_r), 0.0, 1.0, 0.74, 0.96)
    nt.links.new(final_rough, bsdf.inputs["Roughness"])

    # Strong rock relief bump
    h_sock = pbr._mix_float(nt, slope_dust, r_disp.outputs["Color"] if r_disp else 0.5, d_disp.outputs["Color"] if d_disp else 0.5)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.78
    bump.inputs["Distance"].default_value = 0.14
    nt.links.new(h_sock, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def build_canyon_terrain_and_rocks(col: bpy.types.Collection) -> dict[str, int]:
    """Builds the sculpted 320m x 360m stratified red-rock desert canyon mesh + scattered boulders."""
    mat_canyon = build_stratified_canyon_material()

    # High-res subdivided canyon terrain grid covering X in [-160, +160], Y in [-130, +240]
    nx, ny = 148, 160
    x0, x1 = -160.0, 160.0
    y0, y1 = -130.0, 240.0

    bm = bmesh.new()
    grid: list[list[Any]] = []
    for iy in range(ny + 1):
        ty = iy / ny
        y = y0 + (y1 - y0) * ty
        row = []
        for ix in range(nx + 1):
            tx = ix / nx
            x = x0 + (x1 - x0) * tx
            z = canyon_height(x, y)
            row.append(bm.verts.new(Vector((x, y, z))))
        grid.append(row)

    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new([grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("SH3_CanyonTerrain")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_canyon)
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.calc_loop_triangles()
    obj = bpy.data.objects.new("SH3_CanyonTerrain", mesh)
    col.objects.link(obj)
    terrain_tris = len(mesh.loop_triangles)

    # Distant background desert red-rock mesa spires ring (Y = 220..420m) for rich horizon depth!
    spire_bm = bmesh.new()
    rng_m = random.Random(42)
    mesa_specs = [
        (-135.0, 275.0, 78.0, 58.0, 96.0),
        ( -42.0, 310.0, 56.0, 48.0, 82.0),
        (  55.0, 335.0, 68.0, 52.0, 108.0),
        ( 148.0, 285.0, 84.0, 60.0, 102.0),
        (-195.0, 160.0, 72.0, 64.0, 92.0),
        ( 205.0, 170.0, 76.0, 66.0, 98.0),
    ]
    for mx, my, rx, ry, mh in mesa_specs:
        n_s = 14
        rings_m = []
        for iz, (zf, rf) in enumerate(((0.0, 1.0), (0.35, 0.84), (0.68, 0.66), (0.88, 0.56), (1.0, 0.48))):
            rm = []
            for s in range(n_s):
                a = 2.0 * math.pi * s / n_s
                jit = 1.0 + 0.16 * math.sin(s * 2.7 + mx * 0.1) + 0.08 * math.cos(s * 4.1 + iz)
                rm.append(spire_bm.verts.new(Vector((mx + math.cos(a) * rx * rf * jit, my + math.sin(a) * ry * rf * jit, -8.0 + mh * zf))))
            rings_m.append(rm)
        for ri in range(len(rings_m) - 1):
            r0, r1 = rings_m[ri], rings_m[ri + 1]
            for s in range(n_s):
                sn = (s + 1) % n_s
                spire_bm.faces.new([r0[s], r0[sn], r1[sn], r1[s]])
        spire_bm.faces.new(rings_m[-1])
    bmesh.ops.recalc_face_normals(spire_bm, faces=spire_bm.faces)
    smesh = bpy.data.meshes.new("SH3_DistantMesas")
    spire_bm.to_mesh(smesh)
    spire_bm.free()
    smesh.materials.append(mat_canyon)
    smesh.polygons.foreach_set("use_smooth", [True] * len(smesh.polygons))
    col.objects.link(bpy.data.objects.new("SH3_DistantMesas", smesh))

    # Build 3 reusable sculpted angular sandstone boulder prototypes and scatter ~110 along cliff toes & ledges!
    boulder_meshes: list[bpy.types.Mesh] = []
    for bi in range(3):
        bbm = bmesh.new()
        bmesh.ops.create_icosphere(bbm, subdivisions=2, radius=1.0)
        for v in bbm.verts:
            p = v.co
            n = (
                0.24 * math.sin(p.x * 3.1 + bi * 1.9) * math.cos(p.y * 2.7 - bi)
                + 0.16 * math.cos(p.z * 4.3 + p.x * 2.2)
            )
            # Slightly flattened stratified boulder silhouette
            v.co = Vector((p.x * (1.22 + n), p.y * (1.05 - n * 0.6), p.z * (0.68 + n * 0.5)))
        bmesh.ops.recalc_face_normals(bbm, faces=bbm.faces)
        bmsh = bpy.data.meshes.new(f"SH3_Boulder_{bi}")
        bbm.to_mesh(bmsh)
        bbm.free()
        bmsh.materials.append(mat_canyon)
        bmsh.polygons.foreach_set("use_smooth", [True] * len(bmsh.polygons))
        bmsh.use_fake_user = True
        boulder_meshes.append(bmsh)

    boulder_count = 0
    for _ in range(180):
        side = -1.0 if rng_m.random() < 0.5 else 1.0
        bx = side * rng_m.uniform(22.0, 74.0)
        by = rng_m.uniform(-78.0, 118.0)
        # Keep ALL building zones, bazaar terraces, salvage pad & cantina 100% boulder-free!
        if abs(bx) < 25.5 and -42.0 <= by <= 60.0:
            continue
        if (10.0 <= bx <= 46.0 and -28.0 <= by <= 44.0):
            continue
        if (-44.0 <= bx <= -15.0 and -56.0 <= by <= 56.0):
            continue
        bz = canyon_height(bx, by)
        # Only place boulders on flat/gentle ledges (slope < 0.42) so ZERO boulders ever float on steep cliffs!
        gx = abs(canyon_height(bx + 1.5, by) - canyon_height(bx - 1.5, by)) / 3.0
        gy = abs(canyon_height(bx, by + 1.5) - canyon_height(bx, by - 1.5)) / 3.0
        if (gx + gy) > 0.42:
            continue
        sc = rng_m.uniform(0.85, 2.4)
        bobj = bpy.data.objects.new(f"SH3_Rock_{boulder_count}", boulder_meshes[boulder_count % 3])
        bobj.location = Vector((bx, by, bz - sc * 0.38))
        bobj.rotation_euler = Euler((rng_m.uniform(-0.12, 0.12), rng_m.uniform(-0.12, 0.12), rng_m.uniform(0, math.tau)), "XYZ")
        bobj.scale = Vector((sc * rng_m.uniform(0.9, 1.35), sc * rng_m.uniform(0.9, 1.25), sc * rng_m.uniform(0.65, 0.95)))
        col.objects.link(bobj)
        boulder_count += 1

    return {"terrain_tris": terrain_tris, "boulders": boulder_count}


# ---------------------------------------------------------------------------
# Real Sculpted 171k-Tri Wyvern V4.5 Importer (ZERO dark_metal on Smooth Armor!)
# ---------------------------------------------------------------------------
class WyvernLoader:
    """Imports `SourceAssets/generated/ship_v4/ship.glb` once and instances it with arid PBR shaders."""

    def __init__(self):
        self.parts: list[tuple[bpy.types.Mesh, Matrix]] = []
        self.min_z: float = 0.0
        self.tris: int = 0
        self.bounds_local: tuple[Vector, Vector] = (Vector((0, 0, 0)), Vector((0, 0, 0)))

    def load(self) -> bool:
        if self.parts:
            return True
        glb_path = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4", "ship.glb")
        if not os.path.exists(glb_path):
            print(f"[preview_shanty_v3] WARNING: missing {glb_path}", flush=True)
            return False

        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=glb_path)
        new_objs = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()

        min_v = Vector((1e9, 1e9, 1e9))
        max_v = Vector((-1e9, -1e9, -1e9))
        total_tris = 0

        for o in new_objs:
            if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0:
                wm = o.matrix_world.copy()
                o.data.use_fake_user = True
                o.data.calc_loop_triangles()
                total_tris += len(o.data.loop_triangles)

                # Assign clean weathered arid-frontier PBR shaders (NEVER `dark_metal` on smooth armor/trim/seats!)
                for mi, m in enumerate(o.data.materials):
                    mname = (m.name.lower() if m is not None else "")
                    if "glass" in mname:
                        nm = pbr.get_glass_material("SH3_Wyv_Glass", tint=(0.14, 0.22, 0.30), roughness=0.05, ior=1.52)
                    elif "engine" in mname or "glow" in mname:
                        nm = pbr.get_emissive_material("SH3_Wyv_Engine", (0.14, 0.88, 1.0), strength=10.5)
                    elif "light_red" in mname:
                        nm = pbr.get_emissive_material("SH3_Wyv_Red", (1.0, 0.14, 0.08), strength=9.0)
                    elif "light_green" in mname:
                        nm = pbr.get_emissive_material("SH3_Wyv_Green", (0.14, 0.96, 0.45), strength=8.0)
                    elif "display" in mname or "screen" in mname:
                        nm = mk._make_atlas_material("SH3_Wyv_UI", mk.UI_ATLAS_PATH, emission_strength=4.2, roughness=0.14, base_mult=0.25)
                    elif "light" in mname:
                        nm = pbr.get_emissive_material("SH3_Wyv_White", (1.0, 0.94, 0.82), strength=7.0)
                    elif "hazard" in mname:
                        nm = pbr.get_layered_material("SH3_Wyv_Hazard", "painted_steel", tint=(0.94, 0.62, 0.10), climate="arid", climate_amount=0.14, wealth=0.68, wear=0.38, metallic_override=0.22)
                    elif "accent" in mname:
                        nm = pbr.get_layered_material("SH3_Wyv_Accent", "painted_steel", tint=(0.76, 0.30, 0.12), climate="arid", climate_amount=0.16, wealth=0.65, wear=0.42, metallic_override=0.38)
                    elif "hull_primary" in mname or "hull_trim" in mname:
                        nm = pbr.get_layered_material("SH3_Wyv_HullPrim", "brushed_titanium", tint=(0.76, 0.74, 0.70), climate="arid", climate_amount=0.18, wealth=0.68, wear=0.40, rough_bias=-0.02, metallic_override=0.58)
                    elif "hull_secondary" in mname or "metal_bare" in mname or "machinery" in mname:
                        nm = pbr.get_layered_material("SH3_Wyv_HullSec", "brushed_titanium", tint=(0.44, 0.46, 0.50), climate="arid", climate_amount=0.16, wealth=0.65, wear=0.44, metallic_override=0.82)
                    elif "floor_grate" in mname:
                        nm = pbr.get_layered_material("SH3_Wyv_Grate", "rusty_grate", tint=(0.38, 0.40, 0.42), climate="arid", climate_amount=0.12, wealth=0.60, wear=0.45, metallic_override=0.80)
                    elif "seat" in mname or "rubber" in mname:
                        nm = pbr.get_layered_material("SH3_Wyv_Matte", "canvas_tarp", tint=(0.14, 0.14, 0.15), climate="none", climate_amount=0.0, wealth=0.65, wear=0.35, rough_bias=0.16, metallic_override=0.0)
                    else:
                        # Smooth dark forged gunmetal via brushed_titanium (ZERO diamond-plate dark_metal!)
                        nm = pbr.get_layered_material("SH3_Wyv_Gunmetal", "brushed_titanium", tint=(0.16, 0.18, 0.21), climate="arid", climate_amount=0.14, wealth=0.66, wear=0.42, metallic_override=0.84)
                    nm.use_fake_user = True
                    o.data.materials[mi] = nm

                for c in o.bound_box:
                    wc = wm @ Vector(c)
                    min_v.x = min(min_v.x, wc.x); min_v.y = min(min_v.y, wc.y); min_v.z = min(min_v.z, wc.z)
                    max_v.x = max(max_v.x, wc.x); max_v.y = max(max_v.y, wc.y); max_v.z = max(max_v.z, wc.z)
                self.parts.append((o.data, wm))

        for o in new_objs:
            bpy.data.objects.remove(o, do_unlink=True)

        self.min_z = min_v.z if min_v.z < 1e8 else 0.0
        self.tris = total_tris
        self.bounds_local = (min_v, max_v)
        sz = max_v - min_v
        print(
            f"[preview_shanty_v3] Loaded Wyvern V4.5 ({len(self.parts)} mesh parts, {total_tris:,d} tris, "
            f"size={sz.x:.2f}x{sz.y:.2f}x{sz.z:.2f}m, min_z={self.min_z:.2f}m)",
            flush=True,
        )
        return len(self.parts) > 0

    def place(
        self,
        col: bpy.types.Collection,
        loc: tuple[float, float, float],
        *,
        yaw_deg: float = 0.0,
        pitch_deg: float = 0.0,
        roll_deg: float = 0.0,
        scale: float = 1.0,
        grounded: bool = True,
        label: str = "WyvernV4",
    ) -> list[bpy.types.Object]:
        if not self.load():
            return []
        z_lift = (-self.min_z * scale) if grounded else 0.0
        base_m = (
            Matrix.Translation(Vector((loc[0], loc[1], loc[2] + z_lift)))
            @ Euler((math.radians(pitch_deg), math.radians(roll_deg), math.radians(yaw_deg)), "XYZ").to_matrix().to_4x4()
            @ Matrix.Scale(scale, 4)
        )
        objs: list[bpy.types.Object] = []
        for i, (mesh, lm) in enumerate(self.parts):
            o = bpy.data.objects.new(f"{label}_{i}", mesh)
            o.matrix_world = base_m @ lm
            col.objects.link(o)
            objs.append(o)
        return objs


# ---------------------------------------------------------------------------
# Local Coordinate Frame Stamping Rig (Supports ALL 12 Macro + 80 Micro Parts!)
# ---------------------------------------------------------------------------
class CanyonRig:
    """Ergonomic world-or-local frame stamper tracking exact instance counts & rendered triangles."""

    def __init__(
        self,
        cache: dict[str, bpy.types.Mesh],
        col: bpy.types.Collection,
        origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
        yaw_deg: float = 0.0,
        mat_overrides: dict[str, bpy.types.Material] | None = None,
        stats: dict[str, Any] | None = None,
    ):
        self.cache = cache
        self.col = col
        self.origin = Vector(origin)
        self.yaw_deg = yaw_deg
        self.rad = math.radians(yaw_deg)
        self.c = math.cos(self.rad)
        self.s = math.sin(self.rad)
        self.mat_overrides = mat_overrides
        self.stats = stats if stats is not None else {"macro_inst": 0, "micro_inst": 0, "macro_tris": 0, "micro_tris": 0, "parts_used": set()}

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
        wloc = self.to_world(loc[0], loc[1], loc[2])
        wrot = (rot_deg[0], rot_deg[1], rot_deg[2] + self.yaw_deg)
        ov = self.mat_overrides if mat_overrides is None else {**(self.mat_overrides or {}), **mat_overrides}
        obj = mk.stamp(
            self.cache, part_id, loc=wloc, rot_deg=wrot, scale=scale,
            collection=self.col, mat_overrides=ov, name=name,
        )
        tris = mk._mesh_tri_count(self.cache[part_id])
        self.stats["parts_used"].add(part_id)
        if part_id.startswith("sh3_"):
            self.stats["macro_inst"] += 1
            self.stats["macro_tris"] += tris
        else:
            self.stats["micro_inst"] += 1
            self.stats["micro_tris"] += tris
        return obj

    def add_slab(
        self,
        name: str,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: bpy.types.Material,
    ) -> bpy.types.Object:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(name, mesh)
        obj.location = Vector(self.to_world(*center))
        obj.rotation_euler = Euler((0.0, 0.0, self.rad), "XYZ")
        obj.scale = Vector(size)
        self.col.objects.link(obj)
        return obj


# ---------------------------------------------------------------------------
# Full 280m x 200m Terraced Desert Canyon Salvage Bazaar Scene Composer!
# ---------------------------------------------------------------------------
def compose_shanty_v3_bazaar(
    scene: bpy.types.Scene,
    all_cache: dict[str, bpy.types.Mesh],
    mats: dict[str, bpy.types.Material],
    wyvern: WyvernLoader,
) -> dict[str, Any]:
    """Composes the entire 280m x 200m Frontier Shanty & Salvage Bazaar v3 desert canyon world."""
    col = bpy.data.collections.new("ShantyV3_CanyonBazaar")
    scene.collection.children.link(col)

    stats: dict[str, Any] = {"macro_inst": 0, "micro_inst": 0, "macro_tris": 0, "micro_tris": 0, "parts_used": set()}
    rig = CanyonRig(all_cache, col, (0.0, 0.0, 0.0), yaw_deg=0.0, mat_overrides=None, stats=stats)

    # 1. Sculpted Stratified Red-Rock Sandstone Canyon Terrain & Scattered Boulders
    t_info = build_canyon_terrain_and_rocks(col)

    # Secondary color-variation material overrides for architectural diversity across the bazaar!
    teal_accent = pbr.get_layered_material(
        "SH3_VarTealAccent", "painted_steel", tint=(0.14, 0.44, 0.50),
        climate="arid", climate_amount=0.24, wealth=0.45, wear=0.60, metallic_override=0.35,
    )
    rust_ochre_adobe = pbr.get_layered_material(
        "SH3_VarAdobeDeep", "adobe_plaster", tint=(0.74, 0.46, 0.28),
        climate="arid", climate_amount=0.36, wealth=0.40, wear=0.64, metallic_override=0.0,
    )
    pale_sun_adobe = pbr.get_layered_material(
        "SH3_VarAdobePale", "adobe_plaster", tint=(0.90, 0.75, 0.56),
        climate="arid", climate_amount=0.28, wealth=0.52, wear=0.48, metallic_override=0.0,
    )
    tarp_indigo = pbr.get_layered_material(
        "SH3_VarTarpTeal", "canvas_tarp", tint=(0.12, 0.30, 0.38),
        climate="arid", climate_amount=0.22, wealth=0.42, wear=0.58, uv_scale=2.6,
        rough_bias=0.18, metallic_override=0.0, bump_strength=1.15,
    )
    tarp_saffron = pbr.get_layered_material(
        "SH3_VarTarpSaffron", "canvas_tarp", tint=(0.74, 0.44, 0.10),
        climate="arid", climate_amount=0.22, wealth=0.42, wear=0.58, uv_scale=2.6,
        rough_bias=0.18, metallic_override=0.0, bump_strength=1.15,
    )
    ov_teal = {"mk_accent_paint": teal_accent, "mkf_canvas_tarp": tarp_indigo}
    ov_deep = {"mkf_adobe_plaster": rust_ochre_adobe, "mkf_canvas_tarp": tarp_saffron}
    ov_pale = {"mkf_adobe_plaster": pale_sun_adobe}

    # =========================================================================
    # 2. MACRO MULTI-FLOOR SALVAGED-ARCHITECTURE LANDMARKS (ALL 12 MODULES!)
    # =========================================================================

    # 2a. Monumental Curved Salvaged Capital-Ship Hull-Rib Arches spanning across the canyon gorge!
    rig.stamp("sh3_hull_rib_arch_24m", (0.0, -32.0, 0.0), rot_deg=(0, 0,  4.0), scale=(1.12, 1.0, 1.05))
    rig.stamp("sh3_hull_rib_arch_24m", (0.0,  36.0, 0.0), rot_deg=(0, 0, -5.0), scale=(1.15, 1.0, 1.08), mat_overrides=ov_teal)
    rig.stamp("sh3_hull_rib_arch_24m", (2.0,  76.0, 1.0), rot_deg=(0, 0,  7.0), scale=(1.22, 1.0, 1.12))

    # 2b. Cliff-Retaining Bastion Anchor Walls (ZERO floating buildings — every ledge anchored solidly!)
    # West Mid-Terrace retaining walls (facing East +X -> rot_deg=(0,0,+90) since local -Y faces +X!)
    for wy in (-34.0, -14.0, 4.0, 22.0, 40.0):
        rig.stamp("sh3_cliff_retaining_bastion_16m", (-24.2, wy, 10.0), rot_deg=(0, 0, 90.0))
    # East Cliff retaining walls beneath Salvage Pad, Crane & Upper Towers (facing West -X -> rot_deg=(0,0,-90)!)
    for ey in (-26.0, -8.0, 14.0, 34.0, 52.0):
        rig.stamp("sh3_cliff_retaining_bastion_16m", (36.5, ey, 10.0 if ey <= 20.0 else 12.0), rot_deg=(0, 0, -90.0))

    # 2c. HERO CANTILEVERED SALVAGE PAD (24m x 24m octagonal deck at Z = 10.0m, ZERO helicopter 'H'!)
    # Local +Y rear cliff abutment rotated by yaw=-90 -> points East (+X) right into East cliff at X=+36.2!
    pad_center = (24.0, 14.0, 10.0)
    rig.stamp("sh3_cantilever_salvage_pad_24m", pad_center, rot_deg=(0, 0, -90.0))

    # HERO DOCKED WYVERN V4.5 (171k tris!) landed squarely on the cantilevered salvage pad!
    # Also place a small Mechanic Overlook Platform apron extending from the pad's South-West edge!
    wyv_docked = wyvern.place(
        col, (24.2, 14.8, 10.02), yaw_deg=-130.0, scale=0.92, grounded=True, label="WyvernV4_HeroDocked",
    )
    # Second Wyvern V4.5 banking gracefully through the sunlit misty canyon gorge in the wide vista!
    wyv_flying = wyvern.place(
        col, (-5.0, 68.0, 30.5), yaw_deg=158.0, pitch_deg=-7.0, roll_deg=24.0,
        scale=0.92, grounded=False, label="WyvernV4_CanyonBank",
    )

    # 2d. HERO STARSHIP REPAIR GANTRY ARCH (16m x 12.5m) straddling the North-East rear flank of the salvage pad!
    # Positioned at (28.5, 22.8, 10.0) angled parallel to the Wyvern's aft fuselage so its 16m span has wide
    # clearance and its articulated hydraulic service/welding arms sweep dramatically right over the ship!
    rig.stamp("sh3_gantry_repair_arch_16m", (27.8, 22.0, 10.0), rot_deg=(0, 0, -40.0), scale=(1.15, 1.0, 1.05))
    # Secondary cargo gantry arch further up the East terrace
    rig.stamp("sh3_gantry_repair_arch_16m", (34.0, -14.0, 10.0), rot_deg=(0, 0, 90.0), mat_overrides=ov_teal)

    # 2e. TOWERING 38m SALVAGE DERRICK CRANE rising majestically over the salvage pad & gorge!
    # Anchored solidly on the East cliff bastion at (37.5, 35.5, 11.5), jib pointing South-West (-Y rotated +28 deg)
    # right out over the cantilevered salvage pad & Wyvern V4.5!
    rig.stamp("sh3_salvage_derrick_crane_38m", (37.5, 35.5, 11.5), rot_deg=(0, 0, 28.0))

    # 2f. HERO NAVIGABLE OUTER-RIM CANTINA (`sh3_cantina_vault_shell_16m`) perched on the West Cliff Edge!
    # Origin (-26.2, 4.2, 10.35) raises the dark slate floor & grate trenches cleanly 35 cm above the Z=10 cliff plateau
    # while its -2.8m sandstone skirt anchors deeply into the rock! Panoramic viewport (+Y) aims straight at Wyvern!
    cantina_origin = (-26.2, 4.2, 10.35)
    cantina_yaw = -78.0
    rig.stamp("sh3_cantina_vault_shell_16m", cantina_origin, rot_deg=(0, 0, cantina_yaw))
    cantina_rig = CanyonRig(all_cache, col, cantina_origin, yaw_deg=cantina_yaw, stats=stats)

    # 2g. Multi-Level Stepped Cliffside Market Arcades (`sh3_cliff_terrace_bazaar_16m`) flanking the Bazaar Alley!
    # West side of alley (facing East +X -> rot +90)
    rig.stamp("sh3_cliff_terrace_bazaar_16m", (-18.5, -20.0, 0.0), rot_deg=(0, 0,  90.0), mat_overrides=ov_pale)
    rig.stamp("sh3_cliff_terrace_bazaar_16m", (-18.5,  22.0, 0.0), rot_deg=(0, 0,  90.0), mat_overrides=ov_deep)
    rig.stamp("sh3_cliff_terrace_bazaar_16m", (-18.5,  46.0, 0.0), rot_deg=(0, 0,  90.0), mat_overrides=ov_teal)
    # East side of alley (facing West -X -> rot -90)
    rig.stamp("sh3_cliff_terrace_bazaar_16m", ( 18.5, -20.0, 0.0), rot_deg=(0, 0, -90.0), mat_overrides=ov_deep)
    rig.stamp("sh3_cliff_terrace_bazaar_16m", ( 18.5,  -2.0, 0.0), rot_deg=(0, 0, -90.0), mat_overrides=ov_pale)
    rig.stamp("sh3_cliff_terrace_bazaar_16m", ( 18.5,  40.0, 0.0), rot_deg=(0, 0, -90.0), mat_overrides=ov_teal)

    # 2h. Continuous Tapered 3-Storey Adobe-Steel Wind-Catcher Towers (`sh3_windcatcher_adobe_tower_16m`)!
    # ZERO stacked floor boxes — soaring organic battered towers crowning the West & East cliff terraces!
    rig.stamp("sh3_windcatcher_adobe_tower_16m", (-34.0, -24.0, 10.0), rot_deg=(0, 0,  18.0), scale=(1.08, 1.08, 1.15), mat_overrides=ov_pale)
    rig.stamp("sh3_windcatcher_adobe_tower_16m", (-34.0,  28.0, 10.0), rot_deg=(0, 0, -24.0), scale=(1.12, 1.12, 1.24), mat_overrides=ov_deep)
    rig.stamp("sh3_windcatcher_adobe_tower_16m", (-44.0,  58.0, 12.0), rot_deg=(0, 0,  35.0), scale=(1.15, 1.15, 1.28))
    rig.stamp("sh3_windcatcher_adobe_tower_16m", ( 42.0, -22.0, 11.5), rot_deg=(0, 0, -40.0), scale=(1.10, 1.10, 1.22), mat_overrides=ov_teal)
    rig.stamp("sh3_windcatcher_adobe_tower_16m", ( 44.0,  56.0, 13.0), rot_deg=(0, 0,  12.0), scale=(1.15, 1.15, 1.32), mat_overrides=ov_pale)
    rig.stamp("sh3_windcatcher_adobe_tower_16m", ( 38.0, -52.0, 10.0), rot_deg=(0, 0, -15.0), scale=(1.05, 1.05, 1.12), mat_overrides=ov_deep)

    # 2i. Crashed & Re-Purposed 16m Tilted Starship Engine Nacelle Guildhalls (`sh3_crashed_nacelle_hab_16m`)!
    rig.stamp("sh3_crashed_nacelle_hab_16m", (-32.0, -46.0, 10.0), rot_deg=(0, 0, 112.0))
    rig.stamp("sh3_crashed_nacelle_hab_16m", ( 38.0,  68.0, 12.5), rot_deg=(0, 0, -145.0), mat_overrides=ov_teal)

    # 2j. Weathered Pressurized Moisture-Cistern Silo Towers (`sh3_water_cistern_silo_14m`)!
    rig.stamp("sh3_water_cistern_silo_14m", (-38.0,  46.0, 10.5), rot_deg=(0, 0,  20.0))
    rig.stamp("sh3_water_cistern_silo_14m", ( 41.0, -38.0, 11.0), rot_deg=(0, 0, -35.0), mat_overrides=ov_teal)
    rig.stamp("sh3_water_cistern_silo_14m", (-38.0, -10.0, 10.0), rot_deg=(0, 0,  75.0))

    # 2k. Suspended Canyon Truss Skybridges (`sh3_canyon_suspension_bridge_24m`) spanning overhead!
    # Bridge 1 directly links the West Cantina Terrace across the main bazaar alley to the East Salvage Pad access!
    rig.stamp("sh3_canyon_suspension_bridge_24m", (-1.0, -7.5, 10.2), rot_deg=(0, 0, 0.0), scale=(1.15, 1.0, 1.0))
    # Bridge 2 spanning the upper northern bazaar canyon!
    rig.stamp("sh3_canyon_suspension_bridge_24m", ( 1.0,  52.0, 12.0), rot_deg=(0, 0, -4.0), scale=(1.22, 1.0, 1.0), mat_overrides=ov_teal)

    # 2l. Sweeping Tensioned Multi-Bay Catenary Bazaar Sun-Sail Canopies (`sh3_bazaar_canopy_vault_12m`)!
    # Cast gorgeous dappled golden sunlight right down the main eye-level market alley!
    rig.stamp("sh3_bazaar_canopy_vault_12m", ( 0.0, -16.5, 0.0), rot_deg=(0, 0,  0.0))
    rig.stamp("sh3_bazaar_canopy_vault_12m", ( 0.0,  -1.0, 0.0), rot_deg=(0, 0, 90.0), mat_overrides=ov_teal)
    rig.stamp("sh3_bazaar_canopy_vault_12m", ( 0.0,  15.5, 0.0), rot_deg=(0, 0,  0.0), mat_overrides=ov_deep)
    rig.stamp("sh3_bazaar_canopy_vault_12m", ( 0.0,  31.0, 0.0), rot_deg=(0, 0, 90.0))

    # =========================================================================
    # 3. NAVIGABLE OUTER-RIM CANTINA INTERIOR DRESSING (Shot 3 Stage!)
    #    100% `micro_kit_frontier` + `micro_kit` hero furniture & glowing UI!
    # =========================================================================
    # Hero Cantina Bar Modules (rot=-90 faces -X INTO the room -> barstools, brass footrail, tap towers & bottles!)
    cantina_rig.stamp("mkf_cantina_bar_module_4m", ( 3.8,  1.2, 0.0), rot_deg=(0, 0, -90.0))
    cantina_rig.stamp("mkf_cantina_bar_module_4m", ( 5.5,  4.5, 0.0), rot_deg=(0, 0,   0.0))
    # Retro-Futuristic Illuminated Bounty Jukebox glowing right beside the bar entrance!
    cantina_rig.stamp("mkf_holo_bounty_jukebox", ( 5.4, -1.5, 0.0), rot_deg=(0, 0, -52.0))
    # Cozy Curved Upholstered Dining Booths (rot=+90 opens seats, table, lantern & UI datapad INTO the room!)
    cantina_rig.stamp("mkf_padded_booth_table_4m", (-5.4, -0.3, 0.0), rot_deg=(0, 0,  90.0))
    cantina_rig.stamp("mkf_padded_booth_table_4m", (-5.4,  3.3, 0.0), rot_deg=(0, 0,  90.0))
    # Central Octagonal Holographic Bounty Tabletop Projector casting cyan glow in center floor!
    cantina_rig.stamp("mk_int_holo_pedestal", (-0.8, 2.35, 0.0), rot_deg=(0, 0, 22.5))
    # Open-riser steel staircase on rear-left climbing to the Cantina Mezzanine Balcony!
    cantina_rig.stamp("mk_stair_flight_4m", (-6.2, -3.1, 0.0), rot_deg=(0, 0, 0.0), scale=(1.0, 0.85, 0.84))
    # Wall-mounted industrial plumbing chase & equipment locker on right/rear walls
    cantina_rig.stamp("mk_int_pipe_chase_bay", (7.45, 4.95, 0.0), rot_deg=(0, 0, 90.0))
    cantina_rig.stamp("mk_int_wall_cabinet", (-2.2, -5.45, 0.0), rot_deg=(0, 0, 180.0))
    cantina_rig.stamp("mk_int_tactical_console", (0.8, -5.0, 3.98), rot_deg=(0, 0, 180.0))  # Upstairs mezzanine DJ/bounty desk!
    cantina_rig.stamp("mk_int_ergo_chair", (0.8, -3.9, 3.98), rot_deg=(0, 0, 15.0))
    # Suspended Wire-Cage Pendant Lamps hanging cleanly from the curved steel vault ribs!
    for lx, ly, lz in ((-2.4, 0.5, 5.85), (2.4, 0.5, 5.85), (-2.4, 3.8, 5.65), (2.4, 3.8, 5.65), (0.0, 2.2, 6.25)):
        cantina_rig.stamp("mk_pendant_cage_lamp", (lx, ly, lz), scale=1.12)
    # Potted Cantina Bonsai & Aeroponic Herb Cluster softening the panoramic window corner!
    cantina_rig.stamp("mkf_aeroponic_foliage_cluster", (-5.8, 5.1, 0.0), scale=0.85)
    cantina_rig.stamp("mkf_strapped_cargo_cluster", (6.2, -4.6, 0.0), rot_deg=(0, 0, 24.0), scale=0.88)
    # Exterior Cantina Entrance Terrace Deck, Steps & Neon Signage welcoming bazaar visitors!
    cantina_rig.stamp("mkf_neon_blade_sign_unit", (8.2, -3.2, 3.2), rot_deg=(0, 0, -90.0), scale=1.18)
    cantina_rig.stamp("mk_holo_sign_housing", (8.3, -1.7, 3.65), rot_deg=(0, 0, -90.0), scale=1.05)

    # =========================================================================
    # 4. HERO EYE-LEVEL CANYON BAZAAR ALLEY DRESSING (Shot 2 Stage!)
    #    Dappled sunlight, vibrant street kiosks, neon blade signs, vaporators,
    #    sculpted bonsai courtyard planter, overhead lamps, rich lived-in clutter!
    # =========================================================================
    # Sandstone terraced stairways linking ground bazaar floor up to West Cantina Terrace!
    for sz in range(5):
        rig.stamp("mkf_stone_step_riser_4m", (-15.8 - sz * 1.95, 5.5, sz * 1.98), rot_deg=(0, 0, 90.0))
    # Continuous raised sandstone market curbs flanking the bazaar main lane (X = +-11.2m)
    for ky in range(-32, 40, 4):
        if abs(ky - 5) > 3:
            rig.stamp("mkf_storm_drain_curb_4m", (-11.6, float(ky), 0.0), rot_deg=(0, 0,  90.0))
        rig.stamp("mkf_storm_drain_curb_4m", ( 11.6, float(ky), 0.0), rot_deg=(0, 0, -90.0))

    # Bustling Street Vendor Kiosks (`mkf_street_kiosk_counter_4m`) w/ UI menu screens, stools & canopies!
    kiosk_specs = [
        (-8.6, -18.2,  90.0, None),
        (-8.6, -11.5,  86.0, ov_teal),
        (-8.8,  -1.8,  92.0, ov_deep),
        (-8.8,  14.2,  90.0, None),
        (-8.6,  24.0,  88.0, ov_teal),
        ( 8.6, -16.8, -90.0, ov_deep),
        ( 8.8,  -9.6, -86.0, None),
        ( 8.6,   0.8, -92.0, ov_teal),
        ( 8.8,  12.4, -90.0, ov_deep),
        ( 8.6,  22.5, -88.0, None),
    ]
    for kx, ky, kyaw, kov in kiosk_specs:
        rig.stamp("mkf_street_kiosk_counter_4m", (kx, ky, 0.0), rot_deg=(0, 0, kyaw), mat_overrides=kov)

    # Draped Catenary Woven Canvas Shop Awnings (`mkf_catenary_awning_4m`) & Salvaged Nacelle Roof Booths!
    for ay in (-22.5, -14.8, -4.8, 10.5, 19.5):
        rig.stamp("mkf_catenary_awning_4m", (-11.8, ay, 0.6), rot_deg=(0, 0,  90.0), mat_overrides=ov_deep if int(ay) % 2 else None)
        rig.stamp("mkf_catenary_awning_4m", ( 11.8, ay + 1.2, 0.6), rot_deg=(0, 0, -90.0), mat_overrides=ov_teal if int(ay) % 2 else None)
    # Salvaged Starship Nacelle Shell vendor stall & Shanty Adobe Archways framing side alleys!
    rig.stamp("mkf_salvage_nacelle_shell_4m", (-10.8, -26.5, 0.0), rot_deg=(0, 0,  75.0))
    rig.stamp("mkf_salvage_nacelle_shell_4m", ( 10.6,  28.5, 0.0), rot_deg=(0, 0, -108.0))
    rig.stamp("mkf_adobe_arch_rib_4m", (-13.2, -13.0, 0.0), rot_deg=(0, 0,  90.0), scale=1.18)
    rig.stamp("mkf_adobe_arch_rib_4m", ( 13.2, -13.0, 0.0), rot_deg=(0, 0, -90.0), scale=1.18)
    rig.stamp("mkf_adobe_arch_rib_4m", (-13.2,   6.0, 0.0), rot_deg=(0, 0,  90.0), scale=1.18)
    rig.stamp("mkf_adobe_arch_rib_4m", ( 13.2,  16.0, 0.0), rot_deg=(0, 0, -90.0), scale=1.18)

    # Vibrant Cantilevered Neon Blade Signs (`mkf_neon_blade_sign_unit`) & Holo Signage (`mk_holo_sign_housing`)!
    # Staggered at eye-catching heights Z = 3.2..5.4 m down BOTH sides of the market alley!
    blade_specs = [
        (-10.8, -19.5, 3.4,  90.0, 1.15),
        ( 10.8, -17.0, 3.8, -90.0, 1.15),
        (-10.8, -12.0, 4.4,  90.0, 1.20),
        ( 10.8,  -9.0, 3.5, -90.0, 1.12),
        (-10.8,  -3.0, 3.8,  90.0, 1.18),
        ( 10.8,   2.5, 4.5, -90.0, 1.20),
        (-10.8,  10.0, 3.6,  90.0, 1.15),
        ( 10.8,  14.5, 4.2, -90.0, 1.18),
        (-10.8,  20.5, 4.0,  90.0, 1.15),
        ( 10.8,  25.0, 3.6, -90.0, 1.12),
    ]
    for bx, by, bz, byaw, bsc in blade_specs:
        rig.stamp("mkf_neon_blade_sign_unit", (bx, by, bz), rot_deg=(0, 0, byaw), scale=bsc)
    for hx, hy, hz, hyaw in ((-11.2, -15.5, 5.4, 0.0), (11.2, -3.8, 5.6, 0.0), (-11.2, 16.0, 5.5, 0.0)):
        rig.stamp("mk_holo_sign_housing", (hx, hy, hz), rot_deg=(0, 0, hyaw), scale=1.08)

    # HERO SUNLIT BAZAAR COURTYARD PLANTER ISLAND: Gnarled Sculpted Bonsai Tree + Curved Plaza Bench + Wayfinding Totem!
    rig.stamp("mkf_sculpted_planter_tree", ( 2.6, -13.2, 0.0), rot_deg=(0, 0,  22.0), scale=1.22)
    rig.stamp("mkf_civic_planter_bench_4m", ( 3.2, -16.2, 0.0), rot_deg=(0, 0, -25.0))
    rig.stamp("mkf_sculpted_planter_tree", (-2.8,   5.2, 0.0), rot_deg=(0, 0, 140.0), scale=1.18)
    rig.stamp("mkf_civic_planter_bench_4m", (-3.2,   2.0, 0.0), rot_deg=(0, 0,  20.0))
    rig.stamp("mkf_transit_totem_holo", (-3.8, -17.5, 0.0), rot_deg=(0, 0,  18.0))
    rig.stamp("mkf_transit_totem_holo", ( 4.2,   8.5, 0.0), rot_deg=(0, 0, -16.0))

    # Iconic Tatooine/Ferrix Atmospheric Moisture Vaporators (`mkf_atmo_condenser_fin_unit`) & Water Cistern Pods!
    vaporator_pts = [
        (-5.4, -20.5, 0.0,  12.0), ( 5.8, -19.8, 0.0, -35.0),
        (-5.8,  -5.5, 0.0,  45.0), ( 5.6,  -3.5, 0.0, -20.0),
        (-5.2,  18.0, 0.0,  15.0), ( 5.4,  19.5, 0.0, -48.0),
        (-28.0, -8.0, 10.0, 28.0), (-29.5, 19.0, 10.0, -18.0),
        ( 35.0, -4.0, 10.0, 62.0),
    ]
    for vx, vy, vz, vyaw in vaporator_pts:
        rig.stamp("mkf_atmo_condenser_fin_unit", (vx, vy, vz), rot_deg=(0, 0, vyaw), scale=1.08)

    for wx, wy, wz, wyaw in ((-6.8, -24.0, 0.0, 25.0), (7.2, -23.0, 0.0, -30.0), (-6.4, 27.0, 0.0, 15.0), (7.0, 26.5, 0.0, -45.0)):
        rig.stamp("mkf_water_cistern_pod", (wx, wy, wz), rot_deg=(0, 0, wyaw))

    # Rich Lived-In Salvage Clutter: Strapped Cargo Crates, Cable Reels & Fuel Hoses, Streetlamps, Cage Lamps & Solar Wings!
    cargo_pts = [
        (-5.6, -15.2, 0.0,  16.0), ( 6.2, -13.6, 0.0, -24.0),
        (-6.0,  -8.2, 0.0,  38.0), ( 5.8,  -6.5, 0.0, -15.0),
        (-5.8,   9.5, 0.0, -12.0), ( 6.0,  14.8, 0.0,  28.0),
        (-4.5, -26.8, 0.0,  42.0), ( 4.8, -25.5, 0.0, -32.0),
    ]
    for cx, cy, cz, cyaw in cargo_pts:
        rig.stamp("mkf_strapped_cargo_cluster", (cx, cy, cz), rot_deg=(0, 0, cyaw))
    for rx, ry, rz, ryaw in ((-4.8, -12.5, 0.0, 32.0), (5.4, -10.8, 0.0, -40.0), (-5.2, 12.2, 0.0, 18.0)):
        rig.stamp("mkf_cable_reel_and_hoses", (rx, ry, rz), rot_deg=(0, 0, ryaw))
    # Arched Streetlamp Masts lighting the bazaar avenue at twilight!
    for ly in (-25.0, -11.0, 4.0, 20.0):
        rig.stamp("mkf_street_lamp_arch_4m", (-7.0, ly, 0.0), rot_deg=(0, 0, -90.0))
        rig.stamp("mkf_street_lamp_arch_4m", ( 7.0, ly + 4.5, 0.0), rot_deg=(0, 0,  90.0))
    # Overhead Bolted Warren Truss Utility Spans + Pipe Bundles + Suspended Wire-Cage Lamps across the alley!
    for ty in (-20.0, 4.0, 22.0):
        for tx in (-8.0, -4.0, 0.0, 4.0, 8.0):
            rig.stamp("mk_warren_truss_4m", (tx, ty, 7.8), rot_deg=(0, 0, 0.0))
            rig.stamp("mk_pipe_bundle_4m", (tx, ty + 0.55, 7.15), rot_deg=(0, 0, 0.0))
        for lx in (-4.8, 0.0, 4.8):
            rig.stamp("mk_pendant_cage_lamp", (lx, ty, 7.25), scale=1.22)
    # Recessed Alley Grated Drainage Trenches along the canyon bazaar street centerline!
    for gy in range(-28, 32, 4):
        rig.stamp("mk_int_grate_trench_4m", (-0.5, float(gy), 0.015), rot_deg=(0, 0, 90.0))

    # Upper Cliffside Shanty Patches, Storm-Shutter Windows, Solar Wings, Comms Dishes & Radars!
    for sy in (-28.0, -12.0, 20.0, 38.0):
        rig.stamp("mkf_solar_wing_panel_4m", (-32.0, sy, 10.0), rot_deg=(0, 0,  65.0))
        rig.stamp("mkf_solar_wing_panel_4m", ( 38.0, sy + 6.0, 11.5), rot_deg=(0, 0, -70.0))
    rig.stamp("mk_comms_dish_assembly", (-35.0, -24.0, 27.5), rot_deg=(0, 0, 30.0), scale=1.25)
    rig.stamp("mk_phased_radar_panel", ( 42.0, -22.0, 28.5), rot_deg=(0, 0, -45.0), scale=1.25)
    rig.stamp("mk_sensor_mast_tall", (-26.0, 4.0, 17.6), rot_deg=(0, 0, 0.0), scale=1.2)
    rig.stamp("mk_turbine_exhaust_unit", (-28.5, -16.0, 11.5), rot_deg=(0, 0, 90.0), scale=1.15)
    rig.stamp("mk_cryo_sphere_cluster", (-30.0, 18.5, 10.0), rot_deg=(0, 0, 35.0))
    # Corrugated shanty annexes & shuttered windows tucked along mid-cliff ledges for lived-in micro density
    for cx, cy, cz, cyaw in (
        (-29.0, -14.0, 10.0, 90.0), (-29.0, 18.0, 10.0, 90.0),
        ( 35.5, -18.0, 10.0, -90.0), ( 35.5, 44.0, 12.0, -90.0),
    ):
        rig.stamp("mkf_corrugated_patch_4m", (cx, cy, cz), rot_deg=(0, 0, cyaw))
        rig.stamp("mkf_shutter_window_4m", (cx, cy + 4.0, cz + 0.6), rot_deg=(0, 0, cyaw))
        rig.stamp("mkf_crew_bunk_pod_4m", (cx - (2.0 if cx < 0 else -2.0), cy + 2.0, cz), rot_deg=(0, 0, cyaw))

    # =========================================================================
    # 5. HERO MECHANIC BAY OVERLOOK PLATFORM (Shot 4 Stage!)
    #    Perched right beside the docked Wyvern V4.5 on the South-West rim of
    #    the cantilevered salvage pad (`Z = 10.0 m`) overlooking the canyon drop!
    # =========================================================================
    # Cantilevered steel service catwalk deck apron extending from South-West corner of salvage pad (X=10..19, Y=-2..+6)
    mech_rig = CanyonRig(all_cache, col, (14.2, 2.2, 10.0), yaw_deg=0.0, stats=stats)
    # Grated walkable steel overlook platform supported on heavy steel trusses & diagonal blast braces!
    for gx in (-2.0, 2.0):
        for gy in (-2.0, 2.0):
            mech_rig.stamp("mk_warren_truss_4m", (gx, gy, -0.65), rot_deg=(0, 0, 0.0))
            mech_rig.stamp("mk_catwalk_grate_4m", (gx, gy, 0.02), rot_deg=(0, 0, 0.0), scale=(1.0, 1.45, 1.0))
    mech_rig.stamp("mk_diag_blast_brace_4m", (-2.2, -3.2, -3.4), rot_deg=(0, 0, 180.0), scale=1.15)
    mech_rig.stamp("mk_diag_blast_brace_4m", ( 2.2, -3.2, -3.4), rot_deg=(0, 0, 180.0), scale=1.15)
    # Safety railings & strobe bollards guarding the dramatic 10m canyon drop-off!
    mech_rig.stamp("mk_safety_rail_4m", (-4.0, -1.0, 0.04), rot_deg=(0, 0,  90.0))
    mech_rig.stamp("mk_safety_rail_4m", (-4.0,  2.8, 0.04), rot_deg=(0, 0,  90.0))
    mech_rig.stamp("mk_safety_rail_4m", (-1.8, -3.6, 0.04), rot_deg=(0, 0,   0.0))
    mech_rig.stamp("mk_safety_rail_4m", ( 2.2, -3.6, 0.04), rot_deg=(0, 0,   0.0))
    mech_rig.stamp("mk_deck_strobe_bollard", (-3.6, 4.4, 0.02))
    mech_rig.stamp("mk_deck_strobe_bollard", ( 3.8, -3.2, 0.02))

    # Close-Up Hero Mechanic Bay Hardware (Crisp OLED `hull_diag` screens, tool workbench, crates, fuel hoses, floods!):
    # 1. Mechanic Tool Workbench (angled toward camera & Wyvern) w/ pegboard tools, vice, thruster part & OLED screen!
    mech_rig.stamp("mkf_tool_workbench_4m", (-1.4, 2.2, 0.02), rot_deg=(0, 0, -45.0))
    # 2. Tactical Diagnostic Console (crisp 3-screen `ui_screens_atlas` OLEDs aimed cleanly at Shot 4 camera!) + chair!
    mech_rig.stamp("mk_int_tactical_console", ( 3.2, 2.1, 0.02), rot_deg=(0, 0, -38.0))
    mech_rig.stamp("mk_int_ergo_chair", ( 2.2, 0.85, 0.02), rot_deg=(0, 0, -28.0))
    # 3. Industrial Cable Reel & Coiled Red Fuel Transfer Hoses + Strapped Salvage Cargo Crates + Cryo Spheres!
    mech_rig.stamp("mkf_cable_reel_and_hoses", ( 0.6, 3.8, 0.02), rot_deg=(0, 0, -22.0))
    mech_rig.stamp("mkf_strapped_cargo_cluster", (-3.2, 0.0, 0.02), rot_deg=(0, 0, 18.0))
    mech_rig.stamp("mkf_strapped_cargo_cluster", ( 5.6, 0.8, 0.02), rot_deg=(0, 0, -35.0))
    mech_rig.stamp("mk_cryo_sphere_cluster", ( 7.2, -1.6, 0.02), rot_deg=(0, 0, 15.0))
    # 4. Quad-LED Floodlight Banks & Switchgear illuminating the docked Wyvern V4.5!
    mech_rig.stamp("mk_floodlight_bank", (-3.0, 3.8, 0.02), rot_deg=(0, 0, -135.0), scale=1.18)
    mech_rig.stamp("mk_floodlight_bank", ( 4.4, -2.6, 0.02), rot_deg=(0, 0, -155.0), scale=1.15)
    mech_rig.stamp("mk_switchgear_box", ( 4.8, -0.8, 0.02), rot_deg=(0, 0, 45.0))
    # 5. Walkable Pad Approach Taxiway Guide Strips & Recessed Mag-Lock Pit on the Salvage Deck!
    rig.stamp("mk_taxiway_guide_strip", (16.5,  8.5, 10.03), rot_deg=(0, 0,  42.0))
    rig.stamp("mk_taxiway_guide_strip", (19.0,  6.2, 10.03), rot_deg=(0, 0,  42.0))
    rig.stamp("mk_maglock_deck_pit",    (15.2, 14.0, 10.02), rot_deg=(0, 0,  22.5))

    return {
        "terrain": t_info,
        "cantina_rig": cantina_rig,
        "mech_rig": mech_rig,
        "wyvern_tris": wyvern.tris * (len(wyv_docked) > 0) + wyvern.tris * (len(wyv_flying) > 0),
        "wyvern_single_tris": wyvern.tris,
        "macro_instances": stats["macro_inst"],
        "micro_instances": stats["micro_inst"],
        "macro_instanced_tris": stats["macro_tris"],
        "micro_instanced_tris": stats["micro_tris"],
        "unique_parts_placed": len(stats["parts_used"]),
    }


# ---------------------------------------------------------------------------
# Cycles OptiX Render, Camera & Cinematic Desert Lighting Helpers
# ---------------------------------------------------------------------------
def configure_render(
    scene: bpy.types.Scene,
    width: int = 1600,
    height: int = 900,
    samples: int = 96,
    exposure: float = 0.0,
) -> dict[str, Any]:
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
    cam_data = bpy.data.cameras.new("Sh3Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.10
    cam_data.clip_end = 3500.0
    cam_obj = bpy.data.objects.new("Sh3Cam", cam_data)
    cam_obj.location = Vector(eye)
    cam_obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


def add_light(
    col: bpy.types.Collection,
    name: str,
    ltype: str,
    loc,
    energy: float,
    color=(1.0, 1.0, 1.0),
    size: float = 1.0,
    size_y: float | None = None,
    spot_deg: float = 78.0,
    spot_blend: float = 0.45,
    angle_deg: float = 1.2,
    target=None,
    visible_glossy: bool = True,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy = energy
    ld.color = color
    if ltype == "AREA":
        if size_y is not None:
            ld.shape = "RECTANGLE"
            ld.size = size
            ld.size_y = size_y
        else:
            ld.size = size
    elif ltype == "POINT":
        ld.shadow_soft_size = size
    elif ltype == "SPOT":
        ld.shadow_soft_size = size
        ld.spot_size = math.radians(spot_deg)
        ld.spot_blend = spot_blend
    elif ltype == "SUN":
        ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    lo.location = Vector(loc)
    if target is not None:
        lo.rotation_euler = (Vector(target) - lo.location).to_track_quat("-Z", "Y").to_euler()
    if not visible_glossy:
        try:
            lo.visible_glossy = False
            lo.visible_transmission = False
        except Exception:
            pass
    col.objects.link(lo)
    return lo


def set_desert_world(
    scene: bpy.types.Scene,
    *,
    horizon_col: tuple[float, float, float],
    mid_col: tuple[float, float, float],
    zenith_col: tuple[float, float, float],
    ground_col: tuple[float, float, float],
    strength: float = 0.72,
    haze_density: float = 0.0,
    haze_color: tuple[float, float, float] = (0.94, 0.72, 0.48),
    haze_center: tuple[float, float, float] = (0.0, 110.0, 55.0),
    haze_size: tuple[float, float, float] = (650.0, 460.0, 220.0),
    haze_anisotropy: float = 0.65,
) -> bpy.types.Object | None:
    world = bpy.data.worlds.new("Sh3World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = -0.10
    mr.inputs["From Max"].default_value = 0.65
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*ground_col, 1.0)
    e1 = ramp.color_ramp.elements.new(0.18)
    e1.color = (*horizon_col, 1.0)
    e2 = ramp.color_ramp.elements.new(0.45)
    e2.color = (*mid_col, 1.0)
    ramp.color_ramp.elements[1].position = 0.88
    ramp.color_ramp.elements[1].color = (*zenith_col, 1.0)

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Remove any prior haze box
    old_haze = bpy.data.objects.get("SH3_DesertHazeBox")
    if old_haze is not None:
        bpy.data.objects.remove(old_haze, do_unlink=True)

    if haze_density > 1e-7:
        scene.cycles.volume_step_rate = 5.0
        scene.cycles.volume_max_steps = 16
        mat = bpy.data.materials.new("SH3_DesertHazeMat")
        mat.use_nodes = True
        mnt = mat.node_tree
        mnt.nodes.clear()
        mout = mnt.nodes.new("ShaderNodeOutputMaterial")
        vol = mnt.nodes.new("ShaderNodeVolumeScatter")
        vol.inputs["Color"].default_value = (*haze_color, 1.0)
        vol.inputs["Density"].default_value = float(haze_density)
        vol.inputs["Anisotropy"].default_value = float(haze_anisotropy)
        mnt.links.new(vol.outputs["Volume"], mout.inputs["Volume"])

        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        me = bpy.data.meshes.new("SH3_DesertHazeBox")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat)
        vobj = bpy.data.objects.new("SH3_DesertHazeBox", me)
        vobj.location = Vector(haze_center)
        vobj.scale = Vector(haze_size)
        scene.collection.objects.link(vobj)
        return vobj
    return None


def clear_lights_collection(scene: bpy.types.Scene, name: str = "Sh3Lights") -> bpy.types.Collection:
    old = bpy.data.collections.get(name)
    if old is not None:
        for o in list(old.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        if old.name in scene.collection.children:
            scene.collection.children.unlink(old)
        bpy.data.collections.remove(old)
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col


def setup_golden_hour_lighting(
    scene: bpy.types.Scene,
    cantina_rig: CanyonRig,
    haze_density: float = 0.00055,
) -> bpy.types.Object | None:
    """Dramatic low-angle golden-hour desert sun raking across red sandstone cliffs + warm practicals."""
    lcol = clear_lights_collection(scene, "Sh3Lights")
    haze_obj = set_desert_world(
        scene,
        horizon_col=(1.00, 0.68, 0.36),
        mid_col=(0.48, 0.64, 0.86),
        zenith_col=(0.08, 0.22, 0.56),
        ground_col=(0.28, 0.15, 0.08),
        strength=0.78,
        haze_density=haze_density,
        haze_color=(0.98, 0.76, 0.48),
        haze_center=(0.0, 120.0, 56.0),
        haze_size=(620.0, 380.0, 210.0),
        haze_anisotropy=0.68,
    )
    # Raking Golden-Hour Desert Sun coming from West-South-West (low ~24 deg elevation -> long dramatic canyon shadows
    # & blazing golden light hitting the East red sandstone cliffs + docked Wyvern V4.5 + catenary sun-sail gaps!)
    add_light(lcol, "DesertGoldenSun", "SUN", (-180, -90, 96), energy=6.2, color=(1.0, 0.78, 0.48),
              angle_deg=1.35, target=(20.0, 14.0, 8.0))
    # Subtle cool desert sky rim-fill from opposite zenith so shadowed market stalls & metal bevels stay rich & legible
    add_light(lcol, "DesertSkyBounce", "SUN", (160, 80, 140), energy=0.85, color=(0.56, 0.74, 1.0),
              angle_deg=9.0, target=(0.0, 0.0, 5.0))

    # Warm Bazaar Alley Practical Lantern Pools under the shaded sun-sails & suspension skybridge!
    for i, (px, py, pz, en, col_rgb) in enumerate((
        ( 0.0, -16.5, 4.0, 2800.0, (1.00, 0.68, 0.28)),
        ( 0.0,  -7.5, 6.4, 3400.0, (1.00, 0.64, 0.24)),
        ( 0.0,  -1.0, 4.0, 2800.0, (1.00, 0.70, 0.30)),
        ( 0.0,  15.5, 4.0, 2800.0, (1.00, 0.66, 0.26)),
        (-8.2, -14.0, 3.2, 1600.0, (0.16, 0.90, 1.00)),
        ( 8.2, -10.5, 3.2, 1600.0, (1.00, 0.26, 0.56)),
        (-8.2,   2.0, 3.2, 1600.0, (1.00, 0.62, 0.18)),
        ( 8.2,   8.0, 3.2, 1600.0, (0.16, 0.90, 1.00)),
    )):
        add_light(lcol, f"AlleyLamp_{i}", "POINT", (px, py, pz), energy=en, color=col_rgb, size=0.65)

    # Salvage Pad & Mechanic Bay Work Floodlights highlighting the docked Wyvern V4.5!
    add_light(lcol, "PadFlood_W", "SPOT", (13.0, 4.5, 16.5), energy=26000.0, color=(1.00, 0.88, 0.68),
              size=1.2, spot_deg=76.0, spot_blend=0.50, target=(24.0, 14.5, 11.2))
    add_light(lcol, "PadFlood_Gantry", "SPOT", (27.5, 21.5, 20.5), energy=34000.0, color=(0.84, 0.94, 1.00),
              size=1.4, spot_deg=82.0, spot_blend=0.55, target=(23.8, 14.5, 11.5))

    # Atmospheric Outer-Rim Cantina Interior Practical Lighting (visible_glossy=False -> ZERO glass orbs!)
    for idx, (lx, ly, lz, en, rgb, sz) in enumerate((
        (-5.2, -0.3, 2.45,  520.0, (1.00, 0.54, 0.14), 0.45),  # Mid booth warm amber backlight
        (-5.2,  3.3, 2.45,  520.0, (1.00, 0.56, 0.16), 0.45),  # Front booth warm amber backlight
        ( 2.6,  1.2, 2.35,  720.0, (1.00, 0.68, 0.28), 0.65),  # Cantina bar warm amber glow
        ( 5.0,  3.8, 2.35,  560.0, (1.00, 0.64, 0.24), 0.55),  # Corner bar glow
        (-0.8,  2.35, 1.55, 420.0, (0.12, 0.90, 1.00), 0.42),  # Central cyan holo-projector pool!
        ( 4.8, -1.5, 1.65,  380.0, (1.00, 0.22, 0.54), 0.40),  # Magenta/amber jukebox glow!
        ( 0.0, -1.5, 5.20,  320.0, (1.00, 0.80, 0.52), 1.40),  # Subtle moody vault ceiling fill
    )):
        wpos = cantina_rig.to_world(lx, ly, lz)
        add_light(lcol, f"CantinaInt_{idx}", "POINT", wpos, energy=en, color=rgb, size=sz, visible_glossy=False)

    # Subtle moody directional cantina fill from rear mezzanine (ZERO white glass glare!)
    add_light(
        lcol, "CantinaFillArea", "AREA",
        cantina_rig.to_world(-0.6, -4.0, 3.5), energy=220.0, color=(1.00, 0.82, 0.58),
        size=4.0, size_y=1.4, target=cantina_rig.to_world(0.8, 2.2, 1.0), visible_glossy=False,
    )
    return haze_obj


def boost_materials_for_twilight() -> None:
    """Boosts emissive window, neon sign, and strobe strengths cleanly in-place for Blue-Hour Shot 5!"""
    for mat in bpy.data.materials:
        if not mat.use_nodes or mat.node_tree is None:
            continue
        mlow = mat.name.lower()
        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                es = node.inputs.get("Emission Strength")
                if es is not None and not es.is_linked and es.default_value > 0.1:
                    if "win_warm" in mlow or "win_cyan" in mlow:
                        es.default_value = 11.5
                    elif "sign" in mlow or "ui" in mlow:
                        es.default_value = 7.2
                    elif "red" in mlow or "magenta" in mlow or "cyan" in mlow or "amber" in mlow or "warm" in mlow or "engine" in mlow:
                        es.default_value = max(es.default_value * 2.2, 14.0)
            elif node.type == "MAP_RANGE" and ("win_warm" in mlow or "win_cyan" in mlow):
                node.inputs["To Min"].default_value = 5.5
                node.inputs["To Max"].default_value = 13.5


def setup_twilight_lighting(scene: bpy.types.Scene, cantina_rig: CanyonRig) -> bpy.types.Object | None:
    """Blue-hour desert twilight sky w/ glowing amber windows, cyan/magenta bazaar neon & crimson pad strobes!"""
    lcol = clear_lights_collection(scene, "Sh3Lights")
    boost_materials_for_twilight()

    haze_obj = set_desert_world(
        scene,
        horizon_col=(0.56, 0.24, 0.14),   # Smoldering burnt-amber post-sunset horizon ribbon
        mid_col=(0.07, 0.13, 0.30),       # Deep desert cobalt blue-hour mid-sky
        zenith_col=(0.012, 0.022, 0.068), # Rich starlit indigo zenith
        ground_col=(0.02, 0.018, 0.028),
        strength=0.46,
        haze_density=0.00052,
        haze_color=(0.30, 0.42, 0.68),
        haze_center=(0.0, 95.0, 52.0),
        haze_size=(640.0, 420.0, 210.0),
        haze_anisotropy=0.68,
    )
    # Cool blue-hour twilight moonlight key + faint warm post-sunset rim skimming the canyon crests & hull ribs!
    add_light(lcol, "TwilightMoonKey", "SUN", (160, -110, 120), energy=1.35, color=(0.48, 0.68, 1.00),
              angle_deg=3.5, target=(-10.0, 15.0, 12.0))
    add_light(lcol, "TwilightSunsetRim", "SUN", (-220, 180, 42), energy=1.65, color=(1.00, 0.46, 0.16),
              angle_deg=4.2, target=(10.0, 0.0, 18.0))

    # Dramatic Bazaar Alley Amber, Cyan & Magenta Neon Practical Pools glowing up through the sun-sails!
    twi_pools = [
        (  0.0, -24.0,  6.5, 42000.0, (1.00, 0.54, 0.14)),
        (  0.0, -14.0,  5.5, 38000.0, (0.12, 0.90, 1.00)),
        (  0.0,  -4.0,  6.0, 44000.0, (1.00, 0.20, 0.56)),
        (  0.0,  10.0,  6.0, 42000.0, (1.00, 0.58, 0.16)),
        (  0.0,  26.0,  6.5, 46000.0, (0.14, 0.92, 1.00)),
        (  0.0,  46.0,  8.5, 48000.0, (1.00, 0.52, 0.14)),
        (-22.0,   4.0, 14.5, 42000.0, (1.00, 0.62, 0.20)),  # Warm Cantina panoramic glow!
        (-32.0, -24.0, 18.0, 26000.0, (1.00, 0.58, 0.18)),  # West Windcatcher glow
        (-32.0, -44.0, 15.5, 32000.0, (1.00, 0.54, 0.16)),  # Crashed Nacelle Guildhall glow!
        ( 24.0,  14.0, 18.5, 58000.0, (0.18, 0.88, 1.00)),  # Salvage Pad & Wyvern cool gantry flood!
        ( 16.0,  10.0, 12.2, 22000.0, (1.00, 0.16, 0.10)),  # Crimson landing-pad perimeter strobe wash!
        ( 35.0,  34.0, 26.0, 36000.0, (1.00, 0.64, 0.22)),  # 38m Salvage Derrick cab & boom floods!
    ]
    for i, (px, py, pz, en, col_rgb) in enumerate(twi_pools):
        add_light(lcol, f"TwiPool_{i}", "POINT", (px, py, pz), energy=en, color=col_rgb, size=2.4)

    # Focused spotlight sculpting the docked Wyvern V4.5 & repair gantry on the cantilevered pad
    add_light(lcol, "TwiPadSpot", "SPOT", (28.0, 23.0, 22.0), energy=85000.0, color=(1.00, 0.86, 0.62),
              size=1.8, spot_deg=78.0, spot_blend=0.50, target=(24.0, 14.5, 11.2))
    return haze_obj


# ---------------------------------------------------------------------------
# Main 5-Shot Pipeline on Live NVIDIA L4 OptiX GPU
# ---------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(description="Compose & render Frontier Shanty & Salvage Bazaar v3 (5 OptiX shots).")
    parser.add_argument("--samples", type=int, default=96)
    parser.add_argument("--only", type=str, default="", help="Comma-separated render IDs (1..5)")
    parser.add_argument("--export-glbs", action="store_true", help="Also re-export the 12 shanty_v3 macro GLBs")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(argv)
    only_set = {s.strip() for s in args.only.split(",") if s.strip()} if args.only else {"1", "2", "3", "4", "5"}

    t_all = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # 1. Build unified 42-slot Shanty v3 PBR materials + ALL 80 micro_kit + micro_kit_frontier parts + ALL 12 macro modules!
    t0 = time.time()
    mats = sh3.build_sh3_materials("frontier_arid", twilight=False)

    print("[preview_shanty_v3] Building unified 80-part micro_kit (50) + micro_kit_frontier (30) cache...", flush=True)
    micro_cache, _ = mkf.build_combined_80_cache(theme="frontier_arid", theme_mats=mats, verbose=False)
    micro_unique_tris = sum(mk._mesh_tri_count(m) for m in micro_cache.values())
    print(f"[preview_shanty_v3] 80 micro-parts ready: {micro_unique_tris:,d} unique tris ({time.time() - t0:.1f}s)", flush=True)

    t1 = time.time()
    print("[preview_shanty_v3] Building 12 Shanty v3 multi-floor macro salvaged-architecture modules...", flush=True)
    export_dir = OUT_DIR if args.export_glbs else None
    macro_cache, macro_manifest = sh3.build_shanty_v3_cache(mats, export_dir=export_dir, verbose=False)
    macro_unique_tris = macro_manifest["total_unique_macro_tris"]
    print(f"[preview_shanty_v3] 12 macro modules ready: {macro_unique_tris:,d} unique tris ({time.time() - t1:.1f}s)", flush=True)

    all_cache: dict[str, bpy.types.Mesh] = {}
    all_cache.update(micro_cache)
    all_cache.update(macro_cache)

    # 2. Compose the full 280m x 200m Terraced Desert Canyon Salvage Bazaar!
    t2 = time.time()
    sc = bpy.context.scene
    wyvern = WyvernLoader()
    comp_stats = compose_shanty_v3_bazaar(sc, all_cache, mats, wyvern)
    total_instanced_tris = (
        comp_stats["macro_instanced_tris"]
        + comp_stats["micro_instanced_tris"]
        + comp_stats["wyvern_tris"]
        + comp_stats["terrain"]["terrain_tris"]
    )
    print(
        f"[preview_shanty_v3] Composed canyon bazaar in {time.time() - t2:.1f}s: "
        f"{comp_stats['macro_instances']} macro inst ({comp_stats['macro_instanced_tris']:,d} tris) + "
        f"{comp_stats['micro_instances']} micro inst ({comp_stats['micro_instanced_tris']:,d} tris) + "
        f"2 Wyverns ({comp_stats['wyvern_tris']:,d} tris) = {total_instanced_tris:,d} total instanced tris!",
        flush=True,
    )

    cantina_rig: CanyonRig = comp_stats["cantina_rig"]
    render_report: dict[str, Any] = {
        "scene": "Frontier_Shanty_Salvage_Bazaar_v3",
        "samples": args.samples,
        "resolution": [1600, 900],
        "unique_macro_modules": len(macro_cache),
        "unique_macro_tris": macro_unique_tris,
        "unique_micro_parts_loaded": len(micro_cache),
        "unique_micro_tris": micro_unique_tris,
        "unique_parts_placed": comp_stats["unique_parts_placed"],
        "macro_instances": comp_stats["macro_instances"],
        "micro_instances": comp_stats["micro_instances"],
        "macro_instanced_tris": comp_stats["macro_instanced_tris"],
        "micro_instanced_tris": comp_stats["micro_instanced_tris"],
        "wyvern_instanced_tris": comp_stats["wyvern_tris"],
        "terrain_tris": comp_stats["terrain"]["terrain_tris"],
        "total_instanced_tris": total_instanced_tris,
        "renders": {},
    }

    # --- GOLDEN-HOUR SHOTS (1, 2, 3, 4) ---
    if any(k in only_set for k in ("1", "2", "3", "4")):
        haze_obj = setup_golden_hour_lighting(sc, cantina_rig, haze_density=0.00050)

        # SHOT 1: Grand Golden-Hour Wide Vista across the 280m Canyon Gorge!
        if "1" in only_set:
            tr = time.time()
            p1 = os.path.join(OUT_DIR, "sh3_1_canyon_bazaar_grand_vista.jpg")
            if haze_obj is not None:
                haze_obj.location = Vector((0.0, 125.0, 56.0))
                haze_obj.scale = Vector((620.0, 380.0, 210.0))
            configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.02)
            set_camera(sc, eye=(-36.0, -76.0, 29.5), target=(6.5, 16.0, 12.0), lens=23.0)
            sc.render.filepath = p1
            bpy.ops.render.render(write_still=True)
            dt = round(time.time() - tr, 2)
            print(f"[preview_shanty_v3] [1/5] Saved {p1} in {dt}s", flush=True)
            render_report["renders"]["sh3_1_canyon_bazaar_grand_vista.jpg"] = {"elapsed_s": dt}

        # SHOT 2: Human Eye-Level (z=1.7m) Shaded Canyon Bazaar Market Alley!
        if "2" in only_set:
            tr = time.time()
            p2 = os.path.join(OUT_DIR, "sh3_2_eyelevel_bazaar_alley.jpg")
            # Push volume haze slightly down-canyon so foreground alley contrast & signage stay razor-sharp!
            if haze_obj is not None:
                haze_obj.location = Vector((0.0, 165.0, 56.0))
                haze_obj.scale = Vector((620.0, 280.0, 210.0))
            configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.14)
            set_camera(sc, eye=(-1.6, -24.8, 1.72), target=(0.8, 26.0, 6.2), lens=21.0)
            sc.render.filepath = p2
            bpy.ops.render.render(write_still=True)
            dt = round(time.time() - tr, 2)
            print(f"[preview_shanty_v3] [2/5] Saved {p2} in {dt}s", flush=True)
            render_report["renders"]["sh3_2_eyelevel_bazaar_alley.jpg"] = {"elapsed_s": dt}

        # SHOT 3: Atmospheric Navigable Outer-Rim Cantina Interior looking out at Wyvern V4.5 & Red Cliffs!
        if "3" in only_set:
            tr = time.time()
            p3 = os.path.join(OUT_DIR, "sh3_3_salvage_cantina_interior.jpg")
            # Keep atmospheric haze box cleanly outside the Cantina room so interior contrast is razor-crisp!
            if haze_obj is not None:
                haze_obj.location = Vector((120.0, 180.0, 56.0))
                haze_obj.scale = Vector((420.0, 280.0, 210.0))
            configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.04)
            cam_eye = cantina_rig.to_world(-1.05, -4.25, 1.92)
            cam_tgt = cantina_rig.to_world( 0.40, 24.0,  2.15)
            set_camera(sc, eye=cam_eye, target=cam_tgt, lens=18.2)
            sc.render.filepath = p3
            bpy.ops.render.render(write_still=True)
            dt = round(time.time() - tr, 2)
            print(f"[preview_shanty_v3] [3/5] Saved {p3} in {dt}s", flush=True)
            render_report["renders"]["sh3_3_salvage_cantina_interior.jpg"] = {"elapsed_s": dt}

        # SHOT 4: Cantilevered Starship Repair Gantry & Mechanic Bay Overlook beside Docked Wyvern V4.5!
        if "4" in only_set:
            tr = time.time()
            p4 = os.path.join(OUT_DIR, "sh3_4_mechanic_bay_overlook.jpg")
            if haze_obj is not None:
                haze_obj.location = Vector((0.0, 165.0, 56.0))
                haze_obj.scale = Vector((620.0, 280.0, 210.0))
            configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.04)
            set_camera(sc, eye=(10.2, -0.6, 13.55), target=(24.8, 16.2, 13.4), lens=19.5)
            sc.render.filepath = p4
            bpy.ops.render.render(write_still=True)
            dt = round(time.time() - tr, 2)
            print(f"[preview_shanty_v3] [4/5] Saved {p4} in {dt}s", flush=True)
            render_report["renders"]["sh3_4_mechanic_bay_overlook.jpg"] = {"elapsed_s": dt}

    # --- SHOT 5: BLUE-HOUR TWILIGHT CANYON NEON PANORAMA ---
    if "5" in only_set:
        tr = time.time()
        p5 = os.path.join(OUT_DIR, "sh3_5_twilight_canyon_neon.jpg")
        setup_twilight_lighting(sc, cantina_rig)
        configure_render(sc, width=1600, height=900, samples=args.samples, exposure=0.14)
        set_camera(sc, eye=(22.0, -76.0, 27.5), target=(-2.5, 14.0, 11.2), lens=21.5)
        sc.render.filepath = p5
        bpy.ops.render.render(write_still=True)
        dt = round(time.time() - tr, 2)
        print(f"[preview_shanty_v3] [5/5] Saved {p5} in {dt}s", flush=True)
        render_report["renders"]["sh3_5_twilight_canyon_neon.jpg"] = {"elapsed_s": dt}

    render_report["total_elapsed_s"] = round(time.time() - t_all, 2)
    rpath = os.path.join(OUT_DIR, "shanty_v3_render_report.json")
    with open(rpath, "w", encoding="utf-8") as fh:
        json.dump(render_report, fh, indent=2)
    print(f"[preview_shanty_v3] ALL DONE in {render_report['total_elapsed_s']}s -> {rpath}", flush=True)


if __name__ == "__main__":
    main()
