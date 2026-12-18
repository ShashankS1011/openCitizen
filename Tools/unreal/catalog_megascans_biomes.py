#!/usr/bin/env python3
"""Zero-Rename Megascans & Fab Pack Auto-Cataloger for SpaceGame's 15-Biome Planet Runtime.

`Tools/unreal/catalog_megascans_biomes.py`

Scans `Content/Megascans/`, `Content/Fab/Megascans/`, and Fab/Epic mega-pack folders under
`Content/` (`ElectricDreams`, `ValleyOfTheAncient`, `RuralAustralia`, `MedievalGameEnvironment`,
`MilitaryTrench`, `TwinmotionMaterials`, `LanzaroteRocks`, `EuropeanBlackAlder`, `SpruceForest`,
etc.), automatically classifying `.uasset` Materials/MaterialInstances and StaticMeshes into:
  - All 15 hero planet biomes across Arden (5), Kharis (4), Vesper (3), Cinder (3), split into
    `surfaces`, `rocks`, `cliffs`, `debris`, `trees`, `bushes`, and `grass`.
  - Character/prop fabric material pools: `UniformFabrics` and `JakkuTarps`.

Zero manual renaming required from the user: classification reads both folder hierarchy (including
Quixel Fab descriptive folder names wrapping hashed `SM_<hash>.uasset` meshes!) and filename tokens,
enforcing strict planet and ecological isolation (zero Arden mossy boulders/trees on Kharis or
Cinder; zero Kharis desert sandstone/dunes on Arden or Vesper).

Modes:
  1. Pure Python local scan (no Unreal required):
       python3 Tools/unreal/catalog_megascans_biomes.py --dry-run
       python3 Tools/unreal/catalog_megascans_biomes.py --dry-run --write-catalog
  2. Unreal Editor mode (runs inside UnrealEditor-Cmd Python):
       - Enables Nanite on rocks/cliffs/debris/trees/bushes (keeps grass non-Nanite per schema).
       - Enables MATUSAGE_INSTANCED_STATIC_MESHES on referenced materials for HISM scatter.
       - Writes `Content/Data/Planets/megascans_catalog.json`.
       - Optionally updates `planet_biomes.json` overrides via `--update-biomes-json`.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONTENT_DIR = REPO_ROOT / "Content"
DEFAULT_BIOMES_JSON = DEFAULT_CONTENT_DIR / "Data" / "Planets" / "planet_biomes.json"
DEFAULT_CATALOG_JSON = DEFAULT_CONTENT_DIR / "Data" / "Planets" / "megascans_catalog.json"

SCATTER_SLOTS: tuple[str, ...] = ("rocks", "cliffs", "debris", "trees", "bushes", "grass")
ALL_BIOME_BUCKETS: tuple[str, ...] = ("surfaces",) + SCATTER_SLOTS
FABRIC_BUCKETS: tuple[str, ...] = ("UniformFabrics", "JakkuTarps")

# Canonical 15 biomes + PascalCase drop-folder aliases (mirrors PlanetBiomes.cpp).
BIOME_FOLDER_TO_ID: dict[str, str] = {
    "arden_coniferhighlands": "arden_conifer_highlands",
    "arden_rivermeadows": "arden_river_valley_meadows",
    "arden_alpinecrags": "arden_alpine_crags",
    "arden_foothillfarmland": "arden_foothill_farmland",
    "arden_coastalmarsh": "arden_coastal_marsh",
    "kharis_ergdunes": "kharis_erg_sand_dunes",
    "kharis_badlandsmesas": "kharis_rocky_badlands_mesas",
    "kharis_riftcanyons": "kharis_rift_canyons",
    "kharis_gravelsaltflats": "kharis_gravel_salt_flats",
    "vesper_glacierice": "vesper_glacier_ice_plains",
    "vesper_frostbasalt": "vesper_frost_basalt_ridges",
    "vesper_frozentundra": "vesper_frozen_tundra",
    "cinder_obsidianlava": "cinder_obsidian_lava_fields",
    "cinder_blackashflats": "cinder_black_ash_flats",
    "cinder_sulfurcanyons": "cinder_sulfurous_fissure_canyons",
}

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

BIOME_ID_TO_PLANET: dict[str, str] = {
    bid: bid.split("_", 1)[0] for bid in BIOME_ID_TO_FOLDER
}

PLANET_TO_BIOMES: dict[str, tuple[str, ...]] = {
    "arden": (
        "arden_conifer_highlands",
        "arden_river_valley_meadows",
        "arden_alpine_crags",
        "arden_foothill_farmland",
        "arden_coastal_marsh",
    ),
    "kharis": (
        "kharis_erg_sand_dunes",
        "kharis_rocky_badlands_mesas",
        "kharis_rift_canyons",
        "kharis_gravel_salt_flats",
    ),
    "vesper": (
        "vesper_glacier_ice_plains",
        "vesper_frost_basalt_ridges",
        "vesper_frozen_tundra",
    ),
    "cinder": (
        "cinder_obsidian_lava_fields",
        "cinder_black_ash_flats",
        "cinder_sulfurous_fissure_canyons",
    ),
}

# Known Fab / Epic Free Core Mega-Packs & their strict ecological domain scopes.
# Setting allowed_biomes prevents a pack's generic filenames (e.g. SM_Rock_01) from ever
# leaking into an incompatible planet!
KNOWN_PACK_RULES: dict[str, dict[str, Any]] = {
    "electricdreams": {
        "pack_label": "ElectricDreams",
        "allowed_planets": ("arden",),
        "default_biome": "arden_conifer_highlands",
        "allow_fabrics": False,
    },
    "electricdreamsenv": {
        "pack_label": "ElectricDreams",
        "allowed_planets": ("arden",),
        "default_biome": "arden_conifer_highlands",
        "allow_fabrics": False,
    },
    "valleyoftheancient": {
        "pack_label": "ValleyOfTheAncient",
        "allowed_planets": ("kharis", "cinder"),
        "default_biome": "kharis_rocky_badlands_mesas",
        "allow_fabrics": False,
    },
    "ancientgame": {
        "pack_label": "ValleyOfTheAncient",
        "allowed_planets": ("kharis", "cinder"),
        "default_biome": "kharis_rocky_badlands_mesas",
        "allow_fabrics": False,
    },
    "ruralaustralia": {
        "pack_label": "RuralAustralia",
        "allowed_planets": ("arden", "kharis"),
        "default_biome": "arden_foothill_farmland",
        "allow_fabrics": False,
    },
    "medievalgameenvironment": {
        "pack_label": "MedievalGameEnvironment",
        "allowed_planets": ("arden",),
        "default_biome": "arden_river_valley_meadows",
        "allow_fabrics": True,
    },
    "militarytrench": {
        "pack_label": "MilitaryTrench",
        "allowed_planets": ("arden",),
        "default_biome": "arden_foothill_farmland",
        "allow_fabrics": True,
    },
    "twinmotionmaterials": {
        "pack_label": "TwinmotionMaterials",
        "allowed_planets": ("arden", "kharis", "vesper", "cinder"),
        "default_biome": None,
        "allow_fabrics": True,
    },
    "twinmotion": {
        "pack_label": "TwinmotionMaterials",
        "allowed_planets": ("arden", "kharis", "vesper", "cinder"),
        "default_biome": None,
        "allow_fabrics": True,
    },
    "lanzaroterocks": {
        "pack_label": "LanzaroteRocks",
        "allowed_planets": ("cinder",),
        "default_biome": "cinder_obsidian_lava_fields",
        "allow_fabrics": False,
    },
    "lanzarote": {
        "pack_label": "LanzaroteRocks",
        "allowed_planets": ("cinder",),
        "default_biome": "cinder_obsidian_lava_fields",
        "allow_fabrics": False,
    },
    "europeanblackalder": {
        "pack_label": "EuropeanBlackAlder",
        "allowed_planets": ("arden",),
        "default_biome": "arden_river_valley_meadows",
        "allow_fabrics": False,
    },
    "spruceforest": {
        "pack_label": "SpruceForest",
        "allowed_planets": ("arden", "vesper"),
        "default_biome": "arden_conifer_highlands",
        "allow_fabrics": False,
    },
    "norwayspruce": {
        "pack_label": "SpruceForest",
        "allowed_planets": ("arden", "vesper"),
        "default_biome": "arden_conifer_highlands",
        "allow_fabrics": False,
    },
    "europeanblackpine": {
        "pack_label": "SpruceForest",
        "allowed_planets": ("arden", "vesper"),
        "default_biome": "arden_conifer_highlands",
        "allow_fabrics": False,
    },
    "nordiccoast": {
        "pack_label": "NordicCoast",
        "allowed_planets": ("arden",),
        "default_biome": "arden_coastal_marsh",
        "allow_fabrics": False,
    },
    "icelandiclava": {
        "pack_label": "IcelandicLava",
        "allowed_planets": ("cinder", "vesper"),
        "default_biome": "cinder_obsidian_lava_fields",
        "allow_fabrics": False,
    },
    "snowymountain": {
        "pack_label": "SnowyMountain",
        "allowed_planets": ("vesper", "arden"),
        "default_biome": "vesper_glacier_ice_plains",
        "allow_fabrics": False,
    },
}

# Non-scatter / helper asset prefixes and directory tokens to skip cleanly.
SKIP_NAME_PREFIXES: tuple[str, ...] = (
    "t_", "tx_", "tex_", "mf_", "mpc_", "bp_", "sk_", "a_", "anim_", "am_",
    "ns_", "niagara_", "s_", "sc_", "sfx_", "sw_", "w_", "wbp_", "dt_", "da_",
    "l_", "lvl_", "map_", "phy_", "pa_", "rig_", "ik_", "cr_", "abp_",
)
SKIP_PATH_SEGMENTS: set[str] = {
    "textures", "texture", "materialfunctions", "materialparametercollection",
    "blueprints", "maps", "levels", "demos", "demo", "overview", "showcase",
    "audio", "sounds", "fx", "vfx", "niagara", "animations", "ui", "widgets",
    "characters", "skeletalmeshes", "collisions", "billboards", "impostors",
}

# Fabric classification tokens.
JAKKU_TARP_TOKENS: tuple[str, ...] = (
    "tarp", "tarpaulin", "canvas", "burlap", "hessian", "sackcloth", "sandbag",
    "tent", "awning", "sailcloth", "sunshade", "rag", "scavenger_cloth", "jakku",
    "parachute", "dropcloth", "cloth_drape", "cloth_canopy",
)
UNIFORM_FABRIC_TOKENS: tuple[str, ...] = (
    "wool", "cotton", "denim", "leather", "suede", "nylon", "kevlar", "linen",
    "silk", "twill", "gabardine", "felt", "velvet", "uniform", "fabric", "cloth",
    "suiting", "webbing", "cordura", "ripstop", "textile", "fleece", "neoprene",
    "goretex", "tweed", "flannel", "jerkin", "jacket_cloth",
)

# Slot keyword tables (checked against normalized tokens and compound substrings).
SLOT_KEYWORDS: dict[str, tuple[str, ...]] = {
    "cliffs": (
        "cliff", "outcrop", "butte", "canyon_wall", "rock_wall", "pillar", "ledge",
        "headland", "column", "crevasse_wall", "gorge_wall", "caldera_wall",
        "rock_assembly", "cliff_assembly", "escarpment", "strata_wall", "bluff",
    ),
    "trees": (
        "tree", "pine", "spruce", "fir", "alder", "birch", "aspen", "oak", "beech",
        "willow", "conifer", "sapling", "eucalyptus", "gum_tree", "hawthorn", "cypress",
        "cedar", "larch", "poplar",
    ),
    "grass": (
        "grass", "marram", "clover", "turf", "tuft", "lawn", "meadow_grass",
        "tall_grass", "short_grass", "pasture_grass", "dry_grass", "forest_grass",
        "tundra_sedge", "marsh_grass", "dune_grass", "salt_grass",
    ),
    "debris": (
        "debris", "scree", "talus", "rubble", "pebble", "gravel", "log", "trunk",
        "stump", "branch", "twig", "driftwood", "deadwood", "slag", "shard",
        "rockslide", "salt_crust", "pebble_scatter", "wood_debris", "fallen_log",
        "root", "bark_piece", "ground_swamp", "forest_ground", "ground_patch",
    ),
    "bushes": (
        "bush", "shrub", "fern", "bracken", "scrub", "heather", "wildflower",
        "flower", "reed", "cattail", "sedge", "bramble", "gorse", "creosote",
        "sagebrush", "thorn", "thornbush", "agave", "saltbush", "tumbleweed",
        "bilberry", "plant", "weed", "dead_bush", "moss_clump", "lichen_tuft",
        "understory", "hedge", "hedgerow", "cactus", "succulent",
    ),
    "rocks": (
        "rock", "boulder", "stone", "crag", "cobble", "slab", "monolith",
        "basalt", "sandstone", "granite", "limestone", "scoria", "pumice",
        "lava_rock", "obsidian", "ice_block", "ice_chunk", "ice_ridge", "formation",
    ),
}

# Surface-only ground tokens so standalone terrain surface materials classify accurately.
SURFACE_CHANNEL_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Snow": ("snow", "snowdrift", "glacier", "ice_sheet", "blue_ice", "cracked_ice"),
    "Forest": ("pine_needle", "forest_floor", "forest_ground", "mossy_soil", "conifer_floor", "needle", "woodland_floor"),
    "Grass": ("meadow", "clover", "wild_grass", "lush_grass", "tundra", "permafrost", "lichen", "moss"),
    "Sand": ("sand", "dune", "shingle", "beach", "pebble", "wadi", "volcanic_ash", "black_sand", "cinder_gravel"),
    "Bare": ("dirt", "mud", "soil", "clay", "playa", "salt_flat", "hardpack", "pumice", "scoria", "slate", "scree"),
    "Dry": ("pasture", "patchy_grass", "dry_meadow", "scrub_grass", "gravel", "alluvial", "stony_desert", "badlands_dirt"),
    "Rock": ("rock", "granite", "sandstone", "basalt", "cliff", "lava", "pahoehoe", "obsidian", "sulfur", "canyon", "mesa"),
}

# Hard planet ecological isolation sets:
# Any asset matching a planet's forbidden tokens is STRICTLY BLOCKED from entering that planet!
PLANET_FORBIDDEN_TOKENS: dict[str, tuple[str, ...]] = {
    "kharis": (
        "moss", "mossy", "fern", "bracken", "pine", "spruce", "fir", "alder", "birch",
        "oak", "beech", "willow", "aspen", "clover", "meadow", "forest_floor", "lush",
        "swamp", "marsh", "glacier", "snow", "frost", "permafrost", "arctic", "tundra",
        "ice_block", "ice_wall", "ice_sheet", "lava", "obsidian", "pahoehoe", "scoria",
        "volcanic", "sulfur", "magma", "lanzarote",
    ),
    "cinder": (
        "moss", "mossy", "fern", "bracken", "pine", "spruce", "fir", "alder", "birch",
        "oak", "beech", "willow", "aspen", "clover", "meadow", "grass", "wildflower",
        "forest_floor", "lush", "swamp", "marsh", "glacier", "snow", "frost", "arctic",
        "tundra", "ice_block", "ice_wall", "sandstone", "red_rock", "mesa", "dune",
        "creosote", "sagebrush", "agave", "playa", "salt_flat", "desert",
    ),
    "arden": (
        "sandstone", "red_rock", "navajo", "mesa", "butte", "badlands", "erg", "barchan",
        "creosote", "sagebrush", "agave", "cactus", "saltbush", "tumbleweed", "playa",
        "salt_flat", "wadi", "desert", "lava", "obsidian", "pahoehoe", "scoria", "pumice",
        "volcanic", "sulfur", "magma", "caldera", "lanzarote", "glacier", "permafrost",
        "ice_wall", "ice_sheet", "ice_block", "crevasse", "winter_spruce", "snow_pine",
        "frozen_conifer", "snowy_spruce", "snowy_pine", "stunted_pine",
    ),
    "vesper": (
        "sandstone", "red_rock", "navajo", "mesa", "butte", "badlands", "erg", "barchan",
        "creosote", "sagebrush", "agave", "cactus", "saltbush", "tumbleweed", "playa",
        "salt_flat", "wadi", "desert", "lava", "obsidian", "pahoehoe", "scoria", "sulfur",
        "magma", "caldera", "lanzarote", "swamp", "marsh", "palm", "tropical", "clover",
        "pasture", "farmland", "hedgerow", "oak", "alder", "beech",
    ),
}

# Positive planet affinity tokens to boost accurate routing when no explicit folder/pack lock exists.
PLANET_AFFINITY_TOKENS: dict[str, tuple[str, ...]] = {
    "arden": (
        "arden", "moss", "mossy", "fern", "bracken", "granite", "nordic", "forest",
        "woodland", "meadow", "clover", "river", "birch", "alder", "aspen", "oak",
        "beech", "willow", "pine", "spruce", "alpine", "coastal", "sea_cliff",
        "driftwood", "marram", "marsh", "swamp", "pasture", "farmland", "hedgerow",
        "bramble", "field_stone", "muddy_dirt", "dirt_track", "temperate", "european",
    ),
    "kharis": (
        "kharis", "desert", "sandstone", "red_rock", "mesa", "butte", "badlands",
        "canyon", "slot_canyon", "gorge", "wadi", "dune", "rippled_sand", "erg",
        "playa", "salt_flat", "hardpack", "alkali", "alluvial", "arid", "creosote",
        "sagebrush", "agave", "thornbush", "saltbush", "tumbleweed", "ochre", "terracotta",
    ),
    "vesper": (
        "vesper", "glacier", "glacial", "ice", "blue_ice", "snow", "snowy", "snowdrift",
        "frost", "frozen", "arctic", "subarctic", "winter", "tundra", "permafrost",
        "lichen", "icelandic", "moraine", "crevasse", "rime", "stunted_pine",
    ),
    "cinder": (
        "cinder", "volcanic", "lava", "obsidian", "pahoehoe", "basalt", "scoria",
        "pumice", "ash", "black_sand", "slag", "sulfur", "geothermal", "fissure",
        "caldera", "charred", "burnt", "lanzarote", "magma",
    ),
}

# Biome-specific extra keywords (in addition to planet_biomes.json auto_match_keywords).
EXTRA_BIOME_KEYWORDS: dict[str, tuple[str, ...]] = {
    "arden_conifer_highlands": (
        "conifer", "pine", "spruce", "fir", "nordic", "woodland", "forest", "moss",
        "mossy", "fern", "bracken", "log", "stump", "needle", "electricdreams",
    ),
    "arden_river_valley_meadows": (
        "meadow", "river", "stream", "bank", "cobble", "pebble", "alder", "birch",
        "aspen", "willow", "beech", "wildflower", "flower", "reed", "cattail",
        "sedge", "clover", "lush", "tall_grass", "medieval",
    ),
    "arden_alpine_crags": (
        "alpine", "mountain", "peak", "crag", "granite_cliff", "cliff_wall", "scree",
        "talus", "shale", "jagged_granite", "heather", "juniper", "stratified",
    ),
    "arden_foothill_farmland": (
        "foothill", "farmland", "pasture", "field", "rural", "australia", "dirt",
        "mud", "trench", "track", "farm", "hedgerow", "bramble", "gorse", "dry_grass",
        "short_grass", "eucalyptus", "gum", "hawthorn", "limestone", "oak",
    ),
    "arden_coastal_marsh": (
        "coastal", "coast", "sea", "beach", "shingle", "tide", "headland", "driftwood",
        "marram", "marsh", "swamp", "wet_basalt", "salt_grass", "bleached_log",
    ),
    "kharis_erg_sand_dunes": (
        "dune", "erg", "rippled_sand", "desert_sand", "wind_sand", "fine_sand",
        "packed_sand", "wind_rock", "eroded_sandstone", "barchan",
    ),
    "kharis_rocky_badlands_mesas": (
        "mesa", "butte", "badlands", "red_sandstone", "layered_sandstone", "terracotta",
        "sandstone_boulder", "red_rock", "sandstone_cliff", "creosote", "sagebrush",
        "agave", "sandstone_scree", "desert_grass", "parched",
    ),
    "kharis_rift_canyons": (
        "canyon", "rift", "gorge", "slot", "wadi", "navajo", "striated", "pillar",
        "rockslide", "canyon_boulder", "canyon_cliff", "canyon_wall", "dry_riverbed",
    ),
    "kharis_gravel_salt_flats": (
        "salt", "playa", "hardpack", "cracked_mud", "dry_clay", "alluvial", "gravel",
        "stony_desert", "alkali", "thornbush", "saltbush", "tumbleweed", "pebble_cluster",
    ),
    "vesper_glacier_ice_plains": (
        "glacier", "glacial", "ice", "blue_ice", "cracked_ice", "ice_sheet", "ice_block",
        "ice_wall", "ice_ridge", "ice_shard", "crevasse", "snowdrift", "packed_snow",
        "arctic_snow", "moraine", "snow_clump",
    ),
    "vesper_frost_basalt_ridges": (
        "frost_basalt", "snowy_basalt", "frost_rock", "snowy_rock", "snowy_cliff",
        "arctic_cliff", "basalt_peak", "icelandic_cliff", "icelandic_boulder",
        "arctic_slate", "frost_scree", "shattered_basalt", "ridge",
    ),
    "vesper_frozen_tundra": (
        "tundra", "permafrost", "lichen", "frozen_moss", "snow_pine", "winter_spruce",
        "frozen_conifer", "stunted_pine", "arctic_heather", "frozen_scrub", "frost_grass",
        "tundra_shrub", "tundra_boulder", "frost_stone", "winter",
    ),
    "cinder_obsidian_lava_fields": (
        "obsidian", "lava", "pahoehoe", "cooled_lava", "volcanic_basalt", "basalt_column",
        "basalt_rock", "volcanic_boulder", "lava_rubble", "volcanic_slag", "lanzarote",
    ),
    "cinder_black_ash_flats": (
        "ash", "black_sand", "volcanic_ash", "cinder_gravel", "pumice", "scoria",
        "burnt", "charred", "dead_stump", "ash_rubble", "cinder_pebbles",
    ),
    "cinder_sulfurous_fissure_canyons": (
        "sulfur", "geothermal", "fissure", "caldera", "rift_cliff", "obsidian_cliff",
        "volcanic_cliff", "basalt_wall", "volcanic_rockslide", "canyon", "scarp",
    ),
}


@dataclass
class BiomeSpec:
    biome_id: str
    planet_id: str
    folder_key: str
    enabled_slots: dict[str, bool] = field(default_factory=dict)
    nanite_slots: dict[str, bool] = field(default_factory=dict)
    slot_keywords: dict[str, tuple[str, ...]] = field(default_factory=dict)
    surface_keywords: tuple[str, ...] = ()
    surface_channel_by_kw: dict[str, str] = field(default_factory=dict)


@dataclass
class ClassifiedAsset:
    asset_path: str
    asset_name: str
    asset_kind: str  # "StaticMesh" | "Material"
    pack: str
    target_type: str  # "biome" | "fabric" | "unclassified"
    target_id: str  # biome_id, "UniformFabrics", "JakkuTarps", or ""
    bucket: str  # "surfaces"|"rocks"|"cliffs"|"debris"|"trees"|"bushes"|"grass"|"UniformFabrics"|"JakkuTarps"|""
    channel_hint: str = ""
    score: float = 0.0
    reason: str = ""
    source_rel_path: str = ""


def load_biome_specs(biomes_json_path: Path = DEFAULT_BIOMES_JSON) -> dict[str, BiomeSpec]:
    """Loads all 15 BiomeSpec entries directly from Content/Data/Planets/planet_biomes.json."""
    specs: dict[str, BiomeSpec] = {}
    if biomes_json_path.is_file():
        doc = json.loads(biomes_json_path.read_text(encoding="utf-8"))
        for planet_id, pdata in doc.get("planets", {}).items():
            for b in pdata.get("biomes", []):
                bid = str(b["id"])
                folder_key = BIOME_ID_TO_FOLDER.get(bid, bid)
                enabled: dict[str, bool] = {}
                nanite: dict[str, bool] = {}
                slot_kws: dict[str, tuple[str, ...]] = {}
                for slot_name, sdata in b.get("scatter_slots", {}).items():
                    enabled[slot_name] = bool(sdata.get("enabled", False))
                    nanite[slot_name] = bool(sdata.get("nanite_enabled", slot_name != "grass"))
                    slot_kws[slot_name] = tuple(str(k).lower() for k in sdata.get("auto_match_keywords", []))
                surf_kws: list[str] = []
                surf_ch: dict[str, str] = {}
                for surf in b.get("terrain_surface_layers", []):
                    ch = str(surf.get("ground_channel_hint", "Rock"))
                    for kw in surf.get("auto_match_keywords", []):
                        kl = str(kw).lower()
                        surf_kws.append(kl)
                        surf_ch[kl] = ch
                specs[bid] = BiomeSpec(
                    biome_id=bid,
                    planet_id=str(planet_id).lower(),
                    folder_key=folder_key,
                    enabled_slots=enabled,
                    nanite_slots=nanite,
                    slot_keywords=slot_kws,
                    surface_keywords=tuple(surf_kws),
                    surface_channel_by_kw=surf_ch,
                )
    else:
        for bid, folder_key in BIOME_ID_TO_FOLDER.items():
            specs[bid] = BiomeSpec(
                biome_id=bid,
                planet_id=BIOME_ID_TO_PLANET[bid],
                folder_key=folder_key,
                enabled_slots={s: True for s in SCATTER_SLOTS},
                nanite_slots={s: (s != "grass") for s in SCATTER_SLOTS},
            )
    return specs


def tokenize_path(rel_path: str) -> tuple[str, set[str]]:
    """Splits a relative asset path (including CamelCase segments) into lowercase string + token set."""
    # Insert underscores at CamelCase boundaries before lowercasing.
    camel_split = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", rel_path)
    normalized = camel_split.replace("\\", "/").lower()
    raw_tokens = re.split(r"[^a-z0-9]+", normalized)
    tokens = {t for t in raw_tokens if len(t) >= 2}
    # Also add adjacent bigram tokens (e.g. "red_rock", "pine_needle", "ice_block") for precise matching.
    clean_seq = [t for t in raw_tokens if t]
    for i in range(len(clean_seq) - 1):
        tokens.add(f"{clean_seq[i]}_{clean_seq[i + 1]}")
    return normalized, tokens


def _match_token_or_phrase(phrase: str, normalized: str, tokens: set[str]) -> bool:
    if "_" in phrase:
        return phrase in tokens or phrase in normalized
    return phrase in tokens


def detect_asset_kind(rel_path: str, asset_name: str, explicit_kind: str | None = None) -> str | None:
    """Determines whether a .uasset is a StaticMesh, Material/MaterialInstance, or should be skipped."""
    if explicit_kind in ("StaticMesh", "Material"):
        return explicit_kind
    low_name = asset_name.lower()
    for prefix in SKIP_NAME_PREFIXES:
        if low_name.startswith(prefix):
            return None

    parts = [p.lower() for p in Path(rel_path).parts[:-1]]
    if any(seg in SKIP_PATH_SEGMENTS for seg in parts):
        return None
    if any(tok in low_name for tok in ("_collision", "_billboard", "_impostor", "_preview", "_showcase", "_demo")):
        return None

    if low_name.startswith(("sm_", "mesh_", "geo_")):
        return "StaticMesh"
    if low_name.startswith(("mi_", "m_", "mat_", "minst_", "ms_")):
        # Exclude mesh-owned sub-materials nested inside a 3D asset's own Materials/ folder
        # (e.g. Content/Fab/Megascans/3D/Forest_American_Rock_.../Raw/SM_xxx/Materials/MI_xxx.uasset).
        if _is_mesh_owned_submaterial(parts):
            return None
        return "Material"

    if any(seg in ("staticmeshes", "meshes", "geometry", "3d", "foliage", "rocks", "trees", "cliffs") for seg in parts):
        if "materials" in parts:
            if _is_mesh_owned_submaterial(parts):
                return None
            return "Material"
        return "StaticMesh"
    if any(seg in ("surfaces", "materials", "fabrics", "uniformfabrics", "jakkutarps", "ground", "terrain") for seg in parts):
        if _is_mesh_owned_submaterial(parts):
            return None
        return "Material"
    return None


def _is_mesh_owned_submaterial(lower_dir_parts: list[str]) -> bool:
    """Returns True if a Material is nested inside a 3D mesh asset's private Materials/ subfolder."""
    if "surfaces" in lower_dir_parts or "fabrics" in lower_dir_parts or "uniformfabrics" in lower_dir_parts or "jakkutarps" in lower_dir_parts:
        return False
    if "materials" not in lower_dir_parts:
        return False
    # If any parent segment is a 3D asset tier or starts with sm_ or is under /3d/ or /rocks/ or /foliage/ or /trees/
    mat_idx = lower_dir_parts.index("materials")
    ancestors = lower_dir_parts[:mat_idx]
    for seg in ancestors:
        if seg.startswith("sm_") or seg in ("3d", "raw", "high", "medium", "low", "tier_0", "tier_1", "tier_2", "rocks", "foliage", "trees", "assets", "props"):
            return True
    return False


