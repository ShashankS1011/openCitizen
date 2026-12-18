"""Multi-Biome Frontier / Shanty Settlement & Navigable Interior Composer.

Instantiates ONLY the 32 high-poly Tier-1 modules from `shanty_components.py`
(100% mesh instancing — zero monolithic bespoke buildings!) across 3 distinct
planetary biomes using Agent 2's layered PBR material system (`pbr_materials.py`):

  1. Mos Karran Outpost (Kharis — Arid Desert, Wealth 0.25)
     - Full market bazaar alley, courtyard arches, catenary awnings, moisture vaporators,
       sci-fi starport pad (`PAD 01`, ZERO helicopter `H`), and a 100% enclosed,
       walkable 2-storey Cantina, Trading Post & Mechanic Workshop interior!
  2. Rusthollow Scrap Camp (Arden — Temperate Muddy/Mossy Frontier, Wealth 0.20)
     - Corrugated-metal & weathered-timber salvage compound with completely distinct layout.
  3. Frostbite Drift Shanty (Vesper/Hale — Arctic Snow-Drifted Mining Outpost, Wealth 0.30)
     - Compact insulated domed mining cluster with heavy snow accumulation & warm dusk glow.
"""

from __future__ import annotations

import math
import os
import sys
from typing import Any, Dict, List, Optional, Tuple

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
_PROJECT_ROOT = os.path.dirname(os.path.dirname(_PARENT_DIR))
for _p in (_THIS_DIR, _PARENT_DIR, _PROJECT_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit.kit_contract import (  # noqa: E402
    GRID_H,
    GRID_M,
    SHANTY_MATERIAL_SLOTS,
    SHANTY_THEMES,
    CultureTheme,
    build_shanty_theme_materials,
    import_pbr_materials,
)
from loc_kit.shanty_components import (  # noqa: E402
    SHANTY_COMPONENTS,
    build_shanty_component,
)


# ==============================================================================================
# Shared Mesh Prototype Library (100% Instanced + Object-Level Biome Material Binding)
# ==============================================================================================

class ShantyPrototypeLibrary:
    """Builds each of the 32 Tier-1 high-poly meshes once and instances them cleanly per theme."""

    def __init__(self, base_theme_id: str = "kharis_mos_karran") -> None:
        self.base_theme_id = base_theme_id
        self.base_materials = build_shanty_theme_materials(SHANTY_THEMES[base_theme_id])
        self.meshes: Dict[str, bpy.types.Mesh] = {}
        self.slot_roles: Dict[str, List[str]] = {}
        self._theme_mat_cache: Dict[str, Dict[str, Any]] = {base_theme_id: self.base_materials}
        self._inst_counter = 0

    def get_theme_materials(self, theme_id: str) -> Dict[str, Any]:
        if theme_id not in self._theme_mat_cache:
            self._theme_mat_cache[theme_id] = build_shanty_theme_materials(SHANTY_THEMES[theme_id])
        return self._theme_mat_cache[theme_id]

    def ensure_prototype(self, comp_name: str) -> bpy.types.Mesh:
        if comp_name in self.meshes:
            return self.meshes[comp_name]
        obj, col_obj, _ = build_shanty_component(
            comp_name, materials=self.base_materials, theme_id=self.base_theme_id
        )
        mesh = obj.data
        mesh.use_fake_user = True
        # Record exact semantic material role name for each surviving material slot on this mesh
        roles: List[str] = []
        pfx = f"{self.base_theme_id}__"
        for slot in obj.material_slots:
            if slot.material and slot.material.name.startswith(pfx):
                roles.append(slot.material.name[len(pfx):])
            else:
                roles.append("fs_adobe")
        self.meshes[comp_name] = mesh
        self.slot_roles[comp_name] = roles

        # Remove prototype scene objects (keep mesh datablock cleanly cached for instancing)
        bpy.data.objects.remove(obj, do_unlink=True)
        if col_obj is not None:
            cmesh = col_obj.data
            bpy.data.objects.remove(col_obj, do_unlink=True)
            if cmesh.users == 0:
                bpy.data.meshes.remove(cmesh)
        return mesh

    def place(
        self,
        comp_name: str,
        pos: Tuple[float, float, float],
        *,
        yaw_deg: float = 0.0,
        scale: Tuple[float, float, float] = (1.0, 1.0, 1.0),
        theme_id: str = "kharis_mos_karran",
        collection: Optional[bpy.types.Collection] = None,
        cloth_swap: Optional[str] = None,
    ) -> bpy.types.Object:
        """Spawns a lightweight instanced copy of a Tier-1 component with biome-specific materials."""
        mesh = self.ensure_prototype(comp_name)
        self._inst_counter += 1
        obj = bpy.data.objects.new(f"{comp_name}_{self._inst_counter:04d}", mesh)
        obj.location = Vector(pos)
        obj.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
        obj.scale = Vector(scale)
        target_col = collection or bpy.context.scene.collection
        target_col.objects.link(obj)

        # Bind theme-specific materials via OBJECT material slots (preserving 100% mesh sharing!)
        t_mats = self.get_theme_materials(theme_id)
        roles = self.slot_roles[comp_name]
        for idx, role in enumerate(roles):
            actual_role = role
            if cloth_swap and role == "fs_canvas_a":
                actual_role = cloth_swap
            if idx < len(obj.material_slots):
                obj.material_slots[idx].link = "OBJECT"
                obj.material_slots[idx].material = t_mats.get(actual_role, t_mats["fs_adobe"])
        return obj


# ==============================================================================================
# Procedural Sculpted Biome Terrain & Horizon Backdrop
# ==============================================================================================

def build_biome_terrain(
    theme: CultureTheme,
    *,
    size: float = 160.0,
    subdiv: int = 84,
    flat_radius: float = 24.0,
    collection: Optional[bpy.types.Collection] = None,
) -> bpy.types.Object:
    """Builds a sculpted planetary terrain basin (flat walkable settlement core + sculpted rim hills/mesas)."""
    pbr = import_pbr_materials()
    bm = bmesh.new()
    half = size * 0.5
    step = size / float(subdiv)
    verts_grid: List[List[bmesh.types.BMVert]] = []

    for iy in range(subdiv + 1):
        y = -half + iy * step
        row = []
        for ix in range(subdiv + 1):
            x = -half + ix * step
            # Distance outside the walkable settlement core rectangle/ellipse
            d_core = max(0.0, math.hypot((x + 3.0) * 0.85, (y - 3.0) * 0.90) - flat_radius)
            ramp = min(1.0, (d_core / 22.0) ** 1.45)

            if theme.climate == "arid":
                # Rolling golden Kharis sand dunes + distant stepped red mesas leaving open golden sky!
                dune = (
                    math.sin(x * 0.055 + y * 0.032) * 1.15
                    + math.cos(x * 0.028 - y * 0.052) * 0.90
                    + math.sin(x * 0.12 + y * 0.10) * 0.25
                )
                mesa_dir = max(0.0, (y - 46.0) / 38.0) + max(0.0, (x - 48.0) / 48.0) * 0.45
                mesa = (min(1.0, mesa_dir) ** 1.5) * 9.5
                if mesa > 2.0:
                    mesa = mesa - 0.55 * math.sin(mesa * 1.3)
                z = -0.14 + ramp * (1.2 + dune) + mesa
            elif theme.climate == "arctic":
                # Sweeping wind-carved snowdrifts & distant alpine ridges leaving twilight dusk sky visible!
                drift = (
                    math.sin(x * 0.065 - y * 0.042) * 1.25
                    + math.cos(x * 0.035 + y * 0.072) * 0.95
                )
                ridge = (max(0.0, (y - 42.0) / 36.0) ** 1.5) * 10.5
                z = -0.14 + ramp * (1.4 + drift) + ridge
            else:
                # Temperate rolling mossy hills & muddy embankment with open overcast horizon
                hill = (
                    math.sin(x * 0.055 + y * 0.045) * 1.2
                    + math.cos(x * 0.08 - y * 0.06) * 0.75
                )
                bank = (max(0.0, (y - 44.0) / 38.0) ** 1.5) * 8.5
                z = -0.14 + ramp * (1.1 + hill) + bank

            # Subtle gentle micro-undulation even in unpaved outer fringe (keeping plaza/pad clear)
            if d_core == 0.0:
                z = -0.15 + math.sin(x * 0.25) * math.cos(y * 0.25) * 0.04
            row.append(bm.verts.new((x, y, z)))
        verts_grid.append(row)

    for iy in range(subdiv):
        for ix in range(subdiv):
            v00 = verts_grid[iy][ix]
            v10 = verts_grid[iy][ix + 1]
            v11 = verts_grid[iy + 1][ix + 1]
            v01 = verts_grid[iy + 1][ix]
            f = bm.faces.new((v00, v10, v11, v01))
            # Assign cliff material to steeper slopes / high mesas, dirt/ground to valley floor
            f.material_index = 1 if (f.normal.z < 0.84 or f.calc_center_median().z > 5.5) else 0

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"terrain_{theme.theme_id}")
    bm.to_mesh(mesh)
    bm.free()

    # Ground + cliff layered PBR materials from Agent 2's contract
    cliff_base = "red_cliff_rock" if theme.climate == "arid" else "cliff_rock"
    mat_ground = pbr.get_layered_material(
        f"{theme.theme_id}__terrain_ground",
        "desert_dirt",
        tint=theme.dirt_tint,
        climate=theme.climate,
        climate_amount=min(1.0, theme.climate_amount * 1.15),
        wealth=theme.wealth,
        wear=0.5,
        uv_scale=0.14,
        triplanar=True,
        bump_strength=1.25,
    )
    mat_cliff = pbr.get_layered_material(
        f"{theme.theme_id}__terrain_cliff",
        cliff_base,
        tint=(0.86, 0.56, 0.38) if theme.climate == "arid" else (0.58, 0.62, 0.68),
        climate=theme.climate,
        climate_amount=theme.climate_amount,
        wealth=0.1,
        wear=0.7,
        uv_scale=0.09,
        triplanar=True,
        bump_strength=1.40,
    )
    mesh.materials.append(mat_ground)
    mesh.materials.append(mat_cliff)
    mesh.shade_smooth()

    obj = bpy.data.objects.new(mesh.name, mesh)
    (collection or bpy.context.scene.collection).objects.link(obj)
    return obj


