#!/usr/bin/env python3
"""Composable Tier-3 Modular Orbital Station Variant Generator (`generate_orbital_stations.py`).

Builds Star Citizen-level orbital stations purely from verified AAA Tier-3 modular kits
(`orbital_v3`, `refinery_v3`, `mine_v3`, `cargo_hub_v1`, `military_v3`,
`city_diversity_interiors_kit*`, `outpost_interior_*`, and `micro_kit*`) with ZERO
Tier-1 / `/Game/Blocks/` legacy placeholders.

Produces:
  1. `Content/Data/World/orbital_station_variants.json` — Master Station Archetype Catalog,
     connector socket grammar, V7 ship hangar clearance matrix, 4 flagship hero variants +
     8 procedural seed variants (12 unique stations total), and Wave 2 specialty Blender kit list.
  2. `Content/Data/World/Stations/<station_id>.json` — 12 standalone UE 5.8
     `spacegame_modular_site_v2` station layout manifests with connected exterior socket graphs,
     100% walkable pressurized interior concourses, unobstructed V7 ship pads/hangars/berths,
     layered nav/dock/interior lighting pools, and dense Tier-3 MicroKit dressing.
"""

from __future__ import annotations

import glob
import json
import math
import os
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODULAR_KITS_DIR = PROJECT_ROOT / "Content" / "Data" / "ModularKits"
ORBITAL_V3_MANIFEST = PROJECT_ROOT / "SourceAssets" / "generated" / "loc_kit" / "orbital_v3" / "orbital_v3_manifest.json"
SHIPS_V7_DIR = PROJECT_ROOT / "SourceAssets" / "generated" / "ships_v7"
WORLD_DATA_DIR = PROJECT_ROOT / "Content" / "Data" / "World"
STATIONS_OUT_DIR = WORLD_DATA_DIR / "Stations"
CATALOG_OUT_PATH = WORLD_DATA_DIR / "orbital_station_variants.json"

# ---------------------------------------------------------------------------
# Canonical 10 Modular Orbital Connector Sockets
# ---------------------------------------------------------------------------
CONNECTOR_SOCKETS: dict[str, dict[str, Any]] = {
    "spine_fore": {
        "axis": [0.0, 1.0, 0.0],
        "description": "Forward axial spine docking collar (+Y) for main transit spokes, ore booms, distillation runs, or freight magrails.",
        "compatible_roles": ["spoke_truss", "magrail_viaduct", "ore_boom", "conveyor_viaduct", "fuel_pod", "drydock_cradle"],
    },
    "spine_aft": {
        "axis": [0.0, -1.0, 0.0],
        "description": "Aft axial spine docking collar (-Y) for counter-spokes, propellant farms, heavy cargo decks, or capital drydocks.",
        "compatible_roles": ["spoke_truss", "fuel_pod", "drydock_cradle", "cargo_deck", "ore_boom", "smelter_bastion"],
    },
    "port_arm": {
        "axis": [-1.0, 0.0, 0.0],
        "description": "Port lateral arm socket (-X) for habitat ring spokes, mining crushers, cryo tank banks, or container vaults.",
        "compatible_roles": ["spoke_truss", "ore_crusher", "cryo_tanks", "container_vault", "docking_arm", "smelter_bastion"],
    },
    "starboard_arm": {
        "axis": [1.0, 0.0, 0.0],
        "description": "Starboard lateral arm socket (+X) for habitat ring spokes, skip hoists, gantry cranes, or docking arms.",
        "compatible_roles": ["spoke_truss", "skip_hoist", "port_crane", "docking_arm", "fuel_pod", "cargo_deck"],
    },
    "dorsal_tower": {
        "axis": [0.0, 0.0, 1.0],
        "description": "Dorsal zenith crown socket (+Z) for deep-space comms needles, cracking monoliths, exhaust stacks, or freight dispatch towers.",
        "compatible_roles": ["comms_needle", "cracker_monolith", "exhaust_stack", "dispatch_tower", "control_monolith", "headframe"],
    },
    "ventral_keel": {
        "axis": [0.0, 0.0, -1.0],
        "description": "Ventral nadir keel socket (-Z) for armored fusion reactor bulbs, flare/vent booms, or deep-belt anchor pylons.",
        "compatible_roles": ["fusion_reactor", "headframe", "relay_core", "exhaust_stack", "fuel_pod"],
    },
    "hangar_bay": {
        "axis": [0.0, 1.0, 0.0],
        "description": "Unobstructed ship-envelope docking/landing socket for cantilever docking pads, capital drydock cradles, and heavy freighter decks.",
        "compatible_roles": ["docking_arm", "drydock_cradle", "cargo_deck", "quarry_pad", "cargo_pad", "angled_hangar", "approach_laser"],
    },
    "concourse_node": {
        "axis": [0.0, 0.0, 1.0],
        "description": "Pressurized human-scale concourse / habitat ring junction linking exterior ring arcs and interior walkable decks.",
        "compatible_roles": ["hab_ring_arc", "concourse_interior", "observation_lounge", "cantina", "bazaar", "customs_lounge", "corridor"],
    },
    "radiator_wing": {
        "axis": [1.0, 0.0, 0.0],
        "description": "Elevated rotary-gimbal thermal rejection socket cleared above/below all ship approach corridors.",
        "compatible_roles": ["solar_thermal_wing", "fuel_coolant_farm"],
    },
    "industrial_pod": {
        "axis": [1.0, 0.0, 0.0],
        "description": "Heavy modular industrial attachment hardpoint for silos, hoppers, customs inspection arches, straddle cranes, and ISO freight stacks.",
        "compatible_roles": ["mineral_silo", "ore_hopper", "container_stack", "customs_arch", "straddle_crane", "port_crane", "flood_mast", "mine_portal", "cryo_transfer"],
    },
}

# Allowed Tier-3 kit families (strictly zero Tier-1/legacy blocks!)
ALLOWED_TIER3_KITS: set[str] = {
    "orbital_v3",
    "refinery_v3",
    "mine_v3",
    "cargo_hub_v1",
    "military_v3",
    "city_diversity_interiors_kit",
    "city_diversity_interiors_kit_w2",
    "city_diversity_interiors_kit_w3",
    "outpost_interior_industrial_kit",
    "outpost_interior_military_kit",
    "micro_kit",
    "micro_kit_frontier",
    "micro_kit_hangar_armory",
    "micro_kit_high_society",
    "micro_kit_living_civic",
    "micro_kit_transit_systems",
    "micro_kit_underworld_grunge",
    "micro_kit_urban_streetscape",
    "micro_kit_vertical_and_maritime",
}

# ---------------------------------------------------------------------------
# Wave 2 Optional Dedicated Specialty Tier-3 Orbital Components (for L4 GPU)
# ---------------------------------------------------------------------------
WAVE2_SPECIALTY_COMPONENTS: list[dict[str, Any]] = [
    {
        "id": "orb3_armored_observatory_dome_48m",
        "target_classes": ["trade_transit"],
        "socket_type": "dorsal_tower",
        "target_size_m": [48.0, 48.0, 26.0],
        "target_tris": 68000,
        "description": "Translucent-free armored geodesic observatory dome with opaque obsidian sun-baffle shutters, brushed titanium meridian ribs, and interior panoramic star-gallery ring.",
        "visual_impact": "Gives flagship Trade & Transit Hubs an unmistakable Star Citizen Port Tressler / Orison observation crown with zero glass transparency artifacts.",
    },
    {
        "id": "orb3_rotating_hab_ring_segment_30deg",
        "target_classes": ["trade_transit", "orbital_refinery"],
        "socket_type": "concourse_node",
        "target_size_m": [62.0, 26.0, 22.0],
        "target_tris": 54000,
        "description": "Modular 30-degree centrifuge habitat ring arc with interchangeable radius collars, chamfered ceramic window bays, Whipple armor tiles, and recessed docking blisters.",
        "visual_impact": "Enables variable-diameter 180m / 280m / 440m centrifuge wheels and twin counter-rotating hab rings without distorting the 90-degree hero ring.",
    },
    {
        "id": "orb3_ore_capture_tether_claw_64m",
        "target_classes": ["orbital_mining"],
        "socket_type": "industrial_pod",
        "target_size_m": [32.0, 64.0, 28.0],
        "target_tris": 72000,
        "description": "Heavy three-jaw magnetic asteroid-capture grapple claw with hydraulic winch drums, tensioned braided tether cables, floodlight yokes, and ore-breaker laser emitter.",
        "visual_impact": "Instantly communicates Orbital Mining identity from 10 km approach — physically clamping captured asteroid boulders to the mining rig.",
    },
    {
        "id": "orb3_docking_collar_airlock_16m",
        "target_classes": ["trade_transit", "orbital_mining", "orbital_refinery", "orbital_cargo"],
        "socket_type": "hangar_bay",
        "target_size_m": [16.0, 24.0, 14.0],
        "target_tris": 38000,
        "description": "Glowing hard-dock umbilical airlock collar with telescoping pressure bellows, dual cyan/amber optical alignment rails, and pressurized ship-to-station boarding hatch.",
        "visual_impact": "Allows capital carriers (bastion_v7) and heavy haulers (foundry_v7) to hard-dock directly alongside station concourses for seamless EVA-free boarding.",
    },
    {
        "id": "orb3_foldout_thermal_radiator_wing_120m",
        "target_classes": ["orbital_refinery", "trade_transit"],
        "socket_type": "radiator_wing",
        "target_size_m": [120.0, 34.0, 10.0],
        "target_tris": 46000,
        "description": "Articulated accordion-hinge molten-salt radiator fin wing with glowing cherry-amber heat pipes, gold MLI manifold shrouds, and rotary coolant swivel hub.",
        "visual_impact": "Gives Orbital Refineries huge glowing thermal-rejection sails distinct from photovoltaic solar wings, dramatic against dark orbital space.",
    },
    {
        "id": "orb3_intermodal_container_gantry_60m",
        "target_classes": ["orbital_cargo"],
        "socket_type": "industrial_pod",
        "target_size_m": [28.0, 60.0, 32.0],
        "target_tris": 62000,
        "description": "Zero-G magnetic rail container transfer gantry arm with articulated four-point ISO grapple spreader, customs X-ray scanner bridge, and stacked freight rack clamps.",
        "visual_impact": "Anchors Orbital Cargo Logistics Terminals with true zero-G spaceport freight-handling machinery instead of gravity-bound crane pedestals.",
    },
]

# ---------------------------------------------------------------------------
# Class Definitions & Themes (4 Distinct Star Citizen-Level Archetypes)
# ---------------------------------------------------------------------------
STATION_CLASS_SPECS: dict[str, dict[str, Any]] = {
    "trade_transit": {
        "display_name": "Orbital Trade & Transit Hub",
        "role_summary": "Pressurized civic docking concourses, multi-bay hangars, observation lounges, shopping & cantina promenade, centrifuge habitat rings, and glowing landing-guidance arrays.",
        "palette_name": "native_orbital_aerospace_civic",
        "interior_palette_name": "native_orbital_civic_interior",
        "color_temp_k_range": [3200, 4200],
        "exterior_accent_rgb": [0.14, 0.88, 1.0],
        "interior_light_rgb": [1.0, 0.92, 0.80],
        "strobe_rgb": [1.0, 0.14, 0.08],
        "signature_exterior_ids": [
            "orb3_axial_command_core_120m",
            "orb3_habitat_ring_arc_90deg",
            "orb3_radial_spoke_truss_140m",
            "orb3_cantilever_docking_arm_80m",
            "orb3_capital_drydock_cradle_110m",
            "orb3_comms_sensor_needle_90m",
            "orb3_fusion_reactor_bulb_64m",
            "orb3_solar_thermal_wing_140m",
            "mc3_laser_approach_emitter",
        ],
        "signature_interior_ids": [
            "orb3_galleria_concourse_interior_36m",
            "cdi3_interior_starport_observation_lounge_24m",
            "cdi2_interior_covered_market_bazaar_24m",
            "cdi_interior_city_cantina_bar_16m",
            "cdi_interior_tech_market_shop_16m",
            "cdi2_interior_starport_customs_lounge_24m",
            "cdi_interior_medbay_clinic_16m",
            "cdi3_interior_walkin_apartment_block_18m",
            "oim_hangar_access_airlock_12m",
            "oim_corridor_straight_8m",
        ],
    },
    "orbital_mining": {
        "display_name": "Orbital Mining Station",
        "role_summary": "Heavy asteroid-anchor truss booms, ore-crusher hoppers, inclined slag chutes, industrial docking clamps, floodlit mining bays, working-class crew mess, and refinery intake.",
        "palette_name": "native_orbital_mining_industrial",
        "interior_palette_name": "native_orbital_mining_interior",
        "color_temp_k_range": [2400, 3100],
        "exterior_accent_rgb": [1.0, 0.56, 0.12],
        "interior_light_rgb": [1.0, 0.82, 0.56],
        "strobe_rgb": [1.0, 0.22, 0.06],
        "signature_exterior_ids": [
            "orb3_axial_command_core_120m",
            "orb3_frontier_relay_core_52m",
            "mn3_excavator_bore_bridge_84m",
            "mn3_ore_crusher_monolith_52m",
            "mn3_inclined_skip_hoist_64m",
            "mn3_mineral_silo_battery_28m",
            "mn3_ventilation_exhaust_stack_40m",
            "mn3_mine_portal_tunnel_mouth_24m",
            "mn3_quarry_cantilever_pad_32m",
            "rf3_ore_hopper_silo_24m",
            "orb3_capital_drydock_cradle_110m",
            "mc3_deck_gantry_flood_mast",
        ],
        "signature_interior_ids": [
            "orb3_drydock_engineering_interior_28m",
            "mn3_bore_control_overlook_20m",
            "rf3_smelter_hall_interior_40m",
            "cdi_interior_industrial_dive_diner_16m",
            "oii_miner_locker_and_decon_10m",
            "oii_ore_assay_lab_10m",
            "oii_workshop_and_fabrication_12m",
            "oim_barracks_bunkroom_12m",
            "oii_industrial_corridor_8m",
            "oim_hangar_access_airlock_12m",
        ],
    },
    "orbital_refinery": {
        "display_name": "Orbital Refinery Station",
        "role_summary": "Tall pressurized distillation stacks, cryo-fuel storage spheres, glowing heat-radiator fins, flare & vent booms, pipe-bridge catwalks, hazardous processing decks, and tanker docking arms.",
        "palette_name": "native_orbital_refinery_thermal",
        "interior_palette_name": "native_orbital_refinery_interior",
        "color_temp_k_range": [2100, 2900],
        "exterior_accent_rgb": [1.0, 0.32, 0.06],
        "interior_light_rgb": [1.0, 0.78, 0.50],
        "strobe_rgb": [1.0, 0.12, 0.04],
        "signature_exterior_ids": [
            "orb3_axial_command_core_120m",
            "rf3_cracker_monolith_150m",
            "rf3_smelter_bastion_96m",
            "rf3_cryo_tank_monolith_32m",
            "rf3_ore_conveyor_viaduct_48m",
            "rf3_plasma_bore_headframe_56m",
            "orb3_fuel_depot_pod_48m",
            "orb3_solar_thermal_wing_140m",
            "orb3_fusion_reactor_bulb_64m",
            "orb3_cantilever_docking_arm_80m",
            "rf3_cargo_pad_apron_36m",
            "orb3_capital_drydock_cradle_110m",
        ],
        "signature_interior_ids": [
            "rf3_smelter_hall_interior_40m",
            "rf3_refinery_control_bridge_20m",
            "orb3_drydock_engineering_interior_28m",
            "oii_power_substation_10m",
            "oii_miner_locker_and_decon_10m",
            "cdi_interior_industrial_dive_diner_16m",
            "cdi_interior_medbay_clinic_16m",
            "oim_barracks_bunkroom_12m",
            "oii_industrial_corridor_8m",
            "oim_hangar_access_airlock_12m",
        ],
    },
    "orbital_cargo": {
        "display_name": "Orbital Cargo Logistics Terminal",
        "role_summary": "Massive modular container gantry arms, stacked intermodal freight racks, automated crane rails, customs inspection gates, wide freighter landing pads, and automated cargo transfer concourses.",
        "palette_name": "native_orbital_cargo_logistics",
        "interior_palette_name": "native_orbital_cargo_interior",
        "color_temp_k_range": [4400, 5600],
        "exterior_accent_rgb": [0.22, 0.84, 0.96],
        "interior_light_rgb": [0.94, 0.96, 1.0],
        "strobe_rgb": [1.0, 0.64, 0.08],
        "signature_exterior_ids": [
            "orb3_axial_command_core_120m",
            "cg1_unified_heavy_cargo_deck_76m",
            "cg1_cantilever_port_crane_48m",
            "cg1_automated_container_vault_44m",
            "cg1_intermodal_magrail_viaduct_48m",
            "cg1_customs_inspection_arch_28m",
            "cg1_freight_dispatch_tower_38m",
            "cg1_bulk_cryo_transfer_bay_28m",
            "cg1_iso_freight_pod_cluster_16m",
            "rf3_straddle_gantry_crane_42m",
            "orb3_capital_drydock_cradle_110m",
            "orb3_cantilever_docking_arm_80m",
        ],
        "signature_interior_ids": [
            "cg1_sorting_warehouse_interior_44m",
            "cg1_dispatch_control_interior_20m",
            "cdi2_interior_starport_customs_lounge_24m",
            "cdi2_interior_ship_parts_garage_20m",
            "oii_cargo_loading_dock_12m",
            "cdi_interior_city_cantina_bar_16m",
            "oim_mess_hall_canteen_12m",
            "oim_barracks_bunkroom_12m",
            "oii_industrial_corridor_8m",
            "oim_hangar_access_airlock_12m",
        ],
    },
}

