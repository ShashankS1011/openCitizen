"""Grand-Scale (500 m x 400 m) Multi-Biome Sci-Fi Metropolis Composer (`megacity_v3`).

Composes 3 radically distinct sprawling metropolises (160 m - 320 m towers!) from the
EXACT SAME 24 high-density Tier-1 components (`megacity_v3_components.py`) using
zero-duplication Blender mesh instancing + per-object biome, tower-palette & billboard
atlas overrides:

  1. `compose_vesper_metropolis` — Vesper New Highspire (Arctic Alpine Capital):
     520m x 420m alpine capital with 18 unique tower silhouettes, 360m elevated maglev
     viaduct on 48m piers, sprawling multi-pad starport apron + cantilevered dock arms,
     120m cargo hangar row, grand vaulted transit dome, parked sculpted Wyvern v4 ships,
     36+ varied mid-rise city blocks, drifting valley cloud decks & 1.8km glacial peaks!

  2. `compose_kharis_canyon_metropolis` — Kharis Sunreach (Arid Desert Canyon Capital):
     Completely different canyon-spanning layout built on terraced sandstone canyon rims
     linked by high-altitude viaducts & skybridges over a dusty red-rock gorge!

  3. `compose_arden_coastal_metropolis` — Arden Port Meridian (Coastal Twilight Capital):
     Completely different harbor layout striding straight out over dark reflective ocean
     water on colossal 48m viaduct piers & cantilevered sea-docking arms, glowing
     holo-billboards reflecting across rain-slicked aprons and twilight harbor waves!
"""

from __future__ import annotations

import math
import os
import sys
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import megacity_v3_components as mc3  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import GRID_H, PROJECT  # noqa: E402

MACRO_H = mc3.MACRO_H  # 14.4 m


# ---------------------------------------------------------------------------
# High-Density Component Cache (Builds each of the 24 meshes ONCE!)
# ---------------------------------------------------------------------------
class Mc3ComponentCache:
    """Caches all 24 high-density Tier-1 meshes for fast instancing across 500m cities."""

    def __init__(self, base_biome: str = "vesper"):
        self.base_biome = base_biome
        self.meshes: dict[str, bpy.types.Mesh] = {}
        self.tris: dict[str, int] = {}
        self.meta: dict[str, dict[str, Any]] = {}
        self._ship_parts: list[tuple[bpy.types.Mesh, Matrix, list[bpy.types.Material | None]]] | None = None
        self._ship_min_z: float = 0.0

    def get_mesh(self, name: str) -> bpy.types.Mesh:
        mesh = self.meshes.get(name)
        if mesh is not None:
            return mesh
        obj, col_obj, meta = mc3.build_component(name, biome=self.base_biome)
        mesh = obj.data
        mesh.use_fake_user = True
        self.meshes[name] = mesh
        self.tris[name] = int(meta["tris"])
        self.meta[name] = meta
        for o in (obj, col_obj):
            if o is not None:
                for col in list(o.users_collection):
                    col.objects.unlink(o)
                bpy.data.objects.remove(o)
        return mesh

    @staticmethod
    def _semantic_slot(mat_name: str) -> str | None:
        for slot in sorted(mc3.MC3_SLOTS, key=len, reverse=True):
            if mat_name.endswith(f"_{slot}") or mat_name == slot:
                return slot
        return None

    def place(
        self,
        collection: bpy.types.Collection,
        comp_name: str,
        loc: tuple[float, float, float],
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
        biome: str = "vesper",
        variant: str = "default",
        billboard_idx: int | None = None,
        interior_override: str | None = None,
        label: str | None = None,
    ) -> bpy.types.Object:
        mesh = self.get_mesh(comp_name)
        obj_name = label or f"{biome}_{comp_name}"
        obj = bpy.data.objects.new(obj_name, mesh)
        obj.location = Vector(loc)
        obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
        obj.scale = Vector(scale)
        collection.objects.link(obj)

        for idx, slot_obj in enumerate(obj.material_slots):
            base_mat = mesh.materials[idx] if idx < len(mesh.materials) else None
            if base_mat is None:
                continue
            sem = self._semantic_slot(base_mat.name)
            if sem is None:
                continue
            if billboard_idx is not None and sem in mc3.BILLBOARD_SLOTS:
                sem = mc3.BILLBOARD_SLOTS[billboard_idx % 4]
            elif interior_override is not None and sem in mc3.INTERIOR_SLOTS:
                sem = interior_override
            target_mat = mc3.get_mc3_material(sem, biome=biome, variant=variant)
            slot_obj.link = "OBJECT"
            slot_obj.material = target_mat
        return obj

    # -----------------------------------------------------------------------
    # Real Sculpted Wyvern v4 Starship Importer (ZERO Blocky Placeholder Ships!)
    # -----------------------------------------------------------------------
    def _load_wyvern_template(self) -> bool:
        if self._ship_parts is not None:
            return len(self._ship_parts) > 0
        candidates = [
            os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4", "wyvern_v4.glb"),
            os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4", "ship.glb"),
        ]
        glb_path = next((p for p in candidates if os.path.exists(p)), None)
        if glb_path is None:
            print("[megacity_v3_composer] Note: ship_v4 GLB not found; skipping parked Wyvern ships.", flush=True)
            self._ship_parts = []
            return False

        before_objs = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=glb_path)
        except Exception as exc:
            print(f"[megacity_v3_composer] Failed to import {glb_path}: {exc}", flush=True)
            self._ship_parts = []
            return False

        new_objs = [o for o in bpy.data.objects if o not in before_objs]
        bpy.context.view_layer.update()
        parts: list[tuple[bpy.types.Mesh, Matrix, list[bpy.types.Material | None]]] = []
        min_z = 1e9
        for o in new_objs:
            if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0:
                wm = o.matrix_world.copy()
                o.data.use_fake_user = True
                # Replace raw GLTF placeholder/debug materials with crisp photorealistic aerospace PBR shaders!
                for mi, m in enumerate(o.data.materials):
                    mname = (m.name.lower() if m is not None else "")
                    if "glass" in mname:
                        new_m = pbr.get_glass_material("Wyvern_PBR_Glass", tint=(0.14, 0.24, 0.34), roughness=0.05, ior=1.52)
                    elif "engine" in mname or "glow" in mname:
                        new_m = pbr.get_emissive_material("Wyvern_PBR_Engine", (0.14, 0.88, 1.0), strength=9.0)
                    elif "light_red" in mname:
                        new_m = pbr.get_emissive_material("Wyvern_PBR_Red", (1.0, 0.14, 0.08), strength=8.0)
                    elif "light_green" in mname:
                        new_m = pbr.get_emissive_material("Wyvern_PBR_Green", (0.14, 0.96, 0.45), strength=7.0)
                    elif "light" in mname or "screen" in mname or "display" in mname:
                        new_m = pbr.get_emissive_material("Wyvern_PBR_White", (0.92, 0.96, 1.0), strength=5.0)
                    elif "hazard" in mname:
                        new_m = pbr.get_layered_material("Wyvern_PBR_Hazard", "painted_steel", tint=(0.94, 0.62, 0.10), climate="none", wealth=0.85, wear=0.20, metallic_override=0.18)
                    elif "accent" in mname:
                        new_m = pbr.get_layered_material("Wyvern_PBR_Accent", "painted_steel", tint=(0.14, 0.32, 0.52), climate="none", wealth=0.88, wear=0.16, metallic_override=0.45)
                    elif "hull_primary" in mname or "hull_trim" in mname:
                        new_m = pbr.get_layered_material("Wyvern_PBR_HullPrimary", "brushed_titanium", tint=(0.82, 0.86, 0.92), climate="none", wealth=0.90, wear=0.18, rough_bias=-0.06, metallic_override=0.58)
                    elif "hull_secondary" in mname or "metal_bare" in mname:
                        new_m = pbr.get_layered_material("Wyvern_PBR_HullSec", "brushed_titanium", tint=(0.50, 0.56, 0.64), climate="none", wealth=0.85, wear=0.24, metallic_override=0.82)
                    else:
                        new_m = pbr.get_layered_material("Wyvern_PBR_ArmorDark", "dark_metal", tint=(0.14, 0.17, 0.22), climate="none", wealth=0.78, wear=0.28, metallic_override=0.80)
                    new_m.use_fake_user = True
                    o.data.materials[mi] = new_m
                mats = [m for m in o.data.materials]
                for corner in o.bound_box:
                    wc = wm @ Vector(corner)
                    if wc.z < min_z:
                        min_z = wc.z
                parts.append((o.data, wm, mats))
        for o in new_objs:
            bpy.data.objects.remove(o, do_unlink=True)

        self._ship_parts = parts
        self._ship_min_z = min_z if min_z < 1e8 else 0.0
        print(f"[megacity_v3_composer] Loaded sculpted Wyvern v4 ({len(parts)} mesh part(s), min_z={self._ship_min_z:.2f}m) from {os.path.basename(glb_path)}", flush=True)
        return len(parts) > 0

    def place_wyvern_ship(
        self,
        collection: bpy.types.Collection,
        loc: tuple[float, float, float],
        yaw_deg: float = 0.0,
        pitch_deg: float = 0.0,
        roll_deg: float = 0.0,
        scale: float = 1.0,
        grounded: bool = True,
        label: str = "WyvernShip",
    ) -> list[bpy.types.Object]:
        if not self._load_wyvern_template():
            return []
        z_lift = (-self._ship_min_z * scale) if grounded else 0.0
        base_m = (
            Matrix.Translation(Vector((loc[0], loc[1], loc[2] + z_lift)))
            @ Euler((math.radians(pitch_deg), math.radians(roll_deg), math.radians(yaw_deg)), "XYZ").to_matrix().to_4x4()
            @ Matrix.Scale(scale, 4)
        )
        placed: list[bpy.types.Object] = []
        for idx, (mesh, local_m, _mats) in enumerate(self._ship_parts or []):
            o = bpy.data.objects.new(f"{label}_{idx}", mesh)
            o.matrix_world = base_m @ local_m
            collection.objects.link(o)
            placed.append(o)
        return placed


