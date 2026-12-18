#!/usr/bin/env python3
"""Procedural Bare-Ground Wedge, Pocket-Park, Civic-Plaza & Statue Infill Engine.

`Tools/sites/city_gen/city_void_plaza_infiller.py`

Detects and covers uncovered bare-ground patches and triangular non-parallel
street/district grid-intersection wedges inside ANY SpaceGame city manifest
(`Content/Places/meridian_v2.json`, `Content/Places/mos_karran_v2.json`, or any
future `spacegame_modular_site_v2` city) using a crisp 2.0 m rotated-OBB
occupancy rasterizer.

Core Engineering Guarantees:
  1. Zero Clipping (`>= 1.0 m` Safety Margin):
     Every infill plaza tile, centerpiece statue/monument, planter, bench,
     pergola, bollard, and streetlamp is strictly contained inside the bare
     ground polygon with `>= 1.0 m` clearance from ALL existing buildings,
     roads, streets, transit tracks, landing pads, and enterable doorways.
  2. Climate, District & Wealth Generalization:
     - Temperate Civic Cities (e.g. Port Meridian / Arden): honed stone plaza
       tiles (`gw_plaza_courtyard_tile_16m`, `gw_concrete_terrace_pad_12m/24m`),
       olive tree & flowerbed planters, civic planter benches, bistro patios,
       warm 3100K streetlamps, and centerpiece statues/monuments
       (`statue_meridian_navigator_monument_6m` / `statue_concord_founder_obelisk_7m`
       when imported in UE, or live-verified `mkhs_gilded_astrolabe_sculpture_4m` /
       `mkst_kinetic_plaza_wind_sculpture_5m` / `mkhs_tiered_marble_fountain_6m` /
       `st2_civic_plaza_monument_16m`). Industrial/refinery/citadel districts
       automatically omit fragile foliage in favor of architectural monuments,
       bollards, benches, and lamps.
     - Arid Desert Cities (e.g. Mos Karran / Kharis, 100% desert-lore locked):
       sandstone bazaar paving (`fs_bazaar_plaza_tile_8m`), shaded pergolas &
       tarp stalls, low adobe/stone benches, warm 2500K desert lanterns, and
       desert oasis monuments/cistern shrines (`statue_kharis_waterbearer_fountain_5m`
       when imported, or live-verified `st2_civic_plaza_monument_16m` scaled as a
       sandstone obelisk monument, `sh2_moisture_cistern_cluster`,
       `mkf_water_cistern_pod`, `sh2_holo_banner_pylon`). ZERO grass, lawns,
       olive trees, glass, trams, or cool blue lights!
  3. Exact Elevation Matching:
     Samples the city's `terrace_field` heightfield blended gently with adjacent
     street/plaza surfaces so paving skirts seat seamlessly on sloped hillsides
     and every statue/prop rests flush on top of its plaza deck.
  4. Deterministic, Idempotent & UE 5.8 Budget Safe:
     Tags generated instances via `plaza_void_infill_report` slice metadata and
     lights via `"source": "plaza_void_infill"`, so re-running replaces previous
     infill cleanly with zero duplication while staying strictly under 65,000
     HISM instances and 15.0 MB JSON size.

CLI Usage:
    python3 Tools/sites/city_gen/city_void_plaza_infiller.py --audit Content/Places/meridian_v2.json
    python3 Tools/sites/city_gen/city_void_plaza_infiller.py --apply Content/Places/meridian_v2.json
    python3 Tools/sites/city_gen/city_void_plaza_infiller.py --apply Content/Places/mos_karran_v2.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
from array import array
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

REPO_ROOT = Path(__file__).resolve().parents[3]
CONTENT_DIR = REPO_ROOT / "Content"
REGISTRY_PATH = REPO_ROOT / "SourceAssets" / "generated" / "modular_master_registry.json"

if str(REPO_ROOT / "Tools" / "sites") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "Tools" / "sites"))

# Grid occupancy bit flags (2.0 m resolution)
BIT_SURFACE = 1         # Existing paved roads, streets, plazas, plinths, aprons, sidewalks
BIT_BUILDING = 2        # Existing buildings, walls, towers, rail tracks, structures
BIT_PROP = 4            # Existing ground props
BIT_PAD_EXCL = 8        # Landing pad blast-clearance zones
BIT_DOORWAY_EXCL = 16   # Enterable doorway apron clearance zones
BIT_URBAN = 32          # Inside urban perimeter (and above water)
BIT_NEW_PAVING = 64     # Newly laid plaza paving tiles from this pass
BIT_NEW_PROP = 128      # Newly placed infill props/statues from this pass

OBSTACLE_BITS = BIT_SURFACE | BIT_BUILDING | BIT_PAD_EXCL | BIT_DOORWAY_EXCL

# Token classifiers matching SpaceGame's modular kits
SURFACE_TOKENS: tuple[str, ...] = (
    "plinth",
    "terrace_pad",
    "paved_road",
    "boulevard",
    "side_street",
    "intersection_plaza",
    "plaza_courtyard_tile",
    "bazaar_plaza_tile",
    "deckway",
    "industrial_junction",
    "boardwalk",
    "gravel_dirt",
    "harbor_promenade_quay",
    "cargo_pad_apron",
    "landing_pad",
    "back_alley",
    "retaining_embankment",
    "dune_glacis",
    "apron",
    "road_",
    "sidewalk",
    "courtyard_tile",
    "plaza_tile",
    "concourse",
    "quay",
    "promenade",
    "dock_pier",
    "pier_",
    "canal",
    "water_basin",
    "foundation_skirt",
    "int_floor",
    "pad_slab",
    "landing_bay",
    "seawall",
    "breakwater",
)

OVERHEAD_TOKENS: tuple[str, ...] = (
    "skybridge",
    "skywalk",
    "viaduct",
    "magrail_track",
    "catenary_arch",
    "onramp",
    "catwalk",
    "overhead_",
    "hanging_cage",
    "cable_festoon",
    "lantern_span",
    "blade_sign",
    "noodle_sign",
    "condenser_unit",
    "sconce_pair",
    "security_camera",
    "awning_canopy",
    "pipe_gantry",
    "courtyard_arch",
    "multilayer_catenary",
    "wayfinding_arch",
    "sub_tunnel_tube",
    "sub_station_concourse",
)

PROP_PREFIXES: tuple[str, ...] = (
    "mkst_",
    "mkhs_",
    "mkf_",
    "mkh_",
    "mku_",
    "mktr_",
    "mkvm_",
    "mkl_",
    "mk_",
    "jv_",
    "statue_",
)

# Verified live UE 5.8 Nanite static mesh paths (exact case-sensitive /Game/ paths)
VERIFIED_ASSET_PATHS: dict[str, str] = {
    # Paving & Plazas (deep skirts so zero floating on sloped terrain)
    "gw_plaza_courtyard_tile_16m": "/Game/Art/Modular/groundworks_kit/SM_gw_plaza_courtyard_tile_16m.SM_gw_plaza_courtyard_tile_16m",
    "gw_concrete_terrace_pad_12m": "/Game/Art/Modular/groundworks_kit/SM_gw_concrete_terrace_pad_12m.SM_gw_concrete_terrace_pad_12m",
    "gw_concrete_terrace_pad_24m": "/Game/Art/Modular/groundworks_kit/SM_gw_concrete_terrace_pad_24m.SM_gw_concrete_terrace_pad_24m",
    "fs_bazaar_plaza_tile_8m": "/Game/Art/Modular/FrontierShanty/SM_fs_bazaar_plaza_tile_8m.SM_fs_bazaar_plaza_tile_8m",
    # Statues, Monuments & Sculptures (Live UE 5.8 Nanite!)
    "mkhs_gilded_astrolabe_sculpture_4m": "/Game/Art/Modular/MicroKitHighSociety/SM_mkhs_gilded_astrolabe_sculpture_4m.SM_mkhs_gilded_astrolabe_sculpture_4m",
    "mkst_kinetic_plaza_wind_sculpture_5m": "/Game/Art/Modular/MicroKitUrbanStreetscape/SM_mkst_kinetic_plaza_wind_sculpture_5m.SM_mkst_kinetic_plaza_wind_sculpture_5m",
    "mkhs_tiered_marble_fountain_6m": "/Game/Art/Modular/MicroKitHighSociety/SM_mkhs_tiered_marble_fountain_6m.SM_mkhs_tiered_marble_fountain_6m",
    "mkhs_reflecting_pool_jet_basin_4m": "/Game/Art/Modular/MicroKitHighSociety/SM_mkhs_reflecting_pool_jet_basin_4m.SM_mkhs_reflecting_pool_jet_basin_4m",
    "mkhs_brass_wayfinding_monolith_3m": "/Game/Art/Modular/MicroKitHighSociety/SM_mkhs_brass_wayfinding_monolith_3m.SM_mkhs_brass_wayfinding_monolith_3m",
    "mkhs_ceremonial_banner_pylon_6m": "/Game/Art/Modular/MicroKitHighSociety/SM_mkhs_ceremonial_banner_pylon_6m.SM_mkhs_ceremonial_banner_pylon_6m",
    "st2_civic_plaza_monument_16m": "/Game/Art/Modular/starport_town_v2/SM_st2_civic_plaza_monument_16m.SM_st2_civic_plaza_monument_16m",
    "sh2_moisture_cistern_cluster": "/Game/Art/Modular/shanty_v2/SM_sh2_moisture_cistern_cluster.SM_sh2_moisture_cistern_cluster",
    "sh2_holo_banner_pylon": "/Game/Art/Modular/shanty_v2/SM_sh2_holo_banner_pylon.SM_sh2_holo_banner_pylon",
    "mkf_water_cistern_pod": "/Game/Art/Modular/MicroKitFrontier/SM_mkf_water_cistern_pod.SM_mkf_water_cistern_pod",
    "fs_water_cistern_tank": "/Game/Art/Modular/FrontierShanty/SM_fs_water_cistern_tank.SM_fs_water_cistern_tank",
    # Future Tier-3 Hero Statues Kit (auto-enabled once imported to Content/Art/Modular/civic_plaza_statues_kit/)
    "statue_meridian_navigator_monument_6m": "/Game/Art/Modular/civic_plaza_statues_kit/SM_statue_meridian_navigator_monument_6m.SM_statue_meridian_navigator_monument_6m",
    "statue_concord_founder_obelisk_7m": "/Game/Art/Modular/civic_plaza_statues_kit/SM_statue_concord_founder_obelisk_7m.SM_statue_concord_founder_obelisk_7m",
    "statue_kharis_waterbearer_fountain_5m": "/Game/Art/Modular/civic_plaza_statues_kit/SM_statue_kharis_waterbearer_fountain_5m.SM_statue_kharis_waterbearer_fountain_5m",
    # Temperate Pocket-Park & Civic Plaza Furniture
    "mkhs_sculpted_olive_tree_planter_3m": "/Game/Art/Modular/MicroKitHighSociety/SM_mkhs_sculpted_olive_tree_planter_3m.SM_mkhs_sculpted_olive_tree_planter_3m",
    "mkst_tree_grate_planter_bed_4m": "/Game/Art/Modular/MicroKitUrbanStreetscape/SM_mkst_tree_grate_planter_bed_4m.SM_mkst_tree_grate_planter_bed_4m",
    "mkst_terraced_flowerbed_divider_6m": "/Game/Art/Modular/MicroKitUrbanStreetscape/SM_mkst_terraced_flowerbed_divider_6m.SM_mkst_terraced_flowerbed_divider_6m",
    "mkl_atrium_planter_bench_4m": "/Game/Art/Modular/MicroKitLivingCivic/SM_mkl_atrium_planter_bench_4m.SM_mkl_atrium_planter_bench_4m",
    "mkl_potted_palm_planter": "/Game/Art/Modular/MicroKitLivingCivic/SM_mkl_potted_palm_planter.SM_mkl_potted_palm_planter",
    "mkf_civic_planter_bench_4m": "/Game/Art/Modular/MicroKitFrontier/SM_mkf_civic_planter_bench_4m.SM_mkf_civic_planter_bench_4m",
    "mkst_terraced_amphitheater_bench_6m": "/Game/Art/Modular/MicroKitUrbanStreetscape/SM_mkst_terraced_amphitheater_bench_6m.SM_mkst_terraced_amphitheater_bench_6m",
    "mkst_cafe_bistro_patio_set_3m": "/Game/Art/Modular/MicroKitUrbanStreetscape/SM_mkst_cafe_bistro_patio_set_3m.SM_mkst_cafe_bistro_patio_set_3m",
    "mkst_solar_shade_pergola_6m": "/Game/Art/Modular/MicroKitUrbanStreetscape/SM_mkst_solar_shade_pergola_6m.SM_mkst_solar_shade_pergola_6m",
    "mkst_tall_civic_streetlamp_7m": "/Game/Art/Modular/MicroKitUrbanStreetscape/SM_mkst_tall_civic_streetlamp_7m.SM_mkst_tall_civic_streetlamp_7m",
    "mkst_low_path_bollard_cluster_4m": "/Game/Art/Modular/MicroKitUrbanStreetscape/SM_mkst_low_path_bollard_cluster_4m.SM_mkst_low_path_bollard_cluster_4m",
    "mkf_street_kiosk_counter_4m": "/Game/Art/Modular/MicroKitFrontier/SM_mkf_street_kiosk_counter_4m.SM_mkf_street_kiosk_counter_4m",
    "mkf_street_lamp_arch_4m": "/Game/Art/Modular/MicroKitFrontier/SM_mkf_street_lamp_arch_4m.SM_mkf_street_lamp_arch_4m",
    # Arid Desert Oasis & Bazaar Plaza Furniture (100% Kharis-lore clean!)
    "fs_street_lantern_post": "/Game/Art/Modular/FrontierShanty/SM_fs_street_lantern_post.SM_fs_street_lantern_post",
    "fs_market_stall_4m": "/Game/Art/Modular/FrontierShanty/SM_fs_market_stall_4m.SM_fs_market_stall_4m",
    "jv_pole_lantern_and_pennant_6m": "/Game/Art/Modular/jakku_village_kit/SM_jv_pole_lantern_and_pennant_6m.SM_jv_pole_lantern_and_pennant_6m",
    "jv_tarp_pavilion_market_8m": "/Game/Art/Modular/jakku_village_kit/SM_jv_tarp_pavilion_market_8m.SM_jv_tarp_pavilion_market_8m",
    "jv_water_drum_barrel_cluster_4m": "/Game/Art/Modular/jakku_village_kit/SM_jv_water_drum_barrel_cluster_4m.SM_jv_water_drum_barrel_cluster_4m",
    "hs3_homestead_courtyard_pergola_10m": "/Game/Art/Modular/homestead_v3/SM_hs3_homestead_courtyard_pergola_10m.SM_hs3_homestead_courtyard_pergola_10m",
    "mku_battered_concrete_bollard_row_4m": "/Game/Art/Modular/MicroKitUnderworldGrunge/SM_mku_battered_concrete_bollard_row_4m.SM_mku_battered_concrete_bollard_row_4m",
}

STATUE_CENTERPIECE_IDS: frozenset[str] = frozenset({
    "statue_meridian_navigator_monument_6m",
    "statue_concord_founder_obelisk_7m",
    "statue_kharis_waterbearer_fountain_5m",
    "mkhs_gilded_astrolabe_sculpture_4m",
    "mkst_kinetic_plaza_wind_sculpture_5m",
    "mkhs_tiered_marble_fountain_6m",
    "mkhs_reflecting_pool_jet_basin_4m",
    "mkhs_brass_wayfinding_monolith_3m",
    "st2_civic_plaza_monument_16m",
    "sh2_moisture_cistern_cluster",
    "sh2_holo_banner_pylon",
    "mkf_water_cistern_pod",
    "fs_water_cistern_tank",
})

# Default fallback bounds if a part is missing from modular_master_registry.json
FALLBACK_PART_BOUNDS: dict[str, tuple[list[float], list[float]]] = {
    "statue_meridian_navigator_monument_6m": ([-2.15, -2.15, 0.0], [2.15, 2.15, 6.2]),
    "statue_concord_founder_obelisk_7m": ([-1.9, -1.9, 0.0], [1.9, 1.9, 7.2]),
    "statue_kharis_waterbearer_fountain_5m": ([-2.3, -2.3, 0.0], [2.3, 2.3, 5.2]),
    "urb_side_street_cross_12m": ([-6.0, -6.0, -4.0], [6.0, 6.0, 0.3]),
    "urb_side_street_t_12m": ([-6.0, -6.0, -4.0], [6.0, 6.0, 0.3]),
    "urb_side_street_corner_12m": ([-6.0, -6.0, -4.0], [6.0, 6.0, 0.3]),
    "urb_side_street_straight_12m": ([-6.0, -6.0, -4.0], [6.0, 6.0, 0.3]),
    "urb_side_street_cap_12m": ([-6.0, -6.0, -4.0], [6.0, 6.0, 0.3]),
    "sub_entrance_portal_12m": ([-6.2, -3.3, -9.5], [6.2, 3.3, 3.8]),
    "sub_vertical_transfer_core_12m": ([-6.1, -6.1, -9.7], [6.1, 6.1, 13.7]),
}

MAX_EXTERIOR_INSTANCES = 65000
TARGET_MERIDIAN_MAX_INSTANCES = 64920
TARGET_DEFAULT_MAX_INSTANCES = 64500


# ===========================================================================
# 1. Registry & Live UE Asset Helpers
# ===========================================================================
class PartCatalog:
    """Lightweight universal part-bounds lookup backed by modular_master_registry.json."""

    def __init__(self, registry_path: Path = REGISTRY_PATH) -> None:
        self._parts: dict[str, dict[str, Any]] = {}
        if registry_path.is_file():
            reg = json.loads(registry_path.read_text(encoding="utf-8"))
            for kit in reg.get("modular_kits", []):
                for part in kit.get("parts", []):
                    pid = part.get("id") or part.get("part_id") or part.get("name")
                    if pid:
                        self._parts[pid] = part
            for lkit in reg.get("legacy_kits", []):
                for part in lkit.get("parts", []):
                    pid = part.get("id") or part.get("part_id") or part.get("name")
                    if pid and pid not in self._parts:
                        self._parts[pid] = part

    def bounds(self, part_id: str) -> tuple[float, float, float, float, float, float]:
        """Returns (hx, hy, cxl, cyl, zmin, zmax) in meters."""
        rec = self._parts.get(part_id)
        if rec and rec.get("bounds_min") and rec.get("bounds_max"):
            bmin, bmax = rec["bounds_min"], rec["bounds_max"]
        elif part_id in FALLBACK_PART_BOUNDS:
            bmin, bmax = FALLBACK_PART_BOUNDS[part_id]
        else:
            bmin, bmax = [-2.0, -2.0, 0.0], [2.0, 2.0, 3.0]
        hx = max(0.35, 0.5 * (float(bmax[0]) - float(bmin[0])))
        hy = max(0.35, 0.5 * (float(bmax[1]) - float(bmin[1])))
        cxl = 0.5 * (float(bmax[0]) + float(bmin[0]))
        cyl = 0.5 * (float(bmax[1]) + float(bmin[1]))
        return hx, hy, cxl, cyl, float(bmin[2]), float(bmax[2])


def uasset_exists_live(ue_block_path: str) -> bool:
    """True iff the exact case-sensitive .uasset file exists on disk under Content/."""
    if not ue_block_path or not ue_block_path.startswith("/Game/"):
        return False
    pkg = ue_block_path.split(".", 1)[0]
    uasset = CONTENT_DIR / (pkg.removeprefix("/Game/") + ".uasset")
    return uasset.is_file()


def resolve_statue_part(preferred_id: str, fallback_id: str) -> str:
    """Uses the Tier-3 hero statue if already imported in UE Content/, else live verified fallback."""
    pref_path = VERIFIED_ASSET_PATHS.get(preferred_id, "")
    if pref_path and uasset_exists_live(pref_path):
        return preferred_id
    return fallback_id


def classify_part_role(part_id: str) -> str:
    """Classifies a part_id into: skipped | overhead | surface | prop | building."""
    pl = part_id.lower()
    if "ard_forest_conifer_hero_cluster" in pl:
        return "skipped"
    if any(tok in pl for tok in OVERHEAD_TOKENS):
        return "overhead"
    if any(tok in pl for tok in SURFACE_TOKENS):
        return "surface"
    if part_id.startswith(PROP_PREFIXES):
        return "prop"
    return "building"


def surface_deck_offset(part_id: str) -> float:
    """Top walkable surface Z offset above the paving tile's placement origin Z."""
    pl = part_id.lower()
    if "bazaar_plaza_tile" in pl:
        return 0.05
    if "plaza_courtyard_tile" in pl:
        return 0.22
    if "concrete_terrace_pad" in pl:
        return 0.24
    return 0.16


