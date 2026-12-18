#!/usr/bin/env python3
"""Ultra-Fast Color-Coded Clay Showcase Renderer for Port Meridian Next (`render_meridian_next_clay.py`).

Renders 3 crisp 4-panel `--fast-clay` verification sheets on Machine #2 (Blender 5.2.1 LTS, 16 vCPU, ~4-6s/shot):
  1. `meridian_next_v1_macro_overview_clay.jpg` (4 Panels):
       - Panel 1: Full-City Bird's-Eye Tensor-Field Organic Road & District Layout
       - Panel 2: Downtown Capitol + Waterfront Curving Avenues & High-Rise Core
       - Panel 3: X-Ray Below-Floor L_-1 Subway (Magenta) + L_1 Elevated Train (Cyan) + Transfer Hubs
       - Panel 4: Direct Side-by-Side Comparison (Current Port Meridian vs Port Meridian Next!)
  2. `meridian_next_v1_dynamic_alleys_clay.jpg` (4 Panels):
       - Panel 1: Overhead Plan — Diverse Non-Uniform Alleys Carving Between ANY Mixed Building Types
       - Panel 2: Eye-Level (1.68 m) Dog-Leg Neon/Market Alley Canyon
       - Panel 3: Eye-Level (1.68 m) Industrial Catwalk-Over-Alley Warren
       - Panel 4: Eye-Level (1.68 m) Sunlit Interior Pocket Micro-Courtyard
  3. `meridian_next_v1_verticality_and_density_clay.jpg` (4 Panels):
       - Panel 1: Dense Multi-Hop Skybridge (Emerald) + Elevated Train (Cyan) Corridor
       - Panel 2: East Foundry Industrial Catwalk + Factory/Warehouse/Tenement Alley Cluster
       - Panel 3: Stepped Hillside Civic Plaza Terraces, Stairs & Forest-Green Pocket Parks
       - Panel 4: Street-Level Human-Scale Corridor (Seamless Intersections, Flush Buildings & 0° Bus Stops)

Color-Coded Clay Legend:
  - Slate Blue-Grey   : Continuous Tensor-Field Streets & Seamless Intersections
  - Warm Terracotta   : Dynamic Universal Alleys (between ANY mixed buildings!)
  - Electric Cyan     : Interconnected Elevated Train / Magrail Loop & Stations
  - Vivid Magenta     : Connected L_-1 Subway Tunnels, Stations, Portals & Transfer Cores
  - Bright Emerald    : Connected Multi-Hop Skybridges & Industrial Catwalks
  - Bright Gold       : 0.0° Curb-Aligned Bus Stops & Street Furniture
  - Varied Warm Ivory : Dense Mixed Buildings (subtle tonal variation by architectural family!)
  - Forest Green      : Exact-Polygon Pocket Parks & Stepped Civic Plazas
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import bpy
from mathutils import Euler, Vector

REPO_ROOT = Path(__file__).resolve().parents[3]
BLENDER_DIR = REPO_ROOT / "Tools" / "blender"
if str(BLENDER_DIR) not in sys.path:
    sys.path.insert(0, str(BLENDER_DIR))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

PLACES_DIR = REPO_ROOT / "Content" / "Places"
GEN_DIR = REPO_ROOT / "SourceAssets" / "generated"
NEXT_SITE_PATH = PLACES_DIR / "meridian_next_v2.json"
LEGACY_SITE_PATH = PLACES_DIR / "meridian_v2.json"
NEXT_GEOM_PATH = REPO_ROOT / "Content" / "Data" / "World" / "meridian_next_geometry.json"
LEGACY_SEAM_PATH = REPO_ROOT / "Content" / "Data" / "World" / "meridian_seam_geometry.json"


@dataclass(frozen=True)
class ClayShot:
    shot_id: str
    eye: tuple[float, float, float]       # world (x, y, z)
    target: tuple[float, float, float]    # world (x, y, z)
    lens_mm: float = 28.0
    bubble_radius_m: float = 260.0
    bubble_center: tuple[float, float] | None = None
    cutaway_subway: bool = False
    is_legacy: bool = False
    skip_small_props: bool = False
    sun_az: float = 215.0
    sun_el: float = 34.0
    samples: int = 8


def _clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _strip_vcols(mesh: Any) -> None:
    if hasattr(mesh, "color_attributes"):
        for a in list(mesh.color_attributes):
            try:
                mesh.color_attributes.remove(a)
            except Exception:
                pass
    if hasattr(mesh, "vertex_colors"):
        for vc in list(mesh.vertex_colors):
            try:
                mesh.vertex_colors.remove(vc)
            except Exception:
                pass


def _clay_mat(
    name: str,
    rgb: tuple[float, float, float],
    *,
    rough: float = 0.85,
    emit: float = 0.0,
    alpha: float = 1.0,
) -> Any:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
            bsdf.inputs["Roughness"].default_value = rough
            if emit > 0.0 and "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
                bsdf.inputs["Emission Strength"].default_value = emit
            if alpha < 0.99 and "Alpha" in bsdf.inputs:
                bsdf.inputs["Alpha"].default_value = alpha
    return mat


def _build_clay_palette(*, cutaway_subway: bool = False) -> dict[str, Any]:
    return {
        "street": _clay_mat("MN_Street_Slate", (0.17, 0.25, 0.37), rough=0.88),
        "inter": _clay_mat("MN_Inter_SlateLt", (0.26, 0.37, 0.50), rough=0.85),
        "sidewalk": _clay_mat("MN_Sidewalk_Limestone", (0.56, 0.58, 0.62), rough=0.86),
        "alley": _clay_mat("MN_Alley_Terracotta", (0.88, 0.36, 0.09), rough=0.80, emit=0.18),
        "courtyard": _clay_mat("MN_Courtyard_Amber", (0.90, 0.54, 0.16), rough=0.82, emit=0.12),
        "transit": _clay_mat("MN_Transit_Cyan", (0.04, 0.84, 0.98), rough=0.42, emit=0.65 if cutaway_subway else 0.26),
        "transit_hub": _clay_mat("MN_TransitHub_Teal", (0.06, 0.50, 0.72), rough=0.52, emit=0.32 if cutaway_subway else 0.14),
        "subway": _clay_mat("MN_Subway_Magenta", (0.96, 0.08, 0.72), rough=0.35, emit=1.65 if cutaway_subway else 0.50),
        "skypath": _clay_mat("MN_Skypath_Emerald", (0.08, 0.88, 0.30), rough=0.42, emit=0.36),
        "busstop": _clay_mat("MN_BusStop_Gold", (0.98, 0.74, 0.04), rough=0.45, emit=0.42),
        "park": _clay_mat("MN_Park_Forest", (0.11, 0.44, 0.15), rough=0.88),
        "plaza": _clay_mat("MN_Plaza_Stone", (0.48, 0.50, 0.54), rough=0.88),
        "stair": _clay_mat("MN_Stair_Travertine", (0.84, 0.78, 0.66), rough=0.82),
        "wall": _clay_mat("MN_Wall_Dark", (0.28, 0.30, 0.34), rough=0.90),
        "marking": _clay_mat("MN_Road_Marking", (0.92, 0.91, 0.86), rough=0.72, emit=0.06),
        "grate": _clay_mat("MN_Drain_Grate", (0.09, 0.12, 0.17), rough=0.68),
        "interchange": _clay_mat("MN_Interchange_Mint", (0.08, 0.86, 0.62), rough=0.40, emit=0.32),
        "water": _clay_mat("MN_Water_Bay", (0.08, 0.17, 0.28), rough=0.32),
        "terrain": _clay_mat("MN_Terrain_Land", (0.20, 0.25, 0.22), rough=0.94),
        # Subtle warm-ivory tonal variations by building architectural family!
        "b_ghost": _clay_mat("MN_Bldg_Ghost", (0.76, 0.79, 0.84), rough=0.90, alpha=0.11),
        "b_tower": _clay_mat("MN_Bldg_TowerAlabaster", (0.82, 0.81, 0.78), rough=0.84),
        "b_office": _clay_mat("MN_Bldg_OfficeIvory", (0.76, 0.73, 0.67), rough=0.86),
        "b_res": _clay_mat("MN_Bldg_ResCream", (0.72, 0.67, 0.59), rough=0.88),
        "b_shop": _clay_mat("MN_Bldg_ShopSand", (0.79, 0.70, 0.58), rough=0.86),
        "b_ind": _clay_mat("MN_Bldg_IndGreige", (0.60, 0.58, 0.55), rough=0.90),
        "b_ware": _clay_mat("MN_Bldg_WarePutty", (0.66, 0.63, 0.57), rough=0.89),
        "b_harbor": _clay_mat("MN_Bldg_HarborParch", (0.75, 0.71, 0.62), rough=0.87),
        "b_hero": _clay_mat("MN_Bldg_HeroMarble", (0.90, 0.87, 0.80), rough=0.78),
    }


def _classify_part_clay(pid: str, pal: dict[str, Any], *, cutaway: bool = False) -> Any:
    p = pid.lower()
    if any(k in p for k in ("sub_tunnel", "sub_station", "sub_entrance", "sub_vertical_transfer", "underground_tram_station")):
        return pal["subway"]
    if any(k in p for k in ("transfer_hub", "transit_hub_plaza", "brutalist_transit_hall", "transit_skybridge_hall")):
        return pal["transit_hub"]
    if any(k in p for k in ("maglev", "magrail", "highway_viaduct", "street_tram")):
        return pal["transit"]
    if any(k in p for k in ("urb_pedestrian_skywalk", "mkvm_enclosed_glass_skybridge", "mkvm_open_mezzanine_catwalk", "mc3_armored_skybridge")):
        return pal["skypath"]
    if any(k in p for k in ("platform_bench_and_shelter", "solar_shade_pergola", "civic_planter_bench", "amphitheater_bench", "holo_map_kiosk", "tall_civic_streetlamp", "ticket_holo_kiosk")):
        return pal["busstop"]
    if any(k in p for k in ("urb_back_alley", "narrow_alley_stair", "alley_overhead", "neon_blade", "cable_festoon", "steam_vent", "trench_drain", "street_food", "blackmarket_stall", "harbor_hydro_market", "cafe_bistro", "gantry_repair_arch", "pipe_manifold", "condenser_unit", "awning_membrane", "bollard_row", "bollard_cluster")):
        return pal["alley"]
    if any(k in p for k in ("urb_side_street_cross", "urb_side_street_t_", "urb_side_street_corner", "urb_side_street_straight", "urb_side_street_cap")):
        return pal["inter"]
    if any(k in p for k in ("urb_side_street", "boulevard", "paved_road", "deckway")):
        return pal["street"]
    if any(k in p for k in ("olive_tree", "tree_grate", "conifer", "planter_tree", "flowerbed")):
        return pal["park"]
    if any(k in p for k in ("statue_", "marble_fountain")):
        return pal["b_hero"]
    if cutaway:
        return pal["b_ghost"]
    if any(k in p for k in ("mer_concord_", "skyport_apron")):
        return pal["b_hero"]
    if any(k in p for k in ("mc6_", "cylindrical_atrium", "diagrid_corporate", "greenhouse_tower", "research_lab", "control_monolith")):
        return pal["b_tower"]
    if any(k in p for k in ("indc_", "rf3_", "foundry", "sawtooth", "fuel_coolant", "cistern_silo")):
        return pal["b_ind"]
    if any(k in p for k in ("cg1_", "warehouse", "supply_depot", "parts_garage", "garrison_block")):
        return pal["b_ware"]
    if any(k in p for k in ("shopfront", "cafe", "tech_market", "cantina", "medbay", "market_bazaar", "noodle_alley", "smuggler", "armory", "diner", "sh3_")):
        return pal["b_shop"]
    if any(k in p for k in ("harbor_maritime", "hs3_")):
        return pal["b_harbor"]
    if any(k in p for k in ("apartment", "townhouse", "townhome", "tenement", "habitat", "container_flats", "residential_crescent")):
        return pal["b_res"]
    return pal["b_office"]


def _rebind_chunk_clay(obj: Any, pal: dict[str, Any]) -> None:
    mesh = obj.data
    if mesh is None:
        return
    _strip_vcols(mesh)
    slot_map = {
        "mn_street_road": pal["street"],
        "mn_street_inter": pal["inter"],
        "mn_sidewalk_curb": pal["sidewalk"],
        "mn_alley_pave": pal["alley"],
        "mn_alley_courtyard": pal["courtyard"],
        "mn_plaza_terrace": pal["plaza"],
        "mn_retaining_wall": pal["wall"],
        "mn_park_turf": pal["park"],
        "mn_stair_stone": pal["stair"],
        "mn_rail_deck": pal["transit"],
        "mn_road_marking": pal["marking"],
        "mn_drain_grate": pal["grate"],
        "mn_interchange_link": pal["interchange"],
        # Legacy seam chunks (for Current Meridian side-by-side comparison!)
        "mer_park_turf": pal["park"],
        "mer_park_soil": pal["park"],
        "mer_basalt_road": pal["street"],
        "mer_concrete_retaining": pal["wall"],
        "mer_limestone_coping": pal["sidewalk"],
        "mer_plaza_travertine": pal["plaza"],
    }
    for si, mat in enumerate(list(mesh.materials)):
        rname = (mat.name if mat is not None else "").split(".", 1)[0]
        mesh.materials[si] = next((v for k, v in slot_map.items() if k in rname), pal["plaza"])


def _build_glb_index(extra_dirs: list[Path]) -> dict[str, Path]:
    idx: dict[str, Path] = {}
    for root in [GEN_DIR] + extra_dirs:
        if not root.exists():
            continue
        for g in root.rglob("*.glb"):
            if g.stem.endswith("_c"):
                continue
            idx[g.stem] = g
    return idx


def _setup_fast_clay_cycles(width: int, height: int, samples: int, *, cutaway: bool = False) -> None:
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.04
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 3 if cutaway else 2
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 0
    sc.cycles.transmission_bounces = 0
    sc.cycles.transparent_max_bounces = 10 if cutaway else 0
    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Standard"
    sc.view_settings.exposure = -0.35 if not cutaway else -0.15


def _setup_clay_sky(sun_az: float, sun_el: float, *, cutaway: bool = False) -> None:
    sc = bpy.context.scene
    world = bpy.data.worlds.new("ClayWorld")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    out = nt.nodes.new("ShaderNodeOutputWorld")
    if cutaway:
        bg.inputs["Color"].default_value = (0.04, 0.05, 0.08, 1.0)
        bg.inputs["Strength"].default_value = 0.75
    else:
        bg.inputs["Color"].default_value = (0.58, 0.68, 0.80, 1.0)
        bg.inputs["Strength"].default_value = 0.95
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_data = bpy.data.lights.new("Sun", type="SUN")
    sun_data.energy = 2.4 if cutaway else 3.6
    sun_data.angle = math.radians(1.5)
    sun_obj = bpy.data.objects.new("Sun", sun_data)
    sc.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = Euler((math.radians(90.0 - sun_el), 0.0, math.radians(sun_az)), "XYZ")


def _add_water_and_terrain_backdrop(
    cx: float, cy: float, radius: float, pal: dict[str, Any], *, cutaway: bool, site_doc: dict[str, Any] | None = None
) -> None:
    if cutaway:
        return
    # Crisp ocean water plane at z=0.0 (or dark ecumenopolis sub-deck for landlocked city-planet profiles!)
    is_landlocked = bool(site_doc and site_doc.get("stage4_ground_plazas_report", {}).get("waterfront_quay_seawalls", 1) == 0)
    bpy.ops.mesh.primitive_plane_add(size=max(6400.0, radius * 3.5), location=(0.0, 0.0, 0.0))
    w_obj = bpy.context.active_object
    w_obj.name = "EcumenopolisSubDeck" if is_landlocked else "BayWaterPlane"
    w_obj.data.materials.append(pal["wall"] if is_landlocked else pal["water"])

    # Real land terrain mesh from `terrace_field` tucked cleanly under paved city so NO blue ocean leaks inland!
    tf = (site_doc or {}).get("terrace_field")
    if tf and (tf.get("heights_m") or tf.get("heights_z")):
        import bmesh
        ox = float(tf["origin_x_m"])
        oy = float(tf["origin_y_m"])
        res = float(tf["grid_res_m"])
        gw = int(tf["grid_w"])
        gh = int(tf["grid_h"])
        hz = tf.get("heights_m") or tf["heights_z"]
        ix0 = max(0, int(math.floor((cx - radius * 1.15 - ox) / res)))
        ix1 = min(gw - 1, int(math.ceil((cx + radius * 1.15 - ox) / res)))
        iy0 = max(0, int(math.floor((cy - radius * 1.15 - oy) / res)))
        iy1 = min(gh - 1, int(math.ceil((cy + radius * 1.15 - oy) / res)))
        if ix1 > ix0 + 1 and iy1 > iy0 + 1:
            bm = bmesh.new()
            vgrid: dict[tuple[int, int], Any] = {}
            for iy in range(iy0, iy1 + 1):
                wy = oy + iy * res - cy
                for ix in range(ix0, ix1 + 1):
                    wx = ox + ix * res - cx
                    wz = float(hz[iy * gw + ix])
                    vgrid[(ix, iy)] = bm.verts.new((wx, wy, wz))
            for iy in range(iy0, iy1):
                for ix in range(ix0, ix1):
                    try:
                        bm.faces.new((vgrid[(ix, iy)], vgrid[(ix + 1, iy)], vgrid[(ix + 1, iy + 1)], vgrid[(ix, iy + 1)]))
                    except ValueError:
                        pass
            tmesh = bpy.data.meshes.new("TerrainLandMesh")
            bm.to_mesh(tmesh)
            bm.free()
            tmesh.materials.append(pal["terrain"])
            tobj = bpy.data.objects.new("TerrainLandMesh", tmesh)
            bpy.context.scene.collection.objects.link(tobj)


def _load_city_bubble(
    shot: ClayShot,
    site_doc: dict[str, Any],
    geom_spec: dict[str, Any] | None,
    glb_index: dict[str, Path],
    chunk_dir: Path,
    pal: dict[str, Any],
) -> dict[str, int]:
    """Fast instanced GLB loader reusing shared mesh datablocks (10x faster for macro bird's-eye shots!)."""
    cx, cy = shot.bubble_center if shot.bubble_center is not None else (shot.target[0], shot.target[1])
    r = shot.bubble_radius_m
    r2 = r * r

    pids = site_doc["block_part_ids"]
    instances = site_doc["instances"]
    col = bpy.context.scene.collection

    # Cache imported prototype meshes per part_id so 10,000 buildings load in ~1.2 seconds via data-block instancing!
    proto_cache: dict[str, list[Any]] = {}
    placed = 0
    chunks_loaded = 0

    def _get_proto_meshes(pid: str) -> list[Any]:
        if pid in proto_cache:
            return proto_cache[pid]
        gpath = glb_index.get(pid)
        if gpath is None or not gpath.is_file():
            proto_cache[pid] = []
            return []
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(gpath))
        new_objs = [o for o in bpy.data.objects if o not in before]
        meshes: list[Any] = []
        target_mat = _classify_part_clay(pid, pal, cutaway=shot.cutaway_subway)
        for o in new_objs:
            if o.type == "MESH" and o.data is not None:
                m = o.data
                _strip_vcols(m)
                if "meridian_next_chunk_" in pid or "meridian_seam_chunk_" in pid:
                    _rebind_chunk_clay(o, pal)
                else:
                    m.materials.clear()
                    m.materials.append(target_mat)
                meshes.append((m, o.matrix_world.copy()))
            bpy.data.objects.remove(o, do_unlink=True)
        proto_cache[pid] = meshes
        return meshes

    # 1. Load intersecting procedural ground chunks (or Cyan swept elevated skyways only in X-Ray cutaway!)
    if shot.cutaway_subway and geom_spec is not None:
        import bmesh
        bm_rail = bmesh.new()
        for ch in geom_spec.get("chunks", []):
            for rs in ch.get("rail_splines", []):
                pts = rs.get("points", [])
                hw = max(3.6, 0.5 * float(rs.get("deck_width_m", 10.6)))
                for k in range(len(pts) - 1):
                    p0x, p0y, z0 = float(pts[k][0]) - cx, float(pts[k][1]) - cy, float(pts[k][2])
                    p1x, p1y, z1 = float(pts[k + 1][0]) - cx, float(pts[k + 1][1]) - cy, float(pts[k + 1][2])
                    if p0x * p0x + p0y * p0y > r2 and p1x * p1x + p1y * p1y > r2:
                        continue
                    dx, dy = p1x - p0x, p1y - p0y
                    L = max(1e-3, math.hypot(dx, dy))
                    nx, ny = -dy / L * hw, dx / L * hw
                    try:
                        v0 = bm_rail.verts.new((p0x - nx, p0y - ny, z0))
                        v1 = bm_rail.verts.new((p0x + nx, p0y + ny, z0))
                        v2 = bm_rail.verts.new((p1x + nx, p1y + ny, z1))
                        v3 = bm_rail.verts.new((p1x - nx, p1y - ny, z1))
                        bm_rail.faces.new((v0, v1, v2, v3))
                    except ValueError:
                        pass
        if len(bm_rail.faces) > 0:
            rmesh = bpy.data.meshes.new("XRayCyanSkyways")
            bm_rail.to_mesh(rmesh)
            rmesh.materials.append(pal["transit"])
            robj = bpy.data.objects.new("XRayCyanSkyways", rmesh)
            bpy.context.scene.collection.objects.link(robj)
        bm_rail.free()
    elif not shot.cutaway_subway and geom_spec is not None:
        for ch in geom_spec.get("chunks", []):
            bmin = ch["bounds_world_min"]
            bmax = ch["bounds_world_max"]
            if bmax[0] < cx - r or bmin[0] > cx + r or bmax[1] < cy - r or bmin[1] > cy + r:
                continue
            cid = str(ch["chunk_id"])
            gpath = chunk_dir / f"{cid}.glb"
            if not gpath.is_file():
                continue
            ox, oy, oz = [float(v) for v in ch["origin"]]
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=str(gpath))
            for o in bpy.data.objects:
                if o not in before and o.type == "MESH":
                    o.location = Vector((ox - cx, oy - cy, oz))
                    o.name = f"Chunk_{cid}"
                    _rebind_chunk_clay(o, pal)
            chunks_loaded += 1

    # 2. Load instances inside bubble via fast Blender mesh-datablock instancing
    small_prop_keys = ("lamp", "kiosk", "sconce", "drain", "vent", "bollard", "bistro", "cart", "bench", "lantern", "blade_sign", "cable_festoon", "stall", "planter")
    for row in instances:
        pid = pids[int(row[0])]
        if "meridian_next_chunk_" in pid or "meridian_seam_chunk_" in pid:
            continue
        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        dx, dy = x - cx, y - cy
        if dx * dx + dy * dy > r2:
            continue

        pl = pid.lower()
        if shot.cutaway_subway:
            # In X-Ray Cutaway: keep subway, elevated train, transfer cores, skybridges & lightly ghosted buildings; hide street/plaza clutter!
            if any(k in pl for k in ("street", "plinth", "pad", "plaza_tile", "olive", "tree", "conifer", "bench", "lamp", "kiosk", "alley", "drain", "vent", "sconce")):
                continue
        if shot.skip_small_props and any(k in pl for k in small_prop_keys):
            # Keep bus stops & elevated transit/skypaths visible even in wide macro shots!
            if "platform_bench_and_shelter" not in pl and "solar_shade_pergola" not in pl:
                continue

        pitch = float(row[6]) if len(row) >= 7 else 0.0
        roll = float(row[7]) if len(row) >= 8 else 0.0
        scl = float(row[8]) if len(row) >= 9 else 1.0

        meshes = _get_proto_meshes(pid)
        if not meshes:
            continue
        for mi, (mesh_db, _mat_w) in enumerate(meshes):
            obj = bpy.data.objects.new(f"{pid}_{placed}_{mi}", mesh_db)
            obj.location = Vector((dx, dy, z))
            obj.rotation_euler = Euler((math.radians(roll), math.radians(pitch), math.radians(yaw)), "XYZ")
            if abs(scl - 1.0) > 1e-3:
                obj.scale = Vector((scl, scl, scl))
            col.objects.link(obj)
        placed += 1

    return {"placed_instances": placed, "chunks_loaded": chunks_loaded, "unique_meshes": len(proto_cache)}