# ---------------------------------------------------------------------------
# Opaque Tower Core Spine + Bespoke Non-Repeating Megatower Builder!
# ---------------------------------------------------------------------------
def _add_tower_core(
    col: bpy.types.Collection,
    name: str,
    cx: float,
    cy: float,
    z0: float,
    z1: float,
    wx: float,
    wy: float,
    yaw_deg: float,
    biome: str,
    variant: str,
) -> None:
    """Adds an opaque dark structural elevator/service core inside a skyscraper so zero sky leaks through joints."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mc3.get_mc3_material("mc3_concrete_dark", biome=biome, variant=variant))
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector((cx, cy, 0.5 * (z0 + z1)))
    obj.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    obj.scale = Vector((wx, wy, max(1.0, z1 - z0)))
    col.objects.link(obj)


def _place_facade_ring(
    cache: Mc3ComponentCache,
    col: bpy.types.Collection,
    cx: float,
    cy: float,
    z: float,
    nx_bays: int,
    ny_bays: int,
    yaw_deg: float,
    south_part: str,
    north_part: str,
    west_part: str,
    east_part: str,
    biome: str,
    variant: str,
    scale_xy: float = 1.0,
    scale_z: float = 1.0,
    billboard_idx: int | None = None,
    interior_override: str | None = None,
) -> None:
    """Wraps a tower storey ring (nx_bays x ny_bays of 16m modules) cleanly around (cx, cy, z) with yaw_deg."""
    bay = 16.0 * scale_xy
    half_x = nx_bays * bay * 0.5
    half_y = ny_bays * bay * 0.5
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)

    def _to_world(lx: float, ly: float) -> tuple[float, float]:
        return (cx + lx * c - ly * s, cy + lx * s + ly * c)

    # South face (-Y local, facing -Y => local rot 0)
    for i in range(nx_bays):
        lx = -half_x + (i + 0.5) * bay
        wx, wy = _to_world(lx, -half_y)
        cache.place(col, south_part, (wx, wy, z), rot_deg=(0, 0, yaw_deg),
                    scale=(scale_xy, scale_xy, scale_z), biome=biome, variant=variant,
                    billboard_idx=billboard_idx, interior_override=interior_override)
    # North face (+Y local, facing +Y => local rot 180)
    for i in range(nx_bays):
        lx = -half_x + (i + 0.5) * bay
        wx, wy = _to_world(lx, half_y)
        cache.place(col, north_part, (wx, wy, z), rot_deg=(0, 0, yaw_deg + 180.0),
                    scale=(scale_xy, scale_xy, scale_z), biome=biome, variant=variant,
                    billboard_idx=billboard_idx, interior_override=interior_override)
    # East face (+X local, facing +X => local rot 90)
    for j in range(ny_bays):
        ly = -half_y + (j + 0.5) * bay
        wx, wy = _to_world(half_x, ly)
        cache.place(col, east_part, (wx, wy, z), rot_deg=(0, 0, yaw_deg + 90.0),
                    scale=(scale_xy, scale_xy, scale_z), biome=biome, variant=variant,
                    billboard_idx=billboard_idx, interior_override=interior_override)
    # West face (-X local, facing -X => local rot -90)
    for j in range(ny_bays):
        ly = -half_y + (j + 0.5) * bay
        wx, wy = _to_world(-half_x, ly)
        cache.place(col, west_part, (wx, wy, z), rot_deg=(0, 0, yaw_deg - 90.0),
                    scale=(scale_xy, scale_xy, scale_z), biome=biome, variant=variant,
                    billboard_idx=billboard_idx, interior_override=interior_override)


def build_megatower(
    cache: Mc3ComponentCache,
    col: bpy.types.Collection,
    archetype: str,
    cx: float,
    cy: float,
    base_z: float,
    target_height: float,
    yaw_deg: float = 0.0,
    biome: str = "vesper",
    variant: str = "default",
    billboard_idx: int = 0,
    tag: str = "Tower",
) -> float:
    """Builds 1 of 7 radically unique megatower archetypes (120m - 320m tall, ZERO repeating window grids!).

    Returns the final pinnacle Z height in world meters.
    """
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return (cx + lx * c - ly * s, cy + lx * s + ly * c, lz)

    # 1. ARCHETYPE: HERO SLOPED BRUTALIST MEGA-ARCOLOGY (250m - 320m tall!)
    if archetype == "arcology_ziggurat":
        # Massive 48m battered base podium
        p_scale = 1.48
        cache.place(col, "mc3_mega_podium_sloped_32m", (cx, cy, base_z), rot_deg=(0, 0, yaw_deg),
                    scale=(p_scale, p_scale, 1.35), biome=biome, variant=variant, label=f"{tag}_Podium")
        z = base_z + 24.0 * 1.35

        # Lower colossal battered shaft (2x2 bays = 38.4m wide @ 1.22x scale): brutalist monolith + HVAC transfer!
        sc_lo = 1.22
        _add_tower_core(col, f"{tag}_CoreLo", cx, cy, z - 2.0, z + MACRO_H * 2.8, 34.0, 34.0, yaw_deg, biome, variant)
        for step_i, parts in enumerate((
            ("mc3_facade_brutalist_monolith_16m", "mc3_facade_brutalist_monolith_16m", "mc3_facade_brutalist_monolith_16m", "mc3_facade_brutalist_monolith_16m"),
            ("mc3_facade_brutalist_monolith_16m", "mc3_facade_exoskeleton_16m",        "mc3_facade_brutalist_monolith_16m", "mc3_facade_exoskeleton_16m"),
        )):
            _place_facade_ring(cache, col, cx, cy, z, 2, 2, yaw_deg, *parts, biome=biome, variant=variant,
                               scale_xy=sc_lo, scale_z=1.12, interior_override="mc3_interior_sparse")
            z += MACRO_H * 1.12
        # Mechanical HVAC transfer belt
        _place_facade_ring(cache, col, cx, cy, z, 2, 2, yaw_deg,
                           "mc3_facade_mech_transfer_16m", "mc3_facade_mech_transfer_16m",
                           "mc3_facade_mech_transfer_16m", "mc3_facade_mech_transfer_16m",
                           biome=biome, variant=variant, scale_xy=sc_lo, scale_z=1.15)
        z += (GRID_H * 2.0) * 1.15

        # Mid shaft stepped inward (2x2 @ 1.0x = 32m wide): Diagonal exoskeleton + OPEN RECESSED SKY-HANGAR + Stepped Terrace!
        mid_tiers = max(4, int((target_height - (z - base_z) - 85.0) / MACRO_H))
        z_mid_start = z
        # Core BELOW the sky-hangar tier (tier 0)
        _add_tower_core(col, f"{tag}_CoreMid0", cx, cy, z_mid_start - 2.0, z_mid_start + MACRO_H + 0.5, 27.6, 27.6, yaw_deg, biome, variant)
        # Core BEHIND the sky-hangar cavity (recessed back in +Y local so the 10m-deep hangar cavity is 100% OPEN!)
        hx_c, hy_c, _ = _w(0.0, 5.5, 0.0)
        _add_tower_core(col, f"{tag}_CoreMidHangarBack", hx_c, hy_c, z_mid_start + MACRO_H, z_mid_start + MACRO_H * 2.0, 27.6, 15.0, yaw_deg, biome, variant)
        # Core ABOVE the sky-hangar tier
        _add_tower_core(col, f"{tag}_CoreMidHi", cx, cy, z_mid_start + MACRO_H * 2.0, z_mid_start + mid_tiers * MACRO_H + 4.0, 27.6, 27.6, yaw_deg, biome, variant)
        for ti in range(mid_tiers):
            if ti == 1:
                # Open South face for the hero recessed sky-hangar cutout! (Place side bays on N/E/W only, sky-hangar spans S!)
                for side_name, p_comp, lx, ly, lrot in (
                    ("N0", "mc3_facade_brutalist_monolith_16m", -8.0,  16.0, 180.0),
                    ("N1", "mc3_facade_brutalist_monolith_16m",  8.0,  16.0, 180.0),
                    ("E0", "mc3_facade_exoskeleton_16m",         16.0, -8.0,  90.0),
                    ("E1", "mc3_facade_exoskeleton_16m",         16.0,  8.0,  90.0),
                    ("W0", "mc3_facade_exoskeleton_16m",        -16.0, -8.0, -90.0),
                    ("W1", "mc3_facade_exoskeleton_16m",        -16.0,  8.0, -90.0),
                ):
                    wx, wy, _ = _w(lx, ly, z)
                    cache.place(col, p_comp, (wx, wy, z), rot_deg=(0, 0, yaw_deg + lrot), biome=biome, variant=variant)
                # Flanking narrow armored cheeks beside the centered sky-hangar cutout on South face
                for sx in (-12.2, 12.2):
                    wx, wy, _ = _w(sx, -16.0, z)
                    cache.place(col, "mc3_facade_brutalist_monolith_16m", (wx, wy, z),
                                rot_deg=(0, 0, yaw_deg), scale=(0.48, 1.0, 1.0), biome=biome, variant=variant)
                # Hero OPEN recessed mid-tower sky-hangar bay carved directly into the South face!
                cache.place(col, "mc3_facade_skyhangar_cutout_16m", _w(0.0, -16.2, z),
                            rot_deg=(0, 0, yaw_deg), scale=(1.16, 1.16, 1.02), biome=biome, variant=variant)
                z += MACRO_H
            elif ti == 3:
                _place_facade_ring(cache, col, cx, cy, z, 2, 2, yaw_deg,
                                   "mc3_facade_mech_transfer_16m", "mc3_facade_mech_transfer_16m",
                                   "mc3_facade_mech_transfer_16m", "mc3_facade_mech_transfer_16m",
                                   biome=biome, variant=variant)
                z += GRID_H * 2.0
            elif ti == 4:
                _place_facade_ring(cache, col, cx, cy, z, 2, 2, yaw_deg,
                                   "mc3_facade_stepped_terrace_16m", "mc3_facade_brutalist_monolith_16m",
                                   "mc3_facade_stepped_terrace_16m", "mc3_facade_stepped_terrace_16m",
                                   biome=biome, variant=variant, interior_override="mc3_interior_warm")
                z += MACRO_H
            else:
                s_part = "mc3_facade_exoskeleton_16m" if (ti % 2 == 0) else "mc3_facade_brutalist_monolith_16m"
                side_p = "mc3_facade_brutalist_monolith_16m" if (ti % 2 == 0) else "mc3_facade_exoskeleton_16m"
                _place_facade_ring(cache, col, cx, cy, z, 2, 2, yaw_deg,
                                   s_part, side_p, side_p, s_part,
                                   biome=biome, variant=variant,
                                   interior_override="mc3_interior_cool" if ti % 2 == 0 else "mc3_interior_sparse")
                z += MACRO_H

        # External high-speed vertical transit tube running up the East face of the arcology!
        tz = base_z + 40.0
        while tz < z - 16.0:
            cache.place(col, "mc3_vertical_transit_tube_16m", _w(17.5, -5.0, tz),
                        rot_deg=(0, 0, yaw_deg + 90.0), scale=(1.1, 1.1, 1.0), biome=biome, variant=variant)
            tz += MACRO_H

        # Upper setback shaft (1x1 @ 1.48x = 23.7m wide) + colossal Mayan/Tyrell Ziggurat Crown + Atmo Spire!
        _add_tower_core(col, f"{tag}_CoreTop", cx, cy, z - 4.0, z + MACRO_H * 2.2, 22.8, 22.8, yaw_deg, biome, variant)
        for ui in range(2):
            p = "mc3_facade_brutalist_monolith_16m" if ui == 0 else "mc3_facade_exoskeleton_16m"
            _place_facade_ring(cache, col, cx, cy, z, 1, 1, yaw_deg, p, p, p, p,
                               biome=biome, variant=variant, scale_xy=1.48, scale_z=1.08, interior_override="mc3_interior_warm")
            z += MACRO_H * 1.08
        cache.place(col, "mc3_crown_ziggurat_step_24m", (cx, cy, z), rot_deg=(0, 0, yaw_deg),
                    scale=(1.18, 1.18, 1.35), biome=biome, variant=variant, label=f"{tag}_ZigguratCrown")
        z += 22.0 * 1.35
        cache.place(col, "mc3_atmo_condenser_tower_24m", (cx, cy, z - 1.5), rot_deg=(0, 0, yaw_deg),
                    scale=(0.85, 0.85, 1.10), biome=biome, variant=variant)
        return z + 30.0

    # 2. ARCHETYPE: CURVED AEROSPACE BIODOME CONSERVATORY TOWER (175m - 220m tall!)
    if archetype == "biodome_civic":
        cache.place(col, "mc3_mega_podium_sloped_32m", (cx, cy, base_z), rot_deg=(0, 0, yaw_deg),
                    scale=(0.95, 0.95, 0.95), biome=biome, variant=variant)
        z = base_z + 22.8
        n_tiers = max(6, int((target_height - 52.0) / MACRO_H))
        _add_tower_core(col, f"{tag}_Core", cx, cy, z - 4.0, z + n_tiers * MACRO_H, 17.5, 17.5, yaw_deg, biome, variant)
        for ti in range(n_tiers):
            if ti in (2, 5):
                _place_facade_ring(cache, col, cx, cy, z, 1, 1, yaw_deg,
                                   "mc3_facade_mech_transfer_16m", "mc3_facade_mech_transfer_16m",
                                   "mc3_facade_mech_transfer_16m", "mc3_facade_mech_transfer_16m",
                                   biome=biome, variant=variant, scale_xy=1.32)
                z += GRID_H * 2.0
            elif ti == 3:
                _place_facade_ring(cache, col, cx, cy, z, 1, 1, yaw_deg,
                                   "mc3_facade_stepped_terrace_16m", "mc3_facade_curved_atrium_16m",
                                   "mc3_facade_curved_atrium_16m", "mc3_facade_stepped_terrace_16m",
                                   biome=biome, variant=variant, scale_xy=1.32, interior_override="mc3_interior_warm")
                z += MACRO_H
            else:
                _place_facade_ring(cache, col, cx, cy, z, 1, 1, yaw_deg,
                                   "mc3_facade_curved_atrium_16m", "mc3_facade_curved_atrium_16m",
                                   "mc3_facade_curved_atrium_16m", "mc3_facade_curved_atrium_16m",
                                   biome=biome, variant=variant, scale_xy=1.32,
                                   interior_override="mc3_interior_warm" if ti % 2 == 0 else "mc3_interior_cool")
                z += MACRO_H
        # Crowned with the soaring glowing geodesic Bio-Dome Conservatory!
        cache.place(col, "mc3_crown_biodome_conservatory_24m", (cx, cy, z), rot_deg=(0, 0, yaw_deg),
                    scale=(1.12, 1.12, 1.20), biome=biome, variant=variant, label=f"{tag}_BioDome")
        return z + 24.0

    # 3. ARCHETYPE: ASYMMETRIC CANTILEVERED WING CORPORATE TOWER (195m - 255m tall!)
    if archetype == "cantilever_corp":
        cache.place(col, "mc3_mega_podium_sloped_32m", (cx, cy, base_z), rot_deg=(0, 0, yaw_deg),
                    scale=(1.05, 1.05, 1.05), biome=biome, variant=variant)
        z = base_z + 25.2
        n_tiers = max(7, int((target_height - 56.0) / MACRO_H))
        _add_tower_core(col, f"{tag}_Core", cx, cy, z - 4.0, z + n_tiers * MACRO_H, 23.0, 23.0, yaw_deg, biome, variant)
        for ti in range(n_tiers):
            if ti == 2:
                # Giant crisp glowing holographic billboard on South face + exoskeleton sides!
                _place_facade_ring(cache, col, cx, cy, z, 1, 1, yaw_deg,
                                   "mc3_facade_holo_billboard_16m", "mc3_facade_brutalist_monolith_16m",
                                   "mc3_facade_exoskeleton_16m", "mc3_facade_holo_billboard_16m",
                                   biome=biome, variant=variant, scale_xy=1.52, billboard_idx=billboard_idx)
                z += MACRO_H
            elif ti == 4:
                _place_facade_ring(cache, col, cx, cy, z, 1, 1, yaw_deg,
                                   "mc3_facade_mech_transfer_16m", "mc3_facade_mech_transfer_16m",
                                   "mc3_facade_mech_transfer_16m", "mc3_facade_mech_transfer_16m",
                                   biome=biome, variant=variant, scale_xy=1.52)
                z += GRID_H * 2.0
            elif ti == 5:
                _place_facade_ring(cache, col, cx, cy, z, 1, 1, yaw_deg,
                                   "mc3_facade_stepped_terrace_16m", "mc3_facade_exoskeleton_16m",
                                   "mc3_facade_stepped_terrace_16m", "mc3_facade_exoskeleton_16m",
                                   biome=biome, variant=variant, scale_xy=1.52, interior_override="mc3_interior_warm")
                z += MACRO_H
            else:
                _place_facade_ring(cache, col, cx, cy, z, 1, 1, yaw_deg,
                                   "mc3_facade_exoskeleton_16m", "mc3_facade_brutalist_monolith_16m",
                                   "mc3_facade_exoskeleton_16m", "mc3_facade_brutalist_monolith_16m",
                                   biome=biome, variant=variant, scale_xy=1.52,
                                   interior_override="mc3_interior_cool" if ti % 2 == 0 else "mc3_interior_sparse")
                z += MACRO_H
        # Dramatic asymmetric cantilevered corporate wing jutting 24m+ past the shaft!
        cache.place(col, "mc3_crown_cantilever_wing_24m", (cx, cy, z), rot_deg=(0, 0, yaw_deg),
                    scale=(1.15, 1.15, 1.25), biome=biome, variant=variant, label=f"{tag}_WingCrown")
        return z + 26.0

    # 4. ARCHETYPE: TWIN-BLADE FINANCIAL SPIRE (215m - 275m tall!)
    if archetype == "twin_blade_spire":
        cache.place(col, "mc3_mega_podium_sloped_32m", (cx, cy, base_z), rot_deg=(0, 0, yaw_deg),
                    scale=(0.98, 0.98, 1.0), biome=biome, variant=variant)
        z = base_z + 24.0
        n_tiers = max(8, int((target_height - 72.0) / MACRO_H))
        _add_tower_core(col, f"{tag}_Core", cx, cy, z - 4.0, z + n_tiers * MACRO_H, 20.5, 20.5, yaw_deg, biome, variant)
        for ti in range(n_tiers):
            sc = 1.40 if ti < n_tiers // 2 else 1.22
            if ti == 1:
                _place_facade_ring(cache, col, cx, cy, z, 1, 1, yaw_deg,
                                   "mc3_facade_holo_billboard_16m", "mc3_facade_curved_atrium_16m",
                                   "mc3_facade_exoskeleton_16m", "mc3_facade_exoskeleton_16m",
                                   biome=biome, variant=variant, scale_xy=sc, billboard_idx=(billboard_idx + 2) % 4)
                z += MACRO_H
            elif ti in (3, 6):
                _place_facade_ring(cache, col, cx, cy, z, 1, 1, yaw_deg,
                                   "mc3_facade_mech_transfer_16m", "mc3_facade_mech_transfer_16m",
                                   "mc3_facade_mech_transfer_16m", "mc3_facade_mech_transfer_16m",
                                   biome=biome, variant=variant, scale_xy=sc)
                z += GRID_H * 2.0
            else:
                p_sn = "mc3_facade_curved_atrium_16m" if (ti % 2 == 0) else "mc3_facade_exoskeleton_16m"
                p_ew = "mc3_facade_exoskeleton_16m" if (ti % 2 == 0) else "mc3_facade_stepped_terrace_16m"
                _place_facade_ring(cache, col, cx, cy, z, 1, 1, yaw_deg, p_sn, p_sn, p_ew, p_ew,
                                   biome=biome, variant=variant, scale_xy=sc,
                                   interior_override="mc3_interior_warm" if ti % 3 == 0 else "mc3_interior_cool")
                z += MACRO_H
        # External vertical transit tube climbing the West face
        tz = base_z + 28.0
        while tz < z - 20.0:
            cache.place(col, "mc3_vertical_transit_tube_16m", _w(-12.2, 0.0, tz),
                        rot_deg=(0, 0, yaw_deg - 90.0), scale=(1.0, 1.0, 1.0), biome=biome, variant=variant)
            tz += MACRO_H
        # Soaring 32m+ Twin-Blade Aerospace Spire Crown!
        cache.place(col, "mc3_crown_twin_blade_spire_32m", (cx, cy, z), rot_deg=(0, 0, yaw_deg),
                    scale=(1.12, 1.12, 1.32), biome=biome, variant=variant, label=f"{tag}_TwinBlade")
        return z + 58.0

    # 5. ARCHETYPE: SKYPORT OPS & MID-TOWER SKY-HANGAR TOWER (145m - 190m tall!)
    if archetype == "skyport_ops":
        cache.place(col, "mc3_mega_podium_sloped_32m", (cx, cy, base_z), rot_deg=(0, 0, yaw_deg),
                    scale=(1.02, 1.02, 0.90), biome=biome, variant=variant)
        z = base_z + 21.6
        n_tiers = max(5, int((target_height - 36.0) / MACRO_H))
        # Split core around tier 2 so the recessed 9m-deep sky-hangar cavity is 100% OPEN (zero plugged wall!)
        _add_tower_core(col, f"{tag}_CoreLo", cx, cy, z - 2.0, z + MACRO_H * 2.0, 20.4, 20.4, yaw_deg, biome, variant)
        _add_tower_core(col, f"{tag}_CoreHi", cx, cy, z + MACRO_H * 3.0, z + n_tiers * MACRO_H - 2.0, 20.4, 20.4, yaw_deg, biome, variant)
        for ti in range(n_tiers):
            if ti == 2:
                # Recessed glowing mid-tower sky-hangar carved right into the South facade (100% OPEN cavity!)
                _place_facade_ring(cache, col, cx, cy, z, 1, 1, yaw_deg,
                                   "mc3_facade_skyhangar_cutout_16m", "mc3_facade_brutalist_monolith_16m",
                                   "mc3_facade_brutalist_monolith_16m", "mc3_facade_exoskeleton_16m",
                                   biome=biome, variant=variant, scale_xy=1.50)
                z += MACRO_H
            elif ti == 4:
                _place_facade_ring(cache, col, cx, cy, z, 1, 1, yaw_deg,
                                   "mc3_facade_holo_billboard_16m", "mc3_facade_brutalist_monolith_16m",
                                   "mc3_facade_mech_transfer_16m", "mc3_facade_exoskeleton_16m",
                                   biome=biome, variant=variant, scale_xy=1.50, billboard_idx=(billboard_idx + 3) % 4)
                z += MACRO_H
            elif ti == 3:
                _place_facade_ring(cache, col, cx, cy, z, 1, 1, yaw_deg,
                                   "mc3_facade_mech_transfer_16m", "mc3_facade_mech_transfer_16m",
                                   "mc3_facade_mech_transfer_16m", "mc3_facade_mech_transfer_16m",
                                   biome=biome, variant=variant, scale_xy=1.50)
                z += GRID_H * 2.0
            else:
                _place_facade_ring(cache, col, cx, cy, z, 1, 1, yaw_deg,
                                   "mc3_facade_brutalist_monolith_16m", "mc3_facade_brutalist_monolith_16m",
                                   "mc3_facade_exoskeleton_16m", "mc3_facade_brutalist_monolith_16m",
                                   biome=biome, variant=variant, scale_xy=1.50, interior_override="mc3_interior_sparse")
                z += MACRO_H
        # Crowned with heavy armored rooftop skyport pad (ZERO 'H'!)
        cache.place(col, "mc3_crown_flat_skyport_24m", (cx, cy, z), rot_deg=(0, 0, yaw_deg),
                    scale=(1.05, 1.05, 1.05), biome=biome, variant=variant, label=f"{tag}_RoofSkyport")
        return z + 18.0

    # 6. ARCHETYPE: STEPPED TERRACE RESIDENTIAL / MIXED-USE COMPLEX (120m - 175m tall!)
    if archetype == "stepped_terrace_slab":
        cache.place(col, "mc3_mega_podium_sloped_32m", (cx, cy, base_z), rot_deg=(0, 0, yaw_deg),
                    scale=(1.15, 0.85, 0.80), biome=biome, variant=variant)
        z = base_z + 19.2
        n_tiers = max(5, int((target_height - 34.0) / MACRO_H))
        _add_tower_core(col, f"{tag}_Core", cx, cy, z - 4.0, z + n_tiers * MACRO_H, 30.0, 15.5, yaw_deg, biome, variant)
        for ti in range(n_tiers):
            if ti == 2:
                _place_facade_ring(cache, col, cx, cy, z, 2, 1, yaw_deg,
                                   "mc3_facade_mech_transfer_16m", "mc3_facade_mech_transfer_16m",
                                   "mc3_facade_mech_transfer_16m", "mc3_facade_mech_transfer_16m",
                                   biome=biome, variant=variant)
                z += GRID_H * 2.0
            else:
                p_sn = "mc3_facade_stepped_terrace_16m" if (ti % 2 == 0) else "mc3_facade_curved_atrium_16m"
                p_ew = "mc3_facade_brutalist_monolith_16m" if (ti % 2 == 0) else "mc3_facade_stepped_terrace_16m"
                _place_facade_ring(cache, col, cx, cy, z, 2, 1, yaw_deg, p_sn, p_sn, p_ew, p_ew,
                                   biome=biome, variant=variant,
                                   interior_override="mc3_interior_warm" if ti % 2 == 0 else "mc3_interior_cool")
                z += MACRO_H
        # Twin industrial/civic rooftop mechanical arrays capping the wide slab!
        for ox in (-8.2, 8.2):
            cache.place(col, "mc3_crown_mech_array_16m", _w(ox, 0.0, z), rot_deg=(0, 0, yaw_deg + (0 if ox < 0 else 180)),
                        scale=(1.0, 1.0, 1.0), biome=biome, variant=variant)
        return z + 16.0

    # 7. ARCHETYPE: INDUSTRIAL ATMOSPHERIC SCRUBBER MONOLITH (110m - 160m tall!)
    cache.place(col, "mc3_mega_podium_sloped_32m", (cx, cy, base_z), rot_deg=(0, 0, yaw_deg),
                scale=(0.88, 0.88, 0.85), biome=biome, variant=variant)
    z = base_z + 20.4
    n_tiers = max(4, int((target_height - 56.0) / MACRO_H))
    _add_tower_core(col, f"{tag}_Core", cx, cy, z - 4.0, z + n_tiers * MACRO_H, 16.0, 16.0, yaw_deg, biome, variant)
    for ti in range(n_tiers):
        if ti % 2 == 1:
            _place_facade_ring(cache, col, cx, cy, z, 1, 1, yaw_deg,
                               "mc3_facade_mech_transfer_16m", "mc3_facade_mech_transfer_16m",
                               "mc3_facade_mech_transfer_16m", "mc3_facade_mech_transfer_16m",
                               biome=biome, variant=variant, scale_xy=1.12)
            z += GRID_H * 2.0
        else:
            _place_facade_ring(cache, col, cx, cy, z, 1, 1, yaw_deg,
                               "mc3_facade_brutalist_monolith_16m", "mc3_facade_brutalist_monolith_16m",
                               "mc3_facade_brutalist_monolith_16m", "mc3_facade_brutalist_monolith_16m",
                               biome=biome, variant=variant, scale_xy=1.12)
            z += MACRO_H
    cache.place(col, "mc3_crown_mech_array_16m", (cx, cy, z), rot_deg=(0, 0, yaw_deg),
                scale=(1.12, 1.12, 1.05), biome=biome, variant=variant)
    cache.place(col, "mc3_atmo_condenser_tower_24m", (cx, cy, z + 2.2), rot_deg=(0, 0, yaw_deg),
                scale=(1.15, 1.15, 1.35), biome=biome, variant=variant)
    return z + 46.0


# ---------------------------------------------------------------------------
# Elevated Mega-Viaduct & Slender Aerial Shuttle Light-Trail Helpers
# ---------------------------------------------------------------------------
def build_mega_viaduct_line(
    cache: Mc3ComponentCache,
    col: bpy.types.Collection,
    p_start: tuple[float, float, float],
    p_end: tuple[float, float, float],
    biome: str = "vesper",
    pier_every: int = 2,
    add_train_streaks: bool = True,
) -> None:
    """Places a sweeping grand-scale elevated maglev viaduct on 48m piers between p_start and p_end."""
    v0, v1 = Vector(p_start), Vector(p_end)
    dv = v1 - v0
    length = dv.length
    n_segs = max(2, int(round(length / 24.0)))
    # Deck runs along local +Y, so yaw rotates +Y toward dv
    yaw_deg = math.degrees(math.atan2(dv.y, dv.x)) - 90.0

    for i in range(n_segs):
        t = (i + 0.5) / n_segs
        pos = v0.lerp(v1, t)
        cache.place(col, "mc3_mega_viaduct_deck_24m", tuple(pos), rot_deg=(0, 0, yaw_deg), biome=biome)
        if i % pier_every == 0 or i == n_segs - 1:
            cache.place(col, "mc3_mega_viaduct_pier_48m", (pos.x, pos.y, pos.z - 3.35),
                        rot_deg=(0, 0, yaw_deg), biome=biome)

    if add_train_streaks:
        # Sleek luminous maglev transit light streak gliding smoothly along the viaduct rails!
        rad = math.radians(yaw_deg)
        right = Vector((math.cos(rad), math.sin(rad), 0.0))
        for lane_s, frac0, frac1, mat_slot in (
            (-4.6, 0.22, 0.44, "mc3_emissive_cyan"),
            ( 4.6, 0.56, 0.78, "mc3_emissive_amber"),
        ):
            a = v0.lerp(v1, frac0) + right * lane_s + Vector((0, 0, 1.35))
            b_pt = v0.lerp(v1, frac1) + right * lane_s + Vector((0, 0, 1.35))
            _add_glow_ribbon(col, f"MaglevStreak_{biome}_{lane_s:.0f}", tuple(a), tuple(b_pt),
                             width=0.45, height=0.35, mat_slot=mat_slot, biome=biome)


def _add_glow_ribbon(
    col: bpy.types.Collection,
    name: str,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    width: float,
    height: float,
    mat_slot: str,
    biome: str,
) -> None:
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    if d.length < 0.5:
        return
    mid = (v0 + v1) * 0.5
    quat = d.normalized().to_track_quat("Z", "Y")
    bm = bmesh.new()
    m = Matrix.Translation(mid) @ quat.to_matrix().to_4x4() @ Matrix.Diagonal((width, height, d.length, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mc3.get_mc3_material(mat_slot, biome=biome))
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)


def add_aerial_shuttle_trails(col: bpy.types.Collection, biome: str = "vesper") -> None:
    """Intentionally omitted — real sculpted Wyvern v4 starships establish scale without artificial glowing sky rods."""
    return None


# ---------------------------------------------------------------------------
# Epic 2km Planetary Terrain, Reflective Twilight Ocean & Drifting Valley Mist
# ---------------------------------------------------------------------------
def add_drifting_mist_deck(
    col: bpy.types.Collection,
    z_height: float,
    span_x: float = 1100.0,
    span_y: float = 950.0,
    center_y: float = 80.0,
    color: tuple[float, float, float] = (0.68, 0.80, 0.94),
    alpha_max: float = 0.24,
    name: str = "ValleyMistDeck",
) -> bpy.types.Object:
    """Adds a soft procedural drifting cloud/mist layer hugging alpine valleys & distant mountain bases."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=4, y_segments=4, size=0.5)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    mat = bpy.data.materials.new(f"Mat_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    if bsdf.inputs.get("Emission Color") is not None:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.35

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.5
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.34
    mr.inputs["From Max"].default_value = 0.74
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = alpha_max
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Alpha"])

    # Disable shadow casting from mist plane so sunlit snow/city stays crisp!
    lp = nt.nodes.new("ShaderNodeLightPath")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector((0.0, center_y, z_height))
    obj.scale = Vector((span_x, span_y, 1.0))
    col.objects.link(obj)
    return obj