def detect_pack(rel_path: str) -> tuple[str, dict[str, Any] | None]:
    """Detects whether the asset lives under one of the known Fab / Epic mega-packs."""
    parts = Path(rel_path).parts
    for seg in parts[:-1]:
        key = re.sub(r"[^a-z0-9]", "", seg.lower())
        if key in KNOWN_PACK_RULES:
            rule = KNOWN_PACK_RULES[key]
            return str(rule["pack_label"]), rule
    return "Megascans", None


def _extract_explicit_folder_target(rel_path: str) -> tuple[str | None, str | None, str | None]:
    """Checks for explicit biome drop folder, planet surface folder, or fabric folder.

    Returns (explicit_biome_id, explicit_planet_id, explicit_fabric_bucket).
    """
    parts = Path(rel_path).parts[:-1]
    explicit_biome: str | None = None
    explicit_planet: str | None = None
    explicit_fabric: str | None = None

    for seg in parts:
        raw_low = seg.lower()
        compact = re.sub(r"[^a-z0-9_]", "", raw_low)
        no_sep = re.sub(r"[^a-z0-9]", "", raw_low)
        if no_sep == "uniformfabrics":
            explicit_fabric = "UniformFabrics"
        elif no_sep == "jakkutarps":
            explicit_fabric = "JakkuTarps"
        elif compact in BIOME_ID_TO_FOLDER:
            explicit_biome = compact
            explicit_planet = BIOME_ID_TO_PLANET[compact]
        elif compact in BIOME_FOLDER_TO_ID:
            explicit_biome = BIOME_FOLDER_TO_ID[compact]
            explicit_planet = BIOME_ID_TO_PLANET[explicit_biome]
        elif raw_low in PLANET_TO_BIOMES:
            explicit_planet = raw_low

    return explicit_biome, explicit_planet, explicit_fabric


