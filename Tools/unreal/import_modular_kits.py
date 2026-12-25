#!/usr/bin/env python3
"""SpaceGame Master UE 5.8 Editor Python Importer for Nanite Modular Kits & Hero Ships.

Reads SourceAssets/generated/modular_master_registry.json and imports:
  - Tier-1 Shared Micro-Subcomponent Library -> /Game/Art/Modular/MicroKit/
      (micro_kit — 50 parts; plus micro_kit_frontier if present)
  - Tier-2/3 Flagship Production Location Cultures (8 kits) -> /Game/Art/Modular/<culture>/
      (megacity_v3, megacity_v2, military_v3, refinery_v2, shanty_v2,
       homestead_v2, mine_v2, orbital_v2)
  - Approved Hero Ship (wyvern_v45: Standard + Medivac + 13 articulated moving parts)
      -> /Game/Art/Ships/wyvern_v45/
      (archived/experimental ships such as ironclad_hauler & vanguard_corvette are
       excluded by default unless --include-archived or explicitly named via --ships)

For every static mesh:
  1. Enables Nanite (nanite_settings.enabled = True) with automatic 15% Fallback Mesh
     (fallback_target = PERCENT_TRIANGLES, fallback_percent_triangles = 0.15) for
     automatic Mac Metal SM5 / non-Nanite GPU compatibility.
  2. Pairs every Tier-2/3 visual .glb with its matching _c.glb collision mesh (or
     complex-as-simple walkable interior collision) so every doorway, staircase,
     corridor, hangar, room & ship deck is 100% physically navigable by the player capsule.
     Tier-1 micro_kit parts use auto/simple or complex collision without requiring _c.glb.
  3. Maps every Blender/GLB/manifest material slot deterministically to:
       - M_SpaceGame_TieredMaster  (Climate x Wealth x PBR Material Instances)
       - M_SpaceGame_UI_Screen     (4x4 OLED aerospace display atlas)
       - M_SpaceGame_DecalMaster   (signage, stencils, zero-H pad markings)
       - M_SpaceGame_Glass         (translucent Fresnel architectural/canopy glass)
       - M_SpaceGame_Emissive      (Lumen emissive strips, beacons, furnaces, lasers)
       - MI_PBR_ForgedGunmetal     (smooth dark brushed-titanium alias; zero diamond-plate)
  4. Exports UE5 DataTable / HISM / PCG JSON manifests to:
       Content/Data/ModularKits/<culture>_kit.json
       Content/Data/ModularKits/hero_ships_manifest.json

Usage (outside UE5 for full dry-run verification):
  python3 Tools/unreal/import_modular_kits.py --dry-run
  python3 Tools/unreal/import_modular_kits.py --dry-run --cultures micro_kit,megacity_v3,refinery_v2
  python3 Tools/unreal/import_modular_kits.py --dry-run --write-manifests

Usage (inside Unreal Editor 5.8 Python console / UnrealEditor-Cmd -ExecutePythonScript):
  import import_modular_kits
  import_modular_kits.import_all()
  import_modular_kits.import_all(cultures=["micro_kit", "megacity_v3", "military_v3"])
"""

from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import struct
import sys
import tempfile
from pathlib import Path
from typing import Any

try:
    import unreal
except ImportError:
    unreal = None

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
REGISTRY_PATH = PROJECT / "SourceAssets" / "generated" / "modular_master_registry.json"
KIT_DATA_DIR = PROJECT / "Content" / "Data" / "ModularKits"

MI_ROOT = "/Game/Materials/PBR/Instances"
IMPORTER_VERSION = "ue58_nanite_v7_opaque_glass_split"
DEFAULT_NANITE_FALLBACK_PCT = 0.15
PATCHED_GLB_STAGING = Path(tempfile.gettempdir()) / "sg_patched_glbs"

_ASSETS_DIR = PROJECT / "Tools" / "assets"
if str(_ASSETS_DIR) not in sys.path:
    sys.path.insert(0, str(_ASSETS_DIR))
from flatten_glb import flatten_multinode_glb  # noqa: E402

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import keep_until_saved  # noqa: E402


# ---------------------------------------------------------------------------
# Deterministic Material Slot -> UE5 Material Instance Mapper (All 450+ Slots)
# ---------------------------------------------------------------------------

UNMAPPED_SENTINEL = "__UNMAPPED_FALLBACK__"