# ==============================================================================================
# Tier-2 Navigable Hero Building: 2-Storey Cantina, Trading Post & Smuggler Workshop
# ==============================================================================================

def assemble_cantina_trading_post(
    lib: ShantyPrototypeLibrary,
    origin: Tuple[float, float, float],
    *,
    theme_id: str = "kharis_mos_karran",
    collection: Optional[bpy.types.Collection] = None,
) -> Dict[str, Any]:
    """Assembles a 100% modular, fully enclosed, multi-room navigable 2-storey Cantina & Workshop.

    Local building footprint:
      - 4x2 bays: X in [-8, +8] (cell centers -6, -2, +2, +6), Y in [0, +8] (cell centers +2, +6)
      - Main Street Entrance: Open vaulted archway at (-2, 0, 0) facing -Y (into Bazaar Alley!)
      - West Workshop Cargo Entrance: Open vaulted archway at (-8, 6, 0) facing -X (toward Starport Pad!)
      - Interior Partition along X = -4 separating Cantina Hall (X in [-4,+8]) & Workshop Bay (X in [-8,-4]):
          * (-4, 2, 0): fs_int_arch_partition_4m (walkable vaulted archway + bottles/shelves)
          * (-4, 6, 0): fs_int_blast_door_frame_4m (OPEN heavy sliding airlock door + green keypad)
      - Ground Interior Furnishings:
          * Cantina Bar Counter + 3 Stools at (-1.5, 6.3, 0), facing -Y
          * Booth Alcove #1 at (+2.0, 6.4, 0), facing -Y
          * Booth Alcove #2 at (+2.4, 1.3, 0), facing +Y
          * Navigable Interior Staircase at (+6.0, 4.0, 0), climbing South->North from Y=2.0 (Z=0) to Y=6.0 (Z=3.6)!
          * Tech Mechanic Workbench at (-6.0, 7.1, 0), facing -Y
          * Cargo Crates at (-6.6, 1.6, 0)
      - Upper Storey (Z = 3.6):
          * Walkable Stair Landing & Owner's Lookout at (+6, 6, 3.6) & (+2, 6, 3.6) with open door to
            Walkable Rooftop Terrace at (+2, 2, 3.6)!
          * Sculpted Adobe Domes capping the Cantina & Lookout Tower + Corrugated Shed Roof over Workshop!
    """
    ox, oy, oz = origin
    placed: List[bpy.types.Object] = []

    def put(comp: str, lx: float, ly: float, lz: float, yaw: float = 0.0, cloth_swap: Optional[str] = None):
        o = lib.place(
            comp,
            (ox + lx, oy + ly, oz + lz),
            yaw_deg=yaw,
            theme_id=theme_id,
            collection=collection,
            cloth_swap=cloth_swap,
        )
        placed.append(o)
        return o

    # 1. Foundation skirts (-4.18 m, recessed below interior floor so flagstones & iron grates never Z-fight!)
    for cx in (-6.0, -2.0, 2.0, 6.0):
        for cy in (2.0, 6.0):
            put("fs_foundation_skirt_4m", cx, cy, -0.18)
            put("fs_int_floor_4m", cx, cy, 0.0)

    # 2. Ground Floor Exterior Envelope (watertight walls + real open archways & windows!)
    # South Facade (Y = 0, facing -Y into the bazaar street -> yaw = 180)
    put("fs_wall_window_shutter_4m", -6.0, 0.0, 0.0, yaw=180.0)
    put("fs_wall_arch_door_4m", -2.0, 0.0, 0.0, yaw=180.0)       # MAIN CANTINA STREET ARCHWAY
    put("fs_wall_window_shutter_4m", 2.0, 0.0, 0.0, yaw=180.0)
    put("fs_wall_adobe_4m", 6.0, 0.0, 0.0, yaw=180.0)

    # North Facade (Y = 8, facing +Y -> yaw = 0)
    put("fs_wall_corrugated_4m", -6.0, 8.0, 0.0, yaw=0.0)
    put("fs_wall_adobe_4m", -2.0, 8.0, 0.0, yaw=0.0)
    put("fs_wall_window_shutter_4m", 2.0, 8.0, 0.0, yaw=0.0)
    put("fs_wall_adobe_4m", 6.0, 8.0, 0.0, yaw=0.0)

    # West Facade (X = -8, facing -X toward starport pad -> yaw = +90)
    put("fs_wall_corrugated_4m", -8.0, 2.0, 0.0, yaw=90.0)
    put("fs_wall_arch_door_4m", -8.0, 6.0, 0.0, yaw=90.0)        # WORKSHOP CARGO ARCHWAY

    # East Facade (X = +8, facing +X -> yaw = -90)
    put("fs_curved_bay_4m", 8.0, 2.0, 0.0, yaw=-90.0)
    put("fs_wall_window_shutter_4m", 8.0, 6.0, 0.0, yaw=-90.0)

    # 4 Sculpted Organic Adobe Corner Buttresses
    for bx, by in ((-8.0, 0.0), (8.0, 0.0), (-8.0, 8.0), (8.0, 8.0)):
        put("fs_corner_buttress_4m", bx, by, 0.0)

    # 3. Navigable Interior Room Partitions (X = -4 separating Cantina & Mechanic Workshop)
    put("fs_int_arch_partition_4m", -4.0, 2.0, 0.0, yaw=90.0)
    put("fs_int_blast_door_frame_4m", -4.0, 6.0, 0.0, yaw=90.0)

    # 4. Ground Floor Vaulted Ceilings (omit (+6, 2) so staircase climbs cleanly into upper gallery!)
    for cx, cy in ((-6.0, 2.0), (-6.0, 6.0), (-2.0, 2.0), (-2.0, 6.0), (2.0, 2.0), (2.0, 6.0)):
        put("fs_int_vault_ceiling_4m", cx, cy, 0.0)

    # 5. Rich Walkable Ground Interior Furniture & Storytelling Props
    # Cantina Bar Counter + 3 stools facing the open archway & main hall
    put("fs_int_bar_counter_4m", -1.4, 6.2, 0.0, yaw=180.0)
    # Recessed Cantina Booth Alcoves (clear walking aisles >= 1.8 m everywhere!)
    put("fs_int_booth_alcove_4m", 2.1, 6.6, 0.0, yaw=180.0)
    put("fs_int_booth_alcove_4m", 2.2, 1.3, 0.0, yaw=0.0)
    # Navigable 16-step Sandstone & Iron-Rail Staircase climbing South->North (Y=2.0 -> 6.0, Z=0 -> 3.6)
    put("fs_int_stair_flight_4m", 6.0, 4.0, 0.0, yaw=0.0)
    # Workshop Tech Bench + Diagnostic CRT + Scrap Crates in the West Workshop Room
    put("fs_int_workbench_tech_4m", -6.0, 7.1, 0.0, yaw=180.0)
    put("fs_crate_cluster_a", -5.2, 1.15, 0.0, yaw=22.0)

    # 6. Upper Storey (Z = 3.6 m): Stairwell Landing, Lookout Room, Walkable Terrace & Domes!
    # Upper walkable landing floor at (+6, 6) and adjacent lookout room (+2, 6)
    put("fs_int_floor_4m", 6.0, 6.0, GRID_H)
    put("fs_int_floor_4m", 2.0, 6.0, GRID_H)
    # Walkable Rooftop Terrace overlooking the bazaar at (+2, 2, 3.6)
    put("fs_roof_terrace_4m", 2.0, 2.0, GRID_H, yaw=180.0)

    # Upper Storey Walls enclosing the Stairwell Shaft (+6, 2) & (+6, 6) + Lookout (+2, 6)
    put("fs_wall_window_shutter_4m", 6.0, 0.0, GRID_H, yaw=180.0)
    put("fs_wall_adobe_4m", 6.0, 8.0, GRID_H, yaw=0.0)
    put("fs_wall_window_shutter_4m", 8.0, 2.0, GRID_H, yaw=-90.0)
    put("fs_wall_adobe_4m", 8.0, 6.0, GRID_H, yaw=-90.0)
    put("fs_wall_adobe_4m", 2.0, 8.0, GRID_H, yaw=0.0)
    put("fs_wall_arch_door_4m", 2.0, 4.0, GRID_H, yaw=180.0)  # Open doorway out onto rooftop terrace!
    put("fs_wall_corrugated_4m", 0.0, 6.0, GRID_H, yaw=90.0)
    put("fs_wall_adobe_4m", 4.0, 2.0, GRID_H, yaw=90.0)
    put("fs_int_arch_partition_4m", 4.0, 6.0, GRID_H, yaw=90.0)

    # Upper vaulted ceilings over stair gallery & lookout
    put("fs_int_vault_ceiling_4m", 6.0, 2.0, GRID_H)
    put("fs_int_vault_ceiling_4m", 6.0, 6.0, GRID_H)
    put("fs_int_vault_ceiling_4m", 2.0, 6.0, GRID_H)
    # Upper lookout workbench / smuggler radio desk
    put("fs_int_workbench_tech_4m", 2.0, 7.1, GRID_H, yaw=180.0)

    # Sculpted Organic Mos Espa Adobe Domes crowning the Cantina & Upper Lookout!
    put("fs_roof_dome_4m", -2.0, 2.0, GRID_H)
    put("fs_roof_dome_4m", -2.0, 6.0, GRID_H)
    put("fs_roof_dome_4m", 6.0, 6.0, GRID_H * 2.0)
    put("fs_roof_dome_4m", 2.0, 6.0, GRID_H * 2.0)
    put("fs_roof_terrace_4m", 6.0, 2.0, GRID_H * 2.0, yaw=180.0)

    # Corrugated Iron Shed Roofs over the West Mechanic Workshop wing
    put("fs_roof_corrugated_shed_4m", -6.0, 2.0, GRID_H, yaw=180.0)
    put("fs_roof_corrugated_shed_4m", -6.0, 6.0, GRID_H, yaw=0.0)

    # Rooftop Storytelling: Patched Parabolic Comms Dish on terrace + Upper Corner Buttress
    put("fs_comms_dish_scrap", 1.8, 1.8, GRID_H, yaw=-35.0)
    put("fs_corner_buttress_4m", 8.0, 0.0, GRID_H)
    put("fs_corner_buttress_4m", 8.0, 8.0, GRID_H)

    return {
        "building": "cantina_trading_post",
        "origin": origin,
        "instance_count": len(placed),
        "navigable_rooms": ["cantina_main_hall", "mechanic_workshop", "stair_gallery", "upper_lookout", "rooftop_terrace"],
    }


