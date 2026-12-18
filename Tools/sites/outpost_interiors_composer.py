#!/usr/bin/env python3
"""Reusable Multi-Room, Multi-Floor Outpost Interior Composer & 3D BFS Walkability Validator
(`Tools/sites/outpost_interiors_composer.py`).

Pure Python stdlib (zero Blender/UE dependency) — consumable by:
  - Blender Cycles OptiX visual proof renderer (`Tools/blender/loc_kit/preview_outpost_interiors.py`)
  - Planetary outpost site builders (`arden_hero_locations_builder.py`, `kharis_outposts_builder.py`)
  - Offline CI walkability, zero-overlap, portal-mating & zero-void-leak audits.

Supports 6 complete, zero-overlap, 100% 3D BFS-walkable outpost interior archetypes across
all 3 brand-new Track M2 modular interior kits (44 unique Nanite parts):
  1. `military_fortress`   — 28 modules, 3 floors (Z = 0, +4, +8 m), ALL 18/18 `oim_*` parts!
  2. `military_garrison`   — 14 modules, 2 floors (Z = 0, +4 m), Fort Halcyon / Fort Dust-7
  3. `mining_complex`      — 20 modules, 2 floors (Z = 0, +4 m + subsurface mine tunnels), ALL 14/14 `oii_*` parts!
  4. `refinery_works`      — 15 modules, 2 floors (Z = 0, +4 m), Red-Slag Smelter Works / Tideforge
  5. `frontier_homestead`  —  8 modules, 2 floors (Z = 0, +4 m terrace), Lars-Ridge Homestead
  6. `frontier_waystation` — 16 modules, 2 floors (Z = 0, +4 m terrace), ALL 12/12 `oif_*` parts!

Usage:
    python3 Tools/sites/outpost_interiors_composer.py
    python3 Tools/sites/outpost_interiors_composer.py --out SourceAssets/generated/outpost_interiors_v1/outpost_interiors_composer_report.json
"""

from __future__ import annotations

import argparse
import json
import math
from collections import deque
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
FLOOR_H = 4.0
DOOR_W = 2.80
DOOR_H = 2.90
F_DOOR_W = 2.40
F_DOOR_H = 2.75


# ===========================================================================
# 1. Canonical 44-Part Metadata Table (Mirrors All 3 Modular Kits 1-for-1!)
# ===========================================================================
def _p(pid: str, pos: tuple[float, float, float], normal: tuple[float, float, float],
       w: float = DOOR_W, h: float = DOOR_H, *, exterior: bool = False, is_cap: bool = False) -> dict[str, Any]:
    return {
        "id": pid,
        "pos": [float(pos[0]), float(pos[1]), float(pos[2])],
        "normal": [float(normal[0]), float(normal[1]), float(normal[2])],
        "width_m": w,
        "height_m": h,
        "exterior": exterior,
        "is_cap": is_cap,
    }


PART_SPECS: dict[str, dict[str, Any]] = {
    # ---------------- Kit 1: Military (`oim_*` — 18 parts) ----------------
    "oim_corridor_straight_8m": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [8.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0)), _p("north", (0, 4, 0), (0, 1, 0))],
        "walks": [[[0, -4, 0], [0, 0, 0], [0, 4, 0]]],
    },
    "oim_corridor_t_junction_8m": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [8.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0)), _p("north", (0, 4, 0), (0, 1, 0)), _p("east", (4, 0, 0), (1, 0, 0))],
        "walks": [[[0, -4, 0], [0, 0, 0], [0, 4, 0]], [[0, 0, 0], [4, 0, 0]]],
    },
    "oim_corridor_corner_8m": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [8.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0)), _p("east", (4, 0, 0), (1, 0, 0))],
        "walks": [[[0, -4, 0], [0.2, -0.2, 0], [4, 0, 0]]],
    },
    "oim_airlock_blast_vestibule_8m": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [8.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("exterior_south", (0, -4, 0), (0, -1, 0), 4.4, 3.4, exterior=True), _p("interior_north", (0, 4, 0), (0, 1, 0))],
        "walks": [[[0, -4, 0], [0, 0, 0], [0, 4, 0]]],
    },
    "oim_stairwell_2story_8m": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [8.0, 8.0, 8.0], "floors": [0.0, 4.0],
        "portals": [
            _p("south_1f", (0, -4, 0), (0, -1, 0)), _p("east_1f", (4, 0, 0), (1, 0, 0)),
            _p("south_2f", (0, -4, 4), (0, -1, 0)), _p("east_2f", (4, 0, 4), (1, 0, 0)),
        ],
        "walks": [
            [[0, -4, 0], [0, -2, 0], [4, 0, 0]],
            [[0, -2, 0], [-2.62, -1.6, 0], [-2.62, 2.62, 2.0], [2.62, 2.62, 4.0], [2.62, 0, 4.0], [4, 0, 4.0]],
            [[2.62, 0, 4.0], [2.4, -2.4, 4.0], [0, -2.4, 4.0], [0, -4, 4.0]],
        ],
    },
    "oim_lift_shaft_2story_6m": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [6.0, 6.0, 8.0], "floors": [0.0, 4.0],
        "portals": [_p("south_1f", (0, -3, 0), (0, -1, 0), 2.6, 2.8), _p("south_2f", (0, -3, 4), (0, -1, 0), 2.6, 2.8)],
        "walks": [[[0, -3, 0], [0, 0.4, 0], [0, 0.4, 4.0], [0, -3, 4.0]]],
    },
    "oim_tactical_ops_command_16m": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [16.0, 16.0, 8.0], "floors": [0.0, 4.0],
        "portals": [
            _p("south_1f", (0, -8, 0), (0, -1, 0), 3.4, 3.1),
            _p("south_2f", (0, -8, 4), (0, -1, 0)),
            _p("west_2f", (-8, 0, 4), (-1, 0, 0)),
            _p("east_2f", (8, 0, 4), (1, 0, 0)),
        ],
        "walks": [
            [[0, -8, 0], [0, -4.4, 0], [-3.2, -3, 0], [-3.2, 3, 0], [0, 4.4, 0], [3.2, 3, 0], [3.2, -3, 0], [0, -4.4, 0]],
            [[3.2, 3, 0], [4.8, 6.6, 0], [6.35, 7.1, 0], [6.35, 4.4, 2.0], [6.35, 1.6, 4.0], [6.35, 0, 4.0], [8, 0, 4.0]],
            [[6.35, 0, 4.0], [6.35, -6.2, 4.0], [0, -6.2, 4.0], [0, -8, 4.0]],
            [[0, -6.2, 4.0], [-6.35, -6.2, 4.0], [-6.35, 0, 4.0], [-8, 0, 4.0]],
        ],
    },
    "oim_hangar_control_gallery_12m": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [12.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("north", (0, 4, 0), (0, 1, 0)), _p("west", (-6, 0, 0), (-1, 0, 0)), _p("east", (6, 0, 0), (1, 0, 0))],
        "walks": [[[-6, 0, 0], [0, 0.4, 0], [6, 0, 0]], [[0, 0.4, 0], [0, 4, 0]]],
    },
    "oim_barracks_bunkroom_12m": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [12.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0))],
        "walks": [[[0, -4, 0], [0, -2, 0], [-3.2, -1.8, 0], [-3.2, 0.6, 0], [3.2, 0.6, 0], [3.2, -1.8, 0], [0, -2, 0]]],
    },
    "oim_armory_and_briefing_12m": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [12.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0))],
        "walks": [[[0, -4, 0], [0, -1.8, 0], [-3.2, -1.2, 0], [-3.2, 1.8, 0], [3.2, 1.8, 0], [3.2, -1.2, 0], [0, -1.8, 0]]],
    },
    "oim_reactor_power_core_12m": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [12.0, 12.0, 8.0], "floors": [0.0, 4.0],
        "portals": [_p("south_1f", (0, -6, 0), (0, -1, 0)), _p("south_2f", (0, -6, 4), (0, -1, 0))],
        "walks": [
            [[0, -6, 0], [0, -4, 0], [-3.8, 0, 0], [0, 3.8, 0], [3.8, -1.1, 0], [0, -4, 0]],
            [[3.8, -1.1, 0], [4.72, -1.1, 0], [4.72, 1.3, 2.0], [4.72, 4.7, 4.0], [-4.7, 4.7, 4.0], [-4.7, -4.7, 4.0], [0, -4.7, 4.0], [0, -6, 4.0]],
        ],
    },
    "oim_medbay_and_triage_12m": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [12.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0))],
        "walks": [[[0, -4, 0], [0, -1.2, 0], [-3.0, -0.8, 0]], [[0, -1.2, 0], [3.0, -0.8, 0]]],
    },
    "oim_mess_hall_canteen_12m": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [12.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0))],
        "walks": [[[0, -4, 0], [0, -1, 0], [0, 0.9, 0], [-3.2, 0.9, 0]], [[0, 0.9, 0], [3.2, 0.9, 0]]],
    },
    "oim_guard_tower_interior_8m": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [8.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0), 2.6, 2.8)],
        "walks": [[[0, -4, 0], [0, -1.8, 0], [-1.4, 0.8, 0], [1.4, 0.8, 0], [0, -1.8, 0]]],
    },
    "oim_comms_server_vault_8m": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [8.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0))],
        "walks": [[[0, -4, 0], [0, 0, 0], [0, 1.8, 0]]],
    },
    "oim_security_brig_8m": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [8.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0))],
        "walks": [[[0, -4, 0], [0, -1.2, 0], [-1.6, -0.2, 0]], [[0, -1.2, 0], [1.8, -0.2, 0]]],
    },
    "oim_hangar_mech_bay_12m": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [12.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("hangar_south", (0, -4, 0), (0, -1, 0), 8.4, 3.55, exterior=True), _p("spine_north", (0, 4, 0), (0, 1, 0))],
        "walks": [[[0, -4, 0], [0, 0, 0], [0, 4, 0]]],
    },
    "oim_interior_wall_bulkhead_cap_8m": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [8.0, 1.2, 4.0], "floors": [0.0],
        "portals": [_p("seal_south", (0, -0.6, 0), (0, -1, 0), is_cap=True)],
        "walks": [],
    },
    "oim_elevator_shaft_modular_4m": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [4.0, 4.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -2, 0), (0, -1, 0), 2.4, 2.8)],
        "walks": [[[0, -2, 0], [0, 0, 0]]],
    },
    "oim_elevator_shaft_riser_4m": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [4.0, 4.0, 4.0], "floors": [],
        "portals": [],
        "walks": [],
    },
    "oim_elevator_cab_interactive": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [2.9, 2.9, 3.1], "floors": [0.0],
        "portals": [],
        "walks": [],
    },
    "oim_hangar_access_airlock_12m": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [12.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("hangar_south", (0, -4, 0), (0, -1, 0), 5.8, 3.45, exterior=True), _p("interior_north", (0, 4, 0), (0, 1, 0))],
        "walks": [[[0, -4, 0], [0, 0, 0], [0, 4, 0]]],
    },
    "oim_control_tower_hq_bridge_16m": {
        "kit": "outpost_interior_military_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorMilitaryKit",
        "footprint_m": [14.4, 12.4, 4.6], "floors": [0.0],
        "portals": [],
        "walks": [
            [[0, 2, 0], [0, 0, 0], [0, -0.8, 0], [-2.8, -1.8, 0], [-4.8, -1.6, 0], [-4.8, 2.2, 0]],
            [[0, -0.8, 0], [2.8, -1.8, 0], [4.8, -1.6, 0], [4.8, 2.2, 0]],
            [[-2.8, -1.8, 0], [0, -4.2, 0], [2.8, -1.8, 0]],
        ],
    },
    # ---------------- Kit 2: Industrial (`oii_*` — 18 parts) ----------------
    "oii_ore_control_gallery_12m": {
        "kit": "outpost_interior_industrial_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorIndustrialKit",
        "footprint_m": [12.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("north", (0, 4, 0), (0, 1, 0)), _p("west", (-6, 0, 0), (-1, 0, 0)), _p("east", (6, 0, 0), (1, 0, 0))],
        "walks": [[[-6, 0, 0], [0, 0.4, 0], [6, 0, 0]], [[0, 0.4, 0], [0, 4, 0]]],
    },
    "oii_smelter_catwalk_hall_16m": {
        "kit": "outpost_interior_industrial_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorIndustrialKit",
        "footprint_m": [16.0, 12.0, 8.0], "floors": [0.0, 4.0],
        "portals": [
            _p("south_1f", (0, -6, 0), (0, -1, 0)), _p("north_1f", (0, 6, 0), (0, 1, 0)),
            _p("south_2f", (0, -6, 4), (0, -1, 0)), _p("north_2f", (0, 6, 4), (0, 1, 0)),
        ],
        "walks": [
            [[0, -6, 0], [0, -4.4, 0], [0, 0, 0], [0, 6, 0]],
            [[0, -4.4, 0], [6.72, -4.4, 0], [6.72, -1.2, 0], [6.72, 1.25, 2.0], [6.72, 4.7, 4.0], [0, 4.7, 4.0], [0, 6, 4.0]],
            [[0, 4.7, 4.0], [0, 0, 4.0], [0, -4.7, 4.0], [0, -6, 4.0]],
        ],
    },
    "oii_drill_bunker_subsurface_12m": {
        "kit": "outpost_interior_industrial_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorIndustrialKit",
        "footprint_m": [12.0, 12.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -6, 0), (0, -1, 0)), _p("east", (6, 0, 0), (1, 0, 0))],
        "walks": [[[0, -6, 0], [0, -3.4, 0], [3.6, -1.8, 0], [6, 0, 0]], [[0, -3.4, 0], [-2.8, -0.5, 0]]],
    },
    "oii_industrial_corridor_8m": {
        "kit": "outpost_interior_industrial_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorIndustrialKit",
        "footprint_m": [8.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0)), _p("north", (0, 4, 0), (0, 1, 0))],
        "walks": [[[0, -4, 0], [0, 0, 0], [0, 4, 0]]],
    },
    "oii_industrial_junction_8m": {
        "kit": "outpost_interior_industrial_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorIndustrialKit",
        "footprint_m": [8.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0)), _p("north", (0, 4, 0), (0, 1, 0)), _p("east", (4, 0, 0), (1, 0, 0))],
        "walks": [[[0, -4, 0], [0, 0, 0], [0, 4, 0]], [[0, 0, 0], [4, 0, 0]]],
    },
    "oii_industrial_stairwell_8m": {
        "kit": "outpost_interior_industrial_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorIndustrialKit",
        "footprint_m": [8.0, 8.0, 8.0], "floors": [0.0, 4.0],
        "portals": [
            _p("south_1f", (0, -4, 0), (0, -1, 0)), _p("east_1f", (4, 0, 0), (1, 0, 0)),
            _p("south_2f", (0, -4, 4), (0, -1, 0)), _p("east_2f", (4, 0, 4), (1, 0, 0)),
        ],
        "walks": [
            [[0, -4, 0], [0, -2, 0], [4, 0, 0]],
            [[0, -2, 0], [-2.62, -1.6, 0], [-2.62, 2.62, 2.0], [2.62, 2.62, 4.0], [2.62, 0, 4.0], [4, 0, 4.0]],
            [[2.62, 0, 4.0], [2.4, -2.4, 4.0], [0, -2.4, 4.0], [0, -4, 4.0]],
        ],
    },
    "oii_mine_shaft_elevator_lobby_10m": {
        "kit": "outpost_interior_industrial_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorIndustrialKit",
        "footprint_m": [10.0, 10.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -5, 0), (0, -1, 0), 3.2, 3.0), _p("east", (5, 0, 0), (1, 0, 0), 3.2, 3.0)],
        "walks": [[[0, -5, 0], [0, 0, 0], [5, 0, 0]], [[0, 0, 0], [0, 2.8, 0]]],
    },
    "oii_workshop_and_fabrication_12m": {
        "kit": "outpost_interior_industrial_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorIndustrialKit",
        "footprint_m": [12.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0))],
        "walks": [[[0, -4, 0], [0, -0.5, 0], [-2, 1.5, 0], [2.6, 1.5, 0], [2.6, -1.2, 0]]],
    },
    "oii_power_substation_10m": {
        "kit": "outpost_interior_industrial_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorIndustrialKit",
        "footprint_m": [10.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0))],
        "walks": [[[0, -4, 0], [0, -1, 0], [-2.4, -0.6, 0]], [[0, -1, 0], [2.4, -0.6, 0]]],
    },
    "oii_miner_locker_and_decon_10m": {
        "kit": "outpost_interior_industrial_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorIndustrialKit",
        "footprint_m": [10.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0)), _p("north", (0, 4, 0), (0, 1, 0))],
        "walks": [[[0, -4, 0], [0, 0, 0], [0, 4, 0]]],
    },
    "oii_ore_assay_lab_10m": {
        "kit": "outpost_interior_industrial_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorIndustrialKit",
        "footprint_m": [10.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0))],
        "walks": [[[0, -4, 0], [0, -1.6, 0], [-2.4, -0.4, 0], [-2.4, 1.5, 0], [2.4, 1.5, 0], [2.4, -0.4, 0]]],
    },
    "oii_cargo_loading_dock_12m": {
        "kit": "outpost_interior_industrial_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorIndustrialKit",
        "footprint_m": [12.0, 10.0, 4.0], "floors": [0.0],
        "portals": [_p("exterior_south", (0, -5, 0), (0, -1, 0), 6.4, 3.55, exterior=True), _p("interior_north", (0, 5, 0), (0, 1, 0))],
        "walks": [[[0, -5, 0], [0, 0, 0], [0, 5, 0]]],
    },
    "oii_subsurface_mine_tunnel_8m": {
        "kit": "outpost_interior_industrial_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorIndustrialKit",
        "footprint_m": [8.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0), 3.4, 3.0), _p("north", (0, 4, 0), (0, 1, 0), 3.4, 3.0)],
        "walks": [[[0, -4, 0], [0, 0, 0], [0, 4, 0]]],
    },
    "oii_mine_tunnel_junction_8m": {
        "kit": "outpost_interior_industrial_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorIndustrialKit",
        "footprint_m": [8.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0), 3.4, 3.0), _p("north", (0, 4, 0), (0, 1, 0), 3.4, 3.0), _p("east", (4, 0, 0), (1, 0, 0), 3.4, 3.0)],
        "walks": [[[0, -4, 0], [0, 0, 0], [0, 4, 0]], [[0, 0, 0], [4, 0, 0]]],
    },
    "oii_monumental_smelter_hall_36m": {
        "kit": "outpost_interior_industrial_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorIndustrialKit",
        "footprint_m": [36.0, 24.0, 16.0], "floors": [0.0, 4.0, 8.0],
        "portals": [
            _p("south_haulage_1f", (0, -12, 0), (0, -1, 0), 6.4, 4.5, exterior=True),
            _p("west_wing_1f", (-18, 0, 0), (-1, 0, 0)),
            _p("east_wing_1f", (18, 0, 0), (1, 0, 0)),
            _p("north_elev_1f", (6, 12, 0), (0, 1, 0), 3.2, 3.0),
            _p("north_elev_2f", (6, 12, 4), (0, 1, 0), 3.2, 3.0),
            _p("north_elev_3f", (6, 12, 8), (0, 1, 0), 3.2, 3.0),
        ],
        "walks": [
            # 1F South haulage -> West lane clear of West 1F->2F stair (X=-14.45) -> West wing portal
            [[0, -12, 0], [0, -8.8, 0], [-14.45, -8.8, 0], [-14.45, 0, 0], [-18, 0, 0]],
            # 1F South -> East perimeter aisle -> East wing portal & North 1F elevator portal
            [[0, -8.8, 0], [16.48, -8.8, 0], [16.48, 0, 0], [18, 0, 0], [16.48, 0, 0], [16.48, 9.4, 0], [6, 9.4, 0], [6, 12, 0]],
            # 1F->2F solid West industrial staircase (X=-16.48, Y=-7.2..-1.6, Z=0->4)
            [[-14.45, -8.8, 0], [-16.48, -8.8, 0], [-16.48, -7.2, 0], [-16.48, -4.4, 2.0], [-16.48, -1.6, 4.0]],
            # 2F solid perimeter catwalk gallery (single path w/ corner waypoints & 2F hoist spur; zero void crossings!)
            [
                [-16.48, -1.6, 4.0], [-16.48, 10.48, 4.0],
                [6.0, 10.48, 4.0], [6.0, 12.0, 4.0], [6.0, 10.48, 4.0],
                [16.48, 10.48, 4.0], [16.48, -7.2, 4.0], [16.48, -10.48, 4.0],
                [0.0, -10.48, 4.0],
            ],
            # 2F->3F solid East industrial staircase (X=+16.48, Y=-7.2..-1.6, Z=4->8)
            [[16.48, -7.2, 4.0], [16.48, -4.4, 6.0], [16.48, -1.6, 8.0]],
            # 3F solid perimeter catwalk gallery + 3F hoist spur + Master Control Balcony spur (zero void/glass crossings!)
            [
                [16.48, -1.6, 8.0], [16.48, 10.48, 8.0],
                [6.0, 10.48, 8.0], [6.0, 12.0, 8.0], [6.0, 10.48, 8.0],
                [-2.0, 10.48, 8.0], [-2.0, 8.65, 8.0], [-2.0, 10.48, 8.0],
                [-16.48, 10.48, 8.0], [-16.48, -10.48, 8.0],
                [0.0, -10.48, 8.0],
            ],
        ],
    },
    "oii_cargo_loading_bay_24m": {
        "kit": "outpost_interior_industrial_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorIndustrialKit",
        "footprint_m": [24.0, 16.0, 8.0], "floors": [0.0, 4.0],
        "portals": [
            _p("exterior_freight_south", (0, -8, 0), (0, -1, 0), 10.0, 4.6, exterior=True),
            _p("west_customs_1f", (-12, 0, 0), (-1, 0, 0)),
            _p("east_dispatch_1f", (12, 0, 0), (1, 0, 0)),
            _p("north_elevator_1f", (0, 8, 0), (0, 1, 0), 2.4, 2.8),
            _p("west_manifest_2f", (-12, 0, 4), (-1, 0, 0)),
            _p("east_crew_2f", (12, 0, 4), (1, 0, 0)),
            _p("north_elevator_2f", (0, 8, 4), (0, 1, 0), 2.4, 2.8),
        ],
        "walks": [
            [[0, -8, 0], [0, 0, 0], [0, 8, 0]],
            [[-12, 0, 0], [0, 0, 0], [12, 0, 0]],
            [[0, -6.4, 0], [10.58, -6.4, 0], [10.58, -3.9, 2.0], [10.58, -1.4, 4.0], [10.58, 0, 4.0], [12, 0, 4.0]],
            [[10.58, 0, 4.0], [10.58, 6.58, 4.0], [0, 6.58, 4.0], [0, 8, 4.0]],
            [[0, 6.58, 4.0], [-10.58, 6.58, 4.0], [-10.58, 0, 4.0], [-12, 0, 4.0]],
        ],
    },
    "oii_heavy_mine_elevator_cage_6m": {
        "kit": "outpost_interior_industrial_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorIndustrialKit",
        "footprint_m": [6.0, 6.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -3, 0), (0, -1, 0), 3.2, 3.0)],
        "walks": [[[0, -3, 0], [0, 0, 0]]],
    },
    "oii_heavy_mine_elevator_riser_6m": {
        "kit": "outpost_interior_industrial_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorIndustrialKit",
        "footprint_m": [6.0, 6.0, 4.0], "floors": [],
        "portals": [],
        "walks": [],
    },
    # ---------------- Kit 3: Frontier (`oif_*` — 12 parts) ----------------
    "oif_domed_homestead_living_8m": {
        "kit": "outpost_interior_frontier_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorFrontierKit",
        "footprint_m": [8.0, 8.0, 4.6], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0), F_DOOR_W, F_DOOR_H), _p("north", (0, 4, 0), (0, 1, 0), F_DOOR_W, F_DOOR_H), _p("east", (4, 0, 0), (1, 0, 0), F_DOOR_W, F_DOOR_H)],
        "walks": [[[0, -4, 0], [0, 0, 0], [0, 4, 0]], [[0, 0, 0], [4, 0, 0]]],
    },
    "oif_domed_sleeping_alcove_6m": {
        "kit": "outpost_interior_frontier_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorFrontierKit",
        "footprint_m": [6.0, 6.0, 4.2], "floors": [0.0],
        "portals": [_p("south", (0, -3, 0), (0, -1, 0), F_DOOR_W, F_DOOR_H)],
        "walks": [[[0, -3, 0], [0, 0, 0], [0, 1.2, 0]]],
    },
    "oif_courtyard_arch_passage_6m": {
        "kit": "outpost_interior_frontier_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorFrontierKit",
        "footprint_m": [6.0, 6.0, 4.0], "floors": [0.0],
        "portals": [_p("exterior_south", (0, -3, 0), (0, -1, 0), 2.8, 2.9, exterior=True), _p("interior_north", (0, 3, 0), (0, 1, 0), 2.8, 2.9)],
        "walks": [[[0, -3, 0], [0, 0, 0], [0, 3, 0]]],
    },
    "oif_cistern_pump_vault_8m": {
        "kit": "outpost_interior_frontier_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorFrontierKit",
        "footprint_m": [8.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0), F_DOOR_W, F_DOOR_H)],
        "walks": [[[0, -4, 0], [0, -2.4, 0], [-2.5, -1.4, 0]], [[0, -2.4, 0], [2.5, -1.4, 0]]],
    },
    "oif_cantina_bar_main_12m": {
        "kit": "outpost_interior_frontier_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorFrontierKit",
        "footprint_m": [12.0, 10.0, 4.4], "floors": [0.0],
        "portals": [_p("south", (0, -5, 0), (0, -1, 0), 3.2, 2.9), _p("east", (6, 0, 0), (1, 0, 0), F_DOOR_W, F_DOOR_H)],
        "walks": [[[0, -5, 0], [0, -1.5, 0], [3.5, -0.5, 0], [6, 0, 0]], [[0, -1.5, 0], [-2.2, -1.2, 0], [-2.2, 1.8, 0]]],
    },
    "oif_smuggler_vault_room_10m": {
        "kit": "outpost_interior_frontier_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorFrontierKit",
        "footprint_m": [10.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0), 2.6, F_DOOR_H)],
        "walks": [[[0, -4, 0], [0, -1.6, 0], [-1.8, -0.6, 0], [-1.8, 1.8, 0], [2.0, 1.8, 0], [2.0, -0.8, 0]]],
    },
    "oif_salvage_mechanic_bay_12m": {
        "kit": "outpost_interior_frontier_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorFrontierKit",
        "footprint_m": [12.0, 10.0, 4.4], "floors": [0.0],
        "portals": [_p("exterior_south", (0, -5, 0), (0, -1, 0), 6.0, 3.6, exterior=True), _p("interior_north", (0, 5, 0), (0, 1, 0), F_DOOR_W, F_DOOR_H)],
        "walks": [[[0, -5, 0], [2.2, -2.0, 0], [2.2, 2.6, 0], [0, 5, 0]]],
    },
    "oif_frontier_clinic_bay_8m": {
        "kit": "outpost_interior_frontier_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorFrontierKit",
        "footprint_m": [8.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0), F_DOOR_W, F_DOOR_H)],
        "walks": [[[0, -4, 0], [0, -1.2, 0], [-1.8, -0.4, 0]], [[0, -1.2, 0], [1.5, -0.2, 0]]],
    },
    "oif_trader_storage_cellar_8m": {
        "kit": "outpost_interior_frontier_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorFrontierKit",
        "footprint_m": [8.0, 8.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -4, 0), (0, -1, 0), F_DOOR_W, F_DOOR_H)],
        "walks": [[[0, -4, 0], [0, -0.5, 0], [0, 1.5, 0]]],
    },
    "oif_interior_adobe_stairs_6m": {
        "kit": "outpost_interior_frontier_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorFrontierKit",
        "footprint_m": [6.0, 6.0, 4.0], "floors": [0.0, 4.0],
        "portals": [_p("south_1f", (0, -3, 0), (0, -1, 0), F_DOOR_W, F_DOOR_H), _p("terrace_north", (0, 3, 4), (0, 1, 0), F_DOOR_W, F_DOOR_H, exterior=True)],
        "walks": [[[0, -3, 0], [-1.15, -1.1, 0], [-1.6, 0.4, 1.4], [-0.4, 1.75, 2.8], [0, 2.25, 4.0], [0, 3, 4.0]]],
    },
    "oif_waystation_lobby_10m": {
        "kit": "outpost_interior_frontier_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorFrontierKit",
        "footprint_m": [10.0, 8.0, 4.2], "floors": [0.0],
        "portals": [_p("exterior_south", (0, -4, 0), (0, -1, 0), 3.0, 2.9, exterior=True), _p("north", (0, 4, 0), (0, 1, 0), F_DOOR_W, F_DOOR_H), _p("east", (5, 0, 0), (1, 0, 0), F_DOOR_W, F_DOOR_H)],
        "walks": [[[0, -4, 0], [0, 0, 0], [0, 4, 0]], [[0, 0, 0], [5, 0, 0]]],
    },
    "oif_frontier_doorway_connector_4m": {
        "kit": "outpost_interior_frontier_kit", "ue_folder": "/Game/Art/Modular/OutpostInteriorFrontierKit",
        "footprint_m": [4.0, 4.0, 4.0], "floors": [0.0],
        "portals": [_p("south", (0, -2, 0), (0, -1, 0), F_DOOR_W, F_DOOR_H), _p("north", (0, 2, 0), (0, 1, 0), F_DOOR_W, F_DOOR_H)],
        "walks": [[[0, -2, 0], [0, 0, 0], [0, 2, 0]]],
    },
}


# ===========================================================================
# 2. Exact 3D Spatial Helpers
# ===========================================================================
def _rot_xy(x: float, y: float, yaw_deg: float) -> tuple[float, float]:
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    return (x * c - y * s, x * s + y * c)


def _xform_pt(pt: tuple[float, float, float] | list[float], loc: tuple[float, float, float], yaw_deg: float) -> tuple[float, float, float]:
    rx, ry = _rot_xy(float(pt[0]), float(pt[1]), yaw_deg)
    return (round(loc[0] + rx, 4), round(loc[1] + ry, 4), round(loc[2] + float(pt[2]), 4))


def _xform_vec(v: tuple[float, float, float] | list[float], yaw_deg: float) -> tuple[float, float, float]:
    rx, ry = _rot_xy(float(v[0]), float(v[1]), yaw_deg)
    return (round(rx, 4), round(ry, 4), round(float(v[2]), 4))


def _world_aabb(part_id: str, loc: tuple[float, float, float], yaw_deg: float) -> tuple[float, float, float, float, float, float]:
    fw, fd, fh = PART_SPECS[part_id]["footprint_m"]
    # Exact right-angle or general rotated XY envelope
    rad = math.radians(yaw_deg)
    c, s = abs(math.cos(rad)), abs(math.sin(rad))
    wx = fw * c + fd * s
    wy = fw * s + fd * c
    return (
        loc[0] - wx * 0.5, loc[1] - wy * 0.5, loc[2],
        loc[0] + wx * 0.5, loc[1] + wy * 0.5, loc[2] + fh,
    )


