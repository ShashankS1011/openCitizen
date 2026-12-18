"""Multi-Biome Modular Military & Fortified Outpost Composer (`military_bunker`).

Composes 3 radically distinct planetary fortified outposts from the EXACT SAME 30 high-poly
Nanite-tier components (`military_components.py`) on SpaceGame's universal `4.0 m x 3.6 m` grid
using Blender mesh instancing + object-level biome PBR overrides:

  1. `bastion7_vesper` — Bastion 7 — Vesper Arctic Firebase (Arctic Snow, Wealth 0.55)
     Complete 2-level connected navigable fortified complex:
       Hardened Sci-Fi Landing Pad (`PAD 01`, ZERO 'H') + Blast Deflectors + Fuel/Ammo Depot
       -> Fortified HESCO Perimeter + Tank Traps + 8m Armored Checkpoint Gate
       -> Open Double-Leaf Blast Airlock Portal (`mil_bunker_blast_portal_4m`)
       -> Armored Entry Vestibule -> Open Interior Bulkhead Door
       -> Grand 12m x 8m Tactical Command & Operations Center
          (glowing 3D Holo-Table, dual 4-screen Comms Console Banks, triage station, firing slits)
       -> Open East Bulkhead Door -> Lower Armory & Barracks Wing (pulse rifles, double bunks)
       -> Armored Interior Stairwell Shaft (`mil_int_stair_shaft_4m`) climbing 3.6m to Storey 1
       -> Elevated 2nd-Floor Armory & Slit Pillbox Watchtower
          (weapon racks, open stairwell guardrails, wide concrete firing embrasures overlooking
           the snow-swept firebase, plus cantilevered 360-deg Watchtower Cupola!)
     Crowned with twin AA autocannon turrets, 13m phased-array radar tower, orbital drop-pods,
     sandbag arcs, perimeter sensor pylons, and tripod searchlights!

  2. `redline_kharis` — Outpost Redline — Kharis Desert Forward Base (Arid Dust/Sand, Wealth 0.40)
  3. `citadel_cinder` — Citadel Ash — Cinder Volcanic Garrison (Volcanic Soot/Ash, Wealth 0.35)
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

from loc_kit import military_components as mc  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import GRID_H, GRID_M  # noqa: E402


# ---------------------------------------------------------------------------
# Component Mesh Cache (Builds each of the 30 high-poly meshes ONCE!)
# ---------------------------------------------------------------------------
class MilComponentCache:
    """Builds and caches all 30 Tier-1 military meshes for fast zero-duplication instancing."""

    def __init__(self, base_biome: str = "vesper"):
        self.base_biome = base_biome
        self.meshes: dict[str, bpy.types.Mesh] = {}
        self.tris: dict[str, int] = {}
        self.meta: dict[str, dict[str, Any]] = {}

    def get_mesh(self, name: str) -> bpy.types.Mesh:
        mesh = self.meshes.get(name)
        if mesh is not None:
            return mesh
        obj, col_obj, meta = mc.build_component(name, biome=self.base_biome)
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
        for slot in mc.MIL_SLOTS:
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
        interior: bool | None = None,
        label: str | None = None,
    ) -> bpy.types.Object:
        mesh = self.get_mesh(comp_name)
        obj_name = label or f"{biome}_{comp_name}"
        obj = bpy.data.objects.new(obj_name, mesh)
        obj.location = Vector(loc)
        obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
        obj.scale = Vector(scale)
        collection.objects.link(obj)

        use_int = mc.MIL_COMPONENTS[comp_name]["interior"] if interior is None else interior
        for idx, slot_obj in enumerate(obj.material_slots):
            base_mat = mesh.materials[idx] if idx < len(mesh.materials) else None
            if base_mat is None:
                continue
            sem = self._semantic_slot(base_mat.name)
            if sem is None:
                continue
            target_mat = mc.get_mil_material(sem, biome=biome, interior=use_int)
            slot_obj.link = "OBJECT"
            slot_obj.material = target_mat
        return obj


# ---------------------------------------------------------------------------
# Sculpted Planetary Battlefield Terrain & Ridge Backdrop
# ---------------------------------------------------------------------------
def build_outpost_terrain(
    collection: bpy.types.Collection,
    biome: str = "vesper",
) -> list[bpy.types.Object]:
    """Creates sculpted planetary battlefield terrain + dramatic mountain ridge behind the bunker.

    Strictly keeps terrain cleanly at Z <= -0.10 across the entire fortified compound & bunker
    interiors (`X in [-22, +22], Y in [-26, +10.5]`) so zero terrain polygon ever pokes through
    walkable floors, pads, or bunker interiors, while wrapping seamlessly around all -4.0m burial skirts!
    """
    objs: list[bpy.types.Object] = []
    if biome == "vesper":
        ground_mat = pbr.get_layered_material(
            "MIL_terrain_vesper", "cliff_rock",
            tint=(0.22, 0.28, 0.36), climate="arctic", climate_amount=0.58,
            wealth=0.55, wear=0.45, uv_scale=0.16, triplanar=True,
            rough_bias=0.10, bump_strength=1.35,
        )
    elif biome == "kharis":
        ground_mat = pbr.get_layered_material(
            "MIL_terrain_kharis", "red_cliff_rock",
            tint=(0.74, 0.44, 0.24), climate="arid", climate_amount=0.42,
            wealth=0.35, wear=0.60, uv_scale=0.16, triplanar=True,
            rough_bias=0.14, bump_strength=1.35,
        )
    else:
        ground_mat = pbr.get_layered_material(
            "MIL_terrain_cinder", "cliff_rock",
            tint=(0.18, 0.17, 0.19), climate="volcanic", climate_amount=0.82,
            wealth=0.30, wear=0.72, uv_scale=0.18, triplanar=True,
            rough_bias=0.14, bump_strength=1.35,
        )

    bm = bmesh.new()
    nx, ny = 84, 72
    xs = np.linspace(-95.0, 95.0, nx + 1)
    ys = np.linspace(-82.0, 72.0, ny + 1)
    pts = []
    for ix in range(nx + 1):
        for iy in range(ny + 1):
            pts.append((float(xs[ix]), float(ys[iy]), 0.0))
    pts_arr = np.array(pts, dtype=np.float64)
    seed_b = 503 if biome == "vesper" else (607 if biome == "kharis" else 709)
    n_macro = mc.eval_fbm_3d(pts_arr, seed=seed_b, scale=0.042, octaves=3)
    n_detail = mc.eval_fbm_3d(pts_arr + 21.7, seed=seed_b + 13, scale=0.14, octaves=2)

    verts = [[None] * (ny + 1) for _ in range(nx + 1)]
    idx = 0
    for ix in range(nx + 1):
        for iy in range(ny + 1):
            x, y = float(xs[ix]), float(ys[iy])
            # Smooth flattened apron mask covering the outpost compound, pad, gate & bunker interior!
            # Compound safe box: X in [-20, +22], Y in [-25, +10.2]
            dx_pad = max(0.0, abs(x - 1.0) - 21.0)
            dy_south = max(0.0, -25.5 - y)
            dy_north = max(0.0, y - 10.6)
            dist_out = math.hypot(dx_pad, max(dy_south, dy_north))
            flat_blend = min(1.0, dist_out / 9.5)
            flat_blend = flat_blend * flat_blend * (3.0 - 2.0 * flat_blend)

            # Dramatic mountain ridge rising behind the north bunker wall (Y > 14.5) leaving sky above peaks!
            ridge_h = 0.0
            if y > 14.0:
                ry = (y - 14.0)
                ridge_h = (ry ** 1.12) * (0.40 if biome == "vesper" else 0.36)
                ridge_h = min(ridge_h, 16.5)
                # Craggy alpine peak modulation along X
                ridge_h *= (0.72 + 0.52 * math.sin(x * 0.075 + 0.7) ** 2 + 0.34 * float(n_macro[idx]))

            # Flanking ridges & gentle foreground dunes/snowdrifts
            flank_h = 0.0
            if abs(x) > 25.0:
                flank_h = ((abs(x) - 25.0) ** 1.12) * 0.24 * (0.65 + 0.55 * max(0.0, (y + 30.0) / 70.0))

            # Slight foreground slope downward south of the starport pad so the firebase commands high ground!
            fg_drop = -min(4.8, max(0.0, (-27.0 - y) * 0.14))

            undulation = (float(n_macro[idx]) * 2.2 + float(n_detail[idx]) * 0.55) * flat_blend
            # Base compound ground sits cleanly at Z = -0.10 (slightly below pad & floor slabs at Z = 0.0)
            z = -0.10 + (ridge_h + flank_h + fg_drop + undulation) * flat_blend

            # Strictly clamp inside interior bunker footprint so ZERO terrain touches floor slabs!
            if -17.5 <= x <= 17.5 and -25.0 <= y <= 10.6:
                z = min(z, -0.09)

            verts[ix][iy] = bm.verts.new(Vector((x, y, z)))
            idx += 1

    for ix in range(nx):
        for iy in range(ny):
            bm.faces.new([verts[ix][iy], verts[ix + 1][iy], verts[ix + 1][iy + 1], verts[ix][iy + 1]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"Terrain_{biome}")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(ground_mat)
    mesh.shade_smooth()
    obj = bpy.data.objects.new(f"Terrain_{biome}", mesh)
    collection.objects.link(obj)
    objs.append(obj)

    # On Cinder volcanic garrison, add glowing distant lava fissure veins in foreground trench!
    if biome == "cinder":
        lava_mat = pbr.get_emissive_material("MIL_cinder_lava_fissure", (1.0, 0.28, 0.03), strength=14.0)
        lbm = bmesh.new()
        for lx, ly, lrot, llen in ((-22.0, -34.0, 0.35, 24.0), (+18.0, -36.0, -0.28, 22.0), (-34.0, -14.0, 0.85, 18.0)):
            m = Matrix.Translation(Vector((lx, ly, -1.85))) @ Euler((0, 0, lrot), "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((llen, 1.4, 0.2, 1.0))
            bmesh.ops.create_cube(lbm, size=1.0, matrix=m)
        lmesh = bpy.data.meshes.new("CinderLavaVeins")
        lbm.to_mesh(lmesh)
        lbm.free()
        lmesh.materials.append(lava_mat)
        lobj = bpy.data.objects.new("CinderLavaVeins", lmesh)
        collection.objects.link(lobj)
        objs.append(lobj)

    return objs


# ---------------------------------------------------------------------------
# Outpost 1: Bastion 7 — Vesper Arctic Firebase (Hero 2-Level Navigable Complex)
# ---------------------------------------------------------------------------
def _compose_bastion7_vesper(
    col: bpy.types.Collection,
    cache: MilComponentCache,
    biome: str = "vesper",
) -> list[dict[str, Any]]:
    placed: list[dict[str, Any]] = []

    def P(comp: str, loc, rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), interior: bool | None = None, tag: str = "") -> None:
        cache.place(col, comp, loc, rot_deg=rot, scale=scale, biome=biome, interior=interior, label=tag or None)
        placed.append({"component": comp, "loc": list(loc), "rot_deg": list(rot), "tris": cache.tris[comp]})

    # =========================================================================
    # A. MAIN 2-LEVEL NAVIGABLE FORTIFIED BUNKER COMPLEX (4.0m x 3.6m Grid!)
    # =========================================================================
    # --- STOREY 0 (Z = 0.0) ---
    # 1. Entry Airlock Vestibule: Cell (0, 0) -> center (0, 0, 0)
    P("mil_int_floor_armored_4m", (0.0, 0.0, 0.0), interior=True)
    P("mil_int_ribbed_ceiling_4m", (0.0, 0.0, 0.0), interior=True)
    P("mil_bunker_blast_portal_4m", (0.0, -2.0, 0.0), (0, 0, 0), interior=False, tag="EntryBlastPortal")
    P("mil_bunker_wall_sloped_4m", (-2.0, 0.0, 0.0), (0, 0, -90), interior=False)
    P("mil_bunker_wall_sloped_4m", (+2.0, 0.0, 0.0), (0, 0, +90), interior=False)
    P("mil_int_bulkhead_door_4m", (0.0, +2.0, 0.0), (0, 0, 0), interior=True, tag="VestibuleToOpsDoor")
    # Exterior flanking corner bastions locking entry vestibule corners!
    P("mil_bunker_corner_bastion_4m", (-2.35, -2.35, 0.0), (0, 0, 0), interior=False)
    P("mil_bunker_corner_bastion_4m", (+2.35, -2.35, 0.0), (0, 0, 90), interior=False)

    # 2. Grand Tactical Command & Operations Center: 3x2 cells -> X in {-4, 0, +4}, Y in {+4, +8} (12m x 8m!)
    for cx in (-4.0, 0.0, +4.0):
        for cy in (4.0, 8.0):
            P("mil_int_floor_armored_4m", (cx, cy, 0.0), interior=True)
            P("mil_int_ribbed_ceiling_4m", (cx, cy, 0.0), interior=True)
            P("mil_foundation_revetment_4m", (cx, cy, -0.36), (0, 0, 0), interior=False)

    # South exterior walls of Ops Center (Y = +2.0): Pillbox firing embrasures flanking the entry airlock!
    P("mil_bunker_embrasure_4m", (-4.0, +2.0, 0.0), (0, 0, 0), interior=False, tag="OpsSouthEmbrasureW")
    P("mil_bunker_embrasure_4m", (+4.0, +2.0, 0.0), (0, 0, 0), interior=False, tag="OpsSouthEmbrasureE")
    # West exterior walls of Ops Center (X = -6.0)
    P("mil_bunker_wall_sloped_4m", (-6.0, 4.0, 0.0), (0, 0, -90), interior=False)
    P("mil_bunker_wall_sloped_4m", (-6.0, 8.0, 0.0), (0, 0, -90), interior=False)
    # North back walls of Ops Center (Y = +10.0) backed into the snowy mountain ridge
    for cx in (-4.0, 0.0, +4.0):
        P("mil_bunker_wall_sloped_4m", (cx, 10.0, 0.0), (0, 0, 180), interior=False)
        P("mil_int_corridor_wall_4m", (cx, 9.76, 0.0), (0, 0, 0), interior=True)
    # East partition wall (X = +6.0): Open Bulkhead Door at Y = 4.0 into East Wing, solid bulkhead at Y = 8.0!
    P("mil_int_bulkhead_door_4m", (+6.0, 4.0, 0.0), (0, 0, 90), interior=True, tag="OpsToEastWingDoor")
    P("mil_int_corridor_wall_4m", (+6.0, 8.0, 0.0), (0, 0, 90), interior=True)
    # Corner bastions on Ops Center outer corners!
    P("mil_bunker_corner_bastion_4m", (-6.35, +1.85, 0.0), (0, 0, 0), interior=False)
    P("mil_bunker_corner_bastion_4m", (-6.35, 10.35, 0.0), (0, 0, 270), interior=False)

    # Tactical Ops Center Hero Interior Furnishings!
    P("mil_int_tactical_holo_table", (0.0, 5.85, 0.0), (0, 0, 0), interior=True, tag="HeroHoloTable")
    P("mil_int_comms_console_bank", (-2.15, 8.85, 0.0), (0, 0, 0), interior=True, tag="CommsBankWest")
    P("mil_int_comms_console_bank", (+2.15, 8.85, 0.0), (0, 0, 0), interior=True, tag="CommsBankEast")
    P("mil_int_armory_rack_4m", (-5.28, 5.60, 0.0), (0, 0, +90), interior=True, tag="OpsSideArmory")
    P("mil_medical_triage_cot", (-4.45, 8.35, 0.0), (0, 0, 180), interior=True, tag="OpsMedStation")
    P("mil_comms_field_crate_stack", (+4.45, 8.15, 0.0), (0, 0, -25), interior=True)

    # 3. East Wing — Lower Armory, Barracks & Armored Stairwell Shaft: X in {+8, +12}, Y in {+4, +8}
    # Floor & foundation slabs for East Wing
    for cx in (8.0, 12.0):
        for cy in (4.0, 8.0):
            P("mil_foundation_revetment_4m", (cx, cy, -0.36), (0, 0, 0), interior=False)
            if not (cx == 8.0 and cy == 8.0):
                P("mil_int_floor_armored_4m", (cx, cy, 0.0), interior=True)
                P("mil_int_ribbed_ceiling_4m", (cx, cy, 0.0), interior=True)

    # ARMORED STAIRWELL SHAFT at Cell (2, 2) -> (8.0, 8.0, 0.0), rotated +90 deg so it climbs WEST (-X)
    # from bottom entry at X = +10.0, Z = 0.0 UP to top arrival landing at X = +6.0, Z = 3.60!
    P("mil_int_stair_shaft_4m", (8.0, 8.0, 0.0), (0, 0, +90.0), interior=True, tag="ArmoredStairShaft")
    # South, East & North exterior bunker walls enclosing East Wing (Storey 0)
    P("mil_bunker_embrasure_4m", (8.0, 2.0, 0.0), (0, 0, 0), interior=False)
    P("mil_bunker_wall_sloped_4m", (12.0, 2.0, 0.0), (0, 0, 0), interior=False)
    P("mil_bunker_wall_sloped_4m", (14.0, 4.0, 0.0), (0, 0, +90), interior=False)
    P("mil_bunker_wall_sloped_4m", (14.0, 8.0, 0.0), (0, 0, +90), interior=False)
    P("mil_bunker_wall_sloped_4m", (8.0, 10.0, 0.0), (0, 0, 180), interior=False)
    P("mil_bunker_wall_sloped_4m", (12.0, 10.0, 0.0), (0, 0, 180), interior=False)
    P("mil_bunker_corner_bastion_4m", (14.35, 1.85, 0.0), (0, 0, 90), interior=False)
    P("mil_bunker_corner_bastion_4m", (14.35, 10.35, 0.0), (0, 0, 180), interior=False)

    # Lower Armory & Barracks interior props (Storey 0 East Wing)
    P("mil_int_armory_rack_4m", (8.0, 2.65, 0.0), (0, 0, 180), interior=True)
    P("mil_int_barracks_bunk_4m", (12.0, 2.95, 0.0), (0, 0, 180), interior=True)
    P("mil_int_barracks_bunk_4m", (13.10, 6.20, 0.0), (0, 0, -90), interior=True)

    # --- STOREY 1 (Z = 3.60m): ELEVATED ARMORY, PILLBOX WATCHTOWER & ROOF AA DECKS ---
    Z1 = GRID_H
    # 1. Elevated 2nd-Floor Armory & Pillbox Watchtower Overlook: X in {0, +4}, Y in {+4, +8} (8m x 8m!)
    # Directly connected at (X = +6.0, Y = +8.0, Z = 3.60) to the top of the Armored Stairwell Shaft!
    for cx in (0.0, +4.0):
        for cy in (4.0, 8.0):
            P("mil_int_floor_armored_4m", (cx, cy, Z1), interior=True)
            P("mil_int_ribbed_ceiling_4m", (cx, cy, Z1), interior=True)
            P("mil_bunker_roof_armored_4m", (cx, cy, Z1 * 2.0), interior=False)

    # Stairwell upper enclosure over Cell (2, 2) -> (8.0, 8.0, Z1) so stair top is 100% weather-sealed!
    # Use flush-base walls (`mil_int_corridor_wall_4m` / `mil_bunker_embrasure_4m`) on Storey 1 over
    # open Storey 0 rooms/doors so zero -4.0m burial skirt ever drops into the lower floor!
    P("mil_int_ribbed_ceiling_4m", (8.0, 8.0, Z1), interior=True)
    P("mil_bunker_roof_armored_4m", (8.0, 8.0, Z1 * 2.0), interior=False)
    P("mil_bunker_wall_sloped_4m", (8.0, 10.0, Z1), (0, 0, 180), interior=False)
    P("mil_int_corridor_wall_4m", (10.0, 8.0, Z1), (0, 0, +90), interior=False)
    P("mil_int_corridor_wall_4m", (8.0, 6.0, Z1), (0, 0, 0), interior=False)

    # Elevated Watchtower Pillbox perimeter walls (Z = 3.60..7.20):
    # South facade overlooking the entire snowy Arctic Firebase:
    #   - X = 0.0, Y = +2.0 -> Open interior bulkhead doorway straight into the Cantilevered 360-deg Watchtower Cupola!
    #   - X = +4.0, Y = +2.0 -> Hero Reinforced Slit Pillbox Firing Embrasure looking straight out over the base!
    P("mil_int_bulkhead_door_4m", (0.0, 2.0, Z1), (0, 0, 0), interior=True, tag="UpperWatchtowerDoor")
    P("mil_bunker_embrasure_4m", (+4.0, 2.0, Z1), (0, 0, 0), interior=False, tag="UpperPillboxEmbrasure")
    # East wall at (X = +6.0, Y = +4.0) backs the illuminated Upper Armory Rack (flush base above OpsToEastWingDoor!)
    P("mil_int_corridor_wall_4m", (+6.0, 4.0, Z1), (0, 0, +90), interior=False)
    # West wall (X = -2.0): flush-base pillbox embrasure & armored bulkhead above Ops Center!
    P("mil_bunker_embrasure_4m", (-2.0, 4.0, Z1), (0, 0, -90), interior=False)
    P("mil_int_corridor_wall_4m", (-2.0, 8.0, Z1), (0, 0, -90), interior=False)
    # North exterior back wall (Y = +10.0 — sits directly atop Storey 0 back wall!)
    P("mil_bunker_wall_sloped_4m", (0.0, 10.0, Z1), (0, 0, 180), interior=False)
    P("mil_bunker_wall_sloped_4m", (+4.0, 10.0, Z1), (0, 0, 180), interior=False)
    # CANTILEVERED 360-DEG ARMORED WATCHTOWER CUPOLA perched directly above Entry Vestibule (0, 0, 3.60)!
    P("mil_watchtower_head_4m", (0.0, 0.0, Z1), (0, 0, 0), interior=False, tag="HeroWatchtowerCupola")

    # Upper Armory & Pillbox Overlook Hero Interior Props (Render 5 showcase!):
    P("mil_int_armory_rack_4m", (+5.30, 4.20, Z1), (0, 0, -90), interior=True, tag="UpperArmoryRack1")
    P("mil_int_armory_rack_4m", (+2.60, 9.28, Z1), (0, 0, 0), interior=True, tag="UpperArmoryRack2")
    P("mil_int_comms_console_bank", (-0.50, 9.10, Z1), (0, 0, 0), interior=True)
    P("mil_comms_field_crate_stack", (-0.95, 7.15, Z1), (0, 0, 28), interior=True)

    # Armored Roof Slabs over West & East lower wings (Z = 3.60) carrying TWIN AA AUTOCANNON TURRETS!
    for rx, ry in ((-4.0, 4.0), (-4.0, 8.0), (8.0, 4.0), (12.0, 4.0), (12.0, 8.0)):
        P("mil_bunker_roof_armored_4m", (rx, ry, Z1), interior=False)
    P("mil_aa_turret_emplacement", (-4.0, 5.2, Z1 + 0.55), (0, 0, -24.0), interior=False, tag="AATurretWest")
    P("mil_aa_turret_emplacement", (11.6, 4.4, Z1 + 0.55), (0, 0, +18.0), interior=False, tag="AATurretEast")

    # =========================================================================
    # B. RADAR TOWER, HARDENED SCI-FI STARPORT PAD (`PAD 01`) & PERIMETER
    # =========================================================================
    # 13m Phased-Array Radar Tower anchored on reinforced NW ridge pedestal!
    P("mil_foundation_revetment_4m", (-10.8, 7.6, 0.0), (0, 0, 0), interior=False)
    P("mil_radar_array_tower", (-10.8, 7.6, 0.0), (0, 0, -22.0), interior=False, tag="MainRadarTower")

    # Hardened 12m Military Sci-Fi Starport Landing Pad (`PAD 01` — ZERO helicopter 'H'!)
    P("mil_starport_pad_12m", (-11.0, -17.5, 0.0), (0, 0, 0), interior=False, tag="MilitaryPad01")
    # Armored Thruster Blast Deflectors shielding the bunker & perimeter from ship exhaust!
    P("mil_pad_blast_deflector_4m", (-13.0, -10.4, 0.0), (0, 0, 0), interior=False)
    P("mil_pad_blast_deflector_4m", (-9.0, -10.4, 0.0), (0, 0, 0), interior=False)
    P("mil_pad_blast_deflector_4m", (-18.2, -15.5, 0.0), (0, 0, -90), interior=False)
    P("mil_pad_blast_deflector_4m", (-18.2, -19.5, 0.0), (0, 0, -90), interior=False)
    # Armored Fuel & Ordnance Depot Skid + Field Comms Crates beside pad apron
    P("mil_fuel_ammo_depot_skid", (-15.2, -4.5, 0.0), (0, 0, 12.0), interior=False)
    P("mil_comms_field_crate_stack", (-6.2, -6.2, 0.0), (0, 0, -32.0), interior=False)

    # Fortified Perimeter Defense Line: 8m Armored Checkpoint Gate + HESCO Trench Walls w/ Razor Wire!
    P("mil_trench_gate_check_8m", (0.0, -10.0, 0.0), (0, 0, 0), interior=False, tag="MainCheckpointGate")
    # East perimeter HESCO line
    for hx in (6.0, 10.0, 14.0, 18.0):
        P("mil_trench_wall_hesco_4m", (hx, -10.0, 0.0), (0, 0, 0), interior=False)
    # East flank HESCO wrap
    for hy in (-6.5, -2.5, +1.5):
        P("mil_trench_wall_hesco_4m", (19.6, hy, 0.0), (0, 0, +90), interior=False)
    # West flank HESCO line linking checkpoint to pad blast baffles
    P("mil_trench_wall_hesco_4m", (-5.8, -10.0, 0.0), (0, 0, 0), interior=False)
    for hy in (-6.5, -2.5, +1.5):
        P("mil_trench_wall_hesco_4m", (-18.2, hy, 0.0), (0, 0, -90), interior=False)

    # Orbital-Dropped Armored Prefab Tactical Barracks Pods in Fortified Courtyard!
    P("mil_drop_pod_barracks_4m", (12.6, -4.4, 0.0), (0, 0, -14.0), interior=False)
    P("mil_drop_pod_barracks_4m", (-11.2, -1.8, 0.0), (0, 0, +18.0), interior=False)

    # Battlefield Storytelling Clutter: Sandbag Barricades, Czech-Hedgehog Tank Traps, Spotlights & Pylons!
    P("mil_sandbag_barricade", (-4.8, -13.2, 0.0), (0, 0, 14.0), interior=False)
    P("mil_sandbag_barricade", (+5.2, -13.0, 0.0), (0, 0, -16.0), interior=False)
    P("mil_sandbag_barricade", (+6.4, -3.6, 0.0), (0, 0, -8.0), interior=False)
    for tx, ty, tyaw in (
        (+4.4, -17.2, 18.0), (+8.2, -16.5, -35.0), (+12.4, -17.8, 42.0),
        (+15.8, -14.8, -12.0), (-2.2, -19.2, 25.0), (-18.8, -12.6, -40.0),
    ):
        P("mil_tank_trap_hedgehog", (tx, ty, 0.0), (0, 0, tyaw), interior=False)

    # Armored Perimeter Searchlight Tripod Towers & Automated Sensor Pylons!
    P("mil_spotlight_tripod_tower", (-4.2, -4.6, 0.0), (0, 0, -25.0), interior=False)
    P("mil_spotlight_tripod_tower", (+4.8, -5.2, 0.0), (0, 0, +28.0), interior=False)
    P("mil_spotlight_tripod_tower", (-4.2, -17.5, 0.0), (0, 0, -52.0), interior=False)
    P("mil_spotlight_tripod_tower", (+14.8, -8.4, 0.0), (0, 0, +18.0), interior=False)
    for sx, sy, syaw in (
        (-3.6, -12.2, 10.0), (+3.8, -12.2, -10.0), (-16.8, -23.4, 42.0),
        (-5.2, -23.4, -35.0), (+18.6, -12.4, -28.0),
    ):
        P("mil_perimeter_sensor_pylon", (sx, sy, 0.0), (0, 0, syaw), interior=False)

    return placed


# ---------------------------------------------------------------------------
# Outpost 2 & 3: Kharis Desert Forward Base & Cinder Volcanic Garrison
# ---------------------------------------------------------------------------
def _compose_forward_outpost_variant(
    col: bpy.types.Collection,
    cache: MilComponentCache,
    biome: str,
) -> list[dict[str, Any]]:
    """Composes distinct architectural layouts for Outpost Redline (Kharis) & Citadel Ash (Cinder)
    from the EXACT SAME 30 high-poly military components!"""
    placed: list[dict[str, Any]] = []

    def P(comp: str, loc, rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), interior: bool | None = None) -> None:
        cache.place(col, comp, loc, rot_deg=rot, scale=scale, biome=biome, interior=interior)
        placed.append({"component": comp, "loc": list(loc), "rot_deg": list(rot), "tris": cache.tris[comp]})

    Z1 = GRID_H
    is_kharis = (biome == "kharis")

    if is_kharis:
        # OUTPOST REDLINE (Kharis Desert Forward Base):
        # Wide sprawling forward desert fort w/ central armored bastion, eastern pad, sandbag redoubts & radar!
        for cx in (-4.0, 0.0, +4.0):
            for cy in (2.0, 6.0):
                P("mil_foundation_revetment_4m", (cx, cy, -0.36))
                P("mil_int_floor_armored_4m", (cx, cy, 0.0), interior=True)
                P("mil_bunker_roof_armored_4m", (cx, cy, Z1))
        P("mil_bunker_blast_portal_4m", (0.0, 0.0, 0.0))
        P("mil_bunker_embrasure_4m", (-4.0, 0.0, 0.0))
        P("mil_bunker_embrasure_4m", (+4.0, 0.0, 0.0))
        P("mil_bunker_wall_sloped_4m", (-6.0, 2.0, 0.0), (0, 0, -90))
        P("mil_bunker_wall_sloped_4m", (-6.0, 6.0, 0.0), (0, 0, -90))
        P("mil_bunker_wall_sloped_4m", (+6.0, 2.0, 0.0), (0, 0, +90))
        P("mil_bunker_wall_sloped_4m", (+6.0, 6.0, 0.0), (0, 0, +90))
        P("mil_bunker_wall_sloped_4m", (-4.0, 8.0, 0.0), (0, 0, 180))
        P("mil_bunker_wall_sloped_4m", (0.0, 8.0, 0.0), (0, 0, 180))
        P("mil_bunker_wall_sloped_4m", (+4.0, 8.0, 0.0), (0, 0, 180))
        P("mil_bunker_corner_bastion_4m", (-6.35, -0.25, 0.0))
        P("mil_bunker_corner_bastion_4m", (+6.35, -0.25, 0.0), (0, 0, 90))
        # Upper central watchtower & twin AA turrets flanking roof!
        P("mil_watchtower_head_4m", (0.0, 2.0, Z1))
        P("mil_aa_turret_emplacement", (-4.2, 3.8, Z1 + 0.55), (0, 0, -32.0))
        P("mil_aa_turret_emplacement", (+4.2, 3.8, Z1 + 0.55), (0, 0, +24.0))
        P("mil_radar_array_tower", (+10.5, 5.2, 0.0), (0, 0, +18.0))
        # Hardened Desert Starport Pad on East apron + blast deflectors + fuel depot
        P("mil_starport_pad_12m", (+10.5, -14.5, 0.0))
        P("mil_pad_blast_deflector_4m", (+8.5, -7.2, 0.0))
        P("mil_pad_blast_deflector_4m", (+12.5, -7.2, 0.0))
        P("mil_fuel_ammo_depot_skid", (+13.8, -1.8, 0.0), (0, 0, -18.0))
        # Checkpoint Gate & extensive HESCO + sandbag desert defense perimeter!
        P("mil_trench_gate_check_8m", (-2.0, -9.5, 0.0))
        for hx in (-14.0, -10.0, -7.8):
            P("mil_trench_wall_hesco_4m", (hx, -9.5, 0.0))
        P("mil_trench_wall_hesco_4m", (+3.8, -9.5, 0.0))
        P("mil_drop_pod_barracks_4m", (-11.2, -2.5, 0.0), (0, 0, 22.0))
        P("mil_drop_pod_barracks_4m", (-11.8, +3.6, 0.0), (0, 0, -14.0))
        for bx, by, byaw in ((-6.8, -12.6, 18.0), (+2.2, -12.8, -18.0), (-11.5, -13.2, 24.0)):
            P("mil_sandbag_barricade", (bx, by, 0.0), (0, 0, byaw))
        for tx, ty, tyaw in ((-8.2, -16.8, 12.0), (-3.5, -17.5, -28.0), (+1.4, -16.6, 36.0), (-13.5, -16.2, -18.0)):
            P("mil_tank_trap_hedgehog", (tx, ty, 0.0), (0, 0, tyaw))
        P("mil_comms_field_crate_stack", (+3.6, -4.2, 0.0), (0, 0, 28.0))
        P("mil_spotlight_tripod_tower", (-6.2, -4.6, 0.0), (0, 0, -20.0))
        P("mil_spotlight_tripod_tower", (+4.8, -11.8, 0.0), (0, 0, +35.0))
        P("mil_perimeter_sensor_pylon", (-5.8, -12.0, 0.0))
        P("mil_perimeter_sensor_pylon", (+1.8, -12.0, 0.0))
    else:
        # CITADEL ASH (Cinder Volcanic Garrison):
        # Towering 2-storey stepped brutalist obsidian citadel bunker + elevated radar & fiery spotlights!
        for cx in (-4.0, 0.0, +4.0, +8.0):
            for cy in (2.0, 6.0):
                P("mil_foundation_revetment_4m", (cx, cy, -0.36))
                P("mil_int_floor_armored_4m", (cx, cy, 0.0), interior=True)
                P("mil_bunker_roof_armored_4m", (cx, cy, Z1))
        P("mil_bunker_blast_portal_4m", (0.0, 0.0, 0.0))
        P("mil_bunker_embrasure_4m", (-4.0, 0.0, 0.0))
        P("mil_bunker_embrasure_4m", (+4.0, 0.0, 0.0))
        P("mil_bunker_wall_sloped_4m", (+8.0, 0.0, 0.0))
        P("mil_bunker_wall_sloped_4m", (-6.0, 2.0, 0.0), (0, 0, -90))
        P("mil_bunker_wall_sloped_4m", (-6.0, 6.0, 0.0), (0, 0, -90))
        P("mil_bunker_wall_sloped_4m", (+10.0, 2.0, 0.0), (0, 0, +90))
        P("mil_bunker_wall_sloped_4m", (+10.0, 6.0, 0.0), (0, 0, +90))
        for cx in (-4.0, 0.0, +4.0, +8.0):
            P("mil_bunker_wall_sloped_4m", (cx, 8.0, 0.0), (0, 0, 180))
        P("mil_bunker_corner_bastion_4m", (-6.35, -0.25, 0.0))
        P("mil_bunker_corner_bastion_4m", (+10.35, -0.25, 0.0), (0, 0, 90))
        # Imposing 2nd-storey volcanic command citadel block + watchtower cupola + twin AA turrets!
        for cx in (0.0, +4.0):
            P("mil_bunker_embrasure_4m", (cx, 2.0, Z1))
            P("mil_bunker_wall_sloped_4m", (cx, 6.0, Z1), (0, 0, 180))
            P("mil_bunker_roof_armored_4m", (cx, 4.0, Z1 * 2.0))
        P("mil_int_corridor_wall_4m", (-2.0, 4.0, Z1), (0, 0, -90))
        P("mil_int_corridor_wall_4m", (+6.0, 4.0, Z1), (0, 0, +90))
        P("mil_watchtower_head_4m", (0.0, 0.0, Z1))
        P("mil_aa_turret_emplacement", (-4.2, 4.0, Z1 + 0.55), (0, 0, -20.0))
        P("mil_aa_turret_emplacement", (+8.0, 4.0, Z1 + 0.55), (0, 0, +25.0))
        P("mil_radar_array_tower", (-10.8, 5.5, 0.0), (0, 0, -18.0))
        # Starport Pad on West apron + blast deflectors + checkpoint gate + tank traps!
        P("mil_starport_pad_12m", (-10.5, -15.5, 0.0))
        P("mil_pad_blast_deflector_4m", (-12.5, -8.2, 0.0))
        P("mil_pad_blast_deflector_4m", (-8.5, -8.2, 0.0))
        P("mil_trench_gate_check_8m", (+1.5, -9.5, 0.0))
        for hx in (7.5, 11.5, 15.5):
            P("mil_trench_wall_hesco_4m", (hx, -9.5, 0.0))
        P("mil_drop_pod_barracks_4m", (+12.4, -3.2, 0.0), (0, 0, -22.0))
        P("mil_fuel_ammo_depot_skid", (-12.8, -2.5, 0.0), (0, 0, 14.0))
        P("mil_sandbag_barricade", (-3.5, -12.6, 0.0), (0, 0, 12.0))
        P("mil_sandbag_barricade", (+6.8, -12.6, 0.0), (0, 0, -15.0))
        for tx, ty, tyaw in ((+4.5, -16.8, 22.0), (+8.8, -16.2, -30.0), (+13.2, -17.0, 16.0), (-1.2, -17.6, -14.0)):
            P("mil_tank_trap_hedgehog", (tx, ty, 0.0), (0, 0, tyaw))
        P("mil_spotlight_tripod_tower", (-3.2, -4.4, 0.0), (0, 0, -26.0))
        P("mil_spotlight_tripod_tower", (+6.2, -4.6, 0.0), (0, 0, +24.0))
        P("mil_perimeter_sensor_pylon", (-2.6, -12.0, 0.0))
        P("mil_perimeter_sensor_pylon", (+5.6, -12.0, 0.0))

    return placed


# ---------------------------------------------------------------------------
# Public Composer Entrypoint
# ---------------------------------------------------------------------------
LOCATIONS: dict[str, dict[str, str]] = {
    "bastion7_vesper": {"biome": "vesper", "display": "Bastion 7 — Vesper Arctic Firebase"},
    "redline_kharis":  {"biome": "kharis", "display": "Outpost Redline — Kharis Desert Forward Base"},
    "citadel_cinder":  {"biome": "cinder", "display": "Citadel Ash — Cinder Volcanic Garrison"},
}


def compose_military_location(
    scene: bpy.types.Scene,
    cache: MilComponentCache,
    location_id: str,
    include_terrain: bool = True,
) -> tuple[bpy.types.Collection, dict[str, Any]]:
    """Composes one of our 3 multi-biome fortified outposts into `scene` and returns telemetry."""
    if location_id not in LOCATIONS:
        raise KeyError(f"Unknown military location_id={location_id!r}. Valid: {sorted(LOCATIONS.keys())}")
    biome = LOCATIONS[location_id]["biome"]
    col = bpy.data.collections.new(f"Outpost_{location_id}")
    scene.collection.children.link(col)

    if include_terrain:
        build_outpost_terrain(col, biome=biome)

    if location_id == "bastion7_vesper":
        placed = _compose_bastion7_vesper(col, cache, biome=biome)
    else:
        placed = _compose_forward_outpost_variant(col, cache, biome=biome)

    unique_parts = sorted({p["component"] for p in placed})
    stats = {
        "location_id": location_id,
        "display_name": LOCATIONS[location_id]["display"],
        "biome": biome,
        "climate": mc.MIL_BIOMES[biome]["climate"],
        "wealth": mc.MIL_BIOMES[biome]["wealth"],
        "instance_count": len(placed),
        "unique_parts_used": len(unique_parts),
        "instanced_tris": sum(p["tris"] for p in placed),
    }
    return col, stats