def _infer_scatter_slot(normalized: str, tokens: set[str], rel_path: str) -> str | None:
    """Scores and picks the best scatter slot (rocks, cliffs, debris, trees, bushes, grass)."""
    parts_low = [p.lower() for p in Path(rel_path).parts[:-1]]
    scores: dict[str, float] = {s: 0.0 for s in SCATTER_SLOTS}

    for slot, kws in SLOT_KEYWORDS.items():
        for kw in kws:
            if _match_token_or_phrase(kw, normalized, tokens):
                scores[slot] += 2.5 if "_" in kw else 1.5

    # Folder-level hints when filename itself is a Quixel hash (e.g. SM_wgqsedi_tier_0).
    if "trees" in parts_low:
        scores["trees"] += 2.0
    if "cliffs" in parts_low:
        scores["cliffs"] += 2.0
    if "debris" in parts_low:
        scores["debris"] += 2.0
    if "grass" in parts_low:
        scores["grass"] += 2.0
    if "rocks" in parts_low:
        scores["rocks"] += 0.6
    if "foliage" in parts_low:
        scores["bushes"] += 0.4

    # Disambiguation: "cliff" / "canyon_wall" / "outcrop" takes priority over generic "rock";
    # "log" / "stump" / "driftwood" / "scree" / "talus" / "rubble" takes priority over generic "tree"/"rock".
    if scores["cliffs"] >= 1.5 and scores["rocks"] > 0.0:
        scores["cliffs"] += 1.2
    if scores["debris"] >= 1.5 and scores["rocks"] > 0.0:
        scores["debris"] += 0.8
    if scores["debris"] >= 1.5 and scores["trees"] > 0.0 and any(
        _match_token_or_phrase(k, normalized, tokens) for k in ("log", "stump", "driftwood", "deadwood", "branch", "twig", "fallen_log")
    ):
        scores["debris"] += 2.5
    if scores["grass"] >= 1.5 and scores["bushes"] > 0.0:
        scores["grass"] += 0.6

    best_slot = max(SCATTER_SLOTS, key=lambda s: scores[s])
    return best_slot if scores[best_slot] > 0.0 else None


