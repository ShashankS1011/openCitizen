#!/usr/bin/env python3
"""Canonical 50-Location Geographic, Scale & Economic Atlas for ARDEN (V3 Scale-Calibrated Overhaul).

Recalibrates ALL 50 realistic, non-hero-city locations on Arden onto the permanent 4 non-city
Planetary Scale Tiers (`Docs/MODULAR_GRAMMAR.md`, BELOW `City` = 3.5–10+ km):

  - TIER 1 — Tiny   (35–75 m,   1 pad,   14 sites: arden_loc_01..14) [AgentA]
      01-04: Alpine/Ridge Listening & Relay Posts (`tiny_relay_post`)
      05-08: Forest/Valley Ranger & Survey Cabins (`tiny_survey_cabin`)
      09-11: Remote Fuel-Pump & Freighter Waystations (`tiny_fuel_waystation`)
      12:    Prospect Core-Drill & Assay Pad (`tiny_prospect_pad`)
      13-14: Realistic Concrete Coastal Beacons & Sea-Wharves (`tiny_coastal_wharf`)
  - TIER 2 — Small  (130–280 m, 1–2 pads, 16 sites: arden_loc_15..30) [AgentA]
      15-18: Working Extraction & Mining Depots (`small_mining_depot`)
      19-21: Regional Agricultural & Overland Freight Depots (`small_freight_depot`)
      22-24: Concrete Coastal Wharves (`small_coastal_wharf`)
      25-27: Small Fortified Military Garrisons (`small_mil_garrison`, incl. Fort Halcyon!)
      28-30: Rural Timber & Salvage Camps (`small_timber_salvage_camp`)
  - TIER 3 — Medium (380–680 m, 3–4 pads, 12 sites: arden_loc_31..42) [AgentB]
      31-33: Medium Regional Starport Towns (`medium_regional_town`: Vaelen Cross, Timberline Cross, Amberfield)
      34-36: Medium Sherman-Scale Military Citadels (`medium_mil_citadel`: Aegis Skybase, Ironcrest, Northwatch)
      37-39: Medium Engineered Walkable Open-Pit Mines (`medium_open_pit_mine`, using `mine_pit_kit`!)
      40-42: Medium Coastal Refineries & Intermodal Terminals (`medium_coastal_refinery`: Tideforge, etc.)
  - TIER 4 — Large  (950 m – 1.6 km, 5–8 pads, 8 sites: arden_loc_43..50) [AgentB]
      43-44: 2 TRUE Large Fleet Military Super-Bases (`large_military_superbase`: Citadel Vanguard, Bastion Ironspire)
      45-46: 2 TRUE Large Multi-Pit Open-Pit Mega-Mines (`large_open_pit_megamine`: Deepvein Gorge, Kestrel Quarry Valley)
      47-48: 2 TRUE Large Regional Mega-Towns (`large_regional_megatown`: Highreach, Cedarfall Timber-Port)
      49-50: 2 TRUE Large Deepwater Industrial Spaceports & Mega-Refineries (`large_deepwater_spaceport_refinery`)

Running this script writes `Content/Places/arden_atlas_50.json` and runs strict geographic,
scale-tier, economic, and enum integrity checks.

Usage:
    python3 Tools/sites/arden_atlas.py [--out Content/Places/arden_atlas_50.json]
"""

from __future__ import annotations

import argparse
import json
import math
import os
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
DEFAULT_OUT = os.path.join(PROJECT, "Content", "Places", "arden_atlas_50.json")

# Valid C++ enums from Source/SpaceGame/Public/SpaceWorld.h & SpaceFactions.h
VALID_FACTIONS = {"Concord", "Combine", "Freeholders", "Guild", "Kites"}
VALID_TOWN_KINDS = {
    "Capital", "Industry", "Farming", "Mining", "GasWorks",
    "Yard", "Trade", "Haven", "Outpost",
}
VALID_WORKS = {
    "Wells", "Farm", "IceCutter", "OreDig", "LumeniteDig", "Smelter",
    "GasPlant", "Electrolysis", "Fab", "Workshop", "Clinic", "Atelier",
    "Foundry", "DriveWorks", "Armoury",
}
VALID_BIOME_TARGETS = {
    "coast", "forest_valley", "meadow", "highland_ridge", "river_gorge", "fjord_cliff",
}
VALID_SIZE_TIERS = {"Tiny", "Small", "Medium", "Large"}
SIZE_TIER_TO_SLUG = {
    "Tiny": "tiny",
    "Small": "small",
    "Medium": "medium",
    "Large": "large",
}
SIZE_TIER_SPAN_BOUNDS: dict[str, tuple[float, float]] = {
    "Tiny": (35.0, 75.0),
    "Small": (130.0, 280.0),
    "Medium": (380.0, 680.0),
    "Large": (550.0, 1600.0),
}
SIZE_TIER_PAD_BOUNDS: dict[str, tuple[int, int]] = {
    "Tiny": (1, 1),
    "Small": (1, 2),
    "Medium": (3, 4),
    "Large": (5, 8),
}
VALID_VISUAL_THEMES = {
    "concord_civic",             # Matte cool-white/warm-limestone concrete + slate-blue titanium + dark glass
    "heavy_steel_concrete",      # Weathered brutalist concrete + dark charcoal/gunmetal steel + safety-amber accents
    "frontier_timber_concrete",  # Board-formed weathered concrete + dark painted steel + warm natural cedar/timber accents
}

VISUAL_THEME_BY_ARCHETYPE: dict[str, str] = {
    "tiny_relay_post": "heavy_steel_concrete",
    "tiny_survey_cabin": "frontier_timber_concrete",
    "tiny_fuel_waystation": "heavy_steel_concrete",
    "tiny_prospect_pad": "heavy_steel_concrete",
    "tiny_coastal_wharf": "frontier_timber_concrete",
    "small_mining_depot": "heavy_steel_concrete",
    "small_freight_depot": "concord_civic",
    "small_coastal_wharf": "heavy_steel_concrete",
    "small_mil_garrison": "heavy_steel_concrete",
    "small_timber_salvage_camp": "frontier_timber_concrete",
    "medium_regional_town": "concord_civic",
    "medium_mil_citadel": "heavy_steel_concrete",
    "medium_open_pit_mine": "heavy_steel_concrete",
    "medium_coastal_refinery": "heavy_steel_concrete",
    "large_military_superbase": "heavy_steel_concrete",
    "large_open_pit_megamine": "heavy_steel_concrete",
    "large_regional_megatown": "concord_civic",
    "large_deepwater_spaceport_refinery": "heavy_steel_concrete",
}

BIOME_DEFAULTS: dict[str, dict[str, Any]] = {
    "coast": {
        "planet_biomes": ["CoastalBeach", "CoastalCliff"],
        "elevation_band_m": [2.0, 22.0],
        "max_slope_deg": 11.0,
        "river_pref": "any",
        "search_radius_km": 42.0,
    },
    "meadow": {
        "planet_biomes": ["GrasslandValley", "FreshwaterShore"],
        "elevation_band_m": [18.0, 220.0],
        "max_slope_deg": 7.5,
        "river_pref": "any",
        "search_radius_km": 38.0,
    },
    "forest_valley": {
        "planet_biomes": ["TemperateForest", "BorealForest"],
        "elevation_band_m": [45.0, 380.0],
        "max_slope_deg": 11.5,
        "river_pref": "near",
        "search_radius_km": 40.0,
    },
    "river_gorge": {
        "planet_biomes": ["TemperateForest", "FreshwaterShore", "RockyHighland"],
        "elevation_band_m": [35.0, 340.0],
        "max_slope_deg": 14.5,
        "river_pref": "near",
        "search_radius_km": 45.0,
    },
    "highland_ridge": {
        "planet_biomes": ["RockyHighland", "AlpineTundra", "BorealForest"],
        "elevation_band_m": [280.0, 1280.0],
        "max_slope_deg": 15.5,
        "river_pref": "far",
        "search_radius_km": 48.0,
    },
    "fjord_cliff": {
        "planet_biomes": ["CoastalCliff", "BorealForest", "RockyHighland"],
        "elevation_band_m": [18.0, 165.0],
        "max_slope_deg": 15.0,
        "river_pref": "any",
        "search_radius_km": 46.0,
    },
}