def build_vesper_alpine_terrain(col: bpy.types.Collection) -> bpy.types.Object:
    """1.8 km monumental glacial alpine mountain range framing Vesper New Highspire + recessed snowy valley gorge."""
    ground_mat = pbr.get_layered_material(
        "MC3_terrain_vesper_alpine", "cliff_rock",
        tint=(0.20, 0.25, 0.33), climate="arctic", climate_amount=0.58,
        wealth=0.60, wear=0.45, uv_scale=0.025, triplanar=True,
        rough_bias=0.08, bump_strength=1.65,
    )
    bm = bmesh.new()
    nx, ny = 128, 112
    xs = np.linspace(-980.0, 980.0, nx + 1)
    ys = np.linspace(-420.0, 1280.0, ny + 1)
    grid = []
    for x in xs:
        row = []
        for y in ys:
            # Foreground viaduct valley gorge at Y in [-240..-80] dips down to Z = -46m so 48m viaduct piers stride across!
            # City & starport plateau sits cleanly recessed at Z = -10.5m across X in [-245..245], Y in [-80..220]
            if y < -80.0:
                t_val = min(1.0, (-80.0 - y) / 65.0)
                t_val = t_val * t_val * (3.0 - 2.0 * t_val)
                base_z = -10.5 - 32.0 * t_val
                # Gentle alpine ridges on far flanks outside X in [-260..260]
                side_d = max(0.0, abs(x) - 250.0)
                side_h = (side_d / 320.0) ** 1.45 * 220.0 * (0.65 + 0.55 * abs(math.sin(x * 0.008 + y * 0.006)))
                z = base_z + side_h + math.sin(x * 0.025) * math.cos(y * 0.022) * 3.5
            else:
                dx = max(0.0, abs(x) - 240.0)
                dy = max(0.0, y - 225.0)
                edge_d = math.hypot(dx, dy)
                if edge_d < 1.0:
                    z = -10.5
                else:
                    ramp = min(1.0, edge_d / 110.0)
                    ramp = ramp * ramp * (3.0 - 2.0 * ramp)
                    # Multi-octave jagged glacial alpine peaks soaring 380m - 540m tall behind the 300m skyline!
                    n1 = math.sin(x * 0.0068 + 0.4) * math.cos(y * 0.0052 - 0.5)
                    n2 = math.sin(x * 0.015 - y * 0.012) * 0.55
                    n3 = math.cos(x * 0.032 + y * 0.028) * 0.28
                    n4 = math.sin(x * 0.068 - y * 0.055) * 0.12
                    ridge = (abs(n1 + n2) ** 0.72) + abs(n3) * 0.65 + abs(n4) * 0.45
                    back_f = max(0.0, (y - 230.0) / 720.0)
                    side_f = max(0.0, (abs(x) - 260.0) / 560.0)
                    peak_h = (320.0 * (back_f ** 0.85) + 185.0 * (side_f ** 0.95)) * (0.52 + 1.15 * ridge)
                    z = -10.5 + ramp * (18.0 + peak_h)
            row.append(bm.verts.new(Vector((float(x), float(y), float(z)))))
        grid.append(row)

    for ix in range(nx):
        for iy in range(ny):
            try:
                bm.faces.new([grid[ix][iy], grid[ix + 1][iy], grid[ix + 1][iy + 1], grid[ix][iy + 1]])
            except ValueError:
                pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("VesperAlpineTerrain")
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.materials.append(ground_mat)
    obj = bpy.data.objects.new("VesperAlpineTerrain", mesh)
    col.objects.link(obj)
    return obj