def _infer_surface_channel(normalized: str, tokens: set[str], spec: BiomeSpec | None) -> str:
    if spec is not None:
        for kw, ch in spec.surface_channel_by_kw.items():
            if _match_token_or_phrase(kw, normalized, tokens):
                return ch
    for ch, kws in SURFACE_CHANNEL_KEYWORDS.items():
        for kw in kws:
            if _match_token_or_phrase(kw, normalized, tokens):
                return ch
    return "Rock"


def classify_asset(
    rel_path: str,
    asset_name: str,
    biome_specs: dict[str, BiomeSpec],
    explicit_kind: str | None = None,
) -> ClassifiedAsset | None:
    """Classifies one asset relative to Content/ into a biome slot, fabric pool, or unclassified."""
    asset_kind = detect_asset_kind(rel_path, asset_name, explicit_kind=explicit_kind)
    if asset_kind is None:
        return None

    rel_posix = Path(rel_path).with_suffix("").as_posix()
    ue_asset_path = f"/Game/{rel_posix}.{asset_name}"
    pack_label, pack_rule = detect_pack(rel_path)
    normalized, tokens = tokenize_path(rel_posix)
    explicit_biome, explicit_planet, explicit_fabric = _extract_explicit_folder_target(rel_path)

    # 1. Cloth / Leather / Tarp fabric materials -> UniformFabrics or JakkuTarps.
    if asset_kind == "Material":
        if explicit_fabric:
            return ClassifiedAsset(
                asset_path=ue_asset_path,
                asset_name=asset_name,
                asset_kind=asset_kind,
                pack=pack_label,
                target_type="fabric",
                target_id=explicit_fabric,
                bucket=explicit_fabric,
                score=10.0,
                reason=f"explicit_folder:{explicit_fabric}",
                source_rel_path=rel_posix,
            )
        tarp_hits = sum(1 for kw in JAKKU_TARP_TOKENS if _match_token_or_phrase(kw, normalized, tokens))
        uniform_hits = sum(1 for kw in UNIFORM_FABRIC_TOKENS if _match_token_or_phrase(kw, normalized, tokens))
        if tarp_hits > 0 or uniform_hits > 0:
            if tarp_hits >= uniform_hits and tarp_hits > 0:
                return ClassifiedAsset(
                    asset_path=ue_asset_path,
                    asset_name=asset_name,
                    asset_kind=asset_kind,
                    pack=pack_label,
                    target_type="fabric",
                    target_id="JakkuTarps",
                    bucket="JakkuTarps",
                    score=float(tarp_hits) * 2.0,
                    reason="fabric_keywords:JakkuTarps",
                    source_rel_path=rel_posix,
                )
            return ClassifiedAsset(
                asset_path=ue_asset_path,
                asset_name=asset_name,
                asset_kind=asset_kind,
                pack=pack_label,
                target_type="fabric",
                target_id="UniformFabrics",
                bucket="UniformFabrics",
                score=float(uniform_hits) * 2.0,
                reason="fabric_keywords:UniformFabrics",
                source_rel_path=rel_posix,
            )

    # 2. Determine bucket ("surfaces" for Material, scatter slot for StaticMesh).
    if asset_kind == "Material":
        bucket = "surfaces"
    else:
        bucket = _infer_scatter_slot(normalized, tokens, rel_path) or ""
        if not bucket:
            return ClassifiedAsset(
                asset_path=ue_asset_path,
                asset_name=asset_name,
                asset_kind=asset_kind,
                pack=pack_label,
                target_type="unclassified",
                target_id="",
                bucket="",
                reason="unrecognized_mesh_slot",
                source_rel_path=rel_posix,
            )

    # 3. Determine allowed candidate biomes (enforcing strict planet/pack ecological isolation!).
    if explicit_biome and explicit_biome in biome_specs:
        candidates = [explicit_biome]
    elif explicit_planet and explicit_planet in PLANET_TO_BIOMES:
        candidates = list(PLANET_TO_BIOMES[explicit_planet])
    elif pack_rule is not None:
        candidates = [
            bid for pid in pack_rule["allowed_planets"] for bid in PLANET_TO_BIOMES[pid]
        ]
    else:
        candidates = list(biome_specs.keys())

    # 4. Score every candidate biome while enforcing hard ecological guardrails.
    scored: list[tuple[float, str, str]] = []
    for bid in candidates:
        spec = biome_specs.get(bid)
        if spec is None:
            continue
        planet_id = spec.planet_id

        # Slot-enabled check (unless explicitly placed inside that exact biome's drop folder).
        if bucket != "surfaces" and not spec.enabled_slots.get(bucket, False):
            continue

        # Hard planet forbidden-token guardrail (skipped ONLY if user explicitly put file inside that biome's own folder).
        if explicit_biome != bid:
            forbidden = PLANET_FORBIDDEN_TOKENS.get(planet_id, ())
            if any(_match_token_or_phrase(tok, normalized, tokens) for tok in forbidden):
                continue

        score = 0.0
        reasons: list[str] = []

        if explicit_biome == bid:
            score += 12.0
            reasons.append("explicit_biome_folder")
        elif explicit_planet == planet_id:
            score += 3.0
            reasons.append(f"explicit_planet_folder:{planet_id}")

        # Planet affinity boost.
        p_hits = sum(1 for tok in PLANET_AFFINITY_TOKENS.get(planet_id, ()) if _match_token_or_phrase(tok, normalized, tokens))
        if p_hits > 0:
            score += min(p_hits * 1.4, 4.2)
            reasons.append(f"planet_affinity:{p_hits}")

        # Exact schema auto_match_keywords from planet_biomes.json.
        if bucket == "surfaces":
            schema_kws = spec.surface_keywords
        else:
            schema_kws = spec.slot_keywords.get(bucket, ())
        schema_hits = sum(1 for kw in schema_kws if _match_token_or_phrase(kw, normalized, tokens))
        if schema_hits > 0:
            score += schema_hits * 3.0
            reasons.append(f"schema_kw:{schema_hits}")

        # Biome-specific extra keywords.
        extra_hits = sum(1 for kw in EXTRA_BIOME_KEYWORDS.get(bid, ()) if _match_token_or_phrase(kw, normalized, tokens))
        if extra_hits > 0:
            score += extra_hits * 1.6
            reasons.append(f"biome_kw:{extra_hits}")

        # Pack default biome tie-breaker when asset belongs to a scoped pack (e.g. SM_Rock_01 in LanzaroteRocks).
        if pack_rule is not None and pack_rule.get("default_biome") == bid:
            score += 1.25 if (schema_hits == 0 and extra_hits == 0) else 0.35
            reasons.append(f"pack_default:{pack_label}")

        # Require positive evidence so completely unrelated assets never leak randomly.
        if score >= 1.2:
            scored.append((score, bid, ",".join(reasons)))

    if not scored:
        return ClassifiedAsset(
            asset_path=ue_asset_path,
            asset_name=asset_name,
            asset_kind=asset_kind,
            pack=pack_label,
            target_type="unclassified",
            target_id="",
            bucket=bucket,
            reason="no_ecologically_compatible_biome",
            source_rel_path=rel_posix,
        )

    scored.sort(key=lambda item: (-item[0], item[1]))
    best_score, best_bid, best_reason = scored[0]
    channel_hint = _infer_surface_channel(normalized, tokens, biome_specs.get(best_bid)) if bucket == "surfaces" else ""

    return ClassifiedAsset(
        asset_path=ue_asset_path,
        asset_name=asset_name,
        asset_kind=asset_kind,
        pack=pack_label,
        target_type="biome",
        target_id=best_bid,
        bucket=bucket,
        channel_hint=channel_hint,
        score=round(best_score, 3),
        reason=best_reason,
        source_rel_path=rel_posix,
    )