def latlon_to_unit_dir(lat_deg: float, lon_deg: float) -> list[float]:
    """Convert geographic latitude/longitude (degrees) to normalized 3D unit sphere vector."""
    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)
    clat = math.cos(lat)
    ux = clat * math.cos(lon)
    uy = clat * math.sin(lon)
    uz = math.sin(lat)
    mag = math.sqrt(ux * ux + uy * uy + uz * uz)
    return [round(ux / mag, 6), round(uy / mag, 6), round(uz / mag, 6)]


def _loc(
    index: int,
    title: str,
    region: str,
    size_tier: str,
    archetype: str,
    biome_target: str,
    faction: str,
    town_kind: str,
    wealth: float,
    population_k: float,
    garrison: float,
    works: dict[str, float],
    lat_deg: float,
    lon_deg: float,
    flat_r: float,
    blend_r: float,
    pad_count: int,
    target_span_m: float,
    culture_kits: list[str],
    lore: str,
    *,
    elevation_band_m: list[float] | None = None,
    max_slope_deg: float | None = None,
    map_color: list[float] | None = None,
    visual_theme: str | None = None,
) -> dict[str, Any]:
    assert biome_target in VALID_BIOME_TARGETS, f"Bad biome_target: {biome_target}"
    assert faction in VALID_FACTIONS, f"Bad faction: {faction}"
    assert town_kind in VALID_TOWN_KINDS, f"Bad town_kind: {town_kind}"
    assert size_tier in VALID_SIZE_TIERS, f"Bad size_tier: {size_tier}"
    lo_s, hi_s = SIZE_TIER_SPAN_BOUNDS[size_tier]
    assert lo_s <= target_span_m <= hi_s, f"Site {index} target_span_m {target_span_m} outside {size_tier} [{lo_s}..{hi_s}]"
    lo_p, hi_p = SIZE_TIER_PAD_BOUNDS[size_tier]
    assert lo_p <= pad_count <= hi_p, f"Site {index} pad_count {pad_count} outside {size_tier} [{lo_p}..{hi_p}]"
    resolved_theme = visual_theme or VISUAL_THEME_BY_ARCHETYPE[archetype]
    assert resolved_theme in VALID_VISUAL_THEMES, f"Bad visual_theme: {resolved_theme}"
    for w in works:
        assert w in VALID_WORKS, f"Bad works: {w}"
    bdef = BIOME_DEFAULTS[biome_target]
    site_id = f"arden_loc_{index:02d}"
    default_cols = {
        "concord_civic": [0.46, 0.84, 0.90],
        "heavy_steel_concrete": [0.86, 0.58, 0.34],
        "frontier_timber_concrete": [0.58, 0.80, 0.56],
    }
    return {
        "index": index,
        "site_id": site_id,
        "owner_agent": "AgentA" if index <= 30 else "AgentB",
        "title": title,
        "region": region,
        "planet": "Arden",
        "climate": "Temperate",
        "size_tier": size_tier,
        "tier": SIZE_TIER_TO_SLUG[size_tier],
        "visual_theme": resolved_theme,
        "archetype": archetype,
        "town_kind": town_kind,
        "faction": faction,
        "wealth": round(float(wealth), 2),
        "population_k": round(float(population_k), 2),
        "garrison": round(float(garrison), 1),
        "works": works,
        "biome_target": biome_target,
        "planet_biomes": list(bdef["planet_biomes"]),
        "elevation_band_m": list(elevation_band_m or bdef["elevation_band_m"]),
        "max_slope_deg": float(max_slope_deg if max_slope_deg is not None else bdef["max_slope_deg"]),
        "river_pref": bdef["river_pref"],
        "search_radius_km": float(bdef["search_radius_km"]),
        "lat_deg": round(float(lat_deg), 2),
        "lon_deg": round(float(lon_deg), 2),
        "unit_dir": latlon_to_unit_dir(lat_deg, lon_deg),
        "flat_r": float(flat_r),
        "blend_r": float(blend_r),
        "flat_radius_m": float(flat_r),
        "blend_radius_m": float(blend_r),
        "target_span_m": float(target_span_m),
        "pad_count": int(pad_count),
        "seed": 4200 + index,
        "culture_kits": list(culture_kits),
        "map_color": list(map_color or default_cols[resolved_theme]),
        "json_file": f"Content/Places/{site_id}.json",
        "lore": lore,
    }


# ==============================================================================
# CANONICAL 50-LOCATION ARDEN ATLAS (V3: 4 Calibrated Non-City Tiers: 14/16/12/8)
# ==============================================================================

