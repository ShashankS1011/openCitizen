"""Grand-Scale Vertical Outer-Rim Shanty & Salvage Bazaar v2 Composer (`shanty_v2`).

Assembles our 26 ultra-detailed high-poly Nanite components (450,000+ unique tris) via zero-copy
Blender mesh instancing into:
  1. `compose_mos_karran_bazaar` (250m x 200m terraced vertical desert/rain/snow canyon town):
     - Sculpted enveloping canyon mesa amphitheater (ZERO flat void horizons!)
     - 2-to-3 storey stepped adobe + salvaged-starship-nacelle terraces breaking grid monotony
       with rotated hillside wings (+/-14..24 deg), staggered rooflines & cantilevered balconies
     - 3 towering 32m Atmospheric Condenser & Ion-Collector Spires dominating the skyline
     - Elevated rusted sky-bridges, multi-layer catenary bazaar canopies, glowing holo-banners &
       sweeping Bezier power cables spanning the shaded bazaar canyon
     - Grand 24m canyon starport pad (PAD 01 — ZERO 'H'!) with our real sculpted 171k-tri
       Wyvern hero starship (`SourceAssets/generated/ship_v4/ship.glb`) landed on deck!
  2. `compose_cantina_and_garage_interior`:
     - Watertight double-room navigable interior linking the Moody Outer-Rim Smuggler Cantina
       directly through an open salvaged bulkhead arch (`sh2_hull_arch_portal_4m`) into the
       Starship Salvage & Droid Repair Garage (overhead thruster hoist, crisp UI diagnostic benches,
       real 3D oil-stained floor grates, curved salvaged-hull vault ceiling ribs!).
"""

from __future__ import annotations

import math
import os
import sys
from typing import Any, Sequence

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import shanty_v2_components as sh2  # noqa: E402
from loc_kit.geom import GRID_H, GRID_M, PROJECT  # noqa: E402

WYVERN_GLB = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4", "ship.glb")


# ==============================================================================================
# 1. Zero-Copy Cached Mesh & Per-Biome Material Instancing Library
# ==============================================================================================

class Sh2ComponentCache:
    """Builds each of the 26 ultra-detailed meshes once and instances them with biome-specific PBR."""

    def __init__(self, base_biome: str = "kharis") -> None:
        self.base_biome = base_biome
        self.meshes: dict[str, bpy.types.Mesh] = {}
        self.meta: dict[str, dict[str, Any]] = {}
        self.tris: dict[str, int] = {}
        self.slot_names: dict[str, list[str]] = {}
        self._counter = 0

    def ensure_all(self) -> None:
        for name in sh2.SH2_COMPONENTS.keys():
            self.ensure(name)

    def ensure(self, name: str) -> bpy.types.Mesh:
        if name in self.meshes:
            return self.meshes[name]
        obj, col_obj, meta = sh2.build_sh2_component(name, biome=self.base_biome)
        mesh = obj.data
        mesh.use_fake_user = True
        self.meshes[name] = mesh
        self.meta[name] = meta
        self.tris[name] = int(meta["triangles"])
        self.slot_names[name] = list(meta["material_slots"])

        bpy.data.objects.remove(obj, do_unlink=True)
        if col_obj is not None:
            cm = col_obj.data
            bpy.data.objects.remove(col_obj, do_unlink=True)
            if cm.users == 0:
                bpy.data.meshes.remove(cm)
        return mesh

    def place(
        self,
        col: bpy.types.Collection,
        name: str,
        loc: tuple[float, float, float],
        *,
        yaw_deg: float = 0.0,
        pitch_deg: float = 0.0,
        roll_deg: float = 0.0,
        scale: float | tuple[float, float, float] = 1.0,
        biome: str = "kharis",
        interior: bool = False,
    ) -> bpy.types.Object:
        mesh = self.ensure(name)
        self._counter += 1
        obj = bpy.data.objects.new(f"{name}_{self._counter:04d}", mesh)
        obj.location = Vector(loc)
        obj.rotation_euler = Euler(
            (math.radians(pitch_deg), math.radians(roll_deg), math.radians(yaw_deg)),
            "XYZ",
        )
        if isinstance(scale, (int, float)):
            obj.scale = Vector((float(scale), float(scale), float(scale)))
        else:
            obj.scale = Vector(scale)
        col.objects.link(obj)

        # Apply biome/interior PBR overrides cleanly per instance
        slots = self.slot_names[name]
        for idx, slot_name in enumerate(slots):
            if idx < len(obj.material_slots):
                obj.material_slots[idx].link = "OBJECT"
                obj.material_slots[idx].material = sh2.get_sh2_material(slot_name, biome=biome, interior=interior)
        return obj


# ==============================================================================================
# 2. Real Sculpted 171k-tri Wyvern Starship Importer (PAD 01 Hero Scale Anchor!)
# ==============================================================================================