def _assemble_market_row_house(
    lib: ShantyPrototypeLibrary,
    origin: Tuple[float, float, float],
    *,
    face_east: bool,
    two_storey: bool = False,
    theme_id: str = "kharis_mos_karran",
    collection: Optional[bpy.types.Collection] = None,
) -> int:
    """Assembles a modular 2x3 bay market merchant house lining either side of a bazaar street."""
    ox, oy, oz = origin
    count = 0

    def put(comp: str, lx: float, ly: float, lz: float, yaw: float = 0.0):
        nonlocal count
        lib.place(comp, (ox + lx, oy + ly, oz + lz), yaw_deg=yaw, theme_id=theme_id, collection=collection)
        count += 1

    # Footprint: 2 cells in X (-2, +2) x 3 cells in Y (-4, 0, +4) -> 8m x 12m
    for cx in (-2.0, 2.0):
        for cy in (-4.0, 0.0, 4.0):
            put("fs_foundation_skirt_4m", cx, cy, -0.18)
            put("fs_int_floor_4m", cx, cy, 0.0)
            put("fs_int_vault_ceiling_4m", cx, cy, 0.0)

    street_x = 4.0 if face_east else -4.0
    back_x = -4.0 if face_east else 4.0
    street_yaw = -90.0 if face_east else 90.0
    back_yaw = 90.0 if face_east else -90.0

    # Street-facing facade (arches + shuttered windows + curved bay)
    put("fs_wall_window_shutter_4m", street_x, -4.0, 0.0, yaw=street_yaw)
    put("fs_wall_arch_door_4m", street_x, 0.0, 0.0, yaw=street_yaw)
    put("fs_curved_bay_4m", street_x, 4.0, 0.0, yaw=street_yaw)

    # Back facade
    put("fs_wall_adobe_4m", back_x, -4.0, 0.0, yaw=back_yaw)
    put("fs_wall_corrugated_4m", back_x, 0.0, 0.0, yaw=back_yaw)
    put("fs_wall_adobe_4m", back_x, 4.0, 0.0, yaw=back_yaw)

    # South & North end walls
    put("fs_wall_adobe_4m", -2.0, -6.0, 0.0, yaw=180.0)
    put("fs_wall_window_shutter_4m", 2.0, -6.0, 0.0, yaw=180.0)
    put("fs_wall_adobe_4m", -2.0, 6.0, 0.0, yaw=0.0)
    put("fs_wall_corrugated_4m", 2.0, 6.0, 0.0, yaw=0.0)

    for bx, by in ((-4.0, -6.0), (4.0, -6.0), (-4.0, 6.0), (4.0, 6.0)):
        put("fs_corner_buttress_4m", bx, by, 0.0)

    # Roofs: mix of adobe domes, walkable terraces, and corrugated shanty lean-tos
    if two_storey:
        # Upper tower over middle/north bays
        for cy in (0.0, 4.0):
            put("fs_int_floor_4m", 2.0 if not face_east else -2.0, cy, GRID_H)
        ux = 2.0 if not face_east else -2.0
        put("fs_wall_window_shutter_4m", ux + (2.0 if face_east else -2.0), 0.0, GRID_H, yaw=street_yaw)
        put("fs_wall_adobe_4m", ux + (2.0 if face_east else -2.0), 4.0, GRID_H, yaw=street_yaw)
        put("fs_wall_corrugated_4m", back_x, 0.0, GRID_H, yaw=back_yaw)
        put("fs_wall_adobe_4m", back_x, 4.0, GRID_H, yaw=back_yaw)
        put("fs_wall_adobe_4m", ux, -2.0, GRID_H, yaw=180.0)
        put("fs_wall_adobe_4m", ux, 6.0, GRID_H, yaw=0.0)
        put("fs_roof_dome_4m", ux, 0.0, GRID_H * 2.0)
        put("fs_roof_corrugated_shed_4m", ux, 4.0, GRID_H * 2.0, yaw=street_yaw)
        # Front roof terraces & dome on remaining bays
        fx = 2.0 if face_east else -2.0
        put("fs_roof_terrace_4m", fx, 0.0, GRID_H, yaw=street_yaw)
        put("fs_roof_dome_4m", fx, 4.0, GRID_H)
        put("fs_roof_dome_4m", -2.0, -4.0, GRID_H)
        put("fs_roof_corrugated_shed_4m", 2.0, -4.0, GRID_H, yaw=180.0)
    else:
        put("fs_roof_dome_4m", -2.0, -4.0, GRID_H)
        put("fs_roof_dome_4m", 2.0, 0.0, GRID_H)
        put("fs_roof_terrace_4m", 2.0, -4.0, GRID_H, yaw=street_yaw)
        put("fs_roof_corrugated_shed_4m", -2.0, 0.0, GRID_H, yaw=back_yaw)
        put("fs_roof_corrugated_shed_4m", -2.0, 4.0, GRID_H, yaw=0.0)
        put("fs_roof_dome_4m", 2.0, 4.0, GRID_H)

    # Interior prop visible through the street archway so peeking inside looks alive!
    put("fs_int_workbench_tech_4m", back_x + (1.2 if face_east else -1.2), 0.0, 0.0, yaw=street_yaw)
    put("fs_crate_cluster_a", 0.0, -3.5, 0.0, yaw=30.0)
    return count


