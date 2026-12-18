"""Multi-Biome Coastal Stilt-Village, Rural Homestead & Alpine Lodge Composer.

Instantiates ONLY the 30 high-poly Tier-1 modules from `homestead_components.py`
(100% mesh instancing — zero monolithic bespoke buildings!) across 3 radically
different planetary environments using Agent 2's layered PBR material system:

  1. Pelagos Tidewatch Stilt-Village (Pelagos — Ocean/Coastal, Wealth 0.45)
     - Built over shimmering teal ocean water on -5.0 m barnacle-encrusted pilings
     - Interconnected timber stilt-piers, floating pontoon docks, moored hover-skiffs,
       coastal cargo hoist davit, hanging maritime lanterns, wind turbine, floating
       coastal starport pad (`PAD 01`, ZERO helicopter `H`), and a 100% navigable
       walkable Coastal Tavern & Boathouse interior!
  2. Arden Greenhollow Farmstead (Arden — Temperate Hillside, Wealth 0.50)
     - Terraced hillside colonial 2-storey homestead on dry-stacked stone plinths with
       wrap-around porch veranda, walkable furnished interior, twin glowing navigable
       arched hydroponic greenhouses packed with leafy crops, solar skids, rainwater
       cisterns, wind turbines & rural landing pad!
  3. Vesper Timberline Alpine Lodge (Vesper — Arctic Snow Twilight, Wealth 0.55)
     - Exact same 30 parts blanketed in thick alpine snow on raised stone foundations,
       with blazing hearth-lit windows, covered snow porch, glowing heated winter
       hydroponic tunnel & elevated shuttle pad in crisp blue alpine twilight!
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

from loc_kit.homestead_components import (  # noqa: E402
    HOMESTEAD_COMPONENTS,
    HOMESTEAD_THEMES,
    HomesteadTheme,
    build_homestead_component,
    build_homestead_theme_materials,
)
from loc_kit.kit_contract import (  # noqa: E402
    GRID_H,
    GRID_M,
    HALF_GRID_M,
    import_pbr_materials,
)


# ==============================================================================================
# 1. Shared Mesh Prototype Library (100% Instanced + Per-Theme Object Material Binding)
# ==============================================================================================

class HomesteadPrototypeLibrary:
    """Builds each of the 30 Tier-1 high-poly meshes once and instances them cleanly per planet."""

    def __init__(self, base_theme_id: str = "pelagos_tidewatch") -> None:
        self.base_theme_id = base_theme_id
        self.base_materials = build_homestead_theme_materials(HOMESTEAD_THEMES[base_theme_id])
        self.meshes: Dict[str, bpy.types.Mesh] = {}
        self.slot_roles: Dict[str, List[str]] = {}
        self._theme_mat_cache: Dict[str, Dict[str, Any]] = {base_theme_id: self.base_materials}
        self._inst_counter = 0

    def get_theme_materials(self, theme_id: str) -> Dict[str, Any]:
        if theme_id not in self._theme_mat_cache:
            self._theme_mat_cache[theme_id] = build_homestead_theme_materials(HOMESTEAD_THEMES[theme_id])
        return self._theme_mat_cache[theme_id]

    def ensure_prototype(self, comp_name: str) -> bpy.types.Mesh:
        if comp_name in self.meshes:
            return self.meshes[comp_name]
        obj, col_obj, _ = build_homestead_component(
            comp_name, materials=self.base_materials, theme_id=self.base_theme_id
        )
        mesh = obj.data
        mesh.use_fake_user = True
        roles: List[str] = []
        pfx = f"{self.base_theme_id}__"
        for slot in obj.material_slots:
            if slot.material and slot.material.name.startswith(pfx):
                roles.append(slot.material.name[len(pfx):])
            else:
                roles.append("hs_timber")
        self.meshes[comp_name] = mesh
        self.slot_roles[comp_name] = roles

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
        theme_id: str = "pelagos_tidewatch",
        collection: Optional[bpy.types.Collection] = None,
    ) -> bpy.types.Object:
        mesh = self.ensure_prototype(comp_name)
        self._inst_counter += 1
        obj = bpy.data.objects.new(f"{comp_name}_{self._inst_counter:04d}", mesh)
        obj.location = Vector(pos)
        obj.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
        obj.scale = Vector(scale)
        (collection or bpy.context.scene.collection).objects.link(obj)

        t_mats = self.get_theme_materials(theme_id)
        roles = self.slot_roles[comp_name]
        for idx, role in enumerate(roles):
            if idx < len(obj.material_slots):
                obj.material_slots[idx].link = "OBJECT"
                obj.material_slots[idx].material = t_mats.get(role, t_mats["hs_timber"])
        return obj


# ==============================================================================================
# 2. Procedural Biome Terrain & Shimmering Pelagos Ocean Water Shaders
# ==============================================================================================

def build_pelagos_ocean_and_headland(
    theme: HomesteadTheme,
    water_z: float = -2.15,
    collection: Optional[bpy.types.Collection] = None,
) -> List[bpy.types.Object]:
    """Builds Pelagos shimmering teal coastal ocean surface + seabed + rocky coastal headland."""
    pbr = import_pbr_materials()
    col = collection or bpy.context.scene.collection
    created: List[bpy.types.Object] = []

    # 1) Shimmering Coastal Ocean Water Surface (Cycles physical reflective teal water with multi-scale ripples!)
    bm_w = bmesh.new()
    size_w = 240.0
    sub_w = 72
    half_w = size_w * 0.5
    step_w = size_w / sub_w
    w_grid = []
    for iy in range(sub_w + 1):
        y = -half_w + iy * step_w
        row = []
        for ix in range(sub_w + 1):
            x = -half_w + ix * step_w
            swell = (
                math.sin(x * 0.16 + y * 0.11) * 0.075
                + math.cos(x * 0.09 - y * 0.19) * 0.055
                + math.sin(x * 0.42 + y * 0.35) * 0.018
            )
            row.append(bm_w.verts.new((x, y, water_z + swell)))
        w_grid.append(row)
    for iy in range(sub_w):
        for ix in range(sub_w):
            bm_w.faces.new((w_grid[iy][ix], w_grid[iy][ix + 1], w_grid[iy + 1][ix + 1], w_grid[iy + 1][ix]))
    bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces)
    m_water = bpy.data.meshes.new("pelagos_ocean_surface")
    bm_w.to_mesh(m_water)
    bm_w.free()
    m_water.shade_smooth()

    # Physical Ocean Water Material (rich coastal teal + crisp wave bump + Fresnel sky/sun reflections!)
    wmat = bpy.data.materials.new("pelagos_ocean_mat")
    wmat.use_nodes = True
    nt = wmat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    # Multi-scale wave bump normals for realistic golden-hour ocean sparkles
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 0.55
    n1.inputs["Detail"].default_value = 8.0
    n1.inputs["Roughness"].default_value = 0.55
    nt.links.new(geom.outputs["Position"], n1.inputs["Vector"])

    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 3.2
    n2.inputs["Detail"].default_value = 6.0
    n2.inputs["Roughness"].default_value = 0.62
    nt.links.new(geom.outputs["Position"], n2.inputs["Vector"])

    mix_h = nt.nodes.new("ShaderNodeMix")
    mix_h.data_type = "FLOAT"
    mix_h.inputs[0].default_value = 0.38
    nt.links.new(n1.outputs["Fac"], mix_h.inputs[2])
    nt.links.new(n2.outputs["Fac"], mix_h.inputs[3])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.08
    nt.links.new(mix_h.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Deep turquoise-teal coastal water color with subtle sunlit shallows variation
    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    nt.links.new(n1.outputs["Fac"], col_mix.inputs[0])
    col_mix.inputs[6].default_value = (0.014, 0.085, 0.115, 1.0)
    col_mix.inputs[7].default_value = (0.032, 0.165, 0.185, 1.0)
    nt.links.new(col_mix.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.065
    bsdf.inputs["IOR"].default_value = 1.333
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.62
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.35
        bsdf.inputs["Coat Roughness"].default_value = 0.04
    m_water.materials.append(wmat)
    o_water = bpy.data.objects.new("pelagos_ocean_surface", m_water)
    col.objects.link(o_water)
    created.append(o_water)

    # 2) Sculpted Coastal Seabed + Picturesque Cove Headland (leaves open ocean & golden sky horizon!)
    bm_t = bmesh.new()
    size_t = 220.0
    sub_t = 84
    half_t = size_t * 0.5
    step_t = size_t / sub_t
    t_grid = []
    for iy in range(sub_t + 1):
        y = -half_t + iy * step_t
        row = []
        for ix in range(sub_t + 1):
            x = -half_t + ix * step_t
            # Curved coastal headland cove on left-back (-X/+Y), opening out to shimmering ocean horizon on +X & far +Y!
            d_cove = math.hypot((x + 14.0) * 0.65, (y - 26.0) * 0.78)
            headland = max(0.0, 1.0 - d_cove / 26.0) ** 1.55 * 14.5
            # Secondary rocky sea-stack / islet framing right-back horizon
            d_stack2 = math.hypot((x - 30.0) * 0.85, (y - 22.0) * 0.85)
            stack2 = max(0.0, 1.0 - d_stack2 / 14.0) ** 1.75 * 11.5
            # Distant sea-stack silhouette far left
            d_stack1 = math.hypot((x + 42.0) * 0.85, (y - 10.0) * 0.85)
            stack1 = max(0.0, 1.0 - d_stack1 / 13.0) ** 1.75 * 10.0
            crag = (
                math.sin(x * 0.14 + y * 0.11) * 0.95
                + math.cos(x * 0.24 - y * 0.19) * 0.45
            )
            z = -5.6 + headland + stack1 + stack2 + crag * (0.25 + min(1.0, (headland + stack2) / 6.0) * 0.85)
            # Keep rocky bluff pad near (-9, +12.5) flat around Z = -0.35 for wind turbine / shore greenhouse
            d_bluff = math.hypot((x + 9.0) * 0.85, (y - 12.0) * 0.85)
            if d_bluff < 8.5:
                blend = max(0.0, min(1.0, (d_bluff - 4.0) / 4.5))
                z = -0.35 * (1.0 - blend) + z * blend
            row.append(bm_t.verts.new((x, y, z)))
        t_grid.append(row)

    for iy in range(sub_t):
        for ix in range(sub_t):
            f = bm_t.faces.new((t_grid[iy][ix], t_grid[iy][ix + 1], t_grid[iy + 1][ix + 1], t_grid[iy + 1][ix]))
            cz = f.calc_center_median().z
            f.material_index = 1 if (f.normal.z < 0.82 or cz > 1.2) else 0
    bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
    m_land = bpy.data.meshes.new("pelagos_headland_terrain")
    bm_t.to_mesh(m_land)
    bm_t.free()
    m_land.shade_smooth()

    mat_shore = pbr.get_layered_material(
        "pelagos__shore_sand", "desert_dirt",
        tint=(0.30, 0.34, 0.24), climate="temperate", climate_amount=0.58,
        wealth=0.45, wear=0.5, uv_scale=0.14, triplanar=True, bump_strength=1.25,
    )
    mat_rock = pbr.get_layered_material(
        "pelagos__coastal_cliff", "cliff_rock",
        tint=(0.24, 0.30, 0.28), climate="temperate", climate_amount=0.55,
        wealth=0.30, wear=0.65, uv_scale=0.09, triplanar=True, bump_strength=1.45,
    )
    m_land.materials.append(mat_shore)
    m_land.materials.append(mat_rock)
    o_land = bpy.data.objects.new("pelagos_headland_terrain", m_land)
    col.objects.link(o_land)
    created.append(o_land)
    return created


def build_hillside_terrain(
    theme: HomesteadTheme,
    *,
    mode: str = "arden",
    size: float = 190.0,
    subdiv: int = 86,
    collection: Optional[bpy.types.Collection] = None,
) -> bpy.types.Object:
    """Sculpted terraced hillside terrain for Arden Greenhollow or snowy alpine ridge for Vesper."""
    pbr = import_pbr_materials()
    bm = bmesh.new()
    half = size * 0.5
    step = size / float(subdiv)
    grid = []

    for iy in range(subdiv + 1):
        y = -half + iy * step
        row = []
        for ix in range(subdiv + 1):
            x = -half + ix * step
            if mode == "arden":
                # Gentle verdant terraced valley: flat farmstead terrace around Z = -0.38 in core,
                # rolling lush emerald pasture hills peaking cleanly around 8-10m so golden sky crowns the vista!
                d_core = max(0.0, math.hypot((x - 1.5) * 0.78, (y - 1.5) * 0.88) - 21.0)
                ramp = min(1.0, (d_core / 28.0) ** 1.35)
                hill = (
                    math.sin(x * 0.055 + y * 0.045) * 1.65
                    + math.cos(x * 0.085 - y * 0.065) * 0.95
                )
                back_ridge = (min(1.0, max(0.0, (y - 18.0) / 48.0)) ** 1.35) * 8.2
                front_dip = -min(1.8, max(0.0, (-y - 14.0) / 22.0) * 1.8)
                z = -0.38 + ramp * (1.2 + hill) + back_ridge + front_dip
                if d_core == 0.0:
                    z = -0.42 + math.sin(x * 0.16) * math.cos(y * 0.16) * 0.12
            else:  # vesper alpine snow ridge
                d_core = max(0.0, math.hypot((x - 0.0) * 0.82, (y - 1.0) * 0.85) - 18.5)
                ramp = min(1.0, (d_core / 26.0) ** 1.40)
                drift = (
                    math.sin(x * 0.075 - y * 0.055) * 1.55
                    + math.cos(x * 0.045 + y * 0.090) * 1.05
                )
                # Twin dramatic craggy alpine peaks framing the lodge with twilight sky saddle between them!
                peak_l = max(0.0, 1.0 - math.hypot((x + 30.0) * 0.7, (y - 42.0) * 0.7) / 34.0) ** 1.6 * 16.5
                peak_r = max(0.0, 1.0 - math.hypot((x - 36.0) * 0.7, (y - 46.0) * 0.7) / 38.0) ** 1.6 * 18.5
                back_slope = (min(1.0, max(0.0, (y - 16.0) / 50.0)) ** 1.45) * 6.5
                front_drop = -max(0.0, (-y - 10.0) / 18.0) * 2.6
                z = -0.45 + ramp * (1.4 + drift) + back_slope + peak_l + peak_r + front_drop
                if d_core == 0.0:
                    z = -0.48 + math.sin(x * 0.22 + y * 0.14) * 0.14
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)

    for iy in range(subdiv):
        for ix in range(subdiv):
            f = bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
            f.material_index = 1 if (f.normal.z < 0.80 or f.calc_center_median().z > 7.5) else 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"terrain_{theme.theme_id}")
    bm.to_mesh(mesh)
    bm.free()
    mesh.shade_smooth()

    if mode == "arden":
        mat_ground = pbr.get_layered_material(
            "arden__meadow_ground", "desert_dirt",
            tint=(0.14, 0.28, 0.09), climate="temperate", climate_amount=0.72,
            wealth=0.50, wear=0.35, uv_scale=0.14, triplanar=True, bump_strength=1.20,
        )
        mat_cliff = pbr.get_layered_material(
            "arden__hill_rock", "cliff_rock",
            tint=(0.24, 0.28, 0.22), climate="temperate", climate_amount=0.58,
            wealth=0.35, wear=0.55, uv_scale=0.09, triplanar=True, bump_strength=1.40,
        )
    else:
        mat_ground = pbr.get_layered_material(
            "vesper__snow_ground", "desert_dirt",
            tint=(0.70, 0.78, 0.88), climate="arctic", climate_amount=0.96,
            wealth=0.55, wear=0.20, uv_scale=0.14, triplanar=True, bump_strength=0.95,
        )
        mat_cliff = pbr.get_layered_material(
            "vesper__alpine_cliff", "cliff_rock",
            tint=(0.24, 0.28, 0.36), climate="arctic", climate_amount=0.68,
            wealth=0.35, wear=0.55, uv_scale=0.09, triplanar=True, bump_strength=1.45,
        )
    mesh.materials.append(mat_ground)
    mesh.materials.append(mat_cliff)
    obj = bpy.data.objects.new(mesh.name, mesh)
    (collection or bpy.context.scene.collection).objects.link(obj)
    return obj


# ==============================================================================================
# 3. Shared Modular Building Assembly Helpers (100% Instanced Tier-1 Parts!)
# ==============================================================================================

def assemble_homestead_building(
    lib: HomesteadPrototypeLibrary,
    *,
    origin_x: float,
    origin_y: float,
    base_z: float,
    theme_id: str,
    foundation_part: str = "hs_stilt_pier_deck_4m",
    with_second_storey: bool = True,
    with_front_porch: bool = True,
    collection: Optional[bpy.types.Collection] = None,
) -> Dict[str, Any]:
    """Assembles a 100% enclosed, walkable 2x2 bay (8m x 8m) Homestead / Coastal Tavern
    with furnished navigable ground floor, open porch veranda, and optional 2nd-storey loft!

    Grid cell centers relative to (origin_x, origin_y):
      - SW (0, 0): Main Entrance & Dining/Tavern Hall
      - SE (4, 0): Loft Staircase & Sunlit Window Alcove
      - NW (0, 4): Frontier Galley & Glowing Cast-Iron Hearth
      - NE (4, 4): Cozy Crew Bunk Quarters & Gear Storage
    """
    p = lambda part, x, y, z, yaw=0.0: lib.place(
        part, (origin_x + x, origin_y + y, base_z + z), yaw_deg=yaw, theme_id=theme_id, collection=collection
    )
    placed = 0

    # --- Foundation & Walkable Interior Plank Floors (all 4 ground cells) ---
    for gx in (0.0, 4.0):
        for gy in (0.0, 4.0):
            p(foundation_part, gx, gy, 0.0)
            p("hs_int_plank_floor_4m", gx, gy, 0.0)
            placed += 2

    # --- Ground Floor Exterior Perimeter Walls (Z = 0.0 .. 3.6 m) ---
    # South front facade (Y = -2.0, exterior faces -Y -> yaw = 180 deg)
    p("hs_wall_door_porch_4m", 0.0, -2.0, 0.0, yaw=180.0)  # Open 2.0m doorway onto porch!
    p("hs_wall_window_bay_4m", 4.0, -2.0, 0.0, yaw=180.0)  # Sunlit shuttered front window
    # North back facade (Y = +6.0, exterior faces +Y -> yaw = 0 deg)
    p("hs_wall_timber_4m", 0.0, 6.0, 0.0, yaw=0.0)         # Solid hearth backing wall
    p("hs_wall_window_bay_4m", 4.0, 6.0, 0.0, yaw=0.0)     # Rear hillside/harbor window
    # West side facade (X = -2.0, exterior faces -X -> yaw = +90 deg)
    p("hs_wall_window_bay_4m", -2.0, 0.0, 0.0, yaw=90.0)   # Big west view window
    p("hs_wall_door_porch_4m", -2.0, 4.0, 0.0, yaw=90.0)   # Secondary walkable side door!
    # East side facade (X = +6.0, exterior faces +X -> yaw = -90 deg)
    p("hs_wall_window_bay_4m", 6.0, 0.0, 0.0, yaw=-90.0)
    p("hs_wall_timber_4m", 6.0, 4.0, 0.0, yaw=-90.0)
    placed += 8

    # --- Interior Walkable Partition separating Bunk Quarters (NE) from Galley (NW) ---
    p("hs_int_partition_door_4m", 2.0, 4.0, 0.0, yaw=-90.0)  # Walkable 2.0m open doorway with shelves!
    placed += 1

    # --- Exposed Timber Rafter Ceilings + Suspended Warm Pendant Lamps (Ground Floor) ---
    # Leave SE cell (4, 0) open above stair rise if 2nd storey exists, else cap all 4!
    for gx, gy in ((0.0, 0.0), (0.0, 4.0), (4.0, 4.0)):
        p("hs_int_rafter_ceiling_4m", gx, gy, 0.0)
        placed += 1
    if not with_second_storey:
        p("hs_int_rafter_ceiling_4m", 4.0, 0.0, 0.0)
        placed += 1

    # --- Lived-In Navigable Interior Furnishings ---
    # NW cell (0, 4): Cozy Galley & Glowing Cast-Iron Hearth flush against North wall (+Y)
    p("hs_int_galley_hearth_4m", 0.0, 4.0, 0.0, yaw=0.0)
    # SW cell (0, 0): Heavy Timber Dining Table, Benches, Lantern & Field Terminal in center-left
    p("hs_int_dining_table_set", -0.25, 0.35, 0.0, yaw=8.0)
    # NE cell (4, 4): Double Crew Bunks flush against East wall (+X -> yaw = -90 deg)
    p("hs_int_bunk_quarters_4m", 4.0, 4.0, 0.0, yaw=-90.0)
    # SE cell (4, 0): Walkable Timber & Steel Loft Staircase rising North toward NE loft!
    p("hs_int_stair_loft_4m", 4.65, 0.0, 0.0, yaw=0.0)
    placed += 4

    # --- Covered Front Porch Veranda projecting South (`Y = -3.0`, back at `-2.0`, front at `-4.0`) ---
    if with_front_porch:
        p("hs_porch_veranda_4m", 0.0, -3.0, 0.0, yaw=180.0)
        p("hs_porch_veranda_4m", 4.0, -3.0, 0.0, yaw=180.0)
        placed += 2

    # --- Upper Storey Loft OR Single-Storey Twin-Gable Roofs ---
    if with_second_storey:
        # 2nd-storey loft sits over the East wing (4, 0) & (4, 4) -> dramatic asymmetric colonial silhouette!
        # While West wing (0, 0) & (0, 4) gets a crisp lower pitched standing-seam roof at Z = 3.60!
        p("hs_roof_pitched_4m", 0.0, 0.0, GRID_H, yaw=0.0)
        p("hs_roof_pitched_4m", 0.0, 4.0, GRID_H, yaw=0.0)
        p("hs_roof_gable_end_4m", 0.0, -2.0, GRID_H, yaw=180.0)
        p("hs_roof_gable_end_4m", 0.0, 6.0, GRID_H, yaw=0.0)

        # 2nd-storey floor at (4, 4) (leaving (4, 0) open stairwell landing!)
        p("hs_int_plank_floor_4m", 4.0, 4.0, GRID_H)
        # 2nd-storey walls around (4, 0) & (4, 4) at Z = 3.60
        p("hs_wall_window_bay_4m", 4.0, -2.0, GRID_H, yaw=180.0)
        p("hs_wall_window_bay_4m", 4.0, 6.0, GRID_H, yaw=0.0)
        p("hs_wall_timber_4m", 2.0, 0.0, GRID_H, yaw=90.0)
        p("hs_wall_timber_4m", 2.0, 4.0, GRID_H, yaw=90.0)
        p("hs_wall_window_bay_4m", 6.0, 0.0, GRID_H, yaw=-90.0)
        p("hs_wall_window_bay_4m", 6.0, 4.0, GRID_H, yaw=-90.0)
        # 2nd-storey ceiling & upper pitched gable roof at Z = 7.20!
        p("hs_int_rafter_ceiling_4m", 4.0, 0.0, GRID_H)
        p("hs_int_rafter_ceiling_4m", 4.0, 4.0, GRID_H)
        p("hs_roof_pitched_4m", 4.0, 0.0, 2.0 * GRID_H, yaw=0.0)
        p("hs_roof_pitched_4m", 4.0, 4.0, 2.0 * GRID_H, yaw=0.0)
        p("hs_roof_gable_end_4m", 4.0, -2.0, 2.0 * GRID_H, yaw=180.0)
        p("hs_roof_gable_end_4m", 4.0, 6.0, 2.0 * GRID_H, yaw=0.0)
        placed += 17
    else:
        for gx in (0.0, 4.0):
            p("hs_roof_pitched_4m", gx, 0.0, GRID_H, yaw=0.0)
            p("hs_roof_pitched_4m", gx, 4.0, GRID_H, yaw=0.0)
            p("hs_roof_gable_end_4m", gx, -2.0, GRID_H, yaw=180.0)
            p("hs_roof_gable_end_4m", gx, 6.0, GRID_H, yaw=0.0)
            placed += 4

    return {"placed_instances": placed}


def assemble_hydroponic_greenhouse(
    lib: HomesteadPrototypeLibrary,
    *,
    center_x: float,
    start_y: float,
    base_z: float,
    n_bays: int = 4,
    theme_id: str = "arden_greenhollow",
    with_stone_plinth: bool = True,
    collection: Optional[bpy.types.Collection] = None,
) -> Dict[str, Any]:
    """Assembles a 100% navigable curved glass-and-aluminum hydroponic greenhouse tunnel
    with open airlock end doorways and twin rows of illuminated leafy crop racks!
    """
    placed = 0
    for i in range(n_bays):
        cy = start_y + i * GRID_M
        if with_stone_plinth:
            lib.place("hs_stone_terrace_plinth_4m", (center_x, cy, base_z - 0.04), theme_id=theme_id, collection=collection)
            placed += 1
        lib.place("hs_greenhouse_arch_4m", (center_x, cy, base_z), theme_id=theme_id, collection=collection)
        # Left & right multi-tier illuminated hydroponic plant racks (leaving crisp 1.72 m center walkable aisle!)
        lib.place("hs_int_hydro_rack_4m", (center_x - 1.32, cy, base_z + 0.01), yaw_deg=-90.0, theme_id=theme_id, collection=collection)
        lib.place("hs_int_hydro_rack_4m", (center_x + 1.32, cy, base_z + 0.01), yaw_deg=90.0, theme_id=theme_id, collection=collection)
        placed += 3

    # Open walkable glass airlock doorways at south entry & north exit!
    y_south = start_y - HALF_GRID_M
    y_north = start_y + (n_bays - 1) * GRID_M + HALF_GRID_M
    lib.place("hs_greenhouse_end_door_4m", (center_x, y_south, base_z), yaw_deg=180.0, theme_id=theme_id, collection=collection)
    lib.place("hs_greenhouse_end_door_4m", (center_x, y_north, base_z), yaw_deg=0.0, theme_id=theme_id, collection=collection)
    placed += 2
    return {"placed_instances": placed, "aisle_x": center_x, "y_south": y_south, "y_north": y_north}


# ==============================================================================================
# 4. Settlement 1: Pelagos Tidewatch Stilt-Village (Ocean / Coastal, Wealth 0.45)
# ==============================================================================================

def compose_pelagos_tidewatch(
    lib: HomesteadPrototypeLibrary,
    collection: Optional[bpy.types.Collection] = None,
) -> Dict[str, Any]:
    """Composes Pelagos Tidewatch Stilt-Village right over shimmering coastal ocean water!"""
    tid = "pelagos_tidewatch"
    theme = HOMESTEAD_THEMES[tid]
    build_pelagos_ocean_and_headland(theme, water_z=-2.15, collection=collection)

    p = lambda part, x, y, z, yaw=0.0: lib.place(
        part, (x, y, z), yaw_deg=yaw, theme_id=tid, collection=collection
    )

    # 1) Hero Navigable Coastal Tavern & Boathouse (origin at (0, 4, 0) -> cells (0,4),(4,4),(0,8),(4,8))
    # Front veranda covers Y = 0..2, facing south over the main harbor boardwalk!
    assemble_homestead_building(
        lib, origin_x=0.0, origin_y=4.0, base_z=0.0, theme_id=tid,
        foundation_part="hs_stilt_pier_deck_4m", with_second_storey=True, with_front_porch=True,
        collection=collection,
    )

    # 2) Interconnected Timber Stilt-Pier Boardwalk & Fishing Quay Network (Z = 0.0, pilings down to -5.0 m!)
    pier_cells = [
        # Main waterfront promenade directly in front of Tavern veranda (Y = 0)
        (-8.0, 0.0), (-4.0, 0.0), (0.0, 0.0), (4.0, 0.0), (8.0, 0.0), (12.0, 0.0),
        # West boardwalk connecting to Floating Coastal Starport Pad (`PAD 01`) & side cabin
        (-8.0, -4.0), (-4.0, -4.0), (0.0, -4.0), (4.0, -4.0), (8.0, -4.0),
        # Outer ocean fishing quay jutting south toward moored boats & pontoon ramp
        (-4.0, -8.0), (0.0, -8.0), (4.0, -8.0),
        # West porch walkway & shore bridge
        (-4.0, 4.0), (-4.0, 8.0), (-8.0, 4.0),
        # East pier leading to Fisher's Boathouse cabin
        (8.0, 4.0), (12.0, 4.0), (12.0, -4.0),
    ]
    for px, py in pier_cells:
        p("hs_stilt_pier_deck_4m", px, py, 0.0)

    # 3) Floating / Stilt-Mounted Coastal Starport Pad (`PAD 01` — ZERO H!) at (-16.0, -2.0, 0.0)
    # Connects seamlessly to West pier at X = -10.0!
    p("hs_coastal_pad_12m", -16.0, -2.0, 0.0, yaw=0.0)

    # 4) Sloped Timber Dock Ramp & Floating Pontoon Boat Docks down at Pelagos Waterline!
    # Ramp connects top pier (Y=-10.0 -> wait: cell (4,-8) ends at Y=-10.0!)
    # `hs_stilt_ramp_stairs_4m` has top at Y=+2.0 (Z=0.0) and bottom at Y=-2.0 (Z=-1.80) -> center at Y=-12.0!
    p("hs_stilt_ramp_stairs_4m", 4.0, -12.0, 0.0, yaw=0.0)
    # Floating pontoons at Z = -1.80 (floating right on water_z = -2.15!)
    p("hs_pontoon_float_4m", 4.0, -16.0, -1.80, yaw=0.0)
    p("hs_pontoon_float_4m", 8.0, -16.0, -1.80, yaw=0.0)
    p("hs_pontoon_float_4m", 0.0, -16.0, -1.80, yaw=0.0)

    # 5) Moored Coastal Hover-Skiffs floating right beside the pontoons & pier!
    p("hs_skiff_boat_docked", 11.4, -15.5, -2.05, yaw=14.0)
    p("hs_skiff_boat_docked", -4.2, -13.2, -2.05, yaw=-76.0)

    # 6) Secondary East Pier Fisher's Boathouse Cabin (1x2 bays at (12, 0) & (12, 4))
    p("hs_int_plank_floor_4m", 12.0, 4.0, 0.0)
    p("hs_int_plank_floor_4m", 12.0, 0.0, 0.0)
    p("hs_wall_door_porch_4m", 10.0, 0.0, 0.0, yaw=90.0)
    p("hs_wall_window_bay_4m", 10.0, 4.0, 0.0, yaw=90.0)
    p("hs_wall_window_bay_4m", 12.0, -2.0, 0.0, yaw=180.0)
    p("hs_wall_timber_4m", 12.0, 6.0, 0.0, yaw=0.0)
    p("hs_wall_window_bay_4m", 14.0, 0.0, 0.0, yaw=-90.0)
    p("hs_wall_timber_4m", 14.0, 4.0, 0.0, yaw=-90.0)
    p("hs_roof_pitched_4m", 12.0, 0.0, GRID_H, yaw=0.0)
    p("hs_roof_pitched_4m", 12.0, 4.0, GRID_H, yaw=0.0)
    p("hs_roof_gable_end_4m", 12.0, -2.0, GRID_H, yaw=180.0)
    p("hs_roof_gable_end_4m", 12.0, 6.0, GRID_H, yaw=0.0)

    # 7) Coastal Hydroponic Sea-Herb Greenhouse perched on the rocky shoreline bluff behind the village!
    assemble_hydroponic_greenhouse(
        lib, center_x=-8.0, start_y=8.0, base_z=0.0, n_bays=2, theme_id=tid,
        with_stone_plinth=True, collection=collection,
    )

    # 8) Pier Safety Railings with Warm Coastal Lanterns & Life-Rings along quay edges
    railing_placements = [
        (-4.0, -10.0, 0.0, 180.0),
        (0.0, -10.0, 0.0, 180.0),
        (-6.0, -8.0, 0.0, 90.0),
        (6.0, -8.0, 0.0, -90.0),
        (8.0, -6.0, 0.0, 180.0),
        (-8.0, -6.0, 0.0, 180.0),
        (12.0, -6.0, 0.0, 180.0),
        (-10.0, 4.0, 0.0, 90.0),
    ]
    for rx, ry, rz, ryaw in railing_placements:
        p("hs_pier_railing_lantern_4m", rx, ry, rz, yaw=ryaw)

    # 9) Coastal Village & Dock Storytelling Props
    p("hs_dock_hoist_davit", -0.8, -8.8, 0.0, yaw=172.0)       # Overhanging moored skiff!
    p("hs_dock_hoist_davit", 8.6, -4.6, 0.0, yaw=195.0)
    p("hs_fish_drying_rack", -4.4, -4.2, 0.0, yaw=16.0)
    p("hs_fish_drying_rack", 8.2, -1.2, 0.0, yaw=-22.0)
    p("hs_farm_crate_barrels", -3.2, -7.2, 0.0, yaw=25.0)
    p("hs_farm_crate_barrels", 7.8, 2.2, 0.0, yaw=-35.0)
    p("hs_farm_crate_barrels", -7.4, -2.5, 0.0, yaw=12.0)
    p("hs_rain_cistern_tower", 8.2, 7.8, 0.0, yaw=-15.0)
    p("hs_wind_turbine_mast", -12.5, 11.5, -0.35, yaw=-25.0)
    p("hs_solar_array_skid", -4.2, 11.2, -0.25, yaw=180.0)
    # Tall Ocean Navigation Channel Beacon Buoys rising out of the water!
    p("hs_beacon_buoy_post", -9.5, -13.5, -1.65, yaw=20.0)
    p("hs_beacon_buoy_post", 14.5, -11.5, -1.65, yaw=-30.0)
    p("hs_beacon_buoy_post", -23.5, -10.0, -1.65, yaw=10.0)

    return {"theme_id": tid, "total_instances": lib._inst_counter}


# ==============================================================================================
# 5. Settlement 2: Arden Greenhollow Farmstead (Temperate Hillside, Wealth 0.50)
# ==============================================================================================

def compose_arden_greenhollow(
    lib: HomesteadPrototypeLibrary,
    collection: Optional[bpy.types.Collection] = None,
) -> Dict[str, Any]:
    """Composes Arden Greenhollow Farmstead with colonial 2-storey house & twin glowing greenhouses."""
    tid = "arden_greenhollow"
    theme = HOMESTEAD_THEMES[tid]
    build_hillside_terrain(theme, mode="arden", collection=collection)

    p = lambda part, x, y, z, yaw=0.0: lib.place(
        part, (x, y, z), yaw_deg=yaw, theme_id=tid, collection=collection
    )

    # 1) Hero 2-Storey Colonial Timber-and-Steel Homestead perched on Stone Terrace Plinths!
    assemble_homestead_building(
        lib, origin_x=-4.0, origin_y=4.0, base_z=0.0, theme_id=tid,
        foundation_part="hs_stone_terrace_plinth_4m", with_second_storey=True, with_front_porch=True,
        collection=collection,
    )
    # Stone patio apron extending south in front of the homestead porch!
    for px in (-4.0, 0.0):
        p("hs_stone_terrace_plinth_4m", px, 0.0, 0.0)
        p("hs_stone_terrace_plinth_4m", px, -4.0, -0.10)

    # 2) Twin Glowing Navigable Hydroponic Greenhouses (4 bays = 16 m long each!)
    # Greenhouse #1 at X = +8.0 (featured in Shot 5 navigable interior walkthrough!)
    gh1 = assemble_hydroponic_greenhouse(
        lib, center_x=8.0, start_y=-4.0, base_z=0.0, n_bays=4, theme_id=tid,
        with_stone_plinth=True, collection=collection,
    )
    # Greenhouse #2 parallel at X = +14.0 (slightly stepped up hillside terrace Z = +0.25)
    assemble_hydroponic_greenhouse(
        lib, center_x=14.0, start_y=-2.0, base_z=0.25, n_bays=3, theme_id=tid,
        with_stone_plinth=True, collection=collection,
    )

    # 3) Rural Colonial Shuttle Landing Pad (`PAD 01` — ZERO H!) at (-14.5, -5.0, 0.0)
    p("hs_coastal_pad_12m", -14.5, -5.0, 0.0, yaw=0.0)
    # Connecting stone terrace walkway from landing pad to farmyard
    p("hs_stone_terrace_plinth_4m", -8.0, -4.0, -0.08)

    # 4) Barn / Equipment Shed Wing on West terrace (-10.0, +6.0)
    p("hs_stone_terrace_plinth_4m", -10.0, 6.0, 0.0)
    p("hs_int_plank_floor_4m", -10.0, 6.0, 0.0)
    p("hs_wall_door_porch_4m", -10.0, 4.0, 0.0, yaw=180.0)
    p("hs_wall_timber_4m", -10.0, 8.0, 0.0, yaw=0.0)
    p("hs_wall_window_bay_4m", -12.0, 6.0, 0.0, yaw=90.0)
    p("hs_wall_timber_4m", -8.0, 6.0, 0.0, yaw=-90.0)
    p("hs_roof_pitched_4m", -10.0, 6.0, GRID_H, yaw=0.0)
    p("hs_roof_gable_end_4m", -10.0, 4.0, GRID_H, yaw=180.0)
    p("hs_roof_gable_end_4m", -10.0, 8.0, GRID_H, yaw=0.0)

    # 5) Farm Infrastructure, Wind Turbines, Solar Skids, Rainwater Cisterns & Harvest Crates!
    p("hs_wind_turbine_mast", 3.2, 13.8, 0.35, yaw=-18.0)
    p("hs_wind_turbine_mast", -12.0, 14.5, 0.40, yaw=12.0)
    p("hs_rain_cistern_tower", 4.4, 9.6, -0.15, yaw=-25.0)
    p("hs_rain_cistern_tower", 11.2, 11.4, 0.05, yaw=15.0)
    p("hs_solar_array_skid", -2.6, -8.8, -0.28, yaw=180.0)
    p("hs_solar_array_skid", 1.8, -8.8, -0.28, yaw=180.0)
    p("hs_fish_drying_rack", -6.2, -1.2, -0.22, yaw=22.0)  # Herb/harvest drying frame!
    p("hs_farm_crate_barrels", 4.2, -5.8, -0.25, yaw=14.0)
    p("hs_farm_crate_barrels", 11.0, -6.2, -0.22, yaw=-28.0)
    p("hs_farm_crate_barrels", -7.8, 1.8, -0.24, yaw=35.0)
    p("hs_farm_crate_barrels", -1.4, -3.5, -0.10, yaw=-15.0)
    # Lantern perimeter fence posts flanking the farmyard entrance
    p("hs_pier_railing_lantern_4m", -4.0, -6.0, -0.10, yaw=180.0)
    p("hs_pier_railing_lantern_4m", 0.0, -6.0, -0.10, yaw=180.0)
    p("hs_beacon_buoy_post", -21.5, -10.5, -0.45, yaw=15.0)

    return {"theme_id": tid, "total_instances": lib._inst_counter, "greenhouse_1": gh1}


# ==============================================================================================
# 6. Settlement 3: Vesper Timberline Alpine Lodge (Arctic Snow Twilight, Wealth 0.55)
# ==============================================================================================

def compose_vesper_timberline(
    lib: HomesteadPrototypeLibrary,
    collection: Optional[bpy.types.Collection] = None,
) -> Dict[str, Any]:
    """Composes Vesper Timberline Snow Lodge proving the exact same 30 parts transform into a snowy alpine outpost!"""
    tid = "vesper_timberline"
    theme = HOMESTEAD_THEMES[tid]
    build_hillside_terrain(theme, mode="vesper", collection=collection)

    p = lambda part, x, y, z, yaw=0.0: lib.place(
        part, (x, y, z), yaw_deg=yaw, theme_id=tid, collection=collection
    )

    # 1) Hero 2-Storey Snow-Blanketed Alpine Timber Lodge on Raised Stone Foundations (`Z = +0.55 m` above drifts!)
    assemble_homestead_building(
        lib, origin_x=-2.0, origin_y=4.0, base_z=0.55, theme_id=tid,
        foundation_part="hs_stone_terrace_plinth_4m", with_second_storey=True, with_front_porch=True,
        collection=collection,
    )
    # Raised snowy stone entry terrace & timber stairs leading down to the shuttle apron!
    p("hs_stone_terrace_plinth_4m", -2.0, 0.0, 0.55)
    p("hs_stone_terrace_plinth_4m", 2.0, 0.0, 0.55)
    p("hs_stilt_ramp_stairs_4m", -2.0, -4.0, 0.55, yaw=0.0)  # Descends from Z=+0.55 down to snow trail!

    # 2) Heated Alpine Winter Hydroponic Biodome glowing warm pink-amber through snowy glass ribs!
    assemble_hydroponic_greenhouse(
        lib, center_x=9.5, start_y=-2.0, base_z=0.35, n_bays=3, theme_id=tid,
        with_stone_plinth=True, collection=collection,
    )

    # 3) Elevated Stilt-Mounted Alpine Shuttle Pad (`PAD 01` — ZERO H!) jutting out over snow slope!
    p("hs_coastal_pad_12m", -13.0, -4.5, 0.0, yaw=0.0)
    p("hs_stilt_pier_deck_4m", -6.0, -2.0, 0.25)

    # 4) Alpine Supply Bunker / Trail Cabin Wing on West ridge (-8.5, +6.5)
    p("hs_stone_terrace_plinth_4m", -8.5, 6.5, 0.65)
    p("hs_int_plank_floor_4m", -8.5, 6.5, 0.65)
    p("hs_wall_door_porch_4m", -8.5, 4.5, 0.65, yaw=180.0)
    p("hs_wall_timber_4m", -8.5, 8.5, 0.65, yaw=0.0)
    p("hs_wall_window_bay_4m", -10.5, 6.5, 0.65, yaw=90.0)
    p("hs_wall_window_bay_4m", -6.5, 6.5, 0.65, yaw=-90.0)
    p("hs_roof_pitched_4m", -8.5, 6.5, 0.65 + GRID_H, yaw=0.0)
    p("hs_roof_gable_end_4m", -8.5, 4.5, 0.65 + GRID_H, yaw=180.0)
    p("hs_roof_gable_end_4m", -8.5, 8.5, 0.65 + GRID_H, yaw=0.0)

    # 5) Alpine Outpost Power, Water, Lanterns & Rescue Beacons!
    p("hs_wind_turbine_mast", 4.5, 13.5, 1.15, yaw=-22.0)
    p("hs_rain_cistern_tower", 5.8, 8.6, 0.35, yaw=12.0)
    p("hs_solar_array_skid", 3.5, -5.8, -0.25, yaw=180.0)
    p("hs_pier_railing_lantern_4m", 2.0, -2.0, 0.55, yaw=180.0)
    p("hs_pier_railing_lantern_4m", -6.0, -4.0, 0.25, yaw=180.0)
    p("hs_farm_crate_barrels", 4.6, 1.2, 0.20, yaw=18.0)
    p("hs_farm_crate_barrels", -5.2, 3.2, 0.45, yaw=-24.0)
    p("hs_beacon_buoy_post", -6.5, -9.8, -0.45, yaw=10.0)
    p("hs_beacon_buoy_post", 13.5, -8.2, -0.35, yaw=-25.0)

    return {"theme_id": tid, "total_instances": lib._inst_counter}