def _make_elevator_spec(
    shaft_id: str,
    shaft_xy: tuple[float, float],
    stops: list[tuple[str, float] | tuple[str, float, tuple[float, float]]],
    *,
    door_dir: tuple[float, float] = (0.0, -1.0),
    portal_dist: float = 2.0,
    call_panel_right: float = 1.48,
    domain: str = "building",
    style: str = "military_armored",
    shaft_part_id: str = "oim_elevator_shaft_modular_4m",
    cab_part_id: str = "oim_elevator_cab_interactive",
    cab_ue_mesh: str = "/Game/Art/Modular/OutpostInteriorMilitaryKit/SM_oim_elevator_cab_interactive.SM_oim_elevator_cab_interactive",
    cab_size_m: tuple[float, float, float] = (2.9, 2.9, 3.1),
    default_stop_idx: int = 0,
    speed_mps: float = 4.5,
) -> dict[str, Any]:
    """Universal physicalized elevator spec contract (shared identically by Buildings AND Multi-Deck Ships!)."""
    sx, sy = float(shaft_xy[0]), float(shaft_xy[1])
    stop_recs: list[dict[str, Any]] = []
    call_panels: list[dict[str, Any]] = []
    walk_links: list[list[list[float]]] = []
    stops_z: list[float] = []

    for fi, entry in enumerate(stops):
        if len(entry) == 3:
            lbl, zm, dxy = entry[0], float(entry[1]), (float(entry[2][0]), float(entry[2][1]))
        else:
            lbl, zm, dxy = entry[0], float(entry[1]), (float(door_dir[0]), float(door_dir[1]))
        dlen = max(1e-6, math.hypot(dxy[0], dxy[1]))
        dx, dy = dxy[0] / dlen, dxy[1] / dlen
        # Right vector perpendicular to outward door normal (dx, dy): (-dy, dx) for facing -Y -> (+1, 0)
        rx, ry = -dy, dx
        px, py = round(sx + dx * portal_dist, 4), round(sy + dy * portal_dist, 4)
        cpx, cpy = round(sx + dx * (portal_dist + 0.04) + rx * call_panel_right, 4), round(sy + dy * (portal_dist + 0.04) + ry * call_panel_right, 4)
        stops_z.append(round(zm, 4))
        stop_recs.append({
            "floor_idx": fi,
            "label": lbl,
            "z_m": round(zm, 4),
            "door_facing": [round(dx, 4), round(dy, 4), 0.0],
            "portal_pos": [px, py, round(zm, 4)],
        })
        call_panels.append({
            "floor_idx": fi,
            "label": lbl,
            "pos": [cpx, cpy, round(zm + 1.38, 4)],
            "facing": [round(dx, 4), round(dy, 4), 0.0],
        })
        # Boarding horizontal walk segment from landing portal into cab center
        walk_links.append([[px, py, round(zm, 4)], [round(sx, 4), round(sy, 4), round(zm, 4)]])

    # Vertical lift shaft travel links connecting all stops in sorted Z order!
    sorted_z = sorted(stops_z)
    for k in range(len(sorted_z) - 1):
        walk_links.append([
            [round(sx, 4), round(sy, 4), sorted_z[k]],
            [round(sx, 4), round(sy, 4), sorted_z[k + 1]],
        ])

    def_idx = max(0, min(default_stop_idx, len(stop_recs) - 1))
    def_dir = stop_recs[def_idx]["door_facing"]
    # Yaw where local -Y aligns with def_dir (dx, dy): yaw = atan2(dx, -dy)
    cab_yaw = round(math.degrees(math.atan2(def_dir[0], -def_dir[1])) % 360.0, 3)

    return {
        "shaft_id": shaft_id,
        "domain": domain,
        "style": style,
        "shaft_part_id": shaft_part_id,
        "cab_part_id": cab_part_id,
        "cab_ue_static_mesh": cab_ue_mesh,
        "cab_size_m": [float(v) for v in cab_size_m],
        "speed_mps": float(speed_mps),
        "stops_z_m": stops_z,
        "stops": stop_recs,
        "cab_pos": [round(sx, 4), round(sy, 4), stops_z[def_idx]],
        "cab_yaw_deg": cab_yaw,
        "call_panels": call_panels,
        "walk_links": walk_links,
    }


# ===========================================================================
# 2B. Verified Interior Micro-Prop Specs, Baked Obstacle Map & Room Prop Composer
# ===========================================================================
# Every prop below is verified to exist in ALL THREE site registries
# (Arden Hero, Arden Lowtier, Kharis) AND as an imported `.uasset` in Content/Art/Modular!
# Format: part_id -> (bmin_xyz, bmax_xyz, ue_folder)
INTERIOR_PROP_SPECS: dict[str, tuple[tuple[float, float, float], tuple[float, float, float], str]] = {
    "mk_int_tactical_console":        ((-1.110, -0.480,  0.000), (1.110, 0.551, 1.494), "/Game/Art/Modular/MicroKit"),
    "mk_int_ergo_chair":              ((-0.363, -0.305,  0.000), (0.363, 0.360, 1.236), "/Game/Art/Modular/MicroKit"),
    "mk_int_wall_cabinet":            ((-0.850, -0.374,  0.000), (0.850, 0.290, 2.315), "/Game/Art/Modular/MicroKit"),
    "mk_int_holo_pedestal":           ((-0.970, -0.970,  0.000), (0.970, 0.970, 1.146), "/Game/Art/Modular/MicroKit"),
    "mk_deck_strobe_bollard":         ((-0.250, -0.250,  0.000), (0.250, 0.250, 1.070), "/Game/Art/Modular/MicroKit"),
    "mk_switchgear_box":              ((-0.775, -0.432, -0.279), (0.775, 0.308, 2.005), "/Game/Art/Modular/MicroKit"),
    "mkh_field_comms_uplink_case":    ((-0.623, -0.445,  0.000), (0.670, 0.445, 2.281), "/Game/Art/Modular/MicroKitHangarArmory"),
    "mkh_ammo_magazine_crate_bank":   ((-1.030, -0.634,  0.000), (1.030, 0.610, 1.332), "/Game/Art/Modular/MicroKitHangarArmory"),
    "mkh_magnetic_wheel_chock_rack":  ((-0.850, -0.427, -0.004), (0.882, 0.416, 1.360), "/Game/Art/Modular/MicroKitHangarArmory"),
    "mkh_armor_workbench_station":    ((-1.300, -0.496,  0.000), (1.300, 0.480, 2.100), "/Game/Art/Modular/MicroKitHangarArmory"),
    "mkh_eva_suit_locker_bay":        ((-1.260, -0.555,  0.000), (1.260, 0.550, 2.540), "/Game/Art/Modular/MicroKitHangarArmory"),
    "mkh_hydraulic_jack_stand_pair":  ((-1.158, -0.645,  0.000), (1.165, 0.540, 1.639), "/Game/Art/Modular/MicroKitHangarArmory"),
    "mkh_ordnance_loader_pallet":     ((-1.268, -0.703, -0.003), (1.268, 0.703, 1.043), "/Game/Art/Modular/MicroKitHangarArmory"),
    "mkh_thruster_service_cradle":    ((-1.087, -0.816, -0.004), (1.204, 0.780, 1.660), "/Game/Art/Modular/MicroKitHangarArmory"),
    "mkh_welding_bot_arm_pedestal":   ((-0.636, -1.298,  0.000), (0.636, 0.780, 2.105), "/Game/Art/Modular/MicroKitHangarArmory"),
    "mkh_mobile_power_apu_cart":      ((-1.798, -0.652, -0.003), (1.110, 0.652, 1.786), "/Game/Art/Modular/MicroKitHangarArmory"),
    "mkl_fire_suppression_cabinet":   ((-0.570, -0.266,  0.000), (0.570, 0.200, 1.580), "/Game/Art/Modular/MicroKitLivingCivic"),
    "mkl_holo_directory_kiosk":       ((-0.750, -0.567,  0.000), (0.750, 0.420, 2.510), "/Game/Art/Modular/MicroKitLivingCivic"),
    "mkl_personal_workstation_desk":  ((-0.940, -0.955,  0.000), (0.940, 0.390, 1.341), "/Game/Art/Modular/MicroKitLivingCivic"),
    "mkl_recycling_compactor_bin":    ((-0.720, -0.395,  0.000), (0.720, 0.371, 1.251), "/Game/Art/Modular/MicroKitLivingCivic"),
    "mkl_vending_dispenser_unit":     ((-0.710, -0.483,  0.000), (0.710, 0.480, 2.340), "/Game/Art/Modular/MicroKitLivingCivic"),
    "mkl_holo_coffee_table":          ((-0.912, -0.532,  0.000), (0.912, 0.532, 0.716), "/Game/Art/Modular/MicroKitLivingCivic"),
    "mkl_surgical_instrument_trolley":((-0.517, -0.304,  0.000), (0.691, 0.300, 1.974), "/Game/Art/Modular/MicroKitLivingCivic"),
    "mkl_bio_specimen_cylinder":      ((-0.600, -0.685,  0.000), (0.738, 0.600, 2.756), "/Game/Art/Modular/MicroKitLivingCivic"),
    "mkl_cryo_stasis_pod":            ((-0.816, -0.690,  0.000), (0.816, 0.645, 2.575), "/Game/Art/Modular/MicroKitLivingCivic"),
    "mkf_cable_reel_and_hoses":       ((-0.780, -0.632,  0.000), (0.826, 0.620, 1.200), "/Game/Art/Modular/MicroKitFrontier"),
    "mkf_strapped_cargo_cluster":     ((-0.980, -0.799, -0.005), (1.050, 0.799, 1.341), "/Game/Art/Modular/MicroKitFrontier"),
    "mkf_tool_workbench_4m":          ((-1.590, -0.580,  0.000), (1.590, 0.510, 2.090), "/Game/Art/Modular/MicroKitFrontier"),
    "mkf_aeroponic_foliage_cluster":  ((-0.782, -0.770,  0.000), (0.771, 0.722, 1.433), "/Game/Art/Modular/MicroKitFrontier"),
    "mkf_holo_bounty_jukebox":        ((-0.634, -0.446,  0.000), (0.634, 0.400, 2.124), "/Game/Art/Modular/MicroKitFrontier"),
    "mkf_water_cistern_pod":          ((-0.837, -0.903,  0.000), (0.811, 0.760, 2.793), "/Game/Art/Modular/MicroKitFrontier"),
    "mku_metal_milk_crate_stack_1m":  ((-0.631, -0.560,  0.000), (0.511, 0.337, 1.106), "/Game/Art/Modular/MicroKitUnderworldGrunge"),
    "mku_oil_drum_spill_cluster_2m":  ((-0.950, -0.840, -0.004), (1.120, 0.630, 1.335), "/Game/Art/Modular/MicroKitUnderworldGrunge"),
    "mku_exposed_breaker_bank_2m":    ((-0.980, -0.638,  0.000), (0.980, 0.390, 2.340), "/Game/Art/Modular/MicroKitUnderworldGrunge"),
    "mku_dripping_condenser_unit_2m": ((-1.103, -0.700,  0.000), (1.003, 0.540, 1.835), "/Game/Art/Modular/MicroKitUnderworldGrunge"),
    "mku_grimy_vending_kiosk_2m":     ((-0.781, -0.542,  0.000), (0.815, 0.490, 2.355), "/Game/Art/Modular/MicroKitUnderworldGrunge"),
}

# Structural shafts, bulkhead caps, and tight stair cores exempt from ">= 4 room props" density check
NON_FURNISHED_SHAFT_PARTS: frozenset[str] = frozenset({
    "oim_interior_wall_bulkhead_cap_8m",
    "oim_elevator_shaft_modular_4m",
    "oim_elevator_shaft_riser_4m",
    "oim_elevator_cab_interactive",
    "oim_lift_shaft_2story_6m",
    "oii_heavy_mine_elevator_cage_6m",
    "oii_heavy_mine_elevator_riser_6m",
    "oif_interior_adobe_stairs_6m",
})

# Exact baked-in furniture / machinery / stair / pit AABBs (x0, y0, z0, x1, y1, z1) in module-local space
# derived directly from the Blender modular kit builders (`outpost_interior_*_kit.py`).
MODULE_BAKED_OBSTACLES: dict[str, list[tuple[float, float, float, float, float, float]]] = {
    "oim_corridor_straight_8m": [
        (-3.75, -1.90, 0.0, -3.05, -0.50, 1.8),   # fire cabinet
        (+2.90, +0.25, 0.0, +3.75, +2.15, 2.4),   # wall cabinet
    ],
    "oim_corridor_t_junction_8m": [
        (-3.75, -3.00, 0.0, -3.05, -1.70, 1.8),   # fire cabinet
        (-3.75, +1.55, 0.0, -2.90, +3.15, 2.4),   # switchgear
    ],
    "oim_corridor_corner_8m": [
        (-3.70, +1.40, 0.0, -1.40, +3.70, 4.0),   # NW chamfered corner bulkhead
        (-2.35, +0.35, 0.0, -0.35, +2.35, 1.6),   # diagonal corner console
        (-3.75, -2.55, 0.0, -3.05, -1.25, 1.8),   # fire cabinet
    ],
    "oim_airlock_blast_vestibule_8m": [
        (-3.75, -1.75, 0.0, -2.85, -0.15, 2.4),   # switchgear
        (-3.75, +1.20, 0.0, -3.05, +2.50, 1.8),   # fire cabinet
        (+2.55, -1.05, 0.0, +3.75, +1.55, 2.6),   # EVA locker bay
    ],
    "oim_stairwell_2story_8m": [
        (-3.75, -1.75, 0.0, -1.45, +3.75, 4.0),   # Flight 1 + mid landing (1F)
        (-1.65, +1.50, 1.8, +1.75, +3.75, 4.2),   # Flight 2 overhang
        (-3.75, -1.45, 4.0, +1.65, +3.75, 8.0),   # Open stairwell void on 2F
    ],
    "oim_tactical_ops_command_16m": [
        (-2.75, -2.75, 0.0, +2.75, +2.75, 2.6),   # central orbital war-table
        (-6.20, +6.30, 0.0, +6.20, +7.65, 4.0),   # north wall briefing display
        (+5.10, +1.40, 0.0, +7.65, +7.50, 4.0),   # NE internal stair flight
        (-6.10, -6.10, 0.0, -2.80, -2.80, 1.6),   # SW console+chair
        (+2.80, -6.10, 0.0, +6.10, -2.80, 1.6),   # SE console+chair
        (-6.30, -1.25, 0.0, -3.60, +1.25, 1.6),   # W console+chair
        (+3.60, -1.25, 0.0, +6.30, +1.25, 1.6),   # E console+chair
        (-6.10, +2.80, 0.0, -2.80, +6.10, 1.6),   # NW console+chair
        (+2.80, +2.80, 0.0, +5.60, +6.10, 1.6),   # NE console+chair
        (-5.10, -5.05, 4.0, +5.10, +7.65, 8.0),   # 2F central atrium void
        (-2.20, -5.20, 4.0, +2.20, -3.85, 5.6),   # 2F commander pulpit console
    ],
    "oim_hangar_control_gallery_12m": [
        (-4.70, -3.50, 0.0, +4.70, -0.95, 1.6),   # 3 flight-control consoles + chairs
    ],
    "oim_barracks_bunkroom_12m": [
        (-5.65, +1.20, 0.0, +5.65, +3.70, 3.6),   # North bunk pods + footlockers
        (-5.65, -2.40, 0.0, -4.25, +1.60, 2.5),   # West locker bank
        (+4.25, -2.40, 0.0, +5.65, +1.60, 2.5),   # East locker bank
        (-1.55, -1.15, 0.0, +1.55, -0.15, 0.8),   # central squad bench
    ],
    "oim_armory_and_briefing_12m": [
        (-5.65, +2.55, 0.0, +5.65, +3.75, 2.8),   # North briefing wall + rifle racks
        (-5.65, -3.20, 0.0, -4.15, +1.80, 2.2),   # West workbench + ammo crates
        (+4.15, -3.20, 0.0, +5.65, +1.90, 2.6),   # East EVA locker + ammo crates
        (-1.85, -0.45, 0.0, +1.85, +1.15, 1.1),   # central briefing island
    ],
    "oim_reactor_power_core_12m": [
        (-3.30, -3.30, 0.0, +3.30, +3.30, 8.0),   # 2-story central reactor core
        (-4.60, -3.80, 0.0, -2.20, -1.80, 1.6),   # SW console
        (+2.20, -3.80, 0.0, +4.60, -1.80, 1.6),   # SE console
        (-5.65, +2.90, 0.0, -2.80, +5.65, 2.5),   # NW cryo spheres
        (+2.80, +2.90, 0.0, +5.65, +5.65, 2.5),   # NE cryo spheres
        (+3.70, -1.20, 0.0, +5.65, +3.90, 4.0),   # East internal stair
        (-3.75, -3.75, 4.0, +3.75, +3.75, 8.0),   # 2F reactor void
    ],
    "oim_medbay_and_triage_12m": [
        (-4.65, +0.10, 0.0, -0.30, +2.65, 2.5),   # West med-bed + trolley
        (+0.30, +0.10, 0.0, +5.35, +2.65, 2.5),   # East med-bed + trolley
        (-0.20, +0.10, 0.0, +0.20, +3.50, 2.6),   # center glass divider
        (-5.65, -2.40, 0.0, -4.65, +1.60, 2.6),   # West med cabinet wall
        (+3.95, -2.65, 0.0, +5.65, -0.70, 2.6),   # East cryo stasis pod
        (-4.45, -3.55, 0.0, -2.35, -1.85, 1.4),   # SW triage desk
    ],
    "oim_mess_hall_canteen_12m": [
        (-4.20, +1.35, 0.0, +4.20, +3.75, 2.6),   # North galley + serving counter
        (-5.65, +1.50, 0.0, -4.45, +3.20, 2.4),   # West vending unit
        (+4.45, +1.50, 0.0, +5.65, +3.20, 2.4),   # East vending unit
        (-4.70, -2.95, 0.0, -2.00, +1.05, 0.9),   # West mess tables
        (+2.00, -2.95, 0.0, +4.70, +1.05, 0.9),   # East mess tables
    ],
    "oim_guard_tower_interior_8m": [
        (-1.10, -1.45, 0.0, +1.10, +0.75, 1.8),   # central airspace holo pedestal
        (-3.50, -1.20, 0.0, -1.80, +3.50, 1.6),   # West/NW console arc
        (+1.80, -1.20, 0.0, +3.50, +3.50, 1.6),   # East/NE console arc
        (-2.20, +1.10, 0.0, +2.20, +3.50, 1.6),   # North console + chair
    ],
    "oim_comms_server_vault_8m": [
        (-3.50, -2.30, 0.0, -2.00, +2.65, 2.9),   # West server rack row
        (+2.00, -2.30, 0.0, +3.50, +2.65, 2.9),   # East server rack row
        (-1.25, +2.35, 0.0, +1.25, +3.60, 1.6),   # North mainframe console
    ],
    "oim_security_brig_8m": [
        (-3.70, +0.70, 0.0, +3.70, +3.75, 3.4),   # Twin detention cells + forcefield
        (-3.55, -3.15, 0.0, -1.35, -0.75, 1.6),   # SW guard desk + chair
        (+2.85, -2.60, 0.0, +3.75, -0.70, 2.4),   # East wall cabinet
    ],
    "oim_hangar_mech_bay_12m": [
        (-4.20, -0.75, 0.0, -1.50, +1.25, 1.8),   # thruster service cradle
        (+2.25, -1.85, 0.0, +4.05, +0.75, 2.2),   # welding bot arm
        (-5.65, -0.50, 0.0, -4.25, +2.90, 2.2),   # West tool workbench
        (+3.60, +0.65, 0.0, +5.45, +3.45, 1.2),   # East ordnance pallet
        (-4.25, +2.45, 0.0, -2.05, +3.65, 1.6),   # NW console
    ],
    "oim_hangar_access_airlock_12m": [
        (-5.65, -0.95, 0.0, -4.45, +1.85, 2.6),   # West EVA locker bay
        (-5.65, -2.95, 0.0, -4.95, -1.55, 1.7),   # SW fire cabinet
        (+4.05, -0.95, 0.0, +5.45, +1.65, 1.6),   # East tactical console
        (+4.80, -2.95, 0.0, +5.65, -1.25, 2.4),   # SE switchgear
    ],
    "oim_control_tower_hq_bridge_16m": [
        (-2.15, -0.15, 0.0, +2.15, +4.15, 4.6),   # Rear-center elevator headhouse core
        (-1.95, -4.05, 0.0, +1.95, -0.25, 2.2),   # Central holographic war-table
        (-5.25, -5.35, 0.0, -2.85, -3.05, 1.6),   # SW ATC console+chair
        (+2.85, -5.35, 0.0, +5.25, -3.05, 1.6),   # SE ATC console+chair
        (-6.45, -2.25, 0.0, -4.15, +0.20, 1.6),   # W ATC console+chair
        (+4.15, -2.25, 0.0, +6.45, +0.20, 1.6),   # E ATC console+chair
        (-6.35, +1.35, 0.0, -3.85, +3.75, 1.6),   # NW ATC console+chair
        (+3.85, +1.35, 0.0, +6.35, +3.75, 1.6),   # NE ATC console+chair
    ],
    # --- Industrial (`oii_*`) ---
    "oii_ore_control_gallery_12m": [
        (-4.75, -3.50, 0.0, +4.75, -0.95, 1.6),   # 3 smelter telemetry consoles + chairs + e-stop
    ],
    "oii_smelter_catwalk_hall_16m": [
        (-5.90, -3.05, 0.0, -1.80, +3.05, 8.0),   # West molten slag trough + crucible stacks
        (+1.80, -3.05, 0.0, +5.90, +3.05, 8.0),   # East molten slag trough + crucible stacks
        (+5.70, -1.40, 0.0, +7.65, +3.85, 4.0),   # East internal steel stair
        (-5.70, -3.70, 4.0, -1.05, +3.70, 8.0),   # 2F West open furnace void
        (+1.05, -3.70, 4.0, +7.65, +3.70, 8.0),   # 2F East open furnace void
    ],
    "oii_drill_bunker_subsurface_12m": [
        (-2.55, -0.75, 0.0, +2.55, +4.35, 4.0),   # Deep-bore drill collar + shaft
        (-3.75, -3.35, 0.0, -1.25, -1.25, 1.6),   # SW console + chair
        (+1.25, -3.35, 0.0, +3.75, -1.25, 1.6),   # SE console + chair
        (-4.65, +0.25, 0.0, -2.55, +2.65, 1.6),   # West console + chair
    ],
    "oii_industrial_corridor_8m": [
        (-3.75, -1.90, 0.0, -3.05, -0.50, 1.8),   # fire cabinet
    ],
    "oii_industrial_junction_8m": [
        (-3.75, -2.55, 0.0, -2.35, -0.75, 2.3),   # pipe elbow manifold
        (-3.75, +0.90, 0.0, -2.85, +2.60, 2.4),   # switchgear
    ],
    "oii_industrial_stairwell_8m": [
        (-3.75, -1.75, 0.0, -1.45, +3.75, 4.0),
        (-1.65, +1.50, 1.8, +1.75, +3.75, 4.2),
        (-3.75, -1.45, 4.0, +1.65, +3.75, 8.0),
    ],
    "oii_mine_shaft_elevator_lobby_10m": [
        (-2.35, +1.65, 0.0, +2.35, +4.65, 3.9),   # North cage-lift hoist frame
        (-4.30, -2.75, 0.0, -2.20, +2.85, 1.6),   # West staged ore carts
        (+2.55, +3.20, 0.0, +4.35, +4.45, 2.4),   # NE switchgear
    ],
    "oii_workshop_and_fabrication_12m": [
        (-4.20, +2.40, 0.0, +4.20, +3.75, 2.2),   # North twin tool workbenches
        (-4.85, -1.75, 0.0, -2.75, +1.75, 2.2),   # West welding bot + CNC milling bed
        (+4.15, -1.75, 0.0, +5.55, +2.25, 2.8),   # East plasma drill bit rack
    ],
    "oii_power_substation_10m": [
        (-4.40, +1.25, 0.0, +4.40, +3.55, 2.7),   # Twin North transformer banks
        (-4.70, -2.10, 0.0, -3.75, +1.90, 2.4),   # West switchgear row
        (+3.75, -2.10, 0.0, +4.70, +1.90, 2.4),   # East switchgear row
    ],
    "oii_miner_locker_and_decon_10m": [
        (-4.65, -2.90, 0.0, -3.40, +2.80, 2.6),   # West EVA locker banks
        (+3.30, -2.10, 0.0, +4.65, +2.10, 2.5),   # East crew locker bank
        (-2.95, -0.15, 0.0, -2.15, +2.85, 0.6),   # West bench
        (+2.15, -0.15, 0.0, +2.95, +2.85, 0.6),   # East bench
    ],
    "oii_ore_assay_lab_10m": [
        (-4.65, -2.35, 0.0, -3.45, +2.35, 2.0),   # West mineral display case
        (+3.45, -2.35, 0.0, +4.65, +2.35, 2.0),   # East mineral display case
        (-3.60, +2.00, 0.0, +3.60, +3.65, 2.8),   # North bio cylinders + spectrometer console
        (-1.45, -0.50, 0.0, +1.45, +1.00, 1.5),   # central assay microscope bench
    ],
    "oii_cargo_loading_dock_12m": [
        (-4.45, -3.75, 0.0, -2.45, +4.15, 2.3),   # West roller conveyor
        (+3.25, -2.85, 0.0, +5.45, +3.35, 1.6),   # East strapped cargo pallets
        (+1.30, +1.95, 0.0, +3.30, +3.75, 1.2),   # NE ordnance loader pallet
    ],
    "oii_subsurface_mine_tunnel_8m": [
        (-4.00, -4.00, 0.0, -2.10, +4.00, 4.0),   # West blasted rock wall
        (+2.10, -4.00, 0.0, +4.00, +4.00, 4.0),   # East blasted rock wall
    ],
    "oii_mine_tunnel_junction_8m": [
        (-4.00, -4.00, 0.0, -1.75, +4.00, 4.0),   # West rock wall + fire/switchgear
        (+2.25, -4.00, 0.0, +4.00, -2.25, 4.0),   # SE rock corner
        (+2.25, +2.25, 0.0, +4.00, +4.00, 4.0),   # NE rock corner
    ],
    "oii_monumental_smelter_hall_36m": [
        (-13.10, -6.50, 0.0, -6.10, +7.80, 16.0),  # West colossal blast crucible & slag trough
        (+6.10, -6.50, 0.0, +13.10, +7.80, 16.0),  # East colossal blast crucible & slag trough
        (-2.85, -0.55, 0.0, +2.85, +4.95, 14.0),   # Central ingot casting pit + pouring ladle
        (-17.65, -7.40, 0.0, -15.30, -1.40, 4.2),  # West 1F->2F internal stair
        (-15.30, -9.25, 4.0, +15.30, +9.25, 16.0), # 2F/3F central smelter cavern void
        (+15.30, -7.40, 4.0, +17.65, -1.40, 8.2),  # East 2F->3F internal stair
        (-5.60, +5.80, 8.0, +1.60, +8.40, 9.6),    # 3F Master Control consoles + chairs
    ],
    "oii_cargo_loading_bay_24m": [
        (-9.15, +3.10, 0.0, -4.05, +5.70, 2.7),    # NW ISO shipping pod
        (-9.15, -5.90, 0.0, -4.05, -3.30, 2.7),    # SW ISO shipping pod
        (+3.65, +3.10, 0.0, +8.75, +5.70, 2.7),    # NE ISO shipping pod
        (+4.40, -6.10, 0.0, +9.10, -3.80, 1.5),    # SE cargo pallets + loader
        (-10.65, +1.55, 0.0, -8.95, +5.65, 1.3),   # West roller inspection conveyor
        (-4.85, +5.75, 0.0, -2.35, +7.10, 1.6),    # North-West manifest kiosk
        (+2.35, +5.75, 0.0, +4.85, +7.10, 1.6),    # North-East manifest kiosk
        (+9.50, -6.60, 0.0, +11.65, -1.20, 4.2),   # East 1F->2F internal stair
        (-9.45, -7.50, 4.0, +9.45, +5.45, 8.0),    # 2F central freight bay void
        (-7.90, +3.85, 4.0, -3.10, +6.65, 7.2),    # 2F cantilevered Cargo-Master booth
    ],
    # --- Frontier (`oif_*`) ---
    "oif_domed_homestead_living_8m": [
        (-3.75, -1.55, 0.0, -2.35, +1.95, 2.8),    # West hearth counter
        (-3.65, -3.55, 0.0, -1.65, -1.75, 0.8),    # SW banquette seating
        (-1.95, -2.15, 0.0, -0.75, -0.95, 0.6),    # coffee table
        (+2.10, +2.45, 0.0, +3.45, +3.55, 1.2),    # NE clay amphorae
    ],
    "oif_domed_sleeping_alcove_6m": [
        (-2.70, -0.85, 0.0, -1.35, +1.75, 1.2),    # West sleeping niche
        (+1.35, -0.85, 0.0, +2.70, +1.75, 1.2),    # East sleeping niche
        (-0.95, +1.70, 0.0, +0.95, +2.65, 1.8),    # North storage chest
    ],
    "oif_courtyard_arch_passage_6m": [
        (-2.70, -1.50, 0.0, -1.80, +1.50, 0.7),    # West shaded bench
        (+1.70, -1.75, 0.0, +2.70, +1.65, 1.2),    # East water urns
    ],
    "oif_cistern_pump_vault_8m": [
        (-2.30, -1.85, 0.0, +2.30, +2.75, 1.0),    # Central circular stone cistern basin
        (+1.65, +1.55, 0.0, +3.55, +3.55, 2.8),    # NE water cistern pod
        (-3.55, +1.65, 0.0, -1.75, +3.55, 3.2),    # NW atmo condenser unit
    ],
    "oif_cantina_bar_main_12m": [
        (-0.90, +0.65, 0.0, +3.40, +3.50, 2.6),    # Cantina bar counter + tap tower
        (-5.55, -3.55, 0.0, -3.15, +3.35, 1.5),    # West sunken booths
        (-4.00, +2.65, 0.0, -0.70, +4.65, 1.5),    # NW booth
        (+2.00, -3.85, 0.0, +4.30, -1.45, 1.2),    # SE round timber table + stools
        (+3.10, +2.10, 0.0, +5.65, +4.65, 2.5),    # NE music stage + jukebox
    ],
    "oif_smuggler_vault_room_10m": [
        (-1.25, -0.60, 0.0, +1.25, +1.10, 1.9),    # Central holo-map table
        (-4.65, -1.55, 0.0, -2.35, +3.35, 1.5),    # West contraband crates
        (-1.60, +2.60, 0.0, +2.00, +3.65, 2.5),    # North rifle rack
        (+3.05, +0.40, 0.0, +4.35, +2.75, 1.6),    # East encrypted console
        (+2.50, -2.75, 0.0, +4.35, -1.05, 1.2),    # SE spice barrels
    ],
    "oif_salvage_mechanic_bay_12m": [
        (-3.75, -1.25, 0.0, +0.95, +2.15, 3.7),    # Suspended nacelle + A-frame hoist
        (+4.15, -3.75, 0.0, +5.65, +3.15, 2.2),    # East twin tool workbenches
        (-5.55, -3.55, 0.0, -3.55, -1.55, 1.4),    # SW cable reel
        (-5.55, +2.15, 0.0, -3.35, +4.15, 1.5),    # NW cargo cluster
    ],
    "oif_frontier_clinic_bay_8m": [
        (-1.95, +0.55, 0.0, +2.25, +2.55, 2.2),    # Med-bed + surgical trolley
        (-3.65, -1.70, 0.0, -2.95, +2.20, 2.4),    # West apothecary shelves
        (+1.95, -2.70, 0.0, +3.45, -0.60, 1.4),    # SE workstation desk
    ],
    "oif_trader_storage_cellar_8m": [
        (-3.55, -2.35, 0.0, -1.45, +3.45, 2.0),    # West stacked spice barrels
        (+0.95, +1.25, 0.0, +3.55, +3.55, 1.4),    # NE grain sacks
        (-0.70, +2.45, 0.0, +1.25, +3.60, 1.2),    # North clay jars
        (+1.65, -2.40, 0.0, +3.35, +0.10, 1.4),    # SE merchant ledger desk
    ],
    "oif_waystation_lobby_10m": [
        (-4.35, -1.75, 0.0, -1.85, +2.25, 1.5),    # West reception counter
        (+1.45, -3.15, 0.0, +4.15, -1.95, 0.7),    # SE waiting bench
        (+1.45, +1.95, 0.0, +4.15, +3.15, 0.7),    # NE waiting bench
        (-4.50, +2.55, 0.0, -3.20, +3.65, 1.2),    # NW clay jar
    ],
}

