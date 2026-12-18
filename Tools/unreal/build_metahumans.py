"""Builds SpaceGame's 26-character cast as diverse MetaHumans using UE 5.8's MetaHumanCharacter plugin.

    python3 Tools/ue.py metahumans            build every character of CAST that is not built yet
    python3 Tools/ue.py metahumans probe      only try the first step that needs Epic's cloud, and say what happened

Optional command-line flags (passed through UnrealEditor-Cmd):
    -MetaHumanProbe                run single-character cloud auth / auto-rig verification
    -MetaHumanRebuild              rebuild roles even if already assembled under /Game/MetaHumans
    -MetaHumanManifestOnly         refresh Content/MetaHumans/cast.json without rebuilding assets
    -MetaHumanSkipDefaultClothing  omit MetaHuman's bundled DefaultGarment (default: KEEP UE's shipped clothes!)
    -MetaHumanRoles=pilot,guard    comma-separated subset of role names to build

How each MetaHuman is made (all of it by UE 5.8's MetaHumanCharacter plugin):
  1. a MetaHumanCharacter asset is created under /Game/Characters/MetaHumans/MHC_<role>;
  2. distinct eyes, skin, body proportions (height, masculine/feminine, fat, muscularity, limb/torso build),
     and deterministic facial landmark sculpting are applied;
  3. optional grooms (hair, eyebrows, beards, mustaches, eyelashes) from Optional Core Data are attached
     (verified bundled in UE 5.8.4 Linux under /MetaHumanCharacter/Optional/Grooms/Bindings/);
  4. its face is rigged              (request_auto_rigging: Epic cloud service, requires Epic account sign-in);
  5. its skin textures are fetched   (request_texture_sources: Epic cloud service, requires Epic account sign-in);
  6. it is assembled into skeletal meshes, materials and a blueprint under /Game/MetaHumans (OPTIMIZED / MEDIUM);
  7. Content/MetaHumans/cast.json is written with full role, wardrobe_archetype, and faction_theme metadata so
     native C++ (SpaceMetaHuman) discovers every built role and pairs its matching sci-fi wardrobe archetype.

Steps 4 and 5 require an authenticated Epic Games account session in UE 5.8 Editor: open SpaceGame.uproject
once in the editor, open any MetaHuman Character asset (or Window > MetaHuman), and sign in when prompted.
See Docs/CHARACTER_AND_METAHUMAN_PIPELINE.md for full MetaHuman + MetaHumanCrowd + Sci-Fi Wardrobe guidance.
"""

import json
import math
import os
import sys
import time

import unreal

FOLDER = "/Game/Characters/MetaHumans"
BUILT = "/Game/MetaHumans"
MANNEQUIN_SKELETON = "/Game/Characters/Mannequins/Meshes/SK_Mannequin"
DEFAULT_GARMENT_WARDROBE_ITEM = "/MetaHumanCharacter/Optional/Clothing/WI_DefaultGarment"

# Core 16 diverse initial cast roles (all 12 original C++ gameplay roles + 4 city/civic roles).
INITIAL_16_ROLES = [
    "pilot",
    "dock_master",
    "mechanic",
    "trader",
    "bartender",
    "traveller",
    "guard",
    "officer",
    "engineer",
    "merchant",
    "colonist",
    "raider",
    "senate_aide",
    "medbay_medic",
    "meridian_citizen_a",
    "meridian_citizen_b",
]

OPTIONAL_GROOM_PATHS = {
    "Hair": "/MetaHumanCharacter/Optional/Grooms/Bindings/Hair",
    "Eyebrows": "/MetaHumanCharacter/Optional/Grooms/Bindings/Eyebrows",
    "Beards": "/MetaHumanCharacter/Optional/Grooms/Bindings/Beards",
    "Mustaches": "/MetaHumanCharacter/Optional/Grooms/Bindings/Mustaches",
    "Eyelashes": "/MetaHumanCharacter/Optional/Grooms/Bindings/Eyelashes",
}
OPTIONAL_CLOTHING_PATH = "/MetaHumanCharacter/Optional/Clothing"
OPTIONAL_PRESETS_PATH = "/MetaHumanCharacter/Optional/Presets"

WARDROBE_CATALOG = {
    "concord_flightsuit_pilot": {
        "glb": "SourceAssets/generated/characters/wardrobe_v1/outfit_concord_flightsuit_pilot.glb",
        "ue_mesh": "/Game/Characters/Wardrobe/SK_Outfit_ConcordFlightsuitPilot",
        "description": "Pressure-sealed Concord Civic aerospace flight suit with armored torso harness & optional open-visor helmet",
    },
    "arden_marine_armor": {
        "glb": "SourceAssets/generated/characters/wardrobe_v1/outfit_arden_marine_armor.glb",
        "ue_mesh": "/Game/Characters/Wardrobe/SK_Outfit_ArdenMarineArmor",
        "description": "Heavy Arden Defense tactical marine carapace armor with sloped charcoal-titanium chestplate, pauldrons & visor helmet",
    },
    "industrial_rig_jumpsuit": {
        "glb": "SourceAssets/generated/characters/wardrobe_v1/outfit_industrial_rig_jumpsuit.glb",
        "ue_mesh": "/Game/Characters/Wardrobe/SK_Outfit_IndustrialRigJumpsuit",
        "description": "Weathered mining & refinery exosuit coveralls with safety-amber shoulder trim, hydraulic dorsal lift-harness & tool belt",
    },
    "concord_civic_coat": {
        "glb": "SourceAssets/generated/characters/wardrobe_v1/outfit_concord_civic_coat.glb",
        "ue_mesh": "/Game/Characters/Wardrobe/SK_Outfit_ConcordCivicCoat",
        "description": "Tailored Port Meridian Concord Civic high-collar long coat in warm cream & slate composite wool with metallic clasps",
    },
    "frontier_spacer_jacket": {
        "glb": "SourceAssets/generated/characters/wardrobe_v1/outfit_frontier_spacer_jacket.glb",
        "ue_mesh": "/Game/Characters/Wardrobe/SK_Outfit_FrontierSpacerJacket",
        "description": "Rugged frontier waxed-leather & canvas asymmetric spacer jacket with rolled scarf, chest satchel & holstered utility belt",
    },
    "dockworker_vest_rig": {
        "glb": "SourceAssets/generated/characters/wardrobe_v1/outfit_dockworker_vest_rig.glb",
        "ue_mesh": "/Game/Characters/Wardrobe/SK_Outfit_DockworkerVestRig",
        "description": "Starport handler & mechanic padded charcoal/amber utility vest with harness D-rings & glowing wrist manifest tablet",
    },
}

