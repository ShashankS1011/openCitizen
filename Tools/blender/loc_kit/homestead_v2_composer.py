"""Multi-Biome Sci-Fi Frontier Settlement & Offshore Hydro-Arcology Composer (`homestead_v2`).

Instantiates ONLY the 30 high-poly Tier-1 sci-fi modular components from `homestead_v2_components.py`
(100% mesh instancing + per-biome layered PBR material binding!) across 3 radically different worlds:

  1. Pelagos Tidewatch — Offshore Hydro-Arcology (`pelagos`)
     Monumental multi-deck sci-fi stilt-rig rising on colossal -16m titanium-and-concrete ocean legs
     above shimmering coastal teal swells, with suspended cantilevered geodesic bio-domes, curved
     orbital drop-hab shells crowned by sweeping solar collector sails, glowing turquoise hydro-intake
     desalination pylons, helical wind spires, moored hover-skiff, and cantilevered ocean `PAD 01`!
  2. Arden Greenhollow — Frontier Bio-Colony (`arden`)
     Curved prefabricated orbital drop-hab shells clustered on sculpted terraced hillsides with
     sweeping cantilevered solar sails, twin soaring glowing geodesic bio-domes, helical wind turbines,
     elevated geodesic moisture water sphere, cargo drone pad, holo-beacon, and hillside `PAD 01`!
  3. Vesper Timberline — Arctic Bio-Outpost (`vesper`)
     Exact same 30 high-poly sci-fi parts transformed into a snow-drifted alpine arctic outpost in
     dramatic blue-hour polar twilight — blazing warm amber viewports, glowing heated winter bio-dome,
     pressurized skywalk connectors, and piercing cyan holo-beacons against misty snowy peaks!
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
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import homestead_v2_components as hs2  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import GRID_H, GRID_M, PROJECT  # noqa: E402

WYVERN_GLB = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4", "ship.glb")


def place_hero_wyvern_on_pad(
    col: bpy.types.Collection,
    pad_center: tuple[float, float, float],
    *,
    yaw_deg: float = -36.0,
    target_length_m: float = 13.6,
    biome: str = "pelagos",
) -> list[bpy.types.Object]:
    """Loads our real 171k-tri sculpted Wyvern hero starship (ship_v4/ship.glb) onto PAD 01 with photoreal Cycles PBR!"""
    if not os.path.exists(WYVERN_GLB):
        print(f"[homestead_v2_composer] Wyvern GLB not found at {WYVERN_GLB}; leaving pad clean.", flush=True)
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

    # Replace raw UE5 RGB-mask splat shader slots on imported GLB with realistic Cycles aerospace titanium/ceramic/glass PBR!
    mat_hull = hs2.get_hs2_material("hs2_hull_ceramic", biome=biome, interior=False)
    mat_dark = hs2.get_hs2_material("hs2_hull_slate", biome=biome, interior=False)
    mat_trim = hs2.get_hs2_material("hs2_patch_ochre", biome=biome, interior=False)
    mat_glass = hs2.get_hs2_material("hs2_glass_tinted", biome=biome, interior=False)
    mat_glow = hs2.get_hs2_material("hs2_emissive_cyan", biome=biome, interior=False)
    for o in mesh_objs:
        for slot in o.material_slots:
            mname = (slot.material.name if slot.material else "").lower()
            slot.link = "OBJECT"
            if any(k in mname for k in ("glass", "canopy", "cockpit", "visor")):
                slot.material = mat_glass
            elif any(k in mname for k in ("emiss", "glow", "thrust", "engine_core", "light", "nav")):
                slot.material = mat_glow
            elif any(k in mname for k in ("accent", "stripe", "trim", "orange", "red")):
                slot.material = mat_trim
            elif any(k in mname for k in ("dark", "frame", "gear", "gun", "vent", "int", "mech", "metal")):
                slot.material = mat_dark
            else:
                slot.material = mat_hull

    # Compute exact world bounding box across all imported ship meshes
    pts = [o.matrix_world @ Vector(c) for o in mesh_objs for c in o.bound_box]
    bmin = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    bmax = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ext = bmax - bmin
    cur_len = max(ext.x, ext.y, 1e-3)
    sc = target_length_m / cur_len

    # Create a clean parent Empty at pad_center so all child parts scale, rotate & ground cleanly as one ship
    root = bpy.data.objects.new(f"WyvernHero_{pad_center[0]:.0f}_{pad_center[1]:.0f}", None)
    col.objects.link(root)
    cx = (bmin.x + bmax.x) * 0.5
    cy = (bmin.y + bmax.y) * 0.5
    z_bot = bmin.z

    for o in imported:
        # Re-link into our scene collection cleanly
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
    print(f"[homestead_v2_composer] Landed real Wyvern starship ({len(mesh_objs)} meshes, scale={sc:.3f}) on PAD 01 at {pad_center}", flush=True)
    return [root] + imported


# ==============================================================================================
# 1. Cached Mesh Prototype & Per-Biome Material Instancing Library
# ==============================================================================================

class Hs2ComponentCache:
    """Builds each of the 30 high-poly meshes once and instances them with biome-specific PBR shaders."""

    def __init__(self, base_biome: str = "pelagos") -> None:
        self.base_biome = base_biome
        self.meshes: dict[str, bpy.types.Mesh] = {}
        self.meta: dict[str, dict[str, Any]] = {}
        self.tris: dict[str, int] = {}
        self.slot_names: dict[str, list[str]] = {}
        self._counter = 0

    def ensure_all(self) -> None:
        for name in hs2.HS2_COMPONENTS.keys():
            self.ensure(name)

    def ensure(self, name: str) -> bpy.types.Mesh:
        if name in self.meshes:
            return self.meshes[name]
        obj, col_obj, meta = hs2.build_hs2_component(name, biome=self.base_biome)
        mesh = obj.data
        mesh.use_fake_user = True
        self.meshes[name] = mesh
        self.meta[name] = meta
        self.tris[name] = meta["triangles"]
        self.slot_names[name] = list(meta["material_slots"])

        bpy.data.objects.remove(obj, do_unlink=True)
        if col_obj is not None:
            cmesh = col_obj.data
            bpy.data.objects.remove(col_obj, do_unlink=True)
            if cmesh.users == 0:
                bpy.data.meshes.remove(cmesh)
        return mesh

    def place(
        self,
        collection: bpy.types.Collection,
        comp_name: str,
        pos: tuple[float, float, float],
        *,
        yaw_deg: float = 0.0,
        scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
        biome: str = "pelagos",
    ) -> bpy.types.Object:
        mesh = self.ensure(comp_name)
        self._counter += 1
        obj = bpy.data.objects.new(f"{comp_name}_{self._counter:04d}", mesh)
        obj.location = Vector(pos)
        obj.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
        obj.scale = Vector(scale)
        collection.objects.link(obj)

        is_int = hs2.HS2_COMPONENTS[comp_name]["interior"]
        slots = self.slot_names[comp_name]
        for idx, slot in enumerate(slots):
            if idx < len(obj.material_slots):
                obj.material_slots[idx].link = "OBJECT"
                obj.material_slots[idx].material = hs2.get_hs2_material(slot, biome=biome, interior=is_int)
        return obj


# ==============================================================================================
# 2. Biome Terrain, Shimmering Pelagos Ocean & Alien Landscape Helpers
# ==============================================================================================

def _build_ocean_water_mesh(
    col: bpy.types.Collection,
    water_z: float = -6.8,
    size: float = 340.0,
    sub: int = 84,
) -> bpy.types.Object:
    """Builds a physical Cycles reflective deep-teal coastal ocean surface with multi-scale swells."""
    bm = bmesh.new()
    half = size * 0.5
    step = size / sub
    grid = []
    for iy in range(sub + 1):
        y = -half + iy * step
        row = []
        for ix in range(sub + 1):
            x = -half + ix * step
            swell = (
                math.sin(x * 0.14 + y * 0.09) * 0.24
                + math.cos(x * 0.08 - y * 0.17) * 0.18
                + math.sin(x * 0.36 + y * 0.28) * 0.06
            )
            row.append(bm.verts.new((x, y, water_z + swell)))
        grid.append(row)
    for iy in range(sub):
        for ix in range(sub):
            bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("pelagos_ocean_water")
    bm.to_mesh(mesh)
    bm.free()
    mesh.shade_smooth()

    wmat = bpy.data.materials.get("HS2_Pelagos_Ocean_Mat")
    if wmat is None:
        wmat = bpy.data.materials.new("HS2_Pelagos_Ocean_Mat")
        wmat.use_nodes = True
        nt = wmat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        n1 = nt.nodes.new("ShaderNodeTexNoise")
        n1.inputs["Scale"].default_value = 0.42
        n1.inputs["Detail"].default_value = 9.0
        n1.inputs["Roughness"].default_value = 0.58
        nt.links.new(geom.outputs["Position"], n1.inputs["Vector"])

        n2 = nt.nodes.new("ShaderNodeTexNoise")
        n2.inputs["Scale"].default_value = 2.8
        n2.inputs["Detail"].default_value = 7.0
        n2.inputs["Roughness"].default_value = 0.62
        nt.links.new(geom.outputs["Position"], n2.inputs["Vector"])

        mix_h = nt.nodes.new("ShaderNodeMix")
        mix_h.data_type = "FLOAT"
        mix_h.inputs[0].default_value = 0.42
        nt.links.new(n1.outputs["Fac"], mix_h.inputs[2])
        nt.links.new(n2.outputs["Fac"], mix_h.inputs[3])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.34
        bump.inputs["Distance"].default_value = 0.12
        nt.links.new(mix_h.outputs[0], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        col_mix = nt.nodes.new("ShaderNodeMix")
        col_mix.data_type = "RGBA"
        nt.links.new(n1.outputs["Fac"], col_mix.inputs[0])
        col_mix.inputs[6].default_value = (0.008, 0.052, 0.088, 1.0)
        col_mix.inputs[7].default_value = (0.018, 0.125, 0.155, 1.0)
        nt.links.new(col_mix.outputs[2], bsdf.inputs["Base Color"])

        bsdf.inputs["Roughness"].default_value = 0.055
        bsdf.inputs["IOR"].default_value = 1.333
        if bsdf.inputs.get("Specular IOR Level") is not None:
            bsdf.inputs["Specular IOR Level"].default_value = 0.68
        if bsdf.inputs.get("Coat Weight") is not None:
            bsdf.inputs["Coat Weight"].default_value = 0.40
            bsdf.inputs["Coat Roughness"].default_value = 0.03

    mesh.materials.append(wmat)
    obj = bpy.data.objects.new("pelagos_ocean_water", mesh)
    col.objects.link(obj)
    return obj


def _build_terrain_mesh(
    col: bpy.types.Collection,
    name: str,
    height_fn,
    mat: bpy.types.Material,
    size: float = 280.0,
    sub: int = 96,
) -> bpy.types.Object:
    bm = bmesh.new()
    half = size * 0.5
    step = size / sub
    grid = []
    for iy in range(sub + 1):
        y = -half + iy * step
        row = []
        for ix in range(sub + 1):
            x = -half + ix * step
            z = float(height_fn(x, y))
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for iy in range(sub):
        for ix in range(sub):
            bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.shade_smooth()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def _place_alien_rock_outcrops(
    col: bpy.types.Collection,
    positions: list[tuple[float, float, float, float]],
    biome: str = "arden",
) -> None:
    """Adds sculpted craggy alien basalt/limestone rock outcrops framing background hills (zero toy cones!)."""
    rock_mat = pbr.get_layered_material(
        f"HS2_{biome}_OutcropRock", "cliff_rock",
        tint=(0.48, 0.54, 0.62) if biome == "vesper" else (0.46, 0.44, 0.36),
        climate="arctic" if biome == "vesper" else "temperate",
        climate_amount=0.82 if biome == "vesper" else 0.36,
        wealth=0.45, wear=0.65, uv_scale=0.35, triplanar=True, bump_strength=1.25,
    )
    bm = bmesh.new()
    for idx, (px, py, pz, sc) in enumerate(positions):
        # Asymmetric faceted craggy monolith boulder displaced with deterministic strata noise
        res = bmesh.ops.create_icosphere(
            bm, subdivisions=3, radius=1.8 * sc,
            matrix=Matrix.Translation(Vector((px, py, pz + 0.85 * sc)))
            @ Euler((0.12 * (idx % 3), -0.10 * ((idx + 1) % 3), idx * 0.9), "XYZ").to_matrix().to_4x4()
            @ Matrix.Diagonal((1.45, 0.95, 0.72 + 0.25 * (idx % 3), 1.0)),
        )
        for v in res["verts"]:
            p = v.co
            strata = 0.26 * math.sin(p.z * 2.1 + idx) + 0.18 * math.cos(p.x * 0.9 - p.y * 1.1)
            ridge = 0.18 * abs(math.sin(p.x * 1.6 + p.y * 1.3))
            v.co += Vector((p.x - px, p.y - py, (p.z - pz) * 0.6)).normalized() * ((strata + ridge) * sc)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{biome}_rock_outcrops")
    bm.to_mesh(mesh)
    bm.free()
    mesh.shade_smooth()
    mesh.materials.append(rock_mat)
    obj = bpy.data.objects.new(f"{biome}_rock_outcrops", mesh)
    col.objects.link(obj)


# ==============================================================================================
# 3. Shared Modular Hab-Pod + Navigable Geodesic Bio-Dome Complex Assembler
# ==============================================================================================

def place_hab_and_biodome_complex(
    cache: Hs2ComponentCache,
    col: bpy.types.Collection,
    origin: tuple[float, float, float],
    biome: str = "pelagos",
    include_interiors: bool = True,
    with_solar_sails: bool = True,
) -> list[bpy.types.Object]:
    """Places a 100% modular, watertight, walkable Drop-Hab (12m x 8m) directly linked into a
    soaring 16m x 8m x 7.2m Geodesic Bio-Dome via open octagonal airlock portal!

    Local coordinates relative to `origin`:
      - Hab Living Module:  X in [-14.0, -2.0], Y in [-4.0, +4.0], Z in [0.0, 3.6]
      - Airlock Portal:     X = -2.0, Y = 0.0 (2.40m x 2.82m open portal!)
      - Geodesic Bio-Dome:  X in [-2.0, +14.0], Y in [-4.0, +4.0], Z in [0.0, 7.2]
    """
    ox, oy, oz = origin
    placed: list[bpy.types.Object] = []

    def P(comp: str, lx: float, ly: float, lz: float = 0.0, yaw: float = 0.0) -> bpy.types.Object:
        o = cache.place(col, comp, (ox + lx, oy + ly, oz + lz), yaw_deg=yaw, biome=biome)
        placed.append(o)
        return o

    # ---- A. HAB LIVING MODULE (3 bays along X: -12, -8, -4; 8.0m wide Y: -4..+4) ----
    # 1. Watertight interior deck floor tiles (2 x 3 = 6 tiles)
    for bx in (-12.0, -8.0, -4.0):
        for by in (-2.0, 2.0):
            P("hs2_int_deck_floor_4m", bx, by, 0.0, yaw=0.0)

    # 2. North Wall (Y = +4.0, exterior faces +Y toward scenic ocean/hills!)
    P("hs2_hab_rib_shell_4m", -12.0, 4.0, 0.0, yaw=0.0)
    P("hs2_hab_viewport_bay_4m", -8.0, 4.0, 0.0, yaw=0.0)
    P("hs2_hab_viewport_bay_4m", -4.0, 4.0, 0.0, yaw=0.0)

    # 3. South Wall (Y = -4.0, exterior faces -Y toward deck/courtyard, yaw=180!)
    P("hs2_hab_rib_shell_4m", -12.0, -4.0, 0.0, yaw=180.0)
    P("hs2_hab_airlock_portal_4m", -8.0, -4.0, 0.0, yaw=180.0)
    P("hs2_hab_viewport_bay_4m", -4.0, -4.0, 0.0, yaw=180.0)

    # 4. West Endcap Wall (X = -14.0, exterior faces -X, yaw=+90!)
    P("hs2_hab_endcap_bulkhead_4m", -14.0, -2.0, 0.0, yaw=90.0)
    P("hs2_hab_endcap_bulkhead_4m", -14.0, 2.0, 0.0, yaw=90.0)

    # 5. Vaulted Aerospace Roof + Cantilevered Solar Collector Sails (Z = +3.60)
    if with_solar_sails:
        for bx in (-12.0, -8.0, -4.0):
            P("hs2_hab_roof_solar_sail_4m", bx, 0.0, GRID_H, yaw=0.0)

    # 6. Seam-Covering Curved Interior Arch Ribs (warm indirect LED coves!)
    for rx in (-13.68, -10.0, -6.0, -2.32):
        P("hs2_int_curved_rib_frame", rx, 0.0, 0.0, yaw=0.0)

    # 7. Lived-In Sci-Fi Interior Furnishings (100% navigable, zero clipping, wide unobstructed sightline!)
    if include_interiors:
        # Built-in crew sleeping pod tucked cleanly against North-West composite shell
        P("hs2_int_living_alcove_4m", -11.85, 3.04, 0.0, yaw=0.0)
        # Sleek frontier synthetic galley & water-reclamation station against South-West wall
        P("hs2_int_galley_recycler_4m", -11.85, -3.22, 0.0, yaw=180.0)
        # Hero warm-timber-topped sci-fi colony hub table + glowing holo-pad + 4 matte seats
        P("hs2_int_colony_hub_table", -6.20, 0.55, 0.0, yaw=0.0)
        # Curved Life-Support & Hydroponic Telemetry Console (3 crisp PIL UI screens angled toward West camera!)
        P("hs2_int_life_support_console", -3.85, -2.35, 0.0, yaw=-132.0)

    # ---- B. DIRECT WALKABLE AIRLOCK PORTAL INTO SOARING GEODESIC BIO-DOME ----
    P("hs2_biodome_portal_8m", -2.0, 0.0, 0.0, yaw=0.0)

    # 4 Geodesic Bio-Dome Arch Bays (X = 0, 4, 8, 12 -> 16m long x 8m wide x 7.2m tall!)
    for dx in (0.0, 4.0, 8.0, 12.0):
        P("hs2_biodome_arch_8m", dx, 0.0, 0.0, yaw=0.0)
    # Far East Geodesic Airlock Portal opening onto outer deck
    P("hs2_biodome_portal_8m", 14.0, 0.0, 0.0, yaw=180.0)

    # ---- C. VERTICAL AEROPONIC FARM TOWERS INSIDE THE BIO-DOME ----
    if include_interiors:
        for tx in (0.2, 3.8, 7.4, 11.0):
            P("hs2_int_aeroponic_tower", tx, 2.32, 0.0, yaw=0.0)
        for tx in (0.2, 3.8, 7.4):
            P("hs2_int_aeroponic_tower", tx, -2.32, 0.0, yaw=180.0)
        # Sleek cantilevered loft observation stair tucked cleanly in the far South-East bay!
        P("hs2_int_loft_stair_4m", 11.2, -2.45, 0.0, yaw=-90.0)
        # Bio-Dome atmospheric & nutrient telemetry workstation near far portal (angled toward West aisle camera!)
        P("hs2_int_life_support_console", 12.1, 1.35, 0.0, yaw=-52.0)

    return placed


def place_compact_hab_pod(
    cache: Hs2ComponentCache,
    col: bpy.types.Collection,
    origin: tuple[float, float, float],
    biome: str = "pelagos",
    yaw_deg: float = 0.0,
    with_canopy: bool = True,
) -> list[bpy.types.Object]:
    """Places a compact 8m x 8m secondary orbital drop-hab pod with solar sails & optional weather canopy."""
    ox, oy, oz = origin
    rot = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ").to_matrix()
    placed: list[bpy.types.Object] = []

    def P(comp: str, lx: float, ly: float, lz: float = 0.0, lyaw: float = 0.0) -> bpy.types.Object:
        wp = Vector((ox, oy, oz)) + (rot @ Vector((lx, ly, lz)))
        o = cache.place(col, comp, tuple(wp), yaw_deg=yaw_deg + lyaw, biome=biome)
        placed.append(o)
        return o

    # Floor
    for bx in (-2.0, 2.0):
        for by in (-2.0, 2.0):
            P("hs2_int_deck_floor_4m", bx, by, 0.0)
    # Walls
    P("hs2_hab_viewport_bay_4m", -2.0, 4.0, 0.0, 0.0)
    P("hs2_hab_rib_shell_4m", 2.0, 4.0, 0.0, 0.0)
    P("hs2_hab_airlock_portal_4m", -2.0, -4.0, 0.0, 180.0)
    P("hs2_hab_viewport_bay_4m", 2.0, -4.0, 0.0, 180.0)
    P("hs2_hab_endcap_bulkhead_4m", -4.0, -2.0, 0.0, 90.0)
    P("hs2_hab_endcap_bulkhead_4m", -4.0, 2.0, 0.0, 90.0)
    P("hs2_hab_endcap_bulkhead_4m", 4.0, -2.0, 0.0, -90.0)
    P("hs2_hab_endcap_bulkhead_4m", 4.0, 2.0, 0.0, -90.0)
    # Solar sail vaulted roofs
    P("hs2_hab_roof_solar_sail_4m", -2.0, 0.0, GRID_H, 0.0)
    P("hs2_hab_roof_solar_sail_4m", 2.0, 0.0, GRID_H, 0.0)
    # Interior curved rib + partition arch inside secondary hab pod
    P("hs2_int_curved_rib_frame", 0.0, 0.0, 0.0, 0.0)
    P("hs2_int_partition_arch_4m", 0.0, 1.8, 0.0, 90.0)
    if with_canopy:
        P("hs2_cantilever_canopy_4m", 2.0, -4.18, 0.0, 180.0)
    return placed


# ==============================================================================================
# 4. Settlement 1: PELAGOS TIDEWATCH — Monumental Offshore Sci-Fi Hydro-Arcology
# ==============================================================================================

def compose_pelagos_arcology(
    cache: Hs2ComponentCache,
    col: bpy.types.Collection,
) -> dict[str, Any]:
    """Composes the Pelagos Tidewatch Offshore Hydro-Arcology above shimmering coastal ocean swells."""
    biome = "pelagos"
    water_z = -6.8
    placed: list[bpy.types.Object] = []

    def P(comp: str, x: float, y: float, z: float = 0.0, yaw: float = 0.0) -> bpy.types.Object:
        o = cache.place(col, comp, (x, y, z), yaw_deg=yaw, biome=biome)
        placed.append(o)
        return o

    # 1. Shimmering Teal Coastal Ocean + Dramatic Distant Volcanic Sea-Stacks & Rocky Headland
    _build_ocean_water_mesh(col, water_z=water_z, size=360.0, sub=90)
    rock_mat = pbr.get_layered_material(
        "HS2_Pelagos_SeaStackRock", "cliff_rock",
        tint=(0.38, 0.42, 0.44), climate="temperate", climate_amount=0.32,
        wealth=0.40, wear=0.65, uv_scale=0.14, triplanar=True, bump_strength=1.25,
    )

    def _pelagos_seabed(x: float, y: float) -> float:
        # Deep seabed under the offshore rig, framed along the distant +Y horizon by dramatic
        # craggy volcanic basalt archipelago cliffs & asymmetric sea-stacks (zero smooth cones!)
        base = -15.2
        # Distant elongated volcanic island ridge far left-back
        d1 = math.hypot((x + 68.0) * 0.45, (y - 96.0) * 0.85)
        s1 = max(0.0, 1.0 - d1 / 46.0) ** 1.35 * 34.0
        # Asymmetric jagged volcanic sea-cliff far right-back
        d2 = math.hypot((x - 62.0) * 0.52, (y - 102.0) * 0.82)
        s2 = max(0.0, 1.0 - d2 / 42.0) ** 1.40 * 30.0
        # Low distant headland shelf center-far horizon
        d3 = math.hypot((x - 4.0) * 0.35, (y - 118.0) * 0.90)
        s3 = max(0.0, 1.0 - d3 / 38.0) ** 1.45 * 22.0
        m = s1 + s2 + s3
        if m > 1.0:
            # Multi-octave craggy ridged strata for authentic basalt sea-cliff silhouettes!
            crag = (
                (1.0 - abs(math.sin(x * 0.08 + y * 0.06))) * 6.5
                + (1.0 - abs(math.cos(x * 0.17 - y * 0.13))) * 3.2
                + math.sin(x * 0.29 + y * 0.23) * 1.4
            ) * min(1.0, m / 14.0)
            return base + m + crag
        return base

    _build_terrain_mesh(col, "pelagos_seabed_stacks", _pelagos_seabed, rock_mat, size=340.0, sub=96)

    # 2. Main Offshore Arcology Platform Grid (8.0m x 8.0m cantilevered decks at Z = 0.0)
    # Spans X in [-16, +24], Y in [-12, +12] -> massive sci-fi offshore oil-rig / Kamino arcology scale!
    deck_coords = [
        (-12.0, -4.0), (-4.0, -4.0), (4.0, -4.0), (12.0, -4.0), (20.0, -4.0),
        (-12.0,  4.0), (-4.0,  4.0), (4.0,  4.0), (12.0,  4.0), (20.0,  4.0),
        (-4.0, -12.0), (4.0, -12.0), (12.0, -12.0),
    ]
    for dx, dy in deck_coords:
        P("hs2_arcology_deck_8m", dx, dy, 0.0)

    # 3. Colossal Angled Offshore Stilt Legs (-16m plunging deep into ocean swells!)
    stilt_coords = [
        (-14.5, -6.5), (-4.0, -14.5), (12.0, -14.5), (22.5, -6.5),
        (-14.5,  6.5), (0.0,   6.5), (12.0,   6.5), (22.5,  6.5),
        (4.0,   -4.0), (-24.5, -14.5), (-15.5, -14.5), (-24.5, -5.5), (-15.5, -5.5),
    ]
    for idx, (sx, sy) in enumerate(stilt_coords):
        P("hs2_ocean_stilt_leg_16m", sx, sy, -0.55, yaw=(idx % 4) * 90.0)

    # 4. Dramatic Offshore Hydro-Intake & Tidal-Turbine Desalination Pylons (glowing turquoise water glow!)
    P("hs2_hydro_intake_pylon", 16.5, -15.5, -0.20, yaw=20.0)
    P("hs2_hydro_intake_pylon", -8.8, -14.8, -0.20, yaw=-35.0)
    P("hs2_hydro_intake_pylon", 24.8, 0.0, -0.20, yaw=90.0)

    # 5. Cantilevered Ocean Starport Landing Deck (`PAD 01`, ZERO helicopter 'H'!) + Real 171k-tri Wyvern Starship!
    P("hs2_scifi_pad_16m", -20.0, -10.0, 0.0, yaw=0.0)
    place_hero_wyvern_on_pad(col, (-20.0, -10.0, 0.0), yaw_deg=-28.0, target_length_m=13.8, biome=biome)

    # 6. HERO NAVIGABLE DROP-HAB + SOARING GEODESIC BIO-DOME COMPLEX across the main North deck!
    # Hab spans X in [-10..+2], Bio-Dome spans X in [+2..+18], Y in [0..+8] (North viewports face open ocean!)
    placed.extend(place_hab_and_biodome_complex(cache, col, (4.0, 4.0, 0.0), biome=biome, include_interiors=True))

    # 7. Monumental 3-Tier West Command Spire Wing (Z = +3.60 AND Z = +7.20!) + Pressurized Skywalk Network!
    P("hs2_arcology_deck_8m", -12.0, 4.0, GRID_H)
    P("hs2_ocean_stilt_leg_16m", -15.2, 7.2, GRID_H - 0.6)
    placed.extend(place_compact_hab_pod(cache, col, (-12.0, 4.0, GRID_H), biome=biome, yaw_deg=0.0, with_canopy=False))
    # 3rd-Tier Elevated Control Deck crowning the West Spire (Z = +7.2m — varied monumental heights!)
    placed.extend(place_compact_hab_pod(cache, col, (-12.0, 4.0, GRID_H * 2.0), biome=biome, yaw_deg=90.0, with_canopy=False))
    # Pressurized windowed Skywalk Tube linking West Upper Deck over the courtyard!
    P("hs2_hab_skywalk_tube_4m", -6.0, -4.0, GRID_H, yaw=0.0)
    P("hs2_hab_skywalk_tube_4m", -2.0, -4.0, GRID_H, yaw=0.0)
    # Sleek cantilevered exterior stair climbing from main deck (Z=0) up to upper West deck (Z=3.6)!
    P("hs2_cantilever_stair_8m", -11.5, -2.0, 0.0, yaw=0.0)

    # 8. MONUMENTAL EAST OFFSHORE BIO-PLATFORM (X = +36..+56, Y = +8..+24, Z = +3.6m) linked by skywalk bridge!
    for sx in (26.0, 30.0, 34.0):
        P("hs2_hab_skywalk_tube_4m", sx, 4.0, GRID_H, yaw=0.0)
    for dx in (40.0, 48.0, 56.0):
        for dy in (4.0, 12.0):
            P("hs2_arcology_deck_8m", dx, dy, GRID_H)
    for sx, sy in ((38.0, 2.0), (58.0, 2.0), (38.0, 14.0), (58.0, 14.0), (48.0, 8.0)):
        P("hs2_ocean_stilt_leg_16m", sx, sy, GRID_H - 0.55)
    P("hs2_hydro_intake_pylon", 48.0, -1.5, GRID_H - 0.4)
    # Second Soaring Geodesic Bio-Dome + Drop-Hab Wing on the East Elevated Offshore Platform!
    P("hs2_biodome_portal_8m", 40.0, 10.0, GRID_H, yaw=0.0)
    for dx in (42.0, 46.0, 50.0):
        P("hs2_biodome_arch_8m", dx, 10.0, GRID_H, yaw=0.0)
    P("hs2_biodome_portal_8m", 52.0, 10.0, GRID_H, yaw=180.0)
    placed.extend(place_compact_hab_pod(cache, col, (48.0, 2.0, GRID_H), biome=biome, yaw_deg=180.0, with_canopy=True))
    P("hs2_moisture_water_sphere", 57.0, 3.0, GRID_H, yaw=40.0)
    P("hs2_atmo_wind_spire", 57.5, 13.5, GRID_H, yaw=50.0)

    # 9. DISTANT OFFSHORE EXTRACTOR & WIND-TURBINE RIGS (180-220m world sprawl fading into coastal sunset mist!)
    for rx, ry in ((-54.0, 34.0), (84.0, 42.0)):
        for ddx in (-4.0, 4.0):
            P("hs2_arcology_deck_8m", rx + ddx, ry, 0.0)
            P("hs2_ocean_stilt_leg_16m", rx + ddx, ry, -0.55)
        placed.extend(place_compact_hab_pod(cache, col, (rx, ry, 0.0), biome=biome, yaw_deg=15.0, with_canopy=False))
        P("hs2_hydro_intake_pylon", rx + 9.0, ry - 4.0, -0.20)
        P("hs2_atmo_wind_spire", rx - 7.5, ry + 3.0, 0.0)
        P("hs2_moisture_water_sphere", rx + 6.5, ry + 5.0, 0.0)

    # 10. Lowered Ocean Boat-Dock Landing Stage + Sleek Moored Hydrofoil Skiff (ONLY in ocean water!)
    P("hs2_arcology_deck_8m", 4.0, -19.5, -3.60)
    P("hs2_ocean_stilt_leg_16m", 4.0, -19.5, -4.15)
    P("hs2_cantilever_stair_8m", 4.0, -15.5, -3.60, yaw=0.0)
    P("hs2_hydro_hover_skiff", 11.4, -20.6, water_z + 0.35, yaw=-32.0)

    # 11. High-Concept Frontier Tech Silhouettes (Helical Wind Spires, Moisture Sphere, Holo-Beacons, Drone, Generator!)
    P("hs2_atmo_wind_spire", 22.0, 6.2, 0.0, yaw=15.0)
    P("hs2_atmo_wind_spire", -15.2, 7.2, GRID_H * 2.0, yaw=75.0)
    P("hs2_moisture_water_sphere", 20.5, -5.0, 0.0, yaw=-25.0)
    P("hs2_holo_beacon_totem", -11.5, -12.5, 0.0, yaw=-20.0)
    P("hs2_holo_beacon_totem", 14.5, -11.2, 0.0, yaw=25.0)
    P("hs2_cargo_drone_pad", 5.8, -5.8, 0.0, yaw=18.0)
    P("hs2_external_generator_pod", 12.8, -5.6, 0.0, yaw=90.0)
    P("hs2_cantilever_canopy_4m", 1.8, -0.15, 0.0, yaw=180.0)

    return {
        "scene_id": "pelagos_hydro_arcology",
        "biome": biome,
        "instances": len(placed),
        "unique_meshes": len({o.data.name for o in placed}),
        "total_instanced_tris": sum(cache.tris.get(o.data.name, 0) for o in placed),
        "hab_origin": (4.0, 4.0, 0.0),
    }


# ==============================================================================================
# 5. Settlement 2: ARDEN GREENHOLLOW — Frontier Bio-Colony on Terraced Hillsides
# ==============================================================================================

def compose_arden_colony(
    cache: Hs2ComponentCache,
    col: bpy.types.Collection,
) -> dict[str, Any]:
    """Composes the Arden Greenhollow Frontier Bio-Colony on sculpted sunlit green-ochre hillsides."""
    biome = "arden"
    placed: list[bpy.types.Object] = []

    def P(comp: str, x: float, y: float, z: float = 0.0, yaw: float = 0.0) -> bpy.types.Object:
        o = cache.place(col, comp, (x, y, z), yaw_deg=yaw, biome=biome)
        placed.append(o)
        return o

    # 1. Sculpted Sunlit Alien Foothills Terrain (terraced basin for colony + rolling backdrop ridges!)
    ground_mat = pbr.get_layered_material(
        "HS2_Arden_HillsideGround", "desert_dirt",
        tint=(0.48, 0.56, 0.34), climate="temperate", climate_amount=0.45,
        wealth=0.50, wear=0.50, uv_scale=0.14, triplanar=True, bump_strength=1.05,
    )

    def _arden_height(x: float, y: float) -> float:
        # Flat lower agricultural terrace around y in [-18, +2], gentle terraced rise to z=+3.2 for upper terrace!
        step_up = 3.15 * (1.0 / (1.0 + math.exp(-(y - 4.2) * 0.45)))
        # Distant sweeping sunlit mountain ridges far behind colony (leaves golden sunset sky wide open!)
        d_pk1 = math.hypot((x + 54.0) * 0.45, (y - 92.0) * 0.85)
        pk1 = max(0.0, 1.0 - d_pk1 / 48.0) ** 1.40 * 24.0
        d_pk2 = math.hypot((x - 56.0) * 0.48, (y - 96.0) * 0.82)
        pk2 = max(0.0, 1.0 - d_pk2 / 46.0) ** 1.45 * 22.0
        # Keep foreground approach cleanly sloped below Z=-0.5 for dramatic upward vista!
        fore_dip = max(0.0, (-y - 16.0) / 28.0) * -3.5
        undul = (math.sin(x * 0.065 + y * 0.055) * 1.35 + math.cos(x * 0.12 - y * 0.09) * 0.65)
        flat_mask = min(1.0, max(0.0, (math.hypot(x * 0.65, y) - 24.0) / 14.0))
        return -0.45 + step_up + pk1 + pk2 + fore_dip + undul * (0.14 + 0.86 * flat_mask)

    _build_terrain_mesh(col, "arden_hills_terrain", _arden_height, ground_mat, size=320.0, sub=96)

    # Sculpted craggy highland rock outcrops framing the terraced colony hillsides!
    rock_pts = []
    for tx, ty, sc in (
        (-34, 16, 1.6), (-28, 28, 2.2), (-12, 34, 1.8), (16, 32, 2.1), (32, 20, 1.9),
        (36, 4, 1.5), (-36, -2, 1.5), (28, -16, 1.3), (-24, -22, 1.2), (6, 38, 2.4),
    ):
        rock_pts.append((tx, ty, _arden_height(tx, ty) - 0.5, sc))
    _place_alien_rock_outcrops(col, rock_pts, biome=biome)

    # 2. Sculpted Brutalist Terraced Hillside Foundations (`hs2_terrace_plinth_8m`)
    # Upper Homestead Terrace (Z = +3.60)
    for tx in (-12.0, -4.0, 4.0, 12.0, 20.0):
        P("hs2_terrace_plinth_8m", tx, 10.0, GRID_H)
    # Lower Agricultural & Landing Courtyard Terrace (Z = 0.0)
    for tx in (-4.0, 4.0, 12.0, 20.0):
        P("hs2_terrace_plinth_8m", tx, -4.0, 0.0)
    P("hs2_terrace_plinth_8m", 12.0, -12.0, 0.0)
    P("hs2_terrace_plinth_8m", 20.0, -12.0, 0.0)

    # 3. Upper Terrace HERO Navigable Drop-Hab + Soaring Geodesic Bio-Dome Complex (Z = +3.60)
    placed.extend(place_hab_and_biodome_complex(cache, col, (6.0, 10.0, GRID_H), biome=biome, include_interiors=True))
    # Secondary Drop-Hab Pod on Upper West Terrace linked by pressurized skywalk!
    placed.extend(place_compact_hab_pod(cache, col, (-14.0, 10.0, GRID_H), biome=biome, yaw_deg=0.0, with_canopy=True))
    P("hs2_hab_skywalk_tube_4m", -10.0, 3.8, GRID_H, yaw=0.0)

    # 4. Lower Terrace SECOND Soaring Geodesic Bio-Dome (Twin Bio-Dome Frontier Colony!)
    P("hs2_biodome_portal_8m", 6.0, -4.0, 0.0, yaw=0.0)
    for dx in (8.0, 12.0, 16.0):
        P("hs2_biodome_arch_8m", dx, -4.0, 0.0, yaw=0.0)
    P("hs2_biodome_portal_8m", 18.0, -4.0, 0.0, yaw=180.0)
    for tx in (8.5, 12.0, 15.5):
        P("hs2_int_aeroponic_tower", tx, -1.75, 0.0)
        P("hs2_int_aeroponic_tower", tx, -6.25, 0.0, yaw=180.0)

    # Exterior Cantilevered Stairs climbing between Lower Courtyard (Z=0) and Upper Homestead Terrace (Z=3.6)!
    P("hs2_cantilever_stair_8m", -4.0, 3.6, 0.0, yaw=0.0)
    P("hs2_cantilever_stair_8m", 14.0, 3.6, 0.0, yaw=0.0)

    # 5. Hillside Colonial Starport Landing Pad (`PAD 01`, ZERO helicopter 'H'!) + Real 171k-tri Wyvern Starship!
    P("hs2_scifi_pad_16m", -16.0, -8.0, 0.0, yaw=0.0)
    P("hs2_terrace_plinth_8m", -16.0, -8.0, -0.35)
    place_hero_wyvern_on_pad(col, (-16.0, -8.0, 0.0), yaw_deg=-34.0, target_length_m=13.8, biome=biome)

    # 6. GRAND 3RD-TIER UPPER RIDGE OUTPOST & DISTANT VALLEY SATELLITE BIO-COLONY (~180m Sherman Outpost Sprawl!)
    # Upper Ridge Command Hab Pod stacked at Z = +7.2m on the West-North flank + Skywalk!
    P("hs2_terrace_plinth_8m", -14.0, 22.0, GRID_H * 2.0)
    P("hs2_terrace_plinth_8m", -6.0, 22.0, GRID_H * 2.0)
    placed.extend(place_compact_hab_pod(cache, col, (-10.0, 22.0, GRID_H * 2.0), biome=biome, yaw_deg=12.0, with_canopy=True))
    P("hs2_cantilever_stair_8m", -4.0, 15.8, GRID_H, yaw=0.0)
    # East Valley Satellite Agricultural Bio-Dome & Drop-Hab Cluster (X = +42..+62, Y = +12..+26, Z = +3.6m)!
    for tx in (44.0, 52.0, 60.0):
        P("hs2_terrace_plinth_8m", tx, 16.0, GRID_H)
    P("hs2_biodome_portal_8m", 44.0, 16.0, GRID_H, yaw=0.0)
    for dx in (46.0, 50.0, 54.0):
        P("hs2_biodome_arch_8m", dx, 16.0, GRID_H, yaw=0.0)
    P("hs2_biodome_portal_8m", 56.0, 16.0, GRID_H, yaw=180.0)
    placed.extend(place_compact_hab_pod(cache, col, (38.0, 24.0, GRID_H), biome=biome, yaw_deg=-18.0, with_canopy=True))
    P("hs2_atmo_wind_spire", 62.0, 20.0, GRID_H, yaw=40.0)
    P("hs2_moisture_water_sphere", 40.0, 10.0, GRID_H, yaw=-15.0)
    # Distant Horizon Wind-Turbine & Relay Ridge (far West-North & East-North for true 200m+ depth!)
    for wx, wy in ((-44.0, 32.0), (26.0, 38.0), (68.0, 34.0)):
        wz = _arden_height(wx, wy)
        P("hs2_atmo_wind_spire", wx, wy, wz - 0.25, yaw=25.0)

    # 7. High-Concept Frontier Tech Silhouettes (NO blocky vehicles on PAD 01!)
    P("hs2_atmo_wind_spire", 23.0, 13.5, GRID_H, yaw=20.0)
    P("hs2_atmo_wind_spire", -20.5, 13.2, GRID_H, yaw=-45.0)
    P("hs2_moisture_water_sphere", 22.8, -11.5, 0.0, yaw=30.0)
    P("hs2_holo_beacon_totem", -6.5, -10.5, 0.0, yaw=-25.0)
    P("hs2_holo_beacon_totem", 2.0, 4.8, GRID_H, yaw=10.0)
    P("hs2_cargo_drone_pad", -2.5, -5.2, 0.0, yaw=35.0)
    P("hs2_external_generator_pod", 11.5, -13.2, 0.0, yaw=15.0)

    return {
        "scene_id": "arden_colony_homestead",
        "biome": biome,
        "instances": len(placed),
        "unique_meshes": len({o.data.name for o in placed}),
        "total_instanced_tris": sum(cache.tris.get(o.data.name, 0) for o in placed),
        "hab_origin": (6.0, 10.0, GRID_H),
    }


# ==============================================================================================
# 6. Settlement 3: VESPER TIMBERLINE — Arctic Bio-Outpost in Blue-Hour Polar Twilight
# ==============================================================================================

def compose_vesper_outpost(
    cache: Hs2ComponentCache,
    col: bpy.types.Collection,
) -> dict[str, Any]:
    """Composes the Vesper Timberline Arctic Bio-Outpost from the exact same 30 high-poly sci-fi parts."""
    biome = "vesper"
    placed: list[bpy.types.Object] = []

    def P(comp: str, x: float, y: float, z: float = 0.0, yaw: float = 0.0) -> bpy.types.Object:
        o = cache.place(col, comp, (x, y, z), yaw_deg=yaw, biome=biome)
        placed.append(o)
        return o

    # 1. Dramatic Snow-Drifted Alpine Ridge & Towering Misty Snow-Capped Peaks Backdrop!
    snow_mat = pbr.get_layered_material(
        "HS2_Vesper_SnowTerrain", "cliff_rock",
        tint=(0.66, 0.74, 0.84), climate="arctic", climate_amount=0.88,
        wealth=0.60, wear=0.35, uv_scale=0.14, triplanar=True, bump_strength=1.12,
    )

    def _vesper_height(x: float, y: float) -> float:
        # Sheltered snowy outpost terrace around center + jagged soaring snow-capped alpine peaks along far horizon!
        shelf = 3.10 * (1.0 / (1.0 + math.exp(-(y - 3.5) * 0.45)))
        # Dramatic jagged alpine mountain peaks far behind the outpost (leaves polar twilight sky visible!)
        d_pk1 = math.hypot((x + 52.0) * 0.52, (y - 98.0) * 0.72)
        pk1 = max(0.0, 1.0 - d_pk1 / 48.0) ** 1.35 * 36.0
        d_pk2 = math.hypot((x - 48.0) * 0.50, (y - 102.0) * 0.70)
        pk2 = max(0.0, 1.0 - d_pk2 / 52.0) ** 1.40 * 40.0
        d_pk3 = math.hypot((x - 4.0) * 0.65, (y - 116.0) * 0.78)
        pk3 = max(0.0, 1.0 - d_pk3 / 44.0) ** 1.40 * 32.0
        peaks = pk1 + pk2 + pk3
        crag = ((1.0 - abs(math.sin(x * 0.08 + y * 0.07))) * 4.5) * min(1.0, peaks / 18.0)
        drift = math.sin(x * 0.08 + y * 0.06) * 1.1 + math.cos(x * 0.16 - y * 0.12) * 0.55
        flat_mask = min(1.0, max(0.0, (math.hypot(x * 0.72, y) - 22.0) / 14.0))
        fore_drop = max(0.0, (-y - 16.0) / 26.0) * -3.5
        return -0.45 + shelf + peaks + crag + fore_drop + drift * (0.14 + 0.86 * flat_mask)

    _build_terrain_mesh(col, "vesper_alpine_peaks", _vesper_height, snow_mat, size=320.0, sub=96)

    # Frost-capped craggy alpine basalt outcrops framing the snowy outpost perimeter
    rock_pts = []
    for tx, ty, sc in (
        (-32, 14, 1.8), (-26, 26, 2.2), (28, 22, 2.0), (34, 8, 1.7),
        (-34, -2, 1.5), (24, -14, 1.4), (-16, 30, 2.0), (14, 32, 2.1),
    ):
        rock_pts.append((tx, ty, _vesper_height(tx, ty) - 0.5, sc))
    _place_alien_rock_outcrops(col, rock_pts, biome=biome)

    # 2. Snow-Blanketed Brutalist Terrace Foundations
    for tx in (-12.0, -4.0, 4.0, 12.0, 20.0):
        P("hs2_terrace_plinth_8m", tx, 9.0, GRID_H)
    for tx in (-4.0, 4.0, 12.0):
        P("hs2_terrace_plinth_8m", tx, -4.0, 0.0)

    # 3. Main Arctic Drop-Hab + Blazing Warm Glowing Winter Geodesic Bio-Dome (Z = +3.60)
    placed.extend(place_hab_and_biodome_complex(cache, col, (5.0, 9.0, GRID_H), biome=biome, include_interiors=True))
    # Sheltered Secondary Research Drop-Hab Pod on Lower East Shelf linked via pressurized skywalk & stair!
    placed.extend(place_compact_hab_pod(cache, col, (8.0, -4.0, 0.0), biome=biome, yaw_deg=0.0, with_canopy=True))
    P("hs2_hab_skywalk_tube_4m", -11.5, 9.0, GRID_H, yaw=0.0)
    P("hs2_cantilever_stair_8m", -3.0, 2.8, 0.0, yaw=0.0)

    # 4. Snow-Dusted Polar Landing Pad (`PAD 01`, ZERO helicopter 'H'!) + Real 171k-tri Wyvern Starship!
    P("hs2_scifi_pad_16m", -15.5, -7.5, 0.0, yaw=0.0)
    P("hs2_terrace_plinth_8m", -15.5, -7.5, -0.35)
    place_hero_wyvern_on_pad(col, (-15.5, -7.5, 0.0), yaw_deg=-32.0, target_length_m=13.8, biome=biome)

    # 5. EXPANDED SNOWBOUND ARCTIC RESEARCH RIDGE & SATELLITE BIO-DOME (~180m Polar Colony Sprawl!)
    P("hs2_terrace_plinth_8m", -14.0, 21.0, GRID_H * 2.0)
    placed.extend(place_compact_hab_pod(cache, col, (-14.0, 21.0, GRID_H * 2.0), biome=biome, yaw_deg=15.0, with_canopy=False))
    for tx in (34.0, 42.0, 50.0):
        P("hs2_terrace_plinth_8m", tx, 15.0, GRID_H)
    P("hs2_biodome_portal_8m", 36.0, 15.0, GRID_H, yaw=0.0)
    for dx in (38.0, 42.0, 46.0):
        P("hs2_biodome_arch_8m", dx, 15.0, GRID_H, yaw=0.0)
    P("hs2_biodome_portal_8m", 48.0, 15.0, GRID_H, yaw=180.0)
    P("hs2_atmo_wind_spire", 53.0, 19.0, GRID_H, yaw=40.0)
    P("hs2_holo_beacon_totem", 31.0, 12.0, GRID_H, yaw=-15.0)
    for wx, wy in ((-38.0, 30.0), (26.0, 36.0)):
        P("hs2_atmo_wind_spire", wx, wy, _vesper_height(wx, wy) - 0.3, yaw=15.0)

    # 6. Arctic Frontier Tech (Piercing Cyan Holo-Beacons, Wind Spires, Thermal Water Sphere, Reactor!)
    P("hs2_atmo_wind_spire", 21.8, 12.5, GRID_H, yaw=30.0)
    P("hs2_atmo_wind_spire", -18.5, 11.5, GRID_H, yaw=-35.0)
    P("hs2_moisture_water_sphere", 16.5, -5.2, 0.0, yaw=40.0)
    P("hs2_holo_beacon_totem", -6.0, -9.8, 0.0, yaw=-15.0)
    P("hs2_holo_beacon_totem", 14.8, 1.5, GRID_H, yaw=20.0)
    P("hs2_cargo_drone_pad", -2.2, -5.5, 0.0, yaw=25.0)
    P("hs2_external_generator_pod", 1.8, -9.8, 0.0, yaw=0.0)

    return {
        "scene_id": "vesper_arctic_outpost",
        "biome": biome,
        "instances": len(placed),
        "unique_meshes": len({o.data.name for o in placed}),
        "total_instanced_tris": sum(cache.tris.get(o.data.name, 0) for o in placed),
        "hab_origin": (5.0, 9.0, GRID_H),
    }