def build_kharis_canyon_terrain(col: bpy.types.Collection) -> bpy.types.Object:
    """2 km stratified red-rock desert canyon gorge & soaring flat-topped sandstone mesas for Kharis Sunreach."""
    ground_mat = pbr.get_layered_material(
        "MC3_terrain_kharis_canyon", "red_cliff_rock",
        tint=(0.86, 0.48, 0.24), climate="arid", climate_amount=0.52,
        wealth=0.45, wear=0.60, uv_scale=0.022, triplanar=True,
        rough_bias=0.14, bump_strength=1.55,
    )
    bm = bmesh.new()
    nx, ny = 128, 112
    xs = np.linspace(-980.0, 980.0, nx + 1)
    ys = np.linspace(-420.0, 1280.0, ny + 1)
    grid = []
    for x in xs:
        row = []
        for y in ys:
            # Deep dramatic north-south canyon gorge along X in [-62..+62] at Z = -46m!
            # Flanking terraced canyon city plateaus at X in [-240..-68] and [+68..+240] at Z = -6.0m!
            gorge_w = 56.0 + 14.0 * math.sin(y * 0.008)
            dist_c = abs(x)
            if dist_c < gorge_w:
                z = -46.0 + 2.8 * math.sin(x * 0.04 + y * 0.025)
            elif dist_c < gorge_w + 26.0:
                t = (dist_c - gorge_w) / 26.0
                t = t * t * (3.0 - 2.0 * t)
                z = -46.0 + 40.0 * t
            else:
                z = -6.0
                # Beyond city bounds, rise into colossal terraced red-rock sandstone mesas (280-440m tall!)
                dx = max(0.0, abs(x) - 235.0)
                dy = max(0.0, y - 220.0)
                edge_d = math.hypot(dx, dy)
                if edge_d > 1.0:
                    ramp = min(1.0, edge_d / 95.0)
                    ramp = ramp * ramp * (3.0 - 2.0 * ramp)
                    n1 = math.sin(x * 0.0075 - 0.3) * math.cos(y * 0.0062 + 0.4)
                    n2 = math.cos(x * 0.018 + y * 0.014) * 0.48
                    n3 = math.sin(x * 0.042 - y * 0.036) * 0.22
                    raw_h = (290.0 * max(0.0, (y - 220.0) / 680.0) + 175.0 * max(0.0, (abs(x) - 235.0) / 520.0)) * (0.62 + 0.85 * abs(n1 + n2) + abs(n3) * 0.4)
                    # Stepped sandstone mesa strata!
                    step = 26.0
                    mesa_h = math.floor(raw_h / step) * step + min(step, (raw_h % step) * 2.1)
                    z = -6.0 + ramp * (14.0 + mesa_h)
            # Keep southern camera corridor clean
            if y < -140.0:
                z = min(z, -8.0 + max(0.0, abs(x) - 180.0) * 0.35)
            row.append(bm.verts.new(Vector((float(x), float(y), float(z)))))
        grid.append(row)

    for ix in range(nx):
        for iy in range(ny):
            try:
                bm.faces.new([grid[ix][iy], grid[ix + 1][iy], grid[ix + 1][iy + 1], grid[ix][iy + 1]])
            except ValueError:
                pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("KharisCanyonTerrain")
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.materials.append(ground_mat)
    obj = bpy.data.objects.new("KharisCanyonTerrain", mesh)
    col.objects.link(obj)
    return obj