def resolve_material_instance_path(
    slot_name: str,
    culture: str = "",
    default_mi: str = f"{MI_ROOT}/MI_PBR_BrushedTitanium",
) -> str:
    """Maps any Blender/GLB/manifest material slot name cleanly to a canonical SpaceGame UE5 MI."""
    s = slot_name.strip().lower()
    c = culture.strip().lower()
    # Guard against substring collisions: "teal" inside "stealth", "light_" inside "flight_"!
    s_no_stealth = s.replace("stealth", "")
    s_no_flight = s.replace("flight_", "")
    is_shrike = "shrike" in c or "shk55" in s
    is_capital_ship = any(k in c for k in ("bastion", "citadel", "aurelian_concord")) or s.startswith(("aw_", "aw3_"))

    # 0. Explicit 1:1 canonical MIs for Port Meridian Conforming Flat-Terrace Seam-Plazas Kit (`mer_*`)
    _mer_seam_map = {
        "mer_plaza_granite": f"{MI_ROOT}/MI_PBR_SealedConcrete",
        "mer_plaza_travertine": f"{MI_ROOT}/MI_PBR_TravertineMarble",
        "mer_limestone_coping": f"{MI_ROOT}/MI_PBR_LimestoneClad",
        "mer_basalt_road": f"{MI_ROOT}/MI_PBR_AsphaltPad",
        "mer_industrial_deck": f"{MI_ROOT}/MI_PBR_ConcreteBrutalist",
        "mer_park_turf": f"{MI_ROOT}/MI_PBR_FoliageGreen",
        "mer_park_soil": f"{MI_ROOT}/MI_PBR_DesertDirt",
        "mer_concrete_retaining": f"{MI_ROOT}/MI_BrutalistConcrete_Temperate_Frontier",
        "mer_retaining_concrete": f"{MI_ROOT}/MI_BrutalistConcrete_Temperate_Frontier",
        "mer_stair_tread": f"{MI_ROOT}/MI_BrutalistConcrete_Temperate_Pristine",
        "mer_maritime_timber": f"{MI_ROOT}/MI_PBR_WeatheredWood",
        "mer_seam_dark": f"{MI_ROOT}/MI_PBR_DarkRecess",
        "mer_titanium_rail": f"{MI_ROOT}/MI_PBR_ForgedGunmetal",
        "mer_metal_trim": f"{MI_ROOT}/MI_PBR_ForgedGunmetal",
        "mer_gold_trim": f"{MI_ROOT}/MI_PBR_CopperBrass",
        "mer_grate_steel": f"{MI_ROOT}/MI_PBR_RustyGrate",
        "mer_emi_warm": f"{MI_ROOT}/MI_Emissive_WarmLantern",
        "mer_emi_warm_step": f"{MI_ROOT}/MI_Emissive_WarmLantern",
        "mer_emi_cyan": f"{MI_ROOT}/MI_Emissive_Cyan",
        # Calm, architecturally harmonized Tier-3 Interior Sliding Door slots (`door_*`)
        # Matches surrounding room wall/wood/steel palette cleanly without harsh chrome glare
        "door_titanium_frame": f"{MI_ROOT}/MI_PBR_DarkSlateMetal",
        "door_dark_slate_panel": f"{MI_ROOT}/MI_BrutalistConcrete_Temperate_Frontier",
        "door_forged_gunmetal": f"{MI_ROOT}/MI_PBR_DarkSlateMetal",
        "door_dark_recess_gasket": f"{MI_ROOT}/MI_PBR_DarkRecess",
        "door_brushed_titanium_grip": f"{MI_ROOT}/MI_PBR_ForgedGunmetal",
        "door_keypad_ui_screen": f"{MI_ROOT}/MI_PBR_DarkRecess",
        "door_emi_cyan": f"{MI_ROOT}/MI_PBR_DarkSlateMetal",
        "door_emi_amber": f"{MI_ROOT}/MI_PBR_CopperBrass",
        "door_adobe_sandstone": f"{MI_ROOT}/MI_PBR_AdobePlaster",
        "door_timber_lintel": f"{MI_ROOT}/MI_PBR_WeatheredWood",
        "door_weathered_iron_panel": f"{MI_ROOT}/MI_PBR_WeatheredWood",
        "door_rusty_kickplate": f"{MI_ROOT}/MI_PBR_WeatheredWood",
        "door_brass_accent": f"{MI_ROOT}/MI_PBR_CopperBrass",
        "door_dark_recess_vent": f"{MI_ROOT}/MI_PBR_DarkRecess",
        "door_emi_warm_amber": f"{MI_ROOT}/MI_PBR_CopperBrass",
        # Universal L_-1 Subterranean Subway Network Kit (`sub_*`)
        "sub_concrete_shell": f"{MI_ROOT}/MI_BrutalistConcrete_Temperate_Frontier",
        "sub_titanium_frame": f"{MI_ROOT}/MI_PBR_BrushedTitanium",
        "sub_rail_steel": f"{MI_ROOT}/MI_PBR_ForgedGunmetal",
        "sub_platform_stone": f"{MI_ROOT}/MI_PBR_LimestoneClad",
        "sub_glass_canopy": f"{MI_ROOT}/MI_PBR_Glass_Tinted",
        "sub_emi_magenta": f"{MI_ROOT}/MI_Emissive_WarmLantern",
        "sub_emi_warm": f"{MI_ROOT}/MI_Emissive_WarmLantern",
        "sub_emi_cyan": f"{MI_ROOT}/MI_Emissive_Cyan",
        # Port Meridian Next V7 Seamless Procedural Ground, Crosswalk, Viaduct & Interchange Chunks (`mn_*`)
        "mn_street_road": f"{MI_ROOT}/MI_PBR_AsphaltPad",
        "mn_street_inter": f"{MI_ROOT}/MI_PBR_AsphaltPad",
        "mn_sidewalk_curb": f"{MI_ROOT}/MI_PBR_LimestoneClad",
        "mn_alley_pave": f"{MI_ROOT}/MI_PBR_WarmSandstone",
        "mn_alley_courtyard": f"{MI_ROOT}/MI_PBR_WarmSandstone",
        "mn_plaza_terrace": f"{MI_ROOT}/MI_BrutalistConcrete_Temperate_Pristine",
        "mn_retaining_wall": f"{MI_ROOT}/MI_BrutalistConcrete_Temperate_Frontier",
        "mn_park_turf": f"{MI_ROOT}/MI_PBR_FoliageGreen",
        "mn_stair_stone": f"{MI_ROOT}/MI_PBR_LimestoneClad",
        "mn_rail_deck": f"{MI_ROOT}/MI_PBR_BrushedTitanium",
        "mn_road_marking": f"{MI_ROOT}/MI_PBR_LimestoneClad",
        "mn_drain_grate": f"{MI_ROOT}/MI_PBR_ForgedGunmetal",
        "mn_interchange_link": f"{MI_ROOT}/MI_PBR_Glass_Tinted",
    }
    for _mk, _mpath in _mer_seam_map.items():
        if s == _mk or s.startswith(_mk + "."):
            return _mpath

    # 1. Bespoke Sci-Fi UI Display Screens (M_SpaceGame_UI_Screen) — zero blank monitors!
    if (
        s.endswith("ui_screen")
        or s.endswith("uiscreen")
        or s == "mk_ui_screen"
        or s.endswith("_ui")
        or s.endswith("_ui_atlas")
    ):
        return f"{MI_ROOT}/MI_UIScreen_AtlasDirect"
    if any(
        k in s
        for k in (
            "mfd",
            "ui_screen",
            "uiscreen",
            "ui_colony",
            "ui_telemetry",
            "screen",
            "display",
            "monitor",
            "terminal",
            "console_ui",
            "telemetry",
            "holo_table",
            "tactical_ui",
            "bridge_ui",
            "exp_map",
            "flightboard",
        )
    ):
        if any(k in s for k in ("security", "cam")):
            return f"{MI_ROOT}/MI_UIScreen_SecurityCam"
        if any(k in s for k in ("radar", "tactical", "defcon", "ops")) or "military" in c or (is_capital_ship and "mfd" in s):
            return f"{MI_ROOT}/MI_UIScreen_MilitaryRadar"
        if any(k in s for k in ("refin", "smelt", "furnace")) or "refinery" in c:
            return f"{MI_ROOT}/MI_UIScreen_Refinery"
        if any(k in s for k in ("bore", "drill", "geo")) or "mine" in c:
            return f"{MI_ROOT}/MI_UIScreen_GeoBore"
        if any(k in s for k in ("hydro", "bio", "dome", "colony")) or "homestead" in c:
            return f"{MI_ROOT}/MI_UIScreen_Hydroponic"
        if any(k in s for k in ("reactor", "core", "power")):
            return f"{MI_ROOT}/MI_UIScreen_ReactorCore"
        if any(k in s for k in ("airlock", "pressure")):
            return f"{MI_ROOT}/MI_UIScreen_Airlock"
        if any(k in s for k in ("cargo", "manifest", "ironclad")):
            return f"{MI_ROOT}/MI_UIScreen_CargoManifest"
        if any(
            k in s
            for k in (
                "flight",
                "nav",
                "hud",
                "cockpit",
                "vgd",
                "wyvern",
                "wyv55",
                "shk55",
                "ui_mfd",
                "display_centre",
            )
        ):
            return f"{MI_ROOT}/MI_UIScreen_FlightHUD"
        if any(k in s for k in ("depart", "port", "transit", "orbital", "flightboard")) or "orbital" in c or "megacity" in c:
            return f"{MI_ROOT}/MI_UIScreen_Departures"
        return f"{MI_ROOT}/MI_UIScreen_StarChart"

    # 2. Surface-domain Illuminated Signage, Stencils, Hull Registry & Landing Pad Tarmac
    is_ship_culture = (
        c.endswith(("_v6", "_v7"))
        or c.startswith("ship_")
        or "exterior_paneling" in c
        or "v7_ext" in c
        or any(sh in c for sh in ("wyvern", "shrike", "halcyon", "bastion", "kestrel", "sovereign", "nightjar", "foundry"))
    )
    if any(k in s for k in ("pad_deck", "pad_surface", "pad_mark", "landing_pad_decal", "scifi_pad")):
        return f"{MI_ROOT}/MI_PBR_PadTarmac"
    if any(k in s for k in ("urban_signage", "urbansignage", "urban_signage_plate", "cdi3_urban_signage_plate", "storefront_sign")):
        return f"{MI_ROOT}/MI_PBR_UrbanSignagePlate"
    if (
        any(k in s for k in ("signage_plate", "signage", "sign_atlas", "stencil", "billboard", "decal_sign", "decal_dark", "_registry"))
        or s.endswith("_sign")
    ):
        # Quiet matte slate on ship interior bulkhead stencils (zero busy decal greeble clutter!).
        if "decal_stencil" in s:
            return f"{MI_ROOT}/MI_PBR_SCInt_WallSlate"
        # Never put outpost "HANGAR BAY 01" building signage plates onto spaceship exterior hull registries!
        if is_ship_culture:
            return f"{MI_ROOT}/MI_PBR_SCGreeble_Trim"
        return f"{MI_ROOT}/MI_PBR_SignagePlate"

    # 3. Translucent Water Pools, Backlit Armored Command Visors & Architectural / Canopy Glass
    if any(k in s for k in ("water_basin", "water_pool", "waterpool", "fountain_water", "water_stream")):
        return f"{MI_ROOT}/MI_PBR_WaterBasin"
    if any(k in s for k in ("visor_amber", "m4_visor_amber")):
        return f"{MI_ROOT}/MI_Emissive_VisorAmber"
    if any(k in s for k in ("visor_cyan", "m4_visor_glass")) or s == "mil45_vesper_visor":
        return f"{MI_ROOT}/MI_Emissive_VisorCyan"
    # Ship cockpit canopies & clear aerospace windshields -> crystal-clear low-glare MI_Glass_CanopyClear!
    if any(k in s for k in ("canopy_glass", "cockpit_glass", "windshield", "canopy_clear")) or (
        is_ship_culture
        and any(
            k in s
            for k in (
                "canopy",
                "glass_clear",
                "clear_glass",
                "glassclear",
                "cockpit_viewport",
            )
        )
    ):
        return f"{MI_ROOT}/MI_Glass_CanopyClear"
    if any(k in s for k in ("glass_clear", "clear_glass", "glassclear", "panoramic_glass", "glass_panoramic", "glass_atrium", "glassatrium", "bio_glass")):
        return f"{MI_ROOT}/MI_Glass_Clear"
    if any(k in s for k in ("glass", "canopy", "viewport", "window_pane", "glazing", "visor", "bottle_")):
        return f"{MI_ROOT}/MI_PBR_Glass_Tinted"

    # 4. Lumen Emissive Strips, Beacons, Illuminated Windows, Furnaces, Lasers & Plasma (M_SpaceGame_Emissive)
    if any(
        k in s_no_flight
        for k in (
            "emissive",
            "_emi_",
            "emi_",
            "_emi",
            "_em_",
            "window_amber",
            "window_glow",
            "window_lit",
            "window_warm",
            "_win_warm",
            "_win_hydro",
            "_day_warm",
            "_day_amber",
            "_day_cyan",
            "_hydro_cyan",
            "_office_lit",
            "slit_lit",
            "light_",
            "lamp",
            "beacon",
            "neon",
            "glow",
            "led",
            "laser",
            "exhaust",
            "holo",
            "furnace",
            "radiator",
            "skybeam",
            "ribbon_",
            "flare_flame",
            "_flare",
            "molten",
            "plasma",
            "crystal_",
            "cryst_",
            "scanner_cyan",
            "strip_cyan",
            "alert_red",
            "nav_red",
            "nav_green",
            "strobe",
            "mil45_vesper_cyan",
            "mil45_vesper_amber",
            "mil45_vesper_warm",
            "mil45_vesper_red",
            "mk_red",
            "lantern_warm",
        )
    ):
        if any(k in s for k in ("red", "crimson", "cherry", "alert", "danger", "furnace", "radiator", "molten", "flare", "laser_red", "ribbon_red", "geothermal")):
            return f"{MI_ROOT}/MI_Emissive_RedAlert"
        if any(k in s for k in ("magenta", "pink")):
            return f"{MI_ROOT}/MI_Emissive_Magenta"
        if any(k in s for k in ("window_amber", "window_glow_warm", "window_lit_warm", "window_warm", "win_warm", "day_warm", "office_lit", "warm", "gold", "emi_white", "lantern", "slit_lit", "worklamp", "emi_flood", "interiorglow")):
            return f"{MI_ROOT}/MI_Emissive_WarmWindow"
        if any(k in s for k in ("amber", "orange", "hazard", "sodium", "beacon", "forge", "strobe", "slag")):
            return f"{MI_ROOT}/MI_Emissive_Amber"
        if any(k in s_no_stealth for k in ("bio_teal", "teal", "hydro")):
            return f"{MI_ROOT}/MI_Emissive_BioTeal"
        if any(k in s for k in ("green", "grow", "emerald")):
            return f"{MI_ROOT}/MI_Emissive_Green"
        if "cyan_holo" in s:
            return f"{MI_ROOT}/MI_Emissive_CyanHolo"
        return f"{MI_ROOT}/MI_Emissive_Cyan"

    # 5. Foliage, Bark, Timber & Organic Planters (NEVER pale grey concrete — AND NEVER goofy wooden outpost walls!)
    if any(k in s for k in ("bark", "conifer_bark", "tree_trunk")):
        return f"{MI_ROOT}/MI_PBR_WarmWood"
    if any(k in s for k in ("cedar", "timber", "wood", "plank", "walnut")):
        if any(tag in c for tag in ("arden_outpost", "homestead", "groundworks", "starport", "military", "refinery", "mine", "cargo")):
            if any(w in s for w in ("boardwalk", "deck", "beam", "trim", "railing", "frame")):
                return f"{MI_ROOT}/MI_PBR_DarkSlateMetal"
            return f"{MI_ROOT}/MI_PBR_ConcreteBrutalist"
        return f"{MI_ROOT}/MI_PBR_WarmWood"
    if any(k in s for k in ("foliage", "needles", "leaf", "plant", "bonsai", "palm", "fern")):
        return f"{MI_ROOT}/MI_PBR_FoliageGreen"
    if any(k in s for k in ("soil", "mulch", "dirt", "gravel", "sand_ground", "sand_drift", "desert_dirt", "regolith")):
        return f"{MI_ROOT}/MI_PBR_DesertDirt"

    # 6. Grates / Catwalks (strictly preserve diamond-plate on rusty_grate)
    if any(k in s for k in ("grate", "catwalk", "floor_grate", "deck_grate", "mesh_floor", "tread")):
        return f"{MI_ROOT}/MI_PBR_RustyGrate"

    # 7. Dark Tarmac Asphalt Aprons & Rubber Hoses / Fenders
    if any(k in s for k in ("asphalt", "tarmac", "apron", "road", "deck_wet", "rubber", "fender", "tire")):
        return f"{MI_ROOT}/MI_PBR_AsphaltPad"

    # 7A. Calm, Uncluttered Star-Citizen Ship Interior Palette (matches BEFORE sc_ext_ exterior armor!)
    # Routes ship interior walls, decks, structural ribs & composite tables to smooth matte SCInt MIs
    # so exterior warship armor 4K panel hatches/rivets NEVER stamp onto interior cabins, tables, or bunks.
    if any(k in s for k in ("int_wall_light", "int_wall_silver", "int_pearl_panel")):
        return f"{MI_ROOT}/MI_PBR_SCInt_WallMatteLight"
    if any(k in s for k in ("int_wall_mid", "int_wall_slate", "int_slate_frame")):
        return f"{MI_ROOT}/MI_PBR_SCInt_WallSlate"
    if any(k in s for k in ("floor_deck_tile", "deck_tile_4k", "floor_titanium_deck", "deck_titanium_plate")):
        return f"{MI_ROOT}/MI_PBR_SCInt_FloorDeckMatte"
    if any(k in s for k in ("int_frame_dark", "int_frame_carbon", "int_charcoal_trim")):
        return f"{MI_ROOT}/MI_PBR_SCInt_StructuralRib"
    if "table_composite" in s:
        return f"{MI_ROOT}/MI_PBR_SCInt_TableWarm"

    # 7B. Photorealistic Dead-Matte 4K Star-Citizen Aerospace Ship & Ship-Kit Palette (ZERO Toy-Orange / ZERO Olive on V6/V7!)
    is_v6_ship = (
        c.endswith(("_v6", "_v7"))
        or "exterior_paneling" in c
        or "v7_ext" in c
        or any(k in s for k in ("sc_ext_", "tyv7_", "vdv7_", "cdv7_", "auv7_"))
    )
    is_varda = any(k in c for k in ("shrike", "kestrel", "nightjar", "varda")) or s.startswith(("shk6_", "shk7_", "kes6_", "kes7_", "njr6_", "njr7_", "va_", "vdv7_"))
    is_aurelian = any(k in c for k in ("sovereign", "foundry", "aurelian")) or s.startswith(("sov6_", "sov7_", "fnd6_", "fnd7_", "aw_", "auv7_"))

    if is_v6_ship:
        if any(k in s for k in ("sc_ext_greeble_trim", "sc_ext_truss_steel", "sc_ext_recess_iron", "greeble_trim", "truss_steel", "recess_iron", "louver_dark", "recess_carbon")):
            return f"{MI_ROOT}/MI_PBR_SCGreeble_Trim"
        if any(k in s for k in ("sc_ext_armor_stripe_blue", "hull_stripe_blue", "stripe_blue", "accent_blue", "polar_blue")):
            return f"{MI_ROOT}/MI_PBR_SCHull_PolarisBlue"
        if any(k in s for k in ("sc_ext_armor_light", "hull_chalk", "armor_chalk", "armor_light", "ceramic_chalk")):
            return f"{MI_ROOT}/MI_PBR_SCHull_AurelianChalk" if is_aurelian else f"{MI_ROOT}/MI_PBR_SCHull_ChalkLight"
        if any(k in s for k in ("sc_ext_armor_slate", "armor_slate", "hull_slate_v7")):
            return f"{MI_ROOT}/MI_PBR_SCHull_HaveGlassStealth" if is_varda else f"{MI_ROOT}/MI_PBR_SCHull_TitaniumSlate"
        if any(k in s for k in ("sc_ext_armor_dark", "armor_dark", "armor_stealth", "armor_gunmetal")):
            return f"{MI_ROOT}/MI_PBR_SCHull_HaveGlassStealth" if is_varda else f"{MI_ROOT}/MI_PBR_SCHull_GunshipDark"
        if "hull_accent_amber" in s:
            return f"{MI_ROOT}/MI_PBR_AccentTeal" if is_shrike else f"{MI_ROOT}/MI_PBR_SCHull_PolarisBlue"
        if any(k in s for k in ("hull_ceramic_white", "hull_pearl_titanium")):
            return f"{MI_ROOT}/MI_PBR_SCHull_AurelianChalk" if is_aurelian else f"{MI_ROOT}/MI_PBR_SCHull_ChalkLight"
        if any(k in s for k in ("hull_gunmetal", "hull_stealth_carbon", "hull_tactical_charcoal")):
            return f"{MI_ROOT}/MI_PBR_SCHull_HaveGlassStealth" if is_varda else f"{MI_ROOT}/MI_PBR_SCHull_GunshipDark"
        if any(k in s for k in ("hull_slate", "hull_obsidian_slate", "hull_naval_slate", "hull_battleship_grey")):
            return f"{MI_ROOT}/MI_PBR_SCHull_HaveGlassStealth" if is_varda else f"{MI_ROOT}/MI_PBR_SCHull_TitaniumSlate"

    if is_shrike:
        if "hull_accent_amber" in s:
            return f"{MI_ROOT}/MI_PBR_AccentTeal"
        if "hull_accent_crimson" in s:
            return f"{MI_ROOT}/MI_PBR_DarkSlateMetal"
        if "hull_ceramic_white" in s:
            return f"{MI_ROOT}/MI_PBR_BrushedTitanium"
    if "hull_accent_amber" in s:
        return f"{MI_ROOT}/MI_PBR_OliveArmor"
    if any(k in s for k in ("pipe_power_amber", "pipe_power_gold", "gold_busbar", "accent_gold")):
        return f"{MI_ROOT}/MI_PBR_CopperBrass"
    if any(k in s for k in ("pipe_coolant_cyan", "pipe_fuel_cobalt", "va_accent_steel_blue", "accent_steel_blue", "accent_cobalt", "accent_deep_teal")):
        return f"{MI_ROOT}/MI_PBR_AccentTeal"
    if "pipe_fuel_red" in s:
        return f"{MI_ROOT}/MI_PBR_AccentRed"
    if any(k in s for k in ("hazard_gold", "accent_warning_ochre")):
        return f"{MI_ROOT}/MI_PBR_HazardYellow"
    if any(
        k in s
        for k in (
            "armor_carbon",
            "hull_stealth_carbon",
            "int_frame_carbon",
            "armor_ram_dark",
            "hull_tactical_charcoal",
            "int_charcoal_trim",
            "titanium_heatblued",
            "dark_iron",
            "recess_iron",
            "greeble_trim",
            "pipe_braid",
        )
    ):
        return f"{MI_ROOT}/MI_PBR_ForgedGunmetal"
    if any(k in s for k in ("window_dark", "blast_soot")):
        return f"{MI_ROOT}/MI_PBR_DarkRecess"
    if "optic_lens" in s:
        return f"{MI_ROOT}/MI_PBR_Glass_Tinted"
    if any(
        k in s
        for k in (
            "hull_slate",
            "hull_obsidian_slate",
            "hull_naval_slate",
            "hull_battleship_grey",
            "int_wall_mid",
            "int_wall_slate",
            "int_slate_frame",
            "floor_deck_tile",
            "deck_tile_4k",
            "floor_titanium_deck",
            "deck_titanium_plate",
            "table_composite",
            "radar_dielectric",
        )
    ):
        return f"{MI_ROOT}/MI_PBR_DarkSlateMetal"
    if any(k in s for k in ("hull_ceramic_white", "hull_pearl_titanium", "int_pearl_panel", "int_wall_light")):
        return f"{MI_ROOT}/MI_PBR_LimestoneClad"
    if any(k in s for k in ("hull_titanium_silver", "int_wall_silver")):
        return f"{MI_ROOT}/MI_PBR_BrushedTitanium"
    if any(k in s for k in ("alcantara", "leather_navy", "fabric_bedding")):
        return f"{MI_ROOT}/MI_PBR_CanvasTarp"

    # 8. Rich Industrial Accents, Port Cranes, Solar Cells, Brass/Copper & Tactical Colors
    if any(k in s for k in ("solar_cell", "solarcell", "solar_pv")):
        return f"{MI_ROOT}/MI_PBR_SolarCell"
    if any(
        k in s
        for k in (
            "crane_amber",
            "crane_orange",
            "pipe_orange",
            "ind_pipe_org",
            "mk_accpaint",
            "accent_orange",
            "accentorange",
            "pod_amber",
            "paint_amber",
            "safety_amber",
            "laneamber",
            "accent_ochre",
            "mining_ochre",
            "ochre_steel",
            "tarp_ochre",
            "livery_amber",
            "plastic_orange",
            "crate_orange",
            "saffron",
            "blossom",
        )
    ):
        return f"{MI_ROOT}/MI_PBR_IndustrialAmber"
    if any(k in s for k in ("hazard_yellow", "hazard_amber", "hazard_stripe", "hazard", "mk_hazyel", "base_hazyel", "tactile_yellow", "int_yellow", "mil45_vesper_accent_paint")):
        return f"{MI_ROOT}/MI_PBR_HazardYellow"
    if any(
        k in s
        for k in (
            "accent_teal",
            "med_teal",
            "scrap_teal",
            "pod_blue",
            "accent_blue",
            "mk_accblue",
            "steel_blue",
            "livery_teal",
            "clinic_teal",
            "dado_teal",
            "shell_teal",
            "arden_sage",
            "bazaar_sage",
            "bazaar_indigo",
            "plastic_blue",
            "crate_blue",
            "cobalt_accent",
        )
    ):
        return f"{MI_ROOT}/MI_PBR_AccentTeal"
    if any(k in s for k in ("accent_red", "accent_livery", "pod_rust", "iron_oxide", "pennant_crimson", "crimson", "valve_red")):
        return f"{MI_ROOT}/MI_PBR_AccentRed"
    if any(k in s for k in ("olive_drab", "olive_armor", "olive_era", "container_olive", "cont_olive", "crate_olive", "olivetrim", "olive_trim")):
        return f"{MI_ROOT}/MI_PBR_OliveArmor"
    if any(k in s for k in ("brass", "copper", "champagne", "brushed_gold", "gold_foil", "bronze", "thermal_gold", "warmmetal", "warm_metal")):
        return f"{MI_ROOT}/MI_PBR_CopperBrass"

    # 9. Deep Dark Recesses, Smooth Forged Gunmetal & Dark Slate Titanium
    if any(k in s for k in ("snow_cap", "frost_cap")):
        return f"{MI_ROOT}/MI_CivicTitanium_Arctic_Pristine"
    if any(k in s for k in ("dark_recess", "darkrecess", "window_recess", "hangar_interior", "mech_recess", "seam_dark", "cable", "mil45_vesper_steel_dark")):
        return f"{MI_ROOT}/MI_PBR_DarkRecess"
    if ("mil45" in s or "military" in c) and "steel_frame" in s:
        return f"{MI_ROOT}/MI_PBR_ForgedGunmetal"
    if ("mil45" in s or "military" in c) and "armor_hull" in s:
        return f"{MI_ROOT}/MI_PBR_DarkSlateMetal"
    if any(
        k in s
        for k in (
            "gunmetal",
            "forged",
            "steel_dark",
            "titanium_dark",
            "armor_dark",
            "armorrib",
            "armor_rib",
            "cast_iron",
            "hull_dark",
            "dark_metal",
            "metal_dark",
            "mech_dark",
            "machinery",
            "hydraulic",
            "piston",
            "frame_dark",
            "dark_frame",
            "interior_dark",
            "obsidian",
            "blast_steel",
            "ind_cast",
            "terrazzo_dark",
            "dark_terrazzo",
            "terrazzodark",
            "dark_marble",
            "neromarquina",
            "dark_basalt",
            "alloydark",
            "alloy_dark",
            "underworldalloy",
            "mk_dark",
            "mk_frame",
            "base_frame",
        )
    ):
        return f"{MI_ROOT}/MI_PBR_ForgedGunmetal"
    if any(
        k in s
        for k in (
            "slate_titanium",
            "slatetitanium",
            "slate_ti",
            "titanium_roof",
            "armor_slate",
            "icebreaker_armor",
            "steel_slate",
            "slate_armor",
            "slate_floor",
            "slatefloor",
            "slate_deck",
            "anodized_slate",
            "wallslate",
            "wall_slate",
            "deckfloor",
            "deck_floor",
            "deckwalk",
            "deck_walk",
            "carbon_slate",
            "charcoal_titanium",
            "precinctnavy",
            "container_slate",
            "cont_slate",
            "steel_frame",
            "steel_truss",
            "steel_weathered",
            "shell_slate",
            "steel_painted",
            "fabric_slate",
            "mk_armor",
            "mk_deck",
        )
    ):
        return f"{MI_ROOT}/MI_PBR_DarkSlateMetal"

    # 10. Architectural Masonry, Sandstone, Plaster, Limestone, Concrete, Rust & Fabric
    is_arden_or_industrial = any(
        tag in c
        for tag in (
            "arden_outpost",
            "starport_town",
            "groundworks",
            "homestead",
            "cargo_hub",
            "military",
            "refinery",
            "mine",
        )
    )
    if any(k in s for k in ("canvas", "tarp", "awning", "burlap", "cloth", "fabric", "blanket", "velvet", "upholstery", "mk_upholst", "cushion", "seat", "harness", "banner", "braided_rope", "rope")):
        if "jakku" in c or s.startswith("jv_"):
            if any(k in s for k in ("burlap", "sack", "rope", "hemp", "jute")):
                return "/Game/Materials/Megascans/Cloth/JakkuTarps/MI_MS_FabricGenericJutePlainWeaveXjviejd"
            if any(k in s for k in ("sandbag", "berm", "olive_canvas")):
                return "/Game/Materials/Megascans/Cloth/JakkuTarps/MI_MS_MilitaryTrenchesDetailSandbagCanvasYdzoagbga"
            return "/Game/Materials/Megascans/Cloth/JakkuTarps/MI_MS_StainedTarpWdipagu"
        return f"{MI_ROOT}/MI_PBR_CanvasTarp"
    if any(k in s for k in ("corrugat", "rust", "scrap", "shanty_metal")):
        # Heavy Arden industrial/mining/military gantries use dark forged titanium cladding (NOT vertical brown wood-like fence planks).
        if is_arden_or_industrial:
            return f"{MI_ROOT}/MI_PBR_ForgedGunmetal"
        return f"{MI_ROOT}/MI_PBR_CorrugatedRust"
    if any(k in s for k in ("sandstone", "travertine", "terracotta", "creamstone", "cream_stone", "paver_stone", "plaza_stone", "tactical_tan", "carved_stone", "ruin_stone", "temple", "stone_plaza", "interior_floor")):
        # Warm orange-tan sandstone blocks belong ONLY on Kharis desert worlds; Arden temperate/frontier outposts use crisp precast architectural limestone/concrete!
        if is_arden_or_industrial:
            return f"{MI_ROOT}/MI_PBR_LimestoneClad"
        return f"{MI_ROOT}/MI_PBR_WarmSandstone"
    if ("desert" in s or "frontier" in c) and "wallupper" in s:
        if is_arden_or_industrial:
            return f"{MI_ROOT}/MI_PBR_ConcreteBrutalist"
        return f"{MI_ROOT}/MI_PBR_WarmPlaster"
    if any(k in s for k in ("plaster_warm", "ceramic_warm", "adobe", "stucco", "mudbrick", "clay", "shell_adobe")):
        if is_arden_or_industrial:
            return f"{MI_ROOT}/MI_PBR_ConcreteBrutalist"
        return f"{MI_ROOT}/MI_PBR_WarmPlaster"
    if any(
        k in s
        for k in (
            "limestone",
            "pearl_cladding",
            "pearl_trim",
            "pearl_shell",
            "pearl_ceramic",
            "pearl_hull",
            "pearlcomposite",
            "shell_pearl",
            "ceramic_white",
            "white_ceramic",
            "aero_white",
            "paint_white",
            "lanewhite",
            "cryo_white",
            "cryo_tank_white",
            "ice_bed",
            "pod_ivory",
            "ivory",
            "marble",
            "terrazzo_light",
            "clinic_floor",
            "ceramic",
            "interior_panel",
            "interior_wall",
            "int_wall",
            "mk_intwall",
            "wallupper",
            "wall_upper",
            "int_plaster",
            "int_liner",
            "interior_cool",
            "interior_warm",
            "interior_sparse",
            "plaster",
            "drywall",
            "white_wall",
        )
    ):
        return f"{MI_ROOT}/MI_PBR_LimestoneClad"
    if any(k in s for k in ("red_cliff", "red_rock", "mesa")):
        return f"{MI_ROOT}/MI_PBR_RedCliffRock"
    if any(k in s for k in ("concrete", "conc_bastion", "mk_conc", "brutalist", "plinth", "foundation", "pier", "viaduct", "bunker", "sidewalk", "curbstone", "station_deck")):
        return f"{MI_ROOT}/MI_PBR_ConcreteBrutalist"
    if any(k in s for k in ("rock", "cliff", "cavern", "basalt", "granite", "ore", "stone")):
        return f"{MI_ROOT}/MI_PBR_CliffRock"
    if any(
        k in s
        for k in (
            "titanium",
            "chrome",
            "metal_bare",
            "brushed_metal",
            "armor_hull",
            "hull_primary",
            "hull_white",
            "corvette",
            "aerospace",
            "cladding",
            "silver",
            "white_hull",
            "salvage_hull_light",
        )
    ):
        return f"{MI_ROOT}/MI_PBR_BrushedTitanium"
    if any(
        k in s_no_stealth
        for k in (
            "steel",
            "painted",
            "hull_",
            "armor_",
            "cargo_",
            "accent",
            "panel",
            "patch_",
            "ochre",
            "teal",
            "int_floor",
            "deck_composite",
        )
    ):
        return f"{MI_ROOT}/MI_PBR_PaintedSteel"

    return default_mi


def classify_material_family(mi_path: str) -> str:
    """Categorizes a resolved MI path into its SpaceGame Master Material family."""
    name = mi_path.rsplit("/", 1)[-1]
    if name.startswith("MI_UIScreen_"):
        return "M_SpaceGame_UI_Screen"
    if name.startswith("MI_Decal_") or name in ("MI_PBR_SignagePlate", "MI_PBR_UrbanSignagePlate"):
        return "M_SpaceGame_SignageSurface"
    if name == "MI_PBR_PadTarmac":
        return "M_SpaceGame_PadSurface"
    if name.startswith("MI_Glass_") or name in ("MI_PBR_Glass_Tinted", "MI_PBR_WaterBasin"):
        return "M_SpaceGame_Glass"
    if name.startswith("MI_Emissive_"):
        return "M_SpaceGame_Emissive"
    if name == "MI_PBR_ForgedGunmetal":
        return "MI_PBR_ForgedGunmetal"
    return "M_SpaceGame_TieredMaster"


# ---------------------------------------------------------------------------
# Manifest-Driven GLB Multi-Material Slot Lookup & glTF 2.0 Patcher
# ---------------------------------------------------------------------------

def read_glb_material_slots(glb_path: Path) -> list[str]:
    """Reads embedded glTF 2.0 material slot names directly from a .glb file's JSON chunk.

    Returns an empty list for legacy PLACEHOLDER GLBs that carry no embedded materials array.
    """
    if not glb_path or not glb_path.exists():
        return []
    try:
        # Reading slots for a whole city only requires the JSON chunk, even
        # for multi-million-triangle ground meshes.
        with glb_path.open("rb") as stream:
            magic, _, _, json_len, json_type = struct.unpack("<4sIII4s", stream.read(20))
            if magic != b"glTF" or json_type != b"JSON" or json_len + 20 > glb_path.stat().st_size:
                return []
            j = json.loads(stream.read(json_len))
        mats = j.get("materials") or []
        if not mats:
            return []
        return [str(m.get("name", f"mat_{i}")) for i, m in enumerate(mats)]
    except Exception:
        return []