# ==============================================================================================
# Settlement 1: Mos Karran Outpost (Kharis — Arid Desert, Wealth 0.25)
# ==============================================================================================

def compose_mos_karran_kharis(
    lib: ShantyPrototypeLibrary,
    collection: Optional[bpy.types.Collection] = None,
) -> Dict[str, Any]:
    """Composes the hero Kharis Desert Frontier Outpost: Market Bazaar + Navigable Cantina + Starport Pad."""
    theme_id = "kharis_mos_karran"
    theme = SHANTY_THEMES[theme_id]
    col = collection or bpy.context.scene.collection

    build_biome_terrain(theme, size=170.0, subdiv=88, flat_radius=25.0, collection=col)

    def put(comp: str, x: float, y: float, z: float = 0.0, yaw: float = 0.0, cloth_swap: Optional[str] = None):
        return lib.place(comp, (x, y, z), yaw_deg=yaw, theme_id=theme_id, collection=col, cloth_swap=cloth_swap)

    # 1. Market Bazaar Flagstone Street (X in [-4, +4], Y in [-12, +12]) + Starport Apron
    for py in (-8.0, 0.0, 8.0):
        put("fs_bazaar_plaza_tile_8m", 0.0, py, 0.0)
    put("fs_bazaar_plaza_tile_8m", -8.0, -10.0, 0.0)

    # 2. Hero 2-Storey Navigable Cantina, Trading Post & Mechanic Workshop at North end (Y = 12..20)
    cantina_info = assemble_cantina_trading_post(lib, (0.0, 12.0, 0.0), theme_id=theme_id, collection=col)

    # 3. Flanking Bazaar Market Row Houses (West X=-8, East X=+8)
    _assemble_market_row_house(lib, (-8.0, 0.0, 0.0), face_east=True, two_storey=False, theme_id=theme_id, collection=col)
    _assemble_market_row_house(lib, (8.0, 0.0, 0.0), face_east=False, two_storey=True, theme_id=theme_id, collection=col)

    # 4. Dramatic Street-Spanning Bazaar Courtyard Arches, Catenary Awnings & Overhead Pipe Gantries
    put("fs_courtyard_arch_8m", 0.0, -4.5, 0.0, yaw=0.0)
    put("fs_courtyard_arch_8m", 0.0, 7.6, 0.0, yaw=0.0)
    put("fs_awning_canopy_4m", -0.2, 1.4, 0.0, yaw=4.0, cloth_swap="fs_canvas_a")
    put("fs_awning_canopy_4m", 0.3, -9.2, 0.0, yaw=-6.0, cloth_swap="fs_canvas_c")
    put("fs_pipe_gantry_4m", 0.0, 4.8, 0.25, yaw=0.0)
    put("fs_pipe_gantry_4m", 0.0, -1.2, 0.35, yaw=0.0)

    # 5. Bustling Street Market Stalls, Lantern Posts, Generators & Cargo Clutter (leaving >= 3.8m walkway!)
    put("fs_market_stall_4m", -2.85, -1.0, 0.0, yaw=-90.0)
    put("fs_market_stall_4m", 2.85, 2.8, 0.0, yaw=90.0)
    put("fs_market_stall_4m", 2.85, -7.2, 0.0, yaw=90.0)
    put("fs_crate_cluster_a", -2.85, 5.2, 0.0, yaw=18.0)
    put("fs_crate_cluster_a", 2.95, 9.6, 0.0, yaw=-25.0)
    put("fs_junk_generator", -3.05, 9.8, 0.0, yaw=12.0)

    # Warm amber street lantern posts guiding player from plaza -> alley -> cantina & starport!
    put("fs_street_lantern_post", -3.4, -10.8, 0.0, yaw=-75.0)
    put("fs_street_lantern_post", 3.4, -1.8, 0.0, yaw=90.0)
    put("fs_street_lantern_post", -3.4, 6.2, 0.0, yaw=-90.0)
    put("fs_street_lantern_post", -11.4, -8.5, 0.0, yaw=135.0)
    put("fs_street_lantern_post", -11.4, 7.5, 0.0, yaw=45.0)

    # 6. Frontier Starport Pad (`PAD 01`, ZERO helicopter H!) on West Apron (`X = -19.5, Y = -1.5`)
    put("fs_starport_pad_12m", -19.5, -1.5, 0.0, yaw=0.0)
    # Angled blast deflector walls shielding the West Market Row from starship thruster wash!
    put("fs_pad_blast_wall_4m", -12.6, -5.5, 0.0, yaw=90.0)
    put("fs_pad_blast_wall_4m", -12.6, -1.5, 0.0, yaw=90.0)
    put("fs_pad_blast_wall_4m", -12.6, 2.5, 0.0, yaw=90.0)
    # Refueling skid + hose + staged freight on pad apron
    put("fs_fuel_skid_hose", -14.8, 5.8, 0.0, yaw=-135.0)
    put("fs_crate_cluster_a", -16.8, 6.4, 0.0, yaw=15.0)

    # 7. Iconic Frontier Skyline Storytelling: Moisture Vaporators, Water Cistern & Rooftop Dish
    put("fs_moisture_vaporator", 15.2, 8.5, 0.0, yaw=20.0)
    put("fs_moisture_vaporator", -15.5, 14.5, 0.0, yaw=75.0)
    put("fs_moisture_vaporator", 14.0, -9.0, 0.0, yaw=-40.0)
    put("fs_water_cistern_tank", -10.8, 16.5, 0.0, yaw=90.0)
    put("fs_comms_dish_scrap", 10.2, 4.2, GRID_H, yaw=-125.0)

    return {
        "settlement": "mos_karran_kharis",
        "theme": theme_id,
        "total_instances": len(col.objects),
        "cantina": cantina_info,
    }