def build_arden_coastal_ocean_and_headlands(col: bpy.types.Collection) -> None:
    """Builds wide reflective dark twilight harbor ocean + misty coastal headland cliffs behind Arden Port Meridian."""
    # 1. Wide reflective twilight ocean surface at Z = -28.0m (so 48m viaduct piers stride deep into the dark water!)
    ocean_mat = bpy.data.materials.new("MC3_Arden_CoastalOcean")
    ocean_mat.use_nodes = True
    nt = ocean_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.012, 0.024, 0.042, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.065
    bsdf.inputs["IOR"].default_value = 1.333
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.65

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 140.0
    n1.inputs["Detail"].default_value = 6.0
    n1.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 420.0
    n2.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])

    mix_n = nt.nodes.new("ShaderNodeMix")
    mix_n.data_type = "FLOAT"
    mix_n.inputs[0].default_value = 0.35
    nt.links.new(n1.outputs["Fac"], mix_n.inputs[2])
    nt.links.new(n2.outputs["Fac"], mix_n.inputs[3])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.18
    nt.links.new(mix_n.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=8, y_segments=8, size=1400.0)
    omesh = bpy.data.meshes.new("ArdenOceanSurface")
    bm.to_mesh(omesh)
    bm.free()
    omesh.materials.append(ocean_mat)
    oobj = bpy.data.objects.new("ArdenOceanSurface", omesh)
    oobj.location = Vector((0.0, 260.0, -28.0))
    col.objects.link(oobj)

    # 2. Distant dark rain-slicked basalt coastal headland cliffs framing the harbor horizon
    cliff_mat = pbr.get_layered_material(
        "MC3_terrain_arden_headland", "cliff_rock",
        tint=(0.07, 0.10, 0.14), climate="temperate", climate_amount=0.18,
        wealth=0.40, wear=0.65, uv_scale=0.045, triplanar=True,
        rough_bias=-0.16, bump_strength=1.85,
    )
    bm2 = bmesh.new()
    nx, ny = 112, 72
    xs = np.linspace(-1100.0, 1100.0, nx + 1)
    ys = np.linspace(220.0, 1320.0, ny + 1)
    grid = []
    for x in xs:
        row = []
        for y in ys:
            dy = max(0.0, y - 280.0)
            ramp = min(1.0, dy / 170.0)
            ramp = ramp * ramp * (3.0 - 2.0 * ramp)
            n1 = math.sin(x * 0.0075 + 0.8) * math.cos(y * 0.006)
            n2 = math.sin(x * 0.022 - y * 0.015) * 0.55
            n3 = math.cos(x * 0.048 + y * 0.038) * 0.28
            ridge = (abs(n1 + n2) ** 0.72) + abs(n3) * 0.55
            h = (250.0 * (dy / 880.0) ** 0.88) * (0.48 + 1.15 * ridge)
            z = -36.0 + ramp * (26.0 + h)
            row.append(bm2.verts.new(Vector((float(x), float(y), float(z)))))
        grid.append(row)
    for ix in range(nx):
        for iy in range(ny):
            try:
                bm2.faces.new([grid[ix][iy], grid[ix + 1][iy], grid[ix + 1][iy + 1], grid[ix][iy + 1]])
            except ValueError:
                pass
    bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
    cmesh = bpy.data.meshes.new("ArdenHeadlands")
    bm2.to_mesh(cmesh)
    bm2.free()
    cmesh.polygons.foreach_set("use_smooth", [True] * len(cmesh.polygons))
    cmesh.materials.append(cliff_mat)
    cobj = bpy.data.objects.new("ArdenHeadlands", cmesh)
    col.objects.link(cobj)