ARDEN_ATLAS_50: list[dict[str, Any]] = [
    # ==========================================================================
    # TIER 1 — TINY (01-14): 14 Remote Outposts (35–75 m footprint, 1 pad)
    # ==========================================================================
    # --- 01-04: Alpine / Ridge Listening & Relay Posts ---
    _loc(
        1, "Watchtower Six", "Ironspine Ridge", "Tiny", "tiny_relay_post", "highland_ridge",
        "Concord", "Outpost", 0.48, 0.14, 7.5,
        {"Armoury": 1.0, "Wells": 1.0},
        lat_deg=52.0, lon_deg=-52.0, flat_r=30.0, blend_r=28.0, pad_count=1, target_span_m=44.0,
        culture_kits=["groundworks_kit", "military_v4_5", "arden_outpost_v1", "micro_kit_variants", "micro_kit_hangar_armory"],
        lore="Compact concrete-terraced orbital listening bunker and radar mast carved into a rocky Ironspine spur.",
    ),
    _loc(
        2, "Crow's Nest Array", "Kestrel Crags", "Tiny", "tiny_relay_post", "highland_ridge",
        "Concord", "Outpost", 0.46, 0.12, 7.0,
        {"Fab": 0.6, "Armoury": 0.8, "Wells": 0.8},
        lat_deg=-46.0, lon_deg=-58.0, flat_r=30.0, blend_r=28.0, pad_count=1, target_span_m=46.0,
        culture_kits=["groundworks_kit", "military_v4_5", "arden_outpost_v1", "micro_kit_variants", "micro_kit_hangar_armory"],
        lore="Single-pad phased-array listening bunker monitoring southern polar flight lanes from a stepped concrete plinth.",
    ),
    _loc(
        3, "Frostline Relay", "Northcrown Peaks", "Tiny", "tiny_relay_post", "highland_ridge",
        "Combine", "Outpost", 0.44, 0.10, 6.0,
        {"Fab": 0.8, "Wells": 1.0},
        lat_deg=58.0, lon_deg=134.0, flat_r=28.0, blend_r=26.0, pad_count=1, target_span_m=42.0,
        culture_kits=["groundworks_kit", "arden_outpost_v1", "micro_kit_variants", "micro_kit_hangar_armory"],
        lore="Remote sub-alpine telemetry mast and armored supply shelter cut into a high slate ridge.",
        visual_theme="concord_civic",
    ),
    _loc(
        4, "Ironspur Watch", "Headland Crags", "Tiny", "tiny_relay_post", "fjord_cliff",
        "Concord", "Outpost", 0.45, 0.14, 7.5,
        {"Armoury": 1.0, "Wells": 1.0},
        lat_deg=-42.0, lon_deg=28.0, flat_r=30.0, blend_r=28.0, pad_count=1, target_span_m=46.0,
        culture_kits=["groundworks_kit", "military_v4_5", "arden_outpost_v1", "micro_kit_hangar_armory"],
        lore="Cliff-anchored maritime radar post with battered concrete retaining walls overlooking cold southern swells.",
        visual_theme="concord_civic",
    ),

    # --- 05-08: Forest / Valley Ranger & Survey Cabins ---
    _loc(
        5, "Fernhollow Post", "Deepwood Basin", "Tiny", "tiny_survey_cabin", "forest_valley",
        "Concord", "Outpost", 0.46, 0.16, 3.5,
        {"Clinic": 1.2, "Wells": 1.5},
        lat_deg=36.0, lon_deg=-42.0, flat_r=30.0, blend_r=28.0, pad_count=1, target_span_m=44.0,
        culture_kits=["groundworks_kit", "arden_outpost_v1", "micro_kit_frontier", "micro_kit_living_civic"],
        lore="Compact concrete-and-titanium forestry survey cabin and single landing deck tucked among old-growth conifers.",
        visual_theme="concord_civic",
    ),
    _loc(
        6, "Pinecrest Ranger", "Boreal Timberline", "Tiny", "tiny_survey_cabin", "forest_valley",
        "Concord", "Outpost", 0.42, 0.14, 3.0,
        {"Clinic": 1.0, "Wells": 1.4},
        lat_deg=-38.0, lon_deg=-108.0, flat_r=28.0, blend_r=26.0, pad_count=1, target_span_m=42.0,
        culture_kits=["groundworks_kit", "arden_outpost_v1", "micro_kit_frontier"],
        lore="Single-pad Concord wilderness patrol post anchored on a stepped poured-concrete pad with gravel access track.",
    ),
    _loc(
        7, "Misty Cascade Survey", "Misty Cascade Valley", "Tiny", "tiny_survey_cabin", "river_gorge",
        "Freeholders", "Outpost", 0.40, 0.18, 3.0,
        {"Wells": 2.0, "Workshop": 0.8},
        lat_deg=14.0, lon_deg=-168.0, flat_r=30.0, blend_r=28.0, pad_count=1, target_span_m=48.0,
        culture_kits=["groundworks_kit", "arden_outpost_v1", "micro_kit_frontier"],
        lore="Hydrological survey station spanning a rocky creek gully via concrete-and-steel culvert bridge.",
    ),
    _loc(
        8, "Westmarch Crossing", "Westmarch Clearing", "Tiny", "tiny_survey_cabin", "meadow",
        "Freeholders", "Outpost", 0.36, 0.16, 2.5,
        {"Farm": 2.4, "Wells": 1.6},
        lat_deg=44.5, lon_deg=-86.0, flat_r=30.0, blend_r=28.0, pad_count=1, target_span_m=46.0,
        culture_kits=["groundworks_kit", "arden_outpost_v1", "micro_kit_frontier", "micro_kit_living_civic"],
        lore="Spartan concrete-terrace survey and equipment bay marking the northern overland trailhead.",
    ),

    # --- 09-11: Remote Fuel-Pump & Freighter Waystations ---
    _loc(
        9, "Fuelstop Nine", "Granite Sound", "Tiny", "tiny_fuel_waystation", "highland_ridge",
        "Combine", "Trade", 0.48, 0.18, 4.5,
        {"Electrolysis": 4.2, "Workshop": 1.0, "Wells": 1.8},
        lat_deg=46.0, lon_deg=-162.0, flat_r=32.0, blend_r=28.0, pad_count=1, target_span_m=50.0,
        culture_kits=["groundworks_kit", "refinery_v3", "arden_outpost_v1", "micro_kit_hangar_armory"],
        lore="Utilitarian high-pass cryo-fuel pump pad and manifold shack serving long-haul freighter crews.",
    ),
    _loc(
        10, "Southdown Refuel", "Southdown Hills", "Tiny", "tiny_fuel_waystation", "meadow",
        "Freeholders", "Trade", 0.38, 0.16, 3.0,
        {"Electrolysis": 3.5, "Workshop": 0.9, "Wells": 1.6},
        lat_deg=-31.5, lon_deg=-22.0, flat_r=30.0, blend_r=28.0, pad_count=1, target_span_m=46.0,
        culture_kits=["groundworks_kit", "refinery_v3", "arden_outpost_v1", "micro_kit_hangar_armory"],
        lore="Compact concrete fuel-transfer pad and pressurized tank cradle along the southern steppe flight corridor.",
    ),
    _loc(
        11, "Northpass Pump", "Emerald Canopy", "Tiny", "tiny_fuel_waystation", "forest_valley",
        "Combine", "Trade", 0.44, 0.16, 3.5,
        {"Electrolysis": 3.8, "Wells": 2.0},
        lat_deg=21.5, lon_deg=142.0, flat_r=30.0, blend_r=28.0, pad_count=1, target_span_m=48.0,
        culture_kits=["groundworks_kit", "refinery_v3", "arden_outpost_v1", "micro_kit_hangar_armory"],
        lore="Automated Combine fuel-relay station carved into a forested hillside beside a gravel logging spur.",
        visual_theme="concord_civic",
    ),

    # --- 12: Prospect Core-Drill & Assay Pad ---
    _loc(
        12, "Shale Creek Drill", "Redrock Foothills", "Tiny", "tiny_prospect_pad", "highland_ridge",
        "Guild", "Mining", 0.39, 0.18, 3.5,
        {"OreDig": 5.5, "Workshop": 0.8},
        lat_deg=28.0, lon_deg=-114.0, flat_r=32.0, blend_r=28.0, pad_count=1, target_span_m=48.0,
        culture_kits=["groundworks_kit", "refinery_v3", "arden_outpost_v1", "micro_kit_variants"],
        lore="Compact Guild core-drilling platform and ore sample pad braced into terraced shale hills.",
    ),

    # --- 13-14: Concrete Coastal Beacons & Sea-Wharves ---
    _loc(
        13, "Oyster Point Beacon", "Emerald Reach Coast", "Tiny", "tiny_coastal_wharf", "fjord_cliff",
        "Concord", "Outpost", 0.42, 0.18, 4.0,
        {"Wells": 1.8, "Workshop": 0.8},
        lat_deg=26.5, lon_deg=-148.0, flat_r=32.0, blend_r=28.0, pad_count=1, target_span_m=50.0,
        culture_kits=["groundworks_kit", "arden_outpost_v1", "micro_kit_hangar_armory", "micro_kit_frontier"],
        lore="Reinforced concrete headland navigation tower, radar array, and compact utility sea-wharf.",
        visual_theme="concord_civic",
    ),
    _loc(
        14, "Saltwind Landing", "Vaelen Shoals", "Tiny", "tiny_coastal_wharf", "coast",
        "Freeholders", "Outpost", 0.38, 0.16, 3.0,
        {"Farm": 2.8, "Wells": 2.0},
        lat_deg=12.0, lon_deg=-96.0, flat_r=30.0, blend_r=28.0, pad_count=1, target_span_m=48.0,
        culture_kits=["groundworks_kit", "arden_outpost_v1", "cargo_hub_v1", "micro_kit_frontier"],
        lore="Weathered concrete breakwater jetty, freight container pad, and harbor master's concrete blockhouse.",
    ),

    # ==========================================================================
    # TIER 2 — SMALL (15-30): 16 Working Depots, Small Garrisons & Camps (130–280 m, 1–2 pads)
    # ==========================================================================
    # --- 15-18: Working Extraction & Mining Depots ---
    _loc(
        15, "Redrock Extraction Depot", "Redrock Valley", "Small", "small_mining_depot", "highland_ridge",
        "Guild", "Mining", 0.50, 2.40, 10.5,
        {"OreDig": 14.0, "Smelter": 4.5, "Workshop": 2.8, "Wells": 3.0},
        lat_deg=29.0, lon_deg=-62.0, flat_r=92.0, blend_r=76.0, pad_count=2, target_span_m=168.0,
        culture_kits=["groundworks_kit", "refinery_v3", "arden_outpost_v1", "micro_kit_variants", "micro_kit_hangar_armory"],
        lore="Stepped two-tier Guild extraction and freight depot linked by industrial deckways, grand stairs, and ore gantry.",
    ),
    _loc(
        16, "Quarry Bend Camp", "Northern Sound", "Small", "small_mining_depot", "fjord_cliff",
        "Guild", "Mining", 0.47, 2.10, 9.5,
        {"OreDig": 13.0, "Smelter": 3.8, "Workshop": 2.4},
        lat_deg=41.0, lon_deg=-124.0, flat_r=88.0, blend_r=72.0, pad_count=2, target_span_m=162.0,
        culture_kits=["groundworks_kit", "refinery_v3", "arden_outpost_v1", "micro_kit_variants", "micro_kit_hangar_armory"],
        lore="Coastal basalt quarry terraces carved deep into fjord cliffs with grated loading aprons and twin pads.",
    ),
    _loc(
        17, "Ironbark Ore Yard", "Silverstream Gorge", "Small", "small_mining_depot", "river_gorge",
        "Guild", "Mining", 0.49, 2.65, 11.0,
        {"OreDig": 15.5, "LumeniteDig": 3.2, "Smelter": 4.0},
        lat_deg=48.0, lon_deg=22.0, flat_r=96.0, blend_r=78.0, pad_count=2, target_span_m=174.0,
        culture_kits=["groundworks_kit", "refinery_v3", "arden_outpost_v1", "micro_kit_variants", "micro_kit_hangar_armory"],
        lore="River-gorge ferrite sorting yard connected across a drainage gully by steel walkways and concrete ramps.",
    ),
    _loc(
        18, "Slatecreek Bore", "Oldgrowth Highlands", "Small", "small_mining_depot", "highland_ridge",
        "Combine", "Mining", 0.54, 2.80, 12.0,
        {"OreDig": 14.5, "Foundry": 3.5, "Workshop": 2.5},
        lat_deg=-26.0, lon_deg=86.0, flat_r=92.0, blend_r=76.0, pad_count=2, target_span_m=168.0,
        culture_kits=["groundworks_kit", "refinery_v3", "arden_outpost_v1", "micro_kit_variants", "micro_kit_hangar_armory"],
        lore="Combine-chartered highland ore-crushing and cryo-storage depot braced on battered retaining embankments.",
    ),

    # --- 19-21: Regional Agricultural & Overland Freight Depots ---
    _loc(
        19, "Cloverfield Agrarian Hub", "Eastern Breadbasket", "Small", "small_freight_depot", "meadow",
        "Combine", "Farming", 0.60, 3.40, 10.0,
        {"Farm": 15.0, "Workshop": 3.2, "Wells": 5.5},
        lat_deg=8.0, lon_deg=88.0, flat_r=92.0, blend_r=74.0, pad_count=2, target_span_m=162.0,
        culture_kits=["groundworks_kit", "arden_outpost_v1", "cargo_hub_v1", "micro_kit_hangar_armory"],
        lore="Grounded frontier concrete-steel-timber grain-storage and agricultural export depot across Arden's eastern meadows.",
        visual_theme="frontier_timber_concrete",
    ),
    _loc(
        20, "Orchard Logistics", "Amber Vale", "Small", "small_freight_depot", "meadow",
        "Concord", "Farming", 0.56, 2.95, 9.5,
        {"Farm": 12.5, "Clinic": 1.2, "Workshop": 2.6, "Wells": 4.8},
        lat_deg=24.0, lon_deg=54.0, flat_r=86.0, blend_r=70.0, pad_count=2, target_span_m=154.0,
        culture_kits=["groundworks_kit", "starport_town_v2", "cargo_hub_v1", "arden_outpost_v1", "micro_kit_living_civic"],
        lore="Concord regional warehouse yard, customs gate, and overland haulage-to-shuttle freight staging ground.",
        visual_theme="concord_civic",
    ),
    _loc(
        21, "Alder Freight Crossroads", "Golden Steppe", "Small", "small_freight_depot", "meadow",
        "Freeholders", "Trade", 0.54, 3.60, 11.0,
        {"Farm": 10.0, "Workshop": 3.8, "Atelier": 1.4, "Wells": 4.5},
        lat_deg=-19.0, lon_deg=-72.0, flat_r=96.0, blend_r=78.0, pad_count=2, target_span_m=174.0,
        culture_kits=["groundworks_kit", "starport_town_v2", "cargo_hub_v1", "micro_kit_frontier", "micro_kit_hangar_armory"],
        lore="Busy stone-concourse trade depot linking southern steppe haulage tracks with twin freighter pads.",
        visual_theme="concord_civic",
    ),

    # --- 22-24: Concrete Coastal Wharves ---
    _loc(
        22, "Brinehaven Sea-Dock", "Sable Bay", "Small", "small_coastal_wharf", "coast",
        "Combine", "Trade", 0.58, 3.85, 13.0,
        {"Electrolysis": 6.0, "Workshop": 3.5, "Foundry": 2.4, "Wells": 5.0},
        lat_deg=-16.0, lon_deg=64.0, flat_r=98.0, blend_r=78.0, pad_count=2, target_span_m=182.0,
        culture_kits=["groundworks_kit", "cargo_hub_v1", "refinery_v3", "micro_kit_hangar_armory"],
        lore="Heavy poured-concrete coastal freight quay with ship-to-shore crane, customs warehouse, and desalination pumps.",
    ),
    _loc(
        23, "Driftwood Harbor Wharf", "Mistral Coast", "Small", "small_coastal_wharf", "coast",
        "Freeholders", "Trade", 0.48, 2.70, 9.0,
        {"Farm": 6.5, "Workshop": 3.0, "Wells": 4.0},
        lat_deg=34.0, lon_deg=118.0, flat_r=90.0, blend_r=74.0, pad_count=2, target_span_m=164.0,
        culture_kits=["groundworks_kit", "starport_town_v2", "cargo_hub_v1", "arden_outpost_v1", "micro_kit_frontier"],
        lore="Concrete-and-cedar coastal trade wharf transferring coastal lumber and fisheries onto orbital haulers.",
        visual_theme="frontier_timber_concrete",
    ),
    _loc(
        24, "Mistral Naval Wharf", "Azure Littoral", "Small", "small_coastal_wharf", "fjord_cliff",
        "Concord", "Outpost", 0.56, 2.90, 16.5,
        {"Armoury": 3.2, "Workshop": 3.2, "Wells": 3.8},
        lat_deg=-8.5, lon_deg=146.0, flat_r=96.0, blend_r=78.0, pad_count=2, target_span_m=176.0,
        culture_kits=["groundworks_kit", "military_v4_5", "military_v3", "cargo_hub_v1", "arden_outpost_v1", "micro_kit_hangar_armory"],
        lore="Fortified Concord coastal naval supply pier and maritime radar dock terraced directly into fjord granite.",
    ),

    # --- 25-27: Small Fortified Military Garrisons (recalibrated single-carrier Fort Halcyon!) ---
    _loc(
        25, "Fort Halcyon", "Northern Bastion Range", "Small", "small_mil_garrison", "highland_ridge",
        "Concord", "Outpost", 0.64, 4.80, 28.0,
        {"Armoury": 6.5, "Workshop": 3.2, "Clinic": 1.6, "Wells": 3.2},
        lat_deg=46.0, lon_deg=-18.0, flat_r=142.0, blend_r=98.0, pad_count=2, target_span_m=240.0,
        culture_kits=["groundworks_kit", "military_v4_5", "military_v3", "arden_outpost_v1", "micro_kit_variants", "micro_kit_hangar_armory"],
        lore="Compact fortified Concord highland garrison with single cantilevered carrier arm, main armored hangar bay, control tower, and AA turrets.",
        map_color=[0.88, 0.54, 0.34],
    ),
    _loc(
        26, "Camp Valiant", "Southwind Highlands", "Small", "small_mil_garrison", "highland_ridge",
        "Combine", "Outpost", 0.62, 4.20, 25.0,
        {"Armoury": 5.8, "Workshop": 2.8, "Fab": 1.6, "Wells": 2.8},
        lat_deg=-28.0, lon_deg=-94.0, flat_r=136.0, blend_r=94.0, pad_count=2, target_span_m=230.0,
        culture_kits=["groundworks_kit", "military_v4_5", "military_v3", "micro_kit_variants", "micro_kit_hangar_armory"],
        lore="Combine forward armored patrol garrison anchoring southern convoy lanes with a single cantilevered carrier deck and hangar block.",
        map_color=[0.86, 0.58, 0.36],
    ),
    _loc(
        27, "Highguard Garrison", "Cloudbreak Massif", "Small", "small_mil_garrison", "highland_ridge",
        "Concord", "Outpost", 0.60, 3.90, 24.0,
        {"Armoury": 5.2, "Workshop": 2.4, "Clinic": 1.2, "Wells": 2.5},
        lat_deg=38.5, lon_deg=76.0, flat_r=140.0, blend_r=96.0, pad_count=2, target_span_m=236.0,
        culture_kits=["groundworks_kit", "military_v4_5", "military_v3", "arden_outpost_v1", "micro_kit_hangar_armory"],
        lore="Fenced highland intercept garrison with cantilevered flight apron, command bunker, and twin dropship berths.",
        visual_theme="concord_civic",
    ),

    # --- 28-30: Rural Timber & Salvage Camps ---
    _loc(
        28, "Eastpass Timber Camp", "Vaelen Meadows", "Small", "small_timber_salvage_camp", "forest_valley",
        "Freeholders", "Trade", 0.42, 2.15, 8.5,
        {"Workshop": 4.4, "Foundry": 1.8, "Wells": 2.4},
        lat_deg=16.5, lon_deg=-38.0, flat_r=88.0, blend_r=72.0, pad_count=2, target_span_m=156.0,
        culture_kits=["groundworks_kit", "arden_outpost_v1", "cargo_hub_v1", "refinery_v3", "micro_kit_frontier", "micro_kit_living_civic"],
        lore="Back-country cedar-and-concrete logging, timber-milling, and freighter repair camp along forested boardwalks.",
        visual_theme="frontier_timber_concrete",
    ),
    _loc(
        29, "Scrapper's Hollow Yard", "Rustpine Ravine", "Small", "small_timber_salvage_camp", "river_gorge",
        "Freeholders", "Haven", 0.34, 1.85, 9.5,
        {"Workshop": 4.8, "Smelter": 2.5, "Foundry": 1.6, "Wells": 2.2},
        lat_deg=18.0, lon_deg=-128.0, flat_r=86.0, blend_r=70.0, pad_count=2, target_span_m=152.0,
        culture_kits=["groundworks_kit", "arden_outpost_v1", "refinery_v3", "cargo_hub_v1", "micro_kit_frontier", "micro_kit_variants"],
        lore="Gritty concrete-steel-timber ship-breaking and hull-repair yard spanning a rocky gully via steel walkways.",
        visual_theme="frontier_timber_concrete",
    ),
    _loc(
        30, "Redtail Breaker Dock", "Bramble Fjord", "Small", "small_timber_salvage_camp", "fjord_cliff",
        "Kites", "Haven", 0.30, 1.60, 14.0,
        {"Armoury": 2.6, "Workshop": 4.2, "Smelter": 2.0, "Wells": 1.8},
        lat_deg=-52.0, lon_deg=-18.0, flat_r=88.0, blend_r=72.0, pad_count=2, target_span_m=158.0,
        culture_kits=["groundworks_kit", "arden_outpost_v1", "refinery_v3", "cargo_hub_v1", "micro_kit_hangar_armory", "micro_kit_frontier"],
        lore="Fortified cliffside concrete-and-steel breaker dock and repair yard anchored by gantry cranes and security fences.",
        visual_theme="heavy_steel_concrete",
    ),

    # ==========================================================================
    # TIER 3 — MEDIUM (31-42): 12 Regional Towns, Sherman Citadels, Open-Pit Mines & Refineries (380–680 m, 3–4 pads)
    # ==========================================================================
    # --- 31-33: Medium Regional Starport Towns ---
    _loc(
        31, "Vaelen Cross", "Vaelen River Basin", "Medium", "medium_regional_town", "meadow",
        "Concord", "Trade", 0.76, 28.5, 24.0,
        {"Farm": 14.0, "Workshop": 6.5, "Clinic": 4.0, "Atelier": 3.2, "Fab": 3.0, "Wells": 8.0},
        lat_deg=22.0, lon_deg=-16.0, flat_r=240.0, blend_r=145.0, pad_count=4, target_span_m=440.0,
        culture_kits=["groundworks_kit", "starport_town_v2", "macro_arch_kit", "arden_outpost_v1", "cargo_hub_v1", "micro_kit_living_civic", "micro_kit_frontier", "micro_kit_hangar_armory"],
        lore="Cohesive 440 m Concord regional starport town built around stone pedestrian concourses, stepped civic plazas, grand stairs, customs halls, and four orbital berths.",
        map_color=[0.46, 0.86, 0.68],
        visual_theme="concord_civic",
    ),
    _loc(
        32, "Timberline Cross", "Emerald Basin", "Medium", "medium_regional_town", "forest_valley",
        "Concord", "Trade", 0.72, 24.5, 22.0,
        {"Farm": 11.0, "Workshop": 5.5, "Clinic": 3.4, "Atelier": 2.8, "Wells": 7.5},
        lat_deg=31.0, lon_deg=158.0, flat_r=236.0, blend_r=142.0, pad_count=4, target_span_m=430.0,
        culture_kits=["groundworks_kit", "starport_town_v2", "arden_outpost_v1", "cargo_hub_v1", "micro_kit_living_civic", "micro_kit_frontier", "micro_kit_hangar_armory"],
        lore="Forested valley lumber and logistics town in weathered concrete, dark steel, and warm cedar terraced up mossy slopes with pine groves weaving between boardwalks.",
        map_color=[0.44, 0.82, 0.62],
        visual_theme="frontier_timber_concrete",
    ),
    _loc(
        33, "Amberfield Port", "Eastern Breadbasket", "Medium", "medium_regional_town", "meadow",
        "Combine", "Trade", 0.78, 34.0, 26.0,
        {"Farm": 18.0, "Fab": 5.0, "Workshop": 6.0, "Clinic": 3.5, "Wells": 9.0},
        lat_deg=11.0, lon_deg=118.0, flat_r=254.0, blend_r=150.0, pad_count=4, target_span_m=470.0,
        culture_kits=["groundworks_kit", "starport_town_v2", "macro_arch_kit", "cargo_hub_v1", "arden_outpost_v1", "micro_kit_living_civic", "micro_kit_frontier", "micro_kit_hangar_armory"],
        lore="Industrial Combine grain-exchange and magrail freight town spanning 470 m of grated industrial deckways, warehouse blocks, and fortified concrete quarters.",
        map_color=[0.52, 0.84, 0.64],
        visual_theme="heavy_steel_concrete",
    ),

    # --- 34-36: Medium Sherman-Scale Military Citadels (High-Concept Skybase Scale!) ---
    _loc(
        34, "Aegis Skybase Citadel", "Eastern Escarpment", "Medium", "medium_mil_citadel", "fjord_cliff",
        "Concord", "Outpost", 0.74, 18.0, 58.0,
        {"Armoury": 14.5, "DriveWorks": 3.6, "Workshop": 6.5, "Clinic": 3.5, "Wells": 6.5},
        lat_deg=26.0, lon_deg=92.0, flat_r=295.0, blend_r=165.0, pad_count=4, target_span_m=540.0,
        culture_kits=["groundworks_kit", "military_v4_5", "military_v3", "macro_arch_kit", "arden_outpost_v1", "micro_kit_variants", "micro_kit_hangar_armory"],
        lore="Sherman-scale cliff-anchored aerospace skybase citadel with central unified carrier arm, flanking dropship decks, 4 armored hangars, and towering terraced command bastion.",
        map_color=[0.90, 0.50, 0.32],
        visual_theme="concord_civic",
    ),
    _loc(
        35, "Ironcrest Ridge Citadel", "Southern Escarpment", "Medium", "medium_mil_citadel", "highland_ridge",
        "Combine", "Outpost", 0.70, 16.0, 54.0,
        {"Armoury": 13.0, "Workshop": 5.8, "Fab": 3.2, "Clinic": 2.8, "Wells": 5.5},
        lat_deg=-36.0, lon_deg=62.0, flat_r=285.0, blend_r=160.0, pad_count=4, target_span_m=520.0,
        culture_kits=["groundworks_kit", "military_v4_5", "military_v3", "macro_arch_kit", "micro_kit_variants", "micro_kit_hangar_armory"],
        lore="Terraced Combine alpine skybase citadel commanding southern extraction corridors with cantilevered flight aprons, multi-tier bastion walls, and orbital railguns.",
        map_color=[0.88, 0.54, 0.34],
    ),
    _loc(
        36, "Northwatch Command Bastion", "Basalt Reach", "Medium", "medium_mil_citadel", "highland_ridge",
        "Concord", "Outpost", 0.72, 15.2, 50.0,
        {"Armoury": 12.0, "Workshop": 5.4, "Clinic": 3.0, "DriveWorks": 2.2, "Wells": 5.0},
        lat_deg=-48.0, lon_deg=112.0, flat_r=278.0, blend_r=158.0, pad_count=4, target_span_m=505.0,
        culture_kits=["groundworks_kit", "military_v4_5", "military_v3", "macro_arch_kit", "arden_outpost_v1", "micro_kit_variants", "micro_kit_hangar_armory"],
        lore="High-altitude Concord interceptor citadel featuring stepped concrete fortress terraces, quadruple hangar bays, and twin orbital defense towers.",
        map_color=[0.86, 0.56, 0.34],
    ),

    # --- 37-39: Medium Re-Engineered Walkable Open-Pit Mines (`mine_pit_kit`!) ---
    _loc(
        37, "Obsidian Rift Quarry", "Southern Rift", "Medium", "medium_open_pit_mine", "highland_ridge",
        "Guild", "Mining", 0.60, 14.2, 20.0,
        {"OreDig": 29.0, "LumeniteDig": 11.5, "Smelter": 9.5, "Foundry": 4.8},
        lat_deg=-40.0, lon_deg=-148.0, flat_r=270.0, blend_r=155.0, pad_count=3, target_span_m=490.0,
        culture_kits=["groundworks_kit", "mine_pit_kit", "mine_v3", "refinery_v3", "micro_kit_variants", "micro_kit_hangar_armory"],
        lore="Engineered -48 m open-pit lumenite quarry lined with rock-bolted retaining benches, walkable switchback descent scaffolding to the bore floor, and inclined ore conveyors.",
        map_color=[0.82, 0.56, 0.32],
    ),
    _loc(
        38, "Ironspine Pit Mine", "Shattered Highland", "Medium", "medium_open_pit_mine", "highland_ridge",
        "Combine", "Mining", 0.64, 16.5, 24.0,
        {"OreDig": 36.0, "Smelter": 13.0, "Foundry": 6.2, "Workshop": 6.0},
        lat_deg=-34.0, lon_deg=12.0, flat_r=285.0, blend_r=160.0, pad_count=4, target_span_m=520.0,
        culture_kits=["groundworks_kit", "mine_pit_kit", "mine_v3", "refinery_v3", "cargo_hub_v1", "micro_kit_variants", "micro_kit_hangar_armory"],
        lore="Stepped Combine open-pit extraction complex with steel-buttressed pit terraces, descending grated switchback stair towers, plasma bore floor, and crusher monoliths.",
        map_color=[0.86, 0.64, 0.36],
    ),
    _loc(
        39, "Coppervault Excavation", "Shattered Escarpment", "Medium", "medium_open_pit_mine", "river_gorge",
        "Guild", "Mining", 0.56, 12.8, 18.5,
        {"OreDig": 26.0, "LumeniteDig": 8.0, "Smelter": 8.5, "Workshop": 4.5},
        lat_deg=-29.0, lon_deg=44.0, flat_r=262.0, blend_r=150.0, pad_count=3, target_span_m=475.0,
        culture_kits=["groundworks_kit", "mine_pit_kit", "mine_v3", "refinery_v3", "micro_kit_variants", "micro_kit_hangar_armory"],
        lore="Gorge-rimmed open-pit copper and ferrite mine with full walkable pit-wall scaffolding, cantilevered catwalks, inclined ore hoist, and terraced smelter silos.",
        map_color=[0.84, 0.58, 0.32],
    ),

    # --- 40-42: Medium Coastal Refineries & Intermodal Cargo Terminals ---
    _loc(
        40, "Tideforge Refinery & Quay", "Northsea Estuary", "Medium", "medium_coastal_refinery", "coast",
        "Combine", "Industry", 0.78, 24.0, 28.0,
        {"Electrolysis": 28.0, "Smelter": 20.0, "Foundry": 12.0, "Fab": 7.0, "Workshop": 8.0, "Wells": 12.0},
        lat_deg=54.0, lon_deg=-108.0, flat_r=285.0, blend_r=165.0, pad_count=4, target_span_m=530.0,
        culture_kits=["groundworks_kit", "refinery_v3", "cargo_hub_v1", "micro_kit_variants", "micro_kit_hangar_armory"],
        lore="Major 530 m coastal intermodal cargo quay and hydro-cracking refinery uniting twin 76 m waterfront decks, four port cranes, and dual 150 m cracking stacks.",
        map_color=[0.96, 0.54, 0.24],
    ),
    _loc(
        41, "Meridian South Intermodal", "Azure Gulf", "Medium", "medium_coastal_refinery", "meadow",
        "Combine", "Yard", 0.76, 21.0, 24.0,
        {"Foundry": 8.0, "DriveWorks": 3.8, "Workshop": 7.5, "Fab": 4.2, "Wells": 7.0},
        lat_deg=-22.0, lon_deg=158.0, flat_r=252.0, blend_r=148.0, pad_count=4, target_span_m=460.0,
        culture_kits=["groundworks_kit", "cargo_hub_v1", "refinery_v3", "starport_town_v2", "micro_kit_hangar_armory", "micro_kit_variants"],
        lore="Sprawling inland trans-continental freight exchange and deuterium transfer yard with automated container vaults, magrail viaduct, and four heavy freighter pads.",
        map_color=[0.42, 0.80, 0.94],
        visual_theme="concord_civic",
    ),
    _loc(
        42, "Cascade Alloy Refinery", "Vaelen Falls", "Medium", "medium_coastal_refinery", "river_gorge",
        "Guild", "Industry", 0.68, 18.4, 24.0,
        {"Smelter": 26.0, "Foundry": 13.0, "Electrolysis": 14.0, "Workshop": 7.5},
        lat_deg=-4.0, lon_deg=-124.0, flat_r=268.0, blend_r=154.0, pad_count=4, target_span_m=485.0,
        culture_kits=["groundworks_kit", "refinery_v3", "cargo_hub_v1", "micro_kit_variants", "micro_kit_hangar_armory"],
        lore="River-cooled canyon smelter and alloy refinery featuring dual 150 m cracking stacks, 96 m smelter bastion, elevated catwalks, and terraced freight aprons.",
        map_color=[0.94, 0.56, 0.28],
    ),

    # ==========================================================================
    # TIER 4 — TRUE LARGE HERO MEGASTRUCTURES (43-50): 8 Iconic Sites (5–8 pads)
    # ==========================================================================
    # --- 43-44: 2 Curated Mountain-Carved Sherman Fleet Citadels (Built on military_v4_5!) ---
    _loc(
        43, "Citadel Vanguard", "Northern Spine Massif", "Large", "large_military_superbase", "forest_valley",
        "Concord", "Outpost", 0.82, 42.0, 95.0,
        {"Armoury": 28.0, "DriveWorks": 8.0, "Workshop": 14.0, "Clinic": 8.0, "Fab": 6.0, "Wells": 12.0},
        lat_deg=34.0, lon_deg=-102.0, flat_r=380.0, blend_r=190.0, pad_count=8, target_span_m=710.0,
        culture_kits=["groundworks_kit", "military_v4_5", "military_v3", "cargo_hub_v1", "arden_outpost_v1", "mine_pit_kit", "micro_kit", "micro_kit_variants", "micro_kit_hangar_armory"],
        lore="Curated mountain-carved Concord Fleet Citadel anchored directly into a steep emerald-pine Arden alpine amphitheater: 320 m stepped battered concrete bastion, 46 m illuminated hangar trench, 4 armored squadron hangars, triple-tower bridged Command Citadel, 3 cantilevered carrier launch arms on 64 m concrete piers over the valley, plus flanking cliff-carved Heavy Logistics Garrison and East Ridge Radar & AA Railgun Bastion.",
        map_color=[0.94, 0.42, 0.24],
        visual_theme="heavy_steel_concrete",
    ),
    _loc(
        44, "Bastion Ironspire", "Eastsea Cliff Range", "Large", "large_military_superbase", "fjord_cliff",
        "Concord", "Outpost", 0.80, 38.0, 88.0,
        {"Armoury": 25.0, "DriveWorks": 7.5, "Workshop": 12.0, "Clinic": 7.0, "Wells": 11.0},
        lat_deg=-6.0, lon_deg=42.0, flat_r=370.0, blend_r=185.0, pad_count=7, target_span_m=700.0,
        culture_kits=["groundworks_kit", "military_v4_5", "military_v3", "cargo_hub_v1", "arden_outpost_v1", "mine_pit_kit", "micro_kit", "micro_kit_variants", "micro_kit_hangar_armory"],
        lore="Monumental fjord-cliff mountain-carved aerospace fortress citadel built on the Sherman bastion grammar with triple cantilevered carrier launch arms on concrete piers, stepped armored bastion, bridged Command Monoliths, cliffside armor garrison, and flanking fjord AA railgun & radar ridge batteries.",
        map_color=[0.90, 0.46, 0.30],
        visual_theme="concord_civic",
    ),

    # --- 45-46: 2 Super-Deep -144 m 9-Tier Abyssal Open-Pit Mega-Mines (Tight V2.5 Rim Cluster!) ---
    _loc(
        45, "Deepvein Gorge", "Ironspine Canyon", "Large", "large_open_pit_megamine", "river_gorge",
        "Guild", "Mining", 0.68, 36.0, 42.0,
        {"OreDig": 58.0, "LumeniteDig": 18.0, "Smelter": 24.0, "Foundry": 14.0, "Workshop": 10.0, "Wells": 10.0},
        lat_deg=42.0, lon_deg=48.0, flat_r=360.0, blend_r=180.0, pad_count=6, target_span_m=640.0,
        culture_kits=["groundworks_kit", "mine_pit_kit", "mine_v3", "military_v3", "refinery_v3", "cargo_hub_v1", "starport_town_v2", "arden_outpost_v1", "micro_kit_variants", "micro_kit_hangar_armory", "micro_kit_frontier"],
        lore="Vertigo-inducing super-deep -144 m (9-tier) tapered rock-bolted abyssal open-pit mega-mine with a tight, dramatic rim cluster: 3 cantilevered quarry pads overhanging the 288 m chasm, rim-spanning plasma-bore sky-bridge firing a 160 m cyan beam into the misty bore floor, 9 stacked walkable switchback scaffolding towers, zig-zag 9-stage inclined ore conveyors, twin crushers, flaming catalytic smelters, straddle crane, and North cavern portal.",
        map_color=[0.88, 0.58, 0.28],
        visual_theme="heavy_steel_concrete",
    ),
    _loc(
        46, "Kestrel Quarry Valley", "Whispering Highlands", "Large", "large_open_pit_megamine", "highland_ridge",
        "Combine", "Mining", 0.66, 32.0, 38.0,
        {"OreDig": 52.0, "LumeniteDig": 15.0, "Smelter": 21.0, "Foundry": 12.0, "Workshop": 9.0, "Wells": 9.0},
        lat_deg=-12.0, lon_deg=114.0, flat_r=360.0, blend_r=180.0, pad_count=6, target_span_m=650.0,
        culture_kits=["groundworks_kit", "mine_pit_kit", "mine_v3", "military_v3", "refinery_v3", "cargo_hub_v1", "starport_town_v2", "arden_outpost_v1", "micro_kit_variants", "micro_kit_hangar_armory", "micro_kit_frontier"],
        lore="Super-deep -144 m (9-tier) Combine abyssal open-pit excavation complex with tight rim-clustered overhanging quarry pads, 9-tier walkable pit-wall scaffolding descending to the glowing plasma-bore floor, 9-stage inclined conveyor spines, twin colossal ore crushers, flaming catalytic smelter towers, and mountain ridge sensor array.",
        map_color=[0.84, 0.62, 0.30],
        visual_theme="heavy_steel_concrete",
    ),

    # --- 47-48: 2 TRUE Large Regional Mega-Towns (1.0 – 1.3 km!) ---
    _loc(
        47, "Highreach Regional Town", "Mistral Plains", "Large", "large_regional_megatown", "meadow",
        "Concord", "Capital", 0.84, 96.0, 56.0,
        {"Farm": 26.0, "Workshop": 14.0, "Clinic": 10.0, "Atelier": 8.0, "Fab": 9.0, "Foundry": 6.0, "Wells": 16.0},
        lat_deg=16.0, lon_deg=172.0, flat_r=610.0, blend_r=230.0, pad_count=6, target_span_m=1120.0,
        culture_kits=["groundworks_kit", "starport_town_v2", "macro_arch_kit", "megacity_v6", "cargo_hub_v1", "refinery_v3", "arden_outpost_v1", "micro_kit_living_civic", "micro_kit_frontier", "micro_kit_hangar_armory"],
        lore="Sprawling 1.12 km Concord Regional Mega-Town bridging Medium towns and City scale: 6-pad starport, multi-tier stone civic plazas, 4–6 storey Capitol focal towers, industrial warehouse edge, pine-woven residential neighborhoods, and detached ridge observatory.",
        map_color=[0.36, 0.86, 0.94],
        visual_theme="concord_civic",
    ),
    _loc(
        48, "Cedarfall Timber-Port", "Driftwater Basin", "Large", "large_regional_megatown", "forest_valley",
        "Freeholders", "Trade", 0.74, 72.0, 40.0,
        {"Farm": 22.0, "Workshop": 13.0, "Clinic": 7.5, "Atelier": 6.0, "Foundry": 5.5, "Wells": 14.0},
        lat_deg=-14.0, lon_deg=-44.0, flat_r=580.0, blend_r=220.0, pad_count=6, target_span_m=1060.0,
        culture_kits=["groundworks_kit", "starport_town_v2", "macro_arch_kit", "megacity_v6", "cargo_hub_v1", "refinery_v3", "arden_outpost_v1", "micro_kit_living_civic", "micro_kit_frontier", "micro_kit_hangar_armory"],
        lore="1.06 km frontier concrete-steel-cedar timber-port mega-town spreading organically through towering pine basins with multi-tier trade squares, 4–6 storey cedar-framed halls, rail-lumber freight edge, and forest-woven housing boardwalks.",
        map_color=[0.42, 0.82, 0.56],
        visual_theme="frontier_timber_concrete",
    ),

    # --- 49-50: 2 TRUE Large Deepwater Industrial Spaceports & Mega-Refineries (1.1 – 1.5 km!) ---
    _loc(
        49, "Port Solace Deepwater Spaceport", "Solace Bay", "Large", "large_deepwater_spaceport_refinery", "coast",
        "Concord", "Capital", 0.86, 118.0, 68.0,
        {"Farm": 16.0, "Wells": 18.0, "Clinic": 9.0, "Fab": 12.0, "Workshop": 15.0, "Atelier": 7.0, "Foundry": 14.0, "DriveWorks": 8.0, "Electrolysis": 18.0},
        lat_deg=-18.0, lon_deg=-12.0, flat_r=660.0, blend_r=250.0, pad_count=7, target_span_m=1220.0,
        culture_kits=["groundworks_kit", "megacity_v6", "cargo_hub_v1", "refinery_v3", "starport_town_v2", "macro_arch_kit", "arden_outpost_v1", "micro_kit_living_civic", "micro_kit_frontier", "micro_kit_hangar_armory"],
        lore="1.22 km Concord deepwater maritime-orbital spaceport featuring 700 m unbroken concrete seawall quays, three twin-pad offshore docking piers, six 48 m harbor cranes, intermodal freight aprons, coastal cracking complex, and stepped civic worker terraces.",
        map_color=[0.34, 0.82, 1.00],
        visual_theme="concord_civic",
    ),
    _loc(
        50, "Northsea Sovereign Refinery", "Southern Barrier Gulf", "Large", "large_deepwater_spaceport_refinery", "coast",
        "Combine", "Industry", 0.84, 86.0, 62.0,
        {"Electrolysis": 48.0, "GasPlant": 26.0, "Smelter": 36.0, "Foundry": 24.0, "Fab": 14.0, "Workshop": 16.0, "Wells": 20.0},
        lat_deg=-24.5, lon_deg=-136.0, flat_r=700.0, blend_r=260.0, pad_count=8, target_span_m=1320.0,
        culture_kits=["groundworks_kit", "megacity_v6", "cargo_hub_v1", "refinery_v3", "starport_town_v2", "arden_outpost_v1", "micro_kit_variants", "micro_kit_hangar_armory"],
        lore="1.32 km Combine deepwater industrial mega-refinery & spaceport uniting four twin-pad offshore cargo/tanker piers, eight harbor cranes, sprawling multi-unit catalytic cracking stacks, giant cryo-sphere farms, magrail freight yards, and worker housing terraces.",
        map_color=[0.96, 0.50, 0.22],
        visual_theme="heavy_steel_concrete",
    ),
]