# Full 26-character diverse SpaceGame cast across Flight & Starport, Military & Security,
# Industrial & Frontier, and Civic, Trade & City Life.
# All 12 original role names are preserved 100% intact for C++ (SpaceMetaHuman.cpp) compatibility:
#   pilot, dock_master, mechanic, trader, bartender, traveller, guard, officer, engineer, merchant, colonist, raider
CAST_SPECS = [
    # -------------------------------------------------------------------------
    # FLIGHT & STARPORT (5)
    # -------------------------------------------------------------------------
    {
        "name": "pilot",
        "category": "flight_starport",
        "seed": 101,
        "preset_hint": "Asha",
        "age_group": "young_adult",
        "crowd_tier": "hero",
        "wardrobe_archetype": "concord_flightsuit_pilot",
        "faction_theme": "concord_aerospace",
        "helmet_mode": "optional",
        "height_cm": 176.0,
        "body_shape": {"masculine_feminine": 0.42, "fat": 0.24, "muscularity": 0.56},
        "build": {"chest": 0.52, "waist": 0.42, "hips": 0.46, "shoulder": 0.56, "limb": 0.50},
        "skin": {"melanin": 0.34, "redness": 0.42, "roughness": 0.45},
        "eyes": {"pattern": 0, "primary": (0.28, 0.54, 0.72), "secondary": (0.16, 0.36, 0.48), "balance": 0.55},
        "face": {"jaw": 0.25, "cheek": 0.20, "brow": -0.15, "nose": 0.10, "chin": 0.20, "eye_w": 0.12},
        "beard": False,
    },
    {
        "name": "dock_master",
        "category": "flight_starport",
        "seed": 202,
        "preset_hint": "Omari",
        "age_group": "veteran",
        "crowd_tier": "named_npc",
        "wardrobe_archetype": "dockworker_vest_rig",
        "faction_theme": "starport_authority",
        "helmet_mode": "none",
        "height_cm": 182.0,
        "body_shape": {"masculine_feminine": 0.14, "fat": 0.54, "muscularity": 0.68},
        "build": {"chest": 0.68, "waist": 0.62, "hips": 0.58, "shoulder": 0.70, "limb": 0.64},
        "skin": {"melanin": 0.66, "redness": 0.36, "roughness": 0.58},
        "eyes": {"pattern": 1, "primary": (0.30, 0.19, 0.11), "secondary": (0.18, 0.11, 0.06), "balance": 0.62},
        "face": {"jaw": 0.45, "cheek": 0.30, "brow": 0.35, "nose": 0.28, "chin": 0.32, "eye_w": -0.10},
        "beard": True,
    },
    {
        "name": "flight_controller",
        "category": "flight_starport",
        "seed": 1313,
        "preset_hint": "Aoi",
        "age_group": "mid_career",
        "crowd_tier": "named_npc",
        "wardrobe_archetype": "concord_flightsuit_pilot",
        "faction_theme": "concord_aerospace",
        "helmet_mode": "none",
        "height_cm": 167.0,
        "body_shape": {"masculine_feminine": 0.84, "fat": 0.22, "muscularity": 0.38},
        "build": {"chest": 0.42, "waist": 0.34, "hips": 0.48, "shoulder": 0.40, "limb": 0.38},
        "skin": {"melanin": 0.28, "redness": 0.34, "roughness": 0.42},
        "eyes": {"pattern": 3, "primary": (0.20, 0.14, 0.09), "secondary": (0.32, 0.22, 0.13), "balance": 0.60},
        "face": {"jaw": -0.22, "cheek": 0.38, "brow": -0.12, "nose": -0.16, "chin": -0.14, "eye_w": 0.22},
        "beard": False,
    },
    {
        "name": "cargo_loader",
        "category": "flight_starport",
        "seed": 1414,
        "preset_hint": "Jorge",
        "age_group": "mid_career",
        "crowd_tier": "crowd",
        "wardrobe_archetype": "dockworker_vest_rig",
        "faction_theme": "starport_authority",
        "helmet_mode": "none",
        "height_cm": 186.0,
        "body_shape": {"masculine_feminine": 0.08, "fat": 0.44, "muscularity": 0.84},
        "build": {"chest": 0.80, "waist": 0.60, "hips": 0.62, "shoulder": 0.82, "limb": 0.78},
        "skin": {"melanin": 0.52, "redness": 0.46, "roughness": 0.60},
        "eyes": {"pattern": 4, "primary": (0.34, 0.24, 0.12), "secondary": (0.20, 0.15, 0.08), "balance": 0.55},
        "face": {"jaw": 0.52, "cheek": 0.26, "brow": 0.30, "nose": 0.26, "chin": 0.36, "eye_w": -0.12},
        "beard": True,
    },
    {
        "name": "shuttle_captain",
        "category": "flight_starport",
        "seed": 1515,
        "preset_hint": "Walter",
        "age_group": "elder",
        "crowd_tier": "named_npc",
        "wardrobe_archetype": "concord_flightsuit_pilot",
        "faction_theme": "concord_aerospace",
        "helmet_mode": "optional",
        "height_cm": 178.0,
        "body_shape": {"masculine_feminine": 0.16, "fat": 0.42, "muscularity": 0.50},
        "build": {"chest": 0.58, "waist": 0.54, "hips": 0.52, "shoulder": 0.60, "limb": 0.52},
        "skin": {"melanin": 0.22, "redness": 0.48, "roughness": 0.64},
        "eyes": {"pattern": 6, "primary": (0.36, 0.48, 0.58), "secondary": (0.22, 0.30, 0.36), "balance": 0.48},
        "face": {"jaw": 0.34, "cheek": 0.14, "brow": 0.28, "nose": 0.22, "chin": 0.28, "eye_w": -0.06},
        "beard": True,
    },

    # -------------------------------------------------------------------------
    # MILITARY & SECURITY (5)
    # -------------------------------------------------------------------------
    {
        "name": "guard",
        "category": "military_security",
        "seed": 707,
        "preset_hint": "Dominic",
        "age_group": "mid_career",
        "crowd_tier": "crowd",
        "wardrobe_archetype": "arden_marine_armor",
        "faction_theme": "arden_defense",
        "helmet_mode": "equipped",
        "height_cm": 188.0,
        "body_shape": {"masculine_feminine": 0.08, "fat": 0.26, "muscularity": 0.86},
        "build": {"chest": 0.78, "waist": 0.58, "hips": 0.60, "shoulder": 0.80, "limb": 0.76},
        "skin": {"melanin": 0.56, "redness": 0.44, "roughness": 0.55},
        "eyes": {"pattern": 6, "primary": (0.22, 0.28, 0.32), "secondary": (0.34, 0.36, 0.28), "balance": 0.60},
        "face": {"jaw": 0.55, "cheek": 0.18, "brow": 0.42, "nose": 0.25, "chin": 0.44, "eye_w": -0.20},
        "beard": True,
    },
    {
        "name": "officer",
        "category": "military_security",
        "seed": 808,
        "preset_hint": "Jelena",
        "age_group": "mid_career",
        "crowd_tier": "named_npc",
        "wardrobe_archetype": "arden_marine_armor",
        "faction_theme": "arden_defense",
        "helmet_mode": "optional",
        "height_cm": 179.0,
        "body_shape": {"masculine_feminine": 0.76, "fat": 0.22, "muscularity": 0.64},
        "build": {"chest": 0.58, "waist": 0.44, "hips": 0.48, "shoulder": 0.62, "limb": 0.54},
        "skin": {"melanin": 0.40, "redness": 0.38, "roughness": 0.42},
        "eyes": {"pattern": 7, "primary": (0.18, 0.44, 0.58), "secondary": (0.36, 0.48, 0.38), "balance": 0.45},
        "face": {"jaw": 0.30, "cheek": 0.34, "brow": 0.12, "nose": 0.14, "chin": 0.28, "eye_w": 0.08},
        "beard": False,
    },
    {
        "name": "marine_trooper",
        "category": "military_security",
        "seed": 1616,
        "preset_hint": "Trey",
        "age_group": "young_adult",
        "crowd_tier": "crowd",
        "wardrobe_archetype": "arden_marine_armor",
        "faction_theme": "arden_defense",
        "helmet_mode": "equipped",
        "height_cm": 183.0,
        "body_shape": {"masculine_feminine": 0.12, "fat": 0.20, "muscularity": 0.80},
        "build": {"chest": 0.72, "waist": 0.48, "hips": 0.54, "shoulder": 0.76, "limb": 0.72},
        "skin": {"melanin": 0.74, "redness": 0.34, "roughness": 0.50},
        "eyes": {"pattern": 1, "primary": (0.24, 0.16, 0.09), "secondary": (0.34, 0.24, 0.12), "balance": 0.58},
        "face": {"jaw": 0.42, "cheek": 0.22, "brow": 0.32, "nose": 0.20, "chin": 0.34, "eye_w": -0.08},
        "beard": False,
    },
    {
        "name": "citadel_commander",
        "category": "military_security",
        "seed": 1717,
        "preset_hint": "Bruce",
        "age_group": "elder",
        "crowd_tier": "hero",
        "wardrobe_archetype": "arden_marine_armor",
        "faction_theme": "arden_defense",
        "helmet_mode": "none",
        "height_cm": 191.0,
        "body_shape": {"masculine_feminine": 0.06, "fat": 0.34, "muscularity": 0.78},
        "build": {"chest": 0.76, "waist": 0.56, "hips": 0.58, "shoulder": 0.82, "limb": 0.70},
        "skin": {"melanin": 0.26, "redness": 0.44, "roughness": 0.64},
        "eyes": {"pattern": 5, "primary": (0.28, 0.38, 0.46), "secondary": (0.18, 0.26, 0.32), "balance": 0.52},
        "face": {"jaw": 0.58, "cheek": 0.10, "brow": 0.48, "nose": 0.28, "chin": 0.48, "eye_w": -0.18},
        "beard": True,
    },
    {
        "name": "recon_scout",
        "category": "military_security",
        "seed": 1818,
        "preset_hint": "Tuya",
        "age_group": "young_adult",
        "crowd_tier": "named_npc",
        "wardrobe_archetype": "concord_flightsuit_pilot",
        "faction_theme": "arden_defense",
        "helmet_mode": "optional",
        "height_cm": 169.0,
        "body_shape": {"masculine_feminine": 0.82, "fat": 0.16, "muscularity": 0.66},
        "build": {"chest": 0.48, "waist": 0.36, "hips": 0.46, "shoulder": 0.52, "limb": 0.54},
        "skin": {"melanin": 0.42, "redness": 0.40, "roughness": 0.52},
        "eyes": {"pattern": 2, "primary": (0.28, 0.20, 0.10), "secondary": (0.44, 0.34, 0.14), "balance": 0.50},
        "face": {"jaw": 0.10, "cheek": 0.44, "brow": 0.16, "nose": 0.04, "chin": 0.12, "eye_w": 0.14},
        "beard": False,
    },

    # -------------------------------------------------------------------------
    # INDUSTRIAL & FRONTIER (6)
    # -------------------------------------------------------------------------
    {
        "name": "mechanic",
        "category": "industrial_frontier",
        "seed": 303,
        "preset_hint": "Ada",
        "age_group": "young_adult",
        "crowd_tier": "named_npc",
        "wardrobe_archetype": "dockworker_vest_rig",
        "faction_theme": "industrial_guild",
        "helmet_mode": "none",
        "height_cm": 170.0,
        "body_shape": {"masculine_feminine": 0.78, "fat": 0.30, "muscularity": 0.68},
        "build": {"chest": 0.62, "waist": 0.54, "hips": 0.52, "shoulder": 0.66, "limb": 0.68},
        "skin": {"melanin": 0.24, "redness": 0.52, "roughness": 0.60},
        "eyes": {"pattern": 2, "primary": (0.34, 0.52, 0.30), "secondary": (0.46, 0.38, 0.16), "balance": 0.48},
        "face": {"jaw": -0.15, "cheek": 0.35, "brow": 0.20, "nose": -0.18, "chin": -0.12, "eye_w": 0.18},
        "beard": False,
    },
    {
        "name": "engineer",
        "category": "industrial_frontier",
        "seed": 909,
        "preset_hint": "Kelvin",
        "age_group": "mid_career",
        "crowd_tier": "named_npc",
        "wardrobe_archetype": "industrial_rig_jumpsuit",
        "faction_theme": "industrial_guild",
        "helmet_mode": "none",
        "height_cm": 174.0,
        "body_shape": {"masculine_feminine": 0.24, "fat": 0.34, "muscularity": 0.48},
        "build": {"chest": 0.48, "waist": 0.46, "hips": 0.48, "shoulder": 0.50, "limb": 0.48},
        "skin": {"melanin": 0.30, "redness": 0.35, "roughness": 0.48},
        "eyes": {"pattern": 8, "primary": (0.28, 0.22, 0.16), "secondary": (0.42, 0.34, 0.22), "balance": 0.56},
        "face": {"jaw": -0.08, "cheek": 0.22, "brow": -0.10, "nose": 0.06, "chin": 0.05, "eye_w": 0.15},
        "beard": True,
    },
    {
        "name": "miner_foreman",
        "category": "industrial_frontier",
        "seed": 1919,
        "preset_hint": "Victor",
        "age_group": "veteran",
        "crowd_tier": "named_npc",
        "wardrobe_archetype": "industrial_rig_jumpsuit",
        "faction_theme": "mining_consortium",
        "helmet_mode": "none",
        "height_cm": 180.0,
        "body_shape": {"masculine_feminine": 0.10, "fat": 0.56, "muscularity": 0.76},
        "build": {"chest": 0.76, "waist": 0.68, "hips": 0.64, "shoulder": 0.78, "limb": 0.74},
        "skin": {"melanin": 0.38, "redness": 0.56, "roughness": 0.68},
        "eyes": {"pattern": 4, "primary": (0.36, 0.30, 0.18), "secondary": (0.24, 0.20, 0.12), "balance": 0.54},
        "face": {"jaw": 0.48, "cheek": 0.28, "brow": 0.40, "nose": 0.32, "chin": 0.36, "eye_w": -0.16},
        "beard": True,
    },
    {
        "name": "refinery_tech",
        "category": "industrial_frontier",
        "seed": 2020,
        "preset_hint": "Sunita",
        "age_group": "mid_career",
        "crowd_tier": "crowd",
        "wardrobe_archetype": "industrial_rig_jumpsuit",
        "faction_theme": "mining_consortium",
        "helmet_mode": "none",
        "height_cm": 164.0,
        "body_shape": {"masculine_feminine": 0.86, "fat": 0.32, "muscularity": 0.46},
        "build": {"chest": 0.46, "waist": 0.42, "hips": 0.52, "shoulder": 0.44, "limb": 0.44},
        "skin": {"melanin": 0.60, "redness": 0.38, "roughness": 0.50},
        "eyes": {"pattern": 1, "primary": (0.22, 0.14, 0.08), "secondary": (0.36, 0.24, 0.12), "balance": 0.62},
        "face": {"jaw": -0.14, "cheek": 0.36, "brow": -0.06, "nose": 0.12, "chin": -0.10, "eye_w": 0.24},
        "beard": False,
    },
    {
        "name": "colonist",
        "category": "industrial_frontier",
        "seed": 1111,
        "preset_hint": "Mateo",
        "age_group": "mid_career",
        "crowd_tier": "crowd",
        "wardrobe_archetype": "frontier_spacer_jacket",
        "faction_theme": "frontier_colony",
        "helmet_mode": "none",
        "height_cm": 171.0,
        "body_shape": {"masculine_feminine": 0.36, "fat": 0.38, "muscularity": 0.54},
        "build": {"chest": 0.50, "waist": 0.48, "hips": 0.52, "shoulder": 0.52, "limb": 0.54},
        "skin": {"melanin": 0.44, "redness": 0.54, "roughness": 0.62},
        "eyes": {"pattern": 2, "primary": (0.30, 0.44, 0.26), "secondary": (0.38, 0.30, 0.16), "balance": 0.50},
        "face": {"jaw": 0.08, "cheek": 0.30, "brow": 0.08, "nose": -0.08, "chin": 0.10, "eye_w": 0.06},
        "beard": False,
    },
    {
        "name": "surveyor",
        "category": "industrial_frontier",
        "seed": 2121,
        "preset_hint": "Lani",
        "age_group": "young_adult",
        "crowd_tier": "crowd",
        "wardrobe_archetype": "industrial_rig_jumpsuit",
        "faction_theme": "frontier_colony",
        "helmet_mode": "optional",
        "height_cm": 172.0,
        "body_shape": {"masculine_feminine": 0.72, "fat": 0.24, "muscularity": 0.58},
        "build": {"chest": 0.50, "waist": 0.40, "hips": 0.50, "shoulder": 0.54, "limb": 0.54},
        "skin": {"melanin": 0.54, "redness": 0.46, "roughness": 0.56},
        "eyes": {"pattern": 3, "primary": (0.32, 0.24, 0.12), "secondary": (0.48, 0.38, 0.18), "balance": 0.52},
        "face": {"jaw": 0.06, "cheek": 0.38, "brow": 0.04, "nose": 0.08, "chin": 0.04, "eye_w": 0.16},
        "beard": False,
    },

    # -------------------------------------------------------------------------
    # CIVIC, TRADE & CITY LIFE (10)
    # -------------------------------------------------------------------------
    {
        "name": "trader",
        "category": "civic_trade_city",
        "seed": 404,
        "preset_hint": "Zuri",
        "age_group": "mid_career",
        "crowd_tier": "named_npc",
        "wardrobe_archetype": "frontier_spacer_jacket",
        "faction_theme": "free_merchants",
        "helmet_mode": "none",
        "height_cm": 173.0,
        "body_shape": {"masculine_feminine": 0.80, "fat": 0.40, "muscularity": 0.44},
        "build": {"chest": 0.54, "waist": 0.56, "hips": 0.55, "shoulder": 0.50, "limb": 0.46},
        "skin": {"melanin": 0.78, "redness": 0.32, "roughness": 0.44},
        "eyes": {"pattern": 3, "primary": (0.24, 0.15, 0.08), "secondary": (0.38, 0.26, 0.12), "balance": 0.58},
        "face": {"jaw": -0.10, "cheek": 0.42, "brow": -0.22, "nose": 0.22, "chin": -0.08, "eye_w": 0.24},
        "beard": False,
    },
    {
        "name": "merchant",
        "category": "civic_trade_city",
        "seed": 1010,
        "preset_hint": "Sook-ja",
        "age_group": "elder",
        "crowd_tier": "named_npc",
        "wardrobe_archetype": "concord_civic_coat",
        "faction_theme": "meridian_civic",
        "helmet_mode": "none",
        "height_cm": 168.0,
        "body_shape": {"masculine_feminine": 0.78, "fat": 0.52, "muscularity": 0.34},
        "build": {"chest": 0.60, "waist": 0.64, "hips": 0.62, "shoulder": 0.52, "limb": 0.50},
        "skin": {"melanin": 0.62, "redness": 0.45, "roughness": 0.46},
        "eyes": {"pattern": 1, "primary": (0.38, 0.28, 0.12), "secondary": (0.24, 0.18, 0.09), "balance": 0.52},
        "face": {"jaw": 0.12, "cheek": 0.45, "brow": -0.18, "nose": 0.18, "chin": -0.05, "eye_w": 0.20},
        "beard": False,
    },
    {
        "name": "senate_aide",
        "category": "civic_trade_city",
        "seed": 2222,
        "preset_hint": "Celeste",
        "age_group": "young_adult",
        "crowd_tier": "named_npc",
        "wardrobe_archetype": "concord_civic_coat",
        "faction_theme": "meridian_civic",
        "helmet_mode": "none",
        "height_cm": 175.0,
        "body_shape": {"masculine_feminine": 0.88, "fat": 0.18, "muscularity": 0.32},
        "build": {"chest": 0.40, "waist": 0.30, "hips": 0.46, "shoulder": 0.42, "limb": 0.36},
        "skin": {"melanin": 0.20, "redness": 0.36, "roughness": 0.36},
        "eyes": {"pattern": 0, "primary": (0.24, 0.52, 0.64), "secondary": (0.42, 0.58, 0.46), "balance": 0.46},
        "face": {"jaw": -0.26, "cheek": 0.34, "brow": -0.20, "nose": -0.14, "chin": -0.18, "eye_w": 0.22},
        "beard": False,
    },
    {
        "name": "medbay_medic",
        "category": "civic_trade_city",
        "seed": 2323,
        "preset_hint": "Grace",
        "age_group": "mid_career",
        "crowd_tier": "named_npc",
        "wardrobe_archetype": "concord_flightsuit_pilot",
        "faction_theme": "concord_medical",
        "helmet_mode": "none",
        "height_cm": 165.0,
        "body_shape": {"masculine_feminine": 0.86, "fat": 0.28, "muscularity": 0.40},
        "build": {"chest": 0.44, "waist": 0.38, "hips": 0.48, "shoulder": 0.44, "limb": 0.42},
        "skin": {"melanin": 0.84, "redness": 0.30, "roughness": 0.42},
        "eyes": {"pattern": 3, "primary": (0.18, 0.12, 0.07), "secondary": (0.30, 0.20, 0.10), "balance": 0.64},
        "face": {"jaw": -0.18, "cheek": 0.38, "brow": -0.16, "nose": 0.16, "chin": -0.12, "eye_w": 0.26},
        "beard": False,
    },
    {
        "name": "meridian_citizen_a",
        "category": "civic_trade_city",
        "seed": 2424,
        "preset_hint": "Lorenzo",
        "age_group": "mid_career",
        "crowd_tier": "crowd",
        "wardrobe_archetype": "concord_civic_coat",
        "faction_theme": "meridian_civic",
        "helmet_mode": "none",
        "height_cm": 177.0,
        "body_shape": {"masculine_feminine": 0.22, "fat": 0.32, "muscularity": 0.48},
        "build": {"chest": 0.54, "waist": 0.46, "hips": 0.48, "shoulder": 0.56, "limb": 0.48},
        "skin": {"melanin": 0.36, "redness": 0.40, "roughness": 0.40},
        "eyes": {"pattern": 7, "primary": (0.36, 0.28, 0.16), "secondary": (0.24, 0.36, 0.22), "balance": 0.50},
        "face": {"jaw": 0.22, "cheek": 0.28, "brow": 0.06, "nose": 0.14, "chin": 0.18, "eye_w": 0.08},
        "beard": True,
    },
    {
        "name": "meridian_citizen_b",
        "category": "civic_trade_city",
        "seed": 2525,
        "preset_hint": "Aera",
        "age_group": "young_adult",
        "crowd_tier": "crowd",
        "wardrobe_archetype": "concord_civic_coat",
        "faction_theme": "meridian_civic",
        "helmet_mode": "none",
        "height_cm": 162.0,
        "body_shape": {"masculine_feminine": 0.90, "fat": 0.26, "muscularity": 0.36},
        "build": {"chest": 0.42, "waist": 0.36, "hips": 0.50, "shoulder": 0.38, "limb": 0.38},
        "skin": {"melanin": 0.26, "redness": 0.38, "roughness": 0.38},
        "eyes": {"pattern": 2, "primary": (0.22, 0.16, 0.10), "secondary": (0.38, 0.28, 0.14), "balance": 0.56},
        "face": {"jaw": -0.28, "cheek": 0.40, "brow": -0.22, "nose": -0.18, "chin": -0.20, "eye_w": 0.28},
        "beard": False,
    },
    {
        "name": "bartender",
        "category": "civic_trade_city",
        "seed": 505,
        "preset_hint": "Orlando",
        "age_group": "veteran",
        "crowd_tier": "named_npc",
        "wardrobe_archetype": "frontier_spacer_jacket",
        "faction_theme": "cantina_independent",
        "helmet_mode": "none",
        "height_cm": 185.0,
        "body_shape": {"masculine_feminine": 0.12, "fat": 0.62, "muscularity": 0.64},
        "build": {"chest": 0.74, "waist": 0.70, "hips": 0.66, "shoulder": 0.72, "limb": 0.66},
        "skin": {"melanin": 0.48, "redness": 0.48, "roughness": 0.56},
        "eyes": {"pattern": 4, "primary": (0.42, 0.32, 0.14), "secondary": (0.24, 0.28, 0.16), "balance": 0.50},
        "face": {"jaw": 0.50, "cheek": 0.36, "brow": 0.15, "nose": 0.30, "chin": 0.26, "eye_w": -0.14},
        "beard": True,
    },
    {
        "name": "traveller",
        "category": "civic_trade_city",
        "seed": 606,
        "preset_hint": "Vivian",
        "age_group": "young_adult",
        "crowd_tier": "crowd",
        "wardrobe_archetype": "frontier_spacer_jacket",
        "faction_theme": "free_merchants",
        "helmet_mode": "none",
        "height_cm": 166.0,
        "body_shape": {"masculine_feminine": 0.86, "fat": 0.20, "muscularity": 0.42},
        "build": {"chest": 0.38, "waist": 0.34, "hips": 0.42, "shoulder": 0.40, "limb": 0.38},
        "skin": {"melanin": 0.18, "redness": 0.40, "roughness": 0.40},
        "eyes": {"pattern": 5, "primary": (0.42, 0.56, 0.66), "secondary": (0.26, 0.36, 0.44), "balance": 0.52},
        "face": {"jaw": -0.32, "cheek": 0.28, "brow": -0.25, "nose": -0.22, "chin": -0.24, "eye_w": 0.26},
        "beard": False,
    },
    {
        "name": "raider",
        "category": "civic_trade_city",
        "seed": 1212,
        "preset_hint": "Mikel",
        "age_group": "mid_career",
        "crowd_tier": "crowd",
        "wardrobe_archetype": "arden_marine_armor",
        "faction_theme": "frontier_outlaws",
        "helmet_mode": "optional",
        "height_cm": 184.0,
        "body_shape": {"masculine_feminine": 0.10, "fat": 0.22, "muscularity": 0.78},
        "build": {"chest": 0.66, "waist": 0.44, "hips": 0.48, "shoulder": 0.72, "limb": 0.68},
        "skin": {"melanin": 0.36, "redness": 0.50, "roughness": 0.66},
        "eyes": {"pattern": 4, "primary": (0.50, 0.38, 0.14), "secondary": (0.28, 0.20, 0.10), "balance": 0.64},
        "face": {"jaw": 0.48, "cheek": -0.15, "brow": 0.46, "nose": 0.32, "chin": 0.38, "eye_w": -0.22},
        "beard": True,
    },
    {
        "name": "smuggler",
        "category": "civic_trade_city",
        "seed": 2626,
        "preset_hint": "Isaiah",
        "age_group": "mid_career",
        "crowd_tier": "named_npc",
        "wardrobe_archetype": "frontier_spacer_jacket",
        "faction_theme": "frontier_outlaws",
        "helmet_mode": "none",
        "height_cm": 179.0,
        "body_shape": {"masculine_feminine": 0.18, "fat": 0.26, "muscularity": 0.62},
        "build": {"chest": 0.58, "waist": 0.46, "hips": 0.48, "shoulder": 0.62, "limb": 0.58},
        "skin": {"melanin": 0.70, "redness": 0.38, "roughness": 0.54},
        "eyes": {"pattern": 8, "primary": (0.30, 0.22, 0.12), "secondary": (0.48, 0.36, 0.16), "balance": 0.56},
        "face": {"jaw": 0.32, "cheek": 0.24, "brow": 0.22, "nose": 0.18, "chin": 0.26, "eye_w": -0.06},
        "beard": True,
    },
]