# ---------------------------------------------------------------------------
# SCENE 1: VESPER NEW HIGHSPIRE — 520m x 420m Arctic Alpine Metropolis!
# ---------------------------------------------------------------------------
def compose_vesper_metropolis(
    scene: bpy.types.Scene,
    cache: Mc3ComponentCache,
) -> dict[str, Any]:
    """Composes the full 520m x 420m Vesper New Highspire Metropolis with 18 unique towers, viaduct, starport & Wyvern ships."""
    col = bpy.data.collections.new("VesperMetropolis")
    scene.collection.children.link(col)
    biome = "vesper"

    # 1. Epic 1.8km Alpine Mountain Range + Low Drifting Valley Mist Sheets
    build_vesper_alpine_terrain(col)
    add_drifting_mist_deck(col, z_height=-24.0, span_x=1300.0, span_y=850.0, center_y=60.0,
                           color=(0.66, 0.80, 0.94), alpha_max=0.30, name="VesperValleyMistLow")
    add_drifting_mist_deck(col, z_height=48.0, span_x=1500.0, span_y=620.0, center_y=360.0,
                           color=(0.76, 0.86, 0.96), alpha_max=0.22, name="VesperMountainMistMid")

    # 2. Colossal 360m-long Elevated Maglev Viaduct sweeping across the snowy foreground valley on 48m piers!
    build_mega_viaduct_line(cache, col, (-210.0, -124.0, 4.0), (210.0, -104.0, 4.0), biome=biome, pier_every=2)
    # Secondary eastern branch viaduct sweeping into the mid-city transit hub
    build_mega_viaduct_line(cache, col, (180.0, -106.0, 4.0), (228.0, 120.0, 10.0), biome=biome, pier_every=2, add_train_streaks=False)

    # 3. Sprawling Multi-Pad Starport Apron (160m x 64m) + 2 Sweeping 32m Cantilevered Docking Piers!
    for ix, ax in enumerate((-64.0, -32.0, 0.0, 32.0, 64.0)):
        for iy, ay in enumerate((-64.0, -32.0)):
            cache.place(col, "mc3_starport_apron_32m", (ax, ay, 0.0),
                        rot_deg=(0, 0, 90.0 * ((ix + iy) % 4)), biome=biome, label=f"Apron_{ix}_{iy}")
    # 2 Dramatic 32m cantilevered docking piers jutting out over the alpine valley!
    cache.place(col, "mc3_cantilever_dock_arm_32m", (-48.0, -80.0, 0.0), rot_deg=(0, 0, 0.0), biome=biome, label="DockArm_W")
    cache.place(col, "mc3_cantilever_dock_arm_32m", ( 48.0, -80.0, 0.0), rot_deg=(0, 0, 0.0), biome=biome, label="DockArm_E")

    # 4. Grand Vaulted Arched Transit Station Dome anchoring the center-back of the starport apron!
    cache.place(col, "mc3_plaza_transit_dome_24m", (0.0, -4.0, 0.0), rot_deg=(0, 0, 0.0),
                scale=(1.25, 1.25, 1.25), biome=biome, variant="ivory_civic", label="GrandCentralDome")

    # 5. Sweeping Rows of Faceted Aerospace Starport Cargo Hangars flanking the apron!
    for hx in (-104.0, -104.0, -104.0):
        pass
    for idx, hy in enumerate((-66.0, -40.0, -14.0)):
        cache.place(col, "mc3_cargo_hangar_row_24m", (-96.0, hy, 0.0), rot_deg=(0, 0, -90.0), biome=biome, variant="brutalist_slate")
    for idx, hy in enumerate((-66.0, -40.0, -14.0)):
        cache.place(col, "mc3_cargo_hangar_row_24m", (96.0, hy, 0.0), rot_deg=(0, 0, 90.0), biome=biome, variant="brutalist_slate")
    # Flanking atmospheric condenser towers marking the starport perimeter
    cache.place(col, "mc3_atmo_condenser_tower_24m", (-128.0, -76.0, -2.0), scale=(1.2, 1.2, 1.3), biome=biome)
    cache.place(col, "mc3_atmo_condenser_tower_24m", ( 128.0, -76.0, -2.0), scale=(1.2, 1.2, 1.3), biome=biome)

    # 6. Real Sculpted Photorealistic PBR Wyvern v4 Starships parked on Starport Apron & Docking Piers!
    cache.place_wyvern_ship(col, (-32.0, -64.0, 0.13), yaw_deg=-24.0, scale=1.0, grounded=True, label="Wyvern_PadW")
    cache.place_wyvern_ship(col, (  0.0, -64.0, 0.13), yaw_deg= 34.0, scale=1.0, grounded=True, label="Wyvern_PadC")
    cache.place_wyvern_ship(col, ( 32.0, -32.0, 0.13), yaw_deg=142.0, scale=1.0, grounded=True, label="Wyvern_PadE")
    cache.place_wyvern_ship(col, ( 48.0, -96.0, 0.14), yaw_deg=-12.0, scale=1.0, grounded=True, label="Wyvern_DockArm")
    # One Wyvern ascending gracefully over the western starport approach!
    cache.place_wyvern_ship(col, (-82.0, -104.0, 42.0), yaw_deg=24.0, pitch_deg=11.0, roll_deg=-14.0, scale=1.0, grounded=False, label="Wyvern_Depart")

    # 7. Dense Sprawling Mid-Rise Urban Fabric (40+ varied district blocks across 480m x 260m!)
    rng = np.random.default_rng(2026)
    block_coords = [
        # West sprawling urban district
        (-196, -54), (-172, -52), (-148, -50), (-198, -22), (-170, -20), (-142, -18),
        (-212,  14), (-184,  18), (-154,  22), (-124,  24), (-208,  56), (-176,  60),
        (-146,  64), (-216,  98), (-184, 102), (-152, 106), (-196, 146), (-160, 148),
        # Central avenues between starport & megatowers
        (-62,   16), (-36,   14), ( 36,   14), ( 62,   16),
        (-86,   52), ( 86,   52), (-24,   54), ( 24,   54),
        # East sprawling urban district
        ( 148, -50), ( 172, -52), ( 196, -54), ( 142, -18), ( 170, -20), ( 198, -22),
        ( 124,  24), ( 154,  22), ( 184,  18), ( 212,  14), ( 146,  64), ( 176,  60),
        ( 208,  56), ( 152, 106), ( 184, 102), ( 216,  98), ( 160, 148), ( 196, 146),
    ]
    variants_cycle = ("default", "ivory_civic", "brutalist_slate", "warm_bronze", "glacier_teal", "obsidian_corp")
    for bi, (bx, by) in enumerate(block_coords):
        sx = float(rng.uniform(0.92, 1.45))
        sy = float(rng.uniform(0.92, 1.45))
        sz = float(rng.uniform(0.85, 2.35))
        yaw = float(rng.choice([0.0, 90.0, 180.0, 270.0]))
        cache.place(col, "mc3_lowrise_district_block_16m", (float(bx), float(by), 0.0),
                    rot_deg=(0, 0, yaw), scale=(sx, sy, sz),
                    biome=biome, variant=variants_cycle[bi % len(variants_cycle)])

    # 8. 18 RADICALLY UNIQUE MEGATOWERS (125m - 315m tall! ZERO identical repeating clones!)
    tower_specs = [
        # (archetype, x, y, base_z, target_h, yaw, variant, billboard_idx, tag)
        # HERO CENTRAL SKYLINE SPINE
        ("arcology_ziggurat",    -14.0,  112.0, 0.0, 312.0,   0.0, "brutalist_slate", 0, "HeroArcology"),
        ("twin_blade_spire",      52.0,   92.0, 0.0, 268.0,  12.0, "ivory_civic",     2, "FinancialTwinBlade"),
        ("cantilever_corp",      -68.0,   68.0, 0.0, 232.0,  -8.0, "obsidian_corp",   1, "AeroCantilever"),
        ("biodome_civic",         34.0,   38.0, 0.0, 196.0,   0.0, "ivory_civic",     0, "ConservatoryDome"),
        ("skyport_ops",          -48.0,   24.0, 0.0, 168.0,   6.0, "glacier_teal",    3, "SkyportOpsTower"),

        # MID-DEPTH FLANKING HERO TOWERS (Creating sweeping 420m wide horizon!)
        ("twin_blade_spire",    -116.0,  118.0, 0.0, 244.0, -15.0, "warm_bronze",     0, "WestSpire"),
        ("cantilever_corp",      108.0,   74.0, 0.0, 218.0, 165.0, "glacier_teal",    0, "EastCantilever"),
        ("biodome_civic",       -112.0,   42.0, 0.0, 174.0,  18.0, "default",         1, "WestBioDome"),
        ("stepped_terrace_slab",  94.0,   20.0, 0.0, 148.0,  -6.0, "ivory_civic",     2, "EastTerraceSlab"),
        ("stepped_terrace_slab", -158.0,  86.0, 0.0, 162.0,  14.0, "warm_bronze",     3, "FarWestTerrace"),
        ("skyport_ops",          156.0,  104.0, 0.0, 178.0, -12.0, "obsidian_corp",   1, "FarEastOps"),
        ("atmo_monolith",       -192.0,   44.0, 0.0, 142.0,   0.0, "brutalist_slate", 0, "WestAtmoTower"),
        ("atmo_monolith",        194.0,   52.0, 0.0, 148.0,  90.0, "brutalist_slate", 0, "EastAtmoTower"),

        # DEEP BACKGROUND MEGASCALE SKYLINE (Layered depth against the misty 500m alpine peaks!)
        ("arcology_ziggurat",     92.0,  178.0, 0.0, 286.0,  10.0, "obsidian_corp",   2, "BackArcologyE"),
        ("cantilever_corp",      -84.0,  184.0, 0.0, 254.0, -14.0, "ivory_civic",     0, "BackWingW"),
        ("twin_blade_spire",       6.0,  196.0, 0.0, 276.0,   0.0, "glacier_teal",    1, "BackSpireC"),
        ("biodome_civic",       -156.0,  164.0, 0.0, 198.0,   0.0, "warm_bronze",     3, "BackBioW"),
        ("stepped_terrace_slab", 168.0,  168.0, 0.0, 184.0,  12.0, "brutalist_slate", 0, "BackTerraceE"),
    ]
    heights: dict[str, float] = {}
    for spec in tower_specs:
        arch, tx, ty, bz, th, yaw, var, b_idx, tag = spec
        heights[tag] = build_megatower(cache, col, arch, tx, ty, bz, th, yaw_deg=yaw,
                                       biome=biome, variant=var, billboard_idx=b_idx, tag=tag)

    # 9. High-Altitude Enclosed Panoramic Skybridges linking skyscrapers at varied heights!
    skybridge_links = [
        ((-14.0, 112.0), ( 52.0,  92.0), 118.0),
        ((-14.0, 112.0), (-68.0,  68.0),  86.0),
        ((-48.0,  24.0), ( 34.0,  38.0),  68.0),
        (( 34.0,  38.0), ( 94.0,  20.0),  54.0),
        (( 52.0,  92.0), (108.0,  74.0), 104.0),
        ((-68.0,  68.0), (-112.0, 42.0),  92.0),
    ]
    for (x0, y0), (x1, y1), sz in skybridge_links:
        dist = math.hypot(x1 - x0, y1 - y0)
        yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
        mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        cache.place(col, "mc3_skybridge_truss_24m", (mx, my, sz), rot_deg=(0, 0, yaw),
                    scale=(max(0.85, (dist - 16.0) / 24.0), 1.0, 1.0), biome=biome)

    # 10. Sleek Curved High-Altitude Aerial Shuttle Light-Trails
    add_aerial_shuttle_trails(col, biome=biome)

    return {"scene": "vesper_metropolis", "towers": len(tower_specs), "max_height_m": round(max(heights.values()), 1)}