# ===========================================================================
# 2. Generalizable City Geography, Elevation & Climate Helpers
# ===========================================================================
def is_arid_city(doc: dict[str, Any]) -> bool:
    """Detects arid desert cities (Mos Karran / Kharis / desert biomes)."""
    climate = str(doc.get("climate") or "").lower()
    biome = str(doc.get("biome_target") or "").lower()
    name = str(doc.get("name") or "").lower()
    arch = str(doc.get("archetype") or "").lower()
    tokens = ("arid", "desert", "kharis", "sandstone", "dune", "mos_karran")
    return any(t in climate or t in biome or t in name or t in arch for t in tokens)


def make_terrace_sampler(doc: dict[str, Any]) -> Callable[[float, float], float]:
    """Bilinear height sampler directly from `doc['terrace_field']`."""
    tf = doc.get("terrace_field") or {}
    gw = int(tf.get("grid_w", 0))
    gh = int(tf.get("grid_h", 0))
    heights = tf.get("heights_m") or []
    res = float(tf.get("grid_res_m", 16.0))
    ox = float(tf.get("origin_x_m", 0.0))
    oy = float(tf.get("origin_y_m", 0.0))
    datum = float(tf.get("datum_z_m", 0.0))

    def sample(x: float, y: float) -> float:
        if gw < 2 or gh < 2 or not heights:
            return datum
        u = max(0.0, min(float(gw - 1), (x - ox) / res))
        v = max(0.0, min(float(gh - 1), (y - oy) / res))
        ix0 = min(int(u), gw - 2)
        iy0 = min(int(v), gh - 2)
        fx, fy = u - ix0, v - iy0
        r0, r1 = iy0 * gw, (iy0 + 1) * gw
        h0 = heights[r0 + ix0] + (heights[r0 + ix0 + 1] - heights[r0 + ix0]) * fx
        h1 = heights[r1 + ix0] + (heights[r1 + ix0 + 1] - heights[r1 + ix0]) * fx
        return datum + h0 + (h1 - h0) * fy

    return sample