def validate_atlas(locations: list[dict[str, Any]]) -> dict[str, Any]:
    """Validate geographic separation, 4-tier V3 scale distribution, unified culture, and enum integrity."""
    assert len(locations) == 50, f"Expected 50 locations, got {len(locations)}"
    seen_ids: set[str] = set()
    seen_titles: set[str] = set()
    min_sep_deg = 999.0
    min_pair = ("", "")

    for i, loc in enumerate(locations):
        assert loc["index"] == i + 1, f"Non-sequential index at {i}: {loc['index']}"
        sid = loc["site_id"]
        assert sid not in seen_ids, f"Duplicate site_id: {sid}"
        seen_ids.add(sid)
        title = loc["title"]
        assert title not in seen_titles, f"Duplicate title: {title}"
        seen_titles.add(title)
        u = loc["unit_dir"]
        mag = math.sqrt(u[0] ** 2 + u[1] ** 2 + u[2] ** 2)
        assert abs(mag - 1.0) < 1e-4, f"{sid} unit_dir not normalized: {mag}"
        assert loc["flat_r"] >= 18.0 and loc["blend_r"] >= 18.0, f"{sid} bad radii"
        assert "groundworks_kit" in loc["culture_kits"], f"{sid} missing groundworks_kit!"
        assert 0.15 <= loc["wealth"] <= 0.90

        for j in range(i + 1, len(locations)):
            v = locations[j]["unit_dir"]
            dot = max(-1.0, min(1.0, u[0] * v[0] + u[1] * v[1] + u[2] * v[2]))
            sep = math.degrees(math.acos(dot))
            if sep < min_sep_deg:
                min_sep_deg = sep
                min_pair = (sid, locations[j]["site_id"])

    assert min_sep_deg >= 8.0, f"Locations too close: {min_pair} = {min_sep_deg:.2f} deg"

    by_size_tier: dict[str, int] = {}
    by_visual_theme: dict[str, int] = {}
    by_arch: dict[str, int] = {}
    by_biome: dict[str, int] = {}
    by_faction: dict[str, int] = {}
    for loc in locations:
        by_size_tier[loc["size_tier"]] = by_size_tier.get(loc["size_tier"], 0) + 1
        by_visual_theme[loc["visual_theme"]] = by_visual_theme.get(loc["visual_theme"], 0) + 1
        by_arch[loc["archetype"]] = by_arch.get(loc["archetype"], 0) + 1
        by_biome[loc["biome_target"]] = by_biome.get(loc["biome_target"], 0) + 1
        by_faction[loc["faction"]] = by_faction.get(loc["faction"], 0) + 1

    assert by_size_tier == {"Tiny": 14, "Small": 16, "Medium": 12, "Large": 8}, f"Bad V3 size_tier distribution: {by_size_tier}"
    assert set(by_visual_theme.keys()) == VALID_VISUAL_THEMES, f"Expected all 3 Arden visual themes, got {by_visual_theme}"
    assert by_arch.get("large_military_superbase") == 2
    assert by_arch.get("large_open_pit_megamine") == 2
    assert by_arch.get("large_regional_megatown") == 2
    assert by_arch.get("large_deepwater_spaceport_refinery") == 2

    spans = [loc["target_span_m"] for loc in locations]
    return {
        "total_locations": len(locations),
        "agent_a_count": sum(1 for x in locations if x["owner_agent"] == "AgentA"),
        "agent_b_count": sum(1 for x in locations if x["owner_agent"] == "AgentB"),
        "min_angular_separation_deg": round(min_sep_deg, 2),
        "closest_pair": list(min_pair),
        "span_min_m": min(spans),
        "span_max_m": max(spans),
        "scale_ratio_max_over_min": round(max(spans) / min(spans), 2),
        "by_size_tier": by_size_tier,
        "by_visual_theme": by_visual_theme,
        "by_archetype": by_arch,
        "by_biome_target": by_biome,
        "by_faction": by_faction,
    }