# ==============================================================================================
# Settlement 2: Rusthollow Scrap Camp (Arden — Temperate Muddy/Mossy, Wealth 0.20)
# ==============================================================================================

def compose_rusthollow_arden(
    lib: ShantyPrototypeLibrary,
    collection: Optional[bpy.types.Collection] = None,
) -> Dict[str, Any]:
    """Composes an Arden temperate damp/mossy salvage shanty compound with a distinct L-shaped layout."""
    theme_id = "arden_rusthollow"
    theme = SHANTY_THEMES[theme_id]
    col = collection or bpy.context.scene.collection

    build_biome_terrain(theme, size=150.0, subdiv=76, flat_radius=22.0, collection=col)

    def put(comp: str, x: float, y: float, z: float = 0.0, yaw: float = 0.0, cloth_swap: Optional[str] = None):
        return lib.place(comp, (x, y, z), yaw_deg=yaw, theme_id=theme_id, collection=col, cloth_swap=cloth_swap)

    # Muddy salvage courtyard paved with weathered sandstone slabs
    put("fs_bazaar_plaza_tile_8m", 0.0, 0.0, 0.0)
    put("fs_bazaar_plaza_tile_8m", 8.0, 0.0, 0.0)

    # North Corrugated-Steel & Timber Salvage Hall (3x2 bays at X in [-6..+6], Y in [4..12])
    for cx in (-4.0, 0.0, 4.0):
        for cy in (6.0, 10.0):
            put("fs_foundation_skirt_4m", cx, cy, -0.18)
            put("fs_int_floor_4m", cx, cy, 0.0)
            put("fs_int_vault_ceiling_4m", cx, cy, 0.0)
    put("fs_wall_corrugated_4m", -4.0, 4.0, 0.0, yaw=180.0)
    put("fs_int_blast_door_frame_4m", 0.0, 4.0, 0.0, yaw=180.0)   # Wide open salvage bay portal!
    put("fs_wall_window_shutter_4m", 4.0, 4.0, 0.0, yaw=180.0)
    put("fs_wall_corrugated_4m", -4.0, 12.0, 0.0, yaw=0.0)
    put("fs_wall_corrugated_4m", 0.0, 12.0, 0.0, yaw=0.0)
    put("fs_wall_adobe_4m", 4.0, 12.0, 0.0, yaw=0.0)
    put("fs_wall_corrugated_4m", -6.0, 6.0, 0.0, yaw=90.0)
    put("fs_wall_window_shutter_4m", -6.0, 10.0, 0.0, yaw=90.0)
    put("fs_wall_adobe_4m", 6.0, 6.0, 0.0, yaw=-90.0)
    put("fs_wall_corrugated_4m", 6.0, 10.0, 0.0, yaw=-90.0)
    for bx, by in ((-6.0, 4.0), (6.0, 4.0), (-6.0, 12.0), (6.0, 12.0)):
        put("fs_corner_buttress_4m", bx, by, 0.0)
    # Sloped mossy corrugated shed roofs & upper watch terrace
    for cx in (-4.0, 0.0, 4.0):
        put("fs_roof_corrugated_shed_4m", cx, 6.0, GRID_H, yaw=180.0)
        put("fs_roof_corrugated_shed_4m", cx, 10.0, GRID_H, yaw=0.0)
    put("fs_int_workbench_tech_4m", 0.0, 9.6, 0.0, yaw=180.0)
    put("fs_int_bar_counter_4m", 3.6, 8.2, 0.0, yaw=180.0)

    # East Bunkhouse Wing (2x2 bays at X in [6..14], Y in [-4..+4])
    for cx in (8.0, 12.0):
        for cy in (-2.0, 2.0):
            put("fs_foundation_skirt_4m", cx, cy, -0.18)
            put("fs_int_floor_4m", cx, cy, 0.0)
            put("fs_int_vault_ceiling_4m", cx, cy, 0.0)
    put("fs_wall_arch_door_4m", 6.0, -2.0, 0.0, yaw=90.0)
    put("fs_wall_window_shutter_4m", 6.0, 2.0, 0.0, yaw=90.0)
    put("fs_wall_corrugated_4m", 14.0, -2.0, 0.0, yaw=-90.0)
    put("fs_wall_adobe_4m", 14.0, 2.0, 0.0, yaw=-90.0)
    put("fs_wall_adobe_4m", 8.0, -4.0, 0.0, yaw=180.0)
    put("fs_wall_window_shutter_4m", 12.0, -4.0, 0.0, yaw=180.0)
    put("fs_wall_corrugated_4m", 8.0, 4.0, 0.0, yaw=0.0)
    put("fs_wall_corrugated_4m", 12.0, 4.0, 0.0, yaw=0.0)
    put("fs_roof_terrace_4m", 8.0, -2.0, GRID_H, yaw=90.0)
    put("fs_roof_corrugated_shed_4m", 12.0, -2.0, GRID_H, yaw=-90.0)
    put("fs_roof_dome_4m", 8.0, 2.0, GRID_H)
    put("fs_roof_corrugated_shed_4m", 12.0, 2.0, GRID_H, yaw=0.0)
    put("fs_int_stair_flight_4m", 12.0, 0.0, 0.0, yaw=180.0)

    # Salvage Yard Infrastructure: Cistern, Overhead Pipes, Awnings, Generator, Starport Pad (`PAD 01`)
    put("fs_starport_pad_12m", -11.5, -4.0, 0.0, yaw=90.0)
    put("fs_pad_blast_wall_4m", -4.8, -6.0, 0.0, yaw=90.0)
    put("fs_pad_blast_wall_4m", -4.8, -2.0, 0.0, yaw=90.0)
    put("fs_fuel_skid_hose", -7.2, 2.2, 0.0, yaw=-45.0)
    put("fs_water_cistern_tank", -8.5, 9.0, 0.0, yaw=0.0)
    put("fs_awning_canopy_4m", 1.5, 1.2, 0.0, yaw=15.0, cloth_swap="fs_canvas_a")
    put("fs_market_stall_4m", 2.5, -2.8, 0.0, yaw=0.0)
    put("fs_pipe_gantry_4m", 4.0, 2.0, 0.1, yaw=90.0)
    put("fs_junk_generator", -2.2, 2.6, 0.0, yaw=-20.0)
    put("fs_crate_cluster_a", -1.4, -2.4, 0.0, yaw=35.0)
    put("fs_street_lantern_post", -3.4, 1.5, 0.0, yaw=-60.0)
    put("fs_street_lantern_post", 4.6, -4.4, 0.0, yaw=45.0)
    put("fs_moisture_vaporator", 16.0, 8.5, 0.0, yaw=10.0)
    put("fs_comms_dish_scrap", 8.0, -2.0, GRID_H, yaw=-140.0)

    return {"settlement": "rusthollow_arden", "theme": theme_id, "total_instances": len(col.objects)}