def build_manifest_slot_lookup() -> dict[str, tuple[Path, list[str]]]:
    """Maps part_id -> (source_glb_path, ordered_material_slot_names) across all kit manifests
    (supporting both list-based v3 manifests AND dict-based v2 component manifests)."""
    lookup: dict[str, tuple[Path, list[str]]] = {}
    manifest_files: list[Path] = []
    loc_kit_root = PROJECT / "SourceAssets" / "generated" / "loc_kit"
    if loc_kit_root.exists():
        manifest_files.extend(sorted(loc_kit_root.glob("*/*manifest*.json")))
        manifest_files.extend(sorted(loc_kit_root.glob("*/*components*.json")))
    ship_kit_root = PROJECT / "SourceAssets" / "generated" / "ship_kits"
    if ship_kit_root.exists():
        manifest_files.extend(sorted(ship_kit_root.glob("*/*manifest*.json")))
    meridian_mf = PROJECT / "SourceAssets" / "generated" / "cities" / "arden_meridian" / "meridian_landmarks_manifest.json"
    if meridian_mf.exists():
        manifest_files.append(meridian_mf)

    for mf in manifest_files:
        try:
            data = json.loads(mf.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(data, dict):
            continue
        for key in ("modules", "parts", "variants", "components", "landmarks"):
            raw_items = data.get(key)
            if isinstance(raw_items, dict):
                items = [
                    ({"id": k, **v} if isinstance(v, dict) else v)
                    for k, v in raw_items.items()
                ]
            elif isinstance(raw_items, list):
                items = raw_items
            else:
                continue
            for item in items:
                if not isinstance(item, dict):
                    continue
                slots = (
                    item.get("glb_materials")
                    or item.get("materials")
                    or item.get("material_slots")
                    or item.get("slots")
                )
                if not isinstance(slots, list) or not slots:
                    continue
                pid = item.get("id") or item.get("name")
                if not pid:
                    continue
                glb_rel = item.get("visual_glb") or item.get("mesh_file") or item.get("glb") or f"{pid}.glb"
                glb_path = (PROJECT / glb_rel) if str(glb_rel).startswith("SourceAssets/") else (mf.parent / glb_rel)
                if not glb_path.exists():
                    alt = mf.parent / f"{pid}.glb"
                    if alt.exists():
                        glb_path = alt
                if glb_path.exists():
                    lookup[pid] = (glb_path, [str(s) for s in slots])
    return lookup


def prepare_multimat_glb(glb_path: Path, part_id: str, slot_names: list[str] | None) -> Path:
    """Prepares a GLB for lossless single-StaticMesh UE 5.8 Interchange import:
    1. If the GLB has multiple glTF meshes or nodes (e.g. 50-part hero ships or multi-node macro
       architecture), losslessly flattens all node transforms & merges primitives by material into
       ONE single mesh & ONE identity node so UE 5.8 never splits or drops sub-objects!
    2. If a single-mesh GLB was exported with Blender export_materials='PLACEHOLDER' (0 materials,
       N primitives), injects the exact N named materials so UE 5.8 preserves all N material slots."""
    if not glb_path.exists():
        return glb_path
    raw = glb_path.read_bytes()
    if len(raw) < 20 or raw[:4] != b"glTF":
        return glb_path
    json_len, json_type = struct.unpack_from("<II", raw, 12)
    if json_type != 0x4E4F534A:  # 'JSON'
        return glb_path
    j = json.loads(raw[20 : 20 + json_len].decode("utf-8"))

    # Case 1: Multi-node or multi-mesh GLB -> flatten losslessly to 1 unified mesh with 1 prim per material
    if len(j.get("meshes", [])) > 1 or len(j.get("nodes", [])) > 1:
        PATCHED_GLB_STAGING.mkdir(parents=True, exist_ok=True)
        out_path = PATCHED_GLB_STAGING / f"{part_id}_flat.glb"
        st = flatten_multinode_glb(
            glb_path,
            out_path,
            mesh_name=part_id,
            slot_names_override=slot_names,
            strip_textures=True,
        )
        if unreal is not None:
            unreal.log(
                f"[SpaceGame Importer]   Flattened multi-node GLB {part_id}: "
                f"prims {st['primitives_in']}->{st['primitives_out']}, "
                f"tris={st['triangles']:,}, mats={st['materials']}, "
                f"bounds={st['bounds_min']}..{st['bounds_max']}"
            )
        return out_path

    if not slot_names or j.get("materials"):
        return glb_path  # Already single-mesh and carries named glTF materials!

    prims: list[dict[str, Any]] = []
    for mesh in j.get("meshes", []):
        prims.extend(mesh.get("primitives", []))
    if len(prims) != len(slot_names):
        return glb_path  # Safety: never guess if primitive count differs!

    j["materials"] = [
        {
            "name": name,
            "pbrMetallicRoughness": {
                "baseColorFactor": [0.5, 0.5, 0.5, 1.0],
                "metallicFactor": 0.0,
                "roughnessFactor": 0.7,
            },
        }
        for name in slot_names
    ]
    for idx, prim in enumerate(prims):
        prim["material"] = idx

    new_json = json.dumps(j, separators=(",", ":")).encode("utf-8")
    pad = (-len(new_json)) % 4
    if pad:
        new_json += b" " * pad
    rest = raw[20 + json_len :]
    total_len = 12 + 8 + len(new_json) + len(rest)

    PATCHED_GLB_STAGING.mkdir(parents=True, exist_ok=True)
    out_path = PATCHED_GLB_STAGING / f"{part_id}.glb"
    header = struct.pack("<4sIIII", b"glTF", 2, total_len, len(new_json), 0x4E4F534A)
    out_path.write_bytes(header + new_json + rest)
    return out_path


_TRANSLUCENT_SHIP_GLASS_MI_NAMES: frozenset[str] = frozenset(
    {
        "MI_Glass_CanopyClear",
        "MI_Glass_Clear",
        "MI_PBR_Glass_Tinted",
        "M_SpaceGame_Glass",
    }
)
_TRANSLUCENT_SHIP_SLOT_TOKENS: tuple[str, ...] = (
    "glass_clear",
    "canopy_glass",
    "canopy_gold_glass",
    "bridge_glass_smoked",
    "glass_smoked",
    "glass_sapphire",
    "optic_lens",
)


def is_translucent_ship_material_slot(
    slot_name: str,
    culture: str = "",
    default_mi: str = f"{MI_ROOT}/MI_PBR_BrushedTitanium",
) -> bool:
    """Returns True strictly for BLEND_Translucent glass/lens ship slots that would disqualify UE 5.8 Nanite.

    Opaque metallic/stealth materials such as `MI_PBR_SCHull_HaveGlassStealth` explicitly return False.
    """
    mi_path = resolve_material_instance_path(slot_name, culture=culture, default_mi=default_mi)
    mi_short = mi_path.rsplit("/", 1)[-1]
    if mi_short in _TRANSLUCENT_SHIP_GLASS_MI_NAMES or classify_material_family(mi_path) == "M_SpaceGame_Glass":
        return True
    s_low = slot_name.strip().lower()
    if any(tok in s_low for tok in _TRANSLUCENT_SHIP_SLOT_TOKENS):
        return True
    return False


def _glb_prim_triangle_count(gltf: dict[str, Any], prim: dict[str, Any]) -> int:
    """Computes exact triangle count for a glTF 2.0 triangle primitive (mode == 4)."""
    if int(prim.get("mode", 4)) != 4:
        return 0
    accessors = gltf.get("accessors", [])
    if "indices" in prim:
        acc_idx = int(prim["indices"])
        if 0 <= acc_idx < len(accessors):
            return int(accessors[acc_idx].get("count", 0)) // 3
        return 0
    pos_idx = prim.get("attributes", {}).get("POSITION")
    if pos_idx is not None and 0 <= int(pos_idx) < len(accessors):
        return int(accessors[int(pos_idx)].get("count", 0)) // 3
    return 0


def _write_compacted_glb_subset(
    src_gltf: dict[str, Any],
    src_bin: memoryview,
    prims: list[dict[str, Any]],
    out_path: Path,
    mesh_name: str,
) -> dict[str, Any]:
    """Writes a self-contained, 4-byte-aligned glTF 2.0 binary GLB containing ONLY `prims`.

    Uses pure Python stdlib (`struct` + `json`) to compact materials, accessors, bufferViews, and
    the BIN chunk so opaque Nanite ships carry ZERO translucent slots and companion `_glass` GLBs
    stay lightweight (~KB instead of duplicating the 35 MB ship buffer).
    """
    src_mats = src_gltf.get("materials") or []
    src_accs = src_gltf.get("accessors") or []
    src_bvs = src_gltf.get("bufferViews") or []

    mat_remap: dict[int, int] = {}
    new_mats: list[dict[str, Any]] = []
    acc_remap: dict[int, int] = {}
    new_accs: list[dict[str, Any]] = []
    bv_remap: dict[int, int] = {}
    new_bvs: list[dict[str, Any]] = []
    new_bin = bytearray()

    def _copy_bv(old_bv_idx: int) -> int:
        if old_bv_idx in bv_remap:
            return bv_remap[old_bv_idx]
        bv = dict(src_bvs[old_bv_idx])
        old_off = int(bv.get("byteOffset", 0))
        length = int(bv["byteLength"])
        while len(new_bin) % 4 != 0:
            new_bin.append(0)
        new_off = len(new_bin)
        new_bin.extend(src_bin[old_off : old_off + length])
        bv["buffer"] = 0
        bv["byteOffset"] = new_off
        bv["byteLength"] = length
        new_idx = len(new_bvs)
        new_bvs.append(bv)
        bv_remap[old_bv_idx] = new_idx
        return new_idx

    def _copy_acc(old_acc_idx: int) -> int:
        if old_acc_idx in acc_remap:
            return acc_remap[old_acc_idx]
        acc = dict(src_accs[old_acc_idx])
        if "bufferView" in acc:
            acc["bufferView"] = _copy_bv(int(acc["bufferView"]))
        if "sparse" in acc and isinstance(acc["sparse"], dict):
            sp = dict(acc["sparse"])
            if "indices" in sp and isinstance(sp["indices"], dict) and "bufferView" in sp["indices"]:
                sp_i = dict(sp["indices"])
                sp_i["bufferView"] = _copy_bv(int(sp_i["bufferView"]))
                sp["indices"] = sp_i
            if "values" in sp and isinstance(sp["values"], dict) and "bufferView" in sp["values"]:
                sp_v = dict(sp["values"])
                sp_v["bufferView"] = _copy_bv(int(sp_v["bufferView"]))
                sp["values"] = sp_v
            acc["sparse"] = sp
        new_idx = len(new_accs)
        new_accs.append(acc)
        acc_remap[old_acc_idx] = new_idx
        return new_idx

    new_prims: list[dict[str, Any]] = []
    tri_total = 0
    for prim in prims:
        tri_total += _glb_prim_triangle_count(src_gltf, prim)
        np_item: dict[str, Any] = {"mode": int(prim.get("mode", 4))}
        new_attrs: dict[str, int] = {}
        for attr_name, old_ai in prim.get("attributes", {}).items():
            new_attrs[attr_name] = _copy_acc(int(old_ai))
        np_item["attributes"] = new_attrs
        if "indices" in prim:
            np_item["indices"] = _copy_acc(int(prim["indices"]))
        if "material" in prim:
            old_mi = int(prim["material"])
            if old_mi not in mat_remap:
                mat_remap[old_mi] = len(new_mats)
                if 0 <= old_mi < len(src_mats):
                    new_mats.append(dict(src_mats[old_mi]))
                else:
                    new_mats.append(
                        {
                            "name": f"mat_{old_mi}",
                            "pbrMetallicRoughness": {
                                "baseColorFactor": [0.5, 0.5, 0.5, 1.0],
                                "metallicFactor": 0.0,
                                "roughnessFactor": 0.7,
                            },
                        }
                    )
            np_item["material"] = mat_remap[old_mi]
        new_prims.append(np_item)

    while len(new_bin) % 4 != 0:
        new_bin.append(0)

    out_gltf: dict[str, Any] = {
        "asset": {"version": "2.0", "generator": "SpaceGame UE5.8 Opaque/Glass GLB Splitter"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": mesh_name, "mesh": 0}],
        "meshes": [{"name": mesh_name, "primitives": new_prims}],
        "materials": new_mats,
        "accessors": new_accs,
        "bufferViews": new_bvs,
        "buffers": [{"byteLength": len(new_bin)}],
    }
    json_bytes = json.dumps(out_gltf, separators=(",", ":")).encode("utf-8")
    pad = (-len(json_bytes)) % 4
    if pad:
        json_bytes += b" " * pad

    total_len = 12 + 8 + len(json_bytes) + 8 + len(new_bin)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("wb") as fh:
        fh.write(struct.pack("<4sII", b"glTF", 2, total_len))
        fh.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        fh.write(json_bytes)
        fh.write(struct.pack("<II", len(new_bin), 0x004E4942))
        fh.write(new_bin)

    return {
        "path": str(out_path),
        "triangles": tri_total,
        "primitives": len(new_prims),
        "slots": [str(m.get("name", f"mat_{i}")) for i, m in enumerate(new_mats)],
        "bytes": total_len,
    }


def split_v7_glb_opaque_and_glass(
    glb_path: Path | str,
    out_opaque_glb: Path | str,
    out_glass_glb: Path | str,
    *,
    culture: str = "",
    default_mi: str = f"{MI_ROOT}/MI_PBR_BrushedTitanium",
    slot_names_override: list[str] | None = None,
) -> dict[str, Any]:
    """Splits a hero ship `.glb` losslessly into a 100%-opaque Nanite GLB and a translucent glass overlay GLB.

    Handles both multi-node / multi-mesh Blender GLBs (flattening all node transforms first into a
    canonical single-mesh / single-identity-node representation so opaque and glass share exact
    0.000 mm origin parity) and already-flattened single-mesh GLBs using pure Python stdlib
    (`struct` + `json`). Every primitive is routed to either `out_opaque_glb` or `out_glass_glb`
    with exact triangle conservation (`opaque_triangles + glass_triangles == orig_triangles`) and
    ZERO translucent material slots remaining in `out_opaque_glb`.
    """
    src_path = Path(glb_path)
    opaque_path = Path(out_opaque_glb)
    glass_path = Path(out_glass_glb)
    if not src_path.is_file():
        raise FileNotFoundError(f"Source ship GLB not found: {src_path}")

    raw = src_path.read_bytes()
    if len(raw) < 20 or raw[:4] != b"glTF":
        raise ValueError(f"Invalid GLB magic header: {src_path}")
    jlen, jtype = struct.unpack_from("<II", raw, 12)
    if jtype != 0x4E4F534A or 20 + jlen > len(raw):
        raise ValueError(f"Invalid GLB JSON chunk: {src_path}")
    src_gltf = json.loads(raw[20 : 20 + jlen].decode("utf-8"))

    # Flatten multi-node / multi-mesh GLBs first so world transforms are baked identically into both outputs!
    tmp_flat_path: Path | None = None
    work_path = src_path
    if len(src_gltf.get("meshes", [])) > 1 or len(src_gltf.get("nodes", [])) > 1:
        opaque_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_flat_path = opaque_path.parent / f".{opaque_path.stem}_split_tmp_flat.glb"
        flatten_multinode_glb(
            src_path,
            tmp_flat_path,
            mesh_name=opaque_path.stem,
            slot_names_override=slot_names_override,
            strip_textures=True,
        )
        work_path = tmp_flat_path

    try:
        work_raw = work_path.read_bytes()
        wjlen, wjtype = struct.unpack_from("<II", work_raw, 12)
        if wjtype != 0x4E4F534A or 20 + wjlen > len(work_raw):
            raise ValueError(f"Invalid flattened GLB JSON chunk: {work_path}")
        gltf = json.loads(work_raw[20 : 20 + wjlen].decode("utf-8"))
        bin_off = 20 + wjlen
        if bin_off + 8 > len(work_raw):
            raise ValueError(f"Missing BIN chunk in GLB: {work_path}")
        blen, btype = struct.unpack_from("<II", work_raw, bin_off)
        if btype != 0x004E4942:
            raise ValueError(f"Invalid BIN chunk header in GLB: {work_path}")
        bin_mv = memoryview(work_raw)[bin_off + 8 : bin_off + 8 + blen]

        mats = gltf.get("materials") or []
        if (not mats) and slot_names_override:
            mats = [
                {
                    "name": nm,
                    "pbrMetallicRoughness": {
                        "baseColorFactor": [0.5, 0.5, 0.5, 1.0],
                        "metallicFactor": 0.0,
                        "roughnessFactor": 0.7,
                    },
                }
                for nm in slot_names_override
            ]
            gltf["materials"] = mats
            all_p = [p for m in gltf.get("meshes", []) for p in m.get("primitives", [])]
            if len(all_p) == len(mats):
                for pidx, prim in enumerate(all_p):
                    prim["material"] = pidx

        eff_culture = culture or src_path.stem
        opaque_prims: list[dict[str, Any]] = []
        glass_prims: list[dict[str, Any]] = []
        orig_tris = 0

        for mesh in gltf.get("meshes", []):
            for prim in mesh.get("primitives", []):
                orig_tris += _glb_prim_triangle_count(gltf, prim)
                mat_idx = prim.get("material")
                slot_name = ""
                if mat_idx is not None and 0 <= int(mat_idx) < len(mats):
                    slot_name = str(mats[int(mat_idx)].get("name", f"mat_{mat_idx}"))
                if slot_name and is_translucent_ship_material_slot(
                    slot_name, culture=eff_culture, default_mi=default_mi
                ):
                    glass_prims.append(prim)
                else:
                    opaque_prims.append(prim)

        opaque_info = _write_compacted_glb_subset(
            gltf, bin_mv, opaque_prims, opaque_path, mesh_name=opaque_path.stem
        )
        has_glass = len(glass_prims) > 0
        if has_glass:
            glass_info = _write_compacted_glb_subset(
                gltf, bin_mv, glass_prims, glass_path, mesh_name=glass_path.stem
            )
        else:
            if glass_path.exists():
                glass_path.unlink()
            glass_info = {"path": None, "triangles": 0, "primitives": 0, "slots": [], "bytes": 0}

        # Self-audit: verify 0 translucent slots leaked into opaque GLB and exact triangle conservation.
        leaked_glass = [
            s for s in opaque_info["slots"]
            if is_translucent_ship_material_slot(s, culture=eff_culture, default_mi=default_mi)
        ]
        tri_ok = (opaque_info["triangles"] + glass_info["triangles"]) == orig_tris
        if leaked_glass:
            raise RuntimeError(f"Translucent slot(s) leaked into opaque GLB {opaque_path}: {leaked_glass}")
        if not tri_ok:
            raise RuntimeError(
                f"Triangle conservation failed splitting {src_path}: "
                f"opaque={opaque_info['triangles']} + glass={glass_info['triangles']} != orig={orig_tris}"
            )

        return {
            "ok": True,
            "source_glb": str(src_path),
            "orig_triangles": orig_tris,
            "opaque_triangles": opaque_info["triangles"],
            "glass_triangles": glass_info["triangles"],
            "triangle_conservation_ok": tri_ok,
            "opaque_slots": opaque_info["slots"],
            "glass_slots": glass_info["slots"],
            "opaque_translucent_slot_count": len(leaked_glass),
            "has_glass": has_glass,
            "opaque_glb": opaque_info["path"],
            "glass_glb": glass_info["path"],
            "opaque_bytes": opaque_info["bytes"],
            "glass_bytes": glass_info["bytes"],
        }
    finally:
        if tmp_flat_path is not None and tmp_flat_path.exists():
            try:
                tmp_flat_path.unlink()
            except OSError:
                pass


def _default_mi_for_kit(kit: dict[str, Any]) -> str:
    # Some custom kits supply a complete authored MI, including its finish.
    # Appending a climate/wealth suffix makes an unresolvable asset name.
    if kit.get("default_material_override"):
        return kit["default_material_override"]
    prefix = kit.get("default_mi_prefix", "MI_CivicTitanium")
    climate = kit.get("default_climate", "Arid")
    wealth = kit.get("default_wealth", "Frontier")
    return f"{MI_ROOT}/{prefix}_{climate}_{wealth}"


# ---------------------------------------------------------------------------
# Registry Loader & UE5 DataTable Manifest Builder
# ---------------------------------------------------------------------------

def load_registry(registry_path: Path = REGISTRY_PATH) -> dict[str, Any]:
    if not registry_path.exists():
        raise FileNotFoundError(
            f"Missing master registry at {registry_path}. "
            "Run `python3 Tools/assets/build_master_registry.py` first."
        )
    return json.loads(registry_path.read_text(encoding="utf-8"))


def _load_shanty_modular_kit() -> dict[str, Any] | None:
    """Synthesizes a first-class Nanite kit entry for legacy `shanty_modular` (32 Kharis FrontierShanty parts).

    Imports into `/Game/Art/Modular/FrontierShanty` so BOTH `mos_karran_v2.json` exterior shells
    and `ASpaceSite::ResolveStreamedPropMesh()` (`fs_int_*` props) hit 100.00% live UE 5.8 parity.
    """
    src_rel = "SourceAssets/generated/loc_kit/shanty_modular"
    mf_path = PROJECT / src_rel / "shanty_components.json"
    if not mf_path.exists():
        return None
    data = json.loads(mf_path.read_text(encoding="utf-8"))
    components = data.get("components", {})
    if not components:
        return None

    parts: list[dict[str, Any]] = []
    col_valid_count = 0
    total_tris = 0
    for pid, comp in components.items():
        mesh_file = comp.get("mesh_file") or f"{pid}.glb"
        col_file = comp.get("collision_file")
        vis_rel = f"{src_rel}/{mesh_file}"
        col_rel = f"{src_rel}/{col_file}" if col_file else None
        has_col = bool(col_rel and (PROJECT / col_rel).exists())
        if has_col:
            col_valid_count += 1
        tris = int(comp.get("triangles", 0))
        total_tris += tris
        low = pid.lower()
        parts.append(
            {
                "id": pid,
                "category": comp.get("category", "Exterior Shell"),
                "label": comp.get("label", pid),
                "visual_glb": vis_rel,
                "collision_glb": col_rel,
                "collision_valid": has_col,
                "collision_required": True,
                "collision_mode": "paired_convex_or_complex",
                "triangles": tris,
                "collision_triangles": 0,
                "bounds_min": comp.get("bounds_min"),
                "bounds_max": comp.get("bounds_max"),
                "is_interior": low.startswith("fs_int_"),
                "is_portal": any(tok in low for tok in ("door", "arch", "gate")),
                "is_stair": "stair" in low or "ramp" in low,
                "is_landing_pad": "pad" in low,
                "material_slots": list(comp.get("material_slots", [])),
                "sockets": list(comp.get("sockets", [])),
            }
        )

    grid = data.get("grid", {})
    return {
        "culture": "shanty_modular",
        "dir_name": "shanty_modular",
        "display_name": "Kharis Frontier Shanty & Plastered Adobe Kit (FrontierShanty / shanty_modular)",
        "tier": "tier2_3_flagship_nanite",
        "import_approved": True,
        "collision_required": True,
        "ue_content_folder": "/Game/Art/Modular/FrontierShanty",
        "default_climate": "Arid",
        "default_wealth": "Frontier",
        "default_mi_prefix": "MI_FrontierAdobe",
        "grid_m": float(grid.get("GRID_M", 4.0)),
        "grid_h_m": float(grid.get("GRID_H", 3.6)),
        "source_dir": src_rel,
        "part_count": len(parts),
        "visual_glbs_valid": len(parts),
        "collision_glbs_valid": col_valid_count,
        "total_triangles": total_tris,
        "zero_helicopter_h_passed": True,
        "parts": parts,
    }



def _load_jakku_village_kit() -> dict[str, Any] | None:
    """Loads the AAA Tier-3 Jakku-Style Poor Desert Village & Frontier Tarp Kit (`jakku_village_kit`).

    Imports all 14 `jv_*` visual Nanite meshes + paired `_c.glb` walkable collision meshes into
    `/Game/Art/Modular/jakku_village_kit` with 0 unmapped MIs and 0 translucent glass.
    """
    src_rel = "SourceAssets/generated/loc_kit/jakku_village_kit"
    mf_path = PROJECT / src_rel / "jakku_village_kit_manifest.json"
    if not mf_path.exists():
        return None
    data = json.loads(mf_path.read_text(encoding="utf-8"))
    modules = data.get("modules", [])
    if not modules:
        return None

    parts: list[dict[str, Any]] = []
    col_valid_count = 0
    total_tris = 0
    for mod in modules:
        pid = mod.get("id")
        if not pid:
            continue
        mesh_file = mod.get("glb") or f"{pid}.glb"
        col_file = mod.get("collision_glb") or (f"{pid}_c.glb" if mod.get("has_collider") else None)
        vis_rel = f"{src_rel}/{mesh_file}"
        col_rel = f"{src_rel}/{col_file}" if col_file else None
        has_col = bool(col_rel and (PROJECT / col_rel).exists())
        if has_col:
            col_valid_count += 1
        tris = int(mod.get("tris", 0))
        total_tris += tris
        low = pid.lower()
        parts.append(
            {
                "id": pid,
                "category": mod.get("category", "Scavenger Village"),
                "label": mod.get("description", pid),
                "visual_glb": vis_rel,
                "collision_glb": col_rel if has_col else None,
                "collision_valid": has_col,
                "collision_required": bool(mod.get("has_collider", False)),
                "collision_mode": "paired_convex_or_complex" if has_col else "complex_as_simple",
                "triangles": tris,
                "collision_triangles": int(mod.get("collision_tris", 0)),
                "bounds_min": mod.get("bounds_min"),
                "bounds_max": mod.get("bounds_max"),
                "is_interior": bool(mod.get("enterable", False)),
                "is_portal": "hut" in low or "shack" in low or "tent" in low or "pavilion" in low,
                "is_stair": False,
                "is_landing_pad": False,
                "material_slots": list(mod.get("materials", [])),
                "sockets": [],
            }
        )

    return {
        "culture": "jakku_village_kit",
        "dir_name": "jakku_village_kit",
        "display_name": "Jakku-Style Poor Desert Village, Scavenger Tarp-Outpost & Frontier Homestead Kit (14 AAA Tier-3 Modules)",
        "tier": "tier2_3_flagship_nanite",
        "import_approved": True,
        "collision_required": False,
        "ue_content_folder": "/Game/Art/Modular/jakku_village_kit",
        "default_climate": "Arid",
        "default_wealth": "Frontier",
        "default_mi_prefix": "MI_FrontierAdobe",
        "grid_m": 4.0,
        "grid_h_m": 3.6,
        "source_dir": src_rel,
        "part_count": len(parts),
        "visual_glbs_valid": len(parts),
        "collision_glbs_valid": col_valid_count,
        "total_triangles": total_tris,
        "zero_helicopter_h_passed": True,
        "parts": parts,
    }



def _load_orbital_v6_megascale_kit() -> dict[str, Any] | None:
    """Loads the AAA Tier-3 Kilometer-Class Grand Megascale Orbital Station Kit (`orbital_v6_megascale_kit`).

    Imports all 12 `orb6_mega_*` visual Nanite meshes (including the surgical West-rim hangar cutout
    ring sector and sculpted beveled hangar approach collar!) into `/Game/Art/Modular/orbital_v6_megascale_kit`.
    """
    src_rel = "SourceAssets/generated/loc_kit/orbital_v6_megascale_kit"
    mf_path = PROJECT / src_rel / "orbital_v6_megascale_kit_manifest.json"
    if not mf_path.exists():
        return None
    data = json.loads(mf_path.read_text(encoding="utf-8"))
    modules = data.get("modules", [])
    if not modules:
        return None

    lit = PROJECT / src_rel / "lived_in" / "windows.json"
    windows = json.loads(lit.read_text(encoding="utf-8")) if lit.exists() else {}
    parts: list[dict[str, Any]] = []
    total_tris = 0
    for mod in modules:
        pid = mod.get("id")
        if not pid:
            continue
        mesh_file = mod.get("glb") or f"{pid}.glb"
        vis_rel = f"{src_rel}/{mesh_file}"
        tris = int(mod.get("tris", 0))
        slots = list(mod.get("materials", []))
        # The same piece with lit windows (Tools/assets/station_windows.py).
        if lived := windows.get(pid):
            vis_rel, tris = f"{src_rel}/lived_in/{mesh_file}", tris + lived["triangles"]
            slots += [s for s in lived["slots"] if s not in slots]
        total_tris += tris
        low = pid.lower()
        parts.append(
            {
                "id": pid,
                "category": mod.get("category", "Orbital V6 Megascale"),
                "label": mod.get("category", pid),
                "visual_glb": vis_rel,
                "collision_glb": None,
                "collision_valid": False,
                "collision_required": False,
                "collision_mode": "complex_as_simple",
                "triangles": tris,
                "collision_triangles": 0,
                "bounds_min": mod.get("bounds_min"),
                "bounds_max": mod.get("bounds_max"),
                "is_interior": False,
                "is_portal": "hangar" in low or "collar" in low,
                "is_stair": False,
                "is_landing_pad": False,
                "material_slots": slots,
                "sockets": [],
            }
        )

    return {
        "culture": "orbital_v6_megascale_kit",
        "dir_name": "orbital_v6_megascale_kit",
        "display_name": "Star Citizen Orbital Station V6 Grand Megascale Kit (12 Kilometer-Class Modules)",
        "tier": "tier2_3_flagship_nanite",
        "import_approved": True,
        "collision_required": False,
        "ue_content_folder": "/Game/Art/Modular/orbital_v6_megascale_kit",
        "default_climate": "Temperate",
        "default_wealth": "Pristine",
        "default_mi_prefix": "MI_CivicTitanium",
        "grid_m": 16.0,
        "grid_h_m": 8.0,
        "source_dir": src_rel,
        "part_count": len(parts),
        "visual_glbs_valid": len(parts),
        "collision_glbs_valid": 0,
        "total_triangles": total_tris,
        "zero_helicopter_h_passed": True,
        "parts": parts,
    }



def _load_orbital_v4_specialty_kit() -> dict[str, Any] | None:
    """Loads the AAA Tier-3 Orbital Station Specialty Hero Kit (`orbital_v4_specialty_kit`).

    Imports all 8 `orb4_*` visual Nanite meshes + 2 paired `_c.glb` walkable collision meshes into
    `/Game/Art/Modular/orbital_v4_specialty_kit` with 0 unmapped MIs and 0 translucent glass.
    """
    src_rel = "SourceAssets/generated/loc_kit/orbital_v4_specialty_kit"
    mf_path = PROJECT / src_rel / "orbital_v4_specialty_kit_manifest.json"
    if not mf_path.exists():
        return None
    data = json.loads(mf_path.read_text(encoding="utf-8"))
    modules = data.get("modules", [])
    if not modules:
        return None

    parts: list[dict[str, Any]] = []
    col_valid_count = 0
    total_tris = 0
    for mod in modules:
        pid = mod.get("id")
        if not pid:
            continue
        mesh_file = mod.get("glb") or f"{pid}.glb"
        col_file = mod.get("collision_glb") or (f"{pid}_c.glb" if mod.get("has_collider") else None)
        vis_rel = f"{src_rel}/{mesh_file}"
        col_rel = f"{src_rel}/{col_file}" if col_file else None
        has_col = bool(col_rel and (PROJECT / col_rel).exists())
        if has_col:
            col_valid_count += 1
        tris = int(mod.get("tris", 0))
        total_tris += tris
        low = pid.lower()
        parts.append(
            {
                "id": pid,
                "category": mod.get("category", "Orbital Specialty"),
                "label": mod.get("description", pid),
                "visual_glb": vis_rel,
                "collision_glb": col_rel if has_col else None,
                "collision_valid": has_col,
                "collision_required": bool(mod.get("has_collider", False)),
                "collision_mode": "paired_convex_or_complex" if has_col else "complex_as_simple",
                "triangles": tris,
                "collision_triangles": int(mod.get("collision_tris", 0)),
                "bounds_min": mod.get("bounds_min"),
                "bounds_max": mod.get("bounds_max"),
                "is_interior": bool(mod.get("enterable", False)),
                "is_portal": "concourse" in low or "hangar" in low or "airlock" in low,
                "is_stair": False,
                "is_landing_pad": "hangar" in low,
                "material_slots": list(mod.get("materials", [])),
                "sockets": [],
            }
        )

    return {
        "culture": "orbital_v4_specialty_kit",
        "dir_name": "orbital_v4_specialty_kit",
        "display_name": "Star Citizen Orbital Station Specialty Hero Kit v4 (8 AAA Tier-3 Modules)",
        "tier": "tier2_3_flagship_nanite",
        "import_approved": True,
        "collision_required": False,
        "ue_content_folder": "/Game/Art/Modular/orbital_v4_specialty_kit",
        "default_climate": "Temperate",
        "default_wealth": "Pristine",
        "default_mi_prefix": "MI_CivicTitanium",
        "grid_m": 8.0,
        "grid_h_m": 4.0,
        "source_dir": src_rel,
        "part_count": len(parts),
        "visual_glbs_valid": len(parts),
        "collision_glbs_valid": col_valid_count,
        "total_triangles": total_tris,
        "zero_helicopter_h_passed": True,
        "parts": parts,
    }



def _load_orbital_anchorage_mining_refinery_kit() -> dict[str, Any] | None:
    """Loads the Asteroid-Anchored Orbital Mining & Refinery Hero Kit (`orbital_anchorage_mining_refinery_kit`)."""
    src_rel = "SourceAssets/generated/loc_kit/orbital_anchorage_mining_refinery_kit"
    mf_path = PROJECT / src_rel / "orbital_anchorage_mining_refinery_kit_manifest.json"
    if not mf_path.exists():
        return None
    data = json.loads(mf_path.read_text(encoding="utf-8"))
    modules = data.get("modules", [])
    if not modules:
        return None
    parts: list[dict[str, Any]] = []
    col_valid_count = 0
    total_tris = 0
    for mod in modules:
        pid = mod.get("id")
        if not pid:
            continue
        mesh_file = mod.get("glb") or f"{pid}.glb"
        col_file = mod.get("collision_glb") or (f"{pid}_c.glb" if mod.get("has_collider") else None)
        vis_rel = f"{src_rel}/{mesh_file}"
        col_rel = f"{src_rel}/{col_file}" if col_file else None
        has_col = bool(col_rel and (PROJECT / col_rel).exists())
        if has_col:
            col_valid_count += 1
        tris = int(mod.get("tris", 0))
        total_tris += tris
        low = pid.lower()
        parts.append(
            {
                "id": pid,
                "category": mod.get("category", "Asteroid Mining/Refinery"),
                "label": mod.get("description", pid),
                "visual_glb": vis_rel,
                "collision_glb": col_rel if has_col else None,
                "collision_valid": has_col,
                "collision_required": bool(mod.get("has_collider", False)),
                "collision_mode": "paired_convex_or_complex" if has_col else "complex_as_simple",
                "triangles": tris,
                "collision_triangles": int(mod.get("collision_tris", 0)),
                "bounds_min": mod.get("bounds_min"),
                "bounds_max": mod.get("bounds_max"),
                "is_interior": bool(mod.get("enterable", False)),
                "is_portal": "docking_bay" in low,
                "is_stair": False,
                "is_landing_pad": "docking_bay" in low,
                "material_slots": list(mod.get("materials", [])),
                "sockets": [],
            }
        )
    return {
        "culture": "orbital_anchorage_mining_refinery_kit",
        "dir_name": "orbital_anchorage_mining_refinery_kit",
        "display_name": "Asteroid-Anchored Orbital Mining & Refinery Hero Kit (6 AAA Tier-3 Modules)",
        "tier": "tier2_3_flagship_nanite",
        "import_approved": True,
        "collision_required": False,
        "ue_content_folder": "/Game/Art/Modular/orbital_anchorage_mining_refinery_kit",
        "default_climate": "Temperate",
        "default_wealth": "Frontier",
        "default_mi_prefix": "MI_IndustrialBrutalist",
        "grid_m": 8.0,
        "grid_h_m": 4.0,
        "source_dir": src_rel,
        "part_count": len(parts),
        "visual_glbs_valid": len(parts),
        "collision_glbs_valid": col_valid_count,
        "total_triangles": total_tris,
        "zero_helicopter_h_passed": True,
        "parts": parts,
    }



def _load_civic_plaza_statues_kit() -> dict[str, Any] | None:
    """Loads the Tier-3 Civic Plaza Hero Statues Kit (`civic_plaza_statues_kit`)."""
    src_rel = "SourceAssets/generated/loc_kit/civic_plaza_statues_kit"
    mf_path = PROJECT / src_rel / "civic_plaza_statues_kit_manifest.json"
    if not mf_path.exists():
        return None
    data = json.loads(mf_path.read_text(encoding="utf-8"))
    modules = data.get("modules", [])
    if not modules:
        return None
    parts: list[dict[str, Any]] = []
    col_valid_count = 0
    total_tris = 0
    for mod in modules:
        pid = mod.get("id")
        if not pid:
            continue
        mesh_file = mod.get("glb") or f"{pid}.glb"
        col_file = mod.get("collision_glb") or (f"{pid}_c.glb" if mod.get("has_collider") else None)
        vis_rel = f"{src_rel}/{mesh_file}"
        col_rel = f"{src_rel}/{col_file}" if col_file else None
        has_col = bool(col_rel and (PROJECT / col_rel).exists())
        if has_col:
            col_valid_count += 1
        tris = int(mod.get("tris", 0))
        total_tris += tris
        parts.append(
            {
                "id": pid,
                "category": mod.get("category", "Civic Statue"),
                "label": mod.get("description", pid),
                "visual_glb": vis_rel,
                "collision_glb": col_rel if has_col else None,
                "collision_valid": has_col,
                "collision_required": bool(mod.get("has_collider", False)),
                "collision_mode": "paired_convex_or_complex" if has_col else "complex_as_simple",
                "triangles": tris,
                "collision_triangles": int(mod.get("collision_tris", 0)),
                "bounds_min": mod.get("bounds_min"),
                "bounds_max": mod.get("bounds_max"),
                "is_interior": False,
                "is_portal": False,
                "is_stair": False,
                "is_landing_pad": False,
                "material_slots": list(mod.get("materials", [])),
                "sockets": [],
            }
        )
    return {
        "culture": "civic_plaza_statues_kit",
        "dir_name": "civic_plaza_statues_kit",
        "display_name": "Civic Plaza Hero Statues Kit (3 AAA Tier-3 Monuments)",
        "tier": "tier2_3_flagship_nanite",
        "import_approved": True,
        "collision_required": True,
        "ue_content_folder": "/Game/Art/Modular/civic_plaza_statues_kit",
        "default_climate": "Temperate",
        "default_wealth": "Civic",
        "default_material_override": f"{MI_ROOT}/MI_PBR_LimestoneClad",
        "grid_m": 4.0,
        "grid_h_m": 4.0,
        "source_dir": src_rel,
        "part_count": len(parts),
        "visual_glbs_valid": len(parts),
        "collision_glbs_valid": col_valid_count,
        "total_triangles": total_tris,
        "zero_helicopter_h_passed": True,
        "parts": parts,
    }



# Canonical AAA Tier-3 Interior Sliding Door entries registered under ArchInteriorFurniture
# (`/Game/Art/Modular/ArchInteriorFurniture/SM_arch_door_*`) — 100% mapped Nanite PBR slots.
TIER3_INTERIOR_DOOR_SPECS: tuple[dict[str, Any], ...] = (
    {
        "id": "arch_door_meridian_scifi_sliding",
        "category": "Interior Architectural Door",
        "label": "Port Meridian Sci-Fi Bulkhead Dual-Leaf Sliding Door",
        "visual_glb": "SourceAssets/generated/arch_interior_furniture/arch_door_meridian_scifi_sliding.glb",
        "collision_glb": "SourceAssets/generated/arch_interior_furniture/arch_door_meridian_scifi_sliding_c.glb",
        "bounds_min": [-0.80, -0.12, 0.0],
        "bounds_max": [0.80, 0.12, 2.40],
        "material_slots": [
            "door_titanium_frame",
            "door_dark_slate_panel",
            "door_forged_gunmetal",
            "door_dark_recess_gasket",
            "door_brushed_titanium_grip",
            "door_keypad_ui_screen",
            "door_emi_cyan",
            "door_emi_amber",
        ],
    },
    {
        "id": "arch_door_kharis_cantina_sliding",
        "category": "Interior Architectural Door",
        "label": "Mos Karran Frontier Cantina Ribbed Durasteel Sliding Door",
        "visual_glb": "SourceAssets/generated/arch_interior_furniture/arch_door_kharis_cantina_sliding.glb",
        "collision_glb": "SourceAssets/generated/arch_interior_furniture/arch_door_kharis_cantina_sliding_c.glb",
        "bounds_min": [-0.80, -0.12, 0.0],
        "bounds_max": [0.80, 0.12, 2.40],
        "material_slots": [
            "door_adobe_sandstone",
            "door_timber_lintel",
            "door_weathered_iron_panel",
            "door_forged_gunmetal",
            "door_rusty_kickplate",
            "door_brass_accent",
            "door_dark_recess_vent",
            "door_emi_warm_amber",
        ],
    },
)


def _load_arch_interior_furniture_kit(include_unexported_doors: bool = False) -> dict[str, Any] | None:
    """Loads the AAA Tier-3 ArchInteriorFurniture kit (including sculpted Tier-3 sliding doors
    `arch_door_meridian_scifi_sliding` & `arch_door_kharis_cantina_sliding` + paired `_c.glb`
    open-passable frame colliders) into `/Game/Art/Modular/ArchInteriorFurniture`."""
    src_rel = "SourceAssets/generated/arch_interior_furniture"
    src_dir = PROJECT / src_rel
    if not src_dir.exists() and not include_unexported_doors:
        return None

    manifest_by_id: dict[str, dict[str, Any]] = {}
    for mf_name in ("arch_interior_furniture_manifest.json", "tier3_interior_doors_manifest.json"):
        mf_path = src_dir / mf_name
        if mf_path.exists():
            try:
                mdata = json.loads(mf_path.read_text(encoding="utf-8"))
                for entry in mdata.get("parts", []) + mdata.get("doors", []) + mdata.get("modules", []):
                    eid = entry.get("id") or entry.get("part_id")
                    if eid:
                        manifest_by_id[str(eid)] = entry
            except Exception:
                pass

    door_specs_by_id = {d["id"]: d for d in TIER3_INTERIOR_DOOR_SPECS}
    ordered_ids: list[str] = []
    if src_dir.exists():
        for glb in sorted(src_dir.glob("arch_*.glb")):
            if not glb.stem.endswith("_c"):
                ordered_ids.append(glb.stem)
    for dspec in TIER3_INTERIOR_DOOR_SPECS:
        did = dspec["id"]
        if did not in ordered_ids and (include_unexported_doors or (PROJECT / dspec["visual_glb"]).exists()):
            ordered_ids.append(did)
    if not ordered_ids:
        return None

    parts: list[dict[str, Any]] = []
    col_valid_count = 0
    total_tris = 0
    for pid in ordered_ids:
        vis_rel = f"{src_rel}/{pid}.glb"
        col_rel = f"{src_rel}/{pid}_c.glb"
        has_col = (PROJECT / col_rel).exists()
        if has_col:
            col_valid_count += 1
        meta = manifest_by_id.get(pid, {})
        dspec = door_specs_by_id.get(pid)
        tris = int(meta.get("tris", meta.get("triangles", 0)))
        total_tris += tris
        is_door = pid.startswith("arch_door_")
        slots = list(meta.get("materials") or (dspec["material_slots"] if dspec else []))
        parts.append(
            {
                "id": pid,
                "category": (dspec["category"] if dspec else meta.get("category", "Interior Furniture")),
                "label": (dspec["label"] if dspec else meta.get("label", pid)),
                "visual_glb": vis_rel,
                "collision_glb": col_rel if has_col else (dspec["collision_glb"] if (dspec and include_unexported_doors) else None),
                "collision_valid": has_col,
                "collision_required": is_door and has_col,
                "collision_mode": "paired_convex_or_complex" if has_col else "complex_as_simple",
                "triangles": tris,
                "collision_triangles": int(meta.get("collision_tris", 0)),
                "bounds_min": meta.get("bounds_min") or (dspec["bounds_min"] if dspec else None),
                "bounds_max": meta.get("bounds_max") or (dspec["bounds_max"] if dspec else None),
                "is_interior": True,
                "is_portal": is_door,
                "is_stair": False,
                "is_landing_pad": False,
                "material_slots": slots,
                "sockets": [],
            }
        )

    return {
        "culture": "arch_interior_furniture",
        "dir_name": "arch_interior_furniture",
        "display_name": "Tier-3 ArchInteriorFurniture & Sculpted Sliding Doors (ArchInteriorFurniture)",
        "tier": "tier2_3_flagship_nanite",
        "import_approved": True,
        "collision_required": False,
        "ue_content_folder": "/Game/Art/Modular/ArchInteriorFurniture",
        "default_climate": "Temperate",
        "default_wealth": "Civic",
        "default_mi_prefix": "MI_PBR_DarkSlateMetal",
        "grid_m": 2.0,
        "grid_h_m": 2.4,
        "source_dir": src_rel,
        "part_count": len(parts),
        "visual_glbs_valid": sum(1 for p in parts if (PROJECT / p["visual_glb"]).exists()),
        "collision_glbs_valid": col_valid_count,
        "total_triangles": total_tris,
        "zero_helicopter_h_passed": True,
        "parts": parts,
    }


_URBAN_KIT_ALIASES = {
    "urban_street_intersections_kit": {"urbanstreetintersectionskit", "urban_street_intersections"},
    "urban_subway_network_kit": {"urbansubwaynetworkkit", "urban_subway_network", "subway_kit"},
}


def _load_urban_kit(key: str, project: Path = PROJECT) -> dict[str, Any] | None:
    """Read the generated street and rail manifests for both import and offline inventory."""
    if key not in _URBAN_KIT_ALIASES:
        raise ValueError(f"Unknown urban kit {key}")
    src_rel = f"SourceAssets/generated/loc_kit/{key}"
    mf_path = project / src_rel / f"{key}_manifest.json"
    if not mf_path.is_file():
        return None
    data = json.loads(mf_path.read_text(encoding="utf-8"))
    subway = key == "urban_subway_network_kit"
    parts = []
    for p in data.get("parts", []):
        col_rel = f"{src_rel}/{p['collision_glb']}" if p.get("collision_glb") else None
        entrance = subway and "entrance" in p["id"]
        parts.append({
            "id": p["id"], "name": p["id"],
            "category": "urban_subway_network" if subway else "urban_street_intersection",
            "visual_glb": p["visual_glb"], "collision_glb": col_rel,
            "collision_valid": bool(col_rel and (project / col_rel).is_file()),
            "triangles": int(p.get("triangles", 400) if subway else p.get("tris", 800)),
            "collision_triangles": int(p.get("collision_triangles" if subway else "collision_tris", 12)),
            "bounds_min": p.get("bounds_min", [-16.0, -6.0, 0.0] if subway else [-6.0, -6.0, -12.0]),
            "bounds_max": p.get("bounds_max", [16.0, 6.0, 7.0] if subway else [6.0, 6.0, 1.4]),
            "is_portal": entrance, "is_stair": entrance, "is_landing_pad": False,
            "material_slots": list(p.get("material_slots" if subway else "materials", [])), "sockets": [],
        })
    if not parts:
        return None
    finish = "Frontier" if subway else "Pristine"
    return {
        "culture": key, "dir_name": key,
        "display_name": ("Universal L_-1 Subterranean Subway & Transfer Core Kit" if subway
                         else "Urban Street Seamless Intersections Kit"),
        "tier": "tier2_3_flagship_nanite", "import_approved": True, "collision_required": True,
        "ue_content_folder": f"/Game/Art/Modular/{key}",
        "default_climate": "Temperate", "default_wealth": "Civic",
        "default_material_override": f"{MI_ROOT}/MI_BrutalistConcrete_Temperate_{finish}",
        "grid_m": 12.0, "grid_h_m": 4.0, "source_dir": src_rel,
        "part_count": len(parts),
        "visual_glbs_valid": sum((project / p["visual_glb"]).is_file() for p in parts),
        "collision_glbs_valid": sum(p["collision_valid"] for p in parts),
        "total_triangles": sum(p["triangles"] for p in parts),
        "zero_helicopter_h_passed": True, "parts": parts,
    }


def _load_meridian_seam_plazas_kit(project: Path = PROJECT) -> dict[str, Any] | None:
    """Loads the Port Meridian Flat Stepped Civic Terraces & Road-Closure Chunks Kit (`meridian_seam_plazas_kit`)."""
    src_rel = "SourceAssets/generated/loc_kit/meridian_seam_plazas_kit"
    mf_path = project / src_rel / "meridian_seam_plazas_kit_manifest.json"
    if not mf_path.exists():
        return None
    data = json.loads(mf_path.read_text(encoding="utf-8"))
    modules = data.get("modules", [])
    if not modules:
        return None
    parts: list[dict[str, Any]] = []
    col_valid_count = 0
    total_tris = 0
    for mod in modules:
        pid = mod.get("id")
        if not pid:
            continue
        mesh_file = mod.get("glb") or f"{pid}.glb"
        col_file = mod.get("collision_glb") or f"{pid}_c.glb"
        vis_rel = f"{src_rel}/{mesh_file}"
        col_rel = f"{src_rel}/{col_file}" if col_file else None
        has_col = bool(col_rel and (project / col_rel).is_file())
        if has_col:
            col_valid_count += 1
        tris = int(mod.get("tris", 0))
        total_tris += tris
        parts.append(
            {
                "id": pid,
                "category": "Civic Terrace Chunk",
                "label": f"Port Meridian Flat Terrace & Road Closure Chunk ({mod.get('district', pid)})",
                "visual_glb": vis_rel,
                "collision_glb": col_rel if has_col else None,
                "collision_valid": has_col,
                "collision_required": True,
                "collision_mode": "complex_as_simple",
                "triangles": tris,
                "collision_triangles": int(mod.get("collision_tris", 0)),
                "bounds_min": mod.get("bounds_min"),
                "bounds_max": mod.get("bounds_max"),
                "is_interior": False,
                "is_portal": False,
                "is_stair": False,
                "is_landing_pad": False,
                "material_slots": list(mod.get("materials", [])),
                "sockets": [],
            }
        )
    return {
        "culture": "meridian_seam_plazas_kit",
        "dir_name": "meridian_seam_plazas_kit",
        "display_name": "Port Meridian Flat Stepped Civic Terraces & Road-Closure Kit",
        "tier": "tier2_3_flagship_nanite",
        "import_approved": True,
        "collision_required": True,
        "ue_content_folder": "/Game/Art/Modular/meridian_seam_plazas_kit",
        "default_climate": "Temperate",
        "default_wealth": "Civic",
        "default_material_override": f"{MI_ROOT}/MI_BrutalistConcrete_Temperate_Pristine",
        "grid_m": 4.0,
        "grid_h_m": 2.0,
        "source_dir": src_rel,
        "part_count": len(parts),
        "visual_glbs_valid": len(parts),
        "collision_glbs_valid": col_valid_count,
        "total_triangles": total_tris,
        "zero_helicopter_h_passed": True,
        "parts": parts,
    }


def _load_meridian_next_chunks_kit(project: Path = PROJECT) -> dict[str, Any] | None:
    """Loads the opt-in Port Meridian Next V7 Procedural Ground, Viaduct & Interchange Chunks Kit (`meridian_next_chunks_kit`)."""
    src_rel = "SourceAssets/generated/loc_kit/meridian_next_chunks_kit"
    mf_path = project / src_rel / "meridian_next_chunks_kit_manifest.json"
    if not mf_path.exists():
        return None
    data = json.loads(mf_path.read_text(encoding="utf-8"))
    modules = data.get("modules", [])
    if not modules:
        return None
    parts: list[dict[str, Any]] = []
    col_valid_count = 0
    total_tris = 0
    for mod in modules:
        pid = mod.get("id")
        if not pid:
            continue
        mesh_file = mod.get("glb") or f"{pid}.glb"
        col_file = mod.get("collision_glb") or f"{pid}_c.glb"
        vis_rel = f"{src_rel}/{mesh_file}"
        col_rel = f"{src_rel}/{col_file}" if col_file else None
        has_col = bool(col_rel and (project / col_rel).is_file())
        if has_col:
            col_valid_count += 1
        tris = int(mod.get("tris", 0))
        total_tris += tris
        parts.append(
            {
                "id": pid,
                "category": "Meridian Next Ground Chunk",
                "label": f"Port Meridian Next Seamless Ground & Viaduct Chunk ({pid})",
                "visual_glb": vis_rel,
                "collision_glb": col_rel if has_col else None,
                "collision_valid": has_col,
                "collision_required": True,
                "collision_mode": "complex_as_simple",
                "triangles": tris,
                "collision_triangles": int(mod.get("collision_tris", tris)),
                "bounds_min": mod.get("bounds_min"),
                "bounds_max": mod.get("bounds_max"),
                "is_interior": False,
                "is_portal": False,
                "is_stair": False,
                "is_landing_pad": False,
                "material_slots": list(mod.get("materials", [])),
                "sockets": [],
            }
        )
    return {
        "culture": "meridian_next_chunks_kit",
        "dir_name": "meridian_next_chunks_kit",
        "display_name": "Port Meridian Next Clean-Sheet Ground, Crosswalk, Viaduct & Interchange Chunks Kit",
        "tier": "tier2_3_flagship_nanite",
        "import_approved": True,
        "collision_required": True,
        "ue_content_folder": "/Game/Art/Modular/meridian_next_ground_kit",
        "default_climate": "Temperate",
        "default_wealth": "Civic",
        "default_material_override": f"{MI_ROOT}/MI_BrutalistConcrete_Temperate_Pristine",
        "grid_m": 4.0,
        "grid_h_m": 2.0,
        "source_dir": src_rel,
        "part_count": len(parts),
        "visual_glbs_valid": len(parts),
        "collision_glbs_valid": col_valid_count,
        "total_triangles": total_tris,
        "zero_helicopter_h_passed": True,
        "parts": parts,
    }


def _m_to_cm(vec: list[float] | None) -> list[float] | None:
    if not vec:
        return None
    return [round(float(v) * 100.0, 2) for v in vec]


def build_kit_ue_manifest(kit: dict[str, Any], fallback_pct: float = DEFAULT_NANITE_FALLBACK_PCT,
                          *, project: Path = PROJECT) -> dict[str, Any]:
    """Builds the UE5 HISM / PCG JSON DataTable manifest for one modular kit."""
    ue_folder = kit["ue_content_folder"]
    default_mi = _default_mi_for_kit(kit)
    grid_m = float(kit.get("grid_m", 4.0))
    grid_h_m = float(kit.get("grid_h_m", 3.6))
    rows: list[dict[str, Any]] = []

    for part in kit["parts"]:
        pid = part["id"]
        vis_asset = f"{ue_folder}/SM_{pid}"
        col_asset = f"{ue_folder}/SM_{pid}_c" if part.get("collision_valid") else None

        glb_slots = read_glb_material_slots(project / part["visual_glb"]) if part.get("visual_glb") else []
        eff_slots = glb_slots or part.get("material_slots", [])
        mat_map = {
            slot: resolve_material_instance_path(slot, culture=kit["culture"], default_mi=default_mi)
            for slot in eff_slots
        }
        if not mat_map:
            mat_map["default"] = default_mi

        sockets_cm = []
        for sock in part.get("sockets", []):
            sockets_cm.append(
                {
                    "Name": sock.get("name", "socket"),
                    "Tag": sock.get("tag") or sock.get("kind", "snap"),
                    "LocationCm": _m_to_cm(sock.get("pos")),
                    "Direction": sock.get("dir") or sock.get("normal"),
                }
            )

        rows.append(
            {
                "Name": pid,
                "Culture": kit["culture"],
                "Tier": kit.get("tier", "tier2_3_flagship_nanite"),
                "Category": part.get("category", "general"),
                "Label": part.get("label", pid),
                "StaticMesh": f"{vis_asset}.SM_{pid}",
                "CollisionMesh": f"{col_asset}.SM_{pid}_c" if col_asset else "",
                "CollisionRequired": bool(part.get("collision_required", kit.get("collision_required", True))),
                "CollisionMode": part.get("collision_mode", "paired_convex_or_complex"),
                "Triangles": part.get("triangles", 0),
                "CollisionTriangles": part.get("collision_triangles", 0),
                "NaniteEnabled": True,
                "NaniteFallbackPercent": fallback_pct,
                "BoundsMinCm": _m_to_cm(part.get("bounds_min")),
                "BoundsMaxCm": _m_to_cm(part.get("bounds_max")),
                "IsInterior": bool(part.get("is_interior")),
                "IsPortal": bool(part.get("is_portal")),
                "IsStair": bool(part.get("is_stair")),
                "IsLandingPad": bool(part.get("is_landing_pad")),
                "DefaultMaterial": default_mi,
                "MaterialSlotMappings": mat_map,
                "Sockets": sockets_cm,
            }
        )

    return {
        "schema_version": "3.0.0",
        "culture": kit["culture"],
        "tier": kit.get("tier", "tier2_3_flagship_nanite"),
        "display_name": kit["display_name"],
        "ue_content_folder": ue_folder,
        "default_climate": kit["default_climate"],
        "default_wealth": kit["default_wealth"],
        "default_material_instance": default_mi,
        "collision_required": bool(kit.get("collision_required", True)),
        "grid_m": grid_m,
        "grid_h_m": grid_h_m,
        "grid_cm": round(grid_m * 100.0, 2),
        "grid_h_cm": round(grid_h_m * 100.0, 2),
        "nanite_fallback_percent": fallback_pct,
        "part_count": len(rows),
        "rows": rows,
    }


def build_ships_ue_manifest(ships: list[dict[str, Any]], fallback_pct: float = DEFAULT_NANITE_FALLBACK_PCT) -> dict[str, Any]:
    """Builds the UE5 hero ships prefab manifest for Content/Data/ModularKits/hero_ships_manifest.json."""
    ship_entries = []
    for ship in ships:
        ue_folder = ship["ue_content_folder"]
        variants_out = []
        for var in ship["variants"]:
            vid = var["id"]
            vis_asset = f"{ue_folder}/SM_{vid}"
            col_asset = f"{ue_folder}/SM_{vid}_c" if var.get("collision_glb") else ""
            glb_slots = read_glb_material_slots(PROJECT / var["visual_glb"]) if var.get("visual_glb") else []
            eff_slots = glb_slots or var.get("material_slots", [])
            mat_map = {
                slot: resolve_material_instance_path(
                    slot, culture=ship["ship_id"], default_mi=f"{MI_ROOT}/MI_PBR_BrushedTitanium"
                )
                for slot in eff_slots
            }
            variants_out.append(
                {
                    "VariantId": vid,
                    "Designation": var.get("designation", vid.upper()),
                    "StaticMesh": f"{vis_asset}.SM_{vid}",
                    "CollisionMesh": f"{col_asset}.SM_{vid}_c" if col_asset else "",
                    "CollisionMode": var.get("collision_mode", "complex_as_simple"),
                    "Triangles": var.get("total_triangles", 0),
                    "NaniteEnabled": True,
                    "NaniteFallbackPercent": fallback_pct,
                    "MaterialSlotMappings": mat_map,
                }
            )
        articulated_out = [
            {
                "PartName": ap["name"],
                "Drive": ap.get("drive"),
                "StaticMesh": f"{ue_folder}/Parts/SM_{ship['ship_id']}_{ap['name']}.SM_{ship['ship_id']}_{ap['name']}",
                "Triangles": ap.get("triangles", 0),
            }
            for ap in ship.get("articulated_parts", [])
        ]
        ship_entries.append(
            {
                "ShipId": ship["ship_id"],
                "Status": ship.get("status", "approved_hero"),
                "DisplayName": ship["display_name"],
                "UEContentFolder": ue_folder,
                "DimensionsM": ship.get("dimensions_m", {}),
                "WalkableInterior": ship.get("walkable_interior", {}),
                "Variants": variants_out,
                "ArticulatedParts": articulated_out,
            }
        )
    return {
        "schema_version": "3.0.0",
        "nanite_fallback_percent": fallback_pct,
        "ship_count": len(ship_entries),
        "ships": ship_entries,
    }


def write_kit_manifest_file(kit: dict[str, Any], fallback_pct: float = DEFAULT_NANITE_FALLBACK_PCT) -> Path:
    KIT_DATA_DIR.mkdir(parents=True, exist_ok=True)
    out_path = KIT_DATA_DIR / f"{kit['culture']}_kit.json"
    payload = build_kit_ue_manifest(kit, fallback_pct=fallback_pct)
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return out_path


def write_ships_manifest_file(ships: list[dict[str, Any]], fallback_pct: float = DEFAULT_NANITE_FALLBACK_PCT) -> Path:
    KIT_DATA_DIR.mkdir(parents=True, exist_ok=True)
    out_path = KIT_DATA_DIR / "hero_ships_manifest.json"
    payload = build_ships_ue_manifest(ships, fallback_pct=fallback_pct)
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return out_path


# ---------------------------------------------------------------------------
# Unreal Engine 5.8 Editor Import Operations
# ---------------------------------------------------------------------------

def _require_unreal() -> None:
    if unreal is None:
        raise RuntimeError("Unreal Editor Python (`import unreal`) is required when not running with --dry-run.")


def _compute_stamp(paths: list[Path], extra: str) -> str:
    h = hashlib.md5()
    for p in paths:
        if p and p.exists():
            h.update(p.read_bytes())
    h.update(f"{IMPORTER_VERSION}:{extra}".encode("utf-8"))
    return h.hexdigest()


def _is_up_to_date(asset_paths: list[str], stamp: str) -> bool:
    assets = unreal.EditorAssetLibrary
    for ap in asset_paths:
        if not assets.does_asset_exist(ap):
            return False
        obj = assets.load_asset(ap)
        if obj is None or assets.get_metadata_tag(obj, "SourceStamp") != stamp:
            return False
    return True


def _import_glb_static_mesh(glb_path: Path, staging_folder: str, final_asset_path: str):
    """Imports a single .glb into UE5 and moves/renames the resulting StaticMesh cleanly.

    The files of the old asset are kept aside until the new one has been saved (keep_until_saved.py)."""
    kept = keep_until_saved.take(final_asset_path)
    try:
        mesh = _replace_with_glb(glb_path, staging_folder, final_asset_path)
    except Exception as fault:
        kept.put_back(str(fault))
        raise
    kept.imported()
    return mesh


def _replace_with_glb(glb_path: Path, staging_folder: str, final_asset_path: str):
    assets = unreal.EditorAssetLibrary
    tools = unreal.AssetToolsHelpers.get_asset_tools()

    # Delete any existing asset at final_asset_path BEFORE importing (after Python refs are dropped).
    if assets.does_asset_exist(final_asset_path):
        assets.delete_asset(final_asset_path)

    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(glb_path.resolve()))
    task.set_editor_property("destination_path", staging_folder)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    tools.import_asset_tasks([task])

    mesh = None
    for imported_path in task.get_editor_property("imported_object_paths"):
        asset = assets.load_asset(imported_path)
        if isinstance(asset, unreal.StaticMesh):
            mesh = asset
            break
    fault = keep_until_saved.fault_of(mesh)
    if fault:
        raise RuntimeError(f"{fault}: {glb_path}")

    current = mesh.get_path_name().split(".")[0]
    if current != final_asset_path:
        if assets.does_asset_exist(final_asset_path):
            gc.collect()
            try:
                unreal.SystemLibrary.collect_garbage()
            except Exception:
                pass
            assets.delete_asset(final_asset_path)
        if not assets.rename_asset(current, final_asset_path):
            gc.collect()
            try:
                unreal.SystemLibrary.collect_garbage()
            except Exception:
                pass
            if not assets.rename_asset(current, final_asset_path):
                if assets.duplicate_asset(current, final_asset_path):
                    assets.delete_asset(current)
                else:
                    raise RuntimeError(f"Failed renaming imported StaticMesh {current} -> {final_asset_path}")
        mesh = assets.load_asset(final_asset_path)
    return mesh


def _configure_nanite_mesh(
    mesh,
    fallback_pct: float = DEFAULT_NANITE_FALLBACK_PCT,
    use_auto_fallback: bool = False,
    apply_changes: bool = True,
) -> None:
    """Enables Nanite with explicit PERCENT_TRIANGLES Fallback Mesh for Mac Metal / non-Nanite GPUs.

    Never uses NaniteFallbackTarget.AUTO / fallback_relative_error=1.5, which collapses large
    walkable ships (47m-158m) down to 0.32%-1.16% fallback triangles (~12k-20k tris).
    """
    _ = use_auto_fallback  # Kept for signature compatibility; PERCENT_TRIANGLES is always enforced.
    subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    settings = mesh.get_editor_property("nanite_settings")
    settings.set_editor_property("enabled", True)
    settings.set_editor_property("fallback_target", unreal.NaniteFallbackTarget.PERCENT_TRIANGLES)
    settings.set_editor_property("fallback_percent_triangles", max(0.03, min(1.0, float(fallback_pct))))
    subsystem.set_nanite_settings(mesh, settings, bool(apply_changes))


def _configure_glass_overlay_mesh(glass_mesh) -> None:
    """Configures a companion translucent ship glass StaticMesh (`SM_<ship>_glass`):
    Nanite=False, NoCollision (zero ghost collision), bCastShadow=False, no mesh distance field."""
    subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    settings = glass_mesh.get_editor_property("nanite_settings")
    if settings.get_editor_property("enabled"):
        settings.set_editor_property("enabled", False)
        subsystem.set_nanite_settings(glass_mesh, settings, False)
    try:
        build = subsystem.get_lod_build_settings(glass_mesh, 0)
        build.set_editor_property("distance_field_resolution_scale", 0.0)
        subsystem.set_lod_build_settings(glass_mesh, 0, build)
    except Exception:
        pass
    try:
        subsystem.remove_collisions(glass_mesh)
    except Exception:
        pass
    try:
        glass_mesh.set_editor_property("complex_collision_mesh", None)
    except Exception:
        pass
    body = glass_mesh.get_editor_property("body_setup")
    if body is not None:
        try:
            body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
        except Exception:
            pass
        try:
            default_inst = body.get_editor_property("default_instance")
            if default_inst is not None:
                default_inst.set_editor_property("collision_profile_name", "NoCollision")
                default_inst.set_editor_property("collision_enabled", unreal.CollisionEnabled.NO_COLLISION)
                body.set_editor_property("default_instance", default_inst)
        except Exception:
            pass
    try:
        num_sections = len(glass_mesh.get_editor_property("static_materials"))
        for sec_idx in range(max(1, num_sections)):
            subsystem.enable_section_cast_shadow(glass_mesh, False, 0, sec_idx)
    except Exception:
        pass


def _configure_collision_only_mesh(col_mesh) -> None:
    """Configures a paired _c.glb collision mesh (no Nanite, no distance field, walkable complex-as-simple)."""
    subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    settings = col_mesh.get_editor_property("nanite_settings")
    if settings.get_editor_property("enabled"):
        settings.set_editor_property("enabled", False)
        subsystem.set_nanite_settings(col_mesh, settings, False)
    try:
        build = subsystem.get_lod_build_settings(col_mesh, 0)
        build.set_editor_property("distance_field_resolution_scale", 0.0)
        subsystem.set_lod_build_settings(col_mesh, 0, build)
    except Exception:
        pass
    body = col_mesh.get_editor_property("body_setup")
    if body is not None:
        subsystem.remove_collisions(col_mesh)
        body = col_mesh.get_editor_property("body_setup")
        if body is not None:
            body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)