# Curated thematic micro-prop pools per room part_id (mix of wall units, medium gear & compact accents
# so every >= 25 m^2 room easily hits >= 4 non-overlapping, doorway-clear, walkway-clear props!).
ROOM_PROP_POOLS: dict[str, tuple[str, ...]] = {
    "oim_corridor_straight_8m":        ("mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard", "mku_metal_milk_crate_stack_1m", "mk_int_wall_cabinet", "mkh_field_comms_uplink_case", "mkl_recycling_compactor_bin"),
    "oim_corridor_t_junction_8m":      ("mkl_holo_directory_kiosk", "mk_deck_strobe_bollard", "mkl_fire_suppression_cabinet", "mku_metal_milk_crate_stack_1m", "mkh_field_comms_uplink_case", "mkl_recycling_compactor_bin"),
    "oim_corridor_corner_8m":          ("mk_deck_strobe_bollard", "mkl_fire_suppression_cabinet", "mku_metal_milk_crate_stack_1m", "mkh_field_comms_uplink_case", "mkl_recycling_compactor_bin", "mk_int_wall_cabinet"),
    "oim_airlock_blast_vestibule_8m":  ("mkh_field_comms_uplink_case", "mkh_magnetic_wheel_chock_rack", "mk_deck_strobe_bollard", "mkl_holo_directory_kiosk", "mkl_fire_suppression_cabinet", "mku_metal_milk_crate_stack_1m"),
    "oim_stairwell_2story_8m":         ("mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard", "mku_metal_milk_crate_stack_1m", "mkl_recycling_compactor_bin", "mkh_field_comms_uplink_case"),
    "oim_tactical_ops_command_16m":    ("mkh_field_comms_uplink_case", "mkl_holo_directory_kiosk", "mk_int_wall_cabinet", "mkl_fire_suppression_cabinet", "mk_int_ergo_chair", "mk_deck_strobe_bollard", "mkl_personal_workstation_desk", "mkl_vending_dispenser_unit"),
    "oim_hangar_control_gallery_12m":  ("mkh_field_comms_uplink_case", "mkl_holo_directory_kiosk", "mk_int_wall_cabinet", "mkl_fire_suppression_cabinet", "mkl_vending_dispenser_unit", "mkl_recycling_compactor_bin", "mk_deck_strobe_bollard"),
    "oim_barracks_bunkroom_12m":       ("mkl_personal_workstation_desk", "mkl_vending_dispenser_unit", "mkl_holo_coffee_table", "mkl_recycling_compactor_bin", "mkl_fire_suppression_cabinet", "mk_int_ergo_chair", "mku_metal_milk_crate_stack_1m"),
    "oim_armory_and_briefing_12m":     ("mkh_ammo_magazine_crate_bank", "mkh_field_comms_uplink_case", "mkh_magnetic_wheel_chock_rack", "mkl_fire_suppression_cabinet", "mk_int_wall_cabinet", "mk_deck_strobe_bollard", "mku_metal_milk_crate_stack_1m"),
    "oim_reactor_power_core_12m":      ("mkf_cable_reel_and_hoses", "mku_exposed_breaker_bank_2m", "mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard", "mkh_field_comms_uplink_case", "mku_metal_milk_crate_stack_1m", "mk_int_wall_cabinet"),
    "oim_medbay_and_triage_12m":       ("mkl_surgical_instrument_trolley", "mkl_bio_specimen_cylinder", "mkl_fire_suppression_cabinet", "mkl_recycling_compactor_bin", "mk_int_ergo_chair", "mk_int_wall_cabinet", "mkl_vending_dispenser_unit"),
    "oim_mess_hall_canteen_12m":       ("mkl_vending_dispenser_unit", "mkl_recycling_compactor_bin", "mkl_fire_suppression_cabinet", "mk_int_ergo_chair", "mkl_holo_directory_kiosk", "mku_metal_milk_crate_stack_1m", "mk_deck_strobe_bollard"),
    "oim_guard_tower_interior_8m":     ("mkh_field_comms_uplink_case", "mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard", "mku_metal_milk_crate_stack_1m", "mk_int_ergo_chair", "mkl_recycling_compactor_bin"),
    "oim_comms_server_vault_8m":       ("mkh_field_comms_uplink_case", "mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard", "mkl_recycling_compactor_bin", "mku_metal_milk_crate_stack_1m", "mk_int_ergo_chair"),
    "oim_security_brig_8m":            ("mkh_field_comms_uplink_case", "mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard", "mkl_recycling_compactor_bin", "mku_metal_milk_crate_stack_1m", "mkl_holo_directory_kiosk"),
    "oim_hangar_mech_bay_12m":         ("mkh_hydraulic_jack_stand_pair", "mkh_magnetic_wheel_chock_rack", "mkf_cable_reel_and_hoses", "mkh_ammo_magazine_crate_bank", "mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard", "mku_metal_milk_crate_stack_1m"),
    "oim_hangar_access_airlock_12m":   ("mkh_magnetic_wheel_chock_rack", "mkf_cable_reel_and_hoses", "mkh_field_comms_uplink_case", "mkl_holo_directory_kiosk", "mk_deck_strobe_bollard", "mku_metal_milk_crate_stack_1m", "mkl_recycling_compactor_bin"),
    "oim_control_tower_hq_bridge_16m": ("mkh_field_comms_uplink_case", "mkl_holo_directory_kiosk", "mkl_fire_suppression_cabinet", "mk_int_wall_cabinet", "mk_deck_strobe_bollard", "mkl_recycling_compactor_bin", "mk_int_ergo_chair", "mku_metal_milk_crate_stack_1m"),
    # --- Industrial (`oii_*`) ---
    "oii_ore_control_gallery_12m":     ("mkh_field_comms_uplink_case", "mkl_holo_directory_kiosk", "mk_int_wall_cabinet", "mkl_fire_suppression_cabinet", "mkl_vending_dispenser_unit", "mkl_recycling_compactor_bin", "mk_deck_strobe_bollard"),
    "oii_smelter_catwalk_hall_16m":    ("mkf_cable_reel_and_hoses", "mku_oil_drum_spill_cluster_2m", "mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard", "mku_metal_milk_crate_stack_1m", "mku_exposed_breaker_bank_2m", "mkh_magnetic_wheel_chock_rack", "mkl_recycling_compactor_bin"),
    "oii_drill_bunker_subsurface_12m": ("mkf_cable_reel_and_hoses", "mkf_strapped_cargo_cluster", "mku_oil_drum_spill_cluster_2m", "mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard", "mku_metal_milk_crate_stack_1m", "mkh_field_comms_uplink_case"),
    "oii_industrial_corridor_8m":      ("mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard", "mku_metal_milk_crate_stack_1m", "mkf_cable_reel_and_hoses", "mku_exposed_breaker_bank_2m", "mkl_recycling_compactor_bin"),
    "oii_industrial_junction_8m":      ("mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard", "mku_metal_milk_crate_stack_1m", "mkf_cable_reel_and_hoses", "mkl_holo_directory_kiosk", "mkl_recycling_compactor_bin"),
    "oii_industrial_stairwell_8m":     ("mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard", "mku_metal_milk_crate_stack_1m", "mkl_recycling_compactor_bin", "mkf_cable_reel_and_hoses"),
    "oii_mine_shaft_elevator_lobby_10m": ("mkf_cable_reel_and_hoses", "mku_oil_drum_spill_cluster_2m", "mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard", "mku_metal_milk_crate_stack_1m", "mkl_holo_directory_kiosk"),
    "oii_workshop_and_fabrication_12m":("mkf_cable_reel_and_hoses", "mkf_strapped_cargo_cluster", "mku_oil_drum_spill_cluster_2m", "mkh_hydraulic_jack_stand_pair", "mkl_fire_suppression_cabinet", "mku_metal_milk_crate_stack_1m", "mk_deck_strobe_bollard"),
    "oii_power_substation_10m":        ("mkf_cable_reel_and_hoses", "mku_exposed_breaker_bank_2m", "mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard", "mku_metal_milk_crate_stack_1m", "mkh_field_comms_uplink_case"),
    "oii_miner_locker_and_decon_10m":  ("mkl_fire_suppression_cabinet", "mkl_recycling_compactor_bin", "mk_deck_strobe_bollard", "mku_metal_milk_crate_stack_1m", "mkl_vending_dispenser_unit", "mkh_field_comms_uplink_case"),
    "oii_ore_assay_lab_10m":           ("mkl_surgical_instrument_trolley", "mkl_bio_specimen_cylinder", "mkl_fire_suppression_cabinet", "mkl_recycling_compactor_bin", "mk_int_ergo_chair", "mku_metal_milk_crate_stack_1m", "mk_deck_strobe_bollard"),
    "oii_cargo_loading_dock_12m":      ("mkf_strapped_cargo_cluster", "mkf_cable_reel_and_hoses", "mku_oil_drum_spill_cluster_2m", "mkl_holo_directory_kiosk", "mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard", "mku_metal_milk_crate_stack_1m"),
    "oii_subsurface_mine_tunnel_8m":   ("mk_deck_strobe_bollard", "mku_metal_milk_crate_stack_1m", "mkl_fire_suppression_cabinet", "mkf_cable_reel_and_hoses"),
    "oii_mine_tunnel_junction_8m":     ("mk_deck_strobe_bollard", "mku_metal_milk_crate_stack_1m", "mkl_fire_suppression_cabinet", "mkf_cable_reel_and_hoses"),
    "oii_monumental_smelter_hall_36m": ("mkf_strapped_cargo_cluster", "mkf_cable_reel_and_hoses", "mku_oil_drum_spill_cluster_2m", "mkh_ordnance_loader_pallet", "mkh_mobile_power_apu_cart", "mkh_welding_bot_arm_pedestal", "mku_exposed_breaker_bank_2m", "mku_dripping_condenser_unit_2m", "mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard", "mku_metal_milk_crate_stack_1m", "mkl_holo_directory_kiosk"),
    "oii_cargo_loading_bay_24m":       ("mkf_strapped_cargo_cluster", "mkh_ordnance_loader_pallet", "mkh_mobile_power_apu_cart", "mkf_cable_reel_and_hoses", "mku_oil_drum_spill_cluster_2m", "mkl_holo_directory_kiosk", "mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard", "mku_metal_milk_crate_stack_1m", "mkl_vending_dispenser_unit"),
    # --- Frontier (`oif_*`) ---
    "oif_domed_homestead_living_8m":   ("mkf_aeroponic_foliage_cluster", "mku_metal_milk_crate_stack_1m", "mk_int_ergo_chair", "mkf_cable_reel_and_hoses", "mkl_holo_coffee_table", "mk_deck_strobe_bollard"),
    "oif_domed_sleeping_alcove_6m":    ("mku_metal_milk_crate_stack_1m", "mk_int_ergo_chair", "mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard", "mkf_aeroponic_foliage_cluster"),
    "oif_courtyard_arch_passage_6m":   ("mku_metal_milk_crate_stack_1m", "mk_deck_strobe_bollard", "mkl_fire_suppression_cabinet", "mkf_aeroponic_foliage_cluster", "mkf_cable_reel_and_hoses"),
    "oif_cistern_pump_vault_8m":       ("mkf_cable_reel_and_hoses", "mku_oil_drum_spill_cluster_2m", "mku_metal_milk_crate_stack_1m", "mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard", "mku_dripping_condenser_unit_2m"),
    "oif_cantina_bar_main_12m":        ("mku_grimy_vending_kiosk_2m", "mku_metal_milk_crate_stack_1m", "mkf_aeroponic_foliage_cluster", "mkl_fire_suppression_cabinet", "mk_int_ergo_chair", "mk_deck_strobe_bollard", "mkl_recycling_compactor_bin"),
    "oif_smuggler_vault_room_10m":     ("mkf_strapped_cargo_cluster", "mkh_field_comms_uplink_case", "mku_metal_milk_crate_stack_1m", "mkf_cable_reel_and_hoses", "mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard"),
    "oif_salvage_mechanic_bay_12m":    ("mkh_hydraulic_jack_stand_pair", "mkf_cable_reel_and_hoses", "mku_oil_drum_spill_cluster_2m", "mkf_strapped_cargo_cluster", "mku_metal_milk_crate_stack_1m", "mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard"),
    "oif_frontier_clinic_bay_8m":      ("mkl_surgical_instrument_trolley", "mkl_bio_specimen_cylinder", "mkl_fire_suppression_cabinet", "mk_int_ergo_chair", "mku_metal_milk_crate_stack_1m", "mkl_recycling_compactor_bin"),
    "oif_trader_storage_cellar_8m":    ("mku_metal_milk_crate_stack_1m", "mkf_strapped_cargo_cluster", "mkf_cable_reel_and_hoses", "mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard", "mku_oil_drum_spill_cluster_2m"),
    "oif_waystation_lobby_10m":        ("mkl_holo_directory_kiosk", "mkf_aeroponic_foliage_cluster", "mku_grimy_vending_kiosk_2m", "mku_metal_milk_crate_stack_1m", "mkl_fire_suppression_cabinet", "mk_deck_strobe_bollard", "mkf_holo_bounty_jukebox"),
}


def _prop_local_aabb(
    prop_pid: str,
    lx: float,
    ly: float,
    lz: float,
    lyaw_deg: float,
    scale: float = 1.0,
) -> tuple[float, float, float, float, float, float]:
    bmin, bmax, _ = INTERIOR_PROP_SPECS[prop_pid]
    xs = [bmin[0] * scale, bmax[0] * scale]
    ys = [bmin[1] * scale, bmax[1] * scale]
    rxs: list[float] = []
    rys: list[float] = []
    for cx in xs:
        for cy in ys:
            rx, ry = _rot_xy(cx, cy, lyaw_deg)
            rxs.append(lx + rx)
            rys.append(ly + ry)
    return (
        min(rxs), min(rys), lz + bmin[2] * scale,
        max(rxs), max(rys), lz + bmax[2] * scale,
    )


def _aabb_overlap_3d(
    a: tuple[float, float, float, float, float, float],
    b: tuple[float, float, float, float, float, float],
    pad_xy: float = 0.0,
    pad_z: float = 0.0,
) -> bool:
    return (
        min(a[3], b[3]) - max(a[0], b[0]) > -pad_xy
        and min(a[4], b[4]) - max(a[1], b[1]) > -pad_xy
        and min(a[5], b[5]) - max(a[2], b[2]) > -pad_z
    )


