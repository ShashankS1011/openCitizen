#!/usr/bin/env python3
"""Port Meridian V7 — Example City #1 Built on the Reusable SpaceGame `city_gen` Procedural Engine.

Generates **`Content/Places/meridian_v2.json`** (`spacegame_modular_site_v2` format compatible with
`ASpaceSite` C++ runtime, version **`meridian_v7`**) for **Port Meridian**, Planetary Capital &
Seat of the Arden Concord:

  **V7 ARCHITECTURAL BREAKTHROUGHS (Universal Walkable Blocks, Procedural Back-Alleys, Connected Sci-Fi Transit & City-Wide Enterable Interiors):**
  1. **Built on Reusable Planet-Agnostic `Tools/sites/city_gen/` Engine**:
     - `city_gen.interior_variant_multiplier`: 18 enterable archetypes (Waves 1–3) × 10 deterministic
       rearranged Tier-1 prop/signage/lighting variants = 180 repeatable zero-bloat interior prefabs.
     - `city_gen.alley_and_block_generator`: Universal 48 m block subdivider, 3.8–6.0 m back-alleys,
       covered conduit passages, coastal promenades, hillside stairs/ramps & Tier-1 micro-kit dresser.
     - `city_gen.transit_network_generator`: End-to-end connected Elevated Maglev + Street Tram +
       Underground Metro network with 3-car bullet-nose trainsets, transfer hubs & BFS graph validation.
     - `city_gen.neighborhood_patch_generator`: Cohesive paved mini-neighborhood patches with uniform
       enterable interiors, internal alleys, hillside stairs & ZERO singletons on grass.
  2. **Preserves 100% of Port Meridian V6's Beloved Macro Geography & Metropolitan Mass**:
     - Sweeping 9.2 × 4.3 km Crescent Meridian Bay, winding Arden River Estuary (ZERO river trees),
       8 asymmetric multi-angle urban cores (`-26°` to `+34°`), and 46 cohesive paved neighborhood patches.
  3. **Uniform City-Wide Density Across ALL 8 Districts & ALL 46 Neighborhood Patches**:
     - 240+ physically enterable buildings spanning ALL 8/8 districts AND 46/46 neighborhood patches
       using 150–180 distinct interior variants + ALL 36 Wave 1–3 architectural modules + Tier-1 micro-kits!
     - Full connected sci-fi Maglev & Articulated Tram transit network (ZERO road cars, ZERO stubs!).

Usage:
    python3 Tools/sites/arden_meridian_city_builder.py
    python3 Tools/sites/arden_meridian_city_builder.py --profile port_meridian --out Content/Places/meridian_v2.json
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
    DISTRICT_STYLE_PROFILES,
    INTERIOR_VARIANTS_CATALOG_PATH,
    MICRO_KIT_URBAN_STREETSCAPE_PARTS,
    URBAN_SIGNAGE_REMAP_RULES,
    AlleyAndBlockGenerator,
    EnterableInteriorPlacer,
    InteriorVariantPicker,
    MaglevSpanSpec,
    NeighborhoodPatchGenerator,
    PatchSpec,
    RooftopGardenSpec,
    SkybridgeSpanSpec,
    StreetTramStopSpec,
    TransitHubSpec,
    TransitNetworkGenerator,
    VerticalLayersGenerator,
    patch_active_cells,
    patch_tile_pitch,
    patch_world_bounds,
    save_catalog as generate_and_save_variant_catalog,
)
from city_gen.micro_neighborhood_field import (  # noqa: E402
    GRUNGE_PROP_PREFIXES,
    LUXURY_CORPORATE_TOWER_PARTS,
    RUSTY_INDUSTRIAL_CATWALK_PARTS,
    DesignerAnchor,
    MicroNeighborhoodField,
)
from city_gen.pathway_graph_engine import (  # noqa: E402
    LAYER_GROUND,
    LAYER_MAINTENANCE,
    LAYER_SKYPATH,
    LAYER_SKYTRANSIT,
    LAYER_SUBSURFACE,
    LAYER_VERTICAL,
    PATHWAY_PROFILES,
    AvenueSpec,
    BuildingSpatialIndex,
    CityBlockSpec,
    PathwayGraph,
    TransitLineSpec,
    analyze_pathway_graph,
    audit_and_prune_skybridges,
    audit_placements_compliance,
    emit_pathway_placements,
    extract_building_obbs,
    generate_city_pathway_graph,
)
from city_gen.transit_network_generator import (  # noqa: E402
    ContinuousStreetTramLineSpec,
    SubwayLineSpec,
    SubwayStationSpec,
    audit_physical_transit_topology,
)
from city_gen.skypath_network_generator import build_connected_skypath_network  # noqa: E402
from city_gen.street_curb_aligner import (  # noqa: E402
    align_street_furniture_to_curbs,
    audit_street_furniture_alignment,
)
from city_gen.urban_lot_and_road_validator import (  # noqa: E402
    _make_obb,
    audit_empty_urban_48m_voids,
    build_exact_city_obb_index,
    fill_vacant_urban_lots_obb,
    repair_and_audit_dangling_streets,
    repair_and_audit_dangling_viaducts,
)
from city_gen.void_infill_engine import (  # noqa: E402
    render_city_audit_map_jpg,
    run_port_meridian_void_infill,
)
from city_gen.street_vibe_dresser import (  # noqa: E402
    run_port_meridian_street_vibe_pass,
)
from city_gen.city_terrace_field import (  # noqa: E402
    build_port_meridian_terrace_field,
)

REGISTRY_PATH = PROJECT / "SourceAssets" / "generated" / "modular_master_registry.json"
LANDMARKS_MANIFEST_PATH = (
    PROJECT / "SourceAssets" / "generated" / "cities" / "arden_meridian" / "meridian_landmarks_manifest.json"
)
URBAN_KIT_MANIFEST_PATH = (
    PROJECT / "SourceAssets" / "generated" / "loc_kit" / "urban_street_kit" / "urban_street_kit_manifest.json"
)
GROUNDWORKS_MANIFEST_PATH = (
    PROJECT / "SourceAssets" / "generated" / "loc_kit" / "groundworks_kit" / "groundworks_kit_manifest.json"
)
DEFAULT_OUT = PROJECT / "Content" / "Places" / "meridian_v2.json"

MACRO_PITCH = 224.0
LOT_PITCH = 48.0
GRID_PITCH = 48.0

# Shared canonical local-frame transforms (imported identically by preview_arden_meridian.py!)
CAPITOL_ORIGIN = (10.0, 345.0)
CAPITOL_YAW = +6.0

STARPORT_ORIGIN = (1660.0, 120.0)
STARPORT_YAW = +21.0

CITADEL_CENTER = (-2060.0, -760.0, 26.0)
CITADEL_YAW = -26.0

EAST_FOUNDRY_ALLEY_ORIGIN = (1910.0, -135.0)
EAST_FOUNDRY_ALLEY_YAW = -22.0

WEST_COVE_PROMENADE_ORIGIN = (-3985.0, -325.0)
WEST_COVE_PROMENADE_YAW = +34.0

VISTA_PATCH_ID = "p_nth_3_uptown_e"

# V10 645 m Seamless Multi-Neighborhood Gradient Corridor (level Z=27.2 m West Harbor-Ridge plateau!)
V10_CORRIDOR_X = -1755.0
V10_CORRIDOR_Y_NORTH = 665.0
V10_CORRIDOR_Y_SOUTH = 20.0
V10_CORRIDOR_BASE_Z = 27.2


def local_to_world(lx: float, ly: float, origin: tuple[float, float], yaw_deg: float) -> tuple[float, float]:
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    return (origin[0] + lx * c - ly * s, origin[1] + lx * s + ly * c)


def world_to_local(wx: float, wy: float, origin: tuple[float, float], yaw_deg: float) -> tuple[float, float]:
    rad = math.radians(-yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    dx, dy = wx - origin[0], wy - origin[1]
    return (dx * c - dy * s, dx * s + dy * c)


def capitol_local_to_world(lx: float, ly: float) -> tuple[float, float]:
    return local_to_world(lx, ly, CAPITOL_ORIGIN, CAPITOL_YAW)


def starport_local_to_world(lx: float, ly: float) -> tuple[float, float]:
    return local_to_world(lx, ly, STARPORT_ORIGIN, STARPORT_YAW)


def _exp_gauss(d: float) -> float:
    return math.exp(-min(60.0, max(0.0, d)))


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - edge0) / max(1e-6, edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


# ===========================================================================
# 1. Shared Analytical 9.6 km × 5.0 km Organic Coastal Geography & River Estuary
# ===========================================================================
def meridian_shore_y(x: float) -> float:
    """Sweeping asymmetric Puget-Sound / Vancouver-inspired natural coastal bay, headlands & coves.
    Water lies south (y < shore_y(x)); land rises north (y >= shore_y(x))."""
    base = -335.0 - 0.000016 * (x * x) / (1.0 + (x / 5400.0) ** 2)

    # 1. Grand Crescent Meridian Bay sweeping dramatically inward (northward) across center
    crescent_bay = +505.0 * _exp_gauss(((x - 80.0) / 1560.0) ** 2)
    inner_harbor_bite = +105.0 * _exp_gauss(((x - 620.0) / 520.0) ** 2)

    # 2. Forested SW Headland jutting dramatically southward around X=-2760
    sw_headland = -360.0 * _exp_gauss(((x + 2760.0) / 680.0) ** 2)

    # 3. Far-West Sheltered Cove indenting cleanly around X=-3740, protected by rocky outer cape X=-4680
    west_cove = +315.0 * _exp_gauss(((x + 3740.0) / 410.0) ** 2)
    far_west_cape = -260.0 * _exp_gauss(((x + 4680.0) / 460.0) ** 2)

    # 4. East Industrial Headland jutting southeast around X=+2080
    east_headland = -305.0 * _exp_gauss(((x - 2080.0) / 640.0) ** 2)

    # 5. Deepwater Shipping Cove/Channel cutting broadly northeast around X=+2900
    east_channel = +680.0 * _exp_gauss((abs(x - 2900.0) / 340.0) ** 2.6)

    # 6. Far-East Offshore Petro-Refinery & Tanker Peninsula curving SE around X=+3820
    refinery_spit = -450.0 * _exp_gauss(((x - 3820.0) / 530.0) ** 2)

    # 7. Multi-frequency natural rocky coastline undulations + distant organic fjord waves
    detail = (
        44.0 * math.sin(x / 510.0 + 0.7)
        + 24.0 * math.cos(x / 245.0 - 1.1)
        + 13.0 * math.sin(x / 118.0 + 2.3)
    )
    far_coast = 280.0 * math.sin(x / 3900.0 + 0.9) * _smoothstep(4400.0, 7500.0, abs(x))
    return base + crescent_bay + inner_harbor_bite + sw_headland + west_cove + far_west_cape + east_headland + east_channel + refinery_spit + detail + far_coast


def river_center_x(y: float) -> float:
    """Winding natural Arden River Estuary cutting diagonally from the NE alpine mountains
    SW into Crescent Meridian Bay at (X≈+800, Y≈+220), curving right through the NNE valley town!"""
    t = y - 220.0
    diag = 800.0 + 0.50 * t
    meander = (
        165.0 * math.sin(t / 580.0 - 0.35)
        + 78.0 * math.cos(t / 290.0 + 0.8)
        + 28.0 * math.sin(t / 145.0)
    )
    return diag + meander


def river_tangent_angle_deg(y: float) -> float:
    """Angle (deg) pointing upriver (+Y direction) along the winding Arden River Estuary."""
    dx = river_center_x(y + 15.0) - river_center_x(y - 15.0)
    return math.degrees(math.atan2(30.0, dx))


def river_half_width(y: float) -> float:
    """Estuary widens organically into a tidal funnel at the bay mouth (~150 m half-width)
    and narrows gracefully upriver (~44 m half-width past the NNE valley town)."""
    t = max(0.0, y - 160.0)
    funnel = 102.0 * _exp_gauss((t / 440.0) ** 1.6)
    base = 44.0 + 18.0 * _exp_gauss((t / 1500.0) ** 2)
    bank_var = 6.0 * math.sin(y / 210.0 + 0.5)
    return max(26.0, base + funnel + bank_var)


def river_signed_dist(x: float, y: float) -> float:
    """Signed perpendicular distance to the winding Arden River Estuary (<0 inside water, >0 on land)."""
    if y < 60.0:
        return 9999.0
    rc = river_center_x(y)
    dx_dy = (river_center_x(y + 20.0) - river_center_x(y - 20.0)) / 40.0
    cos_t = 1.0 / math.hypot(1.0, dx_dy)
    return abs(x - rc) * cos_t - river_half_width(y)


def citadel_bluff_factor(x: float, y: float) -> float:
    """Craggy natural granite sea-bluff silhouette for Citadel Meridian SW Headland Island."""
    lx, ly = world_to_local(x, y, (CITADEL_CENTER[0], CITADEL_CENTER[1]), CITADEL_YAW)
    ang = math.atan2(ly - 40.0, lx)
    crag = 1.0 + 0.14 * math.sin(ang * 3.0 + 0.6) + 0.08 * math.cos(ang * 5.0 - 0.8)
    return math.hypot(lx / (188.0 * crag), (ly - 40.0) / (138.0 * crag))


def is_citadel_island(x: float, y: float) -> bool:
    return citadel_bluff_factor(x, y) <= 1.0


def is_water(x: float, y: float, shore_margin: float = 0.0, river_margin: float = 0.0) -> bool:
    """True if (x, y) is open bay water or inside the winding tidal Arden River Estuary."""
    if is_citadel_island(x, y):
        return False
    sy = meridian_shore_y(x)
    if y < sy + shore_margin:
        return True
    if y >= sy - 40.0 and river_signed_dist(x, y) < river_margin:
        return True
    return False


# ===========================================================================
# 2. Continuous 4-Band Organic Urban Density Field & Multi-Angle District Map
# ===========================================================================
def _warp_xy(x: float, y: float) -> tuple[float, float]:
    """Deterministic multi-octave domain warp eliminating ALL geometric ellipses or straight edges."""
    wx = (
        130.0 * math.sin(y / 420.0 + 0.5 * math.cos(x / 510.0))
        + 64.0 * math.cos((x * 0.6 + y * 0.8) / 260.0)
        + 26.0 * math.sin((x - y) / 140.0)
    )
    wy = (
        130.0 * math.cos(x / 440.0 - 0.5 * math.sin(y / 480.0))
        + 64.0 * math.sin((x * 0.7 - y * 0.7) / 250.0)
        + 26.0 * math.cos((x + y) / 135.0)
    )
    return (x + wx, y + wy)


def _rot_gauss(
    x: float, y: float, cx: float, cy: float, ang_deg: float, rx: float, ry: float, weight: float = 1.0
) -> float:
    lx, ly = world_to_local(x, y, (cx, cy), ang_deg)
    return weight * _exp_gauss((lx / rx) ** 2 + (ly / ry) ** 2)


def _ribbon_density(
    x: float, y: float, p0: tuple[float, float], p1: tuple[float, float], width: float, weight: float
) -> float:
    vx, vy = p1[0] - p0[0], p1[1] - p0[1]
    l2 = vx * vx + vy * vy
    t = max(0.0, min(1.0, ((x - p0[0]) * vx + (y - p0[1]) * vy) / max(l2, 1.0)))
    px, py = p0[0] + t * vx, p0[1] + t * vy
    return weight * _exp_gauss(((x - px) ** 2 + (y - py) ** 2) / (width * width))


def urban_density(x: float, y: float) -> float:
    """V6 Organic Multi-Lobe Urban Core Density Field in [0.0, 1.2]:
      - >= 0.72        : Band 1 — Packed Metropolitan Urban Core (100% dense skylines, superblocks, promenades)
      - 0.50 .. 0.72   : Band 2 — Full Inner Core Terraces (100% cohesive lobed urban blocks, ZERO Swiss-cheese gaps!)
      - < 0.50         : Clean emerald Arden pine forest hosting 46 discrete Cohesive Mini-Neighborhood Patches
                         on dedicated paved city ground (ZERO scattered singletons on grass!)."""
    if is_water(x, y):
        return 0.0
    if is_citadel_island(x, y):
        return 0.96

    wx, wy = _warp_xy(x, y)
    mx = x + 0.50 * (wx - x)
    my = y + 0.50 * (wy - y)

    kernels = [
        # 1. Crescent Capitol & Financial Core (+6 deg central, -8 deg east crescent, +12 deg west crescent)
        #    Restores V4's deep, substantial metropolitan inland depth (~1.45 km inland) with organic northern lobes!
        _rot_gauss(mx, my, -30.0, 560.0, +6.0, 840.0, 620.0, 1.14),
        _rot_gauss(mx, my, +440.0, 660.0, -8.0, 580.0, 490.0, 1.02),
        _rot_gauss(mx, my, -540.0, 540.0, +12.0, 580.0, 480.0, 1.00),
        _rot_gauss(wx, wy, +100.0, 1100.0, +10.0, 650.0, 410.0, 0.82),
        _rot_gauss(wx, wy, -620.0, 1040.0, -10.0, 580.0, 395.0, 0.80),

        # 2. West Harbor-Ridge Midtown (-19 deg climbing NW along rising coastal ridge — full V4 western mass!)
        _rot_gauss(mx, my, -1380.0, 470.0, -19.0, 820.0, 590.0, 1.10),
        _rot_gauss(mx, my, -1880.0, 830.0, -19.0, 670.0, 490.0, 0.96),
        _rot_gauss(wx, wy, -1520.0, 1080.0, -15.0, 550.0, 365.0, 0.78),
        _rot_gauss(wx, wy, -1700.0, -20.0, -24.0, 520.0, 355.0, 0.84),

        # 4. East River-Estuary Starport & Foundry Docks (+21 deg along riverbank & -22 deg SE headland)
        _rot_gauss(mx, my, +1640.0, 250.0, +21.0, 760.0, 550.0, 1.10),
        _rot_gauss(mx, my, +2160.0, -110.0, -22.0, 710.0, 540.0, 1.08),
        _rot_gauss(wx, wy, +2020.0, 675.0, +22.0, 650.0, 465.0, 0.88),
        _rot_gauss(wx, wy, +2520.0, 270.0, -18.0, 510.0, 375.0, 0.78),

        # 5. Winding Upper River-Valley Commuter Town (substantial satellite river city at +28 deg!)
        _rot_gauss(mx, my, +1860.0, 2140.0, +28.0, 760.0, 530.0, 1.08),
        _rot_gauss(wx, wy, +2300.0, 2450.0, +32.0, 530.0, 385.0, 0.84),
        _rot_gauss(wx, wy, +1380.0, 2040.0, +20.0, 510.0, 365.0, 0.82),

        # 6. High Western Ridge Terraced Research Town (WNW wooded ridge spur at -16 deg!)
        _rot_gauss(mx, my, -2780.0, 1340.0, -16.0, 670.0, 455.0, 1.04),
        _rot_gauss(wx, wy, -3180.0, 1520.0, -18.0, 490.0, 345.0, 0.80),

        # 7. Far-West Sheltered Cove Timber-Concrete Maritime Town (+34 deg hugging cove beach!)
        _rot_gauss(mx, my, -4120.0, -260.0, +34.0, 720.0, 465.0, 1.06),
        _rot_gauss(wx, wy, -4440.0, -480.0, +40.0, 490.0, 345.0, 0.86),
        _rot_gauss(wx, wy, -3760.0, -60.0, +22.0, 470.0, 325.0, 0.78),

        # 8. Far-East Offshore Petro-Refinery & Tanker Peninsula (-24 deg curved SE industrial spit!)
        _rot_gauss(mx, my, +3780.0, -560.0, -24.0, 720.0, 465.0, 1.08),
        _rot_gauss(wx, wy, +3540.0, -180.0, -24.0, 510.0, 365.0, 0.86),
    ]

    d_raw = max(kernels)
    overlap = sum(v for v in kernels if v > 0.12) - d_raw
    d = min(1.2, d_raw + 0.16 * min(0.65, max(0.0, overlap)))

    # Smooth C1 continuous organic wooded ravine wedges carving naturally into outer core perimeters!
    rav = math.sin(x / 250.0 + 1.0 * math.cos(y / 220.0)) * math.cos((x - 1.2 * y) / 195.0)
    d = d * (1.0 - 0.16 * max(0.0, 1.0 - d) * rav)
    return max(0.0, d)


# ===========================================================================
# 2B. Shared Registry of 46 Cohesive Mini-Neighborhood Patches on Paved City Ground
#     (`PatchSpec` & helpers imported cleanly from reusable `city_gen.neighborhood_patch_generator`!)
# ===========================================================================
NEIGHBORHOOD_PATCHES: tuple[PatchSpec, ...] = (
    # --- CORRIDOR 1: Winding Arden River Estuary & Valley Corridor (13 patches — Star of Shot 3!) ---
    PatchSpec("p_riv_w1_terrace",      1,   940.0, 1280.0, +30.0, 4, 3, "stepped",    "valley",  "d1_crescent_capitol"),
    PatchSpec("p_riv_w2_mid_bridge",   1,  1380.0, 1595.0, +30.0, 3, 3, "courtyard",  "valley",  "d5_upper_river_valley_town", bridgehead=True),
    PatchSpec("p_riv_w3_slope_nw",     2,  1020.0, 1740.0, +18.0, 5, 4, "l_shape",    "valley",  "d5_upper_river_valley_town"),
    PatchSpec("p_riv_w4_foothill",     3,   740.0, 2060.0, +12.0, 3, 3, "rect_bevel", "valley",  "d5_upper_river_valley_town"),
    PatchSpec("p_riv_w5_upper_w",      2,  1180.0, 2520.0, +22.0, 5, 4, "crescent",   "valley",  "d5_upper_river_valley_town"),
    PatchSpec("p_riv_w6_canyon_nw",    3,  1540.0, 2760.0, +30.0, 3, 3, "courtyard",  "valley",  "d5_upper_river_valley_town"),
    PatchSpec("p_riv_e1_east_bank",    2,  1610.0, 1085.0, +32.0, 5, 4, "ridge_bar",  "foundry", "d4_east_estuary_starport_foundry"),
    PatchSpec("p_riv_e2_foundry_n",    1,  2240.0, 1150.0, +18.0, 4, 3, "l_shape",    "foundry", "d4_east_estuary_starport_foundry"),
    PatchSpec("p_riv_e3_mid_bridge",   1,  1885.0, 1405.0, +28.0, 3, 3, "courtyard",  "valley",  "d5_upper_river_valley_town", bridgehead=True),
    PatchSpec("p_riv_e4_east_meadow",  2,  2600.0, 1310.0, +12.0, 5, 4, "stepped",    "foundry", "d4_east_estuary_starport_foundry"),
    PatchSpec("p_riv_e5_river_bend",   2,  2440.0, 1740.0, +24.0, 5, 4, "rect_bevel", "valley",  "d5_upper_river_valley_town"),
    PatchSpec("p_riv_e6_ne_foothill",  3,  2860.0, 2240.0, +20.0, 3, 3, "rect_bevel", "valley",  "d5_upper_river_valley_town"),
    PatchSpec("p_riv_e7_canyon_ne",    3,  2680.0, 2780.0, +34.0, 3, 3, "courtyard",  "valley",  "d5_upper_river_valley_town"),

    # --- CORRIDOR 2: SW Headland, Coastal Stone Road & Far-West Cove Belt (10 patches — Star of Shot 4!) ---
    PatchSpec("p_sw_1_citadel_gate",   1, -2250.0, -320.0, -24.0, 4, 3, "rect_bevel", "naval",   "d2_west_harbor_ridge", bridgehead=True),
    PatchSpec("p_sw_2_headland_crest", 2, -2660.0, -400.0, -12.0, 6, 4, "ridge_bar",  "cove",    "d7_far_west_cove_maritime"),
    PatchSpec("p_sw_3_headland_west",  2, -3040.0, -365.0, +14.0, 6, 4, "crescent",   "cove",    "d7_far_west_cove_maritime"),
    PatchSpec("p_sw_4_cove_bridge",    1, -3405.0, -285.0, +22.0, 4, 3, "courtyard",  "cove",    "d7_far_west_cove_maritime", bridgehead=True),
    PatchSpec("p_sw_5_headland_n",     2, -2480.0,  160.0, -18.0, 5, 4, "l_shape",    "midtown", "d2_west_harbor_ridge"),
    PatchSpec("p_sw_6_west_saddle",    2, -2960.0,  260.0, -10.0, 5, 4, "stepped",    "cove",    "d7_far_west_cove_maritime"),
    PatchSpec("p_sw_7_cove_hills_e",   2, -3420.0,  360.0, +18.0, 5, 4, "rect_bevel", "cove",    "d7_far_west_cove_maritime"),
    PatchSpec("p_sw_8_cove_bluff_n",   3, -4060.0,  420.0, +28.0, 3, 3, "courtyard",  "cove",    "d7_far_west_cove_maritime"),
    PatchSpec("p_sw_9_cape_outpost",   3, -4560.0,  150.0, +36.0, 3, 3, "rect_bevel", "cove",    "d7_far_west_cove_maritime"),
    PatchSpec("p_sw_10_pine_saddle",   3, -3540.0,  780.0,  -8.0, 3, 3, "courtyard",  "cove",    "d6_west_ridge_research_suburb"),

    # --- CORRIDOR 3: West Midtown <-> High Western Ridge & NW Foothills (8 patches — Shot 4 & Shot 1!) ---
    PatchSpec("p_wr_1_ridge_south",    1, -2500.0,  540.0, -18.0, 4, 3, "stepped",    "alpine",  "d6_west_ridge_research_suburb"),
    PatchSpec("p_wr_2_north_slope",    1, -1920.0, 1580.0, -16.0, 4, 3, "l_shape",    "midtown", "d2_west_harbor_ridge"),
    PatchSpec("p_wr_3_ridge_west",     2, -3560.0, 1340.0, -20.0, 5, 4, "ridge_bar",  "alpine",  "d6_west_ridge_research_suburb"),
    PatchSpec("p_wr_4_ridge_north",    2, -2860.0, 2000.0, -14.0, 5, 4, "crescent",   "alpine",  "d6_west_ridge_research_suburb"),
    PatchSpec("p_wr_5_nw_foothill_e",  2, -2260.0, 2020.0, -10.0, 5, 4, "rect_bevel", "alpine",  "d6_west_ridge_research_suburb"),
    PatchSpec("p_wr_6_nw_hamlet_w",    3, -3960.0, 1520.0, -16.0, 3, 3, "rect_bevel", "alpine",  "d6_west_ridge_research_suburb"),
    PatchSpec("p_wr_7_nw_hamlet_n",    3, -3340.0, 2180.0, -12.0, 3, 3, "courtyard",  "alpine",  "d6_west_ridge_research_suburb"),
    PatchSpec("p_wr_8_cove_ridge",     3, -4020.0,  940.0, +16.0, 3, 3, "rect_bevel", "cove",    "d7_far_west_cove_maritime"),

    # --- CORRIDOR 4: Northern Capitol Foothill Greenbelt (8 patches — Shot 1, Shot 3 & Shot 6!) ---
    PatchSpec("p_nth_1_uptown_w",      1, -1140.0, 1620.0, -12.0, 4, 3, "crescent",   "civic",   "d1_crescent_capitol"),
    PatchSpec("p_nth_2_uptown_c",      1,  -360.0, 1660.0,  +4.0, 4, 3, "courtyard",  "civic",   "d1_crescent_capitol"),
    PatchSpec("p_nth_3_uptown_e",      1,   420.0, 1620.0, +14.0, 4, 3, "stepped",    "civic",   "d1_crescent_capitol", vista_terrace=True),
    PatchSpec("p_nth_4_pine_w",        2, -1480.0, 2080.0, -14.0, 5, 4, "l_shape",    "civic",   "d2_west_harbor_ridge"),
    PatchSpec("p_nth_5_pine_c",        2,  -640.0, 2120.0,  +6.0, 5, 4, "courtyard",  "civic",   "d1_crescent_capitol"),
    PatchSpec("p_nth_6_pine_e",        2,   180.0, 2100.0, +16.0, 5, 4, "ridge_bar",  "civic",   "d1_crescent_capitol"),
    PatchSpec("p_nth_7_hamlet_w",      3, -1020.0, 2540.0,  -6.0, 3, 3, "courtyard",  "civic",   "d1_crescent_capitol"),
    PatchSpec("p_nth_8_hamlet_e",      3,   -80.0, 2560.0, +10.0, 3, 3, "rect_bevel", "civic",   "d1_crescent_capitol"),

    # --- CORRIDOR 5: East Foundry Foothills & Refinery Hinterland (7 patches — Star of Shot 5!) ---
    PatchSpec("p_est_1_foundry_hill",  1,  2860.0,  920.0, -14.0, 4, 3, "stepped",    "foundry", "d4_east_estuary_starport_foundry"),
    PatchSpec("p_est_2_channel_n",     1,  3080.0,  460.0, -20.0, 4, 3, "l_shape",    "foundry", "d4_east_estuary_starport_foundry"),
    PatchSpec("p_est_3_refinery_n",    2,  3760.0,  340.0, -18.0, 5, 4, "ridge_bar",  "foundry", "d8_far_east_refinery_peninsula"),
    PatchSpec("p_est_4_east_ridge",    2,  3340.0, 1080.0, -12.0, 5, 4, "courtyard",  "foundry", "d4_east_estuary_starport_foundry"),
    PatchSpec("p_est_5_east_valley",   2,  2920.0, 1620.0, +12.0, 5, 4, "rect_bevel", "valley",  "d5_upper_river_valley_town"),
    PatchSpec("p_est_6_far_east_h",    3,  4280.0,  260.0, -26.0, 3, 3, "rect_bevel", "foundry", "d8_far_east_refinery_peninsula"),
    PatchSpec("p_est_7_east_foothill", 3,  3880.0,  960.0, -10.0, 3, 3, "courtyard",  "foundry", "d8_far_east_refinery_peninsula"),
)


_PATCH_ACCEL: list[tuple[PatchSpec, float, float, float, float, float, float, float, list[tuple[float, float]]]] = []


def _ensure_patch_accel() -> None:
    if _PATCH_ACCEL:
        return
    for p in NEIGHBORHOOD_PATCHES:
        pitch = patch_tile_pitch(p)
        hx, hy, rad = patch_world_bounds(p)
        cells_local = [
            ((ix - 0.5 * (p.nx - 1)) * pitch, (iy - 0.5 * (p.ny - 1)) * pitch)
            for ix, iy in patch_active_cells(p)
        ]
        c_ang = math.cos(math.radians(-p.yaw_deg))
        s_ang = math.sin(math.radians(-p.yaw_deg))
        _PATCH_ACCEL.append((p, pitch, hx, hy, rad, c_ang, s_ang, 0.5 * pitch + 2.0, cells_local))


def patch_crust_weight(x: float, y: float) -> float:
    """Fast smooth [0..1] paved city ground crust directly beneath all 46 Cohesive Mini-Neighborhood Patches."""
    _ensure_patch_accel()
    best = 0.0
    for p, _pitch, _hx, _hy, rad, c_ang, s_ang, half_t, cells_local in _PATCH_ACCEL:
        dx, dy = x - p.cx, y - p.cy
        if dx * dx + dy * dy > rad * rad:
            continue
        lx = dx * c_ang - dy * s_ang
        ly = dx * s_ang + dy * c_ang
        # Exact Chebyshev distance to the nearest active paved tile in this patch!
        min_edge = 1e9
        for clx, cly in cells_local:
            d_edge = max(abs(lx - clx), abs(ly - cly)) - half_t
            if d_edge < min_edge:
                min_edge = d_edge
        if min_edge <= 12.0:
            w = 1.0 - _smoothstep(-2.0, 12.0, min_edge)
            if w > best:
                best = w
                if best >= 0.999:
                    return 1.0
    return best


def in_east_starport_apron(x: float, y: float) -> bool:
    """True inside the colossal angled (+21 deg) East River-Estuary 6-Hangar Starport Apron."""
    lx, ly = world_to_local(x, y, STARPORT_ORIGIN, STARPORT_YAW)
    return (-300.0 <= lx <= +300.0) and (-168.0 <= ly <= +184.0)


def in_capitol_hero_zone(x: float, y: float) -> bool:
    """True inside the angled (+6 deg) Ring 1 Capitol, Spire, Diplomatic Starport, Botanical Park & Concourse clear zones."""
    lx, ly = world_to_local(x, y, CAPITOL_ORIGIN, CAPITOL_YAW)
    # Capitol Ceremonial Forecourt & Dome
    if -92.0 <= lx <= +92.0 and -96.0 <= ly <= +188.0:
        return True
    # Senate Breathing Plaza & 540 m Concord Spire Podium
    if -92.0 <= lx <= +92.0 and +196.0 <= ly <= +412.0:
        return True
    # Diplomatic West Starport Apron
    if -418.0 <= lx <= -108.0 and -118.0 <= ly <= +36.0:
        return True
    # Walled Capitol Botanical Park
    if -216.0 <= lx <= -104.0 and +228.0 <= ly <= +388.0:
        return True
    # Enterable Meridian Grand Central Transit Concourse
    if +546.0 <= lx <= +612.0 and -36.0 <= ly <= +36.0:
        return True
    return False


def urban_crust_weight(x: float, y: float) -> float:
    """Smooth [0.0..1.0] urban concrete ground crust blend for terrain shaders:
      - Full concrete/stone urban ground inside the 8 expanded multi-angle cores AND directly beneath
        all 46 Cohesive Mini-Neighborhood Patches!
      - Clean uninterrupted emerald Arden pine forest everywhere in between!"""
    if is_water(x, y):
        return 0.0
    if is_citadel_island(x, y) or in_east_starport_apron(x, y) or in_capitol_hero_zone(x, y):
        return 1.0
    d = urban_density(x, y)
    noise = 0.05 * math.sin(x / 110.0 + 0.8 * math.cos(y / 115.0))
    core_w = _smoothstep(0.45, 0.58, d + noise)
    if core_w >= 0.999:
        return 1.0
    pw = patch_crust_weight(x, y)
    return max(core_w, pw)


def dominant_district(x: float, y: float) -> tuple[str, float]:
    """Returns (district_id, local_yaw_deg) for any land coordinate across all 8 asymmetric districts."""
    if is_citadel_island(x, y):
        return ("d3_citadel_headland", CITADEL_YAW)
    if in_east_starport_apron(x, y):
        return ("d4_east_estuary_starport_foundry", STARPORT_YAW)
    if x > 2920.0 and y < 500.0:
        return ("d8_far_east_refinery_peninsula", -24.0)
    if x < -3320.0 and y < 480.0:
        return ("d7_far_west_cove_maritime", +34.0)

    # Distance-weighted nearest asymmetric district core
    centers = [
        ("d1_crescent_capitol", 10.0, 520.0, +6.0, 1.0),
        ("d1_crescent_capitol", 460.0, 580.0, -8.0, 1.05),
        ("d2_west_harbor_ridge", -1480.0, 520.0, -19.0, 0.92),
        ("d4_east_estuary_starport_foundry", 1880.0, 120.0, +21.0, 0.95),
        ("d5_upper_river_valley_town", 1860.0, 2140.0, +28.0, 0.94),
        ("d6_west_ridge_research_suburb", -2780.0, 1340.0, -16.0, 1.02),
        ("d7_far_west_cove_maritime", -4120.0, -260.0, +34.0, 1.02),
        ("d8_far_east_refinery_peninsula", 3780.0, -560.0, -24.0, 1.0),
    ]
    best_id, best_yaw, best_score = "d1_crescent_capitol", +6.0, 1e18
    for cid, cx, cy, cyaw, w in centers:
        # Respect the winding river estuary as a natural boundary between Capitol (west) & Starport/Foundry (east)!
        if cid == "d1_crescent_capitol" and y < 1480.0 and x > river_center_x(max(220.0, y)):
            continue
        if cid == "d4_east_estuary_starport_foundry" and y < 1480.0 and x < river_center_x(max(220.0, y)):
            continue
        score = math.hypot(x - cx, y - cy) * w
        if score < best_score:
            best_score = score
            best_id = cid
            best_yaw = cyaw
    return (best_id, best_yaw)


def meridian_core_zone(x: float, y: float) -> str:
    """Backwards-compatible zone classifier returning one of the 8 V6 districts or 'wilderness'."""
    if is_water(x, y):
        return "wilderness"
    if urban_density(x, y) < 0.48 and patch_crust_weight(x, y) < 0.25:
        return "wilderness"
    return dominant_district(x, y)[0]


def is_inside_city_perimeter(x: float, y: float) -> bool:
    """True inside paved urban cores OR paved Cohesive Mini-Neighborhood Patches (blocks wild conifer overlap!)."""
    return urban_crust_weight(x, y) > 0.45


def meridian_city_x_limits() -> tuple[float, float]:
    return (-4650.0, +4450.0)


def meridian_city_north_y(x: float) -> float:
    return 2750.0


def meridian_metro_basin_limits() -> tuple[float, float, float, float]:
    return (-4800.0, +4800.0, -1200.0, +3800.0)


# ===========================================================================
# 2C. Port Meridian V10 — Continuous Multi-Tier Micro-Neighborhood Gradient Field
#     (16 Designer Anchors + ~116 Procedural Micro-Neighborhoods = 132 Seamless Cells!)
# ===========================================================================
def build_port_meridian_micro_field(
    seed: int = 202610,
    *,
    tier: str = "capital",
) -> MicroNeighborhoodField:
    """Builds Port Meridian V10's 132-cell continuous C∞ multi-knob micro-neighborhood gradient field.

    Shared identically by `arden_meridian_city_builder.py` and `preview_arden_meridian.py` so every
    building, alley, skybridge, hidden catwalk, micro-prop, interior & gradient map reads the exact
    same smooth continuous field!
    """
    if tier != "capital":
        return MicroNeighborhoodField.generate(
            bounds=(-520.0, 520.0, -240.0, 820.0),
            target_count=32,
            designer_anchors=[
                DesignerAnchor("Town Civic Plaza", 10.0, 345.0, 120.0, "civic_plaza", 0.84, 0.08, 0.10, 0.84, 0.86, 0.28, weight=4.5),
                DesignerAnchor("Dockside Market", 240.0, 220.0, 110.0, "market_bazaar", 0.46, 0.44, 0.32, 0.82, 0.44, 0.56, weight=4.2),
                DesignerAnchor("Foundry Siding", 380.0, 60.0, 110.0, "industrial_cargo", 0.22, 0.62, 0.88, 0.36, 0.32, 0.72, weight=4.5),
            ],
            seed=seed,
            planet_style="temperate_town",
        )

    anchors: list[DesignerAnchor] = [
        # District 1: Crescent Capitol & Luxury Financial Core
        DesignerAnchor("Capitol Crescent", 10.0, 420.0, 300.0, "civic_plaza", 0.96, 0.03, 0.04, 0.90, 0.96, 0.20, weight=5.0, macro_district="d1_crescent_capitol"),
        DesignerAnchor("Silverline Luxury Promenade", 340.0, 410.0, 260.0, "luxury_shopping", 0.94, 0.04, 0.05, 0.94, 0.86, 0.16, weight=4.6, macro_district="d1_crescent_capitol"),
        DesignerAnchor("Aurelian Diplomatic Terrace", -290.0, 490.0, 240.0, "civic_plaza", 0.92, 0.04, 0.06, 0.78, 0.90, 0.22, weight=4.4, macro_district="d1_crescent_capitol"),
        DesignerAnchor("Uptown Skygarden Heights", -160.0, 1020.0, 240.0, "high_rise_living", 0.84, 0.10, 0.08, 0.76, 0.72, 0.24, weight=4.0, macro_district="d1_crescent_capitol"),
        # 645 m Seamless West-Harbor Gradient Corridor (X=-1755, Y=665 -> 450 -> 235 -> 20, level Z=27.2 m!)
        DesignerAnchor("Belvedere Civic Plaza", V10_CORRIDOR_X, 665.0, 200.0, "civic_plaza", 0.93, 0.03, 0.05, 0.88, 0.92, 0.18, weight=5.5, macro_district="d2_west_harbor_ridge"),
        DesignerAnchor("Saffron Terrace Market", V10_CORRIDOR_X, 450.0, 180.0, "market_bazaar", 0.54, 0.34, 0.20, 0.88, 0.52, 0.48, weight=5.0, macro_district="d2_west_harbor_ridge"),
        DesignerAnchor("Cinderhook Alley Warren", V10_CORRIDOR_X, 235.0, 185.0, "underworld_warren", 0.16, 0.90, 0.50, 0.74, 0.11, 0.84, weight=5.5, macro_district="d2_west_harbor_ridge"),
        DesignerAnchor("West-Basin Freight Yard", V10_CORRIDOR_X, 20.0, 200.0, "industrial_cargo", 0.26, 0.52, 0.92, 0.34, 0.36, 0.68, weight=5.5, macro_district="d2_west_harbor_ridge"),
        # Remaining Regional Anchors Across All 8 Districts
        DesignerAnchor("Hillside Artisan Quarter", -1280.0, 440.0, 220.0, "low_rise_living", 0.62, 0.25, 0.14, 0.72, 0.64, 0.44, weight=4.0, macro_district="d2_west_harbor_ridge"),
        DesignerAnchor("West Ridge Bio-Observatory", -2780.0, 1340.0, 280.0, "research_campus", 0.86, 0.05, 0.14, 0.56, 0.82, 0.14, weight=4.4, macro_district="d6_west_ridge_research_suburb"),
        DesignerAnchor("Sheltered Cove Artisan Wharf", -4100.0, -240.0, 260.0, "low_rise_living", 0.48, 0.36, 0.28, 0.68, 0.54, 0.58, weight=4.0, macro_district="d7_far_west_cove_maritime"),
        DesignerAnchor("River-Valley Market Terrace", 1860.0, 2140.0, 280.0, "market_bazaar", 0.60, 0.24, 0.16, 0.82, 0.62, 0.42, weight=4.0, macro_district="d5_upper_river_valley_town"),
        DesignerAnchor("Under-Viaduct Night Market", 1330.0, 210.0, 210.0, "market_bazaar", 0.45, 0.46, 0.28, 0.92, 0.38, 0.60, weight=4.2, macro_district="d4_east_estuary_starport_foundry"),
        DesignerAnchor("Starport Cargo Concourse", 1660.0, 120.0, 250.0, "starport_apron", 0.56, 0.28, 0.64, 0.80, 0.66, 0.28, weight=4.2, macro_district="d4_east_estuary_starport_foundry"),
        DesignerAnchor("Old Foundry Dock-Slums", 2060.0, -140.0, 270.0, "underworld_warren", 0.13, 0.92, 0.58, 0.74, 0.10, 0.86, weight=5.0, macro_district="d4_east_estuary_starport_foundry"),
        DesignerAnchor("Iron-Basin Freight Yards", 3740.0, -560.0, 300.0, "industrial_cargo", 0.20, 0.54, 0.94, 0.32, 0.34, 0.72, weight=5.0, macro_district="d8_far_east_refinery_peninsula"),
    ]

    def _valid_land(x: float, y: float) -> bool:
        if is_water(x, y, shore_margin=16.0, river_margin=18.0):
            return False
        return urban_density(x, y) >= 0.42 or patch_crust_weight(x, y) >= 0.20

    def _geography_prior(x: float, y: float) -> dict[str, Any]:
        dist, _ = dominant_district(x, y)
        d = urban_density(x, y)
        z = meridian_natural_terrain_z(x, y)
        elev_bonus = max(-0.08, min(0.14, (z - 25.0) / 140.0))
        if dist == "d1_crescent_capitol":
            return {
                "wealth": 0.84 + 0.08 * min(1.0, d), "seediness": 0.09, "industrial_density": 0.08,
                "foot_traffic": 0.84, "civic_openness": 0.80, "architectural_age": 0.24, "macro_district": dist,
            }
        if dist == "d2_west_harbor_ridge":
            south_t = max(0.0, min(1.0, (520.0 - y) / 600.0))
            return {
                "wealth": 0.72 - 0.38 * south_t + elev_bonus, "seediness": 0.18 + 0.44 * south_t,
                "industrial_density": 0.16 + 0.42 * south_t, "foot_traffic": 0.70,
                "civic_openness": 0.62 - 0.32 * south_t, "architectural_age": 0.38 + 0.24 * south_t, "macro_district": dist,
            }
        if dist == "d3_citadel_headland":
            return {
                "wealth": 0.76, "seediness": 0.08, "industrial_density": 0.32,
                "foot_traffic": 0.54, "civic_openness": 0.74, "architectural_age": 0.22, "macro_district": dist,
            }
        if dist == "d4_east_estuary_starport_foundry":
            south_t = max(0.0, min(1.0, (650.0 - y) / 900.0))
            return {
                "wealth": 0.36 - 0.20 * south_t, "seediness": 0.56 + 0.28 * south_t,
                "industrial_density": 0.68 + 0.18 * south_t, "foot_traffic": 0.64,
                "civic_openness": 0.26, "architectural_age": 0.70, "macro_district": dist,
            }
        if dist == "d5_upper_river_valley_town":
            return {
                "wealth": 0.62 + elev_bonus, "seediness": 0.22, "industrial_density": 0.18,
                "foot_traffic": 0.66, "civic_openness": 0.66, "architectural_age": 0.42, "macro_district": dist,
            }
        if dist == "d6_west_ridge_research_suburb":
            return {
                "wealth": 0.82 + elev_bonus, "seediness": 0.08, "industrial_density": 0.16,
                "foot_traffic": 0.52, "civic_openness": 0.80, "architectural_age": 0.18, "macro_district": dist,
            }
        if dist == "d7_far_west_cove_maritime":
            return {
                "wealth": 0.44, "seediness": 0.40, "industrial_density": 0.34,
                "foot_traffic": 0.62, "civic_openness": 0.48, "architectural_age": 0.62, "macro_district": dist,
            }
        return {
            "wealth": 0.18, "seediness": 0.62, "industrial_density": 0.88,
            "foot_traffic": 0.34, "civic_openness": 0.26, "architectural_age": 0.74, "macro_district": dist,
        }

    return MicroNeighborhoodField.generate(
        bounds=(-4600.0, 4400.0, -900.0, 2850.0),
        target_count=132,
        designer_anchors=anchors,
        seed=seed,
        is_valid_land_fn=_valid_land,
        geography_prior_fn=_geography_prior,
        blend_sigma_scale=1.08,
        planet_style="temperate_metropolis",
    )


# ===========================================================================
# 3. Natural Coastal-to-Alpine Terrain Z(x, y) & Contour-Following Terraces
# ===========================================================================
def meridian_natural_terrain_z(x: float, y: float) -> float:
    """Smooth natural coastal hills, ridges, coves, tidal river valley & foothills BEFORE urban terrace blending."""
    sy = meridian_shore_y(x)
    d_inland = y - sy

    # 1. Craggy SW granite sea-fortress bluff for Citadel Meridian (-2060, -760, Z=+26.0 m)
    cf = citadel_bluff_factor(x, y)
    citadel_z = 26.2 * _exp_gauss((max(0.0, cf - 0.62) / 0.34) ** 2)

    # Open ocean bathymetry
    if d_inland < -28.0 and citadel_z < 2.0:
        return max(-24.0, -2.6 + d_inland * 0.085)

    if d_inland <= 0.0:
        base_z = max(-14.0, 2.2 + d_inland * 0.24)
    else:
        # Gentle coastal rise climbing into undulating foothills
        coastal_rise = 2.8 + 0.024 * d_inland + 0.0000038 * (d_inland ** 2)

        # Rising Western Coastal Ridge behind West Midtown (-1480, 460) up to High Western Ridge Spur (-2580, 1140)!
        west_ridge = 34.0 * _rot_gauss(x, y, -2520.0, 1180.0, -18.0, 920.0, 560.0, 1.0)
        midtown_slope = 14.0 * _rot_gauss(x, y, -1680.0, 740.0, -19.0, 680.0, 440.0, 1.0)

        # Dramatic Pacific-NW pine bluffs cradling Far-West Sheltered Cove (-4120, -340)
        cove_bluffs = 38.0 * _rot_gauss(x, y, -4380.0, 160.0, +28.0, 660.0, 420.0, 1.0)
        sw_headland_hill = 26.0 * _rot_gauss(x, y, -2820.0, -320.0, -15.0, 540.0, 340.0, 1.0)

        # Keep East Starport & Foundry headland gently sloped near sea level (+3..+22 m)
        starport_flat = _rot_gauss(x, y, 1680.0, 40.0, +18.0, 640.0, 440.0, 1.0)
        refinery_flat = _rot_gauss(x, y, 3740.0, -640.0, -24.0, 640.0, 380.0, 1.0)

        # Organic rolling wooded hills, knolls & gullies (faded smoothly near shoreline)
        fade_in = _smoothstep(0.0, 320.0, d_inland)
        undul = (
            18.0 * math.sin(x / 410.0 + 0.45 * math.cos(y / 380.0)) * math.cos(y / 360.0)
            + 11.5 * math.sin((x * 0.82 - y * 0.58) / 230.0)
            + 6.5 * math.cos((x * 0.55 + y * 0.84) / 145.0)
        ) * fade_in

        base_z = coastal_rise + west_ridge + midtown_slope + cove_bluffs + sw_headland_hill + undul
        # Gently flatten coastal aviation/refinery plains near sea level
        base_z = base_z * (1.0 - 0.72 * starport_flat) + 4.0 * (0.72 * starport_flat)
        base_z = base_z * (1.0 - 0.78 * refinery_flat) + 4.0 * (0.78 * refinery_flat)
        base_z = max(2.0, base_z)

    # 2. Carve the Winding Arden River Estuary & Glacial River Valley cleanly!
    if y >= sy - 30.0:
        rsd = river_signed_dist(x, y)
        # Broad glacial river valley depression extending ~340 m outside each bank
        valley_w = _exp_gauss((max(0.0, rsd) / 310.0) ** 2)
        if y < 2900.0:
            # Tidal estuary river floor cleanly submerged beneath ocean plane (Z = -2.2 m) up to Y≈2700!
            # Gently rises into an alpine stream canyon north of Y=2650
            channel_bed = -8.5 + 24.0 * _smoothstep(2620.0, 3600.0, y)
            bank_target = 3.2 + 0.0085 * max(0.0, y - 220.0)
            base_z = base_z * (1.0 - 0.62 * valley_w) + bank_target * (0.62 * valley_w)
            # Crisp riverbank plunge aligned tightly with rsd=0 so water never spills onto dry wooded banks!
            ch_blend = 1.0 - _smoothstep(-12.0, 22.0, rsd)
            base_z = base_z * (1.0 - ch_blend) + channel_bed * ch_blend
        else:
            # Upper mountain river canyon carving between alpine peaks
            canyon_w = _exp_gauss((max(0.0, rsd) / 240.0) ** 2)
            base_z -= 55.0 * canyon_w

    return max(base_z, citadel_z)


def meridian_terrace_z(x: float, y: float) -> float:
    """Contour-following architectural terrace elevation Z (m):
      - Flat sea-level engineering (`3.2 m`) on Capitol Forecourt/Promenade, Diplomatic Starport,
        East 6-Hangar Starport Apron, Wharf Docks & Far-East Refinery Spit!
      - Stepped `8 m` contour tiers (`3.2, 11.2, 19.2, 27.2, ...`) naturally following curved hills & ridges!"""
    if is_citadel_island(x, y):
        return CITADEL_CENTER[2]
    if in_east_starport_apron(x, y):
        return 3.2

    # V11 Pass 3: Pin the Belvedere Plaza -> Saffron Market -> Cinderhook Alley -> Freight Yard
    # gradient corridor cleanly to `V10_CORRIDOR_BASE_Z` (27.2 m) so terrain mesh stays 1.27 m BELOW paving!
    if (V10_CORRIDOR_X - 96.0) <= x <= (V10_CORRIDOR_X + 96.0) and 0.0 <= y <= 740.0:
        return V10_CORRIDOR_BASE_Z

    # Keep immediate Ring 1 Capitol / Promenade / Diplomatic Starport / Grand Central crisp & exact,
    # while smoothly feathering the surrounding Downtown basin collar (`360 m`) so ZERO 12-16 m
    # artificial quarry cliffs cut across Downtown blocks or streets!
    lx_c, ly_c = world_to_local(x, y, CAPITOL_ORIGIN, CAPITOL_YAW)
    if -440.0 <= lx_c <= +640.0 and -130.0 <= ly_c <= +140.0:
        return 3.2
    if -225.0 <= lx_c <= +110.0 and +140.0 < ly_c <= +412.0:
        if ly_c < 204.0:
            return 3.2
        return 11.2

    # Keep East Foundry Wharf & Far-East Refinery Spit flat marine decks near waterfront
    sy = meridian_shore_y(x)
    if x > 2920.0 and y - sy < 360.0:
        return 3.2
    if x > 1400.0 and y - sy < 240.0 and y < 220.0:
        return 3.2

    # Lock satellite hilltop & cove landing-pad aprons flat on their local terrace plateau (<= 0.00 m tilt)
    if math.hypot(x - 2117.0, y - 2147.9) <= 34.0:
        return 71.2
    if math.hypot(x + 2579.6, y - 1168.1) <= 34.0:
        return 103.2
    if math.hypot(x + 4032.3, y + 68.2) <= 34.0:
        return 11.2

    nz = meridian_natural_terrain_z(x, y)
    # Smooth C1 Downtown Capitol basin collar (`360 m`) so East/North Downtown rises in clean 4 m tiers (3.2 -> 7.2 -> 11.2 -> 15.2)!
    dx_b = max(0.0, abs(lx_c - 100.0) - 520.0)
    dy_b = max(0.0, abs(ly_c - 10.0) - 135.0)
    d_cap = math.hypot(dx_b, dy_b)
    if d_cap < 360.0:
        w_cap = 1.0 - _smoothstep(0.0, 360.0, d_cap)
        nz = nz * (1.0 - w_cap) + 3.2 * w_cap
    # Smooth C1 West Harbor Ridge V10 Corridor collar (`240 m`) so surrounding Midtown terraces blend cleanly into 27.2 m!
    dx_v = max(0.0, abs(x - V10_CORRIDOR_X) - 96.0)
    dy_v = max(0.0, max(0.0 - y, y - 740.0))
    d_v = math.hypot(dx_v, dy_v)
    if d_v < 240.0:
        w_v = 1.0 - _smoothstep(0.0, 240.0, d_v)
        nz = nz * (1.0 - w_v) + V10_CORRIDOR_BASE_Z * w_v

    if nz <= 5.2:
        return 3.2
    # V11 Pass 2: Smooth 4.0 m walkable hillside terraces rounding UP (`>= nz - 1.5 m`)
    # so ZERO streets are buried 7 m underground and ZERO 8 m brutalist cliffs block hillside roads!
    tier = max(0, int(math.ceil((nz - 3.2 - 1.5) / 4.0)))
    return round(3.2 + tier * 4.0, 2)


def meridian_terrain_z(x: float, y: float) -> float:
    """C1-smooth coastal-to-alpine ground elevation Z(x, y):
      - Inside dense urban cores: blends smoothly to `terrace_z - 1.05 m` so ZERO grass pokes
        through paved downtown plazas, while `-14 m` skirts anchor deeply into hillside bedrock.
      - Inside the 46 Cohesive Mini-Neighborhood Patches: gently tucks terrain `-1.0 m` below natural slope
        so paved terrace pads sit 100% clean with zero grass clipping through decks while deep retaining skirts
        anchor firmly into bedrock!
      - Everywhere between cores & patches: 100% untouched rolling emerald Arden pine hills & valleys!"""
    nz = meridian_natural_terrain_z(x, y)
    if is_water(x, y):
        return round(nz, 2)
    if is_citadel_island(x, y):
        return round(max(24.6, nz - 0.8), 2)
    d = urban_density(x, y)
    noise = 0.05 * math.sin(x / 110.0 + 0.8 * math.cos(y / 115.0))
    # V11 Pass 2: Reach full `core_w = 1.0` cleanly at outer rim blocks (`d >= 0.46`) so hillside
    # terrain NEVER pokes up through rim streets (`W11` & `W12` underground-street fix!).
    core_w = 1.0 if (in_east_starport_apron(x, y) or in_capitol_hero_zone(x, y)) else _smoothstep(0.34, 0.46, d + noise)
    pw = patch_crust_weight(x, y)
    if core_w <= 0.001 and pw <= 0.001:
        return round(nz, 2)
    z_out = nz
    if core_w > 0.001:
        tz_sub = meridian_terrace_z(x, y) - 1.05
        z_out = nz * (1.0 - core_w) + tz_sub * core_w
    if pw > 0.001 and pw > core_w:
        z_patch = nz - 1.05
        blend = pw * (1.0 - core_w)
        z_out = z_out * (1.0 - blend) + z_patch * blend
    return round(z_out, 2)


# ===========================================================================
# 4. Reusable Parametric CityProfile Presets & Palettes
# ===========================================================================
@dataclass(frozen=True)
class CityProfile:
    site_id: str
    title: str
    subtitle: str
    tier: str
    seed: int
    ring1_half_x: float
    ring1_half_y: float
    ring2_radius_x: float
    ring2_max_y: float
    ring3_radius_x: float
    ring3_max_y: float
    has_concord_spire: bool
    has_concord_capitol: bool
    has_military_superbase: bool
    has_maglev_loop: bool
    starport_pads: int


CITY_PROFILES: dict[str, CityProfile] = {
    "port_meridian": CityProfile(
        site_id="meridian_v2",
        title="Port Meridian",
        subtitle="Planetary Capital & Seat of the Arden Concord — V9.5 Balanced Realistic 5-Layer 3D Pathways, Breathable Multi-Level Skybridges, Discreet Service Catwalks, Connected Sci-Fi Transit & 180-Variant Enterable Interiors",
        tier="capital",
        seed=202607,
        ring1_half_x=680.0,
        ring1_half_y=520.0,
        ring2_radius_x=2500.0,
        ring2_max_y=1500.0,
        ring3_radius_x=4700.0,
        ring3_max_y=3200.0,
        has_concord_spire=True,
        has_concord_capitol=True,
        has_military_superbase=True,
        has_maglev_loop=True,
        starport_pads=4,
    ),
    "port_solace": CityProfile(
        site_id="arden_port_solace",
        title="Port Solace",
        subtitle="Secondary Coastal Trade City on Arden — Organic Gradient Preset",
        tier="secondary",
        seed=202615,
        ring1_half_x=224.0,
        ring1_half_y=224.0,
        ring2_radius_x=672.0,
        ring2_max_y=448.0,
        ring3_radius_x=896.0,
        ring3_max_y=672.0,
        has_concord_spire=False,
        has_concord_capitol=False,
        has_military_superbase=False,
        has_maglev_loop=False,
        starport_pads=2,
    ),
    "meridian_crossing": CityProfile(
        site_id="arden_meridian_crossing",
        title="Meridian Crossing",
        subtitle="Regional Foothill Starport Town on Arden — Organic Gradient Preset",
        tier="town",
        seed=202625,
        ring1_half_x=112.0,
        ring1_half_y=112.0,
        ring2_radius_x=336.0,
        ring2_max_y=224.0,
        ring3_radius_x=448.0,
        ring3_max_y=448.0,
        has_concord_spire=False,
        has_concord_capitol=False,
        has_military_superbase=False,
        has_maglev_loop=False,
        starport_pads=1,
    ),
}

ARDEN_CIVIC_PALETTES: dict[str, dict[str, Any]] = {
    "arden_civic_limestone": {
        "mode": "preserve_native_pbr",
        "climate": "Temperate",
        "wealth": "Pristine",
        "material_override": "/Game/Materials/PBR/Instances/MI_CivicTitanium_Temperate_Pristine",
        "k_wall": {"base_color": [0.86, 0.82, 0.75], "metallic": 0.08, "roughness": 0.46},
        "k_trim": {"base_color": [0.25, 0.31, 0.36], "metallic": 0.76, "roughness": 0.34},
        "k_accent": {"base_color": [0.80, 0.66, 0.38], "metallic": 0.85, "roughness": 0.26},
    },
    "arden_civic_slate_tower": {
        "mode": "preserve_native_pbr",
        "climate": "Temperate",
        "wealth": "Pristine",
        "material_override": "/Game/Materials/PBR/Instances/MI_CivicTitanium_Temperate_Pristine",
        "k_wall": {"base_color": [0.30, 0.36, 0.40], "metallic": 0.65, "roughness": 0.38},
        "k_trim": {"base_color": [0.84, 0.80, 0.72], "metallic": 0.14, "roughness": 0.42},
        "k_accent": {"base_color": [0.18, 0.84, 0.78], "metallic": 0.20, "roughness": 0.30},
    },
    "arden_urban_street": {
        "mode": "preserve_native_pbr",
        "climate": "Temperate",
        "wealth": "Pristine",
        "material_override": "/Game/Materials/PBR/Instances/MI_BrutalistConcrete_Temperate_Pristine",
        "k_wall": {"base_color": [0.64, 0.63, 0.59], "metallic": 0.0, "roughness": 0.60},
        "k_trim": {"base_color": [0.20, 0.24, 0.26], "metallic": 0.10, "roughness": 0.44},
        "k_accent": {"base_color": [0.80, 0.66, 0.38], "metallic": 0.75, "roughness": 0.32},
    },
    "arden_citadel_military": {
        "mode": "preserve_native_pbr",
        "climate": "Temperate",
        "wealth": "Pristine",
        "material_override": "/Game/Materials/PBR/Instances/MI_BrutalistConcrete_Temperate_Pristine",
        "k_wall": {"base_color": [0.34, 0.37, 0.36], "metallic": 0.35, "roughness": 0.56},
        "k_trim": {"base_color": [0.20, 0.25, 0.28], "metallic": 0.78, "roughness": 0.38},
        "k_accent": {"base_color": [0.82, 0.54, 0.18], "metallic": 0.30, "roughness": 0.40},
    },
    "arden_harbor_industrial": {
        "mode": "preserve_native_pbr",
        "climate": "Temperate",
        "wealth": "Standard",
        "material_override": "/Game/Materials/PBR/Instances/MI_IndustrialSteel_Temperate_Frontier",
        "k_wall": {"base_color": [0.40, 0.43, 0.41], "metallic": 0.42, "roughness": 0.58},
        "k_accent": {"base_color": [0.76, 0.48, 0.16], "metallic": 0.25, "roughness": 0.44},
    },
    "arden_industrial_gritty": {
        "mode": "preserve_native_pbr",
        "climate": "Temperate",
        "wealth": "Weathered",
        "material_override": "/Game/Materials/PBR/Instances/MI_IndustrialSteel_Temperate_Frontier",
        "k_wall": {"base_color": [0.24, 0.25, 0.26], "metallic": 0.62, "roughness": 0.72},
        "k_trim": {"base_color": [0.46, 0.30, 0.18], "metallic": 0.54, "roughness": 0.78},
        "k_accent": {"base_color": [0.88, 0.44, 0.10], "metallic": 0.20, "roughness": 0.55},
    },
    "arden_shanty_working": {
        "mode": "preserve_native_pbr",
        "climate": "Temperate",
        "wealth": "Frontier",
        "material_override": "/Game/Materials/PBR/Instances/MI_IndustrialSteel_Temperate_Frontier",
        "k_wall": {"base_color": [0.44, 0.39, 0.33], "metallic": 0.32, "roughness": 0.80},
        "k_trim": {"base_color": [0.26, 0.24, 0.22], "metallic": 0.58, "roughness": 0.74},
        "k_accent": {"base_color": [0.84, 0.48, 0.16], "metallic": 0.15, "roughness": 0.62},
    },
    "arden_oldtown_maritime": {
        "mode": "preserve_native_pbr",
        "climate": "Temperate",
        "wealth": "Frontier",
        "material_override": "/Game/Materials/PBR/Instances/MI_BrutalistConcrete_Temperate_Frontier",
        "k_wall": {"base_color": [0.56, 0.51, 0.44], "metallic": 0.08, "roughness": 0.74},
        "k_trim": {"base_color": [0.42, 0.32, 0.22], "metallic": 0.06, "roughness": 0.78},
        "k_accent": {"base_color": [0.22, 0.58, 0.60], "metallic": 0.32, "roughness": 0.48},
    },
    "arden_alpine_research": {
        "mode": "preserve_native_pbr",
        "climate": "Temperate",
        "wealth": "Pristine",
        "material_override": "/Game/Materials/PBR/Instances/MI_CivicTitanium_Temperate_Pristine",
        "k_wall": {"base_color": [0.91, 0.90, 0.86], "metallic": 0.14, "roughness": 0.36},
        "k_trim": {"base_color": [0.28, 0.36, 0.42], "metallic": 0.74, "roughness": 0.30},
        "k_accent": {"base_color": [0.20, 0.88, 0.86], "metallic": 0.25, "roughness": 0.24},
    },
    "arden_civic_interior": {
        "mode": "preserve_native_pbr",
        "climate": "Temperate",
        "wealth": "Pristine",
        "material_override": "/Game/Materials/PBR/Instances/MI_CivicTitanium_Temperate_Pristine",
        "k_wall": {"base_color": [0.82, 0.80, 0.76], "metallic": 0.12, "roughness": 0.42},
        "k_accent": {"base_color": [0.68, 0.50, 0.26], "metallic": 0.45, "roughness": 0.35},
    },
    "arden_foliage_temperate": {
        "mode": "preserve_native_pbr",
        "climate": "Temperate",
        "wealth": "Natural",
        "material_override": "/Game/Materials/PBR/Instances/MI_CivicTitanium_Temperate_Pristine",
        "k_wall": {"base_color": [0.14, 0.32, 0.14], "metallic": 0.0, "roughness": 0.84},
    },
}


class RegistryCatalog:
    """Resolves 100% of part_ids across modular_master_registry, landmarks, urban_street_kit & groundworks_kit."""

    def __init__(self) -> None:
        if not REGISTRY_PATH.exists():
            raise FileNotFoundError(f"Missing {REGISTRY_PATH}")
        reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        self.parts: dict[str, dict[str, Any]] = {}
        for kit in reg.get("modular_kits", []):
            ue_folder = kit["ue_content_folder"].rstrip("/")
            for p in kit.get("parts", []):
                pid = p["id"]
                bmin = p.get("bounds_min") or [-8.0, -8.0, 0.0]
                bmax = p.get("bounds_max") or [8.0, 8.0, 16.0]
                self.parts[pid] = {
                    "id": pid,
                    "culture": kit["culture"],
                    "ue_mesh": f"{ue_folder}/SM_{pid}.SM_{pid}",
                    "visual_glb": p.get("visual_glb", ""),
                    "triangles": int(p.get("triangles", 0)),
                    "bounds_min": bmin,
                    "bounds_max": bmax,
                }
        if LANDMARKS_MANIFEST_PATH.exists():
            lman = json.loads(LANDMARKS_MANIFEST_PATH.read_text(encoding="utf-8"))
            for lm in lman.get("landmarks", []):
                pid = lm["id"]
                self.parts[pid] = {
                    "id": pid,
                    "culture": "arden_meridian_landmarks",
                    "ue_mesh": lm["ue_static_mesh"],
                    "visual_glb": lm["visual_glb"],
                    "triangles": int(lm.get("triangles", 0)),
                    "bounds_min": lm.get("bounds_min", [-50.0, -50.0, -10.0]),
                    "bounds_max": lm.get("bounds_max", [50.0, 50.0, 100.0]),
                }
        if URBAN_KIT_MANIFEST_PATH.exists():
            uman = json.loads(URBAN_KIT_MANIFEST_PATH.read_text(encoding="utf-8"))
            for up in uman.get("parts", []):
                pid = up["id"]
                self.parts[pid] = {
                    "id": pid,
                    "culture": "urban_street_kit",
                    "ue_mesh": up["ue_static_mesh"],
                    "visual_glb": up["visual_glb"],
                    "triangles": int(up.get("triangles", 0)),
                    "bounds_min": up.get("bounds_min", [-24.0, -24.0, -14.0]),
                    "bounds_max": up.get("bounds_max", [24.0, 24.0, 14.0]),
                }
        if GROUNDWORKS_MANIFEST_PATH.exists():
            gman = json.loads(GROUNDWORKS_MANIFEST_PATH.read_text(encoding="utf-8"))
            for gp in gman.get("parts", gman.get("modules", [])):
                pid = gp["id"]
                self.parts[pid] = {
                    "id": pid,
                    "culture": "groundworks_kit",
                    "ue_mesh": gp["ue_static_mesh"],
                    "visual_glb": gp["visual_glb"],
                    "triangles": int(gp.get("triangles", gp.get("tris", 0))),
                    "bounds_min": gp.get("bounds_min", [-8.0, -8.0, -4.0]),
                    "bounds_max": gp.get("bounds_max", [8.0, 8.0, 4.0]),
                }
        # Load exact-match Tier-3 Seamless Urban Street Intersections Kit (`urb_side_street_cross/t/corner/straight/cap_12m`)
        inter_mf = PROJECT / "SourceAssets" / "generated" / "loc_kit" / "urban_street_intersections_kit" / "urban_street_intersections_kit_manifest.json"
        if inter_mf.exists():
            iman = json.loads(inter_mf.read_text(encoding="utf-8"))
            for ip in iman.get("parts", []):
                pid = ip["id"]
                self.parts[pid] = {
                    "id": pid,
                    "culture": "urban_street_intersections_kit",
                    "ue_mesh": ip["ue_static_mesh"],
                    "visual_glb": ip["visual_glb"],
                    "triangles": int(ip.get("tris", ip.get("triangles", 800))),
                    "bounds_min": ip.get("bounds_min", [-6.0, -6.0, -12.0]),
                    "bounds_max": ip.get("bounds_max", [6.0, 6.0, 1.4]),
                }
        # Load custom Tier-3 Civic Plaza Statues Kit if exported
        statues_mf = PROJECT / "SourceAssets" / "generated" / "loc_kit" / "civic_plaza_statues_kit" / "civic_plaza_statues_kit_manifest.json"
        if statues_mf.exists():
            sman = json.loads(statues_mf.read_text(encoding="utf-8"))
            s_ue = sman.get("ue_content_folder", "/Game/Art/Modular/civic_plaza_statues_kit").rstrip("/")
            for sp in sman.get("parts", sman.get("modules", [])):
                pid = sp["id"]
                self.parts[pid] = {
                    "id": pid,
                    "culture": "civic_plaza_statues_kit",
                    "ue_mesh": sp.get("ue_static_mesh", f"{s_ue}/SM_{pid}.SM_{pid}"),
                    "visual_glb": sp.get("visual_glb", f"SourceAssets/generated/loc_kit/civic_plaza_statues_kit/{pid}.glb"),
                    "triangles": int(sp.get("triangles", sp.get("tris", 12000))),
                    "bounds_min": sp.get("bounds_min", [-2.4, -2.4, 0.0]),
                    "bounds_max": sp.get("bounds_max", [2.4, 2.4, 7.2]),
                }
        # Always provide safe statue fallbacks if manifest wasn't pulled yet
        for spid, bh in (
            ("statue_meridian_navigator_monument_6m", 6.2),
            ("statue_concord_founder_obelisk_7m", 7.2),
            ("statue_kharis_waterbearer_fountain_5m", 5.2),
        ):
            if spid not in self.parts:
                self.parts[spid] = {
                    "id": spid,
                    "culture": "civic_plaza_statues_kit",
                    "ue_mesh": f"/Game/Art/Modular/civic_plaza_statues_kit/SM_{spid}.SM_{spid}",
                    "visual_glb": f"SourceAssets/generated/loc_kit/civic_plaza_statues_kit/{spid}.glb",
                    "triangles": 12000,
                    "bounds_min": [-2.2, -2.2, 0.0],
                    "bounds_max": [2.2, 2.2, bh],
                }
        # Load universal L_-1 Subterranean Subway & Transfer Core Kit (`urban_subway_network_kit`)
        sub_mf = PROJECT / "SourceAssets" / "generated" / "loc_kit" / "urban_subway_network_kit" / "urban_subway_network_kit_manifest.json"
        if sub_mf.exists():
            sdata = json.loads(sub_mf.read_text(encoding="utf-8"))
            for sp in sdata.get("parts", []):
                spid = sp["id"]
                self.parts[spid] = {
                    "id": spid,
                    "culture": "urban_subway_network_kit",
                    "ue_mesh": f"/Game/Art/Modular/urban_subway_network_kit/SM_{spid}.SM_{spid}",
                    "visual_glb": sp["visual_glb"],
                    "triangles": int(sp.get("triangles", 400)),
                    "bounds_min": sp.get("bounds_min", [-16.0, -6.0, 0.0]),
                    "bounds_max": sp.get("bounds_max", [16.0, 6.0, 7.0]),
                }

    def register_dynamic_part(
        self,
        part_id: str,
        *,
        culture: str,
        ue_mesh: str,
        visual_glb: str,
        triangles: int,
        bounds_min: list[float],
        bounds_max: list[float],
    ) -> None:
        self.parts[part_id] = {
            "id": part_id,
            "culture": culture,
            "ue_mesh": ue_mesh,
            "visual_glb": visual_glb,
            "triangles": int(triangles),
            "bounds_min": bounds_min,
            "bounds_max": bounds_max,
        }

    def get(self, part_id: str) -> dict[str, Any]:
        if part_id not in self.parts:
            raise KeyError(f"Part '{part_id}' not found in registry, landmarks, urban_street_kit, or groundworks_kit!")
        return self.parts[part_id]


class SpatialOccupancy:
    """Fast 2D spatial hash ensuring ZERO overlapping structures across multi-angle districts & organic sprawl."""

    def __init__(self, cell_size: float = 48.0) -> None:
        self.cs = cell_size
        self._cells: dict[tuple[int, int], list[tuple[float, float, float]]] = {}

    def add(self, x: float, y: float, radius: float) -> None:
        r = max(2.0, radius)
        ix0 = int(math.floor((x - r) / self.cs))
        ix1 = int(math.floor((x + r) / self.cs))
        iy0 = int(math.floor((y - r) / self.cs))
        iy1 = int(math.floor((y + r) / self.cs))
        item = (x, y, r)
        for iy in range(iy0, iy1 + 1):
            for ix in range(ix0, ix1 + 1):
                self._cells.setdefault((ix, iy), []).append(item)

    def overlaps(self, x: float, y: float, radius: float) -> bool:
        ix0 = int(math.floor((x - radius - 48.0) / self.cs))
        ix1 = int(math.floor((x + radius + 48.0) / self.cs))
        iy0 = int(math.floor((y - radius - 48.0) / self.cs))
        iy1 = int(math.floor((y + radius + 48.0) / self.cs))
        for iy in range(iy0, iy1 + 1):
            for ix in range(ix0, ix1 + 1):
                bucket = self._cells.get((ix, iy))
                if not bucket:
                    continue
                for ox, oy, orad in bucket:
                    md = radius + orad
                    if (x - ox) ** 2 + (y - oy) ** 2 < md * md:
                        return True
        return False


# ===========================================================================
# 5. V6 Blended Core-Mass + Organic Bay + 46 Cohesive Patches CityArchitect
# ===========================================================================
class CityArchitect:
    def __init__(self, catalog: RegistryCatalog, profile: CityProfile) -> None:
        self.cat = catalog
        self.profile = profile
        self.rng = random.Random(profile.seed)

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

        self.occ = SpatialOccupancy(cell_size=48.0)
        self.sprawl_cluster_pts: list[tuple[float, float, float, float, str]] = []  # kept for compatibility
        self.core_footprint_pts: dict[str, list[tuple[float, float, float]]] = {}
        self.patch_reports: list[dict[str, Any]] = []
        self.singleton_buildings_on_grass: int = 0

        # Reusable planet-agnostic SpaceGame `city_gen` procedural engines!
        if INTERIOR_VARIANTS_CATALOG_PATH.exists():
            self.variant_catalog = json.loads(INTERIOR_VARIANTS_CATALOG_PATH.read_text(encoding="utf-8"))
        else:
            self.variant_catalog = generate_and_save_variant_catalog(INTERIOR_VARIANTS_CATALOG_PATH)
        self.variant_picker = InteriorVariantPicker(self.variant_catalog, seed=profile.seed + 77)
        self.enterable_placer = EnterableInteriorPlacer(self.variant_picker)
        self.alley_gen = AlleyAndBlockGenerator(seed=profile.seed + 101)
        self.transit_gen = TransitNetworkGenerator()
        self.patch_gen = NeighborhoodPatchGenerator(seed=profile.seed + 202)
        self.vertical_gen = VerticalLayersGenerator(seed=profile.seed + 303)
        self.micro_field: MicroNeighborhoodField = build_port_meridian_micro_field(
            seed=202610 if profile.tier == "capital" else profile.seed + 505,
            tier=profile.tier,
        )
        self.v10_neighborhood_anchors: dict[str, dict[str, Any]] = {}
        self._v10_corridor_box: tuple[float, float, float, float] = (
            V10_CORRIDOR_X - 70.0, V10_CORRIDOR_X + 70.0, V10_CORRIDOR_Y_SOUTH - 38.0, V10_CORRIDOR_Y_NORTH + 52.0,
        )
        self.landscaped_plaza_centers: list[tuple[float, float, float]] = []  # (x, y, radius_m) exempt from empty-void check!
        self.v11_street_view_candidates: list[dict[str, Any]] = []  # Real city-block streets & alleys for uncurated audit!
        self.v11_catwalk_anchors: list[dict[str, Any]] = []  # OBB-verified wall-anchored Seedy/Industrial steel catwalks!
        self.audited_block_parcels: list[tuple[float, float, float]] = []  # (cx, cy, yaw_deg) dense urban blocks audited without protruding beige plinths!
        self.skypath_network_report: dict[str, Any] = {}
        self.street_curb_alignment_report: dict[str, Any] = {}
        self.transit_report: dict[str, Any] = {}
        self.east_alley_info: dict[str, Any] = {}
        self.west_cove_promenade_info: dict[str, Any] = {}
        self.rooftop_candidates: list[tuple[float, float, float, float, str, str, int]] = []
        self.showcase_anchors: dict[str, dict[str, Any]] = {}
        self.maze_fork_anchors: dict[str, dict[str, Any]] = {}
        self.district_lot_grids: list[tuple[str, tuple[float, float], float, str, dict[tuple[int, int], tuple[float, float, float]]]] = []
        self.pathway_graphs: dict[str, PathwayGraph] = {}
        self.pathway_district_reports: dict[str, dict[str, Any]] = {}
        self._v9_hub_centers: list[tuple[float, float]] = []
        self._mkst_used: set[str] = set()
        self._mkvm_used: set[str] = set()

        self.building_counts: dict[str, int] = {"ring1": 0, "ring2": 0, "ring3": 0}
        self.band_buildings: dict[str, int] = {
            "band1_core": 0,
            "band2_inner": 0,
            "patch_tier1_terrace": 0,
            "patch_tier2_village": 0,
            "patch_tier3_hamlet": 0,
        }
        self.region_buildings: dict[str, int] = {}
        self.instance_counts: dict[str, int] = {"ring1": 0, "ring2": 0, "ring3": 0}
        self.street_stats: dict[str, int] = {
            "scifi_grand_promenades": 0,
            "octagonal_concourse_plazas": 0,
            "side_streets_12m": 0,
            "gw_stone_concourses": 0,
            "gw_stone_plaza_nodes": 0,
            "gw_industrial_deckways": 0,
            "gw_industrial_junctions": 0,
            "gw_frontier_boardwalks": 0,
            "gw_gravel_trails": 0,
            "gw_plaza_courtyard_tiles": 0,
            "gw_terrace_pads_24m": 0,
            "gw_terrace_pads_12m": 0,
            "gw_retaining_walls": 0,
            "gw_stairs_and_ramps": 0,
            "gw_security_fences": 0,
            "city_block_plinths": 0,
            "mag_skyway_viaducts": 0,
            "mag_skyway_ramps": 0,
            "shopfront_arcades": 0,
            "grand_civic_stairs": 0,
            "pedestrian_skywalks": 0,
            "harbor_quays": 0,
            "dense_midrise_rows": 0,
            "courtyard_blocks": 0,
            "transit_hub_plazas": 0,
            "commercial_gallerias": 0,
            "freight_rail_yards": 0,
            "procedural_back_alleys": 0,
            "noodle_alley_conduits": 0,
            "skybridge_galleria_passages": 0,
            "hillside_terrace_townhomes": 0,
            "elevated_tram_maglev_hubs": 0,
            "underground_tram_stations": 0,
            "articulated_street_trams": 0,
            "maglev_train_cars": 0,
            "tram_boarding_shelters": 0,
            "tier1_micro_props": 0,
            "mkst_urban_streetscape_props": 0,
            "mkvm_vertical_pathway_props": 0,
            "mkst_stair_flights": 0,
            "station_escalator_banks": 0,
            "panoramic_turbolifts": 0,
        }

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
        if pal_name in self._pal_idx:
            return self._pal_idx[pal_name]
        if pal_name not in ARDEN_CIVIC_PALETTES:
            raise KeyError(f"Unknown palette: {pal_name}")
        idx = len(self._palettes)
        self._palettes.append(pal_name)
        self._pal_idx[pal_name] = idx
        return idx

    def _ring_of(self, x: float, y: float) -> int:
        lx, ly = world_to_local(x, y, CAPITOL_ORIGIN, CAPITOL_YAW)
        if abs(lx) <= self.profile.ring1_half_x and -140.0 <= ly <= self.profile.ring1_half_y:
            return 1
        if abs(x) <= self.profile.ring2_radius_x and -900.0 <= y <= self.profile.ring2_max_y:
            return 2
        return 3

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
        palette: str = "arden_civic_limestone",
        ring: int = 1,
        district: str = "d1_crescent_capitol",
        is_building: bool = False,
        building_weight: int = 1,
        band: str | None = None,
    ) -> None:
        # Micro-neighborhood theme purity guard:
        # - Replace luxury brass/glass balustrades & mkhs_* props in slum/industrial docks with rugged Nanite barriers/props.
        # - Replace stray underworld grunge mku_* props in upper-transition & rich civic neighborhoods (wealth >= 0.68).
        if part_id.startswith("mkhs_"):
            ns_g = self.micro_field.sample(float(x), float(y))
            if part_id == "mkhs_curved_brass_glass_balustrade_4m" and (ns_g.wealth < 0.48 or ns_g.seediness >= 0.52):
                part_id = "mku_battered_concrete_bollard_row_4m"
                palette = "arden_industrial_gritty"
            elif ns_g.wealth < 0.45 or ns_g.seediness >= 0.52:
                part_id = {
                    "mkhs_sculpted_olive_tree_planter_3m": "mkst_tree_grate_planter_bed_4m",
                    "mkhs_brass_wayfinding_monolith_3m": "mkvm_holo_alley_directory_wall_3m",
                    "mkhs_illuminated_arch_portal_4m": "mkvm_alley_overhead_lantern_span_6m",
                }.get(part_id, "mku_battered_concrete_bollard_row_4m")
                palette = "arden_industrial_gritty" if part_id.startswith("mku_") else "arden_shanty_working"
        elif part_id.startswith("mku_"):
            ns_g = self.micro_field.sample(float(x), float(y))
            if (ns_g.wealth >= 0.62 and ns_g.seediness <= 0.32) or (ns_g.wealth >= 0.50 and ns_g.seediness <= 0.34 and ns_g.industrial_density < 0.50):
                part_id = {
                    "mku_worn_holo_menu_board_2m": "mkst_neighborhood_holo_map_kiosk_3m",
                    "mku_exposed_breaker_bank_2m": "mkst_public_comm_booth_pod_3m",
                    "mku_battered_concrete_bollard_row_4m": "mkst_low_path_bollard_cluster_4m",
                }.get(part_id, "mkst_tree_grate_planter_bed_4m")
                palette = "arden_civic_limestone"

        bi = self._ensure_block(part_id)
        pi = self._ensure_palette(palette)
        row = [bi, pi, round(float(x), 2), round(float(y), 2), round(float(z), 2), round(float(yaw), 2)]
        if abs(pitch) > 1e-3 or abs(roll) > 1e-3 or abs(scale - 1.0) > 1e-3:
            row.extend([round(float(pitch), 2), round(float(roll), 2), round(float(scale), 3)])
        self.instances.append(row)
        rkey = f"ring{ring}"
        self.instance_counts[rkey] += 1
        if is_building:
            self.building_counts[rkey] += building_weight
            self.region_buildings[district] = self.region_buildings.get(district, 0) + building_weight
            if band and band in self.band_buildings:
                self.band_buildings[band] += building_weight
            else:
                d = urban_density(x, y)
                if d >= 0.72:
                    self.band_buildings["band1_core"] += building_weight
                else:
                    self.band_buildings["band2_inner"] += building_weight

        stat_map = {
            "urb_boulevard_4lane_32m": "scifi_grand_promenades",
            "urb_intersection_plaza_32m": "octagonal_concourse_plazas",
            "urb_side_street_24m": "side_streets_12m",
            "gw_paved_road_straight_16m": "gw_stone_concourses",
            "gw_paved_road_intersection_16m": "gw_stone_plaza_nodes",
            "gw_industrial_deckway_16m": "gw_industrial_deckways",
            "gw_industrial_junction_16m": "gw_industrial_junctions",
            "gw_frontier_boardwalk_12m": "gw_frontier_boardwalks",
            "gw_gravel_dirt_track_16m": "gw_gravel_trails",
            "gw_plaza_courtyard_tile_16m": "gw_plaza_courtyard_tiles",
            "gw_concrete_terrace_pad_24m": "gw_terrace_pads_24m",
            "gw_concrete_terrace_pad_12m": "gw_terrace_pads_12m",
            "gw_retaining_embankment_wall_16m": "gw_retaining_walls",
            "gw_concrete_grand_stairs_8m": "gw_stairs_and_ramps",
            "gw_access_ramp_12m": "gw_stairs_and_ramps",
            "gw_perimeter_security_fence_12m": "gw_security_fences",
            "urb_city_block_plinth_48m": "city_block_plinths",
            "urb_highway_viaduct_48m": "mag_skyway_viaducts",
            "urb_highway_onramp_40m": "mag_skyway_ramps",
            "urb_shopfront_arcade_24m": "shopfront_arcades",
            "urb_grand_civic_stairs_16m": "grand_civic_stairs",
            "urb_pedestrian_skywalk_24m": "pedestrian_skywalks",
            "urb_harbor_promenade_quay_48m": "harbor_quays",
            "urb_dense_midrise_row_48m": "dense_midrise_rows",
            "urb_courtyard_block_48m": "courtyard_blocks",
            "urb_transit_hub_plaza_48m": "transit_hub_plazas",
            "urb_commercial_galleria_48m": "commercial_gallerias",
            "urb_freight_rail_yard_48m": "freight_rail_yards",
            "urb_back_alley_16m": "procedural_back_alleys",
            "cdi3_underworld_noodle_alley_block_24m": "noodle_alley_conduits",
            "cdi3_skybridge_arcade_galleria_28m": "skybridge_galleria_passages",
            "cdi3_hillside_terrace_townhomes_24m": "hillside_terrace_townhomes",
            "cdi3_elevated_tram_maglev_transfer_hub_32m": "elevated_tram_maglev_hubs",
            "cdi2_interior_underground_tram_station_24m": "underground_tram_stations",
            "mktr_street_tram_articulated_car_12m": "articulated_street_trams",
            "mktr_maglev_lead_cab_car_14m": "maglev_train_cars",
            "mktr_maglev_passenger_coach_14m": "maglev_train_cars",
            "mktr_tram_boarding_canopy_shelter_10m": "tram_boarding_shelters",
            "mktr_platform_bench_and_shelter_6m": "tram_boarding_shelters",
        }
        if part_id in stat_map:
            self.street_stats[stat_map[part_id]] += 1
        if part_id.startswith(("mk_", "mkl_", "mkf_", "mkh_", "mku_", "mkhs_", "mktr_", "mkst_", "mkvm_", "mkv_", "mkv2_")):
            self.street_stats["tier1_micro_props"] += 1
        if part_id.startswith("mkvm_"):
            self.street_stats["mkvm_vertical_pathway_props"] += 1
            self._mkvm_used.add(part_id)
        if part_id.startswith("mkst_"):
            self.street_stats["mkst_urban_streetscape_props"] += 1
            self._mkst_used.add(part_id)
        if part_id == "mkst_hillside_stair_railing_flight_4m":
            self.street_stats["mkst_stair_flights"] += 1
            self.street_stats["gw_stairs_and_ramps"] += 1
        elif part_id == "mktr_station_escalator_bank_8m":
            self.street_stats["station_escalator_banks"] += 1
        elif part_id == "mktr_panoramic_turbolift_car_4m":
            self.street_stats["panoramic_turbolifts"] += 1

    def add_spot(self, role: str, x: float, y: float, z: float, yaw_deg: float, pose: str = "stand", note: str = "") -> None:
        rad = math.radians(yaw_deg)
        self.npc_spots.append({
            "role": role,
            "point": [round(x, 2), round(y, 2), round(z, 2)],
            "facing": [round(math.cos(rad), 3), round(math.sin(rad), 3), 0.0],
            "pose": pose,
            "note": note,
        })

    def add_light(self, kind: str, x: float, y: float, z: float, color: list[float], lumens: int, radius_m: float) -> None:
        self.lights.append({
            "kind": kind,
            "point": [round(x, 2), round(y, 2), round(z, 2)],
            "colour": color,
            "lumens_suggested": lumens,
            "radius_m": radius_m,
        })

    def _place_viaduct_chain(
        self,
        pts: list[tuple[float, float, float]],
        *,
        part_id: str = "urb_highway_viaduct_48m",
        step_m: float = 46.5,
        palette: str = "arden_urban_street",
        ring: int = 2,
        district: str = "mag_skyway_viaducts",
        reserve_occ: float = 14.0,
    ) -> None:
        seg_lens = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts[:-1], pts[1:])]
        total_len = sum(seg_lens)
        if total_len < 10.0:
            return
        n_spans = max(1, int(math.ceil(total_len / max(4.0, step_m))))

        def _sample(s: float) -> tuple[float, float, float]:
            acc = 0.0
            for (a, b), dl in zip(zip(pts[:-1], pts[1:]), seg_lens):
                if acc + dl >= s or dl <= 1e-4:
                    t = max(0.0, min(1.0, (s - acc) / max(dl, 1e-4)))
                    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
                acc += dl
            return pts[-1]

        for i in range(n_spans):
            p0 = _sample((i / n_spans) * total_len)
            p1 = _sample(((i + 1) / n_spans) * total_len)
            mx, my, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]), 0.5 * (p0[2] + p1[2])
            ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
            horiz = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            pitch = -math.degrees(math.atan2(p1[2] - p0[2], max(horiz, 1.0))) if abs(p1[2] - p0[2]) > 0.25 else 0.0
            self.place(part_id, mx, my, mz, yaw=ang, pitch=pitch, palette=palette, ring=ring, district=district)
            if reserve_occ > 0.0:
                self.occ.add(mx, my, reserve_occ)

    def _place_ground_road_ribbon(
        self,
        pts: list[tuple[float, float]],
        *,
        part_id: str = "gw_paved_road_straight_16m",
        step_m: float = 15.6,
        palette: str = "arden_urban_street",
        ring: int = 3,
        district: str = "suburban_corridors",
        max_slope_deg: float = 16.0,
    ) -> None:
        """Lays a 100% continuous terrain-hugging `groundworks_kit` stone lane, industrial deckway or cedar boardwalk ribbon."""
        seg_lens = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts[:-1], pts[1:])]
        total_len = sum(seg_lens)
        if total_len < 12.0:
            return
        n_segs = max(1, int(round(total_len / step_m)))

        def _sample(s: float) -> tuple[float, float]:
            acc = 0.0
            for (a, b), dl in zip(zip(pts[:-1], pts[1:]), seg_lens):
                if acc + dl >= s or dl <= 1e-4:
                    t = max(0.0, min(1.0, (s - acc) / max(dl, 1e-4)))
                    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                acc += dl
            return pts[-1]

        # Place ALL contiguous segments first, then record occupancy so adjacent segments NEVER self-skip!
        placed_pts: list[tuple[float, float]] = []
        for i in range(n_segs):
            p0 = _sample((i / n_segs) * total_len)
            p1 = _sample(((i + 1) / n_segs) * total_len)
            mx, my = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
            if is_water(mx, my, shore_margin=3.0, river_margin=5.0):
                continue
            if self.occ.overlaps(mx, my, 5.5):
                continue
            z0 = meridian_terrain_z(p0[0], p0[1])
            z1 = meridian_terrain_z(p1[0], p1[1])
            mz = 0.5 * (z0 + z1) + 0.35
            ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
            horiz = max(1.0, math.hypot(p1[0] - p0[0], p1[1] - p0[1]))
            pitch = max(-max_slope_deg, min(max_slope_deg, -math.degrees(math.atan2(z1 - z0, horiz))))
            self.place(part_id, mx, my, mz, yaw=ang, pitch=pitch, palette=palette, ring=ring, district=district)
            placed_pts.append((mx, my))
        for mx, my in placed_pts:
            self.occ.add(mx, my, 9.5)

    # -----------------------------------------------------------------------
    # PHASE A: Curving Harbor Quays, Angled River Bridges & Sweeping Sea-Bridges
    # -----------------------------------------------------------------------
    def build_curved_waterfronts_and_bridges(self) -> None:
        p = self.profile

        # 1. CURVING WATERFRONT QUAYS ONLY ALONG URBANIZED SHORES (NOT wild forested headlands!)
        #    Follows exact local shoreline tangent along Crescent Bay, West Midtown, East Headland,
        #    Far-West Sheltered Cove & Far-East Refinery Spit!
        if p.tier == "capital":
            quay_ranges = [
                (-4380.0, -3720.0, "d7_far_west_cove_maritime", "arden_oldtown_maritime"),
                (-1920.0, +720.0, "d1_crescent_capitol", "arden_urban_street"),
                (+1100.0, +2540.0, "d4_east_estuary_starport_foundry", "arden_industrial_gritty"),
                (+3280.0, +4240.0, "d8_far_east_refinery_peninsula", "arden_industrial_gritty"),
            ]
        else:
            quay_ranges = [(-p.ring3_radius_x, p.ring3_radius_x, "d1_crescent_capitol", "arden_urban_street")]

        for x0, x1, dist_name, pal in quay_ranges:
            sx = x0
            while sx < x1:
                sy = meridian_shore_y(sx)
                # Walk fixed ~46 m arc length along the curved shoreline!
                sy_probe = meridian_shore_y(sx + 24.0)
                ds_dx = math.hypot(24.0, sy_probe - sy) / 24.0
                dx_step = 45.5 / max(1.0, ds_dx)
                sx_next = sx + dx_step
                sy_next = meridian_shore_y(sx_next)
                mx, my = 0.5 * (sx + sx_next), 0.5 * (sy + sy_next)
                if urban_density(mx, my + 42.0) > 0.34 and river_signed_dist(mx, my + 24.0) > 12.0:
                    ang = math.degrees(math.atan2(sy_next - sy, sx_next - sx))
                    nx_in = -math.sin(math.radians(ang))
                    ny_in = math.cos(math.radians(ang))
                    qx = mx + nx_in * 10.0
                    qy = my + ny_in * 10.0
                    self.place(
                        "urb_harbor_promenade_quay_48m",
                        qx, qy, 0.0,
                        yaw=ang, palette=pal, ring=self._ring_of(qx, qy), district=dist_name,
                    )
                    self.occ.add(qx, qy, 14.0)
                sx = sx_next

        # 2. GRACEFUL ANGLED RIVER ESTUARY BRIDGES, SEA-BRIDGES & CURVING TRANSIT SPINES!
        #    V6: Every single bridge & viaduct abutment lands cleanly onto a paved urban core or cohesive
        #    Bridgehead Neighborhood Terrace Plaza (ZERO abrupt terminations into bare grass!).
        if p.tier == "capital":
            # A. ANGLED MILITARY CAUSEWAY branching solidly from Tier 1 Citadel Gatehead Patch (-2250, -320) -> Citadel Bastion (-2060, -760)!
            self._place_viaduct_chain(
                [
                    (-2245.0, -345.0, 6.4),
                    (-2210.0, -435.0, 8.4),
                    (-2172.0, -525.0, 10.4),
                    (-2136.0, -615.0, 11.8),
                    (-2108.0, -696.0, 12.2),
                ],
                ring=2, district="d3_citadel_headland",
            )
            # Fortified Military Gatehouse guarding Citadel Island Causeway Approach
            self.place(
                "cg1_customs_inspection_arch_28m",
                -2110.0, -698.0, 26.0,
                yaw=CITADEL_YAW, scale=1.22, palette="arden_citadel_military",
                ring=2, district="d3_citadel_headland", is_building=True, band="band1_core",
            )

            # B. FOUR GRACEFUL ANGLED RIVER ESTUARY BRIDGES crossing the diagonal Arden River!
            #    Bridge R1 (Lower Estuary Harbor Bridge): Sweeps smoothly right out of Grand Central Transit
            #    Concourse (583, 405.2) -> (655, 407.2) -> East Starport (keeping train span 655..1385 exact!).
            self._place_viaduct_chain(
                [
                    (583.0, 405.2, 3.2),
                    (655.0, 407.2, 5.1),
                    (780.0, 370.0, 8.8),
                    (975.0, 310.0, 11.0),
                    (1185.0, 245.0, 8.2),
                    (1385.0, 178.0, 3.2),
                ],
                ring=2, district="estuary_bridges",
            )
            #    Bridge R2 (Mid-Estuary Crosstown Bridge): Anchored squarely into expanded North Capitol Core (W)
            #    and expanded East Foundry Core (E) with clean paved transit plazas & descending onramp!
            self.place("urb_city_block_plinth_48m", 718.0, 895.0, meridian_terrace_z(718.0, 895.0), yaw=-15.0, palette="arden_urban_street", ring=2, district="d1_crescent_capitol")
            self.place("urb_highway_onramp_40m", 718.0, 895.0, meridian_terrace_z(718.0, 895.0), yaw=165.0, palette="arden_urban_street", ring=2, district="estuary_bridges")
            self.occ.add(718.0, 895.0, 22.0)
            self._place_viaduct_chain(
                [
                    (740.0, 888.0, 14.5),
                    (950.0, 832.0, 20.0),
                    (1170.0, 768.0, 20.5),
                    (1395.0, 695.0, 14.5),
                ],
                ring=2, district="estuary_bridges",
            )
            r2_ez = meridian_terrace_z(1424.0, 684.0)
            self.place("urb_city_block_plinth_48m", 1424.0, 684.0, r2_ez, yaw=-18.0, palette="arden_industrial_gritty", ring=2, district="d4_east_estuary_starport_foundry")
            self.place("urb_highway_onramp_40m", 1424.0, 684.0, r2_ez, yaw=-18.0, palette="arden_urban_street", ring=2, district="estuary_bridges")
            self.occ.add(1424.0, 684.0, 22.0)
            self._place_ground_road_ribbon(
                [(1448.0, 675.0), (1600.0, 620.0), (1760.0, 555.0), (1920.0, 480.0)],
                part_id="gw_paved_road_straight_16m", palette="arden_urban_street", ring=2, district="estuary_bridges",
            )
            #    Bridge R3 (Upper River-Valley Town Bridge): connects West Bank & East Bank inside expanded District 5 (+28 deg)!
            self._place_viaduct_chain(
                [
                    (1670.0, 2190.0, 16.0),
                    (1780.0, 2135.0, 19.5),
                    (1890.0, 2075.0, 19.5),
                    (2010.0, 2015.0, 16.0),
                ],
                ring=3, district="d5_upper_river_valley_town",
            )
            #    Bridge R4 (Mid-Valley Bridgehead Crossing): Anchored squarely into Tier 1 West Bridgehead Terrace
            #    (1380, 1595) and Tier 1 East Bridgehead Terrace (1885, 1405) at matching elevation!
            self._place_viaduct_chain(
                [
                    (1418.0, 1580.0, 15.0),
                    (1560.0, 1525.0, 18.5),
                    (1705.0, 1470.0, 18.5),
                    (1850.0, 1418.0, 15.0),
                ],
                part_id="mc6_elevated_maglev_viaduct_64m", step_m=58.0,
                palette="arden_civic_slate_tower", ring=3, district="estuary_bridges",
            )

            # C. CURVING DEEPWATER SHIPPING-CHANNEL SEA-BRIDGE -> Far-East Offshore Petro-Refinery Peninsula!
            #    Anchors deeply onto solid concrete wharves on BOTH sides (+2350 -> +3430) w/ clean transition ramps!
            self.place("urb_highway_onramp_40m", 2332.0, -252.0, 3.2, yaw=156.0, palette="arden_urban_street", ring=3, district="d8_far_east_refinery_peninsula")
            self._place_viaduct_chain(
                [
                    (2355.0, -264.0, 3.2),
                    (2590.0, -365.0, 9.4),
                    (2845.0, -445.0, 12.6),
                    (3120.0, -502.0, 9.2),
                    (3415.0, -558.0, 3.2),
                ],
                ring=3, district="d8_far_east_refinery_peninsula",
            )
            self.place("urb_highway_onramp_40m", 3442.0, -564.0, 3.2, yaw=-14.0, palette="arden_urban_street", ring=3, district="d8_far_east_refinery_peninsula")

            # D. SCENIC WINDING VALLEY MAG-TRANSIT RIBBON linking Expanded Capitol Core -> West Bank Patches -> District 5 Transit Hub!
            self._place_viaduct_chain(
                [
                    (630.0, 740.0, 20.0),
                    (830.0, 1020.0, 22.0),
                    (1030.0, 1300.0, 22.0),
                    (1285.0, 1580.0, 22.0),
                    (1525.0, 1845.0, 22.0),
                    (1695.0, 2065.0, 22.0),
                ],
                part_id="mc6_elevated_maglev_viaduct_64m", step_m=62.0,
                palette="arden_civic_slate_tower", ring=3, district="valley_maglev_ribbon",
            )

            # E. CURVING RIDGE TRANSIT SPINE linking Expanded West Midtown -> Expanded High Western Ridge Transit Hub (-2780, 1340)!
            self._place_viaduct_chain(
                [
                    (-1840.0, 790.0, 42.0),
                    (-2100.0, 935.0, 58.0),
                    (-2360.0, 1085.0, 74.0),
                    (-2645.0, 1245.0, 88.0),
                ],
                part_id="mc6_elevated_maglev_viaduct_64m", step_m=62.0,
                palette="arden_alpine_research", ring=3, district="west_ridge_transit",
            )

            # F. 100% CONTINUOUS CURVING COASTAL STONE HIGHWAY & ANCHORED COVE BRIDGE
            #    Links West Midtown -> Citadel Gatehead Patch -> SW Headland Villages -> East Cove Bridgehead Patch -> Far-West Cove!
            self._place_ground_road_ribbon(
                [
                    (-1820.0, -40.0),
                    (-2140.0, -240.0),
                    (-2250.0, -320.0),
                    (-2660.0, -400.0),
                    (-3040.0, -365.0),
                    (-3405.0, -285.0),
                    (-3470.0, -322.0),
                ],
                part_id="gw_paved_road_straight_16m",
                palette="arden_oldtown_maritime", ring=3, district="west_coastal_ribbon",
            )
            # Graceful curved Far-West Cove Bridge crossing open blue cove water, anchored onto paved plazas at BOTH ends!
            self.place("urb_city_block_plinth_48m", -3470.0, -322.0, 3.2, yaw=20.0, palette="arden_oldtown_maritime", ring=3, district="d7_far_west_cove_maritime")
            self.place("urb_highway_onramp_40m", -3472.0, -324.0, 3.2, yaw=195.0, palette="arden_oldtown_maritime", ring=3, district="d7_far_west_cove_maritime")
            self.occ.add(-3470.0, -322.0, 20.0)
            self._place_viaduct_chain(
                [
                    (-3495.0, -335.0, 3.2),
                    (-3690.0, -368.0, 6.8),
                    (-3885.0, -388.0, 6.8),
                    (-4070.0, -382.0, 3.2),
                ],
                ring=3, district="d7_far_west_cove_maritime",
            )
            self.place("urb_city_block_plinth_48m", -4095.0, -378.0, 3.2, yaw=34.0, palette="arden_oldtown_maritime", ring=3, district="d7_far_west_cove_maritime")
            self.place("urb_highway_onramp_40m", -4095.0, -378.0, 3.2, yaw=10.0, palette="arden_oldtown_maritime", ring=3, district="d7_far_west_cove_maritime")
            self.occ.add(-4095.0, -378.0, 20.0)

    # -----------------------------------------------------------------------
    # PHASE B: RING 1 — Hand-Crafted Walkable Crescent Capitol Core (+6 deg!)
    # -----------------------------------------------------------------------
    def build_ring1_crescent_core(self) -> None:
        p = self.profile
        y0 = CAPITOL_YAW

        def _w(lx: float, ly: float) -> tuple[float, float]:
            return capitol_local_to_world(lx, ly)

        # 1. Diplomatic West Starport Apron (local X in [-416..-120], local Y in [-104..+24], Z = 3.2 m)
        wx, wy = _w(-268.0, -56.0)
        self.place("mc6_unified_skyport_apron_180m", wx, wy, 3.2, yaw=y0, palette="arden_civic_limestone", ring=1, district="d1_crescent_capitol", is_building=True, band="band1_core")
        if p.starport_pads >= 4:
            wx2, wy2 = _w(-152.0, -20.0)
            self.place("st2_unified_twin_starport_apron_64m", wx2, wy2, 3.2, yaw=y0 + 90.0, palette="arden_civic_limestone", ring=1, district="d1_crescent_capitol", is_building=True, band="band1_core")

        pad_defs_local = [
            ("pad_1_diplomatic_flagship", -312.0, -60.0, 3.2, [64.0, 64.0], 0.0, "Diplomatic Flagship Capital Berth West"),
            ("pad_2_diplomatic_courier", -228.0, -60.0, 3.2, [48.0, 48.0], 0.0, "Concord Diplomatic Courier Berth"),
            ("pad_3_customs_arrival", -152.0, -28.0, 3.2, [40.0, 40.0], 90.0, "Starport Customs Arrival Berth"),
        ][: max(1, min(3, p.starport_pads))]
        for pname, lx, ly, pz, sz, lyaw, pnote in pad_defs_local:
            px, py = _w(lx, ly)
            wyaw = y0 + lyaw
            rad = math.radians(wyaw)
            rfx, rfy = _w(lx + 9.0, ly)
            self.pads.append({
                "name": pname,
                "centre": [round(px, 2), round(py, 2), pz],
                "nose": [round(math.cos(rad), 3), round(math.sin(rad), 3), 0.0],
                "size_m": sz,
                "clear_height_m": 250.0,
                "ramp_foot": [round(rfx, 2), round(rfy, 2), pz],
                "terrace_top_u": pz,
                "checked_clear": True,
                "note": pnote,
            })
            fx1, fy1 = _w(lx - sz[0] * 0.44, ly + sz[1] * 0.44)
            fx2, fy2 = _w(lx + sz[0] * 0.40, ly - sz[1] * 0.36)
            self.place("mk_floodlight_bank__core_luxury", fx1, fy1, pz, yaw=y0 + 45.0, ring=1, district="d1_crescent_capitol")
            self.place("mkh_cryo_fuel_cart", fx2, fy2, pz, yaw=y0 - 35.0, ring=1, district="d1_crescent_capitol")
            self.add_light("apron_lamp", px, py, pz + 18.0, [1.0, 0.94, 0.84], 48000, 38.0)
            self.occ.add(px, py, max(sz) * 0.55)

        # Diplomatic Starport Control Monolith & Enterable Customs Concourse
        for pid, lx, ly, pz, lyaw, pal, occ_r in [
            ("st2_control_tower_monolith_36m", -360.0, 52.0, 3.42, 0.0, "arden_civic_limestone", 24.0),
            ("st2_customs_trade_hall_interior_32m", -240.0, 64.0, 3.42, 0.0, "arden_civic_interior", 24.0),
            ("mc6_double_wide_civic_plaza_hall_72m", -312.0, 136.0, 3.42, 0.0, "arden_civic_limestone", 36.0),
        ]:
            px, py = _w(lx, ly)
            self.place(pid, px, py, pz, yaw=y0 + lyaw, palette=pal, ring=1, district="d1_crescent_capitol", is_building=True, band="band1_core")
            self.occ.add(px, py, occ_r)

        c_ctr = _w(-240.0, 64.0)
        c_prt = _w(-240.0, 48.0)
        self.enterable["customs_concourse"] = {
            "centre": [round(c_ctr[0], 2), round(c_ctr[1], 2), 3.42],
            "bounds_m": [32.0, 24.0, 8.0],
            "portal": [round(c_prt[0], 2), round(c_prt[1], 2), 3.42],
            "note": "Walkable Starport Customs, Security & Departures Concourse",
        }
        for cx_off in (-10.0, 0.0, 10.0):
            tx, ty = _w(-240.0 + cx_off, 48.0)
            bx, by = _w(-240.0 + cx_off, 38.0)
            self.place("mkf_transit_totem_holo", tx, ty, 3.42, yaw=y0 + 180.0, ring=1, district="d1_crescent_capitol")
            self.place("mkf_civic_planter_bench_4m", bx, by, 3.42, yaw=y0, ring=1, district="d1_crescent_capitol")
        for lx, ly, lyaw in ((-248.0, 66.0, 0.0), (-232.0, 66.0, 180.0)):
            px, py = _w(lx, ly)
            self.place("mk_int_tactical_console__core_luxury", px, py, 3.42, yaw=y0 + lyaw, palette="arden_civic_interior", ring=1, district="d1_crescent_capitol")
        gx, gy = _w(-262.0, -30.0)
        self.place("mkh_mobile_boarding_gantry", gx, gy, 3.2, yaw=y0, ring=1, district="d1_crescent_capitol")
        for fx in range(-380, -140, 12):
            px, py = _w(float(fx), 28.0)
            self.place("gw_perimeter_security_fence_12m", px, py, 3.22, yaw=y0, palette="arden_urban_street", ring=1, district="d1_crescent_capitol")

        # 2. LANDMARK 2 — The 140 m Arden Concord Capitol & Ceremonial Forecourt (local (0, +104, +4.0))
        cap_x, cap_y = _w(0.0, 104.0)
        if p.has_concord_capitol:
            self.place("mer_concord_capitol_140m", cap_x, cap_y, 4.0, yaw=y0, palette="arden_civic_limestone", ring=1, district="d1_crescent_capitol", is_building=True, band="band1_core")
            l_ctr = _w(0.0, 121.0)
            l_prt = _w(0.0, 106.0)
            self.enterable["capitol_lobby"] = {
                "centre": [round(l_ctr[0], 2), round(l_ctr[1], 2), 10.15],
                "bounds_m": [36.0, 28.0, 13.0],
                "portal": [round(l_prt[0], 2), round(l_prt[1], 2), 10.15],
                "note": "Grand 8-column Portico -> Open Walkable Capitol Atrium Lobby & Senate Dais",
            }
        else:
            self.place("mc6_double_wide_civic_plaza_hall_72m", cap_x, cap_y, 3.42, yaw=y0, palette="arden_civic_limestone", ring=1, district="d1_crescent_capitol", is_building=True, band="band1_core")
        self.occ.add(cap_x, cap_y, 74.0)

        for gx_l in (-48.0, -32.0, -16.0, 0.0, +16.0, +32.0, +48.0):
            for gy_l in (-32.0, -16.0, +16.0):
                px, py = _w(gx_l, gy_l)
                self.place("gw_plaza_courtyard_tile_16m", px, py, 3.22, yaw=y0, palette="arden_urban_street", ring=1, district="d1_crescent_capitol")
        for px_l in range(-72, 84, 24):
            lx1, ly1 = _w(float(px_l), -42.0)
            lx2, ly2 = _w(float(px_l), -50.0)
            self.place("mkf_street_lamp_arch_4m", lx1, ly1, 3.22, yaw=y0, ring=1, district="d1_crescent_capitol")
            self.place("mkf_glass_balustrade_4m", lx2, ly2, 3.22, yaw=y0, ring=1, district="d1_crescent_capitol")
            self.add_light("promenade_lamp", lx1, ly1, 7.4, [1.0, 0.86, 0.62], 14000, 18.0)
        for bx_l in (-54.0, -28.0, +28.0, +54.0):
            p1, p2, p3 = _w(bx_l, -18.0), _w(bx_l, -28.0), _w(bx_l * 0.72, 36.0)
            self.place("mkhs_sculpted_olive_tree_planter_3m", p1[0], p1[1], 3.42, yaw=y0 + bx_l * 1.7, ring=1, district="d1_crescent_capitol")
            self.place("mkf_civic_planter_bench_4m", p2[0], p2[1], 3.42, yaw=y0 + 180.0, ring=1, district="d1_crescent_capitol")
            self.place("mkl_potted_palm_planter", p3[0], p3[1], 3.42, yaw=y0, ring=1, district="d1_crescent_capitol")
        # High-society civic focal monuments on Capitol Forecourt (`mkhs_*` Tier-1 hyper-detail!)
        fnt_x, fnt_y = _w(0.0, -24.0)
        self.place("mkhs_tiered_marble_fountain_6m", fnt_x, fnt_y, 3.42, yaw=y0, ring=1, district="d1_crescent_capitol")
        for ax_l in (-36.0, +36.0):
            as_x, as_y = _w(ax_l, +22.0)
            self.place("mkhs_gilded_astrolabe_sculpture_4m", as_x, as_y, 3.42, yaw=y0, ring=1, district="d1_crescent_capitol")
        for tx_l, tyaw in ((-46.0, 20.0), (+46.0, -20.0)):
            px, py = _w(tx_l, -10.0)
            self.place("mkhs_ceremonial_banner_pylon_6m", px, py, 3.42, yaw=y0 + tyaw, ring=1, district="d1_crescent_capitol")

        # 3. LANDMARK 1 — The 540 m Concord Spire & Stepped Senate Plaza (local (0, +320, +11.2))
        sp_x, sp_y = _w(0.0, 320.0)
        if p.has_concord_spire:
            self.place("mer_concord_spire_540m", sp_x, sp_y, 11.2, yaw=y0 + 15.0, palette="arden_civic_limestone", ring=1, district="d1_crescent_capitol", is_building=True, band="band1_core")
            self.occ.add(sp_x, sp_y, 76.0)
            for st_x in (-44.0, +44.0):
                px, py = _w(st_x, 204.0)
                self.place("urb_grand_civic_stairs_16m", px, py, 3.2, yaw=y0, palette="arden_urban_street", ring=1, district="d1_crescent_capitol")
            mx, my = _w(0.0, 248.0)
            self.place("st2_civic_plaza_monument_16m", mx, my, 11.42, yaw=y0, scale=0.92, palette="arden_civic_limestone", ring=1, district="d1_crescent_capitol")
            for sx_l in (-60.0, -32.0, +32.0, +60.0):
                p1, p2 = _w(sx_l, 248.0), _w(sx_l, 232.0)
                self.place("mkf_sculpted_planter_tree", p1[0], p1[1], 11.42, yaw=y0 + sx_l * 2.3, scale=1.22, ring=1, district="d1_crescent_capitol")
                self.place("mkf_civic_planter_bench_4m", p2[0], p2[1], 11.42, yaw=y0, ring=1, district="d1_crescent_capitol")
            self.add_light("spire_crown", sp_x, sp_y, 472.0, [1.0, 0.82, 0.48], 480000, 260.0)
            self.add_light("spire_beacon", sp_x, sp_y, 631.0, [1.0, 0.16, 0.08], 220000, 180.0)

        # 4. Walled Capitol Botanical Park (local X in [-208..-112], Y in [236..380], Z = +11.2 m)
        for by_l in (264.0, 312.0, 360.0):
            px, py = _w(-160.0, by_l)
            self.place("urb_city_block_plinth_48m", px, py, 11.2, yaw=y0, palette="arden_urban_street", ring=1, district="d1_crescent_capitol")
            self.occ.add(px, py, 28.0)
        bx, by = _w(-160.0, 304.0)
        self.place("ard_botanical_conservatory_dome_18m", bx, by, 11.42, yaw=y0, scale=1.32, palette="arden_civic_limestone", ring=1, district="d1_crescent_capitol", is_building=True, band="band1_core")
        for tx_l, ty_l, sc in [
            (-192.0, 256.0, 0.95), (-192.0, 348.0, 1.05), (-128.0, 256.0, 0.92), (-128.0, 348.0, 1.02),
            (-184.0, 304.0, 0.82), (-136.0, 304.0, 0.84), (-160.0, 250.0, 0.80), (-160.0, 358.0, 0.86),
        ]:
            px, py = _w(tx_l, ty_l)
            self.place("ard_forest_conifer_hero_cluster", px, py, 11.42, yaw=y0 + tx_l * 2.1, scale=sc, palette="arden_foliage_temperate", ring=1, district="d1_crescent_capitol")

        # 5. FLAGSHIP SHOWCASE — MERIDIAN GRAND SCI-FI PEDESTRIAN PROMENADE (local ly = 0, lx in [+108..+544], angled +6 deg!)
        #    Direct unobstructed sightline straight down the sunken glowing mag-concourse to Capitol Dome & 540 m Spire!
        for seg_x in range(112, 545, 32):
            px, py = _w(float(seg_x), 0.0)
            if seg_x in (208, 432):
                self.place("urb_intersection_plaza_32m", px, py, 3.2, yaw=y0, palette="arden_urban_street", ring=1, district="d1_crescent_capitol")
            else:
                self.place("urb_boulevard_4lane_32m", px, py, 3.2, yaw=y0, palette="arden_urban_street", ring=1, district="d1_crescent_capitol")
            self.occ.add(px, py, 18.0)

        shop_xs = [124.0, 148.0, 172.0, 240.0, 264.0, 288.0, 312.0, 336.0, 360.0, 384.0, 408.0, 464.0, 488.0, 512.0, 536.0]
        for sx_l in shop_xs:
            ps_x, ps_y = _w(sx_l, -20.0)
            pn_x, pn_y = _w(sx_l, +20.0)
            self.place("urb_shopfront_arcade_24m", ps_x, ps_y, 3.2, yaw=y0 + 180.0, palette="arden_civic_limestone", ring=1, district="d1_crescent_capitol", is_building=True, band="band1_core")
            self.place("urb_shopfront_arcade_24m", pn_x, pn_y, 3.2, yaw=y0, palette="arden_civic_limestone", ring=1, district="d1_crescent_capitol", is_building=True, band="band1_core")
            self.occ.add(ps_x, ps_y, 14.0)
            self.occ.add(pn_x, pn_y, 14.0)

        # Sleek Wall-Anchored Glass-and-Titanium Pedestrian Skywalks framing midground vista cleanly!
        # V11 HARD GEOMETRIC LAW: Every Promenade skybridge docks >= 2.0 m directly into tall flanking
        # multi-story buildings (height >= 24 m) on BOTH north & south sides (ZERO floating ends over 7 m arcades!).
        for sky_x, b_n_pid, b_s_pid in (
            (336.0, "cdi3_skybridge_arcade_galleria_28m", "cdi2_artdeco_residential_crescent_32m"),
            (492.0, "cdi2_artdeco_residential_crescent_32m", "cdi3_skybridge_arcade_galleria_28m"),
        ):
            for sgn_y, b_pid in ((+1.0, b_n_pid), (-1.0, b_s_pid)):
                ax_b, ay_b = _w(sky_x, sgn_y * 28.0)
                self.place(
                    b_pid, ax_b, ay_b, 3.42,
                    yaw=(y0 + (0.0 if sgn_y > 0 else 180.0)) % 360.0, scale=0.96,
                    palette="arden_civic_limestone", ring=1, district="d1_crescent_capitol",
                    is_building=True, building_weight=3, band="band1_core",
                )
                self.occ.add(ax_b, ay_b, 16.0)
        p_492_x, p_492_y = _w(492.0, 0.0)
        self.vertical_gen.build_elevated_skybridge(
            self,
            SkybridgeSpanSpec(
                span_id="promenade_492",
                cx=p_492_x, cy=p_492_y, base_z=3.2, yaw_deg=(y0 + 90.0) % 360.0,
                district="d1_crescent_capitol", deck_offset_z=8.4,
                scale=1.64, palette="arden_civic_slate_tower", ring=1,
                add_support_pylons=False,
            ),
        )
        p_hero_sky_x, p_hero_sky_y = _w(336.0, 0.0)
        self.showcase_anchors["promenade_hero_skybridge"] = self.vertical_gen.build_elevated_skybridge(
            self,
            SkybridgeSpanSpec(
                span_id="promenade_hero_336",
                cx=p_hero_sky_x, cy=p_hero_sky_y, base_z=3.2, yaw_deg=(y0 + 90.0) % 360.0,
                district="d1_crescent_capitol", deck_offset_z=8.4,
                scale=1.64, palette="arden_civic_slate_tower", ring=1,
                add_open_balcony=True, add_support_pylons=False,
            ),
        )

        # Enterable Meridian Grand Central Transit Concourse crowning East Terminus (local (576, 0))
        gc_x, gc_y = _w(576.0, 0.0)
        gc_p = _w(554.0, 0.0)
        self.place("urb_transit_hub_plaza_48m", gc_x, gc_y, 3.2, yaw=y0 - 90.0, palette="arden_civic_limestone", ring=1, district="d1_crescent_capitol", is_building=True, building_weight=2, band="band1_core")
        self.occ.add(gc_x, gc_y, 30.0)
        self.enterable["grand_transit_concourse"] = {
            "centre": [round(gc_x, 2), round(gc_y, 2), 3.42],
            "bounds_m": [48.0, 48.0, 19.2],
            "portal": [round(gc_p[0], 2), round(gc_p[1], 2), 3.42],
            "note": "Enterable Meridian Grand Central Transit Concourse opening straight west down the Sci-Fi Promenade",
        }

        # Eye-level Sci-Fi Promenade Street Life (`mkhs_` luxury civic + `mkl_` + `mkf_` + `mktr_` — ZERO placeholder figures!)
        promenade_props_local = [
            ("mkhs_brass_wayfinding_monolith_3m", 296.0, -10.8, 3.42, 110.0),
            ("mkhs_sculpted_olive_tree_planter_3m", 297.0, -13.4, 3.42, 20.0),
            ("mkl_holo_directory_kiosk", 286.0, -10.2, 3.42, 114.0),
            ("mkl_vending_dispenser_unit", 295.0, -14.8, 3.42, 0.0),
            ("mkhs_ceremonial_banner_pylon_6m", 270.0, -12.8, 3.42, 10.0),
            ("mkl_atrium_planter_bench_4m", 280.0, -12.0, 3.42, 0.0),
            ("mkf_street_kiosk_counter_4m", 254.0, -13.6, 3.42, 0.0),
            ("mkf_awning_membrane_civic_4m", 254.0, -13.6, 3.42, 0.0),
            ("mkhs_sculpted_olive_tree_planter_3m", 262.0, -11.6, 3.42, 22.0),
            ("mkl_potted_palm_planter", 308.0, -13.8, 3.42, 15.0),
            ("mkf_transit_totem_holo", 238.0, -11.8, 3.42, 25.0),
            ("mkl_recycling_compactor_bin", 312.0, -14.6, 3.42, 0.0),
            ("mkhs_sculpted_olive_tree_planter_3m", 292.0, +11.6, 3.42, 140.0),
            ("mkhs_brass_wayfinding_monolith_3m", 278.0, +11.2, 3.42, 180.0),
            ("mkl_hologram_ad_pylon_6m", 288.0, +13.6, 3.42, 180.0),
            ("mkl_vending_dispenser_unit", 274.0, +14.8, 3.42, 180.0),
            ("mkl_holo_directory_kiosk", 260.0, +12.0, 3.42, 145.0),
            ("mkf_street_kiosk_counter_4m", 296.0, +13.6, 3.42, 180.0),
            ("mkf_awning_membrane_civic_4m", 296.0, +13.6, 3.42, 180.0),
            ("mkl_atrium_planter_bench_4m", 248.0, +12.0, 3.42, 180.0),
            ("mkhs_sculpted_olive_tree_planter_3m", 236.0, +11.8, 3.42, 110.0),
            ("mkhs_illuminated_arch_portal_4m", 212.0, +16.2, 3.42, 0.0),
            ("mkhs_illuminated_arch_portal_4m", 212.0, -16.2, 3.42, 180.0),
            ("mkl_potted_palm_planter", 280.0, +14.0, 3.42, 65.0),
            ("mkf_transit_totem_holo", 188.0, -11.8, 3.42, 0.0),
            ("mkhs_ceremonial_banner_pylon_6m", 168.0, +12.2, 3.42, 180.0),
            ("mkhs_sculpted_olive_tree_planter_3m", 148.0, -11.6, 3.42, 45.0),
            ("mkhs_sculpted_olive_tree_planter_3m", 148.0, +11.6, 3.42, 135.0),
            ("mkl_holo_directory_kiosk", 538.0, -10.2, 3.42, 65.0),
            ("mkf_street_kiosk_counter_4m", 510.0, -13.2, 3.42, 0.0),
            ("mkf_awning_membrane_civic_4m", 510.0, -13.2, 3.42, 0.0),
            ("mkf_transit_totem_holo", 516.0, +12.0, 3.42, 180.0),
            ("mkhs_sculpted_olive_tree_planter_3m", 548.0, -9.5, 3.42, 0.0),
            ("mkhs_sculpted_olive_tree_planter_3m", 548.0, +9.5, 3.42, 45.0),
            ("mktr_transit_route_map_wall_4m", 272.0, -7.8, 3.42, 0.0),
            ("mktr_emergency_comm_pillar_2m", 232.0, -7.6, 3.42, 0.0),
            ("mktr_charging_dock_bollard_2m", 224.0, +7.6, 3.42, 180.0),
            # V8 `mkst_*` urban streetscape hyper-detail lining Promenade edges (central tram lane kept 100% open!)
            ("mkst_tall_civic_streetlamp_7m", 292.0, -10.4, 3.42, 0.0),
            ("mkst_tall_civic_streetlamp_7m", 244.0, +10.4, 3.42, 180.0),
            ("mkst_cafe_bistro_patio_set_3m", 264.0, -13.4, 3.42, 15.0),
            ("mkst_cafe_bistro_patio_set_3m", 248.0, +13.6, 3.42, 165.0),
            ("mkst_street_food_synth_cart_3m", 306.0, +13.2, 3.42, 180.0),
            ("mkst_neighborhood_holo_map_kiosk_3m", 226.0, -10.8, 3.42, 40.0),
            ("mkst_parcel_drop_locker_bank_4m", 344.0, -13.6, 3.42, 0.0),
            ("mkst_public_comm_booth_pod_3m", 352.0, +13.4, 3.42, 180.0),
            ("mkst_smart_recycling_compactor_2m", 236.0, +13.8, 3.42, 180.0),
            ("mkst_civic_water_fountain_dispenser_2m", 270.0, +11.4, 3.42, 180.0),
            ("mkst_fire_suppression_hydrant_pylon_2m", 316.0, -11.2, 3.42, 0.0),
            ("mkst_low_path_bollard_cluster_4m", 282.0, -7.2, 3.42, 0.0),
            ("mkst_low_path_bollard_cluster_4m", 252.0, +7.2, 3.42, 180.0),
            ("mkst_recessed_trench_drain_grate_4m", 292.0, -5.8, 3.23, 0.0),
            ("mkst_recessed_trench_drain_grate_4m", 260.0, -5.8, 3.23, 0.0),
            ("mkst_recessed_trench_drain_grate_4m", 230.0, +5.8, 3.23, 0.0),
        ]
        for pid, lx, ly, pz, lyaw in promenade_props_local:
            px, py = _w(lx, ly)
            self.place(pid, px, py, pz, yaw=y0 + lyaw, ring=1, district="d1_crescent_capitol")

        # 6. Wave 1, 2 & 3 Enterable Civic Interiors & Architectural Landmarks backing the Promenade!
        #    Powered by reusable `city_gen.EnterableInteriorPlacer` (180-variant catalog)!
        #    Keep north-flank buildings around local lx in [112..260], ly in [+44..+120] LOW-RISE (<= 24 m)
        #    so Capitol Dome & 540 m Spire soar 100% UNOBSTRUCTED in Shot 2!
        promenade_variant_specs = [
            # (archetype_id, (lx, ly), rel_yaw, theme, key_override, note)
            ("cdi_interior_city_cantina_bar_16m", (136.0, -48.0), 180.0, "concord_pristine", "meridian_cantina", "Walkable Waterfront Concord Cantina & Lounge"),
            ("cdi_interior_medbay_clinic_16m", (320.0, -50.0), 180.0, "concord_pristine", "clinical_medbay", "Walkable Arden Concord Clinical Medbay & Triage"),
            ("cdi3_interior_walkin_apartment_block_18m", (320.0, +48.0), 0.0, "concord_pristine", "hab_tower_apartments", "Walkable Meridian Hab-Suite Apartments & Concierge Lobby"),
            ("cdi_interior_tech_market_shop_16m", (212.0, +52.0), 0.0, "concord_pristine", "cdi_tech_market_shop", "Enterable Concord Tech Market & Cybernetics Shop"),
            ("cdi_interior_apartment_lobby_stairs_16m", (264.0, +52.0), 0.0, "midtown_civic", "cdi_apartment_lobby", "Enterable Multi-Story Residential Lobby & Grand Stair"),
            ("cdi3_interior_corner_cafe_bakery_16m", (220.0, -50.0), 180.0, "concord_pristine", "cdi3_promenade_cafe", "Enterable Promenade Corner Cafe & Bakery"),
            ("cdi2_interior_luxury_hotel_lobby_20m", (388.0, -50.0), 180.0, "concord_pristine", "cdi2_grand_hotel", "Enterable Grand Meridian Palace Luxury Hotel Lobby"),
            ("cdi3_interior_civic_data_archive_library_22m", (392.0, +52.0), 0.0, "concord_pristine", "cdi3_civic_archive", "Enterable Concord Civic Data Archive & Crystal Library"),
            ("cdi_interior_transit_skybridge_hall_24m", (468.0, +52.0), 0.0, "concord_pristine", "cdi_transit_skybridge_hall", "Enterable Upper Promenade Transit Skybridge Hall"),
            ("cdi3_interior_concord_security_precinct_20m", (536.0, +52.0), 0.0, "concord_pristine", "cdi3_central_precinct", "Enterable Concord Central Security Precinct 01"),
            ("cdi3_interior_starport_observation_lounge_24m", (-184.0, +64.0), 0.0, "concord_pristine", "cdi3_diplomatic_obs_lounge", "Enterable Diplomatic Starport Observation Lounge"),
            ("cdi2_interior_starport_customs_lounge_24m", (-296.0, +64.0), 0.0, "concord_pristine", "cdi2_diplomatic_customs", "Enterable Diplomatic Starport Customs Lounge"),
        ]
        for arch_id, (clx, cly), cryaw, vtheme, ent_key, ent_note in promenade_variant_specs:
            px, py = _w(clx, cly)
            self.place("urb_city_block_plinth_48m", px, py, 3.2, yaw=y0, palette="arden_urban_street", ring=1, district="d1_crescent_capitol")
            self.enterable_placer.place_variant(
                self, px, py, 3.42, (y0 + cryaw) % 360.0,
                district="d1_crescent_capitol", theme=vtheme,
                archetype_ids=[arch_id], ring=1, band="band1_core",
                key_override=ent_key, add_portal_npc=False, add_interior_light=True,
                reserve_occ_radius=12.0, note_override=ent_note,
            )
            # Pack flanking low-rise civic townhomes flush beside 16 m enterables so their 48 m plinths have dense urban fabric!
            if "_16m" in arch_id:
                for dx_fl in (-15.8, +15.8):
                    fx_p, fy_p = _w(clx + dx_fl, cly)
                    self.place(
                        "st2_arcade_townhouse_wide_20m", fx_p, fy_p, 3.42,
                        yaw=(y0 + cryaw) % 360.0, scale=0.82,
                        palette="arden_civic_limestone", ring=1, district="d1_crescent_capitol",
                        is_building=True, building_weight=2, band="band1_core",
                    )
            self.occ.add(px, py, 24.0)

        # Hero Wave 1–3 Civic Silhouettes framing Ring 1 (Andor Tribunal Courthouse + High-Society Embassy Pavilion + West Bayfront Diplomatic Terraces!)
        for cpid, (clx, cly), cryaw in (
            ("cdi_civic_library_pavilion_32m", (148.0, 56.0), 0.0),
            ("cdi3_high_society_embassy_pavilion_32m", (-112.0, 128.0), 0.0),
            ("cdi2_civic_courthouse_hall_36m", (+112.0, 296.0), -90.0),
            ("cdi2_artdeco_residential_crescent_32m", (-240.0, 64.0), 0.0),
            ("cdi2_botanical_greenhouse_tower_32m", (-356.0, 64.0), 0.0),
            ("cdi3_high_society_embassy_pavilion_32m", (-416.0, 64.0), 0.0),
        ):
            px, py = _w(clx, cly)
            cz_p = 3.2 if cly < 204.0 else 11.2
            self.place("urb_city_block_plinth_48m", px, py, cz_p, yaw=y0, palette="arden_urban_street", ring=1, district="d1_crescent_capitol")
            self.place(cpid, px, py, cz_p + 0.22, yaw=(y0 + cryaw) % 360.0, palette="arden_civic_limestone", ring=1, district="d1_crescent_capitol", is_building=True, building_weight=2, band="band1_core")
            self.occ.add(px, py, 24.0)

        # Reserve clear air corridor between Promenade and Capitol Dome (no 180 m towers blocking the Dome!)
        for lx_c, ly_c in ((140.0, 114.0), (196.0, 114.0), (140.0, 166.0)):
            px, py = _w(lx_c, ly_c)
            self.place("urb_city_block_plinth_48m", px, py, 3.2, yaw=y0, palette="arden_urban_street", ring=1, district="d1_crescent_capitol")
            self.place("gw_plaza_courtyard_tile_16m", px, py, 3.42, yaw=y0, palette="arden_urban_street", ring=1, district="d1_crescent_capitol")
            self.place("ard_botanical_conservatory_dome_18m", px, py, 3.42, yaw=y0 + 20.0, scale=0.90, palette="arden_civic_limestone", ring=1, district="d1_crescent_capitol", is_building=True, band="band1_core")
            self.occ.add(px, py, 24.0)

        # 7. Player Spots, Approach & Core Ring 1 Walk Paths (extended cleanly to ALL 12 pads in Phase D!)
        def _pt3(lx: float, ly: float, z: float) -> list[float]:
            wx_p, wy_p = _w(lx, ly)
            return [round(wx_p, 2), round(wy_p, 2), round(z, 2)]

        def _dir_w(dx: float, dy: float) -> list[float]:
            r = math.radians(y0)
            c, s = math.cos(r), math.sin(r)
            return [round(dx * c - dy * s, 3), round(dx * s + dy * c, 3), 0.0]

        self.walk_paths = [
            {"name": "diplomatic_starport_to_customs", "closed": False, "points": [_pt3(-312, -60, 3.2), _pt3(-228, -60, 3.2), _pt3(-240, -16, 3.2), _pt3(-240, 48, 3.42), _pt3(-240, 64, 3.42)]},
            {"name": "customs_to_capitol_promenade", "closed": False, "points": [_pt3(-240, 48, 3.42), _pt3(-152, 0, 3.42), _pt3(-80, -18, 3.42), _pt3(0, -18, 3.42)]},
            {"name": "waterfront_quay_promenade", "closed": False, "points": [_pt3(-228, -60, 3.2), _pt3(-152, -28, 3.2), _pt3(-72, -42, 3.2), _pt3(0, -42, 3.2), _pt3(72, -42, 3.2), _pt3(136, -48, 3.42)]},
            {"name": "capitol_ceremonial_axis", "closed": False, "points": [_pt3(0, -42, 3.2), _pt3(0, -18, 3.42), _pt3(0, 36, 4.0), _pt3(0, 84, 6.4), _pt3(0, 121, 10.15)]},
            {"name": "capitol_to_spire_grand_stairs", "closed": False, "points": [_pt3(0, 36, 4.0), _pt3(44, 108, 3.42), _pt3(44, 196, 3.42), _pt3(44, 208, 7.2), _pt3(44, 220, 11.2), _pt3(0, 248, 11.42)]},
            {"name": "spire_to_walled_botanical_park", "closed": False, "points": [_pt3(0, 248, 11.42), _pt3(-88, 248, 11.42), _pt3(-160, 264, 11.42), _pt3(-160, 304, 11.42)]},
            {"name": "scifi_grand_promenade_south", "closed": False, "points": [_pt3(0, -18, 3.42), _pt3(96, -10, 3.42), _pt3(160, -10, 3.42), _pt3(224, -10, 3.42), _pt3(288, -10, 3.42), _pt3(352, -10, 3.42), _pt3(448, -10, 3.42), _pt3(512, -10, 3.42), _pt3(576, 0, 3.42)]},
            {"name": "scifi_grand_promenade_north", "closed": False, "points": [_pt3(224, -10, 3.42), _pt3(224, +10, 3.42), _pt3(288, +10, 3.42), _pt3(320, +10, 3.42), _pt3(320, +48, 3.42)]},
            {"name": "cantina_and_medbay_spurs", "closed": False, "points": [_pt3(136, -10, 3.42), _pt3(136, -48, 3.42), _pt3(224, -48, 3.42), _pt3(320, -50, 3.42), _pt3(320, -10, 3.42)]},
        ]

        self.player_spots = {
            "arrivals": {"point": _pt3(-240, 48, 3.42), "facing": _dir_w(1.0, 0.0), "note": "Diplomatic Customs Concourse arrival apron"},
            "capitol_plaza": {"point": _pt3(0, -24, 3.42), "facing": _dir_w(0.0, 1.0), "note": "Capitol Ceremonial Forecourt facing Senate Dome & 540 m Spire"},
            "scifi_grand_promenade": {"point": _pt3(304, -6.5, 3.42), "facing": _dir_w(-0.99, 0.14), "note": "Sci-Fi Grand Pedestrian Promenade facing unobstructed Capitol Dome & 540 m Spire"},
            "grand_transit_concourse": {"point": _pt3(584, 0, 3.42), "facing": _dir_w(-1.0, 0.0), "note": "Inside enterable Grand Central Concourse looking down the Promenade"},
            "medbay": {"point": _pt3(320, -36, 3.42), "facing": _dir_w(0.0, -1.0), "note": "Arden Concord Clinical Medbay entrance"},
            "hab_lobby": {"point": _pt3(320, 34, 3.42), "facing": _dir_w(0.0, 1.0), "note": "Meridian Terrace Hab Tower residential lobby"},
        }
        self.approach = {
            "point": [-420.0, -2400.0, 560.0],
            "facing": [0.16, 0.94, -0.22],
            "note": "Grand bayfront approach curving past Citadel Meridian headland into Crescent Meridian Bay & winding Arden River Estuary",
        }

        # 60+ Reachable Ring 1 NPC Spots (transformed cleanly with CAPITOL_YAW!)
        core_npcs_local = [
            ("dock_master", -306.0, -56.0, 3.2, 45.0, "stand", "Pad 01 flagship flight controller"),
            ("mechanic", -268.0, -56.0, 3.2, -30.0, "stand", "Wyvern V4.5 preflight engineer"),
            ("worker", -228.0, -52.0, 3.2, 10.0, "stand", "Diplomatic cargo tug operator"),
            ("guard", -240.0, 46.0, 3.42, -90.0, "stand", "Customs concourse honor watch"),
            ("dock_master", -240.0, 62.0, 3.42, -90.0, "stand", "Customs clearance desk chief"),
            ("traveller", -152.0, -24.0, 3.2, 0.0, "stand", "Arriving envoy"),
            ("leader", 0.0, 121.0, 10.15, -90.0, "stand", "Concord Senate Chancellor"),
            ("guard", -10.0, 104.0, 10.15, -90.0, "stand", "Capitol Grand Portico Honor Guard West"),
            ("guard", +10.0, 104.0, 10.15, -90.0, "stand", "Capitol Grand Portico Honor Guard East"),
            ("traveller", -14.0, -24.0, 3.42, 45.0, "stand", "Citizen on Ceremonial Forecourt"),
            ("traveller", +14.0, -24.0, 3.42, 135.0, "stand", "Envoy overlooking Crescent Bay"),
            ("traveller", 44.0, 208.0, 7.2, 90.0, "stand", "Citizen ascending Grand Civic Stairs"),
            ("traveller", 0.0, 248.0, 11.42, -90.0, "stand", "Senate Ceremonial Plaza visitor"),
            ("traveller", -158.0, 300.0, 11.42, 45.0, "stand", "Botanical Conservatory visitor"),
            ("bartender", 136.0, -50.0, 3.42, 0.0, "stand", "Meridian Cantina barkeep"),
            ("leader", 320.0, -50.0, 3.42, 90.0, "stand", "Chief Medical Officer"),
            ("traveller", 320.0, 48.0, 3.42, -90.0, "stand", "Hab Tower resident"),
            ("traveller", 564.0, 0.0, 3.42, 180.0, "stand", "Grand Transit Concourse commuter"),
            ("worker", 574.0, -6.0, 3.42, 90.0, "stand", "Grand Concourse ticket concierge"),
            ("guard", 554.0, 8.0, 3.42, 180.0, "stand", "Grand Concourse portal guard"),
        ]
        for r, lx, ly, sz, lyaw, spose, snote in core_npcs_local:
            wx_n, wy_n = _w(lx, ly)
            self.add_spot(r, wx_n, wy_n, sz, y0 + lyaw, spose, snote)
        roles_cycle = ["traveller", "trader", "guard", "worker", "mechanic", "leader"]
        for i in range(28):
            lx = 104.0 + i * 16.0
            ly = -10.5 if i % 2 == 0 else -8.8
            wx_n, wy_n = _w(lx, ly)
            self.add_spot(roles_cycle[i % len(roles_cycle)], wx_n, wy_n, 3.42, y0 + (180.0 if i % 2 == 0 else 0.0), "stand", f"Sci-Fi Grand Promenade citizen #{i + 1}")
        for i in range(12):
            lx = -120.0 + i * 22.0
            wx_n, wy_n = _w(lx, -38.0)
            self.add_spot(roles_cycle[(i + 1) % len(roles_cycle)], wx_n, wy_n, 3.42, y0 + (i * 41) % 360, "stand", f"Crescent bayfront citizen #{i + 1}")

    # -----------------------------------------------------------------------
    # PHASE C: HERO LANDMARKS FOR ALL 8 ASYMMETRIC MULTI-ANGLE DISTRICTS
    # -----------------------------------------------------------------------
    def build_8_district_heroes_and_starport(self) -> None:
        p = self.profile

        # --- DISTRICT 3: CITADEL MERIDIAN NAVAL BASTION (SW Rocky Headland (-2060, -760) @ -26 deg) ---
        if p.has_military_superbase:
            cx, cy, cz = CITADEL_CENTER
            for lx, ly, lz, pid, sc in [
                (0.0, -82.0, 0.0, "m45_double_wide_carrier_arm_144m", 1.0),
                (-92.0, -76.0, 0.0, "mc3_capital_pad_24m", 1.8),
                (-92.0, -124.0, 0.0, "mc3_capital_pad_24m", 1.8),
                (+92.0, -76.0, 0.0, "mc3_capital_pad_24m", 1.8),
                (+92.0, -124.0, 0.0, "mc3_capital_pad_24m", 1.8),
                (0.0, -96.0, -28.0, "mc3_viaduct_pier_60m", 1.0),
                (-92.0, -96.0, -28.0, "mc3_viaduct_pier_60m", 0.9),
                (+92.0, -96.0, -28.0, "mc3_viaduct_pier_60m", 0.9),
                (0.0, 28.0, 0.0, "m45_garrison_hangar_monolith", 1.15),
                (-74.0, 18.0, 0.0, "mc3_angled_hangar_bay_24m", 1.2),
                (+74.0, 18.0, 0.0, "mc3_angled_hangar_bay_24m", 1.2),
                (-124.0, 32.0, 0.0, "m45_outpost_command_bunker", 1.1),
                (+124.0, 32.0, 0.0, "m45_outpost_command_bunker", 1.1),
                (-38.0, 62.0, 12.0, "mc3_control_monolith_48m", 1.15),
                (+38.0, 62.0, 12.0, "mc3_control_monolith_48m", 1.15),
                (0.0, 82.0, 16.0, "mc3_control_monolith_48m", 1.45),
                (0.0, 62.0, 34.0, "mc3_armored_skybridge_16m", 2.0),
                (-112.0, 74.0, 4.0, "mc3_garrison_block_16m", 1.6),
                (+112.0, 74.0, 4.0, "mc3_garrison_block_16m", 1.6),
                (-64.0, 96.0, 6.0, "mc3_garrison_block_16m", 1.6),
                (+64.0, 96.0, 6.0, "mc3_garrison_block_16m", 1.6),
                (-148.0, -24.0, 6.0, "mc3_orbital_railgun_turret", 1.35),
                (+148.0, -24.0, 6.0, "mc3_orbital_railgun_turret", 1.35),
                (-88.0, 108.0, 10.0, "mc3_orbital_railgun_turret", 1.25),
                (+88.0, 108.0, 10.0, "mc3_orbital_railgun_turret", 1.25),
                (-136.0, 88.0, 2.0, "mc3_fuel_coolant_farm_16m", 1.2),
                (+136.0, 88.0, 2.0, "mc3_fuel_coolant_farm_16m", 1.2),
            ]:
                wx, wy = local_to_world(lx, ly, (cx, cy), CITADEL_YAW)
                self.place(pid, wx, wy, cz + lz, yaw=CITADEL_YAW, scale=sc, palette="arden_citadel_military", ring=2, district="d3_citadel_headland", is_building=True, band="band1_core")
            self.add_light("citadel_beacon", cx, cy, cz + 76.0, [0.18, 0.90, 1.0], 260000, 180.0)
            # Enterable Garrison Security Precinct, Armory & Naval Medbay cleanly seated on Citadel rear terrace (Z = +26.25 m)!
            for c_lx, c_ly, c_arch, c_key in (
                (-48.0, 134.0, "cdi3_interior_concord_security_precinct_20m", "citadel_command_precinct"),
                (+48.0, 134.0, "cdi2_interior_bounty_armory_guild_16m", "citadel_naval_armory"),
                (  0.0, 142.0, "cdi_interior_medbay_clinic_16m", "citadel_naval_medbay"),
            ):
                wx, wy = local_to_world(c_lx, c_ly, (cx, cy), CITADEL_YAW)
                self.enterable_placer.place_variant(
                    self, wx, wy, cz + 0.25, CITADEL_YAW,
                    district="d3_citadel_headland", theme="midtown_civic",
                    archetype_ids=[c_arch], ring=2, band="band1_core",
                    key_override=c_key, add_interior_light=True,
                )

        if p.tier != "capital":
            return

        # --- DISTRICT 1: CURVED CRESCENT CAPITOL & FINANCIAL SKYLINE (+6 deg & -8 deg!) ---
        # Curved skyline wrapping naturally around the Capitol Dome & 540 m Concord Spire
        # (carefully keeping the Shot 2 sightline clear!)
        crescent_towers = [
            # (origin, yaw, lx, ly, pid, rel_yaw, scale, pal)
            (CAPITOL_ORIGIN, CAPITOL_YAW, -310.0, 340.0, "mc6_aspire_loop_arch_420m", 0.0, 0.96, "arden_civic_limestone"),
            (CAPITOL_ORIGIN, CAPITOL_YAW, +264.0, 340.0, "mc6_corporate_ziggurat_440m", 0.0, 0.94, "arden_civic_slate_tower"),
            (CAPITOL_ORIGIN, CAPITOL_YAW, -184.0, 512.0, "mc6_airfoil_blade_310m", 15.0, 1.04, "arden_civic_slate_tower"),
            (CAPITOL_ORIGIN, CAPITOL_YAW, +184.0, 512.0, "mc6_airfoil_blade_310m", -15.0, 1.00, "arden_civic_limestone"),
            (CAPITOL_ORIGIN, CAPITOL_YAW, -360.0, 512.0, "mc6_corporate_ziggurat_440m", 0.0, 0.78, "arden_civic_limestone"),
            (CAPITOL_ORIGIN, CAPITOL_YAW, +360.0, 512.0, "mc6_aspire_loop_arch_420m", 0.0, 0.80, "arden_civic_slate_tower"),
            (CAPITOL_ORIGIN, CAPITOL_YAW, -488.0, 290.0, "mc6_cornice_pilaster_tower_175m", 0.0, 1.10, "arden_civic_limestone"),
            (CAPITOL_ORIGIN, CAPITOL_YAW, +468.0, 290.0, "mc6_hooded_slate_slab_155m", 0.0, 1.15, "arden_civic_slate_tower"),
            (CAPITOL_ORIGIN, CAPITOL_YAW, -88.0, 560.0, "mc6_hooded_slate_slab_155m", 0.0, 1.24, "arden_civic_slate_tower"),
            (CAPITOL_ORIGIN, CAPITOL_YAW, +88.0, 560.0, "mc6_cornice_pilaster_tower_175m", 0.0, 1.20, "arden_civic_limestone"),
            (CAPITOL_ORIGIN, CAPITOL_YAW, -264.0, 690.0, "mc6_airfoil_blade_310m", 0.0, 0.76, "arden_civic_limestone"),
            (CAPITOL_ORIGIN, CAPITOL_YAW, +264.0, 690.0, "mc6_cornice_pilaster_tower_175m", 0.0, 1.14, "arden_civic_slate_tower"),
            (CAPITOL_ORIGIN, CAPITOL_YAW, -488.0, 130.0, "mc6_arcology_biodome_96m", 0.0, 0.94, "arden_civic_limestone"),
            (CAPITOL_ORIGIN, CAPITOL_YAW, +468.0, 130.0, "mc6_arcology_biodome_96m", 0.0, 0.92, "arden_civic_limestone"),
            # East Crescent Wing angled -8 deg curving naturally toward the River Estuary mouth!
            ((480.0, 480.0), -8.0, +160.0, +96.0, "mc6_cornice_pilaster_tower_175m", 0.0, 1.08, "arden_civic_limestone"),
            ((480.0, 480.0), -8.0, +240.0, +192.0, "mc6_hooded_slate_slab_155m", 0.0, 1.02, "arden_civic_slate_tower"),
            ((480.0, 480.0), -8.0, +96.0, +240.0, "mc6_bevel_hood_monolith_130m", 90.0, 1.06, "arden_civic_limestone"),
            # West Crescent Wing angled +12 deg curving naturally toward West Harbor-Ridge!
            ((-540.0, 340.0), +12.0, -96.0, +96.0, "mc6_cornice_pilaster_slim_145m", 0.0, 1.05, "arden_civic_slate_tower"),
            ((-540.0, 340.0), +12.0, -192.0, +192.0, "mc6_curved_louver_wing_92m", 0.0, 1.06, "arden_civic_limestone"),
        ]
        for orig, oyaw, lx, ly, pid, ryaw, sc, pal in crescent_towers:
            wx, wy = local_to_world(lx, ly, orig, oyaw)
            if is_water(wx, wy, shore_margin=22.0, river_margin=28.0):
                continue
            wz = meridian_terrace_z(wx, wy)
            self.place("urb_city_block_plinth_48m", wx, wy, wz, yaw=oyaw, palette="arden_urban_street", ring=self._ring_of(wx, wy), district="d1_crescent_capitol")
            self.place(pid, wx, wy, wz, yaw=oyaw + ryaw, scale=sc, palette=pal, ring=self._ring_of(wx, wy), district="d1_crescent_capitol", is_building=True, building_weight=2, band="band1_core")
            self.occ.add(wx, wy, 23.5)

        # --- DISTRICT 2: WEST HARBOR-RIDGE MIDTOWN (climbing NW @ -19 deg!) ---
        w_orig, w_yaw = (-1480.0, 440.0), -19.0
        for lx, ly in ((0.0, 0.0), (-420.0, 180.0)):
            wx, wy = local_to_world(lx, ly, w_orig, w_yaw)
            wz = meridian_terrace_z(wx, wy)
            self.place("urb_transit_hub_plaza_48m", wx, wy, wz, yaw=w_yaw, palette="arden_civic_limestone", ring=2, district="d2_west_harbor_ridge", is_building=True, building_weight=2, band="band1_core")
            self.occ.add(wx, wy, 36.0)
            sqx, sqy = local_to_world(lx + 52.0, ly, w_orig, w_yaw)
            self.place("urb_city_block_plinth_48m", sqx, sqy, wz, yaw=w_yaw, palette="arden_urban_street", ring=2, district="d2_west_harbor_ridge")
            self.place("ard_botanical_conservatory_dome_18m", sqx, sqy, wz + 0.22, yaw=w_yaw + 25.0, scale=1.06, palette="arden_civic_limestone", ring=2, district="d2_west_harbor_ridge", is_building=True, band="band1_core")
            self.occ.add(sqx, sqy, 32.0)

        west_towers = [
            # Lower Ridge Mini-Skyline (~120-210 m) — (+168, +184) keeps hub_d2_west_midtown (-1410, 500) 100% clear!
            (+96.0, -96.0, "mc6_airfoil_blade_310m", 12.0, 0.68, "arden_civic_slate_tower"),
            (+192.0, -48.0, "mc6_cornice_pilaster_tower_175m", 0.0, 1.04, "arden_civic_limestone"),
            (+168.0, +184.0, "mc6_hooded_slate_slab_155m", 90.0, 1.06, "arden_civic_slate_tower"),
            (+192.0, +96.0, "mc6_bevel_hood_monolith_130m", 0.0, 1.04, "arden_civic_limestone"),
            (-96.0, -96.0, "mc6_cornice_pilaster_slim_145m", 0.0, 0.96, "arden_civic_limestone"),
            (-96.0, +96.0, "mc6_arcology_biodome_96m", 0.0, 0.88, "arden_civic_limestone"),
            # Upper Ridge Mini-Skyline climbing NW (~95-175 m)
            (-360.0, +240.0, "mc6_cornice_pilaster_tower_175m", 0.0, 0.96, "arden_civic_limestone"),
            (-480.0, +144.0, "mc6_hooded_slate_slab_155m", 0.0, 0.94, "arden_civic_slate_tower"),
            (-480.0, +288.0, "mc6_bevel_hood_monolith_130m", 90.0, 0.98, "arden_civic_limestone"),
            (-265.0, +248.0, "mc6_cornice_pilaster_slim_145m", 0.0, 0.92, "arden_civic_slate_tower"),
            (-576.0, +240.0, "mc6_curved_louver_wing_92m", 0.0, 1.02, "arden_civic_limestone"),
        ]
        for lx, ly, pid, ryaw, sc, pal in west_towers:
            wx, wy = local_to_world(lx, ly, w_orig, w_yaw)
            if is_water(wx, wy, shore_margin=24.0):
                continue
            # V10 Micro-Neighborhood Hard Gate: NEVER spawn luxury towers in low-wealth/seedy pockets!
            if pid in LUXURY_CORPORATE_TOWER_PARTS and not self.micro_field.building_profile(self.micro_field.sample(wx, wy)).allow_luxury_towers:
                continue
            wz = meridian_terrace_z(wx, wy)
            self.place("urb_city_block_plinth_48m", wx, wy, wz, yaw=w_yaw, palette="arden_urban_street", ring=2, district="d2_west_harbor_ridge")
            self.place(pid, wx, wy, wz, yaw=w_yaw + ryaw, scale=sc, palette=pal, ring=2, district="d2_west_harbor_ridge", is_building=True, building_weight=2, band="band1_core")
            self.occ.add(wx, wy, 23.5)

        # --- DISTRICT 4: COLOSSAL ANGLED (+21 deg) 6-HANGAR STARPORT APRON & CURVED FOUNDRY DOCKS ---
        # 100% pure heavy concrete tarmac (ZERO car roads or intersections!)
        for sx in range(-264, 288, 48):
            for sy in range(-144, 168, 48):
                wx, wy = starport_local_to_world(float(sx), float(sy))
                if not is_water(wx, wy, shore_margin=10.0, river_margin=12.0):
                    self.place("urb_city_block_plinth_48m", wx, wy, 3.2, yaw=STARPORT_YAW, palette="arden_harbor_industrial", ring=2, district="d4_east_estuary_starport_foundry")

        # 6 Giant 80 m Open-Maw Flight Hangars (4 North Apron + 2 East Apron, angled +21 deg!)
        for hlx, hly, hryaw in [
            (-204.0, +132.0, 0.0), (-68.0, +132.0, 0.0), (+68.0, +132.0, 0.0), (+204.0, +132.0, 0.0),
            (+256.0, +32.0, -90.0), (+256.0, -92.0, -90.0),
        ]:
            wx, wy = starport_local_to_world(hlx, hly)
            self.place("indc_double_wide_customs_hall_80m", wx, wy, 3.2, yaw=STARPORT_YAW + hryaw, scale=0.92, palette="arden_civic_slate_tower", ring=2, district="d4_east_estuary_starport_foundry", is_building=True, building_weight=2, band="band1_core")
            self.occ.add(wx, wy, 42.0)

        atc_x, atc_y = starport_local_to_world(-268.0, +52.0)
        self.place("st2_control_tower_monolith_36m", atc_x, atc_y, 3.42, yaw=STARPORT_YAW - 25.0, scale=1.22, palette="arden_civic_limestone", ring=2, district="d4_east_estuary_starport_foundry", is_building=True, band="band1_core")
        for flx, fly, fpid in [
            (+258.0, +138.0, "rf3_cryo_tank_monolith_32m"), (+292.0, +138.0, "rf3_cryo_tank_monolith_32m"),
            (+258.0, +96.0, "rf3_ore_hopper_silo_24m"), (+292.0, +96.0, "rf3_ore_hopper_silo_24m"),
            # V11 Pass 2: Working starport logistics terminals, fuel depots & waterfront freight cranes on open apron margins (100% clear of all 5 pads!)
            (-168.0, +34.0, "st2_cargo_customs_warehouse_28m"), (-114.0, +34.0, "rf3_cryo_tank_monolith_32m"),
            (+126.0, +30.0, "cg1_bulk_cryo_transfer_bay_28m"), (+176.0, +30.0, "rf3_ore_hopper_silo_24m"),
            (-268.0, -34.0, "cdi2_modular_container_flats_32m"), (-136.0, -148.0, "cg1_cantilever_port_crane_48m"),
            (+2.0, -148.0, "cg1_cantilever_port_crane_48m"), (+132.0, -148.0, "cg1_cantilever_port_crane_48m"),
        ]:
            wx, wy = starport_local_to_world(flx, fly)
            if not is_water(wx, wy, shore_margin=4.0, river_margin=6.0):
                self.place(fpid, wx, wy, 3.42, yaw=STARPORT_YAW, scale=0.92, palette="arden_harbor_industrial", ring=2, district="d4_east_estuary_starport_foundry", is_building=True, band="band1_core")
        for fx_l in range(-288, 288, 24):
            wx, wy = starport_local_to_world(float(fx_l), +180.0)
            self.place("gw_perimeter_security_fence_12m", wx, wy, 3.22, yaw=STARPORT_YAW, palette="arden_harbor_industrial", ring=2, district="d4_east_estuary_starport_foundry")

        # 5 Heavy Capital Landing Pads on the angled +21 deg East Starport Flight Apron!
        east_pads_local = [
            ("pad_4_east_heavy_west", -204.0, -96.0, 3.2, [72.0, 72.0], "East Estuary Heavy Starport Berth 1"),
            ("pad_5_east_heavy_center_w", -68.0, -96.0, 3.2, [72.0, 72.0], "East Estuary Heavy Starport Berth 2"),
            ("pad_6_east_heavy_center_e", +68.0, -96.0, 3.2, [72.0, 72.0], "East Estuary Heavy Starport Berth 3"),
            ("pad_7_east_heavy_east", +192.0, -96.0, 3.2, [68.0, 68.0], "East Estuary Heavy Starport Berth 4"),
            ("pad_8_east_orbital_shuttle", -10.0, +24.0, 3.2, [66.0, 66.0], "East Estuary Orbital Freighter Berth"),
        ]
        s_rad = math.radians(STARPORT_YAW)
        for pname, plx, ply, pz, sz, pnote in east_pads_local:
            px, py = starport_local_to_world(plx, ply)
            rfx, rfy = starport_local_to_world(plx + 10.0, ply)
            self.pads.append({
                "name": pname,
                "centre": [round(px, 2), round(py, 2), pz],
                "nose": [round(math.cos(s_rad), 3), round(math.sin(s_rad), 3), 0.0],
                "size_m": sz,
                "clear_height_m": 250.0,
                "ramp_foot": [round(rfx, 2), round(rfy, 2), pz],
                "terrace_top_u": pz,
                "checked_clear": True,
                "note": pnote,
            })
            self.place("cg1_unified_heavy_cargo_deck_76m", px, py, pz, yaw=STARPORT_YAW, scale=0.86, palette="arden_harbor_industrial", ring=2, district="d4_east_estuary_starport_foundry")
            c1x, c1y = starport_local_to_world(plx + 34.0, ply + 28.0)
            c2x, c2y = starport_local_to_world(plx - 34.0, ply + 26.0)
            self.place("mkh_cryo_fuel_cart", c1x, c1y, pz + 0.22, yaw=STARPORT_YAW - 30.0, ring=2, district="d4_east_estuary_starport_foundry")
            self.place("mkh_mobile_boarding_gantry", c2x, c2y, pz + 0.22, yaw=STARPORT_YAW + 15.0, ring=2, district="d4_east_estuary_starport_foundry")
            self.add_light("starport_flood", px, py, pz + 24.0, [0.95, 0.96, 1.0], 72000, 52.0)

        # Curved SE Foundry Cargo Wharf: Cantilever Cranes hugging the curved SE Headland + `gw_industrial_deckway_16m`!
        for cx_cr in range(1580, 2460, 88):
            sy_c = meridian_shore_y(float(cx_cr))
            sy_n = meridian_shore_y(float(cx_cr) + 40.0)
            ang_c = math.degrees(math.atan2(sy_n - sy_c, 40.0))
            wx = float(cx_cr) - math.sin(math.radians(ang_c)) * 32.0
            wy = sy_c + math.cos(math.radians(ang_c)) * 32.0
            if not in_east_starport_apron(wx, wy) and not is_water(wx, wy, shore_margin=10.0, river_margin=16.0):
                self.place("urb_city_block_plinth_48m", wx, wy, 3.2, yaw=ang_c, palette="arden_industrial_gritty", ring=2, district="d4_east_estuary_starport_foundry")
                self.place("cg1_cantilever_port_crane_48m", wx, wy, 3.2, yaw=ang_c, scale=1.08, palette="arden_industrial_gritty", ring=2, district="d4_east_estuary_starport_foundry", is_building=True, band="band1_core")
                self.occ.add(wx, wy, 30.0)

        # NOTE (v12 Unified City Graph): Removed the legacy rigid-pitch `gw_industrial_deckway_16m`
        # diagonal ribbon & buried z=3.25 `gw_industrial_junction_16m` here — Port Meridian's
        # unified planar road graph now routes a seamless continuous 16 m Seam Arterial right
        # through East Foundry with mitered intersections and zero railing kinks!

        # Towering Gritty Foundry Smokestacks, Cracking Towers & Smelter Bastions (angled -22 deg along SE headland!)
        f_orig, f_yaw = (2120.0, -180.0), -22.0
        for flx, fly, fpid, fryaw, fsc in [
            (-160.0, -120.0, "rf3_cracker_monolith_150m", 0.0, 0.98),
            (-48.0, +48.0, "indc_exhaust_spire_tower_240m", 0.0, 0.88),
            (+128.0, +48.0, "indc_split_foundry_tower_310m", 90.0, 0.80),
            (+220.0, -80.0, "rf3_smelter_bastion_96m", 0.0, 1.02),
            (+280.0, +48.0, "rf3_cracker_monolith_150m", 90.0, 0.94),
            (+48.0, -128.0, "rf3_smelter_bastion_96m", 180.0, 0.96),
            (-96.0, +240.0, "indc_exhaust_spire_tower_240m", 0.0, 0.78),
            (+96.0, +280.0, "indc_battered_wing_monolith_150m", 90.0, 0.88),
            (-192.0, +380.0, "indc_stepped_workers_block_96m", 0.0, 0.90),
            (+192.0, +240.0, "indc_stepped_workers_block_96m", 180.0, 0.88),
            (+48.0, +460.0, "indc_battered_wing_monolith_150m", 0.0, 0.80),
        ]:
            wx, wy = local_to_world(flx, fly, f_orig, f_yaw)
            if is_water(wx, wy, shore_margin=22.0, river_margin=26.0) or in_east_starport_apron(wx, wy):
                continue
            wz = meridian_terrace_z(wx, wy)
            self.place("urb_city_block_plinth_48m", wx, wy, wz, yaw=f_yaw, palette="arden_industrial_gritty", ring=2, district="d4_east_estuary_starport_foundry")
            self.place(fpid, wx, wy, wz, yaw=f_yaw + fryaw, scale=fsc, palette="arden_industrial_gritty", ring=2, district="d4_east_estuary_starport_foundry", is_building=True, building_weight=2, band="band1_core")
            self.occ.add(wx, wy, 23.5)

        # --- DISTRICT 5: WINDING UPPER RIVER-VALLEY COMMUTER TOWN (far NNE (+1850, +2100) @ +28 deg!) ---
        d5_orig, d5_yaw = (1860.0, 2120.0), +28.0
        # Vaulted Transit Station on West Bank + Commuter Shuttle Pad on East Bank overlooking river bend!
        th_x, th_y = local_to_world(-176.0, -48.0, d5_orig, d5_yaw)
        th_z = meridian_terrace_z(th_x, th_y)
        self.place("urb_transit_hub_plaza_48m", th_x, th_y, th_z, yaw=d5_yaw, palette="arden_civic_limestone", ring=3, district="d5_upper_river_valley_town", is_building=True, building_weight=2, band="band1_core")
        self.occ.add(th_x, th_y, 38.0)

        pad5_x, pad5_y = local_to_world(+240.0, -96.0, d5_orig, d5_yaw)
        pad5_z = meridian_terrace_z(pad5_x, pad5_y)
        self.place("ard_cliff_starport_apron_28m", pad5_x, pad5_y, pad5_z, yaw=d5_yaw, scale=1.45, palette="arden_civic_limestone", ring=3, district="d5_upper_river_valley_town")
        self.occ.add(pad5_x, pad5_y, 38.0)
        self.pads.append({
            "name": "pad_11_river_valley_commuter",
            "centre": [round(pad5_x, 2), round(pad5_y, 2), round(pad5_z + 0.2, 2)],
            "nose": [0.0, -1.0, 0.0],
            "size_m": [42.0, 42.0],
            "clear_height_m": 250.0,
            "ramp_foot": [round(pad5_x + 8.0, 2), round(pad5_y, 2), round(pad5_z + 0.2, 2)],
            "terrace_top_u": round(pad5_z + 0.2, 2),
            "checked_clear": True,
            "note": "District 5 Winding Upper River-Valley Commuter Town Shuttle Pad",
        })
        # Mid-rise Valley Commercial Skyline straddling both banks at +28 deg (expanded V6 satellite hub)!
        for lx, ly, pid, sc, pal in [
            (-176.0, +96.0, "mc6_cornice_pilaster_tower_175m", 0.88, "arden_civic_limestone"),
            (-272.0, +48.0, "mc6_hooded_slate_slab_155m", 0.84, "arden_civic_slate_tower"),
            (-224.0, +192.0, "mc6_bevel_hood_monolith_130m", 0.90, "arden_civic_limestone"),
            (-368.0, +144.0, "mc6_cornice_pilaster_slim_145m", 0.82, "arden_civic_limestone"),
            (+176.0, +48.0, "mc6_cornice_pilaster_slim_145m", 0.92, "arden_civic_slate_tower"),
            (+240.0, +144.0, "mc6_curved_louver_wing_92m", 0.98, "arden_civic_limestone"),
            (+144.0, +192.0, "mc6_arcology_biodome_96m", 0.82, "arden_civic_limestone"),
            (+320.0, +240.0, "mc6_hooded_slate_slab_155m", 0.80, "arden_civic_slate_tower"),
            (+288.0, +48.0, "mc6_bevel_hood_monolith_130m", 0.84, "arden_civic_limestone"),
        ]:
            wx, wy = local_to_world(lx, ly, d5_orig, d5_yaw)
            if is_water(wx, wy, river_margin=28.0):
                continue
            wz = meridian_terrace_z(wx, wy)
            self.place("urb_city_block_plinth_48m", wx, wy, wz, yaw=d5_yaw, palette="arden_urban_street", ring=3, district="d5_upper_river_valley_town")
            self.place(pid, wx, wy, wz, yaw=d5_yaw, scale=sc, palette=pal, ring=3, district="d5_upper_river_valley_town", is_building=True, building_weight=2, band="band1_core")
            self.occ.add(wx, wy, 32.0)

        # --- DISTRICT 6: HIGH WESTERN RIDGE TERRACED RESEARCH TOWN (WNW (-2780, +1340) @ -16 deg!) ---
        d6_orig, d6_yaw = (-2780.0, 1340.0), -16.0
        th6_x, th6_y = local_to_world(+148.0, -56.0, d6_orig, d6_yaw)
        th6_z = meridian_terrace_z(th6_x, th6_y)
        self.place("urb_transit_hub_plaza_48m", th6_x, th6_y, th6_z, yaw=d6_yaw, palette="arden_alpine_research", ring=3, district="d6_west_ridge_research_suburb", is_building=True, building_weight=2, band="band1_core")
        self.occ.add(th6_x, th6_y, 38.0)

        obs_x, obs_y = local_to_world(-48.0, +112.0, d6_orig, d6_yaw)
        obs_z = meridian_terrace_z(obs_x, obs_y)
        self.place("urb_city_block_plinth_48m", obs_x, obs_y, obs_z, yaw=d6_yaw, palette="arden_alpine_research", ring=3, district="d6_west_ridge_research_suburb")
        self.place("mc6_airfoil_blade_310m", obs_x, obs_y, obs_z, yaw=d6_yaw + 14.0, scale=0.72, palette="arden_alpine_research", ring=3, district="d6_west_ridge_research_suburb", is_building=True, building_weight=2, band="band1_core")
        self.occ.add(obs_x, obs_y, 38.0)

        for lx, ly in ((-160.0, 0.0), (+48.0, +48.0), (-96.0, -96.0), (-256.0, +96.0)):
            wx, wy = local_to_world(lx, ly, d6_orig, d6_yaw)
            wz = meridian_terrace_z(wx, wy)
            self.place("urb_city_block_plinth_48m", wx, wy, wz, yaw=d6_yaw, palette="arden_alpine_research", ring=3, district="d6_west_ridge_research_suburb")
            self.place("mc6_arcology_biodome_96m", wx, wy, wz, yaw=d6_yaw, scale=0.84, palette="arden_alpine_research", ring=3, district="d6_west_ridge_research_suburb", is_building=True, building_weight=2, band="band1_core")
            self.occ.add(wx, wy, 36.0)
        for lx, ly in ((-340.0, +140.0), (+220.0, +160.0)):
            wx, wy = local_to_world(lx, ly, d6_orig, d6_yaw)
            wz = meridian_terrace_z(wx, wy)
            self.place("ard_atmo_sensor_spire_34m", wx, wy, wz + 0.22, yaw=d6_yaw, scale=1.42, palette="arden_alpine_research", ring=3, district="d6_west_ridge_research_suburb", is_building=True, band="band2_inner")
            self.occ.add(wx, wy, 20.0)

        pad6_x, pad6_y = local_to_world(+240.0, -110.0, d6_orig, d6_yaw)
        pad6_z = meridian_terrace_z(pad6_x, pad6_y)
        self.place("ard_cliff_starport_apron_28m", pad6_x, pad6_y, pad6_z, yaw=d6_yaw, scale=1.38, palette="arden_alpine_research", ring=3, district="d6_west_ridge_research_suburb")
        self.occ.add(pad6_x, pad6_y, 38.0)
        self.pads.append({
            "name": "pad_10_west_ridge_research",
            "centre": [round(pad6_x, 2), round(pad6_y, 2), round(pad6_z + 0.2, 2)],
            "nose": [0.0, -1.0, 0.0],
            "size_m": [40.0, 40.0],
            "clear_height_m": 250.0,
            "ramp_foot": [round(pad6_x + 8.0, 2), round(pad6_y, 2), round(pad6_z + 0.2, 2)],
            "terrace_top_u": round(pad6_z + 0.2, 2),
            "checked_clear": True,
            "note": "District 6 High Western Ridge Terraced Research Suburb Shuttle Deck",
        })

        # --- DISTRICT 7: FAR-WEST SHELTERED COVE MARITIME TOWN ((-4120, -260) @ +34 deg!) ---
        d7_orig, d7_yaw = (-4120.0, -260.0), +34.0
        # Twin Coastal Lighthouses on rocky cape points framing the sheltered cove!
        for lhx, lhy, lhsc in ((-4560.0, -640.0, 1.60), (-3760.0, -195.0, 1.40)):
            lhz = max(3.4, meridian_terrain_z(lhx, lhy) + 0.4)
            self.place("hs3_coastal_lighthouse_beacon_26m", lhx, lhy, lhz, yaw=d7_yaw, scale=lhsc, palette="arden_oldtown_maritime", ring=3, district="d7_far_west_cove_maritime", is_building=True, band="band2_inner")
            self.occ.add(lhx, lhy, 24.0)

        # Weathered Cedar Timber Boardwalk curving right along the sheltered cove waterfront!
        cove_bw_pts = []
        for cx_b in range(-4380, -3760, 60):
            sy_b = meridian_shore_y(float(cx_b))
            cove_bw_pts.append((float(cx_b) - 8.0, sy_b + 28.0))
        self._place_ground_road_ribbon(cove_bw_pts, part_id="gw_frontier_boardwalk_12m", step_m=11.8, palette="arden_oldtown_maritime", ring=3, district="d7_far_west_cove_maritime")

        # V6 FIX: Solid Engineered Harbor Piers bolted continuously to the cove quay — ZERO detached/submerged shacks in water!
        for ax in (-4310.0, -4160.0):
            sy_w = meridian_shore_y(ax)
            ang_w = math.degrees(math.atan2(meridian_shore_y(ax + 30.0) - sy_w, 30.0))
            nx_out = math.sin(math.radians(ang_w))
            ny_out = -math.cos(math.radians(ang_w))
            # Continuous solid concrete pier deck stepping out from the seawall (0 m -> 48 m -> 92 m)
            for p_dist in (8.0, 48.0, 88.0):
                px = ax + nx_out * p_dist
                py = sy_w + ny_out * p_dist
                self.place("urb_city_block_plinth_48m", px, py, 3.2, yaw=ang_w, palette="arden_oldtown_maritime", ring=3, district="d7_far_west_cove_maritime")
                self.occ.add(px, py, 24.0)
            # Aquaculture dock & hydro pod cleanly seated ON TOP of the solid pier deck (Z = +3.42 m!)
            p_mid_x, p_mid_y = ax + nx_out * 48.0, sy_w + ny_out * 48.0
            p_end_x, p_end_y = ax + nx_out * 88.0, sy_w + ny_out * 88.0
            self.place("hs3_aquaculture_dock_16m", p_mid_x, p_mid_y, 3.42, yaw=ang_w, scale=1.24, palette="arden_oldtown_maritime", ring=3, district="d7_far_west_cove_maritime", is_building=True, band="band1_core")
            self.place("hs3_hydro_pier_pod_14m", p_end_x, p_end_y, 3.42, yaw=ang_w + 180.0, scale=1.18, palette="arden_oldtown_maritime", ring=3, district="d7_far_west_cove_maritime", is_building=True, band="band1_core")
            # Harbor crane squarely on dry quay behind pier
            cr_x, cr_y = ax - nx_out * 36.0, sy_w - ny_out * 36.0
            self.place("cg1_cantilever_port_crane_48m", cr_x, cr_y, 3.2, yaw=ang_w, scale=0.88, palette="arden_oldtown_maritime", ring=3, district="d7_far_west_cove_maritime", is_building=True, band="band1_core")
            self.occ.add(cr_x, cr_y, 24.0)

        g7_x, g7_y = local_to_world(-40.0, +48.0, d7_orig, d7_yaw)
        g7_z = meridian_terrace_z(g7_x, g7_y)
        self.place("st2_trade_guildhall_32m", g7_x, g7_y, g7_z + 0.22, yaw=d7_yaw, scale=1.20, palette="arden_oldtown_maritime", ring=3, district="d7_far_west_cove_maritime", is_building=True, building_weight=2, band="band1_core")
        self.occ.add(g7_x, g7_y, 30.0)

        pad7_x, pad7_y = local_to_world(+180.0, +110.0, d7_orig, d7_yaw)
        pad7_z = meridian_terrace_z(pad7_x, pad7_y)
        self.place("ard_cliff_starport_apron_28m", pad7_x, pad7_y, pad7_z, yaw=d7_yaw, scale=1.35, palette="arden_oldtown_maritime", ring=3, district="d7_far_west_cove_maritime")
        self.occ.add(pad7_x, pad7_y, 38.0)
        self.pads.append({
            "name": "pad_9_west_cove_maritime",
            "centre": [round(pad7_x, 2), round(pad7_y, 2), round(pad7_z + 0.2, 2)],
            "nose": [1.0, 0.0, 0.0],
            "size_m": [38.0, 38.0],
            "clear_height_m": 250.0,
            "ramp_foot": [round(pad7_x + 8.0, 2), round(pad7_y, 2), round(pad7_z + 0.2, 2)],
            "terrace_top_u": round(pad7_z + 0.2, 2),
            "checked_clear": True,
            "note": "District 7 Far-West Sheltered Cove Timber-Concrete Maritime Shuttle Pad",
        })

        # --- DISTRICT 8: FAR-EAST OFFSHORE PETRO-REFINERY & TANKER PENINSULA ((+3760, -640) @ -24 deg!) ---
        d8_orig, d8_yaw = (3760.0, -640.0), -24.0
        # Pure heavy industrial deckway spine along the curved peninsula!
        self._place_ground_road_ribbon(
            [(3320.0, -520.0), (3560.0, -610.0), (3820.0, -700.0), (4080.0, -730.0)],
            part_id="gw_industrial_deckway_16m", palette="arden_industrial_gritty", ring=3, district="d8_far_east_refinery_peninsula",
        )
        for jx, jy in ((3540.0, -600.0), (3840.0, -705.0)):
            self.place("gw_industrial_junction_16m", jx, jy, 3.25, yaw=d8_yaw, palette="arden_industrial_gritty", ring=3, district="d8_far_east_refinery_peninsula")

        # Twin Offshore Deepwater Tanker & Orbital Freight Piers extending CONTINUOUSLY from the solid wharf into deep water!
        for pier_lx in (-180.0, +160.0):
            for pier_ly in (-136.0, -184.0, -232.0, -280.0, -328.0, -376.0):
                px, py = local_to_world(pier_lx, pier_ly, d8_orig, d8_yaw)
                self.place("urb_city_block_plinth_48m", px, py, 3.2, yaw=d8_yaw, palette="arden_industrial_gritty", ring=3, district="d8_far_east_refinery_peninsula")
                if pier_ly == -136.0:
                    self.place("cdi2_modular_container_flats_32m", px, py, 3.42, yaw=d8_yaw, scale=0.88, palette="arden_industrial_gritty", ring=3, district="d8_far_east_refinery_peninsula", is_building=True, building_weight=2, band="band1_core")
                if pier_ly in (-280.0, -376.0):
                    self.place("cg1_cantilever_port_crane_48m", px, py, 3.2, yaw=d8_yaw + (90.0 if pier_lx < 0 else -90.0), scale=1.15, palette="arden_industrial_gritty", ring=3, district="d8_far_east_refinery_peninsula", is_building=True, band="band1_core")

        # V7 Reusable `city_gen`: Full Continuous East Foundry Back-Alley Corridor (Shot 3 Showcase!)
        self.east_alley_info = self.alley_gen.build_back_alley_corridor(
            self,
            self.enterable_placer,
            EAST_FOUNDRY_ALLEY_ORIGIN,
            EAST_FOUNDRY_ALLEY_YAW,
            deck_z=3.2,
            theme="underworld_grunge",
            district="d4_east_estuary_starport_foundry",
            palette="arden_industrial_gritty",
            ring=2,
            corridor_name="east_foundry_back_alley_corridor",
        )

        # V7 Reusable `city_gen`: Full Continuous Far-West Cove Maritime Walkway & Bazaar Strip (Shot 5 Showcase!)
        self.west_cove_promenade_info = self.alley_gen.build_coastal_promenade_strip(
            self,
            self.enterable_placer,
            WEST_COVE_PROMENADE_ORIGIN,
            WEST_COVE_PROMENADE_YAW,
            deck_z=3.2,
            district="d7_far_west_cove_maritime",
            theme="harbor_maritime",
            palette="arden_oldtown_maritime",
            ring=3,
        )

        # Heavy Refinery Cracking Towers & Foundry Spires angled -24 deg along the expanded spit!
        for rlx, rly, rpid, rryaw, rsc in [
            (-240.0, +64.0, "rf3_cracker_monolith_150m", 0.0, 1.06),
            (-64.0, +160.0, "indc_split_foundry_tower_310m", 0.0, 0.86),
            (+128.0, +144.0, "indc_exhaust_spire_tower_240m", 90.0, 0.94),
            (+280.0, +48.0, "rf3_cracker_monolith_150m", 90.0, 1.02),
            (+32.0, +48.0, "rf3_smelter_bastion_96m", 0.0, 1.06),
            (-160.0, +240.0, "rf3_cracker_monolith_150m", 180.0, 0.94),
            (+220.0, +220.0, "indc_exhaust_spire_tower_240m", 0.0, 0.82),
            (-320.0, +144.0, "cg1_freight_dispatch_tower_38m", 0.0, 1.15),
            (-80.0, +350.0, "rf3_smelter_bastion_96m", 90.0, 0.98),
            (+120.0, +360.0, "rf3_cracker_monolith_150m", 0.0, 0.92),
        ]:
            wx, wy = local_to_world(rlx, rly, d8_orig, d8_yaw)
            if is_water(wx, wy, shore_margin=24.0):
                continue
            wz = meridian_terrace_z(wx, wy)
            self.place("urb_city_block_plinth_48m", wx, wy, wz, yaw=d8_yaw, palette="arden_industrial_gritty", ring=3, district="d8_far_east_refinery_peninsula")
            self.place(rpid, wx, wy, wz, yaw=d8_yaw + rryaw, scale=rsc, palette="arden_industrial_gritty", ring=3, district="d8_far_east_refinery_peninsula", is_building=True, building_weight=2, band="band1_core")
            self.occ.add(wx, wy, 36.0)

        pad8_x, pad8_y = local_to_world(0.0, -116.0, d8_orig, d8_yaw)
        self.place("urb_city_block_plinth_48m", pad8_x, pad8_y, 3.2, yaw=d8_yaw, palette="arden_industrial_gritty", ring=3, district="d8_far_east_refinery_peninsula")
        self.place("cg1_unified_heavy_cargo_deck_76m", pad8_x, pad8_y, 3.2, yaw=d8_yaw, scale=0.88, palette="arden_industrial_gritty", ring=3, district="d8_far_east_refinery_peninsula")
        self.occ.add(pad8_x, pad8_y, 48.0)
        self.pads.append({
            "name": "pad_12_east_refinery_freight",
            "centre": [round(pad8_x, 2), round(pad8_y, 2), 3.2],
            "nose": [round(math.cos(math.radians(d8_yaw)), 3), round(math.sin(math.radians(d8_yaw)), 3), 0.0],
            "size_m": [72.0, 72.0],
            "clear_height_m": 250.0,
            "ramp_foot": [round(pad8_x + 10.0, 2), round(pad8_y, 2), 3.2],
            "terrace_top_u": 3.2,
            "checked_clear": True,
            "note": "District 8 Far-East Offshore Petro-Refinery & Tanker Peninsula Heavy Pad",
        })

    # -----------------------------------------------------------------------
    # PHASE C2: FULL CONNECTED SCI-FI TRANSIT NETWORK (`city_gen.TransitNetworkGenerator`!)
    #   End-to-end Elevated Maglev Trunk + River-Valley Branch + Street Tram Spines +
    #   Underground Metro Stations serving ALL 8/8 districts w/ ZERO stubs & ZERO road cars!
    # -----------------------------------------------------------------------
    def build_connected_transit_network(self) -> None:
        if self.profile.tier != "capital":
            return

        # 1. All 8 District Transfer Hubs & Enterable Underground Tram Stations
        dt_hub_x, dt_hub_y = capitol_local_to_world(480.0, -52.0)
        hubs = [
            TransitHubSpec(
                hub_id="hub_d1_downtown", name="Meridian Promenade Transfer Hub",
                district="d1_crescent_capitol", x=dt_hub_x, y=dt_hub_y, yaw_deg=(CAPITOL_YAW + 180.0) % 360.0,
                z_override=3.2, place_transfer_hub_mesh=True, place_underground_station=True,
                underground_offset_local=(-42.0, 0.0), theme="concord_pristine", palette="arden_civic_limestone",
                ring=1, lines=("M1_Bayfront_Maglev", "M2_RiverValley_Maglev", "T1_Downtown_Promenade_Tram", "U1_Metro_Loop"),
            ),
            TransitHubSpec(
                hub_id="hub_d2_west_midtown", name="West Harbor-Ridge Transit Hub",
                district="d2_west_harbor_ridge", x=-1410.0, y=500.0, yaw_deg=-19.0,
                place_transfer_hub_mesh=True, place_underground_station=True,
                underground_offset_local=(44.0, 0.0), theme="midtown_civic", palette="arden_civic_limestone",
                ring=2, lines=("M1_Bayfront_Maglev", "T1_Downtown_Promenade_Tram", "U1_Metro_Loop"),
            ),
            TransitHubSpec(
                hub_id="hub_d3_citadel", name="Citadel Causeway Garrison Terminal",
                district="d3_citadel_headland", x=-2175.0, y=-345.0, yaw_deg=CITADEL_YAW,
                place_transfer_hub_mesh=False, place_underground_station=False,
                theme="midtown_civic", palette="arden_citadel_military",
                ring=2, lines=("T1_Downtown_Promenade_Tram",),
            ),
            TransitHubSpec(
                hub_id="hub_d4_east_foundry", name="East Starport & Foundry Interchange",
                district="d4_east_estuary_starport_foundry", x=1825.0, y=-102.0, yaw_deg=-22.0,
                z_override=3.2, place_transfer_hub_mesh=True, place_underground_station=True,
                underground_offset_local=(-40.0, -34.0), theme="foundry_industrial", palette="arden_industrial_gritty",
                ring=2, lines=("M1_Bayfront_Maglev", "T2_East_Foundry_Tram", "U1_Metro_Loop"),
            ),
            TransitHubSpec(
                hub_id="hub_d5_river_valley", name="Upper River-Valley Maglev Station",
                district="d5_upper_river_valley_town", x=1695.0, y=2065.0, yaw_deg=+28.0,
                place_transfer_hub_mesh=True, place_underground_station=True,
                underground_offset_local=(-42.0, 26.0), theme="neighborhood_cozy", palette="arden_civic_limestone",
                ring=3, lines=("M2_RiverValley_Maglev", "U1_Metro_Loop"),
            ),
            TransitHubSpec(
                hub_id="hub_d6_west_ridge", name="High Western Ridge Maglev Hub",
                district="d6_west_ridge_research_suburb", x=-2665.0, y=1265.0, yaw_deg=-16.0,
                place_transfer_hub_mesh=True, place_underground_station=True,
                underground_offset_local=(42.0, 26.0), theme="concord_pristine", palette="arden_alpine_research",
                ring=3, lines=("M1_Bayfront_Maglev", "U1_Metro_Loop"),
            ),
            TransitHubSpec(
                hub_id="hub_d7_west_cove", name="Far-West Cove Maritime Hub",
                district="d7_far_west_cove_maritime", x=-3880.0, y=-150.0, yaw_deg=+34.0,
                place_transfer_hub_mesh=True, place_underground_station=True,
                underground_offset_local=(-42.0, 20.0), theme="harbor_maritime", palette="arden_oldtown_maritime",
                ring=3, lines=("M1_Bayfront_Maglev", "T3_West_Cove_Tram"),
            ),
            TransitHubSpec(
                hub_id="hub_d8_refinery", name="Far-East Refinery Freight Terminal",
                district="d8_far_east_refinery_peninsula", x=3505.0, y=-575.0, yaw_deg=-24.0,
                z_override=3.2, place_transfer_hub_mesh=True, place_underground_station=False,
                theme="foundry_industrial", palette="arden_industrial_gritty",
                ring=3, lines=("M1_Bayfront_Maglev", "T2_East_Foundry_Tram"),
            ),
        ]
        self.transit_gen.build_hubs(
            self,
            self.enterable_placer,
            hubs,
            terrace_z_fn=meridian_terrace_z,
            is_water_fn=lambda x, y: is_water(x, y, shore_margin=14.0, river_margin=18.0),
        )

        # 2. V11 100% CONTINUOUS UNBROKEN Elevated Maglev Backbone + Branch Lines + 7 Bullet-Nose Trainsets!
        #    Every consecutive viaduct segment joins seamlessly (`gap <= 0.15 m`) with ZERO air gaps & ZERO rail stubs!
        spans = [
            # Line M1 Segment A: Far-West Cove -> High Western Ridge (continuous climb directly into West Ridge spine!)
            MaglevSpanSpec(
                line_id="M1_Bayfront_Maglev", span_name="m1_cove_to_west_ridge",
                points=((-3820.0, -85.0, 20.0), (-3520.0, 320.0, 48.0), (-3180.0, 780.0, 72.0), (-2810.0, 1180.0, 86.0), (-2645.0, 1245.0, 88.0)),
                part_id="mc6_elevated_maglev_viaduct_64m", step_m=60.5, palette="arden_civic_slate_tower",
                ring=3, district="west_ridge_transit", connects_hubs=("hub_d7_west_cove", "hub_d6_west_ridge"),
                spawn_viaduct_meshes=True, trainset_fractions=(0.52,), track_side=+1.0,
            ),
            # Line M1 Segment B: High Western Ridge -> West Midtown (rides directly on Phase A Ridge Spine!)
            MaglevSpanSpec(
                line_id="M1_Bayfront_Maglev", span_name="m1_west_ridge_to_midtown",
                points=((-2645.0, 1245.0, 88.0), (-2360.0, 1085.0, 74.0), (-2100.0, 935.0, 58.0), (-1840.0, 790.0, 42.0)),
                part_id="mc6_elevated_maglev_viaduct_64m", step_m=60.5, palette="arden_alpine_research",
                ring=3, district="west_ridge_transit", connects_hubs=("hub_d6_west_ridge", "hub_d2_west_midtown"),
                spawn_viaduct_meshes=False, trainset_fractions=(0.48,), track_side=-1.0,
            ),
            # Line M1 Segment C: West Midtown -> Downtown Crescent North Connector (joins EXACTLY at (-1840, 790) -> (630, 740)!)
            MaglevSpanSpec(
                line_id="M1_Bayfront_Maglev", span_name="m1_midtown_to_downtown",
                points=((-1840.0, 790.0, 42.0), (-1590.0, 675.0, 36.0), (-1340.0, 560.0, 34.0), (-960.0, 620.0, 28.0), (-560.0, 760.0, 26.0), (-80.0, 920.0, 24.0), (420.0, 840.0, 22.0), (630.0, 740.0, 20.0)),
                part_id="mc6_elevated_maglev_viaduct_64m", step_m=60.5, palette="arden_civic_slate_tower",
                ring=2, district="d1_crescent_capitol", connects_hubs=("hub_d2_west_midtown", "hub_d1_downtown"),
                spawn_viaduct_meshes=True, trainset_fractions=(0.28, 0.62), track_side=+1.0,
            ),
            # Line M1 Segment D: Downtown Grand Central -> Lower Estuary Bridge -> East Starport & Foundry!
            MaglevSpanSpec(
                line_id="M1_Bayfront_Maglev", span_name="m1_downtown_to_east_foundry",
                points=((595.0, 425.0, 3.2), (780.0, 370.0, 8.8), (975.0, 310.0, 11.0), (1185.0, 245.0, 8.2), (1385.0, 178.0, 3.2)),
                part_id="urb_highway_viaduct_48m", step_m=45.5, palette="arden_urban_street",
                ring=2, district="estuary_bridges", connects_hubs=("hub_d1_downtown", "hub_d4_east_foundry"),
                spawn_viaduct_meshes=False, trainset_fractions=(0.24, 0.56, 0.90), track_side=+1.0,
            ),
            # Line M1 Segment D2: Continuous East Foundry Perimeter Connector linking Lower Estuary Bridge -> Sea-Bridge (ZERO 1 km gap!)
            MaglevSpanSpec(
                line_id="M1_Bayfront_Maglev", span_name="m1_foundry_connector",
                points=((1385.0, 178.0, 3.2), (1560.0, 195.0, 3.2), (1790.0, 110.0, 3.2), (1990.0, -55.0, 3.2), (2180.0, -175.0, 3.2), (2355.0, -264.0, 3.2)),
                part_id="urb_highway_viaduct_48m", step_m=45.5, palette="arden_industrial_gritty",
                ring=2, district="d4_east_estuary_starport_foundry", connects_hubs=("hub_d4_east_foundry", "hub_d4_east_foundry"),
                spawn_viaduct_meshes=True, trainset_fractions=(0.52,), track_side=+1.0,
            ),
            # Line M1 Segment E: East Foundry -> Shipping Channel Sea-Bridge -> Far-East Refinery Terminal!
            MaglevSpanSpec(
                line_id="M1_Bayfront_Maglev", span_name="m1_foundry_to_refinery",
                points=((2355.0, -264.0, 3.2), (2590.0, -365.0, 9.4), (2845.0, -445.0, 12.6), (3120.0, -502.0, 9.2), (3415.0, -558.0, 3.2)),
                part_id="urb_highway_viaduct_48m", step_m=45.5, palette="arden_urban_street",
                ring=3, district="d8_far_east_refinery_peninsula", connects_hubs=("hub_d4_east_foundry", "hub_d8_refinery"),
                spawn_viaduct_meshes=False, trainset_fractions=(0.52,), track_side=-1.0,
                place_buffer_at_end=True,
            ),
            # Line M2 Branch: Downtown North (630, 740) -> Winding River Valley Maglev Spine -> Upper River-Valley Town!
            MaglevSpanSpec(
                line_id="M2_RiverValley_Maglev", span_name="m2_downtown_to_river_valley",
                points=((630.0, 740.0, 20.0), (830.0, 1020.0, 22.0), (1030.0, 1300.0, 22.0), (1285.0, 1580.0, 22.0), (1525.0, 1845.0, 22.0), (1720.0, 2080.0, 22.0)),
                part_id="mc6_elevated_maglev_viaduct_64m", step_m=60.5, palette="arden_civic_slate_tower",
                ring=3, district="valley_maglev_ribbon", connects_hubs=("hub_d1_downtown", "hub_d5_river_valley"),
                spawn_viaduct_meshes=False, trainset_fractions=(0.44,), track_side=+1.0,
                place_switch_at_start=True, place_buffer_at_end=True,
            ),
        ]
        self.transit_gen.build_maglev_spans(self, spans)

        # 3. V11 100% CONTINUOUS UNBROKEN Street-Level Articulated Sci-Fi Tram Loops & Corridors!
        #    HARD TOPOLOGY LAW: ZERO orphaned trams on flat tiles & ZERO dead-end rail stubs!
        #    Every tram sits squarely on a continuous embedded steel/mag-rail track (gap == 0.00 m)!
        tram_corridors = [
            # Line T1: Downtown Grand Promenade Recessed Mag-Guideway (448 m unbroken `urb_boulevard_4lane_32m`!)
            StreetTramStopSpec(
                stop_id="t1_promenade_central", line_id="T1_Downtown_Promenade_Tram",
                district="d1_crescent_capitol", origin=CAPITOL_ORIGIN, yaw_deg=CAPITOL_YAW, deck_z=3.2,
                tram_local_positions=(
                    (285.0, +1.88, -0.06, 180.0),
                    (178.0, -1.88, -0.06,   0.0),
                    (468.0, +1.88, -0.06, 180.0),
                ),
                shelter_local_positions=(
                    (268.0, +6.8, 0.22, 180.0),
                    (184.0, -6.8, 0.22,   0.0),
                    (468.0, -6.8, 0.22,   0.0),
                ),
                gantry_local_xs=(208.0, 432.0),
                kiosk_local_positions=(
                    (258.0, +7.2, 0.22, 180.0),
                    (298.0, -7.2, 0.22,  20.0),
                    (440.0, -7.2, 0.22,   0.0),
                ),
                palette="arden_civic_limestone", ring=1, connects_hub="hub_d1_downtown",
            ),
        ]
        self.transit_gen.build_street_tram_corridors(self, tram_corridors)

        # Continuous Flush Embedded Street-Tram Lines (`mktr_elevated_magrail_track_beam_16m` flush at `z - 2.04 m`!)
        t2_x = V10_CORRIDOR_X + 3.0
        t2_z = V10_CORRIDOR_BASE_Z + 0.22
        wc_p0 = local_to_world(-110.0, -4.4, WEST_COVE_PROMENADE_ORIGIN, WEST_COVE_PROMENADE_YAW)
        wc_p1 = local_to_world(+210.0, -4.4, WEST_COVE_PROMENADE_ORIGIN, WEST_COVE_PROMENADE_YAW)
        continuous_tram_lines = [
            # Line T2: West Harbor-Ridge Continuous Street-Tram Loop (runs straight through Belvedere Civic Plaza
            #          -> Saffron Terrace Market -> Cinderhook Fringe -> West-Basin Yard -> Midtown Return Loop!)
            ContinuousStreetTramLineSpec(
                line_id="T2_West_Harbor_Loop",
                name="t2_west_harbor_belvedere_loop",
                district="d2_west_harbor_ridge",
                points=(
                    (t2_x, 686.0, t2_z),
                    (t2_x, 468.0, t2_z),
                    (t2_x, 252.0, t2_z),
                    (t2_x, 36.0, t2_z),
                    (t2_x + 210.0, 36.0, t2_z),
                    (t2_x + 210.0, 360.0, t2_z),
                    (t2_x + 210.0, 686.0, t2_z),
                ),
                closed=True,
                step_m=15.4,
                tram_fractions=(0.036, 0.145, 0.56, 0.82),  # 0.036 sits cleanly right in Belvedere Plaza (`Y≈624`) on continuous rails!
                station_fractions=(0.036, 0.132, 0.54),
                catenary_spacing_m=56.0,
                palette="arden_civic_limestone",
                train_palette="arden_civic_slate_tower",
                ring=2,
                connects_hubs=("hub_d2_west_midtown",),
            ),
            # Line T3: East Foundry & Starport Wharf Continuous Embedded Street-Tram Corridor (420 m unbroken!)
            ContinuousStreetTramLineSpec(
                line_id="T3_East_Foundry_Tram",
                name="t3_east_foundry_wharf",
                district="d4_east_estuary_starport_foundry",
                points=(
                    (1725.0, -118.0, 3.42),
                    (1840.0, -165.0, 3.42),
                    (1960.0, -214.0, 3.42),
                    (2095.0, -268.0, 3.42),
                ),
                closed=False,
                step_m=15.4,
                tram_fractions=(0.28, 0.68),
                station_fractions=(0.26, 0.72),
                catenary_spacing_m=54.0,
                palette="arden_industrial_gritty",
                train_palette="arden_civic_slate_tower",
                ring=2,
                connects_hubs=("hub_d4_east_foundry",),
            ),
            # Line T4: Far-West Cove Maritime Waterfront Continuous Embedded Street-Tram Corridor (320 m unbroken!)
            ContinuousStreetTramLineSpec(
                line_id="T4_West_Cove_Tram",
                name="t4_west_cove_promenade",
                district="d7_far_west_cove_maritime",
                points=(
                    (wc_p0[0], wc_p0[1], 3.42),
                    (wc_p1[0], wc_p1[1], 3.42),
                ),
                closed=False,
                step_m=15.4,
                tram_fractions=(0.40,),
                station_fractions=(0.32,),
                catenary_spacing_m=64.0,
                palette="arden_oldtown_maritime",
                train_palette="arden_civic_slate_tower",
                ring=3,
                connects_hubs=("hub_d7_west_cove",),
            ),
        ]
        self.transit_gen.build_continuous_street_tram_lines(self, continuous_tram_lines)

        # 4. Physical 100%-Connected L_-1 Below-Floor Subway / Metro Network (S1 Ring + S2 Cross-City Express!)
        #    Real continuous `-9.5 m` subterranean tunnels, lit station concourses, street-level entrance
        #    portals with descending shafts, and L_-1 <-> L_0 <-> L_1 vertical transfer cores at major hubs!
        sub_stations = [
            SubwayStationSpec(
                station_id="sub_st_capitol", name="Capitol Grand Central Metro",
                district="d1_crescent_capitol", x=dt_hub_x, y=dt_hub_y, yaw_deg=CAPITOL_YAW,
                z_override=3.2, portal_offset_local=(0.0, 14.0), has_vertical_transfer_core=True,
                transfer_offset_local=(-16.0, 0.0), hub_id="hub_d1_downtown", ring=1,
            ),
            SubwayStationSpec(
                station_id="sub_st_waterfront", name="Bayfront Promenade Metro",
                district="d1_crescent_capitol", x=-210.0, y=315.0, yaw_deg=CAPITOL_YAW,
                z_override=3.2, portal_offset_local=(0.0, 12.0), has_vertical_transfer_core=False,
                hub_id="hub_d1_downtown", ring=1,
            ),
            SubwayStationSpec(
                station_id="sub_st_north_capitol", name="Capitol Heights Metro",
                district="d1_crescent_capitol", x=560.0, y=680.0, yaw_deg=-8.0,
                portal_offset_local=(0.0, -12.0), has_vertical_transfer_core=True,
                transfer_offset_local=(16.0, 0.0), hub_id="hub_d1_downtown", ring=2,
            ),
            SubwayStationSpec(
                station_id="sub_st_west_midtown", name="West Harbor Midtown Metro",
                district="d2_west_harbor_ridge", x=-1410.0, y=500.0, yaw_deg=-19.0,
                portal_offset_local=(0.0, -14.0), has_vertical_transfer_core=True,
                transfer_offset_local=(-16.0, 0.0), hub_id="hub_d2_west_midtown", ring=2,
            ),
            SubwayStationSpec(
                station_id="sub_st_east_foundry", name="East Starport & Foundry Metro",
                district="d4_east_estuary_starport_foundry", x=1825.0, y=-102.0, yaw_deg=-22.0,
                z_override=3.2, portal_offset_local=(0.0, 14.0), has_vertical_transfer_core=True,
                transfer_offset_local=(16.0, 0.0), hub_id="hub_d4_east_foundry", ring=2,
            ),
            SubwayStationSpec(
                station_id="sub_st_foundry_south", name="Foundry Drydock Metro",
                district="d4_east_estuary_starport_foundry", x=1985.0, y=-245.0, yaw_deg=-22.0,
                portal_offset_local=(0.0, 12.0), has_vertical_transfer_core=False,
                hub_id="hub_d4_east_foundry", ring=2,
            ),
            SubwayStationSpec(
                station_id="sub_st_river_valley", name="Upper River Valley Metro",
                district="d5_upper_river_valley_town", x=1695.0, y=2065.0, yaw_deg=+28.0,
                portal_offset_local=(0.0, -14.0), has_vertical_transfer_core=True,
                transfer_offset_local=(16.0, 0.0), hub_id="hub_d5_river_valley", ring=3,
            ),
            SubwayStationSpec(
                station_id="sub_st_west_ridge", name="High Western Ridge Metro",
                district="d6_west_ridge_research_suburb", x=-2665.0, y=1265.0, yaw_deg=-16.0,
                portal_offset_local=(0.0, -14.0), has_vertical_transfer_core=True,
                transfer_offset_local=(16.0, 0.0), hub_id="hub_d6_west_ridge", ring=3,
            ),
            SubwayStationSpec(
                station_id="sub_st_west_cove", name="Far-West Cove Maritime Metro",
                district="d7_far_west_cove_maritime", x=-3880.0, y=-150.0, yaw_deg=+34.0,
                portal_offset_local=(0.0, 12.0), has_vertical_transfer_core=False,
                hub_id="hub_d7_west_cove", ring=3,
            ),
            SubwayStationSpec(
                station_id="sub_st_refinery", name="Far-East Refinery Peninsula Metro",
                district="d8_far_east_refinery_peninsula", x=3505.0, y=-575.0, yaw_deg=-24.0,
                z_override=3.2, portal_offset_local=(0.0, 12.0), has_vertical_transfer_core=False,
                hub_id="hub_d8_refinery", ring=3,
            ),
        ]
        sub_lines = [
            SubwayLineSpec(
                line_id="S1_Metro_Ring",
                name="Port Meridian Subterranean Ring Line",
                station_ids=(
                    "sub_st_capitol",
                    "sub_st_east_foundry",
                    "sub_st_river_valley",
                    "sub_st_north_capitol",
                    "sub_st_west_midtown",
                    "sub_st_waterfront",
                ),
                closed=True,
                depth_m=9.5,
                step_m=30.8,
            ),
            SubwayLineSpec(
                line_id="S2_Cross_City_Express",
                name="Trans-Meridian Subterranean Express",
                station_ids=(
                    "sub_st_west_cove",
                    "sub_st_west_ridge",
                    "sub_st_west_midtown",
                    "sub_st_waterfront",
                    "sub_st_capitol",
                    "sub_st_east_foundry",
                    "sub_st_foundry_south",
                    "sub_st_refinery",
                ),
                closed=False,
                depth_m=9.5,
                step_m=30.8,
            ),
        ]
        self.transit_gen.build_underground_subway_network(
            self, sub_stations, sub_lines, terrace_z_fn=meridian_terrace_z,
        )

        # Logical Causeway Shuttle Connections (completes 100% 8/8 district ring incl. Citadel island!)
        self.transit_gen.add_logical_transfer_edge("hub_d2_west_midtown", "hub_d3_citadel", "T1_Downtown_Promenade_Tram")
        self.transit_gen.add_logical_transfer_edge("hub_d7_west_cove", "hub_d3_citadel", "T3_West_Cove_Tram")

        # Reserve crystal-clear open paved forecourts directly in front of West Midtown Transfer Hub & Underground Metro Pavilion!
        # (`hub_d2_west_midtown` at (-1410, 500, -19 deg) & `metro_hub_d2_west_midtown` at (-1368.4, 485.7, -19 deg))
        # IMPORTANT: Never place a 48 m plinth within 26 m of the Underground Metro pavilion so its `-6 m` escalator pit stays 100% OPEN!
        w_hz = meridian_terrace_z(-1410.0, 500.0)
        fx0, fy0 = local_to_world(0.0, -28.0, (-1410.0, 500.0), -19.0)
        self.place("urb_city_block_plinth_48m", fx0, fy0, w_hz, yaw=-19.0, palette="arden_urban_street", ring=2, district="d2_west_harbor_ridge")
        self.place("gw_plaza_courtyard_tile_16m", fx0, fy0, w_hz + 0.22, yaw=-19.0, palette="arden_urban_street", ring=2, district="d2_west_harbor_ridge")
        self.occ.add(fx0, fy0, 26.0)
        fx1, fy1 = local_to_world(+42.0, -22.5, (-1410.0, 500.0), -19.0)
        self.place("gw_concrete_terrace_pad_24m", fx1, fy1, w_hz - 0.35, yaw=-19.0, scale=0.62, palette="arden_urban_street", ring=2, district="d2_west_harbor_ridge")
        self.place("gw_plaza_courtyard_tile_16m", fx1, fy1, w_hz + 0.22, yaw=-19.0, scale=0.88, palette="arden_urban_street", ring=2, district="d2_west_harbor_ridge")
        self.occ.add(fx1, fy1, 20.0)
        # Dress the West Midtown Transfer Hub forecourt with clean `mkst_` wayfinding & streetlamps (center view clear!)
        for pid_f, flx, fly, fry in (
            ("mkst_tall_civic_streetlamp_7m", -16.0, -24.0, 0.0),
            ("mkst_tall_civic_streetlamp_7m", +16.0, -24.0, 0.0),
            ("mkst_tree_grate_planter_bed_4m", -18.0, -19.0, 20.0),
            ("mkst_tree_grate_planter_bed_4m", +18.0, -19.0, -20.0),
            ("mkst_low_path_bollard_cluster_4m", 0.0, -28.0, 0.0),
        ):
            fx, fy = local_to_world(flx, fly, (-1410.0, 500.0), -19.0)
            self.place(pid_f, fx, fy, w_hz + 0.22, yaw=(-19.0 + fry) % 360.0, palette="arden_civic_limestone", ring=2, district="d2_west_harbor_ridge")

    # -----------------------------------------------------------------------
    # PHASE C3: MULTI-LEVEL 3D VERTICALITY & CURATED EXPLORATION CORRIDORS (`city_gen.VerticalLayersGenerator`!)
    #   Builds themed district alleys across 6 districts, 3-tier sunken plaza, cascading West Ridge
    #   hillside stair-street, Galleria escalator cascade, Maglev viaduct underpass café plaza,
    #   Bayfront walkable rooftop sky-garden, Estuary Bridge abutment plaza, Grand Bazaar plaza &
    #   Civic Data Archive + Security Precinct civic square BEFORE generic core fill so ZERO overlaps occur!
    # -----------------------------------------------------------------------
    def build_vertical_layers_and_exploration_anchors(self) -> None:
        if self.profile.tier != "capital":
            return

        # 1. Upgrade East Foundry Back-Alley (Shot 1) with an overhead industrial pedestrian skybridge!
        ef_sx, ef_sy = local_to_world(+5.0, 0.0, EAST_FOUNDRY_ALLEY_ORIGIN, EAST_FOUNDRY_ALLEY_YAW)
        self.vertical_gen.build_elevated_skybridge(
            self,
            SkybridgeSpanSpec(
                span_id="east_foundry_alley_overbridge",
                cx=ef_sx, cy=ef_sy, base_z=3.42,
                yaw_deg=(EAST_FOUNDRY_ALLEY_YAW + 90.0) % 360.0,
                district="d4_east_estuary_starport_foundry", deck_offset_z=8.0,
                scale=1.02, palette="arden_industrial_gritty", ring=2,
                add_support_pylons=False,
            ),
        )
        self.showcase_anchors["alley_east_foundry"] = {
            "origin": list(EAST_FOUNDRY_ALLEY_ORIGIN),
            "yaw_deg": EAST_FOUNDRY_ALLEY_YAW,
            "surf_z": 3.42,
        }

        # 2. Five Additional Distinct Procedural District Back-Alleys Across 5 More Districts (Shots 2–6!)
        #    Shot 2: West Midtown commercial back-alley cut-through (`d2_west_harbor_ridge`)
        wm_z = meridian_terrace_z(-1360.0, 310.0)
        self.showcase_anchors["alley_west_midtown"] = self.vertical_gen.build_themed_district_alley(
            self, self.enterable_placer, (-1360.0, 310.0), -19.0, wm_z,
            alley_id="alley_west_midtown_commercial", alley_style="midtown_commercial",
            district="d2_west_harbor_ridge", palette="arden_civic_limestone",
            plinth_palette="arden_urban_street", ring=2, include_overhead_skybridge=True,
        )

        #    Shot 3: Downtown Embassy travertine courtyard passage (`d1_crescent_capitol`)
        emb_orig = capitol_local_to_world(-178.0, +168.0)
        self.showcase_anchors["alley_downtown_embassy"] = self.vertical_gen.build_themed_district_alley(
            self, self.enterable_placer, emb_orig, CAPITOL_YAW, 3.2,
            alley_id="alley_downtown_embassy", alley_style="embassy_travertine",
            district="d1_crescent_capitol", palette="arden_civic_limestone",
            plinth_palette="arden_urban_street", ring=1, include_overhead_skybridge=True,
        )

        #    Shot 4: Far-West Cove maritime wharf back-alley (`d7_far_west_cove_maritime`)
        self.showcase_anchors["alley_west_cove"] = self.vertical_gen.build_themed_district_alley(
            self, self.enterable_placer, (-4065.0, -215.0), +34.0, 3.2,
            alley_id="alley_west_cove_maritime", alley_style="cove_maritime",
            district="d7_far_west_cove_maritime", palette="arden_oldtown_maritime",
            plinth_palette="arden_oldtown_maritime", ring=3, include_overhead_skybridge=False,
        )

        #    Shot 5: Upper River-Valley market back-lane (`d5_upper_river_valley_town`)
        rv_z = meridian_terrace_z(1640.0, 2260.0)
        self.showcase_anchors["alley_river_valley"] = self.vertical_gen.build_themed_district_alley(
            self, self.enterable_placer, (1640.0, 2260.0), +28.0, rv_z,
            alley_id="alley_river_valley_market", alley_style="valley_market",
            district="d5_upper_river_valley_town", palette="arden_civic_limestone",
            plinth_palette="arden_urban_street", ring=3, include_overhead_skybridge=True,
        )

        #    Shot 6: Far-East Refinery pipe-gantry industrial service alley (`d8_far_east_refinery_peninsula`)
        self.showcase_anchors["alley_east_refinery"] = self.vertical_gen.build_themed_district_alley(
            self, self.enterable_placer, (3620.0, -475.0), -24.0, 3.2,
            alley_id="alley_east_refinery_gantry", alley_style="refinery_pipe_gantry",
            district="d8_far_east_refinery_peninsula", palette="arden_industrial_gritty",
            plinth_palette="arden_industrial_gritty", ring=3, include_overhead_skybridge=True,
        )

        # 3. Shot 8 — 3-Tier Sunken Downtown Courtyard Plaza (Ground Court -> Mezzanine Arcade -> Twin Overhead Skybridges!)
        sunk_orig = capitol_local_to_world(+388.0, +168.0)
        self.showcase_anchors["sunken_3tier_plaza"] = self.vertical_gen.build_sunken_multi_tier_plaza(
            self, self.enterable_placer, sunk_orig, CAPITOL_YAW, 3.2,
            district="d1_crescent_capitol", theme="concord_pristine",
            palette="arden_civic_limestone", plinth_palette="arden_urban_street",
            ring=1, plaza_id="downtown_sunken_3tier_plaza",
        )
        # Plus a 2nd multi-tier sunken civic plaza in West Midtown (`d2_west_harbor_ridge`) for genuine city-wide verticality!
        wm_sunk_z = meridian_terrace_z(-1590.0, 560.0)
        self.vertical_gen.build_sunken_multi_tier_plaza(
            self, self.enterable_placer, (-1590.0, 560.0), -19.0, wm_sunk_z,
            district="d2_west_harbor_ridge", theme="midtown_civic",
            palette="arden_civic_limestone", plinth_palette="arden_urban_street",
            ring=2, plaza_id="west_midtown_sunken_plaza",
        )

        # 4. Shot 9 — Cascading Multi-Tier Hillside Staircase Street climbing real West Harbor-Ridge slope (`d2_west_harbor_ridge`)!
        #    Natural terrain climbs cleanly 16 -> 28 m north from (-1245, 245) along yaw=+10 deg (+Y uphill!)
        self.showcase_anchors["west_ridge_stair_street"] = self.vertical_gen.build_hillside_stair_street(
            self, self.enterable_placer, (-1245.0, 245.0), +10.0, 15.2,
            district="d2_west_harbor_ridge", theme="midtown_civic",
            palette="arden_civic_limestone", plinth_palette="arden_urban_street",
            ring=2, n_tiers=4, step_rise_m=4.0, tier_run_m=30.0,
            street_id="west_ridge_hillside_stair_street",
            natural_terrain_z_fn=meridian_natural_terrain_z,
        )

        # 5. Shot 10 — Covered Skybridge Arcade Galleria Escalator Cascade (`cdi3_skybridge_arcade_galleria_28m` w/ wide open sunlit forecourt!)
        gal_orig = capitol_local_to_world(+264.0, +168.0)
        for gpx in (-16.0, +16.0):
            for gpy in (-16.0, +8.0):
                wx, wy = local_to_world(gpx, gpy, gal_orig, CAPITOL_YAW)
                self.place("urb_city_block_plinth_48m", wx, wy, 3.2, yaw=CAPITOL_YAW, palette="arden_urban_street", ring=1, district="d1_crescent_capitol")
                self.occ.add(wx, wy, 22.0)
        for gcx in (-16.0, 0.0, +16.0):
            wx, wy = local_to_world(gcx, -16.0, gal_orig, CAPITOL_YAW)
            self.place("gw_plaza_courtyard_tile_16m", wx, wy, 3.42, yaw=CAPITOL_YAW, palette="arden_urban_street", ring=1, district="d1_crescent_capitol")
        self.place(
            "cdi3_skybridge_arcade_galleria_28m",
            gal_orig[0], gal_orig[1], 3.42, yaw=CAPITOL_YAW, scale=1.0,
            palette="arden_civic_limestone", ring=1, district="d1_crescent_capitol",
            is_building=True, building_weight=3, band="band1_core",
        )
        # Connect BOTH elevated Z=+8.5m portals of the Galleria directly into solid flanking tall buildings (ZERO bridges to nowhere!)
        for sgn, s_lbl in ((-1.0, "west"), (+1.0, "east")):
            rbx, rby = local_to_world(sgn * 44.0, -0.4, gal_orig, CAPITOL_YAW)
            self.place(
                "cdi2_artdeco_residential_crescent_32m",
                rbx, rby, 3.42, yaw=(CAPITOL_YAW + (90.0 if sgn < 0 else -90.0)) % 360.0, scale=0.92,
                palette="arden_civic_limestone", ring=1, district="d1_crescent_capitol",
                is_building=True, building_weight=3, band="band1_core",
            )
            self.occ.add(rbx, rby, 18.0)
            skx, sky = local_to_world(sgn * 25.5, -0.4, gal_orig, CAPITOL_YAW)
            self.vertical_gen.build_elevated_skybridge(
                self,
                SkybridgeSpanSpec(
                    span_id=f"downtown_galleria_{s_lbl}",
                    cx=skx, cy=sky, base_z=3.42, yaw_deg=CAPITOL_YAW,
                    district="d1_crescent_capitol", deck_offset_z=8.5,
                    scale=1.08, palette="arden_civic_slate_tower", ring=1,
                    add_support_pylons=False,
                ),
            )
        # Add clean `mkst_` wayfinding & tree grates framing the open Galleria forecourt (center aisle 100% open!)
        for pid_g, glx, gly, gry in (
            ("mkst_tree_grate_planter_bed_4m", -11.5, -15.0, 20.0),
            ("mkst_tree_grate_planter_bed_4m", +11.5, -15.0, -20.0),
            ("mkst_tall_civic_streetlamp_7m", -12.5, -20.5, 0.0),
            ("mkst_tall_civic_streetlamp_7m", +12.5, -20.5, 0.0),
            ("mkst_recessed_trench_drain_grate_4m", 0.0, -14.0, 0.0),
        ):
            px, py = local_to_world(glx, gly, gal_orig, CAPITOL_YAW)
            dz_g = -0.19 if "drain" in pid_g else 0.0
            self.place(pid_g, px, py, 3.42 + dz_g, yaw=(CAPITOL_YAW + gry) % 360.0, palette="arden_civic_limestone", ring=1, district="d1_crescent_capitol")
        self.vertical_gen.record_vertical_link(
            kind="galleria_escalator_cascade",
            name="downtown_galleria_vertical_atrium",
            district="d1_crescent_capitol",
            from_pt=[round(gal_orig[0], 2), round(gal_orig[1] - 6.0, 2), 3.42],
            to_pt=[round(gal_orig[0], 2), round(gal_orig[1], 2), 11.92],
            mode="galleria_escalator",
            extra_waypoints=[[round(gal_orig[0], 2), round(gal_orig[1] + 2.0, 2), 7.82]],
        )
        self.showcase_anchors["downtown_galleria"] = {"origin": list(gal_orig), "yaw_deg": CAPITOL_YAW, "surf_z": 3.42}

        # 6. Shot 11 — Sunlit Pedestrian Underpass & Café Plaza Directly Beneath Elevated Maglev Viaduct (`Bridge R1` East Land Span!)
        #    Centered squarely on existing Phase A Bridge R1 span `(1319.6, 199.9)` at heading `-18.5 deg` -> ZERO double viaducts!
        r1_yaw = math.degrees(math.atan2(178.0 - 425.0, 1385.0 - 595.0))  # -17.36 deg
        self.showcase_anchors["viaduct_underpass_plaza"] = self.vertical_gen.build_viaduct_underpass_plaza(
            self, self.enterable_placer, (1319.6, 199.9), -18.5, 3.2,
            district="d4_east_estuary_starport_foundry", theme="midtown_civic",
            palette="arden_civic_limestone", plinth_palette="arden_urban_street",
            ring=2, underpass_id="estuary_maglev_underpass_plaza",
            spawn_overhead_viaduct=False, spawn_overhead_maglev=False,
        )
        # Plus a 2nd Maglev Viaduct Underpass Café Plaza on the West Bank near Downtown `(635.0, 412.0)`!
        self.vertical_gen.build_viaduct_underpass_plaza(
            self, self.enterable_placer, (635.0, 412.0), r1_yaw, 3.2,
            district="d1_crescent_capitol", theme="concord_pristine",
            palette="arden_civic_limestone", plinth_palette="arden_urban_street",
            ring=2, underpass_id="downtown_east_maglev_underpass",
            spawn_overhead_viaduct=False, spawn_overhead_maglev=False,
        )

        # 7. Shot 12 — Walkable Rooftop Terrace Sky-Garden Overlooking Crescent Bay, Capitol Dome & 540 m Concord Spire!
        #    Cleanly seated on the Crescent Bayfront gap between Cantina (136,-48) & Cafe (220,-50) -> local (+178.0, -54.0)!
        rg_x, rg_y = capitol_local_to_world(+178.0, -54.0)
        self.showcase_anchors["bayfront_rooftop_sky_garden"] = self.vertical_gen.build_rooftop_sky_garden(
            self,
            RooftopGardenSpec(
                garden_id="bayfront_rooftop_sky_garden",
                cx=rg_x, cy=rg_y, roof_z=16.4, yaw_deg=CAPITOL_YAW,
                district="d1_crescent_capitol", palette="arden_civic_limestone",
                plinth_palette="arden_urban_street", ring=1,
                span_x=20.0, span_y=18.0,
                include_pergola=True, include_solar_hvac=True,
                building_base_z=3.2,
            ),
        )

        # 8. Shot 17 — Arden River Estuary Transit Bridge Abutment & Paved Riverside Station Plaza (`(705.0, 390.0)`, West Bank of Bridge R1!)
        ab_orig = (702.0, 391.0)
        for plx, ply in ((0.0, -18.0), (0.0, +18.0), (-26.0, -16.0)):
            px, py = local_to_world(plx, ply, ab_orig, r1_yaw)
            self.place("urb_city_block_plinth_48m", px, py, 3.2, yaw=r1_yaw, palette="arden_urban_street", ring=2, district="d1_crescent_capitol")
            self.occ.add(px, py, 20.0)
        for qx in (-16.0, 0.0):
            for qy in (-20.0, +20.0):
                px, py = local_to_world(qx, qy, ab_orig, r1_yaw)
                self.place("gw_plaza_courtyard_tile_16m", px, py, 3.42, yaw=r1_yaw, palette="arden_urban_street", ring=2, district="d1_crescent_capitol")
        # Curved brass-glass waterfront balustrade lining the riverfront plaza rim looking east across the blue estuary!
        for bl_y in (-28.0, -20.0, -12.0, +12.0, +20.0, +28.0):
            bx, by = local_to_world(+18.0, bl_y, ab_orig, r1_yaw)
            self.place("mkhs_curved_brass_glass_balustrade_4m", bx, by, 3.42, yaw=(r1_yaw - 90.0) % 360.0, scale=1.0, palette="arden_civic_limestone", ring=2, district="d1_crescent_capitol")
        # Escalator + turbolift cascade rising right beside Bridge R1 abutment!
        es_x, es_y = local_to_world(-14.0, -18.0, ab_orig, r1_yaw)
        self.vertical_gen.build_escalator_and_turbolift_cascade(
            self, (es_x, es_y), 3.42, (r1_yaw + 180.0) % 360.0,
            district="d1_crescent_capitol", palette="arden_civic_limestone",
            plinth_palette="arden_urban_street", ring=2, total_rise_m=8.0,
            include_turbolift=True, cascade_id="estuary_abutment_station",
        )
        # Riverside transit plaza streetscape amenities (`mkst_*` + `mktr_*` — keep SW->NE bridge sightline clean!)
        for pid_a, alx, aly, ary in (
            ("mktr_tram_boarding_canopy_shelter_10m",  +6.0, -22.0,  0.0),
            ("mktr_ticket_holo_kiosk_2m",              -5.5, -26.5, 45.0),
            ("mkst_solar_shade_pergola_6m",            +6.0, +22.0, 180.0),
            ("mkst_cafe_bistro_patio_set_3m",          +6.0, +19.5, 180.0),
            ("mkst_tall_civic_streetlamp_7m",         +14.0, -14.0,  0.0),
            ("mkst_tall_civic_streetlamp_7m",         +14.0, +14.0,  0.0),
            ("mkst_tree_grate_planter_bed_4m",        +12.0, -27.5, 20.0),
            ("mkst_neighborhood_holo_map_kiosk_3m",   +12.0, -10.5, -90.0),
            ("mkst_recessed_trench_drain_grate_4m",    +4.0, -16.0,  0.0),
        ):
            px, py = local_to_world(alx, aly, ab_orig, r1_yaw)
            dz_a = -0.19 if "drain" in pid_a else 0.0
            self.place(pid_a, px, py, 3.42 + dz_a, yaw=(r1_yaw + ary) % 360.0, palette="arden_civic_limestone", ring=2, district="d1_crescent_capitol")
        self.showcase_anchors["estuary_bridge_abutment"] = {"origin": list(ab_orig), "yaw_deg": r1_yaw, "surf_z": 3.42}

        # 9. Shot 21 — Open Glowing Covered Market Bazaar Walk-Up Plaza (`GRAND BAZAAR` sign remapped cleanly!)
        #    OBB-verified 100% open sunlit Downtown plaza (`cap_local=(-156, +68)`, ZERO tower/boulevard/storefront conflicts!)
        bz_orig = capitol_local_to_world(-156.0, +68.0)
        for bpx in (-16.0, +16.0):
            for bpy_l in (-14.0, +12.0):
                px, py = local_to_world(bpx, bpy_l, bz_orig, CAPITOL_YAW)
                self.place("urb_city_block_plinth_48m", px, py, 3.2, yaw=CAPITOL_YAW, palette="arden_urban_street", ring=1, district="d1_crescent_capitol")
                self.occ.add(px, py, 24.0)
        for qx in (-16.0, 0.0, +16.0):
            for qy in (-16.0, 0.0):
                px, py = local_to_world(qx, qy, bz_orig, CAPITOL_YAW)
                self.place("gw_plaza_courtyard_tile_16m", px, py, 3.42, yaw=CAPITOL_YAW, palette="arden_urban_street", ring=1, district="d1_crescent_capitol")
        bm_x, bm_y = local_to_world(0.0, +10.0, bz_orig, CAPITOL_YAW)
        self.enterable_placer.place_variant(
            self, bm_x, bm_y, 3.42, CAPITOL_YAW,
            district="d1_crescent_capitol", theme="midtown_civic",
            archetype_ids=["cdi2_interior_covered_market_bazaar_24m"],
            ring=1, band="band1_core",
            key_override="meridian_grand_bazaar_hero",
            add_portal_npc=True, add_interior_light=True,
            reserve_occ_radius=16.0,
            note_override="Walkable Meridian Grand Covered Market Bazaar",
        )
        # Flanking street-food cart, amphitheater bench, solar pergola, cafe patio & flush drains right in front!
        for pid_b, blx, bly, bry, bsc in (
            ("mkst_street_food_synth_cart_3m",      -7.8,  -5.5,  30.0, 1.00),
            ("mkst_terraced_amphitheater_bench_6m", +8.5,  -6.5, -35.0, 0.98),
            ("mkst_solar_shade_pergola_6m",        -11.5, -13.5,  15.0, 0.96),
            ("mkst_cafe_bistro_patio_set_3m",      -10.5, -11.2,  15.0, 0.96),
            ("mkst_tree_grate_planter_bed_4m",     +12.0,  -1.5, -20.0, 0.96),
            ("mkst_tree_grate_planter_bed_4m",     -12.5,  -1.5,  20.0, 0.96),
            ("mkst_tall_civic_streetlamp_7m",      -10.5,  -7.5,   0.0, 0.98),
            ("mkst_tall_civic_streetlamp_7m",      +11.5, -11.5,   0.0, 0.98),
            ("mkst_neighborhood_holo_map_kiosk_3m", +9.5, -14.5, -45.0, 0.96),
            ("mkst_civic_water_fountain_dispenser_2m", -4.5, -14.0, 0.0, 0.98),
            ("mkst_recessed_trench_drain_grate_4m",  0.0,  -7.5,   0.0, 1.00),
        ):
            px, py = local_to_world(blx, bly, bz_orig, CAPITOL_YAW)
            dz_b = -0.19 if "drain" in pid_b else 0.0
            self.place(pid_b, px, py, 3.42 + dz_b, yaw=(CAPITOL_YAW + bry) % 360.0, scale=bsc, palette="arden_civic_limestone", ring=1, district="d1_crescent_capitol")
        self.showcase_anchors["grand_bazaar_plaza"] = {"origin": list(bz_orig), "yaw_deg": CAPITOL_YAW, "surf_z": 3.42}

        # 10. Shot 22 — Open Civic Data Archive & Concord Security Precinct Civic Square (Upper Capitol Terrace `Z = 11.2 m`!)
        #     OBB-verified 100% sunlit open civic plaza (`cap_local=(+120, +412)`, 68.9 m clear of ALL mega-ziggurat podiums!)
        cs_orig = capitol_local_to_world(+120.0, +412.0)
        for cpx in (-18.0, +18.0):
            for cpy in (-14.0, +14.0):
                px, py = local_to_world(cpx, cpy, cs_orig, CAPITOL_YAW)
                self.place("urb_city_block_plinth_48m", px, py, 11.2, yaw=CAPITOL_YAW, palette="arden_urban_street", ring=1, district="d1_crescent_capitol")
                self.occ.add(px, py, 24.0)
        for qx in (-16.0, 0.0, +16.0):
            for qy in (-16.0, 0.0):
                px, py = local_to_world(qx, qy, cs_orig, CAPITOL_YAW)
                self.place("gw_plaza_courtyard_tile_16m", px, py, 11.42, yaw=CAPITOL_YAW, palette="arden_urban_street", ring=1, district="d1_crescent_capitol")
        # Both open hero civic interiors side-by-side facing SOUTH onto the sunlit Civic Square!
        ar_x, ar_y = local_to_world(-13.5, +13.5, cs_orig, CAPITOL_YAW)
        self.enterable_placer.place_variant(
            self, ar_x, ar_y, 11.42, CAPITOL_YAW,
            district="d1_crescent_capitol", theme="concord_pristine",
            archetype_ids=["cdi3_interior_civic_data_archive_library_22m"],
            ring=1, band="band1_core",
            key_override="meridian_civic_square_archive",
            add_portal_npc=True, add_interior_light=True, reserve_occ_radius=14.0,
        )
        pr_x, pr_y = local_to_world(+13.5, +13.5, cs_orig, CAPITOL_YAW)
        self.enterable_placer.place_variant(
            self, pr_x, pr_y, 11.42, CAPITOL_YAW,
            district="d1_crescent_capitol", theme="concord_pristine",
            archetype_ids=["cdi3_interior_concord_security_precinct_20m"],
            ring=1, band="band1_core",
            key_override="meridian_civic_square_precinct",
            add_portal_npc=True, add_interior_light=True, reserve_occ_radius=14.0,
        )
        # Dress the Civic Square with kinetic brass wind sculpture, comm booths, holo map kiosk, lockers, solar pergolas & trees!
        self.alley_gen.dress_civic_plaza(
            self, cs_orig[0], cs_orig[1] - 9.0, 11.42, CAPITOL_YAW,
            district="d1_crescent_capitol", palette="arden_civic_limestone",
            ring=1, span_x=34.0, span_y=18.0,
            include_wind_sculpture=True, include_wayfinding_arch=True,
        )
        self.showcase_anchors["civic_archive_precinct_square"] = {"origin": list(cs_orig), "yaw_deg": CAPITOL_YAW, "surf_z": 11.42}

        # 11. Shot 20 — Outer Riverbank Neighborhood Patch #2 Showcase Terrace (`p_riv_e3_mid_bridge` West Riverbank Rim!)
        #     Stepped riverside terrace with grand stairs + illuminated `mkst_` stair railings, open Medbay Clinic,
        #     Hillside Terrace Townhomes & sunlit `mkst_` riverside plaza overlooking the winding blue Arden River Estuary!
        rb_orig = (1796.0, 1515.0)  # West riverside rim of `p_riv_e3_mid_bridge` (rsd ≈ +66 m, 73 m clear of Bridge R4 viaduct!)
        rb_yaw = +118.0  # Local +Y points WNW straight toward the blue Arden River Estuary & Bridge R4!
        rb_z_hi = round(max(20.0, math.ceil((meridian_natural_terrain_z(rb_orig[0], rb_orig[1]) + 0.5) / 4.0) * 4.0), 2)
        rb_z_lo = rb_z_hi - 4.0
        # Use stepped `gw_concrete_terrace_pad_24m` (@ scale=0.64 -> ±9.1m Y) so lower & upper pads NEVER overlap across the stair gap!
        for rlx, rly, rtz in ((0.0, 0.0, rb_z_hi), (0.0, +32.0, rb_z_lo)):
            for plx in (-16.0, 0.0, +16.0):
                px, py = local_to_world(rlx + plx, rly, rb_orig, rb_yaw)
                self.place("gw_concrete_terrace_pad_24m", px, py, rtz - 0.58, yaw=rb_yaw, scale=0.64, palette="arden_urban_street", ring=3, district="d5_upper_river_valley_town")
                self.place("gw_concrete_terrace_pad_24m", px, py, rtz - 5.20, yaw=rb_yaw, scale=0.64, palette="arden_urban_street", ring=3, district="d5_upper_river_valley_town")
                self.occ.add(px, py, 20.0)
            for qx in (-15.0, 0.0, +15.0):
                qpx, qpy = local_to_world(rlx + qx, rly, rb_orig, rb_yaw)
                self.place("gw_plaza_courtyard_tile_16m", qpx, qpy, rtz + 0.28, yaw=rb_yaw, scale=0.88, palette="arden_urban_street", ring=3, district="d5_upper_river_valley_town")
        # Open Enterable Medbay Clinic on left flank & Hillside Terrace Townhomes on right flank!
        md_x, md_y = local_to_world(-17.5, +2.0, rb_orig, rb_yaw)
        self.enterable_placer.place_variant(
            self, md_x, md_y, rb_z_hi + 0.28, (rb_yaw + 90.0) % 360.0,
            district="d5_upper_river_valley_town", theme="neighborhood_cozy",
            archetype_ids=["cdi_interior_medbay_clinic_16m"],
            ring=3, band="patch_tier1_terrace", patch_id="p_riv_e3_mid_bridge",
            add_portal_npc=True, add_interior_light=True, reserve_occ_radius=12.0,
        )
        ht_x, ht_y = local_to_world(+19.5, +4.0, rb_orig, rb_yaw)
        self.place(
            "cdi3_hillside_terrace_townhomes_24m", ht_x, ht_y, rb_z_hi + 0.28,
            yaw=(rb_yaw - 90.0) % 360.0, scale=0.96, palette="arden_civic_limestone",
            ring=3, district="d5_upper_river_valley_town", is_building=True, building_weight=3, band="patch_tier1_terrace",
        )
        # Monumental Riverside Grand Stairs + Illuminated `mkst_` Stair Flights descending from `rb_z_hi` -> `rb_z_lo` toward river!
        # Climbs from +Y (lo) SOUTH (-Y, hi) -> yaw = rb_yaw - 90° for gw_stairs, rb_yaw + 180° for mkst_flight!
        gs_x, gs_y = local_to_world(0.0, +16.0, rb_orig, rb_yaw)
        self.place("gw_concrete_grand_stairs_8m", gs_x, gs_y, rb_z_lo + 0.24, yaw=(rb_yaw - 90.0) % 360.0, palette="arden_urban_street", ring=3, district="d5_upper_river_valley_town")
        for sgn in (-1.0, +1.0):
            mlx, mly = local_to_world(sgn * 11.4, +16.0, rb_orig, rb_yaw)
            self.place("gw_concrete_terrace_pad_12m", mlx, mly, rb_z_lo + 1.42, yaw=rb_yaw, scale=0.82, palette="arden_urban_street", ring=3, district="d5_upper_river_valley_town")
            s1x, s1y = local_to_world(sgn * 7.8, +20.2, rb_orig, rb_yaw)
            self.place("mkst_hillside_stair_railing_flight_4m", s1x, s1y, rb_z_lo + 0.28, yaw=(rb_yaw + 180.0) % 360.0, scale=1.25, palette="arden_civic_limestone", ring=3, district="d5_upper_river_valley_town")
            s2x, s2y = local_to_world(sgn * 7.8, +14.2, rb_orig, rb_yaw)
            self.place("mkst_hillside_stair_railing_flight_4m", s2x, s2y, rb_z_lo + 2.28, yaw=(rb_yaw + 180.0) % 360.0, scale=1.25, palette="arden_civic_limestone", ring=3, district="d5_upper_river_valley_town")
        # Glass-brass riverfront overlook balustrades + `mkst_*` local plaza dressing!
        for bx_r in (-12.0, -4.0, +4.0, +12.0):
            px, py = local_to_world(bx_r, +44.0, rb_orig, rb_yaw)
            self.place("mkhs_curved_brass_glass_balustrade_4m", px, py, rb_z_lo + 0.28, yaw=(rb_yaw + 180.0) % 360.0, palette="arden_civic_limestone", ring=3, district="d5_upper_river_valley_town")
        for pid_r, rlx, rly, rrz, rry in (
            ("mkst_solar_shade_pergola_6m",        -7.8, -5.0, rb_z_hi + 0.28,  90.0),
            ("mkst_cafe_bistro_patio_set_3m",      -6.6, -5.0, rb_z_hi + 0.28,  90.0),
            ("mkst_terraced_amphitheater_bench_6m", +8.2, -4.5, rb_z_hi + 0.28, -90.0),
            ("mkst_tree_grate_planter_bed_4m",     -8.0, +34.0, rb_z_lo + 0.28, 25.0),
            ("mkst_tree_grate_planter_bed_4m",     +8.0, +34.0, rb_z_lo + 0.28, -25.0),
            ("mkst_tall_civic_streetlamp_7m",      -8.5, +4.0, rb_z_hi + 0.28,  90.0),
            ("mkst_tall_civic_streetlamp_7m",      +8.5, +4.0, rb_z_hi + 0.28, -90.0),
            ("mkst_neighborhood_holo_map_kiosk_3m", +7.2, +7.5, rb_z_hi + 0.28, -120.0),
            ("mkst_recessed_trench_drain_grate_4m", 0.0, -2.0, rb_z_hi + 0.09, 90.0),
        ):
            px, py = local_to_world(rlx, rly, rb_orig, rb_yaw)
            self.place(pid_r, px, py, rrz, yaw=(rb_yaw + rry) % 360.0, palette="arden_civic_limestone", ring=3, district="d5_upper_river_valley_town")
        self.vertical_gen.record_vertical_link(
            kind="riverbank_terrace_stairs",
            name="p_riv_e3_riverbank_stair_terrace",
            district="d5_upper_river_valley_town",
            from_pt=[round(rb_orig[0], 2), round(rb_orig[1], 2), round(rb_z_hi + 0.28, 2)],
            to_pt=[round(local_to_world(0.0, +34.0, rb_orig, rb_yaw)[0], 2), round(local_to_world(0.0, +34.0, rb_orig, rb_yaw)[1], 2), round(rb_z_lo + 0.28, 2)],
            mode="hillside_stairs",
        )
        self.showcase_anchors["riverbank_patch_terrace"] = {
            "origin": list(rb_orig), "yaw_deg": rb_yaw,
            "hi_z": rb_z_hi + 0.28, "lo_z": rb_z_lo + 0.28,
        }

        # 12. Rear Maintenance & Utility Catwalk Routes + Open-Air Elevated Mezzanine Walkways
        #     (All 4 playable vertical layers live across Downtown, Midtown, Foundry & Refinery!)
        self.vertical_gen.build_maintenance_catwalk_route(
            self, (2060.0, -248.0), -22.0, 3.42,
            route_id="east_foundry_service_catwalk",
            district="d4_east_estuary_starport_foundry",
            palette="arden_industrial_gritty", ring=2, n_spans=3, catwalk_offset_z=4.2,
        )
        self.vertical_gen.build_maintenance_catwalk_route(
            self, (3695.0, -525.0), -24.0, 3.42,
            route_id="east_refinery_gantry_catwalk",
            district="d8_far_east_refinery_peninsula",
            palette="arden_industrial_gritty", ring=3, n_spans=3, catwalk_offset_z=4.4,
        )
        wm_cat_z = meridian_terrace_z(-1480.0, 290.0)
        if self.micro_field.pathway_profile(self.micro_field.sample(-1480.0, 290.0)).allow_steel_catwalk:
            self.vertical_gen.build_maintenance_catwalk_route(
                self, (-1480.0, 290.0), -19.0, wm_cat_z + 0.22,
                route_id="west_midtown_utility_catwalk",
                district="d2_west_harbor_ridge",
                palette="arden_industrial_gritty", ring=2, n_spans=2, catwalk_offset_z=4.2,
            )
        # Open-air elevated pedestrian mezzanine walkways above street level in Downtown & Midtown!
        dt_mz_x, dt_mz_y = capitol_local_to_world(+320.0, +104.0)
        self.vertical_gen.build_elevated_mezzanine_walkway(
            self, (dt_mz_x, dt_mz_y), CAPITOL_YAW, 3.42,
            walkway_id="downtown_upper_mezzanine_gallery",
            district="d1_crescent_capitol",
            palette="arden_civic_limestone", plinth_palette="arden_urban_street",
            ring=1, n_bays=3, deck_offset_z=4.4,
        )
        wm_mz_z = meridian_terrace_z(-1320.0, 440.0)
        self.vertical_gen.build_elevated_mezzanine_walkway(
            self, (-1320.0, 440.0), -19.0, wm_mz_z + 0.22,
            walkway_id="west_midtown_upper_mezzanine_walkway",
            district="d2_west_harbor_ridge",
            palette="arden_civic_limestone", plinth_palette="arden_urban_street",
            ring=2, n_bays=3, deck_offset_z=4.4,
        )

    # -----------------------------------------------------------------------
    # PHASE C4 (V9): SIX CURATED HIGH-BRANCHING "MAZE FORK & MULTI-LEVEL CHOICE"
    #                ARCHITECTURAL JUNCTIONS (100% Grounded, Zero Collisions!)
    # -----------------------------------------------------------------------
    def build_v9_maze_fork_hubs(self) -> None:
        """Constructs 6 distinct, collision-free, player-eye multi-level maze decision hubs
        embedded directly in Port Meridian V9's dense urban cores (reserved BEFORE Phase D
        generic block fill so ZERO skyscrapers or midrise slabs block any alley, stair,
        catwalk, skywalk Y-fork, or subterranean descent!)."""
        if self.profile.tier != "capital":
            return

        def _p(
            orig: tuple[float, float], yaw: float, lx: float, ly: float, z: float,
            pid: str, ryaw: float = 0.0, *,
            scale: float = 1.0, palette: str = "arden_civic_limestone",
            ring: int = 2, district: str = "d1_crescent_capitol",
            is_building: bool = False, building_weight: int = 1,
        ) -> tuple[float, float]:
            wx, wy = local_to_world(lx, ly, orig, yaw)
            self.place(
                pid, wx, wy, z, yaw=(yaw + ryaw) % 360.0, scale=scale,
                palette=palette, ring=ring, district=district,
                is_building=is_building, building_weight=building_weight, band="band1_core",
            )
            return (wx, wy)

        def _pt3(orig: tuple[float, float], yaw: float, lx: float, ly: float, z: float) -> list[float]:
            wx, wy = local_to_world(lx, ly, orig, yaw)
            return [round(wx, 2), round(wy, 2), round(z, 2)]

        def _add_walk_edge(
            name: str, layer: str, kind: str, district: str,
            orig: tuple[float, float], yaw: float,
            pts_local: list[tuple[float, float, float]],
            width_m: float = 3.4, covered: bool = False,
        ) -> None:
            self.walk_paths.append({
                "name": name,
                "closed": False,
                "layer": layer,
                "vertical_kind": kind,
                "width_m": width_m,
                "covered": covered,
                "district": district,
                "points": [_pt3(orig, yaw, lx, ly, lz) for lx, ly, lz in pts_local],
            })

        def _lay_solid_plinth_grid(orig: tuple[float, float], yaw: float, base_z: float, pal: str, ring: int, dist: str) -> None:
            # Non-overlapping 48m plinths seated 12cm below courtyard tiles so ZERO coplanar Cycles Z-fighting occurs!
            for px_l in (-25.2, +25.2):
                for py_l in (-25.2, +25.2):
                    wx, wy = _p(orig, yaw, px_l, py_l, base_z - 0.12, "urb_city_block_plinth_48m", 0.0, palette=pal, ring=ring, district=dist)
                    self.occ.add(wx, wy, 26.0)
            for qx in (-16.0, 0.0, +16.0):
                for qy in (-16.0, 0.0, +16.0):
                    _p(orig, yaw, qx, qy, base_z + 0.22, "gw_plaza_courtyard_tile_16m", 0.0, palette=pal, ring=ring, district=dist)
            self.occ.add(orig[0], orig[1], 42.0)
            self._v9_hub_centers.append(orig)

        # ===================================================================
        # HUB 1 (`mer_v95_2`): BALANCED EAST FOUNDRY ALLEY & OVERHEAD SKYBRIDGE CROSSROADS
        #   Clean ~70% architectural mass / ~30% open streets: sunlit foundry canyon,
        #   shaded lantern noodle alley left, discreet wall-hugging service stair right,
        #   and ONE graceful overhead glass skybridge with open sky above!
        # ===================================================================
        h1_o, h1_y, h1_bz, h1_d = (1960.0, -40.0), -22.0, 3.2, "d4_east_estuary_starport_foundry"
        h1_z = h1_bz + 0.22
        _lay_solid_plinth_grid(h1_o, h1_y, h1_bz, "arden_industrial_gritty", 2, h1_d)
        # Four solid framing industrial/bazaar facades defining a breathable 9.5 m alley canyon!
        _p(h1_o, h1_y, -16.5, -14.5, h1_z, "cdi3_underworld_noodle_alley_block_24m", +90.0, scale=0.88, palette="arden_industrial_gritty", ring=2, district=h1_d, is_building=True, building_weight=2)
        _p(h1_o, h1_y, -17.5, +15.5, h1_z, "cdi2_modular_container_flats_32m", -90.0, scale=0.78, palette="arden_industrial_gritty", ring=2, district=h1_d, is_building=True, building_weight=3)
        _p(h1_o, h1_y, +17.5, -14.5, h1_z, "cdi2_modular_container_flats_32m", +90.0, scale=0.78, palette="arden_industrial_gritty", ring=2, district=h1_d, is_building=True, building_weight=3)
        _p(h1_o, h1_y, +17.0, +16.0, h1_z, "cdi3_underworld_noodle_alley_block_24m", -90.0, scale=0.88, palette="arden_industrial_gritty", ring=2, district=h1_d, is_building=True, building_weight=2)
        # LEFT SIDE-ALLEY: Intimate dog-leg lantern-lit noodle alley splitting west (-X)
        for ax in (-9.5, -16.0):
            _p(h1_o, h1_y, ax, +0.4, h1_z + 3.3, "mkvm_alley_overhead_lantern_span_6m", +90.0, palette="arden_industrial_gritty", ring=2, district=h1_d)
        _p(h1_o, h1_y, -11.5, -2.5, h1_z, "mkvm_alley_folding_noodle_table_2m", 15.0, palette="arden_industrial_gritty", ring=2, district=h1_d)
        _p(h1_o, h1_y, -6.8, -5.0, h1_z + 3.2, "mku_vertical_neon_blade_sign_3m", +90.0, palette="arden_industrial_gritty", ring=2, district=h1_d)
        _p(h1_o, h1_y, -6.5, +5.8, h1_z, "mkvm_holo_alley_directory_wall_3m", 180.0, palette="arden_industrial_gritty", ring=2, district=h1_d)
        # RIGHT WALL-HUGGING SERVICE ACCESS: Discreet stair climbing neatly along right facade to rear +3.8 m catwalk!
        _p(h1_o, h1_y, +6.8, -3.5, h1_z, "mkvm_narrow_alley_stair_flight_4m", 0.0, palette="arden_industrial_gritty", ring=2, district=h1_d)
        _p(h1_o, h1_y, +6.8, +0.2, h1_z + 1.80, "mkvm_narrow_alley_stair_flight_4m", 0.0, palette="arden_industrial_gritty", ring=2, district=h1_d)
        for cy in (+5.6, +11.6):
            _p(h1_o, h1_y, +7.6, cy, h1_z + 2.84, "mkvm_open_mezzanine_catwalk_6m", -90.0, palette="arden_industrial_gritty", ring=2, district=h1_d)
        _p(h1_o, h1_y, +7.6, +5.6, h1_z, "mktr_magrail_power_collector_pylon_6m", 0.0, scale=0.60, palette="arden_industrial_gritty", ring=2, district=h1_d)
        _p(h1_o, h1_y, +8.4, +7.5, h1_z + 3.85, "mkvm_armored_service_door_intercom_3m", -90.0, palette="arden_industrial_gritty", ring=2, district=h1_d)
        # OVERHEAD (+7.2 m, separated cleanly back at Y=+11.5 m): ONE graceful enclosed glass skybridge with open sky above!
        for sx in (-8.0, 0.0, +8.0):
            _p(h1_o, h1_y, sx, +11.5, h1_z + 6.64, "mkvm_enclosed_glass_skybridge_8m", 0.0, palette="arden_civic_slate_tower", ring=2, district=h1_d)
        _p(h1_o, h1_y, -8.5, +11.5, h1_z, "mktr_magrail_power_collector_pylon_6m", 0.0, scale=1.12, palette="arden_industrial_gritty", ring=2, district=h1_d)
        _p(h1_o, h1_y, +8.5, +11.5, h1_z, "mktr_magrail_power_collector_pylon_6m", 0.0, scale=1.12, palette="arden_industrial_gritty", ring=2, district=h1_d)
        # Composed streetscape details keeping the central promenade 100% open & readable!
        _p(h1_o, h1_y, -5.8, -2.5, h1_z, "mkvm_vertical_district_address_pylon_5m", +20.0, palette="arden_industrial_gritty", ring=2, district=h1_d)
        _p(h1_o, h1_y, 0.0, -9.0, h1_z + 3.8, "mkvm_alley_overhead_lantern_span_6m", 0.0, palette="arden_industrial_gritty", ring=2, district=h1_d)
        _p(h1_o, h1_y, -5.6, -10.5, h1_z, "mkvm_alley_crate_barrel_alcove_3m", +90.0, palette="arden_industrial_gritty", ring=2, district=h1_d)
        _p(h1_o, h1_y, 0.0, -3.5, h1_z - 0.19, "mkst_recessed_trench_drain_grate_4m", +90.0, palette="arden_industrial_gritty", ring=2, district=h1_d)
        _p(h1_o, h1_y, +8.0, -10.5, h1_z, "mkvm_exterior_rain_downspout_pipe_6m", -90.0, palette="arden_industrial_gritty", ring=2, district=h1_d)
        _add_walk_edge("v9_hub1_alley_ns", LAYER_GROUND, "dogleg_alley", h1_d, h1_o, h1_y, [(0, -18, h1_z), (0, 0, h1_z), (0, 22, h1_z)])
        _add_walk_edge("v9_hub1_alley_ew", LAYER_GROUND, "dogleg_alley", h1_d, h1_o, h1_y, [(-22, 0, h1_z), (0, 0, h1_z)])
        _add_walk_edge("v9_hub1_stair_up", LAYER_VERTICAL, "service_stair", h1_d, h1_o, h1_y, [(6.8, -4.5, h1_z), (7.6, 5.6, h1_z + 3.8)])
        _add_walk_edge("v9_hub1_catwalk", LAYER_MAINTENANCE, "steel_grate_catwalk", h1_d, h1_o, h1_y, [(7.6, 5.6, h1_z + 3.8), (7.6, 15.0, h1_z + 3.8)])
        _add_walk_edge("v9_hub1_skybridge", LAYER_SKYPATH, "enclosed_skybridge", h1_d, h1_o, h1_y, [(-12, 11.5, h1_z + 7.2), (12, 11.5, h1_z + 7.2)], width_m=4.3, covered=True)
        h1_ex, h1_ey = local_to_world(+19.0, -26.0, h1_o, h1_y)
        self.enterable_placer.place_variant(
            self, h1_ex, h1_ey, h1_z, (h1_y - 90.0) % 360.0,
            district=h1_d, theme="foundry_industrial", archetype_ids=["cdi_interior_dive_diner_16m"],
            ring=2, band="band1_core", key_override="v9_hub1_foundry_diner",
            add_portal_npc=True, add_interior_light=False, reserve_occ_radius=10.0,
        )
        self.maze_fork_anchors["maze_fork_foundry_4way"] = {"origin": list(h1_o), "yaw_deg": h1_y, "surf_z": h1_z, "district": h1_d}

        # ===================================================================
        # HUB 2 (`mer_v95_3`): BREATHABLE RAISED SKYPATHWAY GALLERY & OVERLOOK (+6.5 m)
        #   Hong Kong / Coruscant elevated terrace: crisp open sky above, clean Y-split
        #   (ONE glass skybridge left, ONE sunlit terrace gallery right), ZERO colliding
        #   trusses, neatly offset wayfinding pylon & separated exterior glass lift!
        # ===================================================================
        h2_o, h2_y, h2_bz, h2_d = (-1160.0, 440.0), -19.0, 27.2, "d2_west_harbor_ridge"
        h2_z = h2_bz + 0.22
        h2_sky = h2_z + 6.50
        _lay_solid_plinth_grid(h2_o, h2_y, h2_bz, "arden_urban_street", 2, h2_d)
        # Clean composed midtown facades pushed comfortably outward (lx = ±24 m) for airy vertical breathing room!
        _p(h2_o, h2_y, -24.5, +19.0, h2_z, "cdi3_hillside_terrace_townhomes_24m", -25.0, scale=0.96, palette="arden_civic_limestone", ring=2, district=h2_d, is_building=True, building_weight=3)
        _p(h2_o, h2_y, +24.5, +19.0, h2_z, "cdi3_hillside_terrace_townhomes_24m", +25.0, scale=0.96, palette="arden_civic_limestone", ring=2, district=h2_d, is_building=True, building_weight=3)
        _p(h2_o, h2_y, -22.5, -13.0, h2_z, "urb_shopfront_arcade_24m", +90.0, scale=0.92, palette="arden_civic_limestone", ring=2, district=h2_d, is_building=True, building_weight=2)
        _p(h2_o, h2_y, +22.5, -13.0, h2_z, "urb_shopfront_arcade_24m", -90.0, scale=0.92, palette="arden_civic_limestone", ring=2, district=h2_d, is_building=True, building_weight=2)
        # Sunlit street promenade & cafe court visible 6.5 m below the elevated skywalk!
        for ly_l in (-2.0, +10.0):
            _p(h2_o, h2_y, 0.0, ly_l, h2_z + 3.2, "mkvm_alley_overhead_lantern_span_6m", 0.0, palette="arden_civic_limestone", ring=2, district=h2_d)
        _p(h2_o, h2_y, -9.5, +3.0, h2_z, "mkst_cafe_bistro_patio_set_3m", 20.0, palette="arden_civic_limestone", ring=2, district=h2_d)
        _p(h2_o, h2_y, +9.5, +3.0, h2_z, "mkhs_sculpted_olive_tree_planter_3m", -15.0, palette="arden_civic_limestone", ring=2, district=h2_d)
        # Wide architectural +6.5 m skywalk promenade (clean solid deck feel with planter glass rails!)
        for dy_d in (-10.0, -4.0, +2.0):
            _p(h2_o, h2_y, -1.25, dy_d, h2_sky - 0.96, "mkvm_open_mezzanine_catwalk_6m", -90.0, palette="arden_civic_slate_tower", ring=2, district=h2_d)
            _p(h2_o, h2_y, +1.25, dy_d, h2_sky - 0.96, "mkvm_open_mezzanine_catwalk_6m", +90.0, palette="arden_civic_slate_tower", ring=2, district=h2_d)
        for dy_b in (-8.0, -2.0):
            _p(h2_o, h2_y, -2.55, dy_b, h2_sky - 0.56, "mkvm_cantilever_balcony_rail_planter_4m", +90.0, palette="arden_civic_limestone", ring=2, district=h2_d)
            _p(h2_o, h2_y, +2.55, dy_b, h2_sky - 0.56, "mkvm_cantilever_balcony_rail_planter_4m", -90.0, palette="arden_civic_limestone", ring=2, district=h2_d)
        for px_p, py_p in ((-2.2, -10.5), (+2.2, -10.5), (-2.2, +2.5), (+2.2, +2.5)):
            _p(h2_o, h2_y, px_p, py_p, h2_z, "mktr_magrail_power_collector_pylon_6m", 0.0, scale=0.98, palette="arden_civic_slate_tower", ring=2, district=h2_d)
        # Wayfinding pylon cleanly offset to the right shoulder (ZERO center-view blockage!)
        _p(h2_o, h2_y, +3.1, +4.4, h2_sky, "mkvm_vertical_district_address_pylon_5m", -24.0, palette="arden_civic_limestone", ring=2, district=h2_d)
        # LEFT-FORWARD ARM (+126 deg): ONE sleek enclosed panoramic glass skybridge docking cleanly into left block!
        for si in range(3):
            dist_s = 7.4 + si * 7.8
            sx_l = -dist_s * math.cos(math.radians(54.0))
            sy_l = +3.5 + dist_s * math.sin(math.radians(54.0))
            _p(h2_o, h2_y, sx_l, sy_l, h2_sky - 0.56, "mkvm_enclosed_glass_skybridge_8m", +126.0, palette="arden_civic_slate_tower", ring=2, district=h2_d)
            if si == 1:
                _p(h2_o, h2_y, sx_l, sy_l, h2_z, "mktr_magrail_power_collector_pylon_6m", +126.0, scale=1.02, palette="arden_civic_slate_tower", ring=2, district=h2_d)
        # RIGHT-FORWARD ARM (+54 deg): Open sunlit cantilevered terrace gallery with glass-planter balustrades!
        _r_nx, _r_ny = math.sin(math.radians(54.0)), -math.cos(math.radians(54.0))
        for si in range(3):
            dist_s = 6.2 + si * 5.85
            rx_l = +dist_s * math.cos(math.radians(54.0))
            ry_l = +3.5 + dist_s * math.sin(math.radians(54.0))
            _p(h2_o, h2_y, rx_l + _r_nx * 1.25, ry_l + _r_ny * 1.25, h2_sky - 0.96, "mkvm_open_mezzanine_catwalk_6m", +54.0, palette="arden_civic_limestone", ring=2, district=h2_d)
            _p(h2_o, h2_y, rx_l - _r_nx * 1.25, ry_l - _r_ny * 1.25, h2_sky - 0.96, "mkvm_open_mezzanine_catwalk_6m", +234.0, palette="arden_civic_limestone", ring=2, district=h2_d)
            if si == 1:
                _p(h2_o, h2_y, rx_l, ry_l, h2_z, "mktr_magrail_power_collector_pylon_6m", +54.0, scale=0.98, palette="arden_civic_slate_tower", ring=2, district=h2_d)
        # ONE cleanly separated exterior panoramic glass lift on the right (lx=+8.4 -> comfortable breathing gap!)
        _p(h2_o, h2_y, +8.4, -0.5, h2_z, "mkvm_exterior_glass_lift_shaft_12m", 0.0, palette="arden_civic_slate_tower", ring=2, district=h2_d)
        _p(h2_o, h2_y, +5.4, -0.5, h2_sky - 0.96, "mkvm_open_mezzanine_catwalk_6m", 0.0, palette="arden_civic_slate_tower", ring=2, district=h2_d)
        _add_walk_edge("v9_hub2_y_trunk", LAYER_SKYPATH, "raised_skypathway", h2_d, h2_o, h2_y, [(0, -12, h2_sky), (0, 3.5, h2_sky)], width_m=5.0)
        _add_walk_edge("v9_hub2_y_left", LAYER_SKYPATH, "enclosed_skybridge", h2_d, h2_o, h2_y, [(0, 3.5, h2_sky), (-16, 24, h2_sky)], width_m=4.3, covered=True)
        _add_walk_edge("v9_hub2_y_right", LAYER_SKYPATH, "upper_gallery_promenade", h2_d, h2_o, h2_y, [(0, 3.5, h2_sky), (+16, 24, h2_sky)], width_m=3.6)
        _add_walk_edge("v9_hub2_lift", LAYER_VERTICAL, "glass_lift", h2_d, h2_o, h2_y, [(8.4, -0.5, h2_z), (8.4, -0.5, h2_sky)])
        _add_walk_edge("v9_hub2_ground_cross", LAYER_GROUND, "dogleg_alley", h2_d, h2_o, h2_y, [(-16, 2, h2_z), (0, 2, h2_z), (16, 2, h2_z)])
        for k_e, ex_l, ey_l, eyaw_l, aid_e in (
            ("v9_hub2_alley_cafe", -21.0, -25.0, +90.0, "cdi3_interior_corner_cafe_bakery_16m"),
            ("v9_hub2_alley_shop", +21.0, -25.0, -90.0, "cdi_interior_tech_market_shop_16m"),
        ):
            ex, ey = local_to_world(ex_l, ey_l, h2_o, h2_y)
            self.enterable_placer.place_variant(
                self, ex, ey, h2_z, (h2_y + eyaw_l) % 360.0,
                district=h2_d, theme="midtown_civic", archetype_ids=[aid_e],
                ring=2, band="band1_core", key_override=k_e,
                add_portal_npc=True, add_interior_light=False, reserve_occ_radius=10.0,
            )
        self.maze_fork_anchors["maze_fork_skypath_y"] = {"origin": list(h2_o), "yaw_deg": h2_y, "surf_z": h2_z, "sky_z": h2_sky, "district": h2_d}

        # ===================================================================
        # HUB 3 (`mer_v95_4`): SPACIOUS DOWNTOWN CAPITOL PLAZA & MULTI-LEVEL PROMENADE
        #   STRICT CIVIC RESTRAINT: ZERO rusty maintenance catwalks on Capitol plaza!
        #   Crisp -6m Subway descent left, sunlit travertine cafe promenade & side alley
        #   right, ONE graceful elevated glass skybridge & open Concord Spire vista above!
        # ===================================================================
        h3_o, h3_y, h3_bz, h3_d = capitol_local_to_world(+150.0, +260.0), CAPITOL_YAW, 11.2, "d1_crescent_capitol"
        h3_z = h3_bz + 0.22
        for px_l, py_l in ((+15.0, -12.0), (+15.0, +12.0), (-9.5, -17.0)):
            wx, wy = _p(h3_o, h3_y, px_l, py_l, h3_bz - 0.35, "gw_concrete_terrace_pad_24m", 0.0, palette="arden_urban_street", ring=1, district=h3_d)
            self.occ.add(wx, wy, 20.0)
        for qx, qy in ((+11.0, -12.0), (+11.0, +4.0), (+11.0, +18.0), (-5.0, -13.0)):
            _p(h3_o, h3_y, qx, qy, h3_z, "gw_plaza_courtyard_tile_16m", 0.0, palette="arden_urban_street", ring=1, district=h3_d)
        self.occ.add(h3_o[0], h3_o[1], 42.0)
        self._v9_hub_centers.append(h3_o)
        # LEVEL -1 (-6 m): Clean sunlit Underground Metro entrance on left-mid!
        _p(h3_o, h3_y, -10.5, +4.5, h3_z, "cdi2_interior_underground_tram_station_24m", 0.0, palette="arden_civic_limestone", ring=1, district=h3_d, is_building=True, building_weight=2)
        # LEVEL 0 (0 m): Sunlit travertine promenade, open corner cafe/shops & shaded side alley archway right!
        _p(h3_o, h3_y, +21.5, +13.0, h3_z, "urb_shopfront_arcade_24m", -90.0, palette="arden_civic_limestone", ring=1, district=h3_d, is_building=True, building_weight=2)
        h3_cafe_x, h3_cafe_y = local_to_world(+19.5, -13.5, h3_o, h3_y)
        self.enterable_placer.place_variant(
            self, h3_cafe_x, h3_cafe_y, h3_z, (h3_y - 90.0) % 360.0,
            district=h3_d, theme="concord_pristine",
            archetype_ids=["cdi3_interior_corner_cafe_bakery_16m"],
            ring=1, band="band1_core", key_override="v9_hub3_corner_cafe",
            add_portal_npc=True, add_interior_light=True, reserve_occ_radius=10.0,
        )
        h3_shop_x, h3_shop_y = local_to_world(-19.5, -16.0, h3_o, h3_y)
        self.enterable_placer.place_variant(
            self, h3_shop_x, h3_shop_y, h3_z, (h3_y + 90.0) % 360.0,
            district=h3_d, theme="concord_pristine",
            archetype_ids=["cdi_interior_tech_market_shop_16m"],
            ring=1, band="band1_core", key_override="v9_hub3_tech_shop",
            add_portal_npc=True, add_interior_light=True, reserve_occ_radius=10.0,
        )
        h3_bar_x, h3_bar_y = local_to_world(+24.0, +28.0, h3_o, h3_y)
        self.enterable_placer.place_variant(
            self, h3_bar_x, h3_bar_y, h3_z, (h3_y + 180.0) % 360.0,
            district=h3_d, theme="concord_pristine",
            archetype_ids=["cdi_interior_city_cantina_bar_16m"],
            ring=1, band="band1_core", key_override="v9_hub3_plaza_cantina",
            add_portal_npc=True, add_interior_light=True, reserve_occ_radius=10.0,
        )
        _p(h3_o, h3_y, +6.5, +24.5, h3_z, "cdi3_skybridge_arcade_galleria_28m", 0.0, scale=0.88, palette="arden_civic_limestone", ring=1, district=h3_d, is_building=True, building_weight=3)
        _p(h3_o, h3_y, +15.0, -1.0, h3_z, "mkhs_illuminated_arch_portal_4m", +90.0, palette="arden_civic_limestone", ring=1, district=h3_d)
        _p(h3_o, h3_y, +8.2, -6.5, h3_z, "mkvm_vertical_district_address_pylon_5m", -22.0, palette="arden_civic_limestone", ring=1, district=h3_d)
        _p(h3_o, h3_y, +10.0, -11.0, h3_z, "mkhs_sculpted_olive_tree_planter_3m", 30.0, palette="arden_civic_limestone", ring=1, district=h3_d)
        _p(h3_o, h3_y, -1.5, -10.0, h3_z, "mkst_cafe_bistro_patio_set_3m", 15.0, palette="arden_civic_limestone", ring=1, district=h3_d)
        # LEVEL +1 (+6.8 m): ONE single clean enclosed panoramic glass skybridge + exterior glass lift (ZERO stacked twin tubes, ZERO rusty catwalks!)
        for sx in (-6.0, +2.0, +10.0, +18.0):
            _p(h3_o, h3_y, sx, +13.0, h3_z + 6.24, "mkvm_enclosed_glass_skybridge_8m", 0.0, palette="arden_civic_slate_tower", ring=1, district=h3_d)
        _p(h3_o, h3_y, +15.2, +13.0, h3_z, "mkvm_exterior_glass_lift_shaft_12m", 0.0, palette="arden_civic_slate_tower", ring=1, district=h3_d)
        _p(h3_o, h3_y, +4.2, +13.0, h3_z, "mktr_magrail_power_collector_pylon_6m", 0.0, scale=1.06, palette="arden_civic_slate_tower", ring=1, district=h3_d)
        _add_walk_edge("v9_hub3_sub_descent", LAYER_VERTICAL, "escalator_descent", h3_d, h3_o, h3_y, [(-10.5, -2.0, h3_z), (-10.5, +8.0, h3_z - 6.0)])
        _add_walk_edge("v9_hub3_sub_hall", LAYER_SUBSURFACE, "pedestrian_underpass_tunnel", h3_d, h3_o, h3_y, [(-10.5, +8.0, h3_z - 6.0), (+8.0, +8.0, h3_z - 6.0)], width_m=6.4, covered=True)
        _add_walk_edge("v9_hub3_ground_fork", LAYER_GROUND, "covered_arcade", h3_d, h3_o, h3_y, [(0, -14, h3_z), (+6.5, +7.0, h3_z), (+6.5, +24, h3_z)])
        _add_walk_edge("v9_hub3_sky1", LAYER_SKYPATH, "enclosed_skybridge", h3_d, h3_o, h3_y, [(-10, 13.0, h3_z + 6.8), (+20, 13.0, h3_z + 6.8)], width_m=4.3, covered=True)
        _add_walk_edge("v9_hub3_lift", LAYER_VERTICAL, "glass_lift", h3_d, h3_o, h3_y, [(+15.2, 13.0, h3_z), (+15.2, 13.0, h3_z + 6.8)])
        self.maze_fork_anchors["maze_fork_downtown_4level"] = {"origin": list(h3_o), "yaw_deg": h3_y, "surf_z": h3_z, "district": h3_d}

        # ===================================================================
        # HUB 4 (`mer_v95_5`): DISCREET INDUSTRIAL REAR SERVICE CATWALK (+3.8 m)
        #   Tucked strictly behind East Foundry blocks: clean wall-hugging catwalk
        #   with ZERO grating clipping, ONE cross-alley bridge & clean stair ascent!
        # ===================================================================
        h4_o, h4_y, h4_bz, h4_d = (2030.0, +145.0), +21.0, 3.2, "d4_east_estuary_starport_foundry"
        h4_z = h4_bz + 0.22
        h4_cat = h4_z + 3.80
        _lay_solid_plinth_grid(h4_o, h4_y, h4_bz, "arden_industrial_gritty", 2, h4_d)
        # Opposing foundry canyon walls stepped out to ±17.4 m so ZERO wall fins clip the catwalk grating!
        _p(h4_o, h4_y, -17.4, -4.0, h4_z, "cdi2_weathered_foundry_brewery_32m", +90.0, scale=0.84, palette="arden_industrial_gritty", ring=2, district=h4_d, is_building=True, building_weight=3)
        _p(h4_o, h4_y, -17.4, +20.0, h4_z, "cdi3_underworld_noodle_alley_block_24m", +90.0, scale=0.90, palette="arden_industrial_gritty", ring=2, district=h4_d, is_building=True, building_weight=2)
        _p(h4_o, h4_y, +17.4, -4.0, h4_z, "cdi2_modular_container_flats_32m", -90.0, scale=0.84, palette="arden_industrial_gritty", ring=2, district=h4_d, is_building=True, building_weight=3)
        _p(h4_o, h4_y, +17.4, +20.0, h4_z, "cdi2_weathered_foundry_brewery_32m", -90.0, scale=0.82, palette="arden_industrial_gritty", ring=2, district=h4_d, is_building=True, building_weight=3)
        # Left-wall continuous +3.8 m perforated steel-grate catwalk (camera stands cleanly on unobstructed grating!)
        for cy in (-12.0, -6.0, 0.0, +6.0, +12.0, +18.0):
            _p(h4_o, h4_y, -3.8, cy, h4_cat - 0.96, "mkvm_open_mezzanine_catwalk_6m", +90.0, palette="arden_industrial_gritty", ring=2, district=h4_d)
        # Wall-mounted industrial pipe-alley detail recessed cleanly against the left facade (`lx = -5.5`, ZERO deck overlap!)
        for hy_w in (-3.0, +9.0):
            _p(h4_o, h4_y, -5.6, hy_w, h4_cat + 0.1, "mkvm_wall_hvac_condenser_stack_3m", +90.0, palette="arden_industrial_gritty", ring=2, district=h4_d)
        _p(h4_o, h4_y, -5.6, +3.0, h4_cat, "mkvm_armored_service_door_intercom_3m", +90.0, palette="arden_industrial_gritty", ring=2, district=h4_d)
        _p(h4_o, h4_y, -5.4, +14.0, h4_cat, "mku_tangled_pipe_manifold_4m", +90.0, palette="arden_industrial_gritty", ring=2, district=h4_d)
        # ONE clean cross-alley steel bridge at Y=+4.0 m leading to right-wall service landing & stair up to +7.4 m skybridge!
        _p(h4_o, h4_y, 0.0, +4.0, h4_cat - 0.96, "mkvm_open_mezzanine_catwalk_6m", 0.0, palette="arden_industrial_gritty", ring=2, district=h4_d)
        _p(h4_o, h4_y, +3.8, +4.0, h4_cat - 0.96, "mkvm_open_mezzanine_catwalk_6m", -90.0, palette="arden_industrial_gritty", ring=2, district=h4_d)
        for px_p, py_p in ((-3.8, -12.0), (-3.8, +4.0), (+3.8, +4.0), (-3.8, +16.0)):
            _p(h4_o, h4_y, px_p, py_p, h4_z, "mktr_magrail_power_collector_pylon_6m", 0.0, scale=0.52, palette="arden_industrial_gritty", ring=2, district=h4_d)
        # Clean stair ascending from right landing (+3.8 -> +7.4 m, well separated from catwalk rails!)
        _p(h4_o, h4_y, +4.2, +7.6, h4_cat, "mkvm_narrow_alley_stair_flight_4m", 0.0, palette="arden_industrial_gritty", ring=2, district=h4_d)
        _p(h4_o, h4_y, +4.2, +11.2, h4_cat + 1.80, "mkvm_narrow_alley_stair_flight_4m", 0.0, palette="arden_industrial_gritty", ring=2, district=h4_d)
        # Overhead +7.4 m enclosed skybridge crossing at Y=+15.5 m!
        for sx in (-6.0, +2.0):
            _p(h4_o, h4_y, sx, +15.5, h4_z + 6.84, "mkvm_enclosed_glass_skybridge_8m", 0.0, palette="arden_industrial_gritty", ring=2, district=h4_d)
        # Warm lantern-lit noodle alley visible down below on the canyon floor (`h4_z`)!
        for ly_a in (-2.0, +10.0):
            _p(h4_o, h4_y, 0.0, ly_a, h4_z + 2.4, "mkvm_alley_overhead_lantern_span_6m", 0.0, palette="arden_industrial_gritty", ring=2, district=h4_d)
        _p(h4_o, h4_y, +0.4, -1.0, h4_z, "mkvm_alley_folding_noodle_table_2m", 25.0, palette="arden_industrial_gritty", ring=2, district=h4_d)
        _p(h4_o, h4_y, -0.5, +12.0, h4_z, "mkvm_alley_crate_barrel_alcove_3m", 0.0, palette="arden_industrial_gritty", ring=2, district=h4_d)
        _p(h4_o, h4_y, +5.4, +1.5, h4_cat + 0.6, "mku_vertical_neon_blade_sign_3m", -90.0, palette="arden_industrial_gritty", ring=2, district=h4_d)
        _add_walk_edge("v9_hub4_cat_l", LAYER_MAINTENANCE, "steel_grate_catwalk", h4_d, h4_o, h4_y, [(-3.8, -14, h4_cat), (-3.8, +4.0, h4_cat), (-3.8, +18, h4_cat)])
        _add_walk_edge("v9_hub4_cat_cross", LAYER_MAINTENANCE, "pipe_run_service_bridge", h4_d, h4_o, h4_y, [(-3.8, +4.0, h4_cat), (+3.8, +4.0, h4_cat)])
        _add_walk_edge("v9_hub4_stair_up", LAYER_VERTICAL, "service_stair", h4_d, h4_o, h4_y, [(+3.8, +4.0, h4_cat), (+3.8, +15.5, h4_z + 7.4)])
        self.maze_fork_anchors["maze_fork_split_maintenance"] = {"origin": list(h4_o), "yaw_deg": h4_y, "surf_z": h4_z, "cat_z": h4_cat, "district": h4_d}

        # ===================================================================
        # HUB 5 (`mer_v95_6`): AIRY SCULPTED UNDERPASS ARCHWAY -> COURTYARD FORK
        #   Clean sunlit vaulted tunnel opening into a breathable olive-tree square:
        #   shaded lantern alley left, ONE sleek escalator up to a distant skybridge
        #   straight-right, illuminated arcade portal right (ZERO duplicate stairs/grates!).
        # ===================================================================
        h5_o, h5_y, h5_bz, h5_d = capitol_local_to_world(+540.0, +164.0), CAPITOL_YAW, 3.2, "d1_crescent_capitol"
        h5_z = h5_bz + 0.22
        _lay_solid_plinth_grid(h5_o, h5_y, h5_bz, "arden_urban_street", 1, h5_d)
        # Foreground sculpted illuminated pedestrian underpass ribbed tunnel (`4 × 4.4 m` = 17.6 m tunnel!)
        for ty in (-15.0, -10.6, -6.2, -1.8):
            _p(h5_o, h5_y, 0.0, ty, h5_z, "mkvm_pedestrian_underpass_arch_rib_8m", 0.0, palette="arden_civic_limestone", ring=1, district=h5_d)
        # Solid architectural framing around tunnel & spacious sunlit courtyard!
        _p(h5_o, h5_y, -16.0, -9.0, h5_z, "urb_shopfront_arcade_24m", +90.0, palette="arden_civic_limestone", ring=1, district=h5_d, is_building=True, building_weight=2)
        _p(h5_o, h5_y, +16.0, -9.0, h5_z, "urb_shopfront_arcade_24m", -90.0, palette="arden_civic_limestone", ring=1, district=h5_d, is_building=True, building_weight=2)
        _p(h5_o, h5_y, -24.5, -26.5, h5_z, "cdi3_hillside_terrace_townhomes_24m", +90.0, scale=0.90, palette="arden_civic_limestone", ring=1, district=h5_d, is_building=True, building_weight=2)
        _p(h5_o, h5_y, +24.5, -26.5, h5_z, "cdi3_hillside_terrace_townhomes_24m", -90.0, scale=0.90, palette="arden_civic_limestone", ring=1, district=h5_d, is_building=True, building_weight=2)
        _p(h5_o, h5_y, -18.5, +19.5, h5_z, "cdi3_hillside_terrace_townhomes_24m", +40.0, scale=0.92, palette="arden_civic_limestone", ring=1, district=h5_d, is_building=True, building_weight=3)
        _p(h5_o, h5_y, +20.5, +19.5, h5_z, "cdi3_hillside_terrace_townhomes_24m", -35.0, scale=0.92, palette="arden_civic_limestone", ring=1, district=h5_d, is_building=True, building_weight=3)
        # LEFT FORK: Shaded dog-leg lantern alley curving behind corner
        for lx_a, ly_a in ((-7.5, +7.5), (-13.5, +11.5)):
            _p(h5_o, h5_y, lx_a, ly_a, h5_z + 3.2, "mkvm_alley_overhead_lantern_span_6m", +45.0, palette="arden_civic_limestone", ring=1, district=h5_d)
        _p(h5_o, h5_y, -7.8, +10.8, h5_z, "mkvm_alley_folding_noodle_table_2m", 35.0, palette="arden_civic_limestone", ring=1, district=h5_d)
        # STRAIGHT-RIGHT: ONE sleek illuminated escalator bank climbing cleanly toward the upper terrace (ZERO stone stair/catwalk clutter!)
        _p(h5_o, h5_y, +3.4, +14.0, h5_z, "mktr_station_escalator_bank_8m", +90.0, palette="arden_civic_limestone", ring=1, district=h5_d)
        # RIGHT SIDE-CUT: Crisp illuminated limestone arcade portal
        _p(h5_o, h5_y, +12.0, +5.5, h5_z, "mkhs_illuminated_arch_portal_4m", +90.0, palette="arden_civic_limestone", ring=1, district=h5_d)
        # ONE graceful elevated glass skybridge set cleanly back (`ly = +21.0`) so sunlit sky fills the courtyard!
        for sx in (-8.0, 0.0, +8.0):
            _p(h5_o, h5_y, sx, +21.0, h5_z + 6.04, "mkvm_enclosed_glass_skybridge_8m", 0.0, palette="arden_civic_slate_tower", ring=1, district=h5_d)
        _p(h5_o, h5_y, -8.5, +21.0, h5_z, "mktr_magrail_power_collector_pylon_6m", 0.0, scale=1.02, palette="arden_civic_slate_tower", ring=1, district=h5_d)
        _p(h5_o, h5_y, +8.5, +21.0, h5_z, "mktr_magrail_power_collector_pylon_6m", 0.0, scale=1.02, palette="arden_civic_slate_tower", ring=1, district=h5_d)
        # Neatly offset wayfinding pylon & sunlit courtyard olive tree (center exit sightline 100% open!)
        _p(h5_o, h5_y, -4.4, +3.8, h5_z, "mkvm_vertical_district_address_pylon_5m", +22.0, palette="arden_civic_limestone", ring=1, district=h5_d)
        _p(h5_o, h5_y, +7.2, +4.2, h5_z, "mkhs_sculpted_olive_tree_planter_3m", 20.0, palette="arden_civic_limestone", ring=1, district=h5_d)
        _p(h5_o, h5_y, 0.0, +3.5, h5_z - 0.19, "mkst_recessed_trench_drain_grate_4m", +90.0, palette="arden_civic_limestone", ring=1, district=h5_d)
        _add_walk_edge("v9_hub5_underpass", LAYER_GROUND, "covered_archway_cut", h5_d, h5_o, h5_y, [(0, -18, h5_z), (0, +4, h5_z)], width_m=6.4, covered=True)
        _add_walk_edge("v9_hub5_left_alley", LAYER_GROUND, "dogleg_alley", h5_d, h5_o, h5_y, [(0, +4, h5_z), (-18, +15, h5_z)])
        _add_walk_edge("v9_hub5_right_cut", LAYER_GROUND, "covered_arcade", h5_d, h5_o, h5_y, [(0, +4, h5_z), (+18, +5.5, h5_z)], covered=True)
        _add_walk_edge("v9_hub5_esc_up", LAYER_VERTICAL, "escalator_bank", h5_d, h5_o, h5_y, [(+3.4, +9, h5_z), (+3.4, +21.0, h5_z + 6.6)])
        _add_walk_edge("v9_hub5_sky", LAYER_SKYPATH, "enclosed_skybridge", h5_d, h5_o, h5_y, [(-12, 21.0, h5_z + 6.6), (+12, 21.0, h5_z + 6.6)], covered=True)
        self.maze_fork_anchors["maze_fork_underpass_arcade"] = {"origin": list(h5_o), "yaw_deg": h5_y, "surf_z": h5_z, "district": h5_d}

        # ===================================================================
        # HUB 6 (`mer_v95_7`): COMPOSED TWILIGHT 4-LAYER TRANSIT INTERCHANGE PLAZA
        #   Clean depth separation: -6m Subway left, Articulated Street Tram center,
        #   ONE +6.6m Glass Skybridge mid-depth, +12.5m Elevated Maglev train high back!
        #   ZERO rusty maintenance catwalks & ZERO colliding canopy trusses!
        # ===================================================================
        h6_o, h6_y, h6_bz, h6_d = (-1380.0, 690.0), -19.0, 35.2, "d2_west_harbor_ridge"
        h6_z = h6_bz + 0.22
        for px_l, py_l in ((+13.0, -12.0), (+13.0, +12.0), (-11.5, -16.0)):
            wx, wy = _p(h6_o, h6_y, px_l, py_l, h6_bz - 0.35, "gw_concrete_terrace_pad_24m", 0.0, palette="arden_urban_street", ring=2, district=h6_d)
            self.occ.add(wx, wy, 20.0)
        for qx, qy in ((+9.0, -12.0), (+9.0, +4.0), (+9.0, +18.0), (-7.0, -12.0)):
            _p(h6_o, h6_y, qx, qy, h6_z, "gw_plaza_courtyard_tile_16m", 0.0, palette="arden_urban_street", ring=2, district=h6_d)
        self.occ.add(h6_o[0], h6_o[1], 42.0)
        self._v9_hub_centers.append(h6_o)
        # Clean composed midtown facades framing BOTH sides solidly so skybridge docks cleanly into BOTH walls!
        _p(h6_o, h6_y, +24.0, +10.5, h6_z, "cdi3_hillside_terrace_townhomes_24m", -90.0, scale=0.96, palette="arden_civic_slate_tower", ring=2, district=h6_d, is_building=True, building_weight=3)
        _p(h6_o, h6_y, -24.0, +10.5, h6_z, "cdi3_hillside_terrace_townhomes_24m", +90.0, scale=0.96, palette="arden_civic_limestone", ring=2, district=h6_d, is_building=True, building_weight=3)
        _p(h6_o, h6_y, +22.0, -14.5, h6_z, "urb_shopfront_arcade_24m", -90.0, palette="arden_civic_limestone", ring=2, district=h6_d, is_building=True, building_weight=2)
        _p(h6_o, h6_y, -22.5, -14.5, h6_z, "urb_shopfront_arcade_24m", +90.0, palette="arden_civic_slate_tower", ring=2, district=h6_d, is_building=True, building_weight=2)
        # LAYER -1 (-6 m): Open glowing Underground Metro Station descending cleanly on left-mid!
        _p(h6_o, h6_y, -12.0, +3.5, h6_z, "cdi2_interior_underground_tram_station_24m", 0.0, palette="arden_civic_slate_tower", ring=2, district=h6_d, is_building=True, building_weight=2)
        # LAYER 0 (0 m): Continuous 217 m flush embedded street-tram track (`ly = -108..+108`) + tram seated squarely on rails!
        for ti_h6 in range(-7, 8):
            _p(h6_o, h6_y, +2.4, ti_h6 * 15.4, h6_z - 2.18, "mktr_elevated_magrail_track_beam_16m", +90.0, palette="arden_civic_slate_tower", ring=2, district=h6_d)
        _p(h6_o, h6_y, +2.4, +1.5, h6_z + 0.12, "mktr_street_tram_articulated_car_12m", +90.0, palette="arden_civic_limestone", ring=2, district=h6_d)
        _p(h6_o, h6_y, +2.4, -9.5, h6_z, "mkvm_tram_overhead_catenary_arch_10m", 0.0, palette="arden_civic_slate_tower", ring=2, district=h6_d)
        _p(h6_o, h6_y, +13.0, -3.5, h6_z + 3.2, "mkvm_alley_overhead_lantern_span_6m", +90.0, palette="arden_civic_limestone", ring=2, district=h6_d)
        _p(h6_o, h6_y, +9.8, -7.8, h6_z, "mkvm_vertical_district_address_pylon_5m", -25.0, palette="arden_civic_slate_tower", ring=2, district=h6_d)
        _p(h6_o, h6_y, +12.5, +2.2, h6_z, "mktr_tram_boarding_canopy_shelter_10m", -90.0, palette="arden_civic_limestone", ring=2, district=h6_d)
        # LAYER +1 (+6.6 m, mid-depth Y=+10.5): ONE clean wall-anchored enclosed panoramic glass skybridge spanning -16..+16 m into BOTH buildings!
        for sx in (-12.0, -4.0, +4.0, +12.0):
            _p(h6_o, h6_y, sx, +10.5, h6_z + 6.04, "mkvm_enclosed_glass_skybridge_8m", 0.0, palette="arden_civic_slate_tower", ring=2, district=h6_d)
        _p(h6_o, h6_y, +13.2, +10.5, h6_z, "mkvm_exterior_glass_lift_shaft_12m", 0.0, palette="arden_civic_slate_tower", ring=2, district=h6_d)
        # LAYER +2 (+12.5 m, high background Y=+19.5): Continuous 248 m elevated Maglev Skytransit viaduct (ZERO dead-end stub!) + sleek bullet-nose Maglev train!
        for mi_h6 in range(-8, 9):
            mx_v = mi_h6 * 15.4
            _p(h6_o, h6_y, mx_v, +19.5, h6_z + 10.22, "mktr_elevated_magrail_track_beam_16m", 0.0, palette="arden_civic_slate_tower", ring=2, district=h6_d)
            if mi_h6 % 2 == 0:
                _p(h6_o, h6_y, mx_v, +19.5, h6_z, "mktr_magrail_power_collector_pylon_6m", 0.0, scale=1.72, palette="arden_civic_slate_tower", ring=2, district=h6_d)
        _p(h6_o, h6_y, -3.5, +19.5, h6_z + 12.45, "mktr_maglev_lead_cab_car_14m", 0.0, palette="arden_civic_limestone", ring=2, district=h6_d)
        _p(h6_o, h6_y, -17.8, +19.5, h6_z + 12.45, "mktr_maglev_passenger_coach_14m", 0.0, palette="arden_civic_limestone", ring=2, district=h6_d)
        _add_walk_edge("v9_hub6_sub", LAYER_SUBSURFACE, "pedestrian_underpass_tunnel", h6_d, h6_o, h6_y, [(-13.0, +8, h6_z - 6.0), (+8, +8, h6_z - 6.0)], width_m=6.4, covered=True)
        _add_walk_edge("v9_hub6_tram", LAYER_GROUND, "tram_boulevard", h6_d, h6_o, h6_y, [(+2.4, -16, h6_z), (+2.4, +18, h6_z)], width_m=10.0)
        _add_walk_edge("v9_hub6_alley_e", LAYER_GROUND, "dogleg_alley", h6_d, h6_o, h6_y, [(+2.4, -3.5, h6_z), (+20, -3.5, h6_z)])
        _add_walk_edge("v9_hub6_sky", LAYER_SKYPATH, "enclosed_skybridge", h6_d, h6_o, h6_y, [(-14, +10.0, h6_z + 6.6), (+16, +10.0, h6_z + 6.6)], covered=True)
        _add_walk_edge("v9_hub6_maglev", LAYER_SKYTRANSIT, "skytransit_maglev_corridor", h6_d, h6_o, h6_y, [(-22, +19.5, h6_z + 12.5), (+22, +19.5, h6_z + 12.5)], width_m=4.2)
        _add_walk_edge("v9_hub6_lift_full", LAYER_VERTICAL, "glass_lift", h6_d, h6_o, h6_y, [(+13.2, +10.0, h6_z), (+13.2, +10.0, h6_z + 6.6), (+13.2, +19.5, h6_z + 12.5)])
        self.maze_fork_anchors["maze_fork_twilight_5layer_interchange"] = {"origin": list(h6_o), "yaw_deg": h6_y, "surf_z": h6_z, "district": h6_d}

    # -----------------------------------------------------------------------
    # PHASE C5 (V11): DENSE MULTI-BLOCK 645 m SEAMLESS TRANSITION NEIGHBORHOOD
    #   Rebuilds V10's Potemkin facade runway into TRUE DENSE MULTI-ROW CITY BLOCKS
    #   packing BOTH frontage AND deep back-blocks (`dx = ±18..±68 m`), perpendicular
    #   10 m cross-streets, interior winding alleys, wall-anchored Belvedere skybridge
    #   (ZERO freestanding pillars!), and continuous `T2_West_Harbor_Loop` embedded tram rails!
    # -----------------------------------------------------------------------
    def build_v10_gradient_corridor_and_neighborhood_showcases(self) -> None:
        if self.profile.tier != "capital":
            return

        cx = V10_CORRIDOR_X
        base_z = V10_CORRIDOR_BASE_Z
        surf_z = base_z + 0.22
        dist = "d2_west_harbor_ridge"

        def _p(
            dx: float, wy: float, z: float, pid: str, yaw_deg: float = 0.0, *,
            scale: float = 1.0, palette: str = "arden_civic_limestone",
            is_building: bool = False, building_weight: int = 1,
        ) -> None:
            self.place(
                pid, cx + dx, wy, z, yaw=yaw_deg % 360.0, scale=scale,
                palette=palette, ring=2, district=dist,
                is_building=is_building, building_weight=building_weight, band="band1_core",
            )

        # 1. Continuous 48.0 m concrete foundation plinths (`3 × 14 = 42` slabs, ending cleanly at Y=58!)
        #    EVERY SINGLE ONE packed tightly with BOTH frontage buildings AND full second-row city blocks!
        for py_i in range(14):
            py = 682.0 - py_i * 48.0
            s_row = self.micro_field.sample(cx, py)
            bp_row = self.micro_field.building_profile(s_row)
            for px_off in (-48.0, 0.0, +48.0):
                _p(px_off, py, base_z - 0.14, "urb_city_block_plinth_48m", 0.0, palette=bp_row.plinth_palette)
            self.occ.add(cx, py, 24.0)
            self.occ.add(cx - 46.0, py, 24.0)
            self.occ.add(cx + 46.0, py, 24.0)

        # 2. Human-scale street surface paving down the central spine (`16 m` Civic/Market -> `9 m` Alley -> `16 m` Freight!)
        #    + 3 perpendicular East-West `10 m` cross-streets cutting cleanly through the blocks at Y=544, 360, 176!
        for ti in range(44):
            ty = 692.0 - ti * 16.0
            ns = self.micro_field.sample(cx, ty)
            if ns.wealth >= 0.62:
                tile_pid, tile_pal = "gw_plaza_courtyard_tile_16m", "arden_urban_street"
                col_offs = (-8.0, +8.0)
            elif ns.industrial_density >= 0.68:
                tile_pid, tile_pal = "gw_industrial_deckway_16m", "arden_industrial_gritty"
                col_offs = (-8.0, +8.0)
            elif ns.seediness >= 0.62:
                tile_pid, tile_pal = "urb_back_alley_16m", "arden_shanty_working"
                col_offs = (0.0,)
            else:
                tile_pid, tile_pal = "gw_paved_road_straight_16m", "arden_urban_street"
                col_offs = (-5.5, +5.5)
            for ox in col_offs:
                _p(ox, ty, surf_z, tile_pid, 90.0 if tile_pid in ("gw_paved_road_straight_16m", "urb_back_alley_16m") else 0.0, palette=tile_pal)

        # Perpendicular cross-streets linking corridor straight out into surrounding West Harbor-Ridge blocks!
        for cross_y in (544.0, 360.0, 176.0):
            for ox in (-60.0, -36.0, -14.0, +14.0, +36.0, +60.0):
                _p(ox, cross_y, base_z, "urb_side_street_24m", 0.0, palette="arden_urban_street")
            # Frame BOTH north & south edges of every cross-street tightly (`±21 m` off street centerline -> 12 m street clear!)
            ns_cs = self.micro_field.sample(cx, cross_y)
            cs_pal = "arden_civic_limestone" if ns_cs.wealth >= 0.62 else ("arden_industrial_gritty" if ns_cs.industrial_density >= 0.60 else "arden_shanty_working")
            cs_pid = "cdi3_hillside_terrace_townhomes_24m" if ns_cs.wealth >= 0.55 else "cdi3_underworld_noodle_alley_block_24m"
            for dy_c in (-20.0, +20.0):
                for dx_c in (-50.0, +50.0):
                    _p(dx_c, cross_y + dy_c, surf_z, cs_pid, 0.0 if dy_c > 0 else 180.0, scale=0.90, palette=cs_pal, is_building=True, building_weight=2)
            self.landscaped_plaza_centers.append((cx, cross_y, 20.0))
            self.v11_street_view_candidates.append({
                "kind": "cross_street", "district": dist,
                "x": round(cx + 34.0, 1), "y": round(cross_y, 1), "z": round(surf_z, 2), "yaw_deg": 180.0,
            })

        # 3. North Ceremonial Civic Anchor Facade at Y=+710 facing South down Belvedere Civic Plaza!
        _p(0.0, 710.0, surf_z, "cdi2_civic_courthouse_hall_36m", 0.0, scale=1.02, palette="arden_civic_limestone", is_building=True, building_weight=3)
        _p(-36.0, 706.0, surf_z, "cdi2_botanical_greenhouse_tower_32m", 0.0, scale=0.96, palette="arden_civic_limestone", is_building=True, building_weight=3)
        _p(+36.0, 706.0, surf_z, "cdi3_high_society_embassy_pavilion_32m", 0.0, scale=0.98, palette="arden_civic_limestone", is_building=True, building_weight=3)
        _p(-62.0, 706.0, surf_z, "cdi2_artdeco_residential_crescent_32m", 0.0, scale=0.92, palette="arden_civic_slate_tower", is_building=True, building_weight=3)
        _p(+62.0, 706.0, surf_z, "cdi_stepped_terrace_apartments_32m", 0.0, scale=0.92, palette="arden_civic_limestone", is_building=True, building_weight=3)

        # Register Belvedere Plaza center so dense plaza landscaping is recognized honestly
        self.landscaped_plaza_centers.append((cx, 650.0, 26.0))

        # 4. 19 Tightly-Spaced Urban Bays (`step = 34 m` along Y -> ZERO 20 m gaps between buildings!)
        #    Packing BOTH Frontage Row (`dx = ±17..23 m`) AND Deep Second-Row City Blocks (`dx = ±50..56 m`)!
        bay_ys = [672.0 - i * 35.0 for i in range(19)]  # 672, 637, 602, ..., 42
        rich_west_cycle = [
            "cdi3_high_society_embassy_pavilion_32m",
            "cdi2_botanical_greenhouse_tower_32m",
            "cdi2_artdeco_residential_crescent_32m",
            "cdi3_skybridge_arcade_galleria_28m",
        ]
        rich_east_cycle = [
            "cdi2_artdeco_residential_crescent_32m",
            "cdi3_high_society_embassy_pavilion_32m",
            "cdi2_botanical_greenhouse_tower_32m",
            "cdi_stepped_terrace_apartments_32m",
        ]
        mid_west_cycle = [
            "cdi_stepped_terrace_apartments_32m",
            "cdi3_hillside_terrace_townhomes_24m",
            "cdi2_artdeco_residential_crescent_32m",
            "cdi_civic_library_pavilion_32m",
        ]
        mid_east_cycle = [
            "cdi3_hillside_terrace_townhomes_24m",
            "cdi_stepped_terrace_apartments_32m",
            "st2_arcade_townhouse_wide_20m",
            "cdi_sawtooth_workshop_lofts_32m",
        ]
        seedy_west_cycle = [
            "cdi3_underworld_noodle_alley_block_24m",
            "cdi2_modular_container_flats_32m",
            "cdi_brutalist_concrete_tenement_32m",
            "cdi2_weathered_foundry_brewery_32m",
        ]
        seedy_east_cycle = [
            "cdi2_modular_container_flats_32m",
            "cdi3_underworld_noodle_alley_block_24m",
            "cdi_brutalist_concrete_tenement_32m",
            "cdi_sawtooth_workshop_lofts_32m",
        ]

        corridor_transect_samples: list[dict[str, Any]] = []
        for bi, by in enumerate(bay_ys):
            # Leave clean 10 m cross-street slots at Y=544, 360, 176 (skip placing buildings right on top of cross-streets!)
            if any(abs(by - cy_s) < 15.0 for cy_s in (544.0, 360.0, 176.0)):
                continue
            ns = self.micro_field.sample(cx, by)
            bp = self.micro_field.building_profile(ns)
            pp = self.micro_field.pathway_profile(ns)
            lp = self.micro_field.prop_and_lighting_profile(ns)
            ip = self.micro_field.interior_profile(ns, 18.0, 18.0)

            corridor_transect_samples.append({
                "bay": bi, "x": cx, "y": round(by, 1),
                "wealth": round(ns.wealth, 3), "seediness": round(ns.seediness, 3),
                "industrial_density": round(ns.industrial_density, 3),
                "macro_role": ns.macro_role, "neighborhood_name": ns.neighborhood_name,
                "building_tier": bp.tier_label, "walkway_style": pp.elevated_walkway_style,
                "prop_tier": lp.prop_tier, "interior_archetype": ip.interior_archetype_label,
            })

            # --- A. RICH CIVIC PLAZA & UPSCALE AVENUE BAYS (wealth >= 0.72) ---
            if ns.wealth >= 0.72:
                # Tightly framed 18 m civic avenue/plaza (`hw = 22.5` -> inner solid building walls at `dx = ±9.0 m`!)
                hw = 22.5
                if bi == 0:
                    # Enterable Luxury Hotel Lobby West + Civic Data Archive East + deep back-row blocks behind them!
                    self.enterable_placer.place_variant(
                        self, cx - 20.0, by, surf_z, +90.0,
                        district=dist, theme="concord_pristine",
                        archetype_ids=["cdi2_interior_luxury_hotel_lobby_20m"],
                        ring=2, band="band1_core", key_override="v10_belvedere_luxury_hotel",
                        add_portal_npc=True, add_interior_light=True, reserve_occ_radius=12.0,
                    )
                    self.enterable_placer.place_variant(
                        self, cx + 20.5, by, surf_z, -90.0,
                        district=dist, theme="concord_pristine",
                        archetype_ids=["cdi3_interior_civic_data_archive_library_22m"],
                        ring=2, band="band1_core", key_override="v10_belvedere_civic_archive",
                        add_portal_npc=True, add_interior_light=True, reserve_occ_radius=12.0,
                    )
                    # Richly landscaped Belvedere Civic Plaza (tiered marble fountain, reflection basins, olive trees, flowerbeds, cafe patios!)
                    _p(-2.6, by + 4.0, surf_z, "mkhs_tiered_marble_fountain_6m", 0.0, palette="arden_civic_limestone")
                    _p(-2.6, by - 6.0, surf_z, "mkhs_reflecting_pool_jet_basin_4m", 0.0, palette="arden_civic_limestone")
                    _p(-2.6, by + 13.0, surf_z, "mkhs_reflecting_pool_jet_basin_4m", 0.0, palette="arden_civic_limestone")
                    for sgn_f in (-1.0, +1.0):
                        tx_f = -8.2 if sgn_f < 0 else +8.6
                        _p(tx_f, by + 10.0, surf_z, "mkhs_sculpted_olive_tree_planter_3m", sgn_f * 35.0, palette="arden_civic_limestone")
                        _p(tx_f, by - 4.0, surf_z, "mkhs_sculpted_olive_tree_planter_3m", -sgn_f * 25.0, palette="arden_civic_limestone")
                        _p(tx_f, by + 3.0, surf_z, "mkst_cafe_bistro_patio_set_3m", sgn_f * 15.0, palette="arden_civic_limestone")
                        _p(tx_f, by - 12.0, surf_z, "mkst_terraced_flowerbed_divider_6m", 90.0, palette="arden_civic_limestone")
                        _p(tx_f, by + 16.0, surf_z, "mkst_tall_civic_streetlamp_7m", 0.0, palette="arden_civic_limestone")
                else:
                    # Tall solid multi-story facades framing Belvedere Plaza tightly (`dx = ±22.0`, height 25-45 m -> inner wall at ±9.2 m!)
                    w_pid = "cdi3_high_society_embassy_pavilion_32m" if bi == 1 else rich_west_cycle[bi % len(rich_west_cycle)]
                    e_pid = "cdi2_artdeco_residential_crescent_32m" if bi == 1 else rich_east_cycle[bi % len(rich_east_cycle)]
                    _p(-hw, by, surf_z, w_pid, +90.0, scale=0.96, palette="arden_civic_limestone", is_building=True, building_weight=3)
                    _p(+hw, by, surf_z, e_pid, -90.0, scale=0.96, palette="arden_civic_slate_tower", is_building=True, building_weight=3)
                    if bi == 1:
                        # V11 WALL-ANCHORED GLASS SKYBRIDGE (`Y = 637` -> `dx = -12, -4, +4, +12`, total 32 m span ->
                        # penetrates >= 3.2 m SOLIDLY into BOTH tall flanking buildings at `dx = ±22.5`! ZERO standalone pillars!!)
                        for sx in (-12.0, -4.0, +4.0, +12.0):
                            _p(sx, by - 2.0, surf_z + 6.80, "mkvm_enclosed_glass_skybridge_8m", 0.0, palette="arden_civic_slate_tower")
                        # Rich landscaped sidewalk garden flanking the continuous `T2_West_Harbor_Loop` flush tram rail (`dx = +3.0`)!
                        _p(-6.8, by + 8.0, surf_z, "mkhs_luxury_terrace_pergola_6m", 90.0, palette="arden_civic_limestone")
                        _p(-6.6, by + 8.0, surf_z, "mkst_cafe_bistro_patio_set_3m", 15.0, palette="arden_civic_limestone")
                        _p(-6.5, by - 12.0, surf_z, "mkhs_sculpted_olive_tree_planter_3m", 20.0, palette="arden_civic_limestone")
                        _p(-3.2, by - 18.0, surf_z, "mkhs_reflecting_pool_jet_basin_4m", 0.0, palette="arden_civic_limestone")
                        _p(-6.8, by - 22.0, surf_z, "mkst_terraced_flowerbed_divider_6m", 90.0, palette="arden_civic_limestone")
                        _p(+8.2, by - 14.0, surf_z, "mkhs_sculpted_olive_tree_planter_3m", -20.0, palette="arden_civic_limestone")
                        _p(-7.2, by - 28.0, surf_z, "mkst_neighborhood_holo_map_kiosk_3m", 45.0, palette="arden_civic_limestone")
                        _p(+8.2, by - 24.0, surf_z, "mkst_tall_civic_streetlamp_7m", 0.0, palette="arden_civic_limestone")
                        self.walk_paths.append({
                            "name": "v10_belvedere_glass_skybridge", "closed": False, "layer": LAYER_SKYPATH,
                            "vertical_kind": "enclosed_skybridge", "width_m": 4.2, "covered": True, "district": dist,
                            "points": [[round(cx - 12.0, 2), round(by - 2.0, 2), round(surf_z + 7.4, 2)], [round(cx + 12.0, 2), round(by - 2.0, 2), round(surf_z + 7.4, 2)]],
                        })
                    else:
                        _p(-6.5, by + 4.0, surf_z, "mkst_solar_shade_pergola_6m", 90.0, palette="arden_civic_limestone")
                        _p(-6.5, by - 6.0, surf_z, "mkst_cafe_bistro_patio_set_3m", 0.0, palette="arden_civic_limestone")
                        _p(-7.2, by - 14.0, surf_z, "mkst_tree_grate_planter_bed_4m", 0.0, palette="arden_civic_limestone")
                        _p(+8.2, by + 10.0, surf_z, "mkst_tree_grate_planter_bed_4m", 0.0, palette="arden_civic_limestone")
                # SECOND-ROW DEEP CITY BLOCK PACKING BEHIND BOTH FRONTAGE FACADES (`dx = ±53 m`, ZERO empty grey concrete behind!)
                _p(-53.0, by, surf_z, "urb_dense_midrise_row_48m" if bi % 2 == 0 else rich_east_cycle[bi % len(rich_east_cycle)], +90.0, scale=0.84 if bi % 2 == 0 else 0.98, palette="arden_civic_limestone", is_building=True, building_weight=4)
                _p(+53.0, by, surf_z, "urb_dense_midrise_row_48m" if bi % 2 == 1 else rich_west_cycle[bi % len(rich_west_cycle)], -90.0, scale=0.84 if bi % 2 == 1 else 0.98, palette="arden_civic_slate_tower", is_building=True, building_weight=4)
                # Dress the 5 m interior back-alley between Frontage (`±22.5`) and Back-Row (`±53`) with trees & sconces!
                _p(-37.5, by, surf_z, "mkhs_sculpted_olive_tree_planter_3m", 20.0, palette="arden_civic_limestone")
                _p(+37.5, by, surf_z, "mkst_tall_civic_streetlamp_7m", 0.0, palette="arden_civic_limestone")
                self.add_light("v10_rich_plaza", cx, by, surf_z + 7.2, list(lp.light_rgb), lp.light_lumens, 26.0)

            # --- B. SEAMLESS MID-TIER TRANSITION MARKET STREET BAYS (0.38 <= wealth < 0.72, ind < 0.65) ---
            elif ns.wealth >= 0.38 and ns.industrial_density < 0.65:
                hw = 19.5
                if bi == 5:
                    self.enterable_placer.place_variant(
                        self, cx - 18.0, by + 2.0, surf_z, +90.0,
                        district=dist, theme="neighborhood_cozy",
                        archetype_ids=["cdi2_interior_covered_market_bazaar_24m"],
                        ring=2, band="band1_core", key_override="v10_saffron_grand_bazaar",
                        add_portal_npc=True, add_interior_light=True, reserve_occ_radius=12.0,
                    )
                    self.enterable_placer.place_variant(
                        self, cx + 17.0, by - 2.0, surf_z, -90.0,
                        district=dist, theme="neighborhood_cozy",
                        archetype_ids=["cdi3_interior_corner_cafe_bakery_16m"],
                        ring=2, band="band1_core", key_override="v10_saffron_corner_cafe",
                        add_portal_npc=True, add_interior_light=True, reserve_occ_radius=10.0,
                    )
                elif bi == 7:
                    self.enterable_placer.place_variant(
                        self, cx - 17.0, by, surf_z, +90.0,
                        district=dist, theme="midtown_civic",
                        archetype_ids=["cdi_interior_tech_market_shop_16m"],
                        ring=2, band="band1_core", key_override="v10_saffron_tech_shop",
                        add_portal_npc=True, add_interior_light=True, reserve_occ_radius=10.0,
                    )
                    self.enterable_placer.place_variant(
                        self, cx + 17.5, by, surf_z, -90.0,
                        district=dist, theme="neighborhood_cozy",
                        archetype_ids=["cdi3_interior_walkin_apartment_block_18m"],
                        ring=2, band="band1_core", key_override="v10_saffron_apartments",
                        add_portal_npc=True, add_interior_light=True, reserve_occ_radius=10.0,
                    )
                else:
                    _p(-hw, by, surf_z, mid_west_cycle[bi % len(mid_west_cycle)], +90.0, scale=0.92, palette=bp.palette_primary, is_building=True, building_weight=3)
                    _p(+hw, by, surf_z, mid_east_cycle[bi % len(mid_east_cycle)], -90.0, scale=0.92, palette=bp.palette_secondary, is_building=True, building_weight=3)

                # SECOND-ROW DEEP CITY BLOCK PACKING BEHIND BOTH SIDES OF SAFFRON MARKET (`dx = ±50 m`!)
                _p(-50.5, by, surf_z, mid_east_cycle[(bi + 1) % len(mid_east_cycle)], +90.0, scale=0.98, palette=bp.palette_secondary, is_building=True, building_weight=3)
                _p(+50.5, by, surf_z, mid_west_cycle[(bi + 2) % len(mid_west_cycle)], -90.0, scale=0.98, palette=bp.palette_primary, is_building=True, building_weight=3)
                # Dress market sidewalk flanking the continuous tram rail (`dx = +3.0`)
                _p(-6.2, by + 8.0, surf_z, "mkst_solar_shade_pergola_6m", 90.0, palette="arden_civic_limestone")
                _p(-6.2, by - 8.0, surf_z, "mkf_catenary_awning_4m", 90.0, palette="arden_oldtown_maritime")
                _p(+8.0, by - 6.0, surf_z, "mkst_street_food_synth_cart_3m", -90.0, palette="arden_civic_limestone")
                _p(-6.0, by + 15.0, surf_z, "mkst_tall_civic_streetlamp_7m", 0.0, palette="arden_civic_limestone")
                if ns.seediness >= 0.28:
                    _p(-2.5, by + 2.0, surf_z + 4.4, "mkvm_alley_overhead_lantern_span_6m", 0.0, palette="arden_oldtown_maritime")
                else:
                    _p(-6.5, by - 15.0, surf_z, "mkst_tree_grate_planter_bed_4m", 0.0, palette="arden_civic_limestone")
                self.add_light("v10_market_lamp", cx, by, surf_z + 5.8, list(lp.light_rgb), lp.light_lumens, 22.0)

            # --- C. POOR / HIGH-SEEDINESS UNDERWORLD ALLEY WARREN (seediness >= 0.62 & ind < 0.68) ---
            elif ns.industrial_density < 0.68:
                # Tight dense canyon (`dx = ±16.5`) backed by SOLID multi-row tenements (`dx = ±46 m` -> ZERO empty concrete behind!)
                hw = 16.5
                if bi == 12:
                    self.enterable_placer.place_variant(
                        self, cx - 14.5, by + 2.0, surf_z, +90.0,
                        district=dist, theme="underworld_grunge",
                        archetype_ids=["cdi3_interior_blackmarket_smuggler_den_18m"],
                        ring=2, band="band1_core", key_override="v10_cinderhook_smuggler_den",
                        add_portal_npc=True, add_interior_light=True, reserve_occ_radius=9.5,
                    )
                    self.enterable_placer.place_variant(
                        self, cx + 14.2, by - 3.0, surf_z, -90.0,
                        district=dist, theme="underworld_grunge",
                        archetype_ids=["cdi_interior_industrial_dive_diner_16m"],
                        ring=2, band="band1_core", key_override="v10_cinderhook_dive_diner",
                        add_portal_npc=True, add_interior_light=True, reserve_occ_radius=9.5,
                    )
                else:
                    _p(-hw, by, surf_z, seedy_west_cycle[bi % len(seedy_west_cycle)], +90.0, scale=0.90, palette="arden_shanty_working", is_building=True, building_weight=3)
                    _p(+hw, by, surf_z, seedy_east_cycle[bi % len(seedy_east_cycle)], -90.0, scale=0.90, palette="arden_industrial_gritty", is_building=True, building_weight=3)

                # SECOND-ROW DEEP TENEMENT BLOCKS PACKING THE ENTIRE BLOCK DEPTH BEHIND THE ALLEY!
                _p(-46.5, by, surf_z, seedy_east_cycle[(bi + 1) % len(seedy_east_cycle)], +90.0, scale=0.96, palette="arden_shanty_working", is_building=True, building_weight=3)
                _p(+46.5, by, surf_z, seedy_west_cycle[(bi + 2) % len(seedy_west_cycle)], -90.0, scale=0.96, palette="arden_industrial_gritty", is_building=True, building_weight=3)
                # Gritty underworld street dressing keeping tram lane (`dx = +3.0`) & west walkway clear!
                _p(-3.5, by + 10.0, surf_z, "mku_overhead_cable_festoon_6m", 0.0, palette="arden_shanty_working")
                _p(-2.5, by - 8.0, surf_z + 3.8, "mkvm_alley_overhead_lantern_span_6m", 0.0, palette="arden_shanty_working")
                _p(-5.0, by + 5.0, surf_z, "mku_tangled_pipe_manifold_4m", +90.0, palette="arden_industrial_gritty")
                _p(-4.8, by - 11.0, surf_z, "mku_alley_dumpster_compactor_3m", +90.0, palette="arden_shanty_working")
                _p(-4.5, by - 2.0, surf_z + 2.8, "mku_vertical_neon_blade_sign_3m", +90.0, palette="arden_shanty_working")
                _p(-4.8, by + 14.0, surf_z, "mku_blackmarket_stall_canopy_4m", +90.0, palette="arden_shanty_working")
                if bi in (10, 11, 12, 13):
                    # Continuous west-wall steel-grate mezzanine catwalk weaving above Cinderhook alley (`dx = -5.6`, `+4.2 m`)!
                    for cy_w in (-12.0, -6.0, 0.0, +6.0, +12.0):
                        _p(-5.6, by + cy_w, surf_z + 3.24, "mkvm_open_mezzanine_catwalk_6m", +90.0, palette="arden_industrial_gritty")
                    _p(-6.8, by + 2.0, surf_z + 4.25, "mkvm_armored_service_door_intercom_3m", +90.0, palette="arden_industrial_gritty")
                    _p(-5.2, by - 4.0, surf_z + 4.8, "mku_hanging_cage_floodlight_2m", 0.0, palette="arden_industrial_gritty")
                    self.walk_paths.append({
                        "name": f"v10_cinderhook_west_mezz_{bi}", "closed": False, "layer": LAYER_MAINTENANCE,
                        "vertical_kind": "steel_grate_catwalk", "width_m": 2.4, "district": dist,
                        "points": [[round(cx - 5.6, 2), round(by - 15.0, 2), round(surf_z + 4.2, 2)], [round(cx - 5.6, 2), round(by + 15.0, 2), round(surf_z + 4.2, 2)]],
                    })
                if bi in (10, 13):
                    # Wall-docked industrial steel catwalk spanning solidly between west & east tenement walls!
                    for cx_cat in (-3.0, +3.0):
                        _p(cx_cat, by + 14.0, surf_z + 3.24, "mkvm_open_mezzanine_catwalk_6m", 0.0, palette="arden_industrial_gritty")
                    _p(-5.2, by + 9.0, surf_z, "mkvm_narrow_alley_stair_flight_4m", 0.0, palette="arden_industrial_gritty")
                    _p(-5.2, by + 12.2, surf_z + 1.80, "mkvm_narrow_alley_stair_flight_4m", 0.0, palette="arden_industrial_gritty")
                    self.walk_paths.append({
                        "name": f"v10_cinderhook_catwalk_{bi}", "closed": False, "layer": LAYER_MAINTENANCE,
                        "vertical_kind": "steel_grate_catwalk", "width_m": 2.4, "district": dist,
                        "points": [[round(cx - 5.6, 2), round(by + 14.0, 2), round(surf_z + 4.2, 2)], [round(cx + 5.6, 2), round(by + 14.0, 2), round(surf_z + 4.2, 2)]],
                    })
                    self.walk_paths.append({
                        "name": f"v10_cinderhook_catwalk_stair_{bi}", "closed": False, "layer": LAYER_VERTICAL,
                        "vertical_kind": "service_stair", "width_m": 2.4, "district": dist,
                        "points": [[round(cx - 5.2, 2), round(by + 7.5, 2), round(surf_z, 2)], [round(cx - 5.6, 2), round(by + 14.0, 2), round(surf_z + 4.2, 2)]],
                    })
                self.add_light("v10_seedy_neon", cx, by, surf_z + 4.6, list(lp.accent_light_rgb), lp.light_lumens, 18.0)

            # --- D. DENSE INDUSTRIAL FREIGHT & LOGISTICS BLOCKS (`industrial_density >= 0.68`) ---
            else:
                # V11 FIX: Replace sparse barren grey slabs with DENSE freight depots, silos, container stacks & gantries!
                if bi == 15:
                    self.enterable_placer.place_variant(
                        self, cx - 22.0, by, surf_z, +90.0,
                        district=dist, theme="foundry_industrial",
                        archetype_ids=["cdi2_interior_ship_parts_garage_20m"],
                        ring=2, band="band1_core", key_override="v10_westbasin_parts_garage",
                        add_portal_npc=True, add_interior_light=True, reserve_occ_radius=12.0,
                    )
                    _p(+25.0, by, surf_z, "cdi2_weathered_foundry_brewery_32m", -90.0, scale=0.92, palette="arden_industrial_gritty", is_building=True, building_weight=3)
                    _p(0.0, by - 10.0, surf_z, "rf3_straddle_gantry_crane_42m", 0.0, scale=0.92, palette="arden_industrial_gritty", is_building=True, building_weight=2)
                elif bi == 16:
                    _p(-26.0, by, surf_z, "rf3_cryo_tank_monolith_32m", 90.0, scale=0.94, palette="arden_industrial_gritty", is_building=True, building_weight=3)
                    _p(+26.0, by, surf_z, "cg1_automated_container_vault_44m", -90.0, scale=0.88, palette="arden_industrial_gritty", is_building=True, building_weight=3)
                    # Tucked hidden steel maintenance catwalk hugging west cryo-tank service wall (+3.8 m)
                    for cy_cat in (by + 12.0, by + 6.0, by, by - 6.0, by - 12.0):
                        _p(-12.5, cy_cat, surf_z + 2.84, "mkvm_open_mezzanine_catwalk_6m", +90.0, palette="arden_industrial_gritty")
                    _p(-10.0, by + 15.0, surf_z, "mkvm_narrow_alley_stair_flight_4m", 180.0, palette="arden_industrial_gritty")
                    _p(-10.0, by + 11.6, surf_z + 1.80, "mkvm_narrow_alley_stair_flight_4m", 180.0, palette="arden_industrial_gritty")
                    _p(-13.8, by + 2.0, surf_z + 3.85, "mkvm_armored_service_door_intercom_3m", +90.0, palette="arden_industrial_gritty")
                    _p(-14.5, by - 6.0, surf_z, "mku_tangled_pipe_manifold_4m", +90.0, palette="arden_industrial_gritty")
                    self.walk_paths.append({
                        "name": "v10_westbasin_hidden_catwalk", "closed": False, "layer": LAYER_MAINTENANCE,
                        "vertical_kind": "steel_grate_catwalk", "width_m": 2.4, "district": dist,
                        "points": [[round(cx - 12.5, 2), round(by + 14.0, 2), round(surf_z + 3.8, 2)], [round(cx - 12.5, 2), round(by - 14.0, 2), round(surf_z + 3.8, 2)]],
                    })
                else:
                    _p(-24.0, by + 2.0, surf_z, "rf3_ore_hopper_silo_24m", 0.0, scale=0.96, palette="arden_industrial_gritty", is_building=True, building_weight=2)
                    _p(+24.0, by + 2.0, surf_z, "cg1_sorting_warehouse_interior_44m" if bi % 2 == 0 else "cg1_cantilever_port_crane_48m", -90.0, scale=0.84, palette="arden_industrial_gritty", is_building=True, building_weight=2)
                    if bi == 17:
                        # Keep the dx=-12.5 West-Basin cryo-tank +3.8m service catwalk sightline & approach 100% clear!
                        _p(-15.5, by - 4.0, surf_z, "mku_tangled_pipe_manifold_4m", +90.0, palette="arden_industrial_gritty")
                        _p(-15.2, by - 10.0, surf_z, "mku_oil_drum_spill_cluster_2m", 20.0, palette="arden_industrial_gritty")
                        _p(-15.0, by - 15.0, surf_z, "mku_steam_vent_grate_2m", +90.0, palette="arden_industrial_gritty")
                        _p(-8.0, by - 12.0, surf_z, "mkf_cable_reel_and_hoses", 35.0, palette="arden_industrial_gritty")
                    else:
                        _p(-11.0, by - 10.0, surf_z, "rf3_container_stack_block_16m", 0.0, palette="arden_industrial_gritty", is_building=True, building_weight=2)
                    _p(+12.0, by - 12.0, surf_z, "cg1_iso_freight_pod_cluster_16m", 15.0, palette="arden_industrial_gritty")
                # SECOND-ROW DENSE WAREHOUSE / CONTAINER DEPOT PACKING BEHIND BOTH SIDES (`dx = ±54 m`!)
                _p(-54.0, by, surf_z, "cg1_automated_container_vault_44m" if bi % 2 == 0 else "cdi2_weathered_foundry_brewery_32m", +90.0, scale=0.86, palette="arden_industrial_gritty", is_building=True, building_weight=3)
                _p(+54.0, by, surf_z, "rf3_cryo_tank_monolith_32m" if bi % 2 == 0 else "cdi_sawtooth_workshop_lofts_32m", -90.0, scale=0.92, palette="arden_industrial_gritty", is_building=True, building_weight=3)
                self.add_light("v10_ind_flood", cx, by, surf_z + 8.5, list(lp.light_rgb), lp.light_lumens, 32.0)

        # 5. Continuous 645 m Walkable Corridor Spine (`100%` BFS-connected!)
        self.walk_paths.append({
            "name": "v10_gradient_corridor_spine",
            "closed": False,
            "layer": LAYER_GROUND,
            "vertical_kind": "corridor_spine",
            "width_m": 10.0,
            "district": dist,
            "points": [[round(cx, 2), round(by, 2), round(surf_z, 2)] for by in bay_ys],
        })

        # 6. Record exact curated V10 Neighborhood Showcase Anchors for Cycles OptiX rendering & manifest audit!
        def _anchor_entry(key: str, ax: float, ay: float, yaw_deg: float, desc: str) -> dict[str, Any]:
            s = self.micro_field.sample(ax, ay)
            return {
                "key": key,
                "origin": [round(ax, 2), round(ay, 2)],
                "yaw_deg": yaw_deg,
                "surf_z": round(surf_z, 2),
                "district": dist,
                "neighborhood_name": s.neighborhood_name,
                "macro_role": s.macro_role,
                "wealth": round(s.wealth, 3),
                "seediness": round(s.seediness, 3),
                "industrial_density": round(s.industrial_density, 3),
                "civic_openness": round(s.civic_openness, 3),
                "foot_traffic": round(s.foot_traffic, 3),
                "desc": desc,
            }

        self.v10_neighborhood_anchors = {
            "rich_civic_plaza": _anchor_entry(
                "rich_civic_plaza", cx, 650.0, 0.0,
                "Belvedere Civic Plaza — High-Wealth Civic & Luxury Shopping Neighborhood (marble fountain, glass skybridge, clean tram, ZERO rusty clutter)",
            ),
            "midtier_transition_market": _anchor_entry(
                "midtier_transition_market", cx, 468.0, 0.0,
                "Saffron Terrace Market — Seamless Gradient Transition Street (warm mid-rise living & local bazaar bridging upscale plaza and working alleys)",
            ),
            "seedy_underworld_warren": _anchor_entry(
                "seedy_underworld_warren", cx, 252.0, 0.0,
                "Cinderhook Alley Warren — Poor / High-Seediness Underworld Neighborhood (narrow tangled alleys, pipes, neon signs, black-market den, ZERO luxury towers)",
            ),
            "sparse_industrial_yard": _anchor_entry(
                "sparse_industrial_yard", cx, 66.0, 0.0,
                "West-Basin Freight Yard — High-Industrial-Density Infrastructure Zone (wide open concrete yard, cranes, cryo tanks & hidden steel service catwalk)",
            ),
            "gradient_aerial_corridor": {
                "origin": [round(cx, 2), 342.0],
                "north_end": [round(cx, 2), 680.0],
                "south_end": [round(cx, 2), 15.0],
                "surf_z": round(surf_z, 2),
                "length_m": 665.0,
                "district": dist,
                "transect_samples": corridor_transect_samples,
            },
        }

    # -----------------------------------------------------------------------
    # PHASE D (V11): TRUE DENSE MULTI-BUILDING CITY BLOCKS + 12 m HUMAN-SCALE STREETS
    #   Replaces 224 m sparse superblocks & barren 48 m slabs with real `96 × 48 m`
    #   urban city blocks separated on ALL FOUR SIDES by crisp `12 m` `urb_side_street_24m`
    #   pedestrian streets (`BLOCK_X_PITCH = 108 m`, `BLOCK_Y_PITCH = 60 m`) + dense
    #   4-to-6 building parcel packing (`>= 62–78%` built footprint!) driven smoothly by
    #   our 132-cell C∞ `MicroNeighborhoodField`!
    # -----------------------------------------------------------------------
    def build_multi_angle_urban_cores(self) -> None:
        p = self.profile

        if p.tier == "capital":
            grid_specs = [
                ("d1_crescent_capitol", CAPITOL_ORIGIN, CAPITOL_YAW, -960.0, +960.0, -140.0, +1180.0, "civic_capitol"),
                ("d1_crescent_capitol", (480.0, 480.0), -8.0, -200.0, +680.0, -280.0, +920.0, "civic_capitol"),
                ("d1_crescent_capitol", (-540.0, 340.0), +12.0, -640.0, +240.0, -280.0, +1060.0, "civic_capitol"),
                ("d2_west_harbor_ridge", (-1480.0, 440.0), -19.0, -1180.0, +920.0, -760.0, +1040.0, "civic_midtown"),
                ("d4_east_estuary_starport_foundry", (1660.0, 120.0), +21.0, -620.0, +1160.0, -540.0, +1080.0, "foundry"),
                ("d4_east_estuary_starport_foundry", (2120.0, -180.0), -22.0, -620.0, +920.0, -520.0, +980.0, "foundry"),
                ("d5_upper_river_valley_town", (1860.0, 2120.0), +28.0, -960.0, +960.0, -720.0, +880.0, "valley_town"),
                ("d6_west_ridge_research_suburb", (-2780.0, 1340.0), -16.0, -840.0, +840.0, -620.0, +680.0, "alpine_research"),
                ("d7_far_west_cove_maritime", (-4120.0, -260.0), +34.0, -860.0, +860.0, -560.0, +680.0, "cove_maritime"),
                ("d8_far_east_refinery_peninsula", (3760.0, -640.0), -24.0, -840.0, +840.0, -440.0, +840.0, "refinery"),
            ]
        else:
            grid_specs = [("d1_crescent_capitol", CAPITOL_ORIGIN, CAPITOL_YAW, -p.ring3_radius_x, p.ring3_radius_x, -60.0, p.ring3_max_y, "civic_capitol")]

        BLOCK_X_PITCH = 108.0  # 12 m street + two 48 m parcels = 96 m city block length!
        BLOCK_Y_PITCH = 60.0   # 12 m cross-street + 48 m city block depth!

        # V12 In-Place Surgical Fix #1: Clean Voronoi Ownership Partitioning among `grid_specs`
        # sharing the same `dist_id` (`d1` +6°/-8°/+12° and `d4` +21°/-22°)!
        # Keeps 100% of Port Meridian's beloved dense blocks, skyscrapers, and multi-angle grids,
        # while GUARANTEEING two grids never overlap or delete each other's street segments!
        same_dist_origins: dict[str, list[tuple[int, float, float]]] = {}
        for _si, _gs in enumerate(grid_specs):
            same_dist_origins.setdefault(_gs[0], []).append((_si, float(_gs[1][0]), float(_gs[1][1])))

        def _owns_grid_spec(wx_q: float, wy_q: float, dist_q: str, spec_idx_q: int, margin_m: float = 6.0) -> bool:
            peers = same_dist_origins.get(dist_q, ())
            if len(peers) <= 1:
                return True
            my_ox, my_oy = float(grid_specs[spec_idx_q][1][0]), float(grid_specs[spec_idx_q][1][1])
            my_d = math.hypot(wx_q - my_ox, wy_q - my_oy)
            for oi, ox, oy in peers:
                if oi == spec_idx_q:
                    continue
                if math.hypot(wx_q - ox, wy_q - oy) + margin_m < my_d:
                    return False
            return True

        # Build an exact 2D SAT OBB index of ALL already-placed hero buildings, boulevards, transit hubs,
        # and landing pads so streets & intersections test real geometry instead of bloated circular `occ`
        # force-fields (fixes mid-street Swiss-cheese gaps like Panel 1's missing 48 m EW road!).
        pre_bounds = {
            pid: (self.cat.get(pid)["bounds_min"], self.cat.get(pid)["bounds_max"])
            for pid in self._block_part_ids
        }
        pre_core_obb_idx, _ = build_exact_city_obb_index(self.instances, self._block_part_ids, pre_bounds)
        for pd in self.pads:
            c_pd = pd.get("centre") or [0.0, 0.0, 0.0]
            sz_pd = pd.get("size_m") or [40.0, 40.0]
            pr = 0.5 * max(float(sz_pd[0]), float(sz_pd[1])) + 4.0
            pre_core_obb_idx.add(_make_obb(float(c_pd[0]), float(c_pd[1]), pr, pr, 0.0, 0.0, "plaza"))

        for spec_idx, (dist_id, orig, yaw_deg, lx0, lx1, ly0, ly1, style) in enumerate(grid_specs):
            bx0, bx1 = int(math.floor(lx0 / BLOCK_X_PITCH)), int(math.ceil(lx1 / BLOCK_X_PITCH))
            by0, by1 = int(math.floor(ly0 / BLOCK_Y_PITCH)), int(math.ceil(ly1 / BLOCK_Y_PITCH))
            prof_style = DISTRICT_STYLE_PROFILES.get(style, DISTRICT_STYLE_PROFILES["civic_midtown"])
            grid_lot_map: dict[tuple[int, int], tuple[float, float, float]] = {}
            plaza_budget_used = 0
            plaza_budget_max = 3 if dist_id in ("d1_crescent_capitol", "d2_west_harbor_ridge") else 1

            # 1. Pre-evaluate which `(bx_i, by_i)` city blocks have REAL buildable parcels owned by THIS grid!
            active_blocks: set[tuple[int, int]] = set()
            for by_i in range(by0, by1 + 1):
                ly_b = by_i * BLOCK_Y_PITCH + 30.0
                if ly_b < ly0 or ly_b > ly1:
                    continue
                for bx_i in range(bx0, bx1 + 1):
                    for sub_x in (0, 1):
                        lx_b = bx_i * BLOCK_X_PITCH + 30.0 + sub_x * 48.0
                        if lx_b < lx0 or lx_b > lx1:
                            continue
                        wx_b, wy_b = local_to_world(lx_b, ly_b, orig, yaw_deg)
                        if is_water(wx_b, wy_b, shore_margin=24.0, river_margin=28.0):
                            continue
                        if meridian_natural_terrain_z(wx_b, wy_b) < 2.2:
                            continue
                        if in_capitol_hero_zone(wx_b, wy_b) or in_east_starport_apron(wx_b, wy_b):
                            continue
                        if dominant_district(wx_b, wy_b)[0] != dist_id:
                            continue
                        if not _owns_grid_spec(wx_b, wy_b, dist_id, spec_idx, margin_m=8.0):
                            continue
                        if urban_density(wx_b, wy_b) < 0.50:
                            continue
                        cx0, cx1, cy0, cy1 = self._v10_corridor_box
                        if cx0 <= wx_b <= cx1 and cy0 <= wy_b <= cy1:
                            continue
                        active_blocks.add((bx_i, by_i))
                        break

            # 2. Human-Scale 12 m Pedestrian Streets (`urb_side_street_24m`) & Topology-Aware
            #    Seamless Intersections (`urb_side_street_cross/t/corner/straight/cap_12m`)!
            def _valid_street_pt(sx_w: float, sy_w: float) -> bool:
                if is_water(sx_w, sy_w, shore_margin=22.0, river_margin=26.0):
                    return False
                if meridian_natural_terrain_z(sx_w, sy_w) < 2.2:
                    return False
                if in_capitol_hero_zone(sx_w, sy_w) or in_east_starport_apron(sx_w, sy_w):
                    return False
                cx0, cx1, cy0, cy1 = self._v10_corridor_box
                if cx0 - 6.0 <= sx_w <= cx1 + 6.0 and cy0 - 6.0 <= sy_w <= cy1 + 6.0:
                    return False
                if dominant_district(sx_w, sy_w)[0] != dist_id:
                    return False
                if not _owns_grid_spec(sx_w, sy_w, dist_id, spec_idx, margin_m=2.0):
                    return False
                if urban_density(sx_w, sy_w) < 0.48:
                    return False
                return True

            def _place_and_dress_12m_street(
                px: float, py: float, syaw: float, seg_hash: int,
                *, pz_override: float | None = None, pitch_override: float | None = None,
            ) -> float:
                """Places a 12 m `urb_side_street_24m` segment snapped strictly to the Unified
                Height Snap-Grid (smooth continuous gradient ramp between adjacent intersection
                snap-heights, ZERO random mid-street cliffs!) + micro-neighborhood sidewalk life."""
                rad_s = math.radians(syaw)
                ux, uy = math.cos(rad_s), math.sin(rad_s)
                nx, ny = -uy, ux
                if pz_override is not None and pitch_override is not None:
                    pz = float(pz_override)
                    spitch = float(pitch_override)
                else:
                    za = meridian_terrace_z(px - ux * 11.5, py - uy * 11.5)
                    zb = meridian_terrace_z(px + ux * 11.5, py + uy * 11.5)
                    dz_s = zb - za
                    if 1.8 <= abs(dz_s) <= 5.0:
                        pz = 0.5 * (za + zb)
                        spitch = -math.degrees(math.atan2(dz_s, 24.0))
                    else:
                        pz = meridian_terrace_z(px, py)
                        spitch = 0.0
                ns_s = self.micro_field.sample(px, py)
                s_pal = "arden_industrial_gritty" if ns_s.industrial_density >= 0.62 else "arden_urban_street"
                ring_s = self._ring_of(px, py)
                self.place("urb_side_street_24m", px, py, pz, yaw=syaw, pitch=spitch, palette=s_pal, ring=ring_s, district=dist_id)
                self.occ.add(px, py, 6.0)

                # V11 Pass 4: High-contrast micro-neighborhood sidewalk life along ALL flat 12 m streets
                # (lateral ±4.3 m -> central 7.0 m walkable pedestrian lane stays 100% open & unobstructed!).
                if abs(spitch) < 1.0:
                    sz_prop = pz + 0.22
                    prop_pal = (
                        "arden_industrial_gritty"
                        if ns_s.industrial_density >= 0.58
                        else ("arden_shanty_working" if ns_s.seediness >= 0.48 else "arden_civic_limestone")
                    )
                    is_seedy_or_ind = (ns_s.seediness >= 0.48 or ns_s.industrial_density >= 0.58) and ns_s.wealth <= 0.52
                    is_rich_civic = (
                        ns_s.wealth >= 0.70
                        and ns_s.seediness < 0.30
                        and ns_s.industrial_density < 0.40
                        and ns_s.macro_role != "market_bazaar"
                    )
                    if is_rich_civic:
                        p_l = (
                            "mkhs_sculpted_olive_tree_planter_3m",
                            "mkst_solar_shade_pergola_6m",
                            "mkst_cafe_bistro_patio_set_3m",
                            "mkf_civic_planter_bench_4m",
                            "mkst_tree_grate_planter_bed_4m",
                            "mkhs_brass_wayfinding_monolith_3m",
                        )[seg_hash % 6]
                        p_r = (
                            "mkst_terraced_flowerbed_divider_6m",
                            "mkf_awning_membrane_civic_4m",
                            "mkhs_sculpted_olive_tree_planter_3m",
                            "mkst_cafe_bistro_patio_set_3m",
                            "mkf_civic_planter_bench_4m",
                            "mkst_neighborhood_holo_map_kiosk_3m",
                        )[(seg_hash + 2) % 6]
                        self.place(p_l, px + nx * 4.3 - ux * 5.0, py + ny * 4.3 - uy * 5.0, sz_prop, yaw=syaw, scale=0.92, palette=prop_pal, ring=ring_s, district=dist_id)
                        self.place(p_r, px - nx * 4.3 + ux * 5.0, py - ny * 4.3 + uy * 5.0, sz_prop, yaw=(syaw + 180.0) % 360.0, scale=0.92, palette=prop_pal, ring=ring_s, district=dist_id)
                        if seg_hash % 6 == 0:
                            self.place("mkhs_illuminated_arch_portal_4m", px + nx * 4.5 + ux * 5.5, py + ny * 4.5 + uy * 5.5, sz_prop, yaw=syaw, scale=0.90, palette=prop_pal, ring=ring_s, district=dist_id)
                        elif seg_hash % 6 == 3:
                            self.place("mkst_rain_shelter_walkway_canopy_8m", px - nx * 4.6 - ux * 5.0, py - ny * 4.6 - uy * 5.0, sz_prop, yaw=(syaw + 180.0) % 360.0, scale=0.88, palette=prop_pal, ring=ring_s, district=dist_id)
                    elif is_seedy_or_ind:
                        if ns_s.industrial_density >= 0.62:
                            p_l = (
                                "mku_oil_drum_spill_cluster_2m",
                                "mku_salvaged_generator_skid_3m",
                                "mku_tangled_pipe_manifold_4m",
                                "mkvm_alley_crate_barrel_alcove_3m",
                                "mkf_strapped_cargo_cluster",
                                "mku_battered_concrete_bollard_row_4m",
                            )[seg_hash % 6]
                            p_r = (
                                "mku_steam_vent_grate_2m",
                                "mku_alley_dumpster_compactor_3m",
                                "mku_exposed_breaker_bank_2m",
                                "mkf_cable_reel_and_hoses",
                                "mku_metal_milk_crate_stack_1m",
                                "mku_corrugated_alley_awning_4m",
                            )[(seg_hash + 2) % 6]
                        else:
                            p_l = (
                                "mku_blackmarket_stall_canopy_4m",
                                "mku_noodle_bar_counter_4m",
                                "mku_corrugated_alley_awning_4m",
                                "mku_grimy_vending_kiosk_2m",
                                "mkvm_alley_crate_barrel_alcove_3m",
                                "mku_oil_drum_spill_cluster_2m",
                            )[seg_hash % 6]
                            p_r = (
                                "mku_alley_dumpster_compactor_3m",
                                "mku_tangled_pipe_manifold_4m",
                                "mku_worn_holo_menu_board_2m",
                                "mku_steam_vent_grate_2m",
                                "mku_metal_milk_crate_stack_1m",
                                "mku_chained_roll_shutter_4m",
                            )[(seg_hash + 2) % 6]
                        self.place(p_l, px + nx * 4.35 - ux * 5.0, py + ny * 4.35 - uy * 5.0, sz_prop, yaw=syaw, scale=0.94, palette=prop_pal, ring=ring_s, district=dist_id)
                        self.place(p_r, px - nx * 4.35 + ux * 5.0, py - ny * 4.35 + uy * 5.0, sz_prop, yaw=(syaw + 180.0) % 360.0, scale=0.94, palette=prop_pal, ring=ring_s, district=dist_id)
                        if seg_hash % 2 == 0:
                            wall_side = -1.0 if (seg_hash % 4 == 0) else 1.0
                            wall_yaw = (syaw + (90.0 if wall_side < 0 else 270.0)) % 360.0
                            wall_pid = (
                                "mku_dripping_condenser_unit_2m"
                                if (ns_s.industrial_density >= 0.68 and seg_hash % 4 == 0)
                                else ("mku_flicker_noodle_sign_2m" if (ns_s.seediness >= 0.56 and seg_hash % 4 == 2) else "mku_vertical_neon_blade_sign_3m")
                            )
                            self.place(wall_pid, px + nx * (5.0 * wall_side), py + ny * (5.0 * wall_side), sz_prop + 3.2, yaw=wall_yaw, palette=prop_pal, ring=ring_s, district=dist_id)
                        if seg_hash % 3 == 0:
                            if ns_s.industrial_density >= 0.62 or seg_hash % 6 == 0:
                                self.place("mku_overhead_cable_festoon_6m", px, py, sz_prop + 3.6, yaw=(syaw + 90.0) % 360.0, scale=1.65, palette=prop_pal, ring=ring_s, district=dist_id)
                                self.place("mku_hanging_cage_floodlight_2m", px + ux * 2.5, py + uy * 2.5, sz_prop + 4.3, yaw=syaw, palette="arden_industrial_gritty", ring=ring_s, district=dist_id)
                            else:
                                self.place("mkvm_alley_overhead_lantern_span_6m", px, py, sz_prop + 4.4, yaw=(syaw + 90.0) % 360.0, scale=1.45, palette=prop_pal, ring=ring_s, district=dist_id)
                    else:
                        p_l = (
                            "mkst_street_food_synth_cart_3m",
                            "mkf_street_kiosk_counter_4m",
                            "mkf_catenary_awning_4m",
                            "mkst_cafe_bistro_patio_set_3m",
                            "mkst_tree_grate_planter_bed_4m",
                            "mkst_neighborhood_holo_map_kiosk_3m",
                        )[seg_hash % 6]
                        p_r = (
                            "mkst_solar_shade_pergola_6m",
                            "mkf_civic_planter_bench_4m",
                            "mkf_catenary_awning_4m",
                            "mkst_cafe_bistro_patio_set_3m",
                            "mkhs_sculpted_olive_tree_planter_3m",
                            "mkst_public_comm_booth_pod_3m",
                        )[(seg_hash + 2) % 6]
                        self.place(p_l, px + nx * 4.25 - ux * 4.8, py + ny * 4.25 - uy * 4.8, sz_prop, yaw=syaw, scale=0.92, palette=prop_pal, ring=ring_s, district=dist_id)
                        self.place(p_r, px - nx * 4.25 + ux * 4.8, py - ny * 4.25 + uy * 4.8, sz_prop, yaw=(syaw + 180.0) % 360.0, scale=0.92, palette=prop_pal, ring=ring_s, district=dist_id)
                        if seg_hash % 3 == 0:
                            self.place("mkvm_alley_overhead_lantern_span_6m", px, py, sz_prop + 4.5, yaw=(syaw + 90.0) % 360.0, scale=1.45, palette=prop_pal, ring=ring_s, district=dist_id)
                return pz

            # V12 Unified Height Snap-Grid Solver for this district grid:
            # 1) Snap every active grid intersection `(bx_i, by_i)` to the `4.0 m` architectural elevation grid.
            # 2) Relax adjacent intersections so NO two connected intersections EVER differ by > 4.0 m
            #    (ZERO 8-12 m cliffs slamming across streets, ZERO buildings on giant grey pedestals!).
            # 3) Every street smoothly interpolates linearly between its two endpoint intersection snap-heights,
            #    and every block parcel sits cleanly flush with its own bounding streets!
            active_nodes: set[tuple[int, int]] = set()
            for bx_b, by_b in active_blocks:
                active_nodes.add((bx_b, by_b))
                active_nodes.add((bx_b + 1, by_b))
                active_nodes.add((bx_b, by_b + 1))
                active_nodes.add((bx_b + 1, by_b + 1))

            raw_node_z: dict[tuple[int, int], float] = {}
            node_z_map: dict[tuple[int, int], float] = {}
            for bx_n, by_n in active_nodes:
                wx_n, wy_n = local_to_world(bx_n * BLOCK_X_PITCH, by_n * BLOCK_Y_PITCH, orig, yaw_deg)
                raw_z = meridian_terrace_z(wx_n, wy_n)
                # Quantize cleanly to 4.0 m snap-grid (`3.2, 7.2, 11.2, ...`)
                k_tier = max(0, int(round((raw_z - 3.2) / 4.0)))
                z_snap = round(3.2 + k_tier * 4.0, 2)
                raw_node_z[(bx_n, by_n)] = z_snap
                node_z_map[(bx_n, by_n)] = z_snap

            # Terrain-safe upward-bounded smoothing (`raw_z <= node_z <= raw_z + 4.0 m`):
            # Smooths any single >= 8 m cliff step cleanly onto the 4 m snap-grid while NEVER
            # pushing a street underground below natural terrain!
            for _relax in range(4):
                changed_z = False
                for (bx_n, by_n) in sorted(node_z_map.keys()):
                    z_cur = node_z_map[(bx_n, by_n)]
                    z_max_allowed = raw_node_z[(bx_n, by_n)] + 4.0
                    if z_cur >= z_max_allowed - 0.05:
                        continue
                    for dx_n, dy_n in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nb_k = (bx_n + dx_n, by_n + dy_n)
                        if nb_k not in node_z_map:
                            continue
                        if node_z_map[nb_k] - z_cur > 4.05:
                            node_z_map[(bx_n, by_n)] = round(min(z_max_allowed, z_cur + 4.0), 2)
                            changed_z = True
                            break
                if not changed_z:
                    break

            # V12 Surgical Fix #2: Place street segments FIRST along the smooth Unified Height Snap-Grid,
            # track EXACT placed cardinal arms at every grid node `(bx_i, by_i)`, then stamp exact-match
            # `UrbanStreetKit` intersections (`urb_side_street_cross/t/corner/straight/cap_12m`) at `node_z_map`!
            ew_placed: dict[tuple[int, int], set[int]] = {}  # (bx_i, by_i) -> set of placed si in {0,1,2,3}
            ns_placed: dict[tuple[int, int], set[int]] = {}  # (bx_i, by_i) -> set of placed si in {0,1}

            for by_i in range(by0, by1 + 2):
                ay = by_i * BLOCK_Y_PITCH
                for bx_i in range(bx0, bx1 + 2):
                    ax = bx_i * BLOCK_X_PITCH

                    # East-West 12 m street segments ONLY along edges bordering at least one active city block!
                    # Tested against exact solid hero OBBs (NOT bloated circular `occ`!) and placed as
                    # clean unbroken spans (never chewing Swiss-cheese holes out of the middle of a street!).
                    if (bx_i, by_i) in active_blocks or (bx_i, by_i - 1) in active_blocks:
                        z_w = node_z_map.get((bx_i, by_i), meridian_terrace_z(*local_to_world(ax, ay, orig, yaw_deg)))
                        z_e = node_z_map.get((bx_i + 1, by_i), z_w)
                        dz_ew = z_e - z_w
                        ew_pitch = -math.degrees(math.atan2(dz_ew, 96.0)) if abs(dz_ew) >= 0.5 else 0.0
                        cand_ew: list[tuple[int, float, float, float]] = []
                        for si in range(4):
                            sx_l = ax + 18.0 + si * 24.0
                            px, py = local_to_world(sx_l, ay, orig, yaw_deg)
                            frac_ew = (si + 0.5) / 4.0
                            pz_seg = z_w + dz_ew * frac_ew
                            if not _valid_street_pt(px, py):
                                continue
                            if pre_core_obb_idx.overlaps_any(_make_obb(px, py, 11.4, 5.6, yaw_deg, pz_seg, "road"), pad=0.40):
                                continue
                            cand_ew.append((si, px, py, pz_seg))
                        # Atomic unbroken span rule: emit all 4 if clear; otherwise keep only a
                        # contiguous prefix/suffix of >= 2 segments anchored to a real intersection!
                        emit_ew: list[tuple[int, float, float, float]] = []
                        if len(cand_ew) == 4:
                            emit_ew = cand_ew
                        elif len(cand_ew) >= 2:
                            c_by_si = {t[0]: t for t in cand_ew}
                            pref = []
                            for k in (0, 1, 2, 3):
                                if k in c_by_si:
                                    pref.append(c_by_si[k])
                                else:
                                    break
                            suff = []
                            for k in (3, 2, 1, 0):
                                if k in c_by_si:
                                    suff.append(c_by_si[k])
                                else:
                                    break
                            if len(pref) >= 2:
                                emit_ew.extend(pref)
                            if len(suff) >= 2 and not any(t[0] in {x[0] for x in emit_ew} for t in suff):
                                emit_ew.extend(reversed(suff))
                        placed_si: set[int] = set()
                        for si, px, py, pz_seg in emit_ew:
                            pz = _place_and_dress_12m_street(
                                px, py, yaw_deg, abs(bx_i * 7 + by_i * 13 + si),
                                pz_override=pz_seg, pitch_override=ew_pitch,
                            )
                            pre_core_obb_idx.add(_make_obb(px, py, 11.4, 5.6, yaw_deg, pz_seg, "road"))
                            placed_si.add(si)
                            ns_s = self.micro_field.sample(px, py)
                            if si == 1 and (bx_i + by_i) % 2 == 0 and urban_density(px, py) >= 0.62:
                                self.v11_street_view_candidates.append({
                                    "kind": "street_ew", "district": dist_id, "style": style,
                                    "x": round(px, 1), "y": round(py, 1), "z": round(pz + 0.22, 2),
                                    "yaw_deg": round(yaw_deg % 360.0, 1),
                                    "wealth": round(ns_s.wealth, 3), "seediness": round(ns_s.seediness, 3),
                                    "industrial_density": round(ns_s.industrial_density, 3),
                                    "neighborhood": ns_s.neighborhood_name,
                                })
                        if placed_si:
                            ew_placed[(bx_i, by_i)] = placed_si

                    # North-South 12 m cross-street segments ONLY along edges bordering at least one active city block!
                    if (bx_i, by_i) in active_blocks or (bx_i - 1, by_i) in active_blocks:
                        z_s = node_z_map.get((bx_i, by_i), meridian_terrace_z(*local_to_world(ax, ay, orig, yaw_deg)))
                        z_n = node_z_map.get((bx_i, by_i + 1), z_s)
                        dz_ns = z_n - z_s
                        ns_pitch = -math.degrees(math.atan2(dz_ns, 48.0)) if abs(dz_ns) >= 0.5 else 0.0
                        ns_yaw = (yaw_deg + 90.0) % 360.0
                        cand_ns: list[tuple[int, float, float, float]] = []
                        for si in range(2):
                            sy_l = ay + 18.0 + si * 24.0
                            px, py = local_to_world(ax, sy_l, orig, yaw_deg)
                            frac_ns = (si + 0.5) / 2.0
                            pz_seg = z_s + dz_ns * frac_ns
                            if not _valid_street_pt(px, py):
                                continue
                            if pre_core_obb_idx.overlaps_any(_make_obb(px, py, 11.4, 5.6, ns_yaw, pz_seg, "road"), pad=0.40):
                                continue
                            cand_ns.append((si, px, py, pz_seg))
                        # Atomic unbroken NS span (both segments clear -> unbroken link between intersections!)
                        placed_si_n: set[int] = set()
                        if len(cand_ns) == 2:
                            for si, px, py, pz_seg in cand_ns:
                                pz = _place_and_dress_12m_street(
                                    px, py, ns_yaw, abs(bx_i * 11 + by_i * 5 + si),
                                    pz_override=pz_seg, pitch_override=ns_pitch,
                                )
                                pre_core_obb_idx.add(_make_obb(px, py, 11.4, 5.6, ns_yaw, pz_seg, "road"))
                                placed_si_n.add(si)
                                ns_s = self.micro_field.sample(px, py)
                                if si == 0 and (bx_i * 3 + by_i) % 3 == 0 and urban_density(px, py) >= 0.62:
                                    self.v11_street_view_candidates.append({
                                        "kind": "street_ns", "district": dist_id, "style": style,
                                        "x": round(px, 1), "y": round(py, 1), "z": round(pz + 0.22, 2),
                                        "yaw_deg": round(ns_yaw, 1),
                                        "wealth": round(ns_s.wealth, 3), "seediness": round(ns_s.seediness, 3),
                                        "industrial_density": round(ns_s.industrial_density, 3),
                                        "neighborhood": ns_s.neighborhood_name,
                                    })
                        if placed_si_n:
                            ns_placed[(bx_i, by_i)] = placed_si_n

            # Now place topology-matched `urb_side_street_*_12m` seamless intersections at EVERY active vertex!
            use_seamless_kit = "urb_side_street_cross_12m" in self.cat.parts
            for by_i in range(by0, by1 + 2):
                ay = by_i * BLOCK_Y_PITCH
                for bx_i in range(bx0, bx1 + 2):
                    ax = bx_i * BLOCK_X_PITCH
                    has_e = 0 in ew_placed.get((bx_i, by_i), ())
                    has_w = 3 in ew_placed.get((bx_i - 1, by_i), ())
                    has_n = 0 in ns_placed.get((bx_i, by_i), ())
                    has_s = 1 in ns_placed.get((bx_i, by_i - 1), ())
                    deg_arms = int(has_e) + int(has_w) + int(has_n) + int(has_s)
                    if deg_arms == 0:
                        continue
                    wx, wy = local_to_world(ax, ay, orig, yaw_deg)
                    az = node_z_map.get((bx_i, by_i), meridian_terrace_z(wx, wy))
                    if not _valid_street_pt(wx, wy):
                        continue
                    if pre_core_obb_idx.overlaps_any(_make_obb(wx, wy, 5.4, 5.4, yaw_deg, az, "road"), pad=0.35):
                        continue
                    pre_core_obb_idx.add(_make_obb(wx, wy, 5.4, 5.4, yaw_deg, az, "road"))
                    ns_s = self.micro_field.sample(wx, wy)
                    s_pal = "arden_industrial_gritty" if ns_s.industrial_density >= 0.62 else "arden_urban_street"
                    ring_i = self._ring_of(wx, wy)

                    if use_seamless_kit:
                        if deg_arms == 4:
                            inter_pid, ryaw = "urb_side_street_cross_12m", 0.0
                        elif deg_arms == 3:
                            # `urb_side_street_t_12m` open arms are {+X, -X, +Y} (closed on -Y)
                            if not has_s:
                                inter_pid, ryaw = "urb_side_street_t_12m", 0.0
                            elif not has_n:
                                inter_pid, ryaw = "urb_side_street_t_12m", 180.0
                            elif not has_w:
                                inter_pid, ryaw = "urb_side_street_t_12m", 270.0
                            else:
                                inter_pid, ryaw = "urb_side_street_t_12m", 90.0
                        elif deg_arms == 2:
                            if has_e and has_w:
                                inter_pid, ryaw = "urb_side_street_straight_12m", 0.0
                            elif has_n and has_s:
                                inter_pid, ryaw = "urb_side_street_straight_12m", 90.0
                            elif has_e and has_n:
                                inter_pid, ryaw = "urb_side_street_corner_12m", 0.0
                            elif has_n and has_w:
                                inter_pid, ryaw = "urb_side_street_corner_12m", 90.0
                            elif has_w and has_s:
                                inter_pid, ryaw = "urb_side_street_corner_12m", 180.0
                            else:
                                inter_pid, ryaw = "urb_side_street_corner_12m", 270.0
                        else:
                            # 1-arm terminus -> `urb_side_street_cap_12m` (open on -X)
                            if has_w:
                                inter_pid, ryaw = "urb_side_street_cap_12m", 0.0
                            elif has_s:
                                inter_pid, ryaw = "urb_side_street_cap_12m", 90.0
                            elif has_e:
                                inter_pid, ryaw = "urb_side_street_cap_12m", 180.0
                            else:
                                inter_pid, ryaw = "urb_side_street_cap_12m", 270.0
                        # Place at EXACT `z = az` (NO +0.22 m step! Matches `urb_side_street_24m` to the mm!)
                        self.place(
                            inter_pid, wx, wy, az, yaw=(yaw_deg + ryaw) % 360.0,
                            palette=s_pal, ring=ring_i, district=dist_id,
                        )
                        self.occ.add(wx, wy, 5.8)
                    else:
                        inter_pid = "gw_industrial_junction_16m" if ns_s.industrial_density >= 0.68 else "gw_paved_road_intersection_16m"
                        self.place(inter_pid, wx, wy, az + 0.22, yaw=yaw_deg, scale=0.76, palette=s_pal, ring=ring_i, district=dist_id)
                        self.occ.add(wx, wy, 6.2)

            # 2. Densely-Packed `48 × 48 m` City-Block Parcels (2 side-by-side per `96 × 48 m` block!)
            #    EVERY parcel packs 4–6 buildings (`>= 62–78%` built footprint) + winding alleys / pocket gardens!
            for by_i in range(by0, by1 + 1):
                ly = by_i * BLOCK_Y_PITCH + 30.0
                if ly < ly0 or ly > ly1:
                    continue
                for bx_i in range(bx0, bx1 + 1):
                    for sub_x in (0, 1):
                        lx = bx_i * BLOCK_X_PITCH + 30.0 + sub_x * 48.0
                        if lx < lx0 or lx > lx1:
                            continue
                        wx, wy = local_to_world(lx, ly, orig, yaw_deg)
                        if is_water(wx, wy, shore_margin=24.0, river_margin=28.0):
                            continue
                        if meridian_natural_terrain_z(wx, wy) < 2.2:
                            continue
                        if in_capitol_hero_zone(wx, wy) or in_east_starport_apron(wx, wy):
                            continue
                        if dominant_district(wx, wy)[0] != dist_id:
                            continue
                        if not _owns_grid_spec(wx, wy, dist_id, spec_idx, margin_m=6.0):
                            continue

                        d = urban_density(wx, wy)
                        if d < 0.50:
                            continue
                        band = "band1_core" if d >= 0.72 else "band2_inner"

                        if self.occ.overlaps(wx, wy, 20.0):
                            continue
                        cx0, cx1, cy0, cy1 = self._v10_corridor_box
                        if cx0 <= wx <= cx1 and cy0 <= wy <= cy1:
                            continue

                        clx, cly = world_to_local(wx, wy, CAPITOL_ORIGIN, CAPITOL_YAW)
                        if dist_id == "d1_crescent_capitol" and 80.0 <= clx <= 600.0 and -38.0 <= cly <= 38.0:
                            continue

                        # V12 Unified Height Snap-Grid: Snap every block parcel cleanly to its own
                        # bounding street heights (`node_z_map`) so ZERO buildings sit on giant 8 m grey pedestals!
                        z_sw = node_z_map.get((bx_i, by_i))
                        z_se = node_z_map.get((bx_i + 1, by_i))
                        z_nw = node_z_map.get((bx_i, by_i + 1))
                        z_ne = node_z_map.get((bx_i + 1, by_i + 1))
                        if z_sw is not None and z_se is not None and z_nw is not None and z_ne is not None:
                            # Sub-parcel 0 sits on West half (`0.75 W + 0.25 E`), Sub-parcel 1 sits on East half (`0.25 W + 0.75 E`)
                            w_west = 0.75 if sub_x == 0 else 0.25
                            z_avg = 0.5 * (z_sw * w_west + z_se * (1.0 - w_west) + z_nw * w_west + z_ne * (1.0 - w_west))
                            # Snap cleanly to 2.0 m architectural plinth steps (`3.2, 5.2, 7.2, ...`)
                            wz = round(3.2 + round((z_avg - 3.2) / 2.0) * 2.0, 2)
                        else:
                            wz = meridian_terrace_z(wx, wy)
                        ring = self._ring_of(wx, wy)
                        sh = abs(bx_i * 73 + by_i * 131 + sub_x * 29) % 100
                        alley_h = abs(bx_i * 19 + by_i * 37 + sub_x * 13) % 100

                        ns = self.micro_field.sample(wx, wy)
                        bprof = self.micro_field.building_profile(ns)
                        pprof = self.micro_field.pathway_profile(ns)
                        lprof = self.micro_field.prop_and_lighting_profile(ns)

                        self.occ.add(wx, wy, 21.0)
                        self.core_footprint_pts.setdefault(dist_id, []).append((wx, wy, wz))
                        grid_lot_map[(bx_i * 2 + sub_x, by_i)] = (wx, wy, wz)

                        in_shot2_cone = (dist_id == "d1_crescent_capitol" and 60.0 <= clx <= 320.0 and 0.0 <= cly <= 220.0)

                        if bprof.tier_label == "industrial_yard":
                            nb_alley_style = "foundry"
                        elif bprof.tier_label == "seedy_tenement":
                            nb_alley_style = "refinery"
                        elif bprof.tier_label == "research_campus":
                            nb_alley_style = "alpine_research"
                        elif bprof.tier_label == "luxury_flagship":
                            nb_alley_style = "civic_capitol"
                        elif ns.macro_role == "market_bazaar":
                            nb_alley_style = "valley_town"
                        elif bprof.tier_label == "working_mixed":
                            nb_alley_style = "cove_maritime"
                        else:
                            nb_alley_style = style

                        # A. ~26% of blocks -> Upgraded V11 4-Quadrant Dense Enterable Back-Alley Block (>= 68% built!)
                        dist_ents = self.enterable_placer.by_district.get(dist_id, 0)
                        dist_cap = 62 if dist_id in ("d1_crescent_capitol", "d2_west_harbor_ridge", "d4_east_estuary_starport_foundry") else (44 if dist_id in ("d5_upper_river_valley_town", "d7_far_west_cove_maritime") else 34)
                        base_alley = int(round(16 + 22 * pprof.back_alley_frequency))
                        alley_thresh = max(18, min(36, base_alley)) if dist_ents < dist_cap else max(8, int(round(6 + 12 * pprof.back_alley_frequency)))
                        # Record parcel center for city-block built-coverage audit (NO protruding beige 48 m plinth slabs!)
                        self.audited_block_parcels.append((wx, wy, yaw_deg))
                        is_hill_blk = (
                            z_sw is not None and z_se is not None and z_nw is not None and z_ne is not None
                            and (max(z_sw, z_se, z_nw, z_ne) - min(z_sw, z_se, z_nw, z_ne)) >= 3.5
                        )
                        if (not in_shot2_cone) and alley_h < alley_thresh and dist_ents < dist_cap:
                            self.alley_gen.build_walkable_alley_block(
                                self, self.enterable_placer,
                                wx, wy, wz, yaw_deg,
                                style=nb_alley_style, district=dist_id, ring=ring, band=band,
                                omit_block_plinth=True, variant_hash=sh,
                            )
                            if (bx_i + by_i) % 2 == 0:
                                self.v11_street_view_candidates.append({
                                    "kind": "block_interior_alley", "district": dist_id, "style": nb_alley_style,
                                    "x": round(wx, 1), "y": round(wy, 1), "z": round(wz + 0.22, 2),
                                    "yaw_deg": round(yaw_deg % 360.0, 1),
                                    "wealth": round(ns.wealth, 3), "seediness": round(ns.seediness, 3),
                                    "industrial_density": round(ns.industrial_density, 3),
                                    "neighborhood": ns.neighborhood_name,
                                })
                            continue

                        # B. Deliberate Richly-Landscaped Civic Pocket Plaza (strictly <= 3 per major district, civic_openness >= 0.78!)
                        want_plaza = (
                            plaza_budget_used < plaza_budget_max
                            and ns.civic_openness >= 0.78
                            and ns.wealth >= 0.70
                            and bprof.tier_label not in ("industrial_yard", "seedy_tenement")
                            and (sh == 7 or sh == 53)
                        )
                        if want_plaza:
                            plaza_budget_used += 1
                            self.landscaped_plaza_centers.append((wx, wy, 26.0))

                        # C. Universal Dense Multi-Building City Block Packer (>= 62–78% built, non-uniform alleys, 0 protruding beige slabs!)
                        res_blk = self.alley_gen.build_dense_packed_city_block(
                            self, wx, wy, wz, yaw_deg,
                            tier_label=bprof.tier_label,
                            district=dist_id,
                            palette_primary=bprof.palette_primary,
                            palette_secondary=bprof.palette_secondary,
                            plinth_palette=bprof.plinth_palette,
                            street_props=lprof.street_props,
                            hero_parts=bprof.part_ids,
                            tower_parts=bprof.tower_part_ids,
                            allow_luxury_towers=bprof.allow_luxury_towers,
                            height_multiplier=bprof.height_multiplier,
                            ring=ring, band=band,
                            variant_hash=sh,
                            is_civic_pocket_plaza=want_plaza,
                            in_sightline_cone=in_shot2_cone,
                            pathway_theme=pprof.pathway_theme,
                            omit_block_plinth=True,
                            is_hillside_block=is_hill_blk,
                        )
                        if ("alley" in res_blk["kind"]) and (bx_i + by_i) % 3 == 0:
                            self.v11_street_view_candidates.append({
                                "kind": "block_interior_alley", "district": dist_id, "style": nb_alley_style,
                                "x": round(wx, 1), "y": round(wy, 1), "z": round(wz + 0.22, 2),
                                "yaw_deg": round(yaw_deg % 360.0, 1),
                                "wealth": round(ns.wealth, 3), "seediness": round(ns.seediness, 3),
                                "industrial_density": round(ns.industrial_density, 3),
                                "neighborhood": ns.neighborhood_name,
                            })

            # 3. Connect INTRA-BLOCK stepped elevation terrace seams (`sub_x 0 <-> 1` inside same 96×48 m block)
            #    with `gw_stairs`/`gw_ramps` & escalator cascades — NEVER dumping perpendicular stair blocks across
            #    inter-block `12 m` streets (`W4` Pass 1 root-cause fix!!)!
            core_stair_count = 0
            for (gx, gy), (wx, wy, wz) in sorted(grid_lot_map.items()):
                if core_stair_count >= 12:
                    break
                if gx % 2 != 0:
                    continue
                for dx, dy in ((1, 0),):
                    nb = (gx + dx, gy + dy)
                    if nb not in grid_lot_map:
                        continue
                    nwx, nwy, nwz = grid_lot_map[nb]
                    dz = nwz - wz
                    if 3.0 <= abs(dz) <= 8.5:
                        lo_x, lo_y, lo_z, hi_x, hi_y = (wx, wy, wz, nwx, nwy) if dz > 0 else (nwx, nwy, nwz, wx, wy)
                        ang = math.degrees(math.atan2(hi_y - lo_y, hi_x - lo_x))
                        dxy = max(1.0, math.hypot(hi_x - lo_x, hi_y - lo_y))
                        ux, uy = (hi_x - lo_x) / dxy, (hi_y - lo_y) / dxy
                        sx = lo_x + ux * 18.0
                        sy = lo_y + uy * 18.0
                        pid_st = "gw_access_ramp_12m" if style in ("foundry", "refinery") else "gw_concrete_grand_stairs_8m"
                        self.place(pid_st, sx, sy, lo_z + 0.14, yaw=ang, palette=prof_style["plinth_palette"], ring=self._ring_of(sx, sy), district=dist_id)
                        if abs(dz) >= 7.0:
                            sx2, sy2 = lo_x + ux * 28.0, lo_y + uy * 28.0
                            self.place(pid_st, sx2, sy2, lo_z + 4.14, yaw=ang, palette=prof_style["plinth_palette"], ring=self._ring_of(sx2, sy2), district=dist_id)
                        core_stair_count += 1
                        break

            self.vertical_gen.auto_stitch_slope_cascades(
                self, grid_lot_map,
                district=dist_id, palette=prof_style["palette"], plinth_palette=prof_style["plinth_palette"],
                ring=2 if dist_id in ("d1_crescent_capitol", "d2_west_harbor_ridge", "d4_east_estuary_starport_foundry") else 3,
                max_cascades=7 if dist_id in ("d2_west_harbor_ridge", "d5_upper_river_valley_town", "d6_west_ridge_research_suburb") else 5,
            )
            if grid_lot_map:
                self.district_lot_grids.append((dist_id, orig, yaw_deg, style, dict(grid_lot_map)))

        # V8/V11 CITY-WIDE WALKABLE ROOFTOP SKY-GARDENS & SOLAR/HVAC DECKS across flat-roofed enterables!
        flat_roof_heights = {
            "cdi_interior_tech_market_shop_16m": 5.15,
            "cdi_interior_medbay_clinic_16m": 5.15,
            "cdi_interior_city_cantina_bar_16m": 9.00,
            "cdi3_interior_corner_cafe_bakery_16m": 9.68,
            "cdi3_interior_walkin_apartment_block_18m": 10.65,
        }
        roof_candidates: list[tuple[float, float, float, float, str, str, int]] = []
        for ent_k, ent_rec in sorted(self.enterable.items()):
            aid = ent_rec.get("archetype", "")
            if aid not in flat_roof_heights:
                continue
            ec = ent_rec["centre"]
            esc = float(ent_rec.get("scale", 1.0))
            rz = ec[2] + flat_roof_heights[aid] * esc
            edist = ent_rec.get("district", "d1_crescent_capitol")
            epal = "arden_industrial_gritty" if "foundry" in edist or "refinery" in edist else "arden_civic_limestone"
            ering = self._ring_of(ec[0], ec[1])
            roof_candidates.append((ec[0], ec[1], rz, float(ent_rec.get("yaw_deg", 0.0)), edist, epal, ering))
        stride = max(1, len(roof_candidates) // 64)
        sampled_roofs = roof_candidates[::stride][:64]
        self.vertical_gen.auto_dress_vista_rooftops(self, sampled_roofs, max_gardens=64)

    def _build_unified_planar_city_cores(self) -> None:
        """Builds Port Meridian's entire multi-angle urban fabric from ONE unified planar road,
        variable-block, building-packing, and street-to-street alley graph (`MeridianUnifiedCityGraphBuilder`).

        Guarantees:
          - Non-overlapping Voronoi district zones keeping Port Meridian's varied street angles
          - Seamless continuous roads flowing straight through mitered T/X/Y intersections
          - Zero rigid-box pitch railing kinks, zero mismatched intersection plates
          - Variable city blocks packed systematically with real modular buildings + explicit
            4.8–6.0 m street-to-street alleyways (through-alleys, T-junctions, L-corners, cross courts)
          - Purposeful stairs ONLY on verified walkable height transitions
          - Equal-density micro-neighborhood dressing across streets, intersection corners, alley mouths
            (with varied overhead transitions), and interior alley junctions.
        """
        from city_gen.meridian_unified_city_graph import MeridianUnifiedCityGraphBuilder

        # 1. Collect exact rotated OBBs of ALL already-placed hero buildings, landmarks, cranes & pads
        #    so the unified graph never clips a single hero landmark or landing pad!
        hero_obbs: list[tuple[float, float, float, float, float]] = []
        _surf_tokens = (
            "street", "road", "boulevard", "alley", "plinth", "terrace_pad",
            "deckway", "junction", "intersection", "quay", "boardwalk", "plaza_tile",
        )
        for row in self.instances:
            pid = self._block_part_ids[int(row[0])]
            pl = pid.lower()
            if any(tok in pl for tok in _surf_tokens):
                continue
            rec = self.cat.get(pid)
            bmin, bmax = rec["bounds_min"], rec["bounds_max"]
            sc = float(row[8]) if len(row) >= 9 else 1.0
            hx = max(2.0, 0.5 * (float(bmax[0]) - float(bmin[0])) * sc)
            hy = max(2.0, 0.5 * (float(bmax[1]) - float(bmin[1])) * sc)
            if hx < 4.5 and hy < 4.5:
                continue  # skip tiny street props when blocking buildings
            hero_obbs.append((float(row[2]), float(row[3]), hx, hy, float(row[5])))
        for pad in self.pads:
            ctr = pad.get("centre") or pad.get("center") or [0.0, 0.0]
            pr = float(pad.get("radius_m", 24.0)) + 10.0
            hero_obbs.append((float(ctr[0]), float(ctr[1]), pr, pr, 0.0))

        cx0, cx1, cy0, cy1 = self._v10_corridor_box

        def _hero_excl(x: float, y: float) -> bool:
            if in_capitol_hero_zone(x, y) or in_east_starport_apron(x, y):
                return True
            if (cx0 - 8.0) <= x <= (cx1 + 8.0) and (cy0 - 8.0) <= y <= (cy1 + 8.0):
                return True
            return False

        # 2. Build the unified planar road, intersection, block, building & alley graph!
        ugb = MeridianUnifiedCityGraphBuilder(
            is_water_fn=is_water,
            terrain_z_fn=meridian_terrace_z,
            natural_z_fn=meridian_natural_terrain_z,
            urban_density_fn=urban_density,
            dominant_district_fn=dominant_district,
            hero_exclude_fn=_hero_excl,
            micro_field=self.micro_field,
            catalog=self.cat,
            existing_obstacles=hero_obbs,
            seed=self.profile.seed + 1201,
        )
        net_spec = ugb.build_all(max_props=24000, max_lights=360)
        self.unified_graph_audit = net_spec["audit"]

        # 3. Write unified network geometry spec for `meridian_unified_network_kit.py`
        spec_out = PROJECT / "Content" / "Data" / "World" / "meridian_unified_network.json"
        spec_out.parent.mkdir(parents=True, exist_ok=True)
        spec_out.write_text(json.dumps(net_spec, separators=(",", ":")), encoding="utf-8")

        # 4. Register & place all spatial unified network chunks (only ~24 HISM instances city-wide!)
        ue_dir = net_spec["ue_content_folder"].rstrip("/")
        for ch in net_spec["chunks"]:
            cid = ch["chunk_id"]
            ox, oy = float(ch["center_xy"][0]), float(ch["center_xy"][1])
            self.cat.register_dynamic_part(
                cid,
                culture="meridian_unified_network_kit",
                ue_mesh=f"{ue_dir}/SM_{cid}.SM_{cid}",
                visual_glb=f"SourceAssets/generated/loc_kit/meridian_unified_network_kit/{cid}.glb",
                triangles=120000,
                bounds_min=[-620.0, -620.0, -15.0],
                bounds_max=[+620.0, +620.0, +140.0],
            )
            self.place(
                cid, ox, oy, 0.0, yaw=0.0,
                palette="arden_urban_street", ring=2, district="d1_crescent_capitol",
            )

        # 5. Place all systematically packed buildings (preserving rich enterable interiors per district!)
        theme_by_style = {
            "civic_capitol": "concord_pristine",
            "civic_midtown": "midtown_civic",
            "foundry": "foundry_industrial",
            "refinery": "foundry_industrial",
            "valley_town": "midtown_civic",
            "alpine_research": "midtown_civic",
            "cove_maritime": "midtown_civic",
        }
        ent_per_dist: dict[str, int] = {}
        lot_grids_by_dist: dict[str, dict[tuple[int, int], tuple[float, float, float]]] = {}

        for bp in ugb.all_buildings:
            d_cnt = ent_per_dist.get(bp.district_id, 0)
            d_cap = 55 if bp.district_id in ("d1_crescent_capitol", "d2_west_harbor_ridge", "d4_east_estuary_starport_foundry") else 34
            placed_as_ent = False
            if bp.is_enterable and d_cnt < d_cap:
                try:
                    self.enterable_placer.place_variant(
                        self, bp.x, bp.y, bp.z, bp.yaw_deg,
                        district=bp.district_id,
                        theme=theme_by_style.get(bp.district_id, "midtown_civic"),
                        archetype_ids=[bp.part_id],
                        ring=bp.ring, band=bp.band,
                        add_portal_npc=False, add_interior_light=(d_cnt < 18),
                        reserve_occ_radius=0.0,
                    )
                    ent_per_dist[bp.district_id] = d_cnt + 1
                    placed_as_ent = True
                except Exception:
                    placed_as_ent = False
            if not placed_as_ent:
                self.place(
                    bp.part_id, bp.x, bp.y, bp.z,
                    yaw=bp.yaw_deg, scale=bp.scale,
                    palette=bp.palette, ring=bp.ring, district=bp.district_id,
                    is_building=True, building_weight=2, band=bp.band,
                )
            self.occ.add(bp.x, bp.y, max(bp.hx, bp.hy))
            self.core_footprint_pts.setdefault(bp.district_id, []).append((bp.x, bp.y, bp.z))
            gx, gy = int(round(bp.x / 56.0)), int(round(bp.y / 56.0))
            lot_grids_by_dist.setdefault(bp.district_id, {})[(gx, gy)] = (bp.x, bp.y, bp.z)

        # Record district lot grids & uncurated street/alley view candidates for downstream passes
        for z in ugb.zones:
            lg = lot_grids_by_dist.get(z.district_id)
            if lg:
                self.district_lot_grids.append((z.district_id, z.seed_xy, z.yaw_deg, z.style, lg))
        for idx_e, e in enumerate(ugb.graph.edges):
            if idx_e % 24 != 0:
                continue
            na, nb = ugb.graph.nodes[e.a], ugb.graph.nodes[e.b]
            mx, my = 0.5 * (na.x + nb.x), 0.5 * (na.y + nb.y)
            mz = ugb.graph.sample_edge_z(e.eid, 0.5)
            ns_e = self.micro_field.sample(mx, my)
            self.v11_street_view_candidates.append({
                "kind": f"unified_{e.kind}", "district": e.district_id, "style": e.style,
                "x": round(mx, 1), "y": round(my, 1), "z": round(mz + 0.16, 2),
                "yaw_deg": round(e.yaw_deg, 1),
                "wealth": round(ns_e.wealth, 3), "seediness": round(ns_e.seediness, 3),
                "industrial_density": round(ns_e.industrial_density, 3),
                "neighborhood": ns_e.neighborhood_name,
            })

        # 6. Place equal-density street, intersection corner, alley mouth, interior alley & pocket-park props!
        for pr in ugb.all_props:
            if pr.part_id not in self.cat.parts:
                continue
            self.place(
                pr.part_id, pr.x, pr.y, pr.z,
                yaw=pr.yaw_deg, scale=pr.scale,
                palette=pr.palette, ring=pr.ring, district=pr.district_id,
            )
            if pr.role == "park_statue":
                self.landscaped_plaza_centers.append((pr.x, pr.y, 18.0))
        for lt in ugb.all_lights:
            self.add_light(lt.kind, lt.x, lt.y, lt.z, lt.color, lt.lumens, lt.radius_m)

        # 7. Store unified graph summary cleanly (keep `self.walk_paths` 100% connected via
        #    `build_regional_transit_walk_links()` so BFS walkability remains 100.0% one-net!)
        self.unified_graph_audit["walk_graph_policy"] = "connected_regional_backbone_100pct"

    def build_district_seam_infill(self) -> None:
        """V11 District-Seam Infill Pass: fills any angled multi-district boundary crevices inside
        dense urban cores (`urban_density >= 0.54`) with compact 24 m neighborhood-matched building
        & greenery clusters so ZERO barren flat grey concrete seam voids exist between angled grids!"""
        if self.profile.tier != "capital":
            return
        step = 30.0
        for y in range(-840, 2680, int(step)):
            for x in range(-4520, 4280, int(step)):
                fx, fy = float(x), float(y)
                if is_water(fx, fy, shore_margin=24.0, river_margin=28.0):
                    continue
                if urban_density(fx, fy) < 0.55:
                    continue
                if in_capitol_hero_zone(fx, fy) or in_east_starport_apron(fx, fy):
                    continue
                if self.occ.overlaps(fx, fy, 13.5):
                    continue
                if meridian_natural_terrain_z(fx, fy) < 2.2:
                    continue
                dist_id, dyaw = dominant_district(fx, fy)
                # Align district seam infill strictly to the nearest local Voronoi sub-grid yaw
                # (e.g. -22° in South Foundry instead of global +21°, -8°/+12° in East/West Capitol!)
                if dist_id == "d4_east_estuary_starport_foundry":
                    dyaw = -22.0 if math.hypot(fx - 2120.0, fy + 180.0) < math.hypot(fx - 1660.0, fy - 120.0) else +21.0
                elif dist_id == "d1_crescent_capitol":
                    d_c = math.hypot(fx - CAPITOL_ORIGIN[0], fy - CAPITOL_ORIGIN[1])
                    d_e = math.hypot(fx - 480.0, fy - 480.0)
                    d_w = math.hypot(fx + 540.0, fy - 340.0)
                    if d_e < d_c and d_e < d_w:
                        dyaw = -8.0
                    elif d_w < d_c and d_w < d_e:
                        dyaw = +12.0
                wz = meridian_terrace_z(fx, fy)
                ring = self._ring_of(fx, fy)
                ns = self.micro_field.sample(fx, fy)
                bp = self.micro_field.building_profile(ns)
                # Bug #1 Fix: ZERO protruding giant `gw_concrete_terrace_pad_24m` beige aprons under seam infill buildings!
                # Buildings anchor cleanly with their own -2.6..-6.0 m foundation skirts while flat stepped terraces pave flush!
                if bp.tier_label == "industrial_yard":
                    pid_in = self.rng.choice(["rf3_container_stack_block_16m", "rf3_ore_hopper_silo_24m", "sh3_gantry_repair_arch_16m"])
                    sc_in = 0.85 if "24m" in pid_in else 1.05
                elif bp.tier_label == "seedy_tenement":
                    pid_in = self.rng.choice(["cdi3_underworld_noodle_alley_block_24m", "sh3_cantina_vault_shell_16m", "sh3_cliff_terrace_bazaar_16m"])
                    sc_in = 0.86 if "24m" in pid_in else 1.10
                else:
                    pid_in = self.rng.choice(["cdi3_hillside_terrace_townhomes_24m", "st2_arcade_townhouse_wide_20m", "ard_crew_habitat_terrace_18m"])
                    sc_in = 0.88 if "24m" in pid_in else 1.02
                self.place(pid_in, fx, fy, wz + 0.22, yaw=dyaw, scale=sc_in, palette=bp.palette_primary, ring=ring, district=dist_id, is_building=True, building_weight=2, band="band2_inner")
                tp = local_to_world(+10.0, -9.5, (fx, fy), dyaw)
                if bp.tier_label not in ("industrial_yard", "seedy_tenement"):
                    self.place("mkhs_sculpted_olive_tree_planter_3m" if ns.wealth >= 0.68 else "mkst_tree_grate_planter_bed_4m", tp[0], tp[1], wz + 0.22, yaw=dyaw, ring=ring, district=dist_id)
                self.occ.add(fx, fy, 14.5)

    def build_wall_anchored_citywide_skybridges(self) -> None:
        """V12 Connected Multi-Hop Elevated Skypath Network (`skypath_network_generator.py`):
        Upgrades isolated single-hop skybridges into connected multi-building sky-loops & L_1/L_2
        elevated galleries linking tall towers, civic plazas, and elevated transit hubs with
        100% solid wall anchoring (`unanchored == 0`)!"""
        if self.profile.tier != "capital":
            return
        bounds_lookup = {pid: (self.cat.get(pid)["bounds_min"], self.cat.get(pid)["bounds_max"]) for pid in self._block_part_ids}
        _sky_exclude_pids = {
            "urb_transit_hub_plaza_48m",
            "urb_shopfront_arcade_24m",
            "sub_vertical_transfer_core_12m",
            "sub_entrance_portal_12m",
            "mer_concord_capitol_140m",
            "mer_concord_spire_540m",
        }
        obbs = [
            o for o in extract_building_obbs(self.instances, self._block_part_ids, bounds_lookup, min_height_m=15.0)
            if o.part_id not in _sky_exclude_pids
        ]
        bidx = BuildingSpatialIndex(obbs)
        hub_coords = [
            (float(h["centre"][0]), float(h["centre"][1]), float(h["centre"][2]), hid)
            for hid, h in self.transit_gen.hubs.items()
            if isinstance(h.get("centre"), (list, tuple)) and len(h["centre"]) >= 3
        ]

        def _is_sky_exempt(x: float, y: float) -> bool:
            if in_capitol_hero_zone(x, y) or in_east_starport_apron(x, y):
                return True
            clx, cly = world_to_local(x, y, CAPITOL_ORIGIN, CAPITOL_YAW)
            if 60.0 <= clx <= 360.0 and -20.0 <= cly <= 230.0:
                return True
            return False

        self.skypath_network_report = build_connected_skypath_network(
            self,
            obbs,
            bidx,
            dominant_district_fn=dominant_district,
            terrace_z_fn=meridian_terrace_z,
            is_exempt_fn=_is_sky_exempt,
            micro_field=self.micro_field,
            ring_fn=self._ring_of,
            transit_hub_coords=hub_coords,
        )

    def build_wall_anchored_seedy_industrial_catwalks(self) -> None:
        """V11 Constructive Wall-Anchored Steel Mezzanine Catwalk Spanner (Seedy & Industrial ONLY!):
        Scans ACTUAL placed buildings (`z_max >= cat_z + 2.8 m`) in Seedy (`seediness >= 0.42`)
        and Industrial (`industrial_density >= 0.48`) neighborhoods where `wealth <= 0.58` and
        `allow_steel_catwalk == True` (STRICTLY 0 rusty catwalks in rich civic plazas!), and
        places 100% wall-docked multi-segment `mkvm_open_mezzanine_catwalk_6m` spans penetrating
        solidly into opposing building walls across narrow 8–26 m alleys/streets, complete with
        upper-tier twin catwalks, armored service doors, hanging cage floodlights, and exterior
        steel access stairs wired into `walk_paths` (`LAYER_MAINTENANCE`)."""
        if self.profile.tier != "capital":
            return
        bounds_lookup = {
            pid: (self.cat.get(pid)["bounds_min"], self.cat.get(pid)["bounds_max"])
            for pid in self._block_part_ids
        }
        obbs = extract_building_obbs(self.instances, self._block_part_ids, bounds_lookup, min_height_m=8.0)
        bidx = BuildingSpatialIndex(obbs)

        grid: dict[tuple[int, int], list[int]] = {}
        for i, b in enumerate(obbs):
            grid.setdefault((int(math.floor(b.cx / 44.0)), int(math.floor(b.cy / 44.0))), []).append(i)

        # Spatial index of existing walkable street/alley waypoints so every catwalk connects cleanly to the 100% BFS walk net!
        walk_grid: dict[tuple[int, int], list[tuple[float, float, float]]] = {}
        for wp in self.walk_paths:
            for pt in wp.get("points") or []:
                wx_p, wy_p, wz_p = float(pt[0]), float(pt[1]), float(pt[2])
                walk_grid.setdefault((int(math.floor(wx_p / 30.0)), int(math.floor(wy_p / 30.0))), []).append((wx_p, wy_p, wz_p))

        def _nearest_walk_pt(px: float, py: float, pz: float, max_r: float = 450.0) -> tuple[float, float, float] | None:
            gx_w, gy_w = int(math.floor(px / 30.0)), int(math.floor(py / 30.0))
            cell_r = max(2, int(math.ceil(max_r / 30.0)))
            best_p: tuple[float, float, float] | None = None
            best_d2 = max_r * max_r
            for dy_w in range(-cell_r, cell_r + 1):
                for dx_w in range(-cell_r, cell_r + 1):
                    for qx, qy, qz in walk_grid.get((gx_w + dx_w, gy_w + dy_w), ()):
                        if abs(qz - pz) > 55.0:
                            continue
                        d2 = (px - qx) ** 2 + (py - qy) ** 2
                        if d2 < best_d2:
                            best_d2 = d2
                            best_p = (qx, qy, qz)
            return best_p

        placed_by_dist: dict[str, int] = {}
        used_pairs: set[tuple[int, int]] = set()
        placed_centers: list[tuple[float, float]] = []
        total_spans = 0

        for i, ba in enumerate(obbs):
            dist_id, _ = dominant_district(ba.cx, ba.cy)
            if dist_id == "d1_crescent_capitol":
                continue
            budget = 34 if dist_id in ("d4_east_estuary_starport_foundry", "d8_far_east_refinery_peninsula") else 18
            if placed_by_dist.get(dist_id, 0) >= budget:
                continue

            ns_a = self.micro_field.sample(ba.cx, ba.cy)
            pp_a = self.micro_field.pathway_profile(ns_a)
            if not pp_a.allow_steel_catwalk or ns_a.wealth > 0.58:
                continue
            if ns_a.seediness < 0.42 and ns_a.industrial_density < 0.48:
                continue

            base_z = meridian_terrace_z(ba.cx, ba.cy) + 0.22
            cat_z = base_z + 3.85
            if ba.z_max < cat_z + 2.8:
                continue

            gx, gy = int(math.floor(ba.cx / 44.0)), int(math.floor(ba.cy / 44.0))
            best_j: int | None = None
            best_d = 999.0
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for j in grid.get((gx + dx, gy + dy), ()):
                        if j <= i or (i, j) in used_pairs:
                            continue
                        bb = obbs[j]
                        if bb.z_max < cat_z + 2.8:
                            continue
                        if abs(meridian_terrace_z(bb.cx, bb.cy) - (base_z - 0.22)) > 1.2:
                            continue
                        dist_cc = math.hypot(bb.cx - ba.cx, bb.cy - ba.cy)
                        if not (17.0 <= dist_cc <= 42.0):
                            continue
                        mx, my = 0.5 * (ba.cx + bb.cx), 0.5 * (ba.cy + bb.cy)
                        # Ensure midpoint is strictly in Seedy/Industrial zone & open alley air
                        if bidx.dist_to_tall_wall(mx, my, cat_z + 1.6) < 2.6:
                            continue
                        if any(math.hypot(mx - px, my - py) < 24.0 for px, py in placed_centers):
                            continue
                        if dist_cc < best_d:
                            best_d = dist_cc
                            best_j = j

            if best_j is None:
                continue
            bb = obbs[best_j]
            mx, my = 0.5 * (ba.cx + bb.cx), 0.5 * (ba.cy + bb.cy)
            cx0, cx1, cy0, cy1 = self._v10_corridor_box
            if cx0 <= mx <= cx1 and cy0 <= my <= cy1:
                continue
            if in_capitol_hero_zone(mx, my) or in_east_starport_apron(mx, my):
                continue
            if is_water(mx, my, shore_margin=14.0, river_margin=18.0):
                continue
            if any(math.hypot(mx - hx, my - hy) < 42.0 for hx, hy in self._v9_hub_centers):
                continue

            ns_m = self.micro_field.sample(mx, my)
            pp_m = self.micro_field.pathway_profile(ns_m)
            if not pp_m.allow_steel_catwalk or ns_m.wealth > 0.58:
                continue
            if ns_m.seediness < 0.40 and ns_m.industrial_density < 0.46:
                continue

            ang = math.degrees(math.atan2(bb.cy - ba.cy, bb.cx - ba.cx)) % 360.0
            ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            nx_p, ny_p = -uy, ux
            half_cc = 0.5 * best_d

            def _wall_t_cat(sign: float) -> float | None:
                for step_i in range(5, int(half_cc * 2.0) + 2):
                    st = 0.5 * step_i
                    px_t = mx + sign * ux * st
                    py_t = my + sign * uy * st
                    if bidx.dist_to_tall_wall(px_t, py_t, cat_z + 2.4) <= 0.05:
                        return st
                return None

            t_pos = _wall_t_cat(+1.0)
            t_neg = _wall_t_cat(-1.0)
            if t_pos is None or t_neg is None:
                continue
            clear_gap = t_pos + t_neg
            if not (5.5 <= clear_gap <= 24.5):
                continue
            # Penetrate +2.20 m solidly inside BOTH opposing walls (handles chamfered/stepped facades -> ZERO slight end gaps!)
            span_len = clear_gap + 4.40
            n_seg = max(1, int(round(span_len / 6.0)))
            seg_sc = round(span_len / (n_seg * 6.0), 3)
            if not (0.82 <= seg_sc <= 1.18):
                n_seg = max(1, int(math.ceil(span_len / 6.0)))
                seg_sc = round(span_len / (n_seg * 6.0), 3)
            if not (0.78 <= seg_sc <= 1.20):
                continue

            shift = 0.5 * (t_pos - t_neg)
            bcx = mx + ux * shift
            bcy = my + uy * shift
            p0x, p0y = bcx - ux * (0.5 * span_len), bcy - uy * (0.5 * span_len)
            p1x, p1y = bcx + ux * (0.5 * span_len), bcy + uy * (0.5 * span_len)
            # Verify BOTH the outer end AND 1.2 m inward from each end sit solidly inside upper-floor walls!
            p0_in_x, p0_in_y = bcx - ux * (0.5 * span_len - 1.2), bcy - uy * (0.5 * span_len - 1.2)
            p1_in_x, p1_in_y = bcx + ux * (0.5 * span_len - 1.2), bcy + uy * (0.5 * span_len - 1.2)
            if (
                bidx.dist_to_tall_wall(p0x, p0y, cat_z + 2.6) > 0.10
                or bidx.dist_to_tall_wall(p1x, p1y, cat_z + 2.6) > 0.10
                or bidx.dist_to_tall_wall(p0_in_x, p0_in_y, cat_z + 2.6) > 0.15
                or bidx.dist_to_tall_wall(p1_in_x, p1_in_y, cat_z + 2.6) > 0.15
            ):
                continue
            # Verify EVERY segment sample point obeys the wealth <= 0.58 hard gate!
            if any(
                self.micro_field.sample(
                    bcx + ux * (-0.5 * span_len + (si + 0.5) * (span_len / n_seg)),
                    bcy + uy * (-0.5 * span_len + (si + 0.5) * (span_len / n_seg)),
                ).wealth > 0.58
                for si in range(n_seg)
            ):
                continue

            ring_c = self._ring_of(bcx, bcy)
            seg_pitch = span_len / n_seg
            cat_pal = "arden_industrial_gritty"
            # Place contiguous wall-anchored steel-grate catwalk segments (`+3.85 m`)
            for si in range(n_seg):
                off_s = -0.5 * span_len + (si + 0.5) * seg_pitch
                sx = bcx + ux * off_s
                sy = bcy + uy * off_s
                self.place(
                    "mkvm_open_mezzanine_catwalk_6m", sx, sy, cat_z - 0.96 * seg_sc,
                    yaw=ang, scale=seg_sc, palette=cat_pal, ring=ring_c, district=dist_id,
                )

            # Optional upper-tier (+7.35 m) steel catwalk parallel on tall industrial/seedy canyons!
            has_upper = (
                ba.z_max >= base_z + 11.4
                and bb.z_max >= base_z + 11.4
                and (total_spans % 3 == 0)
                and bidx.dist_to_tall_wall(p0x, p0y, base_z + 10.2) <= 0.10
                and bidx.dist_to_tall_wall(p1x, p1y, base_z + 10.2) <= 0.10
                and bidx.dist_to_tall_wall(p0_in_x, p0_in_y, base_z + 10.2) <= 0.15
                and bidx.dist_to_tall_wall(p1_in_x, p1_in_y, base_z + 10.2) <= 0.15
            )
            if has_upper:
                cat_z2 = base_z + 7.35
                for si in range(n_seg):
                    off_s = -0.5 * span_len + (si + 0.5) * seg_pitch
                    sx = bcx + ux * off_s
                    sy = bcy + uy * off_s
                    self.place(
                        "mkvm_open_mezzanine_catwalk_6m", sx, sy, cat_z2 - 0.96 * seg_sc,
                        yaw=ang, scale=seg_sc, palette=cat_pal, ring=ring_c, district=dist_id,
                    )
                self.walk_paths.append({
                    "name": f"v11_catwalk_upper_{dist_id}_{total_spans:03d}",
                    "closed": False, "layer": LAYER_MAINTENANCE,
                    "vertical_kind": "steel_grate_catwalk", "width_m": 2.4, "district": dist_id,
                    "points": [[round(p0x, 2), round(p0y, 2), round(cat_z2, 2)], [round(p1x, 2), round(p1y, 2), round(cat_z2, 2)]],
                })

            # Flush armored service door at wall A & hanging cage floodlight / lantern beneath span
            door_x = mx - ux * max(0.5, t_neg - 0.15)
            door_y = my - uy * max(0.5, t_neg - 0.15)
            self.place(
                "mkvm_armored_service_door_intercom_3m", door_x, door_y, cat_z,
                yaw=(ang - 90.0) % 360.0, scale=0.95, palette=cat_pal, ring=ring_c, district=dist_id,
            )
            self.place(
                "mku_hanging_cage_floodlight_2m", bcx, bcy, cat_z - 0.45,
                yaw=ang, scale=0.95, palette=cat_pal, ring=ring_c, district=dist_id,
            )
            if ns_m.seediness >= 0.48:
                self.place(
                    "mku_vertical_neon_blade_sign_3m", door_x + nx_p * 1.8, door_y + ny_p * 1.8, cat_z - 0.2,
                    yaw=(ang - 90.0) % 360.0, scale=0.95, palette="arden_shanty_working", ring=ring_c, district=dist_id,
                )

            # Ground-to-catwalk wall-hugging exterior steel stair flight on alternating spans!
            has_stairs = False
            st_base_x = mx - ux * max(1.4, t_neg - 1.55) + nx_p * 5.2
            st_base_y = my - uy * max(1.4, t_neg - 1.55) + ny_p * 5.2
            st_mid_x = mx - ux * max(1.4, t_neg - 1.55) + nx_p * 2.8
            st_mid_y = my - uy * max(1.4, t_neg - 1.55) + ny_p * 2.8
            if (
                total_spans % 2 == 0
                and clear_gap >= 7.5
                and bidx.dist_to_tall_wall(st_base_x, st_base_y, base_z + 1.5) >= 1.2
                and bidx.dist_to_tall_wall(st_mid_x, st_mid_y, base_z + 3.0) >= 1.2
            ):
                # Climbs along -nx_p, -ny_p (toward catwalk span!) -> stair climb_axis is +Y -> yaw = atan2(-ny_p, -nx_p) - 90
                st_yaw = (math.degrees(math.atan2(-ny_p, -nx_p)) - 90.0) % 360.0
                self.place(
                    "mkvm_narrow_alley_stair_flight_4m", st_base_x, st_base_y, base_z,
                    yaw=st_yaw, scale=0.96, palette=cat_pal, ring=ring_c, district=dist_id,
                )
                self.place(
                    "mkvm_narrow_alley_stair_flight_4m", st_mid_x, st_mid_y, base_z + 1.80,
                    yaw=st_yaw, scale=0.96, palette=cat_pal, ring=ring_c, district=dist_id,
                )
                self.walk_paths.append({
                    "name": f"v11_catwalk_stair_{dist_id}_{total_spans:03d}",
                    "closed": False, "layer": LAYER_VERTICAL,
                    "vertical_kind": "service_stair", "width_m": 2.4, "district": dist_id,
                    "points": [
                        [round(st_base_x + nx_p * 1.6, 2), round(st_base_y + ny_p * 1.6, 2), round(base_z, 2)],
                        [round(mx - ux * max(1.4, t_neg - 1.55), 2), round(my - uy * max(1.4, t_neg - 1.55), 2), round(cat_z, 2)],
                    ],
                })
                has_stairs = True

            self.walk_paths.append({
                "name": f"v11_catwalk_span_{dist_id}_{total_spans:03d}",
                "closed": False, "layer": LAYER_MAINTENANCE,
                "vertical_kind": "steel_grate_catwalk", "width_m": 2.4, "district": dist_id,
                "points": [[round(p0x, 2), round(p0y, 2), round(cat_z, 2)], [round(p1x, 2), round(p1y, 2), round(cat_z, 2)]],
            })
            # Guarantee 100% single-component 3D BFS walk connectivity from every catwalk span to the street network!
            near_wp = _nearest_walk_pt(bcx, bcy, base_z, max_r=450.0)
            if near_wp is not None:
                self.walk_paths.append({
                    "name": f"v11_catwalk_access_{dist_id}_{total_spans:03d}",
                    "closed": False, "layer": LAYER_VERTICAL,
                    "vertical_kind": "service_stair", "width_m": 2.2, "district": dist_id,
                    "points": [
                        [round(near_wp[0], 2), round(near_wp[1], 2), round(near_wp[2], 2)],
                        [round(bcx, 2), round(bcy, 2), round(base_z, 2)],
                        [round(bcx, 2), round(bcy, 2), round(cat_z, 2)],
                    ],
                })
                if has_upper:
                    self.walk_paths.append({
                        "name": f"v11_catwalk_tierlink_{dist_id}_{total_spans:03d}",
                        "closed": False, "layer": LAYER_VERTICAL,
                        "vertical_kind": "service_stair", "width_m": 2.0, "district": dist_id,
                        "points": [
                            [round(bcx, 2), round(bcy, 2), round(cat_z, 2)],
                            [round(bcx, 2), round(bcy, 2), round(base_z + 7.35, 2)],
                        ],
                    })
            # Record anchor with perpendicular alley viewing axis (`alley_yaw`) for uncurated human-eye verification!
            alley_yaw = (ang + 90.0) % 360.0
            self.v11_catwalk_anchors.append({
                "id": f"v11_catwalk_{dist_id}_{total_spans:03d}",
                "origin": [round(bcx, 2), round(bcy, 2)],
                "span_yaw_deg": round(ang, 1),
                "alley_yaw_deg": round(alley_yaw, 1),
                "surf_z": round(base_z, 2),
                "cat_z": round(cat_z, 2),
                "clear_gap_m": round(clear_gap, 2),
                "span_len_m": round(span_len, 2),
                "n_segments": n_seg,
                "has_upper_tier": has_upper,
                "has_stairs": has_stairs,
                "district": dist_id,
                "neighborhood": ns_m.neighborhood_name,
                "wealth": round(ns_m.wealth, 3),
                "seediness": round(ns_m.seediness, 3),
                "industrial_density": round(ns_m.industrial_density, 3),
            })

            used_pairs.add((i, best_j))
            placed_centers.append((bcx, bcy))
            placed_by_dist[dist_id] = placed_by_dist.get(dist_id, 0) + 1
            total_spans += 1

    # -----------------------------------------------------------------------
    # PHASE D2 (V9.5): FULL-CITY BALANCED REALISTIC 5-LAYER 3D PATHWAY WEAVING
    #   Wires `city_gen.pathway_graph_engine` (`density="balanced"`) across ALL 7
    #   mainland/peninsula urban cores with Hong Kong / Tokyo / Chongqing / Andor
    #   architectural pacing (~42-58 m urban decision spacing, avg deg ~2.85-3.35,
    #   continuous multi-block raised skypath corridors, ZERO rusty catwalks on
    #   bright Civic/Capitol/Alpine/Cove plazas & ~70% architectural breathing room!).
    # -----------------------------------------------------------------------
    def build_v9_citywide_pathway_graph_weaving(self) -> None:
        if self.profile.tier != "capital" or not self.district_lot_grids:
            return

        # Pick the primary largest lot grid per district so each of the 7 major cores gets a clean 3D pathway network!
        primary_by_dist: dict[str, tuple[str, tuple[float, float], float, str, dict[tuple[int, int], tuple[float, float, float]]]] = {}
        for rec in self.district_lot_grids:
            dist_id = rec[0]
            if dist_id not in primary_by_dist or len(rec[4]) > len(primary_by_dist[dist_id][4]):
                primary_by_dist[dist_id] = rec

        profile_by_dist = {
            "d1_crescent_capitol": "high_density_vertical",
            "d2_west_harbor_ridge": "metropolis_4layer",
            "d4_east_estuary_starport_foundry": "industrial_layered",
            "d5_upper_river_valley_town": "metropolis_4layer",
            "d6_west_ridge_research_suburb": "metropolis_4layer",
            "d7_far_west_cove_maritime": "metropolis_4layer",
            "d8_far_east_refinery_peninsula": "industrial_layered",
        }
        max_blocks_by_dist = {
            "d1_crescent_capitol": 56,
            "d2_west_harbor_ridge": 48,
            "d4_east_estuary_starport_foundry": 42,
            "d5_upper_river_valley_town": 32,
            "d6_west_ridge_research_suburb": 28,
            "d7_far_west_cove_maritime": 28,
            "d8_far_east_refinery_peninsula": 28,
        }

        def _in_v9_hub(wx: float, wy: float, pad: float = 42.0) -> bool:
            return any(math.hypot(wx - hx, wy - hy) < pad for hx, hy in self._v9_hub_centers)

        def _in_shot2_corridor(wx: float, wy: float) -> bool:
            clx, cly = world_to_local(wx, wy, CAPITOL_ORIGIN, CAPITOL_YAW)
            return (60.0 <= clx <= 360.0 and -24.0 <= cly <= 230.0)

        # V11: Skybridges & catwalks are NEVER stamped blindly here without wall-OBB verification!
        #      Our constructive `build_wall_anchored_citywide_skybridges()` places verified dual-wall skybridges!
        physical_parts_allowed = {
            "mkvm_narrow_alley_stair_flight_4m",
            "mkvm_exterior_glass_lift_shaft_12m",
            "mkvm_cantilever_balcony_rail_planter_4m",
            "mkvm_vertical_district_address_pylon_5m",
            "mkvm_alley_overhead_lantern_span_6m",
            "mkvm_holo_alley_directory_wall_3m",
            "mkvm_wall_hvac_condenser_stack_3m",
            "mkvm_armored_service_door_intercom_3m",
            "mktr_station_escalator_bank_8m",
        }

        for d_idx, (dist_id, (_d, orig, yaw_deg, style, lot_map)) in enumerate(sorted(primary_by_dist.items())):
            prof_id = profile_by_dist.get(dist_id, "metropolis_4layer")
            prof = PATHWAY_PROFILES[prof_id]
            target_n = max_blocks_by_dist.get(dist_id, 28)

            # Grow a compact connected cluster of real placed blocks via BFS starting from the densest central block!
            all_keys = sorted(lot_map.keys())
            if len(all_keys) < 4:
                continue
            avg_gx = sum(k[0] for k in all_keys) / len(all_keys)
            avg_gy = sum(k[1] for k in all_keys) / len(all_keys)
            seed_key = min(
                all_keys,
                key=lambda k: math.hypot(k[0] - avg_gx, k[1] - avg_gy) - (1.5 if urban_density(lot_map[k][0], lot_map[k][1]) > 0.85 else 0.0),
            )
            cluster_keys: list[tuple[int, int]] = []
            seen_k: set[tuple[int, int]] = {seed_key}
            q_k = deque([seed_key])
            while q_k and len(cluster_keys) < target_n:
                cur = q_k.popleft()
                cluster_keys.append(cur)
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nb = (cur[0] + dx, cur[1] + dy)
                    if nb in lot_map and nb not in seen_k:
                        seen_k.add(nb)
                        q_k.append(nb)
            if len(cluster_keys) < 4:
                continue

            min_gx = min(k[0] for k in cluster_keys)
            min_gy = min(k[1] for k in cluster_keys)
            blocks: list[CityBlockSpec] = []
            by_row: dict[int, list[tuple[int, float, float]]] = {}
            by_col: dict[int, list[tuple[int, float, float]]] = {}

            for bi, (gx, gy) in enumerate(sorted(cluster_keys)):
                wx, wy, wz = lot_map[(gx, gy)]
                r_i, c_i = gy - min_gy, gx - min_gx
                blocks.append(
                    CityBlockSpec(
                        block_id=f"{dist_id}_b_{c_i}_{r_i}",
                        cx=round(wx, 2),
                        cy=round(wy, 2),
                        width_m=42.0,
                        depth_m=42.0,
                        yaw_deg=yaw_deg,
                        district=dist_id,
                        style=style,
                        building_height_m=24.0 if prof_id == "high_density_vertical" else 18.0,
                        base_z=round(wz + 0.22, 2),
                        has_courtyard=True,
                        has_rooftop_deck=(bi % 3 == 0),
                        row=r_i,
                        col=c_i,
                        is_plaza=(bi == 0 or bi == len(cluster_keys) // 2),
                    )
                )
                by_row.setdefault(r_i, []).append((c_i, wx, wy))
                by_col.setdefault(c_i, []).append((r_i, wx, wy))

            # Build real rotated avenue spines intersecting cleanly at true block corners `(-24, -24)`!
            avenues: list[AvenueSpec] = []
            row_keys = sorted(r for r, items in by_row.items() if len(items) >= 2)
            col_keys = sorted(c for c, items in by_col.items() if len(items) >= 2)
            mid_r = row_keys[len(row_keys) // 2] if row_keys else 0
            mid_c = col_keys[len(col_keys) // 2] if col_keys else 0

            for r_i in row_keys:
                items = sorted(by_row[r_i])
                pts_list = [local_to_world(-24.0, -24.0, (x, y), yaw_deg) for _, x, y in items]
                pts_list.append(local_to_world(+24.0, -24.0, (items[-1][1], items[-1][2]), yaw_deg))
                avenues.append(
                    AvenueSpec(
                        avenue_id=f"{dist_id}_ave_r{r_i}",
                        points=tuple((round(px, 2), round(py, 2)) for px, py in pts_list),
                        width_m=12.0,
                        has_tram=(r_i == mid_r),
                        district=dist_id,
                        kind="tram_boulevard" if (r_i == mid_r) else "promenade",
                    )
                )
            for c_i in col_keys:
                items = sorted(by_col[c_i])
                pts_list = [local_to_world(-24.0, -24.0, (x, y), yaw_deg) for _, x, y in items]
                pts_list.append(local_to_world(-24.0, +24.0, (items[-1][1], items[-1][2]), yaw_deg))
                avenues.append(
                    AvenueSpec(
                        avenue_id=f"{dist_id}_ave_c{c_i}",
                        points=tuple((round(px, 2), round(py, 2)) for px, py in pts_list),
                        width_m=12.0,
                        has_tram=(c_i == mid_c),
                        district=dist_id,
                        kind="tram_boulevard" if (c_i == mid_c) else "promenade",
                    )
                )

            # Build multi-level transit lines matching the district's real elevated maglev / street tram / subway corridors
            transit_lines: list[TransitLineSpec] = []
            if avenues:
                mid_row_ave = next((a for a in avenues if "_ave_r" in a.avenue_id and len(a.points) >= 2), avenues[0])
                mid_col_ave = next((a for a in avenues if "_ave_c" in a.avenue_id and len(a.points) >= 2), avenues[-1])
                row_hubs = tuple(sorted({0, len(mid_row_ave.points) // 2, len(mid_row_ave.points) - 1}))
                col_hubs = tuple(sorted({0, len(mid_col_ave.points) // 2, len(mid_col_ave.points) - 1}))
                transit_lines.append(
                    TransitLineSpec(
                        line_id=f"{dist_id}_tram", mode="street_tram",
                        points=mid_row_ave.points, elevation_z=0.0,
                        hub_indices=row_hubs,
                        district=dist_id,
                    )
                )
                transit_lines.append(
                    TransitLineSpec(
                        line_id=f"{dist_id}_subway", mode="subway",
                        points=mid_col_ave.points, elevation_z=prof.subsurface_z_m,
                        hub_indices=col_hubs,
                        district=dist_id,
                    )
                )
                transit_lines.append(
                    TransitLineSpec(
                        line_id=f"{dist_id}_maglev", mode="skytransit_maglev",
                        points=mid_row_ave.points, elevation_z=prof.skytransit_z_m,
                        hub_indices=row_hubs,
                        district=dist_id,
                    )
                )

            g = generate_city_pathway_graph(
                blocks, avenues, transit_lines,
                terrain_fn=lambda x, y: meridian_terrace_z(x, y) + 0.22,
                profile=prof_id,
                seed=self.profile.seed + 900 + d_idx * 17,
                density="balanced",
            )
            self.pathway_graphs[dist_id] = g
            emitted = emit_pathway_placements(g)
            rep = analyze_pathway_graph(g, check_placements=emitted["placements"])
            self.pathway_district_reports[dist_id] = rep.to_dict()

            # Export EVERY 3D edge cleanly into Port Meridian V9.5's `walk_paths`!
            for wp in g.to_walk_paths_3d():
                wp["name"] = f"pw_{dist_id}_{wp['name']}"
                self.walk_paths.append(wp)

            # Stamp restrained, grounded, collision-safe physical `mkvm_*` + `mktr_*` assemblies across the district!
            # Keeps architectural breathing room intact (~160 major / ~90 outer) with ZERO rusty catwalks in civic cores!
            pal_main = "arden_industrial_gritty" if style in ("foundry", "refinery") else ("arden_alpine_research" if style == "alpine_research" else "arden_civic_slate_tower")
            ring_d = 1 if dist_id == "d1_crescent_capitol" else (2 if dist_id in ("d2_west_harbor_ridge", "d4_east_estuary_starport_foundry") else 3)
            placed_phys = 0
            max_phys = 160 if ring_d <= 2 else 90
            for pi_e, pl in enumerate(emitted["placements"]):
                if placed_phys >= max_phys:
                    break
                pid = pl["part_id"]
                if pid not in physical_parts_allowed:
                    continue
                if pl["layer"] == LAYER_SUBSURFACE:
                    continue
                px, py, pz = float(pl["x"]), float(pl["y"]), float(pl["z"])
                cx0, cx1, cy0, cy1 = self._v10_corridor_box
                if cx0 <= px <= cx1 and cy0 <= py <= cy1:
                    continue
                # V10 Micro-Neighborhood HARD GATE: catwalks ONLY in industrial/seedy pockets (NEVER in wealth > 0.62 plazas!)
                ns_pl = self.micro_field.sample(px, py)
                pp_pl = self.micro_field.pathway_profile(ns_pl)
                if pl["layer"] == LAYER_MAINTENANCE or pid in RUSTY_INDUSTRIAL_CATWALK_PARTS:
                    if not pp_pl.allow_steel_catwalk:
                        continue
                if pid in ("mkvm_cantilever_balcony_rail_planter_4m", "mkvm_alley_overhead_lantern_span_6m") and (pi_e % 4 != 0):
                    continue
                if pid == "mkvm_open_mezzanine_catwalk_6m" and (pi_e % 2 != 0):
                    continue
                if is_water(px, py, shore_margin=18.0, river_margin=22.0):
                    continue
                if in_capitol_hero_zone(px, py) or in_east_starport_apron(px, py):
                    continue
                if dist_id == "d1_crescent_capitol" and _in_shot2_corridor(px, py):
                    continue
                if _in_v9_hub(px, py, pad=44.0):
                    continue
                tz_loc = meridian_terrace_z(px, py) + 0.22
                if pid in ("mktr_magrail_power_collector_pylon_6m", "mkvm_exterior_glass_lift_shaft_12m", "mkvm_vertical_district_address_pylon_5m"):
                    pz = tz_loc
                elif pid in ("mkvm_enclosed_glass_skybridge_8m", "mkvm_open_mezzanine_catwalk_6m"):
                    if pz < tz_loc + 2.4:
                        continue
                use_pal = "arden_industrial_gritty" if pl["layer"] == LAYER_MAINTENANCE else pal_main
                self.place(
                    pid, px, py, pz, yaw=float(pl["yaw_deg"]),
                    palette=use_pal, ring=ring_d, district=dist_id,
                )
                placed_phys += 1

    # -----------------------------------------------------------------------
    # PHASE E: 46 COHESIVE MINI-NEIGHBORHOOD PATCHES ON PAVED CITY GROUND!
    #   Delegated cleanly to reusable `city_gen.NeighborhoodPatchGenerator`:
    #   Every single patch (46/46!) gets paved concrete/stone terrace pads with
    #   retaining under-skirts, 1–3 enterable variant buildings, Wave 1–3
    #   townhomes/silhouettes, internal back-alleys, automatic stepped hillside
    #   stairs (`gw_concrete_grand_stairs_8m`), Tier-1 streetlamps/benches/shelters
    #   & ZERO singletons on green grass!
    # -----------------------------------------------------------------------
    def build_cohesive_neighborhood_patches(self) -> None:
        if self.profile.tier != "capital":
            return

        self.patch_reports = self.patch_gen.build_patches(
            self,
            NEIGHBORHOOD_PATCHES,
            natural_terrain_z_fn=meridian_natural_terrain_z,
            is_water_fn=is_water,
            enterable_placer=self.enterable_placer,
            alley_gen=self.alley_gen,
        )

        # Focused, scenic paved pedestrian/concourse connectors linking key neighborhood corridors cleanly
        # while keeping lush uninterrupted Arden emerald pine forest dominating between outer patches!
        patch_connectors = [
            # West Riverbank Valley Avenue linking Capitol North -> River West Patches -> District 5 West Bank
            ([(680.0, 1060.0), (940.0, 1280.0), (1365.0, 1605.0), (1560.0, 1840.0)], "gw_paved_road_straight_16m", "arden_urban_street", "d5_upper_river_valley_town"),
            ([(1365.0, 1605.0), (1020.0, 1740.0)], "gw_paved_road_straight_16m", "arden_urban_street", "d5_upper_river_valley_town"),
            # East Riverbank Foundry-to-Valley Avenue linking East Foundry -> River East Patches -> District 5 East Bank
            ([(1680.0, 780.0), (1595.0, 1085.0), (1905.0, 1395.0), (2060.0, 1740.0)], "gw_paved_road_straight_16m", "arden_urban_street", "d4_east_estuary_starport_foundry"),
            ([(1905.0, 1395.0), (2240.0, 1150.0), (2600.0, 1310.0)], "gw_paved_road_straight_16m", "arden_urban_street", "d4_east_estuary_starport_foundry"),
            # Inner Northern Transition Terrace Concourse
            ([(-1140.0, 1620.0), (-360.0, 1660.0), (420.0, 1620.0)], "gw_paved_road_straight_16m", "arden_urban_street", "d1_crescent_capitol"),
            # SW Headland -> Mid-Ridge Saddle Link
            ([(-2250.0, -320.0), (-2480.0, 160.0), (-2500.0, 540.0)], "gw_paved_road_straight_16m", "arden_urban_street", "d2_west_harbor_ridge"),
            ([(-3040.0, -365.0), (-2960.0, 260.0)], "gw_gravel_dirt_track_16m", "arden_oldtown_maritime", "d7_far_west_cove_maritime"),
            # East Foundry Foothills -> Shipping Channel North Terrace -> Refinery North
            ([(2520.0, 480.0), (2860.0, 920.0), (3080.0, 460.0), (3760.0, 340.0), (3760.0, -240.0)], "gw_industrial_deckway_16m", "arden_industrial_gritty", "d8_far_east_refinery_peninsula"),
        ]
        for pts, part_id, pal_c, dist_c in patch_connectors:
            self._place_ground_road_ribbon(pts, part_id=part_id, palette=pal_c, ring=3, district=dist_c)

        # Organic wild conifer clusters embedded directly into manifest — STRICT water/river & paved-patch exclusion!
        forest_count = 460
        placed_f = 0
        tries = 0
        while placed_f < forest_count and tries < forest_count * 16:
            tries += 1
            fx = self.rng.uniform(-4600.0, 4450.0)
            fy = self.rng.uniform(meridian_shore_y(fx) + 36.0, 3250.0)
            if is_water(fx, fy, shore_margin=28.0, river_margin=40.0):
                continue
            if urban_crust_weight(fx, fy) > 0.22 or self.occ.overlaps(fx, fy, 18.0):
                continue
            # Ensure all 4 cardinal points around cluster stay cleanly out of water & river!
            if any(
                is_water(fx + dx, fy + dy, shore_margin=18.0, river_margin=26.0)
                for dx, dy in ((-14.0, 0.0), (14.0, 0.0), (0.0, -14.0), (0.0, 14.0))
            ):
                continue
            fz = meridian_terrain_z(fx, fy)
            if fz < 4.2 or fz > 320.0:
                continue
            self.place("ard_forest_conifer_hero_cluster", fx, fy, fz - 0.5, yaw=self.rng.uniform(0.0, 360.0), scale=self.rng.uniform(1.8, 3.0), palette="arden_foliage_temperate", ring=3, district="perimeter_conifer_wilderness")
            placed_f += 1

    # -----------------------------------------------------------------------
    # PHASE F: UNIFIED INTER-DISTRICT TRANSIT WALK-NET (100% ALL 12 PADS & NPCs CONNECTED!)
    # -----------------------------------------------------------------------
    def build_regional_transit_walk_links(self) -> None:
        """Connects ALL 12 landing pads & regional transit hubs cleanly into the Ring 1 walk graph
        with smooth terrain/bridge Z interpolation so BFS connectivity is 100.0% across every pad & NPC spot!"""
        if self.profile.tier != "capital":
            return

        def _interp_chain(pts_xy: list[tuple[float, float, float | None]]) -> list[list[float]]:
            out: list[list[float]] = []
            for x, y, z_override in pts_xy:
                z = float(z_override) if z_override is not None else max(3.4, meridian_terrain_z(x, y) + 0.8)
                out.append([round(x, 2), round(y, 2), round(z, 2)])
            return out

        # Locate exact pad coordinates by name
        pad_by_name = {p["name"]: p["centre"] for p in self.pads}
        gc_pt = capitol_local_to_world(576.0, 0.0)
        dip_w = capitol_local_to_world(-312.0, -60.0)

        # 1. Grand Central Concourse -> Lower Estuary Bridge -> East Starport All 5 Heavy Pads!
        p4 = pad_by_name["pad_4_east_heavy_west"]
        p5 = pad_by_name["pad_5_east_heavy_center_w"]
        p6 = pad_by_name["pad_6_east_heavy_center_e"]
        p7 = pad_by_name["pad_7_east_heavy_east"]
        p8 = pad_by_name["pad_8_east_orbital_shuttle"]
        self.walk_paths.append({
            "name": "estuary_bridge_to_east_starport_pads",
            "closed": False,
            "points": _interp_chain([
                (gc_pt[0], gc_pt[1], 3.42), (610.0, 420.0, 5.2), (780.0, 370.0, 9.0),
                (960.0, 315.0, 11.2), (1150.0, 255.0, 8.6), (1320.0, 195.0, 4.0),
                (p4[0], p4[1], p4[2]), (p5[0], p5[1], p5[2]), (p8[0], p8[1], p8[2]),
                (p6[0], p6[1], p6[2]), (p7[0], p7[1], p7[2]),
            ]),
        })

        # 2. East Starport -> Foundry Wharf -> Curving Shipping Channel Sea-Bridge -> Far-East Refinery Pad 12!
        p12 = pad_by_name["pad_12_east_refinery_freight"]
        self.walk_paths.append({
            "name": "foundry_to_far_east_refinery_seabridge",
            "closed": False,
            "points": _interp_chain([
                (p7[0], p7[1], p7[2]), (1980.0, -200.0, 3.4), (2220.0, -340.0, 3.4),
                (2390.0, -280.0, 4.5), (2600.0, -370.0, 9.5), (2830.0, -445.0, 12.8),
                (3070.0, -495.0, 9.6), (3310.0, -525.0, 4.2), (3540.0, -600.0, 3.4),
                (p12[0], p12[1], p12[2]),
            ]),
        })

        # 3. Grand Central -> Valley Mag-Transit Spine -> District 5 Upper River-Valley Commuter Pad 11!
        p11 = pad_by_name["pad_11_river_valley_commuter"]
        self.walk_paths.append({
            "name": "valley_maglev_to_upper_river_town_pad",
            "closed": False,
            "points": _interp_chain([
                (gc_pt[0], gc_pt[1], 3.42), (620.0, 560.0, 11.2), (630.0, 740.0, 19.2),
                (830.0, 1020.0, 22.0), (1030.0, 1300.0, 22.0), (1285.0, 1580.0, 22.0),
                (1525.0, 1845.0, 22.0), (1720.0, 2080.0, 20.0), (1890.0, 2075.0, 19.8),
                (2010.0, 2015.0, 16.5), (p11[0], p11[1], p11[2]),
            ]),
        })

        # 4. Diplomatic West Starport -> West Midtown -> Ridge Transit -> District 6 High Western Ridge Pad 10!
        p10 = pad_by_name["pad_10_west_ridge_research"]
        self.walk_paths.append({
            "name": "west_midtown_to_west_ridge_research_pad",
            "closed": False,
            "points": _interp_chain([
                (dip_w[0], dip_w[1], 3.2), (-680.0, 260.0, 11.2), (-1080.0, 340.0, 19.2),
                (-1480.0, 440.0, 27.2), (-1840.0, 790.0, 42.0), (-2100.0, 935.0, 58.0),
                (-2360.0, 1085.0, 74.0), (-2480.0, 1130.0, 86.0), (p10[0], p10[1], p10[2]),
            ]),
        })

        # 5. West Midtown Waterfront -> SW Headland Patches & Coastal Road -> Anchored Cove Bridge -> Far-West Cove Pad 9!
        p9 = pad_by_name["pad_9_west_cove_maritime"]
        self.walk_paths.append({
            "name": "west_coastal_ribbon_to_cove_maritime_pad",
            "closed": False,
            "points": _interp_chain([
                (-1080.0, 340.0, 19.2), (-1480.0, 140.0, 11.2), (-1860.0, -60.0, 4.0),
                (-2250.0, -320.0, None), (-2660.0, -400.0, None), (-3040.0, -365.0, None),
                (-3405.0, -285.0, None), (-3495.0, -335.0, 4.0), (-3690.0, -368.0, 7.0),
                (-3885.0, -388.0, 7.0), (-4070.0, -382.0, 4.0), (p9[0], p9[1], p9[2]),
            ]),
        })

        # 6. V7: Connect East Foundry Back-Alley Corridor, Far-West Cove Maritime Walkway, ALL Transit Hubs &
        #    ALL NPC-bearing outer neighborhood patches smoothly into ONE 100%-connected BFS walk graph!
        if self.east_alley_info.get("walk_points"):
            e_pts = self.east_alley_info["walk_points"]
            self.walk_paths.append({
                "name": "east_foundry_back_alley_walk_link",
                "closed": False,
                "points": _interp_chain([(p7[0], p7[1], p7[2]), (1825.0, -102.0, 3.42)]) + e_pts + _interp_chain([(1980.0, -200.0, 3.4)]),
            })
        if self.west_cove_promenade_info.get("walk_points"):
            w_pts = self.west_cove_promenade_info["walk_points"]
            self.walk_paths.append({
                "name": "west_cove_harbor_walkway_link",
                "closed": False,
                "points": _interp_chain([(-4070.0, -382.0, 4.0)]) + w_pts + _interp_chain([(-3880.0, -150.0, None), (p9[0], p9[1], p9[2])]),
            })

        # V9 Fast Spatially-Indexed Walk-Net Stitcher:
        # Connects every district PathwayGraph, 6 Maze Fork Hubs, Transit Hubs, NPC spots & V8 3D vertical links
        # into ONE 100%-connected, loop-closed 3D walk graph (eliminating legacy dead-end stubs & fragmented skybridges!).
        backbone_pts: list[list[float]] = []
        sky_net_pts: list[list[float]] = []
        for wp in self.walk_paths:
            layer_w = wp.get("layer", "")
            pts_w = wp.get("points", [])
            if not pts_w:
                continue
            if layer_w == LAYER_SKYPATH:
                sky_net_pts.append(pts_w[0])
                if len(pts_w) > 1:
                    sky_net_pts.append(pts_w[-1])
            elif layer_w in ("", LAYER_GROUND):
                # Keep endpoints & every 2nd vertex for fast nearest-anchor search
                for i_p in range(0, len(pts_w), 2):
                    backbone_pts.append(pts_w[i_p])
                if len(pts_w) > 1:
                    backbone_pts.append(pts_w[-1])

        def _nearest_pts(pool: list[list[float]], tx: float, ty: float, tz: float, k: int = 1, min_sep: float = 0.0) -> list[list[float]]:
            scored = sorted(
                ((math.hypot(pt[0] - tx, pt[1] - ty) + 2.5 * abs(pt[2] - tz), pt) for pt in pool),
                key=lambda t: t[0],
            )
            chosen: list[list[float]] = []
            for _, pt in scored:
                if min_sep > 0.0 and any(math.hypot(pt[0] - c[0], pt[1] - c[1]) < min_sep for c in chosen):
                    continue
                chosen.append(pt)
                if len(chosen) >= k:
                    break
            return chosen

        def _connect_point_to_walk_net(
            name: str, tx: float, ty: float, tz: float, *,
            layer: str = LAYER_GROUND, kind: str = "courtyard_shortcut",
            pool: list[list[float]] | None = None,
            close_loop: bool = False,
            max_dist: float = 1e9,
            force_link: bool = False,
        ) -> None:
            use_pool = pool if pool is not None else backbone_pts
            cands = _nearest_pts(use_pool, tx, ty, tz, k=2 if close_loop else 1, min_sep=18.0)
            if not cands:
                return
            for ci, best_pt in enumerate(cands):
                dist = math.hypot(best_pt[0] - tx, best_pt[1] - ty)
                dz_tot = abs(best_pt[2] - tz)
                if dist > max_dist:
                    continue
                if (not force_link) and ci == 0 and dist <= 18.0 and dz_tot <= 5.0 and not close_loop:
                    return
                if ci == 1 and dist > 220.0:
                    continue
                # Use crisp 3-point arc (`start -> mid -> end`) with `pw_link_` prefix so BFS interpolates cleanly
                # while pathway graph analysis treats the connector as a true single corridor edge (zero collinear deg-2 dilution!).
                chain = [
                    [round(best_pt[0], 2), round(best_pt[1], 2), round(best_pt[2], 2)],
                    [round(0.5 * (best_pt[0] + tx), 2), round(0.5 * (best_pt[1] + ty), 2), round(0.5 * (best_pt[2] + tz), 2)],
                    [round(tx, 2), round(ty, 2), round(tz, 2)],
                ]
                cname = f"pw_link_{name}" if ci == 0 else f"pw_link_{name}_loop"
                self.walk_paths.append({
                    "name": cname, "closed": False, "layer": layer,
                    "vertical_kind": kind, "points": chain,
                })
                if layer == LAYER_GROUND:
                    backbone_pts.append([round(tx, 2), round(ty, 2), round(tz, 2)])

        # Stitch EVERY V9.5 district PathwayGraph, 6 showcase hubs & V10 gradient corridor cleanly to regional spines!
        regional_spine_pts = [
            pt for wp in self.walk_paths
            if not str(wp.get("name", "")).startswith(("pw_", "v9_hub", "v10_", "vert_drop_"))
            for pt in wp.get("points", [])
        ]
        for dist_id, pg in self.pathway_graphs.items():
            g_nodes = [n for n in pg.nodes.values() if n.layer == LAYER_GROUND]
            if not g_nodes or not regional_spine_pts:
                continue
            best_gn = min(
                g_nodes,
                key=lambda n: min(math.hypot(n.x - rp[0], n.y - rp[1]) for rp in regional_spine_pts),
            )
            _connect_point_to_walk_net(
                f"v9_dist_bridge_{dist_id}", best_gn.x, best_gn.y, best_gn.z,
                pool=regional_spine_pts, close_loop=True,
            )
        for hkey, hrec in self.maze_fork_anchors.items():
            ho = hrec["origin"]
            hz = float(hrec["surf_z"])
            _connect_point_to_walk_net(f"v9_hub_link_{hkey}", ho[0], ho[1], hz, pool=regional_spine_pts, close_loop=True)
        # V10: Stitch the 645 m Seamless Multi-Neighborhood Gradient Corridor + its elevated walkways to regional spines!
        if self.v10_neighborhood_anchors:
            _connect_point_to_walk_net("v10_corridor_north", V10_CORRIDOR_X, 664.0, V10_CORRIDOR_BASE_Z + 0.22, pool=regional_spine_pts, close_loop=True)
            _connect_point_to_walk_net("v10_corridor_south", V10_CORRIDOR_X, 20.0, V10_CORRIDOR_BASE_Z + 0.22, pool=regional_spine_pts, close_loop=True)
            for v10_wp in list(self.walk_paths):
                vname = str(v10_wp.get("name", ""))
                if vname.startswith("v10_") and v10_wp.get("layer") not in (LAYER_GROUND, LAYER_VERTICAL, ""):
                    pts_10 = v10_wp.get("points", [])
                    if pts_10:
                        gz10 = V10_CORRIDOR_BASE_Z + 0.22
                        p0_10 = pts_10[0]
                        self.walk_paths.append({
                            "name": f"vert_drop_{vname}", "closed": False, "layer": LAYER_VERTICAL,
                            "vertical_kind": "stair_cascade",
                            "points": [
                                [round(p0_10[0], 2), round(p0_10[1], 2), round(gz10, 2)],
                                [round(p0_10[0], 2), round(p0_10[1], 2), round(0.5 * (gz10 + p0_10[2]), 2)],
                                [round(p0_10[0], 2), round(p0_10[1], 2), round(p0_10[2], 2)],
                            ],
                        })
                        _connect_point_to_walk_net(f"{vname}_gnd", p0_10[0], p0_10[1], gz10, close_loop=False, force_link=True)

        def _drop_vertical_to_ground_and_link(name: str, px: float, py: float, pz: float, *, close_loop: bool = False) -> None:
            """Drops a TRUE vertical architectural stair/lift straight from `(px, py, pz)` down to
            local terrace ground `(px, py, gz)` (~4–14 m), then links that ground landing horizontally
            to `backbone_pts` (ZERO 400 m diagonal mega-staircases!)."""
            gz = round(meridian_terrace_z(px, py) + 0.22, 2)
            if abs(pz - gz) >= 1.8:
                self.walk_paths.append({
                    "name": f"vert_drop_{name}",
                    "closed": False,
                    "layer": LAYER_VERTICAL,
                    "vertical_kind": "stair_cascade",
                    "points": [
                        [round(px, 2), round(py, 2), round(gz, 2)],
                        [round(px, 2), round(py, 2), round(0.5 * (gz + pz), 2)],
                        [round(px, 2), round(py, 2), round(pz, 2)],
                    ],
                })
                _connect_point_to_walk_net(f"{name}_gnd", px, py, gz, layer=LAYER_GROUND, kind="courtyard_shortcut", close_loop=close_loop, force_link=True)
            else:
                _connect_point_to_walk_net(f"{name}_gnd", px, py, pz, layer=LAYER_GROUND, kind="courtyard_shortcut", close_loop=close_loop, force_link=True)

        # Ensure every showcase hub's elevated/subsurface edge (`v9_hub*`) has clean vertical loop links to ground!
        hub_non_ground = [
            wp for wp in self.walk_paths
            if str(wp.get("name", "")).startswith("v9_hub")
            and str(wp.get("layer", "")) not in (LAYER_GROUND, LAYER_VERTICAL, "")
        ]
        for hi_e, hwp in enumerate(hub_non_ground):
            hpts = hwp.get("points", [])
            if len(hpts) >= 2:
                _drop_vertical_to_ground_and_link(f"v9_hub_vert_{hi_e:02d}_a", hpts[0][0], hpts[0][1], hpts[0][2])
                _drop_vertical_to_ground_and_link(f"v9_hub_vert_{hi_e:02d}_b", hpts[-1][0], hpts[-1][1], hpts[-1][2])

        for hid, hrec in self.transit_gen.hubs.items():
            hc = hrec["centre"]
            _connect_point_to_walk_net(f"transit_hub_link_{hid}", hc[0], hc[1], hc[2], close_loop=True)
        for sp_i, sp in enumerate(self.npc_spots):
            px, py, pz = sp["point"]
            _connect_point_to_walk_net(f"district_portal_link_{sp_i:03d}", px, py, pz, close_loop=True)

        # V8/V9.5: Register ALL transit hub vertical shafts & stitch EVERY 3D vertical walk-path cleanly across layers!
        self.vertical_gen.register_transit_vertical_links(list(self.transit_gen.hubs.values()), self.enterable)
        for vi, vwp in enumerate(self.vertical_gen.walk_paths_3d):
            pts_v = vwp.get("points")
            if not pts_v:
                continue
            vk = str(vwp.get("vertical_kind") or "").lower()
            vname = str(vwp.get("name") or "").lower()
            combo_v = f"{vname} {vk}"
            p0, p1 = pts_v[0], pts_v[-1]
            is_non_ground_3d = any(
                k in combo_v
                for k in ("skybridge", "skywalk", "rooftop", "mezzanine", "maintenance", "catwalk", "underground", "underpass", "subway", "metro", "sunken", "escalator", "stair", "lift", "turbolift")
            )
            if ("skybridge" in combo_v or "rooftop" in combo_v or "mezzanine" in combo_v) and sky_net_pts:
                # Stitch nearby elevated skybridges/rooftops into the continuous L+1 skypath network at p0 (0 extra loops,
                # boosts continuous multi-block chain length!), and drop a clean vertical stair down to ground at p1!
                near_sky0 = _nearest_pts(sky_net_pts, p0[0], p0[1], p0[2], k=1)
                if near_sky0 and math.hypot(near_sky0[0][0] - p0[0], near_sky0[0][1] - p0[1]) <= 240.0:
                    _connect_point_to_walk_net(
                        f"v9_sky_stitch_{vi:03d}_a", p0[0], p0[1], p0[2],
                        layer=LAYER_SKYPATH, kind="raised_skypathway", pool=sky_net_pts, max_dist=240.0, force_link=True,
                    )
                    _drop_vertical_to_ground_and_link(f"vert_access_{vi:03d}_b", p1[0], p1[1], p1[2])
                    sky_net_pts.append(p0)
                    sky_net_pts.append(p1)
                else:
                    _drop_vertical_to_ground_and_link(f"vert_access_{vi:03d}_a", p0[0], p0[1], p0[2])
                    _drop_vertical_to_ground_and_link(f"vert_access_{vi:03d}_b", p1[0], p1[1], p1[2])
            elif is_non_ground_3d:
                _drop_vertical_to_ground_and_link(f"vert_access_{vi:03d}_a", p0[0], p0[1], p0[2], close_loop=True)
                if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 4.0 or abs(p1[2] - p0[2]) > 2.0:
                    _drop_vertical_to_ground_and_link(f"vert_access_{vi:03d}_b", p1[0], p1[1], p1[2])
            else:
                _connect_point_to_walk_net(f"vert_access_{vi:03d}_a", p0[0], p0[1], p0[2], close_loop=True)
                if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 8.0 or abs(p1[2] - p0[2]) > 2.5:
                    _connect_point_to_walk_net(f"vert_access_{vi:03d}_b", p1[0], p1[1], p1[2], close_loop=True)
            self.walk_paths.append(vwp)

        # Record all 8 organic asymmetric districts cleanly in manifest metadata
        self.districts = [
            {"id": "d1_crescent_capitol", "yaw_deg": +6.0, "kind": "crescent_capital_core", "name": "Crescent Capitol & Financial Core (+6° / -8° / +12° curving along Meridian Bay)", "buildings": self.region_buildings.get("d1_crescent_capitol", 0), "enterables": self.enterable_placer.by_district.get("d1_crescent_capitol", 0)},
            {"id": "d2_west_harbor_ridge", "yaw_deg": -19.0, "kind": "ridge_midtown", "name": "West Harbor-Ridge Midtown (-19° climbing NW up rising coastal ridge)", "buildings": self.region_buildings.get("d2_west_harbor_ridge", 0), "enterables": self.enterable_placer.by_district.get("d2_west_harbor_ridge", 0)},
            {"id": "d3_citadel_headland", "yaw_deg": -26.0, "kind": "naval_headland", "name": "Citadel Meridian Naval Bastion (-26° on craggy SW offshore headland)", "buildings": self.region_buildings.get("d3_citadel_headland", 0), "enterables": self.enterable_placer.by_district.get("d3_citadel_headland", 0)},
            {"id": "d4_east_estuary_starport_foundry", "yaw_deg": +21.0, "kind": "estuary_starport_foundry", "name": "East River-Estuary 6-Hangar Starport & Foundry Docks (+21° / -22°)", "buildings": self.region_buildings.get("d4_east_estuary_starport_foundry", 0), "enterables": self.enterable_placer.by_district.get("d4_east_estuary_starport_foundry", 0)},
            {"id": "d5_upper_river_valley_town", "yaw_deg": +28.0, "kind": "river_valley_town", "name": "Winding Upper River-Valley Commuter Town (asymmetric far NNE at +28°)", "buildings": self.region_buildings.get("d5_upper_river_valley_town", 0), "enterables": self.enterable_placer.by_district.get("d5_upper_river_valley_town", 0)},
            {"id": "d6_west_ridge_research_suburb", "yaw_deg": -16.0, "kind": "ridge_research_suburb", "name": "High Western Ridge Terraced Research Town (WNW ridge spur at -16°)", "buildings": self.region_buildings.get("d6_west_ridge_research_suburb", 0), "enterables": self.enterable_placer.by_district.get("d6_west_ridge_research_suburb", 0)},
            {"id": "d7_far_west_cove_maritime", "yaw_deg": +34.0, "kind": "sheltered_cove_maritime", "name": "Far-West Sheltered Cove Timber-Concrete Maritime Town (+34° hugging cove beach)", "buildings": self.region_buildings.get("d7_far_west_cove_maritime", 0), "enterables": self.enterable_placer.by_district.get("d7_far_west_cove_maritime", 0)},
            {"id": "d8_far_east_refinery_peninsula", "yaw_deg": -24.0, "kind": "offshore_refinery_spit", "name": "Far-East Offshore Petro-Refinery & Tanker Peninsula (-24° curved SE spit)", "buildings": self.region_buildings.get("d8_far_east_refinery_peninsula", 0), "enterables": self.enterable_placer.by_district.get("d8_far_east_refinery_peninsula", 0)},
        ]

    # -----------------------------------------------------------------------
    # PHASE G: TIGHT CORE & PER-PATCH `clear_boxes` (UE 5.8 Forest Between Patches!)
    # -----------------------------------------------------------------------
    def build_tight_per_cluster_clear_boxes(self) -> None:
        """Emits tight rotated core clear_boxes + exact rotated clear_boxes for all 46 Cohesive
        Mini-Neighborhood Patches so Arden's real UE 5.8 conifers grow lushly right up to every
        paved terrace edge and carpet every green corridor between patches!"""
        # 1. Rotated hero & core clear boxes (strictly hugging packed cores & Starport tarmac!)
        hero_boxes = [
            ("d1_capitol_core_central", CAPITOL_ORIGIN, CAPITOL_YAW, [-440.0, -120.0, -20.0], [+615.0, +420.0, 640.0], "Crescent Capitol, 540 m Spire, Diplomatic Starport & Sci-Fi Promenade"),
            ("d3_citadel_headland", (CITADEL_CENTER[0], CITADEL_CENTER[1]), CITADEL_YAW, [-210.0, -180.0, -25.0], [+210.0, +190.0, 220.0], "Citadel Meridian Naval Bastion SW Headland"),
            ("d4_east_starport_apron", STARPORT_ORIGIN, STARPORT_YAW, [-310.0, -178.0, -20.0], [+310.0, +192.0, 260.0], "Angled +21 deg East 6-Hangar Heavy Starport Apron"),
        ]
        for name, orig, yaw, lmin, lmax, reason in hero_boxes:
            cx_l, cy_l = 0.5 * (lmin[0] + lmax[0]), 0.5 * (lmin[1] + lmax[1])
            hx, hy = 0.5 * (lmax[0] - lmin[0]), 0.5 * (lmax[1] - lmin[1])
            wx, wy = local_to_world(cx_l, cy_l, orig, yaw)
            self.clear_boxes.append({
                "name": name,
                "min": [round(wx - hx, 1), round(wy - hy, 1), lmin[2]],
                "max": [round(wx + hx, 1), round(wy + hy, 1), lmax[2]],
                "yaw_deg": yaw,
                "reason": reason,
            })

        # 2. Compact per-district urban core sub-buckets (180 m cells strictly where dense core buildings exist)
        core_buckets: dict[tuple[str, int, int], list[tuple[float, float, float]]] = {}
        for dist_id, pts in self.core_footprint_pts.items():
            for x, y, z in pts:
                key = (dist_id, int(math.floor(x / 180.0)), int(math.floor(y / 180.0)))
                core_buckets.setdefault(key, []).append((x, y, z))
        for i, ((dist_id, bx, by), pts) in enumerate(sorted(core_buckets.items())):
            xs = [pt[0] for pt in pts]
            ys = [pt[1] for pt in pts]
            zs = [pt[2] for pt in pts]
            self.clear_boxes.append({
                "name": f"core_{dist_id}_{i:03d}",
                "min": [round(min(xs) - 28.0, 1), round(min(ys) - 28.0, 1), round(min(zs) - 16.0, 1)],
                "max": [round(max(xs) + 28.0, 1), round(max(ys) + 28.0, 1), round(max(zs) + 260.0, 1)],
                "yaw_deg": 0.0,
                "reason": f"Tight urban core clear cluster in {dist_id}",
            })

        # 3. Exact rotated clear_boxes matching each of our 46 Cohesive Mini-Neighborhood Patches!
        for rep in self.patch_reports:
            cx, cy, cz = rep["centre"]
            hx = 0.5 * rep["span_m"][0] + 14.0
            hy = 0.5 * rep["span_m"][1] + 14.0
            self.clear_boxes.append({
                "name": f"patch_{rep['patch_id']}",
                "min": [round(cx - hx, 1), round(cy - hy, 1), round(cz - 16.0, 1)],
                "max": [round(cx + hx, 1), round(cy + hy, 1), round(cz + 95.0, 1)],
                "yaw_deg": rep["yaw_deg"],
                "reason": f"Cohesive Tier-{rep['tier']} Mini-Neighborhood Patch ({rep['buildings']} bldgs on {rep['paved_tiles']} paved pads)",
            })

    # -----------------------------------------------------------------------
    # Walk Graph BFS Connectivity & Validation (Walks + NPCs + ALL Landing Pads!)
    # -----------------------------------------------------------------------
    def verify_walk_graph(self) -> dict[str, Any]:
        # Deduplicate sampled points via a 2.5 m voxel grid while tracking every walk_path touching each voxel
        # so 3D BFS across 10,000+ high-branching V9 walk edges runs in < 0.4 s with 100% exactness!
        voxel_to_idx: dict[tuple[int, int, int], int] = {}
        nodes: list[tuple[float, float, float]] = []
        node_paths: list[set[int]] = []
        direct_edges: list[tuple[int, int]] = []

        def _add_pt(x: float, y: float, z: float, pi: int) -> int:
            key = (int(round(x / 2.5)), int(round(y / 2.5)), int(round(z / 2.0)))
            idx = voxel_to_idx.get(key)
            if idx is None:
                idx = len(nodes)
                voxel_to_idx[key] = idx
                nodes.append((x, y, z))
                node_paths.append({pi})
            else:
                node_paths[idx].add(pi)
            return idx

        for pi, wp in enumerate(self.walk_paths):
            pts = wp["points"]
            for i in range(len(pts) - 1):
                a, b = pts[i], pts[i + 1]
                dist_xy = math.hypot(b[0] - a[0], b[1] - a[1])
                dist_z = abs(b[2] - a[2])
                steps = max(2, int(max(dist_xy / 12.0, dist_z / 4.0)))
                prev_idx: int | None = None
                for s in range(steps + 1):
                    t = s / steps
                    cur_idx = _add_pt(
                        a[0] + t * (b[0] - a[0]),
                        a[1] + t * (b[1] - a[1]),
                        a[2] + t * (b[2] - a[2]),
                        pi,
                    )
                    if prev_idx is not None and prev_idx != cur_idx:
                        direct_edges.append((prev_idx, cur_idx))
                    prev_idx = cur_idx

        n = len(nodes)
        adj: list[list[int]] = [[] for _ in range(n)]
        for u, v in direct_edges:
            adj[u].append(v)
            adj[v].append(u)

        # Spatial bucketing for O(n) proximity stitching across 9.6 km metro transit links!
        cs = 30.0
        grid: dict[tuple[int, int], list[int]] = {}
        for i, (nx, ny, nz) in enumerate(nodes):
            grid.setdefault((int(math.floor(nx / cs)), int(math.floor(ny / cs))), []).append(i)

        for i, (nx, ny, nz) in enumerate(nodes):
            gx, gy = int(math.floor(nx / cs)), int(math.floor(ny / cs))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    for j in grid.get((gx + dx, gy + dy), ()):
                        if j <= i:
                            continue
                        d2 = (nx - nodes[j][0]) ** 2 + (ny - nodes[j][1]) ** 2
                        dz = abs(nz - nodes[j][2])
                        if d2 <= 28.0 ** 2 and dz <= 6.5:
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

        paths_reached: set[int] = set()
        for i in range(n):
            if visited[i]:
                paths_reached.update(node_paths[i])

        def _point_reachable(px: float, py: float, tol: float = 34.0) -> bool:
            gx, gy = int(math.floor(px / cs)), int(math.floor(py / cs))
            for dy in (-2, -1, 0, 1, 2):
                for dx in (-2, -1, 0, 1, 2):
                    for idx in grid.get((gx + dx, gy + dy), ()):
                        if visited[idx] and math.hypot(px - nodes[idx][0], py - nodes[idx][1]) <= tol:
                            return True
            return False

        spots_reached = sum(1 for sp in self.npc_spots if _point_reachable(sp["point"][0], sp["point"][1], 32.0))
        pads_reached = sum(1 for pd in self.pads if _point_reachable(pd["centre"][0], pd["centre"][1], 48.0))

        return {
            "points_on_walks": n,
            "walks_total": len(self.walk_paths),
            "walks_joined": len(paths_reached),
            "all_walks_in_one_net": len(paths_reached) == len(self.walk_paths),
            "spots_total": len(self.npc_spots),
            "spots_reached": spots_reached,
            "all_spots_reachable": spots_reached == len(self.npc_spots),
            "pads_total": len(self.pads),
            "pads_reached": pads_reached,
            "all_pads_reachable": pads_reached == len(self.pads),
        }

    def audit_city_block_density(
        self,
        bounds_lookup: dict[str, tuple[list[float], list[float]]],
    ) -> dict[str, Any]:
        """V11 Honest Urban City-Block Built-Coverage & Empty-Grey-Void Auditor:
        Samples a 6×6 grid across EVERY non-exempt `urb_city_block_plinth_48m` footprint against
        REAL placed solid architectural/industrial buildings (`extract_building_obbs`, excluding
        roads, plinths, trees, and micro-props!) to enforce ZERO giant flat grey empty expanses
        and `urban_block_built_coverage >= 0.58`."""
        obbs = extract_building_obbs(self.instances, self._block_part_ids, bounds_lookup, min_height_m=4.5)
        bidx = BuildingSpatialIndex(obbs)

        # Build explicit, transparent exemption list (ONLY intentional parks, named civic plazas,
        # landing pads, starport aprons, offshore piers, and bridge abutments!)
        exempt_zones: list[tuple[float, float, float]] = list(self.landscaped_plaza_centers)
        bx_pk, by_pk = capitol_local_to_world(-160.0, 312.0)
        exempt_zones.append((bx_pk, by_pk, 62.0))  # Capitol Botanical Park
        gs_x, gs_y = capitol_local_to_world(168.0, 130.0)
        exempt_zones.append((gs_x, gs_y, 50.0))    # Capitol Dome Sightline Botanical Gardens
        cs_x, cs_y = capitol_local_to_world(120.0, 412.0)
        exempt_zones.append((cs_x, cs_y, 38.0))    # Upper Capitol Civic Square
        for ak in ("grand_bazaar_plaza", "sunken_plaza", "viaduct_underpass_plaza", "estuary_bridge_abutment", "downtown_galleria", "bayfront_rooftop_sky_garden"):
            anc = self.showcase_anchors.get(ak)
            if isinstance(anc, dict) and isinstance(anc.get("origin"), (list, tuple)) and len(anc["origin"]) >= 2:
                exempt_zones.append((float(anc["origin"][0]), float(anc["origin"][1]), 38.0))
        # Transit hubs & transfer station forecourts
        for h_rec in self.transit_gen.hubs.values():
            hc = h_rec.get("centre") or [0.0, 0.0, 0.0]
            exempt_zones.append((float(hc[0]), float(hc[1]), 34.0))
        # Tier-1 Cohesive Mini-Neighborhood Patch central monument village squares (`st2_civic_plaza_monument_16m`)
        for row_m in self.instances:
            if self._block_part_ids[row_m[0]] == "st2_civic_plaza_monument_16m":
                exempt_zones.append((float(row_m[2]), float(row_m[3]), 24.0))
        # Explicit bridge abutments & riverside underpass
        for ex_x, ex_y, ex_r in (
            (702.0, 391.0, 40.0),
            (718.0, 895.0, 36.0),
            (1424.0, 684.0, 36.0),
            (-3470.0, -322.0, 36.0),
            (-4095.0, -378.0, 36.0),
            (635.0, 412.0, 38.0),
            (-1115.0, 290.0, 38.0),
        ):
            exempt_zones.append((ex_x, ex_y, ex_r))
        # Spaceship landing pads (never stack buildings onto ship pads!)
        for pd in self.pads:
            c_pd = pd.get("centre") or [0.0, 0.0, 0.0]
            exempt_zones.append((float(c_pd[0]), float(c_pd[1]), 42.0))

        # 6×6 interior grid across ±20.0 m of each 48 m plinth
        grid_offs = [-18.0, -10.8, -3.6, +3.6, +10.8, +18.0]
        coverages: list[float] = []
        by_dist: dict[str, list[float]] = {}
        empty_voids: list[dict[str, Any]] = []
        sparse_blocks = 0
        exempt_count = 0

        # Audit BOTH any remaining explicit plinths AND all modern plinth-free dense urban block parcels!
        audit_targets: list[tuple[float, float, float, float]] = [
            (float(bx), float(by), float(byaw), 1.0)
            for bx, by, byaw in self.audited_block_parcels
        ]
        for row in self.instances:
            pid = self._block_part_ids[row[0]]
            if pid != "urb_city_block_plinth_48m":
                continue
            audit_targets.append((float(row[2]), float(row[3]), float(row[5]), float(row[8]) if len(row) >= 9 else 1.0))

        for px, py, yaw, sc_p in audit_targets:
            if (
                sc_p < 0.80  # scaled rooftop sky-garden support podiums
                or in_capitol_hero_zone(px, py)
                or in_east_starport_apron(px, py)
                or is_water(px, py, shore_margin=4.0, river_margin=4.0)
                or any((px - ex) ** 2 + (py - ey) ** 2 <= er * er for ex, ey, er in exempt_zones)
            ):
                exempt_count += 1
                continue

            rad = math.radians(yaw)
            c, s = math.cos(rad), math.sin(rad)
            hits = 0
            total = 36
            for gx in grid_offs:
                for gy in grid_offs:
                    wx = px + gx * c - gy * s
                    wy = py + gx * s + gy * c
                    if bidx.dist_to_tall_wall(wx, wy, 4.5) <= 0.35:
                        hits += 1
            cov = hits / total
            coverages.append(cov)
            dist_id, _ = dominant_district(px, py)
            by_dist.setdefault(dist_id, []).append(cov)
            if cov < 0.35:
                sparse_blocks += 1
            if cov < 0.15:
                empty_voids.append({
                    "x": round(px, 1),
                    "y": round(py, 1),
                    "district": dist_id,
                    "coverage": round(cov, 3),
                })

        coverages_sorted = sorted(coverages)
        mean_cov = sum(coverages) / max(1, len(coverages))
        med_cov = coverages_sorted[len(coverages_sorted) // 2] if coverages_sorted else 0.0
        dist_means = {
            d: round(sum(vals) / max(1, len(vals)), 3)
            for d, vals in sorted(by_dist.items())
        }
        return {
            "audited_urban_block_plinths": len(coverages),
            "exempt_plaza_starport_pier_plinths": exempt_count,
            "urban_block_built_coverage": round(mean_cov, 4),
            "median_block_built_coverage": round(med_cov, 4),
            "empty_grey_void_count": len(empty_voids),
            "sparse_block_count_lt_35pct": sparse_blocks,
            "district_mean_built_coverage": dist_means,
            "empty_void_samples": empty_voids[:25],
        }

    def build(self) -> dict[str, Any]:
        self.unified_graph_audit: dict[str, Any] = {}
        self.build_curved_waterfronts_and_bridges()
        self.build_ring1_crescent_core()
        self.build_8_district_heroes_and_starport()
        self.build_connected_transit_network()
        self.build_vertical_layers_and_exploration_anchors()
        self.build_v9_maze_fork_hubs()
        self.build_v10_gradient_corridor_and_neighborhood_showcases()
        self.build_multi_angle_urban_cores()
        self.build_v9_citywide_pathway_graph_weaving()
        self.build_cohesive_neighborhood_patches()
        self.build_district_seam_infill()
        self.build_regional_transit_walk_links()
        self.build_tight_per_cluster_clear_boxes()

        # V12.5 Universal OBB Road-Closure & Vacant Urban-Lot Completeness Pass!
        # Runs BEFORE skybridges, void_infill_engine, and street_curb_aligner so newly fitted
        # buildings automatically participate in skybridges & never get overlaid with ghost props!
        _pre_val_bounds = {
            pid: (self.cat.get(pid)["bounds_min"], self.cat.get(pid)["bounds_max"])
            for pid in self._block_part_ids
        }
        if self.profile.tier == "capital":
            self.dangling_street_audit = repair_and_audit_dangling_streets(
                self,
                dominant_district_fn=dominant_district,
                ring_fn=self._ring_of,
                micro_field=self.micro_field,
                bounds_lookup=_pre_val_bounds,
            )
            self.dangling_viaduct_audit = repair_and_audit_dangling_viaducts(
                self,
                dominant_district_fn=dominant_district,
                ring_fn=self._ring_of,
                terrace_z_fn=meridian_terrace_z,
            )
            _pre_val_bounds = {
                pid: (self.cat.get(pid)["bounds_min"], self.cat.get(pid)["bounds_max"])
                for pid in self._block_part_ids
            }
            # Explicit named-park/plaza/pad exemption list ONLY (NO bloated 34-38 m bridge-abutment
            # or transit-hub blank aprons — exact OBBs already protect viaducts, onramps & hubs cleanly!)
            _lot_exempt_circles: list[tuple[float, float, float]] = list(self.landscaped_plaza_centers)
            _bx_pk, _by_pk = capitol_local_to_world(-160.0, 312.0)
            _lot_exempt_circles.append((_bx_pk, _by_pk, 58.0))
            _gs_x, _gs_y = capitol_local_to_world(168.0, 130.0)
            _lot_exempt_circles.append((_gs_x, _gs_y, 46.0))
            _cs_x, _cs_y = capitol_local_to_world(120.0, 412.0)
            _lot_exempt_circles.append((_cs_x, _cs_y, 34.0))
            for _ak in ("grand_bazaar_plaza", "sunken_plaza", "viaduct_underpass_plaza", "downtown_galleria", "bayfront_rooftop_sky_garden"):
                _anc = self.showcase_anchors.get(_ak)
                if isinstance(_anc, dict) and isinstance(_anc.get("origin"), (list, tuple)) and len(_anc["origin"]) >= 2:
                    _lot_exempt_circles.append((float(_anc["origin"][0]), float(_anc["origin"][1]), 30.0))
            for _pd in self.pads:
                _cpd = _pd.get("centre") or [0.0, 0.0, 0.0]
                _lot_exempt_circles.append((float(_cpd[0]), float(_cpd[1]), 42.0))

            def _is_lot_exempt(qx: float, qy: float) -> bool:
                if in_capitol_hero_zone(qx, qy) or in_east_starport_apron(qx, qy):
                    return True
                cx0, cx1, cy0, cy1 = self._v10_corridor_box
                if cx0 <= qx <= cx1 and cy0 <= qy <= cy1:
                    return True
                return False

            def _is_lot_sightline(qx: float, qy: float) -> bool:
                clx_q, cly_q = world_to_local(qx, qy, CAPITOL_ORIGIN, CAPITOL_YAW)
                return (60.0 <= clx_q <= 340.0 and -20.0 <= cly_q <= 230.0)

            self.vacant_lot_infill_report = fill_vacant_urban_lots_obb(
                self,
                _pre_val_bounds,
                dominant_district_fn=dominant_district,
                urban_density_fn=urban_density,
                terrace_z_fn=meridian_terrace_z,
                natural_z_fn=meridian_natural_terrain_z,
                is_water_fn=lambda qx, qy: is_water(qx, qy, shore_margin=22.0, river_margin=26.0),
                is_exempt_fn=_is_lot_exempt,
                is_sightline_fn=_is_lot_sightline,
                exempt_circles=_lot_exempt_circles,
                micro_field=self.micro_field,
                ring_fn=self._ring_of,
                step_m=12.0,
                min_density=0.54,
                max_new_buildings=1650,
            )
            _post_val_bounds = {
                pid: (self.cat.get(pid)["bounds_min"], self.cat.get(pid)["bounds_max"])
                for pid in self._block_part_ids
            }
            self.empty_urban_void_audit = audit_empty_urban_48m_voids(
                self.instances,
                self._block_part_ids,
                _post_val_bounds,
                urban_density_fn=urban_density,
                is_water_fn=lambda qx, qy: is_water(qx, qy, shore_margin=22.0, river_margin=26.0),
                is_exempt_fn=_is_lot_exempt,
                natural_z_fn=meridian_natural_terrain_z,
                exempt_circles=_lot_exempt_circles,
                dominant_district_fn=dominant_district,
            )
        else:
            self.dangling_street_audit = {"before_dangling_ends": 0, "bridged_gaps": 0, "capped_termini": 0, "after_dangling_ends": 0, "passed": True}
            self.dangling_viaduct_audit = {"before_dangling_viaduct_ends": 0, "extended_into_hubs": 0, "attached_onramps": 0, "attached_terminal_hubs": 0, "after_dangling_viaduct_ends": 0, "passed": True}
            self.vacant_lot_infill_report = {"engine": "urban_lot_obb_infiller_v1", "new_vacant_lot_buildings": 0, "by_district": {}}
            self.empty_urban_void_audit = {"empty_48m_urban_cells": 0, "panel1_downtown_empty_cells": 0, "by_district": {}, "samples": []}

        # V10 Micro-Neighborhood Hard-Gate Sanitization (runs BEFORE V11 wall-anchored skybridge spanner & audit!)
        # Guarantees 0 luxury towers in seedy slums, 0 rusty catwalks in rich plazas & 0 grunge props in luxury plazas!
        sanitized_instances: list[list[Any]] = []
        sanitized_removed = 0
        for row in self.instances:
            pid = self._block_part_ids[row[0]]
            px, py = float(row[2]), float(row[3])
            ns = self.micro_field.sample(px, py)
            if pid in LUXURY_CORPORATE_TOWER_PARTS and ns.wealth < 0.35:
                sanitized_removed += 1
                continue
            if pid in RUSTY_INDUSTRIAL_CATWALK_PARTS and ns.wealth > 0.70:
                sanitized_removed += 1
                continue
            if pid.startswith(GRUNGE_PROP_PREFIXES) and ns.wealth > 0.75 and ns.seediness < 0.20:
                sanitized_removed += 1
                continue
            sanitized_instances.append(row)
        self.instances = sanitized_instances

        # V11 Constructive Wall-Anchored Skybridges across 12 m dense city-block streets!
        self.build_wall_anchored_citywide_skybridges()

        # V11 Constructive Wall-Anchored Seedy & Industrial Steel Mezzanine Catwalks (+3.85 m / +7.35 m)!
        self.build_wall_anchored_seedy_industrial_catwalks()

        # V11 Hard Geometric Skybridge Audit & Pruning (100% wall-anchored, ZERO bridges to nowhere!)
        bounds_lookup = {
            pid: (self.cat.get(pid)["bounds_min"], self.cat.get(pid)["bounds_max"])
            for pid in self._block_part_ids
        }
        self.instances, v11_skybridge_audit = audit_and_prune_skybridges(
            self.instances,
            self._block_part_ids,
            bounds_lookup,
            max_wall_gap_m=0.20,
            min_building_headroom_m=3.5,
            prune_unanchored=True,
        )

        # V11 Hard Physical Transit Topology Audit (0 disconnected rail stubs, 0 off-track trams!)
        v11_transit_topology_audit = audit_physical_transit_topology(
            self.instances,
            self._block_part_ids,
            max_segment_gap_m=0.15,
            min_continuous_line_m=140.0,
        )

        # V11 Honest City-Block Built-Coverage & Empty-Grey-Void Audit!
        v11_city_block_audit = self.audit_city_block_density(bounds_lookup)

        # V11.5 Procedural 2 m Rotated-OBB Void-Infill & Urban Density Post-Pass!
        self._last_infill_grid = None
        if self.profile.tier == "capital":
            void_infill_report = run_port_meridian_void_infill(
                self,
                is_water_fn=is_water,
                dominant_district_fn=dominant_district,
                terrain_z_fn=meridian_terrace_z,
                max_total_instances=62500,
                seed=self.profile.seed + 77,
            )
            self._last_infill_grid = void_infill_report.pop("_grid", None)
            street_vibe_report = run_port_meridian_street_vibe_pass(
                self,
                is_water_fn=is_water,
                dominant_district_fn=dominant_district,
                terrain_z_fn=meridian_terrace_z,
                max_total_instances=64850,
                max_new_lights=420,
                seed=self.profile.seed + 109,
            )
        else:
            void_infill_report = {
                "engine": "void_infill_engine_v1",
                "city": self.profile.site_id,
                "added_instances": 0,
                "megascans_scatter_zones": [],
            }
            street_vibe_report = {
                "engine": "street_vibe_dresser_v1",
                "city": self.profile.site_id,
                "added_props": 0,
                "added_lights": 0,
            }

        # Enrich EVERY enterable interior record with its live Micro-Neighborhood & matched interior archetype!
        for _ek, erec in self.enterable.items():
            ec = erec.get("centre")
            if ec and len(ec) >= 2:
                ns_e = self.micro_field.sample(float(ec[0]), float(ec[1]))
                bds = erec.get("bounds_m") or [16.0, 16.0, 8.0]
                ip_e = self.micro_field.interior_profile(ns_e, float(bds[0]), float(bds[1]))
                erec["micro_neighborhood"] = {
                    "neighborhood_id": ns_e.neighborhood_id,
                    "neighborhood_name": ns_e.neighborhood_name,
                    "macro_role": ns_e.macro_role,
                    "wealth": round(ns_e.wealth, 3),
                    "seediness": round(ns_e.seediness, 3),
                    "industrial_density": round(ns_e.industrial_density, 3),
                    "matched_interior_archetype": ip_e.interior_archetype_label,
                    "furnishing_wealth_tier": ip_e.furnishing_wealth_tier,
                    "lighting_kelvin": ip_e.lighting_kelvin,
                }

        # Run full placement invariant audit across ALL placed instances!
        placement_tuples = [
            (self._block_part_ids[row[0]], float(row[2]), float(row[3]), self._palettes[row[1]])
            for row in self.instances
        ]
        micro_placement_audit = self.micro_field.audit_placements(placement_tuples)
        micro_placement_audit["sanitized_legacy_cross_bleed"] = sanitized_removed

        # V12 Intersection Roadway Clearance Pass: ensure ZERO ground-level street props (pergolas,
        # benches, planters, stalls, cargo) sit inside any of the 12x12 m seamless intersections!
        _INTER_IDS = {
            "urb_side_street_cross_12m",
            "urb_side_street_t_12m",
            "urb_side_street_corner_12m",
            "urb_side_street_straight_12m",
            "urb_side_street_cap_12m",
        }
        _inter_grid: dict[tuple[int, int], list[tuple[float, float, float]]] = {}
        for _row in self.instances:
            _pid = self._block_part_ids[_row[0]]
            if _pid in _INTER_IDS:
                _ix, _iy, _iz = float(_row[2]), float(_row[3]), float(_row[4])
                _inter_grid.setdefault((int(math.floor(_ix / 24.0)), int(math.floor(_iy / 24.0))), []).append((_ix, _iy, _iz))
        if _inter_grid:
            _kept_insts: list[list[Any]] = []
            _cleared_inter_props = 0
            for _row in self.instances:
                _pid = self._block_part_ids[_row[0]]
                if _pid.startswith(("mkst_", "mkf_", "mkhs_", "mku_", "mkvm_")):
                    _px, _py, _pz = float(_row[2]), float(_row[3]), float(_row[4])
                    _gx, _gy = int(math.floor(_px / 24.0)), int(math.floor(_py / 24.0))
                    _hit = False
                    for _dx in (-1, 0, 1):
                        for _dy in (-1, 0, 1):
                            for _ix, _iy, _iz in _inter_grid.get((_gx + _dx, _gy + _dy), ()):
                                if abs(_pz - _iz) < 3.4 and ((_px - _ix) ** 2 + (_py - _iy) ** 2) < (6.4 * 6.4):
                                    _hit = True
                                    break
                            if _hit:
                                break
                        if _hit:
                            break
                    if _hit:
                        _cleared_inter_props += 1
                        continue
                _kept_insts.append(_row)
            self.instances = _kept_insts
            micro_placement_audit["cleared_intersection_roadway_props"] = _cleared_inter_props

        # V12 Bug #1 Fix — Urban Core Protruding-Beige-Slab Sanitizer:
        # Remove remaining non-hero, non-waterfront giant beige concrete slabs (`urb_city_block_plinth_48m`,
        # `gw_concrete_terrace_pad_24m`, `gw_concrete_terrace_pad_12m`) sitting under buildings inside
        # the dense urban core (`urban_density >= 0.48`), preserving rooftop sky-garden decks (`z > terrace + 5 m`),
        # Capitol hero plazas, starport aprons, waterfront quays, and rural hillside patches!
        _PROTRUDING_SLAB_IDS = {
            "urb_city_block_plinth_48m",
            "gw_concrete_terrace_pad_24m",
            "gw_concrete_terrace_pad_12m",
        }
        _slab_kept: list[list[Any]] = []
        _removed_beige_slabs = 0
        for _row in self.instances:
            _pid = self._block_part_ids[_row[0]]
            if _pid in _PROTRUDING_SLAB_IDS:
                _sx, _sy, _sz = float(_row[2]), float(_row[3]), float(_row[4])
                _sc_s = float(_row[8]) if len(_row) >= 9 else 1.0
                _tz_s = meridian_terrace_z(_sx, _sy)
                _is_rooftop = (_sz > _tz_s + 5.0) or (_sc_s < 0.72)
                if (
                    (not _is_rooftop)
                    and urban_density(_sx, _sy) >= 0.48
                    and (not in_capitol_hero_zone(_sx, _sy))
                    and (not in_east_starport_apron(_sx, _sy))
                    and (not is_water(_sx, _sy, shore_margin=10.0, river_margin=10.0))
                ):
                    _removed_beige_slabs += 1
                    continue
            _slab_kept.append(_row)
        self.instances = _slab_kept
        micro_placement_audit["removed_urban_core_beige_slabs"] = _removed_beige_slabs

        # V12 Street-Curb Furniture Alignment Pass (Bug #2 Fix):
        # Snap 100% of covered bus-stop benches, shelters, pergolas, tram canopies, and roadside benches
        # strictly parallel (`yaw_err <= 0.5 deg`) to the nearest live street curb & clear of asphalt lanes!
        align_res = align_street_furniture_to_curbs(self.instances, self._block_part_ids)
        align_audit = audit_street_furniture_alignment(self.instances, self._block_part_ids)
        self.street_curb_alignment_report = {**align_res, **align_audit}
        micro_placement_audit["street_curb_alignment"] = self.street_curb_alignment_report

        # Run citywide spatial smoothness & variance audit across walkable land probes (step_m=40.0 m)
        x0_b, x1_b, y0_b, y1_b = self.micro_field.bounds
        step_probe = 160.0 if self.profile.tier == "capital" else 64.0
        probe_pts: list[tuple[float, float]] = []
        y_cur = y0_b + 80.0
        while y_cur <= y1_b - 60.0:
            x_cur = x0_b + 120.0
            while x_cur <= x1_b - 120.0:
                if not is_water(x_cur, y_cur, shore_margin=16.0, river_margin=18.0):
                    if self.profile.tier != "capital" or urban_density(x_cur, y_cur) >= 0.42 or patch_crust_weight(x_cur, y_cur) >= 0.20:
                        probe_pts.append((x_cur, y_cur))
                x_cur += step_probe
            y_cur += step_probe
        micro_smooth_audit = self.micro_field.audit_spatial_smoothness(probe_pts, step_m=40.0)
        micro_field_summary = self.micro_field.to_dict()
        micro_neighborhoods_doc = {
            **micro_field_summary,
            "spatial_smoothness_audit": micro_smooth_audit,
            "placement_invariant_audit": micro_placement_audit,
            "v10_neighborhood_anchors": self.v10_neighborhood_anchors,
        }

        all_district_ids = [d["id"] for d in self.districts]
        self.transit_report = self.transit_gen.validate_and_report(all_district_ids) if self.profile.tier == "capital" else {"all_hubs_connected": True, "all_districts_transit_served": True, "disconnected_track_stubs": 0, "road_cars": 0}
        variant_summary = self.enterable_placer.summary()
        vert_summary = self.vertical_gen.summary()
        all_mkst_expected = sorted(p for grp in MICRO_KIT_URBAN_STREETSCAPE_PARTS.values() for p in grp)
        missing_mkst = [p for p in all_mkst_expected if p not in self._mkst_used]

        xs, ys, zs = [], [], []
        total_tris = 0
        nan_count = 0
        for row in self.instances:
            bidx = row[0]
            pid = self._block_part_ids[bidx]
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

        # UE 5.8 ASpaceSite::Build() intentionally skips 2-point walk_paths (Loop.Num() < 3)
        # from live NPC Paths[] (used on outposts for bTreesAndRocksOnly flight-lane clearings).
        # Subdivide genuine walkable 2-point city pedestrian/catwalk/stair/alley links [A, B]
        # into clean 3-point polylines [A, Mid(A, B), B] at export time while keeping dedicated
        # non-pedestrian rail guideways (skytransit_maglev_corridor, subway_corridor) at 2 pts.
        _NON_PEDESTRIAN_WALK_KINDS = {"skytransit_maglev_corridor", "subway_corridor"}
        for wp in self.walk_paths:
            pts = wp.get("points")
            if not isinstance(pts, list) or len(pts) != 2:
                continue
            if "_clear_" in str(wp.get("name", "")).lower():
                continue
            if str(wp.get("vertical_kind", "")).lower() in _NON_PEDESTRIAN_WALK_KINDS:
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
        # Note: each `urb_side_street_24m` (`24 × 12 m = 288 m²`) is ~0.28× the area of a `32 × 32 m` boulevard tile,
        # so weighting `side_streets_12m // 3` measures true area-normalized road tiles consistently across V10->V11!
        road_tiles = (
            self.street_stats["scifi_grand_promenades"]
            + self.street_stats["octagonal_concourse_plazas"]
            + (self.street_stats["side_streets_12m"] // 3)
            + self.street_stats["gw_stone_concourses"]
            + self.street_stats["gw_stone_plaza_nodes"]
            + self.street_stats["gw_industrial_deckways"]
            + self.street_stats["gw_industrial_junctions"]
            + self.street_stats["gw_frontier_boardwalks"]
            + self.street_stats["gw_gravel_trails"]
        )
        bldg_to_road = round(total_buildings / max(1, road_tiles), 2)

        missing_glbs = []
        for pid in self._block_part_ids:
            rel = self.cat.get(pid).get("visual_glb", "")
            if not rel or not (PROJECT / rel).exists():
                missing_glbs.append((pid, rel))

        palettes_out = {name: ARDEN_CIVIC_PALETTES[name] for name in self._palettes}

        min_patch_bldgs = min((r["buildings"] for r in self.patch_reports), default=0)
        patches_with_ents = sum(1 for r in self.patch_reports if r.get("enterables", 0) > 0)
        districts_with_ents = sum(1 for d in self.districts if d.get("enterables", 0) > 0)
        tier_counts = {
            "tier1_large_terraces": sum(1 for r in self.patch_reports if r["tier"] == 1),
            "tier2_urban_villages": sum(1 for r in self.patch_reports if r["tier"] == 2),
            "tier3_outer_hamlets": sum(1 for r in self.patch_reports if r["tier"] == 3),
        }

        terrace_field = build_port_meridian_terrace_field(
            terrain_z_fn=meridian_terrain_z,
            terrace_z_fn=meridian_terrace_z,
            urban_density_fn=urban_density,
            patch_weight_fn=patch_crust_weight,
            is_water_fn=is_water,
            pads=self.pads,
        )

        doc: dict[str, Any] = {
            "schema": "spacegame_modular_site_v2",
            "version": "meridian_v11",
            "name": self.profile.site_id,
            "title": self.profile.title,
            "subtitle": self.profile.subtitle,
            "kind": "capital_city" if self.profile.tier == "capital" else "city",
            "archetype": f"arden_{self.profile.tier}_metropolis_v11_dense_city_blocks_continuous_transit_wall_anchored_skybridges",
            "biome_target": "temperate_coastal_bay_estuary",
            "flat_radius_m": self.profile.ring1_half_x,
            "blend_radius_m": self.profile.ring3_radius_x,
            "terrace_field": terrace_field.to_json_dict(),
            "wealth": 3 if self.profile.tier == "capital" else 2,
            "seed": self.profile.seed,
            "built_from": "city_gen_v6_dense_city_blocks_continuous_transit_wall_anchored_skybridges_micro_field_v1_and_180_interior_variants",
            "procedural_city_gen_engine": {
                "package": "Tools/sites/city_gen",
                "modules": [
                    "city_terrace_field",
                    "micro_neighborhood_field",
                    "interior_variant_multiplier",
                    "alley_and_block_generator",
                    "transit_network_generator",
                    "neighborhood_patch_generator",
                    "vertical_layers_generator",
                    "pathway_graph_engine",
                ],
                "interior_variants_catalog": "Content/Places/interior_variants_catalog.json",
                "city_role": (
                    "Example City #1 (Port Meridian V11) — True dense multi-building 96×48 m city blocks separated by "
                    "12 m walkable streets, 100% wall-anchored skybridges (0 unanchored), continuous unbroken street-tram "
                    "& maglev transit loops (0 rail stubs / 0 off-track trams), 132 continuous C∞ micro-neighborhoods & 400+ enterables"
                ),
            },
            "signage_remap_rules": URBAN_SIGNAGE_REMAP_RULES,
            "in_orbit": False,
            "map_color": [0.22, 0.72, 0.64],
            "comment": (
                "Port Meridian V11 — Dense Multi-Building City Blocks, Continuous Unbroken Transit Loops & 100% "
                "Wall-Anchored Skybridges: Replaces sparse concrete plinth voids with packed 96×48 m multi-building "
                "city blocks separated by human-scale 12 m streets, winding interior pedestrian alleys & landscaped pocket "
                "courtyards (0 empty grey voids, >=58% built coverage), enforces geometric OBB docking on EVERY skybridge "
                "(0 unanchored bridges), lays unbroken continuous flush street-tram loops & maglev corridors (0 rail stubs, "
                "0 off-track trams), and preserves 132 C∞ micro-neighborhoods, 100% BFS walkability & 0 road cars!"
            ),
            "bounds": {
                "x": [round(min(xs), 1), round(max(xs), 1)],
                "y": [round(min(ys), 1), round(max(ys), 1)],
                "z": [round(min(zs), 1), round(max(zs), 1)],
            },
            "clear_boxes": self.clear_boxes,
            "blocks": self._blocks,
            "block_part_ids": self._block_part_ids,
            "palette_names": self._palettes,
            "palettes": palettes_out,
            "instances": self.instances,
            "rings": {
                "ring1": {
                    "label": "Walkable Crescent Capital Core (+6 deg) — Sci-Fi Promenade w/ Continuous Tram Loop, Capitol, 540 m Spire, Wall-Anchored Skybridges & Dense Blocks",
                    "buildings": self.building_counts["ring1"],
                    "instances": self.instance_counts["ring1"],
                    "cull_dist_m": 4000.0,
                    "collision": "complex_as_simple",
                },
                "ring2": {
                    "label": "Walkable Multi-Angle Dense City-Block Cores w/ 12 m Streets, Interior Alleys & Enterables — West Harbor-Ridge (-19 deg), East 6-Hangar Starport & Foundry (+21/-22 deg), Citadel Headland (-26 deg)",
                    "buildings": self.building_counts["ring2"],
                    "instances": self.instance_counts["ring2"],
                    "cull_dist_m": 16000.0,
                    "collision": "simple_box",
                },
                "ring3": {
                    "label": "Walkable Satellite Dense City-Block Cores & 46 Enterable Cohesive Mini-Neighborhood Patches — River-Valley Town (+28 deg), West Ridge Research (-16 deg), Far-West Cove Maritime (+34 deg), Refinery Spit (-24 deg)",
                    "buildings": self.building_counts["ring3"],
                    "instances": self.instance_counts["ring3"],
                    "cull_dist_m": 45000.0,
                    "collision": "none_hlod",
                },
            },
            "districts": self.districts,
            "transit_network": self.transit_report,
            "skypath_network_report": self.skypath_network_report,
            "street_curb_alignment_report": self.street_curb_alignment_report,
            "dangling_street_audit": self.dangling_street_audit,
            "dangling_viaduct_audit": self.dangling_viaduct_audit,
            "vacant_lot_infill_report": self.vacant_lot_infill_report,
            "empty_urban_void_audit": self.empty_urban_void_audit,
            "unified_city_graph_report": self.unified_graph_audit,
            "v11_city_block_audit": v11_city_block_audit,
            "v11_skybridge_audit": v11_skybridge_audit,
            "v11_transit_topology_audit": v11_transit_topology_audit,
            "void_infill_report": void_infill_report,
            "street_vibe_report": street_vibe_report,
            "megascans_scatter_zones": void_infill_report.get("megascans_scatter_zones", []),
            "v11_street_view_candidates": self.v11_street_view_candidates,
            "v11_catwalk_anchors": self.v11_catwalk_anchors,
            "v11_catwalk_summary": {
                "wall_anchored_catwalk_spans": len(self.v11_catwalk_anchors),
                "dual_tier_catwalk_spans": sum(1 for a in self.v11_catwalk_anchors if a.get("has_upper_tier")),
                "catwalk_spans_with_stairs": sum(1 for a in self.v11_catwalk_anchors if a.get("has_stairs")),
                "total_catwalk_segments": sum(
                    1 for r in self.instances if self._block_part_ids[r[0]] == "mkvm_open_mezzanine_catwalk_6m"
                ),
                "districts": sorted({a["district"] for a in self.v11_catwalk_anchors}),
            },
            "interior_variants_summary": variant_summary,
            "vertical_layers_summary": vert_summary,
            "vertical_links": self.vertical_gen.vertical_links,
            "exploration_showcase_anchors": self.showcase_anchors,
            "maze_fork_anchors": self.maze_fork_anchors,
            "v10_neighborhood_anchors": self.v10_neighborhood_anchors,
            "micro_neighborhoods": micro_neighborhoods_doc,
            "pathway_graph_summary": {
                "districts_woven": len(self.pathway_district_reports),
                "maze_fork_hubs": len(self.maze_fork_anchors),
                "mkvm_unique_parts_used": sorted(self._mkvm_used),
                "mkvm_instances_placed": self.street_stats["mkvm_vertical_pathway_props"],
                "district_reports": self.pathway_district_reports,
            },
            "mkst_parts_summary": {
                "expected_count": len(all_mkst_expected),
                "used_count": len(self._mkst_used),
                "missing_mkst_parts": missing_mkst,
                "total_mkst_instances": self.street_stats["mkst_urban_streetscape_props"],
            },
            "procedural_alleys_summary": {
                "procedural_back_alleys": self.alley_gen.stats.procedural_back_alleys + vert_summary["themed_district_alleys"],
                "themed_district_alleys": vert_summary["themed_district_alleys"],
                "alley_segments": self.alley_gen.stats.alley_segments,
                "noodle_alley_conduits": self.alley_gen.stats.noodle_alley_conduits,
                "skybridge_galleria_passages": self.alley_gen.stats.skybridge_galleria_passages,
                "hillside_stairs_and_ramps": self.street_stats["gw_stairs_and_ramps"],
                "alley_micro_props_placed": self.alley_gen.stats.alley_micro_props_placed,
                "alleys_by_district": dict(sorted(self.alley_gen.stats.alleys_by_district.items())),
                "topology_counts": dict(sorted(self.alley_gen.stats.topology_counts.items())),
                "vibe_counts": dict(sorted(self.alley_gen.stats.vibe_counts.items())),
                "topology_samples": self.alley_gen.stats.topology_samples,
            },
            "neighborhood_patches": {
                "total_patches": len(self.patch_reports),
                "patches_with_enterables": patches_with_ents,
                "tier_counts": tier_counts,
                "min_buildings_per_patch": min_patch_bldgs,
                "max_buildings_per_patch": max((r["buildings"] for r in self.patch_reports), default=0),
                "total_patch_buildings": sum(r["buildings"] for r in self.patch_reports),
                "total_patch_enterables": sum(r.get("enterables", 0) for r in self.patch_reports),
                "singleton_buildings_on_grass": self.singleton_buildings_on_grass,
                "patches": self.patch_reports,
            },
            "density_band_buildings": self.band_buildings,
            "street_network_counts": self.street_stats,
            "counts": {
                "total_buildings": total_buildings,
                "ring1_buildings": self.building_counts["ring1"],
                "ring2_buildings": self.building_counts["ring2"],
                "ring3_buildings": self.building_counts["ring3"],
                "core_buildings": self.band_buildings["band1_core"] + self.band_buildings["band2_inner"],
                "patch_buildings": (
                    self.band_buildings["patch_tier1_terrace"]
                    + self.band_buildings["patch_tier2_village"]
                    + self.band_buildings["patch_tier3_hamlet"]
                ),
                "neighborhood_patch_count": len(self.patch_reports),
                "patches_with_enterables": patches_with_ents,
                "districts_with_enterables": districts_with_ents,
                "singleton_buildings_on_grass": self.singleton_buildings_on_grass,
                "total_instances": len(self.instances),
                "unique_blocks": len(self._blocks),
                "road_and_concourse_tiles": road_tiles,
                "side_streets_12m": self.street_stats["side_streets_12m"],
                "building_to_road_ratio": bldg_to_road,
                "octagonal_plaza_junctions": self.street_stats["octagonal_concourse_plazas"],
                "groundworks_kit_instances": sum(
                    1 for row in self.instances if self._block_part_ids[row[0]].startswith("gw_")
                ),
                "gw_stairs_and_ramps": self.street_stats["gw_stairs_and_ramps"],
                "procedural_back_alleys": self.alley_gen.stats.procedural_back_alleys + vert_summary["themed_district_alleys"],
                "elevated_skybridges": v11_skybridge_audit["verified_wall_anchored_chains"],
                "stair_and_escalator_cascades": vert_summary["stair_and_escalator_cascades"],
                "sunken_underpass_and_rooftop_plazas": vert_summary["sunken_underpass_and_rooftop_total"],
                "rooftop_sky_gardens": vert_summary["rooftop_sky_gardens"],
                "vertical_links_total": vert_summary["total_vertical_links"],
                "tier1_micro_props": self.street_stats["tier1_micro_props"],
                "mkst_urban_streetscape_props": self.street_stats["mkst_urban_streetscape_props"],
                "mkst_unique_parts_used": len(self._mkst_used),
                "total_pads": len(self.pads),
                "total_enterable": len(self.enterable),
                "distinct_interior_variants_used": variant_summary["distinct_variants_used"],
                "total_catalog_variants": variant_summary["total_catalog_variants"],
                "total_npc_spots": len(self.npc_spots),
                "total_lights": len(self.lights),
                "clear_boxes": len(self.clear_boxes),
                "estimated_instanced_triangles": total_tris,
                "metro_width_m": round(max(xs) - min(xs), 1),
                "metro_depth_m": round(max(ys) - min(ys), 1),
            },
            "pads": self.pads,
            "enterable": self.enterable,
            "player_spots": self.player_spots,
            "approach": self.approach,
            "npc_spots": self.npc_spots,
            "walk_paths": self.walk_paths,
            "lights": self.lights,
            "validation": {
                "passed": (
                    nan_count == 0
                    and len(missing_glbs) == 0
                    and walk_check["all_walks_in_one_net"]
                    and walk_check["all_spots_reachable"]
                    and walk_check["all_pads_reachable"]
                    and bldg_to_road >= 3.0
                    and self.singleton_buildings_on_grass == 0
                    and v11_skybridge_audit["unanchored_skybridges"] == 0
                    and v11_transit_topology_audit["disconnected_rail_stubs"] == 0
                    and v11_transit_topology_audit["off_track_trams"] == 0
                    and (
                        self.profile.tier != "capital"
                        or (
                            min_patch_bldgs >= 4
                            and total_buildings >= 9000
                            and len(self.enterable) >= 400
                            and v11_city_block_audit["empty_grey_void_count"] == 0
                            and v11_city_block_audit["urban_block_built_coverage"] >= 0.58
                            and v11_skybridge_audit["verified_wall_anchored_chains"] >= 40
                            and self.street_stats["side_streets_12m"] >= 500
                            and micro_field_summary["total_neighborhoods"] >= 120
                            and micro_placement_audit["passed_all_hard_gates"]
                            and micro_smooth_audit["max_step_delta"] < 0.18
                            and micro_smooth_audit["knob_stats"]["wealth"]["min"] <= 0.15
                            and micro_smooth_audit["knob_stats"]["wealth"]["max"] >= 0.92
                            and micro_smooth_audit["knob_stats"]["wealth"]["std"] >= 0.22
                            and micro_smooth_audit["knob_stats"]["seediness"]["min"] <= 0.05
                            and micro_smooth_audit["knob_stats"]["seediness"]["max"] >= 0.88
                            and variant_summary["distinct_variants_used"] >= 100
                            and districts_with_ents == 8
                            and patches_with_ents == len(self.patch_reports)
                            and self.street_stats["gw_stairs_and_ramps"] >= 40
                            and self.alley_gen.stats.procedural_back_alleys >= 60
                            and vert_summary["stair_and_escalator_cascades"] >= 40
                            and vert_summary["sunken_underpass_and_rooftop_total"] >= 30
                            and len(missing_mkst) == 0
                            and self.street_stats["tier1_micro_props"] >= 6000
                            and self.transit_report["all_hubs_connected"]
                            and self.transit_report["all_districts_transit_served"]
                            and self.transit_report["disconnected_track_stubs"] == 0
                            and self.transit_report["road_cars"] == 0
                        )
                    )
                ),
                "nan_or_inf_values": nan_count,
                "missing_glbs": missing_glbs,
                "mesh_resolution_pct": round(
                    100.0 * (len(self._blocks) - len(missing_glbs)) / max(1, len(self._blocks)), 2
                ),
                "building_to_road_ratio": bldg_to_road,
                "singleton_buildings_on_grass": self.singleton_buildings_on_grass,
                "min_buildings_per_patch": min_patch_bldgs,
                "total_enterables": len(self.enterable),
                "distinct_interior_variants_used": variant_summary["distinct_variants_used"],
                "districts_with_enterables": districts_with_ents,
                "patches_with_enterables": patches_with_ents,
                "gw_stairs_and_ramps": self.street_stats["gw_stairs_and_ramps"],
                "procedural_back_alleys": self.alley_gen.stats.procedural_back_alleys + vert_summary["themed_district_alleys"],
                "elevated_skybridges": v11_skybridge_audit["verified_wall_anchored_chains"],
                "unanchored_skybridges": v11_skybridge_audit["unanchored_skybridges"],
                "disconnected_rail_stubs": v11_transit_topology_audit["disconnected_rail_stubs"],
                "off_track_trams": v11_transit_topology_audit["off_track_trams"],
                "empty_grey_void_count": v11_city_block_audit["empty_grey_void_count"],
                "urban_block_built_coverage": v11_city_block_audit["urban_block_built_coverage"],
                "side_streets_12m": self.street_stats["side_streets_12m"],
                "stair_and_escalator_cascades": vert_summary["stair_and_escalator_cascades"],
                "sunken_underpass_and_rooftop_plazas": vert_summary["sunken_underpass_and_rooftop_total"],
                "mkst_parts_used": len(self._mkst_used),
                "missing_mkst_parts": missing_mkst,
                "tier1_micro_props": self.street_stats["tier1_micro_props"],
                "vertical_links": {
                    "total": vert_summary["total_vertical_links"],
                    "by_kind": vert_summary["vertical_links_by_kind"],
                },
                "transit_all_hubs_connected": self.transit_report["all_hubs_connected"],
                "transit_all_districts_served": self.transit_report["all_districts_transit_served"],
                "transit_disconnected_stubs": self.transit_report["disconnected_track_stubs"],
                "road_cars": self.transit_report["road_cars"],
                "walk_graph_connected": walk_check["all_walks_in_one_net"],
                "walk_graph_details": walk_check,
                "micro_neighborhood_count": micro_field_summary["total_neighborhoods"],
                "micro_neighborhood_max_step_delta_40m": micro_smooth_audit["max_step_delta"],
                "micro_neighborhood_wealth_stats": micro_smooth_audit["knob_stats"]["wealth"],
                "micro_neighborhood_seediness_stats": micro_smooth_audit["knob_stats"]["seediness"],
                "micro_neighborhood_hard_gates": {
                    "passed": micro_placement_audit["passed_all_hard_gates"],
                    "luxury_towers_in_seedy_zones": micro_placement_audit["luxury_towers_in_seedy_zones"],
                    "rusty_catwalks_in_rich_plazas": micro_placement_audit["rusty_catwalks_in_rich_plazas"],
                    "grunge_props_in_luxury_plazas": micro_placement_audit["grunge_props_in_luxury_plazas"],
                },
            },
        }
        return doc


def main() -> int:
    ap = argparse.ArgumentParser(description="Build Port Meridian V11 Dense City-Block, Continuous Transit & Wall-Anchored Skybridge Metropolis JSON")
    ap.add_argument("--profile", choices=list(CITY_PROFILES.keys()), default="port_meridian")
    ap.add_argument("--out", type=str, default=str(DEFAULT_OUT))
    ap.add_argument("--audit-map", type=str, default="")
    args = ap.parse_args()

    catalog = RegistryCatalog()
    profile = CITY_PROFILES[args.profile]
    architect = CityArchitect(catalog, profile)
    doc = architect.build()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(doc, indent=2), encoding="utf-8")

    vi = doc.get("void_infill_report") or {}
    if args.audit_map and architect._last_infill_grid is not None:
        ba = vi.get("before_audit") or {}
        aa = vi.get("after_audit") or {}
        render_city_audit_map_jpg(
            architect._last_infill_grid,
            args.audit_map,
            title="Port Meridian V11 — AFTER Procedural Void-Infill (2 m OBB Audit)",
            subtitle=(
                f"Blank >=150m²: {ba.get('blank_zones_ge_150m2_pct', 0):.1f}% -> "
                f"{aa.get('blank_zones_ge_150m2_pct', 0):.1f}% | "
                f"+{vi.get('added_instances', 0):,} infill props -> {doc['counts']['total_instances']:,} total inst"
            ),
            pads=doc["pads"],
            pad_extra_m=12.0,
            require_any_dist=True,
        )

    c = doc["counts"]
    v = doc["validation"]
    b = doc["density_band_buildings"]
    np_info = doc["neighborhood_patches"]
    tr = doc["transit_network"]
    iv = doc["interior_variants_summary"]
    al = doc["procedural_alleys_summary"]
    vl = doc["vertical_layers_summary"]
    mk = doc["mkst_parts_summary"]
    mn = doc["micro_neighborhoods"]
    mn_s = mn["spatial_smoothness_audit"]
    mn_p = mn["placement_invariant_audit"]
    cb = doc["v11_city_block_audit"]
    sb = doc["v11_skybridge_audit"]
    tt = doc["v11_transit_topology_audit"]
    print(f"[arden_meridian_city_builder V11] Wrote {out_path} ({out_path.stat().st_size // 1024} KB)")
    print(
        f"  V11 City Blocks  : built_cov={cb['urban_block_built_coverage']:.3f} (median={cb['median_block_built_coverage']:.3f}) | "
        f"audited={cb['audited_urban_block_plinths']} (exempt={cb['exempt_plaza_starport_pier_plinths']}) | "
        f"empty_grey_voids={cb['empty_grey_void_count']} | sparse(<35%)={cb['sparse_block_count_lt_35pct']} | "
        f"side_streets_12m={c['side_streets_12m']}"
    )
    print(f"    District cov   : {cb['district_mean_built_coverage']}")
    print(
        f"  V11 Skybridges   : verified_anchored={sb['verified_wall_anchored_chains']}/{sb['total_skybridge_chains_before']} | "
        f"unanchored={sb['unanchored_skybridges']} | pruned_chains={sb['pruned_unanchored_chains']} "
        f"(segs={sb['pruned_unanchored_segments']}, orphan_pylons={sb['pruned_orphan_pylons']})"
    )
    print(
        f"  V11 Transit Topo : rail_segs={tt['total_rail_segments']} | components={tt['continuous_rail_components']} | "
        f"longest={tt['longest_rail_component_m']} m | disconnected_stubs={tt['disconnected_rail_stubs']} | "
        f"vehicles={tt['total_transit_vehicles']} (off_track={tt['off_track_trams']}) | max_gap={tt['max_adjacent_gap_m']} m"
    )
    print(
        f"  Micro-Nbhd V10   : {mn['total_neighborhoods']} cells ({mn['designer_anchors']} anchors + {mn['procedural_neighborhoods']} procedural) | "
        f"wealth={mn_s['knob_stats']['wealth']['min']:.3f}..{mn_s['knob_stats']['wealth']['max']:.3f} (std={mn_s['knob_stats']['wealth']['std']:.3f}) | "
        f"seedy={mn_s['knob_stats']['seediness']['min']:.3f}..{mn_s['knob_stats']['seediness']['max']:.3f} | "
        f"max_step40m={mn_s['max_step_delta']:.4f} | hard_gates={mn_p['passed_all_hard_gates']} "
        f"(lux_in_slum={mn_p['luxury_towers_in_seedy_zones']}, cat_in_rich={mn_p['rusty_catwalks_in_rich_plazas']}, grunge_in_lux={mn_p['grunge_props_in_luxury_plazas']})"
    )
    pw_s = doc.get("pathway_graph_summary", {})
    print(f"  Pathway Graph V9.5: {pw_s.get('districts_woven', 0)} core districts woven (balanced) | {pw_s.get('maze_fork_hubs', 0)} curated showcase hubs | {pw_s.get('mkvm_instances_placed', 0):,} mkvm_* props ({len(pw_s.get('mkvm_unique_parts_used', []))} unique)")
    print(f"  Metro Span       : {c['metro_width_m']:.0f} m × {c['metro_depth_m']:.0f} m | X={doc['bounds']['x']} Y={doc['bounds']['y']} Z={doc['bounds']['z']}")
    print(f"  Total Buildings  : {c['total_buildings']:,} (Core={c['core_buildings']:,} | Patches={c['patch_buildings']:,} | R1={c['ring1_buildings']} | R2={c['ring2_buildings']} | R3={c['ring3_buildings']})")
    print(f"  Bands & Patches  : Core_B1={b['band1_core']} | Core_B2={b['band2_inner']} | T1={b['patch_tier1_terrace']} | T2={b['patch_tier2_village']} | T3={b['patch_tier3_hamlet']}")
    print(f"  Patch Summary    : {np_info['total_patches']} patches ({np_info['patches_with_enterables']} w/ enterables | {np_info['total_patch_enterables']} patch enterables) | singletons={np_info['singleton_buildings_on_grass']}")
    print(f"  Enterables (180v): {c['total_enterable']} total across {c['districts_with_enterables']}/8 districts | {iv['distinct_variants_used']}/{iv['total_catalog_variants']} distinct variants | {iv['distinct_archetypes_used']}/18 archetypes | {iv['interior_overlay_props_placed']} interior overlay props")
    print(f"  Alleys & Stairs  : {al['procedural_back_alleys']} procedural back-alleys ({al['themed_district_alleys']} themed district corridors, {al['alley_segments']} segs, {al['noodle_alley_conduits']} noodle conduits, {al['skybridge_galleria_passages']} gallerias) | {c['gw_stairs_and_ramps']} stairs_and_ramps")
    print(f"  Verticality (V8) : {c['elevated_skybridges']} wall-anchored skybridges | {vl['stair_and_escalator_cascades']} stair/escalator cascades ({vl['escalator_banks_placed']} escalators, {vl['panoramic_turbolifts_placed']} turbolifts, {vl['hillside_stair_streets']} stair-streets) | {vl['sunken_underpass_and_rooftop_total']} sunken/underpass/rooftops ({vl['sunken_plazas']} sunken, {vl['viaduct_underpass_plazas']} underpasses, {vl['rooftop_sky_gardens']} rooftop sky-gardens) | {vl['total_vertical_links']} 3D vertical links")
    print(f"  Tier-1 Micro-Kit : {c['tier1_micro_props']:,} total Tier-1 micro-props | {mk['used_count']}/{mk['expected_count']} mkst_* streetscape parts ({mk['total_mkst_instances']:,} inst, missing={mk['missing_mkst_parts']})")
    print(f"  Connected Transit: lines={tr.get('total_lines', 0)} | hubs={tr.get('hubs_connected_in_one_network', 0)}/{tr.get('total_hubs', 0)} connected | all_districts={tr.get('all_districts_transit_served')} | stubs={tr.get('disconnected_track_stubs')} | counts={tr.get('counts')}")
    print(f"  Total HISM Inst  : {c['total_instances']:,} across {c['unique_blocks']} unique meshes (incl. {c['groundworks_kit_instances']} groundworks_kit)")
    print(f"  Districts (8)    : " + " | ".join(f"{d['id']}={d['buildings']}b/{d.get('enterables',0)}e" for d in doc["districts"]))
    print(f"  Validation       : passed={v['passed']} | mesh_res={v['mesh_resolution_pct']}% | NaNs={v['nan_or_inf_values']} | bldg/road={v['building_to_road_ratio']} | walk_BFS={v['walk_graph_details']}")
    if cb["empty_void_samples"]:
        print(f"  Empty Void Sample: {cb['empty_void_samples'][:10]}")
    if tt.get("disconnected_stub_details"):
        print(f"  Rail Stub Details: {tt['disconnected_stub_details'][:10]}")
    if tt.get("off_track_details"):
        print(f"  Off-Track Trams  : {tt['off_track_details'][:10]}")
    if not v["passed"]:
        print("VALIDATION FAILED!", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