CAST = [spec["name"] for spec in CAST_SPECS]


def log(words):
    unreal.log(f"[metahumans] {words}")


def warn(words):
    unreal.log_warning(f"[metahumans] {words}")


def subsystem():
    return unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)


def make(name, preset_hint="", rebuild=False):
    """Creates or loads the MetaHumanCharacter asset for one cast role (duplicating its curated UE 5.8 Preset when available)."""
    path = f"{FOLDER}/MHC_{name}"
    if rebuild and unreal.EditorAssetLibrary.does_asset_exist(path):
        try:
            unreal.EditorAssetLibrary.delete_asset(path)
        except Exception:
            pass
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_asset(path)
    if preset_hint:
        preset_path = f"{OPTIONAL_PRESETS_PATH}/{preset_hint}"
        if unreal.EditorAssetLibrary.does_asset_exist(preset_path):
            dup = unreal.EditorAssetLibrary.duplicate_asset(preset_path, path)
            if dup is not None:
                log(f"{name}: initialized from UE 5.8 bundled Preset '{preset_hint}'")
                return dup
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    return tools.create_asset(
        asset_name=f"MHC_{name}",
        package_path=FOLDER,
        asset_class=unreal.MetaHumanCharacter,
        factory=unreal.new_object(type=unreal.MetaHumanCharacterFactoryNew),
    )