def _attach_walkable_collision(visual_mesh, col_mesh, force_complex: bool) -> None:
    """Pairs visual mesh with its _c.glb collision mesh or enables walkable complex-as-simple,
    clearing stale auto-generated convex hulls so SimpleVsComplex mismatch is always 0.0 cm."""
    subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    if col_mesh is not None:
        try:
            visual_mesh.set_editor_property("complex_collision_mesh", col_mesh)
        except Exception:
            pass
    body = visual_mesh.get_editor_property("body_setup")
    if body is not None and (force_complex or col_mesh is not None):
        if subsystem is not None:
            subsystem.remove_collisions(visual_mesh)
            body = visual_mesh.get_editor_property("body_setup")
        if body is not None:
            body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)


def _assign_materials_to_mesh(mesh, culture: str, default_mi_path: str, manifest_slots: list[str] | None = None) -> int:
    """Maps every StaticMesh material slot to its SpaceGame Tiered / UI / Glass / Emissive / Decal MI
    in a single batched property update to avoid N redundant StaticMesh rebuilds on high-poly ships."""
    assets = unreal.EditorAssetLibrary
    assigned = 0
    static_mats = list(mesh.get_editor_property("static_materials"))
    default_mi = assets.load_asset(default_mi_path) if assets.does_asset_exist(default_mi_path) else None
    mi_cache: dict[str, Any] = {}
    for idx, slot in enumerate(static_mats):
        slot_name = str(slot.get_editor_property("material_slot_name"))
        if (not slot_name or slot_name.lower() in ("none", "worldgridmaterial", "default")) and manifest_slots:
            if idx < len(manifest_slots):
                slot_name = manifest_slots[idx]
        mi_path = resolve_material_instance_path(slot_name, culture=culture, default_mi=default_mi_path)
        if mi_path not in mi_cache:
            mi_cache[mi_path] = assets.load_asset(mi_path) if assets.does_asset_exist(mi_path) else None
        mi = mi_cache[mi_path] or default_mi
        if mi is not None:
            mesh.set_material(idx, mi)
            assigned += 1
    return assigned