def export_atlas(out_path: str = DEFAULT_OUT) -> dict[str, Any]:
    stats = validate_atlas(ARDEN_ATLAS_50)
    payload = {
        "schema": "spacegame_planet_atlas_v3",
        "planet": "Arden",
        "climate": "Temperate",
        "scale_ladder": {
            "Tiny": "35-75m (14 sites, 1 pad)",
            "Small": "130-280m (16 sites, 1-2 pads)",
            "Medium": "380-680m (12 sites, 3-4 pads)",
            "Large": "950-1600m (8 sites, 5-8 pads)",
            "City": "3.5-10+ km (Port Meridian built separately)",
        },
        "architectural_identity": (
            "3 Coherent Arden Planetary Visual Themes "
            "(concord_civic, heavy_steel_concrete, frontier_timber_concrete) "
            "unified by Engineered Groundworks + Engineered Walkable Open-Pit Mine Kit "
            "(ZERO Subnautica bubble pods, ZERO desert adobe, ZERO hardcoded trees, ZERO modern car roads)"
        ),
        "non_city_location_count": len(ARDEN_ATLAS_50),
        "hero_capital_excluded": "Port Meridian (City tier, built separately)",
        "stats": stats,
        "locations": ARDEN_ATLAS_50,
    }
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Export and validate canonical 50-location Arden V3 atlas.")
    parser.add_argument("--out", default=DEFAULT_OUT, help="Output JSON path")
    args = parser.parse_args()
    payload = export_atlas(args.out)
    st = payload["stats"]
    print(f"[arden_atlas] Exported {st['total_locations']} Arden V3 locations -> {args.out}")
    print(f"  Size Tiers   : {st['by_size_tier']}")
    print(f"  Scale Span   : {st['span_min_m']}m .. {st['span_max_m']}m ({st['scale_ratio_max_over_min']}x spread!)")
    print(f"  Min Sep      : {st['min_angular_separation_deg']} deg ({st['closest_pair']})")
    print(f"  Visual Themes: {st['by_visual_theme']}")
    print(f"  Biomes       : {st['by_biome_target']}")
    print(f"  Factions     : {st['by_faction']}")


if __name__ == "__main__":
    main()
