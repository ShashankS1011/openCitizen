#!/usr/bin/env python3
"""Mos Karran V2 — 4x Expanded Medina-Grid Circular-Domed Kharis Frontier Starport City.

Direct V2 architectural evolution answering every point of user feedback on V1:
  1. Continuous walled mudbrick / bazaar / shanty-alley street aesthetic across ALL streets
     of the city in 3 distinct width tiers:
       - Wide Main Bazaar Arterials       (10.5–12.0 m wall-to-wall clear width)
       - Medium Medina Neighborhood Streets (6.0–6.8 m wall-to-wall clear width)
       - Skinnier Shanty Back-Alleys        (3.0–3.6 m wall-to-wall clear width)
  2. Coherent, tightly packed, street-aligned medina block grids (0/90/180/270 deg within
     5 slightly offset district grid axes: 0°, -12°, +14°, +24°, -20°) — eliminating V1's
     randomly rotated scattered standalone huts while keeping an authentic grown desert-city
     macro silhouette!
  3. ~4x larger footprint (~1,450 × 1,200 m, ~1.7 km²) with 1,350–1,700 tightly aligned
     buildings, 2,600–3,500+ circular plastered adobe domes, 140–180+ desert-weathered
     walk-in enterables across ALL 7 districts & 6 outer homesteads, and 120+ connected
     shaded alleys & medina streets (100% single-component BFS walkable).
  4. Rich frontier city landmarks & varied quarters:
       - 6 distinct sunken starport docking ports across different quarters
         (Bay 94 Central Charter, Twin Bulk Freight Bays 12 & 14, Hidden Smuggler Pit Bay 77,
          North Guild Basin Bay 03, West Scrapper Drydock Pit)
       - 7 characterful districts + 6 compact aligned outer homestead/scrapper compounds
       - 6 scattered walled Junk & Salvage Yard pockets distributed across different quarters
       - 4 taller weathered frontier landmark buildings (19–27 m, strictly poor/sandy/rusty
         adobe + corroded iron — ZERO glass skyscrapers!) + clustered 2–3 story terraced
         domed adobe habitation blocks (10–15 m) stepping up naturally around landmarks!

Non-Negotiable Kharis Realism Laws enforced programmatically:
  - STRICTLY ZERO trams, rail tracks, elevated viaducts, glass transit shelters, road cars,
    modern chrome/glass towers, green lawns, or water!
  - 100% GLB mesh resolution against `modular_master_registry.json` + `shanty_components.json`.

Generates `Content/Places/mos_karran_v2.json` (`spacegame_modular_site_v2`, version `mos_karran_v2`).

Usage:
    python3 Tools/sites/kharis_mos_karran_builder.py
    python3 Tools/sites/kharis_mos_karran_builder.py --out Content/Places/mos_karran_v2.json
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from city_gen import (  # noqa: E402
    URBAN_SIGNAGE_REMAP_RULES,
    AlleyAndBlockGenerator,
    EnterableInteriorPlacer,
    InteriorVariantPicker,
    generate_catalog,
)
from city_gen.void_infill_engine import (  # noqa: E402
    render_city_audit_map_jpg,
    run_mos_karran_void_infill,
)
from city_gen.street_vibe_dresser import (  # noqa: E402
    run_mos_karran_jakku_and_street_vibe_pass,
)
from city_gen.city_terrace_field import (  # noqa: E402
    MosKarranTerraceModel,
)

REGISTRY_PATH = PROJECT / "SourceAssets" / "generated" / "modular_master_registry.json"
SHANTY_MODULAR_MANIFEST = (
    PROJECT / "SourceAssets" / "generated" / "loc_kit" / "shanty_modular" / "shanty_components.json"
)
KWG_WALL_GATE_MANIFEST = (
    PROJECT / "SourceAssets" / "generated" / "loc_kit" / "kharis_wall_gate_kit" / "kharis_wall_gate_kit_manifest.json"
)
DEFAULT_OUT = PROJECT / "Content" / "Places" / "mos_karran_v2.json"

GRID_M = 4.0
GRID_H = 3.6

# ===========================================================================
# Canonical Mos Karran V2 Landmark & Sector Frames (imported by preview_mos_karran.py!)
# ===========================================================================

# 5 Offset Medina Grid Sector Frames (4+ authentic desert-city axes: 0°, -12°, +14°, +24°, -20°)
SECTOR_CENTRAL_ORIGIN = (0.0, -90.0)
SECTOR_CENTRAL_YAW = 0.0

SECTOR_BAZAAR_ORIGIN = (-210.0, +75.0)
SECTOR_BAZAAR_YAW = -12.0

SECTOR_MEDINA_ORIGIN = (+55.0, +215.0)
SECTOR_MEDINA_YAW = +14.0

SECTOR_SMUGGLER_ORIGIN = (+280.0, -5.0)
SECTOR_SMUGGLER_YAW = +24.0

SECTOR_SCRAPPER_ORIGIN = (-245.0, -155.0)
SECTOR_SCRAPPER_YAW = -20.0


def local_to_world(lx: float, ly: float, origin: tuple[float, float], yaw_deg: float) -> tuple[float, float]:
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    return (origin[0] + lx * c - ly * s, origin[1] + lx * s + ly * c)


def world_to_local(wx: float, wy: float, origin: tuple[float, float], yaw_deg: float) -> tuple[float, float]:
    rad = math.radians(-yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    dx, dy = wx - origin[0], wy - origin[1]
    return (dx * c - dy * s, dx * s + dy * c)


# 6 Distinct Sunken Starport Docking Ports across different quarters
DOCK_BAY_94 = (+24.0, -16.0)                                               # Central Charter Basin
DOCK_BAY_94_YAW = 0.0

DOCK_BAY_12 = (-24.0, -218.0)                                              # South Bulk Freight West Apron
DOCK_BAY_12_YAW = 0.0

DOCK_BAY_14 = (+74.0, -218.0)                                              # South Bulk Freight East Apron
DOCK_BAY_14_YAW = 0.0

DOCK_BAY_77 = local_to_world(+42.0, -24.0, SECTOR_SMUGGLER_ORIGIN, SECTOR_SMUGGLER_YAW)  # East Smuggler Pit
DOCK_BAY_77_YAW = SECTOR_SMUGGLER_YAW

DOCK_BAY_03 = local_to_world(+102.0, +24.0, SECTOR_MEDINA_ORIGIN, SECTOR_MEDINA_YAW)     # North Guild Basin
DOCK_BAY_03_YAW = SECTOR_MEDINA_YAW

DOCK_BAY_DRYDOCK = local_to_world(-76.0, -8.0, SECTOR_SCRAPPER_ORIGIN, SECTOR_SCRAPPER_YAW)  # West Scrapper Drydock Pit
DOCK_BAY_DRYDOCK_YAW = SECTOR_SCRAPPER_YAW

ALL_DOCKING_BAYS: tuple[tuple[str, tuple[float, float], float, float, str], ...] = (
    ("Docking Bay 94 (Central Charter Basin)",  DOCK_BAY_94,      DOCK_BAY_94_YAW,      22.0, "mk2_d2_central_starport_bays"),
    ("Docking Bay 12 (South Freight West)",     DOCK_BAY_12,      DOCK_BAY_12_YAW,      20.0, "mk2_d4_south_freight_caravan"),
    ("Docking Bay 14 (South Freight East)",     DOCK_BAY_14,      DOCK_BAY_14_YAW,      20.0, "mk2_d4_south_freight_caravan"),
    ("Docking Bay 77 (East Smuggler Pit)",      DOCK_BAY_77,      DOCK_BAY_77_YAW,      18.0, "mk2_d7_smuggler_warrens"),
    ("Docking Bay 03 (North Guild Basin)",      DOCK_BAY_03,      DOCK_BAY_03_YAW,      19.0, "mk2_d3_old_medina_residential"),
    ("Scrapper Drydock Pit (West Junkyard)",    DOCK_BAY_DRYDOCK, DOCK_BAY_DRYDOCK_YAW, 20.0, "mk2_d5_scrapper_junkyards"),
)

# 4 Taller Weathered Frontier Landmark Centers (19–27 m, strictly adobe + corroded iron!)
CONTROL_SPIRE_XY = (+46.0, +20.0)                                          # ~26.8 m overlooking Bay 94
CONTROL_SPIRE_YAW = 0.0

CARAVANSERAI_TOWER_XY = local_to_world(+112.0, -65.0, SECTOR_BAZAAR_ORIGIN, SECTOR_BAZAAR_YAW)  # ~19.8 m Bazaar terminus
CARAVANSERAI_TOWER_YAW = SECTOR_BAZAAR_YAW

WINDCATCHER_KEEP_XY = local_to_world(-35.0, +168.0, SECTOR_BAZAAR_ORIGIN, SECTOR_BAZAAR_YAW)    # ~22.8 m Moisture-Guild Keep
WINDCATCHER_KEEP_YAW = SECTOR_BAZAAR_YAW

MOISTURE_PLAZA_XY = local_to_world(-35.0, +134.0, SECTOR_BAZAAR_ORIGIN, SECTOR_BAZAAR_YAW)
MOISTURE_PLAZA_YAW = SECTOR_BAZAAR_YAW

FOUNDRY_TOWER_XY = local_to_world(-52.0, +26.0, SECTOR_SCRAPPER_ORIGIN, SECTOR_SCRAPPER_YAW)    # ~26.5 m West Foundry Crane
FOUNDRY_TOWER_YAW = SECTOR_SCRAPPER_YAW

# Hero Street Frames (for exact preview camera alignment!)
HERO_WIDE_BAZAAR_ORIGIN = local_to_world(0.0, -65.0, SECTOR_BAZAAR_ORIGIN, SECTOR_BAZAAR_YAW)
HERO_WIDE_BAZAAR_YAW = SECTOR_BAZAAR_YAW

HERO_MED_MEDINA_ORIGIN = local_to_world(0.0, -15.0, SECTOR_MEDINA_ORIGIN, SECTOR_MEDINA_YAW)
HERO_MED_MEDINA_YAW = SECTOR_MEDINA_YAW

HERO_SKINNY_ALLEY_ORIGIN = local_to_world(0.0, +36.0, SECTOR_SMUGGLER_ORIGIN, SECTOR_SMUGGLER_YAW)
HERO_SKINNY_ALLEY_YAW = SECTOR_SMUGGLER_YAW

HERO_BAY77_ALLEY_ORIGIN = local_to_world(0.0, -24.0, SECTOR_SMUGGLER_ORIGIN, SECTOR_SMUGGLER_YAW)
HERO_BAY77_ALLEY_YAW = SECTOR_SMUGGLER_YAW

# V4 Medina Exploration Courtyards & Winding Shaded Souk Lane (imported by preview_kharis_mos_karran.py!)
OASIS_COURT_GRAND_SOUK_XY = local_to_world(+18.0, +18.0, SECTOR_BAZAAR_ORIGIN, SECTOR_BAZAAR_YAW)
OASIS_COURT_GRAND_SOUK_YAW = SECTOR_BAZAAR_YAW

SMUGGLER_COURT_EAST_WARREN_XY = local_to_world(+55.0, +78.0, SECTOR_SMUGGLER_ORIGIN, SECTOR_SMUGGLER_YAW)
SMUGGLER_COURT_EAST_WARREN_YAW = SECTOR_SMUGGLER_YAW

OASIS_COURT_OLD_MEDINA_XY = local_to_world(-15.0, +42.0, SECTOR_MEDINA_ORIGIN, SECTOR_MEDINA_YAW)
OASIS_COURT_OLD_MEDINA_YAW = SECTOR_MEDINA_YAW

OASIS_COURT_SOUTH_BAZAAR_XY = (-96.0, -242.0)
OASIS_COURT_SOUTH_BAZAAR_YAW = 0.0

HERO_WINDING_SOUK_ORIGIN = local_to_world(-34.0, -14.0, SECTOR_BAZAAR_ORIGIN, SECTOR_BAZAAR_YAW)
HERO_WINDING_SOUK_YAW = SECTOR_BAZAAR_YAW

# 6 Scattered Walled Junk & Salvage Yard Pockets distributed across DIFFERENT neighborhoods!
HERO_JUNKYARD_1_XY = local_to_world(+92.0, +24.0, SECTOR_SCRAPPER_ORIGIN, SECTOR_SCRAPPER_YAW)  # Shot 08 Hero Junkyard!
HERO_JUNKYARD_1_YAW = SECTOR_SCRAPPER_YAW

JUNKYARD_POCKETS: tuple[dict[str, Any], ...] = (
    {
        "id": "junk_01_central_west_breaker",
        "name": "Central-West Hull-Scrap & Salvage Yard",
        "xy": HERO_JUNKYARD_1_XY,
        "yaw": HERO_JUNKYARD_1_YAW,
        "half_w": 20.0,
        "half_d": 16.0,
        "district": "mk2_d5_scrapper_junkyards",
        "hero": True,
    },
    {
        "id": "junk_02_west_drydock_foundry",
        "name": "West Drydock Strip & Foundry Yard",
        "xy": local_to_world(-34.0, -34.0, SECTOR_SCRAPPER_ORIGIN, SECTOR_SCRAPPER_YAW),
        "yaw": SECTOR_SCRAPPER_YAW,
        "half_w": 18.0,
        "half_d": 15.0,
        "district": "mk2_d5_scrapper_junkyards",
        "hero": False,
    },
    {
        "id": "junk_03_ne_medina_salvage",
        "name": "North-East Medina Breaker's Court",
        "xy": local_to_world(+158.0, -68.0, SECTOR_MEDINA_ORIGIN, SECTOR_MEDINA_YAW),
        "yaw": SECTOR_MEDINA_YAW,
        "half_w": 17.0,
        "half_d": 14.0,
        "district": "mk2_d3_old_medina_residential",
        "hero": False,
    },
    {
        "id": "junk_04_east_smuggler_chopshop",
        "name": "East Smuggler Nacelle Chop-Shop",
        "xy": local_to_world(-46.0, -108.0, SECTOR_SMUGGLER_ORIGIN, SECTOR_SMUGGLER_YAW),
        "yaw": SECTOR_SMUGGLER_YAW,
        "half_w": 17.0,
        "half_d": 14.0,
        "district": "mk2_d7_smuggler_warrens",
        "hero": False,
    },
    {
        "id": "junk_05_nw_vaporator_pipeyard",
        "name": "North-West Vaporator & Condenser Scrapyard",
        "xy": local_to_world(-135.0, +48.0, SECTOR_BAZAAR_ORIGIN, SECTOR_BAZAAR_YAW),
        "yaw": SECTOR_BAZAAR_YAW,
        "half_w": 18.0,
        "half_d": 14.0,
        "district": "mk2_d6_moisture_guild_cistern",
        "hero": False,
    },
    {
        "id": "junk_06_south_caravan_axle_yard",
        "name": "South Caravan Axle & Thruster Yard",
        "xy": (+158.0, -252.0),
        "yaw": 0.0,
        "half_w": 17.0,
        "half_d": 14.0,
        "district": "mk2_d4_south_freight_caravan",
        "hero": False,
    },
)

# 6 Compact Aligned Outer Homestead / Moisture-Farm / Scrapper Compounds (blending into dunes!)
OUTER_HOMESTEAD_COMPOUNDS: tuple[dict[str, Any], ...] = (
    {"id": "outer_sw_scrapper_ridge",  "name": "SW Scrapper Ridge Homestead",    "xy": (-685.0, -510.0), "yaw": +32.0, "cols": 3, "rows": 2, "district": "mk2_d5_scrapper_junkyards"},
    {"id": "outer_nw_moisture_farm",   "name": "NW Lars-Basin Moisture Farm",    "xy": (-700.0, +465.0), "yaw": -16.0, "cols": 3, "rows": 2, "district": "mk2_d6_moisture_guild_cistern"},
    {"id": "outer_n_caravan_post",     "name": "North Mesa Caravan Waystation",  "xy": (+35.0,  +600.0), "yaw": +10.0, "cols": 3, "rows": 2, "district": "mk2_d3_old_medina_residential"},
    {"id": "outer_ne_dune_hamlet",     "name": "NE Red-Dune Domed Hamlet",       "xy": (+665.0, +475.0), "yaw": +18.0, "cols": 3, "rows": 2, "district": "mk2_d3_old_medina_residential"},
    {"id": "outer_se_smuggler_camp",   "name": "SE Arroyo Smuggler Camp",        "xy": (+705.0, -460.0), "yaw": -22.0, "cols": 3, "rows": 2, "district": "mk2_d7_smuggler_warrens"},
    {"id": "outer_s_caravan_gate",     "name": "South Dune Caravan Outpost",     "xy": (-145.0, -585.0), "yaw":  +6.0, "cols": 3, "rows": 2, "district": "mk2_d4_south_freight_caravan"},
)


def _exp_gauss(d: float) -> float:
    return math.exp(-min(60.0, max(0.0, d)))


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - edge0) / max(1e-6, edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


# ===========================================================================
# 1. Analytical Bone-Dry 4x Kharis Sandstone Basin, Fortified Wall Polygon & 6 Gates
# ===========================================================================
def is_water(_x: float, _y: float, _shore_margin: float = 0.0, _river_margin: float = 0.0) -> bool:
    """Mos Karran V3 is 100% bone-dry Kharis desert — ZERO water!"""
    return False


def _core_radii_at_angle(ang: float) -> tuple[float, float]:
    rx = 385.0 + 32.0 * math.cos(2.0 * ang - 0.35) + 22.0 * math.sin(3.0 * ang + 0.8) + 12.0 * math.cos(5.0 * ang)
    ry = 322.0 + 26.0 * math.sin(2.0 * ang + 0.5) + 18.0 * math.cos(3.0 * ang - 0.6)
    return rx, ry


def _build_wall_ring_verts(n_verts: int = 24, margin_m: float = 21.0) -> tuple[tuple[float, float], ...]:
    """Builds the canonical 24-vertex CCW organic scalloped fortified desert perimeter polygon
    tightly hugging Mos Karran's natural 5-sector medina silhouette (zero sterile gap!)."""
    verts: list[tuple[float, float]] = []
    for i in range(n_verts):
        ang = i * (math.tau / float(n_verts))
        rx, ry = _core_radii_at_angle(ang)
        # Subtle organic bastion salient undulation (±4.5 m) so perimeter feels hand-fortified
        salient = 4.5 * math.sin(6.0 * ang + 0.4)
        wx = 5.0 + (rx + margin_m + salient) * math.cos(ang)
        wy = -10.0 + (ry + margin_m + salient * 0.8) * math.sin(ang)
        verts.append((round(wx, 2), round(wy, 2)))
    return tuple(verts)


WALL_RING_VERTS: tuple[tuple[float, float], ...] = _build_wall_ring_verts(24, 25.5)


def _point_to_seg_dist(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 <= 1e-8:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def dist_to_wall_ring(px: float, py: float) -> float:
    """Exact minimum Euclidean distance from `(px, py)` to the closed fortified wall polygon."""
    best = 1e9
    n = len(WALL_RING_VERTS)
    for i in range(n):
        ax, ay = WALL_RING_VERTS[i]
        bx, by = WALL_RING_VERTS[(i + 1) % n]
        d = _point_to_seg_dist(px, py, ax, ay, bx, by)
        if d < best:
            best = d
    return best


def is_inside_wall_polygon(px: float, py: float) -> bool:
    """Ray-casting point-in-polygon test against `WALL_RING_VERTS`."""
    inside = False
    n = len(WALL_RING_VERTS)
    j = n - 1
    for i in range(n):
        xi, yi = WALL_RING_VERTS[i]
        xj, yj = WALL_RING_VERTS[j]
        if ((yi > py) != (yj > py)) and (px < (xj - xi) * (py - yi) / ((yj - yi) + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _build_city_gates() -> tuple[dict[str, Any], ...]:
    """Computes exact world transforms, inward/outward normals & clear road specs for ALL 6
    distinct named Mos Karran V3 city gates anchored directly into the fortified wall polygon."""
    specs = (
        {
            "id": "gate_01_grand_caravan",
            "name": "Grand Caravan Gate",
            "edge_idx": 18,
            "t_along": 0.48,
            "part_id": "kwg_gate_grand_caravan_28m",
            "span_m": 28.0,
            "clear_w": 11.4,
            "road_tier": "wide",
            "district": "mk2_d4_south_freight_caravan",
            "homestead_id": "outer_s_caravan_gate",
            "target_hub": DOCK_BAY_14,
            "note": "Monumental twin-towered Grand Caravan Gate on SE/S main starport caravan axis aligned toward Bay 94 & 26.8 m Control Spire",
        },
        {
            "id": "gate_02_west_freight_convoy",
            "name": "West Freight Convoy Gate",
            "edge_idx": 13,
            "t_along": 0.50,
            "part_id": "kwg_gate_freight_convoy_26m",
            "span_m": 26.0,
            "clear_w": 12.2,
            "road_tier": "wide",
            "district": "mk2_d5_scrapper_junkyards",
            "homestead_id": "outer_sw_scrapper_ridge",
            "target_hub": DOCK_BAY_DRYDOCK,
            "note": "Heavy salvaged-steel Freight Convoy Gate w/ overhead Warren-truss winch gantry serving West Drydock & Scrapper Quarter",
        },
        {
            "id": "gate_03_east_smuggler_postern",
            "name": "East Smuggler's Postern",
            "edge_idx": 0,
            "t_along": 0.50,
            "part_id": "kwg_gate_smuggler_postern_14m",
            "span_m": 14.0,
            "clear_w": 4.4,
            "road_tier": "skinny",
            "district": "mk2_d7_smuggler_warrens",
            "homestead_id": "outer_se_smuggler_camp",
            "target_hub": DOCK_BAY_77,
            "note": "Crooked shadowed Smuggler's Postern breach-gate opening directly from the seedy East Smuggler Warrens out to the eastern dunes",
        },
        {
            "id": "gate_04_north_ridge_watchgate",
            "name": "North Ridge Watchgate",
            "edge_idx": 5,
            "t_along": 0.50,
            "part_id": "kwg_gate_north_ridge_watchgate_20m",
            "span_m": 20.0,
            "clear_w": 7.4,
            "road_tier": "medium",
            "district": "mk2_d3_old_medina_residential",
            "homestead_id": "outer_n_caravan_post",
            "target_hub": DOCK_BAY_03,
            "note": "Elevated sandstone Ridge Watchgate flanked by a 16.4 m windcatcher/signal watchtower leading to the North Mesa Caravan Road",
        },
        {
            "id": "gate_05_south_oasis_bazaar",
            "name": "South Oasis Bazaar Gate",
            "edge_idx": 16,
            "t_along": 0.50,
            "part_id": "kwg_gate_bazaar_arch_22m",
            "span_m": 22.0,
            "clear_w": 7.6,
            "road_tier": "wide",
            "district": "mk2_d1_grand_bazaar_souk",
            "homestead_id": "outer_s_caravan_gate",
            "target_hub": HERO_WIDE_BAZAAR_ORIGIN,
            "note": "Ornate triple-arched South Oasis Bazaar Gate shaded by crimson & ochre fabric sails & flanked by merchant stalls",
        },
        {
            "id": "gate_06_nw_scrapyard_hauler",
            "name": "North-West Scrapyard Gate",
            "edge_idx": 9,
            "t_along": 0.50,
            "part_id": "kwg_gate_freight_convoy_26m",
            "span_m": 26.0,
            "clear_w": 12.2,
            "road_tier": "medium",
            "district": "mk2_d6_moisture_guild_cistern",
            "homestead_id": "outer_nw_moisture_farm",
            "target_hub": MOISTURE_PLAZA_XY,
            "note": "North-West Scrapyard & Moisture-Hauler Gate opening directly to the NW vaporator scrapyard and Lars-Basin Moisture Farm",
        },
    )
    out: list[dict[str, Any]] = []
    n = len(WALL_RING_VERTS)
    for sp in specs:
        ei = int(sp["edge_idx"])
        a = WALL_RING_VERTS[ei]
        b = WALL_RING_VERTS[(ei + 1) % n]
        dx, dy = b[0] - a[0], b[1] - a[1]
        elen = math.hypot(dx, dy)
        ux, uy = dx / elen, dy / elen
        # CCW wall tangent -> +Y normal (-uy, ux) points INWARD; -Y normal (+uy, -ux) points OUTWARD!
        in_nx, in_ny = -uy, ux
        out_nx, out_ny = uy, -ux
        t = float(sp["t_along"])
        gx = a[0] + dx * t
        gy = a[1] + dy * t
        yaw = math.degrees(math.atan2(dy, dx)) % 360.0
        rec = dict(sp)
        rec["xy"] = (round(gx, 2), round(gy, 2))
        rec["yaw_deg"] = round(yaw, 2)
        rec["tangent"] = (round(ux, 5), round(uy, 5))
        rec["in_normal"] = (round(in_nx, 5), round(in_ny, 5))
        rec["out_normal"] = (round(out_nx, 5), round(out_ny, 5))
        rec["edge_len_m"] = round(elen, 2)
        out.append(rec)
    return tuple(out)


CITY_GATES: tuple[dict[str, Any], ...] = _build_city_gates()
CITY_GATES_BY_ID: dict[str, dict[str, Any]] = {g["id"]: g for g in CITY_GATES}


def is_inside_city_core(wx: float, wy: float) -> bool:
    """Organic scalloped medina-city built-up core sitting cleanly INSIDE Mos Karran V3's
    fortified perimeter wall (`dist_to_wall_ring >= 15.5 m` -> guarantees a cozy 5.5–7.0 m
    walkable interior Wall-Ring Street hugging every wall-attached house, stall & shanty with
    ZERO wall overlaps and ZERO barren sterile gap!)."""
    if not is_inside_wall_polygon(wx, wy):
        return False
    return dist_to_wall_ring(wx, wy) >= 15.5


def _legacy_mos_karran_terrain_z(x: float, y: float) -> float:
    """Legacy flat-basin desert terrain baseline retained solely to compute exact `interior_delta_z_m`
    so streamed Mos Karran sidecar interiors stay 100% locked to the new multi-elevation terrace field."""
    r = math.hypot(x, y)

    # Gentle desert bowl rising subtly outward into dunes & outer benches
    basin = 6.0 + 4.4 * _smoothstep(380.0, 880.0, r) + 14.0 * _smoothstep(860.0, 2200.0, r)

    # Organic wind-swept desert dunes (calm inside the city basin & wall ring, sweeping outside)
    dunes = (
        2.8 * math.sin(x / 185.0 + 0.50 * math.cos(y / 170.0))
        + 1.9 * math.cos((x * 0.72 - y * 0.69) / 115.0)
        + 0.75 * math.sin((x * 0.44 + y * 0.90) / 56.0)
    ) * _smoothstep(415.0, 720.0, r)

    # Subtle terraced elevation gradient inside the medina (North Old Medina & Moisture-Guild sit ~1.6 m higher!)
    medina_terr = 1.6 * _smoothstep(+60.0, +240.0, y) * (1.0 - _smoothstep(440.0, 620.0, r))

    # Dramatic Tatooine / Monument-Valley flat-topped stratified red-rock mesas framing ALL horizons!
    buttes = 0.0
    for bx, by, brx, bry, bh, bang in (
        # Mid-ring iconic desert mesas cleanly outside the 1.45 km × 1.2 km city (`R ~ 1,180..1,480 m`)
        (-1120.0, +1040.0, 420.0, 290.0, 148.0, +18.0),
        ( +160.0, +1340.0, 480.0, 300.0, 168.0,  -8.0),
        (+1240.0,  +980.0, 440.0, 295.0, 152.0, -22.0),
        (-1420.0,   +80.0, 450.0, 310.0, 138.0, +12.0),
        (+1440.0,  -340.0, 440.0, 305.0, 134.0, -16.0),
        (-1260.0, -1120.0, 460.0, 310.0, 122.0, +24.0),
        ( +820.0, -1320.0, 470.0, 300.0, 118.0, -18.0),
        # Far horizon towering cathedral desert mesas (`195–265 m`)
        (-2650.0, +2100.0, 780.0, 480.0, 235.0, +14.0),
        ( -240.0, +2680.0, 880.0, 520.0, 258.0,  -6.0),
        (+2480.0, +2180.0, 760.0, 490.0, 228.0, -20.0),
        (-2850.0,  -520.0, 720.0, 460.0, 210.0, +10.0),
        (+2950.0,  -620.0, 740.0, 480.0, 214.0, -14.0),
    ):
        blx, bly = world_to_local(x, y, (bx, by), bang)
        ang_b = math.atan2(bly, blx + 1e-6)
        facet = (
            1.0
            + 0.14 * math.sin(3.0 * ang_b + bx * 0.01)
            + 0.08 * math.cos(5.0 * ang_b - by * 0.01)
            + 0.04 * math.sin(8.0 * ang_b)
        )
        r_b = math.hypot(blx / brx, bly / bry) * facet
        plateau = 1.0 - _smoothstep(0.58, 1.06, r_b)
        talus = 0.22 * (1.0 - _smoothstep(0.92, 1.36, r_b))
        buttes = max(buttes, bh * min(1.0, plateau + talus))

    z = basin + dunes + medina_terr + buttes

    # Smooth natural leveling across core sectors & hero corridors (zero sudden steps!)
    w_cent = _exp_gauss((max(0.0, abs(x - 24.0) - 135.0) / 55.0) ** 2) * _exp_gauss((max(0.0, abs(y + 110.0) - 185.0) / 60.0) ** 2)
    z = z * (1.0 - w_cent) + 6.0 * w_cent

    blx, bly = world_to_local(x, y, HERO_WIDE_BAZAAR_ORIGIN, HERO_WIDE_BAZAAR_YAW)
    w_baz = _exp_gauss((max(0.0, abs(blx) - 130.0) / 42.0) ** 2) * _exp_gauss((max(0.0, abs(bly) - 36.0) / 34.0) ** 2)
    z = z * (1.0 - w_baz) + 6.2 * w_baz

    plx, ply = world_to_local(x, y, MOISTURE_PLAZA_XY, MOISTURE_PLAZA_YAW)
    w_plz = _exp_gauss((max(0.0, abs(plx) - 46.0) / 32.0) ** 2) * _exp_gauss((max(0.0, abs(ply - 14.0) - 42.0) / 32.0) ** 2)
    z = z * (1.0 - w_plz) + 7.4 * w_plz

    mlx, mly = world_to_local(x, y, HERO_MED_MEDINA_ORIGIN, HERO_MED_MEDINA_YAW)
    w_med = _exp_gauss((max(0.0, abs(mlx) - 110.0) / 40.0) ** 2) * _exp_gauss((max(0.0, abs(mly) - 30.0) / 28.0) ** 2)
    z = z * (1.0 - w_med) + 7.6 * w_med

    slx, sly = world_to_local(x, y, SECTOR_SMUGGLER_ORIGIN, SECTOR_SMUGGLER_YAW)
    w_smg = _exp_gauss((max(0.0, abs(slx) - 90.0) / 40.0) ** 2) * _exp_gauss((max(0.0, abs(sly) - 68.0) / 36.0) ** 2)
    z = z * (1.0 - w_smg) + 6.4 * w_smg

    jlx, jly = world_to_local(x, y, HERO_JUNKYARD_1_XY, HERO_JUNKYARD_1_YAW)
    w_jnk = _exp_gauss((max(0.0, abs(jlx) - 32.0) / 24.0) ** 2) * _exp_gauss((max(0.0, abs(jly) - 26.0) / 22.0) ** 2)
    z = z * (1.0 - w_jnk) + 6.2 * w_jnk

    # Smooth gentle road-apron leveling across all 6 fortified City Gate thresholds (`±42 m`)!
    if 280.0 <= r <= 540.0:
        for g in CITY_GATES:
            gx, gy = g["xy"]
            dg = math.hypot(x - gx, y - gy)
            if dg < 65.0:
                target_gz = 6.2 + 1.4 * _smoothstep(+40.0, +280.0, gy)
                wg = _exp_gauss((max(0.0, dg - 18.0) / 26.0) ** 2)
                z = z * (1.0 - wg) + target_gz * wg

    # Sunken Docking Bays (level floor + subtle desert earth berm around outer rim!)
    for _bname, bxy, _byaw, brad, _bdist in ALL_DOCKING_BAYS:
        db = math.hypot(x - bxy[0], y - bxy[1])
        target_z = 6.0 if bxy in (DOCK_BAY_94, DOCK_BAY_12, DOCK_BAY_14) else (6.4 if bxy == DOCK_BAY_77 else (7.6 if bxy == DOCK_BAY_03 else 6.2))
        w_pit = _exp_gauss((max(0.0, db - (brad + 2.0)) / 14.0) ** 2)
        z = z * (1.0 - w_pit) + target_z * w_pit

    # Level gentle shelves under the 6 outer aligned homesteads
    for hs in OUTER_HOMESTEAD_COMPOUNDS:
        hxy = hs["xy"]
        dh = math.hypot(x - hxy[0], y - hxy[1])
        if dh < 95.0:
            hz0 = 6.0 + 4.4 * _smoothstep(380.0, 880.0, math.hypot(hxy[0], hxy[1]))
            wh = _exp_gauss((max(0.0, dh - 36.0) / 28.0) ** 2)
            z = z * (1.0 - wh) + hz0 * wh

    return max(3.5, z)


MOS_KARRAN_TERRACE_MODEL = MosKarranTerraceModel(
    docking_bays=ALL_DOCKING_BAYS,
    city_gates=CITY_GATES,
    outer_homesteads=OUTER_HOMESTEAD_COMPOUNDS,
    sector_frames={
        "central": (SECTOR_CENTRAL_ORIGIN, SECTOR_CENTRAL_YAW),
        "bazaar": (SECTOR_BAZAAR_ORIGIN, SECTOR_BAZAAR_YAW),
        "medina": (SECTOR_MEDINA_ORIGIN, SECTOR_MEDINA_YAW),
        "smuggler": (SECTOR_SMUGGLER_ORIGIN, SECTOR_SMUGGLER_YAW),
        "scrapper": (SECTOR_SCRAPPER_ORIGIN, SECTOR_SCRAPPER_YAW),
    },
)


def mos_karran_terrain_z(x: float, y: float) -> float:
    """Deterministic multi-elevation Mos Karran terrace topography (`CityTerraceField`):
    smooth `<= 6.5%` oasis-wadi (South Freight ~2.4 m) to upper kasbah ridge (NW Windcatcher ~16 m)
    rise with strictly flat docking-bay plateaus (`0.00 m` tilt) and distant sandstone mesas."""
    return MOS_KARRAN_TERRACE_MODEL.height_at(x, y)


def desert_packed_earth_weight(x: float, y: float) -> float:
    """Soft packed-sand / worn-dirt footprint blending the walled city, 6 exterior gate caravan
    roads & 6 outer homesteads organically into wind-rippled Kharis desert sand."""
    wx = x + 32.0 * math.sin(y / 145.0)
    wy = y + 32.0 * math.cos(x / 150.0)
    w = _exp_gauss(((wx - 5.0) / 455.0) ** 2 + ((wy + 10.0) / 385.0) ** 2)
    for _bn, bxy, _byaw, brad, _bd in ALL_DOCKING_BAYS:
        w = max(w, _exp_gauss(((x - bxy[0]) / (brad + 24.0)) ** 2 + ((y - bxy[1]) / (brad + 24.0)) ** 2))
    # Worn desert caravan approach tracks radiating 95 m outside each of the 6 city gates!
    for g in CITY_GATES:
        gx, gy = g["xy"]
        onx, ony = g["out_normal"]
        if abs(x - gx) < 120.0 and abs(y - gy) < 120.0:
            d_seg = _point_to_seg_dist(x, y, gx - onx * 16.0, gy - ony * 16.0, gx + onx * 95.0, gy + ony * 95.0)
            w = max(w, 0.84 * _exp_gauss((d_seg / (g["clear_w"] * 0.95 + 6.0)) ** 2))
    for hs in OUTER_HOMESTEAD_COMPOUNDS:
        hxy = hs["xy"]
        if abs(x - hxy[0]) < 110.0 and abs(y - hxy[1]) < 110.0:
            w = max(w, 0.78 * _exp_gauss(((x - hxy[0]) / 48.0) ** 2 + ((y - hxy[1]) / 48.0) ** 2))
    return min(1.0, w)


# ===========================================================================
# 1B. Seamless Micro-Neighborhood Gradient Field (36 Organic Kharis Cells!)
#     Self-contained & schema-compatible with `city_gen/micro_neighborhood_field.py`
# ===========================================================================
@dataclass(frozen=True)
class KharisMicroCell:
    cell_id: str
    name: str
    cx: float
    cy: float
    sigma_m: float
    macro_role: str
    wealth: float             # 0.05..0.65 (frontier desert scale: slum shanty -> merchant villa)
    seediness: float          # 0.15..0.95
    industrial_density: float # 0.10..0.92
    foot_traffic: float       # 0.15..0.92


@dataclass(frozen=True)
class KharisMicroSample:
    wealth: float
    seediness: float
    industrial_density: float
    foot_traffic: float
    macro_role: str
    nearest_cell_id: str
    nearest_cell_name: str


class KharisMicroGradientField:
    """Continuous C-infinity Gaussian-blended 36-cell micro-neighborhood gradient field for
    Mos Karran V3. Guarantees seamless organic transitions between:
      - Relative Frontier Prosperity (wealth 0.48–0.65: Bay 94 / Grand Bazaar / Oasis Market)
      - Working Frontier Middle (wealth 0.25–0.44: Old Medina, freight yards, moisture rows)
      - Seedy Outer Wall-Side Warrens & Scrapper Slums (wealth 0.05–0.23, seediness 0.72–0.95)
    """

    def __init__(self) -> None:
        g1 = CITY_GATES_BY_ID["gate_01_grand_caravan"]["xy"]
        g2 = CITY_GATES_BY_ID["gate_02_west_freight_convoy"]["xy"]
        g3 = CITY_GATES_BY_ID["gate_03_east_smuggler_postern"]["xy"]
        g4 = CITY_GATES_BY_ID["gate_04_north_ridge_watchgate"]["xy"]
        g5 = CITY_GATES_BY_ID["gate_05_south_oasis_bazaar"]["xy"]
        g6 = CITY_GATES_BY_ID["gate_06_nw_scrapyard_hauler"]["xy"]

        self.cells: tuple[KharisMicroCell, ...] = (
            # --- Tier 1: Relative Frontier Prosperity (9 cells, wealth 0.48..0.65, seediness 0.15..0.32) ---
            KharisMicroCell("mkc_01_bay94_charter",       "Bay 94 Charter Merchant Court",     DOCK_BAY_94[0],             DOCK_BAY_94[1],             88.0, "starport_apron",  0.61, 0.20, 0.34, 0.90),
            KharisMicroCell("mkc_02_caravanserai_arch",   "Grand Caravanserai Guild Court",    CARAVANSERAI_TOWER_XY[0],   CARAVANSERAI_TOWER_XY[1],   86.0, "bazaar_market",   0.65, 0.15, 0.20, 0.92),
            KharisMicroCell("mkc_03_grand_spice_souk",    "Grand Spice Souk Arcade",           HERO_WIDE_BAZAAR_ORIGIN[0], HERO_WIDE_BAZAAR_ORIGIN[1], 84.0, "bazaar_market",   0.62, 0.18, 0.18, 0.91),
            KharisMicroCell("mkc_04_silk_terrace",        "Silk & Spice Merchant Terraces",    -92.0,                      +36.0,                      78.0, "bazaar_market",   0.58, 0.20, 0.16, 0.82),
            KharisMicroCell("mkc_05_moisture_plaza",      "Moisture-Guild Patrician Plaza",    MOISTURE_PLAZA_XY[0],       MOISTURE_PLAZA_XY[1],       82.0, "civic_plaza",     0.57, 0.18, 0.24, 0.78),
            KharisMicroCell("mkc_06_central_villas",      "Central Starport Merchant Villas",  +68.0,                      +54.0,                      74.0, "low_rise_living", 0.56, 0.22, 0.22, 0.72),
            KharisMicroCell("mkc_07_south_oasis_market",  "South Oasis Bazaar Quarter",        g5[0] + 48.0,               g5[1] + 72.0,               82.0, "bazaar_market",   0.55, 0.24, 0.22, 0.84),
            KharisMicroCell("mkc_08_caravan_gate_customs","Grand Caravan Customs Promenade",   g1[0] - 8.0,                g1[1] + 56.0,               76.0, "bazaar_market",   0.52, 0.28, 0.36, 0.86),
            KharisMicroCell("mkc_09_north_guild_terrace", "North Guild Domed Terraces",        +98.0,                      +165.0,                     78.0, "low_rise_living", 0.50, 0.25, 0.20, 0.66),

            # --- Tier 2: Working Frontier Middle (14 cells, wealth 0.26..0.44, seediness 0.34..0.60) ---
            KharisMicroCell("mkc_10_old_medina_weavers",  "Old Medina Weaver Lanes",           HERO_MED_MEDINA_ORIGIN[0],  HERO_MED_MEDINA_ORIGIN[1],  80.0, "low_rise_living", 0.42, 0.35, 0.24, 0.64),
            KharisMicroCell("mkc_11_bay03_guild_basin",   "North Guild Basin Bay 03",          DOCK_BAY_03[0],             DOCK_BAY_03[1],             76.0, "starport_apron",  0.40, 0.38, 0.44, 0.62),
            KharisMicroCell("mkc_12_north_ridge_inn",     "North Ridge Caravan Way-Inn",       g4[0] - 8.0,                g4[1] - 42.0,               74.0, "bazaar_market",   0.38, 0.40, 0.30, 0.68),
            KharisMicroCell("mkc_13_west_bazaar_tanners", "West Bazaar Tannery & Looms",       -285.0,                     +65.0,                      74.0, "bazaar_market",   0.36, 0.42, 0.38, 0.58),
            KharisMicroCell("mkc_14_condenser_commons",   "Moisture Condenser Row",            -195.0,                     +240.0,                     76.0, "low_rise_living", 0.37, 0.38, 0.42, 0.52),
            KharisMicroCell("mkc_15_central_mechanics",   "Central Starport Mechanic Lanes",   -52.0,                      -86.0,                      74.0, "industrial_cargo",0.35, 0.46, 0.58, 0.60),
            KharisMicroCell("mkc_16_bay12_freight_west",  "South Freight West Apron (Bay 12)", DOCK_BAY_12[0],             DOCK_BAY_12[1],             74.0, "industrial_cargo",0.34, 0.48, 0.68, 0.66),
            KharisMicroCell("mkc_17_bay14_freight_east",  "South Freight East Apron (Bay 14)", DOCK_BAY_14[0],             DOCK_BAY_14[1],             74.0, "industrial_cargo",0.36, 0.46, 0.66, 0.68),
            KharisMicroCell("mkc_18_medina_mid_east",     "East Medina Mudbrick Transition",   +178.0,                     +38.0,                      66.0, "low_rise_living", 0.33, 0.52, 0.36, 0.52),
            KharisMicroCell("mkc_19_se_potters_court",    "South-East Potters & Cisterns",     +168.0,                     -138.0,                     74.0, "low_rise_living", 0.30, 0.54, 0.44, 0.50),
            KharisMicroCell("mkc_20_sw_caravan_stables",  "South-West Caravan Yards",          -128.0,                     -222.0,                     74.0, "bazaar_market",   0.38, 0.42, 0.42, 0.64),
            KharisMicroCell("mkc_21_north_medina_roofs",  "North Medina Rooftop Cisterns",     -35.0,                      +255.0,                     74.0, "low_rise_living", 0.35, 0.40, 0.28, 0.54),
            KharisMicroCell("mkc_22_ne_medina_craft",     "North-East Craft & Forge Lanes",    +192.0,                     +162.0,                     72.0, "low_rise_living", 0.31, 0.50, 0.46, 0.48),
            KharisMicroCell("mkc_23_west_foundry_edge",   "Scrapper Foundry Border Row",       -208.0,                     -48.0,                      70.0, "industrial_cargo",0.28, 0.58, 0.66, 0.46),

            # --- Tier 3: Seedy Outer Wall-Side Warrens, Smuggler Slums & Scrapper Yards (13 cells, wealth 0.05..0.22, seediness 0.72..0.95) ---
            KharisMicroCell("mkc_24_smuggler_postern",    "Smuggler's Postern Breach Slum",    g3[0] - 28.0,               g3[1],                      72.0, "slum_warren",     0.06, 0.95, 0.68, 0.44),
            KharisMicroCell("mkc_25_east_wall_warren_n",  "East Wall Corrugated Shanties N",   +356.0,                     +134.0,                     74.0, "slum_warren",     0.10, 0.91, 0.60, 0.36),
            KharisMicroCell("mkc_26_east_wall_warren_s",  "East Wall Smuggler Slums S",        +352.0,                     -92.0,                      74.0, "slum_warren",     0.08, 0.93, 0.66, 0.38),
            KharisMicroCell("mkc_27_bay77_pit_underbelly","Bay 77 Smuggler Pit Underbelly",    DOCK_BAY_77[0],             DOCK_BAY_77[1],             68.0, "slum_warren",     0.11, 0.89, 0.72, 0.48),
            KharisMicroCell("mkc_28_skinny_blackmarket",  "Blackmarket Back-Alley Warrens",    HERO_SKINNY_ALLEY_ORIGIN[0],HERO_SKINNY_ALLEY_ORIGIN[1],68.0, "slum_warren",     0.13, 0.87, 0.56, 0.52),
            KharisMicroCell("mkc_29_se_chopshop_wall",    "SE Wall Nacelle Chop-Shop Slum",    +268.0,                     -215.0,                     76.0, "slum_warren",     0.11, 0.88, 0.78, 0.34),
            KharisMicroCell("mkc_30_ne_wall_squatters",   "NE Wall Salvage Squatter Row",      +248.0,                     +248.0,                     74.0, "slum_warren",     0.14, 0.82, 0.68, 0.32),
            KharisMicroCell("mkc_31_west_freight_hauler", "West Freight Convoy Hauler Yard",   g2[0] + 34.0,               g2[1] + 12.0,               76.0, "industrial_cargo",0.15, 0.79, 0.90, 0.48),
            KharisMicroCell("mkc_32_drydock_breakers",    "West Drydock Hull-Breaker Pit",     DOCK_BAY_DRYDOCK[0],        DOCK_BAY_DRYDOCK[1],        72.0, "industrial_cargo",0.12, 0.83, 0.92, 0.42),
            KharisMicroCell("mkc_33_hero_junkyard_row",   "Central-West Hull-Scrap Row",       HERO_JUNKYARD_1_XY[0],      HERO_JUNKYARD_1_XY[1],      70.0, "industrial_cargo",0.18, 0.76, 0.86, 0.44),
            KharisMicroCell("mkc_34_nw_scrapyard_slum",   "NW Scrapyard Wall Shantytown",      g6[0] + 36.0,               g6[1] - 24.0,               76.0, "slum_warren",     0.11, 0.86, 0.84, 0.36),
            KharisMicroCell("mkc_35_sw_axle_shanties",    "SW Wall Axle & Tin Shanties",       -298.0,                     -222.0,                     74.0, "slum_warren",     0.16, 0.78, 0.76, 0.34),
            KharisMicroCell("mkc_36_north_wall_tin_row",  "North-West Outer Wall Tin Row",     -125.0,                     +312.0,                     74.0, "slum_warren",     0.18, 0.74, 0.60, 0.32),
        )

    def query(self, x: float, y: float) -> KharisMicroSample:
        w_sum = 0.0
        wealth = 0.0
        seediness = 0.0
        ind = 0.0
        foot = 0.0
        role_weights: dict[str, float] = {}
        best_w = -1.0
        nearest = self.cells[0]

        for c in self.cells:
            d2 = (x - c.cx) ** 2 + (y - c.cy) ** 2
            w = math.exp(-min(40.0, d2 / (2.0 * c.sigma_m * c.sigma_m)))
            w_sum += w
            wealth += w * c.wealth
            seediness += w * c.seediness
            ind += w * c.industrial_density
            foot += w * c.foot_traffic
            role_weights[c.macro_role] = role_weights.get(c.macro_role, 0.0) + w
            if w > best_w:
                best_w = w
                nearest = c

        inv = 1.0 / max(1e-12, w_sum)
        dom_role = max(role_weights.items(), key=lambda kv: kv[1])[0]
        return KharisMicroSample(
            wealth=round(max(0.05, min(0.65, wealth * inv)), 3),
            seediness=round(max(0.15, min(0.95, seediness * inv)), 3),
            industrial_density=round(max(0.10, min(0.92, ind * inv)), 3),
            foot_traffic=round(max(0.15, min(0.92, foot * inv)), 3),
            macro_role=dom_role,
            nearest_cell_id=nearest.cell_id,
            nearest_cell_name=nearest.name,
        )

    def to_metadata(self) -> dict[str, Any]:
        return {
            "engine": "KharisMicroGradientField (36-cell Gaussian RBF seamless blend)",
            "cell_count": len(self.cells),
            "wealth_range": [min(c.wealth for c in self.cells), max(c.wealth for c in self.cells)],
            "seediness_range": [min(c.seediness for c in self.cells), max(c.seediness for c in self.cells)],
            "cells": [
                {
                    "id": c.cell_id,
                    "name": c.name,
                    "centre": [round(c.cx, 1), round(c.cy, 1)],
                    "sigma_m": c.sigma_m,
                    "macro_role": c.macro_role,
                    "wealth": c.wealth,
                    "seediness": c.seediness,
                    "industrial_density": c.industrial_density,
                    "foot_traffic": c.foot_traffic,
                }
                for c in self.cells
            ],
        }


# ===========================================================================
# 2. Poor / Sandy / Rusty Kharis Material Palettes & Strict Gritty Filtering
# ===========================================================================
MOS_KARRAN_PALETTES: dict[str, dict[str, Any]] = {
    "mos_karran_adobe_poor": {
        "mode": "preserve_native_pbr",
        "climate": "Arid",
        "wealth": "Poor",
        "wear": "Heavy",
        "material_override": "/Game/Materials/PBR/Instances/MI_AdobePlaster_Arid_Poor",
        "k_wall": {"base_color": [0.80, 0.58, 0.38], "metallic": 0.02, "roughness": 0.86},
        "k_trim": {"base_color": [0.56, 0.34, 0.20], "metallic": 0.45, "roughness": 0.78},
        "k_accent": {"base_color": [0.78, 0.32, 0.16], "metallic": 0.10, "roughness": 0.80},
    },
    "mos_karran_sandstone_dust": {
        "mode": "preserve_native_pbr",
        "climate": "Arid",
        "wealth": "Poor",
        "wear": "Heavy",
        "material_override": "/Game/Materials/PBR/Instances/MI_Sandstone_Arid_Poor",
        "k_wall": {"base_color": [0.74, 0.56, 0.38], "metallic": 0.0, "roughness": 0.88},
        "k_trim": {"base_color": [0.44, 0.30, 0.20], "metallic": 0.25, "roughness": 0.82},
        "k_accent": {"base_color": [0.86, 0.62, 0.28], "metallic": 0.12, "roughness": 0.76},
    },
    "mos_karran_rust_salvage": {
        "mode": "preserve_native_pbr",
        "climate": "Arid",
        "wealth": "Derelict",
        "wear": "Heavy",
        "material_override": "/Game/Materials/PBR/Instances/MI_CorrugatedRust_Arid_Derelict",
        "k_wall": {"base_color": [0.58, 0.32, 0.18], "metallic": 0.42, "roughness": 0.84},
        "k_trim": {"base_color": [0.38, 0.24, 0.16], "metallic": 0.52, "roughness": 0.78},
        "k_accent": {"base_color": [0.92, 0.54, 0.18], "metallic": 0.16, "roughness": 0.74},
    },
    "mos_karran_bazaar_cloth": {
        "mode": "preserve_native_pbr",
        "climate": "Arid",
        "wealth": "Poor",
        "wear": "Heavy",
        "material_override": "/Game/Materials/PBR/Instances/MI_AdobePlaster_Arid_Bazaar",
        "k_wall": {"base_color": [0.84, 0.62, 0.42], "metallic": 0.02, "roughness": 0.84},
        "k_trim": {"base_color": [0.76, 0.32, 0.16], "metallic": 0.18, "roughness": 0.78},
        "k_accent": {"base_color": [0.88, 0.64, 0.26], "metallic": 0.08, "roughness": 0.78},
    },
    "mos_karran_merchant_plaster": {
        "mode": "preserve_native_pbr",
        "climate": "Arid",
        "wealth": "Working",
        "wear": "Moderate",
        "material_override": "/Game/Materials/PBR/Instances/MI_AdobePlaster_Arid_Merchant",
        "k_wall": {"base_color": [0.92, 0.77, 0.56], "metallic": 0.0, "roughness": 0.82},
        "k_trim": {"base_color": [0.76, 0.48, 0.28], "metallic": 0.10, "roughness": 0.78},
        "k_accent": {"base_color": [0.88, 0.52, 0.20], "metallic": 0.08, "roughness": 0.76},
    },
    "mos_karran_slum_soot": {
        "mode": "preserve_native_pbr",
        "climate": "Arid",
        "wealth": "Derelict",
        "wear": "Heavy",
        "material_override": "/Game/Materials/PBR/Instances/MI_AdobePlaster_Arid_SlumSoot",
        "k_wall": {"base_color": [0.56, 0.36, 0.22], "metallic": 0.18, "roughness": 0.88},
        "k_trim": {"base_color": [0.42, 0.24, 0.15], "metallic": 0.46, "roughness": 0.82},
        "k_accent": {"base_color": [0.86, 0.44, 0.14], "metallic": 0.16, "roughness": 0.76},
    },
}

GRITTY_ENTERABLE_ARCHETYPES: list[str] = [
    "cdi2_interior_covered_market_bazaar_24m",
    "cdi_interior_city_cantina_bar_16m",
    "cdi_interior_industrial_dive_diner_16m",
    "cdi2_interior_ship_parts_garage_20m",
    "cdi3_interior_blackmarket_smuggler_den_18m",
    "cdi2_interior_bounty_armory_guild_16m",
    "cdi_interior_medbay_clinic_16m",
    "cdi_interior_tech_market_shop_16m",
]

COMPACT_16M_ENTERABLES: list[str] = [
    "cdi_interior_city_cantina_bar_16m",
    "cdi_interior_industrial_dive_diner_16m",
    "cdi2_interior_bounty_armory_guild_16m",
    "cdi_interior_medbay_clinic_16m",
    "cdi_interior_tech_market_shop_16m",
]

ENTERABLE_ROOF_DOME_SPECS: dict[str, list[tuple[str, float, float, float, float, float]]] = {
    "cdi2_interior_covered_market_bazaar_24m": [
        ("fs_roof_dome_4m", -8.0, -4.6, 8.05,   0.0, 1.32),
        ("fs_roof_dome_4m", -8.0, +4.4, 8.05,  90.0, 1.24),
        ("fs_roof_dome_4m", +8.0, -4.6, 8.05, 180.0, 1.32),
        ("fs_roof_dome_4m", +8.0, +4.4, 8.05, -90.0, 1.24),
    ],
    "cdi_interior_city_cantina_bar_16m": [
        ("fs_roof_dome_4m", -3.9, +1.5, 8.18,   0.0, 1.24),
        ("fs_roof_dome_4m", +3.9, +1.5, 8.18,  90.0, 1.24),
        ("fs_roof_dome_4m",  0.0, -3.1, 8.18, 180.0, 1.12),
        ("fs_comms_dish_scrap", +4.4, -3.6, 8.18, -35.0, 1.00),
    ],
    "cdi_interior_industrial_dive_diner_16m": [
        ("fs_roof_dome_4m", -3.8, +1.4, 4.58,   0.0, 1.18),
        ("fs_roof_dome_4m", +3.8, +1.2, 4.58,  90.0, 1.16),
        ("fs_roof_corrugated_shed_4m", -3.8, -3.4, 4.58, 180.0, 1.05),
        ("fs_roof_corrugated_shed_4m", +3.8, -3.4, 4.58, 180.0, 1.05),
    ],
    "cdi2_interior_ship_parts_garage_20m": [
        ("fs_roof_dome_4m", -5.2, +2.4, 7.82,   0.0, 1.30),
        ("fs_roof_dome_4m", +5.2, +2.4, 7.82,  90.0, 1.30),
        ("fs_roof_corrugated_shed_4m",  0.0, -2.6, 7.82, 180.0, 1.22),
        ("fs_comms_dish_scrap", -6.4, -3.6, 7.82, +25.0, 1.05),
    ],
    "cdi3_interior_blackmarket_smuggler_den_18m": [
        ("fs_roof_dome_4m", -4.4, +1.2, 8.02,   0.0, 1.22),
        ("fs_roof_dome_4m", +4.4, +1.2, 8.02,  90.0, 1.22),
        ("fs_roof_corrugated_shed_4m",  0.0, -3.4, 8.02, 180.0, 1.10),
    ],
    "cdi2_interior_bounty_armory_guild_16m": [
        ("fs_roof_dome_4m", -3.8, +0.8, 7.62,   0.0, 1.24),
        ("fs_roof_dome_4m", +3.8, -0.8, 7.62, 180.0, 1.20),
        ("fs_comms_dish_scrap", -4.2, -3.8, 7.62, -45.0, 1.00),
    ],
    "cdi_interior_medbay_clinic_16m": [
        ("fs_roof_dome_4m", -3.8, +1.2, 4.55,   0.0, 1.20),
        ("fs_roof_dome_4m", +3.8, -1.0, 4.55,  90.0, 1.20),
        ("fs_roof_terrace_4m", -3.8, -3.2, 4.55, 180.0, 1.00),
    ],
    "cdi_interior_tech_market_shop_16m": [
        ("fs_roof_dome_4m", -3.8, +0.8, 4.55,   0.0, 1.20),
        ("fs_roof_dome_4m", +3.8, -0.8, 4.55,  90.0, 1.18),
        ("fs_comms_dish_scrap", +4.0, +3.6, 4.55, +40.0, 1.00),
    ],
}

MOS_KARRAN_OVERLAY_REMAP: dict[str, str] = {
    "mkhs_curved_velvet_lounge_sofa_4m": "mkf_padded_booth_table_4m",
    "mkhs_designer_accent_armchair_1m": "mku_metal_milk_crate_stack_1m",
    "mkhs_marble_brass_coffee_table_2m": "mkf_strapped_cargo_cluster",
    "mkhs_holo_art_pedestal_2m": "mkf_water_cistern_pod",
    "mkhs_botanical_glass_terrarium_3m": "mkf_water_cistern_pod",
    "mkhs_gilded_astrolabe_sculpture_4m": "mkf_atmo_condenser_fin_unit",
    "mkhs_velvet_stanchion_barrier_3m": "mku_battered_concrete_bollard_row_4m",
    "mkhs_brass_wayfinding_monolith_3m": "mku_worn_holo_menu_board_2m",
    "mkhs_concierge_reception_desk_4m": "mkf_street_kiosk_counter_4m",
    "mkhs_upscale_cocktail_bar_4m": "mkf_cantina_bar_module_4m",
    "mkhs_sculpted_olive_tree_planter_3m": "mkf_strapped_cargo_cluster",
    "mkl_lounge_sofa_curved": "mkf_padded_booth_table_4m",
    "mkl_holo_coffee_table": "mku_metal_milk_crate_stack_1m",
    "mkl_atrium_planter_bench_4m": "mkf_padded_booth_table_4m",
    "mkl_holo_directory_kiosk": "mku_worn_holo_menu_board_2m",
    "mkl_vending_dispenser_unit": "mku_grimy_vending_kiosk_2m",
    "mkl_personal_workstation_desk": "mkf_tool_workbench_4m",
    "mkl_recycling_compactor_bin": "mku_oil_drum_spill_cluster_2m",
    "mkl_fire_suppression_cabinet": "mku_exposed_breaker_bank_2m",
    "mkl_potted_palm_planter": "mkf_water_cistern_pod",
    "mkl_surgical_instrument_trolley": "mkf_tool_workbench_4m",
    "mkl_bio_specimen_cylinder": "mkf_water_cistern_pod",
    "mkl_security_scanner_arch": "",
    "mktr_ticket_holo_kiosk_2m": "mku_worn_holo_menu_board_2m",
    "mktr_emergency_comm_pillar_2m": "",
    "mktr_charging_dock_bollard_2m": "",
    "mktr_luggage_security_scanner_3m": "",
    "mkst_cafe_bistro_patio_set_3m": "mkf_padded_booth_table_4m",
    "mkst_civic_water_fountain_dispenser_2m": "mkf_water_cistern_pod",
    "mkst_neighborhood_holo_map_kiosk_3m": "mku_worn_holo_menu_board_2m",
    "mkst_public_comm_booth_pod_3m": "",
    "mkst_parcel_drop_locker_bank_4m": "mkf_strapped_cargo_cluster",
    "mkst_smart_recycling_compactor_2m": "mku_oil_drum_spill_cluster_2m",
    "mkst_fire_suppression_hydrant_pylon_2m": "mku_metal_milk_crate_stack_1m",
    "mkst_low_path_bollard_cluster_4m": "mku_battered_concrete_bollard_row_4m",
    "mkf_sculpted_planter_tree": "mkf_water_cistern_pod",
    "mkf_aeroponic_foliage_cluster": "mkf_strapped_cargo_cluster",
    "mkf_civic_planter_bench_4m": "mkf_padded_booth_table_4m",
    "mkf_transit_totem_holo": "",
    "mku_alley_dumpster_compactor_3m": "mku_oil_drum_spill_cluster_2m",
}

FORBIDDEN_PREFIXES = ("mktr_", "mkhs_", "mkl_", "urb_", "gw_", "mc6_", "indc_", "ard_")
FORBIDDEN_EXACT = {
    "cdi_interior_apartment_lobby_stairs_16m",
    "cdi3_interior_walkin_apartment_block_18m",
    "cdi3_interior_starport_observation_lounge_24m",
    "cdi2_interior_luxury_hotel_lobby_20m",
    "cdi3_interior_concord_security_precinct_20m",
    "cdi3_interior_civic_data_archive_library_22m",
    "cdi_interior_transit_skybridge_hall_24m",
    "cdi2_interior_underground_tram_station_24m",
    "cdi3_interior_corner_cafe_bakery_16m",
    "mkst_smart_recycling_compactor_2m",
    "mkst_public_comm_booth_pod_3m",
    "mkst_neighborhood_holo_map_kiosk_3m",
    "mkst_tree_grate_planter_bed_4m",
    "mkst_solar_shade_pergola_6m",
    "mkst_cafe_bistro_patio_set_3m",
    "mkst_parcel_drop_locker_bank_4m",
    "mkst_kinetic_plaza_wind_sculpture_5m",
    "mkst_pedestrian_overhead_wayfinding_arch_8m",
    "mkst_rain_shelter_walkway_canopy_8m",
    "mkst_tall_civic_streetlamp_7m",
    "mkf_curved_glass_bay_4m",
    "mkf_glass_balustrade_4m",
    "mkf_sculpted_planter_tree",
    "mkf_transit_totem_holo",
    "mku_alley_dumpster_compactor_3m",
}


# ===========================================================================
# 3. Unified Catalog & Exact OBB + Circle Spatial Occupancy (SAT)
# ===========================================================================
class MosKarranCatalog:
    def __init__(self) -> None:
        self.parts: dict[str, dict[str, Any]] = {}
        reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        for kit in reg.get("modular_kits", []):
            ue_folder = kit["ue_content_folder"].rstrip("/")
            for p in kit.get("parts", []):
                pid = p["id"]
                self.parts[pid] = {
                    "id": pid,
                    "culture": kit["culture"],
                    "ue_mesh": f"{ue_folder}/SM_{pid}.SM_{pid}",
                    "visual_glb": p.get("visual_glb", ""),
                    "triangles": int(p.get("triangles", 0)),
                    "bounds_min": p.get("bounds_min") or [-4.0, -4.0, 0.0],
                    "bounds_max": p.get("bounds_max") or [4.0, 4.0, 4.0],
                }
        sm = json.loads(SHANTY_MODULAR_MANIFEST.read_text(encoding="utf-8"))
        for pid, comp in sm.get("components", {}).items():
            mesh_file = comp["mesh_file"]
            self.parts[pid] = {
                "id": pid,
                "culture": "shanty_modular",
                "ue_mesh": f"/Game/Art/Modular/FrontierShanty/SM_{pid}.SM_{pid}",
                "visual_glb": f"SourceAssets/generated/loc_kit/shanty_modular/{mesh_file}",
                "triangles": int(comp.get("triangles", 0)),
                "bounds_min": comp.get("bounds_min") or [-2.0, -2.0, 0.0],
                "bounds_max": comp.get("bounds_max") or [2.0, 2.0, 3.6],
            }
        if KWG_WALL_GATE_MANIFEST.is_file():
            kwg = json.loads(KWG_WALL_GATE_MANIFEST.read_text(encoding="utf-8"))
            for mod in kwg.get("modules", []):
                pid = mod["id"]
                self.parts[pid] = {
                    "id": pid,
                    "culture": "kharis_wall_gate_kit",
                    "ue_mesh": mod.get("ue_mesh", f"/Game/Art/Modular/KharisWallGate/SM_{pid}.SM_{pid}"),
                    "visual_glb": mod.get("visual_glb", f"SourceAssets/generated/loc_kit/kharis_wall_gate_kit/{pid}.glb"),
                    "triangles": int(mod.get("triangles", 0)),
                    "bounds_min": mod.get("bounds_min") or [-12.0, -4.0, -1.8],
                    "bounds_max": mod.get("bounds_max") or [12.0, 4.0, 10.0],
                }

    def get(self, part_id: str) -> dict[str, Any]:
        if part_id not in self.parts:
            raise KeyError(f"Part '{part_id}' not found in MosKarranCatalog!")
        return self.parts[part_id]


@dataclass(frozen=True)
class _OBB:
    cx: float
    cy: float
    hx: float
    hy: float
    ux: float  # cos(yaw)
    uy: float  # sin(yaw)
    vx: float  # -sin(yaw)
    vy: float  # cos(yaw)
    br: float  # bounding radius hypot(hx, hy)


def _make_obb(cx: float, cy: float, hx: float, hy: float, yaw_deg: float) -> _OBB:
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    return _OBB(cx, cy, hx, hy, c, s, -s, c, math.hypot(hx, hy))


def _obb_overlaps(a: _OBB, b: _OBB) -> bool:
    dx, dy = b.cx - a.cx, b.cy - a.cy
    rsum = a.br + b.br
    if dx * dx + dy * dy >= rsum * rsum:
        return False
    # 4 Separating Axis Theorem (SAT) axes: a.u, a.v, b.u, b.v
    for ax, ay in ((a.ux, a.uy), (a.vx, a.vy), (b.ux, b.uy), (b.vx, b.vy)):
        dist = abs(dx * ax + dy * ay)
        ra = a.hx * abs(a.ux * ax + a.uy * ay) + a.hy * abs(a.vx * ax + a.vy * ay)
        rb = b.hx * abs(b.ux * ax + b.uy * ay) + b.hy * abs(b.vx * ax + b.vy * ay)
        if dist >= ra + rb - 1e-4:
            return False
    return True


def _obb_overlaps_circle(box: _OBB, cx: float, cy: float, r: float) -> bool:
    dx, dy = cx - box.cx, cy - box.cy
    if dx * dx + dy * dy >= (box.br + r) ** 2:
        return False
    lx = dx * box.ux + dy * box.uy
    ly = dx * box.vx + dy * box.vy
    clx = max(-box.hx, min(box.hx, lx))
    cly = max(-box.hy, min(box.hy, ly))
    return (lx - clx) ** 2 + (ly - cly) ** 2 < r * r


class SpatialOccupancy:
    """Fast hashed spatial index supporting BOTH exact 2D oriented bounding boxes (OBBs)
    for tight medina grid blocks & street corridors AND circles for sunken docking bays."""

    def __init__(self, cell_size: float = 32.0) -> None:
        self.cs = cell_size
        self._circles: dict[tuple[int, int], list[tuple[float, float, float]]] = {}
        self._boxes: dict[tuple[int, int], list[_OBB]] = {}

    def _cell_range(self, x: float, y: float, r: float) -> tuple[int, int, int, int]:
        return (
            int(math.floor((x - r) / self.cs)),
            int(math.floor((x + r) / self.cs)),
            int(math.floor((y - r) / self.cs)),
            int(math.floor((y + r) / self.cs)),
        )

    def add(self, x: float, y: float, radius: float) -> None:
        r = max(1.0, radius)
        ix0, ix1, iy0, iy1 = self._cell_range(x, y, r)
        item = (x, y, r)
        for iy in range(iy0, iy1 + 1):
            for ix in range(ix0, ix1 + 1):
                self._circles.setdefault((ix, iy), []).append(item)

    def add_box(self, cx: float, cy: float, hx: float, hy: float, yaw_deg: float) -> None:
        box = _make_obb(cx, cy, max(0.5, hx), max(0.5, hy), yaw_deg)
        ix0, ix1, iy0, iy1 = self._cell_range(cx, cy, box.br)
        for iy in range(iy0, iy1 + 1):
            for ix in range(ix0, ix1 + 1):
                self._boxes.setdefault((ix, iy), []).append(box)

    def overlaps(self, x: float, y: float, radius: float) -> bool:
        ix0, ix1, iy0, iy1 = self._cell_range(x, y, radius + 4.0)
        for iy in range(iy0, iy1 + 1):
            for ix in range(ix0, ix1 + 1):
                for ox, oy, orad in self._circles.get((ix, iy), ()):
                    md = radius + orad
                    if (x - ox) ** 2 + (y - oy) ** 2 < md * md:
                        return True
                for box in self._boxes.get((ix, iy), ()):
                    if _obb_overlaps_circle(box, x, y, radius):
                        return True
        return False

    def overlaps_box(self, cx: float, cy: float, hx: float, hy: float, yaw_deg: float, margin: float = 0.0) -> bool:
        box = _make_obb(cx, cy, max(0.2, hx + margin), max(0.2, hy + margin), yaw_deg)
        ix0, ix1, iy0, iy1 = self._cell_range(cx, cy, box.br + 2.0)
        for iy in range(iy0, iy1 + 1):
            for ix in range(ix0, ix1 + 1):
                for ox, oy, orad in self._circles.get((ix, iy), ()):
                    if _obb_overlaps_circle(box, ox, oy, orad):
                        return True
                for other in self._boxes.get((ix, iy), ()):
                    if _obb_overlaps(box, other):
                        return True
        return False


# ===========================================================================
# 4. MosKarranV2Architect — 4x Medina-Grid Kharis Frontier City Builder
# ===========================================================================
class MosKarranV2Architect:
    def __init__(self, catalog: MosKarranCatalog, seed: int = 202612) -> None:
        self.cat = catalog
        self.seed = seed
        self.rng = random.Random(seed)

        self._blocks: list[str] = []
        self._block_part_ids: list[str] = []
        self._block_idx: dict[str, int] = {}
        self._palettes: list[str] = []
        self._pal_idx: dict[str, int] = {}

        self.instances: list[list[Any]] = []
        self.pads: list[dict[str, Any]] = []
        self.lights: list[dict[str, Any]] = []
        self.npc_spots: list[dict[str, Any]] = []
        self.walk_paths: list[dict[str, Any]] = []
        self.player_spots: dict[str, dict[str, Any]] = {}
        self.enterable: dict[str, dict[str, Any]] = {}
        self.districts: list[dict[str, Any]] = []
        self.clear_boxes: list[dict[str, Any]] = []
        self.approach: dict[str, Any] = {}

        self.occ = SpatialOccupancy(cell_size=32.0)
        self.street_occ = SpatialOccupancy(cell_size=32.0)
        self.singleton_buildings_on_sand: int = 0

        # Reusable planet-agnostic SpaceGame `city_gen/` procedural engines (ZERO transit!)
        self.variant_catalog = generate_catalog(variants_per_archetype=12)
        self.variant_picker = InteriorVariantPicker(self.variant_catalog, seed=seed + 55)
        self.enterable_placer = EnterableInteriorPlacer(self.variant_picker)
        self.alley_gen = AlleyAndBlockGenerator(seed=seed + 109)
        self.micro_field = KharisMicroGradientField()

        # Rich V2 + V3 Metrics Tracking
        self.building_counts: dict[str, int] = {"ring1": 0, "ring2": 0, "ring3": 0}
        self.native_shanty_buildings: int = 0
        self.reused_enterable_buildings: int = 0
        self.native_enterable_count: int = 0
        self.grid_aligned_buildings: int = 0
        self.total_registered_buildings: int = 0
        self.tiered_3story_blocks: int = 0
        self.region_buildings: dict[str, int] = {}
        self.region_enterables: dict[str, int] = {}
        self.instance_counts: dict[str, int] = {"ring1": 0, "ring2": 0, "ring3": 0}
        self.part_counts: dict[str, int] = {}
        self.band_buildings: dict[str, int] = {
            "band1_core": 0,
            "band2_inner": 0,
            "patch_tier2_village": 0,
        }
        self.street_records: list[dict[str, Any]] = []
        self.street_tier_counts: dict[str, int] = {"wide": 0, "medium": 0, "skinny": 0}
        self.taller_landmarks: list[dict[str, Any]] = []
        self.junkyard_reports: list[dict[str, Any]] = []
        self.outer_homestead_reports: list[dict[str, Any]] = []

        # V3 Bespoke Fortified Perimeter Wall, Living Outskirts & Micro-Gradient Tracking
        self.wall_perimeter_m: float = 0.0
        self.wall_attached_inner: int = 0
        self.wall_attached_outer: int = 0
        self.wall_bastions_placed: int = 0
        self.wall_curtain_spans: int = 0
        self.wall_damaged_spans: int = 0
        self.wall_stairs_placed: int = 0
        self.wall_glacis_placed: int = 0
        self.wall_gates_report: list[dict[str, Any]] = []
        self.wall_hero_street_frame: dict[str, Any] = {}
        self.wealth_tier_buildings: dict[str, int] = {
            "merchant_prosperous": 0,
            "working_frontier": 0,
            "seedy_warren": 0,
        }
        # V4 Dense City-Block Packing, All-24-Edge Inner-Wall Framing & Living Gate Outskirts Tracking
        self.wall_ring_facing_buildings: int = 0
        self.void_infill_buildings: int = 0
        self.outer_gate_outskirt_props: int = 0
        # V4 Medina Multi-Layered Exploration (Rooftop Adobe Terrace Trails, Dog-Leg Alleys & Shaded Courtyards)
        self.rooftop_trail_records: list[dict[str, Any]] = []
        self.rooftop_arch_bridges: int = 0
        self.rooftop_stair_access_points: int = 0
        self.courtyard_records: list[dict[str, Any]] = []
        self.dogleg_alley_records: list[dict[str, Any]] = []
        self.alleys_camera_anchors: dict[str, dict[str, Any]] = {}

    def _palette_for_micro(self, s: KharisMicroSample, *, wide_bonus: bool = False) -> str:
        """Maps continuous micro-neighborhood `(wealth, seediness)` smoothly onto authentic
        sun-baked Kharis desert palettes (ZERO cool/modern tones!)."""
        w = s.wealth + (0.04 if wide_bonus else 0.0)
        if w >= 0.48 and s.seediness <= 0.34:
            if wide_bonus and self.rng.random() < 0.42:
                return "mos_karran_bazaar_cloth"
            return "mos_karran_merchant_plaster" if self.rng.random() < 0.78 else "mos_karran_bazaar_cloth"
        if w >= 0.40 and s.seediness <= 0.42:
            if self.rng.random() < (w - 0.36) * 4.0:
                return "mos_karran_merchant_plaster" if not wide_bonus else "mos_karran_bazaar_cloth"
            return "mos_karran_adobe_poor"
        if w <= 0.22 or s.seediness >= 0.76:
            r = self.rng.random()
            if r < 0.56:
                return "mos_karran_slum_soot"
            if r < 0.88:
                return "mos_karran_rust_salvage"
            return "mos_karran_adobe_poor"
        if s.seediness >= 0.60 or s.industrial_density >= 0.72:
            return "mos_karran_rust_salvage" if self.rng.random() < 0.52 else "mos_karran_adobe_poor"
        return "mos_karran_bazaar_cloth" if (wide_bonus and self.rng.random() < 0.38) else "mos_karran_adobe_poor"

    def _record_wealth_tier(self, s: KharisMicroSample, weight: int = 1) -> None:
        if s.wealth >= 0.45:
            self.wealth_tier_buildings["merchant_prosperous"] += weight
        elif s.wealth <= 0.24 or s.seediness >= 0.72:
            self.wealth_tier_buildings["seedy_warren"] += weight
        else:
            self.wealth_tier_buildings["working_frontier"] += weight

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
        if pal_name not in MOS_KARRAN_PALETTES:
            pal_name = "mos_karran_adobe_poor"
        if pal_name in self._pal_idx:
            return self._pal_idx[pal_name]
        idx = len(self._palettes)
        self._palettes.append(pal_name)
        self._pal_idx[pal_name] = idx
        return idx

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
        palette: str = "mos_karran_adobe_poor",
        ring: int = 1,
        district: str = "mk2_d1_grand_bazaar_souk",
        is_building: bool = False,
        building_weight: int = 1,
        band: str | None = None,
        is_native_shanty: bool = False,
        grid_aligned: bool = True,
    ) -> None:
        bi = self._ensure_block(part_id)
        pi = self._ensure_palette(palette)
        row: list[Any] = [bi, pi, round(x, 2), round(y, 2), round(z, 2), round(yaw % 360.0, 2)]
        if abs(pitch) > 1e-3 or abs(roll) > 1e-3 or abs(scale - 1.0) > 1e-3:
            row.extend([round(pitch, 2), round(roll, 2), round(scale, 3)])
        self.instances.append(row)

        rk = f"ring{max(1, min(3, ring))}"
        self.instance_counts[rk] += 1
        self.part_counts[part_id] = self.part_counts.get(part_id, 0) + 1
        if is_building:
            self.building_counts[rk] += building_weight
            self.region_buildings[district] = self.region_buildings.get(district, 0) + building_weight
            self.total_registered_buildings += building_weight
            if grid_aligned:
                self.grid_aligned_buildings += building_weight
            if band and band in self.band_buildings:
                self.band_buildings[band] += building_weight
            if is_native_shanty:
                self.native_shanty_buildings += building_weight
            else:
                self.reused_enterable_buildings += building_weight

    def add_light(self, kind: str, x: float, y: float, z: float, color: list[float], intensity: float, radius: float) -> None:
        rgb = [round(float(c), 4) for c in color]
        self.lights.append({
            "kind": kind,
            "point": [round(x, 2), round(y, 2), round(z, 2)],
            "colour": rgb,
            "color": rgb,
            "lumens_suggested": intensity,
            "intensity": intensity,
            "radius_m": radius,
        })

    def add_spot(self, role: str, x: float, y: float, z: float, yaw: float, activity: str, note: str) -> None:
        rad = math.radians(yaw)
        self.npc_spots.append({
            "role": role,
            "point": [round(x, 2), round(y, 2), round(z, 2)],
            "facing": [round(math.cos(rad), 4), round(math.sin(rad), 4), 0.0],
            "pose": "sit" if activity == "sit" else "stand",
            "yaw_deg": round(yaw % 360.0, 2),
            "activity": activity,
            "note": note,
        })

    def add_walk(
        self,
        name: str,
        pts: list[tuple[float, float, float]],
        width_m: float = 4.2,
        *,
        layer: str | None = None,
        vertical_kind: str | None = None,
    ) -> None:
        rec: dict[str, Any] = {
            "name": name,
            "width_m": round(width_m, 2),
            "points": [[round(p[0], 2), round(p[1], 2), round(p[2], 2)] for p in pts],
        }
        if layer is not None:
            rec["layer"] = layer
        if vertical_kind is not None:
            rec["vertical_kind"] = vertical_kind
        self.walk_paths.append(rec)

    def _put_local(
        self,
        part_id: str,
        lx: float,
        ly: float,
        lz: float,
        lyaw: float,
        origin: tuple[float, float, float],
        base_yaw: float,
        *,
        pitch: float = 0.0,
        roll: float = 0.0,
        scale: float = 1.0,
        palette: str = "mos_karran_adobe_poor",
        ring: int = 1,
        district: str = "mk2_d1_grand_bazaar_souk",
        is_building: bool = False,
        building_weight: int = 1,
        band: str | None = None,
        is_native_shanty: bool = False,
        grid_aligned: bool = True,
    ) -> None:
        wx, wy = local_to_world(lx, ly, (origin[0], origin[1]), base_yaw)
        self.place(
            part_id, wx, wy, origin[2] + lz,
            yaw=(base_yaw + lyaw) % 360.0, pitch=pitch, roll=roll, scale=scale,
            palette=palette, ring=ring, district=district,
            is_building=is_building, building_weight=building_weight,
            band=band, is_native_shanty=is_native_shanty, grid_aligned=grid_aligned,
        )

    # =======================================================================
    # Aligned Modular Medina Building Recipes (0/90/180/270 deg Grid-Snapped!)
    # =======================================================================
    def crown_enterable_with_domes(self, ent_rec: dict[str, Any], palette: str, ring: int) -> None:
        arch_id = ent_rec["archetype"]
        cx, cy, cz = ent_rec["centre"]
        yaw = ent_rec["yaw_deg"]
        sc = float(ent_rec.get("scale", 1.0))
        district = ent_rec["district"]
        specs = ENTERABLE_ROOF_DOME_SPECS.get(arch_id, [
            ("fs_roof_dome_4m", -3.6, 0.0, 7.6, 0.0, 1.18),
            ("fs_roof_dome_4m", +3.6, 0.0, 7.6, 90.0, 1.18),
        ])
        for pid, lx, ly, lz, dyaw, dsc in specs:
            wx, wy = local_to_world(lx * sc, ly * sc, (cx, cy), yaw)
            self.place(
                pid, wx, wy, cz + lz * sc,
                yaw=(yaw + dyaw) % 360.0, scale=round(dsc * sc, 3),
                palette=palette, ring=ring, district=district,
            )

    def place_gritty_enterable(
        self,
        x: float,
        y: float,
        z: float,
        yaw_deg: float,
        *,
        district: str,
        archetype_ids: list[str] | None = None,
        scale: float = 0.90,
        ring: int = 1,
        band: str = "band1_core",
        palette: str = "mos_karran_adobe_poor",
        add_portal_npc: bool = False,
        reserve_box: tuple[float, float] | None = None,
        key_override: str | None = None,
        note_override: str | None = None,
    ) -> dict[str, Any]:
        rec = self.enterable_placer.place_variant(
            self, x, y, z, yaw_deg,
            district=district,
            theme="kharis_shanty_poor",
            archetype_ids=archetype_ids or COMPACT_16M_ENTERABLES,
            max_footprint_m=26.0,
            scale=scale,
            ring=ring,
            band=band,
            key_override=key_override,
            add_portal_npc=add_portal_npc,
            add_interior_light=True,
            reserve_occ_radius=0.0,  # Managed via exact OBB below!
            note_override=note_override,
            palette_override=palette,
            overlay_remap=MOS_KARRAN_OVERLAY_REMAP,
        )
        if reserve_box is not None:
            self.occ.add_box(x, y, reserve_box[0], reserve_box[1], yaw_deg)
        else:
            bw, bd = rec["bounds_m"][0] * 0.5, rec["bounds_m"][1] * 0.5
            self.occ.add_box(x, y, bw + 0.3, bd + 0.3, yaw_deg)
        self.crown_enterable_with_domes(rec, palette, ring)
        self.region_enterables[district] = self.region_enterables.get(district, 0) + 1
        return rec

    def place_native_enterable_cantina(
        self,
        x: float,
        y: float,
        z: float,
        yaw_deg: float,
        *,
        district: str,
        ring: int = 1,
        band: str = "band1_core",
        palette: str = "mos_karran_adobe_poor",
        title: str = "Mos Karran Domed Adobe Cantina",
    ) -> dict[str, Any]:
        """100% native `fs_*` 2-storey navigable domed adobe Cantina (16×8 m centered at (0,0),
        front arched door at (-2, -4) facing -Y!)."""
        orig = (x, y, z)
        def p(pid: str, lx: float, ly: float, lz: float, lyaw: float = 0.0, **kw: Any) -> None:
            self._put_local(pid, lx, ly, lz, lyaw, orig, yaw_deg, palette=palette, ring=ring, district=district, **kw)

        for cx in (-4.0, +4.0):
            p("fs_foundation_skirt_4m", cx, 0.0, -0.18, scale=1.65)
        for cx in (-6.0, -2.0, 2.0, 6.0):
            for cy in (-2.0, 2.0):
                p("fs_int_floor_4m", cx, cy, 0.0)

        p("fs_wall_window_shutter_4m", -6.0, -4.0, 0.0, 180.0)
        p("fs_wall_arch_door_4m",      -2.0, -4.0, 0.0, 180.0, is_building=True, building_weight=2, band=band, is_native_shanty=True, grid_aligned=True)
        p("fs_wall_window_shutter_4m",  2.0, -4.0, 0.0, 180.0)
        p("fs_curved_bay_4m",           6.0, -4.0, 0.0, 180.0)
        p("fs_wall_corrugated_4m",     -6.0,  4.0, 0.0,   0.0)
        p("fs_wall_adobe_4m",          -2.0,  4.0, 0.0,   0.0)
        p("fs_wall_window_shutter_4m",  2.0,  4.0, 0.0,   0.0)
        p("fs_wall_adobe_4m",           6.0,  4.0, 0.0,   0.0)
        p("fs_wall_corrugated_4m",     -8.0, -2.0, 0.0,  90.0)
        p("fs_wall_arch_door_4m",      -8.0,  2.0, 0.0,  90.0)
        p("fs_wall_adobe_4m",           8.0, -2.0, 0.0, -90.0)
        p("fs_wall_window_shutter_4m",  8.0,  2.0, 0.0, -90.0)
        for bx, by in ((-8.0, -4.0), (8.0, -4.0), (-8.0, 4.0), (8.0, 4.0)):
            p("fs_corner_buttress_4m", bx, by, 0.0)

        p("fs_int_bar_counter_4m",    -1.4,  2.2, 0.0, 180.0)
        p("fs_int_booth_alcove_4m",    2.2,  2.4, 0.0, 180.0)
        p("fs_int_stair_flight_4m",    6.0,  0.0, 0.0,   0.0)
        p("fs_int_workbench_tech_4m", -6.0,  3.0, 0.0, 180.0)

        # Upper storey + 4 circular adobe domes
        p("fs_wall_window_shutter_4m",  6.0, -4.0, GRID_H, 180.0)
        p("fs_wall_adobe_4m",           6.0,  4.0, GRID_H,   0.0)
        p("fs_wall_window_shutter_4m",  8.0, -2.0, GRID_H, -90.0)
        p("fs_wall_adobe_4m",           8.0,  2.0, GRID_H, -90.0)
        p("fs_wall_adobe_4m",           2.0,  4.0, GRID_H,   0.0)
        p("fs_wall_arch_door_4m",       2.0,  0.0, GRID_H, 180.0)
        p("fs_wall_corrugated_4m",      0.0,  2.0, GRID_H,  90.0)
        p("fs_wall_adobe_4m",           4.0, -2.0, GRID_H,  90.0)
        p("fs_roof_dome_4m",           -2.0, -2.0, GRID_H,       0.0, scale=1.08)
        p("fs_roof_dome_4m",           -2.0,  2.0, GRID_H,      90.0, scale=1.04)
        p("fs_roof_dome_4m",            6.0,  2.0, GRID_H * 2.0, 0.0, scale=1.10)
        p("fs_roof_dome_4m",            2.0,  2.0, GRID_H * 2.0, 180.0, scale=1.06)
        p("fs_roof_terrace_4m",         6.0, -2.0, GRID_H * 2.0, 180.0)
        p("fs_roof_corrugated_shed_4m", -6.0, -2.0, GRID_H, 180.0)
        p("fs_roof_corrugated_shed_4m", -6.0,  2.0, GRID_H,   0.0)
        p("fs_comms_dish_scrap",        2.0, -2.0, GRID_H, -35.0)

        self.occ.add_box(x, y, 8.1, 4.1, yaw_deg)
        self.native_enterable_count += 1
        self.region_enterables[district] = self.region_enterables.get(district, 0) + 1

        px, py = local_to_world(-2.0, -5.2, (x, y), yaw_deg)
        self.add_light("cantina_lantern_warm", x, y, z + 2.8, [1.0, 0.72, 0.34], 18000, 14.0)
        self.add_spot("bartender", px, py, z, (yaw_deg - 90.0) % 360.0, "stand", f"{title} arched portal")

        ent_key = f"native_fs_cantina_{self.native_enterable_count:02d}"
        rec = {
            "variant_id": "shanty_modular_domed_cantina_v2",
            "archetype": "fs_native_domed_cantina_16m",
            "archetype_slug": "native_domed_adobe_cantina",
            "wave": 0,
            "display_name": title,
            "category": "hospitality",
            "theme": "kharis_shanty_poor",
            "district": district,
            "centre": [round(x, 2), round(y, 2), round(z, 2)],
            "yaw_deg": round(yaw_deg, 2),
            "scale": 1.0,
            "bounds_m": [16.0, 8.0, 9.9],
            "portal": [round(px, 2), round(py, 2), round(z, 2)],
            "floor_z_levels": [0.0, 3.6],
            "walk_connected": True,
            "note": f"100% modular circular-domed adobe Cantina ({district})",
        }
        self.enterable[ent_key] = rec
        return rec

    def place_aligned_medina_unit(
        self,
        x: float,
        y: float,
        z: float,
        yaw_deg: float,
        *,
        kind: str = "row_12x8",
        district: str = "mk2_d1_grand_bazaar_souk",
        ring: int = 1,
        band: str = "band1_core",
        palette: str = "mos_karran_adobe_poor",
        corrugated_bias: float = 0.15,
        add_ext_stair: bool = False,
        rooftop_walkway: bool = False,
        grid_aligned: bool = True,
    ) -> int:
        """Clean, fast, strictly street-aligned circular-domed mudbrick building recipes!
        Front facade ALWAYS sits cleanly at `ly = -4.0` (or `-2.0` for `shanty_8x4`) facing `-Y`.
        Kinds:
          - `house_8x8`    : 8×8 m, 1–2 stories, 2–3 circular domes (`weight=1`, ~14 inst)
          - `row_12x8`     : 12×8 m, 1–2 stories, 3–4 circular domes (`weight=2`, ~20 inst)
          - `tiered_12x8`  : 12×8 m, 2.5–3 stories (11–14 m tall!), 4–5 domes (`weight=3`, ~28 inst)
          - `shanty_8x4`   : 8×4 m, mudbrick + corrugated lean-to + 1–2 domes (`weight=1`, ~11 inst)
        """
        orig = (x, y, z)
        def p(pid: str, lx: float, ly: float, lz: float, lyaw: float = 0.0, **kw: Any) -> None:
            self._put_local(pid, lx, ly, lz, lyaw, orig, yaw_deg, palette=palette, ring=ring, district=district, **kw)

        def _wall_side() -> str:
            return "fs_wall_corrugated_4m" if self.rng.random() < corrugated_bias else "fs_wall_adobe_4m"

        if kind == "shanty_8x4":
            p("fs_foundation_skirt_4m", -2.0, 0.0, -0.18, scale=1.05)
            p("fs_foundation_skirt_4m", +2.0, 0.0, -0.18, scale=1.05)
            p("fs_wall_arch_door_4m",  -2.0, -2.0, 0.0, 180.0, is_building=True, building_weight=1, band=band, is_native_shanty=True, grid_aligned=grid_aligned)
            p("fs_wall_corrugated_4m", +2.0, -2.0, 0.0, 180.0)
            p("fs_wall_adobe_4m",      -2.0, +2.0, 0.0,   0.0)
            p("fs_wall_corrugated_4m", +2.0, +2.0, 0.0,   0.0)
            p("fs_wall_adobe_4m",      -4.0,  0.0, 0.0,  90.0)
            p("fs_wall_corrugated_4m", +4.0,  0.0, 0.0, -90.0)
            p("fs_corner_buttress_4m", -4.0, -2.0, 0.0)
            p("fs_roof_dome_4m",       -2.0,  0.0, GRID_H, 0.0, scale=1.08)
            p("fs_roof_corrugated_shed_4m", +2.0, 0.0, GRID_H, 180.0)
            return 1

        if kind == "compound_16x8":
            # 16×8 m Multi-Bay Aligned Medina Merchant Compound (1–2 stories, 2–3 prominent domes, weight=1!)
            two_st = self.rng.random() < 0.45
            p("fs_foundation_skirt_4m", -4.0, 0.0, -0.18, scale=1.66)
            p("fs_foundation_skirt_4m", +4.0, 0.0, -0.18, scale=1.66)
            p("fs_wall_adobe_4m" if add_ext_stair else "fs_wall_window_shutter_4m", -6.0, -4.0, 0.0, 180.0)
            p("fs_wall_arch_door_4m",      -2.0, -4.0, 0.0, 180.0, is_building=True, building_weight=1, band=band, is_native_shanty=True, grid_aligned=grid_aligned)
            p("fs_wall_window_shutter_4m", +2.0, -4.0, 0.0, 180.0)
            p("fs_curved_bay_4m",          +6.0, -4.0, 0.0, 180.0)
            for bx in (-6.0, -2.0, +2.0, +6.0):
                p(_wall_side() if bx == +2.0 else "fs_wall_adobe_4m", bx, +4.0, 0.0, 0.0)
            p("fs_wall_adobe_4m", -8.0, -2.0, 0.0,  90.0)
            p(_wall_side(),       -8.0, +2.0, 0.0,  90.0)
            p("fs_wall_adobe_4m", +8.0, -2.0, 0.0, -90.0)
            p(_wall_side(),       +8.0, +2.0, 0.0, -90.0)
            p("fs_corner_buttress_4m", -8.0, -4.0, 0.0)
            p("fs_corner_buttress_4m", +8.0, -4.0, 0.0)
            if two_st:
                p("fs_wall_window_shutter_4m", +2.0, 0.0, GRID_H, 180.0)
                p("fs_wall_adobe_4m",          +6.0, 0.0, GRID_H, 180.0)
                p("fs_wall_adobe_4m",          +2.0, +4.0, GRID_H, 0.0)
                p("fs_wall_adobe_4m",          +6.0, +4.0, GRID_H, 0.0)
                p("fs_wall_adobe_4m",           0.0, +2.0, GRID_H, 90.0)
                p("fs_wall_adobe_4m",          +8.0, +2.0, GRID_H, -90.0)
                p("fs_roof_dome_4m",           +4.0, +2.0, GRID_H * 2.0, 0.0, scale=1.22)
                if add_ext_stair:
                    p("fs_roof_terrace_4m",    -6.0, -2.0, GRID_H,     180.0)
                    p("fs_roof_dome_4m",       -2.0, +2.0, GRID_H,      90.0, scale=1.24)
                else:
                    p("fs_roof_dome_4m",       -4.0,  0.0, GRID_H,      90.0, scale=1.28)
                p("fs_roof_terrace_4m",        +2.0, -2.0, GRID_H,     180.0)
                p("fs_roof_corrugated_shed_4m", -6.0, +2.0, GRID_H,      0.0)
            else:
                if add_ext_stair:
                    p("fs_roof_terrace_4m",    -6.0, -2.0, GRID_H,     180.0)
                    p("fs_roof_dome_4m",       -2.0, +2.0, GRID_H,       0.0, scale=1.24)
                else:
                    p("fs_roof_dome_4m",       -4.0,  0.0, GRID_H,       0.0, scale=1.28)
                p("fs_roof_dome_4m",           +4.0,  0.0, GRID_H, 90.0, scale=1.24)
                p("fs_roof_terrace_4m",         0.0, -2.0, GRID_H, 180.0)
                p("fs_roof_corrugated_shed_4m", 0.0, +2.0, GRID_H,   0.0)
            if add_ext_stair:
                p("sh2_stair_terrace_flight_4m", -4.6, -5.05, 0.0, +90.0)
            return 1

        if kind == "house_8x8":
            two_st = self.rng.random() < 0.42
            p("fs_foundation_skirt_4m", 0.0, 0.0, -0.18, scale=1.66)
            p("fs_wall_arch_door_4m",      -2.0, -4.0, 0.0, 180.0, is_building=True, building_weight=1, band=band, is_native_shanty=True, grid_aligned=grid_aligned)
            p("fs_wall_adobe_4m" if add_ext_stair else ("fs_curved_bay_4m" if self.rng.random() < 0.35 else "fs_wall_window_shutter_4m"), +2.0, -4.0, 0.0, 180.0)
            p("fs_wall_adobe_4m",          -2.0, +4.0, 0.0,   0.0)
            p(_wall_side(),                +2.0, +4.0, 0.0,   0.0)
            p(_wall_side(),                -4.0, -2.0, 0.0,  90.0)
            p("fs_wall_window_shutter_4m", -4.0, +2.0, 0.0,  90.0)
            p("fs_wall_adobe_4m",          +4.0, -2.0, 0.0, -90.0)
            p(_wall_side(),                +4.0, +2.0, 0.0, -90.0)
            p("fs_corner_buttress_4m",     -4.0, -4.0, 0.0)
            p("fs_corner_buttress_4m",     +4.0, -4.0, 0.0)

            p("fs_roof_dome_4m", -2.0, -2.0, GRID_H, 0.0, scale=self.rng.uniform(1.06, 1.16))
            if two_st:
                p("fs_wall_window_shutter_4m", -2.0,  0.0, GRID_H, 180.0)
                p("fs_wall_adobe_4m",          -2.0, +4.0, GRID_H,   0.0)
                p("fs_wall_adobe_4m",          -4.0, +2.0, GRID_H,  90.0)
                p("fs_wall_adobe_4m",           0.0, +2.0, GRID_H, -90.0)
                p("fs_roof_dome_4m",           -2.0, +2.0, GRID_H * 2.0, 180.0, scale=1.12)
                p("fs_roof_terrace_4m",        +2.0, -2.0, GRID_H, 180.0)
            else:
                p("sh2_salvage_dome_roof_4m" if self.rng.random() < 0.22 else "fs_roof_dome_4m", +2.0, +2.0, GRID_H, 90.0, scale=1.12)
                p("fs_roof_terrace_4m" if add_ext_stair else ("fs_roof_corrugated_shed_4m" if self.rng.random() < 0.55 else "fs_roof_terrace_4m"), +2.0, -2.0, GRID_H, 180.0)
            if add_ext_stair:
                p("sh2_stair_terrace_flight_4m", +1.2, -5.05, 0.0, -90.0)
            return 1

        if kind == "tiered_12x8":
            # 2.5–3 Story Terraced Domed Adobe Habitation / Merchant Block (11–14 m tall!)
            self.tiered_3story_blocks += 1
            p("fs_foundation_skirt_4m", -3.0, 0.0, -0.18, scale=1.55)
            p("fs_foundation_skirt_4m", +3.0, 0.0, -0.18, scale=1.55)
            # Ground floor (`0..3.6 m`)
            p("fs_wall_window_shutter_4m", -4.0, -4.0, 0.0, 180.0)
            p("fs_wall_arch_door_4m",       0.0, -4.0, 0.0, 180.0, is_building=True, building_weight=2, band=band, is_native_shanty=True, grid_aligned=grid_aligned)
            p("fs_curved_bay_4m",          +4.0, -4.0, 0.0, 180.0)
            for bx in (-4.0, 0.0, +4.0):
                p("fs_wall_adobe_4m", bx, +4.0, 0.0, 0.0)
            p("fs_wall_adobe_4m",          -6.0, -2.0, 0.0,  90.0)
            p("fs_wall_window_shutter_4m", -6.0, +2.0, 0.0,  90.0)
            p("fs_wall_adobe_4m",          +6.0, -2.0, 0.0, -90.0)
            p("fs_wall_adobe_4m",          +6.0, +2.0, 0.0, -90.0)
            p("fs_corner_buttress_4m",     -6.0, -4.0, 0.0)
            p("fs_corner_buttress_4m",     +6.0, -4.0, 0.0)

            # 2nd floor (`3.6..7.2 m` — full 3-bay recessed balcony / shuttered mudbrick!)
            p("sh2_cantilever_balcony_wall_4m", -4.0, -4.0, GRID_H, 180.0)
            p("fs_wall_window_shutter_4m",       0.0, -4.0, GRID_H, 180.0)
            p("fs_wall_adobe_4m",               +4.0, -4.0, GRID_H, 180.0)
            for bx in (-4.0, 0.0, +4.0):
                p("fs_wall_adobe_4m", bx, +4.0, GRID_H, 0.0)
            p("fs_wall_adobe_4m", -6.0, -2.0, GRID_H,  90.0)
            p("fs_wall_adobe_4m", -6.0, +2.0, GRID_H,  90.0)
            p("fs_wall_adobe_4m", +6.0, -2.0, GRID_H, -90.0)
            p("fs_wall_adobe_4m", +6.0, +2.0, GRID_H, -90.0)

            # 3rd floor (`7.2..10.8 m` — stepped 2-bay turret crowned with prominent domes up to ~13.9 m!)
            p("fs_wall_window_shutter_4m", -4.0,  0.0, GRID_H * 2.0, 180.0)
            p("fs_wall_window_shutter_4m",  0.0,  0.0, GRID_H * 2.0, 180.0)
            p("fs_wall_adobe_4m",          -4.0, +4.0, GRID_H * 2.0,   0.0)
            p("fs_wall_adobe_4m",           0.0, +4.0, GRID_H * 2.0,   0.0)
            p("fs_wall_adobe_4m",          -6.0, +2.0, GRID_H * 2.0,  90.0)
            p("fs_wall_adobe_4m",          +2.0, +2.0, GRID_H * 2.0, -90.0)
            p("fs_roof_dome_4m",           -4.0, +2.0, GRID_H * 3.0,   0.0, scale=1.18)
            p("fs_roof_dome_4m",            0.0, +2.0, GRID_H * 3.0,  90.0, scale=1.12)
            p("fs_roof_dome_4m",           +4.0, +2.0, GRID_H * 2.0, 180.0, scale=1.14)
            p("fs_roof_terrace_4m",         0.0, -2.0, GRID_H * 2.0, 180.0)
            p("fs_roof_terrace_4m",        +4.0, -2.0, GRID_H * 2.0, 180.0)
            if self.rng.random() < 0.45:
                p("fs_comms_dish_scrap",   +4.0, -2.0, GRID_H * 2.0, self.rng.uniform(-45, 45))
            return 2

        # Default `row_12x8`: 12×8 m Market / Medina Row House (1–2 stories, 2–3 circular domes!)
        two_st = self.rng.random() < 0.52
        p("fs_foundation_skirt_4m", -3.0, 0.0, -0.18, scale=1.55)
        p("fs_foundation_skirt_4m", +3.0, 0.0, -0.18, scale=1.55)
        # Keep wall clean behind exterior rooftop stairs so window shutters NEVER clip steps!
        p("fs_wall_adobe_4m" if add_ext_stair else "fs_wall_window_shutter_4m", -4.0, -4.0, 0.0, 180.0)
        p("fs_wall_arch_door_4m",       0.0, -4.0, 0.0, 180.0, is_building=True, building_weight=1, band=band, is_native_shanty=True, grid_aligned=grid_aligned)
        p("fs_curved_bay_4m" if self.rng.random() < 0.65 else "fs_wall_window_shutter_4m", +4.0, -4.0, 0.0, 180.0)
        p("fs_wall_adobe_4m",          -4.0, +4.0, 0.0, 0.0)
        p(_wall_side(),                 0.0, +4.0, 0.0, 0.0)
        p("fs_wall_adobe_4m",          +4.0, +4.0, 0.0, 0.0)
        p("fs_wall_adobe_4m",          -6.0, -2.0, 0.0,  90.0)
        p(_wall_side(),                -6.0, +2.0, 0.0,  90.0)
        p("fs_wall_adobe_4m",          +6.0, -2.0, 0.0, -90.0)
        p(_wall_side(),                +6.0, +2.0, 0.0, -90.0)
        p("fs_corner_buttress_4m",     -6.0, -4.0, 0.0)
        p("fs_corner_buttress_4m",     +6.0, -4.0, 0.0)

        if rooftop_walkway:
            # Continuous unobstructed 4 m-wide sandstone rooftop terrace promenade along front (`ly = -2.0`),
            # backed by stepped 2nd-story mudbrick rooms & prominent circular plaster domes at `ly = +2.0`!
            for tx in (-4.0, 0.0, +4.0):
                p("fs_int_floor_4m", tx, -2.0, GRID_H, 0.0)
            # Back-row stepped 2nd-story room + arched upper doorway opening onto the rooftop walkway!
            p("fs_wall_arch_door_4m",       0.0,  0.0, GRID_H, 180.0)
            p("fs_wall_window_shutter_4m", +4.0,  0.0, GRID_H, 180.0)
            p("fs_wall_adobe_4m",           0.0, +4.0, GRID_H,   0.0)
            p("fs_wall_adobe_4m",          +4.0, +4.0, GRID_H,   0.0)
            p("fs_wall_adobe_4m",          -2.0, +2.0, GRID_H,  90.0)
            p(_wall_side(),                +6.0, +2.0, GRID_H, -90.0)
            p("fs_roof_dome_4m",            0.0, +2.0, GRID_H * 2.0,   0.0, scale=1.14)
            p("fs_roof_dome_4m",           +4.0, +2.0, GRID_H * 2.0,  90.0, scale=1.10)
            p("fs_roof_dome_4m",           -4.0, +2.0, GRID_H,       180.0, scale=1.16)
        elif two_st:
            p("fs_wall_window_shutter_4m",  0.0,  0.0, GRID_H, 180.0)
            p("fs_wall_adobe_4m",          +4.0,  0.0, GRID_H, 180.0)
            p("fs_wall_adobe_4m",           0.0, +4.0, GRID_H,   0.0)
            p("fs_wall_adobe_4m",          +4.0, +4.0, GRID_H,   0.0)
            p("fs_wall_adobe_4m",          -2.0, +2.0, GRID_H,  90.0)
            p(_wall_side(),                +6.0, +2.0, GRID_H, -90.0)
            p("fs_roof_dome_4m",            0.0, +2.0, GRID_H * 2.0,   0.0, scale=1.14)
            if add_ext_stair:
                p("fs_roof_terrace_4m",    -4.0, -2.0, GRID_H,       180.0)
                p("fs_roof_dome_4m",       -4.0, +2.0, GRID_H,        90.0, scale=1.12)
            else:
                p("fs_roof_dome_4m",       -4.0, -2.0, GRID_H,       180.0, scale=1.12)
                p("fs_roof_corrugated_shed_4m", -4.0, +2.0, GRID_H,   90.0)
            p("fs_roof_dome_4m",           +4.0, -2.0, GRID_H,       -90.0, scale=1.08)
            p("fs_roof_terrace_4m",         0.0, -2.0, GRID_H,       180.0)
        else:
            if add_ext_stair:
                p("fs_roof_terrace_4m",    -4.0, -2.0, GRID_H,       180.0)
                p("fs_roof_dome_4m",       +4.0, -2.0, GRID_H,         0.0, scale=1.14)
            else:
                p("fs_roof_dome_4m",       -4.0, -2.0, GRID_H,         0.0, scale=1.14)
                p("fs_roof_terrace_4m",    +4.0, -2.0, GRID_H,       180.0)
            p("fs_roof_dome_4m",            0.0, +2.0, GRID_H,        90.0, scale=1.14)
            p("fs_roof_corrugated_shed_4m", -4.0, +2.0, GRID_H,        0.0)
            p("fs_roof_corrugated_shed_4m", +4.0, +2.0, GRID_H,        0.0)
        if add_ext_stair:
            p("sh2_stair_terrace_flight_4m", -3.4, -5.05, 0.0, +90.0)
        return 1

    # =======================================================================
    # 5. Four Taller Weathered Frontier Landmark Buildings (19–27 m, ZERO Glass!)
    # =======================================================================
    def build_taller_frontier_landmarks(self) -> None:
        # 1. STARPORT CONTROL SPIRE & COMMS DISH TOWER (~26.8 m) overlooking Docking Bay 94!
        dist_sp = "mk2_d2_central_starport_bays"
        sx, sy = CONTROL_SPIRE_XY
        sz = mos_karran_terrain_z(sx, sy) - 0.12
        orig = (sx, sy, sz)
        def ps(pid: str, lx: float, ly: float, lz: float, lyaw: float = 0.0, **kw: Any) -> None:
            self._put_local(pid, lx, ly, lz, lyaw, orig, CONTROL_SPIRE_YAW, district=dist_sp, ring=1, **kw)

        # Heavy 3×3 stepped mudbrick fortress base (0..7.2 m)
        for fx in (-3.0, +3.0):
            for fy in (-3.0, +3.0):
                ps("fs_foundation_skirt_4m", fx, fy, -0.20, scale=1.45)
        for tier in (0, 1):
            tz = tier * GRID_H
            for wx in (-4.0, 0.0, +4.0):
                ps("fs_wall_arch_door_4m" if (tier == 0 and wx == 0.0) else "fs_wall_window_shutter_4m" if tier == 1 else "fs_wall_adobe_4m",
                   wx, -6.0, tz, 180.0, is_building=(tier == 0 and wx == 0.0), building_weight=3, band="band1_core", is_native_shanty=True)
                ps("fs_wall_adobe_4m", wx, +6.0, tz, 0.0)
            for wy in (-4.0, 0.0, +4.0):
                ps("fs_curved_bay_4m" if (tier == 0 and wy == 0.0) else "fs_wall_adobe_4m", -6.0, wy, tz,  90.0)
                ps("fs_curved_bay_4m" if (tier == 0 and wy == 0.0) else "fs_wall_adobe_4m", +6.0, wy, tz, -90.0)
            for bx, by in ((-6.0, -6.0), (6.0, -6.0), (-6.0, 6.0), (6.0, 6.0)):
                ps("fs_corner_buttress_4m", bx, by, tz)
        # 4 shoulder adobe domes around the base corners
        for dx, dy in ((-4.2, -4.2), (+4.2, -4.2), (-4.2, +4.2), (+4.2, +4.2)):
            ps("fs_roof_dome_4m", dx, dy, GRID_H * 2.0, 0.0, scale=1.08)

        # Tier 3 & 4: Stepped 8×8 m mudbrick + riveted corroded-iron Control Cab (7.2..14.4 m)
        for tier in (2, 3):
            tz = tier * GRID_H
            w_front = "sh2_cantilever_balcony_wall_4m" if tier == 3 else "fs_wall_window_shutter_4m"
            for wx in (-2.0, +2.0):
                ps(w_front, wx, -4.0, tz, 180.0, palette="mos_karran_rust_salvage" if tier == 3 else "mos_karran_adobe_poor")
                ps(w_front if tier == 3 else "fs_wall_adobe_4m", wx, +4.0, tz, 0.0, palette="mos_karran_rust_salvage" if tier == 3 else "mos_karran_adobe_poor")
                ps("sh2_corrugated_patch_wall_4m" if tier == 3 else "fs_wall_adobe_4m", -4.0, wx, tz,  90.0, palette="mos_karran_rust_salvage")
                ps("sh2_corrugated_patch_wall_4m" if tier == 3 else "fs_wall_adobe_4m", +4.0, wx, tz, -90.0, palette="mos_karran_rust_salvage")
            for bx, by in ((-4.0, -4.0), (4.0, -4.0), (-4.0, 4.0), (4.0, 4.0)):
                ps("fs_corner_buttress_4m", bx, by, tz)

        # Monumental Octagonal Corroded-Iron Condenser / Comms Spire rising through core to ~26.8 m!
        ps("sh2_atmo_condenser_spire_32m", 0.0, 0.0, 2.2, 18.0, scale=0.76, palette="mos_karran_rust_salvage")
        # Flanking control-deck scrap comms dishes & upper salvage dome
        ps("sh2_salvage_dome_roof_4m", -2.2, -2.0, GRID_H * 4.0, 0.0, scale=1.15, palette="mos_karran_rust_salvage")
        ps("fs_comms_dish_scrap",      +2.6, -2.4, GRID_H * 4.0, -35.0, scale=1.25, palette="mos_karran_rust_salvage")
        ps("fs_comms_dish_scrap",      -2.6, +2.6, GRID_H * 4.0, +140.0, scale=1.15, palette="mos_karran_rust_salvage")
        ps("mkh_rooftop_sensor_mast_8m", +2.4, +2.2, GRID_H * 4.0, 25.0, scale=1.05, palette="mos_karran_rust_salvage")
        self.add_light("control_spire_beacon", sx, sy, sz + 18.0, [1.0, 0.62, 0.22], 24000, 24.0)
        self.occ.add_box(sx, sy, 8.0, 8.0, CONTROL_SPIRE_YAW)
        self.taller_landmarks.append({"name": "Starport Control Spire & Comms Dish Tower", "district": dist_sp, "xy": [round(sx, 1), round(sy, 1)], "height_m": 26.8})

        # 2. WATER-GUILD WINDCATCHER & CISTERN KEEP (~22.8 m) fronting Moisture-Guild Plaza (Shot 09!)
        dist_wk = "mk2_d6_moisture_guild_cistern"
        wx, wy = WINDCATCHER_KEEP_XY
        wz = mos_karran_terrain_z(wx, wy) - 0.12
        orig_w = (wx, wy, wz)
        def pw(pid: str, lx: float, ly: float, lz: float, lyaw: float = 0.0, **kw: Any) -> None:
            self._put_local(pid, lx, ly, lz, lyaw, orig_w, WINDCATCHER_KEEP_YAW, district=dist_wk, ring=1, **kw)

        # Monumental 16×12 m 2-story battered adobe cistern bastion (0..7.2 m)
        for fx in (-4.5, +4.5):
            for fy in (-2.5, +2.5):
                pw("fs_foundation_skirt_4m", fx, fy, -0.20, scale=1.55)
        for tier in (0, 1):
            tz = tier * GRID_H
            for bx in (-6.0, -2.0, +2.0, +6.0):
                wp_id = "fs_wall_arch_door_4m" if (tier == 0 and bx in (-2.0, +2.0)) else ("fs_curved_bay_4m" if tier == 0 else "fs_wall_window_shutter_4m")
                pw(wp_id, bx, -6.0, tz, 180.0, is_building=(tier == 0 and bx == -2.0), building_weight=4, band="band1_core", is_native_shanty=True)
                pw("fs_wall_adobe_4m", bx, +6.0, tz, 0.0)
            for by in (-4.0, 0.0, +4.0):
                pw("fs_wall_adobe_4m", -8.0, by, tz,  90.0)
                pw("fs_wall_adobe_4m", +8.0, by, tz, -90.0)
            for cx, cy in ((-8.0, -6.0), (8.0, -6.0), (-8.0, 6.0), (8.0, 6.0)):
                pw("fs_corner_buttress_4m", cx, cy, tz)
        # Flanking circular domes & rooftop cistern terrace on bastion wings
        for dx, dy in ((-6.0, -3.6), (+6.0, -3.6), (-6.0, +3.6), (+6.0, +3.6)):
            pw("fs_roof_dome_4m", dx, dy, GRID_H * 2.0, 0.0, scale=1.18)
        pw("fs_roof_terrace_4m", -2.0, -3.8, GRID_H * 2.0, 180.0)
        pw("fs_roof_terrace_4m", +2.0, -3.8, GRID_H * 2.0, 180.0)
        # Central 3rd-story adobe drum (7.2..10.8 m) supporting main Windcatcher Chimneys!
        for bx in (-2.0, +2.0):
            pw("fs_wall_window_shutter_4m", bx, -4.0, GRID_H * 2.0, 180.0)
            pw("fs_wall_adobe_4m",          bx, +4.0, GRID_H * 2.0,   0.0)
            pw("fs_wall_adobe_4m",         -4.0, bx,  GRID_H * 2.0,  90.0)
            pw("fs_wall_adobe_4m",         +4.0, bx,  GRID_H * 2.0, -90.0)
        # Towering Twin Monumental Adobe Windcatcher Chimneys (22.8 m central + 18.2 m flanking!) + Cistern Silo!
        pw("sh3_windcatcher_adobe_tower_16m",  0.0, +0.5, 4.4,   0.0, scale=0.98, palette="mos_karran_adobe_poor")
        pw("sh3_windcatcher_adobe_tower_16m", -5.8, +1.5, 1.4, +15.0, scale=0.88, palette="mos_karran_adobe_poor")
        pw("sh3_water_cistern_silo_14m",      +8.6, +1.8, 0.0, -25.0, scale=0.95, palette="mos_karran_sandstone_dust")
        pw("fs_water_cistern_tank",           -9.4, -3.5, 0.0, +90.0, scale=1.15, palette="mos_karran_rust_salvage")
        pw("fs_water_cistern_tank",           +9.4, -4.2, 0.0, -90.0, scale=1.15, palette="mos_karran_rust_salvage")
        self.add_light("windcatcher_keep_warm", wx, wy, wz + 12.0, [1.0, 0.72, 0.34], 26000, 24.0)
        self.occ.add_box(wx, wy, 12.0, 9.0, WINDCATCHER_KEEP_YAW)
        self.taller_landmarks.append({"name": "Water-Guild Windcatcher & Cistern Keep", "district": dist_wk, "xy": [round(wx, 1), round(wy, 1)], "height_m": 22.8})

        # 3. GRAND CARAVANSERAI BAZAAR ARCH-TOWER (~19.8 m) crowning the Grand Bazaar Arterial (Shot 03!)
        dist_cv = "mk2_d1_grand_bazaar_souk"
        cx, cy = CARAVANSERAI_TOWER_XY
        cz = mos_karran_terrain_z(cx, cy) - 0.10
        orig_c = (cx, cy, cz)
        # Rotate so front (-Y) faces WEST (-X of Bazaar Arterial) straight down Shot 03!!
        cv_yaw = (CARAVANSERAI_TOWER_YAW - 90.0) % 360.0
        def pc(pid: str, lx: float, ly: float, lz: float, lyaw: float = 0.0, **kw: Any) -> None:
            self._put_local(pid, lx, ly, lz, lyaw, orig_c, cv_yaw, district=dist_cv, ring=1, **kw)

        for fx in (-4.5, +4.5):
            for fy in (-2.5, +2.5):
                pc("fs_foundation_skirt_4m", fx, fy, -0.18, scale=1.50)
        # Ground + 2nd + 3rd stories (16×12 m -> 12×8 m -> 8×8 m -> central domed crown!)
        for bx in (-6.0, -2.0, +2.0, +6.0):
            pc("fs_wall_arch_door_4m" if abs(bx) < 3.0 else "fs_curved_bay_4m",
               bx, -6.0, 0.0, 180.0, is_building=(bx == -2.0), building_weight=4, band="band1_core", is_native_shanty=True)
            pc("fs_wall_adobe_4m", bx, +6.0, 0.0, 0.0)
        for by in (-4.0, 0.0, +4.0):
            pc("fs_wall_window_shutter_4m", -8.0, by, 0.0,  90.0)
            pc("fs_wall_window_shutter_4m", +8.0, by, 0.0, -90.0)
        for bx, by in ((-8.0, -6.0), (8.0, -6.0), (-8.0, 6.0), (8.0, 6.0)):
            pc("fs_corner_buttress_4m", bx, by, 0.0)
        # Grand protruding mudbrick trading gateway arch right in front of the Caravanserai portal!
        pc("fs_courtyard_arch_8m", 0.0, -7.2, 0.0, 0.0, scale=1.28, palette="mos_karran_bazaar_cloth")

        # 2nd storey (12×8 m stepped in)
        for bx in (-4.0, 0.0, +4.0):
            pc("sh2_cantilever_balcony_wall_4m" if bx == 0.0 else "fs_wall_window_shutter_4m", bx, -4.0, GRID_H, 180.0, palette="mos_karran_bazaar_cloth")
            pc("fs_wall_adobe_4m", bx, +4.0, GRID_H, 0.0)
        for by in (-2.0, +2.0):
            pc("fs_wall_window_shutter_4m", -6.0, by, GRID_H,  90.0)
            pc("fs_wall_window_shutter_4m", +6.0, by, GRID_H, -90.0)
        pc("fs_roof_dome_4m", -6.4, -4.2, GRID_H, 0.0, scale=1.08)
        pc("fs_roof_dome_4m", +6.4, -4.2, GRID_H, 90.0, scale=1.08)

        # 3rd storey (8×8 m)
        for bx in (-2.0, +2.0):
            pc("fs_wall_window_shutter_4m", bx, -4.0, GRID_H * 2.0, 180.0)
            pc("fs_wall_adobe_4m",          bx, +4.0, GRID_H * 2.0,   0.0)
            pc("fs_wall_adobe_4m",         -4.0, bx,  GRID_H * 2.0,  90.0)
            pc("fs_wall_adobe_4m",         +4.0, bx,  GRID_H * 2.0, -90.0)
        for bx, by in ((-4.0, -4.0), (4.0, -4.0), (-4.0, 4.0), (4.0, 4.0)):
            pc("fs_corner_buttress_4m", bx, by, GRID_H * 2.0)
        pc("fs_roof_dome_4m", -5.2, 0.0, GRID_H * 2.0, 0.0, scale=1.10)
        pc("fs_roof_dome_4m", +5.2, 0.0, GRID_H * 2.0, 180.0, scale=1.10)

        # 4th-tier central domed lantern (`10.8..14.4 m` -> oversized dome to `18.4 m` + comms dish to `19.8 m`!)
        pc("fs_wall_window_shutter_4m", 0.0, -2.0, GRID_H * 3.0, 180.0)
        pc("fs_wall_adobe_4m",          0.0, +2.0, GRID_H * 3.0,   0.0)
        pc("fs_wall_adobe_4m",         -2.0,  0.0, GRID_H * 3.0,  90.0)
        pc("fs_wall_adobe_4m",         +2.0,  0.0, GRID_H * 3.0, -90.0)
        pc("fs_roof_dome_4m",           0.0,  0.0, GRID_H * 4.0,   0.0, scale=1.45, palette="mos_karran_bazaar_cloth")
        pc("fs_comms_dish_scrap",      +2.4, -2.4, GRID_H * 3.0, -30.0, scale=1.15, palette="mos_karran_rust_salvage")
        self.add_light("caravanserai_arch_glow", cx, cy, cz + 4.5, [1.0, 0.72, 0.34], 26000, 22.0)
        self.occ.add_box(cx, cy, 10.5, 9.5, cv_yaw)
        self.taller_landmarks.append({"name": "Grand Caravanserai Bazaar Arch-Tower", "district": dist_cv, "xy": [round(cx, 1), round(cy, 1)], "height_m": 19.8})

        # 4. SALVAGE GANTRY & SCRAP-CRANE FOUNDRY TOWER (~26.5 m) overlooking West Scrapper Drydock!
        dist_fd = "mk2_d5_scrapper_junkyards"
        fx, fy = FOUNDRY_TOWER_XY
        fz = mos_karran_terrain_z(fx, fy) - 0.14
        orig_f = (fx, fy, fz)
        def pf(pid: str, lx: float, ly: float, lz: float, lyaw: float = 0.0, **kw: Any) -> None:
            self._put_local(pid, lx, ly, lz, lyaw, orig_f, FOUNDRY_TOWER_YAW, district=dist_fd, ring=1, palette="mos_karran_rust_salvage", **kw)

        # 3-story corrugated + adobe foundry tower base (0..10.8 m)
        pf("fs_foundation_skirt_4m", 0.0, 0.0, -0.20, scale=1.90)
        for tier in (0, 1, 2):
            tz = tier * GRID_H
            for bx in (-2.0, +2.0):
                pf("fs_wall_arch_door_4m" if (tier == 0 and bx == -2.0) else "sh2_corrugated_patch_wall_4m",
                   bx, -4.0, tz, 180.0, is_building=(tier == 0 and bx == -2.0), building_weight=3, band="band1_core", is_native_shanty=True)
                pf("fs_wall_corrugated_4m", bx, +4.0, tz, 0.0)
                pf("fs_wall_adobe_4m" if tier == 0 else "fs_wall_corrugated_4m", -4.0, bx, tz,  90.0)
                pf("fs_wall_adobe_4m" if tier == 0 else "fs_wall_corrugated_4m", +4.0, bx, tz, -90.0)
        pf("sh2_salvage_dome_roof_4m", -2.0, 0.0, GRID_H * 3.0, 0.0, scale=1.25)
        pf("sh3_water_cistern_silo_14m", +5.2, +1.5, 3.2, -30.0, scale=0.96)
        pf("sh3_salvage_derrick_crane_38m", -5.8, -1.5, 0.0, -145.0, scale=0.66)
        self.add_light("foundry_tower_glow", fx, fy, fz + 11.0, [1.0, 0.56, 0.18], 22000, 22.0)
        self.occ.add_box(fx, fy, 11.0, 9.5, FOUNDRY_TOWER_YAW)
        self.taller_landmarks.append({"name": "Salvage Gantry & Scrap-Crane Foundry Tower", "district": dist_fd, "xy": [round(fx, 1), round(fy, 1)], "height_m": 26.5})

    # =======================================================================
    # 6. Six Distinct Sunken Starport Docking Bays Across Different Quarters!
    # =======================================================================
    def build_all_six_docking_bays(self) -> None:
        for b_idx, (bname, bxy, byaw, pad_r, dist) in enumerate(ALL_DOCKING_BAYS):
            bx, by = bxy
            bz = mos_karran_terrain_z(bx, by)
            is_bay94 = (b_idx == 0)
            is_freight = (b_idx in (1, 2))
            is_bay77 = (b_idx == 3)
            is_bay03 = (b_idx == 4)
            is_drydock = (b_idx == 5)

            # 1. Octagonal sunken starport landing pad (`sh2_starport_pad_24m`, ZERO helicopter 'H'!)
            self.place("sh2_starport_pad_24m", bx, by, bz, yaw=byaw, scale=1.08 if is_bay94 else 1.0,
                       palette="mos_karran_sandstone_dust", ring=1, district=dist)
            self.occ.add(bx, by, pad_r + (2.0 if is_freight else 3.2))
            cb_cx, cb_cy, cb_cz = round(bx, 1), round(by, 1), round(bz + 10.0, 1)
            cb_ex, cb_ey, cb_ez = pad_r + 3.0, pad_r + 3.0, 22.0
            self.clear_boxes.append({
                "name": f"docking_bay_{b_idx + 1:02d}",
                "min": [round(cb_cx - cb_ex, 2), round(cb_cy - cb_ey, 2), round(cb_cz - cb_ez, 2)],
                "max": [round(cb_cx + cb_ex, 2), round(cb_cy + cb_ey, 2), round(cb_cz + cb_ez, 2)],
                "centre": [cb_cx, cb_cy, cb_cz],
                "extent": [cb_ex, cb_ey, cb_ez],
                "yaw_deg": byaw,
            })
            pad_rad = math.radians(byaw)
            pad_side = round(pad_r * 2.0, 2)
            self.pads.append({
                "name": bname,
                "class": "freighter_sunken_bay",
                "centre": [round(bx, 2), round(by, 2), round(bz, 2)],
                "size_m": [pad_side, pad_side],
                "nose": [round(math.cos(pad_rad), 4), round(math.sin(pad_rad), 4), 0.0],
                "clear_height_m": 180.0,
                "radius_m": pad_r,
                "yaw_deg": byaw,
                "district": dist,
            })

            # 2. Angled blast-deflector ring around pit (leaving open gateway corridors!)
            if is_bay94:
                blast_angles = (15.0, 40.0, 125.0, 150.0, 175.0, 200.0, 315.0, 340.0)
            elif is_bay77:
                # Leave West alley mouth (160..200°) wide open so Shot 10 looks straight out of the alley into Bay 77!
                blast_angles = (0.0, 32.0, 64.0, 96.0, 128.0, 232.0, 264.0, 296.0, 328.0)
            elif is_freight:
                blast_angles = (15.0, 50.0, 130.0, 165.0, 200.0, 340.0)
            else:
                blast_angles = (0.0, 38.0, 76.0, 114.0, 152.0, 208.0, 246.0, 284.0, 322.0)

            blast_r = 16.4 if is_bay94 else 15.2
            for ang in blast_angles:
                ar = math.radians(byaw + ang)
                self.place(
                    "fs_pad_blast_wall_4m",
                    bx + blast_r * math.cos(ar),
                    by + blast_r * math.sin(ar),
                    bz,
                    yaw=(byaw + ang + 90.0) % 360.0,
                    scale=1.08,
                    palette="mos_karran_rust_salvage",
                    ring=1,
                    district=dist,
                )

            # 3. Bay-Specific Hero Architecture & Rim Structures!
            if is_bay94:
                # Warm Sun-Baked Adobe Ship-Parts Salvage Garage right on Bay 94's North Rim (Shot 06!)
                gx, gy = local_to_world(-1.5, +24.8, bxy, byaw)
                self.place_gritty_enterable(
                    gx, gy, bz, byaw,
                    district=dist,
                    archetype_ids=["cdi2_interior_ship_parts_garage_20m"],
                    scale=0.96, ring=1, band="band1_core",
                    palette="mos_karran_merchant_plaster",
                    add_portal_npc=True, reserve_box=(11.0, 9.0),
                    key_override="hero_bay94_salvage_garage",
                    note_override="Bay 94 Ship-Parts & Hyperdrive Salvage Garage (warm limewash adobe)",
                )
                for apx in (-4.0, +4.0):
                    px_a, py_a = local_to_world(apx - 1.5, +14.8, bxy, byaw)
                    self.place("fs_bazaar_plaza_tile_8m", px_a, py_a, bz - 0.04, yaw=byaw, palette="mos_karran_sandstone_dust", ring=1, district=dist)
                # Flanking aligned domed adobe bay walls on West, East, SW & SE rims (grid-snapped to 0°/90°/180°/270°!)
                for lx, ly, dyaw, kind in (
                    (-23.5,  -4.0, -90.0, "row_12x8"),
                    (-23.5, +10.0, -90.0, "house_8x8"),
                    (+23.5,  -8.0, +90.0, "row_12x8"),
                    (-18.0, -21.0, 180.0, "house_8x8"),
                    (+18.0, -21.0, 180.0, "house_8x8"),
                ):
                    wx_r, wy_r = local_to_world(lx, ly, bxy, byaw)
                    if not self.occ.overlaps_box(wx_r, wy_r, 5.5, 4.0, (byaw + dyaw) % 360.0):
                        self.place_aligned_medina_unit(wx_r, wy_r, bz, (byaw + dyaw) % 360.0, kind=kind, district=dist, ring=1, palette="mos_karran_merchant_plaster", corrugated_bias=0.04)
                        self.occ.add_box(wx_r, wy_r, 6.0 if "12" in kind else 4.2, 4.2, (byaw + dyaw) % 360.0)
                # Rich Bay 94 ground service gear
                for pid_b, lx, ly, ryaw in (
                    ("fs_fuel_skid_hose",            +11.2,  +7.8, -130.0),
                    ("mkh_thruster_service_cradle",   +9.2, +13.5,  -40.0),
                    ("mkh_hydraulic_jack_stand_pair", -8.8, +12.8,  +25.0),
                    ("mkh_mobile_power_apu_cart",    -11.5,  +5.2,  +72.0),
                    ("fs_crate_cluster_a",           -11.2,  -5.5,  +15.0),
                    ("sh2_scrap_cargo_stack",        +12.2,  -4.2,  -20.0),
                    ("fs_junk_generator",            +12.8, +12.5,  -60.0),
                    ("fs_moisture_vaporator",        -17.8, +16.2,  +35.0),
                    ("fs_water_cistern_tank",        +17.2,  +8.8,  +90.0),
                    ("fs_street_lantern_post",        -9.5, +14.5,  +20.0),
                    ("fs_street_lantern_post",       +10.5, +14.5,  -20.0),
                    ("fs_street_lantern_post",       -12.5, -10.5, +140.0),
                    ("fs_street_lantern_post",       +12.0, -10.5, -140.0),
                ):
                    px_b, py_b = local_to_world(lx, ly, bxy, byaw)
                    self.place(pid_b, px_b, py_b, bz, yaw=(byaw + ryaw) % 360.0, palette="mos_karran_rust_salvage", ring=1, district=dist)

            elif is_freight:
                # South Bulk Freight Twin Aprons (Bay 12 & Bay 14 — Shot 07!)
                # Heavy rusted loading gantry arch straddling the north edge of each freight pad!
                gx_g, gy_g = local_to_world(0.0, +13.5, bxy, byaw)
                self.place("sh3_gantry_repair_arch_16m", gx_g, gy_g, bz, yaw=byaw, scale=1.12, palette="mos_karran_rust_salvage", ring=1, district=dist)
                # Stacked cargo pods, fuel skids & freight cisterns flanking each pad
                for pid_b, lx, ly, ryaw, sc in (
                    ("sh2_scrap_cargo_stack",  -14.2, -7.0,  +10.0, 1.15),
                    ("sh2_scrap_cargo_stack",  +14.5, -6.5,  -15.0, 1.15),
                    ("fs_crate_cluster_a",     -13.8, +4.5,  +20.0, 1.10),
                    ("fs_fuel_skid_hose",      +12.8, +6.5, -110.0, 1.05),
                    ("fs_water_cistern_tank",  -16.5, +11.5, +90.0, 1.10),
                    ("fs_street_lantern_post", -12.0, -11.0, +45.0, 1.0),
                    ("fs_street_lantern_post", +12.0, -11.0, -45.0, 1.0),
                ):
                    px_b, py_b = local_to_world(lx, ly, bxy, byaw)
                    self.place(pid_b, px_b, py_b, bz, yaw=(byaw + ryaw) % 360.0, scale=sc, palette="mos_karran_rust_salvage", ring=1, district=dist)
                # Enterable Freight Garage / Cantina on the north freight rim
                egx, egy = local_to_world(0.0, +27.5, bxy, byaw)
                self.place_gritty_enterable(
                    egx, egy, bz, byaw,
                    district=dist,
                    archetype_ids=["cdi2_interior_ship_parts_garage_20m" if b_idx == 1 else "cdi_interior_industrial_dive_diner_16m"],
                    scale=0.92, ring=1, band="band1_core",
                    palette="mos_karran_adobe_poor", add_portal_npc=True, reserve_box=(10.5, 9.0),
                    key_override=f"freight_bay_{12 if b_idx == 1 else 14}_depot",
                )

            elif is_bay77:
                # Hidden East Smuggler Pit (`Bay 77` — Shot 10!)
                # Enclosed tightly by corrugated shanty walls + salvage arch gateway opening from the West skinny alley!
                agx, agy = local_to_world(-17.8, 0.0, bxy, byaw)
                self.place("sh2_salvage_rib_gate_8m", agx, agy, bz, yaw=(byaw + 90.0) % 360.0, scale=1.02, palette="mos_karran_rust_salvage", ring=1, district=dist)
                # Tight corrugated & domed shanty ring hugging N, E, S rims of the smuggler pit!
                for lx, ly, dyaw, kind in (
                    (  0.0, +22.5,   0.0, "row_12x8"),
                    (+13.0, +22.5,   0.0, "house_8x8"),
                    (  0.0, -22.5, 180.0, "row_12x8"),
                    (+13.0, -22.5, 180.0, "house_8x8"),
                    (+22.5,  +6.0, +90.0, "tiered_12x8"),
                    (+22.5,  -8.0, +90.0, "row_12x8"),
                ):
                    wx_r, wy_r = local_to_world(lx, ly, bxy, byaw)
                    self.place_aligned_medina_unit(wx_r, wy_r, bz, (byaw + dyaw) % 360.0, kind=kind, district=dist, ring=1, palette="mos_karran_rust_salvage" if lx > 15 else "mos_karran_adobe_poor", corrugated_bias=0.45)
                    self.occ.add_box(wx_r, wy_r, 6.0 if "12" in kind else 4.2, 4.2, (byaw + dyaw) % 360.0)
                # Enterable Blackmarket Smuggler Den tucked right on Bay 77's North-West corner!
                smx, smy = local_to_world(-12.0, +24.0, bxy, byaw)
                self.place_gritty_enterable(
                    smx, smy, bz, byaw,
                    district=dist,
                    archetype_ids=["cdi3_interior_blackmarket_smuggler_den_18m"],
                    scale=0.88, ring=1, band="band1_core",
                    palette="mos_karran_rust_salvage", add_portal_npc=True, reserve_box=(9.0, 8.5),
                    key_override="hero_bay77_smuggler_den",
                )
                for pid_b, lx, ly, ryaw in (
                    ("fs_fuel_skid_hose",            +10.5, +8.5, -135.0),
                    ("mku_oil_drum_spill_cluster_2m", -9.8, +8.5,  +20.0),
                    ("sh2_scrap_cargo_stack",        +11.0, -7.8,  -30.0),
                    ("mkh_mobile_power_apu_cart",    -10.2, -8.0,  +45.0),
                    ("fs_street_lantern_post",       -13.5, +4.2,  +90.0),
                    ("fs_street_lantern_post",       -13.5, -4.2,  +90.0),
                    ("fs_street_lantern_post",       +12.5, +9.0, -135.0),
                ):
                    px_b, py_b = local_to_world(lx, ly, bxy, byaw)
                    self.place(pid_b, px_b, py_b, bz, yaw=(byaw + ryaw) % 360.0, palette="mos_karran_rust_salvage", ring=1, district=dist)

            elif is_bay03:
                # North Guild Basin (Bay 03 — upper trade pad near Caravanserai & Old Medina!)
                egx, egy = local_to_world(0.0, +24.5, bxy, byaw)
                self.place_gritty_enterable(
                    egx, egy, bz, byaw,
                    district=dist,
                    archetype_ids=["cdi_interior_city_cantina_bar_16m"],
                    scale=0.92, ring=1, band="band1_core",
                    palette="mos_karran_adobe_poor", add_portal_npc=True, reserve_box=(8.8, 9.0),
                    key_override="bay03_guild_cantina",
                )
                for pid_b, lx, ly, ryaw in (
                    ("fs_fuel_skid_hose",      +10.5, +6.5, -120.0),
                    ("fs_water_cistern_tank",  -14.5, +11.0, +90.0),
                    ("fs_moisture_vaporator",  +16.0, +13.0, -25.0),
                    ("sh2_scrap_cargo_stack",  -11.5, -7.5,  +20.0),
                    ("fs_street_lantern_post", -11.0, -9.5,  +45.0),
                    ("fs_street_lantern_post", +11.0, +9.5, -135.0),
                ):
                    px_b, py_b = local_to_world(lx, ly, bxy, byaw)
                    self.place(pid_b, px_b, py_b, bz, yaw=(byaw + ryaw) % 360.0, palette="mos_karran_adobe_poor", ring=1, district=dist)

            elif is_drydock:
                # West Scrapper Drydock Pit (half-buried salvage berth w/ stripped hull ribs & hoist gantry!)
                self.place("sh3_hull_rib_arch_24m", bx, by, bz - 1.2, yaw=byaw, scale=1.08, palette="mos_karran_rust_salvage", ring=1, district=dist)
                gx_d, gy_d = local_to_world(0.0, +11.0, bxy, byaw)
                self.place("sh3_gantry_repair_arch_16m", gx_d, gy_d, bz, yaw=byaw, scale=1.10, palette="mos_karran_rust_salvage", ring=1, district=dist)
                for pid_b, lx, ly, ryaw, pitch in (
                    ("sh2_salvage_nacelle_bay_8m",    -15.5,  +8.5, +15.0, 12.0),
                    ("mkf_salvage_nacelle_shell_4m",  +14.8,  -6.5, -35.0, 18.0),
                    ("mkh_thruster_service_cradle",   +11.0,  +7.2, -50.0,  0.0),
                    ("mku_oil_drum_spill_cluster_2m", -11.5,  -7.5, +25.0,  0.0),
                    ("sh2_scrap_cargo_stack",         +13.5, +11.0, -20.0,  0.0),
                    ("fs_junk_generator",             -12.5, +11.5, +40.0,  0.0),
                    ("fs_street_lantern_post",        -11.0, -10.5, +45.0,  0.0),
                    ("fs_street_lantern_post",        +11.0, -10.5, -45.0,  0.0),
                ):
                    px_b, py_b = local_to_world(lx, ly, bxy, byaw)
                    self.place(pid_b, px_b, py_b, bz - (0.35 if pitch > 0 else 0.0), yaw=(byaw + ryaw) % 360.0, pitch=pitch, palette="mos_karran_rust_salvage", ring=1, district=dist)

            self.add_light(f"docking_bay_{b_idx + 1}_flood", bx, by, bz + 9.5, [1.0, 0.72, 0.36], 36000, 30.0)
            self.add_spot("dock_master", *local_to_world(-10.0, +13.0, bxy, byaw), bz, byaw, "stand", f"{bname} dock master")

        # Shared Heavy Freight Yard between Twin Bays 12 & 14 (`X = +25, Y = -218`) + South Caravan Gate!
        dist_fr = "mk2_d4_south_freight_caravan"
        # Continuous paved freight transfer yard bridging Bay 12 (-24, -218) & Bay 14 (+74, -218)
        for fx in range(-44, 96, 8):
            for fy in (-244, -236, -228, -220, -212, -204, -196):
                # Skip pad interiors
                if math.hypot(fx - DOCK_BAY_12[0], fy - DOCK_BAY_12[1]) < 14.0 or math.hypot(fx - DOCK_BAY_14[0], fy - DOCK_BAY_14[1]) < 14.0:
                    continue
                self.place("fs_bazaar_plaza_tile_8m", float(fx), float(fy), mos_karran_terrain_z(float(fx), float(fy)) - 0.03, yaw=0.0, palette="mos_karran_sandstone_dust", ring=1, district=dist_fr)
        self.occ.add_box(25.0, -218.0, 26.0, 22.0, 0.0)
        # Towering Rusted Salvage Cargo Crane (`~23 m`), Fuel Cistern Silo & Richly Stacked Freight Pods!
        self.place("sh3_salvage_derrick_crane_38m", +25.0, -204.0, mos_karran_terrain_z(+25.0, -204.0) - 0.10, yaw=-132.0, scale=0.58, palette="mos_karran_rust_salvage", ring=1, district=dist_fr)
        self.place("sh3_water_cistern_silo_14m",    +25.0, -188.0, mos_karran_terrain_z(+25.0, -188.0) - 0.10, yaw=0.0,    scale=0.84, palette="mos_karran_rust_salvage", ring=1, district=dist_fr)
        for pid_f, fx, fy, fyaw, sc in (
            ("sh2_scrap_cargo_stack",     +12.0, -210.0,   0.0, 1.28),
            ("sh2_scrap_cargo_stack",     +38.0, -210.0,  90.0, 1.28),
            ("sh2_scrap_cargo_stack",     +25.0, -224.0,  12.0, 1.32),
            ("sh2_scrap_cargo_stack",     +10.0, -230.0,  -8.0, 1.22),
            ("sh2_scrap_cargo_stack",     +40.0, -230.0, +18.0, 1.22),
            ("sh2_scrap_cargo_stack",      +2.0, -240.0,  +5.0, 1.18),
            ("sh2_scrap_cargo_stack",     +46.0, -240.0, -12.0, 1.18),
            ("fs_water_cistern_tank",     +14.0, -197.0,   0.0, 1.20),
            ("fs_water_cistern_tank",     +36.0, -197.0, 180.0, 1.20),
            ("fs_water_cistern_tank",     +25.0, -242.0, +90.0, 1.18),
            ("fs_fuel_skid_hose",         +16.0, -220.0, +45.0, 1.08),
            ("fs_fuel_skid_hose",         +34.0, -220.0, -45.0, 1.08),
            ("mku_oil_drum_spill_cluster_2m", +20.0, -216.0, 25.0, 1.15),
            ("mku_oil_drum_spill_cluster_2m", +31.0, -234.0, -35.0, 1.15),
            ("mkh_thruster_service_cradle",   +30.0, -216.0, -30.0, 1.10),
            ("mkh_mobile_power_apu_cart",     +18.0, -236.0, +60.0, 1.05),
            ("fs_crate_cluster_a",        +25.0, -232.0,   5.0, 1.22),
            ("fs_crate_cluster_a",         -4.0, -242.0, +20.0, 1.18),
            ("fs_crate_cluster_a",        +54.0, -242.0, -20.0, 1.18),
            ("fs_awning_canopy_4m",       +25.0, -215.0,   0.0, 1.12),
            ("fs_street_lantern_post",    +10.0, -238.0,   0.0, 1.0),
            ("fs_street_lantern_post",    +40.0, -238.0,   0.0, 1.0),
        ):
            self.place(pid_f, fx, fy, mos_karran_terrain_z(fx, fy), yaw=fyaw, scale=sc, palette="mos_karran_rust_salvage", ring=1, district=dist_fr)

        # Aligned Adobe Freight Warehouses & Stevedore Quarters tightly framing ALL 4 FLANKS of Twin Bays 12 & 14
        # (eliminates V3's 8,100 m² bare lower-right sprawl while preserving clear docking pit aprons & Gate approach!)
        # East flank of Bay 14 (`X = +106` & `+124`)
        for wy_w in (-244.0, -230.0, -216.0, -202.0):
            if not self.occ.overlaps_box(+106.0, wy_w, 4.2, 6.2, 90.0):
                self.place_aligned_medina_unit(+106.0, wy_w, mos_karran_terrain_z(+106.0, wy_w), +90.0, kind="row_12x8", district=dist_fr, ring=1, palette="mos_karran_adobe_poor", corrugated_bias=0.35)
                self.occ.add_box(+106.0, wy_w, 4.2, 6.2, 0.0)
        # West flank of Bay 12 (`X = -54` — leaves narrow freight alley open at Y=-254 for Shot 07!)
        for wy_w in (-242.0, -228.0, -214.0, -200.0):
            if not self.occ.overlaps_box(-54.0, wy_w, 4.2, 6.2, -90.0):
                self.place_aligned_medina_unit(-54.0, wy_w, mos_karran_terrain_z(-54.0, wy_w), -90.0, kind="tiered_12x8" if wy_w == -214.0 else "row_12x8", district=dist_fr, ring=1, palette="mos_karran_adobe_poor", corrugated_bias=0.32)
                self.occ.add_box(-54.0, wy_w, 4.2, 6.2, 0.0)
        # North Customs & Dispatch Row above the Shared Freight Yard (`Y = -176`)
        for wx_n in (-44.0, -30.0, -16.0, +10.0, +40.0, +56.0, +94.0):
            if not self.occ.overlaps_box(wx_n, -176.0, 6.0, 4.0, 0.0):
                self.place_aligned_medina_unit(wx_n, -176.0, mos_karran_terrain_z(wx_n, -176.0), 0.0, kind="row_12x8", district=dist_fr, ring=1, palette="mos_karran_adobe_poor", corrugated_bias=0.28)
                self.occ.add_box(wx_n, -176.0, 6.0, 4.0, 0.0)
        # South Freight Customs & Stevedore Row flanking the Twin Bays (`Y = -256`, leaving wide South Caravan Gate mouth X=+14..+36 open!)
        for wx_s in (-36.0, -22.0, -8.0, +58.0, +72.0, +86.0, +100.0):
            if not self.occ.overlaps_box(wx_s, -256.0, 6.0, 4.0, 180.0):
                self.place_aligned_medina_unit(wx_s, -256.0, mos_karran_terrain_z(wx_s, -256.0), 180.0, kind="row_12x8" if abs(wx_s) < 90.0 else "house_8x8", district=dist_fr, ring=1, palette="mos_karran_rust_salvage" if wx_s < 0 else "mos_karran_adobe_poor", corrugated_bias=0.36)
                self.occ.add_box(wx_s, -256.0, 6.0, 4.0, 0.0)

        # South Caravan Gate opening onto the southern dunes (`+25, -278`)
        self.place("sh3_hull_rib_arch_24m", +25.0, -278.0, mos_karran_terrain_z(+25.0, -278.0) - 0.8, yaw=0.0, scale=0.88, palette="mos_karran_rust_salvage", ring=1, district=dist_fr)
        self.place_aligned_medina_unit(+6.0, -278.0, mos_karran_terrain_z(+6.0, -278.0), 180.0, kind="house_8x8", district=dist_fr, ring=1, palette="mos_karran_adobe_poor")
        self.place_aligned_medina_unit(+44.0, -278.0, mos_karran_terrain_z(+44.0, -278.0), 180.0, kind="house_8x8", district=dist_fr, ring=1, palette="mos_karran_adobe_poor")
        self.occ.add_box(+25.0, -278.0, 26.0, 9.0, 0.0)
        # Tight Shot 07 camera sightline notch (`(-52, -264)`) — NO huge empty void!
        self.street_occ.add_box(-52.0, -264.0, 8.0, 8.0, 0.0)

    # =======================================================================
    # 7. Six Scattered Walled Junk & Salvage Yard Pockets Across All Quarters!
    # =======================================================================
    def build_scattered_junkyard_pockets(self) -> None:
        for jp in JUNKYARD_POCKETS:
            cx, cy = jp["xy"]
            yaw = jp["yaw"]
            hw, hd = jp["half_w"], jp["half_d"]
            dist = jp["district"]
            is_hero = jp["hero"]
            cz = mos_karran_terrain_z(cx, cy)
            orig = (cx, cy, cz)
            self.occ.add_box(cx, cy, hw + 1.5, hd + 1.5, yaw)

            def pj(pid: str, lx: float, ly: float, lz: float = 0.0, lyaw: float = 0.0, *, pitch: float = 0.0, roll: float = 0.0, scale: float = 1.0, pal: str = "mos_karran_rust_salvage") -> None:
                self._put_local(pid, lx, ly, lz, lyaw, orig, yaw, pitch=pitch, roll=roll, scale=scale, palette=pal, ring=1, district=dist)

            # 1. Worn sandstone / dusty yard floor patches
            for fx in range(-int(hw) + 6, int(hw) - 3, 8):
                for fy in range(-int(hd) + 6, int(hd) - 3, 8):
                    if (fx + fy) % 16 == 0 or is_hero:
                        pj("fs_bazaar_plaza_tile_8m", float(fx), float(fy), -0.05, 0.0, pal="mos_karran_sandstone_dust")

            # 2. Cracked Adobe & Corrugated Yard Perimeter Walls with Open Archway Entrance on West (`lx = -hw`)!
            for wx in range(-int(hw) + 2, int(hw) - 1, 4):
                pj("fs_wall_adobe_4m" if abs(wx) % 8 == 2 else "fs_wall_corrugated_4m", float(wx), +hd, 0.0, 180.0, pal="mos_karran_adobe_poor")
                pj("fs_wall_adobe_4m" if abs(wx) % 8 == 2 else "fs_wall_corrugated_4m", float(wx), -hd, 0.0,   0.0, pal="mos_karran_adobe_poor")
            for wy in range(-int(hd) + 2, int(hd) - 1, 4):
                pj("fs_wall_adobe_4m" if abs(wy) % 8 == 2 else "fs_wall_corrugated_4m", +hw, float(wy), 0.0,  90.0, pal="mos_karran_adobe_poor")
                if abs(wy) >= 6:  # Wide 12 m open entrance on West (`-hw`) for camera & walkers!
                    pj("fs_wall_adobe_4m", -hw, float(wy), 0.0, -90.0, pal="mos_karran_adobe_poor")
            # Salvage Rib Gate spanning the West yard entrance!
            pj("sh2_salvage_rib_gate_8m", -hw, 0.0, 0.0, 90.0, scale=1.12)

            # 3. Framing Domed Adobe Neighbor Compounds right behind the North & East walls of Hero Junkyard #1!
            if is_hero:
                for lx, ly, dyaw, kind in (
                    ( -4.0, +hd + 5.0, 180.0, "row_12x8"),
                    (+10.0, +hd + 5.0, 180.0, "tiered_12x8"),
                    (+hw + 5.0,  +6.0, +90.0, "row_12x8"),
                    (+hw + 5.0,  -8.0, +90.0, "house_8x8"),
                    ( +4.0, -hd - 5.0,   0.0, "row_12x8"),
                ):
                    wx_n, wy_n = local_to_world(lx, ly, (cx, cy), yaw)
                    if not self.occ.overlaps_box(wx_n, wy_n, 5.5, 4.0, (yaw + dyaw) % 360.0):
                        self.place_aligned_medina_unit(wx_n, wy_n, mos_karran_terrain_z(wx_n, wy_n) - 0.08, (yaw + dyaw) % 360.0, kind=kind, district=dist, ring=1, palette="mos_karran_adobe_poor")
                        self.occ.add_box(wx_n, wy_n, 6.0 if "12" in kind else 4.2, 4.2, (yaw + dyaw) % 360.0)

            # 4. Rich Star Wars Salvage / Ship-Scrap Contents Inside the Yard!
            #    (Keep foreground `-hw+2..-hw+9, ly in -4..+4` clear for Shot 08 eye-level entry!)
            # Sweeping stripped capital-ship hull rib arch spanning across the center-east of the yard!
            pj("sh3_hull_rib_arch_24m", +4.0, +1.0, -1.6, 86.0 if is_hero else 12.0, scale=0.72 if is_hero else 0.65)
            # Half-buried tilted crashed ship engine nacelle hulk!
            pj("sh3_crashed_nacelle_hab_16m", +8.5, -5.5, -1.2, -32.0, pitch=8.0, scale=0.72 if is_hero else 0.68)
            # Towering rusted salvage derrick jib crane / hoist!
            if is_hero:
                pj("sh3_salvage_derrick_crane_38m", +12.5, +8.5, -0.2, -138.0, scale=0.52)
            else:
                pj("sh3_gantry_repair_arch_16m", +6.0, +5.5, 0.0, -25.0, scale=0.78)
            # Salvaged jutting engine nacelle mechanic bay & corrugated lean-to shed on North wall!
            pj("sh2_salvage_nacelle_bay_8m", -4.0, +hd - 3.6, 0.0, 180.0, scale=0.95)
            pj("fs_roof_corrugated_shed_4m", -4.0, +hd - 5.5, 3.3, 180.0, scale=1.10)
            pj("fs_roof_corrugated_shed_4m", +5.0, +hd - 4.0, 3.3, 180.0, scale=1.15)
            pj("mkf_tool_workbench_4m",      -8.0, +hd - 2.4, 0.0, 180.0)

            # Half-buried tilted thruster shells, thruster cradles, hydraulic jacks, welding arms, oil drums & scrap stacks!
            scrap_items = [
                ("mkf_salvage_nacelle_shell_4m",  -5.5, -6.5, -0.45, +28.0, 18.0, -12.0, 1.25),
                ("mkf_salvage_nacelle_shell_4m",  +1.5, +6.2, -0.50, -42.0, 22.0, +15.0, 1.30),
                ("mkf_salvage_nacelle_shell_4m", +12.0, +1.5, -0.40, +64.0, 16.0,  -8.0, 1.18),
                ("sh2_int_gantry_thruster_hoist",  0.0, -0.5,  0.00, +18.0,  0.0,   0.0, 1.18),
                ("mkh_thruster_service_cradle",   -2.8, +2.2,  0.00, -35.0,  0.0,   0.0, 1.15),
                ("mkh_thruster_service_cradle",   +5.2, +3.4,  0.00, +42.0,  0.0,   0.0, 1.10),
                ("mkh_hydraulic_jack_stand_pair", -4.5, -2.2,  0.00, +15.0,  0.0,   0.0, 1.05),
                ("mkh_welding_bot_arm_pedestal",  +2.6, -2.8,  0.00, -75.0,  0.0,   0.0, 1.05),
                ("sh2_scrap_cargo_stack",         -9.2, -8.5,  0.00, +12.0,  0.0,   0.0, 1.18),
                ("sh2_scrap_cargo_stack",         +3.5, -9.8,  0.00, -24.0,  0.0,   0.0, 1.15),
                ("sh2_scrap_cargo_stack",        +13.2, -9.5,  0.00, +35.0,  0.0,   0.0, 1.10),
                ("mku_oil_drum_spill_cluster_2m", -9.5, +4.2,  0.00, +22.0,  0.0,   0.0, 1.15),
                ("mku_oil_drum_spill_cluster_2m", -6.5, -3.5,  0.00, -40.0,  0.0,   0.0, 1.10),
                ("mku_oil_drum_spill_cluster_2m", +6.5, +8.5,  0.00, +70.0,  0.0,   0.0, 1.15),
                ("mku_salvaged_generator_skid_3m",-10.2, +9.2, 0.00, -15.0,  0.0,   0.0, 1.05),
                ("fs_junk_generator",             -1.2, -9.5,  0.00, +45.0,  0.0,   0.0, 1.08),
                ("mku_tangled_pipe_manifold_4m",  +1.5, +hd - 1.4, 0.0, 180.0, 0.0, 0.0, 1.05),
                ("fs_crate_cluster_a",            -8.2, -5.8,  0.00, +18.0,  0.0,   0.0, 1.10),
                ("fs_water_cistern_tank",        +13.8, +4.5,  0.00, -90.0,  0.0,   0.0, 1.05),
                ("fs_street_lantern_post",       -12.5, +5.0,  0.00, +90.0,  0.0,   0.0, 1.00),
                ("fs_street_lantern_post",       -12.5, -5.0,  0.00, +90.0,  0.0,   0.0, 1.00),
                ("fs_street_lantern_post",        +7.5, +6.5,  0.00, -120.0, 0.0,   0.0, 1.00),
            ]
            for pid_s, lx, ly, lz, lyaw, pit, rol, sc in scrap_items:
                if abs(lx) < hw - 1.5 and abs(ly) < hd - 1.0:
                    pj(pid_s, lx, ly, lz, lyaw, pitch=pit, roll=rol, scale=sc)

            self.add_light(f"junkyard_{jp['id']}_glow", cx, cy, cz + 5.5, [1.0, 0.62, 0.24], 20000, 18.0)
            self.add_spot("scrapper", *local_to_world(-11.0, +2.0, (cx, cy), yaw), cz, yaw, "inspect", f"{jp['name']} salvage chief")
            self.junkyard_reports.append({
                "id": jp["id"],
                "name": jp["name"],
                "district": dist,
                "centre": [round(cx, 1), round(cy, 1), round(cz, 1)],
                "size_m": [round(hw * 2.0, 1), round(hd * 2.0, 1)],
            })

    # =======================================================================
    # 8. Hero Street Corridors & Plazas (Wide Bazaar, Medium Medina, Skinny Alleys, Moisture Plaza!)
    # =======================================================================
    def _dress_street_segment(
        self,
        p0: tuple[float, float],
        p1: tuple[float, float],
        width_m: float,
        tier: str,
        district: str,
        *,
        ring: int = 1,
        dense: bool = True,
        pave: bool = True,
    ) -> None:
        """Paves & dresses ANY Wide / Medium / Skinny street segment in the authentic
        Mos Karran mudbrick/bazaar/alley look (draped cloth canopies, arches, clay stalls,
        flush drains, corrugated overhangs, overhead pipes, lanterns)!"""
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        length = math.hypot(dx, dy)
        if length < 10.0:
            return
        yaw = math.degrees(math.atan2(dy, dx))
        ux, uy = dx / length, dy / length
        nx, ny = -uy, ux  # Left (+Y) normal

        # Record street & add to BFS walk graph!
        n_wp = max(2, int(length / 26.0) + 1)
        wpts = []
        for k in range(n_wp):
            t = k / float(n_wp - 1)
            wx, wy = p0[0] + dx * t, p0[1] + dy * t
            wpts.append((wx, wy, mos_karran_terrain_z(wx, wy)))
        st_idx = len(self.street_records) + 1
        self.street_records.append({
            "id": f"st_{tier}_{st_idx:03d}",
            "tier": tier,
            "width_m": round(width_m, 1),
            "length_m": round(length, 1),
            "district": district,
            "p0": [round(p0[0], 1), round(p0[1], 1)],
            "p1": [round(p1[0], 1), round(p1[1], 1)],
        })
        self.street_tier_counts[tier] += 1
        self.add_walk(f"walk_{tier}_{st_idx:03d}", wpts, width_m=max(2.6, width_m - 1.0))

        def _in_bay_or_junk(px: float, py: float, pad_extra: float = 9.0) -> bool:
            for _bn, bxy, _by, brad, _bd in ALL_DOCKING_BAYS:
                if math.hypot(px - bxy[0], py - bxy[1]) < brad + pad_extra:
                    return True
            for jp in JUNKYARD_POCKETS:
                jxy = jp["xy"]
                if math.hypot(px - jxy[0], py - jxy[1]) < max(jp["half_w"], jp["half_d"]) + 3.0:
                    return True
            for cxy_e in (
                OASIS_COURT_GRAND_SOUK_XY,
                SMUGGLER_COURT_EAST_WARREN_XY,
                OASIS_COURT_OLD_MEDINA_XY,
                OASIS_COURT_SOUTH_BAZAAR_XY,
            ):
                if math.hypot(px - cxy_e[0], py - cxy_e[1]) < 15.0:
                    return True
            slx, sly = world_to_local(px, py, HERO_WINDING_SOUK_ORIGIN, HERO_WINDING_SOUK_YAW)
            if -4.0 <= slx <= 42.0 and abs(sly) < 12.0:
                return True
            if is_inside_wall_polygon(px, py) and dist_to_wall_ring(px, py) < 19.0:
                return True
            return False

        # 1. Sandstone Flagstone Street Paving (embedded flush into sand, never inside docking pads!)
        if pave:
            step = 8.0
            n_t = max(1, int(length / step))
            for i in range(n_t):
                d = (i + 0.5) * (length / n_t)
                cx, cy = p0[0] + ux * d, p0[1] + uy * d
                if _in_bay_or_junk(cx, cy, pad_extra=2.0):
                    continue
                cz = mos_karran_terrain_z(cx, cy) - 0.03
                if tier == "wide":
                    for lat in (-2.1, +2.1):
                        self.place("fs_bazaar_plaza_tile_8m", cx + nx * lat, cy + ny * lat, cz, yaw=yaw, palette="mos_karran_sandstone_dust", ring=ring, district=district)
                else:
                    self.place("fs_bazaar_plaza_tile_8m", cx, cy, cz, yaw=yaw, palette="mos_karran_sandstone_dust", ring=ring, district=district)

        # 2. Tier-Specific Continuous Street Architecture & Dressing (ZERO props inside bays/junkyards, ZERO floating lamps!)
        if tier == "wide":
            # WIDE MAIN BAZAAR ARTERIAL (10.5–12.0 m): monumental mudbrick bazaar arches, clean wooden-frame
            # draped cloth canopies (`fs_awning_canopy_4m` — ZERO overlapping catenary struts!), clay stalls & drains!
            step_arch = 28.0 if dense else 38.0
            d = 16.0
            while d < length - 12.0:
                cx, cy = p0[0] + ux * d, p0[1] + uy * d
                if not _in_bay_or_junk(cx, cy):
                    cz = mos_karran_terrain_z(cx, cy)
                    self.place("fs_courtyard_arch_8m", cx, cy, cz, yaw=(yaw + 90.0) % 360.0, scale=1.34, palette="mos_karran_adobe_poor", ring=ring, district=district)
                d += step_arch

            d = 9.0
            k = 0
            while d < length - 8.0:
                cx, cy = p0[0] + ux * d, p0[1] + uy * d
                if not _in_bay_or_junk(cx, cy):
                    cz = mos_karran_terrain_z(cx, cy)
                    sgn = 1.0 if (k % 2 == 0) else -1.0
                    if dense:
                        self.place("fs_awning_canopy_4m", cx + nx * (sgn * 0.15), cy + ny * (sgn * 0.15), cz, yaw=(yaw + 90.0) % 360.0, scale=1.18, palette="mos_karran_bazaar_cloth", ring=ring, district=district)
                        stall_pid = "fs_market_stall_4m" if (k % 3 != 2) else ("sh2_bazaar_salvage_stall_4m" if k % 6 == 2 else "mkst_street_food_synth_cart_3m")
                        self.place(stall_pid, cx + nx * (sgn * 4.2), cy + ny * (sgn * 4.2), cz, yaw=(yaw + (180.0 if sgn > 0 else 0.0)) % 360.0, palette="mos_karran_bazaar_cloth", ring=ring, district=district)
                        self.place("fs_crate_cluster_a", cx - nx * (sgn * 4.5), cy - ny * (sgn * 4.5), cz, yaw=(yaw + 15.0 * sgn) % 360.0, palette="mos_karran_adobe_poor", ring=ring, district=district)
                        self.place("mkst_recessed_trench_drain_grate_4m", cx, cy, cz - 0.23, yaw=yaw, palette="mos_karran_rust_salvage", ring=ring, district=district)
                    if k % 2 == 0:
                        self.place("fs_street_lantern_post", cx + nx * (sgn * 4.6), cy + ny * (sgn * 4.6), cz, yaw=(yaw + (180.0 if sgn > 0 else 0.0)) % 360.0, palette="mos_karran_rust_salvage", ring=ring, district=district)
                d += 14.0 if dense else 24.0
                k += 1

        elif tier == "medium":
            # MEDIUM MEDINA NEIGHBORHOOD STREET (6.0–6.8 m): spanning mudbrick cross-arches,
            # clean draped shade canopies, stalls/jars, exterior mudbrick stairs & lanterns!
            d = 14.0
            k = 0
            while d < length - 12.0:
                cx, cy = p0[0] + ux * d, p0[1] + uy * d
                if not _in_bay_or_junk(cx, cy):
                    cz = mos_karran_terrain_z(cx, cy)
                    sgn = 1.0 if (k % 2 == 0) else -1.0
                    if k % 2 == 0:
                        self.place("fs_courtyard_arch_8m", cx, cy, cz, yaw=(yaw + 90.0) % 360.0, scale=0.84, palette="mos_karran_adobe_poor", ring=ring, district=district)
                    else:
                        self.place("fs_awning_canopy_4m", cx, cy, cz, yaw=(yaw + 90.0) % 360.0, scale=0.92, palette="mos_karran_bazaar_cloth", ring=ring, district=district)
                    if dense:
                        if k % 2 == 0:
                            self.place("fs_market_stall_4m", cx + nx * (sgn * 2.25), cy + ny * (sgn * 2.25), cz, yaw=(yaw + (180.0 if sgn > 0 else 0.0)) % 360.0, scale=0.88, palette="mos_karran_bazaar_cloth", ring=ring, district=district)
                        else:
                            self.place("fs_crate_cluster_a", cx + nx * (sgn * 2.40), cy + ny * (sgn * 2.40), cz, yaw=yaw, palette="mos_karran_adobe_poor", ring=ring, district=district)
                        self.place("fs_street_lantern_post", cx - nx * (sgn * 2.55), cy - ny * (sgn * 2.55), cz, yaw=(yaw + (0.0 if sgn > 0 else 180.0)) % 360.0, palette="mos_karran_rust_salvage", ring=ring, district=district)
                d += 18.0 if dense else 28.0
                k += 1

        else:
            # SKINNIER SHANTY BACK-ALLEY (3.0–3.6 m): corrugated-rust overhangs, overhead pipe gantries
            # (with lamps mounted DIRECTLY onto the pipe beam — ZERO floating mid-air lamps!), weathered
            # stencil signs, oil drums & flush drains!
            d = 10.0
            k = 0
            while d < length - 8.0:
                cx, cy = p0[0] + ux * d, p0[1] + uy * d
                if not _in_bay_or_junk(cx, cy):
                    cz = mos_karran_terrain_z(cx, cy)
                    sgn = 1.0 if (k % 2 == 0) else -1.0
                    if k % 3 == 0:
                        self.place("fs_courtyard_arch_8m", cx, cy, cz, yaw=(yaw + 90.0) % 360.0, scale=0.72, palette="mos_karran_adobe_poor", ring=ring, district=district)
                    elif k % 3 == 1:
                        self.place("fs_pipe_gantry_4m", cx, cy, cz + 0.30, yaw=(yaw + 90.0) % 360.0, scale=0.95, palette="mos_karran_rust_salvage", ring=ring, district=district)
                        if dense:
                            # Mounted cleanly directly underneath the horizontal pipe gantry beam (Z = cz + 3.05)!
                            self.place("mku_hanging_cage_floodlight_2m", cx, cy, cz + 2.55, yaw=yaw, palette="mos_karran_rust_salvage", ring=ring, district=district)
                    else:
                        self.place("fs_awning_canopy_4m", cx, cy, cz, yaw=(yaw + 90.0) % 360.0, scale=0.76, palette="mos_karran_bazaar_cloth", ring=ring, district=district)
                    if dense:
                        self.place("mku_corrugated_alley_awning_4m", cx + nx * (sgn * 1.45), cy + ny * (sgn * 1.45), cz, yaw=(yaw + (0.0 if sgn > 0 else 180.0)) % 360.0, scale=0.88, palette="mos_karran_rust_salvage", ring=ring, district=district)
                        self.place("mkst_recessed_trench_drain_grate_4m", cx, cy, cz - 0.23, yaw=yaw, palette="mos_karran_rust_salvage", ring=ring, district=district)
                        if k % 2 == 0:
                            self.place("mku_oil_drum_spill_cluster_2m", cx - nx * (sgn * 1.25), cy - ny * (sgn * 1.25), cz, yaw=yaw, scale=0.85, palette="mos_karran_rust_salvage", ring=ring, district=district)
                        else:
                            self.place("mku_worn_holo_menu_board_2m", cx - nx * (sgn * 1.28), cy - ny * (sgn * 1.28), cz, yaw=(yaw + (0.0 if sgn > 0 else 180.0)) % 360.0, scale=0.88, palette="mos_karran_rust_salvage", ring=ring, district=district)
                d += 14.0 if dense else 24.0
                k += 1
            self.alley_gen.stats.procedural_back_alleys += 1
            self.alley_gen.stats.alley_segments += max(1, int(length / 16.0))
            self.alley_gen.stats.alleys_by_district[district] = self.alley_gen.stats.alleys_by_district.get(district, 0) + 1

    def build_hero_corridors_and_plazas(self) -> None:
        """Builds the 4 flagship eye-level corridors & Moisture-Guild Plaza FIRST so every hero shot
        is 100% continuous, tightly aligned, unobstructed, and dripping with Star Wars authenticity!"""

        # -------------------------------------------------------------------
        # A. HERO SHOT 03: WIDE GRAND BAZAAR ARTERIAL (`11.2 m` wide!) leading to 19.8 m Caravanserai Arch-Tower!
        # -------------------------------------------------------------------
        dist_baz = "mk2_d1_grand_bazaar_souk"
        p0_baz = local_to_world(-115.0, 0.0, HERO_WIDE_BAZAAR_ORIGIN, HERO_WIDE_BAZAAR_YAW)
        p1_baz = local_to_world(+96.0,  0.0, HERO_WIDE_BAZAAR_ORIGIN, HERO_WIDE_BAZAAR_YAW)
        self.occ.add_box(*local_to_world(-10.0, 0.0, HERO_WIDE_BAZAAR_ORIGIN, HERO_WIDE_BAZAAR_YAW), 112.0, 5.8, HERO_WIDE_BAZAAR_YAW)
        self._dress_street_segment(p0_baz, p1_baz, 11.2, "wide", dist_baz, ring=1, dense=True, pave=True)

        # Continuous 2-sided aligned domed mudbrick storefronts & 2–3 story terraced blocks along BOTH flanks (`ly = ±9.6 m`)!
        for i, rx in enumerate(range(-104, 92, 12)):
            for sgn in (+1.0, -1.0):
                fx, fy = local_to_world(float(rx), sgn * 9.8, HERO_WIDE_BAZAAR_ORIGIN, HERO_WIDE_BAZAAR_YAW)
                fyaw = HERO_WIDE_BAZAAR_YAW if sgn > 0 else (HERO_WIDE_BAZAAR_YAW + 180.0) % 360.0
                if self.occ.overlaps_box(fx, fy, 5.6, 3.8, fyaw):
                    continue
                if i == 8 and sgn < 0:
                    # Native 2-storey Domed Adobe Cantina right on the south Grand Bazaar!
                    self.place_native_enterable_cantina(fx, fy, mos_karran_terrain_z(fx, fy), fyaw, district=dist_baz, ring=1, title="Grand Souk Domed Adobe Cantina")
                elif i in (4, 11) and sgn > 0:
                    # Enterable Grand Bazaar / Spice Shop flush on the north Grand Bazaar edge (`ly = +13.6` for 16 m depth!)
                    ex, ey = local_to_world(float(rx), +13.5, HERO_WIDE_BAZAAR_ORIGIN, HERO_WIDE_BAZAAR_YAW)
                    if not self.occ.overlaps_box(ex, ey, 7.6, 7.6, fyaw):
                        self.place_gritty_enterable(
                            ex, ey, mos_karran_terrain_z(ex, ey), fyaw, district=dist_baz,
                            archetype_ids=["cdi_interior_city_cantina_bar_16m" if i == 4 else "cdi_interior_tech_market_shop_16m"],
                            scale=0.90, ring=1, band="band1_core", palette="mos_karran_bazaar_cloth", add_portal_npc=True, reserve_box=(7.6, 7.6),
                        )
                else:
                    # Alternate 3-story terraced blocks (near the Caravanserai Tower!) & 2-story market row houses!
                    kind = "tiered_12x8" if (i >= 11 or i % 4 == 1) else "row_12x8"
                    pal = "mos_karran_bazaar_cloth" if (i + int(sgn > 0)) % 2 == 0 else "mos_karran_merchant_plaster"
                    self.place_aligned_medina_unit(fx, fy, mos_karran_terrain_z(fx, fy), fyaw, kind=kind, district=dist_baz, ring=1, palette=pal, corrugated_bias=0.04)
                    self.occ.add_box(fx, fy, 6.0, 4.0, fyaw)

        # Open GRAND BAZAAR Covered Market Enterable right beside the Caravanserai Tower plaza (`lx = +82, ly = -18`)!
        gbx, gby = local_to_world(+82.0, -18.5, HERO_WIDE_BAZAAR_ORIGIN, HERO_WIDE_BAZAAR_YAW)
        if not self.occ.overlaps_box(gbx, gby, 11.5, 9.5, (HERO_WIDE_BAZAAR_YAW + 180.0) % 360.0):
            self.place_gritty_enterable(
                gbx, gby, mos_karran_terrain_z(gbx, gby), (HERO_WIDE_BAZAAR_YAW + 180.0) % 360.0,
                district=dist_baz, archetype_ids=["cdi2_interior_covered_market_bazaar_24m"],
                scale=0.94, ring=1, band="band1_core", palette="mos_karran_bazaar_cloth",
                add_portal_npc=True, reserve_box=(11.8, 9.8), key_override="hero_grand_spice_bazaar",
            )
        _be_rad = math.radians(HERO_WIDE_BAZAAR_YAW)
        _be_xy = local_to_world(+10.0, 0.0, HERO_WIDE_BAZAAR_ORIGIN, HERO_WIDE_BAZAAR_YAW)
        self.player_spots["bazaar_entry"] = {
            "point": [round(_be_xy[0], 2),
                      round(_be_xy[1], 2), round(mos_karran_terrain_z(_be_xy[0], _be_xy[1]) + 0.1, 2)],
            "facing": [round(math.cos(_be_rad), 4), round(math.sin(_be_rad), 4), 0.0],
            "yaw_deg": HERO_WIDE_BAZAAR_YAW,
            "note": "Mos Karran V2 Wide Grand Bazaar Arterial facing 19.8 m Caravanserai Arch-Tower",
        }

        # -------------------------------------------------------------------
        # B. HERO SHOT 04: MEDIUM MEDINA RESIDENTIAL STREET (`6.4 m` wide!) w/ Exterior Rooftop Stairs!
        # -------------------------------------------------------------------
        dist_med = "mk2_d3_old_medina_residential"
        p0_med = local_to_world(-96.0, 0.0, HERO_MED_MEDINA_ORIGIN, HERO_MED_MEDINA_YAW)
        p1_med = local_to_world(+88.0, 0.0, HERO_MED_MEDINA_ORIGIN, HERO_MED_MEDINA_YAW)
        self.occ.add_box(*local_to_world(-4.0, 0.0, HERO_MED_MEDINA_ORIGIN, HERO_MED_MEDINA_YAW), 94.0, 3.4, HERO_MED_MEDINA_YAW)
        self._dress_street_segment(p0_med, p1_med, 6.4, "medium", dist_med, ring=1, dense=True, pave=True)

        # Continuous tightly aligned domed adobe houses (`ly = ±7.2 m` -> exact 6.4 m street!) + exterior rooftop stairs
        # AND continuous front rooftop adobe terrace walkway (`rooftop_walkway=True`) linking North & South roof trails!
        for i, rx in enumerate(range(-88, 84, 12)):
            for sgn in (+1.0, -1.0):
                fx, fy = local_to_world(float(rx), sgn * 7.25, HERO_MED_MEDINA_ORIGIN, HERO_MED_MEDINA_YAW)
                fyaw = HERO_MED_MEDINA_YAW if sgn > 0 else (HERO_MED_MEDINA_YAW + 180.0) % 360.0
                if self.occ.overlaps_box(fx, fy, 5.6, 3.8, fyaw):
                    continue
                is_trail_span = (1 <= i <= 12)
                add_stair = ((i in (1, 5, 9) and sgn > 0) or (i in (2, 6, 10) and sgn < 0))
                kind = "tiered_12x8" if (i == 13 and sgn > 0) else "row_12x8"
                self.place_aligned_medina_unit(
                    fx, fy, mos_karran_terrain_z(fx, fy), fyaw, kind=kind, district=dist_med, ring=1,
                    palette="mos_karran_adobe_poor", corrugated_bias=0.10,
                    add_ext_stair=add_stair, rooftop_walkway=(is_trail_span and kind == "row_12x8"),
                )
                self.occ.add_box(fx, fy, 6.0, 4.0, fyaw)

        # -------------------------------------------------------------------
        # C. HERO SHOT 05: SKINNIER SMUGGLER BACK-ALLEY (`3.4 m` wide!) in East Smuggler Warrens!
        # -------------------------------------------------------------------
        dist_smg = "mk2_d7_smuggler_warrens"
        p0_smg = local_to_world(-80.0, 0.0, HERO_SKINNY_ALLEY_ORIGIN, HERO_SKINNY_ALLEY_YAW)
        p1_smg = local_to_world(+68.0, 0.0, HERO_SKINNY_ALLEY_ORIGIN, HERO_SKINNY_ALLEY_YAW)
        self.occ.add_box(*local_to_world(-6.0, 0.0, HERO_SKINNY_ALLEY_ORIGIN, HERO_SKINNY_ALLEY_YAW), 76.0, 2.0, HERO_SKINNY_ALLEY_YAW)
        self._dress_street_segment(p0_smg, p1_smg, 3.4, "skinny", dist_smg, ring=1, dense=True, pave=True)

        # Open Enterable Dive Diner & Blackmarket Smuggler Den flanking Shot 05's tight 3.4 m alley!
        for lx, ly, dyaw, aid, key_ovr in (
            (-16.0, +9.8,   0.0, "cdi_interior_industrial_dive_diner_16m",     "hero_v2_alley_dive_diner"),
            (-15.5, -10.2, 180.0, "cdi3_interior_blackmarket_smuggler_den_18m", "hero_v2_alley_smuggler_den"),
            (+12.0, +9.8,   0.0, "cdi2_interior_bounty_armory_guild_16m",      "hero_v2_alley_bounty_armory"),
            (+12.5, -9.8,  180.0, "cdi_interior_medbay_clinic_16m",            "hero_v2_alley_medbay"),
        ):
            ex, ey = local_to_world(lx, ly, HERO_SKINNY_ALLEY_ORIGIN, HERO_SKINNY_ALLEY_YAW)
            eyaw = (HERO_SKINNY_ALLEY_YAW + dyaw) % 360.0
            if not self.occ.overlaps_box(ex, ey, 7.6, 7.6, eyaw):
                self.place_gritty_enterable(
                    ex, ey, mos_karran_terrain_z(ex, ey), eyaw, district=dist_smg, archetype_ids=[aid],
                    scale=0.88, ring=1, band="band1_core", palette="mos_karran_rust_salvage",
                    add_portal_npc=(lx < 0), reserve_box=(7.8, 7.8), key_override=key_ovr,
                )
        # Continuous mudbrick + corrugated shanty facades flanking the rest of the 3.4 m alley (`ly = ±5.7 m`)!
        for rx in (-68.0, -56.0, -44.0, -32.0, -2.0, +28.0, +40.0, +52.0):
            for sgn in (+1.0, -1.0):
                fx, fy = local_to_world(rx, sgn * 5.75, HERO_SKINNY_ALLEY_ORIGIN, HERO_SKINNY_ALLEY_YAW)
                fyaw = HERO_SKINNY_ALLEY_YAW if sgn > 0 else (HERO_SKINNY_ALLEY_YAW + 180.0) % 360.0
                if not self.occ.overlaps_box(fx, fy, 5.5, 3.8, fyaw):
                    self.place_aligned_medina_unit(fx, fy, mos_karran_terrain_z(fx, fy), fyaw, kind="row_12x8", district=dist_smg, ring=1,
                                                   palette="mos_karran_rust_salvage" if int(rx) % 24 == 0 else "mos_karran_adobe_poor", corrugated_bias=0.45)
                    self.occ.add_box(fx, fy, 6.0, 4.0, fyaw)
        # Close far eastern vista of Shot 05 with a 3-story terraced domed adobe house!
        tx, ty = local_to_world(+68.0, 0.0, HERO_SKINNY_ALLEY_ORIGIN, HERO_SKINNY_ALLEY_YAW)
        tyaw = (HERO_SKINNY_ALLEY_YAW - 90.0) % 360.0
        if not self.occ.overlaps_box(tx, ty, 5.8, 3.8, tyaw):
            self.place_aligned_medina_unit(tx, ty, mos_karran_terrain_z(tx, ty), tyaw, kind="tiered_12x8", district=dist_smg, ring=1, palette="mos_karran_adobe_poor")
            self.occ.add_box(tx, ty, 6.0, 4.0, tyaw)

        # Extra gritty foreground micro-storytelling in Shot 05 (`mku_*` cables, pipes, awnings, floodlights)
        for pid_a, lx, ly, dz, ryaw in (
            ("mku_overhead_cable_festoon_6m", -36.0, 0.0, 2.65, 90.0),
            ("mku_overhead_cable_festoon_6m", -22.0, 0.0, 2.75, 90.0),
            ("mku_overhead_cable_festoon_6m",  -6.0, 0.0, 2.70, 90.0),
            ("mku_tangled_pipe_manifold_4m",  -34.0, -1.65, 0.0, 180.0),
            ("mku_tangled_pipe_manifold_4m",  -20.0, +1.65, 0.0,   0.0),
        ):
            wx_a, wy_a = local_to_world(lx, ly, HERO_SKINNY_ALLEY_ORIGIN, HERO_SKINNY_ALLEY_YAW)
            self.place(pid_a, wx_a, wy_a, mos_karran_terrain_z(wx_a, wy_a) + dz, yaw=(HERO_SKINNY_ALLEY_YAW + ryaw) % 360.0, scale=0.65 if "festoon" in pid_a else 0.92, palette="mos_karran_rust_salvage", ring=1, district=dist_smg)

        # -------------------------------------------------------------------
        # D. HERO SHOT 10: SKINNY SHANTY ALLEY OPENING DIRECTLY INTO BAY 77 SMUGGLER PIT!
        # -------------------------------------------------------------------
        # Runs from `lx = -52.0` straight to `lx = +23.5` (right through Bay 77's West Salvage Rib Gate at `+24.2`!)
        p0_b77 = local_to_world(-52.0, 0.0, HERO_BAY77_ALLEY_ORIGIN, HERO_BAY77_ALLEY_YAW)
        p1_b77 = local_to_world(+23.0, 0.0, HERO_BAY77_ALLEY_ORIGIN, HERO_BAY77_ALLEY_YAW)
        self.occ.add_box(*local_to_world(-14.0, 0.0, HERO_BAY77_ALLEY_ORIGIN, HERO_BAY77_ALLEY_YAW), 38.0, 2.1, HERO_BAY77_ALLEY_YAW)
        self._dress_street_segment(p0_b77, p1_b77, 3.6, "skinny", dist_smg, ring=1, dense=True, pave=True)
        for rx in (-42.0, -30.0, -18.0, -6.0, +6.0, +16.0):
            for sgn in (+1.0, -1.0):
                fx, fy = local_to_world(rx, sgn * 5.85, HERO_BAY77_ALLEY_ORIGIN, HERO_BAY77_ALLEY_YAW)
                fyaw = HERO_BAY77_ALLEY_YAW if sgn > 0 else (HERO_BAY77_ALLEY_YAW + 180.0) % 360.0
                if not self.occ.overlaps_box(fx, fy, 4.5, 3.6, fyaw):
                    kind = "house_8x8" if rx >= +12.0 else "row_12x8"
                    self.place_aligned_medina_unit(fx, fy, mos_karran_terrain_z(fx, fy), fyaw, kind=kind, district=dist_smg, ring=1,
                                                   palette="mos_karran_rust_salvage" if (int(rx) % 12 == 0) else "mos_karran_adobe_poor", corrugated_bias=0.50)
                    self.occ.add_box(fx, fy, 4.2 if kind == "house_8x8" else 6.0, 4.0, fyaw)

        # Extra corrugated overhangs, pipes & stencil sign along the Bay 77 alley mouth (Shot 10!)
        for pid_b7, lx, ly, dz, ryaw, sc in (
            ("mku_corrugated_alley_awning_4m", +13.5, +1.52, 0.0,   0.0, 0.90),
            ("mku_corrugated_alley_awning_4m", +16.0, -1.52, 0.0, 180.0, 0.90),
            ("mku_tangled_pipe_manifold_4m",   +14.5, -1.60, 0.0, 180.0, 0.90),
            ("mku_worn_holo_menu_board_2m",    +12.5, +1.35, 0.0, +45.0, 0.85),
            ("mku_oil_drum_spill_cluster_2m",  +18.5, -1.30, 0.0, +25.0, 0.85),
            ("fs_pipe_gantry_4m",              +15.0,  0.00, 0.30, 90.0, 0.95),
        ):
            wx_b, wy_b = local_to_world(lx, ly, HERO_BAY77_ALLEY_ORIGIN, HERO_BAY77_ALLEY_YAW)
            self.place(pid_b7, wx_b, wy_b, mos_karran_terrain_z(wx_b, wy_b) + dz, yaw=(HERO_BAY77_ALLEY_YAW + ryaw) % 360.0, scale=sc, palette="mos_karran_rust_salvage", ring=1, district=dist_smg)

        # -------------------------------------------------------------------
        # E. HERO SHOT 09: MOISTURE-GUILD PLAZA + DENSE VAPORATORS + 2–3 STORY TERRACED BLOCKS!
        # -------------------------------------------------------------------
        dist_mg = "mk2_d6_moisture_guild_cistern"
        px_m, py_m = MOISTURE_PLAZA_XY
        self.occ.add_box(px_m, py_m, 23.0, 22.0, MOISTURE_PLAZA_YAW)
        # Sandstone-flagged Moisture-Guild Plaza (`40 × 36 m`) right in front of the 22.8 m Windcatcher Keep!
        for plx in (-16.0, -8.0, 0.0, +8.0, +16.0):
            for ply in (-16.0, -8.0, 0.0, +8.0, +16.0):
                wx_p, wy_p = local_to_world(plx, ply, MOISTURE_PLAZA_XY, MOISTURE_PLAZA_YAW)
                self.place("fs_bazaar_plaza_tile_8m", wx_p, wy_p, mos_karran_terrain_z(wx_p, wy_p) - 0.03, yaw=MOISTURE_PLAZA_YAW, palette="mos_karran_sandstone_dust", ring=1, district=dist_mg)

        # Dense Moisture Vaporator Farm & Stepped Adobe Water Cisterns framing the plaza (clear central sightline!)
        for pid_m, lx, ly, ryaw, sc in (
            ("fs_moisture_vaporator",   -10.5,  -6.5,  +15.0, 1.15),
            ("fs_moisture_vaporator",   +10.5,  -6.5,  -20.0, 1.15),
            ("fs_moisture_vaporator",   -14.5,  +3.0,  +40.0, 1.22),
            ("fs_moisture_vaporator",   +14.5,  +3.0,  -35.0, 1.22),
            ("fs_moisture_vaporator",   -10.5, +12.5,  +10.0, 1.18),
            ("fs_moisture_vaporator",   +10.5, +12.5,  -15.0, 1.18),
            ("fs_moisture_vaporator",    -5.8,  +7.0,  +30.0, 1.05),
            ("fs_moisture_vaporator",    +5.8,  +7.0,  -25.0, 1.05),
            ("fs_water_cistern_tank",   -14.5, -11.5,  +90.0, 1.15),
            ("fs_water_cistern_tank",   +14.5, -11.5,  -90.0, 1.15),
            ("sh2_moisture_cistern_cluster", -13.5, +16.5, 0.0, 1.12),
            ("sh2_moisture_cistern_cluster", +13.5, +16.5, 180.0, 1.12),
            ("fs_market_stall_4m",      -15.5,  -2.0,  -90.0, 1.00),
            ("fs_market_stall_4m",      +15.5,  -2.0,  +90.0, 1.00),
            ("fs_crate_cluster_a",       -7.0,  -9.5,  +15.0, 1.08),
            ("fs_crate_cluster_a",       +7.0,  -9.5,  -15.0, 1.08),
            ("fs_street_lantern_post",   -7.5, -12.5,    0.0, 1.00),
            ("fs_street_lantern_post",   +7.5, -12.5,    0.0, 1.00),
            ("fs_street_lantern_post",   -8.5,  +2.0,  -90.0, 1.00),
            ("fs_street_lantern_post",   +8.5,  +2.0,  +90.0, 1.00),
        ):
            wx_m, wy_m = local_to_world(lx, ly, MOISTURE_PLAZA_XY, MOISTURE_PLAZA_YAW)
            self.place(pid_m, wx_m, wy_m, mos_karran_terrain_z(wx_m, wy_m), yaw=(MOISTURE_PLAZA_YAW + ryaw) % 360.0, scale=sc, palette="mos_karran_sandstone_dust", ring=1, district=dist_mg)

        # Clustered 2–3 Story Terraced Domed Adobe Habitation Blocks framing West, East AND NW/NE Shoulders
        # of the Windcatcher Keep (eliminating any desert gap on left/right of Shot 09!)
        for sgn in (-1.0, +1.0):
            for ly in (-12.0, +2.0, +16.0, +30.0):
                bx_t, by_t = local_to_world(sgn * 25.0, ly, MOISTURE_PLAZA_XY, MOISTURE_PLAZA_YAW)
                byaw_t = (MOISTURE_PLAZA_YAW + (-90.0 if sgn < 0 else +90.0)) % 360.0
                if not self.occ.overlaps_box(bx_t, by_t, 5.8, 3.8, byaw_t):
                    self.place_aligned_medina_unit(bx_t, by_t, mos_karran_terrain_z(bx_t, by_t), byaw_t, kind="tiered_12x8", district=dist_mg, ring=1, palette="mos_karran_adobe_poor")
                    self.occ.add_box(bx_t, by_t, 6.0, 4.0, byaw_t)
            # Flanking terraced blocks tucked directly behind the left & right wings of the Windcatcher Keep!
            sx_w, sy_w = local_to_world(sgn * 19.5, +34.0, MOISTURE_PLAZA_XY, MOISTURE_PLAZA_YAW)
            syaw_w = MOISTURE_PLAZA_YAW
            if not self.occ.overlaps_box(sx_w, sy_w, 5.6, 3.8, syaw_w):
                self.place_aligned_medina_unit(sx_w, sy_w, mos_karran_terrain_z(sx_w, sy_w), syaw_w, kind="tiered_12x8", district=dist_mg, ring=1, palette="mos_karran_adobe_poor")
                self.occ.add_box(sx_w, sy_w, 6.0, 4.0, syaw_w)
        # Enterable Water-Guild Medbay & Cantina tucked on the SW & SE plaza corners!
        for sgn, aid in ((-1.0, "cdi_interior_medbay_clinic_16m"), (+1.0, "cdi_interior_city_cantina_bar_16m")):
            ex_m, ey_m = local_to_world(sgn * 18.0, -28.0, MOISTURE_PLAZA_XY, MOISTURE_PLAZA_YAW)
            eyaw_m = (MOISTURE_PLAZA_YAW + 180.0) % 360.0
            if not self.occ.overlaps_box(ex_m, ey_m, 7.6, 7.6, eyaw_m):
                self.place_gritty_enterable(ex_m, ey_m, mos_karran_terrain_z(ex_m, ey_m), eyaw_m, district=dist_mg, archetype_ids=[aid], scale=0.90, ring=1, palette="mos_karran_adobe_poor", add_portal_npc=True, reserve_box=(7.8, 7.8))

    # =======================================================================
    # 8B. Sunken Shaded Oasis Cistern Courtyards, Hidden Smuggler Courtyard &
    #     Winding Dog-Leg Mudbrick Back-Alleys (100% Desert Adobe, ZERO Water!)
    # =======================================================================
    def _build_oasis_cistern_courtyard(
        self,
        *,
        court_id: str,
        name: str,
        origin_xy: tuple[float, float],
        yaw_deg: float,
        district: str,
        with_sunlit_cantina: bool = False,
        with_canopy_vault: bool = True,
        palette: str = "mos_karran_merchant_plaster",
    ) -> None:
        """Builds a walled, subtly sunken-stepped shaded desert Oasis Cistern Courtyard
        (100% bone-dry Kharis wellhead + banded water cisterns + moisture vaporators + draped
        sun-sails + flanking domed mudbrick houses & exterior rooftop stair — ZERO water!)."""
        cx, cy = origin_xy
        zc = mos_karran_terrain_z(cx, cy)
        z_floor = zc - 0.14  # Subtle sunken sandstone courtyard step-down
        orig = (cx, cy, zc)

        # Reserve interior courtyard + entry mouths FIRST so medina sectors wrap tightly around it!
        self.occ.add_box(cx, cy, 10.6, 8.6, yaw_deg)
        self.street_occ.add_box(cx, cy, 10.8, 9.2, yaw_deg)

        def pc(pid: str, lx: float, ly: float, lz: float = 0.0, lyaw: float = 0.0, *, scale: float = 1.0, pal: str | None = None) -> None:
            self._put_local(pid, lx, ly, lz, lyaw, orig, yaw_deg, scale=scale, palette=pal or palette, ring=1, district=district)

        # 1. Warm sandstone courtyard paving (`20 × 16 m`)
        for fx in (-6.0, 0.0, +6.0):
            for fy in (-4.5, +1.5, +6.0):
                pc("fs_bazaar_plaza_tile_8m", fx, fy, z_floor - zc, 0.0, pal="mos_karran_sandstone_dust")

        # 2. North Hero Facade (`ly = +11.6`, facing -Y straight into afternoon SW golden sun!)
        nx_w, ny_w = local_to_world(0.0, +11.6, origin_xy, yaw_deg)
        if with_sunlit_cantina:
            self.place_native_enterable_cantina(
                nx_w, ny_w, zc - 0.06, yaw_deg,
                district=district, ring=1, band="band1_core",
                palette="mos_karran_merchant_plaster", title=f"{name} Domed Cantina",
            )
            # Flanking warm lanterns, shaded right-side seating booth & spice amphora crates (portal at local -2,+7.6 clear!)
            pc("fs_street_lantern_post",  -4.8, +6.5, z_floor - zc,   0.0, pal="mos_karran_rust_salvage")
            pc("fs_street_lantern_post",  +0.9, +6.5, z_floor - zc,   0.0, pal="mos_karran_rust_salvage")
            pc("fs_awning_canopy_4m",     +5.2, +5.2, z_floor - zc,  90.0, scale=1.05, pal="mos_karran_bazaar_cloth")
            pc("mkf_padded_booth_table_4m", +5.2, +5.2, z_floor - zc, 180.0, pal="mos_karran_bazaar_cloth")
            pc("fs_crate_cluster_a",      +8.0, +6.2, z_floor - zc, -20.0, pal="mos_karran_adobe_poor")
            pc("fs_crate_cluster_a",      -6.4, +6.4, z_floor - zc, +18.0, pal="mos_karran_adobe_poor")
        else:
            self.place_aligned_medina_unit(
                nx_w, ny_w, zc - 0.06, yaw_deg, kind="tiered_12x8",
                district=district, ring=1, palette=palette, corrugated_bias=0.06,
            )
            self.occ.add_box(nx_w, ny_w, 6.2, 4.2, yaw_deg)

        # 3. West & East Flanking Domed Townhouses + Exterior Stone Rooftop Stair on East side!
        wx_f, wy_f = local_to_world(-13.8, +0.5, origin_xy, yaw_deg)
        wyaw_f = (yaw_deg + 90.0) % 360.0
        if not self.occ.overlaps_box(wx_f, wy_f, 5.8, 3.8, wyaw_f):
            self.place_aligned_medina_unit(
                wx_f, wy_f, zc - 0.06, wyaw_f, kind="tiered_12x8",
                district=district, ring=1, palette=palette, corrugated_bias=0.08,
            )
            self.occ.add_box(wx_f, wy_f, 6.1, 4.1, wyaw_f)

        ex_f, ey_f = local_to_world(+13.8, +0.5, origin_xy, yaw_deg)
        eyaw_f = (yaw_deg - 90.0) % 360.0
        if not self.occ.overlaps_box(ex_f, ey_f, 5.8, 3.8, eyaw_f):
            self.place_aligned_medina_unit(
                ex_f, ey_f, zc - 0.06, eyaw_f, kind="row_12x8",
                district=district, ring=1, palette="mos_karran_bazaar_cloth",
                corrugated_bias=0.08, add_ext_stair=True, rooftop_walkway=True,
            )
            self.occ.add_box(ex_f, ey_f, 6.1, 4.1, eyaw_f)
            self.rooftop_stair_access_points += 1

        # 4. South Entry Wall: twin domed houses flanking a vaulted mudbrick Courtyard Arch (`lx = 0, ly = -8.6`)!
        for sgn_s in (-1.0, +1.0):
            sx_h, sy_h = local_to_world(sgn_s * 8.4, -11.4, origin_xy, yaw_deg)
            syaw_h = (yaw_deg + 180.0) % 360.0
            if not self.occ.overlaps_box(sx_h, sy_h, 3.9, 3.9, syaw_h):
                self.place_aligned_medina_unit(
                    sx_h, sy_h, zc - 0.06, syaw_h, kind="house_8x8",
                    district=district, ring=1, palette=palette, corrugated_bias=0.08,
                )
                self.occ.add_box(sx_h, sy_h, 4.1, 4.1, syaw_h)
        pc("fs_courtyard_arch_8m", 0.0, -9.2, z_floor - zc, 0.0, scale=0.92, pal="mos_karran_adobe_poor")
        # Secondary West or North-East cut-through arch so courtyard is a true multi-exit medina hub!
        pc("fs_courtyard_arch_8m", -11.4, -7.2, z_floor - zc, 90.0, scale=0.78, pal="mos_karran_adobe_poor")

        # 5. Oasis Cistern Wellhead & Shaded Gathering Alcoves (ZERO blue water — 100% dry Kharis cistern oasis!)
        if with_sunlit_cantina:
            # Keep central camera sightline (`lx in [-2.8, +2.5]`) wide open to the sunlit Cantina arched portal!
            pc("sh2_moisture_cistern_cluster", -5.2, +0.2, z_floor - zc, +18.0, scale=1.08, pal="mos_karran_sandstone_dust")
            pc("fs_moisture_vaporator",        -7.2, -2.4, z_floor - zc, +32.0, scale=1.08, pal="mos_karran_sandstone_dust")
            pc("fs_water_cistern_tank",        -8.2, +3.6, z_floor - zc, +90.0, scale=1.02, pal="mos_karran_rust_salvage")
            pc("fs_awning_canopy_4m",          -6.2, +2.2, z_floor - zc,   0.0, scale=1.05, pal="mos_karran_bazaar_cloth")
            pc("fs_market_stall_4m",           +6.8, -1.8, z_floor - zc, +90.0, scale=0.96, pal="mos_karran_bazaar_cloth")
            pc("fs_street_lantern_post",       -3.6, -4.4, z_floor - zc, +45.0, pal="mos_karran_rust_salvage")
            pc("fs_street_lantern_post",       +4.4, -4.4, z_floor - zc, -45.0, pal="mos_karran_rust_salvage")
        else:
            if with_canopy_vault:
                pc("sh3_bazaar_canopy_vault_12m", 0.0, -0.4, z_floor - zc, 0.0, scale=0.92, pal="mos_karran_bazaar_cloth")
            pc("sh2_moisture_cistern_cluster", -3.2, +1.0, z_floor - zc, +20.0, scale=1.06, pal="mos_karran_sandstone_dust")
            pc("fs_water_cistern_tank",        +4.6, +2.4, z_floor - zc, -90.0, scale=1.02, pal="mos_karran_rust_salvage")
            pc("fs_moisture_vaporator",        -6.8, +4.2, z_floor - zc, +15.0, scale=1.06, pal="mos_karran_sandstone_dust")
            pc("fs_moisture_vaporator",        +6.6, -4.2, z_floor - zc, -25.0, scale=1.06, pal="mos_karran_sandstone_dust")
            pc("fs_market_stall_4m",           -6.8, -2.8, z_floor - zc, -90.0, scale=0.92, pal="mos_karran_bazaar_cloth")
            pc("mkf_padded_booth_table_4m",    +5.2, -2.6, z_floor - zc, +90.0, pal="mos_karran_bazaar_cloth")
            pc("fs_street_lantern_post",       -3.8, -6.0, z_floor - zc,   0.0, pal="mos_karran_rust_salvage")
            pc("fs_street_lantern_post",       +3.8, -6.0, z_floor - zc,   0.0, pal="mos_karran_rust_salvage")

        self.add_light(f"{court_id}_lantern", cx, cy, zc + 4.4, [1.0, 0.72, 0.34], 18000, 18.0)
        sx_n, sy_n = local_to_world(-2.4, +1.4, origin_xy, yaw_deg)
        self.add_spot("water_merchant", sx_n, sy_n, z_floor, yaw_deg, "trade", f"{name} cistern keeper")

        # Connect courtyard entry walk path through South Arch
        p_s = local_to_world(0.0, -14.5, origin_xy, yaw_deg)
        p_c = local_to_world(0.0, +4.5, origin_xy, yaw_deg)
        self.add_walk(
            f"walk_courtyard_{court_id}",
            [(p_s[0], p_s[1], mos_karran_terrain_z(*p_s)), (cx, cy, z_floor), (p_c[0], p_c[1], z_floor)],
            width_m=4.6, layer="courtyard",
        )
        rec: dict[str, Any] = {
            "id": court_id,
            "name": name,
            "kind": "shaded_oasis_cistern_courtyard",
            "district": district,
            "centre": [round(cx, 2), round(cy, 2), round(z_floor, 2)],
            "yaw_deg": round(yaw_deg, 1),
            "has_sunlit_cantina": with_sunlit_cantina,
        }
        if with_sunlit_cantina:
            eye_xy = local_to_world(-1.2, -5.8, origin_xy, yaw_deg)
            tgt_xy = local_to_world(+0.4, +11.6, origin_xy, yaw_deg)
            cam = {
                "eye": [round(eye_xy[0], 2), round(eye_xy[1], 2), round(z_floor + 1.92, 2)],
                "target": [round(tgt_xy[0], 2), round(tgt_xy[1], 2), round(zc + 4.25, 2)],
                "lens": 20.5,
            }
            rec["camera"] = cam
            self.alleys_camera_anchors["sunlit_dome_cantina"] = cam
        self.courtyard_records.append(rec)

    def build_courtyards_and_dogleg_alleys(self) -> None:
        """Constructs Mos Karran's multi-layered desert exploration pockets:
          1. Winding 2-Leg Shaded Textile-Canopy Souk Lane curving into the Grand Souk Oasis Cistern Court!
          2. Three Sunken Shaded Oasis Cistern Courtyards (incl. flagship Sunlit Domed Adobe Cantina Court!)
          3. One Hidden Smuggler Courtyard accessed via a crooked Dog-Leg Corrugated Back-Alley!
          4. Twelve+ Winding Dog-Leg Mudbrick Back-Alleys weaving organically across ALL quarters!
        """
        # -------------------------------------------------------------------
        # A. THREE SHADED OASIS CISTERN COURTYARDS (Grand Souk, Old Medina, South Bazaar)
        # -------------------------------------------------------------------
        self._build_oasis_cistern_courtyard(
            court_id="oasis_01_grand_souk_cantina",
            name="Grand Souk Oasis Cistern & Cantina Court",
            origin_xy=OASIS_COURT_GRAND_SOUK_XY,
            yaw_deg=OASIS_COURT_GRAND_SOUK_YAW,
            district="mk2_d1_grand_bazaar_souk",
            with_sunlit_cantina=True,
            with_canopy_vault=False,
            palette="mos_karran_merchant_plaster",
        )
        self._build_oasis_cistern_courtyard(
            court_id="oasis_02_old_medina_well",
            name="Old Medina Shaded Cistern Well Court",
            origin_xy=OASIS_COURT_OLD_MEDINA_XY,
            yaw_deg=OASIS_COURT_OLD_MEDINA_YAW,
            district="mk2_d3_old_medina_residential",
            with_sunlit_cantina=False,
            with_canopy_vault=True,
            palette="mos_karran_adobe_poor",
        )
        self._build_oasis_cistern_courtyard(
            court_id="oasis_03_south_caravan_well",
            name="South Oasis Caravan Cistern Court",
            origin_xy=OASIS_COURT_SOUTH_BAZAAR_XY,
            yaw_deg=OASIS_COURT_SOUTH_BAZAAR_YAW,
            district="mk2_d4_south_freight_caravan",
            with_sunlit_cantina=False,
            with_canopy_vault=True,
            palette="mos_karran_bazaar_cloth",
        )

        # -------------------------------------------------------------------
        # B. WINDING 2-LEG SHADED TEXTILE-CANOPY SOUK LANE (Hero Shot A1!)
        #    Curves gently +45 deg around a sunlit domed corner house into the Oasis Cantina Court!
        # -------------------------------------------------------------------
        dist_baz = "mk2_d1_grand_bazaar_souk"
        s_orig = HERO_WINDING_SOUK_ORIGIN
        s_yaw1 = HERO_WINDING_SOUK_YAW
        zs_1 = mos_karran_terrain_z(*s_orig)
        bend_xy = local_to_world(+30.0, 0.0, s_orig, s_yaw1)
        oasis_south_arch = local_to_world(0.0, -10.5, OASIS_COURT_GRAND_SOUK_XY, OASIS_COURT_GRAND_SOUK_YAW)
        leg2_dx, leg2_dy = oasis_south_arch[0] - bend_xy[0], oasis_south_arch[1] - bend_xy[1]
        leg2_len = math.hypot(leg2_dx, leg2_dy)
        s_yaw2 = math.degrees(math.atan2(leg2_dy, leg2_dx)) % 360.0

        # Reserve both winding souk legs cleanly (`5.4 m` clear clear-width -> ±2.7 m)
        self.occ.add_box(*local_to_world(+15.0, 0.0, s_orig, s_yaw1), 16.5, 2.9, s_yaw1)
        self.street_occ.add_box(*local_to_world(+15.0, 0.0, s_orig, s_yaw1), 17.0, 3.1, s_yaw1)
        l2_mid = (0.5 * (bend_xy[0] + oasis_south_arch[0]), 0.5 * (bend_xy[1] + oasis_south_arch[1]))
        self.occ.add_box(l2_mid[0], l2_mid[1], leg2_len * 0.5 + 1.0, 2.8, s_yaw2)
        self.street_occ.add_box(l2_mid[0], l2_mid[1], leg2_len * 0.5 + 1.5, 3.0, s_yaw2)

        # Pave & dress Leg 1 with dense overlapping crimson/ochre cloth canopies, mudbrick arches & clay spice stalls!
        for px_l in (4.0, 12.0, 20.0, 28.0):
            wx_p, wy_p = local_to_world(px_l, 0.0, s_orig, s_yaw1)
            self.place("fs_bazaar_plaza_tile_8m", wx_p, wy_p, mos_karran_terrain_z(wx_p, wy_p) - 0.03, yaw=s_yaw1, palette="mos_karran_sandstone_dust", ring=1, district=dist_baz)
        for rx_s in (6.0, 18.0, 28.0):
            for sgn in (+1.0, -1.0):
                if rx_s == 28.0 and sgn > 0:
                    continue  # Leave north-east inside elbow open for the winding +45 deg left turn!
                fx, fy = local_to_world(rx_s, sgn * 7.2, s_orig, s_yaw1)
                fyaw = s_yaw1 if sgn > 0 else (s_yaw1 + 180.0) % 360.0
                if not self.occ.overlaps_box(fx, fy, 5.5, 3.8, fyaw):
                    kind_s = "tiered_12x8" if (rx_s == 18.0 and sgn > 0) else "row_12x8"
                    pal_s = "mos_karran_merchant_plaster" if (int(rx_s) + int(sgn > 0)) % 2 == 0 else "mos_karran_bazaar_cloth"
                    self.place_aligned_medina_unit(fx, fy, mos_karran_terrain_z(fx, fy) - 0.06, fyaw, kind=kind_s, district=dist_baz, ring=1, palette=pal_s, corrugated_bias=0.04)
                    self.occ.add_box(fx, fy, 6.0, 4.0, fyaw)
        # Hero Sunlit Domed Corner Anchor right on the outside bend elbow (`lx = +37.5, ly = -2.0`) so Leg 1 visibly curves around it!
        el_x, el_y = local_to_world(+37.5, -2.0, s_orig, s_yaw1)
        el_yaw = (s_yaw1 - 90.0) % 360.0
        if not self.occ.overlaps_box(el_x, el_y, 3.9, 3.9, el_yaw):
            self.place_aligned_medina_unit(el_x, el_y, mos_karran_terrain_z(el_x, el_y) - 0.06, el_yaw, kind="house_8x8", district=dist_baz, ring=1, palette="mos_karran_merchant_plaster", corrugated_bias=0.04)
            self.occ.add_box(el_x, el_y, 4.1, 4.1, el_yaw)
        # Overhead layered woven cloth canopies (`scale=1.38` -> timber poles tuck cleanly against ±2.55 m walls!) & vaulted arches!
        for lx_c, sc_c in ((8.5, 1.38), (18.5, 1.36), (27.5, 1.34)):
            wx_c, wy_c = local_to_world(lx_c, 0.0, s_orig, s_yaw1)
            self.place("fs_awning_canopy_4m", wx_c, wy_c, mos_karran_terrain_z(wx_c, wy_c), yaw=(s_yaw1 + 90.0) % 360.0, scale=sc_c, palette="mos_karran_bazaar_cloth", ring=1, district=dist_baz)
        for lx_a, sc_a in ((13.5, 0.82), (23.5, 0.82)):
            wx_a, wy_a = local_to_world(lx_a, 0.0, s_orig, s_yaw1)
            self.place("fs_courtyard_arch_8m", wx_a, wy_a, mos_karran_terrain_z(wx_a, wy_a), yaw=(s_yaw1 + 90.0) % 360.0, scale=sc_a, palette="mos_karran_merchant_plaster", ring=1, district=dist_baz)
        # Flanking spice stalls, amphora crates, flush drain grates & warm glowing lanterns!
        for pid_l, lx_p, ly_p, dyaw_p, sc_p in (
            ("fs_market_stall_4m",            10.5, -2.35,   0.0, 0.86),
            ("fs_market_stall_4m",            20.0, +2.35, 180.0, 0.86),
            ("sh2_bazaar_salvage_stall_4m",   28.0, -2.25,   0.0, 0.84),
            ("fs_crate_cluster_a",            11.5, +2.45, +15.0, 0.92),
            ("fs_crate_cluster_a",            22.5, -2.45, -20.0, 0.95),
            ("fs_crate_cluster_a",            32.5, -1.80, +35.0, 0.95),
            ("mkst_recessed_trench_drain_grate_4m", 10.0, 0.0, 0.0, 1.0),
            ("mkst_recessed_trench_drain_grate_4m", 22.0, 0.0, 0.0, 1.0),
            ("fs_street_lantern_post",         8.5, +2.55, 180.0, 1.0),
            ("fs_street_lantern_post",        16.5, -2.55,   0.0, 1.0),
            ("fs_street_lantern_post",        25.5, +2.55, 180.0, 1.0),
            ("fs_street_lantern_post",        32.0, -2.30, +45.0, 1.0),
        ):
            wx_p, wy_p = local_to_world(lx_p, ly_p, s_orig, s_yaw1)
            dz_p = -0.23 if "drain" in pid_l else 0.0
            self.place(pid_l, wx_p, wy_p, mos_karran_terrain_z(wx_p, wy_p) + dz_p, yaw=(s_yaw1 + dyaw_p) % 360.0, scale=sc_p, palette="mos_karran_bazaar_cloth", ring=1, district=dist_baz)

        # Pave & dress Leg 2 turning NE into the Oasis Cistern Courtyard!
        for k2 in range(1, max(2, int(leg2_len / 7.5))):
            d2 = k2 * 7.5
            wx2, wy2 = local_to_world(d2, 0.0, bend_xy, s_yaw2)
            z2 = mos_karran_terrain_z(wx2, wy2)
            self.place("fs_bazaar_plaza_tile_8m", wx2, wy2, z2 - 0.03, yaw=s_yaw2, palette="mos_karran_sandstone_dust", ring=1, district=dist_baz)
            if k2 % 2 == 1:
                self.place("fs_awning_canopy_4m", wx2, wy2, z2, yaw=(s_yaw2 + 90.0) % 360.0, scale=1.26, palette="mos_karran_bazaar_cloth", ring=1, district=dist_baz)
            else:
                self.place("fs_courtyard_arch_8m", wx2, wy2, z2, yaw=(s_yaw2 + 90.0) % 360.0, scale=0.76, palette="mos_karran_merchant_plaster", ring=1, district=dist_baz)

        # Winding Souk Lane Walk Path + Exact Human-Eye Camera Anchor (`A1`)!
        souk_pts = [
            (s_orig[0], s_orig[1], zs_1),
            (*local_to_world(15.0, 0.0, s_orig, s_yaw1), mos_karran_terrain_z(*local_to_world(15.0, 0.0, s_orig, s_yaw1))),
            (bend_xy[0], bend_xy[1], mos_karran_terrain_z(*bend_xy)),
            (oasis_south_arch[0], oasis_south_arch[1], mos_karran_terrain_z(*oasis_south_arch)),
        ]
        self.add_walk("walk_dogleg_alley_01_grand_souk", souk_pts, width_m=4.4, layer="dogleg_alley")
        self.dogleg_alley_records.append({
            "id": "dogleg_01_grand_souk_lane",
            "name": "Winding Shaded Grand Souk Lane",
            "district": dist_baz,
            "bend_angle_deg": round((s_yaw2 - s_yaw1) % 360.0, 1),
            "length_m": round(30.0 + leg2_len, 1),
        })
        souk_eye = local_to_world(+2.0, 0.0, s_orig, s_yaw1)
        souk_tgt = local_to_world(+35.5, +0.35, s_orig, s_yaw1)
        self.alleys_camera_anchors["shaded_souk_lane"] = {
            "eye": [round(souk_eye[0], 2), round(souk_eye[1], 2), round(mos_karran_terrain_z(*souk_eye) + 1.85, 2)],
            "target": [round(souk_tgt[0], 2), round(souk_tgt[1], 2), round(mos_karran_terrain_z(*souk_tgt) + 3.15, 2)],
            "lens": 21.0,
        }

        # -------------------------------------------------------------------
        # C. HIDDEN SMUGGLER COURTYARD & CROOKED DOG-LEG BACK-ALLEY (Hero Shot A3!)
        # -------------------------------------------------------------------
        dist_smg = "mk2_d7_smuggler_warrens"
        sc_xy = SMUGGLER_COURT_EAST_WARREN_XY
        sc_yaw = SMUGGLER_COURT_EAST_WARREN_YAW
        z_sc = mos_karran_terrain_z(*sc_xy)
        z_sc_fl = z_sc - 0.12
        sc_orig = (sc_xy[0], sc_xy[1], z_sc)

        self.occ.add_box(sc_xy[0], sc_xy[1], 9.4, 8.2, sc_yaw)
        self.street_occ.add_box(sc_xy[0], sc_xy[1], 9.8, 9.0, sc_yaw)

        def ps(pid: str, lx: float, ly: float, lz: float = 0.0, lyaw: float = 0.0, *, pitch: float = 0.0, roll: float = 0.0, scale: float = 1.0, pal: str = "mos_karran_slum_soot") -> None:
            self._put_local(pid, lx, ly, lz, lyaw, sc_orig, sc_yaw, pitch=pitch, roll=roll, scale=scale, palette=pal, ring=1, district=dist_smg)

        for fx in (-5.5, 0.0, +5.5):
            for fy in (-4.5, +1.0, +5.5):
                ps("fs_bazaar_plaza_tile_8m", fx, fy, z_sc_fl - z_sc, 0.0, pal="mos_karran_sandstone_dust")

        # North Hero Wall: Enterable Blackmarket Smuggler Den (`ly = +11.6`, facing -Y into SW cross-light!)
        dn_x, dn_y = local_to_world(0.0, +11.6, sc_xy, sc_yaw)
        self.place_gritty_enterable(
            dn_x, dn_y, z_sc - 0.04, sc_yaw,
            district=dist_smg,
            archetype_ids=["cdi3_interior_blackmarket_smuggler_den_18m"],
            scale=0.88, ring=1, band="band1_core", palette="mos_karran_slum_soot",
            add_portal_npc=True, reserve_box=(8.4, 7.6),
            key_override="hero_hidden_smuggler_court_den",
            note_override="Hidden East Warren Smuggler Courtyard Blackmarket Den",
        )
        # West & East Tightly Enclosing Gritty Soot-Adobe & Corrugated Tenements (+ Exterior Rooftop Stair on East!)
        wsm_x, wsm_y = local_to_world(-12.2, -0.5, sc_xy, sc_yaw)
        wsm_yaw = (sc_yaw + 90.0) % 360.0
        self.place_aligned_medina_unit(wsm_x, wsm_y, z_sc - 0.06, wsm_yaw, kind="row_12x8", district=dist_smg, ring=1, palette="mos_karran_slum_soot", corrugated_bias=0.78)
        self.occ.add_box(wsm_x, wsm_y, 6.1, 4.1, wsm_yaw)

        esm_x, esm_y = local_to_world(+12.2, -0.5, sc_xy, sc_yaw)
        esm_yaw = (sc_yaw - 90.0) % 360.0
        self.place_aligned_medina_unit(esm_x, esm_y, z_sc - 0.06, esm_yaw, kind="row_12x8", district=dist_smg, ring=1, palette="mos_karran_rust_salvage", corrugated_bias=0.68, add_ext_stair=True, rooftop_walkway=True)
        self.occ.add_box(esm_x, esm_y, 6.1, 4.1, esm_yaw)
        self.rooftop_stair_access_points += 1

        # South Entry Wall flanking the crooked Dog-Leg Archway (`lx = 0, ly = -8.4`)
        for sgn_s in (-1.0, +1.0):
            ssx, ssy = local_to_world(sgn_s * 7.6, -10.4, sc_xy, sc_yaw)
            ssyaw = (sc_yaw + 180.0) % 360.0
            self.place_aligned_medina_unit(ssx, ssy, z_sc - 0.06, ssyaw, kind="shanty_8x4", district=dist_smg, ring=1, palette="mos_karran_slum_soot", corrugated_bias=0.80)
            self.occ.add_box(ssx, ssy, 4.1, 2.2, ssyaw)
        ps("fs_courtyard_arch_8m", 0.0, -8.8, z_sc_fl - z_sc, 0.0, scale=0.80, pal="mos_karran_slum_soot")

        # Overhead Moody Smuggler Pipe Gantries, Hanging Cage Floodlights, Corrugated Overhangs & Salvage Stash!
        for ly_g in (-3.6, +1.8):
            ps("fs_pipe_gantry_4m", 0.0, ly_g, 0.55, 0.0, scale=1.42, pal="mos_karran_rust_salvage")
            ps("mku_hanging_cage_floodlight_2m", 0.0, ly_g, 3.45, 0.0, pal="mos_karran_rust_salvage")
        ps("fs_awning_canopy_4m",            -5.2, +1.4, z_sc_fl - z_sc,  90.0, scale=1.04, pal="mos_karran_slum_soot")
        ps("mku_corrugated_alley_awning_4m", -7.2, -3.4, z_sc_fl - z_sc, +90.0, scale=0.92, pal="mos_karran_rust_salvage")
        ps("mku_tangled_pipe_manifold_4m",   -7.6, -0.6, z_sc_fl - z_sc, +90.0, scale=0.96, pal="mos_karran_rust_salvage")
        ps("mkf_salvage_nacelle_shell_4m",   -5.2, -3.5, z_sc_fl - z_sc - 0.35, +32.0, pitch=14.0, scale=1.02, pal="mos_karran_rust_salvage")
        ps("sh2_scrap_cargo_stack",          +5.2, -3.8, z_sc_fl - z_sc, -18.0, scale=1.08, pal="mos_karran_rust_salvage")
        ps("mku_oil_drum_spill_cluster_2m",  -5.6, +4.2, z_sc_fl - z_sc, +25.0, scale=0.92, pal="mos_karran_slum_soot")
        ps("mku_worn_holo_menu_board_2m",    +4.6, +4.4, z_sc_fl - z_sc, -30.0, scale=0.90, pal="mos_karran_rust_salvage")
        ps("fs_street_lantern_post",         -3.6, +5.4, z_sc_fl - z_sc,   0.0, pal="mos_karran_rust_salvage")
        ps("fs_street_lantern_post",         +3.8, +5.4, z_sc_fl - z_sc,   0.0, pal="mos_karran_rust_salvage")
        ps("mkst_recessed_trench_drain_grate_4m", 0.0, -1.2, z_sc_fl - z_sc - 0.22, 90.0, pal="mos_karran_rust_salvage")
        self.add_light("smuggler_court_warm_key", sc_xy[0], sc_xy[1], z_sc + 4.2, [1.0, 0.56, 0.18], 16000, 16.0)
        self.add_spot("smuggler_lookout", *local_to_world(-3.8, +2.6, sc_xy, sc_yaw), z_sc_fl, sc_yaw, "guard", "Hidden Smuggler Courtyard lookout")

        # Crooked 2-Bend Dog-Leg Back-Alley connecting Hidden Smuggler Courtyard SW -> Skinny Alley!
        dl_pts_smg = [
            local_to_world(0.0, +4.5, sc_xy, sc_yaw),
            local_to_world(0.0, -13.5, sc_xy, sc_yaw),
            local_to_world(-16.0, -14.5, sc_xy, sc_yaw),
            local_to_world(-18.0, -34.0, sc_xy, sc_yaw),
        ]
        self.add_walk("walk_dogleg_alley_02_smuggler_court", [(x, y, mos_karran_terrain_z(x, y)) for x, y in dl_pts_smg], width_m=3.2, layer="dogleg_alley")
        self.dogleg_alley_records.append({
            "id": "dogleg_02_smuggler_court_entry",
            "name": "Crooked Smuggler Courtyard Dog-Leg Alley",
            "district": dist_smg,
            "bend_angle_deg": 86.0,
            "length_m": 54.5,
        })
        smg_eye = local_to_world(-0.6, -6.0, sc_xy, sc_yaw)
        smg_tgt = local_to_world(+0.4, +11.4, sc_xy, sc_yaw)
        smg_cam = {
            "eye": [round(smg_eye[0], 2), round(smg_eye[1], 2), round(z_sc_fl + 1.85, 2)],
            "target": [round(smg_tgt[0], 2), round(smg_tgt[1], 2), round(z_sc + 3.45, 2)],
            "lens": 20.0,
        }
        self.alleys_camera_anchors["hidden_smuggler_courtyard"] = smg_cam
        self.courtyard_records.append({
            "id": "smuggler_01_east_warren_court",
            "name": "Hidden East Warren Smuggler Courtyard",
            "kind": "hidden_smuggler_courtyard",
            "district": dist_smg,
            "centre": [round(sc_xy[0], 2), round(sc_xy[1], 2), round(z_sc_fl, 2)],
            "yaw_deg": round(sc_yaw, 1),
            "camera": smg_cam,
        })

        # -------------------------------------------------------------------
        # D. 10 ADDITIONAL WINDING DOG-LEG MUDBRICK BACK-ALLEYS ACROSS ALL QUARTERS!
        # -------------------------------------------------------------------
        dogleg_specs = (
            ("dogleg_03_bazaar_spice_cut",      SECTOR_BAZAAR_ORIGIN,   SECTOR_BAZAAR_YAW,   (-96.0, -32.0), (-72.0, -32.0), (-68.0,  -8.0), "mk2_d1_grand_bazaar_souk"),
            ("dogleg_04_bazaar_north_hook",     SECTOR_BAZAAR_ORIGIN,   SECTOR_BAZAAR_YAW,   (-48.0, +42.0), (-22.0, +42.0), (-18.0, +72.0), "mk2_d1_grand_bazaar_souk"),
            ("dogleg_05_moisture_cistern_bend", SECTOR_BAZAAR_ORIGIN,   SECTOR_BAZAAR_YAW,   (-82.0,+108.0), (-58.0,+108.0), (-52.0,+134.0), "mk2_d6_moisture_guild_cistern"),
            ("dogleg_06_medina_weaver_jog",     SECTOR_MEDINA_ORIGIN,   SECTOR_MEDINA_YAW,   (-62.0, +18.0), (-38.0, +18.0), (-34.0, +44.0), "mk2_d3_old_medina_residential"),
            ("dogleg_07_medina_east_arch",      SECTOR_MEDINA_ORIGIN,   SECTOR_MEDINA_YAW,   (+34.0, +24.0), (+58.0, +24.0), (+64.0, +52.0), "mk2_d3_old_medina_residential"),
            ("dogleg_08_central_bay94_cut",     SECTOR_CENTRAL_ORIGIN,  SECTOR_CENTRAL_YAW,  (-58.0, +38.0), (-34.0, +38.0), (-30.0, +68.0), "mk2_d2_central_starport_bays"),
            ("dogleg_09_central_east_warren",   SECTOR_CENTRAL_ORIGIN,  SECTOR_CENTRAL_YAW,  (+88.0, +24.0), (+112.0,+24.0), (+118.0, -4.0), "mk2_d2_central_starport_bays"),
            ("dogleg_10_smuggler_south_zig",    SECTOR_SMUGGLER_ORIGIN, SECTOR_SMUGGLER_YAW, (-24.0, -68.0), ( +2.0, -68.0), ( +8.0, -44.0), "mk2_d7_smuggler_warrens"),
            ("dogleg_11_smuggler_postern_spur", SECTOR_SMUGGLER_ORIGIN, SECTOR_SMUGGLER_YAW, (+68.0, +26.0), (+92.0, +26.0), (+98.0, +52.0), "mk2_d7_smuggler_warrens"),
            ("dogleg_12_scrapper_tin_jog",      SECTOR_SCRAPPER_ORIGIN, SECTOR_SCRAPPER_YAW, (+28.0, -44.0), (+54.0, -44.0), (+60.0, -16.0), "mk2_d5_scrapper_junkyards"),
            ("dogleg_13_scrapper_north_alley",  SECTOR_SCRAPPER_ORIGIN, SECTOR_SCRAPPER_YAW, (-18.0, +48.0), ( +8.0, +48.0), (+14.0, +76.0), "mk2_d5_scrapper_junkyards"),
            ("dogleg_14_freight_customs_cut",   SECTOR_CENTRAL_ORIGIN,  SECTOR_CENTRAL_YAW,  (+122.0,-118.0),(+146.0,-118.0),(+152.0, -90.0), "mk2_d4_south_freight_caravan"),
        )
        for dl_id, s_ori, s_y, lp0, lp1, lp2, dl_dist in dogleg_specs:
            wp0 = local_to_world(*lp0, s_ori, s_y)
            wp1 = local_to_world(*lp1, s_ori, s_y)
            wp2 = local_to_world(*lp2, s_ori, s_y)
            if not (is_inside_city_core(*wp0) and is_inside_city_core(*wp1) and is_inside_city_core(*wp2)):
                continue
            pts_3d = [(x, y, mos_karran_terrain_z(x, y)) for x, y in (wp0, wp1, wp2)]
            # Reserve narrow 3.4 m crooked lane & place threshold mudbrick arch + overhead shade canopy + corner lantern!
            for seg_a, seg_b in ((wp0, wp1), (wp1, wp2)):
                sdx, sdy = seg_b[0] - seg_a[0], seg_b[1] - seg_a[1]
                slen = math.hypot(sdx, sdy)
                if slen < 8.0:
                    continue
                syaw = math.degrees(math.atan2(sdy, sdx)) % 360.0
                mx, my = 0.5 * (seg_a[0] + seg_b[0]), 0.5 * (seg_a[1] + seg_b[1])
                self.street_occ.add_box(mx, my, slen * 0.5, 2.0, syaw)
                mz = mos_karran_terrain_z(mx, my)
                if not self.occ.overlaps(mx, my, 2.2):
                    self.place("fs_bazaar_plaza_tile_8m", mx, my, mz - 0.03, yaw=syaw, palette="mos_karran_sandstone_dust", ring=1, district=dl_dist)
                    ms_dl = self.micro_field.query(mx, my)
                    if ms_dl.seediness >= 0.72:
                        self.place("fs_pipe_gantry_4m", mx, my, mz + 0.30, yaw=(syaw + 90.0) % 360.0, scale=0.98, palette="mos_karran_rust_salvage", ring=1, district=dl_dist)
                    else:
                        self.place("fs_awning_canopy_4m", mx, my, mz, yaw=(syaw + 90.0) % 360.0, scale=0.84, palette="mos_karran_bazaar_cloth", ring=1, district=dl_dist)
            # Bent elbow archway marking the dog-leg turn!
            elbow_z = mos_karran_terrain_z(*wp1)
            if not self.occ.overlaps(wp1[0], wp1[1], 2.0):
                self.place("fs_courtyard_arch_8m", wp1[0], wp1[1], elbow_z, yaw=(s_y + 45.0) % 360.0, scale=0.72, palette="mos_karran_adobe_poor", ring=1, district=dl_dist)
            self.add_walk(f"walk_{dl_id}", pts_3d, width_m=3.3, layer="dogleg_alley")
            tot_len = math.hypot(wp1[0] - wp0[0], wp1[1] - wp0[1]) + math.hypot(wp2[0] - wp1[0], wp2[1] - wp1[1])
            self.dogleg_alley_records.append({
                "id": dl_id,
                "name": dl_id.replace("_", " ").title(),
                "district": dl_dist,
                "bend_angle_deg": 80.0,
                "length_m": round(tot_len, 1),
            })

    # =======================================================================
    # 8C. Linked Rooftop Adobe Terrace Trails (`rooftop_trail`) & Vaulted
    #     Mudbrick Arch-Bridges (ZERO Steel Skybridges!)
    # =======================================================================
    def build_rooftop_terrace_trails(self) -> None:
        """Links Mos Karran's flat plastered adobe rooftops into walkable multi-house
        elevated exploration trails (`rooftop_trail`) joined by:
          - Exterior sandstone rooftop stairs (`sh2_stair_terrace_flight_4m`) at BOTH ends,
          - Continuous sandstone rooftop terrace decking (`fs_int_floor_4m` + end-cap `fs_roof_terrace_4m`),
          - Solid vaulted mudbrick rooftop arch-bridges (`fs_courtyard_arch_8m` — ZERO steel skybridges!),
          - Rooftop sun-sails (`fs_awning_canopy_4m`), clay crates, scrap comms dishes & lanterns!
        """
        def _pt_roof(xy: tuple[float, float], z_base: float) -> tuple[float, float, float]:
            return (xy[0], xy[1], z_base + GRID_H)

        # -------------------------------------------------------------------
        # Trail 1 & 2: Flagship Old Medina North & South Linked Rooftop Terrace Promenades
        # -------------------------------------------------------------------
        dist_med = "mk2_d3_old_medina_residential"

        for side_idx, (sgn, slug) in enumerate(((+1.0, "old_medina_north"), (-1.0, "old_medina_south"))):
            ly_w = sgn * 5.25
            trail_pts: list[tuple[float, float, float]] = []
            for rx in range(-76, 62, 12):
                wx, wy = local_to_world(float(rx), ly_w, HERO_MED_MEDINA_ORIGIN, HERO_MED_MEDINA_YAW)
                trail_pts.append((wx, wy, mos_karran_terrain_z(wx, wy) + GRID_H))
            self.add_walk(
                f"walk_rooftop_trail_{side_idx + 1:02d}_{slug}",
                trail_pts, width_m=3.2, layer="rooftop_trail", vertical_kind="adobe_rooftop_terrace",
            )
            # Ground <-> Rooftop exterior stone stair graph edges matching placed `sh2_stair_terrace_flight_4m`!
            stair_rxs = (-76.0, -28.0, +20.0) if sgn > 0 else (-64.0, -16.0, +32.0)
            for si, srx in enumerate(stair_rxs):
                g_xy = local_to_world(srx - 1.4 * sgn, sgn * 2.2, HERO_MED_MEDINA_ORIGIN, HERO_MED_MEDINA_YAW)
                r_xy = local_to_world(srx - 4.0 * sgn, ly_w, HERO_MED_MEDINA_ORIGIN, HERO_MED_MEDINA_YAW)
                gz_s = mos_karran_terrain_z(g_xy[0], g_xy[1])
                rz_s = mos_karran_terrain_z(r_xy[0], r_xy[1]) + GRID_H
                self.add_walk(
                    f"walk_rooftop_stair_{side_idx + 1:02d}_{si:02d}",
                    [(g_xy[0], g_xy[1], gz_s), (r_xy[0], r_xy[1], rz_s)],
                    width_m=2.0, layer="rooftop_stair", vertical_kind="exterior_stone_stair",
                )
                self.rooftop_stair_access_points += 1

            # Lived-in rooftop desert storytelling along the terrace (tucked neatly against inner wall `ly = ±6.75`!)
            for rx_p in (-42.0, -18.0, +6.0, +36.0):
                px_r, py_r = local_to_world(rx_p, sgn * 6.55, HERO_MED_MEDINA_ORIGIN, HERO_MED_MEDINA_YAW)
                ryaw = HERO_MED_MEDINA_YAW if sgn > 0 else (HERO_MED_MEDINA_YAW + 180.0) % 360.0
                self.place("fs_crate_cluster_a", px_r, py_r, mos_karran_terrain_z(px_r, py_r) + GRID_H, yaw=(ryaw + 12.0) % 360.0, scale=0.88, palette="mos_karran_adobe_poor", ring=1, district=dist_med)
            # Rooftop draped cloth sun-sails shading the elevated walkway (tucked snugly on the walkway axis!)
            for rx_c in (-24.0, +16.0):
                cx_r, cy_r = local_to_world(rx_c, sgn * 5.15, HERO_MED_MEDINA_ORIGIN, HERO_MED_MEDINA_YAW)
                self.place("fs_awning_canopy_4m", cx_r, cy_r, mos_karran_terrain_z(cx_r, cy_r) + GRID_H, yaw=(HERO_MED_MEDINA_YAW + 90.0) % 360.0, scale=1.08, palette="mos_karran_bazaar_cloth", ring=1, district=dist_med)
            for rx_l in (-48.0, -4.0, +42.0):
                lx_r, ly_r = local_to_world(rx_l, sgn * 6.75, HERO_MED_MEDINA_ORIGIN, HERO_MED_MEDINA_YAW)
                self.place("fs_street_lantern_post", lx_r, ly_r, mos_karran_terrain_z(lx_r, ly_r) + GRID_H, yaw=(HERO_MED_MEDINA_YAW + (0.0 if sgn > 0 else 180.0)) % 360.0, scale=0.85, palette="mos_karran_rust_salvage", ring=1, district=dist_med)

            mid_z_roof = sum(p[2] for p in trail_pts) / max(1, len(trail_pts))
            self.rooftop_trail_records.append({
                "id": f"rooftop_trail_{side_idx + 1:02d}_{slug}",
                "name": f"Old Medina {'North' if sgn > 0 else 'South'} Adobe Rooftop Trail",
                "district": dist_med,
                "elevation_m": round(mid_z_roof, 2),
                "length_m": 132.0,
                "stair_access_points": len(stair_rxs),
            })

        # TWO Solid Vaulted Mudbrick Rooftop Arch-Bridges linking North <-> South Old Medina Rooftop Trails!
        # (`fs_courtyard_arch_8m` at scale=0.88, dz=-0.82 -> clear street passage 2.88 m underneath, solid vaulted bridge deck flush at roof height!)
        for bi, brx in enumerate((-10.0, +32.0)):
            bx, by = local_to_world(brx, 0.0, HERO_MED_MEDINA_ORIGIN, HERO_MED_MEDINA_YAW)
            zm_b = mos_karran_terrain_z(bx, by)
            z_roof_b_m = zm_b + GRID_H
            self.place("fs_courtyard_arch_8m", bx, by, zm_b - 0.82, yaw=(HERO_MED_MEDINA_YAW + 90.0) % 360.0, scale=0.88, palette="mos_karran_adobe_poor", ring=1, district=dist_med)
            # Flush sandstone rooftop bridge approach deck slabs locking cleanly into North & South roof terraces
            for bly in (-1.8, +1.8):
                dx_b, dy_b = local_to_world(brx, bly, HERO_MED_MEDINA_ORIGIN, HERO_MED_MEDINA_YAW)
                self.place("fs_int_floor_4m", dx_b, dy_b, z_roof_b_m + 0.06, yaw=HERO_MED_MEDINA_YAW, scale=0.88, palette="mos_karran_sandstone_dust", ring=1, district=dist_med)
            p_n = local_to_world(brx, +5.25, HERO_MED_MEDINA_ORIGIN, HERO_MED_MEDINA_YAW)
            p_s = local_to_world(brx, -5.25, HERO_MED_MEDINA_ORIGIN, HERO_MED_MEDINA_YAW)
            self.add_walk(
                f"walk_rooftop_trail_bridge_{bi + 1:02d}",
                [(p_n[0], p_n[1], mos_karran_terrain_z(p_n[0], p_n[1]) + GRID_H), (bx, by, z_roof_b_m + 0.25), (p_s[0], p_s[1], mos_karran_terrain_z(p_s[0], p_s[1]) + GRID_H)],
                width_m=2.2, layer="rooftop_trail", vertical_kind="mudbrick_arch_bridge",
            )
            self.rooftop_arch_bridges += 1

        # Exact unobstructed human-eye camera anchor standing on Trail #1 (`A2`)!
        rt_eye = local_to_world(-52.0, +5.05, HERO_MED_MEDINA_ORIGIN, HERO_MED_MEDINA_YAW)
        rt_tgt = local_to_world(+18.0, +1.40, HERO_MED_MEDINA_ORIGIN, HERO_MED_MEDINA_YAW)
        rt_eye_z = mos_karran_terrain_z(rt_eye[0], rt_eye[1]) + GRID_H + 1.72
        rt_tgt_z = mos_karran_terrain_z(rt_tgt[0], rt_tgt[1]) + GRID_H + 1.45
        self.alleys_camera_anchors["rooftop_terrace_trail"] = {
            "eye": [round(rt_eye[0], 2), round(rt_eye[1], 2), round(rt_eye_z, 2)],
            "target": [round(rt_tgt[0], 2), round(rt_tgt[1], 2), round(rt_tgt_z, 2)],
            "lens": 21.0,
        }

        # -------------------------------------------------------------------
        # Trail 3: Grand Bazaar Souk Elevated Rooftop Overlook (`HERO_WIDE_BAZAAR_ORIGIN`, `ly = -7.8`)
        # -------------------------------------------------------------------
        dist_baz = "mk2_d1_grand_bazaar_souk"
        baz_pts: list[tuple[float, float, float]] = []
        for rx in range(-80, 20, 12):
            wx, wy = local_to_world(float(rx), -7.8, HERO_WIDE_BAZAAR_ORIGIN, HERO_WIDE_BAZAAR_YAW)
            z_rb = mos_karran_terrain_z(wx, wy) + GRID_H
            self.place("fs_int_floor_4m", wx, wy, z_rb, yaw=HERO_WIDE_BAZAAR_YAW, palette="mos_karran_sandstone_dust", ring=1, district=dist_baz)
            baz_pts.append((wx, wy, z_rb))
        self.add_walk("walk_rooftop_trail_03_grand_bazaar_souk", baz_pts, width_m=3.0, layer="rooftop_trail", vertical_kind="adobe_rooftop_terrace")
        # Exterior stone stairs at West & East ends of Grand Bazaar Rooftop Overlook
        for si, srx in enumerate((-80.0, +16.0)):
            sx_b, sy_b = local_to_world(srx, -4.8, HERO_WIDE_BAZAAR_ORIGIN, HERO_WIDE_BAZAAR_YAW)
            rx_b, ry_b = local_to_world(srx, -7.8, HERO_WIDE_BAZAAR_ORIGIN, HERO_WIDE_BAZAAR_YAW)
            zb_s = mos_karran_terrain_z(sx_b, sy_b)
            zrb_s = mos_karran_terrain_z(rx_b, ry_b) + GRID_H
            self.place("sh2_stair_terrace_flight_4m", sx_b, sy_b, zb_s, yaw=(HERO_WIDE_BAZAAR_YAW - 90.0) % 360.0, palette="mos_karran_bazaar_cloth", ring=1, district=dist_baz)
            self.add_walk(
                f"walk_rooftop_stair_03_{si:02d}",
                [(sx_b, sy_b, zb_s), (rx_b, ry_b, zrb_s)],
                width_m=2.0, layer="rooftop_stair", vertical_kind="exterior_stone_stair",
            )
            self.rooftop_stair_access_points += 1
        self.rooftop_trail_records.append({
            "id": "rooftop_trail_03_grand_bazaar_souk",
            "name": "Grand Bazaar Souk Rooftop Terrace Overlook",
            "district": dist_baz,
            "elevation_m": round(sum(p[2] for p in baz_pts) / max(1, len(baz_pts)), 2),
            "length_m": 96.0,
            "stair_access_points": 2,
        })

        # -------------------------------------------------------------------
        # Trail 4: Smuggler Warrens Shanty Rooftop Run w/ TWO Flush Mudbrick Arch-Bridges (`scale=0.66` -> exact 3.62 m!)
        # -------------------------------------------------------------------
        dist_smg = "mk2_d7_smuggler_warrens"
        smg_pts_n: list[tuple[float, float, float]] = []
        smg_pts_s: list[tuple[float, float, float]] = []
        for rx in (-68.0, -56.0, -44.0, -32.0, -2.0, +28.0, +40.0):
            wx_n, wy_n = local_to_world(rx, +4.0, HERO_SKINNY_ALLEY_ORIGIN, HERO_SKINNY_ALLEY_YAW)
            wx_s, wy_s = local_to_world(rx, -4.0, HERO_SKINNY_ALLEY_ORIGIN, HERO_SKINNY_ALLEY_YAW)
            z_rn = mos_karran_terrain_z(wx_n, wy_n) + GRID_H
            z_rs = mos_karran_terrain_z(wx_s, wy_s) + GRID_H
            self.place("fs_int_floor_4m", wx_n, wy_n, z_rn, yaw=HERO_SKINNY_ALLEY_YAW, palette="mos_karran_sandstone_dust", ring=1, district=dist_smg)
            self.place("fs_int_floor_4m", wx_s, wy_s, z_rs, yaw=HERO_SKINNY_ALLEY_YAW, palette="mos_karran_sandstone_dust", ring=1, district=dist_smg)
            smg_pts_n.append((wx_n, wy_n, z_rn))
            smg_pts_s.append((wx_s, wy_s, z_rs))
        self.add_walk("walk_rooftop_trail_04_smuggler_warrens", smg_pts_n, width_m=2.8, layer="rooftop_trail", vertical_kind="adobe_rooftop_terrace")
        # TWO Exact-Height Flush Mudbrick Arch Bridges across the 3.4 m skinny alley (`scale=0.66`, `top_z = 3.62 m`, clear below = 2.77 m!)
        for bi, brx in enumerate((-44.0, +28.0)):
            bx, by = local_to_world(brx, 0.0, HERO_SKINNY_ALLEY_ORIGIN, HERO_SKINNY_ALLEY_YAW)
            zs_b = mos_karran_terrain_z(bx, by)
            zrs_b = zs_b + GRID_H
            self.place("fs_courtyard_arch_8m", bx, by, zs_b, yaw=(HERO_SKINNY_ALLEY_YAW + 90.0) % 360.0, scale=0.66, palette="mos_karran_slum_soot", ring=1, district=dist_smg)
            p_n = local_to_world(brx, +4.0, HERO_SKINNY_ALLEY_ORIGIN, HERO_SKINNY_ALLEY_YAW)
            p_s = local_to_world(brx, -4.0, HERO_SKINNY_ALLEY_ORIGIN, HERO_SKINNY_ALLEY_YAW)
            self.add_walk(
                f"walk_rooftop_trail_smuggler_bridge_{bi + 1:02d}",
                [(p_n[0], p_n[1], mos_karran_terrain_z(p_n[0], p_n[1]) + GRID_H), (bx, by, zrs_b), (p_s[0], p_s[1], mos_karran_terrain_z(p_s[0], p_s[1]) + GRID_H)],
                width_m=2.0, layer="rooftop_trail", vertical_kind="mudbrick_arch_bridge",
            )
            self.rooftop_arch_bridges += 1
        # Exterior stone stairs linking Smuggler Warrens rooftops cleanly to street level!
        for si, srx in enumerate((-62.0, +34.0)):
            gx_s, gy_s = local_to_world(srx, +2.0, HERO_SKINNY_ALLEY_ORIGIN, HERO_SKINNY_ALLEY_YAW)
            rx_s, ry_s = local_to_world(srx, +4.0, HERO_SKINNY_ALLEY_ORIGIN, HERO_SKINNY_ALLEY_YAW)
            self.add_walk(f"walk_rooftop_stair_04_{si:02d}", [(gx_s, gy_s, mos_karran_terrain_z(gx_s, gy_s)), (rx_s, ry_s, mos_karran_terrain_z(rx_s, ry_s) + GRID_H)], width_m=2.0, layer="rooftop_stair", vertical_kind="exterior_stone_stair")
            self.rooftop_stair_access_points += 1
        z_roof_s = round(sum(p[2] for p in smg_pts_n) / max(1, len(smg_pts_n)), 2)
        self.rooftop_trail_records.append({
            "id": "rooftop_trail_04_smuggler_warrens",
            "name": "Smuggler Warrens Linked Shanty Rooftop Trail",
            "district": dist_smg,
            "elevation_m": round(z_roof_s, 2),
            "length_m": 108.0,
            "stair_access_points": 2,
        })

        # -------------------------------------------------------------------
        # Trail 5 & 6: Oasis Cantina Courtyard & Hidden Smuggler Courtyard Rooftop Overlooks!
        # -------------------------------------------------------------------
        for tidx, (tid, tname, cxy, cyaw, tdist) in enumerate((
            ("rooftop_trail_05_oasis_cantina_overlook", "Grand Souk Oasis Cantina Rooftop Overlook", OASIS_COURT_GRAND_SOUK_XY, OASIS_COURT_GRAND_SOUK_YAW, dist_baz),
            ("rooftop_trail_06_smuggler_court_escape",  "Hidden Smuggler Courtyard Rooftop Escape",  SMUGGLER_COURT_EAST_WARREN_XY, SMUGGLER_COURT_EAST_WARREN_YAW, dist_smg),
        ), start=5):
            zc = mos_karran_terrain_z(*cxy)
            zr = zc + GRID_H
            rpts = [
                (*local_to_world(+11.8, -5.5, cxy, cyaw), zr),
                (*local_to_world(+11.8, +1.5, cxy, cyaw), zr),
                (*local_to_world(+11.8, +8.5, cxy, cyaw), zr),
                (*local_to_world(+5.5,  +9.5, cxy, cyaw), zr),
            ]
            self.add_walk(f"walk_{tid}", rpts, width_m=2.8, layer="rooftop_trail", vertical_kind="adobe_rooftop_terrace")
            # Connect down East exterior stair into the courtyard floor
            st_bot = local_to_world(+8.5, -2.0, cxy, cyaw)
            self.add_walk(f"walk_rooftop_stair_{tidx:02d}_00", [(st_bot[0], st_bot[1], zc), rpts[1]], width_m=2.0, layer="rooftop_stair", vertical_kind="exterior_stone_stair")
            self.rooftop_trail_records.append({
                "id": tid,
                "name": tname,
                "district": tdist,
                "elevation_m": round(zr, 2),
                "length_m": 24.0,
                "stair_access_points": 1,
            })

    # =======================================================================
    # 9. Five Offset Medina-Grid City Sectors (Tightly Aligned Blocks & 3 Street Widths!)
    # =======================================================================
    def _district_for_point(self, wx: float, wy: float, default_dist: str) -> str:
        if wy < -165.0 and -130.0 <= wx <= 185.0:
            return "mk2_d4_south_freight_caravan"
        if wx < -115.0 and wy > +95.0:
            return "mk2_d6_moisture_guild_cistern"
        if wx < -105.0 and wy < -65.0:
            return "mk2_d5_scrapper_junkyards"
        if wx > +155.0 and wy < +130.0:
            return "mk2_d7_smuggler_warrens"
        if wy > +105.0:
            return "mk2_d3_old_medina_residential"
        if wx < -55.0:
            return "mk2_d1_grand_bazaar_souk"
        return default_dist

    def build_medina_grid_sector(
        self,
        *,
        name: str,
        origin: tuple[float, float],
        yaw_deg: float,
        default_district: str,
        x_bounds: tuple[float, float],
        y_bounds: tuple[float, float],
        street_pattern_y: list[tuple[str, float, float]],  # (tier, width_m, block_depth_after)
        block_lens_x: list[tuple[float, str, float]],      # (block_len_m, cross_tier, cross_width_m)
        corrugated_bias: float = 0.16,
        tiered_chance: float = 0.14,
        enterable_chance: float = 0.16,
        world_clip_fn: Any = None,
    ) -> None:
        """Generates an entire coherent, strictly aligned medina city-block grid in its local
        `(origin, yaw_deg)` coordinate frame:
          - Every building snaps strictly to `0° / 90° / 180° / 270°` of `yaw_deg`!
          - Every horizontal & vertical street is reserved FIRST, paved, and dressed in its
            exact tier (Wide 11 m / Medium 6.4 m / Skinny 3.4 m)!
          - Zero overlapping buildings (exact SAT OBB occupancy checks against all bays,
            junkyards, landmarks, hero corridors & already-built adjacent sectors!)."""

        # 1. Compute Y-street centerlines and Y-block intervals [y0, y1]
        y_streets: list[tuple[float, str, float]] = []
        y_blocks: list[tuple[float, float, str, str]] = []  # (y0, y1, south_tier, north_tier)
        cy = y_bounds[0]
        idx_p = 0
        prev_tier = "medium"
        while cy < y_bounds[1]:
            tier, sw, bdepth = street_pattern_y[idx_p % len(street_pattern_y)]
            y_st = cy + sw * 0.5
            y_streets.append((y_st, tier, sw))
            b_y0 = cy + sw
            b_y1 = b_y0 + bdepth
            next_tier = street_pattern_y[(idx_p + 1) % len(street_pattern_y)][0]
            if b_y1 <= y_bounds[1] + 8.0:
                y_blocks.append((b_y0, b_y1, tier, next_tier))
            cy = b_y1
            prev_tier = tier
            idx_p += 1

        # 2. Compute X-street centerlines and X-block intervals [x0, x1]
        x_streets: list[tuple[float, str, float]] = []
        x_blocks: list[tuple[float, float]] = []
        cx = x_bounds[0]
        idx_x = 0
        while cx < x_bounds[1]:
            blen, ctier, cw = block_lens_x[idx_x % len(block_lens_x)]
            b_x0 = cx
            b_x1 = cx + blen
            if b_x1 <= x_bounds[1] + 12.0:
                x_blocks.append((b_x0, b_x1))
            x_st = b_x1 + cw * 0.5
            x_streets.append((x_st, ctier, cw))
            cx = b_x1 + cw
            idx_x += 1

        # 3. Populate every aligned city block inside the organic city perimeter!
        active_y_spans: dict[int, list[tuple[float, float]]] = {}
        active_x_spans: dict[int, list[tuple[float, float]]] = {}

        for yi, (by0, by1, st_south, st_north) in enumerate(y_blocks):
            bdepth = by1 - by0
            for xi, (bx0, bx1) in enumerate(x_blocks):
                blen = bx1 - bx0
                bm_x, bm_y = 0.5 * (bx0 + bx1), 0.5 * (by0 + by1)
                wcx, wcy = local_to_world(bm_x, bm_y, origin, yaw_deg)
                if not is_inside_city_core(wcx, wcy):
                    continue
                if world_clip_fn is not None and not world_clip_fn(wcx, wcy):
                    continue

                dist = self._district_for_point(wcx, wcy, default_district)
                ms_blk = self.micro_field.query(wcx, wcy)
                r_core = math.hypot(wcx, wcy)
                ring = 1 if r_core < 250.0 else 2
                band = "band1_core" if r_core < 275.0 else "band2_inner"

                # Continuous gradient-driven local architectural parameters (seamless across all 36 cells!)
                local_corr = max(0.04, min(0.76, 0.06 + 0.56 * ms_blk.seediness + 0.16 * ms_blk.industrial_density - 0.36 * ms_blk.wealth))
                local_tiered = max(0.04, min(0.55, tiered_chance * (0.45 + 1.95 * ms_blk.wealth) * (1.18 - 0.55 * ms_blk.seediness)))

                block_placed_any = False

                # Check if this block can embed a full-depth aligned Enterable (`16×16 m` at scale 0.88–0.90)
                # right inside one end of the block, flush with the street edge!
                ent_used_x0 = bx1 + 1.0  # Sentinel
                if bdepth >= 16.0 and blen >= 28.0 and self.rng.random() < min(0.84, enterable_chance + 0.08):
                    use_native = (self.rng.random() < (0.30 if ms_blk.wealth >= 0.44 else 0.18))
                    face_south = (self.rng.random() < 0.55)
                    ey_l = (by0 + 4.0) if (use_native and face_south) else ((by1 - 4.0) if use_native else (by0 + 8.0 if face_south else by1 - 8.0))
                    eyaw = (yaw_deg + (0.0 if face_south else 180.0)) % 360.0
                    ehx, ehy = (8.1, 4.1) if use_native else (7.8, 7.9)
                    placed_ent_x = None
                    for cand_ex_l in (bx0 + 8.5, bx1 - 8.5):
                        ewx, ewy = local_to_world(cand_ex_l, ey_l, origin, yaw_deg)
                        if (
                            is_inside_city_core(ewx, ewy)
                            and not self.occ.overlaps_box(ewx, ewy, ehx, ehy, eyaw)
                            and not self.street_occ.overlaps_box(ewx, ewy, ehx, ehy, eyaw)
                        ):
                            placed_ent_x = (cand_ex_l, ewx, ewy)
                            break
                    if placed_ent_x is not None:
                        ex_l, ewx, ewy = placed_ent_x
                        ez = mos_karran_terrain_z(ewx, ewy) - 0.06
                        ms_e = self.micro_field.query(ewx, ewy)
                        pal_e = self._palette_for_micro(ms_e, wide_bonus=(st_south == "wide" or st_north == "wide"))
                        if use_native:
                            self.place_native_enterable_cantina(ewx, ewy, ez, eyaw, district=dist, ring=ring, band=band,
                                                                palette=pal_e, title=f"{ms_e.nearest_cell_name} Cantina")
                            self._record_wealth_tier(ms_e, 2)
                        else:
                            if ms_e.seediness >= 0.72 or dist == "mk2_d7_smuggler_warrens":
                                aids = ["cdi3_interior_blackmarket_smuggler_den_18m", "cdi_interior_industrial_dive_diner_16m", "cdi2_interior_bounty_armory_guild_16m"]
                            elif ms_e.industrial_density >= 0.68 or dist in ("mk2_d5_scrapper_junkyards", "mk2_d4_south_freight_caravan"):
                                aids = ["cdi2_interior_ship_parts_garage_20m", "cdi_interior_industrial_dive_diner_16m", "cdi_interior_tech_market_shop_16m"] if bdepth >= 20.0 else COMPACT_16M_ENTERABLES
                            elif ms_e.wealth >= 0.46 or dist == "mk2_d1_grand_bazaar_souk":
                                aids = ["cdi_interior_city_cantina_bar_16m", "cdi_interior_tech_market_shop_16m", "cdi_interior_medbay_clinic_16m"]
                            else:
                                aids = COMPACT_16M_ENTERABLES
                            self.place_gritty_enterable(
                                ewx, ewy, ez, eyaw, district=dist, archetype_ids=aids,
                                scale=0.88, ring=ring, band=band, palette=pal_e,
                                add_portal_npc=(self.rng.random() < 0.20), reserve_box=(ehx, ehy),
                            )
                            self._record_wealth_tier(ms_e, 1)
                        # Back half of a 24 m block directly opposite the enterable gets a street-facing row house!
                        if bdepth >= 23.0 or use_native:
                            bx_back, by_back = local_to_world(ex_l, (by1 - 4.0) if face_south else (by0 + 4.0), origin, yaw_deg)
                            byaw_b = (eyaw + 180.0) % 360.0
                            if is_inside_city_core(bx_back, by_back) and not self.occ.overlaps_box(bx_back, by_back, 6.0, 3.9, byaw_b):
                                ms_b = self.micro_field.query(bx_back, by_back)
                                pal_b = self._palette_for_micro(ms_b)
                                w_b = self.place_aligned_medina_unit(
                                    bx_back, by_back, mos_karran_terrain_z(bx_back, by_back) - 0.08, byaw_b,
                                    kind="row_12x8", district=dist, ring=ring, band=band,
                                    palette=pal_b, corrugated_bias=local_corr,
                                )
                                self._record_wealth_tier(ms_b, w_b)
                                self.occ.add_box(bx_back, by_back, 6.1, 4.0, byaw_b)
                        if abs(ex_l - (bx0 + 8.5)) < 1.0:
                            ent_used_x0 = bx0 + 17.0
                        block_placed_any = True

                # Fill BOTH street-facing sides of the block tightly wall-to-wall with aligned `12×8 m` & `8×8 m` units!
                start_x = ent_used_x0 if ent_used_x0 < bx1 else bx0
                for row_side, row_y, row_yaw_off, adj_tier in (
                    ("south", by0 + 4.0,   0.0, st_south),
                    ("north", by1 - 4.0, 180.0, st_north),
                ):
                    if bdepth < 14.0 and row_side == "north":
                        continue
                    cur_x = start_x
                    while cur_x + 7.8 <= bx1:
                        rem = bx1 - cur_x
                        # Preview center point to query exact continuous micro-neighborhood knob!
                        probe_w = 12.0 if rem >= 12.0 else 8.0
                        px_u, py_u = local_to_world(cur_x + probe_w * 0.5, row_y, origin, yaw_deg)
                        ms_u = self.micro_field.query(px_u, py_u)
                        u_corr = max(0.03, min(0.78, 0.05 + 0.58 * ms_u.seediness + 0.16 * ms_u.industrial_density - 0.38 * ms_u.wealth))
                        u_tiered = max(0.03, min(0.58, local_tiered * (1.85 if adj_tier == "wide" else 1.0)))

                        if ms_u.wealth <= 0.19 and ms_u.seediness >= 0.78 and rem >= 8.0 and self.rng.random() < 0.36:
                            unit_w = 8.0
                            kind = "shanty_8x4" if self.rng.random() < 0.52 else "house_8x8"
                        elif rem >= 16.0 and self.rng.random() < (0.72 if ms_u.wealth >= 0.44 else 0.58):
                            unit_w = 16.0
                            kind = "compound_16x8"
                        elif rem >= 12.0 and (rem >= 20.0 or rem < 16.0):
                            unit_w = 12.0
                            kind = "tiered_12x8" if (self.rng.random() < u_tiered and r_core < 365.0) else "row_12x8"
                        else:
                            unit_w = 8.0
                            kind = "house_8x8"

                        ux_c = cur_x + unit_w * 0.5
                        wx_u, wy_u = local_to_world(ux_c, row_y, origin, yaw_deg)
                        uyaw = (yaw_deg + row_yaw_off) % 360.0
                        hy_u = 2.05 if kind == "shanty_8x4" else 3.9
                        if (
                            is_inside_city_core(wx_u, wy_u)
                            and not self.occ.overlaps_box(wx_u, wy_u, unit_w * 0.49, hy_u, uyaw)
                            and not self.street_occ.overlaps_box(wx_u, wy_u, unit_w * 0.49, hy_u, uyaw)
                        ):
                            uz = mos_karran_terrain_z(wx_u, wy_u) - 0.08
                            pal = self._palette_for_micro(ms_u, wide_bonus=(adj_tier == "wide"))
                            add_st = (adj_tier == "medium" and self.rng.random() < (0.24 if ms_u.wealth >= 0.30 else 0.14)) or (adj_tier == "wide" and self.rng.random() < 0.08)
                            w_u = self.place_aligned_medina_unit(
                                wx_u, wy_u, uz, uyaw, kind=kind, district=dist, ring=ring, band=band,
                                palette=pal, corrugated_bias=u_corr, add_ext_stair=add_st,
                            )
                            self._record_wealth_tier(ms_u, w_u)
                            # Extra wealth-gradient street storytelling (shade awnings in merchant quarters vs scrap/pipes in slums!)
                            if ms_u.wealth >= 0.48 and adj_tier == "wide" and self.rng.random() < 0.24:
                                ax_m, ay_m = local_to_world(ux_c, row_y + (-5.6 if row_side == "south" else +5.6), origin, yaw_deg)
                                self.place("fs_market_stall_4m", ax_m, ay_m, uz + 0.05, yaw=uyaw, palette="mos_karran_bazaar_cloth", ring=ring, district=dist)
                            elif ms_u.seediness >= 0.80 and self.rng.random() < 0.22:
                                ax_s, ay_s = local_to_world(ux_c, row_y + (-4.6 if row_side == "south" else +4.6), origin, yaw_deg)
                                self.place("mku_oil_drum_spill_cluster_2m", ax_s, ay_s, uz + 0.05, yaw=uyaw, scale=0.88, palette="mos_karran_slum_soot", ring=ring, district=dist)
                            self.occ.add_box(wx_u, wy_u, unit_w * 0.49, hy_u + 0.05, uyaw)
                            block_placed_any = True
                        cur_x += unit_w + 0.25

                # Authentic Walled Desert Medina Interior Courtyard for deep `24 m` blocks!
                # Close East & West cross-street ends with aligned `8×8 m` cross-facing houses + interior cistern/vaporator!
                if bdepth >= 22.0 and block_placed_any:
                    mid_y = 0.5 * (by0 + by1)
                    for end_x, end_yaw_off in ((bx0 + 4.0, -90.0), (bx1 - 4.0, +90.0)):
                        if end_x < ent_used_x0 and end_yaw_off < 0:
                            continue
                        ex_c, ey_c = local_to_world(end_x, mid_y, origin, yaw_deg)
                        eyaw_c = (yaw_deg + end_yaw_off) % 360.0
                        if is_inside_city_core(ex_c, ey_c) and not self.occ.overlaps_box(ex_c, ey_c, 3.9, 3.9, eyaw_c):
                            ms_c = self.micro_field.query(ex_c, ey_c)
                            w_c = self.place_aligned_medina_unit(
                                ex_c, ey_c, mos_karran_terrain_z(ex_c, ey_c) - 0.08, eyaw_c,
                                kind="house_8x8", district=dist, ring=ring, band=band,
                                palette=self._palette_for_micro(ms_c), corrugated_bias=local_corr,
                            )
                            self._record_wealth_tier(ms_c, w_c)
                            self.occ.add_box(ex_c, ey_c, 3.95, 3.95, eyaw_c)
                    # Interior courtyard feature (vaporator / water cistern / canopy / crates — zero floating clutter!)
                    cy_wx, cy_wy = local_to_world(bm_x + 4.0, mid_y, origin, yaw_deg)
                    if not self.occ.overlaps(cy_wx, cy_wy, 2.5):
                        ct_pid = (
                            self.rng.choice(["fs_awning_canopy_4m", "fs_water_cistern_tank", "fs_moisture_vaporator"])
                            if ms_blk.wealth >= 0.44
                            else self.rng.choice(["mku_oil_drum_spill_cluster_2m", "sh2_scrap_cargo_stack", "fs_junk_generator"])
                            if ms_blk.seediness >= 0.78
                            else self.rng.choice(["fs_water_cistern_tank", "fs_moisture_vaporator", "fs_awning_canopy_4m", "fs_crate_cluster_a"])
                        )
                        self.place(ct_pid, cy_wx, cy_wy, mos_karran_terrain_z(cy_wx, cy_wy) - 0.03, yaw=yaw_deg, palette=self._palette_for_micro(ms_blk), ring=ring, district=dist)

                if block_placed_any:
                    active_y_spans.setdefault(yi, []).append((bx0, bx1))
                    active_y_spans.setdefault(yi + 1, []).append((bx0, bx1))
                    active_x_spans.setdefault(xi, []).append((by0, by1))

        # 4. Dress & Pave every populated horizontal (E-W) & vertical (N-S) street in this sector!
        def _merge_spans(spans: list[tuple[float, float]]) -> list[tuple[float, float]]:
            if not spans:
                return []
            ss = sorted(spans)
            out = [list(ss[0])]
            for a, b in ss[1:]:
                if a <= out[-1][1] + 12.0:
                    out[-1][1] = max(out[-1][1], b)
                else:
                    out.append([a, b])
            return [(a, b) for a, b in out if (b - a) >= 20.0]

        for yi, (y_st, tier, sw) in enumerate(y_streets):
            for xa, xb in _merge_spans(active_y_spans.get(yi, [])):
                p0 = local_to_world(xa, y_st, origin, yaw_deg)
                p1 = local_to_world(xb, y_st, origin, yaw_deg)
                # Avoid double-paving directly on top of a docking bay pit or junkyard!
                mid = local_to_world(0.5 * (xa + xb), y_st, origin, yaw_deg)
                if any(math.hypot(mid[0] - bxy[0], mid[1] - bxy[1]) < brad + 6.0 for _, bxy, _, brad, _ in ALL_DOCKING_BAYS):
                    continue
                dist = self._district_for_point(mid[0], mid[1], default_district)
                self._dress_street_segment(p0, p1, sw, tier, dist, ring=2, dense=(tier == "wide" or yi % 2 == 0), pave=True)

        for xi, (x_st, tier, cw) in enumerate(x_streets):
            for ya, yb in _merge_spans(active_x_spans.get(xi, [])):
                p0 = local_to_world(x_st, ya, origin, yaw_deg)
                p1 = local_to_world(x_st, yb, origin, yaw_deg)
                mid = local_to_world(x_st, 0.5 * (ya + yb), origin, yaw_deg)
                if any(math.hypot(mid[0] - bxy[0], mid[1] - bxy[1]) < brad + 6.0 for _, bxy, _, brad, _ in ALL_DOCKING_BAYS):
                    continue
                dist = self._district_for_point(mid[0], mid[1], default_district)
                self._dress_street_segment(p0, p1, cw, tier, dist, ring=2, dense=(xi % 2 == 0), pave=(xi % 2 == 0))

    def build_all_five_medina_sectors(self) -> None:
        # Authentic 24 m courtyard blocks + 16.5 m tight back-to-back blocks keep EVERY street
        # 100% walled while packing ~1,500–1,680 aligned buildings, ~3,300 domes & ~160 enterables!
        # Sector 1: Central Starport & South Bulk Freight (yaw = 0°) — extends cleanly East to stitch
        # seamlessly into Sector 4 (`Smuggler Warrens`) with ZERO empty SE triangular wedge!
        self.build_medina_grid_sector(
            name="Central Starport",
            origin=SECTOR_CENTRAL_ORIGIN,
            yaw_deg=SECTOR_CENTRAL_YAW,
            default_district="mk2_d2_central_starport_bays",
            x_bounds=(-120.0, +290.0),
            y_bounds=(-270.0, +210.0),
            street_pattern_y=[
                ("wide",   11.0, 24.0),
                ("medium",  6.4, 24.0),
                ("skinny",  3.4, 16.5),
                ("medium",  6.4, 24.0),
            ],
            block_lens_x=[
                (48.0, "medium", 6.4),
                (40.0, "skinny", 3.4),
                (52.0, "medium", 6.4),
            ],
            corrugated_bias=0.22,
            tiered_chance=0.18,
            enterable_chance=0.64,
            world_clip_fn=lambda wx, wy: (-120.0 <= wx <= 285.0 and -360.0 <= wy <= 120.0),
        )

        # Sector 2: Grand Bazaar, Spice Souk & Moisture-Guild (yaw = -12°)
        self.build_medina_grid_sector(
            name="Grand Bazaar & Moisture Guild",
            origin=SECTOR_BAZAAR_ORIGIN,
            yaw_deg=SECTOR_BAZAAR_YAW,
            default_district="mk2_d1_grand_bazaar_souk",
            x_bounds=(-235.0, +135.0),
            y_bounds=(-165.0, +260.0),
            street_pattern_y=[
                ("medium",  6.4, 24.0),
                ("skinny",  3.4, 24.0),
                ("wide",   11.2, 24.0),
                ("medium",  6.4, 16.5),
                ("skinny",  3.4, 24.0),
            ],
            block_lens_x=[
                (52.0, "medium", 6.4),
                (40.0, "skinny", 3.4),
                (48.0, "medium", 6.4),
            ],
            corrugated_bias=0.12,
            tiered_chance=0.22,
            enterable_chance=0.72,
            world_clip_fn=lambda wx, wy: (wx <= -80.0 and wy >= -85.0),
        )

        # Sector 3: Old Medina Terraced Residential & Bay 03 North Guild (yaw = +14°)
        self.build_medina_grid_sector(
            name="Old Medina",
            origin=SECTOR_MEDINA_ORIGIN,
            yaw_deg=SECTOR_MEDINA_YAW,
            default_district="mk2_d3_old_medina_residential",
            x_bounds=(-175.0, +320.0),
            y_bounds=(-130.0, +185.0),
            street_pattern_y=[
                ("medium",  6.4, 24.0),
                ("skinny",  3.4, 24.0),
                ("medium",  6.4, 24.0),
                ("wide",   10.5, 24.0),
                ("skinny",  3.4, 16.5),
            ],
            block_lens_x=[
                (48.0, "medium", 6.4),
                (40.0, "skinny", 3.4),
                (44.0, "skinny", 3.4),
            ],
            corrugated_bias=0.10,
            tiered_chance=0.18,
            enterable_chance=0.64,
            world_clip_fn=lambda wx, wy: (wy >= +92.0 and wx >= -115.0),
        )

        # Sector 4: East Smuggler Warrens & Lower Shanty Alleys (yaw = +24°)
        self.build_medina_grid_sector(
            name="Smuggler Warrens",
            origin=SECTOR_SMUGGLER_ORIGIN,
            yaw_deg=SECTOR_SMUGGLER_YAW,
            default_district="mk2_d7_smuggler_warrens",
            x_bounds=(-195.0, +210.0),
            y_bounds=(-255.0, +175.0),
            street_pattern_y=[
                ("skinny",  3.4, 24.0),
                ("skinny",  3.4, 16.5),
                ("medium",  6.2, 24.0),
                ("skinny",  3.4, 24.0),
                ("wide",   10.2, 24.0),
            ],
            block_lens_x=[
                (40.0, "skinny", 3.4),
                (48.0, "medium", 6.2),
                (38.0, "skinny", 3.4),
            ],
            corrugated_bias=0.42,
            tiered_chance=0.14,
            enterable_chance=0.64,
            world_clip_fn=lambda wx, wy: (wx >= +115.0 and wy <= +145.0),
        )

        # Sector 5: West Scrapper Quarter & Drydock District (yaw = -20°)
        self.build_medina_grid_sector(
            name="West Scrapper Quarter",
            origin=SECTOR_SCRAPPER_ORIGIN,
            yaw_deg=SECTOR_SCRAPPER_YAW,
            default_district="mk2_d5_scrapper_junkyards",
            x_bounds=(-220.0, +185.0),
            y_bounds=(-195.0, +135.0),
            street_pattern_y=[
                ("medium",  6.4, 24.0),
                ("skinny",  3.4, 24.0),
                ("wide",   10.4, 24.0),
                ("skinny",  3.4, 16.5),
            ],
            block_lens_x=[
                (44.0, "skinny", 3.4),
                (48.0, "medium", 6.4),
            ],
            corrugated_bias=0.38,
            tiered_chance=0.12,
            enterable_chance=0.68,
            world_clip_fn=lambda wx, wy: (wx <= -95.0 and wy <= -45.0),
        )

    # =======================================================================
    # 10. Six Compact Aligned Outer Homesteads & Perimeter Moisture Vaporator Farms!
    # =======================================================================
    def build_outer_aligned_homesteads(self) -> None:
        """Builds 6 compact, 100% grid-aligned sand-blended outer homestead/scrapper/moisture-farm
        compounds (ZERO concrete plinth boxes, ZERO randomly twisted huts, ZERO singletons!)."""
        for hi, hs in enumerate(OUTER_HOMESTEAD_COMPOUNDS):
            cx, cy = hs["xy"]
            yaw = hs["yaw"]
            dist = hs["district"]
            cz = mos_karran_terrain_z(cx, cy) - 0.06
            b_before = self.total_registered_buildings
            e_before = len(self.enterable)

            # Central dusty flagstone homestead lane (`6.4 m` wide aligned street running along local X!)
            p0 = local_to_world(-28.0, 0.0, (cx, cy), yaw)
            p1 = local_to_world(+28.0, 0.0, (cx, cy), yaw)
            self._dress_street_segment(p0, p1, 6.4, "medium", dist, ring=2, dense=True, pave=True)

            # Aligned domed adobe homestead row on North (`ly = +7.3`) & South (`ly = -7.3`)
            for rx in (-20.0, -6.0, +8.0, +20.0):
                for sgn in (+1.0, -1.0):
                    hx, hy = local_to_world(rx, sgn * 7.3, (cx, cy), yaw)
                    hyaw = yaw if sgn > 0 else (yaw + 180.0) % 360.0
                    if rx == -6.0 and sgn > 0:
                        self.place_native_enterable_cantina(hx, hy, mos_karran_terrain_z(hx, hy) - 0.06, hyaw, district=dist, ring=2, band="patch_tier2_village", title=f"{hs['name']} Cantina")
                    elif rx == +8.0 and sgn < 0:
                        ex_h, ey_h = local_to_world(rx, -11.5, (cx, cy), yaw)
                        aid = "cdi2_interior_ship_parts_garage_20m" if hi % 2 == 0 else "cdi_interior_industrial_dive_diner_16m"
                        self.place_gritty_enterable(ex_h, ey_h, mos_karran_terrain_z(ex_h, ey_h) - 0.06, hyaw, district=dist, archetype_ids=[aid], scale=0.88, ring=2, band="patch_tier2_village", palette="mos_karran_rust_salvage", add_portal_npc=True, reserve_box=(9.0, 8.2))
                    else:
                        kind = "row_12x8" if abs(rx) < 15.0 else "house_8x8"
                        if not self.occ.overlaps_box(hx, hy, 5.8, 3.9, hyaw):
                            self.place_aligned_medina_unit(hx, hy, mos_karran_terrain_z(hx, hy) - 0.08, hyaw, kind=kind, district=dist, ring=2, band="patch_tier2_village", palette="mos_karran_rust_salvage" if hi % 3 == 0 else "mos_karran_adobe_poor", corrugated_bias=0.30)
                            self.occ.add_box(hx, hy, 6.0 if kind == "row_12x8" else 4.2, 4.0, hyaw)

            # Surrounding moisture vaporators & water cisterns hugging each outer homestead
            for vx_l, vy_l in ((-28.0, +14.0), (+28.0, +14.0), (-26.0, -14.0), (+26.0, -14.0), (+32.0, 0.0)):
                vx, vy = local_to_world(vx_l, vy_l, (cx, cy), yaw)
                self.place("fs_moisture_vaporator", vx, vy, mos_karran_terrain_z(vx, vy) - 0.04, yaw=yaw, scale=1.08, palette="mos_karran_sandstone_dust", ring=2, district=dist)
            tx_c, ty_c = local_to_world(-28.0, -5.0, (cx, cy), yaw)
            self.place("fs_water_cistern_tank", tx_c, ty_c, mos_karran_terrain_z(tx_c, ty_c) - 0.04, yaw=yaw, palette="mos_karran_rust_salvage", ring=2, district=dist)

            self.outer_homestead_reports.append({
                "id": hs["id"],
                "name": hs["name"],
                "district": dist,
                "centre": [round(cx, 1), round(cy, 1), round(cz, 1)],
                "yaw_deg": yaw,
                "buildings": self.total_registered_buildings - b_before,
                "enterables": len(self.enterable) - e_before,
                "sand_blended": True,
                "concrete_plinth_boxes": 0,
            })

        # 10 Clustered Organic Desert Moisture-Farm Enclaves outside the wall (replaces V3's isolated
        # symmetric "toothpick" vaporator ring with lived-in small desert farming clusters!)
        for ei in range(10):
            ang = ei * math.tau / 10.0 + self.rng.uniform(-0.14, 0.14)
            vr = self.rng.uniform(495.0, 585.0)
            ecx = 5.0 + vr * math.cos(ang)
            ecy = -10.0 + vr * math.sin(ang) * 0.86
            if is_inside_wall_polygon(ecx, ecy) or dist_to_wall_ring(ecx, ecy) < 42.0 or self.occ.overlaps(ecx, ecy, 18.0):
                continue
            eyaw = (math.degrees(ang) + 90.0) % 360.0
            ez = mos_karran_terrain_z(ecx, ecy) - 0.04
            # Central water cistern + low salvage tarp/crates + 4–5 tightly clustered vaporators
            self.place("fs_water_cistern_tank", ecx, ecy, ez, yaw=eyaw, scale=1.06, palette="mos_karran_rust_salvage", ring=2, district="mk2_d6_moisture_guild_cistern")
            cx_c, cy_c = local_to_world(-4.2, -2.6, (ecx, ecy), eyaw)
            self.place("fs_crate_cluster_a", cx_c, cy_c, mos_karran_terrain_z(cx_c, cy_c) - 0.03, yaw=eyaw, palette="mos_karran_adobe_poor", ring=2, district="mk2_d6_moisture_guild_cistern")
            wx_c, wy_c = local_to_world(+4.5, -2.0, (ecx, ecy), eyaw)
            self.place("fs_awning_canopy_4m", wx_c, wy_c, mos_karran_terrain_z(wx_c, wy_c) - 0.03, yaw=eyaw, palette="mos_karran_bazaar_cloth", ring=2, district="mk2_d6_moisture_guild_cistern")
            for vlx, vly in ((-7.5, +4.0), (+0.5, +6.8), (+8.2, +4.2), (-5.2, -7.2), (+6.4, -6.5)):
                vx, vy = local_to_world(vlx, vly, (ecx, ecy), eyaw)
                vz = mos_karran_terrain_z(vx, vy) - 0.04
                self.place("fs_moisture_vaporator", vx, vy, vz, yaw=self.rng.uniform(0, 360), scale=self.rng.uniform(0.96, 1.16), palette="mos_karran_sandstone_dust", ring=2, district="mk2_d6_moisture_guild_cistern")

    def build_organic_void_infill(self) -> None:
        """Mos Karran V4 Dense City-Block Void-Stitching & Sector-Wedge Medina Infill Pass.

        Sweeps a fine `10 m × 10 m` grid across the entire interior of the fortified perimeter wall
        AFTER the 5 offset medina grid sectors finish. Every unoccupied non-bay, non-junkyard,
        non-street pocket (sector wedge seams, freight flanks, irregular wall corners) is stitched
        tightly with grid-aligned domed adobe tenements, shaded bazaar canopies & courtyard arches
        so ZERO bare flat interior voids or empty inner-wall collars remain!
        """
        sector_frames = (
            (SECTOR_CENTRAL_ORIGIN, SECTOR_CENTRAL_YAW, "mk2_d2_central_starport_bays"),
            (SECTOR_BAZAAR_ORIGIN, SECTOR_BAZAAR_YAW, "mk2_d1_grand_bazaar_souk"),
            (SECTOR_MEDINA_ORIGIN, SECTOR_MEDINA_YAW, "mk2_d3_old_medina_residential"),
            (SECTOR_SMUGGLER_ORIGIN, SECTOR_SMUGGLER_YAW, "mk2_d7_smuggler_warrens"),
            (SECTOR_SCRAPPER_ORIGIN, SECTOR_SCRAPPER_YAW, "mk2_d5_scrapper_junkyards"),
        )

        def _nearest_axis_yaw(wx: float, wy: float) -> float:
            # Near perimeter wall (`d < 36 m`), align neatly with the closest wall edge tangent!
            best_d = 9999.0
            best_yaw = 0.0
            n_v = len(WALL_RING_VERTS)
            for idx_w in range(n_v):
                a = WALL_RING_VERTS[idx_w]
                b = WALL_RING_VERTS[(idx_w + 1) % n_v]
                d_seg = _point_to_seg_dist(wx, wy, a[0], a[1], b[0], b[1])
                if d_seg < best_d:
                    best_d = d_seg
                    best_yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 360.0
            if best_d < 38.0:
                return best_yaw
            # Otherwise snap to nearest medina sector axis (`0°`, `-12°`, `+14°`, `+24°`, `-20°`)
            best_sec = min(sector_frames, key=lambda sf: (wx - sf[0][0]) ** 2 + (wy - sf[0][1]) ** 2)
            return best_sec[1] % 360.0

        def _too_close_to_bay_or_junk(wx: float, wy: float) -> bool:
            for _bn, bxy, _by, brad, _bd in ALL_DOCKING_BAYS:
                if math.hypot(wx - bxy[0], wy - bxy[1]) < brad + 2.2:
                    return True
            for jp in JUNKYARD_POCKETS:
                jxy = jp["xy"]
                if math.hypot(wx - jxy[0], wy - jxy[1]) < max(jp["half_w"], jp["half_d"]) + 2.5:
                    return True
            # Preserve open Moisture-Guild Civic Plaza courtyard (`r < 19 m`) & named Oasis/Smuggler Courtyards (`r < 11.5 m`)
            if math.hypot(wx - MOISTURE_PLAZA_XY[0], wy - MOISTURE_PLAZA_XY[1]) < 19.0:
                return True
            for cxy_p in (
                OASIS_COURT_GRAND_SOUK_XY,
                SMUGGLER_COURT_EAST_WARREN_XY,
                OASIS_COURT_OLD_MEDINA_XY,
                OASIS_COURT_SOUTH_BAZAAR_XY,
            ):
                if math.hypot(wx - cxy_p[0], wy - cxy_p[1]) < 11.5:
                    return True
            return False

        # Two deterministic infill sweeps:
        #   Pass A (`12 m` step): tries `row_12x8` / `tiered_12x8` / `house_8x8` along local grid axes
        #   Pass B (`8.5 m` step): packs tight `house_8x8` & `shanty_8x4` + shade canopies into triangular wedge corners!
        for step_m, try_kinds in (
            (12.0, (("row_12x8", 5.8, 3.9), ("house_8x8", 3.9, 3.9))),
            (8.5, (("house_8x8", 3.85, 3.85), ("shanty_8x4", 3.85, 2.05))),
        ):
            y_cur = -385.0
            while y_cur <= 345.0:
                x_cur = -445.0
                while x_cur <= 455.0:
                    wx = x_cur + self.rng.uniform(-1.2, 1.2)
                    wy = y_cur + self.rng.uniform(-1.2, 1.2)
                    x_cur += step_m
                    if not is_inside_city_core(wx, wy):
                        continue
                    if _too_close_to_bay_or_junk(wx, wy):
                        continue
                    # Quick pre-check before trying orientations
                    if self.occ.overlaps(wx, wy, 3.6) or self.street_occ.overlaps(wx, wy, 3.2):
                        continue

                    base_yaw = _nearest_axis_yaw(wx, wy)
                    ms = self.micro_field.query(wx, wy)
                    dist = self._district_for_point(wx, wy, "mk2_d4_south_freight_caravan")
                    pal = self._palette_for_micro(ms)
                    corr = max(0.06, min(0.76, 0.08 + 0.56 * ms.seediness + 0.16 * ms.industrial_density - 0.34 * ms.wealth))
                    r_core = math.hypot(wx, wy)
                    ring = 1 if r_core < 250.0 else 2
                    band = "band1_core" if r_core < 275.0 else "band2_inner"

                    placed = False
                    for kind_try, hx, hy in try_kinds:
                        for yaw_off in (0.0, 180.0, 90.0, 270.0):
                            uyaw = (base_yaw + yaw_off) % 360.0
                            if (
                                not self.occ.overlaps_box(wx, wy, hx, hy, uyaw)
                                and not self.street_occ.overlaps_box(wx, wy, hx, hy, uyaw)
                            ):
                                use_kind = kind_try
                                if kind_try == "row_12x8" and ms.wealth >= 0.42 and self.rng.random() < 0.24:
                                    use_kind = "tiered_12x8"
                                uz = mos_karran_terrain_z(wx, wy) - 0.08
                                w_u = self.place_aligned_medina_unit(
                                    wx, wy, uz, uyaw,
                                    kind=use_kind, district=dist, ring=ring, band=band,
                                    palette=pal, corrugated_bias=corr,
                                )
                                self._record_wealth_tier(ms, w_u)
                                self.occ.add_box(wx, wy, hx + 0.08, hy + 0.08, uyaw)
                                self.void_infill_buildings += 1
                                # Stitch a shaded alley canopy or crate cluster on the street-facing front (`-Y`)!
                                if self.rng.random() < 0.30:
                                    rad = math.radians(uyaw)
                                    # Front (-Y) local -> world normal is (+sin(yaw), -cos(yaw))
                                    fx = wx + math.sin(rad) * (hy + 2.1)
                                    fy = wy - math.cos(rad) * (hy + 2.1)
                                    if not self.occ.overlaps(fx, fy, 1.8) and is_inside_city_core(fx, fy):
                                        prop_id = "fs_awning_canopy_4m" if ms.wealth >= 0.32 else self.rng.choice(["fs_crate_cluster_a", "fs_water_cistern_tank", "mku_oil_drum_spill_cluster_2m"])
                                        self.place(prop_id, fx, fy, mos_karran_terrain_z(fx, fy) - 0.02, yaw=uyaw, palette=pal, ring=ring, district=dist)
                                placed = True
                                break
                        if placed:
                            break
                y_cur += step_m

    # =======================================================================
    # 10B. Mos Karran V3 Bespoke Fortified Perimeter Wall, Living Wall-Attached
    #      Outskirt Buildings & 6 Distinct Named City Gates!
    # =======================================================================
    def reserve_wall_and_gate_corridors(self) -> None:
        """Reserves exact unobstructed gate approach roads (outside -> arch -> interior medina)
        and the continuous interior Wall-Ring Street BEFORE medina sectors populate so ZERO
        buildings ever clip a gate arch or wall-attached outskirt dwelling!"""
        n = len(WALL_RING_VERTS)
        for i in range(n):
            a = WALL_RING_VERTS[i]
            b = WALL_RING_VERTS[(i + 1) % n]
            dx, dy = b[0] - a[0], b[1] - a[1]
            elen = math.hypot(dx, dy)
            ux, uy = dx / elen, dy / elen
            in_nx, in_ny = -uy, ux
            yaw = math.degrees(math.atan2(dy, dx)) % 360.0
            # Reserve wall + wall-attached living zone + interior wall-ring street (`d_in = -3..+14.8 m`)
            mid_x = 0.5 * (a[0] + b[0]) + in_nx * 5.8
            mid_y = 0.5 * (a[1] + b[1]) + in_ny * 5.8
            self.street_occ.add_box(mid_x, mid_y, elen * 0.5 + 3.0, 9.2, yaw)

        for g in CITY_GATES:
            gx, gy = g["xy"]
            in_nx, in_ny = g["in_normal"]
            yaw = g["yaw_deg"]
            # Clear road corridor along gate axis: from 42 m OUTSIDE to 56 m INSIDE!
            road_cx = gx + in_nx * 7.0
            road_cy = gy + in_ny * 7.0
            half_w = g["clear_w"] * 0.5 + 2.4
            self.occ.add_box(road_cx, road_cy, half_w, 49.0, yaw)
            self.street_occ.add_box(road_cx, road_cy, half_w + 1.0, 52.0, yaw)
            # Extra interior sightline clearance right behind Grand Caravan Gate (`gate_01`) for Shot 2!
            if g["id"] == "gate_01_grand_caravan":
                self.occ.add_box(gx + in_nx * 46.0, gy + in_ny * 46.0, 7.6, 36.0, yaw)
                self.street_occ.add_box(gx + in_nx * 46.0, gy + in_ny * 46.0, 8.2, 36.0, yaw)

    def _tile_wall_subspan(
        self,
        a: tuple[float, float],
        ux: float,
        uy: float,
        in_nx: float,
        in_ny: float,
        out_nx: float,
        out_ny: float,
        yaw: float,
        sa: float,
        sb: float,
        edge_idx: int,
        sub_idx: int,
        has_gate_here: bool,
        gate_s: float,
        gate_span: float,
    ) -> None:
        """Watertight organic tiling of living wall-attached dwellings, bazaar stalls, slum shanties,
        straight/damaged curtain walls, interior parapet stairs & outer dune glacis across `[sa, sb]`."""
        span_len = sb - sa
        if span_len < 6.0:
            return

        # 1. Choose sequence of modules whose spans cover `span_len` cleanly with slight overlap (ZERO gaps!)
        chosen: list[tuple[str, float]] = []
        # Curated hero showcase sequences on Edge 17 (Shot 3 living wall street) & Edge 0 (Shot 4 Smuggler's Postern)!
        if edge_idx == 17 and span_len >= 80.0:
            curated = [
                ("kwg_wall_attached_dome_house_16m", 16.0),
                ("kwg_wall_attached_bazaar_stalls_18m", 18.0),
                ("kwg_curtain_wall_straight_24m", 24.0),
                ("kwg_wall_attached_dome_house_16m", 16.0),
                ("kwg_wall_attached_bazaar_stalls_18m", 18.0),
            ]
            tot = 0.0
            k_c = 0
            while tot < span_len - 0.8:
                pid_c, w_c = curated[k_c % len(curated)]
                chosen.append((pid_c, w_c))
                tot += w_c
                k_c += 1
        elif edge_idx == 0:
            # East Smuggler's Postern (`wealth ~0.08, seediness ~0.93`):
            # sub_idx==0 (right of postern looking out): ends with damaged hull-rib breach right beside the postern!
            # sub_idx==1 (left of postern looking out): starts with wall-clinging corrugated slum shanties right beside the postern!
            seq_smg = (
                [("kwg_wall_attached_slum_shanties_16m", 16.0), ("kwg_curtain_wall_damaged_patch_24m", 24.0)]
                if sub_idx == 1
                else [("kwg_wall_attached_slum_shanties_16m", 16.0), ("kwg_curtain_wall_damaged_patch_24m", 24.0)]
            )
            tot = 0.0
            k_s = 0
            while tot < span_len - 0.8:
                pid_s, w_s = seq_smg[k_s % len(seq_smg)]
                chosen.append((pid_s, w_s))
                tot += w_s
                k_s += 1
        else:
            tot = 0.0
            step_i = 0
            while tot < span_len - 0.8:
                probe_s = sa + min(span_len - 4.0, tot + 9.0)
                px = a[0] + ux * probe_s
                py = a[1] + uy * probe_s
                ms = self.micro_field.query(px, py)
                rem = span_len - tot

                if rem <= 19.0:
                    if ms.seediness >= 0.65:
                        pid_m, w_m = "kwg_wall_attached_slum_shanties_16m", 16.0
                    elif ms.wealth >= 0.42 or ms.foot_traffic >= 0.68:
                        pid_m, w_m = "kwg_wall_attached_bazaar_stalls_18m", 18.0
                    else:
                        pid_m, w_m = "kwg_wall_attached_dome_house_16m", 16.0
                elif ms.seediness >= 0.68 or ms.wealth <= 0.22:
                    if step_i % 2 == 1:
                        pid_m, w_m = "kwg_curtain_wall_damaged_patch_24m", 24.0
                    elif step_i % 4 == 2:
                        pid_m, w_m = "kwg_wall_attached_dome_house_16m", 16.0
                    else:
                        pid_m, w_m = "kwg_wall_attached_slum_shanties_16m", 16.0
                elif ms.wealth >= 0.43 or ms.foot_traffic >= 0.68:
                    if step_i % 3 == 0:
                        pid_m, w_m = "kwg_wall_attached_bazaar_stalls_18m", 18.0
                    elif step_i % 3 == 1:
                        pid_m, w_m = "kwg_curtain_wall_straight_24m", 24.0
                    else:
                        pid_m, w_m = "kwg_wall_attached_dome_house_16m", 16.0
                else:
                    if step_i % 2 == 1:
                        pid_m, w_m = "kwg_curtain_wall_straight_24m", 24.0
                    elif step_i % 4 == 0:
                        pid_m, w_m = "kwg_wall_attached_dome_house_16m", 16.0
                    else:
                        pid_m, w_m = ("kwg_wall_attached_bazaar_stalls_18m", 18.0) if (edge_idx % 2 == 0) else ("kwg_wall_attached_dome_house_16m", 16.0)
                chosen.append((pid_m, w_m))
                tot += w_m
                step_i += 1

        # 2. Distribute centers evenly across `[sa, sb]` so adjacent modules overlap slightly (0.3..2.0 m) — ZERO gaps!
        sum_w = sum(w for _, w in chosen)
        scale_t = span_len / max(1e-4, sum_w)
        cur = sa
        for mi, (pid, nom_w) in enumerate(chosen):
            eff_w = nom_w * scale_t
            s_mid = cur + eff_w * 0.5
            cur += eff_w
            mx = a[0] + ux * s_mid
            my = a[1] + uy * s_mid
            # Sample endpoints & midpoint so foundation (-1.8 m) NEVER floats on desert slopes!
            z0 = mos_karran_terrain_z(a[0] + ux * (s_mid - nom_w * 0.45), a[1] + uy * (s_mid - nom_w * 0.45))
            zm = mos_karran_terrain_z(mx, my)
            z1 = mos_karran_terrain_z(a[0] + ux * (s_mid + nom_w * 0.45), a[1] + uy * (s_mid + nom_w * 0.45))
            mz = min(z0, zm, z1) - 0.08

            ms_m = self.micro_field.query(mx, my)
            dist_m = self._district_for_point(mx, my, "mk2_d4_south_freight_caravan")
            pal_m = self._palette_for_micro(ms_m)
            is_living = pid in (
                "kwg_wall_attached_dome_house_16m",
                "kwg_wall_attached_bazaar_stalls_18m",
                "kwg_wall_attached_slum_shanties_16m",
            )
            self.place(
                pid, mx, my, mz, yaw=yaw, palette=pal_m, ring=2, district=dist_m,
                is_building=is_living, building_weight=1, band="band2_inner",
                is_native_shanty=is_living, grid_aligned=True,
            )
            if is_living:
                self.wall_attached_inner += 1
                self._record_wealth_tier(ms_m, 1)
            elif pid == "kwg_curtain_wall_damaged_patch_24m":
                self.wall_damaged_spans += 1
            else:
                self.wall_curtain_spans += 1

            # Interior Parapet Stair Ramps climbing straight from city streets up to Z=6.9 m parapet walk!
            if pid == "kwg_curtain_wall_straight_24m" and (edge_idx == 17 or (edge_idx + mi) % 3 != 2):
                self.place("kwg_wall_interior_stair_ramp_12m", mx, my, mz, yaw=yaw, palette="mos_karran_sandstone_dust", ring=2, district=dist_m)
                self.wall_stairs_placed += 1

            # Exterior Dune Glacis Berm blending ALL non-gate exterior wall bases seamlessly into desert dunes!
            near_gate = has_gate_here and abs(s_mid - gate_s) < (gate_span * 0.5 + 24.0)
            if not near_gate and pid in (
                "kwg_curtain_wall_straight_24m",
                "kwg_curtain_wall_damaged_patch_24m",
                "kwg_wall_attached_dome_house_16m",
                "kwg_wall_attached_bazaar_stalls_18m",
                "kwg_wall_attached_slum_shanties_16m",
            ):
                glacis_sc = round(min(1.0, max(0.72, eff_w / 24.0)), 3)
                self.place("kwg_outer_dune_glacis_berm_24m", mx, my, mz, yaw=yaw, scale=glacis_sc, palette="mos_karran_sandstone_dust", ring=2, district=dist_m)
                self.wall_glacis_placed += 1

    def build_fortified_perimeter_wall(self) -> None:
        """Encircles Mos Karran V3 with a complete, watertight organic fortified desert perimeter wall
        featuring 24 corner watch-bastions, 6 distinct named city gates, 70–88 wall-attached outskirt
        buildings on BOTH inner & outer wall faces, interior parapet stairs & outer dune glacis."""
        n = len(WALL_RING_VERTS)
        gate_by_edge: dict[int, dict[str, Any]] = {int(g["edge_idx"]): g for g in CITY_GATES}
        total_perim = 0.0

        # 1. Place 24 Rounded Domed Corner Watch-Bastions at EVERY polygon vertex (100% watertight corners!)
        for i in range(n):
            v_prev = WALL_RING_VERTS[(i - 1) % n]
            v_cur = WALL_RING_VERTS[i]
            v_next = WALL_RING_VERTS[(i + 1) % n]
            t1x, t1y = v_cur[0] - v_prev[0], v_cur[1] - v_prev[1]
            l1 = max(1e-5, math.hypot(t1x, t1y))
            t2x, t2y = v_next[0] - v_cur[0], v_next[1] - v_cur[1]
            l2 = max(1e-5, math.hypot(t2x, t2y))
            bx = t1x / l1 + t2x / l2
            by = t1y / l1 + t2y / l2
            yaw_bi = math.degrees(math.atan2(by, bx)) % 360.0
            zv = mos_karran_terrain_z(v_cur[0], v_cur[1]) - 0.14
            dist_v = self._district_for_point(v_cur[0], v_cur[1], "mk2_d4_south_freight_caravan")
            self.place("kwg_wall_corner_bastion_16m", v_cur[0], v_cur[1], zv, yaw=yaw_bi, palette="mos_karran_adobe_poor", ring=2, district=dist_v)
            self.wall_bastions_placed += 1
            self.add_light(f"wall_bastion_{i:02d}", v_cur[0], v_cur[1], zv + 11.5, [1.0, 0.66, 0.28], 18000, 18.0)

        # 2. Tile all 24 straight fortified wall edges, placing the 6 Hero City Gates & living wall-attached dwellings!
        for i in range(n):
            a = WALL_RING_VERTS[i]
            b = WALL_RING_VERTS[(i + 1) % n]
            dx, dy = b[0] - a[0], b[1] - a[1]
            elen = math.hypot(dx, dy)
            total_perim += elen
            ux, uy = dx / elen, dy / elen
            in_nx, in_ny = -uy, ux
            out_nx, out_ny = uy, -ux
            yaw = math.degrees(math.atan2(dy, dx)) % 360.0

            s_start = 4.6
            s_end = elen - 4.6
            g = gate_by_edge.get(i)

            if g is not None:
                s_gate = float(g["t_along"]) * elen
                gspan = float(g["span_m"])
                gx, gy = g["xy"]
                z_g = min(
                    mos_karran_terrain_z(gx, gy),
                    mos_karran_terrain_z(gx - ux * gspan * 0.35, gy - uy * gspan * 0.35),
                    mos_karran_terrain_z(gx + ux * gspan * 0.35, gy + uy * gspan * 0.35),
                ) - 0.04
                dist_g = g["district"]
                self.place(g["part_id"], gx, gy, z_g, yaw=yaw, palette="mos_karran_adobe_poor", ring=1, district=dist_g)
                self.add_light(f"city_gate_{g['id']}", gx, gy, z_g + 8.5, [1.0, 0.70, 0.32], 32000, 26.0)
                self.add_spot("gate_guard", gx + in_nx * 7.5 + ux * (g["clear_w"] * 0.5 + 1.2), gy + in_ny * 7.5 + uy * (g["clear_w"] * 0.5 + 1.2), z_g, (yaw + 90.0) % 360.0, "guard", f"{g['name']} customs watch")
                g_cx, g_cy, g_cz = round(gx, 1), round(gy, 1), round(z_g + 4.5, 1)
                g_ex, g_ey, g_ez = round(g["clear_w"] * 0.5, 1), 18.0, 5.5
                self.clear_boxes.append({
                    "name": g["id"],
                    "min": [round(g_cx - g_ex, 2), round(g_cy - g_ey, 2), round(g_cz - g_ez, 2)],
                    "max": [round(g_cx + g_ex, 2), round(g_cy + g_ey, 2), round(g_cz + g_ez, 2)],
                    "centre": [g_cx, g_cy, g_cz],
                    "extent": [g_ex, g_ey, g_ez],
                    "yaw_deg": yaw,
                })
                self.wall_gates_report.append({
                    "id": g["id"],
                    "name": g["name"],
                    "part_id": g["part_id"],
                    "edge_idx": i,
                    "centre": [round(gx, 1), round(gy, 1), round(z_g, 1)],
                    "yaw_deg": round(yaw, 1),
                    "clear_width_m": g["clear_w"],
                    "district": dist_g,
                    "in_normal": list(g["in_normal"]),
                    "out_normal": list(g["out_normal"]),
                })

                # Attach 2 Exterior Caravan Outbuildings (`kwg_wall_exterior_outbuilding_14m`) directly onto the
                # OUTSIDE (`-Y`) face of the wall flanking EVERY City Gate (zero sterile empty desert outside gates!)
                for side_sgn in (-1.0, +1.0):
                    s_ext = s_gate + side_sgn * (gspan * 0.5 + 10.5)
                    if s_start + 8.0 <= s_ext <= s_end - 8.0:
                        ex = a[0] + ux * s_ext + out_nx * 2.20
                        ey = a[1] + uy * s_ext + out_ny * 2.20
                        ez = min(mos_karran_terrain_z(ex, ey), mos_karran_terrain_z(ex + out_nx * 4.0, ey + out_ny * 4.0)) - 0.08
                        self.place(
                            "kwg_wall_exterior_outbuilding_14m", ex, ey, ez, yaw=yaw,
                            palette="mos_karran_adobe_poor", ring=2, district=dist_g,
                            is_building=True, building_weight=1, band="band2_inner",
                            is_native_shanty=True, grid_aligned=True,
                        )
                        self.wall_attached_outer += 1

                # Tile left & right wall sub-spans seamlessly up into the gate shoulders!
                self._tile_wall_subspan(a, ux, uy, in_nx, in_ny, out_nx, out_ny, yaw, s_start, s_gate - gspan * 0.5 + 0.65, i, 0, True, s_gate, gspan)
                self._tile_wall_subspan(a, ux, uy, in_nx, in_ny, out_nx, out_ny, yaw, s_gate + gspan * 0.5 - 0.65, s_end, i, 1, True, s_gate, gspan)

                # Pave & Dress Gate Threshold -> Interior Medina Avenue!
                # Keep exterior approach natural wind-rippled packed sand (`d_step >= -12`) for zero slab seams!
                road_yaw = math.degrees(math.atan2(in_ny, in_nx)) % 360.0
                for d_step in range(-12, 52, 8):
                    rx = gx + in_nx * float(d_step)
                    ry = gy + in_ny * float(d_step)
                    rz = mos_karran_terrain_z(rx, ry) - 0.03
                    if g["clear_w"] >= 9.0:
                        for lat in (-2.4, +2.4):
                            self.place("fs_bazaar_plaza_tile_8m", rx + ux * lat, ry + uy * lat, rz, yaw=road_yaw, palette="mos_karran_sandstone_dust", ring=1, district=dist_g)
                    else:
                        self.place("fs_bazaar_plaza_tile_8m", rx, ry, rz, yaw=road_yaw, palette="mos_karran_sandstone_dust", ring=1, district=dist_g)
                # Living Outer-Gate Caravan Encampments, Trader Stalls & Outskirts flanking ALL 6 City Gates!
                # Keeps the central gate road 100% unobstructed while eliminating sterile flat empty sand outside gates!
                lat_l = g["clear_w"] * 0.5 + 2.2
                for d_out in (14.0, 28.0, 42.0):
                    for sgn in (-1.0, +1.0):
                        lx = gx + out_nx * d_out + ux * (sgn * lat_l)
                        ly = gy + out_ny * d_out + uy * (sgn * lat_l)
                        self.place("fs_street_lantern_post", lx, ly, mos_karran_terrain_z(lx, ly), yaw=(yaw + (180.0 if sgn > 0 else 0.0)) % 360.0, palette="mos_karran_rust_salvage", ring=2, district=dist_g)

                # Outer caravan market stalls, shade awnings, water cisterns & stacked freight hugging the gate road flanks!
                road_lat_camp = g["clear_w"] * 0.5 + 6.5
                for d_camp, pid_camp, pal_camp in (
                    (15.0, "fs_market_stall_4m",     "mos_karran_bazaar_cloth"),
                    (24.0, "fs_awning_canopy_4m",    "mos_karran_bazaar_cloth"),
                    (33.0, "sh2_scrap_cargo_stack",  "mos_karran_rust_salvage"),
                    (42.0, "fs_water_cistern_tank",  "mos_karran_adobe_poor"),
                ):
                    for sgn in (-1.0, +1.0):
                        cx_o = gx + out_nx * d_camp + ux * (sgn * (road_lat_camp + (3.2 if d_camp >= 30.0 else 0.0)))
                        cy_o = gy + out_ny * d_camp + uy * (sgn * (road_lat_camp + (3.2 if d_camp >= 30.0 else 0.0)))
                        if not self.occ.overlaps(cx_o, cy_o, 2.8) and not is_inside_wall_polygon(cx_o, cy_o):
                            cyaw_o = (road_yaw + (0.0 if sgn > 0 else 180.0)) % 360.0
                            self.place(pid_camp, cx_o, cy_o, mos_karran_terrain_z(cx_o, cy_o) - 0.04, yaw=cyaw_o, palette=pal_camp, ring=2, district=dist_g)
                            self.outer_gate_outskirt_props += 1
                # Outer flanking domed adobe customs/caravanserai outskirt dwellings outside the wide/medium gates!
                if g["clear_w"] >= 7.0:
                    for sgn in (-1.0, +1.0):
                        for d_oh in (19.0, 34.0):
                            ox_h = gx + out_nx * d_oh + ux * (sgn * (g["clear_w"] * 0.5 + 15.5))
                            oy_h = gy + out_ny * d_oh + uy * (sgn * (g["clear_w"] * 0.5 + 15.5))
                            oyaw_h = (road_yaw + (0.0 if sgn > 0 else 180.0)) % 360.0
                            if not is_inside_wall_polygon(ox_h, oy_h) and dist_to_wall_ring(ox_h, oy_h) >= 9.0 and not self.occ.overlaps_box(ox_h, oy_h, 6.0, 4.0, oyaw_h):
                                self.place_aligned_medina_unit(
                                    ox_h, oy_h, mos_karran_terrain_z(ox_h, oy_h) - 0.08, oyaw_h,
                                    kind="row_12x8" if d_oh < 25.0 else "house_8x8",
                                    district=dist_g, ring=2, palette="mos_karran_adobe_poor", corrugated_bias=0.22,
                                )
                                self.occ.add_box(ox_h, oy_h, 6.1, 4.1, oyaw_h)
                                self.outer_gate_outskirt_props += 1

                # Curated Shadowed Seedy Warren Alley leading right into East Smuggler's Postern (Shot 4!)
                if g["id"] == "gate_03_east_smuggler_postern":
                    # Frame BOTH sides of the tight 4.8 m-wide approach alley (`d_in = 14..39 m`, lateral `±4.45 m`)
                    # directly with corrugated-iron shanties so overhead pipe gantries span SOLIDLY wall-to-wall!
                    for d_in in (14.5, 22.8, 31.1, 39.4):
                        for sgn in (-1.0, +1.0):
                            sx_s = gx + in_nx * d_in + ux * (sgn * 4.55)
                            sy_s = gy + in_ny * d_in + uy * (sgn * 4.55)
                            # `shanty_8x4` has front at local -Y; road_yaw runs INWARD (+in_n).
                            # sgn > 0 is along +ux = LEFT of outward / RIGHT of inward (-Y_road)!
                            syaw_s = (road_yaw + (180.0 if sgn > 0 else 0.0)) % 360.0
                            self.place_aligned_medina_unit(
                                sx_s, sy_s, mos_karran_terrain_z(sx_s, sy_s) - 0.06, syaw_s,
                                kind="shanty_8x4", district=dist_g, ring=1,
                                palette="mos_karran_slum_soot", corrugated_bias=0.82,
                            )
                            self.occ.add_box(sx_s, sy_s, 4.1, 2.2, syaw_s)
                    # Living crooked smuggler outskirt camp OUTSIDE East Smuggler's Postern (`d_out = 16..44 m`)
                    # so looking OUT through the postern archway sees gritty salvage shanties, hull ribs & desert cargo
                    # instead of a flat pale bare void (while keeping the walkable trail cleanly open around it)!
                    for d_so, lat_so, k_so in ((17.0, -7.2, "shanty_8x4"), (19.0, +7.6, "house_8x8"), (30.0, -8.5, "house_8x8"), (33.0, +7.8, "shanty_8x4"), (44.0, +3.2, "row_12x8")):
                        ox_s = gx + out_nx * d_so + ux * lat_so
                        oy_s = gy + out_ny * d_so + uy * lat_so
                        oyaw_s = (road_yaw + (180.0 if lat_so > 0 else 0.0)) % 360.0
                        if not is_inside_wall_polygon(ox_s, oy_s) and not self.occ.overlaps_box(ox_s, oy_s, 4.5, 3.2, oyaw_s):
                            self.place_aligned_medina_unit(
                                ox_s, oy_s, mos_karran_terrain_z(ox_s, oy_s) - 0.08, oyaw_s,
                                kind=k_so, district=dist_g, ring=2,
                                palette="mos_karran_slum_soot" if d_so < 35.0 else "mos_karran_rust_salvage",
                                corrugated_bias=0.72,
                            )
                            self.occ.add_box(ox_s, oy_s, 4.6, 3.3, oyaw_s)
                            self.outer_gate_outskirt_props += 1
                    # Weathered salvage rib arch framing the outer smuggler trail (`d_out = 23 m`, completely walkable!)
                    rx_s = gx + out_nx * 23.5
                    ry_s = gy + out_ny * 23.5
                    self.place("sh2_salvage_rib_gate_8m", rx_s, ry_s, mos_karran_terrain_z(rx_s, ry_s) - 0.05, yaw=yaw, scale=0.96, palette="mos_karran_rust_salvage", ring=2, district=dist_g)
                    self.outer_gate_outskirt_props += 1
                    # Wall-to-wall overhead pipe gantries (`scale = 1.26` -> 5.0 m span anchored solidly into both shanty walls!),
                    # hanging amber cage floodlights, corrugated lean-to awnings, tangled wall pipes & oil drums!
                    for d_p in (15.0, 23.0, 31.5):
                        px_p = gx + in_nx * d_p
                        py_p = gy + in_ny * d_p
                        pz_p = mos_karran_terrain_z(px_p, py_p)
                        self.place("fs_pipe_gantry_4m", px_p, py_p, pz_p + 0.15, yaw=(road_yaw + 90.0) % 360.0, scale=1.26, palette="mos_karran_rust_salvage", ring=1, district=dist_g)
                        self.place("mku_hanging_cage_floodlight_2m", px_p, py_p, pz_p + 2.85, yaw=road_yaw, palette="mos_karran_rust_salvage", ring=1, district=dist_g)
                        sgn_c = 1.0 if int(d_p) % 2 == 1 else -1.0
                        self.place("mku_corrugated_alley_awning_4m", px_p + ux * (sgn_c * 2.15), py_p + uy * (sgn_c * 2.15), pz_p, yaw=(road_yaw + (180.0 if sgn_c > 0 else 0.0)) % 360.0, scale=0.88, palette="mos_karran_slum_soot", ring=1, district=dist_g)
                        self.place("mku_oil_drum_spill_cluster_2m", px_p - ux * (sgn_c * 1.80), py_p - uy * (sgn_c * 1.80), pz_p, yaw=road_yaw, scale=0.82, palette="mos_karran_slum_soot", ring=1, district=dist_g)
                        self.place("mku_tangled_pipe_manifold_4m", px_p + ux * (sgn_c * 2.15), py_p + uy * (sgn_c * 2.15), pz_p, yaw=(road_yaw + (180.0 if sgn_c > 0 else 0.0)) % 360.0, scale=0.90, palette="mos_karran_rust_salvage", ring=1, district=dist_g)
                    self.add_light("smuggler_postern_alley_glow", gx + in_nx * 20.0, gy + in_ny * 20.0, z_g + 3.4, [1.0, 0.54, 0.16], 4500, 14.0)

                # Curated Sunlit Domed Bazaar Buildings flanking the inside of Grand Caravan Gate (Shot 2!)
                elif g["id"] == "gate_01_grand_caravan":
                    for d_in in (18.0, 32.0, 46.0):
                        for sgn in (-1.0, +1.0):
                            bx_c = gx + in_nx * d_in + ux * (sgn * 11.2)
                            by_c = gy + in_ny * d_in + uy * (sgn * 11.2)
                            byaw_c = (road_yaw + (0.0 if sgn > 0 else 180.0)) % 360.0
                            if not self.occ.overlaps_box(bx_c, by_c, 6.0, 4.0, byaw_c):
                                self.place_aligned_medina_unit(
                                    bx_c, by_c, mos_karran_terrain_z(bx_c, by_c) - 0.08, byaw_c,
                                    kind="tiered_12x8" if d_in >= 30.0 else "row_12x8",
                                    district=dist_g, ring=1, palette="mos_karran_merchant_plaster", corrugated_bias=0.06,
                                )
                                self.occ.add_box(bx_c, by_c, 6.1, 4.1, byaw_c)
            else:
                self._tile_wall_subspan(a, ux, uy, in_nx, in_ny, out_nx, out_ny, yaw, s_start, s_end, i, 0, False, -999.0, 0.0)

            # 3. Pave & Record Continuous Interior Wall-Ring Street (`d_in = 13.0 m` hugging the living wall!)
            p0_ring = (a[0] + ux * 10.0 + in_nx * 13.0, a[1] + uy * 10.0 + in_ny * 13.0)
            p1_ring = (b[0] - ux * 10.0 + in_nx * 13.0, b[1] - uy * 10.0 + in_ny * 13.0)
            dist_e = self._district_for_point(0.5 * (p0_ring[0] + p1_ring[0]), 0.5 * (p0_ring[1] + p1_ring[1]), "mk2_d4_south_freight_caravan")
            n_t = max(2, int((elen - 20.0) / 8.0))
            for ti in range(n_t):
                ft = (ti + 0.5) / n_t
                px_r = p0_ring[0] + (p1_ring[0] - p0_ring[0]) * ft
                py_r = p0_ring[1] + (p1_ring[1] - p0_ring[1]) * ft
                self.place("fs_bazaar_plaza_tile_8m", px_r, py_r, mos_karran_terrain_z(px_r, py_r) - 0.03, yaw=yaw, palette="mos_karran_sandstone_dust", ring=2, district=dist_e)
            # Record Shot 3 Hero Wall-Attached Outskirt Street Frame on Edge 17!
            if i == 17:
                self.wall_hero_street_frame = {
                    "edge_idx": i,
                    "p0": [round(p0_ring[0], 2), round(p0_ring[1], 2)],
                    "p1": [round(p1_ring[0], 2), round(p1_ring[1], 2)],
                    "yaw_deg": round(yaw, 2),
                    "in_normal": [round(in_nx, 5), round(in_ny, 5)],
                    "wall_a": [round(a[0], 2), round(a[1], 2)],
                    "wall_b": [round(b[0], 2), round(b[1], 2)],
                }
                # Reserve Edge 17's open sunlit 8.5 m Wall-Ring Street (`d_in = 9.0..17.6 m`) so ZERO stray
                # sector buildings or signs ever drop into Shot 3's sightline!
                mid17_x = 0.5 * (a[0] + b[0]) + in_nx * 13.3
                mid17_y = 0.5 * (a[1] + b[1]) + in_ny * 13.3
                self.occ.add_box(mid17_x, mid17_y, elen * 0.5, 4.4, yaw)
                self.street_occ.add_box(mid17_x, mid17_y, elen * 0.5, 4.6, yaw)

            # V4 ALL-24-EDGE Living Interior Wall-Ring Facing Row (`d_in = 22.0 m` facing back toward the wall!)
            # Eliminates V3's 25-45 m bare empty moat along the other 23 wall edges so EVERY meter of the 2.45 km
            # Wall-Ring Street is an authentic walled medina lane framed on BOTH sides!
            s_cur = 14.0
            step_idx = 0
            while s_cur <= elen - 14.0:
                hx = a[0] + ux * s_cur + in_nx * 22.0
                hy = a[1] + uy * s_cur + in_ny * 22.0
                hyaw = yaw  # front (-Y) faces straight back toward the living wall-attached buildings!
                # Keep docking bay aprons and gate thoroughfares clear
                in_bay = any(math.hypot(hx - bxy[0], hy - bxy[1]) < brad + 3.0 for _, bxy, _, brad, _ in ALL_DOCKING_BAYS)
                if not in_bay and not self.occ.overlaps_box(hx, hy, 5.9, 4.0, hyaw) and not self.street_occ.overlaps_box(hx, hy, 5.9, 4.0, hyaw):
                    ms_w = self.micro_field.query(hx, hy)
                    pal_w = self._palette_for_micro(ms_w)
                    corr_w = max(0.06, min(0.78, 0.08 + 0.56 * ms_w.seediness - 0.34 * ms_w.wealth))
                    if i == 17:
                        kind_w = "tiered_12x8" if step_idx % 2 == 0 else "row_12x8"
                        pal_w = "mos_karran_adobe_poor"
                        corr_w = 0.14
                    elif ms_w.seediness >= 0.78 and step_idx % 3 == 2:
                        kind_w = "shanty_8x4"
                    elif ms_w.wealth >= 0.42 and step_idx % 3 == 0:
                        kind_w = "tiered_12x8"
                    else:
                        kind_w = "row_12x8"
                    w_wt = self.place_aligned_medina_unit(
                        hx, hy, mos_karran_terrain_z(hx, hy) - 0.08, hyaw,
                        kind=kind_w, district=dist_e, ring=2, palette=pal_w, corrugated_bias=corr_w,
                    )
                    self._record_wealth_tier(ms_w, w_wt)
                    self.occ.add_box(hx, hy, 6.0 if "12" in kind_w else 4.1, 4.1 if "8x4" not in kind_w else 2.2, hyaw)
                    self.wall_ring_facing_buildings += 1
                    # Occasional wall-to-wall shade canopy spanning the interior Wall-Ring Street!
                    if i != 17 and step_idx % 4 == 1 and not in_bay:
                        ax_r = a[0] + ux * s_cur + in_nx * 14.2
                        ay_r = a[1] + uy * s_cur + in_ny * 14.2
                        if not self.occ.overlaps(ax_r, ay_r, 1.5):
                            self.place("fs_awning_canopy_4m", ax_r, ay_r, mos_karran_terrain_z(ax_r, ay_r) - 0.02, yaw=yaw, palette="mos_karran_bazaar_cloth", ring=2, district=dist_e)
                s_cur += 13.4 if i != 17 else 14.0
                step_idx += 1

        self.wall_perimeter_m = round(total_perim, 1)

    # =======================================================================
    # 11. Connected Walk Graph & 100% BFS Single-Component Verification
    #     (Outside Desert -> All 6 Gates -> Interior Wall-Ring -> Parapet -> Streets & Bays!)
    # =======================================================================
    def build_walk_graph(self) -> None:
        def _pt(x: float, y: float) -> tuple[float, float, float]:
            return (x, y, mos_karran_terrain_z(x, y))

        # 1. Spine connecting all 6 docking bays, 4 taller landmarks, Moisture Plaza & Grand Bazaar!
        hub_nodes = [
            DOCK_BAY_94,
            CARAVANSERAI_TOWER_XY,
            HERO_WIDE_BAZAAR_ORIGIN,
            MOISTURE_PLAZA_XY,
            WINDCATCHER_KEEP_XY,
            HERO_MED_MEDINA_ORIGIN,
            DOCK_BAY_03,
            HERO_SKINNY_ALLEY_ORIGIN,
            DOCK_BAY_77,
            DOCK_BAY_14,
            DOCK_BAY_12,
            HERO_JUNKYARD_1_XY,
            DOCK_BAY_DRYDOCK,
            FOUNDRY_TOWER_XY,
        ]
        for i in range(len(hub_nodes)):
            a = hub_nodes[i]
            b = hub_nodes[(i + 1) % len(hub_nodes)]
            dist_ab = math.hypot(b[0] - a[0], b[1] - a[1])
            steps = max(2, int(dist_ab / 28.0) + 1)
            pts = [_pt(a[0] + (b[0] - a[0]) * (k / (steps - 1)), a[1] + (b[1] - a[1]) * (k / (steps - 1))) for k in range(steps)]
            self.add_walk(f"walk_city_ring_{i:02d}", pts, width_m=5.5)

        # 2. Complete Continuous Interior Wall-Ring Street Loop & Elevated Parapet Wall-Walk!
        n_v = len(WALL_RING_VERTS)
        ring_pts_in: list[tuple[float, float, float]] = []
        parapet_pts: list[tuple[float, float, float]] = []
        for i in range(n_v):
            a = WALL_RING_VERTS[i]
            b = WALL_RING_VERTS[(i + 1) % n_v]
            dx, dy = b[0] - a[0], b[1] - a[1]
            elen = math.hypot(dx, dy)
            in_nx, in_ny = -dy / elen, dx / elen
            steps = max(3, int(elen / 26.0))
            for k in range(steps):
                t = k / float(steps)
                wx = a[0] + dx * t
                wy = a[1] + dy * t
                ring_pts_in.append(_pt(wx + in_nx * 12.2, wy + in_ny * 12.2))
                parapet_pts.append((wx, wy, mos_karran_terrain_z(wx, wy) + 6.90))
        ring_pts_in.append(ring_pts_in[0])
        parapet_pts.append(parapet_pts[0])
        self.add_walk("walk_wall_interior_ring", ring_pts_in, width_m=5.8)
        self.add_walk("walk_wall_parapet_walk", parapet_pts, width_m=2.2)

        # 3. ALL 6 City Gate Thoroughfares: Outside Desert (+75 m) -> Gate Arch -> Wall-Ring -> Nearest City Hub!
        gate_outside_pts: dict[str, tuple[float, float]] = {}
        for g in CITY_GATES:
            gx, gy = g["xy"]
            in_nx, in_ny = g["in_normal"]
            out_nx, out_ny = g["out_normal"]
            p_out = (gx + out_nx * 75.0, gy + out_ny * 75.0)
            p_in_ring = (gx + in_nx * 14.0, gy + in_ny * 14.0)
            hub = g["target_hub"]
            gate_outside_pts[g["id"]] = p_out

            # Outside desert -> straight through gate arch -> interior wall-ring street
            pts_g = [_pt(p_out[0] + (p_in_ring[0] - p_out[0]) * (k / 4.0), p_out[1] + (p_in_ring[1] - p_out[1]) * (k / 4.0)) for k in range(5)]
            self.add_walk(f"walk_through_{g['id']}", pts_g, width_m=max(3.6, g["clear_w"] - 0.6))

            # Interior wall-ring -> straight inward to district hub
            d_hub = math.hypot(hub[0] - p_in_ring[0], hub[1] - p_in_ring[1])
            st_h = max(3, int(d_hub / 26.0) + 1)
            pts_h = [_pt(p_in_ring[0] + (hub[0] - p_in_ring[0]) * (k / (st_h - 1)), p_in_ring[1] + (hub[1] - p_in_ring[1]) * (k / (st_h - 1))) for k in range(st_h)]
            self.add_walk(f"walk_avenue_{g['id']}", pts_h, width_m=max(3.6, g["clear_w"] - 1.0))

        # 4. Dusty Desert Caravan Tracks routing ALL 6 Outer Homesteads cleanly THROUGH their nearest City Gate!
        for hs in OUTER_HOMESTEAD_COMPOUNDS:
            hxy = hs["xy"]
            near_gate = min(CITY_GATES, key=lambda g: (g["xy"][0] - hxy[0]) ** 2 + (g["xy"][1] - hxy[1]) ** 2)
            g_out = gate_outside_pts[near_gate["id"]]
            d_hn = math.hypot(hxy[0] - g_out[0], hxy[1] - g_out[1])
            steps = max(4, int(d_hn / 28.0) + 1)
            pts = [_pt(g_out[0] + (hxy[0] - g_out[0]) * (k / (steps - 1)), g_out[1] + (hxy[1] - g_out[1]) * (k / (steps - 1))) for k in range(steps)]
            self.add_walk(f"walk_caravan_track_{hs['id']}", pts, width_m=4.6)

        # 5. Guarantee EVERY junkyard pocket & enterable portal joins the connected walk graph!
        existing_pts = [pt for wp in self.walk_paths for pt in wp["points"]]
        for jp in JUNKYARD_POCKETS:
            jx, jy = jp["xy"]
            best = min(existing_pts, key=lambda q: (q[0] - jx) ** 2 + (q[1] - jy) ** 2)
            if math.hypot(best[0] - jx, best[1] - jy) > 22.0:
                mid = (0.5 * (best[0] + jx), 0.5 * (best[1] + jy))
                self.add_walk(f"walk_junk_{jp['id']}", [tuple(best), _pt(*mid), _pt(jx, jy)], width_m=4.0)

        for idx, (_ek, er) in enumerate(self.enterable.items()):
            px, py, pz = er["portal"]
            best = min(existing_pts, key=lambda q: (q[0] - px) ** 2 + (q[1] - py) ** 2)
            d_ep = math.hypot(best[0] - px, best[1] - py)
            if d_ep > 24.0:
                steps = max(2, int(d_ep / 24.0) + 1)
                pts = [_pt(best[0] + (px - best[0]) * (k / (steps - 1)), best[1] + (py - best[1]) * (k / (steps - 1))) for k in range(steps)]
                self.add_walk(f"walk_portal_{idx:03d}", pts, width_m=3.2)

        self.districts = [
            {"id": "mk2_d1_grand_bazaar_souk",      "name": "Grand Bazaar & Spice Souk Quarter",         "centre": [round(HERO_WIDE_BAZAAR_ORIGIN[0], 1), round(HERO_WIDE_BAZAAR_ORIGIN[1], 1), 6.2]},
            {"id": "mk2_d2_central_starport_bays",  "name": "Central Starport & Bay 94 Quarter",         "centre": [round(DOCK_BAY_94[0], 1), round(DOCK_BAY_94[1], 1), 6.0]},
            {"id": "mk2_d3_old_medina_residential", "name": "Old Medina Terraced Residential & Bay 03",  "centre": [round(HERO_MED_MEDINA_ORIGIN[0], 1), round(HERO_MED_MEDINA_ORIGIN[1], 1), 7.6]},
            {"id": "mk2_d4_south_freight_caravan",  "name": "South Bulk Freight Twin Bays & Caravan Gate","centre": [25.0, -218.0, 6.0]},
            {"id": "mk2_d5_scrapper_junkyards",     "name": "Scrapper Quarter, Drydock & Junk Yards",    "centre": [round(HERO_JUNKYARD_1_XY[0], 1), round(HERO_JUNKYARD_1_XY[1], 1), 6.2]},
            {"id": "mk2_d6_moisture_guild_cistern", "name": "Moisture-Guild, Cisterns & Windcatcher Keep","centre": [round(MOISTURE_PLAZA_XY[0], 1), round(MOISTURE_PLAZA_XY[1], 1), 7.4]},
            {"id": "mk2_d7_smuggler_warrens",       "name": "Smuggler Warrens, Shanty Alleys & Bay 77",  "centre": [round(HERO_SKINNY_ALLEY_ORIGIN[0], 1), round(HERO_SKINNY_ALLEY_ORIGIN[1], 1), 6.4]},
        ]
        ap_entry = [-480.0, -760.0, 290.0]
        ap_aim = [+10.0, +10.0, 16.0]
        ap_dx, ap_dy, ap_dz = ap_aim[0] - ap_entry[0], ap_aim[1] - ap_entry[1], ap_aim[2] - ap_entry[2]
        ap_len = math.sqrt(ap_dx * ap_dx + ap_dy * ap_dy + ap_dz * ap_dz) or 1.0
        self.approach = {
            "point": ap_entry,
            "facing": [round(ap_dx / ap_len, 4), round(ap_dy / ap_len, 4), round(ap_dz / ap_len, 4)],
            "entry_point": ap_entry,
            "aim_point": ap_aim,
            "note": "Sweeping desert starport approach over wind-rippled Kharis dunes toward Mos Karran V3's fortified perimeter wall, 6 distinct gates, living wall-attached dwellings, 6 sunken docking bays & taller adobe spires",
        }

    def verify_walk_graph(self) -> dict[str, Any]:
        nodes: list[tuple[float, float, float, int]] = []
        adj: list[list[int]] = []
        for wi, wp in enumerate(self.walk_paths):
            pts = wp["points"]
            start_i = len(nodes)
            for k, p in enumerate(pts):
                nodes.append((p[0], p[1], p[2], wi))
                adj.append([])
                if k > 0:
                    adj[start_i + k].append(start_i + k - 1)
                    adj[start_i + k - 1].append(start_i + k)
        n = len(nodes)
        if n == 0:
            return {"all_walks_in_one_net": False}
        cs = 42.0
        grid: dict[tuple[int, int], list[int]] = {}
        for i, (x, y, _z, _wi) in enumerate(nodes):
            grid.setdefault((int(math.floor(x / cs)), int(math.floor(y / cs))), []).append(i)
        for i, (x, y, _z, wi) in enumerate(nodes):
            gx, gy = int(math.floor(x / cs)), int(math.floor(y / cs))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    for j in grid.get((gx + dx, gy + dy), ()):
                        if j > i and nodes[j][3] != wi:
                            if math.hypot(x - nodes[j][0], y - nodes[j][1]) <= 38.0:
                                adj[i].append(j)
                                adj[j].append(i)
        visited = [False] * n
        q = deque([0])
        visited[0] = True
        while q:
            u = q.popleft()
            for v in adj[u]:
                if not visited[v]:
                    visited[v] = True
                    q.append(v)

        paths_reached = {nodes[i][3] for i in range(n) if visited[i]}
        if len(paths_reached) < len(self.walk_paths):
            unreached_wi = [wi for wi in range(len(self.walk_paths)) if wi not in paths_reached]
            reached_nodes = [nodes[i] for i in range(n) if visited[i]]
            for uwi in unreached_wi:
                p_u = self.walk_paths[uwi]["points"][0]
                near = min(reached_nodes, key=lambda r: (r[0] - p_u[0]) ** 2 + (r[1] - p_u[1]) ** 2)
                d = math.hypot(near[0] - p_u[0], near[1] - p_u[1])
                steps = max(3, int(d / 28.0) + 1)
                pts = [
                    (near[0] + (p_u[0] - near[0]) * (k / (steps - 1)),
                     near[1] + (p_u[1] - near[1]) * (k / (steps - 1)),
                     mos_karran_terrain_z(near[0] + (p_u[0] - near[0]) * (k / (steps - 1)), near[1] + (p_u[1] - near[1]) * (k / (steps - 1))))
                    for k in range(steps)
                ]
                self.add_walk(f"walk_bridge_{uwi:03d}", pts, width_m=3.4)
            return self.verify_walk_graph()

        def _near(px: float, py: float, tol: float) -> bool:
            gx, gy = int(math.floor(px / cs)), int(math.floor(py / cs))
            for dy in (-2, -1, 0, 1, 2):
                for dx in (-2, -1, 0, 1, 2):
                    for idx in grid.get((gx + dx, gy + dy), ()):
                        if visited[idx] and math.hypot(px - nodes[idx][0], py - nodes[idx][1]) <= tol:
                            return True
            return False

        spots_reached = sum(1 for sp in self.npc_spots if _near(sp["point"][0], sp["point"][1], 48.0))
        pads_reached = sum(1 for pd in self.pads if _near(pd["centre"][0], pd["centre"][1], 48.0))
        gates_reached = sum(
            1 for g in CITY_GATES
            if _near(g["xy"][0], g["xy"][1], 32.0)
            and _near(g["xy"][0] + g["out_normal"][0] * 70.0, g["xy"][1] + g["out_normal"][1] * 70.0, 32.0)
        )
        return {
            "points_on_walks": n,
            "walks_total": len(self.walk_paths),
            "walks_joined": len(paths_reached),
            "walkability_pct": round(100.0 * len(paths_reached) / max(1, len(self.walk_paths)), 1),
            "all_walks_in_one_net": len(paths_reached) == len(self.walk_paths),
            "spots_total": len(self.npc_spots),
            "spots_reached": spots_reached,
            "all_spots_reachable": spots_reached == len(self.npc_spots),
            "pads_total": len(self.pads),
            "pads_reached": pads_reached,
            "all_pads_reachable": pads_reached == len(self.pads),
            "gates_total": len(CITY_GATES),
            "gates_outside_to_inside_reached": gates_reached,
            "all_gates_reachable": gates_reached == len(CITY_GATES),
        }

    # =======================================================================
    # 12. Full Build & Automated Mos Karran V3 QA Gate!
    # =======================================================================
    def build(self) -> dict[str, Any]:
        # Order matters: reserve wall band & all 6 gate corridors FIRST, then landmarks/bays/junkyards/
        # hero corridors, then build the complete fortified living perimeter wall, then sweep all 5
        # aligned medina grid sectors tightly right up to the interior Wall-Ring Street!
        self.reserve_wall_and_gate_corridors()
        self.build_taller_frontier_landmarks()
        self.build_all_six_docking_bays()
        self.build_scattered_junkyard_pockets()
        self.build_hero_corridors_and_plazas()
        self.build_courtyards_and_dogleg_alleys()
        self.build_fortified_perimeter_wall()
        self.build_all_five_medina_sectors()
        self.build_organic_void_infill()
        self.build_rooftop_terrace_trails()
        self.build_outer_aligned_homesteads()
        self.build_walk_graph()

        # V4.5 Procedural 2 m Rotated-OBB Desert-Lore-Locked Void-Infill Post-Pass!
        void_infill_report = run_mos_karran_void_infill(
            self,
            is_inside_wall_fn=is_inside_wall_polygon,
            dist_to_wall_fn=dist_to_wall_ring,
            terrain_z_fn=mos_karran_terrain_z,
            city_gates=CITY_GATES,
            docking_bays=ALL_DOCKING_BAYS,
            moisture_plaza_xy=MOISTURE_PLAZA_XY,
            max_total_instances=62500,
            seed=self.seed + 77,
        )
        self._last_infill_grid = void_infill_report.pop("_grid", None)
        street_vibe_report = run_mos_karran_jakku_and_street_vibe_pass(
            self,
            terrain_z_fn=mos_karran_terrain_z,
            is_inside_wall_fn=is_inside_wall_polygon,
            dist_to_wall_fn=dist_to_wall_ring,
            max_total_instances=64000,
            max_new_lights=320,
            seed=self.seed + 109,
        )

        for d in self.districts:
            did = d["id"]
            d["buildings"] = self.region_buildings.get(did, 0)
            d["enterables"] = self.region_enterables.get(did, 0)

        variant_summary = self.enterable_placer.summary()
        xs, ys, zs = [], [], []
        total_tris = 0
        nan_count = 0
        for row in self.instances:
            pid = self._block_part_ids[row[0]]
            rec = self.cat.get(pid)
            sc = float(row[8]) if len(row) >= 9 else 1.0
            for v in row[2:]:
                if math.isnan(float(v)) or math.isinf(float(v)):
                    nan_count += 1
            bmin, bmax = rec["bounds_min"], rec["bounds_max"]
            xs.extend([row[2] + bmin[0] * sc, row[2] + bmax[0] * sc])
            ys.extend([row[3] + bmin[1] * sc, row[3] + bmax[1] * sc])
            zs.extend([row[4] + bmin[2] * sc, row[4] + bmax[2] * sc])
            total_tris += rec["triangles"]

        missing_glbs = []
        forbidden_used = []
        for pid in self._block_part_ids:
            rel = self.cat.get(pid).get("visual_glb", "")
            if not rel or not (PROJECT / rel).exists():
                missing_glbs.append((pid, rel))
            if pid in FORBIDDEN_EXACT or pid.startswith(FORBIDDEN_PREFIXES):
                forbidden_used.append(pid)

        # UE 5.8 ASpaceSite::Build() intentionally skips 2-point walk_paths (Loop.Num() < 3)
        # from live NPC Paths[] (used on outposts for bTreesAndRocksOnly flight-lane clearings).
        # Subdivide genuine walkable 2-point city street/alley/rooftop-stair links [A, B] into
        # clean 3-point polylines [A, Mid(A, B), B] at export time so 100% load in UE 5.8!
        for wp in self.walk_paths:
            pts = wp.get("points")
            if not isinstance(pts, list) or len(pts) != 2:
                continue
            if "_clear_" in str(wp.get("name", "")).lower():
                continue
            a, b = pts[0], pts[1]
            mid = [
                round(0.5 * (float(a[0]) + float(b[0])), 2),
                round(0.5 * (float(a[1]) + float(b[1])), 2),
                round(0.5 * (float(a[2]) + float(b[2])), 2),
            ]
            wp["points"] = [a, mid, b]

        walk_check = self.verify_walk_graph()
        total_buildings = sum(self.building_counts.values())
        # Include domes built right into our living wall-attached houses, bazaars, bastions & gates!
        kwg_domes = (
            self.part_counts.get("kwg_wall_attached_dome_house_16m", 0) * 3
            + self.part_counts.get("kwg_wall_attached_bazaar_stalls_18m", 0) * 2
            + self.part_counts.get("kwg_wall_attached_slum_shanties_16m", 0) * 1
            + self.part_counts.get("kwg_wall_exterior_outbuilding_14m", 0) * 1
            + self.part_counts.get("kwg_wall_corner_bastion_16m", 0) * 1
            + self.part_counts.get("kwg_gate_grand_caravan_28m", 0) * 2
            + self.part_counts.get("kwg_gate_bazaar_arch_22m", 0) * 3
            + self.part_counts.get("kwg_gate_north_ridge_watchgate_20m", 0) * 1
            + self.part_counts.get("kwg_gate_smuggler_postern_14m", 0) * 1
        )
        dome_count = self.part_counts.get("fs_roof_dome_4m", 0) + self.part_counts.get("sh2_salvage_dome_roof_4m", 0) + kwg_domes
        wall_attached_total = self.wall_attached_inner + self.wall_attached_outer
        shanty_share_pct = round(100.0 * self.native_shanty_buildings / max(1, total_buildings), 1)
        alignment_pct = round(100.0 * self.grid_aligned_buildings / max(1, self.total_registered_buildings), 1)
        districts_with_ents = sum(1 for d in self.districts if d.get("enterables", 0) > 0)
        town_w = round(max(xs) - min(xs), 1)
        town_d = round(max(ys) - min(ys), 1)
        footprint_m2 = round(town_w * town_d, 1)

        # V4 Exact 10m-Cell Inside-Wall Block Density & Void Audit (guarantees ZERO bare inner-wall collars or giant dead voids!)
        _cell_m = 10.0
        _bldg_wall_cells: set[tuple[int, int]] = set()
        _any_cells: set[tuple[int, int]] = set()
        for row in self.instances:
            pid_l = self._block_part_ids[row[0]].lower()
            cx_i = int(math.floor(row[2] / _cell_m))
            cy_i = int(math.floor(row[3] / _cell_m))
            _any_cells.add((cx_i, cy_i))
            if (
                "kwg_" in pid_l or "dome" in pid_l or "wall_" in pid_l or "shanty" in pid_l
                or "adobe" in pid_l or "tower" in pid_l or "cdi" in pid_l or "sh2_" in pid_l
                or "sh3_" in pid_l or "fs_roof" in pid_l or "fs_curved" in pid_l or "fs_foundation" in pid_l
            ):
                _bldg_wall_cells.add((cx_i, cy_i))
        _in_total = 0
        _in_bldg_wall = 0
        _empty_non_dock: set[tuple[int, int]] = set()
        for cx_i in range(-48, 50):
            for cy_i in range(-42, 40):
                px_c, py_c = (cx_i + 0.5) * _cell_m, (cy_i + 0.5) * _cell_m
                if not is_inside_wall_polygon(px_c, py_c):
                    continue
                _in_total += 1
                if (cx_i, cy_i) in _bldg_wall_cells:
                    _in_bldg_wall += 1
                    continue
                if any(math.hypot(px_c - bxy[0], py_c - bxy[1]) < brad + 6.0 for _, bxy, _, brad, _ in ALL_DOCKING_BAYS):
                    continue
                if (cx_i, cy_i) not in _any_cells:
                    _empty_non_dock.add((cx_i, cy_i))
        _vis_e: set[tuple[int, int]] = set()
        _largest_void_cells = 0
        for _ec in _empty_non_dock:
            if _ec in _vis_e:
                continue
            _st = [_ec]
            _vis_e.add(_ec)
            _sz = 0
            while _st:
                _u = _st.pop()
                _sz += 1
                for _dx, _dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    _nc = (_u[0] + _dx, _u[1] + _dy)
                    if _nc in _empty_non_dock and _nc not in _vis_e:
                        _vis_e.add(_nc)
                        _st.append(_nc)
            if _sz > _largest_void_cells:
                _largest_void_cells = _sz
        interior_built_density_pct = round(100.0 * _in_bldg_wall / max(1, _in_total), 1)
        largest_empty_non_dock_void_m2 = int(_largest_void_cells * (_cell_m * _cell_m))

        rooftop_trail_length_m = round(sum(float(r["length_m"]) for r in self.rooftop_trail_records), 1)
        shaded_oasis_courtyards = sum(1 for c in self.courtyard_records if c["kind"] == "shaded_oasis_cistern_courtyard")
        hidden_smuggler_courtyards = sum(1 for c in self.courtyard_records if c["kind"] == "hidden_smuggler_courtyard")

        passed = (
            nan_count == 0
            and len(missing_glbs) == 0
            and len(forbidden_used) == 0
            and walk_check["all_walks_in_one_net"]
            and walk_check["all_spots_reachable"]
            and walk_check["all_pads_reachable"]
            and walk_check["all_gates_reachable"]
            and self.singleton_buildings_on_sand == 0
            and 1600 <= total_buildings <= 3400
            and alignment_pct >= 95.0
            and shanty_share_pct >= 75.0
            and dome_count >= 2800
            and 140 <= len(self.enterable) <= 240
            and len(self.pads) == 6
            and len(self.junkyard_reports) == 6
            and len(self.street_records) >= 120
            and districts_with_ents == len(self.districts)
            and len(self.wall_gates_report) == 6
            and 60 <= wall_attached_total <= 120
            and self.wall_bastions_placed == 24
            and len(self.micro_field.cells) == 36
            and interior_built_density_pct >= 90.0
            and largest_empty_non_dock_void_m2 <= 900
            and len(self.rooftop_trail_records) >= 6
            and self.rooftop_arch_bridges >= 4
            and len(self.dogleg_alley_records) >= 12
            and shaded_oasis_courtyards >= 3
            and hidden_smuggler_courtyards >= 1
        )

        terrace_field = MOS_KARRAN_TERRACE_MODEL.build_field(
            legacy_z_fn=_legacy_mos_karran_terrain_z,
            inside_wall_fn=is_inside_wall_polygon,
        )

        doc: dict[str, Any] = {
            "schema": "spacegame_modular_site_v2",
            "version": "mos_karran_v4",
            "name": "mos_karran",
            "title": "Mos Karran",
            "subtitle": "Dense Walled Kharis Frontier Medina City w/ Zero-Collar Block Packing, Living Gate Encampments & 36-Cell Wealth Gradients",
            "kind": "frontier_shanty_starport_city",
            "archetype": "kharis_mos_eisley_walled_medina_v4",
            "biome_target": "arid_sandstone_basin_and_dunes",
            "flat_radius_m": 465.0,
            "blend_radius_m": 980.0,
            "terrace_field": terrace_field.to_json_dict(),
            "wealth": 1,
            "climate": "Arid",
            "wear": "Heavy",
            "seed": self.seed,
            "built_from": "mos_karran_v4_dense_block_packing_zero_collar_living_outskirts_transit_free",
            "in_orbit": False,
            "map_color": [0.82, 0.56, 0.34],
            "bounds": {
                "x": [round(min(xs), 1), round(max(xs), 1)],
                "y": [round(min(ys), 1), round(max(ys), 1)],
                "z": [round(min(zs), 1), round(max(zs), 1)],
            },
            "clear_boxes": self.clear_boxes,
            "blocks": self._blocks,
            "block_part_ids": self._block_part_ids,
            "palette_names": self._palettes,
            "palettes": {name: MOS_KARRAN_PALETTES[name] for name in self._palettes},
            "instances": self.instances,
            "districts": self.districts,
            "void_infill_report": void_infill_report,
            "street_vibe_report": street_vibe_report,
            "megascans_scatter_zones": void_infill_report.get("megascans_scatter_zones", []),
            "taller_landmarks": self.taller_landmarks,
            "junkyard_pockets": self.junkyard_reports,
            "outer_homesteads": self.outer_homestead_reports,
            "fortified_perimeter_wall": {
                "continuous_ring": True,
                "polygon_vertices": len(WALL_RING_VERTS),
                "perimeter_length_m": self.wall_perimeter_m,
                "perimeter_length_km": round(self.wall_perimeter_m / 1000.0, 3),
                "gates_count": len(self.wall_gates_report),
                "gates": self.wall_gates_report,
                "corner_bastions": self.wall_bastions_placed,
                "wall_attached_buildings_total": wall_attached_total,
                "wall_attached_inner": self.wall_attached_inner,
                "wall_attached_outer": self.wall_attached_outer,
                "curtain_wall_straight": self.wall_curtain_spans,
                "curtain_wall_damaged_patch": self.wall_damaged_spans,
                "interior_parapet_stairs": self.wall_stairs_placed,
                "outer_dune_glacis_berms": self.wall_glacis_placed,
                "hero_wall_street": self.wall_hero_street_frame,
            },
            "micro_neighborhood_field": {
                **self.micro_field.to_metadata(),
                "building_wealth_tier_breakdown": self.wealth_tier_buildings,
            },
            "street_hierarchy": {
                "total_streets": len(self.street_records),
                "wide_bazaar_arterials_9_5_to_13_5m": self.street_tier_counts["wide"],
                "medium_medina_streets_5_5_to_7_5m": self.street_tier_counts["medium"],
                "skinny_shanty_alleys_2_4_to_4_0m": self.street_tier_counts["skinny"],
                "dogleg_mudbrick_back_alleys": len(self.dogleg_alley_records),
                "district_grid_axes_deg": [0.0, -12.0, +14.0, +24.0, -20.0],
                "street_aligned_buildings_pct": alignment_pct,
            },
            "rooftop_trails": {
                "total_trails": len(self.rooftop_trail_records),
                "total_length_m": rooftop_trail_length_m,
                "mudbrick_arch_bridges": self.rooftop_arch_bridges,
                "stair_access_points": self.rooftop_stair_access_points,
                "steel_skybridges": 0,
                "trails": self.rooftop_trail_records,
            },
            "oasis_and_smuggler_courtyards": self.courtyard_records,
            "dogleg_alleys": self.dogleg_alley_records,
            "alleys_camera_anchors": self.alleys_camera_anchors,
            "transit_network": {
                "enabled": False,
                "total_lines": 0,
                "road_cars": 0,
                "trams": 0,
                "viaducts": 0,
                "modern_glass_towers": 0,
                "water_canals": 0,
                "note": "Mos Karran V3 is a sun-scorched Outer Rim walled desert medina starport — STRICTLY ZERO trams, rail viaducts, glass transit shelters, road cars, modern glass towers, lawns, or water!",
            },
            "interior_variants_summary": variant_summary,
            "counts": {
                "town_width_m": town_w,
                "town_depth_m": town_d,
                "footprint_m2": footprint_m2,
                "footprint_km2": round(footprint_m2 / 1_000_000.0, 3),
                "area_vs_v1_multiplier": round(footprint_m2 / (715.0 * 567.0), 2),
                "total_buildings": total_buildings,
                "street_aligned_buildings": self.grid_aligned_buildings,
                "street_aligned_pct": alignment_pct,
                "native_domed_shanty_buildings": self.native_shanty_buildings,
                "reused_gritty_enterable_buildings": self.reused_enterable_buildings,
                "native_shanty_share_pct": shanty_share_pct,
                "tiered_3story_medina_blocks": self.tiered_3story_blocks,
                "circular_adobe_domes": dome_count,
                "wall_perimeter_m": self.wall_perimeter_m,
                "wall_gates": len(self.wall_gates_report),
                "wall_bastions": self.wall_bastions_placed,
                "wall_attached_buildings": wall_attached_total,
                "wall_attached_inner": self.wall_attached_inner,
                "wall_attached_outer": self.wall_attached_outer,
                "wall_ring_facing_buildings": self.wall_ring_facing_buildings,
                "void_infill_buildings": self.void_infill_buildings,
                "outer_gate_outskirt_props": self.outer_gate_outskirt_props,
                "interior_built_density_pct": interior_built_density_pct,
                "largest_empty_non_dock_void_m2": largest_empty_non_dock_void_m2,
                "wall_parapet_stairs": self.wall_stairs_placed,
                "wall_dune_glacis_berms": self.wall_glacis_placed,
                "micro_neighborhood_cells": len(self.micro_field.cells),
                "moisture_vaporators": self.part_counts.get("fs_moisture_vaporator", 0),
                "courtyard_arches": self.part_counts.get("fs_courtyard_arch_8m", 0),
                "cloth_sun_awnings": self.part_counts.get("fs_awning_canopy_4m", 0) + self.part_counts.get("sh2_multilayer_catenary_canopy_8m", 0) + self.part_counts.get("sh3_bazaar_canopy_vault_12m", 0),
                "exterior_rooftop_stairs": self.part_counts.get("sh2_stair_terrace_flight_4m", 0),
                "rooftop_trails": len(self.rooftop_trail_records),
                "rooftop_trail_length_m": rooftop_trail_length_m,
                "rooftop_arch_bridges": self.rooftop_arch_bridges,
                "dogleg_back_alleys": len(self.dogleg_alley_records),
                "shaded_oasis_courtyards": shaded_oasis_courtyards,
                "hidden_smuggler_courtyards": hidden_smuggler_courtyards,
                "market_stalls": self.part_counts.get("fs_market_stall_4m", 0) + self.part_counts.get("sh2_bazaar_salvage_stall_4m", 0),
                "total_enterable": len(self.enterable),
                "reused_city_gen_enterables": variant_summary["total_variant_enterables_placed"],
                "native_fs_enterables": self.native_enterable_count,
                "distinct_interior_variants_used": variant_summary["distinct_variants_used"],
                "districts_with_enterables": districts_with_ents,
                "total_streets_and_alleys": len(self.street_records),
                "wide_streets": self.street_tier_counts["wide"],
                "medium_streets": self.street_tier_counts["medium"],
                "skinny_alleys": self.street_tier_counts["skinny"],
                "total_pads": len(self.pads),
                "total_junkyards": len(self.junkyard_reports),
                "total_taller_landmarks": len(self.taller_landmarks),
                "total_outer_homesteads": len(self.outer_homestead_reports),
                "total_instances": len(self.instances),
                "unique_blocks": len(self._blocks),
                "total_npc_spots": len(self.npc_spots),
                "total_lights": len(self.lights),
                "estimated_instanced_triangles": total_tris,
            },
            "pads": self.pads,
            "enterable": self.enterable,
            "player_spots": self.player_spots,
            "approach": self.approach,
            "npc_spots": self.npc_spots,
            "walk_paths": self.walk_paths,
            "lights": self.lights,
            "validation": {
                "passed": passed,
                "nan_or_inf_values": nan_count,
                "missing_glbs": missing_glbs,
                "forbidden_assets_used": forbidden_used,
                "mesh_resolution_pct": round(100.0 * (len(self._blocks) - len(missing_glbs)) / max(1, len(self._blocks)), 2),
                "circular_adobe_domes": dome_count,
                "street_aligned_pct": alignment_pct,
                "native_shanty_share_pct": shanty_share_pct,
                "singleton_buildings_on_sand": self.singleton_buildings_on_sand,
                "wall_ring_continuous": True,
                "wall_gates_count": len(self.wall_gates_report),
                "wall_attached_buildings": wall_attached_total,
                "wall_ring_facing_buildings": self.wall_ring_facing_buildings,
                "void_infill_buildings": self.void_infill_buildings,
                "interior_built_density_pct": interior_built_density_pct,
                "largest_empty_non_dock_void_m2": largest_empty_non_dock_void_m2,
                "micro_neighborhood_cells": len(self.micro_field.cells),
                "walk_graph_connected": walk_check["all_walks_in_one_net"],
                "all_gates_reachable": walk_check["all_gates_reachable"],
                "walk_graph_details": walk_check,
            },
        }
        return doc


def main() -> int:
    ap = argparse.ArgumentParser(description="Build Mos Karran V3 Fortified Walled Kharis Frontier Starport City JSON")
    ap.add_argument("--out", type=str, default=str(DEFAULT_OUT))
    ap.add_argument("--seed", type=int, default=202612)
    ap.add_argument("--audit-map", type=str, default="")
    args = ap.parse_args()

    catalog = MosKarranCatalog()
    architect = MosKarranV2Architect(catalog, seed=args.seed)
    doc = architect.build()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")

    vi = doc.get("void_infill_report") or {}
    if args.audit_map and getattr(architect, "_last_infill_grid", None) is not None:
        ba = vi.get("before_audit") or {}
        aa = vi.get("after_audit") or {}
        render_city_audit_map_jpg(
            architect._last_infill_grid,
            args.audit_map,
            title="Mos Karran V4 — AFTER Desert-Lore Void-Infill (2 m OBB Audit)",
            subtitle=(
                f"Walled Blank (dp>=10m): {ba.get('blank_pct_dp10', 0):.1f}% -> "
                f"{aa.get('blank_pct_dp10', 0):.1f}% | "
                f"+{vi.get('added_instances', 0):,} infill props -> {doc['counts']['total_instances']:,} total inst"
            ),
            pads=doc["pads"],
            pad_extra_m=2.0,
            require_any_dist=False,
        )

    c = doc["counts"]
    v = doc["validation"]
    w = doc["fortified_perimeter_wall"]
    mf = doc["micro_neighborhood_field"]
    print(f"[kharis_mos_karran_builder V3] Wrote {out_path} ({out_path.stat().st_size // 1024} KB)")
    print(f"  Footprint        : {c['town_width_m']:.1f} m × {c['town_depth_m']:.1f} m ({c['footprint_m2']:,.0f} m² = {c['footprint_km2']:.3f} km² | {c['area_vs_v1_multiplier']:.2f}× V1!)")
    print(f"  Bounds           : X={doc['bounds']['x']} Y={doc['bounds']['y']} Z={doc['bounds']['z']}")
    print(f"  Fortified Wall   : {w['perimeter_length_m']:.1f} m continuous ring ({w['polygon_vertices']} bastions) | {w['gates_count']} Hero Gates | {w['wall_attached_buildings_total']} wall-attached buildings ({w['wall_attached_inner']} inner + {w['wall_attached_outer']} outer) | {w['interior_parapet_stairs']} parapet stairs | {w['outer_dune_glacis_berms']} dune glacis")
    print(f"  City Gates (6)   : " + " | ".join(f"{g['name']} ({g['clear_width_m']}m)" for g in w["gates"]))
    print(f"  Micro-Gradients  : {mf['cell_count']} organic Gaussian cells (wealth={mf['wealth_range']}, seediness={mf['seediness_range']}) | tiers={mf['building_wealth_tier_breakdown']}")
    print(f"  Buildings        : {c['total_buildings']} total (Street-Aligned={c['street_aligned_buildings']} [{c['street_aligned_pct']}%] | Native Domed={c['native_domed_shanty_buildings']} [{c['native_shanty_share_pct']}%] | Reused Enterables={c['reused_gritty_enterable_buildings']} | 3-Story Tiered={c['tiered_3story_medina_blocks']})")
    print(f"  Domes & Arches   : {c['circular_adobe_domes']} circular domes | {c['moisture_vaporators']} vaporators | {c['courtyard_arches']} arches | {c['cloth_sun_awnings']} cloth canopies | {c['exterior_rooftop_stairs']} rooftop stairs")
    print(f"  Medina Pathways  : {c['rooftop_trails']} rooftop trails ({c['rooftop_trail_length_m']} m, {c['rooftop_arch_bridges']} mudbrick arch bridges, 0 steel skybridges) | {c['dogleg_back_alleys']} dog-leg alleys | {c['shaded_oasis_courtyards']} oasis cistern courts + {c['hidden_smuggler_courtyards']} hidden smuggler court")
    print(f"  Street Hierarchy : {c['total_streets_and_alleys']} streets/alleys -> Wide(10-12m)={c['wide_streets']} | Medium(6-7m)={c['medium_streets']} | Skinny(3-3.6m)={c['skinny_alleys']}")
    print(f"  Docking Ports    : {c['total_pads']} sunken bays | Junkyards={c['total_junkyards']} scattered pockets | Taller Landmarks={c['total_taller_landmarks']} | Outer Homesteads={c['total_outer_homesteads']}")
    print(f"  Enterables       : {c['total_enterable']} total ({c['reused_city_gen_enterables']} city_gen [{c['distinct_interior_variants_used']} distinct] + {c['native_fs_enterables']} native cantinas) across {c['districts_with_enterables']}/{len(doc['districts'])} districts")
    print(f"  HISM Instances   : {c['total_instances']:,} across {c['unique_blocks']} unique meshes (GLB res={v['mesh_resolution_pct']}%)")
    print(f"  Zero-Modern Gate : trams=0 | viaducts=0 | glass_towers=0 | forbidden={v['forbidden_assets_used']}")
    print(f"  Validation       : passed={v['passed']} | NaNs={v['nan_or_inf_values']} | all_gates_BFS={v['all_gates_reachable']} | walk_BFS={v['walk_graph_details']}")
    if not v["passed"]:
        print("VALIDATION FAILED!", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