def place_wyvern_on_pad(
    col: bpy.types.Collection,
    pad_center: tuple[float, float, float],
    *,
    yaw_deg: float = -34.0,
    target_length_m: float = 16.5,
    biome: str = "kharis",
) -> list[bpy.types.Object]:
    """Imports our real 171k-tri sculpted Wyvern starship (`ship_v4/ship.glb`) onto PAD 01
    with weathered Outer-Rim Cycles PBR shaders and exact landing-gear grounding!"""
    if not os.path.exists(WYVERN_GLB):
        print(f"[shanty_v2_composer] WARNING: Wyvern GLB not found at {WYVERN_GLB}", flush=True)
        return []

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=WYVERN_GLB)
    imported = [o for o in bpy.data.objects if o not in before]
    if not imported:
        return []

    bpy.context.view_layer.update()
    mesh_objs = [o for o in imported if o.type == "MESH"]
    if not mesh_objs:
        return imported

    # Replace raw UE5 mask-splat slots with weathered Outer-Rim salvage aerospace PBR!
    mat_hull = sh2.get_sh2_material("sh2_salvage_hull_light", biome=biome, interior=False)
    mat_dark = sh2.get_sh2_material("sh2_forged_iron", biome=biome, interior=False)
    mat_trim = sh2.get_sh2_material("sh2_salvage_hull_ochre", biome=biome, interior=False)
    mat_teal = sh2.get_sh2_material("sh2_salvage_hull_teal", biome=biome, interior=False)
    mat_glass = sh2.get_sh2_material("sh2_glass_clear", biome=biome, interior=False)
    mat_glow = sh2.get_sh2_material("sh2_emissive_cyan", biome=biome, interior=False)
    mat_amber = sh2.get_sh2_material("sh2_emissive_amber", biome=biome, interior=False)

    for o in mesh_objs:
        for slot in o.material_slots:
            mname = (slot.material.name if slot.material else "").lower()
            slot.link = "OBJECT"
            if any(k in mname for k in ("glass", "canopy", "cockpit", "visor")):
                slot.material = mat_glass
            elif any(k in mname for k in ("engine", "glow", "thrust")):
                slot.material = mat_glow
            elif any(k in mname for k in ("light", "nav", "hazard")):
                slot.material = mat_amber
            elif any(k in mname for k in ("accent", "stripe", "trim", "orange", "red")):
                slot.material = mat_trim
            elif "secondary" in mname:
                slot.material = mat_teal
            elif any(k in mname for k in ("dark", "armor", "gear", "gun", "vent", "int", "mech", "metal", "rubber", "grate")):
                slot.material = mat_dark
            else:
                slot.material = mat_hull

    # Compute exact world bounds across all meshes so feet stand flush on pad deck
    pts = [o.matrix_world @ Vector(c) for o in mesh_objs for c in o.bound_box]
    bmin = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    bmax = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ext = bmax - bmin
    cur_len = max(ext.x, ext.y, 1e-3)
    sc = target_length_m / cur_len

    root = bpy.data.objects.new(f"WyvernSalvageHero_{biome}", None)
    col.objects.link(root)
    cx = (bmin.x + bmax.x) * 0.5
    cy = (bmin.y + bmax.y) * 0.5
    z_bot = bmin.z

    for o in imported:
        for c_old in list(o.users_collection):
            c_old.objects.unlink(o)
        col.objects.link(o)
        if o.parent is None:
            o.parent = root
            o.location = Vector((o.location.x - cx, o.location.y - cy, o.location.z - z_bot))

    root.scale = Vector((sc, sc, sc))
    root.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    root.location = Vector((pad_center[0], pad_center[1], pad_center[2] + 0.02))
    bpy.context.view_layer.update()
    print(f"[shanty_v2_composer] Docked real 171k-tri Wyvern on PAD 01 at {pad_center} (scale={sc:.3f})", flush=True)
    return [root] + imported


# ==============================================================================================
# 3. Sculpted 280m x 240m Outer-Rim Canyon Amphitheater & Sweeping Power-Line Cables
# ==============================================================================================

def _smoothstep(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / max(e1 - e0, 1e-5)))
    return t * t * (3.0 - 2.0 * t)


def canyon_height_at(x: float, y: float) -> float:
    """Deterministic terraced desert/highland/snow canyon elevation profile (280m x 240m)."""
    # Keep sunken starport basin (-32..+18, -42..+16) and central bazaar spine flat at Z=-0.06
    # Step up along +Y: Terrace 1 (+3.6m around Y=22..40), Terrace 2 (+7.2m around Y=42..64)
    z_terrace = (
        3.55 * _smoothstep(16.0, 24.0, y)
        + 3.55 * _smoothstep(38.0, 46.0, y)
        + 3.55 * _smoothstep(58.0, 68.0, y)
    )
    # Central canyon bowl carve along X in [-18..+18]
    canyon_flank = _smoothstep(18.0, 44.0, abs(x))
    flank_mesa = (
        18.0 * canyon_flank
        + 14.0 * _smoothstep(48.0, 96.0, abs(x))
    )
    # Dramatic stepped north canyon rim cliffs behind the upper town (Y > 68)
    north_wall = (
        24.0 * _smoothstep(66.0, 108.0, y)
        + 14.0 * _smoothstep(98.0, 138.0, y)
    )
    # Keep foreground south camera approach open and gently rolling (Y < -34)
    south_mask = _smoothstep(-48.0, -24.0, y)
    z = (z_terrace + flank_mesa * (0.35 + 0.65 * south_mask) + north_wall)

    # Carve clean flat pocket for PAD 01 at (-14, -22, 0.0) and bazaar entrance
    d_pad = math.hypot(x + 14.0, y + 22.0)
    pad_flat = _smoothstep(14.5, 22.0, d_pad)
    d_bazaar = max(0.0, abs(x) - 9.0) + max(0.0, abs(y - 2.0) - 16.0)
    bazaar_flat = _smoothstep(2.0, 10.0, d_bazaar)
    flat_mul = min(pad_flat, bazaar_flat)

    # Terraced strata rock noise for authentic Star Wars / Tatooine / Ferrix mesa ledges
    n1 = math.sin(x * 0.062 + y * 0.048) * math.cos(x * 0.041 - y * 0.073)
    n2 = math.sin(x * 0.145 - y * 0.118 + 1.4) * math.cos(y * 0.162 + x * 0.088)
    n3 = math.sin(x * 0.34 + y * 0.29) * 0.45
    rock_detail = (3.4 * n1 + 1.35 * n2 + 0.42 * n3) * (0.25 + 0.75 * _smoothstep(2.0, 16.0, z))

    raw_z = z * flat_mul + rock_detail * flat_mul
    # Subtle horizontal sedimentary mesa terracing on steep canyon walls
    if raw_z > 6.0:
        strata = math.sin(raw_z * 1.15) * 0.48
        raw_z += strata
    return raw_z - 0.08