# ---------------------------------------------------------------------------
# 12 Canonical Station Specifications (4 Flagship Heroes + 8 Procedural Seeds)
# ---------------------------------------------------------------------------
STATION_MANIFEST_SPECS: list[dict[str, Any]] = [
    # --- 4 FLAGSHIP HERO VARIANTS (1 per class) ---
    {
        "station_id": "arden_highport_trade",
        "title": "Arden Highport Transit Hub",
        "station_class": "trade_transit",
        "is_hero": True,
        "orbit_body": "Arden",
        "faction": "Concord",
        "wealth": 0.92,
        "seed": 4101,
        "ring_arcs": 4,
        "spine_extensions": 2,
        "radiator_wings": 4,
        "extra_docking_arms": 2,
        "color_temp_k": 3500,
        "subtitle": "Flagship 440m Concord centrifuge transit hub over Arden with quad docking piers, capital drydock cradle, laser approach lanes, and grand Galleria promenade.",
    },
    {
        "station_id": "kharis_belt_mining",
        "title": "Kharis Belt Ore-Anchor Station",
        "station_class": "orbital_mining",
        "is_hero": True,
        "orbit_body": "Kharis",
        "faction": "Ringers' Guild",
        "wealth": 0.42,
        "seed": 4201,
        "ring_arcs": 0,
        "spine_extensions": 2,
        "radiator_wings": 2,
        "extra_docking_arms": 1,
        "color_temp_k": 2650,
        "subtitle": "Flagship Ringers' Guild deep-belt asteroid mining rig with twin 84m excavator anchor booms, 52m ore crusher monolith, 64m inclined skip hoist, and floodlit mining drydock.",
    },
    {
        "station_id": "cinder_orbit_refinery",
        "title": "Cinder Orbit Thermal Refinery",
        "station_class": "orbital_refinery",
        "is_hero": True,
        "orbit_body": "Cinder",
        "faction": "Aurelian Syndicate",
        "wealth": 0.64,
        "seed": 4301,
        "ring_arcs": 1,
        "spine_extensions": 2,
        "radiator_wings": 4,
        "extra_docking_arms": 2,
        "color_temp_k": 2350,
        "subtitle": "Flagship orbital cracking & cryo-fuel refinery crowned by a 150m distillation monolith, molten-salt radiator sails, cryo tank farms, smelter bastion, and tanker docking piers.",
    },
    {
        "station_id": "vesper_freight_terminal",
        "title": "Vesper Intermodal Freight Terminal",
        "station_class": "orbital_cargo",
        "is_hero": True,
        "orbit_body": "Vesper",
        "faction": "Concord Logistics",
        "wealth": 0.78,
        "seed": 4401,
        "ring_arcs": 0,
        "spine_extensions": 3,
        "radiator_wings": 2,
        "extra_docking_arms": 2,
        "color_temp_k": 5000,
        "subtitle": "Flagship zero-G intermodal logistics terminal with twin 76m heavy freighter decks, cantilever port cranes, automated container vaults, magrail viaducts, and customs scanner arches.",
    },
    # --- 8 PROCEDURAL VARIANT SEEDS (2 per class) ---
    {
        "station_id": "meridian_skyport_exchange",
        "title": "Meridian Skyport Trade Exchange",
        "station_class": "trade_transit",
        "is_hero": False,
        "orbit_body": "Arden",
        "faction": "Concord",
        "wealth": 0.84,
        "seed": 5101,
        "ring_arcs": 2,
        "spine_extensions": 1,
        "radiator_wings": 2,
        "extra_docking_arms": 2,
        "color_temp_k": 3300,
        "subtitle": "Split-crescent 180-degree commercial trade wheel with twin opposing hab arcs, bustling bazaar concourse, and four rapid-turnaround courier pads.",
    },
    {
        "station_id": "helion_crown_concourse",
        "title": "Helion Crown Diplomatic Concourse",
        "station_class": "trade_transit",
        "is_hero": False,
        "orbit_body": "Vesper",
        "faction": "Concord",
        "wealth": 0.96,
        "seed": 5102,
        "ring_arcs": 4,
        "spine_extensions": 2,
        "radiator_wings": 4,
        "extra_docking_arms": 3,
        "color_temp_k": 4100,
        "subtitle": "Full-ring diplomatic transit hub with dual capital drydock slips, elevated observation lounges, luxury lobby wing, and high-visibility sapphire approach corridors.",
    },
    {
        "station_id": "ironspine_rockhopper_rig",
        "title": "Ironspine Rockhopper Extraction Rig",
        "station_class": "orbital_mining",
        "is_hero": False,
        "orbit_body": "Arden",
        "faction": "Frontier Prospectors",
        "wealth": 0.36,
        "seed": 5201,
        "ring_arcs": 0,
        "spine_extensions": 1,
        "radiator_wings": 2,
        "extra_docking_arms": 1,
        "color_temp_k": 2500,
        "subtitle": "Asymmetric high-output belt extraction rig with dual inclined skip chutes, triple mineral silos, and heavy Foundry-class mining leviathan cradle.",
    },
    {
        "station_id": "brannoch_slag_anchor",
        "title": "Brannoch Slag-Anchor Outpost",
        "station_class": "orbital_mining",
        "is_hero": False,
        "orbit_body": "Kharis",
        "faction": "Ringers' Guild",
        "wealth": 0.28,
        "seed": 5202,
        "ring_arcs": 0,
        "spine_extensions": 1,
        "radiator_wings": 2,
        "extra_docking_arms": 0,
        "color_temp_k": 2950,
        "subtitle": "Rugged deep-belt frontier relay & ore-sorting anchor combining a compact relay core, heavy bore bridge, ore hopper battery, and working-class crew mess.",
    },
    {
        "station_id": "brannoch_cryo_cracker",
        "title": "Brannoch Ring Cryo-Cracker",
        "station_class": "orbital_refinery",
        "is_hero": False,
        "orbit_body": "Kharis",
        "faction": "Ringers' Guild",
        "wealth": 0.52,
        "seed": 5301,
        "ring_arcs": 0,
        "spine_extensions": 2,
        "radiator_wings": 4,
        "extra_docking_arms": 1,
        "color_temp_k": 2200,
        "subtitle": "Ice-ring deuterium cracking refinery with dual distillation towers, four molten-salt thermal sails, quad cryo-tank banks, and heavy pipe-bridge catwalks.",
    },
    {
        "station_id": "pyre_orbital_distillery",
        "title": "Pyre Orbital Fuel Distillery",
        "station_class": "orbital_refinery",
        "is_hero": False,
        "orbit_body": "Cinder",
        "faction": "Aurelian Syndicate",
        "wealth": 0.58,
        "seed": 5302,
        "ring_arcs": 2,
        "spine_extensions": 1,
        "radiator_wings": 4,
        "extra_docking_arms": 2,
        "color_temp_k": 2750,
        "subtitle": "High-throughput volcanic-orbit propellant distillery featuring twin smelter bastions, crescent crew hab arc, plasma flare headframes, and tanker mooring berths.",
    },
    {
        "station_id": "arden_l4_container_yard",
        "title": "Arden L4 Container Yard",
        "station_class": "orbital_cargo",
        "is_hero": False,
        "orbit_body": "Arden",
        "faction": "Concord Logistics",
        "wealth": 0.82,
        "seed": 5401,
        "ring_arcs": 0,
        "spine_extensions": 3,
        "radiator_wings": 2,
        "extra_docking_arms": 2,
        "color_temp_k": 5400,
        "subtitle": "High-capacity L4 transshipment yard with triple wide freighter decks, four cantilever container cranes, dual customs scanner arches, and automated sorting vault.",
    },
    {
        "station_id": "kharis_freeport_depot",
        "title": "Kharis Freeport Logistics Depot",
        "station_class": "orbital_cargo",
        "is_hero": False,
        "orbit_body": "Kharis",
        "faction": "Independent Haulers",
        "wealth": 0.45,
        "seed": 5402,
        "ring_arcs": 0,
        "spine_extensions": 2,
        "radiator_wings": 2,
        "extra_docking_arms": 1,
        "color_temp_k": 4500,
        "subtitle": "Frontier bulk freight & black-market customs bypass terminal with elongated magrail viaduct spine, straddle gantry cranes, and ISO pod yards.",
    },
]


# ---------------------------------------------------------------------------
# Real Tier-3 Mesh Catalog & V7 Ship Envelope Loaders
# ---------------------------------------------------------------------------
def load_tier3_catalog() -> dict[str, dict[str, Any]]:
    """Loads EVERY verified Tier-3 mesh ID, UE static mesh path, and local bounds (m) from disk."""
    catalog: dict[str, dict[str, Any]] = {}

    if ORBITAL_V3_MANIFEST.exists():
        orb = json.loads(ORBITAL_V3_MANIFEST.read_text(encoding="utf-8"))
        for mod in orb.get("modules", []):
            mid = mod["id"]
            catalog[mid] = {
                "id": mid,
                "kit": "orbital_v3",
                "static_mesh": f"/Game/Art/Modular/orbital_v3/SM_{mid}.SM_{mid}",
                "bmin": [float(v) for v in mod["bounds_min"]],
                "bmax": [float(v) for v in mod["bounds_max"]],
                "size_m": [round(float(mod["bounds_max"][i]) - float(mod["bounds_min"][i]), 3) for i in range(3)],
                "tris": int(mod.get("tris", 0)),
                "is_interior": mod.get("tier") == "C_hero_interior",
                "is_landing_pad": mid in ("orb3_cantilever_docking_arm_80m", "orb3_frontier_relay_core_52m"),
            }

    for kit_path in sorted(MODULAR_KITS_DIR.glob("*_kit.json")):
        data = json.loads(kit_path.read_text(encoding="utf-8"))
        kit_name = data.get("culture", kit_path.stem)
        if kit_name not in ALLOWED_TIER3_KITS:
            continue
        for row in data.get("rows", []):
            mn = row.get("BoundsMinCm")
            mx = row.get("BoundsMaxCm")
            if not mn or not mx:
                continue
            mid = row["Name"]
            bmin = [round(float(v) / 100.0, 4) for v in mn]
            bmax = [round(float(v) / 100.0, 4) for v in mx]
            catalog[mid] = {
                "id": mid,
                "kit": kit_name,
                "static_mesh": row["StaticMesh"],
                "bmin": bmin,
                "bmax": bmax,
                "size_m": [round(bmax[i] - bmin[i], 3) for i in range(3)],
                "tris": int(row.get("Triangles", 0)),
                "is_interior": bool(row.get("IsInterior", False)),
                "is_landing_pad": bool(row.get("IsLandingPad", False)),
            }

    return catalog


def load_v7_ship_envelopes() -> dict[str, dict[str, Any]]:
    """Loads exact real bounding dimensions of all 8 V7 ships from generated ship reports."""
    ships: dict[str, dict[str, Any]] = {}
    for ship_dir in sorted(SHIPS_V7_DIR.glob("*_v7")):
        sid = ship_dir.name
        report_path = ship_dir / f"{sid}_report.json"
        if not report_path.exists():
            continue
        rpt = json.loads(report_path.read_text(encoding="utf-8"))
        bounds = rpt.get("bounds") or {}
        if not ("f" in bounds and "r" in bounds and "u" in bounds):
            continue
        length = round(float(bounds["f"][1]) - float(bounds["f"][0]), 2)
        width = round(float(bounds["r"][1]) - float(bounds["r"][0]), 2)
        height = round(float(bounds["u"][1]) - float(bounds["u"][0]), 2)
        if length >= 100.0:
            bay_class = "capital_mooring_berth"
        elif length >= 45.0 or width >= 32.0:
            bay_class = "heavy_drydock_or_freight_deck"
        else:
            bay_class = "standard_cantilever_pad"
        ships[sid] = {
            "ship_id": sid,
            "length_m": length,
            "width_m": width,
            "height_m": height,
            "required_bay_class": bay_class,
        }
    return ships


# ---------------------------------------------------------------------------
# 3D Transform & Bounding-Box Math (Exact World AABB for Connectivity/Clearance)
# ---------------------------------------------------------------------------
def _rotate_point_xyz(
    px: float, py: float, pz: float,
    yaw_deg: float, pitch_deg: float, roll_deg: float,
) -> tuple[float, float, float]:
    """Applies intrinsic Z-Y-X Euler rotation (roll X, pitch Y, yaw Z) to local point."""
    rx = math.radians(roll_deg)
    ry = math.radians(pitch_deg)
    rz = math.radians(yaw_deg)

    # Roll around X
    cx, sx = math.cos(rx), math.sin(rx)
    y1 = py * cx - pz * sx
    z1 = py * sx + pz * cx
    x1 = px

    # Pitch around Y
    cy, sy = math.cos(ry), math.sin(ry)
    x2 = x1 * cy + z1 * sy
    z2 = -x1 * sy + z1 * cy
    y2 = y1

    # Yaw around Z
    cz, sz = math.cos(rz), math.sin(rz)
    x3 = x2 * cz - y2 * sz
    y3 = x2 * sz + y2 * cz
    z3 = z2
    return (x3, y3, z3)


def compute_world_aabb(
    bmin: list[float],
    bmax: list[float],
    pos: tuple[float, float, float],
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float = 1.0,
) -> tuple[list[float], list[float]]:
    """Transforms all 8 local AABB corners into world space and returns tight world [min, max]."""
    yaw, pitch, roll = rot_deg
    xs, ys, zs = [], [], []
    for ix in (bmin[0] * scale, bmax[0] * scale):
        for iy in (bmin[1] * scale, bmax[1] * scale):
            for iz in (bmin[2] * scale, bmax[2] * scale):
                wx, wy, wz = _rotate_point_xyz(ix, iy, iz, yaw, pitch, roll)
                xs.append(wx + pos[0])
                ys.append(wy + pos[1])
                zs.append(wz + pos[2])
    return (
        [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)],
        [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)],
    )


def aabb_distance(a_min: list[float], a_max: list[float], b_min: list[float], b_max: list[float]) -> float:
    """Euclidean distance between two 3D AABBs (0.0 if touching or overlapping)."""
    sq = 0.0
    for i in range(3):
        if a_max[i] < b_min[i]:
            d = b_min[i] - a_max[i]
            sq += d * d
        elif b_max[i] < a_min[i]:
            d = a_min[i] - b_max[i]
            sq += d * d
    return math.sqrt(sq)


def aabb_intersects_strict(
    a_min: list[float], a_max: list[float],
    b_min: list[float], b_max: list[float],
    eps: float = 0.05,
) -> bool:
    """True if two 3D AABBs strictly overlap by more than `eps` on all 3 axes."""
    for i in range(3):
        if a_max[i] <= b_min[i] + eps or b_max[i] <= a_min[i] + eps:
            return False
    return True


def kelvin_to_rgb(kelvin: float) -> list[float]:
    """Converts lighting color temperature (2000K-6500K) to normalized linear RGB."""
    t = max(2000.0, min(6500.0, float(kelvin))) / 100.0
    r = 1.0
    g = min(1.0, max(0.0, (99.4708 * math.log(t) - 161.1196) / 255.0))
    if t <= 19.0:
        b = 0.0
    elif t >= 66.0:
        b = 1.0
    else:
        b = min(1.0, max(0.0, (138.5177 * math.log(t - 10.0) - 305.0448) / 255.0))
    return [round(r, 3), round(g, 3), round(b, 3)]


# ---------------------------------------------------------------------------
# Stateful Modular Station Assembler
# ---------------------------------------------------------------------------
@dataclass
class PlacedNode:
    node_id: str
    mesh_id: str
    kit: str
    static_mesh: str
    layer: str  # exterior_structural | interior_room | interior_corridor | interior_prop | pad_equipment
    parent_node_id: str | None
    attached_socket: str | None
    pos: tuple[float, float, float]
    rot_deg: tuple[float, float, float]  # (yaw, pitch, roll)
    scale: float
    world_min: list[float]
    world_max: list[float]
    palette_idx: int = 0
    tag: str = ""
    tris: int = 0