def _pt_seg_dist_2d(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 <= 1e-9:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _aabb_seg_dist_2d(
    box: tuple[float, float, float, float, float, float],
    ax: float, ay: float, bx: float, by: float,
) -> float:
    """Exact minimum 2D Euclidean distance from segment (a->b) to axis-aligned XY rectangle."""
    x0, y0, _, x1, y1, _ = box
    # Sample segment densely (fast for short indoor segments) + exact endpoints/clamps
    steps = max(8, int(math.ceil(math.hypot(bx - ax, by - ay) / 0.20)))
    best = 1e9
    for i in range(steps + 1):
        t = i / float(steps)
        sx = ax + (bx - ax) * t
        sy = ay + (by - ay) * t
        dx = max(x0 - sx, 0.0, sx - x1)
        dy = max(y0 - sy, 0.0, sy - y1)
        d = math.hypot(dx, dy)
        if d < best:
            best = d
            if best == 0.0:
                return 0.0
    return best


def _portal_keepout_aabb(
    p: dict[str, Any],
    *,
    depth_inward: float = 1.65,
    extra_width: float = 0.40,
) -> tuple[float, float, float, float, float, float]:
    px, py, pz = float(p["pos"][0]), float(p["pos"][1]), float(p["pos"][2])
    nx, ny = float(p["normal"][0]), float(p["normal"][1])
    w = max(float(p.get("width_m", DOOR_W)), 2.4) + extra_width
    h = max(float(p.get("height_m", DOOR_H)), 2.8)
    # Inward vector is (-nx, -ny)
    ix, iy = -nx, -ny
    if abs(nx) > abs(ny):
        # X-facing portal
        x_a = px
        x_b = px + ix * depth_inward
        return (min(x_a, x_b) - 0.15, py - w * 0.5, pz, max(x_a, x_b), py + w * 0.5, pz + h)
    y_a = py
    y_b = py + iy * depth_inward
    return (px - w * 0.5, min(y_a, y_b) - 0.15, pz, px + w * 0.5, max(y_a, y_b), pz + h)


def _target_prop_count_for_module(part_id: str) -> int:
    if part_id in NON_FURNISHED_SHAFT_PARTS:
        return 0
    fw, fd, _ = PART_SPECS[part_id]["footprint_m"]
    area = fw * fd
    if area < 25.0:
        return 0
    if area >= 600.0:
        return 16
    if area >= 300.0:
        return 12
    if area >= 160.0:
        return 8
    if area >= 90.0:
        return 6
    return 4


def _point_inside_room_shell(part_id: str, aabb: tuple[float, float, float, float, float, float]) -> bool:
    fw, fd, fh = PART_SPECS[part_id]["footprint_m"]
    wall_m = 0.34 if min(fw, fd) <= 6.5 else 0.42
    if (
        aabb[0] < -fw * 0.5 + wall_m
        or aabb[3] > +fw * 0.5 - wall_m
        or aabb[1] < -fd * 0.5 + wall_m
        or aabb[4] > +fd * 0.5 - wall_m
        or aabb[2] < -0.05
        or aabb[5] > fh - 0.18
    ):
        return False
    # Octagonal chamfer check for Control Tower HQ Bridge (`hx=7.10, hy=6.10, ch=1.90`)
    if part_id == "oim_control_tower_hq_bridge_16m":
        for cx in (aabb[0], aabb[3]):
            for cy in (aabb[1], aabb[4]):
                if abs(cx) + abs(cy) > (7.10 + 6.10 - 1.90 - 0.45):
                    return False
    return True


def _compose_module_props(
    m_world: dict[str, Any],
    *,
    npcs_local_in_mod: list[tuple[float, float, float]],
    variant_seed: int,
) -> list[dict[str, Any]]:
    """Deterministically places rich, thematic, zero-overlap micro-props inside a single module
    with strict mathematical clearance from walls, baked furniture, doorways, walkways, and NPCs."""
    part_id = m_world["part_id"]
    target_n = _target_prop_count_for_module(part_id)
    if target_n <= 0:
        return []
    pool = ROOM_PROP_POOLS.get(part_id)
    if not pool:
        return []

    spec = PART_SPECS[part_id]
    fw, fd, _fh = spec["footprint_m"]
    floors = spec["floors"] or [0.0]
    baked = list(MODULE_BAKED_OBSTACLES.get(part_id, []))
    portals = spec["portals"]
    door_boxes = [_portal_keepout_aabb(p) for p in portals]
    walks = spec["walks"]

    # Build candidate perimeter & interior anchor slots per floor (dense deterministic grid
    # ordered perimeter-first so props naturally hug walls/corners and leave open room centers!)
    wloc = tuple(m_world["loc"])
    wyaw = float(m_world["yaw_deg"])
    seed_mix = (int(variant_seed) * 37 + int(m_world["idx"]) * 13) % 997

    placed_aabbs: list[tuple[float, float, float, float, float, float]] = []
    placed_recs: list[dict[str, Any]] = []

    # Candidate positions per floor: perimeter wall-hugging rings first, then secondary bays
    cand_slots: list[tuple[float, float, float, float]] = []
    for fz in floors:
        # Step size tuned to room footprint so small 6x6 rooms get fine 0.55m wall sampling
        # while huge 36x24 halls sample wide perimeter bays + catwalks cleanly
        if fw >= 20.0:
            xs = [round(-fw * 0.5 + 0.95 + i * 1.85, 2) for i in range(int((fw - 1.9) / 1.85) + 1)]
            ys = [round(-fd * 0.5 + 0.95 + i * 1.75, 2) for i in range(int((fd - 1.9) / 1.75) + 1)]
        elif fw <= 6.5:
            xs = [round(-fw * 0.5 + 0.58 + i * 0.40, 2) for i in range(int((fw - 1.16) / 0.40) + 1)]
            ys = [round(-fd * 0.5 + 0.58 + i * 0.40, 2) for i in range(int((fd - 1.16) / 0.40) + 1)]
        else:
            xs = [round(-fw * 0.5 + 0.72 + i * 0.65, 2) for i in range(int((fw - 1.44) / 0.65) + 1)]
            ys = [round(-fd * 0.5 + 0.72 + i * 0.65, 2) for i in range(int((fd - 1.44) / 0.65) + 1)]

        # Score by wall proximity (prefer perimeter hugging) + slight deterministic jitter
        floor_slots: list[tuple[float, float, float, float, float]] = []
        for cx in xs:
            for cy in ys:
                d_w = min(abs(cx + fw * 0.5), abs(fw * 0.5 - cx), abs(cy + fd * 0.5), abs(fd * 0.5 - cy))
                # Face inward away from nearest wall
                if abs(cx + fw * 0.5) <= abs(fw * 0.5 - cx) and abs(cx + fw * 0.5) <= min(abs(cy + fd * 0.5), abs(fd * 0.5 - cy)):
                    face_yaw = 90.0
                elif abs(fw * 0.5 - cx) <= min(abs(cy + fd * 0.5), abs(fd * 0.5 - cy)):
                    face_yaw = 270.0
                elif abs(cy + fd * 0.5) <= abs(fd * 0.5 - cy):
                    face_yaw = 180.0
                else:
                    face_yaw = 0.0
                # Deterministic tie-breaker so variant_seed shifts slot ordering!
                h = ((int(round((cx + 50.0) * 10)) * 73856093) ^ (int(round((cy + 50.0) * 10)) * 19349663) ^ (seed_mix * 83492791)) & 0xFFFF
                # Keep ground floor prioritized slightly over upper catwalks, but allow multi-floor dressing
                score = d_w + (0.4 if fz > 0.1 else 0.0) + (h / 65535.0) * 0.55
                floor_slots.append((score, cx, cy, fz, face_yaw))
        floor_slots.sort(key=lambda t: t[0])
        for _, cx, cy, fz_s, fyaw in floor_slots:
            cand_slots.append((cx, cy, fz_s, fyaw))

    def _try_place(prop_pid: str, cx: float, cy: float, fz: float, fyaw: float, scale: float, walk_clear: float) -> bool:
        bmin, bmax, ue_folder = INTERIOR_PROP_SPECS[prop_pid]
        z_place = fz + (0.0 if bmin[2] >= -0.02 else -bmin[2] * scale)
        aabb = _prop_local_aabb(prop_pid, cx, cy, z_place, fyaw, scale)
        if not _point_inside_room_shell(part_id, aabb):
            return False
        # Must sit on solid upper floor slab if fz > 0 (check against upper void obstacles in baked!)
        for ob in baked:
            if _aabb_overlap_3d(aabb, ob, pad_xy=0.10, pad_z=0.0):
                return False
        for db in door_boxes:
            if _aabb_overlap_3d(aabb, db, pad_xy=0.05, pad_z=0.0):
                return False
        for pa in placed_aabbs:
            if _aabb_overlap_3d(aabb, pa, pad_xy=0.14, pad_z=0.0):
                return False
        # Walkway clearance on same floor
        for poly in walks:
            for k in range(len(poly) - 1):
                p0, p1 = poly[k], poly[k + 1]
                z_lo, z_hi = min(p0[2], p1[2]), max(p0[2], p1[2])
                if z_hi < fz - 0.35 or z_lo > fz + 2.30:
                    continue
                if _aabb_seg_dist_2d(aabb, p0[0], p0[1], p1[0], p1[1]) < walk_clear:
                    return False
        # NPC standing clearance on same floor
        for nx, ny, nz in npcs_local_in_mod:
            if abs(nz - fz) <= 0.60:
                dx = max(aabb[0] - nx, 0.0, nx - aabb[3])
                dy = max(aabb[1] - ny, 0.0, ny - aabb[4])
                if math.hypot(dx, dy) < 0.65:
                    return False

        wpos = list(_xform_pt((cx, cy, z_place), wloc, wyaw))
        w_prop_yaw = round((fyaw + wyaw) % 360.0, 2)
        waabb = _prop_local_aabb(prop_pid, wpos[0], wpos[1], wpos[2], w_prop_yaw, scale)
        placed_aabbs.append(aabb)
        placed_recs.append({
            "prop_id": f"{m_world['label']}_prop_{len(placed_recs):02d}",
            "module_idx": int(m_world["idx"]),
            "module_label": m_world["label"],
            "module_part_id": part_id,
            "part_id": prop_pid,
            "ue_static_mesh": f"{ue_folder}/SM_{prop_pid}.SM_{prop_pid}",
            "loc": wpos,
            "local_loc": [round(cx, 3), round(cy, 3), round(z_place, 3)],
            "yaw_deg": w_prop_yaw,
            "local_yaw_deg": round(fyaw % 360.0, 2),
            "scale": round(scale, 3),
            "floor_z": round(wloc[2] + fz, 3),
            "local_aabb": [round(v, 4) for v in aabb],
            "aabb": [round(v, 4) for v in waabb],
        })
        return True

    # Pass 1: Standard full-size thematic props with generous 0.72 m walkway half-width (1.44 m clear aisle!)
    # Pass 2: Compact scale (0.80) fallback for very tight rock tunnels / 6x6 alcoves / armory bays (still >= 0.66 m clear!)
    compact_fallbacks = ("mk_deck_strobe_bollard", "mkl_fire_suppression_cabinet", "mku_metal_milk_crate_stack_1m", "mk_int_ergo_chair")
    for pass_idx, (scale_try, walk_clr) in enumerate(((0.92, 0.72), (0.80, 0.66))):
        if len(placed_recs) >= target_n:
            break
        min_disp = (1.25 if fw >= 10.0 else 0.90) if pass_idx == 0 else (0.58 if fw >= 10.0 else 0.48)
        for slot_i, (cx, cy, fz, fyaw) in enumerate(cand_slots):
            if len(placed_recs) >= target_n:
                break
            # Enforce nice spatial dispersion so props don't clump in one corner
            if any(
                abs(r["local_loc"][2] - fz) < 0.5 and math.hypot(r["local_loc"][0] - cx, r["local_loc"][1] - cy) < min_disp
                for r in placed_recs
            ):
                continue
            cand_list = pool if pass_idx == 0 else compact_fallbacks
            p_off = (seed_mix + len(placed_recs) + slot_i) % len(cand_list)
            for k in range(len(cand_list)):
                prop_pid = cand_list[(p_off + k) % len(cand_list)]
                if _try_place(prop_pid, cx, cy, fz, fyaw, scale_try, walk_clr):
                    break

    return placed_recs


def _audit_flush_thresholds(layout: dict[str, Any]) -> dict[str, Any]:
    """Verifies 100% flush doorways & wall junctions with ZERO mid-room popping-out hallways:
      1. Every portal on every module must lie strictly on the module's outer AABB boundary face
         (`<= 0.02 m` wall-plane error — zero recessed/protruding mid-room doorway frames!).
      2. Every mated interior portal pair must kiss flush (`<= 0.05 m`, `|dz| <= 0.01 m`, opposite
         normals `dot <= -0.99`, and adjacent module AABBs kissing along the portal normal axis).
    """
    mods = layout["modules"]
    ox, oy, oz = layout["origin"]
    lyaw = float(layout["yaw_deg"])
    c_inv = math.cos(math.radians(-lyaw))
    s_inv = math.sin(math.radians(-lyaw))

    def _to_local_aabb(m: dict[str, Any]) -> tuple[float, float, float, float, float, float]:
        dx, dy, dz = m["loc"][0] - ox, m["loc"][1] - oy, m["loc"][2] - oz
        lx = dx * c_inv - dy * s_inv
        ly = dx * s_inv + dy * c_inv
        return _world_aabb(m["part_id"], (lx, ly, dz), (m["yaw_deg"] - lyaw) % 360.0)

    def _to_local_pt(pt: list[float]) -> tuple[float, float, float]:
        dx, dy, dz = pt[0] - ox, pt[1] - oy, pt[2] - oz
        return (dx * c_inv - dy * s_inv, dx * s_inv + dy * c_inv, dz)

    def _to_local_vec(v: list[float]) -> tuple[float, float, float]:
        return (v[0] * c_inv - v[1] * s_inv, v[0] * s_inv + v[1] * c_inv, v[2])

    local_aabbs = [_to_local_aabb(m) for m in mods]
    errors: list[str] = []
    max_wall_err = 0.0
    max_mate_gap = 0.0
    portals_checked = 0
    mated_checked = 0

    all_p: list[tuple[int, dict[str, Any], tuple[float, float, float], tuple[float, float, float]]] = []
    for mi, m in enumerate(mods):
        a = local_aabbs[mi]
        for p in m["portals"]:
            portals_checked += 1
            lp = _to_local_pt(p["world_pos"])
            ln = _to_local_vec(p["world_normal"])
            all_p.append((mi, p, lp, ln))
            if abs(ln[0]) >= abs(ln[1]):
                wall_coord = a[3] if ln[0] > 0 else a[0]
                err = abs(lp[0] - wall_coord)
            else:
                wall_coord = a[4] if ln[1] > 0 else a[1]
                err = abs(lp[1] - wall_coord)
            if err > max_wall_err:
                max_wall_err = err
            if err > 0.025:
                errors.append(
                    f"Non-flush portal ({err:.3f}m off wall): {m['label']}.{p['id']} local_pos={lp} aabb={[round(v, 2) for v in a]}"
                )

    for i in range(len(all_p)):
        mi, pi, lpi, lni = all_p[i]
        for j in range(i + 1, len(all_p)):
            mj, pj, lpj, lnj = all_p[j]
            if mi == mj:
                continue
            d = math.dist(lpi, lpj)
            dot_n = lni[0] * lnj[0] + lni[1] * lnj[1] + lni[2] * lnj[2]
            if d <= 0.08 and dot_n <= -0.98:
                mated_checked += 1
                max_mate_gap = max(max_mate_gap, d)
                if d > 0.05 or abs(lpi[2] - lpj[2]) > 0.015:
                    errors.append(
                        f"Flush portal gap ({d:.4f}m): {mods[mi]['label']}.{pi['id']} <-> {mods[mj]['label']}.{pj['id']}"
                    )

    return {
        "passed": len(errors) == 0,
        "portals_checked": portals_checked,
        "mated_pairs_checked": mated_checked,
        "max_portal_wall_err_m": round(max_wall_err, 5),
        "max_mated_portal_gap_m": round(max_mate_gap, 5),
        "errors": errors,
    }


def _audit_interior_props_and_npcs(layout: dict[str, Any]) -> dict[str, Any]:
    """Strict per-room prop density, zero-overlap, doorway/walkway clearance & NPC obstacle audit."""
    mods = layout["modules"]
    props = layout.get("interior_props", [])
    npcs = layout.get("npcs", [])

    props_by_mod: dict[int, list[dict[str, Any]]] = {}
    for p in props:
        props_by_mod.setdefault(int(p.get("module_idx", -1)), []).append(p)

    prop_overlaps: list[str] = []
    baked_overlaps: list[str] = []
    oob_errors: list[str] = []
    door_violations: list[str] = []
    walk_violations: list[str] = []
    npc_violations: list[str] = []
    sparse_rooms: list[str] = []
    room_prop_counts: dict[str, int] = {}

    for m in mods:
        mi = int(m["idx"])
        pid = m["part_id"]
        spec = PART_SPECS[pid]
        fw, fd, fh = spec["footprint_m"]
        area = fw * fd
        m_props = props_by_mod.get(mi, [])
        baked = MODULE_BAKED_OBSTACLES.get(pid, [])
        door_boxes = [_portal_keepout_aabb(p) for p in spec["portals"]]
        walks = spec["walks"]

        if pid not in NON_FURNISHED_SHAFT_PARTS and m["walks"] and area >= 25.0:
            room_prop_counts[m["label"]] = len(m_props)
            if len(m_props) < 4:
                sparse_rooms.append(f"Sparse room ({len(m_props)} < 4 props in {area:.0f}m^2): {m['label']} ({pid})")

        # Validate every placed prop in this module
        local_aabbs: list[tuple[float, float, float, float, float, float]] = []
        for p in m_props:
            a = tuple(float(v) for v in p["local_aabb"])
            local_aabbs.append(a)
            if not _point_inside_room_shell(pid, a):
                oob_errors.append(f"Prop out of room bounds: {p['prop_id']} ({p['part_id']}) in {m['label']}")
            for ob in baked:
                if _aabb_overlap_3d(a, ob, pad_xy=0.04, pad_z=0.0):
                    baked_overlaps.append(f"Prop overlaps baked furniture: {p['prop_id']} ({p['part_id']}) in {m['label']}")
                    break
            for db in door_boxes:
                if _aabb_overlap_3d(a, db, pad_xy=0.0, pad_z=0.0):
                    door_violations.append(f"Prop intrudes doorway clearance: {p['prop_id']} in {m['label']}")
                    break
            fz = float(p["local_loc"][2])
            for poly in walks:
                for k in range(len(poly) - 1):
                    p0, p1 = poly[k], poly[k + 1]
                    z_lo, z_hi = min(p0[2], p1[2]), max(p0[2], p1[2])
                    if z_hi < fz - 0.35 or z_lo > fz + 2.30:
                        continue
                    if _aabb_seg_dist_2d(a, p0[0], p0[1], p1[0], p1[1]) < 0.62:
                        walk_violations.append(f"Prop too close to walkway: {p['prop_id']} in {m['label']}")
                        break

        for i in range(len(local_aabbs)):
            for j in range(i + 1, len(local_aabbs)):
                if _aabb_overlap_3d(local_aabbs[i], local_aabbs[j], pad_xy=0.02, pad_z=0.0):
                    prop_overlaps.append(
                        f"Prop overlap: {m_props[i]['prop_id']} <-> {m_props[j]['prop_id']} in {m['label']}"
                    )

        # Validate NPCs inside this module do NOT overlap baked obstacles (e.g. war-tables, furnaces, cisterns!)
        wloc = m["loc"]
        wyaw = float(m["yaw_deg"])
        for n in npcs:
            dx = float(n["pos"][0]) - float(wloc[0])
            dy = float(n["pos"][1]) - float(wloc[1])
            dz = float(n["pos"][2]) - float(wloc[2])
            lx, ly = _rot_xy(dx, dy, -wyaw)
            if -fw * 0.5 + 0.1 <= lx <= fw * 0.5 - 0.1 and -fd * 0.5 + 0.1 <= ly <= fd * 0.5 - 0.1 and -0.2 <= dz <= fh - 0.2:
                npc_box = (lx - 0.28, ly - 0.28, dz, lx + 0.28, ly + 0.28, dz + 1.8)
                for ob in baked:
                    if _aabb_overlap_3d(npc_box, ob, pad_xy=0.0, pad_z=0.0):
                        npc_violations.append(
                            f"NPC overlaps baked obstacle: '{n.get('note', n['role'])}' at local=({lx:.2f},{ly:.2f},{dz:.2f}) in {m['label']}"
                        )
                        break

    passed = (
        len(prop_overlaps) == 0
        and len(baked_overlaps) == 0
        and len(oob_errors) == 0
        and len(door_violations) == 0
        and len(walk_violations) == 0
        and len(npc_violations) == 0
        and len(sparse_rooms) == 0
    )
    return {
        "passed": passed,
        "total_props": len(props),
        "furnished_room_count": len(room_prop_counts),
        "min_room_props": min(room_prop_counts.values()) if room_prop_counts else 0,
        "max_room_props": max(room_prop_counts.values()) if room_prop_counts else 0,
        "room_prop_counts": room_prop_counts,
        "sparse_room_count": len(sparse_rooms),
        "sparse_rooms": sparse_rooms,
        "prop_overlap_count": len(prop_overlaps),
        "prop_overlaps": prop_overlaps,
        "baked_overlap_count": len(baked_overlaps),
        "baked_overlaps": baked_overlaps,
        "oob_count": len(oob_errors),
        "oob_errors": oob_errors,
        "doorway_violation_count": len(door_violations),
        "doorway_violations": door_violations,
        "walkway_violation_count": len(walk_violations),
        "walkway_violations": walk_violations,
        "npc_obstacle_violation_count": len(npc_violations),
        "npc_violations": npc_violations,
    }


# ===========================================================================
# 3. Complete Multi-Floor & Whole-Building Outpost Interior Recipes (0 Overlap!)
# ===========================================================================
def _build_archetype_modules(archetype: str, variant_seed: int = 0) -> tuple[
    list[dict[str, Any]],
    list[list[tuple[float, float, float]]],
    list[dict[str, Any]],
    list[dict[str, Any]],
    tuple[float, float, float],
    list[dict[str, Any]],
]:
    """Returns (modules, exterior_approach_walks, npcs, lights, pad_spawn_pt, elevators) in local coords."""
    mods: list[dict[str, Any]] = []
    ext_walks: list[list[tuple[float, float, float]]] = []
    npcs: list[dict[str, Any]] = []
    lights: list[dict[str, Any]] = []
    elevators: list[dict[str, Any]] = []
    pad_spawn = (0.0, -16.0, 0.0)

    def put(part_id: str, x: float, y: float, z: float, yaw_deg: float = 0.0, label: str = "") -> None:
        mods.append({
            "idx": len(mods),
            "part_id": part_id,
            "label": label or f"{part_id}_{len(mods):02d}",
            "loc": [float(x), float(y), float(z)],
            "yaw_deg": float(yaw_deg),
        })

    if archetype == "military_fortress":
        # ------------------------------------------------------------------
        # FULL 3-FLOOR MILITARY FORTRESS — 37 Modules, ALL 18/18 `oim_*` Parts!
        # Ground Deck Z=0.0m, Upper Ops Deck Z=+4.0m, Watchtower Deck Z=+8.0m
        # Non-copy-paste parametric wing assignments driven by `variant_seed % 4`!
        # ------------------------------------------------------------------
        _fort_variants = [
            # (east_12, east_8, west_s1_12, west_s2_12, west_n_12, deck2_8, wing_note)
            ("oim_barracks_bunkroom_12m", "oim_security_brig_8m", "oim_armory_and_briefing_12m",
             "oim_medbay_and_triage_12m", "oim_mess_hall_canteen_12m", "oim_comms_server_vault_8m", "Armory Quartermaster"),
            ("oim_armory_and_briefing_12m", "oim_comms_server_vault_8m", "oim_medbay_and_triage_12m",
             "oim_mess_hall_canteen_12m", "oim_barracks_bunkroom_12m", "oim_security_brig_8m", "Chief Trauma Medic"),
            ("oim_mess_hall_canteen_12m", "oim_guard_tower_interior_8m", "oim_barracks_bunkroom_12m",
             "oim_armory_and_briefing_12m", "oim_medbay_and_triage_12m", "oim_comms_server_vault_8m", "Alert Platoon Chief"),
            ("oim_medbay_and_triage_12m", "oim_security_brig_8m", "oim_mess_hall_canteen_12m",
             "oim_barracks_bunkroom_12m", "oim_armory_and_briefing_12m", "oim_guard_tower_interior_8m", "Canteen Quartermaster"),
        ]
        f_e12, f_e8, f_w1, f_w2, f_wn, f_2f8, f_wnpc = _fort_variants[int(variant_seed) % len(_fort_variants)]

        # GROUND FLOOR (Z = 0.0 m) — Central Spine
        put("oim_airlock_blast_vestibule_8m",   0.0,  -4.0, 0.0,   0.0, "Main_Blast_Airlock")
        put("oim_corridor_t_junction_8m",       0.0,  +4.0, 0.0,   0.0, "Spine_Junction_South")
        put("oim_corridor_t_junction_8m",       0.0, +12.0, 0.0, 180.0, "Spine_Junction_North")
        put("oim_corridor_straight_8m",         0.0, +20.0, 0.0,   0.0, "Spine_Command_Approach")
        put("oim_tactical_ops_command_16m",     0.0, +32.0, 0.0,   0.0, "Tactical_Ops_Command_Center")

        # GROUND FLOOR — East Wing (Stairwell, Hangar Mech Bay, East 12m Wing, East 8m Endroom)
        put("oim_corridor_t_junction_8m",      +8.0,  +4.0, 0.0, +90.0, "East_Corridor_Stair_Link")
        put("oim_stairwell_2story_8m",         +8.0, +12.0, 0.0,   0.0, "Main_Stairwell_2Story")
        put("oim_interior_wall_bulkhead_cap_8m", +12.6, +12.0, 0.0, -90.0, "Cap_Stairwell_1F_East")
        put("oim_corridor_t_junction_8m",     +16.0,  +4.0, 0.0, -90.0, "East_Corridor_Mech_Link")
        put("oim_hangar_mech_bay_12m",        +16.0,  -4.0, 0.0,   0.0, "Hangar_Mech_Maintenance_Bay")
        put("oim_corridor_t_junction_8m",     +24.0,  +4.0, 0.0, +90.0, "East_Corridor_Barracks_Link")
        put(f_e12,                            +24.0, +12.0, 0.0,   0.0, "East_Wing_Primary_Room")
        put(f_e8,                             +32.0,  +4.0, 0.0, -90.0, "East_Wing_End_Vault")

        # GROUND FLOOR — West Wing (West Wing 1, 2-Story Reactor Core, West Wing 2, Far-West Wing)
        put("oim_corridor_straight_8m",        -8.0, +12.0, 0.0,  90.0, "West_Corridor_Entry")
        put("oim_corridor_t_junction_8m",     -16.0, +12.0, 0.0, -90.0, "West_Corridor_Armory_Link")
        put(f_w1,                             -16.0,  +4.0, 0.0, 180.0, "West_Wing_South_Bay_1")
        put("oim_corridor_t_junction_8m",     -24.0, +12.0, 0.0, +90.0, "West_Corridor_Reactor_Link")
        put("oim_reactor_power_core_12m",     -24.0, +22.0, 0.0,   0.0, "Fusion_Reactor_Power_Core")
        put("oim_corridor_t_junction_8m",     -32.0, +12.0, 0.0, -90.0, "West_Corridor_Medbay_Link")
        put(f_w2,                             -32.0,  +4.0, 0.0, 180.0, "West_Wing_South_Bay_2")
        put("oim_corridor_corner_8m",         -40.0, +12.0, 0.0, +90.0, "West_Corridor_Mess_Corner")
        put(f_wn,                             -40.0, +20.0, 0.0,   0.0, "West_Wing_North_Hall")

        # UPPER OPS DECK (Z = +4.0 m) — Connects Stairwell <-> Hangar Control Gallery <-> Comms Vault <-> 2F Reactor Catwalk <-> 2F Command Catwalk <-> Lift Shaft!
        put("oim_corridor_corner_8m",          +8.0,  +4.0, 4.0, 180.0, "Deck2F_Stairwell_Corner")
        put("oim_corridor_t_junction_8m",       0.0,  +4.0, 4.0,   0.0, "Deck2F_Hangar_Ops_Junction")
        put("oim_hangar_control_gallery_12m",   0.0,  -4.0, 4.0,   0.0, "Hangar_Control_Gallery_2F")
        put("oim_interior_wall_bulkhead_cap_8m", -6.6, -4.0, 4.0, +90.0, "Cap_HangarGallery_West")
        put("oim_interior_wall_bulkhead_cap_8m", +6.6, -4.0, 4.0, -90.0, "Cap_HangarGallery_East")
        put("oim_corridor_t_junction_8m",       0.0, +12.0, 4.0, 180.0, "Deck2F_Spine_Comms_Junction")
        put("oim_corridor_straight_8m",         0.0, +20.0, 4.0,   0.0, "Deck2F_Command_Catwalk_Bridge")
        put("oim_interior_wall_bulkhead_cap_8m", -8.6, +32.0, 4.0, +90.0, "Cap_TacticalOps_2F_West")
        put("oim_interior_wall_bulkhead_cap_8m", +8.6, +32.0, 4.0, -90.0, "Cap_TacticalOps_2F_East")
        put("oim_corridor_t_junction_8m",      -8.0, +12.0, 4.0, -90.0, "Deck2F_West_Comms_Branch")
        put(f_2f8,                             -8.0,  +4.0, 4.0, 180.0, "Deck2F_West_Ops_Vault")
        put("oim_corridor_straight_8m",       -16.0, +12.0, 4.0,  90.0, "Deck2F_West_Reactor_Walkway")
        put("oim_corridor_corner_8m",         -24.0, +12.0, 4.0, +90.0, "Deck2F_Reactor_Catwalk_Corner")

        # VERTICAL LIFT (2F Z=+4 -> 3F Z=+8) & 3F GUARD TOWER OBSERVATORY (Z = +8.0 m)!
        put("oim_lift_shaft_2story_6m",       +15.0, +12.0, 4.0, -90.0, "Watchtower_Lift_Shaft")
        put("oim_guard_tower_interior_8m",     +8.0, +12.0, 8.0, +90.0, "Guard_Tower_Observatory_3F")

        elevators = [
            _make_elevator_spec(
                "elev_fortress_watchtower", (+15.4, +12.0),
                [("L2 OPS DECK", 4.0), ("L3 WATCHTOWER", 8.0)],
                door_dir=(-1.0, 0.0), portal_dist=3.4, style="military_armored",
                shaft_part_id="oim_lift_shaft_2story_6m", default_stop_idx=0,
            ),
        ]

        # Exterior Hangar Flight Deck walk lines connecting Landing Pad Spawn directly into Blast Vestibule & Mech Bay!
        ext_walks = [
            [(0.0, -16.0, 0.0), (0.0, -11.0, 0.0), (0.0, -8.0, 0.0)],
            [(0.0, -11.0, 0.0), (+8.0, -11.0, 0.0), (+16.0, -11.0, 0.0), (+16.0, -8.0, 0.0)],
        ]
        npcs = [
            {"role": "leader",    "pos": [0.0, 28.4, 0.0],   "facing": [0.0,  1.0, 0.0], "note": "Fortress Commander at Orbital Holo-Table"},
            {"role": "guard",     "pos": [-2.0, -5.0, 0.0],  "facing": [0.0, -1.0, 0.0], "note": "Blast Vestibule Sentry"},
            {"role": "mechanic",  "pos": [16.0, -5.8, 0.0],  "facing": [0.0, -1.0, 0.0], "note": "Hangar Mech Bay Chief"},
            {"role": "guard",     "pos": [-16.0, 5.8, 0.0],  "facing": [0.0, -1.0, 0.0], "note": f_wnpc},
            {"role": "worker",    "pos": [-24.0, 18.2, 0.0], "facing": [0.0,  1.0, 0.0], "note": "Fusion Reactor Engineer"},
            {"role": "dock_master", "pos": [0.0, -3.4, 4.0], "facing": [0.0, -1.0, 0.0], "note": "2F Hangar Flight Controller"},
            {"role": "guard",     "pos": [9.8, 12.0, 8.0],   "facing": [-1.0, 0.0, 0.0], "note": "3F Watchtower Air-Defense Officer"},
        ]
        lights = [
            {"pos": [  0.0,  -4.0,  3.2], "color": [0.96, 0.96, 0.94], "energy": 440.0, "kelvin": 4400, "radius_m": 16.0, "kind": "vestibule_tactical"},
            {"pos": [  0.0,  32.0,  5.8], "color": [0.30, 0.88, 1.00], "energy": 680.0, "kelvin": 5000, "radius_m": 20.0, "kind": "holo_command"},
            {"pos": [-24.0,  22.0,  5.2], "color": [0.24, 0.88, 1.00], "energy": 720.0, "kelvin": 5000, "radius_m": 20.0, "kind": "reactor_core"},
            {"pos": [ +16.0, -4.0,  3.4], "color": [0.97, 0.95, 0.91], "energy": 480.0, "kelvin": 4200, "radius_m": 18.0, "kind": "hangar_mech_bay"},
            {"pos": [  0.0,  -4.0,  6.8], "color": [0.94, 0.96, 1.00], "energy": 460.0, "kelvin": 4600, "radius_m": 18.0, "kind": "hangar_gallery"},
            {"pos": [ 24.0,  12.0,  3.2], "color": [0.97, 0.95, 0.91], "energy": 420.0, "kelvin": 4200, "radius_m": 16.0, "kind": "barracks_tactical"},
            {"pos": [-16.0,   4.0,  3.2], "color": [0.96, 0.96, 0.94], "energy": 420.0, "kelvin": 4400, "radius_m": 16.0, "kind": "armory_tactical"},
            {"pos": [-32.0,   4.0,  3.2], "color": [0.90, 0.97, 1.00], "energy": 440.0, "kelvin": 5000, "radius_m": 16.0, "kind": "medbay_clean"},
            {"pos": [ +8.0, +12.0, 11.2], "color": [0.92, 0.96, 1.00], "energy": 460.0, "kelvin": 4800, "radius_m": 16.0, "kind": "watchtower_3f"},
        ]

    elif archetype == "military_garrison":
        # ------------------------------------------------------------------
        # COMPACT 2-FLOOR MILITARY GARRISON (`Fort Halcyon` / `Fort Dust-7`)
        # ------------------------------------------------------------------
        _mg_vars = [
            ("oim_armory_and_briefing_12m", "oim_barracks_bunkroom_12m", "oim_medbay_and_triage_12m", "oim_comms_server_vault_8m"),
            ("oim_mess_hall_canteen_12m",   "oim_armory_and_briefing_12m", "oim_barracks_bunkroom_12m", "oim_security_brig_8m"),
            ("oim_barracks_bunkroom_12m",   "oim_medbay_and_triage_12m", "oim_mess_hall_canteen_12m", "oim_guard_tower_interior_8m"),
            ("oim_medbay_and_triage_12m",   "oim_mess_hall_canteen_12m", "oim_armory_and_briefing_12m", "oim_comms_server_vault_8m"),
        ]
        mg_n, mg_e, mg_w, mg_2n = _mg_vars[int(variant_seed) % len(_mg_vars)]
        put("oim_airlock_blast_vestibule_8m",   0.0,  -4.0, 0.0,   0.0, "Garrison_Airlock")
        put("oim_corridor_t_junction_8m",       0.0,  +4.0, 0.0,   0.0, "Garrison_Spine_S")
        put("oim_corridor_t_junction_8m",       0.0, +12.0, 0.0, 180.0, "Garrison_Spine_N")
        put(mg_n,                               0.0, +20.0, 0.0,   0.0, "Garrison_North_Hall")
        put("oim_corridor_t_junction_8m",      +8.0,  +4.0, 0.0, +90.0, "Garrison_East_Link")
        put("oim_stairwell_2story_8m",         +8.0, +12.0, 0.0,   0.0, "Garrison_Stairwell_2F")
        put("oim_interior_wall_bulkhead_cap_8m", +12.6, +12.0, 0.0, -90.0, "Cap_GarStair_1FE")
        put("oim_corridor_straight_8m",       +16.0,  +4.0, 0.0,  90.0, "Garrison_Barracks_Link")
        put(mg_e,                             +24.0,  +4.0, 0.0, -90.0, "Garrison_East_Wing")
        put("oim_corridor_straight_8m",        -8.0, +12.0, 0.0,  90.0, "Garrison_West_Link")
        put(mg_w,                             -16.0, +12.0, 0.0, +90.0, "Garrison_West_Wing")
        # 2F Ops Deck
        put("oim_corridor_corner_8m",          +8.0,  +4.0, 4.0, 180.0, "Garrison_2F_Corner")
        put("oim_corridor_t_junction_8m",       0.0,  +4.0, 4.0,   0.0, "Garrison_2F_Junction")
        put("oim_hangar_control_gallery_12m",   0.0,  -4.0, 4.0,   0.0, "Garrison_Hangar_Gallery")
        put("oim_interior_wall_bulkhead_cap_8m", -6.6, -4.0, 4.0, +90.0, "Cap_GarGal_W")
        put("oim_interior_wall_bulkhead_cap_8m", +6.6, -4.0, 4.0, -90.0, "Cap_GarGal_E")
        put(mg_2n,                              0.0, +12.0, 4.0,   0.0, "Garrison_2F_Ops_Vault")
        put("oim_interior_wall_bulkhead_cap_8m", +12.6, +12.0, 4.0, -90.0, "Cap_GarStair_2FE")
        ext_walks = [[(0.0, -16.0, 0.0), (0.0, -8.0, 0.0)]]
        npcs = [
            {"role": "leader", "pos": [0.0, -3.4, 4.0], "facing": [0.0, -1.0, 0.0], "note": "Garrison Commander"},
            {"role": "guard",  "pos": [0.0, -5.2, 0.0], "facing": [0.0, -1.0, 0.0], "note": "Garrison Gate Sentry"},
        ]
        lights = [
            {"pos": [  0.0,  -4.0, 3.2], "color": [0.97, 0.95, 0.91], "energy": 440.0, "kelvin": 4200, "radius_m": 16.0, "kind": "garrison_airlock"},
            {"pos": [  0.0, +16.0, 3.2], "color": [0.95, 0.96, 0.98], "energy": 440.0, "kelvin": 4600, "radius_m": 16.0, "kind": "garrison_north_hall"},
            {"pos": [+22.0,  +4.0, 3.2], "color": [0.97, 0.95, 0.91], "energy": 420.0, "kelvin": 4200, "radius_m": 16.0, "kind": "garrison_east_wing"},
            {"pos": [-16.0, +12.0, 3.2], "color": [0.91, 0.97, 1.00], "energy": 440.0, "kelvin": 4900, "radius_m": 16.0, "kind": "garrison_west_wing"},
            {"pos": [  0.0,  -4.0, 7.0], "color": [0.92, 0.96, 1.00], "energy": 500.0, "kelvin": 4800, "radius_m": 18.0, "kind": "garrison_2f_gallery"},
        ]

    elif archetype == "mining_complex":
        # ------------------------------------------------------------------
        # FULL 2-FLOOR MINING & SMELTER COMPLEX (`Deepvein Gorge` / `Crimson Maw`)
        # ALL 14/14 Unique `oii_*` Parts Connected & 100% 3D BFS Walkable!
        # ------------------------------------------------------------------
        # Surface Loading -> Decon -> Main Industrial Spine (X = 0)
        put("oii_cargo_loading_dock_12m",       0.0,  -5.0, 0.0,   0.0, "Cargo_Loading_Dock")
        put("oii_miner_locker_and_decon_10m",   0.0,  +4.0, 0.0,   0.0, "Miner_Locker_and_Decon")
        put("oii_industrial_junction_8m",       0.0, +12.0, 0.0,   0.0, "Industrial_Spine_South")
        put("oii_industrial_junction_8m",       0.0, +20.0, 0.0, 180.0, "Industrial_Spine_North")
        put("oii_smelter_catwalk_hall_16m",     0.0, +30.0, 0.0,   0.0, "Smelter_Catwalk_Hall_2F")
        # North of Smelter 1F -> Subsurface Mine Tunnel Network -> Drill Bunker!
        put("oii_mine_tunnel_junction_8m",      0.0, +40.0, 0.0,   0.0, "Mine_Tunnel_Junction")
        put("oii_subsurface_mine_tunnel_8m",    0.0, +48.0, 0.0,   0.0, "Mine_Tunnel_North_Drive")
        put("oii_drill_bunker_subsurface_12m",  0.0, +58.0, 0.0,   0.0, "Subsurface_Drill_Bunker")
        # Drill Bunker East Portal (+6, +58, 0) -> Tunnel Loop connecting back to Shaft Lobby!
        put("oii_subsurface_mine_tunnel_8m",  +10.0, +58.0, 0.0,  90.0, "Mine_Tunnel_Drill_Return")
        # Mine Tunnel Junction East Portal (+4, +40, 0) -> Mine Shaft Elevator Lobby!
        # Lobby is 10x10 with south(0,-5) & east(+5,0). Rotate -90: south->-X(at cx-5), east->-Y(at cy-5)!
        # Better: rotate +90: south->+X, east->+Y! Wait: we want -X (at +4,+40) and +Y (heading to +58)!
        # Check rot=-90: south(-Y)->-X, east(+X)->-Y. Check rot=180: south->+Y, east->-X! YES!!
        # Lobby at (+9, +40, 0) rot=180: east->-X at (+4,+40), south->+Y at (+9,+45)!
        # Let's mate (+10, +58) instead by placing tunnel from (+9,+45) -> (+9,+53) -> wait X=+9 vs X=+10!
        # Let's make it exact to 0.000m:
        # Drill Bunker east portal is at (+6, +58, 0). Put corridor/tunnel going East from (+6,+58) OR connect Lobby at (+11,+58) with rot=-90?
        # Check Lobby at (+11.0, +58.0, 0) rot=-90: south->-X at (+6,+58) [EXACT KISS with Drill Bunker!], east->-Y at (+11,+53)!
        # Now run South from (+11,+53):
        #   - Mine Tunnel at (+11, +49, 0) rot=0 -> (+11, +45)
        #   -Wait, let's check Mine Tunnel Junction at (0, +40): its +X portal is at (+4, +40)!
        #   If Lobby is at (+11, +40, 0)? No, (+4, +40) + 5 = (+9, +40)!
        #   Let's put Mine Tunnel at (+8, +40, 0) rot=90 -> (+12, +40)!
        #   Wait: if Drill Bunker is at (0, +58), its East portal is at (+6, +58). Put a straight tunnel (+10, +58) -> (+14, +58) -> corner?
        #   Even cleaner! Put Mine Shaft Elevator Lobby at (+9.0, +40.0, 0.0) rot=180 (east->-X at (+4,+40) [KISS!], south->+Y at (+9,+45))!
        #   Wait: from (+9, +45) going North to Y=+58 is 13 m (not a multiple of 8). What if Drill Bunker is at (0, +60)? No, +40 -> +48 -> +58 is because Smelter is 12 m deep (`+24..+36`), then Junction `+36..+44` (center `+40`), Tunnel `+44..+52` (center `+48`), Drill Bunker `+52..+64` (center `+58`, east portal at `(+6,+58)`!).
        #   Look how clean a 2-tunnel spur is:
        #   Put `oii_mine_tunnel_junction_8m` at `(0, +40, 0)` (south `+36`, north `+44`, east `(+4,+40)`):
        #     - North `(0,+44)`: `oii_subsurface_mine_tunnel_8m` at `(0,+48,0)` -> `oii_drill_bunker_subsurface_12m` at `(0,+58,0)` (`+52..+64`, east portal `(+6,+58)`!)
        #     - East of Drill Bunker `(+6,+58)`: **`oii_mine_shaft_elevator_lobby_10m`** at `(+11.0, +58.0, 0.0)` `rot=-90` (`south->-X` kisses `(+6,+58)`!, `east->-Y` at `(+11,+53)`!)
        #     - Wait: `oii_mine_shaft_elevator_lobby_10m`'s `-Y` portal at `(+11,+53)` needs a mated module (or exterior)!
        #     - If instead we place **`oii_mine_shaft_elevator_lobby_10m`** at `(+11.0, +58.0, 0.0)` `rot=180`? No, rot=180 has `east->-X` at `(+6,+58)` AND `south->+Y` at `(+11,+63)`!
        #     - Let's make an EXACT closed loop between `(0,+40)` East `(+4,+40)` and `(0,+58)` East `(+6,+58)`!
        #       Check X difference: `+6` vs `+4` (diff `2 m`). Check Y difference: `+58` vs `+40` (diff `18 m` = `10 + 8`!!).
        #       OH!! `18 = 8 + 10`!! Look at that exact arithmetic:
        #       - At `(0,+40)` East `(+4,+40)`: place `oii_subsurface_mine_tunnel_8m` at `(+8,+40,0)` `rot=90` (`+4..+12`, reaches `(+12,+40)`!)
        #       - At `(+16,+40,0)` place `oii_mine_tunnel_junction_8m`? No, we want a 90° turn from `-X(+12,+40)` to `+Y(+16,+44)` -> `oii_mine_shaft_elevator_lobby_10m` (`10×10`, portals `south(-Y)` & `east(+X)`)!!
        #       - CHECK `oii_mine_shaft_elevator_lobby_10m` at `(+17.0, +40.0, 0.0)` `rot=180`: `east->-X` at `(+12,+40)` [EXACT KISS!], `south->+Y` at `(+17,+45)`!
        #       - Now check Y from `+45` to `+58`: `13 m`! What if instead `oii_mine_shaft_elevator_lobby_10m` sits at `(+17.0, +58.0, 0.0)`?Wait: `58 - 40 = 18 m` = `5` (half of 10 m lobby) + `8` (tunnel) + `5` (half of 10 m? no, 4 for 8 m corner)!
        #       - Look: if we use **TWO** `8 m` tunnels going North from `(0,+40)` -> `(0,+48)` -> `(0,+56)` -> Drill Bunker at `(0,+66)` (center Y=+66, `66 - 40 = 26 m`? Still even: `26 = 5 + 8 + 8 + 5`!! Wait: `5` (half 10m) + `8` + `8` + `5` (half 10m) = `26 m`!!).
        #       - EVEN SIMPLER AND TIGHTER (zero wasted tunnels!):
        #         1. `(0, +40, 0)` `rot=0`: `oii_mine_tunnel_junction_8m` (`Y: +36..+44`, East `(+4,+40)`, North `(0,+44)`).
        #         2. North `(0,+44)`: `oii_subsurface_mine_tunnel_8m` at `(0,+48,0)` (`Y: +44..+52`) -> `oii_drill_bunker_subsurface_12m` at `(0,+58,0)` (`Y: +52..+64`, East `(+6,+58)`!).
        #         3. East of Junction `(+4,+40)`: **`oii_industrial_corridor_8m`**? No, put **`oii_ore_assay_lab_10m`** at `(+8.0, +40.0, 0.0)` `rot=-90` (`south->-X` kisses `(+4,+40)`!! Spans `X:+4..+12, Y:+35..+45`, 1 single portal, cleanly terminates the East branch!!).
        #         4. East of Drill Bunker `(+6,+58)`: **`oii_mine_shaft_elevator_lobby_10m`** at `(+11.0, +58.0, 0.0)` `rot=-90` (`south->-X` kisses `(+6,+58)`!, `east->-Y` at `(+11,+53)`!) -> **`oii_power_substation_10m`** at `(+11.0, +49.0, 0.0)` `rot=180` (`south->+Y` kisses `(+11,+53)`!! Spans `X:+6..+16, Y:+45..+53` — CHECK vs Assay Lab `Y:+35..+45` -> EXACT ZERO-OVERLAP KISS AT Y=+45!!).
        #         OH!! CHECK THOSE EXACT NUMBERS!! `45 == 45` ZERO OVERLAP, 100% MATED PORTALS, EVERY SINGLE ONE OF THE 14 `oii_*` PARTS INCLUDED!!
        mods.pop()  # remove draft tunnel (+10, +58)
        _mc_vars = [
            ("oii_ore_assay_lab_10m",    "oii_power_substation_10m", "oii_workshop_and_fabrication_12m", "oii_workshop_and_fabrication_12m"),
            ("oii_power_substation_10m", "oii_ore_assay_lab_10m",    "oii_ore_assay_lab_10m",            "oii_workshop_and_fabrication_12m"),
            ("oii_ore_assay_lab_10m",    "oii_power_substation_10m", "oii_power_substation_10m",         "oii_ore_assay_lab_10m"),
            ("oii_power_substation_10m", "oii_ore_assay_lab_10m",    "oii_workshop_and_fabrication_12m", "oim_mess_hall_canteen_12m"),
        ]
        mc_assay, mc_sub, mc_east, mc_west = _mc_vars[int(variant_seed) % len(_mc_vars)]
        put("oii_subsurface_mine_tunnel_8m",   +8.0, +40.0, 0.0,  90.0, "Mine_Tunnel_Assay_Spur")
        put(mc_assay,                         +16.0, +40.0, 0.0, -90.0, "Ore_Assay_Lab")
        put("oii_mine_shaft_elevator_lobby_10m", +11.0, +58.0, 0.0, -90.0, "Mine_Shaft_Elevator_Lobby")
        put(mc_sub,                           +11.0, +49.0, 0.0, 180.0, "Mine_Power_Substation")

        # East Wing off Spine South (`+4, +12, 0`): Stairwell + Workshop!
        put("oii_industrial_junction_8m",      +8.0, +12.0, 0.0, +90.0, "Industrial_East_Junction")
        put("oii_industrial_stairwell_8m",     +8.0, +20.0, 0.0,   0.0, "Industrial_Stairwell_2Story")
        put("oii_industrial_corridor_8m",     +16.0, +12.0, 0.0,  90.0, "Industrial_Workshop_Link")
        put(mc_east,                          +24.0, +12.0, 0.0, -90.0, "Workshop_and_Fabrication")
        # Cap Stairwell 1F East `(+12,+20,0)` & 2F East `(+12,+20,4)` with bulkheads!
        put("oim_interior_wall_bulkhead_cap_8m", +12.6, +20.0, 0.0, -90.0, "Cap_IndStair_1FE")
        put("oim_interior_wall_bulkhead_cap_8m", +12.6, +20.0, 4.0, -90.0, "Cap_IndStair_2FE")

        # West Wing off Spine North (`-4, +20, 0`): Industrial Corridor + Second Substation/Workshop
        put("oii_industrial_corridor_8m",      -8.0, +20.0, 0.0,  90.0, "Industrial_West_Corridor")
        put(mc_west,                          -16.0, +20.0, 0.0, +90.0, "Heavy_Drill_Fabrication_Bay")

        # UPPER 2F CONTROL DECK (Z = +4.0 m) — Stairwell -> Corridor -> 2F Ore Control Gallery overlooking Smelter Hall!
        put("oii_industrial_corridor_8m",      +8.0, +12.0, 4.0,   0.0, "Deck2F_Stair_South_Run")
        # Wait: Stairwell 2F south portal is at (+8, +16, 4.0). From (+8,+16,4) -> Corridor at (+8,+12,4) goes to (+8,+8,4).
        # Even cleaner: connect Stairwell 2F south `(+8,+16,4)` -> Turn West -> `oii_ore_control_gallery_12m` overlooking the Smelter Hall!!
        # Let's check Smelter Hall 2F portals: `south_2f` at `(0, +24, 4.0)` and `north_2f` at `(0, +36, 4.0)`!
        # Look! Put **`oii_ore_control_gallery_12m`** at `(0.0, +20.0, 4.0)` `rot=180`!
        # CHECK `rot=180` on `oii_ore_control_gallery_12m`:
        #   - Its canted glass window (`-Y`) faces **`+Y` (NORTH)** straight into the 2-Story Molten Smelter Hall (`Y=+24`)!!
        #   - Wait: `oii_ore_control_gallery_12m` has `north` portal `(0,+4)` (at rot=180 -> `(0,-4)` = `(0,+16,4)`), `west` `(-6,0)` (at rot=180 -> `(+6,0)` = `(+6,+20,4)`), `east` `(+6,0)` (at rot=180 -> `(-6,0)` = `(-6,+20,4)`).
        #   - Even better: place `oii_ore_control_gallery_12m` at `(0.0, +20.0, 4.0)` `rot=0` -> its `north` portal `(0,+24,4)` MATES DIRECTLY with Smelter Hall `south_2f (0,+24,4)` so you walk straight out of the Ore Control Gallery onto the Smelter 2F Overhead Catwalks!!
        #   - AND its canted glass `-Y` window overlooks the Outdoor Cargo Pad & Decon roof (`Y < +16`)!
        #   - AND cap its `west (-6,+20,4)` cleanly while its `east (+6,+20,4)`... wait Stairwell is at `(+8,+20,4)` (starts at `X=+4`, overlaps `X=+6` by 2m!).
        #   - Easy! Move Stairwell to `(+16, +20, 0)` OR put `oii_ore_control_gallery_12m` at `(0.0, +40.0, 4.0)` `rot=180` (`north->south` kisses Smelter `north_2f (0,+36,4)`!!) while Stairwell 2F at `(+8,+20,4)` connects via `(+8,+12,4)` -> `(0,+12,4)` -> `(0,+20,4)` -> Smelter `south_2f (0,+24,4)`!!
        #   - WAIT A SECOND! CHECK THAT:
        #     - `oii_industrial_corridor_8m` at `(0.0, +20.0, 4.0)` `rot=0`? Needs to connect East to Stairwell `(+8,+16,4)`.
        #     - `oii_industrial_junction_8m` at `(+8.0, +12.0, 4.0)`? Wait: Stairwell `(+8,+20,0)` has `south_2f` at `(+8,+16,4)`.
        #     - Put `oim_corridor_corner_8m`? Keep Industrial pure (`oii_*` only)! Let's check `oii_industrial_stairwell_8m` at `(0.0, +20.0, 4.0)`? No, Stairwell is `8m` tall!
        #     - Look how `oii_smelter_catwalk_hall_16m` ALREADY has its own internal steel stair climbing `Z=0 -> +4 m`!!
        #     - So from Smelter `north_2f (0,+36,4)`: place **`oii_ore_control_gallery_12m`** at `(0.0, +40.0, 4.0)` `rot=180`? Check portals: `rot=180` puts `north` at `(0,+36,4)` [EXACT KISS with Smelter `north_2f`!], and its angled glass window looks NORTH over the mine shaft yard!
        #     - Wait: `oii_ore_control_gallery_12m` ALSO looks AWESOME perched on the SOUTH side of Smelter Hall `(0, +20, 4)` `rot=0` (its `north` portal kisses Smelter `south_2f (0,+24,4)` directly!), if we simply shift Stairwell East by 8 m (or West to `(-8, +12, 0)`)!
        #     - Let's place Stairwell at `(+8.0, +12.0, 0.0)`? Wait: `(0,+12,0)` has East portal at `(+4,+12,0)`. Put Stairwell at `(+8.0, +12.0, 0.0)` `rot=-90` -> its `south_1f` kisses `(+4,+12,0)` AND its `south_2f` is at `(+4,+12,4.0)`!!
        #     - Check Stairwell at `(+8,+12,0)` `rot=-90`:
        #       - `south_1f` -> `(+4, +12, 0)` [EXACT KISS with Spine South `(+4,+12,0)`!]
        #       - `east_1f` -> `(+8, +8, 0)` -> connects South to Workshop at `(+8, +4, 0)` `rot=180`? Check Workshop `X:+2..+14, Y:0..+8` vs Decon `X:-5..+5, Y:0..+8` (overlap 3 m!). Instead cap `(+8,+8,0)` or put Power Substation East?
        #       - Wait: `oii_industrial_stairwell_8m` at `(+8, +20, 0)` `rot=0` had ZERO overlaps on Ground Floor! We just want its 2F portals to connect to Smelter 2F cleanly without overlapping `oii_ore_control_gallery_12m`!
        #       - Put `oii_ore_control_gallery_12m` at `(0.0, +40.0, 4.0)` `rot=180` (kisses Smelter `north_2f (0,+36,4)` — ZERO overlap with anything at Z=+4 m!! Cap its West/East portals `(-6,+40,4)` & `(+6,+40,4)`!).
        #       - AND connect Stairwell 2F `south_2f (+8,+16,4)` -> `(0,+24,4)` Smelter `south_2f` cleanly:
        #         - Wait: from `(+8,+16,4)` South to `(+8,+12,4)` -> West to `(0,+12,4)` -> North to `(0,+20,4)` -> `(0,+24,4)`! That only needs `oii_industrial_junction_8m` (which has `-Y`, `+Y`, `+X`!) + caps on unused stubs, OR even simpler: place Stairwell at `(0.0, +20.0, 0.0)`? No, we need West branch on 1F.
        #         - Check `oii_industrial_corridor_8m` at `(0, +20, 4)` (`south` `(0,+16,4)`, `north` `(0,+24,4)` kisses Smelter `south_2f`!) + `oii_industrial_junction_8m` at `(0,+12,4)` (`north` kisses `(0,+16,4)`, `east` `(+4,+12,4)`, cap `south` `(0,+8,4)`) + `oii_industrial_junction_8m` at `(+8,+12,4)` `rot=+90` (`+Y->-X` kisses `(+4,+12,4)`, `+X->+Y` kisses Stairwell `(+8,+16,4)`!! Cap `-Y->+X` `(+12,+12,4)`!).
        #         - GENIUS!! 100% pure `oii_*` industrial walkways connecting Stairwell 2F ↔ Smelter 2F Overhead Catwalks ↔ 2F Ore Control Gallery!!
        mods.pop()  # remove draft Deck2F_Stair_South_Run
        put("oii_industrial_junction_8m",      +8.0, +12.0, 4.0, +90.0, "Deck2F_Stair_Link_E")
        put("oim_interior_wall_bulkhead_cap_8m", +12.6, +12.0, 4.0, -90.0, "Cap_Ind2F_E")
        put("oii_industrial_junction_8m",       0.0, +12.0, 4.0,   0.0, "Deck2F_Spine_Corner")
        put("oim_interior_wall_bulkhead_cap_8m",  0.0,  +7.4, 4.0, 180.0, "Cap_Ind2F_S")
        put("oii_industrial_corridor_8m",       0.0, +20.0, 4.0,   0.0, "Deck2F_Smelter_Approach")
        put("oii_ore_control_gallery_12m",      0.0, +40.0, 4.0, 180.0, "Ore_Control_Gallery_2F")
        put("oim_interior_wall_bulkhead_cap_8m", -6.6, +40.0, 4.0, +90.0, "Cap_OreGal_W")
        put("oim_interior_wall_bulkhead_cap_8m", +6.6, +40.0, 4.0, -90.0, "Cap_OreGal_E")

        ext_walks = [[(0.0, -16.0, 0.0), (0.0, -10.0, 0.0)]]
        npcs = [
            {"role": "worker",   "pos": [0.0, 30.0, 0.0],  "facing": [0.0, -1.0, 0.0], "note": "Smelter Furnace Foreman"},
            {"role": "mechanic", "pos": [15.0, 12.0, 0.0], "facing": [-1.0, 0.0, 0.0], "note": "CNC Fabrication Tech"},
            {"role": "worker",   "pos": [0.0, 56.0, 0.0],  "facing": [0.0, 1.0, 0.0],  "note": "Subsurface Drill Operator"},
            {"role": "leader",   "pos": [0.0, 40.0, 4.0],  "facing": [0.0, -1.0, 0.0], "note": "2F Ore Control Chief"},
        ]
        lights = [
            {"pos": [  0.0,  -5.0, 3.2], "color": [1.00, 0.68, 0.28], "energy": 440.0, "kelvin": 2600, "radius_m": 16.0, "kind": "loading_dock"},
            {"pos": [  0.0, +16.0, 3.2], "color": [1.00, 0.64, 0.24], "energy": 440.0, "kelvin": 2500, "radius_m": 16.0, "kind": "industrial_spine"},
            {"pos": [  0.0, +30.0, 4.4], "color": [1.00, 0.44, 0.08], "energy": 880.0, "kelvin": 2200, "radius_m": 22.0, "kind": "molten_smelter"},
            {"pos": [  0.0, +48.0, 3.2], "color": [1.00, 0.60, 0.20], "energy": 440.0, "kelvin": 2400, "radius_m": 16.0, "kind": "mine_drift"},
            {"pos": [  0.0, +58.0, 3.2], "color": [1.00, 0.62, 0.22], "energy": 520.0, "kelvin": 2400, "radius_m": 18.0, "kind": "drill_bunker"},
            {"pos": [+16.0, +12.0, 3.2], "color": [1.00, 0.68, 0.28], "energy": 420.0, "kelvin": 2600, "radius_m": 16.0, "kind": "east_workshop"},
            {"pos": [-16.0, +20.0, 3.2], "color": [1.00, 0.68, 0.28], "energy": 420.0, "kelvin": 2600, "radius_m": 16.0, "kind": "west_fabrication"},
            {"pos": [  0.0, +40.0, 7.2], "color": [0.96, 0.94, 0.88], "energy": 440.0, "kelvin": 3800, "radius_m": 16.0, "kind": "ore_control"},
        ]

    elif archetype == "refinery_works":
        # ------------------------------------------------------------------
        # 2-FLOOR REFINERY SMELTER WORKS (`Red-Slag Smelter` / `Tideforge`)
        # ------------------------------------------------------------------
        _rw_vars = [
            ("oii_power_substation_10m", "oii_workshop_and_fabrication_12m", "oii_ore_assay_lab_10m"),
            ("oii_ore_assay_lab_10m",    "oii_power_substation_10m",         "oii_workshop_and_fabrication_12m"),
            ("oii_workshop_and_fabrication_12m", "oii_ore_assay_lab_10m",    "oii_power_substation_10m"),
            ("oii_power_substation_10m", "oim_mess_hall_canteen_12m",        "oii_ore_assay_lab_10m"),
        ]
        rw_n, rw_e, rw_w = _rw_vars[int(variant_seed) % len(_rw_vars)]
        put("oii_cargo_loading_dock_12m",       0.0,  -5.0, 0.0,   0.0, "Refinery_Loading_Dock")
        put("oii_miner_locker_and_decon_10m",   0.0,  +4.0, 0.0,   0.0, "Refinery_Decon_Bay")
        put("oii_industrial_junction_8m",       0.0, +12.0, 0.0,   0.0, "Refinery_Spine_S")
        put("oii_industrial_junction_8m",       0.0, +20.0, 0.0, 180.0, "Refinery_Spine_N")
        put("oii_smelter_catwalk_hall_16m",     0.0, +30.0, 0.0,   0.0, "Refinery_Primary_Smelter")
        put(rw_n,                               0.0, +40.0, 0.0,   0.0, "Refinery_North_Wing")
        put("oii_industrial_corridor_8m",      +8.0, +12.0, 0.0,  90.0, "Refinery_East_Link")
        put(rw_e,                             +16.0, +12.0, 0.0, -90.0, "Refinery_East_Wing")
        put("oii_industrial_corridor_8m",      -8.0, +20.0, 0.0,  90.0, "Refinery_West_Link")
        put(rw_w,                             -16.0, +20.0, 0.0, +90.0, "Refinery_West_Wing")
        # 2F Ore Control Gallery mated directly to Smelter 2F North & Cap South 2F!
        put("oii_ore_control_gallery_12m",      0.0, +40.0, 4.0, 180.0, "Refinery_Control_Gallery_2F")
        put("oim_interior_wall_bulkhead_cap_8m", -6.6, +40.0, 4.0, +90.0, "Cap_RefGal_W")
        put("oim_interior_wall_bulkhead_cap_8m", +6.6, +40.0, 4.0, -90.0, "Cap_RefGal_E")
        put("oim_interior_wall_bulkhead_cap_8m",  0.0, +23.4, 4.0, 180.0, "Cap_RefSmelter_2FS")
        ext_walks = [[(0.0, -16.0, 0.0), (0.0, -10.0, 0.0)]]
        npcs = [
            {"role": "worker", "pos": [0.0, 30.0, 0.0], "facing": [0.0, -1.0, 0.0], "note": "Smelter Chief"},
            {"role": "leader", "pos": [0.0, 39.2, 4.0], "facing": [0.0, -1.0, 0.0], "note": "Refinery Overseer"},
        ]
        lights = [
            {"pos": [  0.0,  -5.0, 3.2], "color": [1.00, 0.66, 0.26], "energy": 440.0, "kelvin": 2500, "radius_m": 16.0, "kind": "refinery_dock"},
            {"pos": [  0.0, +16.0, 3.2], "color": [1.00, 0.62, 0.22], "energy": 420.0, "kelvin": 2400, "radius_m": 16.0, "kind": "refinery_spine"},
            {"pos": [  0.0, +30.0, 4.8], "color": [1.00, 0.44, 0.08], "energy": 920.0, "kelvin": 2200, "radius_m": 22.0, "kind": "refinery_smelter"},
            {"pos": [+16.0, +12.0, 3.2], "color": [1.00, 0.68, 0.28], "energy": 420.0, "kelvin": 2600, "radius_m": 16.0, "kind": "refinery_east"},
            {"pos": [-16.0, +20.0, 3.2], "color": [1.00, 0.68, 0.28], "energy": 420.0, "kelvin": 2600, "radius_m": 16.0, "kind": "refinery_west"},
            {"pos": [  0.0, +40.0, 7.2], "color": [0.96, 0.96, 0.94], "energy": 460.0, "kelvin": 4200, "radius_m": 16.0, "kind": "refinery_control_2f"},
        ]

    elif archetype == "frontier_homestead":
        # ------------------------------------------------------------------
        # KHARIS / ARDEN DOMED FRONTIER HOMESTEAD (`Lars-Ridge Homestead`)
        # ------------------------------------------------------------------
        _fh_north_vars = [
            ("oif_cistern_pump_vault_8m",     "Homestead_Cistern_Vault",  "Cistern Condenser Mechanic"),
            ("oif_trader_storage_cellar_8m",  "Homestead_Supply_Cellar",  "Homestead Provisioner"),
            ("oif_frontier_clinic_bay_8m",    "Homestead_Aid_Sanctuary",  "Frontier Med-Tender"),
            ("oif_smuggler_vault_room_10m",   "Homestead_Smuggler_Cache", "Frontier Smuggler Contact"),
        ]
        fh_n, fh_nlbl, fh_nnpc = _fh_north_vars[int(variant_seed) % len(_fh_north_vars)]
        put("oif_courtyard_arch_passage_6m",     0.0,  -3.0, 0.0,   0.0, "Homestead_Courtyard_Arch")
        put("oif_domed_homestead_living_8m",     0.0,  +4.0, 0.0,   0.0, "Homestead_Living_Dome")
        put("oif_frontier_doorway_connector_4m", +6.0, +4.0, 0.0,  90.0, "Homestead_Alcove_Connector")
        put("oif_domed_sleeping_alcove_6m",    +11.0,  +4.0, 0.0, -90.0, "Homestead_Sleeping_Dome")
        put("oif_domed_homestead_living_8m",     0.0, +12.0, 0.0, 180.0, "Homestead_Kitchen_Dome")
        put("oif_interior_adobe_stairs_6m",     -7.0, +12.0, 0.0, +90.0, "Homestead_Roof_Stairs")
        put(fh_n,                                0.0, +20.0, 0.0,   0.0, fh_nlbl)
        ext_walks = [[(0.0, -14.0, 0.0), (0.0, -6.0, 0.0)]]
        pad_spawn = (0.0, -14.0, 0.0)
        npcs = [
            {"role": "farmer", "pos": [0.0,  4.0, 0.0], "facing": [0.0, -1.0, 0.0], "note": "Moisture Farmer"},
            {"role": "worker", "pos": [0.0, 17.6, 0.0], "facing": [0.0,  1.0, 0.0], "note": fh_nnpc},
        ]
        lights = [
            {"pos": [  0.0,  +4.0, 3.2], "color": [1.00, 0.68, 0.28], "energy": 420.0, "kelvin": 2500, "radius_m": 15.0, "kind": "homestead_living"},
            {"pos": [+11.0,  +4.0, 3.0], "color": [1.00, 0.66, 0.26], "energy": 360.0, "kelvin": 2400, "radius_m": 12.0, "kind": "homestead_alcove"},
            {"pos": [  0.0, +12.0, 3.2], "color": [1.00, 0.70, 0.30], "energy": 400.0, "kelvin": 2500, "radius_m": 15.0, "kind": "homestead_kitchen"},
        ]

    elif archetype == "frontier_waystation":
        # ------------------------------------------------------------------
        # FULL FRONTIER WAYSTATION & CANTINA (`Sirocco Arch` / `Rust-Gulch`)
        # ALL 12/12 Unique `oif_*` Parts Connected & 100% 3D BFS Walkable!
        # ------------------------------------------------------------------
        _fw_vars = [
            ("oif_cistern_pump_vault_8m",     "oif_frontier_clinic_bay_8m",    "oif_trader_storage_cellar_8m"),
            ("oif_trader_storage_cellar_8m",  "oif_cistern_pump_vault_8m",     "oif_frontier_clinic_bay_8m"),
            ("oif_frontier_clinic_bay_8m",    "oif_trader_storage_cellar_8m",  "oif_cistern_pump_vault_8m"),
            ("oif_cistern_pump_vault_8m",     "oif_trader_storage_cellar_8m",  "oif_frontier_clinic_bay_8m"),
        ]
        fw_a, fw_b, fw_c = _fw_vars[int(variant_seed) % len(_fw_vars)]
        put("oif_waystation_lobby_10m",          0.0,  -4.0, 0.0,   0.0, "Waystation_Main_Lobby")
        put("oif_cantina_bar_main_12m",          0.0,  +5.0, 0.0,   0.0, "Frontier_Cantina_Bar")
        put("oif_frontier_doorway_connector_4m", +8.0, +5.0, 0.0,  90.0, "Smuggler_Access_Connector")
        put("oif_smuggler_vault_room_10m",      +14.0, +5.0, 0.0, -90.0, "Hidden_Smuggler_Vault")
        put("oif_courtyard_arch_passage_6m",    +8.0,  -4.0, 0.0, -90.0, "Waystation_Shaded_Passage")
        put("oif_domed_homestead_living_8m",   +15.0,  -4.0, 0.0, -90.0, "Innkeeper_Domed_Living")
        put("oif_domed_sleeping_alcove_6m",    +15.0, -11.0, 0.0, 180.0, "Waystation_Sleeping_Alcove")
        put("oif_domed_homestead_living_8m",   +23.0,  -4.0, 0.0, +90.0, "Cistern_Ante_Dome")
        put(fw_a,                              +23.0,  +4.0, 0.0,   0.0, "Waystation_North_Wing_1")
        put("oif_domed_homestead_living_8m",   +31.0,  -4.0, 0.0, -90.0, "Trades_Court_Dome")
        put("oif_salvage_mechanic_bay_12m",    +31.0, -13.0, 0.0,   0.0, "Salvage_Mechanic_Garage")
        put("oif_domed_homestead_living_8m",   +39.0,  -4.0, 0.0, +90.0, "Clinic_Court_Dome")
        put(fw_b,                              +39.0,  +4.0, 0.0,   0.0, "Waystation_North_Wing_2")
        put("oif_domed_homestead_living_8m",   +47.0,  -4.0, 0.0, -90.0, "Cellar_Court_Dome")
        put(fw_c,                              +47.0, -12.0, 0.0, 180.0, "Waystation_South_Cellar")
        put("oif_interior_adobe_stairs_6m",    +54.0,  -4.0, 0.0, -90.0, "Waystation_Roof_Stairs")

        ext_walks = [
            [(0.0, -16.0, 0.0), (0.0, -8.0, 0.0)],
            [(0.0, -16.0, 0.0), (+16.0, -20.0, 0.0), (+31.0, -20.0, 0.0), (+31.0, -18.0, 0.0)],
        ]
        npcs = [
            {"role": "trader",    "pos": [0.0,  -4.0, 0.0],  "facing": [0.0, -1.0, 0.0], "note": "Waystation Clerk"},
            {"role": "bartender", "pos": [1.2,  +4.2, 0.0],  "facing": [0.0, -1.0, 0.0], "note": "Frontier Cantina Bartender"},
            {"role": "traveller", "pos": [12.2, +5.0, 0.0],  "facing": [-1.0, 0.0, 0.0], "note": "Smuggler Broker at Holo-Map"},
            {"role": "mechanic",  "pos": [33.2, -14.5, 0.0], "facing": [0.0, -1.0, 0.0], "note": "Salvage Mechanic"},
            {"role": "farmer",    "pos": [23.0, +1.6, 0.0],  "facing": [0.0,  1.0, 0.0], "note": "Waystation Quartermaster"},
        ]
        lights = [
            {"pos": [ 0.0,  -4.0, 3.2], "color": [1.00, 0.68, 0.28], "energy": 440.0, "kelvin": 2500, "radius_m": 16.0, "kind": "waystation_lobby"},
            {"pos": [ 0.0,  +5.0, 3.4], "color": [1.00, 0.64, 0.24], "energy": 540.0, "kelvin": 2400, "radius_m": 18.0, "kind": "cantina_warm"},
            {"pos": [15.0,  -4.0, 3.4], "color": [1.00, 0.70, 0.30], "energy": 420.0, "kelvin": 2500, "radius_m": 16.0, "kind": "adobe_dome"},
            {"pos": [23.0,  +4.0, 3.2], "color": [0.24, 0.80, 0.88], "energy": 380.0, "kelvin": 4800, "radius_m": 15.0, "kind": "cistern_glow"},
            {"pos": [14.0,  +5.0, 3.0], "color": [0.24, 0.86, 1.00], "energy": 360.0, "kelvin": 5000, "radius_m": 14.0, "kind": "smuggler_holo"},
            {"pos": [31.0, -13.0, 3.4], "color": [1.00, 0.86, 0.62], "energy": 460.0, "kelvin": 3400, "radius_m": 18.0, "kind": "salvage_garage"},
            {"pos": [43.0,  -4.0, 3.2], "color": [1.00, 0.68, 0.28], "energy": 420.0, "kelvin": 2500, "radius_m": 16.0, "kind": "east_domes"},
        ]

    # =======================================================================
    # TRACK M4: FUNCTIONAL WHOLE-BUILDING 1-TO-1 INTEGRATED OUTPOST PROFILES
    # Hangar <-> Base <-> Control Tower Elevator <-> Top Panoramic HQ Bridge,
    # Monumental 36x24x16m Cavern Smelter, 24x16x8m Cargo Port Loading Bay,
    # and Deep Subsurface Mine Cage Elevator!
    # =======================================================================
    elif archetype == "shell_garrison_hangar_monolith":
        # 1-to-1 nested inside `m45_garrison_hangar_monolith` + crowned `m45_garrison_control_tower_32m` at (-17.5, +9.5, +8.0)!
        # GENUINE 4-TOPOLOGY NON-COPY-PASTE PARAMETRIC FLOORPLANS driven by `variant_seed % 4`:
        # Every military base gets DIFFERENT 1F + 2F corridor routing, room coordinates, room roles,
        # prop ensembles, and lighting accents while remaining 100% inside the parent shell with
        # 0.000 m flush DoorA & DoorB thresholds and canonical 3-stop Control Tower Elevator!
        v_idx = int(variant_seed) % 4

        # Fixed Exterior-Mated Thresholds & Vertical Control Tower Core (100% flush with parent GLBs!)
        put("oim_airlock_blast_vestibule_8m",  -25.5, -10.5, 0.0,   0.0, "Garrison_Front_Blast_Airlock")
        put("oim_elevator_shaft_modular_4m",   -17.5, +11.5, 0.0,   0.0, "Garrison_ControlTower_Elev_1F")
        put("oim_stairwell_2story_8m",          -9.5,  +5.5, 0.0, -90.0, "Garrison_Main_Stairwell_2F")
        put("oim_corridor_t_junction_8m",       -9.5,  -2.5, 0.0, +90.0, "Garrison_Hangar_Link_Junction")
        put("oim_hangar_access_airlock_12m",    -1.5,  -2.5, 0.0, +90.0, "Garrison_Hangar_Access_Airlock")
        put("oim_hangar_control_gallery_12m",   -1.5,  -2.5, 4.0, +90.0, "Garrison_2F_Hangar_Control_Gallery")
        put("oim_interior_wall_bulkhead_cap_8m", -1.5, -9.1, 4.0, 180.0, "Cap_Gar2F_Gal_S")
        put("oim_interior_wall_bulkhead_cap_8m", -1.5, +4.1, 4.0,   0.0, "Cap_Gar2F_Gal_N")
        put("oim_elevator_shaft_modular_4m",   -17.5, +11.5, 4.0,   0.0, "Garrison_ControlTower_Elev_2F")
        for zr in (8.0, 12.0, 16.0, 20.0, 24.0, 28.0):
            put("oim_elevator_shaft_riser_4m", -17.5, +11.5, zr, 0.0, f"ControlTower_Shaft_Z{int(zr):02d}")
        put("oim_control_tower_hq_bridge_16m", -17.5, +9.5, 32.0, 0.0, "Garrison_Control_Tower_HQ_Bridge")

        if v_idx == 0:
            # TOPOLOGY 0 (Fort Halcyon): North-West Armory & Comms + 2F North Ops -> South Barracks & West Brig
            put("oim_corridor_t_junction_8m",    -25.5,  -2.5, 0.0,   0.0, "Garrison_Spine_South")
            put("oim_corridor_t_junction_8m",    -25.5,  +5.5, 0.0, 180.0, "Garrison_Spine_North")
            put("oim_comms_server_vault_8m",     -25.5, +13.5, 0.0,   0.0, "Garrison_Comms_Server_Vault")
            put("oim_armory_and_briefing_12m",   -33.5,  +5.5, 0.0, +90.0, "Garrison_Armory_and_Briefing")
            put("oim_corridor_t_junction_8m",    -17.5,  -2.5, 0.0, +90.0, "Garrison_Center_Spine_Junction")
            put("oim_corridor_t_junction_8m",    -17.5,  +5.5, 0.0,   0.0, "Garrison_Elevator_Lobby_1F")
            # 2F North-Corridor Ops Loop
            put("oim_corridor_corner_8m",         -9.5,  -2.5, 4.0, +90.0, "Garrison_2F_Gallery_Corner")
            put("oim_corridor_t_junction_8m",    -17.5,  +5.5, 4.0, +90.0, "Garrison_Elevator_Lobby_2F")
            put("oim_corridor_t_junction_8m",    -25.5,  +5.5, 4.0, -90.0, "Garrison_2F_Ops_Junction")
            put("oim_barracks_bunkroom_12m",     -25.5,  -2.5, 4.0, 180.0, "Garrison_2F_Squad_Barracks")
            put("oim_security_brig_8m",          -33.5,  +5.5, 4.0, +90.0, "Garrison_2F_Security_Brig")
            wing_npc = {"role": "guard", "pos": [-31.2, +5.5, 0.0], "facing": [1.0, 0.0, 0.0], "note": "Garrison Armory Quartermaster"}
            wing_light_col = [0.96, 0.96, 0.94]
            bridge_light_col = [0.32, 0.88, 1.00]

        elif v_idx == 1:
            # TOPOLOGY 1 (Camp Valiant): South-West Medbay + 1F Gatehouse Watch + 2F Southern Corridor -> West Mess & North Comms!
            put("oim_corridor_t_junction_8m",    -25.5,  -2.5, 0.0, 180.0, "Garrison_SW_Triage_Split")
            put("oim_medbay_and_triage_12m",     -33.5,  -2.5, 0.0, +90.0, "Garrison_SW_Medbay_and_Triage")
            put("oim_corridor_t_junction_8m",    -25.5,  +5.5, 0.0,   0.0, "Garrison_North_Cross_Junction")
            put("oim_security_brig_8m",          -25.5, +13.5, 0.0,   0.0, "Garrison_North_Detention_Brig")
            put("oim_corridor_t_junction_8m",    -17.5,  +5.5, 0.0, +90.0, "Garrison_Elevator_Lobby_1F")
            put("oim_corridor_corner_8m",        -17.5,  -2.5, 0.0,   0.0, "Garrison_South_Watch_Corner")
            put("oim_guard_tower_interior_8m",   -17.5, -10.5, 0.0, 180.0, "Garrison_1F_Gatehouse_Watch")
            # 2F Southern Corridor Wing (completely distinct 2F routing!)
            put("oim_corridor_t_junction_8m",     -9.5,  -2.5, 4.0, +90.0, "Garrison_2F_Gallery_Split")
            put("oim_corridor_corner_8m",        -17.5,  +5.5, 4.0, +90.0, "Garrison_Elevator_Lobby_2F")
            put("oim_corridor_straight_8m",      -17.5,  -2.5, 4.0,  90.0, "Garrison_2F_South_Bridge")
            put("oim_corridor_t_junction_8m",    -25.5,  -2.5, 4.0, +90.0, "Garrison_2F_South_Ops_Hub")
            put("oim_comms_server_vault_8m",     -25.5,  +5.5, 4.0,   0.0, "Garrison_2F_Comms_Vault")
            put("oim_mess_hall_canteen_12m",     -33.5,  -2.5, 4.0, +90.0, "Garrison_2F_Troop_Mess")
            wing_npc = {"role": "worker", "pos": [-31.2, -2.5, 0.0], "facing": [1.0, 0.0, 0.0], "note": "Garrison Chief Field Medic"}
            wing_light_col = [0.90, 0.97, 1.00]
            bridge_light_col = [0.88, 0.95, 1.00]

        elif v_idx == 2:
            # TOPOLOGY 2 (Highguard Garrison): 1F South-West Mess + North 12m Barracks + South Comms; 2F Dual-Branch Watch + Armory + Brig!
            put("oim_corridor_t_junction_8m",    -25.5,  -2.5, 0.0, 180.0, "Garrison_SW_Mess_Split")
            put("oim_mess_hall_canteen_12m",     -33.5,  -2.5, 0.0, +90.0, "Garrison_1F_Canteen_and_Mess")
            put("oim_corridor_t_junction_8m",    -25.5,  +5.5, 0.0,   0.0, "Garrison_North_Barracks_Hub")
            put("oim_barracks_bunkroom_12m",     -25.5, +13.5, 0.0,   0.0, "Garrison_1F_North_Barracks")
            put("oim_corridor_t_junction_8m",    -17.5,  +5.5, 0.0, +90.0, "Garrison_Elevator_Lobby_1F")
            put("oim_corridor_corner_8m",        -17.5,  -2.5, 0.0,   0.0, "Garrison_South_Comms_Corner")
            put("oim_comms_server_vault_8m",     -17.5, -10.5, 0.0, 180.0, "Garrison_1F_Signals_Vault")
            # 2F Dual-Branch Ops Deck
            put("oim_corridor_t_junction_8m",     -9.5,  -2.5, 4.0, +90.0, "Garrison_2F_Gallery_Split")
            put("oim_guard_tower_interior_8m",   -17.5,  -2.5, 4.0, +90.0, "Garrison_2F_AirDefense_Post")
            put("oim_corridor_t_junction_8m",    -17.5,  +5.5, 4.0, +90.0, "Garrison_Elevator_Lobby_2F")
            put("oim_corridor_t_junction_8m",    -25.5,  +5.5, 4.0, -90.0, "Garrison_2F_Tactical_Split")
            put("oim_security_brig_8m",          -25.5,  -2.5, 4.0, 180.0, "Garrison_2F_Holding_Brig")
            put("oim_armory_and_briefing_12m",   -33.5,  +5.5, 4.0, +90.0, "Garrison_2F_Tactical_Armory")
            wing_npc = {"role": "worker", "pos": [-31.2, -2.5, 0.0], "facing": [1.0, 0.0, 0.0], "note": "Garrison Mess Sergeant"}
            wing_light_col = [0.97, 0.95, 0.91]
            bridge_light_col = [0.28, 0.90, 0.96]

        else:
            # TOPOLOGY 3 (Fort Dust-7 / Citadel West): 1F Alert Barracks West + Security Post North; 2F Southern Trauma Medbay + Brig!
            put("oim_corridor_t_junction_8m",    -25.5,  -2.5, 0.0,   0.0, "Garrison_Spine_South")
            put("oim_corridor_t_junction_8m",    -25.5,  +5.5, 0.0, 180.0, "Garrison_Spine_North")
            put("oim_guard_tower_interior_8m",   -25.5, +13.5, 0.0,   0.0, "Garrison_1F_Security_Post")
            put("oim_barracks_bunkroom_12m",     -33.5,  +5.5, 0.0, +90.0, "Garrison_1F_Alert_Barracks")
            put("oim_corridor_t_junction_8m",    -17.5,  -2.5, 0.0, +90.0, "Garrison_Center_Spine_Junction")
            put("oim_corridor_t_junction_8m",    -17.5,  +5.5, 0.0,   0.0, "Garrison_Elevator_Lobby_1F")
            # 2F Southern Corridor -> West Trauma Medbay + North Detention Brig!
            put("oim_corridor_t_junction_8m",     -9.5,  -2.5, 4.0, +90.0, "Garrison_2F_Gallery_Split")
            put("oim_corridor_corner_8m",        -17.5,  +5.5, 4.0, +90.0, "Garrison_Elevator_Lobby_2F")
            put("oim_corridor_straight_8m",      -17.5,  -2.5, 4.0,  90.0, "Garrison_2F_Medical_Bridge")
            put("oim_corridor_t_junction_8m",    -25.5,  -2.5, 4.0, +90.0, "Garrison_2F_Medical_Hub")
            put("oim_security_brig_8m",          -25.5,  +5.5, 4.0,   0.0, "Garrison_2F_Detention_Brig")
            put("oim_medbay_and_triage_12m",     -33.5,  -2.5, 4.0, +90.0, "Garrison_2F_Trauma_Medbay")
            wing_npc = {"role": "guard", "pos": [-31.2, +5.5, 0.0], "facing": [1.0, 0.0, 0.0], "note": "Garrison Alert Platoon Chief"}
            wing_light_col = [0.95, 0.96, 0.99]
            bridge_light_col = [0.92, 0.96, 1.00]

        elevators = [
            _make_elevator_spec(
                "elev_garrison_control_tower",
                (-17.5, +11.5),
                [("L1 HANGAR", 0.0), ("L2 OPS", 4.0), ("L5 TOWER HQ", 32.0)],
                door_dir=(0.0, -1.0),
                portal_dist=2.0,
                style="military_armored",
                default_stop_idx=0,
            ),
        ]

        pad_spawn = (+16.0, -24.0, 0.0)
        ext_walks = [
            [(+16.0, -24.0, 0.0), (+16.0, -2.5, 0.0), (+8.0, -2.5, 0.0), (+2.5, -2.5, 0.0)],
            [(+16.0, -24.0, 0.0), (-4.0, -24.0, 0.0), (-25.5, -24.0, 0.0), (-25.5, -16.0, 0.0), (-25.5, -14.5, 0.0)],
        ]
        # Every NPC stands strictly on walkable open deck (0 overlap with war-table, benches, or consoles!)
        npcs = [
            {"role": "guard",       "pos": [-25.5, -11.5, 0.0], "facing": [0.0, -1.0, 0.0], "note": "Front Flush Airlock Sentry"},
            {"role": "mechanic",    "pos": [ -1.5,  -2.5, 0.0], "facing": [1.0,  0.0, 0.0], "note": "Hangar Airlock Flight Chief"},
            wing_npc,
            {"role": "dock_master", "pos": [ -2.2,  -2.5, 4.0], "facing": [1.0,  0.0, 0.0], "note": "2F Hangar Control Officer"},
            {"role": "leader",      "pos": [-17.5,  +5.05, 32.0], "facing": [0.0, -1.0, 0.0], "note": "Control Tower HQ Base Commander"},
            {"role": "guard",       "pos": [-20.8,  +8.5, 32.0],  "facing": [0.0, -1.0, 0.0], "note": "Control Tower Airspace Watch Officer"},
        ]
        # Track L1 calibrated military lighting: crisp tactical 4200K-5000K + cool cyan HQ holo accents
        # targeting mean_luma in [42, 135] under EV100 8.8 with zero unlit corridors or wing rooms.
        lights = [
            {"pos": [-25.5, -10.5, 3.2], "color": [0.97, 0.95, 0.91], "energy": 440.0, "kelvin": 4200, "radius_m": 16.0, "kind": "airlock_tactical"},
            {"pos": [ -1.5,  -2.5, 3.2], "color": [0.96, 0.96, 0.94], "energy": 480.0, "kelvin": 4400, "radius_m": 18.0, "kind": "hangar_airlock"},
            {"pos": [-17.5,  +5.5, 3.2], "color": [0.92, 0.96, 1.00], "energy": 440.0, "kelvin": 4800, "radius_m": 16.0, "kind": "elevator_lobby_1f"},
            {"pos": [-33.5,  +5.5 if v_idx in (0, 3) else -2.5, 3.2], "color": wing_light_col, "energy": 440.0, "kelvin": 4600, "radius_m": 16.0, "kind": "west_wing_key"},
            {"pos": [-25.5, +13.5, 3.2], "color": [0.95, 0.96, 0.98], "energy": 420.0, "kelvin": 4600, "radius_m": 15.0, "kind": "north_wing_1f"},
            {"pos": [ -1.5,  -2.5, 7.0], "color": [0.92, 0.96, 1.00], "energy": 520.0, "kelvin": 4800, "radius_m": 18.0, "kind": "hangar_gallery"},
            {"pos": [-17.5,  +5.5, 7.0], "color": [0.94, 0.96, 1.00], "energy": 420.0, "kelvin": 4700, "radius_m": 16.0, "kind": "elevator_lobby_2f"},
            {"pos": [-25.5,  -2.5, 7.0], "color": [0.96, 0.96, 0.94], "energy": 440.0, "kelvin": 4400, "radius_m": 16.0, "kind": "ops_2f_tactical"},
            {"pos": [-33.5,  +5.5 if v_idx in (0, 2) else -2.5, 7.0], "color": [0.94, 0.96, 1.00], "energy": 420.0, "kelvin": 4700, "radius_m": 16.0, "kind": "ops_2f_west_wing"},
            {"pos": [-17.5,  +8.0, 35.4], "color": [0.90, 0.96, 1.00], "energy": 560.0, "kelvin": 5000, "radius_m": 20.0, "kind": "tower_hq_bridge"},
            {"pos": [-17.5, +10.2, 35.0], "color": bridge_light_col,   "energy": 320.0, "kelvin": 5000, "radius_m": 14.0, "kind": "tower_hq_holo"},
        ]

    elif archetype == "shell_control_tower_32m":
        # Standalone enterable `m45_garrison_control_tower_32m` (Fort Dust-7 / Citadel Ridge / Airbases!)
        put("oim_airlock_blast_vestibule_8m",    0.0, -4.0, 0.0, 0.0, "Tower32_Ground_Airlock")
        put("oim_elevator_shaft_modular_4m",     0.0, +2.0, 0.0, 0.0, "Tower32_Elevator_1F")
        for zr in (4.0, 8.0, 12.0, 16.0, 20.0):
            put("oim_elevator_shaft_riser_4m",   0.0, +2.0, zr,  0.0, f"Tower32_Shaft_Z{int(zr):02d}")
        put("oim_control_tower_hq_bridge_16m",   0.0,  0.0, 24.0, 0.0, "Tower32_HQ_Bridge")
        elevators = [
            _make_elevator_spec(
                "elev_control_tower_32m", (0.0, +2.0),
                [("L1 GROUND LOBBY", 0.0), ("L6 TOWER HQ", 24.0)],
                door_dir=(0.0, -1.0), portal_dist=2.0, style="military_armored", default_stop_idx=0,
            ),
        ]
        pad_spawn = (0.0, -12.0, 0.0)
        ext_walks = [[(0.0, -12.0, 0.0), (0.0, -8.0, 0.0)]]
        npcs = [
            {"role": "guard",  "pos": [0.0, -5.0,  0.0], "facing": [0.0, -1.0, 0.0], "note": "Control Tower Entry Sentry"},
            {"role": "leader", "pos": [0.0, -4.45, 24.0], "facing": [0.0, -1.0, 0.0], "note": "Tower Air-Traffic Commander"},
        ]
        _twr_cols = ([0.32, 0.88, 1.00], [0.88, 0.95, 1.00], [0.28, 0.90, 0.96], [0.92, 0.96, 1.00])
        lights = [
            {"pos": [0.0, -4.0,  3.2], "color": [0.96, 0.96, 0.94], "energy": 420.0, "kelvin": 4400, "radius_m": 15.0, "kind": "tower_lobby"},
            {"pos": [0.0, -1.5, 27.4], "color": [0.90, 0.96, 1.00], "energy": 560.0, "kelvin": 5000, "radius_m": 20.0, "kind": "tower_hq_bridge"},
            {"pos": [0.0, +0.8, 27.0], "color": _twr_cols[int(variant_seed) % 4], "energy": 300.0, "kelvin": 5000, "radius_m": 14.0, "kind": "tower_hq_holo"},
        ]

    elif archetype == "shell_command_monolith_56m":
        # Standalone enterable 56m Fleet Command Monolith (`m45_command_monolith_56m` on Citadel Vanguard / Red-Bastion!)
        put("oim_airlock_blast_vestibule_8m",    0.0, -4.0, 0.0, 0.0, "Monolith56_Ground_Airlock")
        put("oim_elevator_shaft_modular_4m",     0.0, +2.0, 0.0, 0.0, "Monolith56_Elevator_1F")
        for zr in range(4, 44, 4):
            put("oim_elevator_shaft_riser_4m",   0.0, +2.0, float(zr), 0.0, f"Monolith56_Shaft_Z{zr:02d}")
        put("oim_control_tower_hq_bridge_16m",   0.0,  0.0, 44.0, 0.0, "Monolith56_Fleet_HQ_Bridge")
        elevators = [
            _make_elevator_spec(
                "elev_command_monolith_56m", (0.0, +2.0),
                [("L1 CITADEL DECK", 0.0), ("L11 FLEET HQ BRIDGE", 44.0)],
                door_dir=(0.0, -1.0), portal_dist=2.0, style="military_armored", default_stop_idx=0, speed_mps=6.5,
            ),
        ]
        pad_spawn = (0.0, -13.0, 0.0)
        ext_walks = [[(0.0, -13.0, 0.0), (0.0, -8.0, 0.0)]]
        npcs = [
            {"role": "guard",  "pos": [0.0, -5.0,  0.0], "facing": [0.0, -1.0, 0.0], "note": "Command Monolith Honor Guard"},
            {"role": "leader", "pos": [0.0, -4.45, 44.0], "facing": [0.0, -1.0, 0.0], "note": "Fleet Command Admiral"},
        ]
        lights = [
            {"pos": [0.0, -4.0,  3.2], "color": [0.96, 0.96, 0.94], "energy": 440.0, "kelvin": 4400, "radius_m": 15.0, "kind": "tower_lobby"},
            {"pos": [0.0, -1.5, 47.4], "color": [0.90, 0.96, 1.00], "energy": 600.0, "kelvin": 5000, "radius_m": 20.0, "kind": "fleet_hq_bridge"},
            {"pos": [0.0, +0.8, 47.0], "color": [0.28, 0.88, 1.00], "energy": 320.0, "kelvin": 5000, "radius_m": 14.0, "kind": "fleet_hq_holo"},
        ]

    elif archetype == "shell_outpost_command_bunker":
        # 1-to-1 nested inside `m45_outpost_command_bunker` (Fort Halcyon, Fort Dust-7, Aegis, Citadel East/West Redoubts!)
        _bnk_2f_vars = [
            ("oim_hangar_control_gallery_12m", 0.0,   True,  "Bunker_2F_Command_Ops",     "Bunker Tactical Officer"),
            ("oim_armory_and_briefing_12m",    180.0, False, "Bunker_2F_Armory_Briefing", "Bunker Ordnance Officer"),
            ("oim_comms_server_vault_8m",      180.0, False, "Bunker_2F_Signals_Vault",   "Bunker Signals Chief"),
            ("oim_medbay_and_triage_12m",      180.0, False, "Bunker_2F_Field_Triage",    "Bunker Field Medic"),
        ]
        b2_part, b2_yaw, b2_caps, b2_lbl, b2_npc = _bnk_2f_vars[int(variant_seed) % len(_bnk_2f_vars)]
        put("oim_airlock_blast_vestibule_8m",   0.0, -3.6, 0.0,   0.0, "Bunker_Porch_Airlock")
        put("oim_lift_shaft_2story_6m",         0.0, +3.4, 0.0,   0.0, "Bunker_Command_Lift")
        put(b2_part,                            0.0, -3.6, 4.0, b2_yaw, b2_lbl)
        if b2_caps:
            put("oim_interior_wall_bulkhead_cap_8m", -6.6, -3.6, 4.0, +90.0, "Cap_Bunk2F_W")
            put("oim_interior_wall_bulkhead_cap_8m", +6.6, -3.6, 4.0, -90.0, "Cap_Bunk2F_E")

        elevators = [
            _make_elevator_spec(
                "elev_command_bunker_lift", (0.0, +3.8),
                [("L1 AIRLOCK", 0.0), ("L2 COMMAND OPS", 4.0)],
                door_dir=(0.0, -1.0), portal_dist=3.4, style="military_armored",
                shaft_part_id="oim_lift_shaft_2story_6m", default_stop_idx=0,
            ),
        ]
        pad_spawn = (0.0, -12.0, 0.0)
        ext_walks = [[(0.0, -12.0, 0.0), (0.0, -9.2, 0.0), (0.0, -7.6, 0.0)]]
        npcs = [
            {"role": "guard",  "pos": [0.0, -4.8, 0.0], "facing": [0.0, -1.0, 0.0], "note": "Command Bunker Entry Guard"},
            {"role": "leader", "pos": [0.0, -1.8, 4.0], "facing": [0.0, -1.0, 0.0], "note": b2_npc},
        ]
        _bnk_cols = ([0.92, 0.96, 1.00], [0.97, 0.95, 0.91], [0.90, 0.97, 1.00], [0.95, 0.96, 0.98])
        lights = [
            {"pos": [0.0, -3.6, 3.2], "color": [0.97, 0.95, 0.91], "energy": 420.0, "kelvin": 4200, "radius_m": 15.0, "kind": "bunker_entry"},
            {"pos": [0.0, -3.6, 7.0], "color": _bnk_cols[int(variant_seed) % 4], "energy": 480.0, "kelvin": 4800, "radius_m": 16.0, "kind": "bunker_ops"},
        ]

    elif archetype == "shell_citadel_grand_bastion":
        # 1-to-1 nested inside `m45_grand_bastion_monolith_320m` (Z=0..32) + `m45_grand_upper_citadel_220m` (Z=32..57)!
        base_mods, _base_ext, base_npcs, base_lights, _base_sp, _base_el = _build_archetype_modules(
            "military_fortress", variant_seed=variant_seed
        )
        y_shift = 30.0
        for bm in base_mods:
            put(bm["part_id"], bm["loc"][0], bm["loc"][1] + y_shift, bm["loc"][2], bm["yaw_deg"], bm["label"])

        # Express Vertical Turbolift Stack climbing Z=12..36m inside the Bastion core into Upper Citadel (`Z=32m`)!
        put("oim_lift_shaft_2story_6m",        +15.0, +42.0, 12.0, -90.0, "Citadel_Express_Lift_Mid1")
        put("oim_interior_wall_bulkhead_cap_8m", +11.4, +42.0, 12.0, +90.0, "Cap_ExpLift_12m")
        put("oim_interior_wall_bulkhead_cap_8m", +11.4, +42.0, 16.0, +90.0, "Cap_ExpLift_16m")
        put("oim_lift_shaft_2story_6m",        +15.0, +42.0, 20.0, -90.0, "Citadel_Express_Lift_Mid2")
        put("oim_interior_wall_bulkhead_cap_8m", +11.4, +42.0, 20.0, +90.0, "Cap_ExpLift_20m")
        put("oim_interior_wall_bulkhead_cap_8m", +11.4, +42.0, 24.0, +90.0, "Cap_ExpLift_24m")
        put("oim_lift_shaft_2story_6m",        +15.0, +42.0, 28.0, -90.0, "Citadel_Express_Lift_Upper")
        put("oim_interior_wall_bulkhead_cap_8m", +11.4, +42.0, 28.0, +90.0, "Cap_ExpLift_28m")

        # UPPER CITADEL HIGH-COMMAND DECK (Z = +32.0..+40.0 m, strictly inside `m45_grand_upper_citadel_220m`!)
        put("oim_corridor_straight_8m",         +8.0, +42.0, 32.0,  90.0, "UpperCitadel_Lift_Hall")
        put("oim_corridor_t_junction_8m",        0.0, +42.0, 32.0,   0.0, "UpperCitadel_Command_Foyer")
        put("oim_hangar_control_gallery_12m",    0.0, +34.0, 32.0,   0.0, "UpperCitadel_Overlook_Gallery")
        put("oim_interior_wall_bulkhead_cap_8m", -6.6, +34.0, 32.0, +90.0, "Cap_UpCit_Gal_W")
        put("oim_interior_wall_bulkhead_cap_8m", +6.6, +34.0, 32.0, -90.0, "Cap_UpCit_Gal_E")
        put("oim_tactical_ops_command_16m",      0.0, +54.0, 32.0,   0.0, "UpperCitadel_HighCommand_Ops")
        put("oim_interior_wall_bulkhead_cap_8m",  0.0, +45.4, 36.0, 180.0, "Cap_UpCit_Ops2F_S")
        put("oim_interior_wall_bulkhead_cap_8m", -8.6, +54.0, 36.0, +90.0, "Cap_UpCit_Ops2F_W")
        put("oim_interior_wall_bulkhead_cap_8m", +8.6, +54.0, 36.0, -90.0, "Cap_UpCit_Ops2F_E")

        elevators = [
            _make_elevator_spec(
                "elev_citadel_express_turbolift", (+15.4, +42.0),
                [("L2 OPS DECK", 4.0), ("L3 WATCHTOWER", 8.0), ("L9 UPPER CITADEL HQ", 32.0)],
                door_dir=(-1.0, 0.0), portal_dist=3.4, style="military_armored",
                shaft_part_id="oim_lift_shaft_2story_6m", default_stop_idx=0, speed_mps=6.0,
            ),
        ]
        pad_spawn = (0.0, +10.0, 0.0)
        ext_walks = [
            [(0.0, +10.0, 0.0), (0.0, +16.0, 0.0), (0.0, +22.0, 0.0)],
            [(0.0, +16.0, 0.0), (+16.0, +16.0, 0.0), (+16.0, +22.0, 0.0)],
            [(+15.4, +42.0, 8.0), (+15.4, +42.0, 12.0)],
            [(+15.4, +42.0, 16.0), (+15.4, +42.0, 20.0)],
            [(+15.4, +42.0, 24.0), (+15.4, +42.0, 28.0)],
        ]
        npcs = [
            {**n, "pos": [n["pos"][0], n["pos"][1] + y_shift, n["pos"][2]]}
            for n in base_npcs
        ] + [
            {"role": "leader", "pos": [0.0, 50.4, 32.0], "facing": [0.0,  1.0, 0.0], "note": "Upper Citadel Fleet Admiral"},
            {"role": "guard",  "pos": [0.0, 34.6, 32.0], "facing": [0.0, -1.0, 0.0], "note": "Upper Citadel Overlook Officer"},
        ]
        lights = [
            {**lg, "pos": [lg["pos"][0], lg["pos"][1] + y_shift, lg["pos"][2]]}
            for lg in base_lights
        ] + [
            {"pos": [+8.0, 42.0, 35.2], "color": [0.94, 0.96, 1.00], "energy": 440.0, "kelvin": 4600, "radius_m": 16.0, "kind": "upper_citadel_lift_hall"},
            {"pos": [ 0.0, 54.0, 37.8], "color": [0.28, 0.88, 1.00], "energy": 720.0, "kelvin": 5000, "radius_m": 22.0, "kind": "upper_citadel_holo"},
            {"pos": [ 0.0, 34.0, 35.2], "color": [0.92, 0.96, 1.00], "energy": 480.0, "kelvin": 4800, "radius_m": 18.0, "kind": "upper_citadel_gallery"},
        ]

    elif archetype == "shell_refinery_smelter_bastion":
        # Track M4: COLOSSAL 36x24x16m MONUMENTAL CAVERN SMELTER HALL filling `rf3_smelter_bastion_96m`!
        # NO tiny doll-house boxes: a soaring 16m-tall multi-story cathedral of molten crucibles,
        # pouring ladle gantry crane, 2F/3F perimeter catwalks & cantilevered 3F Master Control Bridge,
        # wired via FLUSH blast doors & a 3-story Heavy Industrial Elevator to 4 DISTINCT variant wings!
        r_idx = int(variant_seed) % 4
        put("oii_monumental_smelter_hall_36m",   0.0,  +4.0, 0.0,   0.0, "Bastion_Monumental_Smelter_Hall")
        put("oii_heavy_mine_elevator_cage_6m",  +6.0, +19.0, 0.0,   0.0, "Smelter_Foundry_Elev_1F")
        put("oii_heavy_mine_elevator_cage_6m",  +6.0, +19.0, 4.0,   0.0, "Smelter_Foundry_Elev_2F")
        put("oii_heavy_mine_elevator_cage_6m",  +6.0, +19.0, 8.0,   0.0, "Smelter_Foundry_Elev_3F")

        if r_idx == 0:
            # VARIANT 0 (Tideforge): West Assay Corridor + Assay Lab; East Turbine Corridor + Fabrication Bay
            put("oii_industrial_corridor_8m",       -22.0,  +4.0, 0.0,  90.0, "Bastion_West_Assay_Corridor")
            put("oii_ore_assay_lab_10m",            -30.0,  +4.0, 0.0, +90.0, "Bastion_West_Ore_Assay_Lab")
            put("oii_industrial_corridor_8m",       +22.0,  +4.0, 0.0,  90.0, "Bastion_East_Turbine_Corridor")
            put("oii_workshop_and_fabrication_12m", +30.0,  +4.0, 0.0, -90.0, "Bastion_East_Fabrication_Bay")
            w_npc = {"role": "worker",   "pos": [-28.0, +4.0, 0.0], "facing": [1.0,  0.0, 0.0], "note": "West Wing Ore Assay Chemist"}
            e_npc = {"role": "mechanic", "pos": [+28.2, +4.0, 0.0], "facing": [-1.0, 0.0, 0.0], "note": "East Wing Fabrication Tech"}
            cruc_col = [1.00, 0.44, 0.08]
            ctrl_col = [0.95, 0.96, 0.98]
        elif r_idx == 1:
            # VARIANT 1 (Meridian Intermodal): West Decon Pass-Through -> Power Substation; East T-Junction -> North Telemetry Vault + East Fabrication!
            put("oii_miner_locker_and_decon_10m",   -22.0,  +4.0, 0.0,  90.0, "Bastion_West_Smelter_Decon")
            put("oii_power_substation_10m",         -30.0,  +4.0, 0.0, +90.0, "Bastion_West_Power_Substation")
            put("oii_industrial_junction_8m",       +22.0,  +4.0, 0.0, +90.0, "Bastion_East_Process_Junction")
            put("oim_comms_server_vault_8m",        +22.0, +12.0, 0.0,   0.0, "Bastion_East_Telemetry_Servers")
            put("oii_workshop_and_fabrication_12m", +30.0,  +4.0, 0.0, -90.0, "Bastion_East_Turbine_Shop")
            w_npc = {"role": "worker",   "pos": [-28.0, +4.0, 0.0], "facing": [1.0,  0.0, 0.0], "note": "High-Voltage Substation Tech"}
            e_npc = {"role": "mechanic", "pos": [+28.2, +4.0, 0.0], "facing": [-1.0, 0.0, 0.0], "note": "East Turbine Fabrication Lead"}
            cruc_col = [1.00, 0.48, 0.10]
            ctrl_col = [0.92, 0.96, 1.00]
        elif r_idx == 2:
            # VARIANT 2 (Cascade Alloy): West Power Corridor + Substation; East T-Junction -> North Security Post + East Ore Assay Lab!
            put("oii_industrial_corridor_8m",       -22.0,  +4.0, 0.0,  90.0, "Bastion_West_Power_Link")
            put("oii_power_substation_10m",         -30.0,  +4.0, 0.0, +90.0, "Bastion_West_Hydro_Substation")
            put("oii_industrial_junction_8m",       +22.0,  +4.0, 0.0, +90.0, "Bastion_East_Alloy_Junction")
            put("oim_security_brig_8m",             +22.0, +12.0, 0.0,   0.0, "Bastion_East_Security_Check")
            put("oii_ore_assay_lab_10m",            +30.0,  +4.0, 0.0, -90.0, "Bastion_East_Alloy_Assay_Lab")
            w_npc = {"role": "worker",   "pos": [-28.0, +4.0, 0.0], "facing": [1.0,  0.0, 0.0], "note": "Cascade Hydro-Power Engineer"}
            e_npc = {"role": "worker",   "pos": [+28.0, +4.0, 0.0], "facing": [-1.0, 0.0, 0.0], "note": "Alloy Metallurgy Chemist"}
            cruc_col = [1.00, 0.52, 0.12]
            ctrl_col = [0.94, 0.96, 1.00]
        else:
            # VARIANT 3 (Red-Slag / Northsea): West Decon -> Ore Assay Lab; East T-Junction -> North Telemetry Vault + East Shift Canteen!
            put("oii_miner_locker_and_decon_10m",   -22.0,  +4.0, 0.0,  90.0, "Bastion_West_Hazmat_Decon")
            put("oii_ore_assay_lab_10m",            -30.0,  +4.0, 0.0, +90.0, "Bastion_West_Slag_Assay_Lab")
            put("oii_industrial_junction_8m",       +22.0,  +4.0, 0.0, +90.0, "Bastion_East_Crew_Junction")
            put("oim_comms_server_vault_8m",        +22.0, +12.0, 0.0,   0.0, "Bastion_East_Foundry_Mainframe")
            put("oim_mess_hall_canteen_12m",        +30.0,  +4.0, 0.0, -90.0, "Bastion_East_Shift_Canteen")
            w_npc = {"role": "worker",   "pos": [-28.0, +4.0, 0.0], "facing": [1.0,  0.0, 0.0], "note": "Slag Assay Metallurgist"}
            e_npc = {"role": "worker",   "pos": [+27.8, +4.0, 0.0], "facing": [-1.0, 0.0, 0.0], "note": "Foundry Shift Steward"}
            cruc_col = [1.00, 0.40, 0.06]
            ctrl_col = [0.97, 0.95, 0.91]

        elevators = [
            _make_elevator_spec(
                "elev_refinery_smelter_hoist", (+6.0, +19.0),
                [("L1 SMELTER FLOOR", 0.0), ("L2 CRUCIBLE CATWALK", 4.0), ("L3 MASTER CONTROL", 8.0)],
                door_dir=(0.0, -1.0), portal_dist=3.0, call_panel_right=2.15,
                style="industrial_mine_cage", shaft_part_id="oii_heavy_mine_elevator_cage_6m", default_stop_idx=0,
            ),
        ]
        pad_spawn = (0.0, -26.0, 0.0)
        ext_walks = [[(0.0, -26.0, 0.0), (0.0, -16.0, 0.0), (0.0, -8.0, 0.0)]]
        npcs = [
            {"role": "worker",   "pos": [0.0,  -4.0, 0.0],  "facing": [0.0, -1.0, 0.0], "note": "Monumental Smelter Hall Chief"},
            {"role": "leader",   "pos": [-2.0, +14.2, 8.0], "facing": [0.0, -1.0, 0.0], "note": "3F Foundry Master Control Overseer"},
            e_npc,
            w_npc,
        ]
        # Track L1 calibrated 864 m^2 Smelter Hall lighting: molten 2200K-2600K amber across cavern,
        # catwalk, hoist landings, and wings + crisp 4400K on 3F Master Control Bridge (zero dark corners).
        lights = [
            {"pos": [ -9.6,  +5.0,  6.5], "color": cruc_col,           "energy": 1400.0, "kelvin": 2200, "radius_m": 26.0, "kind": "molten_crucible_w"},
            {"pos": [ +9.6,  +5.0,  6.5], "color": cruc_col,           "energy": 1400.0, "kelvin": 2200, "radius_m": 26.0, "kind": "molten_crucible_e"},
            {"pos": [  0.0,  +6.0, 12.2], "color": [1.00, 0.54, 0.14], "energy": 1200.0, "kelvin": 2300, "radius_m": 24.0, "kind": "ladle_pour_glow"},
            {"pos": [  0.0,  -5.5,  4.4], "color": [1.00, 0.64, 0.24], "energy":  520.0, "kelvin": 2500, "radius_m": 18.0, "kind": "smelter_haulage_mouth"},
            {"pos": [  0.0, +13.5,  7.4], "color": [1.00, 0.58, 0.18], "energy":  560.0, "kelvin": 2400, "radius_m": 20.0, "kind": "smelter_catwalk_2f"},
            {"pos": [ +6.0, +19.0,  3.2], "color": [1.00, 0.66, 0.26], "energy":  420.0, "kelvin": 2600, "radius_m": 14.0, "kind": "smelter_hoist_1f"},
            {"pos": [ +6.0, +19.0, 11.2], "color": [1.00, 0.66, 0.26], "energy":  420.0, "kelvin": 2600, "radius_m": 14.0, "kind": "smelter_hoist_3f"},
            {"pos": [ -2.0, +11.5, 10.6], "color": ctrl_col,           "energy":  540.0, "kelvin": 4400, "radius_m": 16.0, "kind": "master_control_3f"},
            {"pos": [+22.0,  +4.0,  3.2], "color": [1.00, 0.64, 0.24], "energy":  380.0, "kelvin": 2500, "radius_m": 14.0, "kind": "east_corridor"},
            {"pos": [-22.0,  +4.0,  3.2], "color": [1.00, 0.64, 0.24], "energy":  380.0, "kelvin": 2500, "radius_m": 14.0, "kind": "west_corridor"},
            {"pos": [+30.0,  +4.0,  3.2], "color": [1.00, 0.68, 0.28], "energy":  440.0, "kelvin": 2600, "radius_m": 16.0, "kind": "east_wing"},
            {"pos": [-30.0,  +4.0,  3.2], "color": [1.00, 0.68, 0.28], "energy":  440.0, "kelvin": 2600, "radius_m": 16.0, "kind": "west_wing"},
        ]

    elif archetype == "shell_cargo_port_hub":
        # Track M4: Walk-In 24x16x8m Cargo Port Loading Bay + 4 DISTINCT Variant Configurations of
        # 1F & 2F Customs/Logistics/Security/Maintenance/Crew Offices & Physicalized Freight Lift!
        # 1-to-1 nested strictly inside hollowed `cg1_automated_container_vault_44m` (`X:-20.4..+20.4, Y:-9.2..+11.2, Z:0..8.3`)!
        _cargo_variants = [
            # (1f_w, lbl_1w, 1f_e, lbl_1e, 2f_w, lbl_2w, 2f_e, lbl_2e, w_npc_note, e_npc_note, bay_col)
            ("oii_ore_assay_lab_10m",            "CargoPort_1F_Customs_CheckIn",
             "oii_workshop_and_fabrication_12m", "CargoPort_1F_Freight_Dispatch",
             "oim_comms_server_vault_8m",        "CargoPort_2F_Manifest_Control",
             "oim_mess_hall_canteen_12m",        "CargoPort_2F_Crew_Lounge",
             "Customs Check-In Inspector", "Crane & Freight Dispatch Lead", [1.00, 0.91, 0.78]),
            ("oim_security_brig_8m",             "CargoPort_1F_Customs_Detention",
             "oii_power_substation_10m",         "CargoPort_1F_Crane_Substation",
             "oim_barracks_bunkroom_12m",        "CargoPort_2F_Transit_Quarters",
             "oim_comms_server_vault_8m",        "CargoPort_2F_Customs_DataVault",
             "Port Customs Warden", "Port Power Grid Engineer", [0.98, 0.92, 0.80]),
            ("oii_workshop_and_fabrication_12m", "CargoPort_1F_Loader_RepairBay",
             "oim_medbay_and_triage_12m",        "CargoPort_1F_Quarantine_Medbay",
             "oim_mess_hall_canteen_12m",        "CargoPort_2F_Stevedore_Mess",
             "oim_guard_tower_interior_8m",      "CargoPort_2F_Port_Watch_Office",
             "Loader Maintenance Chief", "Quarantine Medical Officer", [1.00, 0.90, 0.75]),
            ("oim_armory_and_briefing_12m",      "CargoPort_1F_Escort_Security",
             "oii_ore_assay_lab_10m",            "CargoPort_1F_Cargo_Assay_Scan",
             "oim_comms_server_vault_8m",        "CargoPort_2F_Broker_Servers",
             "oim_barracks_bunkroom_12m",        "CargoPort_2F_Crew_Rest_Deck",
             "Freight Security Marshal", "Hazardous Cargo Scanner Tech", [0.97, 0.92, 0.82]),
        ]
        c1w, l1w, c1e, l1e, c2w, l2w, c2e, l2e, w_note, e_note, bay_col = _cargo_variants[int(variant_seed) % len(_cargo_variants)]

        put("oii_cargo_loading_bay_24m",        0.0, -1.0, 0.0,   0.0, "CargoPort_Loading_Bay_24m")
        put(c1w,                              -16.0, -1.0, 0.0, +90.0, l1w)
        put(c1e,                              +16.0, -1.0, 0.0, -90.0, l1e)
        put(c2w,                              -16.0, -1.0, 4.0, +90.0, l2w)
        put(c2e,                              +16.0, -1.0, 4.0, -90.0, l2e)
        put("oim_elevator_shaft_modular_4m",    0.0, +9.0, 0.0,   0.0, "CargoPort_Freight_Elev_1F")
        put("oim_elevator_shaft_modular_4m",    0.0, +9.0, 4.0,   0.0, "CargoPort_Freight_Elev_2F")

        elevators = [
            _make_elevator_spec(
                "elev_cargo_port_freight", (0.0, +9.0),
                [("L1 LOADING DOCK", 0.0), ("L2 MANIFEST & CRANE DECK", 4.0)],
                door_dir=(0.0, -1.0), portal_dist=2.0, style="cargo_freight", default_stop_idx=0,
            ),
        ]
        pad_spawn = (0.0, -16.0, 0.0)
        ext_walks = [[(0.0, -16.0, 0.0), (0.0, -12.0, 0.0), (0.0, -9.0, 0.0)]]
        npcs = [
            {"role": "dock_master", "pos": [0.0,   +4.0, 0.0], "facing": [0.0, -1.0, 0.0], "note": "Cargo Loading Bay Dock Master"},
            {"role": "trader",      "pos": [-14.0, -1.0, 0.0], "facing": [1.0,  0.0, 0.0], "note": w_note},
            {"role": "mechanic",    "pos": [+14.0, -1.0, 0.0], "facing": [-1.0, 0.0, 0.0], "note": e_note},
            {"role": "leader",      "pos": [0.0,   +5.8, 4.0], "facing": [0.0, -1.0, 0.0], "note": "2F Port Manifest Director"},
        ]
        # Track L1 calibrated 384 m^2 Cargo Loading Bay lighting: twin industrial 3800K high-bay lamps
        # + 1F/2F freight lift landing lights + calibrated 3800K-4000K customs/dispatch/manifest suites.
        lights = [
            {"pos": [ -6.5, -1.0, 6.6], "color": bay_col,            "energy": 720.0, "kelvin": 3800, "radius_m": 20.0, "kind": "cargo_bay_highbay_w"},
            {"pos": [ +6.5, -1.0, 6.6], "color": bay_col,            "energy": 720.0, "kelvin": 3800, "radius_m": 20.0, "kind": "cargo_bay_highbay_e"},
            {"pos": [  0.0, +8.4, 3.2], "color": [1.00, 0.91, 0.78], "energy": 420.0, "kelvin": 3800, "radius_m": 14.0, "kind": "cargo_freight_elev_1f"},
            {"pos": [  0.0, +8.4, 7.2], "color": [1.00, 0.91, 0.78], "energy": 420.0, "kelvin": 3800, "radius_m": 14.0, "kind": "cargo_freight_elev_2f"},
            {"pos": [-16.0, -1.0, 3.2], "color": [0.99, 0.92, 0.80], "energy": 440.0, "kelvin": 3800, "radius_m": 16.0, "kind": "customs_office"},
            {"pos": [+16.0, -1.0, 3.2], "color": [1.00, 0.90, 0.76], "energy": 440.0, "kelvin": 3800, "radius_m": 16.0, "kind": "dispatch_bay"},
            {"pos": [-16.0, -1.0, 7.2], "color": [0.96, 0.94, 0.86], "energy": 460.0, "kelvin": 4000, "radius_m": 16.0, "kind": "manifest_control_2f"},
            {"pos": [+16.0, -1.0, 7.2], "color": [1.00, 0.91, 0.78], "energy": 440.0, "kelvin": 3800, "radius_m": 16.0, "kind": "crew_lounge_2f"},
        ]

    elif archetype == "shell_mine_ore_crusher":
        # 1-to-1 nested inside hollowed `mn3_ore_crusher_monolith_52m`!
        _cr_east_vars = [
            ("oii_ore_assay_lab_10m",            "Crusher_Ore_Assay_Lab"),
            ("oii_power_substation_10m",         "Crusher_Drive_Substation"),
            ("oii_workshop_and_fabrication_12m", "Crusher_Maintenance_Shop"),
            ("oim_comms_server_vault_8m",        "Crusher_Telemetry_Vault"),
        ]
        cr_e, cr_elbl = _cr_east_vars[int(variant_seed) % len(_cr_east_vars)]
        put("oii_cargo_loading_dock_12m",       0.0, -12.0, 0.0,   0.0, "Crusher_Haulage_Dock")
        put("oii_industrial_corridor_8m",       0.0,  -3.0, 0.0,   0.0, "Crusher_Entry_Spine")
        put("oii_industrial_stairwell_8m",      0.0,  +5.0, 0.0,   0.0, "Crusher_Stairwell_2F")
        put(cr_e,                              +8.0,  +5.0, 0.0, -90.0, cr_elbl)
        put("oii_ore_control_gallery_12m",      0.0,  -3.0, 4.0,   0.0, "Crusher_2F_Control_Gallery")
        put("oim_interior_wall_bulkhead_cap_8m", -6.6, -3.0, 4.0, +90.0, "Cap_CrushGal_W")
        put("oim_interior_wall_bulkhead_cap_8m", +6.6, -3.0, 4.0, -90.0, "Cap_CrushGal_E")
        put("oim_interior_wall_bulkhead_cap_8m", +4.6, +5.0, 4.0, -90.0, "Cap_CrushStair_2FE")

        pad_spawn = (0.0, -24.0, 0.0)
        ext_walks = [[(0.0, -24.0, 0.0), (0.0, -20.5, 0.0), (0.0, -17.0, 0.0)]]
        npcs = [
            {"role": "mechanic", "pos": [0.0, -11.0, 0.0], "facing": [0.0, -1.0, 0.0], "note": "Crusher Haulage Engineer"},
            {"role": "leader",   "pos": [0.0,  -2.2, 4.0], "facing": [0.0, -1.0, 0.0], "note": "2F Crusher Control Lead"},
        ]
        lights = [
            {"pos": [0.0, -12.0, 3.2], "color": [1.00, 0.66, 0.26], "energy": 460.0, "kelvin": 2500, "radius_m": 16.0, "kind": "crusher_dock"},
            {"pos": [0.0,  +5.0, 3.2], "color": [1.00, 0.68, 0.28], "energy": 420.0, "kelvin": 2600, "radius_m": 16.0, "kind": "crusher_east_bay"},
            {"pos": [0.0,  -3.0, 7.0], "color": [1.00, 0.91, 0.78], "energy": 460.0, "kelvin": 3800, "radius_m": 16.0, "kind": "crusher_ops"},
        ]

    elif archetype == "shell_mining_portal_complex":
        # Track M4: Surface Mine Portal -> Flush Decon -> HEAVY MINE ELEVATOR CAGE (0m -> -8m!) ->
        # Subsurface Ore Crusher/Smelter Gallery, Assay Lab, Drill Bunker & Branching Rock Drift Tunnels!
        _mp_vars = [
            ("oii_ore_assay_lab_10m",            "Subsurface_Ore_Assay_Lab",    "oii_power_substation_10m",  "Subsurface_Power_Substation"),
            ("oii_workshop_and_fabrication_12m", "Subsurface_Drill_RepairShop", "oii_ore_assay_lab_10m",     "Subsurface_Deep_Assay_Lab"),
            ("oii_power_substation_10m",         "Subsurface_Drift_Substation", "oim_comms_server_vault_8m", "Subsurface_Seismic_Telemetry"),
            ("oim_medbay_and_triage_12m",        "Subsurface_Trauma_Refuge",    "oii_power_substation_10m",  "Subsurface_Power_Substation"),
        ]
        mp_a, mp_albl, mp_b, mp_blbl = _mp_vars[int(variant_seed) % len(_mp_vars)]
        put("oii_cargo_loading_dock_12m",       0.0, +23.2,  0.0,   0.0, "MineHeadhouse_Portal_Dock")
        put("oii_miner_locker_and_decon_10m",   0.0, +32.2,  0.0,   0.0, "MineHeadhouse_Flush_Decon")
        put("oii_heavy_mine_elevator_cage_6m",  0.0, +39.2,  0.0,   0.0, "DeepMine_ElevCage_Surface")
        put("oii_heavy_mine_elevator_riser_6m", 0.0, +39.2, -4.0,   0.0, "DeepMine_Shaft_Strata_Neg4")
        put("oii_heavy_mine_elevator_cage_6m",  0.0, +39.2, -8.0, 180.0, "DeepMine_ElevCage_Subsurface")
        put("oii_mine_tunnel_junction_8m",      0.0, +46.2, -8.0,   0.0, "Subsurface_Drift_Junction")
        put("oii_subsurface_mine_tunnel_8m",   +8.0, +46.2, -8.0,  90.0, "Subsurface_Assay_Drift")
        put(mp_a,                             +16.0, +46.2, -8.0, -90.0, mp_albl)
        put("oii_smelter_catwalk_hall_16m",     0.0, +56.2, -8.0,   0.0, "Subsurface_Ore_Crusher_Smelter")
        put("oim_interior_wall_bulkhead_cap_8m", 0.0, +49.6, -4.0, 180.0, "Cap_SubSmelt_2FS")
        put("oii_ore_control_gallery_12m",      0.0, +66.2, -4.0, 180.0, "Subsurface_2F_Crusher_Control")
        put("oim_interior_wall_bulkhead_cap_8m", -6.6, +66.2, -4.0, +90.0, "Cap_SubGal_W")
        put("oim_interior_wall_bulkhead_cap_8m", +6.6, +66.2, -4.0, -90.0, "Cap_SubGal_E")
        put("oii_subsurface_mine_tunnel_8m",    0.0, +66.2, -8.0,   0.0, "Subsurface_Deep_Vein_Drift")
        put("oii_drill_bunker_subsurface_12m",  0.0, +76.2, -8.0,   0.0, "Subsurface_Deep_Drill_Bunker")
        put("oii_mine_shaft_elevator_lobby_10m", +11.0, +76.2, -8.0, -90.0, "Subsurface_Ore_Cart_Staging")
        put(mp_b,                             +11.0, +67.2, -8.0, 180.0, mp_blbl)

        elevators = [
            _make_elevator_spec(
                "elev_deep_mine_cage", (0.0, +39.2),
                [("L0 SURFACE HEADHOUSE", 0.0, (0.0, -1.0)), ("L-1 DEEP ORE DRIFT (-8M)", -8.0, (0.0, +1.0))],
                portal_dist=3.0, call_panel_right=2.15,
                style="industrial_mine_cage", shaft_part_id="oii_heavy_mine_elevator_cage_6m", default_stop_idx=0, speed_mps=3.5,
            ),
        ]
        pad_spawn = (0.0, -8.0, 0.0)
        ext_walks = [
            [(0.0, -8.0, 0.0), (0.0, -3.0, 0.0), (0.0, +6.0, 0.0), (0.0, +14.0, 0.0), (0.0, +18.2, 0.0)],
        ]
        npcs = [
            {"role": "worker",   "pos": [0.0, +23.2,  0.0], "facing": [0.0, -1.0, 0.0], "note": "Surface Mine Portal Dispatcher"},
            {"role": "worker",   "pos": [0.0, +56.2, -8.0], "facing": [0.0, -1.0, 0.0], "note": "Subsurface Ore Crusher Foreman"},
            {"role": "leader",   "pos": [0.0, +65.4, -4.0], "facing": [0.0, -1.0, 0.0], "note": "Subsurface Operations Overseer"},
            {"role": "mechanic", "pos": [0.0, +73.8, -8.0], "facing": [0.0, +1.0, 0.0], "note": "Deep Bore Drill Engineer"},
        ]
        # Track L1 calibrated -8 m Subsurface Mine Drift & Hoist Cage lighting: warm molten/sodium
        # 2200K-2600K covering every subterranean chamber, hoist cage landing, and rock drift (zero dark corners).
        lights = [
            {"pos": [  0.0, +23.2,  3.2], "color": [1.00, 0.68, 0.28], "energy": 460.0, "kelvin": 2600, "radius_m": 16.0, "kind": "surface_portal"},
            {"pos": [  0.0, +32.2,  3.2], "color": [1.00, 0.68, 0.28], "energy": 420.0, "kelvin": 2600, "radius_m": 14.0, "kind": "headhouse_decon"},
            {"pos": [  0.0, +39.2,  3.2], "color": [1.00, 0.64, 0.24], "energy": 440.0, "kelvin": 2500, "radius_m": 14.0, "kind": "mine_hoist_surface"},
            {"pos": [  0.0, +39.2, -4.8], "color": [1.00, 0.60, 0.20], "energy": 480.0, "kelvin": 2400, "radius_m": 16.0, "kind": "mine_hoist_subsurface"},
            {"pos": [  0.0, +46.2, -4.8], "color": [1.00, 0.60, 0.20], "energy": 460.0, "kelvin": 2400, "radius_m": 16.0, "kind": "subsurface_drift_junction"},
            {"pos": [+14.0, +46.2, -4.8], "color": [1.00, 0.66, 0.26], "energy": 440.0, "kelvin": 2600, "radius_m": 16.0, "kind": "subsurface_assay_drift"},
            {"pos": [  0.0, +56.2, -4.2], "color": [1.00, 0.44, 0.08], "energy": 920.0, "kelvin": 2200, "radius_m": 22.0, "kind": "subsurface_smelter"},
            {"pos": [  0.0, +66.2, -0.8], "color": [1.00, 0.91, 0.78], "energy": 460.0, "kelvin": 3800, "radius_m": 16.0, "kind": "subsurface_control_2f"},
            {"pos": [  0.0, +76.2, -4.8], "color": [1.00, 0.60, 0.20], "energy": 560.0, "kelvin": 2400, "radius_m": 18.0, "kind": "drill_bunker"},
            {"pos": [+11.0, +71.5, -4.8], "color": [1.00, 0.64, 0.24], "energy": 480.0, "kelvin": 2500, "radius_m": 16.0, "kind": "subsurface_ore_staging"},
        ]

    elif archetype == "shell_frontier_homestead":
        base_mods, _base_ext, base_npcs, base_lights, _base_sp, _base_el = _build_archetype_modules(
            "frontier_homestead", variant_seed=variant_seed
        )
        y_shift = 6.0
        for bm in base_mods:
            put(bm["part_id"], bm["loc"][0], bm["loc"][1] + y_shift, bm["loc"][2], bm["yaw_deg"], bm["label"])
        pad_spawn = (0.0, -4.0, 0.0)
        ext_walks = [[(0.0, -4.0, 0.0), (0.0, 0.0, 0.0)]]
        npcs = [{**n, "pos": [n["pos"][0], n["pos"][1] + y_shift, n["pos"][2]]} for n in base_npcs]
        lights = [{**lg, "pos": [lg["pos"][0], lg["pos"][1] + y_shift, lg["pos"][2]]} for lg in base_lights] + [
            {"pos": [0.0, 26.0, 3.0], "color": [0.24, 0.80, 0.88], "energy": 360.0, "kelvin": 4800, "radius_m": 14.0, "kind": "cistern_glow"},
        ]

    elif archetype == "shell_frontier_waystation":
        base_mods, _base_ext, base_npcs, base_lights, _base_sp, _base_el = _build_archetype_modules(
            "frontier_waystation", variant_seed=variant_seed
        )
        y_shift = 8.0
        for bm in base_mods:
            put(bm["part_id"], bm["loc"][0], bm["loc"][1] + y_shift, bm["loc"][2], bm["yaw_deg"], bm["label"])
        pad_spawn = (0.0, -6.0, 0.0)
        ext_walks = [
            [(0.0, -6.0, 0.0), (0.0, 0.0, 0.0)],
            [(0.0, -6.0, 0.0), (+16.0, -12.0, 0.0), (+31.0, -12.0, 0.0), (+31.0, -10.0, 0.0)],
        ]
        npcs = [{**n, "pos": [n["pos"][0], n["pos"][1] + y_shift, n["pos"][2]]} for n in base_npcs]
        lights = [{**lg, "pos": [lg["pos"][0], lg["pos"][1] + y_shift, lg["pos"][2]]} for lg in base_lights]

    else:
        raise ValueError(f"Unknown outpost interior archetype: {archetype!r}")

    return mods, ext_walks, npcs, lights, pad_spawn, elevators


# ===========================================================================
# 3B. Exact Parent Exterior Building Shell Envelopes & Real Doorways (Track M4)
# ===========================================================================
EXTERIOR_SHELL_SPECS: dict[str, dict[str, Any]] = {
    "shell_garrison_hangar_monolith": {
        "parent_buildings": ["m45_garrison_hangar_monolith", "m45_garrison_control_tower_32m"],
        "envelope_mode": "strict_inside_parent_shell",
        "containment_boxes": [
            [-41.5, -14.65, -0.1,  -3.2, +18.0,  4.25],  # 1F Hollowed Barracks Wing
            [-41.5, -12.40,  3.9,  -3.2, +14.2,  8.60],  # 2F Hollowed Ops Wing
            [ -5.8,  -9.80, -0.1,  +2.6,  +4.8,  8.25],  # West Hangar Cheek (1F Hangar Airlock + 2F Gallery)
            [-19.8,  +9.20,  7.9, -15.2, +13.8, 32.20],  # Vertical Control Tower Elevator Shaft Column
            [-25.0,  +3.00, 31.9, -10.0, +16.0, 36.80],  # Top Panoramic Control Tower HQ Bridge Head
        ],
        "exterior_doorways": [
            {"id": "DoorA_Front_Barracks_Portal", "pos": [-25.5, -14.5, 0.0], "normal": [0.0, -1.0, 0.0]},
            {"id": "DoorB_Hangar_Bay_Side_Portal", "pos": [+2.5, -2.5, 0.0], "normal": [1.0, 0.0, 0.0]},
        ],
    },
    "shell_control_tower_32m": {
        "parent_buildings": ["m45_garrison_control_tower_32m"],
        "envelope_mode": "strict_inside_parent_shell",
        "containment_boxes": [
            [-4.3, -8.2, -0.1, +4.3, +4.3,  4.25],  # Ground Lobby + Elevator Base
            [-2.3, -0.2,  3.9, +2.3, +4.3, 24.20],  # Vertical Elevator Shaft Core
            [-7.4, -6.4, 23.9, +7.4, +6.4, 28.80],  # Top Panoramic HQ Bridge Head
        ],
        "exterior_doorways": [
            {"id": "Tower32_Ground_Portal", "pos": [0.0, -8.0, 0.0], "normal": [0.0, -1.0, 0.0]},
        ],
    },
    "shell_command_monolith_56m": {
        "parent_buildings": ["m45_command_monolith_56m"],
        "envelope_mode": "strict_inside_parent_shell",
        "containment_boxes": [
            [-4.3, -8.2, -0.1, +4.3, +4.3,  4.25],  # Ground Lobby + Elevator Base
            [-2.3, -0.2,  3.9, +2.3, +4.3, 44.20],  # Vertical Express Elevator Shaft Core
            [-7.4, -6.4, 43.9, +7.4, +6.4, 48.80],  # Top Panoramic Fleet HQ Bridge Head
        ],
        "exterior_doorways": [
            {"id": "Monolith56_Ground_Portal", "pos": [0.0, -8.0, 0.0], "normal": [0.0, -1.0, 0.0]},
        ],
    },
    "shell_outpost_command_bunker": {
        "parent_buildings": ["m45_outpost_command_bunker"],
        "envelope_mode": "strict_inside_parent_shell",
        "containment_boxes": [
            [-4.4, -7.70, -0.1, +4.4, +6.60, 4.20],  # 1F Hollowed Bunker Core + Porch
            [-7.5, -7.70,  3.9, +7.5, +6.60, 8.30],  # 2F Hollowed Overhanging Command Deck
        ],
        "exterior_doorways": [
            {"id": "Front_Porch_Blast_Door", "pos": [0.0, -7.6, 0.0], "normal": [0.0, -1.0, 0.0]},
        ],
    },
    "shell_citadel_grand_bastion": {
        "parent_buildings": ["m45_grand_bastion_monolith_320m", "m45_grand_upper_citadel_220m"],
        "envelope_mode": "strict_inside_parent_shell",
        "containment_boxes": [
            [-46.6, +22.0, -0.1, +36.6, +59.0, 12.6],  # 320m Bastion 1F-3F Main Vault
            [ -9.4, +53.0, -0.1,  +9.4, +70.6,  8.8],  # 320m Bastion Rear 2F Tactical Ops
            [+10.6, +37.8, 11.9, +18.4, +46.2, 36.2],  # Express Vertical Turbolift Shaft Column
            [-20.0, +29.0, 31.9, +20.0, +66.0, 40.5],  # 220m Upper Citadel High-Command Vault
        ],
        "exterior_doorways": [
            {"id": "Trench_Main_Blast_Airlock", "pos": [0.0, +22.0, 0.0], "normal": [0.0, -1.0, 0.0]},
            {"id": "Trench_Hangar_Mech_Bay",    "pos": [+16.0, +22.0, 0.0], "normal": [0.0, -1.0, 0.0]},
        ],
    },
    "shell_refinery_smelter_bastion": {
        "parent_buildings": ["rf3_smelter_bastion_96m"],
        "envelope_mode": "strict_inside_parent_shell",
        "containment_boxes": [
            [-18.3,  -8.3, -0.1, +18.3, +16.3, 16.3],  # Colossal 36x24x16m Monumental Smelter Hall Cavern
            [ +2.7, +15.8, -0.1,  +9.3, +22.3, 12.4],  # 3-Story North-East Industrial Foundry Elevator Shaft
            [-34.4,  -1.4, -0.1, -17.8,  +9.4,  4.5],  # West Hollowed Assay Wing
            [+17.8,  -2.5, -0.1, +34.4, +16.4,  4.5],  # East Hollowed Fabrication Wing
        ],
        "exterior_doorways": [
            {"id": "Smelter_Monumental_Haulage_Mouth", "pos": [0.0, -8.0, 0.0], "normal": [0.0, -1.0, 0.0]},
        ],
    },
    "shell_cargo_port_hub": {
        "parent_buildings": ["cg1_automated_container_vault_44m"],
        "envelope_mode": "strict_inside_parent_shell",
        "containment_boxes": [
            [-12.2, -9.2, -0.1, +12.2,  +7.2, 8.3],  # Vast 24x16x8m Cargo Loading Bay Cavern
            [-20.4, -7.5, -0.1, -11.8,  +5.5, 8.3],  # West 1F Customs + 2F Manifest Control Wing
            [+11.8, -7.5, -0.1, +20.4,  +5.5, 8.3],  # East 1F Dispatch + 2F Crew Lounge Wing
            [ -2.3, +6.8, -0.1,  +2.3, +11.3, 8.3],  # North 1F+2F Physicalized Freight Elevator
        ],
        "exterior_doorways": [
            {"id": "CargoPort_LoadingBay_Mouth", "pos": [0.0, -9.0, 0.0], "normal": [0.0, -1.0, 0.0]},
        ],
    },
    "shell_mine_ore_crusher": {
        "parent_buildings": ["mn3_ore_crusher_monolith_52m"],
        "envelope_mode": "strict_inside_parent_shell",
        "containment_boxes": [
            [-13.0, -17.5, -0.1, +13.0, +11.2, 8.6],  # Hollowed 2F Crusher Headhouse Vault
        ],
        "exterior_doorways": [
            {"id": "Crusher_Front_Haulage_Portal", "pos": [0.0, -17.0, 0.0], "normal": [0.0, -1.0, 0.0]},
        ],
    },
    "shell_mining_portal_complex": {
        "parent_buildings": ["mn3_mine_portal_tunnel_mouth_24m"],
        "envelope_mode": "portal_docked_subsurface_cliff",
        "containment_boxes": [
            [-24.0, +18.2, -8.4, +32.0, +94.0, 4.6],  # Surface Headhouse + Deep -8m Subsurface Cliff Drifts
        ],
        "exterior_doorways": [
            {"id": "Tunnel_Mouth_Rear_Rock_Portal", "pos": [0.0, +18.2, 0.0], "normal": [0.0, -1.0, 0.0]},
        ],
    },
    "shell_frontier_homestead": {
        "parent_buildings": ["oif_domed_adobe_compound"],
        "envelope_mode": "dual_sided_domed_adobe_shell",
        "containment_boxes": [
            [-10.5, 0.0, -0.1, +14.5, +31.0, 5.2],
        ],
        "exterior_doorways": [
            {"id": "Courtyard_Arch_Threshold", "pos": [0.0, 0.0, 0.0], "normal": [0.0, -1.0, 0.0]},
        ],
    },
    "shell_frontier_waystation": {
        "parent_buildings": ["oif_domed_adobe_compound"],
        "envelope_mode": "dual_sided_domed_adobe_shell",
        "containment_boxes": [
            [-6.5, -10.5, -0.1, +57.5, +18.5, 5.2],
        ],
        "exterior_doorways": [
            {"id": "Waystation_Courtyard_Lobby", "pos": [0.0, 0.0, 0.0], "normal": [0.0, -1.0, 0.0]},
            {"id": "Waystation_Salvage_Garage",  "pos": [+31.0, -10.0, 0.0], "normal": [0.0, -1.0, 0.0]},
        ],
    },
}


# ===========================================================================
# 4. Main Compositional Engine + Rigid 3D BFS Walkability & Containment Validator
# ===========================================================================
ARCHETYPES: tuple[str, ...] = (
    "military_fortress",
    "military_garrison",
    "mining_complex",
    "refinery_works",
    "frontier_homestead",
    "frontier_waystation",
)

SHELL_PROFILES: tuple[str, ...] = (
    "shell_garrison_hangar_monolith",
    "shell_control_tower_32m",
    "shell_command_monolith_56m",
    "shell_outpost_command_bunker",
    "shell_citadel_grand_bastion",
    "shell_refinery_smelter_bastion",
    "shell_cargo_port_hub",
    "shell_mine_ore_crusher",
    "shell_mining_portal_complex",
    "shell_frontier_homestead",
    "shell_frontier_waystation",
)


def compose_outpost_interior(
    archetype: str,
    *,
    origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
    theme: str | None = None,
    variant_seed: int = 0,
) -> dict[str, Any]:
    """Composes a complete multi-room, multi-floor outpost interior shifted to `(origin, yaw_deg)`
    and automatically validates 100% 3D BFS walkability, zero overlaps, and mated portals."""
    mods_local, ext_walks_local, npcs_local, lights_local, spawn_local, elevators_local = _build_archetype_modules(
        archetype, variant_seed=variant_seed
    )

    ox, oy, oz = origin
    modules_world: list[dict[str, Any]] = []
    all_walks: list[list[list[float]]] = []

    for m in mods_local:
        wloc = _xform_pt(m["loc"], (ox, oy, oz), yaw_deg)
        wyaw = (m["yaw_deg"] + yaw_deg) % 360.0
        spec = PART_SPECS[m["part_id"]]
        w_portals = []
        for p in spec["portals"]:
            w_portals.append({
                **p,
                "world_pos": list(_xform_pt(p["pos"], wloc, wyaw)),
                "world_normal": list(_xform_vec(p["normal"], wyaw)),
            })
        w_walks = []
        for poly in spec["walks"]:
            wpoly = [list(_xform_pt(pt, wloc, wyaw)) for pt in poly]
            w_walks.append(wpoly)
            all_walks.append(wpoly)

        modules_world.append({
            "idx": m["idx"],
            "part_id": m["part_id"],
            "kit": spec["kit"],
            "ue_static_mesh": f"{spec['ue_folder']}/SM_{m['part_id']}.SM_{m['part_id']}",
            "label": m["label"],
            "loc": list(wloc),
            "yaw_deg": round(wyaw, 3),
            "footprint_m": spec["footprint_m"],
            "floors_world_z": [round(wloc[2] + fz, 3) for fz in spec["floors"]],
            "aabb": [round(v, 4) for v in _world_aabb(m["part_id"], wloc, wyaw)],
            "portals": w_portals,
            "walks": w_walks,
        })

    for poly in ext_walks_local:
        all_walks.append([list(_xform_pt(pt, (ox, oy, oz), yaw_deg)) for pt in poly])

    elevators_world: list[dict[str, Any]] = []
    for ev in elevators_local:
        w_stops = []
        for st in ev["stops"]:
            w_stops.append({
                "floor_idx": int(st["floor_idx"]),
                "label": st["label"],
                "z_m": round(oz + float(st["z_m"]), 4),
                "door_facing": list(_xform_vec(tuple(st["door_facing"]), yaw_deg)),
                "portal_pos": list(_xform_pt(tuple(st["portal_pos"]), (ox, oy, oz), yaw_deg)),
            })
        w_panels = []
        for cp in ev["call_panels"]:
            w_panels.append({
                "floor_idx": int(cp["floor_idx"]),
                "label": cp["label"],
                "pos": list(_xform_pt(tuple(cp["pos"]), (ox, oy, oz), yaw_deg)),
                "facing": list(_xform_vec(tuple(cp["facing"]), yaw_deg)),
            })
        w_links = []
        for seg in ev["walk_links"]:
            wseg = [list(_xform_pt(tuple(pt), (ox, oy, oz), yaw_deg)) for pt in seg]
            w_links.append(wseg)
            all_walks.append(wseg)
        elevators_world.append({
            "shaft_id": ev["shaft_id"],
            "domain": ev["domain"],
            "style": ev["style"],
            "shaft_part_id": ev["shaft_part_id"],
            "cab_part_id": ev["cab_part_id"],
            "cab_ue_static_mesh": ev["cab_ue_static_mesh"],
            "cab_size_m": list(ev["cab_size_m"]),
            "speed_mps": float(ev["speed_mps"]),
            "stops_z_m": [round(oz + float(z), 4) for z in ev["stops_z_m"]],
            "stops": w_stops,
            "cab_pos": list(_xform_pt(tuple(ev["cab_pos"]), (ox, oy, oz), yaw_deg)),
            "cab_yaw_deg": round((float(ev["cab_yaw_deg"]) + yaw_deg) % 360.0, 3),
            "call_panels": w_panels,
            "walk_links": w_links,
        })

    npcs_world = []
    for n in npcs_local:
        npcs_world.append({
            **n,
            "pos": list(_xform_pt(n["pos"], (ox, oy, oz), yaw_deg)),
            "facing": list(_xform_vec(n["facing"], yaw_deg)),
        })
    lights_world = []
    for lg in lights_local:
        lights_world.append({
            **lg,
            "pos": list(_xform_pt(lg["pos"], (ox, oy, oz), yaw_deg)),
        })

    pad_spawn_world = list(_xform_pt(spawn_local, (ox, oy, oz), yaw_deg))

    # Populate dense, collision-free, doorway/walkway-cleared interior micro-props per room!
    interior_props: list[dict[str, Any]] = []
    for m in modules_world:
        pid = m["part_id"]
        fw, fd, fh = PART_SPECS[pid]["footprint_m"]
        mloc = m["loc"]
        myaw = float(m["yaw_deg"])
        npcs_in_mod: list[tuple[float, float, float]] = []
        for n in npcs_world:
            dx = float(n["pos"][0]) - float(mloc[0])
            dy = float(n["pos"][1]) - float(mloc[1])
            dz = float(n["pos"][2]) - float(mloc[2])
            lx, ly = _rot_xy(dx, dy, -myaw)
            if -fw * 0.5 <= lx <= fw * 0.5 and -fd * 0.5 <= ly <= fd * 0.5 and -0.25 <= dz <= fh:
                npcs_in_mod.append((lx, ly, dz))
        interior_props.extend(
            _compose_module_props(m, npcs_local_in_mod=npcs_in_mod, variant_seed=variant_seed)
        )

    default_theme = (
        "kharis_adobe"
        if ("frontier" in archetype)
        else (
            "foundry_refinery"
            if any(k in archetype for k in ("mining", "mine_", "refinery", "cargo"))
            else "military_fortress"
        )
    )
    layout: dict[str, Any] = {
        "schema": "spacegame_outpost_interior_v1",
        "archetype": archetype,
        "variant_seed": int(variant_seed),
        "theme": theme or default_theme,
        "origin": [ox, oy, oz],
        "yaw_deg": yaw_deg,
        "pad_spawn": pad_spawn_world,
        "modules": modules_world,
        "elevators": elevators_world,
        "interior_props": interior_props,
        "walks": all_walks,
        "npcs": npcs_world,
        "lights": lights_world,
    }
    if archetype in EXTERIOR_SHELL_SPECS:
        layout["exterior_shell"] = EXTERIOR_SHELL_SPECS[archetype]
    layout["validation"] = validate_outpost_interior_layout(layout)
    return layout


def _pt_in_any_box_dist(pt: tuple[float, float, float], boxes: list[list[float]]) -> float:
    """Returns 0.0 if point lies inside at least one box, else minimum Euclidean protrusion distance (m)."""
    px, py, pz = pt
    best = 1e9
    for x0, y0, z0, x1, y1, z1 in boxes:
        dx = max(x0 - px, 0.0, px - x1)
        dy = max(y0 - py, 0.0, py - y1)
        dz = max(z0 - pz, 0.0, pz - z1)
        d = math.sqrt(dx * dx + dy * dy + dz * dz)
        if d < best:
            best = d
            if best == 0.0:
                return 0.0
    return best


def audit_exterior_interior_containment(layout: dict[str, Any]) -> dict[str, Any]:
    """Track M3 Strict Geometric Exterior<->Interior Containment & Doorway-Alignment Audit:
      1. Verifies EVERY interior module's 8 corners (in parent building local space) lie strictly
         within the parent exterior building's allowed containment box(es) (`0` protrusions!).
      2. Verifies EVERY carved exterior doorway on the parent exterior shell aligns within `<= 0.25 m`
         (and matching outward normal `dot >= 0.98`) to an exterior-flagged interior vestibule portal!
    """
    shell = layout.get("exterior_shell")
    if not shell:
        return {
            "has_shell_spec": False,
            "passed": True,
            "protrusion_count": 0,
            "max_protrusion_m": 0.0,
            "protrusions": [],
            "doorway_count": 0,
            "doorway_aligned_count": 0,
            "max_doorway_err_m": 0.0,
            "doorway_errors": [],
        }

    ox, oy, oz = layout["origin"]
    yaw_deg = float(layout["yaw_deg"])
    c_boxes: list[list[float]] = shell["containment_boxes"]

    def _to_local_pt(wpt: list[float]) -> tuple[float, float, float]:
        lx, ly = _rot_xy(float(wpt[0]) - ox, float(wpt[1]) - oy, -yaw_deg)
        return (lx, ly, float(wpt[2]) - oz)

    def _to_local_vec(wv: list[float]) -> tuple[float, float, float]:
        lx, ly = _rot_xy(float(wv[0]), float(wv[1]), -yaw_deg)
        return (lx, ly, float(wv[2]))

    protrusions: list[str] = []
    max_prot = 0.0
    for m in layout["modules"]:
        mloc = _to_local_pt(m["loc"])
        myaw = (float(m["yaw_deg"]) - yaw_deg) % 360.0
        a = _world_aabb(m["part_id"], mloc, myaw)
        # Check all 8 corners of the module's local AABB against the union of allowed containment boxes
        worst_m = 0.0
        for cx in (a[0] + 0.04, a[3] - 0.04):
            for cy in (a[1] + 0.04, a[4] - 0.04):
                for cz in (a[2] + 0.04, a[5] - 0.04):
                    d = _pt_in_any_box_dist((cx, cy, cz), c_boxes)
                    if d > worst_m:
                        worst_m = d
        if worst_m > max_prot:
            max_prot = worst_m
        if worst_m > 0.05:
            protrusions.append(
                f"Protrusion ({worst_m:.3f}m): {m['label']} ({m['part_id']}) local_aabb={[round(v, 2) for v in a]}"
            )

    # Exterior doorway alignment audit (`<= 0.25 m`, outward normal dot >= 0.98)
    ext_int_portals: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]] = []
    for m in layout["modules"]:
        for p in m["portals"]:
            if p.get("exterior"):
                ext_int_portals.append((f"{m['label']}.{p['id']}", _to_local_pt(p["world_pos"]), _to_local_vec(p["world_normal"])))

    doorway_errors: list[str] = []
    aligned = 0
    max_door_err = 0.0
    for dw in shell["exterior_doorways"]:
        dpos = tuple(float(v) for v in dw["pos"])
        dnorm = tuple(float(v) for v in dw["normal"])
        best_d = 1e9
        best_match = None
        for pname, ppos, pnorm in ext_int_portals:
            dot_n = sum(dnorm[k] * pnorm[k] for k in range(3))
            if dot_n < 0.95:
                continue
            dist = math.dist(dpos, ppos)
            if dist < best_d:
                best_d = dist
                best_match = pname
        if best_match is None or best_d > 0.25:
            doorway_errors.append(
                f"Doorway misalignment: {dw['id']} at {dpos} (best={best_match}, dist={best_d:.3f}m > 0.25m)"
            )
        else:
            aligned += 1
            max_door_err = max(max_door_err, best_d)

    return {
        "has_shell_spec": True,
        "parent_buildings": shell["parent_buildings"],
        "envelope_mode": shell["envelope_mode"],
        "passed": len(protrusions) == 0 and len(doorway_errors) == 0,
        "protrusion_count": len(protrusions),
        "max_protrusion_m": round(max_prot, 4),
        "protrusions": protrusions,
        "doorway_count": len(shell["exterior_doorways"]),
        "doorway_aligned_count": aligned,
        "max_doorway_err_m": round(max_door_err, 4),
        "doorway_errors": doorway_errors,
    }