# ---------------------------------------------------------------------------
# SCENE 2: KHARIS SUNREACH — Desert Sandstone & Bronze Canyon Metropolis!
# (Completely different canyon-spanning layout from Vesper!)
# ---------------------------------------------------------------------------
def compose_kharis_canyon_metropolis(
    scene: bpy.types.Scene,
    cache: Mc3ComponentCache,
) -> dict[str, Any]:
    """Composes Kharis Sunreach straddling a deep red-rock desert canyon gorge with bronze/sandstone architecture."""
    col = bpy.data.collections.new("KharisCanyonMetropolis")
    scene.collection.children.link(col)
    biome = "kharis"

    # 1. Deep North-South Red-Rock Desert Canyon Gorge & Stratified Mesas + Golden Dust Mist
    build_kharis_canyon_terrain(col)
    add_drifting_mist_deck(col, z_height=-26.0, span_x=1200.0, span_y=950.0, center_y=80.0,
                           color=(0.96, 0.70, 0.40), alpha_max=0.28, name="KharisCanyonDustLow")

    # 2. Twin High-Altitude Elevated Viaducts spanning straight ACROSS the deep canyon chasm on 48m piers!
    build_mega_viaduct_line(cache, col, (-185.0, -78.0, 6.0), (185.0, -52.0, 6.0), biome=biome, pier_every=2)
    build_mega_viaduct_line(cache, col, (-150.0,  62.0, 26.0), (150.0,  62.0, 26.0), biome=biome, pier_every=2, add_train_streaks=True)

    # 3. Canyon-Rim Cantilevered Starport Terraces on BOTH West & East Rims + Hangars & Parked Wyvern Ships!
    for ax, ay in ((-108.0, -48.0), (-108.0, -16.0), (108.0, -48.0), (108.0, -16.0)):
        cache.place(col, "mc3_starport_apron_32m", (ax, ay, 0.0), biome=biome)
    # Cantilevered docking arms jutting dramatically OUT OVER the 46m-deep canyon gorge!
    cache.place(col, "mc3_cantilever_dock_arm_32m", (-92.0, -32.0, 0.0), rot_deg=(0, 0,  90.0), biome=biome)
    cache.place(col, "mc3_cantilever_dock_arm_32m", ( 92.0, -32.0, 0.0), rot_deg=(0, 0, -90.0), biome=biome)
    cache.place(col, "mc3_plaza_transit_dome_24m", (-108.0, 18.0, 0.0), rot_deg=(0, 0, 0.0), scale=(1.2, 1.2, 1.2), biome=biome)
    cache.place(col, "mc3_plaza_transit_dome_24m", ( 108.0, 18.0, 0.0), rot_deg=(0, 0, 0.0), scale=(1.2, 1.2, 1.2), biome=biome)
    for hy in (-52.0, -24.0, 4.0):
        cache.place(col, "mc3_cargo_hangar_row_24m", (-142.0, hy, 0.0), rot_deg=(0, 0, -90.0), biome=biome)
        cache.place(col, "mc3_cargo_hangar_row_24m", ( 142.0, hy, 0.0), rot_deg=(0, 0,  90.0), biome=biome)

    # Parked sculpted Wyvern ships on the canyon-rim starport decks
    cache.place_wyvern_ship(col, (-108.0, -48.0, 0.13), yaw_deg=-40.0, scale=1.0, grounded=True, label="KharisWyvernW")
    cache.place_wyvern_ship(col, ( 108.0, -16.0, 0.13), yaw_deg=145.0, scale=1.0, grounded=True, label="KharisWyvernE")
    cache.place_wyvern_ship(col, (   0.0, -18.0, 48.0), yaw_deg=18.0, pitch_deg=8.0, roll_deg=-10.0, scale=1.0, grounded=False, label="KharisWyvernFly")

    # 4. Dense Desert Canyon Rim Mid-Rise Urban Blocks (Stepped along West & East Mesa Plateaus!)
    rng = np.random.default_rng(707)
    rim_blocks = [
        (-182, -40), (-184,  -6), (-180,  28), (-178,  68), (-176, 108), (-142,  48), (-138,  88), (-136, 134),
        (-96,   52), (-96,   92), (-94,  136), (-154, 152), (-118, 168),
        ( 182, -40), ( 184,  -6), ( 180,  28), ( 178,  68), ( 176, 108), ( 142,  48), ( 138,  88), ( 136, 134),
        (  96,  52), (  96,  92), (  94, 136), ( 154, 152), ( 118, 168),
    ]
    for bi, (bx, by) in enumerate(rim_blocks):
        cache.place(col, "mc3_lowrise_district_block_16m", (float(bx), float(by), 0.0),
                    rot_deg=(0, 0, float(rng.choice([0, 90, 180, 270]))),
                    scale=(float(rng.uniform(0.95, 1.4)), float(rng.uniform(0.95, 1.4)), float(rng.uniform(0.9, 2.2))),
                    biome=biome, variant=("warm_bronze", "default", "brutalist_slate")[bi % 3])

    # 5. 16 Radically Distinct Desert Canyon Megatowers framing the Central Chasm!
    canyon_towers = [
        # West Canyon Rim Skyline
        ("arcology_ziggurat",    -116.0,  96.0, 0.0, 304.0,   8.0, "warm_bronze",     1, "KharisWestArcology"),
        ("cantilever_corp",       -88.0,  42.0, 0.0, 212.0, 172.0, "default",         0, "KharisWestWing"),
        ("twin_blade_spire",     -156.0,  62.0, 0.0, 248.0,  14.0, "ivory_civic",     2, "KharisWestSpire"),
        ("biodome_civic",        -104.0, 156.0, 0.0, 206.0,   0.0, "glacier_teal",    3, "KharisWestOasisDome"),
        ("skyport_ops",          -158.0, 136.0, 0.0, 174.0, -10.0, "brutalist_slate", 1, "KharisWestOps"),
        ("atmo_monolith",        -204.0,  22.0, 0.0, 146.0,   0.0, "brutalist_slate", 0, "KharisWestAtmo"),
        ("stepped_terrace_slab", -186.0, 114.0, 0.0, 160.0,  12.0, "warm_bronze",     2, "KharisWestTerrace"),

        # East Canyon Rim Skyline (Asymmetric counterbalance!)
        ("twin_blade_spire",      106.0,  86.0, 0.0, 282.0, -10.0, "warm_bronze",     2, "KharisEastSpire"),
        ("arcology_ziggurat",     138.0, 158.0, 0.0, 294.0,  -6.0, "brutalist_slate", 0, "KharisEastArcology"),
        ("biodome_civic",          94.0,  34.0, 0.0, 188.0,   0.0, "ivory_civic",     1, "KharisEastOasisDome"),
        ("cantilever_corp",       156.0,  48.0, 0.0, 224.0,  -8.0, "obsidian_corp",   3, "KharisEastWing"),
        ("skyport_ops",           102.0, 148.0, 0.0, 176.0,  12.0, "warm_bronze",     0, "KharisEastOps"),
        ("stepped_terrace_slab",  184.0,  96.0, 0.0, 166.0, -14.0, "default",         1, "KharisEastTerrace"),
        ("atmo_monolith",         202.0,  26.0, 0.0, 142.0,  90.0, "brutalist_slate", 0, "KharisEastAtmo"),

        # Dramatic Canyon Floor Citadel rising straight out of the deep gorge at the back!
        ("arcology_ziggurat",       0.0, 198.0, -34.0, 326.0,  0.0, "warm_bronze",    1, "KharisCanyonCitadel"),
        ("twin_blade_spire",       48.0, 228.0, -24.0, 272.0,  0.0, "ivory_civic",    2, "KharisFarSpire"),
    ]
    heights: dict[str, float] = {}
    for arch, tx, ty, bz, th, yaw, var, b_idx, tag in canyon_towers:
        heights[tag] = build_megatower(cache, col, arch, tx, ty, bz, th, yaw_deg=yaw,
                                       biome=biome, variant=var, billboard_idx=b_idx, tag=tag)

    # Dramatic high-altitude skybridges anchored solidly between exact opposite-rim towers across the red-rock chasm!
    canyon_bridges = [
        ((-88.0,  42.0), ( 94.0,  34.0),  64.0),
        ((-116.0, 96.0), (106.0,  86.0), 108.0),
        ((-104.0, 156.0), (102.0, 148.0), 132.0),
    ]
    for (x0, y0), (x1, y1), sz in canyon_bridges:
        dist = math.hypot(x1 - x0, y1 - y0)
        yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
        cache.place(col, "mc3_skybridge_truss_24m", (0.5 * (x0 + x1), 0.5 * (y0 + y1), sz),
                    rot_deg=(0, 0, yaw), scale=((dist - 12.0) / 24.0, 1.15, 1.15), biome=biome)

    add_aerial_shuttle_trails(col, biome=biome)
    return {"scene": "kharis_canyon_metropolis", "towers": len(canyon_towers), "max_height_m": round(max(heights.values()), 1)}


