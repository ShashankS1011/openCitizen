"""Grand-Scale 400m x 300m Mega-Refinery, Smelter & Intermodal Starport Composer (`refinery_v2`).

Composes:
  1. `compose_megarefinery_complex(scene, cache, biome)` — Full 400m x 300m sprawling industrial
     mega-refinery, 85-112m catalytic cracking & smelter tower skyline, spherical cryo-tank farm,
     silo batteries, elevated multi-tier pipe viaducts, heat-exchanger banks, intermodal cargo
     apron with 24m straddle gantry cranes, stacked ISO container canyons, floodlight towers,
     and real sculpted 171k-tri Wyvern V4.5 freighter starships docked on PAD 01 & PAD 02!
     Supports all 3 planetary biomes: `cinder` (volcanic dusk), `hale` (arctic cryo), `kharis` (desert).
  2. `compose_navigable_smelter_hall(scene, cache, biome)` — Watertight 16m x 32m x 12.6m cathedral-scale
     navigable smelter & cargo transfer hall with vaulted trusses, travelling crane, blazing plasma-smelter
     core, multi-level catwalks & stairs, parted freight blast gate, pallet loaders & cantilevered control deck.
  3. `compose_control_deck_vista(scene, cache, biome)` — Elevated panoramic canted-glass Refinery & Cargo
     Logistics Control Deck stocked with `ui_screens_atlas.png` multi-screen consoles & matte ergonomic chairs,
     looking straight out through armored glass onto the glowing smelter hall, straddle cranes & cracking stacks!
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
from mathutils import Euler, Vector  # noqa: E402

from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import refinery_v2_components as rf2  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

WYVERN_GLB = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4", "ship.glb")


# ==============================================================================================
# 1. Fast Instanced Component Cache with Biome Material Swapping
# ==============================================================================================

class Rf2ComponentCache:
    """Caches all 24 high-density refinery_v2 meshes once and places fast linked instances
    with per-object Cycles PBR biome overrides."""

    def __init__(self, base_biome: str = "cinder"):
        self.base_biome = base_biome
        self.meshes: dict[str, bpy.types.Mesh] = {}
        self.slots: dict[str, list[str]] = {}
        self.interior: dict[str, bool] = {}
        self.tris: dict[str, int] = {}
        self.meta: dict[str, dict[str, Any]] = {}

    def get_mesh(self, name: str) -> bpy.types.Mesh:
        if name in self.meshes:
            return self.meshes[name]
        obj, col_obj, meta = rf2.build_component(name, biome=self.base_biome)
        mesh = obj.data
        mesh.use_fake_user = True
        self.meshes[name] = mesh
        self.slots[name] = list(meta["slots"])
        self.interior[name] = bool(meta["interior"])
        self.tris[name] = int(meta["tris"])
        self.meta[name] = meta
        bpy.data.objects.remove(obj, do_unlink=True)
        if col_obj is not None:
            cm = col_obj.data
            bpy.data.objects.remove(col_obj, do_unlink=True)
            bpy.data.meshes.remove(cm)
        return mesh

    def place(
        self,
        col: bpy.types.Collection,
        name: str,
        loc: tuple[float, float, float],
        *,
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
        biome: str = "cinder",
        interior_override: bool | None = None,
        label: str | None = None,
    ) -> bpy.types.Object:
        mesh = self.get_mesh(name)
        obj = bpy.data.objects.new(label or name, mesh)
        obj.location = Vector(loc)
        obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
        obj.scale = Vector(scale)
        col.objects.link(obj)

        use_int = self.interior[name] if interior_override is None else interior_override
        if biome != self.base_biome or use_int != self.interior[name]:
            slot_names = self.slots[name]
            for idx, sname in enumerate(slot_names):
                if idx < len(obj.material_slots):
                    obj.material_slots[idx].link = "OBJECT"
                    obj.material_slots[idx].material = rf2.get_rf2_material(sname, biome=biome, interior=use_int)
        return obj


# ==============================================================================================
# 2. Real Sculpted 171k-Tri Wyvern V4.5 Hero Starship Importer (ZERO Blocky Ships!)
# ==============================================================================================

def import_wyvern_freighter(
    col: bpy.types.Collection,
    pad_center: tuple[float, float, float],
    *,
    yaw_deg: float = -30.0,
    target_length_m: float = 17.5,
    biome: str = "cinder",
    tag: str = "WyvernFreight",
    livery: str = "industrial",
) -> list[bpy.types.Object]:
    """Imports our real sculpted 171k-tri Wyvern V4.5 (`ship_v4/ship.glb`) cleanly grounded
    onto a refinery starport cargo pad with satin-matte aerospace Cycles PBR shaders!"""
    if not os.path.exists(WYVERN_GLB):
        print(f"[refinery_v2_composer] WARNING: Wyvern GLB not found at {WYVERN_GLB}", flush=True)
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

    # Satin-matte aerospace industrial freighter PBR slots (ZERO diamond plate!)
    mat_hull = rf2.get_rf2_material("rf2_steel_cream" if livery == "industrial" else "rf2_steel_alt", biome=biome)
    mat_sec = rf2.get_rf2_material("rf2_steel_hull", biome=biome)
    mat_dark = rf2.get_rf2_material("rf2_gunmetal", biome=biome)
    mat_trim = rf2.get_rf2_material("rf2_steel_accent" if livery == "industrial" else "rf2_hazard_yellow", biome=biome)
    mat_glass = rf2.get_rf2_material("rf2_glass_armored", biome=biome)
    mat_glow = rf2.get_rf2_material("rf2_emissive_cyan", biome=biome)
    mat_amber = rf2.get_rf2_material("rf2_emissive_amber", biome=biome)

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
                slot.material = mat_sec
            elif any(k in mname for k in ("dark", "armor", "gear", "gun", "vent", "int", "mech", "metal", "rubber", "grate")):
                slot.material = mat_dark
            else:
                slot.material = mat_hull

    pts = [o.matrix_world @ Vector(c) for o in mesh_objs for c in o.bound_box]
    bmin = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    bmax = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ext = bmax - bmin
    sc = target_length_m / max(ext.x, ext.y, 1e-3)

    root = bpy.data.objects.new(f"{tag}_{biome}", None)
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
    print(f"[refinery_v2_composer] Docked real 171k-tri Wyvern ({tag}) at {pad_center} (scale={sc:.3f})", flush=True)
    return [root] + imported


# ==============================================================================================
# 3. Sculpted 640m x 560m Planetary Industrial Basin & Dramatic Perimeter Ridges
# ==============================================================================================

def _smoothstep(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / max(e1 - e0, 1e-5)))
    return t * t * (3.0 - 2.0 * t)


def _ridged_fbm(x: float, y: float) -> float:
    """Multi-octave sharp ridged noise for craggy volcanic calderas, alpine peaks & desert mesas."""
    acc = 0.0
    amp = 1.0
    freq = 0.011
    for oct_i in range(4):
        ang = oct_i * 0.72
        ca, sa = math.cos(ang), math.sin(ang)
        rx = x * ca - y * sa
        ry = x * sa + y * ca
        v = math.sin(rx * freq + math.cos(ry * freq * 1.15) * 0.9) * math.cos(ry * freq * 0.88 - math.sin(rx * freq * 0.7) * 0.8)
        ridge = 1.0 - abs(v)
        acc += (ridge * ridge) * amp
        freq *= 2.15
        amp *= 0.46
    return acc


def _terrain_height(x: float, y: float, biome: str) -> float:
    # Keep central 250m x 220m refinery & starport apron basin flat at Z=-0.08m
    bx = _smoothstep(126.0, 225.0, abs(x))
    by_n = _smoothstep(138.0, 240.0, y)
    by_s = _smoothstep(120.0, 220.0, -y) * 0.16
    rim = max(bx, by_n, by_s)

    rf = _ridged_fbm(x + 37.0, y - 19.0)
    detail = math.sin(x * 0.065 + y * 0.052) * 3.5 + math.cos(x * 0.12 - y * 0.11) * 1.8

    if biome == "cinder":
        # Craggy jagged volcanic basalt caldera walls & sharp spire ridges
        return -0.08 + rim * (14.0 + rf * 56.0 + detail) + by_n * (24.0 + rf * 34.0)
    if biome == "hale":
        # Sharp glaciated alpine peaks & jagged snow ridges
        return -0.08 + rim * (12.0 + rf * 64.0 + detail) + by_n * (26.0 + rf * 40.0)
    # kharis: stepped stratified desert sandstone mesas & canyon walls
    raw = rim * (12.0 + rf * 44.0) + by_n * (18.0 + rf * 28.0)
    step_h = 8.5
    stepped = math.floor(raw / step_h) * step_h + _smoothstep(1.2, step_h - 0.8, raw % step_h) * step_h
    return -0.08 + stepped + rim * detail * 0.45


def build_planetary_basin(col: bpy.types.Collection, biome: str) -> bpy.types.Object:
    """Builds a sculpted 720m x 640m planetary terrain with sharp craggy ridges and real scanned PBR."""
    nx, ny = 124, 112
    w, d = 720.0, 640.0
    y_off = 65.0

    bm = bmesh.new()
    verts = []
    for iy in range(ny + 1):
        row = []
        y = -d * 0.5 + y_off + d * iy / ny
        for ix in range(nx + 1):
            x = -w * 0.5 + w * ix / nx
            z = _terrain_height(x, y, biome)
            row.append(bm.verts.new(Vector((x, y, z))))
        verts.append(row)

    for iy in range(ny):
        for ix in range(nx):
            f = bm.faces.new([verts[iy][ix], verts[iy][ix + 1], verts[iy + 1][ix + 1], verts[iy + 1][ix]])
            f.smooth = True

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"RF2_Terrain_{biome}")
    bm.to_mesh(mesh)
    bm.free()

    if biome == "cinder":
        tmat = pbr.get_layered_material(
            f"RF2_TerrainMat_{biome}", "cliff_rock", tint=(0.12, 0.11, 0.12),
            climate="volcanic", climate_amount=0.52, wealth=0.15, wear=0.82,
            uv_scale=0.055, bump_strength=1.35,
        )
    elif biome == "hale":
        tmat = pbr.get_layered_material(
            f"RF2_TerrainMat_{biome}", "cliff_rock", tint=(0.56, 0.64, 0.74),
            climate="arctic", climate_amount=0.84, wealth=0.50, wear=0.35,
            uv_scale=0.055, bump_strength=1.25,
        )
    else:
        tmat = pbr.get_layered_material(
            f"RF2_TerrainMat_{biome}", "red_cliff_rock", tint=(0.82, 0.54, 0.34),
            climate="arid", climate_amount=0.68, wealth=0.25, wear=0.74,
            uv_scale=0.055, bump_strength=1.35,
        )
    mesh.materials.append(tmat)
    obj = bpy.data.objects.new(f"RF2_Terrain_{biome}", mesh)
    col.objects.link(obj)
    return obj


def _add_sky_pipe_bridge(
    col: bpy.types.Collection,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    biome: str = "cinder",
    tag: str = "SkyPipeBridge",
) -> bpy.types.Object:
    """Builds a clean tower-to-tower high-altitude truss & multi-pipe sky-bridge with ZERO dangling legs!"""
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    span = d.length
    mid = (v0 + v1) * 0.5
    yaw = math.atan2(d.y, d.x)

    b = rf2.Rf2Builder(tag, interior=False)
    bays = max(4, int(span / 3.0))
    for sy in (-1.45, 1.45):
        b.add_warren_truss((-span * 0.5, sy, 0.0), (span * 0.5, sy, 0.0), 0.45, 2.0, bays, "rf2_gunmetal", gusset_mat="rf2_steel_accent")
    # 4 heavy pressurized transfer pipes running cleanly across the sky-truss!
    for py, pz, rad, pmat in (
        (-0.85, -0.35, 0.38, "rf2_steel_hull"),
        ( 0.85, -0.35, 0.38, "rf2_steel_hull"),
        (-0.55,  0.58, 0.26, "rf2_copper_pipe"),
        ( 0.55,  0.58, 0.26, "rf2_raw_steel"),
    ):
        b.add_tube((-span * 0.5, py, pz), (span * 0.5, py, pz), rad, pmat, segs=14, bucket="pipe")
        n_fl = max(3, int(span / 5.0))
        for fi in range(n_fl):
            fx = -span * 0.44 + span * 0.88 * fi / max(1, n_fl - 1)
            b.add_tube((fx - 0.12, py, pz), (fx + 0.12, py, pz), rad * 1.30, "rf2_gunmetal", segs=14, bucket="fine")
    b.add_box((0.0, 0.0, -0.95), (span, 3.0, 0.14), "rf2_grate", bucket="raw")
    obj, col_obj = b.finish(biome=biome)
    if col_obj is not None:
        cm = col_obj.data
        bpy.data.objects.remove(col_obj, do_unlink=True)
        bpy.data.meshes.remove(cm)
    for c_old in list(obj.users_collection):
        c_old.objects.unlink(obj)
    col.objects.link(obj)
    obj.location = mid
    obj.rotation_euler = Euler((0.0, 0.0, yaw), "XYZ")
    return obj


# ==============================================================================================
# 4. Scene A: 400m x 300m Mega-Refinery & Intermodal Cargo Spaceport (Renders 2, 3, 6)
# ==============================================================================================

def _place_cracker_stack(
    cache: Rf2ComponentCache,
    col: bpy.types.Collection,
    cx: float,
    cy: float,
    n_segs: int,
    *,
    biome: str = "cinder",
    scale_xy: float = 1.0,
    yaw_deg: float = 0.0,
    tag: str = "Cracker",
) -> float:
    """Stacks rf2_cracker_base_16m + N x rf2_cracker_tower_seg_16m + rf2_flare_exhaust_crown_24m
    cleanly up to 76-112m tall!"""
    sc = (scale_xy, scale_xy, 1.0)
    cache.place(col, "rf2_cracker_base_16m", (cx, cy, 0.0), rot_deg=(0, 0, yaw_deg), scale=sc, biome=biome, label=f"{tag}_Base")
    z = 16.0
    for i in range(n_segs):
        cache.place(
            col, "rf2_cracker_tower_seg_16m", (cx, cy, z),
            rot_deg=(0, 0, yaw_deg + i * 90.0), scale=sc, biome=biome, label=f"{tag}_Seg{i}",
        )
        z += 16.0
    cache.place(col, "rf2_flare_exhaust_crown_24m", (cx, cy, z), rot_deg=(0, 0, yaw_deg), scale=sc, biome=biome, label=f"{tag}_Crown")
    return z + 24.0


def compose_megarefinery_complex(
    scene: bpy.types.Scene,
    cache: Rf2ComponentCache,
    biome: str = "cinder",
) -> dict[str, Any]:
    """Builds the complete 400m x 300m sprawling Mega-Refinery & Intermodal Starport Cargo Hub."""
    col = bpy.data.collections.new(f"MegaRefinery_{biome}")
    scene.collection.children.link(col)
    placed = 0

    def _p(name: str, loc, rot_deg=(0, 0, 0), scale=(1, 1, 1), label=None):
        nonlocal placed
        placed += 1
        return cache.place(col, name, loc, rot_deg=rot_deg, scale=scale, biome=biome, label=label)

    # 1. Planetary terrain basin
    build_planetary_basin(col, biome=biome)

    # 2. Vast Intermodal Starport Freight Apron Slab Grid (X = -88..+88, Y = -84..+36)
    pad_zones = [(-28.0, -56.0, 14.0), (48.0, -56.0, 14.0), (-76.0, -16.0, 14.0)]
    for gx in (-80.0, -64.0, -48.0, -32.0, -16.0, 0.0, 16.0, 32.0, 48.0, 64.0, 80.0):
        for gy in (-80.0, -64.0, -48.0, -32.0, -16.0, 0.0, 16.0, 32.0):
            if any(abs(gx - px) < pr and abs(gy - py) < pr for px, py, pr in pad_zones):
                continue
            _p("rf2_apron_slab_16m", (gx, gy, 0.0))

    # 3. Three Heavy Freight Landing Pads (`make_scifi_pad_material`, ZERO helicopter 'H'!)
    _p("rf2_cargo_pad_24m", (-28.0, -56.0, 0.0), rot_deg=(0, 0, 0), label="PAD_01_Hero")
    _p("rf2_cargo_pad_24m", ( 48.0, -56.0, 0.0), rot_deg=(0, 0, 0), label="PAD_02_East")
    _p("rf2_cargo_pad_24m", (-76.0, -16.0, 0.0), rot_deg=(0, 0, 90), label="PAD_03_West")

    # 4. Dock REAL Sculpted 171k-tri Wyvern V4.5 Freighter Starships on PAD 01 & PAD 02!
    import_wyvern_freighter(col, (-28.0, -56.0, 0.96), yaw_deg=-34.0, target_length_m=17.8, biome=biome, tag="Wyvern_PAD01", livery="industrial")
    import_wyvern_freighter(col, ( 48.0, -56.0, 0.96), yaw_deg= 26.0, target_length_m=17.4, biome=biome, tag="Wyvern_PAD02", livery="fleet")

    # 5. Refueling & Cryo-Transfer Manifold Skids beside the starport pads
    _p("rf2_fuel_transfer_skid_8m", (-44.5, -56.0, 0.36), rot_deg=(0, 0, 90))
    _p("rf2_fuel_transfer_skid_8m", (-11.5, -62.0, 0.36), rot_deg=(0, 0, -90))
    _p("rf2_fuel_transfer_skid_8m", ( 64.5, -56.0, 0.36), rot_deg=(0, 0, -90))
    _p("rf2_fuel_transfer_skid_8m", (-61.0, -24.0, 0.36), rot_deg=(0, 0, 180))

    # 6. Towering 24m Straddle Gantry Cranes spanning intermodal ISO container canyons!
    for cy in (-42.0, -16.0, 10.0):
        _p("rf2_straddle_gantry_crane_24m", (10.0, cy, 0.36), rot_deg=(0, 0, 0), label=f"GantryEast_{int(cy)}")
    _p("rf2_straddle_gantry_crane_24m", (-44.0, -10.0, 0.36), rot_deg=(0, 0, 0), label="GantryWest")

    # Stacked Stenciled ISO Container Canyons lined neatly beneath the straddle cranes & apron edges!
    container_coords = [
        (  6.0, -52.0,   0.0), ( 14.5, -50.0, 180.0),
        (  5.5, -30.0,   2.0), ( 14.2, -28.0, 178.0),
        (  6.0,  -4.0,  -1.5), ( 14.5,  -2.0, 181.0),
        (  5.8,  20.0,   0.0), ( 14.2,  21.0, 180.0),
        (-48.0, -22.0,   0.0), (-40.0, -20.0, 180.0),
        (-48.0,   4.0,   1.5), (-40.0,   6.0, 179.0),
        ( -4.0, -68.0,  90.0), ( 26.0, -68.0,  90.0),
        ( 40.0, -22.0,  90.0), ( 40.0,   2.0,  90.0),
        ( 40.0,  22.0,  90.0), (-20.0, -16.0,  90.0),
        (-20.0,  10.0,  90.0),
    ]
    for cx, cy, cyaw in container_coords:
        _p("rf2_iso_container_stack_8m", (cx, cy, 0.36), rot_deg=(0, 0, cyaw))

    # 7. East Intermodal Freight Warehouse Hangar Bays facing West across the apron!
    for wy in (-24.0, -4.0, 16.0):
        _p("rf2_cargo_warehouse_bay_16m", (82.0, wy, 0.0), rot_deg=(0, 0, -90))
    # West auxiliary logistics hangar facing South
    _p("rf2_cargo_warehouse_bay_16m", (-88.0, -54.0, 0.0), rot_deg=(0, 0, 0))

    # 8. Towering 24m Triangulated Lattice Apron Floodlight Masts
    for fx, fy, fyaw in (
        (-52.0, -76.0,   0.0),
        ( 26.0, -78.0,   0.0),
        ( 72.0, -76.0, -35.0),
        (-62.0,  28.0, 180.0),
        (-12.0,  28.0, 180.0),
        ( 56.0,  28.0, 180.0),
    ):
        _p("rf2_floodlight_tower_24m", (fx, fy, 0.0), rot_deg=(0, 0, fyaw))

    # 9. Mid-Field Elevated Multi-Tier Pipe Viaducts, Heat Exchangers, Smelter Bays & Freight Conveyors!
    for vx in (-96.0, -80.0, -64.0, -48.0, -32.0, -16.0, 0.0, 16.0, 32.0, 48.0, 64.0):
        _p("rf2_pipe_viaduct_16m", (vx, 38.0, 0.0), rot_deg=(0, 0, 0))
    # North-South pipe viaduct spine feeding the cryo-tank farm & eastern cracking complex
    for vy in (52.0, 68.0, 84.0):
        _p("rf2_pipe_viaduct_16m", (-44.0, vy, 0.0), rot_deg=(0, 0, 90))
        _p("rf2_pipe_viaduct_16m", ( 54.0, vy, 0.0), rot_deg=(0, 0, 90))

    # Heavy Smelter Furnace Bays & Massive Cooling Heat-Exchanger Arrays!
    _p("rf2_smelter_furnace_bay_16m", (-24.0, 58.0, 0.0), rot_deg=(0, 0, 0))
    _p("rf2_smelter_furnace_bay_16m", ( 22.0, 58.0, 0.0), rot_deg=(0, 0, 0))
    _p("rf2_smelter_furnace_bay_16m", ( 74.0, 58.0, 0.0), rot_deg=(0, 0, 0))
    _p("rf2_heat_exchanger_bank_16m", (  0.0, 56.0, 0.0), rot_deg=(0, 0, 0))
    _p("rf2_heat_exchanger_bank_16m", ( 46.0, 56.0, 0.0), rot_deg=(0, 0, 0))
    _p("rf2_heat_exchanger_bank_16m", (-56.0, 56.0, 0.0), rot_deg=(0, 0, 0))

    # Elevated Armored Ore/Cargo Conveyor Bridges linking Silos -> Smelters -> Cargo Warehouses (ground-supported!)
    for cx in (-76.0, -60.0, -44.0):
        _p("rf2_freight_conveyor_bridge_16m", (cx, 72.0, 0.0), rot_deg=(0, 0, 0))
    for cx in (48.0, 64.0):
        _p("rf2_freight_conveyor_bridge_16m", (cx, 38.0, 0.0), rot_deg=(0, 0, 0))

    # 10. West Spherical Cryo-Propellant Tank Farm (6 giant 16m spheres!) & Triple-Silo Batteries (4 batteries!)
    for tx in (-112.0, -90.0, -68.0):
        for ty in (16.0, 44.0):
            _p("rf2_cryo_tank_sphere_16m", (tx, ty, 0.0), rot_deg=(0, 0, 0))
    # Additional cryo-spheres on far east flank for balanced wide-shot panorama
    _p("rf2_cryo_tank_sphere_16m", (102.0, 32.0, 0.0), rot_deg=(0, 0, 90))
    _p("rf2_cryo_tank_sphere_16m", (102.0, 56.0, 0.0), rot_deg=(0, 0, 90))

    for sx, sy, syaw in (
        (-110.0, 82.0, 0.0),
        ( -86.0, 82.0, 90.0),
        ( -62.0, 82.0, 180.0),
        (  96.0, 84.0, -90.0),
    ):
        _p("rf2_silo_battery_16m", (sx, sy, 0.0), rot_deg=(0, 0, syaw))

    # 11. COLOSSAL 76m - 112m CATALYTIC CRACKING & PLASMA-SMELTER TOWER SKYLINE!
    h1 = _place_cracker_stack(cache, col, -10.0,  94.0, n_segs=4, biome=biome, scale_xy=1.08, yaw_deg=0.0,   tag="HeroCracker_Center")
    h2 = _place_cracker_stack(cache, col,  34.0,  88.0, n_segs=3, biome=biome, scale_xy=1.02, yaw_deg=90.0,  tag="HeroCracker_East")
    h3 = _place_cracker_stack(cache, col, -50.0, 108.0, n_segs=3, biome=biome, scale_xy=1.00, yaw_deg=180.0, tag="HeroCracker_West")
    h4 = _place_cracker_stack(cache, col,  16.0, 124.0, n_segs=4, biome=biome, scale_xy=1.14, yaw_deg=45.0,  tag="HeroCracker_Apex")
    h5 = _place_cracker_stack(cache, col,  76.0, 102.0, n_segs=2, biome=biome, scale_xy=0.96, yaw_deg=-90.0, tag="HeroCracker_FarEast")
    placed += 24  # 5 bases + 16 segs + 5 crowns approx

    # High-Altitude Sky-Bridging Truss & Pipe Spans interconnecting the cracking towers (ZERO dangling legs!)
    _add_sky_pipe_bridge(col, (-10.0,  94.0, 34.0), ( 34.0,  88.0, 34.0), biome=biome, tag="SkyBridge_CE_Lo")
    _add_sky_pipe_bridge(col, (-10.0,  94.0, 56.0), ( 34.0,  88.0, 56.0), biome=biome, tag="SkyBridge_CE_Hi")
    _add_sky_pipe_bridge(col, (-50.0, 108.0, 42.0), (-10.0,  94.0, 42.0), biome=biome, tag="SkyBridge_WC")
    _add_sky_pipe_bridge(col, ( 34.0,  88.0, 32.0), ( 76.0, 102.0, 32.0), biome=biome, tag="SkyBridge_EF")
    _add_sky_pipe_bridge(col, (-10.0,  94.0, 68.0), ( 16.0, 124.0, 68.0), biome=biome, tag="SkyBridge_CA")

    return {
        "biome": biome,
        "instances_placed": placed,
        "peak_tower_m": round(max(h1, h2, h3, h4, h5), 1),
        "unique_kit_tris": sum(cache.tris.values()),
    }


# ==============================================================================================
# 5. Scene B: Soaring Navigable Cathedral-Scale Smelter & Cargo Transfer Hall (Render 4)
# ==============================================================================================

def compose_navigable_smelter_hall(
    scene: bpy.types.Scene,
    cache: Rf2ComponentCache,
    biome: str = "cinder",
) -> dict[str, Any]:
    """Assembles a completely watertight 16m x 32m x 12.6m navigable industrial smelter & cargo hall
    using strictly our modular interior kit + exterior crane/cracker glimpse through the parted blast gate!"""
    col = bpy.data.collections.new(f"SmelterHall_{biome}")
    scene.collection.children.link(col)
    placed = 0

    def _p(name: str, loc, rot_deg=(0, 0, 0), scale=(1, 1, 1), interior_override=None):
        nonlocal placed
        placed += 1
        return cache.place(col, name, loc, rot_deg=rot_deg, scale=scale, biome=biome, interior_override=interior_override)

    # 1. 4x Vaulted 16m-wide x 8m-long x 12.6m-tall Hall Arch Truss Modules (Y = -12, -4, +4, +12 -> 32m long!)
    for hy in (-12.0, -4.0, 4.0, 12.0):
        _p("rf2_int_hall_truss_16m", (0.0, hy, 0.0))

    # 2. 8x Watertight Two-Storey Layered Industrial Hall Walls sealing West (-X) and East (+X) flanks!
    # Wall front face is -Y in local space:
    #   - West wall at X=-7.9 faces +X => rot_z = +90 deg
    #   - East wall at X=+7.9 faces -X => rot_z = -90 deg
    for wy in (-12.0, -4.0, 4.0, 12.0):
        _p("rf2_int_hall_wall_8m", (-7.85, wy, 0.0), rot_deg=(0, 0,  90))
        _p("rf2_int_hall_wall_8m", ( 7.85, wy, 0.0), rot_deg=(0, 0, -90))

    # 3. South Rear Watertight End-Wall behind camera (Y=-16.0, facing +Y => rot_z = 180 deg)
    _p("rf2_int_hall_wall_8m", (-4.0, -16.0, 0.0), rot_deg=(0, 0, 180))
    _p("rf2_int_hall_wall_8m", ( 4.0, -16.0, 0.0), rot_deg=(0, 0, 180))

    # 4. Far North End (Y=+15.8): Heavy Parted Double-Leaf Industrial Blast Gate (5.1m x 5.2m clear opening!)
    #    flanked by watertight structural walls so exterior glow streams dramatically through the parted doors!
    _p("rf2_int_blast_gate_8m", (0.0, 15.6, 0.0), rot_deg=(0, 0, 0))
    _p("rf2_int_hall_wall_8m", (-7.9, 15.8, 0.0), rot_deg=(0, 0, 0), scale=(0.55, 1.0, 1.0))
    _p("rf2_int_hall_wall_8m", ( 7.9, 15.8, 0.0), rot_deg=(0, 0, 0), scale=(0.55, 1.0, 1.0))
    # Upper header wall sealing Z=8.0..12.6m above the 8m blast gate
    _p("rf2_int_hall_wall_8m", (0.0, 15.9, 8.0), rot_deg=(0, 0, 0), scale=(1.05, 1.0, 0.42))

    # 5. HERO CENTERPIECE: Blazing Plasma-Smelter / Ore-Refining Core Unit in mid-hall!
    _p("rf2_int_smelter_core_unit", (-0.6, 3.6, 0.0), rot_deg=(0, 0, -15))

    # 6. Multi-Level Grated Catwalks & Industrial Staircases along both flanks!
    # West flank catwalk & stair climbing from south toward upper balcony
    _p("rf2_int_catwalk_stair_8m", (-5.85, -3.5, 0.0), rot_deg=(0, 0, -90))
    _p("rf2_int_catwalk_stair_8m", (-5.85,  4.5, 0.0), rot_deg=(0, 0, -90))
    # East flank catwalk & stair
    _p("rf2_int_catwalk_stair_8m", ( 5.85,  2.5, 0.0), rot_deg=(0, 0,  90))

    # 7. Cantilevered Elevated Panoramic Refinery Control Overlook perched high on the upper-left wall!
    # Overlook front canted glass faces -Y (down the hall toward the camera & smelter core!)
    _p("rf2_int_control_overlook_8m", (-3.8, 10.6, 5.4), rot_deg=(0, 0, -14))
    _p("rf2_int_logistics_console", (-3.8, 9.8, 5.42), rot_deg=(0, 0, -14))

    # 8. Ground-Floor Cargo Handling & Freight Staging — open central aisle for clear sightline to smelter & blast gate!
    _p("rf2_int_cargo_pallet_loader", (-4.8, -7.8, 0.0), rot_deg=(0, 0, 72))
    _p("rf2_int_cargo_pallet_loader", ( 5.0,  9.2, 0.0), rot_deg=(0, 0, -110))
    _p("rf2_iso_container_stack_8m", (-5.0, 10.4, 0.0), rot_deg=(0, 0, 88), scale=(0.62, 0.62, 0.62), interior_override=True)
    _p("rf2_fuel_transfer_skid_8m", ( 5.1, -6.4, 0.0), rot_deg=(0, 0, -90), scale=(0.64, 0.64, 0.64), interior_override=True)

    # 9. Exterior Industrial Silhouette visible RIGHT THROUGH the parted North blast gate!
    _p("rf2_apron_slab_16m", (0.0, 26.0, -0.36), interior_override=False)
    _p("rf2_apron_slab_16m", (0.0, 42.0, -0.36), interior_override=False)
    _p("rf2_straddle_gantry_crane_24m", (0.0, 30.0, 0.0), rot_deg=(0, 0, 12), interior_override=False)
    _place_cracker_stack(cache, col, -4.0, 62.0, n_segs=3, biome=biome, tag="HallExteriorCracker")

    return {"scene": "navigable_smelter_hall", "biome": biome, "instances_placed": placed}


# ==============================================================================================
# 6. Scene C: Navigable Refinery & Cargo Logistics Control Deck Interior Vista (Render 5)
# ==============================================================================================

def compose_control_deck_vista(
    scene: bpy.types.Scene,
    cache: Rf2ComponentCache,
    biome: str = "cinder",
) -> dict[str, Any]:
    """Composes the elevated cantilevered Refinery & Cargo Control Deck (`rf2_int_control_overlook_8m`)
    stocked with crisp `ui_screens_atlas.png` consoles & matte ergonomic chairs, looking straight out
    through panoramic downward-canted armored glass onto the glowing smelter hall, giant straddle
    cranes & blazing 100m catalytic cracking towers!"""
    col = bpy.data.collections.new(f"ControlDeckVista_{biome}")
    scene.collection.children.link(col)
    placed = 0

    def _p(name: str, loc, rot_deg=(0, 0, 0), scale=(1, 1, 1), interior_override=None):
        nonlocal placed
        placed += 1
        return cache.place(col, name, loc, rot_deg=rot_deg, scale=scale, biome=biome, interior_override=interior_override)

    # 1. Hero Elevated Control Overlook Room at Z=14.0m (front panoramic canted glass faces -Y!)
    #    Make room 1.24x spacious horizontally so dual angled workstations have a clean walkable center aisle!
    z0 = 14.0
    _p("rf2_int_control_overlook_8m", (0.0, 0.0, z0), scale=(1.24, 1.12, 1.05))

    # 2. Twin Angled Multi-Screen Logistics & Refinery Control Consoles (`REF-15`, `LOG-09`, `PWR-07`, `PRT-03`)
    #    with sculpted MATTE ERGONOMIC CHAIRS facing the panoramic armored glass (-Y), cleanly separated!
    _p("rf2_int_logistics_console", (-2.26, -1.52, z0 + 0.02), rot_deg=(0, 0,  11.0), scale=(0.88, 0.88, 0.88))
    _p("rf2_int_logistics_console", ( 2.26, -1.52, z0 + 0.02), rot_deg=(0, 0, -11.0), scale=(0.88, 0.88, 0.88))

    # 3. Jaw-Dropping Industrial World Stretching Straight Beyond the Panoramic Canted Glass (-Y)!
    #    Lower foreground smelter bay & glowing plasma-smelter core directly below the overlook (-Y = -12..-24)
    build_planetary_basin(col, biome=biome)
    for gx in (-48.0, -32.0, -16.0, 0.0, 16.0, 32.0, 48.0):
        for gy in (-16.0, -32.0, -48.0, -64.0, -80.0):
            _p("rf2_apron_slab_16m", (gx, gy, 0.0), interior_override=False)

    # Glowing interior-style smelter core + crane gantry bay directly below the window!
    _p("rf2_int_smelter_core_unit", (-5.5, -14.5, 0.36), rot_deg=(0, 0, 22), interior_override=False)
    _p("rf2_straddle_gantry_crane_24m", ( 4.0, -24.0, 0.36), rot_deg=(0, 0, 8), interior_override=False)
    _p("rf2_straddle_gantry_crane_24m", (-18.0, -34.0, 0.36), rot_deg=(0, 0, -6), interior_override=False)
    for cx, cy, cyaw in ((2.0, -20.0, 0), (8.0, -26.0, 180), (-16.0, -30.0, 90), (16.0, -36.0, 90)):
        _p("rf2_iso_container_stack_8m", (cx, cy, 0.36), rot_deg=(0, 0, cyaw), interior_override=False)

    # Elevated pipe viaducts & heat exchangers across mid-ground
    for vx in (-32.0, -16.0, 0.0, 16.0, 32.0):
        _p("rf2_pipe_viaduct_16m", (vx, -46.0, 0.0), rot_deg=(0, 0, 0), interior_override=False)
    _p("rf2_cryo_tank_sphere_16m", (-32.0, -64.0, 0.0), interior_override=False)
    _p("rf2_cryo_tank_sphere_16m", ( 34.0, -58.0, 0.0), interior_override=False)
    _p("rf2_floodlight_tower_24m", ( 20.0, -34.0, 0.0), rot_deg=(0, 0, 160), interior_override=False)
    _p("rf2_floodlight_tower_24m", (-24.0, -48.0, 0.0), rot_deg=(0, 0, 200), interior_override=False)

    # Blazing 90-108m Catalytic Cracking & Smelter Towers rising directly in the window vista!
    _place_cracker_stack(cache, col, -12.0, -74.0, n_segs=4, biome=biome, scale_xy=1.06, tag="VistaCracker_L")
    _place_cracker_stack(cache, col,  16.0, -82.0, n_segs=4, biome=biome, scale_xy=1.08, yaw_deg=90.0, tag="VistaCracker_R")
    _place_cracker_stack(cache, col, -42.0, -92.0, n_segs=3, biome=biome, tag="VistaCracker_FarL")
    _add_sky_pipe_bridge(col, (-12.0, -74.0, 36.0), (16.0, -82.0, 36.0), biome=biome, tag="VistaSkyBridge")

    return {"scene": "control_deck_vista", "biome": biome, "instances_placed": placed}