def _enum_members(enum_cls):
    values = []
    if enum_cls is None:
        return values
    for attr in sorted(dir(enum_cls)):
        if attr.startswith("_"):
            continue
        val = getattr(enum_cls, attr, None)
        if isinstance(val, enum_cls):
            values.append(val)
    return values


def _rgb_to_uv(rgb):
    """Maps an RGB iris color tuple (0..1) into UE MetaHuman iris (u, v) palette coordinates."""
    r, g, b = rgb
    mx = max(r, g, b)
    mn = min(r, g, b)
    d = mx - mn
    if d < 1e-5:
        h = 0.0
    elif mx == r:
        h = ((g - b) / d) % 6.0
    elif mx == g:
        h = ((b - r) / d) + 2.0
    else:
        h = ((r - g) / d) + 4.0
    u = (h / 6.0) % 1.0
    v = max(0.05, min(0.95, 1.0 - mx * 0.75))
    return u, v


def apply_eyes(character, spec):
    """Configures distinct iris patterns and colors via UE 5.8 MetaHumanCharacterEyesSettings."""
    eye_spec = spec["eyes"]
    try:
        eyes = getattr(character, "eyes_settings", None)
        if eyes is None:
            eyes = unreal.MetaHumanCharacterEyesSettings()

        pattern_cls = (
            getattr(unreal, "MetaHumanCharacterEyesIrisPattern", None)
            or getattr(unreal, "MetaHumanCharacterEyeIrisPattern", None)
        )
        patterns = _enum_members(pattern_cls)
        chosen_pattern = patterns[eye_spec["pattern"] % len(patterns)] if patterns else None

        p_rgb = eye_spec["primary"]
        s_rgb = eye_spec["secondary"]
        p_u, p_v = _rgb_to_uv(p_rgb)
        s_u, s_v = _rgb_to_uv(s_rgb)
        p_lin = unreal.LinearColor(p_rgb[0], p_rgb[1], p_rgb[2], 1.0)
        s_lin = unreal.LinearColor(s_rgb[0], s_rgb[1], s_rgb[2], 1.0)

        for side_attr in ("eye_left", "eye_right"):
            eye_props = getattr(eyes, side_attr, None)
            if eye_props is None:
                eye_props = unreal.MetaHumanCharacterEyeProperties()
            iris = getattr(eye_props, "iris", None)
            if iris is None:
                iris = unreal.MetaHumanCharacterEyeIrisProperties()

            if chosen_pattern is not None and hasattr(iris, "iris_pattern"):
                iris.iris_pattern = chosen_pattern
            if hasattr(iris, "primary_color_u"):
                iris.primary_color_u = p_u
            if hasattr(iris, "primary_color_v"):
                iris.primary_color_v = p_v
            if hasattr(iris, "secondary_color_u"):
                iris.secondary_color_u = s_u
            if hasattr(iris, "secondary_color_v"):
                iris.secondary_color_v = s_v
            if hasattr(iris, "primary_color"):
                iris.primary_color = p_lin
            if hasattr(iris, "secondary_color"):
                iris.secondary_color = s_lin
            if hasattr(iris, "color_balance"):
                iris.color_balance = eye_spec["balance"]
            if hasattr(iris, "limbus_dark_amount"):
                iris.limbus_dark_amount = 0.45 + 0.04 * (spec["seed"] % 5)

            if hasattr(eye_props, "iris"):
                eye_props.iris = iris
            if hasattr(eyes, side_attr):
                setattr(eyes, side_attr, eye_props)

        if hasattr(character, "eyes_settings"):
            character.eyes_settings = eyes
        sub = subsystem()
        if hasattr(sub, "commit_eyes_settings"):
            sub.commit_eyes_settings(character, eyes)
    except Exception as exc:
        warn(f"{spec['name']}: eyes customization skipped ({exc})")