@dataclass
class StationBuilder:
    spec: dict[str, Any]
    catalog: dict[str, dict[str, Any]]
    rng: random.Random
    nodes: list[PlacedNode] = field(default_factory=list)
    node_by_id: dict[str, PlacedNode] = field(default_factory=dict)
    pads: list[dict[str, Any]] = field(default_factory=list)
    hangar_envelopes: list[dict[str, Any]] = field(default_factory=list)
    interior_rooms: list[dict[str, Any]] = field(default_factory=list)
    interior_doors: list[dict[str, Any]] = field(default_factory=list)
    lights: list[dict[str, Any]] = field(default_factory=list)
    npc_spots: list[dict[str, Any]] = field(default_factory=list)
    walk_paths: list[dict[str, Any]] = field(default_factory=list)
    player_spots: dict[str, dict[str, Any]] = field(default_factory=dict)
    sockets_used: dict[str, list[str]] = field(default_factory=lambda: {k: [] for k in CONNECTOR_SOCKETS})

    def place(
        self,
        node_id: str,
        mesh_id: str,
        pos: tuple[float, float, float],
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float = 1.0,
        *,
        layer: str = "exterior_structural",
        parent_node_id: str | None = None,
        attached_socket: str | None = None,
        palette_idx: int = 0,
        tag: str = "",
    ) -> PlacedNode:
        if mesh_id not in self.catalog:
            raise KeyError(f"Unverified mesh_id '{mesh_id}' not found in Tier-3 catalog!")
        if node_id in self.node_by_id:
            raise ValueError(f"Duplicate node_id '{node_id}'")
        if attached_socket is not None and attached_socket not in CONNECTOR_SOCKETS:
            raise ValueError(f"Invalid connector socket '{attached_socket}'")

        meta = self.catalog[mesh_id]
        wmin, wmax = compute_world_aabb(meta["bmin"], meta["bmax"], pos, rot_deg, scale)
        node = PlacedNode(
            node_id=node_id,
            mesh_id=mesh_id,
            kit=meta["kit"],
            static_mesh=meta["static_mesh"],
            layer=layer,
            parent_node_id=parent_node_id,
            attached_socket=attached_socket,
            pos=(round(pos[0], 3), round(pos[1], 3), round(pos[2], 3)),
            rot_deg=(round(rot_deg[0], 2), round(rot_deg[1], 2), round(rot_deg[2], 2)),
            scale=round(float(scale), 4),
            world_min=wmin,
            world_max=wmax,
            palette_idx=palette_idx,
            tag=tag,
            tris=meta["tris"],
        )
        self.nodes.append(node)
        self.node_by_id[node_id] = node
        if attached_socket is not None:
            self.sockets_used[attached_socket].append(node_id)
        return node

    def place_flush(
        self,
        node_id: str,
        mesh_id: str,
        parent_id: str,
        socket_name: str,
        face: str,
        *,
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float = 1.0,
        overlap_m: float = 1.5,
        offset_xyz: tuple[float, float, float] = (0.0, 0.0, 0.0),
        layer: str = "exterior_structural",
        tag: str = "",
    ) -> PlacedNode:
        """Places a child module flush against a specific world AABB face (+X/-X/+Y/-Y/+Z/-Z) of parent_id."""
        parent = self.node_by_id[parent_id]
        meta = self.catalog[mesh_id]
        cmin, cmax = compute_world_aabb(meta["bmin"], meta["bmax"], (0.0, 0.0, 0.0), rot_deg, scale)
        pcx = 0.5 * (parent.world_min[0] + parent.world_max[0])
        pcy = 0.5 * (parent.world_min[1] + parent.world_max[1])
        pcz = 0.5 * (parent.world_min[2] + parent.world_max[2])

        x, y, z = pcx + offset_xyz[0], pcy + offset_xyz[1], pcz + offset_xyz[2]
        if face == "+X":
            x = parent.world_max[0] - overlap_m - cmin[0] + offset_xyz[0]
        elif face == "-X":
            x = parent.world_min[0] + overlap_m - cmax[0] + offset_xyz[0]
        elif face == "+Y":
            y = parent.world_max[1] - overlap_m - cmin[1] + offset_xyz[1]
        elif face == "-Y":
            y = parent.world_min[1] + overlap_m - cmax[1] + offset_xyz[1]
        elif face == "+Z":
            z = parent.world_max[2] - overlap_m - cmin[2] + offset_xyz[2]
        elif face == "-Z":
            z = parent.world_min[2] + overlap_m - cmax[2] + offset_xyz[2]
        else:
            raise ValueError(f"Unknown face '{face}'")

        return self.place(
            node_id, mesh_id, (x, y, z), rot_deg=rot_deg, scale=scale,
            layer=layer, parent_node_id=parent_id, attached_socket=socket_name, tag=tag,
        )

    def add_light(
        self,
        kind: str,
        pos: tuple[float, float, float],
        colour: list[float],
        lumens: float,
        radius_m: float,
        kelvin: int | None = None,
    ) -> None:
        entry: dict[str, Any] = {
            "kind": kind,
            "x": round(pos[0], 2),
            "y": round(pos[1], 2),
            "z": round(pos[2], 2),
            "point": [round(pos[0], 2), round(pos[1], 2), round(pos[2], 2)],
            "colour": [round(c, 3) for c in colour],
            "lumens_suggested": round(float(lumens), 1),
            "radius_m": round(float(radius_m), 1),
        }
        if kelvin is not None:
            entry["color_temp_k"] = int(kelvin)
        self.lights.append(entry)

    def add_pad(
        self,
        name: str,
        centre: tuple[float, float, float],
        yaw_deg: float,
        size_m: float,
        clear_height_m: float,
        bay_class: str,
        support_node_ids: list[str],
        approach_dir: tuple[float, float, float],
        envelope_lwh: tuple[float, float, float],
        is_enclosed_cradle: bool = False,
    ) -> None:
        rad = math.radians(yaw_deg)
        nose = [round(math.cos(rad), 4), round(math.sin(rad), 4), 0.0]
        self.pads.append({
            "name": name,
            "x": round(centre[0], 2),
            "y": round(centre[1], 2),
            "z": round(centre[2], 2),
            "yaw": round(yaw_deg, 2),
            "radius": round(size_m * 0.5, 2),
            "centre": [round(centre[0], 2), round(centre[1], 2), round(centre[2], 2)],
            "nose": nose,
            "size_m": round(size_m, 2),
            "clear_height_m": round(clear_height_m, 2),
            "bay_class": bay_class,
        })

        # Compute exact 3D ship-clearance prism world AABB (elevated +1.2m above pad deck so it clears the deck surface)
        L, W, H = envelope_lwh
        if is_enclosed_cradle:
            # Inside open drydock bay (centered on cradle center)
            local_min = [-W * 0.5, -L * 0.5, -H * 0.5]
            local_max = [W * 0.5, L * 0.5, H * 0.5]
            env_min, env_max = compute_world_aabb(local_min, local_max, centre, (yaw_deg, 0.0, 0.0), 1.0)
        else:
            # Open-top pad / mooring berth starting 1.2m above deck surface
            local_min = [-L * 0.5, -W * 0.5, 1.2]
            local_max = [L * 0.5, W * 0.5, 1.2 + H]
            env_min, env_max = compute_world_aabb(local_min, local_max, centre, (yaw_deg, 0.0, 0.0), 1.0)

        # Also compute 90m outward approach prism along approach_dir
        ax, ay, az = approach_dir
        alen = math.hypot(ax, ay, az) or 1.0
        ax, ay, az = ax / alen, ay / alen, az / alen
        ap_center = (
            centre[0] + ax * (L * 0.5 + 48.0),
            centre[1] + ay * (L * 0.5 + 48.0),
            centre[2] + (0.0 if is_enclosed_cradle else H * 0.5 + 4.0) + az * 48.0,
        )
        ap_min = [round(ap_center[0] - 24.0, 3), round(ap_center[1] - 24.0, 3), round(ap_center[2] - 16.0, 3)]
        ap_max = [round(ap_center[0] + 24.0, 3), round(ap_center[1] + 24.0, 3), round(ap_center[2] + 16.0, 3)]

        self.hangar_envelopes.append({
            "pad_name": name,
            "bay_class": bay_class,
            "is_enclosed_cradle": is_enclosed_cradle,
            "envelope_lwh_m": [round(L, 2), round(W, 2), round(H, 2)],
            "clearance_min": env_min,
            "clearance_max": env_max,
            "approach_min": ap_min,
            "approach_max": ap_max,
            "support_node_ids": list(support_node_ids),
            "approach_dir": [round(ax, 4), round(ay, 4), round(az, 4)],
        })

    def add_npc_spot(self, role: str, pose: str, pos: tuple[float, float, float], yaw_deg: float, note: str) -> None:
        rad = math.radians(yaw_deg)
        self.npc_spots.append({
            "role": role,
            "pose": pose,
            "x": round(pos[0], 2),
            "y": round(pos[1], 2),
            "z": round(pos[2], 2),
            "yaw": round(yaw_deg, 2),
            "point": [round(pos[0], 2), round(pos[1], 2), round(pos[2], 2)],
            "facing": [round(math.cos(rad), 4), round(math.sin(rad), 4), 0.0],
            "note": note,
        })


# ---------------------------------------------------------------------------
# Class-Specific Exterior Architecture Composers (100% Connected & Clear!)
# ---------------------------------------------------------------------------
def _attach_cantilever_docking_arm(
    sb: StationBuilder,
    node_id: str,
    parent_id: str,
    root_pos: tuple[float, float, float],
    yaw_deg: float,
    scale: float,
    pad_label: str,
    accent_rgb: list[float],
    add_laser: bool = False,
) -> PlacedNode:
    """Attaches `orb3_cantilever_docking_arm_80m` outward from root_pos along rotated +Y, registers pad & lights."""
    arm = sb.place(
        node_id,
        "orb3_cantilever_docking_arm_80m",
        root_pos,
        rot_deg=(yaw_deg, 0.0, 0.0),
        scale=scale,
        layer="exterior_structural",
        parent_node_id=parent_id,
        attached_socket="hangar_bay",
        tag=f"docking_arm_{pad_label}",
    )
    # Local pad center is (0, +62*scale, 0); rotated by yaw_deg around Z:
    dx, dy, dz = _rotate_point_xyz(0.0, 62.0 * scale, 0.0, yaw_deg, 0.0, 0.0)
    pad_c = (root_pos[0] + dx, root_pos[1] + dy, root_pos[2] + dz)
    out_dx, out_dy, _ = _rotate_point_xyz(0.0, 1.0, 0.0, yaw_deg, 0.0, 0.0)
    support_ids = [arm.node_id]

    if add_laser:
        # Place glowing laser approach emitter tucked cleanly alongside pier root (below deck Z=-4.2m)
        ldx, ldy, _ = _rotate_point_xyz(14.5 * scale, 22.0 * scale, -4.5, yaw_deg, 0.0, 0.0)
        laser = sb.place(
            f"{node_id}_laser_guide",
            "mc3_laser_approach_emitter",
            (root_pos[0] + ldx, root_pos[1] + ldy, root_pos[2] - 4.5),
            rot_deg=(yaw_deg, 0.0, 0.0),
            scale=0.62,
            layer="pad_equipment",
            parent_node_id=arm.node_id,
            attached_socket="hangar_bay",
            tag="laser_approach_array",
        )
        support_ids.append(laser.node_id)

    # Pad size at scale 1.25 -> 45m octagon clearing wyvern_v7, shrike_v7, kestrel_v7, nightjar_v7!
    pad_size = round(36.0 * scale, 1)
    sb.add_pad(
        name=pad_label,
        centre=pad_c,
        yaw_deg=yaw_deg + 90.0,
        size_m=pad_size,
        clear_height_m=140.0,
        bay_class="standard_cantilever_pad",
        support_node_ids=support_ids,
        approach_dir=(out_dx, out_dy, 0.15),
        envelope_lwh=(max(42.0, pad_size), max(34.0, pad_size * 0.88), 24.0),
        is_enclosed_cradle=False,
    )
    # Hangar guide lights + approach strobes
    sb.add_light("hangar_guide", (pad_c[0], pad_c[1], pad_c[2] + 6.5), accent_rgb, 145000.0, 42.0)
    sb.add_light(
        "nav_strobe",
        (pad_c[0] + out_dx * 18.0 * scale, pad_c[1] + out_dy * 18.0 * scale, pad_c[2] + 2.2),
        [1.0, 0.16, 0.08],
        95000.0,
        36.0,
    )
    return arm


def _attach_drydock_and_capital_berth(
    sb: StationBuilder,
    cradle_id: str,
    parent_id: str,
    center_pos: tuple[float, float, float],
    yaw_deg: float,
    scale: float,
    bay_label: str,
    berth_label: str,
    accent_rgb: list[float],
    berth_side_sign: float = 1.0,
) -> PlacedNode:
    """Places a `orb3_capital_drydock_cradle_110m` (clears ALL 7 sub-capital V7 ships incl. foundry_v7!)
    plus an unobstructed exterior Capital Mooring Berth clearing the 156.8m `bastion_v7` carrier!"""
    cradle = sb.place(
        cradle_id,
        "orb3_capital_drydock_cradle_110m",
        center_pos,
        rot_deg=(yaw_deg, 0.0, 0.0),
        scale=scale,
        layer="exterior_structural",
        parent_node_id=parent_id,
        attached_socket="hangar_bay",
        tag=f"capital_drydock_{bay_label}",
    )
    # Interior open bay of orb3_capital_drydock_cradle_110m is 38m W x 28m H x 110m L at scale 1.0
    bay_w = round(38.0 * scale, 1)
    bay_h = round(28.0 * scale, 1)
    bay_l = round(108.0 * scale, 1)
    out_dx, out_dy, _ = _rotate_point_xyz(0.0, 1.0, 0.0, yaw_deg, 0.0, 0.0)
    sb.add_pad(
        name=bay_label,
        centre=center_pos,
        yaw_deg=yaw_deg + 90.0,
        size_m=bay_w,
        clear_height_m=bay_h,
        bay_class="heavy_drydock_or_freight_deck",
        support_node_ids=[cradle.node_id],
        approach_dir=(out_dx, out_dy, 0.0),
        envelope_lwh=(bay_l, bay_w, bay_h),
        is_enclosed_cradle=True,
    )
    # Drydock bay floodlights & portal nav beacons
    for end_s in (-46.0 * scale, 0.0, 46.0 * scale):
        lx, ly, _ = _rotate_point_xyz(0.0, end_s, 11.0 * scale, yaw_deg, 0.0, 0.0)
        sb.add_light("hangar_flood", (center_pos[0] + lx, center_pos[1] + ly, center_pos[2] + 11.0 * scale), [0.95, 0.97, 1.0], 210000.0, 48.0)

    # Exterior Capital Carrier Mooring Berth (180m L x 96m W x 60m H) parallel to drydock flank,
    # offset completely clear of cradle hull (+92m lateral offset along rotated X)
    bx, by, _ = _rotate_point_xyz(berth_side_sign * 92.0, 16.0, 0.0, yaw_deg, 0.0, 0.0)
    berth_c = (center_pos[0] + bx, center_pos[1] + by, center_pos[2] - 24.0)
    sb.add_pad(
        name=berth_label,
        centre=berth_c,
        yaw_deg=yaw_deg + 90.0,
        size_m=96.0,
        clear_height_m=180.0,
        bay_class="capital_mooring_berth",
        support_node_ids=[cradle.node_id],
        approach_dir=(out_dx, out_dy, 0.0),
        envelope_lwh=(180.0, 96.0, 60.0),
        is_enclosed_cradle=False,
    )
    sb.add_light("capital_mooring_guide", (berth_c[0], berth_c[1], berth_c[2] + 8.0), accent_rgb, 240000.0, 68.0)
    return cradle