def discover_scan_roots(content_dir: Path, extra_roots: Iterable[Path] = ()) -> list[Path]:
    """Finds all Megascans & known Fab mega-pack folders present under Content/."""
    roots: list[Path] = []
    seen: set[Path] = set()

    def _add(p: Path) -> None:
        rp = p.resolve()
        if p.is_dir() and rp not in seen:
            seen.add(rp)
            roots.append(p)

    for rel in ("Megascans", "Fab/Megascans"):
        _add(content_dir / rel)

    if content_dir.is_dir():
        for child in sorted(content_dir.iterdir()):
            if not child.is_dir():
                continue
            key = re.sub(r"[^a-z0-9]", "", child.name.lower())
            if key in KNOWN_PACK_RULES or "megascans" in key or "quixel" in key:
                _add(child)

    for extra in extra_roots:
        _add(extra)
    return roots


def scan_filesystem_assets(content_dir: Path, scan_roots: Iterable[Path]) -> list[tuple[str, str]]:
    """Pure Python recursive scan for .uasset files under scan_roots, returning (rel_to_content, stem)."""
    found: list[tuple[str, str]] = []
    seen: set[str] = set()
    content_resolved = content_dir.resolve()
    for root in scan_roots:
        if not root.is_dir():
            continue
        for p in sorted(root.rglob("*.uasset")):
            if not p.is_file():
                continue
            try:
                rel = p.resolve().relative_to(content_resolved).as_posix()
            except ValueError:
                rel = p.relative_to(root).as_posix()
            if rel not in seen:
                seen.add(rel)
                found.append((rel, p.stem))
    return found