def _cleanup_staging_folder(staging_folder: str) -> None:
    """No-op during headless batch imports: AssetImportTask uses save=False so staging placeholder
    materials live only in transient RAM and vanish automatically on editor exit (saving ~10s/mesh)."""
    return


def _default_mi_for_folder(folder_name: str) -> str:
    f = folder_name.lower()
    if f in ("arden_outpost_v1", "starport_town_v2"):
        return f"{MI_ROOT}/MI_PBR_LimestoneClad"
    if f in ("cargo_hub_v1", "groundworks_kit"):
        return f"{MI_ROOT}/MI_PBR_ConcreteBrutalist"
    if f in ("military_v3", "military_v4_5"):
        return f"{MI_ROOT}/MI_MilitaryArmor_Temperate_Pristine"
    if f in ("homestead_v3",):
        return f"{MI_ROOT}/MI_FrontierAdobe_Temperate_Frontier"
    if f in ("mine_v3", "refinery_v3"):
        return f"{MI_ROOT}/MI_IndustrialBrutalist_Temperate_Frontier"
    if f in ("shanty_v3",):
        return f"{MI_ROOT}/MI_ShantySalvage_Temperate_Frontier"
    if f in ("jakku_village_kit", "jakkuvillagekit"):
        return f"{MI_ROOT}/MI_PBR_WarmPlaster"
    if f in ("orbital_v4_specialty_kit", "orbitalv4specialtykit", "orbital_v4", "orbital_v6_megascale_kit", "orbitalv6megascalekit", "orbital_v6"):
        return f"{MI_ROOT}/MI_PBR_BrushedTitanium"
    if f in ("megacity_v6", "macro_arch_kit", "arden_meridian"):
        return f"{MI_ROOT}/MI_PBR_LimestoneClad"
    if f.startswith("microkit"):
        return f"{MI_ROOT}/MI_PBR_DarkSlateMetal"
    if f in ("tesselyards", "vardaaerospace", "aurelianconcord", "tessel_yards", "varda_aerospace", "aurelian_concord") or f.startswith("ship_kit_"):
        return f"{MI_ROOT}/MI_PBR_DarkSlateMetal"
    return f"{MI_ROOT}/MI_PBR_ConcreteBrutalist"