def point_in_polygon(x: float, y: float, poly: list[list[float]]) -> bool:
    """Ray-casting point-in-polygon test."""
    inside = False
    n = len(poly)
    if n < 3:
        return False
    j = n - 1
    for i in range(n):
        xi, yi = float(poly[i][0]), float(poly[i][1])
        xj, yj = float(poly[j][0]), float(poly[j][1])
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def dist_to_polygon_edges(x: float, y: float, poly: list[list[float]]) -> float:
    """Minimum Euclidean distance from (x, y) to any edge of a closed polygon."""
    best2 = float("inf")
    n = len(poly)
    for i in range(n):
        ax, ay = float(poly[i][0]), float(poly[i][1])
        bx, by = float(poly[(i + 1) % n][0]), float(poly[(i + 1) % n][1])
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy
        if l2 < 1e-9:
            d2 = (x - ax) ** 2 + (y - ay) ** 2
        else:
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / l2))
            qx, qy = ax + t * dx, ay + t * dy
            d2 = (x - qx) ** 2 + (y - qy) ** 2
        if d2 < best2:
            best2 = d2
    return math.sqrt(best2)


def make_water_checker(doc: dict[str, Any], z_fn: Callable[[float, float], float]) -> Callable[[float, float], bool]:
    """Returns True for water cells (bay/river/ocean) in coastal cities."""
    name = str(doc.get("name") or "").lower()
    biome = str(doc.get("biome_target") or "").lower()
    if "meridian" in name:
        try:
            import arden_meridian_city_builder as am

            return lambda x, y: bool(am.is_water(x, y)) or z_fn(x, y) < 1.2
        except Exception:
            pass
    if any(t in biome for t in ("coastal", "bay", "estuary", "ocean", "harbor", "island")):
        return lambda x, y: z_fn(x, y) < 1.2
    return lambda _x, _y: False


def make_district_classifier(doc: dict[str, Any]) -> Callable[[float, float], tuple[str, int]]:
    """Returns (district_id, wealth_tier 1..3) for any world (x, y)."""
    name = str(doc.get("name") or "").lower()
    base_wealth = int(doc.get("wealth", 2))
    if "meridian" in name:
        try:
            import arden_meridian_city_builder as am

            wealth_map = {
                "d1_crescent_capitol": 3,
                "d2_west_harbor_ridge": 2,
                "d3_citadel_headland": 2,
                "d4_east_estuary_starport_foundry": 2,
                "d5_upper_river_valley_town": 2,
                "d6_west_ridge_research_suburb": 3,
                "d7_far_west_cove_maritime": 2,
                "d8_far_east_refinery_peninsula": 1,
            }

            def _mer_dist(x: float, y: float) -> tuple[str, int]:
                did = am.dominant_district(x, y)[0]
                return did, wealth_map.get(did, base_wealth)

            return _mer_dist
        except Exception:
            pass

    # Generic fallback using micro_neighborhood_field cells if present
    mnf = doc.get("micro_neighborhood_field") or doc.get("micro_neighborhoods") or {}
    cells = mnf.get("cells") or []
    if cells and isinstance(cells[0], dict) and ("x" in cells[0] or "centre" in cells[0]):
        pts = []
        for c in cells:
            if "centre" in c:
                cx, cy = float(c["centre"][0]), float(c["centre"][1])
            else:
                cx, cy = float(c.get("x", 0.0)), float(c.get("y", 0.0))
            w_val = float(c.get("wealth", base_wealth))
            tier = 3 if w_val >= 0.68 else (2 if w_val >= 0.36 else 1)
            pts.append((cx, cy, str(c.get("district") or c.get("archetype") or name), tier))

        def _generic_dist(x: float, y: float) -> tuple[str, int]:
            best_d2 = float("inf")
            best = (name or "urban_core", base_wealth)
            for cx, cy, did, tier in pts:
                d2 = (x - cx) ** 2 + (y - cy) ** 2
                if d2 < best_d2:
                    best_d2 = d2
                    best = (did, tier)
            return best

        return _generic_dist

    return lambda _x, _y: (name or "urban_core", base_wealth)


# ===========================================================================
# 3. Crisp 2.0 m Rotated-OBB Urban Occupancy Grid & Void Detector
# ===========================================================================
@dataclass
class BareVoidPatch:
    patch_id: int
    cells: list[int]
    area_m2: float
    centroid_x: float
    centroid_y: float
    pole_x: float
    pole_y: float
    inscribed_r_m: float
    bbox_w_m: float
    bbox_h_m: float
    fill_ratio: float
    principal_yaw_deg: float
    district: str
    wealth: int
    is_wedge_like: bool