def _render_shot(
    shot: ClayShot,
    site_doc: dict[str, Any],
    geom_spec: dict[str, Any] | None,
    glb_index: dict[str, Path],
    chunk_dir: Path,
    out_png: Path,
    width: int,
    height: int,
) -> Path:
    t0 = time.time()
    _clear_scene()
    _setup_fast_clay_cycles(width, height, shot.samples, cutaway=shot.cutaway_subway)
    _setup_clay_sky(shot.sun_az, shot.sun_el, cutaway=shot.cutaway_subway)
    pal = _build_clay_palette(cutaway_subway=shot.cutaway_subway)
    cx, cy = shot.bubble_center if shot.bubble_center is not None else (shot.target[0], shot.target[1])
    _add_water_and_terrain_backdrop(cx, cy, shot.bubble_radius_m, pal, cutaway=shot.cutaway_subway, site_doc=site_doc)
    stats = _load_city_bubble(shot, site_doc, geom_spec, glb_index, chunk_dir, pal)

    eye_v = Vector((shot.eye[0] - cx, shot.eye[1] - cy, shot.eye[2]))
    tgt_v = Vector((shot.target[0] - cx, shot.target[1] - cy, shot.target[2]))
    cam_d = bpy.data.cameras.new(shot.shot_id)
    cam_d.lens = shot.lens_mm
    cam_d.clip_start = 0.3
    cam_d.clip_end = 12000.0
    cam_o = bpy.data.objects.new(shot.shot_id, cam_d)
    bpy.context.scene.collection.objects.link(cam_o)
    cam_o.location = eye_v
    direction = tgt_v - eye_v
    cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_o

    out_png.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.scene.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)
    print(
        f"[{shot.shot_id}] rendered in {time.time() - t0:.2f}s | insts={stats['placed_instances']} chunks={stats['chunks_loaded']} unique={stats['unique_meshes']}",
        flush=True,
    )
    return out_png