def apply_unreal_editor_optimizations(
    classified: list[ClassifiedAsset],
    biome_specs: dict[str, BiomeSpec],
) -> tuple[int, int]:
    """In UE Editor mode, enables Nanite on scatter StaticMeshes (per schema) and HISM usage on materials."""
    try:
        import unreal  # type: ignore
    except ImportError:
        return (0, 0)

    assets_lib = unreal.EditorAssetLibrary
    mat_edit = unreal.MaterialEditingLibrary
    nanite_enabled_count = 0
    hism_materials_count = 0
    visited_materials: set[str] = set()

    for item in classified:
        if item.target_type != "biome" or item.asset_kind != "StaticMesh":
            continue
        spec = biome_specs.get(item.target_id)
        want_nanite = spec.nanite_slots.get(item.bucket, item.bucket != "grass") if spec else (item.bucket != "grass")
        pkg_path = item.asset_path.split(".")[0]
        mesh = assets_lib.load_asset(pkg_path)
        if not isinstance(mesh, unreal.StaticMesh):
            continue

        if want_nanite:
            try:
                nanite_settings = mesh.get_editor_property("nanite_settings")
                if not nanite_settings.get_editor_property("enabled"):
                    nanite_settings.set_editor_property("enabled", True)
                    mesh.set_editor_property("nanite_settings", nanite_settings)
                    assets_lib.save_asset(pkg_path, only_if_is_dirty=True)
                    nanite_enabled_count += 1
            except Exception as exc:
                unreal.log_warning(f"[catalog_megascans] Nanite toggle skipped for {pkg_path}: {exc}")

        try:
            for slot in mesh.get_editor_property("static_materials"):
                mat = slot.material_interface
                if not mat:
                    continue
                base_mat = mat.get_base_material() if hasattr(mat, "get_base_material") else mat
                if isinstance(base_mat, unreal.Material):
                    mat_path = base_mat.get_path_name().split(".")[0]
                    if mat_path not in visited_materials:
                        visited_materials.add(mat_path)
                        if mat_edit.set_base_material_usage(
                            base_mat, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True
                        ):
                            assets_lib.save_asset(mat_path, only_if_is_dirty=True)
                            hism_materials_count += 1
        except Exception as exc:
            unreal.log_warning(f"[catalog_megascans] HISM usage check skipped for {pkg_path}: {exc}")

    return nanite_enabled_count, hism_materials_count