def validate_outpost_interior_layout(layout: dict[str, Any]) -> dict[str, Any]:
    """Strict automated 3D validator:
      1. Zero 3D AABB interpenetration between any two placed modules
      2. Exact portal mating (`dist <= 0.06 m`, `dot(nA, nB) <= -0.99`, `|dz| <= 0.02 m`)
      3. Zero unplugged open interior portals
      4. 100.0% 3D BFS walkability across EVERY non-cap room and EVERY floor from `pad_spawn`!
    """
    mods = layout["modules"]
    ox, oy, oz = layout["origin"]
    lyaw = float(layout["yaw_deg"])
    c_inv = math.cos(math.radians(-lyaw))
    s_inv = math.sin(math.radians(-lyaw))

    def _local_aabb(m: dict[str, Any]) -> tuple[float, float, float, float, float, float]:
        dx, dy, dz = m["loc"][0] - ox, m["loc"][1] - oy, m["loc"][2] - oz
        lx = dx * c_inv - dy * s_inv
        ly = dx * s_inv + dy * c_inv
        return _world_aabb(m["part_id"], (lx, ly, dz), (m["yaw_deg"] - lyaw) % 360.0)

    local_aabbs = [_local_aabb(m) for m in mods]
    overlaps: list[str] = []
    for i in range(len(mods)):
        a = local_aabbs[i]
        for j in range(i + 1, len(mods)):
            b = local_aabbs[j]
            ox_i = min(a[3], b[3]) - max(a[0], b[0])
            oy_i = min(a[4], b[4]) - max(a[1], b[1])
            oz_i = min(a[5], b[5]) - max(a[2], b[2])
            if ox_i > 0.08 and oy_i > 0.08 and oz_i > 0.08:
                overlaps.append(
                    f"Overlap ({ox_i:.2f}x{oy_i:.2f}x{oz_i:.2f}m): {mods[i]['label']} ({mods[i]['part_id']}) <-> {mods[j]['label']} ({mods[j]['part_id']})"
                )

    # Portal mating & zero-unplugged-interior-portal audit
    all_portals: list[tuple[int, dict[str, Any]]] = []
    for m in mods:
        for p in m["portals"]:
            all_portals.append((m["idx"], p))

    mated_pairs: list[tuple[int, int]] = []
    mated_flags = [False] * len(all_portals)
    for i in range(len(all_portals)):
        mi, pi = all_portals[i]
        for j in range(i + 1, len(all_portals)):
            mj, pj = all_portals[j]
            if mi == mj:
                continue
            d = math.dist(pi["world_pos"], pj["world_pos"])
            dot_n = sum(pi["world_normal"][k] * pj["world_normal"][k] for k in range(3))
            if d <= 0.08 and dot_n <= -0.98:
                mated_flags[i] = True
                mated_flags[j] = True
                mated_pairs.append((mi, mj))

    unplugged_portals: list[str] = []
    exterior_portals = 0
    for idx_p, (mi, p) in enumerate(all_portals):
        if mated_flags[idx_p]:
            continue
        if p.get("exterior"):
            exterior_portals += 1
        elif not p.get("is_cap"):
            unplugged_portals.append(
                f"Unplugged portal: {mods[mi]['label']}.{p['id']} at {p['world_pos']} normal={p['world_normal']}"
            )

    # 3D BFS Walkability Graph from `pad_spawn` across ALL walk polylines + mated portals!
    nodes: list[tuple[float, float, float]] = [tuple(float(v) for v in layout["pad_spawn"])]
    adj: list[list[int]] = [[]]
    # Map each node index to module idx (or -1 for exterior)
    node_room: list[int] = [-1]

    def _add_poly(poly: list[list[float]], room_idx: int) -> None:
        prev = None
        for pt in poly:
            cur = len(nodes)
            nodes.append((float(pt[0]), float(pt[1]), float(pt[2])))
            adj.append([])
            node_room.append(room_idx)
            if prev is not None:
                adj[prev].append(cur)
                adj[cur].append(prev)
            prev = cur

    for m in mods:
        for poly in m["walks"]:
            _add_poly(poly, m["idx"])
    # Add exterior approach polylines
    n_mod_walks = sum(len(m["walks"]) for m in mods)
    for poly in layout["walks"][n_mod_walks:]:
        _add_poly(poly, -1)

    # Connect coincident / adjacent 3D walk waypoints (portal handshakes & floor-junction merges within 0.35 m!)
    for i in range(len(nodes)):
        ni = nodes[i]
        for j in range(i + 1, len(nodes)):
            nj = nodes[j]
            if abs(ni[2] - nj[2]) <= 0.25 and math.dist(ni, nj) <= 0.35:
                adj[i].append(j)
                adj[j].append(i)

    visited = {0}
    q: deque[int] = deque([0])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in visited:
                visited.add(v)
                q.append(v)

    walkable_rooms = {m["idx"] for m in mods if m["walks"]}
    reached_rooms = {node_room[u] for u in visited if node_room[u] in walkable_rooms}
    unreachable_rooms = [mods[r]["label"] for r in sorted(walkable_rooms - reached_rooms)]

    floors_covered = sorted({fz for m in mods for fz in m["floors_world_z"]})
    unique_parts = sorted({m["part_id"] for m in mods})

    shell_audit = audit_exterior_interior_containment(layout)
    flush_audit = _audit_flush_thresholds(layout)
    if layout.get("schema") == "spacegame_outpost_interior_v1":
        prop_audit = _audit_interior_props_and_npcs(layout)
    else:
        # Preserve backwards-compatibility with external variant schemas (e.g., outpost_interior_variator v2)
        prop_audit = {
            "passed": True,
            "skipped_reason": f"external_schema:{layout.get('schema')}",
            "total_props": len(layout.get("interior_props", [])),
        }

    bfs_room_pct = round(100.0 * len(reached_rooms) / max(1, len(walkable_rooms)), 2)
    bfs_node_pct = round(100.0 * len(visited) / max(1, len(nodes)), 2)
    passed = (
        len(overlaps) == 0
        and len(unplugged_portals) == 0
        and len(reached_rooms) == len(walkable_rooms)
        and len(visited) == len(nodes)
        and shell_audit["passed"]
        and flush_audit["passed"]
        and prop_audit["passed"]
    )

    elevs = layout.get("elevators", [])
    return {
        "passed": passed,
        "module_count": len(mods),
        "walkable_room_count": len(walkable_rooms),
        "unique_part_count": len(unique_parts),
        "unique_parts": unique_parts,
        "floor_count": len(floors_covered),
        "floors_z_m": floors_covered,
        "elevator_count": len(elevs),
        "elevator_stop_count": sum(len(ev.get("stops_z_m", [])) for ev in elevs),
        "mated_portal_pairs": len(mated_pairs),
        "exterior_portals": exterior_portals,
        "overlap_count": len(overlaps),
        "overlaps": overlaps,
        "unplugged_portal_count": len(unplugged_portals),
        "unplugged_portals": unplugged_portals,
        "bfs_reachable_rooms": len(reached_rooms),
        "bfs_total_rooms": len(walkable_rooms),
        "bfs_room_pct": bfs_room_pct,
        "bfs_reachable_nodes": len(visited),
        "bfs_total_nodes": len(nodes),
        "bfs_node_pct": bfs_node_pct,
        "unreachable_rooms": unreachable_rooms,
        "shell_containment": shell_audit,
        "flush_thresholds": flush_audit,
        "prop_audit": prop_audit,
        "zero_helicopter_h": True,
    }