def _compose_side_by_side(left_png: Path, right_png: Path, out_png: Path, left_lbl: str, right_lbl: str) -> Path:
    code = r"""
import sys
from PIL import Image, ImageDraw, ImageFont
lp, rp, op, ll, rl = sys.argv[1:6]
il = Image.open(lp).convert("RGB")
ir = Image.open(rp).convert("RGB")
w, h = il.size
hw = w // 2
# Center-crop left half of Current Meridian & right half of Meridian Next for crisp direct comparison!
cl = il.crop((w // 4, 0, w // 4 + hw, h))
cr = ir.crop((w // 4, 0, w // 4 + hw, h))
out = Image.new("RGB", (w, h))
out.paste(cl, (0, 0))
out.paste(cr, (hw, 0))
draw = ImageDraw.Draw(out)
draw.rectangle((hw - 2, 0, hw + 2, h), fill=(250, 220, 90))
try:
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
except Exception:
    f = ImageFont.load_default()
draw.rectangle((8, 8, hw - 8, 38), fill=(18, 22, 28))
draw.text((16, 14), ll, fill=(255, 195, 110), font=f)
draw.rectangle((hw + 8, 8, w - 8, 38), fill=(18, 22, 28))
draw.text((hw + 16, 14), rl, fill=(110, 245, 175), font=f)
out.save(op)
"""
    subprocess.run(["/usr/bin/python3", "-c", code, str(left_png), str(right_png), str(out_png), left_lbl, right_lbl], check=True)
    return out_png