def apply_skin(character, spec):
    """Applies distinct skin melanin, redness, and roughness if exposed on this engine build."""
    skin_spec = spec["skin"]
    try:
        skin = getattr(character, "skin_settings", None)
        if skin is None and hasattr(unreal, "MetaHumanCharacterSkinSettings"):
            skin = unreal.MetaHumanCharacterSkinSettings()
        if skin is None:
            return
        tone = getattr(skin, "skin", skin)
        if hasattr(tone, "u"):
            tone.u = skin_spec["melanin"]
        if hasattr(tone, "v"):
            tone.v = skin_spec["redness"]
        if hasattr(tone, "roughness_ui"):
            tone.roughness_ui = skin_spec["roughness"]
        elif hasattr(tone, "roughness"):
            tone.roughness = skin_spec["roughness"]
        if hasattr(skin, "skin") and tone is not skin:
            skin.skin = tone
        if hasattr(character, "skin_settings"):
            character.skin_settings = skin
        sub = subsystem()
        if hasattr(sub, "commit_skin_settings"):
            sub.commit_skin_settings(character, skin)
    except Exception as exc:
        warn(f"{spec['name']}: skin customization skipped ({exc})")


def apply_body(character, spec):
    """Sets distinct height, masculine/feminine, fat, muscularity, and torso/limb body constraints (UE 5.8)."""
    sub = subsystem()
    if not hasattr(sub, "get_body_constraints"):
        warn(f"{spec['name']}: get_body_constraints not available; keeping default body")
        return
    try:
        constraints = sub.get_body_constraints(character=character, scale_measurement_ranges_with_height=False)
        build = spec["build"]
        body_shape = spec.get("body_shape", {})
        height_cm = spec["height_cm"]
        updated = []
        for c in constraints:
            cname_raw = str(getattr(c, "name", ""))
            cname = cname_raw.lower()
            lo = getattr(c, "min_measurement", None)
            hi = getattr(c, "max_measurement", None)
            if "height" in cname:
                target = height_cm
                if lo is not None and hi is not None and hi > lo:
                    target = max(lo, min(hi, target))
                if hasattr(c, "target_measurement"):
                    c.target_measurement = target
                if hasattr(c, "is_active"):
                    c.is_active = True
            elif lo is not None and hi is not None and hi > lo:
                ratio = None
                if "masculine" in cname or "feminine" in cname:
                    ratio = body_shape.get("masculine_feminine")
                elif "fat" in cname:
                    ratio = body_shape.get("fat")
                elif "muscular" in cname:
                    ratio = body_shape.get("muscularity")
                elif "chest" in cname or "bust" in cname or "rib" in cname:
                    ratio = build["chest"]
                elif "waist" in cname or "stomach" in cname or "belly" in cname:
                    ratio = build["waist"]
                elif "hip" in cname or "pelvis" in cname or "seat" in cname:
                    ratio = build["hips"]
                elif "shoulder" in cname or "neck" in cname or "back" in cname:
                    ratio = build["shoulder"]
                elif any(k in cname for k in ("arm", "thigh", "calf", "bicep", "forearm", "leg")):
                    ratio = build["limb"]
                if ratio is not None:
                    if hasattr(c, "target_measurement"):
                        c.target_measurement = lo + (hi - lo) * max(0.0, min(1.0, float(ratio)))
                    if hasattr(c, "is_active"):
                        c.is_active = True
            updated.append(c)
        try:
            sub.set_body_constraints(character=character, body_constraints=updated)
        except TypeError:
            sub.set_body_constraints(character, updated)
        if hasattr(sub, "commit_body_state"):
            sub.commit_body_state(character=character)
        # UE 5.8 MetaHumanGenerator wrapper resets the neck seam cleanly after body edits if enabled.
        gen_wrapper = getattr(unreal, "MetaHumanGeneratorSubsystemWrapper", None)
        if gen_wrapper is not None and hasattr(gen_wrapper, "reset_neck_to_body"):
            try:
                gen_wrapper.reset_neck_to_body(character)
            except Exception:
                pass
        log(f"{spec['name']}: body set (height={height_cm:.0f} cm, {len(updated)} constraints)")
    except Exception as exc:
        warn(f"{spec['name']}: body customization skipped ({exc})")