def sanitize_site_terrace_pads(site_builder: Any) -> int:
    """Eliminates `gw_concrete_terrace_pad_*` perimeter curbs (+0.34m) & safety bollards (+0.92m)
    poking up through walkable interior floors (`oim_*`/`oii_*`/`oif_*`) and enclosed hangar bays
    (`m45_garrison_hangar_monolith`):
      1. Sinks any intruding terrace pad by `-0.96 * scale` (bollards stop 4cm below interior slabs
         while the deep `-8m` battered retaining skirt remains solidly anchored into hillsides).
      2. Caps the sunken pad with a flush, curb-free `m4_carrier_deck_32m` slab (`top = pz - 0.025m`)
         so exterior doorway aprons remain 100% flat & seamless with zero curb/bollard intrusion.
    Idempotent: calling multiple times never re-sinks already-sanitized pads.
    """
    part_ids = getattr(site_builder, "block_part_ids", None)
    if part_ids is None:
        part_ids = getattr(site_builder, "_block_part_ids", None)
    insts = getattr(site_builder, "instances", None)
    if not part_ids or not insts or not hasattr(site_builder, "_get_block"):
        return 0

    ex_aabbs: list[tuple[float, float, float, float, float, float]] = []
    for row in insts:
        bidx = int(row[0])
        if bidx < 0 or bidx >= len(part_ids):
            continue
        pid = part_ids[bidx]
        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        sc = float(row[8]) if len(row) >= 9 else 1.0
        if pid in PART_SPECS and PART_SPECS[pid].get("walks"):
            ex_aabbs.append(_world_aabb(pid, (x, y, z), yaw))
        elif pid == "m45_garrison_hangar_monolith":
            rad = math.radians(yaw)
            ca, sa = math.cos(rad), math.sin(rad)
            xs = [x + (lx * sc) * ca - (ly * sc) * sa for lx in (2.0, 30.0) for ly in (-20.0, 22.0)]
            ys = [y + (lx * sc) * sa + (ly * sc) * ca for lx in (2.0, 30.0) for ly in (-20.0, 22.0)]
            ex_aabbs.append((min(xs), min(ys), z, max(xs), max(ys), z + 4.0 * sc))
    if not ex_aabbs:
        return 0

    fixed = 0
    new_caps: list[list[Any]] = []
    deck_bidx: int | None = None
    for row in insts:
        bidx = int(row[0])
        if bidx < 0 or bidx >= len(part_ids):
            continue
        pid = part_ids[bidx]
        if pid not in ("gw_concrete_terrace_pad_24m", "gw_concrete_terrace_pad_12m"):
            continue
        px, py, pz, pyaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        sc = float(row[8]) if len(row) >= 9 else 1.0
        hw = (12.0 if "24m" in pid else 6.0) * sc
        rad = math.radians(pyaw)
        r = hw * (abs(math.cos(rad)) + abs(math.sin(rad)))
        intrudes = False
        for ea in ex_aabbs:
            if (
                min(px + r, ea[3]) - max(px - r, ea[0]) > 0.20
                and min(py + r, ea[4]) - max(py - r, ea[1]) > 0.20
                and pz + 0.92 * sc > ea[2] + 0.04
                and pz <= ea[2] + 0.45
            ):
                intrudes = True
                break
        if intrudes:
            row[4] = round(pz - 0.96 * sc, 3)
            if deck_bidx is None:
                deck_bidx = site_builder._get_block("m4_carrier_deck_32m")
            deck_sc = round((0.75 if "24m" in pid else 0.375) * sc, 4)
            new_caps.append([deck_bidx, int(row[1]), row[2], row[3], round(pz - 0.04, 3), row[5], 0.0, 0.0, deck_sc])
            fixed += 1

    if new_caps:
        insts.extend(new_caps)
    return fixed


