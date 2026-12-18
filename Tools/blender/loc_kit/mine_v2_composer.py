"""Multi-Biome Monumental Deep-Core Mega-Mine & Plasma-Bore Composer (`mine_v2`).

Composes 3 radically different monumental high-concept sci-fi deep-core excavation complexes
from the EXACT SAME 28 high-poly Tier-1 components (`mine_v2_components.py`) using Blender
mesh instancing + object-level biome PBR material overrides:

  1. `cinder` — Cinder Deep-Core Plasma Excavation Complex (Volcanic Ash & Magma Chasm)
  2. `kharis` — Kharis Red-Sandstone Mega-Canyon Excavation (Arid Sun-Baked Canyon Gorge)
  3. `hale`   — Hale Glacial Ice-Core Deep-Bore Complex (Arctic Frost & Ice-Cyan Bore)

100% Physically Navigable Path (watertight >= 0.45 m shells, zero sky leaks!):
  24m Cantilevered Landing Pad (PAD 01 + 32m Ore-Hauler + EVA Crew)
    -> 16m Cantilevered Mega-Deck Apron
    -> Colossal 16m x 14m Rock-Cut Titanium Blast Portal
    -> High-Concept Titanium-Ribbed Pressurized Excavation Tunnels & 8m Hub
    -> Open Octagonal Blast Bulkhead
    -> Soaring 16m-Tall Vaulted Plasma-Bore Mega-Cavern
       (Plasma-Bore Laser Array + Deep 18m Glowing Vertical Bore Shaft + 16m Gantry Cranes
        + Multi-Tier Sky-Catwalks & Stair/Lift Towers + Panoramic Cantilevered Control Bridge!)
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

from loc_kit import mine_v2_components as mc  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402


# ---------------------------------------------------------------------------
# Component Mesh Cache (Builds each of the 28 high-poly meshes ONCE!)
# ---------------------------------------------------------------------------
class MineV2ComponentCache:
    """Builds and caches all 28 monumental mine_v2 meshes for zero-duplication instancing."""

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
        for o in (obj, col_obj):
            if o is not None:
                for col in list(o.users_collection):
                    col.objects.unlink(o)
                bpy.data.objects.remove(o)
        return mesh

    @staticmethod
    def _semantic_slot(mat_name: str) -> str | None:
        for slot in mc.MN2_SLOTS:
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

        use_int = mc.MN2_COMPONENTS[comp_name]["interior"] if interior is None else interior
        for idx, slot_obj in enumerate(obj.material_slots):
            base_mat = mesh.materials[idx] if idx < len(mesh.materials) else None
            if base_mat is None:
                continue
            sem = self._semantic_slot(base_mat.name)
            if sem is None:
                continue
            target_mat = mc.get_mn2_material(sem, biome=biome, interior=use_int)
            slot_obj.link = "OBJECT"
            slot_obj.material = target_mat
        return obj


# ---------------------------------------------------------------------------
# Real Sculpted Hero Ship Loader (192,772-tri Ironclad Heavy Mining Ship!)
# ---------------------------------------------------------------------------
IRONCLAD_MINER_GLB = os.path.join(
    mc.PROJECT, "SourceAssets", "generated", "ship_ironclad", "ironclad_miner.glb"
)
IRONCLAD_HAULER_GLB = os.path.join(
    mc.PROJECT, "SourceAssets", "generated", "ship_ironclad", "ironclad_hauler.glb"
)


def import_hero_ironclad_ship(
    collection: bpy.types.Collection,
    loc: tuple[float, float, float],
    rot_deg: tuple[float, float, float] = (0.0, 0.0, -148.0),
    scale: float = 1.0,
    prefer_miner: bool = True,
) -> list[bpy.types.Object]:
    """Imports our REAL 192.8k-tri sculpted `ironclad_miner.glb` (or hauler) onto the cantilevered deck!

    Zero blocky placeholder ships — true AAA sculpted industrial spacecraft for monumental scale contrast!
    """
    candidates = [IRONCLAD_MINER_GLB, IRONCLAD_HAULER_GLB] if prefer_miner else [IRONCLAD_HAULER_GLB, IRONCLAD_MINER_GLB]
    glb_path = next((p for p in candidates if os.path.exists(p)), None)
    if glb_path is None:
        print(f"[mine_v2_composer] Warning: hero ship GLB not found in {candidates}; skipping ship import.", flush=True)
        return []

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    imported = [o for o in bpy.data.objects if o not in before]
    if not imported:
        return []

    # Parent all top-level imported objects to a clean placement root empty
    root = bpy.data.objects.new(f"HeroShip_{os.path.basename(glb_path)}", None)
    root.location = Vector(loc)
    root.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    root.scale = Vector((scale, scale, scale))
    collection.objects.link(root)

    for obj in imported:
        for col in list(obj.users_collection):
            if col != collection:
                col.objects.unlink(obj)
        if obj.name not in collection.objects:
            collection.objects.link(obj)
        if obj.parent is None:
            obj.parent = root

    # Auto-snap ship landing gear flush onto Z = loc[2] so it NEVER floats or sinks!
    bpy.context.view_layer.update()
    min_z = 1e9
    for obj in imported:
        if obj.type == "MESH" and obj.data and len(obj.data.vertices) > 0:
            mw = obj.matrix_world
            for corner in obj.bound_box:
                wz = (mw @ Vector(corner)).z
                if wz < min_z:
                    min_z = wz
    if min_z < 1e8:
        root.location.z += (loc[2] - min_z)
        bpy.context.view_layer.update()

    print(
        f"[mine_v2_composer] Imported sculpted hero ship '{os.path.basename(glb_path)}' "
        f"({len(imported)} objects) at {tuple(round(v, 2) for v in root.location)}",
        flush=True,
    )
    return [root, *imported]


# ---------------------------------------------------------------------------
# Monumental Planetary Canyon Abyss & Towering Mountain Backdrop (320m+ Scale!)
# ---------------------------------------------------------------------------
def build_canyon_abyss_backdrop(
    collection: bpy.types.Collection,
    biome: str = "cinder",
    include_exterior_cliffs: bool = True,
) -> list[bpy.types.Object]:
    """Builds colossal 350m planetary volcanic/sandstone/glacial canyon chasm & towering 70m cliff massif.

    Strictly clears the entire subterranean complex bounding volume (`X in [-13, +13], Y in [4, 76], Z in [-22, 18.5]`)
    so ZERO terrain triangles ever clip into the tunnels, Control Bridge, or 16m Plasma-Bore Cavern!
    """
    objs: list[bpy.types.Object] = []
    rock_mat = mc.get_mn2_material("mn2_cliff_rock", biome=biome, interior=False)

    # 1. Colossal 360m-Wide Planetary Canyon / Abyss Floor far below the cantilevered mega-deck (Z ~ -28 m!)
    if include_exterior_cliffs:
        bm = bmesh.new()
        nx, ny = 72, 54
        xs = np.linspace(-210.0, 210.0, nx + 1)
        ys = np.linspace(-220.0, 18.0, ny + 1)
        verts = [[None] * (ny + 1) for _ in range(nx + 1)]
        pts = []
        for ix in range(nx + 1):
            for iy in range(ny + 1):
                x, y = float(xs[ix]), float(ys[iy])
                chasm_z = -27.5 if biome == "cinder" else (-24.5 if biome == "kharis" else -23.0)
                # Soaring distant canyon walls flanking left & right (|X| > 82 m) for epic 350m scale!
                canyon_rise = max(0.0, (abs(x) - 76.0) * 0.72) ** 1.16
                far_ridge = max(0.0, (-135.0 - y) * 0.68) ** 1.15
                pts.append((x, y, chasm_z + canyon_rise + far_ridge))
        disp = mc.eval_rock_noise(np.array(pts, dtype=np.float64), seed=811 + (hash(biome) % 97), scale=0.032)
        k = 0
        for ix in range(nx + 1):
            for iy in range(ny + 1):
                x, y, z = pts[k]
                z += float(disp[k]) * (6.5 if abs(x) > 65.0 or y < -115.0 else 1.8)
                if abs(x) < 62.0 and y > -75.0:
                    z = min(z, -21.0)
                verts[ix][iy] = bm.verts.new(Vector((x, y, z)))
                k += 1
        for ix in range(nx):
            for iy in range(ny):
                bm.faces.new([verts[ix][iy], verts[ix + 1][iy], verts[ix + 1][iy + 1], verts[ix][iy + 1]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"MN2_CanyonFloor_{biome}")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(rock_mat)
        mesh.shade_smooth()
        obj = bpy.data.objects.new(mesh.name, mesh)
        collection.objects.link(obj)
        objs.append(obj)

        # 2. Biome-Specific Abyss Floor Drama: Glowing Magma River (Cinder) / Glacial Ice Crevasse (Hale)
        if biome == "cinder":
            lava_mat = bpy.data.materials.get("MN2_cinder_abyss_magma")
            if lava_mat is None:
                lava_mat = bpy.data.materials.new("MN2_cinder_abyss_magma")
            lava_mat.use_nodes = True
            nt = lava_mat.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            bsdf.inputs["Base Color"].default_value = (0.025, 0.022, 0.025, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.88
            tc = nt.nodes.new("ShaderNodeTexCoord")
            n_mag = nt.nodes.new("ShaderNodeTexNoise")
            n_mag.inputs["Scale"].default_value = 0.055
            n_mag.inputs["Detail"].default_value = 7.0
            n_mag.inputs["Distortion"].default_value = 1.8
            nt.links.new(tc.outputs["Object"], n_mag.inputs["Vector"])

            rc = nt.nodes.new("ShaderNodeValToRGB")
            rc.color_ramp.elements[0].position = 0.44
            rc.color_ramp.elements[0].color = (0.015, 0.010, 0.010, 1.0)
            e1 = rc.color_ramp.elements.new(0.495)
            e1.color = (1.0, 0.20, 0.01, 1.0)
            e2 = rc.color_ramp.elements.new(0.515)
            e2.color = (1.0, 0.54, 0.06, 1.0)
            rc.color_ramp.elements[1].position = 0.57
            rc.color_ramp.elements[1].color = (0.015, 0.010, 0.010, 1.0)
            nt.links.new(n_mag.outputs["Fac"], rc.inputs["Fac"])

            rs = nt.nodes.new("ShaderNodeValToRGB")
            rs.color_ramp.elements[0].position = 0.45
            rs.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
            es = rs.color_ramp.elements.new(0.51)
            es.color = (1.0, 1.0, 1.0, 1.0)
            rs.color_ramp.elements[1].position = 0.56
            rs.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
            nt.links.new(n_mag.outputs["Fac"], rs.inputs["Fac"])

            mul = nt.nodes.new("ShaderNodeMath")
            mul.operation = "MULTIPLY"
            mul.inputs[1].default_value = 8.5
            nt.links.new(rs.outputs["Color"], mul.inputs[0])
            nt.links.new(rc.outputs["Color"], bsdf.inputs["Emission Color"])
            nt.links.new(mul.outputs["Value"], bsdf.inputs["Emission Strength"])
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

            bm_l = bmesh.new()
            bmesh.ops.create_grid(bm_l, x_segments=40, y_segments=28, size=110.0)
            for v in bm_l.verts:
                v.co.x *= 1.85
                v.co.y = v.co.y * 0.95 - 72.0
                v.co.z = -25.6 + 0.5 * math.sin(v.co.x * 0.07 + v.co.y * 0.09)
            ml = bpy.data.meshes.new("MN2_CinderAbyssMagma")
            bm_l.to_mesh(ml)
            bm_l.free()
            ml.materials.append(lava_mat)
            ol = bpy.data.objects.new(ml.name, ml)
            collection.objects.link(ol)
            objs.append(ol)
        elif biome == "hale":
            ice_mat = pbr.get_layered_material(
                "MN2_hale_glacier_abyss", "cliff_rock",
                tint=(0.66, 0.84, 0.98), climate="arctic", climate_amount=0.88,
                wealth=0.6, wear=0.2, uv_scale=0.10, triplanar=True, rough_bias=-0.16,
            )
            bm_i = bmesh.new()
            bmesh.ops.create_grid(bm_i, x_segments=28, y_segments=24, size=110.0)
            for v in bm_i.verts:
                v.co.x *= 1.8
                v.co.y = v.co.y * 0.95 - 72.0
                v.co.z = -22.6
            mi = bpy.data.meshes.new("MN2_HaleGlacierFloor")
            bm_i.to_mesh(mi)
            bm_i.free()
            mi.materials.append(ice_mat)
            oi = bpy.data.objects.new(mi.name, mi)
            collection.objects.link(oi)
            objs.append(oi)

        # 3. Towering 85m Sculpted Mountain Cliff Massif spanning 360m wide above the Megastructure!
        bm_m = bmesh.new()
        nx_m, ny_m = 64, 28
        xs_m = np.linspace(-190.0, 190.0, nx_m + 1)
        ys_m = np.linspace(1.5, 130.0, ny_m + 1)
        vm = [[None] * (ny_m + 1) for _ in range(nx_m + 1)]
        m_pts = []
        for ix in range(nx_m + 1):
            for iy in range(ny_m + 1):
                x, y = float(xs_m[ix]), float(ys_m[iy])
                fy = max(0.0, (y - 1.5) / 128.5)
                ridge = 24.0 + 62.0 * (fy ** 0.56)
                peak = 0.74 + 0.36 * math.cos((x / 190.0) * math.pi * 0.48) + 0.18 * math.sin(x * 0.045)
                z = ridge * peak
                if y < 6.0:
                    z = max(16.5, z * 0.78)
                m_pts.append((x, y, z))
        mdisp = mc.eval_rock_noise(np.array(m_pts, dtype=np.float64), seed=853 + (hash(biome) % 73), scale=0.042)
        k = 0
        for ix in range(nx_m + 1):
            for iy in range(ny_m + 1):
                x, y, z = m_pts[k]
                min_z = 20.5 if (-16.0 < x < 16.0 and y > 8.0) else 16.0
                z = max(min_z, z + float(mdisp[k]) * 8.2)
                vm[ix][iy] = bm_m.verts.new(Vector((x, y, z)))
                k += 1
        for ix in range(nx_m):
            for iy in range(ny_m):
                bm_m.faces.new([vm[ix][iy], vm[ix + 1][iy], vm[ix + 1][iy + 1], vm[ix][iy + 1]])
        bmesh.ops.recalc_face_normals(bm_m, faces=bm_m.faces)
        mm = bpy.data.meshes.new(f"MN2_MountainMassif_{biome}")
        bm_m.to_mesh(mm)
        bm_m.free()
        mm.materials.append(rock_mat)
        mm.shade_smooth()
        om = bpy.data.objects.new(mm.name, mm)
        collection.objects.link(om)
        objs.append(om)

        # Colossal Left & Right Flanking Cliff Walls spanning out to ±185m!
        for side_s in (-1.0, 1.0):
            bs = mc.MineV2Builder(f"_mn2_farcliff_{biome}_{'L' if side_s < 0 else 'R'}")
            x0 = -185.0 if side_s < 0 else 64.0
            x1 = -64.0 if side_s < 0 else 185.0
            bs.add_sculpted_rock_slab(
                x0, x1, -18.0, 20.0, -28.0, 68.0,
                nx=26, ny=5, nz=28, disp_front=9.5, seed=877 if side_s < 0 else 883,
                scale=0.055, mat="mn2_cliff_rock", feather_edges=False,
            )
            os_obj, _ = bs.finish(biome=biome, interior=False)
            for c in list(os_obj.users_collection):
                c.objects.unlink(os_obj)
            collection.objects.link(os_obj)
            objs.append(os_obj)

    # 4. Watertight Cavern Subfloor Aprons & South/North Cavern Sealing Slabs (ZERO sky leaks inside!)
    b_seal = mc.MineV2Builder(f"_mn2_cavern_seal_{biome}")
    # South cavern floor apron (Y = 36..45.5, X in [-10.5, +10.5]) & North apron (Y = 61.5..72.5)
    b_seal.add_box((0.0, 40.75, -0.55), (21.0, 9.6, 1.10), mat="mn2_concrete_monolith", bucket="chunky")
    b_seal.add_box((0.0, 67.0, -0.55), (21.0, 11.2, 1.10), mat="mn2_concrete_monolith", bucket="chunky")
    # East & West cavern perimeter deck strips alongside the 16m Bore Shaft Collar (|X| = 8..10.5, Y = 45..62)
    for sx in (-9.2, 9.2):
        b_seal.add_box((sx, 53.5, -0.55), (2.8, 17.5, 1.10), mat="mn2_titanium_dark", bucket="chunky")
    # Recessed grated central runway leading straight from Inner Blast Door (Y=36) to Bore Collar Rim (Y=46)!
    b_seal.add_box((0.0, 41.0, -0.01), (3.4, 9.5, 0.05), mat="mn2_grate_recessed", bucket="frame")
    for sx in (-1.95, 1.95):
        b_seal.add_box((sx, 41.0, 0.02), (0.12, 9.2, 0.04), mat="mn2_emissive_cyan", bucket="raw")
    # South upper cavern rock bulkhead above the tunnel mouth (Y = 36.0, Z = 4.2..17.6m, X in [-10.2, +10.2])
    b_seal.add_sculpted_rock_slab(-10.2, 10.2, 34.8, 36.6, 4.15, 17.6, nx=20, ny=3, nz=16, disp_front=0.65, seed=607, scale=0.22, mat="mn2_cavern_rock", feather_edges=False)
    # East Control Bridge Rear Access Landing Deck at Z = 6.8m (X in [+9.6, +12.2], Y in [40.0, 49.0]) + Watertight Rock Niche!
    b_seal.add_box((10.6, 44.5, 6.45), (3.2, 9.2, 0.70), mat="mn2_titanium_dark", bucket="chunky")
    b_seal.add_box((10.6, 44.5, 10.90), (3.4, 9.4, 0.72), mat="mn2_titanium_dark", bucket="chunky")
    b_seal.add_sculpted_rock_slab(11.6, 13.6, 39.2, 49.8, 0.0, 17.5, nx=4, ny=12, nz=16, disp_front=0.45, seed=619, scale=0.25, mat="mn2_cavern_rock")
    # Solid rock backing sealing West & East Junction Side Bays (X = ±8.2, Y in [21, 27])
    b_seal.add_sculpted_rock_slab(-9.6, -7.8, 21.0, 27.0, -0.5, 5.2, nx=3, ny=8, nz=8, disp_front=0.35, seed=631, scale=0.40, mat="mn2_cavern_rock")
    b_seal.add_sculpted_rock_slab(7.8, 9.6, 21.0, 27.0, -0.5, 5.2, nx=3, ny=8, nz=8, disp_front=0.35, seed=641, scale=0.40, mat="mn2_cavern_rock")

    oseal, _ = b_seal.finish(biome=biome, interior=True)
    for c in list(oseal.users_collection):
        c.objects.unlink(oseal)
    collection.objects.link(oseal)
    objs.append(oseal)

    return objs


# ---------------------------------------------------------------------------
# Declarative Placement Recipe for the Monumental Deep-Core Mega-Mine Complex
# ---------------------------------------------------------------------------
def build_megamine_recipe(biome: str = "cinder") -> list[dict[str, Any]]:
    """Returns the full declarative layout of our monumental cliff-embedded & subterranean mega-mine."""
    P: list[dict[str, Any]] = []

    def add(part: str, loc, rot=(0, 0, 0), scale=(1, 1, 1), interior: bool | None = None):
        P.append({"part": part, "loc": loc, "rot": rot, "scale": scale, "interior": interior})

    # =========================================================================
    # A. MONUMENTAL 300m-SCALE CLIFF-EMBEDDED MULTI-TIER MEGASTRUCTURE
    # =========================================================================
    # 1. Colossal 32.4m Cantilevered Heavy-Freighter Landing Mega-Pad (holds real 192.8k-tri Ironclad Miner!)
    add("mn2_cliff_scifi_pad_24m", (0.0, -30.0, 0.0), scale=(1.35, 1.35, 1.0), interior=False)
    # 2. Massive 16m Cantilevered Flight Apron bridging pad (Y=-13.8) seamlessly to cliff portal (Y=+2)!
    add("mn2_cantilever_mega_deck_16m", (0.0, -6.0, 0.0), interior=False)
    # 3. High-Poly Heavy Ore-Transfer Loading Gantry arching beside the docked Ironclad Mining Ship!
    add("mn2_hauler_scale_silhouette", (12.8, -22.5, 0.0), rot=(0, 0, -14), interior=False)
    # 4. Towering 16m x 14m Rock-Cut Titanium Blast Portal with overhead Command Visor!
    add("mn2_cliff_mega_portal_16m", (0.0, 4.0, 0.0), interior=False)

    # 5. Secondary Multi-Tier Cliffside Industrial Decks & Brutalist Retention Megawalls (X = -65..+65, Z = -8..+26m!)
    # Lower Left Cantilevered Ore-Staging Platform (Z = -7.5m)
    add("mn2_cantilever_mega_deck_16m", (-32.0, -12.0, -7.5), rot=(0, 0, 14), interior=False)
    add("mn2_hauler_scale_silhouette", (-37.5, -13.5, -7.5), rot=(0, 0, 165), interior=False)
    add("mn2_ore_hopper_silo_8m", (-27.0, -9.5, -7.5), rot=(0, 0, 18), interior=False)
    # Upper Right Cliffside Deep-Core Refinery Overlook Deck (Z = +12.0m)
    add("mn2_cantilever_mega_deck_16m", (34.0, -2.5, 12.0), rot=(0, 0, -16), interior=False)
    add("mn2_control_bridge_overlook_8m", (34.0, -10.5, 12.0), rot=(0, 0, 74), interior=False)
    add("mn2_ore_hopper_silo_8m", (42.5, -4.5, 12.0), rot=(0, 0, -24), interior=False)
    add("mn2_ore_hopper_silo_8m", (48.0, -6.5, 12.0), rot=(0, 0, -24), scale=(1.15, 1.15, 1.35), interior=False)
    # Upper Left Cliffside Extractor Tower & Silo Battery (Z = +14.0m)
    add("mn2_cliff_buttress_wall_8m", (-24.0, 4.0, 13.5), rot=(0, 0, 12), interior=False)
    add("mn2_cliff_buttress_wall_8m", (-32.0, 2.0, 13.5), rot=(0, 0, 16), interior=False)
    add("mn2_ore_hopper_silo_8m", (-28.5, 0.5, 13.5), rot=(0, 0, 14), scale=(1.2, 1.2, 1.4), interior=False)

    # Main Tier Towering Cliff Retention Buttresses spanning X = -54..+54m!
    for bx, by, bz, brot in (
        (-12.5, 3.2, 0.0, 8),   (-20.2, 1.8, 0.0, 14),  (-28.0, -0.4, -3.5, 18),
        (-44.0, -4.2, -5.0, 22), (-52.0, -6.8, -6.0, 26),
        (12.5, 3.2, 0.0, -8),   (20.2, 1.8, 0.0, -14),  (28.0, -0.4, -1.8, -18),
        (44.0, -4.5, -2.5, -22), (52.0, -7.2, -4.0, -26),
        (14.0, 4.8, 13.8, -8),   (22.0, 3.2, 13.8, -14),
    ):
        add("mn2_cliff_buttress_wall_8m", (bx, by, bz), rot=(0, 0, brot), interior=False)

    # 6. Staggered Asymmetric Geothermal Heat-Rejection Radiator Wings cantilevered off the cliffs!
    add("mn2_cliff_heat_radiator_12m", (-15.5, 1.8, 6.2), rot=(0, 0, 10), interior=False)
    add("mn2_cliff_heat_radiator_12m", (-44.0, -4.5, 6.5), rot=(0, 0, 22), scale=(1.2, 1.2, 1.2), interior=False)
    add("mn2_cliff_heat_radiator_12m", (21.8, 0.2, 6.8), rot=(0, 0, -14), interior=False)
    add("mn2_cliff_heat_radiator_12m", (46.0, -5.5, 2.2), rot=(0, 0, -24), scale=(1.25, 1.25, 1.25), interior=False)
    add("mn2_cliff_heat_radiator_12m", (-18.0, 3.8, 22.0), rot=(0, 0, 10), interior=False)

    # 7. Sweeping Multi-Altitude Mag-Rail Ore-Haulage Viaducts bridging across the massive rocky canyon!
    # Right lower canyon ore-line plunging cleanly into right cliff
    add("mn2_magrail_ore_tube_12m", (16.5, -7.0, -1.2), rot=(0, 0, -18), interior=False)
    add("mn2_magrail_ore_tube_12m", (27.9, -10.7, -1.2), rot=(0, 0, -18), interior=False)
    add("mn2_magrail_ore_tube_12m", (39.3, -14.4, -1.2), rot=(0, 0, -18), interior=False)
    add("mn2_magrail_ore_tube_12m", (50.7, -18.1, -1.2), rot=(0, 0, -18), interior=False)
    # Left high canyon ore-transfer viaduct plunging cleanly into left cliff buttress!
    add("mn2_magrail_ore_tube_12m", (-21.0, -4.0, 2.6), rot=(0, 0, 30), interior=False)
    add("mn2_magrail_ore_tube_12m", (-31.4, -10.0, 2.6), rot=(0, 0, 30), interior=False)
    add("mn2_magrail_ore_tube_12m", (-41.8, -16.0, 2.6), rot=(0, 0, 30), interior=False)
    add("mn2_magrail_ore_tube_12m", (-52.2, -22.0, 2.6), rot=(0, 0, 30), interior=False)

    # 8. Monumental Silos & Flight-Deck Industrial Equipment (zero blocky robots!)
    add("mn2_ore_hopper_silo_8m", (14.2, -1.8, 0.0), rot=(0, 0, -18), interior=False)
    add("mn2_ore_hopper_silo_8m", (-14.2, -2.0, 0.0), rot=(0, 0, 14), interior=False)
    add("mn2_mag_ore_capsule", (-5.4, -7.2, 0.0), rot=(0, 0, 88), interior=False)
    add("mn2_cryo_coolant_manifold", (5.8, -5.2, 0.0), rot=(0, 0, 90), interior=False)
    add("mn2_cryo_coolant_manifold", (-12.5, -24.5, 0.0), rot=(0, 0, 15), interior=False)
    add("mn2_armored_cargo_pallet", (-5.6, -12.4, 0.0), rot=(0, 0, 18), interior=False)
    add("mn2_armored_cargo_pallet", (5.6, -10.8, 0.0), rot=(0, 0, -24), interior=False)
    add("mn2_laser_cutter_drone", (5.4, -1.8, 0.0), rot=(0, 0, -135), interior=False)

    # 9. Sculpted High-Poly Cliff Rock Massifs framing the 300m canyon skyline (varied scales to break repetition!)
    add("mn2_cliff_rock_face_16m", (-58.0, -5.5, -2.0), rot=(0, 0, 26), scale=(1.5, 1.3, 1.8), interior=False)
    add("mn2_cliff_rock_face_16m", (58.0, -5.5, -2.0), rot=(0, 0, -26), scale=(1.5, 1.3, 1.8), interior=False)
    add("mn2_cliff_rock_face_16m", (-38.0, 4.5, 18.0), rot=(0, 0, 14), scale=(1.6, 1.2, 1.6), interior=False)
    add("mn2_cliff_rock_face_16m", (38.0, 4.5, 18.0), rot=(0, 0, -14), scale=(1.6, 1.2, 1.6), interior=False)
    add("mn2_cliff_rock_face_16m", (-12.0, 6.8, 16.5), rot=(0, 0, 6), scale=(1.3, 1.1, 1.5), interior=False)
    add("mn2_cliff_rock_face_16m", (14.0, 6.8, 17.5), rot=(0, 0, -6), scale=(1.3, 1.1, 1.5), interior=False)

    # =========================================================================
    # B. HIGH-CONCEPT TITANIUM-RIBBED PRESSURIZED EXCAVATION TUNNELS (Y = 8..36)
    # =========================================================================
    # Outer Octagonal Hydraulic Blast Bulkhead (connected seamlessly to Portal at Y = +8.0!)
    add("mn2_tunnel_blast_bulkhead_4m", (0.0, 10.0, 0.0), interior=True)
    # Twin High-Concept Titanium-Ribbed Pressurized Excavation Tunnel Bays (ZERO wood!)
    add("mn2_tunnel_titanium_arch_4m", (0.0, 14.0, 0.0), interior=True)
    add("mn2_tunnel_titanium_arch_4m", (0.0, 18.0, 0.0), interior=True)
    # Wide 8m Octagonal Subterranean Tunnel Junction Hub (Y = 20..28)
    add("mn2_tunnel_junction_8m", (0.0, 24.0, 0.0), interior=True)
    # West & East Side Alcoves branching off the 8m Hub!
    add("mn2_tunnel_titanium_arch_4m", (-6.0, 24.0, 0.0), rot=(0, 0, 90), interior=True)
    add("mn2_eva_rig_bay_4m", (-6.9, 24.0, 0.0), rot=(0, 0, 90), interior=True)
    add("mn2_tunnel_titanium_arch_4m", (6.0, 24.0, 0.0), rot=(0, 0, -90), interior=True)
    add("mn2_core_sample_analyzer", (5.8, 24.0, 0.0), rot=(0, 0, -90), interior=True)
    # Continuing North toward the Plasma-Bore Mega-Cavern
    add("mn2_tunnel_titanium_arch_4m", (0.0, 30.0, 0.0), interior=True)
    # Inner Octagonal Hydraulic Blast Bulkhead opening STRAIGHT into the blazing 16m Mega-Cavern!
    add("mn2_tunnel_blast_bulkhead_4m", (0.0, 34.0, 0.0), interior=True)

    # High-Concept Tunnel Tech Storytelling Props (central 2.4m walkpath 100% open!)
    add("mn2_seismic_beacon_tripod", (-1.45, 16.4, 0.0), rot=(0, 0, -18), interior=True)
    add("mn2_laser_cutter_drone", (1.02, 19.2, 0.0), rot=(0, 0, -135), interior=True)
    add("mn2_armored_cargo_pallet", (-1.52, 29.8, 0.0), rot=(0, 0, 90), interior=True)
    add("mn2_cryo_coolant_manifold", (2.6, 26.8, 0.0), rot=(0, 0, -45), interior=True)

    # =========================================================================
    # C. SOARING 16m-TALL VAULTED PLASMA-BORE MEGA-CAVERN (Y = 36..72, Z = -18..16.5)
    # =========================================================================
    # 1. Nine Soaring 16m-Wide x 16m-Tall Vaulted Titanium-and-Rock Mega-Rib Arches!
    for cy in (38.0, 42.0, 46.0, 50.0, 54.0, 58.0, 62.0, 66.0, 70.0):
        add("mn2_cavern_mega_rib_16m", (0.0, cy, 0.0), interior=True)

    # 2. 100% Watertight Sculpted Cavern Perimeter Rock Walls (with laser-stabilizer pylons & risers!)
    # West Wall (X = -9.6, facing +X):
    for wy in (40.0, 48.0, 56.0, 64.0, 70.0):
        add("mn2_cavern_rock_wall_8m", (-9.6, wy, 0.0), rot=(0, 0, 90), interior=True)
    # East Wall (X = +9.6, facing -X) — recessed cleanly behind Control Bridge at Y = 44.5!
    for wy in (39.0, 54.0, 62.0, 70.0):
        add("mn2_cavern_rock_wall_8m", (9.6, wy, 0.0), rot=(0, 0, -90), interior=True)
    # North Back Cavern Wall (Y = +72.0, facing -Y):
    for wx in (-6.0, 0.0, 6.0):
        add("mn2_cavern_rock_wall_8m", (wx, 72.0, 0.0), rot=(0, 0, 0), interior=True)
    # South Entry Flanking Rock Walls (Y = +36.0, facing +Y, leaving X in [-2.6, +2.6] open for tunnel!):
    add("mn2_cavern_rock_wall_8m", (-6.6, 36.0, 0.0), rot=(0, 0, 180), interior=True)
    add("mn2_cavern_rock_wall_8m", (6.6, 36.0, 0.0), rot=(0, 0, 180), interior=True)

    # 3. HERO CENTERPIECE: Circular Armored Bore Shaft Collar + Suspended Plasma-Bore Laser Emitter Array!
    add("mn2_bore_shaft_collar_16m", (0.0, 53.5, 0.0), interior=True)
    add("mn2_plasma_bore_emitter_rig", (0.0, 53.5, 0.0), interior=True)

    # 4. Colossal 16m-Span Overhead Extraction Gantry Cranes riding on Z = 12.2m vault rails!
    add("mn2_cavern_gantry_crane_16m", (0.0, 45.0, 12.2), interior=True)
    add("mn2_cavern_gantry_crane_16m", (0.0, 62.5, 12.2), rot=(0, 0, 180), interior=True)

    # 5. Multi-Tier Cantilevered Sky-Catwalks & Industrial Stair/Lift Towers!
    # West Stair Tower (Z=0 -> 3.6) + Mid-Tier West Sky-Catwalks (Z=3.6) + High West Overlook (Z=7.2)
    add("mn2_cavern_stair_tower_4m", (-7.4, 40.0, 0.0), interior=True)
    add("mn2_sky_catwalk_span_8m", (-7.4, 46.0, 3.6), rot=(0, 0, 90), interior=True)
    add("mn2_sky_catwalk_span_8m", (-7.4, 54.0, 3.6), rot=(0, 0, 90), interior=True)
    add("mn2_sky_catwalk_span_8m", (-7.4, 62.0, 3.6), rot=(0, 0, 90), interior=True)
    # West Stair Tower 2 climbing Z=3.6 -> 7.2
    add("mn2_cavern_stair_tower_4m", (-7.4, 66.5, 3.6), rot=(0, 0, 180), interior=True)
    add("mn2_sky_catwalk_span_8m", (-7.4, 54.0, 7.2), rot=(0, 0, 90), interior=True)

    # Dramatic High-Level Sky-Catwalk Bridge spanning straight across the 16m chasm behind the Plasma Bore!
    add("mn2_sky_catwalk_span_8m", (-4.0, 64.0, 7.2), interior=True)
    add("mn2_sky_catwalk_span_8m", (+4.0, 64.0, 7.2), interior=True)
    # Mid-level North Chasm-Crossing Sky-Catwalk at Z = 3.6
    add("mn2_sky_catwalk_span_8m", (-4.0, 65.5, 3.6), interior=True)
    add("mn2_sky_catwalk_span_8m", (+4.0, 65.5, 3.6), interior=True)

    # East Stair Tower 1 (Z=0 -> 3.6) + East Stair Tower 2 (Z=3.6 -> 6.8) + East Mid Sky-Catwalk
    add("mn2_cavern_stair_tower_4m", (7.4, 38.5, 0.0), interior=True)
    add("mn2_sky_catwalk_span_8m", (7.4, 54.5, 3.6), rot=(0, 0, 90), interior=True)
    add("mn2_sky_catwalk_span_8m", (7.4, 62.5, 3.6), rot=(0, 0, 90), interior=True)
    add("mn2_cavern_stair_tower_4m", (7.4, 49.8, 3.4), rot=(0, 0, 180), interior=True)

    # 6. SOARING CANTILEVERED PANORAMIC DEEP-CORE BORE OPERATIONS CONTROL BRIDGE (Z = 6.8m!)
    # Positioned at (+7.2, 44.5, 6.8) so interior deck (X=4.8..9.6) is 100% clear of the X=+9.5 mega-ribs!
    add("mn2_control_bridge_overlook_8m", (7.2, 44.5, 6.8), interior=True)
    # Furnished inside with curved multi-screen bore telemetry consoles & matte composite chairs!
    add("mn2_bore_console_bank", (5.95, 44.8, 6.8), rot=(0, 0, 18), interior=True)
    add("mn2_core_sample_analyzer", (8.10, 47.0, 6.8), rot=(0, 0, -25), interior=True)
    add("mn2_armored_cargo_pallet", (8.45, 41.6, 6.8), rot=(0, 0, 90), interior=True)

    # 7. Lower Cavern Deck High-Concept Mining Tech Props
    add("mn2_cryo_coolant_manifold", (-6.4, 45.2, 0.0), rot=(0, 0, 42), interior=True)
    add("mn2_cryo_coolant_manifold", (6.4, 58.2, 0.0), rot=(0, 0, -135), interior=True)
    add("mn2_mag_ore_capsule", (-6.2, 58.5, 0.0), rot=(0, 0, 90), interior=True)
    add("mn2_ore_hopper_silo_8m", (-5.8, 68.0, 0.0), rot=(0, 0, -20), interior=True)
    add("mn2_eva_rig_bay_4m", (8.1, 55.0, 0.0), rot=(0, 0, -90), interior=True)
    add("mn2_laser_cutter_drone", (-4.8, 41.2, 0.0), rot=(0, 0, -35), interior=True)
    add("mn2_seismic_beacon_tripod", (4.2, 43.2, 0.0), rot=(0, 0, 32), interior=True)
    add("mn2_armored_cargo_pallet", (5.8, 67.4, 0.0), rot=(0, 0, -18), interior=True)

    return P


def compose_megamine_complex(
    scene: bpy.types.Scene,
    cache: MineV2ComponentCache,
    biome: str = "cinder",
    include_exterior_cliffs: bool = True,
) -> tuple[bpy.types.Collection, dict[str, Any]]:
    """Instantiates the complete monumental deep-core mega-mine complex for a biome."""
    b = mc.MN2_BIOMES[biome]
    root = bpy.data.collections.new(f"MineV2_{biome}")
    scene.collection.children.link(root)

    recipe = build_megamine_recipe(biome)
    total_tris = 0
    counts: dict[str, int] = {}

    for idx, item in enumerate(recipe):
        pname = item["part"]
        cache.place(
            root, pname,
            loc=item["loc"],
            rot_deg=item.get("rot", (0, 0, 0)),
            scale=item.get("scale", (1, 1, 1)),
            biome=biome,
            interior=item.get("interior"),
            label=f"{biome}_{idx:03d}_{pname}",
        )
        total_tris += cache.tris[pname]
        counts[pname] = counts.get(pname, 0) + 1

    terrain_objs = build_canyon_abyss_backdrop(root, biome=biome, include_exterior_cliffs=include_exterior_cliffs)

    # Import our REAL 192,772-tri sculpted Ironclad Heavy Mining Ship (`ironclad_miner.glb`) onto the 32.4m pad!
    hero_ship_objs: list[bpy.types.Object] = []
    if include_exterior_cliffs:
        # Forward mining laser booms point toward (-X, -Y) facing the hero camera for jaw-dropping scale contrast!
        hero_ship_objs = import_hero_ironclad_ship(
            root, loc=(-1.2, -29.5, 0.0), rot_deg=(0.0, 0.0, 148.0), scale=0.88, prefer_miner=True,
        )

    stats = {
        "biome": biome,
        "display_name": b["display_name"],
        "planet": b["planet"],
        "climate": b["climate"],
        "instance_count": len(recipe),
        "unique_components": len(counts),
        "total_instanced_tris": total_tris,
        "hero_ship_imported": len(hero_ship_objs) > 0,
        "terrain_objects": len(terrain_objs),
        "component_counts": counts,
    }
    print(
        f"[mine_v2_composer] Built '{b['display_name']}': "
        f"{len(recipe)} instances ({len(counts)} unique parts, {total_tris:,} instanced tris)",
        flush=True,
    )
    return root, stats
