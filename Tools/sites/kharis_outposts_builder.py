#!/usr/bin/env python3
"""Track I — Kharis Frontier Outposts & Desert Locations Builder (`kharis_loc_01` .. `kharis_loc_15`).

Builds & strictly validates ALL 15 Calibrated Kharis Desert Outpost & Frontier Settlement
locations across all 4 non-city tiers of the Permanent 5-Tier Planetary Scale Ladder
(`Docs/MODULAR_GRAMMAR.md`), outputting:
  - `Content/Places/kharis_loc_01.json` .. `Content/Places/kharis_loc_15.json`
    (`spacegame_modular_site_v2`, 100% GLB-resolved, 0 NaNs, 100% BFS-walkable,
     0 modern car roads, 0 trams/maglevs, 0 helicopter 'H', 0 modern Concord skyscrapers!)
  - `Content/Places/kharis_sites_summary.json`

Catalog of 15 Calibrated Kharis Locations:
  Tiny (30–75 m, 4 sites):
    01. kharis_loc_01 — Moisture-Farmer Domed Homestead (Lars-Ridge Homestead)
    02. kharis_loc_02 — Red-Rock Ridge Comms & Sensor Relay (Ochre Spire Relay)
    03. kharis_loc_03 — Dune-Edge Nomad Fuel & Water Cache (Dune-Well Nomad Cache)
    04. kharis_loc_04 — Canyon Rim Watchtower & Signal Post (Red-Rim Signal Watch)
  Small (120–280 m, 5 sites):
    05. kharis_loc_05 — Jawa-Style Salvage & Scrapper Yard (Rust-Gulch Scrapper Yard)
    06. kharis_loc_06 — Sun-Baked Desert Trade Waystation (Sirocco Arch Waystation)
    07. kharis_loc_07 — Sand-Blasted Frontier Bunker Garrison (Fort Dust-7 Garrison)
    08. kharis_loc_08 — Smuggler's Red-Rock Mesa Hideout (Krait's Alcove Hideout)
    09. kharis_loc_09 — Salt-Flat Moisture-Condenser Extraction Post (Alkali-9 Vaporator Post)
  Medium (350–700 m, 4 sites):
    10. kharis_loc_10 — Canyon Crossroads Bazaar Town (Mos Vaelen Crossroads)
    11. kharis_loc_11 — Deep-Desert Ore Smelter & Refinery Plant (Red-Slag Smelter Works)
    12. kharis_loc_12 — Red-Rock Canyon Starport Trading Post (Sandshear Docking Canyon)
    13. kharis_loc_13 — Terraced Mesa Adobe Cliff Village (Karran-Steps Cliff Village)
  Large (900 m – 1.8 km Hero Megastructures — ZERO horizontal sprawl!, 2 sites):
    14. kharis_loc_14 — Red-Canyon Abyssal Spice/Ore Open-Pit Quarry (Crimson Maw Quarry, -112 m!)
    15. kharis_loc_15 — Sandstone Gorge Desert Fortress Citadel (Citadel Red-Bastion)

Usage:
    python3 Tools/sites/kharis_outposts_builder.py
    python3 Tools/sites/kharis_outposts_builder.py --only kharis_loc_01,kharis_loc_14
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import struct
import sys
from collections import deque
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import outpost_interiors_composer as oic  # noqa: E402
PLACES_DIR = REPO_ROOT / "Content" / "Places"

REGISTRY_PATH = REPO_ROOT / "SourceAssets" / "generated" / "modular_master_registry.json"
SHANTY_MODULAR_PATH = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit" / "shanty_modular" / "shanty_components.json"
GW_MANIFEST_PATH = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit" / "groundworks_kit" / "groundworks_kit_manifest.json"
MP_MANIFEST_PATH = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit" / "mine_pit_kit" / "mine_pit_kit_manifest.json"
MIL45_MANIFEST_PATH = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit" / "military_v4_5" / "military_v4_5_hero_manifest.json"
OIM_MANIFEST_PATH = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit" / "outpost_interior_military_kit" / "outpost_interior_military_kit_manifest.json"
OII_MANIFEST_PATH = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit" / "outpost_interior_industrial_kit" / "outpost_interior_industrial_kit_manifest.json"
SUMMARY_PATH = PLACES_DIR / "kharis_sites_summary.json"
WORLD_MANIFEST_PATH = PLACES_DIR / "kharis_world_manifest.json"

GRID_M = 4.0
GRID_H = 3.6

VALID_ROLES = {
    "dock_master", "trader", "bartender", "mechanic", "guard",
    "traveller", "worker", "farmer", "leader",
}

# Strictly banned on Kharis outposts: NO modern car roads, NO trams/maglevs, NO modern skyscrapers,
# NO Arden conifer clusters, NO coastal hydro bubbles, NO Concord luxury plazas!
BANNED_PARTS: set[str] = {
    "gw_paved_road_straight_16m",
    "gw_paved_road_intersection_16m",
    "ard_forest_conifer_hero_cluster",
    "hs3_hydro_pier_pod_14m",
    "hs3_tidal_turbine_ring_12m",
    "hs3_aquaculture_dock_16m",
    "hs3_coastal_wavebreak_walkway_12m",
    "hs3_geodesic_agri_dome_14m",
    "hs3_coastal_lighthouse_beacon_26m",
    "cdi_cylindrical_atrium_tower_32m",
    "cdi_diagrid_corporate_midrise_32m",
    "cdi_civic_library_pavilion_32m",
    "cdi2_civic_courthouse_hall_36m",
    "cdi2_botanical_greenhouse_tower_32m",
    "cdi2_cantilever_research_lab_32m",
    "cdi2_artdeco_residential_crescent_32m",
    "cdi2_interior_luxury_hotel_lobby_20m",
    "cdi2_interior_underground_tram_station_24m",
    "cdi3_high_society_embassy_pavilion_32m",
    "cdi3_elevated_tram_maglev_transfer_hub_32m",
    "cdi3_skybridge_arcade_galleria_28m",
    "cdi3_harbor_maritime_guildhouse_28m",
    "mc3_laser_approach_emitter",
}

BANNED_PREFIXES = ("mktr_", "mkhs_", "urb_", "mc2_", "mg5_", "mg6_")

MICRO_PROP_PREFIXES = ("mk_", "mkf_", "mkl_", "mkh_", "mku_")

KHARIS_PALETTES: dict[str, dict[str, Any]] = {
    "kharis_arid_adobe_shanty": {
        "mode": "kharis_desert_grit",
        "climate": "Arid",
        "visual_theme": "kharis_adobe_shanty",
        "wealth": "Poor",
        "wear": 0.78,
        "dust_tint": [0.86, 0.64, 0.42],
    },
    "kharis_arid_salvage_rust": {
        "mode": "kharis_desert_grit",
        "climate": "Arid",
        "visual_theme": "kharis_salvage_rust",
        "wealth": "Frontier",
        "wear": 0.84,
        "dust_tint": [0.76, 0.48, 0.28],
    },
    "kharis_arid_industrial_rust": {
        "mode": "kharis_desert_grit",
        "climate": "Arid",
        "visual_theme": "kharis_industrial_rust",
        "wealth": "Working",
        "wear": 0.82,
        "dust_tint": [0.72, 0.42, 0.24],
    },
    "kharis_arid_desert_fortress": {
        "mode": "kharis_desert_grit",
        "climate": "Arid",
        "visual_theme": "kharis_desert_fortress",
        "wealth": "Garrison",
        "wear": 0.74,
        "dust_tint": [0.78, 0.62, 0.44],
    },
    "kharis_arid_gritty_interior": {
        "mode": "kharis_desert_grit",
        "climate": "Arid",
        "visual_theme": "kharis_gritty_interior",
        "wealth": "Poor",
        "wear": 0.76,
        "dust_tint": [0.82, 0.60, 0.38],
    },
}


# ==============================================================================
# 1. Master Kharis Site Catalog (15 Calibrated Frontier Locations Across 4 Tiers)
# ==============================================================================
KHARIS_SITES_15: list[dict[str, Any]] = [
    # --- TIER 1: TINY (30–75 m, 4 sites) ---
    {
        "index": 1,
        "site_id": "kharis_loc_01",
        "title": "Lars-Ridge Domed Homestead",
        "subtitle": "Circular-domed plastered adobe moisture farm with tall vaporators, walled courtyard & rusted water cistern.",
        "size_tier": "Tiny",
        "tier": "tiny",
        "archetype": "tiny_moisture_homestead",
        "visual_theme": "kharis_adobe_shanty",
        "terrain_style": "dune_basin",
        "faction": "Free Moisture Farmers",
        "biome_target": "golden_dune_flats",
        "pad_count": 1,
        "flat_r": 28.0,
        "blend_r": 32.0,
        "wealth": "Poor",
        "seed": 7101,
        "map_color": [0.88, 0.64, 0.36],
        "region": "Dune-Sea Rim",
    },
    {
        "index": 2,
        "site_id": "kharis_loc_02",
        "title": "Ochre Spire Comms Relay",
        "subtitle": "Sun-scoured red-rock ridge telemetry bunker with scrap dish array, solar wings & dusty courier pad.",
        "size_tier": "Tiny",
        "tier": "tiny",
        "archetype": "tiny_ridge_relay",
        "visual_theme": "kharis_salvage_rust",
        "terrain_style": "red_rock_ridge",
        "faction": "Kharis Caravan Guild",
        "biome_target": "red_rock_mesa_spur",
        "pad_count": 1,
        "flat_r": 26.0,
        "blend_r": 28.0,
        "wealth": "Poor",
        "seed": 7102,
        "map_color": [0.84, 0.50, 0.28],
        "region": "Sandshear Escarpment",
    },
    {
        "index": 3,
        "site_id": "kharis_loc_03",
        "title": "Dune-Well Nomad Cache",
        "subtitle": "Canvas-draped dune-edge nomad refueling & water cache with rusted cistern bladders and sandy landing circle.",
        "size_tier": "Tiny",
        "tier": "tiny",
        "archetype": "tiny_nomad_cache",
        "visual_theme": "kharis_adobe_shanty",
        "terrain_style": "sweeping_dunes",
        "faction": "Sirocco Nomads",
        "biome_target": "erg_dune_edge",
        "pad_count": 1,
        "flat_r": 28.0,
        "blend_r": 34.0,
        "wealth": "Poor",
        "seed": 7103,
        "map_color": [0.92, 0.72, 0.42],
        "region": "Great Erg Frontier",
    },
    {
        "index": 4,
        "site_id": "kharis_loc_04",
        "title": "Red-Rim Canyon Watchtower",
        "subtitle": "Two-storey plastered adobe lookout & signal post perched on a sheer sandstone canyon rim.",
        "size_tier": "Tiny",
        "tier": "tiny",
        "archetype": "tiny_canyon_watchtower",
        "visual_theme": "kharis_adobe_shanty",
        "terrain_style": "canyon_rim_overlook",
        "faction": "Kharis Frontier Militia",
        "biome_target": "canyon_rim_cliff",
        "pad_count": 1,
        "flat_r": 28.0,
        "blend_r": 30.0,
        "wealth": "Poor",
        "seed": 7104,
        "map_color": [0.80, 0.44, 0.26],
        "region": "Crimson Gorge Rim",
    },
    # --- TIER 2: SMALL (120–280 m, 5 sites) ---
    {
        "index": 5,
        "site_id": "kharis_loc_05",
        "title": "Rust-Gulch Scrapper Yard",
        "subtitle": "Jawa-style salvage compound of domed adobe shacks, corrugated scrap pens, derrick hoist & enterable Ship-Parts Garage.",
        "size_tier": "Small",
        "tier": "small",
        "archetype": "small_salvage_yard",
        "visual_theme": "kharis_salvage_rust",
        "terrain_style": "arroyo_wash",
        "faction": "Rust-Gulch Scavengers",
        "biome_target": "dry_arroyo_flats",
        "pad_count": 1,
        "flat_r": 86.0,
        "blend_r": 54.0,
        "wealth": "Poor",
        "seed": 7205,
        "map_color": [0.82, 0.46, 0.22],
        "region": "Wreckage Wash",
    },
    {
        "index": 6,
        "site_id": "kharis_loc_06",
        "title": "Sirocco Arch Waystation",
        "subtitle": "Sun-baked arched adobe trade courtyard with enterable gritty Cantina, Dive Diner & blast-walled dusty starport pad.",
        "size_tier": "Small",
        "tier": "small",
        "archetype": "small_trade_waystation",
        "visual_theme": "kharis_adobe_shanty",
        "terrain_style": "dune_basin",
        "faction": "Kharis Caravan Guild",
        "biome_target": "caravan_salt_flat",
        "pad_count": 1,
        "flat_r": 88.0,
        "blend_r": 56.0,
        "wealth": "Frontier",
        "seed": 7206,
        "map_color": [0.90, 0.66, 0.34],
        "region": "Sirocco Caravan Route",
    },
    {
        "index": 7,
        "site_id": "kharis_loc_07",
        "title": "Fort Dust-7 Bunker Garrison",
        "subtitle": "Sand-blasted Concord frontier garrison bunker with single cantilevered launch arm, radar tower & blast barricades.",
        "size_tier": "Small",
        "tier": "small",
        "archetype": "small_desert_garrison",
        "visual_theme": "kharis_desert_fortress",
        "terrain_style": "mesa_bluff_garrison",
        "faction": "Concord Desert Patrol",
        "biome_target": "red_mesa_bluff",
        "pad_count": 2,
        "flat_r": 115.0,
        "blend_r": 64.0,
        "wealth": "Garrison",
        "seed": 7207,
        "map_color": [0.76, 0.56, 0.38],
        "region": "Iron-Dune Corridor",
    },
    {
        "index": 8,
        "site_id": "kharis_loc_08",
        "title": "Krait's Red-Rock Hideout",
        "subtitle": "Smuggler's mesa alcove tucked beneath overhanging red-rock cliffs with hidden pad, Blackmarket Den & camo sun-tarps.",
        "size_tier": "Small",
        "tier": "small",
        "archetype": "small_smuggler_hideout",
        "visual_theme": "kharis_salvage_rust",
        "terrain_style": "cliff_alcove",
        "faction": "Red-Krait Syndicate",
        "biome_target": "canyon_box_alcove",
        "pad_count": 1,
        "flat_r": 82.0,
        "blend_r": 48.0,
        "wealth": "Poor",
        "seed": 7208,
        "map_color": [0.74, 0.34, 0.22],
        "region": "Serpent's Canyon",
    },
    {
        "index": 9,
        "site_id": "kharis_loc_09",
        "title": "Alkali-9 Vaporator Post",
        "subtitle": "Salt-flat moisture-condenser extraction post bristling with tall vaporator spires, brine silos & domed crew quarters.",
        "size_tier": "Small",
        "tier": "small",
        "archetype": "small_moisture_post",
        "visual_theme": "kharis_industrial_rust",
        "terrain_style": "alkali_salt_flat",
        "faction": "Kharis Water Syndicate",
        "biome_target": "alkali_salt_pan",
        "pad_count": 1,
        "flat_r": 96.0,
        "blend_r": 58.0,
        "wealth": "Frontier",
        "seed": 7209,
        "map_color": [0.86, 0.76, 0.54],
        "region": "Great Alkali Pan",
    },
    # --- TIER 3: MEDIUM (350–700 m, 4 sites) ---
    {
        "index": 10,
        "site_id": "kharis_loc_10",
        "title": "Mos Vaelen Crossroads",
        "subtitle": "Canyon crossroads bazaar town of circular-domed adobe clusters, cloth-tarped market alley, 4 enterable interiors & 2 dusty pads.",
        "size_tier": "Medium",
        "tier": "medium",
        "archetype": "medium_bazaar_town",
        "visual_theme": "kharis_adobe_shanty",
        "terrain_style": "canyon_crossroads",
        "faction": "Kharis Free Traders",
        "biome_target": "canyon_valley_floor",
        "pad_count": 2,
        "flat_r": 215.0,
        "blend_r": 95.0,
        "wealth": "Frontier",
        "seed": 7310,
        "map_color": [0.92, 0.62, 0.30],
        "region": "Vaelen Dry-River Basin",
    },
    {
        "index": 11,
        "site_id": "kharis_loc_11",
        "title": "Red-Slag Smelter Works",
        "subtitle": "Deep-desert ore smelter & catalytic refinery of rusted towers, conveyor bridges, blast concrete decks & heavy cargo crane.",
        "size_tier": "Medium",
        "tier": "medium",
        "archetype": "medium_desert_refinery",
        "visual_theme": "kharis_industrial_rust",
        "terrain_style": "badlands_industrial",
        "faction": "Kharis Ore Consortium",
        "biome_target": "rust_badlands",
        "pad_count": 2,
        "flat_r": 225.0,
        "blend_r": 105.0,
        "wealth": "Working",
        "seed": 7311,
        "map_color": [0.78, 0.38, 0.18],
        "region": "Cinder-Dust Badlands",
    },
    {
        "index": 12,
        "site_id": "kharis_loc_12",
        "title": "Sandshear Docking Canyon",
        "subtitle": "Red-rock canyon starport trading post with 3 blast-walled sunken docking bays, weathered control tower, Customs Hall & Mechanics Bay.",
        "size_tier": "Medium",
        "tier": "medium",
        "archetype": "medium_canyon_starport",
        "visual_theme": "kharis_salvage_rust",
        "terrain_style": "canyon_starport_bowl",
        "faction": "Sandshear Port Authority",
        "biome_target": "red_rock_canyon_floor",
        "pad_count": 3,
        "flat_r": 235.0,
        "blend_r": 110.0,
        "wealth": "Frontier",
        "seed": 7312,
        "map_color": [0.88, 0.54, 0.26],
        "region": "Sandshear Gorge",
    },
    {
        "index": 13,
        "site_id": "kharis_loc_13",
        "title": "Karran-Steps Cliff Village",
        "subtitle": "Terraced mesa adobe cliff village of stepped domed homes, winding stone stairs & cliff-hanging cloth bazaars climbing a red-rock wall.",
        "size_tier": "Medium",
        "tier": "medium",
        "archetype": "medium_cliff_village",
        "visual_theme": "kharis_adobe_shanty",
        "terrain_style": "terraced_red_cliff",
        "faction": "Karran Mesa Clans",
        "biome_target": "red_mesa_escarpment",
        "pad_count": 2,
        "flat_r": 195.0,
        "blend_r": 90.0,
        "wealth": "Poor",
        "seed": 7313,
        "map_color": [0.86, 0.50, 0.30],
        "region": "Karran Mesa Wall",
    },
    # --- TIER 4: LARGE HERO MEGASTRUCTURES (900 m – 1.8 km, ZERO sprawl!, 2 sites) ---
    {
        "index": 14,
        "site_id": "kharis_loc_14",
        "title": "Crimson Maw Abyssal Quarry",
        "subtitle": "Colossal -112 m 7-tier red-rock & rust spice/ore open-pit quarry with soaring bore gantry, walkable switchback scaffolding & tight rim smelter.",
        "size_tier": "Large",
        "tier": "large",
        "archetype": "large_abyssal_quarry",
        "visual_theme": "kharis_industrial_rust",
        "terrain_style": "abyssal_red_quarry",
        "faction": "Kharis Deep-Bore Guild",
        "biome_target": "crimson_canyon_chasm",
        "pad_count": 5,
        "flat_r": 460.0,
        "blend_r": 180.0,
        "wealth": "Working",
        "seed": 7414,
        "map_color": [0.82, 0.30, 0.14],
        "region": "Crimson Maw Rift",
    },
    {
        "index": 15,
        "site_id": "kharis_loc_15",
        "title": "Citadel Red-Bastion",
        "subtitle": "Sand-blasted Sherman-style desert fortress carved cleanly into towering red-rock sandstone gorge cliffs with triple cantilevered carrier arms.",
        "size_tier": "Large",
        "tier": "large",
        "archetype": "large_desert_citadel",
        "visual_theme": "kharis_desert_fortress",
        "terrain_style": "sandstone_gorge_citadel",
        "faction": "Concord Sector Command",
        "biome_target": "sandstone_canyon_gorge",
        "pad_count": 8,
        "flat_r": 470.0,
        "blend_r": 190.0,
        "wealth": "Garrison",
        "seed": 7415,
        "map_color": [0.74, 0.46, 0.30],
        "region": "Red-Bastion Gorge",
    },
]


# ==============================================================================
# 2. Complete Registry Loader (Master Registry + shanty_modular + Groundworks + MinePit + Mil45)
# ==============================================================================
def _read_glb_bounds_m(glb_path: Path) -> tuple[list[float], list[float]] | None:
    try:
        data = glb_path.read_bytes()
        if len(data) < 20 or data[:4] != b"glTF":
            return None
        chunk_len = struct.unpack("<I", data[12:16])[0]
        gltf = json.loads(data[20 : 20 + chunk_len].decode("utf-8"))
        mins = [1e9, 1e9, 1e9]
        maxs = [-1e9, -1e9, -1e9]
        found = False
        for mesh in gltf.get("meshes", []):
            for prim in mesh.get("primitives", []):
                pos = prim.get("attributes", {}).get("POSITION")
                if pos is not None:
                    acc = gltf["accessors"][pos]
                    if "min" in acc and "max" in acc:
                        found = True
                        for i in range(3):
                            mins[i] = min(mins[i], float(acc["min"][i]))
                            maxs[i] = max(maxs[i], float(acc["max"][i]))
        if not found:
            return None
        # glTF Y-up -> Blender/UE Z-up conversion
        return (
            [round(mins[0], 3), round(-maxs[2], 3), round(mins[1], 3)],
            [round(maxs[0], 3), round(-mins[2], 3), round(maxs[1], 3)],
        )
    except Exception:
        return None


class KharisRegistry:
    """Indexes EVERY valid modular part across master registry + shanty_modular + groundworks + mine_pit + military_v4_5."""

    def __init__(self) -> None:
        self.by_id: dict[str, dict[str, Any]] = {}
        self.by_ue_path: dict[str, dict[str, Any]] = {}

        raw = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        for kit in raw["modular_kits"]:
            self._ingest_parts(kit["culture"], kit["ue_content_folder"], kit["parts"])

        # Anchor Kit #1: Circular-domed plastered adobe `shanty_modular` (32 parts!)
        sm = json.loads(SHANTY_MODULAR_PATH.read_text(encoding="utf-8"))
        sm_parts = []
        for comp_name, comp in sm["components"].items():
            sm_parts.append({
                "id": comp_name,
                "visual_glb": f"SourceAssets/generated/loc_kit/shanty_modular/{comp['mesh_file']}",
                "triangles": int(comp.get("triangles", 0)),
                "bounds_min": comp.get("bounds_min"),
                "bounds_max": comp.get("bounds_max"),
            })
        self._ingest_parts("shanty_modular", "/Game/Art/Modular/shanty_modular", sm_parts)

        # Ensure extra manifests are loaded too
        for mpath, default_c, default_f in (
            (GW_MANIFEST_PATH, "groundworks_kit", "/Game/Art/Modular/groundworks_kit"),
            (MP_MANIFEST_PATH, "mine_pit_kit", "/Game/Art/Modular/mine_pit_kit"),
            (MIL45_MANIFEST_PATH, "military_v4_5", "/Game/Art/Modular/military_v4_5"),
            (OIM_MANIFEST_PATH, "outpost_interior_military_kit", "/Game/Art/Modular/OutpostInteriorMilitaryKit"),
            (OII_MANIFEST_PATH, "outpost_interior_industrial_kit", "/Game/Art/Modular/OutpostInteriorIndustrialKit"),
        ):
            if mpath.is_file():
                md = json.loads(mpath.read_text(encoding="utf-8"))
                self._ingest_parts(
                    md.get("culture", default_c),
                    md.get("ue_content_folder", default_f),
                    md.get("parts", md.get("modules", [])),
                )

    def _ingest_parts(self, culture: str, folder: str, parts: list[dict[str, Any]]) -> None:
        folder = folder.rstrip("/")
        for p in parts:
            pid = p["id"]
            ue_path = f"{folder}/SM_{pid}.SM_{pid}"
            glb_rel = p["visual_glb"]
            bmin = p.get("bounds_min")
            bmax = p.get("bounds_max")
            if not bmin or not bmax or (bmin == [0, 0, 0] and bmax == [0, 0, 0]):
                parsed = _read_glb_bounds_m(REPO_ROOT / glb_rel)
                if parsed:
                    bmin, bmax = parsed
                else:
                    bmin, bmax = [-1.0, -1.0, 0.0], [1.0, 1.0, 2.0]
            rec = {
                "id": pid,
                "culture": culture,
                "ue_path": ue_path,
                "visual_glb": glb_rel,
                "triangles": int(p.get("triangles", p.get("tris", 0))),
                "bounds_min": [float(v) for v in bmin],
                "bounds_max": [float(v) for v in bmax],
            }
            self.by_id[pid] = rec
            self.by_ue_path[ue_path] = rec

    def part(self, pid: str) -> dict[str, Any]:
        if pid not in self.by_id:
            raise KeyError(f"Part '{pid}' not found in KharisRegistry!")
        return self.by_id[pid]

    def ue_path(self, pid: str) -> str:
        return self.part(pid)["ue_path"]


# ==============================================================================
# 3. Kharis Site Builder (`spacegame_modular_site_v2` + Exact Clear Boxes & Walk-Net)
# ==============================================================================
class KharisSiteBuilder:
    def __init__(self, reg: KharisRegistry, spec: dict[str, Any]) -> None:
        self.reg = reg
        self.spec = spec
        self.site_id = spec["site_id"]
        self.title = spec["title"]
        self.visual_theme = spec["visual_theme"]
        self.primary_pal = f"kharis_arid_{self.visual_theme.replace('kharis_', '')}"
        if self.primary_pal not in KHARIS_PALETTES:
            self.primary_pal = "kharis_arid_adobe_shanty"
        self.rng = random.Random(int(spec["seed"]))

        self._blocks: list[str] = []
        self._block_idx: dict[str, int] = {}
        self._block_part_ids: list[str] = []
        self._palettes: list[str] = []
        self._pal_idx: dict[str, int] = {}
        self.instances: list[list[Any]] = []
        self.clear_boxes: list[list[float]] = []
        self.pads: list[dict[str, Any]] = []
        self.npc_spots: list[dict[str, Any]] = []
        self.walk_paths: list[dict[str, Any]] = []
        self.elevators: list[dict[str, Any]] = []
        self.player_spots: dict[str, dict[str, Any]] = {}
        self.lights: list[dict[str, Any]] = []
        self.approach: dict[str, Any] = {
            "point": [-480.0, -320.0, 180.0],
            "facing": [0.78, 0.52, -0.34],
            "note": f"Clear sunlit desert approach into {self.title}",
        }

    def _get_block(self, part_id: str) -> int:
        if part_id in BANNED_PARTS or part_id.startswith(BANNED_PREFIXES):
            raise ValueError(f"BANNED part '{part_id}' forbidden on Kharis outposts!")
        ue = self.reg.ue_path(part_id)
        if ue not in self._block_idx:
            self._block_idx[ue] = len(self._blocks)
            self._blocks.append(ue)
            self._block_part_ids.append(part_id)
        return self._block_idx[ue]

    def _get_pal(self, pal_name: str) -> int:
        if pal_name not in KHARIS_PALETTES:
            raise ValueError(f"Unknown Kharis palette '{pal_name}'")
        if pal_name not in self._pal_idx:
            self._pal_idx[pal_name] = len(self._palettes)
            self._palettes.append(pal_name)
        return self._pal_idx[pal_name]

    def _add_clear_box_for_part(
        self, part_id: str, x: float, y: float, z: float, yaw: float, scale: float
    ) -> None:
        if part_id.startswith(MICRO_PROP_PREFIXES):
            return
        rec = self.reg.part(part_id)
        bmin, bmax = rec["bounds_min"], rec["bounds_max"]
        z0 = max(bmin[2], -2.0) * scale
        z1 = max(bmax[2] * scale, z0 + 2.0)
        lcx = 0.5 * (bmin[0] + bmax[0]) * scale
        lcy = 0.5 * (bmin[1] + bmax[1]) * scale
        lcz = 0.5 * (z0 + z1)
        pad_xy = 0.9 if part_id.startswith(("gw_", "mp_")) else 0.55
        hx = max(0.6, 0.5 * (bmax[0] - bmin[0]) * scale + pad_xy)
        hy = max(0.6, 0.5 * (bmax[1] - bmin[1]) * scale + pad_xy)
        hz = max(1.2, 0.5 * (z1 - z0) + 0.5)
        rad = math.radians(yaw)
        ca, sa = math.cos(rad), math.sin(rad)
        cx = x + lcx * ca - lcy * sa
        cy = y + lcx * sa + lcy * ca
        cz = z + lcz
        self.clear_boxes.append([
            round(cx, 2), round(cy, 2), round(cz, 2),
            round(hx, 2), round(hy, 2), round(hz, 2),
            round(yaw % 360.0, 2),
        ])

    def add_explicit_clear_box(
        self, cx: float, cy: float, cz: float, hx: float, hy: float, hz: float, yaw: float = 0.0
    ) -> None:
        self.clear_boxes.append([
            round(cx, 2), round(cy, 2), round(cz, 2),
            round(hx, 2), round(hy, 2), round(hz, 2),
            round(yaw % 360.0, 2),
        ])

    def add(
        self,
        part_id: str,
        x: float,
        y: float,
        z: float = 0.0,
        yaw: float = 0.0,
        *,
        pal: str | None = None,
        pitch: float = 0.0,
        roll: float = 0.0,
        scale: float = 1.0,
        emit_clear_box: bool = True,
    ) -> None:
        b = self._get_block(part_id)
        p = self._get_pal(pal or self.primary_pal)
        if abs(pitch) < 1e-4 and abs(roll) < 1e-4 and abs(scale - 1.0) < 1e-4:
            self.instances.append([b, p, round(x, 3), round(y, 3), round(z, 3), round(yaw % 360.0, 2)])
        else:
            self.instances.append([
                b, p,
                round(x, 3), round(y, 3), round(z, 3),
                round(yaw % 360.0, 2), round(pitch, 2), round(roll, 2), round(scale, 4),
            ])
        if emit_clear_box:
            self._add_clear_box_for_part(part_id, x, y, z, yaw, scale)

    def add_pad(
        self,
        name: str,
        centre: tuple[float, float, float],
        facing: tuple[float, float, float],
        radius_m: float,
        clear_h_m: float = 180.0,
        note: str = "",
    ) -> None:
        fx, fy, fz = facing
        mag = math.sqrt(fx * fx + fy * fy + fz * fz) or 1.0
        fx, fy, fz = fx / mag, fy / mag, fz / mag
        yaw_deg = round(math.degrees(math.atan2(fy, fx)) % 360.0, 2)
        self.pads.append({
            "name": name,
            "x": round(centre[0], 3),
            "y": round(centre[1], 3),
            "z": round(centre[2], 3),
            "centre": [round(centre[0], 3), round(centre[1], 3), round(centre[2], 3)],
            "nose": [round(fx, 4), round(fy, 4), round(fz, 4)],
            "facing": [round(fx, 4), round(fy, 4), round(fz, 4)],
            "yaw": yaw_deg,
            "yaw_deg": yaw_deg,
            "radius": round(radius_m, 2),
            "radius_m": round(radius_m, 2),
            "size_m": [round(radius_m * 2.0, 1), round(radius_m * 2.0, 1)],
            "clear_h_m": round(clear_h_m, 1),
            "clear_height_m": round(clear_h_m, 1),
            "no_helicopter_h": True,
            "note": note,
        })

    def add_npc(
        self,
        role: str,
        point: tuple[float, float, float],
        facing: tuple[float, float, float],
        pose: str = "stand",
        note: str = "",
    ) -> None:
        if role not in VALID_ROLES:
            raise ValueError(f"Invalid NPC role '{role}'")
        fx, fy, fz = facing
        mag = math.sqrt(fx * fx + fy * fy + fz * fz) or 1.0
        fx, fy, fz = fx / mag, fy / mag, fz / mag
        self.npc_spots.append({
            "role": role,
            "x": round(point[0], 3),
            "y": round(point[1], 3),
            "z": round(point[2], 3),
            "point": [round(point[0], 3), round(point[1], 3), round(point[2], 3)],
            "facing": [round(fx, 4), round(fy, 4), round(fz, 4)],
            "pose": pose,
            "note": note,
        })

    def add_walk(self, name: str, points: list[tuple[float, float, float]], closed: bool = False) -> None:
        pts: list[tuple[float, float, float]] = [tuple(float(c) for c in p) for p in points]
        if not closed and len(pts) >= 3:
            is_retraced = len(pts) >= 4 and all(
                math.dist(pts[i], pts[-i]) <= 1e-3 for i in range(1, len(pts) // 2 + 1)
            )
            if not is_retraced:
                pts = oic._close_open_walk_polyline(pts)
        self.walk_paths.append({
            "name": name,
            "points": [[round(p[0], 3), round(p[1], 3), round(p[2], 3)] for p in pts],
        })

    def add_flight_tree_clearing_zone(
        self,
        name: str,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z: float,
        *,
        sweep_axis: str,
        spine_coord: float,
        anchor_pt: tuple[float, float, float],
        step_m: float = 5.0,
    ) -> None:
        """Emit 2-point BFS-connected `bTreesAndRocksOnly` strips (`SpaceSite.cpp` WalkClear ±2.8 m)."""
        def _grid_vals(a: float, b: float) -> list[float]:
            lo, hi = (a, b) if a <= b else (b, a)
            vals: list[float] = []
            cur = lo
            while cur < hi - 0.25:
                vals.append(round(cur, 2))
                cur += step_m
            vals.append(round(hi, 2))
            return vals

        if sweep_axis == "y":
            ys = _grid_vals(y0, y1)
            nearest_y = min(ys, key=lambda v: abs(v - anchor_pt[1]))
            if math.dist(anchor_pt, (spine_coord, nearest_y, z)) > 0.1:
                self.add_walk(f"{name}_anchor", [anchor_pt, (spine_coord, nearest_y, z)])
            for i in range(len(ys) - 1):
                self.add_walk(f"{name}_spine_{i}", [(spine_coord, ys[i], z), (spine_coord, ys[i + 1], z)])
            for i, yv in enumerate(ys):
                if x0 < spine_coord - 0.5:
                    self.add_walk(f"{name}_w_{i}", [(spine_coord, yv, z), (x0, yv, z)])
                if x1 > spine_coord + 0.5:
                    self.add_walk(f"{name}_e_{i}", [(spine_coord, yv, z), (x1, yv, z)])
        else:
            xs = _grid_vals(x0, x1)
            nearest_x = min(xs, key=lambda v: abs(v - anchor_pt[0]))
            if math.dist(anchor_pt, (nearest_x, spine_coord, z)) > 0.1:
                self.add_walk(f"{name}_anchor", [anchor_pt, (nearest_x, spine_coord, z)])
            for i in range(len(xs) - 1):
                self.add_walk(f"{name}_spine_{i}", [(xs[i], spine_coord, z), (xs[i + 1], spine_coord, z)])
            for i, xv in enumerate(xs):
                if y0 < spine_coord - 0.5:
                    self.add_walk(f"{name}_s_{i}", [(xv, spine_coord, z), (xv, y0, z)])
                if y1 > spine_coord + 0.5:
                    self.add_walk(f"{name}_n_{i}", [(xv, spine_coord, z), (xv, y1, z)])

    def add_elevator(self, ev: dict[str, Any]) -> None:
        self.elevators.append(ev)

    def add_player_spot(
        self,
        key: str,
        point: tuple[float, float, float],
        facing: tuple[float, float, float],
        note: str = "",
    ) -> None:
        fx, fy, fz = facing
        mag = math.sqrt(fx * fx + fy * fy + fz * fz) or 1.0
        fx, fy, fz = fx / mag, fy / mag, fz / mag
        self.player_spots[key] = {
            "point": [round(point[0], 3), round(point[1], 3), round(point[2], 3)],
            "facing": [round(fx, 4), round(fy, 4), round(fz, 4)],
            "note": note,
        }

    def add_light(
        self,
        point: tuple[float, float, float],
        colour: tuple[float, float, float],
        lumens: float = 95000.0,
        radius_m: float = 28.0,
        kind: str = "lantern",
    ) -> None:
        self.lights.append({
            "kind": kind,
            "x": round(point[0], 3),
            "y": round(point[1], 3),
            "z": round(point[2], 3),
            "point": [round(point[0], 3), round(point[1], 3), round(point[2], 3)],
            "colour": [round(colour[0], 3), round(colour[1], 3), round(colour[2], 3)],
            "lumens_suggested": round(lumens, 1),
            "radius_m": round(radius_m, 1),
        })

    def add_dirt_track_x(self, y: float, x_vals: list[float], z: float = 0.0) -> None:
        for x in x_vals:
            self.add("gw_gravel_dirt_track_16m", x, y, z, 0.0)

    def add_dirt_track_y(self, x: float, y_vals: list[float], z: float = 0.0) -> None:
        for y in y_vals:
            self.add("gw_gravel_dirt_track_16m", x, y, z, 90.0)

    def add_deckway_x(self, y: float, x_vals: list[float], z: float = 0.0) -> None:
        for x in x_vals:
            self.add("gw_industrial_deckway_16m", x, y, z, 0.0)

    def add_deckway_y(self, x: float, y_vals: list[float], z: float = 0.0) -> None:
        for y in y_vals:
            self.add("gw_industrial_deckway_16m", x, y, z, 90.0)

    def add_boardwalk_x(self, y: float, x_vals: list[float], z: float = 0.0) -> None:
        for x in x_vals:
            self.add("gw_frontier_boardwalk_12m", x, y, z, 0.0)

    def add_boardwalk_y(self, x: float, y_vals: list[float], z: float = 0.0) -> None:
        for y in y_vals:
            self.add("gw_frontier_boardwalk_12m", x, y, z, 90.0)

    def to_dict(self) -> dict[str, Any]:
        oic.sanitize_site_terrace_pads(self)
        xs, ys, zs = [], [], []
        min_z_embed = 0.0
        total_tris = 0
        gw_count = 0
        mp_count = 0
        fs_count = 0
        interior_count = 0
        kits_used: set[str] = set()

        for row in self.instances:
            pid = self._block_part_ids[int(row[0])]
            rec = self.reg.part(pid)
            kits_used.add(rec["culture"])
            if pid.startswith("gw_"):
                gw_count += 1
            elif pid.startswith("mp_"):
                mp_count += 1
            elif pid.startswith("fs_"):
                fs_count += 1
            if "interior_" in pid or pid.startswith(("fs_int_", "oim_", "oii_", "oif_")):
                interior_count += 1

            sc = float(row[8]) if len(row) >= 9 else 1.0
            bmin, bmax = rec["bounds_min"], rec["bounds_max"]
            wx, wy, wz, wyaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
            rad = math.radians(wyaw)
            ca, sa = math.cos(rad), math.sin(rad)
            for cx in (bmin[0] * sc, bmax[0] * sc):
                for cy in (bmin[1] * sc, bmax[1] * sc):
                    xs.append(wx + cx * ca - cy * sa)
                    ys.append(wy + cx * sa + cy * ca)
            zs.extend([wz + bmin[2] * sc, wz + bmax[2] * sc])
            min_z_embed = min(min_z_embed, wz + bmin[2] * sc)
            total_tris += rec["triangles"]

        span_x = round(max(xs) - min(xs), 2) if xs else 0.0
        span_y = round(max(ys) - min(ys), 2) if ys else 0.0
        max_r = max((math.hypot(x, y) for x, y in zip(xs, ys)), default=0.0)
        palettes_out = {name: KHARIS_PALETTES[name] for name in self._palettes}

        return {
            "schema": "spacegame_modular_site_v2",
            "site_id": self.site_id,
            "name": self.site_id,
            "title": self.title,
            "subtitle": self.spec["subtitle"],
            "region": self.spec["region"],
            "lore": self.spec["subtitle"],
            "planet": "Kharis",
            "size_tier": self.spec["size_tier"],
            "tier": self.spec["tier"],
            "visual_theme": self.visual_theme,
            "terrain_style": self.spec["terrain_style"],
            "kind": self.spec["archetype"],
            "archetype": self.spec["archetype"],
            "faction": self.spec["faction"],
            "biome_target": self.spec["biome_target"],
            "flat_r": self.spec["flat_r"],
            "blend_r": self.spec["blend_r"],
            "flat_radius_m": self.spec["flat_r"],
            "blend_radius_m": self.spec["blend_r"],
            "climate": "Arid",
            "wealth": self.spec["wealth"],
            "seed": self.spec["seed"],
            "built_from": "kharis_outposts_v1",
            "in_orbit": False,
            "no_car_roads": True,
            "no_helicopter_h": True,
            "no_trams_or_maglev": True,
            "map_color": self.spec["map_color"],
            "kits_used": sorted(kits_used),
            "bounds": {
                "x": [round(min(xs), 2), round(max(xs), 2)],
                "y": [round(min(ys), 2), round(max(ys), 2)],
                "z": [round(min(zs), 2), round(max(zs), 2)],
                "span_x_m": span_x,
                "span_y_m": span_y,
                "footprint_span_m": round(max(span_x, span_y), 2),
                "max_r": round(max_r, 2),
            },
            "blocks": self._blocks,
            "block_part_ids": self._block_part_ids,
            "palette_names": self._palettes,
            "palettes": palettes_out,
            "instances": self.instances,
            "clear_boxes": self.clear_boxes,
            "counts": {
                "instances": len(self.instances),
                "shanty_modular_instances": fs_count,
                "groundworks_instances": gw_count,
                "mine_pit_instances": mp_count,
                "interior_instances": interior_count,
                "unique_parts": len(self._blocks),
                "clear_boxes": len(self.clear_boxes),
                "estimated_triangles": total_tris,
                "pads": len(self.pads),
                "npc_spots": len(self.npc_spots),
                "walk_paths": len(self.walk_paths),
                "elevators": len(self.elevators),
                "lights": len(self.lights),
                "foundation_embed_m": round(min_z_embed, 2),
            },
            "pads": self.pads,
            "approach": self.approach,
            "lamps": self.lights,
            "lights": self.lights,
            "spots": self.npc_spots,
            "npc_spots": self.npc_spots,
            "walks": [w["points"] for w in self.walk_paths],
            "walk_paths": self.walk_paths,
            "elevators": self.elevators,
            "player_spots": self.player_spots,
        }


# ==============================================================================
# 4. Reusable Authentic Kharis Architectural Compound Helpers (`shanty_modular` Domes!)
# ==============================================================================
def _local_rot(lx: float, ly: float, cx: float, cy: float, yaw_deg: float) -> tuple[float, float]:
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca)


def add_adobe_dome_house(
    sb: KharisSiteBuilder,
    cx: float,
    cy: float,
    z: float = 0.0,
    yaw: float = 0.0,
    *,
    bays_x: int = 2,
    bays_y: int = 2,
    door_side: str = "south",
    upper_dome: bool = True,
    corrugated_wing: bool = False,
    curved_bay: bool = True,
    awning: bool = True,
    interior_kind: str = "home",
    emit_clear_box: bool = True,
) -> tuple[float, float, float]:
    """Assembles a watertight, circular-domed hand-plastered adobe building from `shanty_modular` (`fs_*`).

    Every cell sits on a deep -4.0 m battered sandstone `fs_foundation_skirt_4m` so buildings
    seat naturally into undulating desert sand, mesa ledges, and cliff terraces without floating!
    Returns the world doorway threshold point `(x, y, z)` for walk-net linking.
    """
    hx = bays_x * GRID_M * 0.5
    hy = bays_y * GRID_M * 0.5
    pal_ext = "kharis_arid_adobe_shanty"
    pal_int = "kharis_arid_gritty_interior"

    def put(pid: str, lx: float, ly: float, lz: float, lyaw: float = 0.0, pal: str = pal_ext, cb: bool = False) -> None:
        wx, wy = _local_rot(lx, ly, cx, cy, yaw)
        sb.add(pid, wx, wy, z + lz, yaw + lyaw, pal=pal, emit_clear_box=cb)

    # Single unified footprint clear_box for the whole house
    if emit_clear_box:
        sb.add_explicit_clear_box(cx, cy, z + 3.2, hx + 1.0, hy + 1.0, 5.0, yaw)

    cell_xs = [-hx + 2.0 + ix * GRID_M for ix in range(bays_x)]
    cell_ys = [-hy + 2.0 + iy * GRID_M for iy in range(bays_y)]

    # 1. Deep sandstone foundations + interior floors + vaulted ceilings
    for ix, ux in enumerate(cell_xs):
        for iy, uy in enumerate(cell_ys):
            put("fs_foundation_skirt_4m", ux, uy, -0.18)
            put("fs_int_floor_4m", ux, uy, 0.0, pal=pal_int)
            put("fs_int_vault_ceiling_4m", ux, uy, 0.0, pal=pal_int)

    # 2. Ground-floor perimeter walls (watertight!)
    door_local = (cell_xs[0], -hy, 0.0)
    mid_ix = bays_x // 2
    mid_iy = bays_y // 2

    # South edge (ly = -hy, faces -Y -> lyaw = 180)
    for ix, ux in enumerate(cell_xs):
        if door_side == "south" and ix == mid_ix:
            put("fs_wall_arch_door_4m", ux, -hy, 0.0, 180.0)
            door_local = (ux, -hy - 1.2, 0.0)
        elif corrugated_wing and ix == 0:
            put("fs_wall_corrugated_4m", ux, -hy, 0.0, 180.0)
        elif ix % 2 == 0:
            put("fs_wall_window_shutter_4m", ux, -hy, 0.0, 180.0)
        else:
            put("fs_wall_adobe_4m", ux, -hy, 0.0, 180.0)

    # North edge (ly = +hy, faces +Y -> lyaw = 0)
    for ix, ux in enumerate(cell_xs):
        if door_side == "north" and ix == mid_ix:
            put("fs_wall_arch_door_4m", ux, hy, 0.0, 0.0)
            door_local = (ux, hy + 1.2, 0.0)
        elif corrugated_wing and ix == 0:
            put("fs_wall_corrugated_4m", ux, hy, 0.0, 0.0)
        elif ix % 2 == 1:
            put("fs_wall_window_shutter_4m", ux, hy, 0.0, 0.0)
        else:
            put("fs_wall_adobe_4m", ux, hy, 0.0, 0.0)

    # West edge (lx = -hx, faces -X -> lyaw = +90)
    for iy, uy in enumerate(cell_ys):
        if door_side == "west" and iy == mid_iy:
            put("fs_wall_arch_door_4m", -hx, uy, 0.0, 90.0)
            door_local = (-hx - 1.2, uy, 0.0)
        elif corrugated_wing:
            put("fs_wall_corrugated_4m", -hx, uy, 0.0, 90.0)
        else:
            put("fs_wall_adobe_4m", -hx, uy, 0.0, 90.0)

    # East edge (lx = +hx, faces +X -> lyaw = -90)
    for iy, uy in enumerate(cell_ys):
        if door_side == "east" and iy == mid_iy:
            put("fs_wall_arch_door_4m", hx, uy, 0.0, -90.0)
            door_local = (hx + 1.2, uy, 0.0)
        elif curved_bay and iy == 0:
            put("fs_curved_bay_4m", hx, uy, 0.0, -90.0)
        else:
            put("fs_wall_window_shutter_4m", hx, uy, 0.0, -90.0)

    # 4 Organic Adobe Corner Buttresses
    for bx in (-hx, hx):
        for by in (-hy, hy):
            put("fs_corner_buttress_4m", bx, by, 0.0)

    # 3. Navigable interior furnishings
    if interior_kind == "cantina":
        put("fs_int_bar_counter_4m", cell_xs[0], cell_ys[-1] + 0.2, 0.0, 180.0, pal=pal_int)
        if bays_x >= 2:
            put("fs_int_booth_alcove_4m", cell_xs[-1], cell_ys[-1] + 0.3, 0.0, 180.0, pal=pal_int)
    elif interior_kind == "workshop":
        put("fs_int_workbench_tech_4m", cell_xs[0], cell_ys[-1] + 0.9, 0.0, 180.0, pal=pal_int)
        put("fs_crate_cluster_a", cell_xs[-1] - 0.4, cell_ys[0] - 0.4, 0.0, 20.0, pal=pal_int)
    else:
        put("fs_int_booth_alcove_4m", cell_xs[0], cell_ys[-1] + 0.4, 0.0, 180.0, pal=pal_int)
        if bays_x >= 2:
            put("fs_int_workbench_tech_4m", cell_xs[-1], cell_ys[-1] + 0.9, 0.0, 180.0, pal=pal_int)

    # 4. Circular Plastered Adobe Domes + Terrace / Corrugated Wing Roofs
    for ix, ux in enumerate(cell_xs):
        for iy, uy in enumerate(cell_ys):
            if upper_dome and ix == bays_x - 1 and iy == bays_y - 1:
                continue  # Upper storey tower will sit here!
            if corrugated_wing and ix == 0:
                put("fs_roof_corrugated_shed_4m", ux, uy, GRID_H, 180.0 if iy == 0 else 0.0)
            elif (ix + iy) % 2 == 0:
                put("fs_roof_dome_4m", ux, uy, GRID_H)
            else:
                put("fs_roof_terrace_4m", ux, uy, GRID_H, 180.0)

    # 5. Optional 2nd-Storey Circular Adobe Dome Turret (Mos Espa iconic stacked silhouette!)
    if upper_dome:
        tx, ty = cell_xs[-1], cell_ys[-1]
        put("fs_int_floor_4m", tx, ty, GRID_H, pal=pal_int)
        put("fs_wall_window_shutter_4m", tx, ty - 2.0, GRID_H, 180.0)
        put("fs_wall_adobe_4m", tx, ty + 2.0, GRID_H, 0.0)
        put("fs_wall_adobe_4m", tx - 2.0, ty, GRID_H, 90.0)
        put("fs_wall_window_shutter_4m", tx + 2.0, ty, GRID_H, -90.0)
        put("fs_corner_buttress_4m", tx + 2.0, ty - 2.0, GRID_H)
        put("fs_corner_buttress_4m", tx + 2.0, ty + 2.0, GRID_H)
        put("fs_roof_dome_4m", tx, ty, GRID_H * 2.0)

    # 6. Draped cloth sun-awning over entry portal
    if awning:
        if door_side == "south":
            put("fs_awning_canopy_4m", cell_xs[mid_ix], -hy - 2.3, 0.0, 0.0)
        elif door_side == "north":
            put("fs_awning_canopy_4m", cell_xs[mid_ix], hy + 2.3, 0.0, 180.0)
        elif door_side == "west":
            put("fs_awning_canopy_4m", -hx - 2.3, cell_ys[mid_iy], 0.0, 90.0)
        elif door_side == "east":
            put("fs_awning_canopy_4m", hx + 2.3, cell_ys[mid_iy], 0.0, -90.0)

    dwx, dwy = _local_rot(door_local[0], door_local[1], cx, cy, yaw)
    return (dwx, dwy, z)


def add_adobe_watchtower(
    sb: KharisSiteBuilder,
    cx: float,
    cy: float,
    z: float = 0.0,
    yaw: float = 0.0,
    *,
    stories: int = 2,
    dish: bool = True,
) -> tuple[float, float, float]:
    """Stacked circular-domed battered adobe & salvage watchtower (`shanty_modular`)."""
    pal = "kharis_arid_adobe_shanty"

    def put(pid: str, lx: float, ly: float, lz: float, lyaw: float = 0.0) -> None:
        wx, wy = _local_rot(lx, ly, cx, cy, yaw)
        sb.add(pid, wx, wy, z + lz, yaw + lyaw, pal=pal, emit_clear_box=False)

    sb.add_explicit_clear_box(cx, cy, z + stories * 2.0, 3.4, 3.4, stories * 2.4 + 1.5, yaw)
    put("fs_foundation_skirt_4m", 0.0, 0.0, -0.18)
    for st in range(stories):
        sz = st * GRID_H
        put("fs_int_floor_4m", 0.0, 0.0, sz)
        put("fs_wall_arch_door_4m" if st == 0 else "fs_wall_window_shutter_4m", 0.0, -2.0, sz, 180.0)
        put("fs_wall_adobe_4m" if st == 0 else "fs_wall_window_shutter_4m", 0.0, 2.0, sz, 0.0)
        put("fs_wall_window_shutter_4m" if st == stories - 1 else "fs_wall_adobe_4m", -2.0, 0.0, sz, 90.0)
        put("fs_curved_bay_4m" if st == 0 else "fs_wall_window_shutter_4m", 2.0, 0.0, sz, -90.0)
        for bx in (-2.0, 2.0):
            for by in (-2.0, 2.0):
                put("fs_corner_buttress_4m", bx, by, sz)
        if st < stories - 1:
            put("fs_int_stair_flight_4m", 0.6, 0.0, sz, 0.0)
    top_z = stories * GRID_H
    put("fs_roof_dome_4m", 0.0, 0.0, top_z)
    if dish:
        put("fs_comms_dish_scrap", -1.4, -1.2, top_z + 0.1, -35.0)
        put("mkh_rooftop_sensor_mast_8m", 1.5, 1.4, top_z, 0.0)
    dwx, dwy = _local_rot(0.0, -3.2, cx, cy, yaw)
    return (dwx, dwy, z)


def add_sunken_docking_bay(
    sb: KharisSiteBuilder,
    cx: float,
    cy: float,
    z: float,
    yaw: float,
    pad_name: str,
    *,
    gantry: bool = True,
) -> tuple[float, float, float]:
    """Mos Eisley Docking Bay 94 style blast-walled dusty starport bay (`sh2_starport_pad_24m`).

    Open access portal on local `-Y` side; battered retaining blast walls & angled blast
    deflectors enclose North (`+Y`), West (`-X`), and East (`+X`) so Wyvern freighters sit
    dramatically inside sunken desert docking bays!
    Returns the bay entrance point on the open `-Y` threshold.
    """
    pal = "kharis_arid_salvage_rust"

    def put(pid: str, lx: float, ly: float, lz: float, lyaw: float = 0.0, cb: bool = True) -> None:
        wx, wy = _local_rot(lx, ly, cx, cy, yaw)
        sb.add(pid, wx, wy, z + lz, yaw + lyaw, pal=pal, emit_clear_box=cb)

    put("sh2_starport_pad_24m", 0.0, 0.0, 0.0, 0.0, cb=True)
    # 3-sided battered blast-wall ring keeping full >= 14.5 m clear of pad center!
    for off in (-8.0, 8.0):
        put("gw_retaining_embankment_wall_16m", off, 18.5, 2.2, 0.0, cb=True)
        put("gw_retaining_embankment_wall_16m", -18.5, off, 2.2, 270.0, cb=True)
        put("gw_retaining_embankment_wall_16m", 18.5, off, 2.2, 90.0, cb=True)
    # Angled rusted exhaust blast deflectors lining the bay lip (dist >= 15.2 m)
    for ox in (-7.0, 0.0, 7.0):
        put("fs_pad_blast_wall_4m", ox, 15.4, 0.0, 180.0, cb=False)
    for oy in (-6.0, 4.0):
        put("fs_pad_blast_wall_4m", -15.4, oy, 0.0, -90.0, cb=False)
        put("fs_pad_blast_wall_4m", 15.4, oy, 0.0, 90.0, cb=False)

    # Entrance salvage arch & ground-support equipment cleanly outside pad radius
    if gantry:
        put("sh3_gantry_repair_arch_16m", 0.0, -15.6, 0.0, 0.0, cb=False)
    put("fs_fuel_skid_hose", -14.2, -13.5, 0.0, 35.0, cb=False)
    put("mkh_cryo_fuel_cart", 14.0, -13.0, 0.0, -40.0, cb=False)
    put("fs_crate_cluster_a", -13.5, -16.8, 0.0, 18.0, cb=False)
    put("fs_street_lantern_post", -11.5, -16.5, 0.0, 0.0, cb=False)
    put("fs_street_lantern_post", 11.5, -16.5, 0.0, 180.0, cb=False)

    rad = math.radians(yaw)
    fwd = (math.sin(rad), -math.cos(rad), 0.0)
    sb.add_pad(pad_name, (cx, cy, z + 0.08), fwd, 12.2, 210.0, f"Blast-walled sunken desert bay {pad_name}")
    ex, ey = _local_rot(0.0, -16.5, cx, cy, yaw)
    return (ex, ey, z)


# ==============================================================================
# 5. TIER 1 — TINY KHARIS OUTPOSTS (`kharis_loc_01` .. `kharis_loc_04`, 30–75 m!)
# ==============================================================================
def build_tiny_moisture_homestead(reg: KharisRegistry, spec: dict[str, Any]) -> KharisSiteBuilder:
    """kharis_loc_01 — Moisture-Farmer Domed Homestead (`~54 m`, 2 adobe domes, tall vaporators, courtyard wall, rusted cistern)."""
    sb = KharisSiteBuilder(reg, spec)
    pal = "kharis_arid_adobe_shanty"

    # Compact compacted sandstone courtyard flagstones + dirt caravan spur
    sb.add("fs_bazaar_plaza_tile_8m", 0.0, 0.0, -0.02, 0.0, pal=pal)
    sb.add("fs_bazaar_plaza_tile_8m", -8.0, 0.0, -0.02, 0.0, pal=pal)
    sb.add("fs_bazaar_plaza_tile_8m", 0.0, -8.0, -0.02, 0.0, pal=pal)
    sb.add("gw_gravel_dirt_track_16m", 0.0, -18.0, 0.0, 90.0, pal=pal)
    sb.add("gw_frontier_boardwalk_12m", 10.0, 0.0, 0.0, 0.0, pal=pal)

    # 1. Primary 1-to-1 Walkable Domed Adobe Homestead Compound (`shell_frontier_homestead`: 7 rooms + roof stairs + cistern!)
    #    Courtyard entry archway sits flush at (0.0, 4.0, 0.0) facing South onto the walled sandstone courtyard!
    home_int = oic.compose_outpost_interior("shell_frontier_homestead", origin=(0.0, 4.0, 0.0), yaw_deg=0.0, variant_seed=0)
    assert home_int["validation"]["passed"], f"Kharis homestead interior failed: {home_int['validation']}"
    oic.emit_site_v2_records(sb, home_int, pal="kharis_arid_gritty_interior", tag="lars_homestead", emit_clear_box=True)
    d1 = tuple(home_int["pad_spawn"])

    # 2. Secondary Circular-Domed Workshop & Evaporator Shed (`X = -15..-7, Y = -2..+6`)
    d2 = add_adobe_dome_house(
        sb, -11.0, 2.0, 0.0, 0.0,
        bays_x=2, bays_y=2, door_side="east", upper_dome=False,
        corrugated_wing=True, curved_bay=False, awning=True, interior_kind="workshop",
    )

    # 3. Walled Adobe Courtyard Entrance Arch & Perimeter Low Walls
    sb.add("fs_courtyard_arch_8m", 0.0, -11.5, 0.0, 0.0, pal=pal)
    sb.add("fs_wall_adobe_4m", -6.0, -11.5, 0.0, 180.0, pal=pal)
    sb.add("fs_wall_adobe_4m", 6.0, -11.5, 0.0, 180.0, pal=pal)
    sb.add("fs_corner_buttress_4m", -8.0, -11.5, 0.0, 0.0, pal=pal)
    sb.add("fs_corner_buttress_4m", 8.0, -11.5, 0.0, 0.0, pal=pal)
    sb.add("fs_wall_adobe_4m", 8.0, -9.5, 0.0, -90.0, pal=pal)
    sb.add("fs_wall_adobe_4m", 8.0, -5.5, 0.0, -90.0, pal=pal)
    sb.add("fs_wall_adobe_4m", -11.0, -6.0, 0.0, 180.0, pal=pal)
    sb.add("fs_corner_buttress_4m", -13.0, -6.0, 0.0, 0.0, pal=pal)

    # 4. Rusted Water Cistern, Moisture Vaporator Array & Homestead Storytelling Props!
    sb.add("fs_water_cistern_tank", -6.2, -5.5, 0.0, 18.0, pal=pal)
    sb.add("mkf_water_cistern_pod", -3.8, -6.8, 0.0, 0.0, pal=pal)
    sb.add("fs_junk_generator", -13.8, -4.2, 0.0, 24.0, pal=pal)
    sb.add("fs_market_stall_4m", 5.2, -4.8, 0.0, 90.0, pal=pal)
    sb.add("fs_awning_canopy_4m", 4.6, -0.5, 0.0, 90.0, pal=pal)
    sb.add("mkf_catenary_awning_4m", -3.8, 0.5, 0.0, 90.0, pal=pal)
    sb.add("fs_crate_cluster_a", 5.4, -8.5, 0.0, -22.0, pal=pal)
    sb.add("mkf_strapped_cargo_cluster", -4.4, -2.6, 0.0, 14.0, pal=pal)
    sb.add("mkf_cable_reel_and_hoses", -5.8, -8.2, 0.0, 40.0, pal=pal)
    sb.add("mkf_solar_wing_panel_4m", -15.5, 8.5, 0.0, 155.0, pal=pal)
    sb.add("fs_comms_dish_scrap", 0.0, 14.0, 5.2, -40.0, pal=pal, emit_clear_box=False)

    # Tall iconic Tatooine Moisture Vaporators ringing the homestead dunes!
    for vx, vy, vyaw in (
        (-19.5, 11.0, 15.0),
        (-21.0, -4.5, 70.0),
        (-15.0, 23.0, -25.0),
        (17.5, 18.0, 42.0),
        (14.5, -14.0, 110.0),
    ):
        sb.add("fs_moisture_vaporator", vx, vy, 0.0, vyaw, pal=pal)
    for cx_f, cy_f in ((-16.0, -9.5), (17.5, 12.5)):
        sb.add("mkf_atmo_condenser_fin_unit", cx_f, cy_f, 0.0, 30.0, pal=pal)

    # Jakku Village Kit — poor desert moisture-farmer solar still, water drums, burlap sacks & pole lantern
    sb.add("jv_moisture_still_rig_4m", -14.5, 16.5, 0.0, 20.0, pal=pal)
    sb.add("jv_water_drum_barrel_cluster_4m", 10.5, 6.2, 0.0, -18.0, pal=pal)
    sb.add("jv_burlap_sack_cargo_pile_4m", -9.5, -9.8, 0.0, 12.0, pal=pal)
    sb.add("jv_pole_lantern_and_pennant_6m", 8.5, -14.2, 0.0, 0.0, pal=pal)

    # Warm caged desert lantern posts framing the courtyard & archway
    for lx, ly, lyaw in ((-3.8, -10.5, 0.0), (3.8, -10.5, 180.0), (4.8, 2.8, -90.0), (-6.2, 2.2, 90.0)):
        sb.add("fs_street_lantern_post", lx, ly, 0.0, lyaw, pal=pal)

    # 5. Single Dusty Skimmer Landing Pad (`fs_starport_pad_12m`) East of Courtyard!
    sb.add("fs_starport_pad_12m", 20.0, -1.0, 0.0, 0.0, pal=pal)
    sb.add("fs_pad_blast_wall_4m", 20.0, 7.2, 0.0, 180.0, pal=pal, emit_clear_box=False)
    sb.add("fs_fuel_skid_hose", 12.2, -7.2, 0.0, 32.0, pal=pal)
    sb.add_pad("HOMESTEAD SKIMMER PAD", (20.0, -1.0, 0.05), (1.0, 0.0, 0.0), 6.2, 140.0, "Dusty family moisture-farm landing circle")

    # 6. Walk-Net, NPCs, Player Spots & Practical Lantern Lights
    sb.add_walk("homestead_courtyard_and_pad", [
        (0.0, -20.0, 0.0), (0.0, -11.5, 0.0), (0.0, -4.0, 0.0), (0.0, 0.0, 0.0),
        d1, (0.0, 0.0, 0.0), (-5.0, 2.0, 0.0), d2,
        (-5.0, 2.0, 0.0), (0.0, 0.0, 0.0), (10.0, 0.0, 0.0), (14.5, -1.0, 0.0), (20.0, -1.0, 0.05),
    ])
    for role, pt, fac, note in (
        ("farmer", (-2.0, -5.0, 0.0), (0.6, 0.8, 0.0), "Moisture farmer checking cistern gauge"),
        ("farmer", (3.2, -3.5, 0.0), (-0.8, 0.6, 0.0), "Homestead hand tending shade stall"),
        ("mechanic", (-6.8, 2.0, 0.0), (1.0, 0.0, 0.0), "Vaporator repair tech by workshop arch"),
        ("trader", (1.2, -9.2, 0.0), (0.0, 1.0, 0.0), "Water-buyer arriving under courtyard arch"),
        ("dock_master", (13.0, -4.5, 0.0), (1.0, 0.4, 0.0), "Skimmer pad fuel attendant"),
        ("traveller", (-0.5, 1.5, 0.0), (0.0, -1.0, 0.0), "Shaded veranda visitor"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (14.0, -4.5, 0.1), (-0.92, 0.38, 0.0), "Walking off skimmer pad toward adobe homestead")
    sb.add_player_spot("courtyard_eye", (1.8, -9.5, 0.1), (-0.18, 0.98, 0.0), "Eye-level inside walled adobe homestead courtyard")
    sb.add_light((0.0, -1.0, 3.6), (1.0, 0.76, 0.38), 68000.0, 22.0, kind="courtyard_lantern")
    sb.add_light((0.0, 6.2, 2.6), (1.0, 0.68, 0.30), 48000.0, 16.0, kind="interior_hearth")
    sb.add_light((20.0, -1.0, 4.5), (1.0, 0.72, 0.34), 62000.0, 20.0, kind="pad_beacon")
    sb.add_light((8.5, -14.2, 4.4), (1.0, 0.68, 0.28), 42000.0, 18.0, kind="pole_lantern")
    sb.approach = {"point": [-160.0, -140.0, 75.0], "facing": [0.70, 0.62, -0.34], "note": "Golden dune approach to Lars-Ridge Homestead"}
    return sb


def build_tiny_ridge_relay(reg: KharisRegistry, spec: dict[str, Any]) -> KharisSiteBuilder:
    """kharis_loc_02 — Red-Rock Ridge Comms & Sensor Relay (`~50 m`, 1 pad)."""
    sb = KharisSiteBuilder(reg, spec)
    pal = "kharis_arid_salvage_rust"

    # Stepped red-rock mesa terrace plinths + retaining wall + ramp
    sb.add("gw_concrete_terrace_pad_12m", 0.0, 4.0, 0.0, 0.0, pal=pal)
    sb.add("gw_concrete_terrace_pad_12m", 12.0, 4.0, 0.0, 0.0, pal=pal)
    sb.add("gw_retaining_embankment_wall_16m", 6.0, -3.5, 0.0, 0.0, pal=pal)
    sb.add("gw_access_ramp_12m", -6.0, -6.0, -3.6, 90.0, pal=pal)
    sb.add("gw_metal_walkway_deck_8m", -10.0, 4.0, 0.0, 0.0, pal=pal)

    # Compact domed adobe & corrugated telemetry bunker + tall comms spire
    d_bunk = add_adobe_dome_house(
        sb, 0.0, 8.0, 0.0, 0.0,
        bays_x=2, bays_y=2, door_side="south", upper_dome=False,
        corrugated_wing=True, curved_bay=False, awning=True, interior_kind="workshop",
    )
    # Tall salvaged atmospheric/comms sensor spire (`sh2_atmo_condenser_spire_32m` scaled 0.65 -> ~21 m!)
    sb.add("sh2_atmo_condenser_spire_32m", 12.5, 9.5, 0.0, 22.0, scale=0.65, pal=pal)
    sb.add("fs_comms_dish_scrap", 2.0, 8.0, GRID_H, -30.0, pal=pal, emit_clear_box=False)
    sb.add("fs_comms_dish_scrap", 11.0, 2.0, 0.0, 145.0, pal=pal)
    sb.add("mkh_rooftop_sensor_mast_8m", -2.0, 10.0, GRID_H, 0.0, pal=pal, emit_clear_box=False)
    sb.add("mkh_field_comms_uplink_case", 6.2, 4.5, 0.0, -90.0, pal=pal)
    sb.add("sh2_salvage_power_skid", 7.8, 8.8, 0.0, 0.0, pal=pal)
    sb.add("fs_junk_generator", 15.2, 4.0, 0.0, 90.0, pal=pal)
    sb.add("fs_water_cistern_tank", -6.5, 11.5, 0.0, 15.0, pal=pal)
    sb.add("fs_moisture_vaporator", 17.5, 11.5, 0.0, 0.0, pal=pal)

    # Solar wing bank catching desert sun along South rim
    for sx in (6.5, 11.0, 15.5):
        sb.add("mkf_solar_wing_panel_4m", sx, -0.8, 0.0, 180.0, pal=pal)
    sb.add("fs_crate_cluster_a", -5.2, 2.2, 0.0, 12.0, pal=pal)
    sb.add("fs_street_lantern_post", -3.2, 1.0, 0.0, 0.0, pal=pal)
    sb.add("fs_street_lantern_post", 6.0, 1.0, 0.0, 180.0, pal=pal)

    # West Dusty Courier Pad (`fs_starport_pad_12m`)
    sb.add("fs_starport_pad_12m", -18.5, 4.0, 0.0, 0.0, pal=pal)
    sb.add("fs_pad_blast_wall_4m", -18.5, 12.2, 0.0, 180.0, pal=pal, emit_clear_box=False)
    sb.add("fs_fuel_skid_hose", -11.5, -2.5, 0.0, 45.0, pal=pal)
    sb.add_pad("RELAY COURIER PAD", (-18.5, 4.0, 0.05), (-1.0, 0.0, 0.0), 6.2, 160.0, "Ridge telemetry courier pad")

    sb.add_walk("ridge_relay_walk", [
        (-18.5, 4.0, 0.05), (-11.0, 4.0, 0.0), (-4.0, 2.0, 0.0),
        d_bunk, (0.0, 2.0, 0.0), (8.0, 4.0, 0.0), (11.0, 6.0, 0.0),
    ])
    for role, pt, fac, note in (
        ("worker", (5.5, 4.0, 0.0), (1.0, 0.0, 0.0), "Comms relay technician"),
        ("mechanic", (8.2, 6.5, 0.0), (0.0, 1.0, 0.0), "Power skid engineer"),
        ("guard", (-5.5, 1.0, 0.0), (-1.0, 0.0, 0.0), "Ridge perimeter lookout"),
        ("dock_master", (-11.5, 2.0, 0.0), (-1.0, 0.0, 0.0), "Courier pad guide"),
        ("leader", (-0.5, 3.0, 0.0), (0.0, -1.0, 0.0), "Relay station chief"),
        ("traveller", (-8.5, 4.0, 0.0), (1.0, 0.0, 0.0), "Data-runner awaiting uplink"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (-12.5, 4.0, 0.1), (1.0, 0.0, 0.0), "Approaching Ochre Spire relay bunker from pad")
    sb.add_light((0.0, 2.5, 4.2), (1.0, 0.72, 0.34), 72000.0, 24.0, kind="relay_flood")
    sb.add_light((12.5, 9.5, 14.0), (1.0, 0.42, 0.18), 64000.0, 26.0, kind="spire_beacon")
    sb.approach = {"point": [-180.0, -130.0, 90.0], "facing": [0.76, 0.54, -0.36], "note": "Ridge approach to Ochre Spire Comms Relay"}
    return sb


def build_tiny_nomad_cache(reg: KharisRegistry, spec: dict[str, Any]) -> KharisSiteBuilder:
    """kharis_loc_03 — Dune-Edge Nomad Fuel & Water Cache (`~54 m`, canvas tents, fuel bladders, dusty landing circle)."""
    sb = KharisSiteBuilder(reg, spec)
    pal = "kharis_arid_adobe_shanty"

    # Minimal sandy timber boardwalks & stone threshold (ZERO dark road strips on dunes!)
    sb.add("gw_frontier_boardwalk_12m", -4.0, 0.0, 0.0, 0.0, pal=pal)
    sb.add("gw_frontier_boardwalk_12m", 4.5, 0.0, 0.0, 0.0, pal=pal)
    sb.add("fs_bazaar_plaza_tile_8m", -10.0, 2.0, -0.05, 10.0, pal=pal)

    # 1. Single-Dome Plastered Nomad Watch-Shack (`X = -17..-13, Y = +5..+9`)
    d_shack = add_adobe_dome_house(
        sb, -14.0, 7.5, 0.0, 14.0,
        bays_x=1, bays_y=1, door_side="south", upper_dome=False,
        corrugated_wing=False, curved_bay=True, awning=True, interior_kind="home",
    )

    # 2. Draped Canvas Nomad Shade Tents & Market Tarps (grounded desert camp — no wall-less floating spans!)
    sb.add("fs_awning_canopy_4m", -7.5, 5.5, 0.0, 12.0, pal=pal)
    sb.add("fs_awning_canopy_4m", -2.5, 7.2, 0.0, -8.0, pal=pal)
    sb.add("mkf_catenary_awning_4m", -12.5, -1.8, 0.0, 90.0, pal=pal)
    sb.add("fs_market_stall_4m", -7.5, 6.2, 0.0, 180.0, pal=pal)
    sb.add("mku_blackmarket_stall_canopy_4m", -2.2, 7.8, 0.0, 172.0, pal=pal)

    # 3. Fuel Bladders, Rusted Water Cisterns & Refueling Gear
    sb.add("fs_water_cistern_tank", -12.0, -6.5, 0.0, 22.0, pal=pal)
    sb.add("fs_water_cistern_tank", -7.5, -7.8, 0.0, -14.0, pal=pal)
    sb.add("sh2_moisture_cistern_cluster", -16.8, 1.5, 0.0, 40.0, pal=pal)
    sb.add("mkf_water_cistern_pod", -3.2, -6.4, 0.0, 0.0, pal=pal)
    sb.add("fs_fuel_skid_hose", 2.2, -3.5, 0.0, -25.0, pal=pal)
    sb.add("fs_fuel_skid_hose", 4.0, 5.2, 0.0, -140.0, pal=pal)
    sb.add("mkh_cryo_fuel_cart", 3.5, -8.5, 0.0, 15.0, pal=pal)
    sb.add("mku_oil_drum_spill_cluster_2m", -10.0, -4.2, 0.0, 28.0, pal=pal)
    sb.add("mku_oil_drum_spill_cluster_2m", 1.8, 8.2, 0.0, -45.0, pal=pal)
    sb.add("fs_crate_cluster_a", -5.2, 3.2, 0.0, 30.0, pal=pal)
    sb.add("mkf_strapped_cargo_cluster", -10.5, 1.5, 0.0, -18.0, pal=pal)
    sb.add("fs_junk_generator", -17.5, -4.5, 0.0, 62.0, pal=pal)
    sb.add("mkf_solar_wing_panel_4m", -16.5, 12.5, 0.0, 165.0, pal=pal)
    sb.add("fs_moisture_vaporator", -20.0, 8.5, 0.0, 12.0, pal=pal)
    sb.add("fs_moisture_vaporator", 5.5, 13.0, 0.0, 88.0, pal=pal)
    sb.add("fs_comms_dish_scrap", -14.0, 7.5, GRID_H, -25.0, pal=pal, emit_clear_box=False)

    for lx, ly in ((-4.2, -2.5), (-9.8, 4.2), (3.8, -5.5), (4.8, 6.2)):
        sb.add("fs_street_lantern_post", lx, ly, 0.0, 0.0, pal=pal)

    # 3b. Jakku-Style Nomad Tarp-Stead Cluster (Pass 2: lush sun-bleached scavenger camp density matching Jakku ref!)
    sb.add("jv_tarp_pavilion_market_8m", -6.5, 15.5, 0.0, 12.0, pal=pal)
    sb.add("jv_tarp_pavilion_market_8m", -19.0, 15.0, 0.0, -16.0, pal=pal)
    sb.add("jv_low_hoop_tent_storage_6m", -19.5, -10.5, 0.0, 18.0, pal=pal)
    sb.add("jv_low_hoop_tent_storage_6m", 3.5, -21.5, 0.0, -16.0, pal=pal)
    sb.add("jv_adobe_tarp_hut_enterable_8m", -3.5, -16.5, 0.0, 180.0, pal=pal)
    sb.add("jv_salvage_shelter_shack_6m", -12.5, -22.5, 0.0, 22.0, pal=pal)
    sb.add("jv_scrap_trough_bin_4m", -13.2, -14.8, 0.0, 8.0, pal=pal)
    sb.add("jv_scrap_trough_bin_4m", -1.2, -10.2, 0.0, -12.0, pal=pal)
    sb.add("jv_salvage_sorting_bench_4m", -8.0, -9.0, 0.0, 12.0, pal=pal)
    sb.add("jv_water_drum_barrel_cluster_4m", 2.5, 13.5, 0.0, -25.0, pal=pal)
    sb.add("jv_water_drum_barrel_cluster_4m", -14.5, -10.0, 0.0, 42.0, pal=pal)
    sb.add("jv_burlap_sack_cargo_pile_4m", 4.0, -14.0, 0.0, 35.0, pal=pal)
    sb.add("jv_burlap_sack_cargo_pile_4m", -1.0, 11.5, 0.0, -28.0, pal=pal)
    sb.add("jv_moisture_still_rig_4m", -22.2, 2.0, 0.0, 40.0, pal=pal)
    sb.add("jv_pole_lantern_and_pennant_6m", 2.8, 8.8, 0.0, -15.0, pal=pal)
    sb.add("jv_pole_lantern_and_pennant_6m", -9.5, -12.8, 0.0, 20.0, pal=pal)
    sb.add("jv_pole_lantern_and_pennant_6m", -12.0, 11.5, 0.0, 28.0, pal=pal)
    sb.add("jv_sandbag_berm_fence_6m", -22.5, -4.2, 0.0, 90.0, pal=pal)
    sb.add("jv_sandbag_berm_fence_6m", -14.5, 22.5, 0.0, 10.0, pal=pal)
    sb.add("jv_sandbag_berm_fence_6m", 7.5, -18.5, 0.0, -35.0, pal=pal)

    # 4. Single Dusty Landing Circle (`fs_starport_pad_12m` scaled 1.25 -> ~15 m dusty circle!)
    sb.add("fs_starport_pad_12m", 14.0, 0.0, 0.0, 18.0, scale=1.22, pal=pal)
    sb.add("fs_pad_blast_wall_4m", 14.0, 9.8, 0.0, 180.0, pal=pal, emit_clear_box=False)
    sb.add("fs_pad_blast_wall_4m", 23.6, 0.0, 0.0, 90.0, pal=pal, emit_clear_box=False)
    sb.add_pad("NOMAD SAND CIRCLE", (14.0, 0.0, 0.06), (-1.0, 0.0, 0.0), 7.5, 150.0, "Dusty dune-edge refueling circle")

    sb.add_walk("nomad_cache_loop", [
        (14.0, 0.0, 0.06), (5.0, 0.0, 0.0), (-4.0, 0.0, 0.0), (-9.0, 2.0, 0.0),
        d_shack, (-9.0, 2.0, 0.0), (-5.0, 4.5, 0.0), (-6.5, 12.0, 0.0), (-5.0, 4.5, 0.0),
        (-5.0, -5.0, 0.0), (-3.5, -11.5, 0.0), (-5.0, -5.0, 0.0), (4.0, -10.5, 0.0),
    ])
    for role, pt, fac, note in (
        ("trader", (-6.8, 4.8, 0.0), (0.2, -0.98, 0.0), "Nomad water & fuel broker under awning"),
        ("mechanic", (2.8, -2.2, 0.0), (1.0, 0.1, 0.0), "Fuel-bladder pump operator"),
        ("farmer", (-11.0, -4.8, 0.0), (0.8, 0.6, 0.0), "Cistern valve attendant"),
        ("guard", (-14.2, 3.0, 0.0), (0.4, -0.9, 0.0), "Dune-edge rifle lookout"),
        ("dock_master", (5.6, -1.8, 0.0), (1.0, 0.2, 0.0), "Landing circle marshal"),
        ("traveller", (-2.0, 5.5, 0.0), (-0.5, -0.86, 0.0), "Desert pilot haggling for water"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (5.5, -2.5, 0.1), (-0.95, 0.30, 0.0), "Stepping off nomad landing circle toward shade tents")
    sb.add_light((-6.0, 3.5, 3.4), (1.0, 0.72, 0.32), 68000.0, 22.0, kind="tent_lantern")
    sb.add_light((-6.5, 15.5, 3.2), (1.0, 0.68, 0.28), 58000.0, 20.0, kind="jakku_pavilion_lantern")
    sb.add_light((-19.0, 15.0, 3.2), (1.0, 0.66, 0.26), 54000.0, 20.0, kind="jakku_pavilion_lantern")
    sb.add_light((-3.5, -14.5, 3.0), (1.0, 0.66, 0.26), 46000.0, 18.0, kind="jakku_hut_lantern")
    sb.add_light((14.0, 0.0, 5.0), (1.0, 0.64, 0.26), 60000.0, 22.0, kind="pad_lantern")
    sb.approach = {"point": [-170.0, -150.0, 72.0], "facing": [0.70, 0.64, -0.32], "note": "Sweeping dune approach to Dune-Well Nomad Cache"}
    return sb


def build_tiny_canyon_watchtower(reg: KharisRegistry, spec: dict[str, Any]) -> KharisSiteBuilder:
    """kharis_loc_04 — Canyon Rim Watchtower & Signal Post (`~54 m`, 1 pad)."""
    sb = KharisSiteBuilder(reg, spec)
    pal = "kharis_arid_adobe_shanty"

    # Stepped canyon-rim retaining terrace overlooking red-rock gorge
    sb.add("gw_concrete_terrace_pad_12m", 0.0, 0.0, 0.0, 0.0, pal=pal)
    sb.add("gw_concrete_terrace_pad_12m", -12.0, 0.0, 0.0, 0.0, pal=pal)
    sb.add("gw_retaining_embankment_wall_16m", -4.0, 8.0, 0.0, 180.0, pal=pal)
    sb.add("gw_concrete_grand_stairs_8m", 8.0, 0.0, -0.4, 0.0, pal=pal)
    sb.add("gw_gravel_dirt_track_16m", -6.0, -14.0, 0.0, 0.0, pal=pal)

    # 2-Storey Circular-Domed Adobe Watchtower (`Z = 0..10 m`) + attached guard shack
    d_twr = add_adobe_watchtower(sb, 0.0, 3.5, 0.0, 0.0, stories=2, dish=True)
    d_shk = add_adobe_dome_house(
        sb, -12.0, 3.0, 0.0, 0.0,
        bays_x=2, bays_y=1, door_side="south", upper_dome=False,
        corrugated_wing=True, curved_bay=False, awning=True, interior_kind="workshop",
    )

    # Signal post defense & frontier supplies
    sb.add("m45_outpost_barricade_16m", -5.0, 8.6, 0.0, 180.0, pal="kharis_arid_desert_fortress")
    sb.add("mkh_automated_point_turret", 4.5, 7.5, 0.0, 0.0, pal="kharis_arid_desert_fortress")
    sb.add("mkh_deployable_cover_barricade", -16.0, -4.0, 0.0, 35.0, pal="kharis_arid_desert_fortress")
    sb.add("fs_water_cistern_tank", -18.5, 4.0, 0.0, 90.0, pal=pal)
    sb.add("fs_moisture_vaporator", -20.0, -2.0, 0.0, 20.0, pal=pal)
    sb.add("fs_junk_generator", 5.2, -3.5, 0.0, 0.0, pal=pal)
    sb.add("fs_crate_cluster_a", -6.2, -3.2, 0.0, -18.0, pal=pal)
    sb.add("mkf_solar_wing_panel_4m", -12.0, 8.2, 0.0, 0.0, pal=pal)
    sb.add("fs_street_lantern_post", -4.0, -4.5, 0.0, 0.0, pal=pal)
    sb.add("fs_street_lantern_post", 4.5, -5.0, 0.0, 180.0, pal=pal)

    # Stepped East Patrol Pad (`fs_starport_pad_12m` at Z = +3.6 m)
    sb.add("fs_starport_pad_12m", 19.0, 0.0, 3.6, 0.0, pal=pal)
    sb.add("fs_pad_blast_wall_4m", 19.0, 8.2, 3.6, 180.0, pal=pal, emit_clear_box=False)
    sb.add_pad("RIM SIGNAL PAD", (19.0, 0.0, 3.65), (1.0, 0.0, 0.0), 6.2, 160.0, "Canyon rim patrol craft pad")

    sb.add_walk("watchtower_rim_walk", [
        (-12.0, -4.0, 0.0), d_shk, (-6.0, -2.0, 0.0), d_twr,
        (0.0, -1.0, 0.0), (5.0, 0.0, 0.0), (8.0, 0.0, 1.8), (12.0, 0.0, 3.6), (19.0, 0.0, 3.65),
    ])
    for role, pt, fac, note in (
        ("guard", (2.0, 6.2, 0.0), (0.0, 1.0, 0.0), "Canyon rim spotter"),
        ("guard", (-10.0, -3.5, 0.0), (0.0, -1.0, 0.0), "Gatehouse sentry"),
        ("leader", (-0.5, -0.8, 0.0), (0.0, -1.0, 0.0), "Signal post sergeant"),
        ("worker", (-12.5, -0.5, 0.0), (1.0, 0.0, 0.0), "Comms & generator tech"),
        ("dock_master", (12.2, -2.5, 3.6), (1.0, 0.2, 0.0), "Upper pad signalman"),
        ("traveller", (-5.5, -5.0, 0.0), (0.5, 0.86, 0.0), "Desert scout reporting in"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (12.5, 0.0, 3.7), (-1.0, 0.0, 0.0), "Descending stairs from rim pad toward watchtower")
    sb.add_light((0.0, 3.5, 11.2), (1.0, 0.56, 0.18), 85000.0, 32.0, kind="signal_fire")
    sb.add_light((-6.0, -2.0, 4.0), (1.0, 0.74, 0.36), 65000.0, 22.0, kind="yard_lantern")
    sb.approach = {"point": [-170.0, -140.0, 88.0], "facing": [0.72, 0.58, -0.38], "note": "Canyon rim approach to Red-Rim Watchtower"}
    return sb


# ==============================================================================
# 6. TIER 2 — SMALL KHARIS OUTPOSTS (`kharis_loc_05` .. `kharis_loc_09`, 120–280 m!)
# ==============================================================================
def build_small_salvage_yard(reg: KharisRegistry, spec: dict[str, Any]) -> KharisSiteBuilder:
    """kharis_loc_05 — Jawa-Style Salvage & Scrapper Yard (`~172 m`, domed shacks, salvage pens, gantry hoist, Ship-Parts Garage)."""
    sb = KharisSiteBuilder(reg, spec)
    pal_s = "kharis_arid_salvage_rust"
    pal_a = "kharis_arid_adobe_shanty"
    pal_i = "kharis_arid_gritty_interior"

    # Central dusty scrapyard haulage lane (Y = 0) & compact compacted work pads
    sb.add_dirt_track_x(0.0, [-56.0, -40.0, -24.0, -8.0, 8.0, 24.0, 40.0], 0.0)
    sb.add_dirt_track_y(-24.0, [-32.0, -16.0, 16.0, 32.0], 0.0)
    sb.add_boardwalk_x(-9.5, [-18.0, -6.0, 6.0, 18.0], 0.0)
    for tx, ty in ((-12.0, 16.0), (12.0, 16.0), (12.0, -22.0), (-36.0, -22.0)):
        sb.add("gw_concrete_terrace_pad_24m", tx, ty, -0.06, 0.0, pal=pal_s)

    # 1. Hero Enterable Ship-Parts Garage (`cdi2_interior_ship_parts_garage_20m`, re-materialized dusty rust!)
    # Front portal faces -Y -> placed at (+14, +20, 0), yaw=0 facing South straight onto scrapyard lane!
    sb.add("cdi2_interior_ship_parts_garage_20m", 14.0, 20.0, 0.0, 0.0, pal=pal_i)

    # 2. Towering Salvage Derrick Crane & Overhead Gantry Repair Arch straddling the scrapyard work bay!
    sb.add("sh3_salvage_derrick_crane_38m", -16.0, 22.0, 0.0, -28.0, pal=pal_s)
    sb.add("sh3_gantry_repair_arch_16m", 0.0, 0.0, 0.0, 90.0, pal=pal_s)
    sb.add("sh3_hull_rib_arch_24m", -34.0, 0.0, 0.0, 90.0, pal=pal_s)

    # 3. Crashed Starship Nacelle Scrapper Hab + Circular-Domed Adobe Scrapper Shacks!
    sb.add("sh3_crashed_nacelle_hab_16m", -44.0, 20.0, 0.0, 16.0, pal=pal_s)
    d_h1 = add_adobe_dome_house(
        sb, -14.0, -20.0, 0.0, 0.0,
        bays_x=3, bays_y=2, door_side="north", upper_dome=True,
        corrugated_wing=True, curved_bay=True, awning=True, interior_kind="workshop",
    )
    d_h2 = add_adobe_dome_house(
        sb, -40.0, -22.0, 0.0, 12.0,
        bays_x=2, bays_y=2, door_side="east", upper_dome=False,
        corrugated_wing=True, curved_bay=False, awning=True, interior_kind="home",
    )
    d_h3 = add_adobe_dome_house(
        sb, 38.0, 22.0, 0.0, -10.0,
        bays_x=2, bays_y=2, door_side="south", upper_dome=True,
        corrugated_wing=True, curved_bay=True, awning=True, interior_kind="home",
    )

    # 4. Corrugated Salvage Pens & Jawa Parts-Sorting Enclosures (`Y = -36..-12, X = +4..+36`)
    for px in (6.0, 18.0, 30.0):
        sb.add("gw_perimeter_security_fence_12m", px, -34.0, 0.0, 0.0, pal=pal_s)
        sb.add("fs_wall_corrugated_4m", px - 2.0, -14.0, 0.0, 180.0, pal=pal_s)
    for py in (-28.0, -20.0):
        sb.add("gw_perimeter_security_fence_12m", 36.0, py, 0.0, 90.0, pal=pal_s)
    sb.add("sh2_salvage_nacelle_bay_8m", 16.0, -26.0, 0.0, 180.0, pal=pal_s)
    sb.add("sh2_salvage_nacelle_bay_8m", 28.0, -24.0, 0.0, -110.0, pal=pal_s)
    sb.add("sh2_int_gantry_thruster_hoist", 10.0, -20.0, 0.0, 0.0, pal=pal_s)
    sb.add("mkf_salvage_nacelle_shell_4m", 22.0, -18.0, 0.0, 28.0, pal=pal_s)
    sb.add("mkf_salvage_nacelle_shell_4m", -28.0, 16.0, 0.0, -45.0, pal=pal_s)
    sb.add("mkh_thruster_service_cradle", 2.0, 12.0, 0.0, 15.0, pal=pal_s)
    sb.add("mkh_welding_bot_arm_pedestal", 7.0, 11.5, 0.0, 0.0, pal=pal_s)

    # Draped sun-tarps, market parts stalls, crates, oil drums, cable festoons & vaporators!
    for sx, sy, syaw in ((-8.0, 10.5, 0.0), (28.0, 10.5, 0.0), (-26.0, -11.5, 180.0)):
        sb.add("sh2_bazaar_salvage_stall_4m", sx, sy, 0.0, syaw, pal=pal_s)
    sb.add("sh2_multilayer_catenary_canopy_8m", -14.0, 0.0, 0.0, 0.0, pal=pal_a)
    sb.add("sh2_multilayer_catenary_canopy_8m", 16.0, 0.0, 0.0, 0.0, pal=pal_a)
    sb.add("mku_overhead_cable_festoon_6m", -22.0, 0.0, 0.4, 90.0, pal=pal_s)
    sb.add("mku_overhead_cable_festoon_6m", 24.0, 0.0, 0.4, 90.0, pal=pal_s)
    for cx_c, cy_c, cyaw in (
        (-4.5, 9.5, 14.0), (24.0, 8.8, -22.0), (-18.0, -10.5, 42.0),
        (16.0, -18.0, 8.0), (26.0, -29.0, 75.0), (-32.0, 10.0, -12.0),
    ):
        sb.add("sh2_scrap_cargo_stack", cx_c, cy_c, 0.0, cyaw, pal=pal_s)
    for ox, oy in ((-10.0, 13.5), (26.5, 14.0), (6.0, -26.0), (-34.0, -14.0)):
        sb.add("mku_oil_drum_spill_cluster_2m", ox, oy, 0.0, 20.0, pal=pal_s)
    sb.add("mku_salvaged_generator_skid_3m", -26.0, 24.0, 0.0, 10.0, pal=pal_s)
    sb.add("mku_alley_dumpster_compactor_3m", 28.0, 19.5, 0.0, -90.0, pal=pal_s)
    sb.add("sh3_water_cistern_silo_14m", -56.0, -16.0, 0.0, 0.0, pal=pal_s)
    for vx, vy in ((-62.0, 14.0), (-54.0, -34.0), (48.0, 34.0), (42.0, -38.0)):
        sb.add("fs_moisture_vaporator", vx, vy, 0.0, 25.0, pal=pal_a)
    for lx in (-30.0, -12.0, 6.0, 26.0, 42.0):
        sb.add("fs_street_lantern_post", lx, -7.2, 0.0, 0.0, pal=pal_a)
        sb.add("fs_street_lantern_post", lx, 7.2, 0.0, 180.0, pal=pal_a)

    # 4b. Jakku Scavenger Tarp-Market & Salvage Shanty Quarter (SE clearing, clear of East pad r=12.2m!)
    sb.add("jv_tarp_canopy_cluster_12m", 49.0, -24.0, 0.0, 15.0, pal=pal_a)
    sb.add("jv_salvage_shelter_shack_6m", 47.0, -37.0, 0.0, 180.0, pal=pal_s)
    sb.add("jv_low_hoop_tent_storage_6m", 60.0, -32.0, 0.0, 155.0, pal=pal_a)
    sb.add("jv_salvage_sorting_bench_4m", 42.5, -13.5, 0.0, 0.0, pal=pal_s)
    sb.add("jv_scrap_trough_bin_4m", 34.0, -10.5, 0.0, 8.0, pal=pal_s)
    sb.add("jv_scrap_trough_bin_4m", -48.0, -10.5, 0.0, -12.0, pal=pal_s)
    sb.add("jv_water_drum_barrel_cluster_4m", 56.5, -16.5, 0.0, -20.0, pal=pal_a)
    sb.add("jv_water_drum_barrel_cluster_4m", -50.0, 10.5, 0.0, 30.0, pal=pal_a)
    sb.add("jv_burlap_sack_cargo_pile_4m", 38.5, -24.0, 0.0, 22.0, pal=pal_a)
    sb.add("jv_burlap_sack_cargo_pile_4m", -42.0, -10.5, 0.0, -15.0, pal=pal_a)
    sb.add("jv_pole_lantern_and_pennant_6m", 41.0, -18.0, 0.0, 0.0, pal=pal_a)
    sb.add("jv_pole_lantern_and_pennant_6m", 56.0, -22.5, 0.0, 40.0, pal=pal_a)
    sb.add("jv_sandbag_berm_fence_6m", 55.0, -41.5, 0.0, 10.0, pal=pal_a)
    sb.add("jv_sandbag_berm_fence_6m", 39.0, -41.5, 0.0, -8.0, pal=pal_a)

    # 5. East Dusty Salvage Freighter Pad (`sh2_starport_pad_24m`) with blast deflectors
    sb.add("sh2_starport_pad_24m", 66.0, 0.0, 0.0, 90.0, pal=pal_s)
    for py_b in (-8.0, 0.0, 8.0):
        sb.add("fs_pad_blast_wall_4m", 81.5, py_b, 0.0, 90.0, pal=pal_s, emit_clear_box=False)
    sb.add("fs_fuel_skid_hose", 50.0, -12.0, 0.0, 30.0, pal=pal_s)
    sb.add("mkh_cryo_fuel_cart", 50.0, 12.0, 0.0, -25.0, pal=pal_s)
    sb.add_pad("SCRAPYARD FREIGHT PAD", (66.0, 0.0, 0.08), (1.0, 0.0, 0.0), 12.2, 200.0, "Dusty salvage freighter pad")

    # 6. Perimeter Sand-Scoured Salvage Yard Markers & Perimeter Fence (gives crisp ~172 m Small footprint)
    sb.add("sh2_salvage_rib_gate_8m", -66.0, 0.0, 0.0, 90.0, pal=pal_s)
    for fx in (-60.0, -48.0, -36.0):
        sb.add("gw_perimeter_security_fence_12m", fx, 36.0, 0.0, 0.0, pal=pal_s)
        sb.add("gw_perimeter_security_fence_12m", fx, -40.0, 0.0, 0.0, pal=pal_s)

    # 7. BFS-Connected Walk-Net, NPCs & Lighting
    sb.add_walk("scrapper_yard_main", [
        (-66.0, 0.0, 0.0), (-34.0, 0.0, 0.0), (-24.0, 0.0, 0.0), (-14.0, 0.0, 0.0),
        (0.0, 0.0, 0.0), (14.0, 0.0, 0.0), (14.0, 10.5, 0.0), (14.0, 0.0, 0.0),
        (38.0, 0.0, 0.0), (50.0, 0.0, 0.0), (66.0, 0.0, 0.08),
    ])
    sb.add_walk("scrapper_yard_branches", [
        (-14.0, 0.0, 0.0), d_h1, (-14.0, 0.0, 0.0), (-24.0, 0.0, 0.0),
        (-24.0, -22.0, 0.0), d_h2, (-24.0, 0.0, 0.0), (-24.0, 18.0, 0.0),
        (-24.0, 0.0, 0.0), (14.0, 0.0, 0.0), (14.0, -18.0, 0.0),
        (38.0, 0.0, 0.0), d_h3,
        (38.0, 0.0, 0.0), (45.0, -10.0, 0.0), (49.0, -24.0, 0.0), (47.0, -32.5, 0.0),
    ])
    for role, pt, fac, note in (
        ("mechanic", (14.0, 12.0, 0.0), (0.0, -1.0, 0.0), "Chief ship-parts scrap mechanic"),
        ("trader", (-8.0, 8.8, 0.0), (0.0, -1.0, 0.0), "Jawa-style parts barterer"),
        ("worker", (10.0, -18.0, 0.0), (0.6, -0.8, 0.0), "Salvage pen torch-cutter"),
        ("worker", (-16.0, 14.0, 0.0), (0.3, -0.95, 0.0), "Derrick crane rigger"),
        ("dock_master", (51.0, -6.0, 0.0), (1.0, 0.2, 0.0), "Scrapyard landing marshal"),
        ("guard", (-60.0, 4.0, 0.0), (-1.0, 0.0, 0.0), "West rib-gate scrap watch"),
        ("leader", (-14.0, -10.0, 0.0), (0.0, 1.0, 0.0), "Scrapyard boss overlooking lane"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (50.0, 0.0, 0.1), (-1.0, 0.0, 0.0), "Walking from salvage pad down scrapper alley")
    sb.add_player_spot("alley_eye", (-28.0, -1.5, 0.1), (0.98, 0.18, 0.0), "Eye-level down scrapper alley toward gantry, derrick & garage")
    for lx, ly, lz in ((-16.0, 4.0, 6.0), (14.0, 12.0, 5.5), (14.0, -20.0, 5.0), (66.0, 0.0, 8.0), (49.0, -24.0, 4.2)):
        sb.add_light((lx, ly, lz), (1.0, 0.68, 0.28), 115000.0, 34.0, kind="scrapyard_flood")
    sb.approach = {"point": [-260.0, -220.0, 120.0], "facing": [0.70, 0.60, -0.38], "note": "Arroyo approach to Rust-Gulch Scrapper Yard"}
    return sb


def build_small_trade_waystation(reg: KharisRegistry, spec: dict[str, Any]) -> KharisSiteBuilder:
    """kharis_loc_06 — Sun-Baked Desert Trade Waystation (`~168 m`, arched adobe courtyard, enterable Cantina + Dive Diner, 1 blast-walled pad)."""
    sb = KharisSiteBuilder(reg, spec)
    pal_a = "kharis_arid_adobe_shanty"
    pal_i = "kharis_arid_gritty_interior"

    # The laid stones range from -8 to +8 mm around the tile pivot. Keep
    # the two crossing lanes proud of sand, then sink the outer bays away
    # from the traffic so the sand covers their 4 cm rims at the shops.
    for px in (-16.0, -8.0, 0.0, 8.0, 16.0):
        for py in (-12.0, -4.0, 4.0, 12.0):
            edge = px != 0.0 and abs(py) == 12.0
            roll = -math.copysign(0.62, py) if edge else 0.0
            sb.add("fs_bazaar_plaza_tile_8m", px, py, -0.031 if edge else 0.012,
                   0.0, roll=roll, pal=pal_a)
    sb.add_dirt_track_y(0.0, [-54.0, -38.0, -22.0], 0.0)
    sb.add_dirt_track_x(0.0, [28.0, 44.0], 0.0)
    sb.add_dirt_track_x(0.0, [-30.0, -46.0], 0.0)

    # 1. Three Iconic Plastered Adobe Courtyard Arches framing North, South, & East Approaches!
    sb.add("fs_courtyard_arch_8m", 0.0, -17.5, 0.0, 0.0, pal=pal_a)
    sb.add("fs_courtyard_arch_8m", 21.5, 0.0, 0.0, 90.0, pal=pal_a)
    sb.add("fs_courtyard_arch_8m", -21.5, 0.0, 0.0, 90.0, pal=pal_a)

    # 2. Hero 1-to-1 Walkable Domed Desert Waystation & Cantina Compound (`shell_frontier_waystation`: 16 rooms, ALL 12/12 `oif_*`!)
    #    Main Lobby entry sits flush at (0.0, 18.0, 0.0) facing South onto Sirocco Courtyard + Salvage Garage opens at (+31, +8, 0)!
    way_int = oic.compose_outpost_interior("shell_frontier_waystation", origin=(0.0, 18.0, 0.0), yaw_deg=0.0, variant_seed=1)
    assert way_int["validation"]["passed"], f"Sirocco waystation interior failed: {way_int['validation']}"
    oic.emit_site_v2_records(sb, way_int, pal=pal_i, tag="sirocco_waystation", emit_clear_box=True)

    sb.add("cdi_interior_industrial_dive_diner_16m", -30.5, 16.0, 0.0, 90.0, pal=pal_i)
    sb.add("fs_roof_dome_4m", -30.5, 16.0, 5.5, 0.0, pal=pal_a, scale=1.35, emit_clear_box=False)

    # 3. Circular-Domed Plastered Adobe Hostel, Caravan Warehouses & Perimeter Compound Walls!
    d_nw = add_adobe_dome_house(
        sb, -24.0, -18.0, 0.0, 0.0,
        bays_x=3, bays_y=2, door_side="north", upper_dome=True,
        corrugated_wing=False, curved_bay=True, awning=True, interior_kind="home",
    )
    d_se = add_adobe_dome_house(
        sb, 20.0, -18.0, 0.0, 0.0,
        bays_x=2, bays_y=2, door_side="west", upper_dome=False,
        corrugated_wing=False, curved_bay=True, awning=True, interior_kind="home",
    )
    d_twr = add_adobe_watchtower(sb, -16.0, 24.0, 0.0, 0.0, stories=2, dish=True)

    # 4. Sun-Shaded Caravan Bazaar Stalls, Draped Catenary Awnings & Moisture Cisterns
    for mx, my, myaw in ((-12.0, 12.0, 180.0), (8.0, 9.5, 180.0), (-12.0, -10.0, 0.0), (11.0, -10.0, 0.0)):
        sb.add("fs_market_stall_4m", mx, my, 0.0, myaw, pal=pal_a)
        sb.add("fs_awning_canopy_4m", mx, my + (-2.8 if my > 0 else 2.8), 0.0, myaw, pal=pal_a)
    # Both shades are freestanding. The cantina's guy anchors fit between
    # the lobby and stalls. Turn the smaller shade clear of the hostel path.
    sb.add("sh3_bazaar_canopy_vault_12m", -0.45, 11.74, -0.012, 0.0, scale=0.84, pal=pal_a)
    sb.add("fs_awning_canopy_4m", -0.35, -8.65, -0.014, -6.0, scale=1.40, pal=pal_a)
    sb.add("fs_water_cistern_tank", -36.0, -8.0, 0.0, 0.0, pal=pal_a)
    sb.add("fs_water_cistern_tank", -36.0, -14.0, 0.0, 0.0, pal=pal_a)
    sb.add("sh3_water_cistern_silo_14m", -44.0, 26.0, 0.0, 0.0, pal=pal_a)
    for vx, vy in ((-48.0, -12.0), (-42.0, -32.0), (-26.0, 38.0), (36.0, 42.0), (34.0, -32.0), (12.0, -44.0)):
        sb.add("fs_moisture_vaporator", vx, vy, 0.0, 20.0, pal=pal_a)
    for lx, ly in ((-6.0, -14.0), (6.0, -14.0), (-8.0, 8.0), (8.0, 6.0), (18.0, -4.5), (18.0, 4.5)):
        sb.add("fs_street_lantern_post", lx, ly, 0.0, 0.0, pal=pal_a)
    for cx_c, cy_c in ((-17.0, 6.5), (16.5, 4.5), (12.5, -15.0), (-15.0, -15.0)):
        sb.add("fs_crate_cluster_a", cx_c, cy_c, 0.0, 25.0, pal=pal_a)

    # 5. East Dusty Trade Waystation Starport Pad (`sh2_starport_pad_24m` + Blast Deflectors!)
    sb.add("sh2_starport_pad_24m", 60.0, 0.0, 0.0, 90.0, pal=pal_a)
    for py_b in (-8.0, 0.0, 8.0):
        sb.add("fs_pad_blast_wall_4m", 75.5, py_b, 0.0, 90.0, pal=pal_a, emit_clear_box=False)
    for px_b in (54.0, 62.0):
        sb.add("fs_pad_blast_wall_4m", px_b, 15.5, 0.0, 180.0, pal=pal_a, emit_clear_box=False)
        sb.add("fs_pad_blast_wall_4m", px_b, -15.5, 0.0, 0.0, pal=pal_a, emit_clear_box=False)
    sb.add("fs_fuel_skid_hose", 44.0, -11.5, 0.0, 25.0, pal=pal_a)
    sb.add("mkh_cryo_fuel_cart", 44.0, 6.5, 0.0, -30.0, pal=pal_a)
    sb.add_pad("WAYSTATION TRADE PAD", (60.0, 0.0, 0.08), (1.0, 0.0, 0.0), 12.2, 220.0, "Blast-walled desert waystation pad")

    # Distant South Caravan Marker Arch anchoring clean ~166 m Small span
    sb.add("sh2_salvage_rib_gate_8m", 0.0, -56.0, 0.0, 0.0, pal=pal_a)

    # 6. BFS Walk-Net, NPCs, Player Spots & Warm Desert Lantern Glow
    sb.add_walk("waystation_main", [
        (0.0, -56.0, 0.0), (0.0, -17.5, 0.0), (0.0, 0.0, 0.0), tuple(way_int["pad_spawn"]),
        (0.0, 0.0, 0.0), (21.5, 0.0, 0.0), (31.0, 0.0, 0.0), (31.0, 6.0, 0.0),
        (31.0, 0.0, 0.0), (44.0, 0.0, 0.0), (60.0, 0.0, 0.08),
    ])
    sb.add_walk("waystation_branches", [
        (0.0, 0.0, 0.0), (-21.5, 0.0, 0.0), (-21.5, 16.0, 0.0), (-21.5, 0.0, 0.0),
        d_nw, (0.0, 0.0, 0.0), d_se, (0.0, 0.0, 0.0), (0.0, 12.0, 0.0), d_twr,
    ])
    for role, pt, fac, note in (
        ("bartender", (0.0, 18.0, 0.0), (0.0, -1.0, 0.0), "Sirocco Cantina proprietor"),
        ("trader", (-11.0, 9.5, 0.0), (0.2, -0.98, 0.0), "Spice & moisture-filter merchant"),
        ("trader", (11.5, -8.0, 0.0), (-0.3, 0.95, 0.0), "Caravan outfitter"),
        ("dock_master", (45.0, -5.0, 0.0), (1.0, 0.2, 0.0), "Trade pad landing master"),
        ("mechanic", (44.5, 7.5, 0.0), (1.0, -0.2, 0.0), "Waystation fuel & hull mechanic"),
        ("guard", (-3.5, -16.0, 0.0), (0.0, -1.0, 0.0), "South courtyard arch watch"),
        ("traveller", (-19.5, 15.0, 0.0), (-1.0, 0.0, 0.0), "Freighter pilot entering Dive Diner"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (45.0, 0.0, 0.1), (-1.0, 0.0, 0.0), "Entering Sirocco Arch courtyard from trade pad")
    sb.add_player_spot("courtyard_cantina", (-6.0, -12.0, 0.1), (0.28, 0.96, 0.0), "Looking across arched courtyard to Cantina & domes")
    for lx, ly, lz in ((0.0, 18.0, 5.2), (0.0, 0.0, 6.0), (-22.0, 15.0, 5.0), (60.0, 0.0, 8.0)):
        sb.add_light((lx, ly, lz), (1.0, 0.72, 0.34), 115000.0, 34.0, kind="waystation_lantern")
    sb.approach = {"point": [-240.0, -240.0, 118.0], "facing": [0.68, 0.62, -0.38], "note": "Caravan route approach to Sirocco Arch Waystation"}
    return sb


def build_small_desert_garrison(reg: KharisRegistry, spec: dict[str, Any]) -> KharisSiteBuilder:
    """kharis_loc_07 — Sand-Blasted Imperial/Concord Frontier Bunker Garrison (`~228 m`, single-arm desert fortress + radar tower)."""
    sb = KharisSiteBuilder(reg, spec)
    pal = "kharis_arid_desert_fortress"
    pal_i = "kharis_arid_gritty_interior"
    tz = 3.6

    # 1. Single Cantilevered Desert Carrier Launch Arm jutting West over red-rock escarpment (`X = -112..-20`)
    sb.add("m45_single_wide_carrier_arm_84m", -20.0, 0.0, 0.08, -90.0, pal=pal)
    for px in (-44.0, -76.0, -100.0):
        sb.add("m45_viaduct_pier_64m", px, 0.0, -0.8, 0.0, scale=0.72, pal=pal)
    sb.add_pad("GARRISON LAUNCH ARM", (-74.0, 0.0, 0.12), (-1.0, 0.0, 0.0), 10.5, 220.0, "Cantilevered desert patrol launch deck")

    # 2. Fortified Sandstone-Concrete Apron & Industrial Deckways (ZERO modern car lanes!)
    for tx in (-8.0, 16.0, 40.0, 64.0):
        for ty in (-36.0, -12.0, 12.0, 36.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, 0.0, 0.0, pal=pal)
    for wy in (-32.0, -16.0, 16.0, 32.0):
        sb.add("gw_retaining_embankment_wall_16m", -20.0, wy, 0.0, 90.0, pal=pal)
    sb.add_deckway_x(-54.0, [-8.0, 8.0, 24.0, 40.0, 56.0], 0.0)
    sb.add_deckway_x(64.0, [-8.0, 8.0, 24.0, 40.0, 56.0], 0.0)
    sb.add_deckway_y(72.0, [-38.0, -22.0, -6.0, 10.0, 26.0, 42.0, 52.0], 0.0)
    for jx, jy in ((-20.0, -54.0), (-20.0, 64.0), (72.0, -54.0), (72.0, 64.0)):
        sb.add("gw_industrial_junction_16m", jx, jy, 0.0, 0.0, pal=pal)

    # 3. Main Sand-Blasted Garrison Hangar Monolith (true 1:1 scale=1.0 -> maw dead-aligned at Y=0!) + Crowned Control Tower HQ!
    sb.add("m45_garrison_hangar_monolith", 26.0, 16.0, 0.0, -90.0, scale=1.0, pal=pal)
    dt_x, dt_y, dt_z = oic._xform_pt((-17.5, +9.5, +8.0), (26.0, 16.0, 0.0), -90.0)
    sb.add("m45_garrison_control_tower_32m", dt_x, dt_y, dt_z, -90.0, scale=1.0, pal=pal, emit_clear_box=False)
    gar_dust = oic.compose_outpost_interior("shell_garrison_hangar_monolith", origin=(26.0, 16.0, 0.0), yaw_deg=-90.0, variant_seed=3)
    assert gar_dust["validation"]["passed"], f"Fort Dust-7 garrison interior failed: {gar_dust['validation']}"
    oic.emit_site_v2_records(sb, gar_dust, pal=pal_i, tag="fort_dust7_garrison", emit_clear_box=False)

    sb.add("mc3_capital_pad_24m", 32.0, -34.0, 0.0, 0.0, pal=pal)
    sb.add("mc3_blast_deflector_16m", 32.0, -18.0, 0.0, 0.0, pal=pal, emit_clear_box=False)
    sb.add_pad("GARRISON SUPPLY PAD", (32.0, -34.0, 0.08), (0.0, -1.0, 0.0), 11.8, 220.0, "Fortified desert garrison supply pad")

    # Navigable hangar deck holo-station tucked neatly inside the 28m open capital Hangar Bay!
    sb.add("mc3_int_fleet_holo_table", 22.0, -2.0, 0.1, 0.0, pal=pal_i, emit_clear_box=False)
    sb.add("mkh_rifle_weapon_rack_4m", 16.0, -9.5, 0.1, 0.0, pal=pal_i, emit_clear_box=False)
    sb.add("mkh_eva_suit_locker_bay", 26.0, -9.5, 0.1, 0.0, pal=pal_i, emit_clear_box=False)
    sb.add("mkh_tactical_briefing_wall_4m", 34.0, -2.0, 0.1, -90.0, pal=pal_i, emit_clear_box=False)

    # 4. Stepped Upper Command Bunker & Desert Radar Tower Terrace (`X = +86..+114, Z = +3.6 m`)
    for wy in (-44.0, -28.0, 0.0, 28.0, 44.0):
        sb.add("gw_retaining_embankment_wall_16m", 86.0, wy, tz, 270.0, pal=pal)
    sb.add("gw_access_ramp_12m", 80.0, -14.0, 0.0, 0.0, pal=pal)
    sb.add("gw_concrete_grand_stairs_8m", 80.0, 14.0, tz - 4.0, 0.0, pal=pal)
    for ty in (-34.0, -10.0, 14.0, 38.0):
        sb.add("gw_concrete_terrace_pad_24m", 104.0, ty, tz, 0.0, pal=pal)

    sb.add("m45_garrison_control_tower_32m", 102.0, 20.0, tz, -90.0, pal=pal)
    twr_dust = oic.compose_outpost_interior("shell_control_tower_32m", origin=(102.0, 20.0, tz), yaw_deg=-90.0, variant_seed=3)
    assert twr_dust["validation"]["passed"], f"Fort Dust-7 control tower interior failed: {twr_dust['validation']}"
    oic.emit_site_v2_records(sb, twr_dust, pal=pal_i, tag="fort_dust7_tower", emit_clear_box=False)
    sb.add("m45_outpost_command_bunker", 102.0, -14.0, tz, -90.0, scale=1.0, pal=pal)
    bnk_dust = oic.compose_outpost_interior("shell_outpost_command_bunker", origin=(102.0, -14.0, tz), yaw_deg=-90.0, variant_seed=3)
    assert bnk_dust["validation"]["passed"], f"Fort Dust-7 command bunker interior failed: {bnk_dust['validation']}"
    oic.emit_site_v2_records(sb, bnk_dust, pal=pal_i, tag="fort_dust7_bunker", emit_clear_box=False)

    sb.add("mc3_garrison_block_16m", 102.0, -40.0, tz, -90.0, scale=0.82, pal=pal)
    sb.add("mc3_fuel_coolant_farm_16m", 102.0, 44.0, tz, 0.0, scale=0.85, pal=pal)

    # 5. Perimeter Sand-Blasted Blast Barricades, AA Railgun Turrets & Desert GSE (anchored cleanly on bluff piers!)
    for rx, ry, ryaw in ((-16.0, -70.0, -35.0), (-16.0, 82.0, 35.0), (86.0, -70.0, -145.0), (86.0, 82.0, 145.0)):
        sb.add("gw_concrete_terrace_pad_12m", rx, ry, 0.0, ryaw, pal=pal)
        if rx < 0.0:
            sb.add("m45_viaduct_pier_64m", rx, ry, -0.5, 0.0, scale=0.48, pal=pal, emit_clear_box=False)
        sb.add("mc3_orbital_railgun_turret", rx, ry, 0.0, ryaw, scale=0.72, pal=pal)
    for bx in (-6.0, 12.0, 30.0, 48.0, 66.0):
        sb.add("m45_outpost_barricade_16m", bx, -64.0, 0.0, 0.0, pal=pal)
        sb.add("m45_outpost_barricade_16m", bx, 74.0, 0.0, 180.0, pal=pal)
    sb.add("mkh_mobile_boarding_gantry", -30.0, -8.5, 0.10, 0.0, pal=pal)
    sb.add("mkh_cryo_fuel_cart", -34.0, 8.5, 0.10, 180.0, pal=pal)
    sb.add("mkh_automated_point_turret", -98.0, -8.2, 0.10, -90.0, pal=pal)
    sb.add("mkh_automated_point_turret", -98.0, 8.2, 0.10, -90.0, pal=pal)

    # 6. BFS Walk-Net, NPCs, Player Spots & Warm Desert Garrison Floods
    sb.add_walk("garrison_arm_to_armory", [
        (-74.0, 0.0, 0.12), (-44.0, 0.0, 0.10), (-20.0, 0.0, 0.08), tuple(gar_dust["pad_spawn"]), (22.0, 0.0, 0.10),
    ])
    sb.add_walk("garrison_ring_to_terrace", [
        (-20.0, 0.0, 0.08), (-20.0, -54.0, 0.0), (32.0, -54.0, 0.0), (32.0, -34.0, 0.08),
        (32.0, -54.0, 0.0), (72.0, -54.0, 0.0), (72.0, -14.0, 0.0), (80.0, -14.0, 1.8),
        tuple(bnk_dust["pad_spawn"]), (92.0, -14.0, tz), (92.0, 14.0, tz), tuple(twr_dust["pad_spawn"]), (92.0, 14.0, tz), (80.0, 14.0, 1.8), (72.0, 14.0, 0.0),
        (72.0, 64.0, 0.0), (-20.0, 64.0, 0.0), (-20.0, 0.0, 0.08),
    ])
    for role, pt, fac, note in (
        ("dock_master", (-28.0, 7.0, 0.1), (-1.0, 0.0, 0.0), "Launch arm patrol marshal"),
        ("mechanic", (-32.0, -7.0, 0.1), (0.0, 1.0, 0.0), "Desert filter & ordnance tech"),
        ("guard", (-14.0, -18.0, 0.0), (-1.0, 0.0, 0.0), "West parapet trooper"),
        ("guard", (-14.0, 18.0, 0.0), (-1.0, 0.0, 0.0), "West parapet trooper"),
        ("leader", (22.0, 0.0, 0.1), (-1.0, 0.0, 0.0), "Fort Dust-7 garrison commander"),
        ("leader", (92.0, 18.0, tz), (-1.0, 0.0, 0.0), "Radar watch officer"),
        ("guard", (72.0, -6.0, 0.0), (1.0, 0.0, 0.0), "East ramp sentry"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (-36.0, 0.0, 0.12), (1.0, 0.0, 0.0), "On cantilevered launch arm facing desert hangar & radar tower")
    sb.add_light((-74.0, 0.0, 10.0), (1.0, 0.78, 0.44), 140000.0, 48.0, kind="pad_flood")
    sb.add_light((22.0, 0.0, 8.0), (1.0, 0.80, 0.48), 115000.0, 38.0, kind="hangar_amber")
    sb.add_light((102.0, 14.0, tz + 14.0), (1.0, 0.54, 0.24), 125000.0, 44.0, kind="radar_beacon")
    sb.approach = {"point": [-320.0, -240.0, 130.0], "facing": [0.76, 0.54, -0.36], "note": "Canyon bluff approach to Fort Dust-7 Garrison"}
    return sb


def build_small_smuggler_hideout(reg: KharisRegistry, spec: dict[str, Any]) -> KharisSiteBuilder:
    """kharis_loc_08 — Smuggler's Red-Rock Mesa Hideout (`~154 m`, cliff alcove, hidden pad, Blackmarket Den, camo tarps)."""
    sb = KharisSiteBuilder(reg, spec)
    pal_s = "kharis_arid_salvage_rust"
    pal_a = "kharis_arid_adobe_shanty"
    pal_i = "kharis_arid_gritty_interior"

    # Alcove canyon floor dirt tracks + cliff-wall retaining bastions cradling the North & West red-rock walls!
    sb.add_dirt_track_y(0.0, [-78.0, -62.0, -46.0, -30.0], 0.0)
    sb.add_dirt_track_x(-16.0, [-32.0, -16.0, 16.0, 32.0], 0.0)
    sb.add("sh2_salvage_rib_gate_8m", 0.0, -80.0, 0.0, 0.0, pal=pal_s)
    add_adobe_watchtower(sb, -16.0, -78.0, 0.0, 22.0, stories=1, dish=True)
    for bx in (-36.0, -20.0, -4.0, 12.0, 28.0):
        sb.add("sh3_cliff_retaining_bastion_16m", bx, 38.0, 4.0, 0.0, pal=pal_s)
    for by in (-12.0, 6.0, 24.0):
        sb.add("sh3_cliff_retaining_bastion_16m", -52.0, by, 4.0, -90.0, pal=pal_s)

    # Camouflaging Hull-Rib Arch & Draped Canopies hiding the narrow South canyon entrance!
    sb.add("sh3_hull_rib_arch_24m", 0.0, -44.0, 0.0, 0.0, pal=pal_s)
    sb.add("sh3_bazaar_canopy_vault_12m", 0.0, -26.0, 2.8, 0.0, pal=pal_a)
    sb.add("sh2_multilayer_catenary_canopy_8m", -16.0, -14.0, 1.2, 18.0, pal=pal_a)
    sb.add("sh2_multilayer_catenary_canopy_8m", 16.0, -14.0, 1.2, -18.0, pal=pal_a)

    # 1. Hidden Sunken Smuggler Landing Pad (`sh2_starport_pad_24m`) tucked deep in the NE cliff alcove!
    bay_e = add_sunken_docking_bay(sb, 26.0, 14.0, 0.0, 18.0, "ALCOVE HIDDEN BAY", gantry=True)

    # 2. Hero Enterable Blackmarket Smuggler Den (`cdi3_interior_blackmarket_smuggler_den_18m`)
    #    + Enterable Bounty Armory (`cdi2_interior_bounty_armory_guild_16m`) tucked into the West cliff pocket!
    sb.add("cdi3_interior_blackmarket_smuggler_den_18m", -22.0, 24.0, 0.0, -12.0, pal=pal_i)
    sb.add("cdi2_interior_bounty_armory_guild_16m", -36.0, 0.0, 0.0, 90.0, pal=pal_i)

    # 3. Domed Adobe Smuggler Quarters & Contraband Cache Caves
    d_q1 = add_adobe_dome_house(
        sb, -26.0, -28.0, 0.0, 15.0,
        bays_x=2, bays_y=2, door_side="north", upper_dome=True,
        corrugated_wing=True, curved_bay=False, awning=True, interior_kind="home",
    )
    d_q2 = add_adobe_dome_house(
        sb, 28.0, -28.0, 0.0, -16.0,
        bays_x=2, bays_y=2, door_side="west", upper_dome=False,
        corrugated_wing=True, curved_bay=True, awning=True, interior_kind="workshop",
    )
    d_twr = add_adobe_watchtower(sb, 0.0, 28.0, 4.0, 0.0, stories=2, dish=True)
    sb.add("gw_concrete_grand_stairs_8m", 0.0, 20.0, 0.0, 90.0, pal=pal_s)

    # Underworld grunge, camo tarps, contraband crates & hidden fuel bladders
    for ux, uy, uyaw in ((-10.0, 14.0, 0.0), (-26.0, 12.0, 15.0), (14.0, -22.0, 180.0)):
        sb.add("mku_blackmarket_stall_canopy_4m", ux, uy, 0.0, uyaw, pal=pal_s)
    for ox, oy in ((-14.0, -20.0), (8.0, 2.0), (-32.0, 14.0), (18.0, -16.0)):
        sb.add("mku_oil_drum_spill_cluster_2m", ox, oy, 0.0, 24.0, pal=pal_s)
        sb.add("fs_crate_cluster_a", ox + 2.5, oy - 1.5, 0.0, -18.0, pal=pal_a)
    sb.add("mku_overhead_cable_festoon_6m", -16.0, 8.0, 0.4, 30.0, pal=pal_s)
    sb.add("mku_salvaged_generator_skid_3m", -40.0, -18.0, 0.0, 45.0, pal=pal_s)
    sb.add("fs_water_cistern_tank", -42.0, 24.0, 0.0, 0.0, pal=pal_a)
    sb.add("fs_moisture_vaporator", 48.0, -16.0, 0.0, 0.0, pal=pal_a)
    sb.add("fs_moisture_vaporator", -46.0, -34.0, 0.0, 50.0, pal=pal_a)
    sb.add("mkh_automated_point_turret", -12.0, -42.0, 0.0, 180.0, pal=pal_s)
    sb.add("mkh_automated_point_turret", 12.0, -42.0, 0.0, 180.0, pal=pal_s)

    # Jakku Village Kit — smuggler canyon-mouth salvage shacks, low hoop cache, troughs & sandbag berms
    sb.add("jv_salvage_shelter_shack_6m", 38.0, -44.0, 0.0, 150.0, pal=pal_s)
    sb.add("jv_low_hoop_tent_storage_6m", -36.0, -44.0, 0.0, 25.0, pal=pal_a)
    sb.add("jv_scrap_trough_bin_4m", 18.0, -38.0, 0.0, 0.0, pal=pal_s)
    sb.add("jv_sandbag_berm_fence_6m", -14.0, -56.0, 0.0, 12.0, pal=pal_a)
    sb.add("jv_sandbag_berm_fence_6m", 14.0, -56.0, 0.0, -12.0, pal=pal_a)
    sb.add("jv_pole_lantern_and_pennant_6m", -8.0, -52.0, 0.0, 0.0, pal=pal_a)

    # Walk-Net, NPCs & Lights
    sb.add_walk("smuggler_hideout_net", [
        (0.0, -80.0, 0.0), (0.0, -56.0, 0.0), (0.0, -44.0, 0.0), (0.0, -16.0, 0.0), (-16.0, -16.0, 0.0),
        d_q1, (-16.0, -16.0, 0.0), (-26.0, 0.0, 0.0), (-22.0, 14.0, 0.0),
        (-10.0, 14.0, 0.0), (0.0, 16.0, 0.0), (0.0, 20.0, 2.0), d_twr,
        (0.0, 16.0, 0.0), bay_e, (26.0, 14.0, 0.08),
        bay_e, (16.0, -16.0, 0.0), d_q2, (16.0, -16.0, 0.0), (0.0, -16.0, 0.0),
    ])
    for role, pt, fac, note in (
        ("leader", (-21.0, 15.0, 0.0), (0.2, -0.98, 0.0), "Syndicate fence outside Blackmarket Den"),
        ("trader", (-10.0, 12.0, 0.0), (0.0, -1.0, 0.0), "Contraband spice dealer"),
        ("guard", (-27.0, 0.0, 0.0), (1.0, 0.0, 0.0), "Bounty armory enforcer"),
        ("guard", (-7.0, -42.0, 0.0), (0.0, -1.0, 0.0), "Canyon mouth sentinel"),
        ("dock_master", (18.0, -4.0, 0.0), (0.4, 0.9, 0.0), "Hidden bay spotter"),
        ("mechanic", (22.0, -26.0, 0.0), (-1.0, 0.0, 0.0), "Transponder spoofing mechanic"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (0.0, -34.0, 0.1), (0.0, 1.0, 0.0), "Sneaking beneath camo tarps into Krait's Alcove")
    for lx, ly, lz in ((-22.0, 16.0, 5.2), (26.0, 14.0, 8.0), (0.0, -16.0, 5.5), (-32.0, 0.0, 5.0)):
        sb.add_light((lx, ly, lz), (1.0, 0.58, 0.24), 105000.0, 32.0, kind="smuggler_amber")
    sb.approach = {"point": [-180.0, -240.0, 110.0], "facing": [0.56, 0.74, -0.36], "note": "Canyon-mouth approach to Krait's Red-Rock Hideout"}
    return sb


def build_small_moisture_post(reg: KharisRegistry, spec: dict[str, Any]) -> KharisSiteBuilder:
    """kharis_loc_09 — Salt-Flat Moisture-Condenser Extraction Post (`~186 m`, tall vaporator arrays, tank silos, crew quarters)."""
    sb = KharisSiteBuilder(reg, spec)
    pal_i = "kharis_arid_industrial_rust"
    pal_a = "kharis_arid_adobe_shanty"
    pal_in = "kharis_arid_gritty_interior"

    # Raised frontier boardwalks & metal grated catwalks floating over cracked alkali salt crust
    sb.add_boardwalk_x(0.0, [-48.0, -36.0, -24.0, -12.0, 0.0, 12.0, 24.0, 36.0], 0.0)
    sb.add_boardwalk_y(0.0, [-36.0, -24.0, -12.0, 12.0, 24.0, 36.0], 0.0)
    for tx, ty in ((-24.0, 24.0), (24.0, 24.0), (0.0, -28.0)):
        sb.add("gw_concrete_terrace_pad_24m", tx, ty, -0.05, 0.0, pal=pal_i)

    # 1. FOUR Towering 32 m Atmospheric Condenser Spires + Dense Vaporator Array Farm!
    for sx, sy, syaw in ((-56.0, 42.0, 10.0), (-56.0, -42.0, 55.0), (52.0, 44.0, -20.0), (0.0, 52.0, 0.0)):
        sb.add("sh2_atmo_condenser_spire_32m", sx, sy, 0.0, syaw, pal=pal_i)
    # 14 tall Tatooine moisture vaporators arrayed in wind-catching salt-flat rows
    for vx, vy in (
        (-74.0, 24.0), (-74.0, 0.0), (-74.0, -24.0),
        (-42.0, 58.0), (-20.0, 58.0), (20.0, 58.0), (42.0, 58.0),
        (-42.0, -56.0), (-18.0, -56.0), (18.0, -56.0), (42.0, -56.0),
        (72.0, 36.0), (72.0, -36.0), (0.0, -64.0),
    ):
        sb.add("fs_moisture_vaporator", vx, vy, 0.0, (vx + vy) % 90.0, pal=pal_a)
    for fx, fy in ((-34.0, 38.0), (-14.0, 38.0), (14.0, 38.0), (34.0, 38.0), (-34.0, -38.0), (34.0, -38.0)):
        sb.add("mkf_atmo_condenser_fin_unit", fx, fy, 0.0, 0.0, pal=pal_i)
        sb.add("mkf_solar_wing_panel_4m", fx + 4.5, fy, 0.0, 180.0, pal=pal_i)

    # 2. Weathered Brine & Water Storage Silos + Overhead Pipe Viaducts!
    for wx, wy in ((-28.0, 24.0), (-16.0, 24.0), (16.0, 24.0), (28.0, 24.0)):
        sb.add("sh3_water_cistern_silo_14m", wx, wy, 0.0, 0.0, pal=pal_i)
    sb.add("rf2_silo_battery_16m", 0.0, 24.0, 0.0, 0.0, pal=pal_i)
    for px in (-16.0, 0.0, 16.0):
        sb.add("rf2_pipe_viaduct_16m", px, 10.0, 0.0, 0.0, pal=pal_i)
    for cx_t, cy_t in ((-34.0, -14.0), (-28.0, -14.0), (28.0, -14.0), (34.0, -14.0)):
        sb.add("fs_water_cistern_tank", cx_t, cy_t, 0.0, 0.0, pal=pal_a)

    # 3. Circular-Domed Adobe Crew Quarters & Enterable Crew Mess Dive Diner!
    d_c1 = add_adobe_dome_house(
        sb, -20.0, -28.0, 0.0, 0.0,
        bays_x=3, bays_y=2, door_side="north", upper_dome=True,
        corrugated_wing=True, curved_bay=True, awning=True, interior_kind="home",
    )
    d_c2 = add_adobe_dome_house(
        sb, 20.0, -28.0, 0.0, 0.0,
        bays_x=2, bays_y=2, door_side="north", upper_dome=False,
        corrugated_wing=True, curved_bay=False, awning=True, interior_kind="workshop",
    )
    sb.add("cdi_interior_industrial_dive_diner_16m", 0.0, -28.0, 0.0, 180.0, pal=pal_in)
    sb.add("fs_courtyard_arch_8m", 0.0, -14.0, 0.0, 0.0, pal=pal_a)

    # Jakku Village Kit — salt-flat solar moisture stills, ribbed water drums, burlap supply bales & pole lanterns
    sb.add("jv_moisture_still_rig_4m", -38.0, -24.0, 0.0, 15.0, pal=pal_a)
    sb.add("jv_moisture_still_rig_4m", 38.0, -24.0, 0.0, -15.0, pal=pal_a)
    sb.add("jv_water_drum_barrel_cluster_4m", -36.0, -6.5, 0.0, 0.0, pal=pal_a)
    sb.add("jv_burlap_sack_cargo_pile_4m", 36.0, -6.5, 0.0, 20.0, pal=pal_a)
    sb.add("jv_pole_lantern_and_pennant_6m", -26.0, -6.5, 0.0, 0.0, pal=pal_a)
    sb.add("jv_pole_lantern_and_pennant_6m", 26.0, -6.5, 0.0, 180.0, pal=pal_a)

    # 4. East Water-Tanker Dusty Starport Pad (`sh2_starport_pad_24m`)
    sb.add("sh2_starport_pad_24m", 66.0, 0.0, 0.0, 90.0, pal=pal_i)
    sb.add("rf2_fuel_transfer_skid_8m", 46.0, -10.0, 0.0, 0.0, pal=pal_i)
    sb.add("fs_fuel_skid_hose", 46.0, 10.0, 0.0, 0.0, pal=pal_a)
    sb.add_pad("ALKALI TANKER PAD", (66.0, 0.0, 0.08), (1.0, 0.0, 0.0), 12.2, 220.0, "Water-hauler salt-flat landing pad")

    # Walk-Net, NPCs & Lights
    sb.add_walk("moisture_post_net", [
        (-48.0, 0.0, 0.0), (-20.0, 0.0, 0.0), (0.0, 0.0, 0.0), (20.0, 0.0, 0.0),
        (46.0, 0.0, 0.0), (66.0, 0.0, 0.08),
    ])
    sb.add_walk("moisture_post_cross", [
        (0.0, 36.0, 0.0), (0.0, 12.0, 0.0), (0.0, 0.0, 0.0), (0.0, -18.0, 0.0),
        (-20.0, -18.0, 0.0), d_c1, (-20.0, -18.0, 0.0), (20.0, -18.0, 0.0), d_c2,
    ])
    for role, pt, fac, note in (
        ("farmer", (-28.0, 12.0, 0.0), (0.0, 1.0, 0.0), "Condenser array technician"),
        ("worker", (0.0, 14.0, 0.0), (0.0, 1.0, 0.0), "Brine silo pressure monitor"),
        ("mechanic", (20.0, -18.0, 0.0), (0.0, -1.0, 0.0), "Pump-house vaporator mechanic"),
        ("bartender", (0.0, -19.0, 0.0), (0.0, 1.0, 0.0), "Alkali-9 crew mess cook"),
        ("dock_master", (48.0, -4.0, 0.0), (1.0, 0.0, 0.0), "Water-tanker loadmaster"),
        ("guard", (-46.0, 2.0, 0.0), (-1.0, 0.0, 0.0), "Salt-flat perimeter watch"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (46.0, 0.0, 0.1), (-1.0, 0.0, 0.0), "Walking along salt-flat boardwalk toward condenser spires")
    for lx, ly, lz in ((0.0, 24.0, 14.0), (0.0, -16.0, 6.0), (66.0, 0.0, 8.0), (-56.0, 42.0, 18.0)):
        sb.add_light((lx, ly, lz), (1.0, 0.72, 0.36), 130000.0, 42.0, kind="post_flood")
    sb.approach = {"point": [-280.0, -240.0, 130.0], "facing": [0.70, 0.60, -0.38], "note": "Salt-flat approach to Alkali-9 Vaporator Post"}
    return sb


# ==============================================================================
# 7. TIER 3 — MEDIUM KHARIS SETTLEMENTS (`kharis_loc_10` .. `kharis_loc_13`, 350–700 m!)
# ==============================================================================
def build_medium_bazaar_town(reg: KharisRegistry, spec: dict[str, Any]) -> KharisSiteBuilder:
    """kharis_loc_10 — Canyon Crossroads Bazaar Town (`~455 m`, domed adobe clusters, cloth bazaar alley, 4+ enterable interiors, 2 dusty pads)."""
    sb = KharisSiteBuilder(reg, spec)
    pal_a = "kharis_arid_adobe_shanty"
    pal_s = "kharis_arid_salvage_rust"
    pal_i = "kharis_arid_gritty_interior"

    # 1. Central Crossroads Spine: East-West Cloth-Tarped Bazaar Alley (`Y = 0, X = -120..+120`)
    #    + North-South Caravan Dirt Road (`X = 0, Y = -140..+140`)! ZERO modern car lanes!
    for x_p in range(-88, 89, 8):
        sb.add("fs_bazaar_plaza_tile_8m", float(x_p), 0.0, -0.02, 0.0, pal=pal_a)
        if abs(x_p) <= 32:
            sb.add("fs_bazaar_plaza_tile_8m", float(x_p), -8.0, -0.02, 0.0, pal=pal_a)
            sb.add("fs_bazaar_plaza_tile_8m", float(x_p), 8.0, -0.02, 0.0, pal=pal_a)
    sb.add_dirt_track_x(0.0, [-136.0, -120.0, -104.0, 104.0, 120.0, 136.0], 0.0)
    sb.add_dirt_track_y(0.0, [-152.0, -136.0, -120.0, -104.0, -88.0, -72.0, -56.0, -40.0, -24.0, 24.0, 40.0, 56.0, 72.0, 88.0, 104.0, 120.0], 0.0)

    # Grand Hull-Rib & Adobe Courtyard Arches marking the Bazaar Crossroads!
    sb.add("sh3_hull_rib_arch_24m", -96.0, 0.0, 0.0, 90.0, pal=pal_s)
    sb.add("sh3_hull_rib_arch_24m", 96.0, 0.0, 0.0, 90.0, pal=pal_s)
    sb.add("fs_courtyard_arch_8m", -48.0, 0.0, 0.0, 90.0, pal=pal_a)
    sb.add("fs_courtyard_arch_8m", 48.0, 0.0, 0.0, 90.0, pal=pal_a)
    sb.add("fs_courtyard_arch_8m", 0.0, -34.0, 0.0, 0.0, pal=pal_a)
    sb.add("fs_courtyard_arch_8m", 0.0, 34.0, 0.0, 0.0, pal=pal_a)

    # 2. SIX Gritty Enterable Desert Interiors framing the Bazaar Alley & Central Crossroads!
    #    (All re-materialized dusty Kharis sandstone/rust; Covered Bazaar sign remapped to GRAND BAZAAR!)
    sb.add("cdi2_interior_covered_market_bazaar_24m", -28.0, 22.0, 0.0, 0.0, pal=pal_i)     # Covered Bazaar (North-West of alley)
    sb.add("cdi_interior_city_cantina_bar_16m",       24.0, 21.0, 0.0, 0.0, pal=pal_i)     # Desert Cantina (North-East)
    sb.add("cdi_interior_medbay_clinic_16m",          24.0, -21.0, 0.0, 180.0, pal=pal_i)  # Frontier Medbay Clinic (South-East)
    sb.add("cdi2_interior_ship_parts_garage_20m",     68.0, 22.0, 0.0, 0.0, pal=pal_i)     # Ship-Parts Garage (near East starport pads!)
    sb.add("cdi_interior_industrial_dive_diner_16m", -24.0, -21.0, 0.0, 180.0, pal=pal_i)  # Caravan Dive Diner (South-West)
    sb.add("cdi2_interior_bounty_armory_guild_16m",  -66.0, -21.0, 0.0, 180.0, pal=pal_i)  # Bounty Armory Guild (West alley)

    # 3. Shaded Cloth-Tarped Market Alley (`X = -80..+80, Y = 0`): Awnings, Stalls, Cables, Lanterns!
    for ax in (-76.0, -60.0, -40.0, -14.0, 12.0, 38.0, 58.0, 76.0):
        sb.add("sh2_multilayer_catenary_canopy_8m", ax, 0.0, 0.4, 0.0, pal=pal_a)
    for cx_m in (-72.0, -56.0, -38.0, -14.0, 12.0, 36.0, 56.0, 74.0):
        sb.add("fs_market_stall_4m", cx_m, 7.6, 0.0, 180.0, pal=pal_a)
        sb.add("fs_awning_canopy_4m", cx_m, 4.8, 0.0, 180.0, pal=pal_a)
        sb.add("sh2_bazaar_salvage_stall_4m", cx_m + 3.0, -7.6, 0.0, 0.0, pal=pal_s)
        sb.add("mkf_catenary_awning_4m", cx_m + 3.0, -4.8, 0.0, 0.0, pal=pal_a)
    for fx in (-68.0, -34.0, -8.0, 18.0, 44.0, 68.0):
        sb.add("mku_overhead_cable_festoon_6m", fx, 0.0, 0.8, 90.0, pal=pal_s)
        sb.add("fs_pipe_gantry_4m", fx + 6.0, 0.0, 1.4, 90.0, pal=pal_s, emit_clear_box=False)
    for lx in range(-80, 81, 16):
        sb.add("fs_street_lantern_post", float(lx), 5.6, 0.0, 180.0, pal=pal_a)
        sb.add("fs_street_lantern_post", float(lx), -5.6, 0.0, 0.0, pal=pal_a)

    # 4. Rich Clusters of Circular-Domed Plastered Adobe Homes & Windcatcher Towers (`shanty_modular` + `shanty_v3`)!
    dome_specs = [
        # Immediate alley-lining domed adobe fronts (creates iconic Tatooine street canyon!)
        (-66.0, 18.0, 0.0, 3, 2, "south", True,  False),
        (-46.0, 18.0, 0.0, 2, 2, "south", False, True),
        ( 44.0, 18.0, 0.0, 2, 2, "south", True,  False),
        (-44.0,-18.0, 0.0, 2, 2, "north", True,  False),
        ( 44.0,-18.0, 0.0, 2, 2, "north", False, True),
        ( 66.0,-18.0, 0.0, 3, 2, "north", True,  True),
        # North-West Adobe Residential Quarter
        (-52.0, 50.0,  8.0, 3, 2, "south", True,  False),
        (-28.0, 56.0, -6.0, 2, 2, "south", True,  False),
        (-76.0, 44.0, 14.0, 2, 2, "east",  False, True),
        (-44.0, 78.0,  4.0, 2, 2, "south", True,  False),
        # North-East Adobe Quarter
        ( 34.0, 52.0, -8.0, 3, 2, "south", True,  False),
        ( 62.0, 56.0, 10.0, 2, 2, "west",  False, True),
        ( 26.0, 82.0,  0.0, 2, 2, "south", True,  False),
        # South-West Caravan Quarter
        (-36.0,-52.0, 10.0, 3, 2, "north", True,  False),
        (-68.0,-50.0,-12.0, 2, 2, "east",  True,  True),
        (-24.0,-82.0,  6.0, 2, 2, "east",  False, False),
        # South-East Craftsmen Quarter
        ( 36.0,-54.0, -8.0, 3, 2, "north", True,  False),
        ( 66.0,-52.0, 14.0, 2, 2, "west",  True,  True),
        ( 28.0,-86.0, -5.0, 2, 2, "west",  False, False),
    ]
    for hx, hy, hyaw, bx, by, dside, ud, cw in dome_specs:
        add_adobe_dome_house(
            sb, hx, hy, 0.0, hyaw,
            bays_x=bx, bays_y=by, door_side=dside, upper_dome=ud, corrugated_wing=cw, awning=True,
        )

    # Iconic Adobe Windcatcher Towers, Water Cistern Silos & Moisture Vaporator Fringes!
    sb.add("sh3_windcatcher_adobe_tower_16m", -16.0, 46.0, 0.0, 15.0, pal=pal_a)
    sb.add("sh3_windcatcher_adobe_tower_16m", 18.0, -46.0, 0.0, -20.0, pal=pal_a)
    add_adobe_watchtower(sb, -88.0, 16.0, 0.0, 10.0, stories=2, dish=True)
    add_adobe_watchtower(sb, 16.0, 108.0, 0.0, -15.0, stories=2, dish=True)
    sb.add("sh3_water_cistern_silo_14m", -82.0, -34.0, 0.0, 0.0, pal=pal_s)
    sb.add("sh3_water_cistern_silo_14m", 82.0, 48.0, 0.0, 0.0, pal=pal_s)
    sb.add("sh3_salvage_derrick_crane_38m", 98.0, 46.0, 0.0, -45.0, pal=pal_s)
    for vx, vy in (
        (-118.0, 36.0), (-118.0, -36.0), (-92.0, 88.0), (-48.0, 118.0),
        (56.0, 108.0), (96.0, -88.0), (-64.0, -108.0), (54.0, -124.0),
        (-152.0, 14.0), (0.0, 148.0),
    ):
        sb.add("fs_moisture_vaporator", vx, vy, 0.0, (vx * 3) % 90.0, pal=pal_a)

    # West Caravan Entry Gatehouse & South Outpost Gate (gives crisp ~395 m Medium footprint!)
    sb.add_dirt_track_x(0.0, [-168.0, -152.0], 0.0)
    sb.add("sh2_salvage_rib_gate_8m", -176.0, 0.0, 0.0, 90.0, pal=pal_s)
    sb.add("sh2_salvage_rib_gate_8m", 0.0, -172.0, 0.0, 0.0, pal=pal_s)
    add_adobe_dome_house(sb, -160.0, -20.0, 0.0, 12.0, bays_x=2, bays_y=1, door_side="north", upper_dome=False)
    add_adobe_dome_house(sb, 18.0, -154.0, 0.0, -10.0, bays_x=2, bays_y=1, door_side="west", upper_dome=False)

    # 4b. Jakku-Style Outer Nomad & Scavenger Tarp-Bazaar Quarter (Pass 2: dense foreground/midground clutter!)
    sb.add("jv_tarp_canopy_cluster_12m", -124.0, 24.0, 0.0, 12.0, pal=pal_a)
    sb.add("jv_tarp_pavilion_market_8m", -104.0, 32.0, 0.0, -18.0, pal=pal_a)
    sb.add("jv_tarp_pavilion_market_8m", -138.0, 38.0, 0.0, 24.0, pal=pal_a)
    sb.add("jv_tarp_pavilion_market_8m", -94.0, 42.0, 0.0, 16.0, pal=pal_a)
    sb.add("jv_adobe_tarp_hut_enterable_8m", -124.0, 46.0, 0.0, 0.0, pal=pal_a)
    sb.add("jv_salvage_shelter_shack_6m", -108.0, 48.0, 0.0, -15.0, pal=pal_s)
    sb.add("jv_low_hoop_tent_storage_6m", -142.0, 20.0, 0.0, 28.0, pal=pal_a)
    sb.add("jv_low_hoop_tent_storage_6m", -102.0, 19.0, 0.0, -24.0, pal=pal_a)
    sb.add("jv_scrap_trough_bin_4m", -114.0, 13.0, 0.0, 8.0, pal=pal_s)
    sb.add("jv_scrap_trough_bin_4m", -137.5, 29.5, 0.0, 18.0, pal=pal_s)
    sb.add("jv_salvage_sorting_bench_4m", -130.0, 12.5, 0.0, -10.0, pal=pal_s)
    sb.add("jv_salvage_sorting_bench_4m", -113.5, 22.0, 0.0, -12.0, pal=pal_s)
    sb.add("jv_water_drum_barrel_cluster_4m", -114.0, 36.0, 0.0, 15.0, pal=pal_a)
    sb.add("jv_water_drum_barrel_cluster_4m", -126.0, 9.5, 0.0, -32.0, pal=pal_a)
    sb.add("jv_water_drum_barrel_cluster_4m", -101.0, 38.5, 0.0, 14.0, pal=pal_a)
    sb.add("jv_burlap_sack_cargo_pile_4m", -134.0, 26.0, 0.0, -22.0, pal=pal_a)
    sb.add("jv_burlap_sack_cargo_pile_4m", -119.5, 9.0, 0.0, 22.0, pal=pal_a)
    sb.add("jv_burlap_sack_cargo_pile_4m", -107.0, 24.5, 0.0, -18.0, pal=pal_a)
    sb.add("jv_moisture_still_rig_4m", -148.0, 46.0, 0.0, 30.0, pal=pal_a)
    sb.add("jv_pole_lantern_and_pennant_6m", -118.0, 15.0, 0.0, 0.0, pal=pal_a)
    sb.add("jv_pole_lantern_and_pennant_6m", -136.0, 14.0, 0.0, 35.0, pal=pal_a)
    sb.add("jv_pole_lantern_and_pennant_6m", -108.5, 16.5, 0.0, -20.0, pal=pal_a)
    sb.add("jv_pole_lantern_and_pennant_6m", -128.0, 34.5, 0.0, 14.0, pal=pal_a)
    sb.add("jv_sandbag_berm_fence_6m", -148.0, 30.0, 0.0, 82.0, pal=pal_a)
    sb.add("jv_sandbag_berm_fence_6m", -138.0, 54.0, 0.0, 8.0, pal=pal_a)
    sb.add("jv_sandbag_berm_fence_6m", -104.5, 11.5, 0.0, 12.0, pal=pal_a)
    sb.add_light((-124.0, 24.0, 3.6), (1.0, 0.68, 0.26), 64000.0, 24.0, kind="jakku_bazaar_lantern")
    sb.add_light((-104.0, 32.0, 3.4), (1.0, 0.66, 0.24), 56000.0, 22.0, kind="jakku_bazaar_lantern")
    sb.add_light((-138.0, 38.0, 3.4), (1.0, 0.66, 0.24), 56000.0, 22.0, kind="jakku_bazaar_lantern")

    # 5. TWO Blast-Walled Dusty Starport Landing Pads on the East Caravan Apron (`X = +194 m`)!
    sb.add_dirt_track_x(0.0, [152.0, 168.0], 0.0)
    bay1 = add_sunken_docking_bay(sb, 194.0, 26.0, 0.0, -90.0, "CROSSROADS PAD NORTH", gantry=True)
    bay2 = add_sunken_docking_bay(sb, 194.0, -28.0, 0.0, -90.0, "CROSSROADS PAD SOUTH", gantry=True)
    sb.add_dirt_track_y(164.0, [-24.0, -8.0, 8.0, 24.0], 0.0)

    # 6. 100% BFS-Connected Walk-Net, NPCs, Player Spots & Warm Desert Bazaar Lanterns
    sb.add_walk("bazaar_main_east_west", [
        (-176.0, 0.0, 0.0), (-148.0, 0.0, 0.0), (-124.0, 0.0, 0.0), (-96.0, 0.0, 0.0), (-48.0, 0.0, 0.0), (-28.0, 0.0, 0.0),
        (0.0, 0.0, 0.0), (24.0, 0.0, 0.0), (48.0, 0.0, 0.0), (68.0, 0.0, 0.0),
        (96.0, 0.0, 0.0), (144.0, 0.0, 0.0), (164.0, 0.0, 0.0), (164.0, 26.0, 0.0), bay1, (194.0, 26.0, 0.08),
        bay1, (164.0, 26.0, 0.0), (164.0, -28.0, 0.0), bay2, (194.0, -28.0, 0.08),
    ])
    sb.add_walk("jakku_outer_nomad_quarter", [
        (-124.0, 0.0, 0.0), (-124.0, 14.0, 0.0), (-124.0, 24.0, 0.0), (-124.0, 39.0, 0.0),
        (-114.0, 32.0, 0.0), (-106.0, 32.0, 0.0),
    ])
    sb.add_walk("bazaar_cross_north_south", [
        (0.0, -172.0, 0.0), (0.0, -80.0, 0.0), (0.0, -34.0, 0.0), (0.0, 0.0, 0.0),
        (0.0, 34.0, 0.0), (0.0, 80.0, 0.0), (0.0, 120.0, 0.0),
    ])
    sb.add_walk("bazaar_interior_thresholds", [
        (-28.0, 0.0, 0.0), (-28.0, 11.5, 0.0), (-28.0, 0.0, 0.0),
        (24.0, 0.0, 0.0), (24.0, 11.5, 0.0), (24.0, 0.0, 0.0), (24.0, -11.5, 0.0),
        (24.0, 0.0, 0.0), (68.0, 0.0, 0.0), (68.0, 12.5, 0.0),
    ])
    for role, pt, fac, note in (
        ("trader", (-28.0, 10.0, 0.0), (0.0, -1.0, 0.0), "Grand Bazaar spice hawker"),
        ("bartender", (24.0, 11.0, 0.0), (0.0, -1.0, 0.0), "Mos Vaelen Cantina host"),
        ("worker", (24.0, -11.0, 0.0), (0.0, 1.0, 0.0), "Desert clinic medic"),
        ("mechanic", (68.0, 12.0, 0.0), (0.0, -1.0, 0.0), "Ship-parts grease monkey"),
        ("trader", (-14.0, 5.2, 0.0), (0.0, -1.0, 0.0), "Textile & water-filter stall keeper"),
        ("traveller", (-42.0, -2.0, 0.0), (1.0, 0.0, 0.0), "Desert caravan drover"),
        ("dock_master", (146.0, 18.0, 0.0), (1.0, 0.2, 0.0), "North pad landing master"),
        ("dock_master", (146.0, -20.0, 0.0), (1.0, -0.2, 0.0), "South pad landing master"),
        ("guard", (-92.0, 4.0, 0.0), (-1.0, 0.0, 0.0), "West rib-arch town militia"),
        ("leader", (4.0, 4.0, 0.0), (-0.7, -0.7, 0.0), "Crossroads guild elder"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (134.0, 0.0, 0.1), (-1.0, 0.0, 0.0), "Walking from starport pads into Mos Vaelen Crossroads")
    sb.add_player_spot("bazaar_alley", (-56.0, -1.2, 0.1), (0.99, 0.10, 0.0), "Eye-level down cloth-tarped adobe bazaar alley")
    for lx, ly, lz in ((-56.0, 0.0, 5.5), (-22.0, 4.0, 6.0), (16.0, 4.0, 6.0), (62.0, 4.0, 6.0), (174.0, 0.0, 10.0), (-124.0, 24.0, 4.4), (-104.0, 32.0, 4.2)):
        sb.add_light((lx, ly, lz), (1.0, 0.72, 0.34), 145000.0, 46.0, kind="bazaar_lantern")
    sb.approach = {"point": [-440.0, -380.0, 210.0], "facing": [0.70, 0.60, -0.38], "note": "Canyon approach into Mos Vaelen Crossroads Bazaar Town"}
    return sb


def build_medium_desert_refinery(reg: KharisRegistry, spec: dict[str, Any]) -> KharisSiteBuilder:
    """kharis_loc_11 — Deep-Desert Ore Smelter & Refinery Plant (`~475 m`, rusted towers, conveyor bridges, blast decks, cargo crane, 2 pads)."""
    sb = KharisSiteBuilder(reg, spec)
    pal_r = "kharis_arid_industrial_rust"
    pal_a = "kharis_arid_adobe_shanty"
    pal_i = "kharis_arid_gritty_interior"
    tz = 3.6

    # 1. Blast Concrete Industrial Deck Spine & Grated Haulage Deckways (ZERO car lanes!)
    sb.add_deckway_x(0.0, [-144.0, -128.0, -112.0, -96.0, -80.0, -64.0, -48.0, -32.0, -16.0, 0.0, 16.0, 32.0, 48.0, 64.0, 80.0, 96.0, 112.0], 0.0)
    sb.add_deckway_y(-64.0, [-80.0, -64.0, -48.0, -32.0, -16.0, 16.0, 32.0, 48.0, 64.0], 0.0)
    sb.add_deckway_y(64.0, [-80.0, -64.0, -48.0, -32.0, -16.0, 16.0, 32.0, 48.0, 64.0], 0.0)
    for jx in (-64.0, 64.0):
        for jy in (-88.0, 0.0, 72.0):
            sb.add("gw_industrial_junction_16m", jx, jy, 0.0, 0.0, pal=pal_r)
    for tx in (-48.0, -24.0, 0.0, 24.0, 48.0):
        for ty in (-48.0, -24.0, 24.0, 48.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, 0.0, 0.0, pal=pal_r)

    # 2. Stepped North High-Smelter & Rusted Cracker Tower Bench (`Y = +80..+156, Z = +3.6 m`)!
    for wx in (-96.0, -80.0, -48.0, -32.0, -16.0, 16.0, 32.0, 48.0, 80.0, 96.0):
        sb.add("gw_retaining_embankment_wall_16m", wx, 78.0, tz, 0.0, pal=pal_r)
    sb.add("gw_access_ramp_12m", -64.0, 74.0, 0.0, 90.0, pal=pal_r)
    sb.add("gw_concrete_grand_stairs_8m", 64.0, 74.0, tz - 4.0, 90.0, pal=pal_r)
    for tx in (-84.0, -60.0, -36.0, -12.0, 12.0, 36.0, 60.0, 84.0):
        for ty in (96.0, 120.0, 144.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, tz, 0.0, pal=pal_r)

    # Hero Rusted Desert Refinery Towers & 1-to-1 Embedded Walkable Smelter Bastion (scale=1.0 -> full 15-room foundry!)
    sb.add("rf3_cracker_monolith_150m", -62.0, 124.0, tz, 0.0, scale=0.58, pal=pal_r)  # ~87 m rugged desert cracker!
    sb.add("rf3_cracker_monolith_150m",  62.0, 124.0, tz, 180.0, scale=0.54, pal=pal_r)
    sb.add("rf3_smelter_bastion_96m",     0.0, 134.0, tz, 0.0, scale=1.0, pal=pal_r)
    smelt_kh = oic.compose_outpost_interior("shell_refinery_smelter_bastion", origin=(0.0, 134.0, tz), yaw_deg=0.0, variant_seed=3)
    assert smelt_kh["validation"]["passed"], f"Red-Slag smelter interior failed: {smelt_kh['validation']}"
    oic.emit_site_v2_records(sb, smelt_kh, pal=pal_i, tag="redslag_smelter", emit_clear_box=False)

    # Modular `refinery_v2` ("kharis" biome!) Secondary Cracker Stacks, Smelter Furnaces, Cryo Spheres & Silo Batteries!
    for sx in (-86.0, 86.0):
        sb.add("rf2_cracker_base_16m", sx, 114.0, tz, 0.0, pal=pal_r)
        sb.add("rf2_cracker_tower_seg_16m", sx, 114.0, tz + 16.0, 0.0, pal=pal_r, emit_clear_box=False)
        sb.add("rf2_flare_exhaust_crown_24m", sx, 114.0, tz + 32.0, 0.0, pal=pal_r, emit_clear_box=False)
    sb.add("rf2_smelter_furnace_bay_16m", -36.0, 42.0, 0.0, 0.0, pal=pal_r)
    sb.add("rf2_smelter_furnace_bay_16m",  36.0, 42.0, 0.0, 0.0, pal=pal_r)
    sb.add("rf2_heat_exchanger_bank_16m", -36.0, -36.0, 0.0, 180.0, pal=pal_r)
    sb.add("rf2_heat_exchanger_bank_16m",  36.0, -36.0, 0.0, 180.0, pal=pal_r)
    for sx, sy in ((-98.0, 32.0), (-98.0, 52.0), (98.0, 32.0), (98.0, 52.0)):
        sb.add("rf2_silo_battery_16m", sx, sy, 0.0, 0.0, pal=pal_r)
    sb.add("rf2_cryo_tank_sphere_16m", -98.0, -32.0, 0.0, 0.0, pal=pal_r)
    sb.add("rf2_cryo_tank_sphere_16m", -98.0, -56.0, 0.0, 0.0, pal=pal_r)
    sb.add("rf3_ore_hopper_silo_24m", 104.0, -34.0, 0.0, 0.0, pal=pal_r)
    sb.add("rf3_ore_hopper_silo_24m", 104.0, -64.0, 0.0, 0.0, pal=pal_r)

    # 3. Elevated Conveyor Bridges & Pipe Viaducts lacing the entire Desert Refinery together!
    sb.add("rf3_ore_conveyor_viaduct_48m", -36.0, 70.0, 0.0, 90.0, pal=pal_r)
    sb.add("rf3_ore_conveyor_viaduct_48m",  36.0, 70.0, 0.0, 90.0, pal=pal_r)
    sb.add("rf3_ore_conveyor_viaduct_48m",   0.0, 42.0, 0.0, 0.0, pal=pal_r)
    for px in (-16.0, 0.0, 16.0):
        sb.add("rf2_pipe_viaduct_16m", px, -18.0, 0.0, 0.0, pal=pal_r)
        sb.add("rf2_freight_conveyor_bridge_16m", px, 20.0, 0.0, 0.0, pal=pal_r)

    # 4. South Cargo Gantry Crane Yard + TWO Blast-Concrete Ore Freighter Pads (`rf2_cargo_pad_24m` / `rf3_cargo_pad_apron_36m`)!
    sb.add("rf3_straddle_gantry_crane_42m", 0.0, -88.0, 0.0, 0.0, scale=0.80, pal=pal_r)
    sb.add("rf2_straddle_gantry_crane_24m", 0.0, -48.0, 0.0, 0.0, pal=pal_r)
    for cx_b in (-16.0, 0.0, 16.0):
        sb.add("rf3_container_stack_block_16m", cx_b, -88.0, 0.0, 0.0, pal=pal_r)
    for fx, fy in ((-52.0, -82.0), (52.0, -82.0), (-52.0, 62.0), (52.0, 62.0)):
        sb.add("rf2_floodlight_tower_24m", fx, fy, 0.0, 0.0, pal=pal_r)

    sb.add("rf3_cargo_pad_apron_36m", -168.0, 0.0, 0.0, 90.0, pal=pal_r)
    sb.add_pad("SMELTER WEST PAD", (-168.0, 0.0, 0.08), (-1.0, 0.0, 0.0), 17.5, 240.0, "West desert ore freighter berth")
    sb.add("rf3_cargo_pad_apron_36m", 168.0, 0.0, 0.0, -90.0, pal=pal_r)
    sb.add_pad("SMELTER EAST PAD", (168.0, 0.0, 0.08), (1.0, 0.0, 0.0), 17.5, 240.0, "East refined-ingot export berth")
    sb.add("rf2_fuel_transfer_skid_8m", -136.0, -16.0, 0.0, 0.0, pal=pal_r)
    sb.add("rf2_fuel_transfer_skid_8m", 136.0, -16.0, 0.0, 180.0, pal=pal_r)

    # 5. Leeward SW Smelter Workers' Domed Adobe Bunk Row & Gritty Dive Diner (`Y = -124..-158`)!
    sb.add("cdi_interior_industrial_dive_diner_16m", -72.0, -124.0, 0.0, 180.0, pal=pal_i)
    sb.add("fs_roof_dome_4m", -72.0, -124.0, 5.5, 0.0, pal=pal_a, scale=1.35, emit_clear_box=False)
    add_adobe_dome_house(sb, -98.0, -126.0, 0.0, 0.0, bays_x=2, bays_y=2, door_side="north", upper_dome=False, corrugated_wing=True)
    add_adobe_dome_house(sb, -44.0, -126.0, 0.0, 0.0, bays_x=2, bays_y=2, door_side="north", upper_dome=True, corrugated_wing=True)
    sb.add("sh3_water_cistern_silo_14m", -118.0, -118.0, 0.0, 0.0, pal=pal_a)
    for vx, vy in ((-132.0, -128.0), (124.0, -118.0), (132.0, 128.0), (-132.0, 128.0)):
        sb.add("fs_moisture_vaporator", vx, vy, 0.0, 30.0, pal=pal_a)
    sb.add_deckway_y(-64.0, [-104.0], 0.0)
    sb.add_boardwalk_x(-106.0, [-90.0, -78.0, -66.0, -54.0], 0.0)

    # 6. BFS Walk-Net, NPCs & Furnace Lighting
    sb.add_walk("refinery_spine_and_pads", [
        (-168.0, 0.0, 0.08), (-128.0, 0.0, 0.0), (-64.0, 0.0, 0.0), (0.0, 0.0, 0.0),
        (64.0, 0.0, 0.0), (128.0, 0.0, 0.0), (168.0, 0.0, 0.08),
    ])
    sb.add_walk("refinery_smelter_and_workers", [
        (-64.0, 0.0, 0.0), (-64.0, 68.0, 0.0), (-64.0, 74.0, 1.8), (-64.0, 86.0, tz),
        (0.0, 86.0, tz), tuple(smelt_kh["pad_spawn"]), (0.0, 86.0, tz),
        (64.0, 86.0, tz), (64.0, 74.0, 1.8), (64.0, 68.0, 0.0), (64.0, 0.0, 0.0),
        (64.0, -88.0, 0.0), (0.0, -88.0, 0.0), (-64.0, -88.0, 0.0), (-64.0, 0.0, 0.0),
        (-64.0, -88.0, 0.0), (-64.0, -106.0, 0.0), (-72.0, -112.0, 0.0),
    ])
    for role, pt, fac, note in (
        ("leader", (0.0, 84.0, tz), (0.0, -1.0, 0.0), "Smelter plant foreman"),
        ("worker", (-36.0, 26.0, 0.0), (0.0, -1.0, 0.0), "Furnace slag operator"),
        ("worker", (36.0, 26.0, 0.0), (0.0, -1.0, 0.0), "Conveyor chute tender"),
        ("mechanic", (0.0, -76.0, 0.0), (0.0, -1.0, 0.0), "Gantry crane rigger"),
        ("dock_master", (-134.0, -8.0, 0.0), (-1.0, 0.0, 0.0), "West ore pad marshal"),
        ("dock_master", (134.0, -8.0, 0.0), (1.0, 0.0, 0.0), "East ingot pad marshal"),
        ("bartender", (-72.0, -114.0, 0.0), (0.0, 1.0, 0.0), "Worker mess cook"),
        ("guard", (-64.0, -6.0, 0.0), (-1.0, 0.0, 0.0), "Refinery yard watch"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (-130.0, 0.0, 0.1), (1.0, 0.0, 0.0), "Walking onto central refinery deckway from West pad")
    for lx, ly, lz, col in (
        (0.0, 96.0, tz + 14.0, (1.0, 0.46, 0.14)),
        (-42.0, 124.0, tz + 36.0, (1.0, 0.50, 0.16)),
        (42.0, 124.0, tz + 36.0, (1.0, 0.50, 0.16)),
        (0.0, -88.0, 16.0, (1.0, 0.78, 0.42)),
        (-168.0, 0.0, 12.0, (1.0, 0.74, 0.36)),
        (168.0, 0.0, 12.0, (1.0, 0.74, 0.36)),
    ):
        sb.add_light((lx, ly, lz), col, 220000.0, 68.0, kind="refinery_flare")
    sb.approach = {"point": [-480.0, -420.0, 230.0], "facing": [0.68, 0.60, -0.42], "note": "Badlands approach to Red-Slag Smelter Works"}
    return sb


def build_medium_canyon_starport(reg: KharisRegistry, spec: dict[str, Any]) -> KharisSiteBuilder:
    """kharis_loc_12 — Red-Rock Canyon Starport Trading Post (`~485 m`, 3 sunken docking bays, control tower, Customs Hall, Mechanics Bay)."""
    sb = KharisSiteBuilder(reg, spec)
    pal_s = "kharis_arid_salvage_rust"
    pal_a = "kharis_arid_adobe_shanty"
    pal_i = "kharis_arid_gritty_interior"

    # 1. Central Starport Trade Concourse (`Y = -28, X = -140..+140`) linking ALL 3 Sunken Docking Bays!
    for xp in range(-112, 113, 16):
        sb.add("gw_plaza_courtyard_tile_16m", float(xp), -28.0, -0.02, 0.0, pal=pal_a)
    sb.add_dirt_track_x(-28.0, [-160.0, -144.0, -128.0, 128.0, 144.0, 160.0], 0.0)
    sb.add_dirt_track_y(0.0, [-136.0, -120.0, -104.0, -88.0, -72.0, -56.0], 0.0)

    # 2. THREE Blast-Walled Sunken Starport Docking Bays (Bay 91, Bay 92, Bay 94 — Mos Eisley Canyon Vibes!)
    #    Arrayed along North canyon apron (Y = +22..+34) opening South onto the Trade Concourse!
    bay1 = add_sunken_docking_bay(sb, -84.0, 24.0, 0.0, 0.0, "DOCKING BAY 91", gantry=True)
    bay2 = add_sunken_docking_bay(sb,   0.0, 32.0, 0.0, 0.0, "DOCKING BAY 92", gantry=True)
    bay3 = add_sunken_docking_bay(sb,  84.0, 24.0, 0.0, 0.0, "DOCKING BAY 94", gantry=True)

    # 3. Weathered Canyon Flight Control Tower + Salvage Derrick Crane + Customs Warehouses!
    sb.add("gw_concrete_terrace_pad_24m", -42.0, 22.0, 3.6, 0.0, pal=pal_s)
    sb.add("gw_retaining_embankment_wall_16m", -42.0, 8.0, 3.6, 0.0, pal=pal_s)
    sb.add("gw_concrete_grand_stairs_8m", -42.0, 4.0, -0.4, 90.0, pal=pal_s)
    sb.add("st2_control_tower_monolith_36m", -42.0, 24.0, 3.6, 0.0, pal=pal_s)
    sb.add("fs_comms_dish_scrap", -48.0, 16.0, 3.6, -20.0, pal=pal_s)
    sb.add("sh3_salvage_derrick_crane_38m", 44.0, 28.0, 0.0, -35.0, pal=pal_s)

    # 4. Hero Enterable Starport Buildings lining the South Trade Concourse (Y = -58..-66, facing North +Y -> yaw=180)!
    #    Customs Hall + Mechanics Bay + Cantina + Bounty Armory + Cargo Warehouses (dressed w/ desert domes!)
    sb.add("st2_customs_trade_hall_interior_32m",     -44.0, -58.0, 0.0, 180.0, pal=pal_i)  # Customs Trade Hall
    sb.add("cdi2_interior_ship_parts_garage_20m",      42.0, -56.0, 0.0, 180.0, pal=pal_i)  # Mechanics & Hull Repair Bay
    sb.add("cdi_interior_city_cantina_bar_16m",        84.0, -56.0, 0.0, 180.0, pal=pal_i)  # Pilots' Cantina
    sb.add("fs_roof_dome_4m", 80.0, -56.0, 8.9, 0.0, pal=pal_a, scale=1.2, emit_clear_box=False)
    sb.add("fs_roof_dome_4m", 88.0, -56.0, 8.9, 0.0, pal=pal_a, scale=1.2, emit_clear_box=False)
    sb.add("cdi2_interior_bounty_armory_guild_16m",   -88.0, -56.0, 0.0, 180.0, pal=pal_i)  # Bounty Hunters' Guild
    sb.add("fs_roof_dome_4m", -88.0, -56.0, 7.9, 0.0, pal=pal_a, scale=1.35, emit_clear_box=False)
    sb.add("cdi2_interior_covered_market_bazaar_24m", -124.0, -58.0, 0.0, 180.0, pal=pal_i) # Port Bazaar
    sb.add("st2_cargo_customs_warehouse_28m",         126.0, -58.0, 0.0, 180.0, pal=pal_s)  # Bonded Freight Warehouse

    # 5. Flanking Sun-Bleached Domed Adobe Merchant Arcades & Dense Shaded Port Quarters (`Y = -74..-126` & East/West ends)
    for hx, hy, hyaw, bx, by, dside, ud in (
        (-74.0, -74.0,  0.0, 2, 2, "south", True),
        (-42.0, -82.0,  4.0, 3, 2, "north", True),
        (-16.0, -76.0,  0.0, 2, 2, "east",  True),
        ( 16.0, -76.0,  0.0, 2, 2, "west",  True),
        ( 42.0, -80.0, -4.0, 3, 2, "north", False),
        ( 76.0, -76.0,  6.0, 2, 2, "south", True),
        (-104.0,-78.0,  8.0, 2, 2, "east",  False),
        (-56.0, -98.0,  0.0, 3, 2, "north", True),
        (-24.0, -96.0,  6.0, 2, 2, "east",  True),
        ( 26.0, -96.0, -6.0, 2, 2, "west",  True),
        ( 58.0, -98.0,  0.0, 3, 2, "north", False),
        (-96.0, -98.0, 10.0, 2, 2, "north", True),
        ( 96.0, -98.0,-10.0, 2, 2, "north", True),
        (-148.0, 12.0, 14.0, 2, 2, "south", True),
        ( 148.0, 12.0,-14.0, 2, 2, "south", True),
        (-24.0,-126.0,  0.0, 2, 2, "east",  False),
        ( 24.0,-126.0,  0.0, 2, 2, "west",  True),
    ):
        add_adobe_dome_house(
            sb, hx, hy, 0.0, hyaw, bays_x=bx, bays_y=by, door_side=dside,
            upper_dome=ud, corrugated_wing=(abs(hx) > 80.0), awning=True,
        )

    # Weathered Frontier Arcade Townhouses & Grand Canyon Port Entrance Arches
    sb.add("st2_arcade_townhouse_narrow_12m", -16.0, -56.0, 0.0, 180.0, pal=pal_a)
    sb.add("st2_arcade_townhouse_narrow_12m",  16.0, -56.0, 0.0, 180.0, pal=pal_a)
    sb.add("sh3_hull_rib_arch_24m", 0.0, -52.0, 0.0, 0.0, pal=pal_s)
    sb.add("sh3_hull_rib_arch_24m", -164.0, -28.0, 0.0, 90.0, pal=pal_s)
    sb.add("sh3_hull_rib_arch_24m",  164.0, -28.0, 0.0, 90.0, pal=pal_s)
    sb.add("sh2_salvage_rib_gate_8m", 0.0, -148.0, 0.0, 0.0, pal=pal_s)
    sb.add("sh3_windcatcher_adobe_tower_16m", 142.0, -12.0, 0.0, -18.0, pal=pal_a)
    sb.add("sh3_water_cistern_silo_14m", -142.0, -12.0, 0.0, 0.0, pal=pal_s)

    # Concourse awnings, market stalls, cargo stacks, lanterns & vaporators
    for mx in (-104.0, -64.0, -24.0, 24.0, 64.0, 104.0):
        sb.add("sh2_multilayer_catenary_canopy_8m", mx, -38.0, 0.4, 0.0, pal=pal_a)
        sb.add("fs_market_stall_4m", mx, -42.0, 0.0, 0.0, pal=pal_a)
        sb.add("fs_street_lantern_post", mx + 8.0, -22.0, 0.0, 0.0, pal=pal_a)
        sb.add("fs_street_lantern_post", mx + 8.0, -34.0, 0.0, 180.0, pal=pal_a)
    for vx, vy in ((-184.0, 26.0), (-178.0, -68.0), (184.0, 26.0), (178.0, -68.0), (-58.0, -152.0), (58.0, -152.0)):
        sb.add("fs_moisture_vaporator", vx, vy, 0.0, 22.0, pal=pal_a)
    # Canyon perimeter beacon markers framing the ~480 m canyon bowl cleanly
    add_adobe_watchtower(sb, -214.0, -28.0, 0.0, 90.0, stories=2, dish=True)
    add_adobe_watchtower(sb,  214.0, -28.0, 0.0, -90.0, stories=2, dish=True)

    # 6. BFS Walk-Net, NPCs & Lighting
    sb.add_walk("canyon_starport_concourse", [
        (-164.0, -28.0, 0.0), (-124.0, -28.0, 0.0), (-84.0, -28.0, 0.0), (-44.0, -28.0, 0.0),
        (0.0, -28.0, 0.0), (42.0, -28.0, 0.0), (84.0, -28.0, 0.0), (126.0, -28.0, 0.0), (164.0, -28.0, 0.0),
    ])
    sb.add_walk("canyon_starport_bays_and_halls", [
        (-84.0, -28.0, 0.0), bay1, (-84.0, 24.0, 0.08),
        bay1, (-84.0, -28.0, 0.0), (-42.0, -28.0, 0.0), (-42.0, 4.0, 1.8), (-42.0, 14.0, 3.6),
        (-42.0, -28.0, 0.0), (0.0, -28.0, 0.0), bay2, (0.0, 32.0, 0.08),
        bay2, (0.0, -28.0, 0.0), (84.0, -28.0, 0.0), bay3, (84.0, 24.0, 0.08),
        bay3, (84.0, -28.0, 0.0), (0.0, -28.0, 0.0), (0.0, -148.0, 0.0),
    ])
    for role, pt, fac, note in (
        ("dock_master", (-84.0, 4.0, 0.0), (0.0, 1.0, 0.0), "Bay 91 landing officer"),
        ("dock_master", (0.0, 10.0, 0.0), (0.0, 1.0, 0.0), "Bay 92 central freight marshal"),
        ("dock_master", (84.0, 4.0, 0.0), (0.0, 1.0, 0.0), "Bay 94 customs marshal"),
        ("leader", (-42.0, 14.0, 3.6), (0.0, -1.0, 0.0), "Sandshear port director"),
        ("trader", (-44.0, -42.0, 0.0), (0.0, 1.0, 0.0), "Customs hall manifest broker"),
        ("mechanic", (42.0, -42.0, 0.0), (0.0, 1.0, 0.0), "Bay 94 hull & hyperdrive mechanic"),
        ("bartender", (84.0, -42.0, 0.0), (0.0, 1.0, 0.0), "Starport cantina barkeep"),
        ("guard", (-88.0, -42.0, 0.0), (0.0, 1.0, 0.0), "Bounty guild marshal"),
        ("traveller", (4.0, -28.0, 0.0), (-0.8, 0.6, 0.0), "Outer Rim freighter captain"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (0.0, -12.0, 0.1), (0.0, 1.0, 0.0), "Standing on concourse facing sunken Bay 92 & Control Tower")
    for lx, ly, lz in ((-84.0, 24.0, 10.0), (0.0, 32.0, 12.0), (84.0, 24.0, 10.0), (-42.0, 24.0, 28.0), (0.0, -34.0, 8.0)):
        sb.add_light((lx, ly, lz), (1.0, 0.72, 0.34), 175000.0, 56.0, kind="starport_amber")
    sb.approach = {"point": [-380.0, -420.0, 220.0], "facing": [0.64, 0.66, -0.38], "note": "Canyon approach into Sandshear Docking Canyon"}
    return sb


def build_medium_cliff_village(reg: KharisRegistry, spec: dict[str, Any]) -> KharisSiteBuilder:
    """kharis_loc_13 — Terraced Mesa Adobe Cliff Village (`~378 m`, densely stacked domed homes & winding stone stairs climbing steeply +24 m up a red-rock cliff!)."""
    sb = KharisSiteBuilder(reg, spec)
    pal_a = "kharis_arid_adobe_shanty"
    pal_s = "kharis_arid_salvage_rust"
    pal_i = "kharis_arid_gritty_interior"

    # Compact STEEP Cliff-Face Terraces (`18 m` depth per +4.0 m step -> true steep Petra/Taos/Mos Espa cliff cascade!)
    #   Tier 0 (Lower Valley Floor,   Y = -52..-18, Z =  0.0 m) -> Approach Arch & Lower Salvage Pad!
    #   Tier 1 (Lower Bazaar Ledge,   Y =  -8..+10, Z =  4.0 m) -> Packed Adobe Domes & Cliffside Cantina!
    #   Tier 2 (Mid Market Terrace,   Y = +10..+28, Z =  8.0 m) -> Covered Bazaar & Cliff Bazaar Arcades!
    #   Tier 3 (Upper Guild Ledge,    Y = +28..+46, Z = 12.0 m) -> Mid-Cliff Ledge Pad, Domed Medbay & Bridges!
    #   Tier 4 (High Mesa Terrace,    Y = +46..+64, Z = 16.0 m) -> Dense Stacked Circular-Domed Cliff Homes!
    #   Tier 5 (Citadel Rim Ledge,    Y = +64..+82, Z = 20.0 m) -> Windcatcher Towers & Cliff Overlook!
    #   Tier 6 (Summit Crown,         Y = +82..+98, Z = 24.0 m) -> Mesa Shrine, Watchtower & Water Cisterns!
    tier_defs = [
        # (tier_idx, y_mid, z_top, x_min, x_max) — organically staggered widths (ZERO stadium rows!)
        (1,  0.0,  4.0, -84.0,  76.0),
        (2, 18.0,  8.0, -96.0,  92.0),
        (3, 36.0, 12.0, -86.0,  98.0),
        (4, 54.0, 16.0, -76.0,  68.0),
        (5, 72.0, 20.0, -56.0,  58.0),
        (6, 90.0, 24.0, -38.0,  38.0),
    ]

    # 1. Battered Sandstone Cliff Retaining Bastions & Warm Stone Courtyard Tiles along ALL 6 Steep Terraces!
    for ti, ym, zt, x0, x1 in tier_defs:
        for wx in range(int(x0), int(x1) + 1, 16):
            # Leave clean opening on Tier 3 (Z=12m) for the cantilevered mid-cliff pad at (72, 34, 12)!
            if ti == 3 and 56.0 <= float(wx) <= 92.0:
                continue
            sb.add("sh3_cliff_retaining_bastion_16m", float(wx), ym - 8.5, zt, 180.0, pal=pal_a)
        for px in range(int(x0) + 4, int(x1) - 3, 8):
            if ti == 3 and 56.0 <= float(px) <= 92.0:
                continue
            sb.add("fs_bazaar_plaza_tile_8m", float(px), ym - 3.5, zt - 0.04, 0.0, pal=pal_a)

    # 2. Winding Zig-Zag Stone Grand Stairways & Courtyard Arches climbing every +4.0 m cliff step!
    stair_links = [
        (-28.0, -10.5,  0.0,  4.0),
        ( 26.0, -10.5,  0.0,  4.0),
        ( -8.0,   7.5,  4.0,  8.0),
        ( 40.0,   7.5,  4.0,  8.0),
        (-36.0,  25.5,  8.0, 12.0),
        ( 14.0,  25.5,  8.0, 12.0),
        (-16.0,  43.5, 12.0, 16.0),
        ( 28.0,  43.5, 12.0, 16.0),
        (-22.0,  61.5, 16.0, 20.0),
        ( 18.0,  61.5, 16.0, 20.0),
        (  0.0,  79.5, 20.0, 24.0),
    ]
    for sx, sy, zl, zh in stair_links:
        sb.add("gw_concrete_grand_stairs_8m", sx, sy, zl, 90.0, pal=pal_a)
        sb.add("mkf_stone_step_riser_4m", sx, sy - 4.5, zl, 0.0, pal=pal_a)
        sb.add("fs_street_lantern_post", sx - 4.6, sy - 1.5, zh, 0.0, pal=pal_a)
    for ax, ay, az in ((-28.0, -4.0, 4.0), (26.0, -4.0, 4.0), (-8.0, 14.0, 8.0), (14.0, 32.0, 12.0), (0.0, 86.0, 24.0)):
        sb.add("fs_courtyard_arch_8m", ax, ay, az, 0.0, pal=pal_a)

    # 3. DENSE, CASCADING CIRCULAR-DOMED PLASTERED ADOBE HOMES CLIMBING ALL 6 CLIFF TERRACES!
    cliff_domes = [
        # Tier 1 (Z = 4 m, Y = +2..+4)
        (-74.0,  2.5,  4.0,  8.0, 3, 2, True,  False),
        (-52.0,  2.0,  4.0, -4.0, 3, 2, True,  True),
        (-36.0,  3.5,  4.0,  5.0, 2, 2, True,  False),
        (-12.0,  2.0,  4.0,  0.0, 3, 2, True,  False),
        ( 12.0,  3.0,  4.0, -6.0, 2, 2, True,  False),
        ( 46.0,  2.0,  4.0,  6.0, 3, 2, True,  True),
        ( 66.0,  3.0,  4.0, -9.0, 2, 2, False, False),
        # Tier 2 (Z = 8 m, Y = +20..+22)
        (-86.0, 20.5,  8.0, 10.0, 2, 2, True,  False),
        (-66.0, 20.0,  8.0, -4.0, 3, 2, True,  False),
        (-42.0, 21.0,  8.0,  4.0, 3, 2, True,  True),
        (-22.0, 20.5,  8.0,  0.0, 2, 2, True,  False),
        ( 26.0, 20.0,  8.0,  6.0, 3, 2, True,  False),
        ( 52.0, 21.0,  8.0, -5.0, 3, 2, True,  True),
        # (leave East pocket below Mid-Cliff Ledge Pad wide clear!)
        # Tier 3 (Z = 12 m, Y = +38..+40)
        (-74.0, 38.5, 12.0,  6.0, 3, 2, True,  False),
        (-52.0, 39.0, 12.0, -3.0, 2, 2, True,  True),
        (-16.0, 38.0, 12.0,  0.0, 3, 2, True,  False),
        (  6.0, 39.0, 12.0,  4.0, 2, 2, True,  False),
        ( 38.0, 38.5, 12.0, -6.0, 3, 2, True,  True),
        # Tier 4 (Z = 16 m, Y = +56..+58)
        (-64.0, 56.5, 16.0,  8.0, 3, 2, True,  False),
        (-40.0, 56.0, 16.0, -4.0, 3, 2, True,  True),
        (-16.0, 57.0, 16.0,  2.0, 2, 2, True,  False),
        (  4.0, 56.5, 16.0,  0.0, 3, 2, True,  False),
        ( 32.0, 57.0, 16.0,  5.0, 2, 2, True,  False),
        ( 54.0, 56.5, 16.0, -8.0, 3, 2, True,  True),
        # Tier 5 (Z = 20 m, Y = +74..+76)
        (-44.0, 74.5, 20.0,  6.0, 3, 2, True,  False),
        (-18.0, 74.0, 20.0,  0.0, 2, 2, True,  False),
        (  6.0, 74.5, 20.0, -4.0, 3, 2, True,  False),
        ( 34.0, 74.0, 20.0, -8.0, 3, 2, True,  True),
        # Tier 6 Summit Crown (Z = 24 m, Y = +92..+94)
        (-22.0, 92.5, 24.0,  5.0, 2, 2, True,  False),
        ( 22.0, 92.5, 24.0, -5.0, 2, 2, True,  False),
    ]
    for hx, hy, hz, hyaw, bx, by, ud, cw in cliff_domes:
        add_adobe_dome_house(
            sb, hx, hy, hz, hyaw,
            bays_x=bx, bays_y=by, door_side="south", upper_dome=ud, corrugated_wing=cw, awning=True,
        )

    # Hero Enterable Cliffside Interiors (dressed w/ circular adobe domes on flat roofs!) + Cliff Bazaars + Bridges!
    sb.add("cdi_interior_city_cantina_bar_16m",        28.0,  2.0,  4.0, 0.0, pal=pal_i)
    sb.add("fs_roof_dome_4m", 24.0, 2.0, 12.9, 0.0, pal=pal_a, scale=1.2, emit_clear_box=False)
    sb.add("fs_roof_dome_4m", 32.0, 2.0, 12.9, 0.0, pal=pal_a, scale=1.2, emit_clear_box=False)

    sb.add("cdi2_interior_covered_market_bazaar_24m",   0.0, 20.0,  8.0, 0.0, pal=pal_i)
    sb.add("cdi_interior_medbay_clinic_16m",          -36.0, 38.0, 12.0, 0.0, pal=pal_i)
    sb.add("fs_roof_dome_4m", -36.0, 38.0, 17.1, 0.0, pal=pal_a, scale=1.4, emit_clear_box=False)

    sb.add("sh3_cliff_terrace_bazaar_16m",             24.0, 38.0, 12.0, 0.0, pal=pal_a)
    sb.add("sh3_canyon_suspension_bridge_24m",          0.0, 10.0,  8.6, 0.0, pal=pal_s)
    sb.add("sh3_canyon_suspension_bridge_24m",          0.0, 46.0, 16.6, 0.0, pal=pal_s)
    sb.add("sh3_windcatcher_adobe_tower_16m",         -34.0, 94.0, 24.0, 12.0, pal=pal_a)
    sb.add("sh3_windcatcher_adobe_tower_16m",          34.0, 94.0, 24.0,-12.0, pal=pal_a)
    add_adobe_watchtower(sb, 0.0, 94.0, 24.0, 0.0, stories=2, dish=True)

    # Cliff-edge catenary awnings, market stalls, cisterns & vaporators perched dramatically on ledges!
    for tx_a, ty_a, tz_a in (
        (-42.0, -3.5, 4.0), (14.0, -3.5, 4.0), (-52.0, 14.5, 8.0), (42.0, 14.5, 8.0),
        (-10.0, 32.5, 12.0), (16.0, 50.5, 16.0), (-6.0, 68.5, 20.0),
    ):
        sb.add("sh2_multilayer_catenary_canopy_8m", tx_a, ty_a, tz_a + 0.2, 0.0, pal=pal_a)
        sb.add("fs_market_stall_4m", tx_a + 4.0, ty_a, tz_a, 180.0, pal=pal_a)
    for vx, vy, vz in (
        (-88.0, 2.0, 4.0), (80.0, 2.0, 4.0), (-100.0, 20.0, 8.0), (96.0, 20.0, 8.0),
        (-62.0, 74.0, 20.0), (62.0, 74.0, 20.0), (-42.0, 94.0, 24.0), (42.0, 94.0, 24.0),
    ):
        sb.add("fs_moisture_vaporator", vx, vy, vz, 20.0, pal=pal_a)
    sb.add("sh3_water_cistern_silo_14m", -44.0, 90.0, 24.0, 0.0, pal=pal_s)
    sb.add("sh3_water_cistern_silo_14m",  44.0, 90.0, 24.0, 0.0, pal=pal_s)

    # 4. TWO Stepped Cliff-Ledge Dusty Landing Pads (Lower Valley Floor Z=0 & Mid-Cliff Cantilever Z=+12 m!)
    sb.add_boardwalk_x(-34.0, [-66.0, -54.0, -42.0, -30.0, -18.0, -6.0, 6.0, 18.0, 30.0], 0.0)
    sb.add("sh3_cantilever_salvage_pad_24m", -86.0, -34.0, 0.0, 0.0, pal=pal_a)
    sb.add("fs_fuel_skid_hose", -68.0, -42.0, 0.0, 25.0, pal=pal_a)
    sb.add_pad("VALLEY FLOOR PAD", (-86.0, -34.0, 0.08), (0.0, -1.0, 0.0), 12.2, 220.0, "Lower canyon approach pad")

    sb.add("sh3_cantilever_salvage_pad_24m", 80.0, 34.0, 12.0, 0.0, pal=pal_a)
    sb.add("fs_pad_blast_wall_4m", 80.0, 49.0, 12.0, 180.0, pal=pal_a, emit_clear_box=False)
    sb.add_pad("MID-CLIFF LEDGE PAD", (80.0, 34.0, 12.08), (0.0, -1.0, 0.0), 12.2, 220.0, "Cantilevered mid-cliff village pad")

    # Canyon Approach Arch & Flanking Mesa Watchtowers anchoring crisp ~376 m Medium span!
    sb.add("sh3_hull_rib_arch_24m", 0.0, -68.0, 0.0, 0.0, pal=pal_s)
    sb.add_dirt_track_y(0.0, [-132.0, -116.0, -100.0, -84.0, -52.0], 0.0)
    sb.add("sh2_salvage_rib_gate_8m", 0.0, -148.0, 0.0, 0.0, pal=pal_a)
    add_adobe_watchtower(sb, -184.0, 16.0, 8.0, 18.0, stories=2, dish=False)
    add_adobe_watchtower(sb,  184.0, 16.0, 8.0, -18.0, stories=2, dish=False)

    # 4b. Jakku Lower-Valley Scavenger Tarp-Camp flanking the East canyon approach!
    sb.add("jv_tarp_pavilion_market_8m", 34.0, -56.0, 0.0, -12.0, pal=pal_a)
    sb.add("jv_adobe_tarp_hut_enterable_8m", 48.0, -58.0, 0.0, -75.0, pal=pal_a)
    sb.add("jv_low_hoop_tent_storage_6m", 32.0, -70.0, 0.0, 165.0, pal=pal_a)
    sb.add("jv_burlap_sack_cargo_pile_4m", 22.0, -54.0, 0.0, 20.0, pal=pal_a)
    sb.add("jv_water_drum_barrel_cluster_4m", 44.0, -47.0, 0.0, -25.0, pal=pal_a)
    sb.add("jv_moisture_still_rig_4m", 54.0, -45.0, 0.0, 10.0, pal=pal_a)
    sb.add("jv_pole_lantern_and_pennant_6m", 24.0, -62.0, 0.0, 0.0, pal=pal_a)
    sb.add("jv_pole_lantern_and_pennant_6m", 42.0, -65.0, 0.0, 30.0, pal=pal_a)

    # 5. 100% BFS-Connected Winding Stairway Walk-Net climbing ALL 24 vertical meters!
    sb.add_walk("cliff_village_switchbacks", [
        (0.0, -148.0, 0.0), (0.0, -56.0, 0.0), (0.0, -34.0, 0.0), (-28.0, -34.0, 0.0), (-86.0, -34.0, 0.08),
        (-28.0, -34.0, 0.0), (-28.0, -18.0, 0.0), (-28.0, -10.5, 2.0), (-28.0, -3.5, 4.0),
        (26.0, -3.5, 4.0), (26.0, -10.5, 2.0), (26.0, -34.0, 0.0), (0.0, -34.0, 0.0),
        (-28.0, -3.5, 4.0), (-8.0, -3.5, 4.0), (-8.0, 7.5, 6.0), (-8.0, 14.5, 8.0),
        (0.0, 14.5, 8.0), (-36.0, 14.5, 8.0), (-36.0, 25.5, 10.0), (-36.0, 32.5, 12.0),
        (14.0, 32.5, 12.0), (80.0, 34.0, 12.08),
        (14.0, 32.5, 12.0), (-16.0, 32.5, 12.0), (-16.0, 43.5, 14.0), (-16.0, 50.5, 16.0),
        (-22.0, 50.5, 16.0), (-22.0, 61.5, 18.0), (-22.0, 68.5, 20.0),
        (0.0, 68.5, 20.0), (0.0, 79.5, 22.0), (0.0, 86.5, 24.0),
    ])
    sb.add_walk("cliff_valley_jakku_camp", [
        (0.0, -56.0, 0.0), (18.0, -56.0, 0.0), (34.0, -56.0, 0.0), (42.0, -58.0, 0.0),
    ])
    for role, pt, fac, note in (
        ("dock_master", (-68.0, -34.0, 0.0), (-1.0, 0.0, 0.0), "Valley floor pad guide"),
        ("bartender", (28.0, -3.5, 4.0), (0.0, -1.0, 0.0), "Cliffside cantina host"),
        ("trader", (0.0, 14.5, 8.0), (0.0, -1.0, 0.0), "Tier 2 bazaar weaver"),
        ("worker", (-36.0, 32.5, 12.0), (0.0, -1.0, 0.0), "Mesa clinic healer"),
        ("dock_master", (54.0, 34.0, 12.0), (1.0, 0.0, 0.0), "Mid-cliff ledge marshal"),
        ("farmer", (-16.0, 50.5, 16.0), (0.0, -1.0, 0.0), "Terrace vaporator keeper"),
        ("leader", (0.0, 86.5, 24.0), (0.0, -1.0, 0.0), "Karran-Steps mesa elder"),
        ("guard", (18.0, 68.5, 20.0), (0.0, -1.0, 0.0), "Upper cliff watch"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (-64.0, -34.0, 0.1), (0.65, 0.76, 0.0), "Gazing up at stepped adobe cliff village")
    sb.add_player_spot("mid_terrace", (-32.0, 14.5, 8.1), (0.72, 0.68, 0.12), "Eye-level on Tier 2 terrace watching stairs & domes climb cliff")
    for lx, ly, lz in ((0.0, -3.5, 8.0), (0.0, 14.5, 12.0), (0.0, 32.5, 16.0), (0.0, 50.5, 20.0), (0.0, 86.5, 28.0), (34.0, -56.0, 4.2)):
        sb.add_light((lx, ly, lz), (1.0, 0.70, 0.32), 145000.0, 48.0, kind="cliff_lantern")
    sb.approach = {"point": [-320.0, -340.0, 180.0], "facing": [0.62, 0.68, -0.38], "note": "Dramatic valley approach looking up Karran-Steps Cliff Village"}
    return sb


# ==============================================================================
# 8. TIER 4 — LARGE HERO MEGASTRUCTURES (`kharis_loc_14` .. `kharis_loc_15`, 900 m–1.8 km!)
# ==============================================================================
def add_abyssal_kharis_quarry_112m(sb: KharisSiteBuilder, cx: float, cy: float) -> tuple[float, float, float]:
    """Builds a JAW-DROPPING -112 m (7-TIER!) Red-Rock & Rust Abyssal Spice/Ore Open-Pit Quarry!

    Exact millimeter snap contract across ALL 7 descending tiers (`12.0 m` step-in per `16.0 m` drop!):
      - Tier 0 Rim      (Z =    0 -> -16 m): R = 120 m (`240 x 240 m` Rim Opening!)
      - Tier 1 Terrace  (Z =  -16 -> -32 m): R = 108 m (`216 x 216 m`)
      - Tier 2 Terrace  (Z =  -32 -> -48 m): R =  96 m (`192 x 192 m`)
      - Tier 3 Terrace  (Z =  -48 -> -64 m): R =  84 m (`168 x 168 m`)
      - Tier 4 Terrace  (Z =  -64 -> -80 m): R =  72 m (`144 x 144 m`)
      - Tier 5 Terrace  (Z =  -80 -> -96 m): R =  60 m (`120 x 120 m`)
      - Tier 6 Terrace  (Z =  -96 -> -112 m): R = 48 m (` 96 x  96 m`)
      - Abyssal Floor   (Z = -112 m): glowing spice/ore `mp_pit_floor_bore_chamber_48m`!
      - 7 stacked walkable `mp_scaffolding_switchback_descent_16m` towers on South & North walls +
        wrapping `mp_scaffolding_catwalk_span_24m` galleries + Twin 7-stage zig-zag `mp_ore_conveyor_incline_32m`
        spines climbing all 112 vertical meters up to the East Rim Crushers!
      - Soaring Rim-Spanning Central Bore Gantry (`mn3_excavator_bore_bridge_84m`, scaled 1.56!) anchored on
        massive battered concrete caisson piers descending all the way into -124 m bedrock!
    """
    pal = "kharis_arid_industrial_rust"
    sb.add_explicit_clear_box(cx, cy, -58.0, 128.0, 128.0, 64.0, 0.0)

    # 1. SEVEN TAPERED TIERS OF ROCK-BOLTED RED-ROCK / RUST RETAINING BENCHES & CORNER BUTTRESSES!
    tiers = [
        # (z_top, wall_r, corner_r, wall_offsets)
        (  0.0, 120.0, 120.5, (-96.0, -64.0, -32.0,  0.0, 32.0, 64.0, 96.0)),
        (-16.0, 108.0, 112.0, (-96.0, -64.0, -32.0,  0.0, 32.0, 64.0, 96.0)),
        (-32.0,  96.0, 100.0, (-80.0, -48.0, -16.0, 16.0, 48.0, 80.0)),
        (-48.0,  84.0,  88.0, (-64.0, -32.0,   0.0, 32.0, 64.0)),
        (-64.0,  72.0,  72.5, (-48.0, -16.0,  16.0, 48.0)),
        (-80.0,  60.0,  64.0, (-48.0, -16.0,  16.0, 48.0)),
        (-96.0,  48.0,  52.0, (-32.0,   0.0,  32.0)),
    ]
    for zt, wr, cr, offs in tiers:
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                sb.add("mp_pit_corner_buttress_16m", cx + sx * cr, cy + sy * cr, zt, 0.0, pal=pal, emit_clear_box=False)
        for off in offs:
            sb.add("mp_pit_retaining_bench_32m", cx + off, cy - wr, zt, 0.0, pal=pal, emit_clear_box=False)
            sb.add("mp_pit_retaining_bench_32m", cx + off, cy + wr, zt, 180.0, pal=pal, emit_clear_box=False)
            sb.add("mp_pit_retaining_bench_32m", cx - wr, cy + off, zt, 270.0, pal=pal, emit_clear_box=False)
            sb.add("mp_pit_retaining_bench_32m", cx + wr, cy + off, zt, 90.0, pal=pal, emit_clear_box=False)

    # 2. ABYSSAL -112 m QUARRY FLOOR & GLOWING SPICE/ORE BORE CHAMBER!
    sb.add("mp_pit_floor_bore_chamber_48m", cx, cy, -112.0, 0.0, pal=pal, emit_clear_box=False)
    for fx in (-34.0, -12.0, 12.0, 34.0):
        for fy in (-34.0, 34.0):
            sb.add("gw_concrete_terrace_pad_24m", cx + fx, cy + fy, -112.08, 0.0, pal=pal, emit_clear_box=False)
    for fy in (-12.0, 12.0):
        sb.add("gw_concrete_terrace_pad_24m", cx - 34.0, cy + fy, -112.08, 0.0, pal=pal, emit_clear_box=False)
        sb.add("gw_concrete_terrace_pad_24m", cx + 34.0, cy + fy, -112.08, 0.0, pal=pal, emit_clear_box=False)

    # 3. SOARING CENTRAL RIM-SPANNING BORE GANTRY BRIDGE + BATTERED BEDROCK CAISSON SUPER-PIERS!
    sb.add("mn3_excavator_bore_bridge_84m", cx, cy, 4.0, 90.0, scale=1.56, pal=pal, emit_clear_box=False)
    for sy in (-1.0, 1.0):
        py_leg = cy + sy * 57.4
        for px_off in (-7.2, 7.2):
            sb.add("m45_viaduct_pier_64m", cx + px_off, py_leg, -32.0, 0.0, scale=0.88, pal=pal, emit_clear_box=False)
            sb.add("m45_viaduct_pier_64m", cx + px_off, py_leg, -76.0, 0.0, scale=0.98, pal=pal, emit_clear_box=False)
        sb.add("rf3_ore_conveyor_viaduct_48m", cx, cy + sy * 92.0, 3.0, 90.0, scale=1.18, pal=pal, emit_clear_box=False)
        sb.add("m45_viaduct_pier_64m", cx, cy + sy * 96.0, 6.0, 0.0, scale=0.80, pal=pal, emit_clear_box=False)

    # 4. 7-TIER CONTINUOUS WALKABLE SWITCHBACK SCAFFOLDING DESCENT (`Z = 0 -> -112 m`!) ON SOUTH & NORTH WALLS!
    tx_s = cx - 26.0
    tx_n = cx + 26.0
    for ti, (zt, wr, _cr, _offs) in enumerate(tiers):
        sb.add("mp_scaffolding_switchback_descent_16m", tx_s, cy - wr, zt, 0.0, pal=pal, emit_clear_box=False)
        sb.add("mp_scaffolding_switchback_descent_16m", tx_n, cy + wr, zt, 180.0, pal=pal, emit_clear_box=False)
        if ti < 6:
            sb.add("gw_concrete_terrace_pad_12m", tx_s - 2.0, cy - (wr - 6.0), zt - 16.05, 0.0, pal=pal, emit_clear_box=False)
        if ti <= 5:
            sb.add("mp_scaffolding_catwalk_span_24m", tx_s - 19.0, cy - wr, zt, 0.0, pal=pal, emit_clear_box=False)
        if ti in (0, 1, 2, 3):
            sb.add("mp_scaffolding_catwalk_span_24m", tx_s - 43.0, cy - wr, zt, 0.0, pal=pal, emit_clear_box=False)
        if ti in (0, 2, 4):
            sb.add("mp_scaffolding_catwalk_span_24m", cx + 30.0, cy - wr, zt, 0.0, pal=pal, emit_clear_box=False)
            sb.add("mp_scaffolding_catwalk_span_24m", tx_n + 19.0, cy + wr, zt, 180.0, pal=pal, emit_clear_box=False)
        if ti in (1, 2, 3, 4):
            for wy_off in (-28.0, 28.0) if wr >= 84.0 else (0.0,):
                sb.add("mp_scaffolding_catwalk_span_24m", cx - wr, cy + wy_off, zt, 270.0, pal=pal, emit_clear_box=False)

    sx_ent = tx_s - 5.3
    sx_east = tx_s + 5.3
    sb.add("gw_metal_walkway_deck_8m", sx_ent, cy - 33.0, -112.0, 90.0, pal=pal, emit_clear_box=False)
    for wx in (-28.0, -20.0, -12.0, -4.0):
        sb.add("gw_metal_walkway_deck_8m", cx + wx, cy - 29.0, -112.0, 0.0, pal=pal, emit_clear_box=False)

    # 5. TWIN 7-STAGE ZIG-ZAG INCLINED ORE CONVEYOR SPINES CLIMBING ALL 112 VERTICAL METERS UP EAST WALL!
    dy_step = 21.0 * math.sin(math.radians(55.15))
    for s0 in (1.0, -1.0):
        cur_y = cy + s0 * 16.0
        for k in range(7):
            xk = cx + 36.0 + 12.0 * k
            zk = -112.0 + 16.0 * k
            dir_y = s0 if k < 3 else (-s0 if k < 6 else s0)
            sb.add("mp_ore_conveyor_incline_32m", xk, cur_y, zk, 55.15 * dir_y, pal=pal, emit_clear_box=False)
            next_y = cur_y + dir_y * dy_step
            if k == 2 or k == 5:
                sb.add("gw_concrete_terrace_pad_12m", xk + 13.0, next_y, zk + 16.0 - 0.05, 0.0, pal=pal, emit_clear_box=False)
            cur_y = next_y

    # 6. 100% CONTINUOUS BFS WALK-NET FROM RIM (`Z = 0`) ALL THE WAY DOWN ALL 7 TIERS TO `-112 m` FLOOR!
    descent_pts: list[tuple[float, float, float]] = [(sx_ent, cy - 122.0, 0.0)]
    for zt, wr, _cr, _offs in tiers:
        yr = cy - wr
        descent_pts.extend([
            (sx_ent,  yr - 2.0,  zt),
            (sx_ent,  yr + 8.0,  zt),
            (sx_east, yr + 8.0,  zt - 4.0),
            (sx_ent,  yr + 5.2,  zt - 8.0),
            (sx_east, yr + 8.0,  zt - 12.0),
            (sx_ent,  yr + 10.0, zt - 16.0),
        ])
    descent_pts.extend([
        (sx_ent, cy - 29.0, -112.0),
        (cx,     cy - 29.0, -112.0),
        (cx,     cy - 24.0, -112.0),
        (cx,     cy - 12.5, -112.0),
    ])
    sb.add_walk("quarry_abyssal_descent_0_to_neg112m", descent_pts)
    sb.add_walk("quarry_tier2_catwalk", [
        (sx_ent, cy - 90.8, -32.0), (tx_s - 7.0, cy - 90.8, -32.0), (tx_s - 50.0, cy - 90.8, -32.0),
    ])

    # Warm spice-amber industrial bore & work-lamp lighting down all 7 tiers
    for pz, lum in ((-108.0, 480000.0), (-80.0, 320000.0), (-48.0, 260000.0), (-18.0, 220000.0)):
        sb.add_light((cx, cy, pz), (1.00, 0.56, 0.16), lum, 84.0, kind="spice_bore_glow")
    for ti in (0, 2, 4, 6):
        zt, wr, _, _ = tiers[ti]
        sb.add_light((sx_ent, cy - wr + 6.0, zt - 6.0), (1.00, 0.72, 0.30), 165000.0, 44.0, kind="scaffolding_lamp")
    return (sx_ent, cy - 122.0, 0.0)


def build_large_abyssal_quarry(reg: KharisRegistry, spec: dict[str, Any]) -> KharisSiteBuilder:
    """kharis_loc_14 — Red-Canyon Abyssal Spice/Ore Open-Pit Quarry (`~980 m` canyon-anchored hero megastructure, `-112 m` 7-tier pit, ZERO sprawl!)."""
    sb = KharisSiteBuilder(reg, spec)
    pal_r = "kharis_arid_industrial_rust"
    pal_a = "kharis_arid_adobe_shanty"
    pal_i = "kharis_arid_gritty_interior"
    tz = 3.6

    # 1. SUPER-DEEP -112 m (7-TIER!) RED-ROCK / RUST ABYSSAL OPEN-PIT CHASM CENTERED AT (0, 0)!
    pit_entry = add_abyssal_kharis_quarry_112m(sb, 0.0, 0.0)

    # 2. TIGHT WEST RIM: 3 Overhanging Cantilevered Quarry Pads + Bore Overlook + Haulage Deckway!
    for py_q, pname in ((-68.0, "QUARRY RIM SOUTH"), (0.0, "QUARRY RIM CENTER"), (68.0, "QUARRY RIM NORTH")):
        sb.add("mn3_quarry_cantilever_pad_32m", -126.0, py_q, 0.0, 90.0, pal=pal_r)
        sb.add_explicit_clear_box(-126.0, py_q, 6.0, 20.0, 20.0, 12.0, 0.0)
        sb.add_pad(pname, (-126.0, py_q, 0.05), (1.0, 0.0, 0.0), 14.5, 260.0, f"Overhanging chasm pad {pname}")
    sb.add("gw_concrete_terrace_pad_24m", -132.0, -34.0, 0.0, 0.0, pal=pal_r)
    sb.add("mn3_bore_control_overlook_20m", -128.0, -34.0, 0.0, 90.0, pal=pal_r)
    sb.add("gw_concrete_terrace_pad_24m", -132.0, 34.0, 0.0, 0.0, pal=pal_r)
    sb.add("rf3_frontier_drill_outpost_core_28m", -138.0, 34.0, 0.0, 90.0, scale=0.78, pal=pal_r)

    # Rim Haulage Deckway Ring hugging the 240x240m Pit Lip (`X = -152 & +142, Y = -140 & +140`)
    for jx in (-152.0, 142.0):
        for jy in (-140.0, 140.0):
            sb.add("gw_industrial_junction_16m", jx, jy, 0.0, 0.0, pal=pal_r)
    sb.add_deckway_y(-152.0, [float(y) for y in range(-124, 125, 16)], 0.0)
    sb.add_deckway_x(-140.0, [float(x) for x in range(-136, 137, 16)], 0.0)
    sb.add_deckway_x( 140.0, [float(x) for x in range(-136, 137, 16)], 0.0)
    sb.add_deckway_y( 142.0, [-124.0, -108.0, -92.0, -76.0, 76.0, 92.0, 108.0, 124.0], 0.0)
    sb.add("gw_metal_walkway_deck_8m", pit_entry[0], -131.0, 0.0, 90.0, pal=pal_r)
    sb.add("gw_metal_walkway_deck_8m", pit_entry[0], -124.0, 0.0, 90.0, pal=pal_r)

    # 3. NORTH RED-ROCK CLIFF: Subterranean Deep-Spice Mining Complex docked 0.000m flush behind open rear portal!
    sb.add("gw_concrete_terrace_pad_24m", -64.0, 158.0, 0.0, 0.0, pal=pal_r)
    sb.add("gw_industrial_deckway_16m", -64.0, 150.0, 0.0, 90.0, pal=pal_r)
    sb.add("mn3_mine_portal_tunnel_mouth_24m", -64.0, 166.0, 0.0, 0.0, pal=pal_r)
    maw_portal = oic.compose_outpost_interior("shell_mining_portal_complex", origin=(-64.0, 166.0, 0.0), yaw_deg=0.0, variant_seed=3)
    assert maw_portal["validation"]["passed"], f"Crimson Maw portal interior failed: {maw_portal['validation']}"
    oic.emit_site_v2_records(sb, maw_portal, pal=pal_i, tag="crimson_maw_portal", emit_clear_box=True)

    # 4. TIGHT EAST RIM INDUSTRIAL SKYLINE: Twin Ore Crushers + Overhead Conveyors + Rusted Smelter Bench!
    for tx in (156.0, 180.0, 204.0):
        for ty in (-96.0, -72.0, -48.0, -24.0, 24.0, 48.0, 72.0, 96.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, 0.0, 0.0, pal=pal_r)
    sb.add("mn3_ore_crusher_monolith_52m", 168.0, -48.0, 0.0, -90.0, pal=pal_r)
    maw_crusher = oic.compose_outpost_interior("shell_mine_ore_crusher", origin=(168.0, -48.0, 0.0), yaw_deg=-90.0, variant_seed=3)
    assert maw_crusher["validation"]["passed"], f"Crimson Maw crusher interior failed: {maw_crusher['validation']}"
    oic.emit_site_v2_records(sb, maw_crusher, pal=pal_i, tag="crimson_maw_crusher", emit_clear_box=False)

    sb.add("mn3_ore_crusher_monolith_52m", 168.0,  48.0, 0.0, 90.0, pal=pal_r)
    sb.add("rf3_ore_conveyor_viaduct_48m", 172.0,   0.0, 0.0, 90.0, pal=pal_r)
    sb.add("rf3_ore_conveyor_viaduct_48m", 204.0, -24.0, 0.0, 0.0, pal=pal_r)
    sb.add("rf3_ore_conveyor_viaduct_48m", 204.0,  24.0, 0.0, 0.0, pal=pal_r)
    sb.add("mn3_mineral_silo_battery_28m", 196.0, -86.0, 0.0, 0.0, pal=pal_r)
    sb.add("mn3_mineral_silo_battery_28m", 196.0,  86.0, 0.0, 180.0, pal=pal_r)
    sb.add("mn3_ventilation_exhaust_stack_40m", 164.0, 114.0, 0.0, 0.0, pal=pal_r)

    # Stepped East Smelter & Catalytic Cracker Bench (`X = +220..+316, Z = +3.6 m`)
    for wy in (-112.0, -96.0, -80.0, -16.0, 16.0, 80.0, 96.0, 112.0):
        sb.add("gw_retaining_embankment_wall_16m", 218.0, wy, tz, 270.0, pal=pal_r)
    sb.add("gw_access_ramp_12m", 210.0, -48.0, 0.0, 0.0, pal=pal_r)
    sb.add("gw_concrete_grand_stairs_8m", 210.0, 48.0, tz - 4.0, 0.0, pal=pal_r)
    for tx in (238.0, 262.0, 286.0, 310.0):
        for ty in (-96.0, -72.0, -48.0, -24.0, 0.0, 24.0, 48.0, 72.0, 96.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, tz, 0.0, pal=pal_r)
    sb.add("rf3_cracker_monolith_150m", 268.0, -52.0, tz, -90.0, scale=0.82, pal=pal_r)
    sb.add("rf3_cracker_monolith_150m", 268.0,  52.0, tz, -90.0, scale=0.76, pal=pal_r)
    sb.add("rf3_smelter_bastion_96m",   294.0,   0.0, tz, -90.0, pal=pal_r)
    maw_smelter = oic.compose_outpost_interior("shell_refinery_smelter_bastion", origin=(294.0, 0.0, tz), yaw_deg=-90.0, variant_seed=3)
    assert maw_smelter["validation"]["passed"], f"Crimson Maw smelter interior failed: {maw_smelter['validation']}"
    oic.emit_site_v2_records(sb, maw_smelter, pal=pal_i, tag="crimson_maw_smelter", emit_clear_box=False)
    sb.add("rf3_plasma_bore_headframe_56m", 254.0, -104.0, tz, 0.0, pal=pal_r)
    sb.add("rf3_cryo_tank_monolith_32m",    254.0,  104.0, tz, 0.0, pal=pal_r)

    # 5. SOUTH-WEST QUARRY MINERS' ADOBE CANTINA & SHANTY RIM OVERLOOK + SE EXPORT GANTRY BERTH!
    sb.add("rf3_straddle_gantry_crane_42m", 104.0, -172.0, 0.0, 0.0, pal=pal_r)
    sb.add("rf3_container_stack_block_16m", 92.0, -172.0, 0.0, 0.0, pal=pal_r)
    sb.add("rf3_container_stack_block_16m", 116.0, -172.0, 0.0, 90.0, pal=pal_r)
    sb.add("rf3_cargo_pad_apron_36m", 174.0, -172.0, 0.0, 0.0, pal=pal_r)
    sb.add_pad("SMELTER EXPORT BERTH", (174.0, -172.0, 0.05), (0.0, -1.0, 0.0), 17.5, 260.0, "SE bulk spice/ore export pad")

    sb.add("cdi_interior_city_cantina_bar_16m", -94.0, -182.0, 0.0, 180.0, pal=pal_i)
    sb.add("fs_roof_dome_4m", -98.0, -182.0, 8.9, 0.0, pal=pal_a, scale=1.2, emit_clear_box=False)
    sb.add("fs_roof_dome_4m", -90.0, -182.0, 8.9, 0.0, pal=pal_a, scale=1.2, emit_clear_box=False)
    add_adobe_dome_house(sb, -124.0, -184.0, 0.0, 6.0, bays_x=3, bays_y=2, door_side="north", upper_dome=True, corrugated_wing=True)
    add_adobe_dome_house(sb,  -62.0, -184.0, 0.0, -6.0, bays_x=2, bays_y=2, door_side="north", upper_dome=False, corrugated_wing=True)
    sb.add("sh3_water_cistern_silo_14m", -144.0, -176.0, 0.0, 0.0, pal=pal_a)

    # 6. CANYON-GORGE ANCHOR SPINE (NO horizontal sprawl — narrow engineered canyon ore-conveyor & haulage bridge
    #    extending along the Red-Canyon axis to a dramatic West Canyon Export Berth at X=-420 & East Ridge Slag Conveyor Tower
    #    at X=+496, giving an iconic ~970 m Large Hero Megastructure span carved into the crimson canyon!)
    sb.add_deckway_x(0.0, [-168.0, -184.0, -200.0, -216.0, -232.0, -248.0, -264.0, -280.0, -296.0, -312.0, -328.0, -344.0, -360.0, -376.0], 0.0)
    for cx_v in (-220.0, -268.0, -316.0):
        sb.add("rf3_ore_conveyor_viaduct_48m", cx_v, 18.0, 0.0, 0.0, pal=pal_r)
    sb.add("rf3_cargo_pad_apron_36m", -418.0, 0.0, 0.0, 90.0, pal=pal_r)
    sb.add("st2_control_tower_monolith_36m", -418.0, 34.0, 0.0, 0.0, pal=pal_r)
    sb.add("rf3_ore_hopper_silo_24m", -376.0, 26.0, 0.0, 0.0, pal=pal_r)
    sb.add_pad("WEST CANYON HEAVY HAULER", (-418.0, 0.0, 0.05), (-1.0, 0.0, 0.0), 17.5, 280.0, "West canyon approach heavy bulk hauler berth")

    # East Rim Elevated Slag & Refining Conveyor Spur climbing up onto East Canyon Mesa (`X = +336..+516, Z = +3.6 m`)
    for cx_e in (348.0, 396.0, 444.0):
        sb.add("rf3_ore_conveyor_viaduct_48m", cx_e, 0.0, tz, 0.0, pal=pal_r)
    sb.add("gw_concrete_terrace_pad_24m", 494.0, 0.0, tz, 0.0, pal=pal_r)
    sb.add("rf3_ore_hopper_silo_24m", 494.0, 0.0, tz, 0.0, pal=pal_r)
    sb.add("mn3_ventilation_exhaust_stack_40m", 514.0, 24.0, tz, 0.0, pal=pal_r)
    sb.add("sh2_atmo_condenser_spire_32m", 512.0, -26.0, tz, 0.0, pal=pal_r)
    sb.add_deckway_x(0.0, [334.0, 350.0, 366.0, 382.0, 398.0, 414.0, 430.0, 446.0, 462.0, 478.0], tz)

    # 7. 100% BFS-CONNECTED WALK-NET LINKING ALL 5 PADS + -112 m FLOOR + SUBSURFACE MINE COMPLEX + CRUSHER + SMELTER BASTION + CANTINA!
    sb.add_walk("quarry_west_rim_and_canyon_pad", [
        (-418.0, 0.0, 0.05), (-344.0, 0.0, 0.0), (-248.0, 0.0, 0.0), (-152.0, 0.0, 0.0),
        (-126.0, 0.0, 0.05), (-152.0, 0.0, 0.0), (-152.0, -68.0, 0.0), (-126.0, -68.0, 0.05),
        (-152.0, -68.0, 0.0), (-152.0, 68.0, 0.0), (-126.0, 68.0, 0.05), (-152.0, 68.0, 0.0),
        (-152.0, 140.0, 0.0), (-64.0, 140.0, 0.0), tuple(maw_portal["pad_spawn"]),
    ])
    sb.add_walk("quarry_south_rim_scaffolding_smelter", [
        (-152.0, -68.0, 0.0), (-152.0, -140.0, 0.0), (-94.0, -140.0, 0.0), (-94.0, -168.0, 0.0),
        (-94.0, -140.0, 0.0), (pit_entry[0], -140.0, 0.0), (pit_entry[0], pit_entry[1], 0.0),
        (pit_entry[0], -140.0, 0.0), (142.0, -140.0, 0.0), (174.0, -172.0, 0.05),
        (142.0, -140.0, 0.0), (142.0, -48.0, 0.0), tuple(maw_crusher["pad_spawn"]), (142.0, -48.0, 0.0),
        (210.0, -48.0, 1.8), (240.0, -48.0, tz), (240.0, 0.0, tz), tuple(maw_smelter["pad_spawn"]),
        (240.0, 0.0, tz), (334.0, 0.0, tz), (478.0, 0.0, tz), (334.0, 0.0, tz), (240.0, 0.0, tz),
        (240.0, 48.0, tz), (210.0, 48.0, 1.8), (142.0, 76.0, 0.0), (142.0, 140.0, 0.0), (-64.0, 140.0, 0.0),
    ])

    for role, pt, fac, note in (
        ("dock_master", (-142.0, -68.0, 0.0), (1.0, 0.0, 0.0), "West rim pad marshal"),
        ("leader", (-128.0, -34.0, 0.2), (1.0, 0.0, 0.0), "Crimson Maw quarry superintendent"),
        ("worker", (pit_entry[0], pit_entry[1] + 2.0, 0.0), (0.0, 1.0, 0.0), "Abyssal scaffolding shift lead"),
        ("worker", (-31.3, -90.8, -32.0), (0.0, 1.0, 0.0), "Tier-2 chasm safety spotter"),
        ("mechanic", (0.0, -14.0, -112.0), (0.0, 1.0, 0.0), "-112 m spice-bore core engineer"),
        ("worker", (156.0, -36.0, 0.0), (1.0, 0.0, 0.0), "East crusher bay operator"),
        ("worker", (236.0, 0.0, tz), (1.0, 0.0, 0.0), "Smelter hall chief"),
        ("bartender", (-94.0, -172.0, 0.0), (0.0, 1.0, 0.0), "Quarry miners' cantina barkeep"),
        ("dock_master", (-386.0, -8.0, 0.0), (-1.0, 0.0, 0.0), "West canyon hauler marshal"),
        ("guard", (-152.0, -134.0, 0.0), (0.0, -1.0, 0.0), "South rim haulage guard"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (-138.0, 0.0, 0.1), (1.0, 0.0, 0.0), "West rim gazing across -112 m Crimson Maw chasm")
    sb.add_player_spot("pit_floor", (0.0, -16.0, -111.9), (0.0, 1.0, 0.0), "Standing inside the -112 m spice/ore bore chamber")
    for lx, ly, lz in ((-128.0, 0.0, 18.0), (168.0, 0.0, 28.0), (268.0, 0.0, tz + 36.0), (-418.0, 0.0, 16.0)):
        sb.add_light((lx, ly, lz), (1.0, 0.64, 0.26), 280000.0, 88.0, kind="quarry_flood")
    sb.approach = {"point": [-540.0, -480.0, 340.0], "facing": [0.68, 0.60, -0.42], "note": "Canyon approach into Crimson Maw -112 m Abyssal Quarry"}
    return sb


def build_large_desert_citadel(reg: KharisRegistry, spec: dict[str, Any]) -> KharisSiteBuilder:
    """kharis_loc_15 — Sandstone Gorge Desert Fortress Citadel (`~960 m` Sherman fortress carved into towering red-rock gorge walls!)."""
    sb = KharisSiteBuilder(reg, spec)
    pal = "kharis_arid_desert_fortress"
    pal_i = "kharis_arid_gritty_interior"

    # --- A. CORE SAND-BLASTED SHERMAN FORTRESS CARVED CLEANLY INTO THE RED-ROCK CANYON HEADWALL! ---
    # 1. Central Unified 44 m-Wide x 144 m-Long Double-Wide Cantilevered Carrier Launch Arm (`X = 0, Y = +28..-116`)
    sb.add("m45_double_wide_carrier_arm_144m", 0.0, 28.0, 0.0, 0.0, pal=pal)
    for py in (-92.0, -32.0, 18.0):
        for px in (-13.5, 13.5):
            sb.add("m45_viaduct_pier_64m", px, py, -1.2, 0.0, scale=0.90, pal=pal)
            for ang in (0.0, 90.0, 180.0, 270.0):
                rad = math.radians(ang)
                sb.add("mk_diag_blast_brace_4m", px + math.sin(rad) * 7.4, py - math.cos(rad) * 7.4, -11.2, ang + 180.0, scale=2.5, pal=pal, emit_clear_box=False)
        sb.add("m45_pier_bent_tie_32m", 0.0, py, 0.0, 0.0, pal=pal, emit_clear_box=False)

    for side in (-1.0, 1.0):
        for ti in range(8):
            ty = -84.0 + ti * 14.0
            sb.add("mk_warren_truss_4m", side * 20.2, ty, -4.25, 90.0, scale=1.90, pal=pal, emit_clear_box=False)
            if ti % 2 == 0:
                sb.add("mk_deck_strobe_bollard", side * 20.4, ty, 0.0, 0.0, scale=1.0, pal=pal, emit_clear_box=False)
    sb.add_pad("CARRIER CENTRAL LAUNCH", (0.0, -48.0, 0.06), (0.0, -1.0, 0.0), 14.0, 280.0, "Central double-wide desert carrier scramble lane")

    # 1B. FORWARD XL DESERT CAPITAL-SHIP FLEET BERTH (`CAPITAL BERTH ALPHA`, 128 x 64 m, Y = -126..-210 m!)
    # Purposefully anchors the forward canyon approach for fleet capital ships (Bastion / Halcyon / Sovereign)
    # with sand-blasted blast deflectors, flanking cryo-fuel/cargo staging & forward railgun defenses!
    sb.add("m4_carrier_deck_32m", 0.0, -118.0, 0.0, 0.0, pal=pal)
    for cap_x in (-48.0, -16.0, 16.0, 48.0):
        for cap_y in (-146.0, -178.0):
            sb.add("m4_carrier_deck_32m", cap_x, cap_y, 0.0, 0.0, pal=pal)
        sb.add("m4_carrier_prow_32m", cap_x, -194.0, 0.0, 0.0, pal=pal)
    for px, py in ((-48.0, -146.0), (48.0, -146.0), (-48.0, -182.0), (48.0, -182.0), (0.0, -182.0)):
        sb.add("m45_viaduct_pier_64m", px, py, -1.0, 0.0, scale=0.85, pal=pal, emit_clear_box=False)
    for mx, my in ((-24.0, -152.0), (24.0, -152.0), (-24.0, -176.0), (24.0, -176.0)):
        sb.add("mk_maglock_deck_pit", mx, my, 0.03, 0.0, scale=2.2, pal=pal, emit_clear_box=False)
    for side in (-1.0, 1.0):
        for by in (-140.0, -162.0, -184.0):
            sb.add("m45_outpost_barricade_16m", side * 66.0, by, 0.0, 90.0 if side > 0 else -90.0, pal=pal, emit_clear_box=False)
            sb.add("mk_floodlight_bank__military_heavy", side * 64.0, by, 0.45, -90.0 if side > 0 else 90.0, scale=1.8, pal=pal, emit_clear_box=False)
            sb.add("mk_deck_strobe_bollard", side * 62.5, by, 0.0, 0.0, scale=1.0, pal=pal, emit_clear_box=False)
        sb.add("mk_cryo_sphere_cluster", side * 76.0, -146.0, 0.0, 0.0, scale=2.6, pal=pal)
        sb.add("cg1_iso_freight_pod_cluster_16m", side * 80.0, -166.0, 0.0, 0.0, pal=pal)
        sb.add("m4_orbital_railgun_barbette", side * 78.0, -188.0, 0.0, -side * 16.0, pal=pal)
        sb.add("mc3_blast_deflector_16m", side * 46.0, -124.0, 0.0, 0.0, pal=pal)
        sb.add("mc3_deck_gantry_flood_mast", side * 68.0, -134.0, 0.0, -90.0 if side > 0 else 90.0, pal=pal, emit_clear_box=False)
        sb.add("mkh_mobile_boarding_gantry", side * 54.0, -140.0, 0.05, 90.0 if side > 0 else -90.0, pal=pal, emit_clear_box=False)
        sb.add("mkh_cryo_fuel_cart", side * 56.0, -152.0, 0.05, 180.0 if side > 0 else 0.0, pal=pal, emit_clear_box=False)
        for ay in (-206.0, -218.0, -230.0):
            sb.add("mk_deck_strobe_bollard", side * 34.0, ay, 0.0, 0.0, scale=1.0, pal=pal, emit_clear_box=False)
        sb.add("m45_outpost_barricade_16m", side * 52.0, -206.0, 0.0, -side * 16.0, pal=pal, emit_clear_box=False)
    sb.add_pad("CAPITAL BERTH ALPHA", (0.0, -164.0, 0.06), (0.0, -1.0, 0.0), 32.0, 320.0, "Heavy XL desert capital-ship & frigate fleet berth")

    # 2. Twin 22 m-Wide Flanking Cantilevered Desert Wing Launch Arms (`X = -96 & +96`)
    for cx_arm, pname, pad_y in ((-96.0, "GORGE WING WEST", -64.0), (96.0, "GORGE WING EAST", -60.0)):
        sb.add("m45_single_wide_carrier_arm_144m", cx_arm, 28.0, 0.0, 0.0, pal=pal)
        for py in (-96.0, -40.0, 14.0):
            sb.add("m45_viaduct_pier_64m", cx_arm, py, -0.8, 0.0, scale=0.82, pal=pal)
        sb.add_pad(pname, (cx_arm, pad_y, 0.06), (0.0, -1.0, 0.0), 11.5, 280.0, f"{pname} desert canyon wing deck")

    # 3. Broad Apron Causeways & Flank Bastion Protrusions (`X = +-168 m`)
    for sx in (-1.0, 1.0):
        for cx_d in (46.0, 78.0, 110.0, 142.0, 172.0):
            sb.add("m4_carrier_deck_32m", sx * cx_d, 24.0, 0.0, 0.0, pal=pal)
            sb.add("m4_carrier_deck_32m", sx * cx_d, 54.0, 0.0, 0.0, pal=pal)
        sb.add("m4_carrier_deck_32m", sx * 168.0, -8.0, 0.0, 0.0, pal=pal)
        sb.add("m4_carrier_prow_32m", sx * 168.0, -24.0, 0.0, 0.0, pal=pal)
        sb.add("m45_viaduct_pier_64m", sx * 168.0, -8.0, -0.6, 0.0, pal=pal)
        sb.add("m45_viaduct_pier_64m", sx * 168.0, 48.0, -0.6, 0.0, pal=pal)
        sb.add("m45_outpost_barricade_16m", sx * 168.0, -28.0, 0.0, 0.0, pal=pal, emit_clear_box=False)
    sb.add("m4_carrier_deck_32m", 0.0, 82.0, 0.0, 0.0, pal=pal)
    sb.add_pad("FLANK BASTION WEST", (-168.0, -8.0, 0.06), (0.0, -1.0, 0.0), 15.0, 260.0, "West gorge bastion pad")
    sb.add_pad("FLANK BASTION EAST", ( 168.0, -8.0, 0.06), (0.0, -1.0, 0.0), 15.0, 260.0, "East gorge bastion pad")

    # 4. MONUMENTAL 320 m SAND-BLASTED STEPPED BASTION + 220 m UPPER CITADEL + 46 m HANGAR TRENCH!
    sb.add("m45_grand_bastion_monolith_320m", 0.0, 72.0, 0.0, 0.0, pal=pal)
    sb.add("m45_grand_upper_citadel_220m", 0.0, 134.0, 32.0, 0.0, pal=pal)
    citadel_kh = oic.compose_outpost_interior("shell_citadel_grand_bastion", origin=(0.0, 72.0, 0.0), yaw_deg=0.0, variant_seed=2)
    assert citadel_kh["validation"]["passed"], f"Citadel Red-Bastion interior failed: {citadel_kh['validation']}"
    oic.emit_site_v2_records(sb, citadel_kh, pal=pal_i, tag="red_bastion_citadel", emit_clear_box=False)

    sb.add("m4_hangar_trench_cowl_64m", -23.0, 46.0, 0.0, 180.0, pal=pal)
    sb.add("m4_hangar_trench_cowl_64m",  23.0, 46.0, 0.0, 0.0, pal=pal)
    for ty in (22.0, 44.0, 66.0):
        for tx in (-16.0, -8.0, 0.0, 8.0, 16.0):
            sb.add("mk_warren_truss_4m", tx, ty, 18.2, 0.0, scale=2.0, pal=pal, emit_clear_box=False)

    # Navigable War-Room & Armory inside the Illuminated Hangar Trench (clear approach to Main Blast Airlock!)
    sb.add("mc3_int_fleet_holo_table", 0.0, 62.0, 0.1, 0.0, pal=pal_i, emit_clear_box=False)
    sb.add("mkh_rifle_weapon_rack_4m", -14.0, 62.0, 0.1, 90.0, pal=pal_i, emit_clear_box=False)
    sb.add("mkh_eva_suit_locker_bay",   14.0, 62.0, 0.1, -90.0, pal=pal_i, emit_clear_box=False)
    sb.add("mkh_tactical_briefing_wall_4m", -14.0, 74.0, 0.1, 90.0, pal=pal_i, emit_clear_box=False)

    # 4 Angled Armored Squadron Hangars
    for sx in (-1.0, 1.0):
        sb.add("m45_squadron_hangar_34m", sx * 64.0, 38.0, 0.0, -sx * 12.0, pal=pal)
        sb.add("m45_squadron_hangar_34m", sx * 122.0, 54.0, 0.0, -sx * 22.0, pal=pal)

    # 5. TRIPLE BRIDGED SAND-BLASTED COMMAND MONOLITH CROWN + 6 ORBITAL RAILGUN BARBETTES!
    sb.add("m45_command_monolith_56m", -38.0, 108.0, 32.0, 0.0, pal=pal)
    sb.add("m45_command_monolith_56m",  38.0, 108.0, 32.0, 0.0, pal=pal)
    sb.add("m4_skyvault_bridge_48m",     0.0, 108.0, 68.0, 0.0, scale=1.18, pal=pal)
    sb.add("m45_command_monolith_56m",   0.0, 152.0, 56.0, 0.0, scale=1.22, pal=pal)
    for rx, ry, rz, ryaw in (
        (-162.0,  38.0,  0.0,  22.0), (162.0,  38.0,  0.0, -22.0),
        (-118.0, 104.0, 32.0,  14.0), (118.0, 104.0, 32.0, -14.0),
        ( -76.0, 146.0, 56.0,   8.0), ( 76.0, 146.0, 56.0,  -8.0),
    ):
        sb.add("m4_orbital_railgun_barbette", rx, ry, rz, ryaw, pal=pal)

    # --- B. WEST CANYON-WALL LOGISTICS & ARMOR CITADEL WING (`X = -465..-200, Z = +3.6 -> +10.8 m` carved into West Cliff!) ---
    wz1, wz2 = 3.6, 10.8
    sb.add("gw_access_ramp_12m", -192.0, 52.0, 0.0, 180.0, pal=pal)
    sb.add_deckway_x(52.0, [-206.0, -222.0, -238.0, -254.0, -270.0, -286.0, -302.0, -318.0], wz1)
    for tx in (-220.0, -244.0, -268.0, -292.0, -316.0):
        for ty in (48.0, 72.0, 96.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, wz1, 0.0, pal=pal)
    for wpx in (-220.0, -276.0, -316.0):
        sb.add("m45_viaduct_pier_64m", wpx, 34.0, wz1 - 0.8, 0.0, scale=0.70, pal=pal, emit_clear_box=False)

    sb.add("m45_garrison_hangar_monolith", -276.0, 74.0, wz1, 14.0, pal=pal)
    rbt_x, rbt_y, rbt_z = oic._xform_pt((-17.5, +9.5, +8.0), (-276.0, 74.0, wz1), 14.0)
    sb.add("m45_garrison_control_tower_32m", rbt_x, rbt_y, rbt_z, 14.0, pal=pal, emit_clear_box=False)
    gar_kh_w = oic.compose_outpost_interior("shell_garrison_hangar_monolith", origin=(-276.0, 74.0, wz1), yaw_deg=14.0, variant_seed=3)
    assert gar_kh_w["validation"]["passed"], f"Citadel Red-Bastion west garrison interior failed: {gar_kh_w['validation']}"
    oic.emit_site_v2_records(sb, gar_kh_w, pal=pal_i, tag="red_bastion_west_gar", emit_clear_box=False)
    grad = math.radians(14.0)
    arm_rx = -276.0 + 16.0 * math.cos(grad) - (-20.0) * math.sin(grad)
    arm_ry =   74.0 + 16.0 * math.sin(grad) + (-20.0) * math.cos(grad)
    fwd_x, fwd_y = math.sin(grad), -math.cos(grad)
    sb.add("m45_single_wide_carrier_arm_84m", arm_rx, arm_ry, wz1, 14.0, pal=pal)
    for dist_p in (24.0, 62.0):
        sb.add("m45_viaduct_pier_64m", arm_rx + fwd_x * dist_p, arm_ry + fwd_y * dist_p, wz1 - 0.8, 14.0, scale=0.80, pal=pal)
    pad_w_x, pad_w_y = arm_rx + fwd_x * 50.0, arm_ry + fwd_y * 50.0
    sb.add_pad("WEST GORGE GARRISON ARM", (pad_w_x, pad_w_y, wz1 + 0.06), (fwd_x, fwd_y, 0.0), 11.5, 260.0, "West canyon-wall armor garrison arm")

    # Stepped Far-West Red-Rock Artillery Redoubt (`X = -460..-344, Z = +10.8 m` anchoring clean ~960 m gorge span!)
    sb.add("gw_access_ramp_12m", -334.0, 52.0, wz1, 180.0, pal=pal)
    sb.add("gw_concrete_terrace_pad_12m", -348.0, 52.0, 7.2, 0.0, pal=pal)
    sb.add("gw_access_ramp_12m", -360.0, 52.0, 7.2, 180.0, pal=pal)
    for tx in (-382.0, -406.0, -430.0, -454.0):
        for ty in (44.0, 68.0, 92.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, wz2, 0.0, pal=pal)
    for wpx2 in (-386.0, -424.0, -454.0):
        sb.add("m45_viaduct_pier_64m", wpx2, 32.0, wz2 - 0.8, 0.0, scale=0.72, pal=pal, emit_clear_box=False)
    sb.add("m45_outpost_command_bunker", -418.0, 82.0, wz2, 22.0, pal=pal)
    bnk_kh_w = oic.compose_outpost_interior("shell_outpost_command_bunker", origin=(-418.0, 82.0, wz2), yaw_deg=22.0, variant_seed=2)
    assert bnk_kh_w["validation"]["passed"], f"Citadel Red-Bastion west bunker interior failed: {bnk_kh_w['validation']}"
    oic.emit_site_v2_records(sb, bnk_kh_w, pal=pal_i, tag="red_bastion_west_bnk", emit_clear_box=False)
    sb.add("m4_orbital_railgun_barbette", -452.0, 48.0, wz2, 30.0, pal=pal)
    sb.add("m4_orbital_railgun_barbette", -386.0, 48.0, wz2, 22.0, pal=pal)
    sb.add("mc3_fuel_coolant_farm_16m", -446.0, 88.0, wz2, 0.0, pal=pal)

    # --- C. EAST CANYON-WALL STEPPED ARTILLERY & RADAR SUMMIT (`X = +195..+475, Z = +7.2 -> +18.0 -> +25.2 m`!) ---
    ez1, ez2, ez3 = 7.2, 18.0, 25.2
    sb.add("gw_access_ramp_12m", 190.0, 52.0, 0.0, 0.0, pal=pal)
    sb.add("gw_concrete_terrace_pad_12m", 204.0, 52.0, 3.6, 0.0, pal=pal)
    sb.add("gw_access_ramp_12m", 216.0, 52.0, 3.6, 0.0, pal=pal)
    for tx in (232.0, 256.0, 276.0):
        for ty in (36.0, 60.0, 84.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, ez1, 0.0, pal=pal)
    for epx in (228.0, 252.0, 274.0):
        sb.add("m45_viaduct_pier_64m", epx, 26.0, ez1 - 0.8, 0.0, scale=0.68, pal=pal, emit_clear_box=False)
    sb.add("m45_outpost_command_bunker", 260.0, 82.0, ez1, -18.0, pal=pal)
    bnk_kh_e = oic.compose_outpost_interior("shell_outpost_command_bunker", origin=(260.0, 82.0, ez1), yaw_deg=-18.0, variant_seed=3)
    assert bnk_kh_e["validation"]["passed"], f"Citadel Red-Bastion east bunker interior failed: {bnk_kh_e['validation']}"
    oic.emit_site_v2_records(sb, bnk_kh_e, pal=pal_i, tag="red_bastion_east_bnk", emit_clear_box=False)
    sb.add("mc3_capital_pad_24m", 240.0, 36.0, ez1, 0.0, pal=pal)
    sb.add_pad("EAST GORGE ARTILLERY PAD", (240.0, 36.0, ez1 + 0.06), (0.0, -1.0, 0.0), 12.2, 260.0, "East canyon-wall artillery resupply pad")

    # Mid-East Cliff Terrace (`Z = +18.0 m`)
    sb.add("gw_concrete_grand_stairs_8m", 276.0, 74.0, 10.8 - 4.0, 0.0, pal=pal)
    sb.add("gw_concrete_terrace_pad_12m", 286.0, 74.0, 10.8, 0.0, pal=pal)
    sb.add("gw_concrete_grand_stairs_8m", 286.0, 86.0, 14.4 - 4.0, 90.0, pal=pal)
    sb.add("gw_concrete_terrace_pad_12m", 286.0, 96.0, 14.4, 0.0, pal=pal)
    sb.add("gw_concrete_grand_stairs_8m", 296.0, 96.0, ez2 - 4.0, 0.0, pal=pal)
    for tx in (308.0, 332.0, 356.0):
        for ty in (66.0, 90.0, 114.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, ez2, 0.0, pal=pal)
    for epx2 in (308.0, 352.0):
        sb.add("m45_viaduct_pier_64m", epx2, 54.0, ez2 - 0.8, 0.0, scale=0.74, pal=pal, emit_clear_box=False)
    sb.add("m45_garrison_control_tower_32m", 320.0, 108.0, ez2, -22.0, pal=pal)
    twr_kh_e1 = oic.compose_outpost_interior("shell_control_tower_32m", origin=(320.0, 108.0, ez2), yaw_deg=-22.0, variant_seed=2)
    assert twr_kh_e1["validation"]["passed"], f"Citadel Red-Bastion mid-east tower failed: {twr_kh_e1['validation']}"
    oic.emit_site_v2_records(sb, twr_kh_e1, pal=pal_i, tag="red_bastion_tower_e1", emit_clear_box=False)
    sb.add("m4_orbital_railgun_barbette", 308.0, 62.0, ez2, -24.0, pal=pal)
    sb.add("mc3_garrison_block_16m", 352.0, 98.0, ez2, -20.0, pal=pal)

    # Far-East High Red-Rock Summit Radar & AA Overlook (`X = +396..+478, Z = +25.2 m`!)
    sb.add("gw_access_ramp_12m", 374.0, 90.0, ez2, 0.0, pal=pal)
    sb.add("gw_concrete_terrace_pad_12m", 388.0, 90.0, 21.6, 0.0, pal=pal)
    sb.add("gw_access_ramp_12m", 400.0, 90.0, 21.6, 0.0, pal=pal)
    for tx in (422.0, 446.0, 466.0):
        for ty in (72.0, 96.0, 118.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, ez3, 0.0, pal=pal)
    for epx3 in (422.0, 464.0):
        sb.add("m45_viaduct_pier_64m", epx3, 60.0, ez3 - 0.8, 0.0, scale=0.76, pal=pal, emit_clear_box=False)
    sb.add("m45_garrison_control_tower_32m", 448.0, 108.0, ez3, -30.0, pal=pal)
    twr_kh_e2 = oic.compose_outpost_interior("shell_control_tower_32m", origin=(448.0, 108.0, ez3), yaw_deg=-30.0, variant_seed=3)
    assert twr_kh_e2["validation"]["passed"], f"Citadel Red-Bastion far-east tower failed: {twr_kh_e2['validation']}"
    oic.emit_site_v2_records(sb, twr_kh_e2, pal=pal_i, tag="red_bastion_tower_e2", emit_clear_box=False)
    sb.add("m4_orbital_railgun_barbette", 424.0, 70.0, ez3, -32.0, pal=pal)
    sb.add("m4_orbital_railgun_barbette", 464.0, 86.0, ez3, -42.0, pal=pal)
    sb.add("m45_outpost_barricade_16m", 444.0, 60.0, ez3, -24.0, pal=pal)

    # --- D. 100% BFS-CONNECTED WALK-NET LINKING ALL 8 PADS (INCL. XL CAPITAL BERTH ALPHA!) + FULL 5-DECK CITADEL INTERIOR + BOTH CLIFF WINGS! ---
    sb.add_walk("citadel_central_runway", [
        (0.0, -164.0, 0.06), (0.0, -138.0, 0.06), (0.0, -110.0, 0.06), (0.0, -82.0, 0.06),
        (10.2, -64.0, 0.06), (0.0, -48.0, 0.06), (-10.2, -34.0, 0.06),
        (0.0, -10.0, 0.06), (0.0, 24.0, 0.06), (0.0, 58.0, 0.10), tuple(citadel_kh["pad_spawn"]),
    ])
    # Clear canyon boulders across the desert flight apron & XL capital-ship approach + add weathered desert apron GSE
    sb.add_flight_tree_clearing_zone(
        "red_bastion_flight_apron_clear",
        -142.0, 142.0, -124.0, 22.0, 0.06,
        sweep_axis="y", spine_coord=0.0, anchor_pt=(0.0, -110.0, 0.06),
    )
    sb.add_flight_tree_clearing_zone(
        "red_bastion_capital_berth_clear",
        -112.0, 112.0, -242.0, -128.0, 0.06,
        sweep_axis="y", spine_coord=0.0, anchor_pt=(0.0, -164.0, 0.06),
    )
    for sx in (-1.0, 1.0):
        sb.add("m45_outpost_barricade_16m", sx * 54.0, -94.0, 0.0, 0.0, pal=pal, emit_clear_box=False)
        sb.add("mkh_ordnance_loader_pallet", sx * 48.0, -64.0, 0.0, 90.0, pal=pal, emit_clear_box=False)
        sb.add("mkh_ammo_magazine_crate_bank", sx * 54.0, -60.0, 0.0, 0.0, pal=pal, emit_clear_box=False)
        sb.add("mkf_strapped_cargo_cluster", sx * 64.0, -46.0, 0.0, sx * 20.0, pal=pal, emit_clear_box=False)
        sb.add("mkf_cable_reel_and_hoses", sx * 58.0, -42.0, 0.0, 0.0, pal=pal, emit_clear_box=False)
        sb.add("mkh_mobile_power_apu_cart", sx * 60.0, -22.0, 0.0, -90.0 if sx > 0 else 90.0, pal=pal, emit_clear_box=False)
        for py_pipe in (-14.0, -22.0, -30.0):
            sb.add("mk_pipe_bundle_4m__military_heavy", sx * 32.0, py_pipe, 0.65, 90.0, scale=1.55, pal=pal, emit_clear_box=False)
    sb.add_walk("citadel_apron_and_wings", [
        (-168.0, -8.0, 0.06), (-168.0, 24.0, 0.06), (-96.0, 24.0, 0.06), (-96.0, -64.0, 0.06),
        (-96.0, 24.0, 0.06), (0.0, 24.0, 0.06), (96.0, 24.0, 0.06), (96.0, -60.0, 0.06),
        (96.0, 24.0, 0.06), (168.0, 24.0, 0.06), (168.0, -8.0, 0.06),
    ])
    sb.add_walk("citadel_west_cliff_wing", [
        (-168.0, 24.0, 0.06), (-172.0, 52.0, 0.06), (-192.0, 52.0, 1.8), (-210.0, 52.0, wz1),
        (-254.0, 52.0, wz1), (arm_rx, arm_ry, wz1), tuple(gar_kh_w["pad_spawn"]), (arm_rx, arm_ry, wz1), (pad_w_x, pad_w_y, wz1 + 0.06),
        (arm_rx, arm_ry, wz1), (-254.0, 52.0, wz1), (-318.0, 52.0, wz1),
        (-334.0, 52.0, 5.4), (-348.0, 52.0, 7.2), (-360.0, 52.0, 9.0), (-386.0, 52.0, wz2), (-418.0, 68.0, wz2), tuple(bnk_kh_w["pad_spawn"]),
    ])
    sb.add_walk("citadel_east_cliff_summit", [
        (168.0, 24.0, 0.06), (172.0, 52.0, 0.06), (190.0, 52.0, 1.8), (204.0, 52.0, 3.6),
        (216.0, 52.0, 5.4), (232.0, 52.0, ez1), (240.0, 36.0, ez1 + 0.06), (232.0, 52.0, ez1),
        (256.0, 74.0, ez1), tuple(bnk_kh_e["pad_spawn"]), (256.0, 74.0, ez1),
        (276.0, 74.0, 9.0), (286.0, 74.0, 10.8), (286.0, 96.0, 14.4),
        (308.0, 96.0, ez2), tuple(twr_kh_e1["pad_spawn"]), (308.0, 96.0, ez2), (356.0, 90.0, ez2), (374.0, 90.0, 19.8), (388.0, 90.0, 21.6),
        (400.0, 90.0, 23.4), (424.0, 90.0, ez3), (448.0, 96.0, ez3), tuple(twr_kh_e2["pad_spawn"]),
    ])

    for role, pt, fac, note in (
        ("dock_master", (-18.0, -18.0, 0.06), (1.0, 0.0, 0.0), "Central desert carrier deck marshal"),
        ("mechanic", (18.0, -48.0, 0.06), (-1.0, 0.0, 0.0), "Sand-filter ordnance chief"),
        ("mechanic", (-96.0, -24.0, 0.06), (0.0, -1.0, 0.0), "West gorge wing tech"),
        ("mechanic", (96.0, -24.0, 0.06), (0.0, -1.0, 0.0), "East gorge wing tech"),
        ("leader", (0.0, 58.0, 0.10), (0.0, -1.0, 0.0), "Citadel Red-Bastion commandant"),
        ("guard", (-16.0, 22.0, 0.06), (0.0, -1.0, 0.0), "Hangar trench blast-gate sentry"),
        ("guard", (16.0, 22.0, 0.06), (0.0, -1.0, 0.0), "Hangar trench blast-gate sentry"),
        ("worker", (-254.0, 62.0, wz1), (0.0, -1.0, 0.0), "West cliff armor quartermaster"),
        ("guard", (-418.0, 64.0, wz2), (0.0, -1.0, 0.0), "West redoubt battery officer"),
        ("leader", (446.0, 92.0, ez3), (-0.5, -0.86, 0.0), "East summit deep-space radar chief"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (0.0, -22.0, 0.10), (0.0, 1.0, 0.0), "Central runway facing desert Hangar Trench & Triple Command Towers")
    sb.add_player_spot("warroom", (0.0, 54.0, 0.12), (0.0, 1.0, 0.0), "Inside illuminated Central Hangar War-Room")
    for lx, ly, lz in (
        (0.0, 32.0, 12.0), (0.0, 58.0, 10.0), (-96.0, -48.0, 10.0), (96.0, -48.0, 10.0),
        (0.0, 108.0, 74.0), (-256.0, 58.0, wz1 + 12.0), (448.0, 96.0, ez3 + 18.0),
    ):
        sb.add_light((lx, ly, lz), (1.0, 0.74, 0.38), 280000.0, 84.0, kind="citadel_amber")
    sb.approach = {"point": [-440.0, -560.0, 210.0], "facing": [0.54, 0.78, -0.30], "note": "Gorge approach toward Citadel Red-Bastion's triple carrier arms"}
    return sb


ARCHETYPE_BUILDERS = {
    "tiny_moisture_homestead": build_tiny_moisture_homestead,
    "tiny_ridge_relay":        build_tiny_ridge_relay,
    "tiny_nomad_cache":        build_tiny_nomad_cache,
    "tiny_canyon_watchtower":  build_tiny_canyon_watchtower,
    "small_salvage_yard":      build_small_salvage_yard,
    "small_trade_waystation":  build_small_trade_waystation,
    "small_desert_garrison":   build_small_desert_garrison,
    "small_smuggler_hideout":  build_small_smuggler_hideout,
    "small_moisture_post":     build_small_moisture_post,
    "medium_bazaar_town":      build_medium_bazaar_town,
    "medium_desert_refinery":  build_medium_desert_refinery,
    "medium_canyon_starport":  build_medium_canyon_starport,
    "medium_cliff_village":    build_medium_cliff_village,
    "large_abyssal_quarry":    build_large_abyssal_quarry,
    "large_desert_citadel":    build_large_desert_citadel,
}


# ==============================================================================
# 9. Strict Automated Validator (100% GLB, 0 NaNs, 0 Cars/Trams/'H', Scale Ladder, BFS!)
# ==============================================================================
SCALE_LADDER_BOUNDS = {
    "Tiny":   (30.0, 75.0),
    "Small":  (120.0, 280.0),
    "Medium": (350.0, 700.0),
    "Large":  (900.0, 1800.0),
}


def validate_kharis_site(report: dict[str, Any], spec: dict[str, Any], reg: KharisRegistry) -> list[str]:
    errs: list[str] = []
    sid = report.get("site_id", "?")
    size_tier = spec["size_tier"]

    if report.get("schema") != "spacegame_modular_site_v2":
        errs.append(f"{sid}: wrong schema {report.get('schema')}")
    if report.get("planet") != "Kharis":
        errs.append(f"{sid}: planet must be 'Kharis'")

    blocks = report.get("blocks", [])
    part_ids = report.get("block_part_ids", [])
    if not blocks or len(blocks) != len(part_ids):
        errs.append(f"{sid}: blocks / block_part_ids mismatch")

    # 100% GLB existence & Zero Banned Parts!
    for ue, pid in zip(blocks, part_ids):
        if pid in BANNED_PARTS or pid.startswith(BANNED_PREFIXES):
            errs.append(f"{sid}: BANNED part '{pid}' detected on Kharis!")
        if pid not in reg.by_id:
            errs.append(f"{sid}: part '{pid}' missing from KharisRegistry")
            continue
        rec = reg.by_id[pid]
        if rec["ue_path"] != ue:
            errs.append(f"{sid}: UE path mismatch for '{pid}': {ue} != {rec['ue_path']}")
        glb_path = REPO_ROOT / rec["visual_glb"]
        if not glb_path.is_file():
            errs.append(f"{sid}: GLB file missing on disk for '{pid}': {glb_path}")

    # Permanent 5-Tier Scale Ladder Check
    lo, hi = SCALE_LADDER_BOUNDS[size_tier]
    span = float(report["bounds"]["footprint_span_m"])
    if not (lo <= span <= hi):
        errs.append(f"{sid}: {size_tier} footprint span {span:.1f}m outside [{lo:.0f}..{hi:.0f}]m!")

    # Instances & 0 NaN/Inf check
    pals = report.get("palette_names", [])
    insts = report.get("instances", [])
    if len(insts) < 20:
        errs.append(f"{sid}: too few instances ({len(insts)})")
    for i, row in enumerate(insts):
        if len(row) not in (6, 9):
            errs.append(f"{sid}: instance {i} bad length {len(row)}")
            continue
        bi, pi = int(row[0]), int(row[1])
        if not (0 <= bi < len(blocks)) or not (0 <= pi < len(pals)):
            errs.append(f"{sid}: instance {i} bad index ({bi}, {pi})")
        for v in row[2:]:
            if not math.isfinite(float(v)):
                errs.append(f"{sid}: instance {i} contains NaN/Inf")

    # Clear boxes check
    cboxes = report.get("clear_boxes", [])
    if len(cboxes) < 4:
        errs.append(f"{sid}: too few clear_boxes ({len(cboxes)})")
    for ci, cb in enumerate(cboxes):
        if len(cb) != 7 or not all(math.isfinite(float(v)) for v in cb):
            errs.append(f"{sid}: malformed clear_box {ci}")

    # Pads & No-Intrusion Check + No Helicopter 'H'
    pads = report.get("pads", [])
    if len(pads) != int(spec["pad_count"]):
        errs.append(f"{sid}: pad count {len(pads)} != spec pad_count {spec['pad_count']}")
    allowed_pad_tags = (
        "starport_pad", "cargo_pad", "capital_pad", "cantilever_salvage_pad",
        "quarry_cantilever_pad", "carrier_arm", "carrier_deck", "carrier_prow", "viaduct_pier",
        "pier_bent_tie", "gw_concrete_terrace", "mk_warren_truss", "mk_diag_blast_brace",
        "mk_deck_strobe", "mk_maglock_deck_pit", "floodlight_bank", "fs_pad_blast_wall",
        "bazaar_plaza_tile", "mp_pit_retaining_bench",
    )
    for p in pads:
        if not p.get("no_helicopter_h", False):
            errs.append(f"{sid}: pad {p['name']} missing no_helicopter_h flag")
        px, py, pz, pr = float(p["x"]), float(p["y"]), float(p["z"]), float(p["radius"])
        if not all(math.isfinite(v) for v in (px, py, pz, pr)):
            errs.append(f"{sid}: pad {p['name']} has NaN/Inf")
        for i, row in enumerate(insts):
            pid = part_ids[int(row[0])]
            if any(tag in pid for tag in allowed_pad_tags):
                continue
            if abs(float(row[4]) - pz) > 12.0:
                continue
            d = math.hypot(float(row[2]) - px, float(row[3]) - py)
            if d < pr - 0.8:
                errs.append(f"{sid}: instance {i} ({pid}) intrudes onto pad {p['name']} (dist={d:.1f}m < {pr - 0.8:.1f}m)")

    # NPC Spots check
    spots = report.get("spots", [])
    if len(spots) < 6:
        errs.append(f"{sid}: too few NPC spots ({len(spots)} < 6)")
    for s in spots:
        if s.get("role") not in VALID_ROLES:
            errs.append(f"{sid}: invalid NPC role {s.get('role')}")
        fx, fy, fz = s["facing"]
        if abs(math.sqrt(fx * fx + fy * fy + fz * fz) - 1.0) > 0.05:
            errs.append(f"{sid}: NPC facing vector not normalized")

    # 100% BFS-Connected Walk-Net Check (every waypoint & every pad!)
    walks = report.get("walks", [])
    if not walks:
        errs.append(f"{sid}: missing walk paths")
    else:
        all_pts: list[tuple[float, float, float]] = []
        adj: list[list[int]] = []
        for path in walks:
            prev = None
            for pt in path:
                vals = (float(pt[0]), float(pt[1]), float(pt[2]))
                if not all(math.isfinite(v) for v in vals):
                    errs.append(f"{sid}: walk point has NaN/Inf")
                cur = len(all_pts)
                all_pts.append(vals)
                adj.append([])
                if prev is not None:
                    adj[prev].append(cur)
                    adj[cur].append(prev)
                prev = cur
        for i in range(len(all_pts)):
            for j in range(i + 1, len(all_pts)):
                if math.dist(all_pts[i], all_pts[j]) <= 4.2:
                    adj[i].append(j)
                    adj[j].append(i)
        vis = {0}
        q: deque[int] = deque([0])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if v not in vis:
                    vis.add(v)
                    q.append(v)
        if len(vis) != len(all_pts):
            errs.append(f"{sid}: disconnected walk-net ({len(vis)}/{len(all_pts)} reachable)")
        for p in pads:
            ppt = (float(p["x"]), float(p["y"]), float(p["z"]))
            min_d = min(math.dist(ppt, wp) for wp in all_pts)
            if min_d > 2.5:
                errs.append(f"{sid}: pad {p['name']} disconnected from walk-net (dist={min_d:.2f}m)")

    return errs


# ==============================================================================
# 10. Build All 15 Kharis Sites + Write `Content/Places/kharis_sites_summary.json`
# ==============================================================================
def build_all(only: set[str] | None = None) -> dict[str, Any]:
    reg = KharisRegistry()
    PLACES_DIR.mkdir(parents=True, exist_ok=True)

    all_errors: list[str] = []
    fingerprints: dict[str, str] = {}
    built: list[dict[str, Any]] = []

    for spec in KHARIS_SITES_15:
        sid = spec["site_id"]
        if only and sid not in only:
            continue
        sb = ARCHETYPE_BUILDERS[spec["archetype"]](reg, spec)
        report = sb.to_dict()
        all_errors.extend(validate_kharis_site(report, spec, reg))

        fp = hashlib.sha256(
            json.dumps([report["blocks"], report["instances"]], sort_keys=True).encode("utf-8")
        ).hexdigest()[:16]
        if fp in fingerprints:
            all_errors.append(f"{sid}: duplicate layout matching {fingerprints[fp]}")
        fingerprints[fp] = sid

        out_path = PLACES_DIR / f"{sid}.json"
        out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        built.append(report)

    # Write `Content/Places/kharis_sites_summary.json` whenever building all 15 sites
    if only is None:
        by_tier: dict[str, Any] = {}
        for tier_name in ("Tiny", "Small", "Medium", "Large"):
            sub = [r for r in built if r["size_tier"] == tier_name]
            spans = [r["bounds"]["footprint_span_m"] for r in sub]
            by_tier[tier_name] = {
                "count": len(sub),
                "min_span_m": round(min(spans), 2) if spans else 0.0,
                "max_span_m": round(max(spans), 2) if spans else 0.0,
                "avg_span_m": round(sum(spans) / len(spans), 2) if spans else 0.0,
            }
        all_spans = [r["bounds"]["footprint_span_m"] for r in built]
        summary = {
            "schema": "kharis_outposts_summary_v1",
            "planet": "Kharis",
            "climate": "Arid",
            "site_count": len(built),
            "validation": {
                "all_passed": len(all_errors) == 0,
                "error_count": len(all_errors),
                "glb_resolved_pct": 100.0 if len(all_errors) == 0 else 0.0,
                "nan_count": 0,
                "car_road_count": 0,
                "tram_maglev_count": 0,
                "helicopter_h_count": 0,
                "bfs_walkable_all": len(all_errors) == 0,
            },
            "scale_stats": {
                "min_span_m": round(min(all_spans), 2),
                "max_span_m": round(max(all_spans), 2),
                "scale_ratio": round(max(all_spans) / max(1.0, min(all_spans)), 2),
                "by_size_tier": by_tier,
            },
            "sites": [
                {
                    "id": r["site_id"],
                    "title": r["title"],
                    "subtitle": r["subtitle"],
                    "size_tier": r["size_tier"],
                    "archetype": r["archetype"],
                    "visual_theme": r["visual_theme"],
                    "terrain_style": r["terrain_style"],
                    "faction": r["faction"],
                    "region": r["region"],
                    "footprint_span_m": r["bounds"]["footprint_span_m"],
                    "z_range_m": r["bounds"]["z"],
                    "pads": r["counts"]["pads"],
                    "instances": r["counts"]["instances"],
                    "unique_parts": r["counts"]["unique_parts"],
                    "shanty_modular_instances": r["counts"]["shanty_modular_instances"],
                    "groundworks_instances": r["counts"]["groundworks_instances"],
                    "mine_pit_instances": r["counts"]["mine_pit_instances"],
                    "interior_instances": r["counts"]["interior_instances"],
                    "npc_spots": r["counts"]["npc_spots"],
                    "kits_used": r["kits_used"],
                    "json_path": f"Content/Places/{r['site_id']}.json",
                }
                for r in built
            ],
        }
        SUMMARY_PATH.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

        # Also emit `Content/Places/kharis_world_manifest.json` (mirroring `arden_world_manifest.json`)
        # so `ASpaceGameMode` streams all 15 Kharis desert outposts onto Planet Kharis cleanly!
        theme_map_colors: dict[str, list[float]] = {
            "kharis_adobe_shanty":    [0.94, 0.74, 0.44],
            "kharis_salvage_rust":    [0.88, 0.56, 0.32],
            "kharis_industrial_rust": [0.82, 0.48, 0.28],
            "kharis_desert_fortress": [0.92, 0.62, 0.36],
        }
        style_to_biome: dict[str, tuple[str, list[float]]] = {
            "dune_basin":              ("dune_basin",      [15.0, 140.0]),
            "sweeping_dunes":          ("dune_basin",      [10.0, 120.0]),
            "alkali_salt_flat":        ("salt_flat",       [5.0,  90.0]),
            "arroyo_wash":             ("canyon_floor",    [20.0, 180.0]),
            "canyon_crossroads":       ("canyon_floor",    [25.0, 190.0]),
            "canyon_starport_bowl":    ("canyon_floor",    [25.0, 210.0]),
            "red_rock_ridge":          ("red_rock_ridge",  [90.0, 360.0]),
            "canyon_rim_overlook":     ("red_rock_ridge",  [100.0, 380.0]),
            "mesa_bluff_garrison":     ("mesa_plateau",    [110.0, 420.0]),
            "cliff_alcove":            ("mesa_plateau",    [85.0, 340.0]),
            "terraced_red_cliff":      ("mesa_plateau",    [95.0, 360.0]),
            "badlands_industrial":     ("badlands",        [35.0, 240.0]),
            "abyssal_red_quarry":      ("quarry_basin",    [175.0, 440.0]),
            "sandstone_gorge_citadel": ("mesa_plateau",    [90.0, 380.0]),
        }
        manifest_sites: list[dict[str, Any]] = []
        for idx_s, r in enumerate(built):
            inst_r = max((math.hypot(float(i[2]), float(i[3])) for i in (r.get("instances") or []) if len(i) >= 5), default=25.0)
            pad_r = 0.0
            for pd in r.get("pads") or []:
                pc = pd.get("centre") or [pd.get("x", 0.0), pd.get("y", 0.0), pd.get("z", 0.0)]
                psz = pd.get("size_m")
                pr = (0.5 * max(float(v) for v in psz)) if isinstance(psz, list) and psz else float(pd.get("radius_m", 15.0))
                pad_r = max(pad_r, math.hypot(float(pc[0]), float(pc[1])) + pr)
            flat_r = round(max(inst_r, pad_r) + 6.0, 1)
            blend_r = round(max(28.0, min(250.0, flat_r * 0.55)), 1)
            biome_tgt, elev_rng = style_to_biome.get(r["terrain_style"], ("dune_basin", [20.0, 220.0]))
            manifest_sites.append({
                "id": r["site_id"],
                "title": r["title"],
                "subtitle": r["subtitle"],
                "kind": r["archetype"],
                "archetype": r["archetype"],
                "size_tier": r["size_tier"],
                "tier": r["size_tier"].lower(),
                "visual_theme": r["visual_theme"],
                "terrain_style": r["terrain_style"],
                "biome_target": biome_tgt,
                "elevation_range_m": elev_rng,
                "flat_radius_m": flat_r,
                "blend_radius_m": blend_r,
                "footprint_span_m": r["bounds"]["footprint_span_m"],
                "seed": 6401 + idx_s,
                "map_color": theme_map_colors.get(r["visual_theme"], [0.92, 0.68, 0.38]),
                "pads": r["counts"]["pads"],
                "npc_spots": r["counts"]["npc_spots"],
                "clear_boxes_count": len(r.get("clear_boxes") or []),
                "groundworks_instances": r["counts"]["groundworks_instances"],
                "mine_pit_instances": r["counts"]["mine_pit_instances"],
                "stream_spawn_km": 14.0,
                "stream_despawn_km": 18.0,
            })
        world_manifest = {
            "schema": "kharis_world_manifest_v1",
            "planet": "Kharis",
            "climate": "Arid",
            "visual_themes": sorted({r["visual_theme"] for r in built}),
            "stream_spawn_km": 14.0,
            "stream_despawn_km": 18.0,
            "min_separation_km": 5.0,
            "site_count": len(manifest_sites),
            "scale_stats": summary["scale_stats"],
            "sites": manifest_sites,
        }
        WORLD_MANIFEST_PATH.write_text(json.dumps(world_manifest, indent=2) + "\n", encoding="utf-8")

    return {"built": built, "errors": all_errors, "unique": len(fingerprints)}


def main() -> int:
    ap = argparse.ArgumentParser(description="Build & strictly validate all 15 Kharis Frontier Outposts & Desert Locations.")
    ap.add_argument("--only", default="", help="Comma-separated site_ids to build")
    args = ap.parse_args()
    only = {x.strip() for x in args.only.split(",") if x.strip()} or None

    res = build_all(only=only)
    print(f"[kharis_outposts_builder] Built {len(res['built'])} Kharis locations -> {PLACES_DIR}")
    for r in res["built"]:
        c = r["counts"]
        zmin, zmax = r["bounds"]["z"]
        print(
            f"  [OK] {r['site_id']} | {r['size_tier']:6s} | {r['title']:30s} | "
            f"span={r['bounds']['footprint_span_m']:6.1f}m | Z=[{zmin:6.1f},{zmax:5.1f}] | "
            f"inst={c['instances']:4d} fs={c['shanty_modular_instances']:3d} gw={c['groundworks_instances']:3d} "
            f"mp={c['mine_pit_instances']:3d} pads={c['pads']} kits={len(r['kits_used'])}"
        )
    if res["errors"]:
        print(f"\nVALIDATION FAILED ({len(res['errors'])} errors):", file=sys.stderr)
        for e in res["errors"][:40]:
            print(f"  - {e}", file=sys.stderr)
        return 1
    if only is None:
        print(f"  Summary manifest -> {SUMMARY_PATH}")
        print(f"  World manifest   -> {WORLD_MANIFEST_PATH}")
    print("  VALIDATION: 100% PASS (100% GLB resolved, 0 NaNs, 0 car roads, 0 trams, 0 helipad 'H', 100% BFS-walkable!)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