# ---------------------------------------------------------------------------
# SCENE 3: ARDEN PORT MERIDIAN — Rain-Slicked Coastal Twilight Metropolis!
# (Strides directly out over dark reflective ocean water on 48m piers!)
# ---------------------------------------------------------------------------
def compose_arden_coastal_metropolis(
    scene: bpy.types.Scene,
    cache: Mc3ComponentCache,
) -> dict[str, Any]:
    """Composes Arden Port Meridian rising straight out of a dark reflective twilight harbor on 48m viaduct piers."""
    col = bpy.data.collections.new("ArdenCoastalMetropolis")
    scene.collection.children.link(col)
    biome = "arden"

    # 1. Wide Reflective Dark Coastal Ocean + Misty Basalt Headlands + Harbor Fog
    build_arden_coastal_ocean_and_headlands(col)
    add_drifting_mist_deck(col, z_height=-14.0, span_x=1350.0, span_y=700.0, center_y=280.0,
                           color=(0.24, 0.38, 0.54), alpha_max=0.26, name="ArdenHarborMist")

    # 2. Colossal Elevated Sea-Viaducts striding straight across the dark reflective harbor on 48m piers!
    build_mega_viaduct_line(cache, col, (-230.0, -108.0, 6.0), (230.0, -76.0, 6.0), biome=biome, pier_every=2)
    # Cross-harbor diagonal pier viaduct coming from the camera's left foreground into the sea-starport!
    build_mega_viaduct_line(cache, col, (-180.0, -210.0, 4.0), (-36.0, -82.0, 4.0), biome=biome, pier_every=2)

    # 3. Rain-Slicked Offshore Starport Sea-Apron Platform supported above the waves + 3 Cantilevered Sea-Docks!
    for ix, ax in enumerate((-64.0, -32.0, 0.0, 32.0, 64.0)):
        for iy, ay in enumerate((-48.0, -16.0)):
            cache.place(col, "mc3_starport_apron_32m", (ax, ay, -12.0), rot_deg=(0, 0, 90.0 * ((ix + iy) % 4)), biome=biome)
            # Supporting sea-piers underneath offshore apron
            if iy == 0 and ix % 2 == 0:
                cache.place(col, "mc3_mega_viaduct_pier_48m", (ax, ay, -14.0), rot_deg=(0, 0, 0.0), biome=biome)
    # 3 Cantilevered harbor docking piers jutting straight over the dark reflective ocean!
    for dx in (-64.0, 0.0, 64.0):
        cache.place(col, "mc3_cantilever_dock_arm_32m", (dx, -64.0, -12.0), rot_deg=(0, 0, 0.0), biome=biome)

    # Harbor Grand Central Transit Dome & Waterfront Cargo Hangars
    cache.place(col, "mc3_plaza_transit_dome_24m", (-16.0, 14.0, -12.0), rot_deg=(0, 0, 0.0),
                scale=(1.3, 1.3, 1.3), biome=biome, variant="obsidian_corp")
    for hx in (-104.0, 104.0):
        for hy in (-46.0, -18.0, 10.0):
            cache.place(col, "mc3_cargo_hangar_row_24m", (hx, hy, -12.0),
                        rot_deg=(0, 0, -90.0 if hx < 0 else 90.0), biome=biome, variant="obsidian_corp")

    # Parked sculpted Wyvern v4 starships on the wet rain-slicked sea-aprons!
    cache.place_wyvern_ship(col, (-32.0, -48.0, -11.87), yaw_deg=-25.0, scale=1.0, grounded=True, label="ArdenWyvern1")
    cache.place_wyvern_ship(col, ( 32.0, -16.0, -11.87), yaw_deg=155.0, scale=1.0, grounded=True, label="ArdenWyvern2")
    cache.place_wyvern_ship(col, (  0.0, -80.0, -11.86), yaw_deg=10.0, scale=1.0, grounded=True, label="ArdenWyvernDock")

    # 4. Waterfront Mid-Rise Harbor Blocks rising on pilings along the seawall
    rng = np.random.default_rng(909)
    harbor_blocks = [
        (-168, -22), (-142, -18), (-174,  14), (-144,  18), (-184,  54), (-150,  58), (-124,  48),
        (-74,   28), (  48,  26), (  78,  28),
        ( 142, -18), ( 168, -22), ( 144,  18), ( 174,  14), ( 124,  48), ( 150,  58), ( 184,  54),
        (-164, 106), (-128, 112), ( 128, 112), ( 164, 106),
    ]
    for bi, (bx, by) in enumerate(harbor_blocks):
        cache.place(col, "mc3_lowrise_district_block_16m", (float(bx), float(by), -12.0),
                    rot_deg=(0, 0, float(rng.choice([0, 90, 180, 270]))),
                    scale=(float(rng.uniform(0.95, 1.42)), float(rng.uniform(0.95, 1.42)), float(rng.uniform(1.0, 2.5))),
                    biome=biome, variant=("obsidian_corp", "brutalist_slate", "default")[bi % 3])

    # 5. 17 Cyber-Coastal Twilight Megatowers blazing with Holo-Billboards & Sky-Hangars reflecting in the ocean!
    coastal_towers = [
        ("cantilever_corp",       -28.0,  86.0, -12.0, 268.0,  -6.0, "obsidian_corp",   0, "ArdenHeroWing"),
        ("arcology_ziggurat",      38.0, 118.0, -12.0, 314.0,   4.0, "brutalist_slate", 1, "ArdenHeroArcology"),
        ("twin_blade_spire",      -86.0,  64.0, -12.0, 246.0,  10.0, "glacier_teal",    2, "ArdenWestSpire"),
        ("skyport_ops",            84.0,  62.0, -12.0, 194.0, -10.0, "obsidian_corp",   3, "ArdenEastOps"),
        ("biodome_civic",          16.0,  46.0, -12.0, 182.0,   0.0, "default",         0, "ArdenHarborDome"),
        ("cantilever_corp",       128.0, 102.0, -12.0, 234.0, 170.0, "warm_bronze",     1, "ArdenFarWingE"),
        ("twin_blade_spire",     -138.0, 114.0, -12.0, 252.0, -12.0, "obsidian_corp",   3, "ArdenFarSpireW"),
        ("stepped_terrace_slab",  -62.0,  18.0, -12.0, 146.0,   4.0, "brutalist_slate", 0, "ArdenWaterfrontW"),
        ("stepped_terrace_slab",  136.0,  42.0, -12.0, 152.0,  -8.0, "obsidian_corp",   2, "ArdenWaterfrontE"),
        ("atmo_monolith",        -188.0,  28.0, -12.0, 154.0,   0.0, "brutalist_slate", 0, "ArdenSeaScrubberW"),
        ("atmo_monolith",         188.0,  34.0, -12.0, 158.0,  90.0, "brutalist_slate", 0, "ArdenSeaScrubberE"),
        # Deep harbor skyline layer
        ("arcology_ziggurat",     -76.0, 178.0, -12.0, 288.0,   8.0, "obsidian_corp",   2, "ArdenBackArcW"),
        ("twin_blade_spire",       96.0, 184.0, -12.0, 274.0,  -8.0, "glacier_teal",    0, "ArdenBackSpireE"),
        ("biodome_civic",        -172.0, 154.0, -12.0, 196.0,   0.0, "default",         1, "ArdenBackDomeW"),
        ("cantilever_corp",         2.0, 192.0, -12.0, 256.0,   0.0, "obsidian_corp",   3, "ArdenBackWingC"),
        ("skyport_ops",           176.0, 152.0, -12.0, 184.0,  12.0, "brutalist_slate", 1, "ArdenBackOpsE"),
        ("atmo_monolith",        -128.0, -56.0, -24.0, 112.0,  45.0, "obsidian_corp",   0, "ArdenOffshorePylon"),
    ]
    heights: dict[str, float] = {}
    for arch, tx, ty, bz, th, yaw, var, b_idx, tag in coastal_towers:
        heights[tag] = build_megatower(cache, col, arch, tx, ty, bz, th, yaw_deg=yaw,
                                       biome=biome, variant=var, billboard_idx=b_idx, tag=tag)

    # High-altitude glowing skybridges linking the harbor towers
    for (x0, y0), (x1, y1), sz in (
        ((-28.0, 86.0), ( 38.0, 118.0), 112.0),
        ((-28.0, 86.0), (-86.0,  64.0),  84.0),
        (( 16.0, 46.0), ( 84.0,  62.0),  72.0),
        (( 38.0, 118.0), (128.0, 102.0), 128.0),
    ):
        dist = math.hypot(x1 - x0, y1 - y0)
        yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
        cache.place(col, "mc3_skybridge_truss_24m", (0.5 * (x0 + x1), 0.5 * (y0 + y1), sz),
                    rot_deg=(0, 0, yaw), scale=(max(0.85, (dist - 16.0) / 24.0), 1.0, 1.0), biome=biome)

    add_aerial_shuttle_trails(col, biome=biome)
    return {"scene": "arden_coastal_metropolis", "towers": len(coastal_towers), "max_height_m": round(max(heights.values()), 1)}