def build_canyon_terrain(col: bpy.types.Collection, biome: str = "kharis") -> bpy.types.Object:
    """Creates a sweeping 300m x 260m sculpted canyon mesa landscape + flanking rim cliffs."""
    bm = bmesh.new()
    nx, ny = 124, 112
    x0, x1 = -150.0, 150.0
    y0, y1 = -110.0, 150.0

    # Select ground + steep cliff real PBR materials per biome
    if biome == "kharis":
        mat_floor = pbr.get_layered_material(
            "SH2_Terrain_Kharis_Floor", "desert_dirt", tint=(0.76, 0.54, 0.36),
            climate="arid", climate_amount=0.45, wealth=0.2, wear=0.7, uv_scale=0.14, bump_strength=1.25,
        )
        mat_cliff = pbr.get_layered_material(
            "SH2_Terrain_Kharis_Cliff", "red_cliff_rock", tint=(0.74, 0.44, 0.28),
            climate="arid", climate_amount=0.35, wealth=0.2, wear=0.75, uv_scale=0.10, bump_strength=1.40,
        )
    elif biome == "arden":
        mat_floor = pbr.get_layered_material(
            "SH2_Terrain_Arden_Floor", "desert_dirt", tint=(0.24, 0.28, 0.22),
            climate="temperate", climate_amount=0.68, wealth=0.2, wear=0.7, uv_scale=0.14,
            rough_bias=-0.24, bump_strength=1.15,
        )
        mat_cliff = pbr.get_layered_material(
            "SH2_Terrain_Arden_Cliff", "cliff_rock", tint=(0.30, 0.34, 0.30),
            climate="temperate", climate_amount=0.64, wealth=0.2, wear=0.75, uv_scale=0.10,
            rough_bias=-0.18, bump_strength=1.35,
        )
    else:  # vesper arctic snow-canyon!
        mat_floor = pbr.get_layered_material(
            "SH2_Terrain_Vesper_Floor", "desert_dirt", tint=(0.56, 0.62, 0.70),
            climate="arctic", climate_amount=0.84, wealth=0.3, wear=0.5, uv_scale=0.14, bump_strength=1.10,
        )
        mat_cliff = pbr.get_layered_material(
            "SH2_Terrain_Vesper_Cliff", "cliff_rock", tint=(0.30, 0.35, 0.44),
            climate="arctic", climate_amount=0.68, wealth=0.3, wear=0.65, uv_scale=0.10, bump_strength=1.40,
        )

    grid: list[list[bmesh.types.BMVert]] = []
    for j in range(ny + 1):
        y = y0 + (y1 - y0) * (j / float(ny))
        row = []
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * (i / float(nx))
            z = canyon_height_at(x, y)
            row.append(bm.verts.new(Vector((x, y, z))))
        grid.append(row)

    for j in range(ny):
        for i in range(nx):
            v00, v10, v11, v01 = grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]
            f = bm.faces.new((v00, v10, v11, v01))
            f.smooth = True
            # Assign rocky cliff shader on elevated mesas / steep slopes, dirt/sand/snow on canyon floor
            z_avg = 0.25 * (v00.co.z + v10.co.z + v11.co.z + v01.co.z)
            dz = max(abs(v10.co.z - v00.co.z), abs(v01.co.z - v00.co.z))
            f.material_index = 1 if (z_avg > 7.5 or dz > 0.75) else 0

    me = bpy.data.meshes.new(f"SH2_CanyonTerrain_{biome}")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat_floor)
    me.materials.append(mat_cliff)
    obj = bpy.data.objects.new(f"SH2_CanyonTerrain_{biome}", me)
    col.objects.link(obj)
    return obj


def build_canyon_power_cables(
    col: bpy.types.Collection,
    spans: Sequence[tuple[tuple[float, float, float], tuple[float, float, float], float, float]],
    biome: str = "kharis",
) -> bpy.types.Object:
    """Generates sweeping overhead catenary power/umbilical cables crisscrossing the vertical canyon town!"""
    bm = bmesh.new()
    segs = 18
    r_segs = 6
    up_ref = Vector((0.0, 0.0, 1.0))

    for p0, p1, sag, rad in spans:
        v0, v1 = Vector(p0), Vector(p1)
        pts = []
        for i in range(segs + 1):
            t = i / float(segs)
            p = v0.lerp(v1, t)
            p.z -= sag * 4.0 * t * (1.0 - t)
            pts.append(p)
        rings = []
        for idx, p in enumerate(pts):
            tang = (pts[min(idx + 1, segs)] - pts[max(idx - 1, 0)]).normalized()
            ref = up_ref if abs(tang.dot(up_ref)) < 0.9 else Vector((1, 0, 0))
            b1 = tang.cross(ref).normalized()
            b2 = tang.cross(b1).normalized()
            rings.append([bm.verts.new(p + (b1 * math.cos(2 * math.pi * k / r_segs) + b2 * math.sin(2 * math.pi * k / r_segs)) * rad) for k in range(r_segs)])
        for i in range(segs):
            for k in range(r_segs):
                kn = (k + 1) % r_segs
                f = bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
                f.smooth = True

    me = bpy.data.meshes.new(f"SH2_CanyonCables_{biome}")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(sh2.get_sh2_material("sh2_cable_rubber", biome=biome, interior=False))
    obj = bpy.data.objects.new(f"SH2_CanyonCables_{biome}", me)
    col.objects.link(obj)
    return obj


# ==============================================================================================
# 4. Multi-Storey Vertical Salvage Block Builder (ZERO Monotonous Rectangular Dome Grids!)
# ==============================================================================================