def apply_face_sculpt(character, spec):
    """Applies deterministic per-role facial landmark deltas so every character has a unique face."""
    sub = subsystem()
    if not hasattr(sub, "get_face_landmarks") or not hasattr(sub, "translate_face_landmarks"):
        warn(f"{spec['name']}: face landmark API not available; keeping default face")
        return
    try:
        landmarks = sub.get_face_landmarks(character=character)
        if not landmarks:
            return
        face = spec["face"]
        seed = spec["seed"]
        count = len(landmarks)
        indices = []
        deltas = []
        # Subtle anatomically bounded deltas (in cm) across distributed landmark regions so faces remain natural.
        stride = max(1, count // 18)
        for slot in range(0, count, stride):
            phase = math.sin(seed * 0.73 + slot * 1.17)
            cos_p = math.cos(seed * 0.41 + slot * 0.89)
            frac = slot / max(1, count - 1)
            if frac < 0.25:
                dx = face["jaw"] * 0.35 * phase
                dy = face["chin"] * 0.25 * cos_p
                dz = face["chin"] * 0.20 * phase
            elif frac < 0.50:
                dx = face["cheek"] * 0.32 * phase
                dy = face["nose"] * 0.28 * cos_p
                dz = face["cheek"] * 0.18 * phase
            elif frac < 0.75:
                dx = face["eye_w"] * 0.24 * phase
                dy = face["nose"] * 0.22 * cos_p
                dz = face["brow"] * 0.26 * phase
            else:
                dx = face["brow"] * 0.22 * phase
                dy = face["brow"] * 0.18 * cos_p
                dz = face["brow"] * 0.24 * cos_p
            indices.append(slot)
            deltas.append(unreal.Vector(dx, dy, dz))

        if indices:
            try:
                sub.translate_face_landmarks(character=character, landmark_indices=indices, deltas=deltas)
            except TypeError:
                sub.translate_face_landmarks(character, indices, deltas)
            if hasattr(sub, "commit_face_state"):
                sub.commit_face_state(character=character)
            log(f"{spec['name']}: sculpted {len(indices)} face landmarks")
    except Exception as exc:
        warn(f"{spec['name']}: face sculpting skipped ({exc})")


def _scan_optional_assets(path):
    """Returns sorted asset paths under an optional MetaHuman wardrobe directory."""
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    try:
        registry.scan_paths_synchronous([path])
    except Exception:
        pass
    assets = registry.get_assets_by_path(path, recursive=True)
    if not assets:
        return []
    out = []
    for data in assets:
        obj_path = f"{data.package_name}.{data.asset_name}"
        if obj_path:
            out.append(obj_path)
    out.sort()
    return out


def _try_equip_wardrobe(character, slot_name, asset_paths, seed):
    """Adds and selects one deterministic optional wardrobe item on the character's internal collection."""
    if not asset_paths:
        return False
    chosen_path = asset_paths[seed % len(asset_paths)]
    wardrobe_asset = unreal.load_asset(chosen_path)
    if wardrobe_asset is None:
        return False
    collection = getattr(character, "internal_collection", None)
    if collection is None:
        return False
    try:
        added = collection.try_add_item_from_wardrobe_item(slot_name, wardrobe_asset)
        item_key = added[1] if isinstance(added, tuple) and len(added) > 1 else added
        default_instance = getattr(collection, "default_instance", None)
        if default_instance is not None and item_key:
            try:
                default_instance.try_add_slot_selection(slot_name, item_key)
            except TypeError:
                default_instance.try_add_slot_selection(
                    unreal.MetaHumanPipelineSlotSelection(slot_name=slot_name, selected_item=item_key)
                )
        return True
    except Exception as exc:
        warn(f"wardrobe slot '{slot_name}' equip skipped ({exc})")
        return False


def apply_optional_wardrobe(character, spec, catalog, keep_default_clothing=True):
    """Applies optional grooms (hair, eyebrows, beards, mustaches, eyelashes) & default UE clothing from Optional Core Data.

    By default, UE's shipped MetaHuman DefaultGarment clothing is KEPT enabled until custom wardrobe is tackled later.
    """
    equipped = []
    seed = spec["seed"]
    for slot_name, assets in catalog["grooms"].items():
        if slot_name in ("Beards", "Mustaches") and not spec.get("beard", False):
            continue
        if slot_name == "Mustaches" and (seed % 3 != 0):
            continue
        if _try_equip_wardrobe(character, slot_name, assets, seed):
            equipped.append(slot_name)
    if keep_default_clothing and catalog["clothing"]:
        if _try_equip_wardrobe(character, "Outfits", catalog["clothing"], seed):
            equipped.append("Outfits")
    if equipped:
        log(f"{spec['name']}: equipped optional grooms/wardrobe ({', '.join(equipped)})")


def configure_viewport_settings(character):
    """Forces hair cards for smooth real-time crowd rendering."""
    try:
        vp = getattr(character, "viewport_settings", None)
        if vp is not None and hasattr(vp, "always_use_hair_cards"):
            vp.always_use_hair_cards = True
            character.viewport_settings = vp
    except Exception as exc:
        warn(f"viewport_settings.always_use_hair_cards skipped ({exc})")


def rig(character):
    """Requests the face rig from Epic's cloud service."""
    request = unreal.MetaHumanCharacterAutoRiggingRequestParams()
    request.blocking = True
    request.report_progress = False
    request.rig_type = unreal.MetaHumanRigType.JOINTS_ONLY
    subsystem().request_auto_rigging(character, request)


def textures(character):
    """Fetches high-resolution skin textures from Epic's cloud service."""
    request = unreal.MetaHumanCharacterTextureRequestParams()
    request.blocking = True
    request.report_progress = False
    subsystem().request_texture_sources(character, request)
    return character.has_high_resolution_textures


def assemble(character):
    """Assembles the character with the OPTIMIZED / MEDIUM pipeline for smooth crowd rendering."""
    params = unreal.MetaHumanCharacterEditorBuildParameters()
    params.pipeline_type = unreal.MetaHumanDefaultPipelineType.OPTIMIZED
    params.pipeline_quality = unreal.MetaHumanQualityLevel.MEDIUM
    params.absolute_build_path = BUILT
    params.common_folder_path = f"{BUILT}/Common"
    params.enable_wardrobe_item_validation = False
    subsystem().build_meta_human(character=character, params=params)


def ensure_default_garment_equipped(character, spec, keep_default_clothing=True):
    """Ensures UE 5.8's shipped DefaultGarment clothing is equipped on the character's Outfits slot."""
    if not keep_default_clothing:
        return
    sub = subsystem()
    col = sub.get_preview_collection(character) if hasattr(sub, "get_preview_collection") else getattr(character, "internal_collection", None)
    if col is None:
        return
    di = getattr(col, "default_instance", None)
    if di is not None and hasattr(di, "get_slot_selection_data"):
        try:
            selections = di.get_slot_selection_data()
            for sel_data in selections:
                sel = getattr(sel_data, "selection", None)
                slot = str(getattr(sel, "slot_name", "")) if sel else ""
                if slot.lower() == "outfits":
                    return  # Preset already carries UE's shipped DefaultGarment!
        except Exception:
            pass
    if unreal.EditorAssetLibrary.does_asset_exist(DEFAULT_GARMENT_WARDROBE_ITEM):
        if _try_equip_wardrobe(character, "Outfits", [DEFAULT_GARMENT_WARDROBE_ITEM], spec["seed"]):
            if hasattr(sub, "on_edit_preview_collection"):
                try:
                    sub.on_edit_preview_collection(character)
                except Exception:
                    pass
            log(f"{spec['name']}: equipped UE shipped WI_DefaultGarment")


def _safe_save_dir(path):
    """Saves dirty packages in path while ignoring benign ControlRig reroute warnings converted by Python bridge."""
    try:
        unreal.EditorAssetLibrary.save_directory(path, only_if_is_dirty=True, recursive=True)
    except RuntimeError as exc:
        warn(f"save_directory({path}) note: {str(exc)[:180]}")


def assemble_local(character, name, quality="Medium"):
    """Assembles the MetaHuman locally via UE 5.8's official legacy Optimized pipeline (no cloud login needed)."""
    if not hasattr(unreal, "SpaceMetaHumanBuilder"):
        raise RuntimeError("USpaceMetaHumanBuilder is not compiled into SpaceGameEditor")
    t0 = time.time()
    try:
        unreal.SpaceMetaHumanBuilder.assemble_local_meta_human(
            character, BUILT, f"MHC_{name}", f"{BUILT}/Common", quality
        )
    except RuntimeError as exc:
        # Benign ControlRig reroute warnings on Common/Face assets are surfaced as RuntimeError by UE Python bridge
        # even after MetaHuman Character assembly succeeded; verify the unpacked Blueprint exists below.
        warn(f"{name}: assemble_local note ({time.time() - t0:.1f}s): {str(exc)[:220]}")
    bp_pkg = f"{BUILT}/MHC_{name}/BP_MHC_{name}"
    if not unreal.EditorAssetLibrary.does_asset_exist(bp_pkg):
        ar = unreal.AssetRegistryHelpers.get_asset_registry()
        ar.scan_paths_synchronous([f"{BUILT}/MHC_{name}"])
        found = ar.get_assets_by_path(f"{BUILT}/MHC_{name}", recursive=True)
        if not found:
            raise RuntimeError(f"local MetaHuman assembly produced no assets under {BUILT}/MHC_{name}")
    log(f"{name}: local UE 5.8 assembly finished in {time.time() - t0:.1f}s")


def mark_compatible_with_mannequin(built_folder):
    """Marks assembled MetaHuman body USkeletons bidirectionally compatible with SK_Mannequin so USpaceAnimInstance drives them."""
    if not unreal.EditorAssetLibrary.does_asset_exist(MANNEQUIN_SKELETON):
        return
    mannequin_skel = unreal.load_asset(MANNEQUIN_SKELETON)
    if mannequin_skel is None:
        return
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    try:
        registry.scan_paths_synchronous([built_folder])
    except Exception:
        pass
    changed_mannequin = False
    for data in registry.get_assets_by_path(built_folder, recursive=True):
        asset_class = str(getattr(data, "asset_class_path", ""))
        if "Skeleton" not in asset_class:
            continue
        asset_name = str(data.asset_name).lower()
        if "face" in asset_name:
            continue
        skel = data.get_asset()
        if skel is not None and hasattr(skel, "add_compatible_skeleton"):
            try:
                skel.add_compatible_skeleton(mannequin_skel)
                mannequin_skel.add_compatible_skeleton(skel)
                changed_mannequin = True
                try:
                    unreal.EditorAssetLibrary.save_loaded_asset(skel, only_if_is_dirty=True)
                except RuntimeError:
                    pass
            except Exception:
                pass
    if changed_mannequin:
        try:
            unreal.EditorAssetLibrary.save_loaded_asset(mannequin_skel, only_if_is_dirty=True)
        except RuntimeError:
            pass


def discover_built_role(spec):
    """Scans /Game/MetaHumans for assembled Blueprint, Body, Face, Grooms, Outfits, Hair, and Garment assets for a role."""
    name = spec["name"]
    archetype = spec["wardrobe_archetype"]
    wardrobe_info = WARDROBE_CATALOG.get(archetype, {})
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    entry = {
        "role": name,
        "category": spec["category"],
        "seed": spec["seed"],
        "preset_hint": spec.get("preset_hint", ""),
        "age_group": spec.get("age_group", "mid_career"),
        "crowd_tier": spec.get("crowd_tier", "crowd"),
        "height_cm": spec["height_cm"],
        "wardrobe_archetype": archetype,
        "wardrobe_glb": wardrobe_info.get("glb", ""),
        "wardrobe_ue_mesh": wardrobe_info.get("ue_mesh", ""),
        "faction_theme": spec["faction_theme"],
        "helmet_mode": spec.get("helmet_mode", "none"),
        "built": False,
        "blueprint": "",
        "body": "",
        "face": "",
        "body_materials": [],
        "face_materials": [],
        "grooms": [],
        "outfits": [],
        "hair": [],
        "garments": [],
    }
    candidate_folders = [f"{BUILT}/MHC_{name}", f"{BUILT}/{name}"]
    for folder in candidate_folders:
        try:
            registry.scan_paths_synchronous([folder])
        except Exception:
            pass
        assets = registry.get_assets_by_path(folder, recursive=True)
        if not assets:
            continue
        for data in assets:
            class_str = str(getattr(data, "asset_class_path", ""))
            asset_name = str(data.asset_name)
            low = asset_name.lower()
            obj_path = f"{data.package_name}.{data.asset_name}"
            if "Blueprint" in class_str and low.startswith("bp_"):
                entry["blueprint"] = obj_path
            elif "SkeletalMesh" in class_str:
                if "face" in low:
                    if not entry["face"] or "lod" not in low:
                        entry["face"] = obj_path
                elif any(tok in low for tok in ("hair", "eyebrow", "brow", "beard", "lash", "mustache", "fuzz")):
                    entry["hair"].append(obj_path)
                elif any(tok in low for tok in ("body", "m_med", "f_med", "m_tal", "f_tal", "m_srt", "f_srt", "nrw", "ovw")):
                    if not entry["body"] or "body" in low:
                        entry["body"] = obj_path
                else:
                    entry["garments"].append(obj_path)
        if entry["blueprint"] and hasattr(unreal, "SpaceMetaHumanBuilder"):
            try:
                bp_desc_raw = unreal.SpaceMetaHumanBuilder.describe_blueprint_parts_json(entry["blueprint"])
                bp_desc = json.loads(bp_desc_raw) if bp_desc_raw else {}
                if bp_desc.get("body"):
                    entry["body"] = bp_desc["body"]
                if bp_desc.get("face"):
                    entry["face"] = bp_desc["face"]
                if bp_desc.get("body_materials"):
                    entry["body_materials"] = bp_desc["body_materials"]
                if bp_desc.get("face_materials"):
                    entry["face_materials"] = bp_desc["face_materials"]
                if bp_desc.get("grooms"):
                    entry["grooms"] = bp_desc["grooms"]
                if bp_desc.get("outfits"):
                    entry["outfits"] = bp_desc["outfits"]
                if bp_desc.get("hair"):
                    entry["hair"] = bp_desc["hair"]
                if bp_desc.get("garments"):
                    entry["garments"] = bp_desc["garments"]
            except Exception as exc:
                warn(f"{name}: describe_blueprint_parts_json skipped ({exc})")
        if entry["body"] or entry["blueprint"]:
            entry["built"] = True
            entry["hair"].sort()
            entry["garments"].sort()
            break
    return entry


def write_cast_manifest():
    """Writes Content/MetaHumans/cast.json so native C++ (SpaceMetaHuman) discovers every built role & wardrobe pairing."""
    manifest = {
        "version": 3,
        "pipeline": "OPTIMIZED",
        "quality": "MEDIUM",
        "clothing_mode": "UE_DEFAULT_GARMENT",
        "role_count": len(CAST_SPECS),
        "wardrobe_catalog": WARDROBE_CATALOG,
        "roles": {},
    }
    built_count = 0
    for spec in CAST_SPECS:
        info = discover_built_role(spec)
        manifest["roles"][spec["name"]] = info
        if info["built"]:
            built_count += 1
    out_dir = os.path.join(unreal.Paths.project_content_dir(), "MetaHumans")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "cast.json")
    with open(out_path, "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2)
    log(f"wrote {out_path} ({built_count}/{len(CAST_SPECS)} roles assembled)")


def build_optional_catalog():
    """Scans Optional Core Data grooms, presets, and clothing once, gracefully logging what is installed."""
    catalog = {"grooms": {}, "clothing": [], "presets": []}
    total_grooms = 0
    for slot, path in OPTIONAL_GROOM_PATHS.items():
        found = _scan_optional_assets(path)
        catalog["grooms"][slot] = found
        total_grooms += len(found)
    catalog["clothing"] = _scan_optional_assets(OPTIONAL_CLOTHING_PATH)
    catalog["presets"] = _scan_optional_assets(OPTIONAL_PRESETS_PATH)
    if total_grooms == 0 and not catalog["clothing"]:
        log(
            "Optional Core Data (grooms/clothing) not installed; characters will use default appearance. "
            "Install MetaHuman Creator Core Data via Epic Games Launcher > UE 5.8 Options (already bundled on UE 5.8.4 Linux)."
        )
    else:
        log(
            f"Optional Core Data found: {total_grooms} groom bindings, "
            f"{len(catalog['presets'])} presets, {len(catalog['clothing'])} clothing assets"
        )
    return catalog


def _parse_role_filter(cmd):
    """Parses optional -MetaHumanRoles=pilot,guard filter from the Unreal command line."""
    for token in cmd.split():
        if token.startswith("-MetaHumanRoles="):
            raw = token.split("=", 1)[1].strip().strip('"').strip("'")
            if raw.lower() == "initial16":
                return set(INITIAL_16_ROLES)
            return {r.strip().lower() for r in raw.split(",") if r.strip()}
    return None


def build(spec, probe, rebuild, catalog, keep_default_clothing=True, use_cloud=False):
    name = spec["name"]
    if not probe and not rebuild and discover_built_role(spec)["built"]:
        log(f"{name}: already assembled under {BUILT}; skipping (pass -MetaHumanRebuild to rebuild)")
        return

    preset_hint = spec.get("preset_hint", "")
    used_preset = bool(preset_hint and unreal.EditorAssetLibrary.does_asset_exist(f"{OPTIONAL_PRESETS_PATH}/{preset_hint}"))
    character = make(name, preset_hint=preset_hint, rebuild=rebuild)
    if character is None:
        raise RuntimeError(f"could not create the character asset for '{name}'")
    if not subsystem().try_add_object_to_edit(character):
        raise RuntimeError(f"could not open '{name}' for editing")
    try:
        configure_viewport_settings(character)
        if used_preset:
            # Curated UE 5.8 Preset already carries artist-grade photoreal face, eyes, skin, body proportions,
            # matching hair/eyebrows/beard/eyelashes grooms, and UE's default shipped DefaultGarment clothing.
            ensure_default_garment_equipped(character, spec, keep_default_clothing=keep_default_clothing)
        else:
            apply_eyes(character, spec)
            apply_skin(character, spec)
            apply_body(character, spec)
            apply_face_sculpt(character, spec)
            apply_optional_wardrobe(character, spec, catalog, keep_default_clothing=keep_default_clothing)

        if probe or use_cloud:
            log(f"{name}: asking Epic's cloud for the face rig")
            rig(character)
            if probe:
                log(f"{name}: the rigging request returned; can be assembled yet: {subsystem().can_build_meta_human(character=character)}")
                return
            log(f"{name}: asking Epic's cloud for the skin textures")
            if not textures(character):
                raise RuntimeError("the textures did not arrive: is the editor signed in to an Epic account?")
            if not subsystem().can_build_meta_human(character=character):
                raise RuntimeError("the character cannot be assembled: the rig or the textures are missing (is the editor signed in to an Epic account?)")
            assemble(character)
        else:
            assemble_local(character, name, quality="Medium")

        _safe_save_dir(f"{BUILT}/MHC_{name}")
        _safe_save_dir(f"{BUILT}/Common")
        mark_compatible_with_mannequin(f"{BUILT}/MHC_{name}")
        mark_compatible_with_mannequin(f"{BUILT}/Common")
        _safe_save_dir(FOLDER)
        log(f"{name}: built under {BUILT}/MHC_{name} (preset={preset_hint or 'custom'}, default_clothing={keep_default_clothing})")
    finally:
        if subsystem().is_object_added_for_editing(character):
            subsystem().remove_object_to_edit(character)
        try:
            unreal.SystemLibrary.collect_garbage()
        except Exception:
            pass


def main():
    cmd = unreal.SystemLibrary.get_command_line()
    probe = any("probe" in arg.lower() for arg in sys.argv) or "MetaHumanProbe" in cmd
    rebuild = any("rebuild" in arg.lower() for arg in sys.argv) or "MetaHumanRebuild" in cmd
    manifest_only = "MetaHumanManifestOnly" in cmd
    use_cloud = "MetaHumanCloud" in cmd
    keep_default_clothing = "MetaHumanSkipDefaultClothing" not in cmd
    role_filter = _parse_role_filter(cmd)

    if manifest_only:
        mark_compatible_with_mannequin(BUILT)
        write_cast_manifest()
        log("done (manifest refreshed)")
        return

    if not hasattr(unreal, "MetaHumanCharacterEditorSubsystem"):
        raise RuntimeError("the MetaHumanCharacter plugin is not enabled")
    catalog = build_optional_catalog()

    if probe:
        targets = CAST_SPECS[:1]
    elif role_filter:
        targets = [s for s in CAST_SPECS if s["name"] in role_filter]
        if not targets:
            raise RuntimeError(f"no cast roles matched -MetaHumanRoles filter: {sorted(role_filter)}")
    else:
        targets = CAST_SPECS

    log(f"building {len(targets)}/{len(CAST_SPECS)} SpaceGame MetaHuman cast roles (local={not use_cloud}, probe={probe}, rebuild={rebuild}, default_clothing={keep_default_clothing})")
    for idx, spec in enumerate(targets, 1):
        log(f"--- [{idx}/{len(targets)}] {spec['name']} (preset={spec.get('preset_hint', '')}) ---")
        build(spec, probe, rebuild, catalog, keep_default_clothing=keep_default_clothing, use_cloud=use_cloud)
        if not probe:
            write_cast_manifest()
    log("done")


try:
    main()
except Exception as error:  # the caller reads the log, so say so there
    unreal.log_error(f"[metahumans] failed: {error}")
    raise