# ==============================================================================================
# Settlement 3: Frostbite Drift Shanty (Vesper/Hale — Arctic Snow-Drifted, Wealth 0.30)
# ==============================================================================================

def compose_frostbite_vesper(
    lib: ShantyPrototypeLibrary,
    collection: Optional[bpy.types.Collection] = None,
) -> Dict[str, Any]:
    """Composes an Arctic snow-drifted mining outpost with insulated domes & warm glowing windows."""
    theme_id = "vesper_frostbite"
    theme = SHANTY_THEMES[theme_id]
    col = collection or bpy.context.scene.collection

    build_biome_terrain(theme, size=150.0, subdiv=76, flat_radius=22.0, collection=col)

    def put(comp: str, x: float, y: float, z: float = 0.0, yaw: float = 0.0, cloth_swap: Optional[str] = None):
        return lib.place(comp, (x, y, z), yaw_deg=yaw, theme_id=theme_id, collection=col, cloth_swap=cloth_swap)

    # Snow-packed mining plaza & courtyard arch gate
    put("fs_bazaar_plaza_tile_8m", 0.0, 0.0, 0.0)
    put("fs_bazaar_plaza_tile_8m", 0.0, -8.0, 0.0)
    put("fs_courtyard_arch_8m", 0.0, -5.2, 0.0, yaw=0.0)

    # Compact Clustered 2-Storey Insulated Domed Mining Shelter (X in [-6..+6], Y in [4..12])
    for cx in (-4.0, 0.0, 4.0):
        for cy in (6.0, 10.0):
            put("fs_foundation_skirt_4m", cx, cy, -0.18)
            put("fs_int_floor_4m", cx, cy, 0.0)
            put("fs_int_vault_ceiling_4m", cx, cy, 0.0)
    put("fs_curved_bay_4m", -4.0, 4.0, 0.0, yaw=180.0)
    put("fs_wall_arch_door_4m", 0.0, 4.0, 0.0, yaw=180.0)
    put("fs_wall_window_shutter_4m", 4.0, 4.0, 0.0, yaw=180.0)
    put("fs_wall_adobe_4m", -4.0, 12.0, 0.0, yaw=0.0)
    put("fs_wall_window_shutter_4m", 0.0, 12.0, 0.0, yaw=0.0)
    put("fs_wall_adobe_4m", 4.0, 12.0, 0.0, yaw=0.0)
    put("fs_wall_window_shutter_4m", -6.0, 6.0, 0.0, yaw=90.0)
    put("fs_wall_adobe_4m", -6.0, 10.0, 0.0, yaw=90.0)
    put("fs_curved_bay_4m", 6.0, 6.0, 0.0, yaw=-90.0)
    put("fs_wall_corrugated_4m", 6.0, 10.0, 0.0, yaw=-90.0)
    for bx, by in ((-6.0, 4.0), (6.0, 4.0), (-6.0, 12.0), (6.0, 12.0)):
        put("fs_corner_buttress_4m", bx, by, 0.0)

    # Upper insulated tower + 4 snow-drifted organic domes!
    put("fs_int_floor_4m", 0.0, 10.0, GRID_H)
    put("fs_wall_window_shutter_4m", 0.0, 8.0, GRID_H, yaw=180.0)
    put("fs_wall_adobe_4m", 0.0, 12.0, GRID_H, yaw=0.0)
    put("fs_wall_adobe_4m", -2.0, 10.0, GRID_H, yaw=90.0)
    put("fs_wall_window_shutter_4m", 2.0, 10.0, GRID_H, yaw=-90.0)
    put("fs_roof_dome_4m", 0.0, 10.0, GRID_H * 2.0)

    put("fs_roof_dome_4m", -4.0, 6.0, GRID_H)
    put("fs_roof_dome_4m", 4.0, 6.0, GRID_H)
    put("fs_roof_dome_4m", 4.0, 10.0, GRID_H)
    put("fs_roof_terrace_4m", 0.0, 6.0, GRID_H, yaw=180.0)
    put("fs_roof_corrugated_shed_4m", -4.0, 10.0, GRID_H, yaw=90.0)

    # Interior warm cantina bar & glowing workbench visible through open doorway
    put("fs_int_bar_counter_4m", 0.0, 8.8, 0.0, yaw=180.0)
    put("fs_int_workbench_tech_4m", 3.6, 9.2, 0.0, yaw=180.0)

    # Flanking Supply Hut on East (`X = +8, Y = -2`)
    for cy in (-2.0, 2.0):
        put("fs_foundation_skirt_4m", 8.0, cy, 0.0)
        put("fs_int_floor_4m", 8.0, cy, 0.0)
        put("fs_int_vault_ceiling_4m", 8.0, cy, 0.0)
    put("fs_int_blast_door_frame_4m", 6.0, -2.0, 0.0, yaw=90.0)
    put("fs_wall_window_shutter_4m", 6.0, 2.0, 0.0, yaw=90.0)
    put("fs_wall_corrugated_4m", 10.0, -2.0, 0.0, yaw=-90.0)
    put("fs_wall_corrugated_4m", 10.0, 2.0, 0.0, yaw=-90.0)
    put("fs_wall_adobe_4m", 8.0, -4.0, 0.0, yaw=180.0)
    put("fs_wall_adobe_4m", 8.0, 4.0, 0.0, yaw=0.0)
    put("fs_roof_dome_4m", 8.0, -2.0, GRID_H)
    put("fs_roof_corrugated_shed_4m", 8.0, 2.0, GRID_H, yaw=0.0)

    # Snow-drifted Starport Pad (`PAD 01`) on West Apron + Expedition Orange Awnings & Warm Lanterns!
    put("fs_starport_pad_12m", -13.5, -2.0, 0.0, yaw=0.0)
    put("fs_pad_blast_wall_4m", -6.8, -4.0, 0.0, yaw=90.0)
    put("fs_pad_blast_wall_4m", -6.8, 0.0, 0.0, yaw=90.0)
    put("fs_fuel_skid_hose", -8.8, 4.4, 0.0, yaw=-125.0)
    put("fs_awning_canopy_4m", 1.2, 0.6, 0.0, yaw=0.0, cloth_swap="fs_canvas_a")
    put("fs_pipe_gantry_4m", 4.0, 1.6, 0.2, yaw=90.0)
    put("fs_water_cistern_tank", -9.5, 9.8, 0.0, yaw=90.0)
    put("fs_junk_generator", 3.6, -2.2, 0.0, yaw=15.0)
    put("fs_crate_cluster_a", -2.8, 1.8, 0.0, yaw=-15.0)
    put("fs_street_lantern_post", -3.4, -2.6, 0.0, yaw=-75.0)
    put("fs_street_lantern_post", 3.6, -7.8, 0.0, yaw=105.0)
    put("fs_street_lantern_post", -7.2, -9.2, 0.0, yaw=45.0)
    put("fs_moisture_vaporator", 12.8, 7.5, 0.0, yaw=25.0)
    put("fs_comms_dish_scrap", 0.0, 6.0, GRID_H, yaw=-30.0)

    return {"settlement": "frostbite_vesper", "theme": theme_id, "total_instances": len(col.objects)}