def _compose_trade_transit_exterior(sb: StationBuilder) -> None:
    spec = sb.spec
    cls = STATION_CLASS_SPECS["trade_transit"]
    accent = cls["exterior_accent_rgb"]
    strobe = cls["strobe_rgb"]
    ring_arcs = int(spec["ring_arcs"])
    n_wings = int(spec["radiator_wings"])

    # 1. Central 120m Axial Command Monolith Core
    core = sb.place("core_hub", "orb3_axial_command_core_120m", (0.0, 0.0, 0.0), layer="exterior_structural", tag="axial_core")

    # 2. Dorsal 90m Deep-Space Comms Needle + Ventral 64m Fusion Reactor Bulb
    spire = sb.place("dorsal_comms_needle", "orb3_comms_sensor_needle_90m", (0.0, 0.0, 59.5), parent_node_id=core.node_id, attached_socket="dorsal_tower", tag="dorsal_comms")
    sb.place("ventral_fusion_reactor", "orb3_fusion_reactor_bulb_64m", (0.0, 0.0, -59.5), parent_node_id=core.node_id, attached_socket="ventral_keel", tag="ventral_reactor")
    sb.add_light("nav_strobe", (0.0, 0.0, spire.world_max[2] + 1.5), strobe, 180000.0, 55.0)
    sb.add_light("reactor_glow", (0.0, 0.0, -92.0), [0.20, 0.82, 1.0], 190000.0, 55.0)

    # 3. Four Cardinal 140m Radial Transit Spokes bolted at R=51.5m (scale 1.015 reaches R=193.6m into ring!)
    spoke_specs = [
        ("spoke_starboard", "starboard_arm", (51.5, 0.0, 0.0), 0.0),
        ("spoke_fore",      "spine_fore",    (0.0, 51.5, 0.0), 90.0),
        ("spoke_port",      "port_arm",      (-51.5, 0.0, 0.0), 180.0),
        ("spoke_aft",       "spine_aft",     (0.0, -51.5, 0.0), 270.0),
    ]
    spokes: dict[str, PlacedNode] = {}
    for sid, sock, pos, yaw in spoke_specs:
        spokes[sock] = sb.place(sid, "orb3_radial_spoke_truss_140m", pos, rot_deg=(yaw, 0.0, 0.0), scale=1.015, parent_node_id=core.node_id, attached_socket=sock, tag="radial_spoke")

    # 4. Centrifuge 440m Habitat Ring Arcs (4x90deg full wheel OR 2x90deg split crescent!)
    ring_angles = [0.0, 90.0, 180.0, 270.0] if ring_arcs >= 4 else [0.0, 180.0]
    ring_parents = {0.0: "spoke_starboard", 90.0: "spoke_fore", 180.0: "spoke_port", 270.0: "spoke_aft"}
    ring_nodes: list[PlacedNode] = []
    for idx, ang in enumerate(ring_angles):
        rn = sb.place(
            f"hab_ring_arc_{idx}",
            "orb3_habitat_ring_arc_90deg",
            (0.0, 0.0, 0.0),
            rot_deg=(ang, 0.0, 0.0),
            parent_node_id=ring_parents[ang],
            attached_socket="concourse_node",
            tag="habitat_ring",
        )
        ring_nodes.append(rn)
        mid_rad = math.radians(ang + 45.0)
        sb.add_light("ring_nav_beacon", (math.cos(mid_rad) * 222.0, math.sin(mid_rad) * 222.0, 13.0), accent, 140000.0, 48.0)
        # Tangential ring-rim sensor & propellant blister pod bolted cleanly on each arc's 45-deg midpoint!
        sb.place(
            f"ring_rim_blister_{idx}",
            "orb3_fuel_depot_pod_48m",
            (math.cos(mid_rad) * 218.0, math.sin(mid_rad) * 218.0, -2.0),
            rot_deg=(ang + 135.0, 0.0, 0.0),
            scale=0.78,
            parent_node_id=rn.node_id,
            attached_socket="industrial_pod",
            tag="ring_rim_blister",
        )

    # 5. Sweeping Dorsal & Ventral Solar-Thermal Radiator Wings (Z=+46m & Z=-42m, scaled 1.16 so sails clear & frame the ring!)
    wing_angles = [45.0, 135.0, 225.0, 315.0][:n_wings]
    for idx, ang in enumerate(wing_angles):
        z_mount = 46.0 if idx % 2 == 0 else -42.0
        pitch_deg = -7.0 if idx % 2 == 0 else 7.0
        rad = math.radians(ang)
        sb.place(
            f"thermal_wing_{idx}",
            "orb3_solar_thermal_wing_140m",
            (math.cos(rad) * 22.0, math.sin(rad) * 22.0, z_mount),
            rot_deg=(ang, pitch_deg, 0.0),
            scale=1.16,
            parent_node_id=core.node_id,
            attached_socket="radiator_wing",
            tag="solar_thermal_wing",
        )
        sb.add_light("nav_strobe", (math.cos(rad) * 182.0, math.sin(rad) * 182.0, z_mount + (18.0 if idx % 2 == 0 else -18.0)), strobe, 110000.0, 40.0)

    # 6. Fore Capital Drydock Cradle (+Y outer tip of spoke_fore) + Parallel Capital Carrier Mooring Berth!
    # Connect a pressurized docking neck (fuel_depot_pod rotated along Y) at Y=214m, then cradle centered at Y=296m!
    fore_neck = sb.place(
        "fore_drydock_neck",
        "orb3_fuel_depot_pod_48m",
        (0.0, 214.0, 0.0),
        rot_deg=(90.0, 0.0, 0.0),
        scale=1.0,
        parent_node_id=spokes["spine_fore"].node_id,
        attached_socket="industrial_pod",
        tag="propellant_neck",
    )
    sb.place(
        "drydock_flood_mast_e", "mc3_deck_gantry_flood_mast", (14.0, 228.0, 8.0),
        rot_deg=(0.0, 0.0, 0.0), scale=0.85, parent_node_id=fore_neck.node_id,
        attached_socket="industrial_pod", tag="drydock_flood_mast",
    )
    sb.place(
        "drydock_flood_mast_w", "mc3_deck_gantry_flood_mast", (-14.0, 228.0, 8.0),
        rot_deg=(180.0, 0.0, 0.0), scale=0.85, parent_node_id=fore_neck.node_id,
        attached_socket="industrial_pod", tag="drydock_flood_mast",
    )
    _attach_drydock_and_capital_berth(
        sb,
        cradle_id="fore_capital_drydock",
        parent_id=fore_neck.node_id,
        center_pos=(0.0, 296.0, 0.0),
        yaw_deg=0.0,
        scale=1.12,
        bay_label="DRYDOCK BAY 01",
        berth_label="CAPITAL BERTH ALPHA",
        accent_rgb=accent,
        berth_side_sign=1.0,
    )

    # Optional second Aft Drydock on flagship/high-wealth variants (helion_crown_concourse)
    if spec["extra_docking_arms"] >= 3:
        aft_neck = sb.place(
            "aft_drydock_neck",
            "orb3_fuel_depot_pod_48m",
            (0.0, -214.0, 0.0),
            rot_deg=(90.0, 0.0, 0.0),
            scale=1.0,
            parent_node_id=spokes["spine_aft"].node_id,
            attached_socket="industrial_pod",
            tag="propellant_neck",
        )
        _attach_drydock_and_capital_berth(
            sb,
            cradle_id="aft_capital_drydock",
            parent_id=aft_neck.node_id,
            center_pos=(0.0, -296.0, 0.0),
            yaw_deg=180.0,
            scale=1.08,
            bay_label="DRYDOCK BAY 02",
            berth_label="CAPITAL BERTH BETA",
            accent_rgb=accent,
            berth_side_sign=-1.0,
        )
    else:
        # Aft cantilever passenger docking pier with glowing laser approach guidance!
        aft_parent = "hab_ring_arc_2" if ring_arcs >= 4 else spokes["spine_aft"].node_id
        _attach_cantilever_docking_arm(
            sb, "dock_arm_aft", aft_parent,
            root_pos=(0.0, -190.0 if ring_arcs < 4 else -218.0, 0.0),
            yaw_deg=180.0, scale=1.25, pad_label="PAD 01 SOUTH", accent_rgb=accent, add_laser=True,
        )

    # 7. Port & Starboard Cantilever Docking Piers projecting outward from outer rim (zero interference!)
    pier_r = 218.0 if ring_arcs >= 4 else 190.0
    stbd_parent = "hab_ring_arc_0" if ring_arcs >= 4 else spokes["starboard_arm"].node_id
    port_parent = "hab_ring_arc_2" if ring_arcs >= 4 else spokes["port_arm"].node_id
    _attach_cantilever_docking_arm(
        sb, "dock_arm_starboard", stbd_parent,
        root_pos=(pier_r, 0.0, 0.0), yaw_deg=-90.0, scale=1.28,
        pad_label="PAD 02 EAST", accent_rgb=accent, add_laser=True,
    )
    _attach_cantilever_docking_arm(
        sb, "dock_arm_port", port_parent,
        root_pos=(-pier_r, 0.0, 0.0), yaw_deg=90.0, scale=1.28,
        pad_label="PAD 03 WEST", accent_rgb=accent, add_laser=True,
    )

    # 8. Mid-Spoke Pressurized Capacitor & Coolant Manifolds bolted cleanly onto all 4 cardinal spokes!
    for sp_name, sp_sock, sp_pos, sp_yaw in (
        ("spoke_aux_e", "starboard_arm", (122.0, 0.0, 5.2), 0.0),
        ("spoke_aux_w", "port_arm",      (-122.0, 0.0, 5.2), 180.0),
        ("spoke_aux_n", "spine_fore",    (0.0, 122.0, 5.2), 90.0),
        ("spoke_aux_s", "spine_aft",     (0.0, -122.0, 5.2), 270.0),
    ):
        sb.place(
            sp_name, "mc3_fuel_coolant_farm_16m", sp_pos,
            rot_deg=(sp_yaw, 0.0, 0.0), scale=0.82,
            parent_node_id=spokes[sp_sock].node_id, attached_socket="industrial_pod", tag="coolant_farm",
        )