def _place_vertical_compound(
    cache: Sh2ComponentCache,
    col: bpy.types.Collection,
    origin: tuple[float, float, float],
    *,
    yaw_deg: float = 0.0,
    storeys: int = 2,
    variant: int = 0,
    biome: str = "kharis",
    with_foundation: bool = True,
) -> None:
    """Places a rich 8m x 8m multi-storey stepped Outer-Rim salvage compound block at arbitrary yaw
    and elevation, mixing salvaged starship nacelles, cantilevered balconies, corrugated roofs & domes!"""
    ox, oy, oz = origin
    yr = math.radians(yaw_deg)
    cy, sy = math.cos(yr), math.sin(yr)

    def xform(lx: float, ly: float, lz: float, local_yaw: float = 0.0):
        wx = ox + lx * cy - ly * sy
        wy = oy + lx * sy + ly * cy
        wz = oz + lz
        return (wx, wy, wz), yaw_deg + local_yaw

    if with_foundation:
        p, yw = xform(0.0, 0.0, 0.0, 0.0)
        cache.place(col, "sh2_terrace_foundation_8m", p, yaw_deg=yw, biome=biome)

    # Storey 0 (ground level): mix arched bulkhead portal, salvaged nacelle hall & corrugated salvage walls
    if variant % 3 == 0:
        # Hero Salvaged Starship Nacelle Hall facing +Y + adobe/corrugated flanks
        p, yw = xform(0.0, 2.0, 0.0, 0.0)
        cache.place(col, "sh2_salvage_nacelle_bay_8m", p, yaw_deg=yw, biome=biome)
        for lx, ly, lyaw, part in (
            (-2.0, -4.0, 180.0, "sh2_hull_adobe_wall_4m"),
            ( 2.0, -4.0, 180.0, "sh2_corrugated_patch_wall_4m"),
            (-4.0, -2.0,  90.0, "sh2_hull_arch_portal_4m"),
            ( 4.0, -2.0, -90.0, "sh2_hull_adobe_wall_4m"),
        ):
            p, yw = xform(lx, ly, 0.0, lyaw)
            cache.place(col, part, p, yaw_deg=yw, biome=biome)
    else:
        # 8m x 8m perimeter with arched portal + balcony/corrugated/adobe walls
        wall_ring = [
            (-2.0,  4.0,   0.0, "sh2_hull_arch_portal_4m" if variant % 2 == 0 else "sh2_hull_adobe_wall_4m"),
            ( 2.0,  4.0,   0.0, "sh2_corrugated_patch_wall_4m" if variant % 2 == 0 else "sh2_hull_arch_portal_4m"),
            (-2.0, -4.0, 180.0, "sh2_hull_adobe_wall_4m"),
            ( 2.0, -4.0, 180.0, "sh2_corrugated_patch_wall_4m"),
            (-4.0, -2.0,  90.0, "sh2_hull_adobe_wall_4m"),
            (-4.0,  2.0,  90.0, "sh2_cantilever_balcony_wall_4m"),
            ( 4.0, -2.0, -90.0, "sh2_corrugated_patch_wall_4m"),
            ( 4.0,  2.0, -90.0, "sh2_hull_adobe_wall_4m"),
        ]
        for lx, ly, lyaw, part in wall_ring:
            p, yw = xform(lx, ly, 0.0, lyaw)
            cache.place(col, part, p, yaw_deg=yw, biome=biome)

    # Storey 1 (Z = 3.6m): Cantilevered balconies & stepped setbacks!
    if storeys >= 2:
        z1 = GRID_H
        for lx, ly, lyaw, part in (
            (-2.0,  4.0,   0.0, "sh2_cantilever_balcony_wall_4m"),
            ( 2.0,  4.0,   0.0, "sh2_hull_adobe_wall_4m" if variant % 2 == 1 else "sh2_corrugated_patch_wall_4m"),
            (-2.0, -4.0, 180.0, "sh2_corrugated_patch_wall_4m"),
            ( 2.0, -4.0, 180.0, "sh2_cantilever_balcony_wall_4m"),
            (-4.0, -2.0,  90.0, "sh2_corrugated_patch_wall_4m"),
            (-4.0,  2.0,  90.0, "sh2_hull_adobe_wall_4m"),
            ( 4.0, -2.0, -90.0, "sh2_cantilever_balcony_wall_4m"),
            ( 4.0,  2.0, -90.0, "sh2_hull_adobe_wall_4m"),
        ):
            p, yw = xform(lx, ly, z1, lyaw)
            cache.place(col, part, p, yaw_deg=yw, biome=biome)

        # Asymmetric mixed rooflines at Z = 7.2m (corrugated cantilever roof + optional 3rd storey stepped tower!)
        z2 = GRID_H * 2.0
        p, yw = xform(0.0, 2.0, z2, 0.0 if variant % 2 == 0 else 180.0)
        cache.place(col, "sh2_corrugated_cantilever_roof_8m", p, yaw_deg=yw, biome=biome)

        if storeys >= 3:
            # Stepped 3rd storey turret block on the rear 4m x 4m quadrant (breaks skyline!)
            qx = -2.0 if variant % 2 == 0 else 2.0
            for lx, ly, lyaw, part in (
                (qx,      0.0,   0.0, "sh2_cantilever_balcony_wall_4m"),
                (qx,     -4.0, 180.0, "sh2_corrugated_patch_wall_4m"),
                (qx - 2.0, -2.0,  90.0, "sh2_hull_adobe_wall_4m"),
                (qx + 2.0, -2.0, -90.0, "sh2_hull_adobe_wall_4m"),
            ):
                p, yw = xform(lx, ly, z2, lyaw)
                cache.place(col, part, p, yaw_deg=yw, biome=biome)
            p, yw = xform(qx, -2.0, GRID_H * 3.0, 90.0 * (variant % 4))
            cache.place(col, "sh2_salvage_dome_roof_4m", p, yaw_deg=yw, biome=biome)
            # Rooftop moisture cistern on the adjacent lower 2nd-storey terrace!
            p, yw = xform(-qx, -2.0, z2 + 0.15, 35.0)
            cache.place(col, "sh2_moisture_cistern_cluster", p, yaw_deg=yw, biome=biome)
        else:
            p, yw = xform(-2.0, -2.0, z2, 0.0)
            cache.place(col, "sh2_salvage_dome_roof_4m", p, yaw_deg=yw, biome=biome)
            p, yw = xform(2.0, -2.0, z2 + 0.15, -25.0)
            cache.place(col, "sh2_moisture_cistern_cluster", p, yaw_deg=yw, biome=biome)
    else:
        # 1-storey salvage hall topped with corrugated cantilever roof + rooftop clutter
        p, yw = xform(0.0, 0.0, GRID_H, 0.0)
        cache.place(col, "sh2_corrugated_cantilever_roof_8m", p, yaw_deg=yw, biome=biome)
        p, yw = xform(0.0, -2.2, GRID_H + 0.2, 180.0)
        cache.place(col, "sh2_salvage_power_skid", p, yaw_deg=yw, biome=biome)


# ==============================================================================================
# 5. Grand Scene 1: Mos Karran Vertical Salvage Bazaar (250m x 200m Multi-Level Sprawl)
# ==============================================================================================