def update_planet_biomes_overrides(biomes_json_path: Path, catalog: dict[str, Any]) -> bool:
    """Updates optional megascans_*_overrides inside planet_biomes.json without breaking schema v1."""
    if not biomes_json_path.is_file():
        return False
    doc = json.loads(biomes_json_path.read_text(encoding="utf-8"))
    cat_biomes = catalog.get("biomes", {})
    changed = False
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
                    if matched:
                        layer["megascans_material_override"] = matched[0]
                        changed = True
            for slot_name, slot in biome.get("scatter_slots", {}).items():
                meshes = [m["asset_path"] for m in cb.get(slot_name, [])]
                if meshes:
                    slot["megascans_mesh_overrides"] = meshes
                    changed = True
    if changed:
        biomes_json_path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    return changed


def build_catalog(
    content_dir: Path = DEFAULT_CONTENT_DIR,
    biomes_json_path: Path = DEFAULT_BIOMES_JSON,
    extra_roots: Iterable[Path] = (),
    dry_run: bool = True,
) -> dict[str, Any]:
    """Scans Megascans/Fab roots and returns the complete structured catalog dict."""
    biome_specs = load_biome_specs(biomes_json_path)
    scan_roots = discover_scan_roots(content_dir, extra_roots=extra_roots)
    raw_assets = scan_filesystem_assets(content_dir, scan_roots)

    classified: list[ClassifiedAsset] = []
    for rel_path, stem in raw_assets:
        res = classify_asset(rel_path, stem, biome_specs)
        if res is not None:
            classified.append(res)

    nanite_count = 0
    hism_count = 0
    if not dry_run:
        nanite_count, hism_count = apply_unreal_editor_optimizations(classified, biome_specs)

    biomes_out: dict[str, dict[str, Any]] = {}
    for bid, spec in biome_specs.items():
        biomes_out[bid] = {
            "planet": spec.planet_id,
            "folder_key": spec.folder_key,
            "surfaces": [],
            "rocks": [],
            "cliffs": [],
            "debris": [],
            "trees": [],
            "bushes": [],
            "grass": [],
        }

    fabrics_out: dict[str, list[dict[str, Any]]] = {k: [] for k in FABRIC_BUCKETS}
    unclassified_out: list[dict[str, Any]] = []

    classified_biome_count = 0
    classified_fabric_count = 0

    for item in classified:
        record = {
            "asset_path": item.asset_path,
            "asset_name": item.asset_name,
            "asset_kind": item.asset_kind,
            "pack": item.pack,
            "score": item.score,
            "reason": item.reason,
        }
        if item.channel_hint:
            record["channel_hint"] = item.channel_hint

        if item.target_type == "biome" and item.target_id in biomes_out and item.bucket in ALL_BIOME_BUCKETS:
            biomes_out[item.target_id][item.bucket].append(record)
            classified_biome_count += 1
        elif item.target_type == "fabric" and item.target_id in fabrics_out:
            fabrics_out[item.target_id].append(record)
            classified_fabric_count += 1
        else:
            record["inferred_bucket"] = item.bucket
            unclassified_out.append(record)

    # Sort every bucket deterministically by (-score, asset_path).
    for bdata in biomes_out.values():
        for bucket in ALL_BIOME_BUCKETS:
            bdata[bucket].sort(key=lambda r: (-float(r["score"]), r["asset_path"]))
    for fkey in FABRIC_BUCKETS:
        fabrics_out[fkey].sort(key=lambda r: (-float(r["score"]), r["asset_path"]))
    unclassified_out.sort(key=lambda r: r["asset_path"])

    content_resolved = content_dir.resolve()
    scanned_rel: list[str] = []
    for root in scan_roots:
        try:
            scanned_rel.append("Content/" + root.resolve().relative_to(content_resolved).as_posix())
        except ValueError:
            scanned_rel.append(str(root))

    return {
        "schema_version": "1.0.0",
        "generated_by": "Tools/unreal/catalog_megascans_biomes.py",
        "mode": "dry_run" if dry_run else "unreal_editor",
        "scanned_roots": scanned_rel,
        "summary": {
            "total_uassets_found": len(raw_assets),
            "total_assets_evaluated": len(classified),
            "classified_biome_assets": classified_biome_count,
            "classified_fabric_assets": classified_fabric_count,
            "unclassified_assets": len(unclassified_out),
            "nanite_enabled_count": nanite_count,
            "hism_materials_enabled_count": hism_count,
        },
        "biomes": biomes_out,
        "fabrics": fabrics_out,
        "unclassified": unclassified_out,
    }