def merge_kit_manifest(installed, kit, selected, fallback_pct=DEFAULT_NANITE_FALLBACK_PCT):
    """Patch just the affected parts in an already complete kit."""
    if (not selected or installed["culture"] != kit["culture"] or
            installed["ue_content_folder"] != kit["ue_content_folder"] or
            installed["part_count"] != len(installed["rows"])):
        raise ValueError("Inconsistent kit or empty selection")
    parts = [p for p in kit["parts"] if p["id"] in selected]
    new_rows = build_kit_ue_manifest(dict(kit, parts=parts), fallback_pct)["rows"]
    index = {r["Name"]: r for r in new_rows}
    matches = [r for r in installed["rows"] if r["Name"] in selected]
    if (set(index) != selected or len(matches) != len(selected) or len(parts) != len(selected) or
            {r["Name"] for r in matches} != selected or
            any(r["StaticMesh"] != index[r["Name"]]["StaticMesh"] for r in matches)):
        raise ValueError("Selected parts do not match installed kit paths")
    # Only geometry, slot use and triangle count change. Sockets and collision
    # paths remain where the original site specifies them.
    changed = ("Triangles", "MaterialSlotMappings", "BoundsMinCm", "BoundsMaxCm")
    return dict(installed, rows=[
        dict(r, **{k: index[r["Name"]][k] for k in changed}) if r["Name"] in selected else r
        for r in installed["rows"]
    ])


def _import_kit_ue(kit: dict[str, Any], fallback_pct: float, force: bool,
                   *, selected: set[str] | None = None) -> dict[str, Any]:
    _require_unreal()
    assets = unreal.EditorAssetLibrary
    ue_folder = kit["ue_content_folder"]
    default_mi = _default_mi_for_kit(kit)
    manifest_lookup = build_manifest_slot_lookup()
    imported_count = 0
    skipped_count = 0
    if selected is not None:
        manifest_file = KIT_DATA_DIR / f"{kit['culture']}_kit.json"
        previous = json.loads(manifest_file.read_text(encoding="utf-8"))
        updated = merge_kit_manifest(previous, kit, selected, fallback_pct)

    for part in kit["parts"]:
        pid = part["id"]
        if selected is not None and pid not in selected:
            continue
        vis_glb = PROJECT / part["visual_glb"]
        col_glb = (PROJECT / part["collision_glb"]) if (part.get("collision_valid") and part.get("collision_glb")) else None
        vis_final = f"{ue_folder}/SM_{pid}"
        col_final = f"{ue_folder}/SM_{pid}_c"

        # Prefer embedded glTF material names directly from the .glb first; fall back to
        # registry / manifest slots only for legacy PLACEHOLDER GLBs.
        glb_slots = read_glb_material_slots(vis_glb)
        slots = glb_slots or part.get("material_slots")
        if (not slots) and pid in manifest_lookup:
            slots = manifest_lookup[pid][1]

        stamp = _compute_stamp(
            [p for p in (vis_glb, col_glb) if p is not None],
            f"{fallback_pct}:{part.get('collision_mode')}:slots={len(slots or [])}",
        )
        expected = [vis_final, col_final] if col_glb else [vis_final]
        if not force and _is_up_to_date(expected, stamp):
            skipped_count += 1
            continue

        col_mesh = None
        if col_glb and col_glb.exists():
            col_mesh = _import_glb_static_mesh(col_glb, f"{ue_folder}/_StagingCol", col_final)
            _configure_collision_only_mesh(col_mesh)
            assets.set_metadata_tag(col_mesh, "SourceStamp", stamp)
            assets.save_asset(col_final, only_if_is_dirty=False)
            _cleanup_staging_folder(f"{ue_folder}/_StagingCol")

        prev_slots = 0
        if assets.does_asset_exist(vis_final):
            _old = assets.load_asset(vis_final)
            if isinstance(_old, unreal.StaticMesh):
                prev_slots = len(_old.get_editor_property("static_materials"))
            _old = None
            gc.collect()

        patched_vis_glb = prepare_multimat_glb(vis_glb, pid, slots)
        vis_mesh = _import_glb_static_mesh(patched_vis_glb, f"{ue_folder}/_StagingVis", vis_final)
        _configure_nanite_mesh(vis_mesh, fallback_pct=fallback_pct)
        _attach_walkable_collision(
            vis_mesh,
            col_mesh,
            force_complex=bool(
                part.get("is_interior")
                or part.get("is_portal")
                or part.get("is_stair")
                or part.get("is_landing_pad")
                or any(tok in pid.lower() for tok in ("pad", "apron", "ramp", "stair", "gangway", "catwalk", "walkway", "bridge", "cargo_deck"))
                or kit["culture"].lower() in ("groundworks_kit", "urban_street_kit", "mine_pit_kit", "military_v4_5")
            ),
        )
        n_assigned = _assign_materials_to_mesh(vis_mesh, kit["culture"], default_mi, slots)
        assigned_mis = []
        for s_item in vis_mesh.get_editor_property("static_materials"):
            m_obj = s_item.get_editor_property("material_interface")
            s_nm = str(s_item.get_editor_property("material_slot_name"))
            assigned_mis.append(f"{s_nm}->{m_obj.get_name() if m_obj else 'None'}")
        unreal.log(
            f"[SpaceGame Importer]   SM_{pid}: slots={prev_slots}->{n_assigned} "
            f"(src={'glb' if glb_slots else 'manifest'}) | {', '.join(assigned_mis)}"
        )
        assets.set_metadata_tag(vis_mesh, "SourceStamp", stamp)
        assets.save_asset(vis_final, only_if_is_dirty=False)
        _cleanup_staging_folder(f"{ue_folder}/_StagingVis")
        imported_count += 1

    if selected is None:
        manifest_file = write_kit_manifest_file(kit, fallback_pct=fallback_pct)
    else:
        # Partial imports preserve every other row, including local sockets and
        # material overrides, even if the live kit has subsequently grown.
        manifest_file.write_text(json.dumps(updated, indent=2) + "\n", encoding="utf-8")
    unreal.log(
        f"[SpaceGame Importer] Kit {kit['culture']} ({kit.get('tier')}): imported={imported_count}, "
        f"up_to_date={skipped_count}, folder={ue_folder}, manifest={manifest_file}"
    )
    return {
        "culture": kit["culture"],
        "tier": kit.get("tier"),
        "ue_folder": ue_folder,
        "imported": imported_count,
        "skipped": skipped_count,
        "manifest": str(manifest_file),
    }