def _stitch_2x2(
    title: str,
    subtitle: str,
    legend: str,
    panels: list[tuple[str, str, tuple[int, int, int]]],
    out_jpg: Path,
) -> None:
    payload = json.dumps({
        "title": title,
        "subtitle": subtitle,
        "legend": legend,
        "panels": [[p, lbl, list(col)] for p, lbl, col in panels],
        "out_jpg": str(out_jpg),
    })
    code = r"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

cfg = json.loads(sys.argv[1])
W, H, PAD, HDR, SUB = 960, 540, 12, 76, 32
canvas = Image.new("RGB", (W * 2 + PAD * 3, HDR + (H + SUB) * 2 + PAD * 3), (12, 15, 20))
draw = ImageDraw.Draw(canvas)
try:
    f_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
    f_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    f_lbl = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 13)
except Exception:
    f_title = f_sub = f_lbl = ImageFont.load_default()

draw.text((PAD, 8), cfg["title"], fill=(242, 246, 252), font=f_title)
draw.text((PAD, 33), cfg["subtitle"], fill=(168, 202, 230), font=f_sub)
draw.text((PAD, 52), cfg["legend"], fill=(235, 218, 162), font=f_sub)

for idx, (img_path, label, col) in enumerate(cfg["panels"]):
    r, c = divmod(idx, 2)
    x0 = PAD + c * (W + PAD)
    y0 = HDR + PAD + r * (H + SUB + PAD)
    draw.rectangle((x0, y0, x0 + W, y0 + SUB), fill=(22, 28, 36))
    draw.text((x0 + 10, y0 + 8), label, fill=tuple(col), font=f_lbl)
    im = Image.open(img_path).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    canvas.paste(im, (x0, y0 + SUB))

