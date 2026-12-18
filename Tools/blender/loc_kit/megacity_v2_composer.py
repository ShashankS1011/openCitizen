"""Multi-Planet, 3-Tier Modular Megacity v2 & Epic-Guide Sci-Fi Interiors Composer (`megacity_v2`).

Composes 4 distinct architectural showcases from the EXACT SAME 30 high-poly Nanite-tier
components (`megacity_v2_components.py`) using Blender mesh instancing + object-level
biome & tier PBR material overrides:

  1. `compose_megacity_district(scene, cache, biome="vesper" | "kharis")`
     Full multi-tier Megacity skyline & navigable Starport Lobby Atrium:
       - Cantilevered 12m Sci-Fi Skyport Pad (`PAD 01`, ZERO helicopter 'H')
       - Tiered 8m Stone/Titanium Civic Plaza w/ -4.0m burial skirts & monumental 8m staircases
       - Elevated High-Speed Maglev Viaduct sweeping across the foreground
       - Holographic Transit Waypoint Totems
       - Dramatic Double-Height 7.2m Starport Lobby Portal opening seamlessly into a
         100% navigable vaulted 8m x 16m x 7.2m Starport Atrium (glass mezzanine stair,
         curved 3-screen check-in terminal + security scanner arch, matte-fabric lounge pod)
       - 5 Sculpted Multi-Storey Civic Skyscrapers (curtain bays, aerodynamic louvers,
         sky-terraces, mechanical transfer belts, curved corner fins, swept crowns & 14m spires)
         linked by elevated glass-and-titanium skybridges
       - Sculpted planetary mountain/canyon terrain backdrop (Vesper arctic peaks / Kharis desert mesas)

  2. `compose_undercity_alley(scene, cache, biome="vesper")`
     Dramatic Coruscant-style Eye-Level Neon Undercity Alley beneath 2-tier megacolumns:
       - Wet concrete & recessed industrial steel grating street deck
       - Armored roller-shutter facades, vertical glowing neon blade signs & massive backlit turbine fans
       - Hero neon-lit Noodle & Data-Broker street kiosk w/ awning, holographic menu & stools
       - Overhead Warren-truss conduit bridges w/ flanged pipes, sagging Bezier wires & alley lamps
       - Monumental concrete transit underpass arches & towering upper-tier spires rising overhead!

  3. `compose_epic_corridor(scene, cache, biome="vesper")`
     Epic Developer Community Guide-grade Navigable Modular Sci-Fi Interior Corridor:
       - 24m watertight (>= 0.35m shell) walkable corridor (3.84m clear width, 3.42m headroom)
       - Boolean-recessed layered armor wall bays, inset hatches, cable chases & floor coves
       - Dedicated seam-covering structural rib pillars at EVERY 4.0m joint (zero visible seams!)
       - Recessed acoustic-rib ceiling light coves & inlaid conduit-grate walkway deck
       - Open octagonal sliding bulkhead doorways leading into an illuminated atrium vista!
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

from loc_kit import megacity_v2_components as mc  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import GRID_H, GRID_M  # noqa: E402


# ---------------------------------------------------------------------------
# High-Poly Component Mesh Cache (Builds each of the 30 meshes ONCE!)
# ---------------------------------------------------------------------------
class McComponentCache:
    """Builds and caches all 30 Tier-1 Megacity v2 meshes for zero-duplication instancing."""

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
        # Match longest slot suffix first to avoid prefix collisions (e.g. mc_concrete vs mc_concrete_wet)
        for slot in sorted(mc.MC_SLOTS, key=len, reverse=True):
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
        tier: str | None = None,
        label: str | None = None,
    ) -> bpy.types.Object:
        mesh = self.get_mesh(comp_name)
        obj_name = label or f"{biome}_{comp_name}"
        obj = bpy.data.objects.new(obj_name, mesh)
        obj.location = Vector(loc)
        obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
        obj.scale = Vector(scale)
        collection.objects.link(obj)

        use_tier = mc.MC_COMPONENTS[comp_name]["tier"] if tier is None else tier
        for idx, slot_obj in enumerate(obj.material_slots):
            base_mat = mesh.materials[idx] if idx < len(mesh.materials) else None
            if base_mat is None:
                continue
            sem = self._semantic_slot(base_mat.name)
            if sem is None:
                continue
            target_mat = mc.get_mc_material(sem, biome=biome, tier=use_tier)
            slot_obj.link = "OBJECT"
            slot_obj.material = target_mat
        return obj


# ---------------------------------------------------------------------------
# Sculpted Planetary Alpine / Desert Canyon Backdrop Terrain
# ---------------------------------------------------------------------------
def build_megacity_terrain(
    collection: bpy.types.Collection,
    biome: str = "vesper",
) -> bpy.types.Object:
    """Builds dramatic alpine snow peaks (Vesper) or sun-baked desert mesas (Kharis) around the city basin.

    Strictly keeps the megacity plaza & skyport basin flat at Z <= -3.75m across
    X in [-42, +42], Y in [-36, +34] so zero terrain ever clips through plazas, stairs,
    or navigable interiors, while cleanly embedding all -4.0m foundation skirts!
    """
    if biome == "vesper":
        ground_mat = pbr.get_layered_material(
            "MC_terrain_vesper", "cliff_rock",
            tint=(0.20, 0.26, 0.34), climate="arctic", climate_amount=0.46,
            wealth=0.60, wear=0.40, uv_scale=0.10, triplanar=True,
            rough_bias=0.08, bump_strength=1.45,
        )
    else:
        ground_mat = pbr.get_layered_material(
            "MC_terrain_kharis", "red_cliff_rock",
            tint=(0.82, 0.50, 0.26), climate="arid", climate_amount=0.44,
            wealth=0.45, wear=0.55, uv_scale=0.10, triplanar=True,
            rough_bias=0.14, bump_strength=1.40,
        )

    bm = bmesh.new()
    nx, ny = 96, 84
    xs = np.linspace(-220.0, 220.0, nx + 1)
    ys = np.linspace(-130.0, 230.0, ny + 1)
    verts_grid: list[list[Any]] = []

    for ix, x in enumerate(xs):
        row = []
        for iy, y in enumerate(ys):
            # Keep city core & forecourt cleanly recessed at Z = -3.85m
            dx = max(0.0, abs(x) - 42.0)
            dy_front = max(0.0, -34.0 - y)
            dy_back = max(0.0, y - 34.0)
            edge_d = math.hypot(dx, max(dy_front, dy_back))

            if edge_d <= 0.1:
                z = -3.85
            else:
                ramp = min(1.0, edge_d / 32.0)
                ramp = ramp * ramp * (3.0 - 2.0 * ramp)
                # Multi-frequency dramatic ridges behind the skyline (+Y) and flanking wings
                n1 = math.sin(x * 0.028 + 0.6) * math.cos(y * 0.024 - 0.3)
                n2 = math.sin(x * 0.072 - y * 0.052) * 0.55
                n3 = math.cos(x * 0.14 + y * 0.11) * 0.24
                ridge = abs(n1 + n2) + n3 * 0.5
                back_boost = max(0.0, (y - 45.0) / 150.0)
                side_boost = max(0.0, (abs(x) - 65.0) / 140.0)
                if biome == "vesper":
                    # Jagged glacial alpine peaks with steep exposed dark rock faces behind New Highspire
                    sharp_ridge = (abs(n1 + n2) ** 0.78) + abs(n3) * 0.65
                    peak_h = (36.0 * back_boost + 18.0 * side_boost) * (0.55 + 1.35 * sharp_ridge)
                    z = -3.85 + ramp * (5.0 + peak_h)
                else:
                    # Terraced Kharis sandstone canyon mesas & sweeping desert dunes
                    raw_h = (22.0 * back_boost + 12.0 * side_boost) * (0.60 + 0.95 * ridge)
                    # Stepped mesa terracing
                    mesa_h = math.floor(raw_h / 6.5) * 6.5 + min(6.5, (raw_h % 6.5) * 1.6)
                    z = -3.85 + ramp * (3.2 + mesa_h * 0.85)
                # Keep camera approach corridor at Y < -30 low so camera never clips terrain
                if y < -28.0:
                    z = min(z, -3.65 + 0.02 * abs(x))
            row.append(bm.verts.new(Vector((float(x), float(y), float(z)))))
        verts_grid.append(row)

    for ix in range(nx):
        for iy in range(ny):
            v00 = verts_grid[ix][iy]
            v10 = verts_grid[ix + 1][iy]
            v11 = verts_grid[ix + 1][iy + 1]
            v01 = verts_grid[ix][iy + 1]
            bm.faces.new([v00, v10, v11, v01])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"MC_Terrain_{biome}")
    bm.to_mesh(mesh)
    bm.free()
    mesh.shade_smooth()
    mesh.materials.append(ground_mat)
    obj = bpy.data.objects.new(mesh.name, mesh)
    collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Modular High-Poly Skyscraper Builder (100% Modular Parts, Zero Boxes!)
# ---------------------------------------------------------------------------
def build_modular_tower(
    col: bpy.types.Collection,
    cache: McComponentCache,
    cx: float,
    cy: float,
    z_base: float,
    nx_bays: int,
    ny_bays: int,
    storeys: int,
    biome: str,
    *,
    mech_storeys: tuple[int, ...] = (4, 8),
    balcony_storeys: tuple[int, ...] = (2, 6),
    louver_sides: tuple[str, ...] = ("E", "W"),
    add_crown: bool = True,
    add_spire: bool = True,
    crown_yaw: float = 0.0,
    tag: str = "T",
) -> int:
    """Assembles a watertight high-poly skyscraper from modular curtain/louver/balcony/mech/corner/crown parts."""
    placed = 0
    hw = nx_bays * GRID_M * 0.5
    hd = ny_bays * GRID_M * 0.5

    def _pick_bay(storey: int, side: str, idx: int) -> str:
        if storey in mech_storeys:
            return "mc_tower_mech_belt_4m"
        if storey in balcony_storeys and (idx % 2 == 1 or nx_bays <= 2):
            return "mc_tower_balcony_bay_4m"
        if side in louver_sides and storey % 2 == 1:
            return "mc_tower_louver_bay_4m"
        return "mc_tower_curtain_bay_4m"

    for s in range(storeys):
        z = z_base + s * GRID_H
        # South facade (Y = cy - hd, faces -Y -> rot_z = 0)
        for i in range(nx_bays):
            bx = cx - hw + (i + 0.5) * GRID_M
            cache.place(col, _pick_bay(s, "S", i), (bx, cy - hd, z), (0, 0, 0), biome=biome, tier="upper", label=f"{tag}_S_{s}_{i}")
            placed += 1
        # North facade (Y = cy + hd, faces +Y -> rot_z = 180)
        for i in range(nx_bays):
            bx = cx - hw + (i + 0.5) * GRID_M
            cache.place(col, _pick_bay(s, "N", i), (bx, cy + hd, z), (0, 0, 180), biome=biome, tier="upper", label=f"{tag}_N_{s}_{i}")
            placed += 1
        # West facade (X = cx - hw, faces -X -> rot_z = -90)
        for j in range(ny_bays):
            by = cy - hd + (j + 0.5) * GRID_M
            cache.place(col, _pick_bay(s, "W", j), (cx - hw, by, z), (0, 0, -90), biome=biome, tier="upper", label=f"{tag}_W_{s}_{j}")
            placed += 1
        # East facade (X = cx + hw, faces +X -> rot_z = +90)
        for j in range(ny_bays):
            by = cy - hd + (j + 0.5) * GRID_M
            cache.place(col, _pick_bay(s, "E", j), (cx + hw, by, z), (0, 0, 90), biome=biome, tier="upper", label=f"{tag}_E_{s}_{j}")
            placed += 1

        # 4 Sculpted curved aerodynamic corner fin piers at EVERY storey!
        corners = [
            (cx - hw, cy - hd, 0.0,   "SW"),
            (cx + hw, cy - hd, 90.0,  "SE"),
            (cx + hw, cy + hd, 180.0, "NE"),
            (cx - hw, cy + hd, -90.0, "NW"),
        ]
        for fx, fy, rot, cname in corners:
            cache.place(col, "mc_tower_corner_fin_4m", (fx, fy, z), (0, 0, rot), biome=biome, tier="upper", label=f"{tag}_C{cname}_{s}")
            placed += 1

    z_roof = z_base + storeys * GRID_H
    # Watertight rooftop deck cap using plaza tiles scaled to tower footprint so no hollow roof exists
    cache.place(
        col, "mc_plaza_deck_8m", (cx, cy, z_roof + 0.12), (0, 0, 0),
        scale=((hw * 2.0 + 0.4) / 8.0, (hd * 2.0 + 0.4) / 8.0, 0.12),
        biome=biome, tier="upper", label=f"{tag}_RoofCap",
    )
    placed += 1

    if add_crown:
        sx = max(1.0, (hw * 2.0) / 8.0)
        sy = max(1.0, (hd * 2.0) / 5.2)
        cache.place(
            col, "mc_tower_crown_fin_8m", (cx, cy, z_roof), (0, 0, crown_yaw),
            scale=(sx * 0.96, min(sy, 1.85), 1.0 + 0.08 * (nx_bays - 3)),
            biome=biome, tier="upper", label=f"{tag}_Crown",
        )
        placed += 1

    if add_spire:
        z_sp = z_roof + (8.4 if add_crown else 0.1)
        cache.place(
            col, "mc_tower_spire_mast", (cx, cy, z_sp), (0, 0, crown_yaw),
            biome=biome, tier="upper", label=f"{tag}_Spire",
        )
        placed += 1

    return placed


# ---------------------------------------------------------------------------
# High-Concept Sci-Fi Skyline VFX (Holo Approach Gates, Sky-Lanes & Beacons)
# ---------------------------------------------------------------------------
def add_scifi_skyline_vfx(
    col: bpy.types.Collection,
    biome: str = "vesper",
) -> None:
    """Adds high-concept Coruscant/Star-Citizen scale holographic skyport approach gates,
    aerial traffic light-lanes, vertical spire beacon beams, and a monumental civic halo ring."""
    b = mc.MC_BIOMES[biome]
    cyan_mat = pbr.get_emissive_material(f"MC_vfx_cyan_{biome}", b["cyan_color"], strength=6.2)
    amber_mat = pbr.get_emissive_material(f"MC_vfx_amber_{biome}", b["amber_color"], strength=6.8)
    # Translucent atmospheric laser-beam shader (mixes Emissive + Transparent so beams read as ethereal sky light!)
    beam_mat_name = f"MC_vfx_beam_{biome}"
    beam_mat = bpy.data.materials.get(beam_mat_name)
    if beam_mat is None:
        beam_mat = bpy.data.materials.new(beam_mat_name)
        beam_mat.use_nodes = True
        bnt = beam_mat.node_tree
        bnt.nodes.clear()
        bout = bnt.nodes.new("ShaderNodeOutputMaterial")
        bemi = bnt.nodes.new("ShaderNodeEmission")
        bemi.inputs["Color"].default_value = (*b["cyan_color"], 1.0)
        bemi.inputs["Strength"].default_value = 4.2
        btr = bnt.nodes.new("ShaderNodeBsdfTransparent")
        bmix = bnt.nodes.new("ShaderNodeMixShader")
        bmix.inputs["Fac"].default_value = 0.22
        bnt.links.new(btr.outputs["BSDF"], bmix.inputs[1])
        bnt.links.new(bemi.outputs["Emission"], bmix.inputs[2])
        bnt.links.new(bmix.outputs["Shader"], bout.inputs["Surface"])
    hull_mat = mc.get_mc_material("mc_titanium_dark", biome=biome, tier="upper")

    def _make_mesh_obj(name: str, bm: bmesh.types.BMesh, mat: bpy.types.Material) -> None:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        mesh.shade_smooth()
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(name, mesh)
        col.objects.link(obj)

    # 1. Sleek Translucent Holographic Skyport Approach Guide Gates descending from the WEST-SOUTH
    #    over open terrain directly onto PAD 01 (-24.5, -16.0, 0.0) — ZERO overlap with the Plaza or Lobby Portal!
    bm_gates = bmesh.new()
    for idx in range(4):
        t = idx / 3.0
        gx = -30.5 - 24.0 * (1.0 - t)
        gy = -16.0 - 8.0 * (1.0 - t)
        gz = 4.5 + 14.0 * (1.0 - t)
        rad = 3.6 + 1.0 * (1.0 - t)
        n_seg = 8
        rot_m = Euler((0.0, math.radians(-22.0), math.radians(-18.0)), "XYZ").to_matrix().to_4x4()
        c_vec = Vector((gx, gy, gz))
        for s in range(n_seg):
            a0 = math.radians(22.5 + s * 45.0)
            a1 = math.radians(22.5 + (s + 1) * 45.0)
            p0 = c_vec + (rot_m @ Vector((0.0, math.cos(a0) * rad, math.sin(a0) * rad * 0.65)))
            p1 = c_vec + (rot_m @ Vector((0.0, math.cos(a1) * rad, math.sin(a1) * rad * 0.65)))
            d = p1 - p0
            q = Vector((0.0, 0.0, 1.0)).rotation_difference(d.normalized())
            m = Matrix.Translation((p0 + p1) * 0.5) @ q.to_matrix().to_4x4()
            bmesh.ops.create_cone(bm_gates, cap_ends=True, segments=6, radius1=0.048, radius2=0.048, depth=d.length, matrix=m)
    _make_mesh_obj(f"MC_HoloApproachGates_{biome}", bm_gates, beam_mat)

    # 2. Ethereal Translucent Vertical Atmospheric Spire Beacon Beams piercing high into the twilight sky
    bm_beams = bmesh.new()
    for bx, by, bz0, bz1, r in (
        (0.0, +42.0, 74.0, 145.0, 0.28),
        (0.0, +12.0, 56.0, 118.0, 0.18),
    ):
        m = Matrix.Translation(Vector((bx, by, 0.5 * (bz0 + bz1))))
        bmesh.ops.create_cone(bm_beams, cap_ends=False, segments=10, radius1=r, radius2=r * 2.2, depth=(bz1 - bz0), matrix=m)
    _make_mesh_obj(f"MC_SpireBeacons_{biome}", bm_beams, beam_mat)

    # 3. Monumental Illuminated Civic Halo Crown Ring encircling the Colossal Rear Citadel Spire (0, 42, Z=60)!
    bm_halo = bmesh.new()
    halo_c = Vector((0.0, +42.0, 62.5))
    r_halo = 15.5
    n_h = 32
    for s in range(n_h):
        a0 = 2.0 * math.pi * s / n_h
        a1 = 2.0 * math.pi * (s + 1) / n_h
        p0 = halo_c + Vector((math.cos(a0) * r_halo, math.sin(a0) * r_halo, math.sin(a0) * 1.8))
        p1 = halo_c + Vector((math.cos(a1) * r_halo, math.sin(a1) * r_halo, math.sin(a1) * 1.8))
        d = p1 - p0
        q = Vector((0.0, 0.0, 1.0)).rotation_difference(d.normalized())
        m = Matrix.Translation((p0 + p1) * 0.5) @ q.to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_halo, cap_ends=True, segments=8, radius1=0.22, radius2=0.22, depth=d.length + 0.1, matrix=m)
    _make_mesh_obj(f"MC_CitadelHalo_{biome}", bm_halo, cyan_mat)

    # 4. Sweeping Aerial Traffic Light-Ribbons & Distant Hover-Shuttle Silhouettes threading the Megacity Skyline!
    bm_trails_c = bmesh.new()
    bm_trails_a = bmesh.new()
    bm_shuttles = bmesh.new()
    lanes = [
        # (y_center, z_alt, x_span, is_cyan, shuttle_xs)
        (-10.0, 29.0, 68.0, True,  (-26.0, +6.0, +30.0)),
        (-13.5, 31.5, 68.0, False, (-14.0, +18.0)),
        (+18.0, 44.0, 82.0, True,  (-22.0, +16.0)),
    ]
    for ly, lz, span, is_cyan, sxs in lanes:
        bm_t = bm_trails_c if is_cyan else bm_trails_a
        for sx in sxs:
            # Sleek dart-shaped hover-shuttle silhouette + twin glowing thruster trails!
            sm = Matrix.Translation(Vector((sx, ly, lz))) @ Matrix.Diagonal((2.6, 0.95, 0.45, 1.0))
            bmesh.ops.create_cube(bm_shuttles, size=1.0, matrix=sm)
            # Glowing flight wake streak behind shuttle
            dir_x = -1.0 if is_cyan else 1.0
            p0 = Vector((sx + dir_x * 1.3, ly, lz))
            p1 = Vector((sx + dir_x * 11.5, ly, lz))
            q = Vector((0.0, 0.0, 1.0)).rotation_difference((p1 - p0).normalized())
            tm = Matrix.Translation((p0 + p1) * 0.5) @ q.to_matrix().to_4x4()
            bmesh.ops.create_cone(bm_t, cap_ends=True, segments=6, radius1=0.09, radius2=0.02, depth=(p1 - p0).length, matrix=tm)
    _make_mesh_obj(f"MC_TrafficCyan_{biome}", bm_trails_c, cyan_mat)
    _make_mesh_obj(f"MC_TrafficAmber_{biome}", bm_trails_a, amber_mat)
    _make_mesh_obj(f"MC_HoverShuttles_{biome}", bm_shuttles, hull_mat)


# ---------------------------------------------------------------------------
# Scene 1: Full Megacity District + Navigable Starport Atrium (Vesper / Kharis)
# ---------------------------------------------------------------------------
def compose_megacity_district(
    scene: bpy.types.Scene,
    cache: McComponentCache,
    biome: str = "vesper",
    include_terrain: bool = True,
) -> tuple[bpy.types.Collection, dict[str, Any]]:
    """Composes Vesper New Highspire or Kharis Sunreach Megacity + Navigable Starport Atrium."""
    root = bpy.data.collections.new(f"Megacity_{biome}")
    scene.collection.children.link(root)

    inst_count = 0
    tri_total = 0

    def _put(name: str, loc, rot=(0, 0, 0), scale=(1, 1, 1), tier=None, label=None):
        nonlocal inst_count, tri_total
        cache.place(root, name, loc, rot, scale, biome=biome, tier=tier, label=label)
        inst_count += 1
        tri_total += cache.tris[name]

    if include_terrain:
        build_megacity_terrain(root, biome=biome)

    # 1. Tiered Civic Plaza Platform (Z = 0.0) & Lower Forecourt Terrace (Z = -3.6)
    for gx in (-16.0, -8.0, 0.0, +8.0, +16.0):
        for gy in (-16.0, -8.0, 0.0):
            _put("mc_plaza_deck_8m", (gx, gy, 0.0))
        # Lower forecourt promenade along Y = -24 at Z = -3.6
        _put("mc_plaza_deck_8m", (gx, -24.0, -3.6))
    # Plaza side extension aprons supporting West, East & Far-Horizon Towers (ZERO floating towers!)
    for gy in (-8.0, 0.0, +8.0, +16.0, +24.0):
        _put("mc_plaza_deck_8m", (-24.0, gy, 0.0))
        _put("mc_plaza_deck_8m", (+24.0, gy, 0.0))
    # Solid -4.0m foundation podiums beneath Far-West (-36, +24) & Far-East (+36, +22) towers!
    for fx in (-40.0, -32.0, +32.0, +40.0):
        for fy in (+16.0, +24.0, +32.0):
            _put("mc_plaza_deck_8m", (fx, fy, 0.0))
    for gx in (-16.0, -8.0, 0.0, +8.0, +16.0):
        _put("mc_plaza_deck_8m", (gx, +8.0, 0.0))
        _put("mc_plaza_deck_8m", (gx, +16.0, 0.0))
        _put("mc_plaza_deck_8m", (gx, +24.0, 0.0))

    # 2. Monumental 8m Civic Stairways connecting Lower Forecourt (Z = -3.6) up to Main Plaza (Z = 0.0)
    _put("mc_civic_stair_wide_8m", (-8.0, -20.0, -3.6), (0, 0, 0))
    _put("mc_civic_stair_wide_8m", (+8.0, -20.0, -3.6), (0, 0, 0))
    # Central plaza architectural overlook terrace between stairs
    _put("mc_plaza_deck_8m", (0.0, -20.0, -3.6), scale=(1.0, 0.5, 1.0))

    # 3. Cantilevered 12m Sci-Fi Skyport Landing Pad (`PAD 01`, ZERO helicopter 'H'!)
    _put("mc_skyport_pad_12m", (-24.5, -16.0, 0.0), (0, 0, 0), label="Hero_Skyport_Pad_01")
    # Boarding apron connecting plaza edge (X=-20) cleanly to pad East edge (X=-18.5)
    _put("mc_plaza_deck_8m", (-19.5, -16.0, 0.0), scale=(0.45, 0.85, 1.0))

    # 4. Elevated High-Speed Maglev Viaduct sweeping grandly across the entire foreground (`Y = -26.0`)
    for vx in (-56.0, -48.0, -40.0, -32.0, -24.0, -16.0, -8.0, 0.0, +8.0, +16.0, +24.0, +32.0, +40.0, +48.0, +56.0):
        _put("mc_maglev_viaduct_8m", (vx, -26.0, -3.6), (0, 0, 0))

    # 5. Holographic Transit Waypoint Totems anchoring the civic promenade
    _put("mc_holo_totem_pylon", (-6.2, -10.5, 0.0), (0, 0, -25))
    _put("mc_holo_totem_pylon", (+6.2, -10.5, 0.0), (0, 0, +25))
    _put("mc_holo_totem_pylon", (-16.8, -11.8, 0.0), (0, 0, -45))
    _put("mc_holo_totem_pylon", (+14.0, -4.5, 0.0), (0, 0, +15))

    # 6. Grand Double-Height Navigable Starport Lobby Atrium (X in [-4, +4], Y in [+4, +20], Z in [0, 7.2])
    # Dramatic 8m x 7.2m Plaza Entrance Portal at Y = +4.0 facing South toward the plaza!
    _put("mc_lobby_portal_8m", (0.0, +4.0, 0.0), (0, 0, 0), label="Hero_Lobby_Portal")
    # Flanking exterior lower tower facades at X = +/-6.0, Y = +4.0 (Z = 0 & Z = 3.6) + corners at X = +/-8.0
    for z_lob in (0.0, GRID_H):
        _put("mc_tower_curtain_bay_4m", (-6.0, +4.0, z_lob), (0, 0, 0), tier="upper")
        _put("mc_tower_curtain_bay_4m", (+6.0, +4.0, z_lob), (0, 0, 0), tier="upper")
        _put("mc_tower_corner_fin_4m", (-8.0, +4.0, z_lob), (0, 0, 0), tier="upper")
        _put("mc_tower_corner_fin_4m", (+8.0, +4.0, z_lob), (0, 0, 90), tier="upper")
        _put("mc_tower_corner_fin_4m", (+8.0, +20.0, z_lob), (0, 0, 180), tier="upper")
        _put("mc_tower_corner_fin_4m", (-8.0, +20.0, z_lob), (0, 0, -90), tier="upper")
        for by in (+6.0, +10.0, +14.0, +18.0):
            _put("mc_tower_louver_bay_4m", (-8.0, by, z_lob), (0, 0, -90), tier="upper")
            _put("mc_tower_louver_bay_4m", (+8.0, by, z_lob), (0, 0, +90), tier="upper")
        for bx in (-6.0, +6.0):
            _put("mc_tower_curtain_bay_4m", (bx, +20.0, z_lob), (0, 0, 180), tier="upper")
    # Dramatic Double-Height Panoramic Glass Portal at North End of Atrium (Y = +20.0) so real alpine/desert sky pours in!
    _put("mc_lobby_portal_8m", (0.0, +20.0, 0.0), (0, 0, 180), tier="mid", label="Atrium_North_Panoramic_Portal")

    # Navigable Interior Starport Concourse Floor (`mc_int_deck_floor_4m`), Vaulted Arches (`mc_int_atrium_arch_8m`),
    # Side Interior Walls (`mc_int_corridor_wall_4m`), Seam Rib Pillars (`mc_int_seam_rib_pillar`),
    # Single Sleek Mezzanine Stair & Glass Balcony (`mc_int_mezzanine_stair_4m`), Check-In Terminal & Lounge Pod!
    for ay in (+6.0, +10.0, +14.0, +18.0):
        # Vaulted 8m double-height concourse arch bay with skylights & linear cove lights
        _put("mc_int_atrium_arch_8m", (0.0, ay, 0.0), (0, 0, 0), tier="interior")
        # Inlaid interior composite & conduit-grate floor deck (2 x 4m tiles wide = 8m)
        _put("mc_int_deck_floor_4m", (-2.0, ay, 0.0), (0, 0, 90), tier="interior")
        _put("mc_int_deck_floor_4m", (+2.0, ay, 0.0), (0, 0, 90), tier="interior")
        # Watertight interior sculpted walls closing West (X = -3.60) & East (X = +3.60) on both levels!
        for wz in (0.0, GRID_H):
            _put("mc_int_corridor_wall_4m", (-3.60, ay, wz), (0, 0, +90), tier="interior")
            _put("mc_int_corridor_wall_4m", (+3.60, ay, wz), (0, 0, -90), tier="interior")
    # Dedicated seam-covering structural rib pillars at every 4.0m interior wall joint!
    for py in (+4.0, +8.0, +12.0, +16.0, +20.0):
        for wz in (0.0, GRID_H):
            _put("mc_int_seam_rib_pillar", (-3.60, py, wz), (0, 0, +90), tier="interior")
            _put("mc_int_seam_rib_pillar", (+3.60, py, wz), (0, 0, -90), tier="interior")
    # SINGLE Sleek Glass Mezzanine Stair & Observation Gallery tucked cleanly on East side (zero duplicate stair!)
    _put("mc_int_mezzanine_stair_4m", (+1.92, +11.6, 0.0), (0, 0, 0), scale=(0.76, 1.0, 1.0), tier="interior", label="Atrium_Mezz_Stair")
    # Upper North mezzanine observation bridge slab linking stair top cleanly across the panoramic glass portal!
    _put("mc_int_deck_floor_4m", (+0.0, +18.2, GRID_H), (0, 0, 0), scale=(1.72, 0.72, 0.65), tier="interior")
    # Hero Curved 3-Screen Check-In Terminal & Security Scanner Gate Arch — 100% unobstructed in North-Center Concourse!
    _put("mc_int_checkin_terminal", (-0.52, +15.8, 0.0), (0, 0, +8), scale=(0.94, 0.94, 0.94), tier="interior", label="Atrium_Checkin_Hero")
    # Sleek Modern Curved Civic Lounge Pod (matte fabric cushions + wood table + lush indoor planter!)
    _put("mc_int_lounge_pod_4m", (-1.55, +8.6, 0.0), (0, 0, -28), scale=(0.82, 0.82, 0.82), tier="interior", label="Atrium_Lounge_Pod")

    # 7. Five Sculpted Multi-Storey Megacity Skyscrapers (Rising from Z=0 & Z=7.2 up to 64m!)
    # Tower 1: Central Highspire Citadel Spire (rising directly atop the 16m x 16m Starport Atrium base!)
    n1 = build_modular_tower(
        root, cache, cx=0.0, cy=+12.0, z_base=7.2, nx_bays=4, ny_bays=4, storeys=9,
        biome=biome, mech_storeys=(3, 6), balcony_storeys=(1, 5, 8), louver_sides=("E", "W"),
        add_crown=True, add_spire=True, crown_yaw=0.0, tag="HighspireCenter",
    )
    # Tower 2: West Corporate Spire (12m x 12m, 8 storeys, cleanly spaced for visible Skybridges!)
    n2 = build_modular_tower(
        root, cache, cx=-22.0, cy=+10.0, z_base=0.0, nx_bays=3, ny_bays=3, storeys=8,
        biome=biome, mech_storeys=(4,), balcony_storeys=(2, 6), louver_sides=("S", "W"),
        add_crown=True, add_spire=True, crown_yaw=90.0, tag="WestTower",
    )
    # Tower 3: East Civic Exchange Spire (12m x 12m, 9 storeys)
    n3 = build_modular_tower(
        root, cache, cx=+22.0, cy=+8.0, z_base=0.0, nx_bays=3, ny_bays=3, storeys=9,
        biome=biome, mech_storeys=(4, 7), balcony_storeys=(2, 6), louver_sides=("E", "N"),
        add_crown=True, add_spire=True, crown_yaw=0.0, tag="EastTower",
    )
    # Tower 4: Far-West Horizon Citadel Spire (12m x 12m, 11 storeys — anchored solidly on -4m plaza podium!)
    n4 = build_modular_tower(
        root, cache, cx=-36.0, cy=+24.0, z_base=0.0, nx_bays=3, ny_bays=3, storeys=11,
        biome=biome, mech_storeys=(4, 8), balcony_storeys=(3, 7), louver_sides=("W", "S"),
        add_crown=True, add_spire=True, crown_yaw=0.0, tag="FarWestTower",
    )
    # Tower 5: Far-East Horizon Citadel Spire (12m x 12m, 10 storeys — anchored solidly on -4m plaza podium!)
    n5 = build_modular_tower(
        root, cache, cx=+36.0, cy=+22.0, z_base=0.0, nx_bays=3, ny_bays=3, storeys=10,
        biome=biome, mech_storeys=(4, 7), balcony_storeys=(2, 6), louver_sides=("E", "S"),
        add_crown=True, add_spire=True, crown_yaw=90.0, tag="FarEastTower",
    )
    # Tower 6: COLOSSAL Rear Megastructure Citadel Spire rising 85m+ behind the Plaza (pure Coruscant/New Babbage scale!)
    for fx in (-8.0, 0.0, +8.0):
        for fy in (+34.0, +42.0, +50.0):
            _put("mc_plaza_deck_8m", (fx, fy, 0.0))
    n6 = build_modular_tower(
        root, cache, cx=0.0, cy=+42.0, z_base=0.0, nx_bays=5, ny_bays=3, storeys=16,
        biome=biome, mech_storeys=(4, 9, 13), balcony_storeys=(2, 7, 11, 14), louver_sides=("E", "W"),
        add_crown=True, add_spire=True, crown_yaw=0.0, tag="MegaCitadelRear",
    )
    inst_count += (n1 + n2 + n3 + n4 + n5 + n6)

    # 8. Sweeping Elevated Glass-and-Titanium Pedestrian Skybridges + Cantilevered Mid-Air Skyport Deck!
    # West Tower (X=-16) <-> Central Highspire (X=-8): 8m clear span!
    _put("mc_skywalk_bridge_8m", (-12.0, +6.5, 14.4), (0, 0, 0), scale=(1.08, 1.0, 1.0), tier="mid")
    _put("mc_skywalk_bridge_8m", (-12.0, +9.0, 25.2), (0, 0, 0), scale=(1.08, 1.0, 1.0), tier="mid")
    # Central Highspire (X=+8) <-> East Tower (X=+16): 8m clear span!
    _put("mc_skywalk_bridge_8m", (+12.0, +6.0, 10.8), (0, 0, 0), scale=(1.08, 1.0, 1.0), tier="mid")
    _put("mc_skywalk_bridge_8m", (+12.0, +8.5, 21.6), (0, 0, 0), scale=(1.08, 1.0, 1.0), tier="mid")
    # High-Altitude Skybridge linking Central Highspire to Colossal Rear Citadel Spire at Z = 36.0m!
    _put("mc_skywalk_bridge_8m", (0.0, +28.0, 36.0), (0, 0, 90), scale=(1.60, 1.0, 1.0), tier="mid")
    # Dramatic Cantilevered High-Altitude VIP Skyport Deck structurally braced to East Tower at Z = 18.0m!
    _put("mc_skyport_pad_12m", (+32.2, +8.0, 18.0), (0, 0, 90), scale=(0.78, 0.78, 0.78), tier="mid", label="EastTower_Cantilever_Pad")
    _put("mc_skywalk_bridge_8m", (+28.2, +8.0, 14.4), (0, 0, 0), scale=(0.95, 1.0, 1.0), tier="mid")

    # 9. Lower-Level Undercity Sub-Structure Megacolumns visible beneath the cantilevered plaza & skyport!
    for ux, uy in ((-24.5, -16.0), (-18.0, -18.0), (+18.0, -18.0), (-26.0, -2.0)):
        _put("mc_under_megacolumn_8m", (ux, uy, -8.0), tier="undercity")

    # 10. High-Concept Sci-Fi Skyline VFX (Holo Approach Gates, Spire Beacon Beams, Citadel Halo, Aerial Traffic!)
    add_scifi_skyline_vfx(root, biome=biome)

    # Compute exact scene triangle total from all placed objects
    scene_tris = sum(len(o.data.loop_triangles) for o in root.objects if o.type == "MESH" and o.data is not None)
    stats = {
        "scene": f"megacity_{biome}",
        "biome": biome,
        "instances": inst_count,
        "scene_triangles": int(scene_tris),
    }
    return root, stats


# ---------------------------------------------------------------------------
# Scene 2: Eye-Level Coruscant-Style Neon Undercity Alley (Render 3)
# ---------------------------------------------------------------------------
def compose_undercity_alley(
    scene: bpy.types.Scene,
    cache: McComponentCache,
    biome: str = "vesper",
) -> tuple[bpy.types.Collection, dict[str, Any]]:
    """Composes a dense, moody Coruscant-style Neon Undercity Alley beneath towering upper megacity spires."""
    root = bpy.data.collections.new(f"UndercityAlley_{biome}")
    scene.collection.children.link(root)

    inst_count = 0

    def _put(name: str, loc, rot=(0, 0, 0), scale=(1, 1, 1), tier=None, label=None):
        nonlocal inst_count
        cache.place(root, name, loc, rot, scale, biome=biome, tier=tier, label=label)
        inst_count += 1

    # 1. Wet Concrete & Industrial Steel Grating Street Floor (curbs & bollards ONLY on outer edges X = +/-3.80!)
    for iy in range(14):
        wy = -6.0 + iy * 4.0
        _put("mc_under_grate_walkway_4m", (-2.0, wy, 0.0), (0, 0, +90), tier="undercity")
        _put("mc_under_grate_walkway_4m", (+2.0, wy, 0.0), (0, 0, -90), tier="undercity")

    # 2. Lower-City Facade Walls lining BOTH West (X=-4.0, faces +X -> rot +90) & East (X=+4.0, faces -X -> rot -90)
    # Two full stacked storeys (Z = 0.0 and Z = 3.6) + upper heavy concrete overhang band (Z = 7.2)
    for iy in range(13):
        wy = -4.0 + iy * 4.0
        # Storey 0: Mix of shuttered neon alley walls & massive glowing atmospheric exhaust turbine bays!
        w_part0 = "mc_under_exhaust_fan_4m" if iy in (3, 7, 10) else "mc_under_alley_wall_4m"
        e_part0 = "mc_under_exhaust_fan_4m" if iy in (2, 6, 9) else "mc_under_alley_wall_4m"
        _put(w_part0, (-4.0, wy, 0.0), (0, 0, +90), tier="undercity")
        _put(e_part0, (+4.0, wy, 0.0), (0, 0, -90), tier="undercity")
        # Storey 1 (Z = 3.6)
        w_part1 = "mc_under_exhaust_fan_4m" if iy in (1, 5, 8) else "mc_under_alley_wall_4m"
        e_part1 = "mc_under_exhaust_fan_4m" if iy in (4, 8, 11) else "mc_under_alley_wall_4m"
        _put(w_part1, (-4.0, wy, GRID_H), (0, 0, +90), tier="undercity")
        _put(e_part1, (+4.0, wy, GRID_H), (0, 0, -90), tier="undercity")
        # Storey 2 (Z = 7.2): Heavy dark-metal mechanical transfer belt transitioning to Mid-Tier!
        _put("mc_tower_mech_belt_4m", (-4.4, wy, 2 * GRID_H), (0, 0, +90), tier="undercity")
        _put("mc_tower_mech_belt_4m", (+4.4, wy, 2 * GRID_H), (0, 0, -90), tier="undercity")

    # 3. Massive Brutalist Megacolumns flanking the canyon street (2 tiers tall -> Z = 0..16m!)
    for my in (0.0, 12.0, 24.0, 36.0):
        for sx in (-1.0, 1.0):
            _put("mc_under_megacolumn_8m", (sx * 5.05, my, 0.0), tier="undercity")
            _put("mc_under_megacolumn_8m", (sx * 5.05, my, 8.0), tier="undercity")

    # 4. Hero Undercity Noodle & Data-Broker Street Kiosks!
    # Foreground-Left Hero Kiosk nestled against West alley wall, angled subtly toward the camera
    _put("mc_under_kiosk_stall_4m", (-2.65, 6.2, 0.0), (0, 0, +82), tier="undercity", label="Hero_Kiosk_West")
    # Midground-Right Kiosk nestled against East alley wall
    _put("mc_under_kiosk_stall_4m", (+2.65, 18.0, 0.0), (0, 0, -90), tier="undercity", label="Hero_Kiosk_East")
    # Waypoint Transit Totem down the alley plaza edge
    _put("mc_holo_totem_pylon", (+2.55, 10.6, 0.0), (0, 0, -45), scale=(0.82, 0.82, 0.85), tier="mid")

    # 5. Overhead Warren-Truss Utility Conduit Bridges w/ Flanged Pipes, Sagging Bezier Wires & Hanging Lamps!
    _put("mc_under_conduit_bridge_8m", (0.0, 8.8, 5.25), (0, 0, 0), tier="undercity")
    _put("mc_under_conduit_bridge_8m", (0.0, 16.5, 4.75), (0, 0, 0), tier="undercity")
    _put("mc_under_conduit_bridge_8m", (0.0, 28.5, 5.45), (0, 0, 0), tier="undercity")

    # 6. Heavy Brutalist Concrete Transit Underpass Arches framing deep alley sightlines!
    _put("mc_under_transit_arch_8m", (0.0, 22.0, 0.0), (0, 0, 0), tier="undercity")
    _put("mc_under_transit_arch_8m", (0.0, 38.0, 0.0), (0, 0, 0), tier="undercity")

    # 7. Mid-Tier Elevated Glass Skybridge & Maglev crossing HIGH overhead (leaving dramatic sky canyon sightline!)
    _put("mc_skywalk_bridge_8m", (0.0, 32.0, 16.4), (0, 0, 0), tier="mid")
    _put("mc_maglev_viaduct_8m", (0.0, 44.0, 4.0), (0, 0, 0), tier="mid")

    # 8. Towering Upper-Tier Civic Spires soaring overhead into the misty arctic sky (Z = 10.8..58m!)
    # Left & Right Canyon Wall Towers + Dramatic Central Distant Spire terminating the alley vista!
    inst_count += build_modular_tower(
        root, cache, cx=-10.8, cy=18.0, z_base=10.8, nx_bays=3, ny_bays=5, storeys=10,
        biome=biome, mech_storeys=(3, 7), balcony_storeys=(2, 6), louver_sides=("E",),
        add_crown=True, add_spire=True, tag="UnderTopW",
    )
    inst_count += build_modular_tower(
        root, cache, cx=+10.8, cy=20.0, z_base=10.8, nx_bays=3, ny_bays=5, storeys=11,
        biome=biome, mech_storeys=(4, 8), balcony_storeys=(2, 6), louver_sides=("W",),
        add_crown=True, add_spire=True, tag="UnderTopE",
    )
    inst_count += build_modular_tower(
        root, cache, cx=0.0, cy=58.0, z_base=0.0, nx_bays=4, ny_bays=3, storeys=14,
        biome=biome, mech_storeys=(4, 9), balcony_storeys=(2, 6, 11), louver_sides=("E", "W"),
        add_crown=True, add_spire=True, tag="UnderEndSpire",
    )

    scene_tris = sum(len(o.data.loop_triangles) for o in root.objects if o.type == "MESH" and o.data is not None)
    return root, {
        "scene": f"undercity_alley_{biome}",
        "biome": biome,
        "instances": inst_count,
        "scene_triangles": int(scene_tris),
    }


# ---------------------------------------------------------------------------
# Scene 3: Epic-Guide Navigable Modular Sci-Fi Interior Corridor (Render 4)
# ---------------------------------------------------------------------------
def compose_epic_corridor(
    scene: bpy.types.Scene,
    cache: McComponentCache,
    biome: str = "vesper",
) -> tuple[bpy.types.Collection, dict[str, Any]]:
    """Composes an Epic Developer Community Guide-grade watertight modular sci-fi interior corridor."""
    root = bpy.data.collections.new(f"EpicCorridor_{biome}")
    scene.collection.children.link(root)

    inst_count = 0

    def _put(name: str, loc, rot=(0, 0, 0), scale=(1, 1, 1), tier="interior", label=None):
        nonlocal inst_count
        cache.place(root, name, loc, rot, scale, biome=biome, tier=tier, label=label)
        inst_count += 1

    # 1. Six 4.0m Corridor Bays along +Y (Y = 0, 4, 8, 12, 16, 20 -> 24.0m total length, 3.84m clear width, 3.42m headroom!)
    for iy in range(6):
        cy = iy * GRID_M
        # Inlaid conduit-grate walkway deck floor (rot 90 so glowing conduit grates run down the corridor!)
        _put("mc_int_deck_floor_4m", (0.0, cy, 0.0), (0, 0, 90))
        # Recessed light-cove acoustic-rib ceiling at exact Z = 3.60 (rot 90 so warm/cyan coves run continuously!)
        _put("mc_int_cove_ceiling_4m", (0.0, cy, GRID_H), (0, 0, 90))
        # Epic-guide boolean-recessed layered armor wall bays on West (X=-2.0, faces +X -> rot +90) & East (X=+2.0, faces -X -> rot -90)
        _put("mc_int_corridor_wall_4m", (-2.0, cy, 0.0), (0, 0, +90))
        _put("mc_int_corridor_wall_4m", (+2.0, cy, 0.0), (0, 0, -90))

    # 2. Dedicated Hard-Surface Seam-Covering Structural Rib Pillars at EVERY SINGLE 4.0m JOINT!
    # Joints live at Y = -2.0, +2.0, +6.0, +10.0, +14.0, +18.0, +22.0 -> 100% seam-free!
    for jy in (-2.0, +2.0, +6.0, +10.0, +14.0, +18.0, +22.0):
        _put("mc_int_seam_rib_pillar", (-2.0, jy, 0.0), (0, 0, +90))
        _put("mc_int_seam_rib_pillar", (+2.0, jy, 0.0), (0, 0, -90))

    # 3. Hero Sculpted Octagonal Sliding Bulkhead Doorways (2.24m x 2.66m clear opening!)
    # Mid-corridor open bulkhead portal framing the recessed perspective down the corridor!
    _put("mc_int_bulkhead_door_4m", (0.0, +10.0, 0.0), (0, 0, 0), label="Corridor_Bulkhead_Mid")
    # Far-end open bulkhead portal opening into an illuminated Double-Height Starport Atrium Concourse!
    _put("mc_int_bulkhead_door_4m", (0.0, +22.0, 0.0), (0, 0, 0), label="Corridor_Bulkhead_End")
    # Watertight rear closure bulkhead behind the camera at Y = -2.0 so ZERO sky light leaks in!
    _put("mc_int_corridor_wall_4m", (0.0, -2.0, 0.0), (0, 0, 180))

    # 4. Illuminated Destination Atrium Bay beyond the far Bulkhead Door (Y = +24..+32) so sightline ends in rich depth!
    for ay in (+24.0, +28.0):
        _put("mc_int_atrium_arch_8m", (0.0, ay, 0.0), (0, 0, 0))
        _put("mc_int_deck_floor_4m", (-2.0, ay, 0.0), (0, 0, 90))
        _put("mc_int_deck_floor_4m", (+2.0, ay, 0.0), (0, 0, 90))
        for wz in (0.0, GRID_H):
            _put("mc_int_corridor_wall_4m", (-3.60, ay, wz), (0, 0, +90))
            _put("mc_int_corridor_wall_4m", (+3.60, ay, wz), (0, 0, -90))
    _put("mc_int_checkin_terminal", (0.4, +27.4, 0.0), (0, 0, 0), scale=(0.90, 0.90, 0.90))
    # Close far end of destination atrium with panoramic curtain glazing
    for bx in (-2.0, +2.0):
        for wz in (0.0, GRID_H):
            _put("mc_tower_curtain_bay_4m", (bx, +30.2, wz), (0, 0, 180), tier="upper")

    scene_tris = sum(len(o.data.loop_triangles) for o in root.objects if o.type == "MESH" and o.data is not None)
    return root, {
        "scene": f"epic_corridor_{biome}",
        "biome": biome,
        "instances": inst_count,
        "scene_triangles": int(scene_tris),
    }
