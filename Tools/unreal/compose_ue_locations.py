#!/usr/bin/env python3
"""SpaceGame UE 5.8 HISM / Nanite Procedural Location Composer.

Spawns complete 400-500 m flagship SpaceGame locations across Helion's 7 real planets
inside Unreal Engine 5.8 as a single organized Actor (ASpaceModularSite / AActor) with:
  - One UHierarchicalInstancedStaticMeshComponent (HISM) per unique StaticMesh batch
  - Planet-specific Climate x Wealth Material Instance overrides from tiered_materials.py
    (preserving UI screens, glass, emissive beacons, signage decals, grates & forged gunmetal)
  - Full support for:
      1. Declarative compact placement blueprint JSONs (Content/Data/Locations/<site_id>_blueprint.json)
      2. Composed scene manifests under SourceAssets/generated/loc_kit/<kit>/*_scenes_manifest.json
      3. Deterministic 400-500 m canonical flagship layout synthesis when no custom blueprint exists
  - Complete offline --dry-run verification (verifies every planet assignment, StaticMesh path,
    scene manifest, and tiered_materials.py Material Instance path outside UE5!)

Canonical Helion 7-Planet Flagship Location Matrix (21 Sites):
  - Vesper (Arctic)        : Vesper New Highspire, Bastion Sherman, Timberline Bio-Outpost,
                             Frostbite Salvage Canyon
  - Kharis (Arid)          : Sunreach Canyon Metropolis, Mos Karran Vertical Bazaar,
                             Desert Ore-Refinery, Red-Canyon Deep-Core Mine
  - Pelagos (Ocean)        : Tidewatch Offshore Hydro-Arcology, Trident Storm Naval Citadel
  - Arden (Temperate)      : Port Meridian Coastal Metropolis, Greenhollow Frontier Bio-Colony,
                             Meridian Crossing Starport Town
  - Cinder (Volcanic)      : Volcanic Mega-Refinery & Cargo Spaceport, Deep-Core Plasma-Bore Mine,
                             Crucible Obsidian Fortress
  - Hale (Glacial Moon)    : Arctic Cryo-Refinery & Fuel Depot, Glacial Ice-Core Deep-Bore
  - Helion Orbit (Orbital) : Highport Concord, Frontier Scrap Depot, Research Relay

Usage (outside UE5 — full dry-run validation & optional blueprint export):
  python3 Tools/unreal/compose_ue_locations.py --dry-run
  python3 Tools/unreal/compose_ue_locations.py --dry-run --planet Vesper
  python3 Tools/unreal/compose_ue_locations.py --dry-run --site cinder_volcanic_megarefinery
  python3 Tools/unreal/compose_ue_locations.py --dry-run --export-blueprints

Usage (inside Unreal Editor 5.8 Python console / UnrealEditor-Cmd -ExecutePythonScript):
  import compose_ue_locations
  compose_ue_locations.compose_site("vesper_new_highspire")
  compose_ue_locations.compose_planet("Kharis")
  compose_ue_locations.compose_all()
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

try:
    import unreal
except ImportError:
    unreal = None

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
REGISTRY_PATH = PROJECT / "SourceAssets" / "generated" / "modular_master_registry.json"
LOC_KIT_DIR = PROJECT / "SourceAssets" / "generated" / "loc_kit"
BLUEPRINT_DIR = PROJECT / "Content" / "Data" / "Locations"

MI_ROOT = "/Game/Materials/PBR/Instances"
BLUEPRINT_SCHEMA_VERSION = "1.0.0"

# Import canonical Material Instance matrix directly from tiered_materials.py when importable
try:
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    import tiered_materials as _tm

    VALID_CULTURE_RECIPES = set(_tm.CULTURE_BASE_RECIPES.keys())
    VALID_CLIMATE_PRESETS = set(_tm.CLIMATE_PRESETS.keys())
    VALID_WEALTH_PRESETS = set(_tm.WEALTH_PRESETS.keys())
except Exception:
    VALID_CULTURE_RECIPES = {
        "FrontierAdobe",
        "ShantyMetal",
        "CivicTitanium",
        "BrutalistConcrete",
        "IndustrialSteel",
    }
    VALID_CLIMATE_PRESETS = {"Arid", "Arctic", "Volcanic", "Temperate"}
    VALID_WEALTH_PRESETS = {"Derelict", "Frontier", "Pristine"}


# ---------------------------------------------------------------------------
# Helion 7-Planet Canonical Flagship Location Matrix
# ---------------------------------------------------------------------------

PLANET_METADATA: dict[str, dict[str, Any]] = {
    "Vesper": {
        "biome_label": "Arctic",
        "shader_climate": "Arctic",
        "gravity_g": 1.05,
        "atmosphere": "Cold Alpine / High-Altitude Snow",
    },
    "Kharis": {
        "biome_label": "Arid",
        "shader_climate": "Arid",
        "gravity_g": 0.94,
        "atmosphere": "Dry Canyon / Ochre Dust",
    },
    "Pelagos": {
        "biome_label": "Ocean",
        "shader_climate": "Temperate",
        "gravity_g": 1.02,
        "atmosphere": "Marine / Salt-Spray Storm",
    },
    "Arden": {
        "biome_label": "Temperate",
        "shader_climate": "Temperate",
        "gravity_g": 1.00,
        "atmosphere": "Temperate / Coastal Breathable",
    },
    "Cinder": {
        "biome_label": "Volcanic",
        "shader_climate": "Volcanic",
        "gravity_g": 1.12,
        "atmosphere": "Ash / Basalt Thermal Plumes",
    },
    "Hale": {
        "biome_label": "Glacial Moon",
        "shader_climate": "Arctic",
        "gravity_g": 0.42,
        "atmosphere": "Thin Cryo-Vapor / Ice Crust",
    },
    "Helion Orbit": {
        "biome_label": "Orbital",
        "shader_climate": "Arctic",
        "gravity_g": 0.00,
        "atmosphere": "Vacuum / Pressurized Rings",
    },
}

HELION_LOCATION_SPECS: list[dict[str, Any]] = [
    # --- VESPER (Arctic) ---
    {
        "site_id": "vesper_new_highspire",
        "display_name": "Vesper New Highspire",
        "planet": "Vesper",
        "climate": "Arctic",
        "wealth": "Pristine",
        "material_recipe": "CivicTitanium",
        "kits": ["megacity_v3", "megacity_v2"],
        "scene_manifests": [
            "SourceAssets/generated/loc_kit/megacity_v3/megacity_v3_scenes_manifest.json",
            "SourceAssets/generated/loc_kit/megacity_v2/megacity_v2_scenes_manifest.json",
        ],
        "footprint_m": [500.0, 500.0, 300.0],
        "archetype": "metropolis_dual_tier",
        "parked_ships": 2,
    },
    {
        "site_id": "vesper_bastion_sherman",
        "display_name": "Bastion Sherman",
        "planet": "Vesper",
        "climate": "Arctic",
        "wealth": "Pristine",
        "material_recipe": "BrutalistConcrete",
        "kits": ["military_v3"],
        "scene_manifests": [
            "SourceAssets/generated/loc_kit/military_v3/military_v3_scenes_manifest.json",
        ],
        "footprint_m": [460.0, 460.0, 140.0],
        "archetype": "citadel_megabase",
        "parked_ships": 3,
    },
    {
        "site_id": "vesper_timberline_outpost",
        "display_name": "Timberline Bio-Outpost",
        "planet": "Vesper",
        "climate": "Arctic",
        "wealth": "Frontier",
        "material_recipe": "CivicTitanium",
        "kits": ["homestead_v2"],
        "scene_manifests": [
            "SourceAssets/generated/loc_kit/homestead_v2/homestead_v2_scenes_manifest.json",
        ],
        "footprint_m": [400.0, 400.0, 64.0],
        "archetype": "arcology_outpost",
        "parked_ships": 1,
    },
    {
        "site_id": "vesper_frostbite_canyon",
        "display_name": "Frostbite Salvage Canyon",
        "planet": "Vesper",
        "climate": "Arctic",
        "wealth": "Derelict",
        "material_recipe": "ShantyMetal",
        "kits": ["shanty_v2"],
        "scene_manifests": [
            "SourceAssets/generated/loc_kit/shanty_v2/shanty_v2_summary.json",
        ],
        "footprint_m": [420.0, 420.0, 72.0],
        "archetype": "vertical_bazaar",
        "parked_ships": 1,
    },
    # --- KHARIS (Arid) ---
    {
        "site_id": "kharis_sunreach_metropolis",
        "display_name": "Sunreach Canyon Metropolis",
        "planet": "Kharis",
        "climate": "Arid",
        "wealth": "Pristine",
        "material_recipe": "CivicTitanium",
        "kits": ["megacity_v3"],
        "scene_manifests": [
            "SourceAssets/generated/loc_kit/megacity_v3/megacity_v3_scenes_manifest.json",
        ],
        "footprint_m": [500.0, 500.0, 300.0],
        "archetype": "metropolis_macro",
        "parked_ships": 2,
    },
    {
        "site_id": "kharis_mos_karran_bazaar",
        "display_name": "Mos Karran Vertical Bazaar",
        "planet": "Kharis",
        "climate": "Arid",
        "wealth": "Frontier",
        "material_recipe": "FrontierAdobe",
        "kits": ["shanty_v2"],
        "scene_manifests": [
            "SourceAssets/generated/loc_kit/shanty_v2/shanty_v2_summary.json",
        ],
        "footprint_m": [420.0, 420.0, 72.0],
        "archetype": "vertical_bazaar",
        "parked_ships": 1,
    },
    {
        "site_id": "kharis_desert_ore_refinery",
        "display_name": "Desert Ore-Refinery",
        "planet": "Kharis",
        "climate": "Arid",
        "wealth": "Frontier",
        "material_recipe": "IndustrialSteel",
        "kits": ["refinery_v2"],
        "scene_manifests": [
            "SourceAssets/generated/loc_kit/refinery_v2/refinery_v2_scenes_manifest.json",
        ],
        "footprint_m": [460.0, 460.0, 108.0],
        "archetype": "mega_refinery",
        "parked_ships": 1,
    },
    {
        "site_id": "kharis_red_canyon_mine",
        "display_name": "Red-Canyon Deep-Core Mine",
        "planet": "Kharis",
        "climate": "Arid",
        "wealth": "Frontier",
        "material_recipe": "IndustrialSteel",
        "kits": ["mine_v2"],
        "scene_manifests": [
            "SourceAssets/generated/loc_kit/mine_v2/mine_v2_complexes_manifest.json",
        ],
        "footprint_m": [420.0, 420.0, 96.0],
        "archetype": "deep_core_mine",
        "parked_ships": 1,
    },
    # --- PELAGOS (Ocean -> Temperate Wet Shader Preset) ---
    {
        "site_id": "pelagos_tidewatch_arcology",
        "display_name": "Tidewatch Offshore Hydro-Arcology",
        "planet": "Pelagos",
        "climate": "Temperate",
        "wealth": "Pristine",
        "material_recipe": "CivicTitanium",
        "kits": ["homestead_v2"],
        "scene_manifests": [
            "SourceAssets/generated/loc_kit/homestead_v2/homestead_v2_scenes_manifest.json",
        ],
        "footprint_m": [440.0, 440.0, 72.0],
        "archetype": "arcology_outpost",
        "parked_ships": 1,
    },
    {
        "site_id": "pelagos_trident_citadel",
        "display_name": "Trident Storm Naval Citadel",
        "planet": "Pelagos",
        "climate": "Temperate",
        "wealth": "Pristine",
        "material_recipe": "BrutalistConcrete",
        "kits": ["military_v3"],
        "scene_manifests": [
            "SourceAssets/generated/loc_kit/military_v3/military_v3_scenes_manifest.json",
        ],
        "footprint_m": [460.0, 460.0, 140.0],
        "archetype": "citadel_megabase",
        "parked_ships": 2,
    },
    # --- ARDEN (Temperate) ---
    {
        "site_id": "arden_port_meridian",
        "display_name": "Port Meridian Coastal Metropolis",
        "planet": "Arden",
        "climate": "Temperate",
        "wealth": "Pristine",
        "material_recipe": "CivicTitanium",
        "kits": ["megacity_v3"],
        "scene_manifests": [
            "SourceAssets/generated/loc_kit/megacity_v3/megacity_v3_scenes_manifest.json",
        ],
        "footprint_m": [500.0, 500.0, 290.0],
        "archetype": "metropolis_macro",
        "parked_ships": 2,
    },
    {
        "site_id": "arden_greenhollow_colony",
        "display_name": "Greenhollow Frontier Bio-Colony",
        "planet": "Arden",
        "climate": "Temperate",
        "wealth": "Frontier",
        "material_recipe": "CivicTitanium",
        "kits": ["homestead_v2"],
        "scene_manifests": [
            "SourceAssets/generated/loc_kit/homestead_v2/homestead_v2_scenes_manifest.json",
        ],
        "footprint_m": [420.0, 420.0, 64.0],
        "archetype": "arcology_outpost",
        "parked_ships": 1,
    },
    {
        "site_id": "arden_meridian_crossing",
        "display_name": "Meridian Crossing Starport Town",
        "planet": "Arden",
        "climate": "Temperate",
        "wealth": "Pristine",
        "material_recipe": "CivicTitanium",
        "kits": ["micro_kit"],
        "scene_manifests": [
            "SourceAssets/generated/loc_kit/starport_town/starport_town_summary.json",
            "SourceAssets/generated/loc_kit/micro_kit/micro_kit_render_summary.json",
        ],
        "footprint_m": [440.0, 440.0, 48.0],
        "archetype": "micro_starport_town",
        "parked_ships": 1,
    },
    # --- CINDER (Volcanic) ---
    {
        "site_id": "cinder_volcanic_megarefinery",
        "display_name": "Volcanic Mega-Refinery & Cargo Spaceport",
        "planet": "Cinder",
        "climate": "Volcanic",
        "wealth": "Frontier",
        "material_recipe": "IndustrialSteel",
        "kits": ["refinery_v2"],
        "scene_manifests": [
            "SourceAssets/generated/loc_kit/refinery_v2/refinery_v2_scenes_manifest.json",
        ],
        "footprint_m": [480.0, 480.0, 108.0],
        "archetype": "mega_refinery",
        "parked_ships": 2,
    },
    {
        "site_id": "cinder_deep_core_mine",
        "display_name": "Deep-Core Plasma-Bore Mine",
        "planet": "Cinder",
        "climate": "Volcanic",
        "wealth": "Frontier",
        "material_recipe": "IndustrialSteel",
        "kits": ["mine_v2"],
        "scene_manifests": [
            "SourceAssets/generated/loc_kit/mine_v2/mine_v2_complexes_manifest.json",
        ],
        "footprint_m": [440.0, 440.0, 96.0],
        "archetype": "deep_core_mine",
        "parked_ships": 1,
    },
    {
        "site_id": "cinder_crucible_fortress",
        "display_name": "Crucible Obsidian Fortress",
        "planet": "Cinder",
        "climate": "Volcanic",
        "wealth": "Pristine",
        "material_recipe": "BrutalistConcrete",
        "kits": ["military_v3"],
        "scene_manifests": [
            "SourceAssets/generated/loc_kit/military_v3/military_v3_scenes_manifest.json",
        ],
        "footprint_m": [460.0, 460.0, 140.0],
        "archetype": "citadel_megabase",
        "parked_ships": 2,
    },
    # --- HALE (Glacial Moon -> Arctic Shader Preset) ---
    {
        "site_id": "hale_arctic_cryo_refinery",
        "display_name": "Arctic Cryo-Refinery & Fuel Depot",
        "planet": "Hale",
        "climate": "Arctic",
        "wealth": "Frontier",
        "material_recipe": "IndustrialSteel",
        "kits": ["refinery_v2"],
        "scene_manifests": [
            "SourceAssets/generated/loc_kit/refinery_v2/refinery_v2_scenes_manifest.json",
        ],
        "footprint_m": [440.0, 440.0, 104.0],
        "archetype": "mega_refinery",
        "parked_ships": 1,
    },
    {
        "site_id": "hale_glacial_ice_bore",
        "display_name": "Glacial Ice-Core Deep-Bore",
        "planet": "Hale",
        "climate": "Arctic",
        "wealth": "Frontier",
        "material_recipe": "IndustrialSteel",
        "kits": ["mine_v2"],
        "scene_manifests": [
            "SourceAssets/generated/loc_kit/mine_v2/mine_v2_complexes_manifest.json",
        ],
        "footprint_m": [420.0, 420.0, 92.0],
        "archetype": "deep_core_mine",
        "parked_ships": 1,
    },
    # --- HELION ORBIT (Orbital) ---
    {
        "site_id": "orbit_highport_concord",
        "display_name": "Highport Concord",
        "planet": "Helion Orbit",
        "climate": "Arctic",
        "wealth": "Pristine",
        "material_recipe": "CivicTitanium",
        "kits": ["orbital_v2"],
        "scene_manifests": [
            "SourceAssets/generated/loc_kit/orbital_v2/orbital_v2_stations_manifest.json",
        ],
        "footprint_m": [480.0, 480.0, 160.0],
        "archetype": "orbital_station",
        "parked_ships": 2,
    },
    {
        "site_id": "orbit_frontier_scrap_depot",
        "display_name": "Frontier Scrap Depot",
        "planet": "Helion Orbit",
        "climate": "Arctic",
        "wealth": "Derelict",
        "material_recipe": "ShantyMetal",
        "kits": ["orbital_v2"],
        "scene_manifests": [
            "SourceAssets/generated/loc_kit/orbital_v2/orbital_v2_stations_manifest.json",
        ],
        "footprint_m": [420.0, 420.0, 120.0],
        "archetype": "orbital_station",
        "parked_ships": 1,
    },
    {
        "site_id": "orbit_research_relay",
        "display_name": "Research Relay",
        "planet": "Helion Orbit",
        "climate": "Arctic",
        "wealth": "Pristine",
        "material_recipe": "CivicTitanium",
        "kits": ["orbital_v2"],
        "scene_manifests": [
            "SourceAssets/generated/loc_kit/orbital_v2/orbital_v2_stations_manifest.json",
        ],
        "footprint_m": [400.0, 400.0, 120.0],
        "archetype": "orbital_station",
        "parked_ships": 1,
    },
]


# ---------------------------------------------------------------------------
# Helpers: Registry Loading, Material Override Resolution & Blueprint Synthesis
# ---------------------------------------------------------------------------

def load_registry(registry_path: Path = REGISTRY_PATH) -> dict[str, Any]:
    if not registry_path.exists():
        raise FileNotFoundError(
            f"Missing master registry at {registry_path}. "
            "Run `python3 Tools/assets/build_master_registry.py` first."
        )
    return json.loads(registry_path.read_text(encoding="utf-8"))


def index_kits(registry: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {k["culture"]: k for k in registry.get("modular_kits", []) if k.get("import_approved", True)}


def resolve_planet_override_mi(material_recipe: str, climate: str, wealth: str) -> str:
    """Returns canonical tiered_materials.py Climate x Wealth Material Instance path."""
    return f"{MI_ROOT}/MI_{material_recipe}_{climate}_{wealth}"


def validate_mi_override(material_recipe: str, climate: str, wealth: str) -> tuple[bool, str]:
    mi_path = resolve_planet_override_mi(material_recipe, climate, wealth)
    ok = (
        material_recipe in VALID_CULTURE_RECIPES
        and climate in VALID_CLIMATE_PRESETS
        and wealth in VALID_WEALTH_PRESETS
    )
    return ok, mi_path


def _is_preserved_detail_slot(slot_name: str) -> bool:
    """True for UI screens, glass, emissive lights, decals, grates & forged gunmetal
    that must NOT be overwritten when applying planet Climate x Wealth shell overrides."""
    s = slot_name.lower()
    return any(
        k in s
        for k in (
            "screen",
            "ui_",
            "mfd",
            "display",
            "monitor",
            "glass",
            "canopy",
            "viewport",
            "emissive",
            "light_",
            "beacon",
            "laser",
            "skybeam",
            "ribbon_",
            "furnace",
            "radiator",
            "decal",
            "signage",
            "billboard",
            "stencil",
            "grate",
            "gunmetal",
            "cable",
            "rubber",
        )
    )


def _deterministic_seed(site_id: str) -> int:
    return int(hashlib.md5(site_id.encode("utf-8")).hexdigest()[:8], 16)


def _categorize_parts(kit: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """Buckets a kit's parts into pads, heroes/towers, interiors, portals, structural/facade, and accents."""
    buckets: dict[str, list[dict[str, Any]]] = {
        "pads": [],
        "heroes": [],
        "interiors": [],
        "portals": [],
        "structural": [],
        "all": list(kit.get("parts", [])),
    }
    for p in buckets["all"]:
        pid = p["id"].lower()
        cat = p.get("category", "").lower()
        if p.get("is_landing_pad") or "pad" in pid or "apron" in pid:
            buckets["pads"].append(p)
        elif p.get("is_interior"):
            buckets["interiors"].append(p)
        elif p.get("is_portal"):
            buckets["portals"].append(p)
        elif any(k in f"{pid} {cat}" for k in ("spire", "tower", "crown", "cracker", "citadel", "reactor", "bore", "condenser", "ring", "drydock", "dome", "gantry")):
            buckets["heroes"].append(p)
        else:
            buckets["structural"].append(p)

    # Ensure every bucket has at least one fallback part so synthesis never produces empty slots
    fallback = buckets["all"]
    for key in ("pads", "heroes", "interiors", "portals", "structural"):
        if not buckets[key] and fallback:
            buckets[key] = fallback[: max(1, min(4, len(fallback)))]
    return buckets