def import_meridian_landmarks(fallback_pct: float = DEFAULT_NANITE_FALLBACK_PCT, force: bool = False) -> dict[str, Any]:
    """Imports Port Meridian's bespoke capital landmarks into BOTH /Game/Art/Modular/arden_meridian/
    and /Game/Art/Cities/ArdenMeridian/ with all named multi-material slots preserved."""
    _require_unreal()
    assets = unreal.EditorAssetLibrary
    mf_path = PROJECT / "SourceAssets" / "generated" / "cities" / "arden_meridian" / "meridian_landmarks_manifest.json"
    if not mf_path.exists():
        unreal.log_warning(f"[SpaceGame Importer] Missing Meridian landmarks manifest: {mf_path}")
        return {"imported": 0, "skipped": 0, "assets": []}

    data = json.loads(mf_path.read_text(encoding="utf-8"))
    mod_folder = "/Game/Art/Modular/arden_meridian"
    city_folder = data.get("ue_content_folder", "/Game/Art/Cities/ArdenMeridian")
    default_mi = f"{MI_ROOT}/MI_PBR_LimestoneClad"
    imported = 0
    skipped = 0
    out_assets: list[str] = []

    for lm in data.get("landmarks", []):
        pid = lm["id"]
        vis_glb = PROJECT / lm["visual_glb"]
        if not vis_glb.exists():
            unreal.log_warning(f"[SpaceGame Importer] Missing Meridian GLB: {vis_glb}")
            continue
        slots = [str(s) for s in lm.get("material_slots", [])]
        mod_final = f"{mod_folder}/SM_{pid}"
        city_final = f"{city_folder}/SM_{pid}"
        stamp = _compute_stamp([vis_glb], f"meridian:{fallback_pct}:slots={len(slots)}")

        if not force and _is_up_to_date([mod_final, city_final], stamp):
            mesh = assets.load_asset(mod_final)
            if mesh is not None and len(mesh.get_editor_property("static_materials")) >= max(1, len(slots)):
                _assign_materials_to_mesh(mesh, "arden_meridian", default_mi, slots)
                assets.save_asset(mod_final, only_if_is_dirty=False)
                cmesh = assets.load_asset(city_final)
                if cmesh is not None:
                    _assign_materials_to_mesh(cmesh, "arden_meridian", default_mi, slots)
                    assets.save_asset(city_final, only_if_is_dirty=False)
                skipped += 1
                out_assets.extend([mod_final, city_final])
                continue

        patched = prepare_multimat_glb(vis_glb, pid, slots)
        vis_mesh = _import_glb_static_mesh(patched, f"{mod_folder}/_StagingVis", mod_final)
        _configure_nanite_mesh(vis_mesh, fallback_pct=fallback_pct)
        _attach_walkable_collision(vis_mesh, None, force_complex=True)
        n_assigned = _assign_materials_to_mesh(vis_mesh, "arden_meridian", default_mi, slots)
        assets.set_metadata_tag(vis_mesh, "SourceStamp", stamp)
        assets.save_asset(mod_final, only_if_is_dirty=False)
        _cleanup_staging_folder(f"{mod_folder}/_StagingVis")

        # Mirror to /Game/Art/Cities/ArdenMeridian/ for meridian_v2.json references
        if assets.does_asset_exist(city_final):
            assets.delete_asset(city_final)
        assets.duplicate_asset(mod_final, city_final)
        assets.save_asset(city_final, only_if_is_dirty=False)

        imported += 1
        out_assets.extend([mod_final, city_final])
        unreal.log(f"[SpaceGame Importer] Meridian Landmark SM_{pid}: {n_assigned} slots -> {mod_final} & {city_final}")

    return {"imported": imported, "skipped": skipped, "assets": out_assets}


def import_groundworks_kit(fallback_pct: float = DEFAULT_NANITE_FALLBACK_PCT, force: bool = False) -> dict[str, Any]:
    """Imports the 12-module groundworks_kit (terraces, roads, tracks, stairs, retaining walls) into
    /Game/Art/Modular/groundworks_kit/ with all multi-material slots and walkable collision."""
    _require_unreal()
    assets = unreal.EditorAssetLibrary
    mf_path = PROJECT / "SourceAssets" / "generated" / "loc_kit" / "groundworks_kit" / "groundworks_kit_manifest.json"
    if not mf_path.exists():
        return {"imported": 0, "skipped": 0}

    data = json.loads(mf_path.read_text(encoding="utf-8"))
    ue_folder = data.get("ue_content_folder", "/Game/Art/Modular/groundworks_kit")
    default_mi = f"{MI_ROOT}/MI_PBR_ConcreteBrutalist"
    imported = 0
    skipped = 0

    for mod in data.get("modules", []):
        pid = mod["id"]
        vis_glb = PROJECT / mod["visual_glb"]
        if not vis_glb.exists():
            continue
        slots = [str(s) for s in mod.get("materials", [])]
        vis_final = f"{ue_folder}/SM_{pid}"
        stamp = _compute_stamp([vis_glb], f"groundworks:{fallback_pct}:slots={len(slots)}")

        if not force and _is_up_to_date([vis_final], stamp):
            mesh = assets.load_asset(vis_final)
            if mesh is not None and len(mesh.get_editor_property("static_materials")) >= max(1, len(slots)):
                _assign_materials_to_mesh(mesh, "groundworks_kit", default_mi, slots)
                assets.save_asset(vis_final, only_if_is_dirty=False)
                skipped += 1
                continue

        patched = prepare_multimat_glb(vis_glb, pid, slots)
        vis_mesh = _import_glb_static_mesh(patched, f"{ue_folder}/_StagingVis", vis_final)
        _configure_nanite_mesh(vis_mesh, fallback_pct=fallback_pct)
        _attach_walkable_collision(vis_mesh, None, force_complex=True)
        n_assigned = _assign_materials_to_mesh(vis_mesh, "groundworks_kit", default_mi, slots)
        assets.set_metadata_tag(vis_mesh, "SourceStamp", stamp)
        assets.save_asset(vis_final, only_if_is_dirty=False)
        _cleanup_staging_folder(f"{ue_folder}/_StagingVis")
        imported += 1
        unreal.log(f"[SpaceGame Importer] Groundworks SM_{pid}: {n_assigned} slots -> {vis_final}")

    return {"imported": imported, "skipped": skipped}


def remap_all_modular_materials(
    cultures: list[str] | None = None,
    restore_collapsed: bool = True,
    fallback_pct: float = DEFAULT_NANITE_FALLBACK_PCT,
    include_meridian: bool = True,
    include_groundworks: bool = True,
) -> dict[str, Any]:
    """Audits and reassigns EVERY material slot on every StaticMesh in /Game/Art/Modular/.
    When restore_collapsed=True, any StaticMesh whose glTF import collapsed N primitives into 1 slot
    is cleanly re-imported through prepare_multimat_glb() to restore all N named material slots."""
    _require_unreal()
    assets = unreal.EditorAssetLibrary
    manifest_lookup = build_manifest_slot_lookup()
    allowed = {c.strip().lower() for c in cultures} if cultures else None

    meridian_report = None
    groundworks_report = None
    if include_meridian and (allowed is None or "arden_meridian" in allowed):
        meridian_report = import_meridian_landmarks(fallback_pct=fallback_pct, force=False)
    if include_groundworks and (allowed is None or "groundworks_kit" in allowed):
        groundworks_report = import_groundworks_kit(fallback_pct=fallback_pct, force=False)

    # If any previously interrupted run deleted a MicroKit mesh before renaming, restore it cleanly.
    if allowed is None or "microkit" in allowed:
        for pid_chk, (src_glb_chk, slots_chk) in manifest_lookup.items():
            if src_glb_chk.parent.name == "micro_kit":
                mk_ap = f"/Game/Art/Modular/MicroKit/SM_{pid_chk}"
                if not assets.does_asset_exist(mk_ap):
                    patched = prepare_multimat_glb(src_glb_chk, pid_chk, slots_chk)
                    m_new = _import_glb_static_mesh(patched, "/Game/Art/Modular/MicroKit/_StagingVis", mk_ap)
                    _configure_nanite_mesh(m_new, fallback_pct=fallback_pct)
                    _attach_walkable_collision(m_new, None, force_complex=True)
                    _assign_materials_to_mesh(m_new, "MicroKit", _default_mi_for_folder("MicroKit"), slots_chk)
                    assets.save_asset(mk_ap, only_if_is_dirty=False)
                    _cleanup_staging_folder("/Game/Art/Modular/MicroKit/_StagingVis")
                    unreal.log(f"[SpaceGame Importer] Restored missing MicroKit asset {mk_ap}")

    all_assets = sorted(assets.list_assets("/Game/Art/Modular", recursive=True, include_folder=False))
    meshes_processed = 0
    meshes_restored = 0
    meshes_remapped_only = 0
    total_slots_assigned = 0
    errors: list[str] = []

    for ap_full in all_assets:
        ap = ap_full.split(".")[0]
        if "/_Staging" in ap:
            continue
        short_name = ap.rsplit("/", 1)[-1]
        if not short_name.startswith("SM_") or short_name.endswith("_c"):
            continue
        folder_name = ap.split("/Game/Art/Modular/", 1)[-1].split("/", 1)[0]
        if allowed is not None and folder_name.lower() not in allowed:
            continue

        obj = assets.load_asset(ap)
        if not isinstance(obj, unreal.StaticMesh):
            continue

        pid = short_name[3:]  # strip "SM_"
        default_mi = _default_mi_for_folder(folder_name)
        if folder_name.lower() == "military_v4_5":
            pl = pid.lower()
            if "carrier" in pl:
                default_mi = f"{MI_ROOT}/MI_PBR_AsphaltPad"
            elif "pier" in pl or "barricade" in pl:
                default_mi = f"{MI_ROOT}/MI_PBR_ConcreteBrutalist"
            elif "hangar" in pl or "bunker" in pl or "railgun" in pl:
                default_mi = f"{MI_ROOT}/MI_PBR_ForgedGunmetal"
            else:
                default_mi = f"{MI_ROOT}/MI_PBR_DarkSlateMetal"
        static_mats = obj.get_editor_property("static_materials")
        cur_slot_count = len(static_mats)
        lookup_entry = manifest_lookup.get(pid)
        glb_src = lookup_entry[0] if lookup_entry else None
        if glb_src is None:
            cand_glb = PROJECT / "SourceAssets" / "generated" / "loc_kit" / folder_name / f"{pid}.glb"
            if cand_glb.exists():
                glb_src = cand_glb
        glb_slots = read_glb_material_slots(glb_src) if glb_src else []
        manifest_slots = glb_slots or (lookup_entry[1] if lookup_entry else None)

        did_restore = False
        if restore_collapsed and cur_slot_count <= 1 and glb_src is not None and manifest_slots and len(manifest_slots) > 1:
            src_glb, slots = glb_src, manifest_slots
            patched_glb = prepare_multimat_glb(src_glb, pid, slots)
            if patched_glb != src_glb or len(glb_slots) > 1:
                try:
                    staging_folder = f"/Game/Art/Modular/{folder_name}/_StagingVis"
                    # Preserve paired _c collision mesh reference if present
                    col_ap = f"{ap}_c"
                    col_mesh = assets.load_asset(col_ap) if assets.does_asset_exist(col_ap) else None
                    prev_force_complex = False
                    body = obj.get_editor_property("body_setup")
                    if body is not None:
                        prev_force_complex = (
                            body.get_editor_property("collision_trace_flag")
                            == unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
                        )
                    # Release ALL Python refs to the old StaticMesh before deleting & re-importing it!
                    body = None
                    static_mats = None
                    obj = None
                    gc.collect()

                    obj = _import_glb_static_mesh(patched_glb, staging_folder, ap)
                    _configure_nanite_mesh(obj, fallback_pct=fallback_pct)
                    _attach_walkable_collision(obj, col_mesh, force_complex=prev_force_complex or (col_mesh is None))
                    n_assigned = _assign_materials_to_mesh(obj, folder_name, default_mi, slots)
                    assets.save_asset(ap, only_if_is_dirty=False)
                    _cleanup_staging_folder(staging_folder)
                    total_slots_assigned += n_assigned
                    meshes_restored += 1
                    did_restore = True
                except Exception as exc:
                    errors.append(f"Failed restoring {ap}: {exc}")
                    unreal.log_error(f"[SpaceGame Importer] Failed restoring {ap}: {exc}")
                    obj = assets.load_asset(ap) if assets.does_asset_exist(ap) else None

        if not did_restore and obj is not None:
            n_assigned = _assign_materials_to_mesh(obj, folder_name, default_mi, manifest_slots)
            assets.save_asset(ap, only_if_is_dirty=False)
            total_slots_assigned += n_assigned
            meshes_remapped_only += 1

        meshes_processed += 1
        if meshes_processed % 25 == 0:
            unreal.log(
                f"[SpaceGame Importer] Progress: {meshes_processed} meshes "
                f"(restored={meshes_restored}, remapped={meshes_remapped_only}, slots={total_slots_assigned})"
            )

    unreal.log(
        f"[SpaceGame Importer] Remap complete: processed={meshes_processed}, "
        f"restored_multimat={meshes_restored}, remapped_inplace={meshes_remapped_only}, "
        f"total_slots={total_slots_assigned}, errors={len(errors)}"
    )
    return {
        "mode": "remap_materials_only",
        "ok": len(errors) == 0,
        "meshes_processed": meshes_processed,
        "meshes_restored_multimat": meshes_restored,
        "meshes_remapped_inplace": meshes_remapped_only,
        "total_slots_assigned": total_slots_assigned,
        "meridian": meridian_report,
        "groundworks": groundworks_report,
        "errors": errors,
    }


def _import_ship_ue(ship: dict[str, Any], fallback_pct: float, force: bool) -> dict[str, Any]:
    _require_unreal()
    assets = unreal.EditorAssetLibrary
    ue_folder = ship["ue_content_folder"]
    default_mi = f"{MI_ROOT}/MI_PBR_BrushedTitanium"
    imported_count = 0
    skipped_count = 0

    for var in ship["variants"]:
        vid = var["id"]
        vis_glb = PROJECT / var["visual_glb"]
        ue5_glb = vis_glb.with_name(f"{vid}_ue5.glb")
        if ue5_glb.exists():
            vis_glb = ue5_glb
        col_glb = (PROJECT / var["collision_glb"]) if var.get("collision_glb") else None
        vis_final = f"{ue_folder}/SM_{vid}"
        glass_final = f"{ue_folder}/SM_{vid}_glass"
        col_final = f"{ue_folder}/SM_{vid}_c"

        glb_slots = read_glb_material_slots(vis_glb)
        slots = glb_slots or var.get("material_slots")
        ship_fb_pct = max(float(fallback_pct), DEFAULT_NANITE_FALLBACK_PCT)
        has_translucent_slots = any(
            is_translucent_ship_material_slot(s, culture=ship["ship_id"], default_mi=default_mi)
            for s in (slots or [])
        )
        stamp = _compute_stamp(
            [p for p in (vis_glb, col_glb) if p is not None],
            f"ship_opaque_split:{ship_fb_pct:.3f}:slots={len(slots or [])}:glass={int(has_translucent_slots)}",
        )
        expected = [vis_final]
        if has_translucent_slots:
            expected.append(glass_final)
        if col_glb:
            expected.append(col_final)
        if not force and _is_up_to_date(expected, stamp):
            skipped_count += 1
            continue

        col_mesh = None
        if col_glb and col_glb.exists():
            col_mesh = _import_glb_static_mesh(col_glb, f"{ue_folder}/_StagingCol", col_final)
            _configure_collision_only_mesh(col_mesh)
            assets.set_metadata_tag(col_mesh, "SourceStamp", stamp)
            assets.save_asset(col_final, only_if_is_dirty=False)

        # Split translucent canopy/bridge glass primitives into a separate non-Nanite SM_<vid>_glass
        # overlay so SM_<vid> carries strictly 0 BLEND_Translucent slots and renders as 100% live
        # UE 5.8 Nanite (3.8M tris, zero FallbackRelativeError decimation, zero Invalid material logs!).
        PATCHED_GLB_STAGING.mkdir(parents=True, exist_ok=True)
        opaque_glb_path = PATCHED_GLB_STAGING / f"{vid}_opaque.glb"
        glass_glb_path = PATCHED_GLB_STAGING / f"{vid}_glass.glb"
        split_info = split_v7_glb_opaque_and_glass(
            vis_glb,
            opaque_glb_path,
            glass_glb_path,
            culture=ship["ship_id"],
            default_mi=default_mi,
            slot_names_override=slots,
        )

        vis_mesh = _import_glb_static_mesh(opaque_glb_path, f"{ue_folder}/_StagingVis", vis_final)
        opaque_tris = max(1, int(split_info.get("opaque_triangles", 0)))
        unreal.log(f"[SpaceGame Importer]   SM_{vid}: step1 imported ({opaque_tris:,} tris), assigning materials...")
        n_assigned = _assign_materials_to_mesh(vis_mesh, ship["ship_id"], default_mi, split_info["opaque_slots"])
        unreal.log(f"[SpaceGame Importer]   SM_{vid}: step2 assigned {n_assigned} opaque materials, attaching _c collision...")
        _attach_walkable_collision(vis_mesh, col_mesh, force_complex=True)
        cur_nanite = vis_mesh.get_editor_property("nanite_settings")
        already_nanite = bool(cur_nanite.get_editor_property("enabled"))
        if already_nanite and opaque_tris >= 1_000_000:
            # Interchange already built the full 100% opaque Nanite cluster hierarchy (0 translucent slots ->
            # UE 5.8 Vulkan renders 100% of all 1M-3.8M Nanite triangles, never the fallback mesh).
            # Skipping a redundant second StaticMesh::Build() avoids multi-minute MikkTSpace/LightmapUV stalls.
            unreal.log(
                f"[SpaceGame Importer]   SM_{vid}: step3 Interchange Nanite already enabled on {opaque_tris:,}-tri "
                f"opaque hull (skipping redundant 2nd full rebuild)!"
            )
            effective_ship_fb_pct = float(cur_nanite.get_editor_property("fallback_percent_triangles"))
        else:
            effective_ship_fb_pct = min(ship_fb_pct, 150000.0 / float(opaque_tris))
            effective_ship_fb_pct = max(0.05, min(1.0, effective_ship_fb_pct))
            unreal.log(
                f"[SpaceGame Importer]   SM_{vid}: step3 configuring Nanite (fb={effective_ship_fb_pct*100:.1f}%)..."
            )
            _configure_nanite_mesh(vis_mesh, fallback_pct=effective_ship_fb_pct, apply_changes=True)
        assigned_mis = []
        for s_item in vis_mesh.get_editor_property("static_materials"):
            m_obj = s_item.get_editor_property("material_interface")
            s_nm = str(s_item.get_editor_property("material_slot_name"))
            assigned_mis.append(f"{s_nm}->{m_obj.get_name() if m_obj else 'None'}")
        unreal.log(
            f"[SpaceGame Importer]   Ship SM_{vid} (100% Opaque Nanite, fb={effective_ship_fb_pct*100:.1f}%): "
            f"tris={split_info['opaque_triangles']:,}, slots={n_assigned} "
            f"(src={'glb' if glb_slots else 'manifest'}) | {', '.join(assigned_mis)}"
        )
        assets.set_metadata_tag(vis_mesh, "SourceStamp", stamp)
        assets.save_asset(vis_final, only_if_is_dirty=False)

        if split_info["has_glass"] and glass_glb_path.exists():
            glass_mesh = _import_glb_static_mesh(glass_glb_path, f"{ue_folder}/_StagingGlass", glass_final)
            g_assigned = _assign_materials_to_mesh(
                glass_mesh, ship["ship_id"], f"{MI_ROOT}/MI_PBR_Glass_Tinted", split_info["glass_slots"]
            )
            _configure_glass_overlay_mesh(glass_mesh)
            assets.set_metadata_tag(glass_mesh, "SourceStamp", stamp)
            assets.save_asset(glass_final, only_if_is_dirty=False)
            unreal.log(
                f"[SpaceGame Importer]   Ship SM_{vid}_glass (Non-Nanite Translucent, NoCollision, CastShadow=False): "
                f"tris={split_info['glass_triangles']:,}, slots={g_assigned} ({', '.join(split_info['glass_slots'])})"
            )
        imported_count += 1

    # Articulated landing gear / ramp / bay door sub-parts (e.g., Wyvern V4.5)
    for ap in ship.get("articulated_parts", []):
        ap_glb = PROJECT / ap["file"]
        ap_final = f"{ue_folder}/Parts/SM_{ship['ship_id']}_{ap['name']}"
        stamp = _compute_stamp([ap_glb], f"ship_part:{fallback_pct}")
        if not force and _is_up_to_date([ap_final], stamp):
            skipped_count += 1
            continue
        ap_mesh = _import_glb_static_mesh(ap_glb, f"{ue_folder}/_StagingParts", ap_final)
        _configure_nanite_mesh(ap_mesh, fallback_pct=fallback_pct)
        _attach_walkable_collision(ap_mesh, None, force_complex=("ramp" in ap["name"].lower()))
        _assign_materials_to_mesh(ap_mesh, ship["ship_id"], default_mi)
        assets.set_metadata_tag(ap_mesh, "SourceStamp", stamp)
        assets.save_asset(ap_final, only_if_is_dirty=False)
        imported_count += 1

    unreal.log(f"[SpaceGame Importer] Ship {ship['ship_id']}: imported={imported_count}, up_to_date={skipped_count}")
    return {"ship_id": ship["ship_id"], "imported": imported_count, "skipped": skipped_count}


# ---------------------------------------------------------------------------
# Public Entry Point (UE5 Live Import OR Standalone --dry-run Verification)
# ---------------------------------------------------------------------------