def print_summary(catalog: dict[str, Any]) -> None:
    s = catalog["summary"]
    print(f"=== Megascans Multi-Biome Auto-Catalog ({catalog['mode']}) ===")
    print(f"Scanned roots ({len(catalog['scanned_roots'])}): {catalog['scanned_roots']}")
    print(
        f"Assets: {s['total_uassets_found']} .uasset scanned | "
        f"{s['classified_biome_assets']} biome | "
        f"{s['classified_fabric_assets']} fabric | "
        f"{s['unclassified_assets']} unclassified"
    )
    if catalog["mode"] == "unreal_editor":
        print(f"UE optimizations: Nanite enabled={s['nanite_enabled_count']}, HISM materials={s['hism_materials_enabled_count']}")
    for bid, bdata in catalog["biomes"].items():
        counts = {k: len(bdata[k]) for k in ALL_BIOME_BUCKETS if bdata[k]}
        if counts:
            print(f"  {bid:34s} ({bdata['folder_key']:24s}): {counts}")
    for fkey, items in catalog["fabrics"].items():
        if items:
            print(f"  {fkey:34s}: {len(items)} materials")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Zero-rename Megascans & Fab auto-cataloger for SpaceGame.")
    parser.add_argument("--dry-run", action="store_true", help="Pure Python filesystem scan without UE Editor APIs.")
    parser.add_argument("--content-dir", type=Path, default=DEFAULT_CONTENT_DIR, help="Path to UE Content directory.")
    parser.add_argument("--biomes-json", type=Path, default=DEFAULT_BIOMES_JSON, help="Path to planet_biomes.json.")
    parser.add_argument("--output", type=Path, default=DEFAULT_CATALOG_JSON, help="Output megascans_catalog.json path.")
    parser.add_argument("--scan-root", type=Path, action="append", default=[], help="Additional folder(s) to scan.")
    parser.add_argument("--write-catalog", action="store_true", help="Write catalog JSON even in --dry-run mode.")
    parser.add_argument("--update-biomes-json", action="store_true", help="Write discovered overrides into planet_biomes.json.")
    args = parser.parse_args(argv)

    # Auto-fallback to dry-run if running outside UnrealEditor Python.
    ue_available = False
    if not args.dry_run:
        try:
            import unreal  # noqa: F401
            ue_available = True
        except ImportError:
            ue_available = False
    effective_dry_run = args.dry_run or not ue_available

    catalog = build_catalog(
        content_dir=args.content_dir,
        biomes_json_path=args.biomes_json,
        extra_roots=args.scan_root,
        dry_run=effective_dry_run,
    )
    print_summary(catalog)

    if (not args.dry_run) or args.write_catalog:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")
        print(f"[catalog_megascans] wrote {args.output}")

    if args.update_biomes_json and not args.dry_run:
        updated = update_planet_biomes_overrides(args.biomes_json, catalog)
        print(f"[catalog_megascans] planet_biomes.json overrides updated={updated}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
