"""Multi-Biome Modular Subterranean Mine & Cliff-Embedded Base Composer (`cliff_mine`).

Composes 3 radically different planet cliff-embedded bases & navigable subterranean complexes
from the EXACT SAME 30 high-poly Nanite-tier components (`mine_components.py`) on SpaceGame's
universal `4.0 m x 3.6 m` grid using Blender mesh instancing + object-level biome PBR overrides:

  1. `cinder_deepcore` — Cinder Deep-Core Basalt Mine (Volcanic, Wealth 0.30)
     Full cliff-embedded exterior (cantilevered sci-fi landing pad over glowing lava chasm,
     rock-cut blast portal collar, ore hopper & conveyor trestle, winch crane, armored exhausts)
     seamlessly connected to a FULL NAVIGABLE SUBTERRANEAN COMPLEX:
       Landing Pad -> Portal Collar -> Blast Door -> Ribbed Tunnels -> T-Junction
       -> East Active Ore Vein Heading (glowing crystals + tripod drill)
       -> Main Haulage Tunnel -> Inner Blast Door -> Multi-Level Cavern Mining Hall
          (vaulted steel-ribbed cave ceiling, overhead gantry bridge crane, jaw ore crusher,
           recessed alcove bay, west L-turn + sloped ramp tunnel, east stairs & catwalk,
           miners' locker/briefing bay, and elevated windowed Mine Control Room!).
  2. `kharis_canyon`   — Kharis Canyon Cliff-Cut Base (Arid Red Sandstone, Wealth 0.25)
  3. `hale_glacier`    — Hale Glacial Ice-Cave Bunker (Arctic Snow/Ice, Wealth 0.40)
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
from mathutils import Euler, Vector  # noqa: E402

from loc_kit import mine_components as mc  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402


# ---------------------------------------------------------------------------
# Component Mesh Cache (Builds each of the 30 high-poly meshes ONCE!)
# ---------------------------------------------------------------------------
class MineComponentCache:
    """Builds and caches all 30 Tier-1 mine meshes for fast zero-duplication instancing."""

    def __init__(self, base_biome: str = "cinder"):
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
        # Remove temporary build objects from scene (keep mesh datablock)
        for o in (obj, col_obj):
            if o is not None:
                for col in list(o.users_collection):
                    col.objects.unlink(o)
                bpy.data.objects.remove(o)
        return mesh

    @staticmethod
    def _semantic_slot(mat_name: str) -> str | None:
        for slot in mc.MINE_SLOTS:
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
        biome: str = "cinder",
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

        use_int = mc.MINE_COMPONENTS[comp_name]["interior"] if interior is None else interior
        # Apply biome-specific object-level PBR materials via pbr_materials.py
        for idx, slot_obj in enumerate(obj.material_slots):
            base_mat = mesh.materials[idx] if idx < len(mesh.materials) else None
            if base_mat is None:
                continue
            sem = self._semantic_slot(base_mat.name)
            if sem is None:
                continue
            target_mat = mc.get_mine_material(sem, biome=biome, interior=use_int)
            slot_obj.link = "OBJECT"
            slot_obj.material = target_mat
        return obj


# ---------------------------------------------------------------------------
# Procedural Planetary Chasm / Cliff Backdrop Terrain (Anchors Exterior Bases!)
# ---------------------------------------------------------------------------
def build_planetary_backdrop(
    collection: bpy.types.Collection,
    biome: str = "cinder",
    include_mountain_cap: bool = True,
) -> list[bpy.types.Object]:
    """Creates sculpted planetary chasm floor, distant ridges & cliff mountainside enclosure.

    Note: The terrain strictly clears the subterranean complex bounding volume
    (`X in [-10, +12], Y in [2, 42], Z in [-1, 10]`) so no terrain polygon ever pokes into tunnels or cavern!
    """
    objs: list[bpy.types.Object] = []
    rock_mat = mc.get_mine_material("mn_cliff_rock", biome=biome, interior=False)

    # 1. Deep chasm / canyon / glacier valley floor below Z = -6.5 (out in front: Y in [-85, +6])
    bm = bmesh.new()
    nx, ny = 64, 48
    xs = np.linspace(-75.0, 75.0, nx + 1)
    ys = np.linspace(-85.0, 8.0, ny + 1)
    verts = [[None] * (ny + 1) for _ in range(nx + 1)]
    pts = []
    for ix in range(nx + 1):
        for iy in range(ny + 1):
            x, y = float(xs[ix]), float(ys[iy])
            # Chasm dips deeper right under the cantilevered pad (Y ~ -18..-8)
            chasm = -9.5 if biome == "cinder" else (-8.2 if biome == "kharis" else -7.4)
            # Rising canyon walls far left/right (|X| > 24) and gentle foreground hills
            edge_rise = max(0.0, (abs(x) - 22.0) * 0.42) ** 1.15
            back_rise = max(0.0, (y + 3.0) * 1.45) if abs(x) > 15.0 else 0.0
            pts.append((x, y, chasm + edge_rise + back_rise))
    pts_arr = np.array(pts, dtype=np.float64)
    disp = mc.eval_rock_noise(pts_arr, seed=901 + hash(biome) % 97, scale=0.08, strata_weight=0.45, ridge_weight=0.42, crag_weight=0.22)
    idx = 0
    for ix in range(nx + 1):
        for iy in range(ny + 1):
            x, y, z = pts[idx]
            z += float(disp[idx]) * (2.2 if abs(x) > 18.0 else 0.85)
            # Keep clearance cleanly below cantilevered pad struts (Z <= -5.8 near pad)
            if abs(x) < 14.0 and y > -20.0:
                z = min(z, -6.2)
            verts[ix][iy] = bm.verts.new(Vector((x, y, z)))
            idx += 1
    for ix in range(nx):
        for iy in range(ny):
            bm.faces.new([verts[ix][iy], verts[ix + 1][iy], verts[ix + 1][iy + 1], verts[ix][iy + 1]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"Terrain_Valley_{biome}")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(rock_mat)
    mesh.shade_smooth()
    obj = bpy.data.objects.new(mesh.name, mesh)
    collection.objects.link(obj)
    objs.append(obj)

    # 2. Biome-specific Chasm Floor Detail: Molten Magma Crust River (Cinder) / Canyon Floor / Ice Glacier Sheet (Hale)
    if biome == "cinder":
        # Procedural dark charred basalt crust cracked by glowing molten orange-red magma veins!
        lava_mat = bpy.data.materials.get("M_cinder_chasm_lava")
        if lava_mat is None:
            lava_mat = bpy.data.materials.new("M_cinder_chasm_lava")
        lava_mat.use_nodes = True
        nt = lava_mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.04, 0.035, 0.038, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.88
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n_mag = nt.nodes.new("ShaderNodeTexNoise")
        n_mag.inputs["Scale"].default_value = 0.14
        n_mag.inputs["Detail"].default_value = 6.0
        n_mag.inputs["Roughness"].default_value = 0.62
        n_mag.inputs["Distortion"].default_value = 1.4
        nt.links.new(tc.outputs["Object"], n_mag.inputs["Vector"])
        # Narrow glowing lava rivers / crust fissures where noise crosses 0.46..0.54
        ramp_col = nt.nodes.new("ShaderNodeValToRGB")
        ramp_col.color_ramp.elements[0].position = 0.44
        ramp_col.color_ramp.elements[0].color = (0.02, 0.015, 0.015, 1.0)
        e_mid = ramp_col.color_ramp.elements.new(0.50)
        e_mid.color = (1.0, 0.24, 0.01, 1.0)
        e_hot = ramp_col.color_ramp.elements.new(0.53)
        e_hot.color = (1.0, 0.52, 0.06, 1.0)
        ramp_col.color_ramp.elements[1].position = 0.60
        ramp_col.color_ramp.elements[1].color = (0.02, 0.015, 0.015, 1.0)
        nt.links.new(n_mag.outputs["Fac"], ramp_col.inputs["Fac"])

        ramp_str = nt.nodes.new("ShaderNodeValToRGB")
        ramp_str.color_ramp.elements[0].position = 0.45
        ramp_str.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        e_s = ramp_str.color_ramp.elements.new(0.52)
        e_s.color = (1.0, 1.0, 1.0, 1.0)
        ramp_str.color_ramp.elements[1].position = 0.59
        ramp_str.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
        nt.links.new(n_mag.outputs["Fac"], ramp_str.inputs["Fac"])

        mul_s = nt.nodes.new("ShaderNodeMath")
        mul_s.operation = "MULTIPLY"
        mul_s.inputs[1].default_value = 5.5
        nt.links.new(ramp_str.outputs["Color"], mul_s.inputs[0])

        nt.links.new(ramp_col.outputs["Color"], bsdf.inputs["Emission Color"])
        nt.links.new(mul_s.outputs["Value"], bsdf.inputs["Emission Strength"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        bm_l = bmesh.new()
        bmesh.ops.create_grid(bm_l, x_segments=28, y_segments=20, size=38.0)
        for v in bm_l.verts:
            v.co.x *= 1.65
            v.co.y = v.co.y * 0.78 - 22.0
            v.co.z = -8.65 + 0.28 * math.sin(v.co.x * 0.14 + v.co.y * 0.18)
        m_l = bpy.data.meshes.new("Cinder_Lava_Chasm")
        bm_l.to_mesh(m_l)
        bm_l.free()
        m_l.materials.append(lava_mat)
        o_l = bpy.data.objects.new(m_l.name, m_l)
        collection.objects.link(o_l)
        objs.append(o_l)
    elif biome == "hale":
        ice_mat = pbr.get_layered_material(
            "M_hale_glacier_floor", "cliff_rock",
            tint=(0.76, 0.88, 0.98), climate="arctic", climate_amount=0.88,
            wealth=0.5, wear=0.2, uv_scale=0.18, triplanar=True, rough_bias=-0.12,
        )
        bm_i = bmesh.new()
        bmesh.ops.create_grid(bm_i, x_segments=20, y_segments=16, size=36.0)
        for v in bm_i.verts:
            v.co.x *= 1.6
            v.co.y = v.co.y * 0.8 - 25.0
            v.co.z = -7.65
        m_i = bpy.data.meshes.new("Hale_Glacier_Shelf")
        bm_i.to_mesh(m_i)
        bm_i.free()
        m_i.materials.append(ice_mat)
        o_i = bpy.data.objects.new(m_i.name, m_i)
        collection.objects.link(o_i)
        objs.append(o_i)

    # 3. Towering Sculpted Mountainside Ridge above & flanking the cliff-cut base (Z >= +8.5 over base!)
    if include_mountain_cap:
        bm_m = bmesh.new()
        nx_m, ny_m = 48, 22
        xs_m = np.linspace(-62.0, 62.0, nx_m + 1)
        ys_m = np.linspace(-1.5, 48.0, ny_m + 1)
        vm = [[None] * (ny_m + 1) for _ in range(nx_m + 1)]
        m_pts = []
        for ix in range(nx_m + 1):
            for iy in range(ny_m + 1):
                x, y = float(xs_m[ix]), float(ys_m[iy])
                # Steep dramatic cliff face rising right behind Y = 0..8 from Z = 7.2 up to Z = 26..34m!
                fy = max(0.0, (y + 1.5) / 49.5)
                ridge = 9.5 + 21.0 * (fy ** 0.62)
                # Drop down slightly on far flanks (-60, +60) to form natural craggy peak silhouettes
                peak_shape = math.cos((x / 62.0) * math.pi * 0.45)
                z = ridge * (0.68 + 0.45 * peak_shape)
                # Keep front cliff brow cleanly above portal collar (Z >= 7.6)
                if y < 2.0:
                    z = max(7.4, z * 0.82)
                m_pts.append((x, y, z))
        m_arr = np.array(m_pts, dtype=np.float64)
        mdisp = mc.eval_rock_noise(m_arr, seed=947 + hash(biome) % 71, scale=0.11, strata_weight=0.45, ridge_weight=0.48, crag_weight=0.20)
        idx = 0
        for ix in range(nx_m + 1):
            for iy in range(ny_m + 1):
                x, y, z = m_pts[idx]
                z = max(8.8 if (-12.0 < x < 14.0 and y > 2.0) else 6.8, z + float(mdisp[idx]) * 3.4)
                vm[ix][iy] = bm_m.verts.new(Vector((x, y, z)))
                idx += 1
        for ix in range(nx_m):
            for iy in range(ny_m):
                bm_m.faces.new([vm[ix][iy], vm[ix + 1][iy], vm[ix + 1][iy + 1], vm[ix][iy + 1]])
        bmesh.ops.recalc_face_normals(bm_m, faces=bm_m.faces)
        mm = bpy.data.meshes.new(f"Terrain_MountainCap_{biome}")
        bm_m.to_mesh(mm)
        bm_m.free()
        mm.materials.append(rock_mat)
        mm.shade_smooth()
        om = bpy.data.objects.new(mm.name, mm)
        collection.objects.link(om)
        objs.append(om)

        # Side flanking cliff walls at X < -18 and X > +18 going down to chasm floor
        for side_s in (-1.0, 1.0):
            b_side = mc.MineBuilder(f"_cliff_flank_{biome}_{'L' if side_s < 0 else 'R'}")
            x0 = -48.0 if side_s < 0 else 19.5
            x1 = -19.5 if side_s < 0 else 48.0
            b_side.add_sculpted_rock_slab(
                x0, x1, -4.0, 8.0, -9.0, 20.0,
                nx=22, ny=5, nz=22, disp_front=2.4, seed=971 if side_s < 0 else 983,
                scale=0.18, mat="mn_cliff_rock", feather_edges=False,
            )
            o_side, _ = b_side.finish(biome=biome, interior=False)
            for c in list(o_side.users_collection):
                c.objects.unlink(o_side)
            collection.objects.link(o_side)
            objs.append(o_side)

    return objs


# ---------------------------------------------------------------------------
# Declarative Placement Recipes for the 3 Planet Cliff-Embedded Bases
# ---------------------------------------------------------------------------
def _cinder_deepcore_recipe() -> list[dict[str, Any]]:
    """Full Hero Base: Cliff-Embedded Exterior + Complete Navigable Subterranean Complex!"""
    P: list[dict[str, Any]] = []

    def add(part: str, loc, rot=(0, 0, 0), scale=(1, 1, 1), interior: bool | None = None):
        P.append({"part": part, "loc": loc, "rot": rot, "scale": scale, "interior": interior})

    # === A. EXTERIOR CLIFF-EMBEDDED OUTPOST & CANTILEVERED LANDING PAD (Y = -14..+2) ===
    # Hero cantilevered sci-fi landing pad jutting out over the glowing volcanic chasm!
    add("mn_cantilever_pad_12m", (0.0, -8.0, 0.0), interior=False)
    # Hero rock-cut blast portal collar seamlessly joined to pad back edge (Y = -2.0)!
    add("mn_cliff_portal_collar_8m", (0.0, 0.0, 0.0), interior=False)

    # Left cliff face (-X): retaining buttresses, giant exhaust fan, cliff winch crane & rock outcrops
    add("mn_cliff_retaining_wall_4m", (-6.0, -1.0, 0.0), interior=False)
    add("mn_cliff_retaining_wall_4m", (-10.0, -1.5, 0.0), rot=(0, 0, 12), interior=False)
    add("mn_cliff_vent_exhaust_4m", (-6.2, -0.5, 3.6), interior=False)
    add("mn_cliff_winch_crane", (-8.8, -3.6, 0.0), rot=(0, 0, -18), interior=False)
    add("mn_rock_outcrop_skirt_8m", (-15.5, -1.2, 0.0), rot=(0, 0, 14), interior=False)
    add("mn_rock_outcrop_skirt_8m", (-9.5, 0.6, 6.2), rot=(0, 0, 6), interior=False)

    # Right cliff face (+X): retaining buttress, exhaust fan, cliff ore hopper, conveyor trestle & outcrops
    add("mn_cliff_retaining_wall_4m", (6.0, -1.0, 0.0), interior=False)
    add("mn_cliff_retaining_wall_4m", (10.0, -2.0, -1.8), rot=(0, 0, -12), interior=False)
    add("mn_cliff_retaining_wall_4m", (14.0, -2.8, -1.8), rot=(0, 0, -12), interior=False)
    add("mn_cliff_vent_exhaust_4m", (6.2, -0.4, 3.6), interior=False)
    add("mn_cliff_ore_hopper_8m", (12.0, -1.6, 0.0), rot=(0, 0, -12), interior=False)
    # Industrial covered conveyor trestle solidly supported on the cliff retaining ledge!
    add("mn_conveyor_trestle_8m", (10.6, -4.4, 2.35), rot=(0, 6, -14), interior=False)
    add("mn_rock_outcrop_skirt_8m", (18.0, -0.8, 0.0), rot=(0, 0, -14), interior=False)
    add("mn_rock_outcrop_skirt_8m", (16.5, 0.8, 7.2), rot=(0, 0, -12), interior=False)
    add("mn_rock_outcrop_skirt_8m", (9.5, 0.6, 6.2), rot=(0, 0, -6), interior=False)
    add("mn_rock_outcrop_skirt_8m", (0.0, 1.4, 7.2), interior=False)

    # Exterior pad/apron storytelling props (leaving central 4m walkpath 100% open!)
    add("mn_worklight_tripod", (-4.4, -3.2, 0.0), rot=(0, 0, -35), interior=False)
    add("mn_worklight_tripod", (4.5, -3.4, 0.0), rot=(0, 0, 42), interior=False)
    add("mn_explosive_crate_stack", (-4.5, -6.2, 0.0), rot=(0, 0, 15), interior=False)
    add("mn_cable_spool_rack", (4.6, -5.4, 0.0), rot=(0, 0, -25), interior=False)
    add("mn_ore_cart_loaded", (11.8, -3.6, 0.0), rot=(0, 0, -12), interior=False)

    # === B. NAVIGABLE MODULAR SUBTERRANEAN TUNNELS (Y = +2..+22, Z = 0.0) ===
    # Airlock outer blast door (open, 2.66m x 2.86m clear!)
    add("mn_tunnel_blast_door_4m", (0.0, 4.0, 0.0), interior=True)
    # Straight rock-cut & steel-ribbed haulage tunnel
    add("mn_tunnel_straight_4m", (0.0, 8.0, 0.0), interior=True)
    # 3-Way T-Junction branching East (+X) to Active Ore Vein Heading & North (+Y) to Main Cavern!
    add("mn_tunnel_junction_T_4m", (0.0, 12.0, 0.0), interior=True)
    # Main haulage tunnel continuing North to the Cavern Hall
    add("mn_tunnel_straight_4m", (0.0, 16.0, 0.0), interior=True)
    # Inner armored blast bulkhead opening straight into the Cavern Mining Hall!
    add("mn_tunnel_blast_door_4m", (0.0, 20.0, 0.0), interior=True)

    # East Active Mining Ore Vein Branch off T-Junction (X = +4.0 -> +8.0, Y = 12.0)
    add("mn_tunnel_straight_4m", (4.0, 12.0, 0.0), rot=(0, 0, -90), interior=True)
    add("mn_tunnel_deadend_vein_4m", (8.0, 12.0, 0.0), rot=(0, 0, -90), interior=True)
    # Equipment inside the active vein branch (ore cart on tracks + portable blower tucked cleanly back)
    add("mn_ore_cart_loaded", (3.6, 12.0, 0.0), rot=(0, 0, -90), interior=True)
    add("mn_vent_blower_skid", (4.5, 13.15, 0.0), rot=(0, 0, 180), interior=True)

    # Subtle side clutter in main tunnel (tucked neatly against wall, zero corridor blocking!)
    add("mn_cable_spool_rack", (-1.32, 9.6, 0.0), rot=(0, 0, 82), interior=True)
    add("mn_worklight_tripod", (1.35, 16.4, 0.0), rot=(0, 0, 155), interior=True)

    # === C. MULTI-LEVEL CAVERNOUS UNDERGROUND MINING HALL & CONTROL ROOM (Y = +22..+38) ===
    # 1. Central Vaulted Cave Roof Arches (4 bays: Y = 24, 28, 32, 36; X in [-4, +4], Z up to 8.5m!)
    for cy in (24.0, 28.0, 32.0, 36.0):
        add("mn_cavern_rib_arch_8m", (0.0, cy, 0.0), interior=True)
        # Central pit & east lower gallery concrete/grated floors
        add("mn_cavern_floor_grate_4m", (-2.0, cy, 0.0), interior=True)
        add("mn_cavern_floor_grate_4m", (+2.0, cy, 0.0), interior=True)
        add("mn_cavern_floor_grate_4m", (+6.0, cy, 0.0), interior=True)

    # 2. Cavern Perimeter Sculpted Rock Walls (100% enclosed, zero sky leaks!)
    # North Back Wall (Y = +38.0, facing -Y): 3 cols x 2 tiers + upper vault sealing cap
    for wx in (-2.0, 2.0, 6.0):
        add("mn_cavern_wall_rock_4m", (wx, 38.0, 0.0), rot=(0, 0, 0), interior=True)
        add("mn_cavern_wall_rock_4m", (wx, 38.0, 3.6), rot=(0, 0, 0), interior=True)
        add("mn_cavern_wall_rock_4m", (wx, 38.0, 6.2), rot=(0, 0, 0), interior=True)
    # South Entry Wall (Y = +22.0, facing +Y): flank tunnel mouth at X = 0 (Z=0..3.6 open at X in [-2,+2]!)
    add("mn_cavern_wall_rock_4m", (-3.8, 22.0, 0.0), rot=(0, 0, 180), interior=True)
    add("mn_cavern_wall_rock_4m", (+3.8, 22.0, 0.0), rot=(0, 0, 180), interior=True)
    add("mn_cavern_wall_rock_4m", (+6.0, 22.0, 0.0), rot=(0, 0, 180), interior=True)
    for wx in (-2.0, 2.0, 6.0):
        add("mn_cavern_wall_rock_4m", (wx, 22.0, 3.6), rot=(0, 0, 180), interior=True)
        add("mn_cavern_wall_rock_4m", (wx, 22.0, 6.2), rot=(0, 0, 180), interior=True)

    # West Cavern Wall (X = -4.0, facing +X):
    # - Y=24 lower: recessed refuge alcove bay (`mn_tunnel_alcove_bay_4m`)!
    # - Y=28 lower: open side tunnel mouth leading into L-turn + sloped ascending ramp!
    # - Y=32, 36 lower & all 4 bays upper (Z=3.6): sculpted cavern rock walls!
    add("mn_tunnel_alcove_bay_4m", (-4.0, 24.0, 0.0), rot=(0, 0, 180), interior=True)
    add("mn_cavern_wall_rock_4m", (-4.0, 32.0, 0.0), rot=(0, 0, 90), interior=True)
    add("mn_cavern_wall_rock_4m", (-4.0, 36.0, 0.0), rot=(0, 0, 90), interior=True)
    for wy in (24.0, 28.0, 32.0, 36.0):
        add("mn_cavern_wall_rock_4m", (-4.0, wy, 3.6), rot=(0, 0, 90), interior=True)

    # West Side Access Tunnel (L-turn + 8m Sloped Ascending Ramp climbing 0.0 -> 3.6m!)
    add("mn_tunnel_corner_L_4m", (-6.0, 28.0, 0.0), rot=(0, 0, 180), interior=True)
    add("mn_tunnel_slope_ramp_8m", (-6.0, 34.0, 0.0), rot=(0, 0, 0), interior=True)

    # East Gallery Outer Rock Wall (X = +8.0, facing -X) + Upper Roof Seal over East Gallery!
    for wy in (24.0, 28.0, 32.0, 36.0):
        add("mn_cavern_wall_rock_4m", (8.0, wy, 0.0), rot=(0, 0, -90), interior=True)
        add("mn_cavern_wall_rock_4m", (8.0, wy, 3.6), rot=(0, 0, -90), interior=True)
        # Solid ceiling slab sealing upper East Gallery above Z = 7.2
        add("mn_cavern_floor_grate_4m", (6.0, wy, 7.35), interior=True)

    # 3. East Multi-Level Walkable Stairs, Catwalk & Elevated Windowed Mine Control Room!
    # Industrial steel stair flight climbing cleanly from Z=0.0 (Y=23.5) to Z=3.6 (Y=27.5)!
    add("mn_catwalk_stair_4m", (4.6, 25.5, 0.0), interior=True)
    # Upper cantilevered perforated steel catwalk along the cavern overlook edge (Z = 3.6)!
    add("mn_catwalk_deck_4m", (3.55, 29.5, 3.6), interior=True)
    add("mn_catwalk_deck_4m", (3.55, 33.5, 3.6), interior=True)
    add("mn_catwalk_deck_4m", (3.55, 36.0, 3.6), interior=True)
    # Upper stair landing floor plate connecting stair top to catwalk & control room entrance
    add("mn_cavern_floor_grate_4m", (6.0, 27.5, 3.6), interior=True)

    # Twin Armored Elevated Mine Control Room Overlook Bays (Z = 3.6, angled glass facing -X into pit!)
    add("mn_control_bay_window_4m", (6.15, 30.5, 3.6), interior=True)
    add("mn_control_bay_window_4m", (6.15, 34.5, 3.6), interior=True)
    # Furnished inside the Control Room with multi-screen operator consoles & holo-strata scanners!
    add("mn_control_console_desk", (5.55, 30.5, 3.6), interior=True)
    add("mn_control_console_desk", (5.55, 34.5, 3.6), interior=True)

    # Lower East Miners' Briefing & Gear Alcove (underneath the Control Room, Z = 0.0)
    add("mn_locker_gear_bench", (6.2, 33.5, 0.0), rot=(0, 0, -90), interior=True)
    add("mn_explosive_crate_stack", (6.0, 36.2, 0.0), rot=(0, 0, -18), interior=True)
    add("mn_cable_spool_rack", (5.8, 30.2, 0.0), rot=(0, 0, 22), interior=True)

    # 4. Hero Cavern Pit Machinery & Industrial Props!
    # Massive Overhead Yellow/Dark Steel Bridge Crane on the Z=5.58 crane rails!
    add("mn_cavern_gantry_crane_8m", (0.0, 31.2, 5.56), interior=True)
    # Heavy Industrial Jaw Ore Crusher & Vibrating Screen dominating the cavern floor!
    add("mn_ore_crusher_unit", (-0.85, 33.0, 0.0), rot=(0, 0, 12), interior=True)
    # Loaded ore carts, portable air blower, worklight tripods & explosive pallets
    add("mn_ore_cart_loaded", (-0.15, 26.2, 0.0), rot=(0, 0, 8), interior=True)
    add("mn_ore_cart_loaded", (2.15, 29.0, 0.0), rot=(0, 0, -24), interior=True)
    add("mn_vent_blower_skid", (-2.65, 25.4, 0.0), rot=(0, 0, 28), interior=True)
    add("mn_worklight_tripod", (2.35, 32.0, 0.0), rot=(0, 0, 125), interior=True)
    add("mn_worklight_tripod", (-2.80, 35.6, 0.0), rot=(0, 0, -45), interior=True)
    add("mn_explosive_crate_stack", (-2.55, 36.4, 0.0), rot=(0, 0, 12), interior=True)

    return P


def _kharis_canyon_recipe() -> list[dict[str, Any]]:
    """Kharis Canyon Cliff-Cut Base (Arid Red Sandstone, Wealth 0.25) — exterior + visible interior entry."""
    P: list[dict[str, Any]] = []

    def add(part: str, loc, rot=(0, 0, 0), scale=(1, 1, 1), interior: bool | None = None):
        P.append({"part": part, "loc": loc, "rot": rot, "scale": scale, "interior": interior})

    # Cantilevered pad jutting from a stepped red-sandstone canyon wall + rock-cut portal collar
    add("mn_cantilever_pad_12m", (-2.0, -8.0, 0.0), interior=False)
    add("mn_cliff_portal_collar_8m", (-2.0, 0.0, 0.0), interior=False)

    # Distinct Kharis Canyon silhouette: twin terraced ore hopper + long conveyor trestle on RIGHT,
    # heavy battered retaining walls & towering stepped sandstone canyon cliffs on LEFT & ABOVE!
    add("mn_cliff_retaining_wall_4m", (-8.0, -1.2, 0.0), rot=(0, 0, 8), interior=False)
    add("mn_cliff_retaining_wall_4m", (-12.0, -2.0, 0.0), rot=(0, 0, 18), interior=False)
    add("mn_cliff_vent_exhaust_4m", (-8.2, -0.6, 3.6), rot=(0, 0, 8), interior=False)
    add("mn_rock_outcrop_skirt_8m", (-16.5, -1.4, 0.0), rot=(0, 0, 20), interior=False)
    add("mn_rock_outcrop_skirt_8m", (-10.5, 0.4, 6.0), rot=(0, 0, 10), interior=False)
    add("mn_rock_outcrop_skirt_8m", (-2.0, 1.4, 7.2), interior=False)

    add("mn_cliff_retaining_wall_4m", (4.0, -0.8, 0.0), interior=False)
    add("mn_cliff_retaining_wall_4m", (8.2, -1.8, -1.8), rot=(0, 0, -8), interior=False)
    add("mn_cliff_retaining_wall_4m", (12.2, -2.4, -1.8), rot=(0, 0, -8), interior=False)
    add("mn_cliff_ore_hopper_8m", (10.0, -1.2, 0.0), rot=(0, 0, -8), interior=False)
    add("mn_conveyor_trestle_8m", (8.4, -4.0, 2.5), rot=(0, 8, -12), interior=False)
    add("mn_cliff_winch_crane", (15.5, -3.2, 0.0), rot=(0, 0, 22), interior=False)
    add("mn_cliff_vent_exhaust_4m", (4.2, -0.4, 3.6), interior=False)
    add("mn_rock_outcrop_skirt_8m", (18.0, -0.5, 0.0), rot=(0, 0, -16), interior=False)
    add("mn_rock_outcrop_skirt_8m", (16.5, 0.8, 7.2), rot=(0, 0, -14), interior=False)
    add("mn_rock_outcrop_skirt_8m", (8.0, 0.8, 6.2), rot=(0, 0, -6), interior=False)

    # Dusty canyon staging props on apron & pad edge
    add("mn_explosive_crate_stack", (-6.2, -5.2, 0.0), rot=(0, 0, 25), interior=False)
    add("mn_cable_spool_rack", (2.6, -4.8, 0.0), rot=(0, 0, -30), interior=False)
    add("mn_worklight_tripod", (2.2, -2.8, 0.0), rot=(0, 0, 38), interior=False)
    add("mn_ore_cart_loaded", (9.8, -3.2, 0.0), rot=(0, 0, -8), interior=False)
    add("mn_vent_blower_skid", (-6.4, -2.8, 0.0), rot=(0, 0, -15), interior=False)

    # Connected cool shadowed subterranean tunnel interior visible through the canyon portal!
    add("mn_tunnel_blast_door_4m", (-2.0, 4.0, 0.0), interior=True)
    add("mn_tunnel_straight_4m", (-2.0, 8.0, 0.0), interior=True)
    add("mn_tunnel_deadend_vein_4m", (-2.0, 12.0, 0.0), interior=True)
    return P


def _hale_glacier_recipe() -> list[dict[str, Any]]:
    """Hale Glacial Ice-Cave Bunker (Arctic Snow/Ice, Wealth 0.40) — frosted exterior + warm interior glow."""
    P: list[dict[str, Any]] = []

    def add(part: str, loc, rot=(0, 0, 0), scale=(1, 1, 1), interior: bool | None = None):
        P.append({"part": part, "loc": loc, "rot": rot, "scale": scale, "interior": interior})

    # Fortified symmetrical polar bunker carved straight into a frozen glacial cliff wall
    add("mn_cantilever_pad_12m", (0.0, -8.0, 0.0), interior=False)
    add("mn_cliff_portal_collar_8m", (0.0, 0.0, 0.0), interior=False)

    # Symmetrical twin armored thermal exhaust fans & heavy concrete frost-buttresses flanking portal
    add("mn_cliff_retaining_wall_4m", (-6.0, -1.0, 0.0), interior=False)
    add("mn_cliff_retaining_wall_4m", (6.0, -1.0, 0.0), interior=False)
    add("mn_cliff_vent_exhaust_4m", (-6.0, -0.6, 3.6), interior=False)
    add("mn_cliff_vent_exhaust_4m", (6.0, -0.6, 3.6), interior=False)

    # Elevated cliffside control overlook perched directly on the frosted cliff face with glowing windows facing out!
    add("mn_control_bay_window_4m", (-10.2, -1.6, 3.6), rot=(0, 0, 102), interior=False)
    add("mn_cliff_retaining_wall_4m", (-10.2, -1.5, 0.0), rot=(0, 0, 12), interior=False)
    add("mn_cliff_retaining_wall_4m", (9.8, -2.0, -1.8), rot=(0, 0, -15), interior=False)
    add("mn_cliff_retaining_wall_4m", (13.6, -3.0, -1.8), rot=(0, 0, -15), interior=False)

    # Heavy arctic hoist crane on left ice-shelf, covered ore hopper & conveyor on right
    add("mn_cliff_winch_crane", (-9.4, -4.4, 0.0), rot=(0, 0, -24), interior=False)
    add("mn_cliff_ore_hopper_8m", (11.5, -1.8, 0.0), rot=(0, 0, -15), interior=False)
    add("mn_conveyor_trestle_8m", (10.4, -4.3, 2.2), rot=(0, 5, -18), interior=False)

    # Frosted dark-slate glacial cliff outcrops enveloping the bunker
    add("mn_rock_outcrop_skirt_8m", (-16.0, -1.0, 0.0), rot=(0, 0, 16), interior=False)
    add("mn_rock_outcrop_skirt_8m", (17.8, -1.0, 0.0), rot=(0, 0, -16), interior=False)
    add("mn_rock_outcrop_skirt_8m", (16.5, 0.8, 7.2), rot=(0, 0, -14), interior=False)
    add("mn_rock_outcrop_skirt_8m", (-8.5, 0.8, 6.8), rot=(0, 0, 6), interior=False)
    add("mn_rock_outcrop_skirt_8m", (8.5, 0.8, 6.8), rot=(0, 0, -6), interior=False)
    add("mn_rock_outcrop_skirt_8m", (0.0, 1.4, 7.2), interior=False)

    # Exterior frost-dusted gear + warm worklights
    add("mn_worklight_tripod", (-4.4, -3.0, 0.0), rot=(0, 0, -40), interior=False)
    add("mn_worklight_tripod", (4.4, -3.0, 0.0), rot=(0, 0, 40), interior=False)
    add("mn_explosive_crate_stack", (4.5, -6.0, 0.0), rot=(0, 0, -14), interior=False)
    add("mn_cable_spool_rack", (-4.6, -5.8, 0.0), rot=(0, 0, 28), interior=False)
    add("mn_ore_cart_loaded", (0.0, -1.2, 0.0), rot=(0, 0, 0), interior=False)

    # Connected heated subterranean tunnel interior radiating warm amber light onto the ice!
    add("mn_tunnel_blast_door_4m", (0.0, 4.0, 0.0), interior=True)
    add("mn_tunnel_straight_4m", (0.0, 8.0, 0.0), interior=True)
    add("mn_tunnel_deadend_vein_4m", (0.0, 12.0, 0.0), interior=True)
    return P


MINE_LOCATIONS: dict[str, dict[str, Any]] = {
    "cinder_deepcore": {
        "biome": "cinder",
        "display_name": "Cinder Deep-Core Basalt Mine (Volcanic, Wealth 0.30)",
        "recipe": _cinder_deepcore_recipe,
    },
    "kharis_canyon": {
        "biome": "kharis",
        "display_name": "Kharis Canyon Cliff-Cut Base (Arid Red Sandstone, Wealth 0.25)",
        "recipe": _kharis_canyon_recipe,
    },
    "hale_glacier": {
        "biome": "hale",
        "display_name": "Hale Glacial Ice-Cave Bunker (Arctic Snow/Ice, Wealth 0.40)",
        "recipe": _hale_glacier_recipe,
    },
}


def compose_mine_location(
    scene: bpy.types.Scene,
    cache: MineComponentCache,
    location_id: str,
    include_backdrop: bool = True,
) -> tuple[bpy.types.Collection, dict[str, Any]]:
    """Assembles a complete planet cliff-embedded mine location in a dedicated collection."""
    spec = MINE_LOCATIONS[location_id]
    biome = spec["biome"]
    col = bpy.data.collections.new(f"Mine_{location_id}")
    scene.collection.children.link(col)

    recipe = spec["recipe"]()
    part_counts: dict[str, int] = {}
    total_tris = 0

    for idx, item in enumerate(recipe):
        pname = item["part"]
        cache.place(
            col, pname,
            loc=item["loc"],
            rot_deg=item.get("rot", (0, 0, 0)),
            scale=item.get("scale", (1, 1, 1)),
            biome=biome,
            interior=item.get("interior", None),
            label=f"{location_id}_{idx:03d}_{pname}",
        )
        part_counts[pname] = part_counts.get(pname, 0) + 1
        total_tris += cache.tris[pname]

    if include_backdrop:
        build_planetary_backdrop(col, biome=biome, include_mountain_cap=True)

    stats = {
        "location_id": location_id,
        "biome": biome,
        "display_name": spec["display_name"],
        "instances": len(recipe),
        "unique_parts_used": len(part_counts),
        "total_instanced_tris": total_tris,
        "part_counts": dict(sorted(part_counts.items())),
    }
    print(
        f"[mine_composer] Built '{location_id}' ({biome}): "
        f"{stats['instances']} instances, {stats['unique_parts_used']}/30 unique parts, "
        f"{total_tris:,} instanced tris"
    )
    return col, stats