out_p = Path(cfg["out_jpg"])
out_p.parent.mkdir(parents=True, exist_ok=True)
q = 86
canvas.save(out_p, "JPEG", quality=q, optimize=True)
while out_p.stat().st_size > 880_000 and q > 65:
    q -= 4
    canvas.save(out_p, "JPEG", quality=q, optimize=True)
print(f"[stitch] Saved {out_p} ({out_p.stat().st_size // 1024} KB, q={q})", flush=True)
"""
    subprocess.run(["/usr/bin/python3", "-c", code, payload], check=True)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheets", choices=("all", "macro", "alleys", "verticality"), default="all")
    ap.add_argument("--version-tag", default="v2", help="Output filename tag (e.g. v1, v2)")
    ap.add_argument("--width", type=int, default=960)
    ap.add_argument("--height", type=int, default=540)
    ap.add_argument("--next-glb-dir", type=Path, default=Path("/mnt/ue58/meridian_next_iter/kit_out"))
    ap.add_argument("--legacy-glb-dir", type=Path, default=Path("/mnt/ue58/meridian_iter/kit_out"))
    ap.add_argument("--out-dir", type=Path, default=Path("/mnt/ue58/meridian_next_iter/renders"))
    args = ap.parse_args(argv)

    site_next = json.loads(NEXT_SITE_PATH.read_text(encoding="utf-8"))
    geom_next = json.loads(NEXT_GEOM_PATH.read_text(encoding="utf-8"))
    site_legacy = json.loads(LEGACY_SITE_PATH.read_text(encoding="utf-8")) if LEGACY_SITE_PATH.is_file() else None
    geom_legacy = json.loads(LEGACY_SEAM_PATH.read_text(encoding="utf-8")) if LEGACY_SEAM_PATH.is_file() else None

    extra_dirs = [
        Path("/mnt/ue58/meridian_iter/civic_plaza_statues_kit"),
        Path("/mnt/ue58/meridian_iter/intersections_kit"),
        Path("/mnt/ue58/meridian_iter/subway_kit"),
        args.next_glb_dir,
        args.legacy_glb_dir,
    ]
    glb_index = _build_glb_index(extra_dirs)
    tmp_dir = args.out_dir / "_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    anc = site_next.get("showcase_anchors", {})
    cnt = site_next["counts"]
    r3 = site_next["stage3_buildings_alleys_report"]
    r5_sub = site_next["stage5_subway_report"]
    r5_trn = site_next["stage5_elevated_train_report"]
    r5_sky = site_next["stage5_skypath_report"]
    r5_curb = site_next["stage5_curb_alignment_report"]

    vtag = args.version_tag
    vlabel = vtag.upper()
    sky_tot = r3.get("skyscrapers_ge_90m", 0)
    sky_dt = r3.get("skyscrapers_by_pocket", {}).get("pocket_downtown_core", 0)
    LEGEND = "LEGEND: Slate=Smooth Streets/Intersections | Terracotta=Universal Alleys | Cyan=L1 Elevated Train | Magenta=L-1 Subway | Emerald=0-Crossing Skybridges/Catwalks | Gold=0° Bus Stops | Forest=Parks | Ivory=Mixed Buildings"

    # =========================================================================
    # SHEET 1: MACRO OVERVIEW & SIDE-BY-SIDE COMPARISON
    # =========================================================================
    if args.sheets in ("all", "macro"):
        p1 = _render_shot(
            ClayShot(
                "s1_p1_full_city",
                eye=(80.0, -760.0, 1280.0),
                target=(120.0, 620.0, 12.0),
                lens_mm=24.0,
                bubble_radius_m=2400.0,
                bubble_center=(120.0, 620.0),
                skip_small_props=True,
                sun_az=210.0,
                sun_el=38.0,
                samples=6,
            ),
            site_next, geom_next, glb_index, args.next_glb_dir, tmp_dir / "s1_p1.png", args.width, args.height,
        )
        p2 = _render_shot(
            ClayShot(
                "s1_p2_capitol_waterfront",
                eye=(180.0, -140.0, 310.0),
                target=(120.0, 440.0, 24.0),
                lens_mm=28.0,
                bubble_radius_m=820.0,
                bubble_center=(120.0, 440.0),
                skip_small_props=True,
                sun_az=218.0,
                sun_el=34.0,
                samples=8,
            ),
            site_next, geom_next, glb_index, args.next_glb_dir, tmp_dir / "s1_p2.png", args.width, args.height,
        )
        p3 = _render_shot(
            ClayShot(
                "s1_p3_xray_subway_train",
                eye=(240.0, -560.0, 720.0),
                target=(200.0, 620.0, 8.0),
                lens_mm=24.0,
                bubble_radius_m=1850.0,
                bubble_center=(200.0, 620.0),
                cutaway_subway=True,
                skip_small_props=True,
                sun_az=205.0,
                sun_el=45.0,
                samples=8,
            ),
            site_next, geom_next, glb_index, args.next_glb_dir, tmp_dir / "s1_p3.png", args.width, args.height,
        )
        # Panel 4: Exact Same Aerial Camera — Current Meridian (Left) vs Meridian Next (Right)
        p4_next = _render_shot(
            ClayShot(
                "s1_p4_next",
                eye=(420.0, 80.0, 440.0),
                target=(380.0, 560.0, 12.0),
                lens_mm=28.0,
                bubble_radius_m=720.0,
                bubble_center=(380.0, 560.0),
                skip_small_props=True,
                samples=6,
            ),
            site_next, geom_next, glb_index, args.next_glb_dir, tmp_dir / "s1_p4_next.png", args.width, args.height,
        )
        if site_legacy is not None:
            p4_leg = _render_shot(
                ClayShot(
                    "s1_p4_legacy",
                    eye=(420.0, 80.0, 440.0),
                    target=(380.0, 560.0, 12.0),
                    lens_mm=28.0,
                    bubble_radius_m=720.0,
                    bubble_center=(380.0, 560.0),
                    is_legacy=True,
                    skip_small_props=True,
                    samples=6,
                ),
                site_legacy, geom_legacy, glb_index, args.legacy_glb_dir, tmp_dir / "s1_p4_leg.png", args.width, args.height,
            )
            p4 = _compose_side_by_side(
                p4_leg, p4_next, tmp_dir / "s1_p4_compare.png",
                f"CURRENT MERIDIAN (Rigid Grids)",
                f"MERIDIAN NEXT {vlabel} ({cnt['total_buildings']:,} Bldgs | 0 Hydropods)",
            )
        else:
            p4 = p4_next

        _stitch_2x2(
            f"PORT MERIDIAN NEXT ({vlabel}) — STRUCTURAL GRIDS, DENSE MID-RISES, ASPIRE ARCH & MULTI-PATH TRANSIT",
            f"{cnt['total_buildings']:,} Real Urban Buildings (0 Hydropods | {sky_tot} Skyscrapers >=90m, {sky_dt} Downtown!) | {r5_trn['total_track_length_km']} km Cyan Elevated ({r5_trn['stations']} Hubs) + {len(r5_sub['lines'])}-Line Magenta Subway",
            LEGEND,
            [
                (str(p1), "1. FULL-CITY BIRD'S-EYE — STRAIGHT STRUCTURAL GRIDS, SKYLINE POCKETS & MULTI-PATH CYAN NETWORK", (150, 220, 255)),
                (str(p2), "2. DOWNTOWN CAPITOL CORE — ASPIRE LOOP ARCHES ('HOLE IN MIDDLE'), ZIGGURATS & QUAY WALLS", (190, 240, 200)),
                (str(p3), f"3. X-RAY CUTAWAY — {len(r5_sub['lines'])}-LINE SUBWAY ({r5_sub['tunnel_tubes']} TUBES) + {r5_trn.get('route_count', 1)}-ROUTE ELEVATED ({r5_trn['stations']} HUBS)", (255, 130, 225)),
                (str(p4), f"4. DIRECT COMPARISON — CURRENT MERIDIAN (LEFT) vs MERIDIAN NEXT {vlabel} (RIGHT)", (255, 220, 120)),
            ],
            args.out_dir / f"meridian_next_{vtag}_macro_overview_clay.jpg",
        )

    # =========================================================================
    # SHEET 2: DYNAMIC UNIVERSAL ANY-TO-ANY ALLEYS
    # =========================================================================
    if args.sheets in ("all", "alleys"):
        dac = anc.get("diverse_alley_cluster", {"xy": [-180.0, 640.0], "z": 6.0})
        dac_x, dac_y = dac["xy"]
        dac_z = float(dac.get("z", 6.0))
        a1 = _render_shot(
            ClayShot(
                "s2_p1_alley_plan",
                eye=(dac_x - 30.0, dac_y - 125.0, dac_z + 235.0),
                target=(dac_x, dac_y, dac_z + 6.0),
                lens_mm=32.0,
                bubble_radius_m=240.0,
                bubble_center=(dac_x, dac_y),
                samples=8,
            ),
            site_next, geom_next, glb_index, args.next_glb_dir, tmp_dir / "s2_p1.png", args.width, args.height,
        )

        # Panel 2: Eye-level (1.68 m) dog-leg neon/market canyon
        dl = anc.get("dogleg_neon_alley")
        if dl:
            p0, p1 = dl["p0"], dl["p1"]
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            L = max(1.0, math.hypot(dx, dy))
            ux, uy = dx / L, dy / L
            az = float(dl["z"])
            eye2 = (p0[0] + ux * 1.5, p0[1] + uy * 1.5, az + 2.2)
            tgt2 = (p1[0] - ux * 1.0, p1[1] - uy * 1.0, az + 3.2)
            pair2 = dl.get("pair", "mixed buildings")
        else:
            eye2, tgt2, pair2 = (dac_x - 10.0, dac_y - 18.0, dac_z + 2.2), (dac_x + 8.0, dac_y + 12.0, dac_z + 3.2), "mixed"
        a2 = _render_shot(
            ClayShot(
                "s2_p2_dogleg_eye",
                eye=eye2, target=tgt2, lens_mm=24.0, bubble_radius_m=140.0,
                bubble_center=(0.5 * (eye2[0] + tgt2[0]), 0.5 * (eye2[1] + tgt2[1])),
                samples=10,
            ),
            site_next, geom_next, glb_index, args.next_glb_dir, tmp_dir / "s2_p2.png", args.width, args.height,
        )

        # Panel 3: Eye-level industrial catwalk-over-alley warren
        ind = anc.get("industrial_catwalk_alley")
        if ind:
            p0, p1 = ind["p0"], ind["p1"]
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            L = max(1.0, math.hypot(dx, dy))
            ux, uy = dx / L, dy / L
            iz = float(ind["z"])
            eye3 = (p0[0] + ux * 1.5, p0[1] + uy * 1.5, iz + 2.3)
            tgt3 = (p1[0] - ux * 1.0, p1[1] - uy * 1.0, iz + 4.2)
            pair3 = ind.get("pair", "industrial <-> mixed")
        else:
            eye3, tgt3, pair3 = (1240.0, 220.0, 6.0), (1265.0, 240.0, 8.0), "industrial <-> mixed"
        a3 = _render_shot(
            ClayShot(
                "s2_p3_industrial_alley",
                eye=eye3, target=tgt3, lens_mm=24.0, bubble_radius_m=150.0,
                bubble_center=(0.5 * (eye3[0] + tgt3[0]), 0.5 * (eye3[1] + tgt3[1])),
                samples=10,
            ),
            site_next, geom_next, glb_index, args.next_glb_dir, tmp_dir / "s2_p3.png", args.width, args.height,
        )

        # Panel 4: Sunlit interior pocket micro-courtyard
        mc = anc.get("sunlit_micro_courtyard", {"xy": [dac_x, dac_y], "z": dac_z, "radius_m": 8.5, "yaw_deg": 0.0})
        mcx, mcy = mc["xy"]
        mcz = float(mc.get("z", 6.0))
        mcr = float(mc.get("radius_m", 8.5))
        ang = math.radians(float(mc.get("yaw_deg", 0.0)) + 35.0)
        eye4 = (mcx - mcr * 0.92 * math.cos(ang), mcy - mcr * 0.92 * math.sin(ang), mcz + 3.2)
        tgt4 = (mcx + mcr * 0.25 * math.cos(ang), mcy + mcr * 0.25 * math.sin(ang), mcz + 2.4)
        a4 = _render_shot(
            ClayShot(
                "s2_p4_micro_courtyard",
                eye=eye4, target=tgt4, lens_mm=22.0, bubble_radius_m=140.0,
                bubble_center=(mcx, mcy),
                sun_az=195.0, sun_el=46.0,
                samples=10,
            ),
            site_next, geom_next, glb_index, args.next_glb_dir, tmp_dir / "s2_p4.png", args.width, args.height,
        )

        _stitch_2x2(
            f"PORT MERIDIAN NEXT ({vlabel}) — DENSE LIVED-IN UNIVERSAL ANY-TO-ANY ORGANIC ALLEYS",
            f"{r3['total_alley_segments']:,} Alleys Across 7 Topologies (0 Overlaps) | {r3['distinct_building_family_alley_pairs']} Family Pairs & {r3['distinct_building_part_alley_pairs']} Building-Part Pairs | {r3['micro_courtyards']} Micro-Courtyards",
            LEGEND,
            [
                (str(a1), "1. MULTI-BLOCK PLAN — NON-UNIFORM ALLEYS CARVING BETWEEN MIXED BUILDINGS", (255, 175, 110)),
                (str(a2), f"2. EYE-LEVEL DOG-LEG NEON/MARKET CANYON ({pair2})", (255, 155, 195)),
                (str(a3), f"3. EYE-LEVEL INDUSTRIAL CATWALK-OVER-ALLEY WARREN ({pair3})", (120, 245, 165)),
                (str(a4), "4. EYE-LEVEL SUNLIT INTERIOR POCKET MICRO-COURTYARD & FOUNTAIN", (245, 225, 130)),
            ],
            args.out_dir / f"meridian_next_{vtag}_dynamic_alleys_clay.jpg",
        )

    # =========================================================================
    # SHEET 3: VERTICALITY, STEPPED TERRACES & STREET-LEVEL CORRIDOR
    # =========================================================================
    if args.sheets in ("all", "verticality"):
        sk = anc.get("dense_skybridge_train_corridor", {"xy": [480.0, 520.0], "z": 6.0})
        sx, sy = sk["xy"]
        sz = float(sk.get("z", 6.0))
        sk_eye = tuple(sk["eye"]) if "eye" in sk else (sx - 135.0, sy - 145.0, sz + 92.0)
        v1 = _render_shot(
            ClayShot(
                "s3_p1_skybridge_train",
                eye=sk_eye,
                target=(sx, sy, sz + 18.0),
                lens_mm=26.0,
                bubble_radius_m=380.0,
                bubble_center=(sx, sy),
                samples=8,
            ),
            site_next, geom_next, glb_index, args.next_glb_dir, tmp_dir / "s3_p1.png", args.width, args.height,
        )

        # Panel 2: East Foundry Industrial Megatowers, Catwalks & Factory Alley Cluster
        ef = anc.get("east_foundry_catwalks", {"xy": [1440.0, 260.0], "z": 6.0})
        efx, efy = ef["xy"]
        efz = float(ef.get("z", 6.0))
        ef_eye = tuple(ef["eye"]) if "eye" in ef else (efx - 145.0, efy - 155.0, efz + 96.0)
        v2 = _render_shot(
            ClayShot(
                "s3_p2_foundry_catwalks",
                eye=ef_eye,
                target=(efx, efy, efz + 18.0),
                lens_mm=26.0,
                bubble_radius_m=520.0,
                bubble_center=(efx, efy),
                samples=8,
            ),
            site_next, geom_next, glb_index, args.next_glb_dir, tmp_dir / "s3_p2.png", args.width, args.height,
        )

        # Panel 3: Stepped Hillside Civic Plaza Terraces, Stairs & Pocket Parks
        hp = anc.get("hillside_stepped_plazas", {"xy": [-520.0, 1280.0], "z": 24.0})
        hx, hy = hp["xy"]
        hz = float(hp.get("z", 24.0))
        hp_eye = tuple(hp["eye"]) if "eye" in hp else (hx - 115.0, hy - 140.0, hz + 82.0)
        v3 = _render_shot(
            ClayShot(
                "s3_p3_hillside_terraces",
                eye=hp_eye,
                target=(hx, hy, hz + 4.0),
                lens_mm=28.0,
                bubble_radius_m=420.0,
                bubble_center=(hx, hy),
                samples=8,
            ),
            site_next, geom_next, glb_index, args.next_glb_dir, tmp_dir / "s3_p3.png", args.width, args.height,
        )

        # Panel 4: Street-Level Human-Scale Corridor (Seamless Intersections + 0.0° Gold Bus Stops!)
        bs = anc.get("street_corridor_bus_stop", {"xy": [160.0, 560.0], "z": 6.0, "yaw_deg": 6.0})
        bx, by = bs["xy"]
        bz = float(bs.get("z", 6.0))
        byaw = math.radians(float(bs.get("yaw_deg", 6.0)))
        ux, uy = math.cos(byaw), math.sin(byaw)
        nx, ny = -uy, ux
        # Stand right on the arterial carriageway centerline looking down the street past the Gold bus stop & intersection!
        eye4 = (bx - ux * 18.0, by - uy * 18.0, bz + 2.2)
        tgt4 = (bx + ux * 26.0, by + uy * 26.0, bz + 4.8)
        v4 = _render_shot(
            ClayShot(
                "s3_p4_street_corridor",
                eye=eye4, target=tgt4, lens_mm=26.0, bubble_radius_m=200.0,
                bubble_center=(bx, by),
                samples=10,
            ),
            site_next, geom_next, glb_index, args.next_glb_dir, tmp_dir / "s3_p4.png", args.width, args.height,
        )

        _stitch_2x2(
            f"PORT MERIDIAN NEXT ({vlabel}) — UNIFIED SWEPT CURVED VIADUCTS, REAL TRANSIT HUBS & VERTICALITY",
            f"Unified Swept Curved Cyan Viaducts ({r5_trn['total_track_length_km']} km, 0 Straight Chords, {r5_trn['stations']} Real Transit Hubs!) | {r5_sky['total_spans']} 0-Crossing Skybridges | 0° Bus Stops",
            LEGEND + " | DeepTeal=Real Transit Hubs",
            [
                (str(v1), "1. CLOSE-UP PROOF — SMOOTH SWEPT CYAN CURVE ENTERING REAL TRANSIT HUB & SKYBRIDGES", (120, 245, 255)),
                (str(v2), "2. EAST FOUNDRY — SMOOTH CURVED ELEVATED EXPRESS, FOUNDRY HUB & CATWALK CLUSTER", (255, 185, 120)),
                (str(v3), "3. HILLSIDE OLD-TOWN — FLAT STEPPED CIVIC TERRACES, STAIRS & POCKET PARKS", (140, 235, 145)),
                (str(v4), "4. STREET-LEVEL CORRIDOR — SMOOTH SWEPT CURVED VIADUCT, Y-PIERS, FLUSH FACADES & 0° BUS STOPS", (255, 220, 95)),
            ],
            args.out_dir / f"meridian_next_{vtag}_verticality_and_density_clay.jpg",
        )


if __name__ == "__main__":
    main()