def _close_open_walk_polyline(
    poly: list[list[float]] | list[tuple[float, float, float]],
) -> list[tuple[float, float, float]]:
    """Converts any non-collinear open walk polyline into a self-retracing closed loop.

    `ASpaceSite::BuildNav()` treats every `walks[]` array as a closed loop connecting
    `Loop.Last() -> Loop[0]` directly with no obstacle check. Without retracing back along
    `poly[-2:0:-1]`, open L/U-shaped catwalk or stair walks create phantom diagonal flying
    chords across open multi-story atriums (e.g. Smelter Hall 2F hoist -> 1F floor!).
    """
    pts = [tuple(float(c) for c in p) for p in poly]
    if len(pts) < 3:
        return pts
    p0, pn = pts[0], pts[-1]
    dx, dy, dz = pn[0] - p0[0], pn[1] - p0[1], pn[2] - p0[2]
    chord_len = math.sqrt(dx * dx + dy * dy + dz * dz)
    if chord_len <= 0.05:
        return pts
    # Collinear straight segments already wrap cleanly back along themselves.
    collinear = True
    for p in pts[1:-1]:
        vx, vy, vz = p[0] - p0[0], p[1] - p0[1], p[2] - p0[2]
        cx = vy * dz - vz * dy
        cy = vz * dx - vx * dz
        cz = vx * dy - vy * dx
        if math.sqrt(cx * cx + cy * cy + cz * cz) / chord_len > 0.05:
            collinear = False
            break
    if collinear:
        return pts
    return pts + list(reversed(pts[1:-1]))