def compose_mos_karran_bazaar(
    cache: Sh2ComponentCache,
    col: bpy.types.Collection,
    *,
    biome: str = "kharis",
    include_wyvern: bool = True,
) -> dict[str, Any]:
    """Builds the epic 250m x 200m terraced vertical Outer-Rim Salvage Town & Bazaar!"""
    build_canyon_terrain(col, biome=biome)

    # ------------------------------------------------------------------
    # A. Sunken Canyon Starport Basin (`PAD 01` + Real 171k-tri Wyvern!)
    # ------------------------------------------------------------------
    pad_pos = (-14.0, -22.0, 0.0)
    cache.place(col, "sh2_starport_pad_24m", pad_pos, yaw_deg=18.0, biome=biome)
    if include_wyvern:
        place_wyvern_on_pad(col, pad_pos, yaw_deg=-32.0, target_length_m=16.2, biome=biome)

    # Starport ground-support props: refueling skids, cargo stacks, holo-banner pylons & cisterns
    cache.place(col, "sh2_salvage_power_skid",   (-2.5, -18.5, 0.0), yaw_deg=-25.0, biome=biome)
    cache.place(col, "sh2_scrap_cargo_stack",    ( 1.2, -16.0, 0.0), yaw_deg= 14.0, biome=biome)
    cache.place(col, "sh2_scrap_cargo_stack",    (-6.5, -34.2, 0.0), yaw_deg= 48.0, biome=biome)
    cache.place(col, "sh2_holo_banner_pylon",    (-3.2, -13.2, 0.0), yaw_deg= 15.0, biome=biome)
    cache.place(col, "sh2_holo_banner_pylon",    ( 4.6, -13.2, 0.0), yaw_deg=165.0, biome=biome)
    cache.place(col, "sh2_moisture_cistern_cluster", (-29.5, -18.0, 1.4), yaw_deg=24.0, biome=biome)

    # ------------------------------------------------------------------
    # B. Central Multi-Level Vertical Bazaar Canyon Spine (X = 0, Y = -10..+54)
    # ------------------------------------------------------------------
    # Sandstone & oil-grate paved canyon market avenue (ground level Y = -12..+18)
    for gy in range(-12, 20, 4):
        for gx in (-2.0, 2.0):
            cache.place(col, "sh2_int_floor_grate_deck_4m", (gx, float(gy), 0.02), yaw_deg=0.0, biome=biome)

    # Monumental Salvaged Starship-Rib Bazaar Entrance Gate & Mid-Plaza Arch!
    cache.place(col, "sh2_salvage_rib_gate_8m", (0.0, -9.5, 0.0), yaw_deg=0.0, biome=biome)
    cache.place(col, "sh2_salvage_rib_gate_8m", (0.0,  8.5, 0.0), yaw_deg=0.0, biome=biome)
    # Upper terrace entrance gate at Z = +3.6m!
    cache.place(col, "sh2_salvage_rib_gate_8m", (0.0, 27.0, GRID_H), yaw_deg=0.0, biome=biome)

    # 3 ELEVATED RUSTED SKY-BRIDGES spanning overhead across the vertical canyon bazaar!
    cache.place(col, "sh2_rusted_skybridge_8m", (0.0, -1.5, 4.10), yaw_deg=0.0, biome=biome)
    cache.place(col, "sh2_rusted_skybridge_8m", (0.0, 14.5, 7.20), yaw_deg=0.0, biome=biome)
    cache.place(col, "sh2_rusted_skybridge_8m", (0.0, 34.0, 10.80), yaw_deg=10.0, biome=biome)

    # Layered Multi-Color Catenary Sun-Canopies stepping down the bazaar canyon!
    cache.place(col, "sh2_multilayer_catenary_canopy_8m", (0.0, -5.5, 0.0), yaw_deg=0.0, biome=biome)
    cache.place(col, "sh2_multilayer_catenary_canopy_8m", (0.0,  2.5, 0.25), yaw_deg=180.0, biome=biome)
    cache.place(col, "sh2_multilayer_catenary_canopy_8m", (0.0, 12.5, 0.0), yaw_deg=0.0, biome=biome)
    cache.place(col, "sh2_multilayer_catenary_canopy_8m", (0.0, 23.0, GRID_H), yaw_deg=0.0, biome=biome)

    # Bustling Bazaar Salvage Stalls, Holo-Banner Pylons & Cargo Stacks lining the canyon alley!
    for sy, yw_l, yw_r in ((-5.5, -90.0, 90.0), (2.5, -90.0, 90.0), (12.5, -90.0, 90.0)):
        cache.place(col, "sh2_bazaar_salvage_stall_4m", (-3.1, sy, 0.0), yaw_deg=yw_l, biome=biome)
        cache.place(col, "sh2_bazaar_salvage_stall_4m", ( 3.1, sy, 0.0), yaw_deg=yw_r, biome=biome)

    cache.place(col, "sh2_holo_banner_pylon", (-3.3, -1.2, 0.0), yaw_deg=-90.0, biome=biome)
    cache.place(col, "sh2_holo_banner_pylon", ( 3.3,  5.2, 0.0), yaw_deg= 90.0, biome=biome)
    cache.place(col, "sh2_scrap_cargo_stack", (-2.9,  6.2, 0.0), yaw_deg=-72.0, biome=biome)
    cache.place(col, "sh2_scrap_cargo_stack", ( 2.8, -1.6, 0.0), yaw_deg=110.0, biome=biome)

    # Ground-level Focal Cantina Portal directly at head of the bazaar alley (Y = 18.8, Z = 0.0 — glowing warm amber!)
    cache.place(col, "sh2_hull_arch_portal_4m",          ( 0.0, 18.8, 0.0), yaw_deg=180.0, biome=biome)
    cache.place(col, "sh2_hull_adobe_wall_4m",           (-4.0, 18.8, 0.0), yaw_deg=180.0, biome=biome)
    cache.place(col, "sh2_corrugated_patch_wall_4m",     ( 4.0, 18.8, 0.0), yaw_deg=180.0, biome=biome)
    cache.place(col, "sh2_cantilever_balcony_wall_4m",   ( 0.0, 18.8, GRID_H), yaw_deg=180.0, biome=biome)
    cache.place(col, "sh2_hull_adobe_wall_4m",           (-4.0, 18.8, GRID_H), yaw_deg=180.0, biome=biome)
    cache.place(col, "sh2_cantilever_balcony_wall_4m",   ( 4.0, 18.8, GRID_H), yaw_deg=180.0, biome=biome)
    cache.place(col, "sh2_corrugated_cantilever_roof_8m",( 0.0, 20.8, GRID_H * 2.0), yaw_deg=180.0, biome=biome)
    # Glowing Cantina glimpse room directly behind the ground-level alley portal so Shot 3 peeks right inside!
    cache.place(col, "sh2_int_floor_grate_deck_4m",      ( 0.0, 20.8, 0.0), yaw_deg=0.0, biome=biome, interior=True)
    cache.place(col, "sh2_int_cantina_bar_4m",           ( 0.0, 22.8, 0.0), yaw_deg=180.0, biome=biome, interior=True)
    cache.place(col, "sh2_int_holo_bounty_jukebox",      (-2.2, 21.8, 0.0), yaw_deg=-150.0, biome=biome, interior=True)
    cache.place(col, "sh2_int_hull_vault_ceiling_4m",    ( 0.0, 21.0, 0.0), yaw_deg=0.0, biome=biome, interior=True)
    # Flanking terrace stairs climbing up beside the bazaar onto Terrace 1
    cache.place(col, "sh2_stair_terrace_flight_4m",      (-4.6, 15.8, 0.0), yaw_deg=0.0, biome=biome)
    cache.place(col, "sh2_stair_terrace_flight_4m",      ( 4.6, 15.8, 0.0), yaw_deg=0.0, biome=biome)

    # ------------------------------------------------------------------
    # C. Dense 2-to-3 Storey Vertical Canyon Flanking Blocks (Left & Right of Bazaar!)
    # ------------------------------------------------------------------
    # Tight canyon alley walls at X = +/-8.2m (gives a dramatic ~8m canyon street width!)
    flank_blocks = [
        # West Bazaar Canyon Flank (facing +X into the alley, rotated organically on upper terraces!)
        ((-8.2, -5.0, 0.0),    -90.0, 2, 0, True),
        ((-8.2,  3.5, 0.0),    -90.0, 3, 1, True),
        ((-8.2, 12.0, 0.0),    -90.0, 2, 2, True),
        # East Bazaar Canyon Flank (facing -X into the alley!)
        (( 8.2, -5.0, 0.0),     90.0, 3, 1, True),
        (( 8.2,  3.5, 0.0),     90.0, 2, 0, True),
        (( 8.2, 12.0, 0.0),     90.0, 3, 2, True),

        # Mid-Terrace 1 (Z = +3.6m, Y = 22..36 — stepping up the canyon!)
        ((-9.5, 24.0, GRID_H), -82.0, 3, 0, True),
        (( 9.5, 24.0, GRID_H),  84.0, 2, 1, True),
        ((-18.5, 16.0, GRID_H), -18.0, 3, 2, True),
        (( 18.5, 14.0, GRID_H),  22.0, 3, 0, True),
        ((-19.5,  2.0, GRID_H * 0.5), -14.0, 2, 1, True),
        (( 19.0, -3.5, GRID_H * 0.5),  16.0, 2, 0, True),
        (( 16.5, -14.5, 0.0),   24.0, 2, 2, True),

        # Upper Terrace 2 (Z = +7.2m, Y = 38..56 — towering outer-rim citadel sprawl!)
        ((-12.5, 40.0, GRID_H * 2.0), -12.0, 3, 1, True),
        ((  0.5, 42.0, GRID_H * 2.0),   6.0, 3, 0, True),
        (( 13.5, 39.5, GRID_H * 2.0),  15.0, 3, 2, True),
        ((-24.5, 34.0, GRID_H * 2.0), -26.0, 2, 0, True),
        (( 25.5, 31.0, GRID_H * 2.0),  28.0, 2, 1, True),

        # High Canyon Rim Outskirts (Z = +10.8m, Y = 52..68 & grounded flanking slopes — ZERO floating!)
        ((-20.0, 56.0, GRID_H * 3.0), -16.0, 3, 0, True),
        (( 14.0, 56.0, GRID_H * 3.0),  18.0, 3, 1, True),
        ((-32.0, 12.0, GRID_H * 1.5), -30.0, 2, 2, True),
        (( 32.0,  6.0, GRID_H * 1.2),  26.0, 2, 0, True),
        (( 29.0, -14.0, GRID_H * 0.4), 32.0, 2, 1, True),
    ]
    for pos, yw, st, var, fnd in flank_blocks:
        _place_vertical_compound(cache, col, pos, yaw_deg=yw, storeys=st, variant=var, biome=biome, with_foundation=fnd)

    # Extra dramatic hero salvaged nacelle bays & cisterns crowning upper terraced cliffs
    cache.place(col, "sh2_salvage_nacelle_bay_8m", ( 22.0,  22.0, GRID_H * 2.0), yaw_deg=155.0, biome=biome)
    cache.place(col, "sh2_salvage_nacelle_bay_8m", (-26.0,  -4.0, GRID_H),       yaw_deg=-145.0, biome=biome)
    cache.place(col, "sh2_moisture_cistern_cluster", (14.0, -22.5, 0.0),         yaw_deg=-35.0, biome=biome)
    cache.place(col, "sh2_salvage_power_skid",       (10.5, -18.0, 0.0),         yaw_deg= 42.0, biome=biome)

    # ------------------------------------------------------------------
    # D. 3 TOWERING 32m ATMOSPHERIC CONDENSER & ION-COLLECTOR SPIRES!
    # ------------------------------------------------------------------
    spire_locs = [
        (-25.0, 24.0, GRID_H * 2.0,  15.0),  # Hero West Spire (apex Z ~ 39.5m!)
        ( 26.5, 16.0, GRID_H,       -35.0),  # Hero East Spire (apex Z ~ 36.0m!)
        ( -4.0, 56.0, GRID_H * 3.0,  60.0),  # Distant North Citadel Spire (apex Z ~ 43.0m!)
    ]
    for sx, sy, sz, syaw in spire_locs:
        cache.place(col, "sh2_atmo_condenser_spire_32m", (sx, sy, sz), yaw_deg=syaw, biome=biome)

    # ------------------------------------------------------------------
    # E. Sweeping Canyon-Spanning Sagging Bezier Power-Cable Network!
    # ------------------------------------------------------------------
    cable_spans = [
        # Linking West Spire -> Central Sky-Bridges -> East Spire
        ((-23.0, 24.0, 18.8), (-6.0, 14.5, 10.6), 1.8, 0.045),
        (( 24.5, 16.0, 15.2), ( 6.0, 14.5, 10.6), 1.6, 0.045),
        ((-23.0, 24.0, 24.5), (-4.0, 56.0, 26.0), 3.4, 0.055),
        (( 24.5, 16.0, 21.5), (-4.0, 56.0, 26.0), 3.8, 0.055),
        # Tangled bazaar alley overhead power festoons
        ((-5.2, -8.0, 6.2), ( 5.2, -3.5, 6.6), 0.72, 0.028),
        ((-5.2, -2.5, 6.8), ( 5.2,  3.0, 6.4), 0.85, 0.026),
        ((-5.2,  4.0, 7.6), ( 5.2,  8.5, 6.2), 0.78, 0.028),
        ((-5.2,  9.5, 8.2), ( 5.2, 14.0, 8.8), 0.90, 0.030),
        ((-4.8, -6.0, 5.2), ( 4.8, -6.0, 5.4), 0.55, 0.022),
        ((-4.8,  1.0, 5.4), ( 4.8,  1.0, 5.2), 0.62, 0.022),
        ((-4.8,  6.8, 5.8), ( 4.8,  6.8, 5.6), 0.58, 0.024),
        # Starport umbilical line from PAD 01 boom to West Bazaar wall
        ((-22.0, -26.0, 4.4), (-9.0, -7.0, 6.8), 1.4, 0.038),
    ]
    build_canyon_power_cables(col, cable_spans, biome=biome)

    return {
        "biome": biome,
        "instances": len(col.objects),
        "pad_center": pad_pos,
        "spires": len(spire_locs),
    }


