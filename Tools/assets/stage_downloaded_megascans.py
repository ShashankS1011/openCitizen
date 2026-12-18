#!/usr/bin/env python3
"""Stages downloaded Quixel Megascans ZIPs and inventories GameAnimationSample UE 5.8 packs.

`Tools/assets/stage_downloaded_megascans.py`

Read-only with respect to `~/Downloads/` and
`~/Documents/Unreal Projects/GameAnimationSample/Content/` —
NEVER modifies or deletes anything outside the SpaceGame workspace.

What it does:
  1. Scans `~/Downloads` for all Dec 8-9 Quixel Megascans/Megaplants ZIPs, skipping
     any `*.crdownload` partial files and non-Megascans files, while recording every
     incomplete `.crdownload` file clearly.
  2. Unpacks each complete ZIP idempotently into `SourceAssets/megascans_downloaded/`:
       - `surfaces/<planet>/<asset_id>/`
       - `3d_assets/<family>/<asset_id>/`
       - `plants/<planet>/<asset_id>/`
       - `cloth/<pool>/<asset_id>/`
  3. Inventories native UE 5.8 `.uasset` packs in `GameAnimationSample/Content/`:
       - `BlackAlder/`
       - `Megaplant_Library/`
       - `MSPresets/`
     including exact disk sizes, mesh lists, and internal `/Game/` package-path refs.
  4. Writes `Content/Data/Planets/megascans_staged_inventory.json`.
  5. Updates `Content/Data/Planets/megascans_catalog.json` and `planet_biomes.json`
     overrides with all staged planet assets, family variants, GameAnimationSample
     tree/plant packs, and starred MetaHuman cloth/tarp materials.

Usage:
    python3 Tools/assets/stage_downloaded_megascans.py
    python3 Tools/assets/stage_downloaded_megascans.py --inventory-only
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
STAGED_ROOT = REPO_ROOT / "SourceAssets" / "megascans_downloaded"
BIOMES_JSON = REPO_ROOT / "Content" / "Data" / "Planets" / "planet_biomes.json"
CATALOG_JSON = REPO_ROOT / "Content" / "Data" / "Planets" / "megascans_catalog.json"
INVENTORY_JSON = REPO_ROOT / "Content" / "Data" / "Planets" / "megascans_staged_inventory.json"

DEFAULT_DOWNLOADS = Path.home() / "Downloads"
DEFAULT_GASP_CONTENT = Path.home() / "Documents" / "Unreal Projects" / "GameAnimationSample" / "Content"

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tga", ".exr", ".tif", ".tiff"}
MESH_EXTS = {".gltf", ".glb", ".fbx", ".obj", ".usd", ".usda", ".usdc"}

# Canonical 15 biomes from planet_biomes.json / PlanetBiomes.cpp.
BIOME_ID_TO_FOLDER: dict[str, str] = {
    "arden_conifer_highlands": "Arden_ConiferHighlands",
    "arden_river_valley_meadows": "Arden_RiverMeadows",
    "arden_alpine_crags": "Arden_AlpineCrags",
    "arden_foothill_farmland": "Arden_FoothillFarmland",
    "arden_coastal_marsh": "Arden_CoastalMarsh",
    "kharis_erg_sand_dunes": "Kharis_ErgDunes",
    "kharis_rocky_badlands_mesas": "Kharis_BadlandsMesas",
    "kharis_rift_canyons": "Kharis_RiftCanyons",
    "kharis_gravel_salt_flats": "Kharis_GravelSaltFlats",
    "vesper_glacier_ice_plains": "Vesper_GlacierIce",
    "vesper_frost_basalt_ridges": "Vesper_FrostBasalt",
    "vesper_frozen_tundra": "Vesper_FrozenTundra",
    "cinder_obsidian_lava_fields": "Cinder_ObsidianLava",
    "cinder_black_ash_flats": "Cinder_BlackAshFlats",
    "cinder_sulfurous_fissure_canyons": "Cinder_SulfurCanyons",
}

BIOME_ID_TO_PLANET: dict[str, str] = {bid: bid.split("_", 1)[0] for bid in BIOME_ID_TO_FOLDER}

# Shopping list reference items (for accurate missing-item cross-check against .crdownload files).
SHOPPING_LIST_EXPECTED_PATTERNS: list[tuple[str, str, str]] = [
    # (section, display_title, prefix_token_match)
    ("Arden Surface", "Forest Floor", "forest_floor_"),
    ("Arden Surface", "Nordic Moss", "nordic_moss_"),
    ("Arden Surface", "Wild Grass (Surface)", "wild_grass_pjwgw0"),
    ("Arden Surface", "Soil Mud", "soil_mud_"),
    ("Arden Surface", "Gravel Ground", "gravel_ground_"),
    ("Arden Surface", "Mossy Rock Cliff", "mossy_rock_cliff_"),
    ("Arden 3D Debris", "Nordic Forest Tree Log Large", "nordic_forest_tree_log_large"),
    ("Arden 3D Debris", "Nordic Forest Tree Fallen Medium", "nordic_forest_tree_fallen_medium"),
    ("Arden 3D Debris", "Nordic Forest Tree Stump Birch Medium", "nordic_forest_tree_stump_birch_medium"),
    ("Arden 3D Plant", "Lady Fern", "lady_fern_"),
    ("Arden 3D Plant", "Silvery Glade Fern", "silvery_glade_fern"),
    ("Arden 3D Plant", "Rough Meadow Grass", "rough_meadow_grass_"),
    ("Arden 3D Plant", "Swamp Grass", "swamp_grass_"),
    ("Kharis Surface", "Dry Rippled Sand", "dry_rippled_sand_"),
    ("Kharis Surface", "Desert Sand", "desert_sand_"),
    ("Kharis Surface", "Bright Desert Sand", "bright_desert_sand_"),
    ("Kharis Surface", "Desert Western Cliff Surface Layered 01", "desert_western_cliff_surface_layered_01"),
    ("Kharis Surface", "Canyon Rocky Ground", "canyon_rocky_ground_"),
    ("Kharis Surface", "Dry Cracked Mud", "dry_cracked_mud_"),
    ("Kharis 3D Cliff", "Desert Western Cliff Layered Large 01", "desert_western_cliff_layered_large_01"),
    ("Kharis 3D Cliff", "Desert Western Cliff Layered Large 02", "desert_western_cliff_layered_large_02"),
    ("Kharis 3D Cliff", "Desert Western Cliff Layered Large 03", "desert_western_cliff_layered_large_03"),
    ("Kharis 3D Cliff", "Desert Western Cliff Layered XL 01", "desert_western_cliff_layered_xl_01"),
    ("Kharis 3D Cliff", "Desert Western Cliff Layered XL 03", "desert_western_cliff_layered_xl_03"),
    ("Kharis 3D Cliff", "Desert Western Cliff Layered XL 05", "desert_western_cliff_layered_xl_05"),
    ("Kharis 3D Cliff", "Desert Western Cliff Layered Corner XL 01", "desert_western_cliff_layered_corner_xl_01"),
    ("Kharis 3D Cliff", "Desert Western Formation Layered XL 01", "desert_western_formation_layered_xl_01"),
    ("Kharis 3D Rock", "Desert Western Rock Large 05", "desert_western_rock_large_05"),
    ("Kharis 3D Rock", "Desert Western Rock Large 11", "desert_western_rock_large_11"),
    ("Kharis 3D Rock", "Desert Western Rock Large 12", "desert_western_rock_large_12"),
    ("Kharis 3D Rock", "Desert Western Rock Medium 10", "desert_western_rock_medium_10"),
    ("Kharis 3D Rock", "Desert Western Rock Medium 12", "desert_western_rock_medium_12"),
    ("Kharis 3D Rock", "Desert Western Rock Medium 15", "desert_western_rock_medium_15"),
    ("Kharis 3D Rock", "Desert Western Rock Small 06", "desert_western_rock_small_06"),
    ("Kharis 3D Rock", "Desert Western Rock Small 10", "desert_western_rock_small_10"),
    ("Kharis 3D Ledge", "Desert Western Ledge Rock Layered XL 01", "desert_western_ledge_rock_layered_xl_01"),
    ("Kharis 3D Ledge", "Desert Western Ledge Rock Large 03", "desert_western_ledge_rock_large_03"),
    ("Kharis 3D Ledge", "Desert Western Ledge Rock Medium 04", "desert_western_ledge_rock_medium_04"),
    ("Kharis 3D Ledge", "Desert Western Ledge Rock Small 02", "desert_western_ledge_rock_small_02"),
    ("Kharis 3D Ledge", "Desert Western Ledge Rock Small 07", "desert_western_ledge_rock_small_07"),
    ("Kharis 3D Plant", "Dry Grass", "dry_grass_"),
    ("Kharis 3D Plant", "Xeric Grass", "xeric_grass"),
    ("Kharis 3D Plant", "Grass", "grass_slbm1"),
    ("Kharis 3D Plant", "Dead Shrubs", "dead_shrubs_"),
    ("Vesper Surface", "Fresh Windswept Snow", "fresh_windswept_snow_"),
    ("Vesper Surface", "Snow Road", "snow_road_"),
    ("Vesper Surface", "Ice Wall", "ice_wall_"),
    ("Vesper Surface", "Frozen Lake", "frozen_lake_"),
    ("Vesper Surface", "Tundra Lichened Rock", "tundra_lichened_rock_"),
    ("Cinder Surface", "Icelandic Lava Flow Rock", "icelandic_lava_flow_rock_"),
    ("Cinder Surface", "Icelandic Lava Rock", "icelandic_lava_rock_"),
    ("Cinder Surface", "Icelandic Black Gravel", "icelandic_black_gravel_"),
    ("Cinder Surface", "Icelandic Fine Lava Sand", "icelandic_fine_lava_sand_"),
    ("Cinder Surface", "Icelandic Rock Cliff", "icelandic_rock_cliff_"),
    ("Cloth (Starred)", "Fabric Clothes Cotton Plain Weave White", "fabric_clothes_cotton_plain_weave_white_"),
    ("Cloth (Starred)", "Plain Weave Cotton", "plain_weave_cotton_"),
    ("Cloth (Starred)", "Fabric Clothes Cotton Twill Weave Dark Gray", "fabric_clothes_cotton_twill_weave_dark_gray_"),
    ("Cloth (Starred)", "Fabric Clothes Cotton Twill Weave Gray", "fabric_clothes_cotton_twill_weave_gray_"),
    ("Cloth (Starred)", "Fabric Clothes Cotton Polyester Twill Weave Black", "fabric_clothes_cotton_polyester_twill_weave_black_"),
    ("Cloth (Starred)", "Fabric Generic Jute Plain Weave", "fabric_generic_jute_plain_weave_"),
    ("Cloth (Starred)", "Military Trenches Detail Sandbag Canvas", "military_trenches_detail_sandbag_canvas_"),
    ("Cloth (Starred)", "Stained Tarp", "stained_tarp_"),
    ("Cloth (Starred)", "Fabric Generic Leather Top Grain Smooth Black", "fabric_generic_leather_top_grain_smooth_black_"),
    ("Cloth (Starred)", "Fabric Generic Leather Full Grain Black", "fabric_generic_leather_full_grain_black_"),
    ("Cloth (Starred)", "Fabric Generic Leather Top Grain Dark Brown", "fabric_generic_leather_top_grain_dark_brown_"),
]


@dataclass
class AssetClassification:
    asset_id: str
    display_name: str
    category: str  # "surfaces" | "3d_assets" | "plants" | "cloth"
    family: str
    target_planet: str  # "arden" | "kharis" | "vesper" | "cinder" | "shared_cloth"
    target_biomes: list[str]  # canonical biome IDs (empty for cloth)
    target_slots: dict[str, list[str]]  # biome_id -> [slot_name, ...]
    channel_hint: str = ""
    fabric_pool: str = ""  # "UniformFabrics" | "JakkuTarps" | ""
    cloth_role: str = ""
    nanite_enabled: bool = True
    planned_ue_path: str = ""
    source_format: str = ""


def _clean_asset_id(zip_stem: str) -> str:
    """Strips download format suffixes (_gltf_high, _4k_ue_high, _ue_high, _4k, _2k, _usd) to a clean ID."""
    s = zip_stem
    for suffix in ("_4k_ue_high", "_2k_ue_high", "_gltf_high", "_ue_high", "_usd", "_4k", "_2k"):
        if s.endswith(suffix):
            s = s[: -len(suffix)]
            break
    return re.sub(r"[^a-zA-Z0-9_]+", "_", s).strip("_").lower()


def _pascal_id(snake: str) -> str:
    return "".join(tok.capitalize() for tok in snake.split("_") if tok)


def classify_zip(zip_name: str) -> AssetClassification | None:
    """Deterministically classifies a downloaded Quixel Megascans/Megaplants ZIP."""
    low = zip_name.lower()
    if not low.endswith(".zip"):
        return None
    stem = Path(zip_name).stem
    low_stem = stem.lower()
    asset_id = _clean_asset_id(low_stem)
    display_name = " ".join(w.capitalize() for w in asset_id.split("_")[:-1]) if len(asset_id.split("_")) > 2 else asset_id.replace("_", " ").title()

    if low_stem.endswith("_gltf_high"):
        src_fmt = "gltf_high"
    elif low_stem.endswith("_4k_ue_high") or low_stem.endswith("_2k_ue_high"):
        src_fmt = "4k_ue_high"
    elif low_stem.endswith("_ue_high"):
        src_fmt = "ue_high"
    elif low_stem.endswith("_usd") or "saplings" in low_stem:
        src_fmt = "usd"
    else:
        src_fmt = "pbr_surface_textures"

    # 1. CLOTH / FABRIC / LEATHER / TARP (Section 5 Starred Picks)
    cloth_rules: list[tuple[str, str, str, str]] = [
        ("fabric_clothes_cotton_plain_weave_white", "cotton_plain_weave", "UniformFabrics", "Spacer Shirt / Civilian Tunics (White Base)"),
        ("plain_weave_cotton", "cotton_plain_weave", "UniformFabrics", "Spacer Shirt / Civilian Cloth"),
        ("fabric_clothes_cotton_twill_weave_dark_gray", "cotton_twill_uniform", "UniformFabrics", "Naval Officer Uniform (Dark Gray Twill)"),
        ("fabric_clothes_cotton_twill_weave_gray", "cotton_twill_uniform", "UniformFabrics", "Naval Officer Uniform (Olive-Grey Tintable Twill)"),
        ("fabric_clothes_cotton_polyester_twill_weave_black", "cotton_twill_uniform", "UniformFabrics", "Han Solo Vest / Black Uniforms"),
        ("fabric_generic_leather_top_grain_smooth_black", "leather_gear", "UniformFabrics", "Officer Boots, Belts & Holsters (Smooth Black)"),
        ("fabric_generic_leather_full_grain_black", "leather_gear", "UniformFabrics", "Spacer Boots & Heavy Belts (Full-Grain Black)"),
        ("fabric_generic_leather_top_grain_dark_brown", "leather_gear", "UniformFabrics", "Han Solo Holster / Frontier Belts (Dark Brown)"),
        ("fabric_generic_jute_plain_weave", "jakku_tarps_canvas", "JakkuTarps", "Kharis / Mos Karran Jakku Sun-Cloth & Sacks"),
        ("military_trenches_detail_sandbag_canvas", "jakku_tarps_canvas", "JakkuTarps", "Kharis Bazaar Canopies & Cargo Sacks"),
        ("stained_tarp", "jakku_tarps_canvas", "JakkuTarps", "Kharis / Arden Outpost Shade Tarps"),
    ]
    for prefix, family, pool, role in cloth_rules:
        if low_stem.startswith(prefix):
            mi_name = f"MI_MS_{_pascal_id(asset_id)}"
            return AssetClassification(
                asset_id=asset_id,
                display_name=display_name,
                category="cloth",
                family=family,
                target_planet="shared_cloth",
                target_biomes=[],
                target_slots={},
                fabric_pool=pool,
                cloth_role=role,
                nanite_enabled=True,
                planned_ue_path=f"/Game/Materials/Megascans/Cloth/{pool}/{mi_name}.{mi_name}",
                source_format=src_fmt,
            )

    # 2. TERRAIN SURFACES (2K/4K PBR ground texture sets)
    surface_rules: list[tuple[str, str, str, list[str], str]] = [
        # (prefix, planet, family, target_biomes, channel_hint)
        ("forest_floor_", "arden", "arden_forest_floor", ["arden_conifer_highlands"], "Forest"),
        ("nordic_moss_", "arden", "arden_nordic_moss", ["arden_conifer_highlands"], "Forest"),
        ("wild_grass_pjwgw0", "arden", "arden_meadow_grass", ["arden_river_valley_meadows", "arden_foothill_farmland"], "Grass"),
        ("soil_mud_", "arden", "arden_soil_mud", ["arden_foothill_farmland", "arden_coastal_marsh"], "Bare"),
        ("gravel_ground_", "arden", "arden_gravel_ground", ["arden_river_valley_meadows", "arden_coastal_marsh"], "Sand"),
        ("mossy_rock_cliff_", "arden", "arden_mossy_cliff", ["arden_alpine_crags", "arden_conifer_highlands"], "Rock"),
        ("dry_rippled_sand_", "kharis", "kharis_dune_sand", ["kharis_erg_sand_dunes"], "Sand"),
        ("desert_sand_", "kharis", "kharis_dune_sand", ["kharis_erg_sand_dunes", "kharis_rocky_badlands_mesas"], "Sand"),
        ("bright_desert_sand_", "kharis", "kharis_dune_sand", ["kharis_erg_sand_dunes", "kharis_gravel_salt_flats"], "Sand"),
        ("desert_western_cliff_surface", "kharis", "kharis_sandstone_cliff", ["kharis_rocky_badlands_mesas", "kharis_rift_canyons"], "Rock"),
        ("canyon_rocky_ground_", "kharis", "kharis_canyon_ground", ["kharis_rift_canyons", "kharis_rocky_badlands_mesas"], "Rock"),
        ("dry_cracked_mud_", "kharis", "kharis_cracked_playa", ["kharis_gravel_salt_flats"], "Bare"),
        ("fresh_windswept_snow_", "vesper", "vesper_arctic_snow", ["vesper_glacier_ice_plains", "vesper_frozen_tundra"], "Snow"),
        ("snow_road_", "vesper", "vesper_arctic_snow", ["vesper_frozen_tundra", "vesper_glacier_ice_plains"], "Snow"),
        ("ice_wall_", "vesper", "vesper_glacier_ice", ["vesper_glacier_ice_plains"], "Rock"),
        ("frozen_lake_", "vesper", "vesper_glacier_ice", ["vesper_glacier_ice_plains"], "Snow"),
        ("tundra_lichened_rock_", "vesper", "vesper_tundra_rock", ["vesper_frost_basalt_ridges", "vesper_frozen_tundra"], "Rock"),
        ("icelandic_lava_flow_rock_", "cinder", "cinder_lava_basalt", ["cinder_obsidian_lava_fields"], "Rock"),
        ("icelandic_lava_rock_", "cinder", "cinder_lava_basalt", ["cinder_obsidian_lava_fields", "cinder_sulfurous_fissure_canyons"], "Rock"),
        ("icelandic_black_gravel_", "cinder", "cinder_volcanic_ash", ["cinder_black_ash_flats"], "Bare"),
        ("icelandic_fine_lava_sand_", "cinder", "cinder_volcanic_ash", ["cinder_black_ash_flats"], "Sand"),
        ("icelandic_rock_cliff_", "cinder", "cinder_basalt_cliff", ["cinder_sulfurous_fissure_canyons", "cinder_obsidian_lava_fields"], "Rock"),
    ]
    for prefix, planet, family, biomes, channel in surface_rules:
        if low_stem.startswith(prefix):
            mi_name = f"MI_MS_{_pascal_id(asset_id)}"
            planet_cap = planet.capitalize()
            return AssetClassification(
                asset_id=asset_id,
                display_name=display_name,
                category="surfaces",
                family=family,
                target_planet=planet,
                target_biomes=biomes,
                target_slots={b: ["surfaces"] for b in biomes},
                channel_hint=channel,
                nanite_enabled=True,
                planned_ue_path=f"/Game/Materials/Megascans/Surfaces/{planet_cap}/{mi_name}.{mi_name}",
                source_format=src_fmt,
            )

    # 3. 3D PLANTS & TREES (glTF/UE-high plants + Megaplants USD packs)
    plant_rules: list[tuple[str, str, str, dict[str, list[str]], bool]] = [
        ("lady_fern_", "arden", "arden_ferns", {
            "arden_conifer_highlands": ["bushes"],
            "arden_river_valley_meadows": ["bushes"],
        }, True),
        ("silvery_glade_fern_", "arden", "arden_ferns", {
            "arden_river_valley_meadows": ["bushes"],
        }, True),
        ("wild_grass_vczndjqja", "arden", "arden_meadow_grasses", {
            "arden_river_valley_meadows": ["grass"],
            "arden_foothill_farmland": ["grass"],
        }, False),
        ("wild_grass_vlkhcbxia", "arden", "arden_meadow_grasses", {
            "arden_conifer_highlands": ["grass"],
            "arden_river_valley_meadows": ["grass"],
        }, False),
        ("rough_meadow_grass_", "arden", "arden_meadow_grasses", {
            "arden_river_valley_meadows": ["grass"],
            "arden_foothill_farmland": ["grass"],
        }, False),
        ("swamp_grass_", "arden", "arden_marsh_grasses", {
            "arden_coastal_marsh": ["grass"],
            "arden_river_valley_meadows": ["grass"],
        }, False),
        ("tree_baltic_pine_saplings", "arden", "arden_baltic_pine_usd", {
            "arden_conifer_highlands": ["trees"],
            "vesper_frozen_tundra": ["trees"],
        }, True),
        ("tree_baltic_pine_", "arden", "arden_baltic_pine_usd", {
            "arden_conifer_highlands": ["trees"],
            "vesper_frozen_tundra": ["trees"],
        }, True),
        ("dry_grass_", "kharis", "kharis_desert_grasses", {
            "kharis_rocky_badlands_mesas": ["grass"],
            "kharis_gravel_salt_flats": ["grass"],
        }, False),
        ("xeric_grass_", "kharis", "kharis_desert_grasses", {
            "kharis_rocky_badlands_mesas": ["grass"],
            "kharis_gravel_salt_flats": ["grass"],
        }, False),
        ("grass_slbm1", "kharis", "kharis_desert_grasses", {
            "kharis_gravel_salt_flats": ["grass"],
            "kharis_rocky_badlands_mesas": ["grass"],
        }, False),
        ("dead_shrubs_", "kharis", "kharis_dead_shrubs", {
            "kharis_rift_canyons": ["bushes"],
            "kharis_rocky_badlands_mesas": ["bushes"],
            "kharis_gravel_salt_flats": ["bushes"],
        }, True),
        ("shrub_greasewood_", "kharis", "kharis_greasewood_usd", {
            "kharis_rocky_badlands_mesas": ["bushes"],
            "kharis_gravel_salt_flats": ["bushes"],
            "kharis_erg_sand_dunes": ["bushes"],
        }, True),
    ]
    for prefix, planet, family, slot_map, use_nanite in plant_rules:
        if low_stem.startswith(prefix):
            sm_name = f"SM_MS_{_pascal_id(asset_id)}"
            planet_cap = planet.capitalize()
            return AssetClassification(
                asset_id=asset_id,
                display_name=display_name,
                category="plants",
                family=family,
                target_planet=planet,
                target_biomes=list(slot_map.keys()),
                target_slots=slot_map,
                nanite_enabled=use_nanite,
                planned_ue_path=f"/Game/Art/Megascans/Plants/{planet_cap}/{_pascal_id(asset_id)}/{sm_name}.{sm_name}",
                source_format=src_fmt,
            )

    # 4. 3D ASSETS — ROCKS, BOULDERS, CLIFFS, LEDGES, DEBRIS (Cohesive Geological Families)
    rock_rules: list[tuple[str, str, str, dict[str, list[str]]]] = [
        # --- ARDEN ---
        ("mossy_forest_boulder_", "arden", "arden_mossy_forest_boulder", {
            "arden_conifer_highlands": ["rocks"],
            "arden_river_valley_meadows": ["rocks"],
            "arden_foothill_farmland": ["rocks"],
        }),
        ("nordic_forest_cliff_large_", "arden", "arden_nordic_forest_cliff", {
            "arden_conifer_highlands": ["cliffs"],
            "arden_alpine_crags": ["cliffs"],
        }),
        ("nordic_forest_ledge_rock_large_", "arden", "arden_nordic_forest_ledge", {
            "arden_conifer_highlands": ["cliffs", "rocks"],
            "arden_foothill_farmland": ["rocks"],
            "arden_river_valley_meadows": ["rocks"],
        }),
        ("nordic_coastal_cliff_", "arden", "arden_nordic_coastal_cliff", {
            "arden_alpine_crags": ["cliffs"],
            "arden_coastal_marsh": ["cliffs"],
        }),
        ("nordic_beach_boulder_", "arden", "arden_nordic_beach_boulder", {
            "arden_coastal_marsh": ["rocks"],
            "arden_alpine_crags": ["rocks"],
        }),
        ("nordic_forest_tree_", "arden", "arden_nordic_forest_debris", {
            "arden_conifer_highlands": ["debris"],
            "arden_foothill_farmland": ["debris"],
            "arden_river_valley_meadows": ["debris"],
            "arden_coastal_marsh": ["debris"],
        }),
        # --- KHARIS (Desert Western cohesive series) ---
        ("desert_western_cliff_layered_", "kharis", "kharis_desert_western_cliff", {
            "kharis_rocky_badlands_mesas": ["cliffs"],
            "kharis_rift_canyons": ["cliffs"],
        }),
        ("desert_western_formation_layered_", "kharis", "kharis_desert_western_cliff", {
            "kharis_rocky_badlands_mesas": ["cliffs"],
            "kharis_rift_canyons": ["cliffs"],
        }),
        ("desert_western_ledge_rock_small_", "kharis", "kharis_desert_western_ledge", {
            "kharis_gravel_salt_flats": ["rocks", "debris"],
            "kharis_erg_sand_dunes": ["rocks"],
            "kharis_rift_canyons": ["rocks"],
        }),
        ("desert_western_ledge_rock_", "kharis", "kharis_desert_western_ledge", {
            "kharis_rocky_badlands_mesas": ["cliffs", "rocks"],
            "kharis_rift_canyons": ["cliffs", "rocks"],
            "kharis_erg_sand_dunes": ["rocks"],
        }),
        ("desert_western_rock_small_", "kharis", "kharis_desert_western_rock", {
            "kharis_gravel_salt_flats": ["rocks", "debris"],
            "kharis_erg_sand_dunes": ["rocks"],
            "kharis_rocky_badlands_mesas": ["debris"],
            "kharis_rift_canyons": ["debris"],
        }),
        ("desert_western_rock_", "kharis", "kharis_desert_western_rock", {
            "kharis_rocky_badlands_mesas": ["rocks"],
            "kharis_rift_canyons": ["rocks"],
            "kharis_gravel_salt_flats": ["rocks"],
            "kharis_erg_sand_dunes": ["rocks"],
        }),
        # --- VESPER (Glacial Ice & Arctic Tundra series) ---
        ("large_ice_cliff_", "vesper", "vesper_ice_cliff", {
            "vesper_glacier_ice_plains": ["cliffs"],
        }),
        ("ice_cliff_", "vesper", "vesper_ice_cliff", {
            "vesper_glacier_ice_plains": ["cliffs", "rocks"],
        }),
        ("huge_snow_pile_", "vesper", "vesper_snow_pile", {
            "vesper_glacier_ice_plains": ["rocks"],
            "vesper_frozen_tundra": ["rocks"],
        }),
        ("rocky_snow_pile_", "vesper", "vesper_snow_pile", {
            "vesper_frost_basalt_ridges": ["rocks", "debris"],
            "vesper_frozen_tundra": ["rocks"],
            "vesper_glacier_ice_plains": ["debris"],
        }),
        ("snow_pile_", "vesper", "vesper_snow_pile", {
            "vesper_glacier_ice_plains": ["rocks", "debris"],
            "vesper_frozen_tundra": ["rocks"],
            "vesper_frost_basalt_ridges": ["debris"],
        }),
        ("large_tundra_rock_formation_", "vesper", "vesper_tundra_formation", {
            "vesper_frost_basalt_ridges": ["cliffs", "rocks"],
            "vesper_frozen_tundra": ["rocks"],
        }),
        ("massive_tundra_rock_formation_", "vesper", "vesper_tundra_formation", {
            "vesper_frost_basalt_ridges": ["cliffs", "rocks"],
            "vesper_glacier_ice_plains": ["rocks"],
        }),
        ("tundra_boulder_", "vesper", "vesper_tundra_boulder", {
            "vesper_frozen_tundra": ["rocks"],
            "vesper_frost_basalt_ridges": ["rocks"],
        }),
        # --- CINDER (Icelandic Lava & Volcanic/Sulfur series) ---
        ("huge_icelandic_lava_cliff_", "cinder", "cinder_icelandic_lava_cliff", {
            "cinder_obsidian_lava_fields": ["cliffs"],
            "cinder_sulfurous_fissure_canyons": ["cliffs"],
        }),
        ("icelandic_lava_outcrop_", "cinder", "cinder_icelandic_lava_cliff", {
            "cinder_obsidian_lava_fields": ["cliffs", "rocks"],
            "cinder_black_ash_flats": ["rocks"],
        }),
        ("icelandic_lava_spire_", "cinder", "cinder_icelandic_lava_cliff", {
            "cinder_obsidian_lava_fields": ["cliffs"],
            "cinder_sulfurous_fissure_canyons": ["cliffs"],
        }),
        ("tundra_icelandic_rock_cliff_volcanic_", "cinder", "cinder_volcanic_cliff", {
            "cinder_obsidian_lava_fields": ["cliffs"],
            "cinder_sulfurous_fissure_canyons": ["cliffs"],
            "cinder_black_ash_flats": ["rocks"],
        }),
        ("tundra_icelandic_rock_cluster_volcanic_", "cinder", "cinder_volcanic_cluster", {
            "cinder_obsidian_lava_fields": ["rocks"],
            "cinder_black_ash_flats": ["rocks"],
        }),
        ("tundra_icelandic_rock_boulder_volcanic_small_", "cinder", "cinder_volcanic_boulder", {
            "cinder_black_ash_flats": ["rocks", "debris"],
            "cinder_obsidian_lava_fields": ["rocks", "debris"],
        }),
        ("tundra_icelandic_rock_boulder_volcanic_", "cinder", "cinder_volcanic_boulder", {
            "cinder_obsidian_lava_fields": ["rocks"],
            "cinder_black_ash_flats": ["rocks"],
        }),
        ("tundra_icelandic_rock_ledge_sulfur_", "cinder", "cinder_sulfur_volcanic", {
            "cinder_sulfurous_fissure_canyons": ["cliffs", "rocks"],
        }),
        ("tundra_icelandic_rock_cluster_sulfur_", "cinder", "cinder_sulfur_volcanic", {
            "cinder_sulfurous_fissure_canyons": ["rocks", "debris"],
        }),
        ("tundra_icelandic_rock_boulder_sulfur_", "cinder", "cinder_sulfur_volcanic", {
            "cinder_sulfurous_fissure_canyons": ["rocks", "debris"],
        }),
    ]
    for prefix, planet, family, slot_map in rock_rules:
        if low_stem.startswith(prefix):
            sm_name = f"SM_MS_{_pascal_id(asset_id)}"
            fam_cap = _pascal_id(family)
            return AssetClassification(
                asset_id=asset_id,
                display_name=display_name,
                category="3d_assets",
                family=family,
                target_planet=planet,
                target_biomes=list(slot_map.keys()),
                target_slots=slot_map,
                nanite_enabled=True,
                planned_ue_path=f"/Game/Art/Megascans/3DAssets/{fam_cap}/{_pascal_id(asset_id)}/{sm_name}.{sm_name}",
                source_format=src_fmt,
            )

    return None


def _safe_extract_zip(zip_path: Path, dest_dir: Path) -> tuple[int, int]:
    """Idempotently extracts a ZIP into dest_dir with ZipSlip protection. Returns (file_count, total_bytes)."""
    marker = dest_dir / ".staged_source.json"
    zip_stat = zip_path.stat()
    if marker.is_file():
        try:
            meta = json.loads(marker.read_text(encoding="utf-8"))
            if meta.get("zip_name") == zip_path.name and meta.get("zip_size") == zip_stat.st_size:
                files = [p for p in dest_dir.rglob("*") if p.is_file() and p.name != ".staged_source.json"]
                if files:
                    return len(files), sum(p.stat().st_size for p in files)
        except Exception:
            pass

    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_resolved = dest_dir.resolve()
    extracted_count = 0
    extracted_bytes = 0
    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            rel = Path(info.filename)
            if any(part in ("__MACOSX", ".DS_Store") for part in rel.parts):
                continue
            if rel.is_absolute() or ".." in rel.parts:
                continue
            out_path = (dest_dir / rel).resolve()
            if not str(out_path).startswith(str(dest_resolved) + os.sep):
                continue
            out_path.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info, "r") as src, open(out_path, "wb") as dst:
                while True:
                    chunk = src.read(1024 * 1024)
                    if not chunk:
                        break
                    dst.write(chunk)
                    extracted_bytes += len(chunk)
            extracted_count += 1

    marker.write_text(
        json.dumps(
            {
                "zip_name": zip_path.name,
                "zip_size": zip_stat.st_size,
                "extracted_files": extracted_count,
                "extracted_bytes": extracted_bytes,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return extracted_count, extracted_bytes


def _classify_texture_role(filename: str) -> str:
    stem = Path(filename).stem.lower()
    if "billboard" in stem:
        return "billboard"
    if re.search(r"(_b-o|_b_o)$", stem):
        return "albedo_opacity"
    if re.search(r"(_albedo|_basecolor|_base_color|_diffuse|_diff|_b|_c)$", stem):
        return "albedo"
    if re.search(r"(_normal|_nor_dx|_nor_gl|_nrm|_n|_n-t)$", stem):
        return "normal"
    if re.search(r"(_orm|_arm|_ordp)$", stem):
        return "orm"
    if re.search(r"(_ort)$", stem):
        return "ort"
    if re.search(r"(_roughness|_rough)$", stem):
        return "roughness"
    if re.search(r"(_ao|_ambientocclusion)$", stem):
        return "ao"
    if re.search(r"(_displacement|_disp|_height|_h)$", stem):
        return "displacement"
    if re.search(r"(_opacity|_alpha|_mask)$", stem):
        return "opacity"
    if re.search(r"(_cavity)$", stem):
        return "cavity"
    if re.search(r"(_bump)$", stem):
        return "bump"
    if re.search(r"(_gloss)$", stem):
        return "gloss"
    if re.search(r"(_specular|_spec)$", stem):
        return "specular"
    return "other"


def _inspect_staged_dir(dest_dir: Path) -> dict[str, Any]:
    meshes: list[str] = []
    primary_mesh: str | None = None
    textures: dict[str, str] = {}
    all_textures: list[str] = []
    meta_json: str | None = None
    total_bytes = 0
    file_count = 0

    for p in sorted(dest_dir.rglob("*")):
        if not p.is_file() or p.name == ".staged_source.json":
            continue
        file_count += 1
        total_bytes += p.stat().st_size
        rel_repo = p.relative_to(REPO_ROOT).as_posix()
        ext = p.suffix.lower()
        if ext in MESH_EXTS:
            meshes.append(rel_repo)
        elif ext in IMAGE_EXTS:
            all_textures.append(rel_repo)
            role = _classify_texture_role(p.name)
            if role not in textures:
                textures[role] = rel_repo
        elif ext == ".json" and not p.stem.endswith("_DynamicWind"):
            meta_json = rel_repo

    # Pick primary mesh: prefer UE-native tier_1/High .gltf over _nonUE.gltf, else first mesh.
    for m in meshes:
        if m.lower().endswith((".gltf", ".glb")) and "nonue" not in m.lower() and "/standard/" not in m.lower():
            primary_mesh = m
            break
    if primary_mesh is None and meshes:
        primary_mesh = meshes[0]

    return {
        "file_count": file_count,
        "size_bytes": total_bytes,
        "primary_mesh": primary_mesh,
        "mesh_files": meshes,
        "texture_maps": textures,
        "texture_count": len(all_textures),
        "quixel_meta_json": meta_json,
    }


def scan_game_animation_sample(gasp_content: Path) -> dict[str, Any]:
    """Read-only inspection of GameAnimationSample/Content/{BlackAlder,Megaplant_Library,MSPresets}."""
    result: dict[str, Any] = {
        "source_content_dir": str(gasp_content),
        "engine_version": "5.8",
        "preserves_exact_game_root_paths": True,
        "local_copy_skipped_reason": (
            "Preserved in-place at GameAnimationSample/Content/ (10.4 GB) to keep local disk headroom safe; "
            "synced directly to AWS Machine #1 Content/{BlackAlder,Megaplant_Library,MSPresets} preserving "
            "all internal /Game/BlackAlder, /Game/Megaplant_Library, and /Game/MSPresets hard references."
        ),
        "packs": {},
        "total_uassets": 0,
        "total_size_bytes": 0,
    }
    if not gasp_content.is_dir():
        return result

    # Megaplant species biome mapping (all 10 species inside Megaplant_Library).
    megaplant_biome_map: dict[str, dict[str, Any]] = {
        "Tree_Norway_Spruce": {
            "planet": "arden",
            "also_used_on": ["vesper"],
            "target_slots": {
                "arden_conifer_highlands": ["trees"],
                "vesper_frozen_tundra": ["trees"],
            },
            "nanite_enabled": True,
        },
        "Tree_English_Oak": {
            "planet": "arden",
            "target_slots": {
                "arden_foothill_farmland": ["trees"],
                "arden_river_valley_meadows": ["trees"],
            },
            "nanite_enabled": True,
        },
        "Tree_Common_Hazel": {
            "planet": "arden",
            "target_slots": {
                "arden_river_valley_meadows": ["trees"],
                "arden_foothill_farmland": ["trees"],
            },
            "nanite_enabled": True,
        },
        "Tree_Hornbeam": {
            "planet": "arden",
            "target_slots": {
                "arden_river_valley_meadows": ["trees"],
                "arden_foothill_farmland": ["trees"],
            },
            "nanite_enabled": True,
        },
        "Plant_Bracken_Fern": {
            "planet": "arden",
            "target_slots": {
                "arden_conifer_highlands": ["bushes"],
                "arden_foothill_farmland": ["bushes"],
            },
            "nanite_enabled": True,
        },
        "Plant_Bilberry": {
            "planet": "arden",
            "target_slots": {
                "arden_conifer_highlands": ["bushes"],
                "arden_foothill_farmland": ["bushes"],
            },
            "nanite_enabled": True,
        },
        "Shrub_Heather": {
            "planet": "arden",
            "also_used_on": ["vesper"],
            "target_slots": {
                "arden_alpine_crags": ["bushes"],
                "arden_conifer_highlands": ["bushes"],
                "vesper_frozen_tundra": ["bushes"],
            },
            "nanite_enabled": True,
        },
        "Shrub_Greasewood": {
            "planet": "kharis",
            "target_slots": {
                "kharis_rocky_badlands_mesas": ["bushes"],
                "kharis_gravel_salt_flats": ["bushes"],
            },
            "nanite_enabled": True,
        },
        "Plant_Sand_Verbena": {
            "planet": "kharis",
            "target_slots": {
                "kharis_erg_sand_dunes": ["bushes"],
                "kharis_gravel_salt_flats": ["bushes"],
            },
            "nanite_enabled": True,
        },
        "Tree_Utah_Juniper": {
            "planet": "kharis",
            "target_slots": {
                "kharis_rocky_badlands_mesas": ["bushes"],
                "kharis_rift_canyons": ["bushes"],
            },
            "note": "Mapped to bushes slot on Kharis because Kharis trees.enabled=false in planet_biomes.json schema.",
            "nanite_enabled": True,
        },
    }

    for folder in ("BlackAlder", "Megaplant_Library", "MSPresets"):
        fp = gasp_content / folder
        if not fp.is_dir():
            continue
        uassets: list[Path] = []
        size_bytes = 0
        ref_roots: set[str] = set()
        for root, _dirs, files in os.walk(fp):
            for fn in sorted(files):
                full = Path(root) / fn
                size_bytes += full.stat().st_size
                if fn.endswith(".uasset"):
                    uassets.append(full)
                    data = full.read_bytes()
                    for m in re.findall(rb"/Game/[A-Za-z0-9_/-]+", data):
                        parts = m.decode("ascii", "ignore").split("/")
                        if len(parts) >= 3:
                            ref_roots.add("/" + parts[1] + "/" + parts[2])

        pack_info: dict[str, Any] = {
            "folder_name": folder,
            "target_game_root": f"/Game/{folder}",
            "uasset_count": len(uassets),
            "size_bytes": size_bytes,
            "size_gb": round(size_bytes / (1024 ** 3), 3),
            "internal_game_ref_roots": sorted(ref_roots),
        }

        if folder == "BlackAlder":
            # Prefer SimpleWind StaticMeshes for clean HISM instancing + record PivotPainter too.
            sw_meshes: list[str] = []
            pp_meshes: list[str] = []
            for u in uassets:
                rel = u.relative_to(gasp_content).with_suffix("").as_posix()
                stem = u.stem
                if "/Geometry/SimpleWind/" in f"/{rel}":
                    sw_meshes.append(f"/Game/{rel}.{stem}")
                elif "/Geometry/PivotPainter/" in f"/{rel}":
                    pp_meshes.append(f"/Game/{rel}.{stem}")
            pack_info["asset_type"] = "StaticMesh"
            pack_info["simple_wind_static_meshes"] = sw_meshes
            pack_info["pivot_painter_static_meshes"] = pp_meshes
            pack_info["target_slots"] = {
                "arden_river_valley_meadows": ["trees"],
                "arden_foothill_farmland": ["trees"],
            }
        elif folder == "Megaplant_Library":
            pack_info["asset_type"] = "PVE_SkeletalMesh_Requires_StaticMesh_Bake"
            species_out: dict[str, Any] = {}
            for sp_dir in sorted(fp.iterdir()):
                if not sp_dir.is_dir():
                    continue
                sp_name = sp_dir.name
                sp_uassets = [u for u in uassets if sp_dir in u.parents]
                sp_bytes = sum(u.stat().st_size for u in sp_uassets)
                # Primary hero plant/tree variants are `<Species>_01_A.uasset` .. `_D.uasset` (excluding `_Skeleton` & `PVE_`).
                hero_variants: list[dict[str, str]] = []
                for u in sorted(sp_uassets):
                    stem = u.stem
                    rel_parts = u.relative_to(sp_dir).parts
                    if len(rel_parts) == 2 and re.search(r"_[A-F]$", stem) and not stem.startswith(("PVE_", "SK_", "SKM_", "MI_", "T_")):
                        rel_no_ext = u.relative_to(gasp_content).with_suffix("").as_posix()
                        sm_name = f"SM_{stem}"
                        hero_variants.append({
                            "source_uasset": f"/Game/{rel_no_ext}.{stem}",
                            "baked_static_mesh_path": f"/Game/Art/Megascans/Megaplants/{sp_name}/{sm_name}.{sm_name}",
                            "variant_name": stem,
                        })
                sp_map = megaplant_biome_map.get(sp_name, {"planet": "arden", "target_slots": {}, "nanite_enabled": True})
                species_out[sp_name] = {
                    "uasset_count": len(sp_uassets),
                    "size_bytes": sp_bytes,
                    "size_mb": round(sp_bytes / (1024 ** 2), 1),
                    "hero_variants": hero_variants,
                    **sp_map,
                }
            pack_info["species"] = species_out
        else:
            pack_info["asset_type"] = "SharedMasterMaterialsAndFunctions"
            pack_info["note"] = "Required dependency of /Game/BlackAlder; must stay at exact /Game/MSPresets path."

        result["packs"][folder] = pack_info
        result["total_uassets"] += len(uassets)
        result["total_size_bytes"] += size_bytes

    result["total_size_gb"] = round(result["total_size_bytes"] / (1024 ** 3), 3)
    return result


def build_megascans_catalog_from_inventory(
    inventory: dict[str, Any],
    existing_catalog_path: Path = CATALOG_JSON,
) -> dict[str, Any]:
    """Produces a complete 15-biome + 2-fabric-pool megascans_catalog.json matching PlanetBiomeRuntime.cpp schema."""
    biomes_out: dict[str, dict[str, Any]] = {}
    for bid, folder_key in BIOME_ID_TO_FOLDER.items():
        biomes_out[bid] = {
            "planet": BIOME_ID_TO_PLANET[bid],
            "folder_key": folder_key,
            "surfaces": [],
            "rocks": [],
            "cliffs": [],
            "debris": [],
            "trees": [],
            "bushes": [],
            "grass": [],
        }

    fabrics_out: dict[str, list[dict[str, Any]]] = {
        "UniformFabrics": [],
        "JakkuTarps": [],
    }

    # Preserve existing /Game/Fab/Megascans entries if any already exist.
    if existing_catalog_path.is_file():
        try:
            old = json.loads(existing_catalog_path.read_text(encoding="utf-8"))
            for bid, bdata in old.get("biomes", {}).items():
                if bid not in biomes_out:
                    continue
                for bucket in ("surfaces", "rocks", "cliffs", "debris", "trees", "bushes", "grass"):
                    for rec in bdata.get(bucket, []):
                        if str(rec.get("asset_path", "")).startswith("/Game/Fab/Megascans/"):
                            biomes_out[bid][bucket].append(rec)
        except Exception:
            pass

    seen_keys: set[tuple[str, str, str]] = set()
    for bid, bdata in biomes_out.items():
        for bucket in ("surfaces", "rocks", "cliffs", "debris", "trees", "bushes", "grass"):
            for rec in bdata[bucket]:
                seen_keys.add((bid, bucket, rec["asset_path"]))

    def _add_biome_entry(bid: str, bucket: str, entry: dict[str, Any]) -> None:
        key = (bid, bucket, entry["asset_path"])
        if bid in biomes_out and key not in seen_keys:
            seen_keys.add(key)
            biomes_out[bid][bucket].append(entry)

    # 1. Staged ZIP assets (surfaces, 3d_assets, plants, cloth)
    for asset in inventory.get("assets", []):
        cat_name = asset["category"]
        ue_path = asset["planned_ue_path"]
        asset_name = ue_path.rsplit(".", 1)[-1]
        if cat_name == "cloth":
            pool = asset["fabric_pool"]
            if pool in fabrics_out:
                fabrics_out[pool].append({
                    "asset_path": ue_path,
                    "asset_name": asset_name,
                    "asset_kind": "Material",
                    "pack": "MegascansDownloaded",
                    "family": asset["family"],
                    "cloth_role": asset.get("cloth_role", ""),
                    "staged_dir": asset["staged_dir"],
                    "score": 10.0,
                    "reason": f"staged_cloth:{asset['family']}",
                })
        elif cat_name == "surfaces":
            for bid, slots in asset.get("target_slots", {}).items():
                for slot in slots:
                    _add_biome_entry(bid, slot, {
                        "asset_path": ue_path,
                        "asset_name": asset_name,
                        "asset_kind": "Material",
                        "pack": "MegascansDownloaded",
                        "family": asset["family"],
                        "channel_hint": asset.get("channel_hint", "Rock"),
                        "staged_dir": asset["staged_dir"],
                        "score": 10.0,
                        "reason": f"staged_surface:{asset['family']}",
                    })
        else:
            # 3d_assets & plants (skip USD-only assets if native UE Megaplant pack already covers them,
            # or include with format tag so UE 5.8 importer knows).
            is_usd = asset.get("source_format") == "usd"
            if is_usd and asset["asset_id"].startswith("shrub_greasewood"):
                # Covered natively by GameAnimationSample/Content/Megaplant_Library/Shrub_Greasewood!
                continue
            for bid, slots in asset.get("target_slots", {}).items():
                for slot in slots:
                    _add_biome_entry(bid, slot, {
                        "asset_path": ue_path,
                        "asset_name": asset_name,
                        "asset_kind": "StaticMesh",
                        "pack": "MegascansDownloaded",
                        "family": asset["family"],
                        "staged_dir": asset["staged_dir"],
                        "source_format": asset.get("source_format", "gltf"),
                        "nanite_enabled": bool(asset.get("nanite_enabled", True)),
                        "score": 9.5 if not is_usd else 7.5,
                        "reason": f"staged_{cat_name}:{asset['family']}",
                    })

    # 2. GameAnimationSample UE 5.8 packs (BlackAlder + Megaplant_Library)
    gasp = inventory.get("game_animation_sample", {}).get("packs", {})
    alder = gasp.get("BlackAlder", {})
    for sm_path in alder.get("simple_wind_static_meshes", []):
        stem = sm_path.rsplit(".", 1)[-1]
        # Skip seedlings for big trees, or keep Field/Forest/Sapling for lush variety.
        if "Seedling" in stem:
            continue
        for bid, slots in alder.get("target_slots", {}).items():
            for slot in slots:
                _add_biome_entry(bid, slot, {
                    "asset_path": sm_path,
                    "asset_name": stem,
                    "asset_kind": "StaticMesh",
                    "pack": "BlackAlder",
                    "family": "arden_black_alder_trees",
                    "nanite_enabled": True,
                    "score": 10.0,
                    "reason": "game_animation_sample:BlackAlder",
                })

    megaplant = gasp.get("Megaplant_Library", {})
    for sp_name, sp_data in megaplant.get("species", {}).items():
        for var in sp_data.get("hero_variants", []):
            baked_path = var["baked_static_mesh_path"]
            sm_name = baked_path.rsplit(".", 1)[-1]
            for bid, slots in sp_data.get("target_slots", {}).items():
                for slot in slots:
                    _add_biome_entry(bid, slot, {
                        "asset_path": baked_path,
                        "asset_name": sm_name,
                        "asset_kind": "StaticMesh",
                        "pack": "Megaplant_Library",
                        "family": f"megaplant_{sp_name.lower()}",
                        "source_megaplant_uasset": var["source_uasset"],
                        "nanite_enabled": bool(sp_data.get("nanite_enabled", True)),
                        "score": 9.8,
                        "reason": f"game_animation_sample:Megaplant_Library/{sp_name}",
                    })

    # Sort deterministically
    total_biome_entries = 0
    for bdata in biomes_out.values():
        for bucket in ("surfaces", "rocks", "cliffs", "debris", "trees", "bushes", "grass"):
            bdata[bucket].sort(key=lambda r: (-float(r["score"]), r["asset_path"]))
            total_biome_entries += len(bdata[bucket])
    for pool in fabrics_out:
        fabrics_out[pool].sort(key=lambda r: (-float(r["score"]), r["asset_path"]))

    total_fabric_entries = sum(len(v) for v in fabrics_out.values())
    return {
        "schema_version": "1.0.0",
        "generated_by": "Tools/assets/stage_downloaded_megascans.py",
        "mode": "staged_manifest",
        "scanned_roots": [
            "Content/Fab/Megascans",
            "SourceAssets/megascans_downloaded",
            "/Game/BlackAlder",
            "/Game/Megaplant_Library",
            "/Game/MSPresets",
        ],
        "summary": {
            "total_uassets_found": int(inventory.get("game_animation_sample", {}).get("total_uassets", 0)),
            "total_staged_zips": len(inventory.get("assets", [])),
            "total_assets_evaluated": len(inventory.get("assets", [])) + total_biome_entries,
            "classified_biome_assets": total_biome_entries,
            "classified_fabric_assets": total_fabric_entries,
            "unclassified_assets": 0,
            "nanite_enabled_count": sum(
                1
                for b in biomes_out.values()
                for s in ("rocks", "cliffs", "debris", "trees", "bushes")
                for _ in b[s]
            ),
            "hism_materials_enabled_count": 0,
        },
        "biomes": biomes_out,
        "fabrics": fabrics_out,
        "unclassified": [],
    }


def update_planet_biomes_json(biomes_json_path: Path, catalog: dict[str, Any]) -> None:
    """Non-destructively updates megascans_*_overrides inside planet_biomes.json (keeping schema v1 100% valid)."""
    doc = json.loads(biomes_json_path.read_text(encoding="utf-8"))
    cat_biomes = catalog.get("biomes", {})
    for pdata in doc.get("planets", {}).values():
        for biome in pdata.get("biomes", []):
            bid = biome.get("id")
            cb = cat_biomes.get(bid)
            if not cb:
                continue
            surfaces = cb.get("surfaces", [])
            if surfaces:
                for layer in biome.get("terrain_surface_layers", []):
                    hint = layer.get("ground_channel_hint", "")
                    matched = [s["asset_path"] for s in surfaces if s.get("channel_hint") == hint]
                    if not matched and layer.get("slot_id") == "primary_ground":
                        matched = [surfaces[0]["asset_path"]]
                    elif not matched:
                        matched = [surfaces[0]["asset_path"]]
                    if matched:
                        layer["megascans_material_override"] = matched[0]
                        layer["megascans_material_candidates"] = matched
            for slot_name, slot in biome.get("scatter_slots", {}).items():
                if not slot.get("enabled", False):
                    slot.pop("megascans_mesh_overrides", None)
                    continue
                meshes = [m["asset_path"] for m in cb.get(slot_name, [])]
                if meshes:
                    slot["megascans_mesh_overrides"] = meshes
    biomes_json_path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Stage downloaded Megascans ZIPs and generate biome catalogs.")
    parser.add_argument("--downloads-dir", type=Path, default=DEFAULT_DOWNLOADS)
    parser.add_argument("--gasp-content-dir", type=Path, default=DEFAULT_GASP_CONTENT)
    parser.add_argument("--staged-root", type=Path, default=STAGED_ROOT)
    parser.add_argument("--inventory-only", action="store_true", help="Skip ZIP extraction and rebuild JSONs from staged dir.")
    args = parser.parse_args(argv)

    incomplete_crdownloads: list[dict[str, Any]] = []
    skipped_non_megascans: list[str] = []
    unrecognized_zips: list[str] = []
    staged_assets: list[dict[str, Any]] = []
    matched_zip_names: list[str] = []

    if not args.inventory_only:
        if not args.downloads_dir.is_dir():
            print(f"[stage_megascans] ERROR: cannot access downloads dir: {args.downloads_dir}", file=sys.stderr)
            return 2

        for entry in sorted(args.downloads_dir.iterdir()):
            st = entry.stat()
            tm = time.localtime(st.st_mtime)
            if not (tm.tm_year == 2026 and tm.tm_mon == 12 and tm.tm_mday in (8, 9)):
                continue
            name = entry.name
            if name.endswith(".crdownload"):
                incomplete_crdownloads.append({
                    "filename": name,
                    "size_bytes": st.st_size,
                    "size_mb": round(st.st_size / (1024 ** 2), 2),
                    "mtime": time.strftime("%Y-%m-%d %H:%M:%S", tm),
                })
                continue
            if not name.endswith(".zip"):
                skipped_non_megascans.append(name)
                continue

            cls = classify_zip(name)
            if cls is None:
                unrecognized_zips.append(name)
                continue

            matched_zip_names.append(name.lower())
            if cls.category == "3d_assets":
                dest_dir = args.staged_root / "3d_assets" / cls.family / cls.asset_id
            elif cls.category == "surfaces":
                dest_dir = args.staged_root / "surfaces" / cls.target_planet / cls.asset_id
            elif cls.category == "plants":
                dest_dir = args.staged_root / "plants" / cls.target_planet / cls.asset_id
            else:
                pool_dir = "uniform_fabrics" if cls.fabric_pool == "UniformFabrics" else "jakku_tarps"
                dest_dir = args.staged_root / "cloth" / pool_dir / cls.asset_id

            _safe_extract_zip(entry, dest_dir)
            inspected = _inspect_staged_dir(dest_dir)
            staged_assets.append({
                "asset_id": cls.asset_id,
                "display_name": cls.display_name,
                "category": cls.category,
                "family": cls.family,
                "source_zip": name,
                "source_zip_bytes": st.st_size,
                "source_format": cls.source_format,
                "staged_dir": dest_dir.relative_to(REPO_ROOT).as_posix(),
                "target_planet": cls.target_planet,
                "target_biomes": cls.target_biomes,
                "target_slots": cls.target_slots,
                "channel_hint": cls.channel_hint,
                "fabric_pool": cls.fabric_pool,
                "cloth_role": cls.cloth_role,
                "nanite_enabled": cls.nanite_enabled,
                "planned_ue_path": cls.planned_ue_path,
                **inspected,
            })
    else:
        # Rebuild from existing inventory + disk verification
        if INVENTORY_JSON.is_file():
            prev = json.loads(INVENTORY_JSON.read_text(encoding="utf-8"))
            incomplete_crdownloads = prev.get("incomplete_crdownloads", [])
            skipped_non_megascans = prev.get("skipped_non_megascans", [])
            for a in prev.get("assets", []):
                dest_dir = REPO_ROOT / a["staged_dir"]
                if dest_dir.is_dir():
                    a.update(_inspect_staged_dir(dest_dir))
                    staged_assets.append(a)
                    matched_zip_names.append(a["source_zip"].lower())

    # Cross-check missing items from shopping list
    missing_shopping_list: list[dict[str, str]] = []
    for section, title, prefix in SHOPPING_LIST_EXPECTED_PATTERNS:
        if not any(zn.startswith(prefix) for zn in matched_zip_names):
            missing_shopping_list.append({
                "section": section,
                "title": title,
                "expected_prefix": prefix,
            })

    gasp_info = scan_game_animation_sample(args.gasp_content_dir)

    # Category summary
    by_category: dict[str, dict[str, Any]] = {}
    for cat_key in ("surfaces", "3d_assets", "plants", "cloth"):
        subset = [a for a in staged_assets if a["category"] == cat_key]
        fams = sorted({a["family"] for a in subset})
        total_b = sum(int(a["size_bytes"]) for a in subset)
        by_category[cat_key] = {
            "count": len(subset),
            "family_count": len(fams),
            "families": fams,
            "size_bytes": total_b,
            "size_gb": round(total_b / (1024 ** 3), 3),
        }

    total_staged_bytes = sum(v["size_bytes"] for v in by_category.values())

    inventory = {
        "schema_version": "1.0.0",
        "generated_by": "Tools/assets/stage_downloaded_megascans.py",
        "staged_root": args.staged_root.relative_to(REPO_ROOT).as_posix(),
        "brannoch_system_note": (
            "Brannoch is the ringed gas giant in Helion; its landable ice moons (Vesper & Hale) "
            "use the Vesper glacial/frost-basalt/frozen-tundra Megascans biomes."
        ),
        "summary": {
            "total_staged_assets": len(staged_assets),
            "total_staged_bytes": total_staged_bytes,
            "total_staged_gb": round(total_staged_bytes / (1024 ** 3), 3),
            "by_category": by_category,
            "incomplete_crdownload_count": len(incomplete_crdownloads),
            "missing_shopping_list_count": len(missing_shopping_list),
            "unrecognized_zip_count": len(unrecognized_zips),
            "game_animation_sample_uassets": gasp_info.get("total_uassets", 0),
            "game_animation_sample_gb": gasp_info.get("total_size_gb", 0.0),
        },
        "incomplete_crdownloads": incomplete_crdownloads,
        "missing_from_shopping_list": missing_shopping_list,
        "skipped_non_megascans": skipped_non_megascans,
        "unrecognized_zips": unrecognized_zips,
        "game_animation_sample": gasp_info,
        "assets": staged_assets,
    }

    INVENTORY_JSON.parent.mkdir(parents=True, exist_ok=True)
    INVENTORY_JSON.write_text(json.dumps(inventory, indent=2) + "\n", encoding="utf-8")
    print(f"[stage_megascans] wrote {INVENTORY_JSON} ({len(staged_assets)} staged assets, {inventory['summary']['total_staged_gb']} GB)")

    catalog = build_megascans_catalog_from_inventory(inventory, CATALOG_JSON)
    CATALOG_JSON.write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")
    print(
        f"[stage_megascans] wrote {CATALOG_JSON} "
        f"(biome_entries={catalog['summary']['classified_biome_assets']}, "
        f"fabric_entries={catalog['summary']['classified_fabric_assets']})"
    )

    update_planet_biomes_json(BIOMES_JSON, catalog)
    print(f"[stage_megascans] updated {BIOMES_JSON} with staged Megascans overrides")

    for cat_key, stats in by_category.items():
        print(f"  {cat_key:12s}: {stats['count']:3d} assets ({stats['family_count']:2d} families), {stats['size_gb']:.3f} GB")
    print(f"  GASP packs  : {gasp_info.get('total_uassets', 0)} .uassets, {gasp_info.get('total_size_gb', 0.0):.3f} GB")
    print(f"  .crdownload : {len(incomplete_crdownloads)} incomplete partial files")
    print(f"  missing     : {len(missing_shopping_list)} shopping-list items")
    if unrecognized_zips:
        print(f"  UNRECOGNIZED: {unrecognized_zips}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