def _compose_orbital_mining_exterior(sb: StationBuilder) -> None:
    spec = sb.spec
    cls = STATION_CLASS_SPECS["orbital_mining"]
    accent = cls["exterior_accent_rgb"]
    strobe = cls["strobe_rgb"]
    is_compact = (spec["station_id"] == "brannoch_slag_anchor")

    # 1. Primary Structural Spine Core
    core = sb.place("core_hub", "orb3_axial_command_core_120m", (0.0, 0.0, 0.0), tag="mining_core")

    # 2. Dorsal Ventilation / Dust Exhaust Stack + Optionally Compact Frontier Relay Sub-Core
    if is_compact:
        dorsal = sb.place_flush("dorsal_relay_core", "orb3_frontier_relay_core_52m", core.node_id, "dorsal_tower", "+Z", overlap_m=4.0, scale=0.88, tag="frontier_relay_crown")
    else:
        dorsal = sb.place_flush("dorsal_exhaust_stack", "mn3_ventilation_exhaust_stack_40m", core.node_id, "dorsal_tower", "+Z", overlap_m=4.0, scale=1.22, tag="vent_exhaust_stack")
    sb.add_light("nav_strobe", (0.0, 0.0, dorsal.world_max[2] + 2.0), strobe, 175000.0, 52.0)

    # Ventral Reactor Bulb
    sb.place("ventral_fusion_reactor", "orb3_fusion_reactor_bulb_64m", (0.0, 0.0, -59.5), parent_node_id=core.node_id, attached_socket="ventral_keel", tag="mining_reactor")

    # 3. Starboard Double-Chord Heavy Asteroid-Anchor Truss Boom (+X) + 52m Ore Crusher + 64m Skip Hoist!
    # Twin parallel upper/lower trusses box-brace the bore bridge so ZERO legs dangle in empty space!
    stbd_spoke = sb.place("spoke_starboard", "orb3_radial_spoke_truss_140m", (51.0, 0.0, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.85, parent_node_id=core.node_id, attached_socket="starboard_arm", tag="anchor_spine")
    stbd_lower = sb.place("spoke_starboard_lower", "orb3_radial_spoke_truss_140m", (30.0, 0.0, -34.0), rot_deg=(0.0, 0.0, 0.0), scale=1.28, parent_node_id=core.node_id, attached_socket="starboard_arm", tag="anchor_lower_chord")
    bore_boom = sb.place_flush(
        "asteroid_anchor_boom_e", "mn3_excavator_bore_bridge_84m", stbd_spoke.node_id,
        "industrial_pod", "+X", overlap_m=6.0, offset_xyz=(0.0, 0.0, 12.0), scale=1.0, tag="asteroid_anchor_truss",
    )
    # Armored ventral propellant & ore-ballast keel encapsulating the bore bridge lower pylons!
    sb.place(
        "anchor_keel_pod_e", "orb3_fuel_depot_pod_48m", (bore_boom.pos[0], 0.0, -38.0),
        rot_deg=(0.0, 0.0, 0.0), scale=1.35, parent_node_id=stbd_lower.node_id,
        attached_socket="industrial_pod", tag="anchor_ballast_keel",
    )
    crusher = sb.place_flush(
        "ore_crusher_monolith", "mn3_ore_crusher_monolith_52m", stbd_spoke.node_id,
        "industrial_pod", "+Z", overlap_m=5.0, offset_xyz=(18.0, 0.0, 0.0), scale=0.98, tag="ore_crusher",
    )
    sb.place_flush(
        "ore_hopper_under_crusher", "rf3_ore_hopper_silo_24m", stbd_spoke.node_id,
        "industrial_pod", "-Z", overlap_m=3.5, offset_xyz=(18.0, 0.0, 0.0), rot_deg=(0.0, 180.0, 0.0), scale=1.08, tag="ventral_ore_hopper",
    )
    sb.place_flush(
        "slag_skip_hoist_e", "mn3_inclined_skip_hoist_64m", bore_boom.node_id,
        "industrial_pod", "+Y", overlap_m=5.0, scale=0.92, tag="slag_chute",
    )
    sb.add_light("ore_crusher_flood", (crusher.pos[0], crusher.pos[1], crusher.world_max[2] + 4.0), accent, 195000.0, 55.0)

    # 4. Port Heavy Mineral Silos, Ore Hoppers, Double-Chord Truss & Industrial Docking Clamp (-X Port)!
    port_spoke = sb.place("spoke_port", "orb3_radial_spoke_truss_140m", (-51.0, 0.0, 0.0), rot_deg=(180.0, 0.0, 0.0), scale=0.88, parent_node_id=core.node_id, attached_socket="port_arm", tag="ore_processing_arm")
    port_lower = sb.place("spoke_port_lower", "orb3_radial_spoke_truss_140m", (-30.0, 0.0, -30.0), rot_deg=(180.0, 0.0, 0.0), scale=1.10, parent_node_id=core.node_id, attached_socket="port_arm", tag="ore_lower_chord")
    silo_bat = sb.place_flush(
        "mineral_silo_battery", "mn3_mineral_silo_battery_28m", port_spoke.node_id,
        "industrial_pod", "+Z", overlap_m=4.5, offset_xyz=(-10.0, 0.0, 0.0), scale=1.08, tag="mineral_silos",
    )
    sb.place_flush(
        "port_exhaust_stack", "mn3_ventilation_exhaust_stack_40m", port_spoke.node_id,
        "industrial_pod", "+Z", overlap_m=4.0, offset_xyz=(34.0, 0.0, 0.0), scale=0.88, tag="secondary_exhaust_stack",
    )
    sb.place_flush(
        "ore_hopper_silo_w", "rf3_ore_hopper_silo_24m", port_spoke.node_id,
        "industrial_pod", "-Z", overlap_m=4.0, offset_xyz=(12.0, 0.0, 0.0), scale=1.05, tag="ore_hopper",
    )
    sb.place(
        "port_ballast_pod", "orb3_fuel_depot_pod_48m", (-156.0, 0.0, -28.0),
        rot_deg=(0.0, 0.0, 0.0), scale=1.18, parent_node_id=port_lower.node_id,
        attached_socket="industrial_pod", tag="port_propellant_keel",
    )
    clamp_portal = sb.place_flush(
        "industrial_dock_clamp", "mn3_mine_portal_tunnel_mouth_24m", port_spoke.node_id,
        "industrial_pod", "-X", overlap_m=5.0, rot_deg=(90.0, 0.0, 0.0), scale=1.08, tag="docking_clamp",
    )
    # Second braced excavator anchor boom on hero; dual inclined skip hoist + extra silo on ironspine_rockhopper_rig
    if spec["spine_extensions"] >= 2:
        w_boom = sb.place_flush(
            "asteroid_anchor_boom_w", "mn3_excavator_bore_bridge_84m", clamp_portal.node_id,
            "industrial_pod", "-Y", overlap_m=6.0, rot_deg=(90.0, 0.0, 0.0), offset_xyz=(0.0, 0.0, 10.0), scale=0.88, tag="secondary_anchor_boom",
        )
        sb.place(
            "anchor_keel_pod_w", "orb3_fuel_depot_pod_48m", (w_boom.pos[0], w_boom.pos[1], -32.0),
            rot_deg=(90.0, 0.0, 0.0), scale=1.22, parent_node_id=w_boom.node_id,
            attached_socket="industrial_pod", tag="secondary_ballast_keel",
        )
    elif spec["station_id"] == "ironspine_rockhopper_rig":
        sb.place_flush(
            "slag_skip_hoist_w", "mn3_inclined_skip_hoist_64m", clamp_portal.node_id,
            "industrial_pod", "-Y", overlap_m=5.0, rot_deg=(180.0, 0.0, 0.0), scale=0.94, tag="secondary_slag_chute",
        )
        sb.place_flush(
            "mineral_silo_extra", "mn3_mineral_silo_battery_28m", silo_bat.node_id,
            "industrial_pod", "+Y", overlap_m=3.5, scale=0.95, tag="extra_mineral_silos",
        )
    sb.add_light("mining_flood_port", (silo_bat.pos[0], silo_bat.pos[1], silo_bat.world_max[2] + 5.0), accent, 175000.0, 50.0)

    # 5. Fore Mining Drydock Bay (+Y) + Parallel Capital Mooring Berth + Floodlight Gantry Masts!
    fore_spoke = sb.place("spoke_fore", "orb3_radial_spoke_truss_140m", (0.0, 51.0, 0.0), rot_deg=(90.0, 0.0, 0.0), scale=0.80, parent_node_id=core.node_id, attached_socket="spine_fore", tag="mining_bay_spine")
    sb.place(
        "mining_flood_mast_e", "mc3_deck_gantry_flood_mast", (11.5, 118.0, 6.0),
        rot_deg=(0.0, 0.0, 0.0), parent_node_id=fore_spoke.node_id, attached_socket="industrial_pod", tag="flood_mast",
    )
    sb.place(
        "mining_flood_mast_w", "mc3_deck_gantry_flood_mast", (-11.5, 118.0, 6.0),
        rot_deg=(180.0, 0.0, 0.0), parent_node_id=fore_spoke.node_id, attached_socket="industrial_pod", tag="flood_mast",
    )
    _attach_drydock_and_capital_berth(
        sb,
        cradle_id="mining_drydock_cradle",
        parent_id=fore_spoke.node_id,
        center_pos=(0.0, 220.0, 0.0),
        yaw_deg=0.0,
        scale=1.10,
        bay_label="MINING BAY 01",
        berth_label="ORE CARRIER BERTH",
        accent_rgb=accent,
        berth_side_sign=-1.0,
    )

    # 6. Aft Mining Cantilever Landing Pad & Quarry Pad (-Y)
    aft_spoke = sb.place("spoke_aft", "orb3_radial_spoke_truss_140m", (0.0, -51.0, 0.0), rot_deg=(270.0, 0.0, 0.0), scale=0.72, parent_node_id=core.node_id, attached_socket="spine_aft", tag="aft_dock_spine")
    _attach_cantilever_docking_arm(
        sb, "mining_dock_arm_aft", aft_spoke.node_id,
        root_pos=(0.0, -149.0, 0.0), yaw_deg=180.0, scale=1.25,
        pad_label="PROSPECTOR PAD 01", accent_rgb=accent, add_laser=True,
    )
    if spec["extra_docking_arms"] >= 1:
        # Side quarry cantilever pad off aft spoke (+X side at Y=-112m) with armored under-keel stabilizer pod!
        q_arm = sb.place("quarry_pad_arm", "orb3_fuel_depot_pod_48m", (30.0, -112.0, -6.0), rot_deg=(0.0, 0.0, 0.0), scale=0.95, parent_node_id=aft_spoke.node_id, attached_socket="industrial_pod", tag="fuel_feed_arm")
        q_pad = sb.place_flush(
            "quarry_cantilever_pad", "mn3_quarry_cantilever_pad_32m", q_arm.node_id,
            "hangar_bay", "+X", overlap_m=0.4, offset_xyz=(0.0, 0.0, 14.0), scale=1.30, tag="quarry_pad",
        )
        pad_top_z = q_pad.world_max[2] - 12.0  # cantilever deck surface elevation (above q_arm top!)
        pad_cx = 0.5 * (q_pad.world_min[0] + q_pad.world_max[0]) + 1.5
        pad_cy = 0.5 * (q_pad.world_min[1] + q_pad.world_max[1])
        sb.place(
            "quarry_pad_underkeel", "orb3_fuel_depot_pod_48m", (pad_cx - 1.5, pad_cy, q_pad.world_min[2] + 8.0),
            rot_deg=(90.0, 0.0, 0.0), scale=0.82, parent_node_id=q_pad.node_id,
            attached_socket="industrial_pod", tag="pad_stabilizer_keel",
        )
        sb.add_pad(
            name="ORE SHUTTLE PAD 02",
            centre=(pad_cx, pad_cy, pad_top_z),
            yaw_deg=0.0,
            size_m=41.0,
            clear_height_m=140.0,
            bay_class="standard_cantilever_pad",
            support_node_ids=[q_pad.node_id, "quarry_pad_underkeel"],
            approach_dir=(1.0, 0.0, 0.2),
            envelope_lwh=(44.0, 36.0, 24.0),
            is_enclosed_cradle=False,
        )
        sb.add_light("hangar_guide", (pad_cx, pad_cy, pad_top_z + 6.0), accent, 145000.0, 42.0)

    # 7. Quad Angled Industrial Radiator Wings (Z=+46m dorsal 45/135 & Z=-50m ventral 225/315 — bold silhouette, clear of all pads!)
    for idx, (ang, zm, pt) in enumerate(((45.0, 46.0, -8.0), (135.0, 46.0, -8.0), (225.0, -50.0, 8.0), (315.0, -50.0, 8.0))):
        rad = math.radians(ang)
        sb.place(
            f"mining_rad_wing_{idx}",
            "orb3_solar_thermal_wing_140m",
            (math.cos(rad) * 20.0, math.sin(rad) * 20.0, zm),
            rot_deg=(ang, pt, 0.0),
            scale=0.95,
            parent_node_id=core.node_id,
            attached_socket="radiator_wing",
            tag="mining_radiator",
        )


def _compose_orbital_refinery_exterior(sb: StationBuilder) -> None:
    spec = sb.spec
    cls = STATION_CLASS_SPECS["orbital_refinery"]
    accent = cls["exterior_accent_rgb"]
    strobe = cls["strobe_rgb"]
    ring_arcs = int(spec["ring_arcs"])

    # 1. Central Axial Refinery Spine Core
    core = sb.place("core_hub", "orb3_axial_command_core_120m", (0.0, 0.0, 0.0), tag="refinery_core")

    # 2. Soaring 150m Pressurized Distillation / Cracker Monolith crowning Dorsal Tower!
    cracker = sb.place_flush(
        "dorsal_cracker_monolith", "rf3_cracker_monolith_150m", core.node_id,
        "dorsal_tower", "+Z", overlap_m=4.0, scale=0.95, tag="distillation_stack",
    )
    sb.add_light("flare_beacon", (0.0, 0.0, cracker.world_max[2] + 3.0), [1.0, 0.28, 0.04], 240000.0, 65.0)

    # 3. Ventral Fusion Reactor Bulb + Flare/Vent Headframe Boom!
    reactor = sb.place("ventral_fusion_reactor", "orb3_fusion_reactor_bulb_64m", (0.0, 0.0, -59.5), parent_node_id=core.node_id, attached_socket="ventral_keel", tag="refinery_reactor")
    sb.place_flush(
        "ventral_flare_boom", "rf3_plasma_bore_headframe_56m", reactor.node_id,
        "ventral_keel", "-Z", overlap_m=5.0, rot_deg=(0.0, 180.0, 0.0), scale=0.92, tag="flare_vent_boom",
    )

    # 4. East Heavy Hazardous Smelter Bastion, Pipe-Bridge Catwalk & Dorsal+Ventral Cryo Farms (+X Starboard)!
    stbd_pipe = sb.place_flush(
        "pipe_bridge_east", "rf3_ore_conveyor_viaduct_48m", core.node_id,
        "starboard_arm", "+X", overlap_m=5.0, scale=1.05, tag="pipe_bridge_catwalk",
    )
    sb.place_flush(
        "east_pipe_flare", "rf3_plasma_bore_headframe_56m", stbd_pipe.node_id,
        "industrial_pod", "+Z", overlap_m=4.0, scale=0.68, tag="pipe_flare_vent",
    )
    smelter = sb.place_flush(
        "smelter_bastion_east", "rf3_smelter_bastion_96m", stbd_pipe.node_id,
        "industrial_pod", "+X", overlap_m=6.0, scale=0.96, tag="hazardous_processing_deck",
    )
    sb.place_flush(
        "east_cryo_spheres", "rf3_cryo_tank_monolith_32m", smelter.node_id,
        "industrial_pod", "+Z", overlap_m=3.5, scale=1.08, tag="cryo_fuel_spheres",
    )
    sb.place_flush(
        "east_ventral_cryo", "rf3_cryo_tank_monolith_32m", smelter.node_id,
        "industrial_pod", "-Z", overlap_m=4.0, rot_deg=(0.0, 180.0, 0.0), scale=1.05, tag="ventral_cryo_spheres",
    )
    if spec["station_id"] == "brannoch_cryo_cracker":
        # Second tall distillation tower atop smelter bastion for unmistakable twin-stack silhouette!
        sb.place_flush(
            "east_secondary_cracker", "rf3_cracker_monolith_150m", smelter.node_id,
            "dorsal_tower", "+Z", overlap_m=5.0, offset_xyz=(24.0, 0.0, 0.0), scale=0.72, tag="secondary_distillation_stack",
        )
    sb.add_light("thermal_smelter_glow", (smelter.pos[0], smelter.pos[1], smelter.world_max[2] + 5.0), accent, 210000.0, 58.0)

    # 5. West Cryo-Fuel Tank Farm & Propellant Depot Chain (-X Port)!
    port_pipe = sb.place_flush(
        "pipe_bridge_west", "rf3_ore_conveyor_viaduct_48m", core.node_id,
        "port_arm", "-X", overlap_m=5.0, rot_deg=(180.0, 0.0, 0.0), scale=1.05, tag="pipe_bridge_catwalk",
    )
    fuel_pod_1 = sb.place_flush(
        "cryo_fuel_pod_w1", "orb3_fuel_depot_pod_48m", port_pipe.node_id,
        "industrial_pod", "-X", overlap_m=4.0, scale=1.05, tag="cryo_depot_pod",
    )
    cryo_farm = sb.place_flush(
        "cryo_tank_monolith_w", "rf3_cryo_tank_monolith_32m", fuel_pod_1.node_id,
        "industrial_pod", "-X", overlap_m=4.0, scale=1.12, tag="cryo_tank_farm",
    )
    sb.place_flush(
        "west_flare_headframe", "rf3_plasma_bore_headframe_56m", cryo_farm.node_id,
        "industrial_pod", "+Z", overlap_m=3.5, scale=0.95, tag="flare_vent_stack",
    )
    sb.place_flush(
        "west_ventral_cryo", "rf3_cryo_tank_monolith_32m", fuel_pod_1.node_id,
        "industrial_pod", "-Z", overlap_m=4.0, rot_deg=(0.0, 180.0, 0.0), scale=0.98, tag="west_ventral_tanks",
    )

    # Twin-spoke structurally braced 90-degree crew shield arc (BOTH 135-deg & 225-deg ends bolted to core!)
    if ring_arcs >= 1:
        hab_spoke_nw = sb.place("spoke_hab_nw", "orb3_radial_spoke_truss_140m", (-36.0, 36.0, 0.0), rot_deg=(135.0, 0.0, 0.0), scale=1.015, parent_node_id=core.node_id, attached_socket="concourse_node", tag="hab_arc_spoke")
        sb.place("spoke_hab_sw", "orb3_radial_spoke_truss_140m", (-36.0, -36.0, 0.0), rot_deg=(225.0, 0.0, 0.0), scale=1.015, parent_node_id=core.node_id, attached_socket="concourse_node", tag="hab_arc_spoke_brace")
        crew_arc = sb.place("refinery_crew_arc_0", "orb3_habitat_ring_arc_90deg", (0.0, 0.0, 0.0), rot_deg=(135.0, 0.0, 0.0), parent_node_id=hab_spoke_nw.node_id, attached_socket="concourse_node", tag="crew_hab_arc")
        sb.place(
            "crew_arc_apex_pod", "orb3_fuel_depot_pod_48m", (-216.0, 0.0, 0.0),
            rot_deg=(90.0, 0.0, 0.0), scale=0.88, parent_node_id=crew_arc.node_id,
            attached_socket="industrial_pod", tag="crew_arc_manifold",
        )
    if spec["station_id"] == "pyre_orbital_distillery":
        # Twin-bastion forge refinery: dorsal smelter deck + secondary east plasma flare headframe!
        sb.place_flush(
            "east_flare_headframe", "rf3_plasma_bore_headframe_56m", smelter.node_id,
            "dorsal_tower", "+Z", overlap_m=4.0, offset_xyz=(26.0, 0.0, 0.0), scale=0.88, tag="east_flare_stack",
        )
        sb.place_flush(
            "west_secondary_smelter", "rf3_smelter_bastion_96m", cryo_farm.node_id,
            "industrial_pod", "-Z", overlap_m=5.0, rot_deg=(180.0, 0.0, 0.0), scale=0.86, tag="west_smelter_deck",
        )

    # 6. Six Glowing Molten-Salt Thermal Radiator Sails (tiered dorsal Z=+46m & ventral Z=-38m!)
    rad_specs = (
        (45.0, 46.0, -8.0, 1.12),
        (135.0, -38.0, 8.0, 1.08),
        (225.0, 46.0, -8.0, 1.12),
        (315.0, -38.0, 8.0, 1.08),
        (135.0, 46.0, -10.0, 0.94),
        (315.0, 46.0, -10.0, 0.94),
    )
    for idx, (ang, z_m, pt, rsc) in enumerate(rad_specs):
        rad = math.radians(ang)
        sb.place(
            f"refinery_rad_wing_{idx}",
            "orb3_solar_thermal_wing_140m",
            (math.cos(rad) * 22.0, math.sin(rad) * 22.0, z_m),
            rot_deg=(ang, pt, 0.0),
            scale=rsc,
            parent_node_id=core.node_id,
            attached_socket="radiator_wing",
            tag="heat_radiator_fin",
        )
        sb.add_light("thermal_radiator_glow", (math.cos(rad) * 118.0, math.sin(rad) * 118.0, z_m), [1.0, 0.24, 0.04], 165000.0, 52.0)

    # 7. Fore Tanker Drydock Cradle (+Y) + Parallel Capital Tanker Mooring Berth!
    fore_spoke = sb.place("spoke_fore", "orb3_radial_spoke_truss_140m", (0.0, 51.0, 0.0), rot_deg=(90.0, 0.0, 0.0), scale=0.85, parent_node_id=core.node_id, attached_socket="spine_fore", tag="tanker_spine")
    _attach_drydock_and_capital_berth(
        sb,
        cradle_id="tanker_drydock_cradle",
        parent_id=fore_spoke.node_id,
        center_pos=(0.0, 224.0, 0.0),
        yaw_deg=0.0,
        scale=1.12,
        bay_label="TANKER DRYDOCK 01",
        berth_label="SUPERTANKER BERTH ALPHA",
        accent_rgb=accent,
        berth_side_sign=1.0,
    )

    # 8. Aft Tanker Docking Arm (-Y) + Secondary Cargo Pad Apron
    aft_spoke = sb.place("spoke_aft", "orb3_radial_spoke_truss_140m", (0.0, -51.0, 0.0), rot_deg=(270.0, 0.0, 0.0), scale=0.78, parent_node_id=core.node_id, attached_socket="spine_aft", tag="aft_tanker_spine")
    _attach_cantilever_docking_arm(
        sb, "tanker_dock_arm_aft", aft_spoke.node_id,
        root_pos=(0.0, -158.0, 0.0), yaw_deg=180.0, scale=1.28,
        pad_label="TANKER ARM 01", accent_rgb=accent, add_laser=True,
    )
    if spec["extra_docking_arms"] >= 2:
        # Second tanker arm bolted flush into East Smelter Bastion outer mid-height (+X)
        smelter_mid_z = 0.5 * (smelter.world_min[2] + smelter.world_max[2])
        _attach_cantilever_docking_arm(
            sb, "tanker_dock_arm_east", smelter.node_id,
            root_pos=(smelter.world_max[0] - 2.0, 0.0, smelter_mid_z), yaw_deg=-90.0, scale=1.24,
            pad_label="TANKER ARM 02", accent_rgb=accent, add_laser=False,
        )


def _compose_orbital_cargo_exterior(sb: StationBuilder) -> None:
    spec = sb.spec
    cls = STATION_CLASS_SPECS["orbital_cargo"]
    accent = cls["exterior_accent_rgb"]
    strobe = cls["strobe_rgb"]
    n_ext = int(spec["spine_extensions"])

    # 1. Central Logistics Core + Freight Dispatch Tower (+Z) + Ventral Fusion Bulb (-Z)
    core = sb.place("core_hub", "orb3_axial_command_core_120m", (0.0, 0.0, 0.0), tag="cargo_core")
    dispatch = sb.place_flush(
        "dorsal_dispatch_tower", "cg1_freight_dispatch_tower_38m", core.node_id,
        "dorsal_tower", "+Z", overlap_m=3.5, scale=1.22, tag="freight_dispatch_tower",
    )
    sb.place("ventral_fusion_reactor", "orb3_fusion_reactor_bulb_64m", (0.0, 0.0, -59.5), parent_node_id=core.node_id, attached_socket="ventral_keel", tag="cargo_reactor")
    sb.add_light("nav_strobe", (0.0, 0.0, dispatch.world_max[2] + 2.0), strobe, 185000.0, 56.0)

    # 2. East & West Intermodal Magrail Viaducts + Container Vaults + Mirrored Cantilever Port Cranes + Customs Arches!
    for side_name, sock, face, sgn, yaw in (
        ("east", "starboard_arm", "+X", 1.0, 0.0),
        ("west", "port_arm", "-X", -1.0, 180.0),
    ):
        magrail = sb.place_flush(
            f"magrail_viaduct_{side_name}", "cg1_intermodal_magrail_viaduct_48m", core.node_id,
            sock, face, overlap_m=5.0, rot_deg=(yaw, 0.0, 0.0), scale=1.15, tag="crane_rail_viaduct",
        )
        vault = sb.place_flush(
            f"container_vault_{side_name}", "cg1_automated_container_vault_44m", magrail.node_id,
            "industrial_pod", face, overlap_m=4.0, offset_xyz=(0.0, 0.0, -6.0), scale=1.08, tag="intermodal_freight_vault",
        )
        # Customs inspection gate straddling the magrail viaduct!
        sb.place_flush(
            f"customs_arch_{side_name}", "cg1_customs_inspection_arch_28m", magrail.node_id,
            "industrial_pod", "+Z", overlap_m=4.5, rot_deg=(90.0, 0.0, 0.0), scale=1.08, tag="customs_inspection_gate",
        )
        # Stacked ISO intermodal freight pod clusters on container vault dorsal roof!
        sb.place_flush(
            f"iso_pods_{side_name}_top", "cg1_iso_freight_pod_cluster_16m", vault.node_id,
            "industrial_pod", "+Z", overlap_m=1.2, offset_xyz=(0.0, 0.0, 0.0), scale=1.22, tag="iso_freight_racks",
        )
        sb.place_flush(
            f"bulk_cryo_bay_{side_name}", "cg1_bulk_cryo_transfer_bay_28m", vault.node_id,
            "industrial_pod", "-Z", overlap_m=3.5, scale=1.08, tag="bulk_cryo_transfer",
        )

        # Wide 76m Freighter Landing Deck bolted flush (overlap=0.0m!) to container vault outer face,
        # aligned cleanly at zero-G mid-deck height, with armored under-deck thruster/propellant ballast keel!
        deck = sb.place_flush(
            f"heavy_cargo_deck_{side_name}", "cg1_unified_heavy_cargo_deck_76m", vault.node_id,
            "hangar_bay", face, overlap_m=0.0, rot_deg=(90.0, 0.0, 0.0), offset_xyz=(0.0, 0.0, -6.0), scale=1.08, tag="wide_freighter_pad",
        )
        deck_cx = 0.5 * (deck.world_min[0] + deck.world_max[0]) + sgn * 1.5
        deck_cy = 0.5 * (deck.world_min[1] + deck.world_max[1])
        deck_top_z = deck.world_max[2] - 2.4  # deck surface datum
        # Under-deck zero-G propellant/thruster ballast pod cleanly encapsulating the 4 structural deck piers!
        deck_keel = sb.place(
            f"cargo_deck_keel_{side_name}", "orb3_fuel_depot_pod_48m",
            (0.5 * (deck.world_min[0] + deck.world_max[0]), deck_cy, deck.world_min[2] + 6.5),
            rot_deg=(90.0, 0.0, 0.0), scale=1.42, parent_node_id=deck.node_id,
            attached_socket="industrial_pod", tag="zero_g_deck_keel",
        )
        # Perfectly mirrored Cantilever Port Gantry Crane on the north (+Y) flank of each vault (boom reaches -Y over vault!)
        crane = sb.place_flush(
            f"port_crane_{side_name}", "cg1_cantilever_port_crane_48m", vault.node_id,
            "industrial_pod", "+Y", overlap_m=5.0, rot_deg=(0.0, 0.0, 0.0), offset_xyz=(0.0, 0.0, -8.0), scale=0.98, tag="container_gantry_arm",
        )
        sb.add_light("crane_flood", (crane.pos[0], crane.pos[1], crane.world_max[2] + 3.0), [0.95, 0.98, 1.0], 185000.0, 52.0)
        if spec["station_id"] == "arden_l4_container_yard":
            # Quad-crane transshipment mega-yard: second mirrored gantry crane on south vault flank!
            crane_s = sb.place_flush(
                f"port_crane_{side_name}_south", "cg1_cantilever_port_crane_48m", vault.node_id,
                "industrial_pod", "-Y", overlap_m=5.0, rot_deg=(180.0, 0.0, 0.0), offset_xyz=(0.0, 0.0, -8.0), scale=0.95, tag="container_gantry_arm_south",
            )
            sb.add_light("crane_flood_south", (crane_s.pos[0], crane_s.pos[1], crane_s.world_max[2] + 3.0), [0.95, 0.98, 1.0], 175000.0, 48.0)

        # Register the 76m x 44m Wide Freighter Landing Pad (clears foundry_v7 66.3x34.6m, halcyon_v7, sovereign_v7, wyvern_v7!)
        sb.add_pad(
            name=f"FREIGHT DECK {side_name.upper()}",
            centre=(deck_cx, deck_cy, deck_top_z),
            yaw_deg=90.0,
            size_m=44.0,
            clear_height_m=160.0,
            bay_class="heavy_drydock_or_freight_deck",
            support_node_ids=[deck.node_id, deck_keel.node_id],
            approach_dir=(sgn, 0.0, 0.25),
            envelope_lwh=(78.0, 42.0, 30.0),
            is_enclosed_cradle=False,
        )
        sb.add_light("freight_pad_flood", (deck_cx, deck_cy, deck_top_z + 8.0), [0.96, 0.98, 1.0], 215000.0, 55.0)

    # 3. Fore Automated Freight Drydock (+Y) + Parallel Capital Freighter Mooring Berth + Straddle Gantry & ISO Racks!
    fore_spoke = sb.place("spoke_fore", "orb3_radial_spoke_truss_140m", (0.0, 51.0, 0.0), rot_deg=(90.0, 0.0, 0.0), scale=0.85, parent_node_id=core.node_id, attached_socket="spine_fore", tag="cargo_fore_spine")
    sb.place_flush(
        "fore_straddle_crane", "rf3_straddle_gantry_crane_42m", fore_spoke.node_id,
        "industrial_pod", "+Z", overlap_m=4.5, offset_xyz=(0.0, -14.0, 0.0), scale=0.96, tag="straddle_gantry_crane",
    )
    sb.place_flush(
        "fore_iso_racks_ventral", "cg1_iso_freight_pod_cluster_16m", fore_spoke.node_id,
        "industrial_pod", "-Z", overlap_m=1.5, offset_xyz=(0.0, 12.0, 0.0), rot_deg=(0.0, 180.0, 0.0), scale=1.25, tag="ventral_iso_racks",
    )
    _attach_drydock_and_capital_berth(
        sb,
        cradle_id="freight_drydock_cradle",
        parent_id=fore_spoke.node_id,
        center_pos=(0.0, 224.0, 0.0),
        yaw_deg=0.0,
        scale=1.15,
        bay_label="FREIGHT DRYDOCK 01",
        berth_label="BULK FREIGHTER BERTH",
        accent_rgb=accent,
        berth_side_sign=1.0,
    )

    # 4. Aft Courier Docking Arm & Extra Intermodal Container Yard (-Y)
    aft_spoke = sb.place("spoke_aft", "orb3_radial_spoke_truss_140m", (0.0, -51.0, 0.0), rot_deg=(270.0, 0.0, 0.0), scale=0.82 if n_ext >= 3 else 0.72, parent_node_id=core.node_id, attached_socket="spine_aft", tag="cargo_aft_spine")
    sb.place_flush(
        "aft_container_stacks", "rf3_container_stack_block_16m", aft_spoke.node_id,
        "industrial_pod", "+Z", overlap_m=2.0, offset_xyz=(0.0, 16.0, 0.0), scale=1.25, tag="container_stacks",
    )
    sb.place_flush(
        "aft_customs_arch", "cg1_customs_inspection_arch_28m", aft_spoke.node_id,
        "industrial_pod", "+Z", overlap_m=4.0, offset_xyz=(0.0, -18.0, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=1.02, tag="aft_customs_gate",
    )
    if n_ext >= 3:
        # Third wide heavy freighter deck bolted flush (overlap=0.0m!) on aft spine + armored under-deck thruster keel!
        aft_deck = sb.place_flush(
            "heavy_cargo_deck_south", "cg1_unified_heavy_cargo_deck_76m", aft_spoke.node_id,
            "hangar_bay", "-Y", overlap_m=0.0, rot_deg=(0.0, 0.0, 0.0), scale=1.08, tag="wide_freighter_pad_south",
        )
        dcx = 0.5 * (aft_deck.world_min[0] + aft_deck.world_max[0])
        dcy = 0.5 * (aft_deck.world_min[1] + aft_deck.world_max[1]) - 1.5
        dtz = aft_deck.world_max[2] - 2.4
        aft_keel = sb.place(
            "cargo_deck_keel_south", "orb3_fuel_depot_pod_48m",
            (dcx, 0.5 * (aft_deck.world_min[1] + aft_deck.world_max[1]), aft_deck.world_min[2] + 6.5),
            rot_deg=(0.0, 0.0, 0.0), scale=1.42, parent_node_id=aft_deck.node_id,
            attached_socket="industrial_pod", tag="zero_g_deck_keel_south",
        )
        sb.add_pad(
            name="FREIGHT DECK SOUTH",
            centre=(dcx, dcy, dtz),
            yaw_deg=0.0,
            size_m=44.0,
            clear_height_m=160.0,
            bay_class="heavy_drydock_or_freight_deck",
            support_node_ids=[aft_deck.node_id, aft_keel.node_id],
            approach_dir=(0.0, -1.0, 0.25),
            envelope_lwh=(78.0, 42.0, 30.0),
            is_enclosed_cradle=False,
        )
        sb.add_light("freight_pad_flood", (dcx, dcy, dtz + 8.0), [0.96, 0.98, 1.0], 215000.0, 55.0)
    else:
        _attach_cantilever_docking_arm(
            sb, "cargo_dock_arm_aft", aft_spoke.node_id,
            root_pos=(0.0, aft_spoke.world_min[1] + 2.0, 0.0), yaw_deg=180.0, scale=1.25,
            pad_label="COURIER PAD SOUTH", accent_rgb=accent, add_laser=True,
        )

    # 5. Quad Elevated Diagonal Solar-Thermal Wings (Z=+46m dorsal & Z=-44m ventral — cleared well above all freight decks!)
    for idx, (ang, zm, pt) in enumerate(((45.0, 46.0, -8.0), (135.0, 46.0, -8.0), (225.0, -44.0, 8.0), (315.0, 46.0, -8.0))):
        rad = math.radians(ang)
        sb.place(
            f"cargo_rad_wing_{idx}",
            "orb3_solar_thermal_wing_140m",
            (math.cos(rad) * 22.0, math.sin(rad) * 22.0, zm),
            rot_deg=(ang, pt, 0.0),
            scale=0.98,
            parent_node_id=core.node_id,
            attached_socket="radiator_wing",
            tag="cargo_radiator",
        )


# ---------------------------------------------------------------------------
# 100% Walkable Pressurized Interior Concourse & Dense Tier-3 MicroKit Dressing
# ---------------------------------------------------------------------------
def _compose_walkable_interior(sb: StationBuilder) -> None:
    """Builds a 100% connected, walkable pressurized interior deck at Z = 0.0m inside the core hub,
    with unobstructed >= 3.2m corridors, >= 2.8m door widths, >= 3.8m ceiling heights, and dense
    alcove-mounted Tier-3 MicroKit dressing!"""
    sclass = sb.spec["station_class"]
    kelvin = int(sb.spec["color_temp_k"])
    int_rgb = kelvin_to_rgb(kelvin)
    accent = STATION_CLASS_SPECS[sclass]["exterior_accent_rgb"]
    corridor_mesh = "oim_corridor_straight_8m" if sclass == "trade_transit" else "oii_industrial_corridor_8m"
    junction_mesh = "oim_corridor_t_junction_8m" if sclass == "trade_transit" else "oii_industrial_junction_8m"

    # Class-specific hero interior room lineup (100% verified Tier-3 interior meshes!)
    if sclass == "trade_transit":
        main_hall_mesh = "orb3_galleria_concourse_interior_36m"
        main_hall_dims = (36.0, 22.0, 14.0)
        north_room = ("hangar_airlock", "oim_hangar_access_airlock_12m", (12.0, 8.2, 4.2), "Docking Concourse Airlock")
        south_room = ("control_room", "cdi3_interior_starport_observation_lounge_24m", (24.0, 22.0, 14.0), "Panoramic Observation & Flight Control Lounge")
        east_room_a = ("cantina_promenade", "cdi_interior_city_cantina_bar_16m", (16.0, 18.0, 9.0), "Orbital Promenade Cantina")
        east_room_b = ("trade_bazaar", "cdi2_interior_covered_market_bazaar_24m", (24.0, 20.0, 12.0), "Free-Trade Concourse Bazaar")
        west_room_a = ("tech_shop", "cdi_interior_tech_market_shop_16m", (16.0, 16.0, 8.0), "Avionics & Outfitter Market")
        west_room_b = ("crew_bunks", "cdi3_interior_walkin_apartment_block_18m", (18.0, 18.0, 10.0), "Transit Hab Quarters & Medbay")
        west_extra = ("medbay_clinic", "cdi_interior_medbay_clinic_16m", (16.0, 18.0, 8.0), "Station Medbay Clinic")
    elif sclass == "orbital_mining":
        main_hall_mesh = "orb3_drydock_engineering_interior_28m"
        main_hall_dims = (28.0, 16.0, 10.0)
        north_room = ("hangar_airlock", "oim_hangar_access_airlock_12m", (12.0, 8.2, 4.2), "Mining Bay EVA Airlock")
        south_room = ("control_room", "mn3_bore_control_overlook_20m", (20.0, 14.0, 7.5), "Bore & Tether Control Overlook")
        east_room_a = ("crew_mess", "cdi_interior_industrial_dive_diner_16m", (16.0, 17.0, 8.0), "Working-Class Crew Mess")
        east_room_b = ("refinery_intake", "rf3_smelter_hall_interior_40m", (25.0, 40.0, 18.0), "Ore-Intake Smelter Hall")
        west_room_a = ("assay_lab", "oii_ore_assay_lab_10m", (10.0, 8.0, 4.2), "Ore Assay & Decon Locker")
        west_room_b = ("crew_bunks", "oim_barracks_bunkroom_12m", (12.0, 8.0, 4.2), "Miners' Bunk Quarters")
        west_extra = ("fabrication_shop", "oii_workshop_and_fabrication_12m", (12.0, 8.0, 4.2), "Drill Rig Maintenance Bay")
    elif sclass == "orbital_refinery":
        main_hall_mesh = "rf3_smelter_hall_interior_40m"
        main_hall_dims = (25.0, 40.0, 18.0)
        north_room = ("hangar_airlock", "oim_hangar_access_airlock_12m", (12.0, 8.2, 4.2), "Tanker Boarding Airlock")
        south_room = ("control_room", "rf3_refinery_control_bridge_20m", (20.0, 14.0, 7.2), "Distillation Control Bridge")
        east_room_a = ("crew_mess", "cdi_interior_industrial_dive_diner_16m", (16.0, 17.0, 8.0), "Refinery Crew Canteen")
        east_room_b = ("engineering_ops", "orb3_drydock_engineering_interior_28m", (28.0, 16.0, 10.0), "Thermal Containment Gallery")
        west_room_a = ("decon_lockers", "oii_miner_locker_and_decon_10m", (10.0, 8.0, 4.2), "Hazmat Decon & Suit Lockers")
        west_room_b = ("crew_bunks", "oim_barracks_bunkroom_12m", (12.0, 8.0, 4.2), "Shift Crew Bunkroom")
        west_extra = ("power_substation", "oii_power_substation_10m", (10.0, 8.0, 4.2), "Cryo-Power Substation")
    else:  # orbital_cargo
        main_hall_mesh = "cg1_sorting_warehouse_interior_44m"
        main_hall_dims = (26.0, 44.0, 16.0)
        north_room = ("hangar_airlock", "oii_cargo_loading_dock_12m", (12.0, 10.0, 4.2), "Freighter Concourse Airlock")
        south_room = ("control_room", "cg1_dispatch_control_interior_20m", (21.0, 14.0, 7.2), "Intermodal Dispatch Control")
        east_room_a = ("customs_lounge", "cdi2_interior_starport_customs_lounge_24m", (24.0, 20.0, 12.0), "Customs & Manifest Inspection Hall")
        east_room_b = ("cantina_promenade", "cdi_interior_city_cantina_bar_16m", (16.0, 18.0, 9.0), "Haulers' Lounge & Cantina")
        west_room_a = ("ship_parts_shop", "cdi2_interior_ship_parts_garage_20m", (20.0, 17.0, 11.0), "Freighter Parts & Repair Garage")
        west_room_b = ("crew_bunks", "oim_barracks_bunkroom_12m", (12.0, 8.0, 4.2), "Dockworkers' Bunkhouse")
        west_extra = ("security_precinct", "cdi3_interior_concord_security_precinct_20m", (20.0, 20.0, 14.0), "Port Customs Security")

    # Deterministic interior room mix variation for non-hero procedural seeds
    if not sb.spec["is_hero"] and (sb.spec["seed"] % 2 == 0):
        if sclass == "trade_transit":
            east_room_b = ("luxury_lobby", "cdi2_interior_luxury_hotel_lobby_20m", (20.0, 21.0, 13.0), "Diplomatic Concourse Lobby")
        elif sclass == "orbital_cargo":
            east_room_b = ("crew_mess", "oim_mess_hall_canteen_12m", (12.0, 8.0, 4.2), "Cargo Crew Canteen")

    mh_w, mh_d, mh_h = main_hall_dims

    def _reg_room(
        rid: str, role: str, mesh_id: str, center: tuple[float, float, float],
        w: float, d: float, h: float, yaw_deg: float, parent_id: str, label: str,
        layer: str = "interior_room",
    ) -> dict[str, Any]:
        sb.place(
            rid, mesh_id, center, rot_deg=(yaw_deg, 0.0, 0.0), scale=1.0,
            layer=layer, parent_node_id=parent_id, attached_socket="concourse_node",
            palette_idx=1, tag=role,
        )
        room = {
            "room_id": rid,
            "role": role,
            "label": label,
            "mesh_id": mesh_id,
            "center": [round(center[0], 2), round(center[1], 2), round(center[2], 2)],
            "walkable_width_m": round(w, 2),
            "walkable_depth_m": round(d, 2),
            "ceiling_height_m": round(h, 2),
            "floor_z_m": round(center[2], 2),
            "yaw_deg": round(yaw_deg, 2),
            "walkable_bounds_xy": [
                round(center[0] - w * 0.5, 2),
                round(center[1] - d * 0.5, 2),
                round(center[0] + w * 0.5, 2),
                round(center[1] + d * 0.5, 2),
            ],
        }
        sb.interior_rooms.append(room)
        sb.add_light(f"interior_{role}", (center[0], center[1], center[2] + min(h - 0.8, 5.2)), int_rgb, 68000.0, max(w, d) * 0.85, kelvin=kelvin)
        return room

    def _reg_door(from_id: str, to_id: str, pos: tuple[float, float, float], axis: str, width_m: float = 3.2, height_m: float = 3.2) -> None:
        sb.interior_doors.append({
            "from_room": from_id,
            "to_room": to_id,
            "center": [round(pos[0], 2), round(pos[1], 2), round(pos[2], 2)],
            "axis": axis,
            "width_m": round(width_m, 2),
            "height_m": round(height_m, 2),
        })

    # 1. Central Pressurized Concourse Hall at (0, 0, 0)
    hall = _reg_room("int_concourse_main", "concourse", main_hall_mesh, (0.0, 0.0, 0.0), mh_w, mh_d, mh_h, 0.0, "core_hub", f"{sb.spec['title']} Main Concourse")

    # 2. North Corridor (+Y) -> Hangar Access Airlock
    ny_corr = mh_d * 0.5 + 4.0
    _reg_room("int_corr_north", "corridor", corridor_mesh, (0.0, ny_corr, 0.0), 4.0, 8.0, 4.0, 90.0, "int_concourse_main", "North Docking Corridor", layer="interior_corridor")
    _reg_door("int_concourse_main", "int_corr_north", (0.0, mh_d * 0.5, 0.0), "Y", width_m=3.6, height_m=3.4)

    n_role, n_mesh, (nw, nd, nh), n_lbl = north_room
    ny_room = ny_corr + 4.0 + nd * 0.5
    _reg_room("int_hangar_airlock", n_role, n_mesh, (0.0, ny_room, 0.0), nw, nd, nh, 0.0, "int_corr_north", n_lbl)
    _reg_door("int_corr_north", "int_hangar_airlock", (0.0, ny_corr + 4.0, 0.0), "Y", width_m=3.4, height_m=3.2)

    # 3. South Corridor (-Y) -> Control / Observation Bridge
    sy_corr = -(mh_d * 0.5 + 4.0)
    _reg_room("int_corr_south", "corridor", corridor_mesh, (0.0, sy_corr, 0.0), 4.0, 8.0, 4.0, 90.0, "int_concourse_main", "South Ops Corridor", layer="interior_corridor")
    _reg_door("int_concourse_main", "int_corr_south", (0.0, -mh_d * 0.5, 0.0), "Y", width_m=3.6, height_m=3.4)

    s_role, s_mesh, (sw, sd, sh), s_lbl = south_room
    sy_room = sy_corr - 4.0 - sd * 0.5
    _reg_room("int_control_room", s_role, s_mesh, (0.0, sy_room, 0.0), sw, sd, sh, 180.0, "int_corr_south", s_lbl)
    _reg_door("int_corr_south", "int_control_room", (0.0, sy_corr - 4.0, 0.0), "Y", width_m=3.4, height_m=3.2)

    # 4. East Junction (+X) -> Social / Cantina / Customs + Bazaar / Smelter Wing
    ex_junc = mh_w * 0.5 + 4.0
    _reg_room("int_junc_east", "corridor", junction_mesh, (ex_junc, 0.0, 0.0), 8.0, 4.0, 4.0, 0.0, "int_concourse_main", "East Promenade Junction", layer="interior_corridor")
    _reg_door("int_concourse_main", "int_junc_east", (mh_w * 0.5, 0.0, 0.0), "X", width_m=3.6, height_m=3.4)

    ea_role, ea_mesh, (eaw, ead, eah), ea_lbl = east_room_a
    ex_a = ex_junc + 4.0 + eaw * 0.5
    _reg_room("int_east_social", ea_role, ea_mesh, (ex_a, 0.0, 0.0), eaw, ead, eah, 0.0, "int_junc_east", ea_lbl)
    _reg_door("int_junc_east", "int_east_social", (ex_junc + 4.0, 0.0, 0.0), "X", width_m=3.4, height_m=3.2)

    eb_role, eb_mesh, (ebw, ebd, ebh), eb_lbl = east_room_b
    ey_b = ead * 0.5 + 4.0 + ebd * 0.5
    _reg_room("int_corr_east_n", "corridor", corridor_mesh, (ex_a, ead * 0.5 + 4.0, 0.0), 4.0, 8.0, 4.0, 90.0, "int_east_social", "East Annex Corridor", layer="interior_corridor")
    _reg_door("int_east_social", "int_corr_east_n", (ex_a, ead * 0.5, 0.0), "Y", width_m=3.2, height_m=3.2)
    _reg_room("int_east_annex", eb_role, eb_mesh, (ex_a, ey_b + 4.0, 0.0), ebw, ebd, ebh, 0.0, "int_corr_east_n", eb_lbl)
    _reg_door("int_corr_east_n", "int_east_annex", (ex_a, ead * 0.5 + 8.0, 0.0), "Y", width_m=3.2, height_m=3.2)

    # 5. West Junction (-X) -> Service Shop + Crew Bunks + Medbay/Workshop Wing
    wx_junc = -(mh_w * 0.5 + 4.0)
    _reg_room("int_junc_west", "corridor", junction_mesh, (wx_junc, 0.0, 0.0), 8.0, 4.0, 4.0, 180.0, "int_concourse_main", "West Services Junction", layer="interior_corridor")
    _reg_door("int_concourse_main", "int_junc_west", (-mh_w * 0.5, 0.0, 0.0), "X", width_m=3.6, height_m=3.4)

    wa_role, wa_mesh, (waw, wad, wah), wa_lbl = west_room_a
    wx_a = wx_junc - 4.0 - waw * 0.5
    _reg_room("int_west_service", wa_role, wa_mesh, (wx_a, 0.0, 0.0), waw, wad, wah, 0.0, "int_junc_west", wa_lbl)
    _reg_door("int_junc_west", "int_west_service", (wx_junc - 4.0, 0.0, 0.0), "X", width_m=3.4, height_m=3.2)

    wb_role, wb_mesh, (wbw, wbd, wbh), wb_lbl = west_room_b
    wy_b = wad * 0.5 + 8.0 + wbd * 0.5
    _reg_room("int_corr_west_n", "corridor", corridor_mesh, (wx_a, wad * 0.5 + 4.0, 0.0), 4.0, 8.0, 4.0, 90.0, "int_west_service", "Crew Quarters Corridor", layer="interior_corridor")
    _reg_door("int_west_service", "int_corr_west_n", (wx_a, wad * 0.5, 0.0), "Y", width_m=3.2, height_m=3.2)
    _reg_room("int_crew_bunks", wb_role, wb_mesh, (wx_a, wy_b, 0.0), wbw, wbd, wbh, 0.0, "int_corr_west_n", wb_lbl)
    _reg_door("int_corr_west_n", "int_crew_bunks", (wx_a, wad * 0.5 + 8.0, 0.0), "Y", width_m=3.2, height_m=3.2)

    we_role, we_mesh, (wew, wed, weh), we_lbl = west_extra
    wy_e = -(wad * 0.5 + 8.0 + wed * 0.5)
    _reg_room("int_corr_west_s", "corridor", corridor_mesh, (wx_a, -(wad * 0.5 + 4.0), 0.0), 4.0, 8.0, 4.0, 90.0, "int_west_service", "West Med/Tech Corridor", layer="interior_corridor")
    _reg_door("int_west_service", "int_corr_west_s", (wx_a, -wad * 0.5, 0.0), "Y", width_m=3.2, height_m=3.2)
    _reg_room("int_west_extra", we_role, we_mesh, (wx_a, wy_e, 0.0), wew, wed, weh, 180.0, "int_corr_west_s", we_lbl)
    _reg_door("int_corr_west_s", "int_west_extra", (wx_a, -(wad * 0.5 + 8.0), 0.0), "Y", width_m=3.2, height_m=3.2)

    # 6. Dense Tier-3 MicroKit Interior & Concourse Dressing!
    # Strictly placed along room side-alcoves (|offset_x| >= 3.2m & |offset_y| >= 3.2m from central cardinal walkways & doorways!)
    prop_pools: dict[str, list[tuple[str, str]]] = {
        "trade_transit": [
            ("mkhs_curved_velvet_lounge_sofa_4m", "concourse_lounge"),
            ("mkhs_marble_brass_coffee_table_2m", "concourse_lounge"),
            ("mkhs_concierge_reception_desk_4m", "concourse_concierge"),
            ("mkhs_upscale_cocktail_bar_4m", "cantina_bar"),
            ("mkhs_brass_wayfinding_monolith_3m", "wayfinding"),
            ("mkhs_botanical_glass_terrarium_3m", "atrium_flora"),
            ("mktr_ticket_holo_kiosk_2m", "transit_kiosk"),
            ("mktr_luggage_security_scanner_3m", "customs_scanner"),
            ("mktr_emergency_comm_pillar_2m", "comm_pillar"),
            ("mktr_transit_route_map_wall_4m", "transit_map"),
            ("mkl_medbay_scanner_bed", "medbay_prop"),
            ("mkl_sleep_bunk_pod_4m", "bunk_prop"),
            ("mkh_eva_suit_locker_bay", "airlock_eva"),
            ("mk_int_tactical_console", "ops_console"),
            ("mk_int_ergo_chair", "ops_chair"),
            ("mk_int_holo_pedestal", "ops_holo"),
        ],
        "orbital_mining": [
            ("mkh_eva_suit_locker_bay", "airlock_eva"),
            ("mkh_welding_bot_arm_pedestal", "workshop_bot"),
            ("mkh_thruster_service_cradle", "mining_service"),
            ("mkh_mobile_power_apu_cart", "apu_cart"),
            ("mkh_armor_workbench_station", "workbench"),
            ("mkf_cantina_bar_module_4m", "mess_bar"),
            ("mkf_padded_booth_table_4m", "mess_booth"),
            ("mkf_strapped_cargo_cluster", "ore_crates"),
            ("mkf_tool_workbench_4m", "tool_bench"),
            ("mkf_cable_reel_and_hoses", "cable_reel"),
            ("mku_tangled_pipe_manifold_4m", "pipe_manifold"),
            ("mku_industrial_air_scrubber_3m", "air_scrubber"),
            ("mku_exposed_breaker_bank_2m", "breaker_bank"),
            ("mkl_sleep_bunk_pod_4m", "crew_bunk"),
            ("mkl_crew_locker_bank_4m", "crew_lockers"),
            ("mk_int_tactical_console", "bore_console"),
        ],
        "orbital_refinery": [
            ("mk_cryo_sphere_cluster", "cryo_prop"),
            ("mk_pipe_bundle_4m", "pipe_prop"),
            ("mk_radiator_fin_bank", "radiator_prop"),
            ("mk_switchgear_box", "switchgear"),
            ("mkl_decon_airlock_arch", "decon_arch"),
            ("mkl_medbay_scanner_bed", "medbay_bed"),
            ("mkl_sleep_bunk_pod_4m", "crew_bunk"),
            ("mkl_hab_galley_kitchenette_4m", "galley"),
            ("mkh_cryo_fuel_cart", "fuel_cart"),
            ("mkh_eva_suit_locker_bay", "eva_locker"),
            ("mku_industrial_air_scrubber_3m", "scrubber"),
            ("mku_salvaged_generator_skid_3m", "generator_skid"),
            ("mku_noodle_bar_counter_4m", "canteen_counter"),
            ("mku_grimy_vending_kiosk_2m", "vending"),
            ("mk_int_tactical_console", "refinery_console"),
            ("mk_int_ergo_chair", "refinery_chair"),
        ],
        "orbital_cargo": [
            ("mktr_luggage_security_scanner_3m", "customs_scanner"),
            ("mktr_ticket_holo_kiosk_2m", "manifest_kiosk"),
            ("mktr_transit_route_map_wall_4m", "route_board"),
            ("mktr_emergency_comm_pillar_2m", "comm_pillar"),
            ("mkh_cryo_fuel_cart", "fuel_cart"),
            ("mkh_mobile_boarding_gantry", "boarding_gantry"),
            ("mkh_mobile_power_apu_cart", "apu_cart"),
            ("mkh_eva_suit_locker_bay", "eva_locker"),
            ("mkf_strapped_cargo_cluster", "cargo_crates"),
            ("mkf_cantina_bar_module_4m", "haulers_bar"),
            ("mkf_padded_booth_table_4m", "haulers_booth"),
            ("mk_gantry_trolley_hoist", "cargo_hoist"),
            ("mkvm_dock_shore_power_pedestal_2m", "shore_power"),
            ("mkl_sleep_bunk_pod_4m", "dockworker_bunk"),
            ("mk_int_tactical_console", "dispatch_console"),
            ("mk_int_wall_cabinet", "manifest_cabinet"),
        ],
    }

    def _prop_clears_doors_and_spine(
        pid: str, px: float, py: float, pz: float, pyaw: float, pscale: float, room: dict[str, Any],
    ) -> bool:
        p_meta = sb.catalog[pid]
        pmin, pmax = compute_world_aabb(p_meta["bmin"], p_meta["bmax"], (px, py, pz), (pyaw, 0.0, 0.0), pscale)
        # Must not intersect any doorway's 2.4m x 2.4m clearance box
        for d in sb.interior_doors:
            dcx, dcy = d["center"][0], d["center"][1]
            if min(pmax[0], dcx + 1.35) > max(pmin[0], dcx - 1.35) and min(pmax[1], dcy + 1.35) > max(pmin[1], dcy - 1.35):
                return False
        # Must not block center spine intersection of its room
        rcx, rcy = room["center"][0], room["center"][1]
        if (pmin[0] < rcx + 1.3 and pmax[0] > rcx - 1.3) and (pmin[1] < rcy + 1.3 and pmax[1] > rcy - 1.3):
            return False
        return True

    pool = prop_pools[sclass]
    compact_fallback = "mk_int_ergo_chair"
    prop_counter = 0
    # Place rich promenade islands & side-alcove stations inside int_concourse_main (16 props!)
    # plus 2-4 side-alcove props inside every connected wing room!
    for room in sb.interior_rooms:
        if room["role"] == "corridor":
            continue
        rcx, rcy, rcz = room["center"]
        rw, rd = room["walkable_width_m"], room["walkable_depth_m"]
        # Pick corner alcoves safely inset from walls AND strictly outside central walkways & doorways!
        ox = max(2.8, rw * 0.5 - 2.6)
        oy = max(2.8, rd * 0.5 - 2.6)
        if room["room_id"] == "int_concourse_main":
            # Dense Star Citizen concourse promenade layout: 4 corner stations + 12 side-aisle & mid-flank islands!
            # All strictly clear of central 3.6m N-S & E-W cardinal walkways and every doorway!
            ix = max(3.6, min(rw * 0.24, rw * 0.5 - 4.4))
            iy = max(3.6, min(rd * 0.22, rd * 0.5 - 4.4))
            mx = max(4.2, rw * 0.38)
            my = max(4.2, rd * 0.36)
            alcoves = [
                # 4 outer corner hero stations
                (rcx + ox, rcy + oy, 225.0),
                (rcx - ox, rcy + oy, 315.0),
                (rcx + ox, rcy - oy, 135.0),
                (rcx - ox, rcy - oy, 45.0),
                # 4 inner promenade seating / kiosk / terminal islands framing the central boulevard!
                (rcx + ix, rcy + iy, 225.0),
                (rcx - ix, rcy + iy, 315.0),
                (rcx + ix, rcy - iy, 135.0),
                (rcx - ix, rcy - iy, 45.0),
                # 4 north/south flank alcoves (flanking the central N-S doorway cleanly at ±mx!)
                (rcx + mx, rcy + oy * 0.72, 180.0),
                (rcx - mx, rcy + oy * 0.72, 180.0),
                (rcx + mx, rcy - oy * 0.72, 0.0),
                (rcx - mx, rcy - oy * 0.72, 0.0),
                # 4 east/west flank alcoves (flanking the central E-W doorway cleanly at ±my!)
                (rcx + ox * 0.76, rcy + my, 270.0),
                (rcx + ox * 0.76, rcy - my, 270.0),
                (rcx - ox * 0.76, rcy + my, 90.0),
                (rcx - ox * 0.76, rcy - my, 90.0),
            ]
        elif rw < 11.0 or rd < 9.0:
            alcoves = [
                (rcx - rw * 0.34, rcy + rd * 0.34, 315.0),
                (rcx - rw * 0.34, rcy - rd * 0.34, 45.0),
            ]
        else:
            alcoves = [
                (rcx + ox, rcy + oy, 225.0),
                (rcx - ox, rcy + oy, 315.0),
                (rcx + ox, rcy - oy, 135.0),
                (rcx - ox, rcy - oy, 45.0),
            ]
        for ax, ay, ayaw in alcoves:
            chosen_pid, chosen_tag, chosen_scale = compact_fallback, "alcove_seat", 0.9
            for step in range(len(pool)):
                cand_pid, cand_tag = pool[(prop_counter + step) % len(pool)]
                p_meta = sb.catalog[cand_pid]
                max_xy = max(p_meta["size_m"][0], p_meta["size_m"][1])
                cand_scale = 0.85 if max_xy > 3.2 else 1.0
                if _prop_clears_doors_and_spine(cand_pid, ax, ay, rcz, ayaw, cand_scale, room):
                    chosen_pid, chosen_tag, chosen_scale = cand_pid, cand_tag, cand_scale
                    break
            sb.place(
                f"int_prop_{prop_counter:03d}_{chosen_pid}",
                chosen_pid,
                (ax, ay, rcz),
                rot_deg=(ayaw, 0.0, 0.0),
                scale=chosen_scale,
                layer="interior_prop",
                parent_node_id=room["room_id"],
                attached_socket="concourse_node",
                palette_idx=1,
                tag=chosen_tag,
            )
            prop_counter += 1

    # Add crisp accent lighting along concourse promenade, corridor junctions & airlock entry
    sb.add_light("interior_airlock_accent", (0.0, ny_room, 3.4), accent, 52000.0, 16.0)
    sb.add_light("interior_concourse_hero", (0.0, 0.0, min(mh_h - 1.2, 8.5)), int_rgb, 115000.0, 32.0, kelvin=kelvin)
    for sx, sy in ((-0.26, -0.22), (0.26, -0.22), (-0.26, 0.22), (0.26, 0.22)):
        sb.add_light("interior_promenade_accent", (mh_w * sx, mh_d * sy, min(mh_h - 1.5, 5.2)), accent, 42000.0, 18.0)

    # 7. Walkable Patrol Paths, NPC Spots & Player Spawn Points (100% on unobstructed interior spine!)
    sb.walk_paths.append({
        "name": "north_south_concourse_spine",
        "closed": False,
        "points": [
            [0.0, round(ny_room, 2), 0.0],
            [0.0, round(ny_corr, 2), 0.0],
            [0.0, 0.0, 0.0],
            [0.0, round(sy_corr, 2), 0.0],
            [0.0, round(sy_room, 2), 0.0],
        ],
    })
    sb.walk_paths.append({
        "name": "east_west_promenade_loop",
        "closed": False,
        "points": [
            [round(wx_a, 2), round(wy_b, 2), 0.0],
            [round(wx_a, 2), 0.0, 0.0],
            [round(wx_junc, 2), 0.0, 0.0],
            [0.0, 0.0, 0.0],
            [round(ex_junc, 2), 0.0, 0.0],
            [round(ex_a, 2), 0.0, 0.0],
            [round(ex_a, 2), round(ey_b + 4.0, 2), 0.0],
        ],
    })

    sb.add_npc_spot("dock_master", "stand", (1.6, ny_room - 1.2, 0.0), 180.0, "airlock docking controller")
    sb.add_npc_spot("concourse_officer", "stand", (0.0, 2.2, 0.0), 180.0, "central concourse welcome desk")
    sb.add_npc_spot("flight_controller", "sit", (0.0, sy_room + 1.5, 0.0), 0.0, "control room flight ops")
    sb.add_npc_spot("bartender_or_cook", "stand", (ex_a + 1.5, 1.5, 0.0), 225.0, "cantina or crew mess attendant")
    sb.add_npc_spot("quartermaster", "stand", (wx_a - 1.5, 1.2, 0.0), 315.0, "service shop & gear clerk")
    sb.add_npc_spot("crew_engineer", "stand", (wx_a, wy_e + 1.5, 0.0), 0.0, "engineering & medbay specialist")

    sb.player_spots["arrivals"] = {"point": [0.0, round(ny_room - 1.0, 2), 0.0], "facing": [0.0, -1.0, 0.0]}
    sb.player_spots["concourse"] = {"point": [0.0, 0.0, 0.0], "facing": [0.0, -1.0, 0.0]}
    sb.player_spots["control_room"] = {"point": [0.0, round(sy_room + 2.0, 2), 0.0], "facing": [0.0, -1.0, 0.0]}
    sb.player_spots["social_hub"] = {"point": [round(ex_a, 2), 0.0, 0.0], "facing": [1.0, 0.0, 0.0]}
    sb.player_spots["crew_quarters"] = {"point": [round(wx_a, 2), round(wy_b - 1.5, 2), 0.0], "facing": [0.0, 1.0, 0.0]}


# ---------------------------------------------------------------------------
# Master Station Composer (Turns a Spec + Seed into a Full UE 5.8 Manifest)
# ---------------------------------------------------------------------------
def compose_orbital_station(
    spec: dict[str, Any],
    catalog: dict[str, dict[str, Any]],
    ships_v7: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    rng = random.Random(int(spec["seed"]))
    sb = StationBuilder(spec=spec, catalog=catalog, rng=rng)
    sclass = spec["station_class"]

    if sclass == "trade_transit":
        _compose_trade_transit_exterior(sb)
    elif sclass == "orbital_mining":
        _compose_orbital_mining_exterior(sb)
    elif sclass == "orbital_refinery":
        _compose_orbital_refinery_exterior(sb)
    elif sclass == "orbital_cargo":
        _compose_orbital_cargo_exterior(sb)
    else:
        raise ValueError(f"Unsupported station_class '{sclass}'")

    _compose_walkable_interior(sb)

    # Deduplicate block palette for `spacegame_modular_site_v2` HISM instancing
    blocks: list[str] = []
    block_part_ids: list[str] = []
    block_idx_map: dict[str, int] = {}
    instances: list[list[float | int]] = []
    structural_nodes: list[dict[str, Any]] = []

    bmin = [1e9, 1e9, 1e9]
    bmax = [-1e9, -1e9, -1e9]
    total_tris = 0
    layer_counts: dict[str, int] = {}
    kit_counts: dict[str, int] = {}

    for node in sb.nodes:
        if node.mesh_id not in block_idx_map:
            block_idx_map[node.mesh_id] = len(blocks)
            blocks.append(node.static_mesh)
            block_part_ids.append(node.mesh_id)
        b_idx = block_idx_map[node.mesh_id]
        instances.append([
            b_idx,
            node.palette_idx,
            node.pos[0],
            node.pos[1],
            node.pos[2],
            node.rot_deg[0],
            node.rot_deg[1],
            node.rot_deg[2],
            node.scale,
        ])
        structural_nodes.append({
            "node_id": node.node_id,
            "mesh_id": node.mesh_id,
            "kit": node.kit,
            "static_mesh": node.static_mesh,
            "layer": node.layer,
            "parent_node_id": node.parent_node_id,
            "attached_socket": node.attached_socket,
            "pos": list(node.pos),
            "rot_deg": list(node.rot_deg),
            "scale": node.scale,
            "world_min": node.world_min,
            "world_max": node.world_max,
            "tag": node.tag,
        })
        for i in range(3):
            bmin[i] = min(bmin[i], node.world_min[i])
            bmax[i] = max(bmax[i], node.world_max[i])
        total_tris += node.tris
        layer_counts[node.layer] = layer_counts.get(node.layer, 0) + 1
        kit_counts[node.kit] = kit_counts.get(node.kit, 0) + 1

    cls_spec = STATION_CLASS_SPECS[sclass]
    span_x = round(bmax[0] - bmin[0], 2)
    span_y = round(bmax[1] - bmin[1], 2)
    span_z = round(bmax[2] - bmin[2], 2)

    # Evaluate which V7 ships each pad/hangar/berth can accommodate
    supported_ships: list[str] = []
    for sid, sinfo in ships_v7.items():
        sl, sw, sh = sinfo["length_m"], sinfo["width_m"], sinfo["height_m"]
        for env in sb.hangar_envelopes:
            el, ew, eh = env["envelope_lwh_m"]
            if (el >= sl + 2.0 and ew >= sw + 2.0 and eh >= sh + 2.0) or (el >= sw + 2.0 and ew >= sl + 2.0 and eh >= sh + 2.0):
                supported_ships.append(sid)
                break

    manifest: dict[str, Any] = {
        "schema": "spacegame_modular_site_v2",
        "orbital_schema_version": "1.0.0",
        "site_id": spec["station_id"],
        "name": spec["station_id"],
        "title": spec["title"],
        "subtitle": spec["subtitle"],
        "station_class": sclass,
        "station_class_label": cls_spec["display_name"],
        "is_hero_variant": bool(spec["is_hero"]),
        "orbit_body": spec["orbit_body"],
        "faction": spec["faction"],
        "wealth": float(spec["wealth"]),
        "seed": int(spec["seed"]),
        "kind": "station",
        "archetype": f"orbital_{sclass}",
        "in_orbit": True,
        "built_from": "modular_v2",
        "auto_support_pylons": False,
        "lighting_profile": {
            "interior_color_temp_k": int(spec["color_temp_k"]),
            "interior_rgb": kelvin_to_rgb(spec["color_temp_k"]),
            "exterior_accent_rgb": cls_spec["exterior_accent_rgb"],
            "nav_strobe_rgb": cls_spec["strobe_rgb"],
        },
        "bounds": {
            "x": [round(bmin[0], 2), round(bmax[0], 2)],
            "y": [round(bmin[1], 2), round(bmax[1], 2)],
            "z": [round(bmin[2], 2), round(bmax[2], 2)],
            "span_x_m": span_x,
            "span_y_m": span_y,
            "span_z_m": span_z,
            "max_r": round(max(abs(bmin[0]), abs(bmax[0]), abs(bmin[1]), abs(bmax[1])), 2),
        },
        "counts": {
            "instances": len(instances),
            "unique_parts": len(blocks),
            "exterior_structural": layer_counts.get("exterior_structural", 0),
            "interior_rooms": len([r for r in sb.interior_rooms if r["role"] != "corridor"]),
            "interior_corridors": len([r for r in sb.interior_rooms if r["role"] == "corridor"]),
            "interior_props": layer_counts.get("interior_prop", 0),
            "pads": len(sb.pads),
            "lights": len(sb.lights),
            "npc_spots": len(sb.npc_spots),
            "walk_paths": len(sb.walk_paths),
            "total_instanced_tris": total_tris,
            "kits_used": dict(sorted(kit_counts.items())),
        },
        "blocks": blocks,
        "block_part_ids": block_part_ids,
        "palette_names": [cls_spec["palette_name"], cls_spec["interior_palette_name"]],
        "palettes": {
            cls_spec["palette_name"]: {"mode": "native_pbr"},
            cls_spec["interior_palette_name"]: {"mode": "native_pbr"},
        },
        "instances": instances,
        "structural_graph": {
            "root_node_id": "core_hub",
            "sockets_used": {k: v for k, v in sb.sockets_used.items() if v},
            "nodes": structural_nodes,
        },
        "interior_graph": {
            "root_room_id": "int_concourse_main",
            "min_corridor_width_m": 3.2,
            "min_door_width_m": min(d["width_m"] for d in sb.interior_doors),
            "min_ceiling_height_m": min(r["ceiling_height_m"] for r in sb.interior_rooms),
            "rooms": sb.interior_rooms,
            "doors": sb.interior_doors,
        },
        "pads": sb.pads,
        "hangar_envelopes": sb.hangar_envelopes,
        "v7_ships_supported": sorted(supported_ships),
        "spots": sb.npc_spots,
        "npc_spots": sb.npc_spots,
        "walks": [wp["points"] for wp in sb.walk_paths],
        "walk_paths": sb.walk_paths,
        "player_spots": sb.player_spots,
        "lamps": sb.lights,
        "lights": sb.lights,
        "approach": {
            "point": [0.0, round(bmax[1] + 220.0, 1), 65.0],
            "facing": [0.0, -1.0, -0.25],
            "at": [0.0, round(bmax[1] + 220.0, 1), 65.0],
            "face": [0.0, -1.0, -0.25],
        },
    }
    return manifest


def generate_all_stations(write_files: bool = True) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Generates all 12 orbital stations (4 hero + 8 procedural) and the master archetype catalog."""
    catalog = load_tier3_catalog()
    ships_v7 = load_v7_ship_envelopes()

    stations_by_id: dict[str, dict[str, Any]] = {}
    station_summaries: list[dict[str, Any]] = []

    if write_files:
        WORLD_DATA_DIR.mkdir(parents=True, exist_ok=True)
        STATIONS_OUT_DIR.mkdir(parents=True, exist_ok=True)

    for spec in STATION_MANIFEST_SPECS:
        st = compose_orbital_station(spec, catalog, ships_v7)
        sid = spec["station_id"]
        stations_by_id[sid] = st

        rel_manifest_path = f"Content/Data/World/Stations/{sid}.json"
        if write_files:
            out_path = STATIONS_OUT_DIR / f"{sid}.json"
            out_path.write_text(json.dumps(st, indent=2) + "\n", encoding="utf-8")

        station_summaries.append({
            "station_id": sid,
            "title": st["title"],
            "station_class": st["station_class"],
            "station_class_label": st["station_class_label"],
            "is_hero_variant": st["is_hero_variant"],
            "orbit_body": st["orbit_body"],
            "faction": st["faction"],
            "seed": st["seed"],
            "wealth": st["wealth"],
            "manifest_path": rel_manifest_path,
            "bounds_span_m": [st["bounds"]["span_x_m"], st["bounds"]["span_y_m"], st["bounds"]["span_z_m"]],
            "counts": st["counts"],
            "lighting_profile": st["lighting_profile"],
            "pads": [{"name": p["name"], "size_m": p["size_m"], "bay_class": p["bay_class"]} for p in st["pads"]],
            "v7_ships_supported": st["v7_ships_supported"],
            "block_part_ids": st["block_part_ids"],
            "sockets_used": sorted(st["structural_graph"]["sockets_used"].keys()),
        })

    master_catalog: dict[str, Any] = {
        "schema_version": "1.0.0",
        "engine_target": "UE 5.8",
        "generator": "Tools/world/generate_orbital_stations.py",
        "description": "Data-driven Modular Component-Based Orbital Station Archetype Catalog composing 4 distinct Star Citizen-level Orbital Station classes (12 generated stations: 4 flagship heroes + 8 procedural seed variants) purely from verified Tier-3 Nanite kits.",
        "pipeline_audit": {
            "legacy_pipeline": [
                "Monolithic baked stations (`Content/Places/station/SM_station.uasset` & `anchorage/SM_anchorage.uasset`) loaded by `ASpaceSite::Build` when `instances` is absent.",
                "Legacy Tier-1 block stations (`Content/Places/world_station_00..03.json`) built from `/Game/Blocks/SM_*` clay primitives.",
                "Blender-only composers (`station_composer.py` using 28 Tier-1 `sc_*` parts; `orbital_v2_composer.py` using 30 `orb_*` parts).",
            ],
            "tier3_upgrade": [
                "Composes stations directly in `spacegame_modular_site_v2` JSON using 100% verified Tier-3 Nanite `/Game/Art/Modular/*` assets from `orbital_v3`, `refinery_v3`, `mine_v3`, `cargo_hub_v1`, `military_v3`, `city_diversity_interiors_kit*`, `outpost_interior_*`, and `micro_kit*`.",
                "Zero Tier-1 `/Game/Blocks/` placeholders; preserves native scanned PBR materials via `native_*` palettes in `ASpaceSite::BuildBlocks`.",
                "Enforces 10 canonical structural connector sockets, 100% physical AABB connectivity, zero hull/hangar clearance collisions, full 8-ship V7 clearance envelopes, and 100% walkable pressurized interiors (`>= 2.4 m` doors, `>= 2.8 m` ceilings).",
            ],
        },
        "connector_sockets": CONNECTOR_SOCKETS,
        "v7_ship_clearance_matrix": ships_v7,
        "station_classes": STATION_CLASS_SPECS,
        "station_count": len(station_summaries),
        "hero_station_count": sum(1 for s in station_summaries if s["is_hero_variant"]),
        "procedural_variant_count": sum(1 for s in station_summaries if not s["is_hero_variant"]),
        "stations": station_summaries,
        "wave2_specialty_blender_components": WAVE2_SPECIALTY_COMPONENTS,
    }

    if write_files:
        CATALOG_OUT_PATH.write_text(json.dumps(master_catalog, indent=2) + "\n", encoding="utf-8")

    return master_catalog, stations_by_id


def main() -> None:
    master, stations = generate_all_stations(write_files=True)
    print(
        f"[generate_orbital_stations] Generated {master['station_count']} orbital stations "
        f"({master['hero_station_count']} heroes + {master['procedural_variant_count']} procedural variants)"
    )
    print(f"  Master catalog: {CATALOG_OUT_PATH}")
    for s in master["stations"]:
        c = s["counts"]
        span = s["bounds_span_m"]
        hero_tag = "HERO" if s["is_hero_variant"] else "PROC"
        print(
            f"  [{hero_tag}] {s['station_id']:28s} | {s['station_class']:16s} | "
            f"{span[0]:5.0f}x{span[1]:5.0f}x{span[2]:5.0f}m | "
            f"inst={c['instances']:3d} uniq={c['unique_parts']:2d} pads={c['pads']} "
            f"rooms={c['interior_rooms']} props={c['interior_props']:2d} lights={c['lights']:2d} | "
            f"v7={len(s['v7_ships_supported'])}/8"
        )


if __name__ == "__main__":
    main()