class UrbanVoidGrid2m:
    """Pure-Python 2.0 m rotated-OBB occupancy grid & bare-ground wedge analyzer."""

    def __init__(
        self,
        doc: dict[str, Any],
        catalog: PartCatalog,
        *,
        cell: float = 2.0,
        closing_radius_m: float = 14.0,
        instance_limit: int | None = None,
    ) -> None:
        self.doc = doc
        self.catalog = catalog
        self.cell = float(cell)
        self.arid = is_arid_city(doc)
        self.z_fn = make_terrace_sampler(doc)
        self.is_water_fn = make_water_checker(doc, self.z_fn)
        self.district_fn = make_district_classifier(doc)

        pids: list[str] = doc.get("block_part_ids") or []
        insts: list[list[Any]] = doc.get("instances") or []
        if instance_limit is not None:
            insts = insts[:instance_limit]

        # Precompute part roles & half-extents
        self.binfo: list[tuple[int, float, float, float, float, float]] = []
        for pid in pids:
            role = classify_part_role(pid)
            if role in ("skipped", "overhead"):
                self.binfo.append((0, 0.0, 0.0, 0.0, 0.0, 0.0))
                continue
            hx, hy, cxl, cyl, _zmin, _zmax = catalog.bounds(pid)
            bit = BIT_SURFACE if role == "surface" else (BIT_PROP if role == "prop" else BIT_BUILDING)
            deck_off = surface_deck_offset(pid) if role == "surface" else 0.0
            self.binfo.append((bit, hx, hy, cxl, cyl, deck_off))

        # Determine domain bounds
        wall_info = doc.get("fortified_perimeter_wall") or {}
        wall_poly_raw = wall_info.get("polygon_vertices")
        self.wall_poly: list[list[float]] | None = (
            wall_poly_raw if (isinstance(wall_poly_raw, list) and len(wall_poly_raw) >= 3) else None
        )
        self._wall_mask_fn: Callable[[float, float], bool] | None = None
        if self.wall_poly is None and "mos_karran" in str(doc.get("name") or "").lower():
            try:
                import kharis_mos_karran_builder as kmk

                self._wall_mask_fn = lambda x, y: bool(
                    kmk.is_inside_wall_polygon(x, y) and kmk.dist_to_wall_ring(x, y) >= 4.0
                )
            except Exception:
                self._wall_mask_fn = None

        if self.wall_poly:
            wxs = [float(p[0]) for p in self.wall_poly]
            wys = [float(p[1]) for p in self.wall_poly]
            xmin, xmax = min(wxs) - 20.0, max(wxs) + 20.0
            ymin, ymax = min(wys) - 20.0, max(wys) + 20.0
        elif self._wall_mask_fn is not None:
            xmin, xmax, ymin, ymax = -520.0, 520.0, -440.0, 440.0
        else:
            xs = [float(r[2]) for r in insts if len(r) >= 4 and self.binfo[int(r[0])][0] in (BIT_SURFACE, BIT_BUILDING)]
            ys = [float(r[3]) for r in insts if len(r) >= 4 and self.binfo[int(r[0])][0] in (BIT_SURFACE, BIT_BUILDING)]
            if not xs:
                xs, ys = [-100.0, 100.0], [-100.0, 100.0]
            pad_b = max(24.0, closing_radius_m + 8.0)
            xmin, xmax = min(xs) - pad_b, max(xs) + pad_b
            ymin, ymax = min(ys) - pad_b, max(ys) + pad_b

        self.x0 = math.floor(xmin / cell) * cell
        self.y0 = math.floor(ymin / cell) * cell
        self.nx = max(1, int(math.ceil((xmax - self.x0) / cell)))
        self.ny = max(1, int(math.ceil((ymax - self.y0) / cell)))
        self.x1 = self.x0 + self.nx * cell
        self.y1 = self.y0 + self.ny * cell
        self.n = self.nx * self.ny
        self.flags = bytearray(self.n)
        self.surf_z = array("f", [float("nan")]) * self.n

        # 1) Rasterize all existing buildings, roads/plazas, and props
        for row in insts:
            if len(row) < 6:
                continue
            bi = int(row[0])
            bit, hx, hy, cxl, cyl, deck_off = self.binfo[bi]
            if bit == 0:
                continue
            x, y, z = float(row[2]), float(row[3]), float(row[4])
            yaw = float(row[5])
            sx = float(row[8]) if len(row) > 8 else 1.0
            sy = float(row[9]) if len(row) > 9 else sx
            self.stamp_obb(
                x, y, yaw, hx * sx, hy * sy, cxl * sx, cyl * sy, bit,
                deck_z=(z + deck_off) if bit == BIT_SURFACE else None,
            )

        # 2) Stamp landing-pad blast-clearance zones
        for pad in doc.get("pads", []):
            centre = pad.get("centre") or pad.get("center") or [0.0, 0.0]
            px, py = float(centre[0]), float(centre[1])
            if pad.get("size_m"):
                sz = pad["size_m"]
                base_r = 0.5 * max(float(v) for v in sz) if isinstance(sz, list) else 0.5 * float(sz)
            else:
                base_r = float(pad.get("radius_m", 18.0))
            excl_r = max(base_r + 2.5, 21.0) if self.arid else max(base_r + 12.5, 31.0)
            self.stamp_circle(px, py, excl_r, BIT_PAD_EXCL)

        # 3) Stamp enterable doorway clearance aprons (>= 3.5 m clear of every portal/rear_portal)
        for erec in (doc.get("enterable") or {}).values():
            if not isinstance(erec, dict):
                continue
            for pkey in ("portal", "rear_portal"):
                pt = erec.get(pkey)
                if pt and len(pt) >= 2:
                    self.stamp_circle(float(pt[0]), float(pt[1]), 3.8, BIT_DOORWAY_EXCL)

        # 3b) Protect fortified city gate caravan approach lanes (10m clear width)
        for gate in (wall_info.get("gates") or []):
            gc = gate.get("centre") or gate.get("center")
            in_n = gate.get("in_normal")
            if gc and in_n and len(gc) >= 2 and len(in_n) >= 2:
                gx, gy = float(gc[0]), float(gc[1])
                nx_g, ny_g = float(in_n[0]), float(in_n[1])
                for step_d in (0.0, 5.0, 10.0, 15.0, 20.0, 25.0):
                    self.stamp_circle(gx + nx_g * step_d, gy + ny_g * step_d, 6.0, BIT_DOORWAY_EXCL)

        # 4) Compute interior urban perimeter mask (BIT_URBAN)
        self._compute_urban_mask(closing_radius_m)

    def idx_to_world(self, idx: int) -> tuple[float, float]:
        ix = idx // self.ny
        iy = idx - ix * self.ny
        return self.x0 + (ix + 0.5) * self.cell, self.y0 + (iy + 0.5) * self.cell

    def world_to_idx(self, x: float, y: float) -> tuple[int, int]:
        return int(math.floor((x - self.x0) / self.cell)), int(math.floor((y - self.y0) / self.cell))

    def stamp_obb(
        self,
        x: float,
        y: float,
        yaw_deg: float,
        hx: float,
        hy: float,
        cxl: float = 0.0,
        cyl: float = 0.0,
        bit: int = BIT_NEW_PAVING,
        *,
        deck_z: float | None = None,
    ) -> None:
        hxs = max(hx, 0.45)
        hys = max(hy, 0.45)
        rad = math.radians(yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        wx = x + cxl * ca - cyl * sa
        wy = y + cxl * sa + cyl * ca
        rbb = math.hypot(hxs, hys)
        cell = self.cell
        ix0 = max(0, int((wx - rbb - self.x0) // cell))
        ix1 = min(self.nx - 1, int((wx + rbb - self.x0) // cell))
        iy0 = max(0, int((wy - rbb - self.y0) // cell))
        iy1 = min(self.ny - 1, int((wy + rbb - self.y0) // cell))
        if ix1 < ix0 or iy1 < iy0:
            return
        flags = self.flags
        surf_z = self.surf_z
        ny = self.ny
        x0, y0 = self.x0, self.y0
        for ix in range(ix0, ix1 + 1):
            dx = (ix + 0.5) * cell + x0 - wx
            base = ix * ny
            dca = dx * ca
            dnsa = -dx * sa
            for iy in range(iy0, iy1 + 1):
                dy = (iy + 0.5) * cell + y0 - wy
                if abs(dca + dy * sa) <= hxs and abs(dnsa + dy * ca) <= hys:
                    idx = base + iy
                    flags[idx] |= bit
                    if deck_z is not None:
                        cur = surf_z[idx]
                        if math.isnan(cur) or deck_z > cur:
                            surf_z[idx] = deck_z

    def stamp_circle(self, cx: float, cy: float, radius: float, bit: int) -> None:
        r2 = radius * radius
        cell = self.cell
        ix0 = max(0, int((cx - radius - self.x0) // cell))
        ix1 = min(self.nx - 1, int((cx + radius - self.x0) // cell))
        iy0 = max(0, int((cy - radius - self.y0) // cell))
        iy1 = min(self.ny - 1, int((cy + radius - self.y0) // cell))
        flags = self.flags
        ny = self.ny
        x0, y0 = self.x0, self.y0
        for ix in range(ix0, ix1 + 1):
            dx = (ix + 0.5) * cell + x0 - cx
            dx2 = dx * dx
            base = ix * ny
            for iy in range(iy0, iy1 + 1):
                dy = (iy + 0.5) * cell + y0 - cy
                if dx2 + dy * dy <= r2:
                    flags[base + iy] |= bit

    def obb_is_clear(
        self,
        x: float,
        y: float,
        yaw_deg: float,
        hx: float,
        hy: float,
        *,
        forbid_bits: int = OBSTACLE_BITS,
        require_bits: int = BIT_URBAN,
        margin_m: float = 1.0,
        cxl: float = 0.0,
        cyl: float = 0.0,
    ) -> bool:
        """True iff every 2m cell covered by OBB expanded by `margin_m` is completely safe."""
        hxs = max(hx + margin_m, 0.9)
        hys = max(hy + margin_m, 0.9)
        rad = math.radians(yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        wx = x + cxl * ca - cyl * sa
        wy = y + cxl * sa + cyl * ca
        rbb = math.hypot(hxs, hys)
        cell = self.cell
        ix0 = int((wx - rbb - self.x0) // cell)
        ix1 = int((wx + rbb - self.x0) // cell)
        iy0 = int((wy - rbb - self.y0) // cell)
        iy1 = int((wy + rbb - self.y0) // cell)
        if ix0 < 0 or iy0 < 0 or ix1 >= self.nx or iy1 >= self.ny:
            return False
        flags = self.flags
        ny = self.ny
        x0, y0 = self.x0, self.y0
        checked = 0
        for ix in range(ix0, ix1 + 1):
            dx = (ix + 0.5) * cell + x0 - wx
            base = ix * ny
            dca = dx * ca
            dnsa = -dx * sa
            for iy in range(iy0, iy1 + 1):
                dy = (iy + 0.5) * cell + y0 - wy
                if abs(dca + dy * sa) <= hxs and abs(dnsa + dy * ca) <= hys:
                    f = flags[base + iy]
                    if (f & forbid_bits) or ((f & require_bits) != require_bits):
                        return False
                    checked += 1
        return checked > 0

    def obb_uncovered_fraction(
        self,
        x: float,
        y: float,
        yaw_deg: float,
        hx: float,
        hy: float,
    ) -> tuple[int, float]:
        """Returns (newly_covered_bare_cells, fraction_bare) for a paving tile OBB."""
        rad = math.radians(yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        rbb = math.hypot(hx, hy)
        cell = self.cell
        ix0 = max(0, int((x - rbb - self.x0) // cell))
        ix1 = min(self.nx - 1, int((x + rbb - self.x0) // cell))
        iy0 = max(0, int((y - rbb - self.y0) // cell))
        iy1 = min(self.ny - 1, int((y + rbb - self.y0) // cell))
        flags = self.flags
        ny = self.ny
        x0, y0 = self.x0, self.y0
        tot = 0
        bare = 0
        for ix in range(ix0, ix1 + 1):
            dx = (ix + 0.5) * cell + x0 - x
            base = ix * ny
            dca = dx * ca
            dnsa = -dx * sa
            for iy in range(iy0, iy1 + 1):
                dy = (iy + 0.5) * cell + y0 - y
                if abs(dca + dy * sa) <= hx and abs(dnsa + dy * ca) <= hy:
                    tot += 1
                    f = flags[base + iy]
                    if (f & BIT_URBAN) and not (f & (BIT_SURFACE | BIT_BUILDING | BIT_PAD_EXCL | BIT_NEW_PAVING)):
                        bare += 1
        return bare, (bare / max(1, tot))

    def sample_paving_z(self, x: float, y: float) -> float:
        """Computes exact flush ground Z from terrace_field gently blended with adjacent curb Z."""
        tz = float(self.z_fn(x, y))
        ix0, iy0 = self.world_to_idx(x, y)
        # Look for nearby existing road/plaza surface within 18m to align curb levels cleanly
        r_cells = int(round(18.0 / self.cell))
        near_zs: list[float] = []
        for dx in range(-r_cells, r_cells + 1, 2):
            ix = ix0 + dx
            if not (0 <= ix < self.nx):
                continue
            base = ix * self.ny
            for dy in range(-r_cells, r_cells + 1, 2):
                iy = iy0 + dy
                if 0 <= iy < self.ny:
                    sz = self.surf_z[base + iy]
                    if not math.isnan(sz) and (tz - 2.5) <= sz <= (tz + 3.5):
                        near_zs.append(float(sz))
        if near_zs:
            near_zs.sort()
            med = near_zs[len(near_zs) // 2]
            # Keep tile deck within ~0.05-0.35m of local ground/curb
            return round(0.55 * tz + 0.45 * med, 2)
        return round(tz, 2)

    def _compute_urban_mask(self, closing_radius_m: float) -> None:
        flags = self.flags
        nx, ny, N = self.nx, self.ny, self.n
        cell = self.cell
        x0, y0 = self.x0, self.y0

        if self.wall_poly:
            poly = self.wall_poly
            for ix in range(nx):
                cx = x0 + (ix + 0.5) * cell
                base = ix * ny
                for iy in range(ny):
                    cy = y0 + (iy + 0.5) * cell
                    if point_in_polygon(cx, cy, poly) and dist_to_polygon_edges(cx, cy, poly) >= 4.0:
                        flags[base + iy] |= BIT_URBAN
            return

        if self._wall_mask_fn is not None:
            mfn = self._wall_mask_fn
            for ix in range(nx):
                cx = x0 + (ix + 0.5) * cell
                base = ix * ny
                for iy in range(ny):
                    cy = y0 + (iy + 0.5) * cell
                    if mfn(cx, cy):
                        flags[base + iy] |= BIT_URBAN
            return

        # Morphological closing of occupied urban footprint (BIT_SURFACE | BIT_BUILDING | BIT_PAD_EXCL)
        r_close = max(3, int(round(closing_radius_m / cell)))
        occ_bits = BIT_SURFACE | BIT_BUILDING | BIT_PAD_EXCL

        dist = array("B", [255]) * N
        q: deque[int] = deque()
        for i in range(N):
            if flags[i] & occ_bits:
                dist[i] = 0
                q.append(i)
        while q:
            u = q.popleft()
            nd = dist[u] + 1
            if nd > r_close + 1:
                continue
            ix = u // ny
            iy = u - ix * ny
            if ix > 0 and dist[u - ny] > nd:
                dist[u - ny] = nd
                q.append(u - ny)
            if ix + 1 < nx and dist[u + ny] > nd:
                dist[u + ny] = nd
                q.append(u + ny)
            if iy > 0 and dist[u - 1] > nd:
                dist[u - 1] = nd
                q.append(u - 1)
            if iy + 1 < ny and dist[u + 1] > nd:
                dist[u + 1] = nd
                q.append(u + 1)

        # Flood-fill exterior from map borders through cells with dist > r_close
        ext = bytearray(N)
        q2: deque[int] = deque()
        for ix in range(nx):
            for iy in (0, ny - 1):
                i = ix * ny + iy
                if dist[i] > r_close and not ext[i]:
                    ext[i] = 1
                    q2.append(i)
        for iy in range(ny):
            for ix in (0, nx - 1):
                i = ix * ny + iy
                if dist[i] > r_close and not ext[i]:
                    ext[i] = 1
                    q2.append(i)
        while q2:
            u = q2.popleft()
            ix = u // ny
            iy = u - ix * ny
            if ix > 0 and not ext[u - ny] and dist[u - ny] > r_close:
                ext[u - ny] = 1
                q2.append(u - ny)
            if ix + 1 < nx and not ext[u + ny] and dist[u + ny] > r_close:
                ext[u + ny] = 1
                q2.append(u + ny)
            if iy > 0 and not ext[u - 1] and dist[u - 1] > r_close:
                ext[u - 1] = 1
                q2.append(u - 1)
            if iy + 1 < ny and not ext[u + 1] and dist[u + 1] > r_close:
                ext[u + 1] = 1
                q2.append(u + 1)

        # Erode non-exterior back by r_close cells -> exact morphological closing
        edist = array("B", [255]) * N
        q3: deque[int] = deque()
        for i in range(N):
            if ext[i]:
                edist[i] = 0
                q3.append(i)
        while q3:
            u = q3.popleft()
            nd = edist[u] + 1
            if nd > r_close:
                continue
            ix = u // ny
            iy = u - ix * ny
            if ix > 0 and edist[u - ny] > nd:
                edist[u - ny] = nd
                q3.append(u - ny)
            if ix + 1 < nx and edist[u + ny] > nd:
                edist[u + ny] = nd
                q3.append(u + ny)
            if iy > 0 and edist[u - 1] > nd:
                edist[u - 1] = nd
                q3.append(u - 1)
            if iy + 1 < ny and edist[u + 1] > nd:
                edist[u + 1] = nd
                q3.append(u + 1)

        is_water = self.is_water_fn
        for ix in range(nx):
            cx = x0 + (ix + 0.5) * cell
            base = ix * ny
            for iy in range(ny):
                i = base + iy
                if edist[i] > r_close:
                    cy = y0 + (iy + 0.5) * cell
                    if not is_water(cx, cy):
                        flags[i] |= BIT_URBAN

    def bfs_dist_to_obstacles(self, include_new_paving: bool = False, max_steps: int = 40) -> array:
        """Multi-source BFS distance (in grid cells) from obstacles/non-urban boundary."""
        N, nx, ny = self.n, self.nx, self.ny
        flags = self.flags
        block_bits = OBSTACLE_BITS | (BIT_NEW_PAVING if include_new_paving else 0)
        dist = array("H", [999]) * N
        q: deque[int] = deque()
        for i in range(N):
            f = flags[i]
            if not (f & BIT_URBAN) or (f & block_bits):
                dist[i] = 0
                q.append(i)
        while q:
            u = q.popleft()
            nd = dist[u] + 1
            if nd > max_steps:
                continue
            ix = u // ny
            iy = u - ix * ny
            if ix > 0 and dist[u - ny] > nd:
                dist[u - ny] = nd
                q.append(u - ny)
            if ix + 1 < nx and dist[u + ny] > nd:
                dist[u + ny] = nd
                q.append(u + ny)
            if iy > 0 and dist[u - 1] > nd:
                dist[u - 1] = nd
                q.append(u - 1)
            if iy + 1 < ny and dist[u + 1] > nd:
                dist[u + 1] = nd
                q.append(u + 1)
        return dist

    def detect_bare_voids(
        self,
        *,
        min_area_m2: float = 36.0,
        include_new_paving: bool = True,
    ) -> tuple[list[BareVoidPatch], dict[str, Any]]:
        """Extracts all contiguous uncovered bare-ground patches >= min_area_m2."""
        N, nx, ny = self.n, self.nx, self.ny
        flags = self.flags
        cell = self.cell
        cell_m2 = cell * cell
        cover_bits = BIT_SURFACE | BIT_BUILDING | BIT_PAD_EXCL | (BIT_NEW_PAVING if include_new_paving else 0)

        d_obs = self.bfs_dist_to_obstacles(include_new_paving=include_new_paving, max_steps=45)
        vis = bytearray(N)
        patches: list[BareVoidPatch] = []
        urban_cells = 0
        bare_cells_total = 0

        for i in range(N):
            f = flags[i]
            if not (f & BIT_URBAN):
                continue
            urban_cells += 1
            if (f & cover_bits) != 0:
                continue
            bare_cells_total += 1
            if vis[i]:
                continue

            q = deque([i])
            vis[i] = 1
            comp: list[int] = []
            while q:
                u = q.popleft()
                comp.append(u)
                ix = u // ny
                iy = u - ix * ny
                if ix > 0:
                    ni = u - ny
                    if not vis[ni] and (flags[ni] & BIT_URBAN) and (flags[ni] & cover_bits) == 0:
                        vis[ni] = 1
                        q.append(ni)
                if ix + 1 < nx:
                    ni = u + ny
                    if not vis[ni] and (flags[ni] & BIT_URBAN) and (flags[ni] & cover_bits) == 0:
                        vis[ni] = 1
                        q.append(ni)
                if iy > 0:
                    ni = u - 1
                    if not vis[ni] and (flags[ni] & BIT_URBAN) and (flags[ni] & cover_bits) == 0:
                        vis[ni] = 1
                        q.append(ni)
                if iy + 1 < ny:
                    ni = u + 1
                    if not vis[ni] and (flags[ni] & BIT_URBAN) and (flags[ni] & cover_bits) == 0:
                        vis[ni] = 1
                        q.append(ni)

            area = len(comp) * cell_m2
            if area < min_area_m2:
                continue

            # Geometry stats: centroid, bounding box, pole of inaccessibility, PCA principal yaw
            sx = sy = 0.0
            min_x = min_y = float("inf")
            max_x = max_y = float("-inf")
            best_d = -1
            pole_idx = comp[0]
            coords: list[tuple[float, float]] = []
            for u in comp:
                wx, wy = self.idx_to_world(u)
                coords.append((wx, wy))
                sx += wx
                sy += wy
                if wx < min_x:
                    min_x = wx
                if wx > max_x:
                    max_x = wx
                if wy < min_y:
                    min_y = wy
                if wy > max_y:
                    max_y = wy
                du = int(d_obs[u])
                if du > best_d:
                    best_d = du
                    pole_idx = u

            inv_n = 1.0 / len(comp)
            cx, cy = sx * inv_n, sy * inv_n
            px, py = self.idx_to_world(pole_idx)
            inscribed_r = max(0.0, (best_d - 0.5) * cell)
            bw = (max_x - min_x) + cell
            bh = (max_y - min_y) + cell
            fill_ratio = area / max(1.0, bw * bh)

            # Principal orientation (2D PCA)
            sxx = syy = sxy = 0.0
            for wx, wy in coords:
                dx, dy = wx - cx, wy - cy
                sxx += dx * dx
                syy += dy * dy
                sxy += dx * dy
            yaw_deg = math.degrees(0.5 * math.atan2(2.0 * sxy, sxx - syy))
            did, wealth = self.district_fn(px, py)
            is_wedge = (fill_ratio <= 0.58) or (max(bw, bh) / max(1.0, min(bw, bh)) >= 1.8)

            patches.append(
                BareVoidPatch(
                    patch_id=len(patches),
                    cells=comp,
                    area_m2=round(area, 1),
                    centroid_x=round(cx, 2),
                    centroid_y=round(cy, 2),
                    pole_x=round(px, 2),
                    pole_y=round(py, 2),
                    inscribed_r_m=round(inscribed_r, 2),
                    bbox_w_m=round(bw, 1),
                    bbox_h_m=round(bh, 1),
                    fill_ratio=round(fill_ratio, 3),
                    principal_yaw_deg=round(yaw_deg, 1),
                    district=did,
                    wealth=wealth,
                    is_wedge_like=is_wedge,
                )
            )

        patches.sort(key=lambda p: p.area_m2, reverse=True)
        for idx_p, p in enumerate(patches):
            p.patch_id = idx_p

        total_patch_area = sum(p.area_m2 for p in patches)
        wedges_count = sum(1 for p in patches if p.is_wedge_like)
        stats = {
            "urban_area_m2": round(urban_cells * cell_m2, 1),
            "bare_total_m2": round(bare_cells_total * cell_m2, 1),
            "bare_pct_of_urban": round(100.0 * bare_cells_total / max(1, urban_cells), 2),
            "patches_ge_36m2_count": len(patches),
            "patches_ge_36m2_area_m2": round(total_patch_area, 1),
            "triangular_wedge_count": wedges_count,
            "tight_wedges_36_90m2": sum(1 for p in patches if 36.0 <= p.area_m2 < 90.0),
            "medium_voids_90_600m2": sum(1 for p in patches if 90.0 <= p.area_m2 < 600.0),
            "large_voids_ge_600m2": sum(1 for p in patches if p.area_m2 >= 600.0),
            "largest_patch_m2": round(patches[0].area_m2, 1) if patches else 0.0,
        }
        return patches, stats


# ===========================================================================
# 4. City Plaza / Pocket-Park / Statue Void Infiller Engine
# ===========================================================================
@dataclass
class InfillPlanItem:
    part_id: str
    palette: str
    x: float
    y: float
    z: float
    yaw_deg: float
    scale: float
    role: str  # "paving" | "statue" | "planter" | "bench" | "lamp" | "shade" | "bollard" | "kiosk"
    zone_kind: str  # "pocket_park" | "civic_plaza" | "tight_wedge"


class _BlockPaletteRegistrar:
    """Appends new part_ids / blocks / palettes to a city JSON cleanly without duplicates."""

    def __init__(self, doc: dict[str, Any]) -> None:
        self.doc = doc
        self.blocks: list[str] = doc.setdefault("blocks", [])
        self.part_ids: list[str] = doc.setdefault("block_part_ids", [])
        self.palette_names: list[str] = doc.setdefault("palette_names", [])
        self._part_to_idx: dict[str, int] = {pid: i for i, pid in enumerate(self.part_ids)}
        self._pal_to_idx: dict[str, int] = {name: i for i, name in enumerate(self.palette_names)}

    def block_idx(self, part_id: str) -> int:
        if part_id in self._part_to_idx:
            return self._part_to_idx[part_id]
        ue_path = VERIFIED_ASSET_PATHS.get(part_id)
        if not ue_path:
            raise KeyError(f"Unverified part_id '{part_id}' not in VERIFIED_ASSET_PATHS")
        idx = len(self.blocks)
        self.blocks.append(ue_path)
        self.part_ids.append(part_id)
        self._part_to_idx[part_id] = idx
        return idx

    def palette_idx(self, preferred: str, fallback_list: tuple[str, ...] = ()) -> int:
        if preferred in self._pal_to_idx:
            return self._pal_to_idx[preferred]
        for fb in fallback_list:
            if fb in self._pal_to_idx:
                return self._pal_to_idx[fb]
        return 0


def strip_previous_plaza_infill(doc: dict[str, Any]) -> dict[str, Any]:
    """Removes any previous `city_void_plaza_infiller` instances & lights (idempotency!)."""
    rep = doc.get("plaza_void_infill_report")
    removed_insts = 0
    if isinstance(rep, dict) and "instance_start_index" in rep and "instance_count" in rep:
        start = int(rep["instance_start_index"])
        cnt = int(rep["instance_count"])
        insts = doc.get("instances") or []
        if cnt > 0 and 0 <= start <= len(insts) and start + cnt <= len(insts):
            del insts[start : start + cnt]
            removed_insts = cnt

    lights = doc.get("lights") or []
    before_l = len(lights)
    doc["lights"] = [
        lt for lt in lights
        if not (isinstance(lt, dict) and (lt.get("source") == "plaza_void_infill" or lt.get("kind") == "plaza_void_infill_lamp"))
    ]
    removed_lights = before_l - len(doc["lights"])
    return {"removed_instances": removed_insts, "removed_lights": removed_lights}


def _compact_meridian_budget_if_needed(
    doc: dict[str, Any],
    needed_slots: int,
    max_total_instances: int,
) -> dict[str, Any]:
    """Reclaims dead C++-skipped conifers & ultra-dense redundant void-infill micro-props
    ONLY when a city is near the 65,000 HISM cap, preserving every single existing test gate."""
    insts: list[list[Any]] = doc.get("instances") or []
    pids: list[str] = doc.get("block_part_ids") or []
    avail = max_total_instances - len(insts)
    if avail >= needed_slots:
        return {"pruned_skipped_conifers": 0, "pruned_redundant_micro_props": 0}

    vi_rep = doc.get("void_infill_report")
    sv_rep = doc.get("street_vibe_report")
    vi0 = int(vi_rep["before_instances"]) if isinstance(vi_rep, dict) and "before_instances" in vi_rep else len(insts)
    sv0 = int(sv_rep["before"]["total_instances"]) if isinstance(sv_rep, dict) and isinstance(sv_rep.get("before"), dict) else len(insts)

    # 1) Always safe: strip C++-skipped `ard_forest_conifer_hero_cluster` (0 visual impact in UE!)
    drop_indices: set[int] = set()
    conif_dropped_pre_vi = 0
    conif_dropped_vi = 0
    for i, row in enumerate(insts):
        if "ard_forest_conifer_hero_cluster" in pids[int(row[0])].lower():
            drop_indices.add(i)
            if i < vi0:
                conif_dropped_pre_vi += 1
            elif i < sv0:
                conif_dropped_vi += 1

    # 2) If still short of needed_slots, thin ONLY ultra-dense micro-props inside the old
    #    void_infill slice [vi0..sv0) that sit within <= 8.0m of another prop (keeps dp < 10m
    #    everywhere so test_city_void_infill.py stays well under 5.0% blank space!).
    still_needed = max(0, needed_slots - (avail + len(drop_indices)))
    redundant_dropped = 0
    if still_needed > 0 and sv0 > vi0 + 3000:
        cell = 8.5
        buckets: dict[tuple[int, int], list[tuple[float, float]]] = defaultdict(list)
        # Seed spatial hash with all pre-existing props [0..vi0) and all street_vibe props [sv0..)
        for i in range(0, len(insts)):
            if vi0 <= i < sv0 or i in drop_indices:
                continue
            pid = pids[int(insts[i][0])]
            if pid.startswith(PROP_PREFIXES):
                x, y = float(insts[i][2]), float(insts[i][3])
                buckets[(int(x // cell), int(y // cell))].append((x, y))

        # Protect all statues/fountains/monuments/kiosks; only thin high-count repetitive benches/patios/planters
        thinnable = {
            "mkst_cafe_bistro_patio_set_3m",
            "mkf_civic_planter_bench_4m",
            "mkhs_sculpted_olive_tree_planter_3m",
            "mkst_solar_shade_pergola_6m",
            "mkf_awning_membrane_civic_4m",
            "mkf_strapped_cargo_cluster",
            "mkst_tree_grate_planter_bed_4m",
            "mkst_terraced_amphitheater_bench_6m",
            "mkh_thruster_service_cradle",
            "mku_battered_concrete_bollard_row_4m",
            "mktr_platform_bench_and_shelter_6m",
        }
        thresh2 = 6.5 * 6.5
        for i in range(vi0, sv0):
            if i in drop_indices:
                continue
            x, y = float(insts[i][2]), float(insts[i][3])
            cx, cy = int(x // cell), int(y // cell)
            pid = pids[int(insts[i][0])]
            is_close = False
            if redundant_dropped < still_needed and pid in thinnable:
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        for ox, oy in buckets.get((cx + dx, cy + dy), ()):
                            if (x - ox) ** 2 + (y - oy) ** 2 < thresh2:
                                is_close = True
                                break
                        if is_close:
                            break
                    if is_close:
                        break
            if is_close:
                drop_indices.add(i)
                redundant_dropped += 1
            else:
                buckets[(cx, cy)].append((x, y))

    if drop_indices:
        doc["instances"] = [row for idx, row in enumerate(insts) if idx not in drop_indices]
        if isinstance(vi_rep, dict) and "before_instances" in vi_rep:
            vi_rep["before_instances"] = max(0, vi0 - conif_dropped_pre_vi)
            if "after_instances" in vi_rep:
                vi_rep["after_instances"] = max(0, int(vi_rep["after_instances"]) - conif_dropped_pre_vi - conif_dropped_vi - redundant_dropped)
        if isinstance(sv_rep, dict) and isinstance(sv_rep.get("before"), dict) and "total_instances" in sv_rep["before"]:
            sv_rep["before"]["total_instances"] = max(0, sv0 - conif_dropped_pre_vi - conif_dropped_vi - redundant_dropped)

    return {
        "pruned_skipped_conifers": conif_dropped_pre_vi + conif_dropped_vi,
        "pruned_redundant_micro_props": redundant_dropped,
    }


def _extract_focal_centers(
    grid: UrbanVoidGrid2m,
    patch: BareVoidPatch,
    d_obs: array,
    *,
    min_spacing_m: float = 34.0,
    max_foci: int = 18,
) -> list[tuple[float, float, float]]:
    """Extracts well-separated inscribed focal centers inside a patch (1 for small/medium,
    multiple spaced centers for large multi-lobe grid-seam wedges)."""
    cell = grid.cell
    # Rank cells by distance from obstacles (widest interior spots first!)
    scored: list[tuple[int, int]] = []
    for u in patch.cells:
        du = int(d_obs[u])
        if du >= 1:
            scored.append((du, u))
    if not scored:
        return [(patch.pole_x, patch.pole_y, patch.inscribed_r_m)]
    scored.sort(key=lambda t: (-t[0], t[1]))

    foci: list[tuple[float, float, float]] = []
    min_sp2 = min_spacing_m * min_spacing_m
    for du, u in scored:
        wx, wy = grid.idx_to_world(u)
        ir = max(0.5, (du - 0.5) * cell)
        if all((wx - fx) ** 2 + (wy - fy) ** 2 >= min_sp2 for fx, fy, _ in foci):
            foci.append((wx, wy, ir))
            if len(foci) >= max_foci:
                break
        if patch.area_m2 < 700.0 and len(foci) >= 1:
            break
    return foci


def _choose_zone_kind(patch: BareVoidPatch, arid: bool, rng: random.Random) -> str:
    if patch.area_m2 < 90.0 or patch.inscribed_r_m < 3.2:
        return "tight_wedge"
    dl = patch.district.lower()
    if any(t in dl for t in ("capitol", "starport", "foundry", "refinery", "citadel", "bazaar", "market", "gate")):
        return "civic_plaza" if rng.random() < 0.72 else "pocket_park"
    if arid:
        return "civic_plaza" if rng.random() < 0.50 else "pocket_park"
    return "pocket_park" if rng.random() < 0.65 else "civic_plaza"


def _select_meridian_palette(district: str, role: str) -> str:
    dl = district.lower()
    if role == "planter":
        return "arden_foliage_temperate"
    if "refinery" in dl or "foundry" in dl:
        return "arden_industrial_gritty"
    if "citadel" in dl:
        return "arden_citadel_military"
    if "cove" in dl or "harbor" in dl:
        return "arden_oldtown_maritime"
    return "arden_civic_limestone"


def _select_kharis_palette(wealth: int, role: str) -> str:
    if role == "paving":
        return "mos_karran_sandstone_dust"
    if role in ("statue", "shade"):
        return "mos_karran_merchant_plaster" if wealth >= 2 else "mos_karran_bazaar_cloth"
    return "mos_karran_adobe_poor" if wealth <= 1 else "mos_karran_sandstone_dust"


def _no_foliage_district(district: str) -> bool:
    dl = district.lower()
    return any(t in dl for t in ("refinery", "citadel", "industrial"))


def _place_paving_for_patch(
    grid: UrbanVoidGrid2m,
    patch: BareVoidPatch,
    d_obs: array,
    arid: bool,
    zone_kind: str,
    catalog: PartCatalog,
    rng: random.Random,
    max_tiles_this_patch: int,
) -> list[InfillPlanItem]:
    """Multi-scale greedy inscribed paving strictly inside the bare polygon (>= 1.0 m margin)."""
    placed: list[InfillPlanItem] = []
    # Candidate tile specs: (part_id, scale, min_bare_frac) ordered largest -> smallest
    if arid:
        tile_specs: list[tuple[str, float, float]] = [
            ("fs_bazaar_plaza_tile_8m", 1.60, 0.48),
            ("fs_bazaar_plaza_tile_8m", 1.25, 0.44),
            ("fs_bazaar_plaza_tile_8m", 0.96, 0.40),
            ("fs_bazaar_plaza_tile_8m", 0.72, 0.36),
            ("fs_bazaar_plaza_tile_8m", 0.50, 0.34),
            ("fs_bazaar_plaza_tile_8m", 0.34, 0.32),
        ]
    else:
        tile_specs = [
            ("gw_plaza_courtyard_tile_16m", 1.05, 0.46),
            ("gw_plaza_courtyard_tile_16m", 0.78, 0.42),
            ("gw_plaza_courtyard_tile_16m", 0.54, 0.38),
            ("gw_plaza_courtyard_tile_16m", 0.36, 0.34),
        ]

    # Precompute candidate cells sorted by inscribed clearance descending
    cells_by_clear = sorted(patch.cells, key=lambda u: (-int(d_obs[u]), u))
    yaw_base = patch.principal_yaw_deg
    yaw_options = (yaw_base, (yaw_base + 45.0) % 180.0)
    pal = _select_kharis_palette(patch.wealth, "paving") if arid else _select_meridian_palette(patch.district, "paving")

    for pid, sc, min_bare_frac in tile_specs:
        if len(placed) >= max_tiles_this_patch:
            break
        hx0, hy0, _cxl, _cyl, _zmin, _zmax = catalog.bounds(pid)
        hx, hy = hx0 * sc, hy0 * sc
        min_r_needed = max(hx, hy) + 1.0
        min_d_cells = max(1, int(math.floor(min_r_needed / grid.cell)))
        stride_m = max(2.2, min(hx, hy) * (0.90 if arid else 1.05))
        stride_c = max(1, int(round(stride_m / grid.cell)))

        # Quick skip if patch is too narrow for this tile scale
        if patch.inscribed_r_m + 1.2 < min(hx, hy) + 1.0:
            continue

        # Subsample cells on a deterministic lattice aligned to stride_c for speed
        tried_buckets: set[tuple[int, int]] = set()
        for u in cells_by_clear:
            if len(placed) >= max_tiles_this_patch:
                break
            if int(d_obs[u]) < max(1, min_d_cells - 1):
                break
            f = grid.flags[u]
            if f & BIT_NEW_PAVING:
                continue
            ix = u // grid.ny
            iy = u - ix * grid.ny
            bk = (ix // stride_c, iy // stride_c)
            if bk in tried_buckets:
                continue
            tried_buckets.add(bk)

            wx, wy = grid.idx_to_world(u)
            for yaw in yaw_options:
                if not grid.obb_is_clear(
                    wx, wy, yaw, hx, hy,
                    forbid_bits=OBSTACLE_BITS,
                    require_bits=BIT_URBAN,
                    margin_m=1.0,
                ):
                    continue
                bare_cnt, bare_frac = grid.obb_uncovered_fraction(wx, wy, yaw, hx, hy)
                if bare_cnt < 4 or bare_frac < min_bare_frac:
                    continue

                # Subtle deterministic Z stagger (+/-0.008 m) avoids coplanar Z-fighting
                pz = grid.sample_paving_z(wx, wy) + rng.uniform(-0.008, 0.008)
                deck_z = pz + surface_deck_offset(pid)
                grid.stamp_obb(wx, wy, yaw, hx, hy, 0.0, 0.0, BIT_NEW_PAVING, deck_z=deck_z)
                placed.append(
                    InfillPlanItem(
                        part_id=pid,
                        palette=pal,
                        x=round(wx, 2),
                        y=round(wy, 2),
                        z=round(pz, 3),
                        yaw_deg=round(yaw % 360.0, 1),
                        scale=round(sc, 3),
                        role="paving",
                        zone_kind=zone_kind,
                    )
                )
                break
    return placed


def _try_place_prop(
    grid: UrbanVoidGrid2m,
    catalog: PartCatalog,
    part_id: str,
    palette: str,
    x: float,
    y: float,
    yaw_deg: float,
    scale: float,
    role: str,
    zone_kind: str,
    *,
    require_paving: bool = False,
    margin_obs_m: float = 1.0,
    min_prop_gap_m: float = 0.6,
    placed_props_xy: list[tuple[float, float, float]] | None = None,
) -> InfillPlanItem | None:
    """Validates strict >= 1.0 m obstacle clearance & zero prop-to-prop overlap, then stamps."""
    hx0, hy0, cxl0, cyl0, _zmin, _zmax = catalog.bounds(part_id)
    hx, hy = hx0 * scale, hy0 * scale
    cxl, cyl = cxl0 * scale, cyl0 * scale
    prop_r = max(0.6, math.hypot(hx, hy) * 0.82)

    req_bits = BIT_URBAN | (BIT_NEW_PAVING if require_paving else 0)
    if not grid.obb_is_clear(
        x, y, yaw_deg, hx, hy,
        forbid_bits=OBSTACLE_BITS | BIT_PROP | BIT_NEW_PROP,
        require_bits=req_bits,
        margin_m=margin_obs_m,
        cxl=cxl,
        cyl=cyl,
    ):
        return None

    if placed_props_xy is not None:
        for ox, oy, orad in placed_props_xy:
            if math.hypot(x - ox, y - oy) < (prop_r + orad + min_prop_gap_m):
                return None

    # Determine flush Z on top of new paving tile (or ground terrace)
    ix, iy = grid.world_to_idx(x, y)
    sz = grid.surf_z[ix * grid.ny + iy] if (0 <= ix < grid.nx and 0 <= iy < grid.ny) else float("nan")
    tz = float(grid.z_fn(x, y))
    if not math.isnan(sz) and (tz - 2.5) <= sz <= (tz + 4.0):
        pz = float(sz)
    else:
        pz = tz

    grid.stamp_obb(x, y, yaw_deg, hx + 0.25, hy + 0.25, cxl, cyl, BIT_NEW_PROP)
    if placed_props_xy is not None:
        placed_props_xy.append((x, y, prop_r))

    return InfillPlanItem(
        part_id=part_id,
        palette=palette,
        x=round(x, 2),
        y=round(y, 2),
        z=round(pz, 2),
        yaw_deg=round(yaw_deg % 360.0, 1),
        scale=round(scale, 3),
        role=role,
        zone_kind=zone_kind,
    )


def _dress_focal_park_or_plaza(
    grid: UrbanVoidGrid2m,
    catalog: PartCatalog,
    patch: BareVoidPatch,
    fx: float,
    fy: float,
    inscribed_r: float,
    zone_kind: str,
    arid: bool,
    rng: random.Random,
    placed_props_xy: list[tuple[float, float, float]],
    budget_left: int,
    lights_out: list[dict[str, Any]],
) -> tuple[list[InfillPlanItem], bool]:
    """Dresses one pocket park, civic plaza, or tight wedge with centerpiece statue + furniture."""
    items: list[InfillPlanItem] = []
    has_statue = False
    if budget_left <= 0:
        return items, False

    yaw0 = patch.principal_yaw_deg
    no_foliage = arid or _no_foliage_district(patch.district)

    # ---- A. Tight Wedge Infill (36-90 m² or narrow triangle tips) ----
    if zone_kind == "tight_wedge":
        if arid:
            accent_cands = [
                ("fs_street_lantern_post", 1.0, "lamp"),
                ("mkf_civic_planter_bench_4m", 0.85, "bench"),
                ("mkst_low_path_bollard_cluster_4m", 0.85, "bollard"),
                ("mkf_street_lamp_arch_4m", 0.90, "lamp"),
            ]
        else:
            accent_cands = [
                ("mkst_tall_civic_streetlamp_7m", 0.92, "lamp"),
                ("mkf_civic_planter_bench_4m", 0.88, "bench"),
                ("mkst_low_path_bollard_cluster_4m", 0.88, "bollard"),
            ]
            if not no_foliage:
                accent_cands.insert(0, ("mkhs_sculpted_olive_tree_planter_3m", 0.90, "planter"))

        rng.shuffle(accent_cands)
        for pid, sc, role in accent_cands:
            if len(items) >= min(2, budget_left):
                break
            pal = _select_kharis_palette(patch.wealth, role) if arid else _select_meridian_palette(patch.district, role)
            for dx, dy in ((0.0, 0.0), (1.8, 0.0), (-1.8, 0.0), (0.0, 1.8), (0.0, -1.8)):
                it = _try_place_prop(
                    grid, catalog, pid, pal, fx + dx, fy + dy, yaw0, sc, role, zone_kind,
                    require_paving=False, margin_obs_m=1.0, placed_props_xy=placed_props_xy,
                )
                if it is not None:
                    items.append(it)
                    break
        return items, False

    # ---- B. Centerpiece Monument Statue (REQUIRED on every pocket_park / civic_plaza >= 90 m²!) ----
    if arid:
        statue_pool: list[tuple[str, float]] = [
            (resolve_statue_part("statue_kharis_waterbearer_fountain_5m", "st2_civic_plaza_monument_16m"), 0.36),
            ("sh2_moisture_cistern_cluster", 1.05),
            ("sh2_holo_banner_pylon", 1.05),
            ("mkf_water_cistern_pod", 1.15),
            ("fs_water_cistern_tank", 1.0),
        ]
        # If the real 5m Tier-3 statue is live on disk, use scale 1.0!
        if statue_pool[0][0] == "statue_kharis_waterbearer_fountain_5m":
            statue_pool[0] = ("statue_kharis_waterbearer_fountain_5m", 1.0)
    else:
        nav_pid = resolve_statue_part("statue_meridian_navigator_monument_6m", "mkhs_gilded_astrolabe_sculpture_4m")
        obe_pid = resolve_statue_part("statue_concord_founder_obelisk_7m", "mkst_kinetic_plaza_wind_sculpture_5m")
        statue_pool = [
            (nav_pid, 1.08 if nav_pid.startswith("mkhs_") else 1.0),
            (obe_pid, 1.05 if obe_pid.startswith("mkst_") else 1.0),
            ("mkhs_tiered_marble_fountain_6m", 0.92),
            ("mkhs_brass_wayfinding_monolith_3m", 1.22),
            ("mkhs_reflecting_pool_jet_basin_4m", 0.95),
        ]
        if zone_kind == "civic_plaza" and inscribed_r >= 10.0:
            statue_pool.insert(0, ("st2_civic_plaza_monument_16m", 0.62))

    # Deterministic rotation of statue preference per patch for rich visual variety
    rot_idx = patch.patch_id % len(statue_pool)
    ordered_statues = statue_pool[rot_idx:] + statue_pool[:rot_idx]
    statue_pal = _select_kharis_palette(patch.wealth, "statue") if arid else _select_meridian_palette(patch.district, "statue")

    # Search at focal pole (and slight offsets if needed) with graceful scale step-down
    offsets = [(0.0, 0.0), (1.5, 0.0), (-1.5, 0.0), (0.0, 1.5), (0.0, -1.5), (2.2, 2.2), (-2.2, -2.2)]
    for spid, base_sc in ordered_statues:
        if has_statue:
            break
        for sc_mult in (1.0, 0.80, 0.64):
            sc = base_sc * sc_mult
            for ox, oy in offsets:
                it = _try_place_prop(
                    grid, catalog, spid, statue_pal,
                    fx + ox, fy + oy, yaw0, sc, "statue", zone_kind,
                    require_paving=False, margin_obs_m=1.0, placed_props_xy=placed_props_xy,
                )
                if it is not None:
                    items.append(it)
                    has_statue = True
                    # Subtle warm architectural monument accent light (strictly warm desert on Kharis!)
                    if len(lights_out) < 220:
                        lights_out.append({
                            "kind": "plaza_void_infill_lamp",
                            "source": "plaza_void_infill",
                            "point": [round(it.x, 2), round(it.y, 2), round(it.z + 4.2, 2)],
                            "colour": [1.0, 0.72, 0.34] if arid else [1.0, 0.88, 0.66],
                            "lumens_suggested": 18000 if arid else 22000,
                            "radius_m": 20.0 if arid else 24.0,
                        })
                    break
            if has_statue:
                break

    # ---- C. Perimeter Ring of Benches, Planters, Lamps & Shade ----
    rem = budget_left - len(items)
    if rem <= 0:
        return items, has_statue

    if arid:
        ring_palette_specs: list[tuple[str, float, str]] = [
            ("mkf_civic_planter_bench_4m", 0.92, "bench"),
            ("fs_street_lantern_post", 1.0, "lamp"),
            ("mkst_terraced_amphitheater_bench_6m", 0.82, "bench"),
            ("mkf_street_lamp_arch_4m", 0.92, "lamp"),
            ("mkf_street_kiosk_counter_4m", 0.92, "kiosk"),
            ("mkst_low_path_bollard_cluster_4m", 0.90, "bollard"),
            ("mku_battered_concrete_bollard_row_4m", 0.90, "bollard"),
        ]
        if zone_kind == "civic_plaza":
            ring_palette_specs.insert(2, ("fs_market_stall_4m", 0.95, "shade"))
        elif inscribed_r >= 9.0:
            ring_palette_specs.insert(2, ("hs3_homestead_courtyard_pergola_10m", 0.80, "shade"))
    elif zone_kind == "pocket_park" and not no_foliage:
        ring_palette_specs = [
            ("mkhs_sculpted_olive_tree_planter_3m", 0.98, "planter"),
            ("mkf_civic_planter_bench_4m", 0.95, "bench"),
            ("mkst_tall_civic_streetlamp_7m", 0.95, "lamp"),
            ("mkst_tree_grate_planter_bed_4m", 0.90, "planter"),
            ("mkl_atrium_planter_bench_4m", 0.95, "bench"),
            ("mkst_terraced_flowerbed_divider_6m", 0.88, "planter"),
            ("mkst_solar_shade_pergola_6m", 0.92, "shade"),
        ]
    else:
        ring_palette_specs = [
            ("mkf_civic_planter_bench_4m", 0.95, "bench"),
            ("mkst_tall_civic_streetlamp_7m", 0.95, "lamp"),
            ("mkst_terraced_amphitheater_bench_6m", 0.88, "bench"),
            ("mkst_low_path_bollard_cluster_4m", 0.92, "bollard"),
            ("mkst_cafe_bistro_patio_set_3m", 0.95, "bench"),
            ("mkf_street_kiosk_counter_4m", 0.95, "kiosk"),
            ("mkst_solar_shade_pergola_6m", 0.92, "shade"),
        ]
        if not no_foliage:
            ring_palette_specs.insert(1, ("mkhs_sculpted_olive_tree_planter_3m", 0.95, "planter"))

    # Place 2-6 perimeter elements cleanly around the centerpiece monument
    target_ring_count = min(rem, 6 if inscribed_r >= 9.0 else (4 if inscribed_r >= 5.5 else 2))
    ring_r_primary = max(3.6, min(inscribed_r * 0.62, 8.5))
    n_angles = max(6, target_ring_count * 2)
    base_rad = math.radians(yaw0)

    for k in range(n_angles):
        if len(items) - (1 if has_statue else 0) >= target_ring_count:
            break
        ang = base_rad + (2.0 * math.pi * k) / n_angles
        pid, sc, role = ring_palette_specs[k % len(ring_palette_specs)]
        pal = _select_kharis_palette(patch.wealth, role) if arid else _select_meridian_palette(patch.district, role)
        # Face inward toward the centerpiece statue!
        inward_yaw = (math.degrees(ang) + 180.0) % 360.0
        for rr in (ring_r_primary, ring_r_primary * 0.72, ring_r_primary * 1.25):
            px = fx + math.cos(ang) * rr
            py = fy + math.sin(ang) * rr
            it = _try_place_prop(
                grid, catalog, pid, pal, px, py, inward_yaw, sc, role, zone_kind,
                require_paving=False, margin_obs_m=1.0, placed_props_xy=placed_props_xy,
            )
            if it is not None:
                items.append(it)
                break

    return items, has_statue


# ===========================================================================
# 5. Top-Level City Audit & Infill Entrypoints
# ===========================================================================
def audit_city_bare_voids(
    doc: dict[str, Any],
    *,
    catalog: PartCatalog | None = None,
    cell: float = 2.0,
    closing_radius_m: float = 14.0,
) -> tuple[UrbanVoidGrid2m, list[BareVoidPatch], dict[str, Any]]:
    """Audits all uncovered bare-ground patches & triangular wedges >= 36 m²."""
    cat = catalog or PartCatalog()
    grid = UrbanVoidGrid2m(doc, cat, cell=cell, closing_radius_m=closing_radius_m)
    patches, stats = grid.detect_bare_voids(min_area_m2=36.0, include_new_paving=False)
    return grid, patches, stats


def infill_city_bare_voids(
    doc: dict[str, Any],
    *,
    catalog: PartCatalog | None = None,
    cell: float = 2.0,
    closing_radius_m: float = 14.0,
    max_total_instances: int | None = None,
) -> dict[str, Any]:
    """Deterministically & idempotently transforms bare-ground wedges into pocket parks,
    civic plazas, and tight-wedge stone infills with centerpiece statues."""
    cat = catalog or PartCatalog()
    arid = is_arid_city(doc)
    city_name = str(doc.get("name") or "city")
    seed_val = int(doc.get("seed") or 2026)
    seed_hash = int(hashlib.sha256(f"void_plaza_infill:{city_name}:{seed_val}".encode("utf-8")).hexdigest()[:8], 16)
    rng = random.Random(seed_hash)

    # 1) Idempotent cleanup of any previous run
    stripped = strip_previous_plaza_infill(doc)

    # 2) Budget management under 65,000 HISM cap (Port Meridian headroom compaction if needed)
    cap = max_total_instances if max_total_instances is not None else (
        TARGET_DEFAULT_MAX_INSTANCES if arid else TARGET_MERIDIAN_MAX_INSTANCES
    )
    desired_budget = 6000 if arid else 1950
    compaction = _compact_meridian_budget_if_needed(doc, desired_budget, cap)

    before_instances = len(doc.get("instances") or [])
    available_budget = max(0, cap - before_instances)

    # 3) Before-audit on the exact 2.0 m OBB grid
    grid = UrbanVoidGrid2m(doc, cat, cell=cell, closing_radius_m=closing_radius_m)
    before_patches, before_stats = grid.detect_bare_voids(min_area_m2=36.0, include_new_paving=False)
    d_obs = grid.bfs_dist_to_obstacles(include_new_paving=False, max_steps=45)

    # Prioritize patches:
    #   - Enclosed intra-city triangular wedges & pocket parks (90..12,000 m²) in core districts FIRST,
    #   - Followed by larger seam zones & outer districts, then tight 36..90 m² triangle tips!
    def _patch_priority(p: BareVoidPatch) -> tuple[int, int, float, int]:
        dl = p.district.lower()
        core_tier = 2 if any(k in dl for k in ("d1_", "d2_", "d4_", "mos_karran")) else 1
        if 90.0 <= p.area_m2 <= 12000.0:
            shape_tier = 3 if p.is_wedge_like else 2
        elif p.area_m2 > 12000.0:
            shape_tier = 2
        else:
            shape_tier = 1
        return (shape_tier, core_tier, p.area_m2, -p.patch_id)

    ordered_patches = sorted(before_patches, key=_patch_priority, reverse=True)

    # Coupled budget: every paving slab gets at least one companion statue/prop within <= 9m!
    # Reserve ~45% for paving slabs and ~55% for centerpiece statues + companion park furniture.
    paving_budget = int(available_budget * (0.52 if arid else 0.44))
    prop_budget = available_budget - paving_budget

    all_paving: list[InfillPlanItem] = []
    all_props: list[InfillPlanItem] = []
    new_lights: list[dict[str, Any]] = []
    placed_props_xy: list[tuple[float, float, float]] = []

    zone_counts: Counter[str] = Counter()
    statue_count = 0
    parks_with_statues = 0
    parks_ge_90_dressed = 0
    dressed_patch_summaries: list[dict[str, Any]] = []

    for patch in ordered_patches:
        rem_paving_tot = paving_budget - len(all_paving)
        rem_props_tot = prop_budget - len(all_props)
        if rem_props_tot <= 0 or (rem_paving_tot <= 0 and rem_props_tot <= 1):
            break
        # Skip extreme tiny slivers that cannot safely hold anything with >= 1.0 m margin
        if patch.inscribed_r_m < 1.5:
            continue

        zone_kind = _choose_zone_kind(patch, arid, rng)
        # Never start a >= 90 m² pocket park / civic plaza without prop budget for a statue + furniture!
        if zone_kind in ("pocket_park", "civic_plaza") and rem_props_tot < 2:
            continue

        # Extract focal centers (multiple for large multi-lobe voids)
        foci = _extract_focal_centers(
            grid, patch, d_obs,
            min_spacing_m=32.0 if not arid else 22.0,
            max_foci=2 if not arid else 6,
        )

        # Lay non-clipping paving slabs inside this bare patch, coupled to available prop budget
        # so every newly paved slab can be dressed within <= 9.0 m (zero blank-surface regressions!)
        if rem_paving_tot > 0:
            if arid:
                max_tiles = min(rem_paving_tot, max(1, int(patch.area_m2 // 36.0) + 2), 44)
            else:
                max_tiles = min(
                    rem_paving_tot,
                    max(1, rem_props_tot // 2),
                    max(1, int(patch.area_m2 // 220.0) + 1),
                    6,
                )
            paving_items = _place_paving_for_patch(
                grid, patch, d_obs, arid, zone_kind, cat, rng, max_tiles,
            )
            all_paving.extend(paving_items)
        else:
            paving_items = []

        # Dress every focal center in this patch with a statue (if >= 90m²) + benches/planters/lamps
        patch_props: list[InfillPlanItem] = []
        patch_statues = 0
        for fx, fy, fir in foci:
            rem_props = prop_budget - len(all_props) - len(patch_props)
            if rem_props <= 0:
                break
            local_kind = "tight_wedge" if (zone_kind == "tight_wedge" or fir < 2.6) else zone_kind
            per_focus_cap = min(rem_props, 2 if local_kind == "tight_wedge" else (4 if not arid else 5))
            prop_items, placed_statue = _dress_focal_park_or_plaza(
                grid, cat, patch, fx, fy, fir, local_kind, arid, rng,
                placed_props_xy, per_focus_cap, new_lights,
            )
            patch_props.extend(prop_items)
            if placed_statue:
                patch_statues += 1

        # Companion prop guarantee: ensure every newly laid paving tile has a nearby prop (<= 9.5 m)
        # so zero newly paved plaza tiles create blank surface zones in void-infill audits!
        no_foliage = arid or _no_foliage_district(patch.district)
        comp_cands = (
            [
                ("mkf_civic_planter_bench_4m", 0.90, "bench"),
                ("fs_street_lantern_post", 1.0, "lamp"),
                ("mkst_low_path_bollard_cluster_4m", 0.90, "bollard"),
            ]
            if arid
            else (
                [
                    ("mkf_civic_planter_bench_4m", 0.92, "bench"),
                    ("mkst_tall_civic_streetlamp_7m", 0.92, "lamp"),
                    ("mkst_low_path_bollard_cluster_4m", 0.90, "bollard"),
                ]
                + ([] if no_foliage else [("mkhs_sculpted_olive_tree_planter_3m", 0.94, "planter")])
            )
        )
        for ti, tile in enumerate(paving_items):
            rem_props = prop_budget - len(all_props) - len(patch_props)
            if rem_props <= 0:
                break
            if any(math.hypot(tile.x - px, tile.y - py) <= 9.2 for px, py, _ in placed_props_xy):
                continue
            pid_c, sc_c, role_c = comp_cands[ti % len(comp_cands)]
            pal_c = _select_kharis_palette(patch.wealth, role_c) if arid else _select_meridian_palette(patch.district, role_c)
            for ox, oy in ((0.0, 0.0), (2.2, 0.0), (-2.2, 0.0), (0.0, 2.2), (0.0, -2.2)):
                it = _try_place_prop(
                    grid, cat, pid_c, pal_c,
                    tile.x + ox, tile.y + oy, tile.yaw_deg, sc_c, role_c, zone_kind,
                    require_paving=False, margin_obs_m=1.0, placed_props_xy=placed_props_xy,
                )
                if it is not None:
                    patch_props.append(it)
                    break

        all_props.extend(patch_props)

        if paving_items or patch_props:
            # If a >= 90m² patch was too narrow at every focus to fit a statue, classify as tight_wedge
            effective_kind = zone_kind if (zone_kind == "tight_wedge" or patch_statues > 0) else "tight_wedge"
            zone_counts[effective_kind] += 1
            statue_count += patch_statues
            if patch.area_m2 >= 90.0 and effective_kind in ("pocket_park", "civic_plaza"):
                parks_ge_90_dressed += 1
                if patch_statues > 0:
                    parks_with_statues += 1
            dressed_patch_summaries.append({
                "patch_id": patch.patch_id,
                "zone_kind": effective_kind,
                "district": patch.district,
                "area_m2": patch.area_m2,
                "center": [patch.pole_x, patch.pole_y],
                "paving_tiles": len(paving_items),
                "props": len(patch_props),
                "statues": patch_statues,
            })

    # 4) After-audit on the SAME 2.0 m grid (now including BIT_NEW_PAVING!)
    after_patches, after_stats = grid.detect_bare_voids(min_area_m2=36.0, include_new_paving=True)

    # 5) Emit all new instances & lights into `doc`
    registrar = _BlockPaletteRegistrar(doc)
    insts = doc.setdefault("instances", [])
    start_idx = len(insts)
    all_new_items = all_paving + all_props

    # Safety clamp against hard 65,000 limit
    hard_room = max(0, MAX_EXTERIOR_INSTANCES - start_idx)
    if len(all_new_items) > hard_room:
        all_new_items = all_new_items[:hard_room]

    by_part: Counter[str] = Counter()
    by_role: Counter[str] = Counter()
    for it in all_new_items:
        bi = registrar.block_idx(it.part_id)
        pi = registrar.palette_idx(
            it.palette,
            fallback_list=("mos_karran_sandstone_dust", "arden_civic_limestone"),
        )
        insts.append([bi, pi, it.x, it.y, it.z, it.yaw_deg, 0.0, 0.0, it.scale])
        by_part[it.part_id] += 1
        by_role[it.role] += 1

    doc.setdefault("lights", []).extend(new_lights)

    covered_area_m2 = round(max(0.0, before_stats["bare_total_m2"] - after_stats["bare_total_m2"]), 1)
    reduction_pct = round(100.0 * covered_area_m2 / max(1.0, before_stats["bare_total_m2"]), 2)
    patch_area_covered_m2 = round(
        max(0.0, before_stats["patches_ge_36m2_area_m2"] - after_stats["patches_ge_36m2_area_m2"]), 1
    )
    patch_area_reduction_pct = round(
        100.0 * patch_area_covered_m2 / max(1.0, before_stats["patches_ge_36m2_area_m2"]), 2
    )

    report: dict[str, Any] = {
        "engine": "city_void_plaza_infiller_v1",
        "city": city_name,
        "climate": "arid_desert" if arid else "temperate_civic",
        "cell_m": cell,
        "min_obstacle_margin_m": 1.0,
        "idempotent_stripped": stripped,
        "budget_compaction": compaction,
        "instance_start_index": start_idx,
        "instance_count": len(all_new_items),
        "before_instances": before_instances,
        "after_instances": len(insts),
        "added_paving_tiles": by_role["paving"],
        "added_statues": by_role["statue"],
        "added_props_non_paving": len(all_new_items) - by_role["paving"],
        "added_lights": len(new_lights),
        "zones_dressed_total": len(dressed_patch_summaries),
        "zones_by_kind": dict(zone_counts),
        "parks_and_plazas_ge_90m2_dressed": parks_ge_90_dressed,
        "parks_and_plazas_ge_90m2_with_statues": parks_with_statues,
        "before_bare_audit": before_stats,
        "after_bare_audit": after_stats,
        "bare_area_covered_m2": covered_area_m2,
        "bare_area_reduction_pct": reduction_pct,
        "patch_area_ge_36m2_covered_m2": patch_area_covered_m2,
        "patch_area_ge_36m2_reduction_pct": patch_area_reduction_pct,
        "by_role": dict(by_role),
        "by_part": dict(by_part.most_common()),
        "dressed_zones_sample": dressed_patch_summaries[:40],
    }
    doc["plaza_void_infill_report"] = report
    return report


def process_city_file(path: Path, *, apply: bool = False) -> dict[str, Any]:
    doc = json.loads(path.read_text(encoding="utf-8"))
    if not apply:
        _grid, _patches, stats = audit_city_bare_voids(doc)
        return {"city": doc.get("name") or path.stem, "mode": "audit_only", "before_bare_audit": stats}
    report = infill_city_bare_voids(doc)
    path.write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description="Procedural Bare-Ground Pocket-Park, Plaza & Statue Infiller")
    ap.add_argument("city_jsons", nargs="+", type=Path, help="Path(s) to Content/Places/*.json")
    ap.add_argument("--apply", action="store_true", help="Write updated city JSON in-place (default: audit only)")
    args = ap.parse_args()

    for p in args.city_jsons:
        rep = process_city_file(p, apply=args.apply)
        print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