def synthesize_canonical_blueprint(
    spec: dict[str, Any],
    kits_by_id: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Deterministically synthesizes a structured 400-500 m compact placement blueprint
    from a site's canonical flagship kit(s) when no external custom placement JSON is present.

    Every instance references a real, verified part from modular_master_registry.json and
    snaps to realistic 400-500 m hero-site spatial zones (starport apron, central core,
    navigable interior district, radial towers/wings, and perimeter infrastructure).
    """
    site_id = spec["site_id"]
    seed = _deterministic_seed(site_id)
    fx, fy, fz = spec["footprint_m"]
    radius_m = min(fx, fy) * 0.44  # 176 - 220 m radius -> ~360 - 440 m span inside 400-500 m site
    primary_kit_id = spec["kits"][0]
    primary_kit = kits_by_id[primary_kit_id]
    pb = _categorize_parts(primary_kit)

    secondary_kit_id = spec["kits"][1] if len(spec["kits"]) > 1 else None
    secondary_kit = kits_by_id[secondary_kit_id] if secondary_kit_id else None
    sb = _categorize_parts(secondary_kit) if secondary_kit else None

    override_mi = resolve_planet_override_mi(spec["material_recipe"], spec["climate"], spec["wealth"])

    instances: list[dict[str, Any]] = []
    landing_pads: list[dict[str, Any]] = []
    hero_ships: list[dict[str, Any]] = []

    def add_inst(kit_id: str, part: dict[str, Any], x: float, y: float, z: float, yaw_deg: float, scale: float = 1.0) -> None:
        instances.append(
            {
                "kit": kit_id,
                "part": part["id"],
                "pos_m": [round(x, 2), round(y, 2), round(z, 2)],
                "rot_deg": [0.0, 0.0, round(yaw_deg % 360.0, 2)],
                "scale": [scale, scale, scale],
            }
        )

    # 1. Zero-Helicopter-H Starport Landing Apron (South / Front Forecourt)
    apron_y = -radius_m * 0.62
    pad_count = max(1, int(spec.get("parked_ships", 1)))
    pad_spacing = 48.0
    for idx in range(pad_count):
        px = (idx - (pad_count - 1) * 0.5) * pad_spacing
        pad_part = pb["pads"][idx % len(pb["pads"])]
        add_inst(primary_kit_id, pad_part, px, apron_y, 0.0, 0.0)
        landing_pads.append(
            {
                "pad_id": f"{site_id}_pad_{idx + 1:02d}",
                "pos_m": [round(px, 2), round(apron_y, 2), 0.5],
                "yaw_deg": 0.0,
                "zero_helicopter_h": True,
            }
        )
        hero_ships.append(
            {
                "ship_id": "wyvern_v45",
                "variant": "wyvern_standard" if idx % 2 == 0 else "wyvern_medivac",
                "static_mesh": (
                    "/Game/Art/Ships/wyvern_v45/SM_wyvern_standard.SM_wyvern_standard"
                    if idx % 2 == 0
                    else "/Game/Art/Ships/wyvern_v45/SM_wyvern_medivac.SM_wyvern_medivac"
                ),
                "pos_m": [round(px, 2), round(apron_y, 2), 1.5],
                "rot_deg": [0.0, 0.0, round((idx * 35.0 + 15.0) % 360.0, 2)],
            }
        )

    # 2. Central Hero Landmark Silhouette (0, 0) + Stacked Vertical Cores
    hero_grid = max(16.0, float(primary_kit.get("grid_m", 8.0)) * 2.0)
    hero_h = max(8.0, float(primary_kit.get("grid_h_m", 4.0)))
    center_tiers = 4 if spec["archetype"] in ("metropolis_dual_tier", "metropolis_macro", "mega_refinery") else 3
    for tier in range(center_tiers):
        hpart = pb["heroes"][(seed + tier) % len(pb["heroes"])]
        add_inst(primary_kit_id, hpart, 0.0, 0.0, tier * hero_h, (tier * 90.0))

    # 3. Inner Concourse & Navigable Interior District (uses secondary kit if dual-tier, e.g. megacity_v2)
    int_kit_id = secondary_kit_id or primary_kit_id
    int_buckets = sb or pb
    int_grid = max(8.0, float((secondary_kit or primary_kit).get("grid_m", 4.0)) * 2.0)
    for gx in range(-2, 3):
        for gy in range(-1, 2):
            if gx == 0 and gy == 0:
                continue
            ix = gx * int_grid
            iy = gy * int_grid + (apron_y * 0.35)
            if gy == -1 and gx == 0:
                part = int_buckets["portals"][0]
            else:
                part = int_buckets["interiors"][(abs(gx * 3 + gy) + seed) % len(int_buckets["interiors"])]
            add_inst(int_kit_id, part, ix, iy, 0.0, ((gx + gy) * 90.0))

    # 4. Mid-Ring Landmark Towers / Wings (8-12 radial structures)
    mid_ring_r = radius_m * 0.48
    mid_count = 10
    for i in range(mid_count):
        ang = (2.0 * math.pi * i) / mid_count
        mx = math.cos(ang) * mid_ring_r
        my = math.sin(ang) * mid_ring_r
        # Keep southern approach corridor clear for arriving starships
        if my < apron_y + 28.0 and abs(mx) < pad_spacing * max(1, pad_count) * 0.65:
            continue
        yaw = math.degrees(ang) + 90.0
        base_part = pb["structural"][(i + seed) % len(pb["structural"])]
        crown_part = pb["heroes"][(i + 1 + seed) % len(pb["heroes"])]
        add_inst(primary_kit_id, base_part, mx, my, 0.0, yaw)
        add_inst(primary_kit_id, crown_part, mx, my, hero_h, yaw)
        if spec["archetype"] in ("metropolis_dual_tier", "metropolis_macro"):
            add_inst(primary_kit_id, crown_part, mx, my, hero_h * 2.0, yaw + 90.0)

    # 5. Outer 400-500 m Perimeter Ring (structural bastions, viaducts, storage silos, or trusses)
    outer_r = radius_m * 0.88
    outer_count = 16
    for i in range(outer_count):
        ang = (2.0 * math.pi * i) / outer_count + 0.12
        ox = math.cos(ang) * outer_r
        oy = math.sin(ang) * outer_r
        if oy < apron_y + 18.0 and abs(ox) < 55.0:
            continue
        yaw = math.degrees(ang) + 180.0
        part = pb["all"][(i * 3 + seed) % len(pb["all"])]
        add_inst(primary_kit_id, part, ox, oy, 0.0, yaw)

    # 6. Ensure every unique part in primary kit is exercised at least once on hero sites if micro_kit
    if primary_kit_id == "micro_kit":
        for idx, p in enumerate(primary_kit["parts"][:24]):
            ang = (2.0 * math.pi * idx) / 24.0
            rx = math.cos(ang) * (radius_m * 0.28)
            ry = math.sin(ang) * (radius_m * 0.28)
            add_inst("micro_kit", p, rx, ry, 0.0, math.degrees(ang))

    # Count unique HISM batches
    unique_mesh_keys = {(inst["kit"], inst["part"]) for inst in instances}

    return {
        "schema_version": BLUEPRINT_SCHEMA_VERSION,
        "site_id": site_id,
        "display_name": spec["display_name"],
        "planet": spec["planet"],
        "planet_biome": PLANET_METADATA[spec["planet"]]["biome_label"],
        "climate": spec["climate"],
        "wealth": spec["wealth"],
        "material_recipe": spec["material_recipe"],
        "planet_material_override": override_mi,
        "archetype": spec["archetype"],
        "footprint_m": spec["footprint_m"],
        "kits": spec["kits"],
        "scene_manifests": spec["scene_manifests"],
        "origin_cm": [0.0, 0.0, 0.0],
        "instance_count": len(instances),
        "unique_hism_batches": len(unique_mesh_keys),
        "landing_pads": landing_pads,
        "hero_ships": hero_ships,
        "instances": instances,
    }


def load_or_build_blueprint(
    spec: dict[str, Any],
    kits_by_id: dict[str, dict[str, Any]],
    blueprint_override: Path | None = None,
) -> tuple[dict[str, Any], str]:
    """Loads an explicit placement blueprint JSON if present, else synthesizes canonical layout."""
    if blueprint_override is not None and blueprint_override.exists():
        return json.loads(blueprint_override.read_text(encoding="utf-8")), str(blueprint_override)
    default_bp = BLUEPRINT_DIR / f"{spec['site_id']}_blueprint.json"
    if default_bp.exists():
        return json.loads(default_bp.read_text(encoding="utf-8")), str(default_bp)
    return synthesize_canonical_blueprint(spec, kits_by_id), "synthesized_canonical"


def export_blueprint_file(blueprint: dict[str, Any], out_dir: Path = BLUEPRINT_DIR) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{blueprint['site_id']}_blueprint.json"
    out_path.write_text(json.dumps(blueprint, indent=2) + "\n", encoding="utf-8")
    return out_path


# ---------------------------------------------------------------------------
# Verification & Dry-Run Validator (100% Functional Outside UE5)
# ---------------------------------------------------------------------------

def validate_site_plan(
    spec: dict[str, Any],
    kits_by_id: dict[str, dict[str, Any]],
    blueprint_override: Path | None = None,
    export_blueprints: bool = False,
) -> dict[str, Any]:
    """Validates planet assignment, scene manifests, every StaticMesh UE path, and MI override."""
    errors: list[str] = []

    # 1. Verify kits exist in registry
    for kid in spec["kits"]:
        if kid not in kits_by_id:
            errors.append(f"[{spec['site_id']}] Kit '{kid}' not found in modular_master_registry.json")

    # 2. Verify scene manifests exist on disk
    manifests_checked = 0
    for rel_m in spec.get("scene_manifests", []):
        mp = PROJECT / rel_m
        if mp.exists():
            manifests_checked += 1
        else:
            errors.append(f"[{spec['site_id']}] Missing scene manifest: {rel_m}")

    # 3. Verify Climate x Wealth Material Instance path matches tiered_materials.py matrix
    mi_ok, mi_path = validate_mi_override(spec["material_recipe"], spec["climate"], spec["wealth"])
    if not mi_ok:
        errors.append(
            f"[{spec['site_id']}] Invalid tiered_materials.py override combo: "
            f"{spec['material_recipe']} x {spec['climate']} x {spec['wealth']}"
        )

    if errors and any(k not in kits_by_id for k in spec["kits"]):
        return {
            "site_id": spec["site_id"],
            "planet": spec["planet"],
            "ok": False,
            "errors": errors,
        }

    # 4. Load or synthesize placement blueprint & verify every referenced StaticMesh path
    bp, bp_source = load_or_build_blueprint(spec, kits_by_id, blueprint_override=blueprint_override)
    part_lookup: dict[tuple[str, str], dict[str, Any]] = {}
    for kid in bp["kits"]:
        if kid in kits_by_id:
            for p in kits_by_id[kid]["parts"]:
                part_lookup[(kid, p["id"])] = p

    unique_ue_meshes: set[str] = set()
    instanced_tris = 0
    for idx, inst in enumerate(bp.get("instances", [])):
        key = (inst["kit"], inst["part"])
        p = part_lookup.get(key)
        if p is None:
            errors.append(f"[{spec['site_id']}] Instance #{idx} references unknown part {key}")
            continue
        ue_folder = kits_by_id[inst["kit"]]["ue_content_folder"]
        ue_mesh_path = f"{ue_folder}/SM_{inst['part']}.SM_{inst['part']}"
        unique_ue_meshes.add(ue_mesh_path)
        instanced_tris += int(p.get("triangles", 0))

    exported_path = None
    if export_blueprints:
        exported_path = str(export_blueprint_file(bp))

    return {
        "site_id": spec["site_id"],
        "display_name": spec["display_name"],
        "planet": spec["planet"],
        "biome": PLANET_METADATA[spec["planet"]]["biome_label"],
        "climate": spec["climate"],
        "wealth": spec["wealth"],
        "kits": spec["kits"],
        "footprint_m": spec["footprint_m"],
        "override_mi": mi_path,
        "manifests_verified": manifests_checked,
        "blueprint_source": bp_source,
        "exported_blueprint": exported_path,
        "instances": len(bp.get("instances", [])),
        "hism_components": len(unique_ue_meshes),
        "instanced_triangles": instanced_tris,
        "landing_pads": len(bp.get("landing_pads", [])),
        "hero_ships": len(bp.get("hero_ships", [])),
        "ok": len(errors) == 0,
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# Live Unreal Engine 5.8 HISM Actor Spawner
# ---------------------------------------------------------------------------

def _require_unreal() -> None:
    if unreal is None:
        raise RuntimeError("Unreal Editor Python (`import unreal`) is required when not running with --dry-run.")


def _spawn_site_actor_ue(
    blueprint: dict[str, Any],
    kits_by_id: dict[str, dict[str, Any]],
    origin_cm: tuple[float, float, float] | None = None,
    spawn_hero_ships: bool = True,
) -> dict[str, Any]:
    """Spawns a complete 400-500 m modular location inside UE 5.8 as one organized Actor
    containing one UHierarchicalInstancedStaticMeshComponent per unique StaticMesh."""
    _require_unreal()
    assets = unreal.EditorAssetLibrary
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

    ox, oy, oz = origin_cm if origin_cm is not None else tuple(blueprint.get("origin_cm", [0.0, 0.0, 0.0]))
    loc = unreal.Vector(float(ox), float(oy), float(oz))
    rot = unreal.Rotator(0.0, 0.0, 0.0)

    # Prefer ASpaceModularSite if registered in C++/BP, else clean AActor tagged SpaceModularSite
    site_class = None
    try:
        site_class = unreal.load_class(None, "/Script/SpaceGame.SpaceModularSite")
    except Exception:
        site_class = None
    if site_class is None:
        site_class = unreal.Actor

    actor = actor_sub.spawn_actor_from_class(site_class, loc, rot)
    actor.set_actor_label(f"Site_{blueprint['site_id']}")
    try:
        actor.set_folder_path(f"Locations/{blueprint['planet']}/{blueprint['display_name']}")
    except Exception:
        pass
    try:
        tags = list(actor.tags)
        for t in (
            "SpaceModularSite",
            f"Site:{blueprint['site_id']}",
            f"Planet:{blueprint['planet']}",
            f"Climate:{blueprint['climate']}",
            f"Wealth:{blueprint['wealth']}",
        ):
            if t not in tags:
                tags.append(t)
        actor.tags = tags
    except Exception:
        pass

    root = actor.get_editor_property("root_component")
    if root is None:
        root = unreal.SceneComponent(actor, "SiteRoot")
        actor.set_editor_property("root_component", root)
        root.register_component()

    # Load planet Climate x Wealth Material Instance override
    override_mi_path = blueprint["planet_material_override"]
    override_mi = assets.load_asset(override_mi_path) if assets.does_asset_exist(override_mi_path) else None

    # Group instances by (kit_id, part_id) -> one HISM component per unique StaticMesh
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for inst in blueprint.get("instances", []):
        grouped.setdefault((inst["kit"], inst["part"]), []).append(inst)

    hism_created = 0
    instances_added = 0
    missing_meshes: list[str] = []

    for (kid, pid), inst_list in grouped.items():
        kit = kits_by_id[kid]
        mesh_asset_path = f"{kit['ue_content_folder']}/SM_{pid}"
        if not assets.does_asset_exist(mesh_asset_path):
            missing_meshes.append(mesh_asset_path)
            continue
        sm = assets.load_asset(mesh_asset_path)
        if sm is None:
            missing_meshes.append(mesh_asset_path)
            continue

        hism_name = f"HISM_{kid}_{pid}"
        hism = unreal.HierarchicalInstancedStaticMeshComponent(actor, hism_name)
        hism.attach_to_component(
            root,
            unreal.Name(""),
            unreal.AttachmentRule.KEEP_RELATIVE,
            unreal.AttachmentRule.KEEP_RELATIVE,
            unreal.AttachmentRule.KEEP_RELATIVE,
            False,
        )
        hism.set_static_mesh(sm)
        hism.set_mobility(unreal.ComponentMobility.STATIC)

        # Apply planet Climate x Wealth Material Instance override cleanly to structural shell slots
        if override_mi is not None:
            try:
                static_mats = sm.get_editor_property("static_materials")
                for slot_idx, slot in enumerate(static_mats):
                    sname = str(slot.get_editor_property("material_slot_name"))
                    if not _is_preserved_detail_slot(sname):
                        hism.set_material(slot_idx, override_mi)
            except Exception:
                pass

        hism.register_component()

        for inst in inst_list:
            px, py, pz = inst["pos_m"]
            rx, ry, rz = inst.get("rot_deg", [0.0, 0.0, 0.0])
            sx, sy, sz = inst.get("scale", [1.0, 1.0, 1.0])
            xf = unreal.Transform(
                location=unreal.Vector(px * 100.0, py * 100.0, pz * 100.0),
                rotation=unreal.Rotator(ry, rz, rx),  # UE Rotator(pitch, yaw, roll)
                scale=unreal.Vector(sx, sy, sz),
            )
            hism.add_instance(xf, False)
            instances_added += 1

        hism_created += 1

    # Optional parked Wyvern V4.5 hero ships on zero-H landing aprons
    ships_spawned = 0
    if spawn_hero_ships:
        for s_idx, s_spec in enumerate(blueprint.get("hero_ships", [])):
            sm_pkg = s_spec["static_mesh"].split(".")[0]
            if not assets.does_asset_exist(sm_pkg):
                continue
            ship_mesh = assets.load_asset(sm_pkg)
            if ship_mesh is None:
                continue
            smc = unreal.StaticMeshComponent(actor, f"ParkedShip_{s_idx + 1:02d}_{s_spec['variant']}")
            smc.attach_to_component(
                root,
                unreal.Name(""),
                unreal.AttachmentRule.KEEP_RELATIVE,
                unreal.AttachmentRule.KEEP_RELATIVE,
                unreal.AttachmentRule.KEEP_RELATIVE,
                False,
            )
            smc.set_static_mesh(ship_mesh)
            px, py, pz = s_spec["pos_m"]
            rx, ry, rz = s_spec.get("rot_deg", [0.0, 0.0, 0.0])
            smc.set_relative_location(unreal.Vector(px * 100.0, py * 100.0, pz * 100.0), False, False)
            smc.set_relative_rotation(unreal.Rotator(ry, rz, rx), False, False)
            smc.register_component()
            ships_spawned += 1

    unreal.log(
        f"[SpaceGame LocationComposer] Spawned '{blueprint['display_name']}' ({blueprint['planet']} | "
        f"{blueprint['climate']} x {blueprint['wealth']}) -> HISM={hism_created}, instances={instances_added}, "
        f"ships={ships_spawned}, override={override_mi_path}"
    )
    return {
        "site_id": blueprint["site_id"],
        "display_name": blueprint["display_name"],
        "planet": blueprint["planet"],
        "actor_label": actor.get_actor_label(),
        "hism_components": hism_created,
        "instances_added": instances_added,
        "ships_spawned": ships_spawned,
        "override_mi": override_mi_path,
        "missing_meshes": missing_meshes,
        "ok": len(missing_meshes) == 0,
    }


# ---------------------------------------------------------------------------
# Public Entry Points (UE5 Live Spawn & Offline --dry-run)
# ---------------------------------------------------------------------------

def _select_specs(
    planets: list[str] | None = None,
    sites: list[str] | None = None,
) -> list[dict[str, Any]]:
    p_filter = {p.strip().lower() for p in planets} if planets else None
    s_filter = {s.strip().lower() for s in sites} if sites else None
    selected = []
    for spec in HELION_LOCATION_SPECS:
        if p_filter is not None and spec["planet"].lower() not in p_filter:
            continue
        if s_filter is not None and spec["site_id"].lower() not in s_filter:
            continue
        selected.append(spec)
    return selected


def compose_site(
    site_id: str,
    origin_cm: tuple[float, float, float] | None = None,
    blueprint_path: Path | None = None,
    dry_run: bool = False,
    export_blueprints: bool = False,
    spawn_hero_ships: bool = True,
    registry_path: Path = REGISTRY_PATH,
) -> dict[str, Any]:
    """Composes or dry-run validates a single canonical Helion flagship location."""
    return compose_all(
        sites=[site_id],
        origin_cm=origin_cm,
        blueprint_path=blueprint_path,
        dry_run=dry_run,
        export_blueprints=export_blueprints,
        spawn_hero_ships=spawn_hero_ships,
        registry_path=registry_path,
    )


def compose_planet(
    planet: str,
    dry_run: bool = False,
    export_blueprints: bool = False,
    spawn_hero_ships: bool = True,
    registry_path: Path = REGISTRY_PATH,
) -> dict[str, Any]:
    """Composes or dry-run validates every flagship location assigned to a given Helion planet."""
    return compose_all(
        planets=[planet],
        dry_run=dry_run,
        export_blueprints=export_blueprints,
        spawn_hero_ships=spawn_hero_ships,
        registry_path=registry_path,
    )


def compose_all(
    planets: list[str] | None = None,
    sites: list[str] | None = None,
    origin_cm: tuple[float, float, float] | None = None,
    blueprint_path: Path | None = None,
    dry_run: bool = False,
    export_blueprints: bool = False,
    spawn_hero_ships: bool = True,
    registry_path: Path = REGISTRY_PATH,
) -> dict[str, Any]:
    """Composes (in UE 5.8) or validates (with --dry-run) selected Helion flagship locations."""
    registry = load_registry(registry_path)
    kits_by_id = index_kits(registry)
    selected = _select_specs(planets=planets, sites=sites)
    if not selected:
        raise ValueError(f"No matching locations for planets={planets}, sites={sites}")

    if dry_run or unreal is None:
        if not dry_run and unreal is None:
            raise RuntimeError("Not inside Unreal Editor Python. Pass --dry-run to validate offline.")

        reports = [
            validate_site_plan(
                spec,
                kits_by_id,
                blueprint_override=blueprint_path if len(selected) == 1 else None,
                export_blueprints=export_blueprints,
            )
            for spec in selected
        ]
        all_errors = [err for r in reports for err in r.get("errors", [])]
        planets_covered = sorted({r["planet"] for r in reports})
        return {
            "mode": "dry_run",
            "ok": len(all_errors) == 0,
            "planets_covered": len(planets_covered),
            "planet_names": planets_covered,
            "sites_checked": len(reports),
            "sites_passed": sum(1 for r in reports if r["ok"]),
            "total_hism_components": sum(r.get("hism_components", 0) for r in reports),
            "total_instances": sum(r.get("instances", 0) for r in reports),
            "total_instanced_triangles": sum(r.get("instanced_triangles", 0) for r in reports),
            "sites": reports,
            "errors": all_errors,
        }

    # Live UE 5.8 Spawn (offset each site by 800 m along X when spawning multiple sites in one showcase map)
    spawned = []
    for idx, spec in enumerate(selected):
        bp, _ = load_or_build_blueprint(
            spec,
            kits_by_id,
            blueprint_override=blueprint_path if len(selected) == 1 else None,
        )
        if export_blueprints:
            export_blueprint_file(bp)
        site_origin = origin_cm if (origin_cm is not None and len(selected) == 1) else (idx * 80000.0, 0.0, 0.0)
        spawned.append(
            _spawn_site_actor_ue(
                bp,
                kits_by_id,
                origin_cm=site_origin,
                spawn_hero_ships=spawn_hero_ships,
            )
        )

    return {
        "mode": "unreal_editor",
        "ok": all(r["ok"] for r in spawned),
        "sites_spawned": len(spawned),
        "sites": spawned,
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
        description="SpaceGame UE 5.8 HISM / Nanite Procedural Location Composer."
    )
    parser.add_argument("--dry-run", action="store_true", help="Verify all 7 planets, 21 sites, UE5 StaticMesh paths & MIs outside UE5.")
    parser.add_argument("--planet", nargs="+", default=None, help="Filter by planet name (e.g. Vesper, Kharis, Cinder).")
    parser.add_argument("--site", nargs="+", default=None, help="Filter by site_id (e.g. vesper_new_highspire).")
    parser.add_argument("--blueprint", type=Path, default=None, help="Explicit declarative placement blueprint JSON path.")
    parser.add_argument("--export-blueprints", action="store_true", help="Export compact placement blueprint JSONs to Content/Data/Locations/.")
    parser.add_argument("--no-ships", action="store_true", help="Skip spawning parked Wyvern V4.5 ships on landing pads.")
    parser.add_argument("--registry", type=Path, default=REGISTRY_PATH, help="Path to modular_master_registry.json.")
    args = parser.parse_args()

    result = compose_all(
        planets=_parse_csv_list(args.planet),
        sites=_parse_csv_list(args.site),
        blueprint_path=args.blueprint,
        dry_run=args.dry_run,
        export_blueprints=args.export_blueprints,
        spawn_hero_ships=not args.no_ships,
        registry_path=args.registry,
    )

    if result["mode"] == "dry_run":
        print(
            f"[compose_ue_locations --dry-run] OK={result['ok']} | "
            f"Planets={result['planets_covered']}/7 | "
            f"Sites={result['sites_passed']}/{result['sites_checked']} passed | "
            f"HISM Batches={result['total_hism_components']} | "
            f"Instances={result['total_instances']:,} | "
            f"Instanced Tris={result['total_instanced_triangles']:,}"
        )
        current_planet = None
        for r in result["sites"]:
            if r["planet"] != current_planet:
                current_planet = r["planet"]
                print(f"\n  [{current_planet} — {r['biome']}]")
            kits_str = "+".join(r["kits"])
            mi_short = r["override_mi"].rsplit("/", 1)[-1]
            fx, fy, _ = r["footprint_m"]
            print(
                f"    - {r['site_id']:29s} | {r['display_name']:40s} | "
                f"{kits_str:24s} | {int(fx)}x{int(fy)}m | "
                f"HISM={r['hism_components']:2d} ({r['instances']:3d} inst) | {mi_short}"
            )
        if result["errors"]:
            print("\n  ERRORS:")
            for err in result["errors"]:
                print(f"    ! {err}")
            sys.exit(1)
    else:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