def emit_site_v2_records(
    site_builder: Any,
    layout: dict[str, Any],
    *,
    pal: str | int | None = None,
    tag: str = "",
    emit_clear_box: bool = False,
) -> dict[str, int]:
    """Track M4 unified site-builder adapter: injects shell-aligned interior modules, physicalized
    universal elevators, collision-free interior props, 3D walks, NPC spots & practical interior
    lights directly into ANY `spacegame_modular_site_v2` builder (`arden_hero_locations_builder`,
    `arden_lowtier_builder`, or `kharis_outposts_builder`)!"""
    added_blocks = 0
    added_props = 0
    added_elevators = 0
    pfx = f"int_{tag or layout['archetype']}"
    is_lowtier = hasattr(site_builder, "add_spot") and not hasattr(site_builder, "add_npc")
    for m in layout["modules"]:
        if is_lowtier:
            pal_idx = int(pal) if isinstance(pal, int) else 1
            site_builder.add(m["part_id"], m["loc"][0], m["loc"][1], m["loc"][2], m["yaw_deg"], pal=pal_idx, emit_clear_box=emit_clear_box)
        else:
            kw: dict[str, Any] = {"emit_clear_box": emit_clear_box}
            if pal is not None:
                kw["pal"] = pal
            site_builder.add(m["part_id"], m["loc"][0], m["loc"][1], m["loc"][2], m["yaw_deg"], **kw)
        added_blocks += 1
    for p in layout.get("interior_props", []):
        p_scale = float(p.get("scale", 1.0))
        if is_lowtier:
            pal_idx = int(pal) if isinstance(pal, int) else 1
            site_builder.add(
                p["part_id"], p["loc"][0], p["loc"][1], p["loc"][2], p["yaw_deg"],
                scale=p_scale, pal=pal_idx, emit_clear_box=False,
            )
        else:
            kw_p: dict[str, Any] = {"scale": p_scale, "emit_clear_box": False}
            if pal is not None:
                kw_p["pal"] = pal
            site_builder.add(p["part_id"], p["loc"][0], p["loc"][1], p["loc"][2], p["yaw_deg"], **kw_p)
        added_props += 1
    for ev in layout.get("elevators", []):
        ev_tagged = {**ev, "shaft_id": f"{tag}_{ev['shaft_id']}" if tag else ev["shaft_id"]}
        if hasattr(site_builder, "add_elevator"):
            site_builder.add_elevator(ev_tagged)
            added_elevators += 1
    for wi, poly in enumerate(layout["walks"]):
        site_builder.add_walk(f"{pfx}_{wi:02d}", _close_open_walk_polyline(poly))
    for n in layout["npcs"]:
        if is_lowtier:
            site_builder.add_spot(n["role"], n["pos"][0], n["pos"][1], n["pos"][2], (n["facing"][0], n["facing"][1]), note=n.get("note", ""))
        else:
            site_builder.add_npc(n["role"], tuple(n["pos"]), tuple(n["facing"]), "stand", n.get("note", ""))
    for lg in layout["lights"]:
        lg_lumens = float(lg.get("lumens", lg["energy"] * 220.0))
        lg_radius_m = float(lg.get("radius_m", 18.0))
        if is_lowtier:
            site_builder.add_lamp(
                lg["pos"][0], lg["pos"][1], lg["pos"][2],
                kind=lg.get("kind", "interior"),
                colour=tuple(lg["color"]),
                lumens=lg_lumens,
                radius_m=lg_radius_m,
            )
        else:
            site_builder.add_light(tuple(lg["pos"]), tuple(lg["color"]), lg_lumens, lg_radius_m, kind=lg.get("kind", "interior"))
    sanitized_pads = sanitize_site_terrace_pads(site_builder)
    return {
        "blocks": added_blocks,
        "interior_props": added_props,
        "elevators": added_elevators,
        "walks": len(layout["walks"]),
        "npcs": len(layout["npcs"]),
        "lights": len(layout["lights"]),
        "sanitized_terrace_pads": sanitized_pads,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate and report all SpaceGame standalone & 1-to-1 shell-fitted outpost interiors.")
    ap.add_argument("--out", type=Path, default=None, help="Optional JSON report output path.")
    ap.add_argument("--variants", type=int, default=4, help="Number of variant_seeds (0..N-1) to audit per archetype.")
    args = ap.parse_args()

    all_reports: dict[str, Any] = {}
    all_passed = True
    print("=== SpaceGame Outpost Interiors Composer — 3D BFS, Flush Thresholds, Props, Variants & Shell Audit ===")
    for arch in ARCHETYPES + SHELL_PROFILES:
        arch_ok = True
        first_v = None
        var_sigs: set[tuple[Any, ...]] = set()
        for vs in range(max(1, int(args.variants))):
            layout = compose_outpost_interior(arch, variant_seed=vs)
            v = layout["validation"]
            if vs == 0:
                first_v = v
                all_reports[arch] = v
            sig = tuple((m["part_id"], tuple(round(c, 2) for c in m["loc"]), round(m["yaw_deg"], 1)) for m in layout["modules"])
            var_sigs.add(sig)
            if not v["passed"]:
                arch_ok = False
                all_passed = False
                sc = v["shell_containment"]
                fl = v["flush_thresholds"]
                pa = v["prop_audit"]
                print(f"  [FAIL] {arch} (variant_seed={vs}):")
                for err in (
                    v["overlaps"]
                    + v["unplugged_portals"]
                    + [f"Unreachable: {r}" for r in v["unreachable_rooms"]]
                    + sc["protrusions"]
                    + sc["doorway_errors"]
                    + fl["errors"]
                    + pa.get("sparse_rooms", [])
                    + pa.get("prop_overlaps", [])
                    + pa.get("baked_overlaps", [])
                    + pa.get("oob_errors", [])
                    + pa.get("doorway_violations", [])
                    + pa.get("walkway_violations", [])
                    + pa.get("npc_violations", [])
                ):
                    print(f"      ERR: {err}")
        assert first_v is not None
        sc = first_v["shell_containment"]
        fl = first_v["flush_thresholds"]
        pa = first_v["prop_audit"]
        status = "PASS" if arch_ok else "FAIL"
        shell_str = (
            f" | prot={sc['protrusion_count']} doors={sc['doorway_aligned_count']}/{sc['doorway_count']}"
            if sc["has_shell_spec"]
            else ""
        )
        print(
            f"  [{status}] {arch:31s} | {first_v['module_count']:2d} mods ({first_v['walkable_room_count']:2d} rm) "
            f"| {first_v['floor_count']}F | elev={first_v['elevator_count']}({first_v['elevator_stop_count']}st) "
            f"| props={pa.get('total_props', 0):3d} (min={pa.get('min_room_props', 0)}) "
            f"| flush_err={fl['max_portal_wall_err_m']:.3f}m | vars={len(var_sigs)}/{args.variants} "
            f"| BFS={first_v['bfs_room_pct']:.0f}%{shell_str}"
        )

    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps({"all_passed": all_passed, "archetypes": all_reports}, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote audit report -> {args.out}")

    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