def import_all(
    cultures: list[str] | None = None,
    ships: list[str] | None = None,
    skip_kits: bool = False,
    skip_ships: bool = False,
    include_archived: bool = False,
    dry_run: bool = False,
    write_manifests: bool = False,
    fallback_pct: float = DEFAULT_NANITE_FALLBACK_PCT,
    force: bool = False,
    registry_path: Path = REGISTRY_PATH,
) -> dict[str, Any]:
    """Runs full modular kit + hero ship import (or complete offline dry-run verification)."""
    registry = load_registry(registry_path)

    selected_kits = []
    if not skip_kits:
        allowed_c = {c.strip().lower() for c in cultures} if cultures else None
        seen_dirs: set[str] = set()
        for kit in registry.get("modular_kits", []):
            if not kit.get("import_approved", True) and not include_archived:
                continue
            if allowed_c is None or kit["culture"].lower() in allowed_c or kit["dir_name"].lower() in allowed_c:
                selected_kits.append(kit)
                seen_dirs.add(kit["dir_name"].lower())
        # Support explicitly targeting legacy `shanty_modular` (-> /Game/Art/Modular/FrontierShanty)
        # without re-importing legacy kits during full default runs.
        shanty_aliases = {"shanty_modular", "frontiershanty", "frontier_shanty"}
        if allowed_c is not None and (allowed_c & shanty_aliases) and "shanty_modular" not in seen_dirs:
            sm_kit = _load_shanty_modular_kit()
            if sm_kit is not None:
                selected_kits.append(sm_kit)
                seen_dirs.add("shanty_modular")
        jakku_aliases = {"jakku_village_kit", "jakkuvillagekit", "jakku_village"}
        if (allowed_c is None or (allowed_c & jakku_aliases)) and "jakku_village_kit" not in seen_dirs:
            jv_kit = _load_jakku_village_kit()
            if jv_kit is not None:
                selected_kits.append(jv_kit)
                seen_dirs.add("jakku_village_kit")
        orb4_aliases = {"orbital_v4_specialty_kit", "orbitalv4specialtykit", "orbital_v4"}
        if (allowed_c is None or (allowed_c & orb4_aliases)) and "orbital_v4_specialty_kit" not in seen_dirs:
            orb4_kit = _load_orbital_v4_specialty_kit()
            if orb4_kit is not None:
                selected_kits.append(orb4_kit)
                seen_dirs.add("orbital_v4_specialty_kit")
        orb6_aliases = {"orbital_v6_megascale_kit", "orbitalv6megascalekit", "orbital_v6"}
        if (allowed_c is None or (allowed_c & orb6_aliases)) and "orbital_v6_megascale_kit" not in seen_dirs:
            orb6_kit = _load_orbital_v6_megascale_kit()
            if orb6_kit is not None:
                selected_kits.append(orb6_kit)
                seen_dirs.add("orbital_v6_megascale_kit")
        anc4_aliases = {"orbital_anchorage_mining_refinery_kit", "orbital_anchorage_kit", "anchorage_v4"}
        if (allowed_c is None or (allowed_c & anc4_aliases)) and "orbital_anchorage_mining_refinery_kit" not in seen_dirs:
            anc4_kit = _load_orbital_anchorage_mining_refinery_kit()
            if anc4_kit is not None:
                selected_kits.append(anc4_kit)
                seen_dirs.add("orbital_anchorage_mining_refinery_kit")
        statues_aliases = {"civic_plaza_statues_kit", "civicplazastatueskit", "civic_statues"}
        if (allowed_c is None or (allowed_c & statues_aliases)) and "civic_plaza_statues_kit" not in seen_dirs:
            statues_kit = _load_civic_plaza_statues_kit()
            if statues_kit is not None:
                selected_kits.append(statues_kit)
                seen_dirs.add("civic_plaza_statues_kit")
        seam_aliases = {"meridian_seam_plazas_kit", "meridianseamplazaskit", "meridian_seam_plazas", "meridian_seams"}
        if (allowed_c is None or (allowed_c & seam_aliases)) and "meridian_seam_plazas_kit" not in seen_dirs:
            seam_kit = _load_meridian_seam_plazas_kit()
            if seam_kit is not None:
                selected_kits.append(seam_kit)
                seen_dirs.add("meridian_seam_plazas_kit")
        for key, aliases in _URBAN_KIT_ALIASES.items():
            if key in seen_dirs or (allowed_c is not None and not allowed_c.intersection(aliases | {key})):
                continue
            urban_kit = _load_urban_kit(key)
            if urban_kit is not None:
                selected_kits.append(urban_kit)
                seen_dirs.add(key)
        arch_furn_aliases = {
            "arch_interior_furniture",
            "archinteriorfurniture",
            "tier3_interior_doors",
            "interior_doors",
        }
        if allowed_c is not None and (allowed_c & arch_furn_aliases) and "arch_interior_furniture" not in seen_dirs:
            arch_kit = _load_arch_interior_furniture_kit(include_unexported_doors=False)
            if arch_kit is not None:
                selected_kits.append(arch_kit)
                seen_dirs.add("arch_interior_furniture")
        mn_aliases = {
            "meridian_next_chunks_kit",
            "meridiannextchunkskit",
            "meridian_next_ground_kit",
            "meridian_next_chunks",
        }
        if allowed_c is not None and (allowed_c & mn_aliases) and "meridian_next_chunks_kit" not in seen_dirs:
            mn_kit = _load_meridian_next_chunks_kit()
            if mn_kit is not None:
                selected_kits.append(mn_kit)
                seen_dirs.add("meridian_next_chunks_kit")

    selected_ships = []
    skipped_archived_ships: list[str] = []
    if not skip_ships:
        allowed_s = {s.strip().lower() for s in ships} if ships else None
        for ship in registry.get("hero_ships", []):
            sid = ship["ship_id"].lower()
            explicitly_requested = allowed_s is not None and sid in allowed_s
            if not ship.get("import_approved", True) and not include_archived and not explicitly_requested:
                skipped_archived_ships.append(ship["ship_id"])
                continue
            if allowed_s is None or sid in allowed_s:
                selected_ships.append(ship)

    errors: list[str] = []
    kit_reports: list[dict[str, Any]] = []
    ship_reports: list[dict[str, Any]] = []
    manifests_written: list[str] = []

    if dry_run or unreal is None:
        if not dry_run and unreal is None:
            raise RuntimeError("Not inside Unreal Editor Python. Pass --dry-run to validate offline.")

        total_parts = 0
        total_col_required = 0
        total_col_pairs = 0
        total_slots_mapped = 0
        unmapped_slots: list[str] = []
        family_counts: dict[str, int] = {
            "M_SpaceGame_TieredMaster": 0,
            "M_SpaceGame_UI_Screen": 0,
            "M_SpaceGame_PadSurface": 0,
            "M_SpaceGame_SignageSurface": 0,
            "M_SpaceGame_Glass": 0,
            "M_SpaceGame_Emissive": 0,
            "MI_PBR_ForgedGunmetal": 0,
        }

        for kit in selected_kits:
            km = build_kit_ue_manifest(kit, fallback_pct=fallback_pct)
            col_req = bool(kit.get("collision_required", True))
            k_missing = 0
            for part in kit["parts"]:
                total_parts += 1
                vpath = PROJECT / part["visual_glb"]
                if not vpath.exists():
                    errors.append(f"Missing visual GLB: {part['visual_glb']}")
                    k_missing += 1
                if col_req:
                    total_col_required += 1
                    col_rel = part.get("collision_glb")
                    if col_rel and (PROJECT / col_rel).exists():
                        total_col_pairs += 1
                    else:
                        errors.append(f"Missing collision GLB: {col_rel or part['id'] + '_c.glb'}")
                        k_missing += 1
            for row in km["rows"]:
                for slot_nm, mi_path in row["MaterialSlotMappings"].items():
                    if slot_nm != "default":
                        chk = resolve_material_instance_path(
                            slot_nm, culture=kit["culture"], default_mi=UNMAPPED_SENTINEL
                        )
                        if chk == UNMAPPED_SENTINEL:
                            unmapped_slots.append(f"{kit['culture']}:{row['Name']}:{slot_nm}")
                    total_slots_mapped += 1
                    fam = classify_material_family(mi_path)
                    family_counts[fam] = family_counts.get(fam, 0) + 1
            if write_manifests:
                mp = write_kit_manifest_file(kit, fallback_pct=fallback_pct)
                manifests_written.append(str(mp))
            kit_reports.append(
                {
                    "culture": kit["culture"],
                    "tier": kit.get("tier", "tier2_3_flagship_nanite"),
                    "ue_folder": kit["ue_content_folder"],
                    "parts": kit["part_count"],
                    "collision_required": col_req,
                    "collision_pairs": kit["collision_glbs_valid"],
                    "triangles": kit["total_triangles"],
                    "missing": k_missing,
                    "zero_h_ok": kit["zero_helicopter_h_passed"],
                }
            )

        for ship in selected_ships:
            s_missing = 0
            for var in ship["variants"]:
                vpath = PROJECT / var["visual_glb"]
                if not vpath.exists():
                    errors.append(f"Missing ship visual GLB: {var['visual_glb']}")
                    s_missing += 1
                if var.get("collision_glb") and not (PROJECT / var["collision_glb"]).exists():
                    errors.append(f"Missing ship collision GLB: {var['collision_glb']}")
                    s_missing += 1
                glb_slots = read_glb_material_slots(vpath) if vpath.exists() else []
                eff_slots = glb_slots or var.get("material_slots", [])
                for slot in eff_slots:
                    chk = resolve_material_instance_path(
                        slot, culture=ship["ship_id"], default_mi=UNMAPPED_SENTINEL
                    )
                    if chk == UNMAPPED_SENTINEL:
                        unmapped_slots.append(f"{ship['ship_id']}:{var['id']}:{slot}")
                    mi_path = resolve_material_instance_path(slot, culture=ship["ship_id"])
                    total_slots_mapped += 1
                    fam = classify_material_family(mi_path)
                    family_counts[fam] = family_counts.get(fam, 0) + 1
            for ap in ship.get("articulated_parts", []):
                if not (PROJECT / ap["file"]).exists():
                    errors.append(f"Missing ship articulated part GLB: {ap['file']}")
                    s_missing += 1
            ship_reports.append(
                {
                    "ship_id": ship["ship_id"],
                    "status": ship.get("status", "approved_hero"),
                    "ue_folder": ship["ue_content_folder"],
                    "variants": len(ship["variants"]),
                    "articulated_parts": len(ship.get("articulated_parts", [])),
                    "triangles": ship.get("unique_triangles", sum(v["total_triangles"] for v in ship["variants"])),
                    "missing": s_missing,
                }
            )
        if write_manifests and selected_ships:
            smp = write_ships_manifest_file(selected_ships, fallback_pct=fallback_pct)
            manifests_written.append(str(smp))

        return {
            "mode": "dry_run",
            "ok": len(errors) == 0 and len(unmapped_slots) == 0,
            "nanite_fallback_percent": fallback_pct,
            "kits_checked": len(kit_reports),
            "total_modular_parts": total_parts,
            "total_collision_required": total_col_required,
            "total_collision_pairs": total_col_pairs,
            "ships_checked": len(ship_reports),
            "skipped_archived_ships": skipped_archived_ships,
            "material_slots_mapped": total_slots_mapped,
            "unmapped_slot_count": len(unmapped_slots),
            "unmapped_slots": unmapped_slots[:50],
            "material_family_counts": family_counts,
            "ui_screen_slots_mapped": family_counts["M_SpaceGame_UI_Screen"],
            "forged_gunmetal_slots_mapped": family_counts["MI_PBR_ForgedGunmetal"],
            "manifests_written": manifests_written,
            "kits": kit_reports,
            "ships": ship_reports,
            "errors": errors,
        }

    # Live UE 5.8 Editor Import
    for kit in selected_kits:
        kit_reports.append(_import_kit_ue(kit, fallback_pct=fallback_pct, force=force))
    for ship in selected_ships:
        ship_reports.append(_import_ship_ue(ship, fallback_pct=fallback_pct, force=force))
    if selected_ships:
        manifests_written.append(str(write_ships_manifest_file(selected_ships, fallback_pct=fallback_pct)))

    return {
        "mode": "unreal_editor",
        "ok": True,
        "nanite_fallback_percent": fallback_pct,
        "kits": kit_reports,
        "ships": ship_reports,
        "skipped_archived_ships": skipped_archived_ships,
        "manifests_written": manifests_written,
    }


def _parse_csv_list(items: list[str] | None) -> list[str] | None:
    if not items:
        return None
    out: list[str] = []
    for item in items:
        out.extend([tok.strip() for tok in item.split(",") if tok.strip()])
    return out or None


def main() -> None:
    parser = argparse.ArgumentParser(
        description="SpaceGame UE 5.8 Nanite Modular Kit & Hero Ship Importer."
    )
    parser.add_argument("--dry-run", action="store_true", help="Verify all assets, collision pairs & mappings outside UE5.")
    parser.add_argument("--remap-materials-only", action="store_true", help="Fast audit & remap of all /Game/Art/Modular/ StaticMesh material slots (restoring collapsed 1-slot GLBs).")
    parser.add_argument("--no-restore-collapsed", action="store_true", help="With --remap-materials-only, skip re-importing collapsed 1-slot meshes and remap existing slots only.")
    parser.add_argument("--import-meridian", action="store_true", help="Import Port Meridian capital landmarks only.")
    parser.add_argument("--import-groundworks", action="store_true", help="Import the 12-module groundworks_kit only.")
    parser.add_argument("--cultures", "--kits", dest="cultures", nargs="+", default=None, help="Filter modular kit cultures/folders (space or comma separated; supports shanty_modular).")
    parser.add_argument("--ships", nargs="+", default=None, help="Filter hero ships (space or comma separated).")
    parser.add_argument("--skip-kits", action="store_true", help="Skip modular architectural kits.")
    parser.add_argument("--skip-ships", action="store_true", help="Skip hero ships.")
    parser.add_argument("--include-archived", action="store_true", help="Also include archived/experimental ships.")
    parser.add_argument("--write-manifests", action="store_true", help="Write Content/Data/ModularKits/*.json even in --dry-run.")
    parser.add_argument("--fallback-percent", type=float, default=DEFAULT_NANITE_FALLBACK_PCT, help="Nanite Fallback Mesh triangle fraction (default: 0.15).")
    parser.add_argument("--force", action="store_true", help="Re-import assets even when SourceStamp matches.")
    parser.add_argument("--registry", type=Path, default=REGISTRY_PATH, help="Path to modular_master_registry.json.")
    args, _unknown = parser.parse_known_args()

    # Allow driving import/remap modes cleanly via `Tools/cloud_ue.py script` environment variables
    env_remap = os.environ.get("SPACEGAME_REMAP_ONLY", "").strip().lower() in ("1", "true", "yes")
    env_cultures = (
        os.environ.get("SPACEGAME_KITS")
        or os.environ.get("SPACEGAME_CULTURES")
        or os.environ.get("SPACEGAME_REMAP_CULTURES")
        or ""
    ).strip()
    env_ships = os.environ.get("SPACEGAME_SHIPS", "").strip()
    env_restore = os.environ.get("SPACEGAME_RESTORE_COLLAPSED", "1").strip().lower() not in ("0", "false", "no")
    env_skip_kits = os.environ.get("SPACEGAME_SKIP_KITS", "").strip().lower() in ("1", "true", "yes")
    env_skip_ships = os.environ.get("SPACEGAME_SKIP_SHIPS", "").strip().lower() in ("1", "true", "yes")
    env_include_archived = os.environ.get("SPACEGAME_INCLUDE_ARCHIVED", "").strip().lower() in ("1", "true", "yes")
    env_force = os.environ.get("SPACEGAME_FORCE", "").strip().lower() in ("1", "true", "yes")

    cultures_filter = _parse_csv_list(args.cultures)
    if not cultures_filter and env_cultures:
        cultures_filter = _parse_csv_list([env_cultures])

    ships_filter = _parse_csv_list(args.ships)
    if not ships_filter and env_ships:
        ships_filter = _parse_csv_list([env_ships])

    if args.import_meridian:
        res = import_meridian_landmarks(fallback_pct=args.fallback_percent, force=args.force or env_force)
        print(json.dumps(res, indent=2))
        if unreal is not None:
            unreal.log("[script] done")
        return

    if args.import_groundworks:
        res = import_groundworks_kit(fallback_pct=args.fallback_percent, force=args.force or env_force)
        print(json.dumps(res, indent=2))
        if unreal is not None:
            unreal.log("[script] done")
        return

    if args.remap_materials_only or env_remap:
        restore_collapsed = (not args.no_restore_collapsed) and env_restore
        res = remap_all_modular_materials(
            cultures=cultures_filter,
            restore_collapsed=restore_collapsed,
            fallback_pct=args.fallback_percent,
            include_meridian=True,
            include_groundworks=True,
        )
        print(json.dumps(res, indent=2))
        if unreal is not None:
            unreal.log("[script] done")
        if not res.get("ok", True):
            sys.exit(1)
        return

    result = import_all(
        cultures=cultures_filter,
        ships=ships_filter,
        skip_kits=args.skip_kits or env_skip_kits,
        skip_ships=args.skip_ships or env_skip_ships,
        include_archived=args.include_archived or env_include_archived,
        dry_run=args.dry_run,
        write_manifests=args.write_manifests,
        fallback_pct=args.fallback_percent,
        force=args.force or env_force,
        registry_path=args.registry,
    )

    if result["mode"] == "dry_run":
        print(
            f"[import_modular_kits --dry-run] OK={result['ok']} | "
            f"Nanite=True (Fallback={int(result['nanite_fallback_percent']*100)}%) | "
            f"Unmapped={result['unmapped_slot_count']}"
        )
        print(
            f"  Modular Kits : {result['kits_checked']} kits | "
            f"{result['total_modular_parts']} parts | "
            f"Tier-2/3 Collision={result['total_collision_pairs']}/{result['total_collision_required']} _c.glb pairs"
        )
        for k in result["kits"]:
            col_tag = (
                f"col={k['collision_pairs']:2d}/{k['parts']:2d}"
                if k["collision_required"]
                else "col=auto/simple"
            )
            print(
                f"    - {k['culture']:34s} -> {k['ue_folder']:42s} | "
                f"{k['parts']:2d} parts | {col_tag:15s} | "
                f"{k['triangles']:>9,d} tris | zero_H={k['zero_h_ok']}"
            )
        print(
            f"  Hero Ships   : {result['ships_checked']} approved "
            f"(archived skipped: {', '.join(result['skipped_archived_ships']) or 'none'})"
        )
        for s in result["ships"]:
            print(
                f"    - {s['ship_id']:18s} -> {s['ue_folder']:34s} | "
                f"{s['variants']} variants (+{s['articulated_parts']} parts) | "
                f"{s['triangles']:>9,d} tris"
            )
        fc = result["material_family_counts"]
        print(
            f"  Material Map : {result['material_slots_mapped']} slot mappings verified "
            f"(unmapped={result['unmapped_slot_count']})\n"
            f"                 TieredMaster={fc['M_SpaceGame_TieredMaster']} | "
            f"ForgedGunmetal={fc['MI_PBR_ForgedGunmetal']} | "
            f"Emissive={fc['M_SpaceGame_Emissive']} | "
            f"Glass={fc['M_SpaceGame_Glass']} | "
            f"UI_Screen={fc['M_SpaceGame_UI_Screen']} | "
            f"PadSurface={fc.get('M_SpaceGame_PadSurface', 0)} | "
            f"Signage={fc.get('M_SpaceGame_SignageSurface', 0)}"
        )
        if result["manifests_written"]:
            print(f"  Manifests    : wrote {len(result['manifests_written'])} UE5 DataTable JSON files under Content/Data/ModularKits/")
        if result["unmapped_slots"]:
            print("  UNMAPPED SLOTS:")
            for us in result["unmapped_slots"]:
                print(f"    ! {us}")
        if result["errors"] or result["unmapped_slots"]:
            if result["errors"]:
                print("  ERRORS:")
                for err in result["errors"]:
                    print(f"    ! {err}")
            sys.exit(1)
    else:
        print(json.dumps(result, indent=2))
        if unreal is not None:
            unreal.log("[script] done")


if __name__ == "__main__":
    main()
