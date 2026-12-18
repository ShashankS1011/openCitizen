#!/usr/bin/env python3
"""Procedural Secondary Cities & Towns Generator for Arden (Track 3).

`Tools/sites/arden_secondary_cities_builder.py`

Built directly on SpaceGame's Port Meridian V11 procedural city stack:
  - `city_gen.micro_neighborhood_field` (`MicroNeighborhoodField`, `DesignerAnchor`)
  - `city_gen.interior_variant_multiplier` (`InteriorVariantPicker`, `EnterableInteriorPlacer`)
  - `city_gen.street_vibe_dresser` (`run_port_meridian_street_vibe_pass`, `_FastSpatialGuard`)
  - `jakku_village_kit` Arden frontier modules (`jv_arden_tarp_homestead_tent_8m`,
    `jv_arden_timber_lean_to_shack_6m`) + biome-neutral camp gear
  - 100% verified Tier-3 mesh IDs from `SourceAssets/generated/modular_master_registry.json`
    (ZERO Tier-1 `/Game/Blocks/`, ZERO Kharis desert meshes, ZERO banned bubble-pods/trees).

Generates 3 distinct, biome-coherent secondary Arden towns/cities plus a summary manifest:
  1. **Valehaven** (`Content/Places/arden_town_valehaven.json`)
     - Biome: `Arden_RiverMeadows` (`arden_river_valley_meadows` / `meadow`)
     - Agrarian river-valley market town (~180 x 180 m), mid-tier frontier civic core +
       terraced market square, working-class artisan workshops, enterable tavern/inn & clinic
       shells (`city_diversity_interiors_kit*`), poor waxed-olive `jv_arden_tarp_homestead_tent_8m`
       outer farmhand camp, 2 landing pads clearing `wyvern_v7`, dense warm streetlamps & market vibe.
  2. **Ironcreek** (`Content/Places/arden_town_ironcreek.json`)
     - Biome: `Arden_ConiferHighlands` (`arden_conifer_highlands` / `forest_valley`)
     - Highland timber, rail & ore town (~210 x 190 m), industrial railhead & ore-transfer gantry
       (`mine_v3` / `refinery_v3` / `cargo_hub_v1`), rugged working-class tenements & bunkhouses,
       heavy cargo dock + 3 landing pads clearing `wyvern_v7`, dense neo-industrial alley lighting,
       pipes/vents/workbenches, and `jv_arden_timber_lean_to_shack_6m` logger camp on the timberline.
  3. **Saltreach** (`Content/Places/arden_town_saltreach.json`)
     - Biome: `Arden_CoastalMarsh` (`arden_coastal_marsh` / `coast`)
     - Seedy coastal harbor & smuggler port town (~220 x 170 m), coastal wharf piers & hydrofoil
       berths (`micro_kit_vertical_and_maritime`), seedy neo-noir waterfront cantina/noodle-bar
       alleyways with contrasting warm amber & cool cyan lighting pools, customs warehouse &
       smuggling dock, 2 landing pads clearing `wyvern_v7`, and poor coastal shanty huts.
  4. **Summary Manifest** (`Content/Data/World/arden_secondary_cities_manifest.json`)

Usage:
    python3 Tools/sites/arden_secondary_cities_builder.py
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import random
import sys
from collections import Counter, deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from city_gen.interior_variant_multiplier import (  # noqa: E402
    DEFAULT_OUT as INTERIOR_VARIANTS_CATALOG_PATH,
    EnterableInteriorPlacer,
    InteriorVariantPicker,
    save_catalog as generate_and_save_variant_catalog,
)
from city_gen.micro_neighborhood_field import (  # noqa: E402
    DesignerAnchor,
    MicroNeighborhoodField,
)
from city_gen.street_vibe_dresser import (  # noqa: E402
    OVERHEAD_ONLY_PARTS,
    STREET_VIBE_PROP_PREFIXES,
    SURFACE_ONLY_SUBSTRINGS,
    WALL_MOUNTED_PARTS,
    _is_overhead_or_wall,
    _is_surface_only,
    run_port_meridian_street_vibe_pass,
)
from city_gen.tier3_variant_multiplier import (  # noqa: E402
    Tier3Registry,
    apply_tier3_variants,
    load_variant_profiles,
)

REGISTRY_PATH = PROJECT / "SourceAssets" / "generated" / "modular_master_registry.json"
PLANET_BIOMES_PATH = PROJECT / "Content" / "Data" / "Planets" / "planet_biomes.json"
ARDEN_ATLAS_PATH = PROJECT / "Content" / "Places" / "arden_atlas_50.json"
PLACES_DIR = PROJECT / "Content" / "Places"
MANIFEST_OUT = PROJECT / "Content" / "Data" / "World" / "arden_secondary_cities_manifest.json"

ARDEN_RADIUS_KM = 640.0
MIN_SEPARATION_KM = 80.0

# Canonical V7 player ship envelope (`wyvern_v7`: 25.45 x 21.96 x 6.08 m)
WYVERN_V7_ENVELOPE_M = (25.45, 21.96, 6.08)
WYVERN_V7_MIN_PAD_DIM_M = 32.0
WYVERN_V7_MIN_CLEAR_H_M = 180.0

# Strictly forbidden on Arden (desert Kharis meshes, legacy bubble pods, hardcoded trees)
ARDEN_FORBIDDEN_TOKENS: tuple[str, ...] = (
    "vaporator",
    "mudbrick",
    "kwg_",
    "kharis_",
    "fs_roof_dome",
    "fs_wall_adobe",
    "sh2_salvage_dome",
    "jv_adobe_",
    "jv_moisture_still",
    "ard_forest_conifer_hero_cluster",
    "hs3_hydro_pier_pod",
    "hs3_tidal_turbine_ring",
    "hs3_aquaculture_dock",
    "hs3_geodesic_agri_dome",
    "hs3_homestead_courtyard_pergola",
    "hs3_coastal_wavebreak_walkway",
    "hs3_coastal_lighthouse_beacon",
    "sh3_windcatcher_adobe_tower",
    "sh3_cantina_vault_shell",
    "sh3_cliff_terrace_bazaar",
    "sh3_bazaar_canopy_vault",
)

# Canonical Port Meridian V11 Arden PBR palettes (preserve_native_pbr)
ARDEN_TOWN_PALETTES: dict[str, dict[str, Any]] = {
    "arden_civic_limestone": {
        "mode": "preserve_native_pbr",
        "climate": "Temperate",
        "wealth": "Pristine",
        "material_override": "/Game/Materials/PBR/Instances/MI_CivicTitanium_Temperate_Pristine",
        "k_wall": {"base_color": [0.86, 0.82, 0.75], "metallic": 0.08, "roughness": 0.46},
        "k_trim": {"base_color": [0.25, 0.31, 0.36], "metallic": 0.76, "roughness": 0.34},
        "k_accent": {"base_color": [0.80, 0.66, 0.38], "metallic": 0.85, "roughness": 0.26},
    },
    "arden_civic_interior": {
        "mode": "preserve_native_pbr",
        "climate": "Temperate",
        "wealth": "Pristine",
        "material_override": "/Game/Materials/PBR/Instances/MI_CivicTitanium_Temperate_Pristine",
        "k_wall": {"base_color": [0.82, 0.80, 0.76], "metallic": 0.12, "roughness": 0.42},
        "k_accent": {"base_color": [0.68, 0.50, 0.26], "metallic": 0.45, "roughness": 0.35},
    },
    "arden_urban_street": {
        "mode": "preserve_native_pbr",
        "climate": "Temperate",
        "wealth": "Pristine",
        "material_override": "/Game/Materials/PBR/Instances/MI_BrutalistConcrete_Temperate_Pristine",
        "k_wall": {"base_color": [0.64, 0.63, 0.59], "metallic": 0.0, "roughness": 0.60},
        "k_trim": {"base_color": [0.20, 0.24, 0.26], "metallic": 0.10, "roughness": 0.44},
        "k_accent": {"base_color": [0.80, 0.66, 0.38], "metallic": 0.75, "roughness": 0.32},
    },
    "arden_industrial_gritty": {
        "mode": "preserve_native_pbr",
        "climate": "Temperate",
        "wealth": "Weathered",
        "material_override": "/Game/Materials/PBR/Instances/MI_IndustrialSteel_Temperate_Frontier",
        "k_wall": {"base_color": [0.24, 0.25, 0.26], "metallic": 0.62, "roughness": 0.72},
        "k_trim": {"base_color": [0.46, 0.30, 0.18], "metallic": 0.54, "roughness": 0.78},
        "k_accent": {"base_color": [0.88, 0.44, 0.10], "metallic": 0.20, "roughness": 0.55},
    },
    "arden_harbor_industrial": {
        "mode": "preserve_native_pbr",
        "climate": "Temperate",
        "wealth": "Standard",
        "material_override": "/Game/Materials/PBR/Instances/MI_IndustrialSteel_Temperate_Frontier",
        "k_wall": {"base_color": [0.40, 0.43, 0.41], "metallic": 0.42, "roughness": 0.58},
        "k_accent": {"base_color": [0.76, 0.48, 0.16], "metallic": 0.25, "roughness": 0.44},
    },
    "arden_oldtown_maritime": {
        "mode": "preserve_native_pbr",
        "climate": "Temperate",
        "wealth": "Frontier",
        "material_override": "/Game/Materials/PBR/Instances/MI_BrutalistConcrete_Temperate_Frontier",
        "k_wall": {"base_color": [0.56, 0.51, 0.44], "metallic": 0.08, "roughness": 0.74},
        "k_trim": {"base_color": [0.42, 0.32, 0.22], "metallic": 0.06, "roughness": 0.78},
        "k_accent": {"base_color": [0.22, 0.58, 0.60], "metallic": 0.32, "roughness": 0.48},
    },
    "arden_shanty_working": {
        "mode": "preserve_native_pbr",
        "climate": "Temperate",
        "wealth": "Frontier",
        "material_override": "/Game/Materials/PBR/Instances/MI_IndustrialSteel_Temperate_Frontier",
        "k_wall": {"base_color": [0.44, 0.39, 0.33], "metallic": 0.32, "roughness": 0.80},
        "k_trim": {"base_color": [0.26, 0.24, 0.22], "metallic": 0.58, "roughness": 0.74},
        "k_accent": {"base_color": [0.84, 0.48, 0.16], "metallic": 0.15, "roughness": 0.62},
    },
}

# Surface / ground paving parts exempt from solid building-prop collision checks
TOWN_SURFACE_PARTS: frozenset[str] = frozenset({
    "gw_concrete_terrace_pad_24m",
    "gw_concrete_terrace_pad_12m",
    "gw_plaza_courtyard_tile_16m",
    "gw_paved_road_straight_16m",
    "gw_paved_road_intersection_16m",
    "gw_gravel_dirt_track_16m",
    "gw_industrial_deckway_16m",
    "gw_industrial_junction_16m",
    "gw_frontier_boardwalk_12m",
    "gw_metal_walkway_deck_8m",
    "gw_concrete_grand_stairs_8m",
    "gw_access_ramp_12m",
    "gw_culvert_footbridge_12m",
    "gw_retaining_embankment_wall_16m",
    "urb_harbor_promenade_quay_48m",
    "rf3_cargo_pad_apron_36m",
    "ard_cliff_starport_apron_28m",
    "sh2_starport_pad_24m",
    "cg1_customs_inspection_arch_28m",
    "cg1_intermodal_magrail_viaduct_48m",
})

# Valid C++ NPC roles from SpaceNpcLife.cpp
VALID_NPC_ROLES: frozenset[str] = frozenset({
    "dock_master",
    "trader",
    "bartender",
    "mechanic",
    "guard",
    "traveller",
    "worker",
    "farmer",
    "leader",
})


# ===========================================================================
# 1. Planet Geodesy & Tier-3 Registry Catalog
# ===========================================================================
def latlon_to_unit_dir(lat_deg: float, lon_deg: float) -> list[float]:
    la = math.radians(lat_deg)
    lo = math.radians(lon_deg)
    return [
        round(math.cos(la) * math.cos(lo), 6),
        round(math.cos(la) * math.sin(lo), 6),
        round(math.sin(la), 6),
    ]


def great_circle_km(lat1: float, lon1: float, lat2: float, lon2: float, radius_km: float = ARDEN_RADIUS_KM) -> float:
    v1 = latlon_to_unit_dir(lat1, lon1)
    v2 = latlon_to_unit_dir(lat2, lon2)
    dot = max(-1.0, min(1.0, v1[0] * v2[0] + v1[1] * v2[1] + v1[2] * v2[2]))
    return radius_km * math.acos(dot)


def load_existing_arden_coordinates() -> list[tuple[str, float, float]]:
    coords: list[tuple[str, float, float]] = [("port_meridian_capital_ref", 0.0, 0.0)]
    if ARDEN_ATLAS_PATH.exists():
        atlas = json.loads(ARDEN_ATLAS_PATH.read_text(encoding="utf-8"))
        for loc in atlas.get("locations", []):
            coords.append((str(loc["site_id"]), float(loc["lat_deg"]), float(loc["lon_deg"])))
    return coords


class Tier3RegistryCatalog:
    """Strict Tier-3-only part catalog loaded verbatim from `modular_master_registry.json`."""

    def __init__(self, registry_path: Path = REGISTRY_PATH) -> None:
        if not registry_path.exists():
            raise FileNotFoundError(f"Missing master registry: {registry_path}")
        raw = json.loads(registry_path.read_text(encoding="utf-8"))
        self.parts: dict[str, dict[str, Any]] = {}
        for kit in raw.get("modular_kits", []):
            ue_folder = str(kit["ue_content_folder"]).rstrip("/")
            culture = str(kit["culture"])
            for p in kit.get("parts", []):
                pid = str(p["id"])
                bmin = [float(v) for v in (p.get("bounds_min") or [-2.0, -2.0, 0.0])]
                bmax = [float(v) for v in (p.get("bounds_max") or [2.0, 2.0, 4.0])]
                self.parts[pid] = {
                    "id": pid,
                    "culture": culture,
                    "ue_mesh": f"{ue_folder}/SM_{pid}.SM_{pid}",
                    "visual_glb": str(p.get("visual_glb", "")),
                    "triangles": int(p.get("triangles", 0)),
                    "bounds_min": bmin,
                    "bounds_max": bmax,
                }

    def get(self, part_id: str) -> dict[str, Any]:
        if part_id not in self.parts:
            raise KeyError(f"Tier-3 part '{part_id}' not found in modular_master_registry.json!")
        rec = self.parts[part_id]
        if rec["ue_mesh"].startswith("/Game/Blocks/"):
            raise ValueError(f"Forbidden Tier-1 block path: {rec['ue_mesh']}")
        pl = part_id.lower()
        for tok in ARDEN_FORBIDDEN_TOKENS:
            if tok in pl:
                raise ValueError(f"Forbidden desert/banned mesh '{part_id}' on Arden (matched '{tok}')")
        return rec

    def half_extents_xy(self, part_id: str, scale: float = 1.0) -> tuple[float, float]:
        rec = self.get(part_id)
        bmin, bmax = rec["bounds_min"], rec["bounds_max"]
        hx = max(0.35, 0.5 * (bmax[0] - bmin[0]) * scale)
        hy = max(0.35, 0.5 * (bmax[1] - bmin[1]) * scale)
        return hx, hy

    def local_center_xy(self, part_id: str, scale: float = 1.0) -> tuple[float, float]:
        rec = self.get(part_id)
        bmin, bmax = rec["bounds_min"], rec["bounds_max"]
        cx = 0.5 * (bmin[0] + bmax[0]) * scale
        cy = 0.5 * (bmin[1] + bmax[1]) * scale
        return cx, cy


# ===========================================================================
# 2. Exact 2D OBB Separating Axis Theorem (SAT) Spatial Guard
# ===========================================================================
@dataclass
class OBB2D:
    cx: float
    cy: float
    hx: float
    hy: float
    yaw_deg: float
    part_id: str = ""
    category: str = "building"  # "building" | "prop" | "pad"
    z: float = 0.0

    def axes_and_corners(self) -> tuple[tuple[tuple[float, float], tuple[float, float]], list[tuple[float, float]]]:
        rad = math.radians(self.yaw_deg)
        c, s = math.cos(rad), math.sin(rad)
        ux, uy = c, s
        vx, vy = -s, c
        corners = [
            (self.cx + sx * self.hx * ux + sy * self.hy * vx, self.cy + sx * self.hx * uy + sy * self.hy * vy)
            for sx in (-1.0, 1.0)
            for sy in (-1.0, 1.0)
        ]
        return ((ux, uy), (vx, vy)), corners

    def max_radius(self) -> float:
        return math.hypot(self.hx, self.hy)


def obb2d_intersects(a: OBB2D, b: OBB2D, pad: float = 0.0) -> bool:
    """Exact 2D SAT intersection test between two oriented boxes with optional clearance pad."""
    dx = a.cx - b.cx
    dy = a.cy - b.cy
    rmax = a.max_radius() + b.max_radius() + pad
    if dx * dx + dy * dy >= rmax * rmax:
        return False

    (au, av), ac = a.axes_and_corners()
    (bu, bv), bc = b.axes_and_corners()
    for ax, ay in (au, av, bu, bv):
        a_proj = [px * ax + py * ay for px, py in ac]
        b_proj = [px * ax + py * ay for px, py in bc]
        if max(a_proj) + pad <= min(b_proj) or max(b_proj) + pad <= min(a_proj):
            return False
    return True


def point_to_segment_dist(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    vx, vy = bx - ax, by - ay
    l2 = vx * vx + vy * vy
    if l2 <= 1e-8:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / l2))
    return math.hypot(px - (ax + t * vx), py - (ay + t * vy))


def make_world_obb(
    cat: Tier3RegistryCatalog,
    part_id: str,
    x: float,
    y: float,
    z: float,
    yaw_deg: float,
    scale: float,
    *,
    category: str = "building",
    shrink: float = 1.0,
) -> OBB2D:
    hx, hy = cat.half_extents_xy(part_id, scale)
    lcx, lcy = cat.local_center_xy(part_id, scale)
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    wcx = x + lcx * c - lcy * s
    wcy = y + lcx * s + lcy * c
    return OBB2D(
        cx=wcx,
        cy=wcy,
        hx=max(0.25, hx * shrink),
        hy=max(0.25, hy * shrink),
        yaw_deg=yaw_deg,
        part_id=part_id,
        category=category,
        z=z,
    )


class TownSpatialGuard:
    """Strict 2D OBB + pad blast + doorway apron + walk-lane clearance guard."""

    def __init__(self, cat: Tier3RegistryCatalog) -> None:
        self.cat = cat
        self.buildings: list[OBB2D] = []
        self.props: list[OBB2D] = []
        self.overhead: list[tuple[float, float, float, float]] = []
        self.pads: list[tuple[float, float, float, float]] = []  # (cx, cy, half_size, blast_r)
        self.doorways: list[tuple[float, float, float]] = []  # (px, py, clear_r)
        self.walk_segments: list[tuple[float, float, float, float, float]] = []  # (ax, ay, bx, by, min_half_lane_m)

    def register_pad(self, cx: float, cy: float, size_m: float, blast_margin_m: float = 5.0) -> None:
        half = 0.5 * size_m
        self.pads.append((cx, cy, half, half + blast_margin_m))

    def register_doorway(self, px: float, py: float, clear_r: float = 3.6) -> None:
        self.doorways.append((px, py, clear_r))

    def register_walk_segment(self, ax: float, ay: float, bx: float, by: float, min_half_lane_m: float = 1.45) -> None:
        self.walk_segments.append((ax, ay, bx, by, min_half_lane_m))

    def in_pad_blast(self, obb: OBB2D, extra_m: float = 0.0) -> bool:
        _, corners = obb.axes_and_corners()
        pts = [(obb.cx, obb.cy), *corners]
        for px, py, _half, blast_r in self.pads:
            r2 = (blast_r + extra_m) ** 2
            for cx, cy in pts:
                if (cx - px) ** 2 + (cy - py) ** 2 < r2:
                    return True
        return False

    def blocks_any_doorway(self, obb: OBB2D) -> bool:
        _, corners = obb.axes_and_corners()
        pts = [(obb.cx, obb.cy), *corners]
        rad_obb = obb.max_radius()
        for dx, dy, dr in self.doorways:
            if (obb.cx - dx) ** 2 + (obb.cy - dy) ** 2 < (dr + min(obb.hx, obb.hy)) ** 2:
                return True
            for cx, cy in pts:
                if (cx - dx) ** 2 + (cy - dy) ** 2 < dr * dr:
                    return True
            if (obb.cx - dx) ** 2 + (obb.cy - dy) ** 2 < (dr + rad_obb * 0.4) ** 2:
                # Project doorway into OBB local frame for exact point-to-OBB distance
                rad = math.radians(-obb.yaw_deg)
                c, s = math.cos(rad), math.sin(rad)
                lx = (dx - obb.cx) * c - (dy - obb.cy) * s
                ly = (dx - obb.cx) * s + (dy - obb.cy) * c
                clx = max(-obb.hx, min(obb.hx, lx))
                cly = max(-obb.hy, min(obb.hy, ly))
                if math.hypot(lx - clx, ly - cly) < dr:
                    return True
        return False

    def obstructs_walk_lane(self, obb: OBB2D) -> bool:
        rad_eff = max(obb.hx, obb.hy)
        for ax, ay, bx, by, min_half_lane in self.walk_segments:
            if point_to_segment_dist(obb.cx, obb.cy, ax, ay, bx, by) < min_half_lane + min(obb.hx, obb.hy) * 0.85:
                return True
            if point_to_segment_dist(obb.cx, obb.cy, ax, ay, bx, by) < min_half_lane + rad_eff:
                _, corners = obb.axes_and_corners()
                for cx, cy in corners:
                    if point_to_segment_dist(cx, cy, ax, ay, bx, by) < min_half_lane:
                        return True
        return False

    def can_place_building(self, obb: OBB2D, margin_m: float = 0.6) -> bool:
        if self.in_pad_blast(obb, extra_m=0.5):
            return False
        for b in self.buildings:
            if obb2d_intersects(obb, b, pad=margin_m):
                return False
        for p in self.props:
            if obb2d_intersects(obb, p, pad=0.25):
                return False
        return True

    def register_building(self, obb: OBB2D) -> None:
        self.buildings.append(obb)

    def can_place_ground_prop(self, obb: OBB2D, building_margin_m: float = 0.25, prop_margin_m: float = 0.20) -> bool:
        if self.in_pad_blast(obb, extra_m=0.5):
            return False
        if self.blocks_any_doorway(obb):
            return False
        if self.obstructs_walk_lane(obb):
            return False
        for b in self.buildings:
            if obb2d_intersects(obb, b, pad=building_margin_m):
                return False
        for p in self.props:
            if obb2d_intersects(obb, p, pad=prop_margin_m):
                return False
        return True

    def register_ground_prop(self, obb: OBB2D) -> None:
        self.props.append(obb)

    def can_place_overhead(self, x: float, y: float, z: float, r: float) -> bool:
        for px, py, _half, blast_r in self.pads:
            if (x - px) ** 2 + (y - py) ** 2 < (blast_r + r) ** 2:
                return False
        for ox, oy, oz, orad in self.overhead:
            if abs(z - oz) <= 2.2 and (x - ox) ** 2 + (y - oy) ** 2 < (r + orad) ** 2:
                return False
        return True

    def register_overhead(self, x: float, y: float, z: float, r: float) -> None:
        self.overhead.append((x, y, z, r))


# ===========================================================================
# 3. Reusable SecondaryTownArchitect (100% Compatible with Port Meridian V11 Engines!)
# ===========================================================================
@dataclass
class TownSpec:
    site_id: str
    title: str
    subtitle: str
    biome_id: str
    biome_folder: str
    biome_target: str
    planet_biomes: list[str]
    visual_theme: str
    archetype: str
    town_kind: str
    faction: str
    wealth: float
    population_k: float
    lat_deg: float
    lon_deg: float
    half_x: float
    half_y: float
    flat_radius_m: float
    blend_radius_m: float
    seed: int
    map_color: list[float]
    default_palette: str
    districts: list[dict[str, Any]] = field(default_factory=list)


class SecondaryTownArchitect:
    """Port-Meridian-V11-compatible architect for secondary Arden towns.

    Exposes the exact interface consumed by:
      - `EnterableInteriorPlacer.place_variant(...)`
      - `run_port_meridian_street_vibe_pass(...)`
    while enforcing exact 2D OBB non-overlap, pad blast clearance, doorway aprons,
    and >= 2.5 m pedestrian walk lanes!
    """

    def __init__(
        self,
        spec: TownSpec,
        cat: Tier3RegistryCatalog,
        variant_catalog: dict[str, Any],
        micro_field: MicroNeighborhoodField,
    ) -> None:
        self.spec = spec
        self.cat = cat
        self.rng = random.Random(spec.seed)
        self.micro_field = micro_field
        self.guard = TownSpatialGuard(cat)

        self._blocks: list[str] = []
        self._block_part_ids: list[str] = []
        self._block_idx: dict[str, int] = {}
        self._palettes: list[str] = []
        self._pal_idx: dict[str, int] = {}

        self.instances: list[list[Any]] = []
        self.instance_roles: list[str] = []  # "surface" | "building" | "interior_overlay" | "prop" | "overhead"
        self.pads: list[dict[str, Any]] = []
        self.lights: list[dict[str, Any]] = []
        self.npc_spots: list[dict[str, Any]] = []
        self.walk_paths: list[dict[str, Any]] = []
        self.enterable: dict[str, dict[str, Any]] = {}
        self.clear_boxes: list[dict[str, Any]] = []
        self.player_spots: dict[str, dict[str, Any]] = {}
        self.showcase_anchors: dict[str, dict[str, Any]] = {}
        self.street_vibe_report: dict[str, Any] = {}

        # Internal mode flag so `street_vibe_dresser` calls automatically run through strict OBB guard!
        self._street_vibe_strict_mode: bool = False
        self._placing_interior_overlays: bool = False
        self.vibe_part_remap: dict[str, str] = {}
        self.skipped_unsafe_vibe_props: int = 0

        self.variant_picker = InteriorVariantPicker(variant_catalog, seed=spec.seed + 77)
        self.enterable_placer = EnterableInteriorPlacer(self.variant_picker)

    def _ensure_block(self, part_id: str) -> int:
        if part_id in self._block_idx:
            return self._block_idx[part_id]
        rec = self.cat.get(part_id)
        idx = len(self._blocks)
        self._blocks.append(rec["ue_mesh"])
        self._block_part_ids.append(part_id)
        self._block_idx[part_id] = idx
        return idx

    def _ensure_palette(self, pal_name: str) -> int:
        if pal_name in self._pal_idx:
            return self._pal_idx[pal_name]
        if pal_name not in ARDEN_TOWN_PALETTES:
            pal_name = self.spec.default_palette
            if pal_name in self._pal_idx:
                return self._pal_idx[pal_name]
        idx = len(self._palettes)
        self._palettes.append(pal_name)
        self._pal_idx[pal_name] = idx
        return idx

    def _ring_of(self, x: float, y: float) -> int:
        r = math.hypot(x, y)
        if r <= 42.0:
            return 1
        if r <= 82.0:
            return 2
        return 3

    def _append_instance(
        self,
        part_id: str,
        x: float,
        y: float,
        z: float,
        yaw: float,
        pitch: float,
        roll: float,
        scale: float,
        palette: str,
        role: str,
    ) -> None:
        # Strict 100% scale == 1.00 policy across all architectural shells, props & variants
        unit_scale = 1.0
        bi = self._ensure_block(part_id)
        pi = self._ensure_palette(palette)
        row: list[Any] = [bi, pi, round(float(x), 2), round(float(y), 2), round(float(z), 2), round(float(yaw), 2)]
        if abs(pitch) > 1e-3 or abs(roll) > 1e-3:
            row.extend([round(float(pitch), 2), round(float(roll), 2), unit_scale])
        self.instances.append(row)
        self.instance_roles.append(role)

    def _emit_clear_box(self, x: float, y: float, z: float, hx: float, hy: float, hz: float = 12.0, pad: float = 1.6) -> None:
        self.clear_boxes.append({
            "min": [round(x - hx - pad, 2), round(y - hy - pad, 2), round(z - 2.0, 2)],
            "max": [round(x + hx + pad, 2), round(y + hy + pad, 2), round(z + hz, 2)],
        })

    def place_surface(
        self,
        part_id: str,
        x: float,
        y: float,
        z: float = 0.0,
        *,
        yaw: float = 0.0,
        scale: float = 1.0,
        palette: str | None = None,
        emit_clear_box: bool = True,
    ) -> None:
        pal = palette or self.spec.default_palette
        self._append_instance(part_id, x, y, z, yaw, 0.0, 0.0, 1.0, pal, role="surface")
        if emit_clear_box:
            hx, hy = self.cat.half_extents_xy(part_id, 1.0)
            self._emit_clear_box(x, y, z, hx, hy, hz=6.0, pad=1.0)

    def place_building(
        self,
        part_id: str,
        x: float,
        y: float,
        z: float = 0.0,
        *,
        yaw: float = 0.0,
        scale: float = 1.0,
        palette: str | None = None,
        margin_m: float = 0.6,
        force: bool = False,
    ) -> bool:
        pal = palette or self.spec.default_palette
        obb = make_world_obb(self.cat, part_id, x, y, z, yaw, 1.0, category="building", shrink=0.96)
        if not force and not self.guard.can_place_building(obb, margin_m=margin_m):
            return False
        self._append_instance(part_id, x, y, z, yaw, 0.0, 0.0, 1.0, pal, role="building")
        self.guard.register_building(obb)
        rec = self.cat.get(part_id)
        hz = max(8.0, float(rec["bounds_max"][2]))
        self._emit_clear_box(obb.cx, obb.cy, z, obb.hx, obb.hy, hz=hz, pad=1.8)
        return True

    def place_enterable(
        self,
        *,
        archetype_id: str,
        x: float,
        y: float,
        z: float = 0.0,
        yaw_deg: float = 0.0,
        district: str,
        theme: str,
        scale: float = 1.0,
        palette_override: str | None = None,
        note_override: str | None = None,
        add_portal_npc: bool = True,
    ) -> dict[str, Any]:
        obb = make_world_obb(self.cat, archetype_id, x, y, z, yaw_deg, 1.0, category="building", shrink=0.96)
        if not self.guard.can_place_building(obb, margin_m=0.5):
            raise RuntimeError(
                f"[{self.spec.site_id}] Enterable {archetype_id} at ({x}, {y}) overlaps existing structure or pad!"
            )
        self._placing_interior_overlays = True
        try:
            rec = self.enterable_placer.place_variant(
                self,
                x,
                y,
                z,
                yaw_deg,
                district=district,
                theme=theme,
                archetype_ids=[archetype_id],
                scale=1.0,
                ring=self._ring_of(x, y),
                stamp_overlays=True,
                add_portal_npc=add_portal_npc,
                add_interior_light=True,
                palette_override=palette_override,
                note_override=note_override,
            )
        finally:
            self._placing_interior_overlays = False

        self.guard.register_building(obb)
        self._emit_clear_box(obb.cx, obb.cy, z, obb.hx, obb.hy, hz=16.0, pad=2.0)

        # Register front & optional rear doorway aprons (`>= 3.6 m` strictly unobstructed!)
        p0 = rec.get("portal")
        if p0 and len(p0) >= 2:
            self.guard.register_doorway(float(p0[0]), float(p0[1]), clear_r=3.6)
        rp = rec.get("rear_portal")
        if rp and len(rp) >= 2:
            self.guard.register_doorway(float(rp[0]), float(rp[1]), clear_r=3.6)
        return rec

    def place_prop(
        self,
        part_id: str,
        x: float,
        y: float,
        z: float = 0.0,
        *,
        yaw: float = 0.0,
        scale: float = 1.0,
        palette: str | None = None,
        overhead: bool = False,
        allow_near_walk: bool = False,
    ) -> bool:
        pal = palette or self.spec.default_palette
        # `mku_overhead_cable_festoon_6m` has ground-anchored 4.1m poles built into local Z=[0, 4.11]
        if part_id == "mku_overhead_cable_festoon_6m":
            z = 0.0
        if overhead or _is_overhead_or_wall(part_id):
            hx, hy = self.cat.half_extents_xy(part_id, 1.0)
            r = max(0.8, min(3.2, 0.55 * math.hypot(hx, hy)))
            if not self.guard.can_place_overhead(x, y, z, r):
                return False
            self._append_instance(part_id, x, y, z, yaw, 0.0, 0.0, 1.0, pal, role="overhead")
            self.guard.register_overhead(x, y, z, r)
            return True

        obb = make_world_obb(self.cat, part_id, x, y, z, yaw, 1.0, category="prop", shrink=0.92)
        if self.guard.in_pad_blast(obb, extra_m=0.5):
            return False
        if self.guard.blocks_any_doorway(obb):
            return False
        if not allow_near_walk and self.guard.obstructs_walk_lane(obb):
            return False
        for b in self.guard.buildings:
            if obb2d_intersects(obb, b, pad=0.25):
                return False
        for p in self.guard.props:
            if obb2d_intersects(obb, p, pad=0.22):
                return False
        self._append_instance(part_id, x, y, z, yaw, 0.0, 0.0, 1.0, pal, role="prop")
        self.guard.register_ground_prop(obb)
        return True

    def place(
        self,
        part_id: str,
        x: float,
        y: float,
        z: float,
        *,
        yaw: float = 0.0,
        pitch: float = 0.0,
        roll: float = 0.0,
        scale: float = 1.0,
        palette: str = "arden_civic_limestone",
        ring: int = 1,
        district: str = "",
        is_building: bool = False,
        building_weight: int = 1,
        band: str | None = None,
    ) -> None:
        """Port-Meridian-compatible `.place(...)` hook called by `EnterableInteriorPlacer` & `street_vibe_dresser`."""
        # Reject forbidden desert tokens defensively
        pl = part_id.lower()
        if any(tok in pl for tok in ARDEN_FORBIDDEN_TOKENS):
            return

        if self._placing_interior_overlays:
            role = "building" if is_building else "interior_overlay"
            self._append_instance(part_id, x, y, z, yaw, pitch, roll, scale, palette, role=role)
            return

        if self._street_vibe_strict_mode:
            part_id = self.vibe_part_remap.get(part_id, part_id)
            if _is_overhead_or_wall(part_id):
                if not self.place_prop(part_id, x, y, z, yaw=yaw, scale=scale, palette=palette, overhead=True):
                    self.skipped_unsafe_vibe_props += 1
            else:
                if not self.place_prop(part_id, x, y, z, yaw=yaw, scale=scale, palette=palette, overhead=False):
                    self.skipped_unsafe_vibe_props += 1
            return

        role = "surface" if (part_id in TOWN_SURFACE_PARTS or _is_surface_only(part_id)) else ("building" if is_building else "prop")
        self._append_instance(part_id, x, y, z, yaw, pitch, roll, scale, palette, role=role)

    def add_pad(
        self,
        name: str,
        cx: float,
        cy: float,
        cz: float = 0.0,
        *,
        size_m: float = 34.0,
        nose_yaw_deg: float = 0.0,
        pad_part_id: str = "rf3_cargo_pad_apron_36m",
        pad_scale: float = 1.0,
        palette: str | None = None,
        note: str = "",
    ) -> dict[str, Any]:
        assert size_m >= WYVERN_V7_MIN_PAD_DIM_M, f"Pad {name} ({size_m} m) too small for wyvern_v7!"
        rad = math.radians(nose_yaw_deg)
        nx, ny = math.cos(rad), math.sin(rad)
        self.place_surface(pad_part_id, cx, cy, cz, yaw=nose_yaw_deg, scale=1.0, palette=palette, emit_clear_box=False)
        self.guard.register_pad(cx, cy, size_m=size_m, blast_margin_m=5.0)
        half = 0.5 * size_m
        self._emit_clear_box(cx, cy, cz, half + 4.0, half + 4.0, hz=30.0, pad=1.0)
        pad_rec = {
            "name": name,
            "centre": [round(cx, 2), round(cy, 2), round(cz, 2)],
            "nose": [round(nx, 4), round(ny, 4), 0.0],
            "size_m": [round(size_m, 1), round(size_m, 1)],
            "radius_m": round(half, 2),
            "clear_height_m": 220.0,
            "ramp_foot": [round(cx + nx * (half * 0.55), 2), round(cy + ny * (half * 0.55), 2), round(cz, 2)],
            "terrace_top_u": round(cz, 2),
            "clears_wyvern_v7": True,
            "checked_clear": True,
            "note": note,
        }
        self.pads.append(pad_rec)
        # Apron perimeter floodlights well outside the blast apron
        for ang in (45.0, 225.0):
            ar = math.radians(ang)
            lx = cx + math.cos(ar) * (half + 4.5)
            ly = cy + math.sin(ar) * (half + 4.5)
            self.add_light("apron_lamp", lx, ly, cz + 7.5, [1.0, 0.92, 0.78], 42000, 32.0)
        return pad_rec

    def add_walk_path(
        self,
        name: str,
        points: list[tuple[float, float, float]],
        *,
        width_m: float = 5.0,
        closed: bool = False,
        vertical_kind: str = "ground_street",
        register_lane_guard: bool = True,
    ) -> None:
        if len(points) < 2:
            return
        self.walk_paths.append({
            "name": name,
            "closed": closed,
            "width_m": round(width_m, 2),
            "vertical_kind": vertical_kind,
            "points": [[round(float(p[0]), 2), round(float(p[1]), 2), round(float(p[2]), 2)] for p in points],
        })
        if register_lane_guard:
            # Central unobstructed lane >= 2.5 m wide (half-lane >= 1.35 m, plus small safety buffer)
            min_half = max(1.38, min(2.2, 0.5 * width_m - 1.1))
            for a, b in zip(points, points[1:]):
                self.guard.register_walk_segment(a[0], a[1], b[0], b[1], min_half_lane_m=min_half)

    def add_light(
        self,
        kind: str,
        x: float,
        y: float,
        z: float,
        colour: list[float],
        lumens: int | float,
        radius_m: float,
    ) -> None:
        self.lights.append({
            "kind": kind,
            "point": [round(float(x), 2), round(float(y), 2), round(float(z), 2)],
            "colour": [round(float(c), 3) for c in colour[:3]],
            "lumens_suggested": int(round(lumens)),
            "radius_m": round(float(radius_m), 1),
        })

    def add_spot(
        self,
        role: str,
        x: float,
        y: float,
        z: float,
        yaw_deg: float,
        pose: str = "stand",
        note: str = "",
    ) -> None:
        safe_role = role if role in VALID_NPC_ROLES else "traveller"
        rad = math.radians(yaw_deg)
        self.npc_spots.append({
            "role": safe_role,
            "point": [round(float(x), 2), round(float(y), 2), round(float(z), 2)],
            "facing": [round(math.cos(rad), 4), round(math.sin(rad), 4), 0.0],
            "yaw": round(float(yaw_deg) % 360.0, 2),
            "pose": pose,
            "note": note,
        })

    def connect_enterable_portals_to_walk_net(self) -> int:
        """Connects every enterable doorway portal cleanly to its nearest walk-net node."""
        nodes: list[tuple[float, float, float]] = []
        for wp in self.walk_paths:
            for pt in wp["points"]:
                nodes.append((float(pt[0]), float(pt[1]), float(pt[2])))
        if not nodes:
            return 0
        connected = 0
        for ekey, erec in self.enterable.items():
            for pfield in ("portal", "rear_portal"):
                pt = erec.get(pfield)
                if not pt or len(pt) < 3:
                    continue
                px, py, pz = float(pt[0]), float(pt[1]), float(pt[2])
                nearest = min(nodes, key=lambda n: math.hypot(n[0] - px, n[1] - py))
                if math.hypot(nearest[0] - px, nearest[1] - py) > 0.5:
                    self.add_walk_path(
                        f"portal_link_{ekey}_{pfield}",
                        [(px, py, pz), nearest],
                        width_m=3.2,
                        closed=False,
                        vertical_kind="doorway_approach",
                        register_lane_guard=False,
                    )
                connected += 1
        return connected

    def run_audit(self) -> dict[str, Any]:
        """Runs strict geometric, walk-net BFS, pad clearance, doorway, and prop-density QA."""
        # 1. Building-building OBB overlap check
        bldg_overlaps = 0
        for i in range(len(self.guard.buildings)):
            for j in range(i + 1, len(self.guard.buildings)):
                if obb2d_intersects(self.guard.buildings[i], self.guard.buildings[j], pad=0.0):
                    bldg_overlaps += 1

        # 2. Ground prop vs building and prop vs prop OBB overlap check
        prop_bldg_overlaps = 0
        prop_prop_overlaps = 0
        for p in self.guard.props:
            for b in self.guard.buildings:
                if obb2d_intersects(p, b, pad=0.0):
                    prop_bldg_overlaps += 1
                    break
        for i in range(len(self.guard.props)):
            for j in range(i + 1, len(self.guard.props)):
                if obb2d_intersects(self.guard.props[i], self.guard.props[j], pad=0.0):
                    prop_prop_overlaps += 1

        # 3. Pad blast intrusions
        pad_intrusions = 0
        for obb in (*self.guard.buildings, *self.guard.props):
            if self.guard.in_pad_blast(obb, extra_m=0.0):
                pad_intrusions += 1

        # 4. Doorway blockages (`< 3.4 m` clear apron around every enterable portal)
        blocked_doors = 0
        for dx, dy, _dr in self.guard.doorways:
            for p in self.guard.props:
                rad = math.radians(-p.yaw_deg)
                c, s = math.cos(rad), math.sin(rad)
                lx = (dx - p.cx) * c - (dy - p.cy) * s
                ly = (dx - p.cx) * s + (dy - p.cy) * c
                clx = max(-p.hx, min(p.hx, lx))
                cly = max(-p.hy, min(p.hy, ly))
                if math.hypot(lx - clx, ly - cly) < 3.4:
                    blocked_doors += 1
                    break

        # 5. Connected walk-net BFS (nodes within 4.0 m snapped as connected intersections!)
        pts_list: list[tuple[float, float, float]] = []
        edges: list[tuple[int, int]] = []
        street_len_m = 0.0
        min_street_width_m = 99.0
        for wp in self.walk_paths:
            w = float(wp.get("width_m", 4.0))
            min_street_width_m = min(min_street_width_m, w)
            wpts = wp["points"]
            idxs: list[int] = []
            for p in wpts:
                px, py, pz = float(p[0]), float(p[1]), float(p[2])
                found = -1
                for ni, (nx, ny, nz) in enumerate(pts_list):
                    if math.hypot(nx - px, ny - py) <= 2.5 and abs(nz - pz) <= 1.8:
                        found = ni
                        break
                if found < 0:
                    found = len(pts_list)
                    pts_list.append((px, py, pz))
                idxs.append(found)
            for a, b in zip(idxs, idxs[1:]):
                if a != b:
                    edges.append((a, b))
                    if wp.get("vertical_kind") != "doorway_approach":
                        street_len_m += math.hypot(
                            pts_list[b][0] - pts_list[a][0],
                            pts_list[b][1] - pts_list[a][1],
                        )
        # Also stitch T-junctions where a vertex lies on another segment within 2.8 m
        for wi, wp in enumerate(self.walk_paths):
            wpts = wp["points"]
            for p0, p1 in zip(wpts, wpts[1:]):
                ax, ay, az = float(p0[0]), float(p0[1]), float(p0[2])
                bx, by, bz = float(p1[0]), float(p1[1]), float(p1[2])
                ia = min(range(len(pts_list)), key=lambda i: math.hypot(pts_list[i][0] - ax, pts_list[i][1] - ay))
                ib = min(range(len(pts_list)), key=lambda i: math.hypot(pts_list[i][0] - bx, pts_list[i][1] - by))
                for ni, (nx, ny, nz) in enumerate(pts_list):
                    if ni in (ia, ib):
                        continue
                    if point_to_segment_dist(nx, ny, ax, ay, bx, by) <= 2.8 and abs(nz - 0.5 * (az + bz)) <= 2.0:
                        edges.append((ni, ia))
                        edges.append((ni, ib))

        adj: dict[int, set[int]] = {i: set() for i in range(len(pts_list))}
        for a, b in edges:
            adj[a].add(b)
            adj[b].add(a)
        visited: set[int] = set()
        components = 0
        largest_comp = 0
        for i in range(len(pts_list)):
            if i in visited:
                continue
            components += 1
            q = deque([i])
            visited.add(i)
            cnt = 0
            while q:
                u = q.popleft()
                cnt += 1
                for v in adj[u]:
                    if v not in visited:
                        visited.add(v)
                        q.append(v)
            largest_comp = max(largest_comp, cnt)

        # 6. Street prop density per 100 m of street network
        street_props = sum(
            1
            for row, role in zip(self.instances, self.instance_roles)
            if role in ("prop", "overhead")
            and self._block_part_ids[int(row[0])].startswith(STREET_VIBE_PROP_PREFIXES)
        )
        props_per_100m = round(street_props / max(0.1, street_len_m / 100.0), 2)

        # 7. Separation km from all existing Arden sites + Port Meridian
        existing = load_existing_arden_coordinates()
        nearest_name, nearest_km = min(
            ((en, great_circle_km(self.spec.lat_deg, self.spec.lon_deg, elat, elon)) for en, elat, elon in existing),
            key=lambda kv: kv[1],
        )

        # 8. True outer world AABB bounds & footprint span (including mesh half-extents!)
        min_x, max_x = 1e9, -1e9
        min_y, max_y = 1e9, -1e9
        min_z, max_z = 1e9, -1e9
        for row in self.instances:
            pid = self._block_part_ids[int(row[0])]
            rec = self.cat.get(pid)
            x, y, z = float(row[2]), float(row[3]), float(row[4])
            sc = float(row[8]) if len(row) >= 9 else 1.0
            hx, hy = self.cat.half_extents_xy(pid, sc)
            r_xy = max(hx, hy)
            min_x = min(min_x, x - r_xy)
            max_x = max(max_x, x + r_xy)
            min_y = min(min_y, y - r_xy)
            max_y = max(max_y, y + r_xy)
            min_z = min(min_z, z + float(rec["bounds_min"][2]) * sc)
            max_z = max(max_z, z + float(rec["bounds_max"][2]) * sc)
        if not self.instances:
            min_x = max_x = min_y = max_y = min_z = max_z = 0.0
        span_x = round(max_x - min_x, 1)
        span_y = round(max_y - min_y, 1)

        return {
            "building_overlaps": bldg_overlaps,
            "prop_building_overlaps": prop_bldg_overlaps,
            "prop_prop_overlaps": prop_prop_overlaps,
            "pad_blast_intrusions": pad_intrusions,
            "blocked_doorways": blocked_doors,
            "walk_net_nodes": len(pts_list),
            "walk_net_components": components,
            "walk_net_connected": components == 1 and len(pts_list) > 0,
            "walk_net_length_m": round(street_len_m, 1),
            "min_street_width_m": round(min_street_width_m, 2),
            "street_vibe_props": street_props,
            "street_props_per_100m": props_per_100m,
            "nearest_existing_arden_site": nearest_name,
            "nearest_existing_arden_km": round(nearest_km, 1),
            "footprint_x_m": span_x,
            "footprint_y_m": span_y,
            "skipped_unsafe_vibe_props": self.skipped_unsafe_vibe_props,
            "all_pads_clear_wyvern_v7": all(
                p["size_m"][0] >= WYVERN_V7_MIN_PAD_DIM_M
                and p["size_m"][1] >= WYVERN_V7_MIN_PAD_DIM_M
                and p["clear_height_m"] >= WYVERN_V7_MIN_CLEAR_H_M
                for p in self.pads
            ),
            "bounds": {
                "x": [round(min_x, 2), round(max_x, 2)],
                "y": [round(min_y, 2), round(max_y, 2)],
                "z": [round(min_z, 2), round(max_z, 2)],
            },
        }

    def to_json(self) -> dict[str, Any]:
        audit = self.run_audit()
        ext_lights = sum(1 for lt in self.lights if not lt.get("kind", "").startswith("interior_"))
        int_lights = len(self.lights) - ext_lights
        span_m = round(max(audit["footprint_x_m"], audit["footprint_y_m"]), 1)

        # Build UE-compatible closed/level `walks` mirror alongside `walk_paths`
        walks_mirror = [wp["points"] for wp in self.walk_paths]

        return {
            "schema": "spacegame_modular_site_v2",
            "version": "arden_secondary_town_v1",
            "site_id": self.spec.site_id,
            "name": self.spec.site_id,
            "title": self.spec.title,
            "subtitle": self.spec.subtitle,
            "planet": "Arden",
            "climate": "Temperate",
            "biome_id": self.spec.biome_id,
            "biome_folder": self.spec.biome_folder,
            "biome_target": self.spec.biome_target,
            "planet_biomes": list(self.spec.planet_biomes),
            "visual_theme": self.spec.visual_theme,
            "archetype": self.spec.archetype,
            "kind": self.spec.archetype,
            "town_kind": self.spec.town_kind,
            "size_tier": "SecondaryTown",
            "tier": "secondary_town",
            "faction": self.spec.faction,
            "wealth": self.spec.wealth,
            "population_k": self.spec.population_k,
            "lat_deg": self.spec.lat_deg,
            "lon_deg": self.spec.lon_deg,
            "unit_dir": latlon_to_unit_dir(self.spec.lat_deg, self.spec.lon_deg),
            "flat_radius_m": self.spec.flat_radius_m,
            "blend_radius_m": self.spec.blend_radius_m,
            "footprint_span_m": span_m,
            "seed": self.spec.seed,
            "in_orbit": False,
            "map_color": list(self.spec.map_color),
            "built_from": "Tools/sites/arden_secondary_cities_builder.py",
            "procedural_city_gen_engine": {
                "framework": "Port Meridian V11 city_gen + street_vibe_dresser + city_diversity_interiors_kit + jakku_village_kit",
                "tier_floor": "Tier-3 Verified Master Registry Only (ZERO /Game/Blocks/)",
            },
            "bounds": audit["bounds"],
            "clear_boxes": self.clear_boxes,
            "blocks": self._blocks,
            "block_part_ids": self._block_part_ids,
            "palette_names": self._palettes,
            "palettes": {k: ARDEN_TOWN_PALETTES[k] for k in self._palettes},
            "instances": self.instances,
            "districts": self.spec.districts,
            "micro_neighborhoods": self.micro_field.to_dict(),
            "pads": self.pads,
            "enterable": self.enterable,
            "interior_variants_summary": self.enterable_placer.summary(),
            "street_vibe_report": self.street_vibe_report,
            "walk_paths": self.walk_paths,
            "walks": walks_mirror,
            "npc_spots": self.npc_spots,
            "player_spots": self.player_spots,
            "lights": self.lights,
            "approach": {
                "from": [round(self.pads[0]["centre"][0] - 90.0, 1), round(self.pads[0]["centre"][1] - 60.0, 1), 65.0],
                "look_at": [0.0, 0.0, 8.0],
            },
            "counts": {
                "instances": len(self.instances),
                "unique_blocks": len(self._blocks),
                "buildings": len(self.guard.buildings),
                "enterable_rooms": len(self.enterable),
                "pads": len(self.pads),
                "lights": len(self.lights),
                "exterior_lights": ext_lights,
                "interior_lights": int_lights,
                "npc_spots": len(self.npc_spots),
                "walk_paths": len(self.walk_paths),
                "clear_boxes": len(self.clear_boxes),
                "street_vibe_props": audit["street_vibe_props"],
                "street_props_per_100m": audit["street_props_per_100m"],
            },
            "validation": audit,
        }


# ===========================================================================
# 4. Shared Street Paving & Biome-Specific Dressing Helpers
# ===========================================================================
def _pave_road_line(
    arch: SecondaryTownArchitect,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    *,
    part_id: str,
    step_m: float,
    z: float = 0.0,
    palette: str,
) -> None:
    dx, dy = x1 - x0, y1 - y0
    dist = math.hypot(dx, dy)
    if dist < 1.0:
        return
    yaw = math.degrees(math.atan2(dy, dx)) % 360.0
    n = max(1, int(round(dist / step_m)))
    for i in range(n):
        t = (i + 0.5) / n
        arch.place_surface(part_id, x0 + dx * t, y0 + dy * t, z, yaw=yaw, palette=palette)


def _dress_curb_line(
    arch: SecondaryTownArchitect,
    ax: float,
    ay: float,
    bx: float,
    by: float,
    *,
    z: float = 0.0,
    offset_m: float = 3.8,
    step_m: float = 8.0,
    pool: tuple[tuple[str, float], ...],
    palette: str,
    sides: tuple[float, ...] = (+1.0, -1.0),
    seed_offset: int = 0,
) -> int:
    dx, dy = bx - ax, by - ay
    seg_len = math.hypot(dx, dy)
    if seg_len < 6.0:
        return 0
    ux, uy = dx / seg_len, dy / seg_len
    nx, ny = -uy, ux
    yaw = math.degrees(math.atan2(dy, dx)) % 360.0
    placed = 0
    d = 4.0
    k = 0
    while d <= seg_len - 3.5:
        cx, cy = ax + ux * d, ay + uy * d
        for si, sgn in enumerate(sides):
            pid, sc = pool[(seed_offset + k * 3 + si) % len(pool)]
            # Try primary offset, then nudged slightly further from centerline if needed
            for extra in (0.0, 0.8, 1.6):
                px = cx + nx * sgn * (offset_m + extra)
                py = cy + ny * sgn * (offset_m + extra)
                pyaw = (yaw + (180.0 if sgn > 0 else 0.0)) % 360.0
                if arch.place_prop(pid, px, py, z, yaw=pyaw, scale=sc, palette=palette):
                    placed += 1
                    break
        d += step_m
        k += 1
    return placed


def _run_street_vibe_pass_for_town(
    arch: SecondaryTownArchitect,
    *,
    dominant_district_fn: Any,
    seed: int,
    max_new_lights: int = 36,
    is_water_fn: Any = None,
) -> dict[str, Any]:
    """Runs our canonical Port Meridian V11 `run_port_meridian_street_vibe_pass` safely on a secondary town."""
    arch._street_vibe_strict_mode = True
    try:
        report = run_port_meridian_street_vibe_pass(
            arch,
            is_water_fn=is_water_fn or (lambda _x, _y, **_kw: False),
            dominant_district_fn=dominant_district_fn,
            terrain_z_fn=lambda _x, _y: 0.0,
            max_total_instances=4800,
            max_new_lights=max_new_lights,
            seed=seed,
        )
    finally:
        arch._street_vibe_strict_mode = False
    arch.street_vibe_report = report
    return report


def _build_town_variant_profiles(base_profiles: dict[str, Any], town_key: str) -> dict[str, Any]:
    """Build a biome- and town-coherent in-memory copy of `tier3_variant_profiles.json`.

    Keeps 100% verified Tier-3 registry IDs & PBR Material Instances while ensuring:
      - Valehaven stays warm agrarian river-valley civic/market (skygardens, solar pergolas,
        balconies, civic canopies; ZERO noir neon/noodle signs or shipping-container stacks).
      - Ironcreek stays rugged highland rail/ore industrial (exhaust/davit decks, HVAC chillers,
        comms masts, wall conduits, fire escapes; ZERO luxury skygardens or waterfront noodle signs).
      - Saltreach leans fully into seedy neo-noir coastal harbor (vertical neon blade & flicker
        noodle signage, rusted fire escapes, dripping condensers, salvaged tarp/dish rigs).
    """
    prof = copy.deepcopy(base_profiles)
    tu_lock = prof["biome_locks"]["temperate_urban"]

    # Exclude sculptural, peaked, domed, and stepped roofs from vertical stacks/crowns so ZERO floating caps occur!
    excl = list(prof.get("excluded_stack_and_crown_substrings", []))
    for tok in (
        "monument",
        "granary",
        "hillside_terrace",
        "sawtooth",
        "covered_market",
        "library_pavilion",
        "silo_battery",
        "dispatch_tower",
        "guildhouse",
        "cantina_bar",
        "arcade_townhouse_narrow",
    ):
        if tok not in excl:
            excl.append(tok)
    prof["excluded_stack_and_crown_substrings"] = excl

    # Remove clunky rounded quonset hs3_homestead_interior_shell_12m from upper-story stacks on all 3 towns
    for s_key, stack_spec in prof["axis_1_height_stacks"].items():
        layers = stack_spec.get("biome_layers", {}).get("temperate_urban", [])
        for layer in layers:
            layer["candidates"] = [
                c for c in layer.get("candidates", [])
                if c["part_id"] != "hs3_homestead_interior_shell_12m"
            ]
        # Ensure 3x & 4x stacks still have flush flat-bottomed pergola/bulkhead layer-1 options for Valehaven
        if town_key == "valehaven" and s_key in ("3x_stepped_loft", "4x_stepped_crown") and layers:
            l1 = layers[0]
            if not any(c["part_id"] == "mkst_rooftop_access_bulkhead_4m" for c in l1["candidates"]):
                l1["candidates"].append({
                    "part_id": "mkst_rooftop_access_bulkhead_4m",
                    "min_roof_dx_m": 5.8,
                    "min_roof_dy_m": 5.2,
                    "allowed_tiers": ["pristine_civic", "affluent_commercial", "working_industrial", "destitute_frontier"],
                    "yaw_offset_deg": 0.0,
                })
            if len(layers) >= 2:
                layers[1]["setback_m"] = 0.2
                layers[1]["candidates"] = [
                    {
                        "part_id": "mkh_rooftop_maintenance_hatch",
                        "min_roof_dx_m": 3.0,
                        "min_roof_dy_m": 2.6,
                        "allowed_tiers": ["pristine_civic", "affluent_commercial", "working_industrial", "destitute_frontier"],
                        "yaw_offset_deg": 0.0,
                    },
                    {
                        "part_id": "mkh_rooftop_sensor_mast_8m",
                        "min_roof_dx_m": 2.4,
                        "min_roof_dy_m": 2.4,
                        "allowed_tiers": ["pristine_civic", "affluent_commercial", "working_industrial", "destitute_frontier"],
                        "yaw_offset_deg": 0.0,
                    },
                ]

    if town_key == "valehaven":
        # Deck surfaces measured on the kit GLBs. A wide townhouse reaches 15.26 m
        # at its tank but the roof under the access hatch is only 12.15 m high.
        prof["roof_support_m"] = {
            "st2_arcade_townhouse_wide_20m": 12.15,
            "cdi3_interior_corner_cafe_bakery_16m": 8.00,
            "cdi3_interior_walkin_apartment_block_18m": 9.00,
            "cdi2_interior_ship_parts_garage_20m": 8.36,
            "ard_crew_habitat_terrace_18m": 9.26,
            "hs3_homestead_interior_shell_12m": 4.70,
            "mkst_rooftop_access_bulkhead_4m": 2.73,
        }
        prof["roof_grade"] = {
            "mkst_rooftop_access_bulkhead_4m": (0.0, -.46 / 3.26),
        }
        prof["roof_terraces"] = {
            "cdi3_interior_corner_cafe_bakery_16m": "rooftop_pergola_skygarden",
            "cdi_interior_tech_market_shop_16m": "observatory_solar_pergola",
        }
        # No second storey can rest on the depot's cylindrical tanks.
        prof["excluded_stack_and_crown_substrings"].append("ard_field_supply_depot")
        tu_lock["allowed_wealth_tiers"] = [
            "pristine_civic",
            "affluent_commercial",
            "working_industrial",
            "destitute_frontier",
        ]
        # Strip shipping-container stack candidates so Valehaven keeps agrarian/civic silhouette
        for stack_spec in prof["axis_1_height_stacks"].values():
            for layer in stack_spec.get("biome_layers", {}).get("temperate_urban", []):
                layer["candidates"] = [
                    c for c in layer.get("candidates", [])
                    if c["part_id"] != "rf3_container_stack_block_16m"
                ]
        keep_crowns = {
            "rooftop_pergola_skygarden",
            "observatory_solar_pergola",
            "solar_water_tank_array",
            "parapet_beacon_trim",
        }
        prof["axis_2_rooftop_crowns"] = {
            k: v for k, v in prof["axis_2_rooftop_crowns"].items() if k in keep_crowns
        }
        keep_facades = {
            "civic_canopy_overhang",
            "balcony_planter_terrace",
            "clean_architectural_fins",
            "compact_wall_sconce_trim",
        }
        prof["axis_3_facade_attachments"] = {
            k: v for k, v in prof["axis_3_facade_attachments"].items() if k in keep_facades
        }
        # Remove cage floodlight from Valehaven's warm civic sconce pool
        if "compact_wall_sconce_trim" in prof["axis_3_facade_attachments"]:
            prof["axis_3_facade_attachments"]["compact_wall_sconce_trim"]["parts"] = [
                p for p in prof["axis_3_facade_attachments"]["compact_wall_sconce_trim"]["parts"]
                if p != "mku_hanging_cage_floodlight_2m"
            ]
        # Allow parapet_beacon_trim & solar_water_tank_array across all Valehaven tiers
        for ck in ("solar_water_tank_array", "parapet_beacon_trim"):
            if ck in prof["axis_2_rooftop_crowns"]:
                prof["axis_2_rooftop_crowns"][ck]["allowed_tiers"] = [
                    "pristine_civic",
                    "affluent_commercial",
                    "working_industrial",
                    "destitute_frontier",
                ]

    elif town_key == "ironcreek":
        tu_lock["allowed_wealth_tiers"] = [
            "affluent_commercial",
            "working_industrial",
            "destitute_frontier",
        ]
        # Keep affluent_commercial strictly industrial-friendly (bronze/charcoal & cedar/slate)
        aff_pals = prof["axis_4_wealth_wear_tiers"]["affluent_commercial"]["biome_palettes"]["temperate_urban"]
        prof["axis_4_wealth_wear_tiers"]["affluent_commercial"]["biome_palettes"]["temperate_urban"] = [
            p for p in aff_pals if p["palette_id"] != "t3_affluent_comm_warm_travertine"
        ]
        # Industrial vertical stacks (containers, access bulkheads, maintenance hatches, sensor masts)
        for stack_spec in prof["axis_1_height_stacks"].values():
            for layer in stack_spec.get("biome_layers", {}).get("temperate_urban", []):
                layer["candidates"] = [
                    c for c in layer.get("candidates", [])
                    if c["part_id"] not in (
                        "mkhs_luxury_terrace_pergola_6m",
                        "mkvm_rooftop_skygarden_pergola_6m",
                        "mkvm_exterior_glass_lift_shaft_12m",
                        "hs3_homestead_interior_shell_12m",
                    )
                ]
        keep_crowns = {
            "industrial_exhaust_davit_deck",
            "hvac_chiller_deck",
            "comms_radar_mast_cluster",
            "parapet_beacon_trim",
        }
        prof["axis_2_rooftop_crowns"] = {
            k: v for k, v in prof["axis_2_rooftop_crowns"].items() if k in keep_crowns
        }
        # Strip kinetic plaza sculpture from Ironcreek parapet trim
        if "parapet_beacon_trim" in prof["axis_2_rooftop_crowns"]:
            prof["axis_2_rooftop_crowns"]["parapet_beacon_trim"]["biome_assemblies"]["temperate_urban"] = [
                p for p in prof["axis_2_rooftop_crowns"]["parapet_beacon_trim"]["biome_assemblies"]["temperate_urban"]
                if p["part_id"] != "mkst_kinetic_plaza_wind_sculpture_5m"
            ]
        keep_facades = {
            "wall_conduits_and_cooling",
            "underworld_pipes_and_fire_escape",
            "compact_wall_sconce_trim",
        }
        prof["axis_3_facade_attachments"] = {
            k: v for k, v in prof["axis_3_facade_attachments"].items() if k in keep_facades
        }

    elif town_key == "saltreach":
        tu_lock["allowed_wealth_tiers"] = [
            "affluent_commercial",
            "working_industrial",
            "gritty_underworld",
            "destitute_frontier",
        ]
        # Coastal harbor crowns (no upscale inland olive-tree skygardens)
        keep_crowns = {
            "salvaged_tarp_dish_rig",
            "industrial_exhaust_davit_deck",
            "comms_radar_mast_cluster",
            "hvac_chiller_deck",
            "solar_water_tank_array",
        }
        prof["axis_2_rooftop_crowns"] = {
            k: v for k, v in prof["axis_2_rooftop_crowns"].items() if k in keep_crowns
        }
        # Neo-noir waterfront facades: neon blade/noodle signs, rusted fire escapes, condensers, conduits
        keep_facades = {
            "vertical_neon_holo_signage",
            "underworld_pipes_and_fire_escape",
            "wall_conduits_and_cooling",
            "compact_wall_sconce_trim",
        }
        prof["axis_3_facade_attachments"] = {
            k: v for k, v in prof["axis_3_facade_attachments"].items() if k in keep_facades
        }
        # Allow neon signage on destitute_frontier harbor shacks/blocks as well
        if "vertical_neon_holo_signage" in prof["axis_3_facade_attachments"]:
            prof["axis_3_facade_attachments"]["vertical_neon_holo_signage"]["allowed_tiers"] = [
                "affluent_commercial",
                "working_industrial",
                "gritty_underworld",
                "destitute_frontier",
            ]
        for stack_spec in prof["axis_1_height_stacks"].values():
            for layer in stack_spec.get("biome_layers", {}).get("temperate_urban", []):
                layer["candidates"] = [
                    c for c in layer.get("candidates", [])
                    if c["part_id"] not in (
                        "mkhs_luxury_terrace_pergola_6m",
                        "mkvm_rooftop_skygarden_pergola_6m",
                        "mkvm_exterior_glass_lift_shaft_12m",
                    )
                ]

    return prof


def _apply_town_tier3_variants(
    site_doc: dict[str, Any],
    *,
    town_key: str,
    cat: Tier3RegistryCatalog,
    t3_registry: Tier3Registry,
    base_profiles: dict[str, Any],
) -> dict[str, Any]:
    """Wire `apply_tier3_variants` cleanly onto a generated Arden secondary town site dict."""
    town_profiles = _build_town_variant_profiles(base_profiles, town_key)
    res = apply_tier3_variants(
        site_doc,
        registry=t3_registry,
        profiles=town_profiles,
        biome="temperate_urban",
        seed=int(site_doc.get("seed", 3000)) + 901,
        normalize_shell_scales=True,
        build_augmented_site=True,
    )
    if not res.audit["passed"]:
        raise RuntimeError(
            f"[{site_doc.get('site_id')}] Tier-3 variant multiplier audit failed: {json.dumps(res.audit)}"
        )
    assert res.augmented_site is not None
    out = res.augmented_site
    summary = res.summary_dict()
    out["version"] = "arden_secondary_town_v2_tier3_multiplied"
    out["procedural_city_gen_engine"]["tier3_variant_multiplier"] = (
        "Tools/sites/city_gen/tier3_variant_multiplier.py (4-axis: vertical stacking, rooftop crowns, "
        "facade attachments, 5-tier wealth/wear stratification @ 100% scale=1.00)"
    )
    out["tier3_variant_multiplier"] = summary

    # Recompute exact world bounds including all emitted stacks, crowns & facade attachments
    bp = out["block_part_ids"]
    min_x = min_y = min_z = 1e9
    max_x = max_y = max_z = -1e9
    for row in out["instances"]:
        pid = bp[int(row[0])]
        rec = cat.get(pid)
        x, y, z = float(row[2]), float(row[3]), float(row[4])
        sc = float(row[8]) if len(row) >= 9 else 1.0
        hx, hy = cat.half_extents_xy(pid, sc)
        r_xy = max(hx, hy)
        min_x = min(min_x, x - r_xy)
        max_x = max(max_x, x + r_xy)
        min_y = min(min_y, y - r_xy)
        max_y = max(max_y, y + r_xy)
        min_z = min(min_z, z + float(rec["bounds_min"][2]) * sc)
        max_z = max(max_z, z + float(rec["bounds_max"][2]) * sc)
    span_x = round(max_x - min_x, 1)
    span_y = round(max_y - min_y, 1)
    out["bounds"] = {
        "x": [round(min_x, 2), round(max_x, 2)],
        "y": [round(min_y, 2), round(max_y, 2)],
        "z": [round(min_z, 2), round(max_z, 2)],
    }
    out["footprint_span_m"] = round(max(span_x, span_y), 1)
    out["validation"]["footprint_x_m"] = span_x
    out["validation"]["footprint_y_m"] = span_y
    out["validation"]["bounds"] = out["bounds"]
    out["validation"]["tier3_variant_audit_passed"] = bool(res.audit["passed"])

    # Keep counts synchronized with augmented instances & blocks
    out["counts"]["instances"] = len(out["instances"])
    out["counts"]["unique_blocks"] = len(out["blocks"])
    out["counts"]["tier3_variant_instances"] = res.added_instances_count
    out["counts"]["tier3_buildings_multiplied"] = res.buildings_total
    out["counts"]["tier3_multiplication_factor"] = round(res.multiplication_factor, 3)
    return out


# ===========================================================================
# 5. TOWN 1: VALEHAVEN (`Arden_RiverMeadows` — Agrarian River-Valley Market Town, ~180x180 m)
# ===========================================================================
def build_valehaven(cat: Tier3RegistryCatalog, variant_catalog: dict[str, Any]) -> dict[str, Any]:
    spec = TownSpec(
        site_id="arden_town_valehaven",
        title="Valehaven",
        subtitle="Agrarian river-valley market town with terraced civic square, artisan workshops, enterable tavern & valley clinic, and outer waxed-olive farmhand camp",
        biome_id="arden_river_valley_meadows",
        biome_folder="Arden_RiverMeadows",
        biome_target="meadow",
        planet_biomes=["GrasslandValley", "FreshwaterShore"],
        visual_theme="frontier_timber_concrete",
        archetype="secondary_agrarian_market_town",
        town_kind="Farming",
        faction="Freeholders",
        wealth=0.58,
        population_k=1.8,
        lat_deg=16.0,
        lon_deg=24.0,
        half_x=96.0,
        half_y=96.0,
        flat_radius_m=122.0,
        blend_radius_m=68.0,
        seed=3101,
        map_color=[0.52, 0.80, 0.44],
        default_palette="arden_civic_limestone",
        districts=[
            {"id": "valehaven_civic_market", "name": "Terraced Market Square & Civic Core", "wealth": 0.84, "seediness": 0.10},
            {"id": "valehaven_artisan_row", "name": "Artisan Workshops, Hearth Tavern & Valley Flats", "wealth": 0.62, "seediness": 0.22},
            {"id": "valehaven_farmhand_camp", "name": "Outer Waxed-Olive Farmhand Camp", "wealth": 0.20, "seediness": 0.46},
            {"id": "valehaven_meadow_pads", "name": "West Meadow Landing Apron", "wealth": 0.44, "seediness": 0.30},
        ],
    )

    anchors = [
        DesignerAnchor(
            name="Terraced Market Square", x=4.0, y=42.0, radius_m=56.0,
            macro_role="civic_plaza", wealth=0.90, seediness=0.06, industrial_density=0.12,
            foot_traffic=0.90, civic_openness=0.86, architectural_age=0.26,
            macro_district="valehaven_civic_market",
        ),
        DesignerAnchor(
            name="North Civic Library Quarter", x=44.0, y=68.0, radius_m=48.0,
            macro_role="civic_plaza", wealth=0.84, seediness=0.08, industrial_density=0.14,
            foot_traffic=0.80, civic_openness=0.80, architectural_age=0.30,
            macro_district="valehaven_civic_market",
        ),
        DesignerAnchor(
            name="Artisan Row & Tavern Quarter", x=6.0, y=-26.0, radius_m=52.0,
            macro_role="market_bazaar", wealth=0.68, seediness=0.18, industrial_density=0.30,
            foot_traffic=0.78, civic_openness=0.58, architectural_age=0.44,
            macro_district="valehaven_artisan_row",
        ),
        DesignerAnchor(
            name="East Meadow Granaries", x=84.0, y=18.0, radius_m=46.0,
            macro_role="market_bazaar", wealth=0.64, seediness=0.22, industrial_density=0.36,
            foot_traffic=0.62, civic_openness=0.66, architectural_age=0.50,
            macro_district="valehaven_artisan_row",
        ),
        DesignerAnchor(
            name="Waxed-Olive Farmhand Camp", x=66.0, y=-68.0, radius_m=50.0,
            macro_role="low_rise_living", wealth=0.12, seediness=0.36, industrial_density=0.20,
            foot_traffic=0.52, civic_openness=0.64, architectural_age=0.76,
            macro_district="valehaven_farmhand_camp",
        ),
        DesignerAnchor(
            name="West Meadow Landing Apron", x=-56.0, y=-24.0, radius_m=52.0,
            macro_role="starport_apron", wealth=0.42, seediness=0.30, industrial_density=0.64,
            foot_traffic=0.64, civic_openness=0.72, architectural_age=0.48,
            macro_district="valehaven_meadow_pads",
        ),
    ]
    mf = MicroNeighborhoodField.generate(
        bounds=(-108.0, 108.0, -108.0, 108.0),
        target_count=len(anchors),
        designer_anchors=anchors,
        seed=spec.seed,
        min_spacing_m=32.0,
        planet_style="temperate_frontier_town",
    )
    arch = SecondaryTownArchitect(spec, cat, variant_catalog, mf)

    # 1. Two Landing Pads clearing `wyvern_v7` on the West Meadow Apron (100% scale = 1.00)
    arch.add_pad(
        "valehaven_pad_north", -72.0, 44.0, 0.0, size_m=34.0, nose_yaw_deg=0.0,
        pad_part_id="rf3_cargo_pad_apron_36m", pad_scale=1.0, palette="arden_urban_street",
        note="Valehaven North Produce Freighter Pad (clears wyvern_v7)",
    )
    arch.add_pad(
        "valehaven_pad_south", -72.0, -44.0, 0.0, size_m=34.0, nose_yaw_deg=0.0,
        pad_part_id="rf3_cargo_pad_apron_36m", pad_scale=1.0, palette="arden_urban_street",
        note="Valehaven South Valley Courier Pad (clears wyvern_v7)",
    )

    # 2. Connected Paved Street Network & Terraced Market Square Plaza
    _pave_road_line(arch, -68.0, 0.0, 78.0, 0.0, part_id="gw_paved_road_straight_16m", step_m=16.0, palette="arden_urban_street")
    _pave_road_line(arch, -46.0, -44.0, -46.0, 44.0, part_id="gw_paved_road_straight_16m", step_m=16.0, palette="arden_urban_street")
    _pave_road_line(arch, -8.0, -70.0, -8.0, 66.0, part_id="gw_paved_road_straight_16m", step_m=16.0, palette="arden_urban_street")
    _pave_road_line(arch, 42.0, -70.0, 42.0, 62.0, part_id="gw_paved_road_straight_16m", step_m=16.0, palette="arden_urban_street")
    _pave_road_line(arch, -46.0, 44.0, 68.0, 44.0, part_id="gw_paved_road_straight_16m", step_m=16.0, palette="arden_urban_street")
    _pave_road_line(arch, -46.0, -44.0, 68.0, -44.0, part_id="gw_paved_road_straight_16m", step_m=16.0, palette="arden_urban_street")
    _pave_road_line(arch, 42.0, -60.0, 86.0, -60.0, part_id="gw_gravel_dirt_track_16m", step_m=14.0, palette="arden_shanty_working")
    _pave_road_line(arch, 66.0, -44.0, 66.0, -84.0, part_id="gw_frontier_boardwalk_12m", step_m=11.0, palette="arden_shanty_working")

    for ix, iy in ((-46.0, 0.0), (-8.0, 0.0), (42.0, 0.0), (-8.0, 44.0), (42.0, 44.0), (-8.0, -44.0), (42.0, -44.0)):
        arch.place_surface("gw_paved_road_intersection_16m", ix, iy, 0.0, palette="arden_urban_street")

    # Terraced Civic Market Square tiles around (-16..+24, +14..+32) + grand stairs & ramp
    for px in (-16.0, 0.0, 16.0):
        for py in (14.0, 30.0):
            arch.place_surface("gw_plaza_courtyard_tile_16m", px, py, 0.0, palette="arden_civic_limestone")
    arch.place_surface("gw_concrete_grand_stairs_8m", -16.0, 10.0, 0.0, yaw=0.0, scale=1.0, palette="arden_civic_limestone")
    arch.place_surface("gw_access_ramp_12m", 4.0, 10.0, 0.0, yaw=0.0, scale=1.0, palette="arden_civic_limestone")

    # Register primary connected pedestrian walk-net (all >= 4.4 m wide!)
    arch.add_walk_path("valehaven_main_crossroad", [(-72.0, 0.0, 0.0), (-46.0, 0.0, 0.0), (-8.0, 0.0, 0.0), (42.0, 0.0, 0.0), (80.0, 0.0, 0.0)], width_m=8.0)
    arch.add_walk_path("valehaven_west_apron_road", [(-72.0, 44.0, 0.0), (-46.0, 44.0, 0.0), (-46.0, 0.0, 0.0), (-46.0, -44.0, 0.0), (-72.0, -44.0, 0.0)], width_m=7.0)
    arch.add_walk_path("valehaven_market_avenue", [(-8.0, -70.0, 0.0), (-8.0, -44.0, 0.0), (-8.0, 0.0, 0.0), (-8.0, 22.0, 0.0), (-8.0, 44.0, 0.0), (-8.0, 66.0, 0.0)], width_m=7.5)
    arch.add_walk_path("valehaven_east_meadow_lane", [(42.0, -70.0, 0.0), (42.0, -44.0, 0.0), (42.0, 0.0, 0.0), (42.0, 44.0, 0.0), (42.0, 62.0, 0.0)], width_m=6.5)
    arch.add_walk_path("valehaven_north_terrace_lane", [(-46.0, 44.0, 0.0), (-8.0, 44.0, 0.0), (42.0, 44.0, 0.0), (70.0, 44.0, 0.0)], width_m=6.5)
    arch.add_walk_path("valehaven_south_artisan_lane", [(-46.0, -44.0, 0.0), (-8.0, -44.0, 0.0), (42.0, -44.0, 0.0), (70.0, -44.0, 0.0)], width_m=6.5)
    arch.add_walk_path("valehaven_farmhand_camp_track", [(42.0, -60.0, 0.0), (66.0, -60.0, 0.0), (88.0, -60.0, 0.0)], width_m=4.6)
    arch.add_walk_path("valehaven_farmhand_camp_spur", [(66.0, -44.0, 0.0), (66.0, -60.0, 0.0), (66.0, -84.0, 0.0)], width_m=4.4)

    # 3. Enterable Interiors (100% scale = 1.00 — Tavern/Inn, Clinic, Covered Market, Bakery, Workshops, Flats!)
    arch.place_enterable(
        archetype_id="cdi2_interior_covered_market_bazaar_24m",
        x=18.0, y=22.0, z=0.0, yaw_deg=0.0,
        district="valehaven_civic_market", theme="neighborhood_cozy", scale=1.0,
        palette_override="arden_civic_limestone",
        note_override="Valehaven Covered Harvest Exchange & Market Hall",
    )
    arch.place_enterable(
        archetype_id="cdi_interior_medbay_clinic_16m",
        x=-27.0, y=64.0, z=0.0, yaw_deg=0.0,
        district="valehaven_civic_market", theme="midtown_civic", scale=1.0,
        palette_override="arden_civic_limestone",
        note_override="Valehaven Valley Medical Clinic & Apothecary",
    )
    arch.place_enterable(
        archetype_id="cdi_interior_city_cantina_bar_16m",
        x=-27.0, y=-21.0, z=0.0, yaw_deg=180.0,
        district="valehaven_artisan_row", theme="neighborhood_cozy", scale=1.0,
        palette_override="arden_oldtown_maritime",
        note_override="The Riverbend Hearth Tavern & Travellers' Inn",
    )
    arch.place_enterable(
        archetype_id="cdi3_interior_corner_cafe_bakery_16m",
        x=14.0, y=-21.0, z=0.0, yaw_deg=180.0,
        district="valehaven_artisan_row", theme="neighborhood_cozy", scale=1.0,
        palette_override="arden_civic_limestone",
        note_override="Meadowgrain Bakery & Cider House",
    )
    arch.place_enterable(
        archetype_id="cdi_interior_tech_market_shop_16m",
        x=-27.0, y=21.0, z=0.0, yaw_deg=0.0,
        district="valehaven_civic_market", theme="midtown_civic", scale=1.0,
        palette_override="arden_urban_street",
        note_override="Agritech Seed, Hydro-Pump & Tool Supply",
    )
    arch.place_enterable(
        archetype_id="cdi2_interior_ship_parts_garage_20m",
        x=-28.0, y=-66.0, z=0.0, yaw_deg=180.0,
        district="valehaven_artisan_row", theme="foundry_industrial", scale=1.0,
        palette_override="arden_industrial_gritty",
        note_override="Plough, Harvester & Skiff Artisan Workshop",
    )
    arch.place_enterable(
        archetype_id="cdi3_interior_walkin_apartment_block_18m",
        x=14.0, y=-66.0, z=0.0, yaw_deg=180.0,
        district="valehaven_artisan_row", theme="neighborhood_cozy", scale=1.0,
        palette_override="arden_civic_limestone",
        note_override="Riverview Walk-Up Terrace Flats",
    )

    # 4. Civic Hero Architecture, Market Townhouses, Workshops & Granaries (100% scale = 1.00)
    # Repeated signature shells so Tier-3 Variant Multiplier transforms them into distinct multi-story/crowned/dressed blocks!
    valehaven_buildings: list[tuple[str, float, float, float, str]] = [
        # Civic core & terraced market plaza anchors
        ("st2_civic_plaza_monument_16m", 2.0, 62.0, 0.0, "arden_civic_limestone"),
        ("cdi_civic_library_pavilion_32m", 28.0, 74.0, 0.0, "arden_civic_limestone"),
        ("cdi_sawtooth_workshop_lofts_32m", 72.0, 22.0, 270.0, "arden_urban_street"),
        # Hillside terraced townhomes framing North & South quarters
        ("cdi3_hillside_terrace_townhomes_24m", -28.0, 88.0, 0.0, "arden_civic_limestone"),
        ("cdi3_hillside_terrace_townhomes_24m", 14.0, -90.0, 180.0, "arden_oldtown_maritime"),
        # Repeated Wide Arcade Townhouses (multiplied across crowns, facades & palettes!)
        ("st2_arcade_townhouse_wide_20m", 66.0, 62.0, 0.0, "arden_civic_limestone"),
        ("st2_arcade_townhouse_wide_20m", -26.0, -88.0, 180.0, "arden_urban_street"),
        ("st2_arcade_townhouse_wide_20m", 66.0, -18.0, 180.0, "arden_oldtown_maritime"),
        # Repeated Narrow Arcade Townhouses lining avenues
        ("st2_arcade_townhouse_narrow_12m", 32.0, -21.0, 180.0, "arden_civic_limestone"),
        ("st2_arcade_townhouse_narrow_12m", 32.0, -66.0, 180.0, "arden_urban_street"),
        ("st2_arcade_townhouse_narrow_12m", 56.0, 80.0, 0.0, "arden_civic_limestone"),
        ("st2_arcade_townhouse_narrow_12m", 88.0, 62.0, 270.0, "arden_oldtown_maritime"),
        ("st2_arcade_townhouse_narrow_12m", -50.0, 74.0, 90.0, "arden_urban_street"),
        # Repeated Arden Crew Habitat Terraces & Supply Depots
        ("ard_crew_habitat_terrace_18m", -48.0, -76.0, 90.0, "arden_urban_street"),
        ("ard_crew_habitat_terrace_18m", 104.0, 44.0, 270.0, "arden_civic_limestone"),
        ("ard_field_supply_depot_16m", 92.0, -18.0, 180.0, "arden_oldtown_maritime"),
        ("ard_field_supply_depot_16m", -50.0, -16.0, 90.0, "arden_urban_street"),
        # Repeated Meadow Homestead Cottages (east & south fringes)
        ("hs3_homestead_interior_shell_12m", 88.0, -36.0, 180.0, "arden_oldtown_maritime"),
        ("hs3_homestead_interior_shell_12m", 94.0, 18.0, 270.0, "arden_civic_limestone"),
        ("hs3_homestead_interior_shell_12m", 42.0, -90.0, 180.0, "arden_shanty_working"),
        # Wind-sculpted harvest granaries along eastern meadow edge
        ("hs3_wind_sculpted_granary_10m", 96.0, -4.0, 0.0, "arden_oldtown_maritime"),
        ("hs3_wind_sculpted_granary_10m", 108.0, 22.0, 45.0, "arden_oldtown_maritime"),
        ("hs3_wind_sculpted_granary_10m", 84.0, 78.0, 20.0, "arden_oldtown_maritime"),
    ]
    for pid, bx, by, byaw, bpal in valehaven_buildings:
        assert arch.place_building(pid, bx, by, 0.0, yaw=byaw, scale=1.0, palette=bpal, margin_m=0.6), (
            f"Valehaven building {pid} failed placement at ({bx}, {by})"
        )

    # 5. Outer Poor Waxed-Olive Farmhand Camp (`jv_arden_tarp_homestead_tent_8m`!)
    farmhand_tents = [
        ("jv_arden_tarp_homestead_tent_8m", 52.0, -72.0, 15.0),
        ("jv_arden_tarp_homestead_tent_8m", 78.0, -48.0, 195.0),
        ("jv_arden_tarp_homestead_tent_8m", 80.0, -72.0, 340.0),
        ("jv_arden_tarp_homestead_tent_8m", 52.0, -50.0, 165.0),
        ("jv_low_hoop_tent_storage_6m", 92.0, -60.0, 270.0),
        ("jv_low_hoop_tent_storage_6m", 66.0, -92.0, 0.0),
    ]
    for pid, tx, ty, tyaw in farmhand_tents:
        assert arch.place_building(pid, tx, ty, 0.0, yaw=tyaw, scale=1.0, palette="arden_shanty_working", margin_m=0.6)

    # Connect all enterable portals cleanly onto walk-net BEFORE street dressing!
    arch.connect_enterable_portals_to_walk_net()

    # 6. Run Port Meridian V11 `street_vibe_dresser.py` pass + Valehaven warm market dressing!
    def _valehaven_district(x: float, y: float) -> tuple[str, float]:
        if x >= 44.0 and y <= -38.0:
            return ("valehaven_farmhand_camp", 1.0)
        if x <= -48.0:
            return ("valehaven_meadow_pads", 1.0)
        if y >= 6.0:
            return ("valehaven_civic_market", 1.0)
        return ("valehaven_artisan_row", 1.0)

    arch.showcase_anchors = {
        "market_square": {"point": [-8.0, 20.0, 0.0]},
        "tavern_corner": {"point": [-14.0, -4.0, 0.0]},
        "farmhand_camp": {"point": [66.0, -60.0, 0.0]},
    }
    # Keep Valehaven warm agrarian market (no seedy neon noodle signs or blackmarket stalls)
    arch.vibe_part_remap = {
        "mku_noodle_bar_counter_4m": "mkf_street_kiosk_counter_4m",
        "mku_blackmarket_stall_canopy_4m": "mkst_cafe_bistro_patio_set_3m",
        "mku_flicker_noodle_sign_2m": "mkst_wall_alley_sconce_pair_2m",
        "mku_vertical_neon_blade_sign_3m": "mkst_wall_alley_sconce_pair_2m",
    }
    _run_street_vibe_pass_for_town(arch, dominant_district_fn=_valehaven_district, seed=spec.seed + 11, max_new_lights=26)

    # Keep Valehaven strictly warm agrarian golden lighting (convert any cool/cyan civic accents to warm 3100K gold)
    for lt in arch.lights:
        col = lt.get("colour", [1.0, 0.88, 0.60])
        if col[2] >= 0.80 and col[0] <= 0.45:
            lt["colour"] = [1.0, 0.88, 0.62]

    # Biome-tailored Valehaven warm market & farmhand camp curb dressing (100% scale = 1.00)
    market_pool: tuple[tuple[str, float], ...] = (
        ("mkst_tall_civic_streetlamp_7m", 1.0),
        ("mkf_street_kiosk_counter_4m", 1.0),
        ("mkst_cafe_bistro_patio_set_3m", 1.0),
        ("mkf_civic_planter_bench_4m", 1.0),
        ("mkst_street_food_synth_cart_3m", 1.0),
        ("mkst_terraced_flowerbed_divider_6m", 1.0),
        ("mkst_low_path_bollard_cluster_4m", 1.0),
        ("mkst_civic_water_fountain_dispenser_2m", 1.0),
    )
    camp_pool: tuple[tuple[str, float], ...] = (
        ("jv_pole_lantern_and_pennant_6m", 1.0),
        ("jv_burlap_sack_cargo_pile_4m", 1.0),
        ("jv_water_drum_barrel_cluster_4m", 1.0),
        ("jv_salvage_sorting_bench_4m", 1.0),
        ("jv_sandbag_berm_fence_6m", 1.0),
        ("mkf_strapped_cargo_cluster", 1.0),
    )
    _dress_curb_line(arch, -42.0, 0.0, 74.0, 0.0, offset_m=4.6, step_m=9.0, pool=market_pool, palette="arden_civic_limestone", seed_offset=1)
    _dress_curb_line(arch, -8.0, -64.0, -8.0, 58.0, offset_m=4.6, step_m=9.5, pool=market_pool, palette="arden_civic_limestone", seed_offset=4)
    _dress_curb_line(arch, -42.0, 44.0, 64.0, 44.0, offset_m=4.4, step_m=10.0, pool=market_pool, palette="arden_civic_limestone", seed_offset=7)
    _dress_curb_line(arch, -42.0, -44.0, 64.0, -44.0, offset_m=4.4, step_m=10.0, pool=market_pool, palette="arden_urban_street", seed_offset=10)
    _dress_curb_line(arch, 42.0, -64.0, 42.0, 58.0, offset_m=4.2, step_m=10.0, pool=market_pool, palette="arden_urban_street", seed_offset=13)
    _dress_curb_line(arch, 46.0, -60.0, 84.0, -60.0, offset_m=3.4, step_m=8.0, pool=camp_pool, palette="arden_shanty_working", seed_offset=2)
    _dress_curb_line(arch, 66.0, -46.0, 66.0, -80.0, offset_m=3.2, step_m=8.0, pool=camp_pool, palette="arden_shanty_working", seed_offset=5)

    # Warm golden agrarian market lamps & farmhand camp lantern pools (2800K-3300K)
    warm_lamp_pts = [
        (-22.0, 2.0, "valehaven_market_lamp", [1.0, 0.86, 0.56], 42000, 22.0),
        (6.0, 2.0, "valehaven_market_lamp", [1.0, 0.88, 0.60], 46000, 24.0),
        (30.0, 2.0, "valehaven_market_lamp", [1.0, 0.85, 0.54], 40000, 22.0),
        (-8.0, 26.0, "valehaven_plaza_beacon", [1.0, 0.90, 0.66], 52000, 26.0),
        (16.0, 42.0, "valehaven_market_lamp", [1.0, 0.88, 0.60], 42000, 22.0),
        (-24.0, -42.0, "valehaven_artisan_lamp", [1.0, 0.80, 0.46], 38000, 20.0),
        (18.0, -42.0, "valehaven_artisan_lamp", [1.0, 0.82, 0.48], 38000, 20.0),
        (58.0, -58.0, "valehaven_camp_lantern", [1.0, 0.72, 0.34], 26000, 16.0),
        (76.0, -64.0, "valehaven_camp_lantern", [1.0, 0.70, 0.32], 26000, 16.0),
    ]
    for lx, ly, lkind, lcol, llum, lrad in warm_lamp_pts:
        arch.add_light(lkind, lx, ly, 4.8 if "camp" not in lkind else 3.8, lcol, llum, lrad)

    # The repair garage faces north (180 degrees in the kit). Its first
    # three industrial cage lamps hang 1.15 x 1.16 m below the rafters.
    # Use the actual fixtures, the open shutter and the robot's welding arc.
    for local_x in (-5.6, -1.2, 4.4):
        arch.add_light("interior_bay_pendant", -28.0-local_x, -62.40, 6.02,
                       [1.0, .82, .63], 51000, 9.4)
        arch.lights[-1]["source_radius_m"] = .22
    arch.add_light("interior_bay_strip", -26.8, -57.66, 4.24, [1., .92, .81], 48500, 6.25)
    arch.lights[-1]["source_radius_m"] = .46
    arch.add_light("interior_arc", -28.15, -65.22, 1.45, [.76, .90, 1.], 6100, 3.3)
    arch.lights[-1]["source_radius_m"] = .11

    # NPCs & Player Spawn
    for role, nx, ny, nyaw, note in (
        ("dock_master", -48.0, 38.0, 180.0, "Valehaven north pad dispatch"),
        ("farmer", 50.0, -58.0, 240.0, "Farmhand camp overseer"),
        ("farmer", 74.0, -62.0, 120.0, "Harvest crew hand"),
        ("trader", 2.0, 12.0, 270.0, "Terraced market stall merchant"),
        ("traveller", -12.0, 4.0, 90.0, "Valley crossroads visitor"),
        ("mechanic", 48.0, 14.0, 180.0, "Sawtooth workshop machinist"),
        ("guard", -40.0, -4.0, 0.0, "Freeholder town constable"),
    ):
        arch.add_spot(role, nx, ny, 0.0, nyaw, "stand", note)

    # Keep a clear walk along the crossroad. Two regulars meet beside
    # the western fountain, just inside the paved verge.
    seeded_staff_count = len(arch.npc_spots)
    for tag, role, x, y, angle in (
        ("fence_keeper", "farmer", -18.04, 3.48, 340.0),
        ("field_hand", "traveller", -16.33, 3.36, 204.0),
    ):
        arch.add_spot(role, x, y, 0.0, angle, "stand", "West fountain")
        arch.npc_spots[-1].update(id=tag, social=True)

    arch.player_spots = {
        "arrival_pad": {"point": [-50.0, 44.0, 0.0], "yaw": 0.0, "note": "Walk-in arrival from North Pad"},
        "market_square": {"point": [-8.0, 14.0, 0.0], "yaw": 45.0, "note": "Valehaven Terraced Market Square"},
        "farmhand_camp": {"point": [58.0, -60.0, 0.0], "yaw": 315.0, "note": "Outer Waxed-Olive Farmhand Camp"},
    }
    report = arch.to_json()
    report["seeded_staff_count"] = seeded_staff_count
    return report


# ===========================================================================
# 6. TOWN 2: IRONCREEK (`Arden_ConiferHighlands` — Highland Timber, Rail & Ore Town, ~210x190 m)
# ===========================================================================
def build_ironcreek(cat: Tier3RegistryCatalog, variant_catalog: dict[str, Any]) -> dict[str, Any]:
    spec = TownSpec(
        site_id="arden_town_ironcreek",
        title="Ironcreek",
        subtitle="Highland conifer timber, intermodal railhead & ore-transfer town with straddle gantry, working-class tenements, heavy cargo dock, 3 landing pads, and timberline logger camp",
        biome_id="arden_conifer_highlands",
        biome_folder="Arden_ConiferHighlands",
        biome_target="forest_valley",
        planet_biomes=["BorealForest", "TemperateForest"],
        visual_theme="heavy_steel_concrete",
        archetype="secondary_highland_rail_ore_town",
        town_kind="Mining",
        faction="Guild",
        wealth=0.42,
        population_k=2.4,
        lat_deg=-48.0,
        lon_deg=172.0,
        half_x=115.0,
        half_y=105.0,
        flat_radius_m=140.0,
        blend_radius_m=75.0,
        seed=3202,
        map_color=[0.84, 0.56, 0.28],
        default_palette="arden_industrial_gritty",
        districts=[
            {"id": "ironcreek_railhead_gantry", "name": "Industrial Railhead & Ore-Transfer Gantry", "wealth": 0.58, "seediness": 0.34},
            {"id": "ironcreek_tenement_core", "name": "Rugged Bunkhouses, Tenements & Shift Alleys", "wealth": 0.38, "seediness": 0.52},
            {"id": "ironcreek_heavy_cargo_dock", "name": "Heavy Ore Cargo Dock & 3 Landing Pads", "wealth": 0.48, "seediness": 0.42},
            {"id": "ironcreek_logger_camp", "name": "Timberline Logger Camp", "wealth": 0.16, "seediness": 0.56},
        ],
    )

    anchors = [
        DesignerAnchor(
            name="Guild Assay & Dispatch Ridge", x=76.0, y=38.0, radius_m=56.0,
            macro_role="market_bazaar", wealth=0.68, seediness=0.20, industrial_density=0.38,
            foot_traffic=0.60, civic_openness=0.46, architectural_age=0.44,
            macro_district="ironcreek_railhead_gantry",
        ),
        DesignerAnchor(
            name="Ore Railhead & Straddle Gantry", x=-12.0, y=58.0, radius_m=58.0,
            macro_role="industrial_cargo", wealth=0.44, seediness=0.42, industrial_density=0.92,
            foot_traffic=0.52, civic_openness=0.36, architectural_age=0.62,
            macro_district="ironcreek_railhead_gantry",
        ),
        DesignerAnchor(
            name="Shift Bunkhouses & Industrial Alleys", x=-12.0, y=-42.0, radius_m=58.0,
            macro_role="industrial_cargo", wealth=0.38, seediness=0.48, industrial_density=0.84,
            foot_traffic=0.66, civic_openness=0.32, architectural_age=0.68,
            macro_district="ironcreek_tenement_core",
        ),
        DesignerAnchor(
            name="Heavy Cargo Dock & 3 Pads", x=-82.0, y=-6.0, radius_m=60.0,
            macro_role="starport_apron", wealth=0.46, seediness=0.40, industrial_density=0.88,
            foot_traffic=0.58, civic_openness=0.58, architectural_age=0.52,
            macro_district="ironcreek_heavy_cargo_dock",
        ),
        DesignerAnchor(
            name="Timberline Logger Camp", x=88.0, y=-64.0, radius_m=54.0,
            macro_role="low_rise_living", wealth=0.10, seediness=0.36, industrial_density=0.24,
            foot_traffic=0.48, civic_openness=0.54, architectural_age=0.82,
            macro_district="ironcreek_logger_camp",
        ),
    ]
    mf = MicroNeighborhoodField.generate(
        bounds=(-125.0, 125.0, -118.0, 118.0),
        target_count=len(anchors),
        designer_anchors=anchors,
        seed=spec.seed,
        min_spacing_m=34.0,
        planet_style="temperate_industrial_town",
    )
    arch = SecondaryTownArchitect(spec, cat, variant_catalog, mf)

    # 1. Heavy Cargo Dock + 3 Landing Pads clearing `wyvern_v7` on West industrial apron (100% scale = 1.00)
    arch.add_pad(
        "ironcreek_pad_heavy_ore", -82.0, 56.0, 0.0, size_m=42.0, nose_yaw_deg=0.0,
        pad_part_id="rf3_cargo_pad_apron_36m", pad_scale=1.0, palette="arden_industrial_gritty",
        note="Ironcreek Heavy Ore Freighter Dock Pad (clears wyvern_v7 & heavy haulers)",
    )
    arch.add_pad(
        "ironcreek_pad_freight_mid", -82.0, -4.0, 0.0, size_m=36.0, nose_yaw_deg=0.0,
        pad_part_id="rf3_cargo_pad_apron_36m", pad_scale=1.0, palette="arden_industrial_gritty",
        note="Ironcreek Mid Freight & Rail Transfer Pad (clears wyvern_v7)",
    )
    arch.add_pad(
        "ironcreek_pad_timber_south", -82.0, -60.0, 0.0, size_m=36.0, nose_yaw_deg=0.0,
        pad_part_id="rf3_cargo_pad_apron_36m", pad_scale=1.0, palette="arden_industrial_gritty",
        note="Ironcreek South Timber & Crew Shuttle Pad (clears wyvern_v7)",
    )

    # 2. Industrial Deckways, Railhead Service Spine & Timberline Logger Track
    _pave_road_line(arch, -48.0, -82.0, -48.0, 62.0, part_id="gw_industrial_deckway_16m", step_m=16.0, palette="arden_industrial_gritty")
    _pave_road_line(arch, -48.0, 16.0, 92.0, 16.0, part_id="gw_industrial_deckway_16m", step_m=16.0, palette="arden_industrial_gritty")
    _pave_road_line(arch, -48.0, -34.0, 80.0, -34.0, part_id="gw_industrial_deckway_16m", step_m=16.0, palette="arden_industrial_gritty")
    _pave_road_line(arch, -48.0, -82.0, 64.0, -82.0, part_id="gw_industrial_deckway_16m", step_m=16.0, palette="arden_industrial_gritty")
    _pave_road_line(arch, -4.0, -82.0, -4.0, 44.0, part_id="gw_industrial_deckway_16m", step_m=16.0, palette="arden_industrial_gritty")
    _pave_road_line(arch, 44.0, -82.0, 44.0, 44.0, part_id="gw_industrial_deckway_16m", step_m=16.0, palette="arden_industrial_gritty")
    _pave_road_line(arch, 44.0, -58.0, 100.0, -58.0, part_id="gw_gravel_dirt_track_16m", step_m=14.0, palette="arden_shanty_working")
    _pave_road_line(arch, 80.0, -34.0, 80.0, -86.0, part_id="gw_frontier_boardwalk_12m", step_m=11.0, palette="arden_shanty_working")

    for ix, iy in ((-48.0, 16.0), (-48.0, -34.0), (-4.0, 16.0), (-4.0, -34.0), (44.0, 16.0), (44.0, -34.0), (-4.0, -82.0), (44.0, -82.0)):
        arch.place_surface("gw_industrial_junction_16m", ix, iy, 0.0, palette="arden_industrial_gritty")

    # Connected pedestrian walk-net
    arch.add_walk_path("ironcreek_dock_spine", [(-82.0, 56.0, 0.0), (-48.0, 56.0, 0.0), (-48.0, 16.0, 0.0), (-48.0, -4.0, 0.0), (-82.0, -4.0, 0.0)], width_m=7.5)
    arch.add_walk_path("ironcreek_dock_south_link", [(-48.0, -4.0, 0.0), (-48.0, -34.0, 0.0), (-48.0, -60.0, 0.0), (-82.0, -60.0, 0.0)], width_m=7.0)
    arch.add_walk_path("ironcreek_upper_haul_way", [(-48.0, 16.0, 0.0), (-4.0, 16.0, 0.0), (44.0, 16.0, 0.0), (94.0, 16.0, 0.0)], width_m=7.5)
    arch.add_walk_path("ironcreek_lower_shift_alley", [(-48.0, -34.0, 0.0), (-4.0, -34.0, 0.0), (44.0, -34.0, 0.0), (80.0, -34.0, 0.0)], width_m=5.8)
    arch.add_walk_path("ironcreek_south_bunk_lane", [(-48.0, -82.0, 0.0), (-4.0, -82.0, 0.0), (44.0, -82.0, 0.0), (80.0, -82.0, 0.0)], width_m=5.5)
    arch.add_walk_path("ironcreek_center_foundry_alley", [(-4.0, -82.0, 0.0), (-4.0, -34.0, 0.0), (-4.0, 16.0, 0.0), (-4.0, 44.0, 0.0)], width_m=5.4)
    arch.add_walk_path("ironcreek_east_ore_alley", [(44.0, -82.0, 0.0), (44.0, -34.0, 0.0), (44.0, 16.0, 0.0), (44.0, 44.0, 0.0)], width_m=5.4)
    arch.add_walk_path("ironcreek_logger_track", [(44.0, -58.0, 0.0), (80.0, -58.0, 0.0), (102.0, -58.0, 0.0)], width_m=4.6)
    arch.add_walk_path("ironcreek_logger_spur", [(80.0, -34.0, 0.0), (80.0, -58.0, 0.0), (80.0, -82.0, 0.0)], width_m=4.4)

    # 3. Industrial Railhead & Ore-Transfer Gantry (`mine_v3` + `refinery_v3` + `cargo_hub_v1`, 100% scale = 1.00)
    arch.place_surface("cg1_intermodal_magrail_viaduct_48m", -16.0, 92.0, 0.0, yaw=0.0, scale=1.0, palette="arden_industrial_gritty")
    arch.place_surface("cg1_intermodal_magrail_viaduct_48m", 32.0, 92.0, 0.0, yaw=0.0, scale=1.0, palette="arden_industrial_gritty")

    ironcreek_rail_buildings: list[tuple[str, float, float, float, str]] = [
        ("rf3_straddle_gantry_crane_42m", -16.0, 56.0, 0.0, "arden_industrial_gritty"),
        ("mn3_mineral_silo_battery_28m", 34.0, 56.0, 0.0, "arden_industrial_gritty"),
        ("cg1_cantilever_port_crane_48m", 36.0, 78.0, 90.0, "arden_industrial_gritty"),
        ("rf3_ore_hopper_silo_24m", 72.0, 56.0, 0.0, "arden_industrial_gritty"),
        ("rf3_ore_hopper_silo_24m", 84.0, 86.0, 90.0, "arden_industrial_gritty"),
        ("cg1_freight_dispatch_tower_38m", -50.0, 86.0, 0.0, "arden_industrial_gritty"),
        ("cg1_bulk_cryo_transfer_bay_28m", 112.0, 62.0, 0.0, "arden_industrial_gritty"),
        # Repeated industrial yard blocks, control overlooks & container stacks for Tier-3 Variant Multiplier!
        ("rf3_container_stack_block_16m", -28.0, 30.0, 0.0, "arden_industrial_gritty"),
        ("rf3_container_stack_block_16m", -28.0, 78.0, 0.0, "arden_industrial_gritty"),
        ("rf3_container_stack_block_16m", 98.0, 42.0, 0.0, "arden_industrial_gritty"),
        ("rf3_container_stack_block_16m", -54.0, -96.0, 0.0, "arden_shanty_working"),
        ("cg1_iso_freight_pod_cluster_16m", 20.0, 30.0, 0.0, "arden_industrial_gritty"),
        ("cg1_iso_freight_pod_cluster_16m", 64.0, 30.0, 0.0, "arden_industrial_gritty"),
        ("mn3_bore_control_overlook_20m", 92.0, 26.0, 0.0, "arden_industrial_gritty"),
        ("mn3_bore_control_overlook_20m", -50.0, 26.0, 90.0, "arden_industrial_gritty"),
        ("rf3_refinery_control_bridge_20m", -2.0, 78.0, 0.0, "arden_industrial_gritty"),
        ("rf3_refinery_control_bridge_20m", 48.0, 30.0, 90.0, "arden_industrial_gritty"),
    ]
    for pid, bx, by, byaw, bpal in ironcreek_rail_buildings:
        assert arch.place_building(pid, bx, by, 0.0, yaw=byaw, scale=1.0, palette=bpal, margin_m=0.6), (
            f"Ironcreek rail building {pid} failed placement at ({bx}, {by})"
        )

    # 4. Rugged Working-Class Tenements, Bunkhouses & Enterable Shift Halls (100% scale = 1.00)
    arch.place_enterable(
        archetype_id="cdi_interior_industrial_dive_diner_16m",
        x=-24.0, y=-9.0, z=0.0, yaw_deg=180.0,
        district="ironcreek_tenement_core", theme="foundry_industrial", scale=1.0,
        palette_override="arden_industrial_gritty",
        note_override="Ironcreek Shift Canteen & Hot-Soup Mess",
    )
    arch.place_enterable(
        archetype_id="cdi_interior_apartment_lobby_stairs_16m",
        x=20.0, y=-9.0, z=0.0, yaw_deg=180.0,
        district="ironcreek_tenement_core", theme="foundry_industrial", scale=1.0,
        palette_override="arden_shanty_working",
        note_override="Highland Ore-Crew Bunkhouse Block A",
    )
    arch.place_enterable(
        archetype_id="cdi2_interior_ship_parts_garage_20m",
        x=-24.0, y=-58.0, z=0.0, yaw_deg=180.0,
        district="ironcreek_tenement_core", theme="foundry_industrial", scale=1.0,
        palette_override="arden_industrial_gritty",
        note_override="Ore-Hauler Engine & Rail Maintenance Bay",
    )
    arch.place_enterable(
        archetype_id="cdi3_interior_walkin_apartment_block_18m",
        x=20.0, y=-58.0, z=0.0, yaw_deg=180.0,
        district="ironcreek_tenement_core", theme="underworld_grunge", scale=1.0,
        palette_override="arden_shanty_working",
        note_override="Timberline Workers Walk-Up Tenement",
    )
    arch.place_enterable(
        archetype_id="cdi_interior_medbay_clinic_16m",
        x=66.0, y=-9.0, z=0.0, yaw_deg=180.0,
        district="ironcreek_tenement_core", theme="foundry_industrial", scale=1.0,
        palette_override="arden_industrial_gritty",
        note_override="Foundry Trauma & Dust-Lung Med-Station",
    )
    arch.place_enterable(
        archetype_id="cdi2_interior_bounty_armory_guild_16m",
        x=92.0, y=-9.0, z=0.0, yaw_deg=180.0,
        district="ironcreek_railhead_gantry", theme="foundry_industrial", scale=1.0,
        palette_override="arden_industrial_gritty",
        note_override="Guild Assay Office & Railhead Warden Post",
    )
    arch.place_enterable(
        archetype_id="cdi_interior_city_cantina_bar_16m",
        x=18.0, y=-102.0, z=0.0, yaw_deg=180.0,
        district="ironcreek_tenement_core", theme="foundry_industrial", scale=1.0,
        palette_override="arden_shanty_working",
        note_override="Spruce & Slag Railworkers' Pourhouse",
    )

    # Exterior rugged tenements, foundry brewery & shift bunkhouse rows (100% scale = 1.00)
    ironcreek_tenements: list[tuple[str, float, float, float, str]] = [
        ("cdi_brutalist_concrete_tenement_32m", -24.0, -104.0, 0.0, "arden_industrial_gritty"),
        ("cdi2_modular_container_flats_32m", 52.0, -104.0, 0.0, "arden_shanty_working"),
        ("cdi2_weathered_foundry_brewery_32m", 122.0, 14.0, 270.0, "arden_industrial_gritty"),
        ("hs3_drop_hab_monolith_12m", 110.0, -28.0, 270.0, "arden_shanty_working"),
        ("hs3_drop_hab_monolith_12m", 110.0, -48.0, 270.0, "arden_shanty_working"),
        ("hs3_drop_hab_monolith_12m", 104.0, -76.0, 0.0, "arden_shanty_working"),
        ("hs3_drop_hab_monolith_12m", -56.0, -114.0, 0.0, "arden_industrial_gritty"),
    ]
    for pid, bx, by, byaw, bpal in ironcreek_tenements:
        assert arch.place_building(pid, bx, by, 0.0, yaw=byaw, scale=1.0, palette=bpal, margin_m=0.6), (
            f"Ironcreek tenement {pid} failed placement at ({bx}, {by})"
        )

    # 5. Logger Camp on the Timberline (`jv_arden_timber_lean_to_shack_6m`!)
    logger_shacks = [
        ("jv_arden_timber_lean_to_shack_6m", 60.0, -46.0, 180.0),
        ("jv_arden_timber_lean_to_shack_6m", 60.0, -70.0, 12.0),
        ("jv_arden_timber_lean_to_shack_6m", 92.0, -46.0, 195.0),
        ("jv_arden_timber_lean_to_shack_6m", 92.0, -70.0, 350.0),
        ("jv_arden_timber_lean_to_shack_6m", 80.0, -96.0, 5.0),
    ]
    for pid, lx, ly, lyaw in logger_shacks:
        assert arch.place_building(pid, lx, ly, 0.0, yaw=lyaw, scale=1.0, palette="arden_shanty_working", margin_m=0.6)

    arch.connect_enterable_portals_to_walk_net()

    # 6. Run Port Meridian V11 `street_vibe_dresser.py` + Dense Neo-Industrial Alley & Logger Dressing!
    def _ironcreek_district(x: float, y: float) -> tuple[str, float]:
        if x >= 48.0 and y <= -38.0:
            return ("ironcreek_logger_camp", 1.0)
        if x <= -52.0:
            return ("ironcreek_heavy_cargo_dock", 1.0)
        if y >= 24.0:
            return ("ironcreek_railhead_gantry", 1.0)
        return ("ironcreek_tenement_core", 1.0)

    arch.showcase_anchors = {
        "railhead_gantry": {"point": [4.0, 26.0, 0.0]},
        "shift_alley": {"point": [-4.0, -34.0, 0.0]},
        "logger_camp": {"point": [80.0, -58.0, 0.0]},
    }
    arch.vibe_part_remap = {
        "mku_noodle_bar_counter_4m": "mkf_tool_workbench_4m",
        "mku_blackmarket_stall_canopy_4m": "mkh_cryo_fuel_cart",
        "mku_flicker_noodle_sign_2m": "mku_hanging_cage_floodlight_2m",
        "mku_vertical_neon_blade_sign_3m": "mkst_wall_alley_sconce_pair_2m",
    }
    _run_street_vibe_pass_for_town(arch, dominant_district_fn=_ironcreek_district, seed=spec.seed + 22, max_new_lights=30)

    industrial_alley_pool: tuple[tuple[str, float], ...] = (
        ("mku_tangled_pipe_manifold_4m", 1.0),
        ("mku_steam_vent_grate_2m", 1.0),
        ("mkf_tool_workbench_4m", 1.0),
        ("mku_exposed_breaker_bank_2m", 1.0),
        ("mku_salvaged_generator_skid_3m", 1.0),
        ("mkh_welding_bot_arm_pedestal", 1.0),
        ("mkf_cable_reel_and_hoses", 1.0),
        ("mku_oil_drum_spill_cluster_2m", 1.0),
        ("mkh_cryo_fuel_cart", 1.0),
        ("mku_metal_milk_crate_stack_1m", 1.0),
    )
    logger_pool: tuple[tuple[str, float], ...] = (
        ("jv_salvage_sorting_bench_4m", 1.0),
        ("jv_scrap_trough_bin_4m", 1.0),
        ("jv_water_drum_barrel_cluster_4m", 1.0),
        ("jv_pole_lantern_and_pennant_6m", 1.0),
        ("mkf_tool_workbench_4m", 1.0),
        ("mkf_strapped_cargo_cluster", 1.0),
    )
    _dress_curb_line(arch, -42.0, 16.0, 88.0, 16.0, offset_m=4.4, step_m=9.0, pool=industrial_alley_pool, palette="arden_industrial_gritty", seed_offset=2)
    _dress_curb_line(arch, -42.0, -34.0, 76.0, -34.0, offset_m=3.8, step_m=8.0, pool=industrial_alley_pool, palette="arden_industrial_gritty", seed_offset=5)
    _dress_curb_line(arch, -42.0, -82.0, 60.0, -82.0, offset_m=3.8, step_m=9.0, pool=industrial_alley_pool, palette="arden_shanty_working", seed_offset=8)
    _dress_curb_line(arch, -4.0, -78.0, -4.0, 38.0, offset_m=3.8, step_m=8.5, pool=industrial_alley_pool, palette="arden_industrial_gritty", seed_offset=11)
    _dress_curb_line(arch, 44.0, -78.0, 44.0, 38.0, offset_m=3.8, step_m=8.5, pool=industrial_alley_pool, palette="arden_industrial_gritty", seed_offset=14)
    _dress_curb_line(arch, 48.0, -58.0, 96.0, -58.0, offset_m=3.4, step_m=8.0, pool=logger_pool, palette="arden_shanty_working", seed_offset=3)
    _dress_curb_line(arch, 80.0, -38.0, 80.0, -80.0, offset_m=3.2, step_m=8.0, pool=logger_pool, palette="arden_shanty_working", seed_offset=6)

    # Grounded industrial cable festoons (poles anchored at Z=0.0 -> 4.1m high!) + hanging cage floodlights underneath
    for ox, oy, oyaw in (
        (-4.0, -20.0, 0.0), (-4.0, -52.0, 0.0), (44.0, -20.0, 0.0), (44.0, -52.0, 0.0),
        (-22.0, -34.0, 90.0), (18.0, -34.0, 90.0), (18.0, 16.0, 90.0),
    ):
        arch.place_prop("mku_overhead_cable_festoon_6m", ox, oy, 0.0, yaw=oyaw, scale=1.0, palette="arden_industrial_gritty", overhead=True)
        arch.place_prop("mku_hanging_cage_floodlight_2m", ox, oy, 3.1, yaw=(oyaw + 90.0) % 360.0, scale=1.0, palette="arden_industrial_gritty", overhead=True)

    # Neo-industrial sodium-amber & halogen work floodlight pools
    ind_lights = [
        (-16.0, 32.0, "ironcreek_gantry_sodium", [1.0, 0.64, 0.24], 54000, 28.0),
        (24.0, 32.0, "ironcreek_gantry_sodium", [1.0, 0.66, 0.26], 52000, 28.0),
        (-4.0, -14.0, "ironcreek_alley_sodium", [1.0, 0.60, 0.22], 38000, 19.0),
        (-4.0, -56.0, "ironcreek_alley_halogen", [0.92, 0.95, 0.88], 36000, 19.0),
        (44.0, -14.0, "ironcreek_alley_sodium", [1.0, 0.62, 0.24], 38000, 19.0),
        (80.0, -58.0, "ironcreek_logger_lantern", [1.0, 0.68, 0.28], 28000, 17.0),
        (90.0, -48.0, "ironcreek_logger_lantern", [1.0, 0.68, 0.28], 26000, 16.0),
    ]
    for lx, ly, lkind, lcol, llum, lrad in ind_lights:
        arch.add_light(lkind, lx, ly, 5.2 if "gantry" in lkind else 4.0, lcol, llum, lrad)

    for role, nx, ny, nyaw, note in (
        ("dock_master", -52.0, 50.0, 180.0, "Heavy ore pad dispatcher"),
        ("worker", -8.0, 22.0, 90.0, "Railhead gantry rigger"),
        ("worker", 74.0, -54.0, 210.0, "Timberline logger sawyer"),
        ("worker", 86.0, -62.0, 150.0, "Timberline log-skidder hand"),
        ("mechanic", -10.0, -48.0, 270.0, "Ore-hauler engine tech"),
        ("guard", -42.0, 12.0, 0.0, "Guild railhead security"),
        ("traveller", 40.0, -30.0, 180.0, "Highland ore prospector"),
    ):
        arch.add_spot(role, nx, ny, 0.0, nyaw, "stand", note)

    arch.player_spots = {
        "arrival_pad": {"point": [-52.0, -4.0, 0.0], "yaw": 0.0, "note": "Ironcreek Heavy Cargo Dock"},
        "railhead_gantry": {"point": [-4.0, 20.0, 0.0], "yaw": 90.0, "note": "Ironcreek Railhead & Ore-Transfer Gantry"},
        "logger_camp": {"point": [72.0, -58.0, 0.0], "yaw": 0.0, "note": "Timberline Logger Camp"},
    }
    return arch.to_json()


# ===========================================================================
# 7. TOWN 3: SALTREACH (`Arden_CoastalMarsh` — Seedy Coastal Harbor & Smuggler Port, ~220x170 m)
# ===========================================================================
def build_saltreach(cat: Tier3RegistryCatalog, variant_catalog: dict[str, Any]) -> dict[str, Any]:
    spec = TownSpec(
        site_id="arden_town_saltreach",
        title="Saltreach",
        subtitle="Seedy coastal marsh harbor & smuggler port with wharf piers, hydrofoil berths, neo-noir waterfront cantina & noodle alleys in warm amber + cool cyan light, customs warehouse, 2 pads, and coastal shanties",
        biome_id="arden_coastal_marsh",
        biome_folder="Arden_CoastalMarsh",
        biome_target="coast",
        planet_biomes=["CoastalBeach", "CoastalCliff"],
        visual_theme="arden_oldtown_maritime",
        archetype="secondary_coastal_smuggler_port",
        town_kind="Haven",
        faction="Kites",
        wealth=0.34,
        population_k=2.1,
        lat_deg=-16.0,
        lon_deg=-168.0,
        half_x=118.0,
        half_y=95.0,
        flat_radius_m=136.0,
        blend_radius_m=72.0,
        seed=3303,
        map_color=[0.24, 0.68, 0.72],
        default_palette="arden_oldtown_maritime",
        districts=[
            {"id": "saltreach_wharf_piers", "name": "Coastal Wharf Piers & Hydrofoil Berths", "wealth": 0.44, "seediness": 0.48},
            {"id": "saltreach_neonoir_alleys", "name": "Seedy Waterfront Cantina & Noodle Alleys", "wealth": 0.28, "seediness": 0.84},
            {"id": "saltreach_smuggler_dock", "name": "Customs Warehouse, Smuggling Dock & 2 Pads", "wealth": 0.60, "seediness": 0.28},
            {"id": "saltreach_coastal_shanties", "name": "West Marsh Coastal Shanty Huts", "wealth": 0.14, "seediness": 0.78},
        ],
    )

    anchors = [
        DesignerAnchor(
            name="Coastal Wharf Piers & Hydrofoil Berths", x=10.0, y=-54.0, radius_m=52.0,
            macro_role="market_bazaar", wealth=0.44, seediness=0.42, industrial_density=0.62,
            foot_traffic=0.78, civic_openness=0.48, architectural_age=0.64,
            macro_district="saltreach_wharf_piers",
        ),
        DesignerAnchor(
            name="Waterfront Cantina & Noodle-Bar Warren", x=-16.0, y=18.0, radius_m=56.0,
            macro_role="underworld_warren", wealth=0.22, seediness=0.88, industrial_density=0.38,
            foot_traffic=0.88, civic_openness=0.22, architectural_age=0.76,
            macro_district="saltreach_neonoir_alleys",
        ),
        DesignerAnchor(
            name="North Neo-Noir Smuggler Alleys", x=-12.0, y=78.0, radius_m=52.0,
            macro_role="underworld_warren", wealth=0.24, seediness=0.86, industrial_density=0.36,
            foot_traffic=0.80, civic_openness=0.20, architectural_age=0.78,
            macro_district="saltreach_neonoir_alleys",
        ),
        DesignerAnchor(
            name="Customs Warehouse & Guildhouse Dock", x=66.0, y=54.0, radius_m=56.0,
            macro_role="market_bazaar", wealth=0.68, seediness=0.20, industrial_density=0.40,
            foot_traffic=0.62, civic_openness=0.56, architectural_age=0.48,
            macro_district="saltreach_smuggler_dock",
        ),
        DesignerAnchor(
            name="West Marsh Coastal Shanty Huts", x=-88.0, y=24.0, radius_m=50.0,
            macro_role="low_rise_living", wealth=0.08, seediness=0.38, industrial_density=0.18,
            foot_traffic=0.54, civic_openness=0.36, architectural_age=0.88,
            macro_district="saltreach_coastal_shanties",
        ),
    ]
    mf = MicroNeighborhoodField.generate(
        bounds=(-128.0, 128.0, -104.0, 104.0),
        target_count=len(anchors),
        designer_anchors=anchors,
        seed=spec.seed,
        min_spacing_m=34.0,
        planet_style="temperate_coastal_smuggler_port",
    )
    arch = SecondaryTownArchitect(spec, cat, variant_catalog, mf)

    # 1. Two Landing Pads clearing `wyvern_v7` on East Customs & Smuggling Dock (100% scale = 1.00)
    arch.add_pad(
        "saltreach_pad_customs_north", 88.0, 44.0, 0.0, size_m=34.0, nose_yaw_deg=180.0,
        pad_part_id="rf3_cargo_pad_apron_36m", pad_scale=1.0, palette="arden_harbor_industrial",
        note="Saltreach Customs Inspection Pad (clears wyvern_v7)",
    )
    arch.add_pad(
        "saltreach_pad_smuggler_south", 88.0, -18.0, 0.0, size_m=34.0, nose_yaw_deg=180.0,
        pad_part_id="rf3_cargo_pad_apron_36m", pad_scale=1.0, palette="arden_shanty_working",
        note="Saltreach Outer Smuggler Dock Pad (clears wyvern_v7)",
    )

    # 2. Coastal Wharf Quay (sunk so upper promenade deck sits flush at Z=0.0 and lower wharf steps meet waterline!), Pier Fingers & Alleys
    for qx in (-52.0, -4.0, 44.0):
        arch.place_surface("urb_harbor_promenade_quay_48m", qx, -52.0, -4.4, yaw=0.0, palette="arden_oldtown_maritime")
    # Three timber-and-steel wharf pier fingers jutting south into the coastal bay (`Y = -56 .. -80`)
    for pier_x in (-44.0, -4.0, 36.0):
        _pave_road_line(arch, pier_x, -56.0, pier_x, -80.0, part_id="gw_frontier_boardwalk_12m", step_m=11.0, z=-0.6, palette="arden_oldtown_maritime")

    # Town streets & tight neo-noir alleys
    _pave_road_line(arch, -86.0, -40.0, 64.0, -40.0, part_id="gw_paved_road_straight_16m", step_m=16.0, palette="arden_oldtown_maritime")
    _pave_road_line(arch, -86.0, -2.0, 58.0, -2.0, part_id="gw_paved_road_straight_16m", step_m=16.0, palette="arden_oldtown_maritime")
    _pave_road_line(arch, -86.0, 40.0, 66.0, 40.0, part_id="gw_paved_road_straight_16m", step_m=16.0, palette="arden_oldtown_maritime")
    _pave_road_line(arch, -50.0, -40.0, -50.0, 68.0, part_id="gw_frontier_boardwalk_12m", step_m=12.0, palette="arden_shanty_working")
    _pave_road_line(arch, -8.0, -40.0, -8.0, 68.0, part_id="gw_industrial_deckway_16m", step_m=16.0, palette="arden_oldtown_maritime")
    _pave_road_line(arch, 44.0, -40.0, 44.0, 68.0, part_id="gw_industrial_deckway_16m", step_m=16.0, palette="arden_harbor_industrial")
    _pave_road_line(arch, -84.0, -34.0, -84.0, 60.0, part_id="gw_frontier_boardwalk_12m", step_m=11.0, palette="arden_shanty_working")

    for ix, iy in ((-50.0, -40.0), (-8.0, -40.0), (44.0, -40.0), (-50.0, -2.0), (-8.0, -2.0), (44.0, -2.0), (-8.0, 40.0), (44.0, 40.0)):
        arch.place_surface("gw_industrial_junction_16m", ix, iy, 0.0, palette="arden_oldtown_maritime")

    # Customs inspection arch spanning the road between Customs Pad & town (100% scale = 1.00)
    arch.place_surface("cg1_customs_inspection_arch_28m", 56.0, 40.0, 0.0, yaw=90.0, scale=1.0, palette="arden_harbor_industrial")

    # Connected pedestrian walk-net (waterfront quay + 3 piers + neo-noir noodle alleys + customs dock + shanty boardwalks)
    arch.add_walk_path("saltreach_waterfront_promenade", [(-84.0, -40.0, 0.0), (-50.0, -40.0, 0.0), (-44.0, -40.0, 0.0), (-8.0, -40.0, 0.0), (-4.0, -40.0, 0.0), (36.0, -40.0, 0.0), (44.0, -40.0, 0.0), (58.0, -40.0, 0.0)], width_m=7.5)
    arch.add_walk_path("saltreach_pier_west", [(-44.0, -40.0, 0.0), (-44.0, -56.0, 0.0), (-44.0, -78.0, 0.0)], width_m=4.2)
    arch.add_walk_path("saltreach_pier_center", [(-4.0, -40.0, 0.0), (-4.0, -56.0, 0.0), (-4.0, -78.0, 0.0)], width_m=4.2)
    arch.add_walk_path("saltreach_pier_east", [(36.0, -40.0, 0.0), (36.0, -56.0, 0.0), (36.0, -78.0, 0.0)], width_m=4.2)
    arch.add_walk_path("saltreach_noodle_alley", [(-84.0, -2.0, 0.0), (-50.0, -2.0, 0.0), (-8.0, -2.0, 0.0), (44.0, -2.0, 0.0), (58.0, -2.0, 0.0)], width_m=5.0)
    arch.add_walk_path("saltreach_upper_smuggler_alley", [(-84.0, 40.0, 0.0), (-50.0, 40.0, 0.0), (-8.0, 40.0, 0.0), (44.0, 40.0, 0.0), (88.0, 44.0, 0.0)], width_m=5.2)
    arch.add_walk_path("saltreach_west_alley", [(-50.0, -40.0, 0.0), (-50.0, -2.0, 0.0), (-50.0, 40.0, 0.0), (-50.0, 68.0, 0.0)], width_m=4.8)
    arch.add_walk_path("saltreach_cantina_cross_alley", [(-8.0, -40.0, 0.0), (-8.0, -2.0, 0.0), (-8.0, 40.0, 0.0), (-8.0, 68.0, 0.0)], width_m=5.0)
    arch.add_walk_path("saltreach_customs_dock_road", [(44.0, -40.0, 0.0), (44.0, -18.0, 0.0), (88.0, -18.0, 0.0)], width_m=6.5)
    arch.add_walk_path("saltreach_customs_north_road", [(44.0, -18.0, 0.0), (44.0, -2.0, 0.0), (44.0, 40.0, 0.0), (44.0, 68.0, 0.0)], width_m=6.0)
    arch.add_walk_path("saltreach_shanty_boardwalk", [(-84.0, -40.0, 0.0), (-84.0, -2.0, 0.0), (-84.0, 40.0, 0.0), (-84.0, 60.0, 0.0)], width_m=4.4)

    # 3. Hydrofoil Berths (`micro_kit_vertical_and_maritime`, 100% scale = 1.00!)
    for bx, by, byaw in ((-34.0, -70.0, 90.0), (6.0, -70.0, 90.0), (46.0, -70.0, 90.0)):
        assert arch.place_building("mkvm_coastal_hydrofoil_commuter_boat_12m", bx, by, 0.0, yaw=byaw, scale=1.0, palette="arden_oldtown_maritime", margin_m=0.5)

    # 4. Seedy Waterfront Cantina, Smuggler Den, Noodle House & Customs Enterable Interiors (100% scale = 1.00)
    arch.place_enterable(
        archetype_id="cdi3_interior_blackmarket_smuggler_den_18m",
        x=-29.0, y=19.0, z=0.0, yaw_deg=0.0,
        district="saltreach_neonoir_alleys", theme="underworld_grunge", scale=1.0,
        palette_override="arden_shanty_working",
        note_override="The Salt-Fog Blackmarket Smuggler Den",
    )
    arch.place_enterable(
        archetype_id="cdi_interior_city_cantina_bar_16m",
        x=-29.0, y=-21.0, z=0.0, yaw_deg=0.0,
        district="saltreach_neonoir_alleys", theme="underworld_grunge", scale=1.0,
        palette_override="arden_oldtown_maritime",
        note_override="Bilgewater Neon Waterfront Cantina",
    )
    arch.place_enterable(
        archetype_id="cdi_interior_industrial_dive_diner_16m",
        x=16.0, y=-21.0, z=0.0, yaw_deg=180.0,
        district="saltreach_neonoir_alleys", theme="underworld_grunge", scale=1.0,
        palette_override="arden_shanty_working",
        note_override="Midnight Kelp Noodle House & Steam Bar",
    )
    arch.place_enterable(
        archetype_id="cdi2_interior_starport_customs_lounge_24m",
        x=18.0, y=19.0, z=0.0, yaw_deg=0.0,
        district="saltreach_smuggler_dock", theme="harbor_maritime", scale=1.0,
        palette_override="arden_harbor_industrial",
        note_override="Saltreach Harbor Customs & Manifest Hall",
    )
    arch.place_enterable(
        archetype_id="cdi_interior_tech_market_shop_16m",
        x=-29.0, y=60.0, z=0.0, yaw_deg=0.0,
        district="saltreach_neonoir_alleys", theme="underworld_grunge", scale=1.0,
        palette_override="arden_shanty_working",
        note_override="Black-Tide Transponder & Hydro-Nav Rigging",
    )
    arch.place_enterable(
        archetype_id="cdi3_interior_walkin_apartment_block_18m",
        x=16.0, y=60.0, z=0.0, yaw_deg=0.0,
        district="saltreach_neonoir_alleys", theme="harbor_maritime", scale=1.0,
        palette_override="arden_oldtown_maritime",
        note_override="Pier-End Walk-Up Sailor Flats",
    )
    arch.place_enterable(
        archetype_id="cdi_interior_medbay_clinic_16m",
        x=-68.0, y=-21.0, z=0.0, yaw_deg=0.0,
        district="saltreach_neonoir_alleys", theme="harbor_maritime", scale=1.0,
        palette_override="arden_oldtown_maritime",
        note_override="Back-Alley Stitch & Brine Triage",
    )

    # Exterior Maritime Guildhouse, Neo-Noir Alley Blocks, Waterfront Arcades & Customs Warehouses (100% scale = 1.00)
    saltreach_buildings: list[tuple[str, float, float, float, str]] = [
        ("st2_cargo_customs_warehouse_28m", 84.0, -56.0, 180.0, "arden_harbor_industrial"),
        ("st2_cargo_customs_warehouse_28m", 86.0, 82.0, 0.0, "arden_harbor_industrial"),
        ("cdi3_harbor_maritime_guildhouse_28m", 46.0, 84.0, 0.0, "arden_oldtown_maritime"),
        # Repeated Neo-Noir Noodle Alley Blocks (multiplied into distinct neon/stacked/crowned warrens!)
        ("cdi3_underworld_noodle_alley_block_24m", -68.0, 62.0, 0.0, "arden_shanty_working"),
        ("cdi3_underworld_noodle_alley_block_24m", -29.0, 86.0, 0.0, "arden_shanty_working"),
        ("cdi3_underworld_noodle_alley_block_24m", 12.0, 86.0, 0.0, "arden_oldtown_maritime"),
        # Repeated Narrow Waterfront Tenements lining Noodle Alley & Harbor Docks
        ("st2_arcade_townhouse_narrow_12m", 58.0, -54.0, 180.0, "arden_oldtown_maritime"),
        ("st2_arcade_townhouse_narrow_12m", 34.0, -21.0, 180.0, "arden_shanty_working"),
        ("st2_arcade_townhouse_narrow_12m", 34.0, 60.0, 0.0, "arden_oldtown_maritime"),
        ("st2_arcade_townhouse_narrow_12m", -64.0, 88.0, 0.0, "arden_shanty_working"),
        ("st2_arcade_townhouse_narrow_12m", -92.0, 74.0, 90.0, "arden_shanty_working"),
        # Repeated Harbor Shopfront Arcades & Smuggler Bunk Blocks
        ("urb_shopfront_arcade_24m", -10.0, 102.0, 0.0, "arden_shanty_working"),
        ("urb_shopfront_arcade_24m", 56.0, -34.0, 90.0, "arden_harbor_industrial"),
        ("hs3_drop_hab_monolith_12m", -68.0, 38.0, 90.0, "arden_shanty_working"),
        ("hs3_drop_hab_monolith_12m", 58.0, 60.0, 0.0, "arden_harbor_industrial"),
        ("hs3_drop_hab_monolith_12m", 62.0, -78.0, 180.0, "arden_oldtown_maritime"),
    ]
    for pid, bx, by, byaw, bpal in saltreach_buildings:
        assert arch.place_building(pid, bx, by, 0.0, yaw=byaw, scale=1.0, palette=bpal, margin_m=0.6), (
            f"Saltreach building {pid} failed placement at ({bx}, {by})"
        )

    # 5. Poor Coastal Shanty Huts on West Marsh Boardwalks
    coastal_shanties = [
        ("jv_arden_timber_lean_to_shack_6m", -68.0, 10.0, 90.0),
        ("jv_arden_timber_lean_to_shack_6m", -68.0, 22.0, 270.0),
        ("jv_salvage_shelter_shack_6m", -100.0, -24.0, 85.0),
        ("jv_salvage_shelter_shack_6m", -100.0, -8.0, 95.0),
        ("jv_arden_tarp_homestead_tent_8m", -100.0, 14.0, 80.0),
        ("jv_arden_tarp_homestead_tent_8m", -100.0, 30.0, 100.0),
        ("jv_arden_timber_lean_to_shack_6m", -100.0, 52.0, 90.0),
    ]
    for pid, sx, sy, syaw in coastal_shanties:
        assert arch.place_building(pid, sx, sy, 0.0, yaw=syaw, scale=1.0, palette="arden_shanty_working", margin_m=0.6)

    # Pier bollards, shore power, nav beacons, cargo davits & harbor stalls (100% scale = 1.00)
    for pier_x in (-44.0, -4.0, 36.0):
        arch.place_prop("mkvm_harbor_nav_beacon_piling_5m", pier_x - 3.0, -78.0, -0.6, yaw=0.0, palette="arden_oldtown_maritime", allow_near_walk=True)
        arch.place_prop("mkvm_quay_mooring_bollard_ropes_2m", pier_x + 3.2, -64.0, -0.6, yaw=0.0, palette="arden_oldtown_maritime", allow_near_walk=True)
        arch.place_prop("mkvm_dock_shore_power_pedestal_2m", pier_x - 3.2, -62.0, -0.6, yaw=90.0, palette="arden_harbor_industrial", allow_near_walk=True)
        arch.place_prop("mkvm_dockside_davit_cargo_hoist_4m", pier_x + 3.6, -54.0, -0.2, yaw=0.0, palette="arden_harbor_industrial", allow_near_walk=True)
    for sx in (-26.0, 14.0, 24.0):
        arch.place_prop("mkvm_harbor_hydro_market_stall_4m", sx, -48.0, 0.0, yaw=180.0, scale=1.0, palette="arden_oldtown_maritime")

    arch.connect_enterable_portals_to_walk_net()

    # 6. Run Port Meridian V11 `street_vibe_dresser.py` + Seedy Neo-Noir Waterfront Dressing!
    def _saltreach_district(x: float, y: float) -> tuple[str, float]:
        if y <= -44.0:
            return ("saltreach_wharf_piers", 1.0)
        if x <= -58.0:
            return ("saltreach_coastal_shanties", 1.0)
        if x >= 48.0:
            return ("saltreach_smuggler_dock", 1.0)
        return ("saltreach_neonoir_alleys", 1.0)

    arch.showcase_anchors = {
        "noodle_alley": {"point": [-8.0, -2.0, 0.0]},
        "wharf_piers": {"point": [-4.0, -52.0, 0.0]},
        "coastal_shanties": {"point": [-84.0, 12.0, 0.0]},
    }
    _run_street_vibe_pass_for_town(
        arch,
        dominant_district_fn=_saltreach_district,
        seed=spec.seed + 33,
        max_new_lights=30,
        is_water_fn=lambda _x, y, **_kw: y < -50.0,
    )

    neonoir_waterfront_pool: tuple[tuple[str, float], ...] = (
        ("mku_noodle_bar_counter_4m", 1.0),
        ("mkvm_alley_folding_noodle_table_2m", 1.0),
        ("mku_blackmarket_stall_canopy_4m", 1.0),
        ("mkvm_alley_crate_barrel_alcove_3m", 1.0),
        ("mku_grimy_vending_kiosk_2m", 1.0),
        ("mku_steam_vent_grate_2m", 1.0),
        ("mku_worn_holo_menu_board_2m", 1.0),
        ("mku_metal_milk_crate_stack_1m", 1.0),
        ("mkvm_harbor_hydro_market_stall_4m", 1.0),
        ("mku_oil_drum_spill_cluster_2m", 1.0),
    )
    shanty_marsh_pool: tuple[tuple[str, float], ...] = (
        ("jv_pole_lantern_and_pennant_6m", 1.0),
        ("jv_water_drum_barrel_cluster_4m", 1.0),
        ("jv_burlap_sack_cargo_pile_4m", 1.0),
        ("sh2_bazaar_salvage_stall_4m", 1.0),
        ("mkvm_alley_crate_barrel_alcove_3m", 1.0),
    )
    _dress_curb_line(arch, -48.0, -2.0, 42.0, -2.0, offset_m=3.6, step_m=7.5, pool=neonoir_waterfront_pool, palette="arden_shanty_working", seed_offset=1)
    _dress_curb_line(arch, -48.0, 40.0, 42.0, 40.0, offset_m=3.6, step_m=8.0, pool=neonoir_waterfront_pool, palette="arden_shanty_working", seed_offset=4)
    _dress_curb_line(arch, -8.0, -36.0, -8.0, 62.0, offset_m=3.6, step_m=8.0, pool=neonoir_waterfront_pool, palette="arden_oldtown_maritime", seed_offset=7)
    _dress_curb_line(arch, -50.0, -36.0, -50.0, 60.0, offset_m=3.6, step_m=8.5, pool=neonoir_waterfront_pool, palette="arden_shanty_working", seed_offset=10)
    _dress_curb_line(arch, -46.0, -40.0, 44.0, -40.0, offset_m=4.6, step_m=9.0, pool=neonoir_waterfront_pool, palette="arden_oldtown_maritime", seed_offset=13)
    _dress_curb_line(arch, -84.0, -34.0, -84.0, 56.0, offset_m=3.4, step_m=8.5, pool=shanty_marsh_pool, palette="arden_shanty_working", seed_offset=2)

    # Grounded neo-noir cable festoons (poles at Z=0.0 -> 4.1m), lantern spans underneath, and neon blade/noodle signs (100% scale = 1.00)
    for ox, oy, oyaw, sign_part in (
        (-30.0, -2.0, 90.0, "mku_flicker_noodle_sign_2m"),
        (-16.0, -2.0, 90.0, "mku_vertical_neon_blade_sign_3m"),
        (8.0, -2.0, 90.0, "mku_flicker_noodle_sign_2m"),
        (26.0, -2.0, 90.0, "mku_vertical_neon_blade_sign_3m"),
        (-8.0, -22.0, 0.0, "mku_vertical_neon_blade_sign_3m"),
        (-8.0, 18.0, 0.0, "mku_flicker_noodle_sign_2m"),
        (-8.0, 52.0, 0.0, "mku_dripping_condenser_unit_2m"),
        (-28.0, 40.0, 90.0, "mku_vertical_neon_blade_sign_3m"),
        (18.0, 40.0, 90.0, "mku_flicker_noodle_sign_2m"),
    ):
        arch.place_prop("mku_overhead_cable_festoon_6m", ox + 2.0, oy, 0.0, yaw=oyaw, scale=1.0, palette="arden_shanty_working", overhead=True)
        arch.place_prop("mkvm_alley_overhead_lantern_span_6m", ox, oy, 3.2, yaw=oyaw, scale=1.0, palette="arden_shanty_working", overhead=True)
        arch.place_prop(sign_part, ox + 3.2, oy + 2.6, 3.0, yaw=(oyaw + 90.0) % 360.0, scale=1.0, palette="arden_shanty_working", overhead=True)

    # Signature Saltreach Neo-Noir Contrasting Warm Amber (2600K) + Cool Cyan (6500K) Lighting Pools!
    neonoir_lights = [
        (-30.0, -2.0, "saltreach_neonoir_amber", [1.0, 0.56, 0.20], 40000, 19.0),
        (10.0, -2.0, "saltreach_neonoir_amber", [1.0, 0.58, 0.22], 40000, 19.0),
        (-8.0, -24.0, "saltreach_neonoir_amber", [1.0, 0.58, 0.22], 42000, 20.0),
        (-28.0, 40.0, "saltreach_neonoir_amber", [1.0, 0.56, 0.20], 38000, 18.0),
        (-84.0, 14.0, "saltreach_shanty_amber", [1.0, 0.64, 0.26], 28000, 17.0),
        (-44.0, -64.0, "saltreach_pier_amber", [1.0, 0.66, 0.28], 32000, 18.0),
        (-16.0, -2.0, "saltreach_neonoir_cyan", [0.20, 0.88, 1.0], 38000, 19.0),
        (26.0, -2.0, "saltreach_neonoir_cyan", [0.22, 0.86, 1.0], 38000, 19.0),
        (-8.0, 18.0, "saltreach_neonoir_cyan", [0.18, 0.88, 1.0], 40000, 20.0),
        (16.0, 40.0, "saltreach_neonoir_cyan", [0.22, 0.86, 1.0], 38000, 18.0),
        (-4.0, -64.0, "saltreach_pier_cyan", [0.24, 0.84, 0.98], 34000, 19.0),
        (36.0, -64.0, "saltreach_pier_cyan", [0.24, 0.84, 0.98], 34000, 19.0),
    ]
    for lx, ly, lkind, lcol, llum, lrad in neonoir_lights:
        arch.add_light(lkind, lx, ly, 4.0 if "cyan" in lkind else 3.6, lcol, llum, lrad)

    for role, nx, ny, nyaw, note in (
        ("dock_master", 52.0, 38.0, 180.0, "Saltreach harbor customs chief"),
        ("trader", -14.0, -4.0, 90.0, "Midnight noodle-bar vendor"),
        ("trader", -34.0, 14.0, 270.0, "Blackmarket smuggler fixer"),
        ("bartender", -22.0, -34.0, 180.0, "Waterfront cantina barkeep"),
        ("worker", -4.0, -60.0, 0.0, "Hydrofoil berth dockhand"),
        ("traveller", -80.0, 6.0, 90.0, "Coastal marsh drifter"),
        ("guard", 48.0, -20.0, 90.0, "Smuggler dock lookout"),
    ):
        arch.add_spot(role, nx, ny, 0.0, nyaw, "stand", note)

    arch.player_spots = {
        "arrival_pad": {"point": [58.0, -18.0, 0.0], "yaw": 180.0, "note": "Saltreach Smuggler Dock Arrival"},
        "noodle_alley": {"point": [-8.0, -2.0, 0.0], "yaw": 270.0, "note": "Seedy Waterfront Noodle & Cantina Alley"},
        "wharf_piers": {"point": [-4.0, -58.0, 0.0], "yaw": 180.0, "note": "Saltreach Coastal Wharf & Hydrofoil Berths"},
    }
    return arch.to_json()


# ===========================================================================
# 8. CLI & Master Summary Manifest Writer
# ===========================================================================
def build_all_arden_secondary_cities(write_files: bool = True) -> dict[str, Any]:
    cat = Tier3RegistryCatalog(REGISTRY_PATH)
    t3_registry = Tier3Registry(REGISTRY_PATH)
    base_profiles = load_variant_profiles()

    if INTERIOR_VARIANTS_CATALOG_PATH.exists():
        variant_catalog = json.loads(INTERIOR_VARIANTS_CATALOG_PATH.read_text(encoding="utf-8"))
    else:
        variant_catalog = generate_and_save_variant_catalog(INTERIOR_VARIANTS_CATALOG_PATH)

    towns = [
        _apply_town_tier3_variants(
            build_valehaven(cat, variant_catalog),
            town_key="valehaven",
            cat=cat,
            t3_registry=t3_registry,
            base_profiles=base_profiles,
        ),
        _apply_town_tier3_variants(
            build_ironcreek(cat, variant_catalog),
            town_key="ironcreek",
            cat=cat,
            t3_registry=t3_registry,
            base_profiles=base_profiles,
        ),
        _apply_town_tier3_variants(
            build_saltreach(cat, variant_catalog),
            town_key="saltreach",
            cat=cat,
            t3_registry=t3_registry,
            base_profiles=base_profiles,
        ),
    ]

    # Verify pairwise inter-town separation (`>= 80 km`)
    pairwise_km: dict[str, float] = {}
    for i in range(len(towns)):
        for j in range(i + 1, len(towns)):
            d = round(
                great_circle_km(towns[i]["lat_deg"], towns[i]["lon_deg"], towns[j]["lat_deg"], towns[j]["lon_deg"]),
                1,
            )
            pairwise_km[f"{towns[i]['site_id']}__{towns[j]['site_id']}"] = d

    manifest_entries: list[dict[str, Any]] = []
    for t in towns:
        out_path = PLACES_DIR / f"{t['site_id']}.json"
        if write_files:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(t, indent=2), encoding="utf-8")
            size_kb = round(out_path.stat().st_size / 1024.0, 1)
        else:
            size_kb = round(len(json.dumps(t)) / 1024.0, 1)

        c = t["counts"]
        v = t["validation"]
        vm = t["tier3_variant_multiplier"]
        manifest_entries.append({
            "site_id": t["site_id"],
            "title": t["title"],
            "subtitle": t["subtitle"],
            "json_file": f"Content/Places/{t['site_id']}.json",
            "json_size_kb": size_kb,
            "biome_id": t["biome_id"],
            "biome_folder": t["biome_folder"],
            "biome_target": t["biome_target"],
            "planet_biomes": t["planet_biomes"],
            "visual_theme": t["visual_theme"],
            "archetype": t["archetype"],
            "town_kind": t["town_kind"],
            "faction": t["faction"],
            "wealth": t["wealth"],
            "population_k": t["population_k"],
            "lat_deg": t["lat_deg"],
            "lon_deg": t["lon_deg"],
            "unit_dir": t["unit_dir"],
            "footprint_m": [v["footprint_x_m"], v["footprint_y_m"]],
            "flat_radius_m": t["flat_radius_m"],
            "blend_radius_m": t["blend_radius_m"],
            "instances": c["instances"],
            "unique_blocks": c["unique_blocks"],
            "buildings": c["buildings"],
            "enterable_rooms": c["enterable_rooms"],
            "pads": c["pads"],
            "all_pads_clear_wyvern_v7": v["all_pads_clear_wyvern_v7"],
            "lights": c["lights"],
            "exterior_lights": c["exterior_lights"],
            "interior_lights": c["interior_lights"],
            "npc_spots": c["npc_spots"],
            "walk_net_length_m": v["walk_net_length_m"],
            "walk_net_connected": v["walk_net_connected"],
            "min_street_width_m": v["min_street_width_m"],
            "street_vibe_props": c["street_vibe_props"],
            "street_props_per_100m": c["street_props_per_100m"],
            "tier3_variant_multiplier": {
                "buildings_multiplied": vm["buildings_total"],
                "before_unique_fingerprints": vm["before_unique_fingerprints"],
                "after_unique_fingerprints": vm["after_unique_fingerprints"],
                "multiplication_factor": vm["multiplication_factor"],
                "added_instances_count": vm["added_instances_count"],
                "distinct_wealth_tiers": vm["distinct_wealth_tiers"],
                "distinct_palettes_used": vm["distinct_palettes_used"],
                "distinct_stacks_used": vm["distinct_stacks_used"],
                "distinct_crowns_used": vm["distinct_crowns_used"],
                "distinct_facades_used": vm["distinct_facades_used"],
                "audit_passed": vm["audit"]["passed"],
            },
            "nearest_existing_arden_site": v["nearest_existing_arden_site"],
            "nearest_existing_arden_km": v["nearest_existing_arden_km"],
            "districts": [d["id"] for d in t["districts"]],
            "qa_zero_defects": (
                v["building_overlaps"] == 0
                and v["prop_building_overlaps"] == 0
                and v["prop_prop_overlaps"] == 0
                and v["pad_blast_intrusions"] == 0
                and v["blocked_doorways"] == 0
                and v["walk_net_connected"]
                and v["all_pads_clear_wyvern_v7"]
                and v.get("tier3_variant_audit_passed", False)
            ),
        })

    manifest = {
        "schema": "arden_secondary_cities_manifest_v1",
        "planet": "Arden",
        "planet_radius_km": ARDEN_RADIUS_KM,
        "min_separation_km_required": MIN_SEPARATION_KM,
        "built_by": "Tools/sites/arden_secondary_cities_builder.py",
        "biomes_registry": "Content/Data/Planets/planet_biomes.json",
        "wyvern_v7_envelope_m": list(WYVERN_V7_ENVELOPE_M),
        "town_count": len(manifest_entries),
        "pairwise_separation_km": pairwise_km,
        "min_existing_site_separation_km": min(e["nearest_existing_arden_km"] for e in manifest_entries),
        "min_inter_town_separation_km": min(pairwise_km.values()),
        "towns": manifest_entries,
    }
    if write_files:
        MANIFEST_OUT.parent.mkdir(parents=True, exist_ok=True)
        MANIFEST_OUT.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser(description="Build 3 distinct secondary cities/towns on Arden")
    ap.add_argument("--dry-run", action="store_true", help="Build and validate in memory without writing JSONs")
    args = ap.parse_args()

    manifest = build_all_arden_secondary_cities(write_files=not args.dry_run)
    print(f"[arden_secondary_cities_builder] Built {manifest['town_count']} secondary Arden towns (Tier-3 Variant Multiplied @ 100% scale=1.00):")
    for t in manifest["towns"]:
        vm = t["tier3_variant_multiplier"]
        print(
            f"  - {t['title']:10s} ({t['biome_folder']:22s}) | {t['footprint_m'][0]:.0f}x{t['footprint_m'][1]:.0f} m | "
            f"inst={t['instances']:4d} (+{vm['added_instances_count']} T3) | "
            f"fp={vm['before_unique_fingerprints']}->{vm['after_unique_fingerprints']} ({vm['multiplication_factor']:.2f}x) | "
            f"axes=T{vm['distinct_wealth_tiers']}/S{vm['distinct_stacks_used']}/C{vm['distinct_crowns_used']}/F{vm['distinct_facades_used']} | "
            f"zero_defects={t['qa_zero_defects']}"
        )
    print(f"  Min separation vs existing Arden sites: {manifest['min_existing_site_separation_km']:.1f} km (>= {MIN_SEPARATION_KM} km)")
    print(f"  Min inter-town separation            : {manifest['min_inter_town_separation_km']:.1f} km (>= {MIN_SEPARATION_KM} km)")
    if not args.dry_run:
        print(f"  Manifest written to: {MANIFEST_OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