# ==============================================================================================
# 6. Grand Scene 2: Connected Watertight Navigable Cantina + Starship Salvage & Repair Garage!
# ==============================================================================================

def compose_cantina_and_garage_interior(
    cache: Sh2ComponentCache,
    col: bpy.types.Collection,
    *,
    biome: str = "kharis",
) -> dict[str, Any]:
    """Builds a 100% watertight connected navigable double-room compound:
      - South Room (`Y in [-6.0, +6.0]`, `X in [-6.0, +6.0]`): Moody Outer-Rim Sci-Fi Cantina & Smuggler Lounge
      - Connecting Bulkhead (`Y = +6.0`, `X = 0.0`): Open `sh2_hull_arch_portal_4m` (2.4m x 2.9m navigable!)
      - North Room (`Y in [+6.0, +18.0]`, `X in [-6.0, +6.0]`): Starship Salvage & Droid Repair Garage!
    """
    # ------------------------------------------------------------------
    # A. Watertight Floors (3 x 6 grid of 4m oil-stained flagstone & 3D grate pits!)
    # ------------------------------------------------------------------
    for gx in (-4.0, 0.0, 4.0):
        for gy in (-4.0, 0.0, 4.0, 8.0, 12.0, 16.0):
            cache.place(col, "sh2_int_floor_grate_deck_4m", (gx, gy, 0.0), yaw_deg=0.0, biome=biome, interior=True)

    # ------------------------------------------------------------------
    # B. Watertight Perimeter Walls (Double-height on Cantina mezzanine back, 1-storey vaulted on Garage)
    # ------------------------------------------------------------------
    # Cantina South Wall (Y = -6.0, facing -Y outward so interior plaster/ribs face +Y inward!)
    for gx in (-4.0, 0.0, 4.0):
        cache.place(col, "sh2_hull_adobe_wall_4m", (gx, -6.0, 0.0), yaw_deg=180.0, biome=biome, interior=True)
        cache.place(col, "sh2_hull_adobe_wall_4m", (gx, -6.0, GRID_H), yaw_deg=180.0, biome=biome, interior=True)

    # Cantina West Wall (X = -6.0) & East Wall (X = +6.0)
    for gy in (-4.0, 0.0, 4.0):
        cache.place(col, "sh2_hull_adobe_wall_4m", (-6.0, gy, 0.0), yaw_deg=90.0, biome=biome, interior=True)
        cache.place(col, "sh2_hull_adobe_wall_4m", (-6.0, gy, GRID_H), yaw_deg=90.0, biome=biome, interior=True)
        cache.place(col, "sh2_hull_adobe_wall_4m", ( 6.0, gy, 0.0), yaw_deg=-90.0, biome=biome, interior=True)
        cache.place(col, "sh2_hull_adobe_wall_4m", ( 6.0, gy, GRID_H), yaw_deg=-90.0, biome=biome, interior=True)

    # DIVIDING BULKHEAD WALL at Y = +6.0 connecting Cantina <-> Salvage Garage!
    cache.place(col, "sh2_corrugated_patch_wall_4m", (-4.0, 6.0, 0.0), yaw_deg=180.0, biome=biome, interior=True)
    cache.place(col, "sh2_hull_arch_portal_4m",      ( 0.0, 6.0, 0.0), yaw_deg=180.0, biome=biome, interior=True)
    cache.place(col, "sh2_hull_adobe_wall_4m",       ( 4.0, 6.0, 0.0), yaw_deg=180.0, biome=biome, interior=True)
    # Upper Cantina mezzanine parapet over the dividing wall
    for gx in (-4.0, 0.0, 4.0):
        cache.place(col, "sh2_corrugated_patch_wall_4m", (gx, 6.0, GRID_H), yaw_deg=180.0, biome=biome, interior=True)

    # Salvage Garage Perimeter Walls (Y in [+6..+18], rugged industrial corrugated & salvaged hull walls!)
    for gy in (8.0, 12.0, 16.0):
        cache.place(col, "sh2_corrugated_patch_wall_4m", (-6.0, gy, 0.0), yaw_deg= 90.0, biome=biome, interior=True)
        cache.place(col, "sh2_corrugated_patch_wall_4m", ( 6.0, gy, 0.0), yaw_deg=-90.0, biome=biome, interior=True)
    for gx in (-4.0, 0.0, 4.0):
        cache.place(col, "sh2_corrugated_patch_wall_4m", (gx, 18.0, 0.0), yaw_deg=0.0, biome=biome, interior=True)

    # ------------------------------------------------------------------
    # C. Watertight Curved Salvaged-Hull Vault Ceilings (Cantina & Salvage Garage!)
    # ------------------------------------------------------------------
    # Cantina ceiling at Z=3.6m (with vaulted curved starship ribs overhead — cozy moody scale!)
    for gx in (-4.0, 0.0, 4.0):
        for gy in (-4.0, 0.0, 4.0):
            # Leave open stair well over (4.0, 4.0) so sandstone stairs ascend into a real lit upper mezzanine!
            if gx == 4.0 and gy == 4.0:
                cache.place(col, "sh2_int_hull_vault_ceiling_4m", (gx, gy, GRID_H), yaw_deg=0.0, biome=biome, interior=True)
            else:
                cache.place(col, "sh2_int_hull_vault_ceiling_4m", (gx, gy, 0.0), yaw_deg=0.0, biome=biome, interior=True)
    # Salvage Garage ceiling at Z=3.6m (also vaulted curved starship hull ribs!)
    for gx in (-4.0, 0.0, 4.0):
        for gy in (8.0, 12.0, 16.0):
            cache.place(col, "sh2_int_hull_vault_ceiling_4m", (gx, gy, 0.0), yaw_deg=90.0, biome=biome, interior=True)

    # Outer opaque blackout shell wrapping the entire double-room interior so ZERO sky leaks in!
    bm_blk = bmesh.new()
    bmesh.ops.create_cube(bm_blk, size=1.0)
    # Invert normals? No, just place thick blackout outer slabs around top & sides outside the 12.6m x 24.6m box!
    bm_blk.free()
    bm_shell = bmesh.new()
    for cx, cy, cz, sx, sy, sz in (
        (0.0,  6.0,  7.6, 13.6, 25.6, 0.3),  # Roof blackout cap
        (0.0,  6.0, -0.5, 13.6, 25.6, 0.3),  # Floor blackout cap
        (-6.6, 6.0,  3.6,  0.3, 25.6, 8.2),  # West blackout
        ( 6.6, 6.0,  3.6,  0.3, 25.6, 8.2),  # East blackout
        ( 0.0, -6.6, 3.6, 13.6,  0.3, 8.2),  # South blackout
        ( 0.0, 18.6, 3.6, 13.6,  0.3, 8.2),  # North blackout
    ):
        ret = bmesh.ops.create_cube(bm_shell, size=1.0)
        xf = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        for v in ret["verts"]:
            v.co = xf @ v.co
    me_blk = bpy.data.meshes.new("SH2_InteriorBlackout")
    bm_shell.to_mesh(me_blk)
    bm_shell.free()
    me_blk.materials.append(sh2.get_sh2_material("sh2_concrete_dark", biome=biome, interior=True))
    obj_blk = bpy.data.objects.new("SH2_InteriorBlackout", me_blk)
    col.objects.link(obj_blk)

    # ------------------------------------------------------------------
    # D. CANTINA HERO FURNISHINGS (`Y in [-6..+6]`)
    # ------------------------------------------------------------------
    # Hero Copper & Iron Cantina Bar along West wall (X = -4.2, Y = +0.8, facing +X into room!)
    cache.place(col, "sh2_int_cantina_bar_4m", (-4.15, 0.8, 0.0), yaw_deg=-90.0, biome=biome, interior=True)
    # Glowing Cyan Holo-Bounty Board & Synth-Jukebox tucked at NW corner (angled heroically toward camera!)
    cache.place(col, "sh2_int_holo_bounty_jukebox", (-2.95, 4.65, 0.0), yaw_deg=-152.0, biome=biome, interior=True)
    # Recessed Smuggler Booths along East wall (X = +4.45, facing -X into room!)
    cache.place(col, "sh2_int_smuggler_booth_4m", ( 4.45, -1.6, 0.0), yaw_deg=90.0, biome=biome, interior=True)
    # Multi-level sandstone & iron staircase ascending to the Cantina upper mezzanine along NE wall!
    # yaw=180 puts adobe cheek wall flush against East wall (+X) and opens the glowing treads & iron rail to camera!
    cache.place(col, "sh2_stair_terrace_flight_4m", ( 4.35, 3.35, 0.0), yaw_deg=180.0, biome=biome, interior=True)
    # Foreground atmospheric cargo crate cluster in SE corner for rich foreground depth
    cache.place(col, "sh2_scrap_cargo_stack", (-4.2, -3.9, 0.0), yaw_deg=-35.0, biome=biome, interior=True)

    # ------------------------------------------------------------------
    # E. SALVAGE & DROID REPAIR GARAGE HERO FURNISHINGS (`Y in [+6..+18]`)
    # ------------------------------------------------------------------
    # HERO CENTERPIECE: Overhead A-Frame Gantry Hoist lifting the glowing salvaged starship thruster core!
    cache.place(col, "sh2_int_gantry_thruster_hoist", (0.15, 11.8, 0.0), yaw_deg=18.0, biome=biome, interior=True)
    # Cluttered Starship/Droid Repair Workbenches with crisp glowing `ui_screens_atlas` monitors!
    cache.place(col, "sh2_int_repair_workbench_4m", (-5.05, 11.4, 0.0), yaw_deg=-90.0, biome=biome, interior=True)
    cache.place(col, "sh2_int_repair_workbench_4m", ( 0.0,  16.95, 0.0), yaw_deg=180.0, biome=biome, interior=True)
    # Industrial power skid & strapped salvage cargo stacks (positioned cleanly clear of camera sightline!)
    cache.place(col, "sh2_salvage_power_skid",       ( 4.15,  9.2, 0.0), yaw_deg= 72.0, biome=biome, interior=True)
    cache.place(col, "sh2_scrap_cargo_stack",        ( 4.25, 13.6, 0.0), yaw_deg=110.0, biome=biome, interior=True)
    cache.place(col, "sh2_scrap_cargo_stack",        (-4.05, 15.8, 0.0), yaw_deg=-132.0, biome=biome, interior=True)

    # Overhead diagnostic cables draping from gantry to workbenches
    build_canyon_power_cables(col, [
        ((-4.6, 11.4, 2.45), (-1.4, 11.8, 2.95), 0.35, 0.024),
        (( 4.0, 14.2, 1.80), ( 1.6, 12.2, 2.90), 0.42, 0.026),
        ((-2.8,  4.8, 2.40), (-3.8,  1.6, 2.60), 0.25, 0.020),
    ], biome=biome)

    return {
        "biome": biome,
        "instances": len(col.objects),
        "cantina_bounds": [[-6.0, -6.0, 0.0], [6.0, 6.0, 3.6]],
        "garage_bounds":  [[-6.0,  6.0, 0.0], [6.0, 18.0, 3.6]],
    }
